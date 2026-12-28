#!/usr/bin/env python3
"""Writes the C05 evidence pack and proposed verdict from the counters that extract run 52308901003 copied.

Run it with `python3 -I`. The inputs are five artifact ZIPs, downloaded to one directory outside the repository and
named `<artifact id>.zip` (INPUTS lists them).

  make_results.py --inputs DIR              check everything, write results/C05/<date>.json and .md and README.md
                                            line 34, and print the README row
  make_results.py --inputs DIR --check      re-render and require byte equality with the committed files
  make_results.py --inputs DIR --self-test  run the rule of scenarios/C05/expected.yaml on the real inputs with one
                                            change per case

A failed input check prints `c05_verdict_failed: <reason>` and exits 1. An outcome other than `none_recorded` prints
`c05_verdict_stopped outcome=<outcome>` and exits 3. Both write nothing. The generator reads no network.
"""

import argparse
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
import pathlib
import sys
import tempfile
import zipfile
from datetime import datetime

ROOT = pathlib.Path(__file__).resolve().parents[4]
REPO = 'https://github.com/collaborationwithothers/eventhubs-kafka-dotnet'
DATE = '2026-12-28'
JSON_PATH = f'results/C05/{DATE}.json'
MD_PATH = f'results/C05/{DATE}.md'
README_LINE = 34

# The member table, manifests and object hashes of plan section 5.2 are the constants of the extract script.
_spec = importlib.util.spec_from_file_location('c05_throttle_extract',
                                               ROOT / 'infra/scripts/phase/c05_throttle_extract.py')
EXTRACT = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(EXTRACT)

EXTRACT_RUN = {'workflow_run_id': 52308901003, 'attempt': 1, 'event': 'workflow_dispatch', 'ref': 'main',
               'head_sha': 'f9de19135348f52640e5c135c9ba267a1b9fea69', 'created_at': '2026-12-28T13:51:53Z',
               'conclusion': 'success'}
# key -> (artifact ID, ZIP SHA-256, artifact name)
INPUTS = {
    'rows': (18056723657, '899266e2a9f00050f150719b1d8a9ee94a0e1683b9972593a279eaab2030cf8a',
             'c05-throttle-51026268123-52308901003-1'),
    'c0pods': (17538962499, 'dcbbc75968df77d3ec0305ba8731bec55e75e7fe879c1e9441240f29ff919bdd',
               'k03-C0-pods-51026268123-1'),
    'c1pods': (17546443054, 'e403d750c221aefd7a1d70773e8ccb9ed442ba68393a21a6420f9dcb43496276',
               'k03-C1-pods-51026268123-1'),
    'c0arch': (17542060369, '21af0070a89e74b655878420770f172b68f793fc1c6a764b279abee37f032710',
               'k03-C0-archive-51026268123-1'),
    'c1arch': (17547942871, '9031d7b1d320f897ac4c4d3b45f3b8d6e351e3250318dd6cb92f9bff2878b5b7',
               'k03-C1-archive-51026268123-1'),
}
EXPECTED_PATH = 'scenarios/C05/expected.yaml'
EXPECTED_SHA = '18bb0e9809c7deaa527fc8a3680a717882aa4da6bf26f7640657777e0a98666f'
K03_JSON = 'results/K03/2026-12-22.json'
K03_SHA = '7884f4a24c1e43dcafa91255862e4792bfb0ed627942dd53537a6405014fffae'
MAX_AGE_STEP = 22500000

README_ROW = ('| C05 | Fetch throttling | Not reached. In K03\'s consumer run, 15 of 20 consumers left client statistics, '
              'and none recorded a throttle time above zero. The client records only values above zero, so this is not a '
              'measured zero. The run was not built to stress fetching and shows no throttling limit. Whether a '
              'throttled fetch returns no records and no error was not tested. | untestable | '
              f'[Report]({MD_PATH}) |')
TITLE = ('# C05: no throttle time was recorded in the consumer statistics of one finished run, so fetch throttling was '
         'not reached')
OPENING = ('The 15 consumers of K03 run 51026268123 that left client statistics recorded no throttle time above zero, '
           'so the proposed verdict is `untestable`. The client records a throttle time only when it is above zero, so '
           'this means "none recorded", not "zero measured". The run was not built to stress fetching, so it shows no '
           'throttling limit, and it does not show what a throttled fetch returns.')


class Fail(Exception):
    pass


def expect(condition, reason):
    if not condition:
        raise Fail(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def key(member):
    return (member['phase'], member['repeat'], member['role'])


EXPECTED_MEMBERS = tuple((phase, repeat, role) for phase, repeat, role, *_ in EXTRACT.MEMBERS)


def load(folder):
    """Read the pinned ZIPs and return the rows, the receipt, the pod lifetimes and the archive manifests."""
    zips = {}
    for name, (artifact, digest, _) in INPUTS.items():
        data = (pathlib.Path(folder) / f'{artifact}.zip').read_bytes()
        expect(sha(data) == digest, f'artifact {artifact} differs from its pinned SHA-256')
        zips[name] = zipfile.ZipFile(io.BytesIO(data))
    rows = json.loads(zips['rows'].read('c05-throttle-rows.json'))
    receipt = json.loads(zips['rows'].read('extract-receipt.json'))
    pods, killed = {}, []
    for phase in ('C0', 'C1'):
        manifest = zips[f'{phase.lower()}arch'].read('archive-manifest.json')
        expect(sha(manifest) == EXTRACT.MANIFESTS[phase][1], f'{phase} manifest differs from its pinned SHA-256')
        entries = json.loads(manifest)['objects']
        for repeat in range(1, 6):
            for role in ('subject', 'witness'):
                job = f'{EXTRACT.RUN_ID}-{phase.lower()}-r{repeat}-consumer-{role}'
                pod, = json.loads(zips[f'{phase.lower()}pods'].read(f'{job}/pods.json'))['items']
                end = pod['status']['containerStatuses'][0]['state']['terminated']
                pods[(phase, repeat, role)] = {
                    'started': seconds(end['startedAt']), 'finished': seconds(end['finishedAt']),
                    'reason': end['reason']}
                if (phase, repeat, role) not in EXPECTED_MEMBERS:
                    gaps = [e for e in entries if f'/{job}/' in e['destination_name']
                            and 'native-monitoring' in e['destination_name']]
                    expect(gaps and all(e.get('gap_code') == 'subject_oom_killed' for e in gaps)
                           and end['reason'] == 'OOMKilled', f'{job} is not recorded as killed for memory')
                    killed.append({'phase': phase, 'repeat': repeat, 'role': role, 'reason': 'subject_oom_killed',
                                   'container_lifetime_seconds':
                                       pods[(phase, repeat, role)]['finished'] - pods[(phase, repeat, role)]['started']})
    return rows, receipt, pods, killed


def seconds(text):
    return int(datetime.fromisoformat(text.replace('Z', '+00:00')).timestamp())


def check_receipt(receipt):
    objects = [(o['phase'], o['repeat'], o['role'], o['destination_name'], o['bytes'], o['sha256'])
               for o in receipt['objects']]
    expect(objects == list(EXTRACT.OBJECTS), 'the receipt does not list the 15 objects of the plan')
    manifests = {m['phase']: (m['artifact_id'], m['sha256']) for m in receipt['manifests']}
    expect(len(receipt['manifests']) == 2 and manifests == EXTRACT.MANIFESTS,
           'the receipt does not list the 2 manifests of the plan')
    expect((receipt['github_run_id'], receipt['github_run_attempt'], receipt['source_commit'], receipt['source_run_id'])
           == (str(EXTRACT_RUN['workflow_run_id']), 1, EXTRACT_RUN['head_sha'], EXTRACT.SOURCE_RUN_ID),
           'the receipt is not from the pinned extract run')


def last_values(reports):
    """For each report, the last broker entry seen so far of every handle."""
    seen = {}
    for report in reports:
        for broker in report['brokers']:
            seen[broker['handle']] = broker
        yield report, dict(seen)


def covered(reports):
    ages = [0] + [r['age'] for r in reports]
    if any(b - a > MAX_AGE_STEP for a, b in zip(ages, ages[1:])) or reports[-1]['rxmsg_bytes'] < 1:
        return False
    fetching = {}
    for report in reports:
        current = {b['handle']: b['req_fetch'] for b in report['brokers']}
        for handle, count in fetching.items():
            if handle not in current or current[handle] < count:
                return False
        fetching = {handle: count for handle, count in current.items() if count >= 1}
    *_, (_, latest) = last_values(reports)
    return sum(b['req_fetch'] for b in latest.values()) >= 1


def assess_member(member, pod):
    reports = member['reports']
    *_, (_, latest) = last_values(reports)
    entries = [b for r in reports for b in r['brokers']]
    count = sum(b['throttle_cnt'] for b in entries)
    if any(b['throttle_cnt'] >= 1 and b['throttle_max'] >= 1 for b in entries):
        state = 'positive_recorded'
    elif count:
        state = 'zero_recorded'
    else:
        state = 'none_recorded'
    total = {name: sum(b[name] for b in latest.values())
             for name in ('req_fetch', 'req_timeouts', 'rxcorriderrs', 'disconnects', 'rxerrs')}
    windows, rates, age, received = [], [], 0, 0
    for report, seen in last_values(reports):
        rates.append((report['rxmsg_bytes'] - received) * 1000000 // (report['age'] - age))
        age, received = report['age'], report['rxmsg_bytes']
        windows.append({'report_ordinal': report['report_ordinal'], 'age': age, 'rxmsg_bytes': received,
                        'fetch_requests': sum(b['req_fetch'] for b in seen.values()),
                        'throttle_cnt': sum(b['throttle_cnt'] for b in report['brokers'])})
    return {
        'phase': member['phase'], 'repeat': member['repeat'], 'role': member['role'], 'state': state,
        'covered': covered(reports), 'reports': len(reports),
        'largest_age_step_us': max((b['age'] - a['age'] for a, b in zip(reports, reports[1:])), default=0),
        'last_age_us': reports[-1]['age'],
        'container_lifetime_seconds': pod['finished'] - pod['started'],
        'uncovered_tail_seconds': pod['finished'] - reports[-1]['time'],
        'fetch_requests': total['req_fetch'], 'rxmsg_bytes': reports[-1]['rxmsg_bytes'],
        'peak_window_bytes_per_second': max(rates),
        'req_timeouts': total['req_timeouts'], 'rxcorriderrs': total['rxcorriderrs'],
        'disconnects': total['disconnects'], 'rxerrs': total['rxerrs'],
        'throttle_cnt': count,
        'throttle_max_ms': max(b['throttle_max'] for b in entries if b['throttle_cnt']) if count else None,
        'windows': windows}


def assess(rows, pods):
    members = [assess_member(m, pods[key(m)]) for m in rows['members']]
    states = {m['state'] for m in members}
    if 'positive_recorded' in states:
        outcome = 'recorded'
    elif 'zero_recorded' in states:
        outcome = 'zero_recorded'
    elif tuple(key(m) for m in members) != EXPECTED_MEMBERS or not all(m['covered'] for m in members):
        outcome = 'inconclusive'
    else:
        outcome = 'none_recorded'
    return outcome, members


def quiet_disconnects(rows):
    """For every disconnect: how many reports earlier the handle last showed a new Fetch request (None: never)."""
    gaps = []
    for member in rows['members']:
        fetched, previous = {}, {}
        for report in member['reports']:
            ordinal = report['report_ordinal']
            for broker in report['brokers']:
                before = previous.get(broker['handle'], {'req_fetch': 0, 'disconnects': 0})
                if broker['req_fetch'] > before['req_fetch']:
                    fetched[broker['handle']] = ordinal
                for _ in range(broker['disconnects'] - before['disconnects']):
                    last = fetched.get(broker['handle'])
                    gaps.append(None if last is None else ordinal - last)
                errors = broker['rxerrs'] - before.get('rxerrs', 0)
                expect(errors == broker['disconnects'] - before['disconnects'],
                       'a disconnect without a receive error, or the reverse, needs new report text')
                previous[broker['handle']] = broker
    return gaps


def table(header, rows):
    lines = ['| ' + ' | '.join(header) + ' |', '|' + '---|' * len(header)]
    return lines + ['| ' + ' | '.join(str(cell) for cell in row) + ' |' for row in rows]


def render(rows, pods, killed):
    outcome, members = assess(rows, pods)
    if outcome != 'none_recorded':
        return outcome, None, None
    k03_bytes = (ROOT / K03_JSON).read_bytes()
    expect(sha(k03_bytes) == K03_SHA, f'{K03_JSON} differs from its pinned SHA-256')
    k03 = json.loads(k03_bytes)
    published, candidate = k03['publication'], k03['candidates']['C0']
    expected_sha = sha((ROOT / EXPECTED_PATH).read_bytes())
    expect(expected_sha == EXPECTED_SHA, f'{EXPECTED_PATH} differs from its pinned SHA-256')
    pack = {
        'scenario_definition': 'not applicable: nothing ran for C05; K03\'s is unchanged',
        'k03_scenario_definition': published['scenario_definition'],
        'expected_outcome': EXPECTED_PATH,
        'results_per_repeat': 'members',
        'validity_completion_pod_logs': K03_JSON,
        'verifier_counts': 'not applicable',
        'broker_connection_counts': 'not recomputed; not captured for consumer members',
        'versions': published['versions'], 'environment': published['environment'],
        'source_run_timings': published['timings'], 'copied_from': {'path': K03_JSON, 'sha256': K03_SHA},
        'source_run_image_digests': candidate['image_digests']}
    result = {
        'publication': {
            'item': 'C05', 'workload': 'synthetic', 'source_run': published['run'], 'extract_run': EXTRACT_RUN,
            'expected_outcome': {'path': EXPECTED_PATH, 'sha256': expected_sha},
            'proposed_verdict': 'untestable',
            'rule': f'{EXPECTED_PATH} verdict.untestable_when: H1 is none_recorded.',
            'hypotheses': {'H1_throttle_time_recorded': outcome, 'H2_throttled_fetch_response': 'not_tested'}},
        'members': members, 'not_covered': killed, 'evidence_pack': pack,
        'inputs': [{'artifact_id': artifact, 'name': name, 'zip_sha256': digest}
                   for artifact, digest, name in INPUTS.values()]}
    return outcome, json.dumps(result, indent=1, ensure_ascii=True) + '\n', report(rows, members, killed, published,
                                                                              expected_sha)


def report(rows, members, killed, published, expected_sha):
    tails = [m['uncovered_tail_seconds'] for m in members]
    lifetimes = [m['container_lifetime_seconds'] for m in members]
    timeouts = sum(m['req_timeouts'] for m in members)
    unmatched = sum(m['rxcorriderrs'] for m in members)
    # The text below says there were none. A request timeout or unmatched response needs other wording (plan 5.6).
    expect(timeouts == 0 and unmatched == 0, 'a request timeout or unmatched response needs new report text')
    dropped = [m for m in members if m['disconnects']]
    gaps = quiet_disconnects(rows)
    never, quiet = sum(g is None for g in gaps), [g for g in gaps if g is not None]
    # The disconnect text assumes what this run shows: no disconnect close to a Fetch request.
    expect(gaps and quiet and min(quiet) > 1, 'a disconnect near a Fetch request needs new report text')
    environment, versions = published['environment'], published['versions']
    native = 'https://github.com/confluentinc/librdkafka/blob/v2.16.0'
    guide = ('https://github.com/MicrosoftDocs/azure-docs/blob/1c70df976690543481b719cf55038106e6eb177b/articles/'
             'event-hubs/apache-kafka-troubleshooting-guide.md')
    run_url = f'{REPO}/actions/runs/{EXTRACT.SOURCE_RUN_ID}'
    extract_url = f'{REPO}/actions/runs/{EXTRACT_RUN["workflow_run_id"]}'
    approval = f'{REPO}/issues/1064#issuecomment-8148359518'
    member_rows = [[m['phase'], m['repeat'], m['role'], m['state'], m['reports'], m['largest_age_step_us'],
                    m['uncovered_tail_seconds'], m['fetch_requests'], m['rxmsg_bytes'],
                    m['peak_window_bytes_per_second'], m['req_timeouts'], m['rxcorriderrs'], m['disconnects']]
                   for m in members]
    lines = [
        TITLE, '', OPENING, '', 'Proposed verdict: `untestable`.', '',
        '## In plain words', '',
        'When Event Hubs slows a Kafka client down, the response says how long it was delayed. The Kafka client library '
        'writes those delays into the statistics it reports every 15 s. This report reads the statistics that the '
        'consumers of one earlier test run had left in the evidence archive. Nothing new was run against Event Hubs.',
        '',
        'No consumer recorded a delay above zero. So the statistics give no sign that this run reached the situation that '
        'Microsoft describes. They say nothing about what a consumer receives in that situation.', '',
        '## What Microsoft and librdkafka say', '',
        f'Microsoft\'s [Kafka troubleshooting guide]({guide}) says: "The delay length is returned in milliseconds as '
        '`throttle_time_ms` in the produce/fetch response." It also says: "If fetch request\'s delay exceeds request '
        'time out, Event Hubs logs the request as throttled and responds with empty set of records and no error code." '
        'The claim is therefore about a delay longer than the request timeout, not about every throttled fetch.', '',
        'These facts are from the librdkafka 2.16.0 source.', '',
        f'1. For a Fetch response of version 1 or later, the client passes the response\'s throttle time on '
        f'([rdkafka_fetcher.c]({native}/src/rdkafka_fetcher.c#L788-L794)).',
        f'2. It adds the value to the broker\'s `throttle` window only when it is above 0 '
        f'([rdkafka_op.c]({native}/src/rdkafka_op.c#L1027-L1031)).',
        f'3. Each report copies the window and clears it, so a count covers the time since the previous report '
        f'([rdavg.h]({native}/src/rdavg.h#L139), [rdkafka.c]({native}/src/rdkafka.c#L2025)).',
        f'4. Other response types feed the same window ([rdkafka_buf.h]({native}/src/rdkafka_buf.h#L837)), so a value '
        'is not proof that a fetch was throttled.',
        f'5. `req.Fetch` counts the Fetch requests sent on each broker handle, the client\'s object for one broker '
        f'connection ([rdkafka.c]({native}/src/rdkafka.c#L2027)).',
        f'6. The client gives up on a Fetch after `socket.timeout.ms` plus `fetch.wait.max.ms`, 60500 ms in this run\'s '
        f'baseline, and counts it in `req_timeouts` ([rdkafka_fetcher.c]({native}/src/rdkafka_fetcher.c#L3601-L3605)). '
        'It also closes the connection once the timed-out requests reach `socket.max.fails`, which the baseline sets to '
        f'1 ([rdkafka_broker.c]({native}/src/rdkafka_broker.c#L1088)).',
        f'7. After a metadata response the client can remove a broker handle '
        f'([rdkafka_metadata.c]({native}/src/rdkafka_metadata.c#L474-L532)), and a report lists only the handles that '
        f'still exist ([rdkafka.c]({native}/src/rdkafka.c#L1921)).', '',
        '## What was read', '',
        f'The run is K03\'s consumer run [{EXTRACT.SOURCE_RUN_ID}]({run_url}), on `main` at '
        f'`{EXTRACT.SOURCE_COMMIT}`. It was chosen because it put by far the most bytes through consumers: '
        '300000-byte messages at 20 per second for 90 s, which is 6.0 MB/s '
        '([K03 profile](../../scenarios/profiles/k03-consumer.yaml)). The other consumer profiles offer at most '
        '0.13 MB/s. The workload is synthetic.', '',
        f'The run had 20 consumers: a subject and a witness in five repeats of two configurations, C0 and C1. In C1 '
        f'the subject had a lower memory limit. {len(members)} consumers left statistics. The other {len(killed)}, the '
        f'C1 subjects, were killed for memory after {min(k["container_lifetime_seconds"] for k in killed)} to '
        f'{max(k["container_lifetime_seconds"] for k in killed)} s and left none, because a consumer writes its '
        'statistics to storage only when it finishes.', '',
        f'A read-only job, [run {EXTRACT_RUN["workflow_run_id"]}]({extract_url}), copied the counters out of the '
        'archive. It checked each object against its pinned SHA-256. No host, topic, partition, offset or message '
        'content was copied.', '',
        '## Results by member', '',
        f'All {len(members)} members are covered: the first report\'s age and each step between reports were at most '
        '22500000 microseconds, each sent '
        'Fetch requests and received message bytes, and no broker handle that had sent a Fetch request disappeared or '
        f'lowered its count. The members lived {min(lifetimes)} to {max(lifetimes)} s. The time after the last report, '
        f'which the statistics do not cover, was {min(tails)} to {max(tails)} s.', '',
        'No member had a request timeout or an unmatched response. `req_timeouts` counts every request type, not only '
        'Fetch. A count of 0 unmatched responses is weak evidence, because a timed-out request closes its connection '
        'and a late response on it is normally never read.', '',
        f'{len(dropped)} members, all in C0, recorded {len(gaps)} disconnects. The other {len(members) - len(dropped)} '
        f'recorded none. {never} of the disconnects were on a broker handle that had never sent a Fetch request. The '
        f'other {len(quiet)} were on a handle whose last new Fetch request appeared {min(quiet)} or more reports, at '
        f'least {(min(quiet) - 1) * 15} s, earlier. A closed connection loses any response still waiting on it. But the '
        'client gives up on a Fetch after 60500 ms and counts it, and it counted none. So no Fetch was waiting on these '
        'connections (inference). Each disconnect came with one receive error (`rxerrs`) on the same handle in the same '
        'report. The statistics do not show who closed the connections or why. The handle timings come from the '
        f'[extract run]({extract_url})\'s rows, in an artifact that expires on 2027-03-28; the results JSON holds only '
        'the member totals.', '',
        'The largest age step is in microseconds. Bytes are message bytes received. Peak bytes/s is the largest receive '
        'rate over one report window.', '',
        *table(['Config', 'Repeat', 'Role', 'State', 'Reports', 'Largest age step', 'Uncovered end (s)',
                'Fetch requests', 'Bytes received', 'Peak bytes/s', 'Timeouts', 'Unmatched', 'Disconnects'],
               member_rows), '',
        '## Hypotheses', '',
        f'The rules are in [expected.yaml](../../{EXPECTED_PATH}) (SHA-256 `{expected_sha}`), merged before the values '
        'were seen.', '',
        '- **H1: did any of the 15 members record a throttle time above zero?** Outcome `none_recorded`: all 15 members '
        'are covered and every throttle count is 0. The rule then gives `untestable`.',
        '- **H2: does a throttled fetch return an empty record set and no error code?** Not tested. Client statistics do '
        'not hold the record set or the error code of a single fetch response, so no value of H1 can answer this.', '',
        '## Not tested', '',
        '- What a throttled fetch returns.',
        '- Where throttling starts. The run was built to test a memory limit, not to stress fetching.',
        '- The five killed members.',
        '- The time after each member\'s last report.',
        '- A broker handle that the client removed before any report showed a Fetch request on it, or removed and added '
        'again between two reports with a Fetch count at least as high as before.',
        '- The statistics do not name the Fetch version. At version 0 the client reads no throttle time.', '',
        '## Evidence', '',
        *table(['Entry', 'C05'], [
            ['Scenario definition', 'Not applicable: nothing ran for C05. K03\'s is unchanged: '
                                    '[scenario.yaml](../../scenarios/K03/scenario.yaml)'],
            ['Expected outcome', f'[expected.yaml](../../{EXPECTED_PATH})'],
            ['Results per repeat', f'The {len(members)} members above, and [the results JSON]({DATE}.json)'],
            ['Validity, completion, pod logs', f'[K03\'s results](../K03/2026-12-22.json), unchanged'],
            ['Verifier counts', 'Not applicable to C05, left absent. K03\'s are in its results'],
            ['Broker connection counts', 'Not recomputed. K03\'s are linked and say `not captured` for consumer members'],
            ['Versions', f'Confluent.Kafka `{versions["confluent_kafka"]}`, librdkafka `{versions["librdkafka"]}`, '
                         f'copied from K03\'s results (SHA-256 `{K03_SHA}`)'],
            ['Environment', f'{environment["namespace_sku"]}, {environment["processing_units"]} processing unit, '
                            f'`{environment["region"]}`, node size `{environment["node_size"]}` (inferred, as K03 '
                            'records), copied from K03\'s results'],
            ['Run times', f'Source run created {published["run"]["created_at"]}; extract run created '
                          f'{EXTRACT_RUN["created_at"]}'],
            ['Verdict and summary', 'Above']]), '',
        f'Hari [accepted two deviations]({approval}) from [ADR-019](../../docs/adr/ADR-019.md) for C05 only. First, '
        'this report publishes consumer statistics that the generator checks and the verifier does not, including '
        'fields that no decision rule reads. Second, it gives no broker connection count for the consumer members.', '',
        'No verifier output decides C05. The generator is '
        '[make_results.py](../../docs/operations/evidence/issue-1064-c05-verdict/make_results.py), and '
        '[its receipt](../../docs/operations/evidence/issue-1064-c05-verdict/receipt.md) lists the inputs.', '']
    return '\n'.join(lines)


def outputs(folder):
    rows, receipt, pods, killed = load(folder)
    check_receipt(receipt)
    outcome, result, markdown = render(rows, pods, killed)
    if outcome != 'none_recorded':
        return outcome, None
    readme = (ROOT / 'README.md').read_text(encoding='utf-8').split('\n')
    expect(readme[README_LINE - 1].startswith('| C05 |'), f'README.md line {README_LINE} is not the C05 row')
    readme[README_LINE - 1] = README_ROW
    return outcome, {JSON_PATH: result, MD_PATH: markdown, 'README.md': '\n'.join(readme)}


def self_test(folder):
    rows, receipt, pods, killed = load(folder)

    def member(data, index=0):
        return data['members'][index]

    def outcome(change):
        data = copy.deepcopy(rows)
        change(data)
        return assess(data, pods)[0]

    def entry(data):
        return member(data)['reports'][1]['brokers'][0]

    def throttle(maximum):
        def change(data):
            entry(data).update(throttle_cnt=1, throttle_max=maximum)
        return change

    def step(size):
        """Make the step before the third report `size` microseconds, keeping every later step."""
        def change(data):
            reports = member(data)['reports']
            shift = reports[1]['age'] + size - reports[2]['age']
            for report in reports[2:]:
                report['age'] += shift
        return change

    def first_age(value):
        def change(data):
            shift = value - member(data)['reports'][0]['age']
            for report in member(data)['reports']:
                report['age'] += shift
        return change

    def handle(counts):
        """Give one new handle the listed Fetch counts in the first reports; None leaves it out of that report."""
        def change(data):
            reports = member(data)['reports']
            for ordinal, report in enumerate(reports):
                count = counts[ordinal] if ordinal < len(counts) else counts[-1]
                if count is not None:
                    report['brokers'].append(dict(report['brokers'][0], handle=99, req_fetch=count, throttle_cnt=0))
        return change

    def drop(data):
        del data['members'][0]

    def no_bytes(data):
        member(data)['reports'][-1]['rxmsg_bytes'] = 0

    def no_fetch(data):
        for report in member(data)['reports']:
            for broker in report['brokers']:
                broker['req_fetch'] = 0

    def both(data):
        throttle(1)(data)
        del data['members'][-1]

    def run_main(inputs, loaded=None):
        """Run the generator with its output root in an empty folder. Returns the exit code, output and files."""
        real_load, real_root = load, ROOT
        output = io.StringIO()
        with tempfile.TemporaryDirectory() as root:
            globals()['ROOT'] = pathlib.Path(root)
            if loaded:
                globals()['load'] = lambda _: loaded
            try:
                with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
                    code = main(['--inputs', str(inputs)])
                return code, output.getvalue(), list(pathlib.Path(root).iterdir())
            finally:
                globals()['load'], globals()['ROOT'] = real_load, real_root

    cases = [
        ('real inputs', lambda data: None, 'none_recorded'),
        ('positive value', throttle(1), 'recorded'),
        ('count with maximum 0', throttle(0), 'zero_recorded'),
        ('age step at the limit', step(MAX_AGE_STEP), 'none_recorded'),
        ('age step above the limit', step(MAX_AGE_STEP + 1), 'inconclusive'),
        ('first age at the limit', first_age(MAX_AGE_STEP), 'none_recorded'),
        ('first age above the limit', first_age(MAX_AGE_STEP + 1), 'inconclusive'),
        ('fetching handle disappears', handle([9, None]), 'inconclusive'),
        ('fetch count falls', handle([9, 3]), 'inconclusive'),
        ('idle handle disappears', handle([0, None]), 'none_recorded'),
        ('no message bytes', no_bytes, 'inconclusive'),
        ('member removed', drop, 'inconclusive'),
        ('no Fetch request', no_fetch, 'inconclusive'),
        ('positive value and removed member', both, 'recorded'),
        ('empty input', lambda data: data['members'].clear(), 'inconclusive'),
    ]
    for name, change, wanted in cases:
        got = outcome(change)
        expect(got == wanted, f'self-test {name}: {got}, expected {wanted}')
        if wanted != 'none_recorded':
            data = copy.deepcopy(rows)
            change(data)
            code, text, written = run_main(folder, (data, receipt, pods, killed))
            expect((code, text, written) == (3, f'c05_verdict_stopped outcome={wanted}\n', []),
                   f'self-test {name}: the generator did not stop with exit 3 and write nothing')
    result = render(rows, pods, killed)[1]
    expect(all(m['throttle_cnt'] == 0 and m['throttle_max_ms'] is None for m in json.loads(result)['members']),
           'self-test: a member without a recorded value must have count 0 and a null maximum')

    broken = copy.deepcopy(receipt)
    broken['objects'][0]['sha256'] = '0' * 64
    code, _, written = run_main(folder, (rows, broken, pods, killed))
    expect((code, written) == (1, []), 'self-test: a changed object hash in the receipt was accepted')
    with tempfile.TemporaryDirectory() as changed:
        for artifact, _, _ in INPUTS.values():
            data = bytearray((pathlib.Path(folder) / f'{artifact}.zip').read_bytes())
            if artifact == INPUTS['rows'][0]:
                data[len(data) // 2] ^= 1
            (pathlib.Path(changed) / f'{artifact}.zip').write_bytes(data)
        code, _, written = run_main(changed)
        expect((code, written) == (1, []), 'self-test: a changed byte in the rows artifact was accepted')
    print(f'PASS self-test: {len(cases) + 3} checks')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs', required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--self-test', action='store_true')
    arguments = parser.parse_args(argv)
    try:
        if arguments.self_test:
            self_test(arguments.inputs)
            return 0
        outcome, files = outputs(arguments.inputs)
        if files is None:
            print(f'c05_verdict_stopped outcome={outcome}')
            return 3
        for name, text in files.items():
            path = ROOT / name
            if arguments.check:
                expect(path.read_bytes() == text.encode('utf-8'), f'{name} differs from a fresh render')
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(text.encode('utf-8'))
    except Fail as failure:
        print(f'c05_verdict_failed: {failure}', file=sys.stderr)
        return 1
    print('PASS check' if arguments.check else README_ROW)
    return 0


if __name__ == '__main__':
    sys.exit(main())
