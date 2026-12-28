"""Estimates for items/1078/plan-h02-run.md. Every printed number is an estimate from a simulation, not a measurement.

One repeat is simulated: the load generator's own key and target rules, one member per loaded partition, a fixed
processing delay, auto-commit every 5 s, a client report every 15 s and a log evaluation every 60 s. The start times of the
load, the reports and the evaluations are swept. Rows are counted with the definitions of section 3A.4 of the plan.
"""
from bisect import bisect_right
from statistics import median
import zlib

RATE, SECONDS, DELAY, OVERHEAD, WINDOW, TARGETS = 1, 300, 4.5, 0.05, 900, (0, 16)
COMMIT_PHASE, NARROW = 1.7, 8


def arrivals():
    """Partition -> due seconds after the load starts: five events for each document, the key rule of PartitionTarget.cs."""
    due = {target: [] for target in TARGETS}
    for ordinal in range(RATE * SECONDS):
        key = f'tenant01-d{ordinal // 5}'
        due[TARGETS[zlib.crc32(key.encode()) % len(TARGETS)]].append(ordinal / RATE)
    return due


def main():
    due = arrivals()
    counts = {name: [] for name in ('compared', 'narrow', 'while_growing')}
    finished, lags, widths, late_widths = 0, [], [], []
    for load_start in (22, 28, 34):
        for report_phase in range(0, 15, 3):
            for log_phase in range(0, 60, 7):
                total = dict.fromkeys(counts, 0)
                for partition in TARGETS:
                    ends, now, done = [load_start + value for value in due[partition]], 0.0, []
                    for arrival in ends:
                        now = max(now, arrival) + DELAY + OVERHEAD
                        done.append(now)
                    finished = max(finished, now)

                    def end(t):
                        return bisect_right(ends, t)

                    def committed(t):
                        return bisect_right(done, COMMIT_PHASE + 5 * ((t - COMMIT_PHASE) // 5))

                    reports = range(report_phase, WINDOW, 15)
                    for t in range(log_phase, WINDOW, 60):
                        lower = [r for r in reports if r + 1 <= t - 1]
                        early = [r for r in reports if r + 1 <= t - 61]
                        upper = [r for r in reports if r >= t + 1]
                        if not lower or not early or not upper or committed(early[-1]) < 1:
                            continue
                        a, b, c = lower[-1], upper[0], early[-1]
                        first, last = end(a) - committed(a), end(b) - committed(b)
                        if max(first, last) < 2:
                            continue
                        width = max(end(b) - committed(a) - 1, 0) - max(end(a) - committed(b) - 1, 0)
                        total['compared'] += 1
                        total['narrow'] += width <= NARROW
                        total['while_growing'] += last > first
                        lags += [first, last]
                        widths.append(width)
                        late_widths.append(max(end(b) - committed(c) - 1, 0) - max(end(c) - committed(b) - 1, 0))
                for name in counts:
                    counts[name].append(total[name])
    print('messages per partition', {key: len(value) for key, value in due.items()})
    print('first and last due second per partition', {key: (value[0], value[-1]) for key, value in due.items()})
    print('last message processed, seconds after the member starts: at most', round(finished), 'of', WINDOW)
    print('one member with both partitions would need', round(RATE * SECONDS * (DELAY + OVERHEAD)), 's')
    for name in counts:
        print(f'{name} in one repeat, both partitions: min {min(counts[name])} max {max(counts[name])}')
    print('largest client lag', max(lags))
    print('range width at the event time: median', median(widths), 'max', max(widths))
    print('range width with the minute before: median', median(late_widths), 'max', max(late_widths))
    steady = WINDOW - 34 - SECONDS - 60 - 15 - 2
    print('steady seconds for a stopped group in the next repeat: at least', steady, '=> rows per partition at least', steady // 60)
    print('minutes of the workload job, from the 77 min of K04 phase C0 (480 s window):', round(77 + 5 * (WINDOW - 480) / 60))
    print('four repeats, from the 529 s between K04 repeat starts (480 s window):', 4 * (529 + WINDOW - 480), 's')


main()
