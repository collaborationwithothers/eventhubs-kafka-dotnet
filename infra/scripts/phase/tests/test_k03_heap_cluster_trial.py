"""Tests of the K03 heap-limit cluster trial (plan k03-heap-cluster-trial, section 7, S4 to S8).

The scripted runner of the producer smoke test stands in for `Phase.run`. It builds each trial's journal and pod from the
values the trial rendered, so the sequence runs through the module's real trial steps with a fake clock.
"""
import hashlib
import importlib.util
import json
import math
import os
import re
import sys
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_k03_producer_smoke as smoke_tests  # noqa: E402  (the scripted cluster and the phase module)

REPO = smoke_tests.REPO
phase = smoke_tests.phase
SPEC = importlib.util.spec_from_file_location('parchwell_k03_heap_cluster_trial_under_test',
                                              REPO / 'infra/scripts/phase/k03_heap_cluster_trial.py')
trial_module = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = trial_module
SPEC.loader.exec_module(trial_module)

MIB = trial_module.MIB
RUN = 'k03h-1-1'
SHA = smoke_tests.SHA
PAIR = ('killed', 'survived')


def job_name(number):
    return f'{RUN}-c0-r{number}-producer-subject'


def defaults(queue_mib, percent, number):
    """Every trial ends as a separating pair needs, at every queue limit."""
    return 'managed' if percent == 40 else 'killed' if percent is None else 'survived'


class Ending:
    """How one scripted trial ends: the pod's status, and the knobs of its journal."""

    def __init__(self, kind):
        self.reason, self.exit_code = {'killed': ('OOMKilled', 137), 'survived': ('Completed', 0), 'full_then_killed': ('OOMKilled', 137),
                                       'no_rejection': ('Completed', 0), 'managed': ('Error', 70)}[kind]
        self.queue_full = kind in ('killed', 'survived', 'full_then_killed')
        self.producer_end = self.exit_code == 0
        self.managed_record = kind == 'managed'
        self.torn = kind == 'killed'
        self.warmup, self.window_delivery = True, False
        self.oom_kill_after, self.memory_max, self.queue_setting, self.gc_environment, self.heap_bytes = 0, 512 * MIB, None, None, None
        self.publisher_exit = 0


class Cluster(smoke_tests.Cluster):
    """The smoke test's runner, with jobs, pods and blobs built from each trial's rendered values."""

    def __init__(self, private, artifacts):
        super().__init__(private, artifacts)
        self.ending_of = defaults
        self.change = lambda number, ending: None
        self.trials = {}  # job -> (number, queue MiB, percent)
        self.built = {}

    def run(self, args, seconds, output=None, maximum=None):
        args = [str(item) for item in args]
        step = self.step(args)
        if step == 'render' and step not in self.fail:
            self.commands.append((self.now, step, args))
            runtime = json.loads(Path(args[5]).read_text())['runtime']
            subject = runtime['producer_subject']
            number = runtime['repeat']
            job = job_name(number)
            self.trials[job] = (number, subject['queue_limit_kbytes'] // 1024, subject.get('heap_limit_percent'))
            Path(output).write_bytes(
                f'apiVersion: batch/v1\nkind: Job\nmetadata:\n  name: "{job}"\nspec:\n  activeDeadlineSeconds: 900\n'.encode())
            return 0
        if step.startswith('blob_') and step not in self.fail:
            self.commands.append((self.now, step, args))
            name = args[args.index('--name') + 1]
            job = job_name(int(re.search(r'/r(\d+)/', name).group(1)))
            blob = self.blobs_of(job).get(name.rsplit('/', 1)[1])
            if blob is None:
                return 1
            if step == 'blob_show':
                Path(output).write_bytes(json.dumps({'contentLength': len(blob), 'etag': 'etag'}).encode())
            else:
                Path(args[args.index('--file') + 1]).write_bytes(blob)
            return 0
        return super().run(args, seconds, output=output, maximum=maximum)

    def ending(self, job):
        number, queue, percent = self.trials[job]
        ending = Ending(self.ending_of(queue, percent, number))
        self.change(number, ending)
        return ending

    def ended_pod(self, job):
        number, ending = self.trials[job][0], self.ending(job)
        statuses = [{'name': name, 'state': {'terminated': {'reason': why, 'exitCode': code, 'startedAt': 's', 'finishedAt': 'f'}}}
                    for name, why, code in (('producer', ending.reason, ending.exit_code),
                                            ('publisher', 'Completed', ending.publisher_exit))]
        return {'metadata': {'name': f'pod-{number}', 'uid': f'uid-{number}'}, 'spec': {'nodeName': 'node'},
                'status': {'phase': 'Succeeded' if ending.exit_code == 0 else 'Failed', 'containerStatuses': statuses}}

    def blobs_of(self, job):
        if job not in self.built:
            self.built[job] = smoke_tests.published(self.journal(job), identity_run=RUN, oom_kill_after=self.ending(job).oom_kill_after)
        return self.built[job]

    def journal(self, job):
        number, queue, percent = self.trials[job]
        ending = self.ending(job)
        journal = smoke_tests.Journal()
        journal.lines, journal.sequences = [], {}
        limit = 512 * MIB * (75 if percent is None else percent) // 100
        variables = {} if percent is None else {'DOTNET_GCHeapHardLimitPercent': f'0x{percent:02X}'}
        journal.add('main', 'registration', 0, run_id=RUN, scenario_id='K03-heap-limit', configuration_id='C0', phase='C0',
                    repeat=number, job_name=job, pod_name=f'pod-{number}', pod_uid=f'uid-{number}', source_commit=SHA,
                    cgroup_v2=True, memory_max=ending.memory_max, server_gc=True,
                    gc_total_available_memory_bytes=limit if ending.heap_bytes is None else ending.heap_bytes,
                    gc_environment=variables if ending.gc_environment is None else ending.gc_environment,
                    effective_settings={'queue.buffering.max.kbytes': ending.queue_setting or str(queue * 1024),
                                        'bootstrap.servers': 'synthetic.servicebus.windows.net:9093'})
        if ending.warmup:
            journal.add('delivery', 'terminal', 500, index=-1, error_code='NoError')
        journal.add('main', 'window_start', 1000)
        journal.add('main', 'accepted', 1100, index=0)
        journal.add('main', 'memory', 1500, memory_peak=300 * MIB, gc_gen0_collections=3, gc_gen1_collections=2,
                    gc_gen2_collections=1)
        if ending.window_delivery:
            journal.add('delivery', 'terminal', 1600, index=0, error_code='NoError')
        if ending.queue_full:
            journal.add('main', 'synchronous_rejection', 18000, index=1, error_code='Local_QueueFull')
        if ending.managed_record:
            journal.add('main', 'managed_out_of_memory', 19000)
        if ending.producer_end:
            journal.add('main', 'producer_end', 121000)
        return journal.bytes() + (b'{"kind":"mem' if ending.torn else b'')


class HeapCase(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.private, self.artifacts = root / 'private', root / 'artifacts'
        self.private.mkdir()
        self.artifacts.mkdir()
        smoke_tests.write_inputs(self.private, self.artifacts, run_id=RUN)
        inputs = json.loads((self.private / 'phase.json').read_text())
        (self.private / 'phase.json').write_text(json.dumps({**inputs, 'scenario': 'K03-heap-limit'}))
        environment = patch.dict(os.environ, {'PARCHWELL_PRIVATE_DIRECTORY': str(self.private), 'PARCHWELL_SCENARIO': 'K03-heap-limit',
                                              'PARCHWELL_ARTIFACT_DIRECTORY': str(self.artifacts), 'PARCHWELL_REPOSITORY': str(REPO)})
        environment.start()
        self.addCleanup(environment.stop)
        self.cluster = Cluster(self.private, self.artifacts)
        instance = phase.Phase()
        instance.run = self.cluster.run
        self.trial_run = trial_module.Smoke(instance, phase.Failure)
        self.trial_run.monotonic = lambda: self.cluster.now
        self.trial_run.sleep = lambda seconds: setattr(self.cluster, 'now', self.cluster.now + max(0, seconds))
        output = patch('sys.stdout')
        output.start()
        self.addCleanup(output.stop)

    def evidence(self):
        self.assertEqual(0, self.trial_run.collect())
        return json.loads((self.artifacts / 'k03-heap-cluster-trial' / 'k03-heap-cluster-trial.json').read_text())

    def cases(self):
        return [trial['case'] for trial in self.evidence()['trials']]

    def statuses(self):
        return {limit['queue_limit_kbytes'] // 1024: limit['status'] for limit in self.evidence()['limits']}


ROUND_1 = ['q224-h40', 'q208-default', 'q208-h46', 'q212-default', 'q212-h47', 'q216-default', 'q216-h47', 'q220-default', 'q220-h48',
           'q224-default', 'q224-h49']


def separating(*limits):
    """An `ending_of` where only the named queue limits separate; elsewhere both trials survive."""
    def found(queue, percent, number):
        if percent == 40:
            return 'managed'
        return 'killed' if percent is None and queue in limits else 'survived'
    return found


class SequenceTests(HeapCase):
    def test_s4_one_separating_limit_runs_four_more_pairs(self):
        self.cluster.ending_of = separating(216)
        self.assertEqual(0, self.trial_run.run())
        self.assertEqual(ROUND_1 + ['q216-default', 'q216-h47'] * 4, self.cases())
        document = self.evidence()
        self.assertEqual(19, len(document['trials']))
        self.assertEqual(list(range(1, 20)), [trial['trial'] for trial in document['trials']])
        self.assertEqual([None] + [1] * 10 + [2, 2, 3, 3, 4, 4, 5, 5], [trial['round'] for trial in document['trials']])
        self.assertEqual('separated', document['outcome'])
        self.assertEqual({208: 'failed', 212: 'failed', 216: 'separated', 220: 'failed', 224: 'failed'}, self.statuses())
        self.assertEqual(5, document['limits'][2]['separating_pairs'])

    def test_s4_no_separating_pair_ends_after_round_1(self):
        self.cluster.ending_of = separating()
        self.assertEqual(0, self.trial_run.run())
        self.assertEqual(ROUND_1, self.cases())
        self.assertEqual('none_separated', self.evidence()['outcome'])

    def test_s4_a_candidate_is_dropped_and_the_next_one_follows(self):
        both = separating(212, 216)
        # Trial 19 is the last lowered trial of 212.
        self.cluster.ending_of = lambda queue, percent, number: 'full_then_killed' if number == 19 else both(queue, percent, number)
        self.assertEqual(0, self.trial_run.run())
        self.assertEqual(27, len(self.cases()))
        self.assertEqual(('failed', 'separated'), (self.statuses()[212], self.statuses()[216]))

    def test_s4_the_trial_limit_leaves_the_third_candidate_unsettled(self):
        three = separating(212, 216, 220)
        self.cluster.ending_of = lambda queue, percent, number: ('full_then_killed' if number in (19, 27)
                                                                 else three(queue, percent, number))
        self.assertEqual(1, self.trial_run.run())
        self.assertEqual(31, len(self.cases()))
        self.assertEqual('unsettled', self.statuses()[220])
        self.assertEqual('unsettled', self.evidence()['outcome'])

    def test_s4_a_default_trial_that_survives_in_round_2_drops_the_limit_before_its_lowered_trial(self):
        one = separating(216)
        self.cluster.ending_of = lambda queue, percent, number: 'survived' if number == 12 else one(queue, percent, number)
        self.trial_run.run()
        self.assertEqual(ROUND_1 + ['q216-default'], self.cases())
        self.assertEqual('failed', self.statuses()[216])

    def test_s4_an_invalid_trial_of_round_1_leaves_its_limit_unsettled(self):
        self.cluster.ending_of = separating()

        def no_warmup(number, ending):  # trial 3 is q208-h46, which otherwise survives beside a surviving default
            ending.warmup = number not in (2, 3)

        self.cluster.change = no_warmup
        self.assertEqual(1, self.trial_run.run())
        self.assertEqual('unsettled', self.statuses()[208])
        self.assertEqual('unsettled', self.evidence()['outcome'])

    def test_s4_the_run_budget_counts_from_after_the_grant_wait(self):
        for used, count in ((9630, 2), (9631, 1)):
            with self.subTest(used=used):
                self.setUp()
                run_trial = self.trial_run.run_trial

                def timed(*arguments):
                    start = self.cluster.now
                    trial = run_trial(*arguments)
                    if arguments[0] == 1:
                        self.cluster.now = start + used
                    elif arguments[0] == 2:
                        self.cluster.now += 100000
                    return trial

                self.trial_run.run_trial = timed
                self.trial_run.run()
                self.assertEqual(count, len(self.cases()))

    def test_s4_the_first_job_waits_600_seconds_for_the_grant(self):
        self.trial_run.run(queue_limits=(208,), rounds=1, oom_trial=False)
        self.assertGreaterEqual(self.when('job_apply')[0], 600)

    def test_s4_each_percent_is_the_smallest_that_leaves_24_mib(self):
        for queue, percent in trial_module.LOWERED.items():
            with self.subTest(queue=queue):
                self.assertEqual(percent, math.ceil((queue + 24) * 100 / 512))

    def when(self, step):
        return [at for at, name, _ in self.cluster.commands if name == step]


class SafetyTests(HeapCase):
    def test_s5_one_refused_verb_starts_nothing_and_waits_for_nothing(self):
        self.cluster.answers['delete'] = 'no'
        self.assertEqual(1, self.trial_run.run())
        self.assertEqual(0, self.cluster.now)
        self.assertEqual([], [name for _, name, _ in self.cluster.commands if name in ('render', 'job_apply', 'policy_apply')])
        document = self.evidence()
        self.assertEqual(([], 'unsettled'), (document['trials'], document['outcome']))

    def test_s6_an_unconfirmed_policy_delete_stops_the_sequence(self):
        self.cluster.undeletable = True
        self.assertEqual(1, self.trial_run.run())
        self.assertEqual(['q224-h40'], self.cases())
        self.assertEqual(['policy_invalid'], self.evidence()['trials'][0]['reasons'])

    def test_s6_a_job_that_may_remain_stops_the_sequence(self):
        self.cluster.fail = {'job_delete'}
        self.trial_run.run()
        self.assertEqual(1, len(self.cases()))

    def test_delete_workload_deletes_the_network_policies_of_the_run(self):
        self.cluster.policies['left'] = {'metadata': {'name': 'left'}}
        self.assertEqual(0, self.trial_run.p.delete_workload())
        self.assertEqual({}, self.cluster.policies)
        self.assertIn('app.kubernetes.io/instance=' + RUN,
                      next(args for _, name, args in self.cluster.commands if name == 'policy_delete'))

    def test_s6_each_failed_step_still_deletes_the_policy_and_the_job(self):
        for step, reason in (('render', 'render_failed'), ('job_apply', 'apply_failed'), ('never_running', 'producer_not_started')):
            with self.subTest(step=step):
                self.setUp()
                if step == 'never_running':
                    self.cluster.pending_polls = 10 ** 6
                else:
                    self.cluster.fail = {step}
                self.trial_run.run(queue_limits=(208,), rounds=1, oom_trial=False)
                names = [name for _, name, _ in self.cluster.commands]
                self.assertEqual((2, 2), (names.count('policy_delete'), names.count('job_delete')))
                trial = self.evidence()['trials'][0]
                self.assertEqual((reason, False, ['not_observed'], None),
                                 (trial['reason'], trial['valid'], trial['reasons'], trial['end_state']))


class ValidityTests(HeapCase):
    def one(self, kind, percent=None, **knobs):
        self.cluster.ending_of = lambda queue, lowered, number: kind

        def change(number, ending):
            for key, value in knobs.items():
                setattr(ending, key, value)

        self.cluster.change = change
        return self.trial_run.run_trial(1, self.trial_run.p.read('phase.json'), 208, percent, 1)

    def check(self, reasons, kind, percent=None, **knobs):
        with self.subTest(kind=kind, percent=percent, **knobs):
            self.setUp()
            trial = self.one(kind, percent, **knobs)
            self.assertEqual(reasons, trial['reasons'])
            self.assertEqual(not reasons, trial['valid'])
            return trial

    def test_s7_end_states(self):
        killed = self.check([], 'killed', torn=True)
        self.assertEqual(('killed', True, False), (killed['end_state'], killed['queue_full'], killed['survived']))
        other = self.check(['end_state_other'], 'killed', torn=False, reason='Error')
        self.assertEqual('other', other['end_state'])
        for record in (True, False):
            managed = self.check([], 'managed', percent=46, managed_record=record)
            self.assertEqual(('managed_oom', record), (managed['end_state'], managed['managed_out_of_memory_record']))
        self.check(['journal_invalid'], 'managed', percent=46, torn=True)
        survived = self.check([], 'survived', percent=46)
        self.assertEqual(('completed', True), (survived['end_state'], survived['survived']))
        quiet = self.check([], 'no_rejection', percent=46)
        self.assertEqual(('completed', False, False), (quiet['end_state'], quiet['queue_full'], quiet['survived']))

    def test_s7_the_journal_times_and_counts(self):
        trial = self.one('full_then_killed')
        self.assertEqual((1, {'Local_QueueFull': 1}, 17000, 17000),
                         (trial['accepted'], trial['rejections'], trial['first_queue_full_ms'], trial['last_record_ms']))
        self.assertEqual(1, trial['memory']['last']['gc_gen2_collections'])

    def test_s7_validity(self):
        self.check(['publisher_failed'], 'killed', oom_kill_after=1)
        self.check(['publisher_failed'], 'killed', publisher_exit=1)
        self.check(['warmup_missing'], 'killed', warmup=False)
        self.check(['delivered'], 'killed', window_delivery=True)
        self.check(['cgroup_mismatch'], 'killed', memory_max=512 * MIB - 1)
        self.check(['queue_limit_mismatch'], 'killed', queue_setting='1048576')
        self.check(['heap_limit_mismatch'], 'survived', percent=46, gc_environment={})
        self.check(['heap_limit_mismatch'], 'killed', gc_environment={'DOTNET_GCgen0size': '0x1'})
        expected = 512 * MIB * 49 // 100
        self.assertEqual(263066746, expected)
        self.check([], 'survived', percent=49, heap_bytes=expected - MIB)
        self.check(['heap_limit_mismatch'], 'survived', percent=49, heap_bytes=expected - MIB - 1)

    def test_s7_a_late_policy_is_invalid_and_one_at_120_seconds_is_not(self):
        # The one poll that does not see the producer is at 0, the next sees it at 2, and the policy is applied 60 s later.
        for takes, elapsed, reasons in ((58, 120, []), (59, 121, ['policy_invalid'])):
            with self.subTest(elapsed=elapsed):
                self.setUp()
                self.cluster.apply_takes = takes
                trial = self.one('killed')
                self.assertEqual((elapsed, reasons), (trial['policy']['apply_elapsed_seconds'], trial['reasons']))


class EvidenceTests(HeapCase):
    TOP = {'dialect', 'schema_version', 'run_id', 'source_commit', 'scenario', 'bounds', 'permissions', 'outcome', 'limits', 'trials'}
    TRIAL = {'trial', 'case', 'round', 'queue_limit_kbytes', 'heap_limit_percent', 'job', 'outcome', 'reason', 'valid', 'reasons',
             'end_state', 'queue_full', 'survived', 'policy', 'pod', 'containers', 'publication', 'accepted', 'rejections',
             'first_queue_full_ms', 'last_record_ms', 'managed_out_of_memory_record', 'client_errors', 'registration', 'memory'}

    def files(self):
        directory = self.artifacts / 'k03-heap-cluster-trial'
        return [(directory / f'k03-heap-cluster-trial.{kind}').read_text() for kind in ('json', 'md')]

    def test_s8_a_full_run_has_closed_keys_and_no_namespace_or_address(self):
        self.trial_run.run()
        document = self.evidence()
        self.assertEqual(self.TOP, set(document))
        self.assertEqual({'queue_limit_kbytes', 'heap_limit_percent', 'status', 'separating_pairs'}, set(document['limits'][0]))
        for trial in document['trials']:
            self.assertEqual(self.TRIAL, set(trial))
        self.assertEqual(set(trial_module.heap.REGISTRATION_KEYS), set(document['trials'][0]['registration']))
        self.assertEqual(set(trial_module.heap.MEMORY_KEYS), set(document['trials'][0]['memory']['last']))
        self.assertEqual(600, document['bounds']['grant_wait_seconds'])
        text, table = self.files()
        for content in (text, table):
            self.assertNotIn('synthetic', content)
            self.assertNotIn(smoke_tests.ADDRESS, content)
        self.assertIn('| 1 | q224-h40 | - | yes | managed_oom | no | no |', table)
        self.assertIn('Queue limit 212992 KiB against 46 percent: separated, 5 separating pairs', table)
        self.assertTrue(table.endswith('Outcome: separated\n'))

    def test_s8_a_cut_off_run_and_a_missing_run_still_write_both_files(self):
        self.trial_run.run()
        state = self.trial_run.p.state()
        state[trial_module.STATE_KEY]['trials'] = state[trial_module.STATE_KEY]['trials'][:5]
        self.trial_run.p.save_state(state)
        document = self.evidence()
        self.assertEqual((5, 'unsettled'), (len(document['trials']), document['outcome']))
        del state[trial_module.STATE_KEY]
        self.trial_run.p.save_state(state)
        document = self.evidence()
        self.assertEqual(([], 'unsettled'), (document['trials'], document['outcome']))
        self.assertIn('Outcome: unsettled', self.files()[1])


if __name__ == '__main__':
    unittest.main()
