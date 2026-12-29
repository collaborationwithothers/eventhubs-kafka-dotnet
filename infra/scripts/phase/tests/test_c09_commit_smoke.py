"""Synthetic tests of the C09 offset commit smoke (plan c09-commit-smoke, pull request 2): a scripted command runner and a fake clock.

The scripted world is the K02 smoke test's, with C09's rows and logs. Offline only; the synthetic run ID is smoke1.
"""
import json
import os
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_k02_cpu_smoke as k02tests  # noqa: E402  (its fake runner and fixtures; its test classes are not imported by name)
import importlib.util  # noqa: E402

phase = k02tests.phase
REPO = k02tests.REPO
SPEC = importlib.util.spec_from_file_location('c09_commit_smoke', REPO / 'infra/scripts/phase/c09_commit_smoke.py')
c09 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(c09)

BASE = datetime(2026, 12, 28, 12, 0, 0, tzinfo=timezone.utc)
RUN = k02tests.RUN
TOP_KEYS = ['bounds', 'configuration', 'consumer_storage_access', 'dialect', 'gate', 'run_id', 'scenario', 'schema_version', 'source_commit',
            'trials']
TRIAL_KEYS = ['demand_uninterrupted', 'loadgen', 'members', 'outcome', 'rate_state', 'readiness', 'reason', 'subject_job', 'throttle_time_ms',
              'trial', 'witness_job']
MEMBER_KEYS = ['commit_statistics', 'commits', 'completion_receipt', 'consumer_errors', 'container', 'cycle_microseconds_median', 'job_end',
               'node', 'offset_commit_version', 'partition_events', 'partitions', 'pod', 'pod_phase', 'pod_reason', 'pod_uid', 'processed',
               'record_read']


def moment(seconds):
    return BASE + timedelta(microseconds=round(seconds * 1000000))


def text(seconds):
    return moment(seconds).strftime('%Y-%m-%dT%H:%M:%S.%f') + '0Z'


def commit(sequence, start, duration=0.01, partition=0, outcome='returned', code=0, entry_code=0):
    offsets = [] if outcome == 'request_exception' else [{'topic': 't', 'partition': partition, 'offset': sequence, 'error_code': entry_code}]
    return {'schema_version': 1, 'kind': 'commit', 'instance_id': 'x', 'row_sequence': sequence, 'source': 'explicit', 'outcome': outcome,
            'error_code': code, 'error_reason': None, 'submitted': {'topic': 't', 'partition': partition, 'offset': sequence},
            'offsets': offsets, 'commit_started_utc': text(start), 'commit_ended_utc': text(start + duration), 'event_utc': text(start)}


def statistics(sequence, report_seconds, throttle_max=0, count=0, requests=40):
    return {'schema_version': 1, 'kind': 'commit_statistics', 'instance_id': 'x', 'row_sequence': sequence,
            'report_time': None if report_seconds is None else int(moment(report_seconds).timestamp()),
            'offset_commit_requests': requests, 'throttle_max_ms': throttle_max, 'throttle_count': count, 'event_utc': text(0)}


def content(rows):
    return ''.join(json.dumps(row) + '\n' for row in rows).encode()


def record(rows):
    found = {**c09.empty_record(), 'completion': True, 'failure': None}
    c09.parse_rows(content(rows), json.loads, found)
    return found


def every(count, step, duration=0.01, first=1, at=0.0, partition=0, **fields):
    return [commit(first + index, at + index * step, duration, partition, **fields) for index in range(count)]


def state(*members):
    return c09.rate_fields([record(rows) for rows in members])[:2]


class RateTests(unittest.TestCase):
    """S1: ADR-022 Amendment 4, "Commit rate", for one member and one partition at a time."""

    def test_21_successful_calls_ending_exactly_10_seconds_after_the_first_start_are_above_the_limit(self):
        rows = every(20, 0.1) + [commit(21, 9.99)]
        self.assertEqual('above_limit', state(rows, [])[0])

    def test_one_microsecond_later_is_demand_only(self):
        rows = every(20, 0.1) + [commit(21, 9.990001)]
        self.assertEqual(('demand_above_limit', True), state(rows, []))

    def test_600_ms_between_calls_is_not_reached(self):
        self.assertEqual(('not_reached', False), state(every(21, 0.61), []))

    def test_20_calls_are_not_reached(self):
        self.assertEqual(('not_reached', False), state(every(20, 0.05), []))

    def test_a_failed_call_does_not_count_as_successful_and_does_count_as_demand(self):
        rows = every(21, 0.045)
        rows[10] = commit(11, 0.45, outcome='request_exception', code=16)
        self.assertEqual(('demand_above_limit', True), state(rows, []))

    def test_calls_split_over_two_members_or_two_partitions_are_not_reached(self):
        self.assertEqual('not_reached', state(every(11, 0.05), every(10, 0.05))[0])
        rows = every(11, 0.05) + every(10, 0.05, first=12, at=1.0, partition=16)
        self.assertEqual('not_reached', state(rows, [])[0])

    def test_slow_calls_are_demand_above_limit_and_uninterrupted(self):
        self.assertEqual(('demand_above_limit', True), state(every(21, 0.6, 0.5), []))

    def test_a_call_for_another_partition_in_a_gap_interrupts_the_set(self):
        rows = every(21, 0.6, 0.5)
        for row in rows[10:]:
            row['row_sequence'] += 1
        rows.insert(10, commit(11, 5.92, 0.05, partition=16))
        self.assertEqual(('demand_above_limit', False), state(rows, []))

    def test_time_outside_calls_of_exactly_10_seconds_counts_and_one_microsecond_more_does_not(self):
        self.assertEqual('demand_above_limit', state(every(21, 0.51), [])[0])
        rows = every(20, 0.51) + [commit(21, 20 * 0.51 + 0.000001)]
        self.assertEqual('not_reached', state(rows, [])[0])

    def test_max_successful_in_10_s(self):
        self.assertEqual(20, c09.most_successful(c09.ordered(record(every(30, 0.5))['calls'])))


class ThrottleTests(unittest.TestCase):
    """S2: "What the client saw" and "Commit-statistics rows". The calls of `every(21, 0.1)` end at 2.01 s."""

    def throttle(self, *members):
        records = [record(rows) for rows in members]
        return c09.throttle_time(records, c09.rate_fields(records)[2])

    def test_the_largest_value_above_zero_is_given(self):
        self.assertEqual(120, self.throttle(every(21, 0.1) + [statistics(100, 15, 120, 2)], [statistics(1, 15, 90, 1)]))

    def test_covering_reports_without_a_throttle_time_are_none_recorded_never_zero(self):
        self.assertEqual('none_recorded', self.throttle(every(21, 0.1) + [statistics(100, 3)], []))

    def test_a_report_before_the_end_of_the_first_set_is_unavailable(self):
        self.assertEqual('unavailable', self.throttle(every(21, 0.1) + [statistics(100, 1)], []))

    def test_one_of_two_members_with_sets_not_covered_is_unavailable(self):
        self.assertEqual('unavailable', self.throttle(every(21, 0.1) + [statistics(100, 3)], every(21, 0.1) + [statistics(100, 1)]))

    def test_a_covering_row_with_nulls_is_unavailable(self):
        row = statistics(100, 3, None, None, None)
        self.assertEqual('unavailable', self.throttle(every(21, 0.1) + [row], []))

    def test_no_set_is_unavailable(self):
        self.assertEqual('unavailable', self.throttle(every(5, 0.1) + [statistics(100, 30)], []))

    def test_a_demand_set_is_covered_by_a_report_after_its_last_call(self):
        self.assertEqual('none_recorded', self.throttle(every(21, 0.6, 0.5) + [statistics(100, 13)], []))
        self.assertEqual('unavailable', self.throttle(every(21, 0.6, 0.5) + [statistics(100, 12)], []))


class VersionTests(unittest.TestCase):
    """S3: plan 3B.4."""

    @staticmethod
    def line(handle='GroupCoordinator', versions='0..8'):
        return f'%7|1798459200.000|APIVERSION|c09#consumer-1| [thrd:{handle}]: {handle}:   ApiKey OffsetCommit (8) Versions {versions}\n'

    def test_the_coordinator_line_with_and_without_a_node_id(self):
        expected = {'broker_min': 0, 'broker_max': 8, 'used': 8}
        self.assertEqual(expected, c09.offset_commit_version([self.line()]))
        self.assertEqual(expected, c09.offset_commit_version([self.line('GroupCoordinator/0')]))
        self.assertEqual(expected, c09.offset_commit_version(['nothing\n', self.line()]))

    def test_the_client_uses_at_most_9(self):
        self.assertEqual({'broker_min': 0, 'broker_max': 12, 'used': 9}, c09.offset_commit_version([self.line(versions='0..12')]))

    def test_another_handle_or_two_ranges_give_none(self):
        self.assertIsNone(c09.offset_commit_version([self.line('sasl_ssl://broker:9093/0')]))
        self.assertIsNone(c09.offset_commit_version([self.line(), self.line(versions='0..9')]))


class MemberFieldTests(unittest.TestCase):
    def test_commit_fields(self):
        rows = every(4, 1.0)
        for index, row in enumerate(rows):
            row['commit_ended_utc'] = text(index + (0.1, 0.2, 0.3, 0.5)[index])
        rows[1] = commit(2, 1.0, 0.2, outcome='partition_exception', entry_code=25)
        rows[2] = commit(3, 2.0, 0.3, outcome='request_exception', code=16)
        rows.append({'schema_version': 1, 'kind': 'commit', 'instance_id': 'x', 'row_sequence': 9, 'source': 'callback'})
        rows.append(statistics(10, 5, requests=4))
        fields = c09.record_fields(record(rows))
        self.assertEqual({'explicit_rows': 4, 'callback_rows': 1, 'failed': [{'error_code': 16, 'count': 1}, {'error_code': 25, 'count': 1}],
                          'duration_microseconds_median': 250000, 'duration_microseconds_max': 500000}, fields['commits'])
        self.assertEqual([{'partition': 0, 'calls': 4, 'successful': 2, 'max_successful_in_10_s': 2}], fields['partitions'])
        self.assertEqual(1000000, fields['cycle_microseconds_median'])
        self.assertEqual({'rows': 1, 'last_report_time': int(moment(5).timestamp()), 'offset_commit_requests_max': 4},
                         fields['commit_statistics'])

    def test_a_commit_row_without_its_fields_is_refused(self):
        for change in ({'submitted': None}, {'commit_ended_utc': None}, {'outcome': 'other'}, {'source': 'other'},
                       {'outcome': 'partition_exception'}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                record([{**commit(1, 0), **change}])


class GateTests(unittest.TestCase):
    """S4: the gate of plan 3B.5."""

    @staticmethod
    def gate(*states):
        return c09.gate([{'rate_state': name, 'demand_uninterrupted': flag} for name, flag in states])

    def test_gate(self):
        self.assertEqual('open', self.gate(('not_reached', False), ('above_limit', False)))
        self.assertEqual('open', self.gate(('demand_above_limit', True), ('not_reached', False)))
        self.assertEqual('shut', self.gate(('demand_above_limit', False), ('demand_above_limit', False)))
        self.assertEqual('shut', self.gate((None, None), ('not_reached', False)))


class World(k02tests.World):
    """The K02 world under configuration C1: the subject holds partition 0's half and the witness partition 16's."""

    def __init__(self):
        super().__init__()
        # As a real log does, it names a broker handle by the namespace host, which must not reach the evidence file.
        self.collected_logs = VersionTests.line('sasl_ssl://smoke1.servicebus.windows.net:9093/0') + VersionTests.line()

    @staticmethod
    def pod(number, role):
        return k02tests.World.pod(number, role).replace('-c0-', '-c1-')


class SmokeFake(k02tests.SmokeFake):
    """The K02 fake, whose collect-job also writes a member's container log as the live collection names it."""

    def __call__(self, instance, args, seconds, output=None, maximum=4 * 1024 * 1024):
        code = super().__call__(instance, args, seconds, output, maximum)
        words = list(map(str, args))
        if words[:3] == ['bash', k02tests.LIFECYCLE, 'collect-job']:
            (self.test.artifacts / words[3] / 'pod.containers.enrichment-consumer.log').write_text(self.test.world.collected_logs)
        return code


class SmokeTestCase(k02tests.SmokeTestCase):
    def setUp(self):
        super().setUp()
        path = self.private / 'phase.json'
        document = json.loads(path.read_text())
        document.update(scenario='C09', phase='C1', configuration='C1')
        path.write_text(json.dumps(document))
        os.environ['PARCHWELL_SCENARIO'] = 'C09'
        self.world = World()
        self.fake = SmokeFake(self)
        self.smoke = c09.Smoke(phase.Phase(), phase.Failure)

    def mocked(self):
        stack = super().mocked()
        stack.enter_context(k02tests.patch.object(c09.k02.Smoke, 'utcnow', side_effect=self.utc))
        return stack

    def evidence(self):
        return json.loads((self.artifacts / 'c09-commit-smoke' / 'c09-commit-smoke.json').read_text())

    def commits(self):
        for role, partition in (('subject', 0), ('witness', 16)):
            rows = every(21, 0.1, partition=partition, first=10) + [statistics(100, 3600)]
            self.world.rows[role] = [json.dumps(row) + '\n' for row in rows]


class TrialTests(SmokeTestCase):
    def test_two_trials_render_both_members_without_a_limit_and_write_the_closed_evidence(self):
        self.commits()
        self.assertEqual(0, self.run_smoke())
        self.assertEqual(0, self.collect())
        document = self.evidence()
        self.assertEqual(TOP_KEYS, sorted(document))
        self.assertEqual(('c09_commit_smoke', 1, 'C09', 'C1', 'open'),
                         tuple(document[key] for key in ('dialect', 'schema_version', 'scenario', 'configuration', 'gate')))
        self.assertEqual([(mode, number, None) for number in (1, 2) for mode in ('consumer-subject', 'consumer-witness')], self.renders())
        self.assertEqual([1, 2], [trial['trial'] for trial in document['trials']])
        for trial in document['trials']:
            self.assertEqual(TRIAL_KEYS, sorted(trial))
            self.assertEqual(('observed', 'above_limit', True, 'none_recorded'),
                             tuple(trial[key] for key in ('outcome', 'rate_state', 'demand_uninterrupted', 'throttle_time_ms')))
            for role, partition in (('subject', 0), ('witness', 16)):
                member = trial['members'][role]
                self.assertEqual(MEMBER_KEYS, sorted(member))
                self.assertIsNone(member['record_read'])
                self.assertEqual([{'partition': partition, 'calls': 21, 'successful': 21, 'max_successful_in_10_s': 21}], member['partitions'])
                self.assertEqual({'broker_min': 0, 'broker_max': 8, 'used': 8}, member['offset_commit_version'])
        self.assertNotIn('servicebus', (self.artifacts / 'c09-commit-smoke' / 'c09-commit-smoke.json').read_text())

    def test_two_trials_that_never_reach_the_limit_succeed_and_keep_the_gate_shut(self):
        self.assertEqual(0, self.run_smoke())
        self.assertEqual(0, self.collect())
        document = self.evidence()
        self.assertEqual('shut', document['gate'])
        self.assertEqual(['not_reached'] * 2, [trial['rate_state'] for trial in document['trials']])

    def test_a_record_that_cannot_be_read_gives_no_rate_state(self):
        self.commits()
        self.world.rows['witness'] = ['not json\n']
        self.assertEqual(0, self.run_smoke())
        self.assertEqual(0, self.collect())
        document = self.evidence()
        self.assertEqual('shut', document['gate'])
        for trial in document['trials']:
            self.assertEqual('row_invalid', trial['members']['witness']['record_read'])
            self.assertEqual((None, None, 'unavailable'),
                             tuple(trial[key] for key in ('rate_state', 'demand_uninterrupted', 'throttle_time_ms')))

    def test_a_trial_that_is_not_observed_fails_the_run(self):
        self.fake.pods_empty.add(self.job('consumer-subject', 2))
        self.assertEqual(1, self.run_smoke())
        self.assertEqual(0, self.collect())
        second = self.evidence()['trials'][1]
        self.assertEqual(('not_attempted', 'pod_not_running', None, 'unavailable'),
                         tuple(second[key] for key in ('outcome', 'reason', 'rate_state', 'throttle_time_ms')))

    def job(self, mode, number):
        return phase.job_name(RUN, 'C1', mode, number)


class CommandTests(SmokeTestCase):
    def test_prepare_writes_c09_c1_with_the_c09s_prefix(self):
        os.environ.update(GITHUB_RUN_ID='123', GITHUB_RUN_ATTEMPT='1')
        self.assertEqual(0, self.main('prepare-c09-commit-smoke'))
        exported = dict(entry.split('=', 1) for entry in (self.root / 'env').read_text().splitlines())
        found = json.loads((Path(exported['PARCHWELL_PRIVATE_DIRECTORY']) / 'phase.json').read_text())
        self.assertEqual(('C09', 'C1', 'C1', 'c09s-123-1', 'c09_commit_smoke', 'smoke'),
                         tuple(found[key] for key in ('scenario', 'phase', 'configuration', 'run_id', 'purpose', 'run_kind')))

    def test_c09_has_two_phases_and_is_a_consumer_scenario(self):
        self.assertEqual({'C0': 'C0', 'C1': 'C1'}, phase.SCENARIOS['C09'])
        self.assertEqual('C09', phase.CONSUMER_SCENARIOS[-1])


if __name__ == '__main__':
    unittest.main()
