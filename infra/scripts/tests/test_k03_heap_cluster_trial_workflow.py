"""Offline checks for the manual K03 heap-limit cluster trial workflow (plan k03-heap-cluster-trial, pull request k03hc-workflow, requirement W1)."""
import copy
import os
from pathlib import Path
import subprocess
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[3]
WORKFLOW = ROOT / '.github/workflows/k03-heap-cluster-trial.yml'
PRODUCER_WORKFLOW = ROOT / '.github/workflows/k03-producer-smoke.yml'
SYNTHETIC_UUID = '00000000-0000-0000-0000-000000000001'
UPLOAD_PATH = '${{ env.PARCHWELL_ARTIFACT_DIRECTORY }}/k03-heap-cluster-trial'
CLEANUP = 'bash infra/scripts/phase/phase.sh cleanup-k03-heap-cluster-trial'


def load(path=WORKFLOW):
    return yaml.load(path.read_text(), Loader=yaml.BaseLoader)


def by_id(job):
    return {step['id']: step for step in job['steps'] if step.get('id')}


def planned():
    """The K03 producer smoke document with exactly the changes of plan section 4.9."""
    expected = copy.deepcopy(load(PRODUCER_WORKFLOW))
    expected['name'] = 'K03 heap-limit cluster trial'
    expected['run-name'] = 'V2 K03 heap-limit cluster trial issue #${{ inputs.issue_number }}'
    expected['on']['workflow_dispatch']['inputs'] = {
        'issue_number': {'description': 'Authorizing GitHub issue number', 'type': 'string', 'required': 'true'},
        'confirm_heap_cluster_trial': {
            'description': 'Confirm the K03 heap-limit cluster trial, which applies and destroys the ephemeral environment',
            'type': 'boolean', 'required': 'true', 'default': 'false'}}
    for job in ('qualify', 'authorize'):
        gate = next(step for step in expected['jobs'][job]['steps'] if step.get('id') in ('preflight', 'budget'))
        gate['run'] = gate['run'].replace('k03-producer-smoke.yml', 'k03-heap-cluster-trial.yml')

    smoke = expected['jobs']['smoke']
    smoke['env'].pop('PARCHWELL_CONFIRM_PRODUCER_SMOKE')
    smoke['env'].update({'PARCHWELL_SCENARIO': 'K03-heap-limit', 'PARCHWELL_PURPOSE': 'k03_heap_cluster_trial',
                         'PARCHWELL_CONFIRM_HEAP_CLUSTER_TRIAL': "${{ inputs.confirm_heap_cluster_trial && 'true' || 'false' }}"})
    steps = by_id(smoke)
    steps['guard']['run'] = steps['guard']['run'].replace('PARCHWELL_CONFIRM_PRODUCER_SMOKE', 'PARCHWELL_CONFIRM_HEAP_CLUSTER_TRIAL')
    steps['rehearsal']['env']['PARCHWELL_SCENARIO'] = 'K03-heap-limit'
    for identifier, command in (('prepare', 'prepare'), ('smoke_run', 'run'), ('collect', 'collect')):
        steps[identifier]['run'] = f'bash infra/scripts/phase/phase.sh {command}-k03-heap-cluster-trial'
    steps['delete_policies']['run'] = CLEANUP
    steps['smoke_run']['name'] = 'Run the heap-limit trials'
    steps['collect']['name'] = 'Collect the heap-limit trial evidence'
    steps['upload_smoke']['name'] = 'Upload the heap-limit trial evidence'
    steps['upload_smoke']['with'].update({'name': 'k03-heap-cluster-trial-${{ github.run_id }}-${{ github.run_attempt }}',
                                          'path': UPLOAD_PATH})

    stop = expected['jobs']['stop']
    stop['env']['PARCHWELL_SCENARIO'] = 'K03-heap-limit'
    policies = by_id(stop)['delete_policies']
    policies['run'] = CLEANUP
    policies['env']['PARCHWELL_RUN_ID'] = 'k03h-${{ github.run_id }}-${{ github.run_attempt }}'
    return expected


class GuardTests(unittest.TestCase):
    def test_guard_refuses_without_confirmation_or_main(self):
        script = by_id(load()['jobs']['smoke'])['guard']['run']

        def run(ref, confirmed, identifier):
            environment = {'PATH': os.environ['PATH'], 'GITHUB_REF': ref, 'PARCHWELL_CONFIRM_HEAP_CLUSTER_TRIAL': confirmed,
                           'AZURE_CLIENT_ID': identifier, 'AZURE_TENANT_ID': identifier, 'AZURE_SUBSCRIPTION_ID': identifier}
            return subprocess.run(['bash', '-c', script], env=environment, capture_output=True).returncode

        self.assertNotEqual(0, run('refs/heads/main', 'false', SYNTHETIC_UUID))
        self.assertNotEqual(0, run('refs/heads/x', 'true', SYNTHETIC_UUID))
        self.assertEqual(0, run('refs/heads/main', 'true', SYNTHETIC_UUID))
        self.assertNotEqual(0, run('refs/heads/main', 'true', 'not-a-uuid'))


class ShapeTests(unittest.TestCase):
    def test_differs_from_the_producer_smoke_only_as_planned(self):
        self.assertEqual(planned(), load())


if __name__ == '__main__':
    unittest.main()
