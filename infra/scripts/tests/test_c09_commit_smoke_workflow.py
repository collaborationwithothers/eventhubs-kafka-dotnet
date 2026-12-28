"""Offline checks for the manual C09 commit smoke workflow (plan c09-commit-smoke, pull request c09-smoke-workflow, requirements W1 and W3)."""
import copy
import os
from pathlib import Path
import subprocess
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[3]
WORKFLOWS = ROOT / '.github/workflows'
WORKFLOW = WORKFLOWS / 'c09-commit-smoke.yml'
K02_WORKFLOW = WORKFLOWS / 'k02-cpu-smoke.yml'
SYNTHETIC_UUID = '00000000-0000-0000-0000-000000000001'
VARIABLE = 'TF_VAR_eventhubs_legacy_log_format_enabled'
INPUT = {'description': 'Confirm the C09 commit smoke, which applies and destroys the ephemeral environment '
                        'and sends its Event Hubs logs in the AzureDiagnostics format',
         'type': 'boolean', 'required': 'true', 'default': 'false'}


def load(path=WORKFLOW):
    return yaml.load(path.read_text(), Loader=yaml.BaseLoader)


class GuardTests(unittest.TestCase):
    def test_guard_refuses_without_confirmation_or_main(self):
        steps = {step.get('id'): step for step in load()['jobs']['smoke']['steps'] if step.get('id')}
        script = steps['guard']['run']

        def run(ref, confirmed, identifier):
            environment = {'PATH': os.environ['PATH'], 'GITHUB_REF': ref, 'PARCHWELL_CONFIRM_COMMIT_SMOKE': confirmed,
                           'AZURE_CLIENT_ID': identifier, 'AZURE_TENANT_ID': identifier, 'AZURE_SUBSCRIPTION_ID': identifier}
            return subprocess.run(['bash', '-c', script], env=environment, capture_output=True).returncode

        self.assertNotEqual(0, run('refs/heads/main', 'false', SYNTHETIC_UUID))
        self.assertNotEqual(0, run('refs/heads/x', 'true', SYNTHETIC_UUID))
        self.assertEqual(0, run('refs/heads/main', 'true', SYNTHETIC_UUID))
        self.assertNotEqual(0, run('refs/heads/main', 'true', 'not-a-uuid'))


class ShapeTests(unittest.TestCase):
    # W1: the file is the K02 workflow with exactly the changes of plan section 3C.1.
    def test_differs_from_k02_only_as_planned(self):
        expected = copy.deepcopy(load(K02_WORKFLOW))
        expected['name'] = 'C09 commit smoke'
        expected['on']['workflow_dispatch']['inputs'] = {'confirm_commit_smoke': dict(INPUT)}
        smoke = expected['jobs']['smoke']
        smoke['env'].pop('PARCHWELL_CONFIRM_CPU_SMOKE')
        smoke['env'].update({'PARCHWELL_SCENARIO': 'C09', 'PARCHWELL_PHASE': 'C1', 'PARCHWELL_CONFIGURATION': 'C1',
                             'PARCHWELL_PURPOSE': 'c09_commit_smoke',
                             'PARCHWELL_CONFIRM_COMMIT_SMOKE': "${{ inputs.confirm_commit_smoke && 'true' || 'false' }}",
                             VARIABLE: 'true'})
        steps = {step.get('id'): step for step in smoke['steps'] if step.get('id')}
        steps['guard']['run'] = steps['guard']['run'].replace('PARCHWELL_CONFIRM_CPU_SMOKE', 'PARCHWELL_CONFIRM_COMMIT_SMOKE')
        steps['rehearsal']['env']['PARCHWELL_SCENARIO'] = 'C09'
        steps['prepare']['run'] = 'bash infra/scripts/phase/phase.sh prepare-c09-commit-smoke'
        steps['smoke_run']['name'] = 'Run the two commit trials'
        steps['smoke_run']['run'] = 'bash infra/scripts/phase/phase.sh run-c09-commit-smoke'
        steps['collect']['name'] = 'Collect the commit smoke evidence'
        steps['collect']['run'] = 'bash infra/scripts/phase/phase.sh collect-c09-commit-smoke'
        steps['upload_smoke']['name'] = 'Upload the commit smoke evidence'
        steps['upload_smoke']['with']['name'] = 'c09-commit-smoke-${{ github.run_id }}-${{ github.run_attempt }}'
        steps['upload_smoke']['with']['path'] = '${{ env.PARCHWELL_ARTIFACT_DIRECTORY }}/c09-commit-smoke'
        expected['jobs']['stop']['env'].update({'PARCHWELL_SCENARIO': 'C09', 'PARCHWELL_PHASE': 'C1'})
        document = load()
        self.assertEqual(expected, document)
        self.assertEqual(['workflow_dispatch'], list(document['on']))

    # W3: no other workflow selects the older log format.
    def test_only_this_workflow_sets_the_log_format_variable(self):
        paths = sorted(path for pattern in ('*.yml', '*.yaml') for path in WORKFLOWS.glob(pattern))
        self.assertIn(WORKFLOW, paths)
        naming = [path.name for path in paths
                  if VARIABLE.lower() in path.read_text().lower() or 'eventhubs_legacy_log_format' in path.read_text()]
        self.assertEqual([WORKFLOW.name], naming)


if __name__ == '__main__':
    unittest.main()
