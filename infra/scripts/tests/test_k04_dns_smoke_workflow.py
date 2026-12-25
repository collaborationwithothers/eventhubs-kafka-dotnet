"""Offline checks for the manual K04 DNS smoke workflow (plan k04-dns-smoke, pull request k04-smoke-workflow, requirement W1)."""
import copy
import os
from pathlib import Path
import subprocess
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[3]
WORKFLOW = ROOT / '.github/workflows/k04-dns-smoke.yml'
PRODUCER_WORKFLOW = ROOT / '.github/workflows/k03-producer-smoke.yml'
SYNTHETIC_UUID = '00000000-0000-0000-0000-000000000001'
UPLOAD_PATH = '${{ env.PARCHWELL_ARTIFACT_DIRECTORY }}/k04-dns-smoke'
CLEANUP = 'bash infra/scripts/phase/phase.sh cleanup-k04-dns-smoke'
LOGGING_OFF = 'Turn off CoreDNS query logging'


def load(path=WORKFLOW):
    return yaml.load(path.read_text(), Loader=yaml.BaseLoader)


def by_id(job):
    return {step['id']: step for step in job['steps'] if step.get('id')}


def planned():
    """The K03 producer smoke document with exactly the changes of plan section 3C.1."""
    expected = copy.deepcopy(load(PRODUCER_WORKFLOW))
    expected['name'] = 'K04 DNS smoke'
    expected['on']['workflow_dispatch']['inputs'] = {'confirm_dns_smoke': {
        'description': 'Confirm the K04 DNS smoke, which applies and destroys the ephemeral environment and logs cluster DNS queries while it runs',
        'type': 'boolean', 'required': 'true', 'default': 'false'}}

    smoke = expected['jobs']['smoke']
    smoke['env'].pop('PARCHWELL_CONFIRM_PRODUCER_SMOKE')
    smoke['env'].pop('TF_VAR_k03_producer_topic_enabled')
    smoke['env'].update({'PARCHWELL_SCENARIO': 'K04', 'PARCHWELL_PURPOSE': 'k04_dns_smoke',
                         'PARCHWELL_CONFIRM_DNS_SMOKE': "${{ inputs.confirm_dns_smoke && 'true' || 'false' }}"})
    steps = by_id(smoke)
    steps['guard']['run'] = steps['guard']['run'].replace('PARCHWELL_CONFIRM_PRODUCER_SMOKE', 'PARCHWELL_CONFIRM_DNS_SMOKE')
    steps['rehearsal']['env']['PARCHWELL_SCENARIO'] = 'K04'
    for identifier, command in (('prepare', 'prepare'), ('smoke_run', 'run'), ('collect', 'collect')):
        steps[identifier]['run'] = f'bash infra/scripts/phase/phase.sh {command}-k04-dns-smoke'
    steps['smoke_run']['name'] = 'Run the four DNS trials'
    steps['collect']['name'] = 'Collect the DNS smoke evidence'
    steps['upload_smoke']['name'] = 'Upload the DNS smoke evidence'
    steps['upload_smoke']['with'].update({'name': 'k04-dns-smoke-${{ github.run_id }}-${{ github.run_attempt }}',
                                          'path': UPLOAD_PATH})
    steps['delete_policies'].update({'name': LOGGING_OFF, 'id': 'disable_dns_logging', 'run': CLEANUP})
    report = steps['report']['env']
    report['WORKLOAD_STEPS'] = report['WORKLOAD_STEPS'].replace('delete_policies', 'disable_dns_logging')

    stop = expected['jobs']['stop']
    stop['env']['PARCHWELL_SCENARIO'] = 'K04'
    disable = by_id(stop)['delete_policies']
    disable.pop('env')
    disable.update({'name': LOGGING_OFF, 'id': 'disable_dns_logging', 'run': CLEANUP})
    report = by_id(stop)['report']['env']
    report['REQUIRED_STEPS'] = report['REQUIRED_STEPS'].replace('delete_policies', 'disable_dns_logging')
    return expected


class GuardTests(unittest.TestCase):
    """Only a confirmed dispatch of main gets past the step before the Azure login."""

    def test_guard_refuses_without_confirmation_or_main(self):
        script = by_id(load()['jobs']['smoke'])['guard']['run']

        def run(ref, confirmed, identifier):
            environment = {'PATH': os.environ['PATH'], 'GITHUB_REF': ref, 'PARCHWELL_CONFIRM_DNS_SMOKE': confirmed,
                           'AZURE_CLIENT_ID': identifier, 'AZURE_TENANT_ID': identifier, 'AZURE_SUBSCRIPTION_ID': identifier}
            return subprocess.run(['bash', '-c', script], env=environment, capture_output=True).returncode

        self.assertNotEqual(0, run('refs/heads/main', 'false', SYNTHETIC_UUID))
        self.assertNotEqual(0, run('refs/heads/x', 'true', SYNTHETIC_UUID))
        self.assertEqual(0, run('refs/heads/main', 'true', SYNTHETIC_UUID))
        self.assertNotEqual(0, run('refs/heads/main', 'true', 'not-a-uuid'))


class ShapeTests(unittest.TestCase):
    """The workflow differs from its template only as planned, and both jobs turn query logging off."""

    @classmethod
    def setUpClass(cls):
        cls.document = load()
        cls.smoke = cls.document['jobs']['smoke']
        cls.stop = cls.document['jobs']['stop']

    def test_differs_from_the_producer_smoke_only_as_planned(self):
        self.assertEqual(planned(), self.document)

    def test_single_trigger_and_upload_path(self):
        self.assertEqual(['workflow_dispatch'], list(self.document['on']))
        self.assertEqual(UPLOAD_PATH, by_id(self.smoke)['upload_smoke']['with']['path'])

    def test_both_jobs_turn_logging_off_and_it_never_blocks_the_stop(self):
        for job in (self.smoke, self.stop):
            step = by_id(job)['disable_dns_logging']
            self.assertEqual(CLEANUP, step['run'])
            self.assertTrue(step['if'].startswith('always() && '))
        order = [step['id'] for step in self.stop['steps']]
        self.assertLess(order.index('disable_dns_logging'), order.index('stop'))
        condition = by_id(self.stop)['stop']['if']
        for cleanup_step in ('tools', 'credentials', 'disable_dns_logging'):
            self.assertNotIn(cleanup_step, condition)


if __name__ == '__main__':
    unittest.main()
