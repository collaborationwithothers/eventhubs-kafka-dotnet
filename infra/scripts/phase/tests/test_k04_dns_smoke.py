"""Synthetic tests of the K04 DNS smoke (plan k04-dns-smoke, pull request 2, k04-smoke-script): tests S4 to S8.

The member records, pods and Job commands are those of the K03 memory smoke's scripted world, with K04 rows, pod addresses and the
`kube-system` commands answered by the rehearsal's emulated CoreDNS. Offline only; the synthetic run ID is smoke1.
"""
import contextlib
import importlib.util
import io
import json
import os
import re
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_consumer_repeat as base  # noqa: E402  (its setUp; its test class is not imported by name)
import test_k03_memory_smoke as memory  # noqa: E402  (its scripted world and runner)
import test_phase as shared  # noqa: E402

REPO = Path(__file__).resolve().parents[4]
phase = shared.phase


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, REPO / 'infra/scripts/phase' / file)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


k04 = load('k04_dns_smoke_under_test', 'k04_dns_smoke.py')
rehearsal = load('parchwell_rehearsal_for_k04_tests', 'rehearsal.py')

RUN = memory.RUN
HOST = 'eh-synthetic.servicebus.windows.net'
SEARCH = HOST + '.parchwell.svc.cluster.local'
ADDRESSES = {'subject': '10.244.0.5', 'witness': '10.244.0.6', 'loadgen': '10.244.0.7'}
REGISTRATION = {'cgroup_v2': True, 'cpu_max': '150000 100000', 'memory_max': '4294967296', 'resolv_ndots': 5,
                'resolv_search_count': 3, 'resolv_nameserver_count': 1}
SETTINGS = [(1000, 0, 0, 0), (1000, 10000, 5, 20000), (0, 10000, 5, 20000), (1000, 0, 1, 300000)]
TOP_KEYS = ['bounds', 'configuration', 'consumer_storage_access', 'coredns', 'dialect', 'run_id', 'scenario', 'schema_version',
            'source_commit', 'trials']
TRIAL_KEYS = ['dns_outcome', 'loadgen', 'members', 'outcome', 'readiness', 'reason', 'settings', 'subject_job', 'trial', 'witness_job']
MEMBER_KEYS = ['completion_receipt', 'connections', 'consumer_errors', 'container', 'dns', 'job_end', 'node', 'partition_events',
               'pauses', 'pod', 'pod_phase', 'pod_reason', 'pod_uid', 'processed', 'record_read', 'registration', 'settings']


def broker(connects, disconnects, state, source='learned', node_id=0):
    return {'source': source, 'node_id': node_id, 'state': state, 'connects': connects, 'disconnects': disconnects,
            'txidle_us': 1, 'rxidle_us': 1}


def connections(sequence, *brokers):
    return memory.line('connections', sequence, brokers=list(brokers), event_utc=memory.iso(0))


class World(memory.World):
    def __init__(self):
        super().__init__()
        self.registration = dict(REGISTRATION)
        rows = [connections(2, broker(1, 0, 'UP')), memory.line('pause', 3, event='started', pause_number=1, event_utc=memory.iso(1)),
                connections(4, broker(1, 1, 'INIT')), memory.line('pause', 5, event='ended', pause_number=1, event_utc=memory.iso(2)),
                connections(6, broker(2, 1, 'UP'))]
        self.rows = {'subject': rows, 'witness': [connections(2, broker(1, 0, 'UP'))]}

    def registration_of(self, number, role, now):
        found = super().registration_of(number, role, now)
        ttl, idle = SETTINGS[number - 1][:2] if role == 'subject' else (1000, 0)
        found['effective_settings'] = {'broker.address.ttl': str(ttl), 'connections.max.idle.ms': str(idle), 'bootstrap.servers': HOST}
        return found


class SmokeFake(memory.SmokeFake):
    """The K03 fake plus pod addresses and the `kube-system` commands."""

    def __init__(self, test):
        super().__init__(test)
        self.coredns = rehearsal.EmulatedCoreDns()
        self.queries_at_apply = lambda number, role: [(HOST, 2), (SEARCH, 3), ('login.example', 1)]
        self.address_of = lambda role: ADDRESSES[role]
        self.log_hook = lambda instance: None  # called before each log read
        self.log_fails = lambda instance: False

    def __call__(self, instance, args, seconds, output=None, maximum=4 * 1024 * 1024):
        args = list(map(str, args))
        if args[-3:] == ['-n', 'kube-system', '--request-timeout=30s']:
            self.calls.append((tuple(args), seconds, self.test.now))
            if args[1] == 'logs':
                self.log_hook(self)
                if self.log_fails(self):
                    return 1
            code, content = self.coredns.command(args)
            if output is not None:
                Path(output).write_bytes(content)
            return code
        if args[:3] == ['kubectl', 'get', 'pods'] and args[6].endswith('-loadgen'):
            self.calls.append((tuple(args), seconds, self.test.now))
            address = self.address_of('loadgen')
            status = {} if address is None else {'podIP': address}
            Path(output).write_bytes(json.dumps({'items': [{'status': status}]}).encode())
            return 0
        code = super().__call__(instance, args, seconds, output, maximum)
        if args[:3] == ['kubectl', 'get', 'pods'] and str(output).endswith('-pods.json') and not Path(output).name.startswith('confirm-'):
            listed = json.loads(Path(output).read_text())
            address = self.address_of(args[6].rsplit('-', 1)[1])
            for item in listed['items']:
                if address is not None:
                    item['status']['podIP'] = address
            Path(output).write_text(json.dumps(listed))
        if args[:2] == ['kubectl', 'apply']:
            found = re.search(r'-r([0-9])-consumer-(subject|witness)\.yaml$', args[3])
            if found:
                number, role = int(found.group(1)), found.group(2)
                for name, count in self.queries_at_apply(number, role):
                    self.coredns.query(ADDRESSES[role], name, count)
        elif args[:2] == ['kubectl', 'logs'] and '-storage-check-' in args[2]:
            self.coredns.query('10.244.0.99', 'synthetic.blob.core.windows.net', 1)
        return code


class SmokeTestCase(unittest.TestCase):
    def setUp(self):
        base.ConsumerRepeatTests.setUp(self)
        state = json.loads((self.private / 'phase.json').read_text())
        state.update(run_id=RUN, scenario='K04', phase='C0', configuration='C0')
        (self.private / 'phase.json').write_text(json.dumps(state))
        os.environ['PARCHWELL_SCENARIO'] = 'K04'
        self.run_id = RUN
        self.world = World()
        self.fake = SmokeFake(self)
        self.smoke = k04.Smoke(phase.Phase(), phase.Failure)

    main = memory.SmokeTestCase.main
    sleep = memory.SmokeTestCase.sleep
    utc = memory.SmokeTestCase.utc

    def mocked(self):
        stack = contextlib.ExitStack()
        stack.enter_context(patch.object(phase.Phase, 'run', autospec=True, side_effect=self.fake))
        stack.enter_context(patch.object(phase.Phase, 'sleep', side_effect=self.sleep))
        stack.enter_context(patch('time.monotonic', side_effect=lambda: self.now))
        stack.enter_context(patch.object(k04.Smoke, 'utcnow', side_effect=self.utc))
        return stack

    def call(self, function):
        with self.mocked(), contextlib.redirect_stdout(io.StringIO()):
            return function()

    def run_smoke(self):
        return self.call(self.smoke.run)

    def evidence(self):
        self.assertEqual(0, self.call(self.smoke.collect))
        return json.loads((self.artifacts / 'k04-dns-smoke' / 'k04-dns-smoke.json').read_text())


class RunTests(SmokeTestCase):
    def test_s4_each_trial_renders_the_subject_with_its_row_and_the_witness_with_none(self):
        self.assertEqual(0, self.run_smoke())
        found = []
        for args, _, _ in self.fake.calls:
            if args[0] == 'helm':
                runtime = json.loads(Path(args[-1]).read_text())['runtime']
                if runtime['mode'] in ('consumer-subject', 'consumer-witness'):
                    reconnect = runtime.get('consumer_reconnect')
                    found.append((runtime['mode'], runtime['repeat'], None if reconnect is None else tuple(
                        reconnect[key] for key in ('broker_address_ttl_ms', 'connections_max_idle_ms', 'pause_count', 'pause_ms'))))
        self.assertEqual([item for number, row in enumerate(SETTINGS, 1)
                          for item in (('consumer-subject', number, row), ('consumer-witness', number, None))], found)

    def test_s7_the_evidence_has_the_plans_keys_and_no_name_or_address(self):
        self.assertEqual(0, self.run_smoke())
        document = self.evidence()
        self.assertEqual(TOP_KEYS, sorted(document))
        self.assertEqual(('k04_dns_smoke', 1, 'K04', 'C0'),
                         tuple(document[key] for key in ('dialect', 'schema_version', 'scenario', 'configuration')))
        self.assertEqual(['agent_config_present', 'confirmed', 'custom_state', 'image_tags', 'log_bytes', 'permissions', 'pod_count',
                          'restart_completed'], sorted(document['coredns']))
        self.assertEqual((True, True, 1), tuple(document['coredns'][key] for key in ('confirmed', 'restart_completed', 'pod_count')))
        self.assertGreater(document['coredns']['log_bytes'], 0)
        self.assertEqual([1, 2, 3, 4], [trial['trial'] for trial in document['trials']])
        for number, trial in enumerate(document['trials'], 1):
            self.assertEqual(TRIAL_KEYS, sorted(trial))
            self.assertEqual(('observed', None, 'counted'), (trial['outcome'], trial['reason'], trial['dns_outcome']))
            self.assertEqual(list(SETTINGS[number - 1]), [trial['settings'][key] for key in k04.SETTING_KEYS])
            for role in ('subject', 'witness'):
                member = trial['members'][role]
                self.assertEqual(MEMBER_KEYS, sorted(member))
                self.assertEqual(REGISTRATION, member['registration'])
                self.assertEqual({'event_hubs': 5, 'other': 1, 'unparsed': 0, 'distinct_search_names': 1},
                                 {key: member['dns'][key] for key in ('event_hubs', 'other', 'unparsed', 'distinct_search_names')})
            subject = trial['members']['subject']
            self.assertEqual({'started': 1, 'ended': 1}, subject['pauses'])
            self.assertEqual({'broker_address_ttl': str(SETTINGS[number - 1][0]), 'connections_max_idle': str(SETTINGS[number - 1][1])},
                             subject['settings'])
            self.assertEqual({'reports': 3, 'handles': [{'source': 'learned', 'node_id': 0, 'connects': 2, 'disconnects': 1,
                                                         'reconnects': 1, 'last_state': 'UP'}]}, subject['connections'])
        text = json.dumps(document)
        for name in ('servicebus', 'cluster.local', 'microsoftonline', 'login.example', 'blob.core', '10.244'):
            self.assertNotIn(name, text)

    def test_the_two_log_reads_surround_each_trial_and_earlier_lines_are_not_counted(self):
        for _ in range(10):  # lines from the member's address before the first start read
            self.fake.coredns.query(ADDRESSES['subject'], HOST, 1)
        self.assertEqual(0, self.run_smoke())
        trials = self.evidence()['trials']
        self.assertEqual([5] * 4, [trial['members']['subject']['dns']['event_hubs'] for trial in trials])

    def outcomes(self):
        code = self.run_smoke()
        trials = self.evidence()['trials']
        for trial in trials:
            for member in trial['members'].values():
                self.assertEqual(trial['dns_outcome'] != 'counted', member['dns'] is None)
        return code, [trial['dns_outcome'] for trial in trials]

    def test_s8_a_missing_address_of_a_member_or_the_load_generator(self):
        for role in ('subject', 'witness', 'loadgen'):
            with self.subTest(role=role):
                self.fake.address_of = lambda name, role=role: None if name == role else ADDRESSES[name]
                self.assertEqual((1, ['pod_ip_missing'] * 4), self.outcomes())

    def test_s8_a_shared_address(self):
        for role, other in (('witness', 'subject'), ('loadgen', 'subject'), ('loadgen', 'witness')):
            with self.subTest(role=role, other=other):
                self.fake.address_of = lambda name, role=role, other=other: ADDRESSES[other if name == role else name]
                self.assertEqual((1, ['pod_ip_shared'] * 4), self.outcomes())

    def test_s8_a_failed_log_read_in_a_trial_is_unreadable_and_the_trial_still_runs(self):
        reads = []
        self.fake.log_fails = lambda fake: reads.append(1) or len(reads) == 2  # the first trial's start read, after the confirmation
        code, outcomes = self.outcomes()
        self.assertEqual((1, ['coredns_log_unreadable', 'counted', 'counted', 'counted']), (code, outcomes))

    def test_s8_an_end_read_that_lost_its_first_line_is_truncated(self):
        reads = []

        def rotate(fake):
            reads.append(1)
            if len(reads) == 3:  # the first trial's end read
                fake.coredns.log = fake.coredns.log.split('\n', 1)[1]

        self.fake.log_hook = rotate
        code, outcomes = self.outcomes()
        self.assertEqual((1, 'coredns_log_truncated'), (code, outcomes[0]))

    def test_s8_a_log_without_the_version_line_is_truncated(self):
        self.fake.coredns.log = self.fake.coredns.log.replace('CoreDNS-1.12.1\n', '')
        self.assertEqual((1, ['coredns_log_truncated'] * 4), self.outcomes())

    def test_s8_a_replaced_coredns_pod(self):
        def replace(fake):
            pod = rehearsal.COREDNS_POD['metadata']
            self.addCleanup(pod.__setitem__, 'uid', pod['uid'])
            fake.coredns.log_reads = getattr(fake.coredns, 'log_reads', 0) + 1
            if fake.coredns.log_reads == 1:
                pod['uid'] = 'replaced'

        self.fake.log_hook = replace
        original = rehearsal.COREDNS_POD['metadata']['uid']
        try:
            self.assertEqual((1, ['coredns_pods_changed'] * 4), self.outcomes())
        finally:
            rehearsal.COREDNS_POD['metadata']['uid'] = original

    def test_a_storage_check_that_never_succeeds_stops_all_trials(self):
        for attempt in range(1, 41):
            job = phase.job_name(RUN, 'C0', 'consumer-storage-check', attempt)
            self.fake.responses[('bash', memory.LIFECYCLE, 'wait-job', job, '120')] = (1, '')
        self.assertEqual(1, self.run_smoke())
        document = self.evidence()
        self.assertEqual(['consumer_storage_access_not_ready'] * 4, [trial['reason'] for trial in document['trials']])
        self.assertIs(False, document['coredns']['confirmed'])

    def test_logging_that_is_never_seen_stops_all_trials(self):
        self.fake.log_fails = lambda fake: True
        self.assertEqual(1, self.run_smoke())
        self.assertEqual(['query_logging_not_confirmed'] * 4, [trial['reason'] for trial in self.evidence()['trials']])

    def test_s3_a_failed_restart_runs_no_trial_and_cleanup_removes_the_key(self):
        command = self.fake.coredns.command
        self.fake.coredns.command = lambda args: (1, b'') if args[1:4] == ['rollout', 'status', 'deployment/coredns'] else command(args)
        self.assertEqual(1, self.run_smoke())
        self.assertEqual(['coredns_restart_failed'] * 4, [trial['reason'] for trial in self.evidence()['trials']])
        self.assertEqual([], [call for call in self.fake.calls if call[0][0] == 'helm'])
        self.assertIsNotNone(self.fake.coredns.configmap)
        self.fake.coredns.command = command
        self.assertEqual(0, self.call(self.smoke.cleanup))
        self.assertIsNone(self.fake.coredns.configmap)

    def test_the_fourth_trial_that_no_longer_fits_the_budget_is_not_attempted(self):
        self.assertEqual(4530, k04.TRIAL_WORST_CASE_SECONDS)
        self.assertEqual(16200, k04.RUN_BUDGET_SECONDS)
        trial = self.smoke.trial

        def slow(number, phase_document):
            found = trial(number, phase_document)
            self.now += 4000
            return found

        self.smoke.trial = slow
        self.assertEqual(1, self.run_smoke())
        self.assertEqual([None, None, None, 'run_budget_exhausted'], [item['reason'] for item in self.evidence()['trials']])

    def test_a_trial_adds_only_the_load_generators_pod_list(self):
        self.assertEqual(0, self.run_smoke())
        listed = [args[6].removeprefix('job-name=') for args, _, _ in self.fake.calls if args[:3] == ('kubectl', 'get', 'pods') and '-n' == args[3] and args[4] == 'parchwell']
        first = [job for job in listed if '-r1-' in job]
        # Each member twice, as in the K02 smoke (step 3 and the check after its Job is deleted), and the load generator once.
        self.assertEqual(['consumer-subject'] * 2 + ['consumer-witness'] * 2 + ['loadgen'], sorted(job.split('-r1-')[1] for job in first))

    def test_log_bytes_stays_null_when_no_log_was_read(self):
        self.smoke.save_block('coredns', {'log_bytes': None})
        self.smoke.note_log_bytes({})
        self.assertIsNone(self.smoke.p.state()['k04_dns_smoke']['coredns']['log_bytes'])
        self.smoke.note_log_bytes({'uid': b''})
        self.assertEqual(0, self.smoke.p.state()['k04_dns_smoke']['coredns']['log_bytes'])

    def test_collect_without_a_run_and_the_commands(self):
        document = self.evidence()
        self.assertEqual(['run_not_started'] * 4, [trial['reason'] for trial in document['trials']])
        self.assertIsNone(document['consumer_storage_access'])
        self.assertIsNone(document['coredns']['permissions'])

    def test_prepare_writes_k04_c0_with_the_k04s_prefix(self):
        os.environ['GITHUB_RUN_ID'] = '123'
        os.environ['GITHUB_RUN_ATTEMPT'] = '1'
        self.assertEqual(0, self.main('prepare-k04-dns-smoke'))
        exported = dict(entry.split('=', 1) for entry in (self.root / 'env').read_text().splitlines())
        state = json.loads((Path(exported['PARCHWELL_PRIVATE_DIRECTORY']) / 'phase.json').read_text())
        self.assertEqual(('K04', 'C0', 'C0', 'k04s-123-1', 'k04_dns_smoke', 'smoke'),
                         tuple(state[key] for key in ('scenario', 'phase', 'configuration', 'run_id', 'purpose', 'run_kind')))

    def test_cleanup_needs_no_phase_file(self):
        (self.private / 'phase.json').unlink()
        with patch.object(phase.Phase, 'run', autospec=True, side_effect=self.fake):
            self.assertEqual(0, self.main('cleanup-k04-dns-smoke'))


class ReconnectTests(unittest.TestCase):
    CASES = (
        ([(1, 0, 'UP'), (1, 1, 'INIT'), (2, 1, 'UP')], 1),
        ([(1, 0, 'UP'), (2, 1, 'UP')], 1),
        ([(1, 0, 'UP'), (1, 1, 'INIT')], 0),
        ([(1, 0, 'UP'), (1, 1, 'INIT'), (2, 1, 'CONNECT')], 0),
        ([(1, 0, 'UP'), (4, 1, 'UP')], 1),
        ([(1, 0, 'UP'), (1, 1, 'INIT'), (2, 1, 'CONNECT'), (3, 1, 'UP')], 1),
        ([(1, 0, 'UP'), (3, 2, 'INIT')], 0),
        ([(1, 0, 'UP'), (3, 2, 'UP')], 1),
        ([(1, 0, 'UP'), (2, 2, 'DOWN')], 0),
        ([(1, 1, 'DOWN'), (2, 1, 'UP')], 0),
        ([(2, 0, 'UP')], 0),
        ([(1, 0, 'UP'), (1, 1, 'UP')], None),
    )

    def test_s5_the_reconnect_rule(self):
        for reports, expected in self.CASES:
            with self.subTest(reports=reports):
                self.assertEqual(expected, k04.reconnects([{'connects': c, 'disconnects': d, 'state': s} for c, d, s in reports]))

    def test_s5_a_null_or_falling_counter_is_unknown(self):
        for reports in ([(None, 0, 'UP')], [(1, None, 'UP')], [(2, 1, 'UP'), (1, 1, 'UP')], [(2, 1, 'UP'), (3, 0, 'UP')]):
            with self.subTest(reports=reports):
                self.assertIsNone(k04.reconnects([{'connects': c, 'disconnects': d, 'state': s} for c, d, s in reports]))

    def test_handles_are_kept_apart_and_only_safe_words_are_kept(self):
        rows = [{'row_sequence': 2, 'brokers': [broker(1, 0, 'UP', 'logical', -1), broker(1, 0, 'UP')]},
                {'row_sequence': 1, 'brokers': [broker(1, 0, HOST, HOST, -1)]}]
        found = k04.connection_fields(rows)
        self.assertEqual(2, found['reports'])
        self.assertEqual([None, 'learned', 'logical'], [handle['source'] for handle in found['handles']])
        self.assertNotIn(HOST, json.dumps(found))


class ParseTests(unittest.TestCase):
    def found(self):
        return {key: [] for key in ('events', 'errors', 'resource', 'processed', 'pauses', 'connections')}

    def test_a_bad_row_is_refused(self):
        bad = [memory.line('pause', 1, event='paused'), memory.line('pause', 'x', event='started'),
               memory.line('connections', 1, brokers={}), memory.line('connections', 1, brokers=[{'connects': '1'}]),
               memory.line('connections', 1, brokers=[{'state': 1}]), 'not json\n']
        for row in bad:
            with self.subTest(row=row), self.assertRaises(ValueError):
                k04.parse_rows(row.encode(), shared.phase.strict_json, self.found())

    def test_rows_of_each_kind_are_kept(self):
        found = self.found()
        rows = connections(1, broker(1, 0, 'UP')) + memory.line('pause', 2, event='started') + memory.processed(
            3, '2026-12-25T00:00:00Z', '2026-12-25T00:00:01Z')
        k04.parse_rows(rows.encode(), shared.phase.strict_json, found)
        self.assertEqual((1, 1, 1), (len(found['connections']), len(found['pauses']), len(found['processed'])))


class OutcomeTests(unittest.TestCase):
    def test_the_log_causes_come_first_and_in_the_plans_order(self):
        self.assertEqual('coredns_pods_changed', k04.dns_outcome(
            {'coredns_log_unreadable', 'coredns_pods_changed', 'coredns_log_truncated'}, {}, {}, {}))
        self.assertEqual('coredns_log_truncated', k04.dns_outcome(
            {'coredns_log_unreadable'}, {'a': b'one\ntwo'}, {'a': b'two\n'}, {}))
        self.assertEqual('pod_ip_missing', k04.dns_outcome(set(), {'a': b'one\npart'}, {'a': b'one\n'}, {}))


if __name__ == '__main__':
    unittest.main()
