"""Offline checks for the manual K03 memory smoke workflow (plan k03-memory-smoke, pull request k03-smoke-workflow, requirement W1 and the gate form of section 3C.1)."""
import copy
import os
from pathlib import Path
import subprocess
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[3]
WORKFLOW = ROOT / '.github/workflows/k03-memory-smoke.yml'
K02_WORKFLOW = ROOT / '.github/workflows/k02-cpu-smoke.yml'
SYNTHETIC_UUID = '00000000-0000-0000-0000-000000000001'
SMOKE_STEPS = ('guard checkout rehearsal - tools - prepare login azure_session images cluster_init start cluster_plan '
               'cluster_apply ephemeral_init ephemeral_plan ephemeral_apply dns credentials namespace smoke_run collect '
               'upload_smoke delete_workload destroy report').split()
INPUT = {'description': 'Confirm the K03 memory smoke, which applies and destroys the ephemeral environment',
         'type': 'boolean', 'required': 'true', 'default': 'false'}
REHEARSAL_STEP = {'name': 'Require a passing rehearsal of this commit', 'id': 'rehearsal', 'shell': 'bash',
                  'env': {'QUALIFIED_PROOF': '${{ needs.authorize.outputs.proof }}',
                          'QUALIFIED_ROUTE': '${{ needs.authorize.outputs.route_sha256 }}',
                          'DISPATCH_INPUTS': '${{ toJSON(inputs) }}', 'PARCHWELL_SCENARIO': 'K03'},
                  'run': 'python3 infra/scripts/phase/phase.py require-combined'}
# A step that installs a tool, logs in, or applies infrastructure: the rehearsal step must come before each.
REACHING_STEPS = {'-', 'tools', 'prepare', 'login', 'azure_session', 'images', 'cluster_init', 'start', 'cluster_plan', 'cluster_apply',
                  'ephemeral_init', 'ephemeral_plan', 'ephemeral_apply'}


def load(path=WORKFLOW):
    return yaml.load(path.read_text(), Loader=yaml.BaseLoader)


class GuardTests(unittest.TestCase):
    # W1: the guard refuses without the confirmation, off main, and with a malformed identifier.
    def test_guard_refuses_without_confirmation_or_main(self):
        steps = {step.get('id'): step for step in load()['jobs']['smoke']['steps'] if step.get('id')}
        script = steps['guard']['run']

        def run(ref, confirmed, identifier):
            environment = {'PATH': os.environ['PATH'], 'GITHUB_REF': ref, 'PARCHWELL_CONFIRM_MEMORY_SMOKE': confirmed,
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

    # W1: the file is the K02 workflow with exactly the changes of plan section 3C.1.
    def test_differs_from_k02_only_as_planned(self):
        expected = copy.deepcopy(load(K02_WORKFLOW))
        expected['name'] = 'K03 memory smoke'
        expected['run-name'] = 'V2 K03 memory smoke issue #${{ inputs.issue_number }}'
        expected['on']['workflow_dispatch']['inputs'] = {
            'issue_number': {'description': 'Authorizing GitHub issue number', 'type': 'string', 'required': 'true'},
            'confirm_memory_smoke': dict(INPUT)}
        for job in ('qualify', 'authorize'):
            gate = next(step for step in expected['jobs'][job]['steps'] if step.get('id') in ('preflight', 'budget'))
            gate['run'] = gate['run'].replace('k02-cpu-smoke.yml', 'k03-memory-smoke.yml')
        smoke = expected['jobs']['smoke']
        smoke['env'].pop('PARCHWELL_CONFIRM_CPU_SMOKE')
        smoke['env'].update({'PARCHWELL_SCENARIO': 'K03', 'PARCHWELL_PURPOSE': 'k03_memory_smoke',
                             'PARCHWELL_CONFIRM_MEMORY_SMOKE': "${{ inputs.confirm_memory_smoke && 'true' || 'false' }}"})
        steps = {step.get('id'): step for step in smoke['steps'] if step.get('id')}
        steps['guard']['run'] = steps['guard']['run'].replace('PARCHWELL_CONFIRM_CPU_SMOKE', 'PARCHWELL_CONFIRM_MEMORY_SMOKE')
        steps['rehearsal']['env']['PARCHWELL_SCENARIO'] = 'K03'
        steps['prepare']['run'] = 'bash infra/scripts/phase/phase.sh prepare-k03-memory-smoke'
        steps['smoke_run']['run'] = 'bash infra/scripts/phase/phase.sh run-k03-memory-smoke'
        steps['collect']['run'] = 'bash infra/scripts/phase/phase.sh collect-k03-memory-smoke'
        steps['upload_smoke']['with']['name'] = 'k03-memory-smoke-${{ github.run_id }}-${{ github.run_attempt }}'
        steps['upload_smoke']['with']['path'] = '${{ env.PARCHWELL_ARTIFACT_DIRECTORY }}/k03-memory-smoke'
        steps['smoke_run']['name'] = 'Run the four memory trials'
        steps['collect']['name'] = 'Collect the memory smoke evidence'
        steps['upload_smoke']['name'] = 'Upload the memory smoke evidence'
        expected['jobs']['stop']['env']['PARCHWELL_SCENARIO'] = 'K03'
        self.assertEqual(expected, self.document)
        self.assertEqual(SMOKE_STEPS, [step.get('id', '-') for step in self.smoke['steps']])

    def test_trigger_and_safety_shape(self):
        document = self.document
        self.assertEqual('V2 K03 memory smoke issue #${{ inputs.issue_number }}', document['run-name'])
        self.assertEqual({'workflow_dispatch': {'inputs': {
            'issue_number': {'description': 'Authorizing GitHub issue number', 'type': 'string', 'required': 'true'},
            'confirm_memory_smoke': INPUT}}}, document['on'])
        self.assertEqual({'contents': 'read'}, document['permissions'])
        self.assertEqual({'actions': 'read', 'contents': 'read', 'id-token': 'write'}, self.smoke['permissions'])
        self.assertEqual({'contents': 'read', 'id-token': 'write'}, self.stop['permissions'])
        self.assertEqual({'group': 'parchwell-ephemeral', 'queue': 'max', 'cancel-in-progress': 'false'}, document['concurrency'])
        self.assertEqual(['qualify', 'authorize', 'smoke', 'stop'], list(document['jobs']))
        self.assertEqual(['authorize'], self.smoke['needs'])
        self.assertEqual('needs.authorize.outputs.authorized_attempt == github.run_attempt', self.smoke['if'])
        self.assertEqual(['authorize', 'smoke'], self.stop['needs'])
        self.assertEqual("always() && needs.authorize.result == 'success' && needs.authorize.outputs.authorized_attempt == github.run_attempt", self.stop['if'])
        self.assertEqual(('parchwell-scenarios', 'parchwell-sweeper'), (self.smoke['environment'], self.stop['environment']))
        self.assertEqual(('360', '360'), (self.smoke['timeout-minutes'], self.stop['timeout-minutes']))
        for key, value in {'PARCHWELL_SCENARIO': 'K03', 'PARCHWELL_PHASE': 'C0', 'PARCHWELL_CONFIGURATION': 'C0',
                           'PARCHWELL_RUN_KIND': 'smoke', 'PARCHWELL_PURPOSE': 'k03_memory_smoke'}.items():
            self.assertEqual(value, self.smoke['env'][key], key)
        self.assertEqual(('K03', 'C0'), (self.stop['env']['PARCHWELL_SCENARIO'], self.stop['env']['PARCHWELL_PHASE']))
        text = WORKFLOW.read_text()
        for trigger in ('pull_request', 'pull_request_target', 'merge_group', 'schedule'):
            self.assertNotIn(trigger, text)
        commands = '\n'.join(step.get('run', '') for step in self.smoke['steps'])
        for forbidden in ('judge', 'run-repeats', 'candidate', 'archive', 'loadgen', 'verifier'):
            self.assertNotIn(forbidden, commands)
        self.assertEqual('guard checkout rehearsal tools prepare azure_session', self.steps['report']['env']['REQUIRED_STEPS'])

    # Gate form of 3C.1: the rehearsal step comes before every step that installs, logs in or applies.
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
