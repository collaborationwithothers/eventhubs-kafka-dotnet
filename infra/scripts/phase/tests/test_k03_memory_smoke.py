"""Synthetic tests of the K03 memory smoke (plan k03-memory-smoke, pull request 2, k03-smoke-script): a scripted command runner and a fake clock.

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
SPEC = importlib.util.spec_from_file_location('k03_memory_smoke', REPO / 'infra/scripts/phase/k03_memory_smoke.py')
k03 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(k03)

START = base.START
RUN = 'smoke1'
ORIGIN = datetime(2026, 12, 15, 9, 0, 0, tzinfo=timezone.utc)  # the fake clock reads START at this UTC time
LIFECYCLE = 'infra/scripts/lifecycle/lifecycle.sh'
TOP_KEYS = ['bounds', 'configuration', 'consumer_storage_access', 'dialect', 'run_id', 'scenario', 'schema_version', 'source_commit', 'trials']
BOUND_KEYS = ['final_read_cap_seconds', 'limits_mib', 'member_end_cap_seconds', 'poll_interval_seconds', 'readiness_cap_seconds',
              'row_limit', 'run_budget_seconds', 'trial_worst_case_seconds', 'trials']
TRIAL_KEYS = ['loadgen', 'members', 'outcome', 'readiness', 'reason', 'subject_job', 'subject_memory_limit_mib', 'trial', 'witness_job']
MEMBER_KEYS = ['completion_receipt', 'consumer_errors', 'container', 'job_end', 'node', 'partition_events', 'pod', 'pod_phase', 'pod_reason',
               'pod_uid', 'processed', 'record_read', 'registration', 'resource']
REGISTRATION = {'cgroup_v2': True, 'cpu_max': '150000 100000', 'memory_max': '4294967296', 'server_gc': False,
                'gc_total_available_memory_bytes': 3221225472}
VALUE_KEYS = ['memory_current', 'memory_peak', 'memory_events_max', 'memory_events_oom', 'memory_events_oom_kill', 'gc_total_memory_bytes',
              'gc_heap_size_bytes', 'gc_committed_bytes']
LIMITS = [4096, 1024, 512, 256]
LOADGEN_START, LOADGEN_END = '2026-12-15T10:00:00Z', '2026-12-15T10:02:40Z'


def iso(offset):
    """The UTC time, as the module stamps it, of the fake clock reading START + offset."""
    return k03.k02.stamp(ORIGIN + timedelta(seconds=offset))


def line(kind, sequence, **fields):
    return json.dumps({'schema_version': 1, 'kind': kind, 'instance_id': 'x', 'row_sequence': sequence, **fields}) + '\n'


def resource(sequence, current, peak=None, maximum=0, oom=0, oom_kill=0, offset=0, gc_total=1, gc_heap=2, gc_committed=3):
    """A K03 resource row: the eight value keys of plan 3A.5 and the time."""
    return line('resource', sequence, memory_current=current, memory_peak=peak, memory_events_max=maximum, memory_events_oom=oom,
                memory_events_oom_kill=oom_kill, gc_total_memory_bytes=gc_total, gc_heap_size_bytes=gc_heap, gc_committed_bytes=gc_committed,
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
        self.list_seconds = 0  # fake seconds each record listing takes
        self.etags = {}  # blob name -> ETag, for the blobs whose show and download this fake answers itself (the race tests)
        self.after_show = {}  # blob name -> bytes appended to the blob right after its show
        self.download_codes = {}  # blob name -> exit code of its download
        self.short_download = set()  # blob names whose download writes one byte too few
        self.show_text = {}  # blob name -> the text its show prints, in place of the properties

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
            test.now += self.list_seconds
            return 0
        name = args[args.index('--name') + 1] if '--name' in args else None
        if args[:3] == ['az', 'storage', 'blob'] and args[3] == 'show' and name in self.etags | self.show_text:
            self.calls.append((tuple(args), seconds, test.now))
            content = self.blobs[name]
            text = self.show_text.get(name, json.dumps({'contentLength': len(content), 'etag': self.etags.get(name)}))
            Path(output).write_bytes(text.encode())
            self.blobs[name] = content + self.after_show.get(name, b'')
            if name in self.etags and name in self.after_show:
                self.etags[name] = 'e2'
            return 1 if name in self.download_codes and self.download_codes[name] == 'show' else 0
        if args[:3] == ['az', 'storage', 'blob'] and args[3] == 'download' and name in self.etags:
            self.calls.append((tuple(args), seconds, test.now))
            if '--if-match' in args and args[args.index('--if-match') + 1] != self.etags[name]:
                return 1
            if self.download_codes.get(name):
                return self.download_codes[name]
            content = self.blobs[name]
            if '--start-range' in args:
                content = content[int(args[args.index('--start-range') + 1]):int(args[args.index('--end-range') + 1]) + 1]
            Path(args[args.index('--file') + 1]).write_bytes(content[:-1] if name in self.short_download else content)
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
        state.update(run_id=RUN, scenario='K03', phase='C0', configuration='C0')
        (self.private / 'phase.json').write_text(json.dumps(state))
        os.environ['PARCHWELL_SCENARIO'] = 'K03'
        self.run_id = RUN
        self.world = World()
        self.fake = SmokeFake(self)
        self.smoke = k03.Smoke(phase.Phase(), phase.Failure)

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
        stack.enter_context(patch.object(k03.Smoke, 'utcnow', side_effect=self.utc))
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
        return self.saved()['k03_memory_smoke']['trials']

    def evidence(self):
        return json.loads((self.artifacts / 'k03-memory-smoke' / 'k03-memory-smoke.json').read_text())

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
                    found.append((values['mode'], values['repeat'], values.get('consumer_memory_limit_mib')))
        return found

    def job_deletes(self):
        return [call[0][3] for call in self.calls('kubectl', 'delete', 'job') if re.search(r'-consumer-(subject|witness)$', call[0][3])]

    def check_job(self, attempt):
        return phase.job_name(RUN, 'C0', 'consumer-storage-check', attempt)


class ValuesTests(SmokeTestCase):
    def runtime(self, mode, **keywords):
        return phase.Phase().values(mode, 1, **keywords)['runtime']

    def set_scenario(self, scenario):
        state = json.loads((self.private / 'phase.json').read_text())
        state.update(scenario=scenario)
        (self.private / 'phase.json').write_text(json.dumps(state))

    def test_s2_the_limit_is_set_for_the_k03_subject_only(self):
        self.assertEqual(256, self.runtime('consumer-subject', subject_memory_limit_mib=256)['consumer_memory_limit_mib'])

    def test_s2_a_witness_a_loadgen_or_another_scenario_is_refused_by_values_and_render_with_no_command_run(self):
        for mode in ('consumer-witness', 'loadgen'):
            with self.subTest(mode=mode):
                with self.assertRaises(phase.Failure) as caught:
                    self.runtime(mode, subject_memory_limit_mib=256)
                self.assertEqual('subject_memory_limit_unsupported', str(caught.exception))
                with self.mocked(), self.assertRaises(phase.Failure) as caught:
                    phase.Phase().render(mode, 1, subject_memory_limit_mib=256)
                self.assertEqual('subject_memory_limit_unsupported', str(caught.exception))
        for scenario in ('K02', 'C02'):
            with self.subTest(scenario=scenario):
                self.set_scenario(scenario)
                with self.assertRaises(phase.Failure) as caught:
                    self.runtime('consumer-subject', subject_memory_limit_mib=256)
                self.assertEqual('subject_memory_limit_unsupported', str(caught.exception))
                with self.mocked(), self.assertRaises(phase.Failure):
                    phase.Phase().render('consumer-subject', 1, subject_memory_limit_mib=256)
        self.assertEqual([], self.fake.calls)

    def test_s2_the_two_limits_cannot_both_be_given(self):
        for scenario in ('K02', 'K03'):
            with self.subTest(scenario=scenario):
                self.set_scenario(scenario)
                with self.assertRaises(phase.Failure):
                    self.runtime('consumer-subject', subject_cpu_limit_millicores=400, subject_memory_limit_mib=256)

    def test_s2_the_cpu_limit_is_still_refused_for_k03(self):
        with self.assertRaises(phase.Failure) as caught:
            self.runtime('consumer-subject', subject_cpu_limit_millicores=400)
        self.assertEqual('subject_cpu_limit_unsupported', str(caught.exception))

    def test_s2_an_idle_mode_with_a_limit_is_refused_too(self):
        with self.assertRaises(phase.Failure) as caught:
            phase.Phase().values(phase.IDLE_MODE, 1, 'F04', 'C0', subject_memory_limit_mib=256)
        self.assertEqual('subject_memory_limit_unsupported', str(caught.exception))

    def test_s2_without_a_limit_the_values_are_those_of_today(self):
        for scenario, mode in (('K03', 'consumer-witness'), ('C02', 'consumer-subject'), ('K03', 'consumer-subject'), ('K02', 'consumer-subject')):
            with self.subTest(scenario=scenario, mode=mode):
                self.set_scenario(scenario)
                plain = phase.Phase().values(mode, 1)
                self.assertEqual(plain, phase.Phase().values(mode, 1, subject_memory_limit_mib=None))
                self.assertNotIn('consumer_memory_limit_mib', plain['runtime'])

    def test_s2_k03_is_a_consumer_scenario_with_two_phases(self):
        self.assertEqual({'C0': 'C0', 'C1': 'C1'}, phase.SCENARIOS['K03'])
        self.assertEqual(('K02', 'K03', 'K04', 'C09'), phase.CONSUMER_SCENARIOS[-4:])
        self.assertIn('enrichment', phase.Phase().values('consumer-subject', 1)['runtime']['enrichment_image'])

    def test_the_workflow_scenario_is_accepted_and_prepare_stop_and_report_run(self):
        self.assertEqual('K03', phase.scenario())
        self.assertEqual(0, self.main('prepare-stop'))
        os.environ.update(STEP_RESULTS='{}', JOB_STATUS='success', WORKLOAD='false', REQUIRED_STEPS='', PARCHWELL_PHASE='C0')
        self.assertEqual(0, self.main('report'))
        self.assertIn('K03', (self.root / 'summary').read_text().splitlines()[0])


class CommandTests(SmokeTestCase):
    def test_prepare_writes_k03_c0_with_the_k03s_prefix(self):
        os.environ['GITHUB_RUN_ID'] = '123'
        os.environ['GITHUB_RUN_ATTEMPT'] = '1'
        self.assertEqual(0, self.main('prepare-k03-memory-smoke'))
        exported = dict(entry.split('=', 1) for entry in (self.root / 'env').read_text().splitlines())
        state = json.loads((Path(exported['PARCHWELL_PRIVATE_DIRECTORY']) / 'phase.json').read_text())
        self.assertEqual(('K03', 'C0', 'C0', 'k03s-123-1', 'k03_memory_smoke', 'smoke'),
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
            self.assertEqual(1, self.main('run-k03-memory-smoke'))
            self.assertEqual(11, self.main('prepare-k03-memory-smoke'))
            self.assertEqual(12, self.main('collect-k03-memory-smoke'))
            for command in ('prepare', 'run', 'collect'):
                self.assertEqual(2, self.main(command + '-k03-memory-smoke', 'x'))
            self.assertEqual(['k03_memory_smoke.py'] * 3, loaded)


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
    def test_s1_four_trials_run_in_order_with_the_four_limits_on_the_subject_only(self):
        self.assertEqual(0, self.run_smoke())
        self.assertEqual([(mode, number, limit) for number, limit in ((1, 4096), (2, 1024), (3, 512), (4, 256))
                          for mode, limit in (('consumer-subject', limit), ('consumer-witness', None))], self.renders())
        self.assertEqual([self.job(mode, number) for number in (1, 2, 3, 4) for mode in ('consumer-subject', 'consumer-witness')], self.applied())
        self.assertEqual([self.job(mode, number) for number in (1, 2, 3, 4) for mode in ('consumer-subject', 'consumer-witness')],
                         self.job_deletes())
        self.assertEqual(LIMITS, [trial['subject_memory_limit_mib'] for trial in self.trials()])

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
        self.assertEqual([('consumer-subject', 1, 4096)], self.renders()[:1])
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
                state.pop('k03_memory_smoke', None)
                state.update(modes=[])
                (self.artifacts / 'phase-status.json').write_text(json.dumps(state))
                original = k03.Smoke.trial

                def trial(smoke, number, phase_state, original=original, elapsed=elapsed):
                    result = original(smoke, number, phase_state)
                    if number == 1:
                        self.now = START + elapsed  # the whole of trial 1 and the storage check took `elapsed` seconds
                    return result

                with patch.object(k03.Smoke, 'trial', trial):
                    self.run_smoke()
                self.assertEqual(expected, [item['outcome'] for item in self.trials()])
                if elapsed == 13000:
                    self.assertEqual({'run_budget_exhausted'}, {item['reason'] for item in self.trials()[1:]})
                    self.assertEqual([('consumer-subject', 1, 4096), ('consumer-witness', 1, None)], self.renders())


class EvidenceTests(SmokeTestCase):
    def fixture(self):
        self.world.rows['subject'] = [
            resource(2, 1000, 2000, 0, 0, 0, offset=1, gc_total=10, gc_heap=20, gc_committed=30),
            processed(3, '2026-12-15T09:00:30.000Z', '2026-12-15T09:00:30.200Z'),
            processed(4, '2026-12-15T09:00:31.000Z', '2026-12-15T09:00:31.450Z'), processed(5, '2026-12-15T09:00:32.000Z', '2026-12-15T09:00:32.800Z'),
            line('partition_event', 6, event='revoked', partitions=[1], event_utc=iso(40)),
            line('consumer_error', 7, source='error_handler', error_code=-185, is_fatal=False, event_utc=iso(41)),
            line('consumer_error', 8, source='error_handler', error_code=-185, is_fatal=False, event_utc=iso(42)),
            line('consumer_error', 9, source='error_handler', error_code=25, is_fatal=True, event_utc=iso(43)),
            resource(10, 41000, 50000, 3, 1, 0, offset=60, gc_total=11, gc_heap=21, gc_committed=31)]
        self.world.rows['witness'] = [resource(2, 500, None, offset=1), resource(3, 900, None, offset=90)]

    def test_s3_an_observed_trial_with_every_key(self):
        self.fixture()
        self.assertEqual(0, self.run_smoke())
        self.assertEqual(0, self.collect())
        document = self.evidence()
        self.assertEqual(sorted(TOP_KEYS), sorted(document))
        self.assertEqual(sorted(BOUND_KEYS), sorted(document['bounds']))
        self.assertEqual(('k03_memory_smoke', 1, RUN, 'K03', 'C0'), tuple(document[key] for key in ('dialect', 'schema_version', 'run_id', 'scenario', 'configuration')))
        self.assertEqual({'trials': 4, 'limits_mib': [4096, 1024, 512, 256], 'readiness_cap_seconds': 300, 'poll_interval_seconds': 5,
                          'member_end_cap_seconds': 900, 'final_read_cap_seconds': 300, 'trial_worst_case_seconds': 4410,
                          'run_budget_seconds': 16200, 'row_limit': 64}, document['bounds'])
        self.assertEqual('ready', document['consumer_storage_access']['outcome'])
        self.assertEqual(4, len(document['trials']))
        trial = document['trials'][0]
        self.assertEqual(sorted(TRIAL_KEYS), sorted(trial))
        self.assertEqual({'outcome': 'ready', 'polls': 5, 'elapsed_seconds': 20, 'last_condition': 'ready',
                          'condition_counts': {'ready': 1, 'list_failed': 0, 'download_failed': 0, 'row_invalid': 0, 'member_count': 1,
                                               'not_assigned': 3, 'overlap': 0, 'coverage': 0}}, trial['readiness'])
        self.assertEqual({'outcome': 'complete', 'started_at': LOADGEN_START, 'finished_at': LOADGEN_END}, trial['loadgen'])
        subject = trial['members']['subject']
        self.assertEqual(sorted(MEMBER_KEYS), sorted(subject))
        self.assertEqual((self.world.pod(1, 'subject'), 'uid-' + self.world.pod(1, 'subject'), 'n1'), (subject['pod'], subject['pod_uid'], subject['node']))
        self.assertEqual(REGISTRATION, subject['registration'])
        self.assertIsNone(subject['record_read'])
        self.assertEqual(['first', 'last', 'maximum', 'rows'], sorted(subject['resource']))
        self.assertEqual(2, subject['resource']['rows'])
        self.assertEqual({'event_utc': iso(1), 'memory_current': 1000, 'memory_peak': 2000, 'memory_events_max': 0, 'memory_events_oom': 0,
                          'memory_events_oom_kill': 0, 'gc_total_memory_bytes': 10, 'gc_heap_size_bytes': 20, 'gc_committed_bytes': 30},
                         subject['resource']['first'])
        self.assertEqual({'event_utc': iso(60), 'memory_current': 41000, 'memory_peak': 50000, 'memory_events_max': 3, 'memory_events_oom': 1,
                          'memory_events_oom_kill': 0, 'gc_total_memory_bytes': 11, 'gc_heap_size_bytes': 21, 'gc_committed_bytes': 31},
                         subject['resource']['last'])
        self.assertEqual({'memory_current': 41000, 'memory_peak': 50000, 'memory_events_max': 3, 'memory_events_oom': 1,
                          'memory_events_oom_kill': 0, 'gc_total_memory_bytes': 11, 'gc_heap_size_bytes': 21, 'gc_committed_bytes': 31},
                         subject['resource']['maximum'])
        self.assertEqual({'rows': 3, 'duration_microseconds_min': 200000, 'duration_microseconds_max': 800000}, subject['processed'])
        self.assertEqual({'assigned': 1, 'revoked': 1, 'lost': 0}, subject['partition_events'])
        self.assertEqual({'rows': 3, 'fatal_rows': 1, 'codes': [-185, 25]}, subject['consumer_errors'])
        self.assertEqual((True, 'complete', {'state': 'terminated', 'reason': 'Completed', 'exit_code': 0}, 'Succeeded', None),
                         (subject['completion_receipt'], subject['job_end'], subject['container'], subject['pod_phase'], subject['pod_reason']))
        witness = trial['members']['witness']
        self.assertEqual((0, 2, None), (witness['processed']['rows'], witness['resource']['rows'], witness['processed']['duration_microseconds_min']))
        for other in document['trials'][1:]:
            self.assertEqual(sorted(TRIAL_KEYS), sorted(other))
        self.assertEqual(LIMITS, [item['subject_memory_limit_mib'] for item in document['trials']])

    def test_s4_the_maximum_is_the_largest_non_null_value_of_each_key(self):
        self.world.rows['subject'] = [resource(2, 1, None, offset=1), resource(3, 3, None, offset=2), resource(4, 2, None, offset=3)]
        self.run_smoke()
        self.collect()
        resources = self.evidence()['trials'][0]['members']['subject']['resource']
        self.assertEqual((3, 3, None), (resources['rows'], resources['maximum']['memory_current'], resources['maximum']['memory_peak']))
        self.assertEqual((1, 2), (resources['first']['memory_current'], resources['last']['memory_current']))  # by row_sequence, not by size

    def test_s4_first_and_last_follow_row_sequence_and_a_member_with_no_row_gives_nulls(self):
        self.world.rows['subject'] = [resource(5, 50, offset=5), resource(3, 30, offset=3), resource(4, 40, offset=4)]
        self.run_smoke()
        self.collect()
        members = self.evidence()['trials'][0]['members']
        self.assertEqual((30, 50), (members['subject']['resource']['first']['memory_current'], members['subject']['resource']['last']['memory_current']))
        witness = members['witness']['resource']
        self.assertEqual({'rows': 0, 'first': None, 'last': None, 'maximum': dict.fromkeys(VALUE_KEYS)}, witness)

    def test_s4_a_statistics_row_is_ignored_and_does_not_invalidate_the_read(self):
        self.world.rows['subject'] = [line('statistics', 2, cgrp_state='up', event_utc=iso(2)), resource(3, 7, offset=3)]
        self.run_smoke()
        self.collect()
        member = self.evidence()['trials'][0]['members']['subject']
        self.assertEqual((None, 1), (member['record_read'], member['resource']['rows']))

    def test_s4_a_resource_row_with_a_string_value_is_row_invalid_and_the_rows_before_it_are_kept(self):
        good = resource(2, 1000, offset=1)
        bad = line('resource', 3, memory_current='1', memory_peak=None, memory_events_max=0, memory_events_oom=0, memory_events_oom_kill=0,
                   gc_total_memory_bytes=1, gc_heap_size_bytes=2, gc_committed_bytes=3, event_utc=iso(5))
        self.world.rows['subject'] = [good, bad]
        self.world.rows['witness'] = [line('processed', 2, processing_started_utc='not a time', processing_ended_utc=iso(5))]
        self.assertEqual(0, self.run_smoke())
        self.collect()
        members = self.evidence()['trials'][0]['members']
        self.assertEqual(['row_invalid', 'row_invalid'], [members[role]['record_read'] for role in ('subject', 'witness')])
        self.assertEqual(1, members['subject']['resource']['rows'])
        self.assertEqual(1, members['subject']['partition_events']['assigned'])

    def test_s4_a_resource_row_missing_a_key_or_with_a_boolean_or_float_value_is_invalid(self):
        full = dict(memory_current=1, memory_peak=None, memory_events_max=0, memory_events_oom=0, memory_events_oom_kill=0, gc_total_memory_bytes=1,
                    gc_heap_size_bytes=2, gc_committed_bytes=3, event_utc=iso(5))
        cases = {'missing key': {key: value for key, value in full.items() if key != 'gc_committed_bytes'},
                 'boolean': {**full, 'memory_events_oom': True}, 'float': {**full, 'gc_heap_size_bytes': 1.5},
                 'event_utc not a string': {**full, 'event_utc': 5}, 'the K02 keys': {'usage_usec': 1, 'nr_periods': 1, 'nr_throttled': 0,
                                                                                    'throttled_usec': 0, 'event_utc': iso(5)}}
        for label, fields in cases.items():
            with self.subTest(label):
                found = {'events': [], 'errors': [], 'resource': [], 'processed': []}
                content = line('resource', 2, **fields).encode()
                with self.assertRaises(ValueError):
                    k03.parse_rows(content, self.smoke.consumer().strict_json, found)
                self.assertEqual([], found['resource'])

    def test_null_values_are_kept_as_null(self):
        self.world.rows['subject'] = [line('resource', 2, memory_current=5, memory_peak=None, memory_events_max=None, memory_events_oom=None,
                                           memory_events_oom_kill=None, gc_total_memory_bytes=1, gc_heap_size_bytes=2, gc_committed_bytes=3,
                                           event_utc=iso(5))]
        self.run_smoke()
        self.collect()
        member = self.evidence()['trials'][0]['members']['subject']
        self.assertIsNone(member['record_read'])
        self.assertEqual({'event_utc': iso(5), 'memory_current': 5, 'memory_peak': None, 'memory_events_max': None, 'memory_events_oom': None,
                          'memory_events_oom_kill': None, 'gc_total_memory_bytes': 1, 'gc_heap_size_bytes': 2, 'gc_committed_bytes': 3},
                         member['resource']['first'])

    def test_s5_a_killed_subject_is_recorded_with_its_reason_and_the_trial_is_observed(self):
        killed = {'terminated': {'exitCode': 137, 'reason': 'OOMKilled', 'startedAt': '2026-12-15T09:59:00Z', 'finishedAt': '2026-12-15T10:01:00Z'}}
        self.world.collected[self.job('consumer-subject', 4)] = [pod_object(self.world.pod(4, 'subject'), killed, 'Failed')]
        self.fake.wait_codes[self.job('consumer-subject', 4)] = 1  # backoffLimit 0: a killed container ends its Job as failed
        self.assertEqual(0, self.run_smoke())
        self.collect()
        trial = self.evidence()['trials'][3]
        subject = trial['members']['subject']
        self.assertEqual('observed', trial['outcome'])
        self.assertEqual({'state': 'terminated', 'reason': 'OOMKilled', 'exit_code': 137}, subject['container'])
        self.assertEqual(('failed', 'Failed'), (subject['job_end'], subject['pod_phase']))
        self.assertEqual('complete', trial['members']['witness']['job_end'])
        self.assertEqual(['observed'] * 4, [item['outcome'] for item in self.evidence()['trials']])

    def test_an_evicted_pod_has_no_container(self):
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

    def test_a_k02_registration_does_not_satisfy_the_k03_keys(self):
        self.world.registration = {'cgroup_v2': True, 'cpu_max': '40000 100000', 'memory_max': '4294967296', 'processor_count': 1,
                                   'thread_pool_min_worker_threads': 1, 'thread_pool_max_worker_threads': 32767}
        self.run_smoke()
        self.collect()
        self.assertIsNone(self.evidence()['trials'][0]['members']['subject']['registration'])

    def test_a_failed_listing_in_the_final_read_gives_list_failed_and_empty_values(self):
        original = k03.Smoke.read_record

        def read(smoke, prefix, tag):
            return ('list_failed', {}) if tag.endswith('-final') else original(smoke, prefix, tag)

        with patch.object(k03.Smoke, 'read_record', read):
            self.run_smoke()
        self.collect()
        for role in ('subject', 'witness'):
            member = self.evidence()['trials'][0]['members'][role]
            self.assertEqual(('list_failed', None, 0, False), (member['record_read'], member['registration'], member['resource']['rows'],
                                                               member['completion_receipt']))

    def test_the_final_read_is_cut_at_300_seconds(self):
        deadlines = []
        original = k03.Smoke.read_record

        def read(smoke, prefix, tag):
            if tag.endswith('-final'):
                deadlines.append(smoke.p.command_deadline - self.now)
            return original(smoke, prefix, tag)

        with patch.object(k03.Smoke, 'read_record', read):
            self.run_smoke()
        self.assertEqual([300] * 4, deadlines)

    def test_lists_are_cut_to_the_row_limit(self):
        self.run_smoke()
        state = self.saved()
        saved = state['k03_memory_smoke']['trials'][0]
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
        self.assertEqual(LIMITS, [trial['subject_memory_limit_mib'] for trial in document['trials']])

    def test_collect_returns_1_when_it_cannot_write(self):
        (self.artifacts / 'k03-memory-smoke').write_text('a file where the directory goes')
        self.assertEqual(1, self.collect())


def filler(sequence):
    """One consumer_error row of exactly 60 bytes with its newline (plan R3.8 F1 to F4 use 60-byte rows); parse_rows keeps it."""
    text = json.dumps({'kind': 'consumer_error', 'row_sequence': sequence, 'source': ''})
    row = json.dumps({'kind': 'consumer_error', 'row_sequence': sequence, 'source': 'p' * (59 - len(text))}) + '\n'
    assert len(row) == 60
    return row


class RecordReadTests(SmokeTestCase):
    NAME = 'consumer/x-subject/record/000000.jsonl'
    ROW = filler(2)

    def read(self, name=None):
        with self.mocked():
            return self.smoke.read_range(name or self.NAME, 'tag', 'synthetic')

    def stored(self, content, etag='e1'):
        self.fake.blobs[self.NAME] = content
        self.fake.etags[self.NAME] = etag

    def partials(self):
        return [path for path in self.private.iterdir() if path.name.endswith('.partial')]

    def test_f1_the_range_read_asks_for_the_first_length_bytes_without_an_etag(self):
        rows = self.ROW * 3
        self.stored(rows.encode())
        length = len(rows.encode())
        self.assertEqual(180, length)
        self.assertEqual(rows.encode(), self.read())
        download = self.calls('az', 'storage', 'blob', 'download')[0][0]
        self.assertEqual(['az', 'storage', 'blob', 'download', '--account-name', 'synthetic', '--container-name', 'consumer-record', '--name', self.NAME,
                          '--file', str(self.private / 'tag.partial'), '--auth-mode', 'login', '--start-range', '0', '--end-range', str(length - 1),
                          '--overwrite', 'false', '--only-show-errors', '-o', 'none'], list(download))
        self.assertNotIn('--if-match', download)

    def test_f2_rows_appended_after_the_show_do_not_fail_the_read(self):
        two, third = (self.ROW * 2).encode(), self.ROW.encode()
        self.stored(two)
        self.fake.after_show[self.NAME] = third
        content = self.read()
        self.assertEqual(two, content)
        self.assertEqual((120, 2), (len(content), content.count(b'\n')))
        found = {'events': [], 'errors': [], 'resource': [], 'processed': []}
        k03.parse_rows(content, self.smoke.consumer().strict_json, found)
        self.assertEqual([2, 2], [row['row_sequence'] for row in found['errors']])
        # the same race with the ETag-checked read of Phase.download_blob, which this fix replaces for record blobs
        self.stored(two)
        self.fake.after_show[self.NAME] = third
        with self.mocked():
            old = self.smoke.p.download_blob(self.NAME, self.private / 'old.jsonl', 65536 * 40000, None, container='consumer-record', minimum=0)
        self.assertIsNone(old)

    def member_read(self, prepare):
        """read_record of one member whose record blob the fake answers itself, after `prepare(name)`: (failure, the member's object)."""
        self.world.times[1], self.world.ready, self.now = 0, 1, START + 30
        prefix = 'p/r1/consumer/'
        directory = self.world.pod(1, 'subject')
        name = f'{prefix}{directory}/record/000000.jsonl'
        self.fake.etags[name] = 'e1'
        prepare(name)
        with self.mocked():
            failure, members = self.smoke.read_record(prefix, 'tag')
        return failure, members[directory]

    def test_f3_an_empty_blob_gives_the_member_no_rows_and_no_failure(self):
        failure, member = self.member_read(lambda name: self.fake.show_text.update({name: json.dumps({'contentLength': 0})}))
        self.assertIsNone(failure)
        self.assertEqual([], [call for call in self.calls('az', 'storage', 'blob', 'download') if 'consumer-subject' in ' '.join(call[0])])
        self.assertEqual(([], [], [], [], None), (member['events'], member['errors'], member['resource'], member['processed'], member['failure']))

    def test_f4_a_failed_read_gives_the_member_download_failed(self):
        for label, prepare in (
                ('download exits 1', lambda name: self.fake.download_codes.update({name: 1})),
                ('length is a string', lambda name: self.fake.show_text.update({name: json.dumps({'contentLength': '180'})})),
                ('download writes one byte too few', lambda name: self.fake.short_download.add(name))):
            with self.subTest(label):
                self.fake.download_codes.clear(), self.fake.show_text.clear(), self.fake.short_download.clear()
                failure, member = self.member_read(prepare)
                self.assertEqual('download_failed', failure)
                self.assertEqual('download_failed', member['failure'])
                self.assertEqual([], self.partials())

    def test_f3_an_empty_blob_runs_no_download(self):
        self.stored(b'')
        self.assertEqual(b'', self.read())
        self.assertEqual([], self.calls('az', 'storage', 'blob', 'download'))

    def test_f4_a_failed_read_is_none_and_leaves_no_partial_file(self):
        rows = (self.ROW * 3).encode()
        for label, prepare in (
                ('show exits 1', lambda: self.fake.download_codes.update({self.NAME: 'show'}) or self.fake.show_text.update({self.NAME: '{}'})),
                ('length is a string', lambda: self.fake.show_text.update({self.NAME: json.dumps({'contentLength': '180'})})),
                ('length is a bool', lambda: self.fake.show_text.update({self.NAME: json.dumps({'contentLength': True})})),
                ('length over the maximum', lambda: self.fake.show_text.update({self.NAME: json.dumps({'contentLength': k03.c06.RECORD_BLOB_MAXIMUM + 1})})),
                ('length is negative', lambda: self.fake.show_text.update({self.NAME: json.dumps({'contentLength': -1})})),
                ('show is not an object', lambda: self.fake.show_text.update({self.NAME: '[]'})),
                ('download exits 1', lambda: self.fake.download_codes.update({self.NAME: 1})),
                ('download writes one byte too few', lambda: self.fake.short_download.add(self.NAME))):
            with self.subTest(label):
                self.fake.download_codes.clear(), self.fake.show_text.clear(), self.fake.short_download.clear()
                self.stored(rows)
                prepare()
                self.assertIsNone(self.read())
                self.assertEqual([], self.partials())

    def test_f5_record_blobs_use_the_range_and_registration_keeps_the_etag(self):
        self.assertEqual(0, self.run_smoke())
        downloads = [args for args, _, _ in self.calls('az', 'storage', 'blob', 'download')]
        records = [args for args in downloads if '/record/' in args[args.index('--name') + 1]]
        registrations = [args for args in downloads if args[args.index('--name') + 1].endswith('registration.json')]
        self.assertTrue(records and registrations)
        self.assertTrue(all('--start-range' in args and args[args.index('--start-range') + 1] == '0' and '--if-match' not in args for args in records))
        self.assertTrue(all('--if-match' in args and '--start-range' not in args for args in registrations))

    def context(self):
        return types.SimpleNamespace(trial={}, witness_apply_started=self.now, ready_at=None, prefix='p/')

    def test_f6_no_poll_starts_when_the_deadline_would_refuse_it(self):
        self.world.visible = lambda number, now: {}  # the listing holds no member, so every poll's condition is member_count
        self.assertEqual(1, self.run_smoke())
        record = self.trials()[0]['readiness']
        self.assertEqual((59, 295), (record['polls'], record['elapsed_seconds']))
        self.assertEqual(59, record['condition_counts']['member_count'])
        self.assertEqual(['member_count'], [key for key, count in record['condition_counts'].items() if count])
        zero = self.world.times[1] + START
        listed = [at - zero for args, _, at in self.fake.calls if args[:4] == ('az', 'storage', 'blob', 'list')][:59]
        self.assertEqual(list(range(0, 295, 5)), listed)

    def test_f6_slow_polls_never_leave_a_refused_list_command(self):
        self.fake.list_seconds = 4
        context = self.context()
        context.prefix, context.subject_job = 'p/r1/consumer/', 'j'
        zero = self.now
        with self.mocked():
            self.assertEqual('readiness_not_observed', self.smoke.await_readiness(context))
        record = context.trial['readiness']
        listed = [at - zero for args, _, at in self.fake.calls if args[:4] == ('az', 'storage', 'blob', 'list')]
        self.assertEqual(record['polls'], len(listed))
        self.assertEqual([], [at for at in listed if 300 - at < 6])
        self.assertEqual('member_count', record['last_condition'])
        self.assertEqual(record['polls'], sum(record['condition_counts'].values()))

    def test_f6_a_poll_ending_at_289_5_seconds_is_the_last(self):
        context = self.context()
        times = iter([0.5, 289.5])
        self.fake.list_seconds = 0
        calls = []

        def condition(_):
            calls.append(self.now)
            self.now += next(times) if len(calls) == 1 else 289.5 - (self.now - context.witness_apply_started)
            return 'member_count'
        with self.mocked(), patch.object(self.smoke, 'readiness_condition', side_effect=condition):
            self.assertEqual('readiness_not_observed', self.smoke.await_readiness(context))
        record = context.trial['readiness']
        self.assertEqual(2, record['polls'])
        self.assertEqual(2, record['condition_counts']['member_count'])
        self.assertEqual(294, record['elapsed_seconds'])

    def test_f6_conditions_are_counted_in_order(self):
        context = self.context()
        order = iter(['download_failed', 'download_failed', 'not_assigned', 'ready'])
        with self.mocked(), patch.object(self.smoke, 'readiness_condition', side_effect=lambda _: next(order)):
            self.assertIsNone(self.smoke.await_readiness(context))
        record = context.trial['readiness']
        self.assertEqual(4, record['polls'])
        self.assertEqual({'ready': 1, 'list_failed': 0, 'download_failed': 2, 'row_invalid': 0, 'member_count': 0, 'not_assigned': 1, 'overlap': 0,
                          'coverage': 0}, record['condition_counts'])

    def test_f7_the_evidence_file_keeps_the_counts_and_a_skipped_step_is_null(self):
        self.assertEqual(0, self.run_smoke())
        self.collect()
        trial = self.evidence()['trials'][0]
        self.assertEqual(['condition_counts', 'elapsed_seconds', 'last_condition', 'outcome', 'polls'], sorted(trial['readiness']))
        self.assertEqual(trial['readiness']['polls'], sum(trial['readiness']['condition_counts'].values()))
        blank = k03.Smoke.new_trial(1, 'a', 'b')
        self.assertIsNone(blank['readiness'])


class ExitStatusTests(SmokeTestCase):
    def test_s5_a_kill_counter_a_lost_partition_and_errors_are_findings_and_give_0(self):
        self.world.rows['subject'] = [resource(2, 41000, 50000, 40, 30, 1, offset=60),
                                      line('partition_event', 3, event='lost', partitions=[1], event_utc=iso(50)),
                                      line('consumer_error', 4, source='error_handler', error_code=-185, is_fatal=True, event_utc=iso(51))]
        self.assertEqual(0, self.run_smoke())
        self.assertEqual(['observed'] * 4, [trial['outcome'] for trial in self.trials()])
        self.collect()
        subject = self.evidence()['trials'][0]['members']['subject']
        self.assertEqual((1, 1, 1), (subject['partition_events']['lost'], subject['resource']['last']['memory_events_oom_kill'],
                                     subject['consumer_errors']['fatal_rows']))

    def test_s8_one_not_attempted_trial_gives_1(self):
        self.assertEqual(1, k03.exit_status([{'outcome': 'observed'}, {'outcome': 'not_attempted'}]))
        self.assertEqual(0, k03.exit_status([{'outcome': 'observed'}] * 4))


if __name__ == '__main__':
    unittest.main()
