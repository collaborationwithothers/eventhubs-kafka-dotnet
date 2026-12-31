"""Offline checks for the manual C06 static smoke workflow (plan c06-static-smoke, requirements R1 to R3)."""
import copy
import os
from pathlib import Path
import subprocess
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[3]
WORKFLOW = ROOT / '.github/workflows/c06-static-smoke.yml'
C18_WORKFLOW = ROOT / '.github/workflows/c18-stop-smoke.yml'
SYNTHETIC_UUID = '00000000-0000-0000-0000-000000000001'
SMOKE_STEPS = ('guard checkout - tools - prepare login azure_session images cluster_init start cluster_plan cluster_apply '
               'ephemeral_init ephemeral_plan ephemeral_apply dns credentials namespace smoke_run collect upload_smoke '
               'delete_workload destroy report').split()
WORKLOAD_STEPS = ('images cluster_init start cluster_plan cluster_apply ephemeral_init ephemeral_plan ephemeral_apply dns '
                  'credentials namespace smoke_run collect upload_smoke delete_workload destroy')
INPUT = {'description': 'Confirm the C06 static-membership smoke, which applies and destroys the ephemeral environment',
         'type': 'boolean', 'required': 'true', 'default': 'false'}


def load(path=WORKFLOW):
    return yaml.load(path.read_text(), Loader=yaml.BaseLoader)


class GuardTests(unittest.TestCase):
    def test_guard_refuses_without_confirmation_or_main(self):
        steps = {step.get('id'): step for step in load()['jobs']['smoke']['steps'] if step.get('id')}
        script = steps['guard']['run']

        def run(ref, confirmed, identifier):
            environment = {'PATH': os.environ['PATH'], 'GITHUB_REF': ref, 'PARCHWELL_CONFIRM_STATIC_SMOKE': confirmed,
                           'AZURE_CLIENT_ID': identifier, 'AZURE_TENANT_ID': identifier, 'AZURE_SUBSCRIPTION_ID': identifier}
            return subprocess.run(['bash', '-c', script], env=environment, capture_output=True).returncode

        self.assertNotEqual(0, run('refs/heads/main', 'false', SYNTHETIC_UUID))
        self.assertNotEqual(0, run('refs/heads/x', 'true', SYNTHETIC_UUID))
        self.assertEqual(0, run('refs/heads/main', 'true', SYNTHETIC_UUID))
        self.assertNotEqual(0, run('refs/heads/main', 'true', 'not-a-uuid'))


class ShapeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.document = load()
        cls.smoke = cls.document['jobs']['smoke']
        cls.stop = cls.document['jobs']['stop']
        cls.steps = {step.get('id'): step for step in cls.smoke['steps'] if step.get('id')}

    def test_differs_from_c18_only_as_planned(self):
        expected = copy.deepcopy(load(C18_WORKFLOW))
        expected['name'] = 'C06 static smoke'
        expected['run-name'] = 'C06 static smoke issue #${{ inputs.issue_number }}'
        expected['on']['workflow_dispatch']['inputs'] = {
            'issue_number': {'description': 'Authorizing GitHub issue number', 'type': 'string', 'required': 'true'},
            'confirm_static_smoke': dict(INPUT)}
        expected['jobs']['authorize']['steps'][1]['run'] = expected['jobs']['authorize']['steps'][1]['run'].replace('c18-stop-smoke.yml', 'c06-static-smoke.yml')
        smoke = expected['jobs']['smoke']
        environment = smoke['env']
        environment.pop('PARCHWELL_CONFIRM_STOP_SMOKE')
        environment.update({'PARCHWELL_SCENARIO': 'C06', 'PARCHWELL_PHASE': 'C1', 'PARCHWELL_CONFIGURATION': 'C1',
                            'PARCHWELL_PURPOSE': 'c06_static_smoke',
                            'PARCHWELL_CONFIRM_STATIC_SMOKE': "${{ inputs.confirm_static_smoke && 'true' || 'false' }}"})
        steps = {step.get('id'): step for step in smoke['steps'] if step.get('id')}
        steps['guard']['run'] = steps['guard']['run'].replace('PARCHWELL_CONFIRM_STOP_SMOKE', 'PARCHWELL_CONFIRM_STATIC_SMOKE')
        steps['prepare']['run'] = 'bash infra/scripts/phase/phase.sh prepare-c06-static-smoke'
        steps['smoke_run']['name'] = 'Run the three static-membership trials'
        steps['smoke_run']['run'] = 'bash infra/scripts/phase/phase.sh run-c06-static-smoke'
        steps['collect']['name'] = 'Collect the static smoke evidence'
        steps['collect']['run'] = 'bash infra/scripts/phase/phase.sh collect-c06-static-smoke'
        steps['upload_smoke']['name'] = 'Upload the static smoke evidence'
        steps['upload_smoke']['with']['name'] = 'c06-static-smoke-${{ github.run_id }}-${{ github.run_attempt }}'
        steps['upload_smoke']['with']['path'] = '${{ env.PARCHWELL_ARTIFACT_DIRECTORY }}/c06-static-smoke'
        expected['jobs']['stop']['env'].update({'PARCHWELL_SCENARIO': 'C06', 'PARCHWELL_PHASE': 'C1'})
        self.assertEqual(expected, self.document)
        self.assertEqual(len(C18_WORKFLOW.read_text().splitlines()), len(WORKFLOW.read_text().splitlines()))

    def test_trigger_env_and_commands(self):
        document = self.document
        self.assertEqual('C06 static smoke issue #${{ inputs.issue_number }}', document['run-name'])
        self.assertEqual({'workflow_dispatch': {'inputs': {
            'issue_number': {'description': 'Authorizing GitHub issue number', 'type': 'string', 'required': 'true'},
            'confirm_static_smoke': INPUT}}}, document['on'])
        self.assertEqual({'contents': 'read'}, document['permissions'])
        self.assertEqual({'group': 'parchwell-ephemeral', 'queue': 'max', 'cancel-in-progress': 'false'}, document['concurrency'])
        self.assertEqual(['authorize', 'smoke', 'stop'], list(document['jobs']))
        self.assertEqual({'contents': 'read', 'id-token': 'write'}, self.smoke['permissions'])
        self.assertEqual({'contents': 'read', 'id-token': 'write'}, self.stop['permissions'])
        self.assertEqual(['authorize'], self.smoke['needs'])
        self.assertEqual('needs.authorize.outputs.authorized_attempt == github.run_attempt', self.smoke['if'])
        self.assertEqual(SMOKE_STEPS, [step.get('id', '-') for step in self.smoke['steps']])
        self.assertEqual(('parchwell-scenarios', 'parchwell-sweeper'), (self.smoke['environment'], self.stop['environment']))
        self.assertEqual(('360', '360'), (self.smoke['timeout-minutes'], self.stop['timeout-minutes']))
        self.assertEqual(['authorize', 'smoke'], self.stop['needs'])
        self.assertEqual("always() && needs.authorize.result == 'success' && needs.authorize.outputs.authorized_attempt == github.run_attempt", self.stop['if'])
        environment = self.smoke['env']
        for key, value in {'PARCHWELL_SCENARIO': 'C06', 'PARCHWELL_PHASE': 'C1', 'PARCHWELL_CONFIGURATION': 'C1',
                           'PARCHWELL_RUN_KIND': 'smoke', 'PARCHWELL_PURPOSE': 'c06_static_smoke',
                           'PARCHWELL_CONFIRM_STATIC_SMOKE': "${{ inputs.confirm_static_smoke && 'true' || 'false' }}"}.items():
            self.assertEqual(value, environment[key], key)
        self.assertNotIn('PARCHWELL_CONFIRM_STOP_SMOKE', environment)
        self.assertEqual(('C06', 'C1'), (self.stop['env']['PARCHWELL_SCENARIO'], self.stop['env']['PARCHWELL_PHASE']))
        upload = self.steps['upload_smoke']
        self.assertEqual("always() && steps.prepare.outcome == 'success'", upload['if'])
        self.assertEqual('5', upload['timeout-minutes'])
        self.assertEqual({'name': 'c06-static-smoke-${{ github.run_id }}-${{ github.run_attempt }}',
                          'path': '${{ env.PARCHWELL_ARTIFACT_DIRECTORY }}/c06-static-smoke', 'retention-days': '90',
                          'if-no-files-found': 'error'}, upload['with'])
        self.assertEqual(WORKLOAD_STEPS, self.steps['report']['env']['WORKLOAD_STEPS'])
        for step, command in (('prepare', 'prepare-c06-static-smoke'), ('smoke_run', 'run-c06-static-smoke'),
                              ('collect', 'collect-c06-static-smoke')):
            self.assertEqual(f'bash infra/scripts/phase/phase.sh {command}', self.steps[step]['run'])
        self.assertEqual('Run the three static-membership trials', self.steps['smoke_run']['name'])
        self.assertEqual('Collect the static smoke evidence', self.steps['collect']['name'])
        self.assertEqual("always() && steps.prepare.outcome == 'success'", self.steps['collect']['if'])
        self.assertNotIn('pull_request', WORKFLOW.read_text())
        commands = '\n'.join(step.get('run', '') for step in self.smoke['steps'])
        for forbidden in ('judge', 'run-repeats', 'candidate', 'archive', 'loadgen', 'verifier'):
            self.assertNotIn(forbidden, commands)


if __name__ == '__main__':
    unittest.main()
