"""Synthetic tests of the K02 CPU smoke (plan k02-cpu-smoke, pull request 2): a scripted command runner and a fake clock.

The scripted world answers the record listing, the pod, Job and collect commands as a function of the fake clock. Fake time zero of a
trial is the moment its witness Job is applied. Offline only; the synthetic run ID is smoke1.
"""
import contextlib
import importlib.machinery
import importlib.util
import io
import json
import os
import re
import sys
import time
import types
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_consumer_repeat as base  # noqa: E402  (its Fake, fixtures and setUp; its test class is not imported by name)
import test_phase as shared  # noqa: E402

REPO = Path(__file__).resolve().parents[4]
phase = shared.phase
SPEC = importlib.util.spec_from_file_location('k02_cpu_smoke', REPO / 'infra/scripts/phase/k02_cpu_smoke.py')
k02 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(k02)

START = base.START
RUN = 'smoke1'
ORIGIN = datetime(2026, 12, 15, 9, 0, 0, tzinfo=timezone.utc)  # the fake clock reads START at this UTC time
LIFECYCLE = 'infra/scripts/lifecycle/lifecycle.sh'
TOP_KEYS = ['bounds', 'configuration', 'consumer_storage_access', 'dialect', 'run_id', 'scenario', 'schema_version', 'source_commit', 'trials']
BOUND_KEYS = ['final_read_cap_seconds', 'limits_millicores', 'member_end_cap_seconds', 'poll_interval_seconds', 'readiness_cap_seconds',
              'row_limit', 'run_budget_seconds', 'trial_worst_case_seconds', 'trials']
TRIAL_KEYS = ['loadgen', 'members', 'outcome', 'readiness', 'reason', 'subject_cpu_limit_millicores', 'subject_job', 'trial', 'witness_job']
MEMBER_KEYS = ['completion_receipt', 'consumer_errors', 'container', 'job_end', 'node', 'partition_events', 'pod', 'pod_phase', 'pod_reason',
               'pod_uid', 'processed', 'record_read', 'registration', 'resource']
REGISTRATION = {'cgroup_v2': True, 'cpu_max': '40000 100000', 'memory_max': '4294967296', 'processor_count': 1,
                'thread_pool_min_worker_threads': 1, 'thread_pool_max_worker_threads': 32767}
LOADGEN_START, LOADGEN_END = '2026-12-15T10:00:00Z', '2026-12-15T10:02:40Z'


def iso(offset):
    """The UTC time, as the module stamps it, of the fake clock reading START + offset."""
    return k02.stamp(ORIGIN + timedelta(seconds=offset))


def line(kind, sequence, **fields):
    return json.dumps({'schema_version': 1, 'kind': kind, 'instance_id': 'x', 'row_sequence': sequence, **fields}) + '\n'


def resource(sequence, usage, periods, throttled, throttled_usec, offset=0):
    return line('resource', sequence, usage_usec=usage, nr_periods=periods, nr_throttled=throttled, throttled_usec=throttled_usec,
                event_utc=iso(offset))


def processed(sequence, started, ended):
    return line('processed', sequence, processing_started_utc=started, processing_ended_utc=ended, partition=1, offset=sequence)


def pod_object(name, state, phase_name='Running', reason=None):
    """A pod as `kubectl get pods -o json` prints it. `state` is the container state object, or None for a pod with no container status."""
    status = {'phase': phase_name}
    if reason is not None:
        status['reason'] = reason
    if state is not None:
        status['containerStatuses'] = [{'name': 'enrichment-consumer', 'state': state}]
    return {'metadata': {'name': name, 'uid': 'uid-' + name}, 'spec': {'nodeName': 'n1'}, 'status': status}


RUNNING = {'running': {'startedAt': '2026-12-15T09:59:00Z'}}
COMPLETED = {'terminated': {'exitCode': 0, 'reason': 'Completed', 'startedAt': '2026-12-15T09:59:00Z', 'finishedAt': '2026-12-15T10:06:00Z'}}


class World:
    """The records and pods of the two members, as a function of the fake clock. Offsets are seconds after the trial's witness apply."""
    def __init__(self):
        self.ready = 20  # both members hold their assignments from this offset on; None means never
        self.rows = {'subject': [], 'witness': []}  # extra row lines, visible once the members are ready
        self.completion = {'subject': True, 'witness': True}
        self.registration = dict(REGISTRATION)
        self.collected = {}  # Job -> the pod objects collect-job writes to pods.json; absent means the default
        self.times = {}  # trial -> witness apply time in seconds after the fake clock's START

    @staticmethod
    def pod(number, role):
        return f'{RUN}-c0-r{number}-consumer-{role}-' + ('aaaaa' if role == 'subject' else 'bbbbb')

    def registration_of(self, number, role, now):
        pod = self.pod(number, role)
        return {'kind': 'consumer_registration', 'pod_name': pod, 'pod_uid': 'uid-' + pod, 'node_name': 'n1', 'registered_utc': iso(now - 1),
                'effective_settings': {}, **self.registration}

    def visible(self, number, now):
        """directory -> (registration, record text or None, completion present) of the members registered at fake time now."""
        zero = self.times.get(number)
        if zero is None or now - START < zero + 1:
            return {}
        found = {}
        for role, partitions in (('subject', range(16)), ('witness', range(16, 32))):
            rows = ''
            if self.ready is not None and now - START >= zero + self.ready:
                rows = line('partition_event', 1, event='assigned', partitions=list(partitions), event_utc=iso(zero + self.ready))
                if now - START >= zero + self.ready + 30:  # the extra rows come after the readiness polls have stopped
                    rows += ''.join(self.rows[role])
            found[self.pod(number, role)] = (self.registration_of(number, role, now), rows or None, self.completion[role] and bool(rows))
        return found

    def pods_json(self, job):
        """The pods.json that collect-job writes for a Job."""
        if job in self.collected:
            return {'items': self.collected[job]}
        if job.endswith('-loadgen'):
            return {'items': [{'metadata': {'name': job + '-xyz', 'uid': 'uid-load'}, 'status': {'phase': 'Succeeded', 'containerStatuses': [
                {'name': 'loadgen', 'state': {'terminated': {'exitCode': 0, 'startedAt': LOADGEN_START, 'finishedAt': LOADGEN_END}}}]}}]}
        number = int(re.search(r'-r([0-9])-consumer-', job).group(1))
        return {'items': [pod_object(self.pod(number, job.rsplit('-', 1)[1]), COMPLETED, 'Succeeded')]}


class SmokeFake(base.Fake):
    """The consumer fake plus the record listing, pod and collect commands of the smoke."""
    def __init__(self, test):
        super().__init__(test)
        self.delete_codes = {}  # Job -> exit code of `kubectl delete job`
        self.apply_failures = lambda job, count: False
        self.pods_empty = set()  # Jobs whose pod list is empty
        self.wait_codes = {}  # Job -> exit code of wait-job
        self.waits = []  # (Job, seconds, timeout, fake time) of every member wait

    def __call__(self, instance, args, seconds, output=None, maximum=4 * 1024 * 1024):
        args = list(map(str, args))
        test, world = self.test, self.test.world
        member = r'-r[0-9]-consumer-(subject|witness)$'
        if args[:4] == ['az', 'storage', 'blob', 'list']:
            self.calls.append((tuple(args), seconds, test.now))
            prefix = args[args.index('--prefix') + 1]
            number = int(re.search(r'/r([0-9])/consumer/$', prefix).group(1))
            names = []
            for directory, (registration, rows, completion) in sorted(world.visible(number, test.now).items()):
                names.append(prefix + directory + '/registration.json')
                self.blobs[names[-1]] = json.dumps(registration).encode()
                if rows is not None:
                    names.append(prefix + directory + '/record/000000.jsonl')
                    self.blobs[names[-1]] = rows.encode()
                if completion:
                    names.append(prefix + directory + '/completion.json')
                    self.blobs[names[-1]] = b'{}\n'
            Path(output).write_bytes(json.dumps([{'name': name} for name in names]).encode())
            return 0
        if args[:2] == ['kubectl', 'apply']:
            job = Path(args[3]).stem.removeprefix('rendered-')
            if re.search(member, job):
                self.applies = getattr(self, 'applies', {})
                count = self.applies[job] = self.applies.get(job, 0) + 1
                if job.endswith('witness'):
                    world.times[int(re.search(r'-r([0-9])-consumer-', job).group(1))] = test.now - START
                if self.apply_failures(job, count):
                    self.calls.append((tuple(args), seconds, test.now))
                    return 1
            return super().__call__(instance, args, seconds, output, maximum)
        if args[:3] == ['kubectl', 'delete', 'job'] and re.search(member, args[3]):
            self.calls.append((tuple(args), seconds, test.now))
            return self.delete_codes.get(args[3], 0)
        if args[:3] == ['kubectl', 'get', 'pods'] and re.search(member, args[6].removeprefix('job-name=')):
            job = args[6].removeprefix('job-name=')
            self.calls.append((tuple(args), seconds, test.now))
            if Path(output).name.startswith('confirm-'):
                content = {'items': []}
            else:
                number = int(re.search(r'-r([0-9])-consumer-', job).group(1))
                items = [] if job in self.pods_empty else [pod_object(world.pod(number, job.rsplit('-', 1)[1]), RUNNING)]
                content = {'items': items}
            Path(output).write_bytes(json.dumps(content).encode())
            return 0
        if args[:3] == ['bash', LIFECYCLE, 'wait-job'] and re.search(member, args[3]):
            self.waits.append((args[3], int(args[4]), seconds, test.now))
            for hook in self.hooks:
                hook(args)
            self.calls.append((tuple(args), seconds, test.now))
            test.now += 60  # a member Job runs for a while, so the extra rows of the world are visible at the final read
            return self.wait_codes.get(args[3], 0)
        if args[:3] == ['bash', LIFECYCLE, 'collect-job']:
            self.calls.append((tuple(args), seconds, test.now))
            directory = test.artifacts / args[3]
            directory.mkdir(parents=True, exist_ok=True)
            (directory / 'pods.json').write_text(json.dumps(world.pods_json(args[3])))
            return 0
        return super().__call__(instance, args, seconds, output, maximum)


class SmokeTestCase(unittest.TestCase):
    def setUp(self):
        base.ConsumerRepeatTests.setUp(self)  # the consumer fixtures: a prepared phase with private and artifact directories
        state = json.loads((self.private / 'phase.json').read_text())
        state.update(run_id=RUN, scenario='K02', phase='C0', configuration='C0')
        (self.private / 'phase.json').write_text(json.dumps(state))
        os.environ['PARCHWELL_SCENARIO'] = 'K02'
        self.run_id = RUN
        self.world = World()
        self.fake = SmokeFake(self)
        self.smoke = k02.Smoke(phase.Phase(), phase.Failure)

    def main(self, *argv):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return phase.main(list(argv))

    def sleep(self, seconds):
        self.now += seconds

    def utc(self):
        return ORIGIN + timedelta(seconds=self.now - START)

    def mocked(self):
        stack = contextlib.ExitStack()
        stack.enter_context(patch.object(phase.Phase, 'run', autospec=True, side_effect=self.fake))
        stack.enter_context(patch.object(phase.Phase, 'sleep', side_effect=self.sleep))
        stack.enter_context(patch.object(time, 'monotonic', side_effect=lambda: self.now))
        stack.enter_context(patch.object(k02.Smoke, 'utcnow', side_effect=self.utc))
        return stack

    def run_smoke(self):
        with self.mocked():
            return self.smoke.run()

    def collect(self):
        with self.mocked():
            return self.smoke.collect()

    def saved(self):
        return json.loads((self.artifacts / 'phase-status.json').read_text())

    def trials(self):
        return self.saved()['k02_cpu_smoke']['trials']

    def evidence(self):
        return json.loads((self.artifacts / 'k02-cpu-smoke' / 'k02-cpu-smoke.json').read_text())

    def job(self, mode, number):
        return phase.job_name(RUN, 'C0', mode, number)

    def calls(self, *verb):
        return [call for call in self.fake.calls if call[0][:len(verb)] == verb]

    def applied(self):
        """The member Jobs `kubectl apply` was called for, in order."""
        return [Path(call[0][3]).stem.removeprefix('rendered-') for call in self.calls('kubectl', 'apply')
                if re.search(r'-consumer-(subject|witness)\.yaml$', call[0][3])]

    def renders(self):
        """The (mode, trial number, subject CPU limit or None) of every member render, in order."""
        found = []
        for args, _, _ in self.fake.calls:
            if args[0] == 'helm':
                values = json.loads(Path(args[-1]).read_text())['runtime']
                if values['mode'] in ('consumer-subject', 'consumer-witness'):
                    found.append((values['mode'], values['repeat'], values.get('consumer_cpu_limit_millicores')))
        return found

    def job_deletes(self):
        return [call[0][3] for call in self.calls('kubectl', 'delete', 'job') if re.search(r'-consumer-(subject|witness)$', call[0][3])]

    def check_job(self, attempt):
        return phase.job_name(RUN, 'C0', 'consumer-storage-check', attempt)


class ValuesTests(SmokeTestCase):
    def runtime(self, mode, **keywords):
        return phase.Phase().values(mode, 1, **keywords)['runtime']

    def test_s1_the_limit_is_set_for_the_k02_subject_only(self):
        self.assertEqual(400, self.runtime('consumer-subject', subject_cpu_limit_millicores=400)['consumer_cpu_limit_millicores'])

    def test_s1_a_witness_or_another_scenario_is_refused_by_values_and_render(self):
        with self.assertRaises(phase.Failure) as caught:
            self.runtime('consumer-witness', subject_cpu_limit_millicores=400)
        self.assertEqual('subject_cpu_limit_unsupported', str(caught.exception))
        with self.mocked(), self.assertRaises(phase.Failure) as caught:
            phase.Phase().render('consumer-witness', 1, subject_cpu_limit_millicores=400)
        self.assertEqual('subject_cpu_limit_unsupported', str(caught.exception))
        state = json.loads((self.private / 'phase.json').read_text())
        state.update(scenario='C02')
        (self.private / 'phase.json').write_text(json.dumps(state))
        with self.assertRaises(phase.Failure) as caught:
            self.runtime('consumer-subject', subject_cpu_limit_millicores=400)
        self.assertEqual('subject_cpu_limit_unsupported', str(caught.exception))
        with self.mocked(), self.assertRaises(phase.Failure):
            phase.Phase().render('consumer-subject', 1, subject_cpu_limit_millicores=400)

    def test_s1_an_idle_mode_with_a_limit_is_refused_too(self):
        with self.assertRaises(phase.Failure) as caught:
            phase.Phase().values(phase.IDLE_MODE, 1, 'F04', 'C0', subject_cpu_limit_millicores=400)
        self.assertEqual('subject_cpu_limit_unsupported', str(caught.exception))

    def test_s1_without_a_limit_the_values_are_those_of_today(self):
        for scenario, mode in (('K02', 'consumer-witness'), ('C02', 'consumer-subject'), ('K02', 'consumer-subject')):
            state = json.loads((self.private / 'phase.json').read_text())
            state.update(scenario=scenario)
            (self.private / 'phase.json').write_text(json.dumps(state))
            plain = phase.Phase().values(mode, 1)
            self.assertEqual(plain, phase.Phase().values(mode, 1, subject_cpu_limit_millicores=None))
            self.assertNotIn('consumer_cpu_limit_millicores', plain['runtime'])

    def test_k02_is_a_consumer_scenario_with_one_phase(self):
        self.assertEqual({'C0': 'C0'}, phase.SCENARIOS['K02'])
        self.assertEqual('K02', phase.CONSUMER_SCENARIOS[-1])
        self.assertIn('enrichment', phase.Phase().values('consumer-subject', 1)['runtime']['enrichment_image'])

    def test_s10_the_workflow_scenario_is_accepted_and_prepare_stop_and_report_run(self):
        self.assertEqual('K02', phase.scenario())
        self.assertEqual(0, self.main('prepare-stop'))
        os.environ.update(STEP_RESULTS='{}', JOB_STATUS='success', WORKLOAD='false', REQUIRED_STEPS='', PARCHWELL_PHASE='C0')
        self.assertEqual(0, self.main('report'))
        self.assertIn('K02', (self.root / 'summary').read_text().splitlines()[0])


class CommandTests(SmokeTestCase):
    def test_prepare_writes_k02_c0_with_the_k02s_prefix(self):
        os.environ['GITHUB_RUN_ID'] = '123'
        os.environ['GITHUB_RUN_ATTEMPT'] = '1'
        self.assertEqual(0, self.main('prepare-k02-cpu-smoke'))
        exported = dict(entry.split('=', 1) for entry in (self.root / 'env').read_text().splitlines())
        state = json.loads((Path(exported['PARCHWELL_PRIVATE_DIRECTORY']) / 'phase.json').read_text())
        self.assertEqual(('K02', 'C0', 'C0', 'k02s-123-1', 'k02_cpu_smoke', 'smoke'),
                         tuple(state[key] for key in ('scenario', 'phase', 'configuration', 'run_id', 'purpose', 'run_kind')))

    def test_main_dispatch_and_arguments(self):
        class Loader:
            def create_module(self, spec):
                return None

            def exec_module(self, module):
                module.Smoke = lambda p, f: types.SimpleNamespace(prepare=lambda: 11, run=lambda: 1, collect=lambda: 12)

        spec = importlib.machinery.ModuleSpec('parchwell_stub', Loader())
        loaded = []

        def locate(name, path):
            loaded.append(Path(path).name)
            return spec

        with patch.object(importlib.util, 'spec_from_file_location', side_effect=locate):
            self.assertEqual(1, self.main('run-k02-cpu-smoke'))
            self.assertEqual(11, self.main('prepare-k02-cpu-smoke'))
            self.assertEqual(12, self.main('collect-k02-cpu-smoke'))
            for command in ('prepare', 'run', 'collect'):
                self.assertEqual(2, self.main(command + '-k02-cpu-smoke', 'x'))
            self.assertEqual(['k02_cpu_smoke.py'] * 3, loaded)


class StorageTests(SmokeTestCase):
    FAILED = 'consumer_storage_check result=failed cause=Azure.RequestFailedException(status=403)\n'

    def fail_attempts(self, count=40):
        for attempt in range(1, count + 1):
            self.fake.responses[('bash', LIFECYCLE, 'wait-job', self.check_job(attempt), '120')] = (1, '')
            self.fake.logs[self.check_job(attempt)] = self.FAILED

    def test_s3_not_ready_skips_all_trials(self):
        self.fail_attempts()
        self.assertEqual(1, self.run_smoke())
        trials = self.trials()
        self.assertEqual([1, 2, 3, 4], [trial['trial'] for trial in trials])
        for number, trial in enumerate(trials, 1):
            self.assertEqual(('not_attempted', 'consumer_storage_access_not_ready', self.job('consumer-subject', number),
                              self.job('consumer-witness', number)),
                             (trial['outcome'], trial['reason'], trial['subject_job'], trial['witness_job']))
            self.assertEqual(sorted(TRIAL_KEYS), sorted(trial))
        self.assertEqual([], self.renders())
        self.assertEqual([], self.applied())

    def test_s3_a_safety_stop_after_trial_two_skips_trials_three_and_four(self):
        self.fake.delete_codes[self.job('consumer-witness', 2)] = 1
        self.assertEqual(1, self.run_smoke())
        trials = self.trials()
        self.assertEqual(['observed', 'observed', 'not_attempted', 'not_attempted'], [trial['outcome'] for trial in trials])
        self.assertEqual(['safety_stop'] * 2, [trial['reason'] for trial in trials[2:]])
        self.assertFalse([entry for entry in self.renders() if entry[1] > 2])


class TrialTests(SmokeTestCase):
    def test_s2_four_trials_run_in_order_with_the_four_limits_on_the_subject_only(self):
        self.assertEqual(0, self.run_smoke())
        self.assertEqual([(mode, number, limit) for number, limit in ((1, 1500), (2, 400), (3, 200), (4, 100))
                          for mode, limit in (('consumer-subject', limit), ('consumer-witness', None))], self.renders())
        self.assertEqual([self.job(mode, number) for number in (1, 2, 3, 4) for mode in ('consumer-subject', 'consumer-witness')], self.applied())
        self.assertEqual([self.job(mode, number) for number in (1, 2, 3, 4) for mode in ('consumer-subject', 'consumer-witness')],
                         self.job_deletes())
        self.assertEqual([1500, 400, 200, 100], [trial['subject_cpu_limit_millicores'] for trial in self.trials()])

    def test_the_steps_of_a_trial_in_order(self):
        self.assertEqual(0, self.run_smoke())
        order = []
        for call in self.fake.calls:
            words = call[0]
            if not re.search(r'-r1-(consumer-|loadgen)', ' '.join(words)):
                continue
            if words[:2] == ('kubectl', 'apply'):
                order.append(('apply', Path(words[3]).stem.removeprefix('rendered-').rsplit('-', 1)[1]))
            elif words[:3] == ('bash', LIFECYCLE, 'wait-job'):
                order.append(('wait', words[3].rsplit('-', 1)[1]))
            elif words[:3] == ('bash', LIFECYCLE, 'collect-job'):
                order.append(('collect', words[3].rsplit('-', 1)[1]))
            elif words[:3] == ('kubectl', 'delete', 'job') and 'consumer-' in words[3]:
                order.append(('delete', words[3].rsplit('-', 1)[1]))
        self.assertEqual([('apply', 'subject'), ('apply', 'witness'), ('apply', 'loadgen'), ('wait', 'loadgen'), ('collect', 'loadgen'),
                          ('wait', 'subject'), ('collect', 'subject'), ('wait', 'witness'), ('collect', 'witness'),
                          ('delete', 'subject'), ('delete', 'witness')], order)

    def test_the_member_waits_end_900_seconds_after_the_witness_apply(self):
        self.run_smoke()
        zero = self.world.times[1] + START
        job, seconds, timeout, at = self.fake.waits[0]
        self.assertEqual(self.job('consumer-subject', 1), job)
        self.assertEqual(900, seconds + (at - zero))
        self.assertEqual(seconds + 90, timeout)
        self.assertGreaterEqual(self.fake.waits[1][1], 1)

    def test_s4_a_failed_render_stops_the_trial_with_nothing_applied(self):
        job = self.job('consumer-subject', 1)
        self.fake.responses[('helm', 'template', 'parchwell', 'charts/parchwell', '--values', str(self.private / f'values-{job}.json'))] = (1, '')
        self.assertEqual(1, self.run_smoke())
        trial = self.trials()[0]
        self.assertEqual(('not_attempted', 'render_failed', None, None), (trial['outcome'], trial['reason'], trial['readiness'], trial['loadgen']))
        self.assertEqual([('consumer-subject', 1, 1500)], self.renders()[:1])
        self.assertEqual([], [entry for entry in self.renders() if entry[:2] == ('consumer-witness', 1)])
        self.assertEqual([], [applied for applied in self.applied() if applied.endswith('-r1-consumer-subject')])

    def test_s4_a_failed_witness_apply_deletes_both_jobs(self):
        self.fake.apply_failures = lambda job, count: job == self.job('consumer-witness', 1)
        self.run_smoke()
        trial = self.trials()[0]
        self.assertEqual(('not_attempted', 'apply_failed'), (trial['outcome'], trial['reason']))
        self.assertEqual([self.job('consumer-subject', 1), self.job('consumer-witness', 1)], self.job_deletes()[:2])
        self.assertEqual([None, None], [trial['members'][role] for role in ('subject', 'witness')])

    def test_s4_readiness_that_never_comes_is_reported_after_300_seconds_with_no_load(self):
        self.world.ready = None
        self.assertEqual(1, self.run_smoke())
        trial = self.trials()[0]
        self.assertEqual(('not_attempted', 'readiness_not_observed'), (trial['outcome'], trial['reason']))
        self.assertGreaterEqual(trial['readiness']['polls'], 59)
        self.assertTrue(295 <= trial['readiness']['elapsed_seconds'] <= 300)
        self.assertEqual('not_observed', trial['readiness']['outcome'])
        self.assertEqual([], [call for call in self.calls('bash', LIFECYCLE, 'wait-job') if call[0][3].endswith('loadgen')])
        self.assertIsNone(trial['loadgen'])

    def test_s4_a_member_with_no_running_pod_ends_the_trial_and_keeps_the_other(self):
        self.fake.pods_empty.add(self.job('consumer-witness', 1))
        self.assertEqual(1, self.run_smoke())
        trial = self.trials()[0]
        self.assertEqual(('not_attempted', 'pod_not_running'), (trial['outcome'], trial['reason']))
        self.assertEqual(self.world.pod(1, 'subject'), trial['members']['subject']['pod'])
        self.assertIsNone(trial['members']['witness'])
        self.assertIsNone(trial['loadgen'])

    def test_s5_an_exception_in_the_member_wait_still_deletes_and_confirms_both_jobs(self):
        def hook(args):
            if args[3] == self.job('consumer-subject', 1):
                raise RuntimeError('boom')

        self.fake.hooks.append(hook)
        with self.assertRaises(RuntimeError):
            self.run_smoke()
        self.assertEqual([self.job('consumer-subject', 1), self.job('consumer-witness', 1)], self.job_deletes())
        confirms = [call[0][6] for call in self.calls('kubectl', 'get', 'pods') if call[0][6].startswith('job-name=') and 'consumer-' in call[0][6]
                    and call[0][6].endswith(('subject', 'witness'))]
        self.assertGreaterEqual(len(confirms), 2)

    def test_a_load_that_does_not_complete_does_not_end_the_trial(self):
        self.fake.responses[('bash', LIFECYCLE, 'wait-job', self.job('loadgen', 1), '1140')] = (1, '')
        self.assertEqual(0, self.run_smoke())
        trial = self.trials()[0]
        self.assertEqual(('observed', 'failed'), (trial['outcome'], trial['loadgen']['outcome']))

    def test_s11_the_run_budget_skips_a_trial_that_might_not_fit(self):
        for elapsed, expected in ((13000, ['observed'] + ['not_attempted'] * 3), (11790, ['observed'] * 2 + ['not_attempted'] * 2)):
            with self.subTest(elapsed=elapsed):
                self.world = World()
                self.fake = SmokeFake(self)
                self.now = START
                state = self.saved()
                state.pop('k02_cpu_smoke', None)
                state.update(modes=[])
                (self.artifacts / 'phase-status.json').write_text(json.dumps(state))
                original = k02.Smoke.trial

                def trial(smoke, number, phase_state, original=original, elapsed=elapsed):
                    result = original(smoke, number, phase_state)
                    if number == 1:
                        self.now = START + elapsed  # the whole of trial 1 and the storage check took `elapsed` seconds
                    return result

                with patch.object(k02.Smoke, 'trial', trial):
                    self.run_smoke()
                self.assertEqual(expected, [item['outcome'] for item in self.trials()])
                if elapsed == 13000:
                    self.assertEqual({'run_budget_exhausted'}, {item['reason'] for item in self.trials()[1:]})
                    self.assertEqual([('consumer-subject', 1, 1500), ('consumer-witness', 1, None)], self.renders())


class EvidenceTests(SmokeTestCase):
    def fixture(self):
        self.world.rows['subject'] = [
            resource(2, 1000, 0, 0, 0, 1), processed(3, '2026-12-15T09:00:30.000Z', '2026-12-15T09:00:30.200Z'),
            processed(4, '2026-12-15T09:00:31.000Z', '2026-12-15T09:00:31.450Z'), processed(5, '2026-12-15T09:00:32.000Z', '2026-12-15T09:00:32.800Z'),
            line('partition_event', 6, event='revoked', partitions=[1], event_utc=iso(40)),
            line('consumer_error', 7, source='error_handler', error_code=-185, is_fatal=False, event_utc=iso(41)),
            line('consumer_error', 8, source='error_handler', error_code=-185, is_fatal=False, event_utc=iso(42)),
            line('consumer_error', 9, source='error_handler', error_code=25, is_fatal=True, event_utc=iso(43)),
            resource(10, 41000, 40, 30, 900000, 60)]
        self.world.rows['witness'] = [resource(2, 500, 0, 0, 0, 1), resource(3, 900, 0, 0, 0, 90)]

    def test_s6_an_observed_trial_with_every_key(self):
        self.fixture()
        self.assertEqual(0, self.run_smoke())
        self.assertEqual(0, self.collect())
        document = self.evidence()
        self.assertEqual(sorted(TOP_KEYS), sorted(document))
        self.assertEqual(sorted(BOUND_KEYS), sorted(document['bounds']))
        self.assertEqual(('k02_cpu_smoke', 1, RUN, 'K02', 'C0'), tuple(document[key] for key in ('dialect', 'schema_version', 'run_id', 'scenario', 'configuration')))
        self.assertEqual({'trials': 4, 'limits_millicores': [1500, 400, 200, 100], 'readiness_cap_seconds': 300, 'poll_interval_seconds': 5,
                          'member_end_cap_seconds': 900, 'final_read_cap_seconds': 300, 'trial_worst_case_seconds': 4410,
                          'run_budget_seconds': 16200, 'row_limit': 64}, document['bounds'])
        self.assertEqual('ready', document['consumer_storage_access']['outcome'])
        trial = document['trials'][0]
        self.assertEqual(sorted(TRIAL_KEYS), sorted(trial))
        self.assertEqual({'outcome': 'ready', 'polls': 5, 'elapsed_seconds': 20, 'last_condition': 'ready'}, trial['readiness'])
        self.assertEqual({'outcome': 'complete', 'started_at': LOADGEN_START, 'finished_at': LOADGEN_END}, trial['loadgen'])
        subject = trial['members']['subject']
        self.assertEqual(sorted(MEMBER_KEYS), sorted(subject))
        self.assertEqual((self.world.pod(1, 'subject'), 'uid-' + self.world.pod(1, 'subject'), 'n1'), (subject['pod'], subject['pod_uid'], subject['node']))
        self.assertEqual(REGISTRATION, subject['registration'])
        self.assertIsNone(subject['record_read'])
        self.assertEqual({'rows': 2, 'first': {'event_utc': iso(1), 'usage_usec': 1000, 'nr_periods': 0, 'nr_throttled': 0, 'throttled_usec': 0},
                          'last': {'event_utc': iso(60), 'usage_usec': 41000, 'nr_periods': 40, 'nr_throttled': 30, 'throttled_usec': 900000}},
                         subject['resource'])
        self.assertEqual({'rows': 3, 'duration_microseconds_min': 200000, 'duration_microseconds_max': 800000}, subject['processed'])
        self.assertEqual({'assigned': 1, 'revoked': 1, 'lost': 0}, subject['partition_events'])
        self.assertEqual({'rows': 3, 'fatal_rows': 1, 'codes': [-185, 25]}, subject['consumer_errors'])
        self.assertEqual((True, 'complete', {'state': 'terminated', 'reason': 'Completed', 'exit_code': 0}, 'Succeeded', None),
                         (subject['completion_receipt'], subject['job_end'], subject['container'], subject['pod_phase'], subject['pod_reason']))
        witness = trial['members']['witness']
        self.assertEqual((0, 2, None), (witness['processed']['rows'], witness['resource']['rows'], witness['processed']['duration_microseconds_min']))
        for other in document['trials'][1:]:
            self.assertEqual(sorted(TRIAL_KEYS), sorted(other))

    def test_s6_an_evicted_pod_has_no_container(self):
        self.world.collected[self.job('consumer-subject', 1)] = [pod_object(self.world.pod(1, 'subject'), None, 'Failed', 'Evicted')]
        self.run_smoke()
        self.collect()
        subject = self.evidence()['trials'][0]['members']['subject']
        self.assertEqual((None, 'Failed', 'Evicted'), (subject['container'], subject['pod_phase'], subject['pod_reason']))

    def test_a_missing_pods_json_or_registration_gives_nulls(self):
        self.world.registration = {}
        self.world.collected[self.job('consumer-witness', 1)] = []
        self.run_smoke()
        self.collect()
        members = self.evidence()['trials'][0]['members']
        self.assertEqual([None, None], [members[role]['registration'] for role in ('subject', 'witness')])
        self.assertEqual((None, None, None), (members['witness']['container'], members['witness']['pod_phase'], members['witness']['pod_reason']))

    def test_s7_a_malformed_resource_row_makes_the_read_row_invalid(self):
        self.world.rows['subject'] = [resource(2, 1000, 0, 0, 0, 1),
                                      line('resource', 3, usage_usec=2000, nr_periods=1, nr_throttled='4', throttled_usec=0, event_utc=iso(5))]
        self.world.rows['witness'] = [line('processed', 2, processing_started_utc='not a time', processing_ended_utc=iso(5))]
        self.assertEqual(0, self.run_smoke())
        self.collect()
        members = self.evidence()['trials'][0]['members']
        self.assertEqual(['row_invalid', 'row_invalid'], [members[role]['record_read'] for role in ('subject', 'witness')])
        self.assertEqual(1, members['subject']['resource']['rows'])  # the rows before the bad row are kept
        self.assertEqual(1, members['subject']['partition_events']['assigned'])

    def test_a_resource_row_with_a_missing_counter_is_invalid(self):
        self.world.rows['subject'] = [line('resource', 2, usage_usec=1, nr_periods=1, nr_throttled=0, event_utc=iso(5))]
        self.run_smoke()
        self.collect()
        self.assertEqual('row_invalid', self.evidence()['trials'][0]['members']['subject']['record_read'])

    def test_null_counters_are_kept_as_null(self):
        self.world.rows['subject'] = [line('resource', 2, usage_usec=5, nr_periods=None, nr_throttled=None, throttled_usec=None, event_utc=iso(5))]
        self.run_smoke()
        self.collect()
        member = self.evidence()['trials'][0]['members']['subject']
        self.assertIsNone(member['record_read'])
        self.assertEqual({'event_utc': iso(5), 'usage_usec': 5, 'nr_periods': None, 'nr_throttled': None, 'throttled_usec': None},
                         member['resource']['first'])

    def test_a_failed_listing_in_the_final_read_gives_list_failed_and_empty_values(self):
        original = k02.Smoke.read_record

        def read(smoke, prefix, tag):
            return ('list_failed', {}) if tag.endswith('-final') else original(smoke, prefix, tag)

        with patch.object(k02.Smoke, 'read_record', read):
            self.run_smoke()
        self.collect()
        for role in ('subject', 'witness'):
            member = self.evidence()['trials'][0]['members'][role]
            self.assertEqual(('list_failed', None, 0, False), (member['record_read'], member['registration'], member['resource']['rows'],
                                                               member['completion_receipt']))

    def test_the_final_read_is_cut_at_300_seconds(self):
        deadlines = []
        original = k02.Smoke.read_record

        def read(smoke, prefix, tag):
            if tag.endswith('-final'):
                deadlines.append(smoke.p.command_deadline - self.now)
            return original(smoke, prefix, tag)

        with patch.object(k02.Smoke, 'read_record', read):
            self.run_smoke()
        self.assertEqual([300] * 4, deadlines)

    def test_lists_are_cut_to_the_row_limit(self):
        self.run_smoke()
        state = self.saved()
        saved = state['k02_cpu_smoke']['trials'][0]
        saved['members']['subject']['consumer_errors']['codes'] = list(range(100))
        saved['members']['subject']['record_read'] = 'nonsense'
        saved['members']['witness']['container'] = {'state': 'bogus', 'reason': None, 'exit_code': None}
        saved['reason'], saved['outcome'] = 'bogus', 'not_attempted'
        saved['extra'] = 'dropped'
        (self.artifacts / 'phase-status.json').write_text(json.dumps(state))
        self.collect()
        trial = self.evidence()['trials'][0]
        self.assertEqual(list(range(64)), trial['members']['subject']['consumer_errors']['codes'])
        self.assertIsNone(trial['members']['subject']['record_read'])
        self.assertIsNone(trial['members']['witness']['container']['state'])
        self.assertEqual('run_not_started', trial['reason'])
        self.assertNotIn('extra', trial)

    def test_collect_without_a_run_writes_four_trials_not_started(self):
        self.assertEqual(0, self.collect())
        document = self.evidence()
        self.assertIsNone(document['consumer_storage_access'])
        self.assertEqual([('not_attempted', 'run_not_started')] * 4, [(trial['outcome'], trial['reason']) for trial in document['trials']])

    def test_collect_returns_1_when_it_cannot_write(self):
        (self.artifacts / 'k02-cpu-smoke').write_text('a file where the directory goes')
        self.assertEqual(1, self.collect())


class ExitStatusTests(SmokeTestCase):
    def test_s8_throttling_a_lost_partition_and_errors_are_findings_and_give_0(self):
        self.world.rows['subject'] = [resource(2, 41000, 40, 30, 900000, 60),
                                      line('partition_event', 3, event='lost', partitions=[1], event_utc=iso(50)),
                                      line('consumer_error', 4, source='error_handler', error_code=-185, is_fatal=True, event_utc=iso(51))]
        self.assertEqual(0, self.run_smoke())
        self.assertEqual(['observed'] * 4, [trial['outcome'] for trial in self.trials()])
        self.collect()
        subject = self.evidence()['trials'][0]['members']['subject']
        self.assertEqual((1, 30, 1), (subject['partition_events']['lost'], subject['resource']['last']['nr_throttled'],
                                      subject['consumer_errors']['fatal_rows']))

    def test_s8_one_not_attempted_trial_gives_1(self):
        self.assertEqual(1, k02.exit_status([{'outcome': 'observed'}, {'outcome': 'not_attempted'}]))
        self.assertEqual(0, k02.exit_status([{'outcome': 'observed'}] * 4))


if __name__ == '__main__':
    unittest.main()
