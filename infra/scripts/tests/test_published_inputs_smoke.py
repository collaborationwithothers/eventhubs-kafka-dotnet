"""Offline checks for the published-inputs smoke (issue 344)."""
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock
import zipfile

import yaml

ROOT = Path(__file__).resolve().parents[3]
WORKFLOW = ROOT / '.github/workflows/published-inputs-smoke.yml'
_spec = importlib.util.spec_from_file_location('published_inputs_smoke', ROOT / 'infra/scripts/rejudge/smoke.py')
module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(module)

# The start of each text the Azure CLI 2.92.0 prints in place of a storage error code (smoke.CLI_TEXTS has the source).
CLI_ERRORS = {
    'AuthorizationPermissionMismatch': '\nYou do not have the required permissions needed to perform this operation.\n'
                                       'Depending on your operation, you may need to be assigned one of the following roles:\n',
    'AuthorizationFailure': '\nThe request may be blocked by network rules of storage account. Please check network rule set using '
                            "'az storage account show -n accountname --query networkRuleSet'.\n",
    'AuthenticationFailed': '\nAuthentication failure. This may be caused by either invalid account key, connection string or sas '
                            'token value provided for your storage account.\n',
}
OLD = {'v1/a': b'first\n', 'v1/b': b'second\n'}
SAMPLES = tuple((scenario, 'C0', name, len(OLD[name]), hashlib.sha256(OLD[name]).hexdigest())
                for scenario, name in (('S1', 'v1/a'), ('S2', 'v1/b')))
MANIFEST = json.dumps({'destination': {'container': 'run-evidence', 'account_host': 'stfixture01.blob.core.windows.net'}}).encode()


class FakeStorage:
    """Two containers. `errors` maps an action to the error text that call returns."""

    def __init__(self):
        self.blobs = {('run-evidence', name): data for name, data in OLD.items()}
        self.errors = {}
        self.accept_overwrite = False
        self.calls = []

    def __call__(self, arguments):
        self.calls.append(arguments)
        option = lambda name: arguments[arguments.index(name) + 1]
        action, key = arguments[3], (option('--container-name'), option('--name'))
        if action in self.errors:
            return 1, self.errors[action]
        if action == 'upload':
            if key in self.blobs and not self.accept_overwrite:
                return 1, 'The specified blob already exists.\nErrorCode:BlobAlreadyExists'
            self.blobs[key] = Path(option('--file')).read_bytes()
        elif key not in self.blobs:
            return 1, 'ErrorCode:BlobNotFound'
        elif action == 'download':
            Path(option('--file')).write_bytes(self.blobs[key])
        elif action == 'delete':
            del self.blobs[key]
        return 0, ''


def fetch(_, content=MANIFEST):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w') as archive:
        archive.writestr('archive-manifest.json', content)
    return buffer.getvalue()


class SmokeTests(unittest.TestCase):
    def setUp(self):
        self.storage = FakeStorage()

    def run_smoke(self, free=module.MINIMUM_FREE_BYTES, fetch=fetch, digest=hashlib.sha256(MANIFEST).hexdigest()):
        environment = {'GITHUB_RUN_ID': '42', 'GITHUB_RUN_ATTEMPT': '1', 'GITHUB_SHA': 'a' * 40}
        with tempfile.TemporaryDirectory() as spool, mock.patch.dict('os.environ', environment), \
                mock.patch.object(module, 'SAMPLES', SAMPLES), mock.patch.object(module, 'ACCOUNT_MANIFEST', (1, digest)):
            report = module.run(spool, fetch=fetch, command=self.storage, free_bytes=free)
        return report, {item['name']: item['reason'] for item in report['checks'] if not item['passed']}

    def test_all_checks_pass_and_the_synthetic_blob_is_deleted(self):
        report, failed = self.run_smoke()
        self.assertEqual({}, failed)
        self.assertTrue(report['passed'])
        self.assertEqual(['free_disk_space', 'archive_account', 'create', 'second_create_refused', 'content_unchanged', 'delete',
                          'old_input_S1_C0', 'old_input_S2_C0'], [item['name'] for item in report['checks']])
        self.assertEqual({('run-evidence', name) for name in OLD}, set(self.storage.blobs))

    def test_writes_and_deletes_only_its_own_blob(self):
        self.run_smoke()
        changed = {(call[call.index('--container-name') + 1], call[call.index('--name') + 1])
                   for call in self.storage.calls if call[3] in ('upload', 'delete')}
        self.assertEqual({('published-inputs', 'smoke/42-1.json')}, changed)
        for call in self.storage.calls:
            self.assertEqual('stfixture01', call[call.index('--account-name') + 1])
            self.assertEqual('login', call[call.index('--auth-mode') + 1])
            if call[3] == 'upload':
                self.assertEqual(['*', 'false'], [call[call.index(name) + 1] for name in ('--if-none-match', '--overwrite')])

    def test_missing_container_skips_its_checks_and_still_reads_the_old_inputs(self):
        self.storage.errors['upload'] = 'ErrorCode:ContainerNotFound'
        report, failed = self.run_smoke()
        self.assertEqual({'create': 'create_failed_ContainerNotFound'}, failed)
        self.assertFalse(report['passed'])
        self.assertEqual(5, len(report['checks']))

    def test_an_accepted_second_create_fails_and_the_blob_is_still_deleted(self):
        self.storage.accept_overwrite = True
        _, failed = self.run_smoke()
        self.assertEqual({'second_create_refused': 'second_create_accepted', 'content_unchanged': 'content_mismatch'}, failed)
        self.assertNotIn(('published-inputs', 'smoke/42-1.json'), self.storage.blobs)

    def test_a_second_create_that_fails_for_another_reason_is_not_a_refusal(self):
        real = self.storage.__call__
        uploads = []

        def command(arguments):
            if arguments[3] == 'upload':
                uploads.append(1)
                if len(uploads) == 2:
                    return 1, CLI_ERRORS['AuthorizationPermissionMismatch']
            return real(arguments)
        self.storage = command
        _, failed = self.run_smoke()
        self.assertEqual({'second_create_refused': 'second_create_failed_AuthorizationPermissionMismatch'}, failed)

    def test_the_cli_texts_without_a_code_are_named(self):
        for word, text in CLI_ERRORS.items():
            with self.subTest(word=word):
                self.storage = FakeStorage()
                self.storage.errors['upload'] = text
                report, failed = self.run_smoke()
                self.assertEqual({'create': 'create_failed_' + word}, failed)
                self.assertNotIn('delete', [item['name'] for item in report['checks']])

    def test_an_uncertain_create_is_followed_by_a_delete(self):
        for code, error, reason in ((module.TIMED_OUT, '', 'create_failed_timed_out'), (1, '', 'create_failed_unrecognized'),
                                    (1, 'ErrorCode:BlobAlreadyExists', 'create_failed_BlobAlreadyExists'),
                                    (1, 'ErrorCode:ConditionNotMet', 'create_failed_ConditionNotMet')):
            for stored in (True, False):
                with self.subTest(reason=reason, stored=stored):
                    storage = FakeStorage()

                    def command(arguments):
                        if arguments[3] != 'upload':
                            return storage(arguments)
                        if stored:
                            storage(arguments)
                        return code, error
                    self.storage = command
                    report, failed = self.run_smoke()
                    self.assertEqual({'create': reason}, failed)
                    self.assertIn('delete', [item['name'] for item in report['checks']])
                    self.assertNotIn(('published-inputs', 'smoke/42-1.json'), storage.blobs)

    def test_a_delete_after_a_good_create_must_find_the_blob(self):
        self.storage.errors['delete'] = 'ErrorCode:BlobNotFound'
        self.assertEqual({'delete': 'delete_failed_BlobNotFound'}, self.run_smoke()[1])

    def test_an_uncertain_create_with_a_refused_delete_reports_both(self):
        self.storage.errors.update(upload='', delete=CLI_ERRORS['AuthorizationPermissionMismatch'])
        self.assertEqual({'create': 'create_failed_unrecognized', 'delete': 'delete_failed_AuthorizationPermissionMismatch'},
                         self.run_smoke()[1])

    def test_both_storage_codes_for_an_existing_blob_count_as_a_refusal(self):
        for word in ('BlobAlreadyExists', 'ConditionNotMet'):
            with self.subTest(word=word):
                smoke = module.Smoke('stfixture01', tempfile.gettempdir(), lambda _: (1, 'ErrorCode:' + word))
                with mock.patch.object(smoke, 'create', return_value=(1, 'ErrorCode:' + word)):
                    smoke.check_second_create('smoke/42-1.json')

    def test_a_refused_delete_fails(self):
        self.storage.errors['delete'] = 'secret text that must not be published'
        report, failed = self.run_smoke()
        self.assertEqual({'delete': 'delete_failed_unrecognized'}, failed)
        self.assertNotIn('secret text', json.dumps(report))

    def test_a_missing_or_changed_old_input_fails_by_name(self):
        del self.storage.blobs['run-evidence', 'v1/a']
        self.storage.blobs['run-evidence', 'v1/b'] = b'sEcond\n'
        _, failed = self.run_smoke()
        self.assertEqual({'old_input_S1_C0': 'download_failed_BlobNotFound', 'old_input_S2_C0': 'content_mismatch'}, failed)

    def test_disk_space_boundary(self):
        limit = module.MINIMUM_FREE_BYTES
        self.assertEqual({'free_disk_space': 'disk_space_low'}, self.run_smoke(free=limit - 1)[1])
        self.assertEqual({}, self.run_smoke(free=limit)[1])
        self.assertEqual({}, self.run_smoke(free=limit + 1)[1])

    def test_an_untrusted_manifest_stops_every_azure_call(self):
        def unavailable(_):
            raise module._extract.Failure('manifest_hash_mismatch')
        for options, reason in (({'digest': '0' * 64}, 'manifest_hash_mismatch'), ({'fetch': unavailable}, 'manifest_unavailable'),
                                ({'fetch': lambda _: b'not a zip'}, 'manifest_unavailable')):
            with self.subTest(reason=reason):
                report, failed = self.run_smoke(**options)
                self.assertEqual({'archive_account': reason}, failed)
                self.assertFalse(report['passed'])
        self.assertEqual([], self.storage.calls)

    def test_a_manifest_with_another_destination_is_refused(self):
        other = MANIFEST.replace(b'stfixture01.blob.core.windows.net', b'example.org')
        _, failed = self.run_smoke(fetch=lambda _: fetch(_, other), digest=hashlib.sha256(other).hexdigest())
        self.assertEqual({'archive_account': 'manifest_destination_invalid'}, failed)

    def test_main_writes_the_report_and_exits_one_on_a_failed_check(self):
        for passed, code in ((True, 0), (False, 1)):
            report = {'passed': passed, 'checks': [{'name': 'create', 'passed': passed, 'reason': None, 'seconds': 0.1}]}
            with tempfile.TemporaryDirectory() as out, mock.patch.object(module, 'run', return_value=report) as run, \
                    mock.patch('builtins.print'), mock.patch.dict('os.environ', {'RUNNER_TEMP': out}):
                self.assertEqual(code, module.main(['--out', out]))
                self.assertEqual(Path(out), Path(run.call_args.args[0]).parent)
                self.assertEqual(report, json.loads((Path(out) / 'published-inputs-smoke.json').read_text()))

    def test_a_call_that_times_out_fails(self):
        with mock.patch.object(module, 'CALL_SECONDS', 0.05):
            self.assertEqual((module.TIMED_OUT, ''), module.run_az(['sleep', '5']))

    def test_the_samples_cover_the_older_results(self):
        results = ('C01', 'C02', 'C03', 'C04', 'C06', 'C07', 'C10', 'C14', 'C18', 'K02', 'K03')
        self.assertEqual({(result, phase) for result in results for phase in ('C0', 'C1')}, {item[:2] for item in module.SAMPLES})
        self.assertEqual(22, len(module.SAMPLES))
        for scenario, phase, name, size, digest in module.SAMPLES:
            self.assertRegex(name, rf'^v1/[0-9a-f]{{40}}/\d+/1/{scenario.lower()}-\d+-1/{phase}/objects/consumer-record/')
            self.assertGreater(size, 0)
            self.assertRegex(digest, r'^[0-9a-f]{64}$')


class WorkflowTests(unittest.TestCase):
    def test_manual_only_with_the_shared_guard_and_session(self):
        def load(name):
            return yaml.load((ROOT / '.github/workflows' / name).read_text(), Loader=yaml.BaseLoader)
        document, pattern = load(WORKFLOW.name), load('c18-attribution-extract.yml')
        self.assertEqual('Published inputs smoke issue #${{ inputs.issue_number }}', document['run-name'])
        self.assertEqual(
            {'workflow_dispatch': {'inputs': {'issue_number': {
                'description': 'Authorizing GitHub issue number', 'type': 'string', 'required': 'true'}}}},
            document['on'])
        self.assertEqual({'contents': 'read'}, document['permissions'])
        self.assertEqual(['authorize', 'smoke'], list(document['jobs']))
        authorize = document['jobs']['authorize']
        self.assertEqual('Authorize dispatch', authorize['name'])
        self.assertEqual('ubuntu-24.04', authorize['runs-on'])
        self.assertEqual('5', authorize['timeout-minutes'])
        self.assertNotIn('environment', authorize)
        self.assertEqual({'actions': 'read', 'contents': 'read', 'issues': 'read'}, authorize['permissions'])
        self.assertEqual({'authorized_attempt': '${{ steps.budget.outputs.authorized_attempt }}'}, authorize['outputs'])
        self.assertEqual(['checkout', 'budget'], [step['id'] for step in authorize['steps']])
        self.assertIn('--workflow published-inputs-smoke.yml', authorize['steps'][1]['run'])
        job, extract = document['jobs']['smoke'], pattern['jobs']['extract']
        self.assertEqual(['authorize'], job['needs'])
        self.assertEqual('needs.authorize.outputs.authorized_attempt == github.run_attempt', job['if'])
        self.assertEqual({'contents': 'read', 'id-token': 'write', 'actions': 'read'}, job['permissions'])
        self.assertEqual('parchwell-scenarios', job['environment'])
        self.assertEqual(['guard', 'checkout', 'login', 'azure_session', 'smoke', 'upload'], [step['id'] for step in job['steps']])
        self.assertEqual(extract['steps'][:4], job['steps'][:4])
        self.assertEqual(extract['env'], job['env'])
        self.assertNotIn('PARCHWELL_PERSISTENT_OUTPUTS', WORKFLOW.read_text())
