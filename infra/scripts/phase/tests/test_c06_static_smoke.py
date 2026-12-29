"""Synthetic tests of the C06 static smoke (plans c06-static-smoke, pull request 2, and c06-leader-smoke): a scripted command runner and a fake clock.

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
SPEC = importlib.util.spec_from_file_location('c06_static_smoke', REPO / 'infra/scripts/phase/c06_static_smoke.py')
c06 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(c06)

START = base.START
RUN = 'smoke1'
ORIGIN = datetime(2026, 12, 1, 10, 0, 0, tzinfo=timezone.utc)  # the fake clock reads START at this UTC time
TOP_KEYS = ['bounds', 'configuration', 'consumer_storage_access', 'dialect', 'grace_seconds', 'run_id', 'scenario', 'schema_version',
            'source_commit', 'subject_session_timeout_ms', 'trials', 'witness_session_timeout_ms']
BOUND_KEYS = ['deadline_after_witness_apply_seconds', 'delay_after_ready_seconds', 'minimum_after_delete_seconds', 'poll_interval_seconds',
              'quiet_seconds', 'readiness_cap_seconds', 'rebalance_threshold_seconds', 'rebalance_threshold_witness_stop_seconds',
              'subject_end_cap_seconds', 'successor_cap_seconds', 'trials']
TRIAL_KEYS = ['delete', 'fidelity', 'issued_to_successor_assigned_seen_seconds', 'kip345_notices', 'member_count', 'members', 'new_pod',
              'observation', 'observer_rebalanced', 'outcome', 'reason', 'readiness', 'roles_before_delete', 'same_node', 'same_partitions',
              'static_membership', 'stop_to_successor_assigned_seconds', 'stopped_end', 'stopped_member', 'stopped_member_role', 'subject_job',
              'successor_applied_at', 'trial', 'witness_job']
MEMBER_KEYS = ['consumer_errors', 'debug', 'group_instance_id', 'joins', 'joins_truncated', 'kip345_notices', 'log_read', 'log_truncated', 'node',
               'partition_events', 'pod', 'pod_uid', 'readiness_row', 'registered_utc', 'rows_truncated', 'session_timeout_ms',
               'stop_observed_utc', 'stop_receipt']
KIP345_LINE = ('%5|1.000|STATICMEMBER|rdkafka#consumer-1| [thrd:x]: Broker does not support KIP-345 (requires Apache Kafka >= v2.3.0): consumer configuration '
               '`group.instance.id` (c06-subject) will not take effect')
J1 = ('%7|1.000|JOINGROUP|rdkafka#consumer-1| [thrd:main]: GroupCoordinator/0: JoinGroup response: GenerationId 4, Protocol range, '
      'LeaderId rdkafka-mid-2, my MemberId rdkafka-mid-1, member metadata count 0: (no error)')
J1_LEADER = J1.replace('LeaderId rdkafka-mid-2', 'LeaderId rdkafka-mid-1 (me)').replace('metadata count 0', 'metadata count 2')


def iso(offset):
    """The UTC time, as the module stamps it, of the fake clock reading START + offset."""
    return c06.stamp(ORIGIN + timedelta(seconds=offset))


def line(kind, sequence, **fields):
    return json.dumps({'schema_version': 1, 'kind': kind, 'instance_id': 'x', 'row_sequence': sequence, **fields}) + '\n'


def pod_object(name, terminated=False, deletion=None, exit_code=0):
    """A pod as `kubectl get pod -o json` prints it."""
    state = ({'terminated': {'exitCode': exit_code, 'finishedAt': '2026-12-01T10:00:51Z', 'startedAt': '2026-12-01T09:59:00Z', 'reason': 'Completed'}}
             if terminated else {'running': {'startedAt': '2026-12-01T09:59:00Z'}})
    metadata = {'name': name, 'uid': 'uid-' + name}
    if deletion:
        metadata.update(deletionTimestamp=deletion, deletionGracePeriodSeconds=30)
    return {'metadata': metadata, 'spec': {'nodeName': 'n1'},
            'status': {'phase': 'Running', 'containerStatuses': [{'name': 'enrichment-consumer', 'state': state}]}}


class World:
    """The records of the members, as a function of the fake clock. Offsets are seconds after the trial's witness apply (its time zero)."""
    def __init__(self):
        self.ready = 20  # both members hold their assignments from this offset on; None means never
        self.subject_partitions = list(range(16))
        self.witness_partitions = list(range(16, 32))
        self.successor_partitions = list(range(16))
        self.witness_registers = True
        self.successor_registers = True
        self.successor_assigned = 10  # seconds after the successor apply, or None for never
        self.successor_assigned_at = None  # an offset after time zero, replacing successor_assigned
        self.extra_witness = []  # (offset, row line) pairs
        self.leader = 'subject'  # the member the trials stop; with 'witness' the witness's records stop at its delete and it gets a successor
        self.witness_exit_code = 0
        self.witness_successor_assigned = 10  # seconds after the witness successor apply
        self.times = {}  # trial -> {'witness', 'subject', 'successor', 'wsuccessor', 'deleted', 'wdeleted': times} in fake clock time

    @staticmethod
    def pods(number):
        stem = f'{RUN}-c1-r{number}-consumer-'
        return stem + 'subject-aaaaa', stem + 'witness-bbbbb', stem + 'subject-ccccc'

    @staticmethod
    def witness_successor(number):
        return f'{RUN}-c1-r{number}-consumer-witness-ddddd'

    def applied(self, job, now):
        number, role = int(re.search(r'-r([0-9])-consumer-(subject|witness)$', job).group(1)), job.rsplit('-', 1)[1]
        now -= START  # a World keeps times as seconds after the fake clock's START
        times = self.times.setdefault(number, {})
        if role == 'witness':
            times['wsuccessor' if 'witness' in times else 'witness'] = now  # the first witness apply stays the trial's time zero
        else:
            times['successor' if 'subject' in times else 'subject'] = now

    def deleted(self, number, now, pod):
        self.times.setdefault(number, {})['wdeleted' if 'witness' in pod else 'deleted'] = now - START

    def settings(self, subject):
        return {'group.instance.id': 'c06-subject' if subject else 'c06-witness', 'session.timeout.ms': '120000' if subject else '30000', 'debug': 'cgrp'}

    def registration(self, pod, subject, now):
        return {'kind': 'consumer_registration', 'pod_name': pod, 'pod_uid': 'uid-' + pod, 'node_name': 'n1', 'registered_utc': iso(now - 1),
                'effective_settings': self.settings(subject)}

    def visible(self, number, now):
        """directory -> (registration, record text or None, stop receipt or None) of the members registered at fake time now."""
        now -= START
        times = self.times.get(number, {})
        zero = times.get('witness')
        if zero is None:
            return {}
        first, witness, successor = self.pods(number)
        found = {}
        if now >= zero + 1:
            rows = ''
            if self.ready is not None and now >= zero + self.ready - 2:
                rows += line('partition_event', 1, event='assigned', partitions=self.subject_partitions, event_utc=iso(zero + self.ready - 2))
            deleted = times.get('deleted')
            if deleted is not None and now >= deleted + 1:
                rows += line('stop_observed', 2, event_utc=iso(deleted + 1))
            receipt = None
            if deleted is not None and now >= deleted + 3:
                receipt = {'kind': 'consumer_stop_receipt', 'shutdown_mode': 'close', 'shutdown_outcome': 'ok', 'stop_observed_utc': iso(deleted + 1),
                           'shutdown_started_utc': iso(deleted + 1), 'shutdown_ended_utc': iso(deleted + 2), 'rows': 2}
            found[first] = (self.registration(first, True, now), rows or None, receipt)
            if self.witness_registers:
                rows = ''
                if self.ready is not None and now >= zero + self.ready - 1:
                    rows += line('partition_event', 1, event='assigned', partitions=self.witness_partitions, event_utc=iso(zero + self.ready - 1))
                rows += ''.join(text for offset, text in self.extra_witness if now >= zero + offset)
                found[witness] = (self.registration(witness, False, now), rows or None, None)
        replaced = times.get('wsuccessor')
        if self.leader == 'witness' and replaced is not None and now >= replaced + 1:
            rows = (line('partition_event', 1, event='assigned', partitions=self.witness_partitions, event_utc=iso(replaced + self.witness_successor_assigned))
                    if now >= replaced + self.witness_successor_assigned else None)
            found[self.witness_successor(number)] = (self.registration(self.witness_successor(number), False, now), rows, None)
        applied = times.get('successor')
        if applied is not None and self.successor_registers and now >= applied + 1:
            at = zero + self.successor_assigned_at if self.successor_assigned_at is not None else (
                None if self.successor_assigned is None else applied + self.successor_assigned)
            rows = (line('partition_event', 1, event='assigned', partitions=self.successor_partitions, event_utc=iso(at))
                    if at is not None and now >= at else None)
            found[successor] = (self.registration(successor, True, now), rows, None)
        return found

    def watch_events(self, number, pod, now):
        """The watch events of a deleted pod (the first subject's or the witness's) that have arrived by fake time now."""
        now -= START
        deleted = self.times.get(number, {}).get('wdeleted' if 'witness' in pod else 'deleted')
        if deleted is None:
            return []
        code = self.witness_exit_code if 'witness' in pod else 0
        stamp_text = iso(deleted)
        planned = [(1, 'MODIFIED', pod_object(pod, False, stamp_text)), (2, 'MODIFIED', pod_object(pod, True, stamp_text, code)),
                   (3, 'DELETED', pod_object(pod, True, stamp_text, code))]
        return [{'type': kind, 'object': item, 'received_at': ORIGIN + timedelta(seconds=deleted + offset)}
                for offset, kind, item in planned if now >= deleted + offset]


class FakeWatch:
    def __init__(self, test, number, pod, started=True):
        self.test, self.number, self.pod, self.started = test, number, pod, started

    @property
    def events(self):
        return self.test.world.watch_events(self.number, self.pod, self.test.now) if self.started else []

    def stop(self):
        self.test.fake.calls.append((('STOP', 'watch'), 0, self.test.now))


class FakeLog:
    def __init__(self, test, path, started=True):
        self.test, self.path, self.started = test, path, started

    def stop(self):
        self.test.fake.calls.append((('STOP', 'log'), 0, self.test.now))


class SmokeFake(base.Fake):
    """The consumer fake plus the record listing, pod, Job and log commands of the smoke."""
    def __init__(self, test):
        super().__init__(test)
        self.confirm = {}  # job -> the confirmation listing (a dict)
        self.job_present = {}  # job -> output of `kubectl get job --ignore-not-found`
        self.pod_logs = {}  # pod -> text of `kubectl logs`
        self.log_codes = {}  # pod -> exit code of `kubectl logs`
        self.role_logs = {}  # pod -> text of the pre-delete role read, `kubectl logs` into <pod>-role.log
        self.job_delete_seconds = lambda job: 8 if job.endswith('consumer-subject') else 0
        self.delete_code = 0
        self.apply_failures = lambda job, count: False
        self.applies = {}
        self.pods_override = {}  # Job -> the pod items the listing returns

    def __call__(self, instance, args, seconds, output=None, maximum=4 * 1024 * 1024):
        args = list(map(str, args))
        test, world = self.test, self.test.world
        if args[:4] == ['az', 'storage', 'blob', 'list']:
            self.calls.append((tuple(args), seconds, test.now))
            prefix = args[args.index('--prefix') + 1]
            number = int(re.search(r'/r([0-9])/consumer/$', prefix).group(1))
            names = []
            for directory, (registration, rows, receipt) in sorted(world.visible(number, test.now).items()):
                names.append(prefix + directory + '/registration.json')
                self.blobs[names[-1]] = json.dumps(registration).encode()
                if rows is not None:
                    names.append(prefix + directory + '/record/000000.jsonl')
                    self.blobs[names[-1]] = rows.encode()
                if receipt is not None:
                    names.append(prefix + directory + '/stop-receipt.json')
                    self.blobs[names[-1]] = json.dumps(receipt).encode()
            Path(output).write_bytes(json.dumps([{'name': name} for name in names]).encode())
            return 0
        if args[:2] == ['kubectl', 'apply']:
            job = Path(args[3]).stem.removeprefix('rendered-')
            if re.search(r'-r[0-9]-consumer-(subject|witness)$', job):
                count = self.applies[job] = self.applies.get(job, 0) + 1
                world.applied(job, test.now)
                if self.apply_failures(job, count):
                    self.calls.append((tuple(args), seconds, test.now))
                    return 1
            return super().__call__(instance, args, seconds, output, maximum)
        if args[:3] == ['kubectl', 'delete', 'pod']:
            self.calls.append((tuple(args), seconds, test.now))
            world.deleted(int(re.search(r'-r([0-9])-consumer-', args[3]).group(1)), test.now, args[3])
            for hook in self.hooks:
                hook(args)
            return self.delete_code
        if args[:3] == ['kubectl', 'delete', 'job'] and re.search(r'-r[0-9]-consumer-(subject|witness)$', args[3]):
            self.calls.append((tuple(args), seconds, test.now))
            test.now += self.job_delete_seconds(args[3])
            for hook in self.hooks:
                hook(args)
            return self.responses.get(tuple(args), (0, ''))[0]
        if args[:3] == ['kubectl', 'get', 'pods'] and 'consumer-' in args[6]:
            job = args[6].removeprefix('job-name=')
            self.calls.append((tuple(args), seconds, test.now))
            if Path(output).name.startswith('confirm-'):
                content = self.confirm.get(job, {'items': []})
            else:
                number = int(re.search(r'-r([0-9])-consumer-', job).group(1))
                first, witness, _ = world.pods(number)
                content = {'items': self.pods_override.get(job, [pod_object(first if job.endswith('subject') else witness)])}
            Path(output).write_bytes(json.dumps(content).encode())
            return 0
        if args[:3] == ['kubectl', 'get', 'job']:
            self.calls.append((tuple(args), seconds, test.now))
            Path(output).write_bytes(self.job_present.get(args[3], '').encode())
            return 0
        if args[:2] == ['kubectl', 'logs'] and '-c' in args and '-f' not in args:
            self.calls.append((tuple(args), seconds, test.now))
            logs = self.role_logs if Path(output).name.endswith('-role.log') else self.pod_logs
            Path(output).write_bytes(logs.get(args[4], '').encode())
            return self.log_codes.get(args[4], 0)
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
        self.watch_started = True
        self.log_started = True
        self.subject_log = J1_LEADER + '\n'
        self.smoke = c06.Smoke(phase.Phase(), phase.Failure)
        self.set_roles(J1_LEADER, J1)

    def set_roles(self, subject, witness):
        """The role-read logs of both members' first pods in each trial: the default fixture makes the subject the leader."""
        for number in (1, 2, 3):
            first, second, _ = self.world.pods(number)
            self.fake.role_logs[first], self.fake.role_logs[second] = subject, witness

    def main(self, *argv):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return phase.main(list(argv))

    def sleep(self, seconds):
        self.now += seconds

    def utc(self):
        return ORIGIN + timedelta(seconds=self.now - START)

    def start_watch(self, instance, args):
        self.fake.calls.append((('START', 'watch', *args), 0, self.now))
        return FakeWatch(self, int(re.search(r'-r([0-9])-consumer-', args[3]).group(1)), args[3], self.watch_started)

    def start_log(self, instance, args, path):
        self.fake.calls.append((('START', 'log', *args), 0, self.now))
        if self.log_started:
            Path(path).write_text(self.subject_log)
        return FakeLog(self, path, self.log_started)

    def mocked(self):
        stack = contextlib.ExitStack()
        stack.enter_context(patch.object(phase.Phase, 'run', autospec=True, side_effect=self.fake))
        stack.enter_context(patch.object(phase.Phase, 'sleep', side_effect=self.sleep))
        stack.enter_context(patch.object(time, 'monotonic', side_effect=lambda: self.now))
        stack.enter_context(patch.object(c06.Smoke, 'utcnow', side_effect=self.utc))
        stack.enter_context(patch.object(c06.Smoke, 'start_watch', autospec=True, side_effect=self.start_watch))
        stack.enter_context(patch.object(c06.Smoke, 'start_log', autospec=True, side_effect=self.start_log))
        return stack

    def run_smoke(self):
        with self.mocked():
            return self.smoke.run()

    def saved(self):
        return json.loads((self.artifacts / 'phase-status.json').read_text())

    def trials(self):
        return self.saved()['c06_static_smoke']['trials']

    def subject(self, number):
        return phase.job_name(RUN, 'C1', 'consumer-subject', number)

    def witness(self, number):
        return phase.job_name(RUN, 'C1', 'consumer-witness', number)

    def calls(self, *verb):
        return [call for call in self.fake.calls if call[0][:len(verb)] == verb]

    def applied(self):
        """The member Jobs `kubectl apply` was called for, in order."""
        return [Path(call[0][3]).stem.removeprefix('rendered-') for call in self.calls('kubectl', 'apply')
                if re.search(r'-consumer-(subject|witness)\.yaml$', call[0][3])]

    def job_deletes(self, job):
        return [call for call in self.calls('kubectl', 'delete', 'job') if call[0][3] == job]

    def delete_job_command(self, job):
        return ('kubectl', 'delete', 'job', job, '-n', 'parchwell', '--ignore-not-found', '--cascade=foreground', '--wait=true',
                '--timeout=90s', '--request-timeout=30s')

    def check_job(self, attempt):
        return phase.job_name(RUN, 'C1', 'consumer-storage-check', attempt)


class CommandTests(SmokeTestCase):
    def test_prepare_writes_c06_c1(self):
        import os
        os.environ['GITHUB_RUN_ID'] = '123'
        os.environ['GITHUB_RUN_ATTEMPT'] = '1'
        self.assertEqual(0, self.main('prepare-c06-static-smoke'))
        exported = dict(entry.split('=', 1) for entry in (self.root / 'env').read_text().splitlines())
        state = json.loads((Path(exported['PARCHWELL_PRIVATE_DIRECTORY']) / 'phase.json').read_text())
        self.assertEqual(('C06', 'C1', 'C1', 'c06s-123-1', 'c06_static_smoke', 'smoke'),
                         tuple(state[key] for key in ('scenario', 'phase', 'configuration', 'run_id', 'purpose', 'run_kind')))

    def test_main_dispatch(self):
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
            self.assertEqual(1, self.main('run-c06-static-smoke'))
            self.assertEqual(2, self.main('run-c06-static-smoke', 'x'))
            self.assertEqual(11, self.main('prepare-c06-static-smoke'))
            self.assertEqual(2, self.main('prepare-c06-static-smoke', 'x'))
            self.assertEqual(12, self.main('collect-c06-static-smoke'))
            self.assertEqual(2, self.main('collect-c06-static-smoke', 'x'))
            self.assertEqual(['c06_static_smoke.py'] * 3, loaded)
            del loaded[:]
            self.assertEqual((11, 1, 12), tuple(self.main(command + '-c18-stop-smoke') for command in ('prepare', 'run', 'collect')))
            self.assertEqual(2, self.main('run-c18-stop-smoke', 'x'))
            self.assertEqual(['c18_stop_smoke.py'] * 3, loaded)

    def test_main_runs_the_module_smoke_with_phase_and_failure(self):
        seen = []

        class Loader:
            def create_module(self, spec):
                return None

            def exec_module(self, module):
                module.Smoke = lambda p, f: seen.append((type(p), f)) or types.SimpleNamespace(run=lambda: 0)

        with patch.object(importlib.util, 'spec_from_file_location', return_value=importlib.machinery.ModuleSpec('parchwell_stub', Loader())):
            self.assertEqual(0, self.main('run-c06-static-smoke'))
        self.assertEqual([(phase.Phase, phase.Failure)], seen)

    def test_c06_is_a_consumer_scenario(self):
        self.assertEqual({'C0': 'C0', 'C1': 'C1'}, phase.SCENARIOS['C06'])
        self.assertEqual(('C01', 'C02', 'C03', 'C04', 'C06', 'C07', 'C10', 'C14', 'C18', 'K02', 'K03', 'K04', 'C09', 'H02'), phase.CONSUMER_SCENARIOS)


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
            self.assertEqual(('not_attempted', 'consumer_storage_access_not_ready', self.subject(number), self.witness(number)),
                             (trial['outcome'], trial['reason'], trial['subject_job'], trial['witness_job']))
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
    def test_jobs_per_trial(self):
        self.assertEqual(0, self.run_smoke())
        expected = []
        for number in (1, 2, 3):
            expected += [f'smoke1-c1-r{number}-consumer-subject', f'smoke1-c1-r{number}-consumer-witness', f'smoke1-c1-r{number}-consumer-subject']
        self.assertEqual(expected, self.applied())
        trials = self.trials()
        self.assertEqual([('observed', None, 'honoured')] * 3, [(t['outcome'], t['reason'], t['static_membership']) for t in trials])
        first = trials[0]
        self.assertEqual(sorted(TRIAL_KEYS), sorted(first))
        self.assertEqual(3, first['member_count'])
        self.assertEqual(('leader', True, True, 0, False, True, True), (first['stopped_member_role'], first['new_pod'], first['fidelity'],
                         first['kip345_notices'], first['observer_rebalanced'], first['same_partitions'], first['same_node']))
        self.assertEqual({'outcome': 'ready', 'polls': 5, 'elapsed_seconds': 20, 'last_condition': 'ready'}, first['readiness'])
        self.assertEqual(('quiet', True), (first['observation']['end_reason'], first['stopped_end']['job_absent']))
        self.assertEqual(['c06-subject', 'c06-witness', 'c06-subject'], [first['members'][role]['group_instance_id'] for role in ('subject', 'witness', 'successor')])
        self.assertEqual({'shutdown_mode': 'close', 'shutdown_outcome': 'ok', 'stop_observed_utc': iso(51), 'shutdown_started_utc': iso(51),
                          'shutdown_ended_utc': iso(52)}, first['members']['subject']['stop_receipt'])
        self.assertEqual(0, first['stopped_end']['terminated']['exit_code'])

    def test_readiness_timeout(self):
        self.world.ready = None
        self.assertEqual(1, self.run_smoke())
        for number, trial in enumerate(self.trials(), 1):
            self.assertEqual(('not_attempted', 'readiness_not_observed'), (trial['outcome'], trial['reason']))
            self.assertEqual(('not_observed', 'not_assigned'), (trial['readiness']['outcome'], trial['readiness']['last_condition']))
            self.assertEqual(1, len(self.job_deletes(self.subject(number))))
            self.assertEqual(1, len(self.job_deletes(self.witness(number))))
        self.assertEqual([], self.calls('kubectl', 'delete', 'pod'))

    def test_final_listing_failure_keeps_the_members_and_reads_the_logs(self):
        original = c06.Smoke.read_record

        def read(smoke, prefix, tag):
            return ('list_failed', {}) if tag.endswith('-final') else original(smoke, prefix, tag)

        pods = self.world.pods(1)
        self.fake.pod_logs[pods[0]] = J1_LEADER + '\n'
        with patch.object(c06.Smoke, 'read_record', read):
            self.run_smoke()
        first = self.trials()[0]
        members = first['members']
        self.assertEqual(('observed', None, None), (first['outcome'], first['member_count'], first['observer_rebalanced']))
        self.assertEqual(([{'generation_id': 4, 'leader': True, 'member_count': 2}], 'leader'), (members['subject']['joins'], first['stopped_member_role']))
        self.assertEqual({'row_sequence': 1, 'partitions': list(range(16, 32))}, members['witness']['readiness_row'])
        self.assertTrue(members['witness']['log_read'])  # read although the listing failed
        self.assertTrue(members['successor']['log_read'])  # its directory was kept from the observation
        logs = [call[0][4] for call in self.calls('kubectl', 'logs')]
        self.assertIn(pods[1], logs)
        self.assertIn(pods[2], logs)
        self.assertEqual('undetermined', first['static_membership'])

    def test_readiness_timeout_with_one_registration_only(self):
        self.world.witness_registers = False  # the listing never shows two registrations
        self.assertEqual(1, self.run_smoke())
        for number, trial in enumerate(self.trials(), 1):
            self.assertEqual(('not_attempted', 'readiness_not_observed'), (trial['outcome'], trial['reason']))
            self.assertEqual('member_count', trial['readiness']['last_condition'])
            self.assertEqual(1, len(self.job_deletes(self.subject(number))))
            self.assertEqual(1, len(self.job_deletes(self.witness(number))))
        self.assertEqual([], self.calls('kubectl', 'delete', 'pod'))

    def test_readiness_conditions(self):
        cases = [('ready', {}), ('overlap', {'subject_partitions': list(range(17))}),
                 ('coverage', {'witness_partitions': list(range(16, 31))}), ('member_count', {'witness_registers': False})]
        for expected, changes in cases:
            with self.subTest(expected):
                self.world = World()
                for key, value in changes.items():
                    setattr(self.world, key, value)
                self.fake.calls.clear()
                self.assertEqual(0 if expected == 'ready' else 1, self.run_smoke())
                trial = self.trials()[0]
                self.assertEqual(expected, trial['readiness']['last_condition'])
                self.assertEqual('observed' if expected == 'ready' else 'not_attempted', trial['outcome'])

    def test_delete_after_delay_with_streams_started(self):
        self.assertEqual(0, self.run_smoke())
        calls = self.fake.calls
        first = next(index for index, call in enumerate(calls) if call[0][:3] == ('kubectl', 'delete', 'pod'))
        pod = self.world.pods(1)[0]
        self.assertEqual(('kubectl', 'delete', 'pod', pod, '-n', 'parchwell', '--wait=false', '--request-timeout=30s'), calls[first][0])
        self.assertEqual(START + 50, calls[first][2])
        starts = {}
        for index, call in enumerate(calls):
            if call[0][0] == 'START':
                starts.setdefault(call[0][1], index)
        self.assertLess(starts['watch'], first)
        self.assertLess(starts['log'], first)
        self.assertEqual(('START', 'watch', 'kubectl', 'get', 'pod', pod, '-n', 'parchwell', '--watch', '--output-watch-events', '-o', 'json',
                          '--request-timeout=0'), calls[starts['watch']][0])
        self.assertEqual(('START', 'log', 'kubectl', 'logs', '-f', '-n', 'parchwell', pod, '-c', 'enrichment-consumer', '--limit-bytes=1048576',
                          '--request-timeout=0'), calls[starts['log']][0])
        listings = [call for call in calls[:first] if call[0][:4] == ('az', 'storage', 'blob', 'list')]
        self.assertEqual(START + 50, listings[-1][2])  # the pre-delete poll, 30 s after the readiness poll at t = 20 s
        self.assertEqual(START + 20, listings[-2][2])
        self.assertEqual(iso(50), self.trials()[0]['delete']['issued_at'])

    def test_delete_failure(self):
        self.fake.delete_code = 1
        self.assertEqual(1, self.run_smoke())
        for number, trial in enumerate(self.trials(), 1):
            self.assertEqual(('not_attempted', 'delete_failed', 1), (trial['outcome'], trial['reason'], trial['delete']['exit_code']))
            self.assertEqual(1, len(self.job_deletes(self.subject(number))))
            self.assertEqual(1, len(self.job_deletes(self.witness(number))))

    def test_apply_failure_still_deletes_the_job(self):
        self.fake.apply_failures = lambda job, count: job.endswith('subject')
        self.assertEqual(1, self.run_smoke())
        self.assertEqual({('not_attempted', 'apply_failed')}, {(t['outcome'], t['reason']) for t in self.trials()})
        self.assertEqual(3, len([job for job in self.applied() if job.endswith('subject')]))
        self.assertEqual(3, len([call for call in self.calls('kubectl', 'delete', 'job') if call[0][3].endswith('subject')]))

    def test_pod_not_running(self):
        self.fake.pods_override[self.subject(1)] = [pod_object('a'), pod_object('b')]
        self.assertEqual(1, self.run_smoke())
        first = self.trials()[0]
        self.assertEqual(('not_attempted', 'pod_not_running'), (first['outcome'], first['reason']))
        self.assertEqual(2, len(self.calls('START', 'watch')))  # trial 1 started no stream; trials 2 and 3 did
        self.assertEqual(2, len(self.calls('kubectl', 'delete', 'pod')))
        self.assertEqual(1, len(self.job_deletes(self.subject(1))))
        self.assertEqual(1, len(self.job_deletes(self.witness(1))))
        self.assertEqual('observed', self.trials()[1]['outcome'])

    def test_rebalance_before_delete(self):
        self.world.extra_witness = [(30, line('partition_event', 2, event='revoked', partitions=[], event_utc=iso(30)))]
        self.assertEqual(1, self.run_smoke())
        for number, trial in enumerate(self.trials(), 1):
            self.assertEqual(('not_attempted', 'rebalanced_before_delete'), (trial['outcome'], trial['reason']))
            self.assertEqual(1, len(self.job_deletes(self.subject(number))))
        self.assertEqual([], self.calls('kubectl', 'delete', 'pod'))

    def test_stopped_end_unconfirmed(self):
        self.fake.confirm[self.subject(1)] = {'items': [{'metadata': {'name': 'left-over'}}]}
        self.assertEqual(1, self.run_smoke())
        trials = self.trials()
        self.assertEqual(('not_attempted', 'stopped_end_unconfirmed'), (trials[0]['outcome'], trials[0]['reason']))
        self.assertIsNone(trials[0]['stopped_end']['job_confirmed_at'])
        self.assertEqual([('not_attempted', 'safety_stop')] * 2, [(t['outcome'], t['reason']) for t in trials[1:]])
        self.assertEqual([self.subject(1), self.witness(1)], self.applied())

    def test_job_still_present(self):
        self.fake.job_present[self.subject(1)] = json.dumps({'kind': 'Job'})
        self.assertEqual(1, self.run_smoke())
        trials = self.trials()
        self.assertEqual(('not_attempted', 'job_still_present', False), (trials[0]['outcome'], trials[0]['reason'], trials[0]['stopped_end']['job_absent']))
        self.assertEqual([self.subject(1), self.witness(1)], self.applied()[:2])
        self.assertEqual(self.subject(2), self.applied()[2])  # the next trial started: there was no safety stop
        self.assertEqual(['observed'] * 2, [t['outcome'] for t in trials[1:]])

    def test_early_end_keeps_what_steps_two_to_eight_recorded(self):
        self.fake.job_present[self.subject(1)] = json.dumps({'kind': 'Job'})
        self.fake.pod_logs[self.world.pods(1)[0]] = J1.replace('LeaderId rdkafka-mid-2', 'LeaderId rdkafka-mid-1 (me)') + '\n'
        self.run_smoke()
        members = self.trials()[0]['members']
        self.assertEqual(sorted(c06.MEMBER_SHAPE), sorted(members['subject']))
        self.assertEqual(({'row_sequence': 1, 'partitions': list(range(16))}, self.world.pods(1)[0]),
                         (members['subject']['readiness_row'], members['subject']['pod']))
        self.assertEqual((True, [{'generation_id': 4, 'leader': True, 'member_count': 2}]), (members['subject']['log_read'], members['subject']['joins']))
        self.assertEqual({'row_sequence': 1, 'partitions': list(range(16, 32))}, members['witness']['readiness_row'])
        self.assertIsNone(members['successor'])

    def test_unreadable_registration_keeps_the_member(self):
        witness = self.world.pods(1)[1]
        original = self.smoke.read_object

        def read(path, tag):
            return None if path.endswith(witness + '/registration.json') else original(path, tag)

        with patch.object(self.smoke, 'read_object', read):
            self.run_smoke()
        first = self.trials()[0]
        member = first['members']['witness']
        self.assertEqual((None, None, True), (member['pod'], member['group_instance_id'], member['log_read']))
        self.assertTrue(member['partition_events'])  # its records and its log were still read
        self.assertEqual((3, None, 'undetermined'), (first['member_count'], first['fidelity'], first['static_membership']))
        self.assertEqual(0, first['kip345_notices'])

    def test_successor_apply_failure(self):
        self.fake.apply_failures = lambda job, count: job.endswith('subject') and count == 2
        self.assertEqual(1, self.run_smoke())
        first = self.trials()[0]
        self.assertEqual(('not_attempted', 'successor_apply_failed'), (first['outcome'], first['reason']))
        self.assertEqual(2, len(self.job_deletes(self.subject(1))))  # the first subject's, then the successor's

    def observation(self, assigned_at, delete_seconds, end, reason, applied=60):
        self.world.successor_assigned_at = assigned_at
        self.world.successor_assigned = None
        self.fake.job_delete_seconds = lambda job: delete_seconds if job.endswith('consumer-subject') else 0
        self.assertEqual(0 if reason == 'quiet' else 1, self.run_smoke())
        first = self.trials()[0]
        self.assertEqual((reason, iso(end), iso(applied)), (first['observation']['end_reason'], first['observation']['ended_at'],
                                                            first['successor_applied_at']))
        return first

    def test_observation_end_quiet_after_the_minimum(self):
        first = self.observation(80, 8, 200, 'quiet')  # assignment seen at 80 s; 150 s after the delete at 50 s is later than 80 + 60
        self.assertEqual((iso(80), 30.0), (first['observation']['successor_assigned_seen_at'], first['issued_to_successor_assigned_seen_seconds']))

    def test_observation_end_quiet_after_the_quiet_time(self):
        self.observation(160, 8, 220, 'quiet')

    def test_observation_end_successor_cap(self):
        first = self.observation(None, 8, 240, 'successor_cap')
        self.assertEqual(('undetermined', None), (first['static_membership'], first['observation']['successor_assigned_seen_at']))

    def test_observation_end_deadline(self):
        # The successor is applied at 160 s (the subject Job delete takes 108 s), so its cap would end at 340 s; the assignment is seen at 330 s.
        self.observation(330, 108, 350, 'deadline', applied=160)

    def test_cleanup_failure_sets_safety_stop(self):
        self.fake.confirm[self.witness(1)] = {'items': [{'metadata': {'name': 'left-over'}}]}
        self.assertEqual(1, self.run_smoke())
        trials = self.trials()
        self.assertEqual(('observed', 'honoured'), (trials[0]['outcome'], trials[0]['static_membership']))
        self.assertEqual([('not_attempted', 'safety_stop')] * 2, [(t['outcome'], t['reason']) for t in trials[1:]])

    def test_watch_and_log_not_started(self):
        self.watch_started = self.log_started = False
        self.assertEqual(1, self.run_smoke())
        first = self.trials()[0]
        self.assertEqual(START + 110, self.job_deletes(self.subject(1))[0][2])  # step 8 ends 60 s after the delete issued at 50 s
        self.assertEqual(('observed', False, None), (first['outcome'], first['stopped_end']['watch_started'], first['stopped_end']['terminated']))
        subject = first['members']['subject']
        self.assertEqual((False, None, []), (subject['log_read'], subject['kip345_notices'], subject['joins']))
        self.assertEqual(('unknown', 'undetermined'), (first['stopped_member_role'], first['static_membership']))

    def test_logs_read_before_pod_delete(self):
        self.subject_log = KIP345_LINE + '\n' + J1_LEADER + '\n'
        log_path = self.private / f'{self.subject(1)}-stream.log'
        self.fake.hooks.append(lambda args: log_path.write_text('') if args[:3] == ['kubectl', 'delete', 'job'] and args[3] == self.subject(1) else None)
        self.assertEqual(0, self.run_smoke())  # a KIP-345 notice makes the label not_sent, which is a finding, not a failure
        first = self.trials()[0]
        self.assertEqual(1, first['members']['subject']['kip345_notices'])  # parsed before the Job delete emptied the file
        calls = self.fake.calls
        stops = [index for index, call in enumerate(calls) if call[0] == ('STOP', 'log')]
        deletes = [index for index, call in enumerate(calls) if call[0][:3] == ('kubectl', 'delete', 'job') and call[0][3] == self.subject(1)]
        reads = {call[0][4]: index for index, call in enumerate(calls) if call[0][:2] == ('kubectl', 'logs') and '-f' not in call[0]}
        self.assertLess(stops[0], deletes[0])
        witness_pod, successor_pod = self.world.pods(1)[1], self.world.pods(1)[2]
        self.assertLess(reads[witness_pod], deletes[1])
        self.assertLess(reads[successor_pod], deletes[1])
        witness_delete = next(index for index, call in enumerate(calls) if call[0][:3] == ('kubectl', 'delete', 'job') and call[0][3] == self.witness(1))
        self.assertLess(reads[witness_pod], witness_delete)
        self.assertLess(reads[successor_pod], witness_delete)
        self.assertEqual(('kubectl', 'logs', '-n', 'parchwell', witness_pod, '-c', 'enrichment-consumer', '--limit-bytes=1048576',
                          '--request-timeout=30s'), calls[reads[witness_pod]][0])

    def pod_deletes(self):
        return [call[0][3] for call in self.calls('kubectl', 'delete', 'pod')]

    def test_subject_leader_is_stopped(self):
        self.assertEqual(0, self.run_smoke())
        expected = []
        for number in (1, 2, 3):
            expected += [self.subject(number), self.witness(number), self.subject(number)]
        self.assertEqual(expected, self.applied())
        for trial in self.trials():
            self.assertEqual(('subject', {'subject': 'leader', 'witness': 'follower'}, 'honoured', 'leader'),
                             (trial['stopped_member'], trial['roles_before_delete'], trial['static_membership'], trial['stopped_member_role']))

    def witness_leads(self):
        self.world.leader = 'witness'
        self.set_roles(J1, J1_LEADER)
        self.subject_log = J1_LEADER + '\n'  # the stream of the stopped member, here the witness

    def test_witness_leader_is_stopped(self):
        self.witness_leads()
        self.assertEqual(0, self.run_smoke())
        expected = []
        for number in (1, 2, 3):
            expected += [self.subject(number), self.witness(number), self.witness(number)]
        self.assertEqual(expected, self.applied())
        self.assertEqual([self.world.pods(number)[1] for number in (1, 2, 3)], self.pod_deletes())
        first = self.trials()[0]
        witness_pod = self.world.pods(1)[1]
        self.assertEqual(witness_pod, self.calls('START', 'watch')[0][0][5])
        self.assertEqual(witness_pod, self.calls('START', 'log')[0][0][7])
        self.assertTrue((self.private / f'{self.witness(1)}-stream.log').exists())
        successor = first['members']['successor']
        self.assertEqual(('witness', self.world.witness_successor(1), 'c06-witness', True, None, 'honoured'),
                         (first['stopped_member'], successor['pod'], successor['group_instance_id'], first['fidelity'],
                          first['stop_to_successor_assigned_seconds'], first['static_membership']))
        self.assertEqual([('witness', 'honoured')] * 3, [(t['stopped_member'], t['static_membership']) for t in self.trials()])

    def test_leader_not_identified(self):
        different_generation = J1.replace('GenerationId 4', 'GenerationId 5')
        for roles in ((J1, J1), (J1_LEADER, J1_LEADER), ('', J1_LEADER), (J1_LEADER, different_generation)):
            with self.subTest(roles[0][-30:] + roles[1][-30:]):
                self.world, self.fake = World(), SmokeFake(self)
                self.set_roles(*roles)
                self.assertEqual(1, self.run_smoke())
                for number, trial in enumerate(self.trials(), 1):
                    self.assertEqual(('not_attempted', 'leader_not_identified', None), (trial['outcome'], trial['reason'], trial['stopped_member']))
                    self.assertEqual(1, len(self.job_deletes(self.subject(number))))
                    self.assertEqual(1, len(self.job_deletes(self.witness(number))))
                    pods = self.world.pods(number)  # plan 3.1 step 3: both pods' identity is kept
                    self.assertEqual((pods[0], 'uid-' + pods[0], 'n1'), tuple(trial['members']['subject'][key] for key in ('pod', 'pod_uid', 'node')))
                    self.assertEqual(pods[1], trial['members']['witness']['pod'])
                self.assertEqual([], self.calls('kubectl', 'delete', 'pod'))

    def test_role_read_failure_is_unknown(self):
        first = self.world.pods(1)[0]
        size = c06.LOG_BYTE_LIMIT
        cases = [('exit_code', 1, J1_LEADER, True), ('size_limit', 0, J1_LEADER + '\n' + 'x' * (size - len(J1_LEADER) - 1), True),
                 ('below_limit', 0, J1_LEADER + '\n' + 'x' * (size - 1 - len(J1_LEADER) - 1), False)]
        for name, code, text, unknown in cases:
            with self.subTest(name):
                self.world, self.fake = World(), SmokeFake(self)
                self.set_roles(J1_LEADER, J1)
                self.fake.log_codes[first] = code
                self.fake.role_logs[first] = text
                self.run_smoke()
                trial = self.trials()[0]
                if unknown:
                    self.assertEqual(('unknown', 'leader_not_identified', None), (trial['roles_before_delete']['subject'], trial['reason'], trial['stopped_member']))
                    self.assertNotIn(first, self.pod_deletes())
                else:
                    self.assertEqual(({'subject': 'leader', 'witness': 'follower'}, 'subject'), (trial['roles_before_delete'], trial['stopped_member']))
                    self.assertIn(first, self.pod_deletes())
        self.assertEqual(size - 1, len((J1_LEADER + '\n' + 'x' * (size - 1 - len(J1_LEADER) - 1)).encode()))

    def test_role_read_precedes_streams(self):
        self.assertEqual(0, self.run_smoke())
        calls = self.fake.calls
        pods = self.world.pods(1)
        reads = [index for index, call in enumerate(calls) if call[0][:2] == ('kubectl', 'logs') and '-c' in call[0] and '-f' not in call[0]][:2]
        for index, pod in zip(reads, pods[:2]):
            self.assertEqual(('kubectl', 'logs', '-n', 'parchwell', pod, '-c', 'enrichment-consumer', '--limit-bytes=1048576', '--request-timeout=30s'),
                             calls[index][0])
        self.assertTrue((self.private / f'{pods[0]}-role.log').exists() and (self.private / f'{pods[1]}-role.log').exists())
        starts = [index for index, call in enumerate(calls) if call[0][0] == 'START']
        delete = next(index for index, call in enumerate(calls) if call[0][:3] == ('kubectl', 'delete', 'pod'))
        self.assertEqual(2, len([index for index in starts if index < delete]))  # the watch and the log, both before the delete
        self.assertLess(reads[1], starts[0])
        self.assertLess(starts[1], delete)

    def test_witness_exit_code_is_kept(self):
        self.witness_leads()
        self.world.witness_exit_code = 1
        self.assertEqual(0, self.run_smoke())
        first = self.trials()[0]
        self.assertEqual(('observed', 1), (first['outcome'], first['stopped_end']['terminated']['exit_code']))


class ClassifyTests(unittest.TestCase):
    """The labels of 3.5, one case per row of the plan's list."""
    def member(self, pod, uid, identity, ready, events, **changes):
        member = {'pod': pod, 'pod_uid': uid, 'node': 'n1', 'registered_utc': '2026-12-01T09:59:00.0000000Z', 'group_instance_id': identity[0],
                  'session_timeout_ms': identity[1], 'debug': identity[2], 'readiness_row': ready, 'partition_events': events,
                  'consumer_errors': [], 'rows_truncated': False, 'stop_observed_utc': None, 'stop_receipt': None, 'log_read': True,
                  'log_truncated': False, 'kip345_notices': 0, 'joins': [{'generation_id': 3, 'leader': True, 'member_count': 2}],
                  'joins_truncated': False}
        member.update(changes)
        return member

    def trial(self):
        subject_ready = {'row_sequence': 1, 'partitions': list(range(16))}
        witness_ready = {'row_sequence': 3, 'partitions': list(range(16, 32))}
        return {
            'members': {
                'subject': self.member('sub-a', 'uid-a', ('c06-subject', '120000', 'cgrp'), subject_ready,
                                       [{'row_sequence': 1, 'event': 'assigned', 'partitions': list(range(16)), 'event_utc': '2026-12-01T09:59:30Z'}],
                                       stop_observed_utc='2026-12-01T10:00:00.900Z'),
                'witness': self.member('wit-a', 'uid-w', ('c06-witness', '30000', 'cgrp'), witness_ready,
                                       [{'row_sequence': 3, 'event': 'assigned', 'partitions': list(range(16, 32)), 'event_utc': '2026-12-01T09:59:31Z'}]),
                'successor': self.member('sub-b', 'uid-b', ('c06-subject', '120000', 'cgrp'), None,
                                         [{'row_sequence': 1, 'event': 'assigned', 'partitions': list(range(16)), 'event_utc': '2026-12-01T10:00:20.500Z'}])},
            'member_count': 3, 'delete': {'issued_at': '2026-12-01T10:00:00.000Z'},
            'observation': {'end_reason': 'quiet', 'successor_assigned_seen_at': '2026-12-01T10:00:26.100Z', 'observer_event_seen_at': None},
            'stopped_member': 'subject'}

    def label(self, trial):
        return c06.classify(trial)

    def observer_rebalance(self, trial, seen):
        observer = 'subject' if trial['stopped_member'] == 'witness' else 'witness'
        trial['members'][observer]['partition_events'].append({'row_sequence': 4, 'event': 'revoked', 'partitions': [], 'event_utc': seen})
        trial['observation']['observer_event_seen_at'] = seen
        return trial

    def test_1_defaults_are_honoured(self):
        labels = self.label(self.trial())
        self.assertEqual(('honoured', 19.6, 'leader', True, True, 0, False, True, True, 26.1),
                         (labels['static_membership'], labels['stop_to_successor_assigned_seconds'], labels['stopped_member_role'],
                          labels['fidelity'], labels['new_pod'], labels['kip345_notices'], labels['observer_rebalanced'], labels['same_partitions'],
                          labels['same_node'], labels['issued_to_successor_assigned_seen_seconds']))

    def test_2_kip345_notice_wins_over_every_other_value(self):
        trial = self.observer_rebalance(self.trial(), '2026-12-01T10:01:49.999Z')
        trial['members']['successor']['kip345_notices'] = 1
        trial['members']['successor']['group_instance_id'] = None
        self.assertEqual(('not_sent', 1), (self.label(trial)['static_membership'], self.label(trial)['kip345_notices']))

    def test_3_early_witness_rebalance_is_not_honoured(self):
        labels = self.label(self.observer_rebalance(self.trial(), '2026-12-01T10:01:49.999Z'))
        self.assertEqual(('not_honoured', True), (labels['static_membership'], labels['observer_rebalanced']))

    def test_4_the_boundary_is_not_earlier_than_110_seconds(self):
        self.assertEqual('undetermined', self.label(self.observer_rebalance(self.trial(), '2026-12-01T10:01:50.000Z'))['static_membership'])

    def test_5_successor_without_instance_id(self):
        trial = self.trial()
        trial['members']['successor']['group_instance_id'] = None
        labels = self.label(trial)
        self.assertEqual((False, 'undetermined'), (labels['fidelity'], labels['static_membership']))

    def test_6_witness_session_timeout_of_the_subject(self):
        trial = self.trial()
        trial['members']['witness']['session_timeout_ms'] = '120000'
        labels = self.label(trial)
        self.assertEqual((False, 'undetermined'), (labels['fidelity'], labels['static_membership']))

    def test_7_other_partitions(self):
        trial = self.trial()
        trial['members']['successor']['partition_events'][0]['partitions'] = list(range(15))
        labels = self.label(trial)
        self.assertEqual((False, 'undetermined'), (labels['same_partitions'], labels['static_membership']))

    def test_8_deadline_is_undetermined(self):
        trial = self.trial()
        trial['observation']['end_reason'] = 'deadline'
        self.assertEqual('undetermined', self.label(trial)['static_membership'])

    def test_9_no_successor(self):
        trial = self.trial()
        trial['members']['successor'], trial['member_count'] = None, 2
        labels = self.label(trial)
        self.assertEqual((None, None, 'undetermined'), (labels['new_pod'], labels['same_partitions'], labels['static_membership']))

    def test_10_same_pod_uid(self):
        trial = self.trial()
        trial['members']['successor']['pod_uid'] = 'uid-a'
        labels = self.label(trial)
        self.assertEqual((False, 'undetermined'), (labels['new_pod'], labels['static_membership']))

    def test_11_witness_log_not_read(self):
        trial = self.trial()
        trial['members']['witness'].update(log_read=False, log_truncated=None, kip345_notices=None, joins=[], joins_truncated=None)
        labels = self.label(trial)
        self.assertEqual((None, 'undetermined'), (labels['kip345_notices'], labels['static_membership']))

    def test_12_witness_record_not_read(self):
        trial = self.trial()
        trial['members']['witness']['partition_events'] = None
        labels = self.label(trial)
        self.assertEqual((None, 'undetermined'), (labels['observer_rebalanced'], labels['static_membership']))

    def test_13_another_node_is_a_label_only(self):
        trial = self.trial()
        trial['members']['successor']['node'] = 'n2'
        labels = self.label(trial)
        self.assertEqual((False, 'honoured'), (labels['same_node'], labels['static_membership']))

    def test_14_witness_rebalance_with_the_witness_log_not_read(self):
        trial = self.observer_rebalance(self.trial(), '2026-12-01T10:01:49.999Z')
        trial['members']['witness'].update(log_read=False, log_truncated=None, kip345_notices=None, joins=[], joins_truncated=None)
        labels = self.label(trial)
        self.assertEqual((None, 'undetermined'), (labels['kip345_notices'], labels['static_membership']))

    def test_15_worker_times_have_seven_fractional_digits(self):
        trial = self.trial()
        trial['members']['subject']['stop_observed_utc'] = '2026-12-01T10:00:00.9000000Z'
        trial['members']['successor']['partition_events'][0]['event_utc'] = '2026-12-01T10:00:20.5000000Z'
        labels = self.label(trial)
        self.assertEqual((19.6, 'honoured'), (labels['stop_to_successor_assigned_seconds'], labels['static_membership']))

    def test_16_witness_without_debug(self):
        trial = self.trial()
        trial['members']['witness']['debug'] = None
        labels = self.label(trial)
        self.assertEqual((False, 'undetermined'), (labels['fidelity'], labels['static_membership']))

    def test_17_follower(self):
        trial = self.trial()
        trial['members']['subject']['joins'] = [{'generation_id': 3, 'leader': True, 'member_count': 2}, {'generation_id': 4, 'leader': False, 'member_count': 2}]
        labels = self.label(trial)
        self.assertEqual(('follower', 'honoured'), (labels['stopped_member_role'], labels['static_membership']))

    def test_18_truncated_log_gives_unknown_role(self):
        trial = self.trial()
        trial['members']['subject']['log_truncated'] = True
        labels = self.label(trial)
        self.assertEqual(('unknown', 'honoured'), (labels['stopped_member_role'], labels['static_membership']))

    def test_19_log_read_without_joins_gives_unknown_role(self):
        trial = self.trial()
        trial['members']['subject'].update(log_read=True, log_truncated=False, joins=[])
        labels = self.label(trial)
        self.assertEqual(('unknown', 'honoured'), (labels['stopped_member_role'], labels['static_membership']))

    def witness_stop(self):
        """A trial in which the witness was stopped: the successor carries the witness triple and the subject is the observer."""
        trial = self.trial()
        members = trial['members']
        members['subject']['stop_observed_utc'] = None
        members['witness']['stop_observed_utc'] = None
        members['successor'].update(group_instance_id='c06-witness', session_timeout_ms='30000', pod='wit-b', pod_uid='uid-wb',
                                    partition_events=[{'row_sequence': 1, 'event': 'assigned', 'partitions': list(range(16, 32)),
                                                       'event_utc': '2026-12-01T10:00:10.000Z'}])
        trial['stopped_member'] = 'witness'
        return trial

    def test_20_witness_stop_threshold(self):
        early = self.label(self.observer_rebalance(self.witness_stop(), '2026-12-01T10:00:24.999Z'))
        self.assertEqual(('not_honoured', True), (early['static_membership'], early['observer_rebalanced']))
        boundary = self.label(self.observer_rebalance(self.witness_stop(), '2026-12-01T10:00:25.000Z'))
        self.assertEqual('undetermined', boundary['static_membership'])

    def test_21_witness_stop_fidelity(self):
        labels = self.label(self.witness_stop())
        self.assertEqual((True, 'honoured'), (labels['fidelity'], labels['static_membership']))
        trial = self.witness_stop()
        trial['members']['successor']['group_instance_id'] = 'c06-subject'
        labels = self.label(trial)
        self.assertEqual((False, 'undetermined'), (labels['fidelity'], labels['static_membership']))

    def test_22_witness_stop_has_no_stop_time(self):
        labels = self.label(self.witness_stop())
        self.assertEqual((None, True, 'honoured'), (labels['stop_to_successor_assigned_seconds'], labels['same_partitions'], labels['static_membership']))

    def test_23_no_stopped_member(self):
        trial = self.trial()
        trial['stopped_member'] = None
        labels = self.label(trial)
        self.assertEqual(('undetermined', 'unknown'), (labels['static_membership'], labels['stopped_member_role']))


class TimeTests(unittest.TestCase):
    def test_parse_time(self):
        self.assertEqual(datetime(2026, 12, 1, 10, 0, 0, 900000, tzinfo=timezone.utc), c06.parse_time('2026-12-01T10:00:00.9000000Z'))
        self.assertEqual(datetime(2026, 12, 1, 10, 0, 0, 123456, tzinfo=timezone.utc), c06.parse_time('2026-12-01T10:00:00.1234567Z'))
        self.assertEqual(datetime(2026, 12, 1, 10, 0, 0, tzinfo=timezone.utc), c06.parse_time('2026-12-01T10:00:00Z'))
        self.assertEqual(datetime(2026, 12, 1, 10, 0, 0, 500000, tzinfo=timezone.utc), c06.parse_time('2026-12-01T10:00:00.5Z'))
        for text in ('2026-12-01T10:00:00.12345678Z', '2026-12-01T10:00:00+00:00', '2026-12-01 10:00:00Z', '2026-13-01T10:00:00Z', None, 5, ''):
            self.assertIsNone(c06.parse_time(text), text)

    def test_stamp_has_milliseconds(self):
        self.assertEqual('2026-12-01T10:00:00.123Z', c06.stamp(datetime(2026, 12, 1, 10, 0, 0, 123999, tzinfo=timezone.utc)))
        self.assertIsNone(c06.stamp(None))


class ExitTests(unittest.TestCase):
    def trial(self, outcome='observed', label='honoured'):
        return {'outcome': outcome, 'static_membership': label, 'stopped_member_role': 'leader'}

    def test_exit_status(self):
        good = self.trial()
        self.assertEqual(0, c06.exit_status([good] * 3))
        self.assertEqual(0, c06.exit_status([good, good, self.trial(label='not_honoured')]))
        self.assertEqual(0, c06.exit_status([good, good, self.trial(label='not_sent')]))
        self.assertEqual(1, c06.exit_status([good, good, self.trial(label='undetermined')]))
        self.assertEqual(1, c06.exit_status([good, good, self.trial('not_attempted', None)]))
        self.assertEqual(0, c06.exit_status([{**good, 'stopped_member_role': 'unknown'}] * 3))


class LogTests(unittest.TestCase):
    def test_join_lines(self):
        cases = [
            (J1, [{'generation_id': 4, 'leader': False, 'member_count': 0}]),
            (J1_LEADER, [{'generation_id': 4, 'leader': True, 'member_count': 2}]),
            (J1.replace('(no error)', 'Broker: Unknown member'), []),
            (J1.replace('GenerationId 4', 'GenerationId -1'), [{'generation_id': -1, 'leader': False, 'member_count': 0}]),
            (J1 + '\n' + J1_LEADER, [{'generation_id': 4, 'leader': False, 'member_count': 0}, {'generation_id': 4, 'leader': True, 'member_count': 2}])]
        for text, expected in cases:
            with self.subTest(text[-40:]):
                notices, joins, cut = c06.scan_log(text)
                self.assertEqual((0, expected, False), (notices, joins, cut))

    def test_two_joins_give_the_role_of_the_last(self):
        _, joins, _ = c06.scan_log(J1 + '\n' + J1_LEADER)
        trial = ClassifyTests().trial()
        trial['members']['subject']['joins'] = joins
        self.assertEqual('leader', c06.classify(trial)['stopped_member_role'])

    def test_notices_are_counted_by_line(self):
        self.assertEqual((2, [], False), c06.scan_log(KIP345_LINE + '\nother\n' + KIP345_LINE + '\n'))

    def test_more_than_sixteen_joins_keep_the_last_sixteen(self):
        lines = [J1.replace('GenerationId 4', f'GenerationId {number}') for number in range(20)]
        notices, joins, cut = c06.scan_log('\n'.join(lines))
        self.assertEqual((0, True, list(range(4, 20))), (notices, cut, [join['generation_id'] for join in joins]))

    def test_read_log_fields(self):
        import tempfile
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / 'log'
            path.write_text(KIP345_LINE + '\n' + J1 + '\n')
            self.assertEqual({'log_read': True, 'log_truncated': False, 'kip345_notices': 1,
                              'joins': [{'generation_id': 4, 'leader': False, 'member_count': 0}], 'joins_truncated': False}, c06.read_log(path, True))
            self.assertEqual({'log_read': False, 'log_truncated': None, 'kip345_notices': None, 'joins': [], 'joins_truncated': None},
                             c06.read_log(path, False))
            self.assertFalse(c06.read_log(Path(temporary) / 'missing', True)['log_read'])
            path.write_bytes(b'x' * c06.LOG_BYTE_LIMIT)
            self.assertTrue(c06.read_log(path, True)['log_truncated'])


class CollectTests(SmokeTestCase):
    def document(self):
        return json.loads((self.artifacts / 'c06-static-smoke' / 'c06-static-smoke.json').read_text())

    def test_collect_without_run_state(self):
        self.assertEqual(0, self.smoke.collect())
        document = self.document()
        self.assertEqual(TOP_KEYS, sorted(document))
        self.assertIsNone(document['consumer_storage_access'])
        self.assertEqual(('c06_static_smoke', 2, 'C06', 'C1', 30, 120000, 30000, 'smoke1'),
                         tuple(document[key] for key in ('dialect', 'schema_version', 'scenario', 'configuration', 'grace_seconds',
                                                         'subject_session_timeout_ms', 'witness_session_timeout_ms', 'run_id')))
        self.assertEqual(BOUND_KEYS, sorted(document['bounds']))
        self.assertEqual({'trials': 3, 'readiness_cap_seconds': 120, 'poll_interval_seconds': 5, 'delay_after_ready_seconds': 30,
                          'subject_end_cap_seconds': 60, 'successor_cap_seconds': 180, 'quiet_seconds': 60, 'minimum_after_delete_seconds': 150,
                          'deadline_after_witness_apply_seconds': 350, 'rebalance_threshold_seconds': 110,
                          'rebalance_threshold_witness_stop_seconds': 25}, document['bounds'])
        for number, trial in enumerate(document['trials'], 1):
            self.assertEqual(sorted(TRIAL_KEYS), sorted(trial))
            self.assertEqual((number, 'not_attempted', 'run_not_started', self.subject(number), self.witness(number), {'subject': None, 'witness': None, 'successor': None}),
                             (trial['trial'], trial['outcome'], trial['reason'], trial['subject_job'], trial['witness_job'], trial['members']))

    def test_collect_after_failure_and_keys(self):
        self.world.extra_witness = [(2, line('consumer_error', 2, source='consume', error_code=-185, is_fatal=False, reason='secret-text', event_utc=iso(2)))]
        self.fake.pod_logs[self.world.pods(1)[2]] = KIP345_LINE + '\n' + J1 + '\n'
        self.assertEqual(0, self.run_smoke())
        state = self.saved()
        state['c06_static_smoke']['trials'] = state['c06_static_smoke']['trials'][:1]
        state['c06_static_smoke']['trials'][0]['extra_key'] = 'secret-text'
        (self.artifacts / 'phase-status.json').write_text(json.dumps(state))
        self.assertEqual(0, self.smoke.collect())
        text = (self.artifacts / 'c06-static-smoke' / 'c06-static-smoke.json').read_text()
        document = self.document()
        self.assertEqual(TOP_KEYS, sorted(document))
        self.assertEqual({'outcome': 'ready', 'attempts': 1, 'elapsed_seconds': 0, 'last_failure': None, 'probe_delete_failed': False},
                         document['consumer_storage_access'])
        first, second, third = document['trials']
        self.assertEqual(sorted(TRIAL_KEYS), sorted(first))
        self.assertEqual(['subject', 'successor', 'witness'], sorted(first['members']))
        for member in first['members'].values():
            self.assertEqual(MEMBER_KEYS, sorted(member))
        for forbidden in ('secret-text', 'STATICMEMBER', 'JOINGROUP', 'rdkafka-mid-1'):
            self.assertNotIn(forbidden, text)
        successor = first['members']['successor']
        self.assertEqual((1, [{'generation_id': 4, 'leader': False, 'member_count': 0}]), (successor['kip345_notices'], successor['joins']))
        self.assertEqual(('not_sent', 1), (first['static_membership'], first['kip345_notices']))
        witness = first['members']['witness']
        self.assertEqual([{'row_sequence': 2, 'source': 'consume', 'error_code': -185, 'is_fatal': False, 'event_utc': iso(2)}], witness['consumer_errors'])
        self.assertEqual([('not_attempted', 'run_not_started')] * 2, [(t['outcome'], t['reason']) for t in (second, third)])

    def test_rows_truncated(self):
        self.world.extra_witness = [(60, line('partition_event', sequence, event='revoked', partitions=[], event_utc=iso(60))) for sequence in range(2, 71)]
        self.fake.pod_logs[self.world.pods(1)[1]] = '\n'.join([J1] * 20) + '\n'
        self.run_smoke()
        state = self.saved()
        state['c06_static_smoke']['trials'] = state['c06_static_smoke']['trials'][:1]
        (self.artifacts / 'phase-status.json').write_text(json.dumps(state))
        self.assertEqual(0, self.smoke.collect())
        witness = self.document()['trials'][0]['members']['witness']
        self.assertEqual((64, True), (len(witness['partition_events']), witness['rows_truncated']))
        self.assertEqual((16, True), (len(witness['joins']), witness['joins_truncated']))

    def test_labels_use_the_full_row_list(self):
        self.world.extra_witness = [(60, line('partition_event', sequence, event='revoked', partitions=[], event_utc=iso(60))) for sequence in range(2, 71)]
        self.run_smoke()
        witness = self.trials()[0]['members']['witness']
        self.assertEqual(70, len(witness['partition_events']))  # the state holds the full list; only the evidence file cuts it to 64
        self.assertTrue(self.trials()[0]['observer_rebalanced'])

    def test_collect_with_a_storage_check_but_no_saved_trial_writes_null_access(self):
        state = self.saved()
        state['consumer_storage_access'] = {'outcome': 'ready', 'attempts': 1, 'elapsed_seconds': 0, 'last_failure': None, 'probe_delete_failed': False}
        (self.artifacts / 'phase-status.json').write_text(json.dumps(state))
        self.assertEqual(0, self.smoke.collect())
        self.assertIsNone(self.document()['consumer_storage_access'])

    def test_collect_normalizes_what_the_state_holds(self):
        self.run_smoke()
        state = self.saved()
        trial = state['c06_static_smoke']['trials'][0]
        trial.update(reason='anything', static_membership='maybe', stopped_member_role='x')
        trial['observation']['end_reason'] = 'later'
        (self.artifacts / 'phase-status.json').write_text(json.dumps(state))
        self.assertEqual(0, self.smoke.collect())
        first = self.document()['trials'][0]
        self.assertEqual((1, None, None, None, None), (first['trial'], first['reason'], first['static_membership'], first['stopped_member_role'],
                                                      first['observation']['end_reason']))

    def test_collect_fails_only_when_it_cannot_write(self):
        (self.artifacts / 'c06-static-smoke').write_text('a file where the directory belongs')
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(1, self.smoke.collect())


if __name__ == '__main__':
    unittest.main()
