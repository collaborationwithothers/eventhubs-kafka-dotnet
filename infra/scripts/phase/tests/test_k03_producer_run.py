"""Tests of the K03-producer scenario run (plan k03-producer-run, section 6, U1, U2, U3 and U7).

The scripted runner and fake clock of the producer smoke's tests stand in for `Phase.run` and the clock, so no command leaves the
process.
"""
import importlib.util
import json
import os
import re
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_k03_producer_smoke as smoke_tests  # noqa: E402  (the scripted runner and the fake clock)

REPO = Path(__file__).resolve().parents[4]
phase = smoke_tests.phase
SPEC = importlib.util.spec_from_file_location('parchwell_k03_producer_run_under_test', REPO / 'infra/scripts/phase/k03_producer_run.py')
run_module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(run_module)
smoke_module = run_module.smoke

RUN = 'k03-producer-7-1'
HEAP_RUN = 'k03-heap-limit-7-1'


def jobs(configuration='C0', run=RUN):
    return [f'{run}-{configuration.lower()}-r{number}-producer-subject' for number in (1, 2, 3, 4, 5)]


class RunCluster(smoke_tests.Cluster):
    """The smoke's scripted runner for five repeats of either configuration."""

    def __init__(self, private, artifacts, configuration, run_id=RUN):
        super().__init__(private, artifacts)
        self.configuration = configuration
        self.run_id = run_id

    def run(self, args, seconds, output=None, maximum=None):
        args = [str(item) for item in args]
        if self.step(args) != 'render' or 'render' in self.fail:
            return super().run(args, seconds, output=output, maximum=maximum)
        self.commands.append((self.now, 'render', args))
        values = json.loads(Path(args[5]).read_text())['runtime']
        job = f"{self.run_id}-{self.configuration.lower()}-r{values['repeat']}-producer-subject"
        Path(output).write_text(f'apiVersion: batch/v1\nkind: Job\nmetadata:\n  name: "{job}"\nspec:\n  activeDeadlineSeconds: 900\n')
        return 0

    def ended_pod(self, job):
        pod_phase, reason, code = self.endings.get(job, ('Succeeded', 'Completed', 0))
        number = int(re.search(r'-r(\d)-', job).group(1))
        statuses = [{'name': name, 'state': {'terminated': {'reason': why, 'exitCode': exit_code, 'startedAt': 's', 'finishedAt': 'f'}}}
                    for name, why, exit_code in (('producer', reason, code), ('publisher', 'Completed', 0))]
        return {'metadata': {'name': f'pod-{number}', 'uid': f'uid-{number}'}, 'spec': {'nodeName': 'node'},
                'status': {'phase': pod_phase, 'containerStatuses': statuses}}


class RunCase(unittest.TestCase):
    configuration = 'C0'
    scenario = 'K03-producer'
    run_id = RUN

    def setUp(self):
        self.temp = smoke_tests.tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.private, self.artifacts = root / 'private', root / 'artifacts'
        self.private.mkdir()
        self.artifacts.mkdir()
        smoke_tests.write_inputs(self.private, self.artifacts, self.run_id)
        self.rewrite_phase(scenario=self.scenario, configuration=self.configuration, phase=self.configuration)
        environment = patch.dict(os.environ, {'PARCHWELL_PRIVATE_DIRECTORY': str(self.private), 'PARCHWELL_SCENARIO': self.scenario,
                                              'PARCHWELL_ARTIFACT_DIRECTORY': str(self.artifacts), 'PARCHWELL_REPOSITORY': str(REPO)})
        environment.start()
        self.addCleanup(environment.stop)
        self.cluster = RunCluster(self.private, self.artifacts, self.configuration, self.run_id)
        self.instance = phase.Phase()
        self.instance.run = self.cluster.run
        self.run_ = self.module_run()
        output = patch('sys.stdout')
        output.start()
        self.addCleanup(output.stop)

    def rewrite_phase(self, **changes):
        path = self.private / 'phase.json'
        path.write_text(json.dumps({**json.loads(path.read_text()), **changes}))

    def module_run(self):
        found = run_module.Run(self.instance, phase.Failure)
        found.monotonic = lambda: self.cluster.now
        found.sleep = lambda seconds: setattr(self.cluster, 'now', self.cluster.now + max(0, seconds))
        return found

    def records(self):
        return [record for record in json.loads((self.artifacts / 'phase-status.json').read_text())['modes']
                if record['mode'] == 'producer-subject']

    def when(self, step, job=None):
        return [at for at, name, args in self.cluster.commands if name == step and (job is None or any(job in item for item in args))]

    def repeats_of_steps(self):
        every = [step for _, step, _ in self.cluster.commands]
        starts = [index for index, step in enumerate(every) if step == 'render']
        return [every[first:after] for first, after in zip(starts, [*starts[1:], len(every)])]


class RepeatTests(RunCase):
    def test_u1_five_repeats_follow_the_after_warmup_sequence_at_the_phase_limit(self):
        self.assertEqual(0, self.run_.run())
        self.assertEqual(jobs(), [record['job'] for record in self.records()])
        values = [json.loads((self.private / f'values-{job}.json').read_text())['runtime'] for job in jobs()]
        self.assertEqual([{'memory_limit_mib': 4096, 'stall_mode': 'after_warmup'}] * 5, [item['producer_subject'] for item in values])
        expected = ['render', 'job_apply', 'pods', 'pods', 'policy_apply', 'policy_confirm', 'wait-job', 'collect-job', 'policy_delete',
                    'policy_gone', 'job_delete', 'pods']
        self.assertEqual([expected] * 5, self.repeats_of_steps())
        self.assertEqual(['complete'] * 5, [record['outcome'] for record in self.records()])
        self.assertEqual([True] * 5, [record['producer_subject']['observed'] for record in self.records()])

    def test_u1_the_limits_are_the_scenario_file_limits(self):
        self.assertEqual({'K03-producer', 'K03-heap-limit'}, set(run_module.SUBJECTS))
        for scenario, table in run_module.SUBJECTS.items():
            with self.subTest(scenario=scenario):
                document = yaml.safe_load((REPO / f'scenarios/{scenario}/scenario.yaml').read_text())
                declared = document['producer_subject']
                expected = {}
                for name, item in declared['configurations'].items():
                    expected[name] = {'memory_limit_mib': item['memory_limit_mib'], 'stall_mode': declared['stall_mode']}
                    if 'configurations' in document and scenario == 'K03-heap-limit':
                        expected[name].update(
                            queue_limit_kbytes=document['configurations'][name]['LoadGenProducer']['queue.buffering.max.kbytes'],
                            heap_limit_percent=item.get('heap_limit_percent'))
                self.assertEqual(expected, table)

    def test_a_killed_producer_is_recorded_failed_and_still_observed(self):
        self.cluster.endings = {jobs()[0]: ('Failed', 'OOMKilled', 137)}
        self.assertEqual(0, self.run_.run())
        record = self.records()[0]
        self.assertEqual('failed', record['outcome'])
        self.assertEqual(('OOMKilled', 137, True), (record['producer_subject']['producer_reason'],
                                                    record['producer_subject']['producer_exit_code'],
                                                    record['producer_subject']['observed']))

    def test_u1_a_repeat_starts_with_exactly_the_worst_case_left(self):
        for extra, second in ((0, 'complete'), (1, 'not_attempted')):
            with self.subTest(extra=extra):
                self.setUp()
                original = self.run_.trial

                def trial(number, document, original=original, extra=extra):
                    result = original(number, document)
                    if number == 1:  # the budget starts when the 600 s grant wait has ended
                        self.cluster.now = 600 + smoke_module.RUN_BUDGET_SECONDS - smoke_module.TRIAL_WORST_CASE_SECONDS + extra
                    return result

                self.run_.trial = trial
                self.run_.run(repeats=(1, 2))
                self.assertEqual(second, self.records()[1]['outcome'])
                if extra:
                    self.assertEqual('run_budget_exhausted', self.records()[1]['reason'])


class GrantWaitTests(RunCase):
    configuration = 'C1'

    def test_u7_repeat_1_starts_after_the_grant_wait(self):
        self.assertEqual(0, self.run_.run())
        self.assertEqual(600, self.when('render')[0])
        self.assertEqual([0.0] * 3, [at for at, name, _ in self.cluster.commands if name.startswith('can-i')])
        self.assertEqual([512] * 5, [json.loads((self.private / f'values-{job}.json').read_text())['runtime']['producer_subject']
                                     ['memory_limit_mib'] for job in jobs('C1')])

    def test_u7_a_missing_permission_waits_for_nothing_and_attempts_nothing(self):
        self.cluster.answers['create'] = 'no'
        self.assertEqual(1, self.run_.run())
        self.assertEqual(0, self.cluster.now)
        self.assertEqual([], self.when('render'))
        self.assertEqual(['network_policy_not_permitted'] * 5, [record['reason'] for record in self.records()])

    def test_the_rehearsal_call_runs_repeat_1_only_and_waits_for_nothing(self):
        self.assertEqual(1, self.run_.run(repeats=(1,), grant_wait_seconds=0))
        self.assertEqual(0, self.when('render')[0])
        self.assertEqual(1, len(self.when('render')))
        self.assertEqual(['complete'] + ['not_attempted'] * 4, [record['outcome'] for record in self.records()])
        self.assertEqual(['run_not_started'] * 4, [record['reason'] for record in self.records()[1:]])


class FailureTests(RunCase):
    def test_u2_a_failure_at_any_step_still_deletes_the_policy(self):
        for step in ('render', 'policy_apply', 'policy_confirm', 'job_apply', 'wait-job', 'collect-job', 'pods'):
            with self.subTest(step=step):
                self.setUp()
                self.cluster.fail = {step}
                self.run_.run(repeats=(1,), grant_wait_seconds=0)
                self.assertEqual(1, len(self.when('policy_delete')))
                self.assertEqual(1, len(self.when('policy_gone')))

    def test_u2_an_unconfirmed_delete_stops_the_later_repeats(self):
        self.cluster.undeletable = True
        self.assertEqual(1, self.run_.run())
        self.assertEqual(1, len(self.when('render')))
        self.assertEqual(['safety_stop'] * 4, [record['reason'] for record in self.records()[1:]])
        self.assertEqual(['not_attempted'] * 4, [record['outcome'] for record in self.records()[1:]])

    def test_the_judge_gets_five_closed_objects_from_the_records(self):
        self.run_.run(repeats=(1,), grant_wait_seconds=0)
        given = json.loads(self.instance.values('judge', None)['runtime']['producer_subject_repeats'])
        self.assertEqual([1, 2, 3, 4, 5], [item['repeat'] for item in given])
        self.assertEqual([True, False, False, False, False], [item['observed'] for item in given])
        self.assertEqual(run_module.evidence_of(2), given[1])
        self.assertEqual('pod-1', given[0]['pod_name'])

    def test_the_judge_gets_unobserved_objects_when_no_repeat_was_recorded(self):
        given = json.loads(self.instance.values('judge', None)['runtime']['producer_subject_repeats'])
        self.assertEqual([run_module.evidence_of(number) for number in (1, 2, 3, 4, 5)], given)


class HeapRunCase(RunCase):
    scenario = 'K03-heap-limit'
    run_id = HEAP_RUN
    values_of_configuration = {'memory_limit_mib': 512, 'stall_mode': 'after_warmup', 'queue_limit_kbytes': 217088}
    percent = {}

    def check(self):
        self.assertEqual(0, self.instance.run_repeats())
        records = self.records()
        self.assertEqual(jobs(self.configuration, HEAP_RUN), [record['job'] for record in records])
        values = [json.loads((self.private / f'values-{job}.json').read_text())['runtime'] for job in jobs(self.configuration, HEAP_RUN)]
        self.assertEqual([{**self.values_of_configuration, **self.percent}] * 5, [item['producer_subject'] for item in values])
        given = json.loads(self.instance.values('judge', None)['runtime']['producer_subject_repeats'])
        self.assertEqual([record['producer_subject'] for record in records], given)

    def setUp(self):
        super().setUp()
        # `run-repeats` builds its own run module, so the fake clock is set on the class it loads.
        loaded = self.instance.k03_producer_run()
        clock = patch.object(self.instance, 'k03_producer_run', return_value=loaded)
        clock.start()
        self.addCleanup(clock.stop)
        for name, value in (('monotonic', lambda run: self.cluster.now),
                            ('sleep', lambda run, seconds: setattr(self.cluster, 'now', self.cluster.now + max(0, seconds)))):
            patcher = patch.object(loaded.Run, name, value, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)


class HeapDefaultTests(HeapRunCase):
    def test_u1_c0_runs_five_repeats_with_no_heap_limit(self):
        self.check()


class HeapLoweredTests(HeapRunCase):
    configuration = 'C1'
    percent = {'heap_limit_percent': 47}

    def test_u1_c1_runs_five_repeats_with_the_lowered_heap_limit_in_the_same_order(self):
        self.check()
        expected = ['render', 'job_apply', 'pods', 'pods', 'policy_apply', 'policy_confirm', 'wait-job', 'collect-job', 'policy_delete',
                    'policy_gone', 'job_delete', 'pods']
        self.assertEqual([expected] * 5, self.repeats_of_steps())

    def test_u1_repeat_1_starts_after_the_grant_wait(self):
        self.check()
        self.assertEqual(600, self.when('render')[0])

    def test_u2_the_workload_delete_removes_the_policies_of_this_run(self):
        self.assertEqual(0, self.instance.delete_workload())
        self.assertEqual(['policy_delete', 'policy_gone', 'job_delete'], [name for _, name, _ in self.cluster.commands])


class CleanupTests(RunCase):
    def delete_workload(self):
        return self.instance.delete_workload()

    def test_u3_no_policy_left_returns_zero_and_deletes_the_jobs(self):
        self.assertEqual(0, self.delete_workload())
        self.assertEqual(1, len(self.when('job_delete')))

    def test_u3_a_remaining_policy_or_a_failed_list_fails_and_still_deletes_the_jobs(self):
        for name, arrange in (('remaining', lambda: (setattr(self.cluster, 'undeletable', True),
                                                     self.cluster.policies.update(left={'metadata': {'name': 'left'}}))),
                              ('failed list', lambda: self.cluster.fail.add('policy_gone')),
                              ('failed job delete', lambda: self.cluster.fail.add('job_delete'))):
            with self.subTest(name=name):
                self.setUp()
                arrange()
                self.assertNotEqual(0, self.delete_workload())
                self.assertEqual(1, len(self.when('job_delete')))

    def test_u3_another_scenario_runs_no_policy_command(self):
        self.rewrite_phase(scenario='K03')
        self.assertEqual(0, self.delete_workload())
        self.assertEqual(['job_delete'], [name for _, name, _ in self.cluster.commands])

    def test_u3_the_cleanup_accepts_each_run_id_prefix(self):
        for run_id, code in (('k03p-1-1', 0), ('k03h-1-1', 0), ('k03-producer-1-1', 0), ('k03-heap-limit-1-1', 0),
                             ('k03-heap-1-1', 1), ('k03-1-1', 1)):
            with self.subTest(run_id=run_id):
                self.assertEqual(code, self.run_.cleanup(run_id))


if __name__ == '__main__':
    unittest.main()
