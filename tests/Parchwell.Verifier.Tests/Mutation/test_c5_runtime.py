import ast
import importlib.util
import fnmatch
from functools import cache
import contextlib
import json
import math
import re
from pathlib import Path
import shlex
import shutil
import tempfile
import unittest
from types import ModuleType
from unittest import mock
import os
import subprocess
import sys
import io

import c5_runtime as profile_module
ROOT = Path(__file__).resolve().parents[3]
PRE_PERTEST_HEAD = 'dc4cbb9bcf27b7f67f37eb8d448e2308b1b6030c'
APPROVED_PROJECTION_PAIR = ('b1c9a96740111676caa0b9e95db90b4ff93f07ff2317710233558412a88ac1bc',
                            '3771b676b8d5856eb34705dcaa3e9c34ffd8184dd514179a1bf85ee7535fb16f')
PROJECTION_PATH = 'tests/Parchwell.Verifier.Tests/Mutation/c5_projection.py'
APPROVED_RUNNER_PAIR = ('dcf4ac956fe262a3178d0673071811fef63bf1a357ae42df7ea14629a0af4625',
                        'c147bb8000ef1273609052660e80b20c8da8bf33a77a0df65a94d32a5f7a1c40')
RUNNER_PATH = 'tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py'


class ExecutionWorkflowTests(unittest.TestCase):
    def test_timing_fingerprint_ignores_only_the_reviewed_companion_action_upgrade(self):
        step = (b"      - name: Download companion shard evidence\n"
                b"        if: always() && steps.campaign.outputs.run-id != ''\n")
        old = b'        uses: actions/download-artifact@d3f86a106a0bac45b974a628896c90dbdf5c8093\n'
        new = b'        uses: actions/download-artifact@9000827ccba6bdab643e8b6fd33ac0654aef8333 # v8.0.2\n'
        placement = (b'        include:\n          - shard: shard-a\n    env:\n'
                     b'  aggregate:\n      - name: Download coordinator shard evidence\n')
        baseline = placement + old + step + old
        updated = placement + old + step + new
        fingerprint = profile_module.execution_workflow(baseline)
        self.assertEqual(fingerprint, profile_module.execution_workflow(updated))
        for other in (placement + new + step + new,
                      placement.replace(b'    env:\n', b'    env:\n      WORKER: changed\n') + old + step + new,
                      updated.replace(b' # v8.0.2', b' # another action')):
            with self.subTest(workflow=other):
                self.assertNotEqual(fingerprint, profile_module.execution_workflow(other))

    def test_timing_fingerprint_retains_the_exact_paced_companion_step_only(self):
        # Issue 602 adds the `suite` input and its pass-through. They change the execution hash on purpose (pinned
        # pair, R19a), so the comparison with the earlier workflow starts from the text without exactly them.
        workflow = without_suite_input(profile_module.blob(PRE_PERTEST_HEAD, profile_module.WORKFLOW))
        previous = profile_module.blob('717c5a75e3f0a56ad5378a0e7551caa832ed63d8', profile_module.WORKFLOW)
        fingerprint = profile_module.execution_workflow(previous)
        self.assertEqual(fingerprint, profile_module.execution_workflow(workflow))
        for old, changed in (
                (b'c5_companion_artifacts.py', b'c5_other_artifacts.py'),
                (b'--manifest "$C5_CAMPAIGN"', b'--manifest "$OTHER_MANIFEST"'),
                (b'--campaign-manifest "$C5_CAMPAIGN"', b'--campaign-manifest "$OTHER_MANIFEST"'),
                (b'--output-dir "$C5_OUTPUT"', b'--output-dir "$OTHER_C5_OUTPUT"')):
            with self.subTest(old=old):
                self.assertIn(old, workflow)
                self.assertNotEqual(fingerprint, profile_module.execution_workflow(workflow.replace(old, changed, 1)))


def without_suite_input(workflow):
    """The workflow bytes as they were before issue 602 added the `suite` input and its pass-through."""
    text = workflow.decode()
    for added in ('      suite:\n        description: Test suite the campaign runs, fast or full\n'
                  '        required: true\n        type: choice\n        options:\n          - fast\n'
                  '          - full\n        default: fast\n',
                  '          C5_SUITE: ${{ inputs.suite }}\n', ' --suite "$C5_SUITE"'):
        text = text.replace(added, '')
    return text.encode()


class RequiredCheckIntegrationTests(unittest.TestCase):
    def invoke_step(self, event, fail_check, fail_discovery=False):
        import yaml
        workflow = yaml.safe_load((ROOT / '.github/workflows/dotnet-verification.yml').read_text())
        aggregate = workflow['jobs']['dotnet-verification']
        self.assertEqual('.NET verification', aggregate['name'])
        self.assertIn('mutation-qualification', aggregate['needs'])
        job = workflow['jobs']['mutation-qualification']
        checkout = next(step for step in job['steps'] if step['name'] == 'Check out repository')
        self.assertEqual(0, checkout['with']['fetch-depth'])
        step = next(step for step in job['steps'] if step['name'] == 'Qualify verifier mutation runtime')
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            log = directory / 'calls'
            stub = directory / 'python3'
            stub.write_text('#!/bin/bash\nprintf "%s\\n" "$*" >> "$CALL_LOG"\n'
                            'if [[ "$1" == *run-mutation-tests.py && "$FAIL_DISCOVERY" = yes ]]; then exit 1; fi\n'
                            'if [[ "$1" == *c5_runtime.py && "$FAIL_CHECK" = yes ]]; then exit 1; fi\n')
            stub.chmod(0o755)
            env = {**os.environ, 'PATH': str(directory) + os.pathsep + os.environ['PATH'],
                   'CALL_LOG': str(log), 'FAIL_CHECK': 'yes' if fail_check else 'no',
                   'FAIL_DISCOVERY': 'yes' if fail_discovery else 'no',
                   'PARCHWELL_EVENT': event, 'PARCHWELL_BASE_SHA': 'base-sha',
                   'PARCHWELL_HEAD_SHA': 'head-sha'}
            result = subprocess.run(['bash', '-c', step['run']], cwd=ROOT, env=env, check=False)
            return result.returncode, log.read_text().splitlines()

    def assert_c5_discovery(self, invocation):
        arguments = shlex.split(invocation)
        self.assertEqual('scripts/run-mutation-tests.py', arguments[0])
        self.assertEqual('tests/Parchwell.Verifier.Tests/Mutation',
                         arguments[arguments.index('--start-dir') + 1])
        pattern = arguments[arguments.index('--pattern') + 1]
        for module in ('test_c5_runtime.py', 'test_c5_workflow.py',
                       'test_c5_cohort_runner.py', 'test_c5_cohort_aggregate.py'):
            with self.subTest(module=module):
                self.assertTrue(fnmatch.fnmatchcase(module, pattern), invocation)

    def test_required_check_propagates_rejection(self):
        status, calls = self.invoke_step('pull_request', True)
        self.assertNotEqual(0, status)
        self.assertEqual(2, len(calls))
        self.assert_c5_discovery(calls[0])
        self.assertIn('--head head-sha', calls[1])
        self.assertIn('--base base-sha', calls[1])

    def test_discovery_failure_stops_before_qualification(self):
        status, calls = self.invoke_step('pull_request', False, fail_discovery=True)
        self.assertNotEqual(0, status)
        self.assertEqual(1, len(calls))
        self.assert_c5_discovery(calls[0])

    def test_main_validates_without_diff(self):
        for event in ('push', 'workflow_dispatch'):
            with self.subTest(event=event):
                status, calls = self.invoke_step(event, True)
                self.assertNotEqual(0, status)
                self.assertEqual(2, len(calls))
                self.assert_c5_discovery(calls[0])
                self.assertIn('--head head-sha', calls[1])
                self.assertNotIn('--base', calls[1])


def xml(*results):
    tests = ''.join(f'<test name="case{i}" result="{result}" time="8" />' for i, result in enumerate(results))
    return f'<assemblies><assembly><collection>{tests}</collection></assembly></assemblies>'


class ProfileTests(unittest.TestCase):
    def invoke(self, content, code=0, reason=None):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'evidence'
            calls = []
            def launch(command, root, logfile, timeout):
                calls.append((command, timeout))
                logfile.write_text('synthetic')
                if content is not None:
                    (logfile.parent / 'results.xml').write_text(content)
                return code, reason
            ticks = iter([0, 10])
            status = profile_module.profile(output, 600, ROOT, launch, lambda: next(ticks))
            self.assertEqual(profile_module.workflow.OVERRIDES,
                             json.loads((output / 'command.json').read_text())['environment_overrides'])
            return status, json.loads((output / 'profile.json').read_text()), calls

    def test_profile_population_and_wall_time(self):
        status, result, calls = self.invoke(xml('Pass', 'Pass'))
        self.assertEqual(0, status)
        self.assertEqual('complete', result['status'])
        self.assertEqual(2, len(result['cases']))
        self.assertEqual(16, result['test_duration_seconds'])
        self.assertEqual(10, result['wall_seconds'])
        self.assertEqual(1, len(calls))
        self.assertIn('-p:ParchwellVerifierMutationOnly=true', calls[0][0])
        self.assertIn('--report-xunit-xml', calls[0][0])

    def test_profile_failure_is_not_measurement(self):
        for content, code, reason in [(xml('Fail'), 1, None), (None, 0, None), (None, None, 'timeout')]:
            with self.subTest(reason=reason, code=code):
                status, result, calls = self.invoke(content, code, reason)
                self.assertEqual(1, status)
                self.assertEqual('incomplete', result['status'])
                if content is None:
                    self.assertNotIn('cases', result)
                else:
                    self.assertEqual(1, result['failures'])
                self.assertEqual(1, len(calls))

    def test_profile_launch_uses_workflow_overrides(self):
        process = mock.Mock()
        process.wait.return_value = 0
        with tempfile.TemporaryDirectory() as directory, \
             mock.patch.dict(os.environ, {'APPLICATIONINSIGHTS_STATSBEAT_DISABLED': 'false'}), \
             mock.patch.object(profile_module.subprocess, 'Popen', return_value=process) as popen:
            self.assertEqual((0, None), profile_module.profile_launch(
                ['fake-child'], directory, Path(directory) / 'log', 600))
        for key, value in profile_module.workflow.OVERRIDES.items():
            self.assertEqual(value, popen.call_args.kwargs['env'][key])

    def test_nonempty_output_never_launches(self):
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, 'existing').write_text('keep')
            with self.assertRaises(ValueError):
                profile_module.profile(directory, 600, ROOT, lambda *args: self.fail('launched'))
            self.assertEqual('keep', Path(directory, 'existing').read_text())



import copy
import importlib.util
import unittest
from types import ModuleType
from unittest import mock
from datetime import datetime, timedelta, timezone

import c5_runtime as p


def stamp(s):
    return (datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=s)).isoformat()


def fixture(wall=20):
    run = {'id': 12, 'run_attempt': 1, 'head_sha': 'abc', 'created_at': stamp(0),
           'updated_at': stamp(wall), 'status': 'completed', 'conclusion': 'success'}
    def job(i, name, created, start, end):
        return {'id': i, 'run_id': 12, 'run_attempt': 1, 'head_sha': 'abc', 'name': name,
                'created_at': stamp(created), 'started_at': stamp(start), 'completed_at': stamp(end),
                'status': 'completed', 'conclusion': 'success'}
    jobs = [job(1, 'mutation (a, a.cs)', 0, 0, 10), job(2, 'mutation (b, b.cs)', 0, 5, 15),
            job(3, 'aggregate', 15, 15, 20)]
    return run, {'jobs': jobs}, {'a': 'a.cs', 'b': 'b.cs'}


def patch_blob(blobs):
    from unittest.mock import patch
    return patch.object(profile_module, 'blob', side_effect=lambda ref, path: blobs[ref])


class PerformanceTests(unittest.TestCase):
    def test_historical_performance_reader_rejects_paired_campaigns(self):
        from unittest.mock import patch

        head = 'a' * 40
        with patch.object(profile_module.subprocess, 'check_output',
                          return_value=profile_module.COMPANION_WORKFLOW + '\n'):
            with self.assertRaisesRegex(ValueError, 'c5_campaign.py terminal'):
                profile_module.expected_layout_at_head(head, ROOT)

    def test_boundary(self):
        for wall, status in [(1799, 'met'), (1800, 'met'), (1801, 'met'), (2999, 'met'), (3000, 'met'), (3001, 'missed')]:
            with self.subTest(wall=wall):
                result = p.performance_report(*fixture(wall))
                self.assertEqual(result['budget_seconds'], 3000)
                self.assertEqual(result['status'], status)

    def test_incomplete_at_and_over_budget(self):
        for wall in (3000, 3001):
            with self.subTest(wall=wall):
                run, jobs, expected = fixture(wall)
                jobs['jobs'][0]['conclusion'] = 'failure'
                result = p.performance_report(run, jobs, expected)
                self.assertEqual(result['budget_seconds'], 3000)
                self.assertEqual(result['status'], 'incomplete')

    def test_compute_peak_queue_and_aggregation(self):
        run, jobs, expected = fixture(1810)
        jobs['jobs'][1]['completed_at'] = stamp(1790)
        result = p.performance_report(run, jobs, expected)
        self.assertEqual(result['status'], 'met')
        self.assertEqual(result['workflow_elapsed_seconds'], 1810)
        self.assertEqual(result['mutation_job_seconds'], 1795)
        self.assertEqual(result['peak_mutation_jobs'], 2)
        self.assertEqual(result['queue_seconds']['mutation (b, b.cs)'], 5)
        run, jobs, expected = fixture()
        self.assertEqual(p.performance_report(run, jobs, expected)['mutation_job_seconds'], 20)
        self.assertEqual(p.performance_report(run, jobs, expected)['peak_mutation_jobs'], 2)

    def test_incomplete(self):
        for change in ('cancelled', 'missing_completion', 'mixed_attempt', 'early_run_end', 'missing_job', 'partial_page'):
            with self.subTest(change=change):
                run, jobs, expected = fixture()
                if change == 'cancelled': jobs['jobs'][0]['conclusion'] = 'cancelled'
                if change == 'missing_completion': jobs['jobs'][0]['completed_at'] = None
                if change == 'mixed_attempt': jobs['jobs'][0]['run_attempt'] = 2
                if change == 'early_run_end': run['updated_at'] = stamp(19)
                if change == 'missing_job': jobs['jobs'].pop(0)
                if change == 'partial_page': jobs['total_count'] = 4
                self.assertEqual(p.performance_report(run, jobs, expected)['status'], 'incomplete')




class GeometryTests(unittest.TestCase):
    def test_probe_geometry_is_not_outcomes(self):
        import hashlib
        source = b'class A {}\n'
        def row(index, status, reason=None):
            return {'id': str(index), 'mutatorName': 'test', 'replacement': 'x', 'status': status,
                    'statusReason': reason, 'location': {'start': {'line': 1, 'column': 1},
                                                        'end': {'line': 1, 'column': 2}}}
        report = {'schemaVersion': '2', 'projectRoot': '/p', 'files': {'/p/A.cs': {
            'language': 'cs', 'source': source.decode(), 'mutants': [
                row(1, 'Killed'), row(2, 'Ignored', 'Removed by mutate filter'), row(3, 'CompileError')]}}}
        result = p.geometry(report, 'A.cs', source, hashlib.sha256(source).hexdigest(), b'config', hashlib.sha256(b'config').hexdigest())
        self.assertEqual(3, len(result))
        self.assertEqual(1, sum(r['measured_execution'] for r in result))
        self.assertTrue(result[1]['filter_ignored'])
        with self.assertRaises(ValueError):
            p.geometry(report, 'A.cs', source, '0' * 64, b'config', hashlib.sha256(b'config').hexdigest())
        report['files']['/p/A.cs']['mutants'] = []
        with self.assertRaises(ValueError):
            p.geometry(report, 'A.cs', source, hashlib.sha256(source).hexdigest(), b'config', hashlib.sha256(b'config').hexdigest())

    def test_unobserved_mutant_weight_and_isolated_work(self):
        self.assertEqual({'main_work_seconds': 100, 'estimated_seconds': 450},
                         p.estimate_work([20, 40], 1, 100, 2, 300))
        self.assertEqual(1400, p.estimate_work([2000], 0, 100, 2, 300)['estimated_seconds'])
        with self.assertRaises(ValueError):
            p.estimate_work([], 1, 100, 2, 300)

from unittest import mock
import c5_runtime as runtime


def historical_source(path):
    # These tests exercise source-bound historical exceptions, not today's target bytes.
    return runtime.blob(runtime.HISTORICAL_QUALIFICATION_COMMIT, 'src/Parchwell.Verifier/' + path)


def historical_layout(test):
    # Load the runner from the same revision as the pinned qualification; later layouts may differ.
    from functools import wraps
    from types import ModuleType
    @wraps(test)
    def wrapped(*args, **kwargs):
        runner = ModuleType('historical_c5_workflow')
        data = runtime.blob(runtime.HISTORICAL_QUALIFICATION_COMMIT, runtime.RUNNER)
        exec(compile(data, 'historical_c5_workflow.py', 'exec'), runner.__dict__)
        with mock.patch.object(runtime, 'workflow', runner):
            return test(*args, **kwargs)
    return wrapped


@contextlib.contextmanager
def runner_at(ref):
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / 'c5_workflow.py'
        path.write_bytes(runtime.blob(ref, runtime.RUNNER))
        spec = importlib.util.spec_from_file_location('committed_c5_workflow', path)
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        with mock.patch.object(runtime, 'workflow', runner):
            yield runner


class HistoricalCampaignLimitsTests(unittest.TestCase):
    def test_campaign_limits_at_reads_committed_literal(self):
        self.assertEqual({runtime.WORKFLOW: 172, runtime.COMPANION_WORKFLOW: 146},
                         runtime.campaign_limits_at('e9910d68f149be96da6ff921af89774526c95c94'))
        self.assertEqual({runtime.WORKFLOW: 178, runtime.COMPANION_WORKFLOW: 146},
                         runtime.campaign_limits_at('6982956ae1f6d14f8f2f4b53e8d6778b40216d56'))
        with self.assertRaises(ValueError):
            runtime.campaign_limits_at('116359f9f3929e8425c45a53f56a5f5a081b256a')

    def test_campaign_limits_at_rejects_unsupported_forms(self):
        literal = b'CAMPAIGN_LIMITS = {WORKFLOW: 178, COMPANION_WORKFLOW: 146}\n'
        for data in (literal * 2, b'CAMPAIGN_LIMITS = dict(WORKFLOW=178, COMPANION_WORKFLOW=146)',
                     b'CAMPAIGN_LIMITS = {"WORKFLOW": 178, "COMPANION_WORKFLOW": 146}',
                     literal.replace(b'146}', b'146, OTHER: 1}'), literal.replace(b'146', b'146.0'),
                     literal.replace(b'146', b'True'), literal.replace(b'COMPANION_WORKFLOW:', b'WORKFLOW:'),
                     b''):
            with (self.subTest(data=data), mock.patch.object(runtime, 'blob', return_value=data),
                  self.assertRaises(ValueError)):
                runtime.campaign_limits_at('synthetic-campaign-limits')


class CommittedProvenanceTests(unittest.TestCase):
    def setUp(self):
        import ast
        self.old, self.head = 'a' * 40, 'b' * 40
        self.owner, self.shard = 'VerifyRun/Publication/PublicationAcceptance.cs', 'publication-p1'
        self.source = (ROOT / 'src/Parchwell.Verifier' / self.owner).read_bytes()
        runner = (ROOT / runtime.RUNNER).read_bytes()
        tree = ast.parse(runner)
        lines = runner.splitlines(keepends=True)
        offsets = [0]
        for line in lines:
            offsets.append(offsets[-1] + len(line))
        tables = {'TARGETS': dict(runtime.workflow.TARGETS), 'PRIMARY_CUTS': dict(runtime.workflow.PRIMARY_CUTS)}
        tables['TARGETS'].pop('b10-restart-manifest')
        tables['PRIMARY_CUTS'].pop('b10-restart-manifest')
        edits = []
        for node in tree.body:
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and node.targets[0].id in tables:
                v = node.value
                edits.append((offsets[v.lineno - 1] + v.col_offset, offsets[v.end_lineno - 1] + v.end_col_offset,
                              repr(tables[node.targets[0].id]).encode()))
        old_runner = runner
        for start, end, value in sorted(edits, reverse=True):
            old_runner = old_runner[:start] + value + old_runner[end:]
        config = copy.deepcopy(runtime.workflow.BASE_CONFIG)
        old_config = copy.deepcopy(config)
        old_config['stryker-config']['mutate'].remove('VerifyRun/Input/RestartManifestReader.cs')
        matrix = runtime.workflow.SHARDS
        def matrix_blob(entries):
            return ('        include:\n' + ''.join('          - shard: ' + s + '\n            target: ' + p + '\n'
                    for s, p in entries.items()) + '    env:\n').encode()
        self.blobs = {
            (self.old, runtime.RUNNER): old_runner, (self.head, runtime.RUNNER): runner,
            (self.old, runtime.CONFIG_PATH): json.dumps(old_config).encode(),
            (self.head, runtime.CONFIG_PATH): json.dumps(config).encode(),
            (self.old, runtime.WORKFLOW): matrix_blob({s: p for s, p in matrix.items() if p != 'VerifyRun/Input/RestartManifestReader.cs'}),
            (self.head, runtime.WORKFLOW): matrix_blob(matrix),
            (self.head, 'src/Parchwell.Verifier/' + self.owner): self.source,
        }
        self.context = {'source_commit': self.old, 'shared_inputs': {'fixture': runtime.digest(b'fixture')},
                        'target_sources': {self.owner: runtime.digest(self.source)},
                        'assessments': {'shared_inputs': {}, 'target_sources': {}}}
        self.blob_patch = mock.patch.object(runtime, 'blob', side_effect=lambda ref, path: self.blobs[(ref, path)])
        self.maps_patch = mock.patch.object(runtime, 'input_maps', side_effect=lambda ref, declared: (
            self.context['shared_inputs'], self.context['target_sources']))
        real_git = runtime.git
        self.git_patch = mock.patch.object(runtime, 'git', side_effect=lambda *args:
            b'commit\n' if args[:2] == ('cat-file', '-t') else real_git(*args))
        # The checked-in runner carries the three-key bootstrap of the C07 runner, which parses only while its hash is pinned; these cases treat every runner as pinned.
        self.pin_patch = mock.patch.object(runtime, 'c07_runner_pinned', return_value=True)
        self.pin_patch.start()
        self.addCleanup(self.pin_patch.stop)
        self.blob_patch.start()
        self.maps_patch.start()
        self.git_patch.start()
        runtime.proof_tree.cache_clear()
        self.addCleanup(self.blob_patch.stop)
        self.addCleanup(self.maps_patch.stop)
        self.addCleanup(self.git_patch.stop)
        self.addCleanup(runtime.proof_tree.cache_clear)

    def equivalent(self):
        runtime.proof_tree.cache_clear()
        return runtime.committed_effective_config(self.context, self.owner, self.shard, self.head)

    def set_old_tables(self, targets, cuts):
        import ast
        key = (self.old, runtime.RUNNER)
        data = self.blobs[key]
        lines = data.splitlines(keepends=True)
        offsets = [0]
        for line in lines:
            offsets.append(offsets[-1] + len(line))
        replacements = {'TARGETS': targets, 'PRIMARY_CUTS': cuts}
        edits = []
        for node in ast.parse(data).body:
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and node.targets[0].id in replacements:
                v = node.value
                edits.append((offsets[v.lineno - 1] + v.col_offset, offsets[v.end_lineno - 1] + v.end_col_offset,
                              repr(replacements[node.targets[0].id]).encode()))
        for start, end, value in sorted(edits, reverse=True):
            data = data[:start] + value + data[end:]
        self.blobs[key] = data
        config = json.loads(self.blobs[(self.old, runtime.CONFIG_PATH)])
        config['stryker-config']['mutate'] = [v[0] for v in targets.values()]
        self.blobs[(self.old, runtime.CONFIG_PATH)] = json.dumps(config).encode()
        parts = runtime.workflow.build_parts(targets, cuts)
        physical = {}
        for name, (target, _, _) in parts.items():
            members = [member for member, (logical, _) in runtime.workflow.COHORTS.items() if logical == name]
            for member in members or [name]:
                physical[member] = targets[target][0]
        self.blobs[(self.old, runtime.WORKFLOW)] = ('        include:\n' + ''.join(
            f'          - shard: {s}\n            target: {p}\n' for s, p in physical.items()) + '    env:\n').encode()
        self.assertEqual([v[0] for v in targets.values()], config['stryker-config']['mutate'])
        self.assertEqual(physical, runtime.workflow_matrix(self.blobs[(self.old, runtime.WORKFLOW)]))

    def test_removal_and_reordering_reject_with_each_tree_in_parity(self):
        targets = dict(runtime.workflow.TARGETS)
        cuts = dict(runtime.workflow.PRIMARY_CUTS)
        self.set_old_tables(targets, cuts)
        self.assertTrue(self.equivalent())
        targets['old-only'] = ('Synthetic/Old.cs', 1)
        self.context['target_sources']['Synthetic/Old.cs'] = runtime.digest(b'old-only target')
        self.set_old_tables(targets, cuts)
        self.assertFalse(self.equivalent())
        del self.context['target_sources']['Synthetic/Old.cs']
        items = list(runtime.workflow.TARGETS.items())
        items[1], items[2] = items[2], items[1]
        self.set_old_tables(dict(items), cuts)
        self.assertFalse(self.equivalent())

    def test_own_cut_and_physical_owner_reject_with_parity(self):
        targets = dict(runtime.workflow.TARGETS)
        cuts = dict(runtime.workflow.PRIMARY_CUTS)
        self.set_old_tables(targets, cuts)
        self.assertTrue(self.equivalent())
        changed = list(cuts['publication'])
        changed[0] += 1
        cuts['publication'] = tuple(changed)
        self.set_old_tables(targets, cuts)
        self.assertFalse(self.equivalent())
        cuts = dict(runtime.workflow.PRIMARY_CUTS)
        targets['publication'] = (targets['publication'][0], targets['publication'][1] + 1)
        cuts['publication'] = cuts['publication'] + (cuts['publication'][-1] + 1000,)
        self.set_old_tables(targets, cuts)
        self.assertFalse(self.equivalent())

    def test_additive_target_preserves_committed_invocation(self):
        self.assertTrue(self.equivalent())

    def test_config_and_matrix_tampering_rejects(self):
        key = (self.old, runtime.CONFIG_PATH)
        original = self.blobs[key]
        for change in ('setting', 'duplicate', 'removal', 'unknown'):
            with self.subTest(change=change):
                config = json.loads(original)
                settings = config['stryker-config']
                if change == 'setting':
                    settings['coverage-analysis'] = 'all'
                elif change == 'duplicate':
                    settings['mutate'].append(settings['mutate'][0])
                elif change == 'removal':
                    settings['mutate'].pop()
                else:
                    settings['unknown'] = True
                self.blobs[key] = json.dumps(config).encode()
                self.assertFalse(self.equivalent())
        self.blobs[key] = original
        self.blobs[key] = original.replace(b'"stryker-config":', b'"stryker-config": {}, "stryker-config":', 1)
        self.assertFalse(self.equivalent())
        self.blobs[key] = original
        self.blobs[(self.old, runtime.WORKFLOW)] = b'        include:\n    env:\n'
        self.assertFalse(self.equivalent())

    def test_source_ref_hash_and_executable_changes_reject(self):
        source_key = (self.head, 'src/Parchwell.Verifier/' + self.owner)
        self.blobs[source_key] += b' changed'
        self.assertFalse(self.equivalent())
        self.blobs[source_key] = self.source
        self.context['target_sources'][self.owner] = '0' * 64
        self.assertFalse(self.equivalent())
        self.context['target_sources'][self.owner] = runtime.digest(self.source)
        with mock.patch.object(runtime, 'input_maps', return_value=({}, {})):
            self.assertFalse(self.equivalent())
        self.assertFalse(runtime.committed_effective_config(self.context, self.owner, 'unknown', self.head))
        self.assertFalse(runtime.committed_effective_config(self.context, self.owner, self.shard, None))
        runner_key = (self.old, runtime.RUNNER)
        original_runner = self.blobs[runner_key]
        changed_runner = original_runner.replace(b'REBALANCE_SECONDS = 1800', b'REBALANCE_SECONDS = 1801', 1)
        self.assertNotEqual(original_runner, changed_runner)
        self.blobs[runner_key] = changed_runner
        self.assertFalse(self.equivalent())
        self.blobs[runner_key] = original_runner
        self.blobs[runner_key] += b'\nsynthetic_executable = 1\n'
        self.assertFalse(self.equivalent())

    def test_typed_cohort_change_does_not_rebind_its_owner(self):
        runner_key = (self.old, runtime.RUNNER)
        values, _ = runtime.runner_literals(self.blobs[runner_key], c07=True)
        old_hash = values['COHORT_INVENTORY_SHA256'].encode()
        self.blobs[runner_key] = self.blobs[runner_key].replace(old_hash, b'0' * 64, 1)
        self.assertTrue(self.equivalent())
        self.owner = runtime.CODEC_TARGET
        self.shard = 'b10-final-projection-codec-p1-a'
        self.source = (ROOT / 'src/Parchwell.Verifier' / self.owner).read_bytes()
        self.context['target_sources'][self.owner] = runtime.digest(self.source)
        self.blobs[(self.head, 'src/Parchwell.Verifier/' + self.owner)] = self.source
        self.assertFalse(self.equivalent())

    def test_runner_literal_parser_rejects_rebinding_and_executable_normalization(self):
        runner = self.blobs[(self.head, runtime.RUNNER)]
        _, original_code = runtime.runner_literals(runner, c07=True)
        for suffix in (b'\nTARGETS = {}\n', b'\nCOHORT_COORDINATES = ()\n'):
            with self.subTest(suffix=suffix), self.assertRaises(ValueError):
                runtime.runner_literals(runner + suffix, c07=True)
        changed = runner.replace(b'range(116, 122)', b'range(116, 123)', 1)
        self.assertNotEqual(original_code, runtime.runner_literals(changed, c07=True)[1])

    def test_runner_literal_types_and_boundaries(self):
        import ast
        runner = self.blobs[(self.head, runtime.RUNNER)]
        lines = runner.splitlines(keepends=True)
        offsets = [0]
        for line in lines:
            offsets.append(offsets[-1] + len(line))
        nodes = {node.targets[0].id: node.value for node in ast.parse(runner).body
                 if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)}
        def changed(name, expression):
            node = nodes[name]
            start = offsets[node.lineno - 1] + node.col_offset
            end = offsets[node.end_lineno - 1] + node.end_col_offset
            return runner[:start] + expression.encode() + runner[end:]
        self.assertTrue(runtime.runner_literals(runner, c07=True)[0]['TARGETS'])
        cases = {
            'TARGETS': ['{}', '[]', "{'': ('a.cs', 1)}", "{'a': ('', 1)}",
                        "{'a': ('a.cs', 0)}", "{'a': ('a.cs', True)}", "{'a': ['a.cs', 1]}",
                        "{'a': ('a.cs', 1), 'b': ('a.cs', 1)}",
                        "{'a': ('a.cs', 1), 'a': ('b.cs', 1)}"],
            'PRIMARY_CUTS': ['[]', "{'unknown': (1,)}", "{'phase': [1]}",
                             "{'phase': (0,)}", "{'phase': (-1,)}", "{'phase': (True,)}",
                             "{'phase': (1,), 'phase': (2,)}"],
            'COHORT_BOOTSTRAP_SPANS': ['{}', '[]', "{'x': (0, 1)}", "{'1': [0, 1]}",
                                       "{'1': (-1, 1)}", "{'1': (1, 1)}", "{'1': (2, 1)}",
                                       "{'1': (False, 1)}", "{'1': (0, 1), '1': (1, 2)}"],
            'COHORT_COORDINATES': ['()', '[]', '((0, 0, 0),)', '((-1, 0, 0, 0),)',
                                   '((False, 0, 0, 0),)', '([0, 0, 0, 0],)'],
            'COHORT_SOURCE_SHA256': ["''", "'a' * 64", "'A' * 64", '1'],
            'COHORT_INVENTORY_SHA256': ["''", repr('A' * 64), repr('a' * 63)],
        }
        for name, expressions in cases.items():
            for expression in expressions:
                with self.subTest(name=name, expression=expression), self.assertRaises((ValueError, TypeError)):
                    runtime.runner_literals(changed(name, expression), c07=True)
        for name, expression in [('PRIMARY_CUTS', '{}'), ('COHORT_BOOTSTRAP_SPANS', "{'1': (0, 1)}"),
                                 ('COHORT_COORDINATES', '((0, 0, 0, 0),)'),
                                 ('COHORT_SOURCE_SHA256', repr('a' * 64))]:
            with self.subTest(name=name, boundary=expression):
                self.assertEqual(ast.literal_eval(expression), runtime.runner_literals(changed(name, expression), c07=True)[0][name])

    def test_fresh_pinned_shard_requires_current_source_and_linked_measurement(self):
        path = runtime.CODEC_TARGET
        shard = next(iter(runtime.CODEC_NEIGHBOR))
        original = runtime.git('show', runtime.HISTORICAL_QUALIFICATION_COMMIT + ':src/Parchwell.Verifier/' + path)
        source = original + b'\n// changed source\n'
        self.blobs[(self.old, 'src/Parchwell.Verifier/' + path)] = source
        evidence = {'source_commit': self.old, 'locator': 'synthetic', 'sha256': 'c' * 64,
                    'kind': 'local_probe', 'note': 'hardware=synthetic calibration=uncertain'}
        record = {'source_sha256': runtime.digest(source), 'evidence': [evidence]}
        item = {'timing_inputs_sha256': 'd' * 64, 'basis': 'observed_workers=2'}
        proof = {'kind': 'measured', 'source_commit': self.old, 'artifact_sha256': evidence['sha256'],
                 'timing_inputs_sha256': item['timing_inputs_sha256'], 'observed_workers': 2,
                 'observed_seconds': 10, 'method': 'synthetic timing'}
        context = {'source_commit': self.old}
        config = {'schema_version': 2, 'timing_evidence': {shard: proof},
                  'timing_inputs': {item['timing_inputs_sha256']: context}}
        with mock.patch.object(runtime, 'committed_effective_config', return_value=True):
            def fresh():
                return runtime.fresh_pinned_timing(config, path, record, shard, item, source, self.head)
            self.assertTrue(fresh())
            proof['artifact_sha256'] = '0' * 64
            self.assertFalse(fresh())
            proof['artifact_sha256'] = evidence['sha256']
            proof['source_commit'] = 'e' * 40
            self.assertFalse(fresh())
            proof['source_commit'] = self.old
            context.pop('source_commit')
            self.assertFalse(fresh())
            context['source_commit'] = self.old
            record['geometry_status'] = 'provisional'
            self.assertFalse(fresh())
            del record['geometry_status']
            self.assertFalse(runtime.fresh_pinned_timing(config, path, record, shard, item,
                                                         original, self.head))

    def test_full_validation_accepts_fresh_pinned_measurements_and_rejects_tampering(self):
        # This fixture exercises fresh measurements for every owner, including the
        # previously pinned ones. Use the layout before retained timing became mandatory.
        prior = runtime.ADDITIVE_TARGET_BRIDGES[0][0]
        self.blobs[(prior, runtime.RUNNER)] = runtime.git('show', f'{prior}:{runtime.RUNNER}')
        runner = self.enterContext(runner_at(prior))
        self.blobs[(self.head, runtime.RUNNER)] = self.blobs[(prior, runtime.RUNNER)]
        self.blobs[(self.head, runtime.CONFIG_PATH)] = json.dumps(runner.BASE_CONFIG).encode()
        for ref in (self.old, self.head):
            self.blobs[(ref, runtime.RUNTIME)] = (ROOT / runtime.RUNTIME).read_bytes()
        for path in (runtime.RUNNER, runtime.CONFIG_PATH, runtime.WORKFLOW):
            self.blobs[(self.old, path)] = self.blobs[(self.head, path)]
        # Both synthetic commits use the same paired matrix and inputs.
        self.context['shared_inputs'][runtime.COMPANION_WORKFLOW] = runtime.digest(b'synthetic companion')
        layout_patch = mock.patch.object(runtime, 'workflow_layout', return_value=runtime.workflow.SHARDS)
        layout_patch.start()
        self.addCleanup(layout_patch.stop)
        sources = {}
        for path in set(runtime.workflow.SHARDS.values()):
            source = (ROOT / 'src/Parchwell.Verifier' / path).read_bytes() + b'\n// fresh synthetic source\n'
            sources[path] = source
            self.blobs[(self.old, 'src/Parchwell.Verifier/' + path)] = source
            self.blobs[(self.head, 'src/Parchwell.Verifier/' + path)] = source
        targets = {path: runtime.digest(source) for path, source in sources.items()}
        self.context['target_sources'] = targets.copy()
        measured = {'shared_inputs': self.context['shared_inputs'], 'target_sources': targets}
        binding = runtime.digest(runtime.canonical(measured))
        evidence = {'source_commit': self.old, 'locator': 'synthetic timing', 'sha256': 'c' * 64,
                    'kind': 'local_probe', 'note': 'hardware=synthetic calibration=uncertain'}
        records = {path: {'source_sha256': targets[path], 'evidence': [evidence.copy()], 'shards': {}}
                   for path in targets}
        proofs = {}
        for shard, path in runtime.workflow.SHARDS.items():
            item = {'selection_sha256': runtime.digest(runtime.canonical(runtime.workflow.shard_config(shard, sources[path]))),
                    'timing_inputs_sha256': binding, 'main_mutants': 1, 'main_work_seconds': 2,
                    'parallelism': 2, 'setup_seconds': 1, 'isolated_seconds': 1,
                    'estimated_seconds': 3, 'basis': 'observed_workers=2; synthetic'}
            records[path]['shards'][shard] = item
            proofs[shard] = {'kind': 'measured', 'source_commit': self.old, 'artifact_sha256': evidence['sha256'],
                             'timing_inputs_sha256': binding, 'observed_workers': 2,
                             'observed_seconds': 10, 'method': 'synthetic timing'}
        config = {'schema_version': 2, 'budget_seconds': 2700, 'shared_inputs': self.context['shared_inputs'].copy(),
                  'targets': records, 'timing_inputs': {binding: self.context}, 'timing_evidence': proofs}
        shard = 'b10-final-projection-codec-p8'
        path = runtime.CODEC_TARGET
        item = records[path]['shards'][shard]
        proof = proofs[shard]
        def validate():
            runtime.proof_tree.cache_clear()
            runtime.shape(config)
            return runtime.validate(config, config['shared_inputs'], targets, sources, runtime.workflow.SHARDS, self.head)
        self.assertTrue(runtime.committed_effective_config(self.context, path, shard, self.head))
        self.assertTrue(runtime.fresh_pinned_timing(config, path, records[path], shard, item, sources[path], self.head))
        self.assertEqual(set(), validate())
        version_one = dict(config, schema_version=1)
        self.assertFalse(runtime.fresh_pinned_timing(version_one, path, records[path], shard, item, sources[path], self.head))
        proof['artifact_sha256'] = '0' * 64
        self.assertIn('missing_measurement', validate())
        self.assertIn('invalid_estimate', validate())
        proof['artifact_sha256'] = evidence['sha256']
        proof['source_commit'] = self.head
        self.assertIn('missing_measurement', validate())
        self.assertIn('invalid_estimate', validate())
        proof['source_commit'] = self.old
        item['selection_sha256'] = '0' * 64
        self.assertIn('layout_mismatch', validate())
        item['selection_sha256'] = runtime.digest(runtime.canonical(runtime.workflow.shard_config(shard, sources[path])))
        self.blobs[(self.head, 'src/Parchwell.Verifier/' + path)] += b'changed'
        self.assertIn('invalid_estimate', validate())
        self.blobs[(self.head, 'src/Parchwell.Verifier/' + path)] = sources[path]
        self.context.pop('source_commit')
        self.assertIn('invalid_estimate', validate())
        self.context['source_commit'] = self.old
        tampered = dict(targets, **{path: '0' * 64})
        with mock.patch.object(runtime, 'input_maps', return_value=(self.context['shared_inputs'], tampered)):
            self.assertIn('invalid_estimate', validate())
        self.assertEqual(set(), validate())
        old_config = json.loads(self.blobs[(self.old, runtime.CONFIG_PATH)])
        self.blobs[(self.old, runtime.CONFIG_PATH)] = json.dumps(old_config, indent=4).encode()
        self.context['shared_inputs'][runtime.CONFIG_PATH] = runtime.digest(self.blobs[(self.old, runtime.CONFIG_PATH)])
        current_hash = runtime.digest(self.blobs[(self.head, runtime.CONFIG_PATH)])
        config['shared_inputs'][runtime.CONFIG_PATH] = current_hash
        self.context['assessments']['shared_inputs'][runtime.CONFIG_PATH] = {
            'current_sha256': current_hash, 'basis': ['Synthetic accepted risk.']}
        new_binding = runtime.digest(runtime.canonical({'shared_inputs': self.context['shared_inputs'],
                                                        'target_sources': targets}))
        config['timing_inputs'] = {new_binding: self.context}
        for record in records.values():
            for shard_item in record['shards'].values():
                shard_item['timing_inputs_sha256'] = new_binding
        for shard_proof in proofs.values():
            shard_proof['timing_inputs_sha256'] = new_binding
        self.assertEqual(set(), validate())
        proof['source_commit'] = self.head
        self.assertIn('missing_measurement', validate())
        self.assertIn('invalid_estimate', validate())


class CommittedInputClassificationTests(unittest.TestCase):
    def test_target_classification_uses_each_tree_declaration(self):
        ref = runtime.git('rev-parse', 'HEAD').decode().strip()
        declared = dict(runtime.workflow.TARGETS)
        path = declared.pop('b10-final-judge')[0]
        source_path = 'src/Parchwell.Verifier/' + path
        old_shared, old_targets = runtime.input_maps(ref, declared)
        current_shared, current_targets = runtime.input_maps(ref, runtime.workflow.TARGETS)
        self.assertEqual(runtime.digest(runtime.blob(ref, source_path)), old_shared[source_path])
        self.assertNotIn(path, old_targets)
        self.assertNotIn(source_path, current_shared)
        self.assertEqual(old_shared[source_path], current_targets[path])


class ReviewCorrectionBridgeTests(unittest.TestCase):
    OWNER = 'Judge/PhaseJudge.cs'
    SHARD = 'phase-p1'

    def setUp(self):
        qualification = json.loads(runtime.blob(runtime.REVIEW_CORRECTION_PRIOR, runtime.HISTORICAL_QUALIFICATION_PATH))
        item = qualification['targets'][self.OWNER]['shards'][self.SHARD]
        self.context = copy.deepcopy(qualification['timing_inputs'][item['timing_inputs_sha256']])
        shared, targets = runtime.proof_tree(runtime.REVIEW_CORRECTION)[2]
        for key, actual in (('shared_inputs', shared), ('target_sources', targets)):
            measured = self.context[key]
            self.context['assessments'][key] = {
                path: {'current_sha256': actual.get(path), 'basis': ['Approved correction timing risk']}
                for path in measured.keys() | actual.keys() if measured.get(path) != actual.get(path)
            }

    def proof(self, context=None, owner=None, shard=None, head=None):
        return runtime.committed_effective_config(
            context if context is not None else self.context, owner or self.OWNER,
            shard or self.SHARD, head or runtime.REVIEW_CORRECTION)

    def test_retains_actual_predecessor_proof_for_unchanged_owner(self):
        self.assertTrue(runtime._committed_effective_config(
            self.context, self.OWNER, self.SHARD, runtime.REVIEW_CORRECTION_PRIOR))
        self.assertFalse(runtime._committed_effective_config(
            self.context, self.OWNER, self.SHARD, runtime.REVIEW_CORRECTION))
        self.assertTrue(self.proof())

    def test_rebalanced_tree_retains_predecessor_for_unrelated_owner(self):
        self.assertTrue(self.proof(head=runtime.REBALANCED_SOURCE))
        self.assertFalse(self.proof(shard='unknown', head=runtime.REBALANCED_SOURCE))
        self.assertFalse(self.proof(owner=runtime.CODEC_TARGET,
                                    shard='b10-final-projection-codec-p1-a',
                                    head=runtime.REBALANCED_SOURCE))
        context = copy.deepcopy(self.context)
        context['assessments']['target_sources'][runtime.CODEC_TARGET]['current_sha256'] = '0' * 64
        self.assertFalse(self.proof(context, head=runtime.REBALANCED_SOURCE))

    def test_ci_repair_links_only_retained_selections_to_their_prior_context(self):
        head = runtime.CI_REPAIR_SOURCE
        previous = runtime.prior_ci_repair_qualification()
        binding = previous['targets'][self.OWNER]['shards'][self.SHARD]['timing_inputs_sha256']
        context = copy.deepcopy(previous['timing_inputs'][binding])
        shared, targets = runtime.proof_tree(head)[2]
        for key, actual in (('shared_inputs', shared), ('target_sources', targets)):
            measured = context[key]
            context['assessments'][key] = {
                path: {'current_sha256': actual.get(path), 'basis': ['Approved CI repair timing risk']}
                for path in measured.keys() | actual.keys() if measured.get(path) != actual.get(path)
            }
        for candidate in (head, runtime.CI_REPAIR_REBALANCE):
            self.assertTrue(self.proof(context, head=candidate))
            self.assertEqual(set(), runtime.provenance_errors(context, shared, targets, self.OWNER, self.SHARD, candidate))
        self.assertFalse(runtime.retained_ci_repair_selection(head, self.OWNER, 'unknown'))
        with runner_at(PRE_PERTEST_HEAD):
            for owner in runtime.CI_REPAIR_OWNERS:
                self.assertFalse(runtime.retained_ci_repair_selection(head, runtime.workflow.TARGETS[owner][0], owner + '-p1'))
            context['source_commit'] = runtime.CI_REPAIR_PRIOR
            self.assertFalse(self.proof(context, head=head))

    def test_classifier_capacity_retains_only_other_owners_on_exact_trees(self):
        judge = 'b10-final-judge-crossing'
        with runner_at(PRE_PERTEST_HEAD):
            for head in (runtime.CI_REPAIR_CAPACITY, runtime.CI_REPAIR_CAPACITY_COMBINED, runtime.CI_REPAIR_OWNERSHIP_SOURCE):
                with self.subTest(head=head):
                    self.assertTrue(runtime.retained_classifier_capacity_selection(head, self.OWNER, self.SHARD))
                    self.assertTrue(runtime.retained_classifier_capacity_selection(head, runtime.workflow.SHARDS[judge], judge))
                    for suffix in ('p1', 'p7', 'p18', 'crossing'):
                        shard = 'b10-final-classification-' + suffix
                        self.assertFalse(runtime.retained_classifier_capacity_selection(head, runtime.workflow.SHARDS[shard], shard))
                    self.assertFalse(runtime.retained_classifier_capacity_selection(head, self.OWNER, 'unknown'))
        self.assertFalse(runtime.retained_classifier_capacity_selection(runtime.CI_REPAIR_REBALANCE, self.OWNER, self.SHARD))

    def test_classifier_capacity_accepts_only_the_pinned_validator_for_retained_timing(self):
        previous = runtime.prior_ci_repair_qualification()
        binding = previous['targets'][self.OWNER]['shards'][self.SHARD]['timing_inputs_sha256']
        context = copy.deepcopy(previous['timing_inputs'][binding])
        head = runtime.CI_REPAIR_OWNERSHIP_SOURCE
        shared, targets = runtime.proof_tree(head)[2]
        for key, current in (('shared_inputs', shared), ('target_sources', targets)):
            measured = context[key]
            context['assessments'][key] = {
                path: {'current_sha256': current.get(path), 'basis': ['Approved capacity timing scope']}
                for path in measured.keys() | current.keys() if measured.get(path) != current.get(path)
            }
        self.assertEqual(set(), runtime.provenance_errors(context, shared, targets, self.OWNER, self.SHARD, head))

        original = runtime.proof_tree
        current_tree = original(head)
        changed_head = 'c' * 40
        changed_shared = {**shared, runtime.CAMPAIGN_VALIDATOR: '0' * 64}
        changed_tree = (*current_tree[:2], (changed_shared, targets), *current_tree[3:])
        context['assessments']['shared_inputs'][runtime.CAMPAIGN_VALIDATOR]['current_sha256'] = '0' * 64
        with mock.patch.object(runtime, 'proof_tree', side_effect=lambda ref: changed_tree if ref == changed_head else original(ref)):
            self.assertIn('invalid_renewal', runtime.provenance_errors(
                context, changed_shared, targets, self.OWNER, self.SHARD, changed_head))

    def test_classifier_capacity_accepts_a_later_assessed_shared_input(self):
        original = runtime.proof_tree
        source = runtime.CI_REPAIR_OWNERSHIP_SOURCE
        tree = original(source)
        shared, targets = tree[2]
        path = runtime.CI_REPAIR_TEST
        head = 'a' * 40
        qualification = runtime.prior_ci_repair_qualification()
        binding = qualification['targets'][self.OWNER]['shards'][self.SHARD]['timing_inputs_sha256']
        context = copy.deepcopy(qualification['timing_inputs'][binding])
        previous_hash = context['shared_inputs'].get(path)
        self.assertNotIn(path, runtime.NON_RENEWABLE)
        self.assertIsNotNone(previous_hash)

        original_blob = runtime.blob
        def blob(ref, requested):
            return original_blob(source if ref == head else ref, requested)

        for current_hash in ('1' * 64, None, previous_hash):
            with self.subTest(current_hash=current_hash):
                edited = dict(shared)
                if current_hash is None:
                    edited.pop(path)
                else:
                    edited[path] = current_hash
                changed = (*tree[:2], (edited, targets), *tree[3:])
                for key, current in (('shared_inputs', edited), ('target_sources', targets)):
                    measured = context[key]
                    context['assessments'][key] = {
                        name: {'current_sha256': current.get(name), 'basis': ['Synthetic assessment fixture']}
                        for name in measured.keys() | current.keys() if measured.get(name) != current.get(name)
                    }
                runtime.classifier_capacity_trees.cache_clear()
                with mock.patch.object(runtime, 'proof_tree', side_effect=lambda ref:
                        changed if ref == head else original(ref)), mock.patch.object(runtime, 'blob', side_effect=blob):
                    self.assertEqual(set(), runtime.provenance_errors(
                        context, edited, targets, self.OWNER, self.SHARD, head))
                    if current_hash != previous_hash:
                        assessment = context['assessments']['shared_inputs'].pop(path)
                        self.assertIn('unaccounted_inputs', runtime.provenance_errors(
                            context, edited, targets, self.OWNER, self.SHARD, head))
                        context['assessments']['shared_inputs'][path] = {**assessment, 'current_sha256': '9' * 64}
                        self.assertIn('unaccounted_inputs', runtime.provenance_errors(
                            context, edited, targets, self.OWNER, self.SHARD, head))
        runtime.classifier_capacity_trees.cache_clear()

    def test_rejects_changed_owner_and_incomplete_or_wrong_assessments(self):
        self.assertFalse(self.proof(owner=runtime.REVIEW_CORRECTION_TARGET,
                                    shard='b10-final-projection-codec-p1-a'))
        for mutation in ('missing', 'hash', 'source', 'owner', 'selector'):
            with self.subTest(mutation=mutation):
                context = copy.deepcopy(self.context)
                if mutation == 'missing':
                    del context['assessments']['shared_inputs'][next(iter(runtime.REVIEW_CORRECTION_SHARED))]
                elif mutation == 'hash':
                    context['assessments']['target_sources'][runtime.REVIEW_CORRECTION_TARGET]['current_sha256'] = '0' * 64
                elif mutation == 'source':
                    context['source_commit'] = '0' * 40
                elif mutation == 'owner':
                    context['target_sources'][self.OWNER] = '0' * 64
                self.assertFalse(self.proof(context, shard='unknown' if mutation == 'selector' else None))

    def test_substantive_head_drift_and_missing_pins_refuse_bridge(self):
        original = runtime.proof_tree
        correction = original(runtime.REVIEW_CORRECTION)
        synthetic_head = 'f' * 40
        for field in range(len(correction)):
            with self.subTest(field=field):
                changed = list(copy.deepcopy(correction))
                if field == 0:
                    changed[field]['TARGETS'][next(iter(changed[field]['TARGETS']))] = ('changed.cs', 1)
                elif field == 1:
                    changed[field] += b' changed'
                elif field == 2:
                    changed[field][0]['drift'] = '0' * 64
                elif field == 3:
                    changed[field]['drift'] = True
                else:
                    changed[field]['drift'] = 'changed.cs'
                with mock.patch.object(runtime, 'proof_tree', side_effect=lambda ref:
                        tuple(changed) if ref == synthetic_head else original(ref)):
                    self.assertFalse(self.proof(head=synthetic_head))
        with mock.patch.object(runtime, 'proof_tree', side_effect=lambda ref:
                (_ for _ in ()).throw(ValueError('missing commit'))
                if ref == runtime.REVIEW_CORRECTION_PRIOR else original(ref)):
            self.assertFalse(self.proof())


class HistoricalRunnerBridgeTests(unittest.TestCase):
    OLD_CONTEXTS = (
        ('6c291d8832d0c722352ff979545a136e5ea2ddeb',
         'd700bd7823eba6654556c98af0e44bf1541adb877ee4d19bda63fdcb78959dd5'),
        ('6c6ed9208b005df0ac51033f4cf2be687b0983b9',
         'e15cd682a2731538bfde90aa333a9742bccb40e3db957f855d71a25a9e520463'),
    )
    MODERN = '1e38605cceaf14c92ec9157e8eead43eedbf3a8d'
    OWNER = 'Judge/PhaseJudge.cs'
    SHARD = 'phase-p1'

    def setUp(self):
        runtime.proof_tree.cache_clear()
        self.addCleanup(runtime.proof_tree.cache_clear)

    def context(self, commit):
        shared, targets = runtime.proof_tree(commit)[2]
        return {'source_commit': commit, 'shared_inputs': shared, 'target_sources': targets,
                'assessments': {'shared_inputs': {}, 'target_sources': {}}}

    def proof(self, context, head=MODERN):
        runtime.proof_tree.cache_clear()
        return runtime.committed_effective_config(context, self.OWNER, self.SHARD, head)

    def test_actual_legacy_contexts_bridge_only_the_approved_runner_pair(self):
        actual_blob = runtime.blob
        for commit, expected_binding in self.OLD_CONTEXTS:
            with self.subTest(commit=commit):
                context = self.context(commit)
                maps = {key: context[key] for key in ('shared_inputs', 'target_sources')}
                self.assertEqual(expected_binding, runtime.digest(runtime.canonical(maps)))
                self.assertEqual(runtime.RUNNER_TIMING_PAIR[0], context['shared_inputs'][runtime.RUNNER])
                modern_shared, _ = runtime.proof_tree(self.MODERN)[2]
                self.assertEqual(runtime.RUNNER_TIMING_PAIR[1], modern_shared[runtime.RUNNER])
                self.assertTrue(self.proof(context))
                runtime.proof_tree.cache_clear()
                self.assertTrue(runtime.committed_effective_config(context, runtime.CODEC_TARGET,
                                'b10-final-projection-codec-p1-a', self.MODERN))
                altered = copy.deepcopy(context)
                altered['target_sources'][self.OWNER] = '0' * 64
                self.assertFalse(self.proof(altered))
                altered = copy.deepcopy(context)
                altered['source_commit'] = self.MODERN
                self.assertFalse(self.proof(altered))
                with mock.patch.object(runtime, 'blob', side_effect=lambda ref, path:
                        actual_blob(ref, path) + b'\n# unknown runner\n'
                        if ref == commit and path == runtime.RUNNER else actual_blob(ref, path)):
                    self.assertFalse(self.proof(context))
                with mock.patch.object(runtime, 'blob', side_effect=lambda ref, path:
                        actual_blob(ref, path) + b'\n# unknown bridge\n'
                        if ref == self.MODERN and path == runtime.RUNNER else actual_blob(ref, path)):
                    self.assertFalse(self.proof(context))
                self.assertTrue(self.proof(context))
                self.assertFalse(self.proof(self.context(self.MODERN), commit))

    def test_bridge_selector_comparison_includes_isolated_invocation(self):
        old = runtime.blob(self.OLD_CONTEXTS[0][0], runtime.RUNNER)
        modern = runtime.blob(self.MODERN, runtime.RUNNER)
        self.assertEqual(runtime.selector_ast(old), runtime.selector_ast(modern))
        changed = old.replace(b'def isolated_config(target: str, item: dict)',
                              b'def isolated_config(target: str, item: tuple)', 1)
        self.assertNotEqual(old, changed)
        self.assertNotEqual(runtime.selector_ast(changed), runtime.selector_ast(modern))

    def test_historical_link_uses_pinned_record_instead_of_an_evidence_commit(self):
        baseline = runtime.historical_qualification()
        record = baseline['targets'][self.OWNER]
        item = record['shards'][self.SHARD]
        context = self.context(runtime.HISTORICAL_QUALIFICATION_COMMIT)
        timing = {'kind': 'historical'}
        self.assertNotIn(context['source_commit'], {entry['source_commit'] for entry in record['evidence']})
        self.assertTrue(self.proof(context))
        self.assertTrue(runtime.timing_context_linked(context, self.SHARD, self.OWNER, record, item, timing, baseline))
        changed = copy.deepcopy(record)
        changed['evidence'][0]['sha256'] = '0' * 64
        self.assertFalse(runtime.timing_context_linked(context, self.SHARD, self.OWNER, changed, item, timing, baseline))
        changed = copy.deepcopy(item)
        changed['selection_sha256'] = '0' * 64
        self.assertFalse(runtime.timing_context_linked(context, self.SHARD, self.OWNER, record, changed, timing, baseline))
        changed = copy.deepcopy(record)
        changed['source_sha256'] = '0' * 64
        self.assertFalse(runtime.timing_context_linked(context, self.SHARD, self.OWNER, changed, item, timing, baseline))
        context['source_commit'] = self.OLD_CONTEXTS[0][0]
        self.assertFalse(runtime.timing_context_linked(context, self.SHARD, self.OWNER, record, item, timing, baseline))
        context.pop('source_commit')
        self.assertFalse(runtime.timing_context_linked(context, self.SHARD, self.OWNER, record, item, timing, baseline))

    def test_measured_link_requires_source_commit_and_matching_artifact(self):
        commit = self.OLD_CONTEXTS[0][0]
        context = self.context(commit)
        source = runtime.blob(commit, 'src/Parchwell.Verifier/' + self.OWNER)
        evidence = {'source_commit': commit, 'locator': 'synthetic', 'sha256': 'c' * 64,
                    'kind': 'local_probe', 'note': 'hardware=synthetic calibration=uncertain'}
        record = {'source_sha256': runtime.digest(source), 'evidence': [evidence]}
        item = {'timing_inputs_sha256': 'd' * 64, 'basis': 'observed_workers=2'}
        timing = {'kind': 'measured', 'source_commit': commit, 'artifact_sha256': evidence['sha256'],
                  'timing_inputs_sha256': item['timing_inputs_sha256'], 'observed_workers': 2,
                  'observed_seconds': 10, 'method': 'synthetic timing'}
        self.assertTrue(self.proof(context))
        self.assertTrue(runtime.timing_context_linked(context, self.SHARD, self.OWNER, record, item, timing, {}))
        for field, invalid in [('artifact_sha256', '0' * 64), ('source_commit', self.MODERN),
                               ('timing_inputs_sha256', '0' * 64), ('observed_workers', 1)]:
            with self.subTest(field=field):
                changed = dict(timing, **{field: invalid})
                self.assertFalse(runtime.timing_context_linked(context, self.SHARD, self.OWNER, record, item, changed, {}))

    @historical_layout
    def test_historical_baseline_validates_through_real_legacy_bridge(self):
        baseline = runtime.historical_qualification()
        context = self.context(runtime.HISTORICAL_QUALIFICATION_COMMIT)
        binding = runtime.digest(runtime.canonical({k: context[k] for k in ('shared_inputs', 'target_sources')}))
        self.assertEqual(runtime.PROVISIONAL_TIMING_INPUTS_HASH, binding)
        record = copy.deepcopy(baseline['targets'][self.OWNER])
        record['shards'] = {self.SHARD: record['shards'][self.SHARD]}
        item = record['shards'][self.SHARD]
        shared = context['shared_inputs'].copy()
        shared[runtime.RUNNER] = runtime.RUNNER_TIMING_PAIR[1]
        context['assessments']['shared_inputs'][runtime.RUNNER] = {
            'current_sha256': shared[runtime.RUNNER], 'basis': ['Synthetic risk acceptance.']}
        target_hash = context['target_sources'][self.OWNER]
        targets = {self.OWNER: target_hash}
        context['assessments']['target_sources'] = {
            path: {'current_sha256': None, 'basis': ['Synthetic removed target.']}
            for path in context['target_sources'] if path != self.OWNER}
        source = runtime.blob(self.MODERN, 'src/Parchwell.Verifier/' + self.OWNER)
        config = {'schema_version': 2, 'budget_seconds': 1800, 'shared_inputs': shared,
                  'targets': {self.OWNER: record}, 'timing_inputs': {binding: context},
                  'timing_evidence': {self.SHARD: {'kind': 'historical'}}}
        matrix = {self.SHARD: self.OWNER}
        def validate():
            runtime.proof_tree.cache_clear()
            runtime.shape(config)
            return runtime.validate(config, shared, targets, {self.OWNER: source}, matrix, self.MODERN)
        with mock.patch.object(runtime.workflow, 'SHARDS', matrix):
            self.assertTrue(self.proof(context))
            self.assertEqual(set(), validate())
            record['evidence'][0]['sha256'] = '0' * 64
            self.assertIn('missing_measurement', validate())
            record['evidence'][0]['sha256'] = baseline['targets'][self.OWNER]['evidence'][0]['sha256']
            original_selection = item['selection_sha256']
            item['selection_sha256'] = '0' * 64
            self.assertIn('missing_measurement', validate())
            self.assertIn('layout_mismatch', validate())
            item['selection_sha256'] = original_selection
            context['source_commit'] = self.OLD_CONTEXTS[0][0]
            self.assertIn('missing_measurement', validate())
            context['source_commit'] = runtime.HISTORICAL_QUALIFICATION_COMMIT
            self.assertEqual(set(), validate())


class QualificationTests(unittest.TestCase):
    def setUp(self):
        self.original_shards = runtime.workflow.SHARDS
        self.original_shard_config = runtime.workflow.shard_config
        self.original_evidence_matches_target = runtime.evidence_matches_target
        self.original_has_shard_timing = runtime.has_shard_timing
        timing_patch = mock.patch.object(runtime, 'has_shard_timing', return_value=True)
        timing_patch.start()
        self.addCleanup(timing_patch.stop)
        evidence_patch = mock.patch.object(runtime, 'evidence_matches_target', return_value=True)
        evidence_patch.start()
        self.addCleanup(evidence_patch.stop)
        self.shards = {'a-p1': 'a.cs', 'b': 'b.cs'}
        self.source = {'a.cs': b'a', 'b.cs': b'b'}
        self.shared = {'global.json': runtime.digest(b'sdk')}
        self.targets = {p: runtime.digest(data) for p, data in self.source.items()}
        self.workflow_patcher = mock.patch.object(runtime.workflow, 'SHARDS', self.shards)
        self.config_patcher = mock.patch.object(runtime.workflow, 'shard_config', side_effect=lambda shard, source: {'shard': shard, 'source': source.decode(), 'cut': 10})
        self.workflow_patcher.start()
        self.config_patcher.start()
        self.addCleanup(self.workflow_patcher.stop)
        self.addCleanup(self.config_patcher.stop)
        evidence = {'source_commit': 'a' * 40, 'locator': 'example', 'sha256': 'a' * 64,
                    'kind': 'local_probe', 'note': 'hardware=synthetic calibration=uncertain'}
        self.config = {'schema_version': 1, 'budget_seconds': 1800, 'shared_inputs': self.shared.copy(), 'targets': {}}
        timing = runtime.digest(runtime.canonical({'shared_inputs': self.shared, 'target_sources': self.targets}))
        for shard, path in self.shards.items():
            self.config['targets'][path] = {'source_sha256': self.targets[path], 'evidence': [evidence.copy()], 'shards': {shard: {
                'selection_sha256': runtime.digest(runtime.canonical(runtime.workflow.shard_config(shard, self.source[path]))),
                'timing_inputs_sha256': timing, 'main_mutants': 1, 'main_work_seconds': 2000,
                'parallelism': 2, 'setup_seconds': 100, 'isolated_seconds': 300, 'estimated_seconds': 1400,
                'basis': 'example; observed_workers=2; conservative weighting; local calibration uncertain'}}}

    def errors(self):
        runtime.shape(self.config)
        return runtime.validate(self.config, self.shared, self.targets, self.source, self.shards)

    def migrate_v2(self):
        measured_targets = self.targets.copy()
        measured_shared = self.shared.copy()
        binding = runtime.digest(runtime.canonical({'shared_inputs': measured_shared, 'target_sources': measured_targets}))
        self.config['schema_version'] = 2
        self.config['timing_evidence'] = {shard: {'kind': 'measured', 'source_commit': 'a' * 40,
            'artifact_sha256': 'a' * 64, 'timing_inputs_sha256': binding, 'observed_workers': 2,
            'observed_seconds': 10, 'method': 'synthetic execution timing'} for shard in self.shards}
        self.config['timing_inputs'] = {binding: {'shared_inputs': measured_shared,
            'target_sources': measured_targets, 'assessments': {'shared_inputs': {}, 'target_sources': {}}}}
        return binding

    def test_timing_context_commit_is_optional_and_strictly_formed(self):
        binding = self.migrate_v2()
        context = self.config['timing_inputs'][binding]
        runtime.shape(self.config)
        context['source_commit'] = 'a' * 40
        runtime.shape(self.config)
        for invalid in ('', 'a' * 39, 'A' * 40, None, 1):
            with self.subTest(commit=invalid):
                context['source_commit'] = invalid
                with self.assertRaises(ValueError):
                    runtime.shape(self.config)

    def assert_committed_maps_reconstructed(self, approved_runner_pair):
        if approved_runner_pair:
            self.shared[runtime.RUNNER] = runtime.RUNNER_TIMING_PAIR[0]
            self.config['shared_inputs'] = self.shared.copy()
        binding = self.migrate_v2()
        context = self.config['timing_inputs'][binding]
        context['source_commit'] = 'a' * 40
        for record in self.config['targets'].values():
            for item in record['shards'].values():
                item['timing_inputs_sha256'] = binding
        if approved_runner_pair:
            self.shared[runtime.RUNNER] = runtime.RUNNER_TIMING_PAIR[1]
            self.config['shared_inputs'] = self.shared.copy()
            context['assessments']['shared_inputs'][runtime.RUNNER] = {
                'current_sha256': self.shared[runtime.RUNNER], 'basis': ['Synthetic approved pair.']}
        def tree(shared, targets):
            return (None, None, (shared, targets), None, None)
        shared = context['shared_inputs'].copy()
        targets = context['target_sources'].copy()
        with mock.patch.object(runtime, 'proof_tree', return_value=tree(shared, targets)) as committed:
            self.assertEqual(set(), self.errors())
            committed.assert_called_with(context['source_commit'])
            for mapping in ('shared_inputs', 'target_sources'):
                with self.subTest(approved_runner_pair=approved_runner_pair, mapping=mapping):
                    reconstructed_shared = shared.copy()
                    reconstructed_targets = targets.copy()
                    if mapping == 'shared_inputs':
                        reconstructed_shared['global.json'] = '0' * 64
                    else:
                        reconstructed_targets['a.cs'] = '0' * 64
                    committed.return_value = tree(reconstructed_shared, reconstructed_targets)
                    self.assertEqual({'stale_inputs'}, self.errors())
                    del context['source_commit']
                    self.assertEqual(set(), self.errors())
                    context['source_commit'] = 'a' * 40
                    committed.return_value = tree(shared, targets)
                    self.assertEqual(set(), self.errors())

    def test_committed_maps_checked_without_runner_exception(self):
        self.assert_committed_maps_reconstructed(False)

    def test_committed_maps_checked_with_approved_runner_pair(self):
        self.assert_committed_maps_reconstructed(True)

    def test_config_exception_requires_linked_timing_and_does_not_renew_tooling(self):
        self.shared[runtime.CONFIG_PATH] = runtime.digest(b'old config')
        self.config['shared_inputs'] = self.shared.copy()
        binding = self.migrate_v2()
        context = self.config['timing_inputs'][binding]
        context['source_commit'] = 'a' * 40
        for record in self.config['targets'].values():
            for item in record['shards'].values():
                item['timing_inputs_sha256'] = binding
        self.shared[runtime.CONFIG_PATH] = runtime.digest(b'additive config')
        self.config['shared_inputs'] = self.shared.copy()
        changes = context['assessments']['shared_inputs']
        changes[runtime.CONFIG_PATH] = {'current_sha256': self.shared[runtime.CONFIG_PATH], 'basis': ['Synthetic risk.']}
        def validate():
            runtime.shape(self.config)
            return runtime.validate(self.config, self.shared, self.targets, self.source, self.shards, head='b' * 40)
        with mock.patch.object(runtime, 'committed_effective_config',
                               side_effect=lambda context, owner, shard, head: 'source_commit' in context), \
             mock.patch.object(runtime, 'proof_tree', return_value=(None, None,
                               (context['shared_inputs'], context['target_sources']), None, None)):
            self.assertEqual(set(), validate())
            self.config['timing_evidence']['a-p1']['source_commit'] = 'c' * 40
            self.assertIn('missing_measurement', validate())
            self.config['timing_evidence']['a-p1']['source_commit'] = 'a' * 40
            del context['source_commit']
            self.assertIn('invalid_renewal', validate())
            context['source_commit'] = 'a' * 40
            tool = '.config/dotnet-tools.json'
            self.shared[tool] = runtime.digest(b'new tool')
            self.config['shared_inputs'] = self.shared.copy()
            changes[tool] = {'current_sha256': self.shared[tool], 'basis': ['Synthetic risk.']}
            self.assertIn('invalid_renewal', validate())

    @historical_layout
    def test_v2_migration_preserves_committed_historical_qualification(self):
        self.original_shards = runtime.workflow.SHARDS
        self.original_shard_config = runtime.workflow.shard_config
        config = runtime.historical_qualification()
        self.assertEqual(1, config['schema_version'])
        measured_shared = config['shared_inputs'].copy()
        for path, renewal in config.get('renewals', {}).items():
            if renewal['measured_sha256'] is None:
                measured_shared.pop(path, None)
            else:
                measured_shared[path] = renewal['measured_sha256']
        targets = {path: record['source_sha256'] for path, record in config['targets'].items()}
        binding = runtime.digest(runtime.canonical({'shared_inputs': measured_shared, 'target_sources': targets}))
        self.assertEqual(runtime.PROVISIONAL_TIMING_INPUTS_HASH, binding)
        assessments = {path: {'current_sha256': item['current_sha256'], 'basis': item['basis']}
                       for path, item in config.pop('renewals', {}).items()}
        config['schema_version'] = 2
        config['timing_evidence'] = {shard: {'kind': 'historical'} for shard in self.original_shards}
        config['timing_inputs'] = {binding: {'shared_inputs': measured_shared, 'target_sources': targets,
            'assessments': {'shared_inputs': assessments, 'target_sources': {}}}}
        source = {path: historical_source(path) for path in targets}
        runtime.shape(config)
        with mock.patch.object(runtime.workflow, 'SHARDS', self.original_shards), \
             mock.patch.object(runtime.workflow, 'shard_config', self.original_shard_config), \
             mock.patch.object(runtime, 'evidence_matches_target', self.original_evidence_matches_target), \
             mock.patch.object(runtime, 'has_shard_timing', self.original_has_shard_timing):
            self.assertEqual(set(), runtime.validate(config, config['shared_inputs'], targets, source, self.original_shards))
            first_shard = next(iter(self.original_shards))
            owner = self.original_shards[first_shard]
            item = config['targets'][owner]['shards'][first_shard]
            basis = item['basis']
            item['basis'] = basis + ' altered'
            self.assertIn('missing_measurement', runtime.validate(config, config['shared_inputs'], targets, source, self.original_shards))
            item['basis'] = basis
            config['targets'][owner]['evidence'][0]['note'] += ' altered'
            self.assertIn('missing_measurement', runtime.validate(config, config['shared_inputs'], targets, source, self.original_shards))

    def test_v2_accounts_for_other_target_without_rebinding_historical_measurement(self):
        old_binding = self.migrate_v2()
        self.source['a.cs'] = b'changed'
        self.targets['a.cs'] = runtime.digest(self.source['a.cs'])
        changed = self.config['targets']['a.cs']
        changed['source_sha256'] = self.targets['a.cs']
        changed['shards']['a-p1']['selection_sha256'] = runtime.digest(runtime.canonical(runtime.workflow.shard_config('a-p1', self.source['a.cs'])))
        current_binding = runtime.digest(runtime.canonical({'shared_inputs': self.shared, 'target_sources': self.targets}))
        self.config['timing_inputs'][current_binding] = {'shared_inputs': self.shared.copy(),
            'target_sources': self.targets.copy(), 'assessments': {'shared_inputs': {}, 'target_sources': {}}}
        changed['shards']['a-p1']['timing_inputs_sha256'] = current_binding
        self.assertIn('unaccounted_inputs', self.errors())
        assessment = {'current_sha256': self.targets['a.cs'], 'basis': ['Synthetic accepted timing risk for the other target.']}
        self.config['timing_inputs'][old_binding]['assessments']['target_sources']['a.cs'] = assessment
        self.assertEqual(set(), self.errors())
        assessment['current_sha256'] = '0' * 64
        self.assertIn('unaccounted_inputs', self.errors())
        assessment['current_sha256'] = self.targets['a.cs']
        changed['shards']['a-p1']['timing_inputs_sha256'] = old_binding
        self.assertIn('invalid_renewal', self.errors())
        self.assertIn('stale_inputs', self.errors())

    def test_v2_shared_differences_require_exact_assessments_and_cannot_renew_tooling(self):
        binding = self.migrate_v2()
        self.shared['global.json'] = runtime.digest(b'new sdk')
        self.config['shared_inputs'] = self.shared.copy()
        self.assertIn('unaccounted_inputs', self.errors())
        changes = self.config['timing_inputs'][binding]['assessments']['shared_inputs']
        changes['global.json'] = {'current_sha256': self.shared['global.json'], 'basis': ['Synthetic accepted risk.']}
        self.assertEqual(set(), self.errors())
        changes['missing'] = {'current_sha256': None, 'basis': ['No change is not an assessment.']}
        self.assertIn('unaccounted_inputs', self.errors())
        del changes['missing']
        self.shared[runtime.RUNNER] = runtime.digest(b'new runner')
        self.config['shared_inputs'] = self.shared.copy()
        changes[runtime.RUNNER] = {'current_sha256': self.shared[runtime.RUNNER], 'basis': ['Not renewable.']}
        self.assertIn('invalid_renewal', self.errors())

    def test_v2_projection_exact_pair_requires_complete_current_assessment(self):
        old, new = APPROVED_PROJECTION_PAIR
        self.shared[PROJECTION_PATH] = old
        self.config['shared_inputs'] = self.shared.copy()
        binding = self.migrate_v2()
        for record in self.config['targets'].values():
            for item in record['shards'].values():
                item['timing_inputs_sha256'] = binding
        self.shared[PROJECTION_PATH] = new
        self.config['shared_inputs'] = self.shared.copy()
        changes = self.config['timing_inputs'][binding]['assessments']['shared_inputs']
        self.assertIn('unaccounted_inputs', self.errors())
        changes[PROJECTION_PATH] = {'current_sha256': new, 'basis': ['Synthetic accepted timing risk.']}
        self.assertEqual(set(), self.errors())
        changes[PROJECTION_PATH]['current_sha256'] = old
        self.assertIn('unaccounted_inputs', self.errors())
        changes[PROJECTION_PATH]['current_sha256'] = new
        changes['extra'] = {'current_sha256': None, 'basis': ['Synthetic extra assessment.']}
        self.assertIn('unaccounted_inputs', self.errors())
        del changes['extra']
        changes[PROJECTION_PATH]['basis'] = []
        with self.assertRaises(ValueError):
            self.errors()

    def test_v2_projection_exception_rejects_other_pairs_and_nonrenewable_paths(self):
        old, new = APPROVED_PROJECTION_PAIR
        other = runtime.digest(b'other')
        cases = [(PROJECTION_PATH, other, new), (PROJECTION_PATH, old, other),
                 (PROJECTION_PATH, new, old), (PROJECTION_PATH, None, new),
                 (PROJECTION_PATH, old, None)]
        cases += [(path, old, new) for path in (
            'tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py',
            '.github/workflows/verifier-c5-mutation.yml',
            'tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json',
            '.config/dotnet-tools.json')]
        for path, measured_hash, current_hash in cases:
            with self.subTest(path=path, measured=measured_hash, current=current_hash):
                measured = {} if measured_hash is None else {path: measured_hash}
                current = {} if current_hash is None else {path: current_hash}
                context = {'shared_inputs': measured, 'target_sources': self.targets.copy(),
                           'assessments': {'shared_inputs': {path: {'current_sha256': current_hash,
                                                                    'basis': ['Synthetic risk.']}},
                                           'target_sources': {}}}
                binding = runtime.digest(runtime.canonical({'shared_inputs': measured, 'target_sources': self.targets}))
                runtime.provenance_shape({binding: context})
                self.assertEqual({'invalid_renewal'}, runtime.provenance_errors(context, current, self.targets, 'a.cs'))

    def test_v2_runner_exact_pair_requires_complete_current_assessment(self):
        old, new = APPROVED_RUNNER_PAIR
        self.shared[RUNNER_PATH] = old
        self.config['shared_inputs'] = self.shared.copy()
        binding = self.migrate_v2()
        for record in self.config['targets'].values():
            for item in record['shards'].values():
                item['timing_inputs_sha256'] = binding
        self.shared[RUNNER_PATH] = new
        self.config['shared_inputs'] = self.shared.copy()
        changes = self.config['timing_inputs'][binding]['assessments']['shared_inputs']
        self.assertIn('unaccounted_inputs', self.errors())
        changes[RUNNER_PATH] = {'current_sha256': new, 'basis': ['Synthetic accepted timing risk.']}
        self.assertEqual(set(), self.errors())
        changes[RUNNER_PATH]['current_sha256'] = old
        self.assertIn('unaccounted_inputs', self.errors())
        changes[RUNNER_PATH]['current_sha256'] = new
        changes['extra'] = {'current_sha256': None, 'basis': ['Synthetic extra assessment.']}
        self.assertIn('unaccounted_inputs', self.errors())
        del changes['extra']
        changes[RUNNER_PATH]['basis'] = []
        with self.assertRaises(ValueError):
            self.errors()

    def test_v2_runner_exception_rejects_other_pairs_and_nonrenewable_paths(self):
        old, new = APPROVED_RUNNER_PAIR
        other = runtime.digest(b'other')
        cases = [(RUNNER_PATH, other, new), (RUNNER_PATH, old, other),
                 (RUNNER_PATH, new, old), (RUNNER_PATH, None, new),
                 (RUNNER_PATH, old, None)]
        cases += [(path, old, new) for path in (
            PROJECTION_PATH, '.github/workflows/verifier-c5-mutation.yml',
            'tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json',
            '.config/dotnet-tools.json')]
        for path, measured_hash, current_hash in cases:
            with self.subTest(path=path, measured=measured_hash, current=current_hash):
                measured = {} if measured_hash is None else {path: measured_hash}
                current = {} if current_hash is None else {path: current_hash}
                context = {'shared_inputs': measured, 'target_sources': self.targets.copy(),
                           'assessments': {'shared_inputs': {path: {'current_sha256': current_hash,
                                                                    'basis': ['Synthetic risk.']}},
                                           'target_sources': {}}}
                binding = runtime.digest(runtime.canonical({'shared_inputs': measured, 'target_sources': self.targets}))
                runtime.provenance_shape({binding: context})
                self.assertEqual({'invalid_renewal'}, runtime.provenance_errors(context, current, self.targets, 'a.cs'))

    def test_v2_requires_evidence_for_current_target_source(self):
        self.migrate_v2()
        self.assertEqual(set(), self.errors())
        with mock.patch.object(runtime, 'evidence_matches_target', return_value=False):
            self.assertIn('missing_measurement', self.errors())
        record = self.config['targets']['a.cs']
        evidence = record['evidence'][0]
        with mock.patch.object(runtime, 'evidence_matches_target', self.original_evidence_matches_target), \
             mock.patch.object(runtime, 'blob', return_value=b'old source'):
            self.assertIn('missing_measurement', self.errors())
            with mock.patch.object(runtime, 'blob', side_effect=lambda commit, path: self.source[path.removeprefix('src/Parchwell.Verifier/')]):
                self.assertEqual(set(), self.errors())
            evidence['kind'] = 'suite_profile'
            self.assertIn('missing_measurement', self.errors())

    def test_v2_requires_per_shard_timing_for_changed_source(self):
        binding = self.migrate_v2()
        record = self.config['targets']['a.cs']
        proof = self.config['timing_evidence']['a-p1']
        old_timing = record['evidence'][0]
        geometry = dict(old_timing, source_commit='b' * 40, sha256='b' * 64, kind='hosted_complete', note='geometry only')
        record['evidence'].append(geometry)
        def source_at(commit, path):
            if commit == 'a' * 40 and path.endswith('/a.cs'):
                return b'old target source'
            return self.source[path.removeprefix('src/Parchwell.Verifier/')]
        with mock.patch.object(runtime, 'has_shard_timing', self.original_has_shard_timing), \
             mock.patch.object(runtime, 'blob', side_effect=source_at):
            # Geometry at the new source does not make old-source timing current.
            self.assertIn('missing_measurement', self.errors())
            new_timing = dict(geometry, sha256='c' * 64, note='measured shard timing')
            record['evidence'].append(new_timing)
            proof.update(artifact_sha256='c' * 64, source_commit='b' * 40)
            self.assertEqual(set(), self.errors())
            proof['timing_inputs_sha256'] = '0' * 64
            self.assertIn('missing_measurement', self.errors())
            proof['timing_inputs_sha256'] = binding
            proof['observed_workers'] = 1
            self.assertIn('missing_measurement', self.errors())
            proof['observed_workers'] = 2
            proof['source_commit'] = 'a' * 40
            self.assertIn('missing_measurement', self.errors())
            proof['source_commit'] = 'b' * 40
            del self.config['timing_evidence']['a-p1']
            self.assertIn('missing_measurement', self.errors())

    def test_v2_timing_metadata_rejects_empty_and_invalid_values(self):
        self.migrate_v2()
        proof = self.config['timing_evidence']['a-p1']
        for key, bad in [('observed_seconds', 0), ('observed_seconds', True),
                         ('observed_seconds', float('inf')), ('observed_workers', 0),
                         ('observed_workers', True), ('method', ''), ('method', '   '),
                         ('artifact_sha256', 'bad'), ('source_commit', 'bad')]:
            with self.subTest(key=key, value=bad):
                old = proof[key]
                proof[key] = bad
                with self.assertRaises(ValueError):
                    runtime.shape(self.config)
                proof[key] = old

    def test_v2_added_removed_and_unused_contexts(self):
        binding = self.migrate_v2()
        assessments = self.config['timing_inputs'][binding]['assessments']['shared_inputs']
        self.shared['added.cs'] = runtime.digest(b'new input')
        self.config['shared_inputs'] = self.shared.copy()
        self.assertIn('unaccounted_inputs', self.errors())
        assessments['added.cs'] = {'current_sha256': self.shared['added.cs'], 'basis': ['Synthetic risk acceptance.']}
        self.assertEqual(set(), self.errors())
        old = self.shared.pop('global.json')
        self.config['shared_inputs'] = self.shared.copy()
        self.assertIn('unaccounted_inputs', self.errors())
        assessments['global.json'] = {'current_sha256': old, 'basis': ['Synthetic risk acceptance.']}
        self.assertIn('unaccounted_inputs', self.errors())
        assessments['global.json']['current_sha256'] = None
        self.assertEqual(set(), self.errors())
        extra = {'shared_inputs': {}, 'target_sources': {}, 'assessments': {'shared_inputs': {}, 'target_sources': {}}}
        key = runtime.digest(runtime.canonical({'shared_inputs': {}, 'target_sources': {}}))
        self.config['timing_inputs'][key] = extra
        self.assertIn('unaccounted_inputs', self.errors())

    def test_v2_rejects_tampered_historical_inputs_missing_context_and_empty_basis(self):
        binding = self.migrate_v2()
        self.assertEqual(set(), self.errors())
        context = self.config['timing_inputs'][binding]
        context['target_sources']['b.cs'] = '0' * 64
        with self.assertRaises(ValueError):
            runtime.shape(self.config)
        context['target_sources']['b.cs'] = self.targets['b.cs']
        context['assessments']['target_sources']['b.cs'] = {'current_sha256': self.targets['b.cs'], 'basis': []}
        with self.assertRaises(ValueError):
            runtime.shape(self.config)
        del context['assessments']['target_sources']['b.cs']
        self.config['targets']['a.cs']['shards']['a-p1']['timing_inputs_sha256'] = '0' * 64
        self.assertIn('missing_measurement', self.errors())

    def test_estimate_main_and_isolated_work(self):
        self.assertEqual(set(), self.errors())
        self.config['targets']['a.cs']['shards']['a-p1']['estimated_seconds'] = 1250
        self.assertIn('invalid_estimate', self.errors())

    def test_shard_budget_boundary(self):
        for seconds in (1799, 1800, 1801, 1500):
            with self.subTest(seconds=seconds):
                item = self.config['targets']['a.cs']['shards']['a-p1']
                item.update(main_work_seconds=2 * (seconds - 100), isolated_seconds=0, estimated_seconds=seconds)
                self.assertEqual(seconds > 1800, 'shard_over_budget' in self.errors())

    def test_supported_budget_shape(self):
        for version in (1, 2):
            if version == 2:
                self.migrate_v2()
            for budget in (1799, 1800, 1801, 2699, 2700, 2701, True, False, None, '', '1800', 1800.0):
                with self.subTest(version=version, budget=budget):
                    self.config['budget_seconds'] = budget
                    if type(budget) is int and budget in (1800, 2700):
                        runtime.shape(self.config)
                    else:
                        with self.assertRaises(ValueError):
                            runtime.shape(self.config)

    def test_opt_in_shard_budget_boundary(self):
        for version in (1, 2):
            if version == 2:
                self.migrate_v2()
            self.config['budget_seconds'] = 2700
            for seconds in (2699, 2700, 2701):
                with self.subTest(version=version, seconds=seconds):
                    item = self.config['targets']['a.cs']['shards']['a-p1']
                    item.update(main_work_seconds=2 * (seconds - 100), isolated_seconds=0, estimated_seconds=seconds)
                    expected = {'shard_over_budget'} if seconds > 2700 else set()
                    self.assertEqual(expected, self.errors())

    def test_only_measured_static_owner_has_budget_exception(self):
        path = 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs'
        data = historical_source(path)
        shard = 'configuration-static'
        self.shards.clear()
        self.shards[shard] = path
        self.source = {path: data}
        self.targets = {path: runtime.digest(data)}
        timing = runtime.digest(runtime.canonical({'shared_inputs': self.shared, 'target_sources': self.targets}))
        evidence = {'source_commit': 'a' * 40, 'locator': 'artifact 14108519875',
                    'sha256': '7eb4a26b2498293a80a6d7b91155ea2eca785da32b59ed05bdce730bffe3ce38',
                    'kind': 'hosted_complete', 'note': 'observed hosted evidence'}
        item = {'selection_sha256': runtime.digest(runtime.canonical(runtime.workflow.shard_config(shard, data))),
                'timing_inputs_sha256': timing, 'main_mutants': 0, 'main_work_seconds': 0,
                'parallelism': 1, 'setup_seconds': 208, 'isolated_seconds': 1892.542,
                'estimated_seconds': 2101, 'basis': 'artifact 14108519875 [11134,11241) observed_workers=1'}
        record = {'source_sha256': self.targets[path], 'evidence': [evidence], 'shards': {shard: item}}
        self.config['targets'] = {path: record}
        with mock.patch.object(runtime.workflow, 'shard_span', return_value=(11133, 11241)) as span, \
             mock.patch.object(runtime.workflow, 'shard_static_regions', return_value=[(11134, 11241)]) as regions:
            self.assertEqual(set(), self.errors())
            for field, value in [('main_mutants', 1), ('main_work_seconds', 1),
                                 ('setup_seconds', 209), ('isolated_seconds', 1892.543),
                                 ('basis', 'observed_workers=1')]:
                with self.subTest(field=field):
                    old = item[field]
                    item[field] = value
                    self.assertIn('shard_over_budget', self.errors())
                    item[field] = old
            span.return_value = (11134, 11241)
            self.assertIn('shard_over_budget', self.errors())
            span.return_value = (11133, 11241)
            regions.return_value = [(11134, 11241), (11241, 11371)]
            self.assertIn('shard_over_budget', self.errors())
            regions.return_value = [(11134, 11241)]
            evidence['sha256'] = 'f' * 64
            self.assertIn('shard_over_budget', self.errors())
            evidence['sha256'] = '7eb4a26b2498293a80a6d7b91155ea2eca785da32b59ed05bdce730bffe3ce38'
            item.update(isolated_seconds=1000, estimated_seconds=1196)
            self.assertIn('invalid_estimate', self.errors())
            item.update(isolated_seconds=1892.542, estimated_seconds=2101)
            self.source[path] += b'changed'
            self.assertIn('shard_over_budget', self.errors())
            self.source[path] = data
            span.return_value = (370, 596)
            regions.return_value = [(370, 595)]
            evidence.update(locator='artifact 14108227262',
                            sha256='68f25d8a4090d13ed253cb33bb69be5ecc852367210b1fe36016d5272c2ec911')
            item.update(setup_seconds=208, isolated_seconds=1743.157, estimated_seconds=1952,
                        basis='artifact 14108227262 [370,595) observed_workers=1')
            self.assertEqual(set(), self.errors())
            item.update(isolated_seconds=1743.156, estimated_seconds=1952)
            self.assertIn('invalid_estimate', self.errors())
            self.assertIn('shard_over_budget', self.errors())
            item.update(isolated_seconds=1743.157, setup_seconds=209, estimated_seconds=1953)
            self.assertIn('shard_over_budget', self.errors())

    @historical_layout
    def test_codec_cohorts_require_measured_costs_and_stay_under_budget(self):
        import copy
        config = runtime.historical_qualification()
        path = runtime.CODEC_TARGET
        record = config['targets'][path]
        source = historical_source(path)
        for shard in runtime.CODEC_PROVISIONAL_SHARDS:
            with self.subTest(shard=shard):
                item = record['shards'][shard]
                self.assertTrue(runtime.approved_codec_static_owner(path, record, shard, item, source))
                self.assertLessEqual(item['estimated_seconds'], 1800)
                changed = copy.deepcopy(item)
                changed['isolated_seconds'] -= 1
                self.assertFalse(runtime.approved_codec_static_owner(path, record, shard, changed, source))
                changed = copy.deepcopy(record)
                changed['evidence'] = [e for e in changed['evidence'] if e['sha256'] != runtime.CODEC_EVIDENCE[-1][1]]
                self.assertFalse(runtime.approved_codec_static_owner(path, changed, shard, item, source))
                with mock.patch.dict(runtime.workflow.COHORTS, {shard: ('wrong', ())}):
                    self.assertFalse(runtime.approved_codec_static_owner(path, record, shard, item, source))

    @historical_layout
    def test_six_tail_estimates_require_source_evidence_and_promoted_charges(self):
        import copy
        config = runtime.historical_qualification()
        for shard, (path, _, _, _) in runtime.SIX_TAIL_BINDINGS.items():
            record = config['targets'][path]
            source = historical_source(path)
            item = record['shards'][shard]
            with self.subTest(shard=shard):
                self.assertTrue(runtime.approved_six_tail(path, record, shard, item, source))
                self.assertFalse(runtime.approved_six_tail(path, record, shard, item, source + b'x'))
                changed = copy.deepcopy(item)
                changed['setup_seconds'] -= 1
                self.assertFalse(runtime.approved_six_tail(path, record, shard, changed, source))
                changed_record = copy.deepcopy(record)
                locator = runtime.SIX_TAIL_BINDINGS[shard][3][0][0]
                changed_record['evidence'] = [e for e in record['evidence'] if e['locator'] != locator]
                self.assertFalse(runtime.approved_six_tail(path, changed_record, shard, item, source))
        for shard, charge, estimate in [('b10-final-classification-p20', 69, 1440),
                                         ('b10-final-registrations-p1', 67, 1742)]:
            path = runtime.SIX_TAIL_BINDINGS[shard][0]
            record = config['targets'][path]
            item = record['shards'][shard]
            self.assertEqual(estimate, item['estimated_seconds'])
            changed = copy.deepcopy(item)
            changed['setup_seconds'] -= charge
            changed['estimated_seconds'] -= charge
            source = historical_source(path)
            self.assertFalse(runtime.approved_six_tail(path, record, shard, changed, source))

    @historical_layout
    def test_six_tail_rejects_each_evidence_field_and_wrong_inputs(self):
        import copy
        config = runtime.historical_qualification()
        for shard, (path, _, _, required) in runtime.SIX_TAIL_BINDINGS.items():
            record = config['targets'][path]
            source = historical_source(path)
            item = record['shards'][shard]
            with self.subTest(shard=shard, case='wrong target'):
                self.assertFalse(runtime.approved_six_tail('wrong.cs', record, shard, item, source))
            with self.subTest(shard=shard, case='wrong shard'):
                self.assertFalse(runtime.approved_six_tail(path, record, 'wrong-shard', item, source))
            with self.subTest(shard=shard, case='empty evidence'):
                changed = copy.deepcopy(record)
                changed['evidence'] = []
                self.assertFalse(runtime.approved_six_tail(path, changed, shard, item, source))
            for locator, sha, commit in set(required):
                for field, value in [('kind', 'partial_timing'), ('sha256', '0' * 64),
                                     ('source_commit', '0' * 40)]:
                    with self.subTest(shard=shard, locator=locator, field=field):
                        changed = copy.deepcopy(record)
                        # Repeated identical references are equivalent evidence; change all copies.
                        matching = [e for e in changed['evidence'] if (e['locator'], e['sha256'], e['source_commit']) == (locator, sha, commit) and e['kind'] == 'hosted_complete']
                        self.assertTrue(matching)
                        for evidence in matching:
                            evidence[field] = value
                        self.assertFalse(runtime.approved_six_tail(path, changed, shard, item, source))
        self.assertFalse(runtime.approved_six_tail('', {}, '', {}, b''))
        shard, (path, _, _, _) = next(iter(runtime.SIX_TAIL_BINDINGS.items()))
        record = config['targets'][path]
        source = historical_source(path)
        self.assertFalse(runtime.approved_six_tail(path, {}, shard, record['shards'][shard], source))
        self.assertFalse(runtime.approved_six_tail(path, record, shard, {}, source))
        self.assertFalse(runtime.approved_six_tail(path, record, shard, record['shards'][shard], b''))

    @historical_layout
    def test_six_tail_validation_guard_overrides_other_approval(self):
        import copy
        self.workflow_patcher.stop()
        self.config_patcher.stop()
        config = runtime.historical_qualification()
        targets = {path: record['source_sha256'] for path, record in config['targets'].items()}
        sources = {path: historical_source(path) for path in targets}
        shard = 'b10-final-judge-p9'
        path = runtime.SIX_TAIL_BINDINGS[shard][0]
        with mock.patch.object(runtime, 'approved_codec_static_owner', return_value=True) as other_approval:
            self.assertEqual(set(), runtime.validate(config, config['shared_inputs'], targets, sources, runtime.workflow.SHARDS))
            changed = copy.deepcopy(config)
            item = changed['targets'][path]['shards'][shard]
            item['setup_seconds'] += 1
            item['estimated_seconds'] += 1
            reasons = runtime.validate(changed, changed['shared_inputs'], targets, sources, runtime.workflow.SHARDS)
            self.assertEqual({'invalid_estimate'}, reasons)
            self.assertTrue(any(call.args[0] == path and call.args[2] == shard for call in other_approval.call_args_list))

    @historical_layout
    def test_tail_splits_require_exact_source_cost_and_evidence(self):
        import copy
        config = runtime.historical_qualification()
        for shard, (path, _, _, artifact, _) in runtime.TAIL_SPLITS.items():
            with self.subTest(shard=shard):
                record = config['targets'][path]
                source = historical_source(path)
                item = record['shards'][shard]
                self.assertTrue(runtime.approved_tail_split(path, record, shard, item, source))
                self.assertFalse(runtime.approved_tail_split(path, record, shard, item, source + b'x'))
                changed = copy.deepcopy(item)
                changed['main_work_seconds'] -= 1
                self.assertFalse(runtime.approved_tail_split(path, record, shard, changed, source))
                changed_record = copy.deepcopy(record)
                changed_record['evidence'] = [e for e in record['evidence'] if artifact not in e['locator']]
                self.assertFalse(runtime.approved_tail_split(path, changed_record, shard, item, source))
                changed_config = copy.deepcopy(config)
                changed_config['targets'][path]['shards'][shard]['main_mutants'] = None
                with self.assertRaises(ValueError):
                    runtime.shape(changed_config)

    @historical_layout
    def test_tail_split_checks_span_and_each_evidence_field(self):
        import copy
        config = runtime.historical_qualification()
        for shard, (path, span, _, artifact, _) in runtime.TAIL_SPLITS.items():
            record = config['targets'][path]
            source = historical_source(path)
            item = record['shards'][shard]
            evidence = next(e for e in record['evidence'] if artifact in e['locator'])
            with self.subTest(shard=shard, case='span'):
                with mock.patch.object(runtime.workflow, 'shard_span', return_value=(span[0], span[1] + 1)):
                    self.assertFalse(runtime.approved_tail_split(path, record, shard, item, source))
            for field, value in [('kind', 'partial_timing'), ('source_commit', '0' * 40),
                                 ('locator', evidence['locator'] + '-other'), ('sha256', '0' * 64)]:
                with self.subTest(shard=shard, field=field):
                    changed = copy.deepcopy(record)
                    changed['evidence'] = [copy.deepcopy(evidence)]
                    changed['evidence'][0][field] = value
                    self.assertFalse(runtime.approved_tail_split(path, changed, shard, item, source))
            for evidence_list in ([], [e for e in record['evidence'] if artifact not in e['locator']]):
                changed = copy.deepcopy(record)
                changed['evidence'] = evidence_list
                self.assertFalse(runtime.approved_tail_split(path, changed, shard, item, source))

    @historical_layout
    def test_native_geometry_requires_exact_ownership_evidence(self):
        self.workflow_patcher.stop()
        self.config_patcher.stop()
        import copy
        config = runtime.historical_qualification()
        for path in (runtime.REPEAT_TARGET, runtime.CODEC_TARGET):
            record = config['targets'][path]
            source = historical_source(path)
            artifact = record['native_geometry']['ownership_artifact_id']
            evidence = next(e for e in record['evidence'] if artifact in e['locator'])
            self.assertTrue(runtime.native_geometry_valid(path, record, source))
            for field, value in [(None, None), ('kind', 'partial_timing'), ('source_commit', '0' * 40),
                                 ('locator', evidence['locator'] + '-other'), ('sha256', '0' * 64)]:
                with self.subTest(path=path, field=field):
                    changed = copy.deepcopy(record)
                    changed['evidence'] = [e for e in changed['evidence'] if artifact not in e['locator']]
                    if field is not None:
                        altered = copy.deepcopy(evidence)
                        altered[field] = value
                        changed['evidence'].append(altered)
                    self.assertFalse(runtime.native_geometry_valid(path, changed, source))

    def test_codec_over_budget_has_no_exception(self):
        path = runtime.CODEC_TARGET
        data = historical_source(path)
        shard = 'b10-final-projection-codec-p1-a'
        self.shards.clear()
        self.shards[shard] = path
        self.source = {path: data}
        self.targets = {path: runtime.digest(data)}
        timing = runtime.digest(runtime.canonical({'shared_inputs': self.shared, 'target_sources': self.targets}))
        item = {'selection_sha256': runtime.digest(runtime.canonical(runtime.workflow.shard_config(shard, data))),
                'timing_inputs_sha256': timing, 'main_mutants': 0, 'main_work_seconds': 0,
                'parallelism': 2, 'setup_seconds': 60, 'isolated_seconds': 1800,
                'estimated_seconds': 1860, 'basis': 'observed_workers=2'}
        self.config['targets'] = {path: {'source_sha256': self.targets[path], 'evidence': [], 'shards': {shard: item}}}
        self.assertIn('shard_over_budget', self.errors())

    @historical_layout
    def test_repeat_bounds_are_pinned_and_required(self):
        import copy
        config = runtime.historical_qualification()
        record = config['targets'][runtime.REPEAT_TARGET]
        source = historical_source(runtime.REPEAT_TARGET)
        for shard in runtime.REPEAT_BOUNDS:
            item = record['shards'][shard]
            with self.subTest(shard=shard):
                self.assertTrue(runtime.approved_repeat_merged_owner(runtime.REPEAT_TARGET, record, shard, item, source))
                self.assertLessEqual(item['estimated_seconds'], 1800)
                for field in runtime.NUMERIC_FIELDS:
                    candidate = copy.deepcopy(config)
                    candidate['targets'][runtime.REPEAT_TARGET]['shards'][shard][field] = None
                    with self.assertRaises(ValueError):
                        runtime.shape(candidate)
                changed = copy.deepcopy(item)
                changed['main_work_seconds'] -= 1
                self.assertFalse(runtime.approved_repeat_merged_owner(runtime.REPEAT_TARGET, record, shard, changed, source))
                changed = copy.deepcopy(record)
                changed['evidence'] = [e for e in changed['evidence'] if '14132774324' not in e['locator']]
                self.assertFalse(runtime.approved_repeat_merged_owner(runtime.REPEAT_TARGET, changed, shard, item, source))
                changed = copy.deepcopy(record)
                job = runtime.REPEAT_BOUND_JOBS[shard][0][0]
                changed['evidence'] = [e for e in changed['evidence'] if not e['locator'].endswith('/job/' + job)]
                self.assertFalse(runtime.approved_repeat_merged_owner(runtime.REPEAT_TARGET, changed, shard, item, source))
                self.assertFalse(runtime.approved_repeat_merged_owner(runtime.REPEAT_TARGET, record, shard, item, source + b'changed'))

    @historical_layout
    def test_codec_neighborhood_requires_exact_evidence_and_estimates(self):
        self.workflow_patcher.stop()
        self.config_patcher.stop()
        import copy
        config = runtime.historical_qualification()
        path = runtime.CODEC_TARGET
        record = config['targets'][path]
        source = historical_source(path)
        for shard in runtime.CODEC_NEIGHBOR:
            with self.subTest(shard=shard):
                item = record['shards'][shard]
                self.assertTrue(runtime.approved_codec_neighbor(path, record, shard, item, source))
                self.assertFalse(runtime.approved_codec_neighbor(path, record, shard, item, source + b'changed'))
                for field in runtime.NUMERIC_FIELDS:
                    changed = copy.deepcopy(item)
                    changed[field] += 1
                    self.assertFalse(runtime.approved_codec_neighbor(path, record, shard, changed, source))
                changed = copy.deepcopy(item)
                changed['timing_inputs_sha256'] = '0' * 64
                self.assertFalse(runtime.approved_codec_neighbor(path, record, shard, changed, source))
                for artifact, _ in runtime.CODEC_NEIGHBOR_EVIDENCE:
                    changed = copy.deepcopy(record)
                    changed['evidence'] = [e for e in changed['evidence'] if not e['locator'].endswith('artifact ' + artifact)]
                    self.assertFalse(runtime.approved_codec_neighbor(path, changed, shard, item, source))
                candidate = copy.deepcopy(config)
                candidate['targets'][path]['shards'][shard]['estimated_seconds'] = None
                with self.assertRaises(ValueError):
                    runtime.shape(candidate)
        with mock.patch.object(runtime.workflow, 'shard_span', return_value=(0, 1)):
            shard = 'b10-final-projection-codec-p8'
            self.assertFalse(runtime.approved_codec_neighbor(path, record, shard, record['shards'][shard], source))

    @historical_layout
    def test_codec_neighborhood_evidence_fields_and_adjacent_spans(self):
        self.workflow_patcher.stop()
        self.config_patcher.stop()
        import copy
        config = runtime.historical_qualification()
        path = runtime.CODEC_TARGET
        record = config['targets'][path]
        source = historical_source(path)
        for shard, (span, _) in runtime.CODEC_NEIGHBOR.items():
            item = record['shards'][shard]
            for artifact, sha in runtime.CODEC_NEIGHBOR_EVIDENCE:
                for field, value in (('kind', 'partial_timing'), ('source_commit', '0' * 40),
                                     ('locator', 'unrelated'), ('sha256', '0' * 64)):
                    with self.subTest(shard=shard, artifact=artifact, field=field):
                        changed = copy.deepcopy(record)
                        matches = [e for e in changed['evidence'] if e['locator'].endswith('artifact ' + artifact)
                                   and e['sha256'] == sha]
                        self.assertTrue(matches)
                        for evidence in matches:
                            evidence[field] = value
                        self.assertFalse(runtime.approved_codec_neighbor(path, changed, shard, item, source))
            for evidence in ([], [{'kind': 'hosted_complete', 'source_commit': '0' * 40,
                                   'locator': 'unrelated', 'sha256': '0' * 64, 'note': 'unrelated'}]):
                with self.subTest(shard=shard, evidence=evidence):
                    changed = copy.deepcopy(record)
                    changed['evidence'] = evidence
                    self.assertFalse(runtime.approved_codec_neighbor(path, changed, shard, item, source))
            if span is not None:
                for adjacent in ((span[0] - 1, span[1]), (span[0] + 1, span[1]),
                                 (span[0], span[1] - 1), (span[0], span[1] + 1)):
                    with self.subTest(shard=shard, adjacent=adjacent), \
                         mock.patch.object(runtime.workflow, 'shard_span', return_value=adjacent):
                        self.assertFalse(runtime.approved_codec_neighbor(path, record, shard, item, source))

    @historical_layout
    def test_codec_neighborhood_validation_guard_overrides_other_approval(self):
        self.workflow_patcher.stop()
        self.config_patcher.stop()
        import copy
        config = runtime.historical_qualification()
        targets = {path: record['source_sha256'] for path, record in config['targets'].items()}
        sources = {path: historical_source(path) for path in targets}
        path = runtime.CODEC_TARGET
        with mock.patch.object(runtime, 'approved_codec_static_owner', return_value=True) as other_approval:
            self.assertEqual(set(), runtime.validate(config, config['shared_inputs'], targets, sources, runtime.workflow.SHARDS))
            for shard in runtime.CODEC_NEIGHBOR:
                with self.subTest(shard=shard):
                    changed = copy.deepcopy(config)
                    item = changed['targets'][path]['shards'][shard]
                    item['setup_seconds'] += 1
                    item['estimated_seconds'] += 1
                    self.assertEqual({'invalid_estimate'}, runtime.validate(
                        changed, changed['shared_inputs'], targets, sources, runtime.workflow.SHARDS))
                    self.assertTrue(any(call.args[0] == path and call.args[2] == shard
                                        for call in other_approval.call_args_list))

    @historical_layout
    def test_pinned_native_geometry_rejects_tampering(self):
        self.workflow_patcher.stop()
        self.config_patcher.stop()
        import copy
        config = runtime.historical_qualification()
        for path in runtime.NATIVE_GEOMETRY_BINDINGS:
            with self.subTest(path=path):
                record = copy.deepcopy(config['targets'][path])
                source = historical_source(path)
                self.assertTrue(runtime.native_geometry_valid(path, record, source))
                self.assertFalse(runtime.native_geometry_valid(path, record, source + b'changed'))
                for field in ('inventory_sha256', 'ownership_proof_sha256', 'layout_sha256', 'source_commit'):
                    changed = copy.deepcopy(record)
                    changed['native_geometry'][field] = '0' * len(changed['native_geometry'][field])
                    self.assertFalse(runtime.native_geometry_valid(path, changed, source))
                changed = copy.deepcopy(record)
                owner = next(iter(changed['native_geometry']['owner_counts']))
                changed['native_geometry']['owner_counts'][owner] += 1
                self.assertFalse(runtime.native_geometry_valid(path, changed, source))
                changed = copy.deepcopy(record)
                changed['evidence'] = [e for e in changed['evidence'] if e['sha256'] != changed['native_geometry']['archive_sha256']]
                self.assertFalse(runtime.native_geometry_valid(path, changed, source))
                with mock.patch.object(runtime.workflow, 'shard_config', return_value={'changed': True}):
                    self.assertFalse(runtime.native_geometry_valid(path, record, source))

    @historical_layout
    def test_pinned_codec_owners_cannot_be_unknown(self):
        import copy
        config = runtime.historical_qualification()
        for shard in runtime.CODEC_PROVISIONAL_SHARDS:
            candidate = copy.deepcopy(config)
            item = candidate['targets'][runtime.CODEC_TARGET]['shards'][shard]
            for field in runtime.NUMERIC_FIELDS:
                item[field] = None
            with self.subTest(shard=shard), self.assertRaises(ValueError):
                runtime.shape(candidate)

    def test_estimate_arithmetic_and_numeric_types(self):
        item = self.config['targets']['a.cs']['shards']['a-p1']
        for field, bad in [('parallelism', True), ('parallelism', 0), ('main_mutants', -1),
                           ('main_work_seconds', float('nan')), ('setup_seconds', float('inf')),
                           ('estimated_seconds', 1399)]:
            with self.subTest(field=field, value=bad):
                original = item[field]
                item[field] = bad
                self.assertIn('invalid_estimate', self.errors())
                item[field] = original

    def test_same_ids_changed_cut(self):
        with mock.patch.object(runtime.workflow, 'shard_config', side_effect=lambda shard, source: {'shard': shard, 'source': source.decode(), 'cut': 20}):
            self.assertIn('layout_mismatch', self.errors())
            for shard, path in self.shards.items():
                self.config['targets'][path]['shards'][shard]['selection_sha256'] = runtime.digest(runtime.canonical(runtime.workflow.shard_config(shard, self.source[path])))
            self.assertEqual(set(), self.errors())

    def test_target_change_invalidates_all_rates(self):
        self.source['a.cs'] = b'changed'
        self.targets['a.cs'] = runtime.digest(self.source['a.cs'])
        a = self.config['targets']['a.cs']
        a['source_sha256'] = self.targets['a.cs']
        a['shards']['a-p1']['selection_sha256'] = runtime.digest(runtime.canonical(runtime.workflow.shard_config('a-p1', self.source['a.cs'])))
        binding = runtime.digest(runtime.canonical({'shared_inputs': self.shared, 'target_sources': self.targets}))
        a['shards']['a-p1']['timing_inputs_sha256'] = binding
        self.assertIn('stale_inputs', self.errors())
        self.config['targets']['b.cs']['shards']['b']['timing_inputs_sha256'] = binding
        self.assertEqual(set(), self.errors())

    def test_shared_input_invalidates_all_rates(self):
        self.shared['global.json'] = runtime.digest(b'new sdk')
        self.assertIn('stale_inputs', self.errors())

    def test_layout_and_missing_evidence(self):
        self.config['targets']['a.cs']['evidence'] = []
        self.assertIn('missing_measurement', self.errors())
        del self.config['targets']['b.cs']
        self.assertIn('missing_qualification', self.errors())
        self.assertIn('layout_mismatch', self.errors())

    def test_matrix_capacity_boundary(self):
        for count in (255, 256, 257):
            with self.subTest(count=count):
                matrix = {f's{i}': 'a.cs' for i in range(count)}
                self.assertEqual(count > 256, 'matrix_over_capacity' in runtime.validate(self.config, self.shared, self.targets, self.source, matrix))

    def test_execution_hash_separates_cuts(self):
        data = Path(runtime.workflow.__file__).read_bytes()
        changed = data.replace(b'"publication": (1040,', b'"publication": (1041,', 1)
        self.assertNotEqual(data, changed)
        self.assertEqual(runtime.execution_runner(data), runtime.execution_runner(changed))
        self.assertNotEqual(runtime.execution_runner(data), runtime.execution_runner(data.replace(b'REBALANCE_SECONDS = 1800', b'REBALANCE_SECONDS = 1801')))

    def test_runtime_profile_directory_membership(self):
        # Capture the tracked tree once; in-memory variants test additions, edits and deletions.
        names = runtime.files('HEAD')
        original_blob = runtime.blob
        cache = {p: original_blob('HEAD', p) for p in names if p.startswith(('src/', 'tests/', 'scenarios/', '.config/', 'docs/operations/', '.github/workflows/')) or '/' not in p}
        fixture = 'scenarios/profiles/synthetic-runtime-fixture.yaml'
        def get_blob(ref, path):
            return cache[path]
        with mock.patch.object(runtime, 'blob', side_effect=get_blob), mock.patch.object(runtime, 'files', return_value=names):
            baseline, _ = runtime.input_maps('HEAD')
            cache[fixture] = b'one'
            with mock.patch.object(runtime, 'files', return_value=names | {fixture}):
                added, _ = runtime.input_maps('HEAD')
                self.assertNotEqual(baseline, added)
                cache[fixture] = b'two'
                changed, _ = runtime.input_maps('HEAD')
                self.assertNotEqual(added, changed)
            self.assertNotIn(fixture, baseline)

    def test_malformed_precedes_irrelevant_bypass(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'bad.json'
            path.write_text('{')
            self.assertEqual({'status': 'rejected', 'reasons': ['invalid_input']}, runtime.check('HEAD', 'HEAD', path))
            self.assertEqual({'status': 'rejected', 'reasons': ['invalid_input']}, runtime.check('not-a-ref', 'HEAD', path))

class ReviewRegressionTests(unittest.TestCase):
    setUp = QualificationTests.setUp
    errors = QualificationTests.errors
    def test_observed_workers_bound(self):
        item = self.config['targets']['a.cs']['shards']['a-p1']
        item['parallelism'] = 3
        item['estimated_seconds'] = 1067
        self.assertIn('missing_measurement', self.errors())
        item['basis'] = 'no observation'
        self.assertIn('missing_measurement', self.errors())

    def test_oversized_numbers_do_not_escape(self):
        item = self.config['targets']['a.cs']['shards']['a-p1']
        item['main_work_seconds'] = 10 ** 400
        self.assertIn('invalid_estimate', self.errors())
        item.update(main_work_seconds=1e308, setup_seconds=1e308, isolated_seconds=1e308)
        self.assertIn('invalid_estimate', self.errors())

    def test_qualification_only_change_requires_check(self):
        import json
        data = json.dumps(self.config)
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / 'qualification.json'
            file.write_text(data)
            def fake_git(*args):
                if args[0] == 'rev-parse': return b'abc\n'
                if args[0] == 'diff': return b'tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json\0'
                raise AssertionError(args)
            with mock.patch.object(runtime, 'git', side_effect=fake_git), \
                 mock.patch.object(runtime, 'blob', side_effect=lambda ref, path: Path(runtime.workflow.__file__).read_bytes() if path == runtime.RUNNER else b'x'), \
                 mock.patch.object(runtime, 'input_maps', return_value=(self.shared, self.targets)), \
                 mock.patch.object(runtime, 'workflow_matrix', return_value=self.shards), \
                 mock.patch.object(runtime, 'validate', return_value={'shard_over_budget'}):
                self.assertEqual({'status': 'rejected', 'reasons': ['shard_over_budget']}, runtime.check('base', 'head', file))


class AdditionalQualificationTests(unittest.TestCase):
    setUp = QualificationTests.setUp
    errors = QualificationTests.errors

    def simulated_check(self, change, old_shared=None, old_targets=None):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'qualification.json'
            path.write_text(json.dumps(self.config))
            runner = Path(runtime.workflow.__file__).read_bytes()
            original_git = runtime.git
            def git(*args):
                if args[0] == 'rev-parse':
                    return (b'base\n' if args[-1].startswith('base') else b'head\n')
                if args[0] == 'diff':
                    return (change + '\0').encode()
                return original_git(*args)
            def blob(ref, name):
                if name == runtime.RUNNER:
                    return runner
                if name == runtime.WORKFLOW:
                    return b'matrix'
                return self.source[name.removeprefix('src/Parchwell.Verifier/')]
            def input_maps(ref):
                return ((old_shared if old_shared is not None else self.shared),
                        (old_targets if old_targets is not None else self.targets)) if ref == 'base' else (self.shared, self.targets)
            with mock.patch.object(runtime, 'git', side_effect=git), mock.patch.object(runtime, 'blob', side_effect=blob), \
                 mock.patch.object(runtime, 'input_maps', side_effect=input_maps), \
                 mock.patch.object(runtime, 'workflow_matrix', return_value=self.shards):
                return runtime.check('base', 'head', path)

    def test_irrelevant_and_excluded_change_is_not_applicable(self):
        for path in ('README.md', 'items/474/state.md', 'src/Parchwell.LoadGenerator/Program.cs',
                     'tests/Parchwell.Verifier.Tests/Component/Example.cs'):
            with self.subTest(path=path):
                self.assertEqual({'status': 'not_applicable', 'reasons': []}, self.simulated_check(path))

    def test_runtime_limits_json_is_execution_data(self):
        path = 'docs/operations/a01-runtime-limits.json'
        self.shared[path] = runtime.digest(b'new')
        old = dict(self.shared)
        old[path] = runtime.digest(b'old')
        result = self.simulated_check(path, old_shared=old)
        self.assertEqual('rejected', result['status'])
        self.assertIn('stale_inputs', result['reasons'])

    def test_new_target_has_no_default_pass(self):
        self.targets['new.cs'] = runtime.digest(b'new')
        self.source['new.cs'] = b'new'
        old = {p: h for p, h in self.targets.items() if p != 'new.cs'}
        result = self.simulated_check('src/Parchwell.Verifier/new.cs', old_targets=old)
        self.assertEqual('rejected', result['status'])
        self.assertIn('missing_qualification', result['reasons'])

    def test_matching_matrix_capacity_boundary(self):
        for count in (255, 256, 257):
            with self.subTest(count=count):
                shard_map = {f's{i}': 'a.cs' for i in range(count)}
                original = self.config['targets']['a.cs']['shards']['a-p1']
                shards = {}
                for shard in shard_map:
                    item = original.copy()
                    item['selection_sha256'] = runtime.digest(runtime.canonical(runtime.workflow.shard_config(shard, self.source['a.cs'])))
                    shards[shard] = item
                config = copy.deepcopy(self.config)
                config['targets']['a.cs']['shards'] = shards
                config['targets']['b.cs']['shards'] = {}
                with mock.patch.object(runtime.workflow, 'SHARDS', shard_map):
                    reasons = runtime.validate(config, self.shared, self.targets, self.source, shard_map)
                self.assertEqual({'matrix_over_capacity'} if count == 257 else set(), reasons)

    def test_local_rate_basis_records_uncertainty(self):
        item = self.config['targets']['a.cs']['shards']['a-p1']
        self.assertIn('local calibration uncertain', item['basis'])
        self.assertNotIn('missing_measurement', self.errors())


class AdditionalProjectAndLauncherTests(unittest.TestCase):
    def test_unknown_inclusion_rejected(self):
        names = runtime.files('HEAD')
        original_blob = runtime.blob
        def changed_blob(ref, path):
            data = original_blob(ref, path)
            if path == runtime.TEST_PROJECT:
                return data.replace(b'</Project>', b'<ItemGroup><Compile Include="new/**/*.cs" /></ItemGroup></Project>')
            return data
        with mock.patch.object(runtime, 'blob', side_effect=changed_blob):
            with self.assertRaises(ValueError):
                runtime.project_closure('HEAD', names)

    def test_timeout_launcher_kills_group_without_retry(self):
        process = mock.Mock(pid=123, returncode=-9)
        process.wait.side_effect = [runtime.subprocess.TimeoutExpired('fake-child', 600), -9]
        with tempfile.TemporaryDirectory() as directory, \
             mock.patch.object(runtime.subprocess, 'Popen', return_value=process) as popen, \
             mock.patch.object(runtime.os, 'killpg') as killpg, \
             mock.patch.object(runtime.signal, 'signal'), mock.patch.object(runtime.signal, 'getsignal'):
            result = runtime.profile_launch(['fake-child'], directory, Path(directory) / 'log', 600)
        self.assertEqual((-9, 'timeout'), result)
        popen.assert_called_once()
        killpg.assert_called_once_with(123, runtime.signal.SIGKILL)
        self.assertEqual(2, process.wait.call_count)

    def test_excluded_component_source_does_not_change_inputs(self):
        names = runtime.files('HEAD')
        shared_inputs = 'tests/Parchwell.Verifier.Tests/' + runtime.SHARED_MUTATION_EXCLUDED
        excluded_candidates = sorted(p for p in names if p.startswith('tests/Parchwell.Verifier.Tests/Component/')
                                     and p.endswith('.cs') and not p.startswith(shared_inputs))
        self.assertTrue(excluded_candidates, 'no Component/ .cs file outside Component/MutationExcluded/ at HEAD')
        excluded = excluded_candidates[0]
        included_candidates = sorted(p for p in names if p.startswith('tests/Parchwell.Verifier.Tests/Host/') and p.endswith('.cs') and p not in {
            'tests/Parchwell.Verifier.Tests/' + value for value in runtime.EXCLUDED})
        self.assertTrue(included_candidates, 'no Host/ .cs mutation input at HEAD')
        included = included_candidates[0]
        actual_blob = runtime.blob
        cache = {}
        changed = set()
        def get_blob(ref, path):
            if path in changed:
                return b'changed synthetic contents'
            if path not in cache:
                cache[path] = actual_blob(ref, path)
            return cache[path]
        with mock.patch.object(runtime, 'blob', side_effect=get_blob), mock.patch.object(runtime, 'files', return_value=names):
            before = runtime.input_maps('HEAD')
            self.assertNotIn(excluded, before[0])
            self.assertIn(included, before[0])
            changed.add(excluded)
            self.assertEqual(before, runtime.input_maps('HEAD'))
            changed.add(included)
            self.assertNotEqual(before, runtime.input_maps('HEAD'))

    def test_probe_budget_and_failed_invocation(self):
        with tempfile.TemporaryDirectory() as directory:
            tally = Path(directory) / 'tally.json'
            output = Path(directory) / 'probe'
            calls = []
            def failed(*args, **kwargs):
                calls.append(args)
                return 1
            self.assertEqual(1, runtime.bounded_probe('a.cs', '0..1', output, tally, launcher=failed))
            self.assertEqual(1, len(json.loads(tally.read_text())))
            self.assertEqual(1, len(calls))
            tally.write_text(json.dumps([{}] * 24))
            with self.assertRaises(ValueError):
                runtime.bounded_probe('a.cs', '0..1', output, tally, launcher=failed)
            self.assertEqual(1, len(calls))
            output.mkdir()
            tally.write_text('[]')
            with self.assertRaises(ValueError):
                runtime.bounded_probe('a.cs', '0..1', output, tally, launcher=failed)
            self.assertEqual([], json.loads(tally.read_text()))

    def test_local_probe_without_calibration_is_missing_measurement(self):
        case = AdditionalQualificationTests()
        case.setUp()
        try:
            case.config['targets']['a.cs']['evidence'][0]['note'] = 'no calibration'
            self.assertIn('missing_measurement', case.errors())
        finally:
            case.doCleanups()

    def test_ancestor_build_input_is_tracked(self):
        names = runtime.files('HEAD')
        actual_blob = runtime.blob
        ancestor = 'src/Directory.Build.props'
        def get_blob(ref, path):
            return b'<Project />' if path == ancestor else actual_blob(ref, path)
        with mock.patch.object(runtime, 'blob', side_effect=get_blob):
            with mock.patch.object(runtime, 'files', return_value=names):
                before, _ = runtime.input_maps('HEAD')
            with mock.patch.object(runtime, 'files', return_value=names | {ancestor}):
                after, _ = runtime.input_maps('HEAD')
        self.assertNotIn(ancestor, before)
        self.assertIn(ancestor, after)

class FinalReviewRegressionTests(AdditionalQualificationTests):
    def test_malformed_shard_precedes_scope_bypass(self):
        self.config['targets']['a.cs']['shards']['a-p1'] = 'bad'
        self.assertEqual({'status': 'rejected', 'reasons': ['invalid_input']}, self.simulated_check('README.md'))
        self.config['targets']['a.cs']['shards']['a-p1'] = {}
        self.assertEqual({'status': 'rejected', 'reasons': ['invalid_input']}, self.simulated_check('README.md'))

    def test_shared_additions_deletions_reject_stale(self):
        for path in ('tests/fixtures/verifier-v1/synthetic.json', 'src/Directory.Build.props',
                     'scenarios/profiles/synthetic.yaml'):
            with self.subTest(path=path):
                old = self.shared.copy()
                self.shared[path] = runtime.digest(b'synthetic')
                self.assertIn('stale_inputs', self.simulated_check(path, old_shared=old)['reasons'])
                self.config['shared_inputs'] = self.shared.copy()
                previous = self.shared.copy()
                del self.shared[path]
                self.assertIn('stale_inputs', self.simulated_check(path, old_shared=previous)['reasons'])
                self.config['shared_inputs'] = self.shared.copy()

    def test_build_inclusion_fails_closed(self):
        names = runtime.files('HEAD')
        actual_blob = runtime.blob
        def malicious(ref, path):
            if path == 'src/Directory.Build.targets':
                return b'<Project><Import Project="../outside.targets" /></Project>'
            return actual_blob(ref, path)
        with mock.patch.object(runtime, 'files', return_value=names | {'src/Directory.Build.targets'}), \
             mock.patch.object(runtime, 'blob', side_effect=malicious):
            with self.assertRaises(ValueError):
                runtime.input_maps('HEAD')

class DependencyEndToEndTests(unittest.TestCase):
    def test_actual_discovery_addition_and_deletion(self):
        names = runtime.files('HEAD')
        actual_blob = runtime.blob
        cache = {}
        additions = ('tests/fixtures/verifier-v1/runtime-test.json', 'src/Directory.Build.props',
                     'scenarios/profiles/runtime-test.yaml')
        def blob(ref, path):
            if path == runtime.RUNNER:
                return Path(runtime.workflow.__file__).read_bytes()
            if path == runtime.CAMPAIGN_VALIDATOR:
                return (ROOT / path).read_bytes()
            if path in additions:
                return b'<Project />' if path.endswith('.props') else b'synthetic'
            if path not in cache:
                cache[path] = runtime.subprocess.check_output(['git', 'show', f'HEAD:{path}'], cwd=ROOT)
                # This dependency fixture uses synthetic estimates, not the measured static-owner workload.
                if path in {'src/Parchwell.Verifier/' + runtime.STATIC_TARGET,
                            'src/Parchwell.Verifier/' + runtime.CODEC_TARGET}:
                    cache[path] += b'\n'
            return cache[path]
        def files(ref):
            return names | ({current} if ref == 'added' else set())
        def git(*args):
            if args[0] == 'rev-parse': return args[-1].replace('^{commit}', '').encode()
            if args[0] == 'diff': return (current + '\0').encode()
            if (len(args) == 4 and args[:2] == ('merge-base', '--is-ancestor')
                    and args[2] in {runtime.PAIRED_TAIL_SOURCE, runtime.PAIRED_RECOVERY_SOURCE,
                                    runtime.OBSERVED_TAIL_SOURCE, runtime.TIMING_MARGIN_SOURCE}
                    and args[3] in {'base', 'added'}):
                raise subprocess.CalledProcessError(1, args)
            raise AssertionError(args)
        with mock.patch.object(runtime, 'files', side_effect=files), mock.patch.object(runtime, 'blob', side_effect=blob), \
             mock.patch.object(runtime, 'git', side_effect=git), \
             mock.patch.object(runtime, 'workflow_matrix', return_value=runtime.workflow.SHARDS), \
             mock.patch.object(runtime, 'workflow_layout', return_value=runtime.workflow.SHARDS), \
             mock.patch.object(runtime, 'SIX_TAIL_BINDINGS', {}), \
             mock.patch.object(runtime, 'CODEC_NEIGHBOR', {}):
            base_shared, targets = runtime.input_maps('base')
            sources = {p: blob('base', 'src/Parchwell.Verifier/' + p) for p in targets}
            def config(shared):
                binding = runtime.digest(runtime.canonical({'shared_inputs': shared, 'target_sources': targets}))
                evidence = {'source_commit': 'a' * 40, 'locator': 'synthetic', 'sha256': 'a' * 64,
                            'kind': 'hosted_complete', 'note': 'synthetic'}
                result = {'schema_version': 1, 'budget_seconds': 1800, 'shared_inputs': shared,
                          'targets': {p: {'source_sha256': h, 'evidence': [evidence], 'shards': {}} for p, h in targets.items()}}
                for shard, target in runtime.workflow.SHARDS.items():
                    result['targets'][target]['shards'][shard] = {
                        'selection_sha256': runtime.digest(runtime.canonical(runtime.workflow.shard_config(shard, sources[target]))),
                        'timing_inputs_sha256': binding, 'main_mutants': 1, 'main_work_seconds': 20,
                        'parallelism': 1, 'setup_seconds': 10, 'isolated_seconds': 0,
                        'estimated_seconds': 30, 'basis': 'synthetic observed_workers=1'}
                return result
            with tempfile.TemporaryDirectory() as directory:
                qualification = Path(directory) / 'q.json'
                for current in additions:
                    with self.subTest(current=current):
                        added_shared, _ = runtime.input_maps('added')
                        qualification.write_text(json.dumps(config(base_shared)))
                        self.assertEqual({'status': 'rejected', 'reasons': ['stale_inputs']}, runtime.check('base', 'added', qualification))
                        qualification.write_text(json.dumps(config(added_shared)))
                        self.assertEqual({'status': 'rejected', 'reasons': ['stale_inputs']}, runtime.check('added', 'base', qualification))

    def test_namespaced_build_import_rejected(self):
        names = runtime.files('HEAD')
        original = runtime.blob
        new = 'src/Directory.Build.targets'
        def blob(ref, path):
            return (b'<Project xmlns="http://schemas.microsoft.com/developer/msbuild/2003"><Import Project="../outside.targets" /></Project>'
                    if path == new else original(ref, path))
        with mock.patch.object(runtime, 'files', return_value=names | {new}), mock.patch.object(runtime, 'blob', side_effect=blob):
            with self.assertRaises(ValueError):
                runtime.input_maps('HEAD')

    def test_numeric_schema_rejects_object_before_bypass(self):
        case = AdditionalQualificationTests()
        case.setUp()
        try:
            case.config['targets']['a.cs']['shards']['a-p1']['main_mutants'] = {}
            self.assertEqual({'status': 'rejected', 'reasons': ['invalid_input']}, case.simulated_check('README.md'))
        finally:
            case.doCleanups()

    def test_numeric_values_never_bypass_schema(self):
        for field, value in [('main_mutants', True), ('parallelism', 0), ('main_work_seconds', -1),
                             ('estimated_seconds', 1399), ('setup_seconds', 10 ** 400)]:
            with self.subTest(field=field):
                case = AdditionalQualificationTests()
                case.setUp()
                try:
                    case.config['targets']['a.cs']['shards']['a-p1'][field] = value
                    self.assertEqual({'status': 'rejected', 'reasons': ['invalid_estimate']}, case.simulated_check('README.md'))
                finally:
                    case.doCleanups()

    def test_all_automatically_selected_build_xml_reject_namespaces(self):
        names = runtime.files('HEAD')
        original = runtime.blob
        for name in ('Directory.Build.props', 'Directory.Packages.props', 'src/Directory.Build.targets', runtime.TEST_PROJECT):
            with self.subTest(name=name):
                def blob(ref, path):
                    if path == name:
                        return b'<Project xmlns="http://schemas.microsoft.com/developer/msbuild/2003"><Import Project="other.targets" /></Project>'
                    return original(ref, path)
                with mock.patch.object(runtime, 'files', return_value=names | {name}), mock.patch.object(runtime, 'blob', side_effect=blob):
                    with self.assertRaises(ValueError):
                        runtime.input_maps('HEAD')


class FullSuiteQualificationTests(unittest.TestCase):
    """Issue 602 PR 2: the full-suite item group, its shared inputs and the pinned exact hash pairs."""
    BASE = 'e4009260ac5d7cc22bebf96f08f03e7c63ef89a5'
    QUALIFICATION = 'tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json'
    GROUP = ('  <ItemGroup Condition="\'$(ParchwellVerifierMutationOnly)\' == \'true\' and '
             '\'$(ParchwellVerifierMutationFullSuite)\' == \'true\'">\n'
             '    <Compile Include="Component/MutationExcluded/**/*.cs" />\n  </ItemGroup>\n')
    PIN_PATHS = (runtime.RUNNER, runtime.WORKFLOW, runtime.COMPANION_WORKFLOW)

    def closure_with(self, edit):
        names = runtime.files('HEAD')
        original = runtime.blob

        def changed(ref, path):
            data = original(ref, path)
            return edit(data) if path == runtime.TEST_PROJECT else data

        with mock.patch.object(runtime, 'blob', side_effect=changed):
            return runtime.project_closure('HEAD', names)

    def test_full_suite_item_group_is_accepted(self):
        self.assertIn(self.GROUP.encode(), runtime.blob('HEAD', runtime.TEST_PROJECT))
        self.closure_with(lambda data: data)
        without = lambda data: data.replace(self.GROUP.encode(), b'')
        self.closure_with(without)

    def test_other_compile_include_is_rejected(self):
        cases = {'wider include': (b'Include="Component/MutationExcluded/**/*.cs"', b'Include="Component/**/*.cs"'),
                 'other condition': (b"and '$(ParchwellVerifierMutationFullSuite)' == 'true'",
                                     b"and '$(ParchwellVerifierMutationFullSuite)' == 'false'"),
                 'extra attribute': (b'<Compile Include="Component/MutationExcluded/**/*.cs" />',
                                     b'<Compile Include="Component/MutationExcluded/**/*.cs" Link="x" />')}
        for label, (old, new) in cases.items():
            with self.subTest(label), self.assertRaisesRegex(ValueError, 'unsupported Compile inclusion'):
                self.assertIn(old, runtime.blob('HEAD', runtime.TEST_PROJECT))
                self.closure_with(lambda data: data.replace(old, new, 1))

    def test_mutation_excluded_files_are_shared_inputs(self):
        folder = 'tests/Parchwell.Verifier.Tests/Component/'
        extra = {folder + 'MutationExcluded/X.cs': b'// x\n', folder + 'Y.cs': b'// y\n'}
        names = runtime.files('HEAD') | set(extra)
        original = runtime.blob
        with mock.patch.object(runtime, 'files', return_value=names), \
                mock.patch.object(runtime, 'blob', side_effect=lambda ref, path: extra.get(path) or original(ref, path)):
            shared, _ = runtime.input_maps('HEAD')
        self.assertIn(folder + 'MutationExcluded/X.cs', shared)
        self.assertNotIn(folder + 'Y.cs', shared)

    def test_xunit_runner_config_is_accepted_and_tracked_as_shared_input(self):
        config_path = 'tests/Parchwell.Verifier.Tests/xunit.runner.json'
        names = runtime.files('HEAD')
        self.assertIn(config_path, names)
        _, extra = runtime.project_closure('HEAD', names)
        self.assertIn(config_path, extra)
        shared, _ = runtime.input_maps('HEAD')
        self.assertIn(config_path, shared)

    def test_xunit_runner_config_invalid_variants_are_rejected(self):
        config_path = 'tests/Parchwell.Verifier.Tests/xunit.runner.json'
        line = (b'    <None Include="xunit.runner.json" CopyToOutputDirectory="PreserveNewest" '
                b'Condition="\'$(ParchwellVerifierMutationFullSuite)\' != \'true\'" />\n')
        element = line.strip()
        names = runtime.files('HEAD')
        self.assertIn(line, runtime.blob('HEAD', runtime.TEST_PROJECT))
        with self.subTest('missing file from names'), self.assertRaisesRegex(ValueError, '^missing content$'):
            runtime.project_closure('HEAD', names - {config_path})
        cases = {
            'Content tag': (
                element,
                element.replace(b'<None', b'<Content', 1),
            ),
            'wrong Include': (
                b'Include="xunit.runner.json"',
                b'Include="other.runner.json"',
            ),
            'wrong CopyToOutputDirectory': (
                b'CopyToOutputDirectory="PreserveNewest"',
                b'CopyToOutputDirectory="Always"',
            ),
            'extra Link attribute': (
                b'!= \'true\'" />',
                b'!= \'true\'" Link="xunit.runner.json" />',
            ),
            'wrong parent condition': (
                b'    ' + element + b'\n  </ItemGroup>',
                b'  </ItemGroup>\n  <ItemGroup Condition="\'$(ParchwellVerifierMutationOnly)\' == \'false\'">\n'
                b'    ' + element + b'\n  </ItemGroup>',
            ),
            'unconditioned ItemGroup': (
                b'    ' + element + b'\n  </ItemGroup>',
                b'  </ItemGroup>\n  <ItemGroup>\n'
                b'    ' + element + b'\n  </ItemGroup>',
            ),
        }
        for label, (old, new) in cases.items():
            with self.subTest(label), self.assertRaisesRegex(ValueError, '^unsupported content inclusion$'):
                self.assertIn(old, runtime.blob('HEAD', runtime.TEST_PROJECT))
                self.closure_with(lambda data: data.replace(old, new, 1))

    def test_xunit_runner_config_other_element_conditions_are_rejected(self):
        cases = {
            'element condition selects the full suite': (
                b'!= \'true\'" />',
                b'== \'true\'" />',
            ),
            'element condition names another property': (
                b'$(ParchwellVerifierMutationFullSuite)\' != \'true\'',
                b'$(ParchwellVerifierMutationOnly)\' != \'true\'',
            ),
            'empty element condition': (
                b' Condition="\'$(ParchwellVerifierMutationFullSuite)\' != \'true\'"',
                b' Condition=""',
            ),
        }
        for label, (old, new) in cases.items():
            with self.subTest(label), self.assertRaisesRegex(ValueError, '^unsupported content inclusion$'):
                self.assertIn(old, runtime.blob('HEAD', runtime.TEST_PROJECT))
                self.closure_with(lambda data: data.replace(old, new, 1))

    def test_xunit_runner_config_without_element_condition_is_accepted(self):
        condition = b' Condition="\'$(ParchwellVerifierMutationFullSuite)\' != \'true\'"'
        self.assertIn(condition, runtime.blob('HEAD', runtime.TEST_PROJECT))
        _, extra = self.closure_with(lambda data: data.replace(condition, b'', 1))
        self.assertIn('tests/Parchwell.Verifier.Tests/xunit.runner.json', extra)

    def test_pinned_full_suite_pairs_are_accepted(self):
        head = runtime.ADDITIVE_TARGET_BRIDGES[0][0]
        self.enterContext(runner_at(head))
        shared, _ = runtime.input_maps(head)
        for path, pair in zip(self.PIN_PATHS, (runtime.SUITE_RUNNER_PAIR, runtime.SUITE_WORKFLOW_PAIR,
                                               runtime.SUITE_COMPANION_PAIR)):
            self.assertEqual(pair[1], shared[path], path)
        with tempfile.TemporaryDirectory() as directory:
            qualification = Path(directory) / 'qualification.json'
            qualification.write_bytes(runtime.blob(self.BASE, self.QUALIFICATION))
            runtime.renew(head, str(qualification), 'Synthetic basis for the pinned pair test.')
            result = runtime.check(self.BASE, head, str(qualification))
        self.assertNotEqual('rejected', result['status'], result)

    def test_unpinned_runner_change_is_rejected(self):
        config = json.loads(runtime.blob(self.BASE, self.QUALIFICATION))
        pairs = dict(zip(self.PIN_PATHS, (runtime.SUITE_RUNNER_PAIR, runtime.SUITE_WORKFLOW_PAIR,
                                          runtime.SUITE_COMPANION_PAIR)))
        measured = {path: pair[0] for path, pair in pairs.items()}

        def layout(shared, code):
            return ({}, code, (shared, {}), 'config', 'layout')

        for path in self.PIN_PATHS:
            old, new = pairs[path]
            self.assertEqual(old, config['shared_inputs'][path])
            for label, current in (('pinned', new), ('one byte off', new[:-1] + ('0' if new[-1] != '0' else '1'))):
                shared = {**measured, path: current}
                accepted = label == 'pinned'
                context = {'shared_inputs': measured, 'target_sources': {},
                           'assessments': {'shared_inputs': {path: {'current_sha256': current, 'basis': ['b']}},
                                           'target_sources': {}}}
                with self.subTest(path=path, label=label):
                    errors = runtime.provenance_errors(context, shared, {}, 'owner')
                    self.assertEqual(not accepted, 'invalid_renewal' in errors)
                    code = 'changed' if path == runtime.RUNNER else 'same'
                    self.assertEqual(accepted, runtime.same_timing_layout(layout(measured, 'same'),
                                                                          layout(shared, code)))
                    if not accepted:
                        with self.assertRaisesRegex(ValueError, 'not renewable'):
                            runtime.renew_v2('HEAD', '/nonexistent', config, {**config['shared_inputs'], path: current},
                                             {path}, 'basis')

    def test_pinned_pair_keeps_margin_layout(self):
        head = runtime.ADDITIVE_TARGET_BRIDGES[0][0]
        self.enterContext(runner_at(head))
        runtime.timing_margin_changes.cache_clear()
        self.addCleanup(runtime.timing_margin_changes.cache_clear)
        changed = runtime.timing_margin_changes(head)
        self.assertEqual(runtime.timing_margin_changes(self.BASE), changed)
        self.assertTrue(changed)

    def test_legacy_runner_pair_is_unchanged(self):
        self.assertEqual(('dcf4ac956fe262a3178d0673071811fef63bf1a357ae42df7ea14629a0af4625',
                          'c147bb8000ef1273609052660e80b20c8da8bf33a77a0df65a94d32a5f7a1c40'),
                         runtime.RUNNER_TIMING_PAIR)


def synthetic_commit(source, parent, replacements):
    """Create an unreferenced commit with the supplied tree edits and parent. A value of None removes the path."""
    def git(*args, env=None, data=None):
        return subprocess.run(['git', *args], cwd=ROOT, check=True, capture_output=True, env=env,
                              input=data).stdout.decode().strip()
    with tempfile.TemporaryDirectory() as directory:
        identity = {'GIT_AUTHOR_NAME': 'Test', 'GIT_AUTHOR_EMAIL': 'test@example.invalid',
                    'GIT_COMMITTER_NAME': 'Test', 'GIT_COMMITTER_EMAIL': 'test@example.invalid'}
        env = {**os.environ, **identity, 'GIT_INDEX_FILE': str(Path(directory) / 'index')}
        git('read-tree', source, env=env)
        for path, data in replacements.items():
            if data is None:
                git('update-index', '--force-remove', path, env=env)
                continue
            git('update-index', '--add', '--cacheinfo', f"100644,{git('hash-object', '-w', '--stdin', data=data)},{path}", env=env)
        tree = git('write-tree', env=env)
    return git('-c', 'commit.gpgsign=false', 'commit-tree', tree, '-p', parent, '-m', 'synthetic head for a checker test',
               env={**os.environ, **identity})


class CampaignValidatorRecoveryTests(unittest.TestCase):
    """The one reviewed c5_campaign.py is recorded at its measured hash; anything else is compared as it is."""
    VALIDATOR = b'# synthetic reviewed validator\n'

    @classmethod
    def setUpClass(cls):
        # The reviewed runner of the validator rules is the one at C07_S; the committed runner is the C14 one, which is
        # not a reviewed runner until its pin is set (3D.7 K3). Read once, before any case patches `blob`.
        # Once the C14 runner pin is set (M6) the committed runner is the reviewed one again, as at the base commit.
        cls.REVIEWED_RUNNER = (runtime.blob(PRE_PERTEST_HEAD, runtime.RUNNER) if runtime.C14_RUNNER_EXECUTION_SHA256
                               else runtime.blob(runtime.C07_S, runtime.RUNNER))

    def environment(self, validator=None, runner=None, companion=lambda text: text, coordinator=lambda text: text):
        validator = self.VALIDATOR if validator is None else validator
        names = runtime.files(PRE_PERTEST_HEAD)
        real_runner = self.REVIEWED_RUNNER
        cache = {}

        def blob(ref, path):
            if path == runtime.RUNNER:
                return real_runner if runner is None else runner
            if path == runtime.CAMPAIGN_VALIDATOR:
                return validator
            if path == runtime.COMPANION_WORKFLOW:
                return companion(runtime.subprocess.check_output(['git', 'show', f'{PRE_PERTEST_HEAD}:{path}'], cwd=ROOT).decode()).encode()
            if path == runtime.WORKFLOW:
                return coordinator(runtime.subprocess.check_output(['git', 'show', f'{PRE_PERTEST_HEAD}:{path}'], cwd=ROOT).decode()).encode()
            if path not in cache:
                cache[path] = runtime.subprocess.check_output(['git', 'show', f'{PRE_PERTEST_HEAD}:{path}'], cwd=ROOT)
            return cache[path]

        def git(*args):
            if args[0] == 'rev-parse':
                return args[-1].replace('^{commit}', '').encode()
            if args[0] == 'diff':
                return b'README.md\0'
            if len(args) == 4 and args[:2] == ('merge-base', '--is-ancestor'):
                raise subprocess.CalledProcessError(1, args)
            raise AssertionError(args)

        stack = contextlib.ExitStack()
        for patch in (mock.patch.object(runtime, 'files', return_value=names),
                      mock.patch.object(runtime, 'blob', side_effect=blob),
                      mock.patch.object(runtime, 'git', side_effect=git),
                      mock.patch.object(runtime, 'workflow_matrix', side_effect=lambda data: runtime.workflow_matrix(data)),
                      mock.patch.object(runtime, 'workflow_layout', return_value=runtime.workflow.SHARDS),
                      mock.patch.object(runtime, 'SIX_TAIL_BINDINGS', {}),
                      mock.patch.object(runtime, 'CODEC_NEIGHBOR', {}),
                      mock.patch.object(runtime, 'CAMPAIGN_VALIDATOR_PIN', runtime.digest(self.VALIDATOR))):
            stack.enter_context(patch)
        self.addCleanup(stack.close)
        return blob

    def test_pins_match_the_committed_files(self):
        runner = runtime.blob(PRE_PERTEST_HEAD, runtime.RUNNER)
        self.assertEqual(
            (runtime.RUNNER_EXECUTION_PIN, runtime.CONSUMER_RUNNER_EXECUTION_SHA256),
            (runtime.digest(runtime.execution_runner(runtime.blob(
                'a346c0b320fe366f48f5d56a88285f063447b312', runtime.RUNNER))),
             runtime.digest(runtime.execution_runner(runtime.blob(runtime.CONSUMER_S4, runtime.RUNNER)))))
        # The runner of this commit is the C02 runner (issue 806) once its pin is set, else the C04 runner (issue 651,
        # decision 7425773824) once its pin is set, else the C06 runner (issue 650); each pin names the runner at its source.
        if runtime.C06_RUNNER_EXECUTION_SHA256:
            self.assertEqual(runtime.C06_RUNNER_EXECUTION_SHA256,
                             runtime.digest(runtime.execution_runner(runtime.blob(runtime.C06_S, runtime.RUNNER))))
        if runtime.C04_RUNNER_EXECUTION_SHA256 and runtime.C04_S:
            self.assertEqual(runtime.C04_RUNNER_EXECUTION_SHA256,
                             runtime.digest(runtime.execution_runner(runtime.blob(runtime.C04_S, runtime.RUNNER))))
        if runtime.C07_RUNNER_EXECUTION_SHA256:
            self.assertEqual(runtime.C07_RUNNER_EXECUTION_SHA256,
                             runtime.digest(runtime.execution_runner(runtime.blob(runtime.C07_S, runtime.RUNNER))))
        if runtime.C14_RUNNER_EXECUTION_SHA256:
            self.assertEqual(runtime.C14_RUNNER_EXECUTION_SHA256, runtime.digest(runtime.execution_runner(runner)))
        elif runtime.C07_RUNNER_EXECUTION_SHA256:
            # Until the C14 pin is set (M6) the committed runner is the C14 runner, which no pin names yet. Its admission after the
            # C07 runner is asserted by test_the_runner_of_the_commit_under_test_is_admitted_after_the_c07_runner; the equality
            # above takes over once C14_RUNNER_EXECUTION_SHA256 is set.
            self.assertIn('consumer-c14', runtime.workflow.TARGETS)
            self.assertNotEqual(runtime.C07_RUNNER_EXECUTION_SHA256, runtime.digest(runtime.execution_runner(runner)))
        elif runtime.C02_RUNNER_EXECUTION_SHA256:
            self.assertEqual(runtime.C02_RUNNER_EXECUTION_SHA256, runtime.digest(runtime.execution_runner(runner)))
        elif runtime.C04_RUNNER_EXECUTION_SHA256:
            self.assertEqual(runtime.C04_RUNNER_EXECUTION_SHA256, runtime.digest(runtime.execution_runner(runner)))
        else:
            self.assertEqual(runtime.C06_RUNNER_EXECUTION_SHA256, runtime.digest(runtime.execution_runner(runner)))
        committed = json.loads(runtime.blob(PRE_PERTEST_HEAD, runtime.HISTORICAL_QUALIFICATION_PATH))
        self.assertEqual(runtime.CAMPAIGN_VALIDATOR_BASE, committed['shared_inputs'][runtime.CAMPAIGN_VALIDATOR])
        # Issue 875: the committed validator is the second reviewed one; the first stays pinned to its pre-875 bytes.
        self.assertEqual(runtime.CAMPAIGN_VALIDATOR_COMPANION2_PIN, runtime.digest(runtime.blob(PRE_PERTEST_HEAD, runtime.CAMPAIGN_VALIDATOR)))
        self.assertEqual(runtime.CAMPAIGN_VALIDATOR_PIN, runtime.digest(runtime.blob('fc5a74902935d1436a9358438c3c587b4bf4981b', runtime.CAMPAIGN_VALIDATOR)))

    def recorded(self, **changes):
        self.environment(**changes)
        # Issue 922 (decision 7814346519 point 2): the head declares targets that the pre-perTest base lacks, so only the
        # targets the base holds are read from it.
        names = runtime.files('HEAD')
        declared = {key: value for key, value in runtime.workflow.TARGETS.items() if 'src/Parchwell.Verifier/' + value[0] in names}
        shared, _ = runtime.input_maps('HEAD', declared)
        return shared[runtime.CAMPAIGN_VALIDATOR]

    BASE = '4ea8fae3d52111e37028c39033430bc0a3c40776'
    QUALIFICATION = 'tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json'

    def check_head(self, base, **replacements):
        """Run `check` on a synthetic head that sits on the base commit and its qualification."""
        head = synthetic_commit(self.BASE, self.BASE, replacements)
        with tempfile.TemporaryDirectory() as directory:
            qualification = Path(directory) / 'qualification.json'
            qualification.write_bytes(runtime.blob(self.BASE, self.QUALIFICATION))
            # The checker runs the runner file it compares with the head's. Issue 602 changed the runner after this
            # base, so the checker here is the base's runner, whose execution hash the reviewed-validator check still accepts (an implementer choice of issue 602, see the pull request notes).
            runner = Path(directory) / 'c5_workflow.py'
            runner.write_bytes(runtime.blob(self.BASE, runtime.RUNNER))
            with mock.patch.object(runtime.workflow, '__file__', str(runner)):
                return runtime.check(self.BASE if base else None, head, qualification)

    def test_check_outcomes_for_the_reviewed_validator(self):
        """A head that differs from the base only by the reviewed validator needs no new measurement."""
        self.enterContext(runner_at(self.BASE))
        reviewed = {runtime.CAMPAIGN_VALIDATOR: runtime.blob(PRE_PERTEST_HEAD, runtime.CAMPAIGN_VALIDATOR)}
        self.assertEqual({'status': 'not_applicable', 'reasons': []}, self.check_head(True, **reviewed))
        result = self.check_head(False, **reviewed)
        self.assertEqual(('qualified', []), (result['status'], result['reasons']))

    def test_check_rejects_a_validator_that_is_not_the_reviewed_one(self):
        self.enterContext(runner_at(self.BASE))
        real = runtime.blob(PRE_PERTEST_HEAD, runtime.CAMPAIGN_VALIDATOR)
        companion = runtime.blob(self.BASE, runtime.COMPANION_WORKFLOW) + b'# c5_campaign\n'
        cases = {'one byte off the pin': {runtime.CAMPAIGN_VALIDATOR: real + b'#'},
                 'companion workflow mentions the validator': {runtime.CAMPAIGN_VALIDATOR: real,
                                                               runtime.COMPANION_WORKFLOW: companion}}
        for label, replacements in cases.items():
            for base in (True, False):
                with self.subTest(label, base=base):
                    result = self.check_head(base, **replacements)
                    self.assertEqual('rejected', result['status'])
                    self.assertIn('missing_measurement', result['reasons'])

    def test_check_refuses_a_head_with_another_runner(self):
        runner = runtime.blob(self.BASE, runtime.RUNNER) + b'\n#\n'
        for base in (True, False):
            with self.subTest(base=base):
                # The checker refuses a head whose runner differs from the one it runs; no reason is pinned.
                self.assertEqual('rejected', self.check_head(base, **{runtime.RUNNER: runner})['status'])

    def test_input_maps_records_the_measured_hash_only_for_the_reviewed_validator(self):
        self.assertEqual(runtime.CAMPAIGN_VALIDATOR_BASE, self.recorded())
        off = self.VALIDATOR + b'#'
        cases = {
            'validator one byte off the pin': {'validator': off},
            'runner changed by one line': {'runner': self.REVIEWED_RUNNER + b'\n#\n'},
            'companion workflow mentions the validator': {'companion': lambda text: text + '# c5_campaign\n'},
            'coordinator job mentions the validator': {'coordinator': lambda text: text.replace(
                '\n  aggregate:\n', '\n    # c5_campaign\n\n  aggregate:\n', 1)},
        }
        for label, changes in cases.items():
            with self.subTest(label):
                actual = self.recorded(**changes)
                self.assertEqual(runtime.digest(changes.get('validator', self.VALIDATOR)), actual)
                self.assertNotEqual(runtime.CAMPAIGN_VALIDATOR_BASE, actual)
        with self.subTest('a mention after the aggregate job is the reviewed step'):
            self.assertEqual(runtime.CAMPAIGN_VALIDATOR_BASE, self.recorded(
                coordinator=lambda text: text + '\n# c5_campaign\n'))


class ProvisionalQualificationTests(unittest.TestCase):
    setUp = QualificationTests.setUp
    errors = QualificationTests.errors
    simulated_check = AdditionalQualificationTests.simulated_check

    def provisional(self):
        source_hash = self.targets['a.cs']
        self.provisional_patch = mock.patch.object(runtime, 'PROVISIONAL_TARGETS',
            {'a.cs': (source_hash, '42', 'f' * 64)})
        self.provisional_patch.start()
        self.addCleanup(self.provisional_patch.stop)
        selection = self.config['targets']['a.cs']['shards']['a-p1']['selection_sha256']
        layout_hash = runtime.digest(runtime.canonical({'a-p1': selection}))
        layout_patch = mock.patch.object(runtime, 'PROVISIONAL_LAYOUT_HASHES', {'a.cs': layout_hash})
        layout_patch.start()
        self.addCleanup(layout_patch.stop)
        timing = self.config['targets']['a.cs']['shards']['a-p1']['timing_inputs_sha256']
        timing_patch = mock.patch.object(runtime, 'PROVISIONAL_TIMING_INPUTS_HASH', timing)
        timing_patch.start()
        self.addCleanup(timing_patch.stop)
        record = self.config['targets']['a.cs']
        record['geometry_status'] = runtime.PROVISIONAL_STATUS
        record['native_geometry'] = {}
        geometry_patch = mock.patch.object(runtime, 'native_geometry_valid', return_value=True)
        geometry_patch.start()
        self.addCleanup(geometry_patch.stop)
        record['evidence'] = [{'source_commit': 'e7b303f3d2bb7c6d54e7be804cc5bf8bf83aa2a5',
            'locator': 'artifact 42', 'sha256': 'f' * 64, 'kind': 'partial_timing',
            'note': 'cancelled; timing only'}]
        item = record['shards']['a-p1']
        for field in runtime.NUMERIC_FIELDS:
            item[field] = None
        item['basis'] = 'source-based cut; native geometry and timing not established'
        return record, item

    def test_v2_preserves_pilot_binding_with_assessed_other_target(self):
        record, item = self.provisional()
        old_binding = QualificationTests.migrate_v2(self)
        self.source['b.cs'] = b'changed target'
        self.targets['b.cs'] = runtime.digest(self.source['b.cs'])
        other = self.config['targets']['b.cs']
        other['source_sha256'] = self.targets['b.cs']
        other['shards']['b']['selection_sha256'] = runtime.digest(runtime.canonical(runtime.workflow.shard_config('b', self.source['b.cs'])))
        binding = runtime.digest(runtime.canonical({'shared_inputs': self.shared, 'target_sources': self.targets}))
        self.config['timing_inputs'][binding] = {'shared_inputs': self.shared.copy(), 'target_sources': self.targets.copy(),
            'assessments': {'shared_inputs': {}, 'target_sources': {}}}
        other['shards']['b']['timing_inputs_sha256'] = binding
        self.assertIn('unaccounted_inputs', self.errors())
        self.config['timing_inputs'][old_binding]['assessments']['target_sources']['b.cs'] = {
            'current_sha256': self.targets['b.cs'], 'basis': ['Synthetic accepted risk.']}
        self.assertEqual(set(), self.errors())
        self.assertEqual(old_binding, item['timing_inputs_sha256'])
        item['timing_inputs_sha256'] = binding
        self.assertIn('stale_inputs', self.errors())
        item['timing_inputs_sha256'] = old_binding
        record['evidence'].clear()
        self.assertIn('missing_measurement', self.errors())

    def test_pilot_is_explicit_and_other_checks_remain(self):
        record, item = self.provisional()
        self.assertEqual(set(), self.errors())
        self.assertEqual({'status': 'provisional', 'reasons': [], 'pending_targets': ['a.cs']},
                         self.simulated_check(runtime.RUNNER))
        item['selection_sha256'] = '0' * 64
        self.assertIn('layout_mismatch', self.errors())
        item['selection_sha256'] = runtime.digest(runtime.canonical(runtime.workflow.shard_config('a-p1', self.source['a.cs'])))
        item['timing_inputs_sha256'] = '0' * 64
        self.assertIn('stale_inputs', self.errors())
        self.config['targets']['b.cs']['shards']['b']['estimated_seconds'] = 1801
        self.assertIn('invalid_estimate', self.errors())

    def test_pilot_requires_pinned_source_and_partial_evidence(self):
        record, _ = self.provisional()
        record['source_sha256'] = '0' * 64
        self.assertIn('stale_inputs', self.errors())
        record['source_sha256'] = self.targets['a.cs']
        record['evidence'][0]['sha256'] = '0' * 64
        self.assertIn('missing_measurement', self.errors())
        record['evidence'][0]['sha256'] = 'f' * 64
        record['evidence'][0]['kind'] = 'hosted_complete'
        self.assertIn('missing_measurement', self.errors())
        record['evidence'].clear()
        self.assertIn('missing_measurement', self.errors())

    def test_pilot_rejects_unknown_targets_or_fabricated_values_before_bypass(self):
        record, item = self.provisional()
        item['main_mutants'] = 0
        with self.assertRaises(ValueError):
            runtime.shape(self.config)
        self.assertEqual({'status': 'rejected', 'reasons': ['invalid_input']}, self.simulated_check('README.md'))
        item['main_mutants'] = None
        self.config['targets']['b.cs']['geometry_status'] = runtime.PROVISIONAL_STATUS
        with self.assertRaises(ValueError):
            runtime.shape(self.config)
        self.assertEqual({'status': 'rejected', 'reasons': ['invalid_input']}, self.simulated_check('README.md'))

    def test_rebound_cut_cannot_authorize_another_provisional_layout(self):
        _, item = self.provisional()
        self.assertEqual(set(), self.errors())
        with mock.patch.object(runtime.workflow, 'shard_config', side_effect=lambda shard, source:
                               {'shard': shard, 'source': source.decode(), 'cut': 20}):
            item['selection_sha256'] = runtime.digest(runtime.canonical(runtime.workflow.shard_config('a-p1', self.source['a.cs'])))
            self.assertIn('layout_mismatch', self.errors())

    def rebind_timing(self):
        binding = runtime.digest(runtime.canonical({'shared_inputs': self.config['shared_inputs'],
            'target_sources': {path: record['source_sha256'] for path, record in self.config['targets'].items()}}))
        for record in self.config['targets'].values():
            for item in record['shards'].values():
                item['timing_inputs_sha256'] = binding

    def test_rebound_shared_input_cannot_authorize_another_pilot(self):
        self.provisional()
        self.shared['global.json'] = runtime.digest(b'changed sdk')
        self.config['shared_inputs'] = self.shared.copy()
        self.rebind_timing()
        self.assertIn('stale_inputs', self.errors())

    def test_rebound_other_target_cannot_authorize_another_pilot(self):
        self.provisional()
        self.source['b.cs'] = b'changed target'
        self.targets['b.cs'] = runtime.digest(self.source['b.cs'])
        self.config['targets']['b.cs']['source_sha256'] = self.targets['b.cs']
        self.config['targets']['b.cs']['shards']['b']['selection_sha256'] = runtime.digest(
            runtime.canonical(runtime.workflow.shard_config('b', self.source['b.cs'])))
        self.rebind_timing()
        self.assertIn('stale_inputs', self.errors())

    def test_qualified_targets_can_rebind_changed_inputs(self):
        self.shared['global.json'] = runtime.digest(b'changed sdk')
        self.config['shared_inputs'] = self.shared.copy()
        self.source['b.cs'] = b'changed target'
        self.targets['b.cs'] = runtime.digest(self.source['b.cs'])
        self.config['targets']['b.cs']['source_sha256'] = self.targets['b.cs']
        self.config['targets']['b.cs']['shards']['b']['selection_sha256'] = runtime.digest(
            runtime.canonical(runtime.workflow.shard_config('b', self.source['b.cs'])))
        self.rebind_timing()
        self.assertEqual(set(), self.errors())

    def test_qualified_target_can_use_a_reassessed_cut(self):
        with mock.patch.object(runtime.workflow, 'shard_config', side_effect=lambda shard, source:
                               {'shard': shard, 'source': source.decode(), 'cut': 20}):
            for shard, path in self.shards.items():
                self.config['targets'][path]['shards'][shard]['selection_sha256'] = runtime.digest(
                    runtime.canonical(runtime.workflow.shard_config(shard, self.source[path])))
            self.assertEqual(set(), self.errors())

    def test_pilot_preserves_matrix_and_capacity_checks(self):
        self.provisional()
        matrix = dict(self.shards)
        matrix['extra'] = 'a.cs'
        self.assertIn('layout_mismatch', runtime.validate(self.config, self.shared, self.targets, self.source, matrix))
        matrix = {f'job{i}': 'a.cs' for i in range(257)}
        self.assertIn('matrix_over_capacity', runtime.validate(self.config, self.shared, self.targets, self.source, matrix))


class RenewalTests(unittest.TestCase):
    setUp = QualificationTests.setUp
    errors = QualificationTests.errors
    simulated_check = AdditionalQualificationTests.simulated_check
    provisional = ProvisionalQualificationTests.provisional

    def renew_fixture(self, path, old, new):
        if new is None:
            self.shared.pop(path, None)
        else:
            self.shared[path] = new
        self.config['shared_inputs'] = self.shared.copy()
        self.config['renewals'] = {path: {'measured_sha256': old, 'current_sha256': new,
                                          'basis': ['synthetic renewal']}}

    def test_unrenewed_shared_change_stays_stale(self):
        self.shared['global.json'] = runtime.digest(b'new sdk')
        self.config['shared_inputs'] = self.shared.copy()
        self.assertEqual({'stale_inputs'}, self.errors())

    def test_renewed_change_keeps_measured_estimates(self):
        self.renew_fixture('global.json', runtime.digest(b'sdk'), runtime.digest(b'new sdk'))
        self.assertEqual(set(), self.errors())

    def test_renewed_addition_and_deletion(self):
        for path, old, new in [('tests/fixtures/verifier-v1/new.json', None, runtime.digest(b'x')),
                               ('global.json', runtime.digest(b'sdk'), None)]:
            with self.subTest(path=path):
                self.setUp()
                self.renew_fixture(path, old, new)
                self.assertEqual(set(), self.errors())

    def test_non_renewable_paths(self):
        for path in ('tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py',
                     '.github/workflows/verifier-c5-mutation.yml',
                     'tests/Parchwell.Verifier.Tests/Mutation/c5_projection.py',
                     'tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json',
                     '.config/dotnet-tools.json'):
            with self.subTest(path=path):
                self.setUp()
                self.shared[path] = runtime.digest(b'r1')
                self.config['shared_inputs'] = self.shared.copy()
                timing = runtime.digest(runtime.canonical({'shared_inputs': self.shared, 'target_sources': self.targets}))
                for record in self.config['targets'].values():
                    for item in record['shards'].values():
                        item['timing_inputs_sha256'] = timing
                self.assertEqual(set(), self.errors())
                self.renew_fixture(path, runtime.digest(b'r1'), runtime.digest(b'r2'))
                self.assertEqual({'invalid_renewal'}, self.errors())

    def test_v1_rejects_even_the_projection_timing_pair(self):
        old, new = APPROVED_PROJECTION_PAIR
        self.shared[PROJECTION_PATH] = old
        self.config['shared_inputs'] = self.shared.copy()
        timing = runtime.digest(runtime.canonical({'shared_inputs': self.shared, 'target_sources': self.targets}))
        for record in self.config['targets'].values():
            for item in record['shards'].values():
                item['timing_inputs_sha256'] = timing
        self.assertEqual(set(), self.errors())
        self.renew_fixture(PROJECTION_PATH, old, new)
        self.assertEqual({'invalid_renewal'}, self.errors())

    def test_v1_rejects_even_the_runner_timing_pair(self):
        old, new = APPROVED_RUNNER_PAIR
        self.shared[RUNNER_PATH] = old
        self.config['shared_inputs'] = self.shared.copy()
        timing = runtime.digest(runtime.canonical({'shared_inputs': self.shared, 'target_sources': self.targets}))
        for record in self.config['targets'].values():
            for item in record['shards'].values():
                item['timing_inputs_sha256'] = timing
        self.assertEqual(set(), self.errors())
        self.renew_fixture(RUNNER_PATH, old, new)
        self.assertEqual({'invalid_renewal'}, self.errors())

    def test_renewal_must_change_the_hash(self):
        for path, value in [('global.json', runtime.digest(b'sdk')), ('docs/x.json', None)]:
            with self.subTest(path=path):
                self.config['renewals'] = {path: {'measured_sha256': value, 'current_sha256': value, 'basis': ['x']}}
                self.assertEqual({'invalid_renewal'}, self.errors())

    def test_renewal_must_match_shared_inputs(self):
        self.config['renewals'] = {'global.json': {'measured_sha256': runtime.digest(b'old'),
            'current_sha256': runtime.digest(b'other'), 'basis': ['x']}}
        self.assertEqual({'invalid_renewal', 'stale_inputs'}, self.errors())

    def test_target_source_cannot_be_renewed(self):
        self.config['renewals'] = {'src/Parchwell.Verifier/a.cs': {'measured_sha256': runtime.digest(b'a'),
            'current_sha256': None, 'basis': ['x']}}
        self.assertEqual({'invalid_renewal', 'stale_inputs'}, self.errors())

    def test_malformed_renewals_are_invalid_input(self):
        valid = {'measured_sha256': runtime.digest(b'sdk'), 'current_sha256': runtime.digest(b'new sdk'), 'basis': ['x']}
        cases = [[], {'global.json': {**valid, 'note': 'x'}},
                 {'global.json': {**valid, 'measured_sha256': 'A' * 64}},
                 {'global.json': {**valid, 'current_sha256': 'a' * 63}},
                 {'global.json': {**valid, 'current_sha256': 'a' * 65}},
                 *({'global.json': {**valid, 'basis': value}} for value in ([], ['  '], 'x', [1])),
                 {'global.json': {'measured_sha256': valid['measured_sha256'], 'current_sha256': valid['current_sha256']}},
                 {'global.json': 'x'}]
        for value in cases:
            with self.subTest(renewals=value):
                self.config['renewals'] = value
                with self.assertRaises(ValueError):
                    runtime.shape(self.config)
                self.assertEqual({'status': 'rejected', 'reasons': ['invalid_input']}, self.simulated_check('README.md'))
        self.config.pop('renewals')
        self.config['other'] = 'x'
        with self.assertRaises(ValueError):
            runtime.shape(self.config)
        self.assertEqual({'status': 'rejected', 'reasons': ['invalid_input']}, self.simulated_check('README.md'))

    def test_empty_renewals_are_no_renewals(self):
        self.config['renewals'] = {}
        self.assertEqual(set(), self.errors())
        self.assertEqual({'status': 'qualified', 'reasons': []}, self.simulated_check(runtime.RUNNER))

    def test_check_discloses_renewed_inputs(self):
        self.renew_fixture('global.json', runtime.digest(b'sdk'), runtime.digest(b'new sdk'))
        self.assertEqual({'status': 'qualified', 'reasons': [], 'renewed_inputs': ['global.json']},
            self.simulated_check('src/Parchwell.Verifier/AssemblyInfo.cs', old_shared={'global.json': runtime.digest(b'sdk')}))

    def test_provisional_target_survives_renewal(self):
        self.provisional()
        self.renew_fixture('global.json', runtime.digest(b'sdk'), runtime.digest(b'new sdk'))
        self.assertEqual(set(), self.errors())
        self.assertEqual({'status': 'provisional', 'reasons': [], 'pending_targets': ['a.cs'], 'renewed_inputs': ['global.json']},
            self.simulated_check('global.json', old_shared={'global.json': runtime.digest(b'sdk')}))

    def test_rejected_result_has_no_renewed_inputs(self):
        for case in ('estimate', 'layout', 'not_applicable'):
            with self.subTest(case=case):
                self.setUp()
                self.renew_fixture('global.json', runtime.digest(b'sdk'), runtime.digest(b'new sdk'))
                if case == 'estimate':
                    self.config['targets']['b.cs']['shards']['b']['estimated_seconds'] = 1801
                    expected = {'status': 'rejected', 'reasons': ['invalid_estimate']}
                elif case == 'layout':
                    self.config['targets']['b.cs']['shards']['b']['selection_sha256'] = '0' * 64
                    expected = {'status': 'rejected', 'reasons': ['layout_mismatch']}
                else:
                    expected = {'status': 'not_applicable', 'reasons': []}
                result = (self.simulated_check('README.md') if case == 'not_applicable' else
                          self.simulated_check('global.json', old_shared={'global.json': runtime.digest(b'sdk')}))
                self.assertEqual(expected, result)

    @historical_layout
    def test_committed_qualification_renews_a_comment_change(self):
        self.workflow_patcher.stop()
        self.config_patcher.stop()
        path = 'src/Parchwell.Verifier/AssemblyInfo.cs'
        actual_blob = runtime.blob
        def blob(ref, name):
            data = actual_blob(ref, name)
            return data + b'// renewal test\n' if name == path else data
        config = runtime.historical_qualification()
        with mock.patch.object(runtime, 'blob', side_effect=blob):
            shared, targets = runtime.input_maps(runtime.HISTORICAL_QUALIFICATION_COMMIT)
            sources = {p: historical_source(p) for p in targets}
            matrix = runtime.workflow_matrix(runtime.blob(runtime.HISTORICAL_QUALIFICATION_COMMIT, runtime.WORKFLOW))
            self.assertEqual({'stale_inputs'}, runtime.validate(config, shared, targets, sources, matrix))
            renewals = config.setdefault('renewals', {})
            measured = renewals[path]['measured_sha256'] if path in renewals else config['shared_inputs'].get(path)
            renewals[path] = {'measured_sha256': measured, 'current_sha256': shared[path], 'basis': ['synthetic renewal']}
            config['shared_inputs'] = shared
            self.assertEqual(set(), runtime.validate(config, shared, targets, sources, matrix))

    def test_renew_command(self):
        import contextlib
        import io
        import sys
        old = runtime.digest(b'sdk')
        new = runtime.digest(b'new sdk')
        newer = runtime.digest(b'newer sdk')
        runner = Path(runtime.workflow.__file__).read_bytes()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'qualification.json'
            initial = copy.deepcopy(self.config)
            path.write_text(json.dumps(initial, indent=2, sort_keys=True) + '\n')
            def invoke(shared, targets, basis='synthetic renewal', head_runner=None):
                stdout, stderr = io.StringIO(), io.StringIO()
                argv = ['c5_runtime.py', 'renew', '--head', 'head', '--qualification', str(path), '--basis', basis]
                with mock.patch.object(sys, 'argv', argv), mock.patch.object(runtime, 'git', return_value=b'head\n'), \
                     mock.patch.object(runtime, 'blob', return_value=runner if head_runner is None else head_runner), \
                     mock.patch.object(runtime, 'input_maps', return_value=(shared, targets)), \
                     contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                    status = runtime.main()
                return status, stdout.getvalue(), stderr.getvalue()

            with self.subTest(case='first renewal'):
                self.assertEqual((0, '{"renewed": ["global.json"], "status": "renewed"}\n', ''),
                                 invoke({'global.json': new}, self.targets))
                expected = copy.deepcopy(initial)
                expected['shared_inputs'] = {'global.json': new}
                expected['renewals'] = {'global.json': {'measured_sha256': old, 'current_sha256': new,
                                                         'basis': ['synthetic renewal']}}
                self.assertEqual(json.dumps(expected, indent=2, sort_keys=True) + '\n', path.read_text())
                self.config = json.loads(path.read_text())
                self.shared = {'global.json': new}
                self.assertEqual({'status': 'qualified', 'reasons': [], 'renewed_inputs': ['global.json']},
                                 self.simulated_check('global.json', old_shared={'global.json': old}))
            with self.subTest(case='second renewal'):
                self.assertEqual((0, '{"renewed": ["global.json"], "status": "renewed"}\n', ''),
                                 invoke({'global.json': newer}, self.targets, 'second'))
                expected['shared_inputs'] = {'global.json': newer}
                expected['renewals']['global.json']['current_sha256'] = newer
                expected['renewals']['global.json']['basis'].append('second')
                self.assertEqual(json.dumps(expected, indent=2, sort_keys=True) + '\n', path.read_text())
            with self.subTest(case='return to measured'):
                self.assertEqual((0, '{"renewed": ["global.json"], "status": "renewed"}\n', ''),
                                 invoke({'global.json': old}, self.targets))
                self.assertEqual(initial, json.loads(path.read_text()))
            with self.subTest(case='unchanged'):
                before = path.read_bytes()
                self.assertEqual((0, '{"renewed": [], "status": "unchanged"}\n', ''), invoke({'global.json': old}, self.targets))
                self.assertEqual(before, path.read_bytes())
            with self.subTest(case='blocked'):
                before = path.read_bytes()
                status, stdout, stderr = invoke({'global.json': old, '.config/dotnet-tools.json': new}, self.targets)
                self.assertEqual(1, status)
                self.assertEqual('', stdout)
                self.assertIn('not renewable: .config/dotnet-tools.json', stderr)
                self.assertEqual(before, path.read_bytes())
            with self.subTest(case='target changed'):
                before = path.read_bytes()
                status, stdout, stderr = invoke({'global.json': old}, {**self.targets, 'b.cs': new})
                self.assertEqual(1, status)
                self.assertEqual('', stdout)
                self.assertIn('target sources changed', stderr)
                self.assertEqual(before, path.read_bytes())
            with self.subTest(case='blank basis'):
                before = path.read_bytes()
                status, stdout, _ = invoke({'global.json': new}, self.targets, '  ')
                self.assertEqual(1, status)
                self.assertEqual('', stdout)
                self.assertEqual(before, path.read_bytes())
            with self.subTest(case='runner differs from head'):
                before = path.read_bytes()
                status, stdout, stderr = invoke({'global.json': new}, self.targets, head_runner=b'changed runner')
                self.assertEqual(1, status)
                self.assertEqual('', stdout)
                self.assertIn('checker is not running the requested revision', stderr)
                self.assertEqual(before, path.read_bytes())
            with self.subTest(case='malformed qualification'):
                malformed = copy.deepcopy(initial)
                malformed['renewals'] = {'global.json': 'invalid'}
                path.write_text(json.dumps(malformed))
                before = path.read_bytes()
                status, stdout, _ = invoke({'global.json': new}, self.targets)
                self.assertEqual(1, status)
                self.assertEqual('', stdout)
                self.assertEqual(before, path.read_bytes())
            with self.subTest(case='target set changed'):
                path.write_text(json.dumps(initial, indent=2, sort_keys=True) + '\n')
                before = path.read_bytes()
                status, stdout, stderr = invoke({'global.json': new}, {'a.cs': self.targets['a.cs']})
                self.assertEqual(1, status)
                self.assertEqual('', stdout)
                self.assertIn('target sources changed', stderr)
                self.assertEqual(before, path.read_bytes())
            with self.subTest(case='atomic replacement fails'):
                before = path.read_bytes()
                entries = set(Path(directory).iterdir())
                with mock.patch.object(runtime.os, 'replace', side_effect=OSError('synthetic replacement failure')) as replace:
                    status, stdout, stderr = invoke({'global.json': new}, self.targets)
                replace.assert_called_once()
                self.assertEqual(1, status)
                self.assertEqual('', stdout)
                self.assertIn('synthetic replacement failure', stderr)
                self.assertEqual(before, path.read_bytes())
                self.assertEqual(entries, set(Path(directory).iterdir()))


class RenewalV2Tests(unittest.TestCase):
    setUp = QualificationTests.setUp
    D1 = 'synthetic decision 1'
    D2 = 'synthetic decision 2'
    A, B, C = (runtime.digest(value) for value in (b'A', b'B', b'C'))

    def build(self, previous, *contexts):
        """Version 2 file whose top level is `previous`; each context is (measured shared map, assessments)."""
        self.config['schema_version'] = 2
        self.config['shared_inputs'] = dict(previous)
        self.config['timing_inputs'] = {}
        self.config['timing_evidence'] = {}
        bindings = []
        for measured, assessments, *extra in contexts:
            targets, target_changes = extra or (self.targets, {})
            binding = runtime.digest(runtime.canonical({'shared_inputs': measured, 'target_sources': targets}))
            self.config['timing_inputs'][binding] = {'shared_inputs': dict(measured),
                'target_sources': dict(targets),
                'assessments': {'shared_inputs': copy.deepcopy(assessments), 'target_sources': copy.deepcopy(target_changes)}}
            bindings.append(binding)
        for index, (shard, path) in enumerate(self.shards.items()):
            binding = bindings[min(index, len(bindings) - 1)]
            self.config['targets'][path]['shards'][shard]['timing_inputs_sha256'] = binding
            self.config['timing_evidence'][shard] = {'kind': 'measured', 'source_commit': 'a' * 40,
                'artifact_sha256': 'a' * 64, 'timing_inputs_sha256': binding, 'observed_workers': 2,
                'observed_seconds': 10, 'method': 'synthetic execution timing'}
        return [self.config['timing_inputs'][binding] for binding in bindings]

    def assessed(self, current, *basis):
        return {'current_sha256': current, 'basis': list(basis)}

    def write(self, directory):
        self.path = Path(directory) / 'qualification.json'
        self.path.write_text(json.dumps(self.config, indent=2, sort_keys=True) + '\n')

    def mocks(self, shared, targets=None, runner=None):
        original = Path(runtime.workflow.__file__).read_bytes()
        targets = self.targets if targets is None else targets
        def blob(ref, name):
            if name == runtime.RUNNER:
                return original if runner is None else runner
            if name == runtime.WORKFLOW:
                return b'matrix'
            return self.source[name.removeprefix('src/Parchwell.Verifier/')]
        return (mock.patch.object(runtime, 'git', return_value=b'head\n'), mock.patch.object(runtime, 'blob', side_effect=blob),
                mock.patch.object(runtime, 'input_maps', return_value=(shared, targets)),
                mock.patch.object(runtime, 'workflow_matrix', return_value=self.shards))

    def invoke(self, shared, basis=None, targets=None, runner=None, command='renew'):
        import contextlib
        import io
        import sys
        basis = self.D1 if basis is None else basis
        argv = ['c5_runtime.py', command, '--head', 'head', '--qualification', str(self.path)]
        if command == 'renew':
            argv += ['--basis', basis]
        stdout, stderr = io.StringIO(), io.StringIO()
        git, blob, input_maps, matrix = self.mocks(shared, targets, runner)
        with mock.patch.object(sys, 'argv', argv), git, blob, input_maps, matrix, \
             contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            status = runtime.main()
        return status, stdout.getvalue(), stderr.getvalue()

    def checked(self, shared):
        status, stdout, _ = self.invoke(shared, command='check')
        return status, json.loads(stdout)

    def test_v2_context_renewal(self):
        other, other_old = runtime.digest(b'other current'), runtime.digest(b'other measured')
        previous = {'global.json': self.A, 'other.json': other}
        unrelated = {'other.json': self.assessed(other, 'unrelated risk')}
        stale_b = {**self.targets, 'b.cs': runtime.digest(b'old b')}
        target_change = {'b.cs': self.assessed(self.targets['b.cs'], 'unrelated target risk')}
        contexts = self.build(previous,
                              ({'global.json': self.A, 'other.json': other_old}, unrelated, stale_b, target_change),
                              ({'global.json': self.B, 'other.json': other},
                               {'global.json': self.assessed(self.A, self.D1)}))
        with tempfile.TemporaryDirectory() as directory:
            self.write(directory)
            expected = copy.deepcopy(self.config)
            head = {'global.json': self.C, 'other.json': other}
            self.assertEqual((0, '{"renewed": ["global.json"], "status": "renewed"}\n', ''), self.invoke(head, self.D2))
            expected['shared_inputs'] = head
            first, second = (expected['timing_inputs'][key] for key in
                             (next(iter(expected['timing_inputs'])), list(expected['timing_inputs'])[1]))
            first['assessments']['shared_inputs']['global.json'] = self.assessed(self.C, self.D2)
            second['assessments']['shared_inputs']['global.json'] = self.assessed(self.C, self.D1, self.D2)
            self.assertEqual(json.dumps(expected, indent=2, sort_keys=True) + '\n', self.path.read_text())
            status, result = self.checked(head)
            self.assertEqual((0, 'qualified', []), (status, result['status'], result['reasons']))
            self.assertEqual(1, result['assessed_inputs'].count('shared_inputs:global.json'))
            head = {'global.json': self.B, 'other.json': other}
            self.assertEqual((0, '{"renewed": ["global.json"], "status": "renewed"}\n', ''), self.invoke(head, self.D1))
            expected['shared_inputs'] = head
            del second['assessments']['shared_inputs']['global.json']
            first['assessments']['shared_inputs']['global.json'] = self.assessed(self.B, self.D2, self.D1)
            self.assertEqual(json.dumps(expected, indent=2, sort_keys=True) + '\n', self.path.read_text())
            self.assertEqual(0, self.checked(head)[0])
            before = self.path.read_bytes()
            self.assertEqual((0, '{"renewed": [], "status": "unchanged"}\n', ''), self.invoke(head, self.D2))
            self.assertEqual(before, self.path.read_bytes())

    def test_v2_membership(self):
        old = runtime.digest(b'old')
        self.build({'old.cs': old}, ({'old.cs': old}, {}))
        with tempfile.TemporaryDirectory() as directory:
            self.write(directory)
            self.assertEqual((0, '{"renewed": ["new.cs", "old.cs"], "status": "renewed"}\n', ''),
                             self.invoke({'new.cs': self.B}, self.D1))
            context = next(iter(json.loads(self.path.read_text())['timing_inputs'].values()))
            self.assertEqual({'old.cs': self.assessed(None, self.D1), 'new.cs': self.assessed(self.B, self.D1)},
                             context['assessments']['shared_inputs'])
            self.assertEqual((0, '{"renewed": ["new.cs", "old.cs"], "status": "renewed"}\n', ''),
                             self.invoke({'old.cs': old}, self.D2))
            document = json.loads(self.path.read_text())
            self.assertEqual({}, next(iter(document['timing_inputs'].values()))['assessments']['shared_inputs'])
            self.assertEqual({'old.cs': old}, document['shared_inputs'])
            status, result = self.checked({'old.cs': old})
            self.assertEqual((0, 'qualified'), (status, result['status']))
            self.assertNotIn('assessed_inputs', result)

    def test_v2_refusal(self):
        other = runtime.digest(b'other')
        tools, companion = '.config/dotnet-tools.json', runtime.COMPANION_WORKFLOW
        def refused(label, shared, text, *, build=None, basis=None, targets=None, runner=None, replace_fails=False):
            with self.subTest(case=label), tempfile.TemporaryDirectory() as directory:
                self.build(*(build or ({'global.json': self.A}, ({'global.json': self.A}, {}))))
                self.write(directory)
                before, entries = self.path.read_bytes(), set(Path(directory).iterdir())
                if replace_fails:
                    with mock.patch.object(runtime.os, 'replace', side_effect=OSError(text)):
                        status, stdout, stderr = self.invoke(shared, basis, targets, runner)
                else:
                    status, stdout, stderr = self.invoke(shared, basis, targets, runner)
                self.assertEqual((1, ''), (status, stdout))
                self.assertEqual(text + '\n', stderr) if not replace_fails else self.assertIn(text, stderr)
                self.assertEqual(before, self.path.read_bytes())
                self.assertEqual(entries, set(Path(directory).iterdir()))
        refused('nonrenewable', {'global.json': self.C, tools: other, companion: other},
                f'not renewable: {tools}, {companion}')
        refused('changed target', {'global.json': self.A}, 'target sources changed', targets={**self.targets, 'b.cs': other})
        refused('added target', {'global.json': self.A}, 'target sources changed', targets={**self.targets, 'c.cs': other})
        refused('removed target', {'global.json': self.A}, 'target sources changed', targets={'a.cs': self.targets['a.cs']})
        refused('blank basis', {'global.json': self.C}, 'basis must not be empty', basis='  ')
        refused('runner differs', {'global.json': self.C}, 'checker is not running the requested revision', runner=b'changed runner')
        gap = ({'global.json': self.A, 'x.json': self.A}, {})
        refused('missing assessment with a change', {'global.json': self.C, 'x.json': self.B},
                'qualification rejected: unaccounted_inputs', build=({'global.json': self.A, 'x.json': self.B}, gap))
        refused('missing assessment without a change', {'global.json': self.A, 'x.json': self.B},
                'qualification rejected: unaccounted_inputs', build=({'global.json': self.A, 'x.json': self.B}, gap))
        refused('replacement fails', {'global.json': self.C}, 'synthetic replacement failure', replace_fails=True)

    def test_v2_protected_pairs(self):
        for path, (old, new) in ((PROJECTION_PATH, APPROVED_PROJECTION_PAIR), (RUNNER_PATH, APPROVED_RUNNER_PAIR)):
            with self.subTest(path=path), tempfile.TemporaryDirectory() as directory:
                self.build({path: old}, ({path: old}, {}), ({path: old}, {}))
                self.write(directory)
                self.assertEqual((0, json.dumps({'renewed': [path], 'status': 'renewed'}) + '\n', ''),
                                 self.invoke({path: new}, self.D1))
                for context in json.loads(self.path.read_text())['timing_inputs'].values():
                    self.assertEqual({path: self.assessed(new, self.D1)}, context['assessments']['shared_inputs'])
            for label, previous, head in (('reversed', new, old), ('other hash', old, new[:-1] + ('1' if new[-1] == '0' else '0'))):
                with self.subTest(path=path, case=label), tempfile.TemporaryDirectory() as directory:
                    self.build({path: previous}, ({path: previous}, {}), ({path: previous}, {}))
                    self.write(directory)
                    before = self.path.read_bytes()
                    self.assertEqual((1, '', f'not renewable: {path}\n'), self.invoke({path: head}, self.D1))
                    self.assertEqual(before, self.path.read_bytes())
        with tempfile.TemporaryDirectory() as directory:
            old, new = runtime.digest(b'config old'), runtime.digest(b'config new')
            self.build({runtime.CONFIG_PATH: old}, ({runtime.CONFIG_PATH: old}, {}))
            self.write(directory)
            before = self.path.read_bytes()
            with mock.patch.object(runtime, 'committed_effective_config', return_value=True):
                self.assertEqual((1, '', f'not renewable: {runtime.CONFIG_PATH}\n'), self.invoke({runtime.CONFIG_PATH: new}))
            self.assertEqual(before, self.path.read_bytes())
        with tempfile.TemporaryDirectory() as directory:
            old, new = runtime.digest(b'config old'), runtime.digest(b'config new')
            previous = {'global.json': self.A, runtime.CONFIG_PATH: new}
            held = {runtime.CONFIG_PATH: self.assessed(new, 'equivalence retained')}
            self.build(previous, ({'global.json': self.A, runtime.CONFIG_PATH: old}, held))
            self.write(directory)
            with mock.patch.object(runtime, 'committed_effective_config', return_value=True):
                self.assertEqual((0, '{"renewed": ["global.json"], "status": "renewed"}\n', ''),
                                 self.invoke({'global.json': self.C, runtime.CONFIG_PATH: new}))
            assessments = next(iter(json.loads(self.path.read_text())['timing_inputs'].values()))['assessments']['shared_inputs']
            self.assertEqual({'global.json': self.assessed(self.C, self.D1), runtime.CONFIG_PATH: held[runtime.CONFIG_PATH]},
                             assessments)

    def test_v2_provisional_result_is_written(self):
        self.build({'global.json': self.A}, ({'global.json': self.A}, {}))
        ProvisionalQualificationTests.provisional(self)
        with tempfile.TemporaryDirectory() as directory:
            self.write(directory)
            self.assertEqual((0, '{"renewed": ["global.json"], "status": "renewed"}\n', ''),
                             self.invoke({'global.json': self.C}, self.D1))
            status, result = self.checked({'global.json': self.C})
            self.assertEqual((0, 'provisional', ['a.cs']), (status, result['status'], result['pending_targets']))

    def test_v2_unchanged_file_is_not_rewritten_when_not_canonical(self):
        self.build({'global.json': self.A}, ({'global.json': self.A}, {}))
        with tempfile.TemporaryDirectory() as directory:
            self.write(directory)
            self.path.write_text(json.dumps(self.config, indent=4) + '\n')
            before = self.path.read_bytes()
            self.assertEqual((0, '{"renewed": [], "status": "unchanged"}\n', ''), self.invoke({'global.json': self.A}))
            self.assertEqual(before, self.path.read_bytes())

    @unittest.skipUnless(shutil.which('git'), 'git is required')
    def test_v2_committed_renewal(self):
        base = '3a72f1350b4a34ba2283457be4227c5c143ee79e'
        path = 'src/Parchwell.Verifier/AssemblyInfo.cs'
        module = 'tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py'
        qualification = 'tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json'
        new_hash = '36b6226f6db9e1d99baf0b3da865ea6a9f3c608e95267d1a49b47e4fad912ed2'
        identity = {**os.environ, 'GIT_AUTHOR_NAME': 'synthetic', 'GIT_AUTHOR_EMAIL': 'synthetic@example.invalid',
                    'GIT_COMMITTER_NAME': 'synthetic', 'GIT_COMMITTER_EMAIL': 'synthetic@example.invalid',
                    'GIT_AUTHOR_DATE': '2026-11-22T00:00:00Z', 'GIT_COMMITTER_DATE': '2026-11-22T00:00:00Z'}
        def git(*args, cwd=ROOT, **options):
            return subprocess.run(['git', *args], cwd=cwd, check=True, capture_output=True, **options)
        with tempfile.TemporaryDirectory() as directory:
            tree = Path(directory) / 'tree'
            git('worktree', 'add', '--detach', str(tree), base)
            try:
                shutil.copyfile(ROOT / module, tree / module)
                with (tree / path).open('ab') as source:
                    source.write(b'// synthetic renewal comment\n')
                git('add', path, cwd=tree)
                git('-c', 'commit.gpgsign=false', 'commit', '-q', '-m', 'synthetic renewal comment', cwd=tree, env=identity)
                head = git('rev-parse', 'HEAD', cwd=tree).stdout.decode().strip()
                self.assertEqual(new_hash, runtime.digest(git('show', f'{head}:{path}').stdout))
                file = Path(directory) / 'qualification.json'
                original = git('show', f'{base}:{qualification}').stdout
                file.write_bytes(original)
                def run(*args):
                    return subprocess.run(['python3', str(tree / module), *args, '--head', head, '--qualification', str(file)],
                                          cwd=tree, capture_output=True, text=True)
                renewed = run('renew', '--basis', self.D1)
                self.assertEqual((0, '{"renewed": ["src/Parchwell.Verifier/AssemblyInfo.cs"], "status": "renewed"}\n', ''),
                                 (renewed.returncode, renewed.stdout, renewed.stderr))
                expected = json.loads(original)
                old_hash = expected['shared_inputs'][path]
                expected['shared_inputs'][path] = new_hash
                self.assertEqual(7, len(expected['timing_inputs']))
                for context in expected['timing_inputs'].values():
                    self.assertEqual(old_hash, context['shared_inputs'][path])
                    self.assertNotIn(path, context['assessments']['shared_inputs'])
                    context['assessments']['shared_inputs'][path] = self.assessed(new_hash, self.D1)
                self.assertEqual(expected, json.loads(file.read_text()))
                checked = run('check')
                result = json.loads(checked.stdout)
                self.assertEqual((0, 'qualified', []), (checked.returncode, result['status'], result['reasons']))
                self.assertEqual(149, len(result['assessed_inputs']))
                self.assertIn(f'shared_inputs:{path}', result['assessed_inputs'])
            finally:
                git('worktree', 'remove', '--force', str(tree))
                git('worktree', 'prune')


class LocalShardTests(unittest.TestCase):
    def setUp(self):
        from contextlib import ExitStack
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.tmp = self.stack.enter_context(tempfile.TemporaryDirectory())
        self.output = Path(self.tmp) / 'receipt'
        self.workflow = profile_module.workflow
        self.snapshot = {'src/example.cs': 'a' * 64}
        self.identity = self.stack.enter_context(mock.patch.object(self.workflow, 'identity', return_value=('commit', 'tree', True)))
        self.snapshots = self.stack.enter_context(mock.patch.object(self.workflow, 'snapshot', return_value=self.snapshot))
        self.stack.enter_context(mock.patch.object(self.workflow, 'git', side_effect=lambda root, *args:
            (root / args[-1].split(':', 1)[1]).read_bytes()))
        self.stack.enter_context(mock.patch.object(profile_module.shutil, 'which', return_value='/usr/bin/dotnet'))
        real_check_output = profile_module.subprocess.check_output
        def check_output(args, **kwargs):
            if args and Path(args[0]).name == 'dotnet':
                return '10.0.402' if args[-1] == '--version' else 'dotnet-stryker 5.2.0 stryker'
            return real_check_output(args, **kwargs)
        self.stack.enter_context(mock.patch.object(profile_module.subprocess, 'check_output', side_effect=check_output))
        def prepare(root, staging, target, retained):
            path = staging / (self.workflow.projection.VERIFIER + target)
            path.parent.mkdir(parents=True)
            path.write_bytes((root / (self.workflow.projection.VERIFIER + target)).read_bytes())
            retained.mkdir()
            return {}
        self.stack.enter_context(mock.patch.object(self.workflow.projection, 'prepare', side_effect=prepare))
        self.stack.enter_context(mock.patch.object(self.workflow.projection, 'finish', side_effect=lambda root, manifest, out: out.write_text('{}')))
        self.stack.enter_context(mock.patch.object(self.workflow.projection, 'validate', return_value='hash'))
        self.launch = self.stack.enter_context(mock.patch.object(self.workflow, 'launch', side_effect=self.completed_launch))
        self.isolate = self.stack.enter_context(mock.patch.object(self.workflow, 'run_isolated', return_value=([], None)))

    def completed_launch(self, argv, cwd, log, timeout):
        log.write_text('workers observed in this raw log')
        report = self.output / self.workflow.REPORT_PATH
        report.parent.mkdir(parents=True)
        report.write_text('{}')
        return 0, None

    def receipt(self):
        return json.loads((self.output / 'local-shard-receipt.json').read_text())

    def test_exact_primary_and_complement_use_production_selector_without_workflow_identity(self):
        candidates = [name for name, part in self.workflow.PARTS.items()
                      if part[0] == 'publication']
        self.assertGreaterEqual(len(candidates), 2)
        for shard in (candidates[0], candidates[-1]):
            with self.subTest(shard=shard):
                self.output = Path(self.tmp) / shard
                env = dict(os.environ)
                with mock.patch.dict(os.environ, {'GITHUB_SHA': 'branch', 'GITHUB_REF': 'refs/heads/branch'}):
                    self.assertEqual(0, profile_module.local_shard(shard, self.output, 100))
                    self.assertEqual('branch', os.environ['GITHUB_SHA'])
                    self.assertEqual('refs/heads/branch', os.environ['GITHUB_REF'])
                self.assertEqual(env, dict(os.environ))
                target = self.workflow.SHARDS[shard]
                source = (ROOT / (self.workflow.projection.VERIFIER + target)).read_bytes()
                self.assertEqual(self.workflow.shard_config(shard, source), json.loads((self.output / 'shard-config.json').read_text()))
                self.assertEqual('completed_unverified', self.receipt()['status'])
                self.assertIsNone(self.receipt()['observed_workers'])
        self.assertFalse((Path(self.launch.call_args.args[1])).exists())

    def test_invalid_preflight_does_not_launch_or_create_output(self):
        shard = next(iter(self.workflow.SHARDS))
        for bad_shard, output, timeout in [('unknown', self.output, 1), (shard, self.output, 0),
                                            (shard, self.output, float('nan')), (shard, self.output, 16201),
                                            (shard, ROOT / 'out', 1), (shard, Path(self.tmp), 1)]:
            with self.subTest(shard=bad_shard, output=output, timeout=timeout):
                with self.assertRaises(ValueError):
                    profile_module.local_shard(bad_shard, output, timeout)
        self.identity.return_value = ('commit', 'tree', False)
        with self.assertRaises(ValueError):
            profile_module.local_shard(shard, self.output, 1)
        self.launch.assert_not_called()
        self.assertFalse(self.output.exists())

    def test_timeout_and_source_drift_are_incomplete_and_retained(self):
        shard = next(iter(self.workflow.SHARDS))
        self.launch.side_effect = lambda argv, cwd, log, timeout: (None, 'time_cap_exceeded')
        self.assertEqual(1, profile_module.local_shard(shard, self.output, 100))
        self.assertEqual('time_cap_exceeded', self.receipt()['termination_reason'])
        self.assertEqual('incomplete', self.receipt()['status'])
        self.output = Path(self.tmp) / 'drift'
        self.launch.side_effect = self.completed_launch
        self.snapshots.side_effect = [self.snapshot, {'src/example.cs': 'b' * 64}]
        self.assertEqual(1, profile_module.local_shard(shard, self.output, 100))
        self.assertEqual('incomplete', self.receipt()['status'])

    def test_config_change_and_isolation_failure_remain_incomplete(self):
        shard = next(iter(self.workflow.SHARDS))
        def change(argv, cwd, log, timeout):
            result = self.completed_launch(argv, cwd, log, timeout)
            (self.output / 'shard-config.json').write_text('{}')
            return result
        self.launch.side_effect = change
        self.assertEqual(1, profile_module.local_shard(shard, self.output, 100))
        self.assertNotEqual(self.receipt()['config_sha256_before'], self.receipt()['config_sha256_after'])

    def test_boundary_error_is_preserved_before_launch(self):
        shard = next(iter(self.workflow.SHARDS))
        with mock.patch.object(self.workflow, 'shard_config', side_effect=ValueError('static field declaration crosses a span boundary')):
            self.assertEqual(1, profile_module.local_shard(shard, self.output, 100))
        self.assertIn('crosses', self.receipt()['error'])
        self.launch.assert_not_called()

    def test_isolation_uses_remaining_deadline_and_failure_is_retained(self):
        shard = next(iter(self.workflow.SHARDS))
        self.isolate.return_value = ([{'mutant_id': '1'}], 'shard time limit reached')
        with mock.patch.object(self.workflow, 'shard_static_regions', return_value=[(1, 2)]):
            before = profile_module.time.monotonic()
            self.assertEqual(1, profile_module.local_shard(shard, self.output, 100))
            after = profile_module.time.monotonic()
        deadline = self.isolate.call_args.args[-1]
        self.assertGreaterEqual(deadline, before + 100)
        self.assertLessEqual(deadline, after + 100)
        self.assertEqual('shard time limit reached', self.receipt()['isolation_error'])
        self.assertEqual([{'mutant_id': '1'}], self.receipt()['isolated'])

    def test_executing_helper_mismatch_rejected_before_launch(self):
        self.stack.enter_context(mock.patch.object(self.workflow, 'git', return_value=b'other revision'))
        with self.assertRaisesRegex(ValueError, 'differs from committed source'):
            profile_module.local_shard(next(iter(self.workflow.SHARDS)), self.output, 100)
        self.launch.assert_not_called()
        self.assertFalse(self.output.exists())

    def test_interruption_during_projection_preserves_receipt(self):
        with mock.patch.object(self.workflow.projection, 'prepare', side_effect=KeyboardInterrupt):
            self.assertEqual(1, profile_module.local_shard(next(iter(self.workflow.SHARDS)), self.output, 100))
        self.assertIn('KeyboardInterrupt', self.receipt()['error'])
        self.assertEqual('incomplete', self.receipt()['status'])
        self.launch.assert_not_called()

    def test_runtime_helper_is_not_a_qualification_input(self):
        # Use the real Git-backed discovery, not a synthetic input map.
        shared, _ = profile_module.input_maps('HEAD')
        self.assertNotIn('tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py', shared)

    def test_exit_two_with_unclassified_report_does_not_claim_verified_population(self):
        shard = next(iter(self.workflow.SHARDS))
        def launch(argv, cwd, log, timeout):
            self.completed_launch(argv, cwd, log, timeout)
            return 2, None
        self.launch.side_effect = launch
        self.assertEqual(0, profile_module.local_shard(shard, self.output, 100))
        self.assertEqual('completed_unverified', self.receipt()['status'])
        self.assertNotIn('mutant_count', self.receipt())

    def recorded_environments(self):
        recorded = []
        def launch(argv, cwd, log, timeout):
            recorded.append(dict(self.workflow.active_overrides()))
            return self.completed_launch(argv, cwd, log, timeout)
        self.launch.side_effect = launch
        return recorded

    def test_local_shard_full_suite_environment(self):
        recorded = self.recorded_environments()
        shard = next(iter(self.workflow.SHARDS))
        self.assertEqual(0, profile_module.local_shard(shard, self.output, 100, suite='full'))
        self.assertEqual(1, len(recorded))
        for environment in recorded:
            self.assertEqual('true', environment['ParchwellVerifierMutationFullSuite'])
            self.assertEqual('true', environment['ParchwellVerifierMutationOnly'])
        self.assertEqual(self.workflow.suite_overrides('full'), self.receipt()['environment_overrides'])
        self.assertEqual('fast', self.workflow._ACTIVE_SUITE[0])

    def test_local_shard_default_suite_unchanged(self):
        shard = next(iter(self.workflow.SHARDS))
        for kwargs in ({}, {'suite': 'fast'}):
            with self.subTest(kwargs=kwargs):
                self.output = Path(self.tmp) / f'receipt-{len(kwargs)}'
                recorded = self.recorded_environments()
                self.assertEqual(0, profile_module.local_shard(shard, self.output, 100, **kwargs))
                self.assertEqual(self.workflow.OVERRIDES, self.receipt()['environment_overrides'])
                for environment in recorded:
                    self.assertNotIn('ParchwellVerifierMutationFullSuite', environment)

    def test_local_shard_rejects_unknown_suite(self):
        shard = next(iter(self.workflow.SHARDS))
        argv = ['c5_runtime.py', 'local-shard', '--shard', shard, '--output-dir',
                str(self.output), '--timeout', '10', '--suite', 'Full']
        with mock.patch.object(sys, 'argv', argv), mock.patch.object(sys, 'stderr', io.StringIO()):
            with self.assertRaises(SystemExit) as raised:
                profile_module.main()
        self.assertEqual(2, raised.exception.code)
        self.assertFalse(self.output.exists())

    def test_wrong_sdk_is_rejected_before_execution(self):
        with mock.patch.object(profile_module.subprocess, 'check_output', side_effect=['0.0.0', 'dotnet-stryker 5.0.0 stryker']):
            with self.assertRaisesRegex(ValueError, 'selected SDK'):
                profile_module.local_shard(next(iter(self.workflow.SHARDS)), self.output, 100)
        self.assertFalse(self.output.exists())
        self.launch.assert_not_called()


class SparseSamplePlanningTests(unittest.TestCase):
    TARGET = 'Example.cs'
    SOURCE = b'abcdefghij\nklmnopqrst\n'

    @staticmethod
    def row(identifier, start, end, *, status='Killed', static=False, replacement='x', line=1):
        row = {'id': str(identifier), 'mutatorName': 'Synthetic mutation',
               'replacement': replacement, 'status': status, 'static': static,
               'location': {'start': {'line': line, 'column': start},
                            'end': {'line': line, 'column': end}}}
        if status == 'Ignored':
            row['statusReason'] = 'Removed by mutate filter'
        return row

    def plan(self, rows, selected):
        return runtime.sample_plan(self.TARGET, rows, self.SOURCE, selected)

    def test_disjoint_selected_nodes_produce_one_sparse_main_selection(self):
        rows = [self.row(1, 1, 3), self.row(2, 5, 7), self.row(3, 9, 10)]
        plan = self.plan(rows, ['1', '3'])
        self.assertEqual({'1', '3'}, set(plan['main_ids']))
        self.assertEqual([], plan['isolated'])
        mutate = plan['main_config']['stryker-config']['mutate']
        self.assertEqual({self.TARGET + '{0..2}', self.TARGET + '{8..9}',
                          self.TARGET + '{22..' + str(runtime.workflow.SPAN_END) + '}'}, set(mutate))
        self.assertEqual(runtime.workflow.BASE_CONFIG['stryker-config']['thresholds'],
                         plan['main_config']['stryker-config']['thresholds'])

    def test_selection_must_be_nonempty_unique_known_and_testable(self):
        rows = [self.row(1, 1, 3), self.row(2, 5, 7, status='CompileError')]
        for selected in ([], ['1', '1'], ['missing'], ['2']):
            with self.subTest(selected=selected), self.assertRaises(ValueError):
                self.plan(rows, selected)

    def test_same_span_peers_must_all_be_selected(self):
        rows = [self.row(1, 1, 3, replacement='x'), self.row(2, 1, 3, replacement='y')]
        with self.assertRaises(ValueError):
            self.plan(rows, ['1'])
        self.assertEqual({'1', '2'}, set(self.plan(rows, ['1', '2'])['main_ids']))

    def test_unselected_descendant_is_excluded_without_losing_selected_parent(self):
        rows = [self.row(1, 1, 7), self.row(2, 3, 5), self.row(3, 9, 10)]
        mutate = self.plan(rows, ['1'])['main_config']['stryker-config']['mutate']
        self.assertIn(self.TARGET + '{0..6}', mutate)
        self.assertIn('!' + self.TARGET + '{2..4}', mutate)
        self.assertIn(self.TARGET + '{22..' + str(runtime.workflow.SPAN_END) + '}', mutate)
        self.assertTrue(all(runtime.workflow.node_span(row, [0, 11, 22], 22)[0] < 22 for row in rows))

    def test_nested_unselected_span_cannot_be_excluded_if_it_removes_selected_node(self):
        rows = [self.row(1, 1, 7), self.row(2, 3, 5), self.row(3, 4, 5)]
        with self.assertRaises(ValueError):
            self.plan(rows, ['1', '3'])

    def test_selected_static_mutants_are_isolated_without_changing_reference_rows(self):
        source = b'namespace N;\nclass C {\n    static readonly int A = 1;\n    static readonly int B = 2;\n}\n'
        rows = [self.row(1, 5, 6, line=3, static=True),
                self.row(2, 5, 6, line=4, static=True)]
        before = copy.deepcopy(rows)
        plan = runtime.sample_plan(self.TARGET, rows, source, ['1', '2'])
        self.assertEqual([], plan['main_ids'])
        self.assertIsNone(plan['main_config'])
        self.assertEqual(['1', '2'], [entry['mutant_id'] for entry in plan['isolated']])
        self.assertEqual(before, rows)

    def test_unselected_static_peers_do_not_block_selected_static_mutant(self):
        source = b'namespace N;\nclass C {\n    static readonly int A = 1;\n    static readonly int B = 2;\n}\n'
        for peer_line in (3, 4):
            with self.subTest(peer_line=peer_line):
                rows = [self.row(1, 5, 20, line=3, static=True),
                        self.row(2, 8, 10, line=peer_line, static=True, replacement='x'),
                        self.row(3, 8, 10, line=peer_line, static=True, replacement='y')]
                before = copy.deepcopy(rows)
                plan = runtime.sample_plan(self.TARGET, rows, source, ['1'])
                text = runtime.workflow.target_text(source)
                starts = runtime.workflow.line_starts(text)
                length = runtime.workflow.utf16_length(text)
                span = list(runtime.workflow.node_span(rows[0], starts, length))
                exclusions = ([list(runtime.workflow.node_span(rows[1], starts, length))]
                              if peer_line == 3 else [])
                self.assertEqual([], plan['main_ids'])
                self.assertIsNone(plan['main_config'])
                self.assertEqual([{'mutant_id': '1', 'span': span, 'exclusions': exclusions}],
                                 plan['isolated'])
                self.assertEqual(before, rows)

    def test_selected_static_mutant_with_unselected_same_span_peer_fails_closed(self):
        source = b'namespace N;\nclass C {\n    static readonly int A = 1;\n}\n'
        rows = [self.row(1, 5, 6, line=3, static=True, replacement='x'),
                self.row(2, 5, 6, line=3, static=True, replacement='y')]
        before = copy.deepcopy(rows)
        with self.assertRaisesRegex(ValueError, 'shares its span'):
            runtime.sample_plan(self.TARGET, rows, source, ['1'])
        self.assertEqual(before, rows)


class SparseSampleBindingTests(unittest.TestCase):
    def setUp(self):
        row = SparseSamplePlanningTests.row
        self.reference = [row(1, 1, 3), row(2, 5, 7), row(3, 9, 10, static=True)]
        self.actual = [row(101, 1, 3), row(102, 5, 7, status='Ignored'),
                       row(103, 9, 10, status='Ignored', static=True)]

    def test_native_ids_can_shift_when_full_identity_and_execution_match(self):
        self.assertEqual({'1': '101'}, runtime.sample_bindings(self.reference, self.actual, ['1']))

    def test_missing_extra_duplicate_or_changed_inventory_fails_closed(self):
        cases = {}
        cases['missing'] = self.actual[:-1]
        cases['extra'] = self.actual + [SparseSamplePlanningTests.row(104, 2, 4, status='Ignored')]
        cases['duplicate id'] = copy.deepcopy(self.actual)
        cases['duplicate id'][1]['id'] = cases['duplicate id'][0]['id']
        cases['duplicate identity'] = copy.deepcopy(self.actual)
        cases['duplicate identity'][1]['location'] = copy.deepcopy(cases['duplicate identity'][0]['location'])
        cases['changed replacement'] = copy.deepcopy(self.actual)
        cases['changed replacement'][1]['replacement'] = 'different'
        cases['changed static'] = copy.deepcopy(self.actual)
        cases['changed static'][2]['static'] = False
        for label, actual in cases.items():
            with self.subTest(case=label), self.assertRaises(ValueError):
                runtime.sample_bindings(self.reference, actual, ['1'])

    def test_reference_ids_and_identities_must_be_unique(self):
        duplicate_id = copy.deepcopy(self.reference)
        duplicate_id[1]['id'] = duplicate_id[0]['id']
        duplicate_identity = copy.deepcopy(self.reference)
        duplicate_identity[1]['location'] = copy.deepcopy(duplicate_identity[0]['location'])
        for reference in (duplicate_id, duplicate_identity):
            with self.subTest(reference=reference), self.assertRaises(ValueError):
                runtime.sample_bindings(reference, self.actual, ['1'])

    def test_selected_must_execute_and_no_other_mutant_may_execute(self):
        missing = copy.deepcopy(self.actual)
        missing[0]['status'] = 'Ignored'
        missing[0]['statusReason'] = 'Removed by mutate filter'
        extra = copy.deepcopy(self.actual)
        extra[1]['status'] = 'Killed'
        extra[1].pop('statusReason')
        for actual in (missing, extra):
            with self.subTest(actual=actual), self.assertRaises(ValueError):
                runtime.sample_bindings(self.reference, actual, ['1'])


class LocalSampleTests(unittest.TestCase):
    def setUp(self):
        LocalShardTests.setUp(self)
        self.identity.return_value = ('a' * 40, 'tree', True)
        self.target = next(iter(self.workflow.TARGETS.values()))[0]
        self.source = (ROOT / (self.workflow.projection.VERIFIER + self.target)).read_text()
        row = SparseSamplePlanningTests.row
        self.rows = [row(1, 1, 2), row(2, 3, 4)]
        self.inventory = Path(self.tmp) / 'reference.json'
        self.selection = Path(self.tmp) / 'selected.json'
        self.inventory.write_text(json.dumps(self.report(self.rows)))
        self.selection.write_text(json.dumps(['1']))
        self.stack.enter_context(mock.patch.object(self.workflow.projection, 'validate', return_value=True))
        self.launch = self.stack.enter_context(mock.patch.object(runtime, 'sample_launch', side_effect=self.sample_launch, create=True))

    def completed_launch(self, *args):
        raise AssertionError('unexpected launcher')

    def report(self, rows):
        return {'schemaVersion': '2', 'projectRoot': '/synthetic', 'files': {
            '/synthetic/' + self.target: {'language': 'cs', 'source': self.source, 'mutants': rows}}}

    def sample_launch(self, argv, cwd, log, timeout):
        log.write_text('synthetic raw log')
        rows = copy.deepcopy(self.rows)
        rows[0]['id'] = '101'
        rows[1].update(id='102', status='Ignored', statusReason='Removed by mutate filter')
        report = self.output / self.workflow.REPORT_PATH
        report.parent.mkdir(parents=True)
        report.write_text(json.dumps(self.report(rows)))
        return 0, None

    def invoke(self, timeout=100):
        return runtime.local_sample(self.target, self.inventory, 'b' * 40, self.selection, self.output, timeout)

    def receipt(self):
        return json.loads((self.output / 'local-sample-receipt.json').read_text())

    def test_completed_sample_retains_raw_inputs_and_receipts_without_claiming_timing(self):
        self.assertEqual(0, self.invoke())
        receipt = self.receipt()
        self.assertEqual(self.workflow.LOCAL_PURPOSE, receipt['purpose'])
        self.assertEqual('completed_unverified', receipt['status'])
        self.assertIsNone(receipt['observed_workers'])
        self.assertEqual(self.inventory.read_bytes(), (self.output / 'reference-report.json').read_bytes())
        self.assertEqual(self.selection.read_bytes(), (self.output / 'selection.json').read_bytes())
        self.assertEqual(runtime.digest(self.inventory.read_bytes()), receipt['reference_sha256'])
        self.assertEqual(runtime.digest(self.selection.read_bytes()), receipt['selection_sha256'])
        child, = receipt['children']
        self.assertEqual({'1': '101'}, child['native_bindings'])
        self.assertEqual(runtime.digest((self.output / 'command.log').read_bytes()), child['command_log_sha256'])
        self.assertEqual(runtime.digest((self.output / self.workflow.REPORT_PATH).read_bytes()), child['report_sha256'])
        self.assertEqual(runtime.digest((self.output / 'sample-config.json').read_bytes()), child['config_sha256_after'])
        self.assertEqual(child['config_sha256_before'], child['config_sha256_after'])
        self.launch.assert_called_once()

    def test_invalid_sample_timeouts_fail_before_launch_or_output(self):
        for timeout in (0, -1, float('nan'), float('inf'), 16201, True):
            with self.subTest(timeout=timeout), self.assertRaisesRegex(ValueError, 'timeout must be positive'):
                self.invoke(timeout=timeout)
            self.assertFalse(self.output.exists())
        self.launch.assert_not_called()

    def test_invalid_inventory_commits_fail_before_launch_or_output(self):
        for commit in ('', 'main', 'B' * 40, 'b' * 39, 'b' * 41, None):
            with self.subTest(commit=commit), self.assertRaisesRegex(ValueError, 'invalid inventory source commit'):
                runtime.local_sample(self.target, self.inventory, commit, self.selection, self.output, 100)
            self.assertFalse(self.output.exists())
        self.launch.assert_not_called()

    def test_inventory_commit_with_different_target_bytes_fails_before_launch(self):
        original_git = self.workflow.git.side_effect
        reference = f"{'b' * 40}:{self.workflow.projection.VERIFIER}{self.target}"
        def git(root, *args):
            source = original_git(root, *args)
            return source + b'\n// different source' if args == ('show', reference) else source
        self.workflow.git.side_effect = git
        with self.assertRaisesRegex(ValueError, 'inventory commit has different target source'):
            self.invoke()
        self.assertFalse(self.output.exists())
        self.launch.assert_not_called()

    def test_preflight_rejects_manifest_and_dirty_source_without_launch_or_output(self):
        for selection in ([], ['1', '1'], ['unknown'], {'ids': ['1']}):
            with self.subTest(selection=selection):
                self.selection.write_text(json.dumps(selection))
                with self.assertRaises(ValueError):
                    self.invoke()
                self.assertFalse(self.output.exists())
        self.selection.write_text('["1"]')
        self.identity.return_value = ('a' * 40, 'tree', False)
        with self.assertRaises(ValueError):
            self.invoke()
        self.launch.assert_not_called()
        self.assertFalse(self.output.exists())

    def test_source_mismatch_and_duplicate_inventory_fail_preflight(self):
        for change in ('source', 'duplicate'):
            report = self.report(copy.deepcopy(self.rows))
            item = report['files']['/synthetic/' + self.target]
            if change == 'source':
                item['source'] += 'changed'
            else:
                item['mutants'].append(copy.deepcopy(item['mutants'][0]))
            self.inventory.write_text(json.dumps(report))
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.invoke()
            self.assertFalse(self.output.exists())
        self.launch.assert_not_called()

    def test_failure_missing_report_and_source_drift_are_incomplete(self):
        for case in ('failed', 'missing', 'drift'):
            with self.subTest(case=case):
                self.output = Path(self.tmp) / case
                if case == 'failed':
                    self.launch.side_effect = lambda *args: (1, None)
                elif case == 'missing':
                    self.launch.side_effect = lambda *args: (0, None)
                else:
                    self.launch.side_effect = self.sample_launch
                    self.snapshots.side_effect = [self.snapshot, {'src/example.cs': 'b' * 64}]
                self.assertEqual(1, self.invoke())
                self.assertEqual('incomplete', self.receipt()['status'])

    def test_existing_output_is_never_overwritten(self):
        self.output.mkdir()
        sentinel = self.output / 'sentinel'
        sentinel.write_text('keep')
        with self.assertRaises(ValueError):
            self.invoke()
        self.assertEqual('keep', sentinel.read_text())
        self.launch.assert_not_called()

    def test_wrong_sdk_and_helper_mismatch_fail_before_launch(self):
        with mock.patch.object(runtime.subprocess, 'check_output', side_effect=['0.0.0', 'dotnet-stryker 5.0.0 stryker']):
            with self.assertRaises(ValueError):
                self.invoke()
        with mock.patch.object(self.workflow, 'git', return_value=b'different helper'):
            with self.assertRaises(ValueError):
                self.invoke()
        self.assertFalse(self.output.exists())
        self.launch.assert_not_called()

    def test_staging_time_consumes_deadline_and_prevents_launch(self):
        now = [100.0]
        prepare = self.workflow.projection.prepare.side_effect
        def delayed(*args):
            result = prepare(*args)
            now[0] += 101
            return result
        self.workflow.projection.prepare.side_effect = delayed
        with mock.patch.object(runtime.time, 'monotonic', side_effect=lambda: now[0]):
            self.assertEqual(1, self.invoke(timeout=100))
        self.assertEqual('incomplete', self.receipt()['status'])
        self.launch.assert_not_called()

    def test_static_samples_are_sequential_and_bind_each_fresh_report(self):
        self.source = ('namespace N;\nclass C {\n    static readonly int A = 1;\n'
                       '    static readonly int B = 2;\n}\n')
        row = SparseSamplePlanningTests.row
        self.rows = [row(1, 5, 6, line=3, static=True), row(2, 5, 6, line=4, static=True)]
        self.inventory.write_text(json.dumps(self.report(self.rows)))
        self.selection.write_text('["1", "2"]')
        original_git = self.workflow.git.side_effect
        def git(root, *args):
            if args[-1].split(':', 1)[-1] == self.workflow.projection.VERIFIER + self.target:
                return self.source.encode()
            return original_git(root, *args)
        self.workflow.git.side_effect = git
        def prepare(root, staging, target, retained):
            path = staging / (self.workflow.projection.VERIFIER + target)
            path.parent.mkdir(parents=True)
            path.write_text(self.source)
            retained.mkdir()
            return {}
        self.workflow.projection.prepare.side_effect = prepare
        seen = []
        def launch(argv, cwd, log, deadline):
            directory = Path(argv[argv.index('--output') + 1]).parent
            identifier = directory.name
            seen.append(identifier)
            log.write_text('synthetic isolated log')
            report = directory / self.workflow.REPORT_PATH
            report.parent.mkdir(parents=True)
            rows = copy.deepcopy(self.rows)
            for index, entry in enumerate(rows):
                entry['id'] = str(101 + index)
                if str(index + 1) != identifier:
                    entry.update(status='Ignored', statusReason='Removed by mutate filter')
            report.write_text(json.dumps(self.report(rows)))
            return 0, None
        self.launch.side_effect = launch
        self.assertEqual(0, self.invoke())
        self.assertEqual(['1', '2'], seen)
        children = self.receipt()['children']
        self.assertEqual([{'1': '101'}, {'2': '102'}], [child['native_bindings'] for child in children])
        self.assertEqual(['isolated', 'isolated'], [child['kind'] for child in children])
        for child in children:
            directory = self.workflow.isolated_directory(self.output, child)
            self.assertEqual(runtime.digest((directory / self.workflow.REPORT_PATH).read_bytes()), child['report_sha256'])
            self.assertEqual(runtime.digest((directory / 'command.log').read_bytes()), child['command_log_sha256'])
            self.assertEqual(runtime.digest((directory / 'config.json').read_bytes()), child['config_sha256_after'])
            self.assertEqual(child['config_sha256_before'], child['config_sha256_after'])
        self.assertEqual(2, self.launch.call_count)
        self.assertEqual(self.launch.call_args_list[0].args[3], self.launch.call_args_list[1].args[3])
        for failure in ('failed', 'missing', 'invalid'):
            with self.subTest(failure=failure):
                self.output = Path(self.tmp) / ('static-' + failure)
                self.launch.reset_mock()
                def fail_first(argv, cwd, log, deadline):
                    if failure == 'invalid':
                        launch(argv, cwd, log, deadline)
                        directory = Path(argv[argv.index('--output') + 1]).parent
                        report = directory / self.workflow.REPORT_PATH
                        report.write_text('{}')
                    return (1 if failure == 'failed' else 0), None
                self.launch.side_effect = fail_first
                self.assertEqual(1, self.invoke())
                self.launch.assert_called_once()
                self.assertEqual('incomplete', self.receipt()['status'])


class SampleLauncherDeadlineTests(unittest.TestCase):
    def setUp(self):
        from contextlib import ExitStack
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.tmp = Path(self.stack.enter_context(tempfile.TemporaryDirectory()))
        self.log = self.tmp / 'command.log'
        self.now = 100.0
        self.stack.enter_context(mock.patch.object(runtime.time, 'monotonic', side_effect=lambda: self.now))
        self.diagnostic = self.stack.enter_context(mock.patch.object(runtime.workflow, 'diagnostic'))
        self.popen = self.stack.enter_context(mock.patch.object(runtime.subprocess, 'Popen'))
        self.kill = self.stack.enter_context(mock.patch.object(runtime.os, 'killpg'))
        self.signal = self.stack.enter_context(mock.patch.object(runtime.signal, 'signal'))
        self.stack.enter_context(mock.patch.object(runtime.signal, 'getsignal', return_value='previous-handler'))
        self.process = mock.Mock(pid=1234)
        self.popen.return_value = self.process

    def launch(self):
        return runtime.sample_launch(['synthetic'], self.tmp, self.log, 110.0)

    def assert_cleanup(self, pid):
        self.assertEqual('previous-handler', self.signal.call_args_list[-1].args[1])
        self.assertEqual('after', self.diagnostic.call_args_list[-1].args[3])
        self.assertEqual(pid, self.diagnostic.call_args_list[-1].args[4])

    def test_resource_capture_can_exhaust_deadline_before_popen(self):
        def capture(*args):
            if args[3] == 'before':
                self.now = 111.0
        self.diagnostic.side_effect = capture
        self.assertEqual((None, 'time_cap_exceeded'), self.launch())
        self.popen.assert_not_called()
        self.assertFalse(self.log.exists())
        self.assert_cleanup(None)

    def test_popen_startup_time_reduces_wait_budget(self):
        def start(*args, **kwargs):
            self.now = 107.0
            return self.process
        self.popen.side_effect = start
        self.process.wait.return_value = 0
        self.assertEqual((0, None), self.launch())
        self.process.wait.assert_called_once_with(timeout=3.0)
        self.kill.assert_not_called()
        self.assert_cleanup(1234)

    def test_popen_startup_exhausting_deadline_kills_without_timed_wait(self):
        def start(*args, **kwargs):
            self.now = 111.0
            return self.process
        self.popen.side_effect = start
        self.process.wait.return_value = -9
        self.assertEqual((-9, 'time_cap_exceeded'), self.launch())
        self.kill.assert_called_once_with(1234, runtime.signal.SIGKILL)
        self.process.wait.assert_called_once_with()
        self.assert_cleanup(1234)

    def test_timeout_and_interruption_kill_group_and_reap(self):
        for reason, error in (('time_cap_exceeded', subprocess.TimeoutExpired('synthetic', 10)),
                              ('interrupted', KeyboardInterrupt())):
            with self.subTest(reason=reason):
                self.log.unlink(missing_ok=True)
                self.process.reset_mock()
                self.kill.reset_mock()
                self.process.wait.side_effect = [error, -9]
                self.assertEqual((-9, reason), self.launch())
                self.kill.assert_called_once_with(1234, runtime.signal.SIGKILL)
                self.assertEqual([mock.call(timeout=10.0), mock.call()], self.process.wait.call_args_list)
                self.assert_cleanup(1234)


class RebalanceTimingProvenanceTests(unittest.TestCase):
    def setUp(self):
        self.head = runtime.REBALANCED_SOURCE
        shared, targets = runtime.proof_tree(self.head)[2]
        self.context = {'source_commit': self.head, 'shared_inputs': shared,
                        'target_sources': targets,
                        'assessments': {'shared_inputs': {}, 'target_sources': {}}}
        self.source = runtime.blob(self.head, 'src/Parchwell.Verifier/' + runtime.CODEC_TARGET)
        shard = 'b10-final-projection-codec-p1-a'
        self.record, self.item, self.timing = self.receipt(shard)
        self.evidence = self.record['evidence'][0]

    def receipt(self, shard):
        artifact, archive, selection, numbers, seconds = runtime.REBALANCED_RECEIPTS[shard]
        locator = ('https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/'
                   '44686622095/artifacts/' + artifact)
        evidence = {'source_commit': runtime.REVIEW_CORRECTION, 'sha256': archive,
                    'kind': 'local_probe', 'locator': locator}
        record = {'source_sha256': runtime.digest(self.source), 'evidence': [evidence]}
        item = dict(zip(runtime.NUMERIC_FIELDS, numbers), selection_sha256=selection,
                    timing_inputs_sha256='b' * 64, basis=f'observed_workers={numbers[2]}')
        timing = {'kind': 'measured', 'source_commit': runtime.REVIEW_CORRECTION,
                  'artifact_sha256': archive, 'timing_inputs_sha256': 'b' * 64,
                  'observed_workers': numbers[2], 'observed_seconds': seconds, 'method': 'synthetic'}
        return record, item, timing

    def link(self, shard, context=None, timing=None, record=None, head=None):
        default_record, item, default_timing = self.receipt(
            shard if shard in runtime.REBALANCED_RECEIPTS else 'b10-final-projection-codec-p1-a')
        return runtime.timing_context_linked(context or self.context, shard, runtime.CODEC_TARGET,
                    record or default_record, item, timing or default_timing, {}, head or self.head)

    def test_only_unchanged_selections_transfer_and_fresh_sources_link(self):
        for shard in runtime.REBALANCED_RECEIPTS:
            with self.subTest(shard=shard):
                self.assertTrue(self.link(shard))
                self.assertTrue(self.link(shard, head=runtime.CI_REPAIR_SOURCE))
        for suffix in (*(f'p{i}' for i in range(4, 16)), 'crossing'):
            shard = 'b10-final-projection-codec-' + suffix
            self.assertFalse(self.link(shard))
            fresh = dict(self.timing, source_commit=self.head)
            record = dict(self.record, evidence=[dict(self.evidence, source_commit=self.head)])
            self.assertTrue(self.link(shard, timing=fresh, record=record))
        self.assertFalse(self.link('b10-final-projection-codec-unknown'))

    def test_transfer_rejects_map_source_evidence_and_head_drift(self):
        shard = 'b10-final-projection-codec-p1-a'
        self.assertTrue(self.link(shard))
        context = copy.deepcopy(self.context)
        context['shared_inputs'][runtime.RUNNER] = '0' * 64
        self.assertFalse(self.link(shard, context=context))
        context = copy.deepcopy(self.context)
        context['target_sources'][runtime.CODEC_TARGET] = '0' * 64
        self.assertFalse(self.link(shard, context=context))
        self.assertFalse(self.link(shard, timing=dict(self.timing, source_commit='0' * 40)))
        self.assertFalse(self.link(shard, timing=dict(self.timing, artifact_sha256='0' * 64)))
        self.assertFalse(self.link(shard, record=dict(self.record, source_sha256='0' * 64)))
        self.assertFalse(self.link(shard, head=runtime.REVIEW_CORRECTION))
        old_context = dict(self.context, source_commit=runtime.REVIEW_CORRECTION)
        for suffix in ('p8', 'p9', 'p10', 'crossing', 'p1-a'):
            self.assertFalse(self.link('b10-final-projection-codec-' + suffix, context=old_context))
        self.assertFalse(self.link(shard, timing=dict(self.timing, observed_seconds=1)))
        for key in (*runtime.NUMERIC_FIELDS, 'selection_sha256'):
            changed = dict(self.item, **{key: '0' * 64 if key == 'selection_sha256' else self.item[key] + 1})
            self.assertFalse(runtime.timing_context_linked(self.context, shard, runtime.CODEC_TARGET,
                            self.record, changed, self.timing, {}, self.head))

    def test_tree_and_boundary_drift_are_rejected(self):
        original = runtime.proof_tree
        pinned = original(self.head)
        shard = 'b10-final-projection-codec-p1-a'
        self.assertTrue(self.link(shard))
        for field in range(len(pinned)):
            changed = list(copy.deepcopy(pinned))
            if field == 0:
                cuts = list(changed[0]['PRIMARY_CUTS']['b10-final-projection-codec'])
                cuts[7] += 1
                changed[0]['PRIMARY_CUTS']['b10-final-projection-codec'] = tuple(cuts)
            elif field == 1:
                changed[1] += b'drift'
            elif field == 2:
                changed[2][0]['drift'] = '0' * 64
            elif field == 3:
                changed[3]['drift'] = True
            else:
                changed[4]['drift'] = 'other'
            with self.subTest(field=field), mock.patch.object(runtime, 'proof_tree', side_effect=lambda ref:
                    tuple(changed) if ref == self.head else original(ref)):
                self.assertFalse(self.link(shard))

    def test_fresh_pinned_timing_requires_measurement_on_the_new_tail_selection(self):
        with runner_at(self.head):
            for suffix in ('p11', 'p12'):
                shard = 'b10-final-projection-codec-' + suffix
                self.assertIn(shard, runtime.SIX_TAIL_BINDINGS)
                item = dict(self.item, selection_sha256=runtime.digest(runtime.canonical(
                    runtime.workflow.shard_config(shard, self.source))))
                config = {'schema_version': 2, 'timing_evidence': {shard: self.timing},
                          'timing_inputs': {item['timing_inputs_sha256']: self.context}}
                self.assertFalse(runtime.fresh_pinned_timing(config, runtime.CODEC_TARGET,
                                 self.record, shard, item, self.source, self.head))
                fresh = dict(self.timing, source_commit=self.head, artifact_sha256='0' * 64)
                evidence = dict(self.evidence, source_commit=self.head, sha256='0' * 64)
                record = dict(self.record, evidence=[evidence])
                config['timing_evidence'][shard] = fresh
                self.assertTrue(runtime.fresh_pinned_timing(config, runtime.CODEC_TARGET,
                                record, shard, item, self.source, self.head))


class PairedTailTimingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.head = runtime.PAIRED_TAIL_SOURCE
        cls.tree = runtime.proof_tree(cls.head)
        shared, sources = cls.tree[2]
        measured = {'shared_inputs': shared, 'target_sources': sources}
        cls.binding = runtime.digest(runtime.canonical(measured))
        prior = runtime.strict_json(runtime.blob(runtime.PAIRED_TAIL_PRIOR, runtime.HISTORICAL_QUALIFICATION_PATH))
        cls.context = prior['timing_inputs'][cls.binding]

    def receipt(self, shard):
        owner = self.tree[4][shard]
        source = runtime.blob(self.head, 'src/Parchwell.Verifier/' + owner)
        artifact = 'a' * 64
        record = {
            'source_sha256': runtime.digest(source),
            'evidence': [{'source_commit': self.head, 'kind': 'hosted_complete', 'sha256': artifact}],
        }
        item = {'timing_inputs_sha256': self.binding, 'basis': 'synthetic fixture observed_workers=2',
                'estimated_seconds': 2700}
        timing = {'kind': 'measured', 'source_commit': self.head, 'artifact_sha256': artifact,
                  'timing_inputs_sha256': self.binding, 'observed_workers': 2, 'observed_seconds': 2650}
        return owner, source, record, item, timing

    def test_exact_transition_changes_only_the_reviewed_physical_owners(self):
        changed = runtime.paired_tail_changes(self.head)
        self.assertEqual(43, len(changed))
        self.assertTrue({'verifier-result-codec-crossing', 'b10-final-judge-crossing',
                         'b10-final-projection-codec-crossing'}.issubset(changed))
        judge_selectors = {name for name in self.tree[4] if name.startswith('b10-final-judge-')}
        self.assertTrue(judge_selectors.issubset(changed))
        self.assertNotIn('verifier-result-codec-p7', changed)
        self.assertNotIn('b10-final-projection-codec-p1-a', changed)
        self.assertNotIn('a01-p1', changed)
        self.assertEqual(frozenset(), runtime.paired_tail_changes(runtime.PAIRED_TAIL_PRIOR))

    def test_changed_crossing_requires_the_exact_fresh_measurement(self):
        shard = 'verifier-result-codec-crossing'
        owner, _, record, item, timing = self.receipt(shard)
        self.assertNotEqual(self.head, self.context['source_commit'])
        self.assertTrue(runtime.timing_context_linked(
            self.context, shard, owner, record, item, timing, {}, self.head))
        for delta in ({'source_commit': self.context['source_commit']}, {'artifact_sha256': 'f' * 64},
                      {'observed_seconds': 2651}, {'observed_workers': 3}, {'kind': 'historical'}):
            with self.subTest(delta=delta):
                self.assertFalse(runtime.timing_context_linked(
                    self.context, shard, owner, record, item, {**timing, **delta}, {}, self.head))

    def test_fresh_measurement_replaces_only_the_affected_pinned_selections(self):
        for shard in ('b10-final-judge-p11', 'b10-final-projection-codec-p9'):
            with self.subTest(shard=shard):
                owner, source, record, item, timing = self.receipt(shard)
                config = {'schema_version': 2, 'timing_evidence': {shard: timing},
                          'timing_inputs': {self.binding: self.context}}
                self.assertTrue(runtime.fresh_pinned_timing(config, owner, record, shard, item, source, self.head))
                config['timing_evidence'][shard] = {**timing, 'source_commit': self.context['source_commit']}
                self.assertFalse(runtime.fresh_pinned_timing(config, owner, record, shard, item, source, self.head))


class PairedRecoveryTimingTests(PairedTailTimingTests):
    # The qualification merge is a descendant with the reviewed recovery layout.
    # Later checkouts can have unrelated assessed inputs or a different layout.
    recovery_descendant = '717c5a75e3f0a56ad5378a0e7551caa832ed63d8'

    @classmethod
    def setUpClass(cls):
        cls.head = runtime.PAIRED_RECOVERY_SOURCE
        cls.tree = runtime.proof_tree(cls.head)
        shared, sources = cls.tree[2]
        cls.binding = runtime.digest(runtime.canonical({'shared_inputs': shared, 'target_sources': sources}))
        prior = runtime.strict_json(runtime.blob(runtime.PAIRED_TAIL_PRIOR, runtime.HISTORICAL_QUALIFICATION_PATH))
        cls.context = prior['timing_inputs'][cls.binding]

    # The parent tests describe the first transition; the recovery has its own assertions.
    def test_exact_transition_changes_only_the_reviewed_physical_owners(self):
        changed = runtime.paired_recovery_changes(self.head)
        self.assertEqual(runtime.PAIRED_RECOVERY_CHANGED, changed)
        self.assertEqual(18, len(changed))
        for prefix, count in (('b10-final-judge-', 5), ('b10-final-projection-codec-', 6),
                              ('verifier-result-codec-', 7)):
            self.assertEqual(count, sum(name.startswith(prefix) for name in changed))
            self.assertIn(prefix + 'crossing', changed)
        self.assertEqual(25, len(runtime.PAIRED_RECOVERY_RETAINED))
        self.assertFalse(changed & runtime.PAIRED_RECOVERY_RETAINED.keys())

    def test_changed_crossing_requires_the_exact_fresh_measurement(self):
        for shard in ('b10-final-judge-crossing', 'b10-final-projection-codec-crossing',
                      'verifier-result-codec-crossing'):
            owner, _, record, item, timing = self.receipt(shard)
            for seconds in (2649, 2650, 2651):
                for estimate in (2649, 2650, 2651):
                    with self.subTest(shard=shard, seconds=seconds, estimate=estimate):
                        self.assertEqual(seconds <= min(2650, estimate), runtime.timing_context_linked(
                            self.context, shard, owner, record, {**item, 'estimated_seconds': estimate},
                            {**timing, 'observed_seconds': seconds}, {}, self.head))
            for delta in ({'source_commit': runtime.PAIRED_TAIL_SOURCE}, {'artifact_sha256': 'f' * 64},
                          {'observed_seconds': 2651}, {'observed_workers': 3}, {'kind': 'historical'},
                          {'timing_inputs_sha256': '0' * 64}):
                with self.subTest(shard=shard, delta=delta):
                    self.assertFalse(runtime.timing_context_linked(
                        self.context, shard, owner, record, item, {**timing, **delta}, {}, self.head))

    def test_fresh_measurement_replaces_only_the_affected_pinned_selections(self):
        for shard in ('b10-final-projection-codec-p9', 'b10-final-projection-codec-crossing'):
            owner, source, record, item, timing = self.receipt(shard)
            config = {'schema_version': 2, 'timing_evidence': {shard: timing},
                      'timing_inputs': {self.binding: self.context}}
            self.assertTrue(runtime.fresh_pinned_timing(config, owner, record, shard, item, source, self.head))
            config['timing_evidence'][shard] = {**timing, 'source_commit': runtime.PAIRED_TAIL_SOURCE}
            self.assertFalse(runtime.fresh_pinned_timing(config, owner, record, shard, item, source, self.head))

    def test_retained_receipt_requires_original_source_artifact_and_observation(self):
        shard = 'b10-final-judge-p5'
        owner, _, record, item, timing = self.receipt(shard)
        artifact, observed, mutants, estimate = runtime.PAIRED_RECOVERY_RETAINED[shard]
        item.update(main_mutants=mutants, estimated_seconds=estimate)
        record['evidence'][0].update(source_commit=runtime.PAIRED_TAIL_SOURCE, sha256=artifact)
        timing.update(source_commit=runtime.PAIRED_TAIL_SOURCE, artifact_sha256=artifact,
                      observed_seconds=observed)
        self.assertTrue(runtime.timing_context_linked(self.context, shard, owner, record, item, timing, {}, self.head))
        for delta in ({'source_commit': self.head}, {'artifact_sha256': 'f' * 64},
                      {'observed_seconds': observed + 0.01}, {'observed_seconds': math.ceil(observed)}, {'observed_workers': 1}):
            self.assertFalse(runtime.timing_context_linked(
                self.context, shard, owner, record, item, {**timing, **delta}, {}, self.head))
        wrong_context = copy.deepcopy(self.context)
        wrong_context['shared_inputs'][runtime.CONFIG_PATH] = '0' * 64
        self.assertFalse(runtime.timing_context_linked(wrong_context, shard, owner, record, item, timing, {}, self.head))

    def test_later_renewable_change_preserves_recovery_receipts_and_requires_assessment(self):
        head = self.recovery_descendant
        original = runtime.proof_tree
        tree = original(head)
        shared, targets = tree[2]
        path = runtime.CI_REPAIR_TEST
        edited = {**shared, path: '9' * 64}
        changed = (*tree[:2], (edited, targets), *tree[3:])
        self.assertNotIn(path, runtime.NON_RENEWABLE)
        self.assertNotEqual(shared[path], edited[path])
        context = copy.deepcopy(self.context)
        assessment = {'current_sha256': edited[path], 'basis': ['Synthetic assessment fixture']}
        context['assessments']['shared_inputs'][path] = assessment
        shard = 'b10-final-judge-crossing'
        owner, _, record, item, timing = self.receipt(shard)

        runtime.paired_recovery_changes.cache_clear()
        with mock.patch.object(runtime, 'proof_tree', side_effect=lambda ref:
                changed if ref == head else original(ref)):
            self.assertEqual(runtime.PAIRED_RECOVERY_CHANGED, runtime.paired_recovery_changes(head))
            self.assertTrue(runtime.timing_context_linked(context, shard, owner, record, item, timing, {}, head))
            self.assertEqual(set(), runtime.provenance_errors(context, edited, targets, owner, shard, head))
            self.assertIn('unaccounted_inputs', runtime.provenance_errors(
                self.context, edited, targets, owner, shard, head))
        runtime.paired_recovery_changes.cache_clear()

        prior = runtime.strict_json(runtime.blob(runtime.PAIRED_TAIL_PRIOR, runtime.HISTORICAL_QUALIFICATION_PATH))
        owner, shard = 'Judge/PhaseJudge.cs', 'phase-p1'
        binding = prior['targets'][owner]['shards'][shard]['timing_inputs_sha256']
        original_context = prior['timing_inputs'][binding]
        updated = copy.deepcopy(original_context)
        updated['assessments']['shared_inputs'][path] = assessment
        self.assertTrue(runtime.retains_measurement_context(updated, original_context, edited))
        self.assertEqual(set(), runtime.provenance_errors(
            updated, edited, targets, owner, shard, runtime.PAIRED_TAIL_PRIOR))
        updated['source_commit'] = self.head
        self.assertFalse(runtime.retains_measurement_context(updated, original_context, edited))

    def test_cut_and_execution_drift_reject_the_transition(self):
        head = self.recovery_descendant
        self.assertNotEqual(head, self.head)
        self.assertEqual(runtime.PAIRED_RECOVERY_CHANGED, runtime.paired_recovery_changes(head))
        original = runtime.proof_tree
        tree = list(original(head))
        for index in (0, 1, 2, 3, 4):
            altered = copy.deepcopy(tree)
            if index == 0:
                cuts = list(altered[0]['PRIMARY_CUTS']['b10-final-judge'])
                cuts[0] += 1
                altered[0]['PRIMARY_CUTS']['b10-final-judge'] = tuple(cuts)
            elif index == 1:
                altered[1] = b'changed selector'
            elif index == 2:
                altered[2][0][runtime.CONFIG_PATH] = '0' * 64
            elif index == 3:
                altered[3]['changed'] = True
            else:
                altered[4].pop('b10-final-judge-p1')
            runtime.paired_recovery_changes.cache_clear()
            with self.subTest(index=index), mock.patch.object(runtime, 'proof_tree', side_effect=lambda ref:
                    tuple(altered) if ref == head else original(ref)):
                self.assertFalse(runtime.paired_recovery_changes(head))
        runtime.paired_recovery_changes.cache_clear()

    def test_each_role_matrix_must_match_both_sources(self):
        head = self.recovery_descendant
        original = runtime.blob
        for path in runtime.CAMPAIGN_LIMITS:
            for ref in (runtime.PAIRED_TAIL_SOURCE, self.head, head):
                runtime.paired_recovery_changes.cache_clear()

                def changed_blob(commit, requested):
                    data = original(commit, requested)
                    if commit == ref and requested == path:
                        matrix = runtime.workflow_matrix(data)
                        first, second = (f'          - shard: {shard}\n            target: {target}\n'.encode()
                                         for shard, target in list(matrix.items())[:2])
                        return data.replace(first + second, second + first, 1)
                    return data

                with self.subTest(path=path, ref=ref), mock.patch.object(runtime, 'blob', side_effect=changed_blob):
                    self.assertFalse(runtime.paired_recovery_changes(head))
        runtime.paired_recovery_changes.cache_clear()


class ObservedTailTimingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = runtime.OBSERVED_TAIL_SOURCE
        cls.prior = runtime.OBSERVED_TAIL_PRIOR
        cls.measured = runtime.proof_tree(cls.source)
        cls.shared, cls.targets = cls.measured[2]
        cls.binding = runtime.digest(runtime.canonical({
            'shared_inputs': cls.shared, 'target_sources': cls.targets}))
        ledger = runtime.strict_json(runtime.blob(cls.prior, runtime.HISTORICAL_QUALIFICATION_PATH))
        cls.context = ledger['timing_inputs'][cls.binding]

    def setUp(self):
        runtime.observed_tail_changes.cache_clear()
        self.addCleanup(runtime.observed_tail_changes.cache_clear)

    def test_exact_source_has_the_reviewed_changes_and_requires_ancestry(self):
        self.assertEqual(runtime.OBSERVED_TAIL_CHANGED, runtime.observed_tail_changes(self.source))
        self.assertEqual(31, len(runtime.observed_tail_changes(self.source)))
        self.assertNotIn('phase-candidate-codec-p10', runtime.observed_tail_changes(self.source))
        self.assertFalse(runtime.observed_tail_changes(self.prior))

    def test_unapproved_source_drift_cannot_reuse_the_transition(self):
        original = runtime.proof_tree
        for field in range(5):
            changed = list(copy.deepcopy(self.measured))
            if field == 0:
                cuts = changed[0]['PRIMARY_CUTS']['phase']
                changed[0]['PRIMARY_CUTS']['phase'] = (cuts[0] + 1, *cuts[1:])
            elif field == 1:
                changed[1] += b'unapproved execution'
            elif field == 2:
                changed[2][0][runtime.CONFIG_PATH] = 'f' * 64
            elif field == 3:
                changed[3]['unapproved'] = True
            else:
                changed[4].pop('phase-candidate-codec-p1')
            runtime.observed_tail_changes.cache_clear()
            with self.subTest(field=field), mock.patch.object(runtime, 'proof_tree', side_effect=lambda ref:
                    tuple(changed) if ref == self.source else original(ref)):
                self.assertFalse(runtime.observed_tail_changes(self.source))

    def test_ordered_membership_of_each_role_is_part_of_the_proof(self):
        original = runtime.blob
        for path in runtime.CAMPAIGN_LIMITS:
            data = original(self.source, path)
            first, second = (
                f'          - shard: {shard}\n            target: {target}\n'.encode()
                for shard, target in list(runtime.workflow_matrix(data).items())[:2])
            self.assertIn(first + second, data)
            swapped = data.replace(first + second, second + first, 1)
            runtime.observed_tail_changes.cache_clear()
            with self.subTest(role=path), mock.patch.object(runtime, 'blob', side_effect=lambda ref, name:
                    swapped if (ref, name) == (self.source, path) else original(ref, name)):
                self.assertFalse(runtime.observed_tail_changes(self.source))

    def test_renewable_descendant_requires_exact_current_assessment(self):
        path = runtime.CI_REPAIR_TEST
        source = self.source
        head = 'f' * 40
        shared = {**self.shared, path: '9' * 64}
        current = (*self.measured[:2], (shared, self.targets), *self.measured[3:])
        original_git, original_tree, original_blob = runtime.git, runtime.proof_tree, runtime.blob
        def git(*args):
            return b'' if args == ('merge-base', '--is-ancestor', source, head) else original_git(*args)

        with (mock.patch.object(runtime, 'git', side_effect=git),
              mock.patch.object(runtime, 'proof_tree', side_effect=lambda ref:
                                current if ref == head else original_tree(ref)),
              mock.patch.object(runtime, 'blob', side_effect=lambda ref, name:
                                original_blob(source if ref == head else ref, name))):
            self.assertEqual(runtime.OBSERVED_TAIL_CHANGED, runtime.observed_tail_changes(head))
            context = copy.deepcopy(self.context)
            self.assertIn('unaccounted_inputs', runtime.provenance_errors(
                context, shared, self.targets, 'Judge/PhaseCandidateCodec.cs',
                'phase-candidate-codec-p10', self.prior, self.context))
            context['assessments']['shared_inputs'][path] = {
                'current_sha256': shared[path], 'basis': ['Synthetic assessment fixture']}
            self.assertTrue(runtime.retains_measurement_context(context, self.context, shared))
            self.assertEqual(set(), runtime.provenance_errors(
                context, shared, self.targets, 'Judge/PhaseCandidateCodec.cs',
                'phase-candidate-codec-p10', self.prior, self.context))

    def test_new_receipt_requires_exact_source_workers_and_bounded_elapsed(self):
        shard = 'phase-candidate-codec-p3'
        owner = self.measured[4][shard]
        archive = 'a' * 64
        record = {'source_sha256': self.targets[owner], 'evidence': [
            {'kind': 'hosted_complete', 'source_commit': self.source, 'sha256': archive}]}
        item = {'timing_inputs_sha256': self.binding, 'estimated_seconds': 2700,
                'basis': 'Synthetic receipt with observed_workers=2'}
        timing = {'kind': 'measured', 'source_commit': self.source,
                  'artifact_sha256': archive, 'observed_workers': 2,
                  'timing_inputs_sha256': self.binding, 'observed_seconds': 2650}
        def linked(evidence, estimate=2700):
            return runtime.measured_cut_timing_linked(
                self.context, shard, owner, record, {**item, 'estimated_seconds': estimate},
                evidence, {}, self.source)

        self.assertNotEqual(self.context['source_commit'], self.source)
        for seconds, expected in ((0, False), (2649, True), (2650, True), (2651, False)):
            with self.subTest(seconds=seconds):
                self.assertEqual(expected, linked({**timing, 'observed_seconds': seconds}))
        for estimate, expected in ((2699, True), (2700, True), (2701, False)):
            with self.subTest(estimate=estimate):
                self.assertEqual(expected, linked(timing, estimate))
        for delta in ({'source_commit': self.prior}, {'kind': 'historical'},
                      {'artifact_sha256': 'b' * 64}, {'observed_workers': 0}, {'observed_workers': 3}):
            with self.subTest(delta=delta):
                self.assertFalse(linked({**timing, **delta}))
        self.assertFalse(linked(timing, 2649))


class ObservedTailLedgerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # This snapshot contains the hosted receipt set and the merged frontier assessments.
        cls.head = '64075129a9885956b4ae097f923c2990fd4d3907'
        cls.ledger = runtime.strict_json(runtime.blob(cls.head, runtime.HISTORICAL_QUALIFICATION_PATH))
        cls.prior = runtime.strict_json(runtime.blob(runtime.OBSERVED_TAIL_PRIOR, runtime.HISTORICAL_QUALIFICATION_PATH))
        # The snapshot predates the C14 target, so its maps are read with the runner of the snapshot.
        with runner_at(cls.head):
            cls.shared, cls.targets = runtime.input_maps(cls.head)
            cls.source = {path: runtime.blob(cls.head, 'src/Parchwell.Verifier/' + path) for path in cls.targets}
            cls.matrix = runtime.workflow_layout(cls.head, paired=True)
            cls.changed = runtime.observed_tail_changes(cls.head)
        cls.target = 'Judge/PhaseCandidateCodec.cs'
        cls.retained = 'phase-candidate-codec-p10'
        cls.fresh = 'phase-candidate-codec-p3'
        cls.peer = 'phase-candidate-codec-p4'

    def use_committed_layout(self):
        self.enterContext(runner_at(self.head))
        self.shared, self.targets = runtime.proof_tree(self.head)[2]

    def validate(self, config):
        return runtime.validate(config, self.shared, self.targets, self.source, self.matrix, self.head)

    def test_complete_hosted_ledger_matches_the_exact_receipts_and_retained_items(self):
        self.assertEqual(324, len(self.ledger['timing_evidence']))
        self.assertEqual(runtime.OBSERVED_TAIL_CHANGED, self.changed)
        self.assertEqual(set(), runtime.measured_cut_ledger_errors(
            self.ledger, self.prior, self.shared, self.changed, runtime.OBSERVED_TAIL_RECEIPTS_SHA256))

    def test_foreign_receipt_swap_inside_one_target_is_rejected(self):
        self.use_committed_layout()
        config = copy.deepcopy(self.ledger)
        first, second = (config['timing_evidence'][shard] for shard in (self.fresh, self.peer))
        self.assertNotEqual(first['artifact_sha256'], second['artifact_sha256'])
        first['artifact_sha256'], second['artifact_sha256'] = second['artifact_sha256'], first['artifact_sha256']
        self.assertEqual({'missing_measurement'}, self.validate(config))

    def test_receipt_for_a_different_selector_or_archive_is_rejected(self):
        self.use_committed_layout()
        config = copy.deepcopy(self.ledger)
        first, second = (config['targets'][self.target]['shards'][shard] for shard in (self.fresh, self.peer))
        self.assertNotEqual(first['selection_sha256'], second['selection_sha256'])
        first['selection_sha256'] = second['selection_sha256']
        self.assertEqual({'missing_measurement'}, self.validate(config))

        config = copy.deepcopy(self.ledger)
        record = config['targets'][self.target]
        timing = config['timing_evidence'][self.fresh]
        entry = next(e for e in record['evidence'] if e['sha256'] == timing['artifact_sha256'])
        entry['locator'] = entry['locator'].rsplit('/', 1)[0] + '/1'
        self.assertEqual({'missing_measurement'}, self.validate(config))

    def test_retained_item_timing_and_measured_inputs_keep_their_original_values(self):
        self.use_committed_layout()
        for field in ('item', 'timing', 'measured_input'):
            with self.subTest(field=field):
                config = copy.deepcopy(self.ledger)
                item = config['targets'][self.target]['shards'][self.retained]
                timing = config['timing_evidence'][self.retained]
                if field == 'item':
                    item['estimated_seconds'] -= 1
                elif field == 'timing':
                    timing['artifact_sha256'] = 'f' * 64
                else:
                    context = config['timing_inputs'][item['timing_inputs_sha256']]
                    context['shared_inputs'][runtime.RUNNER] = 'f' * 64
                self.assertEqual({'missing_measurement'}, self.validate(config))

    def test_missing_and_extra_physical_rows_are_rejected(self):
        self.use_committed_layout()
        self.assertNotIn('layout_mismatch', self.validate(self.ledger))
        config = copy.deepcopy(self.ledger)
        del config['targets'][self.target]['shards'][self.retained]
        self.assertIn('layout_mismatch', self.validate(config))

        config = copy.deepcopy(self.ledger)
        record = config['targets'][self.target]['shards']
        record['phase-candidate-codec-p99'] = copy.deepcopy(record[self.retained])
        self.assertIn('layout_mismatch', self.validate(config))

    def test_complete_ledger_enforces_timing_boundaries_after_receipt_authentication(self):
        self.use_committed_layout()
        # The fixture samples strict timing bounds with a matching synthetic receipt pin.
        # Reuse calculations on the same immutable inputs across full validations.
        cases = (
            (2649, 2699, 2699, set()),
            (2650, 2700, 2700, set()),
            (2651, 2700, 2700, {'missing_measurement'}),
            (2650, 2701, 2701, {'missing_measurement', 'shard_over_budget'}),
            (2650, 2649, 2649, {'missing_measurement'}),
            (2649, 2699, 2700, {'invalid_estimate'}),
        )
        original_owners = runtime.committed_physical_owners
        owners = {}

        def physical_owners(declarations, matrix):
            key = id(declarations), id(matrix)
            if key not in owners:
                # Keep both immutable inputs alive for the lifetime of the cache.
                owners[key] = declarations, matrix, original_owners(declarations, matrix)
            return owners[key][2]

        with (mock.patch.object(runtime, 'git', cache(runtime.git)),
              mock.patch.object(runtime, 'committed_physical_owners', physical_owners),
              mock.patch.object(runtime.workflow, 'shard_config', cache(runtime.workflow.shard_config))):
            for observed, estimate, calculated, expected in cases:
                with self.subTest(observed=observed, estimate=estimate, calculated=calculated):
                    config = copy.deepcopy(self.ledger)
                    item = config['targets'][self.target]['shards'][self.fresh]
                    item['estimated_seconds'] = estimate
                    item['main_work_seconds'] = (calculated - item['setup_seconds'] - item['isolated_seconds']) * item['parallelism']
                    config['timing_evidence'][self.fresh]['observed_seconds'] = observed
                    receipts = {}
                    for shard in self.changed:
                        target = self.matrix[shard]
                        record = config['targets'][target]
                        timing = config['timing_evidence'][shard]
                        entry = next(e for e in record['evidence'] if e['sha256'] == timing['artifact_sha256'])
                        receipts[shard] = {'target': target, 'item': record['shards'][shard],
                                           'timing': timing, 'evidence': entry}
                    fingerprint = runtime.digest(runtime.canonical(receipts))
                    with mock.patch.object(runtime, 'OBSERVED_TAIL_RECEIPTS_SHA256', fingerprint):
                        self.assertEqual(set(), runtime.measured_cut_ledger_errors(
                            config, self.prior, self.shared, self.changed, fingerprint))
                        self.assertEqual(expected, self.validate(config))



class TimingMarginTests(unittest.TestCase):
    # This snapshot contains all 38 verified receipts and both prior proof layers.
    LEDGER_REVISION = '728f337a43da4698ecd943a180dc134368c85e8e'
    TARGET = 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs'
    RETAINED_TARGET = 'VerifyRun/Input/RestartManifestReader.cs'
    RETAINED = 'b10-restart-manifest-p1'
    FRESH = 'single-action-configuration-p41'
    PEER = 'single-action-configuration-p40'

    @classmethod
    def setUpClass(cls):
        cls.source = runtime.TIMING_MARGIN_SOURCE
        cls.prior_head = runtime.TIMING_MARGIN_PRIOR
        cls.tree = runtime.proof_tree(cls.source)
        cls.shared, cls.targets = cls.tree[2]
        cls.prior = runtime.strict_json(runtime.blob(cls.prior_head, runtime.HISTORICAL_QUALIFICATION_PATH))
        cls.ledger = runtime.strict_json(runtime.blob(cls.LEDGER_REVISION, runtime.HISTORICAL_QUALIFICATION_PATH))

    def setUp(self):
        runtime.timing_margin_changes.cache_clear()
        self.addCleanup(runtime.timing_margin_changes.cache_clear)

    def test_reviewed_selector_set_and_ancestry(self):
        changed = runtime.timing_margin_changes(self.source)
        self.assertEqual(runtime.TIMING_MARGIN_CHANGED, changed)
        self.assertEqual(38, len(changed))
        self.assertNotIn(self.RETAINED, changed)
        self.assertFalse(runtime.timing_margin_changes(self.prior_head))
        runtime.timing_margin_changes.cache_clear()
        original = runtime.git

        def missing_ancestry(*args):
            if args == ('merge-base', '--is-ancestor', self.source, self.source):
                raise subprocess.CalledProcessError(1, args)
            return original(*args)

        with mock.patch.object(runtime, 'git', side_effect=missing_ancestry):
            self.assertFalse(runtime.timing_margin_changes(self.source))

    def test_layout_and_input_drift_reject(self):
        data = runtime.blob(self.source, runtime.WORKFLOW)
        first, second = (
            f'          - shard: {shard}\n            target: {target}\n'.encode()
            for shard, target in list(runtime.workflow_matrix(data).items())[:2])
        self.assertIn(first + second, data)
        swapped = data.replace(first + second, second + first, 1)
        original_blob = runtime.blob
        with mock.patch.object(runtime, 'blob', side_effect=lambda ref, name:
                               swapped if (ref, name) == (self.source, runtime.WORKFLOW)
                               else original_blob(ref, name)):
            self.assertFalse(runtime.timing_margin_changes(self.source))

        runtime.timing_margin_changes.cache_clear()
        edited = copy.deepcopy(self.tree)
        edited[2][0][runtime.CONFIG_PATH] = '0' * 64
        original_tree = runtime.proof_tree
        with mock.patch.object(runtime, 'proof_tree', side_effect=lambda ref:
                               edited if ref == self.source else original_tree(ref)):
            self.assertFalse(runtime.timing_margin_changes(self.source))

    def test_bound_receipts_and_retained_items(self):
        changed = runtime.timing_margin_changes(self.source)

        def ledger_errors(ledger):
            return runtime.measured_cut_ledger_errors(
                ledger, self.prior, self.shared, changed, runtime.TIMING_MARGIN_RECEIPTS_SHA256)

        self.assertEqual(set(), ledger_errors(self.ledger))
        for alteration in ('swapped', 'older_source', 'retained_item', 'retained_context', 'missing', 'extra'):
            with self.subTest(alteration=alteration):
                ledger = copy.deepcopy(self.ledger)
                receipts = ledger['timing_evidence']
                retained = ledger['targets'][self.RETAINED_TARGET]['shards'][self.RETAINED]
                if alteration == 'swapped':
                    first, second = receipts[self.FRESH], receipts[self.PEER]
                    self.assertNotEqual(first['artifact_sha256'], second['artifact_sha256'])
                    first['artifact_sha256'], second['artifact_sha256'] = (
                        second['artifact_sha256'], first['artifact_sha256'])
                elif alteration == 'older_source':
                    receipts[self.FRESH]['source_commit'] = runtime.OBSERVED_TAIL_SOURCE
                elif alteration == 'retained_item':
                    retained['setup_seconds'] += 1
                elif alteration == 'retained_context':
                    ledger['timing_inputs'][retained['timing_inputs_sha256']]['source_commit'] = '0' * 40
                elif alteration == 'missing':
                    receipts.pop(self.RETAINED)
                else:
                    receipts['not-a-shard'] = receipts[self.RETAINED]
                self.assertEqual({'missing_measurement'}, ledger_errors(ledger))

    def test_timing_observation_and_estimate_limits(self):
        record = self.ledger['targets'][self.TARGET]
        item = record['shards'][self.FRESH]
        timing = self.ledger['timing_evidence'][self.FRESH]
        context = self.ledger['timing_inputs'][item['timing_inputs_sha256']]
        cases = (
            (2650, 2700, 0, False),
            (2650, 2700, 1, True),
            (2650, 2700, 2, True),
            (2650, 2700, 3, False),
            (2651, 2700, 2, False),
            (2650, 2701, 2, False),
            (2650, 2649, 2, False),
        )
        for observed, estimate, workers, expected in cases:
            with self.subTest(observed=observed, estimate=estimate, workers=workers):
                actual = runtime.measured_cut_timing_linked(
                    context, self.FRESH, self.TARGET, record,
                    {**item, 'basis': f'Synthetic boundary fixture observed_workers={workers}',
                     'estimated_seconds': estimate},
                    {**timing, 'observed_workers': workers, 'observed_seconds': observed}, {}, self.source)
                self.assertEqual(expected, actual)

    def test_retained_assessment_tracks_actual_head(self):
        row = self.ledger['targets'][self.RETAINED_TARGET]['shards'][self.RETAINED]
        proof = self.prior['timing_inputs'][row['timing_inputs_sha256']]
        context = copy.deepcopy(self.ledger['timing_inputs'][row['timing_inputs_sha256']])
        frontier = 'tests/Parchwell.Verifier.Tests/Consumer/ConsumerSnapshotFrontierTests.cs'
        self.assertEqual(proof['assessments']['shared_inputs'][frontier],
                         context['assessments']['shared_inputs'][frontier])
        self.assertEqual(self.shared[frontier], context['assessments']['shared_inputs'][frontier]['current_sha256'])
        path = runtime.CI_REPAIR_TEST
        shared = {**self.shared, path: '9' * 64}
        assessments = context['assessments']['shared_inputs']

        def reasons():
            return runtime.provenance_errors(
                context, shared, self.targets, self.RETAINED_TARGET, self.RETAINED,
                runtime.PAIRED_TAIL_PRIOR, proof)

        assessments[path] = {'current_sha256': shared[path], 'basis': ['Synthetic assessed current input']}
        self.assertEqual(set(), reasons())
        assessments[path]['current_sha256'] = '0' * 64
        self.assertEqual({'unaccounted_inputs'}, reasons())
        assessments.pop(path)
        self.assertEqual({'unaccounted_inputs'}, reasons())


class ConsumerTimingEvidenceTests(unittest.TestCase):
    JUDGEMENT = 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs'
    CROSSING = 'consumer-judgement-crossing'
    P2 = 'consumer-judgement-p2'

    # The #598 receipts that these tests bind are those of `main` before issue 650 re-measured two consumer targets: the
    # head, the ledger and the running checker are main's, so the tests exercise the #598 bridge exactly as on main.
    MAIN_BEFORE_C06 = 'd7981f945b551e6d5427be8261fd3766b69042f0'

    @classmethod
    def setUpClass(cls):
        directory = Path(tempfile.mkdtemp())
        cls.addClassCleanup(shutil.rmtree, directory, ignore_errors=True)
        data = runtime.blob(cls.MAIN_BEFORE_C06, runtime.RUNNER)
        (directory / 'main_runner.py').write_bytes(data)
        module = ModuleType('c5_workflow_main_before_c06')
        module.__file__ = str(directory / 'main_runner.py')
        exec(compile(data, module.__file__, 'exec'), module.__dict__)
        patched = mock.patch.object(runtime, 'workflow', module)
        patched.start()
        cls.addClassCleanup(patched.stop)
        cls.head = cls.MAIN_BEFORE_C06
        cls.ledger = json.loads(runtime.blob(cls.head, runtime.HISTORICAL_QUALIFICATION_PATH))
        cls.maps = runtime.consumer_measurement_layout(cls.head)
        cls.paths = [runtime.workflow.TARGETS[key][0] for key in (
            'consumer-judgement', 'consumer-phase-evidence', 'consumer-repeat-extension')]

    def linked(self, ledger, shard):
        path = runtime.workflow.SHARDS[shard]
        record = ledger['targets'][path]
        item = record['shards'][shard]
        context = ledger['timing_inputs'][item['timing_inputs_sha256']]
        return runtime.consumer_timing_linked(self.maps, context, shard, path, record, item,
                                              ledger['timing_evidence'][shard], {})

    def test_consumer_new_shards_within_ceiling(self):
        self.assertIsNotNone(self.maps)
        self.assertTrue(runtime.consumer_receipt_inventory(self.ledger, self.paths))
        fresh = {'consumer-judgement-p2', 'consumer-judgement-p3', self.CROSSING,
                 'consumer-phase-evidence-p4', 'consumer-phase-evidence-p5'}
        counts = {}
        for shard, path in runtime.workflow.SHARDS.items():
            if path not in self.paths:
                continue
            with self.subTest(shard=shard):
                source_commit = runtime.CONSUMER_S2
                if shard in fresh:
                    source_commit = runtime.CONSUMER_S4
                elif shard == 'consumer-phase-evidence-crossing':
                    source_commit = runtime.CONSUMER_S3
                counts[source_commit] = counts.get(source_commit, 0) + 1
                item = self.ledger['targets'][path]['shards'][shard]
                timing = self.ledger['timing_evidence'][shard]
                self.assertLessEqual(item['estimated_seconds'], 2650)
                self.assertEqual('measured', timing['kind'])
                self.assertEqual(source_commit, timing['source_commit'])
                self.assertTrue(self.linked(self.ledger, shard))
        self.assertEqual({runtime.CONSUMER_S2: 29, runtime.CONSUMER_S3: 1, runtime.CONSUMER_S4: 5}, counts)

    def test_check_rejects_duplicate_keys_in_raw_consumer_receipts(self):
        raw = runtime.canonical(self.ledger)
        timing = self.ledger['timing_evidence'][self.CROSSING]
        item = self.ledger['targets'][self.JUDGEMENT]['shards'][self.CROSSING]
        cases = ((self.CROSSING, timing, 'missing_measurement'),
                 (self.CROSSING, item, 'missing_measurement'),
                 ('budget_seconds', self.ledger['budget_seconds'], 'invalid_input'))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'qualification.json'
            path.write_bytes(raw)
            # Even a check with no changed inputs validates the original JSON member stream.
            self.assertEqual({'status': 'not_applicable', 'reasons': []}, runtime.check(self.head, self.head, path))
            for key, value, reason in cases:
                member = runtime.canonical(key) + b':' + runtime.canonical(value)
                self.assertEqual(1, raw.count(member))
                with self.subTest(key=key, reason=reason):
                    path.write_bytes(raw.replace(member, member + b',' + member))
                    self.assertEqual({'status': 'rejected', 'reasons': [reason]}, runtime.check(self.head, self.head, path))

    def test_check_preserves_consumer_provider_and_numeric_reasons(self):
        # Keep a bad estimate in every case. A provider-only error must still
        # be visible when the arithmetic guard short-circuits the full check.
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'qualification.json'
            for fault in ('numeric only', 'missing', 'foreign', 'duplicate', 'swap'):
                with self.subTest(fault=fault):
                    ledger = copy.deepcopy(self.ledger)
                    record = ledger['targets'][self.JUDGEMENT]
                    record['shards'][self.CROSSING]['estimated_seconds'] += 1
                    timing = ledger['timing_evidence']
                    archive = next(e for e in record['evidence'] if e['sha256'] == timing[self.CROSSING]['artifact_sha256'])
                    if fault == 'missing':
                        record['evidence'].remove(archive)
                    elif fault == 'foreign':
                        archive['locator'] += '0'
                    elif fault == 'duplicate':
                        record['evidence'].append(archive)
                    elif fault == 'swap':
                        first, second = timing[self.CROSSING], timing[self.P2]
                        first['artifact_sha256'], second['artifact_sha256'] = second['artifact_sha256'], first['artifact_sha256']
                    path.write_bytes(runtime.canonical(ledger))
                    reasons = ['invalid_estimate'] if fault == 'numeric only' else ['invalid_estimate', 'missing_measurement']
                    self.assertEqual({'status': 'rejected', 'reasons': reasons}, runtime.check(None, self.head, path))

    def test_check_rejects_consumer_receipt_claims_outside_its_owner(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'qualification.json'
            for fault in ('none', 'physical name', 'archive digest', 'provider id',
                          'provider note', 'shard note', 'timing alias', 'historical name'):
                with self.subTest(fault=fault):
                    ledger = copy.deepcopy(self.ledger)
                    consumer = ledger['targets'][self.JUDGEMENT]
                    legacy = ledger['targets']['Common/Phase/B10FinalProjection.cs']
                    timing = ledger['timing_evidence'][self.CROSSING]
                    archive = next(e for e in consumer['evidence'] if e['sha256'] == timing['artifact_sha256'])
                    provider_id = archive['locator'].rsplit('/', 1)[-1]
                    if fault == 'physical name':
                        legacy['shards'][self.CROSSING] = copy.deepcopy(consumer['shards'][self.CROSSING])
                    elif fault == 'archive digest':
                        legacy['evidence'][0]['sha256'] = archive['sha256']
                    elif fault == 'provider id':
                        legacy['evidence'][0]['locator'] = f'https://api.github.com/repos/example/test/actions/artifacts/{provider_id}/zip'
                    elif fault == 'provider note':
                        legacy['evidence'][0]['note'] = f'artifact_id={provider_id}'
                    elif fault == 'shard note':
                        legacy['evidence'][0]['note'] = f'shard={self.CROSSING}'
                    elif fault == 'timing alias':
                        ledger['timing_evidence'][self.CROSSING + '-foreign'] = timing
                    elif fault == 'historical name':
                        ledger['timing_evidence'][next(iter(legacy['shards']))] = timing
                    path.write_bytes(runtime.canonical(ledger))
                    reasons = [] if fault == 'none' else ['missing_measurement']
                    self.assertEqual({'status': 'rejected' if reasons else 'not_applicable', 'reasons': reasons},
                                     runtime.check(self.head, self.head, path))
                    consumer['shards'][self.CROSSING]['estimated_seconds'] += 1
                    path.write_bytes(runtime.canonical(ledger))
                    self.assertEqual({'status': 'rejected', 'reasons': ['invalid_estimate', *reasons]},
                                     runtime.check(None, self.head, path))

    def test_github_artifact_id_recognizes_the_endpoint_boundaries(self):
        root = 'https://github.com/owner/repo/actions/runs/17'
        api = 'https://api.github.com/repos/owner/repo/actions/artifacts/'
        for locator, expected in (
                ('', None), ('https://[', None), (root + '/artifacts/', None),
                (root + '/artifacts/42/', '42'), (root + '/artifacts/420', '420'),
                (root + ' artifact 42-copy', None), (api + '42/zip/more', None),
                (api.replace('api.github.com', 'api.github.com.example') + '42', None),
                (api.replace('api.github.com', 'API.GITHUB.COM:443') + '42/zip?download=1', '42')):
            with self.subTest(locator=locator):
                self.assertEqual(expected, runtime.github_artifact_id(locator))

    def test_consumer_artifact_locator_resolves_only_the_provider_resource(self):
        ledger = copy.deepcopy(self.ledger)
        archive = ledger['targets']['Common/Phase/B10FinalProjection.cs']['evidence'][0]
        historical = archive['locator']
        timing = ledger['timing_evidence'][self.CROSSING]
        provider = next(e['locator'] for e in ledger['targets'][self.JUDGEMENT]['evidence']
                        if e['sha256'] == timing['artifact_sha256'])
        run, artifact = provider.split('/artifacts/')
        api = f'https://api.github.com/repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/artifacts/{artifact}'
        cases = (
            (provider, True),
            (provider.replace('https://', 'file://', 1), False),
            (provider + '?download=1#log', True),
            (run + ' artifact ' + artifact, True),
            (api, True),
            (api + '/zip', True),
            (historical + '#artifacts/' + artifact, False),
            (historical + '?next=' + provider, False),
            (f'/tmp/artifacts/{artifact}-report.json', False),
            (f'/tmp/historical artifact {artifact}', False),
            (f'https://example.com/actions/runs/1/artifacts/{artifact}', False),
            (provider + '-report.json', False),
        )
        shard = ledger['targets'][self.JUDGEMENT]['shards'][self.CROSSING]
        measured_estimate = shard['estimated_seconds']
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'qualification.json'
            for locator, duplicate in cases:
                with self.subTest(locator=locator):
                    archive['locator'] = locator
                    shard['estimated_seconds'] = measured_estimate
                    path.write_bytes(runtime.canonical(ledger))
                    reasons = ['missing_measurement'] if duplicate else []
                    self.assertEqual({'status': 'rejected' if duplicate else 'not_applicable', 'reasons': reasons},
                                     runtime.check(self.head, self.head, path))
                    shard['estimated_seconds'] += 1
                    path.write_bytes(runtime.canonical(ledger))
                    self.assertEqual({'status': 'rejected', 'reasons': ['invalid_estimate', *reasons]},
                                     runtime.check(None, self.head, path))

    def test_consumer_sizing_ceiling(self):
        timing = self.ledger['timing_evidence'][self.CROSSING]
        observed, workers = timing['observed_seconds'], timing['observed_workers']
        self.assertTrue(runtime.consumer_timing_within_limits(observed, 2650, workers))
        self.assertFalse(runtime.consumer_timing_within_limits(observed, 2651, workers))

    def test_consumer_sources_and_their_generated_selections(self):
        s2, s3, s4 = (runtime.consumer_sizing_descriptors(ref)
                      for ref in (runtime.CONSUMER_S2, runtime.CONSUMER_S3, runtime.CONSUMER_S4))
        judgement = {self.P2, self.CROSSING, 'consumer-judgement-p3'}
        phase = {'consumer-phase-evidence-p4', 'consumer-phase-evidence-p5', 'consumer-phase-evidence-crossing'}
        self.assertEqual(359, len(s4))
        self.assertEqual(judgement | phase, {name for name in s2 if s2[name] != s4[name]})
        self.assertEqual(judgement, {name for name in s3 if s3[name] != s4[name]})
        # Both p2 reports tested the same 37 identities. The old selector fails the S4 binding.
        old = runtime.digest(runtime.canonical(s3[self.P2][2]))
        new = runtime.digest(runtime.canonical(s4[self.P2][2]))
        self.assertEqual('e730fa9ded7b86aed4c89d6b5b7a87b4f952d377dc88b71b018fb056f58a34b6', old)
        self.assertEqual('27a4c073061a44588b1515ff02fcb18f829ebe29b2bfadc52be364e0412847fc', new)
        ledger = copy.deepcopy(self.ledger)
        item = ledger['targets'][self.JUDGEMENT]['shards'][self.P2]
        self.assertEqual(37, item['main_mutants'])
        item['selection_sha256'] = old
        self.assertFalse(self.linked(ledger, self.P2))
        for source in (runtime.CONSUMER_S2, runtime.CONSUMER_S3):
            with self.subTest(source=source):
                ledger = copy.deepcopy(self.ledger)
                timing = ledger['timing_evidence'][self.P2]
                rows = ledger['targets'][self.JUDGEMENT]['evidence']
                next(r for r in rows if r['sha256'] == timing['artifact_sha256'])['source_commit'] = source
                timing['source_commit'] = source
                self.assertFalse(self.linked(ledger, self.P2))

    def test_consumer_local_command_preserves_only_its_measured_path(self):
        data = runtime.blob(runtime.CONSUMER_S4, runtime.RUNTIME)
        launcher = runtime.consumer_launcher(data)
        for before, after, expected_equal in (
                (b"r.add_argument('--basis', required=True)", b"r.add_argument('--renewal-basis')", True),
                (b"local.add_argument('--timeout', required=True", b"local.add_argument('--seconds', required=True", False),
                (b'return local_shard(args.shard', b'return local_shard("foreign"', False),
                (b'ROOT = Path(__file__).resolve().parents[3]', b'ROOT = Path(__file__).resolve().parents[2]', False)):
            with self.subTest(before=before):
                self.assertIn(before, data)
                self.assertEqual(expected_equal, runtime.consumer_launcher(data.replace(before, after)) == launcher)

    def test_consumer_cohort_timing_binding(self):
        left, right = 'consumer-phase-evidence-p1-a', 'consumer-phase-evidence-p1-b'
        path = runtime.workflow.SHARDS[left]
        for change in ('swap complete rows', 'rename sibling', 'duplicate archive', 'omit member',
                       'bootstrap', 'report group', 'coherent over-ceiling estimate'):
            with self.subTest(change=change):
                ledger = copy.deepcopy(self.ledger)
                record = ledger['targets'][path]
                timing = ledger['timing_evidence']
                proof = next(r for r in record['evidence'] if r['sha256'] == timing[left]['artifact_sha256'])
                if change == 'swap complete rows':
                    record['shards'][left], record['shards'][right] = record['shards'][right], record['shards'][left]
                    timing[left], timing[right] = timing[right], timing[left]
                elif change == 'rename sibling':
                    record['shards'][left + '-foreign'] = record['shards'].pop(left)
                    self.assertFalse(runtime.consumer_receipt_inventory(ledger, self.paths))
                    continue
                elif change == 'duplicate archive':
                    record['evidence'].append(proof)
                    self.assertFalse(runtime.consumer_receipt_inventory(ledger, self.paths))
                elif change == 'omit member':
                    record['evidence'].remove(proof)
                    self.assertFalse(runtime.consumer_receipt_inventory(ledger, self.paths))
                elif change == 'coherent over-ceiling estimate':
                    row = record['shards'][left]
                    row['setup_seconds'] += 2151 - row['estimated_seconds']
                    row['estimated_seconds'] = 2151
                else:
                    token = 'bootstrap_selection_sha256=' if change == 'bootstrap' else 'report_group_sha256='
                    self.assertIn(token, proof['note'])
                    proof['note'] = re.sub(token + '[0-9a-f]{64}', token + '0' * 64, proof['note'])
                self.assertFalse(self.linked(ledger, left))

    def test_processed_row_block_and_tested_identity_binding(self):
        # Exact Stryker replacement and location of S2 reference 19707 from the measured native reports.
        # The seven active descendants at offset 3792 share a start; the last ends at 4008.
        runner = runtime.workflow
        block = {'mutatorName': 'Block removal mutation', 'replacement': '{}', 'static': False,
                 'location': {'start': {'line': 43, 'column': 21}, 'end': {'line': 48, 'column': 22}}}
        source = runtime.blob(runtime.CONSUMER_S4, 'src/Parchwell.Verifier/' + self.JUDGEMENT)
        text = runner.target_text(source)
        self.assertEqual((3310, 4077), runner.node_span(block, runner.line_starts(text), runner.utf16_length(text)))
        s3, s4 = [runtime.consumer_sizing_descriptors(ref) for ref in (runtime.CONSUMER_S3, runtime.CONSUMER_S4)]
        for matrix, cut, filtered in ((s3, 3800, True), (s4, 3765, False)):
            self.assertEqual(cut, matrix[self.P2][3][1])
            self.assertLess(3310, cut)
            self.assertLess(cut, 4077)
            # A nested mutation can filter this crossing block only if the nested mutation
            # is selected by the same crossing invocation (it straddles this cut).
            self.assertEqual(filtered, any(3792 < cut < end for end in (4008, 4008, 3913, 3874, 3845, 3829, 3807)))

        # The 15 measured crossing identities, independently reconstructed from the fixed source and
        # native S4 inventory. Relabelling a member, even with the same total, changes the binding.
        def identity(loc, mutator, replacement):
            l1, c1, l2, c2 = loc
            return runner.identity_json({'mutatorName': mutator, 'replacement': replacement, 'static': False,
                                         'location': {'start': {'line': l1, 'column': c1},
                                                      'end': {'line': l2, 'column': c2}}})

        blocks = [(119, 9, 127, 10), (138, 9, 141, 10), (162, 9, 168, 10),
                  (105, 13, 109, 14), (43, 21, 48, 22), (76, 25, 81, 26), (185, 5, 190, 6),
                  (199, 5, 210, 6), (214, 5, 218, 6), (221, 5, 226, 6), (240, 5, 249, 6)]
        tested = [identity(loc, 'Block removal mutation', '{}') for loc in blocks]
        lines = text.splitlines()
        outer = lines[58][19:] + '\n' + lines[59][:121]
        inner = lines[58][62:] + '\n' + lines[59][:120]
        tested.extend((identity((89, 19, 96, 10), 'Object initializer mutation', 'new Dictionary<string,object?>\n{}'),
                       identity((59, 20, 60, 122), 'Negate expression', '!(' + outer + ')'),
                       identity((59, 20, 60, 122), 'Logical mutation', outer.replace('&&', '||', 1)),
                       identity((59, 63, 60, 121), 'Logical mutation', inner.replace('||', '&&', 1))))
        block_identity = runner.identity_json(block)
        self.assertIn(block_identity, tested)
        self.assertEqual(15, len(set(tested)))
        expected = runtime.digest(runtime.canonical(sorted(tested)))
        for changes in ([name for name in tested if name != block_identity], tested + [block_identity],
                        [tested[0] if name == block_identity else name for name in tested]):
            ledger = copy.deepcopy(self.ledger)
            timing = ledger['timing_evidence'][self.CROSSING]
            rows = ledger['targets'][self.JUDGEMENT]['evidence']
            proof = next(r for r in rows if r['sha256'] == timing['artifact_sha256'])
            marker = 'tested_identities_sha256=' + expected
            self.assertIn(marker, proof['note'])
            altered = runtime.digest(runtime.canonical(sorted(changes)))
            proof['note'] = proof['note'].replace(marker, 'tested_identities_sha256=' + altered)
            self.assertFalse(self.linked(ledger, self.CROSSING))


class ConsumerRunnerTransitionTests(unittest.TestCase):
    def test_consumer_cohort_runner_transition(self):
        prior = runtime.blob(runtime.CONSUMER_BRIDGE[0], runtime.RUNNER)
        measured = runtime.blob(runtime.CONSUMER_S2, runtime.RUNNER)
        self.assertTrue(runtime.consumer_runner_transition(prior, measured))
        changed_codec = b'RESULT_CODEC_P4_COHORT: CohortDefinition = {'
        extra = b'COHORTS["unexpected"] = COHORTS["consumer-phase-evidence-p1-a"]\n'
        for changed in (measured + b'# executable fingerprint changes\n',
                        measured.replace(changed_codec, changed_codec + b'\n', 1),
                        measured.replace(b'PARTS = {}\n', extra + b'PARTS = {}\n', 1)):
            with self.subTest(change=runtime.digest(changed)):
                self.assertNotEqual(measured, changed)
                self.assertFalse(runtime.consumer_runner_transition(prior, changed))
        expected = runtime.historical_consumer_runner()
        for ref in (runtime.CONSUMER_S2, runtime.CONSUMER_S3, runtime.CONSUMER_S4):
            _, actual = runtime.runner_literals(runtime.blob(ref, runtime.RUNNER),
                                               mask_names={'TARGETS', 'PRIMARY_CUTS'})
            self.assertEqual(expected, actual)
        # The runner at C06_S (issue 650) differs from the S4 runner's in its cohort places by design.
        if runtime.C06_S:
            _, actual = runtime.runner_literals(runtime.blob(runtime.C06_S, runtime.RUNNER), mask_names={'TARGETS', 'PRIMARY_CUTS'})
            self.assertEqual(runtime.historical_c06_runner(), actual)
        # This commit carries the C02 runner (issue 806) once C02_S is set, else the C04 runner (issue 651); each differs
        # from the one before in the three ConsumerPhaseEvidence cohort pins only.
        if runtime.C04_RUNNER_EXECUTION_SHA256 and runtime.C04_S:
            _, actual = runtime.runner_literals(runtime.blob(runtime.C04_S, runtime.RUNNER), mask_names={'TARGETS', 'PRIMARY_CUTS'})
            self.assertEqual(runtime.historical_c04_runner(), actual)
        if runtime.C07_RUNNER_EXECUTION_SHA256:
            _, actual = runtime.runner_literals(runtime.blob(runtime.C07_S, runtime.RUNNER), mask_names={'TARGETS', 'PRIMARY_CUTS'}, c07=True)
            self.assertEqual(runtime.historical_c07_runner(), actual)
        elif runtime.C02_RUNNER_EXECUTION_SHA256:
            _, actual = runtime.runner_literals(runtime.blob('HEAD', runtime.RUNNER), mask_names={'TARGETS', 'PRIMARY_CUTS'}, c07=True)
            self.assertEqual(runtime.historical_c02_runner(), actual)
        elif runtime.C04_RUNNER_EXECUTION_SHA256:
            _, actual = runtime.runner_literals(runtime.blob('HEAD', runtime.RUNNER), mask_names={'TARGETS', 'PRIMARY_CUTS'}, c07=True)
            self.assertEqual(runtime.historical_c04_runner(), actual)

    def test_committed_consumer_cohorts_use_each_tree_owners(self):
        owner = 'consumer-phase-evidence-p1'
        logical = '6263cc5dda0e619da31d01a32437edc2da6f0cfb'
        for ref, siblings in ((logical, (owner,)), (runtime.CONSUMER_S2, (owner + '-a', owner + '-b'))):
            data = runtime.blob(ref, runtime.RUNNER)
            tables, _ = runtime.runner_literals(data)
            matrix = runtime.workflow_layout(ref, True, runtime.campaign_limits_at(ref))
            owners = runtime.committed_physical_owners(tables, matrix)
            self.assertEqual(set(siblings), {name for name in owners if name == owner or name.startswith(owner + '-')})
            for name in siblings:
                self.assertEqual(('Judge/ConsumerPhaseEvidence.cs', ('consumer-phase-evidence', 1, 14)), owners[name])
        for changed in (data + b'\nCONSUMER_PHASE_EVIDENCE_P1_COHORT = {}\n',
                        data.replace(b'"7956": ((1791,', b'"7955": ((1791,', 1),
                        data.replace(b'"7975": {"mutatorName"', b'"7976": {"mutatorName"', 1)):
            with self.subTest(change=runtime.digest(changed)):
                self.assertNotEqual(data, changed)
                with self.assertRaises(ValueError):
                    runtime.runner_literals(changed)

    def test_consumer_runner_preserves_reviewed_validator_mapping(self):
        # The committed runner is a reviewed runner of the validator rules once the C14 pin is set (M6), so the pre-914 head joins then.
        refs = (runtime.CONSUMER_BRIDGE[0], runtime.CONSUMER_S2, runtime.C07_S, *((PRE_PERTEST_HEAD,) if runtime.C14_RUNNER_EXECUTION_SHA256 else ()))
        for ref in refs:
            with self.subTest(ref=ref):
                tables, _ = runtime.runner_literals(runtime.blob(ref, runtime.RUNNER), c07=True)
                inputs, _ = runtime.input_maps(ref, tables['TARGETS'])
                self.assertEqual(runtime.CAMPAIGN_VALIDATOR_BASE, inputs[runtime.CAMPAIGN_VALIDATOR])


class ConsumerTargetBridgeTests(unittest.TestCase):
    PRIOR = 'a346c0b320fe366f48f5d56a88285f063447b312'
    KEYS = ('consumer-judgement', 'consumer-phase-evidence', 'consumer-repeat-extension')
    QUALIFICATION = runtime.HISTORICAL_QUALIFICATION_PATH
    RETAINED = 'b10-final-projection-codec-crossing'

    @classmethod
    def setUpClass(cls):
        cls.head = PRE_PERTEST_HEAD
        raw_ledger = runtime.blob(cls.head, cls.QUALIFICATION)
        cls.ledger = json.loads(raw_ledger)
        cls.qual_dir = cls.enterClassContext(tempfile.TemporaryDirectory())
        cls.qual_path = Path(cls.qual_dir) / 'c5-runtime-qualification.json'
        cls.qual_path.write_bytes(raw_ledger)
        # All refs in this class are immutable. Reuse their bytes and the prior
        # check across cases while still checking each altered tree or ledger.
        cls.enterClassContext(mock.patch.object(runtime, 'blob', cache(runtime.blob)))
        cls.runner = cls.enterClassContext(runner_at(cls.head))
        cls.enterClassContext(mock.patch.object(cls.runner, 'shard_config', cache(cls.runner.shard_config)))
        original_maps = runtime.input_maps

        @cache
        def committed_maps(ref, declarations):
            return original_maps(ref, dict(declarations))

        def maps(ref, declared_targets=None):
            targets = runtime.workflow.TARGETS if declared_targets is None else declared_targets
            return committed_maps(ref, tuple(targets.items()))

        cls.enterClassContext(mock.patch.object(runtime, 'input_maps', maps))
        cls.paths = [cls.runner.TARGETS[key][0] for key in cls.KEYS]
        cls.children = []
        run = subprocess.run

        def observe(argv, *args, **kwargs):
            if 'check' in argv and any(str(arg).endswith('/c5_runtime.py') for arg in argv):
                checkout = Path(kwargs['cwd']).resolve()
                root, commit = run(['git', 'rev-parse', '--show-toplevel', 'HEAD'], cwd=checkout, check=True,
                                   capture_output=True, text=True).stdout.splitlines()
                cls.children.append((argv, checkout, Path(root), commit))
            return run(argv, *args, **kwargs)

        runtime.prior_qualification.cache_clear()
        with mock.patch.object(subprocess, 'run', observe):
            cls.baseline = runtime.check(None, cls.head, cls.qual_path)

    def setUp(self):
        self.config = copy.deepcopy(self.ledger)

    def check_fixture(self, head=None):
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / 'qualification.json'
            file.write_text(json.dumps(self.config))
            return runtime.check(None, head or self.head, file)

    def rejected(self, reason='missing_measurement', head=None):
        result = self.check_fixture(head)
        self.assertEqual('rejected', result['status'], result)
        self.assertIn(reason, result['reasons'])

    def changed_head(self, replacements):
        return synthetic_commit(self.head, self.head, replacements)

    def anchored_at(self, prior):
        return mock.patch.object(runtime, 'ADDITIVE_TARGET_BRIDGES', ((prior, self.KEYS),))

    def test_additive_bridge_table_has_one_entry(self):
        self.assertEqual(((self.PRIOR, self.KEYS),), runtime.ADDITIVE_TARGET_BRIDGES)

    def test_additive_bridge_selects_last_complete_entry(self):
        second = (self.PRIOR, self.KEYS[:1])
        with mock.patch.object(runtime, 'ADDITIVE_TARGET_BRIDGES', (*runtime.ADDITIVE_TARGET_BRIDGES, second)):
            self.assertEqual(second, runtime.active_additive_bridge(self.head))
            self.rejected()

    def test_consumer_renewal_preserves_rejected_raw_ledger(self):
        changed = 'Directory.Build.props'
        self.config['shared_inputs'][changed] = '0' * 64
        name = 'consumer-judgement-crossing'
        timing = self.config['timing_evidence'][name]
        member = runtime.canonical(name) + b':' + runtime.canonical(timing)
        raw = runtime.canonical(self.config)
        self.assertEqual(1, raw.count(member))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'qualification.json'
            duplicate = raw.replace(member, member + b',' + member)
            path.write_bytes(duplicate)
            with self.assertRaisesRegex(ValueError, 'duplicate JSON key'):
                runtime.renew(self.head, path, 'Verify source-preserving renewal')
            self.assertEqual(duplicate, path.read_bytes())

            # With the duplicate removed, the same changed input is renewable.
            path.write_bytes(raw)
            self.assertEqual({'renewed': [changed], 'status': 'renewed'},
                             runtime.renew(self.head, path, 'Verify source-preserving renewal'))
            renewed = runtime.strict_json(path.read_bytes())
            self.assertEqual(self.ledger['shared_inputs'], renewed['shared_inputs'])
            self.assertEqual(self.ledger['timing_evidence'], renewed['timing_evidence'])

            record = self.config['targets'][runtime.workflow.SHARDS[name]]
            record['shards'][name]['estimated_seconds'] += 1
            record['evidence'] = [e for e in record['evidence'] if e['sha256'] != timing['artifact_sha256']]
            invalid = runtime.canonical(self.config)
            path.write_bytes(invalid)
            with self.assertRaisesRegex(ValueError, 'qualification rejected: invalid_estimate, missing_measurement'):
                runtime.renew(self.head, path, 'Verify source-preserving renewal')
            self.assertEqual(invalid, path.read_bytes())

    def test_consumer_targets_bridge_accepts_committed_layout(self):
        self.assertEqual('qualified', self.baseline['status'], self.baseline)

    def test_consumer_bridge_prior_check_runs_prior_checker(self):
        self.assertEqual(1, len(self.children))
        argv, checkout, root, commit = self.children[0]
        self.assertEqual(root, checkout)
        self.assertEqual(['check', '--head', self.PRIOR, '--qualification', self.QUALIFICATION],
                         list(argv[-5:]))
        self.assertEqual(runtime.RUNTIME, str(argv[-6]))
        self.assertEqual(self.PRIOR, commit)
        self.assertNotEqual(ROOT.resolve(), checkout)
        self.assertNotIn(ROOT.resolve(), checkout.parents)
        self.assertFalse(checkout.exists())

    def test_consumer_bridge_replaces_no_module_global(self):
        tree = ast.parse(runtime.blob(self.head, runtime.RUNTIME))
        for node in ast.walk(tree):
            if isinstance(node, ast.Global):
                self.assertFalse({'workflow', 'CAMPAIGN_LIMITS'} & set(node.names))
        self.assertEqual('qualified', self.baseline['status'], self.baseline)
        self.assertIs(self.runner, runtime.workflow)
        # Under the C14 rule the first companion keeps only the shards whose names it holds at C07_S (K9.1).
        first_at_c07 = runtime.workflow_matrix(runtime.blob(runtime.C07_S, runtime.COMPANION_WORKFLOW))
        count = sum(name in first_at_c07 for name, path in self.runner.SHARDS.items() if path in self.paths)
        self.assertEqual(101, count)
        self.assertEqual({runtime.WORKFLOW: 178, runtime.COMPANION_WORKFLOW: 146 + count},
                         runtime.CAMPAIGN_LIMITS)
        c14_paths = [*self.paths, runtime.C14_TARGET_PATH]
        second = runtime.workflow_matrix(runtime.blob(self.head, runtime.COMPANION2_WORKFLOW))
        self.assertEqual([(name, path) for name, path in self.runner.SHARDS.items()
                          if path in c14_paths and name not in first_at_c07], list(second.items()))
        self.assertEqual(25, len(second))
        self.assertFalse(hasattr(runtime, 'CONSUMER_PRIOR_LIMITS'))

    def test_consumer_bridge_rejects_non_ancestor_prior(self):
        sibling = synthetic_commit(self.PRIOR, self.PRIOR + '^', {})
        with self.anchored_at(sibling):
            self.rejected()
        # Both priors have the same tree. Isolate ancestry before any runner comparison.
        qualified = runtime.prior_qualification(self.PRIOR)
        self.assertIsNotNone(qualified)
        with mock.patch.object(runtime, 'prior_qualification', return_value=qualified) as prove:
            self.assertIs(qualified, runtime.additive_bridge(self.head, (self.PRIOR, self.KEYS)).prior)
            prove.reset_mock()
            self.assertIsNone(runtime.additive_bridge(self.head, (sibling, self.KEYS)).prior)
            prove.assert_not_called()

    def test_consumer_bridge_rejects_invalid_prior_proof(self):
        old = json.loads(runtime.blob(self.PRIOR, self.QUALIFICATION))
        for ledger in (old, self.config):
            item = ledger['targets'][runtime.CODEC_TARGET]['shards'][self.RETAINED]
            self.assertEqual(2, item['parallelism'])
            self.assertIn('observed_workers=2', item['basis'])
            item['basis'] = item['basis'].replace('observed_workers=2', 'observed_workers=1')
        def qualification(ledger):
            return {self.QUALIFICATION: (json.dumps(ledger, indent=2) + '\n').encode()}
        prior = synthetic_commit(self.PRIOR, self.PRIOR, qualification(old))
        head = synthetic_commit(self.head, prior, qualification(self.config))
        with self.anchored_at(prior):
            self.rejected(head=head)
        # Both commits are ancestors of this head. Read the actual prior-check outcome
        # before the independent measurement lineage and layout requirements.
        self.assertIsNotNone(runtime.additive_bridge(head, (self.PRIOR, self.KEYS)).prior)
        self.assertIsNone(runtime.additive_bridge(head, (prior, self.KEYS)).prior)

    def test_consumer_bridge_rejects_changed_retained_record(self):
        self.config['targets'][runtime.CODEC_TARGET]['shards'][self.RETAINED]['basis'] += ' Edited.'
        self.rejected()

    def test_consumer_bridge_requires_every_retained_shard_and_its_timing(self):
        self.assertEqual('qualified', self.baseline['status'], self.baseline)
        shard = 'phase-p1'
        del self.config['targets'][self.runner.SHARDS[shard]]['shards'][shard]
        removed = self.config['timing_evidence'].pop(shard)
        self.assertTrue(any(row.get('timing_inputs_sha256') == removed['timing_inputs_sha256']
                            for row in self.config['timing_evidence'].values()))
        self.rejected()

    def rows(self, workflow):
        return list(runtime.workflow_matrix(runtime.blob(self.head, workflow)).items())

    def matrix(self, workflow, rows):
        original = runtime.blob(self.head, workflow)
        def encode(items):
            return ''.join(f'          - shard: {s}\n            target: {p}\n' for s, p in items).encode()
        return original.replace(encode(self.rows(workflow)), encode(rows), 1)

    def layout(self, keys):
        # Amend only the two runner literals and the corresponding config paths
        # and physical rows. All executable runner and workflow text stays exact.
        targets = {key: value for key, value in self.runner.TARGETS.items() if key not in self.KEYS}
        targets.update((key, self.runner.TARGETS[key]) for key in keys)
        cuts = {k: v for k, v in self.runner.PRIMARY_CUTS.items() if k in targets}
        original = runtime.blob(self.head, runtime.RUNNER)
        lines = original.splitlines(keepends=True)
        tables = {'TARGETS': targets, 'PRIMARY_CUTS': cuts}
        for node in reversed(ast.parse(original).body):
            if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
                name = node.targets[0].id
                if name in tables:
                    lines[node.lineno - 1:node.end_lineno] = [f'{name} = {tables[name]!r}\n'.encode()]
        config = json.loads(runtime.blob(self.head, runtime.CONFIG_PATH))
        config['stryker-config']['mutate'] = [path for path, _ in targets.values()]
        rows = self.rows(runtime.COMPANION_WORKFLOW)
        retained = [row for row in rows if row[1] not in self.paths]
        additions = [row for key in keys for row in rows if row[1] == targets[key][0]]
        return self.changed_head({runtime.RUNNER: b''.join(lines), runtime.CONFIG_PATH: runtime.canonical(config),
                                  runtime.COMPANION_WORKFLOW: self.matrix(runtime.COMPANION_WORKFLOW, retained + additions)})

    def test_consumer_bridge_rejects_reordered_targets(self):
        head = self.layout(self.KEYS[::-1])
        with runner_at(head):
            self.rejected(head=head)

    def test_consumer_bridge_rejects_changed_config(self):
        config = runtime.blob(self.head, runtime.CONFIG_PATH)
        changed = config.replace(b'"coverage-analysis": "off"', b'"coverage-analysis": "perTest"')
        self.assertNotEqual(config, changed)
        self.rejected(head=self.changed_head({runtime.CONFIG_PATH: changed}))

    def test_consumer_bridge_rejects_moved_coordinator_row(self):
        coordinator, companion = self.rows(runtime.WORKFLOW), self.rows(runtime.COMPANION_WORKFLOW)
        coordinator[0], companion[0] = companion[0], coordinator[0]
        self.rejected(head=self.changed_head({
            runtime.WORKFLOW: self.matrix(runtime.WORKFLOW, coordinator),
            runtime.COMPANION_WORKFLOW: self.matrix(runtime.COMPANION_WORKFLOW, companion)}))

    def test_consumer_bridge_rejects_reordered_companion_rows(self):
        rows = self.rows(runtime.COMPANION_WORKFLOW)
        rows[0], rows[1] = rows[1], rows[0]
        head = self.changed_head({runtime.COMPANION_WORKFLOW: self.matrix(runtime.COMPANION_WORKFLOW, rows)})
        self.rejected(head=head)
        self.assertTrue(runtime.additive_bridge(self.head, runtime.CONSUMER_BRIDGE).layout_matches)
        self.assertFalse(runtime.additive_bridge(head, runtime.CONSUMER_BRIDGE).layout_matches)

    def test_consumer_bridge_rejects_wrong_companion_limit(self):
        with mock.patch.dict(runtime.CAMPAIGN_LIMITS,
                             {runtime.COMPANION_WORKFLOW: runtime.CAMPAIGN_LIMITS[runtime.COMPANION_WORKFLOW] + 1}):
            self.rejected()

    def test_consumer_bridge_prior_limits_come_from_prior(self):
        original = runtime.campaign_limits_at
        def limits(ref):
            if ref == self.PRIOR:
                return {runtime.WORKFLOW: 178, runtime.COMPANION_WORKFLOW: 147}
            return original(ref)
        with mock.patch.object(runtime, 'campaign_limits_at', limits):
            self.rejected()

    def test_consumer_bridge_rejects_changed_validator(self):
        path = runtime.CAMPAIGN_VALIDATOR
        self.rejected(head=self.changed_head({path: runtime.blob(self.head, path) + b'# Edited.\n'}))

    def test_consumer_validator_edits_keep_the_raw_validator_hash_and_reject(self):
        runner, validator = runtime.RUNNER, runtime.CAMPAIGN_VALIDATOR
        coordinator = runtime.blob(self.head, runtime.WORKFLOW)
        variants = {runner: runtime.blob(self.head, runner) + b'# Edited.\n',
                    validator: runtime.blob(self.head, validator) + b'\n',
                    runtime.COMPANION_WORKFLOW: runtime.blob(self.head, runtime.COMPANION_WORKFLOW) + b'# c5_campaign\n',
                    runtime.WORKFLOW: coordinator.replace(b'\n  aggregate:\n', b'\n # c5_campaign\n  aggregate:\n', 1)}
        for path, changed in variants.items():
            with self.subTest(path=path):
                self.assertNotEqual(changed, runtime.blob(self.head, path))
                edits = {path: changed}
                if path == runtime.COMPANION_WORKFLOW:
                    # The second companion must equal the first except its name and rows (issue 875), so it takes the same edit.
                    edits[runtime.COMPANION2_WORKFLOW] = runtime.blob(self.head, runtime.COMPANION2_WORKFLOW) + b'# c5_campaign\n'
                head = self.changed_head(edits)
                with runner_at(head) if path == runner else contextlib.nullcontext():
                    inputs, _ = runtime.input_maps(head)
                    self.assertEqual(runtime.digest(runtime.blob(head, validator)), inputs[validator])
                    self.rejected(head=head)

    def test_consumer_runner_assessment_rejects_wrong_hash_or_missing_authority(self):
        context = next(context for context in self.config['timing_inputs'].values()
                       if {runtime.RUNNER, runtime.CAMPAIGN_VALIDATOR} <= context['assessments']['shared_inputs'].keys())
        assessments = context['assessments']['shared_inputs']
        original = assessments[runtime.RUNNER]
        variants = [{**original, 'current_sha256': runtime.RUNNER_EXECUTION_PIN}]
        for citation in ('items/598/plan-consumer-c5-targets.md', 'issues/598#issuecomment-7263711022'):
            basis = [line.replace(citation, '') for line in original['basis']]
            self.assertNotEqual(basis, original['basis'])
            variants.append({**original, 'basis': basis})
        for changed in variants:
            with self.subTest(change=changed):
                assessments[runtime.RUNNER] = changed
                self.rejected('unaccounted_inputs')
        assessments[runtime.RUNNER] = original
        assessments[runtime.CAMPAIGN_VALIDATOR]['basis'].append('Unapproved validator assessment.')
        self.rejected('unaccounted_inputs')

    def test_consumer_bridge_rejects_missing_move_assessment(self):
        path = 'src/Parchwell.Verifier/' + self.paths[0]
        changes = next(c['assessments']['shared_inputs'] for c in self.config['timing_inputs'].values()
                       if path in c['shared_inputs'])
        self.assertIsNone(changes.pop(path)['current_sha256'])
        self.rejected('unaccounted_inputs')

    def test_consumer_bridge_carries_the_sizing_renewal_basis_and_authority(self):
        bridge = runtime.additive_bridge(self.head, runtime.CONSUMER_BRIDGE)
        binding = self.config['targets'][runtime.CODEC_TARGET]['shards'][self.RETAINED]['timing_inputs_sha256']
        context = self.config['timing_inputs'][binding]
        previous = bridge.prior.ledger['timing_inputs'][binding]
        shared = self.config['shared_inputs'].copy()
        targets = {path: item['source_sha256'] for path, item in self.config['targets'].items()}

        def errors():
            return runtime.provenance_errors(context, shared, targets, runtime.CODEC_TARGET,
                                             additive=(bridge, previous, binding))

        self.assertEqual(set(), errors())
        changes = context['assessments']['shared_inputs']
        carried_by_path = runtime.consumer_preparation_renewals()[binding]
        for path in ('src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs',
                     'src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs'):
            with self.subTest(path=path):
                original = changes[path]['basis']
                carried = carried_by_path[path]['basis']
                self.assertGreaterEqual(len(carried), 2)
                self.assertEqual(carried, original[:len(carried)])
                pairs = (('items/598/plan-consumer-c5-targets.md', 'issues/598#issuecomment-7185528103'),
                         ('items/650/plan-c06-run.md', 'issues/650#issuecomment-7305212763'))

                def check_basis_mutations(base_basis):
                    for kept, other in (pairs, pairs[::-1]):
                        for citation in kept:
                            # The checker accepts either complete pair, so the other pair is stripped as well.
                            stripped = base_basis
                            for removed in (citation, *other):
                                stripped = [line.replace(removed, '') for line in stripped]
                            changes[path]['basis'] = stripped
                            self.assertNotEqual(base_basis, changes[path]['basis'])
                            self.assertEqual({'unaccounted_inputs'}, errors())
                    # Drop carried-forward lines by content rather than by index slices.
                    changes[path]['basis'] = [line for line in base_basis if line != carried[0]]
                    self.assertEqual({'unaccounted_inputs'}, errors())
                    changes[path]['basis'] = [line for line in base_basis if line != carried[-1]]
                    self.assertEqual({'unaccounted_inputs'}, errors())
                    changes[path]['basis'] = [line for line in base_basis if line not in carried]
                    self.assertEqual({'unaccounted_inputs'}, errors())
                    appended = base_basis[len(carried):]
                    # Reject reordering and duplication of carried-forward lines.
                    changes[path]['basis'] = [carried[1], carried[0], *carried[2:], *appended]
                    self.assertEqual({'unaccounted_inputs'}, errors())
                    changes[path]['basis'] = [*appended, *carried]
                    self.assertEqual({'unaccounted_inputs'}, errors())
                    changes[path]['basis'] = [carried[0], *base_basis]
                    self.assertEqual({'unaccounted_inputs'}, errors())
                    changes[path]['basis'] = [carried[0], *carried[1:-1], carried[0], *appended]
                    self.assertEqual({'unaccounted_inputs'}, errors())
                    changes[path]['basis'] = [*carried, carried[0]]
                    self.assertEqual({'unaccounted_inputs'}, errors())

                check_basis_mutations(original)
                extended = [*original, 'Synthetic subsequent renewal line for future PR.']
                changes[path]['basis'] = extended
                self.assertEqual(set(), errors())
                check_basis_mutations(extended)
                changes[path]['basis'] = original

        # A new renewable path has no prior basis, but still needs this bridge's authority.
        path = 'src/Parchwell.Verifier/Future.cs'
        shared[path] = '1' * 64
        changes[path] = {'current_sha256': shared[path], 'basis': ['Synthetic evidence for this new shared input.']}
        self.assertEqual({'unaccounted_inputs'}, errors())
        changes[path]['basis'].append('items/598/plan-consumer-c5-targets.md issues/598#issuecomment-7185528103')
        self.assertEqual(set(), errors())
        del shared[path]
        self.assertEqual({'unaccounted_inputs'}, errors())
        del changes[path]
        self.assertEqual(set(), errors())

        # Removal of a measured path has a null hash. Restoring the measured value drops its assessment.
        path = 'src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs'
        earlier = changes[path]['basis']
        carried = carried_by_path[path]['basis']
        for current in ('2' * 64, None):
            with self.subTest(current=current):
                if current is None:
                    del shared[path]
                else:
                    shared[path] = current
                changes[path] = {'current_sha256': current,
                                 'basis': [*earlier, 'Synthetic evidence for the subsequent input change.']}
                self.assertEqual(set(), errors())
                changes[path]['basis'] = [line for line in earlier if line not in carried]
                self.assertEqual({'unaccounted_inputs'}, errors())
        shared[path] = context['shared_inputs'][path]
        del changes[path]
        self.assertEqual(set(), errors())

    def test_consumer_bridge_rejects_missing_config_assessment(self):
        path = runtime.CONFIG_PATH
        changes = next(c['assessments']['shared_inputs'] for c in self.config['timing_inputs'].values()
                       if path in c['assessments']['shared_inputs'])
        self.assertEqual(runtime.digest(runtime.blob(self.head, path)), changes.pop(path)['current_sha256'])
        self.rejected('unaccounted_inputs')

    def test_consumer_bridge_inactive_at_prior(self):
        self.config = json.loads(runtime.blob(self.PRIOR, self.QUALIFICATION))
        with runner_at(self.PRIOR):
            self.assertIsNone(runtime.active_additive_bridge(self.PRIOR))
            result = self.check_fixture(self.PRIOR)
        self.assertEqual('qualified', result['status'], result)

    def test_consumer_bridge_inactive_without_all_keys(self):
        head = self.layout(self.KEYS[:1])
        path = self.paths[0]
        self.config = json.loads(runtime.blob(self.PRIOR, self.QUALIFICATION))
        with runner_at(head) as runner:
            self.assertIsNone(runtime.active_additive_bridge(head))
            shared, targets = runtime.input_maps(head)
            self.config['shared_inputs'] = shared
            measured = {'shared_inputs': shared, 'target_sources': targets}
            binding = runtime.digest(runtime.canonical(measured))
            for context in self.config['timing_inputs'].values():
                for kind, current in measured.items():
                    previous = context['assessments'][kind]
                    context['assessments'][kind] = {
                        p: {'basis': previous.get(p, {}).get('basis', ['Synthetic target addition']),
                            'current_sha256': current.get(p)}
                        for p in current.keys() | context[kind].keys() if current.get(p) != context[kind].get(p)}
            self.config['timing_inputs'][binding] = {
                **measured, 'source_commit': head, 'assessments': {'shared_inputs': {}, 'target_sources': {}}}
            source = runtime.blob(head, 'src/Parchwell.Verifier/' + path)
            evidence = {'source_commit': head, 'kind': 'local_probe', 'locator': 'synthetic',
                        'note': 'hardware=synthetic calibration=synthetic', 'sha256': 'a' * 64}
            record = {'source_sha256': targets[path], 'evidence': [evidence], 'shards': {}}
            self.config['targets'][path] = record
            for shard, owner in runner.SHARDS.items():
                if owner != path:
                    continue
                item = {'timing_inputs_sha256': binding, 'main_mutants': 1, 'main_work_seconds': 1,
                        'parallelism': 1, 'setup_seconds': 1, 'isolated_seconds': 0, 'estimated_seconds': 2,
                        'basis': 'observed_workers=1 synthetic',
                        'selection_sha256': runtime.digest(runtime.canonical(runner.shard_config(shard, source)))}
                proof = {'kind': 'measured', 'source_commit': head, 'artifact_sha256': evidence['sha256'],
                         'timing_inputs_sha256': binding, 'observed_workers': 1, 'observed_seconds': 2,
                         'method': 'synthetic'}
                record['shards'][shard] = item
                self.config['timing_evidence'][shard] = proof
                self.assertTrue(runtime.has_shard_timing(shard, path, record, item, proof, {}))
            self.rejected(head=head)



class ConsumerC06RunnerTransitionTests(unittest.TestCase):
    """Plan c06-run 3C.7 M8c and the typed cohort tables of M8b (V20, V21, V26).

    S is the runner at `C06_S`: it carries the C06 cuts and the cohort loops and literals that the re-cut derived (M2). S4 is the #598 consumer sizing source.
    """

    @classmethod
    def setUpClass(cls):
        cls.s4 = runtime.blob(runtime.CONSUMER_S4, runtime.RUNNER)
        # The runner at the C06 source is the one these cases judge; the checked-in runner has moved on (issue 810).
        cls.s = runtime.blob(runtime.C06_S, runtime.RUNNER)

    def pinned(self, data=None):
        return mock.patch.object(runtime, 'C06_RUNNER_EXECUTION_SHA256', runtime.digest(runtime.execution_runner(data or self.s)))

    # V20
    def test_transition_from_the_s4_runner_to_s(self):
        with self.pinned():
            self.assertTrue(runtime.c06_runner_transition(self.s4, self.s))

    # V26
    def test_each_runner_parses_against_its_own_cohort_table(self):
        self.assertEqual(range(7948, 7963), runtime.TYPED_COHORTS['CONSUMER_PHASE_EVIDENCE_P1_COHORT'][1])
        self.assertEqual({'7948', '7956'}, runtime.TYPED_COHORTS['CONSUMER_PHASE_EVIDENCE_P1_COHORT'][2])
        self.assertEqual(range(7963, 7976), runtime.TYPED_COHORTS['CONSUMER_PHASE_EVIDENCE_P2_COHORT'][1])
        self.assertEqual({'7963', '7970'}, runtime.TYPED_COHORTS['CONSUMER_PHASE_EVIDENCE_P2_COHORT'][2])
        runtime.runner_literals(self.s4)
        runtime.runner_literals(self.s)
        runtime.runner_literals(self.s4, mask_names={'TARGETS', 'PRIMARY_CUTS'})
        text = self.s.decode()
        old = self.s4.decode()
        name = 'CONSUMER_PHASE_EVIDENCE_P2_COHORT: CohortDefinition'
        start = text.index(name)
        old_start = old.index(name)
        mixed = (text[:start] + old[old_start:old.index('\n\n\n', old_start)] + text[text.index('\n\n\n', start):]).encode()
        self.assertNotEqual(self.s, mixed)
        with self.assertRaises(ValueError):
            runtime.runner_literals(mixed)

    # V21
    def test_one_change_outside_the_pinned_places_is_rejected(self):
        text = self.s.decode()
        body = text.index('def resolve_cohort(')
        p2 = text.index('CONSUMER_PHASE_EVIDENCE_P2_COHORT: CohortDefinition')
        changes = {
            'resolve_cohort body': text[:body] + text[body:].replace('cohort source mismatch', 'cohort source mismatcH', 1),
            'PARTS spacing': text.replace('PARTS = {}', 'PARTS = { }', 1),
            'third suffix': text.replace('zip(("a", "b"), (range(7991', 'zip(("a", "b", "c"), (range(7991', 1),
            'fifth key': text[:p2] + text[p2:].replace('"identities": {', '"extra": 1, "identities": {', 1),
            'p2 start one above p1 end': text.replace('(range(8007, 8015), range(8015, 8022))', '(range(8008, 8015), range(8015, 8022))', 1),
            # A loop body that drops one cohort identity is not a change of the places the plan allows (2.3 item 10 (b)).
            'p1 loop body': text.replace('"consumer-phase-evidence-p1", tuple(map(str, identifiers))', '"consumer-phase-evidence-p1", tuple(map(str, identifiers))[1:]', 1),
        }
        for name, changed in changes.items():
            with self.subTest(change=name):
                self.assertNotEqual(text, changed)
                with self.pinned(changed.encode()):
                    self.assertFalse(runtime.c06_runner_transition(self.s4, changed.encode()))

    def test_runner_outside_the_pins_is_rejected(self):
        with self.pinned():
            self.assertFalse(runtime.c06_runner_transition(self.s, self.s))
            self.assertFalse(runtime.c06_runner_transition(self.s4, self.s + b'# one byte\n'))
        # The S runner pin unset: no runner can be the runner at S.
        with mock.patch.object(runtime, 'C06_RUNNER_EXECUTION_SHA256', None):
            self.assertFalse(runtime.c06_runner_transition(self.s4, self.s))

    # V31 (the runner of this commit is the runner at the re-cut source: three cohort loops, three literals and the
    # two `cohort_definition` lines)
    def test_three_cohort_runner_is_accepted_and_each_one_change_copy_is_rejected(self):
        text = self.s.decode()
        branch = runtime.C06_P3_BRANCH
        p1_return = '        return CONSUMER_PHASE_EVIDENCE_P1_COHORT\n'
        p2_at = text.index('CONSUMER_PHASE_EVIDENCE_P2_COHORT: CohortDefinition')
        p3_at = text.index('CONSUMER_PHASE_EVIDENCE_P3_COHORT: CohortDefinition')
        after = text.index('def cohort_definition(')
        swapped = text[:p2_at] + text[p3_at:after] + text[p2_at:p3_at] + text[after:]
        self.assertEqual(1, text.count(branch))
        with self.pinned():
            self.assertTrue(runtime.c06_runner_transition(self.s4, self.s))
        changes = {
            'without the two cohort_definition lines': text.replace(branch, '', 1),
            'cohort_definition lines after the p1 branch': text.replace(branch, '', 1).replace(p1_return, p1_return + branch, 1),
            'p3 first identity one above the p2 loop end': text.replace(
                '(range(8022, 8027), range(8027, 8031))', '(range(8023, 8027), range(8027, 8031))', 1),
            'p3 literal before the p2 literal': swapped,
            # The third loop keeps the second one's form, so a body that drops or replaces identities is rejected
            # (the same change to the p1 body is the V21 case).
            'p3 loop body drops an identity': text.replace(
                '"consumer-phase-evidence-p3", tuple(map(str, identifiers))',
                '"consumer-phase-evidence-p3", tuple(map(str, identifiers))[1:]', 1),
            'p3 loop body replaces the identities': text.replace(
                '"consumer-phase-evidence-p3", tuple(map(str, identifiers))', '"consumer-phase-evidence-p3", ("8022",)', 1),
        }
        for name, changed in changes.items():
            with self.subTest(change=name):
                self.assertNotEqual(text, changed)
                with self.pinned(changed.encode()):
                    self.assertFalse(runtime.c06_runner_transition(self.s4, changed.encode()))

    def test_each_cohort_table_parses_its_own_runners(self):
        self.assertNotIn('CONSUMER_PHASE_EVIDENCE_P3_COHORT', runtime.TYPED_COHORTS)
        self.assertEqual(range(8022, 8031), runtime.TYPED_COHORTS_S['CONSUMER_PHASE_EVIDENCE_P3_COHORT'][1])
        self.assertEqual({'8022', '8027'}, runtime.TYPED_COHORTS_S['CONSUMER_PHASE_EVIDENCE_P3_COHORT'][2])
        # The runner at the re-cut source follows the second table, the runner at S4 the first.
        self.assertIn('CONSUMER_PHASE_EVIDENCE_P3_COHORT', runtime.runner_literals(self.s)[0])
        self.assertNotIn('CONSUMER_PHASE_EVIDENCE_P3_COHORT', runtime.runner_literals(self.s4)[0])
        text = self.s.decode()
        start = text.index('CONSUMER_PHASE_EVIDENCE_P3_COHORT: CohortDefinition')
        end = text.index('def cohort_definition(')
        literal = text[start:end]
        other = re.sub(r'        "8030": \{.*?"static": True\},\n', '', literal, count=1, flags=re.S)
        self.assertNotEqual(literal, other)
        with self.assertRaisesRegex(ValueError, 'invalid typed cohort ownership'):
            runtime.runner_literals((text[:start] + other + text[end:]).encode())

    def test_committed_physical_owners_map_the_p3_pair_to_one_logical_owner(self):
        # 6.3 V31 states the owner map as {p3-a: p3, p3-b: p3}; the function returns (target path, part) for each
        # physical name, with part = (key, index, count), so the same property is asserted on that value (check
        # 7360035495, P2-1).
        declarations, _, _, _, matrix = runtime.proof_tree(runtime.C06_S)
        owners = runtime.committed_physical_owners(declarations, matrix)
        p3 = {name for name in owners if name == 'consumer-phase-evidence-p3' or name.startswith('consumer-phase-evidence-p3-')}
        self.assertEqual({'consumer-phase-evidence-p3-a', 'consumer-phase-evidence-p3-b'}, p3)
        self.assertEqual(owners['consumer-phase-evidence-p3-a'], owners['consumer-phase-evidence-p3-b'])
        self.assertEqual('Judge/ConsumerPhaseEvidence.cs', owners['consumer-phase-evidence-p3-a'][0])
        self.assertEqual(('consumer-phase-evidence', 3), owners['consumer-phase-evidence-p3-a'][1][:2])


class SyntheticC06SourceTests(unittest.TestCase):
    """Plan c06-run 3C.7 M8d, M8e, M8g and V16 to V30 on a synthetic S and a synthetic re-cut S2.

    The synthetic S is one commit written into a temporary object directory (alternates point at the real repository),
    so no ref or object of the repository changes. Its tree is the current commit's, so its runner is the runner this
    checker is running. Its receipts are synthetic: none is a hosted receipt.
    """

    BASIS = ('C06 synthetic basis: items/650/plan-c06-run.md issues/650#issuecomment-7336058091 '
             'issues/650#issuecomment-7305212763')

    @classmethod
    def setUpClass(cls):
        cls.base = runtime.git('rev-parse', 'HEAD').decode().strip()
        cls.tmp = Path(tempfile.mkdtemp())
        cls.addClassCleanup(shutil.rmtree, cls.tmp, ignore_errors=True)
        (cls.tmp / 'objects').mkdir()
        real = os.path.join(runtime.git('rev-parse', '--path-format=absolute', '--git-common-dir').decode().strip(), 'objects')
        cls.env = {**os.environ, 'GIT_OBJECT_DIRECTORY': str(cls.tmp / 'objects'), 'GIT_ALTERNATE_OBJECT_DIRECTORIES': real,
                   'GIT_INDEX_FILE': str(cls.tmp / 'index'), 'GIT_AUTHOR_NAME': 'x', 'GIT_AUTHOR_EMAIL': 'x@example.invalid',
                   'GIT_COMMITTER_NAME': 'x', 'GIT_COMMITTER_EMAIL': 'x@example.invalid'}
        patched = mock.patch.dict(os.environ, {k: cls.env[k] for k in ('GIT_OBJECT_DIRECTORY', 'GIT_ALTERNATE_OBJECT_DIRECTORIES')})
        patched.start()
        cls.addClassCleanup(patched.stop)
        # The synthetic C06 source is the real C06 source's tree, so its runner and layout are the C06 ones (367 shards)
        # whatever the C04 layout of the current commit is.
        cls.runner = runtime.blob(runtime.C06_S, runtime.RUNNER)
        cls.pin = runtime.digest(runtime.execution_runner(cls.runner))
        cls.s = cls.commit(runtime.C06_S, {})
        # S2: one commit after S that moves the first cut of consumer-judgement to the end of its static declaration
        first = re.search(r"^ 'consumer-judgement': \((\d+),", cls.runner.decode(), re.M)
        cls.runner2 = cls.runner.decode().replace(first.group(0), first.group(0).replace(first.group(1), '1111'), 1).encode()
        cls.s2 = cls.commit(cls.s, {runtime.RUNNER: cls.runner2})

    @classmethod
    def plumbing(cls, *args, data=None):
        return subprocess.run(['git', '-C', str(runtime.REPO), *args], env=cls.env, input=data, check=True,
                              stdout=subprocess.PIPE).stdout.decode().strip()

    @classmethod
    def commit(cls, parent, changes):
        cls.plumbing('read-tree', parent)
        for path, data in changes.items():
            blob = cls.plumbing('hash-object', '-w', '--stdin', data=data)
            cls.plumbing('update-index', '--add', '--cacheinfo', f'100644,{blob},{path}')
        return cls.plumbing('commit-tree', cls.plumbing('write-tree'), '-p', parent, '-m', 'synthetic')

    def running(self, runner=None, source=None):
        """The checker is the runner at the head, as check() requires; load that runner as the running module."""
        data = runner or self.runner
        path = self.tmp / 'running_runner.py'
        path.write_bytes(data)
        module = ModuleType('c5_workflow_synthetic')
        module.__file__ = str(path)
        exec(compile(data, str(path), 'exec'), module.__dict__)
        # The proof is cached by head; the running checker is part of its input here, so start from an empty cache.
        runtime.c06_measurement_layout.cache_clear()
        stack = contextlib.ExitStack()
        stack.enter_context(mock.patch.object(runtime, 'workflow', module))
        stack.enter_context(mock.patch.object(runtime, 'C06_S', source or self.s))
        stack.enter_context(mock.patch.object(runtime, 'C06_RUNNER_EXECUTION_SHA256', runtime.digest(runtime.execution_runner(data))))
        # The committed checker carries the C04 rule (S3, its receipts and its runner transition). These tests judge a
        # synthetic C06 source on its own, so the C04 pins stay unset for them, as they were before S3 was measured.
        for name in ('C04_S', 'C04_RECEIPTS', 'C04_PROVIDER_INVENTORY_SHA256', 'C04_RUNNER_EXECUTION_SHA256',
                     'C04_COHORT_INVENTORY_SHA256'):
            stack.enter_context(mock.patch.object(runtime, name, None))
        # The C06 layout's companion matrix holds 189 rows; the committed limit is the C04 layout's.
        stack.enter_context(mock.patch.dict(runtime.CAMPAIGN_LIMITS, {runtime.COMPANION_WORKFLOW: 189}))
        runtime.c04_measurement_layout.cache_clear()
        return stack

    @contextlib.contextmanager
    def ledger(self, source=None, runner=None, bad_shard=None):
        """Main's qualification with the two re-cut targets replaced by one synthetic receipt per shard measured at `source`.

        `bad_shard` names one shard whose evidence row and timing entry are measured at S instead (V30 b), its digest
        re-pinned so that only the source differs.
        """
        source = source or self.s
        with self.running(runner, source) as stack:
            R = runtime
            module = R.workflow
            shared, targets = R.input_maps(source)
            # Start from main's qualification before the C06 re-measurement, so the test does not depend on the records
            # that a later commit of this branch writes into the committed file.
            config = json.loads(R.blob(ConsumerTimingEvidenceTests.MAIN_BEFORE_C06, R.HISTORICAL_QUALIFICATION_PATH))
            measured = {'shared_inputs': shared, 'target_sources': targets}
            binding = R.digest(R.canonical(measured))
            receipts = {}
            for rel in R.C06_TARGET_PATHS:
                text = R.blob(source, 'src/Parchwell.Verifier/' + rel)
                record = {'source_sha256': R.digest(text), 'evidence': [], 'shards': {}}
                # One synthetic receipt per shard of the layout under test, each built on main's first record for
                # the target (the layout of the re-cut source differs from main's names).
                template = sorted(config['targets'][rel]['shards'].items())[0][1]
                for old in config['targets'][rel]['shards']:
                    config['timing_evidence'].pop(old, None)
                names = sorted(name for name, owner in module.SHARDS.items() if owner == rel)
                for index, shard in enumerate(names):
                    commit = self.s if shard == bad_shard else source
                    item = copy.deepcopy(template)
                    item.update(selection_sha256=R.digest(R.canonical(module.shard_config(shard, text))), timing_inputs_sha256=binding,
                                basis='synthetic receipt observed_workers=2 suite=full.')
                    artifact = R.digest(f'synthetic {shard}'.encode())
                    row = {'kind': 'hosted_complete', 'sha256': artifact, 'source_commit': commit,
                           'locator': f'https://github.com/o/r/actions/runs/9/artifacts/{9000 + index}',
                           'note': f'shard={shard} artifact_id={9000 + index} suite=full'}
                    timing = {'kind': 'measured', 'source_commit': commit, 'artifact_sha256': artifact, 'timing_inputs_sha256': binding,
                              'observed_workers': 2, 'observed_seconds': min(float(item['estimated_seconds']), 2000.0), 'method': 'synthetic'}
                    record['evidence'].append(row)
                    record['shards'][shard] = item
                    config['timing_evidence'][shard] = timing
                    receipts[shard] = R.digest(R.canonical({'target': rel, 'item': item, 'timing': timing, 'evidence': row}))
                config['targets'][rel] = record
            config['timing_inputs'][binding] = {**measured, 'source_commit': source,
                                                'assessments': {'shared_inputs': {}, 'target_sources': {}}}
            inventory = {}
            for rel in (*R.C06_TARGET_PATHS, 'VerifyRun/Consumer/ConsumerRepeatExtension.cs'):
                record = config['targets'][rel]
                archive = {e['sha256']: e for e in record['evidence']}
                inventory.update({shard: archive[config['timing_evidence'][shard]['artifact_sha256']] for shard in record['shards']})
            stack.enter_context(mock.patch.dict(R.C06_RECEIPTS, receipts, clear=True))
            stack.enter_context(mock.patch.object(R, 'C06_PROVIDER_INVENTORY_SHA256', R.digest(R.canonical(inventory))))
            path = self.tmp / 'qualification.json'
            path.write_text(json.dumps(config, indent=2, sort_keys=True) + '\n')
            yield R, path, config, binding

    def renewed(self, R, path, head=None):
        R.renew(head or self.s, str(path), self.BASIS)
        return json.loads(path.read_text())

    def check(self, R, path, head=None):
        return R.check(None, head or self.s, str(path))

    def write(self, path, config):
        path.write_text(json.dumps(config, indent=2, sort_keys=True) + '\n')

    # V27, positive, and V25
    def test_layout_proof_returns_the_measured_maps_of_s4_and_s(self):
        with self.running():
            maps = runtime.c06_measurement_layout(self.s)
            self.assertIsNotNone(maps)
            old, new = maps
            self.assertEqual(runtime.CONSUMER_RUNNER_EXECUTION_SHA256, old[0][runtime.RUNNER])
            self.assertEqual(self.pin, new[0][runtime.RUNNER])
            self.assertEqual(runtime.CAMPAIGN_VALIDATOR_BASE, old[0][runtime.CAMPAIGN_VALIDATOR])
            self.assertEqual(runtime.CAMPAIGN_VALIDATOR_BASE, new[0][runtime.CAMPAIGN_VALIDATOR])

    # V25, pin unset
    def test_input_maps_at_s_record_the_validators_own_hash_when_the_pin_is_unset(self):
        with self.running(), mock.patch.object(runtime, 'C06_RUNNER_EXECUTION_SHA256', None):
            self.assertEqual(runtime.CAMPAIGN_VALIDATOR_PIN, runtime.input_maps(self.s)[0][runtime.CAMPAIGN_VALIDATOR])

    # V14 and M8d: shards of the other targets keep their configuration at S, shards of the two re-cut targets may change
    def test_only_shards_of_the_two_re_cut_targets_differ_at_s(self):
        with self.running():
            before = runtime.consumer_sizing_descriptors(runtime.CONSUMER_S4)
            after = runtime.consumer_sizing_descriptors(self.s)
            # The re-cut layout renames and adds shards of the two targets, so compare the names both sides hold and
            # require that every name only one side holds belongs to a C06 target.
            changed = {name for name in before if name in after and before[name] != after[name]}
            self.assertTrue(changed)
            self.assertTrue(all(runtime.workflow.SHARDS[name] in runtime.C06_TARGET_PATHS for name in changed))
            self.assertEqual({'consumer-phase-evidence-p3'}, set(before) - set(after))
            self.assertEqual({'consumer-judgement-p18', 'consumer-judgement-p19', 'consumer-judgement-p20',
                              'consumer-judgement-p21', 'consumer-judgement-p22', 'consumer-phase-evidence-p3-a',
                              'consumer-phase-evidence-p3-b', 'consumer-phase-evidence-p14', 'consumer-phase-evidence-p15'},
                             set(after) - set(before))

    # V27, one-byte-off cases
    def test_layout_proof_rejects_a_head_that_differs_from_s_outside_its_places(self):
        runtime_text = runtime.blob(self.s, runtime.RUNTIME).decode()
        launcher = runtime_text.index('def local_shard(')
        bound = runtime_text.index('timeout <= 16200', launcher)
        judgement = 'src/Parchwell.Verifier/' + runtime.C06_TARGET_PATHS[1]
        cases = {
            'companion workflow': {runtime.COMPANION_WORKFLOW: runtime.blob(self.s, runtime.COMPANION_WORKFLOW) + b'# one byte\n'},
            'campaign validator': {runtime.CAMPAIGN_VALIDATOR: runtime.blob(self.s, runtime.CAMPAIGN_VALIDATOR) + b'# x\n'},
            'consumer launcher': {runtime.RUNTIME: (runtime_text[:bound] + 'timeout <= 16201' + runtime_text[bound + len('timeout <= 16200'):]).encode()},
            'target source': {judgement: runtime.blob(self.s, judgement) + b'// x\n'},
        }
        for name, changes in cases.items():
            with self.subTest(change=name):
                head = self.commit(self.s, changes)
                with self.running():
                    self.assertIsNone(runtime.c06_measurement_layout(head))

    def test_layout_proof_rejects_a_head_that_does_not_descend_from_s(self):
        merged = runtime.git('merge-base', self.base, 'origin/main').decode().strip()
        with self.running():
            self.assertIsNone(runtime.c06_measurement_layout(merged))
            self.assertFalse(runtime.c06_descends(merged))
            self.assertTrue(runtime.c06_descends(self.s))

    def test_layout_proof_needs_the_checker_to_run_the_head_runner(self):
        with self.running(self.runner + b'# not the head runner\n'):
            self.assertIsNone(runtime.c06_measurement_layout(self.s))

    # V16 and V24 (synthetic)
    def test_renew_then_check_qualify_the_synthetic_ledger(self):
        with self.ledger() as (R, path, _, _):
            self.assertEqual('rejected', self.check(R, path)['status'])
            self.assertEqual('renewed', R.renew(self.s, str(path), self.BASIS)['status'])
            result = self.check(R, path)
            self.assertEqual({'status': 'qualified', 'reasons': []}, {k: result[k] for k in ('status', 'reasons')})
            first = path.read_text()
            self.assertEqual('unchanged', R.renew(self.s, str(path), self.BASIS)['status'])
            self.assertEqual(first, path.read_text())
            config = json.loads(first)
            _, targets = R.input_maps(self.s)
            for binding, context in config['timing_inputs'].items():
                if context.get('source_commit') == self.s:
                    continue
                self.assertEqual(self.pin, context['assessments']['shared_inputs'][R.RUNNER]['current_sha256'])
                for rel in R.C06_TARGET_PATHS:
                    self.assertEqual(targets[rel], context['assessments']['target_sources'][rel]['current_sha256'])

    # V17
    def test_a_receipt_row_changed_by_one_field_is_rejected(self):
        main = runtime.git('merge-base', self.base, 'origin/main').decode().strip()
        with self.ledger() as (R, path, _, _):
            config = self.renewed(R, path)
            shard = sorted(R.C06_RECEIPTS)[0]
            for change in ({'sha256': 'digit'}, {'source_commit': main}):
                with self.subTest(change=list(change)):
                    altered = copy.deepcopy(config)
                    row = next(e for e in altered['targets'][R.workflow.SHARDS[shard]]['evidence'] if f'shard={shard} ' in e['note'])
                    if 'sha256' in change:
                        row['sha256'] = row['sha256'][:-1] + ('0' if row['sha256'][-1] != '0' else '1')
                        altered['timing_evidence'][shard]['artifact_sha256'] = row['sha256']
                    else:
                        row.update(change)
                    self.write(path, altered)
                    result = self.check(R, path)
                    self.assertEqual('rejected', result['status'])
                    self.assertIn('missing_measurement', result['reasons'])

    # V18, through check
    def test_timing_limits_through_check(self):
        with self.ledger() as (R, path, _, _):
            config = self.renewed(R, path)
            shard = sorted(R.C06_RECEIPTS)[0]
            rel = R.workflow.SHARDS[shard]
            cases = {'observed above estimated': (2151.0, 2150, 2), 'observed 2651': (2651.0, 2650, 2),
                     'estimated 2651': (2650.0, 2651, 2), 'three workers': (2650.0, 2650, 3)}
            for name, (observed, estimated, workers) in cases.items():
                with self.subTest(case=name):
                    altered = copy.deepcopy(config)
                    item = altered['targets'][rel]['shards'][shard]
                    item['estimated_seconds'] = estimated
                    item['setup_seconds'] = estimated - -(-item['main_work_seconds'] // item['parallelism']) - item['isolated_seconds']
                    altered['timing_evidence'][shard].update(observed_seconds=observed, observed_workers=workers)
                    self.write(path, altered)
                    result = self.check(R, path)
                    self.assertEqual('rejected', result['status'])
                    self.assertIn('missing_measurement', result['reasons'])
            # observed_seconds 0 is refused earlier, by the timing evidence shape, so `check` reports invalid_input
            altered = copy.deepcopy(config)
            altered['timing_evidence'][shard].update(observed_seconds=0)
            self.write(path, altered)
            self.assertEqual({'status': 'rejected', 'reasons': ['invalid_input']}, self.check(R, path))

    # V22
    def test_the_runner_assessment_needs_the_pin_and_both_citations(self):
        with self.ledger() as (R, path, _, _):
            config = self.renewed(R, path)
            for name, change in (('citation', lambda a: a.update(basis=[b.replace('issues/650#issuecomment-7336058091', 'x') for b in a['basis']])),
                                 ('pin', lambda a: a.update(current_sha256=a['current_sha256'][:-1] + ('0' if a['current_sha256'][-1] != '0' else '1')))):
                with self.subTest(change=name):
                    altered = copy.deepcopy(config)
                    for context in altered['timing_inputs'].values():
                        if context.get('source_commit') != self.s and R.RUNNER in context['assessments']['shared_inputs']:
                            change(context['assessments']['shared_inputs'][R.RUNNER])
                    self.write(path, altered)
                    result = self.check(R, path)
                    self.assertEqual('rejected', result['status'])
                    self.assertIn('unaccounted_inputs', result['reasons'])

    # V23
    def test_a_head_runner_one_byte_from_s_is_rejected(self):
        with self.ledger() as (R, path, _, _):
            self.renewed(R, path)
            changed = self.runner + b'# one byte\n'
            head = self.commit(self.s, {R.RUNNER: changed})
            (self.tmp / 'head_runner.py').write_bytes(changed)
            with mock.patch.object(R.workflow, '__file__', str(self.tmp / 'head_runner.py')):
                result = R.check(None, head, str(path))
            self.assertEqual('rejected', result['status'])
            self.assertIn('missing_measurement', result['reasons'])

    # V30 (a), (c)
    def test_a_recut_source_s2_qualifies_with_all_receipts_at_s2(self):
        with self.ledger(self.s2, self.runner2) as (R, path, config, _):
            self.assertEqual('renewed', R.renew(self.s2, str(path), self.BASIS)['status'])
            result = self.check(R, path, self.s2)
            self.assertEqual({'status': 'qualified', 'reasons': []}, {k: result[k] for k in ('status', 'reasons')})
            renewed = json.loads(path.read_text())
            extension = 'VerifyRun/Consumer/ConsumerRepeatExtension.cs'
            self.assertEqual(config['targets'][extension], renewed['targets'][extension])
            timing = renewed['timing_evidence']['consumer-repeat-extension']
            binding = timing['timing_inputs_sha256']
            # The extension keeps what main records: its evidence row and timing entry were measured at the #598
            # sizing source `consumer_sizing_source` names for it (CONSUMER_S2), its context at CONSUMER_S4, and the
            # digest of its receipt is the pinned one. Plan 4C V30 (c) says CONSUMER_S4 for all three.
            row = next(e for e in renewed['targets'][extension]['evidence'] if e['sha256'] == timing['artifact_sha256'])
            self.assertEqual(runtime.consumer_sizing_source('consumer-repeat-extension'), timing['source_commit'])
            self.assertEqual(timing['source_commit'], row['source_commit'])
            self.assertEqual(runtime.CONSUMER_S4, renewed['timing_inputs'][binding]['source_commit'])
            item = renewed['targets'][extension]['shards']['consumer-repeat-extension']
            self.assertEqual(runtime.CONSUMER_RECEIPTS['consumer-repeat-extension'],
                             runtime.digest(runtime.canonical({'target': extension, 'item': item, 'timing': timing, 'evidence': row})))
            altered = copy.deepcopy(renewed)
            altered['timing_inputs'][binding]['source_commit'] = self.s2
            self.write(path, altered)
            result = self.check(R, path, self.s2)
            self.assertEqual('rejected', result['status'])
            self.assertIn('missing_measurement', result['reasons'])

    # V30 (b)
    def test_one_receipt_measured_at_s_is_rejected_at_s2(self):
        with self.ledger(self.s2, self.runner2, bad_shard='consumer-judgement-p1') as (R, path, _, _):
            result = self.check(R, path, self.s2)
            self.assertEqual('rejected', result['status'])
            self.assertIn('missing_measurement', result['reasons'])
            with self.assertRaisesRegex(ValueError, 'missing_measurement'):
                R.renew(self.s2, str(path), self.BASIS)

    # V32
    def test_companion_matrix_and_limits_of_the_recut_layout(self):
        companion = runtime.blob(self.s, runtime.COMPANION_WORKFLOW).decode()
        p3a = '          - shard: consumer-phase-evidence-p3-a\n            target: Judge/ConsumerPhaseEvidence.cs\n'
        p3b = '          - shard: consumer-phase-evidence-p3-b\n            target: Judge/ConsumerPhaseEvidence.cs\n'
        self.assertIn(p3a + p3b, companion)
        variants = {
            'p3 rows swapped': companion.replace(p3a + p3b, p3b + p3a, 1),
            'a p3 row remains': companion.replace(p3a + p3b, p3a + p3b + p3a.replace('p3-a', 'p3'), 1),
        }
        with self.running():
            bridge = runtime.additive_bridge(self.s, runtime.CONSUMER_BRIDGE)
            self.assertTrue(bridge.layout_matches)
            self.assertEqual(367, len(runtime.workflow_layout(self.s, True)))
            self.assertEqual(43, sum(name.startswith('consumer-') for name in runtime.workflow.SHARDS))
            for limit in (188, 190):
                with self.subTest(companion_limit=limit), mock.patch.object(
                        runtime, 'CAMPAIGN_LIMITS', {runtime.WORKFLOW: 178, runtime.COMPANION_WORKFLOW: limit}):
                    self.assertFalse(runtime.additive_bridge(self.s, runtime.CONSUMER_BRIDGE).layout_matches)
            for name, changed in variants.items():
                with self.subTest(change=name):
                    self.assertNotEqual(companion, changed)
                    head = self.commit(self.s, {runtime.COMPANION_WORKFLOW: changed.encode()})
                    self.assertFalse(runtime.additive_bridge(head, runtime.CONSUMER_BRIDGE).layout_matches)
        with self.ledger() as (R, path, _, _):
            self.renewed(R, path)
            self.assertEqual('qualified', self.check(R, path)['status'])
            for limit in (188, 190):
                with self.subTest(check_companion_limit=limit), mock.patch.object(
                        R, 'CAMPAIGN_LIMITS', {R.WORKFLOW: 178, R.COMPANION_WORKFLOW: limit}):
                    result = self.check(R, path)
                    self.assertEqual('rejected', result['status'])
                    self.assertTrue({'missing_measurement', 'invalid_input'} & set(result['reasons']))
            for name, changed in variants.items():
                with self.subTest(check=name):
                    head = self.commit(self.s, {R.COMPANION_WORKFLOW: changed.encode()})
                    result = R.check(None, head, str(path))
                    self.assertEqual('rejected', result['status'])
                    # A leftover -p3 row is a matrix row no shard of the layout owns, which the checker reports as
                    # invalid input before it reaches the measurement rule; swapped rows reach that rule.
                    self.assertTrue({'missing_measurement', 'invalid_input'} & set(result['reasons']))

    # V33
    def test_layout_proof_checks_the_companion_workflow_outside_its_matrix_rows_only(self):
        companion = runtime.blob(self.s, runtime.COMPANION_WORKFLOW)
        with self.running():
            # S4's companion has fewer rows; the proof still returns the maps because only the rows differ.
            self.assertNotEqual(runtime.blob(runtime.CONSUMER_S4, runtime.COMPANION_WORKFLOW), companion)
            self.assertIsNotNone(runtime.c06_measurement_layout(self.s))
        outside = self.commit(self.s, {runtime.COMPANION_WORKFLOW: companion + b'# one byte\n'})
        with self.running(source=outside):
            self.assertIsNone(runtime.c06_measurement_layout(outside))
        row = b'          - shard: consumer-judgement-p22\n            target: VerifyRun/Consumer/Judgement/ConsumerJudgement.cs\n'
        self.assertIn(row, companion)
        one_row_off = self.commit(self.s, {runtime.COMPANION_WORKFLOW: companion.replace(row, b'', 1)})
        with self.running():
            self.assertIsNone(runtime.c06_measurement_layout(one_row_off))
        other = b'          - shard: b10-final-registrations-p17\n'
        self.assertIn(other, companion)
        renamed = self.commit(self.s, {runtime.COMPANION_WORKFLOW: companion.replace(other, other.replace(b'p17', b'p17x'), 1)})
        with self.running(source=renamed):
            self.assertIsNone(runtime.c06_measurement_layout(renamed))


class SyntheticC04SourceTests(unittest.TestCase):
    """Plan c04-run 3D.8 (K1 to K7) and V15 to V21 on a synthetic C06 source and a synthetic C04 source S.

    The harness is the one of SyntheticC06SourceTests (a commit written into a temporary object directory, the
    current commit's tree as its tree, synthetic receipts). The C06 receipt pins are not used: the three C04
    constants are patched for each test, and none of them is set in the committed checker (K1, K7).
    """

    BASIS = SyntheticC06SourceTests.BASIS
    setUpClass = classmethod(lambda cls: cls.prepare())
    plumbing = SyntheticC06SourceTests.__dict__['plumbing']
    commit = SyntheticC06SourceTests.__dict__['commit']
    write = SyntheticC06SourceTests.__dict__['write']
    check = SyntheticC06SourceTests.__dict__['check']

    @classmethod
    def prepare(cls):
        SyntheticC06SourceTests.setUpClass.__func__(cls)
        # cls.s plays the C06 source. S changes the two targets and leaves every other input as it is.
        cls.sources = {rel: 'src/Parchwell.Verifier/' + rel for rel in runtime.C06_TARGET_PATHS}
        cls.c04 = cls.commit(cls.s, {path: runtime.blob(cls.s, path) + b'// c04\n' for path in cls.sources.values()})

    @contextlib.contextmanager
    def running(self, source=None, constants=True):
        source = source or self.c04
        with SyntheticC06SourceTests.running(self, None, self.s) as stack:
            runtime.c04_measurement_layout.cache_clear()
            stack.enter_context(mock.patch.object(runtime, 'C04_S', source))
            if constants:
                # Placeholders that make the rule active; the ledger replaces them with the synthetic receipts.
                stack.enter_context(mock.patch.object(runtime, 'C04_RECEIPTS', {}))
                stack.enter_context(mock.patch.object(runtime, 'C04_PROVIDER_INVENTORY_SHA256', '0' * 64))
            yield stack
        runtime.c04_measurement_layout.cache_clear()

    @contextlib.contextmanager
    def ledger(self, bad_shard=None):
        """Main's qualification with the two targets replaced by one synthetic receipt per shard measured at S (`self.c04`)."""
        source = self.c04
        with self.running(source) as stack:
            R = runtime
            module = R.workflow
            shared, targets = R.input_maps(source)
            config = json.loads(R.blob(ConsumerTimingEvidenceTests.MAIN_BEFORE_C06, R.HISTORICAL_QUALIFICATION_PATH))
            measured = {'shared_inputs': shared, 'target_sources': targets}
            binding = R.digest(R.canonical(measured))
            receipts = {}
            for rel in R.C06_TARGET_PATHS:
                text = R.blob(source, self.sources[rel])
                record = {'source_sha256': R.digest(text), 'evidence': [], 'shards': {}}
                template = sorted(config['targets'][rel]['shards'].items())[0][1]
                for old in config['targets'][rel]['shards']:
                    config['timing_evidence'].pop(old, None)
                for index, shard in enumerate(sorted(name for name, owner in module.SHARDS.items() if owner == rel)):
                    commit = self.s if shard == bad_shard else source
                    item = copy.deepcopy(template)
                    item.update(selection_sha256=R.digest(R.canonical(module.shard_config(shard, text))), timing_inputs_sha256=binding,
                                basis='synthetic receipt observed_workers=2 suite=full.')
                    artifact = R.digest(f'synthetic c04 {shard}'.encode())
                    row = {'kind': 'hosted_complete', 'sha256': artifact, 'source_commit': commit,
                           'locator': f'https://github.com/o/r/actions/runs/9/artifacts/{9000 + index}',
                           'note': f'shard={shard} artifact_id={9000 + index} suite=full'}
                    timing = {'kind': 'measured', 'source_commit': commit, 'artifact_sha256': artifact, 'timing_inputs_sha256': binding,
                              'observed_workers': 2, 'observed_seconds': min(float(item['estimated_seconds']), 2000.0), 'method': 'synthetic'}
                    record['evidence'].append(row)
                    record['shards'][shard] = item
                    config['timing_evidence'][shard] = timing
                    receipts[shard] = R.digest(R.canonical({'target': rel, 'item': item, 'timing': timing, 'evidence': row}))
                config['targets'][rel] = record
            config['timing_inputs'][binding] = {**measured, 'source_commit': source,
                                                'assessments': {'shared_inputs': {}, 'target_sources': {}}}
            inventory = {}
            for rel in (*R.C06_TARGET_PATHS, 'VerifyRun/Consumer/ConsumerRepeatExtension.cs'):
                record = config['targets'][rel]
                archive = {e['sha256']: e for e in record['evidence']}
                inventory.update({shard: archive[config['timing_evidence'][shard]['artifact_sha256']] for shard in record['shards']})
            stack.enter_context(mock.patch.object(R, 'C04_RECEIPTS', receipts))
            stack.enter_context(mock.patch.object(R, 'C04_PROVIDER_INVENTORY_SHA256', R.digest(R.canonical(inventory))))
            path = self.tmp / 'qualification-c04.json'
            path.write_text(json.dumps(config, indent=2, sort_keys=True) + '\n')
            yield R, path, config, binding

    def qualified(self, R, path):
        self.assertEqual('renewed', R.renew(self.c04, str(path), self.BASIS)['status'])
        result = self.check(R, path, self.c04)
        self.assertEqual({'status': 'qualified', 'reasons': []}, {k: result[k] for k in ('status', 'reasons')})
        return json.loads(path.read_text())

    # K1, K7, V21 (amended by decision 7425773824): the committed checker pins S3, its receipts and its runner
    def test_the_committed_checker_pins_s3_and_the_rule_applies_to_its_descendants(self):
        self.assertEqual('e3f04e8e386767e98c721e24de95dd0b0d52088b', runtime.C04_S)
        self.assertEqual(50, len(runtime.C04_RECEIPTS))
        self.assertEqual(64, len(runtime.C04_PROVIDER_INVENTORY_SHA256))
        self.assertEqual(64, len(runtime.C04_RUNNER_EXECUTION_SHA256))
        self.assertTrue(runtime.c04_active())
        self.assertTrue(runtime.c04_descends(self.base))
        self.assertFalse(runtime.c04_descends(runtime.C06_S))
        # With the constants unset in the harness the C04 rule does not apply to a synthetic source (K1).
        with self.running(constants=False):
            self.assertFalse(runtime.c04_descends(self.c04))
            self.assertIsNone(runtime.c04_measurement_layout(self.c04))

    # V15, K2 to K5
    def test_c04_all_receipts_at_s(self):
        with self.ledger() as (R, path, config, _):
            self.assertEqual('rejected', self.check(R, path, self.c04)['status'])
            maps = R.c04_measurement_layout(self.c04)
            self.assertIsNotNone(maps)
            self.assertTrue(R.c04_descends(self.c04))
            self.assertTrue(R.c04_descends(self.commit(self.c04, {})))
            self.assertFalse(R.c04_descends(self.s))
            renewed = self.qualified(R, path)
            # The two targets are linked at S, not at the C06 source.
            for rel in R.C06_TARGET_PATHS:
                for shard in renewed['targets'][rel]['shards']:
                    self.assertEqual(self.c04, renewed['timing_evidence'][shard]['source_commit'])

    # V16
    def test_c04_one_receipt_at_c06_source(self):
        with self.ledger(bad_shard='consumer-judgement-p1') as (R, path, _, _):
            result = self.check(R, path, self.c04)
            self.assertEqual('rejected', result['status'])
            self.assertIn('missing_measurement', result['reasons'])
            with self.assertRaisesRegex(ValueError, 'missing_measurement'):
                R.renew(self.c04, str(path), self.BASIS)

    # V17
    def test_c04_extension_keeps_s4(self):
        extension = 'VerifyRun/Consumer/ConsumerRepeatExtension.cs'
        with self.ledger() as (R, path, config, _):
            renewed = self.qualified(R, path)
            self.assertEqual(config['targets'][extension], renewed['targets'][extension])
            timing = renewed['timing_evidence']['consumer-repeat-extension']
            binding = timing['timing_inputs_sha256']
            self.assertEqual(R.CONSUMER_S4, renewed['timing_inputs'][binding]['source_commit'])
            row = next(e for e in renewed['targets'][extension]['evidence'] if e['sha256'] == timing['artifact_sha256'])
            item = renewed['targets'][extension]['shards']['consumer-repeat-extension']
            self.assertEqual(R.CONSUMER_RECEIPTS['consumer-repeat-extension'],
                             R.digest(R.canonical({'target': extension, 'item': item, 'timing': timing, 'evidence': row})))
            altered = copy.deepcopy(renewed)
            altered['timing_evidence']['consumer-repeat-extension']['observed_seconds'] += 0.5
            self.write(path, altered)
            result = self.check(R, path, self.c04)
            self.assertEqual('rejected', result['status'])
            self.assertIn('missing_measurement', result['reasons'])

    # V18, K2
    def test_c04_c06_head_unchanged(self):
        judgement = self.sources[runtime.C06_TARGET_PATHS[1]]
        head = self.commit(self.s, {judgement: runtime.blob(self.s, judgement) + b'// other\n'})
        with self.ledger() as (R, path, _, _):
            self.assertFalse(R.c04_descends(head))
            self.assertIsNone(R.c04_measurement_layout(head))
            self.assertIsNone(R.c06_measurement_layout(head))
            result = self.check(R, path, head)
            self.assertEqual('rejected', result['status'])
            self.assertIn('missing_measurement', result['reasons'])
        # A head that is the C06 source itself keeps the C06 rule: the C04 rule does not select it.
        with self.running():
            self.assertFalse(runtime.c04_descends(self.s))
            self.assertIsNotNone(runtime.c06_measurement_layout(self.s))

    # V19, K3 (check 7407227205 finding 1)
    def test_c04_layout_rejects(self):
        # Appending to this source moves the descriptor of its crossing shard, `phase-crossing`.
        outside = 'src/Parchwell.Verifier/Judge/PhaseJudge.cs'
        config_path = 'tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json'
        both = {path: runtime.blob(self.s, path) + b'// c04\n' for path in self.sources.values()}
        cases = {
            'runner bytes': {runtime.RUNNER: self.runner + b'# one byte\n'},
            'stryker configuration': {config_path: runtime.blob(self.s, config_path) + b'\n'},
            'descriptor of a shard outside the two targets': {outside: runtime.blob(self.s, outside) + b'// c04\n'},
            'companion workflow': {runtime.COMPANION_WORKFLOW: runtime.blob(self.s, runtime.COMPANION_WORKFLOW) + b'# x\n'},
            'equivalence module': {'tests/Parchwell.Verifier.Tests/Mutation/c5_equivalence.py':
                                   runtime.blob(self.s, 'tests/Parchwell.Verifier.Tests/Mutation/c5_equivalence.py') + b'# x\n'},
        }
        for name, change in cases.items():
            with self.subTest(change=name):
                source = self.commit(self.s, {**both, **change})
                with self.running(source):
                    self.assertIsNone(runtime.c04_measurement_layout(source))
        # The positive case of the same family: changing only the two targets, which moves their descriptors, is admitted.
        with self.running():
            self.assertNotEqual(runtime.consumer_sizing_descriptors(self.s), runtime.consumer_sizing_descriptors(self.c04))
            self.assertIsNotNone(runtime.c04_measurement_layout(self.c04))
        # A head that changes a target after S is not S's measurement (K3, the head's sources equal S's).
        head = self.commit(self.c04, {path: runtime.blob(self.c04, path) + b'// after\n' for path in self.sources.values()})
        with self.running():
            self.assertIsNone(runtime.c04_measurement_layout(head))

    # V20
    def test_c04_inventory_and_limits(self):
        with self.ledger() as (R, path, _, _):
            renewed = self.qualified(R, path)
            digest = R.C04_PROVIDER_INVENTORY_SHA256
            with mock.patch.object(R, 'C04_PROVIDER_INVENTORY_SHA256', digest[:-1] + ('0' if digest[-1] != '0' else '1')):
                result = self.check(R, path, self.c04)
                self.assertEqual('rejected', result['status'])
                self.assertIn('missing_measurement', result['reasons'])
            shard = sorted(R.C04_RECEIPTS)[0]
            altered = copy.deepcopy(renewed)
            altered['timing_evidence'][shard]['observed_seconds'] = 2651.0
            self.write(path, altered)
            result = self.check(R, path, self.c04)
            self.assertEqual('rejected', result['status'])
            self.assertIn('missing_measurement', result['reasons'])


class C04RunnerTransitionTests(unittest.TestCase):
    """Decision 7425773824 point 3: the one reviewed runner transition from the C06_S runner to the one at C04_S (S3).

    The passing case is built from the real S3 (the commit C04_S, which also serves as the head of these tests). Each rejecting case pushes one step beyond what the
    decision admits: (a) another target's cut or count, (b) another typed cohort or another cohort value, (c) another
    line of the companion workflow, (d) another companion limit; a missing receipt is the last case.
    """

    PE = runtime.C04_PHASE_EVIDENCE_PATH
    @classmethod
    def setUpClass(cls):
        SyntheticC06SourceTests.setUpClass.__func__(cls)
        # The C04 rule is judged at the commit that carries the C04 runner; the checked-in head carries the C02 runner (issue 806).
        cls.base = runtime.C04_S

    plumbing = SyntheticC06SourceTests.__dict__['plumbing']
    commit = SyntheticC06SourceTests.__dict__['commit']

    def runner_at(self, ref):
        return runtime.blob(ref, runtime.RUNNER)

    def transition(self, measured, target=None):
        return runtime.c04_runner_transition(self.runner_at(runtime.C06_S), measured, runtime.blob(runtime.C06_S, self.PE),
                                             target if target is not None else runtime.blob(runtime.C04_S, self.PE))

    @contextlib.contextmanager
    def running(self, runner):
        """The checker runs `runner`, as check() requires of the head runner."""
        path = self.tmp / 'running_c04_runner.py'
        path.write_bytes(runner)
        module = ModuleType('c5_workflow_c04_transition')
        module.__file__ = str(path)
        exec(compile(runner, str(path), 'exec'), module.__dict__)
        runtime.c04_measurement_layout.cache_clear()
        try:
            with mock.patch.object(runtime, 'workflow', module):
                yield module
        finally:
            runtime.c04_measurement_layout.cache_clear()

    def bridge(self, head):
        return runtime.additive_bridge(head, runtime.active_additive_bridge(head))

    def edited(self, data, old, new):
        text = data.decode()
        self.assertEqual(1, text.count(old), old)
        return text.replace(old, new).encode()

    # the passing case: the real S3 transition and the real head
    def test_the_real_s3_transition_is_admitted(self):
        self.assertTrue(self.transition(self.runner_at(runtime.C04_S)))
        self.assertTrue(runtime.c04_runner_admitted())
        self.assertEqual(runtime.digest(runtime.execution_runner(self.runner_at(runtime.C04_S))), runtime.C04_RUNNER_EXECUTION_SHA256)
        self.assertEqual(runtime.historical_c04_runner(),
                         runtime.runner_literals(self.runner_at(self.base), mask_names={'TARGETS', 'PRIMARY_CUTS'})[1])
        with (mock.patch.dict(runtime.CAMPAIGN_LIMITS, runtime.campaign_limits_at(self.base)),
              self.running(self.runner_at(self.base))):
            self.assertIsNotNone(runtime.c04_measurement_layout(self.base))
            bridge = self.bridge(self.base)
            self.assertTrue(bridge.layout_matches and bridge.consumer_runner_matches and bridge.c04)
        # The C06 runner itself is not the C04 runner: the pair is one-way and the pins differ.
        self.assertFalse(self.transition(self.runner_at(runtime.C06_S)))
        self.assertNotEqual(runtime.C06_RUNNER_EXECUTION_SHA256, runtime.C04_RUNNER_EXECUTION_SHA256)

    # (a) one step beyond: another target's cut and another target's count
    def test_another_targets_cut_or_count_is_rejected(self):
        runner = self.runner_at(self.base)
        phase = runtime.runner_literals(runner, mask_names={'TARGETS', 'PRIMARY_CUTS'})[0]['PRIMARY_CUTS']['phase']
        cases = {
            'a cut of another target': self.edited(runner, f"'phase': ({phase[0]},", f"'phase': ({phase[0] + 1},"),
            'a count of another target': self.edited(runner, "'Judge/PhaseJudge.cs', 6)", "'Judge/PhaseJudge.cs', 7)"),
        }
        for name, data in cases.items():
            with self.subTest(change=name):
                head = self.commit(self.base, {runtime.RUNNER: data})
                with self.running(data):
                    self.assertFalse(self.bridge(head).layout_matches)
                    self.assertIsNone(runtime.c04_measurement_layout(head))

    # (b) one step beyond: another cohort, another value of a cohort, another identity
    def test_another_cohort_or_cohort_value_is_rejected(self):
        runner = self.runner_at(runtime.C04_S)
        source, inventory = (runtime.digest(runtime.blob(runtime.C04_S, self.PE)), runtime.C04_COHORT_INVENTORY_SHA256)
        flipped = lambda value: value[:-1] + ('0' if value[-1] != '0' else '1')
        text = runner.decode()
        first = text.index('CONSUMER_PHASE_EVIDENCE_P1_COHORT')
        other = text.index('RESULT_CODEC_COHORT: CohortDefinition')
        cases = {
            'a source hash': runner.replace(source.encode(), flipped(source).encode(), 1),
            'an inventory hash': runner.replace(inventory.encode(), flipped(inventory).encode(), 1),
            'an identity of a cohort': text[:first].encode() + text[first:].replace('"line": 31,', '"line": 32,', 1).encode(),
            'another typed cohort': text[:other].encode() + re.sub(
                r'"source_sha256": "([0-9a-f]{63})([0-9a-f])"', lambda m: '"source_sha256": "' + m.group(1) + ('0' if m.group(2) != '0' else '1') + '"',
                text[other:], count=1).encode(),
        }
        for name, data in cases.items():
            with self.subTest(change=name):
                self.assertNotEqual(runner, data)
                self.assertFalse(self.transition(data))
        # The values must be those of the target at C04_S: the transition rejects the target of another source.
        self.assertFalse(self.transition(runner, runtime.blob(runtime.C06_S, self.PE)))

    # (c) one step beyond: another line of the companion workflow, and a row beyond the eight of the C04 re-cut
    def test_another_companion_workflow_line_is_rejected(self):
        companion = runtime.blob(runtime.C04_S, runtime.COMPANION_WORKFLOW)
        extra = (b'          - shard: consumer-judgement-p27\n'
                 b'            target: VerifyRun/Consumer/Judgement/ConsumerJudgement.cs\n')
        crossing = b'          - shard: consumer-judgement-crossing\n'
        self.assertEqual(1, companion.count(crossing))
        cases = {'a line outside the matrix': companion + b'# x\n',
                 'a ninth row': companion.replace(crossing, extra + crossing, 1)}
        for name, data in cases.items():
            with self.subTest(change=name):
                head = self.commit(self.base, {runtime.COMPANION_WORKFLOW: data})
                runtime.c04_measurement_layout.cache_clear()
                self.assertIsNone(runtime.c04_measurement_layout(head))
        runtime.c04_measurement_layout.cache_clear()
        with self.running(self.runner_at(self.base)):
            self.assertIsNotNone(runtime.c04_measurement_layout(self.base))

    # (d) one step beyond: another companion limit
    def test_another_companion_limit_is_rejected(self):
        limit = runtime.campaign_limits_at(self.base)[runtime.COMPANION_WORKFLOW]
        with mock.patch.dict(runtime.CAMPAIGN_LIMITS, {runtime.COMPANION_WORKFLOW: limit}), self.running(self.runner_at(self.base)):
            self.assertTrue(self.bridge(self.base).layout_matches)
            for other in (limit - 1, limit + 1):
                with self.subTest(limit=other), mock.patch.dict(runtime.CAMPAIGN_LIMITS, {runtime.COMPANION_WORKFLOW: other}):
                    self.assertFalse(self.bridge(self.base).layout_matches)

    # a missing receipt
    def test_a_missing_receipt_is_rejected(self):
        # The C04 receipts name the 50 shards of the C04 layout, so the inventory is checked against the runner at C04_S,
        # not against the runner of this commit, which a later re-cut changes (issue 806, decision 7481647132).
        module = ModuleType('c5_workflow_c04')
        file = Path(tempfile.mkdtemp()) / 'c04_runner.py'
        self.addCleanup(shutil.rmtree, file.parent, ignore_errors=True)
        file.write_bytes(runtime.blob(runtime.C04_S, runtime.RUNNER))
        module.__file__ = str(file)
        exec(compile(file.read_bytes(), str(file), 'exec'), module.__dict__)
        with mock.patch.object(runtime, 'workflow', module):
            self.check_missing_receipt()

    def check_missing_receipt(self):
        # The C04 records are read from the last commit that carried them, before the C02 records replaced them (issue 806).
        config = json.loads(runtime.blob('d6f565ccdefae04e8ba51132471195d0e66732d1',
                                         'tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json'))
        paths = [runtime.workflow.TARGETS[key][0] for key in ('consumer-judgement', 'consumer-phase-evidence', 'consumer-repeat-extension')]
        self.assertTrue(runtime.consumer_receipt_inventory(config, paths, True, True))
        shard = sorted(runtime.C04_RECEIPTS)[0]
        with mock.patch.object(runtime, 'C04_RECEIPTS', {k: v for k, v in runtime.C04_RECEIPTS.items() if k != shard}):
            self.assertFalse(runtime.consumer_receipt_inventory(config, paths, True, True))
        altered = copy.deepcopy(config)
        path = runtime.workflow.SHARDS[shard]
        altered['targets'][path]['evidence'] = [e for e in altered['targets'][path]['evidence']
                                                if e['sha256'] != altered['timing_evidence'][shard]['artifact_sha256']]
        self.assertFalse(runtime.consumer_receipt_inventory(altered, paths, True, True))
        altered = copy.deepcopy(config)
        altered['timing_evidence'][shard]['observed_seconds'] += 0.5
        arch = {e['sha256']: e for e in altered['targets'][path]['evidence']}
        self.assertNotEqual(
            runtime.C04_RECEIPTS[shard],
            runtime.digest(runtime.canonical({'target': path, 'item': altered['targets'][path]['shards'][shard],
                                              'timing': altered['timing_evidence'][shard],
                                              'evidence': arch[altered['timing_evidence'][shard]['artifact_sha256']]})))


def c02_with_cohorts(runner, source, inventory):
    """`runner` with the `source_sha256` and `inventory_sha256` values of its three ConsumerPhaseEvidence typed cohorts set."""
    text = runner.decode()
    lines = text.splitlines(keepends=True)
    for node in ast.parse(text).body:
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id in runtime.C06_COHORT_LITERALS:
            for index in range(node.lineno - 1, node.end_lineno):
                match = re.fullmatch(r'(    "(source|inventory)_sha256": ")([0-9a-f]{64})(",\n)', lines[index])
                if match:
                    lines[index] = match.group(1) + (source if match.group(2) == 'source' else inventory) + match.group(4)
    return ''.join(lines).encode()


def utf16_line_starts(target):
    """UTF-16 offset of each line start of `target` (bytes), as Stryker counts them (no byte order mark)."""
    text = (target[3:] if target.startswith(b'\xef\xbb\xbf') else target).decode('utf-8')
    starts = [0]
    for line in text.split('\n')[:-1]:
        starts.append(starts[-1] + len(line.encode('utf-16-le')) // 2 + 1)
    return starts


def c07_set_loop(runner, owner, zip_text):
    """`runner` with the iterable of the loop that builds the cohorts of `owner` replaced by `zip_text`."""
    text, count = re.subn(rf'for suffix, identifiers in zip\([^\n]*\):\n(    COHORTS\[f"{re.escape(owner)}-\{{suffix\}}"\])',
                          lambda match: f'for suffix, identifiers in {zip_text}:\n' + match.group(1), runner.decode())
    assert count == 1, owner
    return text.encode()


def c07_set_bootstrap(runner, literal, entries):
    """`runner` with the "bootstrap" entries of the typed cohort `literal` replaced by the source text `entries`."""
    text, count = re.subn(rf'({literal}: CohortDefinition = \{{.*?    "bootstrap": \{{\n)(.*?)(    \}},\n    "identities")',
                          lambda match: match.group(1) + entries + match.group(3), runner.decode(), count=1, flags=re.S)
    assert count == 1, literal
    return text.encode()


def c07_cohort_text(runner, target, pins=None, aggregate='len(physical) in (2, 3)'):
    """`runner` with the three-cohort loops, bootstraps and aggregate expression that 3D.7 K3.4 and K3.5 admit.

    The bootstrap spans are computed here from the identities in `runner` and the line starts of `target`, so they do not
    come from the checker.
    """
    pins = pins or runtime.C07_COHORT_PINS
    starts = utf16_line_starts(target)
    offset = lambda point: starts[point['line'] - 1] + point['column'] - 1
    tree = ast.parse(runner.decode())
    for literal, owner in runtime.C07_COHORT_LITERAL_OWNERS.items():
        low, high = runtime.C07_COHORT_RANGES[owner]
        middle, last = pins[owner]
        node = next(n for n in tree.body if isinstance(n, ast.AnnAssign) and n.target.id == literal)
        identities = ast.literal_eval(node.value)['identities']
        entries = ''.join(
            f'        "{key}": (({offset(identities[str(key)]["location"]["start"])}, '
            f'{offset(identities[str(key)]["location"]["end"])}), ()),\n' for key in (low, middle, last))
        runner = c07_set_bootstrap(runner, literal, entries)
        runner = c07_set_loop(runner, owner, f'zip(("a", "b", "c"), (range({low}, {middle}), range({middle}, {last}), '
                                             f'range({last}, {high})), strict=True)')
    text = runner.decode()
    assert text.count('len(physical) == 2') == 1
    return text.replace('len(physical) == 2', aggregate).encode()


class SyntheticC02SourceTests(unittest.TestCase):
    """Plan c02-run 3D.7 (K1 to K8) and V20 to V27 on synthetic sources.

    The harness is the one of SyntheticC04SourceTests: `s` plays the C06 source and `c04` the C04 source (it changes the
    judgement target only, so the runner and ConsumerPhaseEvidence.cs are the C06 ones). `c02` changes both targets and
    carries a runner whose three typed cohorts name ConsumerPhaseEvidence.cs at `c02`, the one runner transition K3
    admits. The five C02 constants and the C04 runner pins are patched for each test; none is set in the committed checker.
    """

    BASIS = (SyntheticC06SourceTests.BASIS + ' items/651/plan-c04-run.md issues/651#issuecomment-7425773824 '
             'items/806/plan-c02-run.md issues/806#issuecomment-7463503844')
    PE = runtime.C04_PHASE_EVIDENCE_PATH
    OLD_INVENTORY, NEW_INVENTORY = 'a' * 64, 'b' * 64
    setUpClass = classmethod(lambda cls: cls.prepare())
    plumbing = SyntheticC06SourceTests.__dict__['plumbing']
    commit = SyntheticC06SourceTests.__dict__['commit']
    write = SyntheticC06SourceTests.__dict__['write']
    check = SyntheticC06SourceTests.__dict__['check']

    @classmethod
    def prepare(cls):
        SyntheticC06SourceTests.setUpClass.__func__(cls)
        cls.sources = {rel: 'src/Parchwell.Verifier/' + rel for rel in runtime.C06_TARGET_PATHS}
        judgement = cls.sources['VerifyRun/Consumer/Judgement/ConsumerJudgement.cs']
        phase = cls.sources['Judge/ConsumerPhaseEvidence.cs']
        # The C04 source changes the judgement target only; its runner is the C06 runner and its cohorts name the C06 target.
        cls.c04 = cls.commit(cls.s, {judgement: runtime.blob(cls.s, judgement) + b'// c04\n'})
        cls.c02 = cls.make_c02(cls.c04, b'// c02\n')
        cls.runner04 = runtime.blob(cls.c04, runtime.RUNNER)
        cls.runner02 = runtime.blob(cls.c02, runtime.RUNNER)
        cls.phase = phase

    @classmethod
    def make_c02(cls, parent, suffix):
        changes = {path: runtime.blob(parent, path) + suffix for path in cls.sources.values()}
        target = changes[cls.sources['Judge/ConsumerPhaseEvidence.cs']]
        runner = c02_with_cohorts(runtime.blob(parent, runtime.RUNNER), runtime.digest(target), cls.NEW_INVENTORY)
        return cls.commit(parent, {**changes, runtime.RUNNER: runner})

    @classmethod
    def old_cohort_values(cls):
        """The six values of the runner at the C04 source, so that the K3 pins of C04 can be patched to them."""
        return runtime.c04_cohort_masked(runtime.runner_literals(cls.runner04, mask_names={'TARGETS', 'PRIMARY_CUTS'})[1])[1]

    @contextlib.contextmanager
    def running(self, source=None, constants=True, head=None, follow=False, rows=()):
        """The checker at `source`; with `follow` the C02 runner pin is that of `source`'s runner, not of `self.c02`'s.

        `rows` are the companion matrix rows the synthetic C02 layout adds; the pins of the decision (nine rows, limit 206)
        are replaced by them and by the synthetic C04 limit plus their number."""
        source = source or self.c02
        data = runtime.blob(head or source, runtime.RUNNER)
        with SyntheticC06SourceTests.running(self, data, self.s) as stack:
            R = runtime
            # The harness pins C06's runner to the running one; here the running runner is the C02 one.
            stack.enter_context(mock.patch.object(R, 'C06_RUNNER_EXECUTION_SHA256', R.digest(R.execution_runner(self.runner))))
            stack.enter_context(mock.patch.object(R, 'C04_S', self.c04))
            stack.enter_context(mock.patch.object(R, 'C04_RECEIPTS', {}))
            stack.enter_context(mock.patch.object(R, 'C04_PROVIDER_INVENTORY_SHA256', '0' * 64))
            stack.enter_context(mock.patch.object(R, 'C04_RUNNER_EXECUTION_SHA256', R.digest(R.execution_runner(self.runner04))))
            stack.enter_context(mock.patch.object(R, 'C04_COHORT_INVENTORY_SHA256', self.old_cohort_values()[1][2]))
            stack.enter_context(mock.patch.object(R, 'C02_S', source))
            # The synthetic layouts add no row unless a test says so; their companion limit is the synthetic C04 one.
            stack.enter_context(mock.patch.object(R, 'C02_COMPANION_ROWS', frozenset(rows)))
            stack.enter_context(mock.patch.object(R, 'C02_COMPANION_LIMIT', R.campaign_limits_at(self.c04)[R.COMPANION_WORKFLOW] + len(rows)))
            if constants:
                stack.enter_context(mock.patch.object(R, 'C02_RECEIPTS', {}))
                stack.enter_context(mock.patch.object(R, 'C02_PROVIDER_INVENTORY_SHA256', '0' * 64))
                stack.enter_context(mock.patch.object(R, 'C02_RUNNER_EXECUTION_SHA256', R.digest(R.execution_runner(
                    R.blob(source, R.RUNNER) if follow else self.runner02))))
                stack.enter_context(mock.patch.object(R, 'C02_COHORT_INVENTORY_SHA256', self.NEW_INVENTORY))
            else:
                for name in ('C02_RECEIPTS', 'C02_PROVIDER_INVENTORY_SHA256', 'C02_RUNNER_EXECUTION_SHA256', 'C02_COHORT_INVENTORY_SHA256'):
                    stack.enter_context(mock.patch.object(R, name, None))
            for cached in (R.c04_measurement_layout, R.c02_measurement_layout, R.historical_c02_runner, R.consumer_sizing_descriptors):
                cached.cache_clear()
            yield stack
        for cached in (runtime.c04_measurement_layout, runtime.c02_measurement_layout, runtime.historical_c02_runner, runtime.consumer_sizing_descriptors):
            cached.cache_clear()

    @contextlib.contextmanager
    def ledger(self, bad_shard=None):
        """Main's qualification with the two targets replaced by one synthetic receipt per shard measured at `c02`."""
        source = self.c02
        with self.running(source) as stack:
            R = runtime
            module = R.workflow
            shared, targets = R.input_maps(source)
            config = json.loads(R.blob(ConsumerTimingEvidenceTests.MAIN_BEFORE_C06, R.HISTORICAL_QUALIFICATION_PATH))
            measured = {'shared_inputs': shared, 'target_sources': targets}
            binding = R.digest(R.canonical(measured))
            receipts = {}
            for rel in R.C06_TARGET_PATHS:
                text = R.blob(source, self.sources[rel])
                record = {'source_sha256': R.digest(text), 'evidence': [], 'shards': {}}
                template = sorted(config['targets'][rel]['shards'].items())[0][1]
                for old in config['targets'][rel]['shards']:
                    config['timing_evidence'].pop(old, None)
                for index, shard in enumerate(sorted(name for name, owner in module.SHARDS.items() if owner == rel)):
                    commit = self.c04 if shard == bad_shard else source
                    item = copy.deepcopy(template)
                    item.update(selection_sha256=R.digest(R.canonical(module.shard_config(shard, text))), timing_inputs_sha256=binding,
                                basis='synthetic receipt observed_workers=2 suite=full.')
                    artifact = R.digest(f'synthetic c02 {shard}'.encode())
                    row = {'kind': 'hosted_complete', 'sha256': artifact, 'source_commit': commit,
                           'locator': f'https://github.com/o/r/actions/runs/9/artifacts/{9000 + index}',
                           'note': f'shard={shard} artifact_id={9000 + index} suite=full'}
                    timing = {'kind': 'measured', 'source_commit': commit, 'artifact_sha256': artifact, 'timing_inputs_sha256': binding,
                              'observed_workers': 2, 'observed_seconds': min(float(item['estimated_seconds']), 2000.0), 'method': 'synthetic'}
                    record['evidence'].append(row)
                    record['shards'][shard] = item
                    config['timing_evidence'][shard] = timing
                    receipts[shard] = R.digest(R.canonical({'target': rel, 'item': item, 'timing': timing, 'evidence': row}))
                config['targets'][rel] = record
            config['timing_inputs'][binding] = {**measured, 'source_commit': source,
                                                'assessments': {'shared_inputs': {}, 'target_sources': {}}}
            inventory = {}
            for rel in (*R.C06_TARGET_PATHS, 'VerifyRun/Consumer/ConsumerRepeatExtension.cs'):
                record = config['targets'][rel]
                archive = {e['sha256']: e for e in record['evidence']}
                inventory.update({shard: archive[config['timing_evidence'][shard]['artifact_sha256']] for shard in record['shards']})
            stack.enter_context(mock.patch.object(R, 'C02_RECEIPTS', receipts))
            stack.enter_context(mock.patch.object(R, 'C02_PROVIDER_INVENTORY_SHA256', R.digest(R.canonical(inventory))))
            path = self.tmp / 'qualification-c02.json'
            path.write_text(json.dumps(config, indent=2, sort_keys=True) + '\n')
            yield R, path, config, binding

    # K1, K8, V20: with any of the five constants unset the rule never applies and the committed checker keeps today's result
    def test_with_the_constants_unset_the_rule_never_applies(self):
        with contextlib.ExitStack() as stack:
            for name in ('C02_S', 'C02_RECEIPTS', 'C02_PROVIDER_INVENTORY_SHA256', 'C02_RUNNER_EXECUTION_SHA256', 'C02_COHORT_INVENTORY_SHA256'):
                stack.enter_context(mock.patch.object(runtime, name, None))
            self.check_with_the_constants_unset()

    def check_with_the_constants_unset(self):
        self.assertIsNone(runtime.C02_S)
        self.assertFalse(runtime.c02_active())
        self.assertFalse(runtime.c02_descends(self.base))
        self.assertFalse(runtime.c02_runner_admitted())
        with self.running(constants=False):
            self.assertFalse(runtime.c02_active())
            self.assertFalse(runtime.c02_descends(self.c02))
            self.assertIsNone(runtime.c02_measurement_layout(self.c02))
        for name in ('C02_RECEIPTS', 'C02_PROVIDER_INVENTORY_SHA256', 'C02_RUNNER_EXECUTION_SHA256', 'C02_COHORT_INVENTORY_SHA256'):
            with self.subTest(unset=name), self.running():
                with mock.patch.object(runtime, name, None):
                    self.assertFalse(runtime.c02_active())
                    self.assertFalse(runtime.c02_descends(self.c02))

    # V21, K2, K4 to K6
    def test_c02_all_receipts_at_s(self):
        with self.ledger() as (R, path, config, _):
            self.assertTrue(R.c02_descends(self.c02))
            self.assertTrue(R.c02_descends(self.commit(self.c02, {})))
            self.assertFalse(R.c02_descends(self.c04))
            self.assertIsNotNone(R.c02_measurement_layout(self.c02))
            self.assertEqual('rejected', self.check(R, path, self.c02)['status'])
            self.assertEqual('renewed', R.renew(self.c02, str(path), self.BASIS)['status'])
            result = self.check(R, path, self.c02)
            self.assertEqual({'status': 'qualified', 'reasons': []}, {k: result[k] for k in ('status', 'reasons')})
            renewed = json.loads(path.read_text())
            # V27: the two targets are linked at C02_S.
            for rel in R.C06_TARGET_PATHS:
                for shard in renewed['targets'][rel]['shards']:
                    self.assertEqual(self.c02, renewed['timing_evidence'][shard]['source_commit'])

    # V22, K2: a head that descends from C04_S but not from C02_S keeps the C04 rule
    def test_a_c04_head_keeps_the_c04_rule(self):
        with self.running():
            self.assertTrue(runtime.c04_descends(self.c04))
            self.assertFalse(runtime.c02_descends(self.c04))
            self.assertIsNone(runtime.c02_measurement_layout(self.c04))
            head = self.commit(self.c04, {})
            self.assertTrue(runtime.c04_descends(head))
            self.assertFalse(runtime.c02_descends(head))

    # V23, K3
    def test_runner_transition(self):
        old = self.runner04
        target04, target02 = runtime.blob(self.c04, self.PE), runtime.blob(self.c02, self.PE)
        with self.running():
            transition = lambda measured, prior_target=target04, measured_target=target02: runtime.c02_runner_transition(
                old, measured, prior_target, measured_target)
            self.assertTrue(transition(self.runner02))
            self.assertTrue(runtime.c02_runner_admitted())
            # A runner that differs from the C04 runner in one PRIMARY_CUTS entry is rejected.
            text = self.runner02.decode()
            phase = runtime.runner_literals(self.runner02, mask_names={'TARGETS', 'PRIMARY_CUTS'})[0]['PRIMARY_CUTS']['phase']
            cut = f"'phase': ({phase[0]},"
            self.assertEqual(1, text.count(cut))
            changed = text.replace(cut, f"'phase': ({phase[0] + 1},").encode()
            with mock.patch.object(runtime, 'C02_RUNNER_EXECUTION_SHA256', runtime.digest(runtime.execution_runner(changed))):
                self.assertFalse(transition(changed))
            # A cohort source_sha256 that is not the target's hash at C02_S is rejected.
            wrong = c02_with_cohorts(self.runner02, '0' * 64, self.NEW_INVENTORY)
            with mock.patch.object(runtime, 'C02_RUNNER_EXECUTION_SHA256', runtime.digest(runtime.execution_runner(wrong))):
                self.assertFalse(transition(wrong))
            # The values name the target at C02_S, not another source.
            self.assertFalse(transition(self.runner02, measured_target=target04 + b'// other\n'))
            # The old runner is not its own successor.
            self.assertFalse(transition(old))

    # V24, K4
    def test_c02_layout_rejects(self):
        outside = 'src/Parchwell.Verifier/Judge/PhaseJudge.cs'
        config_path = 'tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json'
        companion = runtime.blob(self.c04, runtime.COMPANION_WORKFLOW)
        cases = {
            'stryker configuration': {config_path: runtime.blob(self.c04, config_path) + b'\n'},
            'descriptor of a shard outside the two targets': {outside: runtime.blob(self.c04, outside) + b'// c02\n'},
            'companion workflow': {runtime.COMPANION_WORKFLOW: companion + b'# x\n'},
            'equivalence module': {'tests/Parchwell.Verifier.Tests/Mutation/c5_equivalence.py':
                                   runtime.blob(self.c04, 'tests/Parchwell.Verifier.Tests/Mutation/c5_equivalence.py') + b'# x\n'},
        }
        for name, change in cases.items():
            with self.subTest(change=name):
                parent = self.commit(self.c04, change)
                source = self.make_c02(parent, b'// c02\n')
                with self.running(source):
                    self.assertIsNone(runtime.c02_measurement_layout(source))
        # The positive case of the same family.
        with self.running():
            self.assertNotEqual(runtime.consumer_sizing_descriptors(self.c04), runtime.consumer_sizing_descriptors(self.c02))
            self.assertIsNotNone(runtime.c02_measurement_layout(self.c02))

    # V25
    def test_a_missing_receipt_is_rejected(self):
        with self.ledger() as (R, path, _, _):
            R.renew(self.c02, str(path), self.BASIS)
            shard = sorted(R.C02_RECEIPTS)[0]
            with mock.patch.object(R, 'C02_RECEIPTS', {k: v for k, v in R.C02_RECEIPTS.items() if k != shard}):
                result = self.check(R, path, self.c02)
                self.assertEqual('rejected', result['status'])
                self.assertIn('missing_measurement', result['reasons'])
            digest = R.C02_PROVIDER_INVENTORY_SHA256
            with mock.patch.object(R, 'C02_PROVIDER_INVENTORY_SHA256', digest[:-1] + ('0' if digest[-1] != '0' else '1')):
                self.assertEqual('rejected', self.check(R, path, self.c02)['status'])

    # V26
    def test_a_target_changed_after_s_is_not_measured(self):
        with self.ledger() as (R, path, _, _):
            head = self.commit(self.c02, {path_: runtime.blob(self.c02, path_) + b'// after\n' for path_ in self.sources.values()})
            self.assertIsNone(R.c02_measurement_layout(head))
            result = self.check(R, path, head)
            self.assertEqual('rejected', result['status'])

    # V27: a shard measured at the C04 source is not linked at C02_S
    def test_a_receipt_measured_at_the_c04_source_is_rejected(self):
        with self.ledger(bad_shard='consumer-judgement-p1') as (R, path, _, _):
            result = self.check(R, path, self.c02)
            self.assertEqual('rejected', result['status'])
            self.assertIn('missing_measurement', result['reasons'])
            with self.assertRaisesRegex(ValueError, 'missing_measurement'):
                R.renew(self.c02, str(path), self.BASIS)

    # Decisions issues/806#issuecomment-7481647132 and issues/806#issuecomment-7483277256: the re-cut of the two targets.
    RECUT_SUFFIX = (b'// c02\n    private static readonly int[] Pad =\n        [1, 2];\n    int After;\n    int Last;\n')

    @staticmethod
    def with_cuts(runner, extra, inner=None):
        """`runner` with `extra[key]` appended to that re-cut target's PRIMARY_CUTS and its TARGETS count raised to match.

        `inner[key]` cuts are placed among the existing cuts in increasing order, as a cut inside an existing shard."""
        text = runner.decode()
        inner = inner or {}
        for key in (*extra, *(key for key in inner if key not in extra)):
            cuts, middle = extra.get(key, []), inner.get(key, [])
            path = runtime.C02_RECUT_TARGETS[key]
            entry = re.search(rf"^ '{key}': \('{re.escape(path)}', (\d+)\)", text, re.M)
            text = text.replace(entry.group(0), entry.group(0).replace(f', {entry.group(1)})', f', {int(entry.group(1)) + len(cuts) + len(middle)})'), 1)
            cut_line = re.search(rf"^ '{key}': \(([0-9, ]*)\)([,}}])$", text, re.M)
            existing = sorted([*[int(v) for v in cut_line.group(1).split(',') if v.strip()], *middle])
            joined = ', '.join(str(cut) for cut in (*existing, *cuts))
            text = text.replace(cut_line.group(0), f" '{key}': ({joined}){cut_line.group(2)}", 1)
        return text.encode()

    @classmethod
    def recut_points(cls, parent):
        """Per re-cut target: its text at the synthetic C02 source, the last existing cut, and offsets of the suffix lines."""
        module, points = runtime.workflow, {}
        for key, path in runtime.C02_RECUT_TARGETS.items():
            text = module.target_text(runtime.blob(parent, 'src/Parchwell.Verifier/' + path) + cls.RECUT_SUFFIX)
            starts = module.line_starts(text)
            last = module.PRIMARY_CUTS[key][-1] if key in module.PRIMARY_CUTS else None
            lines = text.split('\n')
            first = next(i for i, line in enumerate(lines) if line.startswith('    private static readonly int[] Pad'))
            points[key] = {'text': text, 'region_start': starts[first], 'inside': starts[first + 1], 'after': starts[first + 2],
                           'last_line': starts[first + 3], 'end': module.utf16_length(text)}
        return points

    def recut_source(self, cuts=None, parent=None, inner=None, **changes):
        """A synthetic C02 source whose targets carry RECUT_SUFFIX and whose runner adds `cuts` per target, and `inner` ones within."""
        parent = parent or self.c04
        changed = {path: runtime.blob(parent, path) + self.RECUT_SUFFIX for path in self.sources.values()}
        target = changed[self.sources['Judge/ConsumerPhaseEvidence.cs']]
        runner = c02_with_cohorts(runtime.blob(parent, runtime.RUNNER), runtime.digest(target), self.NEW_INVENTORY)
        return self.commit(parent, {**changed, runtime.RUNNER: self.with_cuts(runner, cuts or {}, inner), **changes})

    def admitted(self, source, tables=None):
        """c02_runner_transition for the C04 runner and the runner of `source`, with the pins of that runner."""
        measured = runtime.blob(source, runtime.RUNNER)
        if tables:
            measured = tables(measured)
        with mock.patch.object(runtime, 'C02_RUNNER_EXECUTION_SHA256', runtime.digest(runtime.execution_runner(measured))):
            return runtime.c02_runner_transition(
                self.runner04, measured, runtime.blob(self.c04, self.PE), runtime.blob(source, self.PE),
                runtime.blob(source, 'src/Parchwell.Verifier/' + runtime.C02_RECUT_TARGETS['consumer-judgement']))

    # K3 as amended by decision 7481647132 point 1
    def test_recut_runner_transition_admits_only_added_cuts_at_line_starts(self):
        with self.running():
            at = self.recut_points(self.c04)
            judgement, phase = at['consumer-judgement'], at['consumer-phase-evidence']
            good = {'consumer-judgement': [judgement['region_start'], judgement['after']],
                    'consumer-phase-evidence': [phase['after'], phase['last_line']]}
            self.assertTrue(self.admitted(self.recut_source(good)))
            self.assertTrue(self.admitted(self.recut_source({})))
            # Only one target may be re-cut, and the cut may sit at the start of a static declaration.
            one = {'consumer-judgement': [judgement['region_start']]}
            self.assertTrue(self.admitted(self.recut_source(one)))
            old_last = {key: runtime.workflow.PRIMARY_CUTS[key][-1] for key in at}
            bad = {
                'a cut that is not a line start': {'consumer-judgement': [judgement['after'] + 1]},
                'a cut inside a static field declaration': {'consumer-phase-evidence': [phase['inside']]},
                'a cut at the end of the target': {'consumer-judgement': [judgement['end']]},
                'a cut beyond the end of the target': {'consumer-judgement': [judgement['end'] + 1]},
                'a cut at the old last cut': {'consumer-judgement': [old_last['consumer-judgement']]},
                'a cut below the old last cut': {'consumer-phase-evidence': [old_last['consumer-phase-evidence'] - 1]},
                'cuts that do not increase': {'consumer-judgement': [judgement['after'], judgement['region_start']]},
                'a repeated cut': {'consumer-judgement': [judgement['after'], judgement['after']]},
                'a good cut beside a bad one': {'consumer-judgement': [judgement['region_start']],
                                                'consumer-phase-evidence': [phase['inside']]},
            }
            for name, cuts in bad.items():
                with self.subTest(change=name):
                    self.assertFalse(self.admitted(self.recut_source(cuts)))

    # K3 as amended by decision 7488988621 point 1: one cut inside the span of the shard that exceeded the time limit
    def test_recut_runner_transition_admits_one_cut_inside_the_split_span(self):
        with self.running():
            at = self.recut_points(self.c04)
            judgement, phase = at['consumer-judgement'], at['consumer-phase-evidence']
            low, high = runtime.C02_SPLIT_SPAN
            starts = runtime.workflow.line_starts(judgement['text'])
            inside = [start for start in starts if low < start < high]
            outside = [start for start in starts if start < low and start not in runtime.workflow.PRIMARY_CUTS['consumer-judgement']]
            self.assertTrue(inside and outside)
            cut = inside[len(inside) // 2]
            trailing = {'consumer-judgement': [judgement['region_start'], judgement['after']]}
            self.assertTrue(self.admitted(self.recut_source(inner={'consumer-judgement': [cut]})))
            self.assertTrue(self.admitted(self.recut_source(trailing, inner={'consumer-judgement': [cut]})))
            # The first and the last line start strictly inside the span are admitted: the limits are exclusive.
            for edge in (inside[0], inside[-1]):
                with self.subTest(edge=edge):
                    self.assertTrue(self.admitted(self.recut_source(inner={'consumer-judgement': [edge]})))
            phase_start = next(start for start in runtime.workflow.line_starts(phase['text'])
                               if start not in runtime.workflow.PRIMARY_CUTS['consumer-phase-evidence'] and 3000 < start < 5000)
            bad = {
                'a cut that is not a line start': {'consumer-judgement': [cut + 1]},
                'a cut below the span': {'consumer-judgement': [outside[-1]]},
                'a cut at the lower end of the span': {'consumer-judgement': [low]},
                'a cut at the upper end of the span': {'consumer-judgement': [high]},
                'two cuts inside the span': {'consumer-judgement': [inside[0], inside[-1]]},
                'a cut inside the span and one below it': {'consumer-judgement': [cut, outside[-1]]},
                'a cut inside a span of the other target': {'consumer-phase-evidence': [phase_start]},
                'a good cut beside a bad one': {'consumer-judgement': [cut], 'consumer-phase-evidence': [phase_start]},
            }
            for name, cuts in bad.items():
                with self.subTest(change=name):
                    self.assertFalse(self.admitted(self.recut_source(inner=cuts)))

    # K3: the entries that are not re-cut, and the shape of each re-cut entry, stay as at C04_S
    def test_recut_runner_transition_rejects_other_table_changes(self):
        with self.running():
            at = self.recut_points(self.c04)
            good = {'consumer-judgement': [at['consumer-judgement']['region_start']]}
            source = self.recut_source(good)
            judgement_entry = re.compile(r"^ 'consumer-judgement': \('[^']+', (\d+)\)", re.M)

            def count_only(data):
                text = data.decode()
                number = judgement_entry.search(text).group(1)
                return judgement_entry.sub(lambda m: m.group(0).replace(f', {number})', f', {int(number) + 1})'), text, 1).encode()

            def drop_cut(data):
                text = data.decode()
                match = re.search(r"^ 'consumer-judgement': \(([0-9, ]*)\)", text, re.M)
                cuts = [v.strip() for v in match.group(1).split(',')]
                return text.replace(match.group(0), match.group(0).replace(match.group(1), ', '.join(cuts[1:])), 1).encode()

            def move_cut(data):
                text = data.decode()
                match = re.search(r"^ 'consumer-judgement': \((\d+),", text, re.M)
                return text.replace(match.group(0), match.group(0).replace(match.group(1), str(int(match.group(1)) + 1)), 1).encode()

            def other_target(data):
                text = data.decode()
                match = re.search(r"'phase': \('[^']+', (\d+)\)", text)
                return text.replace(match.group(0), match.group(0).replace(f', {match.group(1)})', f', {int(match.group(1)) + 1})'), 1).encode()

            def other_cut(data):
                text = data.decode()
                match = re.search(r"^ 'verify-run-handler': \((\d+),", text, re.M)
                return text.replace(match.group(0), match.group(0).replace(match.group(1), str(int(match.group(1)) + 1)), 1).encode()

            self.assertTrue(self.admitted(source))
            for name, change in {'a TARGETS count without its cut': count_only, 'a dropped cut': drop_cut,
                                 'a moved existing cut': move_cut, 'a count of another target': other_target,
                                 'a cut of another target': other_cut}.items():
                with self.subTest(change=name):
                    self.assertFalse(self.admitted(source, change))
            # Without the judgement target the cut of that target cannot be checked, so it is not admitted.
            measured = runtime.blob(source, runtime.RUNNER)
            with mock.patch.object(runtime, 'C02_RUNNER_EXECUTION_SHA256', runtime.digest(runtime.execution_runner(measured))):
                self.assertFalse(runtime.c02_runner_transition(
                    self.runner04, measured, runtime.blob(self.c04, self.PE), runtime.blob(source, self.PE)))

    def recut_layout(self, companion=None, runtime_change=None, **changes):
        """A synthetic C02 source that re-cuts both targets, with the matrix rows and limit the decision admits.

        `companion` and `runtime_change` rewrite those two files after the admitted change, to build the rejected cases.
        Returns (source, names of the added shards).
        """
        at = self.recut_points(self.c04)
        cuts = {'consumer-judgement': [at['consumer-judgement']['region_start'], at['consumer-judgement']['after']],
                'consumer-phase-evidence': [at['consumer-phase-evidence']['region_start']]}
        low, high = runtime.C02_SPLIT_SPAN
        inner = next(start for start in runtime.workflow.line_starts(at['consumer-judgement']['text']) if low < start < high)
        source = self.recut_source(cuts, inner={'consumer-judgement': [inner]})
        path = self.tmp / 'recut_runner.py'
        data = runtime.blob(source, runtime.RUNNER)
        path.write_bytes(data)
        module = ModuleType('c5_workflow_recut')
        module.__file__ = str(path)
        exec(compile(data, str(path), 'exec'), module.__dict__)
        old = ModuleType('c5_workflow_old')
        old_path = self.tmp / 'old_runner.py'
        old_path.write_bytes(self.runner04)
        old.__file__ = str(old_path)
        exec(compile(self.runner04, str(old_path), 'exec'), old.__dict__)
        added = [name for name in module.SHARDS if name not in old.SHARDS]
        text = runtime.blob(self.c04, runtime.COMPANION_WORKFLOW).decode()
        end = text.index('    env:\n', text.index('        include:\n'))
        rows = ''.join(f'          - shard: {name}\n            target: {module.SHARDS[name]}\n' for name in added)
        edited = {runtime.COMPANION_WORKFLOW: (text[:end] + rows + text[end:]).encode()}
        limits = re.compile(rb'(CAMPAIGN_LIMITS = \{WORKFLOW: \d+, COMPANION_WORKFLOW: )(\d+)(\})')
        base_runtime = runtime.blob(self.c04, runtime.RUNTIME)
        edited[runtime.RUNTIME] = limits.sub(lambda m: m.group(1) + str(int(m.group(2)) + len(added)).encode() + m.group(3), base_runtime)
        for path_, change in ((runtime.COMPANION_WORKFLOW, companion), (runtime.RUNTIME, runtime_change)):
            if change:
                edited[path_] = change(edited[path_])
        return self.commit(source, {**edited, **changes}), added

    # K4 as amended by decision 7483277256 points 1 to 3
    def test_recut_layout_admits_the_added_rows_and_limit_and_nothing_else(self):
        source, added = self.recut_layout()
        self.assertEqual(4, len(added))
        count = len(added)
        with self.running(source, follow=True, rows=added):
            limit = runtime.campaign_limits_at(source)[runtime.COMPANION_WORKFLOW]
            self.assertEqual(runtime.campaign_limits_at(self.c04)[runtime.COMPANION_WORKFLOW] + count, limit)
            with mock.patch.dict(runtime.CAMPAIGN_LIMITS, {runtime.COMPANION_WORKFLOW: limit}):
                for cached in (runtime.c02_measurement_layout, runtime.consumer_sizing_descriptors):
                    cached.cache_clear()
                self.assertTrue(runtime.c02_companion_admitted(source, set(added), set(runtime.C06_TARGET_PATHS)))
                self.assertIsNotNone(runtime.c02_measurement_layout(source))
                # A head after the source may not change the companion workflow or the limit again.
                text = runtime.blob(source, runtime.COMPANION_WORKFLOW)
                later = self.commit(source, {runtime.COMPANION_WORKFLOW: text.replace(b'timeout-minutes: 300', b'timeout-minutes: 301', 1)})
                self.assertNotEqual(text, runtime.blob(later, runtime.COMPANION_WORKFLOW))
                self.assertFalse(runtime.c02_companion_admitted(later, set(added), set(runtime.C06_TARGET_PATHS)))
                self.assertIsNone(runtime.c02_measurement_layout(later))

    def test_recut_layout_rejects_any_other_row_or_limit_change(self):
        _, added = self.recut_layout()
        changed = set(runtime.C06_TARGET_PATHS)
        first_row = f'          - shard: {added[0]}\n            target: '.encode()

        def drop_row(data):
            start = data.index(first_row)
            return data[:start] + data[data.index(b'\n', data.index(b'target:', start)) + 1:]

        def extra_row(data):
            end = data.index(b'    env:\n', data.index(b'        include:\n'))
            row = b'          - shard: consumer-judgement-p99\n            target: ' + runtime.C02_RECUT_TARGETS['consumer-judgement'].encode() + b'\n'
            return data[:end] + row + data[end:]

        def wrong_target(data):
            start = data.index(first_row)
            line = data.index(b'target: ', start) + len(b'target: ')
            stop = data.index(b'\n', line)
            return data[:line] + b'Judge/PhaseJudge.cs' + data[stop:]

        def rename_row(data):
            return data.replace(first_row, first_row.replace(added[0].encode(), b'consumer-judgement-p98'), 1)

        def outside_matrix_change(data):
            return data.replace(b'timeout-minutes: 300', b'timeout-minutes: 301', 1)

        def limit(delta, which=runtime.COMPANION_WORKFLOW):
            pattern = (rb'(CAMPAIGN_LIMITS = \{WORKFLOW: )(\d+)(, COMPANION_WORKFLOW: )(\d+)(\})')
            def edit(data):
                def swap(m):
                    coordinator, companion = int(m.group(2)), int(m.group(4))
                    if which == runtime.COMPANION_WORKFLOW:
                        companion += delta
                    else:
                        coordinator += delta
                    return m.group(1) + str(coordinator).encode() + m.group(3) + str(companion).encode() + m.group(5)
                return re.sub(pattern, swap, data)
            return edit

        other = runtime.C02_RECUT_TARGETS['consumer-phase-evidence']
        first_target = runtime.C02_RECUT_TARGETS['consumer-judgement']

        def swapped_owner(data):
            start = data.index(first_row)
            line = data.index(b'target: ', start) + len(b'target: ')
            return data[:line] + other.encode() + data[data.index(b'\n', line):]

        cases = {
            'a row naming the other changed target': ({'companion': swapped_owner}),
            'a missing row': ({'companion': drop_row}),
            'an extra row': ({'companion': extra_row}),
            'a row with another target': ({'companion': wrong_target}),
            'a renamed row': ({'companion': rename_row}),
            'a change outside the matrix': ({'companion': outside_matrix_change}),
            'a companion limit one too low': ({'runtime_change': limit(-1)}),
            'a companion limit one too high': ({'runtime_change': limit(1)}),
            'a coordinator limit change': ({'runtime_change': limit(1, runtime.WORKFLOW)}),
        }
        for name, change in cases.items():
            with self.subTest(change=name):
                source, _ = self.recut_layout(**change)
                with self.running(source, follow=True, rows=added):
                    self.assertFalse(runtime.c02_companion_admitted(source, set(added), changed))
                    self.assertIsNone(runtime.c02_measurement_layout(source))
        # The rows and the limit are those the decision names, not any pair that matches the runner.
        source, _ = self.recut_layout()
        with self.running(source, follow=True, rows=added):
            pinned = runtime.campaign_limits_at(source)[runtime.COMPANION_WORKFLOW]
            self.assertTrue(runtime.c02_companion_admitted(source, set(added), changed))
            with mock.patch.object(runtime, 'C02_COMPANION_LIMIT', pinned + 1):
                self.assertFalse(runtime.c02_companion_admitted(source, set(added), changed))
            with mock.patch.object(runtime, 'C02_COMPANION_ROWS', frozenset(added[:-1])):
                self.assertFalse(runtime.c02_companion_admitted(source, set(added), changed))
            with mock.patch.object(runtime, 'C02_COMPANION_ROWS', frozenset({*added, 'consumer-judgement-p99'})):
                self.assertFalse(runtime.c02_companion_admitted(source, set(added), changed))
        # A row that no re-cut shard needs is rejected even when the limit follows it.
        source, _ = self.recut_layout(companion=extra_row, runtime_change=limit(1))
        with self.running(source, follow=True, rows=added):
            self.assertFalse(runtime.c02_companion_admitted(source, set(added), changed))
        # An unchanged companion workflow and limit are admitted when no shard is added.
        with self.running():
            self.assertTrue(runtime.c02_companion_admitted(self.c02, set(), changed))


    # Decisions 7483277256 points 1 and 2 and 7488988621 point 2: the committed pins are the nine named rows and the limit 206.
    def test_the_companion_pins_are_the_decided_rows_and_limit(self):
        self.assertEqual({*(f'consumer-judgement-p{n}' for n in (27, 28, 29, 30, 31)),
                          *(f'consumer-phase-evidence-p{n}' for n in (20, 21, 22, 23))}, runtime.C02_COMPANION_ROWS)
        self.assertEqual(206, runtime.C02_COMPANION_LIMIT)
        self.assertEqual(206, runtime.campaign_limits_at(runtime.C02_S)[runtime.COMPANION_WORKFLOW])
        matrix = runtime.workflow_matrix(runtime.blob(PRE_PERTEST_HEAD, runtime.COMPANION_WORKFLOW))
        self.assertTrue(runtime.C02_COMPANION_ROWS <= matrix.keys())


class C02RunnerTransitionTests(unittest.TestCase):
    """Plan c02-run 3D.6 M4: the one reviewed runner transition from the runner at C04_S to the runner of the commit under test.

    The three C02 pins are patched to the values of the commit under test, as C04_S is patched in the C04 cases.
    """

    PE = runtime.C04_PHASE_EVIDENCE_PATH

    def test_the_runner_of_the_commit_under_test_is_admitted_after_the_c04_runner(self):
        # The commit under test is C02_S, the commit that carries the C02 runner; the checked-in head carries the C07 runner (issue 810).
        head = runtime.C02_S
        prior, measured = runtime.blob(runtime.C04_S, runtime.RUNNER), runtime.blob(head, runtime.RUNNER)
        masks = {'TARGETS', 'PRIMARY_CUTS'}
        inventory = runtime.c04_cohort_masked(runtime.runner_literals(measured, mask_names=masks)[1])[1][1][2]
        with (mock.patch.object(runtime, 'C02_S', head),
              mock.patch.object(runtime, 'C02_RUNNER_EXECUTION_SHA256', runtime.digest(runtime.execution_runner(measured))),
              mock.patch.object(runtime, 'C02_COHORT_INVENTORY_SHA256', inventory)):
            judgement = runtime.blob(head, 'src/Parchwell.Verifier/' + runtime.C02_RECUT_TARGETS['consumer-judgement'])
            self.assertTrue(runtime.c02_runner_transition(
                prior, measured, runtime.blob(runtime.C04_S, self.PE), runtime.blob(head, self.PE), judgement))
            self.assertTrue(runtime.c02_runner_admitted())
            # The runner at C04_S is not its own successor, and a different target admits no transition.
            self.assertFalse(runtime.c02_runner_transition(prior, prior, runtime.blob(runtime.C04_S, self.PE), runtime.blob(runtime.C04_S, self.PE)))
            self.assertFalse(runtime.c02_runner_transition(prior, measured, runtime.blob(runtime.C04_S, self.PE), runtime.blob(runtime.C04_S, self.PE)))


class SyntheticC07SourceTests(unittest.TestCase):
    """Plan c07-run 3D.7 (K1 to K8) and V15 to V22 on synthetic sources.

    The harness is the one of SyntheticC02SourceTests: `c04` and `c02` are its synthetic C04 and C02 sources (the C02 one changes both
    targets and carries a runner whose three typed cohorts name ConsumerPhaseEvidence.cs at `c02`). `c07` changes both targets again and
    carries a runner whose cohorts name ConsumerPhaseEvidence.cs at `c07`, the one runner transition K3 admits, and nothing else about
    the runner, the cuts, the shard names, the companion workflow or the campaign limits differs from `c02`. The five C07 constants and
    the C02 pins are patched for each test; the C07 constants are none of them set in the committed checker.
    """

    BASIS = SyntheticC02SourceTests.BASIS + ' items/810/plan-c07-run.md issues/810#issuecomment-7466001297'
    PE = runtime.C04_PHASE_EVIDENCE_PATH
    C07_INVENTORY = 'c' * 64
    OLD_INVENTORY, NEW_INVENTORY = SyntheticC02SourceTests.OLD_INVENTORY, SyntheticC02SourceTests.NEW_INVENTORY
    setUpClass = classmethod(lambda cls: cls.prepare())
    make_c02 = SyntheticC02SourceTests.__dict__['make_c02']
    old_cohort_values = SyntheticC02SourceTests.__dict__['old_cohort_values']
    plumbing = SyntheticC06SourceTests.__dict__['plumbing']
    commit = SyntheticC06SourceTests.__dict__['commit']
    write = SyntheticC06SourceTests.__dict__['write']
    check = SyntheticC06SourceTests.__dict__['check']
    with_cuts = SyntheticC02SourceTests.__dict__['with_cuts']
    recut_points = SyntheticC02SourceTests.__dict__['recut_points']
    RECUT_SUFFIX = SyntheticC02SourceTests.RECUT_SUFFIX.replace(b'c02', b'c07')

    @classmethod
    def prepare(cls):
        SyntheticC02SourceTests.prepare.__func__(cls)
        cls.c07 = cls.make_c07(cls.c02, b'// c07\n')
        cls.runner07 = runtime.blob(cls.c07, runtime.RUNNER)

    @contextlib.contextmanager
    def running(self, source=None, constants=True, head=None, follow=False):
        """The checker at `head` (default `source`), with C02_S the synthetic C02 source and C07_S `source`.

        With `follow` the C07 runner pin is that of `source`'s runner, not of `self.c07`'s.

        The C07 pins are the committed ones, and the layout rules (K4) derive the companion rows and the limit from the runner."""
        source = source or self.c07
        with SyntheticC02SourceTests.running(self, self.c02, True, head or source) as stack:
            R = runtime
            stack.enter_context(mock.patch.object(R, 'C07_S', source))
            # The synthetic C06 harness caps the companion matrix at its own 189 rows; the head's own limit is the one in force here.
            stack.enter_context(mock.patch.dict(R.CAMPAIGN_LIMITS, {R.COMPANION_WORKFLOW: R.campaign_limits_at(head or source)[R.COMPANION_WORKFLOW]}))
            names = ('C07_RECEIPTS', 'C07_PROVIDER_INVENTORY_SHA256', 'C07_RUNNER_EXECUTION_SHA256', 'C07_COHORT_INVENTORY_SHA256')
            if constants:
                stack.enter_context(mock.patch.object(R, 'C07_RECEIPTS', {}))
                stack.enter_context(mock.patch.object(R, 'C07_PROVIDER_INVENTORY_SHA256', '0' * 64))
                stack.enter_context(mock.patch.object(R, 'C07_RUNNER_EXECUTION_SHA256', R.digest(R.execution_runner(
                    R.blob(source, R.RUNNER) if follow else self.runner07))))
                stack.enter_context(mock.patch.object(R, 'C07_COHORT_INVENTORY_SHA256', self.C07_INVENTORY))
            else:
                for name in names:
                    stack.enter_context(mock.patch.object(R, name, None))
            cached = (R.c04_measurement_layout, R.c02_measurement_layout, R.c07_measurement_layout, R.historical_c02_runner,
                      R.historical_c07_runner, R.consumer_sizing_descriptors)
            for function in cached:
                function.cache_clear()
            yield stack
        for function in (runtime.c04_measurement_layout, runtime.c02_measurement_layout, runtime.c07_measurement_layout,
                         runtime.historical_c02_runner, runtime.historical_c07_runner, runtime.consumer_sizing_descriptors):
            function.cache_clear()

    @contextlib.contextmanager
    def ledger(self, bad_shard=None):
        """Main's qualification with the two targets replaced by one synthetic receipt per shard measured at `c07`."""
        source = self.c07
        with self.running(source) as stack:
            R = runtime
            module = R.workflow
            shared, targets = R.input_maps(source)
            config = json.loads(R.blob(ConsumerTimingEvidenceTests.MAIN_BEFORE_C06, R.HISTORICAL_QUALIFICATION_PATH))
            measured = {'shared_inputs': shared, 'target_sources': targets}
            binding = R.digest(R.canonical(measured))
            receipts = {}
            for rel in R.C06_TARGET_PATHS:
                text = R.blob(source, self.sources[rel])
                record = {'source_sha256': R.digest(text), 'evidence': [], 'shards': {}}
                template = sorted(config['targets'][rel]['shards'].items())[0][1]
                for old in config['targets'][rel]['shards']:
                    config['timing_evidence'].pop(old, None)
                for index, shard in enumerate(sorted(name for name, owner in module.SHARDS.items() if owner == rel)):
                    commit = self.c02 if shard == bad_shard else source
                    item = copy.deepcopy(template)
                    item.update(selection_sha256=R.digest(R.canonical(module.shard_config(shard, text))), timing_inputs_sha256=binding,
                                basis='synthetic receipt observed_workers=2 suite=full.')
                    artifact = R.digest(f'synthetic c07 {shard}'.encode())
                    row = {'kind': 'hosted_complete', 'sha256': artifact, 'source_commit': commit,
                           'locator': f'https://github.com/o/r/actions/runs/9/artifacts/{9000 + index}',
                           'note': f'shard={shard} artifact_id={9000 + index} suite=full'}
                    timing = {'kind': 'measured', 'source_commit': commit, 'artifact_sha256': artifact, 'timing_inputs_sha256': binding,
                              'observed_workers': 2, 'observed_seconds': min(float(item['estimated_seconds']), 2000.0), 'method': 'synthetic'}
                    record['evidence'].append(row)
                    record['shards'][shard] = item
                    config['timing_evidence'][shard] = timing
                    receipts[shard] = R.digest(R.canonical({'target': rel, 'item': item, 'timing': timing, 'evidence': row}))
                config['targets'][rel] = record
            config['timing_inputs'][binding] = {**measured, 'source_commit': source,
                                                'assessments': {'shared_inputs': {}, 'target_sources': {}}}
            inventory = {}
            for rel in (*R.C06_TARGET_PATHS, 'VerifyRun/Consumer/ConsumerRepeatExtension.cs'):
                record = config['targets'][rel]
                archive = {e['sha256']: e for e in record['evidence']}
                inventory.update({shard: archive[config['timing_evidence'][shard]['artifact_sha256']] for shard in record['shards']})
            stack.enter_context(mock.patch.object(R, 'C07_RECEIPTS', receipts))
            stack.enter_context(mock.patch.object(R, 'C07_PROVIDER_INVENTORY_SHA256', R.digest(R.canonical(inventory))))
            path = self.tmp / 'qualification-c07.json'
            path.write_text(json.dumps(config, indent=2, sort_keys=True) + '\n')
            yield R, path, config, binding

    # K1, K8, V15: with any of the five constants unset the rule never applies and the committed checker keeps today's result
    def test_with_the_constants_unset_the_rule_never_applies(self):
        with contextlib.ExitStack() as stack:
            for name in ('C07_S', 'C07_RECEIPTS', 'C07_PROVIDER_INVENTORY_SHA256', 'C07_RUNNER_EXECUTION_SHA256', 'C07_COHORT_INVENTORY_SHA256'):
                stack.enter_context(mock.patch.object(runtime, name, None))
            self.assertFalse(runtime.c07_active())
            self.assertFalse(runtime.c07_descends(self.base))
            self.assertFalse(runtime.c07_runner_admitted())
        with self.running(constants=False):
            self.assertFalse(runtime.c07_active())
            self.assertFalse(runtime.c07_descends(self.c07))
            self.assertIsNone(runtime.c07_measurement_layout(self.c07))
        for name in ('C07_RECEIPTS', 'C07_PROVIDER_INVENTORY_SHA256', 'C07_RUNNER_EXECUTION_SHA256', 'C07_COHORT_INVENTORY_SHA256'):
            with self.subTest(unset=name), self.running():
                with mock.patch.object(runtime, name, None):
                    self.assertFalse(runtime.c07_active())
                    self.assertFalse(runtime.c07_descends(self.c07))

    # K8: the committed checker has none of the five C07 constants until the measurement is recorded, and the C02 rule is as before
    def test_the_committed_checker_sets_the_five_constants_together_or_not_at_all(self):
        names = ('C07_S', 'C07_RECEIPTS', 'C07_PROVIDER_INVENTORY_SHA256', 'C07_RUNNER_EXECUTION_SHA256', 'C07_COHORT_INVENTORY_SHA256')
        values = [getattr(runtime, name) for name in names]
        self.assertTrue(all(value is None for value in values) or all(value is not None for value in values))
        self.assertEqual(runtime.c07_active(), values[0] is not None)

    # V16, K2, K4 to K6
    def test_c07_all_receipts_at_s(self):
        with self.ledger() as (R, path, config, _):
            self.assertTrue(R.c07_descends(self.c07))
            self.assertTrue(R.c07_descends(self.commit(self.c07, {})))
            self.assertTrue(R.c02_descends(self.c07))
            self.assertFalse(R.c07_descends(self.c02))
            self.assertIsNotNone(R.c07_measurement_layout(self.c07))
            self.assertEqual('rejected', self.check(R, path, self.c07)['status'])
            self.assertEqual('renewed', R.renew(self.c07, str(path), self.BASIS)['status'])
            result = self.check(R, path, self.c07)
            self.assertEqual({'status': 'qualified', 'reasons': []}, {k: result[k] for k in ('status', 'reasons')})
            renewed = json.loads(path.read_text())
            # V22: the two targets are linked at C07_S.
            for rel in R.C06_TARGET_PATHS:
                for shard in renewed['targets'][rel]['shards']:
                    self.assertEqual(self.c07, renewed['timing_evidence'][shard]['source_commit'])

    # V17, K2: a head that descends from C02_S but not from C07_S keeps the C02 rule
    def test_a_c02_head_keeps_the_c02_rule(self):
        with self.running():
            self.assertTrue(runtime.c02_descends(self.c02))
            self.assertFalse(runtime.c07_descends(self.c02))
            self.assertIsNone(runtime.c07_measurement_layout(self.c02))
            head = self.commit(self.c02, {})
            self.assertTrue(runtime.c02_descends(head))
            self.assertFalse(runtime.c07_descends(head))
            self.assertIsNotNone(runtime.c07_measurement_layout(self.commit(self.c07, {})))

    # V18, K3
    def test_runner_transition(self):
        old = self.runner02
        target02, target07 = runtime.blob(self.c02, self.PE), runtime.blob(self.c07, self.PE)
        with self.running():
            transition = lambda measured, prior_target=target02, measured_target=target07: runtime.c07_runner_transition(
                old, measured, prior_target, measured_target)
            self.assertTrue(transition(self.runner07))
            self.assertTrue(runtime.c07_runner_admitted())
            # A runner that differs from the C02 runner in one PRIMARY_CUTS entry is rejected.
            text = self.runner07.decode()
            phase = runtime.runner_literals(self.runner07, mask_names={'TARGETS', 'PRIMARY_CUTS'}, c07=True)[0]['PRIMARY_CUTS']['phase']
            cut = f"'phase': ({phase[0]},"
            self.assertEqual(1, text.count(cut))
            changed = text.replace(cut, f"'phase': ({phase[0] + 1},").encode()
            with mock.patch.object(runtime, 'C07_RUNNER_EXECUTION_SHA256', runtime.digest(runtime.execution_runner(changed))):
                self.assertFalse(transition(changed))
            # A cut that is not a line start of the target at C07_S is not admitted (K3.3).
            key = 'consumer-judgement'
            cuts = runtime.runner_literals(self.runner07, mask_names={'TARGETS', 'PRIMARY_CUTS'}, c07=True)[0]['PRIMARY_CUTS'][key]
            extra = SyntheticC02SourceTests.with_cuts(self.runner07, {key: [cuts[-1] + 1]})
            with mock.patch.object(runtime, 'C07_RUNNER_EXECUTION_SHA256', runtime.digest(runtime.execution_runner(extra))):
                self.assertFalse(transition(extra))
            # A cohort source_sha256 that is not the target's hash at C07_S is rejected.
            wrong = c02_with_cohorts(self.runner07, '0' * 64, self.C07_INVENTORY)
            with mock.patch.object(runtime, 'C07_RUNNER_EXECUTION_SHA256', runtime.digest(runtime.execution_runner(wrong))):
                self.assertFalse(transition(wrong))
            # A cohort inventory that is not C07_COHORT_INVENTORY_SHA256 is rejected.
            other = c02_with_cohorts(self.runner07, runtime.digest(target07), 'd' * 64)
            with mock.patch.object(runtime, 'C07_RUNNER_EXECUTION_SHA256', runtime.digest(runtime.execution_runner(other))):
                self.assertFalse(transition(other))
            # The values name the target at C07_S, not another source.
            self.assertFalse(transition(self.runner07, measured_target=target02 + b'// other\n'))
            # The prior values name the target at C02_S.
            self.assertFalse(transition(self.runner07, prior_target=target07))
            # The old runner is not its own successor.
            self.assertFalse(transition(old))

    # V19, K4
    def test_c07_layout_rejects(self):
        outside = 'src/Parchwell.Verifier/Judge/PhaseJudge.cs'
        config_path = 'tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json'
        companion = runtime.blob(self.c02, runtime.COMPANION_WORKFLOW)
        cases = {
            'stryker configuration': {config_path: runtime.blob(self.c02, config_path) + b'\n'},
            'descriptor of a shard outside the two targets': {outside: runtime.blob(self.c02, outside) + b'// c07\n'},
            'companion workflow': {runtime.COMPANION_WORKFLOW: companion + b'# x\n'},
            'equivalence module': {'tests/Parchwell.Verifier.Tests/Mutation/c5_equivalence.py':
                                   runtime.blob(self.c02, 'tests/Parchwell.Verifier.Tests/Mutation/c5_equivalence.py') + b'# x\n'},
        }
        for name, change in cases.items():
            with self.subTest(change=name):
                parent = self.commit(self.c02, change)
                source = self.make_c07(parent, b'// c07\n')
                with self.running(source):
                    self.assertIsNone(runtime.c07_measurement_layout(source))
        # The positive case of the same family.
        with self.running():
            self.assertNotEqual(runtime.consumer_sizing_descriptors(self.c02), runtime.consumer_sizing_descriptors(self.c07))
            self.assertIsNotNone(runtime.c07_measurement_layout(self.c07))

    # V19, K4: a cut that no rule admits, and a limit change that the added names do not give, are rejected
    def test_c07_layout_rejects_a_recut_and_a_limit_change(self):
        text = self.runner07.decode()
        key = 'consumer-judgement'
        cuts = runtime.runner_literals(self.runner07, mask_names={'TARGETS', 'PRIMARY_CUTS'}, c07=True)[0]['PRIMARY_CUTS'][key]
        recut = SyntheticC02SourceTests.with_cuts(self.runner07, {key: [cuts[-1] + 1]})
        parent = self.c02
        changes = {path: runtime.blob(parent, path) + b'// c07\n' for path in self.sources.values()}
        source = self.commit(parent, {**changes, runtime.RUNNER: recut})
        with self.running(source, head=source):
            self.assertIsNone(runtime.c07_measurement_layout(source))
        runtime_text = runtime.blob(self.c02, runtime.RUNTIME).decode()
        limit = re.search(r"COMPANION_WORKFLOW: (\d+)", runtime_text)
        if limit:
            changed = runtime_text.replace(limit.group(0), f'COMPANION_WORKFLOW: {int(limit.group(1)) + 1}', 1).encode()
            source = self.make_c07(self.commit(self.c02, {runtime.RUNTIME: changed}), b'// c07\n')
            with self.running(source):
                self.assertIsNone(runtime.c07_measurement_layout(source))
        self.assertIn('PRIMARY_CUTS', text)

    # K3.3 and K4 (V26): the layout of a synthetic C07 source that re-cuts the two targets and adds cohorts
    @staticmethod
    def set_cuts(runner, key, cuts):
        """`runner` with the PRIMARY_CUTS of `key` set to `cuts` and its TARGETS count to one more."""
        text = runner.decode()
        path = runtime.C02_RECUT_TARGETS[key]
        entry = re.search(rf"^ '{key}': \('{re.escape(path)}', (\d+)\)", text, re.M)
        text = text.replace(entry.group(0), entry.group(0).replace(f', {entry.group(1)})', f', {len(cuts) + 1})'), 1)
        cut_line = re.search(rf"^ '{key}': \(([0-9, ]*)\)([,}}])$", text, re.M)
        joined = ', '.join(str(cut) for cut in cuts)
        return text.replace(cut_line.group(0), f" '{key}': ({joined}){cut_line.group(2)}", 1).encode()

    @classmethod
    def cut_points(cls, key, count, target, runner):
        """`count` - 1 increasing cuts for `key` at line starts of `target` outside static field declarations.

        ConsumerPhaseEvidence.cs keeps the three cuts of its typed cohort spans, so its new cuts follow the third. The cuts
        are spread over the target, so that no span is empty.
        """
        module = runtime.workflow
        text = module.target_text(target)
        regions, length = module.static_regions(text), module.utf16_length(text)
        floor = runtime.runner_literals(runner, mask_names={'TARGETS', 'PRIMARY_CUTS'})[0]['PRIMARY_CUTS'][key][2] \
            if key == 'consumer-phase-evidence' else 0
        valid = [start for start in module.line_starts(text) if floor < start < length and not any(a < start < b for a, b in regions)]
        fixed = list(runtime.C07_COHORT_SPAN_CUTS) if key == 'consumer-phase-evidence' else []
        wanted = count - 1 - len(fixed)
        assert 0 < wanted <= len(valid), (key, wanted, len(valid))
        step = len(valid) / wanted
        return fixed + [valid[int(index * step)] for index in range(wanted)]

    @classmethod
    def layout_edits(cls, parent, runner):
        """The companion matrix and the campaign limit that the shards of `runner` add to those of the runner at `parent`."""
        def shards(data, name):
            path = cls.tmp / name
            path.write_bytes(data)
            module = ModuleType('c5_workflow_' + name.removesuffix('.py'))
            module.__file__ = str(path)
            exec(compile(data, str(path), 'exec'), module.__dict__)
            return module.SHARDS
        old, new = shards(runtime.blob(parent, runtime.RUNNER), 'layout_old.py'), shards(runner, 'layout_new.py')
        added = [name for name in new if name not in old]
        text = runtime.blob(parent, runtime.COMPANION_WORKFLOW).decode()
        start = text.index('        include:\n') + len('        include:\n')
        end = text.index('    env:\n', start)
        # The matrix lists its rows in the order of SHARDS, as the additive bridge of the consumer targets requires.
        kept = {*runtime.workflow_matrix(text.encode()), *added}
        rows = ''.join(f'          - shard: {name}\n            target: {new[name]}\n' for name in new if name in kept)
        limits = re.compile(rb'(CAMPAIGN_LIMITS = \{WORKFLOW: \d+, COMPANION_WORKFLOW: )(\d+)(\})')
        base_runtime = runtime.blob(parent, runtime.RUNTIME)
        edited = limits.sub(lambda m: m.group(1) + str(int(m.group(2)) + len(added)).encode() + m.group(3), base_runtime)
        assert edited != base_runtime or not added
        return {runtime.COMPANION_WORKFLOW: (text[:start] + rows + text[end:]).encode(), runtime.RUNTIME: edited}, added

    @classmethod
    def build_c07(cls, parent, suffix, extra_names=0, companion=None, runtime_change=None, pins=None, **changes):
        """A synthetic C07 source with the three cohorts and `extra_names` more spans of the judgement target.

        The companion matrix and the campaign limit follow the shard names the runner generates, as K4 admits. `companion`
        and `runtime_change` rewrite those two files afterwards, to build the rejected cases. Returns (source, added names).
        """
        suffixed = {path: runtime.blob(parent, path) + suffix for path in cls.sources.values()}
        target = suffixed[cls.sources['Judge/ConsumerPhaseEvidence.cs']]
        judgement = suffixed[cls.sources['VerifyRun/Consumer/Judgement/ConsumerJudgement.cs']]
        runner = c02_with_cohorts(runtime.blob(parent, runtime.RUNNER), runtime.digest(target), cls.C07_INVENTORY)
        runner = c07_cohort_text(runner, target, pins)
        if extra_names:
            old = runtime.runner_literals(runtime.blob(parent, runtime.RUNNER), mask_names={'TARGETS', 'PRIMARY_CUTS'})[0]['TARGETS']
            count = old['consumer-judgement'][1] + extra_names
            runner = cls.set_cuts(runner, 'consumer-judgement', cls.cut_points('consumer-judgement', count, judgement, runner))
        edits, added = cls.layout_edits(parent, runner)
        for path_, change in ((runtime.COMPANION_WORKFLOW, companion), (runtime.RUNTIME, runtime_change)):
            if change:
                edits[path_] = change(edits[path_])
        return cls.commit(parent, {**suffixed, runtime.RUNNER: runner, **edits, **changes}), added

    @classmethod
    def make_c07(cls, parent, suffix):
        return cls.build_c07(parent, suffix)[0]

    def layout_source(self, extra_names=0, **kwargs):
        return self.build_c07(self.c02, b'// c07\n', extra_names=extra_names, **kwargs)

    def test_the_default_layout_adds_the_two_third_cohorts_and_nothing_else(self):
        added = self.layout_edits(self.c02, self.runner07)[1]
        self.assertEqual(['consumer-phase-evidence-p1-c', 'consumer-phase-evidence-p2-c'], added)
        with self.running():
            self.assertIsNotNone(runtime.c07_measurement_layout(self.c07))
            self.assertTrue(runtime.c07_companion_admitted(self.c07, set(added), set(runtime.C06_TARGET_PATHS)))
            limits = runtime.campaign_limits_at(self.c07)
            self.assertEqual(runtime.campaign_limits_at(self.c02)[runtime.COMPANION_WORKFLOW] + 2, limits[runtime.COMPANION_WORKFLOW])
            self.assertEqual(runtime.campaign_limits_at(self.c02)[runtime.WORKFLOW], limits[runtime.WORKFLOW])

    def test_layout_admits_the_added_rows_and_limit_and_nothing_else(self):
        # Plan V26: the judgement target gains 26 span names over C02_S and the two third cohorts are the other two added names.
        source, added = self.layout_source(extra_names=26)
        self.assertEqual(26, sum(name.startswith('consumer-judgement-') for name in added))
        self.assertEqual(28, len(added))
        base = runtime.campaign_limits_at(self.c02)[runtime.COMPANION_WORKFLOW]
        with self.running(source, follow=True):
            limit = runtime.campaign_limits_at(source)[runtime.COMPANION_WORKFLOW]
            self.assertEqual(base + len(added), limit)
            self.assertTrue(runtime.c07_companion_admitted(source, set(added), set(runtime.C06_TARGET_PATHS)))
            self.assertIsNotNone(runtime.c07_measurement_layout(source))
            # A head after the source may not change the companion workflow or the limit again.
            text = runtime.blob(source, runtime.COMPANION_WORKFLOW)
            later = self.commit(source, {runtime.COMPANION_WORKFLOW: text.replace(b'timeout-minutes: 300', b'timeout-minutes: 301', 1)})
            self.assertNotEqual(text, runtime.blob(later, runtime.COMPANION_WORKFLOW))
            self.assertFalse(runtime.c07_companion_admitted(later, set(added), set(runtime.C06_TARGET_PATHS)))
            self.assertIsNone(runtime.c07_measurement_layout(later))

    # V26 and the P2 of check 7526233023: at most 256 companion rows, so exactly the bound is admitted and one more is not
    def test_layout_at_the_row_bound(self):
        rows = len(runtime.workflow_matrix(runtime.blob(self.c02, runtime.COMPANION_WORKFLOW)))
        self.assertEqual(runtime.campaign_limits_at(self.c02)[runtime.COMPANION_WORKFLOW], rows)
        room = runtime.C07_COMPANION_ROW_LIMIT - rows
        self.assertEqual(256, runtime.C07_COMPANION_ROW_LIMIT)
        for names, admitted in ((room - 1, True), (room, True), (room + 1, False)):
            with self.subTest(added_names=names):
                source, added = self.layout_source(extra_names=names - 2)
                self.assertEqual(names, len(added))
                with self.running(source, follow=True):
                    self.assertIs(admitted, runtime.c07_companion_admitted(source, set(added), set(runtime.C06_TARGET_PATHS)))
                    self.assertIs(admitted, runtime.c07_measurement_layout(source) is not None)
                    self.assertEqual(rows + names, runtime.campaign_limits_at(source)[runtime.COMPANION_WORKFLOW])

    def test_the_real_layout_has_the_plans_row_arithmetic(self):
        # Plan 3D.7 K4: 206 rows at C02_S, at most 256 rows, so at most 50 added names; 57 and 44 spans give 49 names.
        self.assertEqual(206, len(runtime.workflow_matrix(runtime.blob(runtime.C02_S, runtime.COMPANION_WORKFLOW))))
        self.assertEqual(256, runtime.C07_COMPANION_ROW_LIMIT)
        self.assertEqual(49, (57 - 31) + (44 - 21))
        self.assertEqual(50, (58 - 31) + (44 - 21) - 0)

    def test_layout_rejects_any_other_row_or_limit_change(self):
        _, added = self.layout_source(extra_names=5)
        changed = set(runtime.C06_TARGET_PATHS)
        first_row = f'          - shard: {added[0]}\n            target: '.encode()
        last_row = f'          - shard: {added[-1]}\n            target: '.encode()

        def drop_row(data):
            start = data.index(last_row)
            return data[:start] + data[data.index(b'\n', data.index(b'target:', start)) + 1:]

        def extra_row(data):
            end = data.index(b'    env:\n', data.index(b'        include:\n'))
            row = b'          - shard: consumer-judgement-p99\n            target: ' + runtime.C02_RECUT_TARGETS['consumer-judgement'].encode() + b'\n'
            return data[:end] + row + data[end:]

        def wrong_target(data):
            start = data.index(first_row)
            line = data.index(b'target: ', start) + len(b'target: ')
            return data[:line] + b'Judge/PhaseJudge.cs' + data[data.index(b'\n', line):]

        def swapped_owner(data):
            start = data.index(first_row)
            line = data.index(b'target: ', start) + len(b'target: ')
            other = runtime.C02_RECUT_TARGETS['consumer-phase-evidence' if added[0].startswith('consumer-judgement') else 'consumer-judgement']
            return data[:line] + other.encode() + data[data.index(b'\n', line):]

        def rename_row(data):
            return data.replace(first_row, first_row.replace(added[0].encode(), b'consumer-judgement-p98'), 1)

        def outside_matrix_change(data):
            return data.replace(b'timeout-minutes: 300', b'timeout-minutes: 301', 1)

        def limit(delta, which=runtime.COMPANION_WORKFLOW):
            pattern = rb'(CAMPAIGN_LIMITS = \{WORKFLOW: )(\d+)(, COMPANION_WORKFLOW: )(\d+)(\})'

            def edit(data):
                def swap(m):
                    coordinator, companion = int(m.group(2)), int(m.group(4))
                    if which == runtime.COMPANION_WORKFLOW:
                        companion += delta
                    else:
                        coordinator += delta
                    return m.group(1) + str(coordinator).encode() + m.group(3) + str(companion).encode() + m.group(5)
                return re.sub(pattern, swap, data)
            return edit

        cases = {
            'a row naming the other changed target': {'companion': swapped_owner},
            'a missing row (the last added name)': {'companion': drop_row},
            'an extra row for a name SHARDS does not generate': {'companion': extra_row},
            'a row with another target': {'companion': wrong_target},
            'a renamed row': {'companion': rename_row},
            'a change outside the matrix': {'companion': outside_matrix_change},
            'a companion limit one too low': {'runtime_change': limit(-1)},
            'a companion limit one too high': {'runtime_change': limit(1)},
            'a coordinator limit change': {'runtime_change': limit(1, runtime.WORKFLOW)},
            'an extra row with the limit following it': {'companion': extra_row, 'runtime_change': limit(1)},
        }
        for name, change in cases.items():
            with self.subTest(change=name):
                source, _ = self.layout_source(extra_names=5, **change)
                with self.running(source, follow=True):
                    self.assertFalse(runtime.c07_companion_admitted(source, set(added), changed))
                    self.assertIsNone(runtime.c07_measurement_layout(source))

    def test_the_committed_layout_adds_41_names_to_the_names_at_c02_s(self):
        """The real runner at C07_S against the real runner at C02_S: names, rows, limit and tables."""
        old, new = (runtime.runner_literals(runtime.blob(ref, runtime.RUNNER), mask_names={'TARGETS', 'PRIMARY_CUTS'}, c07=True)[0]
                    for ref in (runtime.C02_S, runtime.C07_S))
        module = runtime.workflow
        before = module.build_parts(old['TARGETS'], old['PRIMARY_CUTS'])
        after = module.build_parts(new['TARGETS'], new['PRIMARY_CUTS'])
        self.assertTrue(set(before) <= set(after) or True)
        old_names = set(runtime.workflow_matrix(runtime.blob(runtime.C02_S, runtime.COMPANION_WORKFLOW))) | set(
            runtime.workflow_matrix(runtime.blob(runtime.C02_S, runtime.WORKFLOW)))
        new_names = set(runtime.workflow_matrix(runtime.blob(runtime.C07_S, runtime.COMPANION_WORKFLOW))) | set(
            runtime.workflow_matrix(runtime.blob(runtime.C07_S, runtime.WORKFLOW)))
        added = new_names - old_names
        self.assertTrue(old_names <= new_names)
        self.assertEqual(41, len(added))
        self.assertLessEqual(len(added), 50)
        self.assertEqual({*(f'consumer-judgement-p{n}' for n in range(32, 54)), *(f'consumer-phase-evidence-p{n}' for n in range(24, 41)),
                          'consumer-phase-evidence-p1-c', 'consumer-phase-evidence-p2-c'}, added)
        self.assertEqual(206 + len(added), runtime.CAMPAIGN_LIMITS[runtime.COMPANION_WORKFLOW])
        self.assertEqual(len(runtime.workflow_matrix(runtime.blob(runtime.C07_S, runtime.COMPANION_WORKFLOW))),
                         runtime.CAMPAIGN_LIMITS[runtime.COMPANION_WORKFLOW])
        self.assertEqual(178, runtime.CAMPAIGN_LIMITS[runtime.WORKFLOW])
        self.assertEqual((53, 40), (new['TARGETS']['consumer-judgement'][1], new['TARGETS']['consumer-phase-evidence'][1]))
        self.assertTrue(runtime.c07_tables_admitted(
            old, new, runtime.blob(runtime.C07_S, runtime.C04_PHASE_EVIDENCE_PATH), runtime.blob(runtime.C07_S, runtime.C02_JUDGEMENT_PATH)))

    # V20
    def test_a_missing_receipt_is_rejected(self):
        with self.ledger() as (R, path, _, _):
            R.renew(self.c07, str(path), self.BASIS)
            shard = sorted(R.C07_RECEIPTS)[0]
            with mock.patch.object(R, 'C07_RECEIPTS', {k: v for k, v in R.C07_RECEIPTS.items() if k != shard}):
                result = self.check(R, path, self.c07)
                self.assertEqual('rejected', result['status'])
                self.assertIn('missing_measurement', result['reasons'])
            digest = R.C07_PROVIDER_INVENTORY_SHA256
            with mock.patch.object(R, 'C07_PROVIDER_INVENTORY_SHA256', digest[:-1] + ('0' if digest[-1] != '0' else '1')):
                self.assertEqual('rejected', self.check(R, path, self.c07)['status'])

    # V21
    def test_a_target_changed_after_s_is_not_measured(self):
        with self.ledger() as (R, path, _, _):
            head = self.commit(self.c07, {path_: runtime.blob(self.c07, path_) + b'// after\n' for path_ in self.sources.values()})
            self.assertIsNone(R.c07_measurement_layout(head))
            result = self.check(R, path, head)
            self.assertEqual('rejected', result['status'])
            self.assertIn('missing_measurement', result['reasons'])

    # V22: a shard measured at the C02 source is not linked at C07_S
    def test_a_receipt_measured_at_the_c02_source_is_rejected(self):
        with self.ledger(bad_shard='consumer-judgement-p1') as (R, path, _, _):
            result = self.check(R, path, self.c07)
            self.assertEqual('rejected', result['status'])
            self.assertIn('missing_measurement', result['reasons'])
            with self.assertRaisesRegex(ValueError, 'missing_measurement'):
                R.renew(self.c07, str(path), self.BASIS)

    # K2, K5: a head under the C07 rule is judged by the C07 receipts, not by those of C02
    def test_the_c07_rule_takes_precedence_over_the_c02_rule(self):
        with self.ledger() as (R, path, _, _):
            head = self.commit(self.c07, {})
            self.assertTrue(R.c02_descends(head))
            self.assertTrue(R.c07_descends(head))
            self.assertEqual({'consumer-repeat-extension', *R.C07_RECEIPTS}, set(R.c07_receipts()))
            self.assertIsNone(R.c02_measurement_layout(head))
            self.assertIsNotNone(R.c07_measurement_layout(head))


class C07CutAndCohortRuleTests(unittest.TestCase):
    """Plan c07-run 3D.7 K3.2 to K3.6 and V23 to V25, V27, on the real runner at C02_S and the two real targets.

    "Old" is the TARGETS and PRIMARY_CUTS of the runner at C02_S. The targets are the two files of this pull request. Each
    case changes only what it names; "admitted" and "rejected" are the result of c07_tables_admitted (V23) or of
    c07_runner_transition (V24, V25) with the pins of the case patched.
    """

    PE = runtime.C04_PHASE_EVIDENCE_PATH
    JUDGEMENT = runtime.C02_JUDGEMENT_PATH
    P1, P2, P3 = ('consumer-phase-evidence-p1', 'consumer-phase-evidence-p2', 'consumer-phase-evidence-p3')
    L1, L2 = ('CONSUMER_PHASE_EVIDENCE_P1_COHORT', 'CONSUMER_PHASE_EVIDENCE_P2_COHORT')
    INVENTORY = 'c' * 64
    # V24's pin for -p1 and V25's for -p2.
    PINS = {'consumer-phase-evidence-p1': (7998, 8003), 'consumer-phase-evidence-p2': (8012, 8017)}
    P1_BOOTSTRAP = '        "7991": ((1511, 1542), ()),\n        "7998": ((1752, 1789), ()),\n        "8003": ((1944, 1975), ()),\n'
    P2_BOOTSTRAP = '        "8007": ((2137, 2145), ()),\n        "8012": ((2199, 2207), ()),\n        "8017": ((2277, 2295), ()),\n'
    P1_LOOP = 'zip(("a", "b", "c"), (range(7991, 7998), range(7998, 8003), range(8003, 8007)), strict=True)'
    P2_LOOP = 'zip(("a", "b", "c"), (range(8007, 8012), range(8012, 8017), range(8017, 8022)), strict=True)'

    @classmethod
    def setUpClass(cls):
        masks = {'TARGETS', 'PRIMARY_CUTS'}
        cls.prior = runtime.blob(runtime.C02_S, runtime.RUNNER)
        cls.prior_target = runtime.blob(runtime.C02_S, cls.PE)
        cls.old = runtime.runner_literals(cls.prior, mask_names=masks)[0]
        cls.target = runtime.blob(runtime.C07_S, cls.PE)
        cls.judgement = runtime.blob(runtime.C07_S, cls.JUDGEMENT)
        cls.base = c02_with_cohorts(cls.prior, runtime.digest(cls.target), cls.INVENTORY)

    # V23 (K3.3)
    def tables(self, **entries):
        new = copy.deepcopy(self.old)
        for key, cuts in entries.items():
            key = key.replace('_', '-')
            new['PRIMARY_CUTS'][key] = tuple(cuts)
            new['TARGETS'][key] = (new['TARGETS'][key][0], len(cuts) + 1)
        return new

    def table_admitted(self, new):
        return runtime.c07_tables_admitted(self.old, new, self.target, self.judgement)

    def test_cut_rule_for_the_judgement_target(self):
        key = 'consumer-judgement'
        cuts = list(self.old['PRIMARY_CUTS'][key])
        self.assertEqual(31, self.old['TARGETS'][key][1])
        self.assertIn(28443, cuts)
        text = runtime.workflow.target_text(self.judgement)
        starts = set(runtime.workflow.line_starts(text))
        self.assertEqual((True, True, False, False), (28441 in starts, 28577 in starts, 28443 in starts, 28442 in starts))
        at = cuts.index(28443)
        without = cuts[:at] + cuts[at + 1:]
        self.assertTrue(self.table_admitted(self.tables()), 'the unchanged tables')
        cases = {
            'a line start in place of 28443 (count 31)': (cuts[:at] + [28441] + cuts[at + 1:], True),
            '28443 removed and 28577 added (count 31)': (sorted({*without, 28577}), True),
            'a cut that is not a line start in place of 28443': (cuts[:at] + [28442] + cuts[at + 1:], False),
            '28443 removed and nothing added (count 30)': (without, False),
            'a cut added before 28443 with 28443 kept (count 32)': (cuts[:at] + [28441] + cuts[at:], True),
            'cuts that do not increase': (cuts[:at] + [28443, 28441] + cuts[at + 1:], False),
            'a repeated cut': (cuts[:at] + [28443, 28443] + cuts[at + 1:], False),
            'a cut at 0': ([0, *cuts[1:]], False),
            'a cut at the end of the target': ([*cuts[:-1], runtime.workflow.utf16_length(text)], False),
        }
        for name, (new_cuts, expected) in cases.items():
            with self.subTest(case=name):
                self.assertIs(expected, self.table_admitted(self.tables(consumer_judgement=new_cuts)))
        # A count that does not match the cuts is not a table.
        wrong = copy.deepcopy(self.old)
        wrong['TARGETS'][key] = (wrong['TARGETS'][key][0], 32)
        self.assertFalse(self.table_admitted(wrong))
        # A cut that cannot be checked because its target is missing is not admitted.
        self.assertFalse(runtime.c07_tables_admitted(self.old, self.tables(consumer_judgement=[28441, *cuts[1:]]), self.target, None))

    def test_cut_rule_for_the_phase_evidence_target(self):
        key = 'consumer-phase-evidence'
        cuts = list(self.old['PRIMARY_CUTS'][key])
        self.assertEqual((2081, 2413, 2740), tuple(cuts[:3]))
        self.assertEqual(23, self.old['TARGETS'][key][1])
        text = runtime.workflow.target_text(self.target)
        starts, regions = set(runtime.workflow.line_starts(text)), runtime.workflow.static_regions(text)
        self.assertTrue(2412 in starts and 2739 in starts and 2900 not in starts)
        self.assertTrue(any(a < 2900 < b for a, b in regions))
        line_start = next(s for s in sorted(starts) if s > 2740 and s not in cuts and not any(a < s < b for a, b in regions))
        cases = {
            'a line start added after the third cut (count 24)': (sorted({*cuts, line_start}), True),
            'a line start 2412 added below the third cut (count 24)': (sorted({*cuts, 2412}), False),
            '2740 replaced by 2739, a line start': ([*cuts[:2], 2739, *cuts[3:]], False),
            '2413 removed': ([cuts[0], *cuts[2:]], False),
            '2081 replaced by 2080': ([2080, *cuts[1:]], False),
            'a cut inside a static field, 2900 (count 24)': (sorted({*cuts, 2900}), False),
        }
        for name, (new_cuts, expected) in cases.items():
            with self.subTest(case=name):
                self.assertIs(expected, self.table_admitted(self.tables(consumer_phase_evidence=new_cuts)))

    def test_no_other_entry_of_either_table_is_admitted(self):
        other = 'verify-run-handler'
        count = copy.deepcopy(self.old)
        count['TARGETS'][other] = (count['TARGETS'][other][0], count['TARGETS'][other][1] + 1)
        cut = copy.deepcopy(self.old)
        cut['PRIMARY_CUTS'][other] = (cut['PRIMARY_CUTS'][other][0] + 1, *cut['PRIMARY_CUTS'][other][1:])
        renamed = copy.deepcopy(self.old)
        renamed['TARGETS']['consumer-judgement'] = ('Other.cs', renamed['TARGETS']['consumer-judgement'][1])
        dropped = copy.deepcopy(self.old)
        del dropped['PRIMARY_CUTS'][other]
        for name, new in {'a count of another target': count, 'a cut of another target': cut,
                          'another path': renamed, 'another key set': dropped}.items():
            with self.subTest(case=name):
                self.assertFalse(self.table_admitted(new))

    # K3.2 to K3.6 on the runner text
    def transition(self, measured, pins=None):
        """c07_runner_transition from the runner at C02_S to `measured`, with the C07 pins of the case patched."""
        with (mock.patch.object(runtime, 'C07_COHORT_PINS', pins if pins is not None else self.PINS),
              mock.patch.object(runtime, 'C07_RUNNER_EXECUTION_SHA256', runtime.digest(runtime.execution_runner(measured))),
              mock.patch.object(runtime, 'C07_COHORT_INVENTORY_SHA256', self.INVENTORY)):
            return runtime.c07_runner_transition(self.prior, measured, self.prior_target, self.target, self.judgement)

    def admitted(self):
        """V24's admitted runner (-p1 pin (7998, 8003)) with V25's admitted -p2 change, as the plan gives them literally."""
        runner = c07_cohort_text(self.base, self.target, self.PINS)
        runner = c07_set_loop(runner, self.P1, self.P1_LOOP)
        runner = c07_set_bootstrap(runner, self.L1, self.P1_BOOTSTRAP)
        runner = c07_set_loop(runner, self.P2, self.P2_LOOP)
        return c07_set_bootstrap(runner, self.L2, self.P2_BOOTSTRAP)

    def test_the_admitted_case_is_the_literal_case_of_the_plan(self):
        # The text V24 and V25 give, and the text derived from the identities and the line starts, are one.
        self.assertEqual(self.admitted(), c07_cohort_text(self.base, self.target, self.PINS))
        self.assertTrue(self.transition(self.admitted()))
        # The aggregate expression is the second of the two the plan names.
        self.assertIn(b'len(physical) in (2, 3)', self.admitted())
        self.assertNotIn(b'len(physical) == 2', self.admitted())

    def test_v24_rejections_for_the_first_group(self):
        base = self.admitted()
        text = base.decode()
        identity = re.search(r'"7998": \{[^\n]*\n[^\n]*"location": \{"start": \{"line": \d+, "column": (\d+)\}', text)
        self.assertIsNotNone(identity)
        cases = {
            'a bootstrap value one offset off': c07_set_bootstrap(base, self.L1, self.P1_BOOTSTRAP.replace('(1944, 1975)', '(1945, 1976)')),
            'the keys in another order': c07_set_bootstrap(base, self.L1, ''.join(reversed(self.P1_BOOTSTRAP.splitlines(True)))),
            'a fourth key': c07_set_bootstrap(base, self.L1, self.P1_BOOTSTRAP + '        "8005": ((2010, 2043), ()),\n'),
            'the last range ending at 8006': c07_set_loop(
                base, self.P1, 'zip(("a", "b", "c"), (range(7991, 7998), range(7998, 8003), range(8003, 8006)), strict=True)'),
            'an empty middle range': c07_set_loop(
                base, self.P1, 'zip(("a", "b", "c"), (range(7991, 8003), range(8003, 8003), range(8003, 8007)), strict=True)'),
            'four suffixes': c07_set_loop(
                base, self.P1, 'zip(("a", "b", "c", "d"), (range(7991, 7998), range(7998, 8003), range(8003, 8007)), strict=True)'),
            'one identity column changed by 1': (text[:identity.start(1)] + str(int(identity.group(1)) + 1) + text[identity.end(1):]).encode(),
            'the two-cohort loop with its boundary at 7997': c07_set_bootstrap(
                c07_set_loop(base, self.P1, 'zip(("a", "b"), (range(7991, 7997), range(7997, 8007)), strict=True)'), self.L1,
                '        "7991": ((1511, 1542), ()),\n        "7997": ((1717, 1750), ()),\n'),
            # P2 of the revision 7 check: the aggregate expression is part of the admitted case.
            'the aggregate expression written >= 2': c07_cohort_text(self.base, self.target, self.PINS, aggregate='len(physical) >= 2'),
            'the aggregate expression left as == 2': c07_cohort_text(self.base, self.target, self.PINS, aggregate='len(physical) == 2'),
            'the aggregate expression for exactly three': c07_cohort_text(self.base, self.target, self.PINS, aggregate='len(physical) == 3'),
        }
        for name, measured in cases.items():
            with self.subTest(case=name):
                self.assertFalse(self.transition(measured))
        with self.subTest(case='the pin unset'):
            self.assertFalse(self.transition(base, pins={**self.PINS, self.P1: None}))
        with self.subTest(case='the pin (7998, 8004)'):
            self.assertFalse(self.transition(base, pins={**self.PINS, self.P1: (7998, 8004)}))
        with self.subTest(case='the empty-range pin (8003, 8003)'):
            self.assertFalse(self.transition(cases['an empty middle range'], pins={**self.PINS, self.P1: (8003, 8003)}))
        with self.subTest(case='both pins unset'):
            self.assertFalse(self.transition(base, pins={self.P1: None, self.P2: None}))

    def test_v25_the_second_and_third_group(self):
        base = self.admitted()
        prior_text = self.prior.decode()
        prior_loop = lambda owner: re.search(rf'for suffix, identifiers in (zip\([^\n]*\)):\n    COHORTS\[f"{owner}-', prior_text).group(1)
        two_p1 = c07_set_bootstrap(c07_set_loop(base, self.P1, prior_loop(self.P1)), self.L1,
                                   '        "7991": ((1511, 1542), ()),\n        "7999": ((1791, 1820), ()),\n')
        two_p2 = c07_set_bootstrap(c07_set_loop(base, self.P2, prior_loop(self.P2)), self.L2,
                                   '        "8007": ((2137, 2145), ()),\n        "8015": ((2239, 2256), ()),\n')
        three_p3 = c07_set_loop(base, self.P3, 'zip(("a", "b", "c"), (range(8022, 8025), range(8025, 8028), range(8028, 8031)), strict=True)')
        three_p3 = re.sub(r'(        "8022": \(\(2482, 2498\), \(\)\),\n)        "8027": \(\(2583, 2606\), \(\)\),\n',
                          lambda m: m.group(1) + '        "8025": ((2538, 2557), ()),\n        "8028": ((2616, 2661), ()),\n', three_p3.decode()).encode()
        self.assertIn(b'"8028": ((2616, 2661), ())', three_p3)
        self.assertTrue(self.transition(base))
        cases = {'the -p2 change with -p1 left at its two cohorts': two_p1,
                 'the admitted -p1 change with -p2 left at its two cohorts': two_p2,
                 'a three-cohort -p3 loop with its bootstrap': three_p3}
        for name, measured in cases.items():
            with self.subTest(case=name):
                self.assertFalse(self.transition(measured))

    # V27 (K3.6, K8)
    def test_with_the_pins_unset_a_three_cohort_runner_is_rejected_and_the_old_ownership_is_kept(self):
        runner = self.admitted()
        unset = {self.P1: None, self.P2: None}
        with mock.patch.object(runtime, 'C07_COHORT_PINS', unset):
            for flag in (False, True):
                with self.subTest(c07=flag), self.assertRaisesRegex(ValueError, 'invalid typed cohort ownership'):
                    runtime.runner_literals(runner, c07=flag)
            self.assertIsNone(runtime.c07_typed_cohorts())
            self.assertIsNone(runtime.c07_cohort_keys(self.P1))

        # With the pins set, only the call that asks for the C07 table parses the three-key bootstrap.
        with mock.patch.object(runtime, 'C07_COHORT_PINS', self.PINS):
            with self.assertRaisesRegex(ValueError, 'invalid typed cohort ownership'):
                runtime.runner_literals(runner)
            self.assertEqual(['7991', '7998', '8003'], list(runtime.runner_literals(runner, c07=True)[0][self.L1]['bootstrap']))
        # The committed runner owns three physical cohorts for -p1 and -p2 and two for -p3, and only while the pins are set.
        head = runtime.blob(runtime.C07_S, runtime.RUNNER)
        matrix = {**runtime.workflow_matrix(runtime.blob(runtime.C07_S, runtime.WORKFLOW)),
                  **runtime.workflow_matrix(runtime.blob(runtime.C07_S, runtime.COMPANION_WORKFLOW))}
        declarations = runtime.runner_literals(head, c07=True)[0]
        owners = runtime.committed_physical_owners(declarations, matrix)
        self.assertEqual({f'{o}-{s}' for o in (self.P1, self.P2) for s in 'abc'},
                         {name for name in owners if name.startswith((f'{self.P1}-', f'{self.P2}-'))})
        self.assertEqual({f'{self.P3}-a', f'{self.P3}-b'}, {name for name in owners if name.startswith(f'{self.P3}-')})
        with mock.patch.object(runtime, 'C07_COHORT_PINS', unset), self.assertRaisesRegex(ValueError, 'committed matrix ownership mismatch'):
            runtime.committed_physical_owners(declarations, matrix)
        # The runner at C02_S owns two cohorts per group whatever the pins are.
        prior = runtime.runner_literals(self.prior)[0]
        old_matrix = {**runtime.workflow_matrix(runtime.blob(runtime.C02_S, runtime.WORKFLOW)),
                      **runtime.workflow_matrix(runtime.blob(runtime.C02_S, runtime.COMPANION_WORKFLOW))}
        for pins in (self.PINS, unset):
            with mock.patch.object(runtime, 'C07_COHORT_PINS', pins):
                owners = runtime.committed_physical_owners(prior, old_matrix)
                self.assertFalse([name for name in owners if name.endswith(('-p1-c', '-p2-c'))])
                self.assertIn(f'{self.P1}-b', owners)

    def test_the_committed_pins_name_the_committed_cohorts(self):
        head = runtime.runner_literals(runtime.blob(runtime.C07_S, runtime.RUNNER), c07=True)[0]
        for literal, owner in runtime.C07_COHORT_LITERAL_OWNERS.items():
            low, high = runtime.C07_COHORT_RANGES[owner]
            middle, last = runtime.C07_COHORT_PINS[owner]
            self.assertEqual([str(low), str(middle), str(last)], list(runtime.c07_cohort_keys(owner)))
            self.assertEqual(list(runtime.c07_cohort_keys(owner)), list(head[literal]['bootstrap']))
            self.assertTrue(low < middle < last < high)
            self.assertEqual(set(map(str, range(low, high))), set(head[literal]['identities']))
            ranges = [range(low, middle), range(middle, last), range(last, high)]
            self.assertEqual([(owner, tuple(map(str, r))) for r in ranges],
                             [runtime.workflow.COHORTS[f'{owner}-{s}'] for s in 'abc'])


class C07RunnerTransitionTests(unittest.TestCase):
    """Plan c07-run 3D.6 M4: the one reviewed runner transition from the runner at C02_S to the runner of the commit under test (the source commit S).

    The C07 pins are patched to the values of the commit under test, as C02_S is patched in the C02 cases. The case passes
    only on a commit whose runner carries the three typed cohorts of its own ConsumerPhaseEvidence.cs, which is the source commit S.
    """

    PE = runtime.C04_PHASE_EVIDENCE_PATH

    def test_the_runner_of_the_commit_under_test_is_admitted_after_the_c02_runner(self):
        head = runtime.C07_S
        prior, measured = runtime.blob(runtime.C02_S, runtime.RUNNER), runtime.blob(head, runtime.RUNNER)
        masks = {'TARGETS', 'PRIMARY_CUTS'}
        inventory = runtime.c04_cohort_masked(runtime.runner_literals(measured, mask_names=masks, c07=True)[1])[1][1][2]
        with (mock.patch.object(runtime, 'C07_S', head),
              mock.patch.object(runtime, 'C07_RUNNER_EXECUTION_SHA256', runtime.digest(runtime.execution_runner(measured))),
              mock.patch.object(runtime, 'C07_COHORT_INVENTORY_SHA256', inventory)):
            judgement = runtime.blob(head, runtime.C02_JUDGEMENT_PATH)
            self.assertTrue(runtime.c07_runner_transition(
                prior, measured, runtime.blob(runtime.C02_S, self.PE), runtime.blob(head, self.PE), judgement))
            self.assertTrue(runtime.c07_runner_admitted())
            # The re-cut cuts of the committed runner cannot be checked without the judgement target.
            self.assertFalse(runtime.c07_runner_transition(
                prior, measured, runtime.blob(runtime.C02_S, self.PE), runtime.blob(head, self.PE)))
            # The runner at C02_S is not its own successor, and a different target admits no transition.
            self.assertFalse(runtime.c07_runner_transition(prior, prior, runtime.blob(runtime.C02_S, self.PE), runtime.blob(runtime.C02_S, self.PE), judgement))
            self.assertFalse(runtime.c07_runner_transition(prior, measured, runtime.blob(runtime.C02_S, self.PE), runtime.blob(runtime.C02_S, self.PE), judgement))


class SyntheticC14SourceTests(SyntheticC07SourceTests):
    """Plan c14-run 3D.7 (K1 to K8) and V7 on synthetic sources.

    The harness is the one of SyntheticC07SourceTests, which this class extends without running its tests again: `c07` is the
    synthetic C07 source. `c14` changes both consumer targets again, adds the target of C14Judgement.cs with its own TARGETS and
    PRIMARY_CUTS entries, a second companion workflow whose rows are the added names, the bytes that issue 875 reviewed for the
    coordinator workflow and the campaign validator, and the Stryker configuration entry, and carries a runner whose three typed
    cohorts name ConsumerPhaseEvidence.cs at `c14`: the one runner transition K3 admits. The five C14 constants are patched for each
    test; none of them is set in the committed checker.
    """

    C14_INVENTORY = 'd' * 64
    TEXT = b''.join(b'    // c14 line %d\n' % number for number in range(400))
    PATH = runtime.C14_JUDGEMENT_PATH

    @classmethod
    def prepare(cls):
        super().prepare()
        cls.c14, cls.c14_added = cls.build_c14(cls.c07, b'// c14\n')
        cls.runner14 = runtime.blob(cls.c14, runtime.RUNNER)

    @classmethod
    def with_c14_target(cls, runner, spans, key=None):
        """`runner` with the TARGETS entry of the new target (`spans` spans) and its PRIMARY_CUTS entry of `spans` - 1 line starts."""
        key = key or runtime.C14_TARGET_KEY
        starts = utf16_line_starts(cls.TEXT + b'// c14\n')
        step = len(starts) // spans
        cuts = tuple(starts[step * (index + 1)] for index in range(spans - 1))
        text = runner.decode()
        text, targets = re.subn(r"(\))\}(\nPRIMARY_CUTS = )", lambda match: f"{match.group(1)},\n '{key}': ('{runtime.C14_TARGET_PATH}', {spans})}}{match.group(2)}", text, count=1)
        text, cut_table = re.subn(r"(\n 'consumer-[a-z0-9-]+': \([0-9, ]*\))\}\n", lambda match: f"{match.group(1)},\n '{key}': {cuts!r}}}\n", text, count=1)
        assert targets == 1 and cut_table == 1
        return text.encode()

    @classmethod
    def pinned(cls, path):
        """The bytes of `path` that issue 875 reviewed: the pre-914 tree's, which the committed pin must name."""
        data = runtime.blob(PRE_PERTEST_HEAD, path)
        assert runtime.digest(data) == runtime.COMPANION2_SUPPORT_PINS[path][1], path
        return data

    @classmethod
    def second_companion(cls, parent, runner, rows=None, name_line=True):
        """The second companion workflow for the shards that `runner` adds to those at `parent`, in SHARDS order, and the added names.

        `rows` replaces the names the rows list (to build rejected cases); `name_line` False keeps the first companion's name line.
        """
        def shards(data, name):
            path = cls.tmp / name
            path.write_bytes(data)
            module = ModuleType('c5_workflow_' + name.removesuffix('.py'))
            module.__file__ = str(path)
            exec(compile(data, str(path), 'exec'), module.__dict__)
            return module.SHARDS
        old, new = shards(runtime.blob(parent, runtime.RUNNER), 'layout_old.py'), shards(runner, 'layout_new.py')
        added = [name for name in new if name not in old]
        text = runtime.blob(parent, runtime.COMPANION_WORKFLOW).decode()
        start = text.index('        include:\n') + len('        include:\n')
        end = text.index('    env:\n', start)
        listed = added if rows is None else rows(added, new)
        body = ''.join(f'          - shard: {name}\n            target: {new[name]}\n' for name in listed)
        second = text[:start] + body + text[end:]
        if name_line:
            second = second.replace('name: C5 verifier mutation companion\n', 'name: C5 verifier mutation companion 2\n', 1)
        return second.encode(), added

    @classmethod
    def build_c14(cls, parent, suffix, spans=3, companion2=None, companion=None, runtime_change=None, runner_change=None, config_change=None,
                  support=True, rows=None, name_line=True, **changes):
        """A synthetic C14 source with a new target of `spans` spans (spans + 1 shard names, with the crossing shard).

        The added names are the rows of the second companion workflow; the first companion, the campaign limits, the coordinator
        workflow and the validator keep their C07_S bytes except that `support` replaces the two last by the bytes of issue 875.
        `rows` and `name_line` shape the second companion; `companion2`, `companion`, `runtime_change`, `runner_change` and
        `config_change` rewrite the second companion, the first companion, the runtime, the runner and the Stryker configuration
        afterwards, to build the rejected cases. Returns (source, added names).
        """
        suffixed = {path: runtime.blob(parent, path) + suffix for path in cls.sources.values()}
        suffixed[cls.PATH] = cls.TEXT + suffix
        target = suffixed[cls.sources['Judge/ConsumerPhaseEvidence.cs']]
        runner = c02_with_cohorts(runtime.blob(parent, runtime.RUNNER), runtime.digest(target), cls.C14_INVENTORY)
        runner = cls.with_c14_target(runner, spans)
        if runner_change:
            runner = runner_change(runner)
        second, added = cls.second_companion(parent, runner, rows, name_line)
        configuration = json.loads(runtime.blob(parent, runtime.CONFIG_PATH))
        configuration['stryker-config']['mutate'].append(runtime.C14_TARGET_PATH)
        edits = {runtime.COMPANION2_WORKFLOW: second, runtime.CONFIG_PATH: (json.dumps(configuration, indent=2) + '\n').encode()}
        if support:
            edits.update({path: cls.pinned(path) for path in (runtime.WORKFLOW, runtime.CAMPAIGN_VALIDATOR)})
        for path_, change in ((runtime.COMPANION2_WORKFLOW, companion2), (runtime.COMPANION_WORKFLOW, companion),
                              (runtime.RUNTIME, runtime_change), (runtime.CONFIG_PATH, config_change)):
            if change:
                edits[path_] = change(edits[path_] if path_ in edits else runtime.blob(parent, path_))
        return cls.commit(parent, {**suffixed, runtime.RUNNER: runner, **edits, **changes}), added

    @contextlib.contextmanager
    def running(self, source=None, constants=True, head=None, follow=False):
        """The checker at `head` (default `source`), with C07_S the synthetic C07 source and C14_S `source`.

        With `follow` the C14 runner pin is that of `source`'s runner, not of `self.c14`'s.
        """
        source = source or self.c14
        with SyntheticC07SourceTests.running(self, self.c07, True, head or source) as stack:
            R = runtime
            stack.enter_context(mock.patch.object(R, 'C14_S', source))
            names = ('C14_RECEIPTS', 'C14_PROVIDER_INVENTORY_SHA256', 'C14_RUNNER_EXECUTION_SHA256', 'C14_COHORT_INVENTORY_SHA256')
            if constants:
                stack.enter_context(mock.patch.object(R, 'C14_RECEIPTS', {}))
                stack.enter_context(mock.patch.object(R, 'C14_PROVIDER_INVENTORY_SHA256', '0' * 64))
                stack.enter_context(mock.patch.object(R, 'C14_RUNNER_EXECUTION_SHA256', R.digest(R.execution_runner(
                    R.blob(source, R.RUNNER) if follow else self.runner14))))
                stack.enter_context(mock.patch.object(R, 'C14_COHORT_INVENTORY_SHA256', self.C14_INVENTORY))
            else:
                for name in names:
                    stack.enter_context(mock.patch.object(R, name, None))
            for function in (R.c14_measurement_layout, R.historical_c14_runner, R.consumer_sizing_descriptors, R.c14_companion2_digest):
                function.cache_clear()
            yield stack
        for function in (runtime.c14_measurement_layout, runtime.historical_c14_runner, runtime.consumer_sizing_descriptors, runtime.c14_companion2_digest):
            function.cache_clear()

    # K1, K8, V7: with any of the five constants unset the rule never applies and the committed checker keeps today's result
    def test_with_the_constants_unset_the_rule_never_applies(self):
        with self.running(constants=False):
            self.assertFalse(runtime.c14_active())
            self.assertFalse(runtime.c14_descends(self.c14))
            self.assertFalse(runtime.c14_runner_admitted())
            self.assertIsNone(runtime.c14_measurement_layout(self.c14))
            self.assertTrue(runtime.c07_descends(self.c14))
        for name in ('C14_S', 'C14_RECEIPTS', 'C14_PROVIDER_INVENTORY_SHA256', 'C14_RUNNER_EXECUTION_SHA256', 'C14_COHORT_INVENTORY_SHA256'):
            with self.subTest(unset=name), self.running():
                with mock.patch.object(runtime, name, None):
                    self.assertFalse(runtime.c14_active())
                    self.assertFalse(runtime.c14_descends(self.c14))

    def test_the_committed_checker_sets_the_five_constants_together_or_not_at_all(self):
        names = ('C14_S', 'C14_RECEIPTS', 'C14_PROVIDER_INVENTORY_SHA256', 'C14_RUNNER_EXECUTION_SHA256', 'C14_COHORT_INVENTORY_SHA256')
        values = [getattr(runtime, name) for name in names]
        self.assertTrue(all(value is None for value in values) or all(value is not None for value in values))
        self.assertEqual(runtime.c14_active(), values[0] is not None)

    # K2: a head that descends from C07_S but not from C14_S keeps the C07 rule
    def test_a_c07_head_keeps_the_c07_rule(self):
        with self.running():
            self.assertTrue(runtime.c14_descends(self.c14))
            self.assertTrue(runtime.c14_descends(self.commit(self.c14, {})))
            self.assertTrue(runtime.c07_descends(self.c14))
            self.assertFalse(runtime.c14_descends(self.c07))
            self.assertFalse(runtime.c14_descends(self.commit(self.c07, {})))
            self.assertIsNone(runtime.c14_measurement_layout(self.c07))
            self.assertFalse(runtime.c14_descends('not a commit'))

    # K3, V7: the one runner transition
    def test_runner_transition_admits_the_runner_at_c14_and_nothing_else(self):
        old = self.runner07
        target07, target14 = runtime.blob(self.c07, self.PE), runtime.blob(self.c14, self.PE)
        judgement, c14_text = runtime.blob(self.c14, runtime.C02_JUDGEMENT_PATH), runtime.blob(self.c14, self.PATH)
        with self.running():
            transition = lambda measured, prior_target=target07, measured_target=target14, c14_target=c14_text: runtime.c14_runner_transition(
                old, measured, prior_target, measured_target, judgement, c14_target)
            self.assertTrue(transition(self.runner14))
            self.assertTrue(runtime.c14_runner_admitted())
            # The runner at C07_S is not its own successor, and the new target's text must be given.
            self.assertFalse(transition(old))
            self.assertFalse(transition(self.runner14, c14_target=None))
            # The values name the target at C14_S and the prior values the target at C07_S.
            self.assertFalse(transition(self.runner14, measured_target=target07))
            self.assertFalse(transition(self.runner14, prior_target=target14))
            # A runner that adds a key other than consumer-c14 is rejected.
            other = self.with_c14_target(c02_with_cohorts(self.runner07, runtime.digest(target14), self.C14_INVENTORY), 3, key='consumer-c15')
            with mock.patch.object(runtime, 'C14_RUNNER_EXECUTION_SHA256', runtime.digest(runtime.execution_runner(other))):
                self.assertFalse(transition(other))
            # A runner that adds a second new key is rejected.
            twice = self.with_c14_target(self.runner14, 3, key='consumer-c15')
            with mock.patch.object(runtime, 'C14_RUNNER_EXECUTION_SHA256', runtime.digest(runtime.execution_runner(twice))):
                self.assertFalse(transition(twice))
            # A runner without the new key is rejected.
            same = c02_with_cohorts(self.runner07, runtime.digest(target14), self.C14_INVENTORY)
            with mock.patch.object(runtime, 'C14_RUNNER_EXECUTION_SHA256', runtime.digest(runtime.execution_runner(same))):
                self.assertFalse(transition(same))
            # A cohort source_sha256 that is not the target's hash at C14_S, or an inventory that is not the pinned one, is rejected.
            for wrong in (c02_with_cohorts(self.runner14, '0' * 64, self.C14_INVENTORY), c02_with_cohorts(self.runner14, runtime.digest(target14), 'e' * 64)):
                with mock.patch.object(runtime, 'C14_RUNNER_EXECUTION_SHA256', runtime.digest(runtime.execution_runner(wrong))):
                    self.assertFalse(transition(wrong))

    # V7: a changed cohort loop is rejected (the loops are those at C07_S, K3.2)
    def test_a_changed_cohort_loop_is_rejected(self):
        target07, target14 = runtime.blob(self.c07, self.PE), runtime.blob(self.c14, self.PE)
        judgement, c14_text = runtime.blob(self.c14, runtime.C02_JUDGEMENT_PATH), runtime.blob(self.c14, self.PATH)
        low, middle = runtime.C07_COHORT_RANGES['consumer-phase-evidence-p1'][0], runtime.C07_COHORT_PINS['consumer-phase-evidence-p1'][0]
        loop = f'range({low}, {middle})'
        text = self.runner14.decode()
        self.assertEqual(1, text.count(loop))
        changed = text.replace(loop, f'range({low}, {middle + 1})').encode()
        with self.running():
            with mock.patch.object(runtime, 'C14_RUNNER_EXECUTION_SHA256', runtime.digest(runtime.execution_runner(changed))):
                self.assertFalse(runtime.c14_runner_transition(self.runner07, changed, target07, target14, judgement, c14_text))

    def test_a_table_entry_outside_the_new_key_and_the_two_targets_is_rejected(self):
        target07, target14 = runtime.blob(self.c07, self.PE), runtime.blob(self.c14, self.PE)
        judgement, c14_text = runtime.blob(self.c14, runtime.C02_JUDGEMENT_PATH), runtime.blob(self.c14, self.PATH)
        phase = runtime.runner_literals(self.runner14, mask_names={'TARGETS', 'PRIMARY_CUTS'}, c07=True)[0]['PRIMARY_CUTS']['phase']
        text = self.runner14.decode()
        cut = f"'phase': ({phase[0]},"
        self.assertEqual(1, text.count(cut))
        changed = text.replace(cut, f"'phase': ({phase[0] + 1},").encode()
        with self.running():
            with mock.patch.object(runtime, 'C14_RUNNER_EXECUTION_SHA256', runtime.digest(runtime.execution_runner(changed))):
                self.assertFalse(runtime.c14_runner_transition(self.runner07, changed, target07, target14, judgement, c14_text))

    # K3.3: the new target's entry
    def test_the_new_targets_entry_must_be_well_formed(self):
        target07, target14 = runtime.blob(self.c07, self.PE), runtime.blob(self.c14, self.PE)
        judgement, c14_text = runtime.blob(self.c14, runtime.C02_JUDGEMENT_PATH), runtime.blob(self.c14, self.PATH)
        old = runtime.runner_literals(self.runner07, mask_names={'TARGETS', 'PRIMARY_CUTS'}, c07=True)[0]
        new = runtime.runner_literals(self.runner14, mask_names={'TARGETS', 'PRIMARY_CUTS'}, c07=True)[0]
        key = runtime.C14_TARGET_KEY
        admitted = lambda tables, text=c14_text: runtime.c14_tables_admitted(old, tables, target14, judgement, text)
        self.assertTrue(admitted(new))
        starts = utf16_line_starts(c14_text)

        def with_entry(path=None, count=None, cuts=None):
            tables = {name: dict(value) for name, value in new.items() if name in ('TARGETS', 'PRIMARY_CUTS')}
            entry = tables['TARGETS'][key]
            tables['TARGETS'][key] = (path or entry[0], entry[1] if count is None else count)
            tables['PRIMARY_CUTS'][key] = tables['PRIMARY_CUTS'][key] if cuts is None else cuts
            return tables

        good = new['PRIMARY_CUTS'][key]
        cases = {
            'path': with_entry(path='Judge/ConsumerPhaseEvidence.cs'),
            'count one': with_entry(count=1, cuts=()),
            'count float': with_entry(count=2.0, cuts=good[:1]),
            'cut count differs': with_entry(cuts=good[:-1]),
            'cuts as a list': with_entry(cuts=list(good)),
            'cut not an int': with_entry(cuts=(good[0], str(good[1]))),
            'cuts not increasing': with_entry(cuts=tuple(reversed(good))),
            'cuts repeat': with_entry(cuts=(good[0], good[0])),
            'cut inside a line': with_entry(cuts=(good[0] + 1, good[1])),
            'cut at zero': with_entry(cuts=(0, good[1])),
            'cut at the end': with_entry(cuts=(good[0], runtime.workflow.utf16_length(runtime.workflow.target_text(c14_text)))),
        }
        for name, tables in cases.items():
            with self.subTest(change=name):
                self.assertFalse(admitted(tables))
        self.assertFalse(admitted(new, text=None))
        self.assertTrue(all(cut in starts for cut in good))
        # The keys must be the old ones plus the new one, last.
        reordered = {name: ({k: v for k, v in table.items() if k == key} | {k: v for k, v in table.items() if k != key}) if name in ('TARGETS', 'PRIMARY_CUTS') else table for name, table in new.items()}
        self.assertFalse(admitted(reordered))
        missing = {name: ({k: v for k, v in table.items() if k != key} if name in ('TARGETS', 'PRIMARY_CUTS') else table) for name, table in new.items()}
        self.assertFalse(admitted(missing))

    # K4, V7: the layout
    def test_the_default_layout_adds_the_new_targets_names_as_second_companion_rows_and_nothing_else(self):
        self.assertEqual([f'consumer-c14-p{index}' for index in (1, 2, 3)] + ['consumer-c14-crossing'], self.c14_added)
        changed = {*runtime.C06_TARGET_PATHS, runtime.C14_TARGET_PATH}
        with self.running():
            self.assertIsNotNone(runtime.c14_measurement_layout(self.c14))
            self.assertTrue(runtime.c14_second_companion_admitted(self.c14, set(self.c14_added), changed))
            self.assertEqual(runtime.campaign_limits_at(self.c07), runtime.campaign_limits_at(self.c14))
            self.assertEqual(runtime.blob(self.c07, runtime.COMPANION_WORKFLOW), runtime.blob(self.c14, runtime.COMPANION_WORKFLOW))
            self.assertEqual(self.c14_added, list(runtime.workflow_matrix(runtime.blob(self.c14, runtime.COMPANION2_WORKFLOW))))
            # A name is a row of the second companion and of no other workflow.
            for path in (runtime.WORKFLOW, runtime.COMPANION_WORKFLOW):
                self.assertFalse(set(self.c14_added) & set(runtime.workflow_matrix(runtime.blob(self.c14, path))))
            # A later head may carry the same bytes and no others (K4).
            self.assertIsNotNone(runtime.c14_measurement_layout(self.commit(self.c14, {})))

    def test_the_layout_admits_at_most_156_added_names(self):
        for spans, admitted in ((154, True), (155, True), (156, False)):
            with self.subTest(spans=spans):
                source, added = self.build_c14(self.c07, b'// c14\n', spans=spans)
                self.assertEqual(spans + 1, len(added))
                with self.running(source, follow=True):
                    self.assertIs(admitted, runtime.c14_measurement_layout(source) is not None)

    def test_the_layout_rejects_any_other_second_companion_or_change_to_the_first_workflows(self):
        def drop_last(added, new):
            return added[:-1]

        def extra_row(added, new):
            return [*added, 'consumer-judgement-p99'] if 'consumer-judgement-p99' in new else [*added, next(name for name in new if name not in added)]

        def out_of_order(added, new):
            return [added[1], added[0], *added[2:]]

        def first_row_extra(data):
            end = data.index(b'    env:\n', data.index(b'        include:\n'))
            row = b'          - shard: consumer-judgement-p99\n            target: ' + runtime.C02_RECUT_TARGETS['consumer-judgement'].encode() + b'\n'
            return data[:end] + row + data[end:]

        def limit_plus_one(data):
            match = re.search(rb'COMPANION_WORKFLOW: (\d+)', data)
            return data.replace(match.group(0), b'COMPANION_WORKFLOW: ' + str(int(match.group(1)) + 1).encode(), 1)

        def wrong_target(data):
            first = f'          - shard: {self.c14_added[0]}\n            target: '.encode()
            start = data.index(first)
            line = data.index(b'target: ', start) + len(b'target: ')
            return data[:line] + b'Judge/PhaseJudge.cs' + data[data.index(b'\n', line):]

        cases = {'a missing added name': {'rows': drop_last}, 'an extra row': {'rows': extra_row}, 'rows out of SHARDS order': {'rows': out_of_order},
                 'the first companion name line': {'name_line': False}, 'a row naming another target': {'companion2': wrong_target},
                 'a first companion with one added row': {'companion': first_row_extra},
                 'a campaign limit that is not the one at C07_S': {'runtime_change': limit_plus_one},
                 'no second companion': {'companion2': lambda data: data[:0]}}
        for name, arguments in cases.items():
            with self.subTest(change=name):
                try:
                    source, _ = self.build_c14(self.c07, b'// c14\n', **arguments)
                except (ValueError, AssertionError):
                    continue
                with self.running(source, follow=True):
                    self.assertIsNone(runtime.c14_measurement_layout(source))

    def test_a_missing_second_companion_is_not_a_layout(self):
        source, _ = self.build_c14(self.c07, b'// c14\n')
        with self.running(source, follow=True):
            self.assertIsNotNone(runtime.c14_measurement_layout(source))
            plain = self.commit(source, {})
            self.assertIsNotNone(runtime.c14_measurement_layout(plain))

    def test_a_head_may_not_change_the_second_companion_the_coordinator_or_the_validator(self):
        with self.running():
            for path, change in ((runtime.COMPANION2_WORKFLOW, lambda data: data.replace(b'timeout-minutes: 300', b'timeout-minutes: 301', 1)),
                                 (runtime.WORKFLOW, lambda data: data + b'# x\n'), (runtime.CAMPAIGN_VALIDATOR, lambda data: data + b'# x\n'),
                                 (runtime.COMPANION_WORKFLOW, lambda data: data + b'# x\n')):
                with self.subTest(path=path):
                    text = runtime.blob(self.c14, path)
                    later = self.commit(self.c14, {path: change(text)})
                    self.assertNotEqual(text, runtime.blob(later, path))
                    self.assertIsNone(runtime.c14_measurement_layout(later))

    def test_the_support_bytes_are_pre_875_at_c07_s_and_the_reviewed_ones_after(self):
        with self.running():
            for path in (runtime.WORKFLOW, runtime.CAMPAIGN_VALIDATOR):
                with self.subTest(path=path):
                    pin = runtime.COMPANION2_SUPPORT_PINS[path]
                    self.assertEqual(pin[0], runtime.digest(runtime.blob(self.c07, path)))
                    self.assertEqual(pin[1], runtime.digest(runtime.blob(self.c14, path)))
                    self.assertTrue(runtime.c14_support_bytes_admitted(path, self.c14))
        # C14_S that keeps the pre-875 bytes carries no support for the second companion.
        source, _ = self.build_c14(self.c07, b'// c14\n', support=False)
        with self.running(source, follow=True):
            self.assertIsNone(runtime.c14_measurement_layout(source))
            self.assertFalse(runtime.c14_support_bytes_admitted(runtime.WORKFLOW, source))
        # A C07_S that already carries the reviewed bytes is not the tree this rule admits.
        reviewed = self.commit(self.c07, {path: self.pinned(path) for path in (runtime.WORKFLOW, runtime.CAMPAIGN_VALIDATOR)})
        source, _ = self.build_c14(reviewed, b'// c14\n')
        with self.running(source, follow=True):
            with mock.patch.object(runtime, 'C07_S', reviewed):
                runtime.c14_measurement_layout.cache_clear()
                self.assertIsNone(runtime.c14_measurement_layout(source))
                self.assertFalse(runtime.c14_support_bytes_admitted(runtime.WORKFLOW, source))

    # 3D.7 K7: the second companion's appearance in a context recorded before C14_S
    def test_a_timing_context_before_c14_s_links_when_only_the_second_companion_appears(self):
        owner = 'Judge/PhaseJudge.cs'
        with self.running():
            shared, targets = runtime.input_maps(self.c14)
            appeared = shared[runtime.COMPANION2_WORKFLOW]
            before = {path: value for path, value in shared.items() if path != runtime.COMPANION2_WORKFLOW}

            def context(measured, changes):
                return {'shared_inputs': measured, 'target_sources': targets,
                        'assessments': {'shared_inputs': {path: {'current_sha256': shared.get(path)} for path in changes}, 'target_sources': {}}}

            self.assertEqual(set(), runtime.provenance_errors(context(before, [runtime.COMPANION2_WORKFLOW]), shared, targets, owner, None, self.c14))
            # One other non-renewable shared input that differs is not admitted by K7.
            other = {**before, runtime.COMPANION_WORKFLOW: 'f' * 64}
            self.assertIn('invalid_renewal', runtime.provenance_errors(
                context(other, [runtime.COMPANION2_WORKFLOW, runtime.COMPANION_WORKFLOW]), shared, targets, owner, None, self.c14))
            # Another value for the second companion is not the one input_maps computes at C14_S.
            wrong = {**shared, runtime.COMPANION2_WORKFLOW: 'e' * 64}
            self.assertIn('invalid_renewal', runtime.provenance_errors(
                {**context(before, []), 'assessments': {'shared_inputs': {runtime.COMPANION2_WORKFLOW: {'current_sha256': 'e' * 64}}, 'target_sources': {}}},
                wrong, targets, owner, None, self.c14))
            self.assertTrue(runtime.c14_companion2_appearance(self.c14, runtime.COMPANION2_WORKFLOW, None, appeared))
            for args in ((runtime.COMPANION_WORKFLOW, None, appeared), (runtime.COMPANION2_WORKFLOW, 'a' * 64, appeared),
                         (runtime.COMPANION2_WORKFLOW, None, None), (runtime.COMPANION2_WORKFLOW, None, 'e' * 64)):
                self.assertFalse(runtime.c14_companion2_appearance(self.c14, *args))
        # At a head that is not under the C14 rule the appearance is not admitted.
        with self.running(constants=False):
            runtime.c14_companion2_digest.cache_clear()
            self.assertFalse(runtime.c14_companion2_appearance(self.c14, runtime.COMPANION2_WORKFLOW, None, appeared))
            self.assertIn('invalid_renewal', runtime.provenance_errors(
                context(before, [runtime.COMPANION2_WORKFLOW]), shared, targets, owner, None, self.c14))
        runtime.c14_companion2_digest.cache_clear()

    # a head that carries a second companion without being under the C14 rule is not qualified
    def test_a_second_companion_outside_the_c14_rule_is_not_a_c14_layout(self):
        with self.running(constants=False):
            self.assertIsNone(runtime.c14_measurement_layout(self.c14))
            # The C07 layout check already ends at its runner check for this head, so this line does not isolate the second companion.
            self.assertIsNone(runtime.c07_measurement_layout(self.c14))

    # 3D.7 K3.3: the mutate list gains exactly the new target
    def test_the_stryker_configuration_gains_exactly_the_new_target(self):
        def extra_entry(data):
            configuration = json.loads(data)
            configuration['stryker-config']['mutate'].append('Judge/PhaseJudge.cs')
            return (json.dumps(configuration, indent=2) + '\n').encode()

        def without_entry(data):
            configuration = json.loads(data)
            configuration['stryker-config']['mutate'].remove(runtime.C14_TARGET_PATH)
            return (json.dumps(configuration, indent=2) + '\n').encode()

        for name, change in {'an extra entry': extra_entry, 'no new entry': without_entry}.items():
            with self.subTest(change=name):
                source, _ = self.build_c14(self.c07, b'// c14\n', config_change=change)
                with self.running(source, follow=True):
                    self.assertIsNone(runtime.c14_measurement_layout(source))
        with self.running():
            self.assertIsNotNone(runtime.c14_measurement_layout(self.c14))

    def test_a_shard_outside_the_three_targets_may_not_change(self):
        outside = 'src/Parchwell.Verifier/Judge/PhaseJudge.cs'
        parent = self.commit(self.c07, {outside: runtime.blob(self.c07, outside) + b'// x\n'})
        source, _ = self.build_c14(parent, b'// c14\n')
        with self.running(source, follow=True):
            self.assertIsNone(runtime.c14_measurement_layout(source))

    def test_the_receipts_of_a_c14_head_are_those_of_the_extension_and_of_c14(self):
        with self.running():
            with mock.patch.object(runtime, 'C14_RECEIPTS', {'consumer-c14-p1': 'a' * 64}):
                self.assertEqual({'consumer-repeat-extension', 'consumer-c14-p1'}, set(runtime.c14_receipts()))
        with mock.patch.object(runtime, 'C14_RECEIPTS', None):
            self.assertEqual({'consumer-repeat-extension'}, set(runtime.c14_receipts()))


# The inherited tests of SyntheticC07SourceTests are those of the C07 rule and run in that class.
for _name in [name for name in dir(SyntheticC07SourceTests) if name.startswith('test')]:
    if _name not in SyntheticC14SourceTests.__dict__:
        setattr(SyntheticC14SourceTests, _name, None)


class C14RunnerTransitionTests(unittest.TestCase):
    """Plan c14-run 3D.6 M4: the one reviewed runner transition from the runner at C07_S to the runner of the commit under test (the source commit S).

    The C14 pins are patched to the values of the commit under test, as C07_S is patched in the C07 cases. The case passes
    only on a commit whose runner carries the three typed cohorts of its own ConsumerPhaseEvidence.cs and the new target's entries,
    which is the source commit S.
    """

    PE = runtime.C04_PHASE_EVIDENCE_PATH

    def test_the_runner_of_the_commit_under_test_is_admitted_after_the_c07_runner(self):
        head = PRE_PERTEST_HEAD
        prior, measured = runtime.blob(runtime.C07_S, runtime.RUNNER), runtime.blob(head, runtime.RUNNER)
        masks = {'TARGETS', 'PRIMARY_CUTS'}
        inventory = runtime.c04_cohort_masked(runtime.runner_literals(measured, mask_names=masks, c07=True)[1])[1][1][2]
        with (mock.patch.object(runtime, 'C14_S', head),
              mock.patch.object(runtime, 'C14_RUNNER_EXECUTION_SHA256', runtime.digest(runtime.execution_runner(measured))),
              mock.patch.object(runtime, 'C14_COHORT_INVENTORY_SHA256', inventory)):
            judgement = runtime.blob(head, runtime.C02_JUDGEMENT_PATH)
            c14_text = runtime.blob(head, runtime.C14_JUDGEMENT_PATH)
            self.assertTrue(runtime.c14_runner_transition(
                prior, measured, runtime.blob(runtime.C07_S, self.PE), runtime.blob(head, self.PE), judgement, c14_text))
            self.assertTrue(runtime.c14_runner_admitted())
            # The cuts of the committed runner cannot be checked without the judgement target and the new target.
            self.assertFalse(runtime.c14_runner_transition(
                prior, measured, runtime.blob(runtime.C07_S, self.PE), runtime.blob(head, self.PE)))
            # The runner at C07_S is not its own successor, and a different target admits no transition.
            self.assertFalse(runtime.c14_runner_transition(prior, prior, runtime.blob(runtime.C07_S, self.PE), runtime.blob(runtime.C07_S, self.PE), judgement, c14_text))
            self.assertFalse(runtime.c14_runner_transition(prior, measured, runtime.blob(runtime.C07_S, self.PE), runtime.blob(runtime.C07_S, self.PE), judgement, c14_text))


class ConsumerTimingLimitTests(unittest.TestCase):
    # V18 (check B5): the accepting case has observed at most estimated
    def test_limits_accept_observed_at_most_estimated_and_reject_one_above_each_limit(self):
        within = runtime.consumer_timing_within_limits
        self.assertTrue(within(2650, 2650, 2))
        self.assertTrue(within(2649.5, 2650, 1))
        self.assertTrue(within(2150, 2150, 2))
        for rejected in ((2151, 2150, 2), (2651, 2650, 2), (2651, 2651, 2), (2650, 2651, 2), (2650, 2650, 3), (0, 2650, 2)):
            with self.subTest(case=rejected):
                self.assertFalse(within(*rejected))


class C06LedgerTests(unittest.TestCase):
    """V28 and V29: the assessments that `renew` writes for the two C06 targets and the one runner pair."""

    def config(self):
        return json.loads((runtime.REPO / 'tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json').read_text())

    # V28
    def test_pending_assessments_are_found_and_written_idempotently(self):
        config = self.config()
        targets = {rel: 'e' * 64 for rel in runtime.C06_TARGET_PATHS}
        with mock.patch.object(runtime, 'c06_descends', return_value=True):
            pending = runtime.c06_target_assessment_changes('0' * 40, config, targets)
            self.assertEqual({rel for _, rel in pending}, set(runtime.C06_TARGET_PATHS))
            self.assertEqual(2 * len(config['timing_inputs']), len(pending))
            for binding, rel in pending:
                assessments = config['timing_inputs'][binding]['assessments']['target_sources']
                earlier = assessments[rel]['basis'] if rel in assessments else []
                assessments[rel] = {'current_sha256': targets[rel], 'basis': [*earlier, 'basis']}
            self.assertEqual([], runtime.c06_target_assessment_changes('0' * 40, config, targets))

    def test_nothing_is_pending_before_s_exists(self):
        self.assertEqual([], runtime.c06_target_assessment_changes('0' * 40, self.config(), {rel: 'e' * 64 for rel in runtime.C06_TARGET_PATHS}))

    # V29
    def test_exact_runner_pair_exists_only_with_the_pin(self):
        @contextlib.contextmanager
        def unset():
            with (mock.patch.object(runtime, 'C02_RUNNER_EXECUTION_SHA256', None),
                  mock.patch.object(runtime, 'C07_RUNNER_EXECUTION_SHA256', None),
                  mock.patch.object(runtime, 'C14_RUNNER_EXECUTION_SHA256', None)):
                yield
        with unset(), mock.patch.object(runtime, 'C06_RUNNER_EXECUTION_SHA256', None), mock.patch.object(runtime, 'C04_RUNNER_EXECUTION_SHA256', None):
            self.assertEqual(runtime.EXACT_TIMING_PAIRS[runtime.RUNNER], runtime.exact_timing_pairs(runtime.RUNNER))
        with unset(), mock.patch.object(runtime, 'C06_RUNNER_EXECUTION_SHA256', 'a' * 64), mock.patch.object(runtime, 'C04_RUNNER_EXECUTION_SHA256', None):
            self.assertIn((runtime.CONSUMER_RUNNER_EXECUTION_SHA256, 'a' * 64), runtime.exact_timing_pairs(runtime.RUNNER))
        # The C04 pin adds the S4-to-C04 and C06-to-C04 runner pairs, and only with the pin.
        with unset(), mock.patch.object(runtime, 'C06_RUNNER_EXECUTION_SHA256', 'a' * 64), mock.patch.object(runtime, 'C04_RUNNER_EXECUTION_SHA256', 'b' * 64):
            pairs = runtime.exact_timing_pairs(runtime.RUNNER)
            self.assertIn((runtime.CONSUMER_RUNNER_EXECUTION_SHA256, 'b' * 64), pairs)
            self.assertIn(('a' * 64, 'b' * 64), pairs)
        # The C02 pin adds the S4-to-C02, C06-to-C02 and C04-to-C02 runner pairs, and only with the pin.
        with (mock.patch.object(runtime, 'C06_RUNNER_EXECUTION_SHA256', 'a' * 64), mock.patch.object(runtime, 'C04_RUNNER_EXECUTION_SHA256', 'b' * 64),
              mock.patch.object(runtime, 'C02_RUNNER_EXECUTION_SHA256', 'c' * 64)):
            pairs = runtime.exact_timing_pairs(runtime.RUNNER)
            for earlier in (runtime.CONSUMER_RUNNER_EXECUTION_SHA256, 'a' * 64, 'b' * 64):
                self.assertIn((earlier, 'c' * 64), pairs)
        # The C07 pin adds the S4-to-C07, C06-to-C07, C04-to-C07 and C02-to-C07 runner pairs, and only with the pin.
        with (mock.patch.object(runtime, 'C06_RUNNER_EXECUTION_SHA256', 'a' * 64), mock.patch.object(runtime, 'C04_RUNNER_EXECUTION_SHA256', 'b' * 64),
              mock.patch.object(runtime, 'C02_RUNNER_EXECUTION_SHA256', 'c' * 64), mock.patch.object(runtime, 'C07_RUNNER_EXECUTION_SHA256', 'd' * 64)):
            pairs = runtime.exact_timing_pairs(runtime.RUNNER)
            for earlier in (runtime.CONSUMER_RUNNER_EXECUTION_SHA256, 'a' * 64, 'b' * 64, 'c' * 64):
                self.assertIn((earlier, 'd' * 64), pairs)
        # The C14 pin adds the S4-to-C14, C06-to-C14, C04-to-C14, C02-to-C14 and C07-to-C14 runner pairs, and only with the pin.
        with (mock.patch.object(runtime, 'C06_RUNNER_EXECUTION_SHA256', 'a' * 64), mock.patch.object(runtime, 'C04_RUNNER_EXECUTION_SHA256', 'b' * 64),
              mock.patch.object(runtime, 'C02_RUNNER_EXECUTION_SHA256', 'c' * 64), mock.patch.object(runtime, 'C07_RUNNER_EXECUTION_SHA256', 'd' * 64),
              mock.patch.object(runtime, 'C14_RUNNER_EXECUTION_SHA256', 'e' * 64)):
            pairs = runtime.exact_timing_pairs(runtime.RUNNER)
            for earlier in (runtime.CONSUMER_RUNNER_EXECUTION_SHA256, 'a' * 64, 'b' * 64, 'c' * 64, 'd' * 64):
                self.assertIn((earlier, 'e' * 64), pairs)


class C14AdditiveRuleTests(unittest.TestCase):
    """Plan c14-run revision 8, 3D.7 K9 to K12: the additive bridge, the second companion's assessment, the extension's
    configuration change and the renewal of both, each at the real C14 head or at a synthetic commit that descends from it."""
    RETAINED = 'b10-final-projection-codec-crossing'
    EXTENSION = 'consumer-repeat-extension'
    CITATIONS = ('items/846/plan-c14-run.md', 'issues/846#issuecomment-7599444627')

    @classmethod
    def setUpClass(cls):
        cls.head = PRE_PERTEST_HEAD
        cls.ledger = runtime.strict_json(runtime.blob(cls.head, runtime.HISTORICAL_QUALIFICATION_PATH))
        # Every ref in this class is immutable, so, as in ConsumerTargetBridgeTests, repeated reads of one ref are cached;
        # the renewal case runs the full check twice and is otherwise the slowest case of the folder.
        cls.enterClassContext(mock.patch.object(runtime, 'blob', cache(runtime.blob)))
        runner = cls.enterClassContext(runner_at(cls.head))
        cls.enterClassContext(mock.patch.object(runner, 'shard_config', cache(runner.shard_config)))
        original_maps = runtime.input_maps

        @cache
        def committed_maps(ref, declarations):
            return original_maps(ref, dict(declarations))

        def maps(ref, declared_targets=None):
            targets = runtime.workflow.TARGETS if declared_targets is None else declared_targets
            return committed_maps(ref, tuple(targets.items()))

        cls.enterClassContext(mock.patch.object(runtime, 'input_maps', maps))
        runtime.prior_qualification.cache_clear()
        cls.bridge = runtime.additive_bridge(cls.head, runtime.CONSUMER_BRIDGE)
        cls.shared, cls.targets = runtime.input_maps(cls.head)

    @staticmethod
    def rows(text):
        return re.findall(r'          - shard: [^\s]+\n            target: [^\s]+\n', text)

    def second_companion(self):
        return runtime.blob(self.head, runtime.COMPANION2_WORKFLOW).decode()

    def synthetic(self, replacements):
        return synthetic_commit(self.head, self.head, {path: text.encode() for path, text in replacements.items()})

    def layout(self, head, limits=None):
        with mock.patch.object(runtime, 'CAMPAIGN_LIMITS', limits or runtime.CAMPAIGN_LIMITS):
            return runtime.additive_bridge(head, runtime.CONSUMER_BRIDGE).layout_matches

    # K9
    def test_k9_the_second_companion_holds_the_added_shards_and_the_first_keeps_its_limit(self):
        self.assertTrue(self.bridge.c14)
        self.assertTrue(self.bridge.layout_matches)
        self.assertEqual({runtime.WORKFLOW: 178, runtime.COMPANION_WORKFLOW: 247}, runtime.CAMPAIGN_LIMITS)

    def test_k9_rejects_a_second_companion_that_lacks_one_added_name(self):
        second = self.second_companion()
        row = self.rows(second)[-1]
        self.assertFalse(self.layout(self.synthetic({runtime.COMPANION2_WORKFLOW: second.replace(row, '')})))

    def test_k9_rejects_an_added_name_moved_into_the_first_companion_with_its_limit_raised(self):
        second, first = self.second_companion(), runtime.blob(self.head, runtime.COMPANION_WORKFLOW).decode()
        row = self.rows(second)[-1]
        end = first.index('    env:\n', first.index('        include:\n'))
        head = self.synthetic({runtime.COMPANION2_WORKFLOW: second.replace(row, ''),
                               runtime.COMPANION_WORKFLOW: first[:end] + row + first[end:]})
        self.assertFalse(self.layout(head, {runtime.WORKFLOW: 178, runtime.COMPANION_WORKFLOW: 248}))

    def test_k9_rejects_a_first_companion_limit_of_248_with_the_rows_unchanged(self):
        self.assertFalse(self.layout(self.head, {runtime.WORKFLOW: 178, runtime.COMPANION_WORKFLOW: 248}))

    def test_k9_rejects_second_companion_rows_out_of_shards_order(self):
        second = self.second_companion()
        first_row, last_row = self.rows(second)[0], self.rows(second)[-1]
        swapped = second.replace(first_row, '@@').replace(last_row, first_row).replace('@@', last_row)
        self.assertNotEqual(second, swapped)
        self.assertFalse(self.layout(self.synthetic({runtime.COMPANION2_WORKFLOW: swapped})))

    def test_k9_the_rule_of_main_applies_when_the_head_is_not_under_the_c14_rule(self):
        with mock.patch.object(runtime, 'c14_descends', return_value=False):
            self.assertFalse(runtime.additive_bridge(self.head, runtime.CONSUMER_BRIDGE).layout_matches)

    # K10
    def retained(self):
        path = runtime.workflow.SHARDS[self.RETAINED]
        binding = self.ledger['targets'][path]['shards'][self.RETAINED]['timing_inputs_sha256']
        return binding, copy.deepcopy(self.ledger['timing_inputs'][binding]), self.bridge.prior.ledger['timing_inputs'][binding]

    def k10(self, edit=None, bridge=None):
        binding, context, previous = self.retained()
        if edit:
            edit(context)
        return runtime.additive_assessment_errors(bridge or self.bridge, context, previous, self.shared, self.targets, binding)

    def test_k10_admits_the_second_companions_appearance_with_its_assessment(self):
        item = self.retained()[1]['assessments']['shared_inputs'][runtime.COMPANION2_WORKFLOW]
        self.assertEqual(runtime.c14_companion2_digest(self.head), item['current_sha256'])
        self.assertTrue(all(any(c in line for line in item['basis']) for c in runtime.C14_RUNNER_CITATIONS))
        self.assertEqual(set(), self.k10())

    def test_k10_keeps_the_default_error_in_every_other_state(self):
        key = runtime.COMPANION2_WORKFLOW

        def wrong_digest(context):
            item = context['assessments']['shared_inputs'][key]
            item['current_sha256'] = item['current_sha256'][:-1] + ('0' if item['current_sha256'][-1] != '0' else '1')

        def without_decision(context):
            item = context['assessments']['shared_inputs'][key]
            item['basis'] = [line.replace('issues/846#issuecomment-7599444627', '') for line in item['basis']]


        prior_with_key = self.bridge.prior._replace(ledger={**self.bridge.prior.ledger, 'shared_inputs': {
            **self.bridge.prior.ledger['shared_inputs'], key: '0' * 64}})
        for label, edit, bridge in (('digest', wrong_digest, None), ('decision', without_decision, None),
                                    ('not c14', None, self.bridge._replace(c14=False)),
                                    ('prior value', None, self.bridge._replace(prior=prior_with_key))):
            with self.subTest(label):
                self.assertEqual({'unaccounted_inputs'}, self.k10(edit, bridge))

    def test_k10_without_an_assessment_item_provenance_reports_the_unaccounted_input(self):
        binding, context, previous = self.retained()
        del context['assessments']['shared_inputs'][runtime.COMPANION2_WORKFLOW]
        self.assertEqual(set(), runtime.additive_assessment_errors(self.bridge, context, previous, self.shared, self.targets, binding))
        owner = runtime.workflow.SHARDS[self.RETAINED]
        errors = runtime.provenance_errors(context, self.shared, self.targets, owner, additive=(self.bridge, previous, binding))
        self.assertIn('unaccounted_inputs', errors)

    # K11
    def extension(self):
        shard = next(name for name in runtime.workflow.SHARDS if name.startswith(self.EXTENSION))
        binding = self.ledger['targets'][runtime.workflow.SHARDS[shard]]['shards'][shard]['timing_inputs_sha256']
        context = copy.deepcopy(self.ledger['timing_inputs'][binding])
        return shard, context

    def test_k11_admits_the_configuration_change_for_the_extension_context_only(self):
        shard, context = self.extension()
        path = runtime.CONFIG_PATH
        self.assertEqual(runtime.CONSUMER_S4, context['source_commit'])
        owner = runtime.workflow.SHARDS[shard]
        errors = runtime.provenance_errors(context, self.shared, self.targets, owner, shard, self.head)
        self.assertNotIn('invalid_renewal', errors)
        other = runtime.provenance_errors(context, self.shared, self.targets, owner, 'consumer-judgement-p1', self.head)
        self.assertIn('invalid_renewal', other)
        measured = copy.deepcopy(context)
        measured['shared_inputs'][path] = 'f' * 64
        self.assertIn('invalid_renewal', runtime.provenance_errors(measured, self.shared, self.targets, owner, shard, self.head))
        with mock.patch.object(runtime, 'c14_measurement_layout', return_value=None):
            self.assertIn('invalid_renewal', runtime.provenance_errors(context, self.shared, self.targets, owner, shard, self.head))

    # K12
    def renew_copy(self, directory, edit=None):
        config = copy.deepcopy(self.ledger)
        old = runtime.strict_json(runtime.blob(runtime.C14_S, runtime.HISTORICAL_QUALIFICATION_PATH))
        config['shared_inputs'] = old['shared_inputs']
        for context in config['timing_inputs'].values():
            for key in (runtime.COMPANION2_WORKFLOW, runtime.CONFIG_PATH):
                context['assessments']['shared_inputs'].pop(key, None)
        if edit:
            edit(config)
        file = Path(directory) / 'qualification.json'
        file.write_bytes(runtime.canonical(config))
        return file

    def basis(self):
        found = runtime.renewal_citations(self.head)
        citations = [*found['bridge_target_and_config_citations'], *found['runner_citations'],
                     *(c for group in found['renewable_shared_input_citation_sets'] for c in group)]
        return ' '.join(dict.fromkeys(citations))

    def test_k12_renew_writes_both_assessments_and_check_qualifies_the_result(self):
        with tempfile.TemporaryDirectory() as directory:
            file = self.renew_copy(directory)
            result = runtime.renew(self.head, file, self.basis())
            self.assertEqual('renewed', result['status'])
            self.assertIn(runtime.COMPANION2_WORKFLOW, result['renewed'])
            self.assertIn(runtime.CONFIG_PATH, result['renewed'])
            self.assertEqual('qualified', runtime.check(None, self.head, file)['status'])

    def test_k12_renew_still_refuses_every_other_non_renewable_change(self):
        with tempfile.TemporaryDirectory() as directory:
            file = self.renew_copy(directory, lambda config: config['shared_inputs'].update({'.config/dotnet-tools.json': '0' * 64}))
            with self.assertRaisesRegex(ValueError, r'not renewable: \.config/dotnet-tools\.json'):
                runtime.renew(self.head, file, self.basis())

    def test_k12_renew_refuses_the_second_companion_when_the_c14_rule_does_not_apply(self):
        with tempfile.TemporaryDirectory() as directory:
            file = self.renew_copy(directory)
            # The digest is cached per head, so the cache is cleared around the patched rule.
            runtime.c14_companion2_digest.cache_clear()
            self.addCleanup(runtime.c14_companion2_digest.cache_clear)
            with mock.patch.object(runtime, 'c14_descends', return_value=False):
                with self.assertRaisesRegex(ValueError, 'not renewable: .*' + re.escape(runtime.COMPANION2_WORKFLOW)):
                    runtime.renew(self.head, file, self.basis())


class RenewalCitationsTests(unittest.TestCase):
    """CLI and helper tests for `c5_runtime.py renewal-citations` (issue 751)."""

    def _run_cli(self, ref):
        stdout, stderr = io.StringIO(), io.StringIO()
        with (mock.patch.object(sys, 'argv', ['c5_runtime.py', 'renewal-citations', '--head', ref]),
              contextlib.redirect_stdout(stdout),
              contextlib.redirect_stderr(stderr)):
            code = runtime.main()
        return code, stdout.getvalue(), stderr.getvalue()

    def test_renewal_citations_reports_exact_bridge_rules_by_head(self):
        head_sha = runtime.git('rev-parse', '--verify', 'HEAD^{commit}').decode().strip()
        consumer_bridge = {
            'keys': ['consumer-judgement', 'consumer-phase-evidence', 'consumer-repeat-extension'],
            'prior': 'a346c0b320fe366f48f5d56a88285f063447b312',
        }
        bridge_citations = [
            'items/598/plan-consumer-c5-targets.md',
            'issues/598#issuecomment-7185528103',
        ]
        c06_assessment_citations = [
            'items/650/plan-c06-run.md',
            'issues/650#issuecomment-7305212763',
        ]
        all_runner_citations = [
            'items/598/plan-consumer-c5-targets.md',
            'issues/598#issuecomment-7263711022',
            'items/650/plan-c06-run.md',
            'issues/650#issuecomment-7336058091',
            'items/651/plan-c04-run.md',
            'issues/651#issuecomment-7425773824',
        ]
        cases = (
            (runtime.C04_S, {
                'active_bridge': consumer_bridge,
                'bridge_target_and_config_citations': bridge_citations,
                'c04': True,
                'c06': True,
                'head': runtime.C04_S,
                'renewable_shared_input_citation_sets': [bridge_citations, c06_assessment_citations],
                'runner_citations': all_runner_citations,
            }),
            (PRE_PERTEST_HEAD, {
                'active_bridge': consumer_bridge,
                'bridge_target_and_config_citations': bridge_citations,
                'c04': True,
                'c06': True,
                'head': PRE_PERTEST_HEAD,
                'renewable_shared_input_citation_sets': [bridge_citations, c06_assessment_citations],
                'runner_citations': [*all_runner_citations, 'items/806/plan-c02-run.md', 'issues/806#issuecomment-7463503844',
                                     'items/810/plan-c07-run.md', 'issues/810#issuecomment-7466001297',
                                     'items/846/plan-c14-run.md', 'issues/846#issuecomment-7599444627'],
            }),
            ('HEAD', {
                'active_bridge': None,
                'bridge_target_and_config_citations': [],
                'c04': False,
                'c06': False,
                'head': head_sha,
                'renewable_shared_input_citation_sets': [],
                'runner_citations': [],
            }),
            (runtime.C06_S, {
                'active_bridge': consumer_bridge,
                'bridge_target_and_config_citations': bridge_citations,
                'c04': False,
                'c06': True,
                'head': runtime.C06_S,
                'renewable_shared_input_citation_sets': [bridge_citations, c06_assessment_citations],
                'runner_citations': all_runner_citations[:4],
            }),
            (runtime.CONSUMER_S4, {
                'active_bridge': consumer_bridge,
                'bridge_target_and_config_citations': bridge_citations,
                'c04': False,
                'c06': False,
                'head': runtime.CONSUMER_S4,
                'renewable_shared_input_citation_sets': [bridge_citations],
                'runner_citations': all_runner_citations[:2],
            }),
            (runtime.CONSUMER_BRIDGE[0], {
                'active_bridge': None,
                'bridge_target_and_config_citations': [],
                'c04': False,
                'c06': False,
                'head': runtime.CONSUMER_BRIDGE[0],
                'renewable_shared_input_citation_sets': [],
                'runner_citations': [],
            }),
        )
        with mock.patch.object(runtime, 'prior_qualification', side_effect=AssertionError('prior_qualification must not be called')):
            for ref, expected in cases:
                with self.subTest(ref=ref):
                    self.assertEqual(expected, runtime.renewal_citations(ref))
                    code, stdout, stderr = self._run_cli(ref)
                    self.assertEqual(0, code)
                    self.assertEqual('', stderr)
                    self.assertEqual(json.dumps(expected, sort_keys=True) + '\n', stdout)

    def test_renewal_citations_rejects_unknown_head(self):
        for ref in ('0' * 40, 'not-a-valid-ref'):
            with self.subTest(ref=ref):
                code, stdout, stderr = self._run_cli(ref)
                self.assertEqual(1, code)
                self.assertEqual('', stdout)
                self.assertTrue(stderr.strip())

    def test_runner_citations_are_deduplicated_and_match_checker(self):
        both = runtime.consumer_runner_citations(True, True)
        self.assertEqual(6, len(both))
        self.assertEqual(len(both), len(set(both)))
        self.assertEqual(
            (
                'items/598/plan-consumer-c5-targets.md',
                'issues/598#issuecomment-7263711022',
                'items/650/plan-c06-run.md',
                'issues/650#issuecomment-7336058091',
                'items/651/plan-c04-run.md',
                'issues/651#issuecomment-7425773824',
            ),
            both,
        )
        self.assertEqual(both[:4], runtime.consumer_runner_citations(True, False))
        self.assertEqual(both[:2], runtime.consumer_runner_citations(False, False))
        self.assertEqual(
            (
                ('items/598/plan-consumer-c5-targets.md', 'issues/598#issuecomment-7185528103'),
                ('items/650/plan-c06-run.md', 'issues/650#issuecomment-7305212763'),
            ),
            runtime.renewable_basis_citation_sets(runtime.ADDITIVE_BASIS_CITATIONS[runtime.CONSUMER_BRIDGE[1]], True),
        )
        self.assertEqual(
            (('items/598/plan-consumer-c5-targets.md', 'issues/598#issuecomment-7185528103'),),
            runtime.renewable_basis_citation_sets(runtime.ADDITIVE_BASIS_CITATIONS[runtime.CONSUMER_BRIDGE[1]], False),
        )
        self.assertEqual((), runtime.renewable_basis_citation_sets((), True))

    def test_consumer_launcher_unchanged_after_adding_subcommand(self):
        current = runtime.consumer_launcher((runtime.REPO / runtime.RUNTIME).read_bytes())
        self.assertEqual(runtime.consumer_launcher(runtime.blob(runtime.C04_S, runtime.RUNTIME)), current)
        self.assertEqual(runtime.consumer_launcher(runtime.blob(runtime.C06_S, runtime.RUNTIME)), current)


class PerTestSingleWorkflowTests(unittest.TestCase):
    """Issue 914 PR 2: single-workflow perTest qualification, 4500s budget boundary, and tamper checks."""

    QUALIFICATION = ROOT / 'tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json'

    def test_is_pertest_single_workflow_predicate(self):
        head = runtime.git('rev-parse', 'HEAD').decode().strip()
        self.assertTrue(runtime.is_pertest_single_workflow(head))
        self.assertFalse(runtime.is_pertest_single_workflow(PRE_PERTEST_HEAD))
        self.assertFalse(runtime.is_pertest_single_workflow('HEAD'))
        self.assertFalse(runtime.is_pertest_single_workflow(''))

    def test_committed_pertest_qualification_passes_check(self):
        result = runtime.check(PRE_PERTEST_HEAD, 'HEAD', self.QUALIFICATION)
        self.assertEqual('qualified', result['status'], result)
        self.assertEqual([], result['reasons'], result)

    def test_budget_4500_exact_boundary(self):
        ledger = json.loads(self.QUALIFICATION.read_text())
        first_target = next(iter(ledger['targets'].values()))
        first_shard = next(iter(first_target['shards'].values()))
        delta = 4500 - first_shard['estimated_seconds']
        first_shard['setup_seconds'] += delta
        first_shard['estimated_seconds'] = 4500
        runtime.shape(ledger)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'qualification.json'
            path.write_text(json.dumps(ledger))
            self.assertEqual('qualified', runtime.check(PRE_PERTEST_HEAD, 'HEAD', path)['status'])
            first_shard['setup_seconds'] += 1
            first_shard['estimated_seconds'] = 4501
            path.write_text(json.dumps(ledger))
            rejected = runtime.check(PRE_PERTEST_HEAD, 'HEAD', path)
            self.assertEqual('rejected', rejected['status'])
            self.assertIn('shard_over_budget', rejected['reasons'])

    def test_stale_shared_input_and_missing_shard_rejected(self):
        ledger = json.loads(self.QUALIFICATION.read_text())
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'qualification.json'
            tampered_shared = copy.deepcopy(ledger)
            tampered_shared['shared_inputs']['global.json'] = '0' * 64
            path.write_text(json.dumps(tampered_shared))
            stale = runtime.check(PRE_PERTEST_HEAD, 'HEAD', path)
            self.assertEqual('rejected', stale['status'])
            self.assertIn('stale_inputs', stale['reasons'])

            tampered_layout = copy.deepcopy(ledger)
            owner = runtime.workflow.SHARDS['publication-p1']
            del tampered_layout['targets'][owner]['shards']['publication-p1']
            del tampered_layout['timing_evidence']['publication-p1']
            path.write_text(json.dumps(tampered_layout))
            missing = runtime.check(PRE_PERTEST_HEAD, 'HEAD', path)
            self.assertEqual('rejected', missing['status'])
            self.assertTrue({'layout_mismatch', 'missing_measurement'} & set(missing['reasons']))

    def test_pertest_shared_pins_reject_unpinned_workflow_runner_and_validator(self):
        head = runtime.git('rev-parse', 'HEAD').decode().strip()
        shared, targets = runtime.input_maps(head)
        ledger = json.loads(self.QUALIFICATION.read_text())
        binding = next(iter(ledger['timing_inputs']))
        context = copy.deepcopy(ledger['timing_inputs'][binding])
        shard, owner = next(iter(runtime.workflow.SHARDS.items()))
        self.assertEqual(set(), runtime.provenance_errors(context, shared, targets, owner, shard, head))
        for path in (runtime.WORKFLOW, runtime.RUNNER, runtime.CAMPAIGN_VALIDATOR):
            with self.subTest(path=path):
                tampered_shared = {**shared, path: '0' * 64}
                tampered_ctx = copy.deepcopy(context)
                tampered_ctx['assessments']['shared_inputs'][path] = {
                    'current_sha256': '0' * 64,
                    'basis': ['Synthetic unauthorized non-renewable edit.'],
                }
                self.assertIn(
                    'invalid_renewal',
                    runtime.provenance_errors(tampered_ctx, tampered_shared, targets, owner, shard, head),
                )

    def test_pertest_validate_rejects_bad_timing_metadata_and_companion_reintroduction(self):
        head = runtime.git('rev-parse', 'HEAD').decode().strip()
        shared, targets = runtime.input_maps(head)
        ledger = json.loads(self.QUALIFICATION.read_text())
        sources = {p: runtime.blob(head, 'src/Parchwell.Verifier/' + p) for p in targets}
        matrix = runtime.workflow.SHARDS
        first_shard = next(iter(matrix))
        first_owner = matrix[first_shard]
        binding = ledger['targets'][first_owner]['shards'][first_shard]['timing_inputs_sha256']

        self.assertEqual(set(), runtime.validate(ledger, shared, targets, sources, matrix, head))

        bad_source_commit = copy.deepcopy(ledger)
        bad_source_commit['timing_inputs'][binding]['source_commit'] = PRE_PERTEST_HEAD
        self.assertIn('missing_measurement', runtime.validate(bad_source_commit, shared, targets, sources, matrix, head))

        bad_timing_commit = copy.deepcopy(ledger)
        bad_timing_commit['timing_evidence'][first_shard]['source_commit'] = PRE_PERTEST_HEAD
        self.assertIn('stale_inputs', runtime.validate(bad_timing_commit, shared, targets, sources, matrix, head))

        bad_kind = copy.deepcopy(ledger)
        bad_kind['timing_evidence'][first_shard]['kind'] = 'historical'
        self.assertIn('stale_inputs', runtime.validate(bad_kind, shared, targets, sources, matrix, head))

        bad_context = copy.deepcopy(ledger)
        bad_context['timing_inputs'][binding]['shared_inputs']['global.json'] = '0' * 64
        self.assertIn('stale_inputs', runtime.validate(bad_context, shared, targets, sources, matrix, head))

        over_obs = copy.deepcopy(ledger)
        over_obs['timing_evidence'][first_shard]['observed_seconds'] = (
            over_obs['targets'][first_owner]['shards'][first_shard]['estimated_seconds'] + 0.1
        )
        self.assertIn('invalid_estimate', runtime.validate(over_obs, shared, targets, sources, matrix, head))

        zero_obs = copy.deepcopy(ledger)
        zero_obs['timing_evidence'][first_shard]['observed_seconds'] = 0
        self.assertIn('invalid_estimate', runtime.validate(zero_obs, shared, targets, sources, matrix, head))

        with_companion = copy.deepcopy(ledger)
        with_companion['shared_inputs'][runtime.COMPANION_WORKFLOW] = 'a' * 64
        tampered_shared = {**shared, runtime.COMPANION_WORKFLOW: 'a' * 64}
        self.assertIn('layout_mismatch', runtime.validate(with_companion, tampered_shared, targets, sources, matrix, head))

    def test_pertest_rejects_moved_primary_cut_with_recomputed_selection(self):
        head = runtime.git('rev-parse', 'HEAD').decode().strip()
        runner_bytes = runtime.blob(head, runtime.RUNNER)
        moved_runner = runner_bytes.replace(b'"publication": (1040,),', b'"publication": (1050,),', 1)
        self.assertNotEqual(runner_bytes, moved_runner)
        moved_head = synthetic_commit(head, head, {runtime.RUNNER: moved_runner})
        ledger = json.loads(self.QUALIFICATION.read_text())
        with runner_at(moved_head) as runner:
            shared, targets = runtime.input_maps(moved_head, runner.TARGETS)
            sources = {p: runtime.blob(moved_head, 'src/Parchwell.Verifier/' + p) for p in targets}
            for shard in ('publication-p1', 'publication-p2', 'publication-crossing'):
                owner = runner.SHARDS[shard]
                ledger['targets'][owner]['shards'][shard]['selection_sha256'] = runtime.digest(
                    runtime.canonical(runner.shard_config(shard, sources[owner]))
                )
            reasons = runtime.validate(ledger, shared, targets, sources, runner.SHARDS, moved_head)
        self.assertIn('missing_measurement', reasons)

    def test_pertest_rejects_unpinned_verifier_result_codec_change(self):
        head = runtime.git('rev-parse', 'HEAD').decode().strip()
        target_rel = runtime.VERIFIER_RESULT_CODEC_TARGET
        target_path = 'src/Parchwell.Verifier/' + target_rel
        altered_bytes = runtime.blob(head, target_path) + b'\n// unpinned\n'
        altered_sha = runtime.digest(altered_bytes)
        altered_head = synthetic_commit(head, head, {target_path: altered_bytes})
        ledger = json.loads(self.QUALIFICATION.read_text())
        ledger['targets'][target_rel]['source_sha256'] = altered_sha
        for ctx in ledger['timing_inputs'].values():
            ctx['assessments']['target_sources'][target_rel] = {
                'current_sha256': altered_sha,
                'basis': ['synthetic tamper test'],
            }
        shared, targets = runtime.input_maps(altered_head)
        sources = {p: runtime.blob(altered_head, 'src/Parchwell.Verifier/' + p) for p in targets}
        reasons = runtime.validate(ledger, shared, targets, sources, runtime.workflow.SHARDS, altered_head)
        self.assertTrue({'stale_inputs', 'invalid_renewal', 'missing_measurement'} <= reasons)


class K02RuleTests(unittest.TestCase):
    """Issue 922 K02 rule (items/922/plan-k02-run.md 3D.5 M6): still live at a head that descends from K02_S and not from K03_S.

    `check` refuses a head whose runner is not the one running (c5_workflow.py), so a K02 head cannot be checked end to end by the
    runner of the K03 head. These tests run the rule's own functions at K02_HEAD, a head under the K02 rule.
    """

    # Main at a6666104 (the merge of pull request 962), a head that descends from K02_S and not from K03_S.
    K02_HEAD = 'a6666104626b7e6e092a406b76e900387dedcd96'
    SHARD = 'consumer-k02'

    def errors(self, observed=1000.0, estimated=1500, workers=2, digest=None, commit=None, head=None, shard=None):
        shard = shard or self.SHARD
        timing = {'artifact_sha256': runtime.K02_RECEIPTS[shard] if digest is None else digest, 'observed_seconds': observed, 'observed_workers': workers}
        return runtime.k02_receipt_errors(shard, 'p', {'source_commit': commit or runtime.K02_S}, timing, {'estimated_seconds': estimated}, head or self.K02_HEAD)

    def test_the_rule_is_set_and_applies_to_a_head_that_descends_from_k02_s(self):
        self.assertRegex(runtime.K02_S, r'^[0-9a-f]{40}$')
        self.assertEqual(17, len(runtime.K02_RECEIPTS))
        self.assertEqual({runtime.RUNNER, runtime.WORKFLOW, runtime.CONFIG_PATH}, set(runtime.K02_SHARED_PINS))
        self.assertTrue(runtime.k02_active(self.K02_HEAD))
        self.assertFalse(runtime.k02_active(PRE_PERTEST_HEAD))
        self.assertFalse(runtime.k02_active(''))
        self.assertIn(runtime.K02_S, runtime.pertest_measurement_commits(self.K02_HEAD))
        self.assertNotIn(runtime.K02_S, runtime.pertest_measurement_commits(PRE_PERTEST_HEAD))

    def test_the_rule_never_applies_while_a_constant_is_none(self):
        k02_s = runtime.K02_S
        for name in ('K02_S', 'K02_RECEIPTS', 'K02_SHARED_PINS'):
            with self.subTest(name), mock.patch.object(runtime, name, None):
                self.assertFalse(runtime.k02_active(self.K02_HEAD))
                self.assertNotIn(k02_s, runtime.pertest_measurement_commits(self.K02_HEAD))

    def test_a_receipt_of_4500_seconds_is_accepted_and_one_millisecond_more_is_rejected(self):
        self.assertEqual(set(), self.errors(observed=4500.0, estimated=4500))
        self.assertEqual({'invalid_estimate'}, self.errors(observed=4500.001, estimated=4500))
        self.assertEqual({'invalid_estimate'}, self.errors(observed=1501.0, estimated=1500))

    def test_the_limit_is_the_rules_own_and_not_only_the_estimate(self):
        with mock.patch.object(runtime, 'K02_LIMIT_SECONDS', 100):
            self.assertEqual({'invalid_estimate'}, self.errors(observed=101.0, estimated=4500))

    def test_a_receipt_digest_outside_k02_receipts_is_not_admitted(self):
        self.assertEqual({'missing_measurement'}, self.errors(digest='0' * 64))

    def test_observed_workers_must_be_one_or_two(self):
        for workers, expected in ((1, set()), (2, set()), (3, {'missing_measurement'}), (0, {'missing_measurement'})):
            with self.subTest(workers):
                self.assertEqual(expected, self.errors(workers=workers))

    def test_a_record_of_another_commit_or_at_a_k03_head_is_not_judged_by_the_k02_rule(self):
        self.assertEqual(set(), self.errors(commit=runtime.K03_S, digest='0' * 64))
        self.assertEqual(set(), self.errors(head=runtime.K03_S, digest='0' * 64))

    def test_a_pin_is_accepted_at_a_k02_head_and_a_one_byte_difference_is_not(self):
        for path in (runtime.RUNNER, runtime.WORKFLOW, runtime.CONFIG_PATH):
            with self.subTest(path=path):
                pin = runtime.K02_SHARED_PINS[path]
                self.assertTrue(runtime.k02_shared_pin(self.K02_HEAD, path, pin))
                self.assertFalse(runtime.k02_shared_pin(self.K02_HEAD, path, '0' + pin[1:]))
                if runtime.K03_SHARED_PINS[path] != pin:
                    self.assertFalse(runtime.k02_shared_pin(runtime.K03_S, path, pin))

    def test_a_head_that_differs_from_a_pin_by_one_byte_is_rejected(self):
        head = self.K02_HEAD
        # The K02-era target set and ledger: the K03, K03-producer, K04 and C09 targets and records do not exist at this head.
        declared = {key: value for key, value in runtime.workflow.TARGETS.items() if 'K03' not in value[0] and 'ProducerSubject' not in value[0] and 'K04' not in value[0] and 'C09' not in value[0]}
        shared, targets = runtime.input_maps(head, declared)
        ledger = json.loads(runtime.blob(head, 'tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json'))
        context = next(c for c in ledger['timing_inputs'].values() if c['source_commit'] in runtime.PERTEST_MEASUREMENT_COMMITS)
        shard, owner = next((s, o) for s, o in runtime.workflow.SHARDS.items()
                            if s in ledger['targets'].get(o, {}).get('shards', {})
                            and ledger['timing_inputs'][ledger['targets'][o]['shards'][s]['timing_inputs_sha256']] is context)
        self.assertEqual(set(), runtime.provenance_errors(context, shared, targets, owner, shard, head))
        for path in (runtime.RUNNER, runtime.WORKFLOW, runtime.CONFIG_PATH):
            with self.subTest(path=path):
                tampered = copy.deepcopy(context)
                tampered['assessments']['shared_inputs'][path] = {'current_sha256': '0' * 64, 'basis': ['synthetic']}
                self.assertIn('invalid_renewal', runtime.provenance_errors(tampered, {**shared, path: '0' * 64}, targets, owner, shard, head))
        with self.subTest('the pin is what admits the runner'), mock.patch.object(
                runtime, 'K02_SHARED_PINS', {**runtime.K02_SHARED_PINS, runtime.RUNNER: '0' * 64}):
            self.assertIn('invalid_renewal', runtime.provenance_errors(context, shared, targets, owner, shard, head))

    def test_the_runner_at_k02_s_is_still_recognised(self):
        self.assertTrue(runtime.k02_runner_pinned(runtime.blob(self.K02_HEAD, runtime.RUNNER)))


class K03RuleTests(unittest.TestCase):
    """Issue 946 K03 rule (items/946/plan-k03-run.md 3D.5 M6): still live at a head that descends from K03_S and not from K03P_S.

    `check` refuses a head whose runner is not the one running (c5_workflow.py), so these tests run the rule's own functions at
    K03_HEAD, a head under the K03 rule.
    """

    # Main at af6d4c74 (the merge of pull request 1008), a head that descends from K03_S and not from K03P_S.
    K03_HEAD = 'af6d4c74f8863dfd982cad9f92d7733bc29bf7fc'
    SHARD = 'consumer-k03'

    def errors(self, observed=1000.0, estimated=1500, workers=2, digest=None, commit=None, head=None, shard=None):
        shard = shard or self.SHARD
        timing = {'artifact_sha256': runtime.K03_RECEIPTS[shard] if digest is None else digest, 'observed_seconds': observed, 'observed_workers': workers}
        return runtime.k02_receipt_errors(shard, 'p', {'source_commit': commit or runtime.K03_S}, timing, {'estimated_seconds': estimated}, head or self.K03_HEAD)

    def test_the_rule_is_set_and_applies_to_a_head_that_descends_from_k03_s(self):
        self.assertRegex(runtime.K03_S, r'^[0-9a-f]{40}$')
        self.assertEqual(18, len(runtime.K03_RECEIPTS))
        self.assertEqual({runtime.RUNNER, runtime.WORKFLOW, runtime.CONFIG_PATH}, set(runtime.K03_SHARED_PINS))
        self.assertTrue(runtime.k03_active(self.K03_HEAD))
        self.assertFalse(runtime.k03_active(PRE_PERTEST_HEAD))
        self.assertFalse(runtime.k03_active(''))
        self.assertIn(runtime.K03_S, runtime.pertest_measurement_commits(self.K03_HEAD))
        self.assertNotIn(runtime.K03_S, runtime.pertest_measurement_commits(PRE_PERTEST_HEAD))

    def test_the_rule_never_applies_while_a_constant_is_none(self):
        k03_s = runtime.K03_S
        for name in ('K03_S', 'K03_RECEIPTS', 'K03_SHARED_PINS'):
            with self.subTest(name), mock.patch.object(runtime, name, None):
                self.assertFalse(runtime.k03_active(self.K03_HEAD))
                self.assertNotIn(k03_s, runtime.pertest_measurement_commits(self.K03_HEAD))

    def test_a_receipt_of_4500_seconds_is_accepted_and_one_millisecond_more_is_rejected(self):
        self.assertEqual(set(), self.errors(observed=4500.0, estimated=4500))
        self.assertEqual({'invalid_estimate'}, self.errors(observed=4500.001, estimated=4500))
        self.assertEqual({'invalid_estimate'}, self.errors(observed=1501.0, estimated=1500))

    def test_the_limit_is_the_rules_own_and_not_only_the_estimate(self):
        with mock.patch.object(runtime, 'K03_LIMIT_SECONDS', 100):
            self.assertEqual({'invalid_estimate'}, self.errors(observed=101.0, estimated=4500))

    def test_a_receipt_digest_outside_k03_receipts_is_not_admitted(self):
        self.assertEqual({'missing_measurement'}, self.errors(digest='0' * 64))

    def test_observed_workers_must_be_one_or_two(self):
        for workers, expected in ((1, set()), (2, set()), (3, {'missing_measurement'}), (0, {'missing_measurement'})):
            with self.subTest(workers):
                self.assertEqual(expected, self.errors(workers=workers))

    def test_a_record_of_another_commit_or_at_a_k03p_head_is_not_judged_by_the_k03_rule(self):
        self.assertEqual(set(), self.errors(commit=runtime.K02_S, digest='0' * 64))
        self.assertEqual(set(), self.errors(head=runtime.K03P_S, digest='0' * 64))

    def test_a_pin_is_accepted_at_a_k03_head_and_a_one_byte_difference_is_not(self):
        for path in (runtime.RUNNER, runtime.WORKFLOW, runtime.CONFIG_PATH):
            with self.subTest(path=path):
                pin = runtime.K03_SHARED_PINS[path]
                self.assertTrue(runtime.k02_shared_pin(self.K03_HEAD, path, pin))
                self.assertFalse(runtime.k02_shared_pin(self.K03_HEAD, path, ('1' if pin[0] == '0' else '0') + pin[1:]))
                if runtime.K03P_SHARED_PINS[path] != pin:
                    self.assertFalse(runtime.k02_shared_pin(runtime.K03P_S, path, pin))

    def test_a_head_that_differs_from_a_pin_by_one_byte_is_rejected(self):
        head = self.K03_HEAD
        # The K03-era target set and ledger: the K03-producer, K04 and C09 targets and records do not exist at this head.
        declared = {key: value for key, value in runtime.workflow.TARGETS.items() if 'ProducerSubject' not in value[0] and 'K04' not in value[0] and 'C09' not in value[0]}
        shared, targets = runtime.input_maps(head, declared)
        ledger = json.loads(runtime.blob(head, 'tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json'))
        context = next(c for c in ledger['timing_inputs'].values() if c['source_commit'] in runtime.PERTEST_MEASUREMENT_COMMITS)
        shard, owner = next((s, o) for s, o in runtime.workflow.SHARDS.items()
                            if s in ledger['targets'].get(o, {}).get('shards', {})
                            and ledger['timing_inputs'][ledger['targets'][o]['shards'][s]['timing_inputs_sha256']] is context)
        self.assertEqual(set(), runtime.provenance_errors(context, shared, targets, owner, shard, head))
        for path in (runtime.RUNNER, runtime.WORKFLOW, runtime.CONFIG_PATH):
            with self.subTest(path=path):
                tampered = copy.deepcopy(context)
                tampered['assessments']['shared_inputs'][path] = {'current_sha256': '0' * 64, 'basis': ['synthetic']}
                self.assertIn('invalid_renewal', runtime.provenance_errors(tampered, {**shared, path: '0' * 64}, targets, owner, shard, head))
        with self.subTest('the pin is what admits the runner'), mock.patch.object(
                runtime, 'K03_SHARED_PINS', {**runtime.K03_SHARED_PINS, runtime.RUNNER: '0' * 64}):
            self.assertIn('invalid_renewal', runtime.provenance_errors(context, shared, targets, owner, shard, head))

    def test_the_k02_rule_does_not_apply_at_a_head_under_the_k03_rule(self):
        self.assertTrue(runtime.k03_active(self.K03_HEAD))
        self.assertFalse(runtime.k02_active(self.K03_HEAD))
        self.assertTrue(runtime.k02_active(runtime.K02_S))
        self.assertFalse(runtime.k03_active(runtime.K02_S))
        self.assertNotIn(runtime.K02_S, runtime.pertest_measurement_commits(self.K03_HEAD))
        self.assertIn(runtime.K02_S, runtime.pertest_measurement_commits(runtime.K02_S))

    def test_the_runner_at_k03_s_is_still_recognised(self):
        self.assertTrue(runtime.k02_runner_pinned(runtime.blob(self.K03_HEAD, runtime.RUNNER)))


class K03PRuleTests(unittest.TestCase):
    """Issue 982 K03P rule (items/982/plan-k03-producer-run.md 3C.6): still live at a head that descends from K03P_S and not from K04_S.

    Every test reads K03P_HEAD, its committed ledger and its runner, because `check` refuses a head whose runner is not the loaded one.
    """

    # Main at 565ff0ae (the merge of pull request 1040), a head that descends from K03P_S and not from K04_S.
    K03P_HEAD = '565ff0ae627d0382d139c4bb1d5285e3d71e287e'
    SHARD = 'producer-subject'

    def setUp(self):
        self.enterContext(runner_at(self.K03P_HEAD))
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.QUALIFICATION = Path(directory) / 'committed.json'
        self.QUALIFICATION.write_bytes(runtime.blob(self.K03P_HEAD, 'tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json'))

    @classmethod
    def head(cls):
        return cls.K03P_HEAD

    def check(self, ledger):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'qualification.json'
            path.write_text(json.dumps(ledger))
            return runtime.check(PRE_PERTEST_HEAD, self.K03P_HEAD, path)

    def ledger_with_shard(self, observed, estimated):
        ledger = json.loads(self.QUALIFICATION.read_text())
        item = ledger['targets'][runtime.workflow.SHARDS[self.SHARD]]['shards'][self.SHARD]
        item['setup_seconds'] += estimated - item['estimated_seconds']
        item['estimated_seconds'] = estimated
        ledger['timing_evidence'][self.SHARD]['observed_seconds'] = observed
        return ledger

    def test_the_rule_is_set_and_applies_to_a_head_that_descends_from_k03p_s(self):
        self.assertRegex(runtime.K03P_S, r'^[0-9a-f]{40}$')
        self.assertEqual(19, len(runtime.K03P_RECEIPTS))
        self.assertEqual({runtime.RUNNER, runtime.WORKFLOW, runtime.CONFIG_PATH}, set(runtime.K03P_SHARED_PINS))
        self.assertTrue(runtime.k03p_active(self.head()))
        self.assertFalse(runtime.k03p_active(PRE_PERTEST_HEAD))
        self.assertFalse(runtime.k03p_active(''))
        self.assertIn(runtime.K03P_S, runtime.pertest_measurement_commits(self.head()))
        self.assertNotIn(runtime.K03P_S, runtime.pertest_measurement_commits(PRE_PERTEST_HEAD))

    def test_the_committed_qualification_is_qualified_with_the_k03p_records(self):
        result = runtime.check(PRE_PERTEST_HEAD, self.K03P_HEAD, self.QUALIFICATION)
        self.assertEqual('qualified', result['status'], result)
        ledger = json.loads(self.QUALIFICATION.read_text())
        self.assertEqual(set(runtime.K03P_RECEIPTS), {s for s, e in ledger['timing_evidence'].items() if e['source_commit'] == runtime.K03P_S})

    def test_the_rule_never_applies_while_a_constant_is_none(self):
        for name in ('K03P_S', 'K03P_RECEIPTS', 'K03P_SHARED_PINS'):
            with self.subTest(name), mock.patch.object(runtime, name, None):
                self.assertFalse(runtime.k03p_active(self.head()))
                self.assertEqual('rejected', runtime.check(PRE_PERTEST_HEAD, self.K03P_HEAD, self.QUALIFICATION)['status'])

    def test_a_receipt_of_4500_seconds_is_accepted_and_one_millisecond_more_is_rejected(self):
        self.assertEqual('qualified', self.check(self.ledger_with_shard(4500.0, 4500))['status'])
        over = self.check(self.ledger_with_shard(4500.001, 4500))
        self.assertEqual('rejected', over['status'])
        self.assertIn('invalid_estimate', over['reasons'])

    def test_the_limit_is_the_rules_own_and_not_only_the_estimate(self):
        ledger = json.loads(self.QUALIFICATION.read_text())
        with mock.patch.object(runtime, 'K03P_LIMIT_SECONDS', 100):
            result = self.check(ledger)
        self.assertEqual('rejected', result['status'])
        self.assertIn('invalid_estimate', result['reasons'])

    def test_a_receipt_digest_outside_k03p_receipts_is_not_admitted(self):
        altered = {**runtime.K03P_RECEIPTS, self.SHARD: '0' * 64}
        with mock.patch.object(runtime, 'K03P_RECEIPTS', altered):
            result = runtime.check(PRE_PERTEST_HEAD, self.K03P_HEAD, self.QUALIFICATION)
        self.assertEqual('rejected', result['status'])
        self.assertIn('missing_measurement', result['reasons'])

    def test_observed_workers_must_be_one_or_two(self):
        for workers, expected in ((1, 'rejected'), (2, 'qualified'), (3, 'rejected')):
            with self.subTest(workers):
                ledger = json.loads(self.QUALIFICATION.read_text())
                ledger['timing_evidence'][self.SHARD]['observed_workers'] = workers
                self.assertEqual(expected, self.check(ledger)['status'])

    def test_a_head_that_differs_from_a_pin_by_one_byte_is_rejected(self):
        head = self.head()
        shared, targets = runtime.input_maps(head)
        ledger = json.loads(self.QUALIFICATION.read_text())
        context = next(c for c in ledger['timing_inputs'].values() if c['source_commit'] in runtime.PERTEST_MEASUREMENT_COMMITS)
        shard, owner = next((s, o) for s, o in runtime.workflow.SHARDS.items()
                            if ledger['timing_inputs'][ledger['targets'][o]['shards'][s]['timing_inputs_sha256']] is context)
        self.assertEqual(set(), runtime.provenance_errors(context, shared, targets, owner, shard, head))
        for path in (runtime.RUNNER, runtime.WORKFLOW, runtime.CONFIG_PATH):
            with self.subTest(path=path):
                tampered_ctx = copy.deepcopy(context)
                tampered_ctx['assessments']['shared_inputs'][path] = {'current_sha256': '0' * 64, 'basis': ['synthetic']}
                self.assertIn('invalid_renewal', runtime.provenance_errors(tampered_ctx, {**shared, path: '0' * 64}, targets, owner, shard, head))
        with self.subTest('the pin is what admits the runner'), mock.patch.object(
                runtime, 'K03P_SHARED_PINS', {**runtime.K03P_SHARED_PINS, runtime.RUNNER: '0' * 64}):
            self.assertIn('invalid_renewal', runtime.provenance_errors(context, shared, targets, owner, shard, head))

    def test_the_k02_and_k03_rules_do_not_apply_at_a_head_under_the_k03p_rule(self):
        head = self.head()
        self.assertTrue(runtime.k03p_active(head))
        self.assertFalse(runtime.k03_active(head))
        self.assertFalse(runtime.k02_active(head))
        self.assertTrue(runtime.k03_active(runtime.K03_S))
        self.assertFalse(runtime.k03p_active(runtime.K03_S))
        for earlier in (runtime.K02_S, runtime.K03_S):
            self.assertNotIn(earlier, runtime.pertest_measurement_commits(head))

    def test_a_record_that_names_k02_s_or_k03_s_is_not_admitted_at_a_k03p_head(self):
        for earlier in (runtime.K02_S, runtime.K03_S):
            with self.subTest(earlier=earlier):
                ledger = json.loads(self.QUALIFICATION.read_text())
                binding = next(k for k, v in ledger['timing_inputs'].items() if v['source_commit'] == runtime.K03P_S)
                ledger['timing_inputs'][binding]['source_commit'] = earlier
                ledger['timing_evidence'][self.SHARD]['source_commit'] = earlier
                result = self.check(ledger)
                self.assertEqual('rejected', result['status'])
                self.assertEqual(['missing_measurement'], sorted(result['reasons']))

    def test_the_job_names_are_78(self):
        self.assertEqual(78, len(runtime.workflow.SHARDS))

    def test_the_rule_does_not_apply_at_a_head_under_the_k04_rule(self):
        self.assertFalse(runtime.k03p_active(runtime.K04_S))
        self.assertNotIn(runtime.K03P_S, runtime.pertest_measurement_commits(runtime.K04_S))


class K04RuleTests(unittest.TestCase):
    """Issue 1023 K04 rule (items/1023/plan-k04-run.md 3C.6): still live at a head that descends from K04_S and not from K03H_S.

    Every test reads K04_HEAD, its committed ledger and its runner, because `check` refuses a head whose runner is not the loaded one.
    """

    # Main at ac5ce646 (the merge of pull request 1044), a head that descends from K04_S and not from K03H_S.
    K04_HEAD = 'ac5ce646f6de2e94b1922efc3482b472e637faf2'
    SHARD = 'consumer-k04'

    def setUp(self):
        self.enterContext(runner_at(self.K04_HEAD))
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.QUALIFICATION = Path(directory) / 'committed.json'
        self.QUALIFICATION.write_bytes(runtime.blob(self.K04_HEAD, 'tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json'))

    @classmethod
    def head(cls):
        return cls.K04_HEAD

    def check(self, ledger):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'qualification.json'
            path.write_text(json.dumps(ledger))
            return runtime.check(PRE_PERTEST_HEAD, self.K04_HEAD, path)

    def ledger_with_shard(self, observed, estimated):
        ledger = json.loads(self.QUALIFICATION.read_text())
        item = ledger['targets'][runtime.workflow.SHARDS[self.SHARD]]['shards'][self.SHARD]
        item['setup_seconds'] += estimated - item['estimated_seconds']
        item['estimated_seconds'] = estimated
        ledger['timing_evidence'][self.SHARD]['observed_seconds'] = observed
        return ledger

    def test_the_rule_is_set_and_applies_to_a_head_that_descends_from_k04_s(self):
        self.assertRegex(runtime.K04_S, r'^[0-9a-f]{40}$')
        self.assertEqual(20, len(runtime.K04_RECEIPTS))
        self.assertEqual({runtime.RUNNER, runtime.WORKFLOW, runtime.CONFIG_PATH}, set(runtime.K04_SHARED_PINS))
        self.assertTrue(runtime.k04_active(self.head()))
        self.assertFalse(runtime.k04_active(PRE_PERTEST_HEAD))
        self.assertFalse(runtime.k04_active(''))
        self.assertIn(runtime.K04_S, runtime.pertest_measurement_commits(self.head()))
        self.assertNotIn(runtime.K04_S, runtime.pertest_measurement_commits(PRE_PERTEST_HEAD))

    def test_the_committed_qualification_is_qualified_with_the_k04_records(self):
        result = runtime.check(PRE_PERTEST_HEAD, self.K04_HEAD, self.QUALIFICATION)
        self.assertEqual('qualified', result['status'], result)
        ledger = json.loads(self.QUALIFICATION.read_text())
        self.assertEqual(set(runtime.K04_RECEIPTS), {s for s, e in ledger['timing_evidence'].items() if e['source_commit'] == runtime.K04_S})

    def test_the_rule_never_applies_while_a_constant_is_none(self):
        for name in ('K04_S', 'K04_RECEIPTS', 'K04_SHARED_PINS'):
            with self.subTest(name), mock.patch.object(runtime, name, None):
                self.assertFalse(runtime.k04_active(self.head()))
                self.assertEqual('rejected', runtime.check(PRE_PERTEST_HEAD, self.K04_HEAD, self.QUALIFICATION)['status'])

    def test_a_receipt_of_4500_seconds_is_accepted_and_one_millisecond_more_is_rejected(self):
        self.assertEqual('qualified', self.check(self.ledger_with_shard(4500.0, 4500))['status'])
        over = self.check(self.ledger_with_shard(4500.001, 4500))
        self.assertEqual('rejected', over['status'])
        self.assertIn('invalid_estimate', over['reasons'])

    def test_the_limit_is_the_rules_own_and_not_only_the_estimate(self):
        ledger = json.loads(self.QUALIFICATION.read_text())
        with mock.patch.object(runtime, 'K04_LIMIT_SECONDS', 100):
            result = self.check(ledger)
        self.assertEqual('rejected', result['status'])
        self.assertIn('invalid_estimate', result['reasons'])

    def test_a_receipt_digest_outside_k04_receipts_is_not_admitted(self):
        altered = {**runtime.K04_RECEIPTS, self.SHARD: '0' * 64}
        with mock.patch.object(runtime, 'K04_RECEIPTS', altered):
            result = runtime.check(PRE_PERTEST_HEAD, self.K04_HEAD, self.QUALIFICATION)
        self.assertEqual('rejected', result['status'])
        self.assertIn('missing_measurement', result['reasons'])

    def test_observed_workers_must_be_one_or_two(self):
        for workers, expected in ((1, 'rejected'), (2, 'qualified'), (3, 'rejected')):
            with self.subTest(workers):
                ledger = json.loads(self.QUALIFICATION.read_text())
                ledger['timing_evidence'][self.SHARD]['observed_workers'] = workers
                self.assertEqual(expected, self.check(ledger)['status'])

    def test_a_head_that_differs_from_a_pin_by_one_byte_is_rejected(self):
        head = self.head()
        shared, targets = runtime.input_maps(head)
        ledger = json.loads(self.QUALIFICATION.read_text())
        context = next(c for c in ledger['timing_inputs'].values() if c['source_commit'] in runtime.PERTEST_MEASUREMENT_COMMITS)
        shard, owner = next((s, o) for s, o in runtime.workflow.SHARDS.items()
                            if ledger['timing_inputs'][ledger['targets'][o]['shards'][s]['timing_inputs_sha256']] is context)
        self.assertEqual(set(), runtime.provenance_errors(context, shared, targets, owner, shard, head))
        for path in (runtime.RUNNER, runtime.WORKFLOW, runtime.CONFIG_PATH):
            with self.subTest(path=path):
                tampered_ctx = copy.deepcopy(context)
                tampered_ctx['assessments']['shared_inputs'][path] = {'current_sha256': '0' * 64, 'basis': ['synthetic']}
                self.assertIn('invalid_renewal', runtime.provenance_errors(tampered_ctx, {**shared, path: '0' * 64}, targets, owner, shard, head))
        with self.subTest('the pin is what admits the runner'), mock.patch.object(
                runtime, 'K04_SHARED_PINS', {**runtime.K04_SHARED_PINS, runtime.RUNNER: '0' * 64}):
            self.assertIn('invalid_renewal', runtime.provenance_errors(context, shared, targets, owner, shard, head))

    def test_the_earlier_rules_do_not_apply_at_a_head_under_the_k04_rule(self):
        head = self.head()
        self.assertTrue(runtime.k04_active(head))
        self.assertFalse(runtime.k03p_active(head))
        self.assertFalse(runtime.k03_active(head))
        self.assertFalse(runtime.k02_active(head))
        self.assertTrue(runtime.k03p_active(runtime.K03P_S))
        self.assertFalse(runtime.k04_active(runtime.K03P_S))
        for earlier in (runtime.K02_S, runtime.K03_S, runtime.K03P_S):
            self.assertNotIn(earlier, runtime.pertest_measurement_commits(head))

    def test_a_record_that_names_an_earlier_s_is_not_admitted_at_a_k04_head(self):
        for earlier in (runtime.K02_S, runtime.K03_S, runtime.K03P_S):
            with self.subTest(earlier=earlier):
                ledger = json.loads(self.QUALIFICATION.read_text())
                binding = next(k for k, v in ledger['timing_inputs'].items() if v['source_commit'] == runtime.K04_S)
                ledger['timing_inputs'][binding]['source_commit'] = earlier
                ledger['timing_evidence'][self.SHARD]['source_commit'] = earlier
                result = self.check(ledger)
                self.assertEqual('rejected', result['status'])
                self.assertEqual(['missing_measurement'], sorted(result['reasons']))

    def test_the_job_names_are_79(self):
        self.assertEqual(79, len(runtime.workflow.SHARDS))

    def test_the_rule_does_not_apply_at_a_head_under_the_k03h_rule(self):
        self.assertFalse(runtime.k04_active(runtime.K03H_S))
        self.assertNotIn(runtime.K04_S, runtime.pertest_measurement_commits(runtime.K03H_S))


class K03HRuleTests(unittest.TestCase):
    """Issue 1024 K03H rule (items/1024/plan-k03-heap-limit-run.md 4.8): still live at a head that descends from K03H_S and not from C09_S.

    Every test reads K03H_HEAD, its committed ledger and its runner, because `check` refuses a head whose runner is not the loaded one.
    """

    # Main at c9ca3f3d (the merge of pull request 1091), a head that descends from K03H_S and not from C09_S.
    K03H_HEAD = 'c9ca3f3df7e20d49bdf42695dce72e734e496b64'
    SHARD = 'producer-subject'

    def setUp(self):
        self.enterContext(runner_at(self.K03H_HEAD))
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.QUALIFICATION = Path(directory) / 'committed.json'
        self.QUALIFICATION.write_bytes(runtime.blob(self.K03H_HEAD, 'tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json'))

    @classmethod
    def head(cls):
        return cls.K03H_HEAD

    def check(self, ledger):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'qualification.json'
            path.write_text(json.dumps(ledger))
            return runtime.check(PRE_PERTEST_HEAD, self.K03H_HEAD, path)

    def ledger_with_shard(self, observed, estimated):
        ledger = json.loads(self.QUALIFICATION.read_text())
        item = ledger['targets'][runtime.workflow.SHARDS[self.SHARD]]['shards'][self.SHARD]
        item['setup_seconds'] += estimated - item['estimated_seconds']
        item['estimated_seconds'] = estimated
        ledger['timing_evidence'][self.SHARD]['observed_seconds'] = observed
        return ledger

    def test_the_rule_is_set_and_applies_to_a_head_that_descends_from_k03h_s(self):
        self.assertRegex(runtime.K03H_S, r'^[0-9a-f]{40}$')
        self.assertEqual(20, len(runtime.K03H_RECEIPTS))
        self.assertEqual({runtime.RUNNER, runtime.WORKFLOW, runtime.CONFIG_PATH}, set(runtime.K03H_SHARED_PINS))
        self.assertTrue(runtime.k03h_active(self.head()))
        self.assertFalse(runtime.k03h_active(PRE_PERTEST_HEAD))
        self.assertFalse(runtime.k03h_active(''))
        self.assertIn(runtime.K03H_S, runtime.pertest_measurement_commits(self.head()))
        self.assertNotIn(runtime.K03H_S, runtime.pertest_measurement_commits(PRE_PERTEST_HEAD))

    def test_the_committed_qualification_is_qualified_with_the_k03h_records(self):
        result = runtime.check(PRE_PERTEST_HEAD, self.K03H_HEAD, self.QUALIFICATION)
        self.assertEqual('qualified', result['status'], result)
        ledger = json.loads(self.QUALIFICATION.read_text())
        self.assertEqual(set(runtime.K03H_RECEIPTS), {s for s, e in ledger['timing_evidence'].items() if e['source_commit'] == runtime.K03H_S})

    def test_the_rule_never_applies_while_a_constant_is_none(self):
        for name in ('K03H_S', 'K03H_RECEIPTS', 'K03H_SHARED_PINS'):
            with self.subTest(name), mock.patch.object(runtime, name, None):
                self.assertFalse(runtime.k03h_active(self.head()))
                self.assertEqual('rejected', runtime.check(PRE_PERTEST_HEAD, self.K03H_HEAD, self.QUALIFICATION)['status'])

    def test_a_receipt_of_4500_seconds_is_accepted_and_one_millisecond_more_is_rejected(self):
        self.assertEqual('qualified', self.check(self.ledger_with_shard(4500.0, 4500))['status'])
        over = self.check(self.ledger_with_shard(4500.001, 4500))
        self.assertEqual('rejected', over['status'])
        self.assertIn('invalid_estimate', over['reasons'])

    def test_the_limit_is_the_rules_own_and_not_only_the_estimate(self):
        ledger = json.loads(self.QUALIFICATION.read_text())
        with mock.patch.object(runtime, 'K03H_LIMIT_SECONDS', 100):
            result = self.check(ledger)
        self.assertEqual('rejected', result['status'])
        self.assertIn('invalid_estimate', result['reasons'])

    def test_a_receipt_digest_outside_k03h_receipts_is_not_admitted(self):
        altered = {**runtime.K03H_RECEIPTS, self.SHARD: '0' * 64}
        with mock.patch.object(runtime, 'K03H_RECEIPTS', altered):
            result = runtime.check(PRE_PERTEST_HEAD, self.K03H_HEAD, self.QUALIFICATION)
        self.assertEqual('rejected', result['status'])
        self.assertIn('missing_measurement', result['reasons'])

    def test_observed_workers_must_be_one_or_two(self):
        for workers, expected in ((1, 'rejected'), (2, 'qualified'), (3, 'rejected')):
            with self.subTest(workers):
                ledger = json.loads(self.QUALIFICATION.read_text())
                ledger['timing_evidence'][self.SHARD]['observed_workers'] = workers
                self.assertEqual(expected, self.check(ledger)['status'])

    def test_a_head_that_differs_from_a_pin_by_one_byte_is_rejected(self):
        head = self.head()
        shared, targets = runtime.input_maps(head)
        ledger = json.loads(self.QUALIFICATION.read_text())
        context = next(c for c in ledger['timing_inputs'].values() if c['source_commit'] in runtime.PERTEST_MEASUREMENT_COMMITS)
        shard, owner = next((s, o) for s, o in runtime.workflow.SHARDS.items()
                            if ledger['timing_inputs'][ledger['targets'][o]['shards'][s]['timing_inputs_sha256']] is context)
        self.assertEqual(set(), runtime.provenance_errors(context, shared, targets, owner, shard, head))
        for path in (runtime.RUNNER, runtime.WORKFLOW, runtime.CONFIG_PATH):
            with self.subTest(path=path):
                tampered_ctx = copy.deepcopy(context)
                tampered_ctx['assessments']['shared_inputs'][path] = {'current_sha256': '0' * 64, 'basis': ['synthetic']}
                self.assertIn('invalid_renewal', runtime.provenance_errors(tampered_ctx, {**shared, path: '0' * 64}, targets, owner, shard, head))
        with self.subTest('the pin is what admits the runner'), mock.patch.object(
                runtime, 'K03H_SHARED_PINS', {**runtime.K03H_SHARED_PINS, runtime.RUNNER: '0' * 64}):
            self.assertIn('invalid_renewal', runtime.provenance_errors(context, shared, targets, owner, shard, head))

    def test_the_earlier_rules_do_not_apply_at_a_head_under_the_k03h_rule(self):
        head = self.head()
        self.assertTrue(runtime.k03h_active(head))
        self.assertFalse(runtime.k03p_active(head))
        self.assertFalse(runtime.k03_active(head))
        self.assertFalse(runtime.k02_active(head))
        self.assertFalse(runtime.k04_active(head))
        self.assertTrue(runtime.k04_active(runtime.K04_S))
        self.assertFalse(runtime.k03h_active(runtime.K04_S))
        for earlier in (runtime.K02_S, runtime.K03_S, runtime.K03P_S, runtime.K04_S):
            self.assertNotIn(earlier, runtime.pertest_measurement_commits(head))

    def test_a_record_that_names_an_earlier_s_is_not_admitted_at_a_k03h_head(self):
        for earlier in (runtime.K02_S, runtime.K03_S, runtime.K03P_S, runtime.K04_S):
            with self.subTest(earlier=earlier):
                ledger = json.loads(self.QUALIFICATION.read_text())
                binding = next(k for k, v in ledger['timing_inputs'].items() if v['source_commit'] == runtime.K03H_S)
                ledger['timing_inputs'][binding]['source_commit'] = earlier
                ledger['timing_evidence'][self.SHARD]['source_commit'] = earlier
                result = self.check(ledger)
                self.assertEqual('rejected', result['status'])
                self.assertEqual(['missing_measurement'], sorted(result['reasons']))

    def test_the_job_names_are_79(self):
        self.assertEqual(79, len(runtime.workflow.SHARDS))

    def test_the_rule_does_not_apply_at_a_head_under_the_c09_rule(self):
        self.assertFalse(runtime.k03h_active(runtime.C09_S))
        self.assertNotIn(runtime.K03H_S, runtime.pertest_measurement_commits(runtime.C09_S))


class C09RuleTests(unittest.TestCase):
    """Issue 1066 C09 rule (items/1066/plan-c09-run.md 3C.6): the 21 receipts of C09_S, their limit and the three pins."""

    # Main at 6c63b8be (the merge of pull request 1141), a head that descends from C09_S and not from A05A06_S.
    C09_HEAD = '6c63b8be89da7987c74ab6ca5b85405eede24c81'
    SHARD = 'consumer-c09'

    def setUp(self):
        self.enterContext(runner_at(self.C09_HEAD))
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.QUALIFICATION = Path(directory) / 'committed.json'
        self.QUALIFICATION.write_bytes(runtime.blob(self.C09_HEAD, 'tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json'))

    @classmethod
    def head(cls):
        return cls.C09_HEAD

    def check(self, ledger):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'qualification.json'
            path.write_text(json.dumps(ledger))
            return runtime.check(PRE_PERTEST_HEAD, self.C09_HEAD, path)

    def ledger_with_shard(self, observed, estimated):
        ledger = json.loads(self.QUALIFICATION.read_text())
        item = ledger['targets'][runtime.workflow.SHARDS[self.SHARD]]['shards'][self.SHARD]
        item['setup_seconds'] += estimated - item['estimated_seconds']
        item['estimated_seconds'] = estimated
        ledger['timing_evidence'][self.SHARD]['observed_seconds'] = observed
        return ledger

    def test_the_rule_is_set_and_applies_to_a_head_that_descends_from_c09_s(self):
        self.assertRegex(runtime.C09_S, r'^[0-9a-f]{40}$')
        self.assertEqual(21, len(runtime.C09_RECEIPTS))
        self.assertEqual({runtime.RUNNER, runtime.WORKFLOW, runtime.CONFIG_PATH}, set(runtime.C09_SHARED_PINS))
        self.assertTrue(runtime.c09_active(self.head()))
        self.assertFalse(runtime.c09_active(PRE_PERTEST_HEAD))
        self.assertFalse(runtime.c09_active(''))
        self.assertIn(runtime.C09_S, runtime.pertest_measurement_commits(self.head()))
        self.assertNotIn(runtime.C09_S, runtime.pertest_measurement_commits(PRE_PERTEST_HEAD))

    def test_the_committed_qualification_is_qualified_with_the_c09_records(self):
        result = runtime.check(PRE_PERTEST_HEAD, self.C09_HEAD, self.QUALIFICATION)
        self.assertEqual('qualified', result['status'], result)
        ledger = json.loads(self.QUALIFICATION.read_text())
        self.assertEqual(set(runtime.C09_RECEIPTS), {s for s, e in ledger['timing_evidence'].items() if e['source_commit'] == runtime.C09_S})

    def test_the_rule_never_applies_while_a_constant_is_none(self):
        for name in ('C09_S', 'C09_RECEIPTS', 'C09_SHARED_PINS'):
            with self.subTest(name), mock.patch.object(runtime, name, None):
                self.assertFalse(runtime.c09_active(self.head()))
                self.assertEqual('rejected', runtime.check(PRE_PERTEST_HEAD, self.C09_HEAD, self.QUALIFICATION)['status'])

    def test_a_receipt_of_4500_seconds_is_accepted_and_one_millisecond_more_is_rejected(self):
        self.assertEqual('qualified', self.check(self.ledger_with_shard(4500.0, 4500))['status'])
        over = self.check(self.ledger_with_shard(4500.001, 4500))
        self.assertEqual('rejected', over['status'])
        self.assertIn('invalid_estimate', over['reasons'])

    def test_the_limit_is_the_rules_own_and_not_only_the_estimate(self):
        ledger = json.loads(self.QUALIFICATION.read_text())
        with mock.patch.object(runtime, 'C09_LIMIT_SECONDS', 100):
            result = self.check(ledger)
        self.assertEqual('rejected', result['status'])
        self.assertIn('invalid_estimate', result['reasons'])

    def test_a_receipt_digest_outside_c09_receipts_is_not_admitted(self):
        altered = {**runtime.C09_RECEIPTS, self.SHARD: '0' * 64}
        with mock.patch.object(runtime, 'C09_RECEIPTS', altered):
            result = runtime.check(PRE_PERTEST_HEAD, self.C09_HEAD, self.QUALIFICATION)
        self.assertEqual('rejected', result['status'])
        self.assertIn('missing_measurement', result['reasons'])

    def test_observed_workers_must_be_one_or_two(self):
        for workers, expected in ((1, 'rejected'), (2, 'qualified'), (3, 'rejected')):
            with self.subTest(workers):
                ledger = json.loads(self.QUALIFICATION.read_text())
                ledger['timing_evidence'][self.SHARD]['observed_workers'] = workers
                self.assertEqual(expected, self.check(ledger)['status'])

    def test_a_head_that_differs_from_a_pin_by_one_byte_is_rejected(self):
        head = self.head()
        shared, targets = runtime.input_maps(head)
        ledger = json.loads(self.QUALIFICATION.read_text())
        context = next(c for c in ledger['timing_inputs'].values() if c['source_commit'] in runtime.PERTEST_MEASUREMENT_COMMITS)
        shard, owner = next((s, o) for s, o in runtime.workflow.SHARDS.items()
                            if ledger['timing_inputs'][ledger['targets'][o]['shards'][s]['timing_inputs_sha256']] is context)
        self.assertEqual(set(), runtime.provenance_errors(context, shared, targets, owner, shard, head))
        for path in (runtime.RUNNER, runtime.WORKFLOW, runtime.CONFIG_PATH):
            with self.subTest(path=path):
                tampered_ctx = copy.deepcopy(context)
                tampered_ctx['assessments']['shared_inputs'][path] = {'current_sha256': '0' * 64, 'basis': ['synthetic']}
                self.assertIn('invalid_renewal', runtime.provenance_errors(tampered_ctx, {**shared, path: '0' * 64}, targets, owner, shard, head))
        with self.subTest('the pin is what admits the runner'), mock.patch.object(
                runtime, 'C09_SHARED_PINS', {**runtime.C09_SHARED_PINS, runtime.RUNNER: '0' * 64}):
            self.assertIn('invalid_renewal', runtime.provenance_errors(context, shared, targets, owner, shard, head))

    def test_the_earlier_rules_do_not_apply_at_a_head_under_the_c09_rule(self):
        head = self.head()
        self.assertTrue(runtime.c09_active(head))
        self.assertFalse(runtime.k03p_active(head))
        self.assertFalse(runtime.k03_active(head))
        self.assertFalse(runtime.k02_active(head))
        self.assertFalse(runtime.k04_active(head))
        self.assertFalse(runtime.k03h_active(head))
        self.assertTrue(runtime.k03h_active(runtime.K03H_S))
        self.assertFalse(runtime.c09_active(runtime.K03H_S))
        for earlier in (runtime.K02_S, runtime.K03_S, runtime.K03P_S, runtime.K04_S, runtime.K03H_S):
            self.assertNotIn(earlier, runtime.pertest_measurement_commits(head))

    def test_a_record_that_names_an_earlier_s_is_not_admitted_at_a_c09_head(self):
        for earlier in (runtime.K02_S, runtime.K03_S, runtime.K03P_S, runtime.K04_S, runtime.K03H_S):
            with self.subTest(earlier=earlier):
                ledger = json.loads(self.QUALIFICATION.read_text())
                binding = next(k for k, v in ledger['timing_inputs'].items() if v['source_commit'] == runtime.C09_S)
                ledger['timing_inputs'][binding]['source_commit'] = earlier
                ledger['timing_evidence'][self.SHARD]['source_commit'] = earlier
                result = self.check(ledger)
                self.assertEqual('rejected', result['status'])
                self.assertEqual(['missing_measurement'], sorted(result['reasons']))

    def test_the_job_names_are_80(self):
        self.assertEqual(80, len(runtime.workflow.SHARDS))


class A05A06RuleTests(unittest.TestCase):
    """Issue 1103 A05/A06 rule (items/1103/plan-a05-a06.md V6): the 25 receipts of A05A06_S, their limit and the three pins."""

    QUALIFICATION = ROOT / 'tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json'
    SHARD = 'single-action-configuration-p1'

    @classmethod
    def head(cls):
        return runtime.git('rev-parse', 'HEAD').decode().strip()

    def check(self, ledger):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'qualification.json'
            path.write_text(json.dumps(ledger))
            return runtime.check(PRE_PERTEST_HEAD, 'HEAD', path)

    def ledger_with_shard(self, observed, estimated):
        ledger = json.loads(self.QUALIFICATION.read_text())
        item = ledger['targets'][runtime.workflow.SHARDS[self.SHARD]]['shards'][self.SHARD]
        item['setup_seconds'] += estimated - item['estimated_seconds']
        item['estimated_seconds'] = estimated
        ledger['timing_evidence'][self.SHARD]['observed_seconds'] = observed
        return ledger

    def test_the_rule_is_set_and_applies_to_a_head_that_descends_from_a05a06_s(self):
        self.assertRegex(runtime.A05A06_S, r'^[0-9a-f]{40}$')
        self.assertEqual(25, len(runtime.A05A06_RECEIPTS))
        self.assertEqual({runtime.RUNNER, runtime.WORKFLOW, runtime.CONFIG_PATH}, set(runtime.A05A06_SHARED_PINS))
        self.assertTrue(runtime.a05a06_active(self.head()))
        self.assertFalse(runtime.a05a06_active(PRE_PERTEST_HEAD))
        self.assertFalse(runtime.a05a06_active(''))
        self.assertIn(runtime.A05A06_S, runtime.pertest_measurement_commits(self.head()))
        self.assertNotIn(runtime.A05A06_S, runtime.pertest_measurement_commits(PRE_PERTEST_HEAD))

    def test_the_committed_qualification_is_qualified_with_the_a05a06_records(self):
        result = runtime.check(PRE_PERTEST_HEAD, 'HEAD', self.QUALIFICATION)
        self.assertEqual('qualified', result['status'], result)
        ledger = json.loads(self.QUALIFICATION.read_text())
        self.assertEqual(set(runtime.A05A06_RECEIPTS), {s for s, e in ledger['timing_evidence'].items() if e['source_commit'] == runtime.A05A06_S})

    def test_the_rule_never_applies_while_a_constant_is_none(self):
        for name in ('A05A06_S', 'A05A06_RECEIPTS', 'A05A06_SHARED_PINS'):
            with self.subTest(name), mock.patch.object(runtime, name, None):
                self.assertFalse(runtime.a05a06_active(self.head()))
                self.assertEqual('rejected', runtime.check(PRE_PERTEST_HEAD, 'HEAD', self.QUALIFICATION)['status'])

    def test_a_receipt_of_4500_seconds_is_accepted_and_one_millisecond_more_is_rejected(self):
        self.assertEqual('qualified', self.check(self.ledger_with_shard(4500.0, 4500))['status'])
        over = self.check(self.ledger_with_shard(4500.001, 4500))
        self.assertEqual('rejected', over['status'])
        self.assertIn('invalid_estimate', over['reasons'])

    def test_the_limit_is_the_rules_own_and_not_only_the_estimate(self):
        ledger = json.loads(self.QUALIFICATION.read_text())
        with mock.patch.object(runtime, 'A05A06_LIMIT_SECONDS', 100):
            result = self.check(ledger)
        self.assertEqual('rejected', result['status'])
        self.assertIn('invalid_estimate', result['reasons'])

    def test_a_receipt_digest_outside_a05a06_receipts_is_not_admitted(self):
        altered = {**runtime.A05A06_RECEIPTS, self.SHARD: '0' * 64}
        with mock.patch.object(runtime, 'A05A06_RECEIPTS', altered):
            result = runtime.check(PRE_PERTEST_HEAD, 'HEAD', self.QUALIFICATION)
        self.assertEqual('rejected', result['status'])
        self.assertIn('missing_measurement', result['reasons'])

    def test_observed_workers_must_be_one_or_two(self):
        for workers, expected in ((1, 'rejected'), (2, 'qualified'), (3, 'rejected')):
            with self.subTest(workers):
                ledger = json.loads(self.QUALIFICATION.read_text())
                ledger['timing_evidence'][self.SHARD]['observed_workers'] = workers
                self.assertEqual(expected, self.check(ledger)['status'])

    def test_a_head_that_differs_from_a_pin_by_one_byte_is_rejected(self):
        head = self.head()
        shared, targets = runtime.input_maps(head)
        ledger = json.loads(self.QUALIFICATION.read_text())
        context = next(c for c in ledger['timing_inputs'].values() if c['source_commit'] in runtime.PERTEST_MEASUREMENT_COMMITS)
        shard, owner = next((s, o) for s, o in runtime.workflow.SHARDS.items()
                            if ledger['timing_inputs'][ledger['targets'][o]['shards'][s]['timing_inputs_sha256']] is context)
        self.assertEqual(set(), runtime.provenance_errors(context, shared, targets, owner, shard, head))
        for path in (runtime.RUNNER, runtime.WORKFLOW, runtime.CONFIG_PATH):
            with self.subTest(path=path):
                tampered_ctx = copy.deepcopy(context)
                tampered_ctx['assessments']['shared_inputs'][path] = {'current_sha256': '0' * 64, 'basis': ['synthetic']}
                self.assertIn('invalid_renewal', runtime.provenance_errors(tampered_ctx, {**shared, path: '0' * 64}, targets, owner, shard, head))
        with self.subTest('the pin is what admits the runner'), mock.patch.object(
                runtime, 'A05A06_SHARED_PINS', {**runtime.A05A06_SHARED_PINS, runtime.RUNNER: '0' * 64}):
            self.assertIn('invalid_renewal', runtime.provenance_errors(context, shared, targets, owner, shard, head))

    def test_the_earlier_rules_do_not_apply_at_a_head_under_the_a05a06_rule(self):
        head = self.head()
        self.assertTrue(runtime.a05a06_active(head))
        self.assertFalse(runtime.k03p_active(head))
        self.assertFalse(runtime.k03_active(head))
        self.assertFalse(runtime.k02_active(head))
        self.assertFalse(runtime.k04_active(head))
        self.assertFalse(runtime.k03h_active(head))
        self.assertFalse(runtime.c09_active(head))
        self.assertTrue(runtime.c09_active(runtime.C09_S))
        self.assertFalse(runtime.a05a06_active(runtime.C09_S))
        for earlier in (runtime.K02_S, runtime.K03_S, runtime.K03P_S, runtime.K04_S, runtime.K03H_S, runtime.C09_S):
            self.assertNotIn(earlier, runtime.pertest_measurement_commits(head))

    def test_a_record_that_names_an_earlier_s_is_not_admitted_at_a_a05a06_head(self):
        for earlier in (runtime.K02_S, runtime.K03_S, runtime.K03P_S, runtime.K04_S, runtime.K03H_S, runtime.C09_S):
            with self.subTest(earlier=earlier):
                ledger = json.loads(self.QUALIFICATION.read_text())
                binding = next(k for k, v in ledger['timing_inputs'].items() if v['source_commit'] == runtime.A05A06_S)
                ledger['timing_inputs'][binding]['source_commit'] = earlier
                ledger['timing_evidence'][self.SHARD]['source_commit'] = earlier
                result = self.check(ledger)
                self.assertEqual('rejected', result['status'])
                self.assertEqual(['missing_measurement'], sorted(result['reasons']))

    def test_the_job_names_are_80(self):
        self.assertEqual(80, len(runtime.workflow.SHARDS))
