#!/usr/bin/env python3
"""Read the consumer lag rows of one finished run from Log Analytics, for H02.

Run by the manual workflow .github/workflows/h02-lag-log.yml. docs/operations/h02-lag-log.md lists the checks, the
failure reasons and the published columns. It only reads, and it never prints what `az` returns, because that can hold
resource names and subscription IDs.
"""
import argparse
from datetime import datetime, timedelta, timezone
import http.client
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import urllib.request

# The C18 extract already has an opener that refuses redirects, so the GitHub token cannot reach another host.
_spec = importlib.util.spec_from_file_location(
    'c18_attribution_extract', Path(__file__).resolve().parent / 'c18_attribution_extract.py')
_c18 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_c18)
Failure = _c18.Failure

REPOSITORY = _c18.REPOSITORY
SMOKE_RUN_ID = 'c09s-52369573744-1'
# The workflow's first step holds the same pattern. A test keeps the two equal.
SOURCE_RUN_PATTERN = r'^(c09s-52369573744-1|h02-[0-9]{1,20}-[1-9][0-9]{0,2})$'
SMOKE_WORKFLOW = '.github/workflows/c09-commit-smoke.yml'
SCENARIO_WORKFLOW = '.github/workflows/scenario.yml'
# Log rows arrive some time after the event, so the query waits this long after the source run.
LATE_ROW_WAIT = timedelta(hours=2)
# A backstop only: the workflow's `az` wrapper already stops each call after 60 s.
COMMAND_SECONDS = 90
ROW_LIMIT = 50000
API = 'https://api.loganalytics.azure.com'
# The token audience differs from the query host on purpose: docs/operations/h02-lag-log.md, "The query".
AUDIENCE = 'https://api.loganalytics.io'
# The codes a failed `az` command may name, in the order they are printed. Only these words leave the script,
# never the command's own text.
ERROR_CODES = (
    # The `az` login wrapper, scripts/azure-cli-session/az.
    'azure_cli_session_timeout', 'azure_cli_session_authentication_failed', 'azure_cli_session_assertion_expired',
    'azure_cli_session_configuration_invalid', 'azure_cli_session_control_rejected',
    # The token request.
    'AADSTS500011', 'AADSTS500014', 'AADSTS50001', 'AADSTS50105', 'AADSTS65001', 'AADSTS700016', 'AADSTS7000112',
    # The query service.
    'InsufficientAccessError', 'UnauthorizedClient', 'AuthorizationFailedError', 'InvalidAuthenticationTokenAudience',
    'InvalidAuthenticationToken', 'AuthenticationFailed', 'BadArgumentError', 'SyntaxError', 'PathNotFoundError',
    # Azure Resource Manager.
    'AuthorizationFailed', 'ResourceNotFound', 'ResourceGroupNotFound', 'SubscriptionNotFound',
    # The network.
    'NameResolutionError', 'NewConnectionError', 'ConnectTimeoutError', 'ReadTimeoutError', 'ProxyError', 'SSLError')

GUID = r'[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}'
WORKSPACE_ID = (rf'/subscriptions/{GUID}/resourceGroups/[^/\s]+'
                r'/providers/Microsoft\.OperationalInsights/workspaces/[^/\s]+')
COLUMNS = ['TimeGenerated', 'eventTimestamp_s', 'EntityName_s', 'ChildEntityType_s', 'ChildEntityName_s',
           'PartitionId_s', 'Count_d']
TIME_GENERATED = r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]{1,7})?Z'
# The text form of the event time is not documented, so any short time-like text is kept unchanged.
EVENT_TIMESTAMP = r'[0-9AaPpMmTZz:./+\- ]{1,40}'
PARTITION = r'[0-9]|[12][0-9]|3[01]'
QUERY = '''AzureDiagnostics
| where TimeGenerated between (datetime(START) .. datetime(END))
| where ActivityName_s == "ConsumerLag" or TaskName_s == "ConsumerLag"
| where ChildEntityName_s startswith "RUN-c"
| project TimeGenerated, eventTimestamp_s, EntityName_s, ChildEntityType_s, ChildEntityName_s, PartitionId_s, Count_d
| order by ChildEntityName_s asc, PartitionId_s asc, TimeGenerated asc
| take 50001'''


def fetch_run(url):
    """Return GitHub's record of one workflow run attempt."""
    request = urllib.request.Request(url, headers={'Authorization': f'Bearer {os.environ["GH_TOKEN"]}',
                                                   'Accept': 'application/vnd.github+json',
                                                   'X-GitHub-Api-Version': '2022-11-28'})
    with urllib.request.build_opener(_c18._NoRedirect).open(request, timeout=60) as response:
        return json.loads(response.read())


def run_az(arguments):
    return subprocess.run(arguments, capture_output=True, timeout=COMMAND_SECONDS, check=False)


def clock():
    return datetime.now(timezone.utc)


def stamp(moment):
    return moment.strftime('%Y-%m-%dT%H:%M:%SZ')


def source_window(source_run_id, fetch, now):
    """Check the source run and return (its start text, its update text, START, END) for the query."""
    if not re.fullmatch(SOURCE_RUN_PATTERN, source_run_id):
        raise Failure('source_run_invalid')
    _, run, attempt = source_run_id.split('-')
    workflow = SMOKE_WORKFLOW if source_run_id == SMOKE_RUN_ID else SCENARIO_WORKFLOW
    try:
        record = fetch(f'https://api.github.com/repos/{REPOSITORY}/actions/runs/{run}/attempts/{attempt}')
        path, status = record['path'], record['status']
    except (OSError, ValueError, KeyError, TypeError, http.client.HTTPException):
        raise Failure('source_run_unreadable')
    if path != workflow or status != 'completed':
        raise Failure('source_run_invalid')
    try:
        started, updated = record['run_started_at'], record['updated_at']
        start = datetime.strptime(started, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)
        end = datetime.strptime(updated, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc) + LATE_ROW_WAIT
    except (KeyError, TypeError, ValueError, OverflowError):
        raise Failure('source_run_unreadable')
    if now() < end:
        raise Failure('source_run_too_recent')
    return started, updated, stamp(start), stamp(end)


def workspace_resource_id(secret):
    try:
        value = json.loads(secret)['log_analytics_workspace_id']
    except (KeyError, TypeError, ValueError, RecursionError):
        raise Failure('workspace_id_invalid')
    # `terraform output -json` wraps each value in an object; a bare value is accepted too.
    if isinstance(value, dict) and 'value' in value:
        value = value['value']
    if not isinstance(value, str) or not re.fullmatch(WORKSPACE_ID, value, re.IGNORECASE):
        raise Failure('workspace_id_invalid')
    return value


def command_failure(reason, name, exit_value, stderr=b''):
    """Return the failure of one `az` command, with the fields that say which command failed and how."""
    text = stderr.decode('utf-8', 'replace')
    # A code counts only as a whole word, so that a longer code is not read as a shorter one.
    codes = [code for code in ERROR_CODES if re.search(rf'(?<!\w){code}(?!\w)', text)]
    failure = Failure(reason)
    failure.detail = f' command={name} exit={exit_value} code={",".join(codes) or "none"}'
    return failure


def az(arguments, command, name):
    """Run one `az` command and return its standard output. `name` is what a failure line calls it."""
    try:
        result = command(arguments)
    except subprocess.TimeoutExpired:
        raise command_failure('query_failed', name, 'time_limit')
    except OSError:
        raise command_failure('query_failed', name, 'not_started')
    if result.returncode:
        forbidden = any(code in result.stderr for code in (b'InsufficientAccessError', b'AuthorizationFailed'))
        raise command_failure('query_forbidden' if forbidden else 'query_failed', name, result.returncode,
                              result.stderr)
    return result.stdout


def run_query(resource_id, query, command):
    output = az(['az', 'monitor', 'log-analytics', 'workspace', 'show', '--ids', resource_id,
                 '--query', 'customerId', '--output', 'tsv', '--only-show-errors'], command, 'workspace')
    customer = output.decode('utf-8', 'replace').strip()
    if not re.fullmatch(GUID, customer):
        raise Failure('workspace_id_invalid')
    with tempfile.TemporaryDirectory(prefix='h02-lag-log-') as folder:
        body = Path(folder) / 'query.json'
        body.write_text(json.dumps({'query': query}), encoding='utf-8')
        output = az(['az', 'rest', '--method', 'post', '--url', f'{API}/v1/workspaces/{customer}/query',
                     '--resource', AUDIENCE, '--headers', 'Content-Type=application/json', '--body', f'@{body}',
                     '--output', 'json', '--only-show-errors'], command, 'query')
    try:
        return json.loads(output)
    except (ValueError, RecursionError):
        raise command_failure('query_failed', 'query', 0)


def table_rows(answer):
    if isinstance(answer, dict) and 'error' in answer:
        # A 200 answer can carry both rows and an error. Such rows are incomplete.
        raise Failure('query_partial')
    try:
        (table,) = answer['tables']
        names = [column['name'] for column in table['columns']]
        rows = table['rows']
    except (KeyError, TypeError, ValueError):
        raise Failure('result_shape_invalid')
    if (names != COLUMNS or not isinstance(rows, list)
            or not all(isinstance(row, list) and len(row) == len(COLUMNS) for row in rows)):
        raise Failure('result_shape_invalid')
    if len(rows) > ROW_LIMIT:
        raise Failure('too_many_rows')
    if not rows:
        raise Failure('no_lag_rows')
    return rows


def _text(value, pattern):
    if not isinstance(value, str) or not re.fullmatch(pattern, value):
        raise Failure('row_invalid')
    return value


def project(row, run_id):
    """Check every value of one row. Only values with a closed form are published, so no resource name can leave."""
    time_generated, event_timestamp, entity, child_type, group, partition, count = row
    _text(time_generated, TIME_GENERATED)
    _text(event_timestamp, EVENT_TIMESTAMP)
    if re.search(GUID, event_timestamp):
        raise Failure('row_invalid')
    _text(entity, 'document-events')
    _text(child_type, 'ConsumerGroup')
    _text(group, re.escape(run_id) + '-c[0-9]-r[1-9]-consumers')
    _text(partition, PARTITION)
    # `type` and not `isinstance`, so that true and false are not read as 1 and 0.
    if type(count) is not int and not (type(count) is float and math.isfinite(count) and count.is_integer()):
        raise Failure('row_invalid')
    return {'time_generated': time_generated, 'event_timestamp': event_timestamp, 'consumer_group': group,
            'partition': int(partition), 'count_d': int(count)}


def dump(value):
    return json.dumps(value, indent=1, ensure_ascii=True, allow_nan=False) + '\n'


def extract(out, source_run_id, fetch=fetch_run, command=run_az, now=clock):
    """Run every check, then write the two output files. Writes nothing when a check fails."""
    started, updated, start, end = source_window(source_run_id, fetch, now)
    resource_id = workspace_resource_id(os.environ.get('S_PERSISTENT_OUTPUTS'))
    query = QUERY.replace('START', start).replace('END', end).replace('RUN', source_run_id)
    queried_at = stamp(now())
    rows = [project(row, source_run_id) for row in table_rows(run_query(resource_id, query, command))]
    distinct = {(row['consumer_group'], row['partition'], row['event_timestamp']) for row in rows}
    document = {'schema_version': 1, 'kind': 'h02_lag_log_rows', 'run_id': source_run_id, 'rows': rows}
    receipt = {'schema_version': 1, 'kind': 'h02_lag_log_receipt',
               'github_run_id': os.environ.get('GITHUB_RUN_ID', ''),
               'github_run_attempt': int(os.environ.get('GITHUB_RUN_ATTEMPT', '0') or 0),
               'source_commit': os.environ.get('GITHUB_SHA', ''), 'source_run_id': source_run_id,
               'source_run_started_at': started, 'source_run_updated_at': updated, 'queried_at': queried_at,
               'table': 'AzureDiagnostics', 'query': query, 'rows': len(rows),
               'repeated_rows': len(rows) - len(distinct)}
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / 'h02-lag-log-rows.json').write_text(dump(document), encoding='utf-8')
    (out / 'read-receipt.json').write_text(dump(receipt), encoding='utf-8')


def main(argv=None, **dependencies):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-run-id', required=True)
    parser.add_argument('--out', required=True)
    arguments = parser.parse_args(argv)
    try:
        extract(arguments.out, arguments.source_run_id, **dependencies)
    except Failure as failure:
        # Only a failed `az` command has a detail.
        print(f'h02_lag_log_failed reason={failure.reason}{getattr(failure, "detail", "")}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
