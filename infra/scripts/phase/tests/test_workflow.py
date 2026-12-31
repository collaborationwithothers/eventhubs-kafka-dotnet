"""Offline contract tests for the shared scenario workflow and batch smoke."""
import sys
if sys.platform == 'darwin':
    sys.exit('infra/scripts/phase/tests/test_workflow.py: not supported on macOS; run ./scripts/mac-checks.sh --python infra/scripts/phase/tests/test_workflow.py')
from pathlib import Path
import copy
import importlib.util
import hashlib
import json
import os
import re
import subprocess
import tempfile
import unittest

import yaml

REPO = Path(__file__).resolve().parents[4]
NATIVE_FACTOR = "(!inputs.test_native_authentication || (inputs.scenario == 'probe-batch-2' && inputs.run_kind == 'smoke' && inputs.items == 'authentication-controls' && inputs.capture_authentication_metadata && !inputs.test_handler_refresh_path))"


class UniqueLoader(yaml.BaseLoader):
    pass


def unique_mapping(loader, node):
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node)
        if key in result:
            raise ValueError(f'duplicate YAML key: {key}')
        result[key] = loader.construct_object(value_node)
    return result


UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, unique_mapping)


def assert_archive_suppression_only(test, workflow):
    checked = copy.deepcopy(workflow)
    for name, job in checked['jobs'].items():
        if name not in ('probe', 'full-C0', 'full-C3', 'batch'):
            continue
        steps = job.get('steps', [])
        reports = [step for step in steps if step.get('id') == 'science_report']
        for step in steps:
            if (step.get('id') in ('archive', 'upload_archive_manifest', 'report')
                    and step.get('continue-on-error') == 'true'
                    and len(reports) == 1 and 'continue-on-error' not in reports[0]):
                del step['continue-on-error']
    test.assertNotIn('continue-on-error', yaml.safe_dump(checked))


class ArchiveSuppressionPolicyTests(unittest.TestCase):
    def test_allowed_steps_require_independent_science_report(self):
        for job in ('probe', 'full-C0', 'full-C3', 'batch'):
            for step in ('archive', 'upload_archive_manifest', 'report'):
                with self.subTest(job=job, step=step):
                    workflow = yaml.load(f'''jobs:
  {job}:
    steps:
      - id: {step}
        continue-on-error: true
      - id: science_report
''', Loader=UniqueLoader)
                    original = copy.deepcopy(workflow)
                    assert_archive_suppression_only(self, workflow)
                    self.assertEqual(original, workflow)
        assert_archive_suppression_only(self, {'jobs': {'probe': {'steps': [{'id': 'report'}]}}})

    def test_other_suppression_is_rejected(self):
        cases = [
            ('probe', 'archive', 'true', False),
            *[('probe', step, 'true', True) for step in
              ('science_report', 'science', 'workload', 'delete', 'delete_workload', 'destroy', 'otherstep')],
            ('unapprovedjob', 'archive', 'true', True),
            ('probe', 'archive', 'false', True),
            ('probe', 'archive', True, True),
            ('probe', 'archive', '${{ always() }}', True),
        ]
        for job, step, value, include_report in cases:
            with self.subTest(job=job, step=step, value=value, report=include_report):
                steps = [{'id': step, 'continue-on-error': value}]
                if include_report and step != 'science_report':
                    steps.append({'id': 'science_report'})
                workflow = {'jobs': {job: {'steps': steps}}}
                with self.assertRaises(AssertionError):
                    assert_archive_suppression_only(self, workflow)
        workflow = {'jobs': {'probe': {'continue-on-error': 'true', 'steps': [
            {'id': 'archive', 'continue-on-error': 'true'}, {'id': 'science_report'}]}}}
        with self.assertRaises(AssertionError):
            assert_archive_suppression_only(self, workflow)
        workflow = {'jobs': {'probe': {'steps': [
            {'id': 'archive', 'continue-on-error': 'true'},
            {'id': 'science_report', 'continue-on-error': 'true'}]}}}
        with self.assertRaises(AssertionError):
            assert_archive_suppression_only(self, workflow)
        workflow = {'jobs': {'probe': {'steps': [
            {'id': 'archive', 'continue-on-error': 'true'},
            {'id': 'science_report'}, {'id': 'science_report'}]}}}
        with self.assertRaises(AssertionError):
            assert_archive_suppression_only(self, workflow)


class WorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = REPO / '.github/workflows/scenario.yml'
        cls.text = cls.path.read_text()
        cls.workflow = yaml.load(cls.text, Loader=UniqueLoader)
        cls.all_jobs = cls.workflow['jobs']
        cls.jobs = {name: cls.all_jobs[name] for name in ('probe', 'full-C0', 'full-C3')}
        cls.smoke = yaml.load((REPO / '.github/workflows/cluster-smoke.yml').read_text(), Loader=UniqueLoader)

    def steps(self, job):
        return {step['id']: step for step in job['steps'] if 'id' in step}

    def test_dispatch_contract(self):
        self.assertFalse((REPO / '.github/workflows/b04-scenario.yml').exists())
        self.assertEqual('Scenario ${{ inputs.scenario }} (${{ inputs.run_kind }}) issue #${{ inputs.issue_number }}', self.workflow['run-name'])
        self.assertEqual({'workflow_dispatch': {'inputs': {
            'issue_number': {'description': 'Authorizing GitHub issue number', 'type': 'string', 'required': 'true'},
            'scenario': {
            'description': 'Scenario definition to run', 'type': 'choice', 'required': 'true',
            'default': 'A01', 'options': ['A01', 'B04', 'B10', 'C03', 'C10', 'C01', 'C18', 'C06', 'C04', 'C02', 'C07', 'C14', 'K02', 'K03', 'K03-producer', 'K04', 'K03-heap-limit', 'C09', 'H02', 'probe-batch', 'probe-batch-2', 'probe-batch-3', 'idle-observation', 'ledger-batch']},
            'run_kind': {'description': 'Probe batch run kind', 'type': 'choice', 'required': 'true',
                         'default': 'smoke', 'options': ['smoke', 'batch']},
            'items': {'description': 'Probe batch items (probe-batch: all or ordered B01,B03,B05,C08,C12,F04; probe-batch-2: smoke all or authentication-controls; batch all or ordered B08,E01,F06; probe-batch-3: A05, A06 or A05,A06, or D01, D03 or D01,D03; idle-observation: all or ordered A02,A03,A04)',
                      'type': 'string', 'required': 'false', 'default': 'all'},
            'capture_authentication_metadata': {'description': 'Collect bounded authentication metadata (selected authentication controls only)',
                      'type': 'boolean', 'required': 'false', 'default': 'false'},
            'test_handler_refresh_path': {'description': 'Test our handler refresh path with a 5000 ms advertised expiry cap (selected authentication controls only)',
                      'type': 'boolean', 'required': 'false', 'default': 'false'},
            'test_native_authentication': {'description': 'Build three native librdkafka OIDC producers beside the custom-handler control (selected authentication controls only)',
                      'type': 'boolean', 'required': 'false', 'default': 'false'}}}}, self.workflow['on'])
        self.assertEqual({'contents': 'read'}, self.workflow['permissions'])
        self.assertEqual({'group': 'parchwell-ephemeral', 'queue': 'max', 'cancel-in-progress': 'false'}, self.workflow['concurrency'])
        phase_spec = importlib.util.spec_from_file_location('phase_for_workflow', REPO / 'infra/scripts/phase/phase.py')
        phase = importlib.util.module_from_spec(phase_spec)
        phase_spec.loader.exec_module(phase)
        self.assertEqual(
            ['A01', 'B04', 'B10', 'C03', 'C10', 'C01', 'C18', 'C06', 'C04', 'C02', 'C07', 'C14', 'K02', 'K03', 'K03-producer', 'K04', 'K03-heap-limit', 'C09', 'H02', 'probe-batch', 'probe-batch-2', 'probe-batch-3', 'idle-observation', 'ledger-batch'],
            self.workflow['on']['workflow_dispatch']['inputs']['scenario']['options'])
        self.assertEqual(['A01', 'B04', 'B10', 'C01', 'C02', 'C03', 'C04', 'C06', 'C07', 'C09', 'C10', 'C14', 'C18', 'H02', 'K02', 'K03', 'K03-heap-limit', 'K03-producer', 'K04'], sorted(phase.SCENARIOS))

    def test_rehearsal_gate_precedes_prepare(self):
        """R3.2 of the rehearsal plan (issue 736): the gate is one step of job probe, after select and before the Terraform install."""
        for name, job in self.all_jobs.items():
            self.assertEqual(name == 'probe', 'rehearsal' in self.steps(job), name)
        steps = self.jobs['probe']['steps']
        ids = [step.get('id') for step in steps]
        index = ids.index('rehearsal')
        self.assertEqual('select', ids[index - 1])
        self.assertEqual('Install the pinned Terraform', steps[index + 1]['name'])
        step = steps[index]
        self.assertEqual({'name': 'Require a passing rehearsal of this commit', 'id': 'rehearsal', 'shell': 'bash',
                          'env': {'GITHUB_TOKEN': '${{ github.token }}'},
                          'run': 'python3 infra/scripts/phase/phase.py require-rehearsal'}, step)
        self.assertEqual({'contents': 'read'}, self.workflow['permissions'])
        expected_permissions = {
            'authorize': {'actions': 'read', 'contents': 'read', 'issues': 'read'},
            'probe': {'actions': 'read', 'contents': 'read', 'id-token': 'write'},
            'full-C0': {'contents': 'read', 'id-token': 'write'},
            'full-C3': {'contents': 'read', 'id-token': 'write'},
            'batch': {'contents': 'read', 'id-token': 'write'},
            'batch-stop': {'contents': 'read', 'id-token': 'write'},
        }
        self.assertEqual(expected_permissions, {name: job['permissions'] for name, job in self.all_jobs.items()})

    def test_job_topology_routing_and_main_guards(self):
        auth_guard = 'needs.authorize.outputs.authorized_attempt == github.run_attempt'
        auth_always = "always() && needs.authorize.result == 'success' && needs.authorize.outputs.authorized_attempt == github.run_attempt"
        self.assertEqual(['probe', 'full-C0', 'full-C3'], list(self.jobs))
        self.assertEqual(['authorize'], self.jobs['probe']['needs'])
        self.assertEqual(['authorize', 'probe'], self.jobs['full-C0']['needs'])
        factor = "(!inputs.test_handler_refresh_path || (inputs.scenario == 'probe-batch-2' && inputs.run_kind == 'smoke' && inputs.items == 'authentication-controls' && inputs.capture_authentication_metadata))"
        self.assertEqual(f"{auth_guard} && (inputs.scenario != 'probe-batch' && inputs.scenario != 'probe-batch-2' && inputs.scenario != 'probe-batch-3' && inputs.scenario != 'idle-observation' && inputs.scenario != 'ledger-batch' && inputs.scenario != 'B04' && inputs.scenario != 'B10' && inputs.scenario != 'C03' && inputs.scenario != 'C10' && inputs.scenario != 'C01' && inputs.scenario != 'C18' && inputs.scenario != 'C06' && inputs.scenario != 'C04' && inputs.scenario != 'C02' && inputs.scenario != 'C07' && inputs.scenario != 'C14' && inputs.scenario != 'K02' && inputs.scenario != 'K03' && inputs.scenario != 'K03-producer' && inputs.scenario != 'K04' && inputs.scenario != 'K03-heap-limit' && inputs.scenario != 'C09' && inputs.scenario != 'H02' && needs.probe.outputs.full_allowed == 'true') && {factor} && " + NATIVE_FACTOR, self.jobs['full-C0']['if'])
        self.assertEqual(['authorize', 'probe', 'full-C0'], self.jobs['full-C3']['needs'])
        self.assertEqual(f"{auth_always} && (inputs.scenario != 'probe-batch' && inputs.scenario != 'probe-batch-2' && inputs.scenario != 'probe-batch-3' && inputs.scenario != 'idle-observation' && inputs.scenario != 'ledger-batch') && {factor} && " + NATIVE_FACTOR, self.jobs['full-C3']['if'])
        self.assertEqual(f"{auth_guard} && (inputs.scenario != 'probe-batch' && inputs.scenario != 'probe-batch-2' && inputs.scenario != 'probe-batch-3' && inputs.scenario != 'idle-observation' && inputs.scenario != 'ledger-batch') && {factor} && " + NATIVE_FACTOR, self.jobs['probe']['if'])
        expected_phases = {
            'probe': ("${{ (inputs.scenario == 'B04' || inputs.scenario == 'B10' || inputs.scenario == 'C03' || inputs.scenario == 'C10' || inputs.scenario == 'C01' || inputs.scenario == 'C18' || inputs.scenario == 'C06' || inputs.scenario == 'C04' || inputs.scenario == 'C02' || inputs.scenario == 'C07' || inputs.scenario == 'C14' || inputs.scenario == 'K02' || inputs.scenario == 'K03' || inputs.scenario == 'K03-producer' || inputs.scenario == 'K04' || inputs.scenario == 'K03-heap-limit' || inputs.scenario == 'C09' || inputs.scenario == 'H02') && 'C0' || 'probe' }}", "${{ inputs.scenario || 'A01' }}"),
            'full-C0': ('C0', "${{ inputs.scenario || 'A01' }}"),
            'full-C3': ("${{ (inputs.scenario == 'B04' || inputs.scenario == 'B10' || inputs.scenario == 'C03' || inputs.scenario == 'C10' || inputs.scenario == 'C01' || inputs.scenario == 'C18' || inputs.scenario == 'C06' || inputs.scenario == 'C04' || inputs.scenario == 'C02' || inputs.scenario == 'C07' || inputs.scenario == 'C14' || inputs.scenario == 'K02' || inputs.scenario == 'K03' || inputs.scenario == 'K03-producer' || inputs.scenario == 'K04' || inputs.scenario == 'K03-heap-limit' || inputs.scenario == 'C09') && 'C1' || 'C3' }}", "${{ inputs.scenario || 'A01' }}"),
        }
        for name, job in self.jobs.items():
            self.assertEqual('parchwell-scenarios', job['environment'])
            self.assertEqual('${{ vars.PARCHWELL_RUNNER_LABEL }}', job['runs-on'])
            self.assertEqual('360', job['timeout-minutes'])
            self.assertEqual(expected_phases[name][0], job['env']['PARCHWELL_PHASE'])
            self.assertEqual(expected_phases[name][1], job['env']['PARCHWELL_SCENARIO'])
            self.assertEqual("${{ inputs.test_handler_refresh_path && 'true' || 'false' }}", job['env']['PARCHWELL_TEST_HANDLER_REFRESH_PATH'])
            self.assertEqual("${{ inputs.test_native_authentication && 'true' || 'false' }}", job['env']['PARCHWELL_TEST_NATIVE_AUTHENTICATION'])
            steps = job['steps']
            self.assertEqual('guard', steps[0]['id'])
            self.assertIn('test "$GITHUB_REF" = refs/heads/main', steps[0]['run'])
            self.assertEqual({'name': 'Validate the selected scenario', 'id': 'select', 'shell': 'bash',
                              'run': 'python3 infra/scripts/phase/phase.py validate-scenario'}, steps[2])
            checkout = steps[1]
            self.assertEqual('actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1', checkout['uses'])
            self.assertEqual({'ref': '${{ github.sha }}', 'persist-credentials': 'false'}, checkout['with'])
            login = next(i for i, step in enumerate(steps) if step.get('uses', '').startswith('azure/login@'))
            self.assertLess(2, login)
            self.assertLess(next(i for i, step in enumerate(steps) if step.get('id') == 'select'), login)
            for private_step in ('prepare', 'stop_prepare'):
                matches = [i for i, step in enumerate(steps) if step.get('id') == private_step]
                for index in matches:
                    self.assertLess(2, index)
        smoke_steps = self.smoke['jobs']['smoke']['steps']
        smoke_login = next(step for step in smoke_steps if step.get('uses', '').startswith('azure/login@'))
        smoke_session = next(step for step in smoke_steps if step.get('id') == 'azure_session')
        for job in self.jobs.values():
            steps = job['steps']
            login_index = next(i for i, step in enumerate(steps) if step.get('uses', '').startswith('azure/login@'))
            actual_login = dict(steps[login_index]); actual_login.pop('id', None)
            self.assertEqual(smoke_login, actual_login)
            self.assertEqual(smoke_session, steps[login_index + 1])

    def test_b10_routes_c0_and_c1_without_the_a01_full_c0_job(self):
        # B10 reuses the B04 two-phase workflow while retaining A01's three jobs.
        for scenario, expected in (('A01', ['probe', 'full-C0', 'full-C3']),
                                   ('B04', ['probe', 'full-C3']),
                                   ('B10', ['probe', 'full-C3'])):
            selected = []
            for name, job in self.jobs.items():
                predicate = job['if'].replace('always()', 'True').replace("needs.authorize.result == 'success'", 'True').replace('needs.authorize.outputs.authorized_attempt == github.run_attempt', 'True').replace('needs.probe.outputs.full_allowed', "'true'")
                for field in ('test_handler_refresh_path', 'test_native_authentication'):
                    predicate = predicate.replace('!inputs.' + field, 'not inputs.' + field)
                for field, value in {'scenario': scenario, 'run_kind': 'smoke', 'items': 'all',
                                     'capture_authentication_metadata': False, 'test_handler_refresh_path': False,
                                     'test_native_authentication': False}.items():
                    predicate = predicate.replace('inputs.' + field, repr(value))
                if eval(predicate.replace('&&', ' and ').replace('||', ' or '), {'__builtins__': {}}, {}):
                    selected.append(name)
            self.assertEqual(expected, selected)
        for name, phase in (('probe', 'C0'), ('full-C3', 'C1')):
            job = self.jobs[name]
            phase_expression = job['env']['PARCHWELL_PHASE'][3:-3].replace('inputs.scenario', repr('B10'))
            self.assertEqual(phase, eval(phase_expression.replace('&&', ' and ').replace('||', ' or '), {'__builtins__': {}}, {}))
            for step, suffix in (('upload_candidate', 'candidate'), ('upload_pods', 'pods')):
                self.assertIn(f"'b10-{phase}'", self.steps(job)[step]['with']['name'])
                self.assertIn(f"-{suffix}-${{{{ github.run_id }}}}-${{{{ github.run_attempt }}}}", self.steps(job)[step]['with']['name'])

    def test_refresh_path_admission_factors_preserve_batch_parentheses_and_cleanup(self):
        auth_guard = 'needs.authorize.outputs.authorized_attempt == github.run_attempt'
        auth_always = "always() && needs.authorize.result == 'success' && needs.authorize.outputs.authorized_attempt == github.run_attempt"
        factor = "(!inputs.test_handler_refresh_path || (inputs.scenario == 'probe-batch-2' && inputs.run_kind == 'smoke' && inputs.items == 'authentication-controls' && inputs.capture_authentication_metadata))"
        batch = self.all_jobs['batch']
        self.assertEqual(f"{auth_guard} && (inputs.scenario == 'probe-batch' || inputs.scenario == 'probe-batch-2' || inputs.scenario == 'probe-batch-3' || inputs.scenario == 'idle-observation' || inputs.scenario == 'ledger-batch') && {factor} && " + NATIVE_FACTOR, batch['if'])
        stop = self.all_jobs['batch-stop']
        expected_stop = "((inputs.scenario == 'probe-batch' && !inputs.capture_authentication_metadata) || (inputs.scenario == 'probe-batch-2' && ((inputs.run_kind == 'smoke' && ((inputs.items == 'all' && !inputs.capture_authentication_metadata) || (inputs.items == 'authentication-controls' && inputs.capture_authentication_metadata))) || (inputs.run_kind == 'batch' && !inputs.capture_authentication_metadata && contains(fromJSON('[\"all\",\"B08\",\"E01\",\"F06\",\"B08,E01\",\"B08,F06\",\"E01,F06\",\"B08,E01,F06\"]'), inputs.items)))) || (inputs.scenario == 'probe-batch-3' && (inputs.run_kind == 'smoke' || inputs.run_kind == 'batch') && contains(fromJSON('[\"A05\",\"A06\",\"A05,A06\",\"D01\",\"D03\",\"D01,D03\"]'), inputs.items) && !inputs.capture_authentication_metadata) || (inputs.scenario == 'idle-observation' && (inputs.run_kind == 'smoke' || inputs.run_kind == 'batch') && contains(fromJSON('[\"all\",\"A02\",\"A03\",\"A04\",\"A02,A03\",\"A02,A04\",\"A03,A04\",\"A02,A03,A04\"]'), inputs.items) && !inputs.capture_authentication_metadata) || (inputs.scenario == 'ledger-batch' && (inputs.run_kind == 'smoke' || inputs.run_kind == 'batch') && inputs.items == 'all' && !inputs.capture_authentication_metadata))"
        self.assertEqual(f"{auth_always} && {expected_stop} && {factor} && " + NATIVE_FACTOR, stop['if'])
        self.assertIn('PARCHWELL_TEST_HANDLER_REFRESH_PATH', batch['env'])
        self.assertIn('PARCHWELL_TEST_NATIVE_AUTHENTICATION', batch['env'])
        steps = self.steps(batch)
        self.assertEqual("always() && steps.prepare.outcome == 'success' && steps.azure_session.outcome == 'success'", steps['destroy']['if'])
        self.assertEqual("always() && steps.prepare.outcome == 'success' && steps.azure_session.outcome == 'success' && steps.credentials.outcome == 'success'", steps['delete_workload']['if'])
        for job in self.all_jobs.values():
            if 'if' in job:
                self.assertIn(factor, job['if'])
                self.assertIn(NATIVE_FACTOR, job['if'])

    def test_refresh_path_job_predicates_admit_only_exact_tuple(self):
        def admitted(source, values):
            evaluated = source.replace('always()', 'True').replace("needs.authorize.result == 'success'", 'True').replace('needs.authorize.outputs.authorized_attempt == github.run_attempt', 'True')
            for field in ('capture_authentication_metadata', 'test_handler_refresh_path', 'test_native_authentication'):
                evaluated = evaluated.replace('!inputs.' + field, 'not inputs.' + field)
            evaluated = evaluated.replace('&&', ' and ').replace('||', ' or ')
            for name, value in values.items():
                evaluated = evaluated.replace('inputs.' + name, repr(value))
            context = {
                'contains': lambda candidates, value: any(str(candidate).casefold() == str(value).casefold() for candidate in candidates),
                'fromJSON': json.loads,
            }
            return bool(eval(evaluated, {'__builtins__': {}}, context))

        valid = {'scenario': 'probe-batch-2', 'run_kind': 'smoke', 'items': 'authentication-controls',
                 'capture_authentication_metadata': True, 'test_handler_refresh_path': True,
                 'test_native_authentication': False}
        self.assertTrue(admitted(self.all_jobs['batch']['if'], valid))
        self.assertTrue(admitted(self.all_jobs['batch-stop']['if'], valid))
        for invalid in (
                {**valid, 'scenario': 'probe-batch'},
                {**valid, 'run_kind': 'batch'},
                {**valid, 'items': 'all'},
                {**valid, 'capture_authentication_metadata': False}):
            self.assertFalse(admitted(self.all_jobs['batch']['if'], invalid))
            self.assertFalse(admitted(self.all_jobs['batch-stop']['if'], invalid))
        legacy = {**valid, 'scenario': 'probe-batch', 'test_handler_refresh_path': False, 'test_native_authentication': False,
                  'capture_authentication_metadata': False}
        self.assertTrue(admitted(self.all_jobs['batch']['if'], legacy))
        native = {**valid, 'test_handler_refresh_path': False, 'test_native_authentication': True}
        self.assertTrue(admitted(self.all_jobs['batch']['if'], native))
        self.assertTrue(admitted(self.all_jobs['batch-stop']['if'], native))
        for invalid in (
                {**native, 'test_handler_refresh_path': True},
                {**native, 'capture_authentication_metadata': False},
                {**native, 'items': 'all'},
                {**native, 'run_kind': 'batch'},
                {**native, 'scenario': 'probe-batch'}):
            self.assertFalse(admitted(self.all_jobs['batch']['if'], invalid))
            self.assertFalse(admitted(self.all_jobs['batch-stop']['if'], invalid))

    def test_reports_and_cleanup(self):
        expected_workload_steps = {
            'probe': 'images cluster_init start cluster_plan cluster_apply ephemeral_init ephemeral_plan ephemeral_apply dns credentials namespace repeats judge candidate upload_candidate upload_pods archive upload_archive_manifest delete_workload destroy',
            'full-C0': 'images cluster_init start cluster_plan cluster_apply ephemeral_init ephemeral_plan ephemeral_apply dns credentials namespace repeats judge candidate upload_candidate upload_pods archive upload_archive_manifest delete_workload destroy',
            'full-C3': 'tools prepare images cluster_init start cluster_plan cluster_apply ephemeral_init ephemeral_plan ephemeral_apply dns credentials namespace repeats judge candidate upload_candidate upload_pods archive upload_archive_manifest delete_workload destroy',
        }
        for name, job in self.jobs.items():
            steps = self.steps(job)
            self.assertIn('select', steps['report']['env']['REQUIRED_STEPS'])
            self.assertEqual(expected_workload_steps[name], steps['report']['env']['WORKLOAD_STEPS'])
            self.assertEqual("always() && steps.prepare.outcome == 'success' && steps.azure_session.outcome == 'success' && steps.credentials.outcome == 'success'", steps['delete_workload']['if'])
            self.assertEqual("always() && steps.prepare.outcome == 'success' && steps.azure_session.outcome == 'success'", steps['destroy']['if'])
            required = steps['report']['env']['REQUIRED_STEPS'].split()
            self.assertIn('select', required)
        final = self.steps(self.jobs['full-C3'])
        self.assertEqual('guard checkout select allowed stop_prepare login azure_session tools prepare images cluster_init start cluster_plan cluster_apply ephemeral_init ephemeral_plan ephemeral_apply dns credentials namespace repeats judge candidate upload_candidate upload_pods archive upload_archive_manifest delete_workload destroy leftover_credentials leftover_policies disable_dns_logging stop science_report report'.split(),
                         [step['id'] for step in self.jobs['full-C3']['steps'] if 'id' in step])
        stops = [(name, step) for name, job in self.jobs.items() for step in job['steps'] if 'lifecycle.sh stop-cluster' in step.get('run', '')]
        self.assertEqual(1, len(stops))
        self.assertEqual('full-C3', stops[0][0])
        self.assertEqual("always() && steps.stop_prepare.outcome == 'success' && steps.azure_session.outcome == 'success'", stops[0][1]['if'])
        self.assertEqual('${{ needs.probe.outputs.loadgen_digest }}', final['allowed']['env']['LOADGEN_DIGEST'])
        self.assertEqual('${{ needs.probe.outputs.verifier_digest }}', final['allowed']['env']['VERIFIER_DIGEST'])
        self.assertEqual('${{ needs.full-C0.result }}', final['allowed']['env']['FULL_C0_RESULT'])
        self.assertNotIn("needs['full-C0']", self.text)
        self.assertIn('prepare-stop', final['stop_prepare']['run'])
        self.assertEqual('${{ steps.stop_prepare.outputs.private_directory }}', final['stop']['env']['STOP_PRIVATE_DIRECTORY'])
        self.assertEqual('true', self.steps(self.jobs['full-C0'])['report']['env']['WORKLOAD'])
        self.assertEqual('guard checkout select tools prepare azure_session',
                         self.steps(self.jobs['probe'])['report']['env']['REQUIRED_STEPS'])
        self.assertEqual('guard checkout select tools prepare azure_session',
                         self.steps(self.jobs['full-C0'])['report']['env']['REQUIRED_STEPS'])
        self.assertEqual('guard checkout select allowed stop_prepare azure_session stop',
                         final['report']['env']['REQUIRED_STEPS'])

    def test_final_workload_predicates_and_exact_job_order(self):
        expected_ids = {
            'probe': 'guard checkout select rehearsal tools prepare login azure_session images cluster_init start cluster_plan cluster_apply ephemeral_init ephemeral_plan ephemeral_apply dns credentials namespace repeats judge candidate upload_candidate upload_pods archive upload_archive_manifest delete_workload disable_dns_logging destroy science_report report'.split(),
            'full-C0': 'guard checkout select tools prepare login azure_session images cluster_init start cluster_plan cluster_apply ephemeral_init ephemeral_plan ephemeral_apply dns credentials namespace repeats judge candidate upload_candidate upload_pods archive upload_archive_manifest delete_workload destroy science_report report'.split(),
            'full-C3': 'guard checkout select allowed stop_prepare login azure_session tools prepare images cluster_init start cluster_plan cluster_apply ephemeral_init ephemeral_plan ephemeral_apply dns credentials namespace repeats judge candidate upload_candidate upload_pods archive upload_archive_manifest delete_workload destroy leftover_credentials leftover_policies disable_dns_logging stop science_report report'.split(),
        }
        for name, job in self.jobs.items():
            self.assertEqual(expected_ids[name], [step['id'] for step in job['steps'] if 'id' in step])
        final_steps = self.jobs['full-C3']['steps']
        start = next(i for i, step in enumerate(final_steps) if step.get('name') == 'Install the pinned Terraform')
        end = next(i for i, step in enumerate(final_steps) if step.get('id') == 'repeats')
        for step in final_steps[start:end + 1]:
            expected = "steps.allowed.outputs.workload == 'true'"
            if step.get('id') == 'tools':
                expected += " || inputs.scenario == 'K03-producer' || inputs.scenario == 'K04' || inputs.scenario == 'K03-heap-limit'"
            self.assertEqual(expected, step['if'])

    @staticmethod
    def evaluate(source, scenario):
        """Evaluate a workflow expression that depends on the scenario input only (every other input at its default)."""
        evaluated = source.strip()
        if evaluated.startswith('${{'):
            evaluated = evaluated[3:-2]
        inputs = {'scenario': scenario, 'run_kind': 'smoke', 'items': 'all', 'capture_authentication_metadata': False,
                  'test_handler_refresh_path': False, 'test_native_authentication': False}
        evaluated = evaluated.replace('always()', 'True').replace("needs.authorize.result == 'success'", 'True').replace('needs.authorize.outputs.authorized_attempt == github.run_attempt', 'True').replace("needs.probe.outputs.full_allowed", "'true'")
        for name in ('capture_authentication_metadata', 'test_handler_refresh_path', 'test_native_authentication'):
            evaluated = evaluated.replace('!inputs.' + name, 'not inputs.' + name)
        evaluated = evaluated.replace('&&', ' and ').replace('||', ' or ')
        for name, value in inputs.items():
            evaluated = evaluated.replace('inputs.' + name, repr(value))
        return eval(evaluated, {'__builtins__': {}}, {})

    # Plan consumer-jobs T1
    def test_consumer_options_and_triggers(self):
        self.assertEqual(['workflow_dispatch'], list(self.workflow['on']))
        self.assertEqual(['A01', 'B04', 'B10', 'C03', 'C10', 'C01', 'C18', 'C06', 'C04', 'C02', 'C07', 'C14', 'K02', 'K03', 'K03-producer', 'K04', 'K03-heap-limit', 'C09', 'H02', 'probe-batch', 'probe-batch-2', 'probe-batch-3', 'idle-observation', 'ledger-batch'],
                         self.workflow['on']['workflow_dispatch']['inputs']['scenario']['options'])
        self.assertEqual('A01', self.workflow['on']['workflow_dispatch']['inputs']['scenario']['default'])

    # Plan consumer-jobs T2
    def test_consumer_scenarios_take_the_b04_route(self):
        expected = {'A01': ('probe', 'C3'), 'B04': ('C0', 'C1'), 'B10': ('C0', 'C1'),
                    'C03': ('C0', 'C1'), 'C10': ('C0', 'C1'), 'C01': ('C0', 'C1'), 'C18': ('C0', 'C1'), 'C06': ('C0', 'C1'), 'C04': ('C0', 'C1'), 'C02': ('C0', 'C1'), 'C07': ('C0', 'C1'), 'C14': ('C0', 'C1'), 'K02': ('C0', 'C1'), 'K03': ('C0', 'C1'), 'K03-producer': ('C0', 'C1'), 'K04': ('C0', 'C1'), 'K03-heap-limit': ('C0', 'C1'), 'C09': ('C0', 'C1'), 'H02': ('C0', 'C3')}
        for scenario, (probe, full_c3) in expected.items():
            with self.subTest(scenario=scenario):
                self.assertEqual(probe, self.evaluate(self.jobs['probe']['env']['PARCHWELL_PHASE'], scenario))
                self.assertEqual(full_c3, self.evaluate(self.jobs['full-C3']['env']['PARCHWELL_PHASE'], scenario))
                self.assertEqual(scenario == 'A01', bool(self.evaluate(self.jobs['full-C0']['if'], scenario)))

    # Issue 1134: remove the pre-environment dispatch budget gate wiring so historical hashes verify unchanged.
    def without_dispatch_budget_gate(self):
        text = self.text
        authorize_block = """  authorize:
    name: Authorize dispatch
    runs-on: ubuntu-24.04
    timeout-minutes: 5
    permissions:
      actions: read
      contents: read
      issues: read
    outputs:
      authorized_attempt: ${{ steps.budget.outputs.authorized_attempt }}
    steps:
      - name: Check out the main head this run started from
        id: checkout
        uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          ref: ${{ github.sha }}
          persist-credentials: false
      - name: Check dispatch authorization, rehearsal, and run budget
        id: budget
        shell: bash
        env:
          GITHUB_TOKEN: ${{ github.token }}
          ISSUE_NUMBER: ${{ inputs.issue_number }}
          SCENARIO: ${{ inputs.scenario }}
          RUN_KIND: ${{ inputs.run_kind }}
        run: python3 -I scripts/dispatch-budget-gate.py --workflow scenario.yml --issue-number "$ISSUE_NUMBER" --scenario "$SCENARIO" --run-kind "$RUN_KIND" --github-output "$GITHUB_OUTPUT" --step-summary "$GITHUB_STEP_SUMMARY"
"""
        replacements = (
            ('run-name: "Scenario ${{ inputs.scenario }} (${{ inputs.run_kind }}) issue #${{ inputs.issue_number }}"\n', '', 1),
            ('      issue_number:\n        description: Authorizing GitHub issue number\n        type: string\n        required: true\n', '', 1),
            ('permissions:\n  contents: read\n', 'permissions:\n  actions: read\n  contents: read\n  id-token: write\n', 1),
            (authorize_block, '', 1),
            ('    needs: [authorize]\n', '', 2),
            ('    needs: [authorize, probe]\n', '    needs: [probe]\n', 1),
            ('    needs: [authorize, probe, full-C0]\n', '    needs: [probe, full-C0]\n', 1),
            ('    needs: [authorize, batch]\n', '    needs: [batch]\n', 1),
            ('    if: needs.authorize.outputs.authorized_attempt == github.run_attempt && (', '    if: (', 3),
            ("    if: always() && needs.authorize.result == 'success' && needs.authorize.outputs.authorized_attempt == github.run_attempt && (inputs.scenario != 'probe-batch' && inputs.scenario != 'probe-batch-2' && inputs.scenario != 'probe-batch-3' && inputs.scenario != 'idle-observation' && inputs.scenario != 'ledger-batch')", "    if: (always() && inputs.scenario != 'probe-batch' && inputs.scenario != 'probe-batch-2' && inputs.scenario != 'probe-batch-3' && inputs.scenario != 'idle-observation' && inputs.scenario != 'ledger-batch')", 1),
            ("    if: always() && needs.authorize.result == 'success' && needs.authorize.outputs.authorized_attempt == github.run_attempt && ((inputs.scenario == 'probe-batch' && !inputs.capture_authentication_metadata) || (inputs.scenario == 'probe-batch-2' && ((inputs.run_kind == 'smoke' && ((inputs.items == 'all' && !inputs.capture_authentication_metadata) || (inputs.items == 'authentication-controls' && inputs.capture_authentication_metadata))) || (inputs.run_kind == 'batch' && !inputs.capture_authentication_metadata && contains(fromJSON('[\"all\",\"B08\",\"E01\",\"F06\",\"B08,E01\",\"B08,F06\",\"E01,F06\",\"B08,E01,F06\"]'), inputs.items)))) || (inputs.scenario == 'probe-batch-3' && (inputs.run_kind == 'smoke' || inputs.run_kind == 'batch') && contains(fromJSON('[\"A05\",\"A06\",\"A05,A06\",\"D01\",\"D03\",\"D01,D03\"]'), inputs.items) && !inputs.capture_authentication_metadata) || (inputs.scenario == 'idle-observation' && (inputs.run_kind == 'smoke' || inputs.run_kind == 'batch') && contains(fromJSON('[\"all\",\"A02\",\"A03\",\"A04\",\"A02,A03\",\"A02,A04\",\"A03,A04\",\"A02,A03,A04\"]'), inputs.items) && !inputs.capture_authentication_metadata) || (inputs.scenario == 'ledger-batch' && (inputs.run_kind == 'smoke' || inputs.run_kind == 'batch') && inputs.items == 'all' && !inputs.capture_authentication_metadata))", "    if: (always() && ((inputs.scenario == 'probe-batch' && !inputs.capture_authentication_metadata) || (inputs.scenario == 'probe-batch-2' && ((inputs.run_kind == 'smoke' && ((inputs.items == 'all' && !inputs.capture_authentication_metadata) || (inputs.items == 'authentication-controls' && inputs.capture_authentication_metadata))) || (inputs.run_kind == 'batch' && !inputs.capture_authentication_metadata && contains(fromJSON('[\"all\",\"B08\",\"E01\",\"F06\",\"B08,E01\",\"B08,F06\",\"E01,F06\",\"B08,E01,F06\"]'), inputs.items)))) || (inputs.scenario == 'probe-batch-3' && (inputs.run_kind == 'smoke' || inputs.run_kind == 'batch') && contains(fromJSON('[\"A05\",\"A06\",\"A05,A06\",\"D01\",\"D03\",\"D01,D03\"]'), inputs.items) && !inputs.capture_authentication_metadata) || (inputs.scenario == 'idle-observation' && (inputs.run_kind == 'smoke' || inputs.run_kind == 'batch') && contains(fromJSON('[\"all\",\"A02\",\"A03\",\"A04\",\"A02,A03\",\"A02,A04\",\"A03,A04\",\"A02,A03,A04\"]'), inputs.items) && !inputs.capture_authentication_metadata) || (inputs.scenario == 'ledger-batch' && (inputs.run_kind == 'smoke' || inputs.run_kind == 'batch') && inputs.items == 'all' && !inputs.capture_authentication_metadata)))", 1),
            ('    permissions:\n      actions: read\n      contents: read\n      id-token: write\n', '', 1),
            ('    permissions:\n      contents: read\n      id-token: write\n', '', 4),
        )
        for added, replacement, count in replacements:
            self.assertEqual(count, text.count(added), added)
            text = text.replace(added, replacement)
        return text

    # Issue 1102: the workflow without the probe-batch-3 admissions is the version that the tests below pin.
    def without_probe_batch_3(self):
        text = self.without_dispatch_budget_gate()
        stop = (" || (inputs.scenario == 'probe-batch-3' && (inputs.run_kind == 'smoke' || inputs.run_kind == 'batch') && "
                "contains(fromJSON('[\"A05\",\"A06\",\"A05,A06\",\"D01\",\"D03\",\"D01,D03\"]'), inputs.items) && !inputs.capture_authentication_metadata)")
        for added, count in (('          - probe-batch-3\n', 1), ('probe-batch-3: A05, A06 or A05,A06, or D01, D03 or D01,D03; ', 1),
                             (" && inputs.scenario != 'probe-batch-3'", 3), (" || inputs.scenario == 'probe-batch-3'", 4), (stop, 1)):
            self.assertEqual(count, text.count(added), added)
            text = text.replace(added, '')
        return text

    # Plan h02-run Z1 (3C.1): the workflow differs from its base version only by the H02 admissions below.
    def without_h02(self):
        text = self.without_probe_batch_3()
        for added, replacement, count in (
                ("          - H02\n", '', 1), (" || inputs.scenario == 'H02') && 'C0'", ") && 'C0'", 1),
                (" || inputs.scenario == 'H02' && 'h02-C0'", '', 3), (" && inputs.scenario != 'H02'", '', 1),
                ("      TF_VAR_eventhubs_legacy_log_format_enabled: ${{ inputs.scenario == 'H02' && 'true' || 'false' }}\n", '', 1),
                ("            H02) printf 'workload=false\\n' >> \"$GITHUB_OUTPUT\" ;;\n", '', 1)):
            self.assertEqual(count, text.count(added), added)
            text = text.replace(added, replacement)
        return text

    def test_h02_admission_is_the_only_change_to_the_scenario_workflow(self):
        self.assertEqual('ebf8309076917db7436cfef2be4a415f7f0f07231f6e5fde6403d5e99c997c7d', hashlib.sha256(self.without_h02().encode()).hexdigest())

    # Plan h02-run Z2
    def test_h02_only_the_probe_job_runs_the_workload_and_sets_the_log_format(self):
        expression = self.jobs['probe']['env']['TF_VAR_eventhubs_legacy_log_format_enabled']
        for scenario, expected in (('H02', 'true'), ('C01', 'false'), ('C09', 'false')):
            with self.subTest(scenario=scenario):
                self.assertEqual(expected, self.evaluate(expression, scenario))
        for name in ('full-C0', 'full-C3'):
            self.assertNotIn('TF_VAR_eventhubs_legacy_log_format_enabled', self.jobs[name]['env'])
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / 'output'
            output.touch()
            completed = subprocess.run(['bash', '-euo', 'pipefail', '-c', self.steps(self.jobs['full-C3'])['allowed']['run']],
                                       env={'PATH': os.environ['PATH'], 'PARCHWELL_SCENARIO': 'H02', 'GITHUB_OUTPUT': str(output)},
                                       capture_output=True, text=True)
            self.assertEqual((0, 'workload=false\n'), (completed.returncode, output.read_text()), completed.stderr)

    # Plan h02-run Z2: with no workload, the stop-only job passes on its seven required steps and fails without any one of them.
    def test_h02_stop_only_job_reports_on_its_required_steps(self):
        listed = {key: value for key, value in self.steps(self.jobs['full-C3'])['report']['env'].items()
                  if key in ('REQUIRED_STEPS', 'WORKLOAD_STEPS')}
        required = listed['REQUIRED_STEPS'].split()
        self.assertEqual(7, len(required))
        for missing in (None, *required):
            with self.subTest(missing=missing), tempfile.TemporaryDirectory() as temporary:
                env = dict(os.environ, **listed, STEP_RESULTS=json.dumps({step: {'outcome': 'success'} for step in required if step != missing}),
                           JOB_STATUS='success', WORKLOAD='false', PARCHWELL_SCENARIO='H02', PARCHWELL_PHASE='C3',
                           GITHUB_STEP_SUMMARY=str(Path(temporary) / 'summary'))
                env.pop('PARCHWELL_ARTIFACT_DIRECTORY', None)
                completed = subprocess.run(['python3', 'infra/scripts/phase/phase.py', 'report'], cwd=REPO, env=env,
                                           capture_output=True, text=True)
                self.assertEqual(0 if missing is None else 1, completed.returncode, completed.stdout + completed.stderr)

    # Plan c09-run W1: the workflow differs from its base version only by the C09 admissions. Actions checks out one commit, so the base is
    # its hash: the workflow without the admissions below must be the base file byte for byte.
    def test_c09_admission_is_the_only_change_to_the_scenario_workflow(self):
        text = self.without_h02()
        for added, count in (("          - C09\n", 1),
                             (" || inputs.scenario == 'C09') && 'C0'", 1), (" || inputs.scenario == 'C09') && 'C1'", 1),
                             (" && inputs.scenario != 'C09' && needs.probe", 1), ("|C09) bash", 1),
                             (" || inputs.scenario == 'C09' && 'c09-C0'", 3), (" || inputs.scenario == 'C09' && 'c09-C1'", 3)):
            self.assertEqual(count, text.count(added), added)
            text = text.replace(added, {" || inputs.scenario == 'C09') && 'C0'": ") && 'C0'", " || inputs.scenario == 'C09') && 'C1'": ") && 'C1'",
                                        " && inputs.scenario != 'C09' && needs.probe": " && needs.probe", "|C09) bash": ") bash"}.get(added, ''))
        self.assertEqual('7d367e97813277da1095bd1efc988cb8fd6fd38623466d851a7590f7f71d82d3', hashlib.sha256(text.encode()).hexdigest())

    # Plan consumer-jobs T3
    def test_consumer_artifact_names(self):
        for job, phase_name, fallback in (('probe', 'C0', 'a01-probe'), ('full-C3', 'C1', 'a01-C3')):
            uploads = [step for step in self.jobs[job]['steps'] if step.get('uses', '').startswith('actions/upload-artifact@')]
            self.assertEqual(3, len(uploads))
            for step, kind in zip(uploads, ('candidate', 'pods', 'archive')):
                for scenario, prefix in (('C03', f'c03-{phase_name}'), ('C10', f'c10-{phase_name}'), ('C01', f'c01-{phase_name}'), ('C18', f'c18-{phase_name}'), ('C06', f'c06-{phase_name}'), ('C04', f'c04-{phase_name}'), ('C02', f'c02-{phase_name}'), ('C07', f'c07-{phase_name}'), ('C14', f'c14-{phase_name}'), ('K02', f'k02-{phase_name}'), ('K03', f'k03-{phase_name}'), ('K03-producer', f'k03-producer-{phase_name}'), ('K04', f'k04-{phase_name}'), ('K03-heap-limit', f'k03-heap-limit-{phase_name}'), ('C09', f'c09-{phase_name}'), ('H02', 'h02-C0' if job == 'probe' else fallback),
                                         ('B04', f'b04-{phase_name}'), ('B10', f'b10-{phase_name}'), ('A01', fallback)):
                    with self.subTest(job=job, kind=kind, scenario=scenario):
                        name = self.evaluate(step['with']['name'].split('}}')[0] + '}}', scenario)
                        self.assertEqual(prefix, name)
                        self.assertTrue(step['with']['name'].endswith(f'-{kind}-${{{{ github.run_id }}}}-${{{{ github.run_attempt }}}}'))

    # Plan k03-producer-run W1
    def test_k03_producer_topic_variable_is_set_in_the_two_phase_jobs_only(self):
        value = "${{ (inputs.scenario == 'K03-producer' || inputs.scenario == 'K03-heap-limit') && 'true' || 'false' }}"
        self.assertEqual({'probe': value, 'full-C3': value},
                         {name: job['env']['TF_VAR_k03_producer_topic_enabled'] for name, job in self.all_jobs.items()
                          if 'TF_VAR_k03_producer_topic_enabled' in job.get('env', {})})
        for scenario, expected in (('K03-producer', 'true'), ('K03-heap-limit', 'true'), ('K03', 'false')):
            with self.subTest(scenario=scenario):
                self.assertEqual(expected, self.evaluate(value, scenario))

    # Plan k03-producer-run W2, with the condition of plan check 8010184888 (lost-runner and unconfirmed-delete cleanup)
    def test_k03_producer_leftover_policy_cleanup(self):
        job = self.jobs['full-C3']
        steps = self.steps(job)
        credentials, policies = steps['leftover_credentials'], steps['leftover_policies']
        self.assertEqual("always() && (inputs.scenario == 'K03-producer' || inputs.scenario == 'K04' || inputs.scenario == 'K03-heap-limit') && steps.credentials.outcome != 'success' && "
                         "steps.azure_session.outcome == 'success' && steps.tools.outcome == 'success'", credentials['if'])
        self.assertEqual("always() && (inputs.scenario == 'K03-producer' || inputs.scenario == 'K03-heap-limit') && steps.leftover_credentials.outcome == 'success'", policies['if'])
        self.assertEqual('bash infra/scripts/lifecycle/lifecycle.sh credentials', credentials['run'])
        self.assertEqual('bash infra/scripts/phase/phase.sh cleanup-k03-producer-smoke', policies['run'])
        self.assertEqual({'PARCHWELL_RUN_ID': "${{ inputs.scenario == 'K03-heap-limit' && 'k03-heap-limit' || 'k03-producer' }}-${{ github.run_id }}-${{ github.run_attempt }}"}, policies['env'])
        self.assertEqual(['10', '10'], [credentials['timeout-minutes'], policies['timeout-minutes']])
        ids = [step.get('id') for step in job['steps']]
        self.assertEqual(['leftover_credentials', 'leftover_policies', 'disable_dns_logging', 'stop'], ids[ids.index('leftover_credentials'):][:4])
        self.assertEqual("always() && steps.stop_prepare.outcome == 'success' && steps.azure_session.outcome == 'success'",
                         steps['stop']['if'])

        def admitted(scenario, outcome):
            source = credentials['if'].replace('steps.credentials.outcome', repr(outcome))
            for name in ('azure_session', 'tools'):
                source = source.replace(f'steps.{name}.outcome', repr('success'))
            return self.evaluate(source, scenario)

        for outcome, expected in (('skipped', True), ('failure', True), ('success', False)):
            with self.subTest(outcome=outcome):
                self.assertEqual(expected, admitted('K03-producer', outcome))
                self.assertFalse(admitted('K03', outcome))
                self.assertEqual(expected, admitted('K04', outcome))
                self.assertEqual(expected, admitted('K03-heap-limit', outcome))

    # Plan k04-run W1 and W5: both jobs turn CoreDNS query logging off, whatever ran before, and job full-C3 also when job probe never did
    def test_k04_query_logging_is_turned_off_in_both_jobs(self):
        probe, full = self.steps(self.jobs['probe']), self.steps(self.jobs['full-C3'])
        self.assertNotIn('disable_dns_logging', self.steps(self.jobs['full-C0']))
        conditions = {
            'probe': "always() && inputs.scenario == 'K04' && steps.azure_session.outcome == 'success' && steps.credentials.outcome == 'success'",
            'full-C3': "always() && inputs.scenario == 'K04' && steps.azure_session.outcome == 'success' && "
                       "(steps.credentials.outcome == 'success' || steps.leftover_credentials.outcome == 'success')"}
        for job, steps in (('probe', probe), ('full-C3', full)):
            with self.subTest(job=job):
                self.assertEqual({'name': 'Turn off CoreDNS query logging', 'id': 'disable_dns_logging', 'if': conditions[job],
                                  'timeout-minutes': '10', 'shell': 'bash', 'run': 'bash infra/scripts/phase/phase.sh disable-dns-logging'},
                                 steps['disable_dns_logging'])
                for step in self.jobs[job]['steps']:
                    for listed in ('REQUIRED_STEPS', 'WORKLOAD_STEPS'):
                        self.assertNotIn('disable_dns_logging', step.get('env', {}).get(listed, ''))
        names = [step['name'] for step in self.jobs['probe']['steps']]
        self.assertEqual(names.index('Turn off CoreDNS query logging') + 1, names.index('Destroy ephemeral infrastructure'))
        names = [step['name'] for step in self.jobs['full-C3']['steps']]
        self.assertEqual(names.index('Turn off CoreDNS query logging') + 1, names.index('Stop the cluster at dispatch end'))
        self.assertEqual("steps.allowed.outputs.workload == 'true' || inputs.scenario == 'K03-producer' || inputs.scenario == 'K04' || inputs.scenario == 'K03-heap-limit'",
                         full['tools']['if'])

    # Plan consumer-jobs T4
    def test_consumer_image_steps_carry_the_enrichment_digest(self):
        self.assertEqual('${{ steps.images.outputs.enrichment_digest }}', self.jobs['probe']['outputs']['enrichment_digest'])
        steps = self.steps(self.jobs['full-C3'])
        for name in ('allowed', 'images'):
            self.assertEqual('${{ needs.probe.outputs.enrichment_digest }}', steps[name]['env']['ENRICHMENT_DIGEST'], name)
        self.assertIn('C03|C10|C01|C18|C06|C04|C02|C07|C14|K02|K03|K03-producer|K04|K03-heap-limit|C09) bash infra/scripts/phase/phase.sh allow-images ;;', steps['allowed']['run'])

    def test_artifacts_and_image_reuse(self):
        expected_prefixes = {
            'probe': "${{ inputs.scenario == 'B04' && 'b04-C0' || inputs.scenario == 'B10' && 'b10-C0' || inputs.scenario == 'C03' && 'c03-C0' || inputs.scenario == 'C10' && 'c10-C0' || inputs.scenario == 'C01' && 'c01-C0' || inputs.scenario == 'C04' && 'c04-C0' || inputs.scenario == 'C06' && 'c06-C0' || inputs.scenario == 'C02' && 'c02-C0' || inputs.scenario == 'C07' && 'c07-C0' || inputs.scenario == 'C14' && 'c14-C0' || inputs.scenario == 'K02' && 'k02-C0' || inputs.scenario == 'K03' && 'k03-C0' || inputs.scenario == 'K03-producer' && 'k03-producer-C0' || inputs.scenario == 'K04' && 'k04-C0' || inputs.scenario == 'K03-heap-limit' && 'k03-heap-limit-C0' || inputs.scenario == 'C18' && 'c18-C0' || inputs.scenario == 'C09' && 'c09-C0' || inputs.scenario == 'H02' && 'h02-C0' || 'a01-probe' }}",
            'full-C0': 'a01-C0',
            'full-C3': "${{ inputs.scenario == 'B04' && 'b04-C1' || inputs.scenario == 'B10' && 'b10-C1' || inputs.scenario == 'C03' && 'c03-C1' || inputs.scenario == 'C10' && 'c10-C1' || inputs.scenario == 'C01' && 'c01-C1' || inputs.scenario == 'C04' && 'c04-C1' || inputs.scenario == 'C06' && 'c06-C1' || inputs.scenario == 'C02' && 'c02-C1' || inputs.scenario == 'C07' && 'c07-C1' || inputs.scenario == 'C14' && 'c14-C1' || inputs.scenario == 'K02' && 'k02-C1' || inputs.scenario == 'K03' && 'k03-C1' || inputs.scenario == 'K03-producer' && 'k03-producer-C1' || inputs.scenario == 'K04' && 'k04-C1' || inputs.scenario == 'K03-heap-limit' && 'k03-heap-limit-C1' || inputs.scenario == 'C18' && 'c18-C1' || inputs.scenario == 'C09' && 'c09-C1' || 'a01-C3' }}",
        }
        for name, job in self.jobs.items():
            uploads = [step for step in job['steps'] if step.get('uses', '').startswith('actions/upload-artifact@')]
            self.assertEqual(3, len(uploads))
            for step, kind, path in ((uploads[0], 'candidate', '${{ env.PARCHWELL_CANDIDATE_DIRECTORY }}/candidate.json'),
                                     (uploads[1], 'pods', '${{ env.PARCHWELL_ARTIFACT_DIRECTORY }}')):
                prefix = expected_prefixes[name]
                expected = f'{prefix}-{kind}-${{{{ github.run_id }}}}-${{{{ github.run_attempt }}}}'
                self.assertEqual(expected, step['with']['name'])
                self.assertEqual(path, step['with']['path'])
                self.assertEqual('90', step['with']['retention-days'])
                self.assertEqual('5', step['timeout-minutes'])
                self.assertEqual('error', step['with']['if-no-files-found'])
        self.assertIn('publish-images', self.steps(self.jobs['probe'])['images']['run'])
        selector = self.steps(self.jobs['full-C3'])['allowed']
        self.assertEqual('Decide whether the final phase workload runs', selector['name'])
        self.assertEqual('''case "$PARCHWELL_SCENARIO" in
  A01) bash infra/scripts/phase/phase.sh allow-c3 ;;
  B04|B10|C03|C10|C01|C18|C06|C04|C02|C07|C14|K02|K03|K03-producer|K04|K03-heap-limit|C09) bash infra/scripts/phase/phase.sh allow-images ;;
  H02) printf 'workload=false\\n' >> "$GITHUB_OUTPUT" ;;
  *) exit 2 ;;
esac
''', selector['run'])
        self.assertEqual('Use the initial job\'s immutable worker images', self.steps(self.jobs['full-C3'])['images']['name'])
        self.assertIn('use-images', self.steps(self.jobs['full-C3'])['images']['run'])
        self.assertNotIn('A01_OUTPUT', self.text)

    def test_archive_runs_before_cleanup_and_uploads_only_receipt(self):
        condition = "always() && steps.prepare.outcome == 'success' && steps.azure_session.outcome == 'success'"
        for name in ('probe', 'full-C0', 'full-C3', 'batch'):
            with self.subTest(job=name):
                job = self.all_jobs[name]
                steps = self.steps(job)
                ids = [step['id'] for step in job['steps'] if 'id' in step]
                self.assertLess(ids.index('upload_pods'), ids.index('archive'))
                self.assertLess(ids.index('archive'), ids.index('upload_archive_manifest'))
                self.assertLess(ids.index('upload_archive_manifest'), ids.index('delete_workload'))
                self.assertLess(ids.index('delete_workload'), ids.index('destroy'))
                self.assertEqual('true', steps['archive']['continue-on-error'])
                self.assertEqual('true', steps['upload_archive_manifest']['continue-on-error'])
                self.assertEqual('true', steps['report']['continue-on-error'])
                self.assertNotIn('continue-on-error', steps['science_report'])
                science_steps = steps['science_report']['env']['WORKLOAD_STEPS'].split()
                self.assertNotIn('archive', science_steps)
                self.assertNotIn('upload_archive_manifest', science_steps)
                self.assertEqual(condition, steps['archive']['if'])
                self.assertEqual(condition, steps['upload_archive_manifest']['if'])
                self.assertEqual('bash infra/scripts/phase/phase.sh archive', steps['archive']['run'])
                upload = steps['upload_archive_manifest']
                self.assertEqual('${{ env.PARCHWELL_ARCHIVE_MANIFEST_PATH }}\n${{ env.PARCHWELL_ARCHIVE_MANIFEST_DIRECTORY }}/archive-receipt.json\n', upload['with']['path'])
                self.assertEqual('90', upload['with']['retention-days'])
                self.assertEqual('error', upload['with']['if-no-files-found'])
                self.assertEqual('5', upload['timeout-minutes'])
                self.assertIn('archive', steps['report']['env']['WORKLOAD_STEPS'].split())
                self.assertIn('upload_archive_manifest', steps['report']['env']['WORKLOAD_STEPS'].split())
                for outcome in ('failure', 'cancelled', 'timed_out'):
                    outcomes = {'prepare': 'success', 'azure_session': 'success', 'credentials': 'success', 'archive': outcome, 'upload_archive_manifest': outcome}
                    for step in ('upload_archive_manifest', 'delete_workload', 'destroy'):
                        expression = steps[step]['if'].replace('always()', 'True').replace('&&', ' and ')
                        for key, value in outcomes.items():
                            expression = expression.replace('steps.' + key + '.outcome', repr(value))
                        self.assertTrue(eval(expression, {'__builtins__': {}}, {}), (outcome, step))

    def test_archive_report_keeps_science_and_cleanup_gates(self):
        for name in ('probe', 'full-C0', 'full-C3', 'batch'):
            steps = self.steps(self.all_jobs[name])
            for failed, status in ((None, 'success'), ('archive', 'success'),
                                   ('upload_archive_manifest', 'success'), ('repeats' if name != 'batch' else 'batch', 'failure'),
                                   ('destroy', 'failure'), ('delete_workload', 'cancelled')):
                with self.subTest(job=name, failed=failed):
                    outcomes = {key: {'outcome': 'success'} for key in steps}
                    if failed:
                        outcomes[failed]['outcome'] = 'cancelled' if status == 'cancelled' else 'failure'
                    with tempfile.TemporaryDirectory() as tmp:
                        base = dict(os.environ, STEP_RESULTS=json.dumps(outcomes), JOB_STATUS=status,
                                    WORKLOAD='true', PARCHWELL_SCENARIO='A01', PARCHWELL_PHASE='C0',
                                    GITHUB_STEP_SUMMARY=str(Path(tmp) / 'summary'))
                        base.pop('PARCHWELL_ARTIFACT_DIRECTORY', None)
                        results = []
                        for report in ('science_report', 'report'):
                            env = dict(base, **{key: value for key, value in steps[report]['env'].items()
                                                if key in ('REQUIRED_STEPS', 'WORKLOAD_STEPS')})
                            proc = subprocess.run(['python3', 'infra/scripts/phase/phase.py', 'report'],
                                                  cwd=REPO, env=env, capture_output=True, text=True)
                            results.append(proc.returncode)
                        self.assertEqual(0 if failed in (None, 'archive', 'upload_archive_manifest') else 1, results[0])
                        self.assertEqual(0 if failed is None else 1, results[1])

    def test_no_obsolete_text(self):
        for forbidden in ('Parchwell.Runner', 'A01_OUTPUT', 'PARCHWELL_COST', 'READINESS',
                          'PARCHWELL_DEBUG_FAILURES', '|| true'):
            self.assertNotIn(forbidden, self.text)
        assert_archive_suppression_only(self, self.workflow)

    def test_selector_shell_paths_with_stubbed_commands(self):
        allowed = self.steps(self.jobs['full-C3'])['allowed']['run']
        for scenario, expected in (('A01', 'infra/scripts/phase/phase.sh allow-c3'),
                                   ('B04', 'infra/scripts/phase/phase.sh allow-images'),
                                   ('B10', 'infra/scripts/phase/phase.sh allow-images')):
            with self.subTest(scenario=scenario), tempfile.TemporaryDirectory() as directory:
                root = Path(directory); stub = root / 'bash'; record = root / 'args'; output = root / 'github-output'
                stub.write_text('#!/bin/sh\nprintf "%s\\n" "$*" > "$SELECTOR_RECORD"\nprintf "workload=true\\n" >> "$GITHUB_OUTPUT"\n')
                stub.chmod(0o755); output.touch()
                env = dict(os.environ, PATH=f'{root}:{os.environ.get("PATH", "")}', SELECTOR_RECORD=str(record),
                           GITHUB_OUTPUT=str(output), PARCHWELL_SCENARIO=scenario)
                run = subprocess.run(['/bin/bash', '-c', allowed], cwd=REPO, env=env, text=True, capture_output=True)
                self.assertEqual(0, run.returncode, run.stderr)
                self.assertEqual(expected, record.read_text().strip())
                self.assertEqual('workload=true\n', output.read_text())
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); stub = root / 'bash'; record = root / 'args'; output = root / 'github-output'
            stub.write_text('#!/bin/sh\nprintf "%s\\n" "$*" > "$SELECTOR_RECORD"\n'); stub.chmod(0o755); output.touch()
            env = dict(os.environ, PATH=f'{root}:{os.environ.get("PATH", "")}', SELECTOR_RECORD=str(record),
                       GITHUB_OUTPUT=str(output), PARCHWELL_SCENARIO='A02')
            run = subprocess.run(['/bin/bash', '-c', allowed], cwd=REPO, env=env, text=True, capture_output=True)
            self.assertEqual(2, run.returncode)
            self.assertFalse(record.exists())
            self.assertEqual('', output.read_text())

    def test_batch_topology_and_exact_steps(self):
        auth_guard = 'needs.authorize.outputs.authorized_attempt == github.run_attempt'
        auth_always = "always() && needs.authorize.result == 'success' && needs.authorize.outputs.authorized_attempt == github.run_attempt"
        self.assertEqual(['authorize', 'probe', 'full-C0', 'full-C3', 'batch', 'batch-stop'], list(self.all_jobs))
        batch = self.all_jobs['batch']
        stop = self.all_jobs['batch-stop']
        factor = "(!inputs.test_handler_refresh_path || (inputs.scenario == 'probe-batch-2' && inputs.run_kind == 'smoke' && inputs.items == 'authentication-controls' && inputs.capture_authentication_metadata))"
        self.assertEqual(f"{auth_guard} && (inputs.scenario == 'probe-batch' || inputs.scenario == 'probe-batch-2' || inputs.scenario == 'probe-batch-3' || inputs.scenario == 'idle-observation' || inputs.scenario == 'ledger-batch') && {factor} && " + NATIVE_FACTOR, batch['if'])
        self.assertEqual(['authorize'], batch['needs'])
        self.assertEqual(['authorize', 'batch'], stop['needs'])
        expected_stop = "((inputs.scenario == 'probe-batch' && !inputs.capture_authentication_metadata) || (inputs.scenario == 'probe-batch-2' && ((inputs.run_kind == 'smoke' && ((inputs.items == 'all' && !inputs.capture_authentication_metadata) || (inputs.items == 'authentication-controls' && inputs.capture_authentication_metadata))) || (inputs.run_kind == 'batch' && !inputs.capture_authentication_metadata && contains(fromJSON('[\"all\",\"B08\",\"E01\",\"F06\",\"B08,E01\",\"B08,F06\",\"E01,F06\",\"B08,E01,F06\"]'), inputs.items)))) || (inputs.scenario == 'probe-batch-3' && (inputs.run_kind == 'smoke' || inputs.run_kind == 'batch') && contains(fromJSON('[\"A05\",\"A06\",\"A05,A06\",\"D01\",\"D03\",\"D01,D03\"]'), inputs.items) && !inputs.capture_authentication_metadata) || (inputs.scenario == 'idle-observation' && (inputs.run_kind == 'smoke' || inputs.run_kind == 'batch') && contains(fromJSON('[\"all\",\"A02\",\"A03\",\"A04\",\"A02,A03\",\"A02,A04\",\"A03,A04\",\"A02,A03,A04\"]'), inputs.items) && !inputs.capture_authentication_metadata) || (inputs.scenario == 'ledger-batch' && (inputs.run_kind == 'smoke' || inputs.run_kind == 'batch') && inputs.items == 'all' && !inputs.capture_authentication_metadata))"
        self.assertEqual(f"{auth_always} && {expected_stop} && {factor} && " + NATIVE_FACTOR, stop['if'])
        expected_ids = {
            'batch': 'guard checkout select tools prepare login azure_session images cluster_init start cluster_plan cluster_apply ephemeral_init ephemeral_plan ephemeral_apply dns credentials namespace seed batch upload_candidates upload_pods archive upload_archive_manifest delete_workload destroy science_report report'.split(),
            'batch-stop': 'guard checkout stop_prepare login azure_session stop report'.split(),
        }
        # The stop-only job uses the no-reviewer main-only environment so the
        # dispatch-end AKS stop does not wait for a second approval.
        expected_environments = {'batch': 'parchwell-scenarios', 'batch-stop': 'parchwell-sweeper'}
        self.assertEqual(['batch-stop'], [name for name, job in self.all_jobs.items()
                                          if job.get('environment') == 'parchwell-sweeper'])
        # That environment's secrets are reachable without a human gate, so the
        # stop job may reference only the three Azure identifiers that
        # azure/login needs (issue 118), and no other secret.
        allowed_secrets = r'secrets\.AZURE_(?:CLIENT|TENANT|SUBSCRIPTION)_ID\b'
        self.assertNotRegex(re.sub(allowed_secrets, '', json.dumps(stop)), r'\bsecrets\b')
        for name in expected_ids:
            job = self.all_jobs[name]
            self.assertEqual(expected_ids[name], [step['id'] for step in job['steps'] if 'id' in step])
            self.assertEqual('${{ vars.PARCHWELL_RUNNER_LABEL }}', job['runs-on'])
            self.assertEqual(expected_environments[name], job['environment'])
            self.assertEqual('360', job['timeout-minutes'])
            self.assertEqual('${{ inputs.scenario }}', job['env']['PARCHWELL_SCENARIO'])
            self.assertEqual('single-action', job['env']['PARCHWELL_PHASE'])
            self.assertEqual('${{ inputs.run_kind }}', job['env']['PARCHWELL_RUN_KIND'])
            self.assertEqual('${{ inputs.items }}', job['env']['PARCHWELL_BATCH_ITEMS'])
            self.assertEqual("${{ inputs.capture_authentication_metadata && 'true' || 'false' }}", job['env']['PARCHWELL_CAPTURE_AUTHENTICATION_METADATA'])
            steps = self.steps(job)
            for ident in ('guard', 'checkout', 'login', 'azure_session'):
                self.assertEqual(self.steps(self.jobs['probe'])[ident], steps[ident])
            self.assertEqual('always()', steps['report']['if'])
            self.assertEqual('${{ toJSON(steps) }}', steps['report']['env']['STEP_RESULTS'])
            self.assertEqual('${{ job.status }}', steps['report']['env']['JOB_STATUS'])
        steps = self.steps(batch)
        self.assertEqual('python3 infra/scripts/phase/phase.py validate-batch', steps['select']['run'])
        self.assertLess(expected_ids['batch'].index('select'), expected_ids['batch'].index('login'))
        self.assertEqual('bash infra/scripts/phase/phase.sh prepare-batch', steps['prepare']['run'])
        self.assertEqual('bash infra/scripts/phase/phase.sh single-action-seed', steps['seed']['run'])
        self.assertNotIn('if', steps['seed'])
        self.assertEqual('bash infra/scripts/phase/phase.sh run-single-action-batch', steps['batch']['run'])
        self.assertNotIn('if', steps['batch'])
        self.assertIn('publish-images', steps['images']['run'])
        for ident in ('tools', 'images', 'cluster_init', 'start', 'cluster_plan', 'cluster_apply',
                      'ephemeral_init', 'ephemeral_plan', 'ephemeral_apply', 'dns', 'credentials',
                      'namespace', 'delete_workload', 'destroy'):
            self.assertEqual(self.steps(self.jobs['probe'])[ident], steps[ident])
        self.assertEqual('true', steps['report']['env']['WORKLOAD'])
        self.assertEqual('guard checkout select tools prepare azure_session', steps['report']['env']['REQUIRED_STEPS'])
        self.assertEqual('images cluster_init start cluster_plan cluster_apply ephemeral_init ephemeral_plan ephemeral_apply dns credentials namespace seed batch upload_candidates upload_pods archive upload_archive_manifest delete_workload destroy', steps['report']['env']['WORKLOAD_STEPS'])
        stop_steps = self.steps(stop)
        for ident in ('stop_prepare', 'stop'):
            self.assertEqual(self.steps(self.jobs['full-C3'])[ident], stop_steps[ident])
        self.assertEqual('false', stop_steps['report']['env']['WORKLOAD'])
        self.assertEqual('guard checkout stop_prepare azure_session stop', stop_steps['report']['env']['REQUIRED_STEPS'])
        self.assertEqual('', stop_steps['report']['env']['WORKLOAD_STEPS'])
        self.assertEqual(2, sum('lifecycle.sh stop-cluster' in step.get('run', '')
                               for job in self.all_jobs.values() for step in job['steps']))

    def test_batch_upload_includes_candidates_receipts_and_public_pods(self):
        uploads = [step for step in self.all_jobs['batch']['steps']
                   if step.get('uses', '').startswith('actions/upload-artifact@')]
        self.assertEqual(3, len(uploads))
        candidates = uploads[0]
        self.assertEqual('upload_candidates', candidates['id'])
        self.assertEqual("always() && steps.prepare.outcome == 'success'", candidates['if'])
        self.assertEqual({'name': "${{ (inputs.scenario == 'probe-batch' || inputs.scenario == 'probe-batch-2' || inputs.scenario == 'probe-batch-3') && 'probe-batch' || inputs.scenario }}-candidates-${{ github.run_id }}-${{ github.run_attempt }}",
                          'path': '${{ env.PARCHWELL_CANDIDATE_DIRECTORY }}', 'retention-days': '90',
                          'if-no-files-found': 'error'}, candidates['with'])
        upload = uploads[1]
        self.assertEqual('upload_pods', upload['id'])
        self.assertEqual("always() && steps.prepare.outcome == 'success'", upload['if'])
        self.assertEqual("${{ (inputs.scenario == 'probe-batch' || inputs.scenario == 'probe-batch-2' || inputs.scenario == 'probe-batch-3') && 'probe-batch' || inputs.scenario }}-pods-${{ github.run_id }}-${{ github.run_attempt }}", upload['with']['name'])
        self.assertEqual('${{ env.PARCHWELL_ARTIFACT_DIRECTORY }}', upload['with']['path'])
        self.assertEqual('90', upload['with']['retention-days'])
        self.assertEqual('5', upload['timeout-minutes'])
        self.assertEqual('error', upload['with']['if-no-files-found'])
        self.assertFalse(any(step.get('uses', '').startswith('actions/upload-artifact@')
                             for step in self.all_jobs['batch-stop']['steps']))

    def test_batch_selector_shell_accepts_smoke_and_batch_before_login(self):
        select = self.steps(self.all_jobs['batch'])['select']['run']
        for kind, expected in (('smoke', 0), ('batch', 0), ('unknown', 2)):
            with self.subTest(kind=kind):
                env = dict(os.environ, PARCHWELL_SCENARIO='probe-batch', PARCHWELL_RUN_KIND=kind, PARCHWELL_BATCH_ITEMS='all')
                result = subprocess.run(['/bin/bash', '-c', select], cwd=REPO, env=env,
                                        text=True, capture_output=True, timeout=30)
                self.assertEqual(expected, result.returncode, result.stdout + result.stderr)

    def test_batch_selector_shell_validates_items_before_login(self):
        select = self.steps(self.all_jobs['batch'])['select']['run']
        for items, expected in [('all', 0), ('C08,F04', 0), ('F04', 0), ('C08', 0),
                                ('F04,C08', 2), ('C08,C08', 2), ('E01', 2), ('', 2), (None, 0)]:
            with self.subTest(items=items):
                env = dict(os.environ, PARCHWELL_SCENARIO='probe-batch', PARCHWELL_RUN_KIND='batch',
                           PARCHWELL_BATCH_ITEMS=items or '')
                if items is None:
                    env.pop('PARCHWELL_BATCH_ITEMS', None)
                result = subprocess.run(['/bin/bash', '-c', select], cwd=REPO, env=env,
                                        text=True, capture_output=True, timeout=30)
                self.assertEqual(expected, result.returncode, result.stdout + result.stderr)
                if expected:
                    self.assertEqual('unsupported probe batch selection', result.stderr.strip())

    def test_v2_selector_admits_batches_and_rejects_partial_smokes_before_login(self):
        select = self.steps(self.all_jobs['batch'])['select']['run']
        for kind, items, expected in [('smoke', 'all', 0), ('batch', 'all', 0), ('smoke', 'B08', 2), ('smoke', 'E01,F06', 2), ('smoke', 'F04', 2), ('smoke', '', 2)]:
            with self.subTest(kind=kind, items=items):
                env = dict(os.environ, PARCHWELL_SCENARIO='probe-batch-2', PARCHWELL_RUN_KIND=kind, PARCHWELL_BATCH_ITEMS=items)
                result = subprocess.run(['/bin/bash', '-c', select], cwd=REPO, env=env, text=True, capture_output=True, timeout=30)
                self.assertEqual(expected, result.returncode, result.stdout + result.stderr)
                if expected:
                    self.assertEqual('unsupported probe batch selection', result.stderr.strip())
        prepare = self.steps(self.all_jobs['batch'])['prepare']
        self.assertEqual("${{ inputs.scenario == 'probe-batch-2' && inputs.run_kind == 'smoke' && secrets.PARCHWELL_PROBE_V2_EFFECTIVE_SCOPE || '' }}", prepare['env']['S_PROBE_V2_EFFECTIVE_SCOPE'])
        locations = [(name, step.get('id')) for name, job in self.all_jobs.items() for step in job['steps']
                     if 'S_PROBE_V2_EFFECTIVE_SCOPE' in step.get('env', {})]
        self.assertEqual([('batch', 'prepare')], locations)
        expression = self.all_jobs['batch-stop']['if']
        for selected, kind, items, capture, expected in [
                ('probe-batch-2', 'smoke', 'all', False, True), ('probe-batch-2', 'smoke', 'all', True, False),
                ('probe-batch-2', 'batch', 'all', False, True), ('probe-batch-2', 'batch', 'B08', False, True),
                ('probe-batch-2', 'batch', 'E01,F06', False, True), ('probe-batch-2', 'batch', 'F06,B08', False, False),
                ('probe-batch-2', 'batch', 'all', True, False), ('probe-batch-2', 'smoke', '', False, False),
                ('probe-batch-2', 'smoke', 'B08', False, False), ('probe-batch-2', 'smoke', 'authentication-controls', True, True),
                ('probe-batch-2', 'smoke', 'authentication-controls', False, False), ('probe-batch', 'batch', 'F04', False, True),
                ('probe-batch', 'batch', 'F04', True, False), ('A01', 'smoke', 'all', False, False),
                ('probe-batch-2', 'batch', 'b08', False, True), ('probe-batch-2', 'Batch', 'B08', False, True),
                ('probe-batch-2', 'smoke', 'ALL', False, True), ('idle-observation', 'smoke', 'all', False, True),
                ('idle-observation', 'batch', 'all', False, True), ('idle-observation', 'smoke', 'A02', False, True),
                ('idle-observation', 'batch', 'A02,A04', False, True), ('idle-observation', 'batch', 'A04,A02', False, False),
                ('idle-observation', 'batch', 'A02,A02', False, False), ('idle-observation', 'batch', '', False, False),
                ('idle-observation', 'smoke', 'all', True, False)]:
            evaluated = expression.replace('always()', 'True').replace("needs.authorize.result == 'success'", 'True').replace('needs.authorize.outputs.authorized_attempt == github.run_attempt', 'True').replace('&&', ' and ').replace('||', ' or ')
            evaluated = evaluated.replace('!inputs.capture_authentication_metadata', 'not capture').replace('&&', ' and ').replace('||', ' or ')
            evaluated = evaluated.replace('!inputs.test_handler_refresh_path', 'not refresh_test')
            evaluated = evaluated.replace('!inputs.test_native_authentication', 'not native_test')
            for name, value in [('scenario', selected), ('run_kind', kind), ('items', items)]:
                evaluated = evaluated.replace('inputs.' + name, repr(value.casefold()))
            evaluated = evaluated.replace('inputs.capture_authentication_metadata', 'capture')
            evaluated = evaluated.replace('inputs.test_handler_refresh_path', 'refresh_test')
            evaluated = evaluated.replace('inputs.test_native_authentication', 'native_test')
            self.assertEqual(expected, eval(evaluated, {'__builtins__': {}, 'contains': lambda values, value: any(str(v).casefold() == str(value).casefold() for v in values), 'fromJSON': json.loads}, {'capture': capture, 'refresh_test': False, 'native_test': False}), (selected, kind, items, capture))
        stop_steps = self.steps(self.all_jobs['batch-stop'])
        self.assertIn('prepare-stop', stop_steps['stop_prepare']['run'])
        self.assertLess(list(stop_steps).index('stop_prepare'), list(stop_steps).index('login'))
        self.assertIsNone(stop_steps['login'].get('if'))
        self.assertIn("steps.stop_prepare.outcome == 'success'", stop_steps['stop']['if'])
        self.assertEqual(['A01', 'B04', 'B10', 'C03', 'C10', 'C01', 'C18', 'C06', 'C04', 'C02', 'C07', 'C14'], self.workflow['on']['workflow_dispatch']['inputs']['scenario']['options'][:12])

    def test_capture_validation_and_actual_stop_prerequisites(self):
        def expression(source, inputs, outcomes):
            evaluated = source.replace('always()', 'True').replace("needs.authorize.result == 'success'", 'True').replace('needs.authorize.outputs.authorized_attempt == github.run_attempt', 'True')
            for field in ('capture_authentication_metadata', 'test_handler_refresh_path', 'test_native_authentication'):
                evaluated = evaluated.replace('!inputs.' + field, 'not inputs.' + field)
            evaluated = evaluated.replace('&&', ' and ').replace('||', ' or ')
            for name, value in inputs.items():
                evaluated = evaluated.replace('inputs.' + name, repr(value))
            for name, value in outcomes.items():
                evaluated = evaluated.replace('steps.' + name + '.outcome', repr(value))
            return bool(eval(evaluated, {'__builtins__': {}, 'fromJSON': json.loads,
                                         'contains': lambda values, value: any(str(v).casefold() == str(value).casefold() for v in values)}, {}))

        def simulate_cleanup(job, inputs, initial_outcomes=None, forced_results=None):
            outcomes = dict(initial_outcomes or {})
            forced_results = dict(forced_results or {})
            invocations = []
            for step in job['steps']:
                identifier = step.get('id')
                if identifier not in ('stop_prepare', 'login', 'azure_session', 'stop'):
                    continue
                condition = step.get('if')
                admitted = (expression(condition, inputs, outcomes) if condition else
                            all(outcome == 'success' for outcome in outcomes.values()))
                if admitted:
                    # The workflow declaration is the invocation source; commands/actions stay stubbed offline.
                    invocations.append((identifier, step.get('run'), step.get('uses')))
                    outcomes[identifier] = forced_results.get(identifier, 'success')
                else:
                    outcomes[identifier] = 'skipped'
            return invocations, outcomes

        select = self.steps(self.all_jobs['batch'])['select']['run']
        valid = [('probe-batch', 'batch', 'all', 'false'),
                 ('probe-batch-2', 'smoke', 'all', 'false'),
                 ('probe-batch-2', 'smoke', 'authentication-controls', 'true'),
                 ('idle-observation', 'smoke', 'all', 'false'),
                 ('idle-observation', 'batch', 'all', 'false'),
                 ('idle-observation', 'batch', 'A02,A04', 'false'),
                 ('idle-observation', 'smoke', 'A03', 'false')]
        rejected = [('probe-batch', 'smoke', 'all', 'true'),
                    ('probe-batch-2', 'smoke', 'all', 'true'),
                    ('probe-batch-2', 'smoke', 'authentication-controls', 'false'),
                    ('probe-batch-2', 'batch', 'authentication-controls', 'true'),
                    ('probe-batch-2', 'smoke', 'B08', 'true'),
                    ('A01', 'smoke', 'all', 'true'), ('B04', 'smoke', 'all', 'true'), ('B10', 'smoke', 'all', 'true'),
                    ('idle-observation', 'Batch', 'all', 'false'), ('idle-observation', 'batch', 'A04,A02', 'false'),
                    ('idle-observation', 'batch', 'A02,A02', 'false'), ('idle-observation', 'batch', 'A05', 'false'),
                    ('idle-observation', 'smoke', 'all', 'true')]
        for case, expected in [(item, 0) for item in valid] + [(item, 2) for item in rejected]:
            scenario, kind, items, capture = case
            inputs = {'scenario': scenario, 'run_kind': kind, 'items': items,
                      'capture_authentication_metadata': capture == 'true', 'test_handler_refresh_path': False,
                      'test_native_authentication': False}
            with self.subTest(case=case):
                env = dict(os.environ, PARCHWELL_SCENARIO=scenario, PARCHWELL_RUN_KIND=kind,
                           PARCHWELL_BATCH_ITEMS=items, PARCHWELL_CAPTURE_AUTHENTICATION_METADATA=capture)
                command = select if scenario.startswith('probe-batch') or scenario == 'idle-observation' else self.steps(self.jobs['full-C3'])['select']['run']
                run = subprocess.run(['/bin/bash', '-c', command], cwd=REPO, env=env, text=True, capture_output=True)
                self.assertEqual(expected, run.returncode, run.stderr)
                job_gate = expression(self.all_jobs['batch-stop']['if'], inputs, {})
                self.assertEqual(bool(expected == 0), job_gate)
                invocations, _ = (simulate_cleanup(self.all_jobs['batch-stop'], inputs) if job_gate else ([], {}))
                self.assertEqual(['stop_prepare', 'login', 'azure_session', 'stop'] if job_gate else [],
                                 [name for name, _, _ in invocations])

        # D01 and D03 have no configuration yet. The stop job starts, and its first step refuses the selection
        # before any Azure login. Issue 1104 moves those selections to the admitted list, as issue 1103 did for A05 and A06.
        for items in ('A05', 'A06', 'A05,A06', 'D01', 'D03', 'D01,D03'):
            for kind in ('smoke', 'batch'):
                with self.subTest(items=items, kind=kind), tempfile.TemporaryDirectory() as temporary:
                    output, environment = Path(temporary) / 'output', Path(temporary) / 'environment'
                    inputs = {'scenario': 'probe-batch-3', 'run_kind': kind, 'items': items, 'capture_authentication_metadata': False,
                              'test_handler_refresh_path': False, 'test_native_authentication': False}
                    env = dict(os.environ, PARCHWELL_SCENARIO='probe-batch-3', PARCHWELL_RUN_KIND=kind, PARCHWELL_BATCH_ITEMS=items,
                               PARCHWELL_CAPTURE_AUTHENTICATION_METADATA='false', RUNNER_TEMP=temporary,
                               GITHUB_OUTPUT=str(output), GITHUB_ENV=str(environment),
                               PARCHWELL_CLUSTER_RESOURCE_ID='/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/g/providers/Microsoft.ContainerService/managedClusters/c')
                    self.assertTrue(expression(self.all_jobs['batch-stop']['if'], inputs, {}))
                    admitted = items.startswith('A0')
                    for command in ('validate-batch', 'prepare-stop'):
                        run = subprocess.run(['python3', 'infra/scripts/phase/phase.py', command], cwd=REPO, env=env,
                                             text=True, capture_output=True)
                        self.assertEqual((0, '') if admitted else (2, 'unsupported probe batch selection'),
                                         (run.returncode, run.stderr.strip()))
                    self.assertEqual(admitted, output.exists() and environment.exists())
                    if not admitted:
                        self.assertFalse(output.exists() or environment.exists())

        full_c3 = self.jobs['full-C3']
        for scenario in ('A01', 'B04', 'B10'):
            for capture, expected_select, expected_cleanup in (('true', 2, []), ('false', 0, ['stop_prepare', 'login', 'azure_session', 'stop'])):
                inputs = {'scenario': scenario, 'run_kind': 'smoke', 'items': 'all',
                          'capture_authentication_metadata': capture == 'true', 'test_handler_refresh_path': False,
                          'test_native_authentication': False}
                env = dict(os.environ, PARCHWELL_SCENARIO=scenario, PARCHWELL_CAPTURE_AUTHENTICATION_METADATA=capture)
                select_run = subprocess.run(['/bin/bash', '-c', self.steps(full_c3)['select']['run']], cwd=REPO,
                                            env=env, text=True, capture_output=True)
                self.assertEqual(expected_select, select_run.returncode, select_run.stderr)
                initial = {'guard': 'success', 'checkout': 'success',
                           'select': 'success' if select_run.returncode == 0 else 'failure'}
                invocations, outcomes = simulate_cleanup(full_c3, inputs, initial)
                self.assertEqual(expected_cleanup, [name for name, _, _ in invocations])
                if expected_cleanup:
                    self.assertEqual('success', outcomes['stop_prepare'])
                    self.assertEqual('success', outcomes['azure_session'])
                else:
                    self.assertEqual('skipped', outcomes['stop_prepare'])
                    self.assertEqual('skipped', outcomes['azure_session'])

    def test_probe_batch_3_routes_to_batch_and_stops_only_the_six_selections(self):
        def admitted(values):
            names = []
            context = {'contains': lambda candidates, value: any(str(candidate).casefold() == str(value).casefold() for candidate in candidates),
                       'fromJSON': json.loads}
            for name, job in self.all_jobs.items():
                if 'if' not in job:
                    continue
                evaluated = job['if'].replace('always()', 'True').replace("needs.authorize.result == 'success'", 'True').replace('needs.authorize.outputs.authorized_attempt == github.run_attempt', 'True').replace('needs.probe.outputs.full_allowed', "'true'")
                for field in ('capture_authentication_metadata', 'test_handler_refresh_path', 'test_native_authentication'):
                    evaluated = evaluated.replace('!inputs.' + field, 'not inputs.' + field)
                evaluated = evaluated.replace('&&', ' and ').replace('||', ' or ')
                for field, value in values.items():
                    evaluated = evaluated.replace('inputs.' + field, repr(value))
                if eval(evaluated, {'__builtins__': {}}, context):
                    names.append(name)
            return names

        valid = {'scenario': 'probe-batch-3', 'run_kind': 'smoke', 'items': 'A05', 'capture_authentication_metadata': False,
                 'test_handler_refresh_path': False, 'test_native_authentication': False}
        for kind in ('smoke', 'batch'):
            for items in ('A05', 'A06', 'A05,A06', 'D01', 'D03', 'D01,D03'):
                self.assertEqual(['batch', 'batch-stop'], admitted({**valid, 'run_kind': kind, 'items': items}), (kind, items))
            for items in ('all', 'A05,D01'):
                self.assertEqual(['batch'], admitted({**valid, 'run_kind': kind, 'items': items}), (kind, items))
        self.assertEqual(['batch'], admitted({**valid, 'capture_authentication_metadata': True}))

    def test_idle_observation_routes_only_to_batch_and_batch_stop(self):
        def admitted(values):
            names = []
            context = {'contains': lambda candidates, value: any(str(candidate).casefold() == str(value).casefold() for candidate in candidates),
                       'fromJSON': json.loads}
            for name, job in self.all_jobs.items():
                if 'if' not in job:
                    continue
                evaluated = job['if'].replace('always()', 'True').replace("needs.authorize.result == 'success'", 'True').replace('needs.authorize.outputs.authorized_attempt == github.run_attempt', 'True').replace('needs.probe.outputs.full_allowed', "'true'")
                for field in ('capture_authentication_metadata', 'test_handler_refresh_path', 'test_native_authentication'):
                    evaluated = evaluated.replace('!inputs.' + field, 'not inputs.' + field)
                evaluated = evaluated.replace('&&', ' and ').replace('||', ' or ')
                for field, value in values.items():
                    evaluated = evaluated.replace('inputs.' + field, repr(value))
                if eval(evaluated, {'__builtins__': {}}, context):
                    names.append(name)
            return names

        valid = {'scenario': 'idle-observation', 'run_kind': 'smoke', 'items': 'all', 'capture_authentication_metadata': False,
                 'test_handler_refresh_path': False, 'test_native_authentication': False}
        environment = {'PARCHWELL_SCENARIO': 'idle-observation', 'PARCHWELL_RUN_KIND': 'smoke', 'PARCHWELL_BATCH_ITEMS': 'all',
                       'PARCHWELL_CAPTURE_AUTHENTICATION_METADATA': 'false', 'PARCHWELL_TEST_HANDLER_REFRESH_PATH': 'false',
                       'PARCHWELL_TEST_NATIVE_AUTHENTICATION': 'false'}
        select = self.steps(self.all_jobs['batch'])['select']['run']
        self.assertEqual(['batch', 'batch-stop'], admitted(valid))
        self.assertEqual(['batch', 'batch-stop'], admitted({**valid, 'run_kind': 'batch'}))
        self.assertEqual(['batch', 'batch-stop'], admitted({**valid, 'run_kind': 'batch', 'items': 'A02,A04'}))
        run = subprocess.run(['/bin/bash', '-c', select], cwd=REPO,
                             env=dict(os.environ, **{**environment, 'PARCHWELL_RUN_KIND': 'batch', 'PARCHWELL_BATCH_ITEMS': 'A02,A04'}),
                             text=True, capture_output=True, timeout=30)
        self.assertEqual(0, run.returncode, run.stderr)
        for kind in ('smoke', 'batch'):
            run = subprocess.run(['/bin/bash', '-c', select], cwd=REPO, env=dict(os.environ, **{**environment, 'PARCHWELL_RUN_KIND': kind}),
                                 text=True, capture_output=True, timeout=30)
            self.assertEqual(0, run.returncode, run.stderr)
        for field, value, variable, text in (('run_kind', 'Batch', 'PARCHWELL_RUN_KIND', 'Batch'),
                                             ('items', 'A04,A02', 'PARCHWELL_BATCH_ITEMS', 'A04,A02'),
                                             ('capture_authentication_metadata', True, 'PARCHWELL_CAPTURE_AUTHENTICATION_METADATA', 'true'),
                                             ('test_handler_refresh_path', True, 'PARCHWELL_TEST_HANDLER_REFRESH_PATH', 'true'),
                                             ('test_native_authentication', True, 'PARCHWELL_TEST_NATIVE_AUTHENTICATION', 'true')):
            with self.subTest(field=field):
                jobs = admitted({**valid, field: value})
                self.assertNotIn('batch-stop', jobs)
                self.assertLessEqual(set(jobs), {'batch'})
                run = subprocess.run(['/bin/bash', '-c', select], cwd=REPO, env=dict(os.environ, **{**environment, variable: text}),
                                     text=True, capture_output=True, timeout=30)
                self.assertEqual(2, run.returncode, run.stderr)
                self.assertEqual('unsupported idle observation selection', run.stderr.strip())

    def test_ledger_batch_routes_only_to_batch_and_batch_stop(self):
        def admitted(values):
            names = []
            context = {'contains': lambda candidates, value: any(str(candidate).casefold() == str(value).casefold() for candidate in candidates),
                       'fromJSON': json.loads}
            for name, job in self.all_jobs.items():
                if 'if' not in job:
                    continue
                evaluated = job['if'].replace('always()', 'True').replace("needs.authorize.result == 'success'", 'True').replace('needs.authorize.outputs.authorized_attempt == github.run_attempt', 'True').replace('needs.probe.outputs.full_allowed', "'true'")
                for field in ('capture_authentication_metadata', 'test_handler_refresh_path', 'test_native_authentication'):
                    evaluated = evaluated.replace('!inputs.' + field, 'not inputs.' + field)
                evaluated = evaluated.replace('&&', ' and ').replace('||', ' or ')
                for field, value in values.items():
                    evaluated = evaluated.replace('inputs.' + field, repr(value))
                if eval(evaluated, {'__builtins__': {}}, context):
                    names.append(name)
            return names

        valid = {'scenario': 'ledger-batch', 'run_kind': 'smoke', 'items': 'all', 'capture_authentication_metadata': False,
                 'test_handler_refresh_path': False, 'test_native_authentication': False}
        environment = {'PARCHWELL_SCENARIO': 'ledger-batch', 'PARCHWELL_RUN_KIND': 'smoke', 'PARCHWELL_BATCH_ITEMS': 'all',
                       'PARCHWELL_CAPTURE_AUTHENTICATION_METADATA': 'false', 'PARCHWELL_TEST_HANDLER_REFRESH_PATH': 'false',
                       'PARCHWELL_TEST_NATIVE_AUTHENTICATION': 'false'}
        select = self.steps(self.all_jobs['batch'])['select']['run']
        self.assertEqual(['batch', 'batch-stop'], admitted(valid))
        run = subprocess.run(['/bin/bash', '-c', select], cwd=REPO, env=dict(os.environ, **environment),
                             text=True, capture_output=True, timeout=30)
        self.assertEqual(0, run.returncode, run.stderr)
        self.assertEqual(['batch', 'batch-stop'], admitted({**valid, 'run_kind': 'batch'}))
        run = subprocess.run(['/bin/bash', '-c', select], cwd=REPO, env=dict(os.environ, **{**environment, 'PARCHWELL_RUN_KIND': 'batch'}),
                             text=True, capture_output=True, timeout=30)
        self.assertEqual(0, run.returncode, run.stderr)
        for field, value, variable, text in (('run_kind', 'full', 'PARCHWELL_RUN_KIND', 'full'),
                                             ('items', 'B06', 'PARCHWELL_BATCH_ITEMS', 'B06'),
                                             ('capture_authentication_metadata', True, 'PARCHWELL_CAPTURE_AUTHENTICATION_METADATA', 'true'),
                                             ('test_handler_refresh_path', True, 'PARCHWELL_TEST_HANDLER_REFRESH_PATH', 'true'),
                                             ('test_native_authentication', True, 'PARCHWELL_TEST_NATIVE_AUTHENTICATION', 'true')):
            with self.subTest(field=field):
                jobs = admitted({**valid, field: value})
                self.assertNotIn('batch-stop', jobs)
                self.assertLessEqual(set(jobs), {'batch'})
                run = subprocess.run(['/bin/bash', '-c', select], cwd=REPO, env=dict(os.environ, **{**environment, variable: text}),
                                     text=True, capture_output=True, timeout=30)
                self.assertEqual(2, run.returncode, run.stderr)
                self.assertEqual('unsupported ledger batch selection', run.stderr.strip())

    def test_bridge_discovery(self):
        suite = unittest.TestLoader().discover(str(REPO / 'infra/scripts/tests'), pattern='test_*.py')
        def flatten(tests):
            for test in tests:
                if isinstance(test, unittest.TestSuite):
                    yield from flatten(test)
                else:
                    yield test
        tests = list(flatten(suite)); identifiers = [test.id() for test in tests]
        self.assertTrue(any(identifier.startswith('test_phase.') for identifier in identifiers), identifiers)
        self.assertTrue(any(identifier.startswith('test_workflow.') for identifier in identifiers), identifiers)
        self.assertFalse(any(isinstance(test, unittest.loader._FailedTest) for test in tests), identifiers)


class B10AbruptWorkflowTests(unittest.TestCase):
    # SHA-256 of exact workflow bytes at merged PR1 74be825cb6ac71c2c70a6612f3fa0910dcdc52ef,
    # except the .NET verification logging update authorized in the PR407 receipt, the job split of issue #441, the test shards of issue #452, the mutation runtime changes of issue #474, the cohort test discovery of issue #535,
    # the coordinated C5 campaign of issue #494, the full-suite mode of issue #602, and the merge_group trigger of issue #618, and the Codex review gate of issue #17, and the mutation gate input check of issue #729, and the gate routing of issue #752, and the build-file gate of issue #730, and the verifier test gate of issue #728, and the gate order and isolated mode of issue #759, and the rehearsal gate of issue #736, and the CI parallelization of issue #784, and the docs skip gate of issue #785, and the Azure trigger gate of issue #683, and the workflow copy removal of issue #789, and the C02 workflow admission of issue #806, and the factory baseline script tests of issue #844, and the cold-review record script tests of issue #861, and the startup read budget steps of issue #821, and the section extractor and pin search tests of issue #827, and the second companion support of issue #875, and the plan reading wrapper tests of issue #827, and the single-workflow perTest migration of issue #914, and the K02 workflow admission of issue #922, and the K02 mutation target of issue #922, and the cold review reading wrapper tests of issue #948, and the K03 workflow admission of issue #946, and the K03 mutation target of issue #946, and the hook guard tests of issue #994, and the mention guard removal of issue #1004, and the K03-producer mutation target of issue #982, and the K03-producer workflow admission of issue #982, and the repository settings tests of issue #839, and the K04 workflow admission of issue #1023, and the K04 mutation target of issue #1023, and the merge-group reuse of issue #1041, and the push reuse of issue #1042, and the K03-heap-limit workflow admission of issue #1024, and the C09 workflow admission of issue #1066, and the C09 mutation target of issue #1066, and the H02 workflow admission of issue #1078, and the probe-batch-3 admission of issue #1102, and the dispatch budget gate tests of issue #1134, and the pre-environment dispatch budget gate wiring of issue #1134, and the plan scope gate G6 of issue #1133.
    # Actions checks out one commit; preservation must not require Git history.
    BASE_WORKFLOWS = {
        '.github/workflows/cluster-smoke.yml': 'df9b80f8b37cab295b15f073d09b39b11ca9f317ec8b9623e1e5b5144f66f3c9',
        '.github/workflows/docs-advisory.yml': '39bea63dea8fb37d330e2be1b74782bdc33b3d2655e804ee6b78a231263475ec',
        '.github/workflows/dotnet-verification.yml': '9481d999e5dd8f6a6bab3f6ee90a02c90ad990f2f0054dff13d4113a0a19c55e',
        '.github/workflows/scenario.yml': '8cd57be804647f1d10bf60e74c5347065cdf1588918ff972a66de3c24c8e09bc',
        '.github/workflows/sweeper.yml': '0a1b9aab7bfd1a0e9e84cb0f82322ebeedad0912b306bc7ac1e83a4a0e3a6175',
        '.github/workflows/verifier-c5-mutation.yml': '5a91d60506b06df99e1db8515630e56a1680f03879f6002753bba252d02ff0a4',
    }

    @classmethod
    def setUpClass(cls):
        cls.path = REPO / '.github/workflows/b10-abrupt-trial.yml'
        cls.workflow = yaml.load(cls.path.read_text(), Loader=UniqueLoader)
        cls.scenario = yaml.load((REPO / '.github/workflows/scenario.yml').read_text(), Loader=UniqueLoader)
        cls.trial = cls.workflow['jobs']['trial']
        cls.stop = cls.workflow['jobs']['stop']

    @staticmethod
    def steps(job):
        return {step['id']: step for step in job['steps'] if 'id' in step}

    def test_manual_confirmation_and_fixed_diagnostic_selection(self):
        self.assertEqual('B10 abrupt diagnostic trial issue #${{ inputs.issue_number }}', self.workflow['run-name'])
        self.assertEqual({'workflow_dispatch': {'inputs': {
            'issue_number': {'description': 'Authorizing GitHub issue number', 'type': 'string', 'required': 'true'},
            'confirm_diagnostic_trial': {
                'description': 'Confirm the single diagnostic-only B10 restart trial',
                'type': 'boolean', 'required': 'true', 'default': 'false'}}}}, self.workflow['on'])
        self.assertEqual({'contents': 'read'}, self.workflow['permissions'])
        self.assertEqual({'group': 'parchwell-ephemeral', 'queue': 'max', 'cancel-in-progress': 'false'}, self.workflow['concurrency'])
        self.assertEqual(['authorize', 'trial', 'stop'], list(self.workflow['jobs']))
        self.assertEqual({'actions': 'read', 'contents': 'read', 'issues': 'read'}, self.workflow['jobs']['authorize']['permissions'])
        self.assertEqual({'contents': 'read', 'id-token': 'write'}, self.trial['permissions'])
        self.assertEqual({'contents': 'read', 'id-token': 'write'}, self.stop['permissions'])
        self.assertNotIn('outputs', self.trial)
        for name, value in {'PARCHWELL_SCENARIO': 'B10', 'PARCHWELL_PHASE': 'C1',
                            'PARCHWELL_CONFIGURATION': 'C1', 'PARCHWELL_RUN_KIND': 'smoke',
                            'PARCHWELL_PURPOSE': 'diagnostic_trial', 'PARCHWELL_REPEAT': '1',
                            'PARCHWELL_B10_ABRUPT_DIAGNOSTIC': 'true',
                            'PARCHWELL_CONFIRM_DIAGNOSTIC_TRIAL': "${{ inputs.confirm_diagnostic_trial && 'true' || 'false' }}"}.items():
            self.assertEqual(value, self.trial['env'][name])
        self.assertEqual(['authorize'], self.trial['needs'])
        self.assertEqual('needs.authorize.outputs.authorized_attempt == github.run_attempt', self.trial['if'])
        self.assertEqual(['authorize', 'trial'], self.stop['needs'])
        self.assertEqual("always() && needs.authorize.result == 'success' && needs.authorize.outputs.authorized_attempt == github.run_attempt", self.stop['if'])
        for job, environment in ((self.trial, 'parchwell-scenarios'), (self.stop, 'parchwell-sweeper')):
            self.assertEqual(environment, job['environment'])
            self.assertEqual('${{ vars.PARCHWELL_RUNNER_LABEL }}', job['runs-on'])
            self.assertEqual('360', job['timeout-minutes'])

    def test_guards_before_login_with_real_shell_and_no_cloud(self):
        synthetic_uuid = '00000000-0000-0000-0000-000000000001'
        for job in (self.trial, self.stop):
            steps = job['steps']
            self.assertEqual('guard', steps[0]['id'])
            self.assertLess(0, next(i for i, step in enumerate(steps) if step.get('id') == 'login'))
            self.assertIn('test "$GITHUB_REF" = refs/heads/main', steps[0]['run'])
        for ref, confirmation, succeeds in [('refs/heads/main', 'true', True),
                                            ('refs/heads/main', 'false', False),
                                            ('refs/heads/main', '', False),
                                            ('refs/heads/untrusted', 'true', False)]:
            with self.subTest(ref=ref, confirmation=confirmation):
                env = dict(os.environ, GITHUB_REF=ref, PARCHWELL_CONFIRM_DIAGNOSTIC_TRIAL=confirmation,
                           **{key: synthetic_uuid for key in ('AZURE_CLIENT_ID', 'AZURE_TENANT_ID', 'AZURE_SUBSCRIPTION_ID')})
                result = subprocess.run(['bash', '-c', self.trial['steps'][0]['run']], env=env,
                                        text=True, capture_output=True, timeout=30)
                self.assertEqual(succeeds, result.returncode == 0, result.stderr)

    def test_pinned_setup_lifecycle_and_stop_bodies_are_copied(self):
        source = self.steps(self.scenario['jobs']['probe'])
        actual = self.steps(self.trial)
        copied = ('checkout', 'tools', 'login', 'azure_session', 'images', 'cluster_init',
                  'start', 'cluster_plan', 'cluster_apply', 'ephemeral_init', 'ephemeral_plan',
                  'ephemeral_apply', 'dns', 'credentials', 'namespace', 'delete_workload', 'destroy')
        for identifier in copied:
            self.assertEqual(source[identifier], actual[identifier], identifier)
        self.assertEqual([step for step in self.scenario['jobs']['probe']['steps'] if 'id' not in step],
                         [step for step in self.trial['steps'] if 'id' not in step])
        self.assertEqual(self.scenario['jobs']['batch-stop']['steps'], self.stop['steps'])
        expected_pins = {
            'actions/checkout': '3d3c42e5aac5ba805825da76410c181273ba90b1',
            'hashicorp/setup-terraform': 'dfe3c3f87815947d99a8997f908cb6525fc44e9e',
            'actions/setup-dotnet': 'a98b56852c35b8e3190ac28c8c2271da59106c68',
            'azure/login': '7184910d9eb2b1c5e48f7073824a90609bb9b6d6',
            'actions/upload-artifact': 'ea165f8d65b6e75b540449e92b4886f43607fa02',
        }
        for job in self.workflow['jobs'].values():
            for step in job['steps']:
                if 'uses' in step:
                    action, revision = step['uses'].split('@')
                    self.assertEqual(expected_pins[action], revision)
        self.assertEqual(source['prepare']['env'], actual['prepare']['env'])
        self.assertEqual('bash infra/scripts/phase/phase.sh prepare-b10-abrupt-trial', actual['prepare']['run'])
        self.assertEqual('bash infra/scripts/phase/phase.sh run-b10-abrupt-trial', actual['trial']['run'])
        self.assertEqual('bash infra/scripts/phase/phase.sh collect-b10-abrupt-trial', actual['collect']['run'])
        self.assertEqual("always() && steps.prepare.outcome == 'success'", actual['collect']['if'])
        self.assertLess(list(actual).index('prepare'), list(actual).index('login'))

    def test_only_diagnostic_upload_and_required_steps_match(self):
        steps = self.steps(self.trial)
        self.assertFalse({'judge', 'candidate', 'upload_candidate', 'upload_pods', 'repeats'} & steps.keys())
        uploads = [step for job in self.workflow['jobs'].values() for step in job['steps']
                   if step.get('uses', '').startswith('actions/upload-artifact@')]
        self.assertEqual([steps['upload_diagnostic']], uploads)
        self.assertEqual('${{ env.PARCHWELL_ARTIFACT_DIRECTORY }}/b10-abrupt-diagnostic', uploads[0]['with']['path'])
        self.assertEqual('b10-abrupt-diagnostic-${{ github.run_id }}-${{ github.run_attempt }}', uploads[0]['with']['name'])
        for job in (self.trial, self.stop):
            indexed = self.steps(job)
            report = indexed['report']
            self.assertEqual('always()', report['if'])
            required = report['env']['REQUIRED_STEPS'].split() + report['env']['WORKLOAD_STEPS'].split()
            self.assertEqual(len(required), len(set(required)))
            self.assertEqual(set(indexed) - {'login', 'report'}, set(required))

    def test_success_failure_timeout_and_cancelled_paths_keep_cleanup(self):
        def allowed(expression, outcomes, authorize_result='success', authorized_attempt='1', run_attempt='1'):
            expression = expression.replace('always()', 'True').replace('&&', ' and ')
            expression = expression.replace('needs.authorize.result', repr(authorize_result))
            expression = expression.replace('needs.authorize.outputs.authorized_attempt', repr(authorized_attempt))
            expression = expression.replace('github.run_attempt', repr(run_attempt))
            for name, value in outcomes.items():
                expression = expression.replace('steps.' + name + '.outcome', repr(value))
            return eval(expression, {'__builtins__': {}}, {})

        steps = self.steps(self.trial)
        stop = self.steps(self.stop)
        for status in ('success', 'failure', 'timed_out', 'cancelled'):
            with self.subTest(trial=status):
                outcomes = {name: 'success' for name in steps}
                outcomes['trial'] = status
                for name in ('collect', 'upload_diagnostic', 'delete_workload', 'destroy', 'report'):
                    self.assertTrue(allowed(steps[name]['if'], outcomes), name)
                self.assertTrue(allowed(self.stop['if'], outcomes))
                self.assertTrue(allowed(stop['stop']['if'], {'stop_prepare': 'success', 'azure_session': 'success'}))
                self.assertTrue(allowed(stop['report']['if'], {}))
        self.assertFalse(allowed(self.trial['if'], {}, authorize_result='failure', authorized_attempt=''))
        self.assertFalse(allowed(self.stop['if'], {}, authorize_result='failure', authorized_attempt=''))
        self.assertFalse(allowed(self.trial['if'], {}, authorized_attempt='1', run_attempt='2'))
        self.assertFalse(allowed(self.stop['if'], {}, authorized_attempt='1', run_attempt='2'))
        for failed in ('prepare', 'azure_session', 'credentials'):
            outcomes = {name: 'success' for name in steps}
            outcomes[failed] = 'failure'
            self.assertFalse(allowed(steps['delete_workload']['if'], outcomes))
            self.assertEqual(failed == 'credentials', allowed(steps['destroy']['if'], outcomes))
        for failed in ('stop_prepare', 'azure_session'):
            outcomes = {'stop_prepare': 'success', 'azure_session': 'success', failed: 'failure'}
            self.assertFalse(allowed(stop['stop']['if'], outcomes))

    def test_all_preexisting_workflows_unchanged(self):
        for relative, expected in self.BASE_WORKFLOWS.items():
            self.assertEqual(expected, hashlib.sha256((REPO / relative).read_bytes()).hexdigest(), relative)

    def test_authorize_gates_every_azure_and_stop_job(self):
        workflows = (
            'scenario.yml', 'archive-smoke.yml', 'b10-abrupt-trial.yml', 'c06-static-smoke.yml',
            'c14-fencing-smoke.yml', 'c18-stop-smoke.yml', 'cluster-smoke.yml', 'k02-cpu-smoke.yml',
            'k03-heap-cluster-trial.yml', 'k03-memory-smoke.yml', 'k03-producer-smoke.yml',
        )

        def eval_job_if(source, authorize_result, authorized_attempt, run_attempt, inputs):
            expr = source.replace('always()', 'True')
            expr = expr.replace('needs.authorize.result', repr(authorize_result))
            expr = expr.replace('needs.authorize.outputs.authorized_attempt', repr(authorized_attempt))
            expr = expr.replace('github.run_attempt', repr(run_attempt))
            expr = expr.replace('needs.probe.outputs.full_allowed', "'true'")
            for field in ('capture_authentication_metadata', 'test_handler_refresh_path', 'test_native_authentication'):
                expr = expr.replace('!inputs.' + field, 'not inputs.' + field)
            expr = expr.replace('&&', ' and ').replace('||', ' or ')
            for field, value in inputs.items():
                expr = expr.replace('inputs.' + field, repr(value))
            context = {
                'contains': lambda candidates, value: any(str(c).casefold() == str(value).casefold() for c in candidates),
                'fromJSON': json.loads,
            }
            return bool(eval(expr, {'__builtins__': {}}, context))

        for name in workflows:
            document = yaml.load((REPO / '.github/workflows' / name).read_text(), Loader=UniqueLoader)
            self.assertEqual({'contents': 'read'}, document['permissions'], name)
            self.assertIn('issue_number', document['on']['workflow_dispatch']['inputs'], name)
            self.assertIn('issue #${{ inputs.issue_number }}', document['run-name'], name)
            authorize = document['jobs']['authorize']
            self.assertEqual('Authorize dispatch', authorize['name'], name)
            self.assertNotIn('environment', authorize, name)
            self.assertEqual({'actions': 'read', 'contents': 'read', 'issues': 'read'}, authorize['permissions'], name)
            self.assertNotIn('secrets.', json.dumps(authorize), name)
            self.assertIn(f'--workflow {name} ', authorize['steps'][1]['run'], name)
            self.assertEqual('${{ inputs.issue_number }}', authorize['steps'][1]['env']['ISSUE_NUMBER'], name)
            self.assertNotIn('inputs.', authorize['steps'][1]['run'], name)
            default_inputs = {'scenario': 'A01', 'run_kind': 'smoke', 'items': 'all',
                              'capture_authentication_metadata': False, 'test_handler_refresh_path': False,
                              'test_native_authentication': False}
            batch_inputs = {**default_inputs, 'scenario': 'probe-batch'}
            for job_name, job in document['jobs'].items():
                if job_name == 'authorize':
                    continue
                with self.subTest(workflow=name, job=job_name):
                    self.assertIn('authorize', job['needs'])
                    self.assertEqual('write', job['permissions']['id-token'])
                    self.assertEqual('read', job['permissions']['contents'])
                    self.assertIn('needs.authorize.outputs.authorized_attempt == github.run_attempt', job['if'])
                    self.assertFalse(eval_job_if(job['if'], 'failure', '', '1', batch_inputs if job_name.startswith('batch') else default_inputs))
                    self.assertFalse(eval_job_if(job['if'], 'success', '1', '2', batch_inputs if job_name.startswith('batch') else default_inputs))
                    if job_name in ('stop', 'batch-stop', 'full-C3'):
                        self.assertIn("needs.authorize.result == 'success'", job['if'])
                        self.assertTrue(eval_job_if(job['if'], 'success', '1', '1', batch_inputs if job_name == 'batch-stop' else default_inputs))


class ScenarioRehearsalWorkflowTests(unittest.TestCase):
    """R3.1 of the rehearsal plan (issue 736, pull request 3a): the workflow that runs the local rehearsal."""

    @classmethod
    def setUpClass(cls):
        cls.path = REPO / '.github/workflows/scenario-rehearsal.yml'
        cls.text = cls.path.read_text()
        cls.workflow = yaml.load(cls.text, Loader=UniqueLoader)
        cls.job = cls.workflow['jobs']['rehearse']
        cls.steps = cls.job['steps']

    def test_trigger_and_permissions(self):
        self.assertEqual(['workflow_dispatch'], list(self.workflow['on']))
        inputs = self.workflow['on']['workflow_dispatch']['inputs']
        self.assertEqual(['scenario'], list(inputs))
        self.assertEqual('choice', inputs['scenario']['type'])
        self.assertEqual(['C01', 'C03', 'C10', 'C04', 'C02', 'C07', 'C14', 'K02', 'K03', 'K03-producer', 'K04', 'K03-heap-limit', 'C09', 'H02'], inputs['scenario']['options'])
        self.assertEqual('Rehearsal ${{ inputs.scenario }}', self.workflow['run-name'])
        self.assertEqual({'contents': 'read'}, self.workflow['permissions'])
        self.assertEqual(['rehearse'], list(self.workflow['jobs']))
        self.assertNotIn('environment', self.job)
        self.assertNotIn('secrets.', self.text)
        self.assertNotIn('id-token', self.text)
        self.assertNotIn('concurrency', self.workflow)

    def test_rehearsal_workflow_contract(self):
        self.assertEqual('ubuntu-24.04', self.job['runs-on'])
        self.assertEqual('360', self.job['timeout-minutes'])
        self.assertEqual({'PARCHWELL_SCENARIO': '${{ inputs.scenario }}', 'PARCHWELL_REHEARSAL_BUILD': 'Release'}, self.job['env'])
        self.assertEqual(['guard', 'checkout', 'tools', None, 'build', 'rehearse', 'upload'], [step.get('id') for step in self.steps])
        by_id = {step['id']: step for step in self.steps if 'id' in step}
        self.assertEqual('actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1', by_id['checkout']['uses'])
        self.assertIn('actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1\n', self.text)
        self.assertEqual({'ref': '${{ github.sha }}', 'persist-credentials': 'false'}, by_id['checkout']['with'])
        self.assertEqual('actions/setup-dotnet@a98b56852c35b8e3190ac28c8c2271da59106c68', self.steps[3]['uses'])
        self.assertEqual({'global-json-file': 'global.json'}, self.steps[3]['with'])
        self.assertIn('install-tools.sh "$RUNNER_TEMP/parchwell-rehearsal-tools" ci', by_id['tools']['run'])
        self.assertIn('>> "$GITHUB_PATH"', by_id['tools']['run'])
        self.assertEqual('dotnet build Parchwell.slnx -c Release', by_id['build']['run'])
        self.assertIn('parchwell-rehearsal-tools/venv/bin/python" infra/scripts/phase/phase.py rehearse', by_id['rehearse']['run'])
        self.assertIn('set -euo pipefail', by_id['rehearse']['run'])
        upload = by_id['upload']
        self.assertEqual('always()', upload['if'])
        self.assertEqual('actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02', upload['uses'])
        self.assertEqual('rehearsal-${{ inputs.scenario }}-${{ github.run_id }}-${{ github.run_attempt }}', upload['with']['name'])
        self.assertEqual('${{ runner.temp }}/rehearsal/rehearsal-report.json', upload['with']['path'])

    def test_conclusion_follows_the_rehearse_exit_code(self):
        for step in self.steps:
            self.assertNotIn('continue-on-error', step)
            if step.get('id') != 'upload':
                self.assertNotIn('if', step)
        script = {step['id']: step for step in self.steps if 'id' in step}['rehearse']['run']
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            python = root / 'parchwell-rehearsal-tools/venv/bin/python'
            python.parent.mkdir(parents=True)
            for code in (0, 1, 2):
                python.write_text(f'#!/bin/sh\nexit {code}\n')
                python.chmod(0o755)
                environment = {'PATH': os.environ['PATH'], 'RUNNER_TEMP': directory}
                self.assertEqual(code, subprocess.run(['bash', '-c', script], env=environment, cwd=root, capture_output=True).returncode)

    def test_guard_requires_main(self):
        script = {step['id']: step for step in self.steps if 'id' in step}['guard']['run']

        def run(ref):
            return subprocess.run(['bash', '-c', script], env={'PATH': os.environ['PATH'], 'GITHUB_REF': ref}, capture_output=True).returncode

        self.assertEqual(0, run('refs/heads/main'))
        self.assertNotEqual(0, run('refs/heads/other'))
        self.assertNotEqual(0, run('refs/tags/main'))


if __name__ == '__main__':
    unittest.main()
