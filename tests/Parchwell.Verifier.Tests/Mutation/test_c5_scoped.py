#!/usr/bin/env python3
"""Offline unit and workflow-contract tests for c5_scoped.py and verifier-c5-mutation-scoped.yml."""

from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

MUTATION_DIR = Path(__file__).resolve().parent
REPO_ROOT = MUTATION_DIR.parents[2]
if str(MUTATION_DIR) not in sys.path:
    sys.path.insert(0, str(MUTATION_DIR))

import c5_campaign
import c5_projection as projection
import c5_recovered_artifacts
import c5_runtime
import c5_scoped
import c5_workflow


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _zip_bytes(members: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', compression=zipfile.ZIP_DEFLATED) as zipped:
        for name, content in members.items():
            zipped.writestr(name, content)
    return buf.getvalue()


def _empty_counts(killed: int = 0, survived: int = 0) -> dict[str, int]:
    counts = {s: 0 for s in c5_workflow.STATUSES}
    counts['Killed'] = killed
    counts['Survived'] = survived
    return counts


def _target_summary(target_rel: str, killed: int, survived: int, parts: int = 1) -> dict:
    return {
        'target': target_rel,
        'parts': parts,
        'status_counts': _empty_counts(killed=killed, survived=survived),
        'numerator': killed,
        'denominator': killed + survived,
        'no_mutants': (killed + survived) == 0,
    }


def _baseline_summary_dict(run_id: int, attempt: int, commit: str, suite: str = 'fast',
                           overrides: dict[str, tuple[int, int]] | None = None) -> dict:
    overrides = overrides or {}
    targets = {}
    for key, (rel_target, parts) in c5_workflow.TARGETS.items():
        killed, survived = overrides.get(key, (10, 2))
        targets[key] = _target_summary(rel_target, killed, survived, parts=parts)
    counts = {s: sum(t['status_counts'][s] for t in targets.values()) for s in c5_workflow.STATUSES}
    num = sum(t['numerator'] for t in targets.values())
    den = sum(t['denominator'] for t in targets.values())
    return {
        'commit': commit,
        'tree': 'b' * 40,
        'run_id': str(run_id),
        'run_attempt': str(attempt),
        'suite': suite,
        'measurement_complete': True,
        'incomplete_reasons': [],
        'shards': {},
        'targets': targets,
        'status_counts': counts,
        'numerator': num,
        'denominator': den,
        'score_percent': 100.0 * num / den,
        'break_passed': 100 * num >= 60 * den,
    }


class FakeGitHubClient:
    """In-memory mock of GitHubClient for REST metadata and signed ZIP artifacts."""

    def __init__(self, json_routes: dict[str, object] | None = None,
                 artifacts: dict[int, bytes] | None = None):
        self.json_routes = dict(json_routes or {})
        self.artifacts = dict(artifacts or {})

    def get_json(self, path: str) -> object:
        if path not in self.json_routes:
            raise c5_recovered_artifacts.DownloadError(f'unexpected path {path}')
        return self.json_routes[path]

    def download_artifact_zip(self, repository: str, artifact: dict, destination: Path) -> None:
        raw = self.artifacts[artifact['id']]
        digest = 'sha256:' + _sha256(raw)
        if len(raw) != artifact['size_in_bytes'] or digest != artifact['digest']:
            raise c5_recovered_artifacts.DownloadError('artifact size or digest mismatch')
        destination.write_bytes(raw)


def _artifact_entry(art_id: int, name: str, run_id: int, commit: str, zip_data: bytes) -> dict:
    return {
        'id': art_id,
        'name': name,
        'expired': False,
        'size_in_bytes': len(zip_data),
        'digest': 'sha256:' + _sha256(zip_data),
        'workflow_run': {'id': run_id, 'head_sha': commit},
    }


def _run_payload(run_id: int, attempt: int, commit: str, workflow_path: str,
                 *, path: str | None = None, event: str = 'workflow_dispatch',
                 branch: str = 'main', status: str = 'completed',
                 conclusion: str | None = 'success', repository: str = 'owner/repo',
                 created_at: str = '2026-12-17T10:00:00Z',
                 run_started_at: str = '2026-12-17T10:00:05Z') -> dict:
    return {
        'id': run_id,
        'run_attempt': attempt,
        'path': workflow_path if path is None else path,
        'event': event,
        'head_branch': branch,
        'head_sha': commit,
        'status': status,
        'conclusion': conclusion,
        'repository': {'full_name': repository},
        'head_repository': {'full_name': repository},
        'created_at': created_at,
        'run_started_at': run_started_at,
    }


def _write_synthetic_shard(directory: Path, *, shard: str, target: str, commit: str,
                           tree: str, run_id: str, run_attempt: str, source_bytes: bytes,
                           statuses: list[str], suite: str = 'fast',
                           elapsed: float = 120.0, static_flag: bool = False) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    proj_src = directory / 'projection-src'
    rel_verifier_target = projection.VERIFIER + target
    proj_target_file = proj_src / rel_verifier_target
    proj_target_file.parent.mkdir(parents=True, exist_ok=True)
    proj_target_file.write_bytes(source_bytes)
    target_hash = _sha256(source_bytes)
    full_sources = {rel_verifier_target: target_hash}
    manifest = {
        'target': target,
        'original_sha256': full_sources,
        'projected_sha256': {rel_verifier_target: target_hash},
    }
    proj_path = directory / 'projection.json'
    c5_workflow.write_json(proj_path, manifest)

    config = c5_workflow.shard_config(shard, source_bytes)
    cfg_path = directory / 'shard-config.json'
    c5_workflow.write_json(cfg_path, config)

    cmd_log = directory / 'command.log'
    cmd_log.write_text('stryker ok\n', encoding='utf-8')

    mutants = []
    for idx, status in enumerate(statuses, 1):
        mutants.append({
            'id': str(idx),
            'mutatorName': 'Arithmetic',
            'replacement': f'-{idx}',
            'location': {
                'start': {'line': idx, 'column': 1},
                'end': {'line': idx, 'column': 5},
            },
            'status': status,
            'statusReason': 'Evaluated',
            'static': static_flag,
        })
    report = {
        'schemaVersion': '2',
        'projectRoot': '/workspace/src/Parchwell.Verifier',
        'thresholds': {'high': 80, 'low': 60, 'break': 60},
        'files': {target: {'language': 'cs', 'source': source_bytes.decode('utf-8'), 'mutants': mutants}},
    }
    report_path = directory / c5_workflow.REPORT_PATH
    report_path.parent.mkdir(parents=True, exist_ok=True)
    c5_workflow.write_json(report_path, report)

    receipt = {
        'shard': shard,
        'target': target,
        'commit': commit,
        'tree': tree,
        'run_id': run_id,
        'run_attempt': run_attempt,
        'argv': ['dotnet', 'stryker'],
        'cwd': str(directory),
        'environment_overrides': c5_workflow.suite_overrides(suite),
        'started_at_utc': '2026-12-17T10:00:00Z',
        'finished_at_utc': '2026-12-17T10:02:00Z',
        'source_sha256_before': full_sources,
        'source_sha256_after': full_sources,
        'config_sha256_before': _sha256(cfg_path.read_bytes()),
        'config_sha256_after': _sha256(cfg_path.read_bytes()),
        'projection_manifest_sha256': _sha256(proj_path.read_bytes()),
        'report_sha256': _sha256(report_path.read_bytes()),
        'command_log_sha256': _sha256(cmd_log.read_bytes()),
        'elapsed_seconds': elapsed,
        'child_exit_code': 0,
        'command_completed': True,
        'termination_reason': None,
        'tracked_clean_before': True,
        'tracked_clean_after': True,
        'static_regions': [list(r) for r in c5_workflow.shard_static_regions(shard, source_bytes)],
        'isolated': [],
        'isolation_error': None,
    }
    c5_workflow.write_json(directory / 'receipt.json', receipt)


class TargetSelectionTests(unittest.TestCase):
    def test_parse_targets_canonical_order_and_validation(self):
        self.assertEqual(
            ['phase', 'consumer-c14'],
            c5_scoped.parse_targets(' consumer-c14 , phase '),
        )
        for bad in ('', '   ', 'phase,', 'phase,phase', 'does-not-exist'):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                c5_scoped.parse_targets(bad)

    def test_selected_shards_for_single_and_multi_shard_targets(self):
        self.assertEqual({'phase': 'Judge/PhaseJudge.cs'}, c5_scoped.selected_shards_for(['phase']))
        proj_shards = c5_scoped.selected_shards_for(['b10-final-projection-codec'])
        self.assertEqual(8, len(proj_shards))
        self.assertIn('b10-final-projection-codec-p1-a', proj_shards)
        self.assertIn('b10-final-projection-codec-crossing', proj_shards)
        consumer_shards = c5_scoped.selected_shards_for(['consumer-phase-evidence'])
        self.assertEqual(15, len(consumer_shards))


class TempGitRepoMixin:
    def init_repo(self) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        subprocess.run(['git', 'init'], cwd=root, check=True, stdout=subprocess.DEVNULL)
        subprocess.run(['git', 'config', 'user.email', 'test@example.com'], cwd=root, check=True)
        subprocess.run(['git', 'config', 'user.name', 'Test'], cwd=root, check=True)
        self._write_repo_files(root)
        subprocess.run(['git', 'add', '-A'], cwd=root, check=True)
        subprocess.run(['git', 'commit', '-m', 'baseline'], cwd=root, check=True, stdout=subprocess.DEVNULL)
        return root

    def _write_repo_files(self, root: Path) -> None:
        files = {
            c5_scoped.TOOLS_PATH: (REPO_ROOT / c5_scoped.TOOLS_PATH).read_bytes(),
            c5_scoped.PROJECTION_PATH: (REPO_ROOT / c5_scoped.PROJECTION_PATH).read_bytes(),
            c5_scoped.TEST_PROJECT_PATH: (REPO_ROOT / c5_scoped.TEST_PROJECT_PATH).read_bytes(),
            c5_scoped.CONFIG_PATH: (REPO_ROOT / c5_scoped.CONFIG_PATH).read_bytes(),
            c5_scoped.RUNNER_PATH: (REPO_ROOT / c5_scoped.RUNNER_PATH).read_bytes(),
        }
        for _, (rel, _) in c5_workflow.TARGETS.items():
            files[f'src/Parchwell.Verifier/{rel}'] = b'namespace P { public class C { public int M() => 1; } }\n'
        for rel, content in files.items():
            dest = root / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(content)

    def git_rev(self, root: Path, ref: str = 'HEAD') -> str:
        return subprocess.check_output(['git', 'rev-parse', ref], cwd=root, text=True).strip()

    def git_commit_all(self, root: Path, message: str) -> str:
        subprocess.run(['git', 'add', '-A'], cwd=root, check=True)
        subprocess.run(['git', 'commit', '-m', message], cwd=root, check=True, stdout=subprocess.DEVNULL)
        return self.git_rev(root)


class BaselineAndGuardTests(TempGitRepoMixin, unittest.TestCase):
    def _setup_client(self, baseline_commit: str, *, run_id: int = 100, attempt: int = 1,
                      suite: str = 'fast', run_overrides: dict | None = None,
                      summary_overrides: dict | None = None, corrupt_digest: bool = False) -> FakeGitHubClient:
        run_doc = _run_payload(run_id, attempt, baseline_commit, c5_scoped.FULL_WORKFLOW_PATH, **(run_overrides or {}))
        summary = _baseline_summary_dict(run_id, attempt, baseline_commit, suite=suite)
        if summary_overrides:
            summary.update(summary_overrides)
        zdata = _zip_bytes({'summary.json': json.dumps(summary).encode('utf-8')})
        art = _artifact_entry(501, f'c5-summary-{run_id}-{attempt}', run_id, baseline_commit, zdata)
        if corrupt_digest:
            art['digest'] = 'sha256:' + '0' * 64
        routes = {
            f'/repos/owner/repo/actions/runs/{run_id}': run_doc,
            f'/repos/owner/repo/actions/runs/{run_id}/artifacts?per_page=100&page=1': {
                'total_count': 1, 'artifacts': [art],
            },
        }
        return FakeGitHubClient(routes, {501: zdata})

    def test_select_accepts_target_shared_verifier_and_test_changes(self):
        root = self.init_repo()
        base_sha = self.git_rev(root)
        # Modify one target, add an unrelated shared verifier file, and add a unit test file.
        (root / 'src/Parchwell.Verifier/Judge/PhaseJudge.cs').write_bytes(b'namespace P { public class C { public int M() => 2; } }\n')
        (root / 'src/Parchwell.Verifier/SharedHelper.cs').write_bytes(b'class Shared {}\n')
        (root / 'tests/Parchwell.Verifier.Tests/NewTests.cs').write_bytes(b'class T {}\n')
        head_sha = self.git_commit_all(root, 'head change')

        client = self._setup_client(base_sha)
        matrix_out = root / '.tmp/matrix.json'
        baseline_out = root / '.tmp/baseline.json'
        ctx = c5_scoped.select('owner/repo', head_sha, 'fast', 'phase', 100, matrix_out, baseline_out,
                               client=client, repo_root=root)
        self.assertEqual({'include': [{'shard': 'phase', 'target': 'Judge/PhaseJudge.cs'}]},
                         json.loads(matrix_out.read_text()))
        self.assertEqual(['phase'], ctx['selected_targets'])
        self.assertEqual(34, len(ctx['carried_forward_targets']))

    def test_baseline_validation_rejections(self):
        root = self.init_repo()
        base_sha = self.git_rev(root)
        client_ok = self._setup_client(base_sha)
        info, _ = c5_scoped.load_verified_baseline(client_ok, 'owner/repo', base_sha, 100, 'fast', repo_root=root)
        self.assertEqual(base_sha, info['commit'])

        bad_cases = [
            ('wrong workflow', {'run_overrides': {'path': '.github/workflows/other.yml'}}, 'fast'),
            ('non-main', {'run_overrides': {'branch': 'feature'}}, 'fast'),
            ('wrong event', {'run_overrides': {'event': 'pull_request'}}, 'fast'),
            ('failed run', {'run_overrides': {'conclusion': 'failure'}}, 'fast'),
            ('suite mismatch', {}, 'full'),
            ('incomplete summary', {'summary_overrides': {'measurement_complete': False}}, 'fast'),
            ('break failed', {'summary_overrides': {'break_passed': False}}, 'fast'),
            ('corrupt digest', {'corrupt_digest': True}, 'fast'),
        ]
        for label, kwargs, requested_suite in bad_cases:
            with self.subTest(label=label):
                bad_client = self._setup_client(base_sha, **kwargs)
                with self.assertRaises((ValueError, c5_recovered_artifacts.DownloadError)):
                    c5_scoped.load_verified_baseline(bad_client, 'owner/repo', base_sha, 100, requested_suite, repo_root=root)

        # Non-ancestor baseline commit rejected.
        subprocess.run(['git', 'checkout', '-b', 'side'], cwd=root, check=True, stdout=subprocess.DEVNULL)
        (root / 'README_SIDE.md').write_text('side')
        side_sha = self.git_commit_all(root, 'side')
        subprocess.run(['git', 'checkout', '-b', 'main_line', base_sha], cwd=root, check=True, stdout=subprocess.DEVNULL)
        (root / 'README_MAIN.md').write_text('main')
        main_sha = self.git_commit_all(root, 'main')
        side_client = self._setup_client(side_sha)
        with self.assertRaisesRegex(ValueError, 'not an ancestor'):
            c5_scoped.load_verified_baseline(side_client, 'owner/repo', main_sha, 100, 'fast', repo_root=root)

    def test_fail_closed_guards_reject_unqualified_drifts_and_allow_declarative_table_addition(self):
        root = self.init_repo()
        base_sha = self.git_rev(root)
        base_targets = _baseline_summary_dict(100, 1, base_sha)['targets']

        guard_mutations = [
            ('tools', c5_scoped.TOOLS_PATH, b'{}', 'dotnet tool pin changed'),
            ('projection', c5_scoped.PROJECTION_PATH, b'# edited\n', 'projection helper changed'),
            ('csproj', c5_scoped.TEST_PROJECT_PATH, b'<Project />', 'test project changed'),
            ('stryker non-mutate', c5_scoped.CONFIG_PATH,
             json.dumps({'stryker-config': {'mutate': [], 'coverage-analysis': 'off'}}).encode(),
             'non-mutate setting changed'),
            ('runner executable', c5_scoped.RUNNER_PATH,
             (root / c5_scoped.RUNNER_PATH).read_bytes() + b'\ndef extra_hook():\n    return 1\n',
             'executable code changed'),
            ('unselected target', 'src/Parchwell.Verifier/VerifyRun/A01/A01EvidenceRecorder.cs',
             b'namespace P { public class C { public int M() => 99; } }\n',
             "unselected target 'a01' modified"),
        ]
        for label, rel, new_bytes, pattern in guard_mutations:
            with self.subTest(label=label):
                subprocess.run(['git', 'checkout', '-f', base_sha], cwd=root, check=True, stdout=subprocess.DEVNULL)
                (root / rel).write_bytes(new_bytes)
                head_sha = self.git_commit_all(root, label)
                with self.assertRaisesRegex(ValueError, pattern):
                    c5_scoped.verify_scoped_guards(base_sha, head_sha, ['phase'], base_targets, repo_root=root)

        # Removed target in baseline rejected.
        subprocess.run(['git', 'checkout', '-f', base_sha], cwd=root, check=True, stdout=subprocess.DEVNULL)
        head_sha = self.git_commit_all(root, 'noop') if False else base_sha
        removed_targets = {**base_targets, 'removed-target': _target_summary('Judge/Removed.cs', 5, 0)}
        with self.assertRaisesRegex(ValueError, 'target removed or retargeted'):
            c5_scoped.verify_scoped_guards(base_sha, head_sha, ['phase'], removed_targets, repo_root=root)

        # Declarative TARGETS + stryker mutate addition is allowed when selected, rejected when omitted.
        subprocess.run(['git', 'checkout', '-f', base_sha], cwd=root, check=True, stdout=subprocess.DEVNULL)
        runner_text = (root / c5_scoped.RUNNER_PATH).read_text()
        patched_runner = runner_text.replace(
            '    "consumer-c14": ("VerifyRun/Consumer/Judgement/C14Judgement.cs", 1),\n}',
            '    "consumer-c14": ("VerifyRun/Consumer/Judgement/C14Judgement.cs", 1),\n'
            '    "k02": ("VerifyRun/Consumer/Judgement/K02Judgement.cs", 1),\n}',
        )
        (root / c5_scoped.RUNNER_PATH).write_text(patched_runner)
        cfg = json.loads((root / c5_scoped.CONFIG_PATH).read_text())
        cfg['stryker-config']['mutate'].append('VerifyRun/Consumer/Judgement/K02Judgement.cs')
        (root / c5_scoped.CONFIG_PATH).write_text(json.dumps(cfg, indent=2))
        new_target_file = root / 'src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/K02Judgement.cs'
        new_target_file.write_bytes(b'class K02 {}')
        head_sha = self.git_commit_all(root, 'declarative k02')

        new_targets_map = {**c5_workflow.TARGETS, 'k02': ('VerifyRun/Consumer/Judgement/K02Judgement.cs', 1)}
        with patch.dict(c5_workflow.TARGETS, new_targets_map, clear=True):
            with self.assertRaisesRegex(ValueError, "new target 'k02' must be included"):
                c5_scoped.verify_scoped_guards(base_sha, head_sha, ['phase'], base_targets, repo_root=root)
            c5_scoped.verify_scoped_guards(base_sha, head_sha, ['k02'], base_targets, repo_root=root)


class ScopedAggregationTests(TempGitRepoMixin, unittest.TestCase):
    def _mock_projection_validate(self, manifest, src_dir, target, sources):
        return manifest['original_sha256'][projection.VERIFIER + target]

    def test_carry_forward_passes_under_60_target_when_combined_above_60(self):
        root = self.init_repo()
        base_sha = self.git_rev(root)
        target_rel = 'VerifyRun/Consumer/ConsumerRepeatExtension.cs'
        head_source = b'namespace P { public class C { public int M() => 2; } }\n'
        (root / f'src/Parchwell.Verifier/{target_rel}').write_bytes(head_source)
        head_sha = self.git_commit_all(root, 'update consumer-repeat-extension')
        tree_sha = subprocess.check_output(['git', 'rev-parse', 'HEAD^{tree}'], cwd=root, text=True).strip()

        run_id, attempt = 777, 1
        shard_dir = root / '.work/input' / f'c5-mutation-{run_id}-{attempt}-consumer-repeat-extension'
        _write_synthetic_shard(
            shard_dir,
            shard='consumer-repeat-extension',
            target=target_rel,
            commit=head_sha,
            tree=tree_sha,
            run_id=str(run_id),
            run_attempt=str(attempt),
            source_bytes=head_source,
            # 1 Killed, 4 Survived => 20% on this target alone, well below 60%.
            statuses=['Killed'] + ['Survived'] * 4,
        )

        base_summary = _baseline_summary_dict(100, 1, base_sha)
        context = {
            'schema': 1,
            'repository': 'owner/repo',
            'commit': head_sha,
            'suite': 'fast',
            'selected_targets': ['consumer-repeat-extension'],
            'selected_shards': {'consumer-repeat-extension': target_rel},
            'baseline': {
                'run_id': 100,
                'run_attempt': 1,
                'commit': base_sha,
                'summary_sha256': 'a' * 64,
            },
            'carried_forward_targets': {
                k: v for k, v in base_summary['targets'].items() if k != 'consumer-repeat-extension'
            },
        }
        baseline_file = root / '.work/baseline/baseline-context.json'
        baseline_file.parent.mkdir(parents=True, exist_ok=True)
        c5_workflow.write_json(baseline_file, context)

        out_dir = root / '.work/summary'
        with patch.object(projection, 'validate', side_effect=self._mock_projection_validate):
            rc = c5_scoped.aggregate(
                'owner/repo', head_sha, str(run_id), str(attempt), 'fast',
                'consumer-repeat-extension', 100, root / '.work/input', root / '.work/baseline', out_dir,
                client=None, repo_root=root, baseline_context_path=baseline_file,
            )
        self.assertEqual(0, rc, json.loads((out_dir / 'summary.json').read_text())['incomplete_reasons'])
        summary = json.loads((out_dir / 'summary.json').read_text())
        self.assertTrue(summary['measurement_complete'])
        self.assertTrue(summary['break_passed'])
        self.assertEqual('targets', summary['scope'])
        self.assertEqual('fresh', summary['targets']['consumer-repeat-extension']['measurement'])
        self.assertEqual('carried_forward', summary['targets']['phase']['measurement'])
        self.assertEqual(1, summary['targets']['consumer-repeat-extension']['numerator'])
        self.assertEqual(5, summary['targets']['consumer-repeat-extension']['denominator'])
        self.assertGreater(summary['score_percent'], 60.0)
        survivors = json.loads((out_dir / 'survivors.json').read_text())
        self.assertEqual(4, len(survivors['survivors']))

    def test_carry_forward_fails_when_combined_drops_below_60_or_static_unisolated(self):
        root = self.init_repo()
        base_sha = self.git_rev(root)
        target_rel = 'Judge/PhaseJudge.cs'
        head_source = (root / f'src/Parchwell.Verifier/{target_rel}').read_bytes()
        tree_sha = subprocess.check_output(['git', 'rev-parse', 'HEAD^{tree}'], cwd=root, text=True).strip()

        # Case 1: combined score < 60%.
        shard_dir = root / '.work/in1' / 'c5-mutation-888-1-phase'
        _write_synthetic_shard(
            shard_dir, shard='phase', target=target_rel, commit=base_sha, tree=tree_sha,
            run_id='888', run_attempt='1', source_bytes=head_source,
            statuses=['Killed'] + ['Survived'] * 300,
        )
        base_summary = _baseline_summary_dict(
            100, 1, base_sha, overrides={k: (5, 5) for k in c5_workflow.TARGETS})
        baseline_file = root / '.work/b1/baseline-context.json'
        baseline_file.parent.mkdir(parents=True, exist_ok=True)
        c5_workflow.write_json(baseline_file, {
            'schema': 1, 'repository': 'owner/repo', 'commit': base_sha, 'suite': 'fast',
            'selected_targets': ['phase'], 'selected_shards': {'phase': target_rel},
            'baseline': {'run_id': 100, 'run_attempt': 1, 'commit': base_sha, 'summary_sha256': 'a' * 64},
            'carried_forward_targets': {k: v for k, v in base_summary['targets'].items() if k != 'phase'},
        })
        out1 = root / '.work/out1'
        with patch.object(projection, 'validate', side_effect=self._mock_projection_validate):
            rc1 = c5_scoped.aggregate(
                'owner/repo', base_sha, '888', '1', 'fast', 'phase', 100,
                root / '.work/in1', root / '.work/b1', out1,
                client=None, repo_root=root, baseline_context_path=baseline_file,
            )
        self.assertEqual(1, rc1)
        s1 = json.loads((out1 / 'summary.json').read_text())
        self.assertTrue(s1['measurement_complete'])
        self.assertFalse(s1['break_passed'])

        # Case 2: static mutant tested outside isolation makes measurement incomplete.
        shard_dir2 = root / '.work/in2' / 'c5-mutation-889-1-phase'
        _write_synthetic_shard(
            shard_dir2, shard='phase', target=target_rel, commit=base_sha, tree=tree_sha,
            run_id='889', run_attempt='1', source_bytes=head_source,
            statuses=['Killed'], static_flag=True,
        )
        out2 = root / '.work/out2'
        with patch.object(projection, 'validate', side_effect=self._mock_projection_validate):
            rc2 = c5_scoped.aggregate(
                'owner/repo', base_sha, '889', '1', 'fast', 'phase', 100,
                root / '.work/in2', root / '.work/b1', out2,
                client=None, repo_root=root, baseline_context_path=baseline_file,
            )
        self.assertEqual(1, rc2)
        s2 = json.loads((out2 / 'summary.json').read_text())
        self.assertFalse(s2['measurement_complete'])
        self.assertIsNone(s2['break_passed'])
        self.assertTrue(any('static mutant 1 tested outside isolation' in r for r in s2['incomplete_reasons']))

    def test_rerun_attempt_recovers_earlier_baseline_and_shard_artifacts(self):
        root = self.init_repo()
        base_sha = self.git_rev(root)
        target_rel = 'Judge/PhaseJudge.cs'
        source_bytes = (root / f'src/Parchwell.Verifier/{target_rel}').read_bytes()
        tree_sha = subprocess.check_output(['git', 'rev-parse', 'HEAD^{tree}'], cwd=root, text=True).strip()

        base_summary = _baseline_summary_dict(100, 1, base_sha)
        base_summary_zip = _zip_bytes({'summary.json': json.dumps(base_summary).encode('utf-8')})
        base_summary_bytes = json.dumps(base_summary).encode('utf-8')
        context = {
            'schema': 1, 'repository': 'owner/repo', 'commit': base_sha, 'suite': 'fast',
            'selected_targets': ['phase'], 'selected_shards': {'phase': target_rel},
            'baseline': {
                'run_id': 100, 'run_attempt': 1, 'commit': base_sha,
                'summary_sha256': _sha256(base_summary_bytes),
            },
            'carried_forward_targets': {k: v for k, v in base_summary['targets'].items() if k != 'phase'},
        }
        ctx_zip = _zip_bytes({'baseline-context.json': json.dumps(context).encode('utf-8')})

        shard_tmp = root / '.work/attempt1-shard'
        _write_synthetic_shard(
            shard_tmp, shard='phase', target=target_rel, commit=base_sha, tree=tree_sha,
            run_id='900', run_attempt='1', source_bytes=source_bytes,
            statuses=['Killed'] * 10,
        )
        shard_members = {
            p.relative_to(shard_tmp).as_posix(): p.read_bytes()
            for p in shard_tmp.rglob('*') if p.is_file()
        }
        shard_zip = _zip_bytes(shard_members)

        run_1 = _run_payload(
            900, 1, base_sha, c5_scoped.SCOPED_WORKFLOW_PATH,
            status='completed', conclusion='failure',
            created_at='2026-12-17T10:00:00Z', run_started_at='2026-12-17T10:00:05Z',
        )
        run_2 = _run_payload(
            900, 2, base_sha, c5_scoped.SCOPED_WORKFLOW_PATH,
            status='in_progress', conclusion=None,
            created_at='2026-12-17T10:15:00Z', run_started_at='2026-12-17T10:15:05Z',
        )
        jobs_1 = {
            'total_count': 3,
            'jobs': [
                {'id': 1, 'run_id': 900, 'run_attempt': 1, 'head_sha': base_sha, 'name': 'select',
                 'status': 'completed', 'conclusion': 'success', 'started_at': '2026-12-17T10:00:10Z'},
                {'id': 2, 'run_id': 900, 'run_attempt': 1, 'head_sha': base_sha,
                 'name': 'mutation (phase, Judge/PhaseJudge.cs)',
                 'status': 'completed', 'conclusion': 'success', 'started_at': '2026-12-17T10:01:00Z'},
                {'id': 3, 'run_id': 900, 'run_attempt': 1, 'head_sha': base_sha, 'name': 'aggregate',
                 'status': 'completed', 'conclusion': 'failure', 'started_at': '2026-12-17T10:10:00Z'},
            ],
        }
        jobs_2 = {
            'total_count': 3,
            'jobs': [
                jobs_1['jobs'][0],
                jobs_1['jobs'][1],
                {'id': 4, 'run_id': 900, 'run_attempt': 2, 'head_sha': base_sha, 'name': 'aggregate',
                 'status': 'in_progress', 'conclusion': None, 'started_at': '2026-12-17T10:15:10Z'},
            ],
        }
        # Reconstruct attempt-2 view where own_jobs reports attempt=2 on jobs list wrapper while timestamps match attempt 1.
        jobs_2_api = {
            'total_count': 3,
            'jobs': [
                {**jobs_1['jobs'][0], 'run_attempt': 2},
                {**jobs_1['jobs'][1], 'run_attempt': 2},
                jobs_2['jobs'][2],
            ],
        }
        client = FakeGitHubClient(
            json_routes={
                '/repos/owner/repo/actions/runs/900/attempts/1': run_1,
                '/repos/owner/repo/actions/runs/900/attempts/2': run_2,
                '/repos/owner/repo/actions/runs/900/attempts/1/jobs?per_page=100&page=1': jobs_1,
                '/repos/owner/repo/actions/runs/900/attempts/2/jobs?per_page=100&page=1': jobs_2_api,
                '/repos/owner/repo/actions/runs/900/artifacts?per_page=100&page=1': {
                    'total_count': 2,
                    'artifacts': [
                        _artifact_entry(601, 'c5-scoped-baseline-900-1', 900, base_sha, ctx_zip),
                        _artifact_entry(602, 'c5-mutation-900-1-phase', 900, base_sha, shard_zip),
                    ],
                },
                '/repos/owner/repo/actions/runs/100': _run_payload(100, 1, base_sha, c5_scoped.FULL_WORKFLOW_PATH),
                '/repos/owner/repo/actions/runs/100/artifacts?per_page=100&page=1': {
                    'total_count': 1,
                    'artifacts': [_artifact_entry(501, 'c5-summary-100-1', 100, base_sha, base_summary_zip)],
                },
            },
            artifacts={501: base_summary_zip, 601: ctx_zip, 602: shard_zip},
        )
        input_dir = root / '.work/in_recovered'
        baseline_dir = root / '.work/base_recovered'
        out_dir = root / '.work/out_recovered'
        with patch.object(projection, 'validate', side_effect=self._mock_projection_validate):
            rc = c5_scoped.aggregate(
                'owner/repo', base_sha, '900', '2', 'fast', 'phase', 100,
                input_dir, baseline_dir, out_dir, client=client, repo_root=root,
            )
        self.assertEqual(0, rc, json.loads((out_dir / 'summary.json').read_text())['incomplete_reasons'])
        campaign = json.loads((out_dir / 'campaign.json').read_text())
        self.assertEqual(2, campaign['schema'])
        self.assertEqual('1', campaign['shards']['phase']['run_attempt'])
        self.assertEqual('targets', campaign['scope'])


class ScopedWorkflowContractTests(unittest.TestCase):
    def test_scoped_workflow_contract(self):
        import yaml

        wf_path = REPO_ROOT / '.github/workflows/verifier-c5-mutation-scoped.yml'
        full_path = REPO_ROOT / '.github/workflows/verifier-c5-mutation.yml'
        wf = yaml.safe_load(wf_path.read_text())
        full = yaml.safe_load(full_path.read_text())

        triggers = wf[True]
        self.assertEqual({'workflow_dispatch'}, set(triggers))
        inputs = triggers['workflow_dispatch']['inputs']
        self.assertEqual(['targets', 'baseline_run_id', 'suite'], list(inputs))
        self.assertTrue(inputs['targets']['required'])
        self.assertTrue(inputs['baseline_run_id']['required'])
        self.assertEqual(['fast', 'full'], inputs['suite']['options'])
        self.assertEqual('fast', inputs['suite']['default'])

        self.assertEqual({'select', 'mutation', 'aggregate'}, set(wf['jobs']))
        for name, job in wf['jobs'].items():
            self.assertIn("github.ref == 'refs/heads/main'", job['if'], name)
            for step in job['steps']:
                uses = step.get('uses')
                if uses:
                    self.assertRegex(uses, r'^[^@]+@[0-9a-f]{40}$', uses)
                if uses and uses.startswith('actions/upload-artifact@'):
                    self.assertEqual(90, step['with']['retention-days'])
                    if 'c5-mutation-' in step['with'].get('name', ''):
                        self.assertIn('!${{ env.C5_OUTPUT }}/stryker/logs/**', step['with']['path'])

        self.assertEqual(0, wf['jobs']['select']['steps'][0]['with']['fetch-depth'])
        self.assertEqual(0, wf['jobs']['aggregate']['steps'][0]['with']['fetch-depth'])
        full_uses = {step['uses'] for job in full['jobs'].values() for step in job['steps'] if 'uses' in step}
        scoped_uses = {step['uses'] for job in wf['jobs'].values() for step in job['steps'] if 'uses' in step}
        self.assertTrue(scoped_uses <= full_uses)


if __name__ == '__main__':
    unittest.main()
