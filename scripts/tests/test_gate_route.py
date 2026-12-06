"""Exercise scripts/gate-route.py against an in-memory fake of GitHub.

No test makes a network call. The gate command is a Python child process that
exits with a chosen status. The expected output is the route line only; the gate
command's own output is not asserted. This file imports only the Python standard
library, because its workflow step runs before the pinned tools are installed.
"""
import importlib.util
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("gate_route", REPO_ROOT / "scripts" / "gate-route.py")
gate_route = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gate_route)

H = "a" * 40
O = "b" * 40
P = "c" * 40
M = "d" * 40
REPOSITORY = "collaborationwithothers/eventhubs-kafka-dotnet"
NUMBER = 7
HARI = {"login": "haripraghash", "id": 32069184, "type": "User"}
BOT = {"login": "haripraghash-bot", "id": 303996504, "type": "User"}
REVIEWS_PATH = f"/repos/{REPOSITORY}/pulls/{NUMBER}/reviews"


def review(user, state, commit=H, review_id=11):
    return {"id": review_id, "user": dict(user), "state": state, "commit_id": commit}


def pull(number=NUMBER, state="open", head=H, base="main"):
    return {"number": number, "state": state, "head": {"sha": head}, "base": {"ref": base}}


class FakeGitHub:
    """Serves the three routes the script reads and records every request."""

    def __init__(self, parents=(P, H), pulls=None, reviews=(), reviews_status=200, page=None):
        self.parents = list(parents)
        self.pulls = [pull()] if pulls is None else pulls
        self.reviews = list(reviews)
        self.reviews_status = reviews_status
        self.page = page
        self.requests = []

    def get(self, path):
        self.requests.append(path)
        bare = path.split("?")[0]
        if bare == f"/repos/{REPOSITORY}/commits/{M}":
            return 200, {"parents": [{"sha": sha} for sha in self.parents]}
        if bare == f"/repos/{REPOSITORY}/commits/{H}/pulls":
            return 200, self.pulls
        if bare == REVIEWS_PATH:
            if self.reviews_status != 200:
                return self.reviews_status, None
            number = int(re.search(r"[?&]page=(\d+)", path).group(1))
            if self.page is not None:
                return 200, self.page(number)
            return 200, self.reviews[(number - 1) * 100 : number * 100]
        return 404, None

    def review_requests(self):
        return [path for path in self.requests if path.startswith(REVIEWS_PATH)]


class GateRouteTest(unittest.TestCase):
    def route(self, event, code, fake=None, gate="G3", extra_env=None, argv=None, event_file=None):
        fake = fake or FakeGitHub()
        env = {"GITHUB_EVENT_NAME": event, "GITHUB_REPOSITORY": REPOSITORY, "GITHUB_SHA": M, "GH_TOKEN": "token"}
        if event == "pull_request":
            if event_file is None:
                event_file = self.event_file({"pull_request": {"number": NUMBER, "head": {"sha": H}}})
            env["GITHUB_EVENT_PATH"] = event_file
        env.update(extra_env or {})
        env = {key: value for key, value in env.items() if value is not None}
        if argv is None:
            argv = ["--gate", gate, "--", sys.executable, "-c", f"raise SystemExit({code})"]
        lines = []
        status = gate_route.run(env, argv, fake.get, lines.append)
        return status, lines, fake

    def event_file(self, payload):
        handle = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
        self.addCleanup(os.unlink, handle.name)
        with handle:
            json.dump(payload, handle)
        return handle.name

    def assertRoute(self, result, status, line):
        self.assertEqual((result[0], result[1]), (status, ["gate-route: " + line]))


class EnforceTests(GateRouteTest):
    def test_enforce_pass_reads_nothing(self):
        result = self.route("merge_group", 0)
        self.assertRoute(result, 0, "G3 PASS")
        self.assertEqual(result[2].requests, [])

    def test_enforce_approved(self):
        fake = FakeGitHub(reviews=[review(HARI, "APPROVED")])
        self.assertRoute(self.route("merge_group", 1, fake), 0, f"G3 APPROVED pr=7 head={H} review=11")

    def test_enforce_gate_error_is_routed(self):
        fake = FakeGitHub(reviews=[review(HARI, "APPROVED")])
        self.assertRoute(self.route("merge_group", 2, fake), 0, f"G3 APPROVED pr=7 head={H} review=11")

    def assertNotApproved(self, reviews):
        result = self.route("merge_group", 1, FakeGitHub(reviews=reviews))
        self.assertRoute(result, 1, f"G3 FAIL pr=7 head={H} reason=not-approved")

    def test_enforce_older_head_approval(self):
        self.assertNotApproved([review(HARI, "APPROVED", commit=O)])

    def test_enforce_changes_requested_after_approval(self):
        self.assertNotApproved([review(HARI, "APPROVED"), review(HARI, "CHANGES_REQUESTED", review_id=12)])

    def test_enforce_dismissed(self):
        self.assertNotApproved([review(HARI, "DISMISSED")])

    def test_enforce_comment_after_approval(self):
        fake = FakeGitHub(reviews=[review(HARI, "APPROVED"), review(HARI, "COMMENTED", review_id=12)])
        self.assertRoute(self.route("merge_group", 1, fake), 0, f"G3 APPROVED pr=7 head={H} review=11")

    def test_enforce_unknown_state_after_approval(self):
        self.assertNotApproved([review(HARI, "APPROVED"), review(HARI, "SOMETHING", review_id=12)])

    def test_enforce_no_reviews(self):
        self.assertNotApproved([])

    def test_bot_approval_ignored(self):
        self.assertNotApproved([review(BOT, "APPROVED")])

    def test_login_without_id_ignored(self):
        self.assertNotApproved([review({"login": "haripraghash", "id": 1, "type": "User"}, "APPROVED")])

    def test_binding_one_parent(self):
        result = self.route("merge_group", 1, FakeGitHub(parents=[P]))
        self.assertRoute(result, 1, "G3 FAIL pr=unknown head=unknown reason=binding-parents")

    def test_binding_no_pull_request(self):
        result = self.route("merge_group", 1, FakeGitHub(pulls=[]))
        self.assertRoute(result, 1, f"G3 FAIL pr=unknown head={H} reason=binding-pull-request")

    def test_binding_two_pull_requests(self):
        result = self.route("merge_group", 1, FakeGitHub(pulls=[pull(7), pull(8)]))
        self.assertRoute(result, 1, f"G3 FAIL pr=unknown head={H} reason=binding-pull-request")

    def test_enforce_api_error(self):
        result = self.route("merge_group", 1, FakeGitHub(reviews_status=500))
        self.assertRoute(result, 1, f"G3 FAIL pr=7 head={H} reason=api-error")

    def test_pagination(self):
        reviews = [review(BOT, "COMMENTED", review_id=i + 100) for i in range(100)] + [review(HARI, "APPROVED")]
        result = self.route("merge_group", 1, FakeGitHub(reviews=reviews))
        self.assertRoute(result, 0, f"G3 APPROVED pr=7 head={H} review=11")
        self.assertEqual(
            result[2].review_requests(), [f"{REVIEWS_PATH}?per_page=100&page=1", f"{REVIEWS_PATH}?per_page=100&page=2"]
        )

    def test_page_cap(self):
        fake = FakeGitHub(page=lambda number: [review(BOT, "COMMENTED", review_id=i) for i in range(100)])
        result = self.route("merge_group", 1, fake)
        self.assertRoute(result, 1, f"G3 FAIL pr=7 head={H} reason=api-error")
        self.assertEqual(len(fake.review_requests()), 50)
        self.assertNotIn(f"{REVIEWS_PATH}?per_page=100&page=51", fake.review_requests())


class ReportTests(GateRouteTest):
    def test_report_pass(self):
        self.assertRoute(self.route("pull_request", 0), 0, "G3 REPORT PASS")

    def test_report_approved(self):
        fake = FakeGitHub(reviews=[review(HARI, "APPROVED")])
        self.assertRoute(self.route("pull_request", 1, fake), 0, f"G3 REPORT APPROVED pr=7 head={H} review=11")

    def test_report_routed(self):
        result = self.route("pull_request", 1, FakeGitHub(reviews=[]))
        self.assertRoute(result, 0, f"G3 REPORT ROUTED-TO-HARI pr=7 head={H} reason=not-approved")

    def test_report_api_error(self):
        result = self.route("pull_request", 1, FakeGitHub(reviews_status=500))
        self.assertRoute(result, 0, f"G3 REPORT ROUTED-TO-HARI pr=7 head={H} reason=api-error")


class PassThroughTests(GateRouteTest):
    def test_pass_through(self):
        cases = (("push", 0, 0, "G3 PASS"), ("push", 1, 1, "G3 FAIL reason=gate-failed"),
                 ("workflow_dispatch", 1, 1, "G3 FAIL reason=gate-failed"))
        for event, code, status, line in cases:
            with self.subTest(event=event, code=code):
                result = self.route(event, code)
                self.assertRoute(result, status, line)
                self.assertEqual(result[2].requests, [])


class UsageTests(GateRouteTest):
    def test_usage_errors(self):
        with tempfile.TemporaryDirectory() as scratch:
            marker = Path(scratch) / "ran"
            command = [sys.executable, "-c", f"open({str(marker)!r}, 'w').close()"]
            good = ["--gate", "G3", "--"] + command
            bad_event_file = self.event_file({"issue": {}})
            cases = {
                "unsupported event": dict(event="issue_comment", argv=good),
                "unknown gate": dict(event="push", argv=["--gate", "G5", "--"] + command),
                "no command after --": dict(event="push", argv=["--gate", "G3", "--"]),
                "no --": dict(event="push", argv=["--gate", "G3"] + command),
                "no GH_TOKEN": dict(event="merge_group", argv=good, extra_env={"GH_TOKEN": None}),
                "event file without pull_request": dict(event="pull_request", argv=good, event_file=bad_event_file),
            }
            for name, case in cases.items():
                with self.subTest(name):
                    event = case.pop("event")
                    result = self.route(event, 0, **case)
                    self.assertEqual(result[0], 2)
                    self.assertEqual(len(result[1]), 1)
                    self.assertTrue(result[1][0].startswith("gate-route: usage "), result[1])
                    self.assertFalse(marker.exists())

    def test_unstartable_gate_command_is_usage_error(self):
        result = self.route("push", 0, argv=["--gate", "G3", "--", "/nonexistent/gate-command"])
        self.assertEqual(result[0], 2)
        self.assertTrue(result[1][0].startswith("gate-route: usage "), result[1])


class TransportTests(GateRouteTest):
    def test_http_client_errors_are_api_errors(self):
        import http.client
        import unittest.mock

        def raising(*args, **kwargs):
            raise http.client.IncompleteRead(b"")

        get = gate_route.make_get({"GH_TOKEN": "token"})
        with unittest.mock.patch.object(gate_route.urllib.request, "urlopen", raising):
            self.assertEqual(get("/x"), (0, None))


class SummaryTests(GateRouteTest):
    def test_step_summary(self):
        with tempfile.TemporaryDirectory() as scratch:
            summary = Path(scratch) / "summary.md"
            self.route("merge_group", 0, extra_env={"GITHUB_STEP_SUMMARY": str(summary)})
            self.assertTrue(summary.read_text().endswith("gate-route: G3 PASS\n"))


class WorkflowContractTests(unittest.TestCase):
    def job_steps(self):
        text = (REPO_ROOT / ".github/workflows/dotnet-verification.yml").read_text()
        job = text.split("\n  dotnet-verification:\n", 1)[1]
        job = re.split(r"\n  [a-z][a-z0-9-]*:\n", job, maxsplit=1)[0]
        parts = re.split(r"(?m)^      - name: ", job)[1:]
        return job, [("      - name: " + part).rstrip("\n") + "\n" for part in parts]

    def test_workflow_contract(self):
        job, steps = self.job_steps()
        self.assertIn(
            "    timeout-minutes: 20\n    permissions:\n      contents: read\n      issues: read\n"
            "      pull-requests: read\n",
            job,
        )
        names = [step.split("\n", 1)[0].removeprefix("      - name: ") for step in steps]
        after = steps[names.index("Test the mutation gate input check") + 1]
        self.assertEqual(
            after,
            "      - name: Test the gate routing\n"
            "        run: python3 -I -m unittest discover -s scripts/tests -p test_gate_route.py -v\n",
        )

    WORKFLOW = REPO_ROOT / ".github/workflows/dotnet-verification.yml"
    GATE_TEST_FILES = (
        "test_build_file_gate.py",
        "test_mutation_gate_inputs.py",
        "test_gate_route.py",
        "test_check_verifier_tests.py",
    )
    REQUIRED_GATES = (
        ("dotnet-verification", "--gate G3 "),
        ("mutation-qualification", "--gate G3 "),
        ("dotnet-verification", "--gate G2 "),
        ("build-file-gate", "--gate G4 "),
    )
    AGGREGATE_STEPS = ("Download verification reports", "Check every test project passed")
    AGGREGATE_RUN = (
        '        run: python3 -I scripts/check-dotnet-matrix.py "$RUNNER_TEMP/dotnet-verification-reports" '
        'scripts/dotnet-test-shards.tsv "dotnet-tests=$DOTNET_TESTS_RESULT" '
        '"worker-images=$WORKER_IMAGES_RESULT" "build-file-gate=$BUILD_FILE_GATE_RESULT" '
        '"mutation-qualification=$MUTATION_QUALIFICATION_RESULT"\n'
    )

    @staticmethod
    def split_jobs(text):
        """Return {job id: [step text, ...]} for every job of the workflow."""
        body = text.split("\njobs:\n", 1)[1]
        pieces = re.split(r"(?m)^  ([a-z][a-z0-9-]*):\n", body)
        jobs = {}
        for job_id, job_text in zip(pieces[1::2], pieces[2::2]):
            starts = [m.start() for m in re.finditer(r"(?m)^      -(?: |$)", job_text)]
            ends = starts[1:] + [len(job_text)]
            jobs[job_id] = [job_text[a:b].rstrip("\n") + "\n" for a, b in zip(starts, ends)]
        return jobs

    @staticmethod
    def step_name(step):
        match = re.search(r"(?m)^(?:      - |        )name: (.*)$", step)
        return match.group(1) if match else step.split("\n", 1)[0].strip()

    def violations(self, text):
        """List the breaks of R1 to R6 in a workflow text, one entry per break."""
        found = []
        jobs = self.split_jobs(text)
        for job_id, steps in jobs.items():
            gate_at = [i for i, step in enumerate(steps) if "scripts/gate-route.py" in step]
            if not gate_at:
                continue
            for step in steps[: gate_at[0]]:
                setup = re.search(r"(?m)^(?:      - |        )uses: actions/(checkout|setup-dotnet)@", step)
                if not setup or re.search(r"(?m)^        run:", step):
                    found.append(f"R1 {job_id}: {self.step_name(step)}")
            for i in range(gate_at[0], gate_at[-1] + 1):
                if i not in gate_at:
                    found.append(f"R2 {job_id}: {self.step_name(steps[i])}")
            for i in gate_at:
                if re.search(r"python3(?! -I )", steps[i]):
                    found.append(f"R3 {job_id}: {self.step_name(steps[i])}")
        for job_id, needle in self.REQUIRED_GATES:
            steps = jobs.get(job_id, [])
            if not any("scripts/gate-route.py" in step and needle in step for step in steps):
                found.append(f"R4 {job_id}: {needle.strip()}")
        lines = text.splitlines(keepends=True)
        for name in self.GATE_TEST_FILES:
            holding = [line for line in lines if f"-p {name}" in line]
            exact = f"        run: python3 -I -m unittest discover -s scripts/tests -p {name} -v\n"
            found.extend(f"R5 {name}: {line.strip()}" for line in holding if line != exact)
            if len(holding) != 1:
                found.append(f"R5 {name}: {len(holding)} lines")
        steps = jobs.get("dotnet-verification", [])
        gate_at = [i for i, step in enumerate(steps) if "scripts/gate-route.py" in step]
        if gate_at:
            after = steps[gate_at[-1] + 1 : gate_at[-1] + 3]
            if tuple(self.step_name(step) for step in after) != self.AGGREGATE_STEPS:
                found.append("R6 order")
        runs = [line for step in steps if self.step_name(step) == self.AGGREGATE_STEPS[1]
                for line in step.splitlines(keepends=True) if line.startswith("        run: ")]
        if runs != [self.AGGREGATE_RUN]:
            found.append("R6 run line")
        return found

    def test_gates_run_first_and_isolated(self):
        self.assertEqual(self.violations(self.WORKFLOW.read_text()), [])

    def mutants(self):
        text = self.WORKFLOW.read_text()
        build_test = (
            "      - name: Test the build-file gate\n"
            "        run: python3 -I -m unittest discover -s scripts/tests -p test_build_file_gate.py -v\n"
        )
        build_gate = "      - name: Check build files against the allowlist\n"
        verifier_gate = (
            "      - name: Check verifier tests against main\n"
            "        env:\n"
            "          GH_TOKEN: ${{ github.token }}\n"
            "        run: python3 -I scripts/gate-route.py --gate G2 -- python3 -I scripts/check-verifier-tests.py\n"
        )
        first_aggregate = "      - name: Download verification reports\n"
        after_aggregate = "      - name: Test the verifier test gate\n"
        job_end = "  lifecycle-verification:\n"
        aggregate = text[text.index(first_aggregate) : text.index(after_aggregate)]
        build_gate_step = text[text.index(build_gate) : text.index(build_test)]
        dotnet_job = text[text.index("  dotnet-verification:\n") : text.index("  lifecycle-verification:\n")]
        mutation_job = text[text.index("  mutation-qualification:\n") : text.index("  dotnet-verification:\n")]
        isolated_gate = "-- python3 -I scripts/mutation-gate-inputs.py check --merge-group"
        unisolated_gate = "-- python3 scripts/mutation-gate-inputs.py check --merge-group"
        self.assertEqual(dotnet_job.count(isolated_gate), 1)
        self.assertEqual(mutation_job.count(isolated_gate), 1)
        return {
            "M1": [("python3 -I scripts/gate-route.py --gate G4", "python3 scripts/gate-route.py --gate G4")],
            "M2": [(dotnet_job, dotnet_job.replace(isolated_gate, unisolated_gate))],
            "M3": [(build_test, ""), (build_gate, build_test + build_gate)],
            "M4": [(
                "python3 -I -m unittest discover -s scripts/tests -p test_gate_route.py -v",
                "python3 -m unittest discover -s scripts/tests -p test_gate_route.py -v",
            )],
            "M5": [(build_gate, "      - name: Restore\n        run: dotnet restore\n" + build_gate)],
            "M6": [(build_gate_step, "")],
            "M7": [("python3 -I scripts/gate-route.py --gate G2", "python3 scripts/gate-route.py --gate G2")],
            "M8": [(aggregate, ""), (job_end, aggregate + job_end)],
            "M9": [("run: python3 -I scripts/check-dotnet-matrix.py", "run: python3 scripts/check-dotnet-matrix.py")],
            "M10": [(verifier_gate, "")],
            "M11": [(mutation_job, mutation_job.replace(isolated_gate, unisolated_gate))],
        }, text

    def test_gate_rules_reject_mutants(self):
        mutants, text = self.mutants()
        self.assertEqual(len(mutants), 11)
        for name, edits in mutants.items():
            with self.subTest(mutant=name):
                mutated = text
                for old, new in edits:
                    self.assertEqual(mutated.count(old), 1, old)
                    mutated = mutated.replace(old, new)
                self.assertNotEqual(mutated, text)
                self.assertEqual(len(self.violations(mutated)), 1, self.violations(mutated))


if __name__ == "__main__":
    unittest.main()
