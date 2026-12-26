"""The K04 scenario phase (plan k04-run, issue 1023, sections 3B.2 to 3B.7, tests W2 to W7): CoreDNS logging around the five repeats,
the DNS evidence file of one repeat, the verify Job's value, the cleanup command, and the budget.

The consumer commands are answered by the scripted runner of test_consumer_repeat.py and the kube-system commands by the one of
test_coredns_logging.py. Offline only; the clock is fake.
"""
import contextlib
import importlib.util
import io
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent


def load(name):
    spec = importlib.util.spec_from_file_location('k04_run_' + name, HERE / f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


consumer = load('test_consumer_repeat')
kube = load('test_coredns_logging')
phase, consumer_repeat = consumer.phase, consumer.consumer_repeat
HOST = consumer.shared.EPHEMERAL['eventhubs']['value']['bootstrap_servers'].rsplit(':', 1)[0]
ADDRESSES = {'consumer-subject': '10.244.0.5', 'consumer-witness': '10.244.0.6', 'start-line': '10.244.0.7', 'loadgen': '10.244.0.8'}
# The names that no K04 file, state or log line may hold (plan W7).
FORBIDDEN = ('servicebus', 'cluster.local', 'microsoftonline', '10.244')


def query(address, name, kind='A', rcode='NOERROR'):
    return f'[INFO] {address}:40000 - 7 "{kind} IN {name} udp 60 false 512" {rcode} qr,rd 100 0.000100s\n'.encode()


# The log lines of smoke test S6, for the subject's address.
def subject_lines(address):
    return b''.join((query(address, HOST + '.'), query(address, HOST + '.', 'AAAA'),
                     query(address, HOST + '.parchwell.svc.cluster.local.', rcode='NXDOMAIN'),
                     query(address, 'login.microsoftonline.com.'), f'[ERROR] plugin/errors: {address} timeout\n'.encode()))


class K04PhaseTests(unittest.TestCase):
    main, mocked, sleep, records = (consumer.ConsumerRepeatTests.main, consumer.ConsumerRepeatTests.mocked,
                                    consumer.ConsumerRepeatTests.sleep, consumer.ConsumerRepeatTests.records)

    def setUp(self):
        consumer.ConsumerRepeatTests.setUp(self)
        state = json.loads((self.private / 'phase.json').read_text())
        state['scenario'], state['phase'], state['configuration'] = 'K04', 'C0', 'C0'
        (self.private / 'phase.json').write_text(json.dumps(state))
        self.kube = kube.Kube(self.private)
        self.addresses = dict(ADDRESSES)
        self.trace = []  # the commands of both runners, in order
        self.deadlines = {}  # trace index -> seconds the command deadline left
        self.log_failures = 0
        self.output = io.StringIO()
        consumer_fake = self.fake

        def run(instance, args, seconds, output=None, maximum=4 * 1024 * 1024):
            args = list(map(str, args))
            if instance.command_deadline is not None:
                self.deadlines[len(self.trace)] = instance.command_deadline - self.now
            if args[-3:] == kube.TAIL and args[0] == 'kubectl':
                self.trace.append(('dns', args[1] if args[1] != 'get' else args[2]))
                if args[1] == 'logs' and self.log_failures:
                    self.log_failures -= 1
                    return 1
                self.kube.command_deadline = instance.command_deadline
                return self.kube.run(args, seconds, output, maximum)
            if output is not None and str(output).endswith('-dns-pods.json'):
                job = args[args.index('-l') + 1].removeprefix('job-name=')
                role = next(role for role in ADDRESSES if job == self.name(role, int(job.split('-r')[-1].split('-')[0])))
                self.trace.append(('address', role))
                address = self.addresses[role]
                items = [] if address is None else [{'metadata': {'uid': 'uid-' + role}, 'status': {'podIP': address}}]
                Path(output).write_text(json.dumps({'items': items}))
                return 0
            if args[0] == 'helm':
                self.trace.append(('render', json.loads(Path(args[-1]).read_text())['runtime']['mode']))
            elif args[:3] == ['bash', 'infra/scripts/lifecycle/lifecycle.sh', 'wait-job']:
                self.trace.append(('wait', args[3]))
                if args[3].endswith('-loadgen'):
                    self.kube.logs['a'] += subject_lines(self.addresses['consumer-subject'] or '10.244.0.5')
            elif args[:3] == ['bash', 'infra/scripts/lifecycle/lifecycle.sh', 'collect-job']:
                self.trace.append(('collect', args[3]))
            return consumer_fake(instance, args, seconds, output, maximum)

        self.kube.logs = {'a': kube.HEAD + query('10.244.9.9', 'kubernetes.default.')}
        self.fake = run

    def name(self, mode, repeat):
        return phase.job_name(self.run_id, 'C0', mode, repeat)

    def run_phase(self):
        with self.mocked(), contextlib.redirect_stdout(self.output), contextlib.redirect_stderr(self.output):
            return phase.main(['run-repeats'])

    def state(self):
        return json.loads((self.artifacts / 'phase-status.json').read_text())

    def evidence(self, repeat=1):
        return json.loads((self.artifacts / 'k04-dns' / f'r{repeat}.json').read_text())

    def verify(self, repeat=1):
        return next(record for record in self.records(repeat) if record['mode'] == 'verify')

    def rendered(self, mode):
        return [item for item in self.trace if item == ('render', mode)]

    # W2
    def test_each_enabling_failure_skips_every_repeat_with_its_reason(self):
        cases = {
            'coredns_not_permitted': lambda: self.kube.answers.update({'list pods': 'no'}),
            'log_agent_configured': lambda: setattr(self.kube, 'agent', {'data': {}}),
            'coredns_custom_in_use': lambda: setattr(self.kube, 'custom', {'data': {'someone.override': 'x'}}),
            'coredns_command_failed': lambda: self.kube.fail.add('create -f'),
            'coredns_restart_failed': lambda: self.kube.fail.add(kube.RESTART),
            'query_logging_not_confirmed': lambda: self.kube.logs.update({'a': kube.HEAD}),
        }
        for reason, arrange in cases.items():
            with self.subTest(reason):
                self.setUp()
                arrange()
                self.assertEqual(1, self.run_phase())
                records = self.records()
                self.assertEqual({reason}, {record.get('reason') for record in records})
                self.assertEqual([1, 2, 3, 4, 5], sorted({record['repeat'] for record in records}))
                self.assertEqual([], self.rendered('consumer-subject') + self.rendered('consumer-witness'))
                # The storage check runs between enabling and confirming, so only the confirmation failure reaches it.
                self.assertEqual(reason == 'query_logging_not_confirmed', 'consumer_storage_access' in self.state())
                self.assertIn('k04_dns', self.state())

    def test_a_good_phase_runs_the_steps_in_order_within_their_caps(self):
        self.assertEqual(0, self.run_phase())
        record = self.state()['k04_dns']
        self.assertEqual((True, True, 1), (record['confirmed'], record['restart_completed'], record['pod_count']))
        self.assertGreater(record['log_bytes'], 0)
        first = self.trace.index(('render', 'consumer-subject'))
        verify = self.trace.index(('render', 'verify'))
        jobs = {role: self.name(role, 1) for role in ADDRESSES}
        steps = [('render', 'consumer-storage-check'), ('dns', 'logs'), ('render', 'consumer-subject'), ('render', 'consumer-witness'),
                 ('address', 'consumer-subject'), ('address', 'consumer-witness'), ('render', 'start-line'), ('wait', jobs['loadgen']),
                 ('collect', jobs['consumer-witness']), ('address', 'start-line'), ('address', 'loadgen'), ('dns', 'pods'),
                 ('render', 'verify')]
        position = -1
        for step in steps:
            position = self.trace.index(step, position + 1)
        # The start read is the last thing before the subject's render.
        self.assertEqual(('dns', 'logs'), self.trace[first - 1])
        self.assertEqual(('dns', 'pods'), self.trace[first - 2])
        caps = {('address', 'consumer-subject'): 60, ('address', 'start-line'): 150}
        for step, cap in caps.items():
            self.assertEqual(cap, self.deadlines[self.trace.index(step)], step)
        self.assertEqual(120, self.deadlines[first - 1])
        self.assertEqual(150, self.deadlines[verify - 1])
        self.assertEqual(['complete'] * 5, [r['outcome'] for r in self.records() if r['mode'] == 'verify'])

    def test_the_phase_budget_starts_after_logging_is_confirmed(self):
        # The storage check and the confirmation each take 3000 s, more than the 2400 s after which no repeat would start.
        slowed = []
        original = self.fake

        def run(instance, args, *rest, **kw):
            args = list(map(str, args))
            code = original(instance, args, *rest, **kw)
            checked = ('render', 'consumer-storage-check') in self.trace
            step = ('storage check' if args[0] == 'helm' and self.trace[-1] == ('render', 'consumer-storage-check')
                    else 'confirmation' if checked and args[:2] == ['kubectl', 'logs'] and args[-3:] == kube.TAIL else None)
            if step is not None and step not in slowed:
                slowed.append(step)
                self.now += 3000
            return code
        self.fake = run
        self.assertEqual(0, self.run_phase())
        self.assertEqual(['storage check', 'confirmation'], slowed)
        self.assertNotIn('orchestration_deadline', [record.get('reason') for record in self.records()])

    def test_a_failed_start_read_leaves_the_repeat_uncounted_and_the_members_still_run(self):
        original = self.fake
        self.fake = lambda instance, args, *rest, **kw: self.fail_first_start_read(original, instance, list(map(str, args)), *rest, **kw)
        self.assertEqual(1, self.run_phase())
        self.assertEqual('coredns_log_unreadable', self.evidence()['outcome'])
        self.assertEqual(['complete', 'complete'], [r['outcome'] for r in self.records(1) if r['mode'].startswith('consumer-s')
                                                    or r['mode'] == 'consumer-witness'])
        # Repeat 1 is not counted, so the other four are skipped.
        self.assertEqual({'consumer_repeat_not_counted'}, {r.get('reason') for r in self.records(2)})

    def fail_first_start_read(self, original, instance, args, *rest, **kw):
        if args[:2] == ['kubectl', 'logs'] and args[-3:] == kube.TAIL and ('render', 'consumer-storage-check') in self.trace \
                and not hasattr(self, 'confirm_read'):
            self.confirm_read = True  # the confirmation's read succeeds
        elif args[:2] == ['kubectl', 'logs'] and args[-3:] == kube.TAIL and getattr(self, 'confirm_read', False) \
                and not hasattr(self, 'start_failed'):
            self.start_failed = True
            return 1
        return original(instance, args, *rest, **kw)

    # W3
    def test_a_counted_repeat_writes_the_members_counts(self):
        self.assertEqual(0, self.run_phase())
        document = self.evidence()
        self.assertEqual(('k04_dns_evidence', 1, 1, 'counted'), tuple(document[key] for key in ('dialect', 'schema_version', 'repeat', 'outcome')))
        subject, witness = document['members']['subject'], document['members']['witness']
        self.assertEqual({'pod_uid': 'uid-consumer-subject', 'unparsed': 1, 'distinct_search_names': 1,
                          'rows': [{'class': 'absolute', 'type': 'A', 'rcode': 'NOERROR', 'count': 1},
                                   {'class': 'absolute', 'type': 'AAAA', 'rcode': 'NOERROR', 'count': 1},
                                   {'class': 'other', 'type': 'A', 'rcode': 'NOERROR', 'count': 1},
                                   {'class': 'search', 'type': 'A', 'rcode': 'NXDOMAIN', 'count': 1}]}, subject)
        self.assertEqual({'pod_uid': 'uid-consumer-witness', 'unparsed': 0, 'distinct_search_names': 0, 'rows': []}, witness)

    def test_each_outcome_that_is_not_counted_skips_verify(self):
        cases = {
            'pod_ip_missing': lambda: self.addresses.update({'loadgen': None}),
            'pod_ip_shared': lambda: self.addresses.update({'loadgen': ADDRESSES['consumer-subject']}),
            'pod_ip_shared start line': lambda: self.addresses.update({'start-line': ADDRESSES['consumer-witness']}),
            'coredns_pods_changed': lambda: self.kube.pod_lists.extend([[kube.pod('a')], [kube.pod('a')], [kube.pod('b')]]),
            'coredns_log_truncated': lambda: self.kube_logs_rotate(),
        }
        for label, arrange in cases.items():
            with self.subTest(label):
                self.setUp()
                arrange()
                self.assertEqual(1, self.run_phase())
                document = self.evidence()
                self.assertEqual((label.split()[0], {'subject': None, 'witness': None}), (document['outcome'], document['members']))
                self.assertEqual(('not_attempted', 'consumer_dns_not_counted'), (self.verify()['outcome'], self.verify()['reason']))

    def kube_logs_rotate(self):
        original = self.fake

        def run(instance, args, *rest, **kw):
            args = list(map(str, args))
            if args[:2] == ['bash', 'infra/scripts/lifecycle/lifecycle.sh'] and args[2] == 'wait-job' and args[3].endswith('-loadgen'):
                code = original(instance, args, *rest, **kw)
                self.kube.logs['a'] = b'CoreDNS-1.12.1\n'  # the start read's lines are gone
                return code
            return original(instance, args, *rest, **kw)
        self.fake = run

    def test_an_evicted_member_keeps_its_reason_when_the_logs_were_truncated(self):
        self.kube_logs_rotate()
        original = self.fake
        subject = self.name('consumer-subject', 1)

        def run(instance, args, *rest, **kw):
            args = list(map(str, args))
            code = original(instance, args, *rest, **kw)
            if args[:3] == ['bash', 'infra/scripts/lifecycle/lifecycle.sh', 'collect-job'] and args[3] == subject:
                directory = self.artifacts / subject
                directory.mkdir(parents=True, exist_ok=True)
                (directory / 'pods.json').write_text(json.dumps({'items': [{'status': {'phase': 'Failed', 'reason': 'Evicted'}}]}))
            return code
        self.fake = run
        self.assertEqual(1, self.run_phase())
        self.assertEqual('consumer_pod_evicted', self.verify()['reason'])
        self.assertEqual('coredns_log_truncated', self.evidence()['outcome'])

    def test_an_exhausted_wait_keeps_its_reason_when_the_logs_were_truncated(self):
        self.kube_logs_rotate()
        original = self.fake
        subject = self.name('consumer-subject', 1)

        def run(instance, args, *rest, **kw):
            args = list(map(str, args))
            code = original(instance, args, *rest, **kw)
            exhausted = args[:3] == ['bash', 'infra/scripts/lifecycle/lifecycle.sh', 'wait-job'] and args[3] == subject
            return 124 if exhausted else code
        self.fake = run
        self.assertEqual(1, self.run_phase())
        self.assertEqual('consumer_wait_exhausted', self.verify()['reason'])
        self.assertEqual('coredns_log_truncated', self.evidence()['outcome'])

    # W7
    def test_no_dns_name_or_address_reaches_a_file_the_state_or_the_output(self):
        self.assertEqual(0, self.run_phase())
        written = [(self.artifacts / 'k04-dns' / f'r{repeat}.json').read_text() for repeat in range(1, 6)]
        for text in (*written, (self.artifacts / 'phase-status.json').read_text(), self.output.getvalue()):
            for forbidden in FORBIDDEN:
                self.assertNotIn(forbidden, text)
        self.assertEqual([], list(self.private.glob('coredns.log')))

    # W4
    def test_the_verify_value_comes_from_a_counted_file_only(self):
        self.assertEqual(0, self.run_phase())
        with patch.object(phase.Phase, 'run', side_effect=AssertionError('no command may run')):
            value = phase.Phase().values('verify', 1)['runtime']['consumer_dns_evidence']
            document = self.evidence()
            self.assertEqual({'schema_version': 1, **document['members']}, json.loads(value))
            self.assertNotIn(' ', value)
            self.assertNotIn('consumer_dns_evidence', phase.Phase().values('consumer-subject', 1)['runtime'])
            path = self.artifacts / 'k04-dns' / 'r1.json'
            changed = {'pod_ip_missing': json.dumps({**document, 'outcome': 'pod_ip_missing', 'members': {'subject': None, 'witness': None}}),
                       'another repeat': json.dumps({**document, 'repeat': 2}),
                       'a missing member key': json.dumps({**document, 'members': {'subject': {}, 'witness': {}}}),
                       'invalid JSON': '{', 'no file': None}
            for label, text in changed.items():
                with self.subTest(label):
                    path.unlink(missing_ok=True)
                    if text is not None:
                        path.write_text(text)
                    with self.assertRaises(phase.Failure):
                        phase.Phase().values('verify', 1)
                    instance = phase.Phase()
                    with contextlib.redirect_stdout(io.StringIO()):
                        self.assertIsNone(instance.render('verify', 1))
                    self.assertEqual(1, instance.render_code)


class K04CleanupTests(unittest.TestCase):
    """W5: the command `disable-dns-logging`."""

    def setUp(self):
        kube.Case.setUp(self)

    def run_command(self):
        def run(instance, args, seconds, output=None, maximum=4 * 1024 * 1024):
            return self.kube.run(list(map(str, args)), seconds, output, maximum)
        output = io.StringIO()
        with patch.object(phase.Phase, 'run', autospec=True, side_effect=run), \
                patch.dict('os.environ', {'PARCHWELL_PRIVATE_DIRECTORY': str(self.kube.private)}), \
                contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            return phase.main(['disable-dns-logging'])

    def test_each_start_state_ends_without_our_key_after_a_restart(self):
        ours = {'metadata': {'labels': {'parchwell.io/created-by': 'k04'}}, 'data': {kube.KEY: 'log\n'}}
        shared = {'metadata': {}, 'data': {kube.KEY: 'log\n', 'someone.override': 'x'}}
        for label, custom, left in (('absent', None, None), ('ours', ours, None), ('another key', shared, {'someone.override': 'x'})):
            with self.subTest(label):
                self.kube.custom, self.kube.commands = json.loads(json.dumps(custom)), []
                self.assertEqual(0, self.run_command())
                self.assertEqual(left, None if self.kube.custom is None else self.kube.custom['data'])
                self.assertIn(kube.RESTART, self.kube.commands)

    def test_a_failed_rollout_exits_1(self):
        self.kube.fail = {kube.STATUS}
        self.assertEqual(1, self.run_command())

    def test_it_takes_no_argument(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertNotEqual(0, phase.main(['disable-dns-logging', 'C0']))


class K04ConstantsTests(unittest.TestCase):
    """W6: the phases, the budget and the rehearsal's phases."""

    def test_scenarios_phases_budget_and_rehearsal(self):
        self.assertEqual({'C0': 'C0', 'C1': 'C1'}, phase.SCENARIOS['K04'])
        self.assertEqual(5372, consumer_repeat.worst_case_seconds('K04'))
        self.assertEqual((7800, 5400), consumer_repeat.budget('K04'))
        self.assertEqual((7800, 5400), consumer_repeat.budget('K04', 'C1'))
        self.assertEqual((7500, 5100), consumer_repeat.budget('K03'))
        self.assertIn('K04', consumer_repeat.EVICTION_SCENARIOS)
        rehearsal = load_rehearsal()
        runner = rehearsal.Rehearsal(phase.Phase, phase.SCENARIOS, HERE.parents[3])
        self.assertEqual(['C0', 'C1'], runner.phases('K04'))
        self.assertEqual(['C0', 'C1'], runner.phases('K03'))


def load_rehearsal():
    spec = importlib.util.spec_from_file_location('k04_run_rehearsal', HERE.parent / 'rehearsal.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


if __name__ == '__main__':
    unittest.main()
