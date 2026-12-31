"""Offline checks for the manual K03 producer smoke workflow (plan k03-producer-smoke, pull request k03p-smoke-workflow, requirement W1)."""
import copy
import os
from pathlib import Path
import subprocess
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[3]
WORKFLOW = ROOT / '.github/workflows/k03-producer-smoke.yml'
MEMORY_WORKFLOW = ROOT / '.github/workflows/k03-memory-smoke.yml'
SYNTHETIC_UUID = '00000000-0000-0000-0000-000000000001'
UPLOAD_PATH = '${{ env.PARCHWELL_ARTIFACT_DIRECTORY }}/k03-producer-smoke'
CLEANUP = 'bash infra/scripts/phase/phase.sh cleanup-k03-producer-smoke'


def load(path=WORKFLOW):
    return yaml.load(path.read_text(), Loader=yaml.BaseLoader)


def by_id(job):
    return {step['id']: step for step in job['steps'] if step.get('id')}


def planned():
    """The K03 memory smoke document with exactly the changes of plan section 3D.1."""
    expected = copy.deepcopy(load(MEMORY_WORKFLOW))
    expected['name'] = 'K03 producer smoke'
    expected['run-name'] = 'V2 K03 producer smoke issue #${{ inputs.issue_number }}'
    expected['on']['workflow_dispatch']['inputs'] = {
        'issue_number': {'description': 'Authorizing GitHub issue number', 'type': 'string', 'required': 'true'},
        'confirm_producer_smoke': {
            'description': 'Confirm the K03 producer smoke, which applies and destroys the ephemeral environment',
            'type': 'boolean', 'required': 'true', 'default': 'false'}}
    for job in ('qualify', 'authorize'):
        gate = next(step for step in expected['jobs'][job]['steps'] if step.get('id') in ('preflight', 'budget'))
        gate['run'] = gate['run'].replace('k03-memory-smoke.yml', 'k03-producer-smoke.yml')

    smoke = expected['jobs']['smoke']
    smoke['env'].pop('PARCHWELL_CONFIRM_MEMORY_SMOKE')
    smoke['env'].update({'PARCHWELL_SCENARIO': 'K03-producer', 'PARCHWELL_PURPOSE': 'k03_producer_smoke',
                         'TF_VAR_k03_producer_topic_enabled': 'true',
                         'PARCHWELL_CONFIRM_PRODUCER_SMOKE': "${{ inputs.confirm_producer_smoke && 'true' || 'false' }}"})
    steps = by_id(smoke)
    steps['guard']['run'] = steps['guard']['run'].replace('PARCHWELL_CONFIRM_MEMORY_SMOKE', 'PARCHWELL_CONFIRM_PRODUCER_SMOKE')
    steps['rehearsal']['env']['PARCHWELL_SCENARIO'] = 'K03-producer'
    for identifier, command in (('prepare', 'prepare'), ('smoke_run', 'run'), ('collect', 'collect')):
        steps[identifier]['run'] = f'bash infra/scripts/phase/phase.sh {command}-k03-producer-smoke'
    steps['smoke_run']['name'] = 'Run the four producer trials'
    steps['collect']['name'] = 'Collect the producer smoke evidence'
    steps['upload_smoke']['name'] = 'Upload the producer smoke evidence'
    steps['upload_smoke']['with'].update({'name': 'k03-producer-smoke-${{ github.run_id }}-${{ github.run_attempt }}',
                                          'path': UPLOAD_PATH})
    delete = {'name': "Delete this run's network policies", 'id': 'delete_policies', 'if': steps['delete_workload']['if'],
              'shell': 'bash', 'run': CLEANUP}
    smoke['steps'].insert(smoke['steps'].index(steps['upload_smoke']) + 1, delete)
    report = steps['report']['env']
    report['WORKLOAD_STEPS'] = report['WORKLOAD_STEPS'].replace('upload_smoke', 'upload_smoke delete_policies')

    stop = expected['jobs']['stop']
    stop['env']['PARCHWELL_SCENARIO'] = 'K03-producer'
    tools = dict(steps['tools'], **{'timeout-minutes': '10'})
    credentials = {'name': 'Get cluster credentials', 'id': 'credentials',
                   'if': "always() && steps.azure_session.outcome == 'success' && steps.tools.outcome == 'success'",
                   'timeout-minutes': '10', 'shell': 'bash', 'run': 'bash infra/scripts/lifecycle/lifecycle.sh credentials'}
    cleanup = {'name': "Delete this run's network policies", 'id': 'delete_policies',
               'if': "always() && steps.azure_session.outcome == 'success' && steps.credentials.outcome == 'success'",
               'timeout-minutes': '10', 'shell': 'bash',
               'env': {'PARCHWELL_RUN_ID': 'k03p-${{ github.run_id }}-${{ github.run_attempt }}'}, 'run': CLEANUP}
    position = stop['steps'].index(by_id(stop)['stop'])
    stop['steps'][position:position] = [tools, credentials, cleanup]
    by_id(stop)['report']['env']['REQUIRED_STEPS'] = (
        'guard checkout stop_prepare azure_session tools credentials delete_policies stop')
    return expected


class GuardTests(unittest.TestCase):
    def test_guard_refuses_without_confirmation_or_main(self):
        script = by_id(load()['jobs']['smoke'])['guard']['run']

        def run(ref, confirmed, identifier):
            environment = {'PATH': os.environ['PATH'], 'GITHUB_REF': ref, 'PARCHWELL_CONFIRM_PRODUCER_SMOKE': confirmed,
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

    def test_differs_from_the_memory_smoke_only_as_planned(self):
        self.assertEqual(planned(), self.document)

    def test_single_trigger_and_upload_path(self):
        self.assertEqual(['workflow_dispatch'], list(self.document['on']))
        self.assertEqual(UPLOAD_PATH, by_id(self.smoke)['upload_smoke']['with']['path'])

    def test_stop_job_deletes_policies_before_the_stop_and_never_blocks_it(self):
        order = [step['id'] for step in self.stop['steps']]
        self.assertLess(order.index('delete_policies'), order.index('stop'))
        condition = by_id(self.stop)['stop']['if']
        for cleanup_step in ('tools', 'credentials', 'delete_policies'):
            self.assertNotIn(cleanup_step, condition)


if __name__ == '__main__':
    unittest.main()
