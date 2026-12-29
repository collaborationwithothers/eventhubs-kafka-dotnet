"""Synthetic tests of the consumer repeat sequence (plan consumer-jobs, tests T8 to T16c): a scripted command runner and a fake clock."""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import threading
import time
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_phase as shared  # noqa: E402  (constants and fixtures only; its test classes are not imported)

REPO = Path(__file__).resolve().parents[4]
phase = shared.phase
SPEC = importlib.util.spec_from_file_location('consumer_repeat', REPO / 'infra/scripts/phase/consumer_repeat.py')
consumer_repeat = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(consumer_repeat)

RUN = 'c03-40121134428-1'
MEMBER_MODES = ('consumer-subject', 'consumer-witness')
SIX = ['consumer-subject', 'consumer-witness', 'consumer-readiness', 'start-line', 'loadgen', 'verify']
DEADLINES = {'consumer-storage-check': 120, 'consumer-subject': 1800, 'consumer-witness': 1800, 'consumer-zombie': 1800, 'consumer-overlap': 1800, 'start-line': 150, 'loadgen': 1140, 'verify': 750, 'judge': 90}
START = 1000.0
PODS = ('pod-a', 'pod-b')


def event(partitions, kind='assigned'):
    return json.dumps({'schema_version': 1, 'kind': 'partition_event', 'instance_id': 'x', 'row_sequence': 1,
                       'event': kind, 'partitions': partitions, 'event_utc': '2026-11-16T00:00:00.000Z'}) + '\n'


def ready_layout():
    return {PODS[0]: [event(list(range(16)))], PODS[1]: [event(list(range(16, 32)))]}


class Fake:
    """A scripted command runner. It records every command and can advance the fake clock on selected commands."""
    def __init__(self, test):
        self.test = test
        self.calls = []
        self.responses = {}
        self.layout = lambda poll: ready_layout()
        self.polls = {}
        self.blobs = {}
        self.hooks = []
        self.logs = {}  # storage check job name -> pod log text; an attempt with no entry succeeds

    def check_log(self, job):
        return self.logs.get(job, 'consumer_storage_check result=ok\n')

    def __call__(self, instance, args, seconds, output=None, maximum=4 * 1024 * 1024):
        args = list(map(str, args))
        self.calls.append((tuple(args), seconds, self.test.now))
        default = (0, '')
        if args[0] == 'helm':
            values = json.loads(Path(args[-1]).read_text())
            runtime = values['runtime']
            name = phase.job_name(runtime['run_id'], runtime['phase'], runtime['mode'], runtime.get('repeat'), values['scenario_id'], values['configuration_id'])
            default = (0, f'kind: Job\nmetadata:\n  name: "{name}"\nspec:\n  activeDeadlineSeconds: {DEADLINES[runtime["mode"]]}\n')
        elif args[:3] == ['kubectl', 'get', 'pods']:
            default = (0, '{"items": []}')
        elif args[:2] == ['kubectl', 'logs']:
            default = (0, self.check_log(args[2].removeprefix('job/')))
        elif args[:4] == ['az', 'storage', 'blob', 'list']:
            prefix = args[args.index('--prefix') + 1]
            number = self.polls[prefix] = self.polls.get(prefix, 0) + 1
            names = []
            for pod, lines in self.layout(number).items():
                names.append(prefix + pod + '/registration.json')
                self.blobs[names[-1]] = b'{}\n'
                if lines is not None:
                    names.append(prefix + pod + '/record/000000.jsonl')
                    self.blobs[names[-1]] = ''.join(lines).encode()
            default = (0, json.dumps([{'name': name} for name in names]))
        elif args[:4] == ['az', 'storage', 'blob', 'show']:
            content = self.blobs[args[args.index('--name') + 1]]
            default = (0, json.dumps({'etag': 'synthetic-etag', 'contentLength': len(content)}))
        elif args[:4] == ['az', 'storage', 'blob', 'download']:
            Path(args[args.index('--file') + 1]).write_bytes(self.blobs[args[args.index('--name') + 1]])
        for hook in self.hooks:
            hook(args)
        code, content = self.responses.get(tuple(args), default)
        if output is not None:
            Path(output).write_bytes(content.encode() if isinstance(content, str) else content)
        return code


class ConsumerRepeatTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name in ('env', 'output', 'summary'):
            (self.root / name).touch()
        env = {'PATH': os.environ.get('PATH', ''), 'RUNNER_TEMP': str(self.root), 'GITHUB_ENV': str(self.root / 'env'),
               'GITHUB_OUTPUT': str(self.root / 'output'), 'GITHUB_STEP_SUMMARY': str(self.root / 'summary'),
               'GITHUB_RUN_ID': '40121134428', 'GITHUB_RUN_ATTEMPT': '1', 'GITHUB_SHA': shared.SHA,
               'PARCHWELL_REPOSITORY': str(REPO), 'PARCHWELL_CLUSTER_RESOURCE_ID': shared.RESOURCE,
               'S_CLUSTER_BACKEND': 'synthetic-backend', 'S_CLUSTER_TFVARS': '{}', 'S_EPHEMERAL_BACKEND': 'synthetic-backend',
               'S_EPHEMERAL_TFVARS': '{}', 'S_PERSISTENT_OUTPUTS': json.dumps(shared.PERSISTENT), 'PARCHWELL_SCENARIO': 'C03'}
        environment = patch.dict(os.environ, env, clear=True)
        environment.start()
        self.addCleanup(environment.stop)
        self.now = START
        self.fake = Fake(self)
        self.assertEqual(0, self.main('prepare', 'C0'))
        os.environ.update(dict(line.split('=', 1) for line in (self.root / 'env').read_text().splitlines()))
        self.private = Path(os.environ['PARCHWELL_PRIVATE_DIRECTORY'])
        self.artifacts = Path(os.environ['PARCHWELL_ARTIFACT_DIRECTORY'])
        state = json.loads((self.private / 'phase.json').read_text())
        digests = {**shared.DIGESTS, 'enrichment': 'sha256:' + 'd' * 64}
        state['images'] = {worker: {'digest': digest, 'reference': f'parchwellacr.azurecr.io/parchwell/{worker}@{digest}'} for worker, digest in digests.items()}
        (self.private / 'phase.json').write_text(json.dumps(state))
        accounts = {**shared.ACCOUNTS, 'enrichment-consumer': {'name': 'enrichment-consumer', 'client_id': 'synthetic-enrichment', 'subject': 'system:serviceaccount:parchwell:enrichment-consumer'}}
        (self.private / 'cluster-output.json').write_text(json.dumps({'workload_identity': {'value': {'namespace': 'parchwell', 'service_accounts': accounts}}}))
        (self.private / 'ephemeral-output.json').write_text(json.dumps(shared.EPHEMERAL))
        self.run_id = state['run_id']

    def main(self, *argv):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return phase.main(list(argv))

    def mocked(self):
        stack = contextlib.ExitStack()
        stack.enter_context(patch.object(phase.Phase, 'run', autospec=True, side_effect=self.fake))
        stack.enter_context(patch.object(phase.Phase, 'sleep', side_effect=self.sleep))
        stack.enter_context(patch.object(time, 'monotonic', side_effect=lambda: self.now))
        return stack

    def sleep(self, seconds):
        self.now += seconds

    def run_repeats(self):
        with self.mocked():
            return self.main('run-repeats')

    def records(self, repeat=None):
        modes = json.loads((self.artifacts / 'phase-status.json').read_text())['modes']
        return [record for record in modes if repeat is None or record['repeat'] == repeat]

    def name(self, mode, repeat):
        return phase.job_name(self.run_id, 'C0', mode, repeat)

    def apply(self, mode, repeat):
        return ('kubectl', 'apply', '-f', str(self.private / f'rendered-{self.name(mode, repeat)}.yaml'), '--request-timeout=30s')

    def wait(self, mode, repeat, seconds):
        return ('bash', 'infra/scripts/lifecycle/lifecycle.sh', 'wait-job', self.name(mode, repeat), str(seconds))

    def labels(self, repeat):
        """The command sequence of one repeat as short labels. Blob downloads are left out; every list command is one poll."""
        names = {self.name(mode, repeat): mode for mode in (*DEADLINES, *MEMBER_MODES) if mode != 'consumer-storage-check'}
        labels = []
        for args, _, _ in self.fake.calls:
            if args[0] == 'helm':
                job = json.loads(Path(args[-1]).read_text())['runtime']
                if job.get('repeat') == repeat and job['mode'] != 'consumer-storage-check':
                    labels.append(('render', job['mode']))
            elif args[:2] == ('kubectl', 'apply') and Path(args[3]).stem.removeprefix('rendered-') in names:
                labels.append(('apply', names[Path(args[3]).stem.removeprefix('rendered-')]))
            elif args[:4] == ('az', 'storage', 'blob', 'list') and f'/r{repeat}/' in args[args.index('--prefix') + 1]:
                labels.append(('list',))
            elif args[:3] == ('bash', 'infra/scripts/lifecycle/lifecycle.sh', 'wait-job') and args[3] in names:
                labels.append(('wait', names[args[3]]))
            elif args[:3] == ('bash', 'infra/scripts/lifecycle/lifecycle.sh', 'collect-job') and args[3] in names:
                labels.append(('collect', names[args[3]]))
            elif args[:3] == ('kubectl', 'delete', 'job') and args[3] in names:
                labels.append(('delete', names[args[3]]))
            elif args[:3] == ('kubectl', 'get', 'pods') and args[6].removeprefix('job-name=') in names:
                labels.append(('confirm', names[args[6].removeprefix('job-name=')]))
        return labels

    def count_calls_after(self, mark):
        return len(self.fake.calls) - mark

    # T8
    def test_every_command_succeeds(self):
        self.fake.layout = lambda poll: ready_layout() if poll >= 3 else {PODS[0]: [event(list(range(16)))]}
        self.assertEqual(0, self.run_repeats())
        for repeat in range(1, 6):
            expected = [('render', 'consumer-subject'), ('apply', 'consumer-subject'), ('render', 'consumer-witness'), ('apply', 'consumer-witness'),
                        ('list',), ('list',), ('list',),
                        ('render', 'start-line'), ('apply', 'start-line'), ('wait', 'start-line'), ('collect', 'start-line'),
                        ('render', 'loadgen'), ('apply', 'loadgen'), ('wait', 'loadgen'), ('collect', 'loadgen'),
                        ('wait', 'consumer-subject'), ('collect', 'consumer-subject'), ('wait', 'consumer-witness'), ('collect', 'consumer-witness'),
                        ('render', 'verify'), ('apply', 'verify'), ('wait', 'verify'), ('collect', 'verify')]
            self.assertEqual(expected, self.labels(repeat), repeat)
            self.assertEqual(SIX, [record['mode'] for record in self.records(repeat)])
        records = self.records()
        self.assertEqual(30, len(records))
        self.assertEqual(['complete'] * 5, [r['outcome'] for r in records if r['mode'] == 'consumer-subject'])
        readiness = [r for r in records if r['mode'] == 'consumer-readiness']
        self.assertEqual([('ready', 3, 10, 'ready')] * 5, [(r['outcome'], r['polls'], r['elapsed_seconds'], r['last_condition']) for r in readiness])
        self.assertTrue(all(r['outcome'] == 'complete' for r in records if r['mode'] != 'consumer-readiness'))
        self.assertTrue(all(r['wait'] == 0 and r['collect'] == 0 for r in records if r['mode'] in MEMBER_MODES))

    def start_one_of_two_fails(self, subject_applies, witness_applies, repeat=2):
        subject_job = self.apply('consumer-subject', repeat)
        witness_job = self.apply('consumer-witness', repeat)
        if not subject_applies:
            self.fake.responses[subject_job] = (1, '')
        if not witness_applies:
            self.fake.responses[witness_job] = (1, '')

    # T9 (i)
    def test_subject_apply_failure_does_not_run_witness(self):
        self.start_one_of_two_fails(False, True)
        self.assertEqual(1, self.run_repeats())
        self.assertEqual([('render', 'consumer-subject'), ('apply', 'consumer-subject'), ('delete', 'consumer-subject'),
                          ('confirm', 'consumer-subject'), ('delete', 'consumer-witness'), ('confirm', 'consumer-witness')], self.labels(2))
        records = {r['mode']: r for r in self.records(2)}
        self.assertEqual(SIX, [r['mode'] for r in self.records(2)])
        self.assertEqual('apply_failed', records['consumer-subject']['outcome'])
        self.assertEqual(('not_attempted', 'consumer_apply_failed', None), (records['consumer-witness']['outcome'], records['consumer-witness']['reason'], records['consumer-witness']['apply']))
        for mode in SIX[2:]:
            self.assertEqual(('not_attempted', 'consumer_apply_failed'), (records[mode]['outcome'], records[mode]['reason']), mode)
        self.assertEqual(6, len(self.records(3)))
        self.assertIn(('wait', 'verify'), self.labels(3))

    # T9 (ii)
    def test_witness_apply_failure_collects_subject_first(self):
        self.start_one_of_two_fails(True, False)
        self.assertEqual(1, self.run_repeats())
        self.assertEqual([('render', 'consumer-subject'), ('apply', 'consumer-subject'), ('render', 'consumer-witness'), ('apply', 'consumer-witness'),
                          ('collect', 'consumer-subject'), ('delete', 'consumer-subject'), ('confirm', 'consumer-subject'),
                          ('delete', 'consumer-witness'), ('confirm', 'consumer-witness')], self.labels(2))
        records = {r['mode']: r for r in self.records(2)}
        subject = records['consumer-subject']
        self.assertEqual((0, None, 'not_attempted', 'consumer_apply_failed', 0), (subject['apply'], subject['wait'], subject['outcome'], subject['reason'], subject['collect']))
        self.assertEqual('apply_failed', records['consumer-witness']['outcome'])
        for mode in SIX[2:]:
            self.assertEqual(('not_attempted', 'consumer_apply_failed'), (records[mode]['outcome'], records[mode]['reason']), mode)
        self.assertEqual(6, len(self.records(3)))

    # T9 (iii)
    def test_subject_collect_codes_when_witness_apply_fails(self):
        for code, gap, outcome in ((1, True, 'not_attempted'), (2, None, 'collect_error')):
            with self.subTest(code=code):
                self.setUp()
                self.start_one_of_two_fails(True, False)
                self.fake.responses[('bash', 'infra/scripts/lifecycle/lifecycle.sh', 'collect-job', self.name('consumer-subject', 2))] = (code, '')
                self.run_repeats()
                subject = next(r for r in self.records(2) if r['mode'] == 'consumer-subject')
                self.assertEqual((gap, outcome), (subject.get('collect_gap'), subject['outcome']))

    # T10
    def test_readiness_never_ready(self):
        self.fake.layout = lambda poll: {PODS[0]: [event(list(range(16)))]}
        self.assertEqual(1, self.run_repeats())
        polls = [started for args, _, started in self.fake.calls if args[:4] == ('az', 'storage', 'blob', 'list') and '/r1/' in args[args.index('--prefix') + 1]]
        self.assertEqual(60, len(polls))
        self.assertEqual(295.0, max(polls) - polls[0])
        self.assertEqual(polls[0] + 295, polls[-1])
        readiness = next(r for r in self.records(1) if r['mode'] == 'consumer-readiness')
        self.assertEqual(('not_observed', 60, 295, 'member_count'), (readiness['outcome'], readiness['polls'], readiness['elapsed_seconds'], readiness['last_condition']))
        labels = self.labels(1)
        after = labels[labels.index(('list',)) + 60:]
        self.assertEqual([('collect', 'consumer-subject'), ('delete', 'consumer-subject'), ('confirm', 'consumer-subject'),
                          ('collect', 'consumer-witness'), ('delete', 'consumer-witness'), ('confirm', 'consumer-witness')], after)
        self.assertFalse({('render', 'start-line'), ('render', 'loadgen'), ('render', 'verify'), ('wait', 'consumer-subject')} & set(labels))
        records = {r['mode']: r for r in self.records(1)}
        for mode in ('start-line', 'loadgen', 'verify'):
            self.assertEqual(('not_attempted', 'consumer_assignment_not_observed'), (records[mode]['outcome'], records[mode]['reason']))
        for mode in MEMBER_MODES:
            member = records[mode]
            self.assertEqual((None, 0, 'not_attempted', 'consumer_assignment_not_observed'), (member['wait'], member['collect'], member['outcome'], member['reason']))

    # T11
    def test_failed_member_does_not_stop_verify(self):
        self.fake.responses[self.wait('consumer-subject', 1, 1800)] = (1, '')
        self.assertEqual(0, self.run_repeats())
        records = {r['mode']: r for r in self.records(1)}
        self.assertEqual(('failed', 'complete', 'complete'), (records['consumer-subject']['outcome'], records['consumer-witness']['outcome'], records['verify']['outcome']))
        self.assertIn(('wait', 'verify'), self.labels(1))

    # T12
    def test_unknown_member_wait_collects_deletes_and_skips_verify(self):
        self.fake.responses[self.wait('consumer-witness', 1, 1800)] = (124, '')
        self.assertEqual(1, self.run_repeats())
        labels = self.labels(1)
        index = labels.index(('wait', 'consumer-witness'))
        self.assertEqual([('wait', 'consumer-witness'), ('collect', 'consumer-witness'), ('delete', 'consumer-witness'), ('confirm', 'consumer-witness')], labels[index:index + 4])
        records = {r['mode']: r for r in self.records(1)}
        self.assertEqual('unknown', records['consumer-witness']['outcome'])
        self.assertEqual(('not_attempted', 'consumer_wait_exhausted'), (records['verify']['outcome'], records['verify']['reason']))
        self.assertNotIn(('render', 'verify'), labels)

    # Storage write check (issue 556)
    def check_job(self, attempt):
        return phase.job_name(self.run_id, 'C0', 'consumer-storage-check', attempt)

    def check_wait(self, attempt):
        return ('bash', 'infra/scripts/lifecycle/lifecycle.sh', 'wait-job', self.check_job(attempt), '120')

    def check_calls(self, verb):
        return [call for call in self.fake.calls if call[0][:2] == verb]

    def fail_attempts(self, count, line='consumer_storage_check result=failed cause=Azure.RequestFailedException(status=403 error_code=AuthorizationPermissionMismatch)\n'):
        for attempt in range(1, count + 1):
            self.fake.responses[self.check_wait(attempt)] = (1, '')
            self.fake.logs[self.check_job(attempt)] = line

    def access(self):
        return json.loads((self.artifacts / 'phase-status.json').read_text())['consumer_storage_access']

    def test_storage_check_succeeds_on_the_first_attempt(self):
        self.assertEqual(0, self.run_repeats())
        self.assertEqual(1, len(self.check_calls(('kubectl', 'logs'))))
        self.assertEqual({'outcome': 'ready', 'attempts': 1, 'elapsed_seconds': 0, 'last_failure': None, 'probe_delete_failed': False}, self.access())
        self.assertEqual(self.check_job(1), Path(self.check_calls(('kubectl', 'apply'))[0][0][3]).stem.removeprefix('rendered-'))
        self.assertEqual(30, len(self.records()))
        first = next(started for args, _, started in self.fake.calls if args[:2] == ('kubectl', 'apply') and 'storage-check' in args[3])
        second = next(started for args, _, started in self.fake.calls if args[:2] == ('kubectl', 'apply') and 'r1-consumer-subject' in args[3])
        self.assertEqual(first, second)  # a first-attempt success adds no 60 s sleep before the repeats

    def test_storage_check_succeeds_after_failed_attempts_with_one_sleep_between_each(self):
        self.fail_attempts(3)
        sleeps = []
        with self.mocked():
            with patch.object(phase.Phase, 'sleep', side_effect=lambda seconds: (sleeps.append(seconds), self.sleep(seconds))):
                self.assertEqual(0, self.main('run-repeats'))
        self.assertEqual(4, len(self.check_calls(('kubectl', 'logs'))))
        self.assertEqual(3, len([s for s in sleeps if s == 60]))
        starts = [started for args, _, started in self.fake.calls if args[:2] == ('kubectl', 'apply') and 'storage-check' in args[3]]
        self.assertEqual([START, START + 60, START + 120, START + 180], starts)
        self.assertEqual({'outcome': 'ready', 'attempts': 4, 'elapsed_seconds': 180, 'last_failure': None, 'probe_delete_failed': False}, self.access())
        self.assertEqual(30, len(self.records()))
        self.assertTrue(all(r['outcome'] == 'complete' for r in self.records() if r['mode'] != 'consumer-readiness'))

    def test_storage_check_exhaustion_skips_every_repeat_without_a_member_job(self):
        self.fail_attempts(40)
        self.assertEqual(1, self.run_repeats())
        access = self.access()
        self.assertEqual(('not_ready', 30, 1800), (access['outcome'], access['attempts'], access['elapsed_seconds']))
        self.assertEqual('Azure.RequestFailedException(status=403 error_code=AuthorizationPermissionMismatch)', access['last_failure'])
        applied = [Path(call[0][3]).stem for call in self.check_calls(('kubectl', 'apply'))]
        self.assertTrue(all('storage-check' in name for name in applied))
        records = self.records()
        self.assertEqual(30, len(records))
        for repeat in range(1, 6):
            self.assertEqual(SIX, [r['mode'] for r in self.records(repeat)])
            self.assertEqual({('not_attempted', 'consumer_storage_access_not_ready')}, {(r['outcome'], r['reason']) for r in self.records(repeat)})
        self.assertFalse([call for call in self.fake.calls if call[0][:4] == ('az', 'storage', 'blob', 'list')])

    def test_storage_check_time_is_not_counted_against_the_phase_clock(self):
        """Each attempt takes 60 s and is followed by a 60 s sleep: 12 failed attempts and a 13th that succeeds take 1500 s.
        Each of repeats 1 to 4 then takes 200 s. Counted from the start of the check, repeat 5 would begin at 2300 s,
        after the 2100 s admission limit (7200 - 5100), and be skipped; counted from the end of the check it begins at 800 s."""
        self.fail_attempts(12)
        checks = {self.check_job(n) for n in range(1, 14)}

        def hook(args):
            if args[:3] == ['bash', 'infra/scripts/lifecycle/lifecycle.sh', 'wait-job'] and args[3] in checks:
                self.now += 60
        self.fake.hooks.append(hook)
        self.repeat_takes({n: 200 for n in range(1, 5)})
        self.assertEqual(0, self.run_repeats())
        self.assertEqual((13, 1500), (self.access()['attempts'], self.access()['elapsed_seconds']))
        self.assertEqual(30, len(self.records()))
        self.assertEqual(['complete'] * 5, [r['outcome'] for r in self.records() if r['mode'] == 'verify'])

    def test_storage_check_keeps_only_the_fixed_result_grammar(self):
        for line, expected in (('consumer_storage_check result=failed cause=Azure.Identity.AuthenticationFailedException(aadsts=AADSTS70011)\n',
                                'Azure.Identity.AuthenticationFailedException(aadsts=AADSTS70011)'),
                               ('consumer_storage_check result=failed cause=System.Net.Http.HttpRequestException>System.Net.Sockets.SocketException(socket_error=HostNotFound)\n',
                                'System.Net.Http.HttpRequestException>System.Net.Sockets.SocketException(socket_error=HostNotFound)'),
                               ('consumer_storage_check result=configuration_invalid\n', 'configuration_invalid'),
                               ('consumer_storage_check result=failed cause=has"quote\n', 'wait_exit_1_no_result'),
                               ('', 'wait_exit_1_no_result')):
            with self.subTest(line=line):
                self.setUp()
                self.fail_attempts(40, line)
                self.run_repeats()
                self.assertEqual(expected, self.access()['last_failure'])

    def test_storage_check_probe_delete_failure_still_counts_as_ready(self):
        self.fake.responses[self.check_wait(1)] = (1, '')
        self.fake.logs[self.check_job(1)] = 'consumer_storage_check result=probe_delete_failed cause=Azure.RequestFailedException(status=403 error_code=AuthorizationPermissionMismatch)\n'
        self.assertEqual(0, self.run_repeats())
        self.assertEqual(('ready', True), (self.access()['outcome'], self.access()['probe_delete_failed']))

    def test_storage_check_job_that_cannot_be_deleted_sets_safety_stop(self):
        self.fake.responses[('kubectl', 'delete', 'job', self.check_job(1), '-n', 'parchwell', '--ignore-not-found',
                             '--cascade=foreground', '--wait=true', '--timeout=90s', '--request-timeout=30s')] = (1, '')
        self.assertEqual(1, self.run_repeats())
        for repeat in range(1, 6):
            self.assertEqual({('not_attempted', 'safety_stop')}, {(r['outcome'], r['reason']) for r in self.records(repeat)})

    # T16
    def test_safety_stop_before_a_repeat_runs_nothing(self):
        self.start_one_of_two_fails(False, True, repeat=3)
        self.fake.responses[('kubectl', 'delete', 'job', self.name('consumer-subject', 3), '-n', 'parchwell', '--ignore-not-found',
                             '--cascade=foreground', '--wait=true', '--timeout=90s', '--request-timeout=30s')] = (1, '')
        self.assertEqual(1, self.run_repeats())
        mark = next(i for i, call in enumerate(self.fake.calls) if call[0][:3] == ('kubectl', 'delete', 'job') and call[0][3] == self.name('consumer-witness', 3)) + 2
        self.assertEqual(mark, len(self.fake.calls))
        for repeat in (4, 5):
            records = self.records(repeat)
            self.assertEqual(SIX, [r['mode'] for r in records])
            self.assertEqual({('not_attempted', 'safety_stop')}, {(r['outcome'], r['reason']) for r in records})

    # T16c
    def test_safety_stop_during_a_repeat(self):
        self.fake.responses[self.wait('start-line', 2, 150)] = (124, '')
        self.fake.responses[('kubectl', 'delete', 'job', self.name('start-line', 2), '-n', 'parchwell', '--ignore-not-found',
                             '--cascade=foreground', '--wait=true', '--timeout=90s', '--request-timeout=30s')] = (1, '')
        self.assertEqual(1, self.run_repeats())
        records = {r['mode']: r for r in self.records(2)}
        self.assertEqual('unknown', records['start-line']['outcome'])
        for mode in ('loadgen', 'verify', 'consumer-subject', 'consumer-witness'):
            self.assertEqual(('not_attempted', 'safety_stop'), (records[mode]['outcome'], records[mode]['reason']), mode)
        for mode in MEMBER_MODES:
            self.assertEqual((None, None), (records[mode]['wait'], records[mode]['collect']))
        labels = self.labels(2)
        self.assertFalse({('render', 'loadgen'), ('render', 'verify'), ('wait', 'consumer-subject'), ('wait', 'consumer-witness'),
                          ('collect', 'consumer-subject'), ('collect', 'consumer-witness')} & set(labels))
        for repeat in (3, 4, 5):
            self.assertEqual({('not_attempted', 'safety_stop')}, {(r['outcome'], r['reason']) for r in self.records(repeat)})
            self.assertEqual([], self.labels(repeat))

    def as_scenario(self, scenario):
        state = json.loads((self.private / 'phase.json').read_text())
        state['scenario'] = scenario
        (self.private / 'phase.json').write_text(json.dumps(state))

    def assert_repeat_skipped(self, repeat, reason, modes=SIX):
        records = self.records(repeat)
        self.assertEqual(modes, [r['mode'] for r in records], repeat)
        self.assertEqual({('not_attempted', reason)}, {(r['outcome'], r['reason']) for r in records}, repeat)
        self.assertEqual([], self.labels(repeat), repeat)

    # Fail-fast (issue 736, plan r4 R4.1, R4.4, R4.5)
    def test_first_repeat_not_counted_skips_the_rest(self):
        self.as_scenario('C01')
        self.fake.responses[self.wait('verify', 1, 750)] = (1, '')
        self.assertEqual(1, self.run_repeats())
        self.assertEqual(SIX, [r['mode'] for r in self.records(1)])
        self.assertIn(('wait', 'verify'), self.labels(1))
        for repeat in (2, 3, 4, 5):
            self.assert_repeat_skipped(repeat, 'consumer_repeat_not_counted')

    def test_first_repeat_verify_never_ran_skips_the_rest(self):
        self.as_scenario('C01')
        self.fake.layout = lambda poll: {PODS[0]: [event(list(range(16)))]}  # readiness is never observed, so verify is not attempted
        self.assertEqual(1, self.run_repeats())
        verify = next(r for r in self.records(1) if r['mode'] == 'verify')
        self.assertEqual((None, 'consumer_assignment_not_observed'), (verify['wait'], verify['reason']))
        for repeat in (2, 3, 4, 5):
            self.assert_repeat_skipped(repeat, 'consumer_repeat_not_counted')

    def test_every_consumer_scenario_applies_the_rule(self):
        for scenario in ('C01', 'C03', 'C10', 'C18', 'C02'):
            with self.subTest(scenario):
                self.setUp()
                self.as_scenario(scenario)
                self.fake.responses[self.wait('verify', 1, 750)] = (1, '')
                self.assertEqual(1, self.run_repeats())
                for repeat in (2, 3, 4, 5):
                    self.assert_repeat_skipped(repeat, 'consumer_repeat_not_counted')

    # R4.2
    def test_later_uncounted_repeat_does_not_stop(self):
        self.fake.responses[self.wait('verify', 2, 750)] = (1, '')
        self.assertEqual(0, self.run_repeats())
        for repeat in (3, 4, 5):
            self.assertIn(('wait', 'verify'), self.labels(repeat), repeat)
        self.assertNotIn('consumer_repeat_not_counted', {r.get('reason') for r in self.records()})

    # R4.3
    def test_safety_stop_wins_over_fail_fast(self):
        self.fake.responses[self.wait('verify', 1, 750)] = (124, '')  # an unknown wait is deleted, and a failed delete sets the safety stop
        self.fake.responses[('kubectl', 'delete', 'job', self.name('verify', 1), '-n', 'parchwell', '--ignore-not-found',
                             '--cascade=foreground', '--wait=true', '--timeout=90s', '--request-timeout=30s')] = (1, '')
        self.assertEqual(1, self.run_repeats())
        for repeat in (2, 3, 4, 5):
            self.assert_repeat_skipped(repeat, 'safety_stop')

    def test_fail_fast_wins_over_the_phase_deadline(self):
        self.fake.responses[self.wait('verify', 1, 750)] = (1, '')
        self.repeat_takes({1: 2101})  # fewer than 5100 s of the 7200 s budget remain after repeat 1
        self.assertEqual(1, self.run_repeats())
        for repeat in (2, 3, 4, 5):
            self.assert_repeat_skipped(repeat, 'consumer_repeat_not_counted')

    def repeat_takes(self, seconds_by_repeat):
        """Make repeat n last `seconds_by_repeat[n]` seconds from its first apply to its verifier, by advancing the clock in the load generator wait (readiness is ready at the first poll, so it takes no time)."""
        waits = {self.name('loadgen', n): total for n, total in seconds_by_repeat.items()}

        def hook(args):
            if args[:3] == ['bash', 'infra/scripts/lifecycle/lifecycle.sh', 'wait-job'] and args[3] in waits:
                self.now += waits[args[3]]
        self.fake.hooks.append(hook)

    # T16a
    def test_phase_budget(self):
        for label, durations, ran in (('526 s each', {n: 526 for n in range(1, 5)}, 4), ('525 s each', {n: 525 for n in range(1, 5)}, 5), ('2101 s first', {1: 2101}, 1)):
            with self.subTest(label):
                self.setUp()
                self.repeat_takes(durations)
                self.run_repeats()
                for repeat in range(1, 6):
                    records = self.records(repeat)
                    self.assertEqual(SIX, [r['mode'] for r in records])
                    if repeat <= ran:
                        self.assertEqual('complete', next(r['outcome'] for r in records if r['mode'] == 'verify'))
                    else:
                        self.assertEqual({('not_attempted', 'orchestration_deadline')}, {(r['outcome'], r['reason']) for r in records}, repeat)
                        self.assertEqual([], self.labels(repeat))

    # T16b
    def test_member_wait_is_anchored_to_the_apply(self):
        for elapsed, argument, timeout in ((2000, 1, 91), (1000, 800, 890)):
            with self.subTest(elapsed=elapsed):
                self.setUp()
                self.repeat_takes({1: elapsed})
                self.run_repeats()
                waits = [call for call in self.fake.calls if call[0][:3] == ('bash', 'infra/scripts/lifecycle/lifecycle.sh', 'wait-job') and call[0][3] == self.name('consumer-subject', 1)]
                self.assertEqual([(str(argument), timeout)], [(call[0][4], call[1]) for call in waits])

    # T13
    def poll(self, layout):
        self.fake.layout = lambda number: layout
        with self.mocked():
            repeats = phase.Phase().consumer_repeats()
            prefix = f'{self.run_id}/C0/r1/consumer/'
            return repeats.poll(prefix, 'poll-test')

    def test_ready_rows(self):
        self.assertEqual('ready', self.poll(ready_layout()))

    # T14
    def test_not_ready_conditions(self):
        first, second = list(range(16)), list(range(16, 32))
        cases = (('member_count', {PODS[0]: [event(first)]}),
                 ('member_count', {**ready_layout(), 'pod-c': [event([])]}),
                 ('overlap', {PODS[0]: [event(list(range(17)))], PODS[1]: [event(second)]}),
                 ('coverage', {PODS[0]: [event(first)], PODS[1]: [event(list(range(17, 32)))]}),
                 ('not_assigned', {PODS[0]: [event(first), event([], 'revoked')], PODS[1]: [event(second)]}),
                 ('not_assigned', {PODS[0]: [], PODS[1]: [event(second)]}),
                 ('row_invalid', {PODS[0]: [event(first), '[]\n'], PODS[1]: [event(second)]}))
        for condition, layout in cases:
            with self.subTest(condition=condition, pods=sorted(layout)):
                self.assertEqual(condition, self.poll(layout))

    def test_poll_lists_the_account_named_by_the_outputs(self):
        outputs = json.loads(json.dumps(shared.EPHEMERAL))
        outputs['blob']['value']['account_url'] = 'https://stparchwelloffline1x7k2q.blob.core.windows.net'
        (self.private / 'ephemeral-output.json').write_text(json.dumps(outputs))
        self.assertEqual('ready', self.poll(ready_layout()))
        listed = [args for args, _, _ in self.fake.calls if args[:4] == ('az', 'storage', 'blob', 'list')]
        self.assertTrue(listed)
        for args in listed:
            self.assertEqual('stparchwelloffline1x7k2q', args[args.index('--account-name') + 1])

    # T15
    def test_list_failure_is_a_failed_poll(self):
        prefix = f'{self.run_id}/C0/r1/consumer/'
        self.fake.responses[('az', 'storage', 'blob', 'list', '--account-name', 'synthetic', '--container-name', 'consumer-record', '--prefix', prefix,
                             '--auth-mode', 'login', '--num-results', '1000', '--only-show-errors', '-o', 'json')] = (1, '')
        self.assertEqual('list_failed', self.poll(ready_layout()))
        self.fake.responses.clear()
        self.assertEqual('ready', self.poll(ready_layout()))

    def test_constants_match_phase(self):
        self.assertEqual(phase.BAD_OUTCOMES, set(consumer_repeat.BAD_OUTCOMES))
        self.assertEqual(phase.SLOTS, consumer_repeat.SLOTS)
        self.assertEqual(2621440000, consumer_repeat.RECORD_BLOB_MAXIMUM)


ORIGIN = datetime(2026, 11, 28, 10, 0, 0, tzinfo=timezone.utc)  # the fake clock's START as a runner time
STOP_SUBJECT_UID = 'uid-subject'


def stop_pod(name, uid=STOP_SUBJECT_UID, phase_name='Running', terminated=None, deletion=None):
    """A pod as `kubectl get pod -o json` prints it. terminated is (exit code, finishedAt); deletion is a deletionTimestamp."""
    state = ({'terminated': {'exitCode': terminated[0], 'finishedAt': terminated[1], 'startedAt': '2026-11-28T09:59:00Z', 'reason': 'Error'}}
             if terminated else {'running': {'startedAt': '2026-11-28T09:59:00Z'}})
    metadata = {'name': name, 'uid': uid}
    if deletion:
        metadata.update(deletionTimestamp=deletion, deletionGracePeriodSeconds=30)
    return {'metadata': metadata, 'spec': {'nodeName': 'node-1'},
            'status': {'phase': phase_name, 'containerStatuses': [{'name': 'enrichment-consumer', 'state': state}]}}


class StopWatch:
    def __init__(self, events, started=True):
        self.events, self.started, self.malformed, self.stopped = events, started, False, False

    def stop(self):
        self.stopped = True


class StopLog:
    def __init__(self, path, started=True):
        self.path, self.started, self.stopped = path, started, False

    def stop(self):
        self.stopped = True


class StopFake(Fake):
    """The consumer fake plus the C18 stop commands: the subject pod read and the pod delete."""
    def __init__(self, test):
        super().__init__(test)
        self.pods = lambda job: {'items': [stop_pod('pod-' + job)]}
        self.delete_code = 0
        self.delete_done = threading.Event()

    def __call__(self, instance, args, seconds, output=None, maximum=4 * 1024 * 1024):
        args = list(map(str, args))
        if args[:3] == ['kubectl', 'get', 'pods'] and output is not None and Path(output).name.endswith('-stop-pods.json'):
            self.calls.append((tuple(args), seconds, self.test.now))
            Path(output).write_text(json.dumps(self.pods(args[6].removeprefix('job-name='))))
            return 0
        if args[:3] == ['kubectl', 'delete', 'pod']:
            self.calls.append((tuple(args), seconds, self.test.now))
            self.delete_done.set()
            return self.delete_code
        return super().__call__(instance, args, seconds, output, maximum)


class C18StopTests(unittest.TestCase):
    """The stop step of a C18 repeat (plan c18-workflow-verifier 3.2). One repeat runs; the clock, the watch and the delete wait are fakes."""
    main, name, apply, wait = (ConsumerRepeatTests.main, ConsumerRepeatTests.name, ConsumerRepeatTests.apply, ConsumerRepeatTests.wait)
    SCENARIO = 'C18'

    def setUp(self):
        ConsumerRepeatTests.setUp(self)  # a prepared consumer phase; its scenario is then set to SCENARIO
        state = json.loads((self.private / 'phase.json').read_text())
        state['scenario'] = self.SCENARIO
        (self.private / 'phase.json').write_text(json.dumps(state))
        self.fake = StopFake(self)
        self.subject = self.name('consumer-subject', 1)
        self.watch_script = lambda pod: []  # the events the watch of pod delivers: (type, object, seconds since START)
        self.watches = []
        self.logs = []
        self.start_line_at = 100.0  # the clock when the start line step returns, in seconds since START
        self.fake.hooks.append(self.hook)
        self.s5_saw_delete = None
        self.witness_wait_seconds = 0

    def hook(self, args):
        if args[:3] == ['bash', 'infra/scripts/lifecycle/lifecycle.sh', 'wait-job']:
            if args[3] == self.name('start-line', 1):
                self.now = START + self.start_line_at
            elif args[3] == self.name('loadgen', 1):
                self.s5_saw_delete = self.fake.delete_done.wait(5)  # S5 is running: the delete must arrive on its own thread
                self.now += 300  # S5 then takes a while: the subject's wait (S6) starts at 460 s
            elif args[3] == self.name('consumer-witness', 1):
                self.now += self.witness_wait_seconds  # the witness wait (S7) runs after the subject wait returned

    def utc(self):
        return ORIGIN + timedelta(seconds=self.now - START)

    def wait_until(self, instance, target):
        self.before_delete()
        self.now = START + (target - ORIGIN).total_seconds()

    def before_delete(self):
        """Called on the delete thread while it waits; a test overrides it."""

    def start_watch(self, instance, args):
        self.fake.calls.append((('START', 'watch', *args), 0, self.now))
        events = [{'type': kind, 'object': item, 'received_at': ORIGIN + timedelta(seconds=offset)}
                  for kind, item, offset in self.watch_script(args[3])]
        self.watches.append(StopWatch(events))
        return self.watches[-1]

    def start_log(self, instance, args, path):
        self.fake.calls.append((('START', 'log', *args), 0, self.now))
        self.logs.append(StopLog(path))
        return self.logs[-1]

    def run_repeats(self):
        stack = contextlib.ExitStack()
        stack.enter_context(patch.object(phase.Phase, 'run', autospec=True, side_effect=self.fake))
        stack.enter_context(patch.object(phase.Phase, 'sleep', side_effect=lambda seconds: setattr(self, 'now', self.now + seconds)))
        stack.enter_context(patch.object(time, 'monotonic', side_effect=lambda: self.now))
        stack.enter_context(patch.object(consumer_repeat, 'SLOTS', (1,)))
        stack.enter_context(patch.object(consumer_repeat, 'utc', side_effect=self.utc))
        stack.enter_context(patch.object(consumer_repeat.ConsumerRepeats, 'wait_until', autospec=True, side_effect=self.wait_until))
        stack.enter_context(patch.object(consumer_repeat.ConsumerRepeats, 'start_watch', autospec=True, side_effect=self.start_watch))
        stack.enter_context(patch.object(consumer_repeat.ConsumerRepeats, 'start_log', autospec=True, side_effect=self.start_log))
        stack.enter_context(patch.object(phase.Phase, 'consumer_repeats',
                                         lambda instance: consumer_repeat.ConsumerRepeats(instance, phase.strict_json)))
        with stack, contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return phase.main(['run-repeats'])

    def records(self):
        modes = json.loads((self.artifacts / 'phase-status.json').read_text())['modes']
        return {record['mode']: record for record in modes if record['repeat'] == 1}

    def evidence(self):
        return json.loads((self.artifacts / self.subject / 'pod-stop.json').read_text())

    def calls_of(self, *verb):
        return [call for call in self.fake.calls if call[0][:len(verb)] == verb]

    def terminated_script(self, finished='2026-11-28T10:00:02Z', exit_code=1, received=161.0):
        pod = 'pod-' + self.subject
        return lambda name: [('MODIFIED', stop_pod(pod, deletion='2026-11-28T10:03:10Z'), 160.2),
                             ('MODIFIED', stop_pod(pod, terminated=(exit_code, finished), deletion='2026-11-28T10:03:10Z'), received),
                             ('DELETED', stop_pod(pod, terminated=(exit_code, finished), deletion='2026-11-28T10:03:10Z'), received + 1.0)]

    def delete_argv(self):
        return ('kubectl', 'delete', 'pod', 'pod-' + self.subject, '-n', 'parchwell', '--wait=false', '--request-timeout=30s')

    def assert_unconfirmed(self, reason='consumer_stop_unconfirmed'):
        verify = self.records()['verify']
        self.assertEqual(('not_attempted', reason), (verify['outcome'], verify['reason']))

    # R3
    def test_order_and_delay(self):
        self.watch_script = self.terminated_script()
        self.assertEqual(0, self.run_repeats())
        calls = [call[0] for call in self.fake.calls]
        listing = next(i for i, args in enumerate(calls) if args[:3] == ('kubectl', 'get', 'pods') and args[6] == f'job-name={self.subject}'
                       and call_is_stop_listing(self.fake.calls[i]))
        log_start = next(i for i, args in enumerate(calls) if args[:2] == ('START', 'log'))
        watch_start = next(i for i, args in enumerate(calls) if args[:2] == ('START', 'watch'))
        start_line = next(i for i, args in enumerate(calls) if args == self.apply('start-line', 1))
        self.assertTrue(listing < log_start < watch_start < start_line)
        self.assertEqual(('START', 'watch', 'kubectl', 'get', 'pod', 'pod-' + self.subject, '-n', 'parchwell', '--watch', '--output-watch-events',
                          '-o', 'json', '--request-timeout=0'), calls[watch_start])
        self.assertEqual(('START', 'log', 'kubectl', 'logs', '-f', '-n', 'parchwell', 'pod-' + self.subject, '-c', 'enrichment-consumer',
                          '--limit-bytes=1048576', '--request-timeout=0'), calls[log_start])
        deletes = self.calls_of('kubectl', 'delete', 'pod')
        self.assertEqual([(self.delete_argv(), 60, START + 160.0)], deletes)
        self.assertTrue(self.s5_saw_delete)  # the delete arrived while the load generator's wait stub was blocked
        delete_at = calls.index(self.delete_argv())
        self.assertTrue(delete_at < calls.index(self.wait('consumer-subject', 1, 1340)))
        evidence = self.evidence()
        self.assertEqual(('2026-11-28T10:01:40.000Z', '2026-11-28T10:02:40.000Z', '2026-11-28T10:02:40.000Z'),
                         (evidence['start_line_returned_at'], evidence['scheduled_at'], evidence['issued_at']))
        self.assertEqual(0, evidence['delete_exit_code'])
        self.assertEqual(('complete', None), (self.records()['verify']['outcome'], self.records()['verify'].get('reason')))
        self.assertTrue(all(stream.stopped for stream in self.watches + self.logs))

    # R4
    def test_pod_unavailable(self):
        pending = stop_pod('pod-x', phase_name='Pending')
        cases = {'no pods': lambda job: {'items': []}, 'two pods': lambda job: {'items': [stop_pod('pod-a'), stop_pod('pod-b')]},
                 'one pending pod': lambda job: {'items': [pending]}}
        for label, pods in cases.items():
            with self.subTest(label):
                self.setUp()
                self.fake.pods = pods
                self.assertEqual(1, self.run_repeats())
                records = self.records()
                for mode in ('start-line', 'loadgen', 'verify'):
                    self.assertEqual(('not_attempted', 'consumer_stop_pod_unavailable'), (records[mode]['outcome'], records[mode]['reason']), mode)
                self.assertEqual([], self.watches + self.logs)
                self.assertEqual([], self.calls_of('kubectl', 'delete', 'pod'))
                for mode in MEMBER_MODES:
                    self.assertEqual(('not_attempted', 'consumer_stop_pod_unavailable'), (records[mode]['outcome'], records[mode]['reason']))
                    self.assertEqual((0, 0), (records[mode]['delete'], records[mode]['confirm']))
                self.assertTrue(self.subject_path_exists())

    def subject_path_exists(self):
        return (self.artifacts / self.subject / 'pod-stop.json').is_file()

    # R5
    def test_unconfirmed_end(self):
        pod = 'pod-' + self.subject
        scripts = {'no terminated state': lambda name: [('MODIFIED', stop_pod(pod, deletion='2026-11-28T10:03:10Z'), 161.0)],
                   'terminated before the delete': lambda name: [('MODIFIED', stop_pod(pod, terminated=(1, '2026-11-28T10:02:30Z')), 150.0),
                                                                 ('MODIFIED', stop_pod(pod, terminated=(1, '2026-11-28T10:02:30Z'),
                                                                                       deletion='2026-11-28T10:03:10Z'), 161.0)],
                   'terminated after the subject wait returned': lambda name: [('MODIFIED', stop_pod(pod, terminated=(1, '2026-11-28T10:08:00Z')), 500.0)],
                   'terminated of another pod uid': lambda name: [('MODIFIED', stop_pod(pod, uid='other', terminated=(1, '2026-11-28T10:02:42Z')), 161.0)]}
        for label, script in scripts.items():
            with self.subTest(label):
                self.setUp()
                self.watch_script = script
                self.assertEqual(1, self.run_repeats())
                self.assert_unconfirmed()
                self.assertEqual(0, self.evidence()['delete_exit_code'])

    def test_the_confirmation_window_is_exclusive_at_the_delete_and_inclusive_at_the_subject_wait(self):
        pod = 'pod-' + self.subject
        # The delete is issued at 160 s and the subject's wait returns at 460 s (S5 takes 300 s).
        cases = {160.0: 'consumer_stop_unconfirmed', 160.001: None, 460.0: None, 460.001: 'consumer_stop_unconfirmed'}
        for received, reason in cases.items():
            with self.subTest(received=received):
                self.setUp()
                self.watch_script = lambda name, received=received: [('MODIFIED', stop_pod(pod, terminated=(1, '2026-11-28T10:02:42Z')), received)]
                self.run_repeats()
                verify = self.records()['verify']
                self.assertEqual(reason, verify.get('reason'))
                self.assertEqual('not_attempted' if reason else 'complete', verify['outcome'])

    def test_a_terminated_state_between_the_subject_and_the_witness_wait_does_not_confirm(self):
        self.witness_wait_seconds = 200  # the witness wait returns at 660 s, after the subject wait at 460 s
        self.watch_script = lambda name: [('MODIFIED', stop_pod('pod-' + self.subject, terminated=(1, '2026-11-28T10:08:00Z')), 500.0)]
        self.assertEqual(1, self.run_repeats())
        self.assert_unconfirmed()

    # R6
    def test_delete_failure(self):
        self.fake.delete_code = 1
        self.watch_script = lambda name: [('MODIFIED', stop_pod('pod-' + self.subject, terminated=(1, '2026-11-28T10:02:42Z')), 170.0)]
        self.assertEqual(1, self.run_repeats())
        self.assertEqual(1, self.evidence()['delete_exit_code'])
        self.assertTrue(self.calls_of('bash', 'infra/scripts/lifecycle/lifecycle.sh', 'wait-job', self.subject))  # S6 still runs
        self.assert_unconfirmed()

    # R7
    def test_evidence_keys(self):
        self.watch_script = self.terminated_script()
        self.assertEqual(0, self.run_repeats())
        evidence = self.evidence()
        self.assertEqual(sorted(['schema_version', 'dialect', 'pod', 'pod_uid', 'node', 'start_line_returned_at', 'scheduled_at', 'issued_at',
                                 'delete_exit_code', 'deletion_timestamp', 'deletion_grace_period_seconds', 'watch_started', 'watch_events',
                                 'watch_malformed', 'terminated', 'terminated_received_at', 'deleted_received_at', 'log_stream_started',
                                 'failure_line_reason']), sorted(evidence))
        self.assertEqual((1, 'c18_pod_stop', 'pod-' + self.subject, STOP_SUBJECT_UID, 'node-1'),
                         (evidence['schema_version'], evidence['dialect'], evidence['pod'], evidence['pod_uid'], evidence['node']))
        self.assertEqual({'exit_code': 1, 'finished_at': '2026-11-28T10:00:02Z', 'reason': 'Error', 'signal': None,
                          'started_at': '2026-11-28T09:59:00Z'}, evidence['terminated'])
        self.assertEqual(('2026-11-28T10:03:10Z', 30, 3, False, True),
                         (evidence['deletion_timestamp'], evidence['deletion_grace_period_seconds'], evidence['watch_events'],
                          evidence['watch_malformed'], evidence['log_stream_started']))
        self.assertEqual(('2026-11-28T10:02:41.000Z', '2026-11-28T10:02:42.000Z'), (evidence['terminated_received_at'], evidence['deleted_received_at']))
        self.assertIsNone(evidence['failure_line_reason'])
        stopped = json.loads((self.artifacts / self.subject / 'pods.stop.json').read_text())
        self.assertEqual(1, len(stopped['items']))
        self.assertEqual('pod-' + self.subject, stopped['items'][0]['metadata']['name'])

    # pods.stop.json is uploaded as a public artifact, so it must not hold the Application Insights connection string.
    def test_stop_snapshot_holds_no_connection_string(self):
        key = '00000000-0000-0000-0000-0000000010ab'
        secret = f'InstrumentationKey={key};IngestionEndpoint=https://telemetry.example.invalid/'
        environment = [{'name': name, 'value': secret} for name in ('Telemetry__ConnectionString', 'LoadGen__ApplicationInsightsConnectionString')]
        script = self.terminated_script()

        def events(name):
            delivered = script(name)
            for _, item, _ in delivered:
                item['spec']['containers'] = [{'name': 'enrichment-consumer', 'env': environment}]
            return delivered
        self.watch_script = events
        self.assertEqual(0, self.run_repeats())
        text = (self.artifacts / self.subject / 'pods.stop.json').read_text()
        self.assertNotIn('InstrumentationKey', text)
        self.assertNotIn(key, text)
        delivered = self.watches[0].events[-2]['object']  # the last event before DELETED
        self.assertEqual([secret, secret], [entry['value'] for entry in delivered['spec']['containers'][0]['env']])
        expected = json.loads(json.dumps(delivered))
        for entry in expected['spec']['containers'][0]['env']:
            entry['value'] = '[redacted]'
        self.assertEqual({'items': [expected]}, json.loads(text))
        self.assertEqual(('pod-' + self.subject, STOP_SUBJECT_UID), (expected['metadata']['name'], expected['metadata']['uid']))

    # Decision 7245228638: collect-job must not open the streamed leaf; the marker names it (lifecycle.sh collect_job)
    def test_stream_marker_names_the_streamed_leaf(self):
        self.watch_script = self.terminated_script()
        self.assertEqual(0, self.run_repeats())
        leaf = f'pod-{self.subject}.containers.enrichment-consumer.log'
        self.assertEqual(leaf + '\n', (self.private / f'{self.subject}.streamed-log').read_text())
        self.assertEqual([leaf], [log.path.name for log in self.logs])
        self.assertFalse((self.private / f"{self.name('consumer-witness', 1)}.streamed-log").exists())

    # R12
    def test_wait_exhausted_wins(self):
        self.fake.responses[self.wait('consumer-subject', 1, 1340)] = (124, '')
        self.assertEqual(1, self.run_repeats())
        verify = self.records()['verify']
        self.assertEqual(('not_attempted', 'consumer_wait_exhausted'), (verify['outcome'], verify['reason']))
        self.assertFalse(self.evidence()['terminated'])

    # R13
    def test_start_line_failed(self):
        self.fake.responses[self.wait('start-line', 1, 150)] = (1, '')
        self.watch_script = lambda name: [('MODIFIED', stop_pod('pod-' + self.subject, terminated=(0, '2026-11-28T10:02:42Z')), 170.0)]
        self.assertEqual(1, self.run_repeats())
        self.assertEqual([], self.calls_of('kubectl', 'delete', 'pod'))
        evidence = self.evidence()
        self.assertEqual((None, None), (evidence['issued_at'], evidence['delete_exit_code']))
        self.assert_unconfirmed()

    # R14
    def test_safety_stop_during_delete(self):
        stop = {'set': False}
        saved = phase.Phase.save_state

        def save_state(instance, state):
            if stop['set']:
                state['safety_stop'] = True
            saved(instance, state)

        def before_delete():
            stop['set'] = True  # a safety stop appears while the delete thread waits

        self.watch_script = self.terminated_script()
        with patch.object(phase.Phase, 'save_state', save_state), patch.object(self, 'before_delete', before_delete):
            self.run_repeats()
        self.assertEqual([self.delete_argv()], [call[0] for call in self.calls_of('kubectl', 'delete', 'pod')])
        records = self.records()
        self.assertEqual('safety_stop', records['verify']['reason'])
        for mode in MEMBER_MODES:
            self.assertEqual('safety_stop', records[mode]['reason'])


SEVEN = ['consumer-subject', 'consumer-witness', 'consumer-readiness', 'start-line', 'loadgen', 'consumer-successor', 'verify']


class C06Fake(StopFake):
    """The stop fake plus a scripted exit code for each apply of the subject Job: the first is the member start, the second the successor."""
    def __init__(self, test):
        super().__init__(test)
        self.subject_apply_codes = [0, 0]
        self.subject_applies = 0

    def __call__(self, instance, args, seconds, output=None, maximum=4 * 1024 * 1024):
        args = list(map(str, args))
        if args[:3] == ['kubectl', 'apply', '-f'] and Path(args[3]).stem == 'rendered-' + self.test.subject:
            self.calls.append((tuple(args), seconds, self.test.now))
            self.subject_applies += 1
            code = self.subject_apply_codes[self.subject_applies - 1] if self.subject_applies <= len(self.subject_apply_codes) else 0
            if isinstance(code, Exception):
                raise code  # the command itself failed to run
            return code
        return super().__call__(instance, args, seconds, output, maximum)


class C02StopTests(C18StopTests):
    """Plan c02-run T3-2: a C02 repeat takes C18's stop step unchanged, so every C18 expectation holds with C02 as the scenario."""
    SCENARIO = 'C02'

    def evicted_pods_hook(self, args):
        """collect-job writes <artifacts>/<job>/pods.json: an evicted pod for each member Job (plan k02-run 6.3 W3)."""
        if args[:3] == ['bash', 'infra/scripts/lifecycle/lifecycle.sh', 'collect-job'] and args[3] in (self.name('consumer-subject', 1), self.name('consumer-witness', 1)):
            directory = self.artifacts / args[3]
            directory.mkdir(parents=True, exist_ok=True)
            (directory / 'pods.json').write_text(json.dumps({'items': [{'status': {'phase': 'Failed', 'reason': 'Evicted'}}]}))

    def test_an_evicted_pod_does_not_skip_verify_of_a_c02_repeat(self):
        """Plan k02-run 6.3 W3: the eviction rule is K02 only. This repeat confirms its stop and collects both members."""
        self.watch_script = self.terminated_script()  # the stop is confirmed, so nothing but the eviction rule could skip verify
        self.fake.hooks.append(self.evicted_pods_hook)
        self.assertEqual(0, self.run_repeats())
        self.assertEqual(2, len(list(self.artifacts.glob('*/pods.json'))))
        self.assertEqual(('complete', None), (self.records()['verify']['outcome'], self.records()['verify'].get('reason')))

    def test_a_c02_c1_subject_renders_without_the_cpu_limit_keyword(self):
        """Plan k02-run 6.3 W2: only (K02, C1) renders the subject with a limit."""
        state = json.loads((self.private / 'phase.json').read_text())
        state['phase'] = 'C1'
        (self.private / 'phase.json').write_text(json.dumps(state))
        renders = []
        real = phase.Phase.render

        def render(instance, mode, repeat, *positional, **keywords):
            renders.append((mode, keywords))
            return real(instance, mode, repeat, *positional, **keywords)
        with patch.object(phase.Phase, 'render', autospec=True, side_effect=render):
            self.run_repeats()
        self.assertIn('consumer-subject', [mode for mode, _ in renders])
        self.assertEqual([{}] * len(renders), [keywords for _, keywords in renders])


class C09StopTests(C18StopTests):
    """Plan c09-run W2 and W3: a C09 repeat takes C18's stop step unchanged, so every C18 expectation holds with C09 as the scenario."""
    SCENARIO = 'C09'

    def test_c09_issues_the_commands_of_c18(self):
        def commands():
            self.watch_script = self.terminated_script()
            self.assertEqual(0, self.run_repeats())
            roots = (str(self.private), '<private>'), (str(self.artifacts), '<artifacts>')
            calls = []
            for call in self.fake.calls:
                parts = [str(part) for part in call[0]]
                for path, label in roots:
                    parts = [part.replace(path, label) for part in parts]
                calls.append(tuple(parts))
            # The pod delete runs on the stop thread, beside the main thread's calls, so it has no fixed place in the list: compare it apart.
            delete = tuple(self.delete_argv())
            self.assertEqual(1, calls.count(delete))
            self.assertLess(calls.index(delete), calls.index(tuple(self.wait('consumer-subject', 1, 1340))))
            self.assertEqual([(self.delete_argv(), 60, START + 160.0)], self.calls_of('kubectl', 'delete', 'pod'))
            return [call for call in calls if call != delete]

        c09 = commands()
        self.SCENARIO = 'C18'
        self.setUp()
        self.assertEqual(commands(), c09)

    def test_the_stop_delay_is_the_scenario_files_value(self):
        import yaml
        document = yaml.safe_load((REPO / 'scenarios/C09/scenario.yaml').read_text())
        for configuration in ('C0', 'C1'):
            stop = document['consumer_processing']['configurations'][configuration]['stop']
            self.assertEqual((60000, 'close'), (stop['after_start_line_ms'], stop['shutdown_mode']), configuration)
        self.assertEqual(60, consumer_repeat.STOP_AFTER_START_LINE_SECONDS['C09'])
        self.assertIn('C09', consumer_repeat.STOP_SCENARIOS)

    def test_worst_case_and_budget(self):
        self.assertEqual(5097, consumer_repeat.worst_case_seconds('C09'))
        self.assertEqual((9100, 5100), consumer_repeat.budget('C09'))
        self.assertEqual((9100, 5100), consumer_repeat.budget('C09', 'C1'))
        self.assertEqual((7200, 5100), consumer_repeat.budget('C18'))


class H02RepeatTests(unittest.TestCase):
    """Plan h02-run Z3: an H02 repeat is a C03 repeat with the names changed, with its own phase budget."""
    setUp = ConsumerRepeatTests.setUp
    main = ConsumerRepeatTests.main
    mocked = ConsumerRepeatTests.mocked
    sleep = ConsumerRepeatTests.sleep
    run_repeats = ConsumerRepeatTests.run_repeats

    def commands(self, scenario):
        os.environ['PARCHWELL_SCENARIO'] = scenario
        self.now = START
        self.fake = Fake(self)
        for name in ('env', 'output', 'summary'):
            (self.root / name).write_text('')
        self.assertEqual(0, self.main('prepare', 'C0'))
        os.environ.update(dict(line.split('=', 1) for line in (self.root / 'env').read_text().splitlines()))
        previous = self.private
        private = Path(os.environ['PARCHWELL_PRIVATE_DIRECTORY'])
        state = json.loads((private / 'phase.json').read_text())
        state['images'] = json.loads((previous / 'phase.json').read_text())['images']
        (private / 'phase.json').write_text(json.dumps(state))
        for name in ('cluster-output.json', 'ephemeral-output.json'):
            (private / name).write_text((previous / name).read_text())
        self.private, self.artifacts = private, Path(os.environ['PARCHWELL_ARTIFACT_DIRECTORY'])
        self.assertEqual(0, self.run_repeats())
        labels = (str(self.private), '<private>'), (str(self.artifacts), '<artifacts>'), (state['run_id'], '<run>')
        calls = []
        for args, seconds, at in self.fake.calls:
            parts = list(args)
            for value, label in labels:
                parts = [part.replace(value, label) for part in parts]
            calls.append((tuple(parts), seconds, at - START))
        return calls

    def test_h02_issues_the_commands_of_c03(self):
        h02 = self.commands('H02')
        c03 = self.commands('C03')
        self.assertTrue(c03)
        self.assertEqual(c03, h02)

    def test_h02_worst_case_and_budget(self):
        self.assertEqual(5042, consumer_repeat.worst_case_seconds('H02'))
        self.assertEqual((9500, 5100), consumer_repeat.budget('H02'))
        self.assertEqual((7200, 5100), consumer_repeat.budget('C03'))

    def test_prepare_refuses_c1(self):
        os.environ['PARCHWELL_SCENARIO'] = 'H02'
        self.assertEqual(2, self.main('prepare', 'C1'))


class C06SuccessorTests(unittest.TestCase):
    """The C06 repeat (plan c06-run 3B.2, requirements W3 to W10 and W13 to W15): the stop, the end confirmation and the successor Job.

    One repeat runs. The clock, the watch and the delete wait are fakes. The load generator's wait blocks until the stop thread has
    ended, so the order of the two threads' commands is fixed.
    """
    main, name, apply, wait = (ConsumerRepeatTests.main, ConsumerRepeatTests.name, ConsumerRepeatTests.apply, ConsumerRepeatTests.wait)
    utc, wait_until, before_delete = C18StopTests.utc, C18StopTests.wait_until, C18StopTests.before_delete
    start_watch, start_log, records, evidence = C18StopTests.start_watch, C18StopTests.start_log, C18StopTests.records, C18StopTests.evidence
    calls_of, terminated_script, delete_argv = C18StopTests.calls_of, C18StopTests.terminated_script, C18StopTests.delete_argv
    SUBJECT_WAIT = 1640  # the first Job's wait at 160 s: 1800 s from its apply at 0 s
    SUCCESSOR_WAIT = 1500  # the successor's wait at 460 s: 1800 s from its apply at 160 s
    WITNESS_WAIT = 1340

    def setUp(self):
        ConsumerRepeatTests.setUp(self)
        state = json.loads((self.private / 'phase.json').read_text())
        state['scenario'] = 'C06'
        (self.private / 'phase.json').write_text(json.dumps(state))
        self.fake = C06Fake(self)
        self.subject = self.name('consumer-subject', 1)
        self.watch_script = self.terminated_script()
        self.watches = []
        self.logs = []
        self.start_line_at = 100.0
        self.thread_done = threading.Event()
        self.s5_saw_thread = None
        self.safety = False
        self.fake.hooks.append(self.hook)

    def hook(self, args):
        if args[:3] == ['bash', 'infra/scripts/lifecycle/lifecycle.sh', 'wait-job']:
            if args[3] == self.name('start-line', 1):
                self.now = START + self.start_line_at
            elif args[3] == self.name('loadgen', 1):
                self.s5_saw_thread = self.thread_done.wait(5)  # S5 runs while the stop thread works; S6 starts only after both
                self.now += 300

    def run_repeats(self, slots=(1,), extra=()):
        original = consumer_repeat.ConsumerRepeats.c06_stop

        def stop_thread(instance, stop):
            try:
                original(instance, stop)
            finally:
                self.thread_done.set()

        stack = contextlib.ExitStack()
        stack.enter_context(patch.object(phase.Phase, 'run', autospec=True, side_effect=self.fake))
        stack.enter_context(patch.object(phase.Phase, 'sleep', side_effect=lambda seconds: setattr(self, 'now', self.now + seconds)))
        stack.enter_context(patch.object(time, 'monotonic', side_effect=lambda: self.now))
        stack.enter_context(patch.object(consumer_repeat, 'SLOTS', slots))
        stack.enter_context(patch.object(consumer_repeat, 'utc', side_effect=self.utc))
        stack.enter_context(patch.object(consumer_repeat.ConsumerRepeats, 'wait_until', autospec=True, side_effect=self.wait_until))
        stack.enter_context(patch.object(consumer_repeat.ConsumerRepeats, 'start_watch', autospec=True, side_effect=self.start_watch))
        stack.enter_context(patch.object(consumer_repeat.ConsumerRepeats, 'start_log', autospec=True, side_effect=self.start_log))
        stack.enter_context(patch.object(consumer_repeat.ConsumerRepeats, 'c06_stop', autospec=True, side_effect=stop_thread))
        stack.enter_context(patch.object(phase.Phase, 'consumer_repeats', lambda instance: consumer_repeat.ConsumerRepeats(instance, phase.strict_json)))
        for manager in extra:
            stack.enter_context(manager)
        with stack, contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return phase.main(['run-repeats'])

    def state(self):
        return json.loads((self.artifacts / 'phase-status.json').read_text())

    def collect(self, *destination):
        return ('bash', 'infra/scripts/lifecycle/lifecycle.sh', 'collect-job', self.subject, *destination)

    def delete_job(self):
        return ('kubectl', 'delete', 'job', self.subject, '-n', 'parchwell', '--ignore-not-found', '--cascade=foreground', '--wait=true',
                '--timeout=90s', '--request-timeout=30s')

    def assert_not_attempted(self, mode, reason):
        record = self.records()[mode]
        self.assertEqual(('not_attempted', reason), (record['outcome'], record['reason']), mode)

    def assert_no_successor_apply(self):
        self.assertEqual(1, self.fake.subject_applies)  # only the member start applied the subject Job

    # W3
    def test_order(self):
        self.assertEqual(0, self.run_repeats())
        self.assertTrue(self.s5_saw_thread)
        records = [record for record in self.state()['modes'] if record['repeat'] == 1]
        self.assertEqual(SEVEN, [record['mode'] for record in records])
        by_mode = {record['mode']: record for record in records}
        self.assertEqual(('complete', 0, 0, 0, 0), tuple(by_mode['consumer-subject'][key] for key in ('outcome', 'wait', 'collect', 'delete', 'confirm')))
        successor = by_mode['consumer-successor']
        self.assertEqual((self.subject, 'complete', 0, 0, 0), (successor['job'], successor['outcome'], successor['apply'], successor['wait'], successor['collect']))
        calls = [call[0] for call in self.fake.calls]
        thread = [args for args in calls if args in (self.delete_argv(), self.collect(), self.delete_job(), self.apply('consumer-subject', 1))
                  or args == self.wait('consumer-subject', 1, self.SUBJECT_WAIT)]
        self.assertEqual([self.apply('consumer-subject', 1), self.delete_argv(), self.wait('consumer-subject', 1, self.SUBJECT_WAIT), self.collect(),
                          self.delete_job(), self.apply('consumer-subject', 1)], thread)
        applied = [i for i, args in enumerate(calls) if args == self.apply('consumer-subject', 1)][1]
        wait_successor = calls.index(self.wait('consumer-subject', 1, self.SUCCESSOR_WAIT))
        collect_successor = calls.index(self.collect(self.subject + '.successor'))
        wait_witness = calls.index(self.wait('consumer-witness', 1, self.WITNESS_WAIT))
        verify = calls.index(self.apply('verify', 1))
        self.assertTrue(applied < wait_successor < collect_successor < wait_witness < verify)
        self.assertTrue(calls.index(self.apply('start-line', 1)) < calls.index(self.delete_argv()))
        self.assertEqual(self.fake.calls[calls.index(self.collect(self.subject + '.successor'))][1], 210)
        self.assertEqual(('complete', None), (by_mode['verify']['outcome'], by_mode['verify'].get('reason')))
        evidence = self.evidence()
        self.assertEqual('c06_pod_stop', evidence['dialect'])
        self.assertEqual(sorted(['schema_version', 'dialect', 'pod', 'pod_uid', 'node', 'start_line_returned_at', 'scheduled_at', 'issued_at',
                                 'delete_exit_code', 'deletion_timestamp', 'deletion_grace_period_seconds', 'watch_started', 'watch_events',
                                 'watch_malformed', 'terminated', 'terminated_received_at', 'deleted_received_at', 'log_stream_started',
                                 'failure_line_reason', 'end_confirmed_at']), sorted(evidence))
        self.assertEqual(('2026-11-28T10:02:40.000Z', 0), (evidence['end_confirmed_at'], evidence['delete_exit_code']))
        self.assertTrue(all(stream.stopped for stream in self.watches + self.logs))

    # W4
    def test_end_confirmed_at_59_seconds(self):
        self.watch_script = self.terminated_script(received=160.0 + 59)
        self.assertEqual(0, self.run_repeats())
        self.assertEqual(2, self.fake.subject_applies)

    def test_end_not_confirmed_at_61_seconds(self):
        self.watch_script = self.terminated_script(received=160.0 + 61)
        self.assertEqual(1, self.run_repeats())
        self.assert_unconfirmed_repeat()

    def test_end_never_terminated(self):
        self.watch_script = lambda name: [('MODIFIED', stop_pod('pod-' + self.subject, deletion='2026-11-28T10:03:10Z'), 161.0)]
        self.assertEqual(1, self.run_repeats())
        self.assert_unconfirmed_repeat()

    def assert_unconfirmed_repeat(self):
        self.assert_no_successor_apply()
        self.assert_not_attempted('consumer-successor', 'consumer_stop_unconfirmed')
        self.assert_not_attempted('verify', 'consumer_stop_unconfirmed')
        self.assertEqual(1, len(self.calls_of('bash', 'infra/scripts/lifecycle/lifecycle.sh', 'collect-job', self.subject)))
        self.assertIn(self.delete_job(), [call[0] for call in self.fake.calls])  # the first Job is collected, deleted and confirmed

    # W5
    def test_delete_failure_is_unconfirmed(self):
        self.fake.delete_code = 1
        self.assertEqual(1, self.run_repeats())
        self.assertEqual(1, self.evidence()['delete_exit_code'])
        self.assert_unconfirmed_repeat()

    # W6
    def test_job_delete_unconfirmed(self):
        self.fake.responses[self.delete_job()] = (1, '')
        self.assertEqual(1, self.run_repeats())
        self.assert_no_successor_apply()
        self.assert_not_attempted('consumer-successor', 'consumer_delete_unconfirmed')
        self.assertTrue(self.state()['safety_stop'])
        self.assertEqual((1, 'complete'), (self.records()['consumer-subject']['delete'], self.records()['consumer-subject']['outcome']))

    # W7 and plan check P2-2
    def test_successor_apply_failed(self):
        self.fake.subject_apply_codes = [0, 1]
        self.assertEqual(1, self.run_repeats())
        successor = self.records()['consumer-successor']
        self.assertEqual(('apply_failed', 1, 0, 0), (successor['outcome'], successor['apply'], successor['delete'], successor['confirm']))
        self.assert_not_attempted('verify', 'consumer_apply_failed')
        calls = [call[0] for call in self.fake.calls]
        failed = [i for i, args in enumerate(calls) if args == self.apply('consumer-subject', 1)][1]
        self.assertEqual(2, calls[failed:].count(self.delete_job()) + calls[failed:].count(('kubectl', 'get', 'pods', '-n', 'parchwell', '-l',
                                                                                              'job-name=' + self.subject, '-o', 'json', '--request-timeout=30s')))
        self.assertNotIn(self.wait('consumer-subject', 1, self.SUCCESSOR_WAIT), calls)

    def test_successor_render_failed(self):
        original = phase.Phase.render
        count = {'subject': 0}

        def render(instance, mode, repeat, *args, **kwargs):
            if mode == 'consumer-subject':
                count['subject'] += 1
                if count['subject'] == 2:
                    instance.render_code = 1
                    return None
            return original(instance, mode, repeat, *args, **kwargs)

        self.assertEqual(1, self.run_repeats(extra=[patch.object(phase.Phase, 'render', render)]))
        self.assertEqual(('render_failed', 1), (self.records()['consumer-successor']['outcome'], self.records()['consumer-successor']['render']))
        self.assert_not_attempted('verify', 'consumer_apply_failed')

    # W8
    def test_successor_wait_exhausted_wins(self):
        self.fake.responses[self.wait('consumer-subject', 1, self.SUCCESSOR_WAIT)] = (124, '')
        self.assertEqual(1, self.run_repeats())
        self.assert_not_attempted('verify', 'consumer_wait_exhausted')
        self.assertEqual('unknown', self.records()['consumer-successor']['outcome'])
        self.assertIn(self.delete_job(), [call[0] for call in self.fake.calls][self.fake.calls.index(next(c for c in self.fake.calls if c[0] == self.collect(self.subject + '.successor'))):])

    # W9
    def test_safety_stop_before_successor(self):
        def on_collect(args):
            if tuple(args) == self.collect():
                self.safety = True  # a safety stop appears during S4c

        self.fake.hooks.append(on_collect)
        self.assertEqual(1, self.run_repeats(extra=[patch.object(consumer_repeat.ConsumerRepeats, 'safety_stop', lambda instance: self.safety)]))
        self.assert_no_successor_apply()
        self.assert_not_attempted('consumer-successor', 'safety_stop')

    def test_a_torn_read_of_the_state_file_is_retried_and_an_unreadable_file_is_a_safety_stop(self):
        # The main thread rewrites phase-status.json in place, so the stop thread can read it half written.
        # The lock keeps this test's real reads and writes apart, so only the three injected tears can fail a read.
        failures = {'left': 3}
        reads = []
        file_lock = threading.Lock()
        saved = consumer_repeat.ConsumerRepeats.safety_stop
        saved_save_state = phase.Phase.save_state

        def torn(instance):
            if failures['left'] > 0 and threading.current_thread() is not threading.main_thread():
                failures['left'] -= 1
                reads.append('torn')
                raise phase.Failure('torn')
            with file_lock:
                if threading.current_thread() is not threading.main_thread():
                    reads.append('read')
                return saved(instance)

        def locked_save_state(instance, *args, **kwargs):
            with file_lock:
                return saved_save_state(instance, *args, **kwargs)

        with patch.object(consumer_repeat, 'SAFETY_READ_RETRY_SECONDS', 0), patch.object(phase.Phase, 'save_state', locked_save_state):
            self.assertEqual(0, self.run_repeats(extra=[patch.object(consumer_repeat.ConsumerRepeats, 'safety_stop', torn)]))
        self.assertEqual(2, self.fake.subject_applies)  # the successor was applied after the retries
        self.assertEqual(0, failures['left'])
        self.assertEqual(['torn', 'torn', 'torn', 'read'], reads)  # only the injected tears failed a read
        self.setUp()

        def unreadable(instance):
            if threading.current_thread() is not threading.main_thread():
                raise phase.Failure('torn')
            return saved(instance)

        with patch.object(consumer_repeat, 'SAFETY_READ_RETRY_SECONDS', 0):
            self.run_repeats(extra=[patch.object(consumer_repeat.ConsumerRepeats, 'safety_stop', unreadable)])
        self.assert_no_successor_apply()
        self.assert_not_attempted('consumer-successor', 'safety_stop')
        self.assertTrue(self.state()['safety_stop'])  # the main thread records the unreadable flag as a real safety stop

    # W10
    def test_successor_evidence_does_not_overwrite_first(self):
        self.assertEqual(0, self.run_repeats())
        collects = [call[0] for call in self.fake.calls if call[0][:3] == ('bash', 'infra/scripts/lifecycle/lifecycle.sh', 'collect-job') and call[0][3] == self.subject]
        self.assertEqual([self.collect(), self.collect(self.subject + '.successor')], collects)
        self.assertTrue((self.artifacts / self.subject / 'pod-stop.json').is_file())
        self.assertFalse((self.artifacts / (self.subject + '.successor') / 'pod-stop.json').exists())

    # W14 and plan check P2-3
    def stale_save(self):
        """A run_mode for S5 that saves its copy of the state after the stop thread ended, as run_mode saves its own copy whole."""
        original = phase.Phase.run_mode

        def run_mode(instance, mode, repeat, *args, **kwargs):
            if mode != 'loadgen':
                return original(instance, mode, repeat, *args, **kwargs)
            snapshot = json.loads(json.dumps(instance.state()))
            record = original(instance, mode, repeat, *args, **kwargs)
            self.thread_done.wait(5)
            snapshot['modes'] = [r for r in snapshot['modes']] + ([record] if record not in snapshot['modes'] else [])
            instance.save_state(snapshot)
            return record

        return patch.object(phase.Phase, 'run_mode', run_mode)

    def saving_threads(self):
        saved = phase.Phase.save_state
        threads = []

        def save_state(instance, state):
            threads.append(threading.current_thread())
            saved(instance, state)

        return threads, patch.object(phase.Phase, 'save_state', save_state)

    def test_c06_stop_thread_results_survive_loadgen_save(self):
        for confirmed in (True, False):
            with self.subTest(first_job_delete_confirmed=confirmed):
                self.setUp()
                if not confirmed:
                    self.fake.responses[self.delete_job()] = (1, '')
                threads, patch_save = self.saving_threads()
                self.run_repeats(extra=[self.stale_save(), patch_save])
                self.assertEqual({threading.main_thread()}, set(threads))  # the stop thread saved nothing
                state = self.state()
                self.assertEqual(SEVEN if confirmed else SEVEN, [record['mode'] for record in state['modes'] if record['repeat'] == 1])
                subject = self.records()['consumer-subject']
                self.assertEqual((0 if confirmed else 1, 0), (subject['delete'], subject['confirm']))
                self.assertEqual(not confirmed, bool(state.get('safety_stop')))

    # W15
    def test_c06_first_job_wait_unknown(self):
        self.fake.responses[self.wait('consumer-subject', 1, self.SUBJECT_WAIT)] = (124, '')
        self.assertEqual(1, self.run_repeats())
        self.assert_no_successor_apply()
        self.assertEqual('unknown', self.records()['consumer-subject']['outcome'])
        self.assertIn(self.delete_job(), [call[0] for call in self.fake.calls])
        self.assert_not_attempted('consumer-successor', 'consumer_wait_exhausted')
        self.assert_not_attempted('verify', 'consumer_wait_exhausted')

    # The start line did not complete: no stop, so no thread and no successor; the first instance ends by itself.
    def test_start_line_failed(self):
        self.fake.responses[self.wait('start-line', 1, 150)] = (1, '')
        self.assertEqual(1, self.run_repeats())
        self.assertEqual([], self.calls_of('kubectl', 'delete', 'pod'))
        self.assertEqual(SEVEN, [record['mode'] for record in self.state()['modes'] if record['repeat'] == 1])
        self.assert_not_attempted('consumer-successor', 'consumer_stop_unconfirmed')

    # W13
    def test_c06_phase_budget(self):
        phase_seconds, reserve = consumer_repeat.budget('C06')
        self.assertEqual((reserve + 2800, 6600), (phase_seconds, reserve))
        for late, reason in ((1, 'orchestration_deadline'), (0, None)):
            with self.subTest(seconds_short=late):
                self.setUp()

                def at_verify(args, late=late):
                    if args[:3] == ['bash', 'infra/scripts/lifecycle/lifecycle.sh', 'wait-job'] and args[3] == self.name('verify', 1):
                        self.now = START + phase_seconds - reserve + late  # repeat 2 then finds `reserve - late` seconds left

                self.fake.hooks.append(at_verify)
                self.run_repeats(slots=(1, 2))
                repeat_two = [record for record in self.state()['modes'] if record['repeat'] == 2]
                self.assertEqual(SEVEN, [record['mode'] for record in repeat_two])
                self.assertEqual(reason, repeat_two[0].get('reason') if reason else None)
                if reason:
                    self.assertTrue(all(record.get('reason') == reason for record in repeat_two))
                else:
                    self.assertNotEqual('not_attempted', repeat_two[0]['outcome'])

    def test_worst_case_sums_and_reserve(self):
        self.assertEqual((5042, 5042, 5042), tuple(consumer_repeat.worst_case_seconds(name) for name in ('C01', 'C03', 'C10')))
        self.assertEqual(5097, consumer_repeat.worst_case_seconds('C18'))
        self.assertEqual(5097, consumer_repeat.worst_case_seconds('C02'))
        worst = consumer_repeat.worst_case_seconds('C06')
        self.assertEqual(6541, worst)
        self.assertEqual(-(-worst // 100) * 100, consumer_repeat.C06_REPEAT_RESERVE_SECONDS)
        self.assertEqual((7200, 5100), consumer_repeat.budget('C18'))
        self.assertEqual((7200, 5100), consumer_repeat.budget('C02'))
        self.assertEqual((7200, 5100), consumer_repeat.budget('C01'))

    # Every path that appends records for a C06 repeat appends the same seven.
    def test_pod_unavailable_appends_seven_records(self):
        self.fake.pods = lambda job: {'items': []}
        self.assertEqual(1, self.run_repeats())
        records = [record for record in self.state()['modes'] if record['repeat'] == 1]
        self.assertEqual(['consumer-subject', 'consumer-witness', 'consumer-readiness', 'start-line', 'loadgen', 'consumer-successor', 'verify'],
                         [record['mode'] for record in records])
        self.assert_not_attempted('consumer-successor', 'consumer_stop_pod_unavailable')
        # The evidence of the unavailable pod is a C06 file, so the archive reads it as one.
        evidence = self.evidence()
        self.assertEqual(('c06_pod_stop', None, None), (evidence['dialect'], evidence['pod'], evidence['end_confirmed_at']))
        self.assertIn('end_confirmed_at', evidence)

    def test_successor_apply_that_raises_is_a_failed_apply(self):
        self.fake.subject_apply_codes = [0, OSError('apply could not run')]
        self.assertEqual(1, self.run_repeats())
        successor = self.records()['consumer-successor']
        self.assertEqual(('apply_failed', None), (successor['outcome'], successor['apply']))
        self.assertTrue(self.state()['safety_stop'])  # no Job is known to exist or to be gone
        self.assert_not_attempted('verify', 'safety_stop')  # a safety stop wins over the skip reason, as run_mode sets it
        self.assertEqual((None, None), (successor['delete'], successor['confirm']))  # the thread stopped at the apply: no delete ran, so the safety stop covers it
        self.assertEqual('safety_stop', self.records()['consumer-witness']['reason'])  # the repeat ran on to its last record: no crash on the missing apply time
        self.assertEqual(SEVEN, [record['mode'] for record in self.state()['modes'] if record['repeat'] == 1])

    def test_storage_check_exhaustion_appends_seven_records_per_repeat(self):
        self.fake.logs = {}
        original = Fake.check_log
        self.fake.check_log = lambda job: 'consumer_storage_check result=failed cause=x\n'
        with patch.object(consumer_repeat, 'STORAGE_CHECK_CAP_SECONDS', 0):
            self.assertEqual(1, self.run_repeats(slots=(1, 2, 3, 4, 5)))
        for repeat in range(1, 6):
            modes = [record['mode'] for record in self.state()['modes'] if record['repeat'] == repeat]
            self.assertEqual(SEVEN, modes, repeat)
        self.assertIsNotNone(original)


EIGHT = ['consumer-subject', 'consumer-witness', 'consumer-readiness', 'start-line', 'loadgen', 'consumer-instance-2', 'consumer-instance-3', 'verify']
LIFECYCLE = 'infra/scripts/lifecycle/lifecycle.sh'


def c04_pod(name='pod-a', phase_name='Failed', terminated=True, exit_code=137):
    """A subject pod as `kubectl get pods -o json` lists it, with or without a terminated container state."""
    state = ({'terminated': {'exitCode': exit_code, 'signal': 9, 'reason': 'Error', 'startedAt': '2026-11-28T09:59:00Z', 'finishedAt': '2026-11-28T10:00:30Z'}}
             if terminated else {'running': {'startedAt': '2026-11-28T09:59:00Z'}})
    return {'metadata': {'name': name, 'uid': 'uid-' + name}, 'status': {'phase': phase_name, 'containerStatuses': [{'name': 'enrichment-consumer', 'state': state}]}}


class C04Fake(Fake):
    """The consumer fake plus the C04 instance commands. Every command on the subject Job is also appended to events, in order."""
    def __init__(self, test):
        super().__init__(test)
        self.events = []
        self.waits = []  # exit codes of the subject Job's waits, in order; a wait with no entry fails the Job (1)
        self.wait_count = 0
        self.apply_codes = []  # exit codes of the subject Job's applies; the first is the member start
        self.apply_count = 0
        self.delete_codes = []
        self.delete_count = 0
        self.end_pods = lambda instance, poll: [c04_pod('pod-' + str(instance))]  # the pods a poll of the instance's end lists
        self.poll_counts = {}
        self.poll_starts = {}  # instance -> the fake clock at the start of each poll
        self.poll_seconds = 0.0  # how long each poll takes on the fake clock
        self.confirm_items = lambda deletes: []  # the pods that remain after the n-th delete of the subject Job

    def __call__(self, instance, args, seconds, output=None, maximum=4 * 1024 * 1024):
        args = list(map(str, args))
        job = self.test.subject
        if args[:3] == ['bash', LIFECYCLE, 'wait-job'] and args[3] == job:
            self.calls.append((tuple(args), seconds, self.test.now))
            self.wait_count += 1
            self.events.append(('wait', self.wait_count, int(args[4]), seconds))
            return self.waits[self.wait_count - 1] if self.wait_count <= len(self.waits) else 1
        if args[:3] == ['bash', LIFECYCLE, 'collect-job'] and args[3] == job:
            self.calls.append((tuple(args), seconds, self.test.now))
            self.events.append(('collect', args[4] if len(args) > 4 else None, seconds))
            return 0
        if args[:3] == ['kubectl', 'apply', '-f'] and Path(args[3]).stem == 'rendered-' + job:
            self.calls.append((tuple(args), seconds, self.test.now))
            self.apply_count += 1
            self.events.append(('apply', self.apply_count))
            code = self.apply_codes[self.apply_count - 1] if self.apply_count <= len(self.apply_codes) else 0
            if isinstance(code, Exception):
                raise code
            return code
        if args[:3] == ['kubectl', 'delete', 'job'] and args[3] == job:
            self.calls.append((tuple(args), seconds, self.test.now))
            self.delete_count += 1
            self.events.append(('delete', self.delete_count))
            for hook in self.hooks:
                hook(args)
            return self.delete_codes[self.delete_count - 1] if self.delete_count <= len(self.delete_codes) else 0
        if args[:3] == ['kubectl', 'get', 'pods'] and output is not None:
            name = Path(output).name
            ended = re.fullmatch(re.escape(job) + r'-i([0-9]+)-end-pods\.json', name)
            if ended:
                self.calls.append((tuple(args), seconds, self.test.now))
                number = int(ended.group(1))
                self.poll_counts[number] = self.poll_counts.get(number, 0) + 1
                self.events.append(('poll', number, self.poll_counts[number]))
                self.poll_starts.setdefault(number, []).append(self.test.now)
                Path(output).write_text(json.dumps({'items': self.end_pods(number, self.poll_counts[number])}))
                self.test.now += self.poll_seconds
                return 0
            if name == f'confirm-{job}.json':
                self.calls.append((tuple(args), seconds, self.test.now))
                self.events.append(('confirm', self.delete_count))
                Path(output).write_text(json.dumps({'items': self.confirm_items(self.delete_count)}))
                return 0
        return super().__call__(instance, args, seconds, output, maximum)


class C04InstanceTests(unittest.TestCase):
    """The C04 C0 repeat (plan c04-run 3C.2 to 3C.5, requirements W2 to W10): three sequential subject instances beside the load generator.

    One repeat runs. The clock is a fake that moves only when a command sleeps or a hook sets it. The load generator's wait blocks until
    the instance thread has ended, so the order of the two threads' commands is fixed.
    """
    main, name, apply, wait = (ConsumerRepeatTests.main, ConsumerRepeatTests.name, ConsumerRepeatTests.apply, ConsumerRepeatTests.wait)
    utc, records = C18StopTests.utc, C18StopTests.records
    SECOND_WAIT = 1800  # an instance that starts at its apply waits for the whole Job deadline

    def setUp(self):
        ConsumerRepeatTests.setUp(self)
        state = json.loads((self.private / 'phase.json').read_text())
        state['scenario'] = 'C04'
        (self.private / 'phase.json').write_text(json.dumps(state))
        self.fake = C04Fake(self)
        self.subject = self.name('consumer-subject', 1)
        self.thread_done = threading.Event()
        self.s5_saw_thread = None
        self.fake.hooks.append(self.hook)

    def hook(self, args):
        if args[:3] == ['bash', LIFECYCLE, 'wait-job']:
            if args[3] == self.name('start-line', 1):
                self.now = START + 100.0
            elif args[3] == self.name('loadgen', 1):
                self.s5_saw_thread = self.thread_done.wait(5)  # S5 runs while the instance thread works; the witness wait starts only after both
                self.now += 300

    def run_repeats(self, extra=()):
        original = consumer_repeat.ConsumerRepeats.instance_chain

        def chain(instance, state):
            try:
                original(instance, state)
            finally:
                self.thread_done.set()

        stack = contextlib.ExitStack()
        stack.enter_context(patch.object(phase.Phase, 'run', autospec=True, side_effect=self.fake))
        stack.enter_context(patch.object(phase.Phase, 'sleep', side_effect=lambda seconds: setattr(self, 'now', self.now + seconds)))
        stack.enter_context(patch.object(time, 'monotonic', side_effect=lambda: self.now))
        stack.enter_context(patch.object(consumer_repeat, 'SLOTS', (1,)))
        stack.enter_context(patch.object(consumer_repeat, 'utc', side_effect=self.utc))
        stack.enter_context(patch.object(consumer_repeat.ConsumerRepeats, 'instance_chain', autospec=True, side_effect=chain))
        stack.enter_context(patch.object(phase.Phase, 'consumer_repeats', lambda instance: consumer_repeat.ConsumerRepeats(instance, phase.strict_json)))
        for manager in extra:
            stack.enter_context(manager)
        with stack, contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return phase.main(['run-repeats'])

    def state(self):
        return json.loads((self.artifacts / 'phase-status.json').read_text())

    def end(self, instance):
        directory = self.subject if instance == 1 else f'{self.subject}.i{instance}'
        return json.loads((self.artifacts / directory / 'instance-end.json').read_text())

    def assert_not_attempted(self, mode, reason):
        record = self.records()[mode]
        self.assertEqual(('not_attempted', reason), (record['outcome'], record['reason']), mode)

    def kinds(self):
        """The subject Job's commands in order, without their numbers and bounds."""
        return [event[0] if event[0] != 'collect' else ('collect', event[1]) for event in self.fake.events]

    # W2
    def test_c04_instances_in_order(self):
        self.assertEqual(0, self.run_repeats())
        self.assertTrue(self.s5_saw_thread)
        records = [record for record in self.state()['modes'] if record['repeat'] == 1]
        self.assertEqual(EIGHT, [record['mode'] for record in records])
        self.assertEqual(self.fake.events, [
            ('apply', 1),
            ('wait', 1, 1700, 1790), ('poll', 1, 1), ('collect', None, 210), ('delete', 1), ('confirm', 1), ('apply', 2),
            ('wait', 2, 1800, 1890), ('poll', 2, 1), ('collect', self.subject + '.i2', 210), ('delete', 2), ('confirm', 2), ('apply', 3),
            ('wait', 3, 1800, 1890), ('poll', 3, 1), ('collect', self.subject + '.i3', 210), ('delete', 3), ('confirm', 3)])
        by_mode = {record['mode']: record for record in records}
        for mode in ('consumer-subject', 'consumer-instance-2', 'consumer-instance-3'):
            record = by_mode[mode]
            self.assertEqual((self.subject, 'failed', 1, 0, 0, 0), (record['job'], record['outcome'], record['wait'], record['collect'], record['delete'], record['confirm']), mode)
        for mode in ('consumer-instance-2', 'consumer-instance-3'):
            self.assertEqual((0, 0, 1800), (by_mode[mode]['render'], by_mode[mode]['apply'], by_mode[mode]['deadline']), mode)
        self.assertFalse(self.state()['safety_stop'])
        self.assertEqual(['complete', 'complete'], [by_mode['consumer-witness']['outcome'], by_mode['verify']['outcome']])
        calls = [call[0] for call in self.fake.calls]
        self.assertTrue(calls.index(self.apply('start-line', 1)) < calls.index(('bash', LIFECYCLE, 'wait-job', self.subject, '1700')))
        self.assertTrue(calls.index(('bash', LIFECYCLE, 'collect-job', self.subject, self.subject + '.i3')) < calls.index(self.apply('verify', 1)))

    # 3C.4
    def test_instance_end_json(self):
        self.assertEqual(0, self.run_repeats())
        keys = ['dialect', 'end_confirmed', 'end_confirmed_at', 'instance', 'job', 'phase', 'pod', 'pod_uid', 'terminated']
        for instance in (1, 2, 3):
            document = self.end(instance)
            self.assertEqual(keys, sorted(document), instance)
            self.assertEqual(['exit_code', 'finished_at', 'reason', 'signal', 'started_at'], sorted(document['terminated']))
            self.assertEqual(('c04_instance_end', instance, self.subject, 'Failed', f'pod-{instance}', f'uid-pod-{instance}', True, '2026-11-28T10:01:40.000Z'),
                             (document['dialect'], document['instance'], document['job'], document['phase'], document['pod'], document['pod_uid'],
                              document['end_confirmed'], document['end_confirmed_at']))
            self.assertEqual((137, 9, 'Error'), (document['terminated']['exit_code'], document['terminated']['signal'], document['terminated']['reason']))

    def test_instance_end_json_when_unconfirmed(self):
        self.fake.end_pods = lambda instance, poll: [c04_pod(terminated=False, phase_name='Running')]
        self.assertEqual(1, self.run_repeats())
        document = self.end(1)
        self.assertEqual(('Running', 'pod-a', None, False, None), (document['phase'], document['pod'], document['terminated'], document['end_confirmed'], document['end_confirmed_at']))

    # W3
    def test_c04_end_unconfirmed(self):
        self.fake.end_pods = lambda instance, poll: [c04_pod(terminated=False, phase_name='Running')]
        self.assertEqual(1, self.run_repeats())
        self.assertEqual(61, self.fake.poll_counts[1])  # a poll at 0 s, then every second up to and including 60 s
        self.assertEqual({1: 61}, self.fake.poll_counts)
        self.assertEqual(['apply', 'wait'] + ['poll'] * 61 + [('collect', None), 'delete', 'confirm'], self.kinds())
        self.assertEqual(1, self.fake.apply_count)  # only the member start
        self.assert_not_attempted('consumer-instance-2', 'consumer_instance_end_unconfirmed')
        self.assert_not_attempted('consumer-instance-3', 'consumer_instance_end_unconfirmed')
        self.assert_not_attempted('verify', 'consumer_instance_end_unconfirmed')
        self.assertEqual(1, self.fake.delete_count)  # the Job is deleted and confirmed
        self.assertFalse(self.state()['safety_stop'])
        self.assertEqual(EIGHT, [record['mode'] for record in self.state()['modes'] if record['repeat'] == 1])

    def test_c04_end_confirmed_at_cap(self):
        for poll in (60, 61):
            with self.subTest(poll=poll):
                self.setUp()
                self.fake.end_pods = lambda instance, count, poll=poll: ([c04_pod()] if instance > 1 or count >= poll else [c04_pod(terminated=False, phase_name='Running')])
                self.assertEqual(0, self.run_repeats())
                self.assertEqual(poll, self.fake.poll_counts[1])
                self.assertEqual(3, self.fake.apply_count)  # instance 2 and 3 applied
                self.assertTrue(self.end(1)['end_confirmed'])

    def test_no_poll_starts_after_the_cap_when_each_poll_takes_time(self):
        self.fake.poll_seconds = 0.4
        self.fake.end_pods = lambda instance, poll: [c04_pod(terminated=False, phase_name='Running')]
        self.assertEqual(1, self.run_repeats())
        starts = self.fake.poll_starts[1]
        self.assertEqual(START + 100.0, starts[0])
        self.assertLessEqual(starts[-1] - starts[0], 60.0)  # the next read would have started after 60 s: 1.4 s after the previous one
        self.assertGreater(starts[-1] - starts[0] + 1.4, 60.0)
        self.assertEqual(43, len(starts))  # 60 s in steps of 0.4 s of work and 1 s of sleep
        self.assert_not_attempted('verify', 'consumer_instance_end_unconfirmed')

    # W4
    def test_c04_end_shapes(self):
        shapes = (('two pods', lambda: [c04_pod('pod-a'), c04_pod('pod-b')], False),
                  ('running with terminated', lambda: [c04_pod(phase_name='Running')], False),
                  ('failed without terminated', lambda: [c04_pod(terminated=False)], False),
                  ('succeeded with terminated', lambda: [c04_pod(phase_name='Succeeded', exit_code=0)], True),
                  ('failed with terminated', lambda: [c04_pod()], True),
                  ('no pod', lambda: [], False))
        for label, pods, confirmed in shapes:
            with self.subTest(shape=label):
                self.setUp()
                self.fake.end_pods = lambda instance, poll, pods=pods: pods()
                self.run_repeats()
                self.assertEqual(confirmed, self.end(1)['end_confirmed'])
                self.assertEqual(3 if confirmed else 1, self.fake.apply_count)

    def test_a_failed_pod_list_is_not_a_confirmation_and_the_poll_goes_on(self):
        original = self.fake.end_pods
        self.fake.end_pods = lambda instance, poll: [c04_pod()] if poll >= 3 else original(instance, poll)
        reads = {'count': 0}
        base = C04Fake.__call__

        def failing(fake, instance, args, seconds, output=None, maximum=4 * 1024 * 1024):
            if output is not None and Path(output).name.endswith('-i1-end-pods.json') and reads['count'] < 2:
                reads['count'] += 1
                fake.calls.append((tuple(map(str, args)), seconds, self.now))
                Path(output).write_text('not json' if reads['count'] == 1 else '')
                return 0 if reads['count'] == 1 else 1
            return base(fake, instance, args, seconds, output, maximum)

        self.fake.__class__ = type('Failing', (C04Fake,), {'__call__': failing})
        self.assertEqual(0, self.run_repeats())
        self.assertTrue(self.end(1)['end_confirmed'])
        self.assertEqual(3, self.fake.apply_count)

    # W5
    def test_c04_wait_unknown(self):
        self.fake.waits = [1, 124]
        self.assertEqual(1, self.run_repeats())
        self.assertEqual(2, self.fake.apply_count)  # the third instance is not applied
        self.assertEqual(('unknown', 124, 0, 0), tuple(self.records()['consumer-instance-2'][key] for key in ('outcome', 'wait', 'delete', 'confirm')))
        self.assertEqual(2, self.fake.delete_count)  # instance 2 takes the delete_confirm path
        self.assert_not_attempted('consumer-instance-3', 'consumer_wait_exhausted')
        self.assert_not_attempted('verify', 'consumer_wait_exhausted')

    def test_c04_wait_unknown_wins_over_an_unconfirmed_end(self):
        self.fake.waits = [124]
        self.fake.end_pods = lambda instance, poll: [c04_pod(terminated=False, phase_name='Running')]
        self.assertEqual(1, self.run_repeats())
        self.assertEqual(1, self.fake.apply_count)
        for mode in ('consumer-instance-2', 'consumer-instance-3', 'verify'):
            self.assert_not_attempted(mode, 'consumer_wait_exhausted')

    def test_c04_witness_wait_unknown_skips_only_verify(self):
        base = C04Fake.__call__

        def witness_unknown(fake, instance, args, seconds, output=None, maximum=4 * 1024 * 1024):
            if tuple(map(str, args))[:4] == ('bash', LIFECYCLE, 'wait-job', self.name('consumer-witness', 1)):
                fake.calls.append((tuple(map(str, args)), seconds, self.now))
                return 124
            return base(fake, instance, args, seconds, output, maximum)

        self.fake.__class__ = type('WitnessUnknown', (C04Fake,), {'__call__': witness_unknown})
        self.assertEqual(1, self.run_repeats())
        self.assertEqual(3, self.fake.apply_count)  # every instance ran
        self.assertEqual('failed', self.records()['consumer-instance-3']['outcome'])
        self.assertEqual('unknown', self.records()['consumer-witness']['outcome'])
        self.assert_not_attempted('verify', 'consumer_wait_exhausted')

    # W6, and plan check P2-2
    def test_c04_delete_unconfirmed(self):
        self.fake.confirm_items = lambda deletes: [c04_pod()] if deletes == 1 else []
        self.assertEqual(1, self.run_repeats())
        self.assertEqual(1, self.fake.apply_count)
        self.assert_not_attempted('consumer-instance-2', 'consumer_delete_unconfirmed')
        self.assert_not_attempted('consumer-instance-3', 'consumer_delete_unconfirmed')
        self.assert_not_attempted('verify', 'consumer_delete_unconfirmed')
        self.assertTrue(self.state()['safety_stop'])  # the main thread sets it after the join
        self.assertEqual('safety_stop', self.records()['consumer-witness']['reason'])
        self.assertEqual((0, 0, 'failed'), tuple(self.records()['consumer-subject'][key] for key in ('delete', 'confirm', 'outcome')))
        self.assertEqual(EIGHT, [record['mode'] for record in self.state()['modes'] if record['repeat'] == 1])

    def test_c04_delete_command_failed(self):
        self.fake.delete_codes = [1]
        self.assertEqual(1, self.run_repeats())
        self.assert_not_attempted('consumer-instance-2', 'consumer_delete_unconfirmed')
        self.assertTrue(self.state()['safety_stop'])

    def test_c04_last_instance_delete_is_part_of_the_chain_and_unconfirmed_sets_the_safety_stop(self):
        self.fake.confirm_items = lambda deletes: [c04_pod()] if deletes == 3 else []
        self.assertEqual(1, self.run_repeats())
        self.assertEqual(3, self.fake.apply_count)
        self.assertEqual(['failed'] * 3, [self.records()[mode]['outcome'] for mode in ('consumer-subject', 'consumer-instance-2', 'consumer-instance-3')])
        self.assert_not_attempted('verify', 'consumer_delete_unconfirmed')
        self.assertTrue(self.state()['safety_stop'])

    def test_c04_apply_failed(self):
        self.fake.apply_codes = [0, 1]
        self.assertEqual(1, self.run_repeats())
        record = self.records()['consumer-instance-2']
        self.assertEqual(('apply_failed', 1, None, 0, 0), (record['outcome'], record['apply'], record['wait'], record['delete'], record['confirm']))
        self.assertEqual(2, self.fake.delete_count)  # the first instance's Job, and the Job of the failed apply
        self.assertNotIn(('wait', 2), [event[:2] for event in self.fake.events])
        self.assert_not_attempted('consumer-instance-3', 'consumer_apply_failed')
        self.assert_not_attempted('verify', 'consumer_apply_failed')
        self.assertFalse(self.state()['safety_stop'])  # the failed instance's Job delete was confirmed

    def test_c04_apply_that_raises_is_a_failed_apply_and_sets_the_safety_stop(self):
        self.fake.apply_codes = [0, RuntimeError('no kubectl')]
        self.assertEqual(1, self.run_repeats())
        record = self.records()['consumer-instance-2']
        self.assertEqual(('apply_failed', None, None, None), (record['outcome'], record['apply'], record['delete'], record['confirm']))
        self.assert_not_attempted('consumer-instance-3', 'consumer_apply_failed')
        self.assert_not_attempted('verify', 'consumer_apply_failed')
        self.assertTrue(self.state()['safety_stop'])  # a Job may exist and none is known to be gone

    def test_c04_render_failed(self):
        original = phase.Phase.render
        count = {'subject': 0}

        def render(instance, mode, repeat, *args, **kwargs):
            if mode == 'consumer-subject':
                count['subject'] += 1
                if count['subject'] == 2:
                    instance.render_code = 1
                    return None
            return original(instance, mode, repeat, *args, **kwargs)

        self.assertEqual(1, self.run_repeats(extra=(patch.object(phase.Phase, 'render', autospec=True, side_effect=render),)))
        record = self.records()['consumer-instance-2']
        self.assertEqual(('render_failed', 1, None, None), (record['outcome'], record['render'], record['apply'], record['deadline']))
        self.assertEqual(1, self.fake.apply_count)
        self.assert_not_attempted('consumer-instance-3', 'consumer_apply_failed')
        self.assert_not_attempted('verify', 'consumer_apply_failed')

    def test_c04_safety_stop_before_the_next_instance(self):
        # The load generator's own save rewrites the state file from its earlier copy, so the flag is given to the thread directly.
        stopped = patch.object(consumer_repeat.ConsumerRepeats, 'safety_stop_from_thread', return_value=(True, False))
        self.assertEqual(1, self.run_repeats(extra=(stopped,)))
        self.assertEqual(1, self.fake.apply_count)
        self.assertEqual(1, self.fake.delete_count)
        self.assert_not_attempted('consumer-instance-2', 'safety_stop')
        self.assert_not_attempted('consumer-instance-3', 'safety_stop')
        self.assert_not_attempted('verify', 'safety_stop')

    def test_c04_unreadable_safety_stop_counts_as_set(self):
        stopped = patch.object(consumer_repeat.ConsumerRepeats, 'safety_stop_from_thread', return_value=(True, True))
        self.assertEqual(1, self.run_repeats(extra=(stopped,)))
        self.assertEqual(1, self.fake.apply_count)
        self.assertTrue(self.state()['safety_stop'])  # the main thread sets it, so that the state and the thread agree
        self.assertEqual('safety_stop', self.records()['consumer-witness']['reason'])
        self.assert_not_attempted('verify', 'safety_stop')

    def test_c04_instance_thread_failure_before_the_apply(self):
        def raising(instance, chain, number):
            raise RuntimeError('synthetic')

        self.assertEqual(1, self.run_repeats(extra=(patch.object(consumer_repeat.ConsumerRepeats, 'instance_apply', autospec=True, side_effect=raising),)))
        self.assertEqual(1, self.fake.apply_count)
        self.assert_not_attempted('consumer-instance-2', 'consumer_apply_failed')
        self.assert_not_attempted('consumer-instance-3', 'consumer_apply_failed')
        self.assert_not_attempted('verify', 'consumer_apply_failed')
        self.assertFalse(self.state()['safety_stop'])  # the first Job's delete was confirmed

    def test_c04_instance_thread_failure_after_an_apply_sets_the_safety_stop(self):
        original = consumer_repeat.ConsumerRepeats.instance_confirm_end

        def end(instance, job, number, destination):
            if number == 2:
                raise RuntimeError('synthetic')
            return original(instance, job, number, destination)

        self.assertEqual(1, self.run_repeats(extra=(patch.object(consumer_repeat.ConsumerRepeats, 'instance_confirm_end', autospec=True, side_effect=end),)))
        self.assertEqual(2, self.fake.apply_count)
        record = self.records()['consumer-instance-2']
        self.assertEqual(('failed', 1, None, None), (record['outcome'], record['wait'], record['collect'], record['delete']))
        self.assert_not_attempted('consumer-instance-3', 'consumer_apply_failed')
        self.assertTrue(self.state()['safety_stop'])  # instance 2's Job was applied and no delete was confirmed

    def test_each_instance_wait_is_anchored_to_its_own_apply(self):
        self.fake.end_pods = lambda instance, poll: [c04_pod()] if poll >= 11 else [c04_pod(terminated=False, phase_name='Running')]
        self.assertEqual(0, self.run_repeats())
        waits = [event for event in self.fake.events if event[0] == 'wait']
        self.assertEqual([1700, 1800, 1800], [event[2] for event in waits])
        self.assertEqual([1790, 1890, 1890], [event[3] for event in waits])
        self.assertEqual([11, 11, 11], [self.fake.poll_counts[number] for number in (1, 2, 3)])

    # W5 (and W7 of the c04-run plan): phase C1 has no instance thread; its only extra commands are the pause execs of C04PauseTests.
    def test_c04_c1_generic(self):
        state = json.loads((self.private / 'phase.json').read_text())
        state['phase'] = 'C1'
        (self.private / 'phase.json').write_text(json.dumps(state))
        self.assertEqual(1, self.run_repeats())  # this fake lists no subject pod, so P0 fails: the verifier is not attempted (consumer_pause_failed)
        self.assertEqual(SIX, [record['mode'] for record in self.state()['modes'] if record['repeat'] == 1])
        self.assertEqual('consumer_pause_failed', self.records()['verify']['reason'])
        self.assertEqual([], self.fake.events)  # no instance thread: no subject command is the C04 chain's
        self.assertEqual((7200, 5100), consumer_repeat.budget('C04', 'C1'))
        self.assertEqual(0, self.records()['consumer-subject']['wait'])
        self.assertEqual([], [call for call in self.fake.calls if call[0][:2] == ('kubectl', 'exec')])  # the fake lists no pod, so P0 sends no exec

    # W9
    def test_worst_case(self):
        self.assertEqual((5042, 5097, 6541), tuple(consumer_repeat.worst_case_seconds(name) for name in ('C01', 'C18', 'C06')))
        worst = consumer_repeat.worst_case_seconds('C04')
        self.assertEqual(9151, worst)
        self.assertEqual(-(-worst // 100) * 100, consumer_repeat.C04_REPEAT_RESERVE_SECONDS)
        self.assertEqual((12000, 9200), consumer_repeat.budget('C04'))
        self.assertEqual((12000, 9200), consumer_repeat.budget('C04', 'C0'))
        self.assertEqual((7200, 5100), consumer_repeat.budget('C04', 'C1'))
        self.assertEqual((9400, 6600), consumer_repeat.budget('C06', 'C1'))
        for name in ('C01', 'C03', 'C10', 'C18', 'C02'):
            self.assertEqual((7200, 5100), consumer_repeat.budget(name))

    def test_c04_phase_budget_starts_a_repeat_only_with_the_reserve_left(self):
        phase_seconds, reserve = consumer_repeat.budget('C04')
        for late, reason in ((1, 'orchestration_deadline'), (0, None)):
            with self.subTest(seconds_short=late):
                self.setUp()

                def at_verify(args, late=late):
                    if args[:3] == ['bash', LIFECYCLE, 'wait-job'] and args[3] == self.name('verify', 1):
                        self.now = START + phase_seconds - reserve + late  # repeat 2 then finds `reserve - late` seconds left

                self.fake.hooks.append(at_verify)
                self.run_repeats(extra=(patch.object(consumer_repeat, 'SLOTS', (1, 2)),))
                repeat_two = [record for record in self.state()['modes'] if record['repeat'] == 2]
                self.assertEqual(EIGHT, [record['mode'] for record in repeat_two])
                self.assertEqual(reason, repeat_two[0].get('reason') if reason else None)
                if reason:
                    self.assertTrue(all(record.get('reason') == reason for record in repeat_two))
                else:
                    self.assertNotEqual('not_attempted', repeat_two[0]['outcome'])

    # Every path that appends records for a C04 C0 repeat appends the same eight.
    def test_paths_that_run_no_instance_append_eight_records(self):
        self.fake.layout = lambda poll: {PODS[0]: [event(list(range(16)))]}  # readiness is never observed
        with patch.object(consumer_repeat, 'READINESS_CAP_SECONDS', 10):
            self.assertEqual(1, self.run_repeats())
        records = [record for record in self.state()['modes'] if record['repeat'] == 1]
        self.assertEqual(EIGHT, [record['mode'] for record in records])
        self.assertTrue(all(record['outcome'] == 'not_attempted' for record in records[3:]))

    def test_a_member_apply_failure_appends_eight_records(self):
        self.fake.apply_codes = [1]
        self.assertEqual(1, self.run_repeats())
        records = [record for record in self.state()['modes'] if record['repeat'] == 1]
        self.assertEqual(EIGHT, [record['mode'] for record in records])
        self.assertEqual(['consumer_apply_failed'] * 3, [record['reason'] for record in records[5:]])

    def test_first_repeat_not_counted_skips_the_rest_with_eight_records_each(self):
        self.fake.responses[self.wait('verify', 1, 750)] = (124, '')
        self.assertEqual(1, self.run_repeats(extra=(patch.object(consumer_repeat, 'SLOTS', (1, 2, 3, 4, 5)),)))
        for repeat in (2, 3, 4, 5):
            records = [record for record in self.state()['modes'] if record['repeat'] == repeat]
            self.assertEqual(EIGHT, [record['mode'] for record in records], repeat)
            self.assertEqual({('not_attempted', 'consumer_repeat_not_counted')}, {(record['outcome'], record['reason']) for record in records}, repeat)

    def test_storage_check_exhaustion_appends_eight_records_per_repeat(self):
        self.fake.check_log = lambda job: 'consumer_storage_check result=failed cause=x\n'
        with patch.object(consumer_repeat, 'STORAGE_CHECK_CAP_SECONDS', 0):
            self.assertEqual(1, self.run_repeats(extra=(patch.object(consumer_repeat, 'SLOTS', (1, 2, 3, 4, 5)),)))
        for repeat in range(1, 6):
            self.assertEqual(EIGHT, [record['mode'] for record in self.state()['modes'] if record['repeat'] == repeat], repeat)

    def test_instance_count_matches_the_scenario_and_the_collector(self):
        import yaml
        document = yaml.safe_load((REPO / 'scenarios/C04/scenario.yaml').read_text())
        self.assertEqual(3, document['consumer_processing']['configurations']['C0']['subject_instances'])
        self.assertEqual(consumer_repeat.SUBJECT_INSTANCES, document['consumer_processing']['configurations']['C0']['subject_instances'])
        collector = (REPO / 'infra/scripts/lifecycle/lifecycle.sh').read_text()
        self.assertIn(f'C04_SUBJECT_INSTANCES = {consumer_repeat.SUBJECT_INSTANCES}\n', collector)
        self.assertEqual(1, document['consumer_processing']['configurations']['C1']['subject_instances'])


def call_is_overlap_listing(call):
    """True for the overlap thread's read of the first instance's pods."""
    return call[0][:3] == ('kubectl', 'get', 'pods') and 'job-name=' in call[0][6] and call[1] == 30 and call[0][-1] == '--request-timeout=30s'


def call_is_stop_listing(call):
    return call[0][:3] == ('kubectl', 'get', 'pods')


POD_EPOCH = 5000.0  # the fake pod clock reads POD_EPOCH plus the seconds since START
PAUSE_POD = 'pod-subject-1'


class PauseFake(Fake):
    """The consumer fake plus the C04 phase C1 pause commands: the subject pod read and the two kinds of exec."""
    def __init__(self, test):
        super().__init__(test)
        self.pods = lambda: [{'metadata': {'name': PAUSE_POD, 'uid': 'uid-subject'}, 'spec': {'nodeName': 'node-1'}, 'status': {'phase': 'Running'}}]
        self.execs = []  # (kind, pause index, send time in seconds since START, args)
        self.stop_result = lambda index: (0, f'4242\n{self.pod_clock():.9f}\n')
        self.skew = {}  # pause index -> seconds added to the pod time that its CONT prints
        self.cont_codes = lambda index, attempt: 0
        self.cont_attempts = {}

    def pod_clock(self):
        return POD_EPOCH + self.test.now - START

    def __call__(self, instance, args, seconds, output=None, maximum=4 * 1024 * 1024):
        args = list(map(str, args))
        if args[:3] == ['kubectl', 'get', 'pods'] and output is not None and Path(output).name.endswith('-pause-pods.json'):
            self.calls.append((tuple(args), seconds, self.test.now))
            Path(output).write_text(json.dumps({'items': self.pods()}))
            return 0
        if args[:2] == ['kubectl', 'exec']:
            self.calls.append((tuple(args), seconds, self.test.now))
            script = args[11]
            if script == consumer_repeat.STOP_SCRIPT:
                index = len([e for e in self.execs if e[0] == 'stop']) + 1
                self.execs.append(('stop', index, self.test.now - START, args))
                code, text = self.stop_result(index)
            else:
                index = len([e for e in self.execs if e[0] == 'stop'])
                attempt = self.cont_attempts[index] = self.cont_attempts.get(index, 0) + 1
                self.execs.append(('cont' if script == consumer_repeat.CONT_SCRIPT else 'cont_any', index, self.test.now - START, args))
                code = self.cont_codes(index, attempt)
                text = f'{self.pod_clock() + self.skew.get(index, 0.0):.9f}\n' if code == 0 else ''
            Path(output).write_text(text)
            return code
        return super().__call__(instance, args, seconds, output, maximum)


class C04PauseTests(unittest.TestCase):
    """The C04 phase C1 pauses (plan c04-redesign 3.7, requirements W1 to W4, W7, W9 and P1): one repeat runs on a fake clock."""
    main, name, apply, wait = (ConsumerRepeatTests.main, ConsumerRepeatTests.name, ConsumerRepeatTests.apply, ConsumerRepeatTests.wait)
    utc, state = C18StopTests.utc, C04InstanceTests.state
    START_LINE_AT = 100.0

    def setUp(self):
        ConsumerRepeatTests.setUp(self)
        state = json.loads((self.private / 'phase.json').read_text())
        state.update(scenario='C04', phase='C1')
        (self.private / 'phase.json').write_text(json.dumps(state))
        self.fake = PauseFake(self)
        self.subject = phase.job_name(self.run_id, 'C1', 'consumer-subject', 1)
        self.start_line = phase.job_name(self.run_id, 'C1', 'start-line', 1)
        self.loadgen = phase.job_name(self.run_id, 'C1', 'loadgen', 1)
        self.thread_done = threading.Event()
        self.s5_saw_thread = None
        self.fake.hooks.append(self.hook)

    def hook(self, args):
        if args[:3] == ['bash', LIFECYCLE, 'wait-job']:
            if args[3] == self.start_line:
                self.now = START + self.START_LINE_AT
            elif args[3] == self.loadgen:
                self.s5_saw_thread = self.thread_done.wait(5)  # S5 runs while the pause thread works; later steps start only after both
                self.now += 300

    def wait_until(self, instance, target):
        self.now = max(self.now, START + (target - ORIGIN).total_seconds())

    def run_repeats(self):
        original = consumer_repeat.ConsumerRepeats.pause_run

        def run(instance, pause):
            try:
                original(instance, pause)
            finally:
                self.thread_done.set()

        stack = contextlib.ExitStack()
        stack.enter_context(patch.object(phase.Phase, 'run', autospec=True, side_effect=self.fake))
        stack.enter_context(patch.object(phase.Phase, 'sleep', side_effect=lambda seconds: setattr(self, 'now', self.now + seconds)))
        stack.enter_context(patch.object(time, 'monotonic', side_effect=lambda: self.now))
        stack.enter_context(patch.object(consumer_repeat, 'SLOTS', (1,)))
        stack.enter_context(patch.object(consumer_repeat, 'utc', side_effect=self.utc))
        stack.enter_context(patch.object(consumer_repeat.ConsumerRepeats, 'wait_until', autospec=True, side_effect=self.wait_until))
        stack.enter_context(patch.object(consumer_repeat.ConsumerRepeats, 'pause_run', autospec=True, side_effect=run))
        stack.enter_context(patch.object(phase.Phase, 'consumer_repeats', lambda instance: consumer_repeat.ConsumerRepeats(instance, phase.strict_json)))
        with stack, contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return phase.main(['run-repeats'])

    def records(self):
        return {record['mode']: record for record in self.state()['modes'] if record['repeat'] == 1}

    def evidence(self):
        return json.loads((self.artifacts / self.subject / 'pause.json').read_text())

    def assert_verify_not_attempted(self):
        verify = self.records()['verify']
        self.assertEqual(('not_attempted', 'consumer_pause_failed'), (verify['outcome'], verify.get('reason')))

    # W1
    def test_c04_c1_runs_two_pauses_in_order(self):
        self.assertEqual(0, self.run_repeats())
        self.assertTrue(self.s5_saw_thread)
        self.assertEqual([('stop', 1, 160.0), ('cont', 1, 175.0), ('stop', 2, 250.0), ('cont', 2, 265.0)], [e[:3] for e in self.fake.execs])
        for kind, index, at, args in self.fake.execs:
            self.assertEqual(['kubectl', 'exec', '-n', 'parchwell', PAUSE_POD, '-c', 'enrichment-consumer', '--request-timeout=30s', '--', 'bash', '-c'],
                             args[:11])  # the script is args[11]
        for call in self.fake.calls:
            if call[0][:2] == ('kubectl', 'exec'):
                self.assertEqual(60, call[1])
        self.assertEqual(['_', '4242'], self.fake.execs[1][3][12:])
        self.assertEqual(consumer_repeat.CONT_SCRIPT, self.fake.execs[1][3][11])

    # W2
    def test_c04_c1_pause_complete_writes_evidence(self):
        self.assertEqual(0, self.run_repeats())
        document = self.evidence()
        self.assertEqual({'dialect', 'pod', 'pod_uid', 'start_line_returned_at', 'pauses', 'outcome'}, set(document))
        self.assertEqual(('c04_pause', PAUSE_POD, 'uid-subject', 'complete'), (document['dialect'], document['pod'], document['pod_uid'], document['outcome']))
        self.assertEqual('2026-11-28T10:01:40.000Z', document['start_line_returned_at'])
        self.assertEqual(2, len(document['pauses']))
        first = document['pauses'][0]
        self.assertEqual({'index', 'scheduled_at', 'stop_sent_at', 'stop_exit_code', 'pid', 'stop_pod_time', 'stop_length_seconds', 'cont_attempts'}, set(first))
        self.assertEqual((1, '2026-11-28T10:02:40.000Z', '2026-11-28T10:02:40.000Z', 0, 4242, 5160.0, 15.0),
                         (first['index'], first['scheduled_at'], first['stop_sent_at'], first['stop_exit_code'], first['pid'], first['stop_pod_time'],
                          first['stop_length_seconds']))
        self.assertEqual([{'sent_at': '2026-11-28T10:02:55.000Z', 'exit_code': 0, 'pod_time': 5175.0}], first['cont_attempts'])
        self.assertEqual(set(document['pauses'][0]), set(document['pauses'][1]))
        verify = self.records()['verify']
        self.assertNotEqual('consumer_pause_failed', verify.get('reason'))

    # W3, case 1: a STOP that exits non-zero. The CONT still runs, with no PID.
    def test_c04_c1_pause_failed_skips_verify_when_stop_fails(self):
        self.fake.stop_result = lambda index: (1, '')
        self.assertEqual(1, self.run_repeats())
        document = self.evidence()
        self.assertEqual('pause_failed', document['outcome'])
        self.assertEqual(['stop', 'cont_any'], [e[0] for e in self.fake.execs])
        self.assertEqual(consumer_repeat.CONT_ANY_SCRIPT, self.fake.execs[1][3][11])
        self.assertEqual(1, document['pauses'][0]['stop_exit_code'])
        self.assertIsNone(document['pauses'][1]['stop_sent_at'])
        self.assert_verify_not_attempted()

    # W3, case 2: no CONT exits 0 in three attempts, 5 s apart.
    def test_c04_c1_pause_failed_skips_verify_when_cont_fails(self):
        self.fake.cont_codes = lambda index, attempt: 1
        self.assertEqual(1, self.run_repeats())
        document = self.evidence()
        self.assertEqual('pause_failed', document['outcome'])
        self.assertEqual([('stop', 160.0), ('cont', 175.0), ('cont', 180.0), ('cont', 185.0)], [(e[0], e[2]) for e in self.fake.execs])
        self.assertEqual([1, 1, 1], [attempt['exit_code'] for attempt in document['pauses'][0]['cont_attempts']])
        self.assertIsNone(document['pauses'][1]['stop_sent_at'])
        self.assert_verify_not_attempted()

    # W3, case 3 (and P0): two Running pods. No exec is sent; the start line, the load generator and the members still run.
    def test_c04_c1_pause_failed_skips_verify_when_two_pods_run(self):
        self.fake.pods = lambda: [{'metadata': {'name': f'pod-{n}', 'uid': f'uid-{n}'}, 'spec': {}, 'status': {'phase': 'Running'}} for n in (1, 2)]
        self.assertEqual(1, self.run_repeats())
        self.assertEqual([], self.fake.execs)
        self.assertEqual([], [call for call in self.fake.calls if call[0][:2] == ('kubectl', 'exec')])
        document = self.evidence()
        self.assertEqual(('pause_failed', None, None, None), (document['outcome'], document['pod'], document['pod_uid'], document['start_line_returned_at']))
        self.assertTrue(all(value is None for entry in document['pauses'] for key, value in entry.items() if key not in ('index', 'cont_attempts')))
        records = self.records()
        self.assertEqual('complete', records['start-line']['outcome'])
        self.assertEqual('complete', records['loadgen']['outcome'])
        self.assert_verify_not_attempted()

    # W4
    def test_c04_c1_no_pause_without_start_line(self):
        self.fake.responses[('bash', LIFECYCLE, 'wait-job', self.start_line, '150')] = (1, '')
        self.run_repeats()
        self.assertEqual([], self.fake.execs)
        document = self.evidence()
        self.assertEqual('not_run', document['outcome'])
        self.assertTrue(all(value is None for entry in document['pauses'] for key, value in entry.items() if key not in ('index', 'cont_attempts')))
        self.assertEqual([[], []], [entry['cont_attempts'] for entry in document['pauses']])
        self.assertIsNone(document['start_line_returned_at'])
        self.assertNotEqual('consumer_pause_failed', self.records()['verify'].get('reason'))

    # W9: the stop length is the first successful CONT's pod time minus the STOP's pod time; 10.0 and 20.0 count.
    def test_c04_c1_stop_length_bounds(self):
        for length, outcome in ((9.9, 'pause_failed'), (10.0, 'complete'), (20.0, 'complete'), (20.1, 'pause_failed')):
            with self.subTest(length=length):
                self.setUp()
                self.fake.skew = {1: length - 15.0}  # the fake CONT runs 15 s after the STOP; its printed time is moved by the difference
                self.run_repeats()
                document = self.evidence()
                self.assertEqual(outcome, document['outcome'])
                self.assertEqual(length, document['pauses'][0]['stop_length_seconds'])
                if outcome == 'pause_failed':
                    self.assertIsNone(document['pauses'][1]['scheduled_at'])  # the later pause does not run
                    self.assertEqual(1, len([e for e in self.fake.execs if e[0] == 'stop']))
                    self.assert_verify_not_attempted()

    def test_c04_c1_missing_pod_time_is_a_failed_pause(self):
        self.fake.stop_result = lambda index: (0, '4242\n')
        self.assertEqual(1, self.run_repeats())
        document = self.evidence()
        self.assertEqual('pause_failed', document['outcome'])
        self.assertIsNone(document['pauses'][0]['stop_length_seconds'])
        self.assert_verify_not_attempted()

    # A retried CONT is judged by the same list: its stop length is above 20 s.
    def test_c04_c1_a_retried_cont_is_judged_by_the_stop_length(self):
        self.fake.cont_codes = lambda index, attempt: 1 if attempt == 1 else 0
        self.run_repeats()
        document = self.evidence()
        self.assertEqual([1, 0], [attempt['exit_code'] for attempt in document['pauses'][0]['cont_attempts']])
        self.assertEqual(20.0, document['pauses'][0]['stop_length_seconds'])  # 15 s + 5 s retry delay: the bound counts
        self.assertEqual('complete', document['outcome'])
        self.setUp()
        self.fake.cont_codes = lambda index, attempt: 1 if attempt < 3 else 0
        self.run_repeats()
        document = self.evidence()
        self.assertEqual(25.0, document['pauses'][0]['stop_length_seconds'])
        self.assertEqual('pause_failed', document['outcome'])

    # W7
    def test_c04_c1_worst_case_includes_pause_thread(self):
        worst = consumer_repeat.worst_case_seconds('C04', phase='C1')
        self.assertEqual(consumer_repeat.worst_case_seconds('C01'), worst)  # the pause thread ends before the load generator's worst case
        self.assertLessEqual(worst, consumer_repeat.budget('C04', 'C1')[1])
        self.assertEqual(9151, consumer_repeat.worst_case_seconds('C04'))
        self.assertEqual(consumer_repeat.worst_case_seconds('C04'), consumer_repeat.worst_case_seconds('C04', 'C0'))
        with patch.object(consumer_repeat, 'PAUSE_EXEC_SECONDS', 600):  # a long exec bound makes the thread the later of the two
            start_line_returns = 120 + 60 + 120 + 60 + consumer_repeat.READINESS_CAP_SECONDS + 120 + 60 + 150 + 90 + 210
            thread = 0
            for delay in (60, 150):
                thread = max(thread, delay) + 600 + 3 * 600 + 2 * 5
            loadgen_ends = start_line_returns + 120 + 60 + 1140 + 90 + 210
            self.assertGreater(start_line_returns + thread, loadgen_ends)
            c01 = consumer_repeat.worst_case_seconds('C01')
            self.assertEqual(c01 + start_line_returns + thread - loadgen_ends, consumer_repeat.worst_case_seconds('C04', phase='C1'))

    # P1
    def test_c04_pause_constants_match_scenario(self):
        import yaml
        document = yaml.safe_load((REPO / 'scenarios/C04/scenario.yaml').read_text())
        pause = document['consumer_processing']['configurations']['C1']['pause']
        self.assertEqual(tuple(value // 1000 for value in pause['after_start_line_ms']), consumer_repeat.PAUSE_AFTER_START_LINE_SECONDS)
        self.assertEqual(pause['duration_ms'] // 1000, consumer_repeat.PAUSE_SECONDS)
        self.assertEqual((60, 150, 15), (*consumer_repeat.PAUSE_AFTER_START_LINE_SECONDS, consumer_repeat.PAUSE_SECONDS))


class OverlapFake(StopFake):
    """The stop fake plus the C07 overlap commands: the read of the first instance's pod, which a test scripts, and the overlap apply."""
    def __init__(self, test):
        super().__init__(test)
        self.overlap_pods = lambda job: {'items': [stop_pod('pod-' + job)]}
        self.overlap_read_code = 0
        self.read_done = threading.Event()
        self.apply_done = threading.Event()

    def __call__(self, instance, args, seconds, output=None, maximum=4 * 1024 * 1024):
        args = list(map(str, args))
        if args[:3] == ['kubectl', 'get', 'pods'] and output is not None and Path(output).name.endswith('-overlap-pods.json'):
            self.calls.append((tuple(args), seconds, self.test.now))
            Path(output).write_text(json.dumps(self.overlap_pods(args[6].removeprefix('job-name='))))
            self.read_done.set()
            return self.overlap_read_code
        code = super().__call__(instance, args, seconds, output, maximum)
        if args[:3] == ['kubectl', 'apply', '-f'] and args[3].endswith('-consumer-overlap.yaml'):
            self.apply_done.set()
        return code


class C07OverlapTests(unittest.TestCase):
    """The overlap step of a C07 repeat (plan c07-run 3C.2 O0 to O6, tests T3-2 and T3-3). One repeat runs on a fake clock and a fake watch."""
    main, name, apply, wait = (ConsumerRepeatTests.main, ConsumerRepeatTests.name, ConsumerRepeatTests.apply, ConsumerRepeatTests.wait)
    hook, utc, start_watch, start_log = C18StopTests.hook, C18StopTests.utc, C18StopTests.start_watch, C18StopTests.start_log
    run_repeats, records, calls_of, terminated_script = (C18StopTests.run_repeats, C18StopTests.records, C18StopTests.calls_of,
                                                          C18StopTests.terminated_script)
    SCENARIO = 'C07'

    def setUp(self):
        ConsumerRepeatTests.setUp(self)
        state = json.loads((self.private / 'phase.json').read_text())
        state['scenario'] = self.SCENARIO
        (self.private / 'phase.json').write_text(json.dumps(state))
        self.fake = OverlapFake(self)
        self.subject = self.name('consumer-subject', 1)
        self.overlap = self.name('consumer-overlap', 1)
        self.watch_script = self.terminated_script(received=281.0)  # the delete is issued 180 s after the start line, at 280 s
        self.watches = []
        self.logs = []
        self.start_line_at = 100.0
        self.fake.hooks.append(self.hook)
        self.s5_saw_delete = None
        self.witness_wait_seconds = 0
        self.targets = []
        self.expect_apply = True
        self.fake.pods = lambda job: {'items': [stop_pod('pod-' + job)]}

    def wait_until(self, instance, target):
        """The overlap thread's target is reached at once. The stop thread's waits for the overlap thread's read and apply, so the order is fixed."""
        seconds = (target - ORIGIN).total_seconds()
        self.targets.append(seconds)
        if seconds == self.start_line_at + consumer_repeat.STOP_AFTER_START_LINE_SECONDS['C07']:
            self.fake.read_done.wait(5)
            if self.expect_apply:
                self.fake.apply_done.wait(5)
        self.now = max(self.now, START + seconds)

    def evidence(self, job=None):
        return json.loads((self.artifacts / (job or self.subject) / 'overlap-start.json').read_text())

    def overlap_apply(self):
        return ('kubectl', 'apply', '-f', str(self.private / f'rendered-{self.overlap}.yaml'), '--request-timeout=30s')

    def verify_runtime(self):
        return json.loads((self.private / f'values-{self.name("verify", 1)}.json').read_text())['runtime']

    def test_overlap_applied_between_start_line_and_stop(self):
        self.assertEqual(0, self.run_repeats())
        calls = [call[0] for call in self.fake.calls]
        self.assertEqual([self.start_line_at + 60, self.start_line_at + 180], sorted(self.targets))  # one anchor, two thresholds (O2)
        renders = [i for i, args in enumerate(calls) if args[0] == 'helm' and json.loads(Path(args[-1]).read_text())['runtime']['mode'] == 'consumer-overlap']
        start_line = calls.index(self.apply('start-line', 1))
        self.assertEqual(1, len(renders))
        self.assertTrue(renders[0] < start_line)  # O1: rendered before the start line, so no render runs on the overlap thread
        apply_at = calls.index(self.overlap_apply())
        self.assertEqual(1, calls.count(self.overlap_apply()))
        self.assertTrue(start_line < apply_at < calls.index(('kubectl', 'delete', 'pod', 'pod-' + self.subject, '-n', 'parchwell', '--wait=false', '--request-timeout=30s')))
        read = next(call for call in self.fake.calls if call[0][:3] == ('kubectl', 'get', 'pods') and call[0][6] == f'job-name={self.subject}'
                    and call_is_overlap_listing(call))
        self.assertEqual(('kubectl', 'get', 'pods', '-n', 'parchwell', '-l', f'job-name={self.subject}', '-o', 'json', '--request-timeout=30s'), read[0][:10])
        self.assertEqual(30, read[1])
        evidence = self.evidence()
        self.assertEqual(consumer_repeat.OVERLAP_KEYS, set(evidence))
        self.assertEqual(('c07_overlap_start', 1, 'pod-' + self.subject, STOP_SUBJECT_UID, self.overlap, True, True, 0, 0),
                         (evidence['dialect'], evidence['schema_version'], evidence['first_pod'], evidence['first_pod_uid'], evidence['overlap_job'],
                          evidence['first_running'], evidence['confirmed'], evidence['read_exit_code'], evidence['apply_exit_code']))
        self.assertEqual(('2026-11-28T10:01:40.0000000Z', '2026-11-28T10:02:40.0000000Z'), (evidence['start_line_returned_at'], evidence['scheduled_at']))
        self.assertTrue(evidence['read_started_at'].endswith('0Z') and evidence['apply_started_at'].endswith('0Z'))
        runtime = self.verify_runtime()
        self.assertEqual(('true', evidence['apply_started_at']), (runtime['consumer_overlap_confirmed'], runtime['consumer_overlap_started_utc']))

    def test_overlap_records_wait_collect_and_delete(self):
        self.assertEqual(0, self.run_repeats())
        modes = [record['mode'] for record in self.records().values()]
        self.assertEqual(['consumer-subject', 'consumer-witness', 'consumer-readiness', 'start-line', 'loadgen', 'consumer-overlap', 'verify'], modes)
        record = self.records()['consumer-overlap']
        self.assertEqual((self.overlap, 'complete', 0, 0, 0, 0, 0), (record['job'], record['outcome'], record['apply'], record['wait'], record['collect'],
                                                                   record['delete'], record['confirm']))
        calls = [call[0] for call in self.fake.calls]
        waits = [args for args in calls if args[:3] == ('bash', 'infra/scripts/lifecycle/lifecycle.sh', 'wait-job') and args[3] == self.overlap]
        self.assertEqual(1, len(waits))
        collect = ('bash', 'infra/scripts/lifecycle/lifecycle.sh', 'collect-job', self.overlap)  # under its own Job name: no destination argument
        self.assertEqual(1, calls.count(collect))
        delete = ('kubectl', 'delete', 'job', self.overlap, '-n', 'parchwell', '--ignore-not-found', '--cascade=foreground', '--wait=true',
                  '--timeout=90s', '--request-timeout=30s')
        self.assertEqual(1, calls.count(delete))
        subject_wait = next(i for i, args in enumerate(calls) if args[:3] == ('bash', 'infra/scripts/lifecycle/lifecycle.sh', 'wait-job') and args[3] == self.subject)
        witness_wait = next(i for i, args in enumerate(calls) if args[:3] == ('bash', 'infra/scripts/lifecycle/lifecycle.sh', 'wait-job')
                            and args[3] == self.name('consumer-witness', 1))
        self.assertTrue(subject_wait < calls.index(waits[0]) < calls.index(delete) < witness_wait)  # S6, S6o, S7

    def test_first_instance_not_running_applies_nothing(self):
        for label, pods, code in (
                ('deletion timestamp', lambda job: {'items': [stop_pod('pod-' + job, deletion='2026-11-28T10:01:50Z')]}, 0),
                ('pending', lambda job: {'items': [stop_pod('pod-' + job, phase_name='Pending')]}, 0),
                ('terminated container', lambda job: {'items': [stop_pod('pod-' + job, terminated=(1, '2026-11-28T10:01:50Z'))]}, 0),
                ('other uid', lambda job: {'items': [stop_pod('pod-' + job, uid='uid-other')]}, 0),
                ('two pods', lambda job: {'items': [stop_pod('pod-a'), stop_pod('pod-b')]}, 0),
                ('no pods', lambda job: {'items': []}, 0),
                ('read failed', lambda job: {'items': [stop_pod('pod-' + job)]}, 1)):
            with self.subTest(label):
                self.setUp()
                self.expect_apply = False
                self.fake.overlap_pods, self.fake.overlap_read_code = pods, code
                self.run_repeats()
                self.assertEqual(0, self.calls_of('kubectl', 'apply', '-f', str(self.private / f'rendered-{self.overlap}.yaml')).__len__())
                evidence = self.evidence()
                self.assertEqual(consumer_repeat.OVERLAP_KEYS, set(evidence))
                self.assertEqual((False, None, None, False, code), (evidence['first_running'], evidence['apply_started_at'], evidence['apply_exit_code'],
                                                                    evidence['confirmed'], evidence['read_exit_code']))
                runtime = self.verify_runtime()
                self.assertEqual(('false', evidence['scheduled_at']), (runtime['consumer_overlap_confirmed'], runtime['consumer_overlap_started_utc']))
                record = self.records()['consumer-overlap']
                self.assertEqual(('not_attempted', 'consumer_overlap_not_applied'), (record['outcome'], record['reason']))
                self.assertEqual('complete', self.records()['verify']['outcome'])  # the verifier judges the unconfirmed overlap

    def test_safety_stop_refuses_the_overlap_and_is_the_recorded_reason(self):
        for unreadable in (False, True):
            with self.subTest(unreadable=unreadable):
                self.setUp()
                self.expect_apply = False
                with patch.object(consumer_repeat.ConsumerRepeats, 'safety_stop_from_thread', return_value=(True, unreadable)):
                    self.run_repeats()
                self.assertEqual([], self.calls_of('kubectl', 'apply', '-f', str(self.private / f'rendered-{self.overlap}.yaml')))
                record = self.records()['consumer-overlap']
                self.assertEqual(('not_attempted', 'safety_stop'), (record['outcome'], record['reason']))
                self.assertEqual(unreadable, json.loads((self.artifacts / 'phase-status.json').read_text()).get('safety_stop', False))
                self.assertFalse(self.evidence()['confirmed'])

    def test_start_line_not_complete_applies_nothing(self):
        self.expect_apply = False
        self.fake.responses[self.wait('start-line', 1, 150)] = (1, '')
        self.run_repeats()
        self.assertEqual([], self.calls_of('kubectl', 'apply', '-f', str(self.private / f'rendered-{self.overlap}.yaml')))
        evidence = self.evidence()
        self.assertEqual((False, False, None, None), (evidence['confirmed'], evidence['first_running'], evidence['read_started_at'], evidence['apply_started_at']))

    def test_overlap_apply_failed_is_deleted_and_confirmed(self):
        self.fake.responses[self.overlap_apply()] = (1, '')
        self.run_repeats()
        evidence = self.evidence()
        self.assertEqual((True, 1, False), (evidence['first_running'], evidence['apply_exit_code'], evidence['confirmed']))
        record = self.records()['consumer-overlap']
        self.assertEqual(('apply_failed', 'consumer_overlap_apply_failed', None), (record['outcome'], record['reason'], record['wait']))
        calls = [call[0] for call in self.fake.calls]
        self.assertIn(('kubectl', 'delete', 'job', self.overlap, '-n', 'parchwell', '--ignore-not-found', '--cascade=foreground', '--wait=true',
                       '--timeout=90s', '--request-timeout=30s'), calls)
        self.assertFalse(json.loads((self.artifacts / 'phase-status.json').read_text()).get('safety_stop', False))

    def test_overlap_delete_not_confirmed_sets_the_safety_stop(self):
        self.fake.responses[('kubectl', 'delete', 'job', self.overlap, '-n', 'parchwell', '--ignore-not-found', '--cascade=foreground', '--wait=true',
                             '--timeout=90s', '--request-timeout=30s')] = (1, '')
        self.run_repeats()
        self.assertTrue(json.loads((self.artifacts / 'phase-status.json').read_text()).get('safety_stop', False))

    def test_overlap_render_failure_skips_the_repeat_before_the_start_line(self):
        self.fake.responses[('helm', 'template', 'parchwell', 'charts/parchwell', '--values', str(self.private / f'values-{self.overlap}.json'))] = (1, '')
        self.assertEqual(1, self.run_repeats())
        records = self.records()
        for mode in ('start-line', 'loadgen', 'consumer-overlap', 'verify'):
            self.assertEqual(('not_attempted', 'consumer_overlap_render_failed'), (records[mode]['outcome'], records[mode]['reason']), mode)
        self.assertEqual([], self.calls_of('kubectl', 'apply', '-f', str(self.private / f'rendered-{self.name("start-line", 1)}.yaml'), '--request-timeout=30s'))
        self.assertEqual([], self.calls_of('kubectl', 'delete', 'pod'))
        self.assertTrue(all(stream.stopped for stream in self.watches + self.logs))

    def test_skipped_repeat_appends_the_overlap_record(self):
        self.fake.layout = lambda poll: {PODS[0]: [event(list(range(16)))]}  # readiness is never observed
        self.assertEqual(1, self.run_repeats())
        modes = [record['mode'] for record in self.records().values()]
        self.assertEqual(['consumer-subject', 'consumer-witness', 'consumer-readiness', 'start-line', 'loadgen', 'consumer-overlap', 'verify'], modes)

    def test_pod_unavailable_runs_no_overlap_read(self):
        self.fake.pods = lambda job: {'items': []}
        self.assertEqual(1, self.run_repeats())
        self.assertFalse(self.fake.read_done.is_set())
        self.assertEqual('consumer_stop_pod_unavailable', self.records()['consumer-overlap']['reason'])

    def test_worst_case_and_budget(self):
        worst = consumer_repeat.worst_case_seconds('C07')
        self.assertEqual(5668, worst)  # C18's 5097 s plus the overlap render (120 s) and the overlap Job's wait margin, collection and delete and confirm (451 s)
        self.assertEqual(5097 + consumer_repeat.RENDER_SECONDS + 90 + consumer_repeat.COLLECT_SECONDS + consumer_repeat.DELETE_CONFIRM_SECONDS + 1, worst)
        self.assertLessEqual(worst, consumer_repeat.budget('C07')[1])
        self.assertEqual((11800, 6600), consumer_repeat.budget('C07'))
        self.assertEqual((11800, 6600), consumer_repeat.budget('C07', 'C1'))
        for name in ('C01', 'C18', 'C02'):
            self.assertEqual((7200, 5100), consumer_repeat.budget(name))
        self.assertEqual(11800, consumer_repeat.C07_REPEAT_RESERVE_SECONDS + 4 * 1300)

    def test_constants_equal_the_scenario_definition(self):
        import yaml
        document = yaml.safe_load((REPO / 'scenarios/C07/scenario.yaml').read_text())
        for configuration in ('C0', 'C1'):
            processing = document['consumer_processing']['configurations'][configuration]
            self.assertEqual(consumer_repeat.STOP_AFTER_START_LINE_SECONDS['C07'], processing['stop']['after_start_line_ms'] // 1000)
            self.assertEqual(consumer_repeat.OVERLAP_AFTER_START_LINE_SECONDS, processing['overlap']['after_start_line_ms'] // 1000)
        self.assertEqual((180, 60), (consumer_repeat.STOP_AFTER_START_LINE_SECONDS['C07'], consumer_repeat.OVERLAP_AFTER_START_LINE_SECONDS))
        for name in ('C18', 'C06', 'C02'):
            self.assertEqual(60, consumer_repeat.STOP_AFTER_START_LINE_SECONDS[name])
        self.assertEqual(('C07', 'C14'), consumer_repeat.OVERLAP_SCENARIOS)
        for name in ('SUCCESSOR_SCENARIOS', 'INSTANCE_SCENARIOS', 'PAUSE_SCENARIOS'):
            self.assertNotIn('C07', getattr(consumer_repeat, name))


class C07ReadinessTests(unittest.TestCase):
    """Plan c07-run 3C.2 O7 and test T3-4: a C07 phase C1 holding is the replay of every partition_event row; every other rule is unchanged."""
    main, sleep, mocked = ConsumerRepeatTests.main, ConsumerRepeatTests.sleep, ConsumerRepeatTests.mocked

    def setUp(self):
        ConsumerRepeatTests.setUp(self)

    def check(self, scenario, phase_name, layout):
        state = json.loads((self.private / 'phase.json').read_text())
        state['scenario'], state['phase'] = scenario, phase_name
        (self.private / 'phase.json').write_text(json.dumps(state))
        self.fake.layout = lambda number: layout
        with self.mocked():
            return phase.Phase().consumer_repeats().poll(f'{self.run_id}/{phase_name}/r1/consumer/', 'poll-test')

    def layout(self):
        return {PODS[0]: [event(list(range(16))), event(list(range(8, 16)), 'revoked'), event([])],
                PODS[1]: [event(list(range(16, 32))), event(list(range(8, 16)))]}

    def test_incremental_rows_are_ready_in_c07_c1(self):
        self.assertEqual('ready', self.check('C07', 'C1', self.layout()))

    def test_the_same_rows_give_coverage_in_c07_c0(self):
        self.assertEqual('coverage', self.check('C07', 'C0', self.layout()))

    def test_c04_c1_keeps_its_rule(self):
        self.assertEqual('coverage', self.check('C04', 'C1', self.layout()))

    def test_lost_removes_and_a_double_hold_overlaps(self):
        lost = {PODS[0]: [event(list(range(16))), event(list(range(8, 16)), 'lost'), event([])], PODS[1]: [event(list(range(16, 32))), event(list(range(8, 16)))]}
        self.assertEqual('ready', self.check('C07', 'C1', lost))
        double = {PODS[0]: [event(list(range(16))), event([])], PODS[1]: [event(list(range(16, 32))), event(list(range(8, 16)))]}
        self.assertEqual('overlap', self.check('C07', 'C1', double))

    def test_a_last_row_that_is_not_assigned_is_not_ready(self):
        revoked = {PODS[0]: [event(list(range(16))), event([], 'revoked')], PODS[1]: [event(list(range(16, 32)))]}
        self.assertEqual('not_assigned', self.check('C07', 'C1', revoked))



PODS3 = ('pod-a', 'pod-b', 'pod-c')


class C14Fake(Fake):
    """The consumer fake plus the C14 phase C1 commands: the first instance's pod read before the start line and the overlap thread's read."""
    def __init__(self, test):
        super().__init__(test)
        self.pods = lambda job: {'items': [stop_pod('pod-' + job)]}
        self.overlap_pods = lambda job: {'items': [stop_pod('pod-' + job)]}
        self.read_code = 0

    def __call__(self, instance, args, seconds, output=None, maximum=4 * 1024 * 1024):
        args = list(map(str, args))
        if args[:3] == ['kubectl', 'get', 'pods'] and output is not None and Path(output).name.endswith('-first-pods.json'):
            self.calls.append((tuple(args), seconds, self.test.now))
            Path(output).write_text(json.dumps(self.pods(args[6].removeprefix('job-name='))))
            return 0
        if args[:3] == ['kubectl', 'get', 'pods'] and output is not None and Path(output).name.endswith('-overlap-pods.json'):
            self.calls.append((tuple(args), seconds, self.test.now))
            Path(output).write_text(json.dumps(self.overlap_pods(args[6].removeprefix('job-name='))))
            return self.read_code
        return super().__call__(instance, args, seconds, output, maximum)


class C14WorkflowTests(unittest.TestCase):
    """Plan c14-run 3C.2 (tests T3-1, T3-3, T3-4, T3-5): the zombie member of phase C0 and the no-stop overlap of phase C1, on a fake clock."""
    main, apply, wait = ConsumerRepeatTests.main, ConsumerRepeatTests.apply, ConsumerRepeatTests.wait
    utc, calls_of = C18StopTests.utc, C18StopTests.calls_of
    PHASE = 'C0'

    def setUp(self):
        ConsumerRepeatTests.setUp(self)
        state = json.loads((self.private / 'phase.json').read_text())
        state['scenario'] = 'C14'
        state['phase'] = self.PHASE
        (self.private / 'phase.json').write_text(json.dumps(state))
        self.fake = C14Fake(self)
        self.start_line_at = 100.0
        self.fake.hooks.append(self.hook)
        self.targets = []
        self.fake.layout = lambda poll: self.three()
        self.watched = []

    def three(self):
        return {PODS3[0]: [event(list(range(11)))], PODS3[1]: [event(list(range(11, 22)))], PODS3[2]: [event(list(range(22, 32)))]}

    def name(self, mode, repeat):
        return phase.job_name(self.run_id, self.PHASE, mode, repeat)

    def hook(self, args):
        if args[:3] == ['bash', 'infra/scripts/lifecycle/lifecycle.sh', 'wait-job'] and args[3] == self.name('start-line', 1):
            self.now = START + self.start_line_at

    def wait_until(self, instance, target):
        seconds = (target - ORIGIN).total_seconds()
        self.targets.append(seconds)
        self.now = max(self.now, START + seconds)

    def forbidden(self, *args, **kwargs):
        self.watched.append(args)
        raise AssertionError('C14 phase C1 starts no watch and no log stream')

    def run_repeats(self):
        stack = contextlib.ExitStack()
        stack.enter_context(patch.object(phase.Phase, 'run', autospec=True, side_effect=self.fake))
        stack.enter_context(patch.object(phase.Phase, 'sleep', side_effect=lambda seconds: setattr(self, 'now', self.now + seconds)))
        stack.enter_context(patch.object(time, 'monotonic', side_effect=lambda: self.now))
        stack.enter_context(patch.object(consumer_repeat, 'SLOTS', (1,)))
        stack.enter_context(patch.object(consumer_repeat, 'utc', side_effect=self.utc))
        stack.enter_context(patch.object(consumer_repeat.ConsumerRepeats, 'wait_until', autospec=True, side_effect=self.wait_until))
        stack.enter_context(patch.object(consumer_repeat.ConsumerRepeats, 'start_watch', autospec=True, side_effect=self.forbidden))
        stack.enter_context(patch.object(consumer_repeat.ConsumerRepeats, 'start_log', autospec=True, side_effect=self.forbidden))
        stack.enter_context(patch.object(phase.Phase, 'consumer_repeats',
                                         lambda instance: consumer_repeat.ConsumerRepeats(instance, phase.strict_json)))
        with stack, contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return phase.main(['run-repeats'])

    def records(self):
        modes = json.loads((self.artifacts / 'phase-status.json').read_text())['modes']
        return {record['mode']: record for record in modes if record['repeat'] == 1}

    def modes(self):
        return [record['mode'] for record in json.loads((self.artifacts / 'phase-status.json').read_text())['modes'] if record['repeat'] == 1]


class C14ZombieTests(C14WorkflowTests):
    def test_c0_applies_subject_witness_zombie_in_order_and_waits_for_all_three(self):
        self.assertEqual(0, self.run_repeats())
        calls = [call[0] for call in self.fake.calls]
        applies = [calls.index(self.apply(mode, 1)) for mode in ('consumer-subject', 'consumer-witness', 'consumer-zombie')]
        self.assertEqual(sorted(applies), applies)
        self.assertEqual(['consumer-subject', 'consumer-witness', 'consumer-zombie', 'consumer-readiness', 'start-line', 'loadgen', 'verify'], self.modes())
        zombie = self.name('consumer-zombie', 1)
        self.assertEqual('ready', self.records()['consumer-readiness']['last_condition'])
        self.assertEqual(1, calls.count(('bash', 'infra/scripts/lifecycle/lifecycle.sh', 'collect-job', zombie)))
        self.assertEqual(1, sum(1 for args in calls if args[:3] == ('bash', 'infra/scripts/lifecycle/lifecycle.sh', 'wait-job') and args[3] == zombie))
        for mode in ('consumer-subject', 'consumer-witness', 'consumer-zombie'):  # R3-1: all three are waited for, collected and deleted
            job = self.name(mode, 1)
            self.assertEqual(1, sum(1 for args in calls if args[:4] == ('kubectl', 'delete', 'job', job)), mode)
            self.assertLess(calls.index(('bash', 'infra/scripts/lifecycle/lifecycle.sh', 'collect-job', job)),
                            next(i for i, args in enumerate(calls) if args[:4] == ('kubectl', 'delete', 'job', job)), mode)
        self.assertEqual((0, 0, 0), tuple(self.records()['consumer-zombie'][step] for step in ('apply', 'wait', 'collect')))
        self.assertEqual('complete', self.records()['consumer-zombie']['outcome'])

    def scripted(self, rules):
        """Responses by prefix of the command: rules is a list of (argv prefix, (exit code, output))."""
        class Rules(dict):
            def get(inner, key, default=None):
                return next((value for prefix, value in rules if tuple(key[:len(prefix)]) == prefix), default)
        self.fake.responses = Rules()

    def deletes(self, calls):
        return {mode: sum(1 for args in calls if args[:4] == ('kubectl', 'delete', 'job', self.name(mode, 1)))
                for mode in ('consumer-subject', 'consumer-witness', 'consumer-zombie')}

    def test_an_unknown_end_is_deleted_once_and_the_later_members_are_still_deleted(self):
        for unknown in ('consumer-subject', 'consumer-witness'):
            with self.subTest(unknown):
                self.setUp()
                self.scripted([(('bash', 'infra/scripts/lifecycle/lifecycle.sh', 'wait-job', self.name(unknown, 1)), (124, ''))])
                self.run_repeats()
                self.assertEqual({'consumer-subject': 1, 'consumer-witness': 1, 'consumer-zombie': 1}, self.deletes([call[0] for call in self.fake.calls]))

    def test_a_safety_stop_leaves_the_later_members_untouched(self):
        self.scripted([(('kubectl', 'delete', 'job', self.name('consumer-subject', 1)), (1, ''))])
        self.run_repeats()
        self.assertEqual({'consumer-subject': 1, 'consumer-witness': 0, 'consumer-zombie': 0}, self.deletes([call[0] for call in self.fake.calls]))
        records = self.records()
        for mode in ('consumer-witness', 'consumer-zombie'):
            self.assertEqual(('safety_stop', None, None), (records[mode]['reason'], records[mode]['wait'], records[mode]['collect']))

    def test_readiness_is_n_way(self):
        for label, layout, expected in (
                ('three disjoint sets', self.three(), 'ready'),
                ('overlap', {PODS3[0]: [event(list(range(11)))], PODS3[1]: [event(list(range(11, 22)))], PODS3[2]: [event(list(range(21, 32)))]}, 'overlap'),
                ('coverage', {PODS3[0]: [event(list(range(11)))], PODS3[1]: [event(list(range(11, 22)))], PODS3[2]: [event(list(range(22, 31)))]}, 'coverage'),
                ('two registrations', {PODS3[0]: [event(list(range(16)))], PODS3[1]: [event(list(range(16, 32)))]}, 'member_count'),
                ('not assigned', {PODS3[0]: [event(list(range(11)))], PODS3[1]: [event(list(range(11, 22)))], PODS3[2]: [event([], 'revoked')]}, 'not_assigned')):
            with self.subTest(label), self.mocked():
                self.fake.layout = lambda poll, layout=layout: layout
                self.assertEqual(expected, phase.Phase().consumer_repeats().poll(f'{self.run_id}/{self.PHASE}/r1/consumer/', 'poll-test'))

    mocked = ConsumerRepeatTests.mocked
    sleep = ConsumerRepeatTests.sleep

    def test_the_other_scenarios_keep_two_members(self):
        for scenario, phase_name in (('C07', 'C0'), ('C01', 'C0'), ('C14', 'C1')):
            with self.subTest(scenario, phase=phase_name), self.mocked():
                state = json.loads((self.private / 'phase.json').read_text())
                state['scenario'], state['phase'] = scenario, phase_name
                (self.private / 'phase.json').write_text(json.dumps(state))
                self.fake.layout = lambda poll: ready_layout()
                self.assertEqual('ready', phase.Phase().consumer_repeats().poll(f'{self.run_id}/{phase_name}/r1/consumer/', 'poll-test'))
                self.assertEqual(consumer_repeat.MEMBERS, phase.Phase().consumer_repeats().repeat_members())

    def test_a_zombie_apply_failure_stops_the_started_members(self):
        self.fake.responses[self.apply('consumer-zombie', 1)] = (1, '')
        self.assertEqual(1, self.run_repeats())
        records = self.records()
        self.assertEqual(('apply_failed', 'not_attempted'), (records['consumer-zombie']['outcome'], records['verify']['outcome']))
        self.assertEqual('consumer_apply_failed', records['verify']['reason'])
        self.assertEqual(['consumer-subject', 'consumer-witness', 'consumer-zombie', 'consumer-readiness', 'start-line', 'loadgen', 'verify'], self.modes())

    def test_a_skipped_repeat_appends_the_zombie_record(self):
        self.fake.layout = lambda poll: {PODS3[0]: [event(list(range(16)))]}  # readiness is never observed
        self.assertEqual(1, self.run_repeats())
        self.assertEqual(['consumer-subject', 'consumer-witness', 'consumer-zombie', 'consumer-readiness', 'start-line', 'loadgen', 'verify'], self.modes())
        self.assertEqual('consumer_assignment_not_observed', self.records()['consumer-zombie']['reason'])

    def test_readiness_anchor_is_the_zombie_apply(self):
        self.fake.layout = lambda poll: {PODS3[0]: [event(list(range(16)))]}
        self.fake.hooks.append(lambda args: setattr(self, 'now', self.now + 200) if args == list(self.apply('consumer-zombie', 1)) else None)
        self.run_repeats()
        record = self.records()['consumer-readiness']
        self.assertEqual('member_count', record['last_condition'])
        # The zombie is applied 200 s after the witness: counted from the zombie's apply the cap allows about 60 polls 5 s apart, from the witness's about 20.
        self.assertGreaterEqual(record['polls'], 55)


class C14OverlapTests(C14WorkflowTests):
    PHASE = 'C1'

    def setUp(self):
        super().setUp()
        self.fake.layout = lambda poll: ready_layout()
        self.subject = self.name('consumer-subject', 1)
        self.overlap = self.name('consumer-overlap', 1)

    def evidence(self):
        return json.loads((self.artifacts / self.subject / 'overlap-start.json').read_text())

    def overlap_apply(self):
        return ('kubectl', 'apply', '-f', str(self.private / f'rendered-{self.overlap}.yaml'), '--request-timeout=30s')

    def test_overlap_runs_with_no_stop(self):
        self.assertEqual(0, self.run_repeats())
        self.assertEqual([], self.watched)
        self.assertEqual([], self.calls_of('kubectl', 'delete', 'pod'))
        self.assertFalse((self.artifacts / self.subject / 'pod-stop.json').exists())
        self.assertEqual([self.start_line_at + 60], self.targets)
        calls = [call[0] for call in self.fake.calls]
        self.assertEqual(1, calls.count(self.overlap_apply()))
        self.assertEqual(['consumer-subject', 'consumer-witness', 'consumer-readiness', 'start-line', 'loadgen', 'consumer-overlap', 'verify'], self.modes())
        evidence = self.evidence()
        self.assertEqual(consumer_repeat.OVERLAP_KEYS, set(evidence))
        self.assertEqual(('c14_overlap_start', 'pod-' + self.subject, STOP_SUBJECT_UID, True, True), (evidence['dialect'], evidence['first_pod'], evidence['first_pod_uid'],
                                                                                                    evidence['first_running'], evidence['confirmed']))
        self.assertEqual(('2026-11-28T10:01:40.0000000Z', '2026-11-28T10:02:40.0000000Z'), (evidence['start_line_returned_at'], evidence['scheduled_at']))
        record = self.records()['consumer-overlap']
        self.assertEqual(('complete', 0, 0, 0), (record['outcome'], record['apply'], record['wait'], record['collect']))
        subject_wait = next(i for i, args in enumerate(calls) if args[:3] == ('bash', 'infra/scripts/lifecycle/lifecycle.sh', 'wait-job') and args[3] == self.subject)
        overlap_wait = next(i for i, args in enumerate(calls) if args[:3] == ('bash', 'infra/scripts/lifecycle/lifecycle.sh', 'wait-job') and args[3] == self.overlap)
        witness_wait = next(i for i, args in enumerate(calls) if args[:3] == ('bash', 'infra/scripts/lifecycle/lifecycle.sh', 'wait-job')
                            and args[3] == self.name('consumer-witness', 1))
        self.assertTrue(subject_wait < overlap_wait < witness_wait)
        runtime = json.loads((self.private / f'values-{self.name("verify", 1)}.json').read_text())['runtime']
        self.assertEqual(('true', evidence['apply_started_at']), (runtime['consumer_overlap_confirmed'], runtime['consumer_overlap_started_utc']))
        self.assertNotIn('consumer_subject_process_end_utc', runtime)

    def test_a_first_instance_that_is_not_running_applies_nothing(self):
        self.fake.overlap_pods = lambda job: {'items': [stop_pod('pod-' + job, phase_name='Pending')]}
        self.run_repeats()
        self.assertEqual([], self.calls_of('kubectl', 'apply', '-f', str(self.private / f'rendered-{self.overlap}.yaml')))
        evidence = self.evidence()
        self.assertEqual((False, False, None), (evidence['first_running'], evidence['confirmed'], evidence['apply_started_at']))
        self.assertEqual('consumer_overlap_not_applied', self.records()['consumer-overlap']['reason'])

    def test_an_unreadable_first_pod_before_the_start_line_applies_nothing(self):
        self.fake.pods = lambda job: {'items': []}
        self.run_repeats()
        evidence = self.evidence()
        self.assertEqual((None, None, False), (evidence['first_pod'], evidence['first_pod_uid'], evidence['confirmed']))
        self.assertEqual([], self.calls_of('kubectl', 'apply', '-f', str(self.private / f'rendered-{self.overlap}.yaml')))

    def test_a_failed_overlap_render_skips_the_repeat_before_the_start_line(self):
        self.fake.responses[('helm', 'template', 'parchwell', 'charts/parchwell', '--values', str(self.private / f'values-{self.overlap}.json'))] = (1, '')
        self.assertEqual(1, self.run_repeats())
        records = self.records()
        for mode in ('start-line', 'loadgen', 'consumer-overlap', 'verify'):
            self.assertEqual(('not_attempted', 'consumer_overlap_render_failed'), (records[mode]['outcome'], records[mode]['reason']), mode)
        self.assertEqual([], self.calls_of('kubectl', 'apply', '-f', str(self.private / f'rendered-{self.name("start-line", 1)}.yaml'), '--request-timeout=30s'))
        self.assertFalse((self.artifacts / self.subject / 'pod-stop.json').exists())
        self.assertEqual([], self.watched)

    def test_a_skipped_repeat_appends_the_overlap_record(self):
        self.fake.layout = lambda poll: {PODS[0]: [event(list(range(16)))]}
        self.assertEqual(1, self.run_repeats())
        self.assertEqual(['consumer-subject', 'consumer-witness', 'consumer-readiness', 'start-line', 'loadgen', 'consumer-overlap', 'verify'], self.modes())


class C14BudgetTests(unittest.TestCase):
    def test_budget_and_worst_case(self):
        self.assertEqual((11800, 6600), consumer_repeat.budget('C14'))
        self.assertEqual((11800, 6600), consumer_repeat.budget('C14', 'C0'))
        self.assertEqual((11800, 6600), consumer_repeat.budget('C14', 'C1'))
        self.assertEqual(11800, consumer_repeat.C14_REPEAT_RESERVE_SECONDS + 4 * 1300)
        # C0: C01's 5042 s plus the zombie's render and apply (180 s) and the zombie Job's wait margin, collection and delete and confirm (451 s), less
        # the 1 s by which the later waits shorten: 5042 + 180 + 451 = 5673. C1: 5643, the pod read, the overlap render and the overlap Job's steps.
        self.assertEqual(5673, consumer_repeat.worst_case_seconds('C14'))
        self.assertEqual(5673, consumer_repeat.worst_case_seconds('C14', 'C0'))
        self.assertEqual(5643, consumer_repeat.worst_case_seconds('C14', 'C1'))
        for phase_name in ('C0', 'C1'):
            self.assertLessEqual(consumer_repeat.worst_case_seconds('C14', phase_name), consumer_repeat.budget('C14', phase_name)[1])
        self.assertEqual({'C07': (11800, 6600)}, {'C07': consumer_repeat.budget('C07')})

    def test_constants(self):
        self.assertEqual(('C14',), consumer_repeat.ZOMBIE_SCENARIOS)
        self.assertEqual(('C1',), consumer_repeat.OVERLAP_PHASES['C14'])
        for name in ('STOP_SCENARIOS', 'SUCCESSOR_SCENARIOS', 'INSTANCE_SCENARIOS', 'PAUSE_SCENARIOS'):
            self.assertNotIn('C14', getattr(consumer_repeat, name))
        self.assertEqual('c14_overlap_start', consumer_repeat.OVERLAP_DIALECTS['C14'])
        self.assertEqual('c07_overlap_start', consumer_repeat.OVERLAP_DIALECTS['C07'])




class K02Tests(unittest.TestCase):
    """Plan k02-run 3C.2 to 3C.4 (tests W2 to W4): the subject CPU limit at render, the eviction rule and the race-free record poll."""
    main, apply, wait = ConsumerRepeatTests.main, ConsumerRepeatTests.apply, ConsumerRepeatTests.wait
    mocked, sleep, run_repeats, records = ConsumerRepeatTests.mocked, ConsumerRepeatTests.sleep, ConsumerRepeatTests.run_repeats, ConsumerRepeatTests.records
    SCENARIO = 'K02'
    PHASE = 'C1'

    def setUp(self):
        ConsumerRepeatTests.setUp(self)
        state = json.loads((self.private / 'phase.json').read_text())
        state['scenario'] = self.SCENARIO
        state['phase'] = self.PHASE
        (self.private / 'phase.json').write_text(json.dumps(state))
        self.renders = []
        self.pods = {}
        real = phase.Phase.render

        def render(instance, mode, repeat, *positional, **keywords):
            self.renders.append((mode, repeat, keywords))
            return real(instance, mode, repeat, *positional, **keywords)
        self.render_patch = patch.object(phase.Phase, 'render', autospec=True, side_effect=render)
        self.render_patch.start()
        self.addCleanup(self.render_patch.stop)
        self.fake.hooks.append(self.collect_hook)

    def name(self, mode, repeat):
        return phase.job_name(self.run_id, self.PHASE, mode, repeat)

    def collect_hook(self, args):
        """collect-job writes <artifacts>/<job>/pods.json; the test chooses its content per member Job."""
        if args[:3] == ['bash', 'infra/scripts/lifecycle/lifecycle.sh', 'collect-job'] and args[3] in self.pods:
            directory = self.artifacts / args[3]
            directory.mkdir(parents=True, exist_ok=True)
            (directory / 'pods.json').write_text(self.pods[args[3]])

    def verify_record(self, repeat=1):
        return next(record for record in self.records(repeat) if record['mode'] == 'verify')

    def test_c1_subject_renders_with_the_limit_and_nothing_else_does(self):
        self.assertEqual(0, self.run_repeats())
        subject = [kw for mode, repeat, kw in self.renders if mode == 'consumer-subject']
        others = [kw for mode, repeat, kw in self.renders if mode != 'consumer-subject']
        self.assertEqual([{'subject_cpu_limit_millicores': 200}] * 5, subject)
        self.assertEqual([{}] * len(others), others)
        self.assertTrue(others)

    def test_c0_subject_and_other_scenarios_render_without_the_keyword(self):
        for scenario, phase_name in (('K02', 'C0'), ('C01', 'C1')):
            with self.subTest(scenario=scenario, phase=phase_name):
                state = json.loads((self.private / 'phase.json').read_text())
                state['scenario'], state['phase'] = scenario, phase_name
                (self.private / 'phase.json').write_text(json.dumps(state))
                self.renders.clear()
                self.assertEqual(0, self.run_repeats())
                self.assertTrue(all(kw == {} for _, _, kw in self.renders))

    def test_the_limit_constant_equals_the_scenario_file(self):
        text = (REPO / 'scenarios/K02/scenario.yaml').read_text()
        values = dict(re.findall(r'^\s*(C[01]):\s*\n(?:.*\n)*?\s*subject_cpu_limit_millicores:\s*(\d+)', text, re.M))
        self.assertEqual({'C0': '1500', 'C1': str(consumer_repeat.SUBJECT_CPU_LIMITS[('K02', 'C1')])}, values)
        self.assertEqual({('K02', 'C1'): 200}, consumer_repeat.SUBJECT_CPU_LIMITS)

    def evicted(self, repeat=1, role='consumer-subject', status=None):
        status = {'phase': 'Failed', 'reason': 'Evicted'} if status is None else status
        self.pods[self.name(role, repeat)] = json.dumps({'items': [{'status': status}]})

    def assert_evicted_member_skips_verify(self, role):
        self.evicted(role=role)
        self.assertEqual(1, self.run_repeats())  # a skipped verify makes the phase fail
        record = self.verify_record()
        self.assertEqual('not_attempted', record['outcome'])
        self.assertEqual('consumer_pod_evicted', record['reason'])
        self.assertEqual(consumer_repeat.POD_EVICTED, record['reason'])

    def test_an_evicted_subject_pod_skips_verify_with_its_reason(self):
        self.assert_evicted_member_skips_verify('consumer-subject')

    def test_an_evicted_witness_pod_skips_verify_with_its_reason(self):
        self.assert_evicted_member_skips_verify('consumer-witness')

    def test_other_pods_files_do_not_skip_verify(self):
        """Each case starts from a clean artifact directory and reads only its own run's verify record."""
        cases = {'succeeded': json.dumps({'items': [{'status': {'phase': 'Succeeded'}}]}), 'malformed': '{"items": "x"}', 'not json': 'x', 'no file': None}
        for label, body in cases.items():
            with self.subTest(label):
                for stale in self.artifacts.glob('*/pods.json'):
                    stale.unlink()
                self.pods = {} if body is None else {self.name('consumer-subject', 1): body}
                self.assertEqual(0, self.run_repeats())
                verify = [record for record in self.records(1) if record['mode'] == 'verify'][-1]
                self.assertEqual('complete', verify['outcome'])
                self.assertEqual(body is not None, (self.artifacts / self.name('consumer-subject', 1) / 'pods.json').exists())

    def test_wait_exhaustion_keeps_precedence_over_eviction(self):
        self.evicted()
        original = self.fake
        subject = self.name('consumer-subject', 1)

        def exhausted(instance, args, seconds, output=None, maximum=4 * 1024 * 1024):
            args = list(map(str, args))
            if args[:3] == ['bash', 'infra/scripts/lifecycle/lifecycle.sh', 'wait-job'] and args[3] == subject:
                return 124  # the wait ran out: the member's end is not known
            return original(instance, args, seconds, output, maximum)
        self.fake = exhausted
        self.run_repeats()
        self.assertEqual('consumer_wait_exhausted', self.verify_record().get('reason'))

    def test_eviction_is_a_k02_rule_only(self):
        """C01 runs the same plain-members path as K02. The C02 cases of plan 6.3 W2 and W3 are in C02StopTests, where a C02 repeat reaches its collection."""
        state = json.loads((self.private / 'phase.json').read_text())
        state['scenario'], state['phase'] = 'C01', 'C0'
        (self.private / 'phase.json').write_text(json.dumps(state))
        for role in ('consumer-subject', 'consumer-witness'):
            self.pods[phase.job_name(self.run_id, 'C0', role, 1)] = json.dumps({'items': [{'status': {'phase': 'Failed', 'reason': 'Evicted'}}]})
        self.assertEqual(0, self.run_repeats())
        self.assertEqual('complete', self.verify_record()['outcome'])
        self.assertTrue(all((self.artifacts / phase.job_name(self.run_id, 'C0', role, 1) / 'pods.json').exists() for role in ('consumer-subject', 'consumer-witness')))

    def test_the_poll_reads_the_first_length_bytes_of_a_growing_blob(self):
        grown = []

        def hook(args):
            if args[:4] == ['az', 'storage', 'blob', 'show']:
                name = args[args.index('--name') + 1]
                if name.endswith('/record/000000.jsonl') and name not in grown:
                    grown.append(name)
                    self.fake.blobs[name] = self.fake.blobs[name] + event([99])  # a row appended after `show` reported its length
        self.fake.hooks.append(hook)

        def download(args):
            if args[:4] == ['az', 'storage', 'blob', 'download']:
                name = args[args.index('--name') + 1]
                end = int(args[args.index('--end-range') + 1])
                Path(args[args.index('--file') + 1]).write_bytes(self.fake.blobs[name][:end + 1])
        self.fake.hooks.append(download)
        self.assertEqual(0, self.run_repeats())
        downloads = [args for args, _, _ in self.fake.calls if args[:4] == ('az', 'storage', 'blob', 'download') and '/record/' in args[args.index('--name') + 1]]
        self.assertTrue(downloads)
        for args in downloads:
            self.assertIn('--start-range', args)
            self.assertEqual('0', args[args.index('--start-range') + 1])
            self.assertNotIn('--if-match', args)
        self.assertEqual('ready', next(r for r in self.records(1) if r['mode'] == 'consumer-readiness')['outcome'])

    def test_the_range_read_failure_cases(self):
        cases = {
            'show fails': lambda a: (1, '') if a[:4] == ('az', 'storage', 'blob', 'show') else None,
            'string length': lambda a: (0, json.dumps({'contentLength': '120'})) if a[:4] == ('az', 'storage', 'blob', 'show') else None,
            'length over the maximum': lambda a: (0, json.dumps({'contentLength': consumer_repeat.RECORD_BLOB_MAXIMUM + 1})) if a[:4] == ('az', 'storage', 'blob', 'show') else None,
            'download fails': lambda a: (1, '') if a[:4] == ('az', 'storage', 'blob', 'download') and '/record/' in a[a.index('--name') + 1] else None,
        }
        for label, respond in cases.items():
            with self.subTest(label):
                instance = self.reader(respond)
                target = self.private / 'x-record.jsonl'
                self.assertIsNone(instance.read_range('p/record/000000.jsonl', target, 'acct'))
                self.assertFalse(target.exists())
                self.assertFalse(target.with_name(target.name + '.properties.json').exists())

    def reader(self, respond, content=b'{"a":1}\n', short=False):
        """A ConsumerRepeats whose commands `respond` answers (None means the default answer)."""
        calls = []

        def run(args, seconds, output=None, maximum=4 * 1024 * 1024):
            args = tuple(map(str, args))
            calls.append(args)
            answer = respond(args)
            if answer is not None:
                code, body = answer
                if output is not None:
                    Path(output).write_text(body)
                return code
            if args[:4] == ('az', 'storage', 'blob', 'show'):
                Path(output).write_text(json.dumps({'contentLength': len(content)}))
            elif args[:4] == ('az', 'storage', 'blob', 'download'):
                Path(args[args.index('--file') + 1]).write_bytes(content[:-1] if short else content)
            return 0
        fake_phase = type('P', (), {'private': self.private, 'run': staticmethod(run)})()
        instance = consumer_repeat.ConsumerRepeats(fake_phase, phase.strict_json)
        instance.calls = calls
        return instance

    def test_the_range_read_reads_the_whole_blob_and_checks_its_size(self):
        instance = self.reader(lambda a: None)
        self.assertEqual(b'{"a":1}\n', instance.read_range('n', self.private / 'r.jsonl', 'acct'))
        download = instance.calls[1]
        self.assertEqual(('--start-range', '0', '--end-range', '7'), (download[download.index('--start-range')], download[download.index('--start-range') + 1],
                                                                     download[download.index('--end-range')], download[download.index('--end-range') + 1]))
        self.assertNotIn('--if-match', download)
        short = self.reader(lambda a: None, short=True)
        self.assertIsNone(short.read_range('n', self.private / 'r.jsonl', 'acct'))
        self.assertFalse((self.private / 'r.jsonl').exists())

    def test_a_zero_length_blob_runs_no_download(self):
        instance = self.reader(lambda a: None, content=b'')
        self.assertEqual(b'', instance.read_range('n', self.private / 'r.jsonl', 'acct'))
        self.assertEqual(1, len(instance.calls))


class K02WorkflowConstantsTests(unittest.TestCase):
    """Plan k02-run 6.3 W5: the phases and the budget."""
    def test_scenarios_phases_and_budget(self):
        self.assertEqual({'C0': 'C0', 'C1': 'C1'}, phase.SCENARIOS['K02'])
        self.assertEqual(consumer_repeat.worst_case_seconds('C01'), consumer_repeat.worst_case_seconds('K02'))
        self.assertEqual(5042, consumer_repeat.worst_case_seconds('K02'))
        self.assertEqual((7200, 5100), consumer_repeat.budget('K02'))
        self.assertLessEqual(consumer_repeat.worst_case_seconds('K02'), consumer_repeat.CONSUMER_REPEAT_RESERVE_SECONDS)


class K03Tests(K02Tests):
    """Plan k03-run 3C.3 and 6.3 W2, W3: the subject memory limit at render, and the eviction rule that K03 shares with K02."""
    SCENARIO = 'K03'
    PHASE = 'C1'

    def test_c1_subject_renders_with_the_limit_and_nothing_else_does(self):
        self.assertEqual(0, self.run_repeats())
        subject = [kw for mode, repeat, kw in self.renders if mode == 'consumer-subject']
        others = [kw for mode, repeat, kw in self.renders if mode != 'consumer-subject']
        self.assertEqual([{'subject_memory_limit_mib': 192}] * 5, subject)
        self.assertEqual([{}] * len(others), others)
        self.assertTrue(others)

    def test_c0_subject_and_other_scenarios_render_without_the_keyword(self):
        for scenario, phase_name in (('K03', 'C0'), ('K02', 'C0'), ('C01', 'C1')):
            with self.subTest(scenario=scenario, phase=phase_name):
                state = json.loads((self.private / 'phase.json').read_text())
                state['scenario'], state['phase'] = scenario, phase_name
                (self.private / 'phase.json').write_text(json.dumps(state))
                self.renders.clear()
                self.assertEqual(0, self.run_repeats())
                self.assertTrue(all(kw == {} for _, _, kw in self.renders))

    def test_k02_c1_still_renders_the_cpu_limit(self):
        state = json.loads((self.private / 'phase.json').read_text())
        state['scenario'], state['phase'] = 'K02', 'C1'
        (self.private / 'phase.json').write_text(json.dumps(state))
        self.assertEqual(0, self.run_repeats())
        self.assertEqual([{'subject_cpu_limit_millicores': 200}] * 5, [kw for mode, _, kw in self.renders if mode == 'consumer-subject'])

    def test_the_limit_constant_equals_the_scenario_file(self):
        text = (REPO / 'scenarios/K03/scenario.yaml').read_text()
        values = dict(re.findall(r'^\s*(C[01]):\s*\n(?:.*\n)*?\s*subject_memory_limit_mib:\s*(\d+)', text, re.M))
        self.assertEqual({'C0': '4096', 'C1': str(consumer_repeat.SUBJECT_MEMORY_LIMITS[('K03', 'C1')])}, values)
        self.assertEqual({('K03', 'C1'): 192}, consumer_repeat.SUBJECT_MEMORY_LIMITS)

    def test_the_keyword_is_refused_outside_k03_subjects(self):
        self.assertEqual(('K02', 'K03', 'K04'), consumer_repeat.EVICTION_SCENARIOS)
        self.assertEqual({'K03'}, {scenario for scenario, _ in consumer_repeat.SUBJECT_MEMORY_LIMITS})
        self.assertFalse({scenario for scenario, _ in consumer_repeat.SUBJECT_MEMORY_LIMITS} & {scenario for scenario, _ in consumer_repeat.SUBJECT_CPU_LIMITS})


class K03WorkflowConstantsTests(unittest.TestCase):
    """Plan k03-run 6.3 W5: the phases and the budget."""
    def test_scenarios_phases_and_budget(self):
        self.assertEqual({'C0': 'C0', 'C1': 'C1'}, phase.SCENARIOS['K03'])
        self.assertEqual(consumer_repeat.worst_case_seconds('C01'), consumer_repeat.worst_case_seconds('K03'))
        self.assertEqual(5042, consumer_repeat.worst_case_seconds('K03'))
        self.assertEqual((7500, 5100), consumer_repeat.budget('K03'))
        self.assertEqual((7500, 5100), consumer_repeat.budget('K03', 'C1'))
        self.assertEqual((7200, 5100), consumer_repeat.budget('K02'))
        self.assertLessEqual(consumer_repeat.worst_case_seconds('K03'), consumer_repeat.CONSUMER_REPEAT_RESERVE_SECONDS)


if __name__ == '__main__':
    unittest.main()
