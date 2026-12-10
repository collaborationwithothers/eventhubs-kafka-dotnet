"""Exercise scripts/startup-bytes.py against small temporary git repositories.

Each test builds its own repository, commits fixture files with a fixed author
and date, and runs the script as a subprocess with `python3 -I`, so the tests
depend on nothing in this repository except the script itself. The test map is
in items/821/plan-startup-bytes.md (plan branch claude/821-plan).
"""

import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "startup-bytes.py"
MANIFEST = "docs/engineering/startup-budgets.md"
ROLES = ["planning", "plan-check", "implementation", "cold-review", "control-session"]
TOOLS = ["claude-code", "codex", "antigravity"]
SKILLS = {
    "planning": ".agents/skills/plan-pr/SKILL.md",
    "plan-check": ".agents/skills/plan-check/SKILL.md",
    "implementation": ".agents/skills/implement-plan/SKILL.md",
    "cold-review": ".agents/skills/repo-review/SKILL.md",
    "control-session": ".agents/skills/control-session/SKILL.md",
}

AGENTS_TEXT = b"0123456789"
SKILL_TEXT = b"---\nname: x\n---\nRead nothing.\n"
COLD_SKILL_TEXT = SKILL_TEXT + b"| anything | none |\n"
# Sizes computed by script and pinned (AGENTS.md "Before opening a pull request"
# rule 4): AGENTS.md 10 bytes, a skill file 30 bytes, the cold-review skill 50.
AGENTS_BYTES = 10
SKILL_BYTES = 30
COLD_SKILL_BYTES = 50
TOTAL = AGENTS_BYTES + SKILL_BYTES  # 40
COLD_TOTAL = AGENTS_BYTES + COLD_SKILL_BYTES  # 60

GIT_ENV = {
    "GIT_AUTHOR_NAME": "Fixture",
    "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
    "GIT_COMMITTER_NAME": "Fixture",
    "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
    "GIT_AUTHOR_DATE": "2026-01-01T00:00:00Z",
    "GIT_COMMITTER_DATE": "2026-01-01T00:00:00Z",
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
}

NOTE = (
    "Whole files are counted where a role is pointed at a section of a file "
    "(#826 decision 7580792334 point 2). Unverified loads counts reads labelled assumption."
)
BLOCK_ERROR = (
    "startup-bytes: error: manifest-invalid docs/engineering/startup-budgets.md: "
    "expected exactly one closed ```json block"
)


def read(path, loading="verified"):
    return {"path": path, "loading": loading, "basis": "fixture"}


def cell_total(role):
    return COLD_TOTAL if role == "cold-review" else TOTAL


def base_manifest(budgets=True):
    """Every cell reads AGENTS.md and its role's skill file; budgets match."""
    cells = {}
    for role in ROLES:
        cells[role] = {}
        for tool in TOOLS:
            cell = {"reads": [read("AGENTS.md"), read(SKILLS[role])]}
            if budgets:
                cell["budget"] = cell_total(role)
            cells[role][tool] = cell
    return {
        "version": 1,
        "roles": list(ROLES),
        "tools": list(TOOLS),
        "skills": dict(SKILLS),
        "cells": cells,
    }


def page(manifest_json, newline="\n"):
    text = "Fixture budget page.\n\n```json\n" + manifest_json + "\n```\n"
    return text.replace("\n", newline).encode("utf-8")


def base_files():
    files = {"AGENTS.md": AGENTS_TEXT}
    for role, path in SKILLS.items():
        files[path] = COLD_SKILL_TEXT if role == "cold-review" else SKILL_TEXT
    return files


class Repo:
    """A temporary git repository holding fixture files."""

    def __init__(self, testcase):
        self._dir = tempfile.TemporaryDirectory()
        testcase.addCleanup(self._dir.cleanup)
        self.path = Path(self._dir.name)
        self.git("init", "-q")

    def git(self, *args):
        env = {**os.environ, **GIT_ENV}
        result = subprocess.run(
            ["git", *args], cwd=self.path, env=env, capture_output=True, check=True
        )
        return result.stdout.decode("utf-8").strip()

    def write(self, files):
        for rel, data in files.items():
            target = self.path / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)

    def commit(self, files, manifest=None, raw_page=None, symlinks=None):
        self.write(files)
        if raw_page is not None:
            self.write({MANIFEST: raw_page})
        elif manifest is not None:
            self.write({MANIFEST: page(json.dumps(manifest, indent=2))})
        for link, target in (symlinks or {}).items():
            (self.path / link).parent.mkdir(parents=True, exist_ok=True)
            os.symlink(target, self.path / link)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "fixture")
        return self.git("rev-parse", "HEAD")

    def run(self, *args):
        result = subprocess.run(
            [sys.executable, "-I", str(SCRIPT), *args],
            cwd=self.path,
            capture_output=True,
            text=True,
        )
        return result


class StartupBytesTest(unittest.TestCase):
    def setUp(self):
        self.repo = Repo(self)

    def build(self, manifest=None, extra_files=None, **kwargs):
        files = base_files()
        files.update(extra_files or {})
        return self.repo.commit(files, manifest=manifest or base_manifest(), **kwargs)

    def check(self, *extra):
        return self.repo.run("check", "--rev", "HEAD", *extra)

    def measure(self, *extra):
        return self.repo.run("measure", "--rev", "HEAD", *extra)

    def lines(self, result):
        return result.stdout.splitlines()

    def fail_lines(self, result):
        return [line for line in self.lines(result) if line.startswith("startup-bytes: FAIL ")]

    # ------------------------------------------------------------ R1 to R3

    def test_pass_at_budget(self):
        self.build()
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.lines(result), ["startup-bytes: PASS 15 cells"])

    def test_over_budget_by_one(self):
        manifest = base_manifest()
        manifest["cells"]["planning"]["codex"]["budget"] = TOTAL - 1
        self.build(manifest)
        result = self.check()
        self.assertEqual(result.returncode, 1)
        self.assertEqual(
            self.lines(result),
            [
                "startup-bytes: FAIL over-budget role=planning tool=codex measured=40 budget=39 "
                "fix: remove the growth, or set this cell's budget to 40 in "
                "docs/engineering/startup-budgets.md in this pull request "
                "(#826 decision 7580792334 point 5)",
                "startup-bytes: FAIL 1 findings",
            ],
        )

    def test_under_budget_by_one(self):
        manifest = base_manifest()
        manifest["cells"]["planning"]["codex"]["budget"] = TOTAL + 1
        self.build(manifest)
        result = self.check()
        self.assertEqual(result.returncode, 1)
        self.assertEqual(
            self.lines(result),
            [
                "startup-bytes: FAIL under-budget role=planning tool=codex measured=40 budget=41 "
                "fix: set this cell's budget to 40 in docs/engineering/startup-budgets.md in "
                "this pull request (#826 decision 7580792334 point 5)",
                "startup-bytes: FAIL 1 findings",
            ],
        )

    def test_budget_zero_and_large(self):
        manifest = base_manifest()
        manifest["cells"]["plan-check"]["antigravity"]["budget"] = 0
        manifest["cells"]["implementation"]["claude-code"]["budget"] = 10**12
        self.build(manifest)
        result = self.check()
        self.assertEqual(result.returncode, 1)
        fails = self.fail_lines(result)
        self.assertEqual(len(fails), 3)
        self.assertTrue(
            fails[0].startswith(
                "startup-bytes: FAIL over-budget role=plan-check tool=antigravity "
                "measured=40 budget=0 "
            )
        )
        self.assertTrue(
            fails[1].startswith(
                "startup-bytes: FAIL under-budget role=implementation tool=claude-code "
                "measured=40 budget=1000000000000 "
            )
        )
        self.assertEqual(fails[2], "startup-bytes: FAIL 2 findings")

    # ------------------------------------------------------------ R4

    def expected_table(self, assumed=None):
        assumed = assumed or {}
        rows = [
            "| Role | Tool | Bytes | Files | Unverified loads |",
            "|---|---|---|---|---|",
        ]
        for role in ROLES:
            for tool in TOOLS:
                rows.append(
                    f"| {role} | {tool} | {cell_total(role)} | 2 | "
                    f"{assumed.get((role, tool), 0)} |"
                )
        return rows + ["", NOTE]

    def test_measure_table(self):
        self.build(base_manifest(budgets=False))
        result = self.measure()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(self.expected_table()), 19)
        self.assertEqual(result.stdout, "\n".join(self.expected_table()) + "\n")

    def test_measure_details(self):
        self.build(base_manifest(budgets=False))
        result = self.measure("--details")
        self.assertEqual(result.returncode, 0, result.stderr)
        details = ["", "| Role | Tool | Path | Bytes | Loading |", "|---|---|---|---|---|"]
        for role in ROLES:
            skill_bytes = COLD_SKILL_BYTES if role == "cold-review" else SKILL_BYTES
            for tool in TOOLS:
                details.append(f"| {role} | {tool} | AGENTS.md | 10 | verified |")
                details.append(f"| {role} | {tool} | {SKILLS[role]} | {skill_bytes} | verified |")
        self.assertEqual(len(details) - 3, 30)
        self.assertEqual(result.stdout, "\n".join(self.expected_table() + details) + "\n")

    def test_measure_ignores_budget(self):
        manifest = base_manifest()
        for role in ROLES:
            for tool in TOOLS:
                manifest["cells"][role][tool]["budget"] = 0
        self.build(manifest)
        result = self.measure()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "\n".join(self.expected_table()) + "\n")

    def test_unverified_count(self):
        manifest = base_manifest(budgets=False)
        manifest["cells"]["planning"]["antigravity"]["reads"][1]["loading"] = "assumption"
        self.build(manifest)
        result = self.measure()
        self.assertEqual(result.returncode, 0, result.stderr)
        expected = self.expected_table({("planning", "antigravity"): 1})
        self.assertEqual(result.stdout, "\n".join(expected) + "\n")

    # ------------------------------------------------------------ R5

    def test_missing_file(self):
        manifest = base_manifest()
        manifest["cells"]["plan-check"]["codex"]["reads"].append(read("docs/agents/gone.md"))
        manifest["cells"]["plan-check"]["codex"]["budget"] = 0
        self.build(manifest)
        line = (
            "startup-bytes: FAIL missing-file role=plan-check tool=codex "
            "path=docs/agents/gone.md fix: correct the path in "
            "docs/engineering/startup-budgets.md or restore the file"
        )
        result = self.check()
        self.assertEqual(result.returncode, 1)
        # No budget finding for that cell, although its budget of 0 is wrong.
        self.assertEqual(self.lines(result), [line, "startup-bytes: FAIL 1 findings"])
        result = self.measure()
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr.splitlines(), [line])

    # ------------------------------------------------------------ R6

    def skill_files(self, role, body, extra=b""):
        text = b"---\nname: x\n---\n" + body + b"\n" + extra
        if role == "cold-review":
            text += b"| anything | none |\n"
        return {SKILLS[role]: text}

    def matching_budgets(self, manifest, files):
        """Set every budget to its cell's committed size."""
        merged = base_files()
        merged.update(files)
        for role in ROLES:
            for tool in TOOLS:
                cell = manifest["cells"][role][tool]
                cell["budget"] = sum(len(merged[r["path"]]) for r in cell["reads"])
        return manifest

    def test_undeclared_read_first_line(self):
        files = self.skill_files("planning", b"Read docs/agents/extra.md now.")
        files["docs/agents/extra.md"] = b"extra\n"
        manifest = self.matching_budgets(base_manifest(), files)
        self.build(manifest, files)
        result = self.check()
        self.assertEqual(result.returncode, 1)
        self.assertEqual(
            self.lines(result),
            [
                "startup-bytes: FAIL undeclared-read role=planning path=docs/agents/extra.md "
                "source=.agents/skills/plan-pr/SKILL.md fix: add docs/agents/extra.md to every "
                "cell of role planning in docs/engineering/startup-budgets.md and set those "
                "budgets to the new measured values",
                "startup-bytes: FAIL 1 findings",
            ],
        )

    def test_declared_read_passes(self):
        files = self.skill_files("planning", b"Read docs/agents/extra.md now.")
        files["docs/agents/extra.md"] = b"extra\n"
        manifest = base_manifest()
        for tool in TOOLS:
            manifest["cells"]["planning"][tool]["reads"].append(read("docs/agents/extra.md"))
        self.build(self.matching_budgets(manifest, files), files)
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.lines(result), ["startup-bytes: PASS 15 cells"])

    def test_declared_in_one_tool_only(self):
        files = self.skill_files("planning", b"Read docs/agents/extra.md now.")
        files["docs/agents/extra.md"] = b"extra\n"
        manifest = base_manifest()
        manifest["cells"]["planning"]["claude-code"]["reads"].append(read("docs/agents/extra.md"))
        self.build(self.matching_budgets(manifest, files), files)
        result = self.check()
        self.assertEqual(result.returncode, 1)
        fails = self.fail_lines(result)
        self.assertEqual(len(fails), 2)
        self.assertTrue(
            fails[0].startswith(
                "startup-bytes: FAIL undeclared-read role=planning path=docs/agents/extra.md "
            )
        )

    def test_second_body_line_not_extracted(self):
        files = self.skill_files("planning", b"Read nothing.", b"Read docs/agents/extra.md now.\n")
        manifest = self.matching_budgets(base_manifest(), files)
        self.build(manifest, files)
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.lines(result), ["startup-bytes: PASS 15 cells"])

    def test_extraction_boundaries(self):
        body = b"`AGENTS.md` xdocs/agents/a.md docs/agents/b.mdx docs/agents/c.md."
        files = self.skill_files("planning", body)
        manifest = self.matching_budgets(base_manifest(), files)
        self.build(manifest, files)
        result = self.check()
        self.assertEqual(result.returncode, 1)
        # AGENTS.md is declared in every planning cell, so only c.md is reported;
        # a.md and b.mdx are not extracted at all.
        fails = self.fail_lines(result)
        self.assertEqual(len(fails), 2)
        self.assertTrue(
            fails[0].startswith(
                "startup-bytes: FAIL undeclared-read role=planning path=docs/agents/c.md "
            )
        )
        # With AGENTS.md dropped from one planning cell, the extracted set shows in
        # full: exactly AGENTS.md and docs/agents/c.md, in path order.
        with self.subTest("extracted set"):
            self.repo = Repo(self)
            manifest = base_manifest()
            cell = manifest["cells"]["planning"]["codex"]
            cell["reads"] = [r for r in cell["reads"] if r["path"] != "AGENTS.md"]
            self.build(self.matching_budgets(manifest, files), files)
            result = self.check()
            self.assertEqual(result.returncode, 1)
            self.assertEqual(
                [line.split(" ")[4] for line in self.fail_lines(result)[:-1]],
                ["path=AGENTS.md", "path=docs/agents/c.md"],
            )
        # Real skill read lines wrap paths in backticks; both root files and a
        # backtick-wrapped docs/agents path must be extracted.
        with self.subTest("backticks"):
            self.repo = Repo(self)
            files = self.skill_files(
                "planning", b"Read `CLAUDE.md`, `AGENTS.md` and `docs/agents/d.md` first."
            )
            manifest = self.matching_budgets(base_manifest(), files)
            self.build(manifest, files)
            result = self.check()
            self.assertEqual(result.returncode, 1)
            self.assertEqual(
                [line.split(" ")[4] for line in self.fail_lines(result)[:-1]],
                ["path=CLAUDE.md", "path=docs/agents/d.md"],
            )

    def test_cold_review_rubric_row(self):
        text = (
            b"---\nname: x\n---\nRead nothing.\n"
            b"| anything | docs/agents/rubric.md in full |\n"
        )
        files = {SKILLS["cold-review"]: text}
        manifest = self.matching_budgets(base_manifest(), files)
        self.build(manifest, files)
        result = self.check()
        self.assertEqual(result.returncode, 1)
        fails = self.fail_lines(result)
        self.assertEqual(len(fails), 2)
        self.assertTrue(
            fails[0].startswith(
                "startup-bytes: FAIL undeclared-read role=cold-review path=docs/agents/rubric.md "
                "source=.agents/skills/repo-review/SKILL.md "
            )
        )

    def test_extraction_failed(self):
        cases = {
            "plan-check": {SKILLS["plan-check"]: b"Read nothing.\n"},
            "cold-review": {SKILLS["cold-review"]: SKILL_TEXT},
        }
        for role, files in cases.items():
            with self.subTest(role=role):
                self.repo = Repo(self)
                self.build(self.matching_budgets(base_manifest(), files), files)
                for command in ("check", "measure"):
                    result = self.repo.run(command, "--rev", "HEAD")
                    self.assertEqual(result.returncode, 2)
                    self.assertTrue(
                        result.stderr.startswith(
                            f"startup-bytes: error: extraction-failed {SKILLS[role]}: "
                        ),
                        result.stderr,
                    )

    # ------------------------------------------------------------ R7 and R8

    def test_symlink_rejected(self):
        manifest = base_manifest()
        manifest["cells"]["implementation"]["codex"]["reads"].append(read("docs/agents/link.md"))
        self.build(manifest, symlinks={"docs/agents/link.md": "../../AGENTS.md"})
        result = self.check()
        self.assertEqual(result.returncode, 1)
        self.assertEqual(
            self.lines(result),
            [
                "startup-bytes: FAIL not-regular-file role=implementation tool=codex "
                "path=docs/agents/link.md fix: name the regular file the role reads, not a "
                "symbolic link or directory",
                "startup-bytes: FAIL 1 findings",
            ],
        )
        with self.subTest("directory"):
            self.repo = Repo(self)
            manifest = base_manifest()
            manifest["cells"]["plan-check"]["codex"]["reads"].append(read("docs/agents"))
            self.build(manifest, {"docs/agents/one.md": b"one\n"})
            result = self.check()
            self.assertEqual(result.returncode, 1)
            self.assertIn(
                "startup-bytes: FAIL not-regular-file role=plan-check tool=codex "
                "path=docs/agents fix: name the regular file the role reads, not a symbolic "
                "link or directory",
                self.lines(result),
            )

    def test_not_utf8(self):
        manifest = base_manifest()
        manifest["cells"]["control-session"]["antigravity"]["reads"].append(
            read("docs/agents/bad.md")
        )
        self.build(manifest, {"docs/agents/bad.md": b"\xff\xfe"})
        result = self.check()
        self.assertEqual(result.returncode, 1)
        self.assertEqual(
            self.lines(result),
            [
                "startup-bytes: FAIL not-utf8 role=control-session tool=antigravity "
                "path=docs/agents/bad.md fix: save the file as UTF-8",
                "startup-bytes: FAIL 1 findings",
            ],
        )

    # ------------------------------------------------------------ R9 and the manifest block

    def test_manifest_invalid(self):
        def mutate(change):
            manifest = base_manifest()
            change(manifest)
            return json.dumps(manifest, indent=2)

        def set_reads(field, value):
            def change(manifest):
                manifest["cells"]["planning"]["codex"]["reads"][0][field] = value
            return change

        def set_budget(value):
            def change(manifest):
                manifest["cells"]["planning"]["codex"]["budget"] = value
            return change

        valid = json.dumps(base_manifest(), indent=2)
        cases = {
            "duplicate key": valid.replace('"version": 1,', '"version": 1,\n  "version": 1,', 1),
            "version 2": mutate(lambda m: m.update(version=2)),
            "roles reordered": mutate(lambda m: m.update(roles=list(reversed(ROLES)))),
            "unknown tool": mutate(lambda m: m["cells"]["planning"].update(cursor={"reads": []})),
            "missing cell": mutate(lambda m: m["cells"]["planning"].pop("codex")),
            "loading maybe": mutate(set_reads("loading", "maybe")),
            "empty basis": mutate(set_reads("basis", "")),
            "duplicate path": mutate(
                lambda m: m["cells"]["planning"]["codex"]["reads"].append(read("AGENTS.md"))
            ),
            "dot-dot path": mutate(set_reads("path", "docs/../AGENTS.md")),
            "leading slash": mutate(set_reads("path", "/AGENTS.md")),
            "budget -1": mutate(set_budget(-1)),
            "budget 1.5": mutate(set_budget(1.5)),
            "budget true": mutate(set_budget(True)),
            "NaN": valid.replace('"budget": 40', '"budget": NaN', 1),
        }
        for name, text in cases.items():
            with self.subTest(name):
                self.assertNotEqual(text, valid)
                self.repo = Repo(self)
                self.repo.commit(base_files(), raw_page=page(text))
                for command in ("check", "measure"):
                    result = self.repo.run(command, "--rev", "HEAD")
                    self.assertEqual(result.returncode, 2, result.stdout)
                    self.assertTrue(
                        result.stderr.startswith("startup-bytes: error: manifest-invalid"),
                        result.stderr,
                    )

    def test_manifest_block(self):
        body = json.dumps(base_manifest(), indent=2)
        cases = {
            "no block": "Fixture.\n\n" + body + "\n",
            "two blocks": "```json\n" + body + "\n```\n\n```json\n" + body + "\n```\n",
            "not closed": "Fixture.\n\n```json\n" + body + "\n",
            "leading space": "Fixture.\n\n ```json\n" + body + "\n```\n",
        }
        for name, text in cases.items():
            with self.subTest(name):
                self.repo = Repo(self)
                self.repo.commit(base_files(), raw_page=text.encode("utf-8"))
                result = self.check()
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stderr.strip(), BLOCK_ERROR)
        with self.subTest("other info string ignored"):
            self.repo = Repo(self)
            text = "```text\nnot json\n```\n\n```json\n" + body + "\n```\n"
            self.repo.commit(base_files(), raw_page=text.encode("utf-8"))
            result = self.check()
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_manifest_crlf(self):
        self.repo.commit(
            base_files(), raw_page=page(json.dumps(base_manifest(), indent=2), newline="\r\n")
        )
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.lines(result), ["startup-bytes: PASS 15 cells"])

    # ------------------------------------------------------------ CLI

    def test_usage_errors(self):
        self.build()
        absent = str(self.repo.path / "absent.md")
        cases = [
            (["measure"], "startup-bytes: error: "),
            (["frobnicate", "--rev", "HEAD"], "startup-bytes: error: "),
            (["check", "--rev", "HEAD", "--manifest", absent], "startup-bytes: error: manifest-missing "),
        ]
        for args, prefix in cases:
            with self.subTest(args=args):
                result = self.repo.run(*args)
                self.assertEqual(result.returncode, 2)
                self.assertTrue(result.stderr.startswith(prefix), result.stderr)

    def test_check_requires_budget(self):
        manifest = base_manifest()
        del manifest["cells"]["planning"]["claude-code"]["budget"]
        self.build(manifest)
        result = self.check()
        self.assertEqual(result.returncode, 2)
        self.assertEqual(
            result.stderr.strip(),
            "startup-bytes: error: manifest-invalid cells.planning.claude-code: budget required",
        )
        self.assertEqual(self.measure().returncode, 0)

    def test_bad_revision(self):
        self.build()
        result = self.repo.run("check", "--rev", "deadbeef")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stderr.strip(), "startup-bytes: error: bad-revision deadbeef")

    def test_manifest_from_rev(self):
        rev = self.build()
        wrong = base_manifest()
        wrong["cells"]["planning"]["codex"]["budget"] = 1
        self.repo.write({MANIFEST: page(json.dumps(wrong, indent=2))})
        result = self.repo.run("check", "--rev", rev)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.lines(result), ["startup-bytes: PASS 15 cells"])

    def test_manifest_flag(self):
        self.build()
        wrong = base_manifest()
        wrong["cells"]["planning"]["codex"]["budget"] = 1
        path = self.repo.path / "wrong.md"
        path.write_bytes(page(json.dumps(wrong, indent=2)))
        result = self.check("--manifest", str(path))
        self.assertEqual(result.returncode, 1)
        self.assertEqual(len(self.fail_lines(result)), 2)

    def test_working_tree_not_read(self):
        self.build()
        self.repo.write({"AGENTS.md": b"0123456789 and much more text in the working tree"})
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stdout)
        measured = self.measure()
        self.assertIn("| planning | claude-code | 40 | 2 | 0 |", measured.stdout.splitlines())

    # ------------------------------------------------------------ Output order

    def test_finding_order(self):
        files = self.skill_files("planning", b"Read docs/agents/extra.md now.")
        files["docs/agents/extra.md"] = b"extra\n"
        manifest = self.matching_budgets(base_manifest(), files)
        manifest["cells"]["implementation"]["codex"]["reads"].append(read("docs/agents/gone.md"))
        manifest["cells"]["planning"]["claude-code"]["budget"] = 1
        self.build(manifest, files)
        result = self.check()
        self.assertEqual(result.returncode, 1)
        kinds = [line.split(" ")[2] for line in self.fail_lines(result)[:-1]]
        self.assertEqual(kinds, ["missing-file", "undeclared-read", "over-budget"])
        self.assertEqual(self.lines(result)[-1], "startup-bytes: FAIL 3 findings")


if __name__ == "__main__":
    unittest.main()
