"""Offline checks for the manual C14 fencing smoke workflow (plan c14-fencing-smoke, pull request c14-smoke-workflow, requirement R3-1 to R3-3)."""
import copy
import os
from pathlib import Path
import subprocess
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[3]
WORKFLOW = ROOT / '.github/workflows/c14-fencing-smoke.yml'
C06_WORKFLOW = ROOT / '.github/workflows/c06-static-smoke.yml'
SYNTHETIC_UUID = '00000000-0000-0000-0000-000000000001'
SMOKE_STEPS = ('guard checkout rehearsal - tools - prepare login azure_session images cluster_init start cluster_plan '
               'cluster_apply ephemeral_init ephemeral_plan ephemeral_apply dns credentials namespace smoke_run collect '
               'upload_smoke delete_workload destroy report').split()
INPUT = {'description': 'Confirm the C14 fencing smoke, which applies and destroys the ephemeral environment',
         'type': 'boolean', 'required': 'true', 'default': 'false'}
REHEARSAL_STEP = {'name': 'Require a passing rehearsal of this commit', 'id': 'rehearsal', 'shell': 'bash',
                  'env': {'QUALIFIED_PROOF': '${{ needs.authorize.outputs.proof }}',
                          'QUALIFIED_ROUTE': '${{ needs.authorize.outputs.route_sha256 }}',
                          'DISPATCH_INPUTS': '${{ toJSON(inputs) }}', 'PARCHWELL_SCENARIO': 'C14'},
                  'run': 'python3 infra/scripts/phase/phase.py require-combined'}
# A step that installs a tool, logs in, or applies infrastructure: the rehearsal step must come before each.
REACHING_STEPS = {'-', 'tools', 'prepare', 'login', 'azure_session', 'images', 'cluster_init', 'start', 'cluster_plan', 'cluster_apply',
                  'ephemeral_init', 'ephemeral_plan', 'ephemeral_apply'}


def load(path=WORKFLOW):
    return yaml.load(path.read_text(), Loader=yaml.BaseLoader)


class GuardTests(unittest.TestCase):
    # T3-1 (R3-1)
    def test_guard_refuses_without_confirmation_or_main(self):
        steps = {step.get('id'): step for step in load()['jobs']['smoke']['steps'] if step.get('id')}
        script = steps['guard']['run']

        def run(ref, confirmed, identifier):
            environment = {'PATH': os.environ['PATH'], 'GITHUB_REF': ref, 'PARCHWELL_CONFIRM_FENCING_SMOKE': confirmed,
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

    # T3-2 (R3-2)
    def test_differs_from_c06_only_as_planned(self):
        expected = copy.deepcopy(load(C06_WORKFLOW))
        expected['name'] = 'C14 fencing smoke'
        expected['run-name'] = 'V2 C14 fencing smoke issue #${{ inputs.issue_number }}'
        expected['on']['workflow_dispatch']['inputs'] = {
            'issue_number': {'description': 'Authorizing GitHub issue number', 'type': 'string', 'required': 'true'},
            'confirm_fencing_smoke': dict(INPUT)}
        # C06 remains ungated. Compare the two new jobs with the staged scenario
        # jobs, omitting only their scenario-specific arguments and inputs.
        scenario = load(WORKFLOW.with_name('scenario.yml'))
        for job in ('qualify', 'authorize'):
            expected['jobs'][job] = scenario['jobs'][job]
            gate = next(step for step in expected['jobs'][job]['steps'] if step.get('id') in ('preflight', 'budget'))
            del gate['env']['SCENARIO'], gate['env']['RUN_KIND']
            gate['run'] = gate['run'].replace('scenario.yml', 'c14-fencing-smoke.yml').replace(
                ' --scenario "$SCENARIO" --run-kind "$RUN_KIND"', '')
        smoke = expected['jobs']['smoke']
        smoke['permissions'] = {'actions': 'read', 'contents': 'read', 'id-token': 'write'}
        environment = smoke['env']
        environment.pop('PARCHWELL_CONFIRM_STATIC_SMOKE')
        environment.update({'PARCHWELL_PURPOSE': 'c14_fencing_smoke',
                            'PARCHWELL_CONFIRM_FENCING_SMOKE': "${{ inputs.confirm_fencing_smoke && 'true' || 'false' }}"})
        steps = {step.get('id'): step for step in smoke['steps'] if step.get('id')}
        steps['guard']['run'] = steps['guard']['run'].replace('PARCHWELL_CONFIRM_STATIC_SMOKE', 'PARCHWELL_CONFIRM_FENCING_SMOKE')
        steps['prepare']['run'] = 'bash infra/scripts/phase/phase.sh prepare-c14-fencing-smoke'
        steps['smoke_run']['name'] = 'Run the three fencing trials'
        steps['smoke_run']['run'] = 'bash infra/scripts/phase/phase.sh run-c14-fencing-smoke'
        steps['collect']['name'] = 'Collect the fencing smoke evidence'
        steps['collect']['run'] = 'bash infra/scripts/phase/phase.sh collect-c14-fencing-smoke'
        steps['upload_smoke']['name'] = 'Upload the fencing smoke evidence'
        steps['upload_smoke']['with']['name'] = 'c14-fencing-smoke-${{ github.run_id }}-${{ github.run_attempt }}'
        steps['upload_smoke']['with']['path'] = '${{ env.PARCHWELL_ARTIFACT_DIRECTORY }}/c14-fencing-smoke'
        steps['report']['env']['REQUIRED_STEPS'] = 'guard checkout rehearsal tools prepare azure_session'
        smoke['steps'].insert(2, copy.deepcopy(REHEARSAL_STEP))
        self.assertEqual(expected, self.document)
        self.assertEqual(SMOKE_STEPS, [step.get('id', '-') for step in self.smoke['steps']])

    def test_trigger_and_safety_shape(self):
        document = self.document
        self.assertEqual('V2 C14 fencing smoke issue #${{ inputs.issue_number }}', document['run-name'])
        self.assertEqual({'workflow_dispatch': {'inputs': {
            'issue_number': {'description': 'Authorizing GitHub issue number', 'type': 'string', 'required': 'true'},
            'confirm_fencing_smoke': INPUT}}}, document['on'])
        self.assertEqual({'contents': 'read'}, document['permissions'])
        self.assertEqual({'actions': 'read', 'contents': 'read', 'id-token': 'write'}, self.smoke['permissions'])
        self.assertEqual(['actions', 'contents', 'id-token'], list(self.smoke['permissions']))
        self.assertEqual({'contents': 'read', 'id-token': 'write'}, self.stop['permissions'])
        self.assertEqual({'group': 'parchwell-ephemeral', 'queue': 'max', 'cancel-in-progress': 'false'}, document['concurrency'])
        self.assertEqual(['qualify', 'authorize', 'smoke', 'stop'], list(document['jobs']))
        self.assertEqual(['authorize'], self.smoke['needs'])
        self.assertEqual('needs.authorize.outputs.authorized_attempt == github.run_attempt', self.smoke['if'])
        self.assertEqual(['authorize', 'smoke'], self.stop['needs'])
        self.assertEqual("always() && needs.authorize.result == 'success' && needs.authorize.outputs.authorized_attempt == github.run_attempt", self.stop['if'])
        self.assertEqual(('parchwell-scenarios', 'parchwell-sweeper'), (self.smoke['environment'], self.stop['environment']))
        self.assertEqual(('360', '360'), (self.smoke['timeout-minutes'], self.stop['timeout-minutes']))
        environment = self.smoke['env']
        for key, value in {'PARCHWELL_SCENARIO': 'C06', 'PARCHWELL_PHASE': 'C1', 'PARCHWELL_CONFIGURATION': 'C1',
                           'PARCHWELL_RUN_KIND': 'smoke', 'PARCHWELL_PURPOSE': 'c14_fencing_smoke'}.items():
            self.assertEqual(value, environment[key], key)
        text = WORKFLOW.read_text()
        for trigger in ('pull_request', 'pull_request_target', 'merge_group', 'schedule'):
            self.assertNotIn(trigger, text)
        commands = '\n'.join(step.get('run', '') for step in self.smoke['steps'])
        for forbidden in ('judge', 'run-repeats', 'candidate', 'archive', 'loadgen', 'verifier'):
            self.assertNotIn(forbidden, commands)
        self.assertEqual('guard checkout rehearsal tools prepare azure_session', self.steps['report']['env']['REQUIRED_STEPS'])

    # T3-3 (R3-3)
    def test_rehearsal_step_gates_every_step_that_reaches_azure(self):
        step = self.steps['rehearsal']
        self.assertEqual(REHEARSAL_STEP, step)
        self.assertNotIn('if', step)
        order = [candidate.get('id', '-') for candidate in self.smoke['steps']]
        position = order.index('rehearsal')
        self.assertEqual(['guard', 'checkout'], order[:position])
        for index, identifier in enumerate(order):
            if identifier in REACHING_STEPS:
                self.assertGreater(index, position, identifier)


if __name__ == '__main__':
    unittest.main()
