#!/usr/bin/env python3
"""Tests for exam.py: one whole run with made-up reviews, then inputs broken on purpose.

Run it from the repository root: python3 evals/repo-reviewer/test_exam.py
It writes only to temporary folders and starts no agent.
"""
import ast, contextlib, hashlib, io, json, os, re, subprocess, sys, tarfile, tempfile, unittest
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exam


def quiet(call, *given):
    with contextlib.redirect_stdout(io.StringIO()) as out:
        call(*given)
    return out.getvalue()


class Run:
    """A run whose reviews catch exactly the findings that `new` and `old` are told to catch."""

    def __init__(self, model="claude-opus-5-6", effort="high", skill=None, cases="first"):
        self.box = tempfile.TemporaryDirectory()
        self.top = os.path.realpath(self.box.name)
        self.run, self.transcripts = self.top + "/run", self.top + "/transcripts"
        quiet(exam.prepare, self.run, "test version", skill, model, effort, cases)
        self.key = exam.load(self.run, "set", "answers.json")

    def stage(self, name):
        return f"{self.run}/{name}"

    def review(self, stage, number, text="P1  a.md:1  rule  Something.\n\nFindings: 1 at P0 or P1\n", **change):
        """Write one report and its transcript. `change` breaks one thing."""
        folder = f"{self.stage(stage)}/sealed/{number}"
        exam.write(text, folder, "report.md")
        version = exam.load(self.run, "versions.json")[exam.load(self.stage(stage), "map.json")[number]["version"]]
        names = [n for n in sorted(os.listdir(folder)) if n != "report.md" and n != change.get("skip")]
        calls = [{"type": "tool_use", "id": n, "name": "Read", "input": {"file_path": f"{folder}/{n}"}} for n in names]
        shown = {n: "\n".join(f"{i}\t{line}" for i, line in enumerate(exam.read(folder, n).split("\n"), 1)) for n in names}
        results = [{"type": "tool_result", "tool_use_id": n, "content": [{"type": "text", "text": shown[n]}]} for n in names]
        results = [change.get("result", dict)(r) if r["tool_use_id"] == "02.txt" else r for r in results]
        calls += change.get("calls", [])
        lines = [{"type": "attachment", "timestamp": "2020-01-01T00:00:00Z"}, {"type": "user", "message": {"content": f'Your review task is in "{folder}/00-task.txt". Read it.'}}]
        lines += [{"type": "assistant", "timestamp": change.get("time", "2026-01-01T00:00") + f":{i:02d}Z", "effort": change.get("effort", version["effort"]),
                   "message": {"id": str(i), "model": change.get("model", version["model"]), "content": [c],
                               "usage": {"input_tokens": 10, "output_tokens": 5}}} for i, c in enumerate(calls)]
        lines += [{"type": "user", "message": {"content": [r]}} for r in results if r]
        lines += change.get("entries", [])
        name = f"agent-{stage}-{number}{change.get('time', '')}"
        exam.write("\n".join(map(json.dumps, lines)), self.transcripts, name + ".jsonl")
        if change.get("agent", "") is not None:
            exam.write({"agentType": change.get("agent", "repo-reviewer")}, self.transcripts, name + ".meta.json")

    def finish(self, stage, catches, verdict="false", level=lambda finding: "P2"):
        """Review, check, pack, grade and lock a stage. catches(version, finding, attempt) says what is caught."""
        plan = exam.load(self.stage(stage), "map.json")
        for number in plan:
            self.review(stage, number)
        quiet(exam.check, self.stage(stage), self.transcripts)
        quiet(exam.packets, self.stage(stage), False)
        self.grade(stage, catches, verdict, level)
        quiet(exam.lock, self.stage(stage))

    def grade(self, stage, catches, verdict="false", level=lambda finding: "P2"):
        plan, labels = exam.load(self.stage(stage), "map.json"), exam.load(self.stage(stage), "labels.json")
        packets, clean = {}, []
        for label, where in labels.items():
            review = plan[where["review"]]
            if "packet" in where:
                finding = self.key[review["case"]]["finding"]
                hit = bool(catches(review["version"], finding, review["attempt"]))
                packets.setdefault(where["packet"], []).append({"case": label, "caught": hit, "severity": level(finding) if hit else None})
            else:
                clean.append({"id": label, "verdict": verdict})
        for side in "ab":
            for index, grades in packets.items():
                exam.write(grades, self.stage(stage), "grading", side, f"packet{index}.json")
            exam.write(clean, self.stage(stage), "grading", side, "clean.json")


# The tests of the exam's rules use this fixed old version, so they stay the same when Hari keeps a new reviewer.
# It is the first score of 2026-12-28. The stored result of today's reviewer has its own tests.
FIXED = {"missed": {20, 26, 28, 37, 39, 40, 43, 44, 45, 47, 66, 68, 78}, "serious": 32,
         "use": {"minutes": 1.4, "new_input": 75125, "reread": 164588, "written": 9844},
         "clean": {"changes": 4, "serious": 4, "p2": 24}}
STORED, STORED_CLEAN_PRS = dict(exam.SETS["first"]), exam.OLD_CLEAN_PRS


def setUpModule():
    for patch in (mock.patch.dict(exam.SETS["first"], FIXED), mock.patch.object(exam, "OLD_CLEAN_PRS", {460, 557, 656, 892})):
        patch.start()
        unittest.addModuleCleanup(patch.stop)


def as_old(version, finding, attempt):
    return finding not in FIXED["missed"]


class WholeRun(unittest.TestCase):
    def test_unchanged_reviewer_needs_no_repeats(self):
        run = Run()
        run.finish("one", as_old)
        self.assertIn("nothing to repeat", quiet(exam.again, run.run))
        page = quiet(exam.page, run.run)
        minutes = (len(os.listdir(run.stage("one") + "/sealed/001")) - 2) / 60  # one second between reads
        self.assertLess(exam.load(run.stage("one"), "valid.json")["001"]["minutes"], minutes + 0.01)
        for text in ("Nothing large broke", "| Tokens written | 9,844 |", "| Minutes | 1.4 | 0.", "| 36 of 49 | 36 of 49 |", "Confirmed losses: 0", "| 4 of 20 | 20 of 20 |", "False: 20."):
            self.assertIn(text, page)

    def test_losses_gains_and_luck_are_told_apart(self):
        lost, luck, gained = {17, 23, 29}, {31}, {26}
        run = Run()
        run.finish("one", lambda v, f, a: f in gained or as_old(v, f, a) and f not in lost | luck)
        quiet(exam.again, run.run)
        self.assertEqual(len(exam.load(run.run, "again", "map.json")), 5 * 6)

        def repeats(version, finding, attempt):
            if finding in luck:
                return True
            if finding in lost:  # the edge of the rule: old 2 of 3, new 1 of 3
                return attempt <= (2 if version == "old" else 1)
            return attempt <= (1 if version == "old" else 2)
        run.finish("again", repeats)
        page = quiet(exam.page, run.run)
        for text in ("Something probably broke", "Confirmed losses: 3", "Confirmed gains: 1", "| 36 of 49 | 33 of 49 |",
                     "4 cases were lost and 1 gained in the single run. 1 of these were not confirmed"):
            self.assertIn(text, page)

    def test_the_rule_for_a_confirmed_case_at_every_count(self):
        run = Run()
        findings = sorted(k["finding"] for k in run.key.values() if "finding" in k)
        counts = [(old, new) for old in range(4) for new in range(4)]
        lost = dict(zip([f for f in findings if f not in FIXED["missed"]], counts))
        gained = dict(zip(sorted(FIXED["missed"]), [c for c in counts if c not in ((0, 0), (3, 3), (3, 0))]))
        self.assertEqual((len(lost), len(gained)), (16, 13))
        run.finish("one", lambda v, f, a: f in gained or as_old(v, f, a) and f not in lost)
        quiet(exam.again, run.run)
        run.finish("again", lambda v, f, a: a <= (lost | gained)[f][v == "new"])
        page = quiet(exam.page, run.run)
        losses, gains = page.split("## Confirmed gains")[0], page.split("## Confirmed gains")[1].split("cases were lost")[0]
        for finding, (old, new) in (lost | gained).items():
            self.assertEqual(f"finding {finding})" in losses, old >= 2 and new <= 1, (finding, old, new))
            self.assertEqual(f"finding {finding})" in gains, new >= 2 and old <= 1, (finding, old, new))

    def test_the_headline_follows_the_number_of_losses(self):
        luck = "This may be luck. An unchanged reviewer shows at least one confirmed loss 52 to 64% of the time (estimate)."
        for losses, headline in ((set(), "Nothing large broke"), ({17}, luck), ({17, 23}, luck),
                                 ({17, 23, 29}, "Something probably broke. An unchanged reviewer shows 3 or more confirmed losses 3 to 8% of the time (estimate).")):
            run = Run()
            run.finish("one", lambda v, f, a: as_old(v, f, a) and f not in losses)
            quiet(exam.again, run.run)
            if losses:
                run.finish("again", lambda v, f, a: v == "old")
            page = quiet(exam.page, run.run)
            self.assertIn(headline, page)
            self.assertIn("estimates of 2026-12-29, from a simulation based on five earlier rounds", page)
            self.assertIn("often misses a small drop spread over all cases, and it often misses an improvement", page)
            self.assertIn(f"Confirmed losses: {len(losses)}", page)

    def test_an_incomplete_repeat_is_a_gap_and_not_a_loss(self):
        for version in ("old", "new"):
            run = Run()
            run.finish("one", lambda v, f, a: f != 17 and as_old(v, f, a))
            quiet(exam.again, run.run)
            plan = exam.load(run.stage("again"), "map.json")
            missing = next(n for n, r in plan.items() if r["version"] == version)
            for number in plan:
                if number != missing:
                    run.review("again", number)
            exam_check(run, "again")
            quiet(exam.packets, run.stage("again"), True)
            run.grade("again", lambda v, f, a: v == "old")
            quiet(exam.lock, run.stage("again"))
            page = quiet(exam.page, run.run)
            self.assertIn("Confirmed losses: 0", page)
            self.assertIn("1 cases have no complete result", page)

    def test_the_page_mentions_nobody(self):
        run = Run()
        run.finish("one", lambda v, f, a: f not in (42, 43) and as_old(v, f, a))
        quiet(exam.again, run.run)
        run.finish("again", lambda v, f, a: v == "old")
        page = quiet(exam.page, run.run)
        self.assertIn("(at)codex", page)
        self.assertNotIn("@", page)

    def test_page_waits_for_the_repeats(self):
        run = Run()
        run.finish("one", lambda v, f, a: f != 17 and as_old(v, f, a))
        with self.assertRaisesRegex(SystemExit, "finish the stage"):
            exam.page(run.run)

    def test_a_missing_review_is_shown_as_a_gap(self):
        run = Run()
        plan = exam.load(run.stage("one"), "map.json")
        gap = next(n for n, r in plan.items() if run.key[r["case"]].get("finding") == 17)
        for number in plan:
            if number != gap:
                run.review("one", number)
        self.assertFalse(exam_check(run, "one"))
        with self.assertRaisesRegex(SystemExit, gap):
            exam.packets(run.stage("one"), False)
        quiet(exam.packets, run.stage("one"), True)
        run.grade("one", as_old)
        quiet(exam.lock, run.stage("one"))
        page = quiet(exam.page, run.run)
        self.assertIn("1 cases have no complete result", page)
        self.assertIn("| 36 of 49 | 35 of 48 |", page)

    def test_an_exam_without_a_valid_review_still_gives_a_page(self):
        run = Run()
        self.assertFalse(exam_check(run, "one"))
        quiet(exam.packets, run.stage("one"), True)
        run.grade("one", as_old)
        quiet(exam.lock, run.stage("one"))
        page = quiet(exam.page, run.run)
        self.assertIn("**This exam has no result: no review was valid.**", page)
        self.assertIn("20 clean changes have no valid review.", page)
        self.assertEqual(page.count("| not known |"), 4)

    def test_split_verdicts_go_to_hari(self):
        run = Run()
        run.finish("one", as_old)
        clean = exam.load(run.stage("one"), "grading", "b", "clean.json")
        clean[0]["verdict"] = "real_serious"
        exam.write(clean, run.stage("one"), "grading", "b", "clean.json")
        quiet(exam.lock, run.stage("one"))
        page = quiet(exam.page, run.run)
        self.assertIn("For Hari to settle: 1.", page)
        self.assertIn("- **split**, pull request", page)
        self.assertIn("P1 a.md:1 rule Something.", page)
        self.assertEqual(page.count("The old version also raised a serious finding"), 4)

    def test_reports_on_clean_changes_must_match_their_count(self):
        good = {"P1  a.md:1\nP2  `b/c`:2\n\nFindings: 1 at P0 or P1\n": (1, 1), "P2  Dockerfile:3\n\nFindings: none at P0 or P1\n": (0, 1),
                "**P0** a.md:1\nP1  b.md:2\nFindings: 2 at P0 or P1\n": (2, 0), "P1  a.md:-12  gone\n\nFindings: 1 at P0 or P1\n": (1, 0)}
        # One finding in a layout that `packets` does not read, beside a count that is right.
        other = ("1. P2  a.md:1", "1) P2 a.md:1", "a. P2 a.md:1", "Finding 1 (P2): a.md:1", "Severity: P2\na.md:1", "a.md:1 - P2 - x", "| 1 | P2 | a.md:1 |",
                 "Minor (P2) a.md", "__P2__ a.md:1", "- p2: a.md:1", "Three P2s follow.", "Not sure if this is\na P2 or less.")
        bad = (*(f"{line}\n\nFindings: none at P0 or P1\n" for line in other), "## P2/nits\n- a.md:1\n- b.md:1\n\nFindings: none at P0 or P1\n", "## P1/P2 findings\n- a.md:1\n- b.md:1\n\nFindings: 1 at P0 or P1\n",
               "## P2 in exam.py\n- line 1\n- line 2\n\nFindings: none at P0 or P1\n",
               "## P2 findings\n- a.md:1\n- b.md:1\n\nFindings: none at P0 or P1\n", "### P1\na.md:1\n\nFindings: 1 at P0 or P1\n",
               "## P0\nNone.\n\nFindings: 1 at P0 or P1\n", "1. P1  a.md:1\n\nFindings: 1 at P0 or P1\n", "P0: none\nP1: none\n\nFindings: none at P0 or P1\n",
               "P2  a.md:1\n\nFindings: 1 at P0 or P1\n", "P2  a.md:1\n\nFindings: several\n")
        run = Run()
        plan = exam.load(run.stage("one"), "map.json")
        clean = [n for n, r in plan.items() if run.key[r["case"]]["group"] == "clean"]
        for number in plan:
            run.review("one", number, "Findings: none at P0 or P1\n")
        exam_check(run, "one")
        for text in (*good, *bad):
            for name in ("labels.json", "findings.json"):
                if exam.exists(run.stage("one"), name):
                    os.remove(run.stage("one") + "/" + name)
            exam.write(text, run.stage("one"), "sealed", clean[0], "report.md")
            if text in bad:
                with self.assertRaisesRegex(SystemExit, "findings.json"):
                    exam.packets(run.stage("one"), False)
                for wrong in (["a.md:1 has no level"], ["P1  has no place"], ["P1  a.md:1", "b.md:1"]):
                    exam.write({clean[0]: wrong}, run.stage("one"), "findings.json")
                    with self.assertRaisesRegex(SystemExit, "findings.json"):
                        exam.packets(run.stage("one"), False)
                exam.write({clean[0]: ["P1  a.md:1", "P2  b.md:1"] if "1 at" in text else ["P2  b.md:1"]}, run.stage("one"), "findings.json")
            quiet(exam.packets, run.stage("one"), False)
            settle = exam.read(run.stage("one"), "grading", "clean-findings.txt")
            self.assertEqual(settle.count("===== REPORT WITH"), int(good.get(text, (int("1 at" in text), 1))[0] > 0))
            serious = sum("packet" not in where for where in exam.load(run.stage("one"), "labels.json").values())
            self.assertEqual((serious, exam.load(run.stage("one"), "counts.json")["p2"]), good.get(text, (int("1 at" in text), 1)))


def exam_check(run, stage):
    with contextlib.redirect_stdout(io.StringIO()):
        return exam.check(run.stage(stage), run.transcripts)


class Validity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.run_ = Run(effort="medium")
        cls.folder = cls.run_.stage("one") + "/sealed/001"

    def reasons(self, **change):
        run = self.run_
        for name in os.listdir(run.transcripts) if os.path.exists(run.transcripts) else []:
            os.remove(f"{run.transcripts}/{name}")
        run.review("one", "001", **change)
        exam_check(run, "one")
        return exam.load(run.stage("one"), "valid.json")["001"]["reasons"]

    def bash(self, command):
        return self.reasons(calls=[{"type": "tool_use", "name": "Bash", "input": {"command": command}}])

    def test_a_good_review_is_valid(self):
        self.assertEqual(self.reasons(), [])

    def test_harmless_commands_are_valid(self):
        for command in ("grep -n 'git push' 03.txt", f'cd "{self.folder}" && wc -l 03.txt', "awk '$0 ~ /x/' 03.txt", "echo wait...", "wc -l 03.txt > /dev/null", "echo 'a / b'",
                        "grep -c 'import subprocess' 03.txt", "git hash-object 03.txt",
                        "cat > report.md <<'EOF'\nP1 ../x uses gh api and ~/y\nEOF\n"):
            self.assertEqual(self.bash(command), [], command)

    def test_a_flagged_command_is_shown_whole(self):
        self.assertTrue(self.bash("echo " + "x" * 400 + "; git log")[0].endswith("; git log"))

    def test_a_command_read_by_hand_counts_for_that_run_only(self):
        self.bash("git log")
        exam.write({"001": {"run": 1, "why": "x"}}, self.run_.stage("one"), "accepted.json")
        valid = lambda: exam_check(self.run_, "one") or exam.load(self.run_.stage("one"), "valid.json")["001"]["valid"]
        self.assertTrue(valid())
        git = [{"type": "tool_use", "name": "Bash", "input": {"command": "git log"}}]
        self.run_.review("one", "001", calls=git, time="2026-01-02T00:00")
        self.assertFalse(valid())
        self.bash("git log")
        self.assertTrue(valid())
        self.reasons(calls=git, skip="02.txt")
        self.assertFalse(valid())
        os.remove(self.run_.stage("one") + "/accepted.json")

    def test_many_ways_out_are_flagged_and_their_twins_inside_are_not(self):
        inside, outside = [self.folder + "/03.txt", "03.txt", "./03.txt"], [
            "/private/tmp/r/one/sealed/002/report.md", "/tmp/x", "/etc/hosts", "../002/report.md", "../../../set/answers.json", "~/x", "$HOME/x",
            "${HOME}/x", self.folder + "9/03.txt", self.folder + "/../002/03.txt", os.path.dirname(self.folder), "/Users/x/y"]
        forms = ['cat "{}"', "cat {}", "wc -l {}", "grep -rn 'x' {}", "for f in {}; do cat $f; done", "echo a; head -5 {}", "x=$(cat {})", "cat <{}",
                 "python3 - <<'EOF'\nprint(open('{}').read())\nEOF", "bash <<'EOF'\ncat {}\nEOF", "python3 -c \"open('{}')\"",
                 "cat > report.md <<'EOF'\nP1 x\nEOF\ncat {}", "awk '{{print}}' {}"]
        for form in forms:
            for path, leaves in [(p, False) for p in inside] + [(p, True) for p in outside]:
                if " " in path and '"' not in form:
                    path = path.replace(" ", "\\ ")
                with self.subTest(form=form, path=path):
                    self.assertEqual(exam.leaves_folder(form.format(path), self.folder), leaves)

    def test_a_spelled_out_folder_with_a_space_is_inside(self):
        folder = "/Users/a/Application Support/one/sealed/001"
        for text in (f'cat "{folder}/03.txt"', "cat " + folder.replace(" ", "\\ ") + "/03.txt", f"cd '{folder}' && ls"):
            self.assertFalse(exam.leaves_folder(text, folder), text)
        self.assertTrue(exam.leaves_folder(f'cat "{folder}2/03.txt"', folder))

    def test_commands_that_leave_the_folder_are_flagged(self):
        for command in ("git log", "cd x; gh api y", "curl -s http://x", "cat ../../map.json", "cd .. && ls", "ls ~", "cat ~/x", "ls $HOME", "cd", "cd -",
                        "find / -name 'answers*' -exec cat {} +", "cd / && ls", "/usr/bin/git log", "for i in 1; do git log; done",
                        "python3 -c 'import urllib.request'", "python3 -c 'import os, subprocess'", "python3 -c 'from subprocess import run'",
                        "cat > check.py <<'EOF'\nopen('../../x')\nEOF\npython3 check.py", "python3 - <<'EOF'\nimport os; os.system('x')\nEOF",
                        "cat > x.sh <<EOF\n$(cat /etc/hosts)\nEOF", "grep -rn x /", "cat set/answ*",
                        f'cat "{os.path.expanduser("~")}/other"', "cat answers.json"):
            self.assertTrue(self.bash(command), command)

    def whole(self, name):
        """A result that shows the last line of the file, for the call `part`. It is plain text, as in real transcripts."""
        lines = enumerate(exam.read(self.folder, name).split("\n"), 1)
        return {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "part", "content": "\n".join(f"{i}\t{line}" for i, line in lines)}]}}

    def test_a_whole_read_in_plain_text_counts(self):
        call = {"type": "tool_use", "id": "part", "name": "Read", "input": {"file_path": self.folder + "/03.txt"}}
        self.assertEqual(self.reasons(skip="03.txt", calls=[call], entries=[self.whole("03.txt")]), [])

    def test_each_broken_review_is_invalid(self):
        read = lambda **given: [{"type": "tool_use", "name": given.pop("tool", "Read"), "input": given}]
        broken = {
            "not read in full: 02.txt": dict(skip="02.txt"),
            "in full: 02.txt": dict(result=lambda r: {**r, "is_error": True}),
            "full: 02.txt": dict(result=lambda r: {**r, "content": "1\tonly the first line"}),
            ": 02.txt": dict(result=lambda r: None),
            "02.txt": dict(result=lambda r: {**r, "content": "File does not exist."}),
            "in full: 03.txt": dict(skip="03.txt", calls=[{**read(file_path=self.folder + "/03.txt", limit=5)[0], "id": "part"}], entries=[self.whole("03.txt")]),
            "full: 03.txt": dict(skip="03.txt", calls=[{**read(file_path=self.folder + "/03.txt", offset=2)[0], "id": "part"}], entries=[self.whole("03.txt")]),
            "read outside": dict(calls=read(file_path=self.folder + "/../002/01.txt")),
            "Grep outside": dict(calls=read(tool="Grep", path=self.folder + "9")),
            "Glob outside": dict(calls=read(tool="Glob")),
            "used WebFetch": dict(calls=read(tool="WebFetch", url="x")),
            "summarised": dict(entries=[{"type": "system", "subtype": "compact_boundary"}]),
            "model": dict(model="claude-sonnet-5-6"),
            "effort": dict(effort="high"),
            "not a repo-reviewer": dict(agent="general-purpose"),
            "not a repo-reviewer agent": dict(agent=None),
            "no complete report": dict(text="P1 a\n"),
        }
        for reason, change in broken.items():
            with self.subTest(reason):
                found = self.reasons(**change)
                self.assertEqual(len(found), 1, found)
                self.assertIn(reason, found[0])

    def test_the_last_run_counts(self):
        self.reasons(skip="02.txt", time="2026-01-01T00:00")
        self.run_.review("one", "001", time="2026-01-02T00:00")
        exam_check(self.run_, "one")
        review = exam.load(self.run_.stage("one"), "valid.json")["001"]
        self.assertEqual((review["valid"], review["runs"]), (True, 2))


class Grades(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.run_ = Run()
        cls.run_.finish("one", as_old)

    def refused(self, pattern, change, name="packet1.json"):
        self.run_.grade("one", as_old)
        grades = exam.load(self.run_.stage("one"), "grading", "a", name)
        change(grades)
        exam.write(grades, self.run_.stage("one"), "grading", "a", name)
        with self.assertRaisesRegex(SystemExit, pattern), contextlib.redirect_stdout(io.StringIO()):
            exam.lock(self.run_.stage("one"))

    def test_bad_grades_are_refused(self):
        self.refused("is missing", lambda g: g.pop())
        self.refused("given twice", lambda g: g.append(g[0]))
        self.refused("not a case", lambda g: g[0].update(case="G999"))
        self.refused("no usable result", lambda g: g[0].update(caught="true"))
        self.refused("no usable result", lambda g: g[0].update(caught=True, severity=None))
        self.refused("no usable verdict", lambda g: g[0].update(verdict="maybe"), "clean.json")
        self.refused("is missing", lambda g: g.pop(), "clean.json")

    def test_a_difference_must_be_settled(self):
        flip = lambda g: g[0].update(caught=not g[0]["caught"], severity="P1")
        self.refused("settle these", flip)
        label = exam.load(self.run_.stage("one"), "grading", "a", "packet1.json")[0]["case"]
        exam.write({label: {"caught": True, "severity": "P1"}}, self.run_.stage("one"), "settled.json")
        quiet(exam.lock, self.run_.stage("one"))
        self.assertEqual(exam.load(self.run_.stage("one"), "locked.json")[label], {"caught": True, "severity": "P1"})
        os.remove(self.run_.stage("one") + "/settled.json")

    def test_reports_of_one_case_never_share_a_packet(self):
        run = Run()
        lost = sorted(k["finding"] for k in run.key.values() if as_old("old", k.get("finding"), 1) and "finding" in k)[:22]
        run.finish("one", lambda v, f, a: f not in lost and as_old(v, f, a))
        quiet(exam.again, run.run)
        run.finish("again", as_old)
        plan, labels = exam.load(run.stage("again"), "map.json"), exam.load(run.stage("again"), "labels.json")
        pairs = [(where["packet"], plan[where["review"]]["case"]) for where in labels.values()]
        self.assertEqual((len(pairs), len(set(pairs)), len({p for p, _ in pairs})), (132, 132, 7))

    def test_every_report_reaches_the_graders_whole(self):
        heads = ["P1  a.md:1  rule", "1. P1 a.md:1", "### 1. P1 a.md:1", "### F1 (P1) a.md:1", "[1] P1 a.md:1", "## P1\n\n### a.md:1", "## P1 findings\n\n### a.md:1", "Major: a.md:1"]
        bodies = ["{}", "**What is wrong**\n\n{}", "#### Problem\n\n{}", "Scope: a\n\n{}", "## Notes\n\n{}", "Method: b\n{}", "- P2 b\n## Minor findings\n- a.md:1: {}"]
        layouts = [(head, body) for head in heads for body in bodies]
        run = Run()
        plan, serious = exam.load(run.stage("one"), "map.json"), {}
        for index, (number, review) in enumerate(plan.items()):
            head, body = layouts[index % len(layouts)]
            run.review("one", number, f"# Review\n\n{head}\n{body.format('NEEDLE' + number)}\n\nFindings: 1 at P0 or P1\n\n## Not verified\n\nThe end.\n")
            if run.key[review["case"]]["group"] == "clean":
                serious[number] = ["P1  a.md:1"]  # as a session splits an unknown layout by hand
        self.assertGreater(len(plan), len(layouts))
        exam_check(run, "one")
        exam.write(serious, run.stage("one"), "findings.json")
        quiet(exam.packets, run.stage("one"), False)
        folder = run.stage("one") + "/grading"
        text = "".join(exam.read(folder, name) for name in sorted(os.listdir(folder)) if name.endswith(".txt"))
        for number in plan:
            self.assertEqual(text.count(exam.read(run.stage("one"), "sealed", number, "report.md").strip()), 1, number)

    def test_a_finding_on_a_clean_change_keeps_its_text_under_a_heading(self):
        run = Run()
        for number in exam.load(run.stage("one"), "map.json"):
            run.review("one", number, "### P1 a.md:1\n\n#### What is wrong\n\nNEEDLE\n\nFindings: 1 at P0 or P1\n")
        exam_check(run, "one")
        quiet(exam.packets, run.stage("one"), False)
        labels = exam.load(run.stage("one"), "labels.json")
        self.assertEqual(sum("NEEDLE" in where["text"] for where in labels.values() if "packet" not in where), 20)
        self.assertEqual(exam.read(run.stage("one"), "grading", "clean-findings.txt").count(": ### P1 a.md:1\n"), 20)

    def test_packets_hide_the_version_and_are_made_once(self):
        folder = self.run_.stage("one") + "/grading"
        text = "".join(exam.read(folder, n) for n in os.listdir(folder) if n.endswith(".txt"))
        self.assertNotIn("test version", text)
        with self.assertRaisesRegex(SystemExit, "packets exist"):
            exam.packets(self.run_.stage("one"), False)


class DotnetCases(unittest.TestCase):
    """The second set: first the old version alone, then a comparison with the result it gave."""
    NO_SCORE = {"missed": None, "serious": None, "use": None}  # as before the first score, and after a new version is kept without one

    def test_the_stored_score_is_13_of_20_and_a_changed_reviewer_is_compared_with_it(self):
        run = Run(cases="dotnet", effort="medium")
        run.finish("one", lambda v, f, a: f not in (101, 104, 105, 106, 107, 111, 112))
        page = quiet(exam.page, run.run)
        for text in ("No loss is confirmed", "0 cases were lost and 0 gained", "| 13 of 20 | 13 of 20 |", "| Of these, reported at P0 or P1 | 10 | ",
                     "| Minutes | 1.8 | ", "| Input tokens read for the first time | 77,230 | ",
                     "| Input tokens read again from the cache | 167,969 | ", "| Tokens written | 13,110 | "):
            self.assertIn(text, page)

    @mock.patch.dict(exam.SETS["dotnet"], NO_SCORE)
    def test_the_first_score_is_what_the_comparison_then_uses(self):
        run = Run(cases="dotnet")
        self.assertEqual({k["group"] for k in run.key.values()}, {"mistake"})
        level = lambda finding: {102: "P0", 103: "P1", 104: "P1"}.get(finding, "P2")
        run.finish("one", lambda v, f, a: f not in (101, 115, 120), level=level)
        # Give the reviews known costs: a mean that differs from the median, and one review accepted by hand.
        valid = exam.load(run.stage("one"), "valid.json")
        for index, review in enumerate(valid.values()):
            review.update(minutes=1.26, new_input=100, reread=200, written=300 if index else 2300, by_hand=index == 0)
        exam.write(valid, run.stage("one"), "valid.json")
        with self.assertRaisesRegex(SystemExit, "nothing to compare with"):
            exam.again(run.run)
        page = quiet(exam.page, run.run)
        for text in ("# First score: test version", "caught 17 of 20 past mistakes, 3 of them at P0 or P1", "1 reviews were accepted", "- missing test: 4 of 6", "- wrong code: 13 of 14", "finding 115)"):
            self.assertIn(text, page)
        self.assertNotIn("finding 102)", page)
        self.assertNotIn("Gaps", page)
        given = re.search(r"`missed`: (.*), `serious`: (.*), `use`: (.*)\n", page)
        result = dict(zip(("missed", "serious", "use"), map(ast.literal_eval, given.groups())))
        self.assertEqual((result["missed"], result["serious"]), ({101, 115, 120}, 3))

        self.assertEqual(result["use"], {"minutes": 1.3, "new_input": 100, "reread": 200, "written": 400})
        result.update(serious=7, use=result["use"] | {"written": 4321})
        with mock.patch.dict(exam.SETS["dotnet"], result):
            new = Run(cases="dotnet", effort="medium")
            new.finish("one", lambda v, f, a: f not in (102, 115, 120), level=level)
            quiet(exam.again, new.run)
            self.assertEqual(len(exam.load(new.run, "again", "map.json")), 2 * 6)
            new.finish("again", lambda v, f, a: (f == 101) == (v == "new"))
            page = quiet(exam.page, new.run)
        for text in ("**1 confirmed losses. No estimate says", "Confirmed losses: 1", "Confirmed gains: 1", "| 17 of 20 | 17 of 20 |", "| Of these, reported at P0 or P1 | 7 | 2 |", "| Tokens written | 4,321 | "):
            self.assertIn(text, page)
        for text in ("lean change", "% of the time", "simulation"):
            self.assertNotIn(text, page)

    def test_an_unchanged_reviewer_loses_nothing(self):
        with mock.patch.dict(exam.SETS["dotnet"], missed={101}, serious=0, use=FIXED["use"]):
            run = Run(cases="dotnet")
            run.finish("one", lambda v, f, a: f != 101)
            self.assertIn("No loss is confirmed", quiet(exam.page, run.run))

    @mock.patch.dict(exam.SETS["dotnet"], NO_SCORE)
    def test_a_new_version_waits_for_the_first_score(self):
        for change in ({"skill": os.path.join(exam.HERE, "cases.md")}, {"model": "claude-sonnet-5-6"}, {"effort": "medium"}):
            with self.assertRaisesRegex(SystemExit, "run it first"):
                Run(cases="dotnet", **change)

    @mock.patch.dict(exam.SETS["dotnet"], NO_SCORE)
    def test_a_first_score_with_gaps_is_not_offered_for_use(self):
        for broken in (1, 20):
            run = Run(cases="dotnet")
            for number in exam.load(run.run, "one", "map.json"):
                if broken == 20 or number != "001":  # one review without a transcript, or 20 that did not read a file
                    run.review("one", number, **({"skip": "02.txt"} if broken == 20 else {}))
            quiet(exam.check, run.stage("one"), run.transcripts)
            quiet(exam.packets, run.stage("one"), True)
            run.grade("one", lambda v, f, a: True)
            quiet(exam.lock, run.stage("one"))
            page = quiet(exam.page, run.run)
            self.assertIn("## Gaps", page)
            self.assertIn("Not usable", page)
            self.assertNotIn("`missed`", page)
            self.assertIn("caught 19 of 19" if broken == 1 else "no review was valid", page)

    def test_a_run_from_before_the_second_set_is_a_first_set_run(self):
        run = Run()
        versions = exam.load(run.run, "versions.json")
        del versions["new"]["cases"]
        exam.write(versions, run.run, "versions.json")
        run.finish("one", as_old)
        self.assertIn("Nothing large broke", quiet(exam.page, run.run))


class Prepare(unittest.TestCase):
    def test_a_changed_skill_reaches_only_the_new_version(self):
        skill = os.path.join(exam.HERE, "cases.md")  # any committed file serves
        run = Run(skill=skill)
        run.finish("one", lambda v, f, a: f != 17 and as_old(v, f, a))
        quiet(exam.again, run.run)
        for number, review in exam.load(run.run, "again", "map.json").items():
            self.assertEqual(exam.read(run.run, "again", "sealed", number, "01.txt") == exam.read(skill), review["version"] == "new")
        run.finish("again", lambda v, f, a: v == "old")
        self.assertRegex(quiet(exam.page, run.run), "review skill changed, SHA-256 `[0-9a-f]{12}` at commit `[0-9a-f]{12}`")

    def test_each_number_is_printed_with_its_model_and_effort(self):
        run = Run(model="claude-sonnet-5-6", effort="medium")
        run.finish("one", lambda v, f, a: f != 17 and as_old(v, f, a))
        text = quiet(exam.again, run.run)
        plan = exam.load(run.run, "again", "map.json")
        for version, setting in (("old", "model claude-opus-5-6, effort high: "), ("new", "model claude-sonnet-5-6, effort medium: ")):
            self.assertIn(setting + " ".join(n for n in plan if plan[n]["version"] == version) + "\n", text)

    def test_a_skill_that_is_not_committed_is_refused(self):
        with tempfile.TemporaryDirectory() as box:
            skill = exam.write("changed skill\n", box, "SKILL.md")
            git = lambda *given: subprocess.run(["git", "-C", box, "-c", "user.name=x", "-c", "user.email=x@example.com", *given], check=True, capture_output=True)
            with self.assertRaisesRegex(SystemExit, "commit it first"):
                exam.prepare(box + "/run", "x", skill, "m", "high")
            git("init", "-q")
            git("add", "SKILL.md")
            git("commit", "-q", "--no-verify", "-m", "x")
            self.assertRegex(exam.committed(skill), "^[0-9a-f]{40}$")
            exam.write("changed again\n", skill)
            with self.assertRaisesRegex(SystemExit, "commit it first"):
                exam.prepare(box + "/run", "x", skill, "m", "high")

    def test_unsafe_folders_and_changed_archives_are_refused(self):
        with self.assertRaisesRegex(SystemExit, "outside the repository"):
            exam.prepare(os.path.join(exam.HERE, "run"), "x", None, "m", "high")
        with tempfile.TemporaryDirectory() as box:
            with self.assertRaisesRegex(SystemExit, "exists"):
                exam.prepare(box, "x", None, "m", "high")
            for cases in exam.SETS:
                with mock.patch.dict(exam.SETS[cases], sha256="0" * 64), self.assertRaisesRegex(SystemExit, "not version 2"):
                    exam.prepare(box + "/run", "x", None, exam.OLD["model"], exam.OLD["effort"], cases)

    def test_the_stored_result_is_39_of_49_and_a_changed_reviewer_is_compared_with_it(self):
        with mock.patch.dict(exam.SETS["first"], STORED), mock.patch.object(exam, "OLD_CLEAN_PRS", STORED_CLEAN_PRS):
            run = Run()
            run.finish("one", lambda v, f, a: f not in (17, 26, 28, 37, 39, 43, 45, 47, 57, 68))
            page = quiet(exam.page, run.run)
        for text in ("Compared with the reviewer of 2026-12-29", "0 cases were lost and 0 gained", "| 39 of 49 | 39 of 49 |",
                     "| Of these, reported at P0 or P1 | 32 | ", "| Clean changes with a P0 or P1 finding | 6 of 20 | ",
                     "| P0 or P1 findings on clean changes | 12 | ", "| P2 findings on clean changes | 27 | ", "| Minutes | 1.6 | ",
                     "| Input tokens read for the first time | 76,625 | ", "| Input tokens read again from the cache | 163,180 | ", "| Tokens written | 11,275 | "):
            self.assertIn(text, page)
        also = {int(n) for n in re.findall(r"pull request (\d+): The old version also raised", page)}
        self.assertEqual(also, {197, 366, 369, 557, 656, 892})

    def test_both_archives_hold_the_skill_that_the_stored_results_describe(self):
        kept = "0d05fc50b641ae08d38a97eafb84dd97794bab031b46d9ca4d2827d2092ad863"
        for facts in exam.SETS.values():
            with tarfile.open(os.path.join(exam.HERE, facts["folder"] + ".tar.xz")) as tar:
                copies = {hashlib.sha256(tar.extractfile(e).read()).hexdigest() for e in tar if e.name.endswith("/01.txt")}
            self.assertEqual(copies, {kept})


if __name__ == "__main__":
    unittest.main()
