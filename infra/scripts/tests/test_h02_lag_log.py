"""Offline checks for the H02 lag log read (plan h02-lag-log, requirements R1 to R9). All data is synthetic."""
import contextlib
import copy
import importlib.util
import io
import json
import os
from datetime import datetime, timezone
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
from unittest import mock

import yaml

ROOT = Path(__file__).resolve().parents[3]
WORKFLOW = ROOT / '.github/workflows/h02-lag-log.yml'
C05_WORKFLOW = ROOT / '.github/workflows/c05-throttle-extract.yml'
SCRIPT = ROOT / 'infra/scripts/phase/h02_lag_log.py'
_spec = importlib.util.spec_from_file_location('h02_lag_log', SCRIPT)
module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(module)

RUN = 'c09s-52369573744-1'
GROUP = RUN + '-c1-r1-consumers'
SUBSCRIPTION = '11111111-2222-3333-4444-555555555555'
CUSTOMER = '66666666-7777-8888-9999-000000000000'
WORKSPACE = 'law-synthetic'
RESOURCE_ID = (f'/subscriptions/{SUBSCRIPTION}/resourceGroups/rg-synthetic/providers/'
               f'Microsoft.OperationalInsights/workspaces/{WORKSPACE}')
SECRET = json.dumps({'log_analytics_workspace_id': {'value': RESOURCE_ID}})
NOW = '2026-12-29T00:00:00Z'


def row(time, event, partition, count):
    return [time, event, 'document-events', 'ConsumerGroup', GROUP, partition, count]


def table(rows=None):
    rows = [row('2026-12-28T20:19:01.123Z', '12/28/2026 8:19:00 PM', '0', 589.0),
            row('2026-12-28T20:20:01.123Z', '12/28/2026 8:20:00 PM', '0', 0),
            row('2026-12-28T20:19:01.123Z', '12/28/2026 8:19:00 PM', '16', -1)] if rows is None else rows
    return {'name': 'PrimaryResult', 'columns': [{'name': name, 'type': 'string'} for name in module.COLUMNS],
            'rows': rows}


class Fixture:
    def __init__(self):
        self.run_id = RUN
        self.record = {'status': 'completed', 'path': '.github/workflows/c09-commit-smoke.yml',
                       'run_started_at': '2026-12-28T19:33:03Z', 'updated_at': '2026-12-28T20:28:25Z'}
        self.clock = NOW
        self.secret = SECRET
        self.customer = CUSTOMER
        self.answer = {'tables': [table()]}
        self.output = None
        # Command number (0 show, 1 query) -> (exit code, standard error) or an exception to raise.
        self.broken = {}
        self.requests, self.commands, self.bodies = [], [], []

    def fetch(self, url):
        self.requests.append(url)
        if isinstance(self.record, Exception):
            raise self.record
        return self.record

    def command(self, arguments):
        number = len(self.commands)
        self.commands.append(arguments)
        if arguments[1] == 'rest':
            body = arguments[arguments.index('--body') + 1]
            self.bodies.append(json.loads(Path(body[1:]).read_text()))
        broken = self.broken.get(number)
        if isinstance(broken, Exception):
            raise broken
        if broken:
            return subprocess.CompletedProcess(arguments, broken[0], b'', broken[1])
        if arguments[1] == 'monitor':
            output = (self.customer + '\n').encode()
        else:
            output = json.dumps(self.answer).encode() if self.output is None else self.output
        return subprocess.CompletedProcess(arguments, 0, output, b'')

    def now(self):
        return datetime.strptime(self.clock, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)


class LagLogTest(unittest.TestCase):
    def run_main(self, fixture):
        """Returns (exit code, standard output, standard error, output files as text or None for no folder)."""
        environment = {'GITHUB_RUN_ID': '7', 'GITHUB_RUN_ATTEMPT': '1', 'GITHUB_SHA': 'a' * 40}
        if fixture.secret is not None:
            environment['S_PERSISTENT_OUTPUTS'] = fixture.secret
        output, error = io.StringIO(), io.StringIO()
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ, environment, clear=True), \
                contextlib.redirect_stdout(output), contextlib.redirect_stderr(error):
            out = Path(folder) / 'out'
            code = module.main(['--source-run-id', fixture.run_id, '--out', str(out)], fetch=fixture.fetch,
                               command=fixture.command, now=fixture.now)
            files = {path.name: path.read_text() for path in out.iterdir()} if out.exists() else None
        return code, output.getvalue(), error.getvalue(), files

    def assert_fails(self, fixture, reason):
        """Every failure also meets R9: one line on standard error and no output folder."""
        self.assertEqual(self.run_main(fixture), (1, '', f'h02_lag_log_failed reason={reason}\n', None))

    def assert_passes(self, fixture):
        code, output, error, files = self.run_main(fixture)
        self.assertEqual((code, output, error), (0, '', ''))
        return {name: json.loads(text) for name, text in files.items()}

    def test_workflow_matches_c05_extract(self):
        expected = yaml.load(C05_WORKFLOW.read_text(), Loader=yaml.BaseLoader)
        expected['name'] = 'H02 lag log'
        expected['run-name'] = 'H02 lag log issue #${{ inputs.issue_number }}'
        expected['on']['workflow_dispatch']['inputs']['source_run_id'] = {
            'description': 'Run ID whose consumer lag rows to read, for example c09s-52369573744-1',
            'type': 'string', 'required': 'true'}
        budget_step = next(step for step in expected['jobs']['authorize']['steps'] if step['id'] == 'budget')
        budget_step['run'] = budget_step['run'].replace('c05-throttle-extract.yml', 'h02-lag-log.yml')
        job = expected['jobs']['extract']
        job['env']['SOURCE_RUN_ID'] = '${{ inputs.source_run_id }}'
        steps = {step['id']: step for step in job['steps']}
        main_check = 'test "$GITHUB_REF" = refs/heads/main\n'
        steps['guard']['run'] = steps['guard']['run'].replace(
            main_check, main_check + f'[[ "$SOURCE_RUN_ID" =~ {module.SOURCE_RUN_PATTERN} ]]\n')
        steps['extract'].update({
            'name': 'Read the consumer lag rows',
            'env': {'S_PERSISTENT_OUTPUTS': '${{ secrets.PARCHWELL_PERSISTENT_OUTPUTS }}'},
            'run': 'python3 infra/scripts/phase/h02_lag_log.py --source-run-id "$SOURCE_RUN_ID" '
                   '--out "$RUNNER_TEMP/h02-lag-log"'})
        steps['upload']['name'] = 'Upload the consumer lag rows'
        steps['upload']['with']['name'] = ('h02-lag-log-${{ inputs.source_run_id }}-${{ github.run_id }}-'
                                           '${{ github.run_attempt }}')
        steps['upload']['with']['path'] = '${{ runner.temp }}/h02-lag-log'
        self.assertEqual(yaml.load(WORKFLOW.read_text(), Loader=yaml.BaseLoader), expected)

    def test_guard_pattern_equals_script_pattern(self):
        (pattern,) = re.findall(r'"\$SOURCE_RUN_ID" =~ (\S+) \]\]', WORKFLOW.read_text())
        self.assertEqual(pattern, module.SOURCE_RUN_PATTERN)

    def test_source_run_id(self):
        self.assert_passes(Fixture())
        scenario = Fixture()
        scenario.run_id = 'h02-1-2'
        scenario.record['path'] = '.github/workflows/scenario.yml'
        scenario.answer = {'tables': [table([row('2026-12-28T20:19:01Z', '8', '0', 1)])]}
        scenario.answer['tables'][0]['rows'][0][4] = 'h02-1-2-c1-r1-consumers'
        self.assert_passes(scenario)
        # An ID names one attempt, so the script must read that attempt's times and not the latest one's.
        self.assertEqual(scenario.requests, [
            'https://api.github.com/repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/1/attempts/2'])
        other = Fixture()
        other.run_id = 'h02-1-2'
        self.assert_fails(other, 'source_run_invalid')
        for run_id in ('c09s-52369573744-2', 'c09-52369573744-1', 'h02-1-0', 'h02-1-1000', 'h02-1-1\n',
                       'h02-1-1" or "1', ''):
            with self.subTest(run_id=run_id):
                fixture = Fixture()
                fixture.run_id = run_id
                self.assert_fails(fixture, 'source_run_invalid')
                self.assertEqual((fixture.requests, fixture.commands), ([], []))

    def test_source_run_record(self):
        missing = Fixture().record
        del missing['updated_at']
        for name, record, reason in (
                ('in progress', dict(Fixture().record, status='in_progress'), 'source_run_invalid'),
                ('other workflow', dict(Fixture().record, path='.github/workflows/scenario.yml'), 'source_run_invalid'),
                ('request fails', OSError('refused'), 'source_run_unreadable'),
                ('no updated_at', missing, 'source_run_unreadable'),
                ('bad time', dict(Fixture().record, run_started_at='yesterday'), 'source_run_unreadable')):
            with self.subTest(name):
                fixture = Fixture()
                fixture.record = record
                self.assert_fails(fixture, reason)
                self.assertEqual(fixture.commands, [])

    def test_source_run_age(self):
        fixture = Fixture()
        fixture.clock = '2026-12-28T22:28:24Z'
        self.assert_fails(fixture, 'source_run_too_recent')
        self.assertEqual(fixture.commands, [])
        fixture = Fixture()
        fixture.clock = '2026-12-28T22:28:25Z'
        self.assert_passes(fixture)

    def test_workspace_id(self):
        def secret(value):
            return json.dumps({'log_analytics_workspace_id': value})

        storage = RESOURCE_ID.replace('Microsoft.OperationalInsights/workspaces', 'Microsoft.Storage/storageAccounts')
        for name, value in (('absent', None), ('list', '[]'), ('no key', '{}'), ('storage account', secret(storage))):
            with self.subTest(name):
                fixture = Fixture()
                fixture.secret = value
                self.assert_fails(fixture, 'workspace_id_invalid')
                self.assertEqual(fixture.commands, [])
        for value in (secret(RESOURCE_ID), secret({'value': RESOURCE_ID}), secret(RESOURCE_ID.upper())):
            with self.subTest(value=value):
                fixture = Fixture()
                fixture.secret = value
                self.assert_passes(fixture)
        fixture = Fixture()
        fixture.customer = 'none'
        self.assert_fails(fixture, 'workspace_id_invalid')
        self.assertEqual(len(fixture.commands), 1)

    def test_commands(self):
        fixture = Fixture()
        self.assert_passes(fixture)
        show, query = fixture.commands
        self.assertEqual(show, ['az', 'monitor', 'log-analytics', 'workspace', 'show', '--ids', RESOURCE_ID,
                                '--query', 'customerId', '--output', 'tsv', '--only-show-errors'])
        body = query[query.index('--body') + 1]
        self.assertEqual(query, [
            'az', 'rest', '--method', 'post', '--url',
            f'https://api.loganalytics.azure.com/v1/workspaces/{CUSTOMER}/query',
            '--resource', 'https://api.loganalytics.io', '--headers', 'Content-Type=application/json',
            '--body', body, '--output', 'json', '--only-show-errors'])
        self.assertTrue(body.startswith('@'))
        self.assertEqual(fixture.bodies, [{'query': '\n'.join((
            'AzureDiagnostics',
            '| where TimeGenerated between (datetime(2026-12-28T19:33:03Z) .. datetime(2026-12-28T22:28:25Z))',
            '| where ActivityName_s == "ConsumerLag" or TaskName_s == "ConsumerLag"',
            f'| where ChildEntityName_s startswith "{RUN}-c"',
            '| project TimeGenerated, eventTimestamp_s, EntityName_s, ChildEntityType_s, ChildEntityName_s, '
            'PartitionId_s, Count_d',
            '| order by ChildEntityName_s asc, PartitionId_s asc, TimeGenerated asc',
            '| take 50001'))}])

    def test_command_failures(self):
        cases = (
            ((1, b'InsufficientAccessError'), 'query_forbidden', '1', 'InsufficientAccessError'),
            ((1, b'AuthorizationFailed'), 'query_forbidden', '1', 'AuthorizationFailed'),
            ((1, b'other'), 'query_failed', '1', 'none'),
            ((3, b'ResourceNotFound'), 'query_failed', '3', 'ResourceNotFound'),
            ((124, b'azure_cli_session_timeout'), 'query_failed', '124', 'azure_cli_session_timeout'),
            (subprocess.TimeoutExpired('az', 90), 'query_failed', 'time_limit', 'none'),
            (FileNotFoundError('az'), 'query_failed', 'not_started', 'none'))
        for number, name in ((0, 'workspace'), (1, 'query')):
            for broken, reason, exit_value, code in cases:
                with self.subTest(number=number, broken=broken):
                    fixture = Fixture()
                    fixture.broken = {number: broken}
                    self.assert_fails(fixture, f'{reason} command={name} exit={exit_value} code={code}')
                    self.assertEqual(len(fixture.commands), number + 1)
        fixture = Fixture()
        fixture.output = b'{'
        self.assert_fails(fixture, 'query_failed command=query exit=0 code=none')

    def test_failure_codes(self):
        codes = (
            'azure_cli_session_timeout', 'azure_cli_session_authentication_failed',
            'azure_cli_session_assertion_expired', 'azure_cli_session_configuration_invalid',
            'azure_cli_session_control_rejected', 'AADSTS500011', 'AADSTS500014', 'AADSTS50001', 'AADSTS50105',
            'AADSTS65001', 'AADSTS700016', 'AADSTS7000112', 'InsufficientAccessError', 'UnauthorizedClient',
            'AuthorizationFailedError', 'InvalidAuthenticationTokenAudience', 'InvalidAuthenticationToken',
            'AuthenticationFailed', 'BadArgumentError', 'SyntaxError', 'PathNotFoundError', 'AuthorizationFailed',
            'ResourceNotFound', 'ResourceGroupNotFound', 'SubscriptionNotFound', 'NameResolutionError',
            'NewConnectionError', 'ConnectTimeoutError', 'ReadTimeoutError', 'ProxyError', 'SSLError')
        self.assertEqual(module.ERROR_CODES, codes)
        forbidden = ('InsufficientAccessError', 'AuthorizationFailedError', 'AuthorizationFailed')
        cases = [(code.encode(), 'query_forbidden' if code in forbidden else 'query_failed', code) for code in codes]
        cases += [
            (b'Forbidden({"error":{"code":"InsufficientAccessError","innererror":{"code":"UnauthorizedClient"}}})',
             'query_forbidden', 'InsufficientAccessError,UnauthorizedClient'),
            (b'SyntaxError BadArgumentError SyntaxError', 'query_failed', 'BadArgumentError,SyntaxError'),
            (b'\xff SSLError', 'query_failed', 'SSLError')]
        cases += [(text, 'query_failed', 'none')
                  for text in (b'AADSTS5000111', b'AADSTS999999', b'xSSLError', b'SSLError_x', b'sslerror', b'')]
        for stderr, reason, code in cases:
            with self.subTest(stderr=stderr):
                fixture = Fixture()
                fixture.broken = {1: (1, stderr)}
                self.assert_fails(fixture, f'{reason} command=query exit=1 code={code}')

    def test_answer_shape(self):
        good = table()
        swapped = copy.deepcopy(good)
        swapped['columns'][0], swapped['columns'][1] = swapped['columns'][1], swapped['columns'][0]
        for name, answer, reason in (
                ('error', {'tables': [good], 'error': {'code': 'PartialError'}}, 'query_partial'),
                ('no table', {'tables': []}, 'result_shape_invalid'),
                ('two tables', {'tables': [good, good]}, 'result_shape_invalid'),
                ('swapped columns', {'tables': [swapped]}, 'result_shape_invalid'),
                ('six values', {'tables': [table([good['rows'][0][:6]])]}, 'result_shape_invalid'),
                ('50001 rows', {'tables': [table([good['rows'][0]] * 50001)]}, 'too_many_rows'),
                ('no row', {'tables': [table([])]}, 'no_lag_rows')):
            with self.subTest(name):
                fixture = Fixture()
                fixture.answer = answer
                self.assert_fails(fixture, reason)
        fixture = Fixture()
        fixture.answer = {'tables': [table([good['rows'][0]] * 50000)]}
        self.assert_passes(fixture)

    def test_row_rules(self):
        cases = (
            (0, '2026-12-28T20:19:01.123'), (1, ''), (1, '0' * 41), (1, '11111111-2222-3333-4444-555555555555'),
            (2, 'document-state'), (3, 'Partition'), (4, 'c09s-52369573744-2-c1-r1-consumers'),
            (4, RUN + '-c1-r0-consumers'), (5, '32'), (5, '-1'), (5, '01'), (5, ''),
            (6, 0.5), (6, None), (6, '5'), (6, float('nan')), (6, float('inf')), (6, True))
        for column, value in cases:
            with self.subTest(column=column, value=value):
                changed = table()['rows'][0]
                changed[column] = value
                fixture = Fixture()
                fixture.answer = {'tables': [table([table()['rows'][1], changed])]}
                self.assert_fails(fixture, 'row_invalid')

    def test_row_boundaries(self):
        for column, value, key, published in (
                (5, '31', 'partition', 31), (1, '0' * 40, 'event_timestamp', '0' * 40),
                (1, '3/27/2024 1:02:29.126 PM +00:00', 'event_timestamp', '3/27/2024 1:02:29.126 PM +00:00')):
            with self.subTest(value=value):
                changed = table()['rows'][0]
                changed[column] = value
                fixture = Fixture()
                fixture.answer = {'tables': [table([changed])]}
                self.assertEqual(self.assert_passes(fixture)['h02-lag-log-rows.json']['rows'][0][key], published)

    def test_files(self):
        fixture = Fixture()
        files = self.assert_passes(fixture)
        published = [
            {'time_generated': time, 'event_timestamp': event, 'consumer_group': GROUP, 'partition': partition,
             'count_d': count}
            for time, event, partition, count in (
                ('2026-12-28T20:19:01.123Z', '12/28/2026 8:19:00 PM', 0, 589),
                ('2026-12-28T20:20:01.123Z', '12/28/2026 8:20:00 PM', 0, 0),
                ('2026-12-28T20:19:01.123Z', '12/28/2026 8:19:00 PM', 16, -1))]
        self.assertEqual(files, {
            'h02-lag-log-rows.json': {'schema_version': 1, 'kind': 'h02_lag_log_rows', 'run_id': RUN,
                                      'rows': published},
            'read-receipt.json': {
                'schema_version': 1, 'kind': 'h02_lag_log_receipt', 'github_run_id': '7', 'github_run_attempt': 1,
                'source_commit': 'a' * 40, 'source_run_id': RUN, 'source_run_started_at': '2026-12-28T19:33:03Z',
                'source_run_updated_at': '2026-12-28T20:28:25Z', 'queried_at': NOW, 'table': 'AzureDiagnostics',
                'query': fixture.bodies[0]['query'], 'rows': 3, 'repeated_rows': 0}})

    def test_repeated_row(self):
        fixture = Fixture()
        rows = table()['rows']
        # The same partition and event time in another group is not a repeat: the smoke has two groups.
        other_group = list(rows[0])
        other_group[4] = RUN + '-c1-r2-consumers'
        fixture.answer = {'tables': [table(rows + rows[:1] + [other_group])]}
        receipt = self.assert_passes(fixture)['read-receipt.json']
        self.assertEqual((receipt['rows'], receipt['repeated_rows']), (5, 1))

    def test_no_names(self):
        failing = Fixture()
        failing.broken = {1: (1, f'{SUBSCRIPTION} {WORKSPACE} {CUSTOMER}'.encode())}
        for fixture in (Fixture(), failing):
            _, output, error, files = self.run_main(fixture)
            for text in (output, error, *(files or {}).values()):
                for name in (SUBSCRIPTION, CUSTOMER, WORKSPACE):
                    self.assertNotIn(name, text)
        message = (f'AADSTS500011: The resource principal was not found in the tenant named {SUBSCRIPTION}. '
                   f'Trace ID: {CUSTOMER} {WORKSPACE}').encode()
        for number, name in ((0, 'workspace'), (1, 'query')):
            with self.subTest(number=number):
                fixture = Fixture()
                fixture.broken = {number: (1, message)}
                # `assert_fails` compares the whole output, so no ID or name can be in it and no folder exists.
                self.assert_fails(fixture, f'query_failed command={name} exit=1 code=AADSTS500011')


if __name__ == '__main__':
    unittest.main()
