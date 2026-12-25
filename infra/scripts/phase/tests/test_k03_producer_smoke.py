"""Tests of the K03 producer smoke (plan k03-producer-smoke, section 6.3, S1, S2, S4, S5 and S6).

A scripted runner stands in for `Phase.run` and a fake clock for the smoke's clock, so no command leaves the process.
"""
import hashlib
import importlib.util
import json
import os
import re
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_phase as shared  # noqa: E402  (the phase module only)

REPO = Path(__file__).resolve().parents[4]
phase = shared.phase
SPEC = importlib.util.spec_from_file_location('parchwell_k03_producer_smoke_under_test', REPO / 'infra/scripts/phase/k03_producer_smoke.py')
smoke_module = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = smoke_module
SPEC.loader.exec_module(smoke_module)

RUN = 'k03p-7-1'
SHA = 'a' * 40
JOBS = [f'{RUN}-c0-r{number}-producer-subject' for number in (1, 2, 3, 4)]
ADDRESS = '10.20.0.4'
BASE = datetime(2026, 1, 1, tzinfo=timezone.utc)


def write_inputs(private, artifacts, run_id=RUN):
    digest = 'sha256:' + '1' * 64
    accounts = {role: {'name': role, 'client_id': 'client', 'subject': 'subject'} for role in ('loadgen', 'verifier')}
    documents = {
        'phase.json': {'scenario': 'K03-producer', 'phase': 'C0', 'configuration': 'C0', 'run_id': run_id, 'source_commit': SHA,
                       'images': {worker: {'reference': f'registry.invalid/parchwell/{worker}@{digest}'} for worker in ('loadgen', 'verifier')}},
        'ephemeral-output.json': {'eventhubs': {'value': {'namespace_name': 'synthetic'}},
                                  'blob': {'value': {'account_url': 'https://synthetic.blob.core.windows.net'}},
                                  'private_endpoint_ips': {'value': {'eventhubs': ADDRESS, 'blob': '10.20.0.5'}}},
        'persistent-output.json': {'application_insights_connection_string': {'value': 'InstrumentationKey=synthetic'}},
        'cluster-output.json': {'workload_identity': {'value': {'service_accounts': accounts}}}}
    for name, document in documents.items():
        (private / name).write_text(json.dumps(document))
    (artifacts / 'phase-status.json').write_text(json.dumps({'safety_stop': False, 'modes': []}))


class Journal:
    """Builds a producer journal line by line, with each writer's own sequence."""

    def __init__(self, trial=1, pod='pod-1', uid='uid-1', stall_mode='from_start', **registration):
        self.lines, self.sequences = [], {}
        self.add('main', 'registration', 0, run_id=RUN, scenario_id='K03-producer', configuration_id='C0', phase='C0', repeat=trial,
                 job_name=JOBS[trial - 1], pod_name=pod, pod_uid=uid, instance_id=pod, source_commit=SHA, topic='k03-producer',
                 stall_mode=stall_mode, configured_memory_limit_mib=4096, cgroup_v2=True, memory_max=4294967296, cpu_max='200000 100000',
                 server_gc=True, gc_total_available_memory_bytes=3221225472, gc_environment={},
                 effective_settings={**{key: str(value) for key, value in smoke_module.BASELINE_SETTINGS.items()},
                                     'bootstrap.servers': 'synthetic.servicebus.windows.net:9093'}, **registration)

    def add(self, writer, kind, at, **keys):
        sequence = self.sequences[writer] = self.sequences.get(writer, 0) + 1
        written = (BASE + timedelta(milliseconds=at)).strftime('%Y-%m-%dT%H:%M:%S.%f') + '0Z'
        self.lines.append(json.dumps({'schema_version': 1, 'kind': kind, 'writer': writer, 'sequence': sequence, 'written_utc': written, **keys}))
        return self

    def window(self, *kinds, at=1000):
        self.add('main', 'window_start', at)
        for kind in kinds:
            kind(self)
        return self

    def bytes(self):
        return ('\n'.join(self.lines) + '\n').encode()


def published(journal, identity_run=RUN, **manifest_changes):
    """The four objects a publisher uploads for this journal."""
    manifest = json.dumps({'run_id': identity_run, 'producer_process': 'ended', 'journal_status': 'published',
                           'journal_bytes': len(journal), 'journal_sha256': hashlib.sha256(journal).hexdigest(),
                           'oom_kill_before': 0, 'oom_kill_after': 0, **manifest_changes}).encode()
    return {'registration.json': b'{"role": "publisher"}', 'journal.jsonl': journal, 'manifest.json': manifest,
            'completion.json': json.dumps({'manifest_sha256': hashlib.sha256(manifest).hexdigest()}).encode()}


class Cluster:
    """The scripted `Phase.run`: it answers each command the smoke issues and records it with the fake time."""

    def __init__(self, private, artifacts):
        self.private, self.artifacts = private, artifacts
        self.now = 0.0
        self.commands = []
        self.answers = {verb: 'yes' for verb in ('create', 'get', 'delete')}
        self.fail = set()  # step names that fail
        self.policies = {}
        self.undeletable = False
        self.apply_takes = 0.0
        self.pending_polls = 1  # polls that do not yet see the producer running
        self.polls = {}
        self.blobs = {}  # job -> {name: bytes}
        self.endings = {}  # job -> (pod phase, producer reason, producer exit code)

    def step(self, args):
        if args[:3] == ['kubectl', 'auth', 'can-i']:
            return 'can-i ' + args[3]
        if args[:2] == ['helm', 'template']:
            return 'render'
        if args[:2] == ['kubectl', 'apply']:
            return 'policy_apply' if args[3].endswith('.json') else 'job_apply'
        if args[:3] == ['kubectl', 'get', 'pods']:
            return 'pods'
        if args[:2] in (['kubectl', 'get'], ['kubectl', 'delete']):
            noun = 'policy' if args[2].startswith('networkpolic') else 'job'
            if args[1] == 'delete':
                return noun + '_delete'
            return 'policy_confirm' if '--ignore-not-found' not in args and args[2] != 'networkpolicies' else 'policy_gone'
        if args[0] == 'bash':
            return args[2]
        return 'blob_' + args[3]

    def run(self, args, seconds, output=None, maximum=None):
        args = [str(item) for item in args]
        step = self.step(args)
        self.commands.append((self.now, step, args))
        content, code = b'', 0
        if step in self.fail:
            code = 1
        elif step.startswith('can-i'):
            answer = self.answers[args[3]]
            content, code = (answer + '\n').encode() if answer else b'', 0 if answer == 'yes' else 1
        elif step == 'render':
            values = json.loads(Path(args[5]).read_text())
            job = f"{values['runtime']['run_id']}-c0-r{values['runtime']['repeat']}-producer-subject"
            content = f'apiVersion: batch/v1\nkind: Job\nmetadata:\n  name: "{job}"\nspec:\n  activeDeadlineSeconds: 900\n'.encode()
        elif step == 'policy_apply':
            self.now += self.apply_takes
            document = json.loads(Path(args[3]).read_text())
            self.policies[document['metadata']['name']] = document
        elif step == 'policy_confirm':
            content, code = (json.dumps(self.policies[args[3]]).encode(), 0) if args[3] in self.policies else (b'', 1)
        elif step == 'policy_gone':
            if args[2] == 'networkpolicies':
                content = json.dumps({'items': list(self.policies.values())}).encode()
            else:
                content = json.dumps(self.policies[args[3]]).encode() if args[3] in self.policies else b''
        elif step == 'policy_delete':
            if not self.undeletable:
                if args[2] == 'networkpolicies':
                    self.policies.clear()
                else:
                    self.policies.pop(args[3], None)
        elif step == 'pods':
            content = self.pods(args, output)
        elif step == 'collect-job':
            job = args[3]
            (self.artifacts / job).mkdir(exist_ok=True)
            (self.artifacts / job / 'pods.json').write_text(json.dumps({'items': [self.ended_pod(job)]}))
        elif step.startswith('blob_'):
            name = args[args.index('--name') + 1]
            number = int(re.search(r'/r(\d)/', name).group(1))
            blob = self.blobs.get(JOBS[number - 1], {}).get(name.rsplit('/', 1)[1])
            if blob is None:
                code = 1
            elif step == 'blob_show':
                content = json.dumps({'contentLength': len(blob), 'etag': 'etag'}).encode()
            else:
                Path(args[args.index('--file') + 1]).write_bytes(blob)
        if output is not None:
            Path(output).write_bytes(content)
        return code

    def pods(self, args, output):
        job = args[6].removeprefix('job-name=')
        if Path(output).name != f'{job}-pods.json':
            return b'{"items": []}'  # the check that the deleted Job left no pod
        self.polls[job] = self.polls.get(job, 0) + 1
        state = {'waiting': {}} if self.polls[job] <= self.pending_polls else {'running': {}}
        return json.dumps({'items': [{'status': {'containerStatuses': [{'name': 'producer', 'state': state}]}}]}).encode()

    def ended_pod(self, job):
        pod_phase, reason, code = self.endings.get(job, ('Succeeded', 'Completed', 0))
        number = JOBS.index(job) + 1
        statuses = [{'name': name, 'state': {'terminated': {'reason': why, 'exitCode': exit_code, 'startedAt': 's', 'finishedAt': 'f'}}}
                    for name, why, exit_code in (('producer', reason, code), ('publisher', 'Completed', 0))]
        return {'metadata': {'name': f'pod-{number}', 'uid': f'uid-{number}'}, 'spec': {'nodeName': 'node'},
                'status': {'phase': pod_phase, 'containerStatuses': statuses}}


class SmokeCase(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.private, self.artifacts = root / 'private', root / 'artifacts'
        self.private.mkdir()
        self.artifacts.mkdir()
        write_inputs(self.private, self.artifacts)
        environment = patch.dict(os.environ, {'PARCHWELL_PRIVATE_DIRECTORY': str(self.private), 'PARCHWELL_SCENARIO': 'K03-producer',
                                              'PARCHWELL_ARTIFACT_DIRECTORY': str(self.artifacts), 'PARCHWELL_REPOSITORY': str(REPO)})
        environment.start()
        self.addCleanup(environment.stop)
        self.cluster = Cluster(self.private, self.artifacts)
        instance = phase.Phase()
        instance.run = self.cluster.run
        self.smoke = smoke_module.Smoke(instance, phase.Failure)
        self.smoke.monotonic = lambda: self.cluster.now
        self.smoke.sleep = lambda seconds: setattr(self.cluster, 'now', self.cluster.now + max(0, seconds))
        output = patch('sys.stdout')
        output.start()
        self.addCleanup(output.stop)

    def evidence(self):
        self.assertEqual(0, self.smoke.collect())
        return json.loads((self.artifacts / 'k03-producer-smoke' / 'k03-producer-smoke.json').read_text())

    def when(self, step, job=None):
        return [at for at, name, args in self.cluster.commands if name == step and (job is None or any(job in item for item in args))]


class TrialTests(SmokeCase):
    def test_s1_trials_render_their_repeat_and_follow_the_table(self):
        self.assertEqual(0, self.smoke.run())
        document = self.evidence()
        self.assertEqual(JOBS, [trial['job'] for trial in document['trials']])
        self.assertEqual(['from_start', 'from_start', 'after_warmup', 'after_warmup'], [trial['stall_mode'] for trial in document['trials']])
        self.assertEqual([4096, 512, 4096, 512], [trial['memory_limit_mib'] for trial in document['trials']])
        self.assertEqual(['observed'] * 4, [trial['outcome'] for trial in document['trials']])
        values = [json.loads((self.private / f'values-{job}.json').read_text())['runtime'] for job in JOBS]
        self.assertEqual([1, 2, 3, 4], [item['repeat'] for item in values])
        self.assertEqual([{'memory_limit_mib': limit, 'stall_mode': mode} for limit, mode in
                          ((4096, 'from_start'), (512, 'from_start'), (4096, 'after_warmup'), (512, 'after_warmup'))],
                         [item['producer_subject'] for item in values])

    def test_s1_command_order_of_trials_1_and_3(self):
        self.smoke.run()
        end = ['wait-job', 'collect-job', 'blob_show', 'blob_show', 'blob_show', 'blob_show', 'policy_delete', 'policy_gone',
               'job_delete', 'pods']
        every = [step for _, step, _ in self.cluster.commands]
        starts = [index for index, step in enumerate(every) if step == 'render']
        trials = [every[first:after] for first, after in zip(starts, [*starts[1:], len(every)])]
        self.assertEqual(['render', 'policy_apply', 'policy_confirm', 'job_apply', 'pods', 'pods', *end], trials[0])
        self.assertEqual(['render', 'job_apply', 'pods', 'pods', 'policy_apply', 'policy_confirm', *end], trials[2])

    def test_s1_the_policy_document(self):
        self.smoke.run()
        document = json.loads((self.private / f'policy-{JOBS[0]}.json').read_text())
        self.assertEqual({
            'apiVersion': 'networking.k8s.io/v1', 'kind': 'NetworkPolicy',
            'metadata': {'name': JOBS[0] + '-stall', 'namespace': 'parchwell',
                         'labels': {'app.kubernetes.io/name': 'parchwell', 'app.kubernetes.io/instance': RUN}},
            'spec': {'podSelector': {'matchLabels': {'batch.kubernetes.io/job-name': JOBS[0]}}, 'policyTypes': ['Egress'],
                     'egress': [{'to': [{'namespaceSelector': {'matchLabels': {'kubernetes.io/metadata.name': 'kube-system'}},
                                         'podSelector': {'matchLabels': {'k8s-app': 'kube-dns'}}}],
                                 'ports': [{'protocol': 'UDP', 'port': 53}, {'protocol': 'TCP', 'port': 53}]},
                                {'to': [{'ipBlock': {'cidr': '0.0.0.0/0', 'except': ['10.20.0.4/32']}}]}]}}, document)

    def test_s1_the_policy_waits_60_seconds_after_the_producer_is_seen(self):
        self.smoke.run()
        job = JOBS[2]
        seen = self.when('pods', job)[1]  # the second poll is the first that sees it running
        self.assertEqual([seen + 60], self.when('policy_apply', job))

    def test_s1_applied_late_above_120_seconds(self):
        # From the last poll that did not see the producer: 2 s to the next poll, 60 s of delay, then the apply itself.
        for takes, elapsed, late in ((58.0, 120, False), (58.5, 121, True)):
            with self.subTest(takes=takes):
                self.setUp()
                self.cluster.apply_takes = takes
                self.smoke.run()
                policy = self.evidence()['trials'][2]['policy']
                self.assertEqual((elapsed, late), (policy['apply_elapsed_seconds'], policy['applied_late']))
                self.assertIsNone(self.evidence()['trials'][0]['policy']['applied_late'])

    def test_s2_a_failure_at_any_step_still_deletes_the_policy(self):
        expected = {'render': 'render_failed', 'policy_apply': 'policy_apply_failed', 'policy_confirm': 'policy_apply_failed',
                    'job_apply': 'apply_failed', 'pods_never_running': 'producer_not_started', 'wait-job': None,
                    'collect-job': 'pod_not_ended', 'blob_show': None}
        for step, reason in expected.items():
            with self.subTest(step=step):
                self.setUp()
                if step == 'pods_never_running':
                    self.cluster.pending_polls = 10 ** 6
                else:
                    self.cluster.fail = {step}
                code = self.smoke.run()
                deletes = [args[3] for _, name, args in self.cluster.commands if name == 'policy_delete']
                self.assertEqual([job + '-stall' for job in JOBS], deletes)
                self.assertEqual(4, len(self.when('job_delete')))
                trial = self.evidence()['trials'][0]
                self.assertEqual(reason, trial['reason'])
                self.assertEqual(0 if reason is None else 1, code)

    def test_s2_an_unconfirmed_policy_delete_sets_the_safety_stop(self):
        self.cluster.undeletable = True
        self.assertEqual(1, self.smoke.run())
        document = self.evidence()
        self.assertFalse(document['trials'][0]['policy']['delete_confirmed'])
        self.assertEqual([None, 'safety_stop', 'safety_stop', 'safety_stop'], [trial['reason'] for trial in document['trials']])
        self.assertEqual(1, len(self.when('render')))

    def test_s2_a_job_that_may_remain_sets_the_safety_stop(self):
        self.cluster.fail = {'job_delete'}
        self.assertEqual(1, self.smoke.run())
        self.assertEqual(['safety_stop'] * 3, [trial['reason'] for trial in self.evidence()['trials'][1:]])

    def test_the_run_budget_stops_later_trials(self):
        self.cluster.apply_takes = 5000
        self.smoke.run()
        self.assertEqual([None, None, 'run_budget_exhausted', 'run_budget_exhausted'],
                         [trial['reason'] for trial in self.evidence()['trials']])

    def test_the_start_poll_stops_when_the_runner_would_refuse_every_further_command(self):
        """`Phase.run` refuses a command and `Phase.sleep` stops sleeping in the last 5 s before the command deadline."""
        self.cluster.pending_polls = 10 ** 6

        def clipped_sleep(seconds):
            self.cluster.now += max(0, min(seconds, self.smoke.p.command_deadline - self.cluster.now - 5))

        def limited_run(args, seconds, output=None, maximum=None):
            self.assertLess(len(self.cluster.commands), 1000, 'the poll spins without sleeping')
            return self.cluster.run(args, seconds, output=output, maximum=maximum)

        self.smoke.sleep, self.smoke.p.run = clipped_sleep, limited_run
        self.assertIsNone(self.smoke.await_producer(JOBS[0], 0.0))
        self.assertEqual(295, self.cluster.now)

    def test_s4_no_trial_starts_without_every_permission(self):
        for verb in ('create', 'get', 'delete'):
            for answer in ('no', None):
                with self.subTest(verb=verb, answer=answer):
                    self.setUp()
                    self.cluster.answers[verb] = answer
                    self.assertEqual(1, self.smoke.run())
                    document = self.evidence()
                    self.assertEqual(['network_policy_not_permitted'] * 4, [trial['reason'] for trial in document['trials']])
                    self.assertEqual(answer, document['permissions'][verb])
                    self.assertEqual(3, len(self.cluster.commands))

    def test_a_run_that_never_started_still_writes_the_file(self):
        document = self.evidence()
        self.assertEqual(['run_not_started'] * 4, [trial['reason'] for trial in document['trials']])
        self.assertEqual({'create': None, 'get': None, 'delete': None}, document['permissions'])

    def test_the_evidence_file_is_closed_and_holds_no_address_or_host_name(self):
        journal = Journal().window(lambda built: built.add('main', 'producer_end', 2000))
        self.cluster.blobs[JOBS[0]] = published(journal.bytes())
        self.smoke.run()
        document = self.evidence()
        self.assertEqual({'dialect', 'schema_version', 'run_id', 'source_commit', 'scenario', 'bounds', 'permissions', 'trials'}, set(document))
        for trial in document['trials']:
            self.assertEqual(set(smoke_module.TRIAL_SHAPE), set(trial))
        self.assertEqual('neither', document['trials'][0]['ending'])
        self.assertTrue(document['trials'][0]['publication']['journal_valid'])
        text = json.dumps(document)
        self.assertNotIn(ADDRESS, text)
        self.assertNotIn('servicebus', text)

    def test_an_oom_killed_pod_without_a_receipt_is_observed_without_an_ending(self):
        journal = Journal(2).window()
        blobs = published(journal.bytes())
        del blobs['completion.json']
        self.cluster.blobs[JOBS[1]] = blobs
        self.cluster.endings[JOBS[1]] = ('Failed', 'OOMKilled', 137)
        self.assertEqual(0, self.smoke.run())
        trial = self.evidence()['trials'][1]
        self.assertEqual(('observed', False, False, None), (trial['outcome'], trial['publication']['completion'],
                                                             trial['publication']['journal_valid'], trial['ending']))
        self.assertEqual({'state': 'terminated', 'reason': 'OOMKilled', 'exit_code': 137, 'started_at': 's', 'finished_at': 'f'},
                         trial['containers']['producer'])


def rejection(index, at=2000, code='Local_QueueFull'):
    return lambda journal: journal.add('main', 'prepared', at, index=index, partition=index % 32).add(
        'main', 'synchronous_rejection', at, index=index, error_code=code)


def accepted(index, at=1005):
    return lambda journal: journal.add('main', 'prepared', at, index=index, partition=index % 32).add('main', 'accepted', at, index=index)


def terminal(index, at, code='NoError'):
    return lambda journal: journal.add('delivery', 'terminal', at, index=index, error_code=code, persistence_status='Persisted')


def producer_end(journal):
    journal.add('main', 'producer_end', 3000)


class JournalTests(unittest.TestCase):
    def judge(self, content, reason='Completed', code=0, blobs=None, trial=1):
        blobs = published(content) if blobs is None else blobs
        identity = {'run_id': RUN, 'scenario_id': 'K03-producer', 'configuration_id': 'C0', 'phase': 'C0', 'repeat': trial,
                    'job_name': JOBS[trial - 1], 'pod_name': f'pod-{trial}', 'pod_uid': f'uid-{trial}', 'source_commit': SHA}

        def decode(name):
            return json.loads(blobs[name]) if blobs.get(name) is not None else None

        return smoke_module.journal_evidence(blobs.get('journal.jsonl'), blobs.get('manifest.json'), decode('manifest.json'),
                                             decode('completion.json'), identity, {'reason': reason, 'exit_code': code},
                                             'from_start', phase.strict_json)

    def test_s5_one_journal_per_ending(self):
        cases = (('queuefull_before_oom', Journal().window(rejection(0), producer_end), 'Completed', 0),
                 ('queuefull_before_oom', Journal().window(rejection(0)), 'OOMKilled', 137),
                 ('oom_before_queuefull', Journal().window(accepted(0)), 'OOMKilled', 137),
                 ('managed_oom', Journal().window(accepted(0)), 'Error', 70),
                 ('neither', Journal().window(accepted(0), producer_end), 'Completed', 0),
                 (None, Journal().window(accepted(0)), 'Error', 137),
                 (None, Journal().window(accepted(0)), 'Error', 1))
        for ending, journal, reason, code in cases:
            with self.subTest(ending=ending, reason=reason, code=code):
                found = self.judge(journal.bytes(), reason, code)
                self.assertEqual((True, ending), (found['journal_valid'], found['ending']))

    def test_s5_a_torn_last_line_is_dropped_only_when_oom_killed(self):
        content = Journal().window(accepted(0)).bytes() + b'{"schema_version":1,"kind":"prep'
        killed = self.judge(content, 'OOMKilled', 137)
        self.assertEqual((True, True, 'oom_before_queuefull'),
                         (killed['journal_valid'], killed['journal']['torn_final_record'], killed['ending']))
        other = self.judge(content, 'Error', 1)
        self.assertEqual((False, False, None), (other['journal_valid'], other['journal']['torn_final_record'], other['ending']))

    def test_s5_a_whole_line_that_does_not_parse_is_invalid_even_when_oom_killed(self):
        content = Journal().window().bytes() + b'{"kind":\n'
        self.assertFalse(self.judge(content, 'OOMKilled', 137)['journal_valid'])

    def test_s5_a_gap_in_one_writer_and_interleaved_writers(self):
        interleaved = Journal().window(accepted(0), terminal(0, 1100), accepted(1), terminal(1, 1200), producer_end)
        self.assertEqual((True, False), (self.judge(interleaved.bytes())['journal_valid'], self.judge(interleaved.bytes())['journal']['gap']))
        gapped = Journal().window(accepted(0))
        del gapped.lines[2]  # `main` loses its third record
        found = self.judge(gapped.bytes())
        self.assertEqual((False, True, None), (found['journal_valid'], found['journal']['gap'], found['ending']))

    def test_s5_a_record_after_producer_end_is_invalid(self):
        journal = Journal().window(producer_end, terminal(0, 4000))
        self.assertFalse(self.judge(journal.bytes())['journal_valid'])

    def test_s5_a_wrong_hash_length_receipt_or_job_is_invalid(self):
        content = Journal().window(producer_end).bytes()
        cases = {'hash': published(content, journal_sha256='0' * 64), 'length': published(content, journal_bytes=len(content) - 1),
                 'receipt': {**published(content), 'completion.json': b'{"manifest_sha256": "0"}'},
                 'no_receipt': {**published(content), 'completion.json': None},
                 'no_manifest': {**published(content), 'manifest.json': None}}
        for name, blobs in cases.items():
            with self.subTest(name):
                self.assertFalse(self.judge(content, blobs=blobs)['journal_valid'])
        self.assertFalse(self.judge(content, trial=2)['journal_valid'])
        self.assertFalse(self.judge(Journal().window(producer_end).bytes().split(b'\n', 1)[1])['journal_valid'])
        missing = self.judge(None, blobs={**published(content), 'journal.jsonl': None})
        self.assertEqual((False, None, None), (missing['journal_valid'], missing['journal'], missing['ending']))

    def test_s5_counts(self):
        journal = Journal().window(
            accepted(0, 1000), accepted(1, 1005), terminal(0, 1100),
            # A delivery report written before the producing thread wrote `accepted` leaves nothing outstanding.
            lambda built: built.add('main', 'prepared', 1010, index=2, partition=2), terminal(2, 1011),
            lambda built: built.add('main', 'accepted', 1012, index=2),
            rejection(3, 1500, 'Local_Fatal'), rejection(4, 2000), rejection(5, 2005), terminal(1, 2500, 'Local_MsgTimedOut'),
            lambda built: built.add('sampler', 'memory', 2600, memory_current=10, memory_peak=30, memory_stat_anon=1, memory_stat_file=2,
                                    gc_heap_size_bytes=3, gc_committed_bytes=4, msg_cnt=None, msg_size=None, statistics_age_ms=None),
            lambda built: built.add('sampler', 'memory', 2700, memory_current=20, memory_peak=30, memory_stat_anon=1, memory_stat_file=2,
                                    gc_heap_size_bytes=3, gc_committed_bytes=4, msg_cnt=5, msg_size=6, statistics_age_ms=7),
            lambda built: built.add('sampler', 'statistics', 2800, report={'msg_cnt': 9, 'msg_size': 900}),
            lambda built: built.add('main', 'window_end', 2900), producer_end)
        found = self.judge(journal.bytes())
        self.assertEqual({'prepared': 6, 'accepted': 3, 'rejections': {'Local_Fatal': 1, 'Local_QueueFull': 2},
                          'first_queue_full_ms': 1000, 'accepted_before_queue_full': 3, 'outstanding_max': 2, 'delivered_in_window': 2,
                          'last_delivered_prepared_ms': 10, 'failed_terminals': {'Local_MsgTimedOut': 1}}, found['produce'])
        self.assertEqual((2, 20, 20, 30, 5), (found['memory']['rows'], found['memory']['last']['memory_current'],
                                              found['memory']['maximum']['memory_current'], found['memory']['maximum']['memory_peak'],
                                              found['memory']['maximum']['msg_cnt']))
        self.assertEqual({'reports': 1, 'msg_cnt_max': 9, 'msg_size_max': 900}, found['statistics'])
        self.assertEqual((True, True, True, False, None), tuple(found['journal'][key] for key in
                         ('window_started', 'window_ended', 'producer_ended', 'managed_out_of_memory', 'warmup_delivered')))
        self.assertTrue(found['journal']['settings_match_baseline'])

    def test_s5_last_delivery_with_none_and_one(self):
        self.assertIsNone(self.judge(Journal().window(accepted(0)).bytes())['produce']['last_delivered_prepared_ms'])
        one = Journal().window(accepted(0, 1250), terminal(0, 1300))
        self.assertEqual(250, self.judge(one.bytes())['produce']['last_delivered_prepared_ms'])

    def test_the_baseline_constants_are_the_catalogues(self):
        source = REPO / 'src/Parchwell.Kafka/Configuration'
        catalogue = (source / 'BaselineSettingsCatalog.cs').read_text(encoding='utf-8')
        keys = ''.join(path.read_text(encoding='utf-8') for path in source.glob('*.cs'))
        for key, value in smoke_module.BASELINE_SETTINGS.items():
            with self.subTest(key):
                name = re.search(rf'const string (\w+) = "{re.escape(key)}"', keys).group(1)
                found = re.findall(rf'KafkaSettingDefinition\.Explicit\(KafkaSettingKeys\.{name}, "(\d+)", \[[^\]]*"(?:K03|H01|A01)"', catalogue)
                self.assertIn(str(value), found)


class CleanupTests(SmokeCase):
    def cleanup(self, run_id):
        for path in self.private.iterdir():
            path.unlink()  # cleanup reads no phase file
        with patch.dict(os.environ, {'PARCHWELL_RUN_ID': run_id}):
            return self.smoke.cleanup()

    def test_s6_an_empty_list_passes(self):
        self.assertEqual(0, self.cleanup(RUN))
        self.assertEqual([['kubectl', 'delete', 'networkpolicies', '-n', 'parchwell', '-l', 'app.kubernetes.io/instance=' + RUN,
                           '--ignore-not-found', '--wait=true', '--timeout=60s', '--request-timeout=30s'],
                          ['kubectl', 'get', 'networkpolicies', '-n', 'parchwell', '-l', 'app.kubernetes.io/instance=' + RUN,
                           '-o', 'json', '--request-timeout=30s']], [args for _, _, args in self.cluster.commands])

    def test_s6_the_heap_limit_trials_run_id_is_accepted(self):
        self.assertEqual(0, self.cleanup('k03h-1-1'))

    def test_s6_another_run_id_runs_no_command(self):
        for run_id in ('k03x-1-1', 'k03s-1-1', 'k03p-1', '', 'k03p-1-1 --all'):
            with self.subTest(run_id):
                self.assertNotEqual(0, self.cleanup(run_id))
                self.assertEqual([], self.cluster.commands)

    def test_s6_a_remaining_policy_or_a_failed_read_fails(self):
        self.cluster.policies['left'] = {'metadata': {'name': 'left'}}
        self.cluster.undeletable = True
        self.assertNotEqual(0, self.cleanup(RUN))
        self.cluster.fail = {'policy_gone'}
        self.assertNotEqual(0, self.cleanup(RUN))


if __name__ == '__main__':
    unittest.main()
