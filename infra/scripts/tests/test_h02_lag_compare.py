"""Offline checks for the H02 lag comparison (plan h02-run, requirements Y1 to Y3). All data is synthetic."""
import contextlib
import hashlib
import importlib.util
import io
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / 'infra/scripts/phase/h02_lag_compare.py'
_spec = importlib.util.spec_from_file_location('h02_lag_compare', SCRIPT)
module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(module)

RUN = 'h02-7-1'
BASE = datetime(2026, 12, 29, 10, 0, 0, tzinfo=timezone.utc)
EPOCH = int(BASE.timestamp())


def event(seconds):
    """The log's text form of BASE plus some seconds."""
    moment = BASE + timedelta(seconds=seconds)
    hour = moment.hour % 12 or 12
    return (f'{moment.month}/{moment.day}/{moment.year} {hour}:{moment.minute:02}:{moment.second:02}.'
            f'{moment.microsecond // 1000:03} {"PM" if moment.hour >= 12 else "AM"} +00:00')


def utc(seconds):
    return (BASE + timedelta(seconds=seconds)).strftime('%Y-%m-%dT%H:%M:%S.0000000Z')


def reports(offsets, first=0, last=300, listed=None):
    """A member's reports every 15 s. `offsets` maps a second to (end, committed), held until the next one."""
    result = []
    for number, second in enumerate(range(first, last + 1, 15), start=1):
        held = [value for start, value in sorted(offsets.items()) if start <= second]
        end, committed = held[-1] if held else (40, 10)
        partitions = [{'partition': 0, 'ls_offset': end, 'hi_offset': end, 'committed_offset': committed,
                       'consumer_lag': -1}]
        result.append({'report_ordinal': number, 'time': EPOCH + second,
                       'partitions': partitions if listed is None or second in listed else []})
    return result


def member(repeat, items, role='subject'):
    return {'repeat': repeat, 'role': role, 'reports': items}


def candidate(ended=1000, offset=100, uncounted=()):
    repeats = []
    for number in module.REPEATS:
        read = {'ended_utc': utc(ended), 'offsets': [{'partition': partition, 'offset': offset, 'error_code': 0}
                                                     for partition in module.PARTITIONS]}
        status = 'invalid' if number in uncounted else 'complete_valid'
        repeats.append({'repeat': number, 'consumer': {'status': status, 'offset_read': read}})
    return {'schema_version': 1, 'scenario_id': 'H02', 'phase': 'C0', 'run_id': RUN, 'repeats': repeats}


def client(members):
    return {'schema_version': 1, 'kind': 'h02_client_lag_rows', 'run_id': RUN, 'missing_members': [],
            'members': members}


def row(seconds, count, repeat=1, partition=0, text=None):
    return {'time_generated': 'x', 'event_timestamp': event(seconds) if text is None else text,
            'consumer_group': f'{RUN}-c0-r{repeat}-consumers', 'partition': partition, 'count_d': count}


def log(*rows):
    return {'schema_version': 1, 'kind': 'h02_lag_log_rows', 'run_id': RUN, 'rows': list(rows)}


GROWING = {30: (40, 10), 90: (50, 20), 105: (53, 22)}


def live_result(count, seconds=100.5, offsets=None, members=None):
    members = members or [member(1, reports(GROWING if offsets is None else offsets))]
    result = module.compare(candidate(), client(members), log(row(seconds, count)))
    return result['repeats'][0]['live']


class InputTest(unittest.TestCase):
    def assert_reason(self, reason, first=None, second=None, third=None):
        with self.assertRaises(module.Failure) as raised:
            module.compare(first or candidate(), second or client([]), third or log())
        self.assertEqual(raised.exception.reason, reason)

    def test_shape(self):
        for change in ({'scenario_id': 'C09'}, {'phase': 'C1'}, {'repeats': candidate()['repeats'][:4]},
                       {'schema_version': 2}):
            with self.subTest(change=change):
                self.assert_reason('input_shape_invalid', first={**candidate(), **change})
        self.assert_reason('input_shape_invalid', second={**client([]), 'kind': 'other'})
        self.assert_reason('input_shape_invalid', third={**log(), 'kind': 'other'})
        self.assert_reason('input_shape_invalid', third=log({**row(1, 1), 'consumer_group': 'other'}))
        self.assert_reason('input_shape_invalid', third=log({**row(1, 1), 'count_d': True}))

    def test_client_and_candidate_shape(self):
        good = member(1, reports(GROWING))
        for members in ([member(6, [])], [member(1, [], 'other')], [good, good],
                        [member(1, list(reversed(reports(GROWING))))]):
            with self.subTest(members=len(members)):
                self.assert_reason('input_shape_invalid', second=client(members))
        value = candidate()
        value['repeats'][0]['consumer']['offset_read']['offsets'].pop()
        self.assert_reason('input_shape_invalid', first=value)
        for text in ('12/28/2026 13:00:00 PM +00:00', '12/28/2026 0:00:00 PM +00:00'):
            with self.subTest(text=text):
                self.assert_reason('event_time_invalid', third=log(row(0, 1, text=text)))

    def test_run_mismatch(self):
        self.assert_reason('run_mismatch', second={**client([]), 'run_id': 'h02-8-1'})
        self.assert_reason('run_mismatch', third={**log(), 'run_id': 'h02-8-1'})

    def test_event_time(self):
        def ticks(text):
            return module.event_ticks(text) / module.TICKS

        self.assertEqual(ticks('12/28/2026 8:10:08.012 PM +00:00'),
                         datetime(2026, 12, 28, 20, 10, 8, 12000, tzinfo=timezone.utc).timestamp())
        self.assertEqual(ticks('12/28/2026 12:00:00 AM +00:00'),
                         datetime(2026, 12, 28, 0, 0, 0, tzinfo=timezone.utc).timestamp())
        for text in ('13/28/2026 8:10:08 PM +00:00', '12/28/2026 8:10:08 PM +01:00'):
            with self.subTest(text=text):
                self.assert_reason('event_time_invalid', third=log(row(0, 1, text=text)))

    def test_repeated_rows(self):
        result = module.compare(candidate(), client([member(1, reports(GROWING))]),
                                log(row(100.5, 27), row(100.5, 27)))
        self.assertEqual(result['repeats'][0]['live']['compared'], 1)
        self.assert_reason('log_rows_conflict', third=log(row(100.5, 5), row(100.5, 6)))

    def test_other_partitions_are_counted_and_not_used(self):
        result = module.compare(candidate(), client([member(1, reports(GROWING))]), log(row(100.5, 5, partition=3)))
        self.assertEqual(result['other_partition_rows'], 1)
        self.assertEqual(result['repeats'][0]['live']['rows'], [])

    def test_files(self):
        with tempfile.TemporaryDirectory() as folder:
            paths = {}
            for name, value in (('candidate', candidate()), ('client', client([])), ('log', log())):
                paths[name] = Path(folder) / f'{name}.json'
                paths[name].write_text(json.dumps(value))
            arguments = [part for name, path in paths.items() for part in (f'--{name}', str(path))]
            out = Path(folder) / 'out.json'
            self.assertEqual(module.main([*arguments, '--out', str(out)]), 0)
            result = json.loads(out.read_text())
            self.assertEqual(list(result), ['schema_version', 'kind', 'run_id', 'guard_seconds', 'late_seconds',
                                            'other_partition_rows', 'repeats', 'input_sha256'])
            self.assertEqual(result['input_sha256']['log'], hashlib.sha256(paths['log'].read_bytes()).hexdigest())
            out.unlink()
            paths['log'].write_bytes(b'[]')
            error = io.StringIO()
            with contextlib.redirect_stderr(error):
                self.assertEqual(module.main([*arguments, '--out', str(out)]), 1)
            self.assertEqual(error.getvalue(), 'h02_lag_compare_failed reason=input_shape_invalid\n')
            for content in (b'{', b'{"a": NaN}', None):
                with self.subTest(content=content):
                    if content is None:
                        paths['log'].unlink()
                    else:
                        paths['log'].write_bytes(content)
                    error = io.StringIO()
                    with contextlib.redirect_stderr(error):
                        self.assertEqual(module.main([*arguments, '--out', str(out)]), 1)
                    self.assertEqual(error.getvalue(), 'h02_lag_compare_failed reason=input_unreadable\n')
                    self.assertFalse(out.exists())


class LiveRowTest(unittest.TestCase):
    def test_bracket_ends(self):
        for seconds, lower, upper in ((91.0, 75, 105), (92.0, 90, 105), (104.0, 90, 105), (104.1, 90, 120)):
            with self.subTest(seconds=seconds):
                judged = live_result(0, seconds)['rows'][0]['reports']
                self.assertEqual([item['time'] - EPOCH for item in judged[:2]], [lower, upper])

    def test_classes(self):
        expected = {27: 'at_event_time', 32: 'at_event_time', 26: 'within_minute', 33: 'within_minute',
                    17: 'within_minute', 42: 'within_minute', 16: 'disagrees', 43: 'disagrees'}
        for count, outcome in expected.items():
            with self.subTest(count=count):
                live = live_result(count)
                self.assertEqual(live['rows'][0]['class'], outcome)
                self.assertEqual((live['compared'], live[outcome], live['while_growing'], live['narrow']),
                                 (1, 1, 1, 1))

    def test_narrow(self):
        for end, narrow in ((56, 1), (57, 0)):
            with self.subTest(end=end):
                self.assertEqual(live_result(27, offsets={**GROWING, 105: (end, 22)})['narrow'], narrow)

    def test_shrinking_lag_is_not_growing(self):
        self.assertEqual(live_result(27, offsets={**GROWING, 105: (51, 22)})['while_growing'], 0)

    def test_caught_up(self):
        for count in (0, -1, 500):
            with self.subTest(count=count):
                live = live_result(count, offsets={30: (40, 10), 90: (50, 49), 105: (50, 49)})
                self.assertEqual((live['caught_up_counts'], live['compared']), ({str(count): 1}, 0))
        self.assertEqual(live_result(0, offsets={30: (40, 10), 90: (50, 49), 105: (50, 48)})['compared'], 1)

    def test_not_compared(self):
        live = live_result(27, offsets={**GROWING, 90: (50, -1001)})
        self.assertEqual(live['not_compared'], {'offset_unknown': 1})
        live = live_result(27, offsets={**GROWING, 30: (-1001, 10)})
        self.assertEqual(live['not_compared'], {'offset_unknown': 1})
        split = [member(1, reports(GROWING, listed=range(0, 91, 15))),
                 member(1, reports(GROWING, listed=range(105, 301, 15)), 'witness')]
        self.assertEqual(live_result(27, members=split)['not_compared'], {'no_bracket': 1})
        gap = [member(1, reports(GROWING, listed=[0, 15, 30, 45, 60, 75, 90, 120]))]
        self.assertEqual(live_result(27, members=gap, seconds=104.0)['not_compared'], {'no_bracket': 1})
        # The subject's last report that lists it is older than the witness's first, and neither member has a report
        # between the two that lacks the partition from the other's point of view: only the member check refuses this.
        handover = [member(1, reports(GROWING, listed=range(0, 91, 15))),
                    member(1, reports(GROWING, first=50, listed=range(95, 301, 15)), 'witness')]
        self.assertEqual(live_result(27, members=handover)['not_compared'], {'no_bracket': 1})
        # No report is old enough for the range that starts a minute earlier.
        self.assertEqual(live_result(27, seconds=50)['not_compared'], {'no_bracket': 1})


    def test_no_bracket_at_the_event_time_alone(self):
        # Both members list the partition at 90 s, so the newest lower report is not the upper one's member. The
        # bracket that starts a minute earlier is still one member's.
        both = [member(1, reports(GROWING)), member(1, reports(GROWING, listed=[90]), 'witness')]
        self.assertEqual(live_result(27, members=both)['not_compared'], {'no_bracket': 1})

    def test_a_row_belongs_to_its_own_repeat_only(self):
        result = module.compare(candidate(), client([member(1, reports(GROWING))]), log(row(100.5, 27)))
        self.assertEqual([len(repeat['live']['rows']) for repeat in result['repeats']], [1, 0, 0, 0, 0])

    def test_the_range_does_not_go_below_zero(self):
        below = {30: (40, 10), 90: (50, 20), 105: (60, 55)}
        self.assertEqual(live_result(-3, offsets=below)['rows'][0]['class'], 'disagrees')
        # From -4 to 8 is 12 wide, and from 0 to 8 is narrow.
        self.assertEqual(live_result(5, offsets={30: (40, 10), 90: (50, 45), 105: (54, 53)})['narrow'], 1)


class StoppedRowTest(unittest.TestCase):
    def judge(self, count, offsets, offset=100, seconds=1100.5):
        members = [member(2, reports(offsets, first=900, last=1200))]
        result = module.compare(candidate(offset=offset), client(members), log(row(seconds, count)))
        return result['repeats'][0]['stopped']['0']

    def test_steady(self):
        for count, outcome, difference in ((79, 'equal', 1), (80, 'different', 0), (78, 'different', 2)):
            with self.subTest(count=count):
                block = self.judge(count, {0: (180, 0)})
                self.assertEqual(block['rows'][0]['class'], outcome)
                self.assertEqual((block['steady'], block[outcome], block['difference_counts']),
                                 (1, 1, {str(difference): 1}))

    def test_each_partition_has_its_own_offsets_and_block(self):
        items = reports({0: (180, 0)}, first=900, last=1200)
        for item in items:
            item['partitions'].append({'partition': 16, 'ls_offset': 90, 'hi_offset': 90, 'committed_offset': 0,
                                       'consumer_lag': 90})
        value = candidate()
        for repeat in value['repeats']:
            repeat['consumer']['offset_read']['offsets'][1]['offset'] = 50
        result = module.compare(value, client([member(2, items)]),
                                log(row(1100.5, 39, partition=16)))['repeats'][0]['stopped']
        self.assertEqual((result['16']['equal'], result['16']['rows'][0]['verifier_committed_offset']), (1, 50))
        self.assertEqual(result['0']['rows'], [])

    def test_moving(self):
        block = self.judge(78, {0: (178, 0), 1095: (180, 0)})
        self.assertEqual((block['moving'], block['moving_in_range'], block['rows'][0]['range']), (1, 1, [77, 79]))
        self.assertEqual(self.judge(0, {0: (101, 0)})['moving'], 1)

    def test_unknown_offsets(self):
        # The row is at 1100.5 s, so its lower report is at 1035 s and its upper one at 1110 s.
        for offsets in ({0: (-1001, 0)}, {0: (-1001, 0), 1095: (180, 0)}, {0: (180, 0), 1095: (-1001, 0)}):
            with self.subTest(offsets=offsets):
                self.assertEqual(self.judge(79, offsets)['not_compared'], {'offset_unknown': 1})
        self.assertEqual(self.judge(79, {0: (180, 0)}, offset=-1001)['not_compared'], {'offset_unknown': 1})

    def test_steady_starts_at_two_above_the_committed_offset(self):
        block = self.judge(1, {0: (102, 0)})
        self.assertEqual((block['steady'], block['equal']), (1, 1))

    def test_a_moving_row_outside_its_range(self):
        block = self.judge(90, {0: (178, 0), 1095: (180, 0)})
        self.assertEqual((block['moving'], block['moving_in_range']), (1, 0))
        self.assertEqual(self.judge(0, {0: (99, 0)})['rows'][0]['range'], [0, 0])

    def test_first_and_last_row_after_the_stop_and_the_last_report(self):
        members = [member(1, reports(GROWING, last=300)), member(1, reports(GROWING, last=600), 'witness')]
        result = module.compare(candidate(), client(members), log(row(1160.5, 1), row(1100.5, 1)))['repeats'][0]
        self.assertEqual((result['first_row_after_stop'], result['last_row_after_stop']),
                         (event(1100.5), event(1160.5)))
        self.assertEqual(result['last_client_report_time'], EPOCH + 600)

    def test_a_repeat_without_a_consumer_block_is_not_counted(self):
        value = candidate()
        value['repeats'][0]['consumer'] = None
        self.assertFalse(module.compare(value, client([]), log())['repeats'][0]['counted'])

    def test_the_end_of_the_offset_read_is_the_boundary(self):
        for seconds, stopped in ((1000, 0), (1000.1, 1)):
            with self.subTest(seconds=seconds):
                result = module.compare(candidate(), client([]), log(row(seconds, 1)))['repeats'][0]
                self.assertEqual(len(result['stopped']['0']['rows']), stopped)
                self.assertEqual(len(result['live']['rows']), 1 - stopped)

    def test_the_last_repeat_has_no_later_one(self):
        members = [member(5, reports({0: (180, 0)}, first=900, last=1200))]
        result = module.compare(candidate(), client(members), log(row(1100.5, 79, repeat=5)))['repeats'][4]
        self.assertEqual(result['stopped']['0']['not_compared'], {'no_bracket': 1})
        self.assertEqual(result['first_row_after_stop'], event(1100.5))
        self.assertEqual(result['last_row_after_stop'], event(1100.5))
        self.assertEqual(result['last_client_report_time'], EPOCH + 1200)

    def test_an_uncounted_repeat_has_no_judged_row(self):
        result = module.compare(candidate(uncounted=(1,)), client([member(1, reports(GROWING))]),
                                log(row(100.5, 27), row(1100.5, 79)))['repeats'][0]
        self.assertFalse(result['counted'])
        self.assertEqual((result['live']['rows'], result['stopped']['0']['rows'], result['first_row_after_stop']),
                         ([], [], None))


if __name__ == '__main__':
    unittest.main()
