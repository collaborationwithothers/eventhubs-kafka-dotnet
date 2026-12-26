#!/usr/bin/env python3
"""Decide whether a merge group or a push may reuse an earlier run, and check such a run.

The merge queue tests each pull request combined with the latest main. When that combination has
exactly the files of the pull request head, and a complete earlier pull request run on that head
passed, the heavy tests would only repeat. A push to main then brings the commit the queue tested,
so a passed merge-group run on that exact commit covers the push. Every doubt runs the full suite.
"""

import argparse
import http.client
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request


PREFIX = "merge-group-reuse: "
SHA = re.compile(r"[0-9a-f]{40}\Z")
REPOSITORY = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+\Z")
RUN_ID = re.compile(r"[1-9][0-9]*\Z")

WORKFLOW_FILE = "dotnet-verification.yml"
WORKFLOW_PATH = ".github/workflows/" + WORKFLOW_FILE
EVENT = "pull_request"
BASE_REF = "main"
# A run made before the pull request moved to main may have compared against another branch.
BASE_CHANGE_EVENTS = frozenset({"base_ref_changed", "automatic_base_change_succeeded"})
REQUIRED_JOBS = (
    "Docs skip gate",
    "Worker image smoke",
    "Build-file gate",
    "Mutation runtime qualification",
    ".NET verification",
    "Lifecycle verification",
    "Codex review gate",
    "Terraform verification",
)
TEST_JOB_PREFIX = ".NET tests ("
# A merge-group run that reused a pull request run skips the test jobs and these, then succeeds in
# this step of this job.
REUSED_SKIPPED_JOBS = ("Worker image smoke", "Terraform verification")
REUSED_STEP_JOB = ".NET verification"
REUSED_STEP = "Check gate jobs on a reused run"
REUSED_RESULTS = {
    "dotnet-tests": "skipped",
    "worker-images": "skipped",
    "build-file-gate": "success",
    "mutation-qualification": "success",
}

PAGE_SIZE = 100
EVENT_PAGES = 50
READ_SECONDS = 90
REQUEST_SECONDS = 30


class UsageError(Exception):
    """An argument or a required environment value is missing or malformed."""


class FullSuite(Exception):
    """The earlier run cannot be relied on; the message is the reason."""


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise UsageError(message)


def require(condition, reason="api-error"):
    if not condition:
        raise FullSuite(reason)


def integer(value):
    require(type(value) is int)
    return value


def text(value):
    require(isinstance(value, str))
    return value


def mapping(value):
    require(isinstance(value, dict))
    return value


class Reader:
    """GET requests to GitHub that share one deadline."""

    def __init__(self, base, token, clock=time.monotonic):
        self.base = base.rstrip("/")
        self.headers = {
            "Authorization": "Bearer " + token,
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "parchwell-merge-group-reuse",
        }
        self.clock = clock
        self.deadline = clock() + READ_SECONDS

    def remaining(self):
        left = self.deadline - self.clock()
        require(left > 0)
        return left

    def get(self, path, kind):
        timeout = min(REQUEST_SECONDS, self.remaining())
        try:
            request = urllib.request.Request(self.base + path, headers=self.headers)
            with urllib.request.urlopen(request, timeout=timeout) as response:
                require(response.status == 200)
                chunks = []
                # A socket timeout restarts with each packet, so check the deadline between them.
                while chunk := response.read1(65536):
                    self.remaining()
                    chunks.append(chunk)
                # read1 returns nothing, without an error, when the connection closes early.
                require(not response.length)
            value = json.loads(b"".join(chunks).decode("utf-8"))
        except (urllib.error.URLError, http.client.HTTPException, OSError, ValueError, RecursionError):
            raise FullSuite("api-error") from None
        self.remaining()
        require(isinstance(value, kind))
        return value

    def counted(self, path, key):
        """Read a list that GitHub wraps with its total, and require that all of it arrived."""
        body = self.get(path, dict)
        items = body.get(key)
        require(isinstance(items, list))
        require(integer(body.get("total_count")) == len(items))
        return [mapping(item) for item in items]


def git(repo, *args):
    try:
        result = subprocess.run(["git", "--no-replace-objects", *args], cwd=repo,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    except OSError:
        raise FullSuite("git-error") from None
    require(result.returncode == 0, "git-error")
    return result.stdout.decode("ascii", errors="replace").split()


def head_with_same_files(repo, merge_commit):
    """Return the pull request head, if the merge-group commit has exactly its files."""
    require(git(repo, "rev-parse", "--verify", "HEAD^{commit}") == [merge_commit], "git-error")
    parents = git(repo, "rev-list", "--parents", "-n", "1", merge_commit)
    require(len(parents) == 3, "git-error")
    head = parents[2]
    # A tree ID covers every path, content and file mode.
    merged_tree = git(repo, "rev-parse", "--verify", f"{merge_commit}^{{tree}}")
    head_tree = git(repo, "rev-parse", "--verify", f"{head}^{{tree}}")
    require(merged_tree == head_tree, "files-differ")
    return head


def pull_request(reader, repository, head):
    pulls = reader.get(f"/repos/{repository}/commits/{head}/pulls?per_page={PAGE_SIZE}", list)
    matches = []
    for pull in map(mapping, pulls):
        state = text(pull.get("state"))
        head_sha = text(mapping(pull.get("head")).get("sha"))
        base_ref = text(mapping(pull.get("base")).get("ref"))
        if state == "open" and head_sha == head and base_ref == BASE_REF:
            matches.append(integer(pull.get("number")))
    require(len(matches) == 1, "binding-pull-request")
    return matches[0]


def require_unmoved_base(reader, repository, number):
    for page in range(1, EVENT_PAGES + 1):
        events = reader.get(
            f"/repos/{repository}/issues/{number}/events?per_page={PAGE_SIZE}&page={page}", list)
        for event in events:
            require(text(mapping(event).get("event")) not in BASE_CHANGE_EVENTS, "base-changed")
        if len(events) < PAGE_SIZE:
            return
    raise FullSuite("api-error")


def earlier_run(reader, repository, head, event):
    """Return (id, attempt) of the newest run for the event, when every such run on the commit passed."""
    runs = reader.counted(
        f"/repos/{repository}/actions/workflows/{WORKFLOW_FILE}/runs"
        f"?event={event}&head_sha={head}&per_page={PAGE_SIZE}", "workflow_runs")
    require(bool(runs), "no-earlier-run")
    for run in runs:
        identity = (text(run.get("head_sha")), text(run.get("event")), text(run.get("path")),
                    text(mapping(run.get("repository")).get("full_name")))
        require(identity == (head, event, WORKFLOW_PATH, repository), "earlier-run-unexpected")
    for run in runs:
        # The conclusion of an unfinished run is null.
        require((run.get("status"), run.get("conclusion")) == ("completed", "success"),
                "earlier-run-not-passed")
    selected = max(runs, key=lambda run: integer(run.get("id")))
    return integer(selected.get("id")), integer(selected.get("run_attempt"))


def run_jobs(reader, repository, run_id):
    """Return the jobs of the run, when every expected job is listed."""
    jobs = reader.counted(
        f"/repos/{repository}/actions/runs/{run_id}/jobs?filter=latest&per_page={PAGE_SIZE}", "jobs")
    names = {text(job.get("name")) for job in jobs}
    require(names.issuperset(REQUIRED_JOBS) and any(name.startswith(TEST_JOB_PREFIX) for name in names),
            "earlier-jobs-not-passed")
    return jobs


def all_passed(jobs):
    return all(job.get("conclusion") == "success" for job in jobs)


def require_passed_jobs(reader, repository, run_id):
    """A successful run may have skipped its heavy jobs, so check each job."""
    require(all_passed(run_jobs(reader, repository, run_id)), "earlier-jobs-not-passed")


def require_passed_or_reused_jobs(reader, repository, run_id):
    """Accept a merge-group run that passed every job, or that itself reused a pull request run.

    A docs-only run also skips the heavy jobs, but it skips Build-file gate too, so it has neither shape.
    """
    jobs = run_jobs(reader, repository, run_id)
    if all_passed(jobs):
        return
    for job in jobs:
        skipped = job["name"] in REUSED_SKIPPED_JOBS or job["name"].startswith(TEST_JOB_PREFIX)
        require(job.get("conclusion") == ("skipped" if skipped else "success"), "earlier-jobs-not-passed")
    conclusions = []
    for job in jobs:
        if job["name"] == REUSED_STEP_JOB:
            steps = job.get("steps")
            require(isinstance(steps, list))
            conclusions += [step.get("conclusion") for step in map(mapping, steps)
                            if text(step.get("name")) == REUSED_STEP]
    require(conclusions == ["success"], "earlier-jobs-not-passed")


def find_reusable_run(repo, repository, merge_commit, reader_factory):
    head = head_with_same_files(repo, merge_commit)
    reader = reader_factory()
    number = pull_request(reader, repository, head)
    require_unmoved_base(reader, repository, number)
    run_id, attempt = earlier_run(reader, repository, head, EVENT)
    require_passed_jobs(reader, repository, run_id)
    return run_id, attempt, number, head


def find_queue_run(repo, repository, commit, reader_factory):
    """Return (id, attempt) of the passed merge-group run on exactly the pushed commit."""
    require(git(repo, "rev-parse", "--verify", "HEAD^{commit}") == [commit], "git-error")
    reader = reader_factory()
    run_id, attempt = earlier_run(reader, repository, commit, "merge_group")
    require_passed_or_reused_jobs(reader, repository, run_id)
    return run_id, attempt


def environment(env, name, pattern):
    value = env.get(name, "")
    if not pattern.match(value):
        raise UsageError(f"{name} is missing or malformed")
    return value


def run_url(env, repository, run_id):
    server = env.get("GITHUB_SERVER_URL", "https://github.com").rstrip("/")
    return f"{server}/{repository}/actions/runs/{run_id}"


def append(path, line):
    with open(path, "a", encoding="utf-8") as stream:
        stream.write(line + "\n")


def decide(args, env, clock=time.monotonic):
    event = env.get("GITHUB_EVENT_NAME")
    if event not in ("merge_group", "push"):
        raise UsageError("GITHUB_EVENT_NAME must be merge_group or push")
    repository = environment(env, "GITHUB_REPOSITORY", REPOSITORY)
    commit = environment(env, "GITHUB_SHA", SHA)
    token = env.get("GH_TOKEN")
    if not token:
        raise UsageError("GH_TOKEN is missing")
    api = env.get("GITHUB_API_URL", "https://api.github.com")

    def reader():
        return Reader(api, token, clock)

    try:
        if event == "push":
            run_id, attempt = find_queue_run(args.repo, repository, commit, reader)
            source = f"event=merge_group commit={commit}"
        else:
            run_id, attempt, number, head = find_reusable_run(args.repo, repository, commit, reader)
            source = f"pr={number} head={head}"
    except FullSuite as reason:
        line, output = f"{PREFIX}RUN reason={reason}", "reused_run_id="
    else:
        line = f"{PREFIX}SKIP run={run_id} attempt={attempt} {source} url={run_url(env, repository, run_id)}"
        output = f"reused_run_id={run_id}"
    print(line, flush=True)
    append(args.step_summary, line)
    # Written last, so that a crash leaves no output and the full suite runs.
    append(args.github_output, output)
    return 0


def check_jobs(args, env):
    source = {"push": "merge-group run", "merge_group": "pull request run"}.get(env.get("GITHUB_EVENT_NAME"))
    if not source:
        raise UsageError("GITHUB_EVENT_NAME must be merge_group or push")
    repository = environment(env, "GITHUB_REPOSITORY", REPOSITORY)
    if not RUN_ID.match(args.run_id):
        raise UsageError("--run-id must be a positive integer")
    results = {}
    for item in args.results:
        job, separator, result = item.partition("=")
        if not separator or job not in REUSED_RESULTS or job in results:
            raise UsageError(f"unknown, repeated or malformed job result: {item!r}")
        results[job] = result
    missing = [job for job in REUSED_RESULTS if job not in results]
    if missing:
        raise UsageError(f"missing job result: {', '.join(missing)}")
    failed = False
    for job, expected in REUSED_RESULTS.items():
        if results[job] != expected:
            print(f"{PREFIX}job-result: {job} is '{results[job]}', expected '{expected}'", file=sys.stderr)
            failed = True
    if failed:
        return 1
    line = f"{PREFIX}heavy tests skipped; relied on {source} {run_url(env, repository, args.run_id)}"
    print(line)
    append(args.step_summary, line)
    return 0


def parse(argv):
    parser = Parser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("decide")
    command.add_argument("--repo", default=".")
    command.add_argument("--github-output", required=True)
    command.add_argument("--step-summary", required=True)
    command = commands.add_parser("check-jobs")
    command.add_argument("--run-id", required=True)
    command.add_argument("--step-summary", required=True)
    command.add_argument("results", nargs="*")
    return parser.parse_args(argv)


def main(argv=None):
    try:
        args = parse(argv)
        return decide(args, os.environ) if args.command == "decide" else check_jobs(args, os.environ)
    except UsageError as error:
        print(f"{PREFIX}error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
