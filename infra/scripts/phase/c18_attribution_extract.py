#!/usr/bin/env python3
"""Copy the consumer rows that explain C18's committed-but-never-processed messages out of the evidence archive.

Run once, by the manual workflow .github/workflows/c18-attribution-extract.yml, on run 46239450604 only. It checks
each archive manifest and each object against pinned SHA-256 values and writes the projection that
docs/operations/c18-attribution-extract.md describes. It only reads from Azure.
"""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile
import zlib
import http.client

REPOSITORY = 'collaborationwithothers/eventhubs-kafka-dotnet'
SOURCE_RUN_ID = '46239450604'
RUN_ID = 'c18-46239450604-1'
CONTAINER = 'run-evidence'
ACCOUNT_HOST = re.compile(r'^[a-z0-9]{3,24}\.blob\.core\.windows\.net$')

# Phase -> (archive-manifest artifact ID, SHA-256 of its archive-manifest.json member).
MANIFESTS = {
    'C0': (15303504765, '5c1ed1f49c056fe5183a25e7813e37af51a9a66f1a5355f7400cc2d05734a274'),
    'C1': (15306881303, '112552bff324adbd1a26131c770fcce045b5164212167948620ead5724621f21'),
}

# The 18 objects, as each manifest records them: phase, repeat, role, destination_name, bytes, SHA-256.
OBJECTS = (
    ('C0', 1, 'subject',
     'v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C0/objects/consumer-record/c18-46239450604-1/C0/r1/consumer/c18-46239450604-1-c0-r1-consumer-subject-cxsrq/record/000000.jsonl',
     64637, '0db52608ba74066294c091add44c7cd5c351571b5190a991eb8c88f9abde71bb'),
    ('C0', 1, 'witness',
     'v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C0/objects/consumer-record/c18-46239450604-1/C0/r1/consumer/c18-46239450604-1-c0-r1-consumer-witness-jvsxv/record/000000.jsonl',
     291426, '0cc468e0b766feeb5844e3f836846365258f57e68d2dccf2da6d50608cf16b5b'),
    ('C0', 1, 'result',
     'v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C0/objects/verifier/c18-46239450604-1/C0/r1/result.json',
     7781, '32a8597233d00cce307ed0322b1c12e2b8a14ddcf98d90ff62ee5c9f5d921b9d'),
    ('C1', 1, 'subject',
     'v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C1/objects/consumer-record/c18-46239450604-1/C1/r1/consumer/c18-46239450604-1-c1-r1-consumer-subject-pbvg5/record/000000.jsonl',
     68041, 'e0a4b59d8e6cb5f201ea78cd12b98c5d51293c31b1ff5c7f8e8c42af5ab1d6ed'),
    ('C1', 1, 'witness',
     'v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C1/objects/consumer-record/c18-46239450604-1/C1/r1/consumer/c18-46239450604-1-c1-r1-consumer-witness-qgqqr/record/000000.jsonl',
     273894, '8f159c1b068538579790d2838505cdcadca05729bbf6dbe3c1128ee56757d360'),
    ('C1', 2, 'subject',
     'v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C1/objects/consumer-record/c18-46239450604-1/C1/r2/consumer/c18-46239450604-1-c1-r2-consumer-subject-dknfg/record/000000.jsonl',
     69586, 'a25f0142104f4f570f983939e9cef4bf1929694989f52692e2b8f7b0bd8ac033'),
    ('C1', 2, 'witness',
     'v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C1/objects/consumer-record/c18-46239450604-1/C1/r2/consumer/c18-46239450604-1-c1-r2-consumer-witness-pbs6j/record/000000.jsonl',
     278659, 'a1623c2e80324f340356286a9a0e7ba28853f18b06f1aeeb8752f7801e5d399e'),
    ('C1', 3, 'subject',
     'v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C1/objects/consumer-record/c18-46239450604-1/C1/r3/consumer/c18-46239450604-1-c1-r3-consumer-subject-5mlbd/record/000000.jsonl',
     68164, '6e576f61df4dfd0a7a6a3ad4bf92d03c3e8f1ea06cee2a8e289f09c094bf9e86'),
    ('C1', 3, 'witness',
     'v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C1/objects/consumer-record/c18-46239450604-1/C1/r3/consumer/c18-46239450604-1-c1-r3-consumer-witness-xxz4d/record/000000.jsonl',
     279670, 'a19f1ffac1f41a22c703bcd8285131b7e1cd552793f30c0ad0e1de8cb56726fe'),
    ('C1', 4, 'subject',
     'v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C1/objects/consumer-record/c18-46239450604-1/C1/r4/consumer/c18-46239450604-1-c1-r4-consumer-subject-7d2rb/record/000000.jsonl',
     69586, 'd40dab1366bd9f7a86e3e3bf3fb1834c7defccfe2a45b15046a9e52d36f10e8f'),
    ('C1', 4, 'witness',
     'v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C1/objects/consumer-record/c18-46239450604-1/C1/r4/consumer/c18-46239450604-1-c1-r4-consumer-witness-dbvxw/record/000000.jsonl',
     280098, 'd2880d045f2ff2bfecd2cc8772ce0cc5552c0f38f63f1be5c2dac558836b3af5'),
    ('C1', 5, 'subject',
     'v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C1/objects/consumer-record/c18-46239450604-1/C1/r5/consumer/c18-46239450604-1-c1-r5-consumer-subject-plcn5/record/000000.jsonl',
     67780, 'c4de28385179909d1d39d7c2b16ac48c0420ca8e3c696bb815bcb58a5f26195b'),
    ('C1', 5, 'witness',
     'v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C1/objects/consumer-record/c18-46239450604-1/C1/r5/consumer/c18-46239450604-1-c1-r5-consumer-witness-cbhxs/record/000000.jsonl',
     276719, '5bc12f014b6d80303b6419bfd9218e17fba4700ba69c6902dcefc653762344cd'),
    ('C1', 1, 'result',
     'v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C1/objects/verifier/c18-46239450604-1/C1/r1/result.json',
     7781, 'c038cbff9309b710caa1d59b977ef6e8be4d1c29e8271d14ff052068b2b72b50'),
    ('C1', 2, 'result',
     'v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C1/objects/verifier/c18-46239450604-1/C1/r2/result.json',
     7845, '4bb05902f65b990753c5ca33e380c4ffb1cf47ec667da0daf5664297d6122dc1'),
    ('C1', 3, 'result',
     'v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C1/objects/verifier/c18-46239450604-1/C1/r3/result.json',
     7846, 'd73027f632056680ff23d1d07d27275b88fff2a975fcad11e9691b17b3cbb348'),
    ('C1', 4, 'result',
     'v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C1/objects/verifier/c18-46239450604-1/C1/r4/result.json',
     7878, '7fd8017a8558c8f47533868581899d8f901aade5d9de55484419d0628e5bffde'),
    ('C1', 5, 'result',
     'v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C1/objects/verifier/c18-46239450604-1/C1/r5/result.json',
     7933, '4355ee8a895fcfe4a64f2c523b9f95ccf0733e90bb172252be59db3d156e1669'),
)

PROCESSED = ('row_sequence', 'kind', 'partition', 'offset', 'processing_started_utc', 'processing_ended_utc')
COMMIT = ('row_sequence', 'kind', 'error_code', 'offsets', 'event_utc')
COMMIT_ENTRY = ('topic', 'partition', 'offset', 'error_code')
PARTITION_EVENT = ('row_sequence', 'kind', 'event', 'partitions', 'event_utc')
STOP_OBSERVED = ('row_sequence', 'kind', 'event_utc')
KEPT_KINDS = {'processed': PROCESSED, 'commit': COMMIT, 'partition_event': PARTITION_EVENT, 'stop_observed': STOP_OBSERVED}
PARTITION_KEYS = ('partition', 'start', 'end', 'observed')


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
    try:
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
    except (OSError, ValueError, KeyError, http.client.HTTPException):
        raise Failure('manifest_hash_mismatch')


def run_az(arguments):
    return subprocess.run(arguments, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False).returncode


def read_manifest(phase, fetch):
    artifact_id, expected = MANIFESTS[phase]
    try:
        member = zipfile.ZipFile(io.BytesIO(fetch(artifact_id))).read('archive-manifest.json')
    except (zipfile.BadZipFile, KeyError, OSError, zlib.error, EOFError, NotImplementedError, RuntimeError):
        raise Failure('manifest_hash_mismatch')
    if sha256(member) != expected:
        raise Failure('manifest_hash_mismatch')
    try:
        return json.loads(member)
    except ValueError:
        raise Failure('manifest_hash_mismatch')


def account_of(manifest):
    destination = manifest.get('destination') if isinstance(manifest, dict) else None
    if not isinstance(destination, dict) or destination.get('container') != CONTAINER:
        raise Failure('manifest_destination_invalid')
    host = destination.get('account_host')
    if not isinstance(host, str) or not ACCOUNT_HOST.match(host):
        raise Failure('manifest_destination_invalid')
    return host.split('.', 1)[0]


def check_objects(phase, manifest):
    listed = {}
    for entry in manifest.get('objects', []) if isinstance(manifest.get('objects'), list) else []:
        if isinstance(entry, dict):
            listed[entry.get('destination_name')] = entry
    for item in OBJECTS:
        if item[0] != phase:
            continue
        entry = listed.get(item[3])
        if (entry is None or entry.get('bytes') != item[4] or entry.get('sha256') != item[5]
                or entry.get('gap_code') is not None):
            raise Failure('manifest_object_mismatch')


def download(account, name, size, digest, spool, command):
    target = Path(spool) / 'object'
    if target.exists():
        target.unlink()
    code = command(['az', 'storage', 'blob', 'download', '--account-name', account, '--container-name', CONTAINER,
                    '--name', name, '--file', str(target), '--auth-mode', 'login', '--only-show-errors'])
    if code != 0 or not target.is_file():
        raise Failure('object_download_failed')
    data = target.read_bytes()
    target.unlink()
    if len(data) != size or sha256(data) != digest:
        raise Failure('object_hash_mismatch')
    return data


def project(row, keys):
    return {key: row[key] for key in keys}


def project_rows(data):
    """Keep only the row kinds and keys the attribution uses. Returns (kept rows, rows read)."""
    kept, read = [], 0
    try:
        for line in data.decode('utf-8').splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            read += 1
            kind = row['kind']
            if kind not in KEPT_KINDS:
                continue
            item = project(row, KEPT_KINDS[kind])
            if kind == 'commit':
                item['offsets'] = [project(entry, COMMIT_ENTRY) for entry in row['offsets']]
            kept.append(item)
    except (ValueError, KeyError, TypeError):
        raise Failure('object_parse_failed')
    return kept, read


def project_partitions(data):
    try:
        return [project(entry, PARTITION_KEYS) for entry in json.loads(data)['consumer']['partitions']]
    except (ValueError, KeyError, TypeError):
        raise Failure('object_parse_failed')


def dump(value):
    return json.dumps(value, indent=2, ensure_ascii=True, sort_keys=False) + '\n'


def extract(out, fetch=fetch_artifact, command=run_az):
    """Run every check, then write the two output files. Writes nothing when a check fails."""
    manifests = {phase: read_manifest(phase, fetch) for phase in MANIFESTS}
    accounts = {phase: account_of(manifests[phase]) for phase in MANIFESTS}
    for phase in MANIFESTS:
        check_objects(phase, manifests[phase])
    content = {}
    with tempfile.TemporaryDirectory(prefix='c18-attribution-spool-') as spool:
        for phase, repeat, role, name, size, digest in OBJECTS:
            data = download(accounts[phase], name, size, digest, spool, command)
            if role == 'result':
                content[(phase, repeat, role)] = (project_partitions(data), None, None)
            else:
                rows, read = project_rows(data)
                content[(phase, repeat, role)] = (rows, read, len(rows))
    repeats = []
    for phase, repeat in dict.fromkeys((item[0], item[1]) for item in OBJECTS):
        repeats.append({'phase': phase, 'repeat': repeat, 'partitions': content[(phase, repeat, 'result')][0],
                        'subject': content[(phase, repeat, 'subject')][0], 'witness': content[(phase, repeat, 'witness')][0]})
    rows_document = {'schema_version': 1, 'kind': 'c18_attribution_rows', 'run_id': RUN_ID, 'repeats': repeats}
    receipt = {'schema_version': 1, 'kind': 'c18_attribution_extract_receipt',
               'github_run_id': os.environ.get('GITHUB_RUN_ID', ''),
               'github_run_attempt': int(os.environ.get('GITHUB_RUN_ATTEMPT', '0') or 0),
               'source_commit': os.environ.get('GITHUB_SHA', ''), 'source_run_id': SOURCE_RUN_ID,
               'manifests': [{'phase': phase, 'artifact_id': MANIFESTS[phase][0], 'sha256': MANIFESTS[phase][1]}
                             for phase in MANIFESTS],
               'objects': [{'phase': phase, 'repeat': repeat, 'role': role, 'destination_name': name, 'bytes': size,
                            'sha256': digest, 'rows_read': content[(phase, repeat, role)][1],
                            'rows_kept': content[(phase, repeat, role)][2]}
                           for phase, repeat, role, name, size, digest in OBJECTS]}
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / 'c18-attribution-rows.json').write_text(dump(rows_document), encoding='utf-8')
    (out / 'extract-receipt.json').write_text(dump(receipt), encoding='utf-8')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True)
    arguments = parser.parse_args(argv)
    try:
        extract(arguments.out)
    except Failure as failure:
        print(f'c18_attribution_extract_failed reason={failure.reason}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
