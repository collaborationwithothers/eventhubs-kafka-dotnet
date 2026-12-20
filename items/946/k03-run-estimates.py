"""Estimates for plan k03-run (issue 946). Inputs: the smoke artifact (path argument), the profile values below. Not measurements."""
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
