"""Synthetic history cases; HTTP and clocks never reach real services."""

import contextlib
import datetime as dt
import importlib.util
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock
import urllib.error


SCRIPT = Path(__file__).resolve().parents[1] / "lifecycle" / "dispatch-state.py"
SPEC = importlib.util.spec_from_file_location("dispatch_state", SCRIPT)
dispatch = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(dispatch)
NOW = dt.datetime(2026, 10, 24, 12, tzinfo=dt.timezone.utc)


class FrozenDateTime(dt.datetime):
    @classmethod
    def now(cls, tz=None):
        return NOW


def stamp(seconds_ago):
    return (NOW - dt.timedelta(seconds=seconds_ago)).isoformat()


def run(run_id, *, created=10000, updated=3600, attempt=1, status="completed"):
    return {"id": run_id, "run_attempt": attempt, "status": status,
            "created_at": stamp(created), "updated_at": stamp(updated)}


def page(key, items, total=None, more=False):
    return ({key: items, "total_count": len(items) if total is None else total}, more)


def runs_path(workflow, number=1):
    return f"/actions/workflows/{workflow}/runs?per_page=100&page={number}"


def jobs_path(run_id, attempt=1, number=1):
    return f"/actions/runs/{run_id}/attempts/{attempt}/jobs?per_page=100&page={number}"


class Response(io.BytesIO):
    def __init__(self, document, more):
        super().__init__(document if isinstance(document, bytes) else json.dumps(document).encode())
        self.headers = {"Link": '<https://api.github.com/ignored>; rel="next"'} if more else {}
        self.read_sizes = []

    def read(self, size=-1):
        self.read_sizes.append(size)
        return super().read(size)


class FakeHTTP:
    def __init__(self, replies):
        self.replies = replies
        self.calls = []
        self.responses = []

    def open(self, request, timeout):
        prefix = "https://api.github.com/repos/synthetic/repository"
        if not request.full_url.startswith(prefix):
            raise AssertionError("Unexpected API host/repository")
        path = request.full_url[len(prefix):]
        self.calls.append((path, timeout))
        if path not in self.replies:
            raise AssertionError("Unexpected HTTP request: " + path)
        reply = self.replies[path]
        if isinstance(reply, int):
            raise urllib.error.HTTPError(request.full_url, reply, "synthetic", {}, None)
        response = Response(*reply)
        self.responses.append(response)
        return response


class DispatchStateTests(unittest.TestCase):
    def evaluate(self, replies, expected):
        replies = {runs_path("b10-abrupt-trial.yml"): page("workflow_runs", []),
                   runs_path("archive-smoke.yml"): page("workflow_runs", []),
                   runs_path("configuration-isolation-smoke.yml"): page("workflow_runs", []),
                   runs_path("c18-stop-smoke.yml"): page("workflow_runs", []),
                   runs_path("c06-static-smoke.yml"): page("workflow_runs", []),
                   runs_path("c14-fencing-smoke.yml"): page("workflow_runs", []),
                   runs_path("k02-cpu-smoke.yml"): page("workflow_runs", []),
                   runs_path("k03-memory-smoke.yml"): page("workflow_runs", []),
                   runs_path("k03-producer-smoke.yml"): page("workflow_runs", []),
                   runs_path("k03-heap-cluster-trial.yml"): page("workflow_runs", []),
                   runs_path("scenario-smoke.yml"): page("workflow_runs", []), **replies}
        http = FakeHTTP(replies)
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "github-output"
            capture = io.StringIO()
            with (mock.patch.object(dispatch, "OPENER", http),
                  mock.patch.object(dispatch.dt, "datetime", FrozenDateTime),
                  mock.patch.object(dispatch.time, "monotonic", return_value=100),
                  mock.patch.dict(os.environ, {"GITHUB_REPOSITORY": "synthetic/repository",
                                               "GITHUB_TOKEN": "synthetic-secret-token",
                                               "GITHUB_OUTPUT": str(output)}, clear=True),
                  contextlib.redirect_stdout(capture)):
                self.assertEqual(700, dispatch.Actions("synthetic/repository", "token").deadline)
                self.assertEqual(0, dispatch.main())
            self.assertEqual("idle=" + str(expected[0]).lower() + "\nstop_eligible="
                             + str(expected[1]).lower() + "\n", output.read_text())
        self.assertNotIn("synthetic-secret-token", capture.getvalue())
        self.assertTrue(all(timeout == 60 for _, timeout in http.calls))
        self.assertTrue(all(0 < size <= 65536 for response in http.responses
                            for size in response.read_sizes))
        return http, capture.getvalue()

    def test_local_attempt_clock(self):
        inventories = {
            "scenario.yml": ("resolve", "probe", "full-C0", "full-C3", "batch", "batch-stop"),
            "scenario-smoke.yml": ("resolve", "smoke", "stop"),
            **{name + ".yml": ("smoke", "stop") for name in (
                "c14-fencing-smoke", "k02-cpu-smoke", "k03-memory-smoke",
                "k03-producer-smoke", "k03-heap-cluster-trial")},
        }

        def history(workflow="scenario.yml", age=3600, qualify="failure", authorize="skipped",
                    retry=False, status="completed"):
            def jobs(run_id, attempt, conclusions, end):
                return [{"id": run_id * 1000 + attempt * 10 + index,
                         "run_id": run_id, "run_attempt": attempt, "name": name,
                         "status": "completed", "conclusion": conclusions.get(name, "skipped"),
                         "started_at": stamp(end + 1), "completed_at": stamp(end)}
                        for index, name in enumerate(("Qualify dispatch", "Authorize dispatch",
                                                      *inventories[workflow]))]

            worker = "probe" if workflow == "scenario.yml" else "smoke"
            executed = {"Qualify dispatch": "success", "Authorize dispatch": "success",
                        worker: "failure"}
            if "resolve" in inventories[workflow]:
                executed["resolve"] = "success"
            prior = dict(run(1, created=20000, updated=age), display_title="V2 earlier")
            current = dict(run(1 if retry else 2, updated=1, attempt=2 if retry else 1,
                               status=status), display_title="V2 local")
            local = jobs(current["id"], current["run_attempt"],
                         {"Qualify dispatch": qualify, "Authorize dispatch": authorize}, 1)
            return {
                runs_path("scenario.yml"): page("workflow_runs", []),
                runs_path("cluster-smoke.yml"): page("workflow_runs", []),
                runs_path(workflow): page("workflow_runs", [current] if retry else [current, prior]),
                jobs_path(1): page("jobs", jobs(1, 1, executed, age)),
                jobs_path(current["id"], current["run_attempt"]): page("jobs", local),
            }

        for workflow in inventories:
            for age, eligible in ((3599, False), (3600, True), (3601, True)):
                for qualify, authorize, retry in (
                        ("failure", "skipped", False), ("success", "failure", False),
                        ("cancelled", "skipped", False), ("failure", "skipped", True),
                        ("success", "success", False)):
                    with self.subTest(workflow=workflow, age=age, qualify=qualify,
                                      authorize=authorize, retry=retry):
                        _, logs = self.evaluate(history(workflow, age, qualify, authorize, retry),
                                                (True, eligible))
                        self.assertIn(f'"age_seconds": {float(age)}', logs)

            for status in ("waiting", "in_progress", "unknown", "queued"):
                with self.subTest(workflow=workflow, status=status):
                    idle = status == "queued"
                    self.evaluate(history(workflow, status=status), (idle, idle))
            self.evaluate({**history(workflow), runs_path(workflow): 500}, (False, False))
            replies = history(workflow)
            replies[jobs_path(1)][0]["jobs"][-1].update(
                conclusion="timed_out", started_at=stamp(10), completed_at=stamp(1))
            _, logs = self.evaluate(replies, (True, False))
            self.assertIn('"age_seconds": 1.0', logs)

        replies = history()
        local = replies[jobs_path(2)][0]["jobs"]
        local[3].update(started_at=stamp(1), completed_at=stamp(2))
        for start, eligible in ((2, True), (1, True), (0, False)):
            local[0]["started_at"] = stamp(start)
            _, logs = self.evaluate(replies, (True, eligible))
            if eligible:
                self.assertIn('"age_seconds": 3600.0', logs)

        self.evaluate(history(authorize="success"), (True, False))
        replies = history()
        replies[jobs_path(2)][0]["jobs"][2]["conclusion"] = "failure"
        self.evaluate(replies, (True, False))
        replies = history()
        replies[jobs_path(2)][0]["jobs"][3]["completed_at"] = stamp(5000)
        self.evaluate(replies, (True, True))
        replies = history()
        replies[jobs_path(1)][0]["jobs"][3]["started_at"] = stamp(3599)
        self.evaluate(replies, (True, False))
        for change in ({"id": 0}, {"id": 1010}, {"id": 2010}, {"name": "other"},
                       {"name": "Qualify dispatch"}, {"run_id": 1}, {"run_attempt": True}, {"run_attempt": 2},
                       {"status": "waiting"}, {"conclusion": "unknown"}, {"conclusion": "success"},
                       {"started_at": None}, {"completed_at": None}):
            with self.subTest(change=change):
                replies = history()
                replies[jobs_path(2)][0]["jobs"][3].update(change)
                self.evaluate(replies, (True, False))

        for run_id in (1, 2):
            for index in range(8):
                with self.subTest(future_end=(run_id, index)):
                    replies = history()
                    replies[jobs_path(run_id)][0]["jobs"][index]["completed_at"] = stamp(-1)
                    _, logs = self.evaluate(replies, (True, False))
                    self.assertIn("dispatch_end_unknown", logs)
                    self.assertIn("invalid_timestamp", logs)

        replies = history()
        replies[jobs_path(2)][0]["jobs"][3]["conclusion"] = "success"
        _, logs = self.evaluate(replies, (True, False))
        self.assertIn("inconsistent_admission", logs)
        for workflow in ("scenario.yml", "scenario-smoke.yml"):
            for result in ("failure", "timed_out", "skipped", "cancelled"):
                for worker in inventories[workflow][1:]:
                    with self.subTest(workflow=workflow, resolve=result, worker=worker):
                        replies = history(workflow)
                        jobs = replies[jobs_path(1)][0]["jobs"]
                        jobs[2]["conclusion"] = result
                        for job in jobs[3:]:
                            job["conclusion"] = "success" if job["name"] == worker else "skipped"
                        _, logs = self.evaluate(replies, (True, False))
                        self.assertIn("inconsistent_resolution", logs)

        replies = history()
        jobs = replies[jobs_path(1)][0]["jobs"]
        replies[jobs_path(1)] = page("jobs", jobs + [dict(jobs[-1], id=999, name="extra")])
        _, logs = self.evaluate(replies, (True, False))
        self.assertIn("job_inventory", logs)
        for extra in (None, {"name": []}, {"name": "probe"}):
            replies = history()
            jobs = replies[jobs_path(1)][0]["jobs"]
            jobs.append(None if extra is None else dict(jobs[3], id=999, conclusion="skipped", **extra))
            replies[jobs_path(1)] = page("jobs", jobs)
            _, logs = self.evaluate(replies, (True, False))
            self.assertIn("job_shape", logs)

        replies = history()
        replies[runs_path("scenario.yml")] = page("workflow_runs", [])
        replies[runs_path("cluster-smoke.yml")] = page("workflow_runs", [
            dict(run(1), display_title="V2 legacy")])
        replies[jobs_path(1)] = page("jobs", [{"id": 11, "completed_at": stamp(3600)}])
        self.evaluate(replies, (True, True))

        replies = history(retry=True)
        second = replies[jobs_path(1, 2)][0]["jobs"]
        for job in second[:3]:
            job["conclusion"] = "success"
        second[3].update(conclusion="cancelled", started_at=stamp(5), completed_at=stamp(2))
        _, logs = self.evaluate(replies, (True, False))
        self.assertIn('"age_seconds": 2.0', logs)
        replies = history(retry=True)
        replies[jobs_path(1)] = 404
        _, logs = self.evaluate(replies, (True, False))
        self.assertIn("http_404", logs)
        replies = history(retry=True)
        replies[jobs_path(1, 2)] = page("jobs", replies[jobs_path(1, 2)][0]["jobs"][:-1])
        self.evaluate(replies, (True, False))
        replies = history()
        runs = replies[runs_path("scenario.yml")][0]["workflow_runs"]
        runs.pop()
        replies[runs_path("scenario.yml")] = page("workflow_runs", runs)
        _, logs = self.evaluate(replies, (True, False))
        self.assertIn("no_completion_history", logs)
        runs[0]["display_title"] = "legacy V2 "
        _, logs = self.evaluate(replies, (True, False))
        self.assertIn("missing_v2_marker", logs)

        replies = history(retry=True)
        replies[runs_path("scenario.yml")][0]["workflow_runs"][0]["run_attempt"] = 21
        for attempt in range(3, 22):
            replies[jobs_path(1, attempt)] = page("jobs", [
                dict(job, id=attempt * 10000 + i, run_attempt=attempt)
                for i, job in enumerate(replies[jobs_path(1, 2)][0]["jobs"])])
        http, logs = self.evaluate(replies, (True, False))
        self.assertIn("completed_run_cap", logs)
        self.assertEqual([jobs_path(1, n) for n in range(21, 1, -1)],
                         [path for path, _ in http.calls if "/attempts/" in path])

        replies[runs_path("scenario.yml")][0]["workflow_runs"][0]["run_attempt"] = 20
        replies[jobs_path(1)] = page("jobs", [
            dict(job, id=10000 + i, run_attempt=1)
            for i, job in enumerate(replies[jobs_path(1, 2)][0]["jobs"])])
        replies[runs_path("cluster-smoke.yml")] = page("workflow_runs", [run(2, created=30000)])
        replies[jobs_path(2)] = page("jobs", [{"id": 99, "completed_at": stamp(3600)}])
        http, logs = self.evaluate(replies, (True, False))
        self.assertIn("completed_run_cap", logs)
        self.assertNotIn((jobs_path(2), 60), http.calls)

    def test_latest_completion_3599_seconds_defers_stop(self):
        http, logs = self.evaluate({
            runs_path("scenario.yml"): page("workflow_runs", [run(1, updated=3599)]),
            runs_path("cluster-smoke.yml"): page("workflow_runs", [run(2, status="queued")]),
            jobs_path(1): page("jobs", [{"id": 11, "completed_at": stamp(3599)}]),
        }, (True, False))
        self.assertIn('"age_seconds": 3599.0', logs)
        self.assertEqual(14, len(http.calls))

    def test_old_created_rerun_ends_last_at_3600_seconds_with_job_pagination(self):
        http, logs = self.evaluate({
            runs_path("scenario.yml"): page("workflow_runs", [run(1, created=9000, updated=7200)]),
            runs_path("cluster-smoke.yml"): page("workflow_runs", [
                run(2, created=1000000, updated=3500, attempt=3),
                run(3, created=2000000, updated=2000000)]),
            jobs_path(1): page("jobs", [{"id": 11, "completed_at": stamp(7200)}]),
            jobs_path(2, 3): page("jobs", [{"id": 21, "completed_at": None}], total=2, more=True),
            jobs_path(2, 3, 2): page("jobs", [{"id": 22, "completed_at": stamp(3600)}], total=2),
        }, (True, True))
        self.assertIn('"age_seconds": 3600.0', logs)
        self.assertIn('"run_attempt": 3', logs)
        self.assertEqual(16, len(http.calls))
        self.assertFalse(any("/runs/3/" in path for path, _ in http.calls))

    def test_completed_run_without_completed_jobs_and_absent_workflow_is_idle_only(self):
        _, logs = self.evaluate({
            runs_path("scenario.yml"): page("workflow_runs", [run(1)]),
            runs_path("cluster-smoke.yml"): 404,
            jobs_path(1): page("jobs", [{"id": 11, "completed_at": None}]),
        }, (True, False))
        self.assertIn('"event": "workflow_absent"', logs)
        self.assertIn('"reason": "no_completed_jobs"', logs)

    def test_unknown_run_status_defers_all_cleanup(self):
        http, logs = self.evaluate({
            runs_path("scenario.yml"): page("workflow_runs", [run(1, status="new_api_status")]),
            runs_path("cluster-smoke.yml"): page("workflow_runs", [run(2, status="in_progress")]),
        }, (False, False))
        self.assertEqual(13, len(http.calls))
        self.assertIn('"event": "dispatch_active_or_unknown"', logs)

    def test_run_pagination_cap_cannot_establish_idle(self):
        replies = {
            runs_path("scenario.yml", number): page("workflow_runs",
                [run(index, status="queued") for index in range((number - 1) * 100 + 1, number * 100 + 1)],
                total=301, more=True)
            for number in range(1, 4)
        }
        http, logs = self.evaluate(replies, (False, False))
        self.assertEqual(3, len(http.calls))
        self.assertIn('"reason": "pagination_cap"', logs)

    def test_twenty_completed_attempt_cap_defers_stop_but_preserves_idle(self):
        replies = {
            runs_path("scenario.yml"): page("workflow_runs", [
                run(index, created=10000 + index, updated=100) for index in range(1, 22)]),
            runs_path("cluster-smoke.yml"): page("workflow_runs", []),
            **{jobs_path(index): page("jobs", [{"id": index, "completed_at": stamp(3600)}])
               for index in range(1, 21)},
        }
        http, logs = self.evaluate(replies, (True, False))
        self.assertEqual(33, len(http.calls))
        self.assertIn('"reason": "completed_run_cap"', logs)
        self.assertIn('"inspected": 20', logs)

    def test_oversize_job_response_is_unknown_end_and_never_logs_body(self):
        http, logs = self.evaluate({
            runs_path("scenario.yml"): page("workflow_runs", [run(1)]),
            runs_path("cluster-smoke.yml"): page("workflow_runs", []),
            jobs_path(1): (b"x" * (dispatch.MAX_BYTES + 1), False),
        }, (True, False))
        self.assertIn('"reason": "response_byte_cap"', logs)
        self.assertNotIn("x" * 100, logs)
        self.assertEqual(1, http.responses[-1].read_sizes[-1])

    def test_shared_scenario_active_run_defers_all_cleanup(self):
        http, logs = self.evaluate({
            runs_path("scenario.yml"): page("workflow_runs", [run(3, status="in_progress")]),
            runs_path("cluster-smoke.yml"): page("workflow_runs", []),
        }, (False, False))
        self.assertEqual(("scenario.yml", "cluster-smoke.yml", "b10-abrupt-trial.yml", "archive-smoke.yml", "configuration-isolation-smoke.yml", "c18-stop-smoke.yml", "c06-static-smoke.yml", "c14-fencing-smoke.yml", "k02-cpu-smoke.yml", "k03-memory-smoke.yml", "k03-producer-smoke.yml", "k03-heap-cluster-trial.yml", "scenario-smoke.yml"), dispatch.WORKFLOWS)
        self.assertEqual(13, len(http.calls))
        self.assertIn('"event": "dispatch_active_or_unknown"', logs)


    def test_configuration_isolation_active_defers_all_cleanup(self):
        for status in ("in_progress", "waiting", "unknown_status"):
            with self.subTest(status=status):
                _, logs = self.evaluate({
                    runs_path("scenario.yml"): page("workflow_runs", []),
                    runs_path("cluster-smoke.yml"): page("workflow_runs", []),
                    runs_path("configuration-isolation-smoke.yml"): page("workflow_runs", [run(8, status=status)]),
                }, (False, False))
                self.assertIn('"event": "dispatch_active_or_unknown"', logs)

    def test_abrupt_trial_active_defers_all_cleanup(self):
        for status in ('in_progress', 'waiting', 'unknown_status'):
            with self.subTest(status=status):
                http, logs = self.evaluate({
                    runs_path("scenario.yml"): page("workflow_runs", []),
                    runs_path("cluster-smoke.yml"): page("workflow_runs", []),
                    runs_path("b10-abrupt-trial.yml"): page("workflow_runs", [run(7, status=status)]),
                }, (False, False))
                self.assertEqual(13, len(http.calls))
                self.assertIn('"event": "dispatch_active_or_unknown"', logs)

    def test_abrupt_trial_latest_completion_boundary(self):
        for age, eligible in ((3599, False), (3600, True), (3601, True)):
            with self.subTest(age=age):
                http, logs = self.evaluate({
                    runs_path("scenario.yml"): page("workflow_runs", [run(1, created=20000, updated=7200)]),
                    runs_path("cluster-smoke.yml"): page("workflow_runs", []),
                    runs_path("b10-abrupt-trial.yml"): page("workflow_runs", [run(7, updated=age)]),
                    jobs_path(7): page("jobs", [{"id": 71, "completed_at": stamp(age)}]),
                }, (True, eligible))
                self.assertIn('"age_seconds": ' + str(float(age)), logs)
                self.assertEqual(14, len(http.calls))

    def test_abrupt_trial_unreadable_history_blocks_all_cleanup(self):
        for response in (403, 500, (b'{broken', False), page('workflow_runs', [], total=1)):
            with self.subTest(response=response):
                _, logs = self.evaluate({
                    runs_path("scenario.yml"): page("workflow_runs", []),
                    runs_path("cluster-smoke.yml"): page("workflow_runs", []),
                    runs_path("b10-abrupt-trial.yml"): response,
                }, (False, False))
                self.assertIn('"event": "dispatch_activity_unknown"', logs)

    def test_abrupt_trial_overflow_history_blocks_all_cleanup(self):
        replies = {
            runs_path("scenario.yml"): page("workflow_runs", []),
            runs_path("cluster-smoke.yml"): page("workflow_runs", []),
            **{runs_path("b10-abrupt-trial.yml", number): page("workflow_runs",
                [run(index, status="queued") for index in range((number - 1) * 100 + 1, number * 100 + 1)],
                total=301, more=True) for number in range(1, 4)},
        }
        http, logs = self.evaluate(replies, (False, False))
        self.assertEqual(5, len(http.calls))
        self.assertIn('"reason": "pagination_cap"', logs)

    def test_abrupt_trial_missing_workflow_preserves_known_history_rule(self):
        http, logs = self.evaluate({
            runs_path("scenario.yml"): page("workflow_runs", [run(1)]),
            runs_path("cluster-smoke.yml"): page("workflow_runs", []),
            runs_path("b10-abrupt-trial.yml"): 404,
            jobs_path(1): page("jobs", [{"id": 11, "completed_at": stamp(3600)}]),
        }, (True, True))
        self.assertEqual(14, len(http.calls))
        self.assertIn('"event": "workflow_absent"', logs)

    def test_abrupt_trial_unknown_completion_never_authorizes_stop(self):
        _, logs = self.evaluate({
            runs_path("scenario.yml"): page("workflow_runs", []),
            runs_path("cluster-smoke.yml"): page("workflow_runs", []),
            runs_path("b10-abrupt-trial.yml"): page("workflow_runs", [run(7)]),
            jobs_path(7): page("jobs", [{"id": 71, "completed_at": None}]),
        }, (True, False))
        self.assertIn('"reason": "no_completed_jobs"', logs)

    def test_archive_smoke_activity_and_rerun_completion(self):
        for status in ("in_progress", "waiting", "unknown_status"):
            with self.subTest(status=status):
                _, logs = self.evaluate({
                    runs_path("scenario.yml"): page("workflow_runs", []),
                    runs_path("cluster-smoke.yml"): page("workflow_runs", []),
                    runs_path("archive-smoke.yml"): page("workflow_runs", [run(8, status=status)]),
                }, (False, False))
                self.assertIn('"event": "dispatch_active_or_unknown"', logs)
        for age, eligible in ((3599, False), (3600, True)):
            with self.subTest(age=age):
                http, logs = self.evaluate({
                    runs_path("scenario.yml"): page("workflow_runs", [run(1, created=20000, updated=7200)]),
                    runs_path("cluster-smoke.yml"): page("workflow_runs", []),
                    runs_path("archive-smoke.yml"): page("workflow_runs", [run(8, created=100000, updated=age, attempt=3)]),
                    jobs_path(1): page("jobs", [{"id": 11, "completed_at": stamp(7200)}]),
                    jobs_path(8, 3): page("jobs", [{"id": 81, "completed_at": stamp(age)}]),
                }, (True, eligible))
                self.assertEqual(15, len(http.calls))
                self.assertIn('"age_seconds": ' + str(float(age)), logs)
                self.assertIn('"run_attempt": 3', logs)

    def test_archive_smoke_absence_and_unreadable_history(self):
        base = {runs_path("scenario.yml"): page("workflow_runs", [run(1)]),
                runs_path("cluster-smoke.yml"): page("workflow_runs", []),
                jobs_path(1): page("jobs", [{"id": 11, "completed_at": stamp(3600)}])}
        _, logs = self.evaluate({**base, runs_path("archive-smoke.yml"): 404}, (True, True))
        self.assertIn('"event": "workflow_absent"', logs)
        for response in (403, 500, (b'{broken', False), page('workflow_runs', [], total=1)):
            with self.subTest(response=response):
                _, logs = self.evaluate({**base, runs_path("archive-smoke.yml"): response}, (False, False))
                self.assertIn('"event": "dispatch_activity_unknown"', logs)

    def test_archive_smoke_truncated_history_blocks_cleanup(self):
        replies = {runs_path("scenario.yml"): page("workflow_runs", []),
                   runs_path("cluster-smoke.yml"): page("workflow_runs", []),
                   **{runs_path("archive-smoke.yml", number): page("workflow_runs",
                       [run(i, status="queued") for i in range((number - 1) * 100 + 1, number * 100 + 1)],
                       total=301, more=True) for number in range(1, 4)}}
        http, logs = self.evaluate(replies, (False, False))
        self.assertEqual(6, len(http.calls))
        self.assertIn('"reason": "pagination_cap"', logs)

    def test_scenario_smoke_active_defers_all_cleanup(self):
        for status in ("in_progress", "waiting", "unknown_status"):
            with self.subTest(status=status):
                http, logs = self.evaluate({
                    runs_path("scenario.yml"): page("workflow_runs", []),
                    runs_path("cluster-smoke.yml"): page("workflow_runs", []),
                    runs_path("scenario-smoke.yml"): page("workflow_runs", [run(9, status=status)]),
                }, (False, False))
                self.assertEqual(13, len(http.calls))
                self.assertIn('"event": "dispatch_active_or_unknown"', logs)


if __name__ == "__main__":
    unittest.main()
