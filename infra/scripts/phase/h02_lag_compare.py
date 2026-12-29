#!/usr/bin/env python3
"""Compare the client's consumer lag with the lag that Azure logs, for one H02 run.

It reads three files (the phase candidate, the client lag rows and the log rows) and writes one JSON file. It runs
offline. docs/operations/h02-lag-log.md states the rule and the failure reasons.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys

# All times are whole ticks of 100 ns, the finest either side writes, so that no boundary depends on a float.
TICKS = 10_000_000
# Policy values, not measurements: a guard on each side for whole-second report times and small clock differences,
# and how much earlier a late log value may have been taken.
GUARD_SECONDS = 1
LATE_SECONDS = 60
NARROW_WIDTH = 8
# A lag below this at both reports of a bracket means the group had caught up.
CAUGHT_UP_BELOW = 2
PARTITIONS = (0, 16)
REPEATS = (1, 2, 3, 4, 5)
ROLES = ('subject', 'witness')
EVENT_TIME = re.compile(r'([0-9]{1,2})/([0-9]{1,2})/([0-9]{4}) ([0-9]{1,2}):([0-9]{2}):([0-9]{2})'
                        r'(?:\.([0-9]{1,7}))? (AM|PM) \+00:00')
UTC_TIME = re.compile(r'([0-9]{4})-([0-9]{2})-([0-9]{2})T([0-9]{2}):([0-9]{2}):([0-9]{2})(?:\.([0-9]{1,7}))?Z')


class Failure(Exception):
    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


def _require(condition, reason='input_shape_invalid'):
    if not condition:
        raise Failure(reason)


def _reject_constant(value):
    raise ValueError(value)


def read_input(path):
    """Return (the parsed JSON object, the SHA-256 of the file)."""
    try:
        data = Path(path).read_bytes()
        value = json.loads(data.decode('utf-8'), parse_constant=_reject_constant)
    except (OSError, ValueError, RecursionError):
        raise Failure('input_unreadable')
    _require(isinstance(value, dict))
    return value, hashlib.sha256(data).hexdigest()


def _integer(value):
    _require(type(value) is int)
    return value


def _ticks(year, month, day, hour, minute, second, fraction):
    moment = datetime(year, month, day, hour, minute, second, tzinfo=timezone.utc)
    return int(moment.timestamp()) * TICKS + int((fraction or '').ljust(7, '0'))


def event_ticks(text):
    """The log's `eventTimestamp_s`, such as `12/28/2026 8:10:08.012 PM +00:00`."""
    match = EVENT_TIME.fullmatch(text) if isinstance(text, str) else None
    _require(match is not None, 'event_time_invalid')
    month, day, year, hour, minute, second, fraction, half = match.groups()
    _require(1 <= int(hour) <= 12, 'event_time_invalid')
    try:
        return _ticks(int(year), int(month), int(day), int(hour) % 12 + (12 if half == 'PM' else 0),
                      int(minute), int(second), fraction)
    except (ValueError, OverflowError):
        raise Failure('event_time_invalid')


def utc_ticks(text):
    match = UTC_TIME.fullmatch(text) if isinstance(text, str) else None
    _require(match is not None)
    try:
        return _ticks(*(int(part) for part in match.groups()[:6]), match.group(7))
    except (ValueError, OverflowError):
        raise Failure('input_shape_invalid')


def read_candidate(candidate):
    """Return repeat number -> None when it is not counted, else (offset read end ticks, partition -> offset)."""
    _require(candidate.get('scenario_id') == 'H02' and candidate.get('phase') == 'C0')
    listed = candidate.get('repeats')
    _require(isinstance(listed, list) and all(isinstance(item, dict) for item in listed))
    _require(sorted(_integer(item.get('repeat')) for item in listed) == list(REPEATS))
    repeats = {}
    for item in listed:
        consumer = item.get('consumer')
        _require(consumer is None or isinstance(consumer, dict))
        if consumer is None or consumer.get('status') != 'complete_valid':
            repeats[item['repeat']] = None
            continue
        read = consumer.get('offset_read')
        _require(isinstance(read, dict) and isinstance(read.get('offsets'), list))
        offsets = {}
        for entry in read['offsets']:
            _require(isinstance(entry, dict))
            offsets[_integer(entry.get('partition'))] = _integer(entry.get('offset'))
        _require(all(partition in offsets for partition in PARTITIONS))
        repeats[item['repeat']] = (utc_ticks(read.get('ended_utc')), offsets)
    return repeats


def read_client(client):
    """Return repeat number -> its members, each the list of its reports as (time, partition -> (end, committed))."""
    listed = client.get('members')
    _require(isinstance(listed, list))
    members, seen = {repeat: [] for repeat in REPEATS}, set()
    for member in listed:
        _require(isinstance(member, dict) and isinstance(member.get('reports'), list))
        repeat, role = _integer(member.get('repeat')), member.get('role')
        _require(repeat in REPEATS and role in ROLES and (repeat, role) not in seen)
        seen.add((repeat, role))
        reports = []
        for report in member['reports']:
            _require(isinstance(report, dict) and isinstance(report.get('partitions'), list))
            time = _integer(report.get('time'))
            _require(not reports or time >= reports[-1][0])
            partitions = {}
            for entry in report['partitions']:
                _require(isinstance(entry, dict))
                partitions[_integer(entry.get('partition'))] = (
                    _integer(entry.get('ls_offset')), _integer(entry.get('committed_offset')))
            reports.append((time, partitions))
        members[repeat].append(reports)
    return members


def read_log(log, run_id):
    """Return (rows of partitions 0 and 16 in group, partition and time order, the number of other rows)."""
    listed = log.get('rows')
    _require(isinstance(listed, list))
    group = re.compile(re.escape(run_id) + r'-c0-r([1-5])-consumers')
    rows, other = {}, 0
    for row in listed:
        _require(isinstance(row, dict) and isinstance(row.get('consumer_group'), str))
        match = group.fullmatch(row['consumer_group'])
        _require(match is not None)
        repeat, partition = int(match.group(1)), _integer(row.get('partition'))
        count = _integer(row.get('count_d'))
        time = event_ticks(row.get('event_timestamp'))
        previous = rows.get((repeat, partition, time))
        if previous is not None:
            _require(previous[1] == count, 'log_rows_conflict')
        else:
            rows[(repeat, partition, time)] = (row['event_timestamp'], count)
        if partition not in PARTITIONS:
            other += 1
    return [(repeat, partition, time, *rows[(repeat, partition, time)])
            for repeat, partition, time in sorted(rows) if partition in PARTITIONS], other


def bracket(members, partition, start, end):
    """The newest report before `start` and the oldest after `end` that list the partition, or None.

    Both must be from one member, with no report between them that does not list the partition. A report is its time
    and its (end offset, committed offset) of the partition.
    """
    lower, upper = [], []
    for number, reports in enumerate(members):
        for index, (time, partitions) in enumerate(reports):
            if partition not in partitions:
                continue
            if time * TICKS + GUARD_SECONDS * TICKS <= start - GUARD_SECONDS * TICKS:
                lower.append((time, number, index))
            if time * TICKS >= end + GUARD_SECONDS * TICKS:
                upper.append((time, number, index))
    if not lower or not upper:
        return None
    _, member, first = max(lower)
    _, other, last = min(upper)
    reports = members[member]
    if member != other or not all(partition in partitions for _, partitions in reports[first:last + 1]):
        return None
    return tuple((reports[index][0], *reports[index][1][partition]) for index in (first, last))


def _range(lower, upper, committed_lower, committed_upper, shift):
    """The smallest and largest lag between two reports. `shift` is 1 for the log's definition of lag."""
    return (max(lower - committed_upper - shift, 0), max(upper - committed_lower - shift, 0))


def _judged_by(reports):
    return [{'time': time, 'ls_offset': end, 'committed_offset': committed} for time, end, committed in reports]


def _count(mapping, key):
    mapping[str(key)] = mapping.get(str(key), 0) + 1


def judge_live(members, partition, time, count, result):
    """The class of one row of a group that still ran, and the offsets and report times it was judged by."""
    now = bracket(members, partition, time, time)
    earlier = bracket(members, partition, time - LATE_SECONDS * TICKS, time)
    reports = [*(now or ()), *((earlier[0],) if earlier else ())]
    reason = None
    if now is None or earlier is None:
        reason = 'no_bracket'
    elif any(end < 0 or committed < 0 for _, end, committed in reports):
        reason = 'offset_unknown'
    if reason:
        _count(result['not_compared'], reason)
        return {'class': 'not_compared', 'reason': reason, 'reports': _judged_by(reports)}
    (_, end_lower, committed_lower), (_, end_upper, committed_upper) = now
    judged = {'reports': _judged_by(reports)}
    if (end_lower - committed_lower < CAUGHT_UP_BELOW) and (end_upper - committed_upper < CAUGHT_UP_BELOW):
        _count(result['caught_up_counts'], count)
        return {'class': 'caught_up', **judged}
    low, high = _range(end_lower, end_upper, committed_lower, committed_upper, 1)
    early_low, early_high = _range(earlier[0][1], end_upper, earlier[0][2], committed_upper, 1)
    if low <= count <= high:
        outcome = 'at_event_time'
    elif early_low <= count <= early_high:
        outcome = 'within_minute'
    else:
        outcome = 'disagrees'
    result['compared'] += 1
    result[outcome] += 1
    result['narrow'] += high - low <= NARROW_WIDTH
    result['while_growing'] += end_upper - committed_upper > end_lower - committed_lower
    return {'class': outcome, **judged}


def judge_stopped(later, partition, time, count, committed, result):
    """The class of one row of a stopped group. Its committed offset is the one the verifier read."""
    found = bracket(later, partition, time - LATE_SECONDS * TICKS, time)
    reason = None
    if found is None:
        reason = 'no_bracket'
    elif committed < 0 or found[0][1] < 0 or found[1][1] < 0:
        reason = 'offset_unknown'
    if reason:
        _count(result['not_compared'], reason)
        return {'class': 'not_compared', 'reason': reason, 'reports': _judged_by(found or ())}
    end_lower, end_upper = found[0][1], found[1][1]
    judged = {'reports': _judged_by(found), 'verifier_committed_offset': committed}
    if end_lower == end_upper and end_upper - committed >= CAUGHT_UP_BELOW:
        outcome = 'equal' if count == end_upper - committed - 1 else 'different'
        result['steady'] += 1
        result[outcome] += 1
        _count(result['difference_counts'], end_upper - committed - count)
        return {'class': outcome, **judged}
    low, high = _range(end_lower, end_upper, committed, committed, 1)
    result['moving'] += 1
    result['moving_in_range'] += low <= count <= high
    return {'class': 'moving', 'range': [low, high], **judged}


def compare(candidate, client, log):
    """Return the comparison of the three parsed inputs, without their hashes."""
    for value, kind in ((client, 'h02_client_lag_rows'), (log, 'h02_lag_log_rows')):
        _require(value.get('kind') == kind)
    for value in (candidate, client, log):
        _require(type(value.get('schema_version')) is int and value['schema_version'] == 1)
        _require(isinstance(value.get('run_id'), str))
    run_id = candidate['run_id']
    _require(client['run_id'] == run_id and log['run_id'] == run_id, 'run_mismatch')
    repeats = read_candidate(candidate)
    members = read_client(client)
    rows, other = read_log(log, run_id)
    result = []
    for repeat in REPEATS:
        counted = repeats[repeat] is not None
        live = {'compared': 0, 'at_event_time': 0, 'within_minute': 0, 'disagrees': 0, 'narrow': 0,
                'while_growing': 0, 'caught_up_counts': {}, 'not_compared': {}, 'rows': []}
        stopped = {str(partition): {'steady': 0, 'equal': 0, 'different': 0, 'difference_counts': {}, 'moving': 0,
                                    'moving_in_range': 0, 'not_compared': {}, 'rows': []}
                   for partition in PARTITIONS}
        after = []
        later = [reports for number in REPEATS if number > repeat for reports in members[number]]
        for row_repeat, partition, time, text, count in rows:
            if row_repeat != repeat or not counted:
                continue
            ended, offsets = repeats[repeat]
            item = {'partition': partition, 'event_timestamp': text, 'count_d': count}
            if time > ended:
                after.append((time, text))
                block = stopped[str(partition)]
                block['rows'].append({**item, **judge_stopped(later, partition, time, count, offsets[partition],
                                                             block)})
            else:
                live['rows'].append({**item, **judge_live(members[repeat], partition, time, count, live)})
        last = [reports[-1][0] for reports in members[repeat] if reports]
        result.append({'repeat': repeat, 'counted': counted, 'live': live, 'stopped': stopped,
                       'last_client_report_time': max(last) if last else None,
                       'first_row_after_stop': min(after)[1] if after else None,
                       'last_row_after_stop': max(after)[1] if after else None})
    return {'schema_version': 1, 'kind': 'h02_lag_comparison', 'run_id': run_id, 'guard_seconds': GUARD_SECONDS,
            'late_seconds': LATE_SECONDS, 'other_partition_rows': other, 'repeats': result}


def run(candidate_path, client_path, log_path, out):
    """Read the inputs, compare them and write the output. Writes nothing when a check fails."""
    inputs = {name: read_input(path) for name, path in
              (('candidate', candidate_path), ('client', client_path), ('log', log_path))}
    result = compare(*(value for value, _ in inputs.values()))
    result['input_sha256'] = {name: digest for name, (_, digest) in inputs.items()}
    Path(out).write_text(json.dumps(result, indent=1, ensure_ascii=True, allow_nan=False) + '\n', encoding='utf-8')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('candidate', 'client', 'log', 'out'):
        parser.add_argument(f'--{name}', required=True)
    arguments = parser.parse_args(argv)
    try:
        run(arguments.candidate, arguments.client, arguments.log, arguments.out)
    except Failure as failure:
        print(f'h02_lag_compare_failed reason={failure.reason}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
