#!/usr/bin/env python3
"""Recount two finished runs with the independent counter and compare with the judge's published counts.

"Judge" is the program that produced the consumer counts in each run's candidate.json. The counter is
judge_recount_counter.py, which shares no code with it. Run once, by the manual workflow
.github/workflows/judge-recount.yml. It checks each archive manifest and candidate file against a pinned SHA-256,
takes each object's name, size and SHA-256 from the checked manifest, and only reads from Azure.
docs/operations/judge-recount.md says what becomes public. The log is public too, so only fixed text is printed.
A difference between the two counts is a finding, not a failure: the script still exits 0.
"""
import argparse
import hashlib
import http.client
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
import judge_recount_counter as counter  # noqa: E402  (the path line above has to come first)

REPOSITORY = 'collaborationwithothers/eventhubs-kafka-dotnet'
CONTAINER = 'run-evidence'
ACCOUNT_HOST = re.compile(r'^[a-z0-9]{3,24}\.blob\.core\.windows\.net$')
MANIFEST_MEMBER = 'archive-manifest.json'
CANDIDATE_MEMBER = 'candidate.json'
# A repeat is one run of the same experiment; both scenario.yaml files set "repeats: 5".
REPEATS = 5
ROLES = ('subject', 'witness')
CAP = 200

# scenarios/C03/scenario.yaml and scenarios/C01/scenario.yaml, consumer_processing: window_ms, kill_count and
# slow_message.mode. They are constants so that a later edit of a scenario cannot change this recount.
CASES = {
    ('C03', 'C0'): {'window_ms': 360000, 'kill_count': None, 'slow_mode': 'inline'},
    ('C03', 'C1'): {'window_ms': 360000, 'kill_count': None, 'slow_mode': 'pause'},
    ('C01', 'C0'): {'window_ms': 360000, 'kill_count': 1, 'slow_mode': None},
    ('C01', 'C1'): {'window_ms': 360000, 'kill_count': 1, 'slow_mode': None},
}

# One entry per configuration: the run, and for the archive manifest and the candidate file the artifact ID,
# the SHA-256 of the file inside the artifact ZIP and its size.
CONFIGURATIONS = (
    {'scenario': 'C03', 'configuration': 'C0', 'source_run_id': '44562323424',
     'manifest': (14558051290, '19acf2f9ca967b1778cd75a474a9224b99e8c0d1f069f61cfa377ffedd450a10', 135860),
     'candidate': (14557021737, '2cf06532f472cb2bf0fc8b4f71ba0f23ace3aec0bb69585b153ca6de68540baf', 15148)},
    {'scenario': 'C03', 'configuration': 'C1', 'source_run_id': '44562323424',
     'manifest': (14568811998, '388adf58f4d7e6d382bc7dd2bf4d77a7f977bc48300a431883068cb89d832f26', 135850),
     'candidate': (14566219424, '2052d4eed484e12224919fcf151f7dd10b8b2b3d7387ae2026cd6b2733fd6d96', 15133)},
    {'scenario': 'C01', 'configuration': 'C0', 'source_run_id': '45124695288',
     'manifest': (14870530520, '0d7cd201bc7e9d1cbb18db622b75e16c1c4084a38f08c91e5b710a46be281e94', 128592),
     'candidate': (14867803464, '0448245936d7d27756b17088a81c17c208d8349451ac5a262202e9649d37929f', 14560)},
    {'scenario': 'C01', 'configuration': 'C1', 'source_run_id': '45124695288',
     'manifest': (14896405743, 'eb2d4f785a3e89ac5b2993e023177ffc934ffabcec49649b7a6d01de86ab8573', 128592),
     'candidate': (14895402374, '779a2625b0f7f817d6caa3ba1a62a6aace909be0263996af314e1979b98e149d', 14565)},
)

CONSUMER_KINDS = ('consumer_record', 'consumer_registration', 'consumer_completion')
CONSUMER_NAME = re.compile(r'/objects/consumer-record/.+/r(\d+)/consumer/([^/]+)/'
                           r'(registration\.json|completion\.json|record/[0-9]+\.jsonl)$')
LEDGER_NAME = re.compile(r'/objects/ledger/.+/r(\d+)/producer/[^/]+/publication/(ledger\.jsonl)$')
VERIFIER_NAME = re.compile(r'/objects/verifier/.+/r(\d+)/(consumer-start\.json|result\.json)$')

DOWNLOAD_ATTEMPTS = 3
DOWNLOAD_PAUSE_SECONDS = 5

STATUSES = ('complete_valid', 'invalid', 'incomplete')
COUNT_KEYS = ('processed_once', 'processed_again', 'processed_again_extra_rows', 'committed_never_processed')
# The C03 "membership" answer: what happened to the slow message and who held its partition.
MEMBERSHIP_KEYS = ('slow_partition', 'slow_offset', 'slow_processed_rows', 'subject_lost_rows',
                   'subject_revoked_rows', 'witness_assigned_rows', 'witness_assigned_slow_partition_during_slow',
                   'witness_takeover_microseconds', 'subject_commit_entries_after_lost')
UTC_TEXT = re.compile(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d{1,7})?(Z|\+00:00)')


class Failure(Exception):
    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


def sha256(data):
    return hashlib.sha256(data).hexdigest()


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch_artifact(artifact_id):
    """Download a run artifact ZIP. The token goes to api.github.com only, never to the redirect target."""
    url = f'https://api.github.com/repos/{REPOSITORY}/actions/artifacts/{artifact_id}/zip'
    opener = urllib.request.build_opener(_NoRedirect)
    request = urllib.request.Request(url, headers={'Authorization': f'Bearer {os.environ["GH_TOKEN"]}',
                                                   'Accept': 'application/vnd.github+json',
                                                   'X-GitHub-Api-Version': '2022-11-28'})
    try:
        response = opener.open(request, timeout=120)
    except urllib.error.HTTPError as error:
        if error.code not in (301, 302, 303, 307, 308):
            raise
        target = error.headers['Location']
        if not target or not target.startswith('https://'):
            raise
        response = urllib.request.urlopen(urllib.request.Request(target), timeout=300)
    with response:
        return response.read()


def run_az(arguments):
    return subprocess.run(arguments, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False).returncode


def read_member(pin, member, fetch, reason):
    """Returns the parsed JSON of one pinned file inside an artifact ZIP."""
    artifact_id, expected, size = pin
    try:
        data = zipfile.ZipFile(io.BytesIO(fetch(artifact_id))).read(member)
        if len(data) != size or sha256(data) != expected:
            raise Failure(reason)
        return json.loads(data)
    except (zipfile.BadZipFile, KeyError, OSError, ValueError, zlib.error, EOFError, NotImplementedError,
            RuntimeError, http.client.HTTPException):
        raise Failure(reason)


def account_of(manifest):
    destination = manifest.get('destination') if isinstance(manifest, dict) else None
    if not isinstance(destination, dict) or destination.get('container') != CONTAINER:
        raise Failure('manifest_destination_invalid')
    host = destination.get('account_host')
    if not isinstance(host, str) or not ACCOUNT_HOST.match(host):
        raise Failure('manifest_destination_invalid')
    return host.split('.', 1)[0]


def classify_entry(entry):
    """Returns (repeat, role or None, file) for an object the recount reads, else None."""
    kind, name = entry.get('kind'), entry.get('destination_name')
    name = name if isinstance(name, str) else ''
    if kind in CONSUMER_KINDS:
        match = CONSUMER_NAME.search(name)
        # The role is part of the member's pod name.
        roles = [role for role in ROLES if match and f'-consumer-{role}-' in match.group(2)]
        file = match.group(3) if match else ''
        expected = {'consumer_registration': 'registration.json', 'consumer_completion': 'completion.json'}.get(kind)
        fits = file == expected if expected else file.startswith('record/')
        if len(roles) != 1 or not fits or entry.get('repeat') != int(match.group(1)):
            raise Failure('manifest_object_mismatch')
        return entry['repeat'], roles[0], file
    pattern = {'producer_publication': LEDGER_NAME, 'verifier_output': VERIFIER_NAME}.get(kind)
    match = pattern.search(name) if pattern else None
    if not match:
        return None
    if entry.get('repeat') != int(match.group(1)):
        raise Failure('manifest_object_mismatch')
    return entry['repeat'], None, match.group(2)


def select_objects(manifest):
    """Returns the objects to read. Refuses a gap code (the archive's mark for an object it could not copy)."""
    listed = manifest.get('objects')
    if not isinstance(listed, list) or not all(isinstance(entry, dict) for entry in listed):
        raise Failure('manifest_object_mismatch')
    selected = {}
    for entry in listed:
        if entry.get('kind') in CONSUMER_KINDS and entry.get('gap_code') is not None:
            raise Failure('manifest_object_mismatch')
        found = classify_entry(entry)
        if found is None:
            continue
        size, digest = entry.get('bytes'), entry.get('sha256')
        if (entry.get('gap_code') is not None or found in selected or not isinstance(size, int)
                or not isinstance(digest, str)):
            raise Failure('manifest_object_mismatch')
        selected[found] = {'kind': entry['kind'], 'name': entry['destination_name'], 'bytes': size, 'sha256': digest}
    if {key[0] for key in selected} != set(range(1, REPEATS + 1)):
        raise Failure('manifest_object_mismatch')
    for repeat in range(1, REPEATS + 1):
        keys = [key for key in selected if key[0] == repeat]
        needed = [(repeat, None, file) for file in ('ledger.jsonl', 'consumer-start.json', 'result.json')]
        needed += [(repeat, role, 'registration.json') for role in ROLES]
        records = {key[1] for key in keys if key[2].startswith('record/')}
        # A completion receipt may be absent (a killed member). The counter judges that.
        if any(key not in selected for key in needed) or records != set(ROLES):
            raise Failure('manifest_object_mismatch')
    return selected


def download(account, item, spool, command, pause=time.sleep):
    target = Path(spool) / 'object'
    if target.exists():
        target.unlink()
    # The approval covers one run of 170 downloads, so a passing network fault must not end it.
    for attempt in range(DOWNLOAD_ATTEMPTS):
        if attempt:
            pause(DOWNLOAD_PAUSE_SECONDS)
        code = command(['az', 'storage', 'blob', 'download', '--account-name', account, '--container-name', CONTAINER,
                        '--name', item['name'], '--file', str(target), '--auth-mode', 'login', '--only-show-errors'])
        if code == 0 and target.is_file():
            break
    else:
        raise Failure('object_download_failed')
    data = target.read_bytes()
    target.unlink()
    if len(data) != item['bytes'] or sha256(data) != item['sha256']:
        raise Failure('object_hash_mismatch')
    return data


def broker_of(result_bytes):
    """Only what was read from the broker is taken from the judge's result file: partitions and stored offsets."""
    try:
        consumer = json.loads(result_bytes)['consumer']
        return {'partitions': [{key: entry[key] for key in ('partition', 'start', 'end', 'observed')}
                               for entry in consumer['partitions']],
                'offset_read': consumer['offset_read']}
    except (ValueError, KeyError, TypeError):
        raise Failure('object_parse_failed')


def build_folder(folder, case, contents):
    """Writes the counter's input folder. contents maps (role or None, file) to the object's bytes."""
    for (role, file), data in contents.items():
        if file == 'result.json':
            file, data = 'broker.json', json.dumps(broker_of(data)).encode()
        target = folder / role / file if role else folder / file
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    (folder / 'case.json').write_text(json.dumps(case), encoding='utf-8')


def whole(value):
    """An integer or nothing. Booleans and text are never published as numbers."""
    return value if type(value) is int else None


def time_text(value):
    return value if isinstance(value, str) and UTC_TEXT.fullmatch(value) else None


def answer(scenario, status, counts, membership, microseconds, reason):
    """The published form of one side's answer. Anything with an unexpected shape or type stops the run."""
    def number(value):
        if value is not None and type(value) is not int:
            raise Failure(reason)
        return value

    if status not in STATUSES:
        raise Failure(reason)
    if counts is not None:
        if not isinstance(counts, dict) or set(counts) != set(COUNT_KEYS):
            raise Failure(reason)
        counts = {key: number(counts[key]) for key in COUNT_KEYS}
    out = {'status': status, 'counts': counts}
    if scenario == 'C03':
        if membership is not None:
            if not isinstance(membership, dict) or set(membership) != set(MEMBERSHIP_KEYS):
                raise Failure(reason)
            membership = {key: membership[key] if type(membership[key]) is bool else number(membership[key])
                          for key in MEMBERSHIP_KEYS}
        out['membership'] = membership
    else:
        out['reassignment_microseconds'] = number(microseconds)
    return out


def judge_answers(scenario, candidate):
    """Returns {repeat: the judge's answer} from candidate.json repeats[].consumer."""
    try:
        answers = {}
        for entry in candidate['repeats']:
            consumer = entry['consumer']
            timing = consumer.get('reassignment') or {}
            answers[entry['repeat']] = answer(scenario, consumer['status'], consumer['counts'],
                                              consumer.get('membership'), timing.get('microseconds'),
                                              'candidate_parse_failed')
        if len(candidate['repeats']) != REPEATS or set(answers) != set(range(1, REPEATS + 1)):
            raise Failure('candidate_parse_failed')
        return answers
    except (KeyError, TypeError, AttributeError):
        raise Failure('candidate_parse_failed')


def count(scenario, folder):
    """Runs the counter. Its error text can quote row data, so only a fixed reason leaves here."""
    try:
        got = counter.count_repeat(folder)
        reasons = got['reasons']
        by_attempt = got['counts_by_attempt']
        if by_attempt is not None:
            by_attempt = {key: whole(by_attempt[key]) for key in COUNT_KEYS}
        out = answer(scenario, got['status'], got['counts'], got['membership'], got['reassignment_microseconds'],
                     'count_failed')
    except Exception:
        raise Failure('count_failed')
    return {'status': out.pop('status'), 'reasons': reasons, 'counts': out.pop('counts'),
            'counts_by_attempt': by_attempt, **out}


def is_equal(judge, mine):
    """The judge publishes one set of counts, so both of the counter's counts have to match it."""
    return all(mine[key] == value for key, value in judge.items()) and mine['counts_by_attempt'] == judge['counts']


def member_rows(folder):
    """The rows of both members, each tagged with its role. Unreadable lines are skipped: the counter reports them."""
    rows = []
    for role in ROLES:
        for path in sorted((folder / role / 'record').glob('*.jsonl'), key=lambda item: item.name):
            for line in path.read_bytes().split(b'\n'):
                try:
                    row = json.loads(line.decode('utf-8-sig'))
                except ValueError:
                    continue
                if isinstance(row, dict):
                    rows.append((role, row))
    return rows


def capped(entries):
    return {'entries': entries[:CAP], 'cut': len(entries) > CAP}


def same_node(folder):
    """True when both members ran on one node, or None when a registration does not say. The names stay private."""
    names = []
    for role in ROLES:
        registration = json.loads((folder / role / 'registration.json').read_bytes())
        names.append(registration.get('node_name') if isinstance(registration, dict) else None)
    return names[0] == names[1] if all(isinstance(name, str) and name for name in names) else None


def commit_entries(row):
    """The partition, offset and error code of each entry of one commit row."""
    listed = row.get('offsets') if isinstance(row.get('offsets'), list) else []
    return [{key: whole(entry.get(key)) for key in ('partition', 'offset', 'error_code')}
            for entry in listed if isinstance(entry, dict)]


def explain(folder):
    """The rows a reader needs to see why the two answers differ. No key, ID, name or setting is copied."""
    broker = json.loads((folder / 'broker.json').read_bytes())
    read = broker.get('offset_read')
    offsets = read.get('offsets') if isinstance(read, dict) else None
    stored = {entry.get('partition'): whole(entry.get('offset'))
              for entry in (offsets if isinstance(offsets, list) else []) if isinstance(entry, dict)}
    partitions = [{'partition': whole(p['partition']), 'start': whole(p['start']), 'end': whole(p['end']),
                   'stored_offset': stored.get(p['partition'])} for p in broker['partitions']]

    rows = member_rows(folder)
    handled = {}
    events, slow, kills, commits = [], [], [], []
    for role, row in rows:
        base = {'role': role, 'row_sequence': whole(row.get('row_sequence'))}
        if row.get('kind') == 'processed':
            times = {key: time_text(row.get(key)) for key in ('processing_started_utc', 'processing_ended_utc')}
            partition, offset = whole(row.get('partition')), whole(row.get('offset'))
            handled.setdefault((partition, offset), []).append({**base, **times})
            if row.get('slow') is True:
                slow.append({**base, 'partition': partition, 'offset': offset, **times})
        elif row.get('kind') == 'partition_event':
            held = row.get('partitions') if isinstance(row.get('partitions'), list) else []
            events.append({**base,
                           'event': row.get('event') if row.get('event') in ('assigned', 'revoked', 'lost') else None,
                           'partitions': [whole(item) for item in held],
                           'event_utc': time_text(row.get('event_utc'))})
        elif row.get('kind') == 'kill_intent':
            kills.append({**base, 'partition': whole(row.get('partition')), 'offset': whole(row.get('offset')),
                          'event_utc': time_text(row.get('event_utc'))})
        elif row.get('kind') == 'commit':
            commits.append({**base, 'error_code': whole(row.get('error_code')), 'entries': commit_entries(row),
                            'event_utc': time_text(row.get('event_utc'))})

    odd = []
    for p in partitions:
        for offset in range(p['start'] or 0, p['end'] or 0):
            found = handled.get((p['partition'], offset), [])
            if len(found) != 1 and len(odd) <= CAP:
                odd.append({'partition': p['partition'], 'offset': offset, 'rows': found[:CAP],
                            'rows_cut': len(found) > CAP})
    return {'partitions': capped(partitions), 'offsets_without_exactly_one_processed_row': capped(odd),
            'partition_events': capped(events), 'slow_rows': capped(slow), 'kill_rows': capped(kills),
            'commit_rows': capped(commits), 'members_on_same_node': same_node(folder)}


def recount_configuration(spec, fetch, command, work):
    """Returns (the public comparison, the receipt entry) of one scenario configuration."""
    scenario, configuration = spec['scenario'], spec['configuration']
    manifest = read_member(spec['manifest'], MANIFEST_MEMBER, fetch, 'manifest_hash_mismatch')
    account = account_of(manifest)
    selected = select_objects(manifest)
    candidate = read_member(spec['candidate'], CANDIDATE_MEMBER, fetch, 'candidate_hash_mismatch')
    judge = judge_answers(scenario, candidate)
    case = {'scenario': scenario, 'configuration': configuration, **CASES[(scenario, configuration)]}

    repeats = []
    for repeat in range(1, REPEATS + 1):
        contents = {(role, file): download(account, item, work, command)
                    for (number, role, file), item in selected.items() if number == repeat}
        folder = Path(work) / f'{scenario}-{configuration}-r{repeat}'
        build_folder(folder, case, contents)
        mine = count(scenario, folder)
        entry = {'repeat': repeat, 'judge': judge[repeat], 'counter': mine, 'equal': is_equal(judge[repeat], mine)}
        if not entry['equal']:
            try:
                entry['explain'] = explain(folder)
            except (ValueError, KeyError, TypeError, AttributeError, OSError):
                raise Failure('object_parse_failed')
        repeats.append(entry)

    heading = {'scenario': scenario, 'configuration': configuration, 'source_run_id': spec['source_run_id']}
    files = {name: dict(zip(('artifact_id', 'sha256', 'bytes'), spec[name])) for name in ('manifest', 'candidate')}
    # Destination names hold pod names, so only the last part of each name is published.
    objects = [{'repeat': number, 'role': role, 'kind': item['kind'], 'file': file.rsplit('/', 1)[-1],
                'bytes': item['bytes'], 'sha256': item['sha256']}
               for (number, role, file), item in selected.items()]
    return {**heading, 'repeats': repeats}, {**heading, **files, 'objects': objects}


def dump(value):
    return json.dumps(value, indent=2, ensure_ascii=True, sort_keys=False) + '\n'


def recount(out, fetch=fetch_artifact, command=run_az):
    """Run every check and count, then write the two output files. Writes nothing when a check fails."""
    with tempfile.TemporaryDirectory(prefix='judge-recount-') as work:
        results = [recount_configuration(spec, fetch, command, work) for spec in CONFIGURATIONS]
    document = {'schema_version': 1, 'kind': 'judge_recount', 'synthetic': True,
                'configurations': [comparison for comparison, _ in results]}
    receipt = {'schema_version': 1, 'kind': 'judge_recount_receipt',
               'github_run_id': os.environ.get('GITHUB_RUN_ID', ''),
               'github_run_attempt': int(os.environ.get('GITHUB_RUN_ATTEMPT', '0') or 0),
               'source_commit': os.environ.get('GITHUB_SHA', ''),
               'configurations': [entry for _, entry in results]}
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / 'judge-recount.json').write_text(dump(document), encoding='utf-8')
    (out / 'recount-receipt.json').write_text(dump(receipt), encoding='utf-8')
    for comparison in document['configurations']:
        same = sum(entry['equal'] for entry in comparison['repeats'])
        print(f'judge_recount scenario={comparison["scenario"]} configuration={comparison["configuration"]} '
              f'equal={same} of={len(comparison["repeats"])}')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True)
    arguments = parser.parse_args(argv)
    try:
        recount(arguments.out)
    except Failure as failure:
        print(f'judge_recount_failed reason={failure.reason}', file=sys.stderr)
        return 1
    except Exception:
        # A traceback in the public log could quote a name or a row.
        print('judge_recount_failed reason=unexpected_error', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
