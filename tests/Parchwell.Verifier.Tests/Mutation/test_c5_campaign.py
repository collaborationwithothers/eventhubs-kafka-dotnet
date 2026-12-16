import contextlib
import copy
from datetime import datetime, timedelta, timezone
import hashlib
import io
import json
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import c5_campaign as campaign
import c5_workflow
from test_c5_workflow import ATTEMPT, COMMIT, RUN_ID, AggregateFixture, legacy_layout, write_json


class CampaignTests(unittest.TestCase):
    def setUp(self):
        self.commit = 'a' * 40
        self.repo = 'owner/repo'
        self.layout = {'coordinator': {'a': 'A.cs', 'b': 'B.cs'}}
        self.runs = {
            'coordinator': {
                'id': 1, 'run_attempt': 1, 'path': campaign.PATHS['coordinator'],
                'event': 'workflow_dispatch', 'head_branch': 'main',
                'head_sha': self.commit, 'repository': {'full_name': self.repo},
                'head_repository': {'full_name': self.repo},
                'created_at': '2026-11-19T00:00:00Z',
                'status': 'in_progress',
                'conclusion': None,
            }
        }
        self.shards = patch.object(campaign.c5_workflow, 'SHARDS', {'a': 'A.cs', 'b': 'B.cs'})
        self.shards.start()
        self.addCleanup(self.shards.stop)

    def manifest(self):
        return campaign.build_manifest(self.repo, self.commit, self.runs, self.layout)

    def validate(self, manifest):
        return campaign.validate_manifest(manifest, self.commit, self.layout['coordinator'])

    def job(self, role, name, job_id):
        run = self.runs[role]
        return {'id': job_id, 'name': name, 'run_id': run['id'], 'run_attempt': 1,
                'head_sha': self.commit, 'status': 'in_progress' if name == 'aggregate' else 'completed',
                'conclusion': None if name == 'aggregate' else 'success'}

    def document(self, role):
        rows = [self.job(role, f'mutation ({shard}, {target})', 10 + index)
                for index, (shard, target) in enumerate(self.layout[role].items())]
        rows.append(self.job(role, 'aggregate', 99))
        return {'jobs': rows, 'total_count': len(rows)}

    def test_valid_manifest_binds_each_shard(self):
        origins = self.validate(self.manifest())
        self.assertEqual({'target': 'A.cs', 'run_id': '1', 'run_attempt': '1'}, origins['a'])
        self.assertEqual({'target': 'B.cs', 'run_id': '1', 'run_attempt': '1'}, origins['b'])

    def test_run_identity_rejections(self):
        cases = [('id', 8), ('run_attempt', 2), ('path', 'foreign.yml'), ('event', 'push'),
                 ('head_branch', 'other'), ('head_sha', 'b' * 40),
                 ('repository', {'full_name': 'other/repo'}),
                 ('head_repository', {'full_name': 'other/repo'})]
        for field, value in cases:
            with self.subTest(field=field), self.assertRaises(ValueError):
                run = copy.deepcopy(self.runs['coordinator'])
                run[field] = value
                campaign.validate_run(run, 'coordinator', self.repo, self.commit, 1, 1)

    def test_manifest_rejects_forged_missing_mixed_or_foreign_origins(self):
        changes = [lambda m: m['shards'].pop('a'),
                   lambda m: m['shards']['b'].update(run_id='2'),
                   lambda m: m['shards']['a'].update(run_attempt='2'),
                   lambda m: m['shards'].update(foreign={'target': 'X', 'run_id': '1', 'run_attempt': '1'}),
                   lambda m: m['runs']['coordinator'].update(id=2),
                   lambda m: m['runs']['coordinator'].update(path='foreign'),
                   lambda m: m['runs'].update(companion={'id': 2, 'attempt': 1, 'path': 'foreign', 'created_at': '2026-11-19T00:00:00Z'}),
                   lambda m: m.update(commit='b' * 40),
                   lambda m: m.update(extra=True),
                   lambda m: m.update(incomplete_reasons='failure'),
                   lambda m: m.update(incomplete_reasons=['']),
                   lambda m: m.update(incomplete_reasons=[1])]
        for change in changes:
            with self.subTest(change=change), self.assertRaises(ValueError):
                manifest = self.manifest()
                change(manifest)
                self.validate(manifest)

    def test_layout_rejects_empty_oversized_and_changed_target(self):
        for layout in ({'coordinator': {}},
                       {'coordinator': {'a': 'A.cs'}},
                       {'coordinator': {'a': 'A.cs', 'b': 'other'}},
                       {'coordinator': {'a': 'A.cs'}, 'companion': {'b': 'B.cs'}}):
            with self.subTest(layout=layout), self.assertRaises(ValueError):
                campaign.validate_layout(layout)
        names = {f'c{i}': f'C{i}.cs' for i in range(256)}
        with patch.object(campaign.c5_workflow, 'SHARDS', names):
            campaign.validate_layout({'coordinator': names})
        over = {f'c{i}': f'C{i}.cs' for i in range(257)}
        with patch.object(campaign.c5_workflow, 'SHARDS', over), self.assertRaisesRegex(ValueError, 'empty or oversized matrix'):
            campaign.validate_layout({'coordinator': over})

    def test_job_membership_and_results(self):
        document = self.document('coordinator')
        run = self.runs['coordinator']
        campaign.validate_jobs(document, run['id'], 1, self.commit, self.layout['coordinator'], True)
        mutations = [lambda d: d['jobs'].pop(0),
                     lambda d: d['jobs'].append(copy.deepcopy(d['jobs'][0])),
                     lambda d: d['jobs'][0].update(name='mutation (foreign, X.cs)'),
                     lambda d: d['jobs'][0].update(conclusion='failure'),
                     lambda d: d['jobs'][0].update(run_attempt=2),
                     lambda d: d['jobs'][0].update(head_sha='b' * 40),
                     lambda d: d.update(total_count=999)]
        for mutation in mutations:
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                bad = copy.deepcopy(document)
                mutation(bad)
                campaign.validate_jobs(bad, run['id'], 1, self.commit, self.layout['coordinator'], True)

    def test_job_pagination(self):
        pages = [{'total_count': 31, 'jobs': list(range(30))}, {'total_count': 31, 'jobs': [30]}]
        with patch.object(campaign, 'api', side_effect=pages) as api:
            self.assertEqual(31, len(campaign.jobs(self.repo, 1, 1)['jobs']))
            self.assertIn('page=2', api.call_args.args[1])
        with patch.object(campaign, 'api', return_value={'total_count': 31, 'jobs': [1]}):
            with self.assertRaisesRegex(ValueError, 'missing job pages'):
                campaign.jobs(self.repo, 1, 1)

    def test_job_page_size_and_paging(self):
        def page(first, count, total):
            return {'total_count': total, 'jobs': list(range(first, first + count))}

        def suffix(run_id, attempt, number):
            return f'actions/runs/{run_id}/attempts/{attempt}/jobs?per_page=30&page={number}'

        pages = [page(30 * k, 30, 179) for k in range(5)] + [page(150, 29, 179)]
        with self.subTest(case='six pages'), patch.object(campaign, 'api', side_effect=pages) as api:
            result = campaign.jobs(self.repo, 7, 2)
            self.assertEqual(179, result['total_count'])
            self.assertEqual(list(range(179)), result['jobs'])
            self.assertEqual([call.args for call in api.call_args_list],
                             [(self.repo, suffix(7, 2, k)) for k in range(1, 7)])
        with self.subTest(case='exact multiple'), patch.object(
                campaign, 'api', side_effect=[page(0, 30, 60), page(30, 30, 60)]) as api:
            self.assertEqual(list(range(60)), campaign.jobs(self.repo, 7, 2)['jobs'])
            self.assertEqual([call.args for call in api.call_args_list],
                             [(self.repo, suffix(7, 2, 1)), (self.repo, suffix(7, 2, 2))])
        with self.subTest(case='empty'), patch.object(campaign, 'api', side_effect=[page(0, 0, 0)]) as api:
            self.assertEqual({'total_count': 0, 'jobs': []}, campaign.jobs(self.repo, 7, 2))
            self.assertEqual([(self.repo, suffix(7, 2, 1))], [call.args for call in api.call_args_list])
        for count in (29, 31):
            with self.subTest(case=f'first page of {count}'), patch.object(
                    campaign, 'api', side_effect=[page(0, count, 179)]) as api:
                with self.assertRaisesRegex(ValueError, 'missing job pages'):
                    campaign.jobs(self.repo, 7, 2)
                self.assertEqual(1, api.call_count)
        with self.subTest(case='count changed'), patch.object(
                campaign, 'api', side_effect=[page(0, 30, 179), page(30, 30, 180)]):
            with self.assertRaisesRegex(ValueError, 'job count changed while paging'):
                campaign.jobs(self.repo, 7, 2)
        with self.subTest(case='extra rows'), patch.object(campaign, 'api', side_effect=[page(0, 30, 29)]):
            with self.assertRaisesRegex(ValueError, 'extra job pages'):
                campaign.jobs(self.repo, 7, 2)
        with self.subTest(case='malformed'), patch.object(campaign, 'api', side_effect=[{'jobs': []}]):
            with self.assertRaisesRegex(ValueError, 'malformed jobs response'):
                campaign.jobs(self.repo, 7, 2)

    def test_prepare_retains_valid_and_incomplete_evidence(self):
        def api(_repo, _suffix):
            return copy.deepcopy(self.runs['coordinator'])

        def jobs(_repo, _run_id, _attempt):
            return self.document('coordinator')

        with tempfile.TemporaryDirectory() as directory, patch.object(campaign, 'matrices', return_value=self.layout), \
                patch.object(campaign, 'api', side_effect=api), patch.object(campaign, 'jobs', side_effect=jobs), \
                patch.object(campaign.subprocess, 'check_output', side_effect=[self.commit + '\n', b'workflow'] * 3), \
                patch.object(Path, 'read_bytes', return_value=b'workflow'):
            output = Path(directory) / 'ok.json'
            campaign.prepare(self.repo, self.commit, 1, 1, output)
            ok = json.loads(output.read_text())
            self.assertEqual([], ok['incomplete_reasons'])
            self.assertEqual({'coordinator'}, set(ok['runs']))
            with patch.object(campaign, 'jobs', side_effect=ValueError('missing job pages')):
                output = Path(directory) / 'missing.json'
                campaign.prepare(self.repo, self.commit, 1, 1, output)
                missing = json.loads(output.read_text())
                self.assertIn('coordinator jobs: missing job pages', missing['incomplete_reasons'])
            self.runs['coordinator']['status'] = 'completed'
            self.runs['coordinator']['conclusion'] = 'success'
            output = Path(directory) / 'not-running.json'
            campaign.prepare(self.repo, self.commit, 1, 1, output)
            not_running = json.loads(output.read_text())
            self.assertIn('coordinator run is not in progress', not_running['incomplete_reasons'])
            self.assertEqual({'target': 'B.cs', 'run_id': '1', 'run_attempt': '1'}, self.validate(not_running)['b'])

    def test_prepare_rejects_unverifiable_metadata(self):
        self.runs['coordinator']['head_branch'] = 'other'

        def api(_repo, _suffix):
            return copy.deepcopy(self.runs['coordinator'])

        with tempfile.TemporaryDirectory() as directory, patch.object(campaign, 'matrices', return_value=self.layout), \
                patch.object(campaign, 'api', side_effect=api), \
                patch.object(campaign.subprocess, 'check_output', side_effect=[self.commit + '\n', b'workflow']), \
                patch.object(Path, 'read_bytes', return_value=b'workflow'), \
                self.assertRaisesRegex(ValueError, 'workflow, event, branch or commit mismatch'):
            campaign.prepare(self.repo, self.commit, 1, 1, Path(directory) / 'manifest.json')

    def test_single_run_manifest_is_byte_equal_to_stored_manifest(self):
        manifest = self.manifest()
        expected = (
            '{"commit": "' + self.commit + '", "incomplete_reasons": [], "repository": "owner/repo", '
            '"runs": {"coordinator": {"attempt": 1, "created_at": "2026-11-19T00:00:00Z", "id": 1, '
            '"path": ".github/workflows/verifier-c5-mutation.yml"}}, '
            '"schema": 1, "shards": {"a": {"run_attempt": "1", "run_id": "1", "target": "A.cs"}, '
            '"b": {"run_attempt": "1", "run_id": "1", "target": "B.cs"}}}'
        )
        self.assertEqual(expected, json.dumps(manifest, sort_keys=True))

    def test_cli_prepare_accepts_coordinator_only_and_rejects_companion_flags(self):
        stderr = io.StringIO()
        with patch('sys.argv', ['c5_campaign.py', 'prepare', '--repository', self.repo, '--commit', self.commit,
                                '--coordinator-run-id', '1', '--coordinator-attempt', '1',
                                '--companion-run-id', '2', '--output', 'unused']), \
                contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as raised:
            campaign.main()
        self.assertEqual(2, raised.exception.code)
        with patch.object(campaign, 'prepare') as mock_prepare, \
                patch('sys.argv', ['c5_campaign.py', 'prepare', '--repository', self.repo, '--commit', self.commit,
                                   '--coordinator-run-id', '1', '--coordinator-attempt', '1', '--output', 'out.json']):
            self.assertEqual(0, campaign.main())
        mock_prepare.assert_called_once_with(self.repo, self.commit, 1, 1, 'out.json')

    def terminal_inputs(self):
        manifest_bytes = json.dumps(self.manifest()).encode()
        summary = {'commit': self.commit, 'run_id': '1', 'run_attempt': '1',
                   'campaign_manifest_sha256': hashlib.sha256(manifest_bytes).hexdigest(),
                   'measurement_complete': True, 'break_passed': True}
        runs = copy.deepcopy(self.runs)
        documents = {'coordinator': self.document('coordinator')}
        runs['coordinator'].update(status='completed', conclusion='success', updated_at='2026-11-19T00:40:00Z')
        for job in documents['coordinator']['jobs']:
            job.update(status='completed', conclusion='success', created_at='2026-11-19T00:01:00Z',
                       started_at='2026-11-19T00:02:00Z', completed_at='2026-11-19T00:30:00Z')
        return manifest_bytes, summary, runs, documents

    def terminal_report(self, manifest_bytes, summary, runs, documents):
        return campaign.terminal_report(self.repo, self.commit, manifest_bytes,
                                        json.dumps(summary).encode(), self.layout, runs, documents)

    def test_terminal_performance_accepts_complete_campaign_and_budget_boundary(self):
        manifest, summary, runs, documents = self.terminal_inputs()
        report = self.terminal_report(manifest, summary, runs, documents)
        self.assertEqual('met', report['status'])
        self.assertEqual(2400, report['elapsed_seconds'])
        runs['coordinator']['updated_at'] = '2026-11-19T00:50:00Z'
        self.assertEqual('met', self.terminal_report(manifest, summary, runs, documents)['status'])
        runs['coordinator']['updated_at'] = '2026-11-19T00:50:01Z'
        self.assertEqual('met', self.terminal_report(manifest, summary, runs, documents)['status'])
        runs['coordinator']['updated_at'] = '2026-11-19T01:10:00Z'
        report = self.terminal_report(manifest, summary, runs, documents)
        self.assertEqual(('met', 4200, 4200), (report['status'], report['elapsed_seconds'], report['budget_seconds']))
        runs['coordinator']['updated_at'] = '2026-11-19T01:10:01Z'
        report = self.terminal_report(manifest, summary, runs, documents)
        self.assertEqual(('missed', ['campaign_exceeded_budget'], 4200),
                         (report['status'], report['reasons'], report['budget_seconds']))

    def test_terminal_rejects_unbound_summary_failed_runs_and_bad_timing(self):
        mutations = [lambda s, r, d: s.update(campaign_manifest_sha256='0' * 64),
                     lambda s, r, d: s.update(measurement_complete=False),
                     lambda s, r, d: s.update(break_passed=False),
                     lambda s, r, d: s.update(run_attempt='2'),
                     lambda s, r, d: r['coordinator'].update(conclusion='failure'),
                     lambda s, r, d: r['coordinator'].update(status='in_progress'),
                     lambda s, r, d: r['coordinator'].update(run_attempt=2),
                     lambda s, r, d: d['coordinator']['jobs'][0].update(completed_at='2026-11-19T00:41:00Z'),
                     lambda s, r, d: d['coordinator']['jobs'][0].update(conclusion='failure'),
                     lambda s, r, d: d['coordinator']['jobs'].append(copy.deepcopy(d['coordinator']['jobs'][0]))]
        for mutate in mutations:
            with self.subTest(mutate=mutate):
                manifest, summary, runs, documents = self.terminal_inputs()
                mutate(summary, runs, documents)
                self.assertEqual('incomplete', self.terminal_report(manifest, summary, runs, documents)['status'])

    def test_terminal_rejects_recorded_incomplete_evidence(self):
        _, summary, runs, documents = self.terminal_inputs()
        manifest = self.manifest()
        manifest['incomplete_reasons'] = ['coordinator jobs: missing job pages']
        manifest_bytes = json.dumps(manifest).encode()
        summary['campaign_manifest_sha256'] = hashlib.sha256(manifest_bytes).hexdigest()
        self.assertEqual('incomplete', self.terminal_report(manifest_bytes, summary, runs, documents)['status'])

    def test_terminal_rejects_malformed_or_foreign_manifest(self):
        manifest, summary, runs, documents = self.terminal_inputs()
        self.assertEqual('incomplete', campaign.terminal_report(
            'foreign/repo', self.commit, manifest, json.dumps(summary).encode(),
            self.layout, runs, documents)['status'])
        self.assertEqual('incomplete', campaign.terminal_report(
            self.repo, self.commit, b'{"schema":1,"schema":1}', json.dumps(summary).encode(),
            self.layout, runs, documents)['status'])

    def schema_two_terminal(self):
        """A recovered coordinator at attempt 2 whose shard a was carried over from attempt 1."""
        t0 = datetime(2026, 11, 19, tzinfo=timezone.utc)

        def at(seconds):
            return (t0 + timedelta(seconds=seconds)).strftime('%Y-%m-%dT%H:%M:%SZ')

        def run(attempt, created, updated):
            return {**self.runs['coordinator'], 'run_attempt': attempt, 'created_at': at(created),
                    'updated_at': at(updated), 'status': 'completed', 'conclusion': 'success'}

        def record(attempt, name, job_id, created, started, completed, conclusion='success'):
            return {'id': job_id, 'name': name, 'run_id': self.runs['coordinator']['id'], 'run_attempt': attempt,
                    'head_sha': self.commit, 'status': 'completed', 'conclusion': conclusion,
                    'created_at': at(created), 'started_at': at(started), 'completed_at': at(completed)}

        shard_a, shard_b = 'mutation (a, A.cs)', 'mutation (b, B.cs)'
        manifest = campaign.build_manifest(
            self.repo, self.commit,
            {'coordinator': run(2, 4200, 4200)},
            self.layout, [], {'a': 1, 'b': 2}, {'coordinator': at(0)})
        manifest_bytes = json.dumps(manifest).encode()
        summary = {'commit': self.commit, 'run_id': '1', 'run_attempt': '2',
                   'campaign_manifest_sha256': hashlib.sha256(manifest_bytes).hexdigest(),
                   'measurement_complete': True, 'break_passed': True}
        runs = {'coordinator': run(2, 4200, 4200)}
        documents = {
            'coordinator': {'total_count': 3, 'jobs': [record(2, shard_a, 10, 4200, 10, 2000),
                                                       record(2, shard_b, 12, 4200, 4200, 4200),
                                                       record(2, 'aggregate', 11, 4200, 4200, 4200)]}}
        firsts = {'coordinator': run(1, 0, 100)}
        earlier = {'coordinator': {1: {'total_count': 1, 'jobs': [record(1, shard_a, 20, 5, 10, 2000)]}}}
        return manifest, manifest_bytes, summary, runs, documents, firsts, earlier, at

    def test_terminal_schema_two_measures_from_first_creation(self):
        def report(manifest_bytes, summary, runs, documents, firsts, earlier):
            return campaign.terminal_report(self.repo, self.commit, manifest_bytes, json.dumps(summary).encode(),
                                            self.layout, runs, documents, firsts, earlier)

        _, manifest_bytes, summary, runs, documents, firsts, earlier, at = self.schema_two_terminal()
        result = report(manifest_bytes, summary, runs, documents, firsts, earlier)
        self.assertEqual(('met', 4200, 4200), (result['status'], result['elapsed_seconds'], result['budget_seconds']))
        self.assertEqual(4200, result['runs']['coordinator']['elapsed_seconds'])
        self.assertEqual(5, result['runs']['coordinator']['queue_seconds'])
        with self.subTest('one second over the limit'):
            _, manifest_bytes, summary, runs, documents, firsts, earlier, at = self.schema_two_terminal()
            runs['coordinator']['updated_at'] = at(4201)
            result = report(manifest_bytes, summary, runs, documents, firsts, earlier)
            self.assertEqual(('missed', 4201, ['campaign_exceeded_budget']),
                             (result['status'], result['elapsed_seconds'], result['reasons']))
        with self.subTest('origin record with a different completion'):
            _, manifest_bytes, summary, runs, documents, firsts, earlier, at = self.schema_two_terminal()
            earlier['coordinator'][1]['jobs'][0]['completed_at'] = at(2001)
            result = report(manifest_bytes, summary, runs, documents, firsts, earlier)
            self.assertEqual(('incomplete', ['invalid job timing']), (result['status'], result['reasons']))
        with self.subTest('missing origin job list'):
            _, manifest_bytes, summary, runs, documents, firsts, earlier, at = self.schema_two_terminal()
            result = report(manifest_bytes, summary, runs, documents, firsts, {})
            self.assertEqual(('incomplete', ['invalid job timing']), (result['status'], result['reasons']))
        with self.subTest('first creation one second off attempt one'):
            _, manifest_bytes, summary, runs, documents, firsts, earlier, at = self.schema_two_terminal()
            firsts['coordinator']['created_at'] = at(1)
            result = report(manifest_bytes, summary, runs, documents, firsts, earlier)
            self.assertEqual(('incomplete', ['run creation time mismatch']), (result['status'], result['reasons']))
        with self.subTest('missing attempt one document'):
            _, manifest_bytes, summary, runs, documents, firsts, earlier, at = self.schema_two_terminal()
            result = report(manifest_bytes, summary, runs, documents, {}, earlier)
            self.assertEqual(('incomplete', ['run creation time mismatch']), (result['status'], result['reasons']))
        with self.subTest('job created before the first creation'):
            _, manifest_bytes, summary, runs, documents, firsts, earlier, at = self.schema_two_terminal()
            earlier['coordinator'][1]['jobs'][0]['created_at'] = (
                datetime.fromisoformat(at(0).replace('Z', '+00:00')) - timedelta(seconds=1)).strftime('%Y-%m-%dT%H:%M:%SZ')
            result = report(manifest_bytes, summary, runs, documents, firsts, earlier)
            self.assertEqual(('incomplete', ['invalid job timing']), (result['status'], result['reasons']))


class RecoveryTests(unittest.TestCase):
    """Recovered single-workflow campaigns: origin attempts and schema 2 manifests."""

    def setUp(self):
        self.commit = 'a' * 40
        self.repo = 'owner/repo'
        self.layout = {'coordinator': {'a': 'A.cs', 'b': 'B.cs', 'c': 'C.cs', 'd': 'D.cs'}}
        self.t0 = datetime(2026, 11, 20, tzinfo=timezone.utc)
        patcher = patch.object(campaign.c5_workflow, 'SHARDS', {'a': 'A.cs', 'b': 'B.cs', 'c': 'C.cs', 'd': 'D.cs'})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.ids = {'coordinator': 1}
        self.attempts, self.lists = {}, {}
        for attempt in (1, 2):
            self.attempts[(1, attempt)] = self.run_doc(attempt, 1000 * (attempt - 1))
        self.attempts[(1, 2)]['status'] = 'in_progress'
        self.attempts[(1, 2)]['conclusion'] = None
        self.set_jobs(1, {'a': 999, 'b': 1000, 'c': 1001, 'd': 1002})
        self.set_jobs(2, {'a': 999, 'b': 1000, 'c': 1001, 'd': 1002}, aggregate=True)

    def at(self, seconds):
        return (self.t0 + timedelta(seconds=seconds)).strftime('%Y-%m-%dT%H:%M:%SZ')

    def run_doc(self, attempt, created):
        return {'id': 1, 'run_attempt': attempt, 'path': campaign.PATHS['coordinator'],
                'event': 'workflow_dispatch', 'head_branch': 'main', 'head_sha': self.commit,
                'repository': {'full_name': self.repo}, 'head_repository': {'full_name': self.repo},
                'created_at': self.at(created), 'run_started_at': self.at(created), 'updated_at': self.at(created + 500),
                'status': 'completed', 'conclusion': 'success'}

    def set_jobs(self, attempt, starts, aggregate=False):
        rows = []
        for shard, started in starts.items():
            target = self.layout['coordinator'][shard]
            rows.append({'id': len(rows) + 100 * attempt, 'name': campaign.job_name(shard, target),
                         'run_id': 1, 'run_attempt': attempt, 'head_sha': self.commit,
                         'status': 'completed', 'conclusion': 'success', 'started_at': self.at(started)})
        if aggregate:
            rows.append({'id': 999, 'name': 'aggregate', 'run_id': 1, 'run_attempt': attempt,
                         'head_sha': self.commit, 'status': 'in_progress', 'conclusion': None,
                         'started_at': self.at(1002)})
        self.lists[(1, attempt)] = rows

    def job(self, attempt, shard):
        target = self.layout['coordinator'][shard]
        name = campaign.job_name(shard, target)
        return next(job for job in self.lists[(1, attempt)] if job['name'] == name)

    def prepare(self, coordinator_attempt=2):
        def api(_repo, suffix):
            match = re.fullmatch(r'actions/runs/(\d+)/attempts/(\d+)', suffix)
            return copy.deepcopy(self.attempts[(int(match[1]), int(match[2]))])

        def jobs(_repo, run_id, attempt):
            rows = copy.deepcopy(self.lists[(run_id, attempt)])
            return {'total_count': len(rows), 'jobs': rows}

        def check_output(command, **_options):
            return self.commit + '\n' if command[1] == 'rev-parse' else b'workflow'

        with tempfile.TemporaryDirectory() as directory, patch.object(campaign, 'matrices', return_value=self.layout), \
                patch.object(campaign, 'api', side_effect=api), patch.object(campaign, 'jobs', side_effect=jobs), \
                patch.object(campaign.subprocess, 'check_output', side_effect=check_output), \
                patch.object(Path, 'read_bytes', return_value=b'workflow'):
            output = Path(directory) / 'manifest.json'
            campaign.prepare(self.repo, self.commit, 1, coordinator_attempt, output)
            with output.open('rb') as stream:
                raw = stream.read()
            return json.loads(raw), raw

    def test_first_attempts_write_schema_one(self):
        self.attempts[(1, 1)]['status'] = 'in_progress'
        self.attempts[(1, 1)]['conclusion'] = None
        self.set_jobs(1, {'a': 10, 'b': 11, 'c': 12, 'd': 13}, aggregate=True)
        manifest, raw = self.prepare(coordinator_attempt=1)
        expected = {'schema': 1, 'repository': self.repo, 'commit': self.commit,
                    'runs': {'coordinator': {'id': 1, 'attempt': 1, 'path': campaign.PATHS['coordinator'],
                                             'created_at': self.at(0)}},
                    'shards': {shard: {'target': target, 'run_id': '1', 'run_attempt': '1'}
                               for shard, target in (('a', 'A.cs'), ('b', 'B.cs'), ('c', 'C.cs'), ('d', 'D.cs'))},
                    'incomplete_reasons': []}
        self.assertEqual(expected, manifest)
        self.assertEqual((json.dumps(expected, indent=2, sort_keys=True) + '\n').encode(), raw)

    def test_origin_rule_selects_rerun_shards(self):
        manifest, _ = self.prepare()
        self.assertEqual(2, manifest['schema'])
        self.assertEqual([], manifest['incomplete_reasons'])
        # A started 1 s before attempt 2 began, B exactly when it began, C/D after.
        self.assertEqual(['1', '2', '2', '2'], [manifest['shards'][s]['run_attempt'] for s in 'abcd'])
        self.assertEqual(self.at(0), manifest['runs']['coordinator']['first_created_at'])
        self.assertEqual(self.at(1000), manifest['runs']['coordinator']['created_at'])
        origins = campaign.validate_manifest(manifest, self.commit, self.layout['coordinator'])
        self.assertEqual('1', origins['a']['run_attempt'])

    def test_unverified_origin_fails_closed(self):
        cases = {
            'no start in attempt 2': lambda: self.job(2, 'a').pop('started_at'),
            'start moved in attempt 1': lambda: self.job(1, 'a').update(started_at=self.at(998)),
            'attempt 1 job failed': lambda: self.job(1, 'a').update(conclusion='failure'),
            'shard job failed in attempt 2': lambda: self.job(2, 'c').update(conclusion='failure'),
            'attempt 1 job missing': lambda: self.lists[(1, 1)].pop(0),
            'attempt 1 run id differs': lambda: self.job(1, 'a').update(run_id=7),
        }
        for label, change in cases.items():
            with self.subTest(label):
                self.setUp()
                change()
                shard = 'c' if 'attempt 2' in label and 'failed' in label else 'a'
                manifest, _ = self.prepare()
                self.assertIn(f'{shard}: unverified attempt origin', manifest['incomplete_reasons'])
                self.assertTrue(manifest['incomplete_reasons'])
                campaign.validate_manifest(manifest, self.commit, self.layout['coordinator'])

    def test_job_before_every_attempt_or_without_attempt_starts_fails_closed(self):
        self.job(2, 'a')['started_at'] = self.at(-1)
        manifest, _ = self.prepare()
        self.assertEqual(['a: unverified attempt origin'], manifest['incomplete_reasons'])
        self.assertEqual('2', manifest['shards']['a']['run_attempt'])
        for change in (lambda doc: doc.pop('run_started_at'), lambda doc: doc.update(run_started_at='not a time')):
            with self.subTest(change=change):
                self.setUp()
                change(self.attempts[(1, 1)])
                manifest, _ = self.prepare()
                self.assertEqual([f'{s}: unverified attempt origin' for s in 'abcd'], manifest['incomplete_reasons'])

    def test_unreadable_origin_jobs_fail_closed(self):
        del self.lists[(1, 1)]
        manifest, _ = self.prepare()
        self.assertIn('a: unverified attempt origin', manifest['incomplete_reasons'])
        self.assertNotIn('b: unverified attempt origin', manifest['incomplete_reasons'])

    def test_invalid_attempt_document_prepares_no_manifest(self):
        self.attempts[(1, 1)]['head_branch'] = 'other'
        with self.assertRaisesRegex(ValueError, 'workflow, event, branch or commit mismatch'):
            self.prepare()

    def test_attempt_limit(self):
        for attempt in (5, 6):
            with self.subTest(attempt=attempt):
                self.setUp()
                for k in range(1, attempt + 1):
                    self.attempts[(1, k)] = self.run_doc(k, 1000 * (k - 1))
                self.attempts[(1, attempt)]['status'] = 'in_progress'
                self.attempts[(1, attempt)]['conclusion'] = None
                started = {s: 1000 * (attempt - 1) + 1 for s in 'abcd'}
                self.set_jobs(attempt, started, aggregate=True)
                manifest, _ = self.prepare(coordinator_attempt=attempt)
                self.assertEqual(2, manifest['schema'])
                self.assertEqual(attempt == 6, 'too many run attempts' in manifest['incomplete_reasons'])
                if attempt == 5:
                    self.assertEqual([], manifest['incomplete_reasons'])
                    self.assertEqual({'5'}, {manifest['shards'][s]['run_attempt'] for s in 'abcd'})

    def recovered_manifest(self):
        manifest, _ = self.prepare()
        return manifest

    def validate(self, manifest):
        return campaign.validate_manifest(manifest, self.commit, self.layout['coordinator'])

    def test_validate_manifest_schema_two(self):
        origins = self.validate(self.recovered_manifest())
        self.assertEqual({'target': 'B.cs', 'run_id': '1', 'run_attempt': '2'}, origins['b'])
        single = self.recovered_manifest()
        single['runs']['coordinator']['attempt'] = 1
        single['runs']['coordinator']['first_created_at'] = single['runs']['coordinator']['created_at']
        for shard in 'abcd':
            single['shards'][shard]['run_attempt'] = '1'
        cases = {
            'origin zero': lambda m: m['shards']['a'].update(run_attempt='0'),
            'origin with leading zero': lambda m: m['shards']['a'].update(run_attempt='01'),
            'origin above the run attempt': lambda m: m['shards']['a'].update(run_attempt='3'),
            'origin not a string': lambda m: m['shards']['a'].update(run_attempt=1),
            'first creation after creation': lambda m: m['runs']['coordinator'].update(
                first_created_at=self.at(1001)),
            'extra run key': lambda m: m['runs']['coordinator'].update(extra=1),
            'missing first creation': lambda m: m['runs']['coordinator'].pop('first_created_at'),
            'extra shard key': lambda m: m['shards']['a'].update(extra=1),
            'shard of another run': lambda m: m['shards']['d'].update(run_id='2'),
            'missing shard': lambda m: m['shards'].pop('d'),
            'schema three': lambda m: m.update(schema=3),
        }
        for label, change in cases.items():
            with self.subTest(label), self.assertRaises(ValueError):
                manifest = self.recovered_manifest()
                change(manifest)
                self.validate(manifest)
        with self.subTest('schema two with every origin equal to attempt one'), self.assertRaises(ValueError):
            self.validate(single)
        with self.subTest('schema one keeps rejecting an origin that is not its run attempt'), self.assertRaises(ValueError):
            manifest = self.recovered_manifest()
            manifest['schema'] = 1
            self.validate(manifest)

    def test_aggregate_accepts_rerun_shard_only_at_its_origin(self):
        repository = 'owner/repo'
        legacy_layout(self)
        rerun = 'publication'
        layout = {'coordinator': dict(c5_workflow.SHARDS)}
        runs = {'coordinator': {'id': int(RUN_ID), 'attempt': int(ATTEMPT), 'path': campaign.PATHS['coordinator'],
                                'created_at': '2026-10-25T17:59:00Z', 'first_created_at': '2026-10-25T17:00:00Z'}}
        origin = {name: ('1' if name != rerun else ATTEMPT) for name in c5_workflow.SHARDS}
        manifest = {'schema': 2, 'repository': repository, 'commit': COMMIT, 'runs': runs, 'incomplete_reasons': [],
                    'shards': {name: {'target': target, 'run_id': str(runs['coordinator']['id']),
                                      'run_attempt': origin[name]}
                               for name, target in layout['coordinator'].items()}}
        for variant in ('complete', 'rerun receipt says attempt 1'):
            with self.subTest(variant), tempfile.TemporaryDirectory() as temporary:
                directory = Path(temporary)
                fixture = AggregateFixture(directory)
                for name in c5_workflow.SHARDS:
                    if origin[name] != ATTEMPT:
                        fixture.paths[name] = fixture.paths[name].rename(
                            fixture.input / f'c5-mutation-{RUN_ID}-{origin[name]}-{name}')
                        fixture.receipts[name].update(run_id=RUN_ID, run_attempt=origin[name])
                        fixture.save(name)
                if variant != 'complete':
                    fixture.receipts[rerun]['run_attempt'] = '1'
                    fixture.save(rerun)
                manifest_path = directory / 'campaign.json'
                write_json(manifest_path, manifest)
                with patch.object(campaign, 'matrices', return_value=layout), \
                        patch.object(c5_workflow, 'git', side_effect=[COMMIT.encode(), b'2' * 40]), \
                        patch.dict(os.environ, {'GITHUB_REPOSITORY': repository}):
                    result = c5_workflow.aggregate(fixture.input, COMMIT, RUN_ID, ATTEMPT, fixture.output, manifest_path)
                summary = json.loads((fixture.output / 'summary.json').read_bytes())
                self.assertEqual(variant != 'complete', result == 1)
                self.assertIs(summary['measurement_complete'], variant == 'complete')
                if variant != 'complete':
                    self.assertTrue(any(rerun in reason and 'receipt identity/completion mismatch' in reason
                                        for reason in summary['incomplete_reasons']))


if __name__ == '__main__':
    unittest.main()
