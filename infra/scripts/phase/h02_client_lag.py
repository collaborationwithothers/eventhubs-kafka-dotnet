#!/usr/bin/env python3
"""Copy the client's consumer lag of one finished run out of the evidence archive, for H02.

Run by the manual workflow .github/workflows/h02-client-lag.yml. docs/operations/h02-lag-log.md lists the checks, the
failure reasons and what is published. It only reads from Azure.
"""
import argparse
import http.client
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import urllib.request
import zipfile
import zlib

# The C05 extract already parses raw statistics objects, and the C18 extract it loads downloads a run artifact and one
# archive object. The C18 module is taken from the C05 one, so that both raise the same Failure class.
_spec = importlib.util.spec_from_file_location(
    'c05_throttle_extract', Path(__file__).resolve().parent / 'c05_throttle_extract.py')
_c05 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_c05)
_c18 = _c05._c18
Failure = _c18.Failure

# The workflow's first step holds the same pattern. A test keeps the two equal. The first form is K04's finished run,
# a free trial of this script before any environment time is spent.
SOURCE_RUN_PATTERN = r'^(k04-51993562432-1|h02-[0-9]{1,20}-[1-9][0-9]{0,2})$'
TOPIC = 'document-events'
REPEATS = (1, 2, 3, 4, 5)
ROLES = ('subject', 'witness')
OFFSETS = ('ls_offset', 'hi_offset', 'committed_offset', 'consumer_lag')
RAW_NAME = 'raw-000001-0000000001.jsonl'


def list_artifacts(url):
    """Return GitHub's list of one run's artifacts."""
    request = urllib.request.Request(url, headers={'Authorization': f'Bearer {os.environ["GH_TOKEN"]}',
                                                   'Accept': 'application/vnd.github+json',
                                                   'X-GitHub-Api-Version': '2022-11-28'})
    with urllib.request.build_opener(_c18._NoRedirect).open(request, timeout=60) as response:
        return json.loads(response.read())


def read_manifest(source_run_id, listing, fetch):
    """Return (artifact ID, SHA-256 of its ZIP, the archive manifest) of the run's one C0 archive artifact."""
    prefix, run, attempt = source_run_id.split('-')
    name = f'{prefix}-C0-archive-{run}-{attempt}'
    try:
        answer = listing(f'https://api.github.com/repos/{_c18.REPOSITORY}/actions/runs/{run}/artifacts'
                         f'?name={name}&per_page=100')
        found = [item for item in answer['artifacts'] if item['name'] == name]
        if len(found) != 1 or found[0]['expired'] is not False:
            raise Failure('manifest_unavailable')
        artifact_id, expected = found[0]['id'], found[0]['digest']
        # fetch_artifact gives its own reason when the download fails.
        content = fetch(artifact_id)
    except (OSError, ValueError, KeyError, TypeError, http.client.HTTPException, Failure):
        raise Failure('manifest_unavailable')
    digest = _c18.sha256(content)
    if expected != f'sha256:{digest}':
        raise Failure('manifest_hash_mismatch')
    try:
        manifest = json.loads(zipfile.ZipFile(io.BytesIO(content)).read('archive-manifest.json'))
    except (zipfile.BadZipFile, KeyError, OSError, ValueError, zlib.error, EOFError, NotImplementedError,
            RuntimeError):
        raise Failure('manifest_unavailable')
    return artifact_id, digest, manifest


def member_objects(manifest, run_id):
    """Return the members' raw statistics entries and the members that have not exactly one."""
    listed = manifest.get('objects')
    entries = [entry for entry in listed if isinstance(entry, dict)
               and entry.get('kind') == 'native_monitoring_raw' and entry.get('state') == 'verified'
               and entry.get('gap_code') is None
               and isinstance(entry.get('destination_name'), str)] if isinstance(listed, list) else []
    found, missing = [], []
    for repeat in REPEATS:
        for role in ROLES:
            segment = f'{run_id}-c0-r{repeat}-consumer-{role}'
            matching = [entry for entry in entries
                        if segment in entry['destination_name'].split('/')[:-1]
                        and entry['destination_name'].split('/')[-1] == RAW_NAME]
            if len(matching) == 1:
                found.append((repeat, role, matching[0]))
            else:
                missing.append({'repeat': repeat, 'role': role})
    if not found:
        raise Failure('member_statistics_missing')
    return found, missing


def _integer(value):
    # `type` and not `isinstance`, so that true and false are not read as 1 and 0.
    if type(value) is not int:
        raise Failure('statistics_shape_invalid')
    return value


def _partitions(report):
    """The active partitions of the topic. librdkafka's key -1 is not a partition and is left out."""
    topics = report.get('topics', {})
    if not isinstance(topics, dict):
        raise Failure('statistics_shape_invalid')
    if TOPIC not in topics:
        return []
    partitions = topics[TOPIC].get('partitions') if isinstance(topics[TOPIC], dict) else None
    if not isinstance(partitions, dict):
        raise Failure('statistics_shape_invalid')
    kept = []
    for key, entry in partitions.items():
        if not isinstance(entry, dict):
            raise Failure('statistics_shape_invalid')
        if key == '-1' or entry.get('fetch_state') != 'active':
            continue
        item = {name: _integer(entry.get(name)) for name in ('partition', *OFFSETS)}
        end, committed = item['ls_offset'], item['committed_offset']
        # An unknown end offset is negative, so no committed offset of 0 or more is below it.
        expected = end - committed if 0 <= committed <= end else -1
        if not 0 <= item['partition'] <= 31 or item['consumer_lag'] != expected:
            raise Failure('statistics_shape_invalid')
        kept.append(item)
    return kept


def project(reports):
    """Keep each report's time and the offsets of its partitions. No client, broker or host name is kept."""
    kept, previous = [], 0
    for ordinal, report in enumerate(reports, start=1):
        time = _integer(report.get('time'))
        if report.get('type') != 'consumer' or time <= 0 or time < previous:
            raise Failure('statistics_shape_invalid')
        previous = time
        kept.append({'report_ordinal': ordinal, 'time': time, 'partitions': _partitions(report)})
    return kept


def dump(value):
    return json.dumps(value, indent=1, ensure_ascii=True, allow_nan=False) + '\n'


def extract(out, source_run_id, listing=list_artifacts, fetch=_c18.fetch_artifact, command=_c18.run_az):
    """Run every check, then write the two output files. Writes nothing when a check fails."""
    if not re.fullmatch(SOURCE_RUN_PATTERN, source_run_id):
        raise Failure('source_run_invalid')
    artifact_id, artifact_digest, manifest = read_manifest(source_run_id, listing, fetch)
    account = _c18.account_of(manifest)
    found, missing = member_objects(manifest, source_run_id)
    members, objects = [], []
    with tempfile.TemporaryDirectory(prefix='h02-client-lag-spool-') as spool:
        for repeat, role, entry in found:
            name, size, digest = entry['destination_name'], entry.get('bytes'), entry.get('sha256')
            data = _c18.download(account, name, size, digest, spool, command)
            reports = project(_c05.parse_reports(data))
            members.append({'repeat': repeat, 'role': role, 'reports': reports})
            objects.append({'destination_name': name, 'bytes': size, 'sha256': digest, 'reports_read': len(reports)})
    rows = {'schema_version': 1, 'kind': 'h02_client_lag_rows', 'run_id': source_run_id, 'missing_members': missing,
            'members': members}
    receipt = {'schema_version': 1, 'kind': 'h02_client_lag_receipt',
               'github_run_id': os.environ.get('GITHUB_RUN_ID', ''),
               'github_run_attempt': int(os.environ.get('GITHUB_RUN_ATTEMPT', '0') or 0),
               'source_commit': os.environ.get('GITHUB_SHA', ''), 'source_run_id': source_run_id,
               'manifest': {'artifact_id': artifact_id, 'sha256': artifact_digest}, 'objects': objects}
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / 'h02-client-lag-rows.json').write_text(dump(rows), encoding='utf-8')
    (out / 'extract-receipt.json').write_text(dump(receipt), encoding='utf-8')


def main(argv=None, **dependencies):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-run-id', required=True)
    parser.add_argument('--out', required=True)
    arguments = parser.parse_args(argv)
    try:
        extract(arguments.out, arguments.source_run_id, **dependencies)
    except Failure as failure:
        print(f'h02_client_lag_failed reason={failure.reason}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
