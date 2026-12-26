"""Synthetic tests of CoreDNS query logging for K04 (plan k04-dns-smoke 3B.4 and 3B.5; tests S1, S2, S3 and S6).

A scripted `kube-system` answers the kubectl commands and records each one. Offline only; the clock is fake.
"""
import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

PHASE_DIRECTORY = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('coredns_logging_under_test', PHASE_DIRECTORY / 'coredns_logging.py')
dns = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = dns
SPEC.loader.exec_module(dns)

KEY = 'parchwell-k04.override'
TAIL = ['-n', 'kube-system', '--request-timeout=30s']
HEAD = b'maxprocs: Leaving GOMAXPROCS=2: CPU quota undefined\n[WARNING] No files matching import glob pattern\nCoreDNS-1.12.1\n'
HOST = 'ns.servicebus.windows.net'
QUESTIONS = ['get configmaps', 'create configmaps', 'patch configmaps', 'delete configmaps', 'get deployments.apps',
             'patch deployments.apps', 'list pods', 'get pods --subresource=log']
CAN_I = [f'auth can-i {question}' for question in QUESTIONS]
AGENT = 'get configmap container-azm-ms-agentconfig --ignore-not-found -o json'
CUSTOM = 'get configmap coredns-custom --ignore-not-found -o json'
RESTART = 'rollout restart deployment/coredns'
STATUS = 'rollout status deployment/coredns --timeout=180s'
PODS = 'get pods -l k8s-app=kube-dns -o json'
PATCH_ADD = 'patch configmap coredns-custom --type=merge -p {"data": {"parchwell-k04.override": "log\\n"}}'
PATCH_REMOVE = 'patch configmap coredns-custom --type=merge -p {"data": {"parchwell-k04.override": null}}'
DELETE = 'delete configmap coredns-custom --ignore-not-found'
WRITE_WORDS = ('create -f', 'patch', 'delete', 'rollout restart')


def pod(name, deleting=False, image='mcr.microsoft.com/oss/v2/kubernetes/coredns:v1.12.1-2'):
    metadata = {'name': name, 'uid': 'uid-' + name}
    if deleting:
        metadata['deletionTimestamp'] = '2026-12-25T00:00:00Z'
    return {'metadata': metadata, 'spec': {'containers': [{'name': 'coredns', 'image': image}]}}


class Kube:
    """The `p` that coredns_logging runs its commands through: one ConfigMap, the CoreDNS pods and their logs."""

    def __init__(self, private):
        self.private = private
        self.command_deadline = None
        self.now = 1000.0
        self.commands = []
        self.custom = None
        self.agent = None
        self.answers = {}
        self.fail = set()  # command prefixes that exit 1
        self.pod_lists = []  # successive answers of the pod list; the last one repeats
        self.logs = {'a': HEAD}
        self.keep_key = False

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds

    def run(self, args, seconds, output=None, maximum=4 * 1024 * 1024):
        assert args[0] == 'kubectl' and args[-3:] == TAIL, args
        words = args[1:-3]
        text = ' '.join(words)
        if words[0] == 'create':
            text = 'create -f'
        self.commands.append(text)
        if any(text.startswith(prefix) for prefix in self.fail):
            return 1
        content, code = b'', 0
        if words[:2] == ['auth', 'can-i']:
            answer = self.answers.get(' '.join(words[2:]), 'yes')
            content, code = answer.encode() + b'\n', 0 if answer == 'yes' else 1
        elif text == AGENT:
            content = b'' if self.agent is None else json.dumps(self.agent).encode()
        elif text == CUSTOM:
            content = b'' if self.custom is None else json.dumps(self.custom).encode()
        elif text == 'create -f':
            self.custom = json.loads(Path(words[2]).read_text())
        elif words[0] == 'patch':
            data = dict(self.custom.get('data') or {})
            for key, value in json.loads(words[5])['data'].items():
                if value is None and not self.keep_key:
                    data.pop(key, None)
                elif value is not None:
                    data[key] = value
            self.custom = dict(self.custom, data=data)
        elif text == DELETE:
            if not self.keep_key:
                self.custom = None
        elif text == PODS:
            pods = self.pod_lists.pop(0) if len(self.pod_lists) > 1 else (self.pod_lists[0] if self.pod_lists else [pod('a')])
            content = json.dumps({'items': pods}).encode()
        elif words[0] == 'logs':
            content = self.logs[words[1]]
        if output is not None:
            Path(output).write_bytes(content)
        return code


class Case(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.kube = Kube(Path(temporary.name))
        self.dns = dns.CoreDNS(self.kube, json.loads, self.kube.monotonic, self.kube.sleep)

    def disable(self):
        with contextlib.redirect_stdout(io.StringIO()):
            return self.dns.disable()


class EnableTests(Case):
    def writes(self):
        return [command for command in self.kube.commands if command.startswith(WRITE_WORDS)]

    def test_s1_enable_runs_the_steps_in_order_and_records_them(self):
        reason, record, pods = self.dns.enable()
        self.assertIsNone(reason)
        self.assertEqual([*CAN_I, AGENT, CUSTOM, 'create -f', RESTART, STATUS, PODS], self.kube.commands)
        self.assertEqual({'apiVersion': 'v1', 'kind': 'ConfigMap',
                          'metadata': {'name': 'coredns-custom', 'labels': {'parchwell.io/created-by': 'k04'}}, 'data': {KEY: 'log\n'}},
                         self.kube.custom)
        self.assertEqual([('a', 'uid-a')], pods)
        self.assertEqual(8, len(record['permissions']))
        self.assertEqual({'yes'}, set(record['permissions'].values()))
        self.assertEqual((False, 'absent', True, 1, ['v1.12.1-2']),
                         tuple(record[key] for key in ('agent_config_present', 'custom_state', 'restart_completed', 'pod_count', 'image_tags')))

    def test_s1_a_refused_permission_stops_after_all_eight_questions_and_writes_nothing(self):
        for question in QUESTIONS:
            with self.subTest(question=question):
                self.kube.commands.clear()
                self.kube.answers = {question: 'no'}
                reason, record, pods = self.dns.enable()
                self.assertEqual(('coredns_not_permitted', []), (reason, pods))
                self.assertEqual(CAN_I, self.kube.commands)
                self.assertEqual(1, sum(1 for answer in record['permissions'].values() if answer == 'no'))

    def test_s1_an_unanswered_permission_stops(self):
        self.kube.fail = {'auth can-i list pods'}
        reason, record, _ = self.dns.enable()
        self.assertEqual('coredns_not_permitted', reason)
        self.assertIsNone(record['permissions']['list_pods'])
        self.assertEqual([], self.writes())

    def test_s1_a_configured_log_agent_stops_and_writes_nothing(self):
        self.kube.agent = {'metadata': {'name': 'container-azm-ms-agentconfig'}, 'data': {}}
        reason, record, _ = self.dns.enable()
        self.assertEqual(('log_agent_configured', True), (reason, record['agent_config_present']))
        self.assertEqual([*CAN_I, AGENT], self.kube.commands)

    def test_s1_a_coredns_custom_in_use_stops_and_changes_nothing(self):
        for data in ({'other.override': 'x'}, {'other.override': 'x', KEY: 'log\n'}):
            with self.subTest(data=data):
                self.kube.commands.clear()
                self.kube.custom = {'metadata': {'name': 'coredns-custom'}, 'data': dict(data)}
                reason, record, _ = self.dns.enable()
                self.assertEqual(('coredns_custom_in_use', 'in_use'), (reason, record['custom_state']))
                self.assertEqual([*CAN_I, AGENT, CUSTOM], self.kube.commands)
                self.assertEqual(data, self.kube.custom['data'])

    def test_s1_binary_data_counts_as_another_key(self):
        self.kube.custom = {'metadata': {'name': 'coredns-custom'}, 'binaryData': {'x': 'eA=='}}
        self.assertEqual('coredns_custom_in_use', self.dns.enable()[0])

    def test_s1_an_existing_empty_or_own_configmap_is_patched(self):
        for custom, state in (({'metadata': {}}, 'empty'), ({'metadata': {}, 'data': {}}, 'empty'),
                              ({'metadata': {}, 'data': {KEY: 'log\n'}}, 'ours')):
            with self.subTest(custom=custom):
                self.kube.commands.clear()
                self.kube.custom = custom
                reason, record, _ = self.dns.enable()
                self.assertEqual((None, state), (reason, record['custom_state']))
                self.assertEqual([PATCH_ADD], [command for command in self.kube.commands if command.startswith(('create', 'patch'))])

    def test_s1_a_failed_read_or_write_stops_before_the_next_step(self):
        for failing, last in (('get configmap container', AGENT), ('get configmap coredns-custom', CUSTOM), ('create -f', 'create -f')):
            with self.subTest(failing=failing):
                self.kube.commands.clear()
                self.kube.custom = None
                self.kube.fail = {failing}
                self.assertEqual('coredns_command_failed', self.dns.enable()[0])
                self.assertEqual(last, self.kube.commands[-1])

    def test_s1_a_failed_restart_or_rollout_stops(self):
        for failing, last in (('rollout restart', RESTART), ('rollout status', STATUS)):
            with self.subTest(failing=failing):
                self.kube.commands.clear()
                self.kube.custom = None
                self.kube.fail = {failing}
                reason, record, _ = self.dns.enable()
                self.assertEqual(('coredns_restart_failed', False), (reason, record['restart_completed']))
                steps = [*CAN_I, AGENT, CUSTOM, 'create -f', RESTART, STATUS]
                self.assertEqual(steps[:steps.index(last) + 1], self.kube.commands)

    def test_s2_an_old_pod_that_ends_after_two_lists_is_not_recorded(self):
        ending = [pod('a'), pod('old', deleting=True)]
        self.kube.pod_lists = [ending, ending, [pod('a')]]
        started = self.kube.now
        reason, record, pods = self.dns.enable()
        self.assertEqual((None, [('a', 'uid-a')], 1, 10.0), (reason, pods, record['pod_count'], self.kube.now - started))

    def test_s2_a_pod_still_ending_at_120_seconds_fails_the_restart(self):
        self.kube.pod_lists = [[pod('a'), pod('old', deleting=True)]]
        started = self.kube.now
        self.assertEqual('coredns_restart_failed', self.dns.enable()[0])
        self.assertEqual(120.0, self.kube.now - started)
        self.assertEqual([*CAN_I, AGENT, CUSTOM, 'create -f', RESTART, STATUS, *[PODS] * 25], self.kube.commands)

    def test_an_empty_pod_list_fails_the_restart(self):
        self.kube.pod_lists = [[]]
        self.assertEqual('coredns_restart_failed', self.dns.enable()[0])
        self.assertEqual([*CAN_I, AGENT, CUSTOM, 'create -f', RESTART, STATUS, PODS], self.kube.commands)

    def test_a_refusal_with_a_reason_is_recorded_as_no(self):
        self.kube.answers = {'list pods': 'no - no RBAC policy matched'}
        reason, record, _ = self.dns.enable()
        self.assertEqual(('coredns_not_permitted', 'no'), (reason, record['permissions']['list_pods']))

    def test_the_polls_stop_when_the_deadline_is_near(self):
        self.kube.pod_lists = [[pod('a'), pod('old', deleting=True)]]
        started = self.kube.now
        self.kube.command_deadline = started + 12
        self.assertIsNone(self.dns.settled_pods())
        self.assertEqual(10.0, self.kube.now - started)
        self.assertEqual(3, self.kube.commands.count(PODS))
        started = self.kube.now
        self.kube.command_deadline = started + 12
        self.assertFalse(self.dns.confirm([('a', 'uid-a')]))
        self.assertEqual(10.0, self.kube.now - started)

    def test_the_deadline_is_600_seconds_while_enabling_and_restored_after(self):
        seen = []
        run = self.kube.run
        self.kube.run = lambda *args, **options: seen.append(self.kube.command_deadline) or run(*args, **options)
        self.dns.enable()
        self.assertEqual({1600.0}, set(seen))
        self.assertIsNone(self.kube.command_deadline)

    def test_confirm_waits_for_a_query_line_for_at_most_60_seconds(self):
        started = self.kube.now
        self.assertFalse(self.dns.confirm([('a', 'uid-a')]))
        self.assertEqual(55.0, self.kube.now - started)  # within 60 s: Phase.run refuses a command in the last 5 s
        self.kube.logs['a'] = HEAD + query('10.244.0.9', 'x.example.')
        self.assertTrue(self.dns.confirm([('a', 'uid-a')]))


class DisableTests(Case):
    ALWAYS = [RESTART, STATUS, CUSTOM]

    def test_s2_absent_still_restarts(self):
        self.assertEqual(0, self.disable())
        self.assertEqual([CUSTOM, *self.ALWAYS], self.kube.commands)

    def test_s2_our_key_without_our_label_is_patched_out(self):
        self.kube.custom = {'metadata': {'name': 'coredns-custom'}, 'data': {KEY: 'log\n'}}
        self.assertEqual(0, self.disable())
        self.assertEqual([CUSTOM, PATCH_REMOVE, *self.ALWAYS], self.kube.commands)
        self.assertEqual({}, self.kube.custom['data'])

    def test_s2_our_configmap_is_deleted(self):
        self.kube.custom = {'metadata': {'labels': {'parchwell.io/created-by': 'k04'}}, 'data': {KEY: 'log\n'}}
        self.assertEqual(0, self.disable())
        self.assertEqual([CUSTOM, DELETE, *self.ALWAYS], self.kube.commands)
        self.assertIsNone(self.kube.custom)

    def test_s2_s3_another_key_is_kept(self):
        self.kube.custom = {'metadata': {}, 'data': {'other.override': 'x', KEY: 'log\n'}}
        self.assertEqual(0, self.disable())
        self.assertEqual({'other.override': 'x'}, self.kube.custom['data'])

    def test_s2_a_key_still_present_exits_1(self):
        self.kube.custom = {'metadata': {}, 'data': {KEY: 'log\n'}}
        self.kube.keep_key = True
        self.assertEqual(1, self.disable())

    def test_s2_a_failed_rollout_exits_1(self):
        for failing in ('rollout restart', 'rollout status'):
            with self.subTest(failing=failing):
                self.kube.fail = {failing}
                self.assertEqual(1, self.disable())

    def test_s2_a_failed_read_restarts_and_exits_1(self):
        self.kube.fail = {'get configmap'}
        self.assertEqual(1, self.disable())
        self.assertIn(RESTART, self.kube.commands)


class ReadTests(Case):
    PODS = [('a', 'uid-a')]

    def causes(self):
        return self.dns.read(self.PODS)[0]

    def test_s8_a_log_that_opens_with_other_lines_before_the_version_is_complete(self):
        self.assertEqual(set(), self.causes())

    def test_s8_a_log_without_the_version_line_is_truncated(self):
        self.kube.logs['a'] = HEAD.replace(b'CoreDNS-1.12.1\n', b'')
        self.assertEqual({'coredns_log_truncated'}, self.causes())

    def test_s8_other_or_ending_pods_are_a_change(self):
        for listed in ([pod('a'), pod('b')], [pod('b')], [pod('a', deleting=True)]):
            with self.subTest(listed=listed):
                self.kube.pod_lists = [listed]
                self.assertEqual({'coredns_pods_changed'}, self.causes())

    def test_s8_a_failed_list_or_log_read_is_unreadable(self):
        for failing in ('get pods', 'logs a'):
            with self.subTest(failing=failing):
                self.kube.fail = {failing}
                self.assertEqual({'coredns_log_unreadable'}, self.causes())


def query(address, name, query_type='A', prefix='[INFO] ', rcode='NOERROR', number=1):
    return (f'{prefix}{address}:4{number:04d} - {number} "{query_type} IN {name} udp 54 false 512" {rcode} qr,rd,ra 106 '
            '0.000123s\n').encode()


class CountTests(unittest.TestCase):
    def test_s6_only_the_members_address_counts_and_classes_follow_the_names(self):
        member = '10.244.0.5'
        lines = [query(member, HOST + '.'), query(member, HOST + '.', 'AAAA', prefix=''),
                 query(member, HOST + '.svc.cluster.local.', rcode='NXDOMAIN'), query(member, 'login.microsoftonline.com.'),
                 query('10.244.0.50', HOST + '.'), f'[ERROR] plugin/errors: {member}:53 something\n'.encode()]
        found = dns.count_queries([line.rstrip(b'\n') for line in lines], member, HOST)
        self.assertEqual((3, 1, 1, 1), tuple(found[key] for key in ('event_hubs', 'other', 'unparsed', 'distinct_search_names')))
        self.assertEqual([('absolute', 'A', 'NOERROR', 1), ('absolute', 'AAAA', 'NOERROR', 1), ('other', 'A', 'NOERROR', 1),
                          ('search', 'A', 'NXDOMAIN', 1)],
                         [(row['class'], row['type'], row['rcode'], row['count']) for row in found['rows']])
        self.assertNotIn('servicebus', json.dumps(found))

    def test_s6_a_query_that_got_no_response_counts_with_its_dash_response_code(self):
        line = f'[INFO] 10.244.0.5:43211 - 1234 "A IN {HOST}. udp 54 false 512" - - 0 2.000963275s'.encode()
        found = dns.count_queries([line], '10.244.0.5', HOST)
        self.assertEqual((1, 0, [{'class': 'absolute', 'type': 'A', 'rcode': '-', 'count': 1}]),
                         (found['event_hubs'], found['unparsed'], found['rows']))

    def test_s6_the_host_alone_or_a_longer_label_is_not_a_search_name(self):
        lines = [query('10.244.0.5', 'x' + HOST + '.'), query('10.244.0.5', HOST.upper() + '.')]
        found = dns.count_queries([line.rstrip(b'\n') for line in lines], '10.244.0.5', HOST)
        self.assertEqual((1, 1, 0), (found['event_hubs'], found['other'], found['distinct_search_names']))

    def test_the_image_tag_drops_the_registry(self):
        self.assertEqual('v1.12.1', dns.image_tag(pod('a', image='registry.example:5000/coredns:v1.12.1@sha256:' + 'a' * 64)))
        self.assertIsNone(dns.image_tag(pod('a', image='registry.example:5000/coredns')))


class OutcomeTests(unittest.TestCase):
    ADDRESSES = {'subject': '10.244.0.1', 'witness': '10.244.0.2', 'loadgen': '10.244.0.3', 'start_line': '10.244.0.4'}

    def test_the_log_causes_come_first_and_in_the_plans_order(self):
        self.assertEqual('coredns_pods_changed', dns.dns_outcome(
            {'coredns_log_unreadable', 'coredns_pods_changed', 'coredns_log_truncated'}, {}, {}, {}))
        self.assertEqual('coredns_log_truncated', dns.dns_outcome(
            {'coredns_log_unreadable'}, {'a': b'one\ntwo'}, {'a': b'two\n'}, {}))
        # Only the start read's complete lines must lead the end read, and a log cause is named before a missing address.
        self.assertEqual('pod_ip_missing', dns.dns_outcome(set(), {'a': b'one\npart'}, {'a': b'one\n'}, {}))

    def test_a_pod_missing_from_the_end_read_keeps_the_readers_cause(self):
        self.assertEqual('coredns_pods_changed', dns.dns_outcome({'coredns_pods_changed'}, {'b': b'one\n'}, {}, self.ADDRESSES))

    def test_a_pod_without_an_address_is_missing(self):
        for role in ('subject', 'witness', 'loadgen', 'start_line'):
            with self.subTest(role=role):
                self.assertEqual('pod_ip_missing', dns.dns_outcome(set(), {}, {}, dict(self.ADDRESSES, **{role: None})))

    def test_two_pods_with_one_address_are_shared(self):
        self.assertEqual('counted', dns.dns_outcome(set(), {}, {}, self.ADDRESSES))
        for role, other in (('witness', 'subject'), ('loadgen', 'subject'), ('loadgen', 'witness'), ('start_line', 'subject')):
            with self.subTest(role=role, other=other):
                self.assertEqual('pod_ip_shared', dns.dns_outcome(set(), {}, {}, dict(self.ADDRESSES, **{role: self.ADDRESSES[other]})))


if __name__ == '__main__':
    unittest.main()
