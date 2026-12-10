"""Exercise the docs gate with isolated repositories and event payloads."""

import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "docs-skip-gate.py"


class DocsSkipGateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.repo = Path(self.temp.name) / "repo"
        self.repo.mkdir()
        self.git("init", "-b", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.write("seed.txt", "seed\n")
        self.commit("seed")
        self.base = self.sha()

    def git(self, *args, check=True):
        return subprocess.run(["git", *args], cwd=self.repo, check=check,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True).stdout.strip()

    def sha(self):
        return self.git("rev-parse", "HEAD")

    def write(self, path, content="changed\n"):
        target = self.repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    def commit(self, message, empty=False):
        self.git("add", "-A")
        if empty:
            self.git("commit", "--allow-empty", "-m", message)
        else:
            self.git("commit", "-m", message)

    def event(self, name, data, sha=None, extra=None):
        event_file = Path(self.temp.name) / "event.json"
        event_file.write_text(json.dumps(data), encoding="utf-8")
        output = Path(self.temp.name) / "output.txt"
        output.write_text("", encoding="utf-8")
        summary = Path(self.temp.name) / "summary.txt"
        summary.write_text("", encoding="utf-8")
        env = dict(os.environ)
        env.update({"GITHUB_EVENT_NAME": name, "GITHUB_EVENT_PATH": str(event_file),
                    "GITHUB_SHA": sha or self.sha()})
        if extra:
            env.update(extra)
        result = subprocess.run([sys.executable, "-I", str(SCRIPT), "--repo", str(self.repo),
                                 "--github-output", str(output), "--step-summary", str(summary)],
                                env=env, text=True, capture_output=True)
        return result, output.read_text(encoding="utf-8"), summary.read_text(encoding="utf-8")

    def pr(self, base=None, head=None, ref="other", sha=None, extra=None):
        return self.event("pull_request", {"pull_request": {
            "head": {"sha": head or self.sha()}, "base": {"sha": base or self.base, "ref": ref}}},
                          sha=sha, extra=extra)

    def assert_decision(self, actual, line, value):
        result, output, summary = actual
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), f"docs-skip-gate: {line}")
        self.assertEqual(output, f"docs_only={value}\n")
        self.assertIn("Docs skip gate:", summary)
        self.assertIn(re.search(r"event=([^ ]+)", line).group(1), summary)
        self.assertIn(re.search(r"(?:files|reason)=([^ ]+)", line).group(1), summary)

    def assert_error(self, actual, code):
        result, output, _ = actual
        self.assertEqual(result.returncode, code, (result.stdout, result.stderr))
        self.assertEqual(result.stdout, "")
        self.assertTrue(result.stderr.startswith("docs-skip-gate: error: "), result.stderr)
        self.assertEqual(output, "")

    def test_t1_pr_allowlisted_docs_skips(self):
        paths = ["AGENTS.md", "CLAUDE.md", "CONTEXT.md", "README.md",
                 "docs/agents/factory.md", "docs/blueprint.md", "docs/adr/ADR-001.md"]
        for path in paths:
            self.write(path)
        self.commit("docs")
        self.assert_decision(self.pr(sha="f" * 40),
                             "SKIP docs_only=true event=pull_request files=7", "true")

    def test_t2_pr_uses_origin_main_when_available(self):
        self.write("src/A.cs")
        self.commit("base code")
        self.git("update-ref", "refs/remotes/origin/main", self.sha())
        self.write("docs/a.md")
        self.commit("docs")
        self.assert_decision(self.pr(ref="main"),
                             "SKIP docs_only=true event=pull_request files=1", "true")

    def test_t3_pr_rejects_non_md_in_docs_and_runtime_limits(self):
        paths = ["docs/operations/a01-runtime-limits.json",
                 "docs/operations/idle-observation-runtime-limits.json",
                 "docs/operations/probe-v2-runtime-limits.json",
                 "docs/operations/workflows/scenario.yml.txt",
                 "docs/operations/workflows/extra.md", "docs/operations/evidence/make_results.py",
                 "docs/operations/factory-overview/diagram.svg", "docs/foo.MD"]
        for path in paths:
            with self.subTest(path=path):
                self.git("reset", "--hard", self.base)
                self.git("clean", "-fd")
                self.write(path)
                self.commit("change")
                self.assert_decision(self.pr(),
                                     "RUN docs_only=false event=pull_request reason=non_doc_path", "false")

    def test_t4_pr_rejects_code_infra_results_dotdirs_and_mixed(self):
        paths = ["src/A.cs", "tests/fixtures/verifier-v1/README.md",
                 "tests/terraform/fixtures/README.md", "scripts/x.py",
                 ".github/workflows/dotnet-verification.yml", ".agents/skills/x/SKILL.md",
                 "infra/ephemeral/main.tf", "scenarios/A01/expected.yaml",
                 "results/A01/2026-10-25.md", "items/785/plan.md"]
        for path in paths + ["mixed"]:
            with self.subTest(path=path):
                self.git("reset", "--hard", self.base)
                self.git("clean", "-fd")
                if path == "mixed":
                    self.write("docs/blueprint.md")
                    self.write("src/A.cs")
                else:
                    self.write(path)
                self.commit("change")
                self.assert_decision(self.pr(),
                                     "RUN docs_only=false event=pull_request reason=non_doc_path", "false")

    def test_t5_pr_rename_from_code_to_doc_does_not_skip(self):
        self.write("src/Foo.cs")
        self.commit("code")
        base = self.sha()
        (self.repo / "docs").mkdir()
        self.git("mv", "src/Foo.cs", "docs/foo.md")
        self.commit("rename")
        self.assert_decision(self.pr(base=base),
                             "RUN docs_only=false event=pull_request reason=non_doc_path", "false")

    def test_t6_pr_symlink_in_docs_does_not_skip(self):
        (self.repo / "docs").mkdir()
        (self.repo / "docs/link.md").symlink_to("../src/Foo.cs")
        self.commit("link")
        self.assert_decision(self.pr(),
                             "RUN docs_only=false event=pull_request reason=non_regular_file_mode", "false")

    def test_t7_empty_diff_does_not_skip(self):
        self.commit("empty", empty=True)
        self.assert_decision(self.pr(),
                             "RUN docs_only=false event=pull_request reason=empty_diff", "false")

    def merge_head(self, path):
        self.git("checkout", "-b", "change", self.base)
        self.write(path)
        self.commit("change")
        self.git("checkout", "main")
        self.git("merge", "--no-ff", "-m", "merge", "change")

    def test_t8_merge_group_docs_only_and_non_doc(self):
        for path, line, value in [("docs/a.md", "SKIP docs_only=true event=merge_group files=1", "true"),
                                  ("src/A.cs", "RUN docs_only=false event=merge_group reason=non_doc_path", "false")]:
            with self.subTest(path=path):
                self.git("reset", "--hard", self.base)
                if self.git("branch", "--list", "change"):
                    self.git("branch", "-D", "change")
                self.merge_head(path)
                self.assert_decision(self.event("merge_group", {"merge_group": {"head_sha": self.sha()}}),
                                     line, value)

    def test_t9_merge_group_non_two_parents_fails_closed(self):
        self.write("docs/a.md")
        self.commit("single")
        self.assert_error(self.event("merge_group", {}), 1)
        self.git("reset", "--hard", self.base)
        for branch, path in [("one", "docs/one.md"), ("two", "docs/two.md"), ("three", "docs/three.md")]:
            self.git("checkout", "-b", branch, self.base)
            self.write(path)
            self.commit(branch)
        self.git("checkout", "main")
        self.git("merge", "--no-ff", "-m", "octopus", "one", "two", "three")
        self.assert_error(self.event("merge_group", {}), 1)

    def test_t10_push_main_docs_only_and_code(self):
        for path, line, value in [("docs/a.md", "SKIP docs_only=true event=push files=1", "true"),
                                  ("src/A.cs", "RUN docs_only=false event=push reason=non_doc_path", "false")]:
            with self.subTest(path=path):
                self.git("reset", "--hard", self.base)
                self.write(path)
                self.commit("change")
                data = {"ref": "refs/heads/main", "before": self.base, "after": self.sha(),
                        "forced": False, "created": False, "deleted": False}
                self.assert_decision(self.event("push", data), line, value)

    def test_t11_push_ambiguous_cases_do_not_skip(self):
        self.write("docs/a.md")
        self.commit("docs")
        data = {"ref": "refs/heads/main", "before": self.base, "after": self.sha(),
                "forced": False, "created": False, "deleted": False}
        self.git("checkout", "-b", "unrelated", self.base)
        self.write("other.txt")
        self.commit("other")
        other = self.sha()
        self.git("checkout", "main")
        cases = [{"before": "0" * 40}, {"forced": True}, {"created": True},
                 {"deleted": True}, {"ref": "refs/heads/other"}, {"before": self.sha()},
                 {"before": other}, {"before": "f" * 40}]
        for change in cases:
            with self.subTest(change=change):
                self.assert_decision(self.event("push", data | change),
                                     "RUN docs_only=false event=push reason=ambiguous_push", "false")

    def test_t12_workflow_dispatch_does_not_skip(self):
        self.assert_decision(self.event("workflow_dispatch", {}),
                             "RUN docs_only=false event=workflow_dispatch reason=workflow_dispatch", "false")

    def test_t13_invalid_events_payloads_and_unresolvable_git_fail_closed(self):
        usage = subprocess.run([sys.executable, "-I", str(SCRIPT), "--unexpected"],
                               text=True, capture_output=True)
        self.assertEqual(usage.returncode, 2)
        self.assertTrue(usage.stderr.startswith("docs-skip-gate: error: "))
        self.write("docs/a.md")
        self.commit("docs")
        self.assert_error(self.event("", {}), 2)
        self.assert_error(self.event("unknown", {}), 2)
        self.assert_error(self.pr(extra={"GITHUB_EVENT_PATH": ""}), 2)
        self.assert_error(self.pr(extra={"GITHUB_EVENT_PATH": str(self.repo / "missing")}), 2)
        invalid_json = Path(self.temp.name) / "invalid.json"
        invalid_json.write_text("{", encoding="utf-8")
        self.assert_error(self.pr(extra={"GITHUB_EVENT_PATH": str(invalid_json)}), 2)
        self.assert_error(self.event("pull_request", {}), 2)
        self.assert_error(self.pr(head="f" * 40), 2)
        self.assert_error(self.event("merge_group", {}, sha="f" * 40), 2)
        self.assert_error(self.event("push", {}, sha="f" * 40), 2)
        self.assert_error(self.pr(base="f" * 40), 1)
        self.git("checkout", "--orphan", "orphan")
        self.git("rm", "-rf", ".")
        self.write("orphan.md")
        self.commit("orphan")
        self.assert_error(self.pr(base=self.base), 1)

    def test_t14_workflow_contract_wiring(self):
        workflow = (ROOT / ".github/workflows/dotnet-verification.yml").read_text(encoding="utf-8")
        jobs = re.split(r"(?=^  [a-z][a-z0-9-]*:\s*$)", workflow.split("jobs:\n", 1)[1], flags=re.M)
        by_name = {match.group(1): block for block in jobs if block
                   if (match := re.match(r"  ([a-z][a-z0-9-]*):\s*$", block.splitlines()[0]))}
        order = list(by_name)
        self.assertEqual(order[0], "scope-gate")
        self.assertEqual(order[order.index("mutation-qualification") + 1:order.index("mutation-qualification") + 3],
                         ["dotnet-verification", "lifecycle-verification"])
        scope = by_name["scope-gate"]
        self.assertIn("name: Docs skip gate", scope)
        self.assertIn("runs-on: ubuntu-24.04", scope)
        self.assertIn("timeout-minutes: 5", scope)
        self.assertIn("actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1", scope)
        self.assertIn("persist-credentials: false", scope)
        self.assertIn("fetch-depth: 0", scope)
        self.assertIn("python3 -I scripts/docs-skip-gate.py", scope)
        self.assertIn("steps.classify.outputs.docs_only", scope)
        self.assertIn("id: classify", self.step(scope, "Classify changed files"))
        for name in ("dotnet-tests", "worker-images", "build-file-gate", "terraform-verification"):
            self.assertIn("needs: [scope-gate]", by_name[name])
            self.assertIn("needs.scope-gate.outputs.docs_only != 'true'", by_name[name])
        mutation = by_name["mutation-qualification"]
        self.assertIn("needs: [scope-gate]", mutation)
        for step in ("Install pinned offline tools", "Qualify verifier mutation runtime"):
            self.assertIn("needs.scope-gate.outputs.docs_only != 'true'", self.step(mutation, step))
        for step in ("Check out repository", "Reject weakened mutation gate inputs"):
            self.assertNotIn("docs_only", self.step(mutation, step))
        dotnet = by_name["dotnet-verification"]
        self.assertRegex(dotnet, r"needs: \[[^\]]*scope-gate[^\]]*mutation-qualification")
        self.assertIn("if: always()", dotnet)
        for step in ("Download verification reports", "Check every test project passed"):
            self.assertIn("needs.scope-gate.result != 'success'", self.step(dotnet, step))
            self.assertIn("needs.scope-gate.outputs.docs_only != 'true'", self.step(dotnet, step))
        self.assertIn("test_docs_skip_gate.py -v", self.step(dotnet, "Test the docs skip gate"))
        self.assertEqual(self.next_step(dotnet, "Test the gate routing"), "Test the docs skip gate")
        self.assertEqual(self.next_step(dotnet, "Test the Codex review gate"), "Test the mutation test runner")
        for step in ("Install pinned offline tools", "Test the Codex review gate"):
            self.assertIn("needs.scope-gate.outputs.docs_only != 'true'", self.step(dotnet, step))
        self.assertEqual(self.next_step(dotnet, "Test the mutation test runner"), "Test the factory baseline script")
        self.assertEqual(self.next_step(dotnet, "Test the factory baseline script"), "Test the cold-review record script")
        self.assertEqual(self.next_step(dotnet, "Test the cold-review record script"), "Check startup read budgets")
        self.assertEqual(self.next_step(dotnet, "Check startup read budgets"), "Test the startup read budget script")
        self.assertEqual(self.next_step(dotnet, "Test the startup read budget script"), "Require passing scope gate")
        self.assertEqual(self.next_step(dotnet, "Require passing scope gate"), "Report docs-only verification skip")
        self.assertIn("needs.scope-gate.result != 'success'", self.step(dotnet, "Require passing scope gate"))
        self.assertIn("needs.scope-gate.outputs.docs_only == 'true'", self.step(dotnet, "Report docs-only verification skip"))
        lifecycle = by_name["lifecycle-verification"]
        self.assertIn("needs: [scope-gate]", lifecycle)
        self.assertIn("if: ${{ !cancelled() }}", lifecycle)
        self.assertEqual(self.next_step(lifecycle, "Require passing scope gate"), "Report docs-only lifecycle skip")
        self.assertEqual(self.next_step(lifecycle, "Report docs-only lifecycle skip"), "Check out repository")
        self.assertIn("needs.scope-gate.result != 'success'", self.step(lifecycle, "Require passing scope gate"))
        self.assertIn("needs.scope-gate.outputs.docs_only == 'true'", self.step(lifecycle, "Report docs-only lifecycle skip"))
        for step in re.findall(r"^      - name: (.+)$", lifecycle, re.M)[2:]:
            self.assertIn("needs.scope-gate.outputs.docs_only != 'true'", self.step(lifecycle, step))
        main = subprocess.run(["git", "show", "origin/main:.github/workflows/dotnet-verification.yml"],
                              cwd=ROOT, text=True, capture_output=True, check=True).stdout
        self.assertEqual(workflow.split("jobs:", 1)[0], main.split("jobs:", 1)[0])
        self.assertEqual(by_name["codex-review-gate"],
                         self.job(main, "codex-review-gate"))

    @staticmethod
    def job(workflow, name):
        match = re.search(rf"^  {re.escape(name)}:\s*$", workflow, re.M)
        assert match is not None
        next_job = re.search(r"^  [a-z][a-z0-9-]*:\s*$", workflow[match.end():], re.M)
        return workflow[match.start():match.end() + next_job.start() if next_job else len(workflow)]

    @staticmethod
    def step(job, name):
        match = re.search(rf"^      - name: {re.escape(name)}\s*$", job, re.M)
        assert match is not None
        next_step = re.search(r"^      - name: ", job[match.end():], re.M)
        return job[match.start():match.end() + next_step.start() if next_step else len(job)]

    @staticmethod
    def next_step(job, name):
        block = DocsSkipGateTests.step(job, name)
        following = job[job.index(block) + len(block):]
        match = re.search(r"^      - name: (.+)$", following, re.M)
        return match.group(1) if match else None


if __name__ == "__main__":
    unittest.main()
