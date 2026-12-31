"""Offline checks for the C18 attribution extract (plan c18-verdict, pull request 1, requirements RA1 to RA8)."""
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
WORKFLOW = ROOT / '.github/workflows/c18-attribution-extract.yml'
SCRIPT = ROOT / 'infra/scripts/phase/c18_attribution_extract.py'
_spec = importlib.util.spec_from_file_location('c18_attribution_extract', SCRIPT)
module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(module)

ACCOUNT = 'stfixture01'
HOST = ACCOUNT + '.blob.core.windows.net'
PREFIX = 'v1/fixture/'
SUBJECT_NAME = PREFIX + 'subject/record/000000.jsonl'
WITNESS_NAME = PREFIX + 'witness/record/000000.jsonl'
RESULT_NAME = PREFIX + 'r1/result.json'
SUBJECT_ROWS = [
    {'schema_version': 1, 'kind': 'processed', 'instance_id': 's', 'row_sequence': 1, 'topic': 't', 'partition': 4, 'offset': 10,
     'producer_instance_id': 'p', 'attempt_id': 'a', 'key': 'k', 'sequence': 7, 'slow': False,
     'processing_started_utc': '2026-01-01T00:00:01.0000000Z', 'processing_ended_utc': '2026-01-01T00:00:02.0000000Z'},
    {'schema_version': 1, 'kind': 'commit', 'instance_id': 's', 'row_sequence': 2, 'source': 'callback', 'outcome': 'callback',
     'error_code': 0, 'error_reason': None, 'submitted': None,
     'offsets': [{'topic': 'document-events', 'partition': 4, 'offset': 11, 'error_code': 0, 'extra': 1}],
     'event_utc': '2026-01-01T00:00:03.0000000Z'},
    {'schema_version': 1, 'kind': 'partition_event', 'instance_id': 's', 'row_sequence': 3, 'event': 'revoked',
     'partitions': [4], 'event_utc': '2026-01-01T00:00:04.0000000Z'},
    {'schema_version': 1, 'kind': 'stop_observed', 'instance_id': 's', 'row_sequence': 4, 'event_utc': '2026-01-01T00:00:05.0000000Z'},
    {'schema_version': 1, 'kind': 'consumer_error', 'instance_id': 's', 'row_sequence': 5, 'source': 'x', 'error_code': 1,
     'is_fatal': False, 'reason': 'r', 'event_utc': '2026-01-01T00:00:06.0000000Z'},
    {'schema_version': 1, 'kind': 'kill_intent', 'instance_id': 's', 'row_sequence': 6, 'partition': 4, 'offset': 1,
     'event_utc': '2026-01-01T00:00:07.0000000Z'},
]
WITNESS_ROWS = [dict(SUBJECT_ROWS[0], instance_id='w', row_sequence=1, offset=15)]
RESULT = {'consumer': {'partitions': [{'partition': 4, 'start': 10, 'end': 16, 'observed': 16, 'extra': 'x'}], 'other': 1}}


def lines(rows):
    return ''.join(json.dumps(row) + '\n' for row in rows).encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


class Fixture:
    """One repeat, C0 repeat 1: a manifest ZIP and three fake objects."""

    def __init__(self):
        self.objects = {SUBJECT_NAME: lines(SUBJECT_ROWS), WITNESS_NAME: lines(WITNESS_ROWS),
                        RESULT_NAME: json.dumps(RESULT).encode()}
        self.manifest = {'destination': {'account_host': HOST, 'container': 'run-evidence', 'prefix': PREFIX, 'retention_days': 90},
                         'objects': [{'destination_name': name, 'bytes': len(data), 'sha256': sha(data), 'gap_code': None}
                                     for name, data in self.objects.items()]}
        self.served = {}
        self.calls = []
        self.fail = False

    def table(self):
        return (('C0', 1, 'subject', SUBJECT_NAME, len(self.objects[SUBJECT_NAME]), sha(self.objects[SUBJECT_NAME])),
                ('C0', 1, 'witness', WITNESS_NAME, len(self.objects[WITNESS_NAME]), sha(self.objects[WITNESS_NAME])),
                ('C0', 1, 'result', RESULT_NAME, len(self.objects[RESULT_NAME]), sha(self.objects[RESULT_NAME])))

    def manifest_bytes(self):
        return json.dumps(self.manifest).encode()

    def fetch(self, artifact_id):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, 'w') as archive:
            archive.writestr('archive-manifest.json', self.served.get('manifest', self.manifest_bytes()))
        return buffer.getvalue()

    def command(self, arguments):
        self.calls.append(arguments)
        if self.fail:
            return 1
        name = arguments[arguments.index('--name') + 1]
        data = self.served.get(name, self.objects[name])
        Path(arguments[arguments.index('--file') + 1]).write_bytes(data)
        return 0

    def run(self):
        """Returns (failure reason or None, sorted names under --out)."""
        with tempfile.TemporaryDirectory() as directory, \
                mock.patch.object(module, 'MANIFESTS', {'C0': (1, sha(self.served.get('manifest', self.manifest_bytes())))}), \
                mock.patch.object(module, 'OBJECTS', self.table()):
            self.out = Path(directory) / 'out'
            try:
                module.extract(self.out, fetch=self.fetch, command=self.command)
                reason = None
            except module.Failure as failure:
                reason = failure.reason
            names = sorted(path.name for path in self.out.iterdir()) if self.out.exists() else []
            self.documents = {name: json.loads((self.out / name).read_text()) for name in names}
            self.texts = {name: (self.out / name).read_text() for name in names}
            return reason, names


class WorkflowTests(unittest.TestCase):
    def test_workflow_trigger_and_steps(self):
        document = yaml.load(WORKFLOW.read_text(), Loader=yaml.BaseLoader)
        self.assertEqual('C18 attribution extract issue #${{ inputs.issue_number }}', document['run-name'])
        self.assertEqual(['workflow_dispatch'], list(document['on']))
        self.assertEqual(
            {'inputs': {'issue_number': {'description': 'Authorizing GitHub issue number', 'type': 'string', 'required': 'true'}}},
            document['on']['workflow_dispatch'])
        self.assertEqual({'contents': 'read'}, document['permissions'])
        self.assertEqual(['authorize', 'extract'], list(document['jobs']))
        authorize = document['jobs']['authorize']
        self.assertEqual('Authorize dispatch', authorize['name'])
        self.assertEqual('ubuntu-24.04', authorize['runs-on'])
        self.assertEqual('5', authorize['timeout-minutes'])
        self.assertNotIn('environment', authorize)
        self.assertEqual({'actions': 'read', 'contents': 'read', 'issues': 'read'}, authorize['permissions'])
        self.assertEqual({'authorized_attempt': '${{ steps.budget.outputs.authorized_attempt }}'}, authorize['outputs'])
        self.assertEqual(['checkout', 'budget'], [step['id'] for step in authorize['steps']])
        self.assertIn('--workflow c18-attribution-extract.yml', authorize['steps'][1]['run'])
        job = document['jobs']['extract']
        self.assertEqual(['authorize'], job['needs'])
        self.assertEqual('needs.authorize.outputs.authorized_attempt == github.run_attempt', job['if'])
        self.assertEqual({'contents': 'read', 'id-token': 'write', 'actions': 'read'}, job['permissions'])
        self.assertEqual('${{ vars.PARCHWELL_RUNNER_LABEL }}', job['runs-on'])
        self.assertEqual('parchwell-scenarios', job['environment'])
        self.assertEqual('30', job['timeout-minutes'])
        self.assertEqual(['guard', 'checkout', 'login', 'azure_session', 'extract', 'upload'], [step['id'] for step in job['steps']])
        uses = {step['id']: step['uses'] for step in job['steps'] if 'uses' in step}
        self.assertEqual({'checkout': 'actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1',
                          'login': 'azure/login@7184910d9eb2b1c5e48f7073824a90609bb9b6d6',
                          'upload': 'actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02'}, uses)

    def test_guard_and_session_steps_match_scenario_workflow(self):
        def steps(path, job_name=None):
            document = yaml.load((ROOT / path).read_text(), Loader=yaml.BaseLoader)
            job = document['jobs'][job_name] if job_name else next(iter(document['jobs'].values()))
            return {step['id']: step for step in job['steps'] if 'id' in step}
        own, scenario = steps('.github/workflows/c18-attribution-extract.yml', 'extract'), steps('.github/workflows/scenario.yml', 'probe')
        self.assertEqual(scenario['azure_session'], own['azure_session'])
        self.assertEqual(scenario['guard']['run'], own['guard']['run'])


class ExtractTests(unittest.TestCase):
    def assert_fails(self, fixture, reason):
        got, names = fixture.run()
        self.assertEqual(reason, got)
        self.assertEqual([], names)

    def test_manifest_hash_mismatch(self):
        fixture = Fixture()
        good = fixture.manifest_bytes()
        with mock.patch.object(module, 'MANIFESTS', {'C0': (1, sha(good))}), mock.patch.object(module, 'OBJECTS', fixture.table()):
            fixture.served['manifest'] = good[:-1] + (b'X' if good[-1:] != b'X' else b'Y')
            with tempfile.TemporaryDirectory() as directory:
                out = Path(directory) / 'out'
                with self.assertRaises(module.Failure) as raised:
                    module.extract(out, fetch=fixture.fetch, command=fixture.command)
                self.assertEqual('manifest_hash_mismatch', raised.exception.reason)
                self.assertFalse(out.exists())

    def test_container_not_run_evidence(self):
        fixture = Fixture()
        fixture.manifest['destination']['container'] = 'other'
        self.assert_fails(fixture, 'manifest_destination_invalid')

    def test_account_host_invalid(self):
        fixture = Fixture()
        fixture.manifest['destination']['account_host'] = 'evil.example.com'
        self.assert_fails(fixture, 'manifest_destination_invalid')

    def test_account_host_boundary(self):
        ok = Fixture()
        ok.manifest['destination']['account_host'] = 'a' * 24 + '.blob.core.windows.net'
        self.assertEqual((None, ['c18-attribution-rows.json', 'extract-receipt.json']), ok.run())
        self.assertIn('--account-name', ok.calls[0])
        self.assertEqual('a' * 24, ok.calls[0][ok.calls[0].index('--account-name') + 1])
        bad = Fixture()
        bad.manifest['destination']['account_host'] = 'a' * 25 + '.blob.core.windows.net'
        self.assert_fails(bad, 'manifest_destination_invalid')

    def test_object_missing(self):
        fixture = Fixture()
        del fixture.manifest['objects'][1]
        self.assert_fails(fixture, 'manifest_object_mismatch')

    def test_object_gap_code(self):
        fixture = Fixture()
        fixture.manifest['objects'][0]['gap_code'] = 'x'
        self.assert_fails(fixture, 'manifest_object_mismatch')

    def test_download_fails(self):
        fixture = Fixture()
        fixture.fail = True
        self.assert_fails(fixture, 'object_download_failed')

    def test_object_hash_mismatch(self):
        fixture = Fixture()
        data = fixture.objects[WITNESS_NAME]
        fixture.served[WITNESS_NAME] = data[:-2] + b'X\n'
        self.assert_fails(fixture, 'object_hash_mismatch')

    def test_object_size_mismatch(self):
        fixture = Fixture()
        fixture.served[RESULT_NAME] = fixture.objects[RESULT_NAME] + b' '
        self.assert_fails(fixture, 'object_hash_mismatch')

    def test_object_parse_failed(self):
        fixture = Fixture()
        fixture.objects[SUBJECT_NAME] = b'{\n'
        fixture.manifest['objects'][0].update(bytes=2, sha256=sha(b'{\n'))
        self.assert_fails(fixture, 'object_parse_failed')

    def test_projection(self):
        fixture = Fixture()
        self.assertEqual((None, ['c18-attribution-rows.json', 'extract-receipt.json']), fixture.run())
        repeat = fixture.documents['c18-attribution-rows.json']['repeats'][0]
        self.assertEqual(['phase', 'repeat', 'partitions', 'subject', 'witness'], list(repeat))
        self.assertEqual([{'partition': 4, 'start': 10, 'end': 16, 'observed': 16}], repeat['partitions'])
        self.assertEqual(['processed', 'commit', 'partition_event', 'stop_observed'], [row['kind'] for row in repeat['subject']])
        self.assertEqual([['row_sequence', 'kind', 'partition', 'offset', 'processing_started_utc', 'processing_ended_utc'],
                          ['row_sequence', 'kind', 'error_code', 'offsets', 'event_utc'],
                          ['row_sequence', 'kind', 'event', 'partitions', 'event_utc'],
                          ['row_sequence', 'kind', 'event_utc']], [list(row) for row in repeat['subject']])
        self.assertEqual(['topic', 'partition', 'offset', 'error_code'], list(repeat['subject'][1]['offsets'][0]))
        self.assertEqual(1, len(repeat['witness']))
        receipt = fixture.documents['extract-receipt.json']
        self.assertEqual([(6, 4), (1, 1)], [(o['rows_read'], o['rows_kept']) for o in receipt['objects'][:2]])
        self.assertEqual(['schema_version', 'kind', 'github_run_id', 'github_run_attempt', 'source_commit', 'source_run_id',
                          'manifests', 'objects'], list(receipt))
        self.assertTrue(fixture.texts['c18-attribution-rows.json'].endswith('}\n'))
        for text in fixture.texts.values():
            text.encode('ascii')

    def test_out_contents(self):
        fixture = Fixture()
        self.assertEqual((None, ['c18-attribution-rows.json', 'extract-receipt.json']), fixture.run())

    def test_az_arguments(self):
        fixture = Fixture()
        fixture.run()
        self.assertEqual(3, len(fixture.calls))
        for call, name in zip(fixture.calls, (SUBJECT_NAME, WITNESS_NAME, RESULT_NAME)):
            self.assertEqual(['az', 'storage', 'blob', 'download', '--account-name', ACCOUNT, '--container-name', 'run-evidence',
                              '--name', name, '--file', call[call.index('--file') + 1], '--auth-mode', 'login',
                              '--only-show-errors'], call)

    def test_main_prints_reason_and_exits_one(self):
        with mock.patch.object(module, 'extract', side_effect=module.Failure('object_parse_failed')), \
                mock.patch('sys.stderr', new_callable=io.StringIO) as stderr:
            self.assertEqual(1, module.main(['--out', '/nonexistent/x']))
        self.assertEqual('c18_attribution_extract_failed reason=object_parse_failed\n', stderr.getvalue())

    def test_pinned_table_shape(self):
        self.assertEqual(18, len(module.OBJECTS))
        self.assertEqual({('C0', 1)} | {('C1', r) for r in range(1, 6)}, {(o[0], o[1]) for o in module.OBJECTS})
        self.assertEqual(3, sum(1 for o in module.OBJECTS if o[0] == 'C0'))
        self.assertEqual(['subject', 'witness', 'result'], sorted({o[2] for o in module.OBJECTS}, key=['subject', 'witness', 'result'].index))
        self.assertEqual('46239450604', module.SOURCE_RUN_ID)
