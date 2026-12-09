"""Synthetic tests of the C14 fencing smoke (plan c14-fencing-smoke, pull request 2): a scripted command runner and a fake clock.

The scripted world answers the record listing, the pod, Job and log commands as a function of the fake clock. Fake time zero of a
trial is the moment its witness Job is applied. Offline only; the synthetic run ID is smoke1.
"""
import contextlib
import importlib.machinery
import importlib.util
import io
import json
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
SPEC = importlib.util.spec_from_file_location('c14_fencing_smoke', REPO / 'infra/scripts/phase/c14_fencing_smoke.py')
c14 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(c14)

START = base.START
RUN = 'smoke1'
ORIGIN = datetime(2026, 12, 1, 10, 0, 0, tzinfo=timezone.utc)  # the fake clock reads START at this UTC time
TOP_KEYS = ['bounds', 'configuration', 'consumer_storage_access', 'dialect', 'run_id', 'scenario', 'schema_version', 'source_commit',
            'subject_session_timeout_ms', 'trials', 'witness_session_timeout_ms']
BOUND_KEYS = ['deadline_after_subject_apply_seconds', 'delay_after_ready_seconds', 'observation_cap_seconds', 'poll_interval_seconds',
              'readiness_cap_seconds', 'settle_seconds', 'trials']
TRIAL_KEYS = ['fenced', 'fidelity', 'first_fatal', 'kip345_notices', 'member_count', 'members', 'new_pod', 'observation', 'outcome',
              'overlap_applied_at', 'overlap_assigned', 'overlap_fatal', 'overlap_job', 'overlap_to_first_fatal_seen_seconds',
              'pre_overlap_check', 'readiness', 'reason', 'subject_job', 'survivor_holds_first_partitions', 'trial', 'witness_job', 'witness_rebalanced']
OBSERVATION_KEYS = ['ended_at', 'end_reason', 'first_ended_seen_at', 'first_fatal_seen_at', 'first_running_at_end', 'overlap_assigned_seen_at',
                    'overlap_ended_seen_at', 'overlap_fatal_seen_at', 'overlap_registered_seen_at', 'overlap_running_at_end', 'polls',
                    'witness_event_seen_at']
MEMBER_KEYS = ['consumer_errors', 'container', 'debug', 'fatal_error_codes', 'group_instance_id', 'kip345_notices', 'log_read', 'log_truncated',
               'node', 'partition_events', 'pod', 'pod_uid', 'readiness_row', 'registered_utc', 'rows_truncated', 'session_timeout_ms']
KIP345_LINE = 'Broker does not support KIP-345 (requires Apache Kafka >= v2.3.0): consumer configuration `group.instance.id` will not take effect'


def iso(offset):
    """The UTC time, as the module stamps it, of the fake clock reading START + offset."""
    return c14.stamp(ORIGIN + timedelta(seconds=offset))


def line(kind, sequence, **fields):
    return json.dumps({'schema_version': 1, 'kind': kind, 'instance_id': 'x', 'row_sequence': sequence, **fields}) + '\n'


def pod_object(name, terminated=False, deletion=None, exit_code=1, phase_name='Running'):
    """A pod as `kubectl get pods -o json` prints it."""
    state = ({'terminated': {'exitCode': exit_code, 'finishedAt': '2026-12-01T10:00:51Z', 'startedAt': '2026-12-01T09:59:00Z', 'reason': 'Error'}}
             if terminated else {'running': {'startedAt': '2026-12-01T09:59:00Z'}})
    metadata = {'name': name, 'uid': 'uid-' + name}
    if deletion:
        metadata.update(deletionTimestamp=deletion, deletionGracePeriodSeconds=30)
    return {'metadata': metadata, 'spec': {'nodeName': 'n1'},
            'status': {'phase': phase_name, 'containerStatuses': [{'name': 'enrichment-consumer', 'state': state}]}}


class World:
    """The records and pods of the members, as a function of the fake clock. Offsets are seconds after the trial's witness apply (its time
    zero), except the `after overlap` ones, which count from the overlap apply."""
    def __init__(self):
        self.ready = 20  # both members hold their assignments from this offset on; None means never
        self.first_partitions = list(range(16))
        self.witness_partitions = list(range(16, 32))
        self.overlap_partitions = list(range(16))
        self.witness_registers = True
        self.overlap_registers = True
        self.overlap_assigned = 10  # seconds after the overlap apply, or None for never
        self.first_fatal = None  # seconds after the overlap apply at which the first subject writes a fatal consumer_error row
        self.overlap_fatal = None
        self.fatal_code = 82
        self.first_end = None  # seconds after the overlap apply at which the first subject's container terminates
        self.overlap_end = None
        self.extra_witness = []  # (offset, row line) pairs
        self.extra_first = []  # (seconds after the overlap apply, row line) pairs
        self.times = {}  # trial -> {'zero', 'overlap'} in seconds after the fake clock's START

    @staticmethod
    def pods(number):
        stem = f'{RUN}-c1-r{number}-consumer-'
        return stem + 'subject-aaaaa', stem + 'witness-bbbbb', stem + 'overlap-ccccc'

    def applied(self, job, now):
        number, role = int(re.search(r'-r([0-9])-consumer-', job).group(1)), job.rsplit('-', 1)[1]
        times = self.times.setdefault(number, {})
        if role == 'witness':
            times['zero'] = now - START
        elif role == 'overlap':
            times['overlap'] = now - START

    @staticmethod
    def settings(subject):
        return {'group.instance.id': 'c06-subject' if subject else 'c06-witness', 'session.timeout.ms': '120000' if subject else '30000', 'debug': 'cgrp'}

    def registration(self, pod, subject, now):
        return {'kind': 'consumer_registration', 'pod_name': pod, 'pod_uid': 'uid-' + pod, 'node_name': 'n1', 'registered_utc': iso(now - 1),
                'effective_settings': self.settings(subject)}

    def error(self, code, now):
        return line('consumer_error', 2, source='error_handler', error_code=code, is_fatal=True, event_utc=iso(now), reason='text that must not be kept')

    def visible(self, number, now):
        """directory -> (registration, record text or None) of the members registered at fake time now."""
        now -= START
        times = self.times.get(number, {})
        zero, overlap = times.get('zero'), times.get('overlap')
        if zero is None:
            return {}
        first, witness, third = self.pods(number)
        found = {}
        if now >= zero + 1:
            rows = ''
            if self.ready is not None and now >= zero + self.ready - 2:
                rows += line('partition_event', 1, event='assigned', partitions=self.first_partitions, event_utc=iso(zero + self.ready - 2))
            if overlap is not None and self.first_fatal is not None and now >= overlap + self.first_fatal:
                rows += self.error(self.fatal_code, overlap + self.first_fatal)
            rows += ''.join(text for offset, text in self.extra_first if overlap is not None and now >= overlap + offset)
            found[first] = (self.registration(first, True, now), rows or None)
            if self.witness_registers:
                rows = ''
                if self.ready is not None and now >= zero + self.ready - 1:
                    rows += line('partition_event', 1, event='assigned', partitions=self.witness_partitions, event_utc=iso(zero + self.ready - 1))
                rows += ''.join(text for offset, text in self.extra_witness if now >= zero + offset)
                found[witness] = (self.registration(witness, False, now), rows or None)
        if overlap is not None and self.overlap_registers and now >= overlap + 1:
            rows = ''
            if self.overlap_assigned is not None and now >= overlap + self.overlap_assigned:
                rows += line('partition_event', 1, event='assigned', partitions=self.overlap_partitions, event_utc=iso(overlap + self.overlap_assigned))
            if self.overlap_fatal is not None and now >= overlap + self.overlap_fatal:
                rows += self.error(self.fatal_code, overlap + self.overlap_fatal)
            found[third] = (self.registration(third, True, now), rows or None)
        return found

    def ended(self, number, role, now):
        end = {'first': self.first_end, 'overlap': self.overlap_end}.get(role)
        overlap = self.times.get(number, {}).get('overlap')
        return end is not None and overlap is not None and now - START >= overlap + end


class SmokeFake(base.Fake):
    """The consumer fake plus the record listing, pod, Job and log commands of the smoke."""
    def __init__(self, test):
        super().__init__(test)
        self.job_logs = {}  # Job -> text of `kubectl logs job/<job>`
        self.log_codes = {}  # Job -> exit code of `kubectl logs job/<job>`
        self.delete_codes = {}  # Job -> exit code of `kubectl delete job`
        self.apply_failures = lambda job, count: False
        self.applies = {}
        self.pod_reads = {}  # Job -> number of pod reads so far
        self.pod_script = lambda job, count, now: None  # a replacement pod object for the count-th read of a Job, or None
        self.pods_empty = set()  # Jobs whose pod list is empty

    def __call__(self, instance, args, seconds, output=None, maximum=4 * 1024 * 1024):
        args = list(map(str, args))
        test, world = self.test, self.test.world
        if args[:4] == ['az', 'storage', 'blob', 'list']:
            self.calls.append((tuple(args), seconds, test.now))
            prefix = args[args.index('--prefix') + 1]
            number = int(re.search(r'/r([0-9])/consumer/$', prefix).group(1))
            names = []
            for directory, (registration, rows) in sorted(world.visible(number, test.now).items()):
                names.append(prefix + directory + '/registration.json')
                self.blobs[names[-1]] = json.dumps(registration).encode()
                if rows is not None:
                    names.append(prefix + directory + '/record/000000.jsonl')
                    self.blobs[names[-1]] = rows.encode()
            Path(output).write_bytes(json.dumps([{'name': name} for name in names]).encode())
            return 0
        if args[:2] == ['kubectl', 'apply']:
            job = Path(args[3]).stem.removeprefix('rendered-')
            if re.search(r'-r[0-9]-consumer-(subject|witness|overlap)$', job):
                count = self.applies[job] = self.applies.get(job, 0) + 1
                world.applied(job, test.now)
                if self.apply_failures(job, count):
                    self.calls.append((tuple(args), seconds, test.now))
                    return 1
            return super().__call__(instance, args, seconds, output, maximum)
        if args[:3] == ['kubectl', 'delete', 'job'] and re.search(r'-r[0-9]-consumer-(subject|witness|overlap)$', args[3]):
            self.calls.append((tuple(args), seconds, test.now))
            return self.delete_codes.get(args[3], 0)
        if args[:3] == ['kubectl', 'get', 'pods'] and re.search(r'-consumer-(subject|witness|overlap)$', args[6]):
            job = args[6].removeprefix('job-name=')
            self.calls.append((tuple(args), seconds, test.now))
            if Path(output).name.startswith('confirm-'):
                content = {'items': []}
            else:
                number = int(re.search(r'-r([0-9])-consumer-', job).group(1))
                count = self.pod_reads[job] = self.pod_reads.get(job, 0) + 1
                role = {'subject': 'first', 'witness': 'witness', 'overlap': 'overlap'}[job.rsplit('-', 1)[1]]
                pod = world.pods(number)[('first', 'witness', 'overlap').index(role)]
                item = self.pod_script(job, count, test.now) or pod_object(pod, world.ended(number, role, test.now))
                items = [] if job in self.pods_empty else [item]
                if job.endswith('overlap') and number not in world.times:
                    items = []
                content = {'items': items}
            Path(output).write_bytes(json.dumps(content).encode())
            return 0
        if args[:2] == ['kubectl', 'logs'] and re.search(r'-consumer-(subject|witness|overlap)$', args[2]):
            self.calls.append((tuple(args), seconds, test.now))
            job = args[2].removeprefix('job/')
            Path(output).write_bytes(self.job_logs.get(job, '').encode())
            return self.log_codes.get(job, 0)
        return super().__call__(instance, args, seconds, output, maximum)


class SmokeTestCase(unittest.TestCase):
    def setUp(self):
        base.ConsumerRepeatTests.setUp(self)  # the consumer fixtures: a prepared phase with private and artifact directories
        state = json.loads((self.private / 'phase.json').read_text())
        state.update(run_id=RUN, scenario='C06', phase='C1', configuration='C1')
        (self.private / 'phase.json').write_text(json.dumps(state))
        self.run_id = RUN
        self.world = World()
        self.fake = SmokeFake(self)
        self.smoke = c14.Smoke(phase.Phase(), phase.Failure)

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
        stack.enter_context(patch.object(c14.Smoke, 'utcnow', side_effect=self.utc))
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
        return self.saved()['c14_fencing_smoke']['trials']

    def evidence(self):
        return json.loads((self.artifacts / 'c14-fencing-smoke' / 'c14-fencing-smoke.json').read_text())

    def job(self, mode, number):
        return phase.job_name(RUN, 'C1', mode, number)

    def calls(self, *verb):
        return [call for call in self.fake.calls if call[0][:len(verb)] == verb]

    def applied(self):
        """The member Jobs `kubectl apply` was called for, in order."""
        return [Path(call[0][3]).stem.removeprefix('rendered-') for call in self.calls('kubectl', 'apply')
                if re.search(r'-consumer-(subject|witness|overlap)\.yaml$', call[0][3])]

    def job_deletes(self):
        return [call[0][3] for call in self.calls('kubectl', 'delete', 'job') if re.search(r'-consumer-(subject|witness|overlap)$', call[0][3])]

    def check_job(self, attempt):
        return phase.job_name(RUN, 'C1', 'consumer-storage-check', attempt)


class CommandTests(SmokeTestCase):
    def test_prepare_writes_c06_c1_with_the_c14f_prefix(self):
        import os
        os.environ['GITHUB_RUN_ID'] = '123'
        os.environ['GITHUB_RUN_ATTEMPT'] = '1'
        self.assertEqual(0, self.main('prepare-c14-fencing-smoke'))
        exported = dict(entry.split('=', 1) for entry in (self.root / 'env').read_text().splitlines())
        state = json.loads((Path(exported['PARCHWELL_PRIVATE_DIRECTORY']) / 'phase.json').read_text())
        self.assertEqual(('C06', 'C1', 'C1', 'c14f-123-1', 'c14_fencing_smoke', 'smoke'),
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
            self.assertEqual(1, self.main('run-c14-fencing-smoke'))
            self.assertEqual(11, self.main('prepare-c14-fencing-smoke'))
            self.assertEqual(12, self.main('collect-c14-fencing-smoke'))
            for command in ('prepare', 'run', 'collect'):
                self.assertEqual(2, self.main(command + '-c14-fencing-smoke', 'x'))
            self.assertEqual(['c14_fencing_smoke.py'] * 3, loaded)

    def test_main_runs_the_module_smoke_with_phase_and_failure(self):
        seen = []

        class Loader:
            def create_module(self, spec):
                return None

            def exec_module(self, module):
                module.Smoke = lambda p, f: seen.append((type(p), f)) or types.SimpleNamespace(run=lambda: 0)

        with patch.object(importlib.util, 'spec_from_file_location', return_value=importlib.machinery.ModuleSpec('parchwell_stub', Loader())):
            self.assertEqual(0, self.main('run-c14-fencing-smoke'))
        self.assertEqual([(phase.Phase, phase.Failure)], seen)

    def test_the_other_smoke_commands_still_dispatch(self):
        loaded = []

        class Loader:
            def create_module(self, spec):
                return None

            def exec_module(self, module):
                module.Smoke = lambda p, f: types.SimpleNamespace(run=lambda: 0)

        def locate(name, path):
            loaded.append(Path(path).name)
            return importlib.machinery.ModuleSpec('parchwell_stub', Loader())

        with patch.object(importlib.util, 'spec_from_file_location', side_effect=locate):
            for command, module in (('run-c06-static-smoke', 'c06_static_smoke.py'), ('run-c18-stop-smoke', 'c18_stop_smoke.py')):
                del loaded[:]
                self.assertEqual(0, self.main(command))
                self.assertEqual([module], loaded)


class StorageTests(SmokeTestCase):
    FAILED = 'consumer_storage_check result=failed cause=Azure.RequestFailedException(status=403)\n'

    def fail_attempts(self, count=40):
        for attempt in range(1, count + 1):
            self.fake.responses[('bash', 'infra/scripts/lifecycle/lifecycle.sh', 'wait-job', self.check_job(attempt), '120')] = (1, '')
            self.fake.logs[self.check_job(attempt)] = self.FAILED

    def test_not_ready_skips_all_trials(self):
        self.fail_attempts()
        self.assertEqual(1, self.run_smoke())
        trials = self.trials()
        self.assertEqual([1, 2, 3], [trial['trial'] for trial in trials])
        for number, trial in enumerate(trials, 1):
            self.assertEqual(('not_attempted', 'consumer_storage_access_not_ready', self.job('consumer-subject', number),
                              self.job('consumer-witness', number), self.job('consumer-overlap', number)),
                             (trial['outcome'], trial['reason'], trial['subject_job'], trial['witness_job'], trial['overlap_job']))
            self.assertEqual(sorted(TRIAL_KEYS), sorted(trial))
        self.assertEqual('not_ready', self.saved()['consumer_storage_access']['outcome'])
        self.assertEqual([], self.applied())

    def test_not_ready_with_a_failed_check_delete_is_a_safety_stop(self):
        self.fail_attempts()
        self.fake.responses[('kubectl', 'delete', 'job', self.check_job(1), '-n', 'parchwell', '--ignore-not-found', '--cascade=foreground',
                             '--wait=true', '--timeout=90s', '--request-timeout=30s')] = (1, '')
        self.assertEqual(1, self.run_smoke())
        self.assertEqual({('not_attempted', 'safety_stop')}, {(trial['outcome'], trial['reason']) for trial in self.trials()})
        self.assertEqual([], self.applied())


class TrialTests(SmokeTestCase):
    def test_a_successful_trial_runs_the_steps_in_order(self):
        self.world.first_fatal = 5
        self.assertEqual(0, self.run_smoke())
        trial_one = [call for call in self.fake.calls if re.search(r'-r1-consumer-', ' '.join(call[0]))]
        order = []
        for call in trial_one:
            words = call[0]
            if words[:2] == ('kubectl', 'apply'):
                order.append(('apply', Path(words[3]).stem.removeprefix('rendered-').rsplit('-', 1)[1]))
            elif words[:3] == ('kubectl', 'delete', 'job'):
                order.append(('delete', words[3].rsplit('-', 1)[1]))
            elif words[:2] == ('kubectl', 'logs'):
                order.append(('logs', words[2].removeprefix('job/').rsplit('-', 1)[1]))
        self.assertEqual([('apply', 'subject'), ('apply', 'witness'), ('apply', 'overlap'), ('logs', 'subject'), ('logs', 'witness'),
                          ('logs', 'overlap'), ('delete', 'overlap'), ('delete', 'subject'), ('delete', 'witness')], order)
        subject = self.job('consumer-subject', 1)
        self.assertEqual(('kubectl', 'logs', f'job/{subject}', '-n', 'parchwell', '--request-timeout=30s'),
                         next(call[0] for call in self.fake.calls if call[0][:2] == ('kubectl', 'logs') and call[0][2].endswith('consumer-subject')))
        overlap = json.loads((self.private / f'values-{self.job("consumer-overlap", 1)}.json').read_text())['runtime']
        self.assertEqual(('consumer-overlap', 1), (overlap['mode'], overlap['repeat']))
        self.assertEqual(['first'] * 3, [trial['fenced'] for trial in self.trials()])

    def test_the_overlap_is_applied_30_seconds_after_readiness_and_after_the_first_is_confirmed_running(self):
        self.world.first_fatal = 5
        self.run_smoke()
        applies = {Path(call[0][3]).stem.removeprefix('rendered-'): call[2] for call in self.calls('kubectl', 'apply')
                   if re.search(r'-r1-consumer-', call[0][3])}
        witness, overlap = applies[self.job('consumer-witness', 1)], applies[self.job('consumer-overlap', 1)]
        self.assertGreaterEqual(overlap - witness, 20 + 30)  # readiness at fake offset 20 (five polls), plus the 30 s wait
        subject_reads = [index for index, call in enumerate(self.fake.calls)
                         if call[0][:3] == ('kubectl', 'get', 'pods') and call[0][6] == f'job-name={self.job("consumer-subject", 1)}']
        overlap_apply = next(index for index, call in enumerate(self.fake.calls)
                             if call[0][:2] == ('kubectl', 'apply') and call[0][3].endswith(f'{self.job("consumer-overlap", 1)}.yaml'))
        self.assertEqual(2, len([index for index in subject_reads if index < overlap_apply]))  # step 3, then step 5 just before the overlap apply
        trial = self.trials()[0]
        self.assertEqual(iso(overlap - START), trial['overlap_applied_at'])

    def test_the_record_of_an_observed_trial(self):
        self.world.first_fatal = 5
        self.assertEqual(0, self.run_smoke())
        trial = self.trials()[0]
        self.assertEqual(sorted(TRIAL_KEYS), sorted(trial))
        self.assertEqual(sorted(OBSERVATION_KEYS), sorted(trial['observation']))
        self.assertEqual(['first', 'overlap', 'witness'], sorted(trial['members']))
        self.assertEqual(3, trial['member_count'])
        self.assertEqual(['c06-subject', 'c06-witness', 'c06-subject'],
                         [trial['members'][role]['group_instance_id'] for role in ('first', 'witness', 'overlap')])
        self.assertEqual(sorted(MEMBER_KEYS), sorted(trial['members']['first']))
        self.assertEqual({'outcome': 'ready', 'polls': 5, 'elapsed_seconds': 20, 'last_condition': 'ready'}, trial['readiness'])
        self.assertEqual([82], trial['members']['first']['fatal_error_codes'])
        self.assertEqual(('first', True, False, True, False, True), (trial['fenced'], trial['first_fatal'], trial['overlap_fatal'],
                                                                    trial['overlap_assigned'], trial['witness_rebalanced'],
                                                                    trial['survivor_holds_first_partitions']))
        self.assertEqual(5.0, trial['overlap_to_first_fatal_seen_seconds'])
        self.assertEqual('settled', trial['observation']['end_reason'])
        self.assertEqual('passed', trial['pre_overlap_check'])

    def test_readiness_is_met_at_the_last_poll_and_not_after_it(self):
        for ready, expected in ((116, 'observed'), (117, 'not_attempted')):  # polls run at 0, 5, ... 115 s; the witness is visible from ready - 1. This fake replaces Phase.run, so it does not apply the live command deadline: live, Phase.run refuses every command with 5 s or less left, so the last effective poll is at 110 s
            with self.subTest(ready=ready):
                self.world = World()
                self.world.ready = ready
                self.world.first_fatal = 5
                self.fake.calls.clear()
                self.now = START
                self.run_smoke()
                trial = self.trials()[0]
                self.assertEqual(expected, trial['outcome'])
                if expected == 'not_attempted':
                    self.assertEqual('readiness_not_observed', trial['reason'])
                    self.assertEqual(115, trial['readiness']['elapsed_seconds'])  # the last poll the inherited C06 loop makes, 5 s before the cap
                    self.assertNotIn(self.job('consumer-overlap', 1), self.applied())
                    self.assertEqual([self.job('consumer-subject', 1), self.job('consumer-witness', 1)], self.job_deletes()[:2])

    def test_readiness_timeout_deletes_both_jobs_and_applies_no_overlap(self):
        self.world.ready = None
        self.assertEqual(1, self.run_smoke())
        for number, trial in enumerate(self.trials(), 1):
            self.assertEqual(('not_attempted', 'readiness_not_observed'), (trial['outcome'], trial['reason']))
            self.assertIsNone(trial['pre_overlap_check'])
        self.assertEqual([], [job for job in self.applied() if job.endswith('overlap')])
        self.assertEqual(sorted(job for number in (1, 2, 3) for job in (self.job('consumer-subject', number), self.job('consumer-witness', number))),
                         sorted(self.job_deletes()))

    def test_a_rebalance_before_the_overlap_stops_the_trial(self):
        self.world.extra_witness = [(30, line('partition_event', 2, event='revoked', partitions=self.world.witness_partitions, event_utc=iso(30)))]
        self.assertEqual(1, self.run_smoke())
        for trial in self.trials():
            self.assertEqual(('not_attempted', 'rebalanced_before_overlap'), (trial['outcome'], trial['reason']))
            self.assertEqual('rebalanced', trial['pre_overlap_check'])
        self.assertEqual([], [job for job in self.applied() if job.endswith('overlap')])

    def test_a_rebalance_is_found_in_the_rows_that_a_failed_pre_overlap_read_returned(self):
        self.world.extra_witness = [(30, line('partition_event', 2, event='revoked', partitions=self.world.witness_partitions, event_utc=iso(30)))]
        original = c14.Smoke.read_record

        def read(smoke, prefix, tag):
            failure, members = original(smoke, prefix, tag)
            return ('download_failed', members) if tag.endswith('-pre') else (failure, members)

        with patch.object(c14.Smoke, 'read_record', read):
            self.assertEqual(1, self.run_smoke())
        for trial in self.trials():
            self.assertEqual(('not_attempted', 'rebalanced_before_overlap', 'rebalanced'),
                             (trial['outcome'], trial['reason'], trial['pre_overlap_check']))
        self.assertEqual([], [job for job in self.applied() if job.endswith('overlap')])

    def test_a_failed_pre_overlap_read_is_recorded_and_the_overlap_still_runs(self):
        original = c14.Smoke.read_record
        for failure in ('list_failed', 'download_failed', 'row_invalid'):
            with self.subTest(failure):
                self.world = World()
                self.world.first_fatal = 5
                self.fake.calls.clear()
                self.now = START

                def read(smoke, prefix, tag, failure=failure):
                    result, members = original(smoke, prefix, tag)
                    return (failure, members) if tag.endswith('-pre') else (result, members)

                with patch.object(c14.Smoke, 'read_record', read):
                    self.assertEqual(1, self.run_smoke())
                trials = self.trials()
                self.assertEqual([('observed', failure, 'undetermined')] * 3,
                                 [(trial['outcome'], trial['pre_overlap_check'], trial['fenced']) for trial in trials])
                self.assertEqual([self.job('consumer-overlap', number) for number in (1, 2, 3)],
                                 [job for job in self.applied() if job.endswith('overlap')])
                self.assertEqual([True] * 3, [trial['first_fatal'] for trial in trials])
                self.assertEqual([None] * 3, [trial['survivor_holds_first_partitions'] for trial in trials])

    def test_a_first_subject_that_is_not_running_stops_the_trial(self):
        cases = {'a pod that succeeded': lambda name: pod_object(name, False, phase_name='Succeeded'),
                 'a terminated container': lambda name: pod_object(name, True),
                 'a deletion timestamp': lambda name: pod_object(name, False, deletion='2026-12-01T10:01:00Z')}
        for label, build in cases.items():
            with self.subTest(label):
                self.world = World()
                self.fake.calls.clear()
                self.fake.applies.clear()
                self.fake.pod_reads.clear()
                self.now = START
                name = self.world.pods(1)[0]
                self.fake.pod_script = lambda job, count, now, name=name, build=build: (
                    build(name) if job == self.job('consumer-subject', 1) and count == 2 else None)  # the read of step 5 (step 3 is the first)
                self.run_smoke()
                trial = self.trials()[0]
                self.assertEqual(('not_attempted', 'first_not_running'), (trial['outcome'], trial['reason']))
                self.assertNotIn(self.job('consumer-overlap', 1), self.applied())

    def test_a_pod_that_is_not_running_at_step_3_stops_the_trial(self):
        self.fake.pods_empty = {self.job('consumer-witness', n) for n in (1, 2, 3)}
        self.run_smoke()
        self.assertEqual({('not_attempted', 'pod_not_running')}, {(trial['outcome'], trial['reason']) for trial in self.trials()})

    def test_a_failed_apply_still_deletes_the_job_it_may_have_created(self):
        self.fake.apply_failures = lambda job, count: job.endswith('witness')
        self.run_smoke()
        self.assertEqual({('not_attempted', 'apply_failed')}, {(trial['outcome'], trial['reason']) for trial in self.trials()})
        for number in (1, 2, 3):
            self.assertIn(self.job('consumer-subject', number), self.job_deletes())
            self.assertIn(self.job('consumer-witness', number), self.job_deletes())  # a failed apply may still have created the Job

    def test_a_failed_member_render_applies_nothing_and_is_render_failed(self):
        original = phase.Phase.render

        def render(instance, mode, repeat, *rest, **named):
            return None if mode == 'consumer-witness' else original(instance, mode, repeat, *rest, **named)

        with patch.object(phase.Phase, 'render', render):
            self.run_smoke()
        self.assertEqual({('not_attempted', 'render_failed')}, {(trial['outcome'], trial['reason']) for trial in self.trials()})
        self.assertEqual([self.job('consumer-subject', n) for n in (1, 2, 3)], self.applied())

    def test_a_failed_render_of_the_overlap_deletes_the_first_two_jobs(self):
        original = phase.Phase.render

        def render(instance, mode, repeat, *rest, **named):
            return None if mode == 'consumer-overlap' else original(instance, mode, repeat, *rest, **named)

        with patch.object(phase.Phase, 'render', render):
            self.run_smoke()
        self.assertEqual({('not_attempted', 'overlap_render_failed')}, {(trial['outcome'], trial['reason']) for trial in self.trials()})
        self.assertEqual([], [job for job in self.applied() if job.endswith('overlap')])
        self.assertIn(self.job('consumer-subject', 1), self.job_deletes())

    def test_a_failed_overlap_apply_deletes_all_three_jobs(self):
        self.fake.apply_failures = lambda job, count: job.endswith('overlap')
        self.run_smoke()
        self.assertEqual({('not_attempted', 'overlap_apply_failed')}, {(trial['outcome'], trial['reason']) for trial in self.trials()})
        self.assertEqual([self.job('consumer-overlap', 1), self.job('consumer-subject', 1), self.job('consumer-witness', 1)], self.job_deletes()[:3])
        self.assertIsNone(self.trials()[0]['overlap_applied_at'])

    def test_a_failed_job_delete_stops_every_later_trial(self):
        self.world.first_fatal = 5
        self.fake.delete_codes = {self.job('consumer-witness', 1): 1}
        self.assertEqual(1, self.run_smoke())
        trials = self.trials()
        self.assertEqual('observed', trials[0]['outcome'])
        self.assertEqual([('not_attempted', 'safety_stop')] * 2, [(trial['outcome'], trial['reason']) for trial in trials[1:]])
        self.assertTrue(self.saved()['safety_stop'])
        self.assertEqual([], [job for job in self.applied() if '-r2-' in job or '-r3-' in job])

    def test_the_final_listing_failure_keeps_what_the_earlier_steps_recorded(self):
        self.world.first_fatal = 5
        original = c14.Smoke.read_record

        def read(smoke, prefix, tag):
            return ('list_failed', {}) if tag.endswith('-final') else original(smoke, prefix, tag)

        with patch.object(c14.Smoke, 'read_record', read):
            self.run_smoke()
        trial = self.trials()[0]
        self.assertEqual(('observed', None, 'undetermined'), (trial['outcome'], trial['member_count'], trial['fenced']))
        self.assertEqual({'row_sequence': 1, 'partitions': list(range(16, 32))}, trial['members']['witness']['readiness_row'])
        self.assertTrue(trial['members']['witness']['log_read'])  # read although the listing failed
        self.assertIsNone(trial['members']['witness']['partition_events'])


class ObservationTests(SmokeTestCase):
    """Plan 3.3 step 7 at its boundaries (R2-8). Fake time zero of trial 1 is its witness apply; the overlap is applied at 50 s."""
    OVERLAP = 50.0  # readiness at 20 s plus 30 s

    def end(self, number=1):
        trial = self.trials()[number - 1]
        return trial['observation']

    def observation_polls(self):
        return [call for call in self.calls('az', 'storage', 'blob', 'list') if call[0][call[0].index('--prefix') + 1].endswith('r1/consumer/')][2:]

    def test_a_fatal_row_settles_60_seconds_after_it_is_seen_and_not_before(self):
        self.world.first_fatal = 10
        self.run_smoke()
        observation = self.end()
        self.assertEqual('settled', observation['end_reason'])
        self.assertEqual(iso(self.OVERLAP + 10), observation['first_fatal_seen_at'])
        self.assertEqual(iso(self.OVERLAP + 70), observation['ended_at'])  # at 70.0 s, never at 69.9 s
        self.assertEqual(15, observation['polls'])  # at 0, 5, ... 70 s
        stamps = [round(call[2] - START - self.OVERLAP, 1) for call in self.observation_polls()]
        self.assertIn(70.0, stamps)
        self.assertNotIn(69.9, stamps)

    def test_no_sighting_ends_at_the_cap(self):
        self.run_smoke()
        observation = self.end()
        self.assertEqual('cap', observation['end_reason'])
        self.assertEqual(iso(self.OVERLAP + 150), observation['ended_at'])
        self.assertEqual((True, True), (observation['first_running_at_end'], observation['overlap_running_at_end']))
        self.assertEqual(31, observation['polls'])  # at 0, 5, ... 150 s
        self.assertEqual('neither', self.trials()[0]['fenced'])

    def test_the_deadline_ends_the_observation_when_it_falls_before_the_cap(self):
        original = c14.Smoke.start_members

        def late(smoke, context):
            reason = original(smoke, context)
            context.subject_apply_started -= 200  # 330 s after the subject apply is then 130 s after the witness apply, 80 s after the overlap
            return reason

        with patch.object(c14.Smoke, 'start_members', late):
            self.run_smoke()
        observation = self.end()
        self.assertEqual('deadline', observation['end_reason'])
        self.assertEqual(iso(self.OVERLAP + 80), observation['ended_at'])
        self.assertEqual('undetermined', self.trials()[0]['fenced'])

    def test_an_end_of_a_container_settles_too(self):
        self.world.overlap_end = 20
        self.run_smoke()
        observation = self.end()
        self.assertEqual(('settled', iso(self.OVERLAP + 20)), (observation['end_reason'], observation['overlap_ended_seen_at']))
        self.assertIsNone(observation['first_ended_seen_at'])
        self.assertEqual(iso(self.OVERLAP + 80), observation['ended_at'])
        self.assertEqual((True, False), (observation['first_running_at_end'], observation['overlap_running_at_end']))

    def test_the_first_sightings_are_recorded_once(self):
        self.world.first_fatal = 5
        self.world.overlap_fatal = 15
        self.world.first_end = 5
        self.world.overlap_end = 15
        self.world.extra_witness = [(80, line('partition_event', 2, event='revoked', partitions=[16], event_utc=iso(80)))]
        self.run_smoke()
        observation = self.end()
        self.assertEqual(iso(self.OVERLAP + 5), observation['overlap_registered_seen_at'])  # registered at +1 s, first seen by the poll at +5 s
        self.assertEqual(iso(self.OVERLAP + 10), observation['overlap_assigned_seen_at'])
        self.assertEqual((iso(self.OVERLAP + 5), iso(self.OVERLAP + 15)), (observation['first_fatal_seen_at'], observation['overlap_fatal_seen_at']))
        self.assertEqual((iso(self.OVERLAP + 5), iso(self.OVERLAP + 15)), (observation['first_ended_seen_at'], observation['overlap_ended_seen_at']))
        self.assertEqual(iso(self.OVERLAP + 30), observation['witness_event_seen_at'])
        self.assertEqual('both', self.trials()[0]['fenced'])


def member(**fields):
    """A member object as the final read builds it: a fidelity-true subject unless the fields say otherwise."""
    result = c14.Smoke.blank_member(pod='pod-a', pod_uid='uid-a', node='n1', registered_utc=iso(1), group_instance_id='c06-subject',
                                    session_timeout_ms='120000', debug='cgrp', rows_truncated=False, kip345_notices=0, log_read=True,
                                    log_truncated=False)
    result.update(fields)
    return result


def assigned(partitions, sequence=1):
    return {'row_sequence': sequence, 'event': 'assigned', 'partitions': partitions, 'event_utc': iso(1)}


def built(first=None, witness=None, overlap=None, end_reason='settled', running=(True, True), count=3, pre_overlap_check='passed', **changes):
    """A trial as the final read leaves it, before its labels, with the first instance fenced unless the arguments say otherwise."""
    first = first or member(partition_events=[assigned(list(range(16)))], readiness_row={'row_sequence': 1, 'partitions': list(range(16))},
                            consumer_errors=[{'row_sequence': 2, 'source': 'error_handler', 'error_code': 82, 'is_fatal': True, 'event_utc': iso(2)}],
                            fatal_error_codes=[82])
    witness = witness or member(pod='pod-w', pod_uid='uid-w', group_instance_id='c06-witness', session_timeout_ms='30000',
                                partition_events=[assigned(list(range(16, 32)))], readiness_row={'row_sequence': 1, 'partitions': list(range(16, 32))})
    overlap = overlap or member(pod='pod-c', pod_uid='uid-c', partition_events=[assigned(list(range(16)))])
    trial = {'members': {'first': first, 'witness': witness, 'overlap': overlap}, 'member_count': count, 'overlap_applied_at': iso(0),
             'pre_overlap_check': pre_overlap_check,
             'observation': {'end_reason': end_reason, 'first_running_at_end': running[0], 'overlap_running_at_end': running[1],
                             'first_fatal_seen_at': iso(5.2), 'overlap_fatal_seen_at': None}}
    trial.update(changes)
    return trial


def error_row(code, fatal, sequence=2):
    return {'row_sequence': sequence, 'source': 'error_handler', 'error_code': code, 'is_fatal': fatal, 'event_utc': iso(2)}


class ClassifyTests(unittest.TestCase):
    def labels(self, **arguments):
        return c14.classify(built(**arguments))

    def test_a_trial_with_one_fatal_first_instance_is_first(self):
        labels = self.labels()
        self.assertEqual(('first', True, False, True, 0, True, True), (labels['fenced'], labels['first_fatal'], labels['overlap_fatal'],
                         labels['fidelity'], labels['kip345_notices'], labels['new_pod'], labels['overlap_assigned']))

    def test_rule_1_each_condition_makes_the_trial_undetermined_even_with_a_fatal_row(self):
        cases = {'fidelity false': {'overlap': member(pod='pod-c', pod_uid='uid-c', debug='cgrp,topic', partition_events=[assigned([1])])},
                 'two members': {'count': 2},
                 'the same pod': {'overlap': member(partition_events=[assigned([1])])},
                 'a KIP-345 notice': {'overlap': member(pod='pod-c', pod_uid='uid-c', kip345_notices=1, partition_events=[assigned([1])])},
                 'a KIP-345 count not read': {'overlap': member(pod='pod-c', pod_uid='uid-c', kip345_notices=None, partition_events=[assigned([1])])},
                 'a failed pre-overlap read': {'pre_overlap_check': 'list_failed'},
                 'no pre-overlap read recorded': {'pre_overlap_check': None}}
        for label, arguments in cases.items():
            with self.subTest(label):
                self.assertEqual('undetermined', self.labels(**arguments)['fenced'])

    def test_rules_2_to_4(self):
        fatal = {'fatal_error_codes': [82]}
        self.assertEqual('both', self.labels(overlap=member(pod='pod-c', pod_uid='uid-c', partition_events=[], **fatal))['fenced'])
        self.assertEqual('second', self.labels(first=member(partition_events=[assigned(list(range(16)))],
                                                            readiness_row={'row_sequence': 1, 'partitions': list(range(16))}),
                                               overlap=member(pod='pod-c', pod_uid='uid-c', partition_events=[], **fatal))['fenced'])
        self.assertEqual('first', self.labels()['fenced'])

    def test_rule_5_neither_needs_the_cap_and_both_instances_running(self):
        quiet = member(fatal_error_codes=[], partition_events=[assigned(list(range(16)))], readiness_row={'row_sequence': 1, 'partitions': list(range(16))})
        other = member(pod='pod-c', pod_uid='uid-c', fatal_error_codes=[], partition_events=[assigned(list(range(16)))])
        self.assertEqual('neither', self.labels(first=quiet, overlap=other, end_reason='cap')['fenced'])
        self.assertEqual('undetermined', self.labels(first=quiet, overlap=other, end_reason='deadline')['fenced'])
        self.assertEqual('undetermined', self.labels(first=quiet, overlap=other, end_reason='cap', running=(False, True))['fenced'])
        self.assertEqual('undetermined', self.labels(first=quiet, overlap=other, end_reason='cap', running=(True, False))['fenced'])

    def test_a_non_fatal_error_row_is_not_fatal(self):
        errors = [error_row(-185, False)]
        self.assertEqual([], c14.fatal_codes(errors))
        self.assertIs(False, c14.flag(c14.fatal_codes(errors)))

    def test_fatal_codes_are_sorted_distinct_and_ignore_non_fatal_rows(self):
        rows = [error_row(82, True, 2), error_row(82, True, 3), error_row(-185, False, 4)]
        self.assertEqual([82], c14.fatal_codes(rows))
        self.assertEqual([-1, 82], c14.fatal_codes(rows + [error_row(-1, True, 5)]))
        self.assertIsNone(c14.fatal_codes(None))

    def test_survivor_holds_first_partitions(self):
        survivor = member(pod='pod-c', pod_uid='uid-c', partition_events=[assigned(list(range(16)))])
        self.assertIs(True, self.labels(overlap=survivor)['survivor_holds_first_partitions'])
        differing = member(pod='pod-c', pod_uid='uid-c', partition_events=[assigned(list(range(15)) + [20])])
        self.assertIs(False, self.labels(overlap=differing)['survivor_holds_first_partitions'])
        truncated = member(pod='pod-c', pod_uid='uid-c', partition_events=[assigned(list(range(16)))], rows_truncated=True)
        self.assertIsNone(self.labels(overlap=truncated)['survivor_holds_first_partitions'])
        revoked = member(pod='pod-c', pod_uid='uid-c', partition_events=[assigned(list(range(16))),
                                                                       {'row_sequence': 2, 'event': 'revoked', 'partitions': [3], 'event_utc': iso(3)}])
        self.assertIs(False, self.labels(overlap=revoked)['survivor_holds_first_partitions'])
        reassigned = member(pod='pod-c', pod_uid='uid-c', partition_events=[assigned([1, 2]), assigned(list(range(16)), 2)])
        self.assertIs(True, self.labels(overlap=reassigned)['survivor_holds_first_partitions'])

    def test_survivor_holds_is_null_unless_exactly_one_instance_was_fenced(self):
        quiet = member(fatal_error_codes=[], partition_events=[assigned(list(range(16)))], readiness_row={'row_sequence': 1, 'partitions': list(range(16))})
        other = member(pod='pod-c', pod_uid='uid-c', fatal_error_codes=[], partition_events=[assigned(list(range(16)))])
        self.assertIsNone(self.labels(first=quiet, overlap=other, end_reason='cap')['survivor_holds_first_partitions'])
        second = self.labels(first=quiet, overlap=member(pod='pod-c', pod_uid='uid-c', fatal_error_codes=[82], partition_events=[]))
        self.assertEqual(('second', True), (second['fenced'], second['survivor_holds_first_partitions']))

    def test_the_label_values_that_depend_on_unread_records_are_null(self):
        unread = member(partition_events=None, consumer_errors=None, rows_truncated=None, fatal_error_codes=None)
        labels = self.labels(overlap=member(pod='pod-c', pod_uid='uid-c', partition_events=None, consumer_errors=None, rows_truncated=None,
                                            fatal_error_codes=None))
        self.assertEqual((None, None, 'undetermined'), (labels['overlap_fatal'], labels['overlap_assigned'], labels['fenced']))
        self.assertIsNone(self.labels(first=unread)['first_fatal'])

    def test_a_worker_time_with_seven_fractional_digits_parses(self):
        parsed = c14.parse_time('2026-12-09T10:00:00.1234567Z')
        self.assertEqual((10, 0, 0, 123456), (parsed.hour, parsed.minute, parsed.second, parsed.microsecond))

    def test_overlap_to_first_fatal_is_the_earliest_sighting_minus_the_apply(self):
        self.assertEqual(5.2, self.labels()['overlap_to_first_fatal_seen_seconds'])
        later = built()
        later['observation']['overlap_fatal_seen_at'] = iso(9.9)
        self.assertEqual(5.2, c14.classify(later)['overlap_to_first_fatal_seen_seconds'])
        none = built()
        none['observation']['first_fatal_seen_at'] = None
        self.assertIsNone(c14.classify(none)['overlap_to_first_fatal_seen_seconds'])

    def test_witness_rebalanced(self):
        self.assertIs(False, self.labels()['witness_rebalanced'])
        moved = member(pod='pod-w', pod_uid='uid-w', group_instance_id='c06-witness', session_timeout_ms='30000',
                       partition_events=[assigned([16]), {'row_sequence': 2, 'event': 'revoked', 'partitions': [16], 'event_utc': iso(3)}],
                       readiness_row={'row_sequence': 1, 'partitions': [16]})
        self.assertIs(True, self.labels(witness=moved)['witness_rebalanced'])


class EvidenceTests(SmokeTestCase):
    def test_the_evidence_file_has_the_keys_of_the_plan_sorted(self):
        self.world.first_fatal = 5
        self.assertEqual(0, self.run_smoke())
        self.assertEqual(0, self.collect())
        text = (self.artifacts / 'c14-fencing-smoke' / 'c14-fencing-smoke.json').read_text()
        document = json.loads(text)
        self.assertEqual(sorted(TOP_KEYS), sorted(document))
        self.assertEqual(sorted(BOUND_KEYS), sorted(document['bounds']))
        self.assertEqual({'trials': 3, 'readiness_cap_seconds': 120, 'poll_interval_seconds': 5, 'delay_after_ready_seconds': 30,
                          'observation_cap_seconds': 150, 'settle_seconds': 60, 'deadline_after_subject_apply_seconds': 330}, document['bounds'])
        self.assertEqual(('c14_fencing_smoke', 1, 'C06', 'C1', 120000, 30000),
                         (document['dialect'], document['schema_version'], document['scenario'], document['configuration'],
                          document['subject_session_timeout_ms'], document['witness_session_timeout_ms']))
        self.assertEqual(text, json.dumps(document, sort_keys=True, indent=2) + '\n')
        for trial in document['trials']:
            self.assertEqual(sorted(TRIAL_KEYS), sorted(trial))
            self.assertEqual(['first', 'overlap', 'witness'], sorted(trial['members']))
            for member_object in trial['members'].values():
                self.assertEqual(sorted(MEMBER_KEYS), sorted(member_object))
        self.assertNotIn('text that must not be kept', text)

    def test_an_extra_key_a_reason_text_and_an_unknown_label_are_not_copied(self):
        self.world.first_fatal = 5
        self.run_smoke()
        state = self.saved()
        trial = state['c14_fencing_smoke']['trials'][0]
        trial['secret'] = 'x'
        trial['members']['first']['consumer_errors'][0]['reason'] = 'text that must not be kept'
        trial['members']['first']['token'] = 'x'
        trial['fenced'] = 'maybe'
        trial['pre_overlap_check'] = 'maybe'
        trial['reason'] = 'a reason text'
        trial['observation']['end_reason'] = 'whenever'
        trial['members']['first']['container']['state'] = 'exploded'
        (self.artifacts / 'phase-status.json').write_text(json.dumps(state))
        self.assertEqual(0, self.collect())
        text = (self.artifacts / 'c14-fencing-smoke' / 'c14-fencing-smoke.json').read_text()
        for unwanted in ('secret', 'must not be kept', '"token"', 'maybe', 'whenever', 'exploded'):
            self.assertNotIn(unwanted, text)
        saved = self.evidence()['trials'][0]
        self.assertEqual(('observed', None, None, None), (saved['outcome'], saved['reason'], saved['fenced'], saved['pre_overlap_check']))

    def test_no_saved_state_gives_three_run_not_started_trials(self):
        self.assertEqual(0, self.collect())
        document = self.evidence()
        self.assertIsNone(document['consumer_storage_access'])
        self.assertEqual([('not_attempted', 'run_not_started')] * 3, [(trial['outcome'], trial['reason']) for trial in document['trials']])
        self.assertEqual([self.job('consumer-overlap', n) for n in (1, 2, 3)], [trial['overlap_job'] for trial in document['trials']])

    def test_a_trial_without_a_final_record_is_run_not_started(self):
        self.world.first_fatal = 5
        self.run_smoke()
        state = self.saved()
        state['c14_fencing_smoke']['trials'] = state['c14_fencing_smoke']['trials'][:1]
        (self.artifacts / 'phase-status.json').write_text(json.dumps(state))
        self.assertEqual(0, self.collect())
        self.assertEqual(['observed', 'not_attempted', 'not_attempted'], [trial['outcome'] for trial in self.evidence()['trials']])
        self.assertEqual('run_not_started', self.evidence()['trials'][2]['reason'])

    def test_collect_runs_after_a_failed_run_and_exits_1_only_when_it_cannot_write(self):
        self.world.ready = None
        self.assertEqual(1, self.run_smoke())
        self.assertEqual(0, self.collect())
        self.assertEqual('readiness_not_observed', self.evidence()['trials'][0]['reason'])
        with patch.object(c14.Smoke, 'write', side_effect=OSError('read-only')):
            self.assertEqual(1, self.collect())

    def test_more_than_64_rows_are_cut_and_flagged_but_the_codes_come_from_every_row(self):
        rows = ''.join(line('consumer_error', n, source='error_handler', error_code=-185, is_fatal=False, event_utc=iso(n)) for n in range(2, 70))
        self.world.extra_first = [(0, rows), (3, self.world.error(82, 0))]
        self.world.first_fatal = None
        self.run_smoke()
        first = self.evidence_after_collect()['trials'][0]['members']['first']
        self.assertEqual((True, [82], 64), (first['rows_truncated'], first['fatal_error_codes'], len(first['consumer_errors'])))

    def evidence_after_collect(self):
        self.assertEqual(0, self.collect())
        return self.evidence()


class ExitTests(SmokeTestCase):
    def test_three_first_trials_exit_0(self):
        self.world.first_fatal = 5
        self.assertEqual(0, self.run_smoke())

    def test_each_finding_label_exits_0(self):
        for label, changes in (('second', {'overlap_fatal': 5}), ('both', {'first_fatal': 5, 'overlap_fatal': 5}), ('neither', {})):
            with self.subTest(label):
                self.world = World()
                for key, value in changes.items():
                    setattr(self.world, key, value)
                self.now = START
                self.fake.calls.clear()
                self.assertEqual(0, self.run_smoke())
                self.assertEqual([label] * 3, [trial['fenced'] for trial in self.trials()])

    def test_one_undetermined_trial_exits_1(self):
        self.world.first_fatal = 5
        self.fake.job_logs[self.job('consumer-witness', 2)] = KIP345_LINE + '\n'
        self.assertEqual(1, self.run_smoke())
        self.assertEqual(['first', 'undetermined', 'first'], [trial['fenced'] for trial in self.trials()])
        self.assertEqual(1, self.trials()[1]['kip345_notices'])

    def test_one_not_attempted_trial_exits_1(self):
        self.world.first_fatal = 5
        self.fake.apply_failures = lambda job, count: job == self.job('consumer-subject', 2)
        self.assertEqual(1, self.run_smoke())
        self.assertEqual(['observed', 'not_attempted', 'observed'], [trial['outcome'] for trial in self.trials()])

    def test_the_exit_status_function(self):
        observed = {'outcome': 'observed', 'fenced': 'first'}
        self.assertEqual(0, c14.exit_status([observed] * 3))
        self.assertEqual(1, c14.exit_status([observed, {'outcome': 'observed', 'fenced': 'undetermined'}, observed]))
        self.assertEqual(1, c14.exit_status([observed, {'outcome': 'not_attempted', 'fenced': None}, observed]))


if __name__ == '__main__':
    unittest.main()
