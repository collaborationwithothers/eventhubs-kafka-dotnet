"""Estimates for items/1078/plan-h02-run.md. Every printed number is an estimate from a simulation, not a measurement.

One repeat is simulated: the load generator's own key and target rules, one member per loaded partition, a fixed
processing delay, auto-commit every 5 s, a client report every 15 s and a log evaluation every 60 s. The start times of the
load, the reports and the evaluations are swept. It prints how many log rows can be compared and how wide the
client's range is for them.
"""
import bisect
import statistics
import zlib

RATE, SECONDS, DELAY, OVERHEAD, WINDOW, TARGETS = 1, 180, 7.0, 0.05, 900, (0, 16)
EVENTS = RATE * SECONDS


def arrivals():
    """Partition -> due seconds after the load starts: five events for each document, the key CRC-32 rule of PartitionTarget.cs."""
    due = {target: [] for target in TARGETS}
    for ordinal in range(EVENTS):
        key = f'tenant01-d{ordinal // 5}'
        due[TARGETS[zlib.crc32(key.encode()) % len(TARGETS)]].append(ordinal / RATE)
    return due


def member(due, load_start, commit_phase):
    """(end offset times, commit steps) of one partition; offsets start at 0."""
    ends, now = [load_start + value for value in due], 0.0
    done = []
    for arrival in ends:
        now = max(now, arrival) + DELAY + OVERHEAD
        done.append(now)
    commits, tick = [], commit_phase
    while tick <= WINDOW:
        commits.append((tick, bisect.bisect_right(done, tick)))
        tick += 5
    return ends, done, commits


def main():
    due = arrivals()
    print('messages per partition', {key: len(value) for key, value in due.items()})
    counts, drained, lags, minute = [], [], [], []
    now_width, narrow, growing = [], [], []
    for load_start in (22, 28, 34):
        for report_phase in range(0, 15, 3):
            for log_phase in range(0, 60, 7):
                rows = tight = growth = 0
                for partition in TARGETS:
                    ends, done, commits = member(due[partition], load_start, 1.7)
                    drained.append(done[-1])
                    times = [item[0] for item in commits]
                    end = lambda t: bisect.bisect_right(ends, t)
                    com = lambda t: commits[max(bisect.bisect_right(times, t) - 1, 0)][1]
                    reports = list(range(report_phase, WINDOW, 15))
                    for t in range(log_phase, WINDOW, 60):
                        def span(start):
                            low = [r for r in reports if r + 1 <= start - 1]
                            high = [r for r in reports if r >= t + 1]
                            if not low or not high or com(low[-1]) < 1:
                                return None
                            a, b = low[-1], high[0]
                            return max(end(a) - com(b) - 1, 0), max(end(b) - com(a) - 1, 0)
                        wide, near = span(t - 60), span(t)
                        if wide is None or near is None:
                            continue
                        lag = max(end(r) - com(r) for r in (max(r for r in reports if r + 1 <= t - 1), min(r for r in reports if r >= t + 1)))
                        if lag < 2:
                            continue
                        rows += 1
                        lags.append(lag)
                        minute.append(wide[1] - wide[0])
                        now_width.append(near[1] - near[0])
                        tight += near[1] - near[0] <= 4
                        growth += t < load_start + SECONDS
                        assert near[0] <= max(end(t) - com(t) - 1, 0) <= near[1]
                counts.append(rows)
                narrow.append(tight)
                growing.append(growth)
    print('last message processed, seconds after the member starts: at most', round(max(drained), 1), 'of', WINDOW)
    print('compared live rows (client lag 2 or more at one of the two reports) in one repeat, both partitions: min', min(counts), 'max', max(counts))
    print('of these, range at the event time at most 4 wide: min', min(narrow), '; while the load runs: min', min(growing))
    print('largest lag', max(lags))
    print('range width at the event time: median', statistics.median(now_width), 'max', max(now_width))
    print('range width with the minute before: median', statistics.median(minute), 'max', max(minute))
    steady = WINDOW - 34 - SECONDS - 60 - 15 - 2
    print('steady seconds for a stopped group in the next repeat: at least', steady, '=> rows per partition at least', steady // 60)
    base = (72 + 77) / 2
    print('job minutes, from the two K04 jobs (77 and 72 min, 480 s window) with a', WINDOW, 's window:', round(base + 5 * (WINDOW - 480) / 60))


main()
