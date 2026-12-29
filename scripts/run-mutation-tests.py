#!/usr/bin/env python3
"""Run each discovered mutation test class in an isolated parallel worker."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest


SLOW_FIRST = (
    "SyntheticC07SourceTests",
    "SyntheticC02SourceTests",
    "ObservedTailLedgerTests",
    "ConsumerTargetBridgeTests",
    "SyntheticC06SourceTests",
    "C04RunnerTransitionTests",
    "RenewalV2Tests",
    "QualificationTests",
    "SyntheticC04SourceTests",
    "C14AdditiveRuleTests",
    "C02RunnerTransitionTests",
    "C07RunnerTransitionTests",
    "SyntheticC14SourceTests",
    "C14RunnerTransitionTests",
    "K02RuleTests",
    "K03RuleTests",
    "K04RuleTests",
    "K03HRuleTests",
    "C09RuleTests",
    "RunnerTests",
    "AggregationTests",
)
# A run whose step time is over this fails a pull request (issue #1087). A policy value.
SLOW_AFTER_SECONDS = 480
RAN_RE = re.compile(r"(?m)^Ran (\d+) tests? in [^\r\n]+$")
OK_RE = re.compile(r"OK(?: \([^\r\n]*\))?")


def positive_integer(value):
    try:
        number = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("must be a positive integer") from error
    if number <= 0:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return number


def arguments(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start-dir", default="tests/Parchwell.Verifier.Tests/Mutation")
    parser.add_argument("--pattern", default="test_c5_*.py")
    parser.add_argument("--workers", type=positive_integer, default=os.cpu_count() or 1)
    parser.add_argument("--in-place", action="store_true")
    parser.add_argument("--slow-after", type=positive_integer, default=SLOW_AFTER_SECONDS, metavar="SECONDS")
    args = parser.parse_args(argv)
    if not Path(args.start_dir).is_dir():
        parser.error(f"start directory is not a directory: {args.start_dir}")
    if not args.in_place and shutil.which("git") is None:
        parser.error("git is required without --in-place")
    return args


def cases(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from cases(item)
        else:
            yield item


def discover(start_dir, pattern):
    suite = unittest.defaultTestLoader.discover(str(start_dir), pattern=pattern)
    counts = {}
    failures = []
    for case in cases(suite):
        if isinstance(case, unittest.loader._FailedTest):
            failures.append(f"{case.id()}: {case._exception}")
            continue
        cls = type(case)
        name = f"{cls.__module__}.{cls.__name__}"
        counts[name] = counts.get(name, 0) + 1
    return counts, failures


def git(root, *args, check=True):
    return subprocess.run(["git", *args], cwd=root, capture_output=True, check=check)


def source_repository():
    cwd = Path.cwd()
    root = Path(git(cwd, "rev-parse", "--show-toplevel").stdout.decode().strip())
    common_dir = Path(git(root, "rev-parse", "--path-format=absolute", "--git-common-dir").stdout.decode().strip())
    head = git(root, "rev-parse", "HEAD").stdout.decode().strip()
    origin_main = git(root, "rev-parse", "--verify", "refs/remotes/origin/main", check=False)
    main_sha = origin_main.stdout.decode().strip() if origin_main.returncode == 0 else None
    return root, common_dir, head, main_sha


def dirty_paths(root):
    raw = git(root, "status", "--porcelain", "-z", "--untracked-files=all").stdout
    entries = raw.split(b"\0")
    paths = []
    i = 0
    while i < len(entries) and entries[i]:
        entry = entries[i]
        status = entry[:2]
        paths.append(os.fsdecode(entry[3:]))
        i += 1
        if b"R" in status or b"C" in status:
            # Porcelain -z gives the destination first and its old name next.
            paths.append(os.fsdecode(entries[i]))
            i += 1
    return paths


def sync_dirty(root, clone, paths):
    for relative in paths:
        source = root / relative
        target = clone / relative
        if target.is_symlink() or target.is_file():
            target.unlink()
        elif target.is_dir():
            shutil.rmtree(target)
        if source.is_symlink():
            target.parent.mkdir(parents=True, exist_ok=True)
            target.symlink_to(os.readlink(source))
        elif source.is_file():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
        elif source.is_dir():
            shutil.copytree(source, target)


def make_clones(root, common_dir, head, main_sha, paths, temporary, workers):
    clones = []
    for index in range(workers):
        clone = Path(temporary) / f"worker-{index}"
        git(root, "clone", "--shared", "--no-checkout", str(common_dir), str(clone))
        git(clone, "checkout", "--detach", head)
        if main_sha is not None:
            git(clone, "update-ref", "refs/remotes/origin/main", main_sha)
        sync_dirty(root, clone, paths)
        clones.append(clone)
    return clones


def run_class(root, start_dir, name, expected):
    started = time.monotonic()
    env = os.environ.copy()
    directory = root / start_dir
    env["PYTHONPATH"] = str(directory) + os.pathsep + env.get("PYTHONPATH", "")
    result = subprocess.run([sys.executable, "-m", "unittest", name, "-v"],
                            cwd=root, env=env, capture_output=True, text=True, check=False)
    elapsed = time.monotonic() - started
    summaries = list(RAN_RE.finditer(result.stderr))
    ran = int(summaries[-1].group(1)) if summaries else None
    lines = result.stderr.strip().splitlines()
    summary_line = lines[-1] if lines else ""
    if result.returncode != 0:
        reason = f"exit code {result.returncode}"
    elif ran is None or not OK_RE.fullmatch(summary_line):
        reason = "missing unittest completion summary"
    elif ran != expected:
        reason = f"count mismatch: ran {ran}, expected {expected}"
    elif "skipped=" in summary_line:
        reason = "skipped test"
    else:
        reason = None
    return name, expected, ran, elapsed, reason, result.stdout, result.stderr


def worker(root, start_dir, pending, completed):
    while True:
        try:
            name, expected = pending.get_nowait()
        except queue.Empty:
            return
        try:
            completed.put(run_class(root, start_dir, name, expected))
        except Exception as error:
            completed.put((name, expected, None, 0.0, str(error), "", ""))


def is_slow(seconds, limit):
    return seconds > limit


def report_slow(seconds, limit, event):
    """Report a passing but slow run and return the exit code: 1 only for a pull request run."""
    message = (f"SLOW {seconds:.2f}s is over {limit}s; "
               "make the tests faster or ask Hari (issue #1087)")
    print(f"run-mutation-tests: {message}")
    if not event:
        return 0
    level = "error" if event == "pull_request" else "warning"
    print(f"::{level} title=Mutation tests are slow::{message}")
    return 1 if event == "pull_request" else 0


def run(argv=None):
    args = arguments(argv)
    started = time.monotonic()
    start_dir = Path(args.start_dir).resolve()
    counts, load_errors = discover(start_dir, args.pattern)
    if load_errors or not counts:
        for error in load_errors:
            print(f"run-mutation-tests: discovery failed: {error}", file=sys.stderr)
        if not counts:
            print("run-mutation-tests: discovery found 0 tests", file=sys.stderr)
        return 1
    total_tests = sum(counts.values())
    workers = min(args.workers, len(counts))
    ordered = sorted(counts.items(), key=lambda item: (
        SLOW_FIRST.index(item[0].rsplit(".", 1)[-1])
        if item[0].rsplit(".", 1)[-1] in SLOW_FIRST else len(SLOW_FIRST),
        -item[1], item[0]))
    print(f"run-mutation-tests: discovered {total_tests} tests in {len(counts)} classes; "
          f"running with {workers} workers", flush=True)
    try:
        if args.in_place:
            roots = [Path.cwd()] * workers
            relative_start = start_dir
            temporary = None
        else:
            root, common_dir, head, main_sha = source_repository()
            relative_start = start_dir.relative_to(root)
            temporary = tempfile.TemporaryDirectory(prefix="run-mutation-tests-")
            roots = make_clones(root, common_dir, head, main_sha, dirty_paths(root),
                                temporary.name, workers)
    except (subprocess.CalledProcessError, ValueError, OSError) as error:
        print(f"run-mutation-tests: worker setup failed: {error}", file=sys.stderr)
        if "temporary" in locals() and temporary is not None:
            temporary.cleanup()
        return 1
    try:
        pending = queue.Queue()
        completed = queue.Queue()
        for item in ordered:
            pending.put(item)
        failed = 0
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = [pool.submit(worker, root, relative_start, pending, completed) for root in roots]
            for done in range(1, len(counts) + 1):
                name, expected, ran, elapsed, reason, stdout, stderr = completed.get()
                if reason is None:
                    print(f"[{done}/{len(counts)}] PASS {name} "
                          f"({ran}/{expected} tests, {elapsed:.2f}s)", flush=True)
                else:
                    failed += 1
                    print(f"[{done}/{len(counts)}] FAIL {name} ({reason}, {elapsed:.2f}s)", flush=True)
                    if stdout:
                        print(stdout, file=sys.stderr, end="" if stdout.endswith("\n") else "\n")
                    if stderr:
                        print(stderr, file=sys.stderr, end="" if stderr.endswith("\n") else "\n")
            for future in futures:
                future.result()
    finally:
        if temporary is not None:
            temporary.cleanup()
    wall = time.monotonic() - started
    if failed:
        print(f"run-mutation-tests: FAIL {failed} of {len(counts)} classes failed ({wall:.2f}s)")
        return 1
    print(f"run-mutation-tests: PASS {total_tests} tests in {len(counts)} classes ({wall:.2f}s)")
    if is_slow(wall, args.slow_after):
        return report_slow(wall, args.slow_after, os.environ.get("PARCHWELL_EVENT"))
    return 0


if __name__ == "__main__":
    sys.exit(run())
