"""Offline checks for the H02 client lag extract (plan h02-run, requirements X1 to X3). All data is synthetic."""
import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

import yaml

ROOT = Path(__file__).resolve().parents[3]
WORKFLOW = ROOT / '.github/workflows/h02-client-lag.yml'
C05_WORKFLOW = ROOT / '.github/workflows/c05-throttle-extract.yml'
SCRIPT = ROOT / 'infra/scripts/phase/h02_client_lag.py'
_spec = importlib.util.spec_from_file_location('h02_client_lag', SCRIPT)
module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(module)

RUN = 'h02-7-1'
ARCHIVE = 'h02-C0-archive-7-1'
ACCOUNT = 'stfixture01'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def partition(number, end=50, committed=20, lag=30, state='active'):
    return {'partition': number, 'fetch_state': state, 'ls_offset': end, 'hi_offset': end,
            'committed_offset': committed, 'consumer_lag': lag}


def report(time=1000, partitions=None):
    partitions = {'0': partition(0)} if partitions is None else partitions
    return {'type': 'consumer', 'time': time, 'name': 'client-secret-name', 'client_id': 'client-secret-id',
            'brokers': {'ns.example:9093/0': {'nodename': 'ns.example:9093'}},
            'topics': {'document-events': {'partitions': partitions}}}


def raw(reports):
    rows = [{'client_ordinal': 1, 'report_ordinal': number, 'raw': json.dumps(item)}
            for number, item in enumerate(reports, start=1)]
    return ''.join(json.dumps(row) + '\n' for row in rows).encode()


class Fixture:
    """Ten members of one run, each with one raw statistics object of the same two reports."""

    def __init__(self, data=None):
        self.objects, self.data = [], {}
        for repeat in module.REPEATS:
            for role in module.ROLES:
                member = f'{RUN}-c0-r{repeat}-consumer-{role}'
                name = f'v1/c/7/1/{RUN}/C0/objects/native-monitoring/{RUN}/C0/{member}/uid/native-monitoring/{module.RAW_NAME}'
                self.data[name] = raw([report(), report(1015)]) if data is None else data
                self.objects.append({'destination_name': name, 'kind': 'native_monitoring_raw', 'state': 'verified',
                                     'gap_code': None, 'bytes': len(self.data[name]), 'sha256': sha(self.data[name])})
        self.destination = {'account_host': ACCOUNT + '.blob.core.windows.net', 'container': 'run-evidence'}
        self.names = [ARCHIVE]
        self.expired = False
        self.digest = None
        self.listing_error = None
        self.exit_code = 0
        self.served = {}
        self.requests, self.calls = [], []

    def zip(self):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, 'w') as archive:
            info = zipfile.ZipInfo('archive-manifest.json')
            archive.writestr(info, json.dumps({'destination': self.destination, 'objects': self.objects}))
        return buffer.getvalue()

    def listing(self, url):
        self.requests.append(url)
        if self.listing_error:
            raise self.listing_error
        digest = self.digest or 'sha256:' + sha(self.zip())
        return {'artifacts': [{'name': name, 'id': 11, 'expired': self.expired, 'digest': digest}
                              for name in self.names]}

    def fetch(self, artifact_id):
        self.requests.append(artifact_id)
        return self.zip()

    def command(self, arguments):
        self.calls.append(arguments)
        if self.exit_code:
            return self.exit_code
        name = arguments[arguments.index('--name') + 1]
        Path(arguments[arguments.index('--file') + 1]).write_bytes(self.served.get(name, self.data[name]))
        return 0


class ExtractTest(unittest.TestCase):
    def run_main(self, fixture, run_id=RUN):
        """Returns (standard error and output, the output files as text)."""
        stream = io.StringIO()
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stderr(stream), \
                contextlib.redirect_stdout(stream):
            out = Path(folder) / 'out'
            code = module.main(['--source-run-id', run_id, '--out', str(out)], listing=fixture.listing,
                               fetch=fixture.fetch, command=fixture.command)
            files = {path.name: path.read_text() for path in out.iterdir()} if out.exists() else {}
        self.assertEqual(code, 0 if files else 1)
        return stream.getvalue(), files

    def assert_fails(self, fixture, reason, run_id=RUN):
        self.assertEqual(self.run_main(fixture, run_id), (f'h02_client_lag_failed reason={reason}\n', {}))

    def assert_passes(self, fixture, run_id=RUN):
        output, files = self.run_main(fixture, run_id)
        self.assertEqual(output, '')
        return {name: json.loads(text) for name, text in files.items()}

    def test_workflow_is_the_c05_extract_with_the_listed_differences(self):
        expected = C05_WORKFLOW.read_text()
        for old, new in (
                ('C05 throttle extract', 'H02 client lag'),
                ('c05-throttle-extract.yml', 'h02-client-lag.yml'),
                ('      issue_number:\n'
                 '        description: Authorizing GitHub issue number\n'
                 '        type: string\n        required: true\n',
                 '      issue_number:\n'
                 '        description: Authorizing GitHub issue number\n'
                 '        type: string\n        required: true\n'
                 '      source_run_id:\n'
                 '        description: Run ID whose client lag to read, for example h02-<run>-<attempt>\n'
                 '        type: string\n        required: true\n'),
                ('      GH_TOKEN: ${{ github.token }}\n',
                 '      GH_TOKEN: ${{ github.token }}\n      SOURCE_RUN_ID: ${{ inputs.source_run_id }}\n'),
                ('          test "$GITHUB_REF" = refs/heads/main\n',
                 '          test "$GITHUB_REF" = refs/heads/main\n'
                 f'          [[ "$SOURCE_RUN_ID" =~ {module.SOURCE_RUN_PATTERN} ]]\n'),
                ('Copy the throttle counters from the evidence archive',
                 'Read the client lag from the evidence archive'),
                ('c05_throttle_extract.py --out "$RUNNER_TEMP/c05-throttle"',
                 'h02_client_lag.py --source-run-id "$SOURCE_RUN_ID" --out "$RUNNER_TEMP/h02-client-lag"'),
                ('Upload the throttle counters', 'Upload the client lag'),
                ('c05-throttle-51026268123-', 'h02-client-lag-${{ inputs.source_run_id }}-'),
                ('${{ runner.temp }}/c05-throttle', '${{ runner.temp }}/h02-client-lag')):
            self.assertIn(old, expected)
            expected = expected.replace(old, new)
        self.assertEqual(yaml.safe_load(WORKFLOW.read_text()), yaml.safe_load(expected))

    def test_run_ids(self):
        for run_id in ('k04-51993562432-1', 'h02-1-1'):
            self.assertIsNotNone(module.re.fullmatch(module.SOURCE_RUN_PATTERN, run_id), run_id)
        for run_id in ('k04-51993562432-2', 'h02-1-0', 'h02-1-1000', 'c09-1-1', 'h02-1-1\n', ''):
            with self.subTest(run_id=run_id):
                fixture = Fixture()
                self.assert_fails(fixture, 'source_run_invalid', run_id)
                self.assertEqual(fixture.requests, [])

    def test_manifest(self):
        cases = {
            'no artifact': ('manifest_unavailable', lambda f: setattr(f, 'names', [])),
            'two artifacts': ('manifest_unavailable', lambda f: setattr(f, 'names', [ARCHIVE, ARCHIVE])),
            'expired': ('manifest_unavailable', lambda f: setattr(f, 'expired', True)),
            'failed request': ('manifest_unavailable', lambda f: setattr(f, 'listing_error', OSError('x'))),
            'digest differs': ('manifest_hash_mismatch', lambda f: setattr(f, 'digest', 'sha256:' + '0' * 64)),
            'other container': ('manifest_destination_invalid', lambda f: f.destination.update(container='other')),
            'no member object': ('member_statistics_missing', lambda f: f.objects.clear()),
        }
        for name, (reason, change) in cases.items():
            with self.subTest(name):
                fixture = Fixture()
                change(fixture)
                self.assert_fails(fixture, reason)

    def test_the_artifact_is_named_after_the_run(self):
        fixture = Fixture()
        self.assert_passes(fixture)
        self.assertEqual(fixture.requests, [
            'https://api.github.com/repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/7/artifacts'
            f'?name={ARCHIVE}&per_page=100', 11])

    def test_only_a_verified_raw_object_counts(self):
        for key, value in (('kind', 'other'), ('state', 'failed'), ('gap_code', 'x'), ('destination_name', 'a/b')):
            with self.subTest(key):
                fixture = Fixture()
                fixture.objects[0][key] = value
                rows = self.assert_passes(fixture)['h02-client-lag-rows.json']
                self.assertEqual(rows['missing_members'], [{'repeat': 1, 'role': 'subject'}])
                self.assertEqual(len(rows['members']), 9)

    def test_a_member_with_two_objects_is_missing(self):
        fixture = Fixture()
        second = dict(fixture.objects[0])
        second['destination_name'] = second['destination_name'].replace('/uid/', '/uid2/')
        fixture.objects.append(second)
        rows = self.assert_passes(fixture)['h02-client-lag-rows.json']
        self.assertEqual(rows['missing_members'], [{'repeat': 1, 'role': 'subject'}])

    def test_download(self):
        fixture = Fixture()
        fixture.exit_code = 1
        self.assert_fails(fixture, 'object_download_failed')
        fixture = Fixture()
        name = fixture.objects[0]['destination_name']
        fixture.served[name] = b'[' + fixture.data[name][1:]
        self.assert_fails(fixture, 'object_hash_mismatch')
        self.assert_fails(Fixture(b'not JSON\n'), 'object_parse_failed')

    def test_statistics_shape(self):
        cases = {
            'producer': [dict(report(), type='producer')],
            'time falls by 1': [report(1000), report(999)],
            'time zero': [report(0)],
            'ls_offset text': [report(partitions={'0': partition(0, end='5')})],
            'partition 32': [report(partitions={'32': partition(32)})],
            'lag too small': [report(partitions={'0': partition(0, lag=29)})],
            'lag with no commit': [report(partitions={'0': partition(0, committed=-1001, lag=50)})],
            'partition -1 under another key': [report(partitions={'5': partition(-1)})],
            'topics a list': [dict(report(), topics=[])],
            'partitions a list': [report(partitions=[])],
            'topic a number': [dict(report(), topics={'document-events': 1})],
            'partition a number': [report(partitions={'0': 1})],
        }
        for name, reports in cases.items():
            with self.subTest(name):
                self.assert_fails(Fixture(raw(reports)), 'statistics_shape_invalid')

    def test_projection(self):
        partitions = {
            '0': partition(0, 50, 20, 30), '1': partition(1, 50, -1001, -1), '2': partition(2, 20, 21, -1),
            '4': partition(4, 20, 25, -1),
            '-1': partition(-1, 5, 5, 0), '3': partition(3, state='stopped')}
        fixture = Fixture(raw([report(partitions=partitions), {'type': 'consumer', 'time': 1000}]))
        files = self.assert_passes(fixture)
        rows, receipt = files['h02-client-lag-rows.json'], files['extract-receipt.json']
        self.assertEqual(list(rows), ['schema_version', 'kind', 'run_id', 'missing_members', 'members'])
        self.assertEqual(rows['run_id'], RUN)
        self.assertEqual([(item['repeat'], item['role']) for item in rows['members']],
                         [(repeat, role) for repeat in module.REPEATS for role in module.ROLES])
        self.assertEqual([(item['destination_name'], item['bytes'], item['sha256']) for item in receipt['objects']],
                         [(item['destination_name'], item['bytes'], item['sha256']) for item in fixture.objects])
        self.assertEqual(list(rows['members'][0]), ['repeat', 'role', 'reports'])
        first, second = rows['members'][0]['reports']
        self.assertEqual(second, {'report_ordinal': 2, 'time': 1000, 'partitions': []})
        self.assertEqual([item['partition'] for item in first['partitions']], [0, 1, 2, 4])
        self.assertEqual(first['partitions'][0], {'partition': 0, 'ls_offset': 50, 'hi_offset': 50,
                                                  'committed_offset': 20, 'consumer_lag': 30})
        self.assertEqual(list(receipt), ['schema_version', 'kind', 'github_run_id', 'github_run_attempt',
                                         'source_commit', 'source_run_id', 'manifest', 'objects'])
        self.assertEqual(receipt['manifest'], {'artifact_id': 11, 'sha256': sha(fixture.zip())})
        self.assertEqual(list(receipt['objects'][0]), ['destination_name', 'bytes', 'sha256', 'reports_read'])
        self.assertEqual(receipt['objects'][0]['reports_read'], 2)

    def test_no_names(self):
        output, files = self.run_main(Fixture())
        self.assertEqual(len(files), 2)
        for text in (*files.values(), output):
            for name in ('ns.example', 'nodename', 'client-secret', ACCOUNT):
                self.assertNotIn(name, text)


if __name__ == '__main__':
    unittest.main()
