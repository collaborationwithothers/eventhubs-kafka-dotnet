"""Offline checks for the C05 throttle extract (plan c05-throttle, pull request 1, requirements R1 to R7)."""
import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock
import zipfile

import yaml

ROOT = Path(__file__).resolve().parents[3]
WORKFLOW = ROOT / '.github/workflows/c05-throttle-extract.yml'
C18_WORKFLOW = ROOT / '.github/workflows/c18-attribution-extract.yml'
SCRIPT = ROOT / 'infra/scripts/phase/c05_throttle_extract.py'
_spec = importlib.util.spec_from_file_location('c05_throttle_extract', SCRIPT)
module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(module)

ACCOUNT = 'stfixture01'
HOST = ACCOUNT + '.blob.core.windows.net'
NAME = 'v1/fixture/raw-000001-0000000001.jsonl'
# SHA-256 of the yaml block of section 5.5 of the plan at 5f7cad0, with one final newline.
EXPECTED_SHA256 = '18bb0e9809c7deaa527fc8a3680a717882aa4da6bf26f7640657777e0a98666f'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def window(cnt=0, value=0):
    return {'cnt': cnt, 'min': value, 'max': value, 'sum': value}


def broker(source, fetch):
    return {'nodename': 'ns.example:9093', 'source': source, 'nodeid': 0, 'req': {'Fetch': fetch}, 'rx': 4,
            'rxbytes': 100, 'rxerrs': 0, 'req_timeouts': 0, 'rxcorriderrs': 0, 'disconnects': 0, 'throttle': window()}


def reports():
    result = []
    for age, time, msgs, size, fetch in ((15000000, 1000, 2, 600000, 3), (30000000, 1015, 5, 1500000, 9)):
        result.append({'type': 'consumer', 'age': age, 'time': time, 'rxmsgs': msgs, 'rxmsg_bytes': size,
                       'nodename': 'ns.example:9093',
                       'brokers': {'ns.example/0': broker('learned', fetch), 'GroupCoordinator': broker('logical', 0)}})
    return result


def rows(items=None):
    items = reports() if items is None else items
    return [{'client_ordinal': 1, 'report_ordinal': number, 'raw': json.dumps(item)}
            for number, item in enumerate(items, start=1)]


def lines(items):
    return ''.join(json.dumps(item) + '\n' for item in items).encode()


class Fixture:
    """One member, C0 repeat 1 subject: a manifest ZIP and one fake object with two reports."""

    def __init__(self, data=None):
        self.data = lines(rows()) if data is None else data
        self.manifest = {'destination': {'account_host': HOST, 'container': 'run-evidence'},
                         'objects': [{'destination_name': NAME, 'bytes': len(self.data), 'sha256': sha(self.data),
                                      'gap_code': None}]}
        self.served = self.data
        self.served_manifest = None
        self.calls = []
        self.exit_code = 0

    def table(self):
        return (('C0', 1, 'subject', NAME, len(self.data), sha(self.data)),)

    def manifest_bytes(self):
        return json.dumps(self.manifest).encode()

    def fetch(self, artifact_id):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, 'w') as archive:
            archive.writestr('archive-manifest.json', self.served_manifest or self.manifest_bytes())
        return buffer.getvalue()

    def command(self, arguments):
        self.calls.append(arguments)
        if self.exit_code:
            return self.exit_code
        Path(arguments[arguments.index('--file') + 1]).write_bytes(self.served)
        return 0


class ExtractTest(unittest.TestCase):
    def run_extract(self, fixture):
        """Returns (failure reason or None, the output files as parsed JSON)."""
        manifests = {'C0': (1, sha(fixture.manifest_bytes()))}
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(module, 'MANIFESTS', manifests), \
                mock.patch.object(module, 'OBJECTS', fixture.table()):
            out = Path(folder) / 'out'
            try:
                module.extract(out, fetch=fixture.fetch, command=fixture.command)
                reason = None
            except module.Failure as failure:
                reason = failure.reason
            files = {path.name: path.read_text() for path in out.iterdir()} if out.exists() else {}
        return reason, files

    def assert_fails(self, fixture, reason):
        self.assertEqual(self.run_extract(fixture), (reason, {}))

    def assert_passes(self, fixture):
        reason, files = self.run_extract(fixture)
        self.assertIsNone(reason)
        return {name: json.loads(text) for name, text in files.items()}

    def test_workflow_matches_c18_extract(self):
        expected = C18_WORKFLOW.read_text()
        for old, new in (
                ('C18 attribution extract', 'C05 throttle extract'),
                ('c18-attribution-extract.yml', 'c05-throttle-extract.yml'),
                ('Copy the attribution rows from the evidence archive',
                 'Copy the throttle counters from the evidence archive'),
                ('c18_attribution_extract.py --out "$RUNNER_TEMP/c18-attribution"',
                 'c05_throttle_extract.py --out "$RUNNER_TEMP/c05-throttle"'),
                ('Upload the attribution rows', 'Upload the throttle counters'),
                ('c18-attribution-46239450604-', 'c05-throttle-51026268123-'),
                ('${{ runner.temp }}/c18-attribution', '${{ runner.temp }}/c05-throttle')):
            self.assertIn(old, expected)
            expected = expected.replace(old, new)
        self.assertEqual(yaml.safe_load(WORKFLOW.read_text()), yaml.safe_load(expected))

    def test_manifest_hash_mismatch(self):
        fixture = Fixture()
        fixture.served_manifest = fixture.manifest_bytes().replace(b'run-evidence', b'run-evidencf')
        self.assert_fails(fixture, 'manifest_hash_mismatch')

    def test_manifest_destination(self):
        for key, value, passes in (('container', 'other', False), ('account_host', 'a' * 24 + HOST[len(ACCOUNT):], True),
                                   ('account_host', 'a' * 25 + HOST[len(ACCOUNT):], False)):
            with self.subTest(value=value):
                fixture = Fixture()
                fixture.manifest['destination'][key] = value
                if passes:
                    self.assert_passes(fixture)
                else:
                    self.assert_fails(fixture, 'manifest_destination_invalid')

    def test_manifest_object(self):
        for key, value in (('destination_name', NAME + 'x'), ('bytes', len(Fixture().data) + 1), ('gap_code', 'x')):
            with self.subTest(key=key):
                fixture = Fixture()
                fixture.manifest['objects'][0][key] = value
                self.assert_fails(fixture, 'manifest_object_mismatch')

    def test_download(self):
        fixture = Fixture()
        fixture.exit_code = 1
        self.assert_fails(fixture, 'object_download_failed')
        for served in (b'[' + Fixture().data[1:], Fixture().data + b' '):
            fixture = Fixture()
            fixture.served = served
            self.assert_fails(fixture, 'object_hash_mismatch')

    def test_row_shape(self):
        good = rows()
        cases = {
            'broken line': b'{\n',
            'extra key': lines([dict(good[0], extra=1)]),
            'client ordinal 2': lines([dict(good[0], client_ordinal=2)]),
            'ordinals 1, 3': lines([good[0], dict(good[1], report_ordinal=3)]),
            'ordinals from 2': lines([good[1]]),
            'raw a number': lines([dict(good[0], raw=1)]),
            'raw a list': lines([dict(good[0], raw='[]')]),
            'duplicate broker key': lines([dict(good[0], raw='{"brokers": {"a": {}, "a": {}}}')]),
            'empty file': b'',
        }
        for name, data in cases.items():
            with self.subTest(name):
                self.assert_fails(Fixture(data), 'object_parse_failed')

    def test_statistics_shape(self):
        def first(report):
            return report['brokers']['ns.example/0']

        cases = {
            'producer': lambda items: items[0].update(type='producer'),
            'equal age': lambda items: items[1].update(age=items[0]['age']),
            'no broker': lambda items: items[0].update(brokers={}),
            'source': lambda items: first(items[0]).update(source='other'),
            'no Fetch count': lambda items: first(items[0]).update(req={}),
            'rx boolean': lambda items: first(items[0]).update(rx=True),
            'rx negative': lambda items: first(items[0]).update(rx=-1),
            'nodeid -2': lambda items: first(items[0]).update(nodeid=-2),
            'empty window with a value': lambda items: first(items[0]).update(
                throttle={'cnt': 0, 'min': 0, 'max': 5, 'sum': 0}),
        }
        for name, change in cases.items():
            with self.subTest(name):
                items = reports()
                change(items)
                self.assert_fails(Fixture(lines(rows(items))), 'statistics_shape_invalid')

    def test_nodeid_minus_one(self):
        items = reports()
        items[0]['brokers']['GroupCoordinator']['nodeid'] = -1
        self.assert_passes(Fixture(lines(rows(items))))

    def test_projection(self):
        files = self.assert_passes(Fixture())
        self.assertEqual(sorted(files), ['c05-throttle-rows.json', 'extract-receipt.json'])
        document = files['c05-throttle-rows.json']
        self.assertEqual(list(document), ['schema_version', 'kind', 'run_id', 'members'])
        member = document['members'][0]
        self.assertEqual(list(member), ['phase', 'repeat', 'role', 'reports'])
        for report in member['reports']:
            self.assertEqual(list(report),
                             ['report_ordinal', 'time', 'age', 'rxmsgs', 'rxmsg_bytes', 'brokers'])
            for item in report['brokers']:
                self.assertEqual(list(item), [
                    'handle', 'source', 'nodeid', 'req_fetch', 'rx', 'rxbytes', 'rxerrs', 'req_timeouts',
                    'rxcorriderrs', 'disconnects', 'throttle_cnt', 'throttle_min', 'throttle_max', 'throttle_sum'])
            self.assertEqual([item['handle'] for item in report['brokers']], [1, 2])
        self.assertEqual([report['brokers'][0]['req_fetch'] for report in member['reports']], [3, 9])
        receipt = files['extract-receipt.json']
        self.assertEqual(list(receipt), ['schema_version', 'kind', 'github_run_id', 'github_run_attempt',
                                         'source_commit', 'source_run_id', 'manifests', 'objects'])
        self.assertEqual(list(receipt['manifests'][0]), ['phase', 'artifact_id', 'sha256'])
        self.assertEqual(list(receipt['objects'][0]), ['phase', 'repeat', 'role', 'destination_name', 'bytes',
                                                       'sha256', 'reports_read'])
        self.assertEqual(receipt['objects'][0]['reports_read'], 2)

    def test_no_names(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            _, files = self.run_extract(Fixture())
        self.assertEqual(len(files), 2)
        for text in (*files.values(), output.getvalue()):
            for name in ('ns.example', 'GroupCoordinator', 'nodename', ACCOUNT):
                self.assertNotIn(name, text)

    def test_positive_value(self):
        items = reports()
        items[1]['brokers']['ns.example/0']['throttle'] = window(1, 40)
        files = self.assert_passes(Fixture(lines(rows(items))))
        found = [(report['report_ordinal'], item['handle'], item['throttle_cnt'], item['throttle_max'])
                 for report in files['c05-throttle-rows.json']['members'][0]['reports']
                 for item in report['brokers'] if item['throttle_cnt'] or item['throttle_max']]
        self.assertEqual(found, [(2, 1, 1, 40)])

    def test_az_arguments(self):
        fixture = Fixture()
        self.assert_passes(fixture)
        (arguments,) = fixture.calls
        spool_file = arguments[arguments.index('--file') + 1]
        self.assertEqual(arguments, [
            'az', 'storage', 'blob', 'download', '--account-name', ACCOUNT, '--container-name', 'run-evidence',
            '--name', NAME, '--file', spool_file, '--auth-mode', 'login', '--only-show-errors'])

    def test_failure_line(self):
        error = io.StringIO()
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stderr(error), \
                mock.patch.object(module, 'extract', side_effect=module.Failure('object_download_failed')):
            self.assertEqual(module.main(['--out', folder]), 1)
            self.assertEqual(os.listdir(folder), [])
        self.assertEqual(error.getvalue(), 'c05_throttle_extract_failed reason=object_download_failed\n')

    def test_pinned_table(self):
        self.assertEqual(len(module.OBJECTS), 15)
        self.assertEqual(sum(item[4] for item in module.OBJECTS), 44629522)
        self.assertEqual([item[0] for item in module.OBJECTS].count('C0'), 10)
        self.assertEqual([item[2] for item in module.OBJECTS if item[0] == 'C1'], ['witness'] * 5)

    def test_expected_outcome(self):
        self.assertEqual(sha((ROOT / 'scenarios/C05/expected.yaml').read_bytes()), EXPECTED_SHA256)


if __name__ == '__main__':
    unittest.main()
