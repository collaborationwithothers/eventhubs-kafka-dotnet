#!/usr/bin/env python3
"""Select, verify, and aggregate target-scoped C5 verifier mutation runs."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import tempfile
import zipfile

import c5_campaign
import c5_projection as projection
import c5_recovered_artifacts
import c5_runtime
import c5_workflow

ROOT = Path(__file__).resolve().parents[3]
SCOPED_WORKFLOW_PATH = '.github/workflows/verifier-c5-mutation-scoped.yml'
FULL_WORKFLOW_PATH = '.github/workflows/verifier-c5-mutation.yml'
TOOLS_PATH = '.config/dotnet-tools.json'
GLOBAL_JSON_PATH = 'global.json'
DIRECTORY_BUILD_PROPS_PATH = 'Directory.Build.props'
DIRECTORY_PACKAGES_PROPS_PATH = 'Directory.Packages.props'
VERIFIER_PROJECT_PATH = 'src/Parchwell.Verifier/Parchwell.Verifier.csproj'
TEST_PROJECT_PATH = 'tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj'
XUNIT_RUNNER_CONFIG_PATH = 'tests/Parchwell.Verifier.Tests/xunit.runner.json'
PROJECTION_PATH = 'tests/Parchwell.Verifier.Tests/Mutation/c5_projection.py'
CAMPAIGN_PATH = 'tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py'
FAST_EXCLUDED_PATH = 'tests/Parchwell.Verifier.Tests/Mutation/c5-fast-suite-excluded.json'
CONFIG_PATH = 'tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json'
RUNNER_PATH = 'tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py'

EXACT_GUARD_PATHS = (
    (FULL_WORKFLOW_PATH, 'verifier-c5-mutation.yml changed; full run required'),
    (TOOLS_PATH, 'dotnet tool pin changed; full run required'),
    (GLOBAL_JSON_PATH, 'global.json changed; full run required'),
    (DIRECTORY_BUILD_PROPS_PATH, 'Directory.Build.props changed; full run required'),
    (DIRECTORY_PACKAGES_PROPS_PATH, 'Directory.Packages.props changed; full run required'),
    (VERIFIER_PROJECT_PATH, 'verifier project changed; full run required'),
    (TEST_PROJECT_PATH, 'test project changed; full run required'),
    (XUNIT_RUNNER_CONFIG_PATH, 'xunit.runner.json changed; full run required'),
    (PROJECTION_PATH, 'projection helper changed; full run required'),
    (CAMPAIGN_PATH, 'campaign validator changed; full run required'),
    (FAST_EXCLUDED_PATH, 'fast-suite exclusion list changed; full run required'),
)


def make_transport(token: str | None = None) -> c5_recovered_artifacts.Transport:
    """Construct a GitHub REST transport using the configured or environment token."""
    return c5_recovered_artifacts.Transport(token or os.environ.get('GH_TOKEN'))


def github_get_json(transport: object, path: str) -> object:
    """Fetch and strictly parse a GitHub REST JSON document."""
    if hasattr(transport, 'get_json'):
        return transport.get_json(path)
    raw = transport.request(path, c5_recovered_artifacts.read_response)
    return c5_runtime.strict_json(raw)


def download_artifact_zip(transport: object, repository: str, artifact: dict, destination: Path) -> None:
    """Download and SHA-256 verify an Actions artifact zip archive."""
    if hasattr(transport, 'download_artifact_zip'):
        transport.download_artifact_zip(repository, artifact, destination)
        return
    size, digest = transport.request(
        f'/repos/{repository}/actions/artifacts/{artifact["id"]}/zip',
        lambda response, deadline: c5_recovered_artifacts.save_archive(
            response, deadline, destination, artifact['size_in_bytes']))
    if size != artifact['size_in_bytes'] or 'sha256:' + digest != artifact['digest']:
        raise c5_recovered_artifacts.DownloadError('artifact size or digest mismatch')


def _git_output(repo_root: Path, *args: str) -> bytes:
    return subprocess.check_output(['git', *args], cwd=repo_root, stderr=subprocess.PIPE)


def _git_blob(repo_root: Path, ref: str, path: str) -> bytes:
    return _git_output(repo_root, 'show', f'{ref}:{path}')


def _git_tree_paths(repo_root: Path, ref: str) -> set[str]:
    raw = _git_output(repo_root, 'ls-tree', '-r', '--name-only', '-z', ref)
    return {p for p in raw.decode('utf-8').rstrip('\0').split('\0') if p}


def _is_guarded_build_file(path: str) -> bool:
    name = PurePosixPath(path).name
    return (
        path.endswith(('.csproj', '.props', '.targets'))
        or name in ('NuGet.config', 'NuGet.Config', 'packages.lock.json')
    )


def _is_ancestor(repo_root: Path, ancestor: str, descendant: str) -> bool:
    result = subprocess.run(
        ['git', 'merge-base', '--is-ancestor', ancestor, descendant],
        cwd=repo_root,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    return result.returncode == 0


def parse_targets(raw: str) -> list[str]:
    """Validate comma-separated C5 target keys and return them in canonical table order."""
    c5_campaign.require(isinstance(raw, str) and raw.strip(), 'targets must be non-empty')
    seen = set()
    for token in raw.split(','):
        key = token.strip()
        c5_campaign.require(bool(key), 'empty target entry')
        c5_campaign.require(key not in seen, f'duplicate target {key!r}')
        c5_campaign.require(key in c5_workflow.TARGETS, f'unknown target {key!r}')
        seen.add(key)
    return [key for key in c5_workflow.TARGETS if key in seen]


def selected_shards_for(selected_targets: list[str]) -> dict[str, str]:
    """Return the physical shard-to-target mapping for the selected target keys."""
    selected = set(selected_targets)
    shards = {
        shard: target
        for shard, target in c5_workflow.SHARDS.items()
        if c5_workflow.PARTS[shard][0] in selected
    }
    c5_campaign.require(bool(shards), 'selected targets cover no shards')
    c5_campaign.require(len(shards) <= c5_campaign.SINGLE_WORKFLOW_LIMIT, 'selected shard count exceeds matrix limit')
    return shards


def validate_repo_commit_suite(repository: str, commit: str, suite: str) -> None:
    """Validate common repository, commit, and suite parameters."""
    c5_campaign.require(
        isinstance(repository, str) and re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', repository) is not None,
        'invalid repository',
    )
    c5_campaign.require(
        isinstance(commit, str) and re.fullmatch(r'[0-9a-f]{40}', commit) is not None,
        'invalid commit',
    )
    c5_campaign.require(suite in c5_workflow.SUITES, 'unsupported suite')


def _validate_workflow_run(run: object, workflow_path: str, repository: str,
                           run_id: int, attempt: int | None = None,
                           expected_commit: str | None = None) -> tuple[str, int, str]:
    c5_campaign.require(isinstance(run, dict), 'invalid workflow run response')
    c5_campaign.require(run.get('id') == run_id and type(run.get('id')) is int, 'run id mismatch')
    run_attempt = run.get('run_attempt')
    c5_campaign.require(type(run_attempt) is int and run_attempt > 0, 'invalid run attempt')
    if attempt is not None:
        c5_campaign.require(run_attempt == attempt, 'run attempt mismatch')
    commit = run.get('head_sha')
    c5_campaign.require(
        isinstance(commit, str) and re.fullmatch(r'[0-9a-f]{40}', commit) is not None,
        'invalid run head commit',
    )
    if expected_commit is not None:
        c5_campaign.require(commit == expected_commit, 'run commit mismatch')
    c5_campaign.require(
        run.get('path') == workflow_path
        and run.get('event') == 'workflow_dispatch'
        and run.get('head_branch') == 'main',
        'run workflow, event or branch mismatch',
    )
    c5_campaign.require(
        isinstance(run.get('repository'), dict)
        and run['repository'].get('full_name') == repository
        and isinstance(run.get('head_repository'), dict)
        and run['head_repository'].get('full_name') == repository,
        'run repository mismatch',
    )
    created_at = run.get('created_at')
    c5_campaign.timestamp(created_at)
    return commit, run_attempt, created_at


def _list_run_artifacts(client: object, repository: str, run_id: int, commit: str) -> dict[str, dict]:
    rows, total = [], None
    for page in range(1, 11):
        data = github_get_json(client, f'/repos/{repository}/actions/runs/{run_id}/artifacts?per_page=100&page={page}')
        c5_campaign.require(
            isinstance(data, dict)
            and type(data.get('total_count')) is int
            and 0 <= data['total_count'] <= 1000
            and isinstance(data.get('artifacts'), list),
            'invalid artifact catalog',
        )
        c5_campaign.require(total is None or total == data['total_count'], 'artifact count changed')
        total = data['total_count']
        batch = data['artifacts']
        c5_campaign.require(len(batch) <= 100, 'invalid artifact page')
        rows.extend(batch)
        c5_campaign.require(len(rows) <= total, 'extra artifacts')
        if len(rows) == total:
            break
        c5_campaign.require(len(batch) == 100, 'missing artifact page')
    c5_campaign.require(len(rows) == total, 'artifact catalog exceeds page limit')
    by_name, ids = {}, set()
    for artifact in rows:
        c5_campaign.require(isinstance(artifact, dict) and isinstance(artifact.get('name'), str), 'invalid artifact')
        name = artifact['name']
        c5_campaign.require(name not in by_name, f'duplicate artifact {name!r}')
        info = artifact.get('workflow_run')
        digest = artifact.get('digest')
        c5_campaign.require(
            type(artifact.get('id')) is int
            and artifact['id'] > 0
            and artifact['id'] not in ids
            and artifact.get('expired') is False
            and type(artifact.get('size_in_bytes')) is int
            and artifact['size_in_bytes'] > 0
            and isinstance(digest, str)
            and re.fullmatch(r'sha256:[0-9a-f]{64}', digest) is not None
            and isinstance(info, dict)
            and info.get('id') == run_id
            and info.get('head_sha') == commit,
            'invalid, expired or foreign run artifact',
        )
        by_name[name] = artifact
        ids.add(artifact['id'])
    return by_name


def _validate_archive_entries(archive: Path, required_member: str) -> None:
    names = set()
    with zipfile.ZipFile(archive) as zipped:
        for item in zipped.infolist():
            name = item.filename
            path = PurePosixPath(name)
            if (not name or '\\' in name or name.startswith('/')
                    or any(part in ('', '.', '..') for part in name.rstrip('/').split('/'))
                    or path.is_absolute() or (path.parts and ':' in path.parts[0])
                    or name.rstrip('/') in names or stat.S_ISLNK(item.external_attr >> 16)):
                raise ValueError('unsafe or duplicate archive entry')
            names.add(name.rstrip('/'))
        c5_campaign.require(
            any(item.filename == required_member and not item.is_dir() for item in zipped.infolist()),
            f'archive missing {required_member}',
        )


def _read_member_from_artifact(client: object, repository: str, artifact: dict,
                               member: str, tmp_dir: Path) -> bytes:
    archive = tmp_dir / 'artifact.zip'
    download_artifact_zip(client, repository, artifact, archive)
    _validate_archive_entries(archive, member)
    with zipfile.ZipFile(archive) as zipped:
        return zipped.read(member)


def _extract_artifact(client: object, repository: str, artifact: dict,
                      required_member: str, target_dir: Path) -> None:
    if target_dir.exists() or target_dir.is_symlink():
        raise ValueError(f'artifact output already exists: {target_dir}')
    target_dir.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.c5-scoped-download-', dir=target_dir.parent) as temporary:
        tmp = Path(temporary)
        archive, extracted = tmp / 'artifact.zip', tmp / 'extracted'
        download_artifact_zip(client, repository, artifact, archive)
        _validate_archive_entries(archive, required_member)
        extracted.mkdir()
        with zipfile.ZipFile(archive) as zipped:
            zipped.extractall(extracted)
        os.rename(extracted, target_dir)


def _validate_target_summary(key: str, entry: object) -> dict:
    c5_campaign.require(isinstance(entry, dict), f'invalid baseline target summary for {key}')
    required_keys = {'target', 'parts', 'status_counts', 'numerator', 'denominator', 'no_mutants'}
    c5_campaign.require(required_keys <= set(entry), f'incomplete baseline target summary for {key}')
    c5_campaign.require(isinstance(entry['target'], str) and entry['target'], f'invalid target path for {key}')
    c5_campaign.require(type(entry['parts']) is int and entry['parts'] > 0, f'invalid parts count for {key}')
    c5_campaign.require(isinstance(entry['no_mutants'], bool), f'invalid no_mutants flag for {key}')
    counts = entry['status_counts']
    c5_campaign.require(
        isinstance(counts, dict)
        and set(counts) == set(c5_workflow.STATUSES)
        and all(type(counts[s]) is int and counts[s] >= 0 for s in c5_workflow.STATUSES),
        f'invalid status_counts for {key}',
    )
    numerator, denominator = entry['numerator'], entry['denominator']
    c5_campaign.require(
        type(numerator) is int and type(denominator) is int and 0 <= numerator <= denominator,
        f'invalid score counts for {key}',
    )
    expected_num = counts['Killed'] + counts['Timeout']
    # Match c5_workflow.populations(): RuntimeError is counted in TESTED, not in the score denominator.
    expected_den = expected_num + counts['Survived'] + counts['NoCoverage']
    c5_campaign.require(
        numerator == expected_num and denominator == expected_den,
        f'inconsistent score counts for {key}',
    )
    return {
        'target': entry['target'],
        'parts': entry['parts'],
        'status_counts': {s: counts[s] for s in c5_workflow.STATUSES},
        'numerator': numerator,
        'denominator': denominator,
        'no_mutants': entry['no_mutants'],
    }


def load_verified_baseline(client: object, repository: str, commit: str,
                           baseline_run_id: int, suite: str,
                           repo_root: Path = ROOT) -> tuple[dict, dict[str, dict]]:
    """Fetch and verify the baseline full C5 mutation run and its summary target populations."""
    c5_campaign.require(type(baseline_run_id) is int and baseline_run_id > 0, 'invalid baseline run id')
    run = github_get_json(client, f'/repos/{repository}/actions/runs/{baseline_run_id}')
    baseline_commit, baseline_attempt, _ = _validate_workflow_run(
        run, FULL_WORKFLOW_PATH, repository, baseline_run_id)
    c5_campaign.require(
        run.get('status') == 'completed' and run.get('conclusion') == 'success',
        'baseline run is not complete and successful',
    )
    c5_campaign.require(_is_ancestor(repo_root, baseline_commit, commit), 'baseline commit is not an ancestor')
    artifacts = _list_run_artifacts(client, repository, baseline_run_id, baseline_commit)
    summary_artifact_name = f'c5-summary-{baseline_run_id}-{baseline_attempt}'
    c5_campaign.require(summary_artifact_name in artifacts, f'missing baseline artifact {summary_artifact_name}')
    with tempfile.TemporaryDirectory(prefix='c5-baseline-fetch-') as temporary:
        summary_bytes = _read_member_from_artifact(
            client, repository, artifacts[summary_artifact_name], 'summary.json', Path(temporary))
    summary_sha256 = hashlib.sha256(summary_bytes).hexdigest()
    summary = c5_runtime.strict_json(summary_bytes)
    c5_campaign.require(isinstance(summary, dict), 'invalid baseline summary')
    c5_campaign.require(
        summary.get('commit') == baseline_commit
        and summary.get('run_id') == str(baseline_run_id)
        and summary.get('run_attempt') == str(baseline_attempt)
        and summary.get('suite') == suite
        and summary.get('measurement_complete') is True
        and summary.get('break_passed') is True,
        'baseline summary is incomplete, failed, or mismatched',
    )
    raw_targets = summary.get('targets')
    c5_campaign.require(isinstance(raw_targets, dict) and bool(raw_targets), 'baseline summary has no targets')
    validated_targets = {key: _validate_target_summary(key, value) for key, value in raw_targets.items()}
    baseline_info = {
        'run_id': baseline_run_id,
        'run_attempt': baseline_attempt,
        'commit': baseline_commit,
        'summary_sha256': summary_sha256,
    }
    return baseline_info, validated_targets


def verify_scoped_guards(baseline_commit: str, commit: str, selected_targets: list[str],
                         baseline_targets: dict[str, dict], repo_root: Path = ROOT) -> None:
    """Enforce fail-closed guards ensuring untouched targets cannot silently lose mutation coverage."""
    c5_campaign.require(_is_ancestor(repo_root, baseline_commit, commit), 'baseline commit is not an ancestor')
    base_tree = _git_tree_paths(repo_root, baseline_commit)
    head_tree = _git_tree_paths(repo_root, commit)
    for path, reason in EXACT_GUARD_PATHS:
        in_base = path in base_tree
        in_head = path in head_tree
        c5_campaign.require(in_base == in_head, reason)
        if in_base:
            c5_campaign.require(
                _git_blob(repo_root, baseline_commit, path) == _git_blob(repo_root, commit, path),
                reason,
            )
    base_build = {p for p in base_tree if _is_guarded_build_file(p)}
    head_build = {p for p in head_tree if _is_guarded_build_file(p)}
    c5_campaign.require(base_build == head_build, 'build, project, or lockfile added or removed; full run required')
    for path in sorted(base_build):
        c5_campaign.require(
            _git_blob(repo_root, baseline_commit, path) == _git_blob(repo_root, commit, path),
            f'shared build input {path} changed; full run required',
        )
    base_cfg = c5_runtime.strict_json(_git_blob(repo_root, baseline_commit, CONFIG_PATH))
    head_cfg = c5_runtime.strict_json(_git_blob(repo_root, commit, CONFIG_PATH))
    c5_campaign.require(
        isinstance(base_cfg, dict) and isinstance(head_cfg, dict)
        and isinstance(base_cfg.get('stryker-config'), dict)
        and isinstance(head_cfg.get('stryker-config'), dict),
        'invalid stryker config structure',
    )
    base_settings = {k: v for k, v in base_cfg['stryker-config'].items() if k != 'mutate'}
    head_settings = {k: v for k, v in head_cfg['stryker-config'].items() if k != 'mutate'}
    c5_campaign.require(
        base_settings == head_settings,
        'stryker-c5-config.json non-mutate setting changed; full run required',
    )
    base_runner = c5_runtime.execution_runner(_git_blob(repo_root, baseline_commit, RUNNER_PATH))
    head_runner = c5_runtime.execution_runner(_git_blob(repo_root, commit, RUNNER_PATH))
    c5_campaign.require(
        base_runner == head_runner,
        'c5_workflow.py executable code changed; full run required',
    )
    for key, base_entry in baseline_targets.items():
        c5_campaign.require(
            key in c5_workflow.TARGETS and c5_workflow.TARGETS[key][0] == base_entry['target'],
            'target removed or retargeted since baseline; full run required',
        )
    selected = set(selected_targets)
    for key, (rel_target, _) in c5_workflow.TARGETS.items():
        if key in selected:
            continue
        c5_campaign.require(key in baseline_targets, f'new target {key!r} must be included in selected targets')
        target_path = f'src/Parchwell.Verifier/{rel_target}'
        base_hash = hashlib.sha256(_git_blob(repo_root, baseline_commit, target_path)).hexdigest()
        head_hash = hashlib.sha256(_git_blob(repo_root, commit, target_path)).hexdigest()
        c5_campaign.require(
            base_hash == head_hash,
            f'unselected target {key!r} modified since baseline; include it or run full campaign',
        )


def select(repository: str, commit: str, suite: str, raw_targets: str,
           baseline_run_id: int, output_matrix: Path, output_baseline: Path,
           *, client: object | None = None, repo_root: Path = ROOT) -> dict:
    """Validate baseline and scoped eligibility, then emit the shard matrix and baseline context."""
    validate_repo_commit_suite(repository, commit, suite)
    head = _git_output(repo_root, 'rev-parse', 'HEAD').decode().strip()
    c5_campaign.require(head == commit, 'checked out source does not match commit')
    selected_targets = parse_targets(raw_targets)
    shards = selected_shards_for(selected_targets)
    active_client = make_transport() if client is None else client
    baseline_info, baseline_targets = load_verified_baseline(
        active_client, repository, commit, baseline_run_id, suite, repo_root=repo_root)
    verify_scoped_guards(
        baseline_info['commit'], commit, selected_targets, baseline_targets, repo_root=repo_root)
    selected_set = set(selected_targets)
    carried_forward = {
        key: value for key, value in baseline_targets.items() if key not in selected_set
    }
    matrix = {'include': [{'shard': shard, 'target': target} for shard, target in shards.items()]}
    context = {
        'schema': 1,
        'repository': repository,
        'commit': commit,
        'suite': suite,
        'selected_targets': selected_targets,
        'selected_shards': shards,
        'baseline': baseline_info,
        'carried_forward_targets': carried_forward,
    }
    output_matrix.parent.mkdir(parents=True, exist_ok=True)
    output_baseline.parent.mkdir(parents=True, exist_ok=True)
    c5_workflow.write_json(output_matrix, matrix)
    c5_workflow.write_json(output_baseline, context)
    return context


def _fetch_attempt_jobs(client: object, repository: str, run_id: int, attempt: int) -> dict:
    rows, total, page = [], None, 1
    while True:
        document = github_get_json(client, f'/repos/{repository}/actions/runs/{run_id}/attempts/{attempt}/jobs?per_page=100&page={page}')
        c5_campaign.require(
            isinstance(document, dict)
            and type(document.get('total_count')) is int
            and isinstance(document.get('jobs'), list),
            'malformed jobs response',
        )
        c5_campaign.require(total is None or total == document['total_count'], 'job count changed while paging')
        total = document['total_count']
        batch = document['jobs']
        rows.extend(batch)
        c5_campaign.require(len(rows) <= total, 'extra job pages')
        if len(rows) == total:
            return {'total_count': total, 'jobs': rows}
        c5_campaign.require(len(batch) == 100, 'missing job pages')
        page += 1


def _validate_scoped_jobs(document: dict, run_id: int, attempt: int, commit: str,
                          selected_shards: dict[str, str]) -> None:
    c5_campaign.require(
        isinstance(document, dict) and isinstance(document.get('jobs'), list)
        and type(document.get('total_count')) is int
        and document['total_count'] == len(document['jobs']),
        'missing job pages',
    )
    expected = c5_campaign.job_names(selected_shards)
    names, ids = set(), set()
    for job in document['jobs']:
        c5_campaign.require(isinstance(job, dict) and type(job.get('id')) is int and job['id'] not in ids,
                            'invalid or duplicate job id')
        ids.add(job['id'])
        c5_campaign.require(
            job.get('run_id') == run_id and job.get('run_attempt') == attempt and job.get('head_sha') == commit,
            'job identity mismatch',
        )
        name = job.get('name')
        c5_campaign.require(isinstance(name, str) and name not in names, 'duplicate job name')
        names.add(name)
        if name == 'aggregate':
            c5_campaign.require(job.get('status') == 'in_progress' and job.get('conclusion') is None,
                                'aggregate job is not running')
        else:
            c5_campaign.require(
                (name == 'select' or name in expected)
                and job.get('status') == 'completed'
                and job.get('conclusion') == 'success',
                f'unexpected or unsuccessful job {name!r}',
            )
    c5_campaign.require(names == set(expected) | {'select', 'aggregate'}, 'missing or foreign jobs')


def _job_origin(repository: str, run_id: int, attempt: int, attempts: dict[int, dict],
                own_jobs: dict, job_name_value: str, client: object,
                job_lists: dict[int, dict]) -> int:
    started = {k: c5_campaign.timestamp(doc.get('run_started_at')) for k, doc in attempts.items()}
    record = c5_campaign.find_job(own_jobs, job_name_value)
    c5_campaign.require(record is not None and record.get('conclusion') == 'success', 'unsuccessful job')
    begun = c5_campaign.timestamp(record.get('started_at'))
    origin = max(k for k in attempts if started[k] <= begun)
    if origin != attempt:
        if origin not in job_lists:
            job_lists[origin] = _fetch_attempt_jobs(client, repository, run_id, origin)
        other = c5_campaign.find_job(job_lists[origin], job_name_value)
        c5_campaign.require(
            other is not None and other.get('run_id') == run_id
            and other.get('run_attempt') == origin
            and other.get('conclusion') == 'success'
            and c5_campaign.timestamp(other.get('started_at')) == begun,
            'origin job mismatch',
        )
    return origin


def _locate_baseline_file(baseline_dir: Path, run_id: int, select_origin: int) -> Path | None:
    nested = baseline_dir / f'c5-scoped-baseline-{run_id}-{select_origin}' / 'baseline-context.json'
    if nested.exists():
        return nested
    direct = baseline_dir / 'baseline-context.json'
    if direct.exists():
        return direct
    for candidate in sorted(baseline_dir.glob(f'c5-scoped-baseline-{run_id}-*/baseline-context.json')):
        if candidate.is_file():
            return candidate
    return None


def _prepare_scoped_campaign(client: object, repository: str, commit: str,
                             run_id: int, attempt: int, selected_shards: dict[str, str],
                             baseline_dir: Path, input_dir: Path) -> tuple[dict, bytes, dict[str, tuple[str, str]], Path | None]:
    run = github_get_json(client, f'/repos/{repository}/actions/runs/{run_id}/attempts/{attempt}')
    _, _, created_at = _validate_workflow_run(
        run, SCOPED_WORKFLOW_PATH, repository, run_id, attempt=attempt, expected_commit=commit)
    reasons = []
    if run.get('status') != 'in_progress':
        reasons.append('scoped run is not in progress')
    own_jobs = None
    try:
        own_jobs = _fetch_attempt_jobs(client, repository, run_id, attempt)
        _validate_scoped_jobs(own_jobs, run_id, attempt, commit, selected_shards)
    except (OSError, ValueError, TypeError, KeyError, c5_recovered_artifacts.DownloadError) as error:
        reasons.append(f'scoped jobs: {error}')

    select_origin = attempt
    shard_origins = {shard: attempt for shard in selected_shards}
    first_created_at = created_at
    if attempt > c5_campaign.MAX_ATTEMPTS:
        reasons.append('too many run attempts')
    elif attempt > 1 and own_jobs is not None:
        attempts = {k: github_get_json(client, f'/repos/{repository}/actions/runs/{run_id}/attempts/{k}')
                    for k in range(1, attempt)}
        for k, doc in attempts.items():
            _validate_workflow_run(doc, SCOPED_WORKFLOW_PATH, repository, run_id, attempt=k, expected_commit=commit)
        attempts[attempt] = run
        first_created_at = attempts[1]['created_at']
        job_lists = {attempt: own_jobs}
        try:
            select_origin = _job_origin(repository, run_id, attempt, attempts, own_jobs, 'select', client, job_lists)
        except (ValueError, KeyError, TypeError, c5_recovered_artifacts.DownloadError):
            select_origin = attempt
        for shard, target in selected_shards.items():
            name = c5_campaign.job_name(shard, target)
            try:
                shard_origins[shard] = _job_origin(
                    repository, run_id, attempt, attempts, own_jobs, name, client, job_lists)
            except (ValueError, KeyError, TypeError, c5_recovered_artifacts.DownloadError):
                reasons.append(f'{shard}: unverified attempt origin')
                shard_origins[shard] = attempt

        recovered_shards = [shard for shard, origin in shard_origins.items() if origin != attempt]
        baseline_artifact_name = f'c5-scoped-baseline-{run_id}-{select_origin}'
        baseline_expected_path = baseline_dir / baseline_artifact_name / 'baseline-context.json'
        if recovered_shards or (select_origin != attempt and not baseline_expected_path.exists()):
            artifacts = _list_run_artifacts(client, repository, run_id, commit)
            if select_origin != attempt and not baseline_expected_path.exists() and baseline_artifact_name in artifacts:
                _extract_artifact(
                    client, repository, artifacts[baseline_artifact_name],
                    'baseline-context.json', baseline_dir / baseline_artifact_name,
                )
            for shard in recovered_shards:
                origin = shard_origins[shard]
                art_name = f'c5-mutation-{run_id}-{origin}-{shard}'
                dest = input_dir / art_name
                if dest.exists() or art_name not in artifacts:
                    continue
                _extract_artifact(client, repository, artifacts[art_name], 'receipt.json', dest)

    baseline_path = _locate_baseline_file(baseline_dir, run_id, select_origin)
    recovered = attempt > 1
    manifest = {
        'schema': 2 if recovered else 1,
        'scope': 'targets',
        'repository': repository,
        'commit': commit,
        'runs': {
            'coordinator': {
                'id': run_id,
                'attempt': attempt,
                'path': SCOPED_WORKFLOW_PATH,
                'created_at': created_at,
                **({'first_created_at': first_created_at} if recovered else {}),
            }
        },
        'shards': {
            shard: {
                'target': target,
                'run_id': str(run_id),
                'run_attempt': str(shard_origins[shard]),
            }
            for shard, target in selected_shards.items()
        },
        'incomplete_reasons': reasons,
    }
    manifest_bytes = (json.dumps(manifest, indent=2, sort_keys=True) + '\n').encode('utf-8')
    origins = {shard: (str(run_id), str(shard_origins[shard])) for shard in selected_shards}
    return manifest, manifest_bytes, origins, baseline_path


def _validate_baseline_context(context: object, repository: str, commit: str, suite: str) -> dict:
    c5_campaign.require(
        isinstance(context, dict)
        and set(context) == {'schema', 'repository', 'commit', 'suite', 'selected_targets',
                           'selected_shards', 'baseline', 'carried_forward_targets'}
        and context['schema'] == 1
        and context['repository'] == repository
        and context['commit'] == commit
        and context['suite'] == suite,
        'invalid baseline context metadata',
    )
    selected_targets = context['selected_targets']
    c5_campaign.require(
        isinstance(selected_targets, list) and bool(selected_targets)
        and all(isinstance(key, str) and key in c5_workflow.TARGETS for key in selected_targets)
        and len(selected_targets) == len(set(selected_targets)),
        'invalid selected targets in baseline context',
    )
    expected_shards = selected_shards_for(selected_targets)
    c5_campaign.require(context['selected_shards'] == expected_shards, 'selected shards mismatch in baseline context')
    baseline = context['baseline']
    c5_campaign.require(
        isinstance(baseline, dict)
        and set(baseline) == {'run_id', 'run_attempt', 'commit', 'summary_sha256'}
        and type(baseline['run_id']) is int and baseline['run_id'] > 0
        and type(baseline['run_attempt']) is int and baseline['run_attempt'] > 0
        and isinstance(baseline['commit'], str) and re.fullmatch(r'[0-9a-f]{40}', baseline['commit']) is not None
        and isinstance(baseline['summary_sha256'], str)
        and re.fullmatch(r'[0-9a-f]{64}', baseline['summary_sha256']) is not None,
        'invalid baseline reference in baseline context',
    )
    carried = context['carried_forward_targets']
    c5_campaign.require(isinstance(carried, dict), 'invalid carried_forward_targets')
    selected_set = set(selected_targets)
    c5_campaign.require(not (selected_set & set(carried)), 'selected target overlaps carried_forward_targets')
    validated_carried = {k: _validate_target_summary(k, v) for k, v in carried.items()}
    return {
        **context,
        'selected_targets': selected_targets,
        'selected_shards': expected_shards,
        'carried_forward_targets': validated_carried,
    }


def _evaluate_shard_evidence(selected_shards: dict[str, str], origins: dict[str, tuple[str, str]],
                             input_dir: Path, expected_commit: str, expected_tree: str | None,
                             suite: str, selected_targets: list[str]) -> dict:
    directories = {
        shard: input_dir / f'c5-mutation-{origin_id}-{origin_attempt}-{shard}'
        for shard, (origin_id, origin_attempt) in origins.items()
    }
    reasons: list[str] = []
    if input_dir.exists():
        extras = {p.name for p in input_dir.iterdir()
                  if p.is_dir() and p.name.startswith('c5-mutation-')} - {p.name for p in directories.values()}
        if extras:
            reasons.append('unexpected shard directories: ' + ', '.join(sorted(extras)))

    reference_sources = None
    reference_tree = None
    reference_projection_sources = None
    shards, targets, records, part_records, cohort_records = {}, {}, [], {}, {}

    for shard, directory in directories.items():
        target = selected_shards[shard]
        key, index, count = c5_workflow.PARTS[shard]
        origin_id, origin_attempt = origins[shard]
        try:
            receipt = json.loads((directory / 'receipt.json').read_text())
            config_path = directory / 'shard-config.json'
            report_bytes = (directory / c5_workflow.REPORT_PATH).read_bytes()
            report = json.loads(report_bytes)
            c5_workflow.require(isinstance(receipt, dict) and set(receipt) == c5_workflow.RECEIPT_FIELDS,
                                'malformed receipt')
            c5_workflow.require(
                receipt['environment_overrides'] == c5_workflow.suite_overrides(suite)
                and isinstance(receipt['argv'], list) and receipt['argv']
                and all(isinstance(arg, str) for arg in receipt['argv'])
                and isinstance(receipt['cwd'], str),
                'malformed invocation receipt',
            )
            c5_workflow.require(all(receipt.get(field) == value for field, value in {
                'shard': shard, 'target': target, 'commit': expected_commit,
                'run_id': origin_id, 'run_attempt': origin_attempt,
                'command_completed': True, 'termination_reason': None,
                'tracked_clean_before': True, 'tracked_clean_after': True,
            }.items()), 'receipt identity/completion mismatch')
            elapsed = receipt.get('elapsed_seconds')
            c5_workflow.require(type(elapsed) in (int, float) and elapsed >= 0, 'malformed elapsed time')
            c5_workflow.require(type(receipt.get('child_exit_code')) is int and receipt['child_exit_code'] in (0, 2),
                                'child execution error')
            sources = receipt.get('source_sha256_before')
            c5_workflow.require(
                isinstance(sources, dict) and sources
                and all(isinstance(path, str) and isinstance(digest, str) for path, digest in sources.items())
                and sources == receipt.get('source_sha256_after'),
                'source drift',
            )
            tree = receipt.get('tree')
            c5_workflow.require(isinstance(tree, str) and tree, 'missing source tree')
            c5_workflow.require(expected_tree is None or tree == expected_tree, 'campaign source tree mismatch')
            if reference_sources is not None:
                c5_workflow.require(sources == reference_sources and tree == reference_tree,
                                    'cross-shard source mismatch')
            reference_sources, reference_tree = sources, tree
            c5_workflow.require(
                c5_workflow.sha256(config_path) == receipt.get('config_sha256_before')
                == receipt.get('config_sha256_after'),
                'config hash mismatch',
            )
            report_hash = hashlib.sha256(report_bytes).hexdigest()
            c5_workflow.require(report_hash == receipt.get('report_sha256'), 'report hash mismatch')
            c5_workflow.require(c5_workflow.sha256(directory / 'command.log') == receipt.get('command_log_sha256'),
                                'command log hash mismatch')
            projection_path = directory / 'projection.json'
            c5_workflow.require(c5_workflow.sha256(projection_path) == receipt['projection_manifest_sha256'],
                                'projection manifest hash mismatch')
            projection_manifest = json.loads(projection_path.read_text())
            target_hash = projection.validate(projection_manifest, directory / 'projection-src', target, sources)
            full_sources = projection_manifest['original_sha256']
            c5_workflow.require(
                reference_projection_sources is None or full_sources == reference_projection_sources,
                'cross-shard projection input mismatch',
            )
            reference_projection_sources = full_sources
            source = (directory / 'projection-src' / (projection.VERIFIER + target)).read_bytes()
            c5_workflow.require(json.loads(config_path.read_text()) == c5_workflow.shard_config(shard, source),
                                'unexpected shard configuration')
            span = c5_workflow.shard_span(shard, source)
            rows = c5_workflow.report_records(report, target, source_sha256=target_hash, allow_empty=True)
            regions = c5_workflow.shard_static_regions(shard, source)
            c5_workflow.require(receipt['static_regions'] == [list(region) for region in regions],
                                'static region mismatch')
            c5_workflow.require(receipt['isolation_error'] is None, 'static isolation incomplete')
            if shard in c5_workflow.COHORTS:
                references = c5_workflow.COHORTS[shard][1]
                resolved = c5_workflow.resolve_cohort(rows, source, c5_workflow.COHORTS[shard][0])
                assigned = (resolved[references[0]], *sorted(
                    (resolved[reference] for reference in references[1:]), key=int))
                c5_workflow.require(assigned and isinstance(receipt['isolated'], list)
                                    and len(receipt['isolated']) == len(assigned),
                                    'isolated invocation list mismatch')
                c5_workflow.require([entry.get('mutant_id') if isinstance(entry, dict) else None
                                     for entry in receipt['isolated']] == list(assigned),
                                    'cohort IDs mismatch')
                first = assigned[0]
                c5_workflow.require(
                    receipt['report_sha256'] == receipt['isolated'][0].get('report_sha256')
                    and receipt['command_log_sha256'] == receipt['isolated'][0].get('command_log_sha256'),
                    'bootstrap evidence mismatch',
                )
                c5_workflow.require(all(receipt[field] == receipt['isolated'][0][field]
                                        for field in ('argv', 'child_exit_code', 'termination_reason',
                                                      'command_completed')),
                                    'bootstrap invocation mismatch')
                c5_workflow.require(sum(row['id'] == first for row in rows) == 1, 'bootstrap mutant missing')
                c5_workflow.require(all(row['status'] not in c5_workflow.TESTED for row in rows if row['id'] != first),
                                    'unexpected main work')
                bootstrap = next(row for row in rows if row['id'] == first)
                c5_workflow.require(bootstrap['status'] in c5_workflow.TESTED, 'bootstrap mutant was not tested')
                baseline_rows = [{**row, 'status': c5_workflow.FILTERED[0], 'statusReason': c5_workflow.FILTERED[1]}
                                 if row['id'] == first else row for row in rows]
                full_plan = c5_workflow.isolation_plan(baseline_rows, source, regions)
                by_id = {item['mutant_id']: item for item in full_plan}
                c5_workflow.require(all(identifier in by_id for identifier in assigned),
                                    'cohort ID outside isolation plan')
                plan = [by_id[identifier] for identifier in assigned]
                c5_workflow.require(plan[0] == c5_workflow.cohort_bootstrap(c5_workflow.COHORTS[shard][0], references[0], first),
                                    'bootstrap geometry mismatch')
                outcomes = baseline_rows
                for index_in_cohort, (item, entry) in enumerate(zip(plan, receipt['isolated'], strict=True)):
                    c5_workflow.require(index_in_cohort == 0 or 'directory_id' not in entry,
                                        'invalid bootstrap directory')
                    c5_workflow.require(
                        index_in_cohort != 0
                        or (entry.get('directory_id') == 'bootstrap-' + references[0]
                            if 'directory_id' in entry else item['mutant_id'] == references[0]),
                        'invalid bootstrap directory',
                    )
                    outcomes = c5_workflow.isolated_rows(
                        directory, target, target_hash, item, entry, outcomes, cohort=True, shard=shard)
                    outcome = next(row for row in outcomes if row['id'] == item['mutant_id'])
                    c5_workflow.require(outcome['status'] in c5_workflow.TESTED, 'cohort mutant was not tested')
                cohort_records[shard] = (baseline_rows, full_plan, outcomes, assigned)
            else:
                for row in rows:
                    c5_workflow.require(
                        not (row.get('static') is True and row['status'] in c5_workflow.TESTED),
                        f"static mutant {row['id']} tested outside isolation",
                    )
                plan = c5_workflow.isolation_plan(rows, source, regions)
                c5_workflow.require(isinstance(receipt['isolated'], list) and len(receipt['isolated']) == len(plan),
                                    'isolated invocation list mismatch')
                for item, entry in zip(plan, receipt['isolated']):
                    rows = c5_workflow.isolated_rows(directory, target, target_hash, item, entry, rows)
                part_records[shard] = rows
            shards[shard] = {
                'target': target, 'part': index, 'parts': count,
                'span': None if span is None else list(span),
                'elapsed_seconds': elapsed,
                'child_exit_code': receipt['child_exit_code'],
                'report_sha256': report_hash,
                'isolated_mutants': [item['mutant_id'] for item in plan],
            }
        except (OSError, ValueError, TypeError, KeyError) as error:
            reasons.append(f'{shard}: {error}')

    selected_owners = {c5_workflow.COHORTS[s][0] for s in selected_shards if s in c5_workflow.COHORTS}
    for logical in dict.fromkeys(owner for owner, _ in c5_workflow.COHORTS.values()):
        if logical not in selected_owners:
            continue
        physical = [name for name, (owner, _) in c5_workflow.COHORTS.items() if owner == logical]
        try:
            c5_workflow.require(
                len(physical) in (2, 3) and all(name in cohort_records for name in physical),
                'physical cohorts incomplete',
            )
            first_baseline, first_plan, _, _ = cohort_records[physical[0]]

            def native_identity(cohort_rows):
                return {row['id']: tuple(row.get(field) for field in
                        (*c5_workflow.IDENTITY, 'static', 'status', 'statusReason', 'file')) for row in cohort_rows}

            native = native_identity(first_baseline)
            c5_workflow.require(
                all(native_identity(cohort_records[name][0]) == native
                    and cohort_records[name][1] == first_plan for name in physical[1:]),
                'cohort native geometry mismatch',
            )
            identifiers = [identifier for name in physical for identifier in cohort_records[name][3]]
            c5_workflow.require(
                len(identifiers) == len(set(identifiers))
                and set(identifiers) == {item['mutant_id'] for item in first_plan},
                'cohort ID coverage mismatch',
            )
            outcomes = {row['id']: row for name in physical for row in cohort_records[name][2]
                        if row['id'] in cohort_records[name][3]}
            part_records[logical] = [outcomes.get(row['id'], row) for row in first_baseline]
            shards[logical] = dict(shards[physical[0]])
            shards[logical]['isolated_mutants'] = identifiers
        except (ValueError, KeyError, TypeError) as error:
            reasons.append(f'{logical}: {error}')

    for key in selected_targets:
        target, count = c5_workflow.TARGETS[key]
        members = list(dict.fromkeys(
            c5_workflow.COHORTS[shard][0] if shard in c5_workflow.COHORTS else shard
            for shard, (owner, _, _) in c5_workflow.PARTS.items() if owner == key
        ))
        if any(shard not in part_records for shard in members):
            if count > 1:
                reasons.append(f'{key}: target incomplete because a span shard is incomplete')
            continue
        try:
            owned, reconciled = c5_workflow.reconcile([part_records[shard] for shard in members])
            target_counts, target_numerator, target_denominator = c5_workflow.populations(reconciled)
            c5_workflow.require(not reconciled or target_denominator > 0, 'assigned target has no score population')
        except ValueError as error:
            reasons.append(f'{key}: {error}')
            continue
        for shard, rows in zip(members, owned, strict=True):
            part_counts, part_numerator, part_denominator = c5_workflow.populations(rows)
            shards[shard].update({
                'status_counts': part_counts, 'numerator': part_numerator, 'denominator': part_denominator,
            })
        targets[key] = {
            'target': target, 'parts': len(members), 'status_counts': target_counts,
            'numerator': target_numerator, 'denominator': target_denominator,
            'no_mutants': not reconciled, 'measurement': 'fresh',
        }
        records.extend(reconciled)

    rebalance = []
    for shard, directory in directories.items():
        _, part, parts = c5_workflow.PARTS[shard]
        target = selected_shards[shard]
        try:
            elapsed = json.loads((directory / 'receipt.json').read_text())['elapsed_seconds']
        except (OSError, ValueError, TypeError, KeyError):
            continue
        if type(elapsed) in (int, float) and elapsed > c5_workflow.REBALANCE_SECONDS:
            if shard in shards:
                span, verified = shards[shard]['span'], True
            else:
                span, verified = c5_workflow.retained_span(directory, target), False
            rebalance.append({
                'shard': shard, 'target': target, 'part': part, 'parts': parts,
                'span': span, 'span_verified': verified, 'elapsed_seconds': elapsed,
            })

    return {
        'reasons': reasons,
        'shards': shards,
        'fresh_targets': targets,
        'fresh_records': records,
        'reference_tree': reference_tree,
        'rebalance': rebalance,
    }


def _combine_populations(fresh_targets: dict[str, dict], carried_forward: dict[str, dict]) -> tuple[dict[str, dict], dict[str, int], int, int]:
    combined_targets: dict[str, dict] = {}
    for key in c5_workflow.TARGETS:
        if key in fresh_targets:
            combined_targets[key] = dict(fresh_targets[key])
        elif key in carried_forward:
            combined_targets[key] = {**carried_forward[key], 'measurement': 'carried_forward'}
    counts = {status: sum(entry['status_counts'][status] for entry in combined_targets.values())
              for status in c5_workflow.STATUSES}
    numerator = sum(entry['numerator'] for entry in combined_targets.values())
    denominator = sum(entry['denominator'] for entry in combined_targets.values())
    return combined_targets, counts, numerator, denominator


def _write_summary_markdown(path: Path, summary: dict) -> None:
    complete = summary['measurement_complete']
    passed = summary['break_passed']
    if complete:
        text = (
            f"Complete target-scoped C5 measurement {'passes' if passed else 'does not pass'} break 60.\n\n"
            f"Combined score (with carried-forward baseline targets): {summary['numerator']}/{summary['denominator']} "
            f"({summary['score_percent']:.2f}%).\n"
        )
    else:
        text = 'Incomplete target-scoped C5 measurement; no passing score is available.\n\n' + '\n'.join(
            '- ' + reason for reason in summary['incomplete_reasons']) + '\n'
    baseline = summary['baseline']
    text += (
        f"\nCommit: `{summary['commit']}`. Tree: `{summary['tree']}`. "
        f"Run: `{summary['run_id']}`, attempt `{summary['run_attempt']}`.\n"
        f"Baseline full run: `{baseline.get('run_id', 'unknown')}` "
        f"(attempt `{baseline.get('run_attempt', 'unknown')}`, commit `{baseline.get('commit', 'unknown')}`).\n"
        f"Fresh targets: {', '.join(summary['selected_targets'])}.\n\n"
        '| Population | Mode | ' + ' | '.join(c5_workflow.STATUSES)
        + ' | Numerator | Denominator |\n'
        + '| --- | --- |' + ' ---: |' * (len(c5_workflow.STATUSES) + 2) + '\n'
    )
    for label, population in summary['targets'].items():
        text += (
            f"| {label} | {population['measurement']} | "
            + ' | '.join(str(population['status_counts'][status]) for status in c5_workflow.STATUSES)
            + f" | {population['numerator']} | {population['denominator']} |\n"
        )
    text += (
        '| Combined | combined | '
        + ' | '.join(str(summary['status_counts'][status]) for status in c5_workflow.STATUSES)
        + f" | {summary['numerator']} | {summary['denominator']} |\n"
    )
    with path.open('x', encoding='utf-8') as stream:
        stream.write(text)


def _write_outputs(output_dir: Path, summary: dict, fresh_records: list[dict]) -> None:
    c5_workflow.write_json(output_dir / 'summary.json', summary)
    _write_summary_markdown(output_dir / 'summary.md', summary)
    survivors = sorted(
        (row for row in fresh_records if row['status'] in ('Survived', 'NoCoverage')),
        key=lambda row: (row['file'], row['location']['start']['line'],
                         row['location']['start']['column'],
                         row['location']['end']['line'],
                         row['location']['end']['column'], row['id']),
    )
    c5_workflow.write_json(output_dir / 'survivors.json', {
        'survivors': survivors,
        'disposition_sample': survivors[:50],
        'unreviewed_beyond_cap': max(0, len(survivors) - 50),
    })


def aggregate(repository: str, commit: str, run_id: str, run_attempt: str, suite: str,
              raw_targets: str, baseline_run_id: int, input_dir: Path, baseline_dir: Path,
              output_dir: Path, *, client: object | None = None, repo_root: Path = ROOT,
              baseline_context_path: Path | None = None) -> int:
    """Validate scoped shard evidence, combine with verified baseline carry-forward, and score break 60."""
    validate_repo_commit_suite(repository, commit, suite)
    c5_campaign.require(re.fullmatch(r'[1-9][0-9]*', str(run_id)) is not None, 'invalid run_id')
    c5_campaign.require(re.fullmatch(r'[1-9][0-9]*', str(run_attempt)) is not None, 'invalid run_attempt')
    output_dir.mkdir(parents=True, exist_ok=False)
    selected_targets = parse_targets(raw_targets)
    selected_shards = selected_shards_for(selected_targets)
    reasons: list[str] = []

    head = _git_output(repo_root, 'rev-parse', 'HEAD').decode().strip()
    c5_campaign.require(head == commit, 'aggregate checkout does not match commit')
    expected_tree = _git_output(repo_root, 'rev-parse', 'HEAD^{tree}').decode().strip()

    origins = {shard: (str(run_id), str(run_attempt)) for shard in selected_shards}
    campaign_hash = None
    active_client = make_transport() if (client is None and baseline_context_path is None) else client
    resolved_baseline_path = baseline_context_path

    if active_client is not None:
        try:
            manifest, manifest_bytes, origins, prepared_baseline_path = _prepare_scoped_campaign(
                active_client, repository, commit, int(run_id), int(run_attempt),
                selected_shards, baseline_dir, input_dir,
            )
            if resolved_baseline_path is None:
                resolved_baseline_path = prepared_baseline_path
            with (output_dir / 'campaign.json').open('xb') as stream:
                stream.write(manifest_bytes)
            campaign_hash = hashlib.sha256(manifest_bytes).hexdigest()
            reasons.extend(manifest['incomplete_reasons'])
        except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError,
                c5_recovered_artifacts.DownloadError) as error:
            reasons.append(f'invalid scoped campaign: {error}')

    if resolved_baseline_path is None or not resolved_baseline_path.exists():
        reasons.append('missing baseline context file')
        baseline_info = {'run_id': baseline_run_id}
        carried_forward: dict[str, dict] = {}
        context = None
    else:
        context = _validate_baseline_context(
            c5_runtime.strict_json(resolved_baseline_path.read_bytes()),
            repository, commit, suite,
        )
        c5_campaign.require(context['selected_targets'] == selected_targets, 'selected targets mismatch')
        c5_campaign.require(context['baseline']['run_id'] == baseline_run_id, 'baseline run id mismatch')
        baseline_info = context['baseline']
        carried_forward = context['carried_forward_targets']
        if active_client is not None:
            live_baseline_info, baseline_targets = load_verified_baseline(
                active_client, repository, commit, baseline_run_id, suite, repo_root=repo_root)
            c5_campaign.require(
                live_baseline_info == baseline_info,
                'baseline metadata mismatch against verified baseline',
            )
            baseline_info = live_baseline_info
            expected_carried = {k: v for k, v in baseline_targets.items() if k not in set(selected_targets)}
            c5_campaign.require(
                carried_forward == expected_carried,
                'carried-forward targets mismatch against verified baseline',
            )
            carried_forward = expected_carried
        else:
            baseline_targets = dict(carried_forward)
            for key in selected_targets:
                if key not in baseline_targets:
                    baseline_targets[key] = {
                        'target': c5_workflow.TARGETS[key][0],
                        'parts': c5_workflow.TARGETS[key][1],
                        'status_counts': {s: 0 for s in c5_workflow.STATUSES},
                        'numerator': 0,
                        'denominator': 0,
                        'no_mutants': True,
                    }
        verify_scoped_guards(
            baseline_info['commit'], commit, selected_targets, baseline_targets, repo_root=repo_root)

    evaluation = _evaluate_shard_evidence(
        selected_shards, origins, input_dir, commit, expected_tree, suite, selected_targets)
    reasons.extend(evaluation['reasons'])

    combined_targets, counts, numerator, denominator = _combine_populations(
        evaluation['fresh_targets'], carried_forward)
    if context is not None:
        if denominator == 0:
            reasons.append('combined score population is empty')
        missing_targets = [k for k in selected_targets if k not in evaluation['fresh_targets']]
        if missing_targets and not reasons:
            reasons.append('missing selected targets: ' + ', '.join(missing_targets))

    complete = not reasons
    passed = 100 * numerator >= 60 * denominator if complete else None
    summary = {
        'scope': 'targets',
        'commit': commit,
        'tree': evaluation['reference_tree'] or expected_tree,
        'run_id': str(run_id),
        'run_attempt': str(run_attempt),
        'suite': suite,
        'selected_targets': selected_targets,
        'carried_forward_targets': sorted(carried_forward),
        'baseline': baseline_info,
        'measurement_complete': complete,
        'incomplete_reasons': reasons,
        'shards': evaluation['shards'],
        'targets': combined_targets,
        'status_counts': counts,
        'numerator': numerator,
        'denominator': denominator,
        'score_percent': 100 * numerator / denominator if complete else None,
        'break_passed': passed,
        'rebalance_threshold_seconds': c5_workflow.REBALANCE_SECONDS,
        'rebalance_needed': evaluation['rebalance'],
    }
    if campaign_hash is not None:
        summary['campaign_manifest_sha256'] = campaign_hash

    _write_outputs(output_dir, summary, evaluation['fresh_records'])
    return 0 if complete and passed else 1


def main() -> int:
    """CLI entry point for target-scoped C5 mutation selection and aggregation."""
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest='command', required=True)

    sel = subparsers.add_parser('select')
    sel.add_argument('--repository', required=True)
    sel.add_argument('--commit', required=True)
    sel.add_argument('--suite', required=True, choices=tuple(c5_workflow.SUITES))
    sel.add_argument('--targets', required=True)
    sel.add_argument('--baseline-run-id', required=True, type=int)
    sel.add_argument('--output-matrix', required=True, type=Path)
    sel.add_argument('--output-baseline', required=True, type=Path)

    agg = subparsers.add_parser('aggregate')
    agg.add_argument('--repository', required=True)
    agg.add_argument('--commit', required=True)
    agg.add_argument('--run-id', required=True)
    agg.add_argument('--run-attempt', required=True)
    agg.add_argument('--suite', required=True, choices=tuple(c5_workflow.SUITES))
    agg.add_argument('--targets', required=True)
    agg.add_argument('--baseline-run-id', required=True, type=int)
    agg.add_argument('--input-dir', required=True, type=Path)
    agg.add_argument('--baseline-dir', required=True, type=Path)
    agg.add_argument('--output-dir', required=True, type=Path)

    args = parser.parse_args()
    try:
        if args.command == 'select':
            select(args.repository, args.commit, args.suite, args.targets,
                   args.baseline_run_id, args.output_matrix, args.output_baseline)
            return 0
        return aggregate(args.repository, args.commit, args.run_id, args.run_attempt,
                         args.suite, args.targets, args.baseline_run_id,
                         args.input_dir, args.baseline_dir, args.output_dir)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError,
            c5_recovered_artifacts.DownloadError) as error:
        parser.exit(1, f'C5 scoped validation failed: {error}\n')


if __name__ == '__main__':
    raise SystemExit(main())
