"""Estimates for plan k03-run (issue 946). Inputs: the first smoke artifact (path argument 1), the confirmation smoke artifact (optional path argument 2), the profile values below. Not measurements."""
import json, sys, datetime as dt
MiB = 1048576
def P(s): return dt.datetime.fromisoformat(s.replace('Z', '+00:00'))
d = json.load(open(sys.argv[1]))
rates = []
for t in d['trials']:
    ls = P(t['loadgen']['started_at'])
    for role in ('subject', 'witness'):
        m = t['members'][role]
        last = P(m['resource']['last']['event_utc'])
        r = m['processed']['rows'] / (last - ls).total_seconds()
        rates.append(r)
        mx = m['resource']['maximum']; la = m['resource']['last']
        print(f"trial {t['trial']} {role}: rows {m['processed']['rows']} over {(last-ls).total_seconds():.1f} s from load start -> {r:.3f}/s;"
              f" max memory_current {mx['memory_current']/MiB:.1f} MiB, max gc_committed {mx['gc_committed_bytes']/MiB:.1f} MiB,"
              f" last-row current-committed {(la['memory_current']-la['gc_committed_bytes'])/MiB:.1f} MiB")
rate = min(rates)
print(f"processing rate per member: min {min(rates):.3f}/s max {max(rates):.3f}/s; planning rate {rate:.3f}/s")
t4 = d['trials'][3]; s = t4['members']['subject']
print('trial 4 subject last row', s['resource']['last']['event_utc'], 'load start', t4['loadgen']['started_at'],
      'seconds', (P(s['resource']['last']['event_utc']) - P(t4['loadgen']['started_at'])).total_seconds())
def mean(buckets):
    return sum(sz*w for sz, w in buckets) / sum(w for _, w in buckets)
smoke = [mean([(1024,1)])]*2 + [mean([(150000,99),(900000,1)])] + [mean([(1024,1)])]*2
new = [mean([(300000,1)])]*5
for name, kinds in (('smoke k03-consumer', smoke), ('proposed', new)):
    print(f"{name}: mean payload {sum(kinds)/5:.1f} bytes")
queue = 65536 * 1024
lead = 35  # largest measured member start to load start in K02 run 50249211496 C0 (23 to 35 s)
def scenario(name, R, D, Pm, W):
    N = R * D; rs = R / 2
    growth = (rs - rate) * Pm
    full = queue / growth if growth > 0 else None
    backlog_end = (rs - rate) * D * Pm
    c0 = (N / 2) / rate + lead
    c1_worst = N / rate + lead
    print(f"{name}: R={R}/s D={D}s N={N} bytes/s offered={R*Pm/1e6:.2f} MB/s subject growth={growth/1024:.0f} KiB/s"
          f" queue(64 MiB) full at {full:.0f} s" if full else f"{name}: no growth", end='')
    print(f"; subject backlog at load end {backlog_end/MiB:.1f} MiB; C0 drain ends {c0:.0f} s after member start;"
          f" C1 worst (kill before processing) {c1_worst:.0f} s; window {W} s margin {W - c1_worst:.0f} s")
Psmoke = sum(smoke)/5; Pnew = sum(new)/5
scenario('smoke load, 480 s window', 30, 240, Psmoke, 480)
scenario('proposed A, 480 s window', 20, 90, Pnew, 480)
scenario('alt B 150 KB 20/s 90 s', 20, 90, 151500.0, 480)
# how long the subject's 64 MiB queue stays full under A: backlog bytes above the queue drain at rate*P
be=(10-rate)*90*Pnew; full=queue/((10-rate)*Pnew); print(f'A: queue full from {full:.0f} s to {90+(be-queue)/(rate*Pnew):.0f} s after load start')
# K02 phase budget margin
print('K02 repeat 5 start minus repeat 1 start: C0 2035 s, C1 2064 s; threshold CONSUMER_PHASE_SECONDS - RESERVE =', 7200-5100)
print('proposed K03 phase budget 5100 + 4*600 =', 5100 + 4*600, '; threshold', 5100 + 4*600 - 5100)
print('witness alone with the C1 lead of 38 s:', round(1800 / rate + 38), 's')
# Environment-time estimates (plan k03-run, Q2, Q3, Q7). Inputs: job records read through the GitHub REST API on 2026-12-20.
# Each workflow job applies and destroys its own ephemeral layer (AGENTS.md hard safety rule 6), so environment time is the sum of job durations.
def seconds(a, b): return (P(b) - P(a)).total_seconds()
k02_jobs = [seconds('2026-12-18T07:54:35Z', '2026-12-18T09:11:16Z'), seconds('2026-12-18T09:31:21Z', '2026-12-18T10:41:10Z')]  # run 50249211496: probe (C0), full-C3 (C1)
k02_wall = seconds('2026-12-18T07:34:21Z', '2026-12-18T10:41:11Z')
print(f"K02 scenario run 50249211496: jobs {k02_jobs} s, environment {sum(k02_jobs)/3600:.2f} h, wall {k02_wall/3600:.2f} h")
print(f"K03 scenario run (same window, shape and repeat count): environment about {sum(k02_jobs)/3600:.2f} h, wall about {k02_wall/3600:.2f} h")
longer = (1400 - 480) * 10  # Q2 (B): a 1400 s window instead of 480 s, ten repeats
print(f"Q2 (B): {longer} s more, about {longer/3600:.2f} h more environment time; about {(sum(k02_jobs)+longer)/3600:.2f} h in all")
smoke_job = seconds('2026-12-20T14:53:57Z', '2026-12-20T15:45:02Z') + seconds('2026-12-20T15:45:07Z', '2026-12-20T15:46:00Z')  # run 50638086005: smoke, stop
print(f"K03 smoke run 50638086005: jobs {smoke_job:.0f} s ({smoke_job/3600:.2f} h); confirmation smoke with the new load about {smoke_job/3600:.2f} h (each trial waits for both members' 480 s windows, which the load does not shorten)")
print(f"Q4 (A): the latest repeat start moves from {7200-5100} s to {7500-5100} s of a phase; K02's fifth starts were {2400-2035} s (C0) and {2400-2064} s (C1) below 2400")

# Plan k03-run revision 3 (decision 7894102036): the basis of the candidate limits of the limit smoke (3G).
# Inputs: both smoke artifacts, read as data; job records of run 50668005092 read through the GitHub REST API on 2026-12-20.
if len(sys.argv) > 2:
    runs = {'50638086005': d, '50668005092': json.load(open(sys.argv[2]))}
    idle, floor = [], []
    for run, doc in runs.items():
        for t in doc['trials']:
            for role in ('subject', 'witness'):
                m = t['members'][role]
                idle.append(m['resource']['first']['memory_current'])
            s = t['members']['subject']; mx = s['resource']['maximum']
            print(f"run {run} trial {t['trial']} limit {t['subject_memory_limit_mib']} MiB: subject {s['container']['reason']} {s['container']['exit_code']},"
                  f" processed {s['processed']['rows']}, memory_current max {mx['memory_current']/MiB:.1f} MiB, memory_peak max {mx['memory_peak']/MiB:.1f} MiB,"
                  f" gc_committed max {mx['gc_committed_bytes']/MiB:.1f} MiB, margin to limit {t['subject_memory_limit_mib'] - mx['memory_peak']/MiB:.1f} MiB")
            if t['subject_memory_limit_mib'] == 256:
                floor.append(mx['gc_committed_bytes'])
    print(f"first-row memory_current of every member, both runs: {min(idle)/MiB:.1f} to {max(idle)/MiB:.1f} MiB")
    gc_floor = max(floor) / MiB
    print(f"GC floor: largest gc_committed_bytes max of a 256 MiB subject, both runs: {gc_floor:.1f} MiB;"
          f" the smallest limit whose 75 percent exceeds it: {gc_floor/0.75:.1f} MiB")
    for limit in (240, 224, 208, 192):
        print(f"candidate {limit} MiB: GC heap hard limit default {0.75*limit:.0f} MiB ({0.75*limit - gc_floor:.1f} MiB above the GC floor);"
              f" {limit/(max(idle)/MiB):.1f} times the largest first-row memory_current")
    confirm = seconds('2026-12-20T19:32:49Z', '2026-12-20T20:22:08Z') + seconds('2026-12-20T20:22:12Z', '2026-12-20T20:23:04Z')  # run 50668005092: smoke, stop
    print(f"K03 confirmation smoke run 50668005092: jobs {confirm:.0f} s ({confirm/3600:.2f} h); limit smoke (same trials, windows and load) about {confirm/3600:.2f} h")
