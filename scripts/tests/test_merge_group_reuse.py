"""Exercise the merge-group reuse script with a real git repository and a local stand-in for GitHub."""

import contextlib
import copy
import http.server
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import tempfile
import textwrap
import threading
import unittest


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "merge-group-reuse.py"
WORKFLOW = ROOT / ".github/workflows/dotnet-verification.yml"
SPEC = importlib.util.spec_from_file_location("merge_group_reuse", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

REPOSITORY = "o/r"
JOB_NAMES = MODULE.REQUIRED_JOBS + (".NET tests (A)",)


class Server:
    """Answer the four reads from `self.routes`, keyed by pulls, events, runs and jobs."""

    def __init__(self):
        self.routes = {}
        self.requests = []
        server = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                server.requests.append(self.path)
                key = next((name for name in ("pulls", "events", "runs", "jobs")
                            if re.search(rf"/{name}\?", self.path)), None)
                answer = server.routes[key]
                if callable(answer):
                    answer = answer(self.path)
                status, body, length = 200, answer, None
                if isinstance(answer, tuple):
                    status, body, length = answer
                raw = body if isinstance(body, bytes) else json.dumps(body).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Length", str(len(raw) if length is None else length))
                self.end_headers()
                self.wfile.write(raw)

        self.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.httpd.server_address[1]}"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()


class GitWorld(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.temp = Path(temp.name)
        self.repo = self.temp / "repo"
        self.repo.mkdir()
        self.output = self.temp / "output.txt"
        self.summary = self.temp / "summary.txt"
        self.git("init", "-b", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.git("config", "core.fileMode", "true")
        self.write("seed.txt", "seed\n")
        self.base = self.commit("seed")
        self.write("change.txt", "change\n")
        self.head = self.commit("head")
        self.merge = self.commit_tree(self.head, self.base, self.head)
        self.server = Server()
        self.addCleanup(self.server.close)
        self.pull = {"number": 7, "state": "open", "head": {"sha": self.head}, "base": {"ref": "main"}}
        self.run_entry = {"id": 100, "run_attempt": 1, "head_sha": self.head, "event": "pull_request",
                          "path": ".github/workflows/dotnet-verification.yml",
                          "repository": {"full_name": REPOSITORY}, "status": "completed",
                          "conclusion": "success"}
        self.jobs = [{"name": name, "conclusion": "success"} for name in JOB_NAMES]
        self.server.routes = {
            "pulls": [self.pull],
            "events": [],
            "runs": {"total_count": 1, "workflow_runs": [self.run_entry]},
            "jobs": {"total_count": len(self.jobs), "jobs": self.jobs},
        }

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.repo, check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout.strip()

    def write(self, path, content):
        (self.repo / path).write_text(content, encoding="utf-8")

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-m", message)
        return self.git("rev-parse", "HEAD")

    def commit_tree(self, tree_of, *parents):
        """Create a commit with the tree of `tree_of`, check it out and return it."""
        args = ["commit-tree", f"{tree_of}^{{tree}}", "-m", "group"]
        for parent in parents:
            args += ["-p", parent]
        commit = self.git(*args)
        self.git("checkout", "--quiet", "--detach", commit)
        return commit

    def environment(self, **changes):
        env = dict(os.environ)
        env.update({"GITHUB_EVENT_NAME": "merge_group", "GITHUB_REPOSITORY": REPOSITORY,
                    "GITHUB_SHA": self.merge, "GH_TOKEN": "secret-token",
                    "GITHUB_API_URL": self.server.url, "GITHUB_SERVER_URL": "https://github.com",
                    "NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1"})
        env.update(changes)
        return {key: value for key, value in env.items() if value is not None}

    def script(self, *args, **changes):
        self.output.write_text("", encoding="utf-8")
        self.summary.write_text("", encoding="utf-8")
        return subprocess.run([sys.executable, "-I", str(SCRIPT), *args], env=self.environment(**changes),
                              text=True, capture_output=True, check=False, timeout=60)

    def decide(self, **changes):
        self.server.requests.clear()
        return self.script("decide", "--repo", str(self.repo), "--github-output", str(self.output),
                           "--step-summary", str(self.summary), **changes)

    def assert_run(self, result, reason):
        self.assertEqual((result.returncode, result.stdout, result.stderr),
                         (0, f"merge-group-reuse: RUN reason={reason}\n", ""))
        self.assertEqual(self.output.read_text(encoding="utf-8"), "reused_run_id=\n")
        self.assertEqual(self.summary.read_text(encoding="utf-8"), result.stdout)

    def assert_skip(self, result, run_id):
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"merge-group-reuse: SKIP run={run_id} ", result.stdout)
        self.assertEqual(self.output.read_text(encoding="utf-8"), f"reused_run_id={run_id}\n")


class DecideTests(GitWorld):
    def test_t1_valid_world_is_reused(self):
        result = self.decide()
        line = (f"merge-group-reuse: SKIP run=100 attempt=1 pr=7 head={self.head} "
                "url=https://github.com/o/r/actions/runs/100\n")
        self.assertEqual((result.returncode, result.stdout), (0, line), result.stderr)
        self.assertEqual(self.output.read_text(encoding="utf-8"), "reused_run_id=100\n")
        self.assertEqual(self.summary.read_text(encoding="utf-8"), line)
        self.assertEqual(self.server.requests, [
            f"/repos/o/r/commits/{self.head}/pulls?per_page=100",
            "/repos/o/r/issues/7/events?per_page=100&page=1",
            "/repos/o/r/actions/workflows/dotnet-verification.yml/runs"
            f"?event=pull_request&head_sha={self.head}&per_page=100",
            "/repos/o/r/actions/runs/100/jobs?filter=latest&per_page=100",
        ])

    def test_t2_file_added_by_main_runs_the_suite(self):
        self.git("checkout", "--quiet", "--detach", self.base)
        self.write("main-only.txt", "main\n")
        moved_main = self.commit("main moves")
        self.git("merge", "--quiet", "--no-ff", "-m", "group", self.head)
        self.merge = self.git("rev-parse", "HEAD")
        self.assertEqual(self.git("rev-list", "--parents", "-n", "1", self.merge).split()[1:],
                         [moved_main, self.head])
        self.assert_run(self.decide(), "files-differ")
        self.assertEqual(self.server.requests, [])

    def test_t3_mode_only_difference_runs_the_suite(self):
        self.git("checkout", "--quiet", "--detach", self.head)
        self.git("update-index", "--chmod=+x", "change.txt")
        self.git("commit", "-m", "mode")
        executable = self.git("rev-parse", "HEAD")
        self.git("reset", "--quiet", "--hard", self.head)
        self.merge = self.commit_tree(executable, self.base, self.head)
        self.assertIn(":100644 100755 ", self.git("diff", "--raw", self.head, self.merge))
        self.assert_run(self.decide(), "files-differ")
        self.assertEqual(self.server.requests, [])

    def test_t4_unexpected_commit_is_a_git_error(self):
        other = self.commit_tree(self.base, self.base)
        for parents in ((self.head,), (self.base, self.head, other)):
            with self.subTest(parents=len(parents)):
                self.merge = self.commit_tree(self.head, *parents)
                self.assert_run(self.decide(), "git-error")
                self.assertEqual(self.server.requests, [])
        self.merge = self.commit_tree(self.head, self.base, self.head)
        self.git("checkout", "--quiet", "--detach", self.head)
        self.assert_run(self.decide(), "git-error")
        self.assertEqual(self.server.requests, [])
        self.assert_run(self.decide(GITHUB_SHA="f" * 40), "git-error")

    def test_t5_binding(self):
        cases = {
            "none": [],
            "closed": [{**self.pull, "state": "closed"}],
            "other base": [{**self.pull, "base": {"ref": "other"}}],
            "other head": [{**self.pull, "head": {"sha": "f" * 40}}],
            "two": [self.pull, {**self.pull, "number": 8}],
        }
        for name, pulls in cases.items():
            with self.subTest(name):
                self.server.routes["pulls"] = pulls
                self.assert_run(self.decide(), "binding-pull-request")

    def test_t6_moved_base(self):
        for event in ("base_ref_changed", "automatic_base_change_succeeded"):
            with self.subTest(event):
                self.server.routes["events"] = [{"event": event}]
                self.assert_run(self.decide(), "base-changed")
        labeled = [{"event": "labeled"}] * 100
        self.server.routes["events"] = lambda path: (
            labeled if path.endswith("&page=1") else [{"event": "base_ref_changed"}])
        self.assert_run(self.decide(), "base-changed")

    def test_t7_other_events_do_not_block(self):
        self.server.routes["events"] = [{"event": "labeled"}, {"event": "added_to_merge_queue"}]
        self.assert_skip(self.decide(), 100)

    def test_t8_no_earlier_run(self):
        self.server.routes["runs"] = {"total_count": 0, "workflow_runs": []}
        self.assert_run(self.decide(), "no-earlier-run")

    def test_t9_unfinished_or_failed_run(self):
        cases = [("completed", value) for value in ("failure", "cancelled", "skipped", "timed_out")]
        cases += [("in_progress", None), ("queued", None)]
        for status, conclusion in cases:
            with self.subTest(status=status, conclusion=conclusion):
                self.run_entry.update(status=status, conclusion=conclusion)
                self.assert_run(self.decide(), "earlier-run-not-passed")

    def test_t10_every_run_on_the_head_must_pass(self):
        for first, second in (("success", "failure"), ("failure", "success"), ("success", "success")):
            with self.subTest(first=first, second=second):
                runs = [{**self.run_entry, "conclusion": first},
                        {**self.run_entry, "id": 101, "conclusion": second}]
                self.server.routes["runs"] = {"total_count": 2, "workflow_runs": runs}
                if first == second:
                    self.assert_skip(self.decide(), 101)
                else:
                    self.assert_run(self.decide(), "earlier-run-not-passed")

    def test_t11_run_from_another_source(self):
        changes = {
            "head_sha": "f" * 40,
            "event": "push",
            "path": ".github/workflows/other.yml",
            "repository": {"full_name": "x/r"},
        }
        for field, value in changes.items():
            with self.subTest(field):
                run = {**self.run_entry, "name": ".NET verification", field: value}
                self.server.routes["runs"] = {"total_count": 1, "workflow_runs": [run]}
                self.assert_run(self.decide(), "earlier-run-unexpected")

    def test_t12_docs_only_shaped_run(self):
        heavy = ("Terraform verification", "Worker image smoke", "Build-file gate", ".NET tests (A)")
        for job in self.jobs:
            if job["name"] in heavy:
                job["conclusion"] = "skipped"
        self.assert_run(self.decide(), "earlier-jobs-not-passed")

    def test_t13_missing_or_failed_job(self):
        cases = {f"without {name}": [job for job in self.jobs if job["name"] != name] for name in JOB_NAMES}
        cases["extra failure"] = self.jobs + [{"name": "Another job", "conclusion": "failure"}]
        for name, jobs in cases.items():
            with self.subTest(name):
                self.server.routes["jobs"] = {"total_count": len(jobs), "jobs": jobs}
                self.assert_run(self.decide(), "earlier-jobs-not-passed")

    def test_t14_unreadable_answers(self):
        valid = copy.deepcopy(self.server.routes)
        for route, body in valid.items():
            wrong_type = [] if isinstance(body, dict) else {}
            answers = {str(status): (status, body, None) for status in (403, 404, 500)}
            answers.update({"not JSON": b"<html>", "wrong type": wrong_type,
                            "cut short": (200, body, len(json.dumps(body)) + 10),
                            "wrong item": [1] if isinstance(body, list) else
                            {**body, ("jobs" if route == "jobs" else "workflow_runs"): [1]}})
            if isinstance(body, dict):
                answers["partial list"] = {**body, "total_count": body["total_count"] + 1}
            for name, answer in answers.items():
                with self.subTest(route=route, answer=name):
                    self.server.routes = {**valid, route: answer}
                    self.assert_run(self.decide(), "api-error")

    def test_t15_refused_connection_and_page_limit(self):
        with socket.socket() as unused:
            unused.bind(("127.0.0.1", 0))
            url = f"http://127.0.0.1:{unused.getsockname()[1]}"
        self.assert_run(self.decide(GITHUB_API_URL=url), "api-error")
        self.server.routes["events"] = [{"event": "labeled"}] * 100
        self.assert_run(self.decide(), "api-error")
        self.assertEqual(sum("/events?" in path for path in self.server.requests), 50)

    def test_t15_total_deadline(self):
        args = MODULE.parse(["decide", "--repo", str(self.repo), "--github-output", str(self.output),
                             "--step-summary", str(self.summary)])
        for expired_after in (1, 2, 3):
            with self.subTest(expired_after=expired_after):
                self.output.write_text("", encoding="utf-8")
                self.summary.write_text("", encoding="utf-8")
                self.server.requests.clear()
                # The clock jumps past the deadline once the server has seen `expired_after` requests.
                clock = lambda: 1000.0 if len(self.server.requests) >= expired_after else 0.0
                printed = io.StringIO()
                with contextlib.redirect_stdout(printed):
                    self.assertEqual(MODULE.decide(args, self.environment(), clock), 0)
                self.assertEqual(printed.getvalue(), "merge-group-reuse: RUN reason=api-error\n")
                self.assertEqual(len(self.server.requests), expired_after)

    def test_t16_usage_errors(self):
        cases = [{"GITHUB_EVENT_NAME": value} for value in ("pull_request", "workflow_dispatch", None)]
        cases += [{"GH_TOKEN": None}, {"GITHUB_SHA": "abc"}, {"GITHUB_REPOSITORY": None}]
        for changes in cases:
            with self.subTest(changes=changes):
                result = self.decide(**changes)
                self.assertEqual(result.returncode, 2)
                self.assertTrue(result.stderr.startswith("merge-group-reuse: error: "), result.stderr)
                self.assertEqual(self.output.read_text(encoding="utf-8"), "")
        result = self.script("decide")
        self.assertEqual(result.returncode, 2)
        self.assertTrue(result.stderr.startswith("merge-group-reuse: error: "), result.stderr)


class CheckJobsTests(GitWorld):
    VALID = {"dotnet-tests": "skipped", "worker-images": "skipped",
             "build-file-gate": "success", "mutation-qualification": "success"}

    def check(self, results=None, run_id="100", extra=(), **changes):
        results = self.VALID if results is None else results
        return self.script("check-jobs", "--run-id", run_id, "--step-summary", str(self.summary),
                           *[f"{job}={value}" for job, value in results.items()], *extra, **changes)

    def test_t17_required_results_pass(self):
        result = self.check()
        line = ("merge-group-reuse: heavy tests skipped; relied on pull request run "
                "https://github.com/o/r/actions/runs/100\n")
        self.assertEqual((result.returncode, result.stdout), (0, line), result.stderr)
        self.assertEqual(self.summary.read_text(encoding="utf-8"), line)

    def test_t18_other_results_and_usage_errors(self):
        for job, expected in self.VALID.items():
            other = "success" if expected == "skipped" else "skipped"
            for actual in ("failure", "cancelled", other):
                with self.subTest(job=job, actual=actual):
                    result = self.check({**self.VALID, job: actual})
                    self.assertEqual(result.returncode, 1)
                    self.assertEqual(result.stderr,
                                     f"merge-group-reuse: job-result: {job} is '{actual}', expected '{expected}'\n")
                    self.assertEqual(self.summary.read_text(encoding="utf-8"), "")
        missing = {job: value for job, value in self.VALID.items() if job != "worker-images"}
        errors = {
            "missing": lambda: self.check(missing),
            "repeated": lambda: self.check(extra=("worker-images=skipped",)),
            "unknown": lambda: self.check(extra=("other=success",)),
            "run id 0": lambda: self.check(run_id="0"),
            "run id empty": lambda: self.check(run_id=""),
            "no repository": lambda: self.check(GITHUB_REPOSITORY=None),
        }
        for name, call in errors.items():
            with self.subTest(name):
                result = call()
                self.assertEqual(result.returncode, 2)
                self.assertTrue(result.stderr.startswith("merge-group-reuse: error: "), result.stderr)


# GitHub lists a skipped matrix job once, under its unexpanded name.
SKIPPED_TESTS = ".NET tests (${{ matrix.unit }})"
HEAVY = ("Worker image smoke", "Terraform verification", SKIPPED_TESTS)


def reused_shape(jobs, step="success"):
    """The jobs of a merge-group run that reused a pull request run."""
    jobs = copy.deepcopy(jobs)
    for job in jobs:
        if job["name"].startswith(".NET tests ("):
            job["name"] = SKIPPED_TESTS
        if job["name"] in HEAVY:
            job["conclusion"] = "skipped"
        if job["name"] == ".NET verification":
            job["steps"] = [{"name": "Set up job", "conclusion": "success"},
                            {"name": "Check gate jobs on a reused run", "conclusion": step}]
    return jobs


def docs_only_shape(jobs):
    jobs = reused_shape(jobs, step="skipped")
    for job in jobs:
        if job["name"] == "Build-file gate":
            job["conclusion"] = "skipped"
    return jobs


class PushDecideTests(GitWorld):
    def setUp(self):
        super().setUp()
        self.run_entry.update(head_sha=self.merge, event="merge_group")

    def push(self, **changes):
        return self.decide(GITHUB_EVENT_NAME="push", **changes)

    def set_jobs(self, jobs):
        self.server.routes["jobs"] = {"total_count": len(jobs), "jobs": jobs}

    def set_runs(self, *runs):
        self.server.routes["runs"] = {"total_count": len(runs), "workflow_runs": list(runs)}

    def test_p1_passed_queue_run_is_reused(self):
        result = self.push()
        line = (f"merge-group-reuse: SKIP run=100 attempt=1 event=merge_group commit={self.merge} "
                "url=https://github.com/o/r/actions/runs/100\n")
        self.assertEqual((result.returncode, result.stdout), (0, line), result.stderr)
        self.assertEqual(self.output.read_text(encoding="utf-8"), "reused_run_id=100\n")
        self.assertEqual(self.summary.read_text(encoding="utf-8"), line)
        self.assertEqual(self.server.requests, [
            "/repos/o/r/actions/workflows/dotnet-verification.yml/runs"
            f"?event=merge_group&head_sha={self.merge}&per_page=100",
            "/repos/o/r/actions/runs/100/jobs?filter=latest&per_page=100",
        ])

    def test_p2_commit_must_be_checked_out_with_any_parent_count(self):
        for parents in ((self.base,), (self.base, self.head)):
            with self.subTest(parents=len(parents)):
                commit = self.commit_tree(self.head, *parents)
                self.run_entry["head_sha"] = commit
                self.assert_skip(self.push(GITHUB_SHA=commit), 100)
        self.assert_run(self.push(GITHUB_SHA="f" * 40), "git-error")
        self.assertEqual(self.server.requests, [])

    def test_p3_no_queue_run(self):
        self.set_runs()
        self.assert_run(self.push(), "no-earlier-run")

    def test_p4_unfinished_or_failed_run(self):
        cases = [("completed", value) for value in ("failure", "cancelled", "skipped", "timed_out")]
        cases += [("in_progress", None), ("queued", None)]
        for status, conclusion in cases:
            with self.subTest(status=status, conclusion=conclusion):
                self.run_entry.update(status=status, conclusion=conclusion)
                self.assert_run(self.push(), "earlier-run-not-passed")

    def test_p5_every_queue_run_must_pass(self):
        for first, second in (("success", "failure"), ("failure", "success"), ("success", "success")):
            with self.subTest(first=first, second=second):
                self.set_runs({**self.run_entry, "conclusion": first},
                              {**self.run_entry, "id": 101, "conclusion": second})
                if first == second:
                    self.assert_skip(self.push(), 101)
                else:
                    self.assert_run(self.push(), "earlier-run-not-passed")

    def test_p6_run_from_another_source(self):
        changes = {"head_sha": "f" * 40, "event": "pull_request", "path": ".github/workflows/other.yml",
                   "repository": {"full_name": "x/r"}}
        for field, value in changes.items():
            with self.subTest(field):
                self.set_runs({**self.run_entry, "name": ".NET verification", field: value})
                self.assert_run(self.push(), "earlier-run-unexpected")

    def test_p7_queue_run_that_reused_a_pull_request_run(self):
        jobs = reused_shape(self.jobs)
        for extra in ([], [{"name": ".NET tests (B)", "conclusion": "skipped"}]):
            with self.subTest(extra=len(extra)):
                self.set_jobs(jobs + extra)
                self.assert_skip(self.push(), 100)

    def test_p8_other_job_shapes(self):
        valid = reused_shape(self.jobs)
        step = {"name": "Check gate jobs on a reused run", "conclusion": "success"}

        def changed(name, conclusion):
            return [{**job, "conclusion": conclusion} if job["name"] == name else job for job in valid]

        def with_steps(steps):
            return [{**job, "steps": steps[job["name"]]} if job["name"] in steps else job for job in valid]

        cases = {
            "docs only": docs_only_shape(self.jobs),
            "step skipped": reused_shape(self.jobs, step="skipped"),
            "step failed": reused_shape(self.jobs, step="failure"),
            "step absent": with_steps({".NET verification": []}),
            "step twice": with_steps({".NET verification": [step, step]}),
            "step in another job": with_steps({".NET verification": [], "Lifecycle verification": [step]}),
            "no test job": [job for job in valid if not job["name"].startswith(".NET tests (")],
            "extra skipped": valid + [{"name": "Another job", "conclusion": "skipped"}],
            "full with failure": self.jobs + [{"name": "Another job", "conclusion": "failure"}],
        }
        for name in HEAVY:
            cases[f"{name} success"] = changed(name, "success")
        for name in MODULE.REQUIRED_JOBS:
            cases[f"without {name}"] = [job for job in valid if job["name"] != name]
            if name not in HEAVY:
                cases[f"{name} skipped"] = changed(name, "skipped")
                cases[f"{name} failed"] = changed(name, "failure")
        for name, jobs in cases.items():
            with self.subTest(name):
                self.set_jobs(jobs)
                self.assert_run(self.push(), "earlier-jobs-not-passed")

    def test_p9_unreadable_answers(self):
        valid = copy.deepcopy(self.server.routes)
        for route in ("runs", "jobs"):
            body = valid[route]
            answers = {str(status): (status, body, None) for status in (403, 404, 500)}
            answers.update({"not JSON": b"<html>", "wrong type": [],
                            "partial list": {**body, "total_count": body["total_count"] + 1}})
            for name, answer in answers.items():
                with self.subTest(route=route, answer=name):
                    self.server.routes = {**valid, route: answer}
                    self.assert_run(self.push(), "api-error")
        self.server.routes = valid
        steps = {"absent": None, "not a list": {}, "holds a number": [1],
                 "no name": [{"conclusion": "success"}]}
        for name, value in steps.items():
            with self.subTest(steps=name):
                jobs = reused_shape(self.jobs)
                for job in jobs:
                    if job["name"] == ".NET verification":
                        del job["steps"]
                        if value is not None:
                            job["steps"] = value
                self.set_jobs(jobs)
                self.assert_run(self.push(), "api-error")
        with socket.socket() as unused:
            unused.bind(("127.0.0.1", 0))
            url = f"http://127.0.0.1:{unused.getsockname()[1]}"
        self.assert_run(self.push(GITHUB_API_URL=url), "api-error")


class MergeGroupShapeTests(GitWorld):
    def test_p10_merge_group_rejects_a_reused_pull_request_run(self):
        jobs = reused_shape(self.jobs)
        self.server.routes["jobs"] = {"total_count": len(jobs), "jobs": jobs}
        self.assert_run(self.decide(), "earlier-jobs-not-passed")


class PushCheckJobsTests(GitWorld):
    def check(self, results, event):
        return self.script("check-jobs", "--run-id", "100", "--step-summary", str(self.summary),
                           *[f"{job}={value}" for job, value in results.items()], GITHUB_EVENT_NAME=event)

    def test_p11_line_and_event(self):
        result = self.check(CheckJobsTests.VALID, "push")
        line = ("merge-group-reuse: heavy tests skipped; relied on merge-group run "
                "https://github.com/o/r/actions/runs/100\n")
        self.assertEqual((result.returncode, result.stdout), (0, line), result.stderr)
        self.assertEqual(self.summary.read_text(encoding="utf-8"), line)
        for event in ("pull_request", "workflow_dispatch", None):
            with self.subTest(event=event):
                result = self.check(CheckJobsTests.VALID, event)
                self.assertEqual(result.returncode, 2)
                self.assertTrue(result.stderr.startswith("merge-group-reuse: error: "), result.stderr)
        result = self.check({**CheckJobsTests.VALID, "build-file-gate": "failure"}, "push")
        self.assertEqual((result.returncode, result.stderr),
                         (1, "merge-group-reuse: job-result: build-file-gate is 'failure', expected 'success'\n"))


class WorkflowContractTests(unittest.TestCase):
    REUSED = "needs.scope-gate.outputs.reused_run_id == ''"
    NOT_REUSED = "needs.scope-gate.outputs.reused_run_id != ''"

    def setUp(self):
        self.workflow = WORKFLOW.read_text(encoding="utf-8")
        blocks = re.split(r"(?=^  [a-z][a-z0-9-]*:\s*$)", self.workflow.split("jobs:\n", 1)[1], flags=re.M)
        self.jobs = {block.split(":", 1)[0].strip(): block for block in blocks if block.strip()}

    def steps(self, job):
        parts = re.split(r"(?=^      - name: )", self.jobs[job], flags=re.M)[1:]
        return {part.split("\n", 1)[0].removeprefix("      - name: "): part for part in parts}

    def condition(self, block, indent):
        match = re.search(rf"^{indent}if: (.+)$", block, re.M)
        return match.group(1) if match else None

    def test_t19_decision_step_and_job_output(self):
        scope = self.jobs["scope-gate"]
        self.assertIn("\n    permissions:\n      contents: read\n      actions: read\n"
                      "      pull-requests: read\n    outputs:\n", scope)
        self.assertIn("      reused_run_id: ${{ steps.reuse.outputs.reused_run_id }}\n", scope)
        steps = self.steps("scope-gate")
        self.assertEqual(list(steps)[-1], "Decide merge-group reuse")
        reuse = steps["Decide merge-group reuse"]
        for line in ("id: reuse",
                     "if: ${{ (github.event_name == 'merge_group' || github.event_name == 'push') "
                     "&& steps.classify.outputs.docs_only != 'true' }}",
                     "continue-on-error: true", "  GH_TOKEN: ${{ github.token }}",
                     'run: python3 -I scripts/merge-group-reuse.py decide --github-output "$GITHUB_OUTPUT" '
                     '--step-summary "$GITHUB_STEP_SUMMARY"'):
            self.assertIn(f"        {line}\n", reuse)

    def test_t19_skipped_jobs_and_steps(self):
        heavy = f"${{{{ needs.scope-gate.outputs.docs_only != 'true' && {self.REUSED} }}}}"
        for job in ("dotnet-tests", "worker-images", "terraform-verification"):
            self.assertEqual(self.condition(self.jobs[job], "    "), heavy)
        for name in ("Install pinned offline tools", "Qualify verifier mutation runtime"):
            self.assertTrue(self.condition(self.steps("mutation-qualification")[name], "        ")
                            .endswith(f"&& {self.REUSED} }}}}"))
        aggregate = self.steps("dotnet-verification")
        reports = ("${{ !cancelled() && (needs.scope-gate.result != 'success' || "
                   f"(needs.scope-gate.outputs.docs_only != 'true' && {self.REUSED})) }}}}")
        for name in ("Download verification reports", "Check every test project passed"):
            self.assertEqual(self.condition(aggregate[name], "        "), reports)
        lifecycle = self.steps("lifecycle-verification")
        guarded = ["Check out repository", "Set up pinned .NET SDK", "Install and verify pinned offline tools",
                   "Verify lifecycle with stub commands", "Verify renewable Azure CLI session",
                   "Verify shell, workflows and rendered Kubernetes schemas",
                   "Verify the load generator accepts the rendered chart environment"]
        for name in guarded:
            self.assertTrue(self.condition(lifecycle[name], "        ").endswith(f"&& {self.REUSED} }}}}"), name)

    def test_t19_reused_run_reports(self):
        reused = ("${{ !cancelled() && needs.scope-gate.result == 'success' && "
                  f"needs.scope-gate.outputs.docs_only != 'true' && {self.NOT_REUSED} }}}}")
        aggregate = self.steps("dotnet-verification")
        self.assertEqual(list(aggregate)[-1], "Check gate jobs on a reused run")
        check = aggregate["Check gate jobs on a reused run"]
        self.assertEqual(self.condition(check, "        "), reused)
        self.assertIn("REUSED_RUN_ID: ${{ needs.scope-gate.outputs.reused_run_id }}", check)
        for job in MODULE.REUSED_RESULTS:
            variable = job.upper().replace("-", "_") + "_RESULT"
            self.assertIn(f"{variable}: ${{{{ needs.{job}.result }}}}", check)
            self.assertIn(f'"{job}=${variable}"', check)
        self.assertIn("python3 -I scripts/merge-group-reuse.py check-jobs", check)
        lifecycle = self.steps("lifecycle-verification")
        self.assertEqual(list(lifecycle)[-1], "Report reused lifecycle run")
        report = lifecycle["Report reused lifecycle run"]
        self.assertEqual(self.condition(report, "        "), reused.replace("!cancelled() && ", ""))
        self.assertIn("Lifecycle verification skipped; relied on pull request run $RUN_URL", report)
        self.assertIn('>> "$GITHUB_STEP_SUMMARY"', report)
        names = list(aggregate)
        self.assertEqual(names[names.index("Test the docs skip gate") + 1], "Test the merge-group reuse decision")
        unit = aggregate["Test the merge-group reuse decision"]
        self.assertIsNone(self.condition(unit, "        "))
        self.assertIn("unittest discover -s scripts/tests -p test_merge_group_reuse.py -v", unit)

    def test_p12_push_reuse_wiring(self):
        reuse = self.steps("scope-gate")["Decide merge-group reuse"]
        self.assertEqual(self.condition(reuse, "        "),
                         "${{ (github.event_name == 'merge_group' || github.event_name == 'push') "
                         "&& steps.classify.outputs.docs_only != 'true' }}")
        self.assertIn(MODULE.REUSED_STEP, self.steps("dotnet-verification"))
        self.assertIn(f"\n    name: {MODULE.REUSED_STEP_JOB}\n", self.jobs["dotnet-verification"])
        names = [re.search(r"^    name: (.+)$", block, re.M).group(1) for block in self.jobs.values()
                 if "reused_run_id" in (self.condition(block.split("\n    steps:\n", 1)[0], "    ") or "")]
        matrix = [name for name in names if name.startswith(MODULE.TEST_JOB_PREFIX)]
        self.assertEqual(len(matrix), 1)
        self.assertEqual(sorted(set(names) - set(matrix)), sorted(MODULE.REUSED_SKIPPED_JOBS))

        report = self.steps("lifecycle-verification")["Report reused lifecycle run"]
        shell = textwrap.dedent(report.split("        run: |\n", 1)[1])
        for event, source in (("push", "merge-group run"), ("merge_group", "pull request run")):
            with self.subTest(event=event), tempfile.TemporaryDirectory() as temp:
                summary = Path(temp) / "summary.txt"
                env = {**os.environ, "GITHUB_EVENT_NAME": event, "RUN_URL": "https://example/runs/1",
                       "GITHUB_STEP_SUMMARY": str(summary)}
                result = subprocess.run(["bash", "-e", "-c", shell], env=env, text=True,
                                        capture_output=True, check=False, timeout=60)
                line = f"Lifecycle verification skipped; relied on {source} https://example/runs/1\n"
                self.assertEqual((result.returncode, result.stdout), (0, line), result.stderr)
                self.assertEqual(summary.read_text(encoding="utf-8"), line)

    def test_t19_nothing_else_reads_the_output(self):
        mentions = {(job, name) for job in self.jobs for name, block in self.steps(job).items()
                    if "reused_run_id" in block}
        lifecycle = [name for name in self.steps("lifecycle-verification")
                     if name not in ("Require passing scope gate", "Report docs-only lifecycle skip",
                                     "Upload failed pinned-tool installation log")]
        expected = {("mutation-qualification", "Install pinned offline tools"),
                    ("mutation-qualification", "Qualify verifier mutation runtime"),
                    ("dotnet-verification", "Download verification reports"),
                    ("dotnet-verification", "Check every test project passed"),
                    ("dotnet-verification", "Check gate jobs on a reused run")}
        expected |= {("lifecycle-verification", name) for name in lifecycle}
        self.assertEqual(mentions, expected)
        job_level = {job for job, block in self.jobs.items()
                     if "reused_run_id" in block.split("\n    steps:\n", 1)[0]}
        self.assertEqual(job_level, {"scope-gate", "dotnet-tests", "worker-images", "terraform-verification"})

    def test_t20_required_jobs_match_the_workflow(self):
        names = [re.search(r"^    name: (.+)$", block, re.M).group(1) for block in self.jobs.values()]
        matrix = [name for name in names if name.startswith(MODULE.TEST_JOB_PREFIX)]
        self.assertEqual(len(matrix), 1)
        self.assertEqual(sorted(set(names) - set(matrix)), sorted(MODULE.REQUIRED_JOBS))


if __name__ == "__main__":
    unittest.main()
