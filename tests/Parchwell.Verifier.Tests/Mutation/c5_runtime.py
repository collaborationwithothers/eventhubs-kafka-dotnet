#!/usr/bin/env python3
"""Offline C5 runtime qualification and bounded diagnostic tools."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import c5_workflow as workflow

ROOT = Path(__file__).resolve().parents[3]

def geometry(report, target, source, expected_sha256, config, expected_config_sha256):
    """Read a source-bound native inventory; diagnostic evidence, never acceptance."""
    if hashlib.sha256(source).hexdigest() != expected_sha256:
        raise ValueError('target source mismatch')
    if hashlib.sha256(config).hexdigest() != expected_config_sha256:
        raise ValueError('configuration mismatch')
    rows = workflow.report_records(report, target, source_sha256=expected_sha256)
    text = workflow.target_text(source)
    starts = workflow.line_starts(text)
    length = workflow.utf16_length(text)
    result = []
    for row in rows:
        span = workflow.node_span(row, starts, length)
        result.append({'id': row['id'], 'mutatorName': row['mutatorName'],
                       'replacement': row['replacement'], 'span': span,
                       'status': row['status'],
                       'filter_ignored': (row['status'], row.get('statusReason')) == workflow.FILTERED,
                       'measured_execution': row['status'] in workflow.TESTED})
    return result


def estimate_work(observed_seconds, untested_count, setup_seconds, parallelism, isolated_seconds):
    """Conservatively weight unmeasured identities at the largest comparable duration."""
    import math
    def finite(value):
        return type(value) in (int, float) and math.isfinite(value) and value >= 0
    if (not isinstance(observed_seconds, list) or any(not finite(v) for v in observed_seconds)
            or type(untested_count) is not int or untested_count < 0
            or type(parallelism) is not int or parallelism < 1
            or not finite(setup_seconds) or not finite(isolated_seconds)):
        raise ValueError('invalid estimate input')
    if untested_count and not observed_seconds:
        raise ValueError('missing comparable measurements')
    work = sum(observed_seconds) + untested_count * max(observed_seconds, default=0)
    return {'main_work_seconds': work, 'estimated_seconds': math.ceil(setup_seconds + work / parallelism + isolated_seconds)}

"""Bounded, single-run mutation-only suite profiler (merge into c5_runtime.py)."""
import copy
import json
import math
import os
from pathlib import Path
import platform
import shutil
import signal
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET


def profile_cases(xml_path):
    """Read a complete xUnit report; never infer elapsed wall time from its durations."""
    root = ET.parse(xml_path).getroot()
    if root.tag != 'assemblies':
        raise ValueError('unsupported xUnit report')
    cases = []
    for item in root.iter('test'):
        name, result = item.get('name'), item.get('result')
        try:
            seconds = float(item.attrib['time'])
        except (KeyError, ValueError) as exc:
            raise ValueError('invalid test duration') from exc
        if not name or result not in ('Pass', 'Fail', 'Skip') or not math.isfinite(seconds) or seconds < 0:
            raise ValueError('invalid test case')
        cases.append({'name': name, 'result': result, 'seconds': seconds})
    if not cases:
        raise ValueError('empty xUnit report')
    return cases


def profile_launch(command, root, logfile, timeout):
    """Run one process group, including build, and terminate it on timeout/interruption."""
    process = None
    previous = signal.getsignal(signal.SIGTERM)
    def interrupted(_signum, _frame):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, interrupted)
    try:
        with logfile.open('xb') as log:
            process = subprocess.Popen(command, cwd=root, stdout=log, stderr=subprocess.STDOUT,
                                       env={**os.environ, **workflow.OVERRIDES},
                                       start_new_session=True)
            try:
                return process.wait(timeout=timeout), None
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
                return process.returncode, 'timeout'
    except KeyboardInterrupt:
        if process is not None and process.poll() is None:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()
        return None if process is None else process.returncode, 'interrupted'
    except OSError:
        if process is not None and process.poll() is None:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()
        return None, 'launch_failed'
    finally:
        signal.signal(signal.SIGTERM, previous)


def profile(output_dir, timeout, root, launcher=profile_launch, clock=time.monotonic):
    """Run once, preserve diagnostic evidence outside the checkout, return exit status."""
    root = Path(root).resolve()
    output = Path(output_dir).resolve()
    if output == root or root in output.parents:
        raise ValueError('output directory must be outside the repository')
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not math.isfinite(timeout) or not 0 < timeout <= 600:
        raise ValueError('timeout must be positive and at most 600 seconds')
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        raise ValueError('output directory must be empty')
    output.mkdir(parents=True, exist_ok=True)
    command = ['dotnet', 'test', '--project', 'tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj',
               '--configuration', 'Release', '--framework', 'net10.0', '-p:RestoreLockedMode=true',
               '-p:ParchwellVerifierMutationOnly=true', '--minimum-expected-tests', '1',
               '--results-directory', str(output), '--', '--report-xunit-xml',
               '--report-xunit-xml-filename', 'results.xml']
    def git(*args):
        return subprocess.check_output(['git', *args], cwd=root, text=True).strip()
    facts = {'command': command, 'environment_overrides': dict(workflow.OVERRIDES),
             'source_commit': git('rev-parse', 'HEAD'),
             'source_status': git('status', '--porcelain'),
             'sdk_config': json.loads((root / 'global.json').read_text(encoding='utf-8')),
             'machine': {'platform': platform.platform(), 'machine': platform.machine(),
                         'processor': platform.processor(), 'logical_cpus': os.cpu_count()},
             'timeout_seconds': timeout}
    (output / 'command.json').write_text(json.dumps(facts, indent=2) + '\n', encoding='utf-8')
    start = clock()
    exit_code, termination = launcher(command, root, output / 'command.log', timeout)
    elapsed = clock() - start
    summary = {'status': 'incomplete', 'termination': termination, 'exit_code': exit_code,
               'wall_seconds': elapsed}
    try:
        cases = profile_cases(output / 'results.xml')
        summary.update({'cases': cases, 'test_duration_seconds': sum(c['seconds'] for c in cases),
                        'failures': sum(c['result'] == 'Fail' for c in cases),
                        'skips': sum(c['result'] == 'Skip' for c in cases)})
        if exit_code == 0 and termination is None and not summary['failures'] and not summary['skips']:
            summary['status'] = 'complete'
        elif termination is None:
            summary['termination'] = 'failed_or_skipped_tests'
    except (OSError, ValueError, ET.ParseError):
        if termination is None:
            summary['termination'] = 'missing_or_invalid_report' if exit_code == 0 else 'test_failed'
    (output / 'profile.json').write_text(json.dumps(summary, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    return 0 if summary['status'] == 'complete' else 1

"""Offline analysis of one saved GitHub Actions workflow attempt."""
import datetime
import json
import re
import subprocess
from pathlib import Path


def _timestamp(value):
    if not isinstance(value, str):
        raise ValueError('missing timestamp')
    parsed = datetime.datetime.fromisoformat(value.replace('Z', '+00:00'))
    if parsed.tzinfo is None:
        raise ValueError('timestamp lacks timezone')
    return parsed


def expected_layout_at_head(head, repository):
    """Read a historical single-run matrix from the measured revision."""
    if not isinstance(head, str) or not re.fullmatch(r'[0-9a-f]{40}', head):
        raise ValueError('invalid head SHA')
    try:
        companion = subprocess.check_output(
            ['git', 'ls-tree', '--name-only', head, '--', COMPANION_WORKFLOW, COMPANION2_WORKFLOW],
            cwd=repository, text=True, stderr=subprocess.DEVNULL)
        if companion:
            raise ValueError('use c5_campaign.py terminal for coordinated C5 runs')
        text = subprocess.check_output(
            ['git', 'show', f'{head}:{WORKFLOW}'],
            cwd=repository, text=True, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.CalledProcessError) as error:
        raise ValueError('measured workflow unavailable') from error
    marker = '      matrix:\n        include:\n'
    if text.count(marker) != 1:
        raise ValueError('unsupported matrix')
    block = text.split(marker, 1)[1].split('    env:', 1)[0]
    pairs = re.findall(r'^          - shard: ([a-z0-9-]+)\n            target: ([^\n]+)$', block, re.MULTILINE)
    if not pairs or len(pairs) != len(set(key for key, _ in pairs)):
        raise ValueError('invalid matrix entries')
    remainder = re.sub(r'^          - shard: ([a-z0-9-]+)\n            target: ([^\n]+)\n?', '', block, flags=re.MULTILINE)
    if remainder.strip():
        raise ValueError('unsupported matrix contents')
    return dict(pairs)


def performance_report(run, jobs_document, expected_shards):
    """Return diagnostics; expected_shards maps shard IDs to targets at the run SHA."""
    report = {'run_id': run.get('id'), 'run_attempt': run.get('run_attempt'),
              'head_sha': run.get('head_sha'), 'budget_seconds': 3000,
              'workflow_elapsed_seconds': None, 'mutation_job_seconds': None,
              'peak_mutation_jobs': None, 'queue_seconds': {},
              'status': 'incomplete', 'reasons': []}
    reasons = report['reasons']
    try:
        run_id, attempt, head = run['id'], run['run_attempt'], run['head_sha']
        if type(run_id) is not int or type(attempt) is not int or attempt < 1 or not isinstance(head, str) or not head:
            raise ValueError('invalid run identity')
        start, end = _timestamp(run['created_at']), _timestamp(run['updated_at'])
        if end < start:
            raise ValueError('run ends before creation')
        report['workflow_elapsed_seconds'] = (end - start).total_seconds()
        if run.get('status') != 'completed' or run.get('conclusion') != 'success':
            reasons.append('run_not_successful')
        jobs = jobs_document['jobs']
        if not isinstance(jobs, list) or not jobs or not isinstance(expected_shards, dict) or not expected_shards:
            raise ValueError('missing jobs or expected layout')
        if 'total_count' in jobs_document and jobs_document['total_count'] != len(jobs):
            reasons.append('missing_job_pages')
        full_names = [f'mutation ({shard}, {target})' for shard, target in expected_shards.items()]
        expected = {name if len(name) <= 100 else name[:97] + '...' for name in full_names}
        if len(expected) != len(full_names):
            raise ValueError('ambiguous truncated job names')
        seen = set()
        ids = set()
        events = []
        intervals = []
        aggregate_seen = False
        for job in jobs:
            if not isinstance(job, dict):
                raise ValueError('invalid job')
            if job.get('run_id') != run_id or job.get('run_attempt') != attempt or job.get('head_sha') != head:
                reasons.append('mixed_attempt_or_commit')
            identifier = job.get('id')
            if type(identifier) is not int or identifier in ids:
                reasons.append('missing_or_duplicate_job_id')
            ids.add(identifier)
            name = job.get('name')
            if name == 'aggregate':
                if aggregate_seen:
                    reasons.append('duplicate_aggregate')
                aggregate_seen = True
            if job.get('status') != 'completed' or job.get('conclusion') != 'success':
                reasons.append('job_not_successful')
            try:
                created, job_start, job_end = (_timestamp(job[k]) for k in ('created_at', 'started_at', 'completed_at'))
                if not start <= created <= job_start <= job_end:
                    raise ValueError('invalid job timestamps')
                if job_end > end:
                    reasons.append('job_after_run_completion')
            except (KeyError, ValueError, TypeError):
                reasons.append('invalid_job_timestamps')
                continue
            if isinstance(name, str) and name.startswith('mutation ('):
                if name not in expected or name in seen:
                    reasons.append('unexpected_or_duplicate_mutation_job')
                seen.add(name)
                intervals.append((job_end - job_start).total_seconds())
                report['queue_seconds'][name] = (job_start - created).total_seconds()
                events.extend(((job_start, 1), (job_end, -1)))
        if seen != expected or not aggregate_seen:
            reasons.append('missing_jobs')
        report['mutation_job_seconds'] = sum(intervals)
        # End events sort before start events at the same time, so touching jobs do not overlap.
        active = peak = 0
        for _, delta in sorted(events):
            active += delta
            peak = max(peak, active)
        report['peak_mutation_jobs'] = peak
        if not reasons:
            report['status'] = 'met' if report['workflow_elapsed_seconds'] <= 3000 else 'missed'
    except (KeyError, ValueError, TypeError, OverflowError):
        reasons.append('invalid_input')
    report['reasons'] = sorted(set(reasons))
    return report


def write_performance(run_file, jobs_file, output_dir, expected_shards):
    """Write a report without contacting GitHub; return the CLI exit status."""
    try:
        run = json.loads(Path(run_file).read_text())
        jobs = json.loads(Path(jobs_file).read_text())
        if not isinstance(run, dict) or not isinstance(jobs, dict):
            raise ValueError('expected JSON objects')
        result = performance_report(run, jobs, expected_shards)
    except (OSError, ValueError, json.JSONDecodeError):
        result = {'run_id': None, 'run_attempt': None, 'head_sha': None, 'budget_seconds': 3000,
                  'workflow_elapsed_seconds': None, 'mutation_job_seconds': None,
                  'peak_mutation_jobs': None, 'queue_seconds': {}, 'status': 'incomplete',
                  'reasons': ['invalid_input']}
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    (destination / 'performance.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    return 0 if result['status'] == 'met' else 1


"""Offline runtime qualification checks for the verifier mutation layout."""

import ast
from types import ModuleType
from typing import NamedTuple
from urllib.parse import urlsplit
import functools
import hashlib
import inspect
import json
import math
from pathlib import Path, PurePosixPath
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET

import c5_workflow as workflow

REPO = ROOT
WORKFLOW = '.github/workflows/verifier-c5-mutation.yml'
COMPANION_WORKFLOW = '.github/workflows/verifier-c5-mutation-companion.yml'
CAMPAIGN_LIMITS = {WORKFLOW: 178, COMPANION_WORKFLOW: 247}
# Issue 875: the second companion workflow holds the shards that no longer fit the first companion's matrix. It is
# absent until a scenario adds shard names beyond that matrix; CAMPAIGN_LIMITS keeps two keys because the checks that
# compare it at pinned commits compare a two-key dict. GitHub: "A matrix will generate a maximum of 256 jobs per workflow run."
COMPANION2_WORKFLOW = '.github/workflows/verifier-c5-mutation-companion2.yml'
COMPANION2_LIMIT = 256
RUNTIME = 'tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py'
RUNNER = 'tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py'
CAMPAIGN_VALIDATOR = 'tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py'
TEST_PROJECT = 'tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj'
HEX = re.compile(r'^[0-9a-f]{64}$')
PROJECTION = 'tests/Parchwell.Verifier.Tests/Mutation/c5_projection.py'
PROJECTION_TIMING_PAIR = ('b1c9a96740111676caa0b9e95db90b4ff93f07ff2317710233558412a88ac1bc',
                          '3771b676b8d5856eb34705dcaa3e9c34ffd8184dd514179a1bf85ee7535fb16f')
RUNNER_TIMING_PAIR = ('dcf4ac956fe262a3178d0673071811fef63bf1a357ae42df7ea14629a0af4625',
                      'c147bb8000ef1273609052660e80b20c8da8bf33a77a0df65a94d32a5f7a1c40')
# Shard jobs never run c5_campaign.py: only the coordinator's aggregate job does, so its bytes cannot change
# a shard's elapsed time. input_maps records CAMPAIGN_VALIDATOR_BASE, its measured hash, for either reviewed hash
# pinned below (CAMPAIGN_VALIDATOR_PIN or CAMPAIGN_VALIDATOR_COMPANION2_PIN), while the executable runner is as reviewed and neither companion workflow nor the
# coordinator's jobs before its aggregate job mention the validator. Any other tree records the actual hash. Issue 494, plan items/494/plan-c5-failure-causes.md requirement 15.
# Issue 602 adds the full-suite mode to the runner and both workflows. Default-mode execution is byte-identical
# to the base commit (test_fast_shard_command_matches_base), and full-suite mode builds the same tests on the same
# layout until Component/MutationExcluded holds a file, so the earlier timing evidence bounds both. These exact
# (base, head) hash pairs, as input_maps records them, are the only accepted changes of the three files.
SUITE_RUNNER_PAIR = ('5e123dc8552d72e9e424f292ebcc5b4b695ff39fed026470f2879d8b5a234552',
                     '41969e2a3209480d5bdd4dbc2643750417843abd523d07adef323abaa0b9bbe8')
SUITE_WORKFLOW_PAIR = ('cda07e2545340ade8d658ccfcce1ae65a472c97690c35186ab5f804712a46569',
                       '3a6f1076e67cc361eee9e393ec25300416c8ed8325fa82992397d5fd7d5d4bfb')
SUITE_COMPANION_PAIR = ('1fade2b54ce8b20ed963ba5ebc5ff8cd0e6315f67b402cb46b1bfe695ffbebfb',
                        '65e79f770be5824a96e885d7fac5c7e5d3fc9ffc79c24a577935f100d3e9c2a1')
SUITE_PAIRS = {
    RUNNER: (SUITE_RUNNER_PAIR,),
    WORKFLOW: (SUITE_WORKFLOW_PAIR,),
    COMPANION_WORKFLOW: (SUITE_COMPANION_PAIR,),
}
EXACT_TIMING_PAIRS = {
    'tests/Parchwell.Verifier.Tests/Mutation/c5_projection.py': (PROJECTION_TIMING_PAIR,),
    'tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py': (RUNNER_TIMING_PAIR, SUITE_RUNNER_PAIR),
    '.github/workflows/verifier-c5-mutation.yml': (SUITE_WORKFLOW_PAIR,),
    '.github/workflows/verifier-c5-mutation-companion.yml': (SUITE_COMPANION_PAIR,),
}
CAMPAIGN_VALIDATOR_PIN = '47ee18cd4ee3d5dd391bd3bdc6070f8a52da462b1ba48dc42c2387082a8cab84'
CAMPAIGN_VALIDATOR_BASE = '5dd294fcb0b3bb9ff2de8a5df5ac71242e775066a91e444091d382cb3406b46f'
# Issue 875: the validator that adds the second companion role, reviewed with the coordinator workflow that passes its
# run to the validator. Both are recorded at their pre-875 hashes by input_maps (execution_workflow and
# campaign_validator_is_reviewed), so no timing record changes; the raw bytes are admitted only by raw_unchanged.
CAMPAIGN_VALIDATOR_COMPANION2_PIN = '401cac044f03deff919ba456266e4679c84a28a87055439a8ee6bfa3470aef45'
COMPANION2_SUPPORT_PINS = {
    WORKFLOW: ('35ca316b4b016ef79e7433eb38251c1774fe04a3c819b94af07c5f916ef0e68a', '7401bfde649f65dba3ba80e209b32f4851c006d6e6201b2e604d5da9ed6a4e28'),
    CAMPAIGN_VALIDATOR: ('47ee18cd4ee3d5dd391bd3bdc6070f8a52da462b1ba48dc42c2387082a8cab84', CAMPAIGN_VALIDATOR_COMPANION2_PIN),
}
RUNNER_EXECUTION_PIN = '41969e2a3209480d5bdd4dbc2643750417843abd523d07adef323abaa0b9bbe8'
CONSUMER_RUNNER_EXECUTION_SHA256 = '048fad8071e4512f1e4345fb9c446e37193132607829ad83293470d686e52758'
CONSUMER_S2 = 'fccd38839c7dfe6c9b5e17859f327a751f16e02a'
CONSUMER_S3 = '23570363b49c92dffb881f2e486ad516d19155e1'
CONSUMER_S4 = 'db5e87e7546d6874f0234c2ed0ad6e72c79b73fa'
NON_RENEWABLE = {RUNNER, WORKFLOW, COMPANION_WORKFLOW, COMPANION2_WORKFLOW, CAMPAIGN_VALIDATOR, PROJECTION,
                 'tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json', '.config/dotnet-tools.json'}
LEGACY_EXCLUDED = ('Component/', 'Support/ComponentEvidenceBuilder.cs', 'Host/VerifyRunHandlerTests.cs',
                   'Host/VerifierHostTests.cs', 'Host/B10AbruptRejectionTests.cs')
EXCLUDED = (*LEGACY_EXCLUDED, 'ProbeGate/ProbeGateHostTests.cs')
# Issue 602: the one item group that adds Component/MutationExcluded back in full-suite mode.
FULL_SUITE_INCLUDE = 'Component/MutationExcluded/**/*.cs'
FULL_SUITE_CONDITION = "'$(ParchwellVerifierMutationOnly)' == 'true' and '$(ParchwellVerifierMutationFullSuite)' == 'true'"
XUNIT_RUNNER_CONDITION = "'$(ParchwellVerifierMutationFullSuite)' != 'true'"
SHARED_MUTATION_EXCLUDED = 'Component/MutationExcluded/'
LEGACY_REMOVE = 'Component/**/*.cs;Support/ComponentEvidenceBuilder.cs;Host/VerifyRunHandlerTests.cs;Host/VerifierHostTests.cs;Host/B10AbruptRejectionTests.cs'
REMOVE = LEGACY_REMOVE + ';ProbeGate/ProbeGateHostTests.cs'
PERTEST_MEASUREMENT_COMMITS = frozenset({
    '1b3dd169d8de86462c847782993cd7c923e17636',
    '2eaba6a8a337c24afa2c0e272eee2148260f94b4',
})
VERIFIER_RESULT_CODEC_TARGET = 'Common/Results/VerifierResultCodec.cs'
PERTEST_PRIOR_RUNNER_PINS = (
    '91a731bfd1153911443d5f03058a5656534283a11141b819609b0a66e7ec0256',
)
PERTEST_CODEC_STATIC_FIX_PRIOR_SHA256 = '1537d8fe146baa5d3b76d049cccc350a2eefcaa2198dc88c57e3a08ce058a8d2'
PERTEST_CODEC_STATIC_FIX_TARGET_SHA256 = '699749d495bd466c0f3ac432505970ff4f1885c83521debfd3585013d625a35f'
PERTEST_CODEC_STATIC_FIX_CUTS = (476, 807, 1133, 1376, 35064)
PERTEST_CODEC_STATIC_FIX_INVENTORY_SHA256 = 'ee6db4a997f6a3e9842041c1b63d8d9cfbd1848c81d9e350c1453f8eec2e961c'
PERTEST_MIGRATION_SHARED_PINS = {
    COMPANION_WORKFLOW: None,
    COMPANION2_WORKFLOW: None,
    WORKFLOW: '26d438de31b1cb7a3de474f5c2d7c0d35b642e43403c27a678f6b0f3bfe7c582',
    RUNNER: 'b42e4ebccbbf73a1f1c24f3c29a9c7d6b43fe97602d9241af0a6ec5c1ba0f1f3',
    CAMPAIGN_VALIDATOR: '47705aa85891ed2c5f74c47c9827aecdaa4719b6fa6f50c40d7d36f260a9bc61',
}
# K02 rule (issue 922, items/922/plan-k02-run.md 3D.5 M6). While K02_S or K02_RECEIPTS is None the rule never applies.
# K02_S is the source commit whose sizing run measured the three K02 targets; K02_RECEIPTS maps each of the 17 shards
# measured there to the SHA-256 GitHub lists for its receipt artifact; K02_SHARED_PINS holds the hashes of the runner, the
# mutation workflow and the Stryker configuration at K02_S. The layout script
# tests/Parchwell.Verifier.Tests/Mutation/layout/922_k02_pertest_qualification.py fills all three.
K02_S = 'ceb16ae7d988222d8616e751ece53ceee2163548'
K02_RECEIPTS = {
    'consumer-judgement': '7384e69264ea376c604a02101d9fadf83d487032a907c77e40e418d35def5a7d',
    'consumer-k02': '40a07dc050de3be1103b0dd04a4dd29ac07a2a25f17d45f7387c07dab1375af2',
    'consumer-phase-evidence-crossing': '0f1d1bf21c7becdf68d95aa0f33c53415a64e0b32ec5574815754915e00a5a5b',
    'consumer-phase-evidence-p1-a': 'aec81266f14b1c918d69068d79e6c6c266136a46e2d6e5c7baed38cf7c92f8ce',
    'consumer-phase-evidence-p1-b': 'c19337952824d4dbcc5f4db6e50829c7b6d39fe9cee57257a33b37bae6ae453a',
    'consumer-phase-evidence-p1-c': 'b8becc554b9c1e05657e5a184f2f9053a74b76517c5c77ab3c2d3fbedf9cc0c7',
    'consumer-phase-evidence-p2-a': '5f65689fa3d0402ae7fb9c26f70a9894020d46a17b2ea532e310249fafb7cc99',
    'consumer-phase-evidence-p2-b': 'c81c6266480d7fbef2965b2a17c129fba0fc2ae3028b1274f2f789754e703b7d',
    'consumer-phase-evidence-p2-c': 'e5d346a56db765cff082e264111be25e2858facefc4aec1c2764676bc2bc9b98',
    'consumer-phase-evidence-p3-a': '5b4b2aeb7e5c33b19b95fd5fd9c45f9a73daf8310fd9cab54836cc221758724d',
    'consumer-phase-evidence-p3-b': '2763c8764980222480fd0b38fbeeb2231e3270c807b5ff78b7f881eb01291cfb',
    'consumer-phase-evidence-p4': 'd38680b8e6d2212ff92ba2154f690cd53e62f3c566bbe7c264b308d11c30cd24',
    'consumer-phase-evidence-p5': '445c9bf1cc187adc878550ab5c267c26f2b694660b2588de4116515e67c5caee',
    'consumer-phase-evidence-p6': '6c769e444bf3fdf27acf9b2589074283ebd632cdf69e1c3b299b6c0498dc3eea',
    'consumer-phase-evidence-p7': '95a29e61211950e02be5e57c8f648311db054c0ef2985d199d5b0c01997c6490',
    'consumer-phase-evidence-p8': 'b2c4cc1dc9e63533217dadbb427f431582128cda0e34289bcfc53a68badb5330',
    'consumer-phase-evidence-p9': '9e9da83f37395be3f4b1823a5a4cc4241fe8670a7a14d522c815533ea352529f',
}
K02_LIMIT_SECONDS = 4500
K02_TARGET_PATHS = ('VerifyRun/Consumer/Judgement/ConsumerJudgement.cs', 'Judge/ConsumerPhaseEvidence.cs',
                    'VerifyRun/Consumer/Judgement/K02Judgement.cs')
# K03 rule (issue 946, items/946/plan-k03-run.md 3D.5 M6). It has the K02 rule's checks. At a head that descends from
# K03_S the K03 rule applies and the K02 rule does not, so a record that names K02_S is not admitted there. The layout script
# tests/Parchwell.Verifier.Tests/Mutation/layout/946_k03_pertest_qualification.py fills the three constants from the 18
# receipts of sizing run 50862787659 (K03_SHARED_PINS is below, next to the runner constants).
K03_S = 'e1e5178f625d1e6c11dc6718c5ba44cd3207ea96'
K03_RECEIPTS = {
    'consumer-judgement': '46ad9db4df8f7a6a3beddd913443ef6ad322ca202244fb0c56e1c78e9a8e24cc',
    'consumer-k02': '38fe81075019abb8ab051c88a032a07f71f9a418554a5c6af96efae0991637e8',
    'consumer-k03': '4bfa98beaa592a00e2d6af9c27a8b9091070de764ee0d11fb71b0c62a5bf4fb5',
    'consumer-phase-evidence-crossing': '908bcaf32903ef3a7f6af13f071552fba9648cf22c4e3bc51efe954ef318c7a2',
    'consumer-phase-evidence-p1-a': 'a6d862d89ed77f1a681ba64b2049f482154fc2b089e554974db12b999208a77b',
    'consumer-phase-evidence-p1-b': 'c61d2e8cfc06d80c6e359016b24be89a14354d3b251975c666afb5f4ed7004d4',
    'consumer-phase-evidence-p1-c': 'ef8df80cbe3e7c10c3fef963f7c28a3664612dff35521ee63257a49fe1b9e4cc',
    'consumer-phase-evidence-p2-a': '580334b037f4f74cb7fc285eb6f6174c6829b19185528efcca1d9806b2c1afe0',
    'consumer-phase-evidence-p2-b': '2c62f116519ecfad758fa72c321f021644e48f087b6cee51a378067ef8cd3a8f',
    'consumer-phase-evidence-p2-c': '3785cbb71b080c350aa5c86c7df6be7fb842922fac66358c5593846c7ec443ed',
    'consumer-phase-evidence-p3-a': '9bd686afd4889797278ab97865edf0063043e72f4d01e23d865b5d9fd0b08ccd',
    'consumer-phase-evidence-p3-b': '32e39465f31749cb6610c4c80be18c80da2db5edbe5832ec2cc359f4eb757c19',
    'consumer-phase-evidence-p4': '256066d082f73df4a4fe8173f8c510ea9330af2cdb5f49be617bf0e9a960026d',
    'consumer-phase-evidence-p5': 'dd21cf8b54e14abf51f6df5395681634a576c280825cce87829691b400899253',
    'consumer-phase-evidence-p6': '2caa8c8ad8de8c52d144cb89c1ddf58a3e00c19daf6a81caf23c39eaaaa29db6',
    'consumer-phase-evidence-p7': '03db245743e2a2d45bf2e5b8b9ec423a6d698625364b3d2d66aabe5f91c87403',
    'consumer-phase-evidence-p8': '786ee0fa6b2b4e869bd95f7eb01e129e5e767e7c047f5f6eef6107d2873ab045',
    'consumer-phase-evidence-p9': '3326f9861eeab405c466cc55d61f2b53747d7add1e80ac79bc370236b247ccdf',
}
K03_LIMIT_SECONDS = 4500
K03_TARGET_PATHS = ('VerifyRun/Consumer/Judgement/ConsumerJudgement.cs', 'Judge/ConsumerPhaseEvidence.cs',
                    'VerifyRun/Consumer/Judgement/K02Judgement.cs', 'VerifyRun/Consumer/Judgement/K03Judgement.cs')
# K03P rule (issue 982, items/982/plan-k03-producer-run.md 3C.6). It has the K03 rule's checks. At a head that descends from
# K03P_S the K03P rule applies and the K02 and K03 rules do not, so a record that names K03_S is not admitted there. The layout
# script tests/Parchwell.Verifier.Tests/Mutation/layout/982_k03p_pertest_qualification.py fills the three constants from the 19
# receipts of sizing run 51616936441 (K03P_SHARED_PINS is below, next to the runner constants).
K03P_S = '259b206ee04d9e2516cf05e8944eb3ee4e1bef96'
K03P_RECEIPTS = {
    'consumer-judgement': '3061391d28ab2d401478b4c5bae5ff9387b8a8bcc8dd87942a32f8c843505171',
    'consumer-k02': '75d0a6dc385694750ac164cf8a94bfd29dafc7c47a7399abe94d3e32ac611ce3',
    'consumer-k03': '80d487bb1f5e249f4fdf6e891b21bb38291a294d4c54e648e3fbde33c5d2a4df',
    'consumer-phase-evidence-crossing': '6287530492e774849f30d9fbaa35b4416cb5b20757b65fd59e2c1bb77fc293db',
    'consumer-phase-evidence-p1-a': '01a9f185772f03d2d1c5ffb83acc9f45d77902b69c6a7d68941c2ce8e15e8f6d',
    'consumer-phase-evidence-p1-b': '826e3559b11b234659733409262ae70a3c00c64a4be0e849504cd4d23349a314',
    'consumer-phase-evidence-p1-c': 'dda4a59b53da3f55c9c1f5aedf34e2ae1b76fbf01d7f673a9de2669fc5375cf9',
    'consumer-phase-evidence-p2-a': '4a18aa6b62bb71611f568a8247e06f4826859d8f6144bc10bd609bcd5ea5f88f',
    'consumer-phase-evidence-p2-b': '408b6dd03cca6d655eb1bd2f8317df3cc2b1d3411a7dd7e5c5a64c1527bd26a7',
    'consumer-phase-evidence-p2-c': '108fe5c36ded6da72889ffa1475f838c095046d009d60f0c21608dd9fe84ef1c',
    'consumer-phase-evidence-p3-a': '7aa5b6b27ce8d097585ea61a8aa4deba46de7e8b30138eed65aad1893579ff30',
    'consumer-phase-evidence-p3-b': '6b140c1c7f6c8741c2490da8fc57b739844cfa7d289d0a3e5da88ba8c58d0b5c',
    'consumer-phase-evidence-p4': '4447e0a7d8112979d924402e8e7164618da41baf4aa696a518c0f426ac5eeb6f',
    'consumer-phase-evidence-p5': '8795534745b4b36da7253393d4ef33664f3f085418cf1a8bfe70664ec18e9916',
    'consumer-phase-evidence-p6': 'eef76a76b345dac2ee2e410987a98480336ac6645b2aa63cc3c090ccbe1c0dd0',
    'consumer-phase-evidence-p7': 'cc6bc24fc882ece350c1015e771976734e0a8041eb8cf5d0eca1a063e323e3be',
    'consumer-phase-evidence-p8': 'ad61e5f39ce3e6e27f055e2bb894245d45b1ca4ea437f9f705435968a4f06b8e',
    'consumer-phase-evidence-p9': '4c47ce1d489c681169a896e30cafc79d29b7c73c126c1ad2b88fac9a52dbb48b',
    'producer-subject': '4523d895186f19b31f280305bdf0dc16089d9fc6dafec2a9e4eee23ec49e5bd3',
}
K03P_LIMIT_SECONDS = 4500
K03P_TARGET_PATHS = (*K03_TARGET_PATHS, 'VerifyRun/ProducerSubject/ProducerSubjectJudgement.cs')
# K04 rule (issue 1023, items/1023/plan-k04-run.md 3C.6). It has the K03P rule's checks. At a head that descends from K04_S
# the K04 rule applies and the K02, K03 and K03P rules do not, so a record that names K03P_S is not admitted there. The layout
# script tests/Parchwell.Verifier.Tests/Mutation/layout/1023_k04_pertest_qualification.py fills the three constants from the
# 20 receipts of sizing run 51948242433 (K04_SHARED_PINS is below, next to the runner constants).
K04_S = 'e7727c1ee820ae31d4879cb818a5ae167b71a41d'
K04_RECEIPTS = {
    'consumer-judgement': '1039d53dca334f2592ee2f75acab278cde2911a2a8029dbf04922591aed0fd84',
    'consumer-k02': '4d967d82b8bcf5ea1281a4b1af0a17cbf4c04521505517b6b43d0a38a8cb4170',
    'consumer-k03': 'c61815546603cf4be61f7f32a949c44e8b0fd4918d3c7a1f01da99b5137978bd',
    'consumer-k04': '25bf895cc90c9110be846d9e6a719213a92b3b343bad5cb769b2416e6965d563',
    'consumer-phase-evidence-crossing': 'e63a78748142f0fcc02bcc5ef213f5b295a8e6b952f6d12f20209e72320fd237',
    'consumer-phase-evidence-p1-a': '8b23c9908f9275c1f75d19fb58280f19ce79225e3cee6210cbc0979b15e34b95',
    'consumer-phase-evidence-p1-b': '2296d7e8e25e1870d93d94ff7dceaaf4affa86678582aec8ffd34884a09d3dd6',
    'consumer-phase-evidence-p1-c': 'b1e12f64fd42570e0778bce830300115968421bbd2f33eaee06e8d97c3335339',
    'consumer-phase-evidence-p2-a': '2643671654817af5db8a4c4a98ca8cb4d372fabdfc9b72b945bea23de4b341d0',
    'consumer-phase-evidence-p2-b': 'd5f096949aced109e6af7182bd6d50c82d9f85b7695409791572bf4c076855a7',
    'consumer-phase-evidence-p2-c': '40003e475293817a92a51dbfd917f5ec3ae9cc5f278247e642731acb205aefe5',
    'consumer-phase-evidence-p3-a': 'aa4bdc75f341adbdbb787752873bcc79fa6d02fa7f28fcf08714214fd7899c4b',
    'consumer-phase-evidence-p3-b': '16ad68eba2fea0535a13a6b037265b537a952a5ea7e0ea3e0081bcc203914c75',
    'consumer-phase-evidence-p4': 'b96b22fc729cc4f104199e9cbf667f0d6b7b0288cadfc5782b4d9cf27c7e3aaa',
    'consumer-phase-evidence-p5': 'ca9607fff8de98b595008097fea1d135ddb3cff3bb22dfb1a6c778d5f50f4c35',
    'consumer-phase-evidence-p6': 'c6d61edf972a32e89738d81ed568285ae6d6793cd6492f84d61847eafc67a2e4',
    'consumer-phase-evidence-p7': 'd72ca1428515cec928ecb012a9cd08cc0c70dca0af76fe43b0df0a20af76f0e7',
    'consumer-phase-evidence-p8': 'd91d2ee76137efbf130c59d49e9db05bda9e10754dc9155edf2a914644a081fe',
    'consumer-phase-evidence-p9': '654046117cced1089d814fb34f3d467925d05444f51d667d7a6909fbe68a699e',
    'producer-subject': '4c62cabef69522f1885401c12ae2234d0c69f76d581fb5782ad6b1f9d64d5e68',
}
K04_LIMIT_SECONDS = 4500
K04_TARGET_PATHS = (*K03P_TARGET_PATHS, 'VerifyRun/Consumer/Judgement/K04Judgement.cs')
# K03H rule (issue 1024, items/1024/plan-k03-heap-limit-run.md 4.8). It has the K04 rule's checks. At a head that descends from
# K03H_S the K03H rule applies and the K02, K03, K03P and K04 rules do not, so a record that names K04_S is not admitted there.
# The layout script tests/Parchwell.Verifier.Tests/Mutation/layout/1024_k03h_pertest_qualification.py fills the three constants
# from the 20 receipts of sizing run 51993149023 (K03H_SHARED_PINS is below, next to the runner constants).
K03H_S = '4cb1f3423450782aec9cd4b2773f0aac9b26538f'
K03H_RECEIPTS = {
    'consumer-judgement': '60c6570e0d3f6b578c0a2433c67bbae7b2d85617bacf276ee95a9a2a76b0291a',
    'consumer-k02': '5dcc2972a0b1bd6535a6639ccf961e85ea2cb29c856806a574064e0e75d8fdc0',
    'consumer-k03': 'e77508b356101242e0369651b2230696e8105b573235e8467c22a20638e71c66',
    'consumer-k04': '333100a31fd906a6769954914af8604ef433ae3690b5f88896854f45bfbd2b6d',
    'consumer-phase-evidence-crossing': '57b7a6cbe648804c536e91ff48579a620d531b7e9f4f5ad00deda471b988db05',
    'consumer-phase-evidence-p1-a': 'a16ee1531b1764e7caaa92545f7e9fba37daf5df9f0e0cc33b0a0364025d159b',
    'consumer-phase-evidence-p1-b': '830d77a2503c1d0720ead253141a094a0b47814ef54a74e4dd7f609a84b1adc6',
    'consumer-phase-evidence-p1-c': 'a9f35068194a311fec5b79f71ec9dae4a665eef0921722e35fee88bdca358e59',
    'consumer-phase-evidence-p2-a': 'da3ea52c28b5986f5d4181e833eabda8fe1d55ba10db68a5ff6abcb6f699974f',
    'consumer-phase-evidence-p2-b': '84d72f257a51d337b0e9264bf400b19056afbb7210f75e57e3b9da79b8c7a303',
    'consumer-phase-evidence-p2-c': 'c942d9c7cdda7a20ef6831e8e947b1fa59a0ef2ad0dda9eb1ea36d4f530afe48',
    'consumer-phase-evidence-p3-a': '02d2c01933c908cac6974586a65107f7dc590348f931143ac31b69779d0e53c8',
    'consumer-phase-evidence-p3-b': 'f79ac39e3217c24290f7f791e444e8caacbbaea5fd3924aece874eea7c7c6999',
    'consumer-phase-evidence-p4': '15011018d8b9f8cb54d1db18755c9255e0e9c9c6c9add7fc73bd1868d8bd97a3',
    'consumer-phase-evidence-p5': '884feefa715e7288e749bc3789de8aa628861f87d7f527d4c63028dbf8bbb4d5',
    'consumer-phase-evidence-p6': 'cac5169fb15df67bb3f5e04e374d923c45065fa26fb0492bb10058694af286c4',
    'consumer-phase-evidence-p7': '497aabdff8317942615fe13cc84e7460d4d7ebc0c95bd69eb3cfe40003ba1433',
    'consumer-phase-evidence-p8': '4c553fc5f57dbecd125491ec1036b3c9e4ec7489a21dee43bdf71272f269cbcc',
    'consumer-phase-evidence-p9': '23303cef03fa48a89ba0e98b0ac76a042f6b683e55152a64722eb6c4004a9cfe',
    'producer-subject': '213abe979c918c565a5a3f816f83c3b61b3fa12600de161177956600bac7dca3',
}
K03H_LIMIT_SECONDS = 4500
K03H_TARGET_PATHS = K04_TARGET_PATHS
# C09 rule (issue 1066, items/1066/plan-c09-run.md 3C.6). It has the K03H rule's checks. At a head that descends from C09_S
# the C09 rule applies and the K02, K03, K03P, K04 and K03H rules do not, so a record that names K03H_S is not admitted there.
# The layout script tests/Parchwell.Verifier.Tests/Mutation/layout/1066_c09_pertest_qualification.py fills the three constants
# from the 21 receipts of sizing run 52491249521 (C09_SHARED_PINS is below, next to the runner constants).
C09_S = '26a5a9b84cd027ec3c5e09b6cabe4e3642380f49'
C09_RECEIPTS = {
    'consumer-c09': 'd93b712d26df5de79d60d607da0b937051e6e7488ee40999ea4d1c74f124a02d',
    'consumer-judgement': 'c6a7e3c9667fe716f33170ae09d9981fc3a57b3c5cfa2a074f9f23418f65b474',
    'consumer-k02': '563d3cfbaf6589849d8358beb36da4dd40f6d6071b52d6b73730f4110bcdcde3',
    'consumer-k03': 'b13668b98517754b4a277603e83b9d19ebfe2f152c2d744dcf85dcb45bc5a595',
    'consumer-k04': '4adc75470393215621d7b3106b18ca32722e880f7b37159f4282f16dec01b450',
    'consumer-phase-evidence-crossing': '0dd39c0ed8f265dd024b8ce0655a023ca447efd42d8a5154a7949d51353ba48b',
    'consumer-phase-evidence-p1-a': 'df0148525b395071aebb88e63b5ced8b544e1cb9b0fc619eb724499e89c83e15',
    'consumer-phase-evidence-p1-b': 'a45c3ed0dab74aae51a2ca7079aa503977d1c83db03a80e6bc0b6d8c649126af',
    'consumer-phase-evidence-p1-c': 'cd7fec0c0b04442bcebe9cfd8610aa23fa57d781f78e17878d23b7222edbea43',
    'consumer-phase-evidence-p2-a': '5e940649826a6b272af4bf747923c2ab1662403b01b7636dce1886245d071114',
    'consumer-phase-evidence-p2-b': 'e8ed0cfd884002a7a9102248c550e1bbd1fb5d442ae4a90af947a7024ed3b5c9',
    'consumer-phase-evidence-p2-c': '3c1c2ebf386f51cdfab0b77c5dcc2901cd11c5a948befe29da0cba0f17f84862',
    'consumer-phase-evidence-p3-a': 'd48f5e16b3ecd1ea8ac58b62ac06dd68cacdef1f8eb6c3df80335e8cfe3f31e4',
    'consumer-phase-evidence-p3-b': 'd300341030308a7e76e473818e6e8f3744300b9c3219f9245ceddff1bf8e7421',
    'consumer-phase-evidence-p4': 'cb8d9bee6c2d88fe6f97d9a07a21effe69da7c3833abeae7c53feab6a4d40219',
    'consumer-phase-evidence-p5': 'd2216996e4fd278437f0edd06f3c9301d9183aa80bfec74e8dfc2989cb44e95d',
    'consumer-phase-evidence-p6': '63686631a0be9e581aba5bcc89d99348b9e00bb62da522070cf02ddd9ad1b50b',
    'consumer-phase-evidence-p7': '358cec2539b56a0078c71664f58ed8ec105725a00797c640351b16ef0c017de9',
    'consumer-phase-evidence-p8': '9283614cbc6ea73a3b62f0e1bfce9c4a55c6aa853674b63d015560b281c7ac41',
    'consumer-phase-evidence-p9': 'fbd84b618b044a020a62f886265f4271ed8a059b79c2e436e7d8ed4eb56920e2',
    'producer-subject': '0ddacee7a4b7b12cd8cc84f495f958ecadf1e58e4b7ab9aed2dc7ec7a3f2d85a',
}
C09_LIMIT_SECONDS = 4500
C09_TARGET_PATHS = (*K03H_TARGET_PATHS, 'VerifyRun/Consumer/Judgement/C09Judgement.cs')
# A05/A06 rule (issue 1103, items/1103/plan-a05-a06.md V6). It has the C09 rule's checks. At a head that descends from A05A06_S
# the A05/A06 rule applies and no earlier rule of this form does, so a record that names C09_S is not admitted there.
# The layout script tests/Parchwell.Verifier.Tests/Mutation/layout/1103_a05a06_pertest_qualification.py fills the three
# constants from the 25 receipts of a sizing run (A05A06_SHARED_PINS is below, next to the runner constants).
A05A06_S = 'fc18f55c0cd07944a4190ab1bb2daa7955a0c9db'
A05A06_RECEIPTS = {
    'consumer-c09': '0793e1a284d06bb621ad8746df186f6dd9b148a7a3cf50d6be9d57add16262b9',
    'consumer-judgement': 'a62522e12fc795e2bad2dae528e3c3b169024128d1e4a13bc0132b3b42335b4c',
    'consumer-k02': '6887c1354161cab3f11135bc8797c30fac42210f4c2bc2ba54e83267bad3b98b',
    'consumer-k03': 'e3eb6db305fe123c8fee88adf06571f122ae2f313a0f1d72e8b39d3ed5330a52',
    'consumer-k04': 'a37a16563a546fde3e99827ff792ccaf5ae8d25260a11db933c6fbf15febab85',
    'consumer-phase-evidence-crossing': 'a051387667374470ffd619f4ed284361705afd47265eb07552f7bb58d47aa3f3',
    'consumer-phase-evidence-p1-a': 'e8e39cf0c1b3c63e14020aa1998cf76be37eedd3872a51b5c45dff0b13ce9828',
    'consumer-phase-evidence-p1-b': '8c25827a179dc30b121db4f447adadef1e415aa3b5827b185026791892c34a04',
    'consumer-phase-evidence-p1-c': '5a7049064d12802886b7178a9dbf0a8d8dad0766f7459d36b54ad9a0a719eef6',
    'consumer-phase-evidence-p2-a': '18b55ce4ad6a8b953f51edb515133d1fc5c1d19e473eeede770ede4b82cbddde',
    'consumer-phase-evidence-p2-b': '514d2175bef16170a7544743a25e84639ace6e58110dc46683e82fc178fc3e82',
    'consumer-phase-evidence-p2-c': 'dd76fdbff85ba7e41d3800168bff640976fa5c8c5327387e0ba085f14291c016',
    'consumer-phase-evidence-p3-a': 'edfd9c2dd570cb76050b7d35f552f5f85f123d18724e64425d7686fd22615956',
    'consumer-phase-evidence-p3-b': 'c1c607d91224cbeded37aaac6ce8cae5c3e0e5a9bfa578770d583d107e9865a3',
    'consumer-phase-evidence-p4': 'de94a01fc2c0a5aaaf05bfa040d8cb28c8827bb9be7599fb35b7e1068f9c8872',
    'consumer-phase-evidence-p5': '1ddee0cf72eb72a4ed8ae19a7337180860f7e0bb4249511ad7c74ccf1d384b64',
    'consumer-phase-evidence-p6': '33af3a3821a72fefbaaf11b4a27fb2370f5ee74e3fc4897dda4564f24f906341',
    'consumer-phase-evidence-p7': 'f466eea9dd9bce1e4224743c0a7aa94c9226cbfbcc4160107884cc15072e947a',
    'consumer-phase-evidence-p8': '2c591b88f0f2b96f4859b75503f04bdc6268509c62401c390d26932e9c05b3e0',
    'consumer-phase-evidence-p9': 'fa5ca9ac2f1adda8999645e81d55f64a2b72c018cff2ff7022c4968549406e7f',
    'producer-subject': '3f01ee50dd86934c2ef57f938c8a611fd9ab3f6eff28c07f365b778687c5085c',
    'single-action-configuration-crossing': '6291b79faad9c058872a1c2b6342c2e62948921517904cb24d7a239da411a538',
    'single-action-configuration-p1': 'fde8f88e62b09efb09a95b4bf8fc73759d434e2d720fe2220404e35d8ec62dc5',
    'single-action-configuration-p2': 'c4a1792f9a2fac47a3697b3053af4f5539e1a031badacc2704acd965038337a3',
    'single-action-configuration-p3': 'b9fa618bc09c5f6e4d43b17c2e3e280872feb7642789fbd8e26a1bba169ac09b',
}
A05A06_LIMIT_SECONDS = 4500
A05A06_TARGET_PATHS = (*C09_TARGET_PATHS, 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs')


def git(*args):
    return subprocess.run(['git', '-C', str(REPO), *args], check=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout


# This module's own `git`, kept so that the batch reads below can tell when a test has replaced it.
_OWN_GIT = git

# File contents already read in this process, by git blob object ID. git computes the ID from the
# content, so a kept entry cannot go stale.
_BLOBS = {}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def _descends_from(commit, head):
    # k03_active and k02_active ask this for the same two commits once per assessed input, so `check`
    # would start thousands of identical `git merge-base` processes. The answer is cached per git
    # function, so a test that patches `git` never sees an answer from the real one or another patch.
    return _descends_from_with(commit, head, git)


@functools.lru_cache(maxsize=256)
def _descends_from_with(commit, head, run_git):
    try:
        run_git('merge-base', '--is-ancestor', commit, head)
    except (subprocess.CalledProcessError, OSError):
        return False
    return True


def a05a06_active(head):
    """True when the A05/A06 rule applies to `head`: its three constants are set and A05A06_S is an ancestor of `head` (or is it)."""
    if not A05A06_S or not A05A06_RECEIPTS or not A05A06_SHARED_PINS or not re.fullmatch(r'[0-9a-f]{40}', head or ''):
        return False
    return _descends_from(A05A06_S, head)


def c09_active(head):
    """True when the C09 rule applies to `head`: its three constants are set, C09_S is an ancestor of `head` (or is it) and the A05/A06 rule does not apply."""
    if not C09_S or not C09_RECEIPTS or not C09_SHARED_PINS or not re.fullmatch(r'[0-9a-f]{40}', head or ''):
        return False
    return _descends_from(C09_S, head) and not a05a06_active(head)


def k03h_active(head):
    """True when the K03H rule applies to `head`: its three constants are set, K03H_S is an ancestor of `head` (or is it) and neither the C09 nor the A05/A06 rule applies."""
    if not K03H_S or not K03H_RECEIPTS or not K03H_SHARED_PINS or not re.fullmatch(r'[0-9a-f]{40}', head or ''):
        return False
    return _descends_from(K03H_S, head) and not c09_active(head) and not a05a06_active(head)


def k04_active(head):
    """True when the K04 rule applies to `head`: its three constants are set, K04_S is an ancestor of `head` (or is it) and none of the K03H, C09 and A05/A06 rules applies."""
    if not K04_S or not K04_RECEIPTS or not K04_SHARED_PINS or not re.fullmatch(r'[0-9a-f]{40}', head or ''):
        return False
    return _descends_from(K04_S, head) and not k03h_active(head) and not c09_active(head) and not a05a06_active(head)


def k03p_active(head):
    """True when the K03P rule applies to `head`: its three constants are set, K03P_S is an ancestor of `head` (or is it) and none of the K04, K03H, C09 and A05/A06 rules applies."""
    if not K03P_S or not K03P_RECEIPTS or not K03P_SHARED_PINS or not re.fullmatch(r'[0-9a-f]{40}', head or ''):
        return False
    return _descends_from(K03P_S, head) and not k04_active(head) and not k03h_active(head) and not c09_active(head) and not a05a06_active(head)


def k03_active(head):
    """True when the K03 rule applies to `head`: its three constants are set, K03_S is an ancestor of `head` (or is it) and none of the K03P, K04, K03H, C09 and A05/A06 rules applies."""
    if not K03_S or not K03_RECEIPTS or not K03_SHARED_PINS or not re.fullmatch(r'[0-9a-f]{40}', head or ''):
        return False
    return _descends_from(K03_S, head) and not k03p_active(head) and not k04_active(head) and not k03h_active(head) and not c09_active(head) and not a05a06_active(head)


def k02_active(head):
    """True when the K02 rule applies to `head`: its three constants are set, K02_S is an ancestor of `head` (or is it) and none of the K03, K03P, K04, K03H, C09 and A05/A06 rules applies."""
    if not K02_S or not K02_RECEIPTS or not K02_SHARED_PINS or not re.fullmatch(r'[0-9a-f]{40}', head or ''):
        return False
    return _descends_from(K02_S, head) and not k03_active(head) and not k03p_active(head) and not k04_active(head) and not k03h_active(head) and not c09_active(head) and not a05a06_active(head)


def active_rule(head):
    """(S, receipts, shared pins, limit seconds, target paths) of the one rule that applies to `head`, or None."""
    if a05a06_active(head):
        return A05A06_S, A05A06_RECEIPTS, A05A06_SHARED_PINS, A05A06_LIMIT_SECONDS, A05A06_TARGET_PATHS
    if c09_active(head):
        return C09_S, C09_RECEIPTS, C09_SHARED_PINS, C09_LIMIT_SECONDS, C09_TARGET_PATHS
    if k03h_active(head):
        return K03H_S, K03H_RECEIPTS, K03H_SHARED_PINS, K03H_LIMIT_SECONDS, K03H_TARGET_PATHS
    if k04_active(head):
        return K04_S, K04_RECEIPTS, K04_SHARED_PINS, K04_LIMIT_SECONDS, K04_TARGET_PATHS
    if k03p_active(head):
        return K03P_S, K03P_RECEIPTS, K03P_SHARED_PINS, K03P_LIMIT_SECONDS, K03P_TARGET_PATHS
    if k03_active(head):
        return K03_S, K03_RECEIPTS, K03_SHARED_PINS, K03_LIMIT_SECONDS, K03_TARGET_PATHS
    if k02_active(head):
        return K02_S, K02_RECEIPTS, K02_SHARED_PINS, K02_LIMIT_SECONDS, K02_TARGET_PATHS
    return None


def pertest_measurement_commits(head=None):
    """The commits whose hosted measurements the perTest rules admit: the two of issue 914, and the S of the K02, K03, K03P, K04, K03H, C09 or A05/A06 rule that applies to `head` (A05A06_S, C09_S, K03H_S, K04_S, K03P_S, K03_S or K02_S)."""
    rule = active_rule(head)
    return PERTEST_MEASUREMENT_COMMITS | {rule[0]} if rule else PERTEST_MEASUREMENT_COMMITS


def k02_runner_pinned(data):
    """True when `data` is the runner that K02_SHARED_PINS, K03_SHARED_PINS, K03P_SHARED_PINS, K04_SHARED_PINS, K03H_SHARED_PINS, C09_SHARED_PINS or A05A06_SHARED_PINS names (the runner at K02_S, K03_S, K03P_S, K04_S, K03H_S, C09_S or A05A06_S), whichever rules are set, at any head."""
    runner = digest(execution_runner(data))
    return any(bool(commit and receipts and pins) and runner == pins.get(RUNNER)
               for commit, receipts, pins in ((K02_S, K02_RECEIPTS, K02_SHARED_PINS), (K03_S, K03_RECEIPTS, K03_SHARED_PINS),
                                             (K03P_S, K03P_RECEIPTS, K03P_SHARED_PINS), (K04_S, K04_RECEIPTS, K04_SHARED_PINS),
                                             (K03H_S, K03H_RECEIPTS, K03H_SHARED_PINS),
                                             (C09_S, C09_RECEIPTS, C09_SHARED_PINS),
                                             (A05A06_S, A05A06_RECEIPTS, A05A06_SHARED_PINS)))


def k02_shared_pin(head, path, current):
    """True when `current` is the hash that the rule applying to `head` pins for the runner, the workflow or the configuration (at A05A06_S, C09_S, K03H_S, K04_S, K03P_S, K03_S or K02_S)."""
    rule = active_rule(head)
    return bool(rule) and rule[2].get(path) is not None and rule[2][path] == current


def k02_receipt_errors(shard, path, context, timing, item, head):
    """The checks of the rule applying to `head` (M6 (2)) for a record measured at its S (A05A06_S, C09_S, K03H_S, K04_S, K03P_S, K03_S or K02_S): its receipt digest, elapsed seconds and workers."""
    rule = active_rule(head)
    if not rule or context.get('source_commit') != rule[0]:
        return set()
    errors = set()
    if rule[1].get(shard) != timing.get('artifact_sha256'):
        errors.add('missing_measurement')
    obs = timing.get('observed_seconds')
    if (type(obs) not in (int, float) or isinstance(obs, bool) or not math.isfinite(obs)
            or not 0 < obs <= min(rule[3], item['estimated_seconds'])):
        errors.add('invalid_estimate')
    if timing.get('observed_workers') not in (1, 2):
        errors.add('missing_measurement')
    return errors


def k02_target_assessment_changes(head, config, targets):
    """The (context binding, target) pairs of the targets of the rule applying to `head` (the eight A05/A06 targets, the seven C09 targets, the six K03H or K04 targets, the five K03P targets, the four K03 targets or the three K02 targets) whose assessment is missing or stale."""
    rule = active_rule(head)
    if not rule or targets is None:
        return []
    pending = []
    for binding, context in config['timing_inputs'].items():
        for rel in rule[4]:
            measured, current = context['target_sources'].get(rel), targets.get(rel)
            item = context['assessments']['target_sources'].get(rel)
            if (item is not None) if measured == current else (item is None or item['current_sha256'] != current):
                pending.append((binding, rel))
    return pending


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode('ascii')


def _batched(ref):
    """True when `ref` may be read in batches: a full commit ID, and `git` is not replaced by a test.

    A name such as HEAD can move, so only a full ID is kept. A replaced `git` must see every call."""
    return bool(re.fullmatch(r'[0-9a-f]{40}', ref)) and inspect.unwrap(git) is _OWN_GIT


@functools.cache
def _tree(commit):
    """Every entry of the commit's tree, as {path: (object type, object ID)}."""
    entries = {}
    for entry in git('ls-tree', '-r', '-z', commit).decode().split('\0'):
        if entry:
            meta, path = entry.split('\t', 1)
            _, kind, oid = meta.split(' ')
            entries[path] = (kind, oid)
    return entries


def _read_blobs(oids):
    """Read the blobs that are not yet kept, all with one `git cat-file --batch` process.

    A wrong or short answer raises CalledProcessError, and nothing from that answer is kept."""
    missing = [oid for oid in dict.fromkeys(oids) if oid not in _BLOBS]
    if not missing:
        return
    command = ['git', '-C', str(REPO), 'cat-file', '--batch']
    output = subprocess.run(command, check=True, input=''.join(oid + '\n' for oid in missing).encode('ascii'),
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout
    read, start = {}, 0
    for oid in missing:
        end = output.find(b'\n', start)
        header = output[start:end].split(b' ') if end >= 0 else []
        if len(header) != 3 or header[:2] != [oid.encode('ascii'), b'blob'] or not header[2].isdigit():
            raise subprocess.CalledProcessError(1, command)
        start = end + 1 + int(header[2])
        if output[start:start + 1] != b'\n':
            raise subprocess.CalledProcessError(1, command)
        read[oid] = output[end + 1:start]
        start += 1
    _BLOBS.update(read)


def blob(ref, path):
    if _batched(ref):
        kind, oid = _tree(ref).get(path, (None, None))
        if kind == 'blob':
            _read_blobs([oid])
            return _BLOBS[oid]
    # Everything else, a missing path included, keeps the plain read and its error.
    return git('show', f'{ref}:{path}')


def files(ref):
    if _batched(ref):
        return set(_tree(ref))
    return set(git('ls-tree', '-r', '--name-only', '-z', ref).decode().rstrip('\0').split('\0'))


@functools.cache
def execution_runner(data):
    """Drop only literal declarative shard tables; retain all executable source."""
    text = data.decode('utf-8')
    tree = ast.parse(text)
    lines = text.splitlines(keepends=True)
    for node in reversed(tree.body):
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id in {'TARGETS', 'PRIMARY_CUTS'}):
            ast.literal_eval(node.value)
            lines[node.lineno - 1:node.end_lineno] = [node.targets[0].id + ' = {}\n']
    return ''.join(lines).encode()


def outside_matrix(data):
    text = data.decode('utf-8')
    start = text.index('        include:\n') + len('        include:\n')
    end = text.index('    env:\n', start)
    return text[:start] + text[end:]


# Issue 875: the exact text the coordinator gains to pass the second companion run to the campaign validator. The
# coordinator's shard jobs never read it, so execution_workflow removes it and records the coordinator at its pre-875 hash.
COMPANION2_INPUTS = (
    "      companion2_run_id:\n"
    "        description: Second companion workflow run ID on the same main commit\n"
    "        required: false\n"
    "        type: string\n"
    "        default: ''\n"
    "      companion2_run_attempt:\n"
    "        description: Second companion workflow attempt number\n"
    "        required: false\n"
    "        type: string\n"
    "        default: ''\n"
)
COMPANION2_PREPARE_OLD = (
    "          C5_COMPANION_ATTEMPT: ${{ inputs.companion_run_attempt }}\n"
    "          C5_CAMPAIGN: ${{ runner.temp }}/c5-campaign.json\n"
    "        run: |\n"
    "          python3 tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py prepare \\\n"
    "            --repository \"$GITHUB_REPOSITORY\" --commit \"$GITHUB_SHA\" \\\n"
    "            --coordinator-run-id \"$GITHUB_RUN_ID\" --coordinator-attempt \"$GITHUB_RUN_ATTEMPT\" \\\n"
    "            --companion-run-id \"$C5_COMPANION_ID\" --companion-attempt \"$C5_COMPANION_ATTEMPT\" \\\n"
    "            --output \"$C5_CAMPAIGN\"\n"
)
COMPANION2_PREPARE_NEW = (
    "          C5_COMPANION_ATTEMPT: ${{ inputs.companion_run_attempt }}\n"
    "          C5_COMPANION2_ID: ${{ inputs.companion2_run_id }}\n"
    "          C5_COMPANION2_ATTEMPT: ${{ inputs.companion2_run_attempt }}\n"
    "          C5_CAMPAIGN: ${{ runner.temp }}/c5-campaign.json\n"
    "        run: |\n"
    "          companion2=()\n"
    "          if [ -n \"$C5_COMPANION2_ID\" ]; then\n"
    "            companion2=(--companion2-run-id \"$C5_COMPANION2_ID\" --companion2-attempt \"$C5_COMPANION2_ATTEMPT\")\n"
    "          fi\n"
    "          python3 tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py prepare \\\n"
    "            --repository \"$GITHUB_REPOSITORY\" --commit \"$GITHUB_SHA\" \\\n"
    "            --coordinator-run-id \"$GITHUB_RUN_ID\" --coordinator-attempt \"$GITHUB_RUN_ATTEMPT\" \\\n"
    "            --companion-run-id \"$C5_COMPANION_ID\" --companion-attempt \"$C5_COMPANION_ATTEMPT\" \\\n"
    "            \"${companion2[@]}\" \\\n"
    "            --output \"$C5_CAMPAIGN\"\n"
)


def companion2_template_matches(companion, companion2):
    """True when companion2 is the companion workflow with its own name line and its own non-empty matrix rows."""
    first, second = b'name: C5 verifier mutation companion\n', b'name: C5 verifier mutation companion 2\n'
    try:
        if not companion.startswith(first) or not companion2.startswith(second):
            return False
        rows = workflow_matrix(companion2)
        return (0 < len(rows) <= COMPANION2_LIMIT
                and outside_matrix(companion)[len(first):] == outside_matrix(companion2)[len(second):])
    except ValueError:
        return False


def execution_workflow(data):
    worker, aggregate_header, aggregate = outside_matrix(data).partition('\n  aggregate:\n')
    # Both reviewed changes must be present exactly; a head with only one of them keeps its own hash.
    if COMPANION2_INPUTS in worker and COMPANION2_PREPARE_NEW in aggregate:
        worker = worker.replace(COMPANION2_INPUTS, '', 1)
        aggregate = aggregate.replace(COMPANION2_PREPARE_NEW, COMPANION2_PREPARE_OLD, 1)
    # Preserve the timing fingerprint for the exact reviewed companion transport changes.
    step = ("      - name: Download companion shard evidence\n"
            "        if: always() && steps.campaign.outputs.run-id != ''\n")
    action = step + '        uses: actions/download-artifact@'
    upgraded = action + '9000827ccba6bdab643e8b6fd33ac0654aef8333 # v8.0.2\n'
    measured = action + 'd3f86a106a0bac45b974a628896c90dbdf5c8093\n'
    inputs = (
        '        with:\n'
        '          github-token: ${{ github.token }}\n'
        '          run-id: ${{ steps.campaign.outputs.run-id }}\n'
        '          pattern: c5-mutation-${{ steps.campaign.outputs.run-id }}-${{ steps.campaign.outputs.attempt }}-*\n'
        '          path: ${{ runner.temp }}/c5-input\n'
        '          merge-multiple: false\n'
    )
    paced = step + (
        '        env:\n'
        '          GH_TOKEN: ${{ github.token }}\n'
        '          C5_CAMPAIGN: ${{ runner.temp }}/c5-campaign.json\n'
        '          C5_INPUT: ${{ runner.temp }}/c5-input\n'
        '        run: >-\n'
        '          python3 tests/Parchwell.Verifier.Tests/Mutation/c5_companion_artifacts.py\n'
        '          --repository "$GITHUB_REPOSITORY" --commit "$GITHUB_SHA"\n'
        '          --manifest "$C5_CAMPAIGN" --output-dir "$C5_INPUT"\n'
    )
    aggregate = aggregate.replace(upgraded, measured, 1).replace(paced, measured + inputs, 1)
    return (worker + aggregate_header + aggregate).encode()


def workflow_matrix(data):
    text = data.decode('utf-8')
    start = text.index('        include:\n') + len('        include:\n')
    end = text.index('    env:\n', start)
    section = text[start:end]
    pattern = r'          - shard: ([^\s]+)\n            target: ([^\s]+)\n'
    pairs = re.findall(pattern, section)
    if ''.join(f'          - shard: {s}\n            target: {t}\n' for s, t in pairs) != section:
        raise ValueError('unsupported matrix')
    if len(dict(pairs)) != len(pairs):
        raise ValueError('duplicate shard')
    return dict(pairs)


@functools.cache
def campaign_limits_at(ref):
    """Read the paired campaign's literal limits without executing its checker."""
    try:
        module = ast.parse(blob(ref, RUNTIME))
    except (SyntaxError, UnicodeError, subprocess.CalledProcessError) as error:
        raise ValueError('cannot read committed campaign limits') from error
    declarations = []
    for node in module.body:
        if not isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            continue
        targets = node.targets if isinstance(node, ast.Assign) else [node.target]
        for target in targets:
            if any(isinstance(name, ast.Name) and isinstance(name.ctx, ast.Store)
                   and name.id == 'CAMPAIGN_LIMITS' for name in ast.walk(target)):
                if not isinstance(target, ast.Name) or isinstance(node, ast.AugAssign):
                    raise ValueError('unsupported campaign limits assignment')
                declarations.append(node.value)
    if len(declarations) != 1 or not isinstance(declarations[0], ast.Dict):
        raise ValueError('expected one campaign limits dict')
    limits = {}
    for key, value in zip(declarations[0].keys, declarations[0].values):
        if (not isinstance(key, ast.Name) or key.id not in {'WORKFLOW', 'COMPANION_WORKFLOW'}
                or key.id in limits or not isinstance(value, ast.Constant) or type(value.value) is not int):
            raise ValueError('unsupported campaign limit')
        limits[key.id] = value.value
    if len(limits) != 2:
        raise ValueError('expected both campaign limits')
    return {WORKFLOW: limits['WORKFLOW'], COMPANION_WORKFLOW: limits['COMPANION_WORKFLOW']}


def has_companion2(ref):
    return bool(git('ls-tree', '--name-only', ref, '--', COMPANION2_WORKFLOW).strip())


def workflow_layout(ref, paired, limits=None):
    coordinator = workflow_matrix(blob(ref, WORKFLOW))
    if not paired:
        return coordinator
    companion = workflow_matrix(blob(ref, COMPANION_WORKFLOW))
    if limits is None:
        limits = CAMPAIGN_LIMITS
    if (not coordinator or not companion or coordinator.keys() & companion.keys()
            or len(coordinator) > limits[WORKFLOW]
            or len(companion) > limits[COMPANION_WORKFLOW]):
        raise ValueError('overlapping or oversized C5 campaign matrices')
    if not has_companion2(ref):
        return coordinator | companion
    companion2 = workflow_matrix(blob(ref, COMPANION2_WORKFLOW))
    if (not companion2 or len(companion2) > COMPANION2_LIMIT or companion2.keys() & (coordinator.keys() | companion.keys())
            or not companion2_template_matches(blob(ref, COMPANION_WORKFLOW), blob(ref, COMPANION2_WORKFLOW))):
        raise ValueError('overlapping or oversized C5 campaign matrices')
    return coordinator | companion | companion2


def project_closure(ref, names):
    projects = {TEST_PROJECT, 'src/Parchwell.Verifier/Parchwell.Verifier.csproj'}
    pending = list(projects)
    extra = set()
    while pending:
        project = pending.pop()
        root = ET.fromstring(blob(ref, project))
        if any('}' in node.tag for node in root.iter()):
            raise ValueError('unsupported namespaced project')
        directory = PurePosixPath(project).parent
        parents = {child: parent for parent in root.iter() for child in parent}
        for element in root.iter():
            if element.tag in {'Import', 'Choose'}:
                raise ValueError('unsupported project inclusion')
            if element.tag == 'ProjectReference':
                if set(element.attrib) != {'Include'}:
                    raise ValueError('unsupported project reference')
                include = element.attrib['Include']
                candidate = str((Path(str(directory)) / include).resolve().relative_to(REPO))
                if candidate not in names:
                    raise ValueError('missing referenced project')
                if candidate not in projects:
                    projects.add(candidate)
                    pending.append(candidate)
            if element.tag == 'Compile':
                include, remove = element.get('Include'), element.get('Remove')
                if (project == TEST_PROJECT and include is None and set(element.attrib) == {'Remove'}
                        and remove in (REMOVE, LEGACY_REMOVE)):
                    parent = parents[element]
                    if parent.attrib != {'Condition': "'$(ParchwellVerifierMutationOnly)' == 'true'"}:
                        raise ValueError('unsupported mutation exclusion condition')
                    continue
                if (project == TEST_PROJECT and include == FULL_SUITE_INCLUDE and remove is None
                        and set(element.attrib) == {'Include'}
                        and parents[element].attrib == {'Condition': FULL_SUITE_CONDITION}):
                    continue
                if project == TEST_PROJECT and include == '../fixtures/ProbeV2MockCluster.cs' and set(element.attrib) == {'Include', 'Link'}:
                    extra.add('tests/fixtures/ProbeV2MockCluster.cs')
                    continue
                raise ValueError('unsupported Compile inclusion')
            if element.tag in {'Content', 'None'} and 'Include' in element.attrib:
                include = element.attrib['Include']
                if project == TEST_PROJECT and include == '../fixtures/verifier-v1/**/*':
                    extra.update(p for p in names if p.startswith('tests/fixtures/verifier-v1/'))
                elif (project == TEST_PROJECT and element.tag == 'None' and include == 'xunit.runner.json'
                      and set(element.attrib) - {'Condition'} == {'Include', 'CopyToOutputDirectory'}
                      and element.get('Condition', XUNIT_RUNNER_CONDITION) == XUNIT_RUNNER_CONDITION
                      and element.get('CopyToOutputDirectory') == 'PreserveNewest'
                      and parents[element].attrib == {'Condition': "'$(ParchwellVerifierMutationOnly)' == 'true'"}):
                    candidate = 'tests/Parchwell.Verifier.Tests/xunit.runner.json'
                    if candidate not in names:
                        raise ValueError('missing content')
                    extra.add(candidate)
                elif include.startswith('../../scenarios/') and not any(c in include for c in '*$?'):
                    candidate = str((Path(str(directory)) / include).resolve().relative_to(REPO))
                    if candidate not in names:
                        raise ValueError('missing content')
                    extra.add(candidate)
                else:
                    raise ValueError('unsupported content inclusion')
    return projects, extra


def raw_unchanged(path, *refs):
    """True when every ref carries the same bytes of path, or the earlier refs carry the pre-875 bytes and the last ref
    carries the bytes that issue 875 reviewed (COMPANION2_SUPPORT_PINS). No other difference is admitted."""
    blobs = [blob(ref, path) for ref in refs]
    if len(set(blobs)) == 1:
        return True
    pin = COMPANION2_SUPPORT_PINS.get(path)
    sums = [digest(data) for data in blobs]
    return pin is not None and sums[-1] == pin[1] and all(value == pin[0] for value in sums[:-1])


def input_maps(ref, declared_targets=None):
    names = files(ref)
    projects, extra = project_closure(ref, names)
    declared_targets = workflow.TARGETS if declared_targets is None else declared_targets
    target_paths = {f'src/Parchwell.Verifier/{value[0]}' for value in declared_targets.values()}
    selected = set(projects) | extra | {'global.json', 'Directory.Build.props', 'Directory.Packages.props',
        '.config/dotnet-tools.json', 'docs/operations/a01-runtime-limits.json', RUNNER, WORKFLOW,
        'tests/Parchwell.Verifier.Tests/Mutation/c5_projection.py',
        'tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json'}
    # Companion workflow inputs are retained in input_maps solely so check() can inspect pre-issue-914 historical
    # commits (including --base origin/main during the migration and historical bridge tests).
    if COMPANION_WORKFLOW in names:
        selected.add(COMPANION_WORKFLOW)
    if CAMPAIGN_VALIDATOR in names:
        selected.add(CAMPAIGN_VALIDATOR)
    if COMPANION2_WORKFLOW in names:
        selected.add(COMPANION2_WORKFLOW)
    ancestors = {str(parent) for project in projects for parent in PurePosixPath(project).parents}
    selected.update(p for p in names if (PurePosixPath(p).name in ('Directory.Build.props', 'Directory.Build.targets', 'Directory.Packages.props') and str(PurePosixPath(p).parent) in ancestors) or re.fullmatch(r'(?:NuGet\.[Cc]onfig|global\.json|.*?/packages\.lock\.json)', p))
    selected.update(p for p in names if re.fullmatch(r'scenarios/profiles/[^/]+\.yaml', p))
    active_excluded = EXCLUDED if REMOVE.encode('ascii') in blob(ref, TEST_PROJECT) else LEGACY_EXCLUDED
    for project in projects:
        root = str(PurePosixPath(project).parent) + '/'
        for p in names:
            if not p.startswith(root):
                continue
            rel = p[len(root):]
            if (project == TEST_PROJECT and not rel.startswith(SHARED_MUTATION_EXCLUDED)
                    and any(rel == x or (x.endswith('/') and rel.startswith(x)) for x in active_excluded)):
                continue
            if p.endswith(('.cs', '.csproj', '.props', '.targets', '.resx')):
                selected.add(p)
    selected -= target_paths
    if not selected <= names:
        raise ValueError('missing input')
    if _batched(ref):
        # Read every input in one process; the `blob` calls below then find them kept.
        tree = _tree(ref)
        wanted = selected | {'src/Parchwell.Verifier/' + p for p, _ in declared_targets.values()}
        _read_blobs([tree[p][1] for p in sorted(wanted) if p in tree and tree[p][0] == 'blob'])
    result = {}
    for p in sorted(selected):
        data = blob(ref, p)
        if PurePosixPath(p).name in ('Directory.Build.props', 'Directory.Build.targets', 'Directory.Packages.props'):
            build_xml = ET.fromstring(data)
            if any('}' in node.tag for node in build_xml.iter()):
                raise ValueError('unsupported namespaced build input')
            if any(node.tag in {'Import', 'ImportGroup', 'Choose', 'Compile', 'Content', 'None', 'ProjectReference', 'Target'} for node in build_xml.iter()):
                raise ValueError('unsupported build inclusion')
        if p == RUNNER:
            data = execution_runner(data)
        elif p in CAMPAIGN_LIMITS or p == COMPANION2_WORKFLOW:
            data = execution_workflow(data)
        result[p] = digest(data)
    if campaign_validator_is_reviewed(ref, result):
        result[CAMPAIGN_VALIDATOR] = CAMPAIGN_VALIDATOR_BASE
    targets = {p: digest(blob(ref, 'src/Parchwell.Verifier/' + p)) for p, _ in declared_targets.values()}
    return result, targets


def campaign_validator_is_reviewed(ref, result):
    """True when the tree holds the one reviewed validator and nothing that runs it inside a shard job."""
    # The runner before issue 602 stays reviewed, so trees that predate the full-suite mode keep their recorded hash.
    # The runner at the C06 re-cut source (C06_S) is reviewed too, so a tree that descends from it keeps recording the
    # validator's base hash, as the #598 consumer runner does (issue 650, items/650/plan-c06-run.md 3C.7 M8b).
    reviewed_runners = (RUNNER_EXECUTION_PIN, SUITE_RUNNER_PAIR[0], CONSUMER_RUNNER_EXECUTION_SHA256,
                        *((C06_RUNNER_EXECUTION_SHA256,) if C06_RUNNER_EXECUTION_SHA256 else ()),
                        *((C04_RUNNER_EXECUTION_SHA256,) if C04_RUNNER_EXECUTION_SHA256 else ()),
                        *((C02_RUNNER_EXECUTION_SHA256,) if C02_RUNNER_EXECUTION_SHA256 else ()),
                        *((C07_RUNNER_EXECUTION_SHA256,) if C07_RUNNER_EXECUTION_SHA256 else ()),
                        *((C14_RUNNER_EXECUTION_SHA256,) if C14_RUNNER_EXECUTION_SHA256 else ()))
    if (result.get(CAMPAIGN_VALIDATOR) not in (CAMPAIGN_VALIDATOR_PIN, CAMPAIGN_VALIDATOR_COMPANION2_PIN)
            or result.get(RUNNER) not in reviewed_runners):
        return False
    companion = blob(ref, COMPANION_WORKFLOW).decode('utf-8')
    coordinator = blob(ref, WORKFLOW).decode('utf-8').partition('\n  aggregate:\n')[0]
    # A second companion's shard jobs must not run the validator either.
    companion2 = blob(ref, COMPANION2_WORKFLOW).decode('utf-8') if COMPANION2_WORKFLOW in result else ''
    return 'c5_campaign' not in companion and 'c5_campaign' not in coordinator and 'c5_campaign' not in companion2


# The initial live-qualification pilot's only approved incomplete native inventories.
# Decision: https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/474#issuecomment-6880732047
PROVISIONAL_TARGETS = {
    'Judge/B10FinalJudge.cs': ('cd88f482f9c93947e613ec4b13a34ff554331dfe8ebd9a3e400ed3bbb360d34a', '14111392757', '7c300f5fd0185d8952b4bfa5229432b829b4713f793a5b62ea7afd63cca4a709'),
    'Common/Phase/B10FinalProjectionCodec.cs': ('c92b0d32b3246a41ef4fc3b3f4607b3397161782c99c03d5774a1def895a1dc5', '14111558997', 'cfe9779a0ddaf62f8e9d43aa7ab8724904efd07f3a77a51e4c59f9d18633145e'),
    'VerifyRun/B10Final/B10FinalRepeatEvidence.cs': ('4e533dd7aa4205e0a5a121b94b9441af7438e5d878600a3b65dc6ad5f4edab68', '14111653842', '7d65fe2b27ee06585f1c6914e6ca363b376507b0dd1ee8f28f0700f2dcd663d6'),
}
# Canonical maps of shard ID to generated selection hash for the approved pilot.
PROVISIONAL_LAYOUT_HASHES = {
    'Common/Phase/B10FinalProjectionCodec.cs': '38b2a6d046381a2043a5b3502b242c832591ffaf415c10119ae2878234a8201e',
    'Judge/B10FinalJudge.cs': '0c197df0b6b6625ba5822425a08fac2b67436f8b83aa6744d5e9150d06c4a238',
    'VerifyRun/B10Final/B10FinalRepeatEvidence.cs': '844276e4b9f4d432c3ae298bdb0f3cf2ce42f4f41231ef781142518a2da473ee',
}
PROVISIONAL_TIMING_INPUTS_HASH = 'e15cd682a2731538bfde90aa333a9742bccb40e3db957f855d71a25a9e520463'
PROVISIONAL_STATUS = 'pending_native_report'
NUMERIC_FIELDS = ('main_mutants', 'main_work_seconds', 'parallelism', 'setup_seconds', 'isolated_seconds', 'estimated_seconds')


# Exact source-bound estimates and evidence for the six-tail batch.
SIX_TAIL_EVIDENCE = {'Judge/PhaseJudge.cs': (('https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43654777165 '
                          'artifact 14138923535',
                          '389cec813b0d324b4ffba490b5ea55d1cccd3bdd551f5e0fcf7222620187d03c',
                          '3c4df3d040f55356597f83f1cf460956adb49197'),
                         ('https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43654777165/job/132630810798',
                          '1e9329e34bdae6b2a2300797bd39ac7492d9af45bde4a70a5cfa5cf39f628d03',
                          '3c4df3d040f55356597f83f1cf460956adb49197'),
                         ('https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43654777165/job/132630811266',
                          '3e039e30be211496628da64570483e90202b66ff0c85de54056e895e82f05b58',
                          '3c4df3d040f55356597f83f1cf460956adb49197'),
                         ('https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43654777165/job/132630810948',
                          '9f3e7eb3a92de58caca63c5dbc484c2e47e063e63ed27ed78ccb6f577af5222a',
                          '3c4df3d040f55356597f83f1cf460956adb49197')),
 'Judge/B10FinalJudge.cs': (('https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43654777165 '
                             'artifact 14139008781',
                             'd0a8e484b1409ba7c7299eb62ab04077f71c40dc62765e89ff26409ad4acbb40',
                             '3c4df3d040f55356597f83f1cf460956adb49197'),
                            ('https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43654777165/job/132630822191',
                             '6a561ddbc53398d0972c75f3e71019aa497e17ee05b1bb3d49edd15591b0f455',
                             '3c4df3d040f55356597f83f1cf460956adb49197'),
                            ('https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43654777165/job/132630822187',
                             '15f719122b96c3888a3a6a258d42e7fc23d1a9f3fdb7361241ef53978db075c7',
                             '3c4df3d040f55356597f83f1cf460956adb49197'),
                            ('https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43654777165/job/132630822180',
                             'c3bd050aefe7b3a998431ef0f841c6a7445901c96b6d27a95ba3495824cbae19',
                             '3c4df3d040f55356597f83f1cf460956adb49197'),
                            ('https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43654777165/job/132630822192',
                             'bd2e53c44dd7582b3a8d81a19d5d6b4b96283afc96353240514f0c3902439034',
                             '3c4df3d040f55356597f83f1cf460956adb49197')),
 'VerifyRun/B10Final/B10FinalRepeatEvidence.cs': (('https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43654777165 '
                                                   'artifact 14138048823',
                                                   'c5291da1c660e87316e88c12342bb1d46ac2be373403e535e3df04c50ddfefdb',
                                                   '3c4df3d040f55356597f83f1cf460956adb49197'),
                                                  ('https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43654777165/job/132630817760',
                                                   '9ca53cc00fd4f42b89008cf2a374cb4606790c21ce4b0a6e956c2c2a64a096ee',
                                                   '3c4df3d040f55356597f83f1cf460956adb49197'),
                                                  ('https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43654777165/job/132630817798',
                                                   '2a278e14485f904b1f63cf018cb8c8353a0c2a6cd1c4d845a250adf9e1120865',
                                                   '3c4df3d040f55356597f83f1cf460956adb49197')),
 'Common/Phase/B10FinalProjectionCodec.cs': (('https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43654777165 '
                                              'artifact 14138414593',
                                              '9a08acea11d9c799899e0386e724cc808dff5df84769987bf085edc10e7828aa',
                                              '3c4df3d040f55356597f83f1cf460956adb49197'),
                                             ('https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43654777165 '
                                              'artifact 14139166517',
                                              '76c8085f61c5211b0c18612d1f4db38cd102c380fb10ccb05f5339828941e241',
                                              '3c4df3d040f55356597f83f1cf460956adb49197'),
                                             ('https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43654777165/job/132630822052',
                                              'a62be57ee9d9d5440c08fe0295ba785b220e62e9d4b63b33502dbd3b6e17b6cd',
                                              '3c4df3d040f55356597f83f1cf460956adb49197'),
                                             ('https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43654777165/job/132630822076',
                                              'dbfb0b202d1a145c91c8abba309f0833231e275b6f264b8fbc110e0193d9c1f0',
                                              '3c4df3d040f55356597f83f1cf460956adb49197'),
                                             ('https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43654777165/job/132630822104',
                                              '19fcc55f6c7a33d77adfc37b67b2dccdb92a21d0b3b63f9975152d8fa6c9d830',
                                              '3c4df3d040f55356597f83f1cf460956adb49197')),
 'VerifyRun/Input/B10PhaseRegistrationReader.cs': (('https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43654777165 '
                                                    'artifact 14138599172',
                                                    'cd138c63b78d4e4a9f218c61e1e3326cd798cc7214125e9fa8be21c52db40702',
                                                    '3c4df3d040f55356597f83f1cf460956adb49197'),
                                                   ('https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43654777165/job/132630813451',
                                                    'e1d3a5322cdf451b20f1f1ce95c7c3439d7110ea9f7f6147485ae4f30bb4b9de',
                                                    '3c4df3d040f55356597f83f1cf460956adb49197')),
 'VerifyRun/B10Final/B10FinalClassification.cs': (('https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43642679359 '
                                                   'artifact 14132628130',
                                                   'd9c0963089d092792a7381ac35c89154f522ab9a704d6c6a1758a6e973d9905f',
                                                   'ed79ae741a082f1cc55d753bb64dec5a74d5a49c'),
                                                  ('https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43642679359 '
                                                   'artifact 14132628130',
                                                   'd9c0963089d092792a7381ac35c89154f522ab9a704d6c6a1758a6e973d9905f',
                                                   'ed79ae741a082f1cc55d753bb64dec5a74d5a49c'),
                                                  ('https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43654777165/job/132630817843',
                                                   'a08a59167a86ffac8fc97a29fc2b6418f2afd5b3c502ae6b723c42d66c7eb65e',
                                                   '3c4df3d040f55356597f83f1cf460956adb49197'),
                                                  ('https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43654777165/job/132630817802',
                                                   '5b41f9f2742724704cdfce5d77bd68076b066665e1d57f39da00547834bdb6bd',
                                                   '3c4df3d040f55356597f83f1cf460956adb49197'),
                                                  ('https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43654777165/job/132630817823',
                                                   '132ec6e1a39ed2f1eb509426f6bad16f9a1464598df06c6bbf2184864979e12e',
                                                   '3c4df3d040f55356597f83f1cf460956adb49197'),
                                                  ('https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43654777165/job/132630817818',
                                                   '0a9b94e3f674599de1c0106896a90e201ee7eb3a540091845cf9e11d82b54bc7',
                                                   '3c4df3d040f55356597f83f1cf460956adb49197'),
                                                  ('https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43654777165/job/132630822035',
                                                   'c634f2873141dfdd4aaa484727fabdbcfb952f0dd63759a1ddfb5420f01d0a38',
                                                   '3c4df3d040f55356597f83f1cf460956adb49197'),
                                                  ('https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43654777165/job/132630822030',
                                                   '55681cf9eafee605f8c62984876e8c85ae63afeb60131fb8e9d1b9b412a04e0c',
                                                   '3c4df3d040f55356597f83f1cf460956adb49197'),
                                                  ('https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43654777165/job/132630822007',
                                                   '0267f4d32392987b7f36888ff1421f9812aa84e6c0ff5e267beef09f4b2074ff',
                                                   '3c4df3d040f55356597f83f1cf460956adb49197'),
                                                  ('https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43654777165/job/132630822073',
                                                   '2e9717318de2debdc21af404292220b6b517cac56d22e0b693f04a96c1ec7b5d',
                                                   '3c4df3d040f55356597f83f1cf460956adb49197'),
                                                  ('https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43654777165/job/132630822009',
                                                   'e0efa060d82972f92a45e8a2382e9469ee306fbbdf7a7f51645f939de08255c9',
                                                   '3c4df3d040f55356597f83f1cf460956adb49197')),
 'Common/Phase/B10FinalRegistrationReader.cs': (('https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43654777165 '
                                                 'artifact 14137399692',
                                                 '1c0c4967a8da432d8cb40a291aa6c0ca26e6b951c761941a121aa1ad8805d3f3',
                                                 '3c4df3d040f55356597f83f1cf460956adb49197'),
                                                ('https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43654777165/job/132630822078',
                                                 '0b60306d3a8b9b224047ca1c3270ce3fb61bdd0a127a49ea6cad4942028d3f47',
                                                 '3c4df3d040f55356597f83f1cf460956adb49197'),
                                                ('https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43654777165/job/132630822178',
                                                 '6c3ecc86cf6ef2c5eee1f187cd752f6f345d5164c630cfe756555afb9fd879de',
                                                 '3c4df3d040f55356597f83f1cf460956adb49197'),
                                                ('https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43654777165/job/132630822102',
                                                 'd57b950ce8c6c3fcfd4da096bec28c3db169e66929ac28ada2b65613889f9cc0',
                                                 '3c4df3d040f55356597f83f1cf460956adb49197'))}
SIX_TAIL_ESTIMATES = {'phase-p5': ('Judge/PhaseJudge.cs',
              '22c56f360af0ccab6123c471d7c092d588ca7547323a5415f606bee0368aa2f9',
              'b426dd705e84c23731afb72ad17cd0d3ee5835e3e719546e9b8853077c32340d'),
 'phase-p6': ('Judge/PhaseJudge.cs',
              '22c56f360af0ccab6123c471d7c092d588ca7547323a5415f606bee0368aa2f9',
              'ea29c6b9d02782598b76b1e3f4da3a5ccafe5e37debc55e37f69b6b6657a0d53'),
 'phase-crossing': ('Judge/PhaseJudge.cs',
                    '22c56f360af0ccab6123c471d7c092d588ca7547323a5415f606bee0368aa2f9',
                    '23935e63ee29d7438939b7c8990966cd2602f1aff032221ce07f7da0311380f5'),
 'b10-final-judge-p9': ('Judge/B10FinalJudge.cs',
                        'cd88f482f9c93947e613ec4b13a34ff554331dfe8ebd9a3e400ed3bbb360d34a',
                        'a0284b41a27b2f6bf7dbb8eedcf433eedb1312be9718b1507a80f6f171873de2'),
 'b10-final-judge-p10': ('Judge/B10FinalJudge.cs',
                         'cd88f482f9c93947e613ec4b13a34ff554331dfe8ebd9a3e400ed3bbb360d34a',
                         '0bd9cca2a5b9ea76c66f5193c488ad21f1804c7fb8746d7bbc90bcf506571cf4'),
 'b10-final-judge-p11': ('Judge/B10FinalJudge.cs',
                         'cd88f482f9c93947e613ec4b13a34ff554331dfe8ebd9a3e400ed3bbb360d34a',
                         '80974d326c841b1e06542560b44414a331c905fa60e5129139be2d47152babba'),
 'b10-final-judge-crossing': ('Judge/B10FinalJudge.cs',
                              'cd88f482f9c93947e613ec4b13a34ff554331dfe8ebd9a3e400ed3bbb360d34a',
                              '9636705d357d7e5eb6d8dc89b9c9aba5027dee1640158dc39fc3c399a64e1ff4'),
 'b10-final-repeat-evidence-p7': ('VerifyRun/B10Final/B10FinalRepeatEvidence.cs',
                                  '4e533dd7aa4205e0a5a121b94b9441af7438e5d878600a3b65dc6ad5f4edab68',
                                  '907ba1207533c228a3acc8256811b906682b2e1ede64ad7d5cf34aeb1e0a4585'),
 'b10-final-repeat-evidence-p8': ('VerifyRun/B10Final/B10FinalRepeatEvidence.cs',
                                  '4e533dd7aa4205e0a5a121b94b9441af7438e5d878600a3b65dc6ad5f4edab68',
                                  'b12f8961df3f582e87e31ed56f4bbb06b166f8bd77a9d23d03c6e6d99547d0f9'),
 'b10-final-repeat-evidence-crossing': ('VerifyRun/B10Final/B10FinalRepeatEvidence.cs',
                                        '4e533dd7aa4205e0a5a121b94b9441af7438e5d878600a3b65dc6ad5f4edab68',
                                        '4bd01a70d54ec4d134c5861cce43448267f796cac7cb6a6764c78eac9a378ed4'),
 'b10-final-projection-codec-p8': ('Common/Phase/B10FinalProjectionCodec.cs',
                                   'c92b0d32b3246a41ef4fc3b3f4607b3397161782c99c03d5774a1def895a1dc5',
                                   '9da4337e719518f23e3e56634867169b02ca97459e4b1ff715eed4fa2feaff6c'),
 'b10-final-projection-codec-p9': ('Common/Phase/B10FinalProjectionCodec.cs',
                                   'c92b0d32b3246a41ef4fc3b3f4607b3397161782c99c03d5774a1def895a1dc5',
                                   '30788b2d0094ecf8406b35af2a728f25e0bf470a5a84843f2262111f75a58b3d'),
 'b10-final-projection-codec-p11': ('Common/Phase/B10FinalProjectionCodec.cs',
                                    'c92b0d32b3246a41ef4fc3b3f4607b3397161782c99c03d5774a1def895a1dc5',
                                    '1e2fa28e3e4f026a2615fdf5a4489848871fa0e6e012e5004f89564acbbec06f'),
 'b10-final-projection-codec-p12': ('Common/Phase/B10FinalProjectionCodec.cs',
                                    'c92b0d32b3246a41ef4fc3b3f4607b3397161782c99c03d5774a1def895a1dc5',
                                    '7c6978d1471ed3360bce59ae4e328d53e87969ebb04f3a3684019902383192ab'),
 'b10-final-projection-codec-crossing': ('Common/Phase/B10FinalProjectionCodec.cs',
                                         'c92b0d32b3246a41ef4fc3b3f4607b3397161782c99c03d5774a1def895a1dc5',
                                         '5a02e4c75b9bfa4c0396726dd4e37b6ffdf5609c86e37f2c0549addf7e88e1e1'),
 'b10-phase-registrations-p1': ('VerifyRun/Input/B10PhaseRegistrationReader.cs',
                                'e73faee335b336fb7d06590fa6d0c7f22f0c188dbcce3495b673c839fbe1c5c0',
                                'f2c1d80f5c5914f19133b559ed76a7a4c9e3c3d7a67c21967791af0d824d4bcf'),
 'b10-phase-registrations-p2': ('VerifyRun/Input/B10PhaseRegistrationReader.cs',
                                'e73faee335b336fb7d06590fa6d0c7f22f0c188dbcce3495b673c839fbe1c5c0',
                                'cfe7d500d14703552891f88d5c3a041f9017694803f70680673ec0d0de3a7ec0'),
 'b10-phase-registrations-crossing': ('VerifyRun/Input/B10PhaseRegistrationReader.cs',
                                      'e73faee335b336fb7d06590fa6d0c7f22f0c188dbcce3495b673c839fbe1c5c0',
                                      '383f01545b1da8302edab349afe42f86b6788aeb96b6072e42ab61fe375b9f1f'),
 'b10-final-classification-p2': ('VerifyRun/B10Final/B10FinalClassification.cs',
                                 'ad710e8960395058a357a2a7e817cc2bc450524c0a82e3e97f73d9cef0f52957',
                                 '89c3213ef9464b72cd5e0df93b073f7c8bd37b3aaeefb772d3efe3d769966df7'),
 'b10-final-classification-p3': ('VerifyRun/B10Final/B10FinalClassification.cs',
                                 'ad710e8960395058a357a2a7e817cc2bc450524c0a82e3e97f73d9cef0f52957',
                                 '83e5b4ae448ee6be1888445505fe08e072e6875fb4ef17da034899c4b0a2f3ed'),
 'b10-final-classification-p20': ('VerifyRun/B10Final/B10FinalClassification.cs',
                                  'ad710e8960395058a357a2a7e817cc2bc450524c0a82e3e97f73d9cef0f52957',
                                  '9fee1914b1224dfdda749ed829d508ac1cbf268b5d1fa7e3f15945a399306018'),
 'b10-final-classification-p22': ('VerifyRun/B10Final/B10FinalClassification.cs',
                                  'ad710e8960395058a357a2a7e817cc2bc450524c0a82e3e97f73d9cef0f52957',
                                  'd50e303f28b1dc3cc4e5a5dc0131a24349194307ffd44b2f06449e18ff6d00d7'),
 'b10-final-registrations-p1': ('Common/Phase/B10FinalRegistrationReader.cs',
                                '7a28b10054c4620b8a84f0513244da2b96b89fbe748a157eb491bfcce6d755ba',
                                '8df19b04965238a04803b689993149fa917c769794289b33693e6aa0bedbe129')}
# These four owners use the later, same-run codec neighborhood evidence.
CODEC_NEIGHBOR = {
    'b10-final-projection-codec-p8': ((7493, 8585), (38, 2384, 2, 253.5, 210, 1656)),
    'b10-final-projection-codec-p9': ((8585, 9410), (40, 2861, 2, 253, 0, 1684)),
    'b10-final-projection-codec-p10': ((9410, 10482), (40, 2891, 2, 238.5, 0, 1684)),
    'b10-final-projection-codec-crossing': (None, (20, 281, 1, 394, 0, 675)),
}
CODEC_NEIGHBOR_EVIDENCE = (
    ('14142136390', '795083ceb93c9486e0f1044ffd278f656f2584d525689a3e59c82b93dfeeb22f'),
    ('14141193428', 'e1fb439e4798090794410baf0300058c05e020e878548dc760f49279e8be8539'),
    ('14142551423', 'a51445f3ceb325bcd9de1d80768076ff071bb3418ac86076c108ecc814f5cda1'),
)
for _shard in CODEC_NEIGHBOR:
    SIX_TAIL_ESTIMATES.pop(_shard, None)


def approved_codec_neighbor(path, record, shard, item, source):
    try:
        span, numbers = CODEC_NEIGHBOR[shard]
        return (path == CODEC_TARGET and digest(source) == PROVISIONAL_TARGETS[path][0]
                and item['timing_inputs_sha256'] == PROVISIONAL_TIMING_INPUTS_HASH
                and tuple(item[k] for k in NUMERIC_FIELDS) == numbers
                and (span is None or workflow.shard_span(shard, source) == span)
                and all(any(e['kind'] == 'hosted_complete'
                            and e['source_commit'] == '336f4e53f3f8329fae297c7438eef3e86df40120'
                            and e['locator'] == 'https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43663685095 artifact ' + artifact
                            and e['sha256'] == sha for e in record['evidence'])
                        for artifact, sha in CODEC_NEIGHBOR_EVIDENCE))
    except (KeyError, TypeError, ValueError):
        return False


SIX_TAIL_BINDINGS = {shard: (path, source, estimate, SIX_TAIL_EVIDENCE[path])
                     for shard, (path, source, estimate) in SIX_TAIL_ESTIMATES.items()}

def approved_six_tail(path, record, shard, item, source):
    try:
        target, source_hash, estimate_hash, evidence = SIX_TAIL_BINDINGS[shard]
        return (path == target and digest(source) == source_hash
                and digest(canonical(item)) == estimate_hash
                and all(any(e['kind'] == 'hosted_complete' and (e['locator'], e['sha256'], e['source_commit']) == required
                            for e in record['evidence']) for required in evidence))
    except (KeyError, TypeError, ValueError):
        return False

HISTORICAL_QUALIFICATION_COMMIT = '6c6ed9208b005df0ac51033f4cf2be687b0983b9'
HISTORICAL_QUALIFICATION_PATH = 'tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json'
HISTORICAL_QUALIFICATION_SHA256 = 'd8ba890476525bc058d062cc866f91205a22d3040140f32671a9a2c7eb1957e6'


def historical_qualification():
    data = blob(HISTORICAL_QUALIFICATION_COMMIT, HISTORICAL_QUALIFICATION_PATH)
    if digest(data) != HISTORICAL_QUALIFICATION_SHA256:
        raise ValueError('historical qualification mismatch')
    return strict_json(data)


def timing_evidence_shape(items):
    if not isinstance(items, dict):
        raise ValueError('invalid timing evidence')
    for shard, item in items.items():
        if not isinstance(shard, str) or not shard or not isinstance(item, dict):
            raise ValueError('invalid timing evidence')
        if item == {'kind': 'historical'}:
            continue
        if set(item) != {'kind', 'source_commit', 'artifact_sha256', 'timing_inputs_sha256',
                         'observed_workers', 'observed_seconds', 'method'} or item['kind'] != 'measured':
            raise ValueError('invalid timing evidence')
        if not isinstance(item['source_commit'], str) or not re.fullmatch(r'[0-9a-f]{40}', item['source_commit']):
            raise ValueError('invalid timing commit')
        if any(not isinstance(item[k], str) or not HEX.fullmatch(item[k]) for k in ('artifact_sha256', 'timing_inputs_sha256')):
            raise ValueError('invalid timing hash')
        if type(item['observed_workers']) is not int or item['observed_workers'] < 1:
            raise ValueError('invalid timing workers')
        if type(item['observed_seconds']) not in (int, float) or not 0 < item['observed_seconds'] <= sys.float_info.max or not math.isfinite(item['observed_seconds']):
            raise ValueError('invalid timing observation')
        if not isinstance(item['method'], str) or not item['method'].strip():
            raise ValueError('invalid timing method')


def has_shard_timing(shard, path, record, item, proof, baseline, prior_source_sha256=None):
    if proof is None:
        return False
    if proof['kind'] == 'historical':
        old = baseline.get('targets', {}).get(path, {})
        return (record['source_sha256'] == old.get('source_sha256')
                and record['evidence'] == old.get('evidence')
                and item == old.get('shards', {}).get(shard))
    workers = re.search(r'\bobserved_workers=([1-9][0-9]*)\b', item['basis'])
    if (proof['timing_inputs_sha256'] != item['timing_inputs_sha256']
            or not workers or proof['observed_workers'] != int(workers.group(1))):
        return False
    evidence = next((e for e in record['evidence'] if e['sha256'] == proof['artifact_sha256']
                     and e['source_commit'] == proof['source_commit']
                     and e['kind'] in {'hosted_complete', 'local_probe', 'partial_timing'}), None)
    if evidence is None:
        return False
    expected = (
        (record['source_sha256'], prior_source_sha256)
        if prior_source_sha256 is not None and proof['source_commit'] in PERTEST_MEASUREMENT_COMMITS
        else (record['source_sha256'],)
    )
    try:
        return digest(blob(proof['source_commit'], 'src/Parchwell.Verifier/' + path)) in expected
    except subprocess.CalledProcessError:
        return False


def provenance_shape(contexts):
    """Validate the complete measured maps and explicit current-input assessments."""
    if not isinstance(contexts, dict) or not contexts:
        raise ValueError('missing timing provenance')
    for binding, context in contexts.items():
        if not isinstance(binding, str) or not HEX.fullmatch(binding) or not isinstance(context, dict) or set(context) not in ({'shared_inputs', 'target_sources', 'assessments'}, {'shared_inputs', 'target_sources', 'assessments', 'source_commit'}):
            raise ValueError('invalid timing provenance')
        if 'source_commit' in context and (not isinstance(context['source_commit'], str) or not re.fullmatch(r'[0-9a-f]{40}', context['source_commit'])):
            raise ValueError('invalid provenance commit')
        for key in ('shared_inputs', 'target_sources'):
            mapping = context[key]
            if not isinstance(mapping, dict) or any(not isinstance(p, str) or not p or not isinstance(h, str) or not HEX.fullmatch(h) for p, h in mapping.items()):
                raise ValueError('invalid measured inputs')
        assessments = context['assessments']
        if not isinstance(assessments, dict) or set(assessments) != {'shared_inputs', 'target_sources'}:
            raise ValueError('invalid assessments')
        for changes in assessments.values():
            if not isinstance(changes, dict):
                raise ValueError('invalid assessments')
            for path, item in changes.items():
                if not isinstance(path, str) or not path or not isinstance(item, dict) or set(item) != {'current_sha256', 'basis'}:
                    raise ValueError('invalid assessment')
                current = item['current_sha256']
                if current is not None and (not isinstance(current, str) or not HEX.fullmatch(current)):
                    raise ValueError('invalid assessment hash')
                if not isinstance(item['basis'], list) or not item['basis'] or any(not isinstance(b, str) or not b.strip() for b in item['basis']):
                    raise ValueError('invalid assessment basis')
        measured = {k: context[k] for k in ('shared_inputs', 'target_sources')}
        if digest(canonical(measured)) != binding:
            raise ValueError('timing provenance hash mismatch')


def evidence_matches_target(path, record):
    """At least one timing or geometry record must name a commit containing this source."""
    for evidence in record['evidence']:
        commit = evidence['source_commit']
        if evidence['kind'] not in {'hosted_complete', 'local_probe', 'partial_timing'} or not re.fullmatch(r'[0-9a-f]{40}', commit):
            continue
        try:
            if digest(blob(commit, 'src/Parchwell.Verifier/' + path)) == record['source_sha256']:
                return True
        except subprocess.CalledProcessError:
            continue
    return False


COHORT_LITERAL_NAMES = {'COHORT_BOOTSTRAP_SPANS', 'COHORT_SOURCE_SHA256',
                        'COHORT_INVENTORY_SHA256', 'COHORT_COORDINATES'}
CONFIG_PATH = 'tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json'
# K02 rule (see K02_S): the runner, workflow and configuration hashes at K02_S.
K02_SHARED_PINS = {
    RUNNER: '624bc45441444df23e0406c2d1831e3faa3ab35ef40170150549984a8f9150bb',
    WORKFLOW: '26d438de31b1cb7a3de474f5c2d7c0d35b642e43403c27a678f6b0f3bfe7c582',
    CONFIG_PATH: 'a41ab5c9036ece0195313a4d8e7d4c8d8df6455214c12056bff83a33e8dacc22',
}
# K03 rule (see K03_S): the runner, workflow and configuration hashes at K03_S.
K03_SHARED_PINS = {
    RUNNER: '0e368a2b4885e15e552f7ab12cbf93dc4f96da90955f1f6acf88c74740f8023b',
    WORKFLOW: '26d438de31b1cb7a3de474f5c2d7c0d35b642e43403c27a678f6b0f3bfe7c582',
    CONFIG_PATH: '00afc6be4c9b4e8161bdfd57024888d0729faebbf2b51dfbbeae7b34061a49d0',
}
# K03P rule (see K03P_S): the runner, workflow and configuration hashes at K03P_S.
K03P_SHARED_PINS = {
    RUNNER: '0e368a2b4885e15e552f7ab12cbf93dc4f96da90955f1f6acf88c74740f8023b',
    WORKFLOW: '26d438de31b1cb7a3de474f5c2d7c0d35b642e43403c27a678f6b0f3bfe7c582',
    CONFIG_PATH: 'c7e79803400b3daea81e209629a64f1ef66c450549f7368d518299816d9e25e7',
}
# K04 rule (see K04_S): the runner, workflow and configuration hashes at K04_S.
K04_SHARED_PINS = {
    RUNNER: 'eee0d13a453856caba3cba665ad1138b8bd93e522bd512c9e488a390e0d6d93a',
    WORKFLOW: '26d438de31b1cb7a3de474f5c2d7c0d35b642e43403c27a678f6b0f3bfe7c582',
    CONFIG_PATH: '1184269e824dac41bbf8244301ee62b5ae523317212fad0529cf2a6c7528aea1',
}
# K03H rule (see K03H_S): the runner, workflow and configuration hashes at K03H_S.
K03H_SHARED_PINS = {
    RUNNER: 'eee0d13a453856caba3cba665ad1138b8bd93e522bd512c9e488a390e0d6d93a',
    WORKFLOW: '26d438de31b1cb7a3de474f5c2d7c0d35b642e43403c27a678f6b0f3bfe7c582',
    CONFIG_PATH: '1184269e824dac41bbf8244301ee62b5ae523317212fad0529cf2a6c7528aea1',
}
# C09 rule (see C09_S): the runner, workflow and configuration hashes at C09_S.
C09_SHARED_PINS = {
    RUNNER: 'a824b9e787e3d530064b9cbc66518990ff090aedfafc258c44269faa0a54a401',
    WORKFLOW: '26d438de31b1cb7a3de474f5c2d7c0d35b642e43403c27a678f6b0f3bfe7c582',
    CONFIG_PATH: '60315d01008d31337092d03bbe36e03a5f34a4891f1224895dafc45b804b40bf',
}
# A05/A06 rule (see A05A06_S): the runner, workflow and configuration hashes at A05A06_S.
A05A06_SHARED_PINS = {
    RUNNER: 'a824b9e787e3d530064b9cbc66518990ff090aedfafc258c44269faa0a54a401',
    WORKFLOW: '26d438de31b1cb7a3de474f5c2d7c0d35b642e43403c27a678f6b0f3bfe7c582',
    CONFIG_PATH: '60315d01008d31337092d03bbe36e03a5f34a4891f1224895dafc45b804b40bf',
}
RUNNER_REFERENCE_COMMIT = '1e38605cceaf14c92ec9157e8eead43eedbf3a8d'
# Reviewed transition for the retained owners in issue 494. These digests
# exclude only the literal cuts/target tables and matrix rows.
CAPACITY_BASELINE = '0f41390beadfbec7d0f7d7819bbd834744ca85df'
CAPACITY_BASELINE_RUNNER = 'd4b1fb55e3e7dce9294d3914dc0c77f5b2cddc46c25132043eb9383025f1ee50'
CAPACITY_EXECUTION = {
    RUNNER: '66e6263885576b8b6c1078b935247b859dc00791d214a21c2fd1d989ab7a5933',
    WORKFLOW: 'cda07e2545340ade8d658ccfcce1ae65a472c97690c35186ab5f804712a46569',
    COMPANION_WORKFLOW: '1fade2b54ce8b20ed963ba5ebc5ff8cd0e6315f67b402cb46b1bfe695ffbebfb',
    CAMPAIGN_VALIDATOR: '1422960e78372e5ab3c0e605c161816434627cb20baab47cda43b703fef7d9e0',
}
FOLLOWUP_BASELINE = 'd28b1fc49ca53e48259101701d0fbb7e3271a0c5'
FOLLOWUP_EXECUTION = {
    **CAPACITY_EXECUTION,
    RUNNER: '9ba2b444dcd5e3c06e2e24bb2fe6b1bc6e6dcd67f9e7eaa3ad57c9047d9817b9',
}
TYPED_COHORTS = {
    'RESULT_CODEC_COHORT': ('verifier-result-codec-p2', range(4093, 4103), {'4093', '4098'}),
    'RESULT_CODEC_P4_COHORT': ('verifier-result-codec-p4', range(4110, 4120), {'4110', '4115'}),
    'CONSUMER_PHASE_EVIDENCE_P1_COHORT': ('consumer-phase-evidence-p1', range(7948, 7963), {'7948', '7956'}),
    'CONSUMER_PHASE_EVIDENCE_P2_COHORT': ('consumer-phase-evidence-p2', range(7963, 7976), {'7963', '7970'}),
}
# The ownership a runner at the C06 re-cut source declares for the same typed cohorts. A runner follows one whole
# table, either the one above (every runner up to the #598 consumer sizing source S4) or this one, never a mixture,
# so every older runner stays parseable (issue 650, items/650/plan-c06-run.md 3C.7 M8b).
TYPED_COHORTS_S = {
    **TYPED_COHORTS,
    'CONSUMER_PHASE_EVIDENCE_P1_COHORT': ('consumer-phase-evidence-p1', range(7991, 8007), {'7991', '7999'}),
    'CONSUMER_PHASE_EVIDENCE_P2_COHORT': ('consumer-phase-evidence-p2', range(8007, 8022), {'8007', '8015'}),
    # The third consumer phase evidence cohort exists only from the re-cut source, so only this table holds it.
    'CONSUMER_PHASE_EVIDENCE_P3_COHORT': ('consumer-phase-evidence-p3', range(8022, 8031), {'8022', '8027'}),
}
TYPED_COHORT_TABLES = (TYPED_COHORTS, TYPED_COHORTS_S)
# Every name a runner may declare as a typed cohort, whichever table it follows.
TYPED_COHORT_NAMES = frozenset(name for table in TYPED_COHORT_TABLES for name in table)


def c07_cohort_keys(owner):
    """The bootstrap keys (str(a), str(b), str(c)) that the C07 pins give a three-cohort group, in order, or None while unset."""
    pin, bounds = C07_COHORT_PINS.get(owner), C07_COHORT_RANGES.get(owner)
    if (not isinstance(pin, tuple) or len(pin) != 2 or not isinstance(bounds, tuple) or len(bounds) != 2
            or any(type(n) is not int for n in (*pin, *bounds)) or not bounds[0] < pin[0] < pin[1] < bounds[1]):
        return None
    return (str(bounds[0]), str(pin[0]), str(pin[1]))


def c07_typed_cohorts():
    """The ownership table of the runner at C07_S (3D.7 K3.6): that of the C06 re-cut, with the three keys of K3.4 for -p1 and -p2.

    None while a pin is unset, so that no runner with a three-key bootstrap is parseable then.
    """
    table = dict(TYPED_COHORTS_S)
    for name, owner in C07_COHORT_LITERAL_OWNERS.items():
        keys = c07_cohort_keys(owner)
        if keys is None:
            return None
        table[name] = (owner, TYPED_COHORTS_S[name][1], set(keys))
    return table


def c07_runner_pinned(data):
    """True when C07_RUNNER_EXECUTION_SHA256 is set and `data` is the runner it names (the runner at C07_S, K3.6)."""
    if C07_RUNNER_EXECUTION_SHA256 is None:
        return False
    try:
        return digest(execution_runner(data)) == C07_RUNNER_EXECUTION_SHA256
    except (ValueError, SyntaxError, UnicodeError):
        return False


def runner_literals(data, legacy=False, mask_names=None, c07=False):
    """Extract only reviewed literal declarations, retaining every other byte of runner code.

    With `c07` the ownership table of the runner at C07_S (3D.7 K3.6) is accepted as well, once the C07 pins are set.
    """
    tree = ast.parse(data.decode('utf-8'))
    names = ({'COHORT_BOOTSTRAP_SPANS'} if legacy else COHORT_LITERAL_NAMES) | {'TARGETS', 'PRIMARY_CUTS'}
    assignments = {}
    codecs = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and node.targets[0].id in names:
            name = node.targets[0].id
            if name in assignments:
                raise ValueError('duplicate runner declaration')
            assignments[name] = node
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id in TYPED_COHORT_NAMES:
            name = node.target.id
            if (name in codecs or not isinstance(node.annotation, ast.Name)
                    or node.annotation.id != 'CohortDefinition' or node.value is None):
                raise ValueError('invalid typed cohort declaration')
            codecs[name] = node
    if set(assignments) != names:
        raise ValueError('missing runner declaration')
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)) and node.id in names:
            if not any(node is assignment.targets[0] for assignment in assignments.values()):
                raise ValueError('runner declaration rebound')
        if (isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del))
                and node.id in TYPED_COHORT_NAMES
                and (node.id not in codecs or node is not codecs[node.id].target)):
            raise ValueError('typed cohort declaration rebound')
    values = {name: ast.literal_eval(node.value) for name, node in assignments.items()}
    declared = {}
    for name, codec in codecs.items():
        # literal_eval accepts duplicate keys, including in nested dictionaries.
        for node in ast.walk(codec.value):
            if isinstance(node, ast.Dict):
                keys = [ast.literal_eval(key) for key in node.keys]
                if len(keys) != len(set(keys)):
                    raise ValueError('duplicate typed cohort key')
        declaration = ast.literal_eval(codec.value)
        if (not isinstance(declaration, dict)
                or set(declaration) != {'source_sha256', 'inventory_sha256', 'bootstrap', 'identities'}
                or any(not isinstance(declaration[key], str) or not HEX.fullmatch(declaration[key])
                       for key in ('source_sha256', 'inventory_sha256'))):
            raise ValueError('invalid typed cohort declaration')
        identities, bootstrap = declaration['identities'], declaration['bootstrap']
        if not isinstance(identities, dict) or not isinstance(bootstrap, dict):
            raise ValueError('invalid typed cohort ownership')
        declared[name] = (set(identities), set(bootstrap))
        def valid_span(span):
            return (isinstance(span, tuple) and len(span) == 2
                    and all(type(n) is int and n >= 0 for n in span) and span[0] < span[1])
        if any(not isinstance(item, tuple) or len(item) != 2 or not valid_span(item[0])
               or not isinstance(item[1], tuple) or any(not valid_span(span) for span in item[1])
               for item in bootstrap.values()):
            raise ValueError('invalid typed cohort bootstrap')
        for identity in identities.values():
            if (not isinstance(identity, dict) or set(identity) != {'mutatorName', 'replacement', 'location', 'static'}
                    or not isinstance(identity['mutatorName'], str) or not identity['mutatorName']
                    or not isinstance(identity['replacement'], str) or identity['static'] is not True
                    or not isinstance(identity['location'], dict) or set(identity['location']) != {'start', 'end'}):
                raise ValueError('invalid typed cohort identity')
            for point in identity['location'].values():
                if (not isinstance(point, dict) or set(point) != {'line', 'column'}
                        or any(type(n) is not int or n < 1 for n in point.values())):
                    raise ValueError('invalid typed cohort location')
        values[name] = declaration
    tables_allowed = TYPED_COHORT_TABLES + ((c07_typed_cohorts(),) if c07 and c07_typed_cohorts() is not None else ())
    if codecs and not any(
            all(name in table and declared[name] == (set(map(str, table[name][1])), table[name][2]) for name in codecs)
            for table in tables_allowed):
        raise ValueError('invalid typed cohort ownership')
    targets, cuts = values['TARGETS'], values['PRIMARY_CUTS']
    if (not isinstance(targets, dict) or not targets or any(
            not isinstance(k, str) or not k or not isinstance(v, tuple) or len(v) != 2
            or not isinstance(v[0], str) or not v[0] or type(v[1]) is not int or v[1] < 1
            for k, v in targets.items()) or len({v[0] for v in targets.values()}) != len(targets)):
        raise ValueError('invalid target table')
    if (not isinstance(cuts, dict) or any(k not in targets or not isinstance(v, tuple)
            or any(type(n) is not int or n <= 0 for n in v) for k, v in cuts.items())):
        raise ValueError('invalid cuts table')
    spans = values['COHORT_BOOTSTRAP_SPANS']
    if (not isinstance(spans, dict) or not spans or any(
            not isinstance(k, str) or not k.isdigit() or not isinstance(v, tuple) or len(v) != 2
            or any(type(n) is not int or n < 0 for n in v) or v[0] >= v[1] for k, v in spans.items())):
        raise ValueError('invalid cohort declarations')
    coordinates = values.get('COHORT_COORDINATES')
    if not legacy and (not isinstance(coordinates, tuple) or not coordinates or any(
                not isinstance(v, tuple) or len(v) != 4 or any(type(n) is not int or n < 0 for n in v)
                for v in coordinates)
            or any(not isinstance(values[k], str) or not HEX.fullmatch(values[k])
                   for k in ('COHORT_SOURCE_SHA256', 'COHORT_INVENTORY_SHA256'))):
        raise ValueError('invalid cohort declarations')
    # literal_eval normally accepts duplicate dict keys; reject them before masking.
    for name in ('TARGETS', 'PRIMARY_CUTS', 'COHORT_BOOTSTRAP_SPANS'):
        node = assignments[name].value
        if not isinstance(node, ast.Dict) or len(node.keys) != len(values[name]):
            raise ValueError('duplicate literal key')
    lines = data.splitlines(keepends=True)
    offsets = [0]
    for line in lines:
        offsets.append(offsets[-1] + len(line))
    masked = data
    edits = []
    for name, node in assignments.items():
        if mask_names is not None and name not in mask_names:
            continue
        value = node.value
        edits.append((offsets[value.lineno - 1] + value.col_offset,
                      offsets[value.end_lineno - 1] + value.end_col_offset))
    for start, end in sorted(edits, reverse=True):
        masked = masked[:start] + b'None' + masked[end:]
    return values, masked


def committed_physical_owners(declarations, matrix):
    """Reconstruct the committed physical mapping and require exact matrix coverage."""
    parts = workflow.build_parts(declarations['TARGETS'], declarations['PRIMARY_CUTS'])
    cohorts = {}
    for index in range(1, 4):
        owner = f'b10-final-projection-codec-p{index}'
        cohorts[owner] = tuple(f'{owner}-{suffix}' for suffix in ('a', 'b'))
    for table in TYPED_COHORT_TABLES:
        for declaration, (owner, _, _) in table.items():
            if declaration in declarations:
                cohorts[owner] = (f'{owner}-a', f'{owner}-b')
    # 3D.7 K3.6: only a declaration whose bootstrap names the three keys of K3.4 owns a third physical cohort.
    for declaration, owner in C07_COHORT_LITERAL_OWNERS.items():
        keys = c07_cohort_keys(owner)
        if (keys is not None and declaration in declarations
                and list(declarations[declaration]['bootstrap']) == list(keys)):
            cohorts[owner] = (f'{owner}-a', f'{owner}-b', f'{owner}-c')
    result = {}
    for name, part in parts.items():
        for physical in cohorts.get(name, (name,)):
            if physical in result:
                raise ValueError('duplicate physical owner')
            result[physical] = (declarations['TARGETS'][part[0]][0], part)
    if not isinstance(matrix, dict) or matrix != {name: value[0] for name, value in result.items()}:
        raise ValueError('committed matrix ownership mismatch')
    return result


class DuplicateJSONKey(ValueError):
    def __init__(self, key):
        super().__init__('duplicate JSON key')
        self.key = key


def strict_json(data):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise DuplicateJSONKey(key)
            result[key] = value
        return result
    return json.loads(data, object_pairs_hook=unique,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError('nonfinite JSON')))


@functools.cache
def proof_tree(ref):
    if not re.fullmatch(r'[0-9a-f]{40}', ref) or git('cat-file', '-t', ref).strip() != b'commit':
        raise ValueError('proof source is not a commit')
    data = blob(ref, RUNNER)
    legacy = digest(execution_runner(data)) == RUNNER_TIMING_PAIR[0]
    c07 = (ref in pertest_measurement_commits(ref) or k02_runner_pinned(data)
           or digest(execution_runner(data)) in (PERTEST_MIGRATION_SHARED_PINS[RUNNER], *PERTEST_PRIOR_RUNNER_PINS)
           or c07_runner_pinned(data) or c14_runner_pinned(data))
    declarations, code = runner_literals(data, legacy=legacy, c07=c07)
    maps = input_maps(ref, declarations['TARGETS'])
    paired = COMPANION_WORKFLOW in maps[0]
    return (declarations, code, maps, strict_json(blob(ref, CONFIG_PATH)),
            workflow_layout(ref, paired, campaign_limits_at(ref) if paired else None))


def same_timing_layout(reference, current):
    """Match execution and target inputs while leaving renewable inputs to v2 assessments."""
    old_shared, old_targets = reference[2]
    new_shared, new_targets = current[2]
    def same_or_pinned(path):
        before, after = old_shared.get(path), new_shared.get(path)
        return before == after or (before, after) in SUITE_PAIRS.get(path, ())
    runner_pinned = (old_shared.get(RUNNER), new_shared.get(RUNNER)) == SUITE_RUNNER_PAIR
    return (reference[0] == current[0] and (reference[1] == current[1] or runner_pinned)
            and reference[3:] == current[3:]
            and old_targets == new_targets
            and all(same_or_pinned(path) for path in NON_RENEWABLE))


def selector_ast(data):
    """Selector and ownership construction, including their module-level constants."""
    body = ast.parse(data.decode('utf-8')).body
    def position(name, kind):
        matches = [i for i, node in enumerate(body) if
                   (isinstance(node, ast.FunctionDef) and kind == 'function' and node.name == name)
                   or (isinstance(node, ast.Assign) and kind == 'assignment' and len(node.targets) == 1
                       and isinstance(node.targets[0], ast.Name) and node.targets[0].id == name)]
        if len(matches) != 1:
            raise ValueError('unsupported selector declarations')
        return matches[0]
    start = position('build_parts', 'function')
    end = position('BASE_CONFIG', 'assignment')
    first = position('target_text', 'function')
    last = position('isolated_config', 'function')
    if not start <= end < first <= last:
        raise ValueError('unsupported selector order')
    return ast.dump(ast.Module(body=body[start:end + 1] + body[first:last + 1], type_ignores=[]),
                    include_attributes=False)


def legacy_runner_bridge(commit, old, new_code):
    """Compose the separately approved exact runner transition with the data comparison."""
    old_data = blob(commit, RUNNER)
    reference_data = blob(RUNNER_REFERENCE_COMMIT, RUNNER)
    if (digest(execution_runner(old_data)) != RUNNER_TIMING_PAIR[0]
            or digest(execution_runner(reference_data)) != RUNNER_TIMING_PAIR[1]
            or selector_ast(old_data) != selector_ast(reference_data)):
        return None
    reference, reference_code = runner_literals(reference_data)
    if (reference_code != new_code
            or old['COHORT_BOOTSTRAP_SPANS'] != reference['COHORT_BOOTSTRAP_SPANS']):
        return None
    return reference


def same_selection(old, old_matrix, new, new_matrix, owner, shard):
    old_physical = committed_physical_owners(old, old_matrix)
    new_physical = committed_physical_owners(new, new_matrix)
    selection = new_physical.get(shard)
    if selection is None or selection[0] != owner or old_physical.get(shard) != selection:
        return False
    key = selection[1][0]
    return (old['TARGETS'][key] == new['TARGETS'][key]
            and old['PRIMARY_CUTS'].get(key) == new['PRIMARY_CUTS'].get(key))


def selected_invocation(declarations, matrix, shard):
    """Describe the bounds passed to one physical owner by the pinned runner."""
    physical = committed_physical_owners(declarations, matrix).get(shard)
    if physical is None:
        return None
    target, (key, index, count) = physical
    cuts = declarations['PRIMARY_CUTS'].get(key)
    if cuts is None:
        return target, key, 'member', index, count
    bounds = (0, *cuts, workflow.SPAN_END)
    if len(bounds) != count or any(left >= right for left, right in zip(bounds, bounds[1:])):
        raise ValueError('invalid committed span layout')
    if index == count:
        return target, key, 'crossing', cuts
    return target, key, 'primary', bounds[index - 1:index + 1]


PAIRED_TAIL_PRIOR = 'b31928a2ed22a634e8e1a66edb953311eaa9ca87'
PAIRED_TAIL_SOURCE = '3c65a2fa52f16378c3815159cd07f8237e3346bf'
PAIRED_TAIL_COUNTS = {'verifier-result-codec': 17, 'b10-final-judge': 13, 'b10-final-projection-codec': 13}

PAIRED_RECOVERY_SOURCE = '4275b634f14c1f81fcfe91dfcd7deb260a0c8a7f'
PAIRED_RECOVERY_CHANGED = frozenset({
    'b10-final-judge-crossing',
    'b10-final-judge-p1',
    'b10-final-judge-p2',
    'b10-final-judge-p3',
    'b10-final-judge-p4',
    'b10-final-projection-codec-crossing',
    'b10-final-projection-codec-p5',
    'b10-final-projection-codec-p6',
    'b10-final-projection-codec-p7',
    'b10-final-projection-codec-p8',
    'b10-final-projection-codec-p9',
    'verifier-result-codec-crossing',
    'verifier-result-codec-p18',
    'verifier-result-codec-p19',
    'verifier-result-codec-p20',
    'verifier-result-codec-p21',
    'verifier-result-codec-p22',
    'verifier-result-codec-p23',
})
# Receipt archive hashes and observed durations from the 25 completed, unchanged R3 jobs.
PAIRED_RECOVERY_RETAINED = {
    'b10-final-judge-p10': ('58719f95be11905c33f5ee3037f7f90179cca9d639a0d3c8621e8cc79c5c4363', 1935.7651908799999, 44, 1937),
    'b10-final-judge-p11': ('082b5c913f584ca571cd4745f7b17e12796030d764a351e09ec4e2f98065f942', 1778.520286444, 43, 1780),
    'b10-final-judge-p12': ('3cc07f1b8c6fcd547a18b9adf2d0677f9e9b8e79c529cc06bcab92e2a9853d5f', 2507.719754026, 58, 2509),
    'b10-final-judge-p5': ('67af9be26618825da0d9c85f4a290316f1aac3cb1de0a67690db7cc92b733c46', 2151.477483571, 50, 2153),
    'b10-final-judge-p6': ('c25cc6258b2d24cd7fdd215580550cf169a251e6ac932061c464f04086e0f985', 1710.121628492, 55, 1711),
    'b10-final-judge-p7': ('9db0b00972930e222ed1cb2382b721a19f9e6b68c4a1291397ed55cc1467a832', 1530.6311089350002, 56, 1532),
    'b10-final-judge-p8': ('3929baed27a339394a0b55afaa44548c08f9dc6488fedd0520605faf8d41adec', 2182.930586415, 50, 2184),
    'b10-final-judge-p9': ('d3e4ff88956ef1ed6284c32d5892daf719274fa40f05462ae89452be40161a4e', 1180.904350457, 44, 1182),
    'b10-final-projection-codec-p10': ('4049f0160671d84589c9b2b1841db3738916acd6e32fe2256c5465d593ced6fb', 1564.589691557, 44, 1566),
    'b10-final-projection-codec-p11': ('4e6ca98258589b01d0a9575440cb5d4790a950108857deb2b405eef6da013b16', 2068.549000637, 47, 2070),
    'b10-final-projection-codec-p12': ('b0acf4d2731e133579a8290fc74bc3e991d09b56b183f996b7a71154f47d6e47', 1278.426747581, 46, 1279),
    'b10-final-projection-codec-p13': ('9b4fe9c91cde5d9a3b017c6129681dc8f7a1af265a1fc50cc7719cf0da74b235', 2009.4777907540001, 47, 2011),
    'b10-final-projection-codec-p14': ('f46fc181c617909a3fe2c74fc0911d8d8dfa62b9fdeaff8232a23b1d73c5d8bf', 2072.841255362, 60, 2074),
    'b10-final-projection-codec-p15': ('19a240f2b8d2e7b9bbaecf3addc44eb334bd9a5de6ff7431372f7d0d31ed0d72', 2137.536345279, 48, 2138),
    'b10-final-projection-codec-p4': ('f79f6dcd792c280e7521ebffd316996a08cdf86b3cd7a1ff9711eb5aeaec4b7e', 2300.582122063, 55, 2302),
    'verifier-result-codec-p10': ('fdf34139ebe69be1d4938f9b519d308b001c859c248669e5a4697247760c3246', 1373.559332149, 70, 1374),
    'verifier-result-codec-p11': ('709dd0529b9aa4179b7f6bc18a21b3ed4d67d0fa83960466059901760ecf6395', 1997.400871458, 64, 1998),
    'verifier-result-codec-p12': ('e594ac1b9a97d0247c85e1bf327a0241ae0d76e0080215d80e147a0fa49698df', 2315.3619691119998, 53, 2316),
    'verifier-result-codec-p13': ('905d9a450a13eec1d33249457fe898cf80c2ba30ba7206b443df2989be54032d', 2004.812414428, 56, 2006),
    'verifier-result-codec-p14': ('9950eaad8f091c699b663e5af186e70e9021113748ad0ad80e55aed679b075d6', 2304.787644521, 52, 2306),
    'verifier-result-codec-p24': ('89c5159134ccae2488f8608f0b40e321e2634a63075e87e3e008742660b24e53', 2450.6672467020003, 73, 2451),
    'verifier-result-codec-p25': ('df5c7a9a8b88c31c4963b51c7258c082dd969999a30c1d0b73759b2632eb4ede', 2246.865985225, 54, 2248),
    'verifier-result-codec-p26': ('5d4fe56e695627b54bf38427db78bcdc9f82d23f6a04d25d961b602ff285c2e4', 2604.3595174330003, 70, 2605),
    'verifier-result-codec-p8': ('697b48d6041e8ab0cd8167cc4ba2142939cee74c735e95933e2e9b8d7eddf19d', 1658.803118783, 54, 1659),
    'verifier-result-codec-p9': ('2d40c34a422daa5daf0a52bbef7716693222fb2b9d43d7d2bf6c632bc52d0c43', 2556.626934938, 67, 2557),
}


@functools.lru_cache(maxsize=4)
def paired_tail_changes(head):
    """Find changed invocations only on the reviewed paired-run tail layout."""
    if not head:
        return frozenset()
    try:
        git('merge-base', '--is-ancestor', PAIRED_TAIL_SOURCE, head)
        prior = proof_tree(PAIRED_TAIL_PRIOR)
        measured = proof_tree(PAIRED_TAIL_SOURCE)
        if not same_timing_layout(measured, proof_tree(head)) or prior[1:] != measured[1:]:
            return frozenset()
        old, new = prior[0], measured[0]
        cuts = dict(old['PRIMARY_CUTS'])
        for target in PAIRED_TAIL_COUNTS:
            if len(cuts[target]) != len(new['PRIMARY_CUTS'][target]):
                return frozenset()
            cuts[target] = new['PRIMARY_CUTS'][target]
        if new != {**old, 'PRIMARY_CUTS': cuts} or any(
                workflow_matrix(blob(head, path)) != workflow_matrix(blob(PAIRED_TAIL_PRIOR, path))
                for path in CAMPAIGN_LIMITS):
            return frozenset()
        matrix = measured[4]
        changed = frozenset(shard for shard in matrix
                            if selected_invocation(old, matrix, shard) != selected_invocation(new, matrix, shard))
        counts = {target: sum(matrix[shard] == new['TARGETS'][target][0] for shard in changed)
                  for target in PAIRED_TAIL_COUNTS}
        if counts != PAIRED_TAIL_COUNTS or sum(counts.values()) != len(changed):
            return frozenset()
        return changed
    except (KeyError, TypeError, ValueError, SyntaxError, UnicodeError, subprocess.CalledProcessError):
        return frozenset()


@functools.lru_cache(maxsize=4)
def paired_recovery_changes(head):
    """Accept only the reviewed successor and its exact physical owner changes."""
    if not head:
        return frozenset()
    try:
        git('merge-base', '--is-ancestor', PAIRED_RECOVERY_SOURCE, head)
        old, new = proof_tree(PAIRED_TAIL_SOURCE), proof_tree(PAIRED_RECOVERY_SOURCE)
        if not same_timing_layout(new, proof_tree(head)) or old[1:] != new[1:]:
            return frozenset()
        for path in CAMPAIGN_LIMITS:
            old_matrix, new_matrix, head_matrix = (
                list(workflow_matrix(blob(ref, path)).items())
                for ref in (PAIRED_TAIL_SOURCE, PAIRED_RECOVERY_SOURCE, head)
            )
            if old_matrix != new_matrix or new_matrix != head_matrix:
                return frozenset()
        cuts = dict(old[0]['PRIMARY_CUTS'])
        for target in PAIRED_TAIL_COUNTS:
            if len(cuts[target]) != len(new[0]['PRIMARY_CUTS'][target]):
                return frozenset()
            cuts[target] = new[0]['PRIMARY_CUTS'][target]
        if new[0] != {**old[0], 'PRIMARY_CUTS': cuts}:
            return frozenset()
        matrix = new[4]
        changed = frozenset(shard for shard in matrix if
                            selected_invocation(old[0], old[4], shard) !=
                            selected_invocation(new[0], matrix, shard))
        if changed != PAIRED_RECOVERY_CHANGED:
            return frozenset()
        r3 = paired_tail_changes(PAIRED_TAIL_SOURCE)
        if changed | frozenset(PAIRED_RECOVERY_RETAINED) != r3:
            return frozenset()
        return changed
    except (KeyError, TypeError, ValueError, SyntaxError, UnicodeError, subprocess.CalledProcessError):
        return frozenset()


OBSERVED_TAIL_PRIOR = '89e75f39a2a281afc8942f4af280776e40e38520'
OBSERVED_TAIL_SOURCE = '0130ccc4cea9f3c41ba0b681b27aeefdbb06d5cd'
# Canonical shard, selector, timing and archive bindings verified from hosted run 45117421809.
OBSERVED_TAIL_RECEIPTS_SHA256 = '12839ca86845786fbed63554387eb60d4ed6106e9fb815fbbba7b701c9487472'
OBSERVED_TAIL_WINDOWS = {
    'b10-final-repeat-evidence': range(16, 23),
    'b10-sweep-codec': range(5, 7),
    'phase-candidate-codec': range(1, 10),
    'single-action-configuration': range(33, 36),
    'verifier-result-codec': range(22, 27),
}
OBSERVED_TAIL_CHANGED = frozenset(
    name for target, spans in OBSERVED_TAIL_WINDOWS.items()
    for name in (target + '-crossing', *(f'{target}-p{span}' for span in spans))
)


TIMING_MARGIN_PRIOR = 'e62bdc9b39620897c63e615b059d20646b0546e4'
TIMING_MARGIN_SOURCE = '5d70de86ca7655549bd3a8f5f8c98910385c492a'
# Canonical shard, selector, timing and artifact bindings from hosted run 45355469113.
TIMING_MARGIN_RECEIPTS_SHA256 = 'da178ac5a49291e47a390cf4cfd948cd7df2763aac19848d3e662aea608273e1'
TIMING_MARGIN_PARTS = {
    'b10-final-judge': (11, 12),
    'b10-final-projection-codec': (7, 8, 9, 10, 13, 14),
    'b10-final-repeat-evidence': (1, 2),
    'b10-intake': (1, 2),
    'b10-restart-manifest': (2, 3, 4),
    'phase-candidate-codec': (19, 20),
    'single-action-configuration': (40, 41, 42),
    'verifier-result-codec': (17, 18, 21, 22, 23, 24, 25),
    'verify-run-handler': (6, 7),
}
TIMING_MARGIN_CHANGED = frozenset(
    name for target, spans in TIMING_MARGIN_PARTS.items()
    for name in (target + '-crossing', *(f'{target}-p{span}' for span in spans))
)


@functools.lru_cache(maxsize=4)
def observed_tail_changes(head):
    """Recognize the first measured cut repair and its renewable descendants."""
    return measured_cut_changes(
        head, OBSERVED_TAIL_PRIOR, OBSERVED_TAIL_SOURCE, OBSERVED_TAIL_WINDOWS, OBSERVED_TAIL_CHANGED)


@functools.lru_cache(maxsize=4)
def timing_margin_changes(head):
    """Recognize the measured cut repair from the already qualified observed-tail layout."""
    return measured_cut_changes(
        head, TIMING_MARGIN_PRIOR, TIMING_MARGIN_SOURCE, TIMING_MARGIN_PARTS, TIMING_MARGIN_CHANGED)


def measured_cut_changes(head, prior_ref, measured_ref, cut_targets, expected):
    """Bind an exact layout transition to the measured source in the head's history."""
    if not head:
        return frozenset()
    try:
        git('merge-base', '--is-ancestor', measured_ref, head)
        git('merge-base', '--is-ancestor', prior_ref, measured_ref)
        prior, measured, current = (proof_tree(ref) for ref in (prior_ref, measured_ref, head))
        if prior[1:] != measured[1:] or not same_timing_layout(measured, current):
            return frozenset()
        cuts = dict(prior[0]['PRIMARY_CUTS'])
        for target in cut_targets:
            replacement = measured[0]['PRIMARY_CUTS'][target]
            if len(cuts[target]) != len(replacement):
                return frozenset()
            cuts[target] = replacement
        if measured[0] != {**prior[0], 'PRIMARY_CUTS': cuts}:
            return frozenset()
        for path in CAMPAIGN_LIMITS:
            matrices = [list(workflow_matrix(blob(ref, path)).items())
                        for ref in (prior_ref, measured_ref, head)]
            if not matrices[0] == matrices[1] == matrices[2]:
                return frozenset()
        matrix = measured[4]
        changed = frozenset(shard for shard in matrix if
                            selected_invocation(prior[0], matrix, shard) !=
                            selected_invocation(measured[0], matrix, shard))
        return changed if changed == expected else frozenset()
    except (KeyError, TypeError, ValueError, SyntaxError, UnicodeError, subprocess.CalledProcessError):
        return frozenset()


def followup_equivalent(old, old_maps, old_config, new, new_maps, new_config):
    """Limit the paired runner change to the reviewed addition of the p4 cohort."""
    old_shared, old_targets = old_maps
    new_shared, new_targets = new_maps
    return ({path: old_shared.get(path) for path in CAPACITY_EXECUTION} == CAPACITY_EXECUTION
            and {path: new_shared.get(path) for path in FOLLOWUP_EXECUTION} == FOLLOWUP_EXECUTION
            and {**old_shared, RUNNER: FOLLOWUP_EXECUTION[RUNNER]} == new_shared
            and old_targets == new_targets and old_config == new_config
            and all(old[name] == new[name] for name in (*COHORT_LITERAL_NAMES, 'RESULT_CODEC_COHORT'))
            and 'RESULT_CODEC_P4_COHORT' not in old and 'RESULT_CODEC_P4_COHORT' in new)


@functools.lru_cache(maxsize=8)
def capacity_bridge(head):
    """Bind the one reviewed transition to identical worker templates and inputs."""
    baseline = proof_tree(CAPACITY_BASELINE)
    current = proof_tree(head)
    old_shared, old_targets = baseline[2]
    new_shared, new_targets = current[2]
    if (old_shared.get(RUNNER) != CAPACITY_BASELINE_RUNNER
            or {path: new_shared.get(path) for path in CAPACITY_EXECUTION} not in (
                CAPACITY_EXECUTION, FOLLOWUP_EXECUTION)
            or {p: h for p, h in old_shared.items() if p not in CAPACITY_EXECUTION}
            != {p: h for p, h in new_shared.items() if p not in CAPACITY_EXECUTION}
            or old_targets != new_targets or baseline[3] != current[3]
            or any(baseline[0][key] != current[0][key] for key in COHORT_LITERAL_NAMES)):
        raise ValueError('capacity transition input mismatch')

    def worker(ref, path):
        content = execution_workflow(blob(ref, path))
        return content.split(b'\njobs:\n', 1)[1].split(b'\n  aggregate:\n', 1)[0].rstrip()

    prior_worker = worker(CAPACITY_BASELINE, WORKFLOW)
    if any(worker(head, path) != prior_worker for path in CAMPAIGN_LIMITS):
        raise ValueError('capacity transition worker mismatch')
    return baseline, workflow_matrix(blob(head, COMPANION_WORKFLOW))


def _committed_effective_config(context, owner, shard, head):
    """Derive an unchanged shard invocation family from two committed trees."""
    try:
        commit = context['source_commit']
        if not head or not shard or not re.fullmatch(r'[0-9a-f]{40}', commit):
            return False
        old, old_code, old_maps, old_config, old_matrix = proof_tree(commit)
        new, new_code, new_maps, new_config, new_matrix = proof_tree(head)
        followup = (commit == FOLLOWUP_BASELINE
                    and followup_equivalent(old, old_maps, old_config, new, new_maps, new_config))
        if COMPANION_WORKFLOW in new_maps[0] and COMPANION_WORKFLOW not in old_maps[0]:
            baseline, retained = capacity_bridge(head)
            if (retained.get(shard) != owner or shard in workflow.COHORTS
                    or not same_selection(baseline[0], baseline[4], new, new_matrix, owner, shard)
                    or old_maps[0].get(WORKFLOW) != baseline[2][0][WORKFLOW]):
                return False
            new, new_code, _, new_config, new_matrix = baseline
        legacy = old_maps[0].get(RUNNER) == RUNNER_TIMING_PAIR[0]
        reference = legacy_runner_bridge(commit, old, new_code) if legacy else None
        if (legacy and reference is None) or (not legacy and old_code != new_code and not followup):
            return False
        if old_maps != (context['shared_inputs'], context['target_sources']):
            return False
        if context['target_sources'].get(owner) != digest(blob(head, 'src/Parchwell.Verifier/' + owner)):
            return False
        for config, declared in ((old_config, old['TARGETS']), (new_config, new['TARGETS'])):
            if not isinstance(config, dict) or set(config) != {'stryker-config'} or not isinstance(config['stryker-config'], dict):
                return False
            entries = config['stryker-config'].get('mutate')
            if entries != [v[0] for v in declared.values()] or len(entries) != len(set(entries)):
                return False
        old_settings = dict(old_config['stryker-config'])
        new_settings = dict(new_config['stryker-config'])
        old_targets = old_settings.pop('mutate')
        new_targets = new_settings.pop('mutate')
        expected_settings = {k: v for k, v in workflow.BASE_CONFIG['stryker-config'].items() if k != 'mutate'}
        allowed_settings = (
            expected_settings,
            {**expected_settings, 'coverage-analysis': 'off'},
        )
        if old_settings != new_settings or new_settings not in allowed_settings:
            return False
        if [item for item in new_targets if item in old_targets] != old_targets:
            return False
        if followup:
            selected = selected_invocation(new, new_matrix, shard)
            if selected is None or selected[0] != owner or selected_invocation(old, old_matrix, shard) != selected:
                return False
        elif not same_selection(old, old_matrix, new, new_matrix, owner, shard):
            return False
        if shard in workflow.COHORTS:
            cohort_data = reference if legacy else old
            if (any(cohort_data[k] != new[k] for k in COHORT_LITERAL_NAMES)
                    or (legacy and cohort_data['COHORT_SOURCE_SHA256'] != context['target_sources'].get(owner))):
                return False
        # Qualification separately checks the generated selection at the current head.
        return True
    except (KeyError, TypeError, ValueError, SyntaxError, UnicodeError, subprocess.CalledProcessError):
        return False


# The owner accepted timing risk for unchanged selections across this correction.
# https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/494#issuecomment-7023139739
REVIEW_CORRECTION_PRIOR = 'e8fd9bbbe1a71098c957515b3058d60f1ddab361'
REVIEW_CORRECTION = '52a056fea353c9457f3c1ed7da689c62733d13a3'
REVIEW_CORRECTION_TARGET = 'Common/Phase/B10FinalProjectionCodec.cs'
REVIEW_CORRECTION_COHORT_PINS = frozenset({'COHORT_SOURCE_SHA256', 'COHORT_INVENTORY_SHA256'})
REVIEW_CORRECTION_SHARED = frozenset({
    'tests/Parchwell.Verifier.Tests/Judge/B10FinalJudgeTests.cs',
    'tests/Parchwell.Verifier.Tests/Judge/B10FinalProjectionCodecTests.cs',
    'tests/Parchwell.Verifier.Tests/Judge/PhaseCandidateCodecTests.cs',
    'tests/Parchwell.Verifier.Tests/Judgement/B10FinalClassificationDuplicateTests.cs',
    'tests/Parchwell.Verifier.Tests/Results/DuplicateBreakdownTests.cs',
    'tests/Parchwell.Verifier.Tests/Results/VerifierResultCodecTests.cs',
})


# Approved diagnostic receipts retain their own source across this exact rebalance.
# https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/494#issuecomment-7045193559
REBALANCED_SOURCE = '06d999c33a33e0317af03e557b1048c4336f1bc8'
REBALANCED_CODEC_CUTS = (1109, 1747, 2198, 3912, 5278, 6812, 8327, 9610, 10753, 11892, 13262, 14786, 16454, 18430)
REBALANCED_RECEIPTS = {'b10-final-projection-codec-p1-a': ('14607930859',
                                     '0c56bd10ffcfe70697c192eb39d43f03fc1affcb20cd4c09febaf3b65aabb7f4',
                                     '74a711c31e71438260353da9e5311a4d0698ad7a065135c8254ca31441d74588',
                                     (0, 0, 1, 3, 1046, 1049),
                                     1047.784846148),
 'b10-final-projection-codec-p1-b': ('14607742039',
                                     '9c058ce96348ba1317a68a12bdaca52c2042dadbacf4c2af11245c73da5bd0f5',
                                     '74a711c31e71438260353da9e5311a4d0698ad7a065135c8254ca31441d74588',
                                     (0, 0, 1, 4, 1253, 1257),
                                     1255.189522693),
 'b10-final-projection-codec-p2-a': ('14607309621',
                                     '2a2b6d24030126bc64facfd773352c90f33f1abd6b265715e253115d657487eb',
                                     '9620121f2c0cadaf7ff493b206547da5e9e4d1b89287250596b9b172ff6c9800',
                                     (0, 0, 1, 4, 1544, 1548),
                                     1546.675887856),
 'b10-final-projection-codec-p2-b': ('14607712890',
                                     '31e10dc270349565ed1a7d18a1ad7c2373d26ab04f3bb7d2a4789c44c8776522',
                                     '9620121f2c0cadaf7ff493b206547da5e9e4d1b89287250596b9b172ff6c9800',
                                     (0, 0, 1, 3, 1476, 1479),
                                     1478.456102636),
 'b10-final-projection-codec-p3-a': ('14607513063',
                                     'e0443978318a38025426a1cbb930586d3f9af970600ca22ff75f16011c6de8da',
                                     '81b9a34ba3cb5d370256ec6a40ea43aea0410848dafcceb025d57b1257b98bdd',
                                     (0, 0, 1, 4, 1415, 1419),
                                     1417.123127666),
 'b10-final-projection-codec-p3-b': ('14607304850',
                                     '749d0189a32e8002edddd8f0d2276d3ab8f7d19bd41352283ff6ccc3fbadcd3a',
                                     '81b9a34ba3cb5d370256ec6a40ea43aea0410848dafcceb025d57b1257b98bdd',
                                     (0, 0, 1, 4, 1541, 1545),
                                     1543.904961873)}

def rebalance_trees(head):
    """Prove the approved codec cuts and retain the original static geometry."""
    old = proof_tree(REVIEW_CORRECTION)
    new = proof_tree(REBALANCED_SOURCE)
    if proof_tree(head) != new:
        return None
    old_tables, old_code, old_maps, old_config, old_matrix = old
    new_tables, new_code, new_maps, new_config, new_matrix = new
    expected = dict(old_tables)
    cuts = dict(old_tables['PRIMARY_CUTS'])
    codec_cuts = cuts['b10-final-projection-codec']
    if (len(codec_cuts) != len(REBALANCED_CODEC_CUTS)
            or codec_cuts[:3] != REBALANCED_CODEC_CUTS[:3]):
        return None
    cuts['b10-final-projection-codec'] = REBALANCED_CODEC_CUTS
    expected['PRIMARY_CUTS'] = cuts
    if (expected != new_tables or (old_code, old_maps, old_config, old_matrix)
            != (new_code, new_maps, new_config, new_matrix)):
        return None
    return old, new


# These exact corrections retain timing only for an unchanged target and selector.
# https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/494#issuecomment-7058676317
CI_REPAIR_PRIOR = '33f1d4618e22b0c125a1c097dc68db735a4db774'
CI_REPAIR_SOURCE = '0be50887eb42ba53fb9df934d2062c9e21a59850'
CI_REPAIR_OWNERS = frozenset({'b10-final-judge', 'b10-final-classification'})
CI_REPAIR_TEST = 'tests/Parchwell.Verifier.Tests/Judgement/B10FinalClassificationDuplicateTests.cs'
CI_REPAIR_REBALANCE = 'e9910d68f149be96da6ff921af89774526c95c94'
CI_REPAIR_CAPACITY = '6982956ae1f6d14f8f2f4b53e8d6778b40216d56'
CI_REPAIR_CLASSIFIER = 'b10-final-classification'
# Shared inputs already present on the expanded sizing source.
# https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/494#issuecomment-7060787313
CAPACITY_SHARED_MAIN = ('50a208b7f74bb0c149f7242b7e6f423417233b7c',
                        'd46720e62d79c363386c1f3b3f37791819fa9c7a')
# Exact joined product input tree when PR 573 merged during sizing.
# https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/494#issuecomment-7061521822
CI_REPAIR_CAPACITY_COMBINED = '871b100e3c77033656e6f081360da5cf26cabb64'
CAPACITY_COMBINED_SHARED = frozenset({
    'src/Parchwell.Verifier/Judge/ConsumerPhaseEvidence.cs',
    'src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs',
    'tests/Parchwell.Verifier.Tests/Consumer/ConsumerJudgementTests.cs',
    'tests/Parchwell.Verifier.Tests/Judge/ConsumerPhaseJudgeTests.cs',
})
# The hosted review correction requires fresh timing for the classifier.
# https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/494#issuecomment-7061711703
CI_REPAIR_OWNERSHIP_SOURCE = 'e520f829001dc1ea76b10df49b2277b26e815872'


def classifier_ownership_matches(combined, current):
    """Check the exact target, shared regression and relocated cut changes."""
    ownership = proof_tree(CI_REPAIR_OWNERSHIP_SOURCE)
    if not same_timing_layout(ownership, current):
        return False
    old, old_code, (old_shared, old_targets), old_config, old_matrix = combined
    new, new_code, (new_shared, new_targets), new_config, new_matrix = ownership
    key = CI_REPAIR_CLASSIFIER
    target = old['TARGETS'][key][0]
    cuts = {**old['PRIMARY_CUTS'], key: new['PRIMARY_CUTS'][key]}
    return (new == {**old, 'PRIMARY_CUTS': cuts}
            and (old_code, old_config, old_matrix) == (new_code, new_config, new_matrix)
            and new_shared[CI_REPAIR_TEST] != old_shared[CI_REPAIR_TEST]
            and new_shared == {**old_shared, CI_REPAIR_TEST: new_shared[CI_REPAIR_TEST]}
            and new_targets[target] != old_targets[target]
            and new_targets == {**old_targets, target: new_targets[target]})


@functools.lru_cache(maxsize=4)
def classifier_capacity_trees(head):
    """Prove the expanded layout leaves other shards' executable selections intact."""
    prior = proof_tree(CI_REPAIR_REBALANCE)
    expanded = proof_tree(CI_REPAIR_CAPACITY)
    current = proof_tree(head)
    if not same_timing_layout(expanded, current):
        combined = proof_tree(CI_REPAIR_CAPACITY_COMBINED)
        if (combined[:2], combined[2][1], combined[3:]) != (expanded[:2], expanded[2][1], expanded[3:]):
            return None
        sized, joined = expanded[2][0], combined[2][0]
        if {path for path in sized.keys() | joined.keys() if sized.get(path) != joined.get(path)} != CAPACITY_COMBINED_SHARED:
            return None
        if not same_timing_layout(combined, current) and not classifier_ownership_matches(combined, current):
            return None
    old, old_code, (old_shared, old_targets), old_config, _ = prior
    new, new_code, (new_shared, new_targets), new_config, _ = expanded
    key = CI_REPAIR_CLASSIFIER
    classifier = old['TARGETS'][key][0]
    expected = {**old, 'TARGETS': {**old['TARGETS'], key: (classifier, 18)},
                'PRIMARY_CUTS': {**old['PRIMARY_CUTS'], key: new['PRIMARY_CUTS'][key]}}
    if (expected != new or len(new['PRIMARY_CUTS'][key]) != 17
            or (old_code, old_targets, old_config) != (new_code, new_targets, new_config)):
        return None
    measured, approved = (proof_tree(ref)[2][0] for ref in CAPACITY_SHARED_MAIN)
    changed = {path for path in measured.keys() | approved.keys() if measured.get(path) != approved.get(path)}
    expected_shared = dict(old_shared)
    for path in changed:
        if path in NON_RENEWABLE or old_shared.get(path) != measured.get(path):
            return None
        if path in approved:
            expected_shared[path] = approved[path]
        else:
            expected_shared.pop(path)
    old_check = b'    require(len(a) <= 172 and len(b) <= 146 and not set(a) & set(b),\n'
    new_check = (b"    require(len(a) <= c5_runtime.CAMPAIGN_LIMITS[PATHS['coordinator']]\n"
                 b"            and len(b) <= c5_runtime.CAMPAIGN_LIMITS[PATHS['companion']] and not set(a) & set(b),\n")
    old_validator = blob(CI_REPAIR_REBALANCE, CAMPAIGN_VALIDATOR)
    if old_validator.count(old_check) != 1 or blob(CI_REPAIR_CAPACITY, CAMPAIGN_VALIDATOR) != old_validator.replace(
            old_check, new_check):
        return None
    expected_shared[CAMPAIGN_VALIDATOR] = new_shared[CAMPAIGN_VALIDATOR]
    if len(changed) != 12 or expected_shared != new_shared:
        return None
    for path in CAMPAIGN_LIMITS:
        head_matrix = workflow_matrix(blob(head, path))
        pinned = workflow_matrix(blob(CI_REPAIR_CAPACITY, path))
        previous = workflow_matrix(blob(CI_REPAIR_REBALANCE, path))
        if (head_matrix != pinned or len(head_matrix) != campaign_limits_at(CI_REPAIR_CAPACITY)[path]
                or {shard: owner for shard, owner in previous.items() if owner != classifier} != {
                    shard: owner for shard, owner in head_matrix.items() if owner != classifier}):
            return None
    return prior, current


def retained_classifier_capacity_selection(head, owner, shard):
    if not head or not shard:
        return False
    try:
        trees = classifier_capacity_trees(head)
        if trees is None:
            return False
        old, new = trees
        return (owner != new[0]['TARGETS'][CI_REPAIR_CLASSIFIER][0]
                and same_selection(old[0], old[4], new[0], new[4], owner, shard))
    except (KeyError, TypeError, ValueError, SyntaxError, UnicodeError, subprocess.CalledProcessError):
        return False


@functools.lru_cache(maxsize=4)
def ci_repair_rebalanced_trees(head):
    changed = proof_tree(CI_REPAIR_REBALANCE)
    if proof_tree(head) != changed:
        return None
    original = proof_tree(CI_REPAIR_SOURCE)
    expected = dict(original[0])
    cuts = dict(expected['PRIMARY_CUTS'])
    current = cuts['b10-final-classification']
    if current[6] != 17887:
        return None
    cuts['b10-final-classification'] = current[:6] + (17035,) + current[7:]
    expected['PRIMARY_CUTS'] = cuts
    if (expected, *original[1:]) != changed:
        return None
    return original, changed


@functools.lru_cache(maxsize=4)
def ci_repair_trees(head):
    repaired = proof_tree(CI_REPAIR_SOURCE)
    if proof_tree(head) != repaired and ci_repair_rebalanced_trees(head) is None:
        return None
    previous = proof_tree(CI_REPAIR_PRIOR)
    old, old_code, (old_shared, old_targets), old_config, old_matrix = previous
    new, new_code, (new_shared, new_targets), new_config, new_matrix = repaired
    expected = dict(old)
    expected['PRIMARY_CUTS'] = {**old['PRIMARY_CUTS'], **{key: new['PRIMARY_CUTS'][key] for key in CI_REPAIR_OWNERS}}
    changed_targets = {old['TARGETS'][key][0] for key in CI_REPAIR_OWNERS}
    if (expected != new or (old_code, old_config, old_matrix) != (new_code, new_config, new_matrix)
            or {path for path in old_shared.keys() | new_shared.keys() if old_shared.get(path) != new_shared.get(path)}
            != {CI_REPAIR_TEST}
            or {path for path in old_targets.keys() | new_targets.keys() if old_targets.get(path) != new_targets.get(path)}
            != changed_targets):
        return None
    return previous, repaired


def retained_ci_repair_selection(head, owner, shard):
    if retained_classifier_capacity_selection(head, owner, shard):
        head = CI_REPAIR_REBALANCE
    trees = ci_repair_trees(head)
    if trees is None:
        return False
    old, new = trees
    return (owner in old[2][1] and old[2][1][owner] == new[2][1].get(owner)
            and same_selection(old[0], old[4], new[0], new[4], owner, shard))


@functools.lru_cache(maxsize=1)
def prior_ci_repair_qualification():
    return strict_json(blob(CI_REPAIR_PRIOR, HISTORICAL_QUALIFICATION_PATH))


def retained_rebalance_timing(context, shard, path, record, item, timing, head):
    try:
        if (not head or path != CODEC_TARGET or shard not in REBALANCED_RECEIPTS
                or context.get('source_commit') != REBALANCED_SOURCE
                or timing.get('source_commit') != REVIEW_CORRECTION):
            return False
        artifact, archive, selection_hash, numbers, seconds = REBALANCED_RECEIPTS[shard]
        locator = ('https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/'
                   '44686622095/artifacts/' + artifact)
        if (timing.get('artifact_sha256') != archive or timing.get('observed_seconds') != seconds
                or timing.get('observed_workers') != numbers[2]
                or item['selection_sha256'] != selection_hash
                or tuple(item[k] for k in NUMERIC_FIELDS) != numbers
                or not any(e['kind'] == 'local_probe' and e['source_commit'] == REVIEW_CORRECTION
                           and e['locator'] == locator and e['sha256'] == archive
                           for e in record['evidence'])):
            return False
        prior = CI_REPAIR_PRIOR if retained_ci_repair_selection(head, path, shard) else head
        trees = rebalance_trees(prior)
        if trees is None:
            return False
        old, new = trees
        maps = (context['shared_inputs'], context['target_sources'])
        if old[2] != maps or new[2] != maps:
            return False
        selection = selected_invocation(old[0], old[4], shard)
        return (selection is not None and selection[0] == path
                and selection == selected_invocation(new[0], new[4], shard))
    except (KeyError, TypeError, ValueError, SyntaxError, UnicodeError, subprocess.CalledProcessError):
        return False


def committed_effective_config(context, owner, shard, head):
    """Retain the original proof except for the exact approved correction."""
    if retained_classifier_capacity_selection(head, owner, shard):
        return committed_effective_config(context, owner, shard, CI_REPAIR_REBALANCE)
    if _committed_effective_config(context, owner, shard, head):
        return True
    try:
        if not head or not shard or owner == REVIEW_CORRECTION_TARGET:
            return False
        if retained_ci_repair_selection(head, owner, shard):
            previous = prior_ci_repair_qualification()
            binding = previous['targets'][owner]['shards'][shard]['timing_inputs_sha256']
            prior = previous['timing_inputs'][binding]
            if any(context.get(key) != prior.get(key) for key in ('source_commit', 'shared_inputs', 'target_sources')):
                return False
            return committed_effective_config(prior, owner, shard, CI_REPAIR_PRIOR)
        prior = proof_tree(REVIEW_CORRECTION_PRIOR)
        correction = proof_tree(REVIEW_CORRECTION)
        current = proof_tree(head)
        if current != correction:
            trees = rebalance_trees(head)
            if (trees is None or owner == CODEC_TARGET
                    or not same_selection(trees[0][0], trees[0][4], trees[1][0], trees[1][4], owner, shard)):
                return False
        prior_tables, prior_code, (old_shared, old_targets), prior_config, prior_matrix = prior
        new_tables, new_code, (new_shared, new_targets), new_config, new_matrix = correction
        # The only runner change binds the changed target's own cohort inventory.
        changed_tables = {name for name in prior_tables.keys() | new_tables.keys()
                          if prior_tables.get(name) != new_tables.get(name)}
        if ((prior_code, prior_config, prior_matrix) != (new_code, new_config, new_matrix)
                or changed_tables != REVIEW_CORRECTION_COHORT_PINS
                or new_tables['COHORT_SOURCE_SHA256'] != new_targets[REVIEW_CORRECTION_TARGET]
                or {p for p in old_shared.keys() | new_shared.keys() if old_shared.get(p) != new_shared.get(p)}
                != REVIEW_CORRECTION_SHARED | {RUNNER}
                or {p for p in old_targets.keys() | new_targets.keys() if old_targets.get(p) != new_targets.get(p)}
                != {REVIEW_CORRECTION_TARGET}
                or old_targets.get(owner) is None or old_targets.get(owner) != new_targets.get(owner)
                or context['target_sources'].get(owner) != old_targets[owner]
                or not same_selection(prior_tables, prior_matrix, new_tables, new_matrix, owner, shard)):
            return False
        # Require the same complete, path-specific assessments as normal provenance.
        for key, actual in (('shared_inputs', new_shared), ('target_sources', new_targets)):
            measured = context[key]
            changes = context['assessments'][key]
            expected = {p for p in measured.keys() | actual.keys() if measured.get(p) != actual.get(p)}
            if set(changes) != expected or any(changes[p]['current_sha256'] != actual.get(p) for p in expected):
                return False
        return _committed_effective_config(context, owner, shard, REVIEW_CORRECTION_PRIOR)
    except (KeyError, TypeError, ValueError, SyntaxError, UnicodeError, subprocess.CalledProcessError):
        return False


@functools.lru_cache(maxsize=8)
def c14_companion2_pin_at(ref):
    """The hash input_maps records for the second companion workflow at `ref`, or None when it cannot be computed."""
    try:
        return input_maps(ref)[0].get(COMPANION2_WORKFLOW)
    except BRIDGE_ERRORS:
        return None


def c14_companion2_pin():
    """The pin at C14_S. Read once per ref: the additive check asks for it once per retained timing context."""
    return c14_companion2_pin_at(C14_S)


@functools.lru_cache(maxsize=8)
def c14_companion2_digest(head):
    """The hash input_maps records for the second companion workflow at C14_S, or None when `head` is not under the C14 rule."""
    if not c14_descends(head):
        return None
    return c14_companion2_pin()


def c14_companion2_appearance(head, path, measured, current):
    """3D.7 K7: a context recorded before C14_S has no second companion; at a head under the C14 rule its appearance, with the
    value input_maps computes at C14_S, is the one shared-input change admitted for every such context. No other change is."""
    return (path == COMPANION2_WORKFLOW and measured is None and current is not None
            and c14_companion2_digest(head) == current)


def c14_config_change_admitted(head, measured, current):
    """3D.7 K11: the one stryker configuration change C14_S makes (the mutate list gains the C14 target) is a renewable change
    when the old value is the configuration at C07_S, the new one is the configuration at C14_S, and the head proves the layout."""
    try:
        # proof_tree reads each ref's own runner declarations: the C14 target does not exist at C07_S.
        return (c14_descends(head) and measured is not None and measured == proof_tree(C07_S)[2][0].get(CONFIG_PATH)
                and current == proof_tree(C14_S)[2][0].get(CONFIG_PATH) and c14_measurement_layout(head) is not None)
    except BRIDGE_ERRORS:
        return False


def c14_renewable_change(head, path, old, new):
    """3D.7 K12.1: the non-renewable changes `renew` may write an assessment for at a head under the C14 rule."""
    return c14_companion2_appearance(head, path, old, new) or (path == CONFIG_PATH and c14_config_change_admitted(head, old, new))


def is_pertest_single_workflow(head):
    """True when head is a 40-char commit in single-workflow perTest mode without companion workflows."""
    if not head or not re.fullmatch(r'[0-9a-f]{40}', head):
        return False
    try:
        if COMPANION_WORKFLOW in files(head):
            return False
        cfg = strict_json(blob(head, CONFIG_PATH))
        return cfg.get('stryker-config', {}).get('coverage-analysis') == 'perTest'
    except (ValueError, KeyError, TypeError, subprocess.CalledProcessError):
        return False


def pertest_static_codec_evidence_matches(path, record, pertest):
    """True when the 2-line OptionalRootFields static-init fix keeps hosted evidence from its prior hash."""
    if not (pertest and path == VERIFIER_RESULT_CODEC_TARGET
            and record.get('source_sha256') == PERTEST_CODEC_STATIC_FIX_TARGET_SHA256):
        return False
    for evidence in record.get('evidence', ()):
        commit = evidence.get('source_commit', '')
        if evidence.get('kind') != 'hosted_complete' or commit not in PERTEST_MEASUREMENT_COMMITS:
            continue
        try:
            if digest(blob(commit, 'src/Parchwell.Verifier/' + path)) == PERTEST_CODEC_STATIC_FIX_PRIOR_SHA256:
                return True
        except subprocess.CalledProcessError:
            continue
    return False


def pertest_selection_matches(source_commit, head, owner, shard):
    """True when `head`'s target count, primary cuts, and cohort tables for `shard` match `source_commit`."""
    try:
        if source_commit not in pertest_measurement_commits(head) or not head:
            return False
        old_decl = proof_tree(source_commit)[0]
        head_decl, _, _, _, head_mat = proof_tree(head)
        sel = committed_physical_owners(head_decl, head_mat).get(shard)
        if sel is None or sel[0] != owner:
            return False
        key = sel[1][0]
        static_codec_fix = (
            owner == VERIFIER_RESULT_CODEC_TARGET
            and digest(blob(head, 'src/Parchwell.Verifier/' + VERIFIER_RESULT_CODEC_TARGET))
            == PERTEST_CODEC_STATIC_FIX_TARGET_SHA256
        )
        expected_cuts = PERTEST_CODEC_STATIC_FIX_CUTS if static_codec_fix else old_decl['PRIMARY_CUTS'].get(key)
        if (old_decl['TARGETS'].get(key) != head_decl['TARGETS'].get(key)
                or head_decl['PRIMARY_CUTS'].get(key) != expected_cuts):
            return False
        logical = workflow.COHORTS[shard][0] if shard in workflow.COHORTS else shard
        if workflow.build_parts(old_decl['TARGETS'], old_decl['PRIMARY_CUTS']).get(logical) != sel[1]:
            return False
        if shard in workflow.COHORTS:
            if owner == CODEC_TARGET:
                for name in COHORT_LITERAL_NAMES:
                    if old_decl.get(name) != head_decl.get(name):
                        return False
            for name, spec in TYPED_COHORTS_S.items():
                if spec[0] != logical:
                    continue
                if static_codec_fix and name in ('RESULT_CODEC_COHORT', 'RESULT_CODEC_P4_COHORT'):
                    old_cohort = old_decl.get(name)
                    head_cohort = head_decl.get(name)
                    if (not isinstance(old_cohort, dict) or not isinstance(head_cohort, dict)
                            or head_cohort.get('source_sha256') != PERTEST_CODEC_STATIC_FIX_TARGET_SHA256
                            or head_cohort.get('inventory_sha256') != PERTEST_CODEC_STATIC_FIX_INVENTORY_SHA256
                            or head_cohort.get('bootstrap') != old_cohort.get('bootstrap')
                            or head_cohort.get('identities') != old_cohort.get('identities')):
                        return False
                elif old_decl.get(name) != head_decl.get(name):
                    return False
        return True
    except (KeyError, TypeError, ValueError, SyntaxError, UnicodeError, subprocess.CalledProcessError):
        return False


def provenance_errors(context, shared, targets, owner, shard=None, head=None, proof_context=None, additive=None):
    """Check current assessments, using the original context for anchored selector proofs."""
    errors = set()
    current_maps = {'shared_inputs': shared, 'target_sources': targets}
    pertest = is_pertest_single_workflow(head) and context.get('source_commit') in pertest_measurement_commits(head)
    pertest_static_codec_fix = (
        pertest and owner == VERIFIER_RESULT_CODEC_TARGET
        and targets.get(owner) == PERTEST_CODEC_STATIC_FIX_TARGET_SHA256
        and context['target_sources'].get(owner) == PERTEST_CODEC_STATIC_FIX_PRIOR_SHA256
    )
    derived = {RUNNER, CONFIG_PATH}
    if COMPANION_WORKFLOW in shared and COMPANION_WORKFLOW not in context['shared_inputs']:
        derived.update((*CAMPAIGN_LIMITS, CAMPAIGN_VALIDATOR))
    equivalent = None
    if context['target_sources'].get(owner) != targets.get(owner) and not pertest_static_codec_fix:
        errors.add('stale_inputs')
    for key, current in current_maps.items():
        measured = context[key]
        changes = context['assessments'][key]
        expected = {p for p in measured.keys() | current.keys() if measured.get(p) != current.get(p)}
        if set(changes) != expected:
            errors.add('unaccounted_inputs')
        for path, item in changes.items():
            if path not in expected or item['current_sha256'] != current.get(path):
                errors.add('unaccounted_inputs')
            if additive is not None:
                continue
            if (pertest and key == 'shared_inputs'
                    and path in PERTEST_MIGRATION_SHARED_PINS
                    and current.get(path) == PERTEST_MIGRATION_SHARED_PINS[path]):
                continue
            if pertest and key == 'shared_inputs' and active_rule(head) and path in active_rule(head)[2]:
                # At a head under the K02, K03, K03P, K04, K03H, C09 or A05/A06 rule the runner, the workflow and the configuration equal their pins at that rule's S, byte for byte (M6 (3)).
                if current.get(path) != active_rule(head)[2][path]:
                    errors.add('invalid_renewal')
                continue
            if key == 'shared_inputs' and measured.get(path) != current.get(path) and (
                    path in derived or (path == CAMPAIGN_VALIDATOR
                                        and retained_classifier_capacity_selection(head, owner, shard))):
                if equivalent is None:
                    equivalent = committed_effective_config(proof_context or context, owner, shard, head)
                if equivalent:
                    continue
            if (key == 'shared_inputs' and path in NON_RENEWABLE
                    and (measured.get(path), current.get(path)) not in exact_timing_pairs(path)
                    and not c14_companion2_appearance(head, path, measured.get(path), current.get(path))
                    and not (path == CONFIG_PATH and shard == 'consumer-repeat-extension'
                             and context.get('source_commit') == CONSUMER_S4
                             and c14_config_change_admitted(head, measured.get(path), current.get(path)))):
                errors.add('invalid_renewal')
            if key == 'target_sources' and path == owner and not pertest_static_codec_fix:
                errors.add('invalid_renewal')
    if additive is not None:
        bridge, previous, binding = additive
        errors.update(additive_assessment_errors(bridge, context, previous, shared, targets, binding))
    return errors


def shape(config):
    if not isinstance(config, dict) or set(config) not in ({'schema_version', 'budget_seconds', 'shared_inputs', 'targets'},
                                                 {'schema_version', 'budget_seconds', 'shared_inputs', 'targets', 'renewals'},
                                                 {'schema_version', 'budget_seconds', 'shared_inputs', 'targets', 'timing_inputs', 'timing_evidence'}):
        raise ValueError('invalid schema')
    if type(config['schema_version']) is not int or config['schema_version'] not in (1, 2) or type(config['budget_seconds']) is not int or config['budget_seconds'] not in (1800, 2700, 4500):
        raise ValueError('unsupported schema or budget')
    if not isinstance(config['shared_inputs'], dict) or not isinstance(config['targets'], dict):
        raise ValueError('invalid maps')
    for path, sha in config['shared_inputs'].items():
        if not isinstance(path, str) or not isinstance(sha, str) or not HEX.fullmatch(sha):
            raise ValueError('invalid input hash')
    version = config['schema_version']
    if (version == 1 and ('timing_inputs' in config or 'timing_evidence' in config)) or (version == 2 and ('timing_inputs' not in config or 'timing_evidence' not in config or 'renewals' in config)):
        raise ValueError('invalid version fields')
    if version == 2:
        provenance_shape(config['timing_inputs'])
        timing_evidence_shape(config['timing_evidence'])
    renewals = config.get('renewals', {})
    if not isinstance(renewals, dict):
        raise ValueError('invalid renewals')
    for path, renewal in renewals.items():
        if not isinstance(path, str) or not isinstance(renewal, dict) or set(renewal) != {'measured_sha256', 'current_sha256', 'basis'}:
            raise ValueError('invalid renewal')
        if any(value is not None and (not isinstance(value, str) or not HEX.fullmatch(value))
               for value in (renewal['measured_sha256'], renewal['current_sha256'])):
            raise ValueError('invalid renewal hash')
        basis = renewal['basis']
        if not isinstance(basis, list) or not basis or any(not isinstance(item, str) or not item.strip() for item in basis):
            raise ValueError('invalid renewal basis')
    for path, record in config['targets'].items():
        if not isinstance(path, str) or not isinstance(record, dict):
            raise ValueError('invalid target')
        provisional = 'geometry_status' in record
        expected_fields = {'source_sha256', 'evidence', 'shards'} | ({'geometry_status', 'native_geometry'} if provisional else set())
        if set(record) != expected_fields or (provisional and (path not in PROVISIONAL_TARGETS or record['geometry_status'] != PROVISIONAL_STATUS)):
            raise ValueError('invalid target')
        if not isinstance(record['source_sha256'], str) or not HEX.fullmatch(record['source_sha256']):
            raise ValueError('invalid source hash')
        if not isinstance(record['evidence'], list) or not isinstance(record['shards'], dict):
            raise ValueError('invalid evidence or shards')
        shard_fields = {'selection_sha256', 'timing_inputs_sha256', 'main_mutants', 'main_work_seconds',
                        'parallelism', 'setup_seconds', 'isolated_seconds', 'estimated_seconds', 'basis'}
        for shard, item in record['shards'].items():
            if not isinstance(shard, str) or not isinstance(item, dict) or set(item) != shard_fields:
                raise ValueError('invalid shard shape')
            if any(not isinstance(item[k], str) for k in ('selection_sha256', 'timing_inputs_sha256', 'basis')):
                raise ValueError('invalid shard field')
            if any(not HEX.fullmatch(item[k]) for k in ('selection_sha256', 'timing_inputs_sha256')):
                raise ValueError('invalid shard hash')
            if provisional:
                if ((path == CODEC_TARGET and shard in CODEC_PROVISIONAL_SHARDS) or (path == REPEAT_TARGET and shard in REPEAT_BOUNDS) or shard in TAIL_SPLITS or shard in SIX_TAIL_BINDINGS or shard in CODEC_NEIGHBOR) and any(item[k] is None for k in NUMERIC_FIELDS):
                    raise ValueError('pinned owner requires its estimate')
                if any(item[k] is not None for k in NUMERIC_FIELDS) and not (
                    ((path == CODEC_TARGET and shard in CODEC_PROVISIONAL_SHARDS) or (path == REPEAT_TARGET and shard in REPEAT_BOUNDS) or shard in TAIL_SPLITS or shard in SIX_TAIL_BINDINGS or shard in CODEC_NEIGHBOR)
                    and all(type(item[k]) in (int, float) for k in NUMERIC_FIELDS)):
                    raise ValueError('provisional estimates must be unknown except for pinned owners')
            elif any(type(item[k]) not in (int, float, bool) for k in NUMERIC_FIELDS):
                raise ValueError('invalid numeric field')
        for evidence in record['evidence']:
            if not isinstance(evidence, dict) or set(evidence) != {'source_commit','locator','sha256','kind','note'}:
                raise ValueError('invalid evidence shape')
            if any(not isinstance(evidence[x], str) or not evidence[x].strip() for x in evidence):
                raise ValueError('invalid evidence value')
            if not HEX.fullmatch(evidence['sha256']) or evidence['kind'] not in {'hosted_complete','local_probe','partial_timing','suite_profile'}:
                raise ValueError('invalid evidence type')



def numeric_schema_errors(config):
    """Reject invalid numeric estimates before any scope shortcut."""
    for record in config['targets'].values():
        if record.get('geometry_status') == PROVISIONAL_STATUS:
            continue
        for item in record['shards'].values():
            if type(item['main_mutants']) is not int or item['main_mutants'] < 0:
                return {'invalid_estimate'}
            if type(item['parallelism']) is not int or item['parallelism'] < 1:
                return {'invalid_estimate'}
            keys = ('main_work_seconds', 'setup_seconds', 'isolated_seconds', 'estimated_seconds')
            if any(type(item[k]) not in (int, float) or not 0 <= item[k] <= sys.float_info.max
                   or not math.isfinite(item[k]) for k in keys):
                return {'invalid_estimate'}
            try:
                expected = math.ceil(item['setup_seconds'] + item['main_work_seconds'] / item['parallelism'] + item['isolated_seconds'])
            except (OverflowError, ValueError):
                return {'invalid_estimate'}
            if item['estimated_seconds'] != expected:
                return {'invalid_estimate'}
    return set()

STATIC_TARGET = 'VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs'
STATIC_SOURCE_HASH = 'e266b1d73da52fe84fbb583bac42e8bd5e2118af445d8a2f3c4bf7c4ff67f661'
STATIC_EVIDENCE = {
    (11134, 11241): ('14108519875', '7eb4a26b2498293a80a6d7b91155ea2eca785da32b59ed05bdce730bffe3ce38', 208, 1892.542),
    (370, 595): ('14108227262', '68f25d8a4090d13ed253cb33bb69be5ecc852367210b1fe36016d5272c2ec911', 208, 1743.157),
}


def accepted_static_regions(path, shard, source):
    if path != STATIC_TARGET or digest(source) != STATIC_SOURCE_HASH:
        return []
    try:
        return [region for region in workflow.shard_static_regions(shard, source) if region in STATIC_EVIDENCE]
    except (KeyError, ValueError, TypeError):
        return []


def approved_static_owner(path, record, shard, item, source):
    """Recognize only the two measured declarations accepted in the issue decisions."""
    regions = accepted_static_regions(path, shard, source)
    if (len(regions) != 1 or record['source_sha256'] != STATIC_SOURCE_HASH
            or item['main_mutants'] != 0 or item['main_work_seconds'] != 0):
        return False
    region = regions[0]
    artifact, artifact_hash, setup, isolated = STATIC_EVIDENCE[region]
    if (item['setup_seconds'] != setup or item['isolated_seconds'] != isolated
            or artifact not in item['basis'] or f'[{region[0]},{region[1]})' not in item['basis']
            or not any(e['kind'] == 'hosted_complete' and e['sha256'] == artifact_hash
                       and artifact in e['locator'] for e in record['evidence'])):
        return False
    try:
        owner = (region[0], region[1] + 1) if region == (370, 595) else (region[0] - 1, region[1])
        padding = source[region[1]:region[1] + 1] if region == (370, 595) else source[region[0] - 1:region[0]]
        return (workflow.shard_span(shard, source) == owner and padding == b'\n'
                and workflow.shard_static_regions(shard, source) == [region])
    except (KeyError, ValueError, TypeError):
        return False

# Source-bound estimates for the three whole codec declarations in the
# targeted correction; the first two use a cross-field conservative rate.
CODEC_TARGET = 'Common/Phase/B10FinalProjectionCodec.cs'
CODEC_PROVISIONAL_SHARDS = frozenset(f'b10-final-projection-codec-p{i}-{suffix}' for i in (1, 2, 3) for suffix in ('a', 'b'))
CODEC_TIMING_INPUTS_HASH = 'e15cd682a2731538bfde90aa333a9742bccb40e3db957f855d71a25a9e520463'
CODEC_SOURCE_HASH = 'c92b0d32b3246a41ef4fc3b3f4607b3397161782c99c03d5774a1def895a1dc5'
CODEC_ISOLATED = {
    'b10-final-projection-codec-p1-a': 1248.756, 'b10-final-projection-codec-p1-b': 1236.599,
    'b10-final-projection-codec-p2-a': 1445.164, 'b10-final-projection-codec-p2-b': 1634.255,
    'b10-final-projection-codec-p3-a': 1002.330, 'b10-final-projection-codec-p3-b': 1223.401,
}
CODEC_COHORTS = {
    f'b10-final-projection-codec-p{i}-{suffix}': (f'b10-final-projection-codec-p{i}', tuple(map(str, range(lo, hi))))
    for i, suffix, lo, hi in ((1, 'a', 116, 122), (1, 'b', 122, 128),
                               (2, 'a', 128, 135), (2, 'b', 135, 143),
                               (3, 'a', 143, 149), (3, 'b', 149, 156))
}
CODEC_REGIONS = {(614, 1068), (1069, 1706), (1706, 2157)}
CODEC_OWNERS = {
    (614, 1068): ((0, 1068), [(374, 614), (614, 1068)]),
    (1069, 1706): ((1068, 1706), [(1069, 1706)]),
    (1706, 2157): ((1706, 2158), [(1706, 2157)]),
}
CODEC_EVIDENCE = (
    ('14127755542', '017a78d3c863b6ca3c8cb5a2e2db5c7a0bf95988612a7e603e68e7259489477d'),
    ('14127627878', 'a9213fbb44c74a9ad62031227dbb04e89dd2f6b381dce6f77c737f38db63ee33'),
    ('14128899902', 'cd5c86cf36ed2833a01e4b3cc74755ba533e22742d8a4018ac74ba6c098c385a'),
)


def codec_static_regions(path, shard, source):
    if path != CODEC_TARGET or digest(source) != CODEC_SOURCE_HASH:
        return []
    try:
        return [region for region in workflow.shard_static_regions(shard, source) if region in CODEC_REGIONS]
    except (KeyError, ValueError, TypeError):
        return []


def approved_codec_static_owner(path, record, shard, item, source):
    """Accept only the source-bound, static-only owners in the correction."""
    regions = codec_static_regions(path, shard, source)
    if (len(regions) != 1 or record['source_sha256'] != CODEC_SOURCE_HASH
            or item['timing_inputs_sha256'] != CODEC_TIMING_INPUTS_HASH
            or item['main_mutants'] != 0 or item['main_work_seconds'] != 0
            or shard not in CODEC_COHORTS or workflow.COHORTS.get(shard) != CODEC_COHORTS[shard]
            or item['setup_seconds'] != 60 or item['isolated_seconds'] != CODEC_ISOLATED[shard]
            or f'[{regions[0][0]},{regions[0][1]})' not in item['basis']):
        return False
    if not all(any(e['kind'] == 'hosted_complete' and e['source_commit'] == 'dbc25c2005c3409ffd5f079c40b061d82c4b02aa'
                   and e['sha256'] == sha and e['locator'] == (
                       'https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43625662806 artifact ' + artifact)
                   for e in record['evidence'])
               for artifact, sha in CODEC_EVIDENCE):
        return False
    try:
        span, expected_regions = CODEC_OWNERS[regions[0]]
        return (workflow.shard_span(shard, source) == span
                and workflow.shard_static_regions(shard, source) == expected_regions)
    except (KeyError, ValueError, TypeError):
        return False

REPEAT_TARGET = 'VerifyRun/B10Final/B10FinalRepeatEvidence.cs'
# Whole-job bounds conservatively charge promoted/crossing identities at 107s.
# Counts for merged and crossing shards bound all native identities, not tested counts.
REPEAT_BOUNDS = {
    'b10-final-repeat-evidence-p1': ((0, 5565), (44, 1255, 1, 107, 0, 1362)),
    'b10-final-repeat-evidence-p2': ((5565, 13837), (167, 961, 1, 107, 0, 1068)),
    'b10-final-repeat-evidence-p22': ((41582, 42920), (41, 2957, 2, 229, 0, 1708)),
    'b10-final-repeat-evidence-p23': ((42920, 44372), (39, 2753, 2, 229, 0, 1606)),
}

REPEAT_BOUND_JOBS = {
    'b10-final-repeat-evidence-p1': (('132582438060', '5f0524883832ef096c14da1c8bd6a86ba0a86e7c8bcb14a28b7c0e4972ab70ca'), ('132582438086', '54d604bdc8ab6abd1fb463aae881875ad02196a8221a70341bcbb62282a4638a')),
    'b10-final-repeat-evidence-p2': (('132582438127', '1b5893a9410de6d5203058a98173d9031db407c2b9c6b5e191786f2ec8542dae'), ('132582438524', 'ebc28d4ca57b5cf4ab5d855ce9c662962eb78d3de1f7c0584cd97ff5d5c2c89b')),
    'b10-final-repeat-evidence-p22': (('132582438152', '3fdf2cae2513f6a62151d65de56bbb3639bbe5437db4168305b8ac4268fc7726'),),
    'b10-final-repeat-evidence-p23': (('132582438152', '3fdf2cae2513f6a62151d65de56bbb3639bbe5437db4168305b8ac4268fc7726'),),
}


def approved_repeat_merged_owner(path, record, shard, item, source):
    if (path != REPEAT_TARGET or shard not in REPEAT_BOUNDS
            or digest(source) != PROVISIONAL_TARGETS[REPEAT_TARGET][0]
            or item['timing_inputs_sha256'] != PROVISIONAL_TIMING_INPUTS_HASH
            or tuple(item[k] for k in NUMERIC_FIELDS) != REPEAT_BOUNDS[shard][1]):
        return False
    span = REPEAT_BOUNDS[shard][0]
    if span is not None and workflow.shard_span(shard, source) != span:
        return False
    jobs_ok = all(any(e['kind'] == 'hosted_complete' and e['source_commit'] == '4aa6218f9c0750f80b072e0bab1e26e754de8f94'
                      and e['locator'] == 'https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43639113318/job/' + job
                      and e['sha256'] == sha for e in record['evidence']) for job, sha in REPEAT_BOUND_JOBS[shard])
    return jobs_ok and any(e['kind'] == 'hosted_complete'
               and e['source_commit'] == '4aa6218f9c0750f80b072e0bab1e26e754de8f94'
               and e['locator'] == 'https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43639113318 artifact 14132774324'
               and e['sha256'] == '68c86893d721ecc2c06ee043e68a5b7259420c1fed755186926d42d883b6b060'
               for e in record['evidence'])


# Source-bound split estimates use measured tested work and job overhead.
TAIL_SPLITS = {
    'b10-final-repeat-evidence-p10': (REPEAT_TARGET, (24938, 26076), (38, 1951, 2, 183.5, 0, 1159), '14134281282', '2bad7544a96c4c7ff6b84b976667c3f11be18ad77e81febec9c6c9f0b9793d6b'),
    'b10-final-repeat-evidence-p11': (REPEAT_TARGET, (26076, 27770), (42, 2096, 2, 183.5, 0, 1232), '14134281282', '2bad7544a96c4c7ff6b84b976667c3f11be18ad77e81febec9c6c9f0b9793d6b'),
    'b10-final-projection-codec-p13': (CODEC_TARGET, (11973, 12732), (39, 2799, 2, 197, 0, 1597), '14133942300', '8cc93fd4ffb21dd8afcc793d8c30906d5cb6f9c79bb43d0947c6c0e0229ce427'),
    'b10-final-projection-codec-p14': (CODEC_TARGET, (12732, 13486), (32, 2279, 2, 197, 0, 1337), '14133942300', '8cc93fd4ffb21dd8afcc793d8c30906d5cb6f9c79bb43d0947c6c0e0229ce427'),
}

def approved_tail_split(path, record, shard, item, source):
    try:
        target, span, numbers, artifact, sha = TAIL_SPLITS[shard]
        return (path == target and digest(source) == PROVISIONAL_TARGETS[path][0]
                and workflow.shard_span(shard, source) == span
                and tuple(item[k] for k in NUMERIC_FIELDS) == numbers
                and any(e['kind'] == 'hosted_complete' and e['source_commit'] == 'ed79ae741a082f1cc55d753bb64dec5a74d5a49c'
                        and e['locator'] == 'https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43642679359 artifact ' + artifact
                        and e['sha256'] == sha for e in record['evidence']))
    except (KeyError, ValueError, TypeError):
        return False


# These complete native inventories are taken from receipt-verified hosted reports.
NATIVE_GEOMETRY_BINDINGS = {
    'VerifyRun/B10Final/B10FinalRepeatEvidence.cs': ('14127456699', '3268e1a3b6c52c469e74f6b5680aa40d2096a1901780c8c0d6416c394ed88d90', 'c9ac4182741b1f87d383ad950806a069d786e4cf8dfc55c5f0a17641f47922a3', '2bc0f8acfd79364d414b7cd46dde2804c930adc2a1fbbb9f6ad05d67a79d298a', 1306),
    'Common/Phase/B10FinalProjectionCodec.cs': ('14127755542', '017a78d3c863b6ca3c8cb5a2e2db5c7a0bf95988612a7e603e68e7259489477d', 'ab0e4d0677136a516821fff731e36d439ff57e40857c8e77bdda7e4c5183c37a', 'd5a7f544377a3d8b2c66e120e92efcee3f0a07ecabe5b45f36a40f2334251b8f', 730),
    'Judge/B10FinalJudge.cs': ('14127550132', '5daf8d8f214957e7e8f6a91db1d2093fa3c0cf0827267a07ee77da9ef14ab119', 'e9ec6237585270a6ab9e2dea44998171e276656fab9da65b2aea3a96bd19cf93', 'b57b1426e4cd0f4a5a21e06aa665f7bedf5568fcb62bc5beffe1e2885a5c9d40', 710),
}


# Digests of the reviewed compact proofs; the full inventories remain in hosted artifacts.
NATIVE_PROOF_HASHES = {
    'VerifyRun/B10Final/B10FinalRepeatEvidence.cs': '568aa15ae5e1d03f26d08ec3bf1d433cd4a494e99dfb9cd972f570a56a0362d3',
    'Common/Phase/B10FinalProjectionCodec.cs': 'dac202d79ce5272b8c91b8207d0172135de14f83dc24e25db7fc2b3b0c765f80',
    'Judge/B10FinalJudge.cs': 'e829a0e8e7f17fc51b6ac648955287f6ef6c52014982a9849ceac75d6e80c1ae',
}


def native_geometry_valid(path, record, source):
    try:
        artifact, archive, report, inventory, count = NATIVE_GEOMETRY_BINDINGS[path]
        geometry = record['native_geometry']
        if (digest(canonical(geometry)) != NATIVE_PROOF_HASHES[path]
                or geometry['source_commit'] != 'dbc25c2005c3409ffd5f079c40b061d82c4b02aa'
                or geometry['source_sha256'] != digest(source)
                or (geometry['artifact_id'], geometry['archive_sha256'], geometry['report_sha256'],
                    geometry['inventory_sha256'], geometry['native_count']) != (artifact, archive, report, inventory, count)
                or geometry['layout_sha256'] != PROVISIONAL_LAYOUT_HASHES[path]
                or sum(geometry['owner_counts'].values()) != count):
            return False
        if not any(e['kind'] == 'hosted_complete' and e['source_commit'] == geometry['source_commit']
                   and e['sha256'] == archive and e['locator'] == ('https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43625662806 artifact ' + artifact)
                   for e in record['evidence']):
            return False
        if path in (REPEAT_TARGET, CODEC_TARGET):
            artifact_id = geometry['ownership_artifact_id']
            archive_hash = geometry['ownership_archive_sha256']
            if not any(e['kind'] == 'hosted_complete' and e['source_commit'] == 'ed79ae741a082f1cc55d753bb64dec5a74d5a49c'
                       and e['locator'] == 'https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43642679359 artifact ' + artifact_id
                       and e['sha256'] == archive_hash for e in record['evidence']):
                return False
        generated = {name: digest(canonical(workflow.shard_config(name, source)))
                     for name, target in workflow.SHARDS.items() if target == path}
        if digest(canonical(generated)) != geometry['layout_sha256']:
            return False
        codec_cohorts = {shard: owners for shard, owners in workflow.COHORTS.items()
                         if workflow.SHARDS.get(shard) == CODEC_TARGET}
        if path == CODEC_TARGET and (codec_cohorts != CODEC_COHORTS
                                     or geometry['cohorts_sha256'] != digest(canonical(codec_cohorts))):
            return False
        key = next(key for key, (target, _) in workflow.TARGETS.items() if target == path)
        spans = workflow.primary_spans(key, source)
        length = workflow.utf16_length(workflow.target_text(source))
        if not spans or spans[0][0] != 0 or spans[-1][1] != workflow.SPAN_END or spans[-1][0] >= length or any(
                lo >= hi or (i and spans[i - 1][1] != lo) for i, (lo, hi) in enumerate(spans)):
            return False
        regions = workflow.static_regions(workflow.target_text(source))
        return all(sum(lo <= a and b <= hi for lo, hi in spans) == 1 for a, b in regions)
    except (KeyError, TypeError, ValueError, StopIteration):
        return False


def fresh_pinned_timing(config, path, record, shard, item, source, head):
    """Use generic measured qualification only after the pinned source changes."""
    if config['schema_version'] != 2 or 'geometry_status' in record:
        return False
    if shard in CODEC_NEIGHBOR:
        pinned_path, pinned_source = CODEC_TARGET, PROVISIONAL_TARGETS[CODEC_TARGET][0]
    elif shard in SIX_TAIL_BINDINGS:
        pinned_path, pinned_source = SIX_TAIL_BINDINGS[shard][:2]
    else:
        return False
    proof = config['timing_evidence'].get(shard, {})
    context = config['timing_inputs'].get(item['timing_inputs_sha256'], {})
    if (shard in paired_tail_changes(head) or shard in paired_recovery_changes(head)
            or (paired_recovery_changes(head) and shard in PAIRED_RECOVERY_RETAINED)):
        return path == pinned_path and timing_context_linked(context, shard, path, record, item, proof, {}, head)
    return (path == pinned_path and digest(source) != pinned_source
            and proof.get('kind') == 'measured'
            and timing_context_linked(context, shard, path, record, item, proof, {}, head)
            and committed_effective_config(context, path, shard, head))


def committed_context_matches(context):
    """A claimed measurement commit must reconstruct both complete measured maps."""
    try:
        return proof_tree(context['source_commit'])[2] == (context['shared_inputs'], context['target_sources'])
    except (KeyError, TypeError, ValueError, SyntaxError, UnicodeError, subprocess.CalledProcessError):
        return False


def measured_cut_timing_linked(context, shard, path, record, item, timing, baseline, measured_ref):
    """Bind a changed selection to the diagnostic commit even when measured maps are shared."""
    measured = proof_tree(measured_ref)
    return (timing.get('kind') == 'measured' and timing.get('source_commit') == measured_ref
            and measured[4].get(shard) == path
            and measured[2] == (context['shared_inputs'], context['target_sources'])
            and 0 < timing['observed_seconds'] <= min(2650, item['estimated_seconds'])
            and item['estimated_seconds'] <= 2700
            and 1 <= timing['observed_workers'] <= 2
            and has_shard_timing(shard, path, record, item, timing, baseline))


def timing_context_linked(context, shard, path, record, item, timing, baseline, head=None):
    commit = context.get('source_commit')
    changed_tail = shard in paired_tail_changes(head)
    recovery = paired_recovery_changes(head)
    fresh_recovery = shard in recovery
    retained_recovery = bool(recovery) and shard in PAIRED_RECOVERY_RETAINED
    if changed_tail or fresh_recovery or retained_recovery or timing.get('source_commit') in {PAIRED_TAIL_SOURCE, PAIRED_RECOVERY_SOURCE}:
        if not (changed_tail or fresh_recovery or retained_recovery):
            return False
        expected_source = PAIRED_RECOVERY_SOURCE if fresh_recovery else PAIRED_TAIL_SOURCE
        source = proof_tree(expected_source)
        retained = PAIRED_RECOVERY_RETAINED.get(shard) if retained_recovery else None
        return (timing.get('kind') == 'measured' and timing.get('source_commit') == expected_source
                and source[4].get(shard) == path
                and source[2] == (context.get('shared_inputs'), context.get('target_sources'))
                and committed_context_matches(context)
                and 0 < timing['observed_seconds'] <= min(2650, item['estimated_seconds'])
                and 1 <= timing['observed_workers'] <= 2
                and (retained is None or (timing['artifact_sha256'] == retained[0]
                     and timing['observed_seconds'] == retained[1]
                     and timing['observed_workers'] == 2
                     and item['main_mutants'] == retained[2]
                     and item['estimated_seconds'] == retained[3]))
                and has_shard_timing(shard, path, record, item, timing, baseline))
    if timing.get('kind') == 'measured':
        if commit == REVIEW_CORRECTION and path == CODEC_TARGET and head:
            try:
                if proof_tree(head) != proof_tree(REVIEW_CORRECTION):
                    return False
            except (KeyError, TypeError, ValueError, SyntaxError, UnicodeError, subprocess.CalledProcessError):
                return False
        return ((timing.get('source_commit') == commit
                 or retained_rebalance_timing(context, shard, path, record, item, timing, head))
                and has_shard_timing(shard, path, record, item, timing, baseline))
    if timing == {'kind': 'historical'}:
        return (commit == HISTORICAL_QUALIFICATION_COMMIT
                and has_shard_timing(shard, path, record, item, timing, baseline))
    return False


def retains_measurement_context(context, prior, shared):
    """Keep the measured inputs and assessments whose subject has not changed."""
    if (any(context.get(key) != prior.get(key) for key in ('source_commit', 'shared_inputs', 'target_sources'))
            or context['assessments']['target_sources'] != prior['assessments']['target_sources']):
        return False
    return all(context['assessments']['shared_inputs'].get(path) == assessment
               for path, assessment in prior['assessments']['shared_inputs'].items()
               if assessment['current_sha256'] == shared.get(path))


def measured_cut_ledger_errors(config, prior, shared, changed, receipts_sha256):
    """Check exact retained records and authenticate each changed shard's timing receipt."""
    if config['schema_version'] != 2 or config['timing_evidence'].keys() != prior['timing_evidence'].keys():
        return {'missing_measurement'}
    if config['targets'].keys() != prior['targets'].keys():
        return {'layout_mismatch'}
    receipts = {}
    reasons = set()
    for path, original in prior['targets'].items():
        record = config['targets'][path]
        if record['shards'].keys() != original['shards'].keys():
            reasons.add('layout_mismatch')
            continue
        if record['source_sha256'] != original['source_sha256']:
            reasons.add('stale_inputs')
        retained = original['evidence']
        added = record['evidence'][len(retained):]
        by_digest = {entry['sha256']: entry for entry in added}
        if (record['evidence'][:len(retained)] != retained
                or len(added) != len(by_digest) or len(added) != len(changed & record['shards'].keys())):
            reasons.add('missing_measurement')
        for shard, item in record['shards'].items():
            timing = config['timing_evidence'][shard]
            if shard in changed:
                receipts[shard] = {'target': path, 'item': item, 'timing': timing,
                                   'evidence': by_digest.get(timing.get('artifact_sha256'))}
                continue
            binding = item['timing_inputs_sha256']
            context = config['timing_inputs'].get(binding)
            previous_context = prior['timing_inputs'].get(binding)
            if (item != original['shards'][shard] or timing != prior['timing_evidence'][shard]
                    or context is None or previous_context is None
                    or not retains_measurement_context(context, previous_context, shared)):
                reasons.add('missing_measurement')
    if receipts.keys() != changed or digest(canonical(receipts)) != receipts_sha256:
        reasons.add('missing_measurement')
    return reasons


# The three main-only attempts supply 29 S2 rows, one S3 row and five S4 rows.
# The canonical digest authenticates the entire same-target {target,item,timing,evidence}
# tuple derived from each provider ZIP, including its tested identities and report members.
CONSUMER_RECEIPTS = {
    'consumer-judgement-crossing': 'ce393514febdadb7d1099ac3587cdb596976d78e1a689118df0c3445879f0905',
    'consumer-judgement-p1': 'a1165cdbeca93996dec7d9d02aa7d6765b303f696d234f5c58a6b2a7dc320c06',
    'consumer-judgement-p10': '6c2e6365328d2f1487de43f75befdab996d6e501ea41b5b5b67ba24bcfdf56d8',
    'consumer-judgement-p11': '5d67658805ae1fe63cbc6c628bda4be5a1234b3d82d596af31736ee62dd05fc9',
    'consumer-judgement-p12': 'b9157e4b372be2d407ede084e23a0a16db2879d74c81faf71e4f009b056565d6',
    'consumer-judgement-p13': '8accf4492decc0c98fd92e6a7c50ffedbec901e10786a946c15b244b1b1d0e26',
    'consumer-judgement-p14': '66a2802ecb343efff5acc252cf6c6ef74dcb7f5e7bd0d52477e07b8412be1ade',
    'consumer-judgement-p15': 'f6574b0dd5f9f44050212292ee3773cc6d38749f416eaf00f935afcd1adfed3e',
    'consumer-judgement-p16': '5ea95d47c83e65de94e548c9abf646e4c753183e60a6258d4f856b287a0b6ae2',
    'consumer-judgement-p17': 'c41610e509a91db63e04735bf2206fa5b44bbfad19d2ca9365d9d2709d4f1a1f',
    'consumer-judgement-p2': 'e1579c1a9e9094642b1f60089df01e819cf32ae558ac2a76fc8ebe524aaff799',
    'consumer-judgement-p3': 'e5b9e56c235c619c560c17179afde8ee453db086a6be8e575b3dd8d590d76184',
    'consumer-judgement-p4': '97af2b81654fc3ac20e794b6f3529afb2778e8f5bf5a77fb06f17d923e72dcb0',
    'consumer-judgement-p5': '89cf1b990793b1ae17c9340e21f0c9a74a5c88079aa3137ea4bca34f8cca3632',
    'consumer-judgement-p6': 'f40bad85cb57960a49d3e369b915c85441abe5a73b7fdcc0da81ab4a078f8e45',
    'consumer-judgement-p7': '4d69e3dda7a97d90c3b403400de1678a99647c19d03a2ca35ddfa03a648c7179',
    'consumer-judgement-p8': '653462c40c4c66c87c29f47978cc8aef87a0abf8224ec3120432882deaa33770',
    'consumer-judgement-p9': '8b8986cc6d6da886301538706341fe4c5905e2a8ea6aaa4065842eb21fa63282',
    'consumer-phase-evidence-crossing': 'a73e2a558793a3a256317df215ba13615cfbe12026331048d3ddb79bdd42e930',
    'consumer-phase-evidence-p1-a': '51887ee44bd8b38ab6078543a026dd530738d3b0ff8fe180565e3ff15219ee85',
    'consumer-phase-evidence-p1-b': 'c42b22e39b42667fb41325c4f453d5d0c8c3918d2e9fb76f95c44867126e8524',
    'consumer-phase-evidence-p10': 'f65a092b8ffc2ec8dbf23d4fef4bb62138cd0013259c092f72e91c1fb99e5184',
    'consumer-phase-evidence-p11': 'd77809cd478a8c8d159a815885692c283bc38f4ea35c773f592d59e1fc96921c',
    'consumer-phase-evidence-p12': 'a428df8906cb80dae1f16e40b013150d235a2180486d87b255baba8745e5e991',
    'consumer-phase-evidence-p13': '9990a7b1bfa46a556209ab687071d5d9d01c199fc2acac599d98e40a65a1e9d1',
    'consumer-phase-evidence-p2-a': '209cf510861e15e5086260a98d306607cb2fad17c80e9504532311d815ae4d2f',
    'consumer-phase-evidence-p2-b': 'bf74b984eff6a28fbbf36a2513edfe6008462636eeb5d37a4482782df162fe7e',
    'consumer-phase-evidence-p3': '4963521a2bc8ba35255a92b0c5a0a5d1dcbef8f155c142d8001e02401b58ec51',
    'consumer-phase-evidence-p4': '395a15c077d435a52d582ae287a4e79910b937bd9935518b2af0dea058c4a5a0',
    'consumer-phase-evidence-p5': '115b53d260c764801b1b7e837b99da8c7f702639394dc068972df00249156352',
    'consumer-phase-evidence-p6': '0e5ca4e07592ea2e325736578d97faa0acb18ed0cd33b297e5df5427a2d65469',
    'consumer-phase-evidence-p7': 'b1c73bb9bc92e9eb046ab84c7215997781e8e6d30df1720ca4564a876c5e95ea',
    'consumer-phase-evidence-p8': 'aafaeca3eed072ecfdcef7f17e1ef0f68792d069acf1069cf18f5daadfbcb7ce',
    'consumer-phase-evidence-p9': '0eb57293d5a3684f8fc65a5f5360fa21836c8aa0ea5ec1e0a04864c078ff173b',
    'consumer-repeat-extension': 'e5b9f43ca07d772b74397942c17428d3c955356cab453af708ed51ba1ecec919',
}
CONSUMER_S4_SHARDS = frozenset({
    'consumer-judgement-p2', 'consumer-judgement-p3', 'consumer-judgement-crossing',
    'consumer-phase-evidence-p4', 'consumer-phase-evidence-p5',
})
CONSUMER_S3_SHARD = 'consumer-phase-evidence-crossing'


def consumer_sizing_source(shard):
    if shard in CONSUMER_S4_SHARDS:
        return CONSUMER_S4
    if shard == CONSUMER_S3_SHARD:
        return CONSUMER_S3
    return CONSUMER_S2


@functools.lru_cache(maxsize=2048)
def consumer_physical_descriptor(runner, name, source):
    """Generate one physical invocation, including the ordered isolated bootstrap."""
    cohort = runner.COHORTS.get(name)
    isolated = None
    if cohort:
        owner, references = cohort
        isolated = (owner, references, runner.cohort_definition(owner),
                    runner.cohort_bootstrap(owner, references[0]))
    return (runner.SHARDS[name], runner.PARTS[name], runner.shard_config(name, source),
            runner.shard_span(name, source), runner.shard_static_regions(name, source), isolated)


def c04_runner_admitted():
    """True when the runner at C04_S is the one reviewed transition from the runner at C06_S."""
    return (C04_S is not None and C06_S is not None and c04_runner_transition(
        blob(C06_S, RUNNER), blob(C04_S, RUNNER),
        blob(C06_S, C04_PHASE_EVIDENCE_PATH), blob(C04_S, C04_PHASE_EVIDENCE_PATH)))


def c02_runner_admitted():
    """True when the runner at C02_S is the one reviewed transition from the runner at C04_S (3D.7 K3)."""
    return (C02_S is not None and C04_S is not None and c02_runner_transition(
        blob(C04_S, RUNNER), blob(C02_S, RUNNER),
        blob(C04_S, C04_PHASE_EVIDENCE_PATH), blob(C02_S, C04_PHASE_EVIDENCE_PATH),
        blob(C02_S, C02_JUDGEMENT_PATH)))


def c07_runner_admitted():
    """True when the runner at C07_S is the one reviewed transition from the runner at C02_S (3D.7 K3)."""
    return (C07_S is not None and C02_S is not None and c07_runner_transition(
        blob(C02_S, RUNNER), blob(C07_S, RUNNER),
        blob(C02_S, C04_PHASE_EVIDENCE_PATH), blob(C07_S, C04_PHASE_EVIDENCE_PATH),
        blob(C07_S, C02_JUDGEMENT_PATH)))


@functools.lru_cache(maxsize=4)
def consumer_sizing_descriptors(ref):
    """Only execute one of the immutable, reviewed measurement runners: S2, S3, S4 and, once set, C06_S, C04_S, C02_S and C07_S.

    C04_S runs only when its runner is byte-equal to the one at C06_S, or, once C04_RUNNER_EXECUTION_SHA256 is set,
    is the one runner that c04_runner_transition admits (decision issues/651#issuecomment-7425773824).
    C02_S runs only when its runner is byte-equal to the one at C04_S or is the one runner that c02_runner_transition admits.
    C07_S runs only when its runner is byte-equal to the one at C02_S or is the one runner that c07_runner_transition admits.
    C14_S runs only when its runner is byte-equal to the one at C07_S or is the one runner that c14_runner_transition admits.
    """
    if (ref not in (CONSUMER_S2, CONSUMER_S3, CONSUMER_S4) and (C06_S is None or ref != C06_S)
            and not (C14_S is not None and C07_S is not None and ref == C14_S
                     and (blob(ref, RUNNER) == blob(C07_S, RUNNER) or c14_runner_admitted()))
            and not (C07_S is not None and C02_S is not None and ref == C07_S
                     and (blob(ref, RUNNER) == blob(C02_S, RUNNER) or c07_runner_admitted()))
            and not (C02_S is not None and C04_S is not None and ref == C02_S
                     and (blob(ref, RUNNER) == blob(C04_S, RUNNER) or c02_runner_admitted()))):
        if (C04_S is None or ref != C04_S or C06_S is None
                or (blob(ref, RUNNER) != blob(C06_S, RUNNER) and not c04_runner_admitted())):
            raise ValueError('unknown consumer sizing source')
    runner = ModuleType('consumer_sizing_' + ref)
    runner.__file__ = workflow.__file__
    exec(compile(blob(ref, RUNNER), runner.__file__, 'exec'), runner.__dict__)
    return consumer_descriptors_at(ref, runner)


def consumer_descriptors_at(ref, runner):
    declarations, _, _, _, matrix = proof_tree(ref)
    owners = committed_physical_owners(declarations, matrix)
    if owners != {name: (path, runner.PARTS[name]) for name, path in runner.SHARDS.items()}:
        raise ValueError('consumer sizing physical ownership mismatch')
    sources = {path: blob(ref, 'src/Parchwell.Verifier/' + path) for path in set(matrix.values())}
    return {name: consumer_physical_descriptor(runner, name, sources[path]) for name, path in matrix.items()}


@functools.lru_cache(maxsize=8)
def consumer_launcher(data):
    """Compare the local-shard entry point and its CLI path without freezing other commands."""
    module = ast.parse(data).body
    functions = {node.name: node for node in module if isinstance(node, ast.FunctionDef)}
    local, main = functions['local_shard'], functions['main']
    command = "args.command == 'local-shard'"
    unrelated = set()
    selected = [local]
    for node in main.body:
        # Each subcommand gets a distinct parser. Arguments on a different parser
        # cannot change the invocation of local-shard.
        if (isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                and isinstance(node.value, ast.Call) and ast.unparse(node.value.func) == 'commands.add_parser'
                and node.value.args and isinstance(node.value.args[0], ast.Constant)
                and node.value.args[0].value != 'local-shard'):
            unrelated.add(node.targets[0].id)
            continue
        if (isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)
                and isinstance(node.value.func, ast.Attribute) and node.value.func.attr == 'add_argument'
                and isinstance(node.value.func.value, ast.Name) and node.value.func.value.id in unrelated):
            continue
        if isinstance(node, ast.If):
            test = ast.unparse(node.test)
            if test == command:
                selected.append(node)
                break
            if not node.orelse and re.fullmatch(r"args\.command == '[a-z-]+'", test):
                continue
        selected.append(node)
    else:
        raise ValueError('missing local-shard dispatch')
    # Include ROOT, imported dependencies and the module entry point. The measured
    # function calls its execution helpers through workflow, whose bytes are pinned.
    used = {n.id for stmt in selected for n in ast.walk(stmt) if isinstance(n, ast.Name)}
    imports = []
    for node in module:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            imports.extend((getattr(node, 'module', None), alias.name, alias.asname)
                           for alias in node.names if (alias.asname or alias.name.split('.')[0]) in used)
        elif isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id in used for t in node.targets):
            selected.append(node)
        elif isinstance(node, ast.If) and ast.unparse(node.test) == "__name__ == '__main__'":
            selected.append(node)
    return tuple(imports), tuple(ast.dump(node) for node in selected)


@functools.lru_cache(maxsize=8)
def consumer_measurement_layout(head):
    """Prove that each complete measured invocation still selects its physical group."""
    try:
        refs = CONSUMER_S2, CONSUMER_S3, CONSUMER_S4
        for earlier, later in zip(refs, (*refs[1:], head)):
            git('merge-base', '--is-ancestor', earlier, later)
        trees = [proof_tree(ref) for ref in refs]
        maps = trees[0][2]
        if (any(tree[2] != maps for tree in trees[1:])
                or maps[0][RUNNER] != CONSUMER_RUNNER_EXECUTION_SHA256):
            return None
        current = proof_tree(head)
        if (current[4] != trees[-1][4] or current[3] != trees[-1][3]
                or any(current[2][0].get(p) != maps[0].get(p) for p in NON_RENEWABLE)
                or current[2][1] != maps[1]):
            return None
        for path in (WORKFLOW, COMPANION_WORKFLOW, CAMPAIGN_VALIDATOR,
                     'tests/Parchwell.Verifier.Tests/Mutation/c5_equivalence.py',
                     'tests/Parchwell.Verifier.Tests/Mutation/c5-fast-suite-excluded.json'):
            if len({blob(ref, path) for ref in (*refs, head)}) != 1:
                return None
        if len({consumer_launcher(blob(ref, RUNTIME)) for ref in (*refs, head)}) != 1:
            return None
        old, interim, qualified = [consumer_sizing_descriptors(ref) for ref in refs]
        live = consumer_descriptors_at(head, workflow)
        if (set(old) != set(interim) or set(old) != set(qualified) or len(old) != 359
                or qualified != live or blob(head, RUNNER) != Path(workflow.__file__).read_bytes()):
            return None
        from_s2 = {shard for shard in old if old[shard] != qualified[shard]}
        from_s3 = {shard for shard in interim if interim[shard] != qualified[shard]}
        if (from_s2 != {shard for shard in old if old[shard] != interim[shard]}
                or from_s2 != CONSUMER_S4_SHARDS | {CONSUMER_S3_SHARD}
                or from_s3 != {shard for shard in CONSUMER_S4_SHARDS if shard.startswith('consumer-judgement-')}):
            return None
        return maps
    except BRIDGE_ERRORS:
        return None


C06_TARGET_PATHS = ('Judge/ConsumerPhaseEvidence.cs', 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs')


def c06_descends(head):
    """True when the C06 re-cut source S is set and is an ancestor of `head` (or is `head`)."""
    if C06_S is None or not re.fullmatch(r'[0-9a-f]{40}', head or ''):
        return False
    try:
        git('merge-base', '--is-ancestor', C06_S, head)
    except (subprocess.CalledProcessError, OSError):
        return False
    return True


@functools.lru_cache(maxsize=8)
def c06_measurement_layout(head):
    """The measured maps of S4 (the extension record) and of C06_S (the shards of the two re-cut targets), or None.

    Returns (maps_at_s4, maps_at_s), each a (shared_inputs, target_sources) pair, or None. For a head that does not
    descend from S nothing changes: the caller keeps using consumer_measurement_layout.
    """
    try:
        if not c06_descends(head) or CONSUMER_S4 == C06_S:
            return None
        git('merge-base', '--is-ancestor', CONSUMER_S4, C06_S)
        at_s4, at_s, current = proof_tree(CONSUMER_S4), proof_tree(C06_S), proof_tree(head)
        old, new = at_s4[2], at_s[2]
        if (old[0].get(RUNNER) != CONSUMER_RUNNER_EXECUTION_SHA256 or new[0].get(RUNNER) != C06_RUNNER_EXECUTION_SHA256
                or not c06_runner_transition(blob(CONSUMER_S4, RUNNER), blob(C06_S, RUNNER))):
            return None
        # Every non-renewable input of S equals S4's, except the runner (proved above). The head equals S.
        if (any(new[0].get(p) != old[0].get(p) for p in NON_RENEWABLE if p != RUNNER)
                or any(current[2][0].get(p) != new[0].get(p) for p in NON_RENEWABLE)
                or current[2][1] != new[1] or current[3] != at_s[3] or current[4] != at_s[4]):
            return None
        for path in (WORKFLOW, CAMPAIGN_VALIDATOR,
                     'tests/Parchwell.Verifier.Tests/Mutation/c5_equivalence.py',
                     'tests/Parchwell.Verifier.Tests/Mutation/c5-fast-suite-excluded.json'):
            if len({blob(ref, path) for ref in (CONSUMER_S4, C06_S, head)}) != 1:
                return None
        # The companion workflow gains the matrix rows of the re-cut layout (3C.7a R3): outside its matrix it is the
        # same at S4, the C06 source and the head, and the head carries the source's bytes. The rows themselves are
        # checked by the consumer rule of additive_bridge.
        companion = [blob(ref, COMPANION_WORKFLOW) for ref in (CONSUMER_S4, C06_S, head)]
        if len({outside_matrix(data) for data in companion}) != 1 or companion[1] != companion[2]:
            return None
        if len({consumer_launcher(blob(ref, RUNTIME)) for ref in (CONSUMER_S4, C06_S, head)}) != 1:
            return None
        before, after = consumer_sizing_descriptors(CONSUMER_S4), consumer_sizing_descriptors(C06_S)
        live = consumer_descriptors_at(head, workflow)
        changed = set(C06_TARGET_PATHS)
        matrix_before, matrix_after = proof_tree(CONSUMER_S4)[4], proof_tree(C06_S)[4]
        # The names of the two C06 targets may differ (the p3 split and the added spans add eight); every
        # other name is the same at S4 and the C06 source, with an equal descriptor. The source holds 367 physical
        # shards (3C.7a R2).
        kept = {name for name, path in matrix_before.items() if path not in changed}
        if (kept != {name for name, path in matrix_after.items() if path not in changed}
                or len(after) != 367 or after != live
                or blob(head, RUNNER) != Path(workflow.__file__).read_bytes()
                or any(before[name] != after[name] for name in kept)):
            return None
        return old, new
    except BRIDGE_ERRORS:
        return None


def c04_active():
    """True when the C04 constants are all set (K1); until then the C04 rule never applies."""
    return C04_S is not None and C04_RECEIPTS is not None and C04_PROVIDER_INVENTORY_SHA256 is not None


def c04_runner_head(head):
    """True when the C04 rule applies to `head` and the runner transition of decision issues/651#issuecomment-7425773824 is set."""
    return C04_RUNNER_EXECUTION_SHA256 is not None and c04_descends(head)


def c04_descends(head):
    """True when the C04 rule applies and `head` is C04_S or a descendant of it, with C04_S a descendant of C06_S (K2)."""
    if not c04_active() or C06_S is None or not re.fullmatch(r'[0-9a-f]{40}', head or ''):
        return False
    try:
        git('merge-base', '--is-ancestor', C06_S, C04_S)
        git('merge-base', '--is-ancestor', C04_S, head)
    except (subprocess.CalledProcessError, OSError):
        return False
    return True


C04_UNCHANGED_FILES = (WORKFLOW, CAMPAIGN_VALIDATOR,
                       'tests/Parchwell.Verifier.Tests/Mutation/c5_equivalence.py',
                       'tests/Parchwell.Verifier.Tests/Mutation/c5-fast-suite-excluded.json')


@functools.lru_cache(maxsize=8)
def c04_measurement_layout(head):
    """The measured maps of S4 (the extension record) and of C04_S (the shards of the two C04 targets), or None (K3).

    Returns (maps_at_s4, maps_at_c04_s), each a (shared_inputs, target_sources) pair, or None. The only runner
    transition admitted is c04_runner_transition's, and only once C04_RUNNER_EXECUTION_SHA256 is set (decision
    issues/651#issuecomment-7425773824); the head equals C04_S in every non-renewable input, target source and matrix.
    The companion workflow may differ from C06_S in its matrix rows only (rows checked by additive_bridge), and the
    names of the shards of the two targets may differ; every other physical shard keeps its name and descriptor.
    """
    try:
        if not c04_descends(head) or CONSUMER_S4 == C06_S:
            return None
        at_s4, at_c06, at_s, current = (proof_tree(ref) for ref in (CONSUMER_S4, C06_S, C04_S, head))
        transition = C04_RUNNER_EXECUTION_SHA256 is not None
        if transition:
            # The runner is the one reviewed transition; every other non-renewable input is byte-equal at C06_S, C04_S and the head.
            if (at_c06[2][0].get(RUNNER) != C06_RUNNER_EXECUTION_SHA256 or at_s[2][0].get(RUNNER) != C04_RUNNER_EXECUTION_SHA256
                    or current[2][0].get(RUNNER) != C04_RUNNER_EXECUTION_SHA256 or not c04_runner_admitted()):
                return None
        paths = [path for path in NON_RENEWABLE if not (transition and path == RUNNER)]
        if any(len({tree[2][0].get(path) for tree in (at_c06, at_s, current)}) != 1 for path in paths):
            return None
        if current[2][1] != at_s[2][1] or current[3] != at_s[3] or current[4] != at_s[4]:
            return None
        for path in C04_UNCHANGED_FILES:
            if len({blob(ref, path) for ref in (C06_S, C04_S, head)}) != 1:
                return None
        if transition:
            companion = [blob(ref, COMPANION_WORKFLOW) for ref in (C06_S, C04_S, head)]
            if len({outside_matrix(data) for data in companion}) != 1 or companion[1] != companion[2]:
                return None
        elif len({blob(ref, COMPANION_WORKFLOW) for ref in (C06_S, C04_S, head)}) != 1:
            return None
        if len({consumer_launcher(blob(ref, RUNTIME)) for ref in (C06_S, C04_S, head)}) != 1:
            return None
        before, after = consumer_sizing_descriptors(C06_S), consumer_sizing_descriptors(C04_S)
        live = consumer_descriptors_at(head, workflow)
        changed = set(C06_TARGET_PATHS)
        # Every shard outside the two targets keeps its name and descriptor; the two targets' descriptors follow their
        # sources, and their names may differ when the runner transition admits a re-cut.
        kept = {name for name, path in at_c06[4].items() if path not in changed}
        if transition:
            names_match = kept == {name for name, path in at_s[4].items() if path not in changed}
        else:
            names_match = before.keys() == after.keys() and at_c06[4].keys() == at_s[4].keys()
        if (not names_match or after != live or (transition and len(after) != 375)
                or blob(head, RUNNER) != Path(workflow.__file__).read_bytes()
                or any(before[name] != after[name] for name in kept)):
            return None
        return at_s4[2], at_s[2]
    except BRIDGE_ERRORS:
        return None


def c02_active():
    """True when the five C02 constants are all set (3D.7 K1); until then the C02 rule never applies."""
    return (C02_S is not None and C02_RECEIPTS is not None and C02_PROVIDER_INVENTORY_SHA256 is not None
            and C02_RUNNER_EXECUTION_SHA256 is not None and C02_COHORT_INVENTORY_SHA256 is not None)


def c02_descends(head):
    """True when the C02 rule applies and `head` is C02_S or a descendant of it, with C02_S a descendant of C04_S (K2)."""
    if not c02_active() or C04_S is None or not re.fullmatch(r'[0-9a-f]{40}', head or ''):
        return False
    try:
        git('merge-base', '--is-ancestor', C04_S, C02_S)
        git('merge-base', '--is-ancestor', C02_S, head)
    except (subprocess.CalledProcessError, OSError):
        return False
    return True


# Decisions issues/806#issuecomment-7483277256 points 1 and 2 and issues/806#issuecomment-7488988621 point 2: the nine
# companion matrix rows of the re-cut shards, and the companion limit they bring. Nothing else about the companion
# workflow or CAMPAIGN_LIMITS may differ from C04_S.
C02_COMPANION_ROWS = frozenset({*(f'consumer-judgement-p{n}' for n in range(27, 32)),
                                *(f'consumer-phase-evidence-p{n}' for n in range(20, 24))})
C02_COMPANION_LIMIT = 206


def c02_companion_admitted(head, added, changed):
    """True when the companion workflow and its campaign limit differ from those at C04_S only as K4 admits.

    Decision issues/806#issuecomment-7483277256 points 1 to 3: at C02_S and at the head the companion workflow is
    byte-equal to each other and differs from the one at C04_S only by the matrix rows in C02_COMPANION_ROWS, which
    must be exactly the shards the re-cut adds (`added`), each row naming the target that owns the shard; everything
    outside the matrix is unchanged. The companion limit of CAMPAIGN_LIMITS is C02_COMPANION_LIMIT at C02_S and at the
    head; the coordinator limit does not change.
    """
    old, at_s, current = (blob(ref, COMPANION_WORKFLOW) for ref in (C04_S, C02_S, head))
    if len({outside_matrix(data) for data in (old, at_s, current)}) != 1 or at_s != current:
        return False
    before, after = workflow_matrix(old), workflow_matrix(at_s)
    if (set(added) != C02_COMPANION_ROWS or set(after) - set(before) != C02_COMPANION_ROWS or not set(before) <= set(after)
            or any(after[name] not in changed or after[name] != workflow.SHARDS.get(name) for name in C02_COMPANION_ROWS)
            or {name: target for name, target in after.items() if name not in C02_COMPANION_ROWS} != before):
        return False
    limits = [campaign_limits_at(ref) for ref in (C04_S, C02_S, head)]
    expected = {WORKFLOW: limits[0][WORKFLOW], COMPANION_WORKFLOW: C02_COMPANION_LIMIT}
    return limits[1] == limits[2] == expected


@functools.lru_cache(maxsize=8)
def c02_measurement_layout(head):
    """The measured maps of S4 (the extension record) and of C02_S (the shards of the two targets), or None (K4).

    Returns (maps_at_s4, maps_at_c02_s), each a (shared_inputs, target_sources) pair, or None. Every non-renewable
    input other than the runner is byte-equal at C04_S, C02_S and the head; the runner is byte-equal at C02_S and
    the head and is the one transition c02_runner_transition admits; the head's target sources and matrices equal
    those at C02_S; the coordinator, the campaign validator and the runtime launcher are byte-equal at C04_S, C02_S
    and the head. The companion workflow and its campaign limit differ from those at C04_S only as
    c02_companion_admitted admits (decision issues/806#issuecomment-7483277256). Every physical shard outside the two targets keeps its name and
    descriptor. The two targets keep their shard names, each descriptor following its source, and may add shard
    names for the cuts c02_runner_transition admits (decision issues/806#issuecomment-7481647132 point 2). No other
    name, cut, companion row or campaign limit change is admitted.
    """
    try:
        if not c02_descends(head) or not c04_descends(head):
            return None
        at_s4, at_c04, at_s, current = (proof_tree(ref) for ref in (CONSUMER_S4, C04_S, C02_S, head))
        if (at_c04[2][0].get(RUNNER) != C04_RUNNER_EXECUTION_SHA256 or at_s[2][0].get(RUNNER) != C02_RUNNER_EXECUTION_SHA256
                or current[2][0].get(RUNNER) != C02_RUNNER_EXECUTION_SHA256 or not c02_runner_admitted()):
            return None
        if any(len({tree[2][0].get(path) for tree in (at_c04, at_s, current)}) != 1 for path in NON_RENEWABLE if path != RUNNER):
            return None
        if current[2][1] != at_s[2][1] or current[3] != at_s[3] or current[4] != at_s[4]:
            return None
        for path in C04_UNCHANGED_FILES:
            if len({blob(ref, path) for ref in (C04_S, C02_S, head)}) != 1:
                return None
        if len({consumer_launcher(blob(ref, RUNTIME)) for ref in (C04_S, C02_S, head)}) != 1:
            return None
        before, after = consumer_sizing_descriptors(C04_S), consumer_sizing_descriptors(C02_S)
        if not c02_companion_admitted(head, after.keys() - before.keys(), set(C06_TARGET_PATHS)):
            return None
        live = consumer_descriptors_at(head, workflow)
        changed = set(C06_TARGET_PATHS)
        kept = {name for name, path in at_c04[4].items() if path not in changed}
        # Decision issues/806#issuecomment-7481647132 point 2: the names at C02_S may exceed those at C04_S only by
        # shards of the two changed targets; no name is dropped and no kept shard changes its owner.
        added = after.keys() - before.keys()
        if (not before.keys() <= after.keys() or not at_c04[4].keys() <= at_s[4].keys()
                or added != at_s[4].keys() - at_c04[4].keys()
                or any(at_s[4][name] not in changed for name in added)
                or any(at_c04[4][name] != at_s[4][name] for name in at_c04[4])
                or after != live
                or blob(head, RUNNER) != Path(workflow.__file__).read_bytes()
                or any(before[name] != after[name] for name in kept)):
            return None
        return at_s4[2], at_s[2]
    except BRIDGE_ERRORS:
        return None


def c07_active():
    """True when the five C07 constants are all set (3D.7 K1); until then the C07 rule never applies."""
    return (C07_S is not None and C07_RECEIPTS is not None and C07_PROVIDER_INVENTORY_SHA256 is not None
            and C07_RUNNER_EXECUTION_SHA256 is not None and C07_COHORT_INVENTORY_SHA256 is not None)


def c07_descends(head):
    """True when the C07 rule applies and `head` is C07_S or a descendant of it, with C07_S a descendant of C02_S (K2)."""
    if not c07_active() or C02_S is None or not re.fullmatch(r'[0-9a-f]{40}', head or ''):
        return False
    try:
        git('merge-base', '--is-ancestor', C02_S, C07_S)
        git('merge-base', '--is-ancestor', C07_S, head)
    except (subprocess.CalledProcessError, OSError):
        return False
    return True


def c07_companion_admitted(head, added, changed):
    """True when the companion workflow and its campaign limit differ from those at C02_S only as 3D.7 K4 admits.

    At C07_S and at the head the companion workflow is byte-equal to each other and differs from the one at C02_S only
    by one matrix row per name in `added` (the shard names at C07_S that are not at C02_S), each row naming the target
    that owns the shard; everything outside the matrix is unchanged, and the matrix has at most C07_COMPANION_ROW_LIMIT
    rows. The companion limit of CAMPAIGN_LIMITS at C07_S and at the head is the limit at C02_S plus the number of added
    names, and the coordinator limit does not change.
    """
    old, at_s, current = (blob(ref, COMPANION_WORKFLOW) for ref in (C02_S, C07_S, head))
    if len({outside_matrix(data) for data in (old, at_s, current)}) != 1 or at_s != current:
        return False
    before, after = workflow_matrix(old), workflow_matrix(at_s)
    rows = set(added)
    if (set(after) - set(before) != rows or not set(before) <= set(after) or len(after) > C07_COMPANION_ROW_LIMIT
            or any(after[name] not in changed or after[name] != workflow.SHARDS.get(name) for name in rows)
            or {name: target for name, target in after.items() if name not in rows} != before):
        return False
    limits = [campaign_limits_at(ref) for ref in (C02_S, C07_S, head)]
    expected = {WORKFLOW: limits[0][WORKFLOW], COMPANION_WORKFLOW: limits[0][COMPANION_WORKFLOW] + len(rows)}
    return limits[1] == limits[2] == expected


@functools.lru_cache(maxsize=8)
def c07_measurement_layout(head):
    """The measured maps of S4 (the extension record) and of C07_S (the shards of the two targets), or None (K4).

    Returns (maps_at_s4, maps_at_c07_s), each a (shared_inputs, target_sources) pair, or None. Every non-renewable
    input other than the runner is byte-equal at C02_S, C07_S and the head; the runner is byte-equal at C07_S and the
    head and is the one transition c07_runner_transition admits; the head's target sources and matrices equal those
    at C07_S; the coordinator workflow, the campaign validator and the runtime launcher are byte-equal at C02_S, C07_S
    and the head, except that raw_unchanged also admits the bytes of issue 875 (COMPANION2_SUPPORT_PINS) at the head
    when C02_S and C07_S carry the base bytes. The companion workflow and its campaign limit differ from those at C02_S only as c07_companion_admitted
    admits (3D.7 K4). Every physical shard outside the two targets keeps its name and descriptor. The two targets keep
    every shard name they have at C02_S, each descriptor following its source, and may add the shard names that the
    runner at C07_S generates from the cuts and cohorts c07_runner_transition admits. No other name, cut, companion row
    or campaign limit change is admitted.
    """
    try:
        if not c07_descends(head) or not c02_descends(head):
            return None
        at_s4, at_c02, at_s, current = (proof_tree(ref) for ref in (CONSUMER_S4, C02_S, C07_S, head))
        if (at_c02[2][0].get(RUNNER) != C02_RUNNER_EXECUTION_SHA256 or at_s[2][0].get(RUNNER) != C07_RUNNER_EXECUTION_SHA256
                or current[2][0].get(RUNNER) != C07_RUNNER_EXECUTION_SHA256 or not c07_runner_admitted()):
            return None
        if any(len({tree[2][0].get(path) for tree in (at_c02, at_s, current)}) != 1 for path in NON_RENEWABLE if path != RUNNER):
            return None
        if current[2][1] != at_s[2][1] or current[3] != at_s[3] or current[4] != at_s[4]:
            return None
        for path in C04_UNCHANGED_FILES:
            if not raw_unchanged(path, C02_S, C07_S, head):
                return None
        if len({consumer_launcher(blob(ref, RUNTIME)) for ref in (C02_S, C07_S, head)}) != 1:
            return None
        before, after = consumer_sizing_descriptors(C02_S), consumer_sizing_descriptors(C07_S)
        changed = set(C06_TARGET_PATHS)
        if not c07_companion_admitted(head, after.keys() - before.keys(), changed):
            return None
        live = consumer_descriptors_at(head, workflow)
        kept = {name for name, path in at_c02[4].items() if path not in changed}
        # 3D.7 K4: the names at C07_S may exceed those at C02_S only by shards of the two changed targets; no name is
        # dropped and no kept shard changes its owner.
        added = after.keys() - before.keys()
        if (not before.keys() <= after.keys() or not at_c02[4].keys() <= at_s[4].keys()
                or added != at_s[4].keys() - at_c02[4].keys()
                or any(at_s[4][name] not in changed for name in added)
                or any(at_c02[4][name] != at_s[4][name] for name in at_c02[4])
                or after != live
                or blob(head, RUNNER) != Path(workflow.__file__).read_bytes()
                or any(before[name] != after[name] for name in kept)):
            return None
        return at_s4[2], at_s[2]
    except BRIDGE_ERRORS:
        return None


def c14_active():
    """True when the five C14 constants are all set (3D.7 K1); until then the C14 rule never applies."""
    return (C14_S is not None and C14_RECEIPTS is not None and C14_PROVIDER_INVENTORY_SHA256 is not None
            and C14_RUNNER_EXECUTION_SHA256 is not None and C14_COHORT_INVENTORY_SHA256 is not None)


def c14_descends(head):
    """True when the C14 rule applies and `head` is C14_S or a descendant of it, with C14_S a descendant of C07_S (K2)."""
    if not c14_active() or not c07_active() or not re.fullmatch(r'[0-9a-f]{40}', head or ''):
        return False
    try:
        git('merge-base', '--is-ancestor', C07_S, C14_S)
        git('merge-base', '--is-ancestor', C14_S, head)
    except (subprocess.CalledProcessError, OSError):
        return False
    return True


def c14_support_bytes_admitted(path, head):
    """True when `path` carries the pre-875 bytes at C07_S and the bytes that issue 875 reviewed at C14_S and at the head (K4).

    The coordinator workflow and the campaign validator are the two files the second companion's support changed. A tree whose
    C07_S already carries the reviewed bytes, or whose C14_S or head carries other bytes, is not admitted.
    """
    pin = COMPANION2_SUPPORT_PINS.get(path)
    if pin is None or not raw_unchanged(path, C07_S, C14_S):
        return False
    return (digest(blob(C07_S, path)) == pin[0] and digest(blob(C14_S, path)) == pin[1]
            and blob(C14_S, path) == blob(head, path))


def c14_second_companion_admitted(head, added, changed):
    """True when the workflows and limits differ from those at C07_S only as 3D.7 K4 of revision 5 admits.

    The coordinator workflow, the first companion workflow and CAMPAIGN_LIMITS do not change in the matrix or the limits:
    the first companion and the limits are byte-equal at C07_S, C14_S and the head. The second companion is absent at C07_S,
    byte-equal at C14_S and the head, and has the template of companion2_template_matches; its rows are exactly the names in
    `added` (the shard names at C14_S that are not at C07_S), in SHARDS order, each naming the target that SHARDS gives it,
    and `added` has at most C14_ADDED_NAME_LIMIT names, all of the three targets in `changed`.
    """
    if has_companion2(C07_S) or not has_companion2(C14_S) or not has_companion2(head):
        return False
    first = {blob(ref, COMPANION_WORKFLOW) for ref in (C07_S, C14_S, head)}
    limits = [campaign_limits_at(ref) for ref in (C07_S, C14_S, head)]
    if len(first) != 1 or limits[0] != limits[1] or limits[1] != limits[2]:
        return False
    if not all(c14_support_bytes_admitted(path, head) for path in (WORKFLOW, CAMPAIGN_VALIDATOR)):
        return False
    second = blob(C14_S, COMPANION2_WORKFLOW)
    if second != blob(head, COMPANION2_WORKFLOW) or not companion2_template_matches(next(iter(first)), second):
        return False
    names = set(added)
    expected = {name: workflow.SHARDS[name] for name in workflow.SHARDS if name in names}
    rows = workflow_matrix(second)
    return (len(names) <= C14_ADDED_NAME_LIMIT and set(expected) == names and list(rows.items()) == list(expected.items())
            and all(target in changed for target in rows.values()))


@functools.lru_cache(maxsize=8)
def c14_measurement_layout(head):
    """The measured maps of S4 (the extension record) and of C14_S (the shards of the three targets), or None (K4).

    Returns (maps_at_s4, maps_at_c14_s), each a (shared_inputs, target_sources) pair, or None. Every non-renewable
    input other than the runner is byte-equal at C07_S, C14_S and the head; the runner is byte-equal at C14_S and the
    head and is the one transition c14_runner_transition admits; the head's target sources and matrices equal those
    at C14_S; the coordinator workflow, the campaign validator and the runtime launcher are byte-equal at C07_S, C14_S
    and the head, except the coordinator workflow and the campaign validator, which c14_support_bytes_admitted governs.
    The second companion workflow is absent at C07_S and the one new file c14_second_companion_admitted admits (3D.7 K4). Every physical shard outside the three targets keeps its name and descriptor. The three targets
    keep every shard name they have at C07_S, each descriptor following its source, and may add the shard names that the
    runner at C14_S generates from the cuts and the new target c14_runner_transition admits, at most C14_ADDED_NAME_LIMIT
    of them (3D.6 M2). No other name, cut, companion row or campaign limit change is admitted.
    """
    try:
        if not c14_descends(head) or not c07_descends(head):
            return None
        at_s4, at_c07, at_s, current = (proof_tree(ref) for ref in (CONSUMER_S4, C07_S, C14_S, head))
        if (at_c07[2][0].get(RUNNER) != C07_RUNNER_EXECUTION_SHA256 or at_s[2][0].get(RUNNER) != C14_RUNNER_EXECUTION_SHA256
                or current[2][0].get(RUNNER) != C14_RUNNER_EXECUTION_SHA256 or not c14_runner_admitted()):
            return None
        # The Stryker configuration is the one non-renewable input besides the runner that differs at C14_S: its mutate list
        # gains exactly the new target, after every entry it has at C07_S (3D.7 K3.3).
        if any(len({tree[2][0].get(path) for tree in (at_c07, at_s, current)}) != 1
               for path in NON_RENEWABLE - {RUNNER, CONFIG_PATH, COMPANION2_WORKFLOW}):
            return None
        if (COMPANION2_WORKFLOW in at_c07[2][0] or at_s[2][0].get(COMPANION2_WORKFLOW) is None
                or at_s[2][0].get(COMPANION2_WORKFLOW) != current[2][0].get(COMPANION2_WORKFLOW)):
            return None
        grown = copy.deepcopy(at_c07[3])
        grown['stryker-config']['mutate'].append(C14_TARGET_PATH)
        if canonical(at_s[3]) != canonical(grown):
            return None
        if current[2][1] != at_s[2][1] or current[3] != at_s[3] or current[4] != at_s[4]:
            return None
        for path in C04_UNCHANGED_FILES:
            if path in (WORKFLOW, CAMPAIGN_VALIDATOR):
                continue
            if len({blob(ref, path) for ref in (C07_S, C14_S, head)}) != 1:
                return None
        if len({consumer_launcher(blob(ref, RUNTIME)) for ref in (C07_S, C14_S, head)}) != 1:
            return None
        before, after = consumer_sizing_descriptors(C07_S), consumer_sizing_descriptors(C14_S)
        changed = {*C06_TARGET_PATHS, C14_TARGET_PATH}
        added = after.keys() - before.keys()
        if len(added) > C14_ADDED_NAME_LIMIT or not c14_second_companion_admitted(head, added, changed):
            return None
        live = consumer_descriptors_at(head, workflow)
        kept = {name for name, path in at_c07[4].items() if path not in changed}
        # 3D.7 K4: the names at C14_S may exceed those at C07_S only by shards of the three changed targets; no name is
        # dropped and no kept shard changes its owner.
        if (not before.keys() <= after.keys() or not at_c07[4].keys() <= at_s[4].keys()
                or added != at_s[4].keys() - at_c07[4].keys()
                or any(at_s[4][name] not in changed for name in added)
                or any(at_c07[4][name] != at_s[4][name] for name in at_c07[4])
                or after != live
                or blob(head, RUNNER) != Path(workflow.__file__).read_bytes()
                or any(before[name] != after[name] for name in kept)):
            return None
        return at_s4[2], at_s[2]
    except BRIDGE_ERRORS:
        return None


# Canonical {physical name: same-target hosted_complete evidence} from the
# 35 authenticated S2/S3/S4 receipts. This pin is independent of estimates.
CONSUMER_PROVIDER_INVENTORY_SHA256 = '8bfc26bd3ac24dba2737fef85937556397c36713cf1ec4e5cbfe801df46c97a7'


def github_artifact_id(locator):
    """Read an artifact resource ID from an Actions URL or a historical run locator."""
    try:
        url = urlsplit(locator)
    except ValueError:
        return None
    if url.scheme != 'https':
        return None
    host = url.netloc.lower().removesuffix(':443')
    repo_path = r'/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+'
    if host == 'github.com':
        run_path = repo_path + r'/actions/runs/[0-9]+'
        match = (re.fullmatch(run_path + r'/artifacts/([0-9]+)/?', url.path)
                 or re.fullmatch(run_path + r' artifact ([0-9]+)', url.path))
    elif host == 'api.github.com':
        match = re.fullmatch(r'/repos' + repo_path + r'/actions/artifacts/([0-9]+)(?:/zip)?/?', url.path)
    else:
        return None
    return match.group(1) if match else None


def c06_receipts():
    """Receipt digests of a head that descends from S: the extension's S4 receipt and the shards measured at the re-cut source."""
    return {'consumer-repeat-extension': CONSUMER_RECEIPTS['consumer-repeat-extension'], **C06_RECEIPTS}


def c04_receipts():
    """Receipt digests of a head under the C04 rule: the extension's S4 receipt and the shards measured at C04_S (K4)."""
    return {'consumer-repeat-extension': CONSUMER_RECEIPTS['consumer-repeat-extension'], **(C04_RECEIPTS or {})}


def c02_receipts():
    """Receipt digests of a head under the C02 rule: the extension's S4 receipt and the shards measured at C02_S (K5)."""
    return {'consumer-repeat-extension': CONSUMER_RECEIPTS['consumer-repeat-extension'], **(C02_RECEIPTS or {})}


def c07_receipts():
    """Receipt digests of a head under the C07 rule: the extension's S4 receipt and the shards measured at C07_S (K5)."""
    return {'consumer-repeat-extension': CONSUMER_RECEIPTS['consumer-repeat-extension'], **(C07_RECEIPTS or {})}


def c14_receipts():
    """Receipt digests of a head under the C14 rule: the extension's S4 receipt and the shards measured at C14_S (K5)."""
    return {'consumer-repeat-extension': CONSUMER_RECEIPTS['consumer-repeat-extension'], **(C14_RECEIPTS or {})}


def consumer_receipt_inventory(config, paths, c06=False, c04=False, c02=False, c07=False, c14=False):
    """Match each measured name to its original source and unique provider archive."""
    receipts = (c14_receipts() if c14 else c07_receipts() if c07 else c02_receipts() if c02 else c04_receipts() if c04
                else c06_receipts() if c06 else CONSUMER_RECEIPTS)
    inventory_sha256 = (C14_PROVIDER_INVENTORY_SHA256 if c14 else C07_PROVIDER_INVENTORY_SHA256 if c07 else C02_PROVIDER_INVENTORY_SHA256 if c02
                        else C04_PROVIDER_INVENTORY_SHA256 if c04
                        else C06_PROVIDER_INVENTORY_SHA256 if c06 else CONSUMER_PROVIDER_INVENTORY_SHA256)
    inventory = {}
    for path in paths:
        record = config['targets'].get(path, {})
        shards = {name for name, owner in workflow.SHARDS.items() if owner == path}
        if set(record.get('shards', ())) != shards:
            return False
        evidence = record.get('evidence', [])
        archived = {entry['sha256']: entry for entry in evidence}
        if len(evidence) != len(archived) or len(archived) != len(shards):
            return False
        for name in shards:
            timing = config.get('timing_evidence', {}).get(name, {})
            entry = archived.get(timing.get('artifact_sha256'))
            if (entry is None or timing.get('kind') != 'measured'
                    or timing.get('source_commit') != entry['source_commit']):
                return False
            inventory[name] = entry
    # The pinned mapping authenticates source, kind, locator/ID, digest and
    # receipt metadata for each name, including distinct artifact IDs/digests.
    if inventory.keys() != receipts.keys() or digest(canonical(inventory)) != inventory_sha256:
        return False

    # Inspect claims outside the three owning targets as well. Historical
    # archives may be shared with each other, but none owns a consumer receipt.
    digests = {entry['sha256'] for entry in inventory.values()}
    artifact_ids = {entry['locator'].rsplit('/', 1)[-1] for entry in inventory.values()}
    reserved_fields = {f'shard={name}' for name in inventory} | {f'artifact_id={n}' for n in artifact_ids}
    for path, record in config['targets'].items():
        if path in paths:
            continue
        if inventory.keys() & record['shards'].keys():
            return False
        for entry in record['evidence']:
            if (entry['sha256'] in digests or github_artifact_id(entry['locator']) in artifact_ids
                    or reserved_fields.intersection(entry['note'].split())):
                return False
    return all(name in inventory or timing.get('artifact_sha256') not in digests
               for name, timing in config['timing_evidence'].items())


def consumer_timing_within_limits(observed, estimated, workers):
    return 0 < observed <= min(2650, estimated) and estimated <= 2650 and workers in (1, 2)


def consumer_timing_linked(maps, context, shard, path, record, item, timing, baseline, c06=None, c04=None, c02=None, c07=None, c14=None):
    """Link a consumer shard's timing to its receipt. `c06` is c06_measurement_layout(head) for a head that descends from S.

    A shard measured at S (a key of C06_RECEIPTS) is linked through S's maps, S as the context and timing source and its
    own receipt. The extension keeps its S4 context, maps and receipt, which the same layout supplies.
    `c04` is c04_measurement_layout(head) under the C04 rule: a shard in C04_RECEIPTS links the same way through C04_S (K5).
    `c02` is c02_measurement_layout(head) under the C02 rule: a shard in C02_RECEIPTS links through C02_S (K6).
    `c07` is c07_measurement_layout(head) under the C07 rule: a shard in C07_RECEIPTS links through C07_S (K6).
    `c14` is c14_measurement_layout(head) under the C14 rule: a shard in C14_RECEIPTS links through C14_S (K6).
    """
    receipts, source, expected = CONSUMER_RECEIPTS, CONSUMER_S4, consumer_sizing_source(shard)
    if c14 is not None:
        maps = c14[1] if shard in C14_RECEIPTS else c14[0]
        if shard in C14_RECEIPTS:
            receipts, source, expected = C14_RECEIPTS, C14_S, C14_S
    elif c07 is not None:
        maps = c07[1] if shard in C07_RECEIPTS else c07[0]
        if shard in C07_RECEIPTS:
            receipts, source, expected = C07_RECEIPTS, C07_S, C07_S
    elif c02 is not None:
        maps = c02[1] if shard in C02_RECEIPTS else c02[0]
        if shard in C02_RECEIPTS:
            receipts, source, expected = C02_RECEIPTS, C02_S, C02_S
    elif c04 is not None:
        maps = c04[1] if shard in C04_RECEIPTS else c04[0]
        if shard in C04_RECEIPTS:
            receipts, source, expected = C04_RECEIPTS, C04_S, C04_S
    elif c06 is not None:
        maps = None if c06 is None else (c06[1] if shard in C06_RECEIPTS else c06[0])
        if shard in C06_RECEIPTS:
            receipts, source, expected = C06_RECEIPTS, C06_S, C06_S
    if (maps is None or maps != (context['shared_inputs'], context['target_sources'])
            or context.get('source_commit') != source or timing.get('kind') != 'measured'
            or timing['source_commit'] != expected
            or not consumer_timing_within_limits(timing['observed_seconds'], item['estimated_seconds'],
                                                timing['observed_workers'])
            or not has_shard_timing(shard, path, record, item, timing, baseline)):
        return False
    evidence = [row for row in record['evidence'] if row['sha256'] == timing['artifact_sha256']]
    return (len(evidence) == 1 and evidence[0]['kind'] == 'hosted_complete'
            and digest(canonical({'target': path, 'item': item, 'timing': timing, 'evidence': evidence[0]}))
            == receipts[shard])


# Each prior's checker authenticates the earlier entries in this table.
CONSUMER_BRIDGE = ('a346c0b320fe366f48f5d56a88285f063447b312',
                   ('consumer-judgement', 'consumer-phase-evidence', 'consumer-repeat-extension'))
ADDITIVE_TARGET_BRIDGES = (CONSUMER_BRIDGE,)
ADDITIVE_BASIS_CITATIONS = {
    ADDITIVE_TARGET_BRIDGES[0][1]: ('items/598/plan-consumer-c5-targets.md', 'issues/598#issuecomment-7185528103'),
}
BRIDGE_ERRORS = (OSError, ValueError, TypeError, KeyError, IndexError, SyntaxError, OverflowError,
                 AttributeError, ImportError, NameError, subprocess.SubprocessError)


def active_additive_bridge(head):
    if not head or not re.fullmatch(r'[0-9a-f]{40}', head) or is_pertest_single_workflow(head):
        return None
    try:
        data = blob(head, RUNNER)
        # check() verifies the loaded runner's bytes. Direct callers of validate may be testing an older tree.
        if getattr(workflow, '__file__', None) and data == Path(workflow.__file__).read_bytes():
            targets = workflow.TARGETS
        else:
            targets = runner_literals(data, c07=c07_runner_pinned(data) or c14_runner_pinned(data))[0]['TARGETS']
    except BRIDGE_ERRORS:
        return None
    return next((entry for entry in reversed(ADDITIVE_TARGET_BRIDGES) if all(k in targets for k in entry[1])), None)


class PriorQualification(NamedTuple):
    ledger: dict
    runner: ModuleType
    sources: dict
    descriptors: dict


@functools.cache
def prior_qualification(prior):
    """Run the pinned checker's own proof chain once and load that tree's runner in its own namespace."""
    try:
        parent = Path(tempfile.gettempdir()).resolve()
        if parent.is_relative_to(REPO.resolve()):
            parent = REPO.resolve().parent
        with tempfile.TemporaryDirectory(prefix='c5-prior-', dir=parent) as directory:
            checkout = Path(directory) / 'prior'
            git('worktree', 'add', '--detach', str(checkout), prior)
            try:
                child = subprocess.run(
                    ['python3', RUNTIME, 'check', '--head', prior, '--qualification', HISTORICAL_QUALIFICATION_PATH],
                    cwd=checkout, capture_output=True, check=True)
                result = strict_json(child.stdout)
                if not isinstance(result, dict) or result.get('status') != 'qualified':
                    return None
                ledger = strict_json((checkout / HISTORICAL_QUALIFICATION_PATH).read_bytes())
                runner = ModuleType('c5_workflow_' + prior)
                runner.__file__ = str(checkout / RUNNER)
                exec(compile((checkout / RUNNER).read_bytes(), runner.__file__, 'exec'), runner.__dict__)
                sources = {path: (checkout / 'src/Parchwell.Verifier' / path).read_bytes()
                           for path in ledger['targets']}
                descriptors = {shard: consumer_physical_descriptor(runner, shard, sources[path])
                               for shard, path in runner.SHARDS.items()}
                return PriorQualification(ledger, runner, sources, descriptors)
            finally:
                git('worktree', 'remove', '--force', str(checkout))
    except BRIDGE_ERRORS:
        return None


class AdditiveBridge(NamedTuple):
    paths: tuple
    citations: tuple
    prior: PriorQualification | None
    config_matches: bool
    layout_matches: bool
    consumer_runner_matches: bool
    c06: bool = False
    c04: bool = False
    c02: bool = False
    c07: bool = False
    c14: bool = False


def consumer_runner_transition(prior, measured):
    """Remove the two registrations, two literal definitions and two dispatch cases added at S2."""
    if (digest(execution_runner(prior)) != RUNNER_EXECUTION_PIN
            or digest(execution_runner(measured)) != CONSUMER_RUNNER_EXECUTION_SHA256):
        return False
    masks = {'TARGETS', 'PRIMARY_CUTS'}
    _, original = runner_literals(prior, mask_names=masks)
    _, reduced = runner_literals(measured, mask_names=masks)
    for begin, end in (
            (b'for suffix, identifiers in zip(("a", "b"), (range(7948,', b'PARTS = {}'),
            (b'CONSUMER_PHASE_EVIDENCE_P1_COHORT: CohortDefinition =', b'def cohort_definition('),
            (b'    if owner == "consumer-phase-evidence-p1":', b'    return {"source_sha256": COHORT_SOURCE_SHA256')):
        start = reduced.index(begin)
        reduced = reduced[:start] + reduced[reduced.index(end, start):]
    return reduced == original


# The C06 re-cut of the two consumer targets that C06 changes (issue 650, items/650/plan-c06-run.md 3C.7 M8b).
# Hosted sizing run 47088653462 produced their values. A checker whose C06_S is None behaves as it did before the
# re-cut. C06_S is the full SHA of the source commit the 42 shards were measured at;
# C06_RUNNER_EXECUTION_SHA256 is execution_runner() of the runner at that commit; C06_RECEIPTS maps each of the 42
# shard names to its receipt digest, computed as CONSUMER_RECEIPTS is.
C06_S = 'dcce29ec7ccfe339a5a1c2277665bfd2755dc8da'
C06_RUNNER_EXECUTION_SHA256 = '1ad47ab4481fd21de774f1cd5e26b27141da55436342c8225d2b8c050933337e'
C06_RECEIPTS = {
    'consumer-judgement-crossing': '8a963cc0ab73ec808cfa2a6a7848b917b7fbb314c8706416cdecd481c0d8d656',
    'consumer-judgement-p1': '3b8d63d1e4c45e39d71df64d484363ea101d87b3073c88a774fe00384a4c12cc',
    'consumer-judgement-p10': '246ff6beb78efbe4c8090fbbcc7b11084d1b859d7f6428ab9e2b6a6de552b689',
    'consumer-judgement-p11': '0b35964eaf5e6e43c91e2cbe16ab77fa6c9893a188755a1edfc18ac7bf05a676',
    'consumer-judgement-p12': '73870c7dcddc2cf6e1f81822dce0890fc6860efe539b7aa2c517548fed6fdc37',
    'consumer-judgement-p13': '6a55382476488178c195bf33ca45561d3a5fef24997ebb19b7e7308779f47842',
    'consumer-judgement-p14': 'dfc186fa2e5fc6d0f364db5ea8b78e9e0059f7fe7872e426608a9c2b5ea3718f',
    'consumer-judgement-p15': '37f99ab2ff686c17e713f470cccc5b662f07757fb52e487678e439b6c91a44e4',
    'consumer-judgement-p16': '4095a3856423e0cd21fa576684a22cd46d695f1b05cc291af35c27ad1584fa9f',
    'consumer-judgement-p17': '2815944de49a23f3884dbd4cbab13e7349b1611fca1545facb898fdc811a2fd0',
    'consumer-judgement-p18': 'cb4d31e8908fd3e3d44970a63f572ea95edb0a79578b5f8f9f91ed07d67763e0',
    'consumer-judgement-p19': '612aa0d15065585a12d90adb2f359b793bed5ff1568179556814c0ffe85f0413',
    'consumer-judgement-p2': 'b3e1e3a000690d920446b6189176612956a1dfb254f8978c7ab7e33c0e602587',
    'consumer-judgement-p20': '422b3f83639ebde2fc80b426d6f4f98039c2b9452fdff0518a515fff7a988a28',
    'consumer-judgement-p21': 'cd2eed16f18f13a2888be28cb9aff436587e9732492c8a04ffeaf7ffecaaae5b',
    'consumer-judgement-p22': '2b7ba3952f9789933aa141e32956f6ad4b18e6a117c9cf1302821c8cf6627dcb',
    'consumer-judgement-p3': '382ad82d0d4fe9a5f2035c72419d8a8d5f1889d309c38f965bf06535f70da9f5',
    'consumer-judgement-p4': '2cd827bb5857d15f75ddefe5af4eeeee75a4837100f54becc266752e0e498160',
    'consumer-judgement-p5': '95c576ecdc9bfd30a1332d08407a9ed15535d952d3e108be4cc55bcbe43254a1',
    'consumer-judgement-p6': '57fa4180f99ee17362734d4c4f1ba726283c984d8e98563cc2e02c0e76f209ad',
    'consumer-judgement-p7': '4f185e26cccb88117dbb525d6e0acbd1d2653b8b2553fd9c8a24a46a25141dc1',
    'consumer-judgement-p8': 'bd6221f85b6c2ab8a46467cd96e4e4489b9eb1ba52a83cc122bea5b465b4ebc2',
    'consumer-judgement-p9': 'dec6e798c7d0cecf1626c430b463e5a2b74715deb95a19f79c679766487094cf',
    'consumer-phase-evidence-crossing': 'c7944886bf7f2a1b5e5abc9004cabe55ed1654598343ebe690c46f5c348c4a1a',
    'consumer-phase-evidence-p1-a': '9feb0d90a3ef2032687e02b0dd9ed90ec5deb736d50b47738a091985a28714e2',
    'consumer-phase-evidence-p1-b': '59a7214d098bf6959516e58a4ec2a7e0c24ae93ae6a5d0ae00d7cc5f74e4a495',
    'consumer-phase-evidence-p10': '92bed048c8dc3a0babacb87ead8f03c71c2d34ca3773f863c4177426ce7c153f',
    'consumer-phase-evidence-p11': '63477850d6293eef5bbc4329d99af5ab37065189b9020278a97852768f3b12ed',
    'consumer-phase-evidence-p12': '4f9fb64a0c1c810daa083085439d54f6618d81ab23eca931fce5f0cc1bbb7776',
    'consumer-phase-evidence-p13': '8b0f5f5f941b81a1b525d0764a67b2e97c9e1939f54a89639313f638ab8891c2',
    'consumer-phase-evidence-p14': '7a5ccdeaf7a235e5aeb4d4d56eca2d6a6699667fa334b7c19c21f070403cce34',
    'consumer-phase-evidence-p15': 'cfdb3c03e4d11c2007494fbd393201ad1e648c40d34bd83169c5728cc121f9d5',
    'consumer-phase-evidence-p2-a': '1191058de02a51fc541a1e072d1e7e502ecb08c650e0e1411ae54afebad8858b',
    'consumer-phase-evidence-p2-b': '2b1afadf21ad6475df8aa1bc68b4a093af47692c9be320033c68e39c90662bda',
    'consumer-phase-evidence-p3-a': '1e32e857d369ce84686eaf5dedcec7022cec763aef7e9519fd48723ce30d055a',
    'consumer-phase-evidence-p3-b': 'a0a022057f7c143f5e5d617b3aa8c648b3dc7fb1d024786294f3a0c678c61388',
    'consumer-phase-evidence-p4': 'acef1bc0f61f3ff081349c0e961acdafa27e08158ecf7dc0e48138745d1fb2d0',
    'consumer-phase-evidence-p5': 'b72c3ee9cef89e7565280e6d99507973b14c5f2c249893cc09305bf9de1972e6',
    'consumer-phase-evidence-p6': 'add9399f1be613c53fc9e0e9ab849155d9ee5a2444926a696aaeb884c343f5a2',
    'consumer-phase-evidence-p7': '2f8af643ad32d9e5fb86a40a749108437cd5eb1a84c6383d4d2fe9049315f2ab',
    'consumer-phase-evidence-p8': '6be585f403fb7929e5327d125fb3738b8601661b8e9d88ae041e818985add90c',
    'consumer-phase-evidence-p9': '7c3a1d76e3a79b024ebfa5db4ecc0d4ef4492c9ced123fae591013d393fa481b',
}
C06_PROVIDER_INVENTORY_SHA256 = 'a8445b95ef33b433cd77900f6d6a5762a03dc5394dcb4574e97fed961cb700af'
# The C04 re-measurement of the two consumer targets that c04-verifier changes (issue 651, items/651/plan-c04-run.md
# 3D.8 K1). The three constants are the receipts of sizing run 47430837251 (3D.7 M7); while any of them is None the
# C04 rule never applies and every head is judged as before. C04_S is the full SHA of the source commit the shards
# were measured at, the re-cut source of decisions 7421973120 and 7425773824; C04_RECEIPTS maps each shard of the two targets to its receipt digest, computed as C06_RECEIPTS is;
# C04_PROVIDER_INVENTORY_SHA256 is the digest of the canonical inventory of those shards and consumer-repeat-extension.
C04_S = 'e3f04e8e386767e98c721e24de95dd0b0d52088b'
C04_RECEIPTS = {
    'consumer-judgement-crossing': '70b97ccef8a37245a9c6e86c76736188619f29912a33b61cd89a1b47050a304e',
    'consumer-judgement-p1': '14673aacbe8c5a9f77ef3c91cb8d8311237e1b7718b29de8d4ba009fdd9b5664',
    'consumer-judgement-p10': 'b77898836b05b23f73438c430a64349ea72f7112ca3677e0323128123ef1ed60',
    'consumer-judgement-p11': 'b8e9093f706ddd6c6464b44e7cd824af5f2f85d3eca941900807a4216a335b2f',
    'consumer-judgement-p12': 'bf43bca2b6677f5bf7c03d52e3c2dfb2b77f206e2edc4979b1410d40482af529',
    'consumer-judgement-p13': '09dd5f3a4e040f597282a5621fdaaee27cba210aa6f4cd76798cf92335dc214c',
    'consumer-judgement-p14': '5053dd52b9cf8bf5ec238dc1e9b0a98d8d7399bff58d7f01036c516736387cc4',
    'consumer-judgement-p15': '6c85ff9e274c2a406249bb638efca610fd1d511e594c7ab296a10dd3266cc842',
    'consumer-judgement-p16': '675a0c555cf7f2dc09b6aa99e1984336daa8eb6d4cc54f88b124c4a885ead6ca',
    'consumer-judgement-p17': 'fef97d417ab12f5f7a2464c511ec0c0e04141086416efbab7c48d15377fd5403',
    'consumer-judgement-p18': 'ec7fabe26f0906a8386650e0aed0f01e0f625c69f4111f1e21e7fb0d62f8e678',
    'consumer-judgement-p19': '71685b7334de02ad8141dfa7a3416add4db46d20822129721c7b3a3527ce48e1',
    'consumer-judgement-p2': '7bc7b2874b9e2e6eda7a5a6c5debe25290ea172784d0baad27a28f66c2b9ec30',
    'consumer-judgement-p20': '7e77f5a0165fbefcdf5941e24be65850367d854ccc52c966df23caeaed140347',
    'consumer-judgement-p21': '480881d042768aafcb7fc4440eacdd9d6b38f245729c2deb4ca7f7d73966b274',
    'consumer-judgement-p22': '0564c6948d81265c5eb4710a5bc0f0928511ea69dbdb928ea4c3e0a63f1b1a8a',
    'consumer-judgement-p23': 'df981dacf2987146423008c6d277d43cf467b4a11be65af45116a0c3269ebbbc',
    'consumer-judgement-p24': '8fabbef938809eae1ecd6c9319b2854c29ec14b9b546ab845216f5b87150e462',
    'consumer-judgement-p25': '8a05ab4726e9fa8b7d097500afeff1972cf97b1d44a735c221dc3ea89891d1c8',
    'consumer-judgement-p26': 'ad0b59cb563e362eee433f324adc85d73f762db5a7135db63b4ae5a0a93e1e72',
    'consumer-judgement-p3': '2e1910a038a30451f03207c5b4cee1be72a5ef4ad2246f50a9ad64d05b60b985',
    'consumer-judgement-p4': '5f8e37c13b106c9d78ba012127df7195b5c91f8aafeb03fac839a03588387336',
    'consumer-judgement-p5': '6796de3375a08fac382f616e68498527e366ed7f2e43cc9b87362f645d9e8c91',
    'consumer-judgement-p6': '77e2c21db39b254de6d9263a31640a26648497043463f3dd2620d0fc7101b560',
    'consumer-judgement-p7': 'e91c1399942ae5ef92829b7fc6ac0eb5832358a0b99670f15e0570ab0687ed38',
    'consumer-judgement-p8': '2216d9f7c3867d568274f9ad76c30b91cef697ab2faf14febdc0ec920f49838b',
    'consumer-judgement-p9': 'b3181b1032d6ba96d264d97c798928c40879077d8dc2c0733f28cd1a61d7725b',
    'consumer-phase-evidence-crossing': 'e955565f4d2281896559ac96eada2217117e1b7bb95479cbc97a274a7a9a9b52',
    'consumer-phase-evidence-p1-a': '65e2d50ce4f33b634832abd531057368df29ad138942777ed496c5e8992c4e3e',
    'consumer-phase-evidence-p1-b': '2dd444ef1d937ab834aa517d01c9c7557a6d32a30e8b8d95217846881ae3eb2c',
    'consumer-phase-evidence-p10': '271de2e55c4c81edc8b54bfb68632ed0f576ab403c2b05a641200aa64bf47c7b',
    'consumer-phase-evidence-p11': '4887c3b37f5df8956e4493808b39350b2dec40ee8891e95cc44ba52a234dc30c',
    'consumer-phase-evidence-p12': '11486bb8463747032d62ac9e48867e83c3266051b6ccd8236d4618d60cebd4fe',
    'consumer-phase-evidence-p13': '5ed74b38ff16e6d41a23a30c1e656be8b4e43d7ef0a32bec0af0f7fc14a72e0d',
    'consumer-phase-evidence-p14': '358c72a54e1b2bfc3220d859222dbb5304a71c80ecc1a3f74f63c1a91d3c1d45',
    'consumer-phase-evidence-p15': '40f052406e36c028c3c43915d1f371bbce1bfc6b6e6d1fa66bb30294a20af423',
    'consumer-phase-evidence-p16': 'b89af4e09fa327407b194fcd8c871cb89fcb8743213d76e08e7f6f088e4c89cc',
    'consumer-phase-evidence-p17': 'fd80f3a107782623d58f0c10d8ed3f9fc215ec20e68ac68bd85647064d3380e1',
    'consumer-phase-evidence-p18': '7ee2ea72caf5739440b346ec24d400391761c18407a30206adc8d66b7edf826b',
    'consumer-phase-evidence-p19': '590ef5de4fea3ae055bbe412b879958d66543d34a81b9e5514c0cbd3f1b9af72',
    'consumer-phase-evidence-p2-a': '1d7ae56bab0fd069dc7757afcf11a6b50c93779f8351412bfbaf0d38f0ca4c70',
    'consumer-phase-evidence-p2-b': 'f817550bb77a4d807dd6f4efb76c8ff9cfa49e0ba101032512df0bf3ebf8a10c',
    'consumer-phase-evidence-p3-a': '46b6070dc7204f976dd5fa7c7845b2ab3b530dd0c697216fdf59e4086e48eeba',
    'consumer-phase-evidence-p3-b': 'afdf147a76c9e2c1425e2c0eff05edc1f7ee6aaf725df2ef756597ec8b5b4036',
    'consumer-phase-evidence-p4': 'c5e33efbe45ca314c1a22afeb3bb21957a637f4135c1fca9d7a2e0df6b17e24e',
    'consumer-phase-evidence-p5': 'dbb59187589016f63bd9aec980d7efc217129c7c7f6a8f48d576ae908a6ede0a',
    'consumer-phase-evidence-p6': '9138589fd4d8290af131f28ffb9b944d88b71fac65c163fc10912e11d0c0f379',
    'consumer-phase-evidence-p7': '794d828702646b714533c61fd6dd2f4dbb9d8ac07bb2c6e8852ae8b6ba2a5db2',
    'consumer-phase-evidence-p8': '139e52af24562eb91b12c3cabbf0ffdf7862cea3b39801b28b7cc1f5eaef0381',
    'consumer-phase-evidence-p9': 'ab20da41524bd252964437e6eb09fca563aa56f877e4cad784b729ac69853c96',
}
C04_PROVIDER_INVENTORY_SHA256 = 'fb915df109bd4ada4ab9b5ead500f0d895d348c3ea726c49553a3d3792dbd817'
# The one reviewed runner transition of the C04 rule, from the runner at C06_S to the runner at C04_S (decision
# issues/651#issuecomment-7425773824). C04_RUNNER_EXECUTION_SHA256 is execution_runner() of the runner at C04_S and
# C04_COHORT_INVENTORY_SHA256 the inventory digest of the three ConsumerPhaseEvidence typed cohorts at C04_S. While
# either is None no runner transition is admitted: the runner must be byte-equal at C06_S, C04_S and the head.
C04_RUNNER_EXECUTION_SHA256 = 'cc6d1f1fa5aedbd65c70bbceb1c0ee51ff2eabc007887cd9a33158293c57fced'
C04_COHORT_INVENTORY_SHA256 = '7fc44bc3ff374b5eba3845950434dd57168ffeb48aa5e10f50671eaabe293256'
C04_RUNNER_CITATIONS = ('items/651/plan-c04-run.md', 'issues/651#issuecomment-7425773824')
C04_PHASE_EVIDENCE_PATH = 'src/Parchwell.Verifier/Judge/ConsumerPhaseEvidence.cs'
# The C02 re-measurement of the two consumer targets that c02-verifier changes (issue 806, items/806/plan-c02-run.md
# 3D.7 K1). C02_S is the full SHA of the source commit the shards were measured at; C02_RECEIPTS maps each shard of
# the two targets to its receipt digest, computed as C04_RECEIPTS is; C02_PROVIDER_INVENTORY_SHA256 is the digest of
# the canonical inventory of those shards and consumer-repeat-extension; C02_RUNNER_EXECUTION_SHA256 is
# execution_runner() of the runner at C02_S and C02_COHORT_INVENTORY_SHA256 the inventory digest of the three
# ConsumerPhaseEvidence typed cohorts at C02_S. While any of the five is None the C02 rule never applies and every
# head is judged as before. The one runner transition it admits is from the runner at C04_S to the runner at C02_S.
C02_S = '7f113235557cf1089e1d7d09bc7a2d3125e3ba57'
C02_RECEIPTS = {
    'consumer-judgement-crossing': '0600f26022281d05301b5048cb88c48ae886682d46cb6f0557eb885ca5725698',
    'consumer-judgement-p1': 'a22a016124fb0c1946f5241882f3e7b73613a5f304c4ec9fe4f21feca8db6146',
    'consumer-judgement-p10': 'c47a245fe3861a61531a604c84a532fb68ce2483f85f835f17127435e1dc7f4e',
    'consumer-judgement-p11': 'efd8b28b87f51674535198be1062f667ede056022ffaf76f8eefa48e22004b7c',
    'consumer-judgement-p12': 'b6041896306cf7b0d8b4670bae2ee5140ca38cd93b865bfe1a9392d395832c95',
    'consumer-judgement-p13': '4577623f4483ec76912bdb3c460f01642c4de8855790af433bd5a821f2502cd5',
    'consumer-judgement-p14': 'ed5f34269a0a3d8aff805fedcf451969ddcab3d9e3fb9051d27e7ec0bac6f788',
    'consumer-judgement-p15': 'dc78d3b7c7afe3c1767fca7d6a039a334a6b3ff982d34a702849ce63e9cbbd9d',
    'consumer-judgement-p16': '2329f8ba656e1525a6374d9a39c248232cdfee4bf6ec2e5770a7cb638f9fe07e',
    'consumer-judgement-p17': '67ae7b236ce1fcc7cd34c1f9d25c34af03959f30d2016ee2e64c94e808b87bed',
    'consumer-judgement-p18': '88746bf42181cbd3c5085d511bd3a6aea00a7605ea30af74db85fce551e47129',
    'consumer-judgement-p19': '4eacf9babea9bc9a712f16835a24b5e28bda80b8c5919d7f8096e654e7fa8333',
    'consumer-judgement-p2': 'b95f193dd1341ec20b65d12fd0b77e882b578b3a9819839269565fa05b642ea9',
    'consumer-judgement-p20': '7b0aa987258c9fe2bd9ed438eeeb8f0a2aaa943e073e44f540639389f1ddcdac',
    'consumer-judgement-p21': 'd02a3c6c034fbf2699a3ab15187769c16c1dc21320660d9e8a32b1c649b26512',
    'consumer-judgement-p22': 'c8c5952b2cfe603ec87f21692514cfbab9a2cea2cdb98ba6a735bfc7ccbdc67b',
    'consumer-judgement-p23': '35494cb2b27f08ce13cc12ffda68ce0c1d3aa42f4ad31120142630ff1eede991',
    'consumer-judgement-p24': 'db267f8653658c5b4388b862448f8e33c2d6c47b3f21e14e3a2d989c3ca26190',
    'consumer-judgement-p25': '80c39248e19d0a36abde9a989cb41808a4a901041f30aa51feb514ccc8b8c57f',
    'consumer-judgement-p26': 'aaf5d34f633b121396005d75bdb09f01f7ae376fb750de90ec56ecb4cb24b36d',
    'consumer-judgement-p27': '9e4aa7a179b37e559d9420b572e928e2ba6cf3a9c56c32a6273010767e6e238a',
    'consumer-judgement-p28': '72014418835481f94f6652de98067de000f0a9772226a04a300c021da0210666',
    'consumer-judgement-p29': '0b6af6ce061789c9919facc4eed93e6b657ef1350cd7204a397fab80622a9f92',
    'consumer-judgement-p3': '4548b91bead62d3020ceec37d1ce2f1541bb501fb9b0fb7b5c5e2c045905cd3e',
    'consumer-judgement-p30': '0e2842f9950b4b806231125f891081b70740a202d3e79195a4e9882e6378f951',
    'consumer-judgement-p31': '6111741685fa733b0c9b605025143960b55350e039251ae58c88668cb45f03e2',
    'consumer-judgement-p4': 'e7ecf713cdfeb4bbd5fff9f3598d4ff7b727e169cebe8ac30f94cc47b12f45ae',
    'consumer-judgement-p5': 'af64a055c918be2f75e3fc0d98508c491a1d22b2eae5730a6577dffab8bc4c35',
    'consumer-judgement-p6': '9589c119b62804770414cc855cdb23718f0f0cf49b6c74762821a593fe5beae3',
    'consumer-judgement-p7': 'f631339483d02859dba2e418ffe69dfd1cb9cf100b8f4e867bb91494c6c0fe8f',
    'consumer-judgement-p8': 'd3560897306b2b4f071babcf7ace1a46e24491eb8f139f707dcc558a08f21725',
    'consumer-judgement-p9': 'dacea7039e7a4a43d9382d4a0fb436f0e83e9c07d6167ff833f1889573c86a4c',
    'consumer-phase-evidence-crossing': 'afc393f79ceae905257aeb47ebbe5b50405b067b8b5fbc81c9655ed03b349cf2',
    'consumer-phase-evidence-p1-a': '5da99c4ffd678b7b755fd845c443a2fbdd354c4e1958ab81990bf9f808eac248',
    'consumer-phase-evidence-p1-b': '8f15380f79d839adb97112bdfab02cba072873091a2966a2da2b003152f2e648',
    'consumer-phase-evidence-p10': '4cc3c7edbb174494dbd223bef4bf57fec6ea3ca68fd170de49fb14e45a93d639',
    'consumer-phase-evidence-p11': '23821e220a2e63db75094c33794c9af9ec88647c2bff96f5c5173e8dfb4dd80a',
    'consumer-phase-evidence-p12': 'acb6b3ff85c6d276d9c4f25b507c2b2838f9b94867b599d1d182828f7d1c1703',
    'consumer-phase-evidence-p13': '5ccd8df3049ba0b767785dcb41c3e5039803971cc4b3e6dbd3eaec03f06ed844',
    'consumer-phase-evidence-p14': 'b60c72b6420d828b916f61cda2c3a74ef3435a7c362aac9ec038fac56fbf3aa0',
    'consumer-phase-evidence-p15': '3e8c9b7cbb9379db5d8f8e40006a8eea313bcca88f69d6044c5936a8f457c62e',
    'consumer-phase-evidence-p16': 'a6e45439b21f36d8c677eee4c10b7b0d5352cef3a46d663ced42965683dadd3e',
    'consumer-phase-evidence-p17': '42ad107a0b25e9c4c26162344714b4fb63581b8b32516564b17ca5883280dbae',
    'consumer-phase-evidence-p18': '7ae4f0aa8b28e773e7eef1c99f4389d2e767af0836c8ff0f274424229e0b7371',
    'consumer-phase-evidence-p19': '78870070007caf8f2c45ea5f4e69856836dfd0e41629f63d59d8aed5ff8e6aa1',
    'consumer-phase-evidence-p2-a': '5f36f122bc2b17f4c666170307a4a27fb2662e44ee500fe8b7268395a4149785',
    'consumer-phase-evidence-p2-b': 'a54cd1a57a7105f0a47e769a9d8dfb7c189fc9cab7da8f2a1f423a865d319ef0',
    'consumer-phase-evidence-p20': '503bc6d439ac0d0a1b6849046c543552e5a1a1f4c5662eb01d7fa11bda0ddb2a',
    'consumer-phase-evidence-p21': 'e2e4f82d28c0f3939eb0938bf7ff4986ddb8d8f4b106058abafdf1632bd2d0b9',
    'consumer-phase-evidence-p22': '1e200cef6275fbb5216e216b09fd7df9627e97d5fa923b49d08d681113c16a14',
    'consumer-phase-evidence-p23': 'fe5929c6b32f2c3ccb0db1c302ecc25b9699e519e260173834ad3241e4e63075',
    'consumer-phase-evidence-p3-a': 'f15c9c06588b8e12fda0353ee6e2c1a1011def529f85d69847a1e2dfc16b0caa',
    'consumer-phase-evidence-p3-b': 'b40e0237d225e753eb80790949a000d7823d436925f0deab7a9d8c8b716c9887',
    'consumer-phase-evidence-p4': '0bbfcb2d6432fcd4e9c19ac9328ef1eff1026fa1aab83fc36b03940271be0e62',
    'consumer-phase-evidence-p5': '48ace45e813ef3a1756e5f48e4ded5b9472577e9160a617b88414ac8914bd537',
    'consumer-phase-evidence-p6': '47281d6586b00cd22ccbbecb618ce9666b7682d70dd9c40ebad841896da2c2e6',
    'consumer-phase-evidence-p7': '6a0704f79ab94e35cb6dacd9adba4b43b5e0eacca16f43b70d4bad48daac727c',
    'consumer-phase-evidence-p8': 'c32735eff3643a016d5b9691138a31d06415a3d1cec6a819e6172efcc3458fc9',
    'consumer-phase-evidence-p9': 'e0ba2c3973f771cff863769713672e032a749d51b18a2461f960ea234a8c11d0',
}
C02_PROVIDER_INVENTORY_SHA256 = 'd6550984016ffc97a4e39c7a401f883a9ff261da22464e757e513e4f5171d707'
C02_RUNNER_EXECUTION_SHA256 = '586cd2ae3807cc8df17c2a5b8831370652f98e85276ea4410659a53e2d17defc'
C02_COHORT_INVENTORY_SHA256 = 'b68aa5f0ddba754c75f8ef9034b36ae60bb46a454e8fd57407509ea5a4d75fd1'
C02_RUNNER_CITATIONS = ('items/806/plan-c02-run.md', 'issues/806#issuecomment-7463503844')
# The two runner targets whose shard counts and cuts K3 lets C02_S change, and the judgement target's path at a source.
C02_RECUT_TARGETS = {'consumer-phase-evidence': 'Judge/ConsumerPhaseEvidence.cs',
                     'consumer-judgement': 'VerifyRun/Consumer/Judgement/ConsumerJudgement.cs'}
C02_JUDGEMENT_PATH = 'src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs'
# Decision issues/806#issuecomment-7488988621 point 1: the one shard of the second sizing run that exceeded the time
# limit, consumer-judgement-p21, spans the cuts 28032 and 29924 of the judgement target. Exactly one cut may be added
# strictly between them, besides the cuts after the last cut at C04_S.
C02_SPLIT_TARGET = 'consumer-judgement'
C02_SPLIT_SPAN = (28032, 29924)
# The C07 re-measurement of the two consumer targets that c07-verifier changes (issue 810, items/810/plan-c07-run.md
# 3D.7 K1). C07_S is the full SHA of the source commit the shards were measured at; C07_RECEIPTS maps each shard of
# the two targets to its receipt digest, computed as C02_RECEIPTS is; C07_PROVIDER_INVENTORY_SHA256 is the digest of
# the canonical inventory of those shards and consumer-repeat-extension; C07_RUNNER_EXECUTION_SHA256 is
# execution_runner() of the runner at C07_S and C07_COHORT_INVENTORY_SHA256 the inventory digest of the three
# ConsumerPhaseEvidence typed cohorts at C07_S. While any of the five is None the C07 rule never applies and every
# head is judged as before. The one runner transition it admits is from the runner at C02_S to the runner at C07_S,
# which differs from it only as 3D.7 K3.1 to K3.6 admit (c07_runner_transition): the TARGETS and PRIMARY_CUTS entries of
# the two targets that c07_tables_admitted admits, the six cohort hash values, a third cohort for each of two static
# field groups with its pinned bounds and derived bootstrap spans, and the aggregate expression. The companion
# workflow gains one matrix row per added shard name and its limit grows by their number (c07_companion_admitted, K4).
C07_S = 'eae288655fe5ea7ead74341271e4f6971c80926a'
C07_RECEIPTS = {
    'consumer-judgement-crossing': '962985017020ef3ae91b2994a55c61988313a19814126b7be4d736071af747b3',
    'consumer-judgement-p1': 'c1bbe0ca4bfe386da375c2900e8ac5cf68bd1e7e89c126a96a9ffc36f35b27f6',
    'consumer-judgement-p10': 'acf1f65d5956ba9f165ec17572fd197798a11cfd1c1c8a9eeb92eaa29f197e17',
    'consumer-judgement-p11': '92db9fa2b234a8b049266525677dcbae127c404437d447fea3c3d9653f475519',
    'consumer-judgement-p12': 'a700c9f5e794751d9795bbe4ac48544f26e0f3214ca43b99a0875057b4d138ec',
    'consumer-judgement-p13': 'c7733bb72c234c4035e27552c4e5f4e5d2e3c1409e1157b43068ba3fd1f67144',
    'consumer-judgement-p14': '02e5fee281c4c994431d8e9e60345b9469333f550bbfb5df59d773c361152730',
    'consumer-judgement-p15': '0111524b8ee3e5217978b85e84dda9eacbe3fccbde04d07319eb5da3af7ea69d',
    'consumer-judgement-p16': '0afc5b16bbbecefaf7c021b3826ce79b3115494efbff9a295fbaf9ad7e9b1457',
    'consumer-judgement-p17': 'b41062e4e79dcc82c6a41dfa8c1bc16f93c48d8df8985312b498897c361ef01d',
    'consumer-judgement-p18': '06648940e63ac55ed06548803e9baffff48880feefff69803d3b024d6ce3f7ce',
    'consumer-judgement-p19': '0cfd128bce06e70c7b114feb13a8677a39491508a71764aa04960462ecd576c2',
    'consumer-judgement-p2': '334c332e7ab24707c57cb0bc957e7e4b483def9881c28946208150fa5c1e84a7',
    'consumer-judgement-p20': '48241a5b2ff9602fd58d8ede011fabb0e42b9ea45e23e149392b1752ed2c27b2',
    'consumer-judgement-p21': 'dd783d0b1db24ae2ac73387c500693620ab96de614eb810dc8e61ff76916bf29',
    'consumer-judgement-p22': 'd8c7cf119c1349ae1e68b972bff847110963fdb133add783b8fd1c2892fe0551',
    'consumer-judgement-p23': '1d8e6d3e0698c7c954e3b56601ee68cd6033b0a39983a5b69d2214212fd7061a',
    'consumer-judgement-p24': 'e0c5c39f42da4d231666f625a93fd93c14e74f5312645dd6581a0367d4c1a389',
    'consumer-judgement-p25': '6922b6d71fb7dde640c61aa04fc5aeb5fb6a9a7a268da33b4f87f4667a48f160',
    'consumer-judgement-p26': 'a772d6b389c0da2a4d90589002d52515e9457780e47881c9784cc8783d8e9bf0',
    'consumer-judgement-p27': '1126e4ee4a309d67266861b5298d3c67d9ee1893c76b9db5c024be0dc85bf2b7',
    'consumer-judgement-p28': 'cab1b9962399863f32a6c484629d73c9517ad21f1c9ac309b175b9a159d4abc6',
    'consumer-judgement-p29': 'b5841a7c7230a8145a3bbe383efc18e7d3223bfd0549b724e363d47e1649f5a3',
    'consumer-judgement-p3': '4956949c993a7bdc05159bf9aec359b0c4d56a4ef73ea1d71110bc538126233e',
    'consumer-judgement-p30': 'c54efcf8f2af4e77897f0e55fc677c254cebc79908d79f2c0f5c93fe8acd502d',
    'consumer-judgement-p31': 'f2a866ecd46aa924cdb3aa1601dd12ab6dce148187c87f4a397e6ae3466cdfb4',
    'consumer-judgement-p32': 'c7eedbd180753e8abfef0513107978d89c8df5b8a32819a8aded89226f65b8d0',
    'consumer-judgement-p33': '053f3c7d1ae426cc6f18c12689ca35d3653b7093749ef62043b22b0d27f7d31b',
    'consumer-judgement-p34': '9584db3a2f9e47eee399ba576944e44957b3dd99625033dc69fb2b80bcdab3e8',
    'consumer-judgement-p35': 'd8e820794ab2765ebca70b095a00751a3faadb84d943d8231ee91484480aeee5',
    'consumer-judgement-p36': '46c3bcf21faec0ab06fbd584c8f20e929514f12526fa53998fd19cbf2b99eb3e',
    'consumer-judgement-p37': 'c59b077abfaae6f73697dd968996635d08d7f2a0c8a2f8dd4f81f8fa26d61931',
    'consumer-judgement-p38': 'a188ff4843e8d5e528a4bfe8a24e3a9f3e54bdfce2240820f4cc617605758f77',
    'consumer-judgement-p39': '31be850e6329d4e3345f69428d4270b086a743a93d7cc3e7aa441323647942b3',
    'consumer-judgement-p4': 'dfc098a2160941b628674e0824ce7f74c95501fd8563b956f088914cdca1e85d',
    'consumer-judgement-p40': '638525c8c784ad74c6be49b85267f6e1ad390e5211d7ce6abda568f2ab291f2f',
    'consumer-judgement-p41': '5a3c603c3b678033fa857b52dfb8783263196ffbb70098f743821e0a987c8803',
    'consumer-judgement-p42': 'ee7bee32294742dc78a157f33888b3571a7bd7d1c8438255c8e9faef32aac62c',
    'consumer-judgement-p43': 'a9c271a57401612f57e392287850a63ca2ec48531a255812f1a59e458630a097',
    'consumer-judgement-p44': 'c235bb5f97bddb0bf7e748bbe64ad20e7caa18d9aef54e5bfd1d3975fade6314',
    'consumer-judgement-p45': '2cc3c4c7095d949131068daaa38cf20a4ab976d71b073e144959aea88190e5ff',
    'consumer-judgement-p46': 'a44bce13be27263b1c5495878e62672fa0e8f3e5d85fa6b7073340ee26291429',
    'consumer-judgement-p47': '19c961f2ae9ef57567f28f1c0ed111661baddb191391bd159ea32e0d2b4e0c1c',
    'consumer-judgement-p48': '90e3db3371de1fddcda51de3d829327e3a3fadc4b8a9d550af147c47fd291140',
    'consumer-judgement-p49': '5878ed36bc7afecb8242180da49f91b668fcf5557107f8d227ca41e96ef6664f',
    'consumer-judgement-p5': 'a2ebcf210697b9252f69ad8fc4df6eaa4b23b989bf1003e690db776016f89f86',
    'consumer-judgement-p50': 'c92ea18cdf02f385a4d43631773f5089d2b18a8d742905a6c79b73709127719f',
    'consumer-judgement-p51': 'b4f4b2cab5fa1ccf169f64a734a1d86eaa2a7b9fd2f745bc6b3941c7c65db03d',
    'consumer-judgement-p52': 'e78f0889c4f92885e37254000059292985e9a5137ceebcfe517c157319ad6827',
    'consumer-judgement-p53': '9165a40a2555ca667248502c776cf003ae35758808f5867decc6ac3babecd8af',
    'consumer-judgement-p6': '332dfe9aed5f29d26e772fd8fdfa9c1e04cb5f87cdeee3e7e3f47e87c0eb5fd9',
    'consumer-judgement-p7': 'cfc68ad32840adf2bf26946cfb80cb541024aca32c0ad123e625a5eacb699135',
    'consumer-judgement-p8': '8689160325811b7e1f476310cdd5899dddd8c638f493eb5f0176865e1a4ccf21',
    'consumer-judgement-p9': 'a1e6eb0a07b8053a88f4c5e89c72bbf91c3a90848ceb521711085696a5107487',
    'consumer-phase-evidence-crossing': 'd8240d862f4133fad212440f1633a5efd92f6885e761d4f0e1e9696d91d3f64e',
    'consumer-phase-evidence-p1-a': '75bbeeb7d3a51a4af31a6db1e104d5ae20fca4c391d9c4b4521d63d2a01204aa',
    'consumer-phase-evidence-p1-b': '36a240e45a1d90af27193b7484e7bb214dd71f95fe2583cff790480332acfc03',
    'consumer-phase-evidence-p1-c': 'e854b91687ea7e5fd1dc049cc4bf9680d7dfeb43c453693460909ba2c09964f5',
    'consumer-phase-evidence-p10': '4a11f5638a9db4647ce0b7f1e0224c81bbe914fc4841e981ea4f70b26bb4acfe',
    'consumer-phase-evidence-p11': '89a81f32a66ae4c18b84563e8da3ed71678690fdd8fa96ad39b844c7163c8e91',
    'consumer-phase-evidence-p12': 'd6c62191b4e8b867f68236074ae5fdf8e80b71df3342c4029a41869238124797',
    'consumer-phase-evidence-p13': 'e806df6b84fe43f035fa16b24f3bb6b2ed95b6de838dd3fc2303bb444ca04d57',
    'consumer-phase-evidence-p14': '2090c1b15fbdbd3ba4b95a71d4c69838412498d22f19f216daadfa250a426cb5',
    'consumer-phase-evidence-p15': '1b24e787f410f219c0c0271d5b8048864c5d8c6066ff58c26fffc2d7a88e2a44',
    'consumer-phase-evidence-p16': '508e1242cf82a40bad1cf5cf0fdce198c14fdf4ccb31a4c6a0ca166d925471ea',
    'consumer-phase-evidence-p17': 'd724015a4822a93350bc29444bb8c06a1b15f8833eb81e42001f528d32091cbf',
    'consumer-phase-evidence-p18': '6c36df16ddf9d71dd4b385ff0e66c5b5bbc797ae928de64c2526854ed4767dac',
    'consumer-phase-evidence-p19': '0de1c6b3e0df7420632fb72e647d5e3115ead1e83658b8fa4a13d3373302708f',
    'consumer-phase-evidence-p2-a': 'ee82bbd86b81f3b676c36471da52a50cceac21a1871333ef507ed997394afa1b',
    'consumer-phase-evidence-p2-b': '3acc3e29e55a17381dd30f42d3cd8aa78a7ee14cb39e31e94951659bd4746de7',
    'consumer-phase-evidence-p2-c': 'e2e99a98579bb01e348d43df0d27bbdbdd01e765b1b35a7e257cb39fb8f76e79',
    'consumer-phase-evidence-p20': '42658b56c587485afef6f8d0bb667a12320a2ed8ad35011a1be14ed430e55451',
    'consumer-phase-evidence-p21': 'd72af8e32a30d78f825633fa417e92c5336831b796a7ac5ac40a2a9d1f7418d3',
    'consumer-phase-evidence-p22': '1d2658281e9ab10a935892a798c77096ddc617889d6468056420e92a87f30917',
    'consumer-phase-evidence-p23': 'b64b0fbba72fa3c160a324b028280141f91f5dd30c92bf46d3b971b7259565c1',
    'consumer-phase-evidence-p24': 'af1d2b5da9b14bc90f3ceaddb3ec07233c4503d4635f0457d9b1a9154b489d66',
    'consumer-phase-evidence-p25': '5f3144a5f5e2f5aadf745cdf83fedca53a9a8d136371ef96e99b2c325f36dd5c',
    'consumer-phase-evidence-p26': '18fa6e7e9be29831f501840e5ddce10d23444cf7673e51ebc2cb736111382d20',
    'consumer-phase-evidence-p27': 'a80870eb4e98b45a4bdae794805e02944d09b25068b4eb1bddfe0986e52cc252',
    'consumer-phase-evidence-p28': '9435aeb06bfbf6abfae7eede72c1b69bd9a8a53c8738ec8cdcdb685d177044ec',
    'consumer-phase-evidence-p29': '3dbd8460ddc270d00c4055b6dd003857d7f5052a6c9f471ba9839247da1a7e1d',
    'consumer-phase-evidence-p3-a': 'f98707d6875b86946db28f37c9f6ffb801c681f76ae0323f76670eecc0e1779f',
    'consumer-phase-evidence-p3-b': '60e7026a11d537644bac6135d6c1bfc6e83baa3f237689fb29399942ad2fa45c',
    'consumer-phase-evidence-p30': '8c24b89e0f7fadd84841aa1c6b6b02d231b746aa56b649a5509e28e82079940a',
    'consumer-phase-evidence-p31': '200515da1471815fb73483cbd84b1038e782511a4a210894779f8599dc7221dd',
    'consumer-phase-evidence-p32': 'bdc31ee7af6d163f0f2d18592d84ae0eb6aa2007048211e50964e050b3f566fa',
    'consumer-phase-evidence-p33': 'e100be60c88a5e626330620a238190c8f11ec7b650d2b8227a98d08dccd1aaa0',
    'consumer-phase-evidence-p34': '678600979093398eef34256866fd6c609bd3dd10903b889737f7454535554e5d',
    'consumer-phase-evidence-p35': 'd29c7c25163843770f61d05d650f79fdbd26b668614b8ebc56d4ee9c1e62362d',
    'consumer-phase-evidence-p36': '47517afe4068320b79a7449b758b8e6bbaa1f40c3890fbc711c436471c6b4d7d',
    'consumer-phase-evidence-p37': 'a6e440bd5b818f3d8e8a6954efe1ac10f08615ab205607b8baf0199fd9364a07',
    'consumer-phase-evidence-p38': 'fcb0ebaa3a69ca43b38dafb967294aa8c8c04c5a3f8d532ea3500f5c28bcdb14',
    'consumer-phase-evidence-p39': 'ef284f945ec48085f5fb4b22c77544c8f01b9267c1e8f28885d4b2104275e83f',
    'consumer-phase-evidence-p4': '4076b1d02e66707f2cb8ae639a11094290d2aa42ece0773037c3225d4c675970',
    'consumer-phase-evidence-p40': 'a710c2159bfc17efcf0e9a7898d8eecbe5704cd068b4fb4014c3327db4e7417a',
    'consumer-phase-evidence-p5': 'f35411cd8d4387e3baea4f5ad6d5cd9a65132de23bcee81143b959fc0e88a765',
    'consumer-phase-evidence-p6': '5dcf4d913fa4a9c478c13d77b98f345b28c9444d52127e33882147c78df1b18c',
    'consumer-phase-evidence-p7': 'b4a359c0c82b17aaf1411d7afcbf5bef8b61ae704facc01c25b1d066469a33c9',
    'consumer-phase-evidence-p8': '5f0208c78f20b40b05d57aebffc88d078b1c911c83e8ae63afa44aabc854e228',
    'consumer-phase-evidence-p9': 'b36fc50d635ec5464c39586a296b989a3847aec65088b31fc637bf37b42ea9d5',
}
C07_PROVIDER_INVENTORY_SHA256 = 'd87f92b8ac88814c0cd6e864ac7c1f2de3974cb60dd27503668949a5c31a48a5'
C07_RUNNER_EXECUTION_SHA256 = '3f2ebad2633e5d8712d1028ccdea746c45613fd445da466f39baebaad3143aa2'
C07_COHORT_INVENTORY_SHA256 = 'a07b52bdb1748b3e05ec9367021212ce4bd27a67a2098588f90aea99b3fb556b'
C07_RUNNER_CITATIONS = ('items/810/plan-c07-run.md', 'issues/810#issuecomment-7466001297')
# 3D.7 K3.4: the C07 rule pins, for each of the two three-cohort groups of ConsumerPhaseEvidence.cs, the two inner bounds
# (b, c) of the three ranges range(a, b), range(b, c), range(c, d) of that group's cohort loop, and C07_COHORT_RANGES
# names its outer bounds (a, d). A pin that is None admits no runner with a three-cohort loop. The pins were set at the
# S5 commit from the receipts of run 48070910848 (issue 810 decision 7520608192 point 2; plan 3D.6): each of the six
# cohorts of the two groups is estimated at 1400 s or less.
C07_COHORT_PINS = {'consumer-phase-evidence-p1': (7997, 8002), 'consumer-phase-evidence-p2': (8012, 8017)}
C07_COHORT_RANGES = {'consumer-phase-evidence-p1': (7991, 8007), 'consumer-phase-evidence-p2': (8007, 8022)}
C07_COHORT_LITERAL_OWNERS = {'CONSUMER_PHASE_EVIDENCE_P1_COHORT': 'consumer-phase-evidence-p1',
                             'CONSUMER_PHASE_EVIDENCE_P2_COHORT': 'consumer-phase-evidence-p2'}
# The expression of `aggregate` in c5_workflow.py that K3.2 masks: two physical cohorts at C02_S, two or three at C07_S.
C07_AGGREGATE_EXPRESSIONS = ('len(physical) == 2', 'len(physical) in (2, 3)')
# 3D.7 K4: the companion workflow has at most 256 matrix rows (GitHub, https://docs.github.com/en/actions/reference/limits: "A job matrix can generate a maximum of 256 jobs per
# workflow run."), so the re-cut adds at most this many shard names to those at C02_S (206 rows at C02_S).
C07_COMPANION_ROW_LIMIT = 256
# The C14 re-measurement of the two consumer targets that c14-verifier changes and of the third consumer target it adds
# (issue 846, items/846/plan-c14-run.md 3D.6 and 3D.7). C14_S is the full SHA of the source commit the shards of the three
# targets were measured at; C14_RECEIPTS maps each of those shards to its receipt digest, computed as C07_RECEIPTS is;
# C14_PROVIDER_INVENTORY_SHA256 is the digest of the canonical inventory of those shards and consumer-repeat-extension;
# C14_RUNNER_EXECUTION_SHA256 is execution_runner() of the runner at C14_S and C14_COHORT_INVENTORY_SHA256 the inventory
# digest of the three ConsumerPhaseEvidence typed cohorts at C14_S. While any of the five is None the C14 rule never
# applies and every head is judged as before (K1, K8). The one runner transition it admits is from the runner at C07_S to
# the runner at C14_S, which differs from it only as 3D.7 K3 admits (c14_runner_transition): the new TARGETS and
# PRIMARY_CUTS key `consumer-c14`, the two consumer targets' entries under the rules of c07_tables_admitted, and the six
# cohort hash values. The added shard names are the rows of the second companion workflow; the coordinator and first
# companion workflows and CAMPAIGN_LIMITS stay as they are (c14_second_companion_admitted, K4).
C14_S = 'a308ae135ddd2c33301c006494e847fa43e7b8a6'
C14_RECEIPTS = {
    'consumer-c14-crossing': '9dfd5cb87ef0285d3fd6161daa3e5bfcf18e6e9448aeb956f86a0bcac54b0153',
    'consumer-c14-p1': 'c136575f9dfa25f1d996f4a1127d77c5813fa90b3c1363796311a1f87226ad59',
    'consumer-c14-p10': '03c02d702c804c5ef37050436fc57b9c45721afd743d7d88d1d508f20151df3f',
    'consumer-c14-p2': 'c9380c60301e163e7d2efdb4dc2ae0eaae15225cc83112c1d5bd89f6b8607594',
    'consumer-c14-p3': 'a9a2357eab09ba8814f37d01ceab2122c87201303c96d225007e114d668ed2b8',
    'consumer-c14-p4': '04f775e1ba2bb36a3138dc8ad8bb1c6add42f23a1d3139b64490c26cd412109b',
    'consumer-c14-p5': 'dd8a6dc05f3249cc54df4d3fb5a6fd01cf5ca35f671cde688ee2ded4e30215a4',
    'consumer-c14-p6': 'c27654bcf1133fa26b04a4aba9300c27cbd614c783ff70d1a7ceb0d8ebd21e58',
    'consumer-c14-p7': '09cb669fd39ff4e21ca32550ff974ca5eedb198733db7154a0bccd7a8e443c01',
    'consumer-c14-p8': '2b30541496ccf84f4463d85bb8e75942b6c25f7fc3fbec05cc493ac90cecd297',
    'consumer-c14-p9': '0bf90047594dbf3b79b0064dfec4976f1c4b5157e6aebc3f5e729fce316832cb',
    'consumer-judgement-crossing': '57ab468ac2452fc2df9cbbcf1d09ce5a8b1c3fb3ffe441fb35b7406d6100fbd7',
    'consumer-judgement-p1': '83b1e1cc045a8c447c5f1461eff69a2c5016f55299be5cd240446224635ac00f',
    'consumer-judgement-p10': '760ac15000ae2166ba3dbd3b2291345aef5ddb397f072e35cf82ac661e997818',
    'consumer-judgement-p11': '0996ebfc1f7cd8335a6b6d77dd9b3b20164a4821f65ec5cc126f4a750f31f51f',
    'consumer-judgement-p12': 'e69fa999ee54891be3a8bec324c086f0e7f2897d6b08fa8240efe10aa9313557',
    'consumer-judgement-p13': 'ed0999bb30dc45b76f997cf50c8829269f9c3fc41067ef462ecd4a75920ae030',
    'consumer-judgement-p14': 'b1763496368c458c6facc1cb0aea9d19bd4fc4ad84b2eee8208f18cb9e32cb79',
    'consumer-judgement-p15': 'b07f329ee6aca3b931cc0cfe096573d9b547711325be238053a08c3ae4426875',
    'consumer-judgement-p16': '2425128d04be65822d04597e681f575de403477b558ebb135f2f337182fddcb8',
    'consumer-judgement-p17': 'f86ecb4a3fb8a20a25cc17be1677faabdf3d966dc68143ff1ac2c32d922917fc',
    'consumer-judgement-p18': '9f630e2ffbb7182a635cf680990e1286b674db7382534e2dc85026486207dca1',
    'consumer-judgement-p19': '85670f6706742a2eebecc187c9f2fc818d9142e6e15752cca9b2207d02a4901b',
    'consumer-judgement-p2': '7a79690e068dfe240c065c48c03fe8543b1c2497a362e30e0c41c547d3a0ae91',
    'consumer-judgement-p20': 'c819a4f47a4ef54fe058cf69f7fadaca51d06607da03dfce3dd4401478e467b9',
    'consumer-judgement-p21': '6b72ef94b90842062643f6b272fc75c750a4a81c052751a5f91316d06fc830e3',
    'consumer-judgement-p22': '100281ae42a4ba4b9f6b18afbd7aef732e77bcdbde26abca3c0de686188d2abc',
    'consumer-judgement-p23': 'a20a710adddd036e58e842f327b261219576b4ec72e4307589c633b68f9607b1',
    'consumer-judgement-p24': '249a1bec16cbddb3c052bf36d0565a1b7e8a394b5ea4ab1ec2b21f381a835e3c',
    'consumer-judgement-p25': '68eae5f3aaa41e3a20b71a3f6c33a68a1863379dd56a539aeb2a5c0960adc113',
    'consumer-judgement-p26': 'a65f7d674d7272d15690f36712c00ec360fc2677a7906ac38e5a1d57358895cc',
    'consumer-judgement-p27': 'a5f8cb90959b02da5511b02ee038c2807ea0dce30d9cfe4021305f5beb59b7ab',
    'consumer-judgement-p28': '8e6a18ae6dca50b3e06050e8514a97aed752a7c26ef596dbcef1b2abed844b24',
    'consumer-judgement-p29': '0602b6101ae64abedf0720aaa084b1c2ac059bd9c32e30e2091bc271a89c135c',
    'consumer-judgement-p3': 'e9472b30c78c58fdebec3272deab8a34eaaec3d25635e1fa629bb23ea8735f4d',
    'consumer-judgement-p30': '27d01e23cf4fe2ef99788d3aebc52bb8ff28e7babc666160719b696dec54a57b',
    'consumer-judgement-p31': 'f89c47766468ed8cd466a6a9c7712ec2069d524334fdcb73bd33375bb5d47d75',
    'consumer-judgement-p32': '61d95ec4662433514486d4be576bdf0bbe324a8ce2104c30ec5592e6009d5a9e',
    'consumer-judgement-p33': '389f9fbf236db60db5b14893cc5be2075cfdf8b0b53861b6798d8e4cceb35f13',
    'consumer-judgement-p34': 'bbfa2728194c2e2e8044b1f00181dd760e8e205233fbb14f801252b2a2f134fd',
    'consumer-judgement-p35': '951939123267292d989c4a75aec2f38d0e01ba163e3cc1f92304ebd0b086b708',
    'consumer-judgement-p36': '8acc7c45733b22f0d8ac4545cd309546830838e0c40de2d341d85bc6cb3655db',
    'consumer-judgement-p37': '7f21cc598b59408f17a69f4190eaf331d42f4aa0313f2498af1e786dd1e2bcfd',
    'consumer-judgement-p38': 'a204f8c969cfab994f68b1905efe0441ce5ab8768051daffcf26b0cd9d0b0a7b',
    'consumer-judgement-p39': '966d1ce23a8ce7d2f65f50c14bb7867044a1947793de91168c1660f3b6af3acc',
    'consumer-judgement-p4': 'ef877faea678d88f1055266dc7cf7e5bb4de92f3c79ea2b48a8ed12f2c3e5df2',
    'consumer-judgement-p40': 'e4b951dde9fa9da390fb57cbdb42395b896d12f1c735e7d516783532fe0515e5',
    'consumer-judgement-p41': '04baba2db829979448ee9c385a6099fea0a30a77fdd2f8b9eb05f1966fdd448c',
    'consumer-judgement-p42': '1d2fce59b644d7e02fa5b912a70b89e0fb46daf5e907b27182fb922a2443fd53',
    'consumer-judgement-p43': 'c5a7e8548e4ab59b1521026cabc0d24fe9433ddc5fd60d6e98ce48196c7ba188',
    'consumer-judgement-p44': 'd39e88d0b51e59abb40ceb07427f61eed455e498127beae4a05ddc48778c0eeb',
    'consumer-judgement-p45': '971c5bf17e6ede62e6b2c75e377711d8227d30338f57588ac150cb1a154665b6',
    'consumer-judgement-p46': '6547d758aae5f3864faa674dd11e40a91423219ea6854ee96c93957a8c038957',
    'consumer-judgement-p47': '95c980078b37a6af4dfc853c4cb114e06f29edeb62ce5d76d98a4967ec3535c2',
    'consumer-judgement-p48': '904d1ef2356fb4c2c170f8ce7a169b9327dae12b743069b7443400227d7e674c',
    'consumer-judgement-p49': 'c3f6e06f7fe16f27c233f834ffb105fb0d900ba3c94c6c2f669dc4407209fcc0',
    'consumer-judgement-p5': '90eb7aa3173f39b1d8b46e7034edf7b0c495db0c4939031f7e518b8bf0ca5686',
    'consumer-judgement-p50': 'b1f8693646d06378d8fb4de26e95d6ffe083a478513a138a6d5bd4b7d7ac5b8d',
    'consumer-judgement-p51': '5dadd07d8e807a282809f7c523d355272c149f2b9983433820d0bb852e73a7e4',
    'consumer-judgement-p52': '633e36d0d2fc36d6c9ce9e5be0f4cb901e034ae9f86c4619957e428a8751b3e8',
    'consumer-judgement-p53': '5020efd1152104eb56cf053d539f2f2e89040a01a06124ee01ac1f5896af7cbf',
    'consumer-judgement-p54': 'b040f87d0707c29c2ef4517fc3acebabb10bae31836dfa89320c35f967bdd251',
    'consumer-judgement-p55': '0215f6d9569af4e177cc15d4fab94eb342a2040c0513f1ab2da22fe86941ffbf',
    'consumer-judgement-p56': 'd49788f35449b59269db2b7f16999cd7ab6740b57b651f5d85cb77d1a80262a0',
    'consumer-judgement-p6': '7d546864ebdb041401923214a273d001581760ee6f0f29756287024b1b2c508b',
    'consumer-judgement-p7': 'b5f3952a1cb64ab8b58049daf2e3a8bf661bac3c318ff25afa18c828afceae79',
    'consumer-judgement-p8': '4ca05d0f60f85404cc7d6f2bc3a5b9b5f7143bad87569ff0ca6178aa9dc25df3',
    'consumer-judgement-p9': 'b7a8a448966b6c052c25808828481d7c93a324f33e74e51c1afd8a0e844ba5b2',
    'consumer-phase-evidence-crossing': 'd6e4955543d6a92baeca19260322a10ad14833ece47ea7859d6d5dafd769ca4d',
    'consumer-phase-evidence-p1-a': 'be611235cfbd968de3f03b84e00bc831d060e24f153a2f27d2f99cf4362e544d',
    'consumer-phase-evidence-p1-b': '083f8a2d9dcd096da2bd2a3cba6841ea84383850a10b1cede23ca0c78dfac58c',
    'consumer-phase-evidence-p1-c': 'd6fdb642962c10ec5e4584551be91cf436d9606259208e20e85bf7320cb99e49',
    'consumer-phase-evidence-p10': '3f04ff17ab8f05fb95926a84e804517494a16af5a56e7a402b39f6dc43786b60',
    'consumer-phase-evidence-p11': '24c4b83bd50321b009533940464749a1a0310d739d3e0b1a5a2d52b11b7587ba',
    'consumer-phase-evidence-p12': 'c7c821486f5525ae73899305b538cf84cbf81a38c673ab878bab2381331d3b65',
    'consumer-phase-evidence-p13': '9ae54001fec0b98ce1b861d2705684c88984e34884eda2158bc3b22ddf418e41',
    'consumer-phase-evidence-p14': '1173530befcfbca08174549e4598242cd25517a0f7bb805961d8c4e12f1f1051',
    'consumer-phase-evidence-p15': '5778568342ede36f2a5a9f1f529c0470da0047d743963a0824baad2522c61b29',
    'consumer-phase-evidence-p16': '60ab2948985d963f9c2ba7df8fc8fa281184fb412988457912a1c8f07c09030f',
    'consumer-phase-evidence-p17': 'dc3973b821224e800f3206f836ce743b6b4ef0877ddb344b55df315e044c1c94',
    'consumer-phase-evidence-p18': '61cdcdc8bd1b29dd9d154ac863d7ca4c066452b19b38989d41185add8d05bd93',
    'consumer-phase-evidence-p19': '60703a31af171679220b86e22ceb23f7787764c26a4e4bc82eab6c4cad814d42',
    'consumer-phase-evidence-p2-a': '578fab4f68e22670f562da60fbf85aa5ab3cb30601b36036a7c0c89a3d41a430',
    'consumer-phase-evidence-p2-b': '5f4ebd6e037dead42b84718ed1681452c2c1d71a9de5296852869b88c56227a5',
    'consumer-phase-evidence-p2-c': 'db45541042fb9385f2b68acedf111de7b5b9733547d94b0b6e30262d5b089c1f',
    'consumer-phase-evidence-p20': '7d0ebf52535bb96f2955efb8208495e081552f05bb9ccb46acd65f5ee6b8bc88',
    'consumer-phase-evidence-p21': '355a93c8e086c9ab6ebdb27a04cf1b45495dddded96b36cb16f9a2e2c66b7084',
    'consumer-phase-evidence-p22': '90fda4a57d9e3869216b9bfabfeb4df20509f907f15808280400a84571a3bce7',
    'consumer-phase-evidence-p23': '754be7d37c171d5b17e35a95de6505b59cab64d604e738ce56ad814fe39387bf',
    'consumer-phase-evidence-p24': 'a594edb7563df439bd80dd317abe11f89b09f16168746e2d3d9c6fd93c495c2d',
    'consumer-phase-evidence-p25': '7f25d6308a9e7177a6be17bd2109df60564e3641153922bd9b40569bba6d4e76',
    'consumer-phase-evidence-p26': 'dcb35a5813783dcc16e1a6542ba3773d93d0fa0f4c751199eb2aeae53045d701',
    'consumer-phase-evidence-p27': 'd37c42d47bb34f58e8e6c051750368668866fca0c4563383ef476658c4e552d2',
    'consumer-phase-evidence-p28': '8aa40db7db894d0134b4ffc22a93c843d4659d8aa3fd7eadb74968c350935a1d',
    'consumer-phase-evidence-p29': 'b61e420ab6d922c0ba47b1cfebddee1be6521b5b2ecf5c3608c9cfd92e4570b6',
    'consumer-phase-evidence-p3-a': '882491202664d7000d1b29501fa7a0f9f03d6be1408b8885d9fd50eef94ad32e',
    'consumer-phase-evidence-p3-b': '8d52ca72450960cc991586bf5538b614154b8e8e43ca28298b1dc3720907e9fd',
    'consumer-phase-evidence-p30': '44f2fdad840329707d561e9e5fcb5c503e21009ff4dc8e99e78dccecd4f26731',
    'consumer-phase-evidence-p31': '65bda9a8e5a692b3d430df9b381d520e66ec03d380d28e1769b645c1e5f38e82',
    'consumer-phase-evidence-p32': '47b42e253d0649bcd2b2dc816d1c6a60714d258c184af86aa5ecda14c28baef4',
    'consumer-phase-evidence-p33': 'c9198eb145d1b1301ce3b644317aa4b55432f674afbb0bca1bfd2da301f53a61',
    'consumer-phase-evidence-p34': '38a0637433ac638f21415cf838493cf5bffc584d1b7d6ea17a34c1b8a1666266',
    'consumer-phase-evidence-p35': '14f7e6fb61c38afd6b362a43e6e3831f317080f72c2531872017c639a13de12d',
    'consumer-phase-evidence-p36': '896b9b6f889de24479718f2264ca95d9448acbee31e1e710d93136363289add4',
    'consumer-phase-evidence-p37': '0311ca808271ef13a062cc34a69889e42b6b5c60e72ad15423894824b8cf6220',
    'consumer-phase-evidence-p38': '07f354681f105c8402cf0fc56fc6dff7a2e43491e3e9860d90404e5920937823',
    'consumer-phase-evidence-p39': '550bee37335bb17d27cfdf6a643f29286edf0f6396b655b2267750cff1ebf3d3',
    'consumer-phase-evidence-p4': '230d174311d60f76100ad37b29852b349ec830af892084bffc7eba952326ee59',
    'consumer-phase-evidence-p40': '907ee6ef66dc0233302990fe29d013512adf8e23db441855a08d2cf6123f3318',
    'consumer-phase-evidence-p41': '2541f3839222463322f4edfda035f5127193c12a6ab216dc935e34461ff029fb',
    'consumer-phase-evidence-p42': 'eec86c06f420ffd4b60ebada681510fdb9aa4d8d51c7d36c1b7be6f2523b8e16',
    'consumer-phase-evidence-p43': '200136ff944a26e6fc202bdbbca46307515f5e88ad3c80b84eb43bd098de0056',
    'consumer-phase-evidence-p44': 'b07151964038ff4b084e1aabb45b59619e19c07abccb3c4335537482a8f87159',
    'consumer-phase-evidence-p45': '5abfa9a4e993ef695d622decd20e1cd157e5e998fbf8ac556d33acb354031659',
    'consumer-phase-evidence-p46': '6ca60aafd51720e0b7f7d0769281152104c4948755b9c2c5f4d66eea75d92654',
    'consumer-phase-evidence-p47': '980b0858e43d1c445afe21d036a6cd43df7908b8b113be0e5afd37c9a7dfe468',
    'consumer-phase-evidence-p48': '99eaed4963ddc8130051174f16793e17dab5535d8ba559a8ce02378817ebb392',
    'consumer-phase-evidence-p49': '9860b0b7e37a5a64051ab80bb83c97764b567aee124cd3377a74fd05f0bdb85d',
    'consumer-phase-evidence-p5': 'b02966740e64ceae814b64d3db72d6ce225510f1fccb2c2d08de2b2a398a4a29',
    'consumer-phase-evidence-p50': 'edc4c4220162f45aa411573584664e20639017adc01723fdaee8ef8b0f821bb9',
    'consumer-phase-evidence-p51': '65175116c216674bf0f759ba562b5fe92082a083c2f3c1f445aef280c060113c',
    'consumer-phase-evidence-p6': 'a9fb439684bbcb958dc38e3f7b713993ad4ab7caf2292500aaac2cc2387334a0',
    'consumer-phase-evidence-p7': '5c950e6af245a1a43160f82bb0d5f070ea6b932317757e7cb5641e834d06c735',
    'consumer-phase-evidence-p8': '7f71fac61d08522d01a9a99bb4e49cc6a54ad275417a778983fb82711a14e3e5',
    'consumer-phase-evidence-p9': '3a5bea3aa7f67ea5d3076e6353f74edb8e272579511de34fb32c4aba9aec8888',
}
C14_PROVIDER_INVENTORY_SHA256 = 'e1e3d390a681fd5a5c51cd9eb8dc1615d2368ba65ee1e6a356fa6a64024e82b3'
C14_RUNNER_EXECUTION_SHA256 = '7b13c6ac03bb1f5e8448eb270bf2e5800231c06090e357841bb9f4cc99e0c5c1'
C14_COHORT_INVENTORY_SHA256 = 'bdae655f437a876889c254e1ffb23fac30bf1cd47971eb9820e0dc24fff94d0b'
C14_RUNNER_CITATIONS = ('items/846/plan-c14-run.md', 'issues/846#issuecomment-7599444627')
# The target that c14-verifier adds (plan 3D.6 M1), its runner key and its path at a source.
C14_TARGET_KEY = 'consumer-c14'
C14_TARGET_PATH = 'VerifyRun/Consumer/Judgement/C14Judgement.cs'
C14_JUDGEMENT_PATH = 'src/Parchwell.Verifier/' + C14_TARGET_PATH
# 3D.6 M2: the C14 layout adds at most this many shard names to the 100 of the two consumer targets at C07_S, all as rows of the
# second companion workflow, because one sizing run measures at most 256 rows (c5_sizing_rows.MAX_ROWS).
C14_ADDED_NAME_LIMIT = 156
C06_COHORT_OWNERS = ('consumer-phase-evidence-p1', 'consumer-phase-evidence-p2', 'consumer-phase-evidence-p3')
C06_COHORT_LITERALS = ('CONSUMER_PHASE_EVIDENCE_P1_COHORT', 'CONSUMER_PHASE_EVIDENCE_P2_COHORT',
                       'CONSUMER_PHASE_EVIDENCE_P3_COHORT')
# The two lines the third cohort adds to `cohort_definition`, directly after the second cohort's branch.
C06_P3_BRANCH = ('    if owner == "consumer-phase-evidence-p3":\n'
                 '        return CONSUMER_PHASE_EVIDENCE_P3_COHORT\n')
C06_P2_BRANCH = '        return CONSUMER_PHASE_EVIDENCE_P2_COHORT\n'
C06_RUNNER_CITATIONS = ('items/650/plan-c06-run.md', 'issues/650#issuecomment-7336058091')
C06_ASSESSMENT_CITATIONS = ('items/650/plan-c06-run.md', 'issues/650#issuecomment-7305212763')


def c06_cohort_regions(data, counts=(2,)):
    """Return the byte ranges of the cohort loops and the cohort literals, or None when they are not as pinned.

    The loops are adjacent top-level `for suffix, identifiers in zip(("a", "b"), (range(a, b), range(b, c)),
    strict=True)` statements with integers a < b < c whose bodies name consumer-phase-evidence-p1, then -p2 and, for
    a runner at the re-cut source, -p3, whose body is the second loop's with its owner renamed; each starts where the
    one before it ends. The literals are the annotated
    CohortDefinition declarations of the same owners, adjacent and in that order (runner_literals checks their four
    keys and ownership). `counts` lists the loop counts the runner may hold: the runner at S4 holds two, the runner
    at the re-cut source three. The third item returned is the integers of the loops and the fourth the dumped
    bodies of the first two loops, which the caller compares.
    """
    text = data.decode('utf-8')
    tree = ast.parse(text)
    offsets = [0]
    for line in data.decode('utf-8').splitlines(keepends=True):
        offsets.append(offsets[-1] + len(line.encode('utf-8')))

    def span(node):
        return offsets[node.lineno - 1], offsets[node.end_lineno]

    def loop_ints(node):
        iterator = node.iter
        if (not isinstance(node, ast.For) or not isinstance(node.target, ast.Tuple)
                or [ast.dump(e) for e in node.target.elts] != [ast.dump(ast.Name('suffix', ast.Store())), ast.dump(ast.Name('identifiers', ast.Store()))]
                or node.orelse or not isinstance(iterator, ast.Call) or ast.dump(iterator.func) != ast.dump(ast.Name('zip', ast.Load()))
                or len(iterator.args) != 2 or [k.arg for k in iterator.keywords] != ['strict']
                or ast.dump(iterator.keywords[0].value) != ast.dump(ast.Constant(True))):
            return None
        labels, ranges = iterator.args
        if ast.literal_eval(labels) != ('a', 'b') or not isinstance(ranges, ast.Tuple) or len(ranges.elts) != 2:
            return None
        numbers = []
        for call in ranges.elts:
            if (not isinstance(call, ast.Call) or ast.dump(call.func) != ast.dump(ast.Name('range', ast.Load()))
                    or call.keywords or len(call.args) != 2
                    or any(not isinstance(a, ast.Constant) or type(a.value) is not int for a in call.args)):
                return None
            numbers.append((call.args[0].value, call.args[1].value))
        (a, b), (b2, c) = numbers
        return (a, b, c) if b == b2 and 0 <= a < b < c else None

    loops = [(index, node) for index, node in enumerate(tree.body)
             if isinstance(node, ast.For) and 'consumer-phase-evidence-p' in ast.get_source_segment(text, node)]
    count = len(loops)
    if count not in counts or any(loops[i + 1][0] != loops[i][0] + 1 for i in range(count - 1)):
        return None
    triples = [loop_ints(node) for _, node in loops]
    if None in triples or any(triples[i + 1][0] != triples[i][2] for i in range(count - 1)):
        return None
    for (_, node), owner in zip(loops, C06_COHORT_OWNERS):
        body = ast.get_source_segment(text, node.body[0]) if len(node.body) == 1 else ''
        if owner + '-{suffix}' not in body or body.count(owner) != 2:
            return None
    names = C06_COHORT_LITERALS[:count]
    literals = [(index, node) for index, node in enumerate(tree.body)
                if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name)
                and node.target.id in C06_COHORT_LITERALS]
    if (len(literals) != count or any(literals[i + 1][0] != literals[i][0] + 1 for i in range(count - 1))
            or [n.target.id for _, n in literals] != list(names)):
        return None
    bodies = [ast.dump(statement) for _, node in loops[:2] for statement in node.body]
    if count == 3:
        # The third loop is the second one's form with its owner renamed, so it cannot change which identities it owns.
        third = [ast.dump(statement) for statement in loops[2][1].body]
        if third != [dump.replace(C06_COHORT_OWNERS[1], C06_COHORT_OWNERS[2]) for dump in bodies[len(loops[0][1].body):]]:
            return None
    return (span(loops[0][1])[0], span(loops[-1][1])[1]), (span(literals[0][1])[0], span(literals[-1][1])[1]), triples, bodies


def c06_runner_transition(prior, measured):
    """True only when `measured` (the runner at the C06 source) differs from `prior` (the runner at S4) in the cohort places.

    Both runners must carry their pinned execution hashes. The cohort loops and the cohort literals are removed from
    each, after the TARGETS and PRIMARY_CUTS tables are masked, and what remains must be byte equal. The runner at
    S4 holds two loops and two literals. The measured runner, the one at the re-cut source, holds three of each and
    the two lines that add the third cohort to `cohort_definition`, which must be exactly those two lines directly
    after the second cohort's branch; they are removed before the comparison.
    """
    try:
        if (C06_RUNNER_EXECUTION_SHA256 is None
                or digest(execution_runner(prior)) != CONSUMER_RUNNER_EXECUTION_SHA256
                or digest(execution_runner(measured)) != C06_RUNNER_EXECUTION_SHA256):
            return False
        masks = {'TARGETS', 'PRIMARY_CUTS'}
        _, original = runner_literals(prior, mask_names=masks)
        _, reduced = runner_literals(measured, mask_names=masks)
        branch = (C06_P2_BRANCH + C06_P3_BRANCH).encode()
        if C06_P3_BRANCH.encode() in original:
            return False
        if reduced.count(branch) != 1 or reduced.count(C06_P3_BRANCH.encode()) != 1:
            return False
        reduced = reduced.replace(branch, C06_P2_BRANCH.encode())
        remaining = []
        for data, counts in ((original, (2,)), (reduced, (3,))):
            regions = c06_cohort_regions(data, counts)
            if regions is None:
                return False
            for start, end in sorted(regions[:2], reverse=True):
                data = data[:start] + data[end:]
            remaining.append((data, regions[3]))
        # What is left outside the removed regions, and the bodies of the first two loops, must be equal.
        return remaining[0] == remaining[1]
    except (ValueError, SyntaxError, UnicodeError, TypeError, KeyError):
        return False


def c04_cohort_masked(data):
    """Mask the two hash values of each of the three ConsumerPhaseEvidence typed cohorts; return the bytes and the values.

    Only the lines `    "source_sha256": "<64 hex>",` and `    "inventory_sha256": "<64 hex>",` inside those three
    declarations are touched; every other byte is kept.
    """
    text = data.decode('utf-8')
    lines = text.splitlines(keepends=True)
    values = []
    for node in ast.parse(text).body:
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id in C06_COHORT_LITERALS:
            for index in range(node.lineno - 1, node.end_lineno):
                match = re.fullmatch(r'(    "(source|inventory)_sha256": ")([0-9a-f]{64})(",\n)', lines[index])
                if match:
                    values.append((node.target.id, match.group(2), match.group(3)))
                    lines[index] = match.group(1) + '0' * 64 + match.group(4)
    return ''.join(lines).encode(), values


def c04_runner_transition(prior, measured, prior_target, measured_target):
    """True only when `measured` (the runner at C04_S) differs from `prior` (the runner at C06_S) in the places decision
    issues/651#issuecomment-7425773824 admits: the TARGETS and PRIMARY_CUTS tables, and the source_sha256 and
    inventory_sha256 values of the three ConsumerPhaseEvidence typed cohorts, which must equal the SHA-256 of the
    target at each source and the pinned inventory digest. Both runners carry their pinned execution hashes.
    """
    try:
        if (C04_RUNNER_EXECUTION_SHA256 is None or C04_COHORT_INVENTORY_SHA256 is None
                or digest(execution_runner(prior)) != C06_RUNNER_EXECUTION_SHA256
                or digest(execution_runner(measured)) != C04_RUNNER_EXECUTION_SHA256):
            return False
        masks = {'TARGETS', 'PRIMARY_CUTS'}
        old, old_values = c04_cohort_masked(runner_literals(prior, mask_names=masks)[1])
        new, new_values = c04_cohort_masked(runner_literals(measured, mask_names=masks)[1])
        expect = lambda source, inventory: [(name, key, value) for name in C06_COHORT_LITERALS
                                           for key, value in (('source', source), ('inventory', inventory))]
        return (old == new and len(old_values) == 6 and len(new_values) == 6
                and [(n, k) for n, k, _ in old_values] == [(n, k) for n, k, _ in expect('', '')]
                and all(v == digest(prior_target) for n, k, v in old_values if k == 'source')
                and new_values == expect(digest(measured_target), C04_COHORT_INVENTORY_SHA256))
    except (ValueError, SyntaxError, UnicodeError, TypeError, KeyError):
        return False


@functools.cache
def historical_c04_runner():
    """Prove the transition from the C06_S runner to the one at C04_S once; return C04_S's reviewed executable bytes."""
    if (C06_S is None or C04_S is None or not c04_runner_transition(
            blob(C06_S, RUNNER), blob(C04_S, RUNNER),
            blob(C06_S, C04_PHASE_EVIDENCE_PATH), blob(C04_S, C04_PHASE_EVIDENCE_PATH))):
        raise ValueError('unreviewed C04 runner transition')
    return runner_literals(blob(C04_S, RUNNER), mask_names={'TARGETS', 'PRIMARY_CUTS'})[1]


def c02_tables_admitted(old, new, phase_evidence_target, judgement_target):
    """True when the TARGETS and PRIMARY_CUTS of the runner at C02_S differ from those at C04_S only as K3 admits.

    Decision issues/806#issuecomment-7481647132 point 1: only the shard counts of Judge/ConsumerPhaseEvidence.cs and
    VerifyRun/Consumer/Judgement/ConsumerJudgement.cs, and cuts added for those two targets after the existing last
    cut of each, each at a line start outside a static field declaration of the target at C02_S. Decision
    issues/806#issuecomment-7488988621 point 1 adds one cut for the judgement target strictly inside the span
    C02_SPLIT_SPAN, under the same line start and static field conditions. Every other entry is unchanged. The two
    targets are the bytes of ConsumerPhaseEvidence.cs and of ConsumerJudgement.cs at C02_S.
    """
    if old['TARGETS'].keys() != new['TARGETS'].keys() or old['PRIMARY_CUTS'].keys() != new['PRIMARY_CUTS'].keys():
        return False
    for table in ('TARGETS', 'PRIMARY_CUTS'):
        if any(old[table][key] != new[table][key] for key in old[table] if key not in C02_RECUT_TARGETS):
            return False
    for key, path in C02_RECUT_TARGETS.items():
        old_entry, new_entry = old['TARGETS'][key], new['TARGETS'][key]
        old_cuts, new_cuts = old['PRIMARY_CUTS'][key], new['PRIMARY_CUTS'][key]
        if (old_entry[0] != path or new_entry[0] != path or type(old_entry[1]) is not int or type(new_entry[1]) is not int
                or not isinstance(old_cuts, tuple) or not isinstance(new_cuts, tuple)
                or len(old_cuts) != old_entry[1] - 1 or len(new_cuts) != new_entry[1] - 1
                or any(type(cut) is not int for cut in new_cuts)
                or any(left >= right for left, right in zip(new_cuts, new_cuts[1:]))
                or not set(old_cuts) <= set(new_cuts)):
            return False
        inner = tuple(cut for cut in new_cuts if cut not in old_cuts and cut < old_cuts[-1])
        split_low, split_high = C02_SPLIT_SPAN
        if key == C02_SPLIT_TARGET:
            if len(inner) > 1 or any(not split_low < cut < split_high for cut in inner):
                return False
        elif inner:
            return False
        added = inner + tuple(cut for cut in new_cuts if cut > old_cuts[-1])
        if not added:
            continue
        target = judgement_target if key == 'consumer-judgement' else phase_evidence_target
        if target is None:
            return False
        text = workflow.target_text(target)
        starts = set(workflow.line_starts(text))
        regions = workflow.static_regions(text)
        if any(cut not in starts or cut >= workflow.utf16_length(text)
               or any(start < cut < end for start, end in regions) for cut in added):
            return False
    return True


def c02_runner_transition(prior, measured, prior_target, measured_target, judgement_target=None):
    """True only when `measured` (the runner at C02_S) differs from `prior` (the runner at C04_S) in the places 3D.7 K3 admits.

    With TARGETS and PRIMARY_CUTS masked as c04_runner_transition masks them, the two runners are byte-equal after the
    six cohort hash values are masked; the values at C04_S are the SHA-256 of ConsumerPhaseEvidence.cs at C04_S and
    C04_COHORT_INVENTORY_SHA256, and those at C02_S the SHA-256 of that file at C02_S and C02_COHORT_INVENTORY_SHA256;
    TARGETS and PRIMARY_CUTS are unchanged except as c02_tables_admitted admits (decision
    issues/806#issuecomment-7481647132 point 1); and the execution hashes equal C04_RUNNER_EXECUTION_SHA256 and
    C02_RUNNER_EXECUTION_SHA256. Any other difference admits no transition.
    """
    try:
        if (C02_RUNNER_EXECUTION_SHA256 is None or C02_COHORT_INVENTORY_SHA256 is None
                or C04_RUNNER_EXECUTION_SHA256 is None or C04_COHORT_INVENTORY_SHA256 is None
                or digest(execution_runner(prior)) != C04_RUNNER_EXECUTION_SHA256
                or digest(execution_runner(measured)) != C02_RUNNER_EXECUTION_SHA256):
            return False
        masks = {'TARGETS', 'PRIMARY_CUTS'}
        old_tables, old_bytes = runner_literals(prior, mask_names=masks)
        new_tables, new_bytes = runner_literals(measured, mask_names=masks)
        old, old_values = c04_cohort_masked(old_bytes)
        new, new_values = c04_cohort_masked(new_bytes)
        expect = lambda source, inventory: [(name, key, value) for name in C06_COHORT_LITERALS
                                           for key, value in (('source', source), ('inventory', inventory))]
        return (old == new and len(old_values) == 6 and len(new_values) == 6
                and c02_tables_admitted(old_tables, new_tables, measured_target, judgement_target)
                and old_values == expect(digest(prior_target), C04_COHORT_INVENTORY_SHA256)
                and new_values == expect(digest(measured_target), C02_COHORT_INVENTORY_SHA256))
    except (ValueError, SyntaxError, UnicodeError, TypeError, KeyError, IndexError):
        return False


@functools.cache
def historical_c02_runner():
    """Prove the transition from the C04_S runner to the one at C02_S once; return C02_S's reviewed executable bytes."""
    if (C04_S is None or C02_S is None or not c02_runner_transition(
            blob(C04_S, RUNNER), blob(C02_S, RUNNER),
            blob(C04_S, C04_PHASE_EVIDENCE_PATH), blob(C02_S, C04_PHASE_EVIDENCE_PATH),
            blob(C02_S, C02_JUDGEMENT_PATH))):
        raise ValueError('unreviewed C02 runner transition')
    return runner_literals(blob(C02_S, RUNNER), mask_names={'TARGETS', 'PRIMARY_CUTS'})[1]


# The cuts that the first three spans of ConsumerPhaseEvidence.cs keep: they are the spans the three typed cohorts own (3D.7 K3.3).
C07_COHORT_SPAN_CUTS = (2081, 2413, 2740)


def c07_tables_admitted(old, new, phase_evidence_target, judgement_target):
    """True when the TARGETS and PRIMARY_CUTS of the runner at C07_S differ from those at C02_S only as 3D.7 K3.3 admits.

    The keys of both tables are unchanged and every entry other than the two targets' is unchanged. For each of the two
    targets (Judge/ConsumerPhaseEvidence.cs and VerifyRun/Consumer/Judgement/ConsumerJudgement.cs) the path is unchanged;
    the count is an int at least the count at C02_S; the cuts are a tuple of ints, strictly increasing, one fewer than the
    count. A cut at C02_S may be absent at C07_S (removed or moved). Every cut at C07_S that is not a cut at C02_S is a
    line start of the target at C07_S, greater than 0 and below its UTF-16 length, and not strictly inside a static field
    region. For ConsumerPhaseEvidence.cs the first three cuts at C07_S are C07_COHORT_SPAN_CUTS. No other bound applies.
    The two targets are the bytes of ConsumerPhaseEvidence.cs and of ConsumerJudgement.cs at C07_S.
    """
    if old['TARGETS'].keys() != new['TARGETS'].keys() or old['PRIMARY_CUTS'].keys() != new['PRIMARY_CUTS'].keys():
        return False
    for table in ('TARGETS', 'PRIMARY_CUTS'):
        if any(old[table][key] != new[table][key] for key in old[table] if key not in C02_RECUT_TARGETS):
            return False
    for key, path in C02_RECUT_TARGETS.items():
        old_entry, new_entry = old['TARGETS'][key], new['TARGETS'][key]
        old_cuts, new_cuts = old['PRIMARY_CUTS'][key], new['PRIMARY_CUTS'][key]
        if (old_entry[0] != path or new_entry[0] != path or type(old_entry[1]) is not int or type(new_entry[1]) is not int
                or new_entry[1] < old_entry[1]
                or not isinstance(old_cuts, tuple) or not isinstance(new_cuts, tuple)
                or len(old_cuts) != old_entry[1] - 1 or len(new_cuts) != new_entry[1] - 1
                or any(type(cut) is not int for cut in new_cuts)
                or any(left >= right for left, right in zip(new_cuts, new_cuts[1:]))):
            return False
        if key == 'consumer-phase-evidence' and new_cuts[:len(C07_COHORT_SPAN_CUTS)] != C07_COHORT_SPAN_CUTS:
            return False
        added = [cut for cut in new_cuts if cut not in old_cuts]
        if not added:
            continue
        target = judgement_target if key == 'consumer-judgement' else phase_evidence_target
        if target is None:
            return False
        text = workflow.target_text(target)
        starts = set(workflow.line_starts(text))
        regions = workflow.static_regions(text)
        length = workflow.utf16_length(text)
        if any(cut not in starts or not 0 < cut < length or any(start < cut < end for start, end in regions) for cut in added):
            return False
    return True


def c07_cohort_masked(data):
    """Mask what 3D.7 K3.2 masks beyond the six cohort hash values; return the bytes and what was masked.

    The masked places are the "bootstrap" value of CONSUMER_PHASE_EVIDENCE_P1_COHORT and CONSUMER_PHASE_EVIDENCE_P2_COHORT,
    the iterable of the module-level for loop that builds the -p1 and the -p2 cohorts (the `zip(...)` call), and the one
    expression of `aggregate` that compares `len(physical)`. Every other byte is kept. The facts are the bootstrap
    values (as literals), the loop iterables (source text) and the expression (source text), each by owner; None means
    the place was not found exactly once, which the caller treats as no transition.
    """
    tree = ast.parse(data.decode('utf-8'))
    spans, facts = [], {'bootstrap': {}, 'loops': {}, 'expression': []}
    for node in tree.body:
        if (isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name)
                and node.target.id in C07_COHORT_LITERAL_OWNERS and isinstance(node.value, ast.Dict)):
            owner = C07_COHORT_LITERAL_OWNERS[node.target.id]
            places = [value for key, value in zip(node.value.keys, node.value.values)
                      if isinstance(key, ast.Constant) and key.value == 'bootstrap']
            if len(places) != 1 or owner in facts['bootstrap']:
                return None
            spans.append(places[0])
            facts['bootstrap'][owner] = ast.literal_eval(places[0])
        if isinstance(node, ast.For):
            owners = {m.group(0) for child in ast.walk(node) if isinstance(child, ast.Constant) and isinstance(child.value, str)
                      for m in [re.match(r'consumer-phase-evidence-p[12](?=-|$)', child.value)] if m}
            if len(owners) == 1:
                owner = owners.pop()
                if owner in facts['loops'] or not isinstance(node.iter, ast.Call):
                    return None
                spans.append(node.iter)
                facts['loops'][owner] = node.iter
        if isinstance(node, ast.FunctionDef) and node.name == 'aggregate':
            for child in ast.walk(node):
                if isinstance(child, ast.Compare) and ast.unparse(child).startswith('len(physical)'):
                    spans.append(child)
                    facts['expression'].append(ast.unparse(child))
    if (set(facts['bootstrap']) != set(C07_COHORT_LITERAL_OWNERS.values()) or set(facts['loops']) != set(C07_COHORT_LITERAL_OWNERS.values())
            or len(facts['expression']) != 1):
        return None
    lines = data.splitlines(keepends=True)
    offsets = [0]
    for line in lines:
        offsets.append(offsets[-1] + len(line))
    edits = sorted(((offsets[n.lineno - 1] + n.col_offset, offsets[n.end_lineno - 1] + n.end_col_offset) for n in spans), reverse=True)
    if any(right > left_start for (_, right), (left_start, _) in zip(edits[1:], edits)):
        return None
    masked = data
    for start, end in edits:
        masked = masked[:start] + b'None' + masked[end:]
    facts['loops'] = {owner: node for owner, node in facts['loops'].items()}
    return masked, facts


def c07_cohort_loop_admitted(owner, loop, bootstrap, identities, target):
    """True when the cohort loop and bootstrap of one group at C07_S meet 3D.7 K3.4 and K3.5.

    The loop is exactly `zip(("a", "b", "c"), (range(a, b), range(b, c), range(c, d)), strict=True)` with integers
    a < b < c < d, a and d the outer bounds C07_COHORT_RANGES names and (b, c) the pin C07_COHORT_PINS names. The
    bootstrap has exactly the keys str(a), str(b) and str(c), in that order, each valued ((s, e), ()), where s and e are
    the UTF-16 offsets in `target` (ConsumerPhaseEvidence.cs at C07_S) of the start and the end of the location that the
    `identities` of the same literal give that key.
    """
    keys = c07_cohort_keys(owner)
    if keys is None or not isinstance(loop, ast.Call):
        return False
    try:
        expected = ast.parse(f'zip(("a", "b", "c"), (range({keys[0]}, {keys[1]}), range({keys[1]}, {keys[2]}), '
                             f'range({keys[2]}, {C07_COHORT_RANGES[owner][1]})), strict=True)', mode='eval').body
        if ast.dump(loop) != ast.dump(expected) or list(bootstrap) != list(keys):
            return False
        text = workflow.target_text(target)
        starts = workflow.line_starts(text)
        length = workflow.utf16_length(text)
        offset = lambda point: starts[point['line'] - 1] + point['column'] - 1
        for key in keys:
            location = identities[key]['location']
            start, end = offset(location['start']), offset(location['end'])
            if not 0 <= start < end <= length or bootstrap[key] != ((start, end), ()):
                return False
    except (ValueError, TypeError, KeyError, IndexError, SyntaxError):
        return False
    return True


def c07_runner_transition(prior, measured, prior_target, measured_target, judgement_target=None):
    """True only when `measured` (the runner at C07_S) differs from `prior` (the runner at C02_S) in the places 3D.7 K3 admits.

    K3.1: the execution hashes equal C02_RUNNER_EXECUTION_SHA256 and C07_RUNNER_EXECUTION_SHA256. K3.2: with TARGETS and
    PRIMARY_CUTS masked, the six cohort hash values masked (the values at C02_S are the SHA-256 of ConsumerPhaseEvidence.cs
    at C02_S and C02_COHORT_INVENTORY_SHA256, those at C07_S the SHA-256 of that file at C07_S and
    C07_COHORT_INVENTORY_SHA256), and what c07_cohort_masked masks, the two runners are byte-equal; the masked aggregate
    expression is `len(physical) == 2` at C02_S and `len(physical) in (2, 3)` at C07_S. K3.3: c07_tables_admitted.
    K3.4 and K3.5: c07_cohort_loop_admitted for both groups. K3.6: the three-key bootstrap is parsed only through the
    C07 ownership table (runner_literals with `c07`). Any other difference admits no transition.
    """
    try:
        if (C07_RUNNER_EXECUTION_SHA256 is None or C07_COHORT_INVENTORY_SHA256 is None
                or C02_RUNNER_EXECUTION_SHA256 is None or C02_COHORT_INVENTORY_SHA256 is None
                or digest(execution_runner(prior)) != C02_RUNNER_EXECUTION_SHA256
                or digest(execution_runner(measured)) != C07_RUNNER_EXECUTION_SHA256):
            return False
        masks = {'TARGETS', 'PRIMARY_CUTS'}
        old_tables, old_bytes = runner_literals(prior, mask_names=masks)
        new_tables, new_bytes = runner_literals(measured, mask_names=masks, c07=True)
        old, old_values = c04_cohort_masked(old_bytes)
        new, new_values = c04_cohort_masked(new_bytes)
        old_masked, new_masked = c07_cohort_masked(old), c07_cohort_masked(new)
        if old_masked is None or new_masked is None:
            return False
        (old, old_facts), (new, new_facts) = old_masked, new_masked
        expect = lambda source, inventory: [(name, key, value) for name in C06_COHORT_LITERALS
                                           for key, value in (('source', source), ('inventory', inventory))]
        return (old == new and len(old_values) == 6 and len(new_values) == 6
                and old_facts['expression'] == [C07_AGGREGATE_EXPRESSIONS[0]]
                and new_facts['expression'] == [C07_AGGREGATE_EXPRESSIONS[1]]
                and all(c07_cohort_loop_admitted(owner, new_facts['loops'][owner], new_facts['bootstrap'][owner],
                                                 new_tables[literal]['identities'], measured_target)
                        for literal, owner in C07_COHORT_LITERAL_OWNERS.items())
                and c07_tables_admitted(old_tables, new_tables, measured_target, judgement_target)
                and old_values == expect(digest(prior_target), C02_COHORT_INVENTORY_SHA256)
                and new_values == expect(digest(measured_target), C07_COHORT_INVENTORY_SHA256))
    except (ValueError, SyntaxError, UnicodeError, TypeError, KeyError, IndexError):
        return False


@functools.cache
def historical_c07_runner():
    """Prove the transition from the C02_S runner to the one at C07_S once; return C07_S's reviewed executable bytes."""
    if (C02_S is None or C07_S is None or not c07_runner_transition(
            blob(C02_S, RUNNER), blob(C07_S, RUNNER),
            blob(C02_S, C04_PHASE_EVIDENCE_PATH), blob(C07_S, C04_PHASE_EVIDENCE_PATH),
            blob(C07_S, C02_JUDGEMENT_PATH))):
        raise ValueError('unreviewed C07 runner transition')
    return runner_literals(blob(C07_S, RUNNER), mask_names={'TARGETS', 'PRIMARY_CUTS'}, c07=True)[1]


def c14_tables_admitted(old, new, phase_evidence_target, judgement_target, c14_target):
    """True when the TARGETS and PRIMARY_CUTS of the runner at C14_S differ from those at C07_S only as 3D.7 K3.3 admits.

    Both tables gain exactly one key, C14_TARGET_KEY, after every key they have at C07_S. The two consumer targets of
    c07_tables_admitted keep its rules against their entries at C07_S, and every other entry is unchanged. The new key
    names C14_TARGET_PATH with an int count of at least 2, and cuts that are a tuple of ints, strictly increasing, one fewer
    than the count; each cut is a line start of that target at C14_S (`c14_target`), greater than 0 and below its UTF-16 length,
    and not strictly inside a static field region.
    """
    if (list(new['TARGETS']) != [*old['TARGETS'], C14_TARGET_KEY]
            or list(new['PRIMARY_CUTS']) != [*old['PRIMARY_CUTS'], C14_TARGET_KEY]):
        return False
    previous = {table: {key: value for key, value in new[table].items() if key != C14_TARGET_KEY} for table in ('TARGETS', 'PRIMARY_CUTS')}
    if not c07_tables_admitted(old, previous, phase_evidence_target, judgement_target):
        return False
    entry, cuts = new['TARGETS'][C14_TARGET_KEY], new['PRIMARY_CUTS'][C14_TARGET_KEY]
    if (entry[0] != C14_TARGET_PATH or type(entry[1]) is not int or entry[1] < 2 or not isinstance(cuts, tuple)
            or len(cuts) != entry[1] - 1 or any(type(cut) is not int for cut in cuts)
            or any(left >= right for left, right in zip(cuts, cuts[1:]))):
        return False
    if c14_target is None:
        return False
    text = workflow.target_text(c14_target)
    starts = set(workflow.line_starts(text))
    regions = workflow.static_regions(text)
    length = workflow.utf16_length(text)
    return all(cut in starts and 0 < cut < length and not any(start < cut < end for start, end in regions) for cut in cuts)


def c14_runner_transition(prior, measured, prior_target, measured_target, judgement_target=None, c14_target=None):
    """True only when `measured` (the runner at C14_S) differs from `prior` (the runner at C07_S) in the places 3D.7 K3 admits.

    K3.1: the execution hashes equal C07_RUNNER_EXECUTION_SHA256 and C14_RUNNER_EXECUTION_SHA256. K3.2: with TARGETS and
    PRIMARY_CUTS masked and the six cohort hash values masked (the values at C07_S are the SHA-256 of ConsumerPhaseEvidence.cs
    at C07_S and C07_COHORT_INVENTORY_SHA256, those at C14_S the SHA-256 of that file at C14_S and C14_COHORT_INVENTORY_SHA256),
    the two runners are byte-equal, so the cohort loops, the bootstrap spans and the aggregate expression are those at C07_S.
    K3.3: c14_tables_admitted. Both runners are parsed with the C07 ownership table (the three-key bootstrap).
    """
    try:
        if (C14_RUNNER_EXECUTION_SHA256 is None or C14_COHORT_INVENTORY_SHA256 is None
                or C07_RUNNER_EXECUTION_SHA256 is None or C07_COHORT_INVENTORY_SHA256 is None
                or digest(execution_runner(prior)) != C07_RUNNER_EXECUTION_SHA256
                or digest(execution_runner(measured)) != C14_RUNNER_EXECUTION_SHA256):
            return False
        masks = {'TARGETS', 'PRIMARY_CUTS'}
        old_tables, old_bytes = runner_literals(prior, mask_names=masks, c07=True)
        new_tables, new_bytes = runner_literals(measured, mask_names=masks, c07=True)
        old, old_values = c04_cohort_masked(old_bytes)
        new, new_values = c04_cohort_masked(new_bytes)
        expect = lambda source, inventory: [(name, key, value) for name in C06_COHORT_LITERALS
                                           for key, value in (('source', source), ('inventory', inventory))]
        return (old == new and len(old_values) == 6 and len(new_values) == 6
                and c14_tables_admitted(old_tables, new_tables, measured_target, judgement_target, c14_target)
                and old_values == expect(digest(prior_target), C07_COHORT_INVENTORY_SHA256)
                and new_values == expect(digest(measured_target), C14_COHORT_INVENTORY_SHA256))
    except (ValueError, SyntaxError, UnicodeError, TypeError, KeyError, IndexError):
        return False


def c14_runner_pinned(data):
    """True when C14_RUNNER_EXECUTION_SHA256 is set and `data` is the runner it names (the runner at C14_S)."""
    if C14_RUNNER_EXECUTION_SHA256 is None:
        return False
    try:
        return digest(execution_runner(data)) == C14_RUNNER_EXECUTION_SHA256
    except (ValueError, SyntaxError, UnicodeError):
        return False


def c14_runner_admitted():
    """True when the runner at C14_S is the one reviewed transition from the runner at C07_S (3D.7 K3)."""
    return (C14_S is not None and C07_S is not None and c14_runner_transition(
        blob(C07_S, RUNNER), blob(C14_S, RUNNER),
        blob(C07_S, C04_PHASE_EVIDENCE_PATH), blob(C14_S, C04_PHASE_EVIDENCE_PATH),
        blob(C14_S, C02_JUDGEMENT_PATH), blob(C14_S, C14_JUDGEMENT_PATH)))


@functools.cache
def historical_c14_runner():
    """Prove the transition from the C07_S runner to the one at C14_S once; return C14_S's reviewed executable bytes."""
    if not c14_runner_admitted():
        raise ValueError('unreviewed C14 runner transition')
    return runner_literals(blob(C14_S, RUNNER), mask_names={'TARGETS', 'PRIMARY_CUTS'}, c07=True)[1]


@functools.cache
def historical_consumer_runner():
    """Prove the immutable measured lineage once; return its reviewed executable bytes."""
    prior, keys = CONSUMER_BRIDGE
    masks = {'TARGETS', 'PRIMARY_CUTS'}
    original = blob(prior, RUNNER)
    if not consumer_runner_transition(original, blob(CONSUMER_S2, RUNNER)):
        raise ValueError('unreviewed consumer runner transition')
    old, _ = runner_literals(original, mask_names=masks)
    previous = prior
    approved = None
    for ref in (CONSUMER_S2, CONSUMER_S3, CONSUMER_S4):
        git('merge-base', '--is-ancestor', previous, ref)
        tables, executable = runner_literals(blob(ref, RUNNER), mask_names=masks)
        if (list(tables['TARGETS'].items())[:len(old['TARGETS'])] != list(old['TARGETS'].items())
                or list(tables['TARGETS'])[len(old['TARGETS']):] != list(keys)
                or {k: v for k, v in tables['PRIMARY_CUTS'].items() if k not in keys} != old['PRIMARY_CUTS']
                or (approved is not None and executable != approved)):
            raise ValueError('changed historical consumer layout')
        previous, approved = ref, executable
    return approved


@functools.cache
def historical_c06_runner():
    """Prove the transition from the S4 runner to the one at S once; return S's reviewed executable bytes."""
    if C06_S is None or not c06_runner_transition(blob(CONSUMER_S4, RUNNER), blob(C06_S, RUNNER)):
        raise ValueError('unreviewed C06 runner transition')
    return runner_literals(blob(C06_S, RUNNER), mask_names={'TARGETS', 'PRIMARY_CUTS'})[1]


def additive_bridge(head, entry):
    """Check ancestry, prior qualification, table order, configuration, placement and execution bytes."""
    prior, keys = entry
    # Under the C14 rule the consumer bridge also covers the target that c14-verifier adds (plan c14-run 3D.7 K3.3).
    c14 = entry == CONSUMER_BRIDGE and c14_descends(head)
    if c14:
        keys = (*keys, C14_TARGET_KEY)
    paths = tuple(workflow.TARGETS[key][0] for key in keys)
    citations = ADDITIVE_BASIS_CITATIONS.get(entry[1], ())
    proof = None
    config_matches = False
    consumer_runner_matches = False
    try:
        git('merge-base', '--is-ancestor', prior, head)
        proof = prior_qualification(prior)
        if proof is not None:
            old = proof.runner
            head_runner = blob(head, RUNNER)
            new, head_bytes = runner_literals(head_runner, mask_names={'TARGETS', 'PRIMARY_CUTS'}, c07=c07_runner_pinned(head_runner) or c14_runner_pinned(head_runner))
            if entry == CONSUMER_BRIDGE:
                git('merge-base', '--is-ancestor', CONSUMER_S4, head)
                consumer_runner_matches = head_bytes == (
                    historical_c14_runner() if c14 else
                    historical_c07_runner() if c07_descends(head) else
                    historical_c02_runner() if c02_descends(head) else
                    historical_c04_runner() if c04_runner_head(head) else
                    historical_c06_runner() if c06_descends(head) else historical_consumer_runner())
                runner_matches = consumer_runner_matches
            else:
                _, prior_bytes = runner_literals(blob(prior, RUNNER), mask_names={'TARGETS', 'PRIMARY_CUTS'})
                runner_matches = head_bytes == prior_bytes
            old_config = strict_json(blob(prior, CONFIG_PATH))
            old_config['stryker-config']['mutate'].extend(paths)
            config_matches = canonical(strict_json(blob(head, CONFIG_PATH))) == canonical(old_config)
            old_limits = campaign_limits_at(prior)
            added = [(name, path) for name, path in workflow.SHARDS.items() if path in paths]
            old_companion, companion = (blob(ref, COMPANION_WORKFLOW) for ref in (prior, head))
            if c14:
                # Plan c14-run 3D.7 K9: the first companion keeps only the added shards whose names it already holds at
                # C07_S; the second companion holds the rest, so the first companion's limit stays at its C07_S value.
                first_names = workflow_matrix(blob(C07_S, COMPANION_WORKFLOW)).keys()
                kept = [(name, path) for name, path in added if name in first_names]
                moved = [(name, path) for name, path in added if name not in first_names]
                matrices_match = (
                    list(workflow_matrix(companion).items()) == [*workflow_matrix(old_companion).items(), *kept]
                    and list(workflow_matrix(blob(head, COMPANION2_WORKFLOW)).items()) == moved
                    and c14_measurement_layout(head) is not None)
                limits_match = CAMPAIGN_LIMITS == {WORKFLOW: old_limits[WORKFLOW],
                                                   COMPANION_WORKFLOW: old_limits[COMPANION_WORKFLOW] + len(kept)}
            else:
                matrices_match = list(workflow_matrix(companion).items()) == [*workflow_matrix(old_companion).items(), *added]
                limits_match = CAMPAIGN_LIMITS == {WORKFLOW: old_limits[WORKFLOW],
                                                   COMPANION_WORKFLOW: old_limits[COMPANION_WORKFLOW] + len(added)}
            layout_matches = (
                list(new['TARGETS']) == [*old.TARGETS, *keys]
                and all(new['TARGETS'][k] == value for k, value in old.TARGETS.items())
                and {k: v for k, v in new['PRIMARY_CUTS'].items() if k not in keys} == old.PRIMARY_CUTS
                and config_matches
                and raw_unchanged(WORKFLOW, prior, head)
                and matrices_match
                and limits_match
                and runner_matches
                and raw_unchanged(CAMPAIGN_VALIDATOR, prior, head)
                and outside_matrix(companion) == outside_matrix(old_companion))
            return AdditiveBridge(paths, citations, proof, config_matches, layout_matches, consumer_runner_matches,
                                  entry == CONSUMER_BRIDGE and c06_descends(head),
                                  entry == CONSUMER_BRIDGE and c04_runner_head(head),
                                  entry == CONSUMER_BRIDGE and c02_descends(head),
                                  entry == CONSUMER_BRIDGE and c07_descends(head), c14)
    except BRIDGE_ERRORS:
        pass
    return AdditiveBridge(paths, citations, proof, config_matches, False, consumer_runner_matches,
                          entry == CONSUMER_BRIDGE and c06_descends(head),
                          entry == CONSUMER_BRIDGE and c04_runner_head(head),
                          entry == CONSUMER_BRIDGE and c02_descends(head),
                          entry == CONSUMER_BRIDGE and c07_descends(head), c14)


@functools.cache
def consumer_preparation_renewals():
    """The two shared-input renewals carried into the consumer sizing source under R12."""
    prepared = strict_json(blob(CONSUMER_S4, HISTORICAL_QUALIFICATION_PATH))
    paths = ('src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs',
             'src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs')
    return {binding: {p: context['assessments']['shared_inputs'][p] for p in paths}
            for binding, context in prepared['timing_inputs'].items()}


def renewable_basis_citation_sets(bridge_citations, c06):
    if not bridge_citations:
        return ()
    base = tuple(bridge_citations)
    return (base, C06_ASSESSMENT_CITATIONS) if c06 else (base,)


def consumer_runner_citations(c06, c04, c02=False, c07=False, c14=False):
    citations = ('items/598/plan-consumer-c5-targets.md', 'issues/598#issuecomment-7263711022')
    if c06 or c04:
        citations = (*citations, *C06_RUNNER_CITATIONS)
    if c04:
        citations = (*citations, *C04_RUNNER_CITATIONS)
    if c02:
        citations = (*citations, *C02_RUNNER_CITATIONS)
    if c07:
        citations = (*citations, *C07_RUNNER_CITATIONS)
    if c14:
        citations = (*citations, *C14_RUNNER_CITATIONS)
    return tuple(dict.fromkeys(citations))


def renewal_citations(head):
    """Report the renewal basis citation sets required by the active additive bridge at head."""
    resolved = git('rev-parse', '--verify', head + '^{commit}').decode().strip()
    entry = active_additive_bridge(resolved)
    if entry is None:
        return {
            'active_bridge': None,
            'bridge_target_and_config_citations': [],
            'c04': False,
            'c06': False,
            'head': resolved,
            'renewable_shared_input_citation_sets': [],
            'runner_citations': [],
        }
    prior, keys = entry
    is_consumer = entry == CONSUMER_BRIDGE
    c06 = is_consumer and c06_descends(resolved)
    c04 = is_consumer and c04_runner_head(resolved)
    c02 = is_consumer and c02_descends(resolved)
    c07 = is_consumer and c07_descends(resolved)
    c14 = is_consumer and c14_descends(resolved)
    bridge_citations = ADDITIVE_BASIS_CITATIONS.get(keys, ())
    return {
        'active_bridge': {'keys': list(keys), 'prior': prior},
        'bridge_target_and_config_citations': list(bridge_citations),
        'c04': c04,
        'c06': c06,
        'head': resolved,
        'renewable_shared_input_citation_sets': [
            list(citations) for citations in renewable_basis_citation_sets(bridge_citations, c06)
        ],
        'runner_citations': list(consumer_runner_citations(c06, c04, c02, c07, c14)) if is_consumer else [],
    }


def additive_assessment_errors(bridge, context, previous, shared, targets, binding):
    if ({k: v for k, v in context.items() if k != 'assessments'}
            != {k: v for k, v in previous.items() if k != 'assessments'}):
        return {'unaccounted_inputs'}
    old_shared = bridge.prior.ledger['shared_inputs']
    moved = {'src/Parchwell.Verifier/' + path for path in bridge.paths}
    prepared = consumer_preparation_renewals()[binding] if bridge.consumer_runner_matches else {}
    for kind, current in (('shared_inputs', shared), ('target_sources', targets)):
        assessments = context['assessments'][kind]
        old = previous['assessments'][kind]
        required = moved | {CONFIG_PATH} if kind == 'shared_inputs' else set(bridge.paths)
        for path in assessments.keys() | old.keys() | required:
            item = assessments.get(path)
            if kind == 'shared_inputs' and path == RUNNER and bridge.consumer_runner_matches:
                pin = CONSUMER_RUNNER_EXECUTION_SHA256
                if bridge.c06:
                    # The pin is the C06 runner's, and the basis cites the plan and the decision that authorize that runner.
                    pin = C06_RUNNER_EXECUTION_SHA256
                if bridge.c04:
                    # Under the C04 transition the pin is the runner at C04_S, and the basis also cites its plan and decision.
                    pin = C04_RUNNER_EXECUTION_SHA256
                if bridge.c02:
                    # Under the C02 transition the pin is the runner at C02_S, and the basis also cites this plan and its decision.
                    pin = C02_RUNNER_EXECUTION_SHA256
                if bridge.c07:
                    # Under the C07 transition the pin is the runner at C07_S, and the basis also cites this plan and its decision.
                    pin = C07_RUNNER_EXECUTION_SHA256
                if bridge.c14:
                    # Under the C14 transition the pin is the runner at C14_S, and the basis also cites its plan and decision.
                    pin = C14_RUNNER_EXECUTION_SHA256
                citations = consumer_runner_citations(bridge.c06, bridge.c04, bridge.c02, bridge.c07, bridge.c14)
                if (item is None or item['current_sha256'] != pin or current.get(path) != pin
                        or not all(any(c in line for line in item['basis']) for c in citations)):
                    return {'unaccounted_inputs'}
            elif kind == 'shared_inputs' and path in moved and path not in context[kind]:
                if item is not None:
                    return {'unaccounted_inputs'}
            elif bridge.c14 and kind == 'shared_inputs' and path == COMPANION2_WORKFLOW and path not in old_shared and path not in old:
                # Plan c14-run 3D.7 K10: the second companion's appearance is admitted with the value input_maps computes at
                # C14_S and an assessment that cites the C14 runner plan and decision; any other state keeps the default error.
                value = c14_companion2_pin()
                if (value is None or current.get(path) != value or item is None or item['current_sha256'] != value
                        or not all(any(c in line for line in item['basis']) for c in C14_RUNNER_CITATIONS)):
                    return {'unaccounted_inputs'}
            elif ((kind == 'shared_inputs' and (path in moved or path == CONFIG_PATH))
                  or (kind == 'target_sources' and path in bridge.paths)):
                if (item is None or not bridge.citations or not all(
                        any(citation in line for line in item['basis']) for citation in bridge.citations)
                        or (path == CONFIG_PATH and not bridge.config_matches)):
                    return {'unaccounted_inputs'}
            elif (kind == 'shared_inputs' and path not in NON_RENEWABLE
                  and (current.get(path) != old_shared.get(path) or path in prepared)):
                if current.get(path) == context[kind].get(path):
                    if item is not None:
                        return {'unaccounted_inputs'}
                    continue
                earlier = prepared.get(path, old.get(path, {})).get('basis', [])
                citation_sets = renewable_basis_citation_sets(bridge.citations, bridge.c06)
                if (item is None or item['basis'][:len(earlier)] != earlier
                        or len(item['basis']) <= len(earlier) or not citation_sets
                        or not (all(any(c in line for line in item['basis']) for c in citation_sets[0])
                                # A head that descends from C06_S may cite the C06 plan and decision in the lines it
                                # appends instead: a path that C06 changes first has no #598 line to carry forward.
                                or any(all(any(c in line for line in item['basis'][len(earlier):]) for c in citations)
                                       for citations in citation_sets[1:]))):
                    return {'unaccounted_inputs'}
            elif item != old.get(path) or (kind == 'shared_inputs' and current.get(path) != old_shared.get(path)):
                return {'unaccounted_inputs'}
    return set()


def retained_additive_errors(bridge, config, shared, targets, path, shard, item):
    reasons = set()
    if bridge.prior is None or config['schema_version'] != 2:
        return {'missing_measurement'}
    prior = bridge.prior
    record = config['targets'][path]
    old = prior.ledger['targets'].get(path)
    if (old is None or record['source_sha256'] != old['source_sha256']
            or canonical(record['evidence']) != canonical(old['evidence'])
            or canonical(item) != canonical(old['shards'].get(shard))
            or canonical(config['timing_evidence'].get(shard)) != canonical(prior.ledger['timing_evidence'].get(shard))):
        return {'missing_measurement'}
    if (workflow.SHARDS.get(shard) != path or
            consumer_physical_descriptor(workflow, shard, prior.sources[path]) != prior.descriptors.get(shard)):
        reasons.add('missing_measurement')
    binding = item['timing_inputs_sha256']
    context = config['timing_inputs'].get(binding)
    if context is None:
        return reasons | {'missing_measurement'}
    previous = prior.ledger['timing_inputs'][binding]
    return reasons | provenance_errors(context, shared, targets, path, additive=(bridge, previous, binding))


def matrix_limit(shared, paired):
    """The most shard names a layout may hold: the sum of the paired workflows' limits, or 256 for a single run."""
    if not paired:
        return 256
    return sum(CAMPAIGN_LIMITS.values()) + (COMPANION2_LIMIT if COMPANION2_WORKFLOW in shared else 0)


def validate(config, shared, targets, source, matrix, head=None):
    reasons = set()
    pertest = is_pertest_single_workflow(head)
    entry = None if pertest else active_additive_bridge(head)
    bridge = additive_bridge(head, entry) if entry else None
    consumer_layout = None
    consumer_bridge = entry == CONSUMER_BRIDGE
    c06 = consumer_bridge and c06_descends(head)
    c04 = consumer_bridge and c04_descends(head)
    c02 = consumer_bridge and c02_descends(head)
    c07 = consumer_bridge and c07_descends(head)
    c14 = consumer_bridge and c14_descends(head)
    if consumer_bridge:
        # A head that descends from C06_S is linked through the two maps of c06_measurement_layout, one that also
        # descends from C04_S through those of c04_measurement_layout, and one that also descends from C02_S through
        # those of c02_measurement_layout, and one that also descends from C07_S through those of c07_measurement_layout;
        # any other head as before.
        consumer_layout = (c14_measurement_layout(head) if c14 else c07_measurement_layout(head) if c07
                           else c02_measurement_layout(head) if c02
                           else c04_measurement_layout(head) if c04
                           else c06_measurement_layout(head) if c06 else consumer_measurement_layout(head))
        if consumer_layout is None or not consumer_receipt_inventory(config, bridge.paths, c06, c04, c02, c07, c14):
            reasons.add('missing_measurement')
    if bridge is not None and not bridge.layout_matches:
        reasons.add('missing_measurement')
    if bridge is not None and bridge.prior is not None:
        prior = bridge.prior.ledger
        if (not prior['timing_evidence'].keys() <= config.get('timing_evidence', {}).keys()
                or any(record['shards'].keys() != config['targets'].get(path, {}).get('shards', {}).keys()
                       for path, record in prior['targets'].items())):
            reasons.add('missing_measurement')
    if set(config['targets']) != set(targets):
        reasons.add('missing_qualification')
    if config['shared_inputs'] != shared:
        reasons.add('stale_inputs')
    paired = COMPANION_WORKFLOW in shared and head is not None
    companion_forbidden = False
    if paired or (head is not None and COMPANION2_WORKFLOW in shared):
        try:
            cov = strict_json(blob(head, CONFIG_PATH)).get('stryker-config', {}).get('coverage-analysis')
        except (ValueError, KeyError, TypeError, subprocess.CalledProcessError):
            cov = None
        if config['budget_seconds'] == 4500 or cov == 'perTest':
            companion_forbidden = True
            reasons.add('layout_mismatch')
    limit = matrix_limit(shared, paired)
    if len(matrix) > limit or len(workflow.SHARDS) > limit:
        reasons.add('matrix_over_capacity')
    if paired and not companion_forbidden and matrix != workflow_layout(head, paired=True):
        reasons.add('layout_mismatch')
    if matrix != workflow.SHARDS:
        reasons.add('layout_mismatch')
    target_sources = {p: v['source_sha256'] for p, v in config['targets'].items()}
    measured = config['shared_inputs'].copy()
    for path, renewal in config.get('renewals', {}).items():
        old, current = renewal['measured_sha256'], renewal['current_sha256']
        if (path in NON_RENEWABLE or path in {'src/Parchwell.Verifier/' + p for p in config['targets']}
                or old == current or current != config['shared_inputs'].get(path)):
            reasons.add('invalid_renewal')
        if old is None:
            measured.pop(path, None)
        else:
            measured[path] = old
    timing_hash = digest(canonical({'shared_inputs': measured, 'target_sources': target_sources}))
    all_shards = {}
    used_contexts = set()
    baseline = historical_qualification() if config['schema_version'] == 2 and not pertest and any(
        p['kind'] == 'historical' for p in config['timing_evidence'].values()) else {}
    margin_changes = set() if pertest else timing_margin_changes(head)
    margin_prior = None
    if margin_changes:
        margin_prior = strict_json(blob(TIMING_MARGIN_PRIOR, HISTORICAL_QUALIFICATION_PATH))
        margin_errors = measured_cut_ledger_errors(
            config, margin_prior, shared, margin_changes, TIMING_MARGIN_RECEIPTS_SHA256)
        if margin_errors:
            return reasons | margin_errors

    # A second repair authenticates the earlier bridge at its immutable ledger and head.
    observed_head = TIMING_MARGIN_PRIOR if margin_prior is not None else head
    observed_changes = set() if pertest else observed_tail_changes(observed_head)
    observed_prior = strict_json(blob(OBSERVED_TAIL_PRIOR, HISTORICAL_QUALIFICATION_PATH)) if observed_changes else None
    if observed_prior is not None:
        observed_ledger = margin_prior if margin_prior is not None else config
        observed_shared = margin_prior['shared_inputs'] if margin_prior is not None else shared
        observed_errors = measured_cut_ledger_errors(
            observed_ledger, observed_prior, observed_shared,
            observed_changes, OBSERVED_TAIL_RECEIPTS_SHA256)
        if observed_errors:
            return reasons | observed_errors
    recovery_head = OBSERVED_TAIL_PRIOR if observed_changes else observed_head
    recovery_changes = set() if pertest else paired_recovery_changes(recovery_head)
    tail_changes = set() if pertest else (paired_tail_changes(PAIRED_TAIL_SOURCE) if recovery_changes else paired_tail_changes(recovery_head))
    if tail_changes and config['schema_version'] != 2:
        reasons.add('missing_measurement')
    tail_prior = strict_json(blob(PAIRED_TAIL_PRIOR, HISTORICAL_QUALIFICATION_PATH)) if tail_changes else None
    shard_fields = {'selection_sha256', 'timing_inputs_sha256', 'main_mutants', 'main_work_seconds',
                    'parallelism', 'setup_seconds', 'isolated_seconds', 'estimated_seconds', 'basis'}
    for path, record in config['targets'].items():
        if path not in targets:
            continue
        if record['source_sha256'] != targets[path]:
            reasons.add('stale_inputs')
        provisional = record.get('geometry_status') == PROVISIONAL_STATUS
        if provisional:
            if not native_geometry_valid(path, record, source[path]):
                reasons.add('missing_measurement')
            if config['schema_version'] == 1 and timing_hash != PROVISIONAL_TIMING_INPUTS_HASH:
                reasons.add('stale_inputs')
            source_hash, artifact, evidence_hash = PROVISIONAL_TARGETS[path]
            if record['source_sha256'] != source_hash:
                reasons.add('stale_inputs')
            generated = {name: digest(canonical(workflow.shard_config(name, source[path])))
                         for name, target in workflow.SHARDS.items() if target == path}
            if path == CODEC_TARGET and {shard: owners for shard, owners in workflow.COHORTS.items()
                                         if workflow.SHARDS.get(shard) == CODEC_TARGET} != CODEC_COHORTS:
                reasons.add('layout_mismatch')
            if digest(canonical(generated)) != PROVISIONAL_LAYOUT_HASHES[path]:
                reasons.add('layout_mismatch')
            if not any(e['kind'] == 'partial_timing' and e['sha256'] == evidence_hash
                       and e['source_commit'] == 'e7b303f3d2bb7c6d54e7be804cc5bf8bf83aa2a5'
                       and artifact in e['locator'] for e in record['evidence']):
                reasons.add('missing_measurement')
        if not record['evidence']:
            reasons.add('missing_measurement')
        elif (config['schema_version'] == 2 and not evidence_matches_target(path, record)
              and not pertest_static_codec_evidence_matches(path, record, pertest)):
            reasons.add('missing_measurement')
        for evidence in record['evidence']:
            if evidence['kind'] == 'local_probe' and not all(
                    re.search(r'\b' + field + r'=\S+', evidence['note'])
                    for field in ('hardware', 'calibration')):
                reasons.add('missing_measurement')
        for shard, item in record['shards'].items():
            fresh_margin = shard in margin_changes
            measurement_ref = (TIMING_MARGIN_SOURCE if fresh_margin else
                               OBSERVED_TAIL_SOURCE if shard in observed_changes else None)
            retained_observed = observed_prior is not None and measurement_ref is None
            retained_tail = tail_prior is not None and shard not in tail_changes and measurement_ref is None
            if fresh_margin:
                proof_head, proof_prior = head, None
            elif retained_observed:
                proof_head, proof_prior = recovery_head, observed_prior
            else:
                proof_head, proof_prior = observed_head, margin_prior
            if retained_tail:
                proof_head = PAIRED_TAIL_PRIOR
            proof_record = proof_prior['targets'][path] if proof_prior is not None else record
            fresh_timing = False
            if shard in all_shards:
                reasons.add('layout_mismatch')
            all_shards[shard] = path
            if not isinstance(item, dict) or set(item) != shard_fields:
                reasons.add('invalid_estimate')
                continue
            binding = item['timing_inputs_sha256']
            retained = bridge is not None and path not in bridge.paths
            if retained:
                if binding in config.get('timing_inputs', {}):
                    used_contexts.add(binding)
                reasons.update(retained_additive_errors(bridge, config, shared, targets, path, shard, item))
            elif config['schema_version'] == 1:
                if binding != timing_hash:
                    reasons.add('stale_inputs')
            else:
                context = config['timing_inputs'].get(binding)
                if context is None:
                    reasons.add('missing_measurement')
                else:
                    used_contexts.add(binding)
                    timing = config['timing_evidence'].get(shard, {})
                    proof_context = proof_prior['timing_inputs'][binding] if proof_prior is not None else context
                    if retained_tail:
                        prior_record = tail_prior['targets'][path]
                        prior_evidence = prior_record['evidence']
                        prior_context = tail_prior['timing_inputs'].get(binding, {})
                        if (item != prior_record['shards'].get(shard)
                                or timing != tail_prior['timing_evidence'].get(shard)
                                or not retains_measurement_context(context, prior_context, shared)
                                or record['evidence'][:len(prior_evidence)] != prior_evidence):
                            reasons.add('missing_measurement')
                    reasons.update(provenance_errors(context, shared, targets, path, shard, proof_head, proof_context))
                    if consumer_bridge and shard in (c14_receipts() if c14 else c07_receipts() if c07 else c02_receipts() if c02
                                                     else c04_receipts() if c04
                                                     else c06_receipts() if c06 else CONSUMER_RECEIPTS):
                        if not committed_context_matches(context):
                            reasons.add('stale_inputs')
                        if not consumer_timing_linked(consumer_layout if not c06 else None, context, shard, path, proof_record,
                                                      item, timing, baseline, consumer_layout if c06 and not c04 else None,
                                                      consumer_layout if c04 and not c02 else None,
                                                      consumer_layout if c02 and not c07 else None,
                                                      consumer_layout if c07 and not c14 else None,
                                                      consumer_layout if c14 else None):
                            reasons.add('missing_measurement')
                    elif pertest:
                        timing_row = config['timing_evidence'].get(shard, {})
                        obs = timing_row.get('observed_seconds')
                        if (context.get('source_commit') not in pertest_measurement_commits(head)
                                or not committed_context_matches(context)
                                or timing_row.get('kind') != 'measured'
                                or timing_row.get('source_commit') != context.get('source_commit')):
                            reasons.add('stale_inputs' if context.get('source_commit') in pertest_measurement_commits(head) else 'missing_measurement')
                        reasons.update(k02_receipt_errors(shard, path, context, timing_row, item, head))
                        if (type(obs) not in (int, float) or isinstance(obs, bool)
                                or not math.isfinite(obs) or not (0 < obs <= item['estimated_seconds'])):
                            reasons.add('invalid_estimate')
                        if not pertest_selection_matches(context.get('source_commit'), head, path, shard):
                            reasons.add('missing_measurement')
                    elif 'source_commit' in context or shard in tail_changes or measurement_ref:
                        if not committed_context_matches(context):
                            reasons.add('stale_inputs')
                        if measurement_ref or timing.get('source_commit') in {OBSERVED_TAIL_SOURCE, TIMING_MARGIN_SOURCE}:
                            fresh_timing = bool(measurement_ref) and measured_cut_timing_linked(
                                proof_context, shard, path, proof_record, item, timing, baseline, measurement_ref)
                            linked = fresh_timing
                        else:
                            linked = timing_context_linked(
                                proof_context, shard, path, proof_record, item, timing, baseline, proof_head)
                        if not linked:
                            reasons.add('missing_measurement')
                if provisional and binding != PROVISIONAL_TIMING_INPUTS_HASH:
                    reasons.add('stale_inputs')
                prior_target_sha = (
                    PERTEST_CODEC_STATIC_FIX_PRIOR_SHA256
                    if pertest_static_codec_evidence_matches(path, proof_record, pertest)
                    else None
                )
                if not has_shard_timing(shard, path, proof_record, item, config['timing_evidence'].get(shard), baseline,
                                        prior_source_sha256=prior_target_sha):
                    reasons.add('missing_measurement')
            if shard in workflow.SHARDS and workflow.SHARDS[shard] == path:
                selection = digest(canonical(workflow.shard_config(shard, source[path])))
                if item['selection_sha256'] != selection:
                    reasons.add('layout_mismatch')
            else:
                reasons.add('layout_mismatch')
            if provisional and all(item[k] is None for k in NUMERIC_FIELDS):
                if not item['basis'].strip():
                    reasons.add('invalid_estimate')
                continue
            if provisional and not (approved_codec_static_owner(path, record, shard, item, source[path])
                                    or approved_repeat_merged_owner(path, record, shard, item, source[path])
                                    or approved_tail_split(path, record, shard, item, source[path])
                                    or approved_codec_neighbor(path, record, shard, item, source[path])
                                    or approved_six_tail(path, record, shard, item, source[path])):
                reasons.add('invalid_estimate')
            if not pertest and (shard in CODEC_NEIGHBOR and not approved_codec_neighbor(path, record, shard, item, source[path])
                    and not retained and not fresh_timing
                    and not fresh_pinned_timing(config, path, record, shard, item, source[path], proof_head)):
                reasons.add('invalid_estimate')
            if not pertest and (shard in SIX_TAIL_BINDINGS and not approved_six_tail(path, record, shard, item, source[path])
                    and not retained and not fresh_timing
                    and not fresh_pinned_timing(config, path, record, shard, item, source[path], proof_head)):
                reasons.add('invalid_estimate')
            numeric = ('main_work_seconds', 'setup_seconds', 'isolated_seconds', 'estimated_seconds')
            valid = (type(item['main_mutants']) is int and item['main_mutants'] >= 0
                     and type(item['parallelism']) is int and item['parallelism'] > 0
                     and all(type(item[k]) in (int, float) and 0 <= item[k] <= sys.float_info.max and math.isfinite(item[k]) for k in numeric)
                     and isinstance(item['basis'], str) and bool(item['basis'].strip()))
            if not valid:
                reasons.add('invalid_estimate')
                continue
            workers = re.search(r'\bobserved_workers=([1-9][0-9]*)\b', item['basis'])
            if not workers or item['parallelism'] > int(workers.group(1)):
                reasons.add('missing_measurement')
            try:
                estimate = math.ceil(item['setup_seconds'] + item['main_work_seconds'] / item['parallelism'] + item['isolated_seconds'])
            except (OverflowError, ValueError):
                reasons.add('invalid_estimate')
                continue
            if item['estimated_seconds'] != estimate:
                reasons.add('invalid_estimate')
            if item['main_mutants'] and (item['setup_seconds'] == 0 or item['main_work_seconds'] == 0):
                reasons.add('missing_measurement')
            if not pertest:
                regions = accepted_static_regions(path, shard, source[path])
                if regions and item['isolated_seconds'] < sum(STATIC_EVIDENCE[region][3] for region in regions):
                    reasons.add('invalid_estimate')
                codec_regions = codec_static_regions(path, shard, source[path])
                if codec_regions and shard in CODEC_ISOLATED and item['isolated_seconds'] < CODEC_ISOLATED[shard]:
                    reasons.add('invalid_estimate')
            if (item['estimated_seconds'] > config['budget_seconds']
                    and (pertest or not approved_static_owner(path, record, shard, item, source[path]))):
                reasons.add('shard_over_budget')
    if config['schema_version'] == 2 and set(config['timing_evidence']) != set(all_shards):
        reasons.add('missing_measurement')
    if config['schema_version'] == 2 and used_contexts != set(config['timing_inputs']):
        reasons.add('unaccounted_inputs')
    if all_shards != workflow.SHARDS:
        reasons.add('layout_mismatch')
    return reasons


def check(base, head, qualification):
    """Return the specified JSON result. No test or mutation process is started."""
    try:
        head = git('rev-parse', '--verify', head + '^{commit}').decode().strip()
        if base:
            base = git('rev-parse', '--verify', base + '^{commit}').decode().strip()
        # shard_config and its declarative tables must come from the requested revision.
        if Path(workflow.__file__).read_bytes() != blob(head, RUNNER):
            raise ValueError('checker is not running the requested revision')
        config = None
        provider_errors = set()
        try:
            config = strict_json(Path(qualification).read_text())
            shape(config)
            if config['schema_version'] == 2 and active_additive_bridge(head) == CONSUMER_BRIDGE:
                paths = [workflow.TARGETS[key][0] for key in (*CONSUMER_BRIDGE[1], *((C14_TARGET_KEY,) if c14_descends(head) else ()))]
                if not consumer_receipt_inventory(config, paths, c06_descends(head), c04_descends(head), c02_descends(head), c07_descends(head), c14_descends(head)):
                    provider_errors.add('missing_measurement')
            numeric_errors = numeric_schema_errors(config)
            if numeric_errors:
                return {'status': 'rejected', 'reasons': sorted(provider_errors | numeric_errors)}
        except DuplicateJSONKey as error:
            reason = 'missing_measurement' if error.key in {**CONSUMER_RECEIPTS, **C06_RECEIPTS, **(C04_RECEIPTS or {}), **(C02_RECEIPTS or {}), **(C07_RECEIPTS or {}), **(C14_RECEIPTS or {})} else 'invalid_input'
            return {'status': 'rejected', 'reasons': [reason]}
        except FileNotFoundError:
            pass
        shared, targets = input_maps(head)
        matrix = workflow_layout(head, COMPANION_WORKFLOW in shared)
        if base:
            changed = set(git('diff', '--name-only', '-z', base, head).decode().rstrip('\0').split('\0'))
            try:
                old_shared, old_targets = input_maps(base)
                relevant = (shared != old_shared or targets != old_targets
                            or bool(({RUNNER} | CAMPAIGN_LIMITS.keys()) & changed)
                            or 'tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json' in changed)
            except (ValueError, subprocess.CalledProcessError):
                # A newly introduced target or supported dependency cannot exist in the base.
                relevant = True
            if not relevant:
                if provider_errors:
                    return {'status': 'rejected', 'reasons': sorted(provider_errors)}
                return {'status': 'not_applicable', 'reasons': []}
        if config is None:
            return {'status': 'rejected', 'reasons': ['missing_qualification']}
        source = {p: blob(head, 'src/Parchwell.Verifier/' + p) for p in targets}
        reasons = sorted(validate(config, shared, targets, source, matrix, head))
        if reasons:
            return {'status': 'rejected', 'reasons': reasons}
        pending = sorted(path for path, record in config['targets'].items()
                         if record.get('geometry_status') == PROVISIONAL_STATUS)
        result = {'status': 'provisional', 'reasons': [], 'pending_targets': pending} if pending else {'status': 'qualified', 'reasons': []}
        if config.get('renewals'):
            result['renewed_inputs'] = sorted(config['renewals'])
        if config['schema_version'] == 2:
            assessed = {f'{kind}:{path}' for context in config['timing_inputs'].values()
                        for kind, changes in context['assessments'].items() for path in changes}
            if assessed:
                result['assessed_inputs'] = sorted(assessed)
        return result
    except (ValueError, TypeError, KeyError, OSError, subprocess.CalledProcessError, ET.ParseError, SyntaxError, UnicodeError, OverflowError):
        return {'status': 'rejected', 'reasons': ['invalid_input']}



def exact_timing_pairs(path):
    """EXACT_TIMING_PAIRS plus, once the C06 runner pin exists, the one runner pair that the C06 re-cut adds."""
    pairs = EXACT_TIMING_PAIRS.get(path, ())
    if path == RUNNER and C06_RUNNER_EXECUTION_SHA256:
        pairs = (*pairs, (CONSUMER_RUNNER_EXECUTION_SHA256, C06_RUNNER_EXECUTION_SHA256))
    if path == RUNNER and C04_RUNNER_EXECUTION_SHA256:
        pairs = (*pairs, (CONSUMER_RUNNER_EXECUTION_SHA256, C04_RUNNER_EXECUTION_SHA256),
                 (C06_RUNNER_EXECUTION_SHA256, C04_RUNNER_EXECUTION_SHA256))
    if path == RUNNER and C02_RUNNER_EXECUTION_SHA256:
        pairs = (*pairs, (CONSUMER_RUNNER_EXECUTION_SHA256, C02_RUNNER_EXECUTION_SHA256),
                 (C06_RUNNER_EXECUTION_SHA256, C02_RUNNER_EXECUTION_SHA256),
                 (C04_RUNNER_EXECUTION_SHA256, C02_RUNNER_EXECUTION_SHA256))
    if path == RUNNER and C07_RUNNER_EXECUTION_SHA256:
        pairs = (*pairs, (CONSUMER_RUNNER_EXECUTION_SHA256, C07_RUNNER_EXECUTION_SHA256),
                 (C06_RUNNER_EXECUTION_SHA256, C07_RUNNER_EXECUTION_SHA256),
                 (C04_RUNNER_EXECUTION_SHA256, C07_RUNNER_EXECUTION_SHA256),
                 (C02_RUNNER_EXECUTION_SHA256, C07_RUNNER_EXECUTION_SHA256))
    if path == RUNNER and C14_RUNNER_EXECUTION_SHA256:
        pairs = (*pairs, (CONSUMER_RUNNER_EXECUTION_SHA256, C14_RUNNER_EXECUTION_SHA256),
                 (C06_RUNNER_EXECUTION_SHA256, C14_RUNNER_EXECUTION_SHA256),
                 (C04_RUNNER_EXECUTION_SHA256, C14_RUNNER_EXECUTION_SHA256),
                 (C02_RUNNER_EXECUTION_SHA256, C14_RUNNER_EXECUTION_SHA256),
                 (C07_RUNNER_EXECUTION_SHA256, C14_RUNNER_EXECUTION_SHA256))
    return pairs


def renew(head, qualification, basis):
    if not basis.strip():
        raise ValueError('basis must not be empty')
    head = git('rev-parse', '--verify', head + '^{commit}').decode().strip()
    if Path(workflow.__file__).read_bytes() != blob(head, RUNNER):
        raise ValueError('checker is not running the requested revision')
    path = Path(qualification)
    config = strict_json(path.read_text())
    shape(config)
    shared, targets = input_maps(head)
    if set(config['targets']) != set(targets) or any(config['targets'][p]['source_sha256'] != targets[p] for p in targets):
        raise ValueError('target sources changed')
    old = config['shared_inputs']
    changed = sorted(p for p in old.keys() | shared.keys() if old.get(p) != shared.get(p))
    if config['schema_version'] == 2:
        return renew_v2(head, path, config, shared, changed, basis, targets)
    blocked = sorted(set(changed) & NON_RENEWABLE)
    if blocked:
        raise ValueError('not renewable: ' + ', '.join(blocked))
    if not changed:
        return {'renewed': [], 'status': 'unchanged'}
    renewals = config.get('renewals', {})
    for p in changed:
        if p not in renewals:
            renewals[p] = {'measured_sha256': old.get(p), 'current_sha256': shared.get(p), 'basis': [basis]}
        else:
            renewal = renewals[p]
            renewal['current_sha256'] = shared.get(p)
            renewal['basis'].append(basis)
            if renewal['current_sha256'] == renewal['measured_sha256']:
                del renewals[p]
    config['shared_inputs'] = shared
    if renewals:
        config['renewals'] = renewals
    else:
        config.pop('renewals', None)
    write_qualification(path, config)
    return {'renewed': changed, 'status': 'renewed'}


def write_qualification(path, config, accept=None):
    """Replace the file atomically; `accept` may veto the candidate before the replacement."""
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', dir=path.parent, encoding='utf-8', delete=False) as output:
            temporary = Path(output.name)
            output.write(json.dumps(config, indent=2, sort_keys=True) + '\n')
        if accept is not None:
            accept(temporary)
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def c06_target_assessment_changes(head, config, targets):
    """The (context binding, target) pairs of the two C06 re-cut targets whose assessment is missing or stale at `head`."""
    if not c06_descends(head) or targets is None:
        return []
    pending = []
    # Plan c14-run 3D.7 K12.2: under the C14 rule the new C14 target is stale in the same way.
    stale_paths = (*C06_TARGET_PATHS, C14_TARGET_PATH) if c14_descends(head) else C06_TARGET_PATHS
    for binding, context in config['timing_inputs'].items():
        for rel in stale_paths:
            measured, current = context['target_sources'].get(rel), targets.get(rel)
            item = context['assessments']['target_sources'].get(rel)
            if (item is not None) if measured == current else (item is None or item['current_sha256'] != current):
                pending.append((binding, rel))
    return pending


def renew_v2(head, path, config, shared, changed, basis, targets=None):
    """Write version 2 assessments for the changed shared inputs, only if the full-head check accepts them.

    For a head that descends from the C06 re-cut source S it also writes the assessments of the two re-cut targets in
    every context that does not hold it as its measured source.
    """
    old = config['shared_inputs']
    blocked = sorted(p for p in set(changed) & NON_RENEWABLE
                     if (old.get(p), shared.get(p)) not in exact_timing_pairs(p)
                     and not c14_renewable_change(head, p, old.get(p), shared.get(p))
                     and not k02_shared_pin(head, p, shared.get(p)))
    if blocked:
        raise ValueError('not renewable: ' + ', '.join(blocked))

    def accept(candidate):
        result = check(None, head, candidate)
        if result['status'] == 'rejected':
            raise ValueError('qualification rejected: ' + ', '.join(sorted(result['reasons'])))

    stale_targets = [*c06_target_assessment_changes(head, config, targets), *k02_target_assessment_changes(head, config, targets)]
    if not changed and not stale_targets:
        accept(path)
        return {'renewed': [], 'status': 'unchanged'}
    config = copy.deepcopy(config)
    for binding, rel in stale_targets:
        assessments = config['timing_inputs'][binding]['assessments']['target_sources']
        if config['timing_inputs'][binding]['target_sources'].get(rel) == targets.get(rel):
            assessments.pop(rel, None)
        else:
            earlier = assessments[rel]['basis'] if rel in assessments else []
            assessments[rel] = {'current_sha256': targets.get(rel), 'basis': [*earlier, basis]}
    for context in config['timing_inputs'].values():
        assessments = context['assessments']['shared_inputs']
        for p in changed:
            current = shared.get(p)
            if context['shared_inputs'].get(p) == current:
                assessments.pop(p, None)
            else:
                earlier = assessments[p]['basis'] if p in assessments else []
                assessments[p] = {'current_sha256': current, 'basis': [*earlier, basis]}
    config['shared_inputs'] = shared
    write_qualification(path, config, accept)
    return {'renewed': changed + [f'{rel}@{binding[:8]}' for binding, rel in stale_targets], 'status': 'renewed'}


def bounded_probe(target, span, output_dir, tally_path, timeout=600, launcher=workflow.local_check):
    """Reserve an issue-wide probe slot before launching, including on interruption."""
    tally = Path(tally_path).resolve()
    output = Path(output_dir).resolve()
    if ROOT in tally.parents or tally == ROOT or ROOT in output.parents or output == ROOT:
        raise ValueError('probe evidence must be outside the repository')
    if type(timeout) not in (int, float) or not 0 < timeout <= 600:
        raise ValueError('invalid timeout')
    if output.exists():
        raise ValueError('probe output already exists')
    try:
        entries = json.loads(tally.read_text())
    except FileNotFoundError:
        entries = []
    if not isinstance(entries, list) or len(entries) >= 24:
        raise ValueError('probe budget exhausted or invalid')
    entries.append({'target': target, 'span': span, 'output': str(output), 'timeout': timeout})
    tally.parent.mkdir(parents=True, exist_ok=True)
    temporary = tally.with_name(tally.name + '.new')
    temporary.write_text(json.dumps(entries, indent=2) + '\n')
    os.replace(temporary, tally)
    return launcher(target, span, output, timeout=timeout, repository=ROOT)


def sample_plan(target, rows, source, selected_ids):
    """Derive an exact sparse diagnostic selector; never change production ownership."""
    if (not isinstance(selected_ids, list) or not selected_ids
            or any(not isinstance(item, str) for item in selected_ids)
            or len(selected_ids) != len(set(selected_ids))):
        raise ValueError('selection must be a nonempty list of unique reference IDs')
    by_id = {row['id']: row for row in rows}
    if len(by_id) != len(rows) or not set(selected_ids) <= by_id.keys():
        raise ValueError('unknown or duplicate inventory ID')
    if any(by_id[item]['status'] == 'CompileError' for item in selected_ids):
        raise ValueError('cannot select a compile-error mutant')
    text = workflow.target_text(source)
    starts, length = workflow.line_starts(text), workflow.utf16_length(text)
    nodes = {identifier: workflow.node_span(row, starts, length) for identifier, row in by_id.items()}
    regions = workflow.static_regions(text)
    static = {identifier for identifier in selected_ids
              if any(low <= nodes[identifier][0] and nodes[identifier][1] <= high for low, high in regions)}
    for identifier in set(selected_ids) - static:
        low, high = nodes[identifier]
        if (by_id[identifier].get('static') is True
                or any(low < end and start < high for start, end in regions)):
            raise ValueError('selected node needs unsupported static isolation')
    main = [identifier for identifier in selected_ids if identifier not in static]
    config = None
    if main:
        positive = sorted({nodes[identifier] for identifier in main})
        negative = sorted({span for identifier, span in nodes.items()
                           if identifier not in main and any(low <= span[0] and span[1] <= high
                                                            for low, high in positive)})
        actual = {identifier for identifier, span in nodes.items()
                  if any(low <= span[0] and span[1] <= high for low, high in positive)
                  and not any(low <= span[0] and span[1] <= high for low, high in negative)}
        if actual != set(main):
            raise ValueError('requested sparse selection cannot be expressed safely by node spans')
        config = workflow.copy.deepcopy(workflow.BASE_CONFIG)
        # Retain a reporting-only suffix, just as production crossing selectors do.
        # A real node has start < end <= length, so this cannot select another mutant.
        config['stryker-config']['mutate'] = [
            *(f'{target}{{{low}..{high}}}' for low, high in positive),
            f'{target}{{{length}..{workflow.SPAN_END}}}',
            *(f'!{target}{{{low}..{high}}}' for low, high in negative)]
    isolated = []
    for identifier in sorted(static, key=int):
        start, end = nodes[identifier]
        others = [row for row in rows if row['id'] != identifier]
        if any(nodes[row['id']] == (start, end) and row['status'] != 'CompileError' for row in others):
            raise ValueError(f'mutant {identifier} shares its span with another testable mutant')
        inner = sorted({nodes[row['id']] for row in others
                        if start <= nodes[row['id']][0] and nodes[row['id']][1] <= end
                        and nodes[row['id']] != (start, end)})
        isolated.append({'mutant_id': identifier, 'span': [start, end],
                         'exclusions': [list(node) for node in inner]})
    return {'main_ids': main, 'main_config': config, 'isolated': isolated}


def sample_bindings(reference_rows, actual_rows, selected_ids):
    """Validate the untouched full inventory and bind selected identities to native IDs."""
    def inventory(rows):
        mapping = {workflow.identity_json(row): row for row in rows}
        if len(mapping) != len(rows) or len({row['id'] for row in rows}) != len(rows):
            raise ValueError('duplicate native identity or ID')
        return mapping
    reference, actual = inventory(reference_rows), inventory(actual_rows)
    if reference.keys() != actual.keys():
        raise ValueError('native identity inventory differs from reference')
    wanted = set(selected_ids)
    if not wanted or not wanted <= {row['id'] for row in reference_rows}:
        raise ValueError('unknown or empty reference selection')
    binding = {}
    for identity, original in reference.items():
        row = actual[identity]
        if original['id'] in wanted:
            if row['status'] not in workflow.TESTED:
                raise ValueError('selected mutant was not tested')
            binding[original['id']] = row['id']
        elif ((row['status'], row.get('statusReason')) != workflow.FILTERED
              and row['status'] != 'CompileError'):
            raise ValueError('unselected mutant was executed or not filtered')
    return binding


def sample_launch(argv, cwd, log_path, deadline):
    """Bound native process work by an absolute deadline, including launch setup."""
    if type(deadline) not in (int, float) or not math.isfinite(deadline):
        raise ValueError('invalid absolute sample deadline')
    process, reason, code = None, None, None
    previous = signal.getsignal(signal.SIGTERM)
    def interrupted(_signum, _frame):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, interrupted)
    try:
        workflow.diagnostic(workflow.capture_resources, cwd, log_path.parent, 'before', None)
        if time.monotonic() >= deadline:
            return None, 'time_cap_exceeded'
        with log_path.open('xb') as log:
            process = subprocess.Popen(argv, cwd=cwd, env={**os.environ, **workflow.OVERRIDES},
                                       stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
            duration = deadline - time.monotonic()
            if duration <= 0:
                reason = 'time_cap_exceeded'
            else:
                try:
                    code = process.wait(timeout=duration)
                except subprocess.TimeoutExpired:
                    reason = 'time_cap_exceeded'
    except (KeyboardInterrupt, SystemExit):
        reason = 'interrupted'
    except (OSError, subprocess.SubprocessError):
        reason = 'launch_failed'
    finally:
        if process is not None and reason is not None:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            code = process.wait()
        signal.signal(signal.SIGTERM, previous)
        workflow.diagnostic(workflow.capture_resources, cwd, log_path.parent, 'after',
                            process.pid if process is not None else None)
    return code, reason


def local_sample(target, inventory_path, inventory_source_commit, selection_path,
                 output_dir, timeout, repository=ROOT):
    """Collect sparse observations and fresh static invocations; never qualification."""
    started = time.monotonic()
    started_at_utc = workflow.utc_now()
    if type(timeout) not in (int, float) or not math.isfinite(timeout) or not 0 < timeout <= 16200:
        raise ValueError('timeout must be positive and at most 16200 seconds')
    deadline = started + timeout
    repository, output = Path(repository).resolve(), Path(output_dir).resolve()
    if target not in {path for path, _ in workflow.TARGETS.values()}:
        raise ValueError('unknown configured target')
    if (not isinstance(inventory_source_commit, str)
            or not re.fullmatch(r'[0-9a-f]{40}', inventory_source_commit)):
        raise ValueError('invalid inventory source commit')
    if output == repository or repository in output.parents or output.exists():
        raise ValueError('output must be a nonexistent directory outside the repository')
    ancestor = output.parent
    while not ancestor.exists():
        ancestor = ancestor.parent
    inside = subprocess.run(['git', '-C', str(ancestor), 'rev-parse', '--is-inside-work-tree'],
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=False)
    if inside.returncode == 0 and inside.stdout.strip() == b'true':
        raise ValueError('output must be outside Git worktrees')
    commit, tree, clean = workflow.identity(repository)
    if not clean:
        raise ValueError('local sample requires a clean tracked checkout')
    for module in (sys.modules[__name__], workflow, workflow.projection):
        path = Path(module.__file__).resolve()
        try:
            relative = path.relative_to(repository).as_posix()
        except ValueError as error:
            raise ValueError('helper is outside the requested checkout') from error
        if path.read_bytes() != workflow.git(repository, 'show', f'{commit}:{relative}'):
            raise ValueError('executing helper differs from committed source')
    if json.loads((repository / workflow.CONFIG_PATH).read_text()) != workflow.BASE_CONFIG:
        raise ValueError('unexpected committed C5 configuration')
    source = workflow.git(repository, 'show', f'{commit}:src/Parchwell.Verifier/{target}')
    if source != workflow.git(repository, 'show', f'{inventory_source_commit}:src/Parchwell.Verifier/{target}'):
        raise ValueError('inventory commit has different target source')
    reference_bytes, selection_bytes = Path(inventory_path).read_bytes(), Path(selection_path).read_bytes()
    reference = workflow.report_records(json.loads(reference_bytes), target,
                                        source_sha256=digest(source))
    selection = json.loads(selection_bytes)
    # Check uniqueness even when every selected identity would otherwise be safe.
    identities = [workflow.identity_json(row) for row in reference]
    if len(identities) != len(set(identities)):
        raise ValueError('duplicate reference identity')
    plan = sample_plan(target, reference, source, selection)
    if not shutil.which('dotnet'):
        raise ValueError('dotnet is not on PATH')
    def remaining():
        value = deadline - time.monotonic()
        if value <= 0:
            raise ValueError('sample time limit reached')
        return value
    sdk = subprocess.check_output(['dotnet', '--version'], cwd=repository, text=True,
                                  timeout=min(30, remaining())).strip()
    tools = subprocess.check_output(['dotnet', 'tool', 'list', '--local'], cwd=repository, text=True,
                                    timeout=min(30, remaining()))
    if sdk != json.loads((repository / 'global.json').read_text())['sdk']['version']:
        raise ValueError('selected SDK differs from pinned SDK')
    pinned = json.loads((repository / '.config/dotnet-tools.json').read_text())['tools']['dotnet-stryker']['version']
    if not any(len(line.split()) >= 2 and line.split()[0].lower() == 'dotnet-stryker'
               and line.split()[1] == pinned for line in tools.splitlines()):
        raise ValueError('pinned dotnet-stryker tool is not listed locally')
    before = workflow.snapshot(repository)
    if not before:
        raise ValueError('empty source snapshot')
    output.mkdir(parents=True, exist_ok=False)
    (output / 'reference-report.json').write_bytes(reference_bytes)
    (output / 'selection.json').write_bytes(selection_bytes)
    receipt = {'purpose': workflow.LOCAL_PURPOSE, 'target': target, 'commit': commit, 'tree': tree,
               'inventory_source_commit': inventory_source_commit, 'reference_sha256': digest(reference_bytes),
               'selection_sha256': digest(selection_bytes), 'selected_reference_ids': selection,
               'timeout_seconds': timeout, 'started_at_utc': started_at_utc, 'status': 'incomplete',
               'preflight_elapsed_seconds': time.monotonic() - started,
               'source_sha256_before': before, 'tracked_clean_before': clean,
               'environment_overrides': dict(workflow.OVERRIDES), 'sdk_version': sdk, 'local_tools': tools,
               'machine': {'platform': platform.platform(), 'machine': platform.machine(),
                           'processor': platform.processor(), 'logical_cpus': os.cpu_count()},
               'observed_workers': None, 'children': [], 'error': None, 'projection_valid': False}
    previous = signal.getsignal(signal.SIGTERM)
    def interrupted(_signum, _frame):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, interrupted)
    def validate_report(directory, wanted):
        report_path = directory / workflow.REPORT_PATH
        raw = json.loads(report_path.read_bytes())
        rows = workflow.report_records(raw, target, source_sha256=digest(source))
        return sample_bindings(reference, rows, wanted)
    def run_child(directory, config, wanted, prefix, cwd, *, isolated=None):
        remaining()
        config_path = directory / ('config.json' if isolated is not None else 'sample-config.json')
        log_path = directory / 'command.log'
        workflow.write_json(config_path, config)
        config_before = workflow.sha256(config_path)
        argv = [*prefix, '--config-file', str(config_path), '--output', str(directory / 'stryker'),
                '--log-to-file', '--verbosity', 'debug']
        child = {'kind': 'isolated' if isolated is not None else 'main',
                 'reference_ids': wanted, **(isolated or {}), 'argv': argv,
                 'started_at_utc': workflow.utc_now(), 'config_sha256_before': config_before}
        receipt['children'].append(child)
        child_start = time.monotonic()
        code, reason = sample_launch(argv, cwd, log_path, deadline)
        workflow.diagnostic(workflow.retain_test_server_logs, directory)
        child.update({'child_exit_code': code, 'termination_reason': reason,
                      'command_completed': code is not None and reason is None,
                      'finished_at_utc': workflow.utc_now(), 'elapsed_seconds': time.monotonic() - child_start,
                      'config_sha256_after': workflow.sha256(config_path) if config_path.is_file() else None,
                      'report_sha256': workflow.sha256(directory / workflow.REPORT_PATH)
                      if (directory / workflow.REPORT_PATH).is_file() else None,
                      'command_log_sha256': workflow.sha256(log_path) if log_path.is_file() else None})
        if reason is not None or code not in (0, 2) or child['config_sha256_after'] != config_before:
            raise ValueError(f"{child['kind']} sample command incomplete or configuration changed")
        child['native_bindings'] = validate_report(directory, wanted)
    try:
        with tempfile.TemporaryDirectory(prefix='c5-local-sample-') as temporary:
            staging = Path(temporary) / 'repository'
            staging.mkdir()
            projected = workflow.projection.prepare(repository, staging, target, output / 'projection-src')
            try:
                if (staging / (workflow.projection.VERIFIER + target)).read_bytes() != source:
                    raise ValueError('projected target differs from committed source')
                private_tmp = staging / '.c5-tmp'
                private_tmp.mkdir()
                prefix = ['env', f'TMPDIR={private_tmp}', 'dotnet', 'stryker']
                cwd = staging / 'tests/Parchwell.Verifier.Tests'
                if plan['main_ids']:
                    run_child(output, plan['main_config'], plan['main_ids'], prefix, cwd)
                for item in plan['isolated']:
                    directory = workflow.isolated_directory(output, item)
                    directory.mkdir(parents=True)
                    run_child(directory, workflow.isolated_config(target, item), [item['mutant_id']],
                              prefix, cwd, isolated=item)
                remaining()
            finally:
                try:
                    workflow.projection.finish(staging, projected, output / 'projection.json')
                    workflow.projection.validate(projected, output / 'projection-src', target, before)
                    receipt['projection_valid'] = True
                except (OSError, ValueError, TypeError, KeyError) as error:
                    receipt['projection_error'] = str(error)
    except (KeyboardInterrupt, SystemExit):
        receipt['error'] = 'interrupted'
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as error:
        receipt['error'] = str(error)
    finally:
        workflow.diagnostic(workflow.retain_test_server_logs, output)
        receipt['finished_at_utc'] = workflow.utc_now()
        receipt['elapsed_seconds'] = time.monotonic() - started
        try:
            receipt['source_sha256_after'] = workflow.snapshot(repository)
            after_commit, after_tree, clean_after = workflow.identity(repository)
            receipt['tracked_clean_after'] = clean_after and (after_commit, after_tree) == (commit, tree)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            receipt['error'] = receipt['error'] or str(error)
        receipt['reference_sha256_after'] = workflow.sha256(output / 'reference-report.json') if (output / 'reference-report.json').is_file() else None
        receipt['selection_sha256_after'] = workflow.sha256(output / 'selection.json') if (output / 'selection.json').is_file() else None
        receipt['projection_sha256'] = workflow.sha256(output / 'projection.json') if (output / 'projection.json').is_file() else None
        if receipt['error'] is None:
            if not receipt['projection_valid']:
                receipt['error'] = receipt.get('projection_error', 'projection validation failed')
            elif not receipt.get('tracked_clean_after') or before != receipt.get('source_sha256_after'):
                receipt['error'] = 'committed source identity or snapshot changed'
            elif (receipt['reference_sha256_after'] != receipt['reference_sha256']
                  or receipt['selection_sha256_after'] != receipt['selection_sha256']):
                receipt['error'] = 'retained reference or selection changed'
            elif receipt['elapsed_seconds'] > timeout:
                receipt['error'] = 'sample time limit reached'
        if receipt['error'] is None:
            receipt['status'] = 'completed_unverified'
        try:
            workflow.write_json(output / 'local-sample-receipt.json', receipt)
        finally:
            signal.signal(signal.SIGTERM, previous)
    return 0 if receipt['status'] == 'completed_unverified' else 1


def local_shard(shard, output_dir, timeout, repository=ROOT, suite='fast'):
    """Measure one exact physical shard locally; the receipt is never hosted acceptance."""
    if suite not in workflow.SUITES:
        raise ValueError('unsupported suite')
    repository = Path(repository).resolve()
    output = Path(output_dir).resolve()
    if shard not in workflow.SHARDS:
        raise ValueError('unknown physical shard')
    if type(timeout) not in (int, float) or not math.isfinite(timeout) or not 0 < timeout <= 16200:
        raise ValueError('timeout must be positive and at most 16200 seconds')
    if output == repository or repository in output.parents or output.exists():
        raise ValueError('output must be a nonexistent directory outside the repository')
    ancestor = output.parent
    while not ancestor.exists():
        ancestor = ancestor.parent
    inside_git = subprocess.run(['git', '-C', str(ancestor), 'rev-parse', '--is-inside-work-tree'],
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=False)
    if inside_git.returncode == 0 and inside_git.stdout.strip() == b'true':
        raise ValueError('output must be outside Git worktrees')
    commit, tree, clean = workflow.identity(repository)
    if not clean:
        raise ValueError('local shard requires a clean tracked checkout')
    # The executing helpers must be those in the requested committed checkout.
    for module in (sys.modules[__name__], workflow, workflow.projection):
        path = Path(module.__file__).resolve()
        try:
            relative = path.relative_to(repository).as_posix()
        except ValueError as error:
            raise ValueError('helper is outside the requested checkout') from error
        if path.read_bytes() != workflow.git(repository, 'show', f'{commit}:{relative}'):
            raise ValueError('executing helper differs from committed source')
    if json.loads((repository / workflow.CONFIG_PATH).read_text()) != workflow.BASE_CONFIG:
        raise ValueError('unexpected committed C5 configuration')
    if not shutil.which('dotnet'):
        raise ValueError('dotnet is not on PATH')
    sdk = subprocess.check_output(['dotnet', '--version'], cwd=repository, text=True, timeout=30).strip()
    tools = subprocess.check_output(['dotnet', 'tool', 'list', '--local'], cwd=repository, text=True, timeout=30)
    pinned_sdk = json.loads((repository / 'global.json').read_text())['sdk']['version']
    pinned_tool = json.loads((repository / '.config/dotnet-tools.json').read_text())['tools']['dotnet-stryker']['version']
    if sdk != pinned_sdk:
        raise ValueError('selected SDK differs from pinned SDK')
    if not any(len(line.split()) >= 2 and line.split()[0].lower() == 'dotnet-stryker'
               and line.split()[1] == pinned_tool for line in tools.splitlines()):
        raise ValueError('pinned dotnet-stryker tool is not listed locally')
    before = workflow.snapshot(repository)
    if not before:
        raise ValueError('empty source snapshot')
    output.mkdir(parents=True, exist_ok=False)
    target = workflow.SHARDS[shard]
    started = workflow.utc_now()
    start = time.monotonic()
    receipt = {'purpose': workflow.LOCAL_PURPOSE, 'shard': shard, 'target': target,
               'commit': commit, 'tree': tree, 'timeout_seconds': timeout,
               'started_at_utc': started, 'environment_overrides': dict(workflow.suite_overrides(suite)),
               'machine': {'platform': platform.platform(), 'machine': platform.machine(),
                           'processor': platform.processor(), 'logical_cpus': os.cpu_count()},
               'sdk_version': sdk, 'local_tools': tools, 'source_sha256_before': before,
               'tracked_clean_before': clean, 'status': 'incomplete', 'error': None,
               'child_exit_code': None, 'termination_reason': None, 'isolated': [],
               'isolation_error': None, 'projection_valid': False, 'argv': None,
               'observed_workers': None}
    config_path = output / 'shard-config.json'
    report_path = output / workflow.REPORT_PATH
    log_path = output / 'command.log'
    previous_termination_handler = signal.getsignal(signal.SIGTERM)
    def interrupted(_signum, _frame):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, interrupted)
    previous_suite = workflow._ACTIVE_SUITE[0]
    workflow._ACTIVE_SUITE[0] = suite
    try:
        with tempfile.TemporaryDirectory(prefix='c5-local-shard-') as temporary:
            staging = Path(temporary) / 'repository'
            staging.mkdir()
            projected = workflow.projection.prepare(repository, staging, target, output / 'projection-src')
            try:
                source = (staging / (workflow.projection.VERIFIER + target)).read_bytes()
                config = workflow.shard_config(shard, source)
                regions = workflow.shard_static_regions(shard, source)
                receipt['static_regions'] = [list(region) for region in regions]
                workflow.write_json(config_path, config)
                receipt['config_sha256_before'] = workflow.sha256(config_path)
                private_tmp = staging / '.c5-tmp'
                private_tmp.mkdir()
                prefix = ['env', f'TMPDIR={private_tmp}', 'dotnet', 'stryker']
                cwd = staging / 'tests/Parchwell.Verifier.Tests'
                argv = [*prefix, '--config-file', str(config_path), '--output', str(output / 'stryker'),
                        '--log-to-file', '--verbosity', 'debug']
                receipt['cwd'] = str(cwd)
                deadline = start + timeout
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    receipt['termination_reason'] = 'time_cap_exceeded'
                elif shard in workflow.COHORTS:
                    receipt['isolated'], receipt['isolation_error'] = workflow.run_cohort(
                        shard, target, source, regions, output, prefix, cwd, deadline)
                    if receipt['isolated']:
                        receipt['argv'] = receipt['isolated'][0]['argv']
                else:
                    receipt['argv'] = argv
                    receipt['command_started_at_utc'] = workflow.utc_now()
                    command_start = time.monotonic()
                    receipt['child_exit_code'], receipt['termination_reason'] = workflow.launch(
                        argv, cwd, log_path, remaining)
                    receipt['command_finished_at_utc'] = workflow.utc_now()
                    receipt['command_elapsed_seconds'] = time.monotonic() - command_start
                    if regions:
                        if receipt['termination_reason'] is None and receipt['child_exit_code'] in (0, 2) and report_path.is_file():
                            receipt['isolated'], receipt['isolation_error'] = workflow.run_isolated(
                                target, source, regions, report_path, output, prefix, cwd, deadline)
                        else:
                            receipt['isolation_error'] = 'main invocation did not complete'
            finally:
                projection_path = output / 'projection.json'
                workflow.projection.finish(staging, projected, projection_path)
                try:
                    workflow.projection.validate(projected, output / 'projection-src', target, before)
                    receipt['projection_valid'] = True
                except (OSError, ValueError, TypeError, KeyError):
                    pass
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError, KeyboardInterrupt) as error:
        receipt['error'] = f'{type(error).__name__}: {error}'
    finally:
        receipt['finished_at_utc'] = workflow.utc_now()
        receipt['elapsed_seconds'] = time.monotonic() - start
        try:
            after_commit, after_tree, clean_after = workflow.identity(repository)
            after = workflow.snapshot(repository)
            receipt['tracked_clean_after'] = clean_after and (after_commit, after_tree) == (commit, tree)
            receipt['source_sha256_after'] = after
        except (OSError, subprocess.SubprocessError):
            receipt['tracked_clean_after'] = False
            receipt['source_sha256_after'] = None
        for name, path in [('config_sha256_after', config_path), ('report_sha256', report_path),
                           ('command_log_sha256', log_path), ('projection_manifest_sha256', output / 'projection.json')]:
            receipt[name] = workflow.sha256(path) if path.is_file() else None
        completed = (receipt['isolated'] and receipt['isolation_error'] is None if shard in workflow.COHORTS else
                     receipt['termination_reason'] is None and receipt['child_exit_code'] in (0, 2) and receipt['report_sha256'])
        if (completed and receipt['error'] is None and receipt['isolation_error'] is None
                and receipt['projection_valid'] and receipt['tracked_clean_after']
                and before == receipt['source_sha256_after']
                and receipt.get('config_sha256_before') == receipt['config_sha256_after']):
            receipt['status'] = 'completed_unverified'
        try:
            workflow.write_json(output / 'local-shard-receipt.json', receipt)
        finally:
            workflow._ACTIVE_SUITE[0] = previous_suite
            signal.signal(signal.SIGTERM, previous_termination_handler)
    return 0 if receipt['status'] == 'completed_unverified' else 1

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    p = commands.add_parser('profile')
    p.add_argument('--output-dir', required=True)
    p.add_argument('--timeout', required=True, type=float)
    local = commands.add_parser('local-shard')
    local.add_argument('--shard', required=True)
    local.add_argument('--output-dir', required=True)
    local.add_argument('--timeout', required=True, type=float)
    local.add_argument('--suite', choices=('fast', 'full'), default='fast')
    sample = commands.add_parser('local-sample')
    sample.add_argument('--target', required=True)
    sample.add_argument('--inventory', required=True)
    sample.add_argument('--inventory-source-commit', required=True)
    sample.add_argument('--selection', required=True)
    sample.add_argument('--output-dir', required=True)
    sample.add_argument('--timeout', required=True, type=float)
    c = commands.add_parser('check')
    c.add_argument('--base')
    c.add_argument('--head', required=True)
    c.add_argument('--qualification', required=True)
    r = commands.add_parser('renew')
    r.add_argument('--head', required=True)
    r.add_argument('--qualification', required=True)
    r.add_argument('--basis', required=True)
    perf = commands.add_parser('performance')
    perf.add_argument('--run-json', required=True)
    perf.add_argument('--jobs-json', required=True)
    perf.add_argument('--output-dir', required=True)
    rc = commands.add_parser('renewal-citations')
    rc.add_argument('--head', required=True)
    args = parser.parse_args()
    if args.command == 'local-sample':
        try:
            return local_sample(args.target, args.inventory, args.inventory_source_commit,
                                args.selection, args.output_dir, args.timeout)
        except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as error:
            print(str(error), file=sys.stderr)
            return 1
    if args.command == 'local-shard':
        try:
            return local_shard(args.shard, args.output_dir, args.timeout, suite=args.suite)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            print(str(error), file=sys.stderr)
            return 1
    if args.command == 'check':
        result = check(args.base, args.head, args.qualification)
        print(json.dumps(result, sort_keys=True))
        return int(result['status'] == 'rejected')
    if args.command == 'renew':
        try:
            print(json.dumps(renew(args.head, args.qualification, args.basis), sort_keys=True))
            return 0
        except (ValueError, TypeError, KeyError, OSError, subprocess.CalledProcessError, ET.ParseError, SyntaxError, UnicodeError, OverflowError) as error:
            print(str(error), file=sys.stderr)
            return 1
    if args.command == 'renewal-citations':
        try:
            print(json.dumps(renewal_citations(args.head), sort_keys=True))
            return 0
        except (ValueError, OSError, subprocess.SubprocessError) as error:
            print(str(error), file=sys.stderr)
            return 1
    if args.command == 'profile':
        try:
            return profile(args.output_dir, args.timeout, ROOT)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            print(str(error), file=sys.stderr)
            return 1
    try:
        run = json.loads(Path(args.run_json).read_text())
        expected = expected_layout_at_head(run['head_sha'], ROOT)
    except (OSError, ValueError, TypeError, KeyError) as error:
        print(str(error), file=sys.stderr)
        expected = None
    return write_performance(args.run_json, args.jobs_json, args.output_dir, expected)


if __name__ == '__main__':
    sys.exit(main())
