"""Offline cases; downloaded tools only validate local synthetic inputs."""
import sys
if sys.platform == 'darwin':
    sys.exit('infra/scripts/tests/test_tools_offline.py: not supported on macOS; run ./scripts/mac-checks.sh --python infra/scripts/tests/test_tools_offline.py')
from pathlib import Path
import copy
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import yaml

ROOT = Path(__file__).resolve().parents[3]
SCRIPTS = ROOT / 'infra/scripts/lifecycle'


def embedded(name):
    source = (SCRIPTS / name).read_text().split("<<'PY'\n", 1)[1].split('\nPY\n', 1)[0]
    namespace = {'__name__': 'offline_test_module'}
    exec(compile(source, str(SCRIPTS / name), 'exec'), namespace)
    return namespace


INSTALLER = embedded('install-tools.sh')
CHECKER = embedded('check-offline.sh')
ARM64_PROVIDER_HASHES = {
    'registry.terraform.io/azure/azapi': 'h1:naC78CzNHWv8ORfa3UzhN0SMV8IVDxeCd+LXQA/Zjqg=',
    'registry.terraform.io/azure/modtm': 'h1:HH0+Rs9bzVFBbTjl4h/tdrvZLN2d0O42GB+7pChGVg4=',
    'registry.terraform.io/hashicorp/azurerm': 'h1:uA4c+rHQWo793Bi8xMC+YlC6kVN06oC+bd0WNKn18cE=',
    'registry.terraform.io/hashicorp/random': 'h1:nozfr4CZq73d4HjubKJundX/8A+Mj282oS/hyNfjUPU=',
    'registry.terraform.io/hashicorp/time': 'h1:P9h9GNlrWPECzIvIFjHOhF+HVzpxk0eCcdy1G0fWSHw=',
}


class ToolsOfflineTests(unittest.TestCase):
    def test_committed_scenario_items_map_passes_check_workflows(self):
        CHECKER['check_workflows'](ROOT)

    def test_committed_registry_passes_validate_registry(self):
        CHECKER['validate_registry'](ROOT)

    def test_mutated_registry_fails_validate_registry(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(ROOT / 'charts/parchwell', root / 'charts/parchwell')
            shutil.copytree(ROOT / 'infra/scripts/phase', root / 'infra/scripts/phase')
            shutil.copytree(ROOT / 'scenarios', root / 'scenarios')
            (root / 'charts/parchwell/scenario-registry.json').write_text('{"schema_version": 2, "scenarios": {}, "batches": {}, "smokes": {}}\n')
            with self.assertRaisesRegex(ValueError, 'schema_version'):
                CHECKER['validate_registry'](root)

    def test_scenario_smoke_bad_trigger_and_concurrency_fail_check_workflows(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(ROOT / '.github/workflows', root / '.github/workflows')
            path = root / '.github/workflows/scenario-smoke.yml'
            original = CHECKER['load_yaml'](path.read_text())
            bad_trigger = dict(original, on={**original['on'], 'push': {'branches': ['main']}})
            path.write_text(yaml.safe_dump(bad_trigger, sort_keys=False))
            with self.assertRaisesRegex(ValueError, r'^scenario-smoke\.yml: unexpected workflow triggers$'):
                CHECKER['check_workflows'](root)
            bad_queue = dict(original, concurrency={'group': 'parchwell-ephemeral', 'queue': 'wrong', 'cancel-in-progress': 'false'})
            path.write_text(yaml.safe_dump(bad_queue, sort_keys=False))
            with self.assertRaisesRegex(ValueError, r'^scenario-smoke\.yml: concurrency must be exactly'):
                CHECKER['check_workflows'](root)

    def test_combined_shape(self):
        workflows = ROOT / '.github/workflows'
        for filename in ('scenario.yml', 'scenario-smoke.yml', 'c14-fencing-smoke.yml', 'k02-cpu-smoke.yml',
                         'k03-memory-smoke.yml', 'k03-producer-smoke.yml', 'k03-heap-cluster-trial.yml'):
            doc = CHECKER['load_yaml']((workflows / filename).read_text())
            CHECKER['check_scenario_dispatch_gate'](doc, filename)
            jobs = doc['jobs']
            for case, change, reason in (
                ('extra job', {'jobs': {**jobs, 'extra': jobs['qualify']}}, 'expected jobs in order'),
                ('job order', {'jobs': dict(reversed(jobs.items()))}, 'expected jobs in order'),
                ('missing job', {'jobs': dict(list(jobs.items())[1:])}, 'expected jobs in order'),
                ('job sequence', {'jobs': list(jobs)}, 'expected jobs in order'),
                ('workflow env', {'env': {'EXTRA': 'value'}}, 'unexpected workflow keys'),
                ('workflow name', {'name': 'other'}, 'unexpected workflow name'),
                ('run title', {'run-name': doc['run-name'][3:]}, 'unexpected workflow name'),
                ('workflow permissions', {'permissions': {'contents': 'write'}}, 'top-level permissions'),
            ):
                with self.subTest(filename=filename, case=case):
                    with self.assertRaisesRegex(ValueError, '^' + re.escape(filename) + ': ' + reason):
                        CHECKER['check_scenario_dispatch_gate']({**doc, **change}, filename)

            q, a = 'qualify', 'authorize'
            workload = 'probe' if filename == 'scenario.yml' else 'smoke'
            self.assertEqual({'contents': 'read', 'actions': 'read', 'issues': 'read'}, doc['jobs'][q]['permissions'])
            for step in doc['jobs'][q]['steps']:
                if step.get('id') != 'preflight':
                    self.assertNotRegex(str(step).lower(), r'github_token|github[.]token|secrets')

            def step(job, name):
                return next(item for item in job['steps'] if item.get('id') == name)

            def suppress(job, name):
                item = step(job, name)
                item['run'] += ' || true'

            mutations = (
                (q, 'moving ref', lambda j: step(j, 'checkout')['with'].update(ref='main')),
                (q, 'target', lambda j: step(j, 'preflight')['env'].update(DISPATCH_INPUTS='{}')),
                (q, 'grant', lambda j: j['outputs'].update(grant_sha256='${{ steps.preflight.outputs.route_sha256 }}')),
                (q, 'binding', lambda j: j['outputs'].pop('binding_sha256')),
                (q, 'artifact', lambda j: step(j, 'upload')['with'].update(path='**')),
                (q, 'permissions', lambda j: j['permissions'].update({'id-token': 'write'})),
                (q, 'environment', lambda j: j.update(environment='parchwell-scenarios')),
                (q, 'extra shell', lambda j: j['steps'].append({'run': 'true'})),
                (q, 'secret', lambda j: step(j, 'build').update(env={'KEY': '${{ secrets.KEY }}'})),
                (q, 'token', lambda j: step(j, 'rehearse')['env'].update(TOKEN='${{ github.token }}')),
                (q, 'timeout', lambda j: j.update({'timeout-minutes': '361'})),
                (q, 'seal failure', lambda j: step(j, 'seal').update({'continue-on-error': 'true'})),
                (q, 'step order', lambda j: j['steps'].reverse()),
                (a, 'download id', lambda j: step(j, 'download')['with'].update({'artifact-ids': '123'})),
                (a, 'action pin', lambda j: step(j, 'download').update(uses='actions/download-artifact@v4')),
                (a, 'stage', lambda j: step(j, 'budget').update(run=step(j, 'budget')['run'].replace('--stage authorize', '--stage preflight'))),
                (a, 'condition', lambda j: j.update({'if': j['if'] + ' || true'})),
                (a, 'guard', lambda j: suppress(j, 'source')),
                (a, 'gate failure', lambda j: suppress(j, 'budget')),
                (workload, 'guard failure', lambda j: suppress(j, 'rehearsal')),
                (workload, 'proof', lambda j: step(j, 'rehearsal')['env'].update(QUALIFIED_PROOF='none')),
                (workload, 'destroy', lambda j: step(j, 'destroy').update({'if': 'success()'})),
            )
            for job, case, mutate in mutations:
                with self.subTest(filename=filename, job=job, case=case):
                    changed = copy.deepcopy(doc)
                    mutate(changed['jobs'][job])
                    with self.assertRaisesRegex(ValueError, '^' + re.escape(filename) + ': job ' + job):
                        CHECKER['check_scenario_dispatch_gate'](changed, filename)

        # Exercise file-level contracts through the directory reader too.
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / '.github/workflows/c14-fencing-smoke.yml'
            path.parent.mkdir(parents=True)
            original = (workflows / path.name).read_text()
            for before, after in (('queue: max', 'queue: one'), ('workflow_dispatch:', 'push:'),
                                  ('--stage preflight', '--stage authorize'), ('V2 ', '')):
                with self.subTest(case=before):
                    self.assertIn(before, original)
                    path.write_text(original.replace(before, after, 1))
                    with self.assertRaisesRegex(ValueError, '^' + re.escape(path.name) + ':'):
                        CHECKER['check_workflows'](root)

    def test_combined_smoke_guard_structure(self):
        filename = 'scenario-smoke.yml'
        doc = CHECKER['load_yaml']((ROOT / '.github/workflows' / filename).read_text())
        jobs = doc['jobs']
        smoke = jobs['smoke']
        steps = smoke['steps']
        unnamed = steps[2].copy()
        del unnamed['name']
        for case, job in (
            ('invalid job', []),
            ('invalid steps', {**smoke, 'steps': 'bad'}),
            ('missing guard', {**smoke, 'steps': steps[:2]}),
        ):
            with self.subTest(case=case):
                with self.assertRaisesRegex(ValueError, r'^scenario-smoke\.yml: job smoke is missing its rehearsal guard'):
                    CHECKER['check_scenario_dispatch_gate']({**doc, 'jobs': {**jobs, 'smoke': job}}, filename)
        for guard in ([], unnamed, {**unnamed, 'name': ['label']}):
            with self.subTest(guard=guard):
                job = {**smoke, 'steps': [*steps[:2], guard, *steps[3:]]}
                with self.assertRaisesRegex(ValueError, r'^scenario-smoke\.yml: job smoke requires a named rehearsal guard'):
                    CHECKER['check_scenario_dispatch_gate']({**doc, 'jobs': {**jobs, 'smoke': job}}, filename)

    def test_missing_combined_workflow(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workflows = root / '.github/workflows'
            shutil.copytree(ROOT / '.github/workflows', workflows)
            with patch.object(sys, 'argv', ['check-offline', directory]), patch.dict(
                    CHECKER, terraform_test_paths=lambda _: None, validate_registry=lambda _: None):
                for filename in CHECKER['DOWNSTREAM']:
                    with self.subTest(filename=filename):
                        path = workflows / filename
                        path.unlink()
                        with self.assertRaisesRegex(ValueError, '^' + re.escape(filename) + ': missing combined dispatch workflow'):
                            CHECKER['main']()
                        shutil.copyfile(ROOT / '.github/workflows' / filename, path)

    def test_scenario_smoke_binding(self):
        original = (ROOT / '.github/workflows/scenario-smoke.yml').read_text()
        raw = '${{ inputs.target }}'
        other = 'c06-static-smoke'
        flag = ' --target "$TARGET"'
        gate_mutations = (
            ('absent target', flag, ''),
            ('literal target', flag, ' --target ' + other),
            ('extra flag', flag, flag + ' --scenario C03'),
            ('constant env', 'TARGET: ' + raw, 'TARGET: ' + other),
            ('checkout skip', 'id: checkout', 'id: checkout\n        if: false'),
        )
        compare = 'test "$PARCHWELL_SMOKE_TARGET" = "$REQUESTED_TARGET"'
        mutations = (
            ('constant title', 'Scenario smoke (' + raw + ')', f'Scenario smoke ({other})'),
            ('missing input', '      target:\n', '      other:\n'),
            ('missing output', '      authorized_target: ${{ steps.budget.outputs.authorized_target }}\n', ''),
            ('raw output', '${{ steps.budget.outputs.authorized_target }}', raw),
            ('raw resolve', '${{ needs.authorize.outputs.authorized_target }}', raw),
            ('constant resolve', '${{ needs.authorize.outputs.authorized_target }}', other),
            ('missing comparison', compare, ''),
            ('case insensitive', compare, 'test "${PARCHWELL_SMOKE_TARGET,,}" = "${REQUESTED_TARGET,,}"'),
            ('step override', 'id: dispatch', 'id: dispatch\n        env:\n          PARCHWELL_SMOKE_TARGET: ' + other),
            ('extra step', '      - name: Resolve smoke', '      - run: true\n      - name: Resolve smoke'),
            ('ignore guard', 'id: guard', 'id: guard\n        continue-on-error: true'),
            ('skip budget', 'id: budget', 'id: budget\n        if: false'),
            ('missing authorize', 'needs: [authorize]', 'needs: []'),
            ('missing resolve', 'needs: [authorize, resolve]', 'needs: [authorize]'),
            ('stop without success', " && needs.resolve.result == 'success'", ''),
            ('missing environment', '    environment: parchwell-scenarios\n', ''),
            ('job override', '  authorize:\n', '  authorize:\n    continue-on-error: true\n'),
            ('resolve output', '${{ steps.dispatch.outputs.target }}', raw),
            ('stop dependency', 'needs: [authorize, resolve, smoke]', 'needs: [authorize, smoke]'),
            ('implicit input', "if: needs.resolve.outputs.rehearsal_scenario != ''", "if: inputs.target != ''"),
            ('second expression', 'Require a passing rehearsal of this commit',
             '${{ needs.resolve.outputs.scenario }} inputs ${{ InPuTs.target }}'),
            ('indexed input', 'Require a passing rehearsal of this commit',
             "${{ github.event['inputs']['target'] }}"),
            ('quoted braces', 'Require a passing rehearsal of this commit',
             "${{ format('}} {0}', github.event.inputs.target) }}"),
            ('raw smoke input', '${{ needs.resolve.outputs.scenario }}', raw),
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / '.github/workflows/scenario-smoke.yml'
            path.parent.mkdir(parents=True)
            path.write_text(original)
            CHECKER['check_workflows'](root)
            step = 'Require a passing rehearsal of this commit'
            self.assertIn(step, original)
            for label in (
                'Prepare inputs for ${{ needs.resolve.outputs.scenario }}',
                '${{ needs.resolve.outputs.scenario }} inputs',
                "Prepare ${{ format('inputs for {0}', needs.resolve.outputs.scenario) }}",
                'Prepare ${{ needs.resolve.outputs.inputs_ready }}',
            ):
                with self.subTest(label=label):
                    path.write_text(original.replace(step, label))
                    CHECKER['check_workflows'](root)
            for job in ('qualify', 'authorize'):
                prefix, marker, body = original.partition(f'  {job}:\n')
                local, _ = body.split('  authorize:\n' if job == 'qualify' else '  resolve:\n', 1)
                for name, before, after in gate_mutations:
                    with self.subTest(job=job, case=name):
                        self.assertIn(before, local)
                        path.write_text(prefix + marker + body.replace(before, after, 1))
                        with self.assertRaisesRegex(ValueError, r'^scenario-smoke\.yml: job ' + job):
                            CHECKER['check_workflows'](root)
            for name, before, after in mutations:
                with self.subTest(case=name):
                    self.assertIn(before, original)
                    path.write_text(original.replace(before, after, 1))
                    with self.assertRaisesRegex(ValueError, r'^scenario-smoke\.yml:'):
                        CHECKER['check_workflows'](root)

    def test_scenario_smoke_binding_guard(self):
        document = CHECKER['load_yaml']((ROOT / '.github/workflows/scenario-smoke.yml').read_text())
        guard = document['jobs']['resolve']['steps'][0]['run']
        target = 'c18-stop-smoke'
        for bound, requested, status in (
            (target, target, 0), (target, 'c06-static-smoke', 1), (target, target.upper(), 1),
            ('', '', 1), (None, target, 1),
        ):
            with self.subTest(bound=bound, requested=requested):
                env = dict(GITHUB_REF='refs/heads/main', PARCHWELL_CONFIRM_SMOKE='true', REQUESTED_TARGET=requested)
                if bound is not None:
                    env['PARCHWELL_SMOKE_TARGET'] = bound
                result = subprocess.run(['bash', '-c', guard], env=env, capture_output=True, timeout=10)
                self.assertEqual(result.returncode, status, result.stderr)

    def scenario_workflow_fixture(self, mutation):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(ROOT / '.github/workflows', root / '.github/workflows')
            path = root / '.github/workflows/scenario.yml'
            document = CHECKER['load_yaml'](path.read_text())
            mutation(document)
            path.write_text(yaml.safe_dump(document, sort_keys=False))
            with self.assertRaisesRegex(ValueError, r'^scenario\.yml: unexpected workflow triggers$'):
                CHECKER['check_workflows'](root)

    def test_scenario_missing_items_fails_check_workflows(self):
        self.scenario_workflow_fixture(lambda document: document['on']['workflow_dispatch']['inputs'].pop('items'))

    def test_scenario_wrong_items_default_fails_check_workflows(self):
        self.scenario_workflow_fixture(lambda document: document['on']['workflow_dispatch']['inputs']['items'].update(default='C08,F04'))

    def test_scenario_extra_input_fails_check_workflows(self):
        self.scenario_workflow_fixture(lambda document: document['on']['workflow_dispatch']['inputs'].update(
            unexpected={'description': 'synthetic', 'type': 'string', 'required': 'false', 'default': 'synthetic'}))

    def test_scenario_extra_pull_request_trigger_fails_check_workflows(self):
        self.scenario_workflow_fixture(lambda document: document['on'].update(pull_request=''))

    def test_wait_timer_test_extra_trigger_fails_check_workflows(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(ROOT / '.github/workflows', root / '.github/workflows')
            path = root / '.github/workflows/wait-timer-test.yml'
            document = CHECKER['load_yaml'](path.read_text())
            document['on'].update(push={'branches': ['main']})
            path.write_text(yaml.safe_dump(document, sort_keys=False))
            with self.assertRaisesRegex(ValueError, r'^wait-timer-test\.yml: unexpected workflow triggers$'):
                CHECKER['check_workflows'](root)

    def test_dotnet_verification_without_merge_group_fails_check_workflows(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(ROOT / '.github/workflows', root / '.github/workflows')
            path = root / '.github/workflows/dotnet-verification.yml'
            document = CHECKER['load_yaml'](path.read_text())
            del document['on']['merge_group']
            path.write_text(yaml.safe_dump(document, sort_keys=False))
            with self.assertRaisesRegex(ValueError, r'^dotnet-verification\.yml: unexpected workflow triggers$'):
                CHECKER['check_workflows'](root)

    def synthetic_merge_group_workflow(self, permissions, steps):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(ROOT / '.github/workflows', root / '.github/workflows')
            document = {'name': 'Synthetic', 'on': {'merge_group': {'types': ['checks_requested']}},
                        'permissions': permissions,
                        'jobs': {'run': {'runs-on': 'ubuntu-24.04', 'steps': steps}}}
            (root / '.github/workflows/synthetic.yml').write_text(yaml.safe_dump(document, sort_keys=False))
            CHECKER['check_workflows'](root)

    def test_merge_group_workflow_with_identity_fails_check_workflows(self):
        with self.assertRaisesRegex(ValueError, r'^synthetic\.yml: PR workflow requests Azure identity$'):
            self.synthetic_merge_group_workflow({'id-token': 'write'}, [{'run': 'true'}])

    def test_merge_group_job_with_azure_login_fails_check_workflows(self):
        with self.assertRaisesRegex(ValueError, r'^synthetic\.yml: PR job requests Azure identity$'):
            self.synthetic_merge_group_workflow({'contents': 'read'}, [{'run': 'true'}, {'uses': 'azure/login@v2'}])

    def test_merge_group_workflow_without_identity_passes_check_workflows(self):
        self.synthetic_merge_group_workflow({'contents': 'read'}, [{'run': 'true'}])

    def synthetic_environment_workflow(self, on, environment='parchwell-scenarios'):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(ROOT / '.github/workflows', root / '.github/workflows')
            document = {'name': 'Synthetic', 'on': on, 'jobs': {'run': {
                'runs-on': 'ubuntu-24.04', 'environment': environment, 'steps': [{'run': 'true'}]}}}
            (root / '.github/workflows/synthetic.yml').write_text(yaml.safe_dump(document, sort_keys=False))
            CHECKER['check_workflows'](root)

    def assert_scenario_environment_trigger_fails(self, on, environment='parchwell-scenarios'):
        with self.assertRaisesRegex(ValueError, r'^synthetic\.yml: scenario environment job on a trigger other than workflow_dispatch$'):
            self.synthetic_environment_workflow(on, environment)

    def test_scenario_environment_job_on_schedule_fails_check_workflows(self):
        self.assert_scenario_environment_trigger_fails({'workflow_dispatch': '', 'schedule': [{'cron': '0 0 * * *'}]})

    def test_scenario_environment_job_on_push_fails_check_workflows(self):
        self.assert_scenario_environment_trigger_fails({'workflow_dispatch': '', 'push': {'branches': ['main']}})

    def test_scenario_environment_job_on_string_push_fails_check_workflows(self):
        self.assert_scenario_environment_trigger_fails('push')

    def test_scenario_environment_job_on_list_schedule_fails_check_workflows(self):
        self.assert_scenario_environment_trigger_fails(['workflow_dispatch', 'schedule'])

    def test_scenario_environment_mapping_on_schedule_fails_check_workflows(self):
        self.assert_scenario_environment_trigger_fails(
            {'workflow_dispatch': '', 'schedule': [{'cron': '0 0 * * *'}]}, {'name': 'parchwell-scenarios'})

    def valid_scenario_environment_workflow(self, on=None, include_stop=False):
        if on is None:
            on = {'workflow_dispatch': {'inputs': {
                'issue_number': {'description': 'Authorizing GitHub issue number', 'type': 'string', 'required': 'true'}}}}
        jobs = {
            'authorize': {
                'name': 'Authorize dispatch',
                'runs-on': 'ubuntu-24.04',
                'timeout-minutes': '5',
                'permissions': {'actions': 'read', 'contents': 'read', 'issues': 'read'},
                'outputs': {'authorized_attempt': '${{ steps.budget.outputs.authorized_attempt }}'},
                'steps': [
                    {
                        'id': 'checkout',
                        'uses': 'actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1',
                        'with': {'ref': '${{ github.sha }}', 'persist-credentials': 'false'},
                    },
                    {
                        'id': 'budget',
                        'shell': 'bash',
                        'env': {'GITHUB_TOKEN': '${{ github.token }}', 'ISSUE_NUMBER': '${{ inputs.issue_number }}'},
                        'run': 'python3 -I scripts/dispatch-budget-gate.py --workflow synthetic.yml '
                               '--issue-number "$ISSUE_NUMBER" --github-output "$GITHUB_OUTPUT" '
                               '--step-summary "$GITHUB_STEP_SUMMARY"',
                    },
                ],
            },
            'run': {
                'needs': ['authorize'],
                'if': 'needs.authorize.outputs.authorized_attempt == github.run_attempt',
                'runs-on': 'ubuntu-24.04',
                'environment': 'parchwell-scenarios',
                'permissions': {'contents': 'read', 'id-token': 'write'},
                'steps': [{'run': 'true'}],
            },
        }
        if include_stop:
            jobs['stop'] = {
                'needs': ['authorize', 'run'],
                'if': "always() && needs.authorize.result == 'success' && needs.authorize.outputs.authorized_attempt == github.run_attempt",
                'runs-on': 'ubuntu-24.04',
                'environment': 'parchwell-sweeper',
                'permissions': {'contents': 'read', 'id-token': 'write'},
                'steps': [{'run': 'true'}],
            }
        return {
            'name': 'Synthetic',
            'run-name': 'Synthetic issue #${{ inputs.issue_number }}',
            'on': on,
            'permissions': {'contents': 'read'},
            'jobs': jobs,
        }

    def check_synthetic_workflow_document(self, document):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(ROOT / '.github/workflows', root / '.github/workflows')
            (root / '.github/workflows/synthetic.yml').write_text(yaml.safe_dump(document, sort_keys=False))
            CHECKER['check_workflows'](root)

    def test_dispatch_only_scenario_environment_job_passes_check_workflows(self):
        self.check_synthetic_workflow_document(self.valid_scenario_environment_workflow())

    def test_scenario_environment_job_on_list_dispatch_passes_check_workflows(self):
        document = self.valid_scenario_environment_workflow(on=['workflow_dispatch'])
        with self.assertRaises(ValueError) as raised:
            self.check_synthetic_workflow_document(document)
        message = str(raised.exception)
        self.assertTrue(message.startswith('synthetic.yml: '), message)
        self.assertIn('issue_number', message)
        self.assertNotEqual(message, 'synthetic.yml: scenario environment job on a trigger other than workflow_dispatch')

    def test_check_scenario_dispatch_gate_rejects_every_bypass(self):
        self.check_synthetic_workflow_document(self.valid_scenario_environment_workflow(include_stop=True))
        mutations = (
            ('missing issue_number', lambda d: d['on']['workflow_dispatch']['inputs'].pop('issue_number'), 'issue_number'),
            ('missing run-name', lambda d: d.pop('run-name'), 'run-name'),
            ('workflow-level id-token write', lambda d: d['permissions'].update({'id-token': 'write'}), 'top-level permissions'),
            ('authorize missing', lambda d: d['jobs'].pop('authorize'), 'missing pre-environment authorize job'),
            ('authorize with environment', lambda d: d['jobs']['authorize'].update(environment='parchwell-scenarios'), 'must not declare an environment'),
            ('authorize with id-token write', lambda d: d['jobs']['authorize']['permissions'].update({'id-token': 'write'}), 'authorize job permissions'),
            ('authorize referencing secrets', lambda d: d['jobs']['authorize']['steps'][1]['env'].update(LEAK='${{ secrets.AZURE_CLIENT_ID }}'), 'must not reference secrets'),
            ('wrong --workflow flag', lambda d: d['jobs']['authorize']['steps'][1].update(
                run=d['jobs']['authorize']['steps'][1]['run'].replace('synthetic.yml', 'other.yml')), 'dispatch-budget-gate.py for synthetic.yml'),
            ('Azure job missing needs authorize', lambda d: d['jobs']['run'].update(needs=[]), 'must need authorize'),
            ('Azure job missing authorized_attempt', lambda d: d['jobs']['run'].update({'if': 'true'}), 'authorized_attempt == github.run_attempt'),
            ('always stop job missing authorize result success', lambda d: d['jobs']['stop'].update(
                {'if': 'always() && needs.authorize.outputs.authorized_attempt == github.run_attempt'}), "needs.authorize.result == 'success'"),
        )
        for name, mutate, expected in mutations:
            with self.subTest(case=name):
                document = self.valid_scenario_environment_workflow(include_stop=True)
                mutate(document)
                with self.assertRaisesRegex(ValueError, re.escape(expected)):
                    self.check_synthetic_workflow_document(document)

    def test_sweeper_environment_job_on_schedule_passes_check_workflows(self):
        self.synthetic_environment_workflow(
            {'workflow_dispatch': '', 'schedule': [{'cron': '0 0 * * *'}]}, 'parchwell-sweeper')

    def run_workflow_installer(self, directory, job, exit_status):
        document = yaml.safe_load((ROOT / '.github/workflows/dotnet-verification.yml').read_text())
        step = next(step for step in document['jobs'][job]['steps']
                    if step['name'] == 'Install and verify pinned offline tools')
        root = Path(directory)
        installer = root / 'infra/scripts/lifecycle/install-tools.sh'
        installer.parent.mkdir(parents=True)
        installer.write_text('#!/bin/bash\nprintf "synthetic installer stdout\\n"\n'
                             'printf "synthetic download error HTTP 504\\n" >&2\n'
                             f'exit {exit_status}\n')
        runner = root / 'runner'
        runner.mkdir()
        environment = dict(os.environ, RUNNER_TEMP=str(runner), GITHUB_ENV=str(root / 'env'),
                           GITHUB_PATH=str(root / 'path'), GITHUB_STEP_SUMMARY=str(root / 'summary'))
        result = subprocess.run(['bash', '-c', step['run']], cwd=root, env=environment,
                                capture_output=True, text=True, timeout=30)
        return root, runner, result

    def test_workflow_installer_failure_retains_errors_and_exit_status(self):
        for job in ('lifecycle-verification', 'terraform-verification'):
            with self.subTest(job=job), tempfile.TemporaryDirectory() as directory:
                root, runner, result = self.run_workflow_installer(directory, job, 22)
                self.assertEqual(result.returncode, 22, result.stdout + result.stderr)
                log = (runner / 'parchwell-offline-tools-install.log').read_text()
                summary = (root / 'summary').read_text()
                for message in ('synthetic installer stdout', 'synthetic download error HTTP 504'):
                    self.assertIn(message, result.stdout)
                    self.assertIn(message, log)
                    self.assertIn(message, summary)
                self.assertIn('exit 22', summary)
                self.assertFalse((root / 'env').exists())
                self.assertFalse((root / 'path').exists())

    def test_workflow_installer_success_publishes_tools_without_failure_summary(self):
        for job in ('lifecycle-verification', 'terraform-verification'):
            with self.subTest(job=job), tempfile.TemporaryDirectory() as directory:
                root, runner, result = self.run_workflow_installer(directory, job, 0)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn('synthetic installer stdout', (runner / 'parchwell-offline-tools-install.log').read_text())
                tools = runner / 'parchwell-lifecycle-tools'
                self.assertEqual((root / 'env').read_text(), f'PARCHWELL_TOOLS_DIRECTORY={tools}\n')
                self.assertEqual((root / 'path').read_text(), f'{tools}\n{tools}/venv/bin\n')
                self.assertFalse((root / 'summary').exists())

    def test_corrupted_download_never_reaches_extraction(self):
        with tempfile.TemporaryDirectory() as directory:
            artifact = Path(directory) / 'terraform.zip'

            def corrupt_download(helper, seconds, argv, output, limit=INSTALLER['LIMIT']):
                self.assertEqual(seconds, 120)
                self.assertIn('--max-filesize', argv)
                self.assertEqual(limit, 128 * 1024 * 1024)
                output.write_bytes(b'corrupted synthetic archive')

            with patch.dict(INSTALLER, run=corrupt_download):
                with self.assertRaisesRegex(ValueError, 'SHA-256 mismatch'):
                    INSTALLER['download'](Path('unused-helper'), 'https://synthetic.invalid/terraform.zip', INSTALLER['TOOLS'][0][3], Path(directory))
            self.assertEqual(artifact.read_bytes(), b'corrupted synthetic archive')

    def test_wrong_reported_version_fails_before_tool_is_published(self):
        with tempfile.TemporaryDirectory() as directory:
            tool = Path(directory) / 'synthetic-terraform'
            tool.write_text('#!/bin/sh\nprintf "Terraform v0.0.0\\n"\n')
            tool.chmod(0o700)
            output = Path(directory) / 'version.txt'
            INSTALLER['run'](SCRIPTS / 'command.py', 5, [tool, 'version'], output, 65536)
            with self.assertRaisesRegex(ValueError, 'pinned version 1.16.6'):
                INSTALLER['check_version'](INSTALLER['TOOLS'][0], output.read_text())

    def test_unsupported_platform_fails_without_download(self):
        with patch.object(INSTALLER['platform'], 'system', return_value='Darwin'):
            with self.assertRaisesRegex(ValueError, 'Linux x86_64 only'):
                INSTALLER['prerequisites']('live')

    def test_arm64_ci_tools_match_x64_versions(self):
        x64 = {tool[0]: tool for tool in INSTALLER['TOOLS']}
        arm64 = INSTALLER['ARM64_TOOLS']
        self.assertEqual([tool[0] for tool in arm64], ['terraform', 'helm', 'actionlint', 'shellcheck', 'kubeconform', 'tflint'])
        for name, version, url, digest, _, arguments, pattern in arm64:
            with self.subTest(tool=name):
                self.assertEqual((version, arguments, pattern), (x64[name][1], x64[name][5], x64[name][6]))
                self.assertRegex(url, 'arm64|aarch64')
                self.assertRegex(digest, r'^[0-9a-f]{64}$')
                self.assertNotEqual(digest, x64[name][3])
        self.assertIn('aarch64', INSTALLER['ARM64_WHEEL_URL'])
        self.assertRegex(INSTALLER['ARM64_WHEEL_SHA'], r'^[0-9a-f]{64}$')
        self.assertNotEqual(INSTALLER['ARM64_WHEEL_SHA'], INSTALLER['WHEEL_SHA'])

    def test_arm64_live_mode_fails_without_download(self):
        with patch.object(INSTALLER['platform'], 'system', return_value='Linux'), patch.object(INSTALLER['platform'], 'machine', return_value='aarch64'):
            with self.assertRaisesRegex(ValueError, '^live mode supports Linux x86_64 only; supply pinned Mac prerequisites locally$'):
                INSTALLER['prerequisites']('live')

    def test_arm64_ci_mode_is_accepted(self):
        with patch.object(INSTALLER['platform'], 'system', return_value='Linux'), patch.object(INSTALLER['platform'], 'python_implementation', return_value='CPython'), patch.object(INSTALLER['sys'], 'version_info', (3, 12, 0)):
            with patch.object(INSTALLER['platform'], 'machine', return_value='aarch64'):
                INSTALLER['prerequisites']('ci')
            with patch.object(INSTALLER['platform'], 'machine', return_value='riscv64'):
                with self.assertRaisesRegex(ValueError, '^ci mode supports Linux x86_64 and aarch64 only$'):
                    INSTALLER['prerequisites']('ci')

    def test_every_provider_lock_has_both_linux_hashes(self):
        for root in ('persistent', 'ephemeral', 'cluster'):
            with self.subTest(root=root):
                text = (ROOT / 'infra' / root / '.terraform.lock.hcl').read_text()
                providers = dict(re.findall(r'^provider "([^"]+)" \{(.*?)^\}', text, re.MULTILINE | re.DOTALL))
                self.assertEqual(sorted(providers), sorted(ARM64_PROVIDER_HASHES))
                for name, block in providers.items():
                    found = re.findall(r'"(h1:[^"]+)"', block)
                    self.assertEqual((len(found), len(set(found))), (2, 2), name)
                    self.assertIn(ARM64_PROVIDER_HASHES[name], found)

    def test_unsupported_python_abi_fails_without_download(self):
        with patch.object(INSTALLER['platform'], 'system', return_value='Linux'), patch.object(INSTALLER['platform'], 'machine', return_value='x86_64'), patch.object(INSTALLER['sys'], 'version_info', (3, 11, 0)):
            with self.assertRaisesRegex(ValueError, 'CPython 3.12'):
                INSTALLER['prerequisites']('ci')

    def test_queue_wrong_fails_structural_check(self):
        document = {'concurrency': {'group': 'parchwell-ephemeral', 'queue': 'wrong', 'cancel-in-progress': 'false'}}
        with self.assertRaisesRegex(ValueError, 'concurrency must be exactly'):
            CHECKER['check_queue'](document, 'cluster-smoke.yml')

    def test_scenario_missing_concurrency_fails_check_queue(self):
        document = CHECKER['load_yaml']((ROOT / '.github/workflows/scenario.yml').read_text())
        del document['concurrency']
        with self.assertRaisesRegex(ValueError, r"^scenario\.yml: concurrency must be exactly "):
            CHECKER['check_queue'](document, 'scenario.yml')

    def test_missing_root_test_directory_fails_before_terraform(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'infra/persistent').mkdir(parents=True)
            with self.assertRaisesRegex(ValueError, 'root-local tests'):
                CHECKER['terraform_test_paths'](root)

    def test_actionlint_queue_exception_keeps_other_errors_visible(self):
        with tempfile.TemporaryDirectory() as directory:
            workflow = Path(directory) / 'synthetic.yml'
            workflow.write_text('''name: synthetic
on: workflow_dispatch
concurrency:
  group: parchwell-ephemeral
  queue: max
  cancel-in-progress: false
jobs:
  synthetic:
    runs-on: ubuntu-24.04
    malformed-field: true
    steps:
      - run: echo synthetic
''')
            diagnostic = '^unexpected key "queue" for "concurrency" section\\. expected one of "cancel-in-progress", "group"$'
            result = subprocess.run(['actionlint', '-ignore', diagnostic, str(workflow)], capture_output=True, text=True, timeout=30)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('malformed-field', result.stdout + result.stderr)
            self.assertNotIn('unexpected key "queue"', result.stdout + result.stderr)

    def test_strict_kubernetes_schema_rejects_unknown_field(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = Path(directory) / 'synthetic.yaml'
            manifest.write_text('''apiVersion: v1
kind: ConfigMap
metadata:
  name: synthetic
unknownSyntheticField: true
''')
            result = subprocess.run(['bash', str(SCRIPTS / 'kubeconform.sh'), str(manifest)], capture_output=True, text=True, timeout=60)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('unknownSyntheticField', result.stdout + result.stderr)
            self.assertIn('not allowed', result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main()
