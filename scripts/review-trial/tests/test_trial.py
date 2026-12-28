"""Tests of the trial scripts, with a made-up repository and scripted stand-ins for the models. Run: python3 -m unittest discover -s tests"""
import contextlib
import json
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import unittest.mock
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.dont_write_bytecode = True

import copies  # noqa: E402
import findings  # noqa: E402
import prove  # noqa: E402
import records  # noqa: E402
import score  # noqa: E402
import seal  # noqa: E402
import trial as program  # noqa: E402
from common import TrialError, git, last_json  # noqa: E402

PYTHON = [sys.prefix, sys.base_prefix, str(HERE)]
SEALED = sys.platform == "darwin"
APP = "def add(a, b):\n    return a + b\n\n\ndef limit(x):\n    return min(x, 10)\n"
TEST = "import unittest, app\nclass T(unittest.TestCase):\n    def test_add(self):\n        self.assertEqual(3, app.add(1, 2))\n"
LIMIT = dict(file="app.py", old="min(x, 10)", new="min(x, 99)")


def role(name, vendor, **more):
    return dict(vendor=vendor, model=name, command=[sys.executable, str(HERE / "fake_model.py"), name, "{folder}", "{prompt}"], readable=PYTHON, **more)


class Base(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.folder, True)

    def make(self, changes=2, spare=0, plans=None, **settings):
        """A repository with one commit per change, and a trial folder with its settings and candidates."""
        repo, trial = self.folder / "source", self.folder / "trial"
        repo.mkdir()
        trial.mkdir()
        git(repo, "init", "-q", "-b", "main")
        self.commit(repo, {"app.py": APP, "RULES.md": "Old rules.\n", "plan.json": "{}"})
        candidates = []
        for number in range(1, changes + spare + 1):
            base = git(repo, "rev-parse", "HEAD").strip()
            plan = dict(number=number, defects=(plans or {}).get(number, [dict(by="special", text="no test covers the limit", edit=LIMIT)]))
            reviewed = self.commit(repo, {"plan.json": json.dumps(plan), "test_app.py": TEST + "# %d\n" % number})
            candidates.append(dict(id=str(number), kind="even" if number % 2 == 0 else "odd", base=base, reviewed=reviewed, confirmed=True,
                                   specification=[dict(text="Keep the limit at 10.")]))
        self.commit(repo, {"RULES.md": "New rules.\n"})
        values = dict(repository="../source", changes=changes, early_changes=0, seed=7, spending_cap_usd=100, practice=True, authors_trusted=True, severities=["major", "minor"],
                      serious=["major"], serious_means="major breaks something", finding_pattern=r"^P1 ", clean_pattern="^Report$", ordinary_scope="everything",
                      specialist_scope="SPECIALIST tests only", report_format="One line per finding.", rules=dict(commit="main", paths=["RULES.md"]),
                      reviewer=role("reviewer", "one", expected_usd=1), writer=role("writer", "two"), prover=role("prover", "two"),
                      judges=[role("judge", "two"), role("strict", "two")],
                      tests=dict(unit=dict(command=[sys.executable, "-B", "-m", "unittest", "-v"], failure_pattern=r"^FAIL: (\S+)", count_pattern=r"^Ran (\d+)",
                                           role=dict(readable=PYTHON))))
        values.update(settings)
        (trial / "settings.json").write_text(json.dumps(values))
        (trial / "candidates.json").write_text(json.dumps(candidates))
        self.trial, self.repo = trial, repo
        return trial

    def commit(self, repo, files):
        for name, text in files.items():
            (repo / name).write_text(text)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "x")
        return git(repo, "rev-parse", "HEAD").strip()

    def do(self, command, *more):
        method = getattr(program.Trial(self.trial), command)
        return method(*more)

    def state(self):
        return json.loads((self.trial / "private/state.json").read_text())

    def edit(self, name, change):
        value = json.loads((self.trial / name).read_text())
        change(value)
        (self.trial / name).write_text(json.dumps(value))


# The arithmetic must agree with the first trial's published figures and with counting every sign by hand.
class ScoreTests(unittest.TestCase):
    def test_first_trial_reproduced(self):
        data = json.loads((HERE / "first_trial.json").read_text())
        defects = [dict(id=d["id"], change=d["change"], raised_by=d["raised_by"], judgements=[dict(zip(("valid", "origin", "severity"), j)) for j in d["judgements"]])
                   for d in data["defects"]]
        final = [{**d, "verdict": score.verdict(d, ["P0", "P1"], {})} for d in defects]
        changes = [dict(id=c, kind="x") for c in data["changes"]]
        got = score.summarise(changes, final, 24)
        self.assertEqual((8.5, 0.125, 34, "not shown"), (got["total"], got["p"], got["serious"], got["result"]))
        self.assertEqual([3, 2, 2, 0, 0, 0, -0.5, 2], list(got["leads"].values()))
        self.assertEqual(4, sum(d["verdict"] == "open" for d in final))
        older = score.summarise(changes, [{**d, "verdict": "serious" if d["verdict"] == "older" else d["verdict"]} for d in final], 24)
        self.assertEqual((13.5, 0.0625), (older["total"], older["p"]))
        whole = score.summarise(changes, [d for d in final if d["id"] not in data["split_from_a_bundle"]], 24)
        self.assertEqual((6.5, 0.125), (whole["total"], whole["p"]))

    def test_sign_flip_equals_brute_force(self):
        import itertools
        import random
        chance = random.Random(3)
        for _ in range(30):
            values = [chance.randint(-6, 6) / 2 for _ in range(chance.randint(1, 9))]
            hit = [abs(sum(a * b for a, b in zip(values, signs))) >= abs(sum(values)) for signs in itertools.product((1, -1), repeat=len(values))]
            self.assertAlmostEqual(sum(hit) / len(hit), score.sign_flip(values), msg=str(values))
        self.assertEqual(1, score.sign_flip([]))

    def test_range_holds_the_mean_and_needs_six_changes(self):
        self.assertIsNone(score.lead_range([1, 1, 1, 1, 1]))
        low, high = score.lead_range([3, 2, 2, 0, 0, 0, -0.5, 2])
        self.assertTrue(low < 0 < 1.06 < high)
        self.assertGreater(score.lead_range([1, 2, 1, 2, 1, 2, 1, 2])[0], 0)

    def test_result_needs_both_a_lead_and_the_test(self):
        def result(per_change, stopped=None, by="S"):
            changes = [dict(id=str(n), kind="x") for n in range(8)]
            defects = [dict(change=str(n), raised_by=[by], verdict="serious") for n in range(per_change)]
            return score.summarise(changes, defects, 8, stopped)["result"]
        self.assertEqual("the pair", result(6))
        self.assertEqual("not shown", result(5))
        self.assertEqual("not shown", result(8, "cap"))
        self.assertEqual("two reviews", result(8, by="O1"))  # the pair has it in only one of its two forms

    # O1 and S raise the rejected one. The averages are over the two ways to choose the ordinary review.
    def test_each_setup_is_told_with_its_rejected_findings_tokens_and_time(self):
        # The second change holds the same again, because the table adds up all changes.
        defects = [dict(change="1", id="1-01", verdict="serious", raised_by=["O2", "S"], kind="wrong code"), dict(change="1", id="1-02", verdict="rejected", raised_by=["O1", "S"], kind="wrong code"),
                   dict(change="1", id="1-03", verdict="rejected", raised_by=["O1"], kind="wrong code"), dict(change="1", id="1-04", verdict="older", raised_by=["S"], kind="wrong code"),
                   dict(change="1", id="1-05", verdict="not serious", raised_by=["O2"], kind="wrong code")]
        runs = [dict(change="1", role=name, usd=1, largest_context=5, summarised=0, protection="seal", processed=tokens, seconds=seconds)
                for name, tokens, seconds in (("O1", 100, 60), ("O2", 300, 120), ("S", 50, 30))]
        defects += [{**d, "change": "2", "id": "2" + d["id"][1:]} for d in defects]
        runs += [{**run, "change": "2"} for run in runs]
        tell = lambda: score.report([dict(id="1", kind="code"), dict(id="2", kind="code")], defects, runs, 2, None, True, "")[1]
        text = tell()
        for row in ("| One ordinary (average) | 1 | 1 | 0 | 2 | 400 | 3.0 |", "| Two ordinary | 2 | 2 | 0 | 4 | 800 | 6.0 |",
                    "| The pair (average) | 2 | 1 | 2 | 3 | 500 | 4.0 |", "| Specialist alone | 2 | 0 | 2 | 2 | 100 | 1.0 |", "| 1 | S | 1.00 | 50 | 0.5 | 5 | 0 | seal |"):
            self.assertIn(row, text)
        runs[1].update(processed=None, seconds=None)
        for row in ("| Two ordinary | 2 | 2 | 0 | 4 | unknown | unknown |", "| Specialist alone | 2 | 0 | 2 | 2 | 100 | 1.0 |"):
            self.assertIn(row, tell())
        runs.clear()
        self.assertIn("| Specialist | 1 | unknown | 0.00 | - |", tell())
        self.assertIn("| Specialist alone | 2 | 0 | 2 | 2 | unknown | unknown |", tell())

    def test_verdicts(self):
        def answer(valid, origin, severity):
            return dict(valid=valid, origin=origin, severity=severity)
        serious, minor, older, no = answer("yes", "change", "major"), answer("yes", "change", "minor"), answer("yes", "older", "major"), answer("no", "change", "none")
        for pair, wanted in (((serious, serious), "serious"), ((older, older), "older"), ((no, no), "rejected"), ((minor, no), "not serious"),
                             ((serious, minor), "open"), ((serious, older), "open"), ((older, no), "open"), ((), "open")):
            self.assertEqual(wanted, score.verdict(dict(id="x", judgements=list(pair)), ["major"], {}))
        self.assertEqual("older", score.verdict(dict(id="x", judgements=[serious, minor]), ["major"], {"x": "older"}))

    def test_power_rises_with_the_lead_and_rarely_favours_the_pair_by_chance(self):
        self.assertLess(score.power(24, 8, 0, 2.5, trials=600), 0.05)
        self.assertGreater(score.power(24, 8, 3, 2.5, trials=600), score.power(24, 8, 1, 2.5, trials=600))


# The writer may not lose, invent or split a finding.
class WriterTests(unittest.TestCase):
    A = "P1 a.py:1 the first fault is described here\nmore words\n\nP2 b.py:2 the second fault is described here\n"
    B = "P1 a.py:1 the same first fault in other words\n"

    def problems(self, entries, defects=("1", "2"), claim="The value is wrong.", kind="wrong code", **reports):
        answer = dict(findings=[dict(report=r, quote=q, defects=d) for r, q, d in entries],
                      defects=[dict(key=key, place="a.py:1", claim=claim, kind=kind) for key in defects])
        return findings.check_written(answer, {"A": self.A, "B": self.B, "C": "No findings.", **reports},
                                      dict(finding_pattern=r"^P[012] ", clean_pattern="^No findings", severities=["P0", "P1", "P2"]))

    def entries(self):
        first, second = [line for line in self.A.splitlines() if line.startswith("P")]
        return [("A", first, ["1"]), ("A", second, ["2"]), ("B", self.B.strip(), ["1"])]

    def test_a_complete_answer_passes(self):
        self.assertEqual([], self.problems(self.entries()))

    def test_each_fault_is_named(self):
        good = self.entries()
        for wanted, entries, more in (
                ("is in 0 entries", good[:1] + good[2:], dict(defects=("1",))),
                ("the quote is not in report", good + [("A", "words that nobody ever wrote", ["1"])], {}),
                ("is in 2 entries", good + [("A", "the first fault is described", ["1"])], {}),
                ("exactly the same findings", [(r, q, ["1", "3"] if d == ["1"] else d) for r, q, d in good], dict(defects=("1", "2", "3"))),
                ("comes from no finding", good, dict(defects=("1", "2", "3"))),
                ("unknown defect 9", good[:2] + [("B", good[2][1], ["1", "9"])], {}),
                ("key used twice", good, dict(defects=("1", "2", "2"))),
                ('says "p1"', good, dict(claim="A p1 fault.")), ('says "Report A"', good, dict(claim="Report A says so.")),
                ('says "specialist"', good, dict(claim="Found by the specialist.")),
                ("kind must be", good, dict(kind="typo"))):
            with self.subTest(wanted):
                self.assertIn(wanted, "\n".join(self.problems(entries, **more)))
        self.assertTrue(findings.check_written([], {}, {}))

    # Another report raised only one part, so the split is allowed.
    def test_a_split_backed_by_another_report_passes(self):
        first, second, other = self.entries()
        self.assertEqual([], self.problems([(first[0], first[1], ["1", "3"]), second, other], defects=("1", "2", "3")))

    # One report alone must not make three defects of its two findings.
    def test_a_split_needs_a_finding_of_another_report(self):
        first, second, other = self.entries()
        self.assertIn("split one finding", "\n".join(self.problems([(*first[:2], ["1", "3"]), (*second[:2], ["2", "3"]), other[:2] + (["4"],)], defects=("1", "2", "3", "4"))))

    # Two reports remark on the same older fault, and only one of them lists findings. Both must get the credit.
    def test_a_remark_counts_in_a_clean_report_as_in_any_other(self):
        remark = "An older fault: c.py never closes its file."
        good = self.entries() + [("A", remark, ["3"]), ("C", remark, ["3"])]
        self.assertEqual([], self.problems(good, defects=("1", "2", "3"), A=self.A + "# Older\n" + remark, C="No findings.\n\n# Older\n" + remark))

    def test_a_heading_before_the_clean_words_does_not_make_them_a_finding(self):
        for quote in ("# Review report\n\nNo findings.", "Review report No findings", "findings. It all looks right"):
            wrong = self.problems(self.entries() + [("C", quote, ["1"])], C="# Review report\n\nNo findings. It all looks right.\n")
            self.assertTrue(any("says that it has no findings" in item for item in wrong), (quote, wrong))

    def test_nothing_can_be_made_of_a_clean_report_or_a_remark(self):
        self.assertIn("says that it has no findings", "\n".join(self.problems(self.entries() + [("C", "No findings. The limit is right.", ["1"])], C="No findings. The limit is right.")))
        text = "# Notes\nI compared b.py with the specification.\n" + self.A
        good = self.entries()
        self.assertIn("only repeats, in passing", "\n".join(self.problems(good + [("A", "I compared b.py with the specification.", ["2"])], A=text)))

    def test_a_comment_in_a_code_block_does_not_end_a_finding(self):
        text = "P1 a.py:1 fails silently here\n```sh\n# P1 a comment\nP1 not a finding\n```\nmore of it\n"
        flat, spans = findings.reported(text, dict(finding_pattern="^P1 ", clean_pattern="^$"))
        self.assertEqual([(0, len(flat))], spans)
        self.assertEqual([], findings.look_alikes(text, "^P1 ", ["P1"]))

    def test_short_findings_and_equal_beginnings_can_be_quoted(self):
        text = "P1 a.py:1 no\nP1 b.py:1 the same long beginning, first\nP1 b.py:1 the same long beginning, second\n"
        same = "P1 b.py:1 the same long beginning"
        answer = dict(findings=[dict(report="A", quote=q, defects=[str(n)]) for n, q in enumerate(("P1 a.py:1 no", same, same))],
                      defects=[dict(key=str(n), place="p", claim="c", kind="other") for n in range(3)])
        self.assertEqual([], findings.check_written(answer, {"A": text}, dict(finding_pattern="^P1", clean_pattern="^$", severities=["P1"])))

    # One long quote would hide that the second finding was never turned into a defect.
    def test_one_quote_over_two_findings_is_refused(self):
        self.assertIn("runs past one reported finding", "\n".join(self.problems([("A", self.A, ["1"]), ("B", self.B.strip(), ["1", "2"])])))

    # Two quotes from one bundled finding would look like two sources.
    def test_two_halves_of_one_finding_are_refused(self):
        entries = self.entries()
        halves = [("A", "P1 a.py:1 the first fault", ["1"]), ("A", "is described here more words", ["3"])]
        self.assertIn("is in 2 entries", "\n".join(self.problems(halves + entries[1:], defects=("1", "2", "3"))))

    # When the report's format drifts, no line matches, and every check would pass without looking at anything.
    def test_a_report_whose_findings_cannot_be_counted_stops_the_trial(self):
        with self.assertRaisesRegex(TrialError, "neither finding_pattern nor clean_pattern"):
            findings.reported("- **P1** a.py:1 a fault", dict(finding_pattern=r"^P[012] ", clean_pattern="^No findings"))

    def test_lines_that_only_look_like_findings_are_named(self):
        text = "P1 a.py:1 listed\n**P2 b.py:2** drifted\nThe P1 rule\n- P0: a rule\nP10 no\n1. P1 numbered\n"
        self.assertEqual(["**P2 b.py:2** drifted", "- P0: a rule", "1. P1 numbered"], findings.look_alikes(text, "^P[012] ", ["P0", "P1", "P2"]))

    def test_a_finding_told_under_another_heading_may_be_added(self):
        text = "P1 a.py:1 the listed fault\n\n## Notes\nAn older fault is in b.py as well.\n"
        answer = dict(findings=[dict(report="A", quote="P1 a.py:1 the listed fault", defects=["1"]), dict(report="A", quote="An older fault is in b.py", defects=["2"])],
                      defects=[dict(key=k, place="p", claim="c", kind="other") for k in "12"])
        self.assertEqual([], findings.check_written(answer, {"A": text}, dict(finding_pattern="^P1", clean_pattern="^$", severities=["P1"])))

    def test_hidden_sources_stay_out_of_the_public_list(self):
        answer = dict(findings=[dict(report="A", quote="q", defects=["1"]), dict(report="B", quote="r", defects=["1", "2"])],
                      defects=[dict(key=k, place="p", claim="c" + k, kind="other") for k in "12"])
        public, private = findings.hide(answer, "7", {"A": "S", "B": "O1", "C": "O2"}, 1)
        self.assertEqual({"id", "change", "place", "claim", "kind"}, set(public[0]))
        by_claim = {d["claim"]: private[d["id"]]["raised_by"] for d in public}
        self.assertEqual({"c1": ["O1", "S"], "c2": ["O1"]}, by_claim)


class RecordTests(Base):
    def claude(self, name, given, sealed=True, error=False):
        lines = [dict(type="assistant", message=dict(id="m", model="x", usage=dict(input_tokens=10, output_tokens=5), content=[dict(type="tool_use", id="t", name=name, input=given)])),
                 dict(type="user", message=dict(content=[dict(type="tool_result", tool_use_id="t", is_error=error)])),
                 dict(type="system", subtype="compact_boundary"),
                 dict(type="assistant", message=dict(id="n", model="x", usage=dict(input_tokens=30, output_tokens=5), content=[dict(type="text", text="the report")]))]
        price = dict(input_tokens=1e5, output_tokens=1e5, cache_creation_input_tokens=0, cache_read_input_tokens=0)
        return records.read_record("claude", "\n".join(map(json.dumps, lines)), self.folder, sealed, price, None, ["/srv/opened"])

    def test_claude_reads(self):
        inside, outside = str(self.folder / "a"), "/etc/hosts"
        for name, given, sealed, leaks in (
                ("Read", dict(file_path=inside), True, 0), ("Read", dict(file_path=outside), True, 1), ("Read", dict(file_path=str(self.folder) + "x/a"), True, 1),
                ("Read", dict(file_path=str(self.folder / ".." / "x")), True, 1), ("Grep", dict(pattern="x"), True, 0), ("Grep", dict(pattern="x"), False, 1),
                ("Read", dict(file_path="a"), True, 0), ("Read", dict(file_path="a"), False, 1), ("WebFetch", dict(url="x"), True, 1), ("Task", {}, False, 1),
                ("Bash", dict(command="cat /etc/hosts"), True, 0), ("Bash", dict(command="cat /etc/hosts"), False, 1),
                ("Bash", dict(command="%s/box <<'END'\nls\nEND" % self.folder), False, 0), ("Bash", dict(command="%s/box <<'END'\nls\nEND\ncat /etc/hosts" % self.folder), False, 1),
                ("Bash", dict(command="cat %s/task.md" % self.folder), False, 0), ("Bash", dict(command="cat %s/../x" % self.folder), False, 1),
                ("Bash", dict(command="cat %s/task.md; cat /etc/hosts" % self.folder), False, 1),
                ("Bash", dict(command="cat %s/task.md\ncat /etc/hosts" % self.folder), False, 1),
                ("Bash", dict(command="cat {0}/task.md; ls -la {0}/".format(self.folder)), False, 0), ("Bash", dict(command="cat %s/task.md | sh" % self.folder), False, 1),
                ("Bash", dict(command="cat %s/$(cat /etc/hosts)" % self.folder), False, 1), ("Bash", dict(command="ls"), False, 1),
                ("Bash", dict(command="ls -la; cat %s/a" % self.folder), False, 1), ("Bash", dict(command="%s/.$(id)/../box <<'END'\nls\nEND" % self.folder), False, 1), ("Bash", dict(command="cat ~/x"), True, 0),
                ("Bash", dict(command="cat /srv/opened/x"), True, 1), ("Bash", dict(command="cat /Users/a/b"), True, 0), ("Bash", dict(command="grep x ../spec.md | sed s/a/b/"), True, 0),
                ("Glob", dict(path=inside, pattern="../../private/**"), False, 1), ("Glob", dict(path=inside, pattern="**/*.py"), False, 0),
                ("Bash", dict(command="/other/box <<'END'\nls\nEND"), False, 1)):
            with self.subTest(name=name, given=given, sealed=sealed):
                self.assertEqual(leaks, len(self.claude(name, given, sealed)["outside"]))
        self.assertEqual([], self.claude("Read", dict(file_path=outside), error=True)["outside"])  # it was refused, so nothing was seen
        self.assertEqual(1, len(self.claude("Bash", dict(command="cat /etc/hosts; exit 1"), False, error=True)["outside"]))  # but this showed the file

    def test_claude_facts(self):
        got = self.claude("Read", dict(file_path="a"))
        self.assertEqual(("the report", 5.0, 30, 1, ["x"]), (got["answer"], got["usd"], got["largest_context"], got["summarised"], got["models"]))

    def test_time_and_tokens_of_a_transcript(self):
        event = lambda number, stamp: json.dumps(dict(type="assistant", timestamp=stamp, message=dict(id=number, content=[], usage=dict(
            input_tokens=1, cache_creation_input_tokens=2, cache_read_input_tokens=3, output_tokens=4))))
        read = lambda *stamps: records.read_record("claude", "\n".join(event(n, stamp) for n, stamp in enumerate(stamps)), self.folder)
        got = read("2026-01-01T10:00:00Z", "2026-01-01T10:01:30.5Z")
        self.assertEqual((90, 20), (got["seconds"], got["processed"]))
        for stamps in (("2026-01-01T10:00:00Z",), ("soon", "later"), (5, 6), (None, None)):
            self.assertIsNone(read(*stamps)["seconds"])

    def test_a_record_of_another_shape_is_refused(self):
        for text in ("warning: x\n{}", "3", "[]"):
            for kind in ("claude", "agy"):
                with self.assertRaises(ValueError):
                    records.read_record(kind, text, self.folder)

    def test_a_cost_or_an_answer_of_the_wrong_kind_is_refused(self):
        read = lambda **result: records.read_record("claude", json.dumps(dict(type="result", **result)), self.folder)
        self.assertEqual((0, "x"), (read(total_cost_usd=0, result="x")["usd"], read(result="x")["answer"]))
        for cost in ("unknown", {}, True, -1, float("nan"), float("inf")):
            with self.assertRaisesRegex(ValueError, "not an amount"):
                read(total_cost_usd=cost, result="x")
        for answer in ({"text": "x"}, 5, ["x"]):
            with self.assertRaisesRegex(ValueError, "not a text"):
                read(result=answer)
        with self.assertRaisesRegex(ValueError, "not a text"):
            records.read_record("claude", json.dumps(dict(type="assistant", message=dict(content=[dict(type="text", text=None)]))), self.folder)

    def test_a_record_without_usage_has_no_cost_and_no_tokens(self):
        price = dict(input_tokens=1, cache_creation_input_tokens=1, cache_read_input_tokens=1, output_tokens=1)
        for kind, text in (("claude", dict(type="user")), ("agy", dict(event="result", result=dict(status="SUCCESS", response="x")))):
            got = records.read_record(kind, json.dumps(text), self.folder, True, price)
            self.assertEqual((None, None), (got["usd"], got["processed"]), kind)

    # The steps of sealed output hold a placeholder for the output tokens, and the last message the true number.
    def test_output_tokens_come_from_the_last_message(self):
        step = dict(type="assistant", message=dict(id="m", content=[], usage=dict(input_tokens=5, output_tokens=1)))
        lines = lambda *events: "\n".join(map(json.dumps, events))
        end = dict(type="result", result="x", usage=dict(input_tokens=900, output_tokens=70))  # only its output tokens are taken
        self.assertEqual((75, 70), (lambda got: (got["processed"], got["tokens"]["output_tokens"]))(records.read_record("claude", lines(step, end), self.folder)))
        self.assertEqual(6, records.read_record("claude", lines(step, dict(type="result", result="x")), self.folder)["processed"])

    # Work in the background can start another turn after the review, with a result of its own.
    def test_a_record_with_several_results(self):
        price = dict(input_tokens=1e6, cache_creation_input_tokens=1e6, cache_read_input_tokens=1e6, output_tokens=1e6)
        step = dict(type="assistant", message=dict(id="m", content=[dict(type="text", text="step")], usage=dict(input_tokens=5, output_tokens=1)))
        end = lambda usd, text=None, out=None, **more: dict(type="result", total_cost_usd=usd, result=text, usage=None if out is None else dict(output_tokens=out), **more)

        def read(*events, price=None):
            got = records.read_record("claude", "\n".join(map(json.dumps, events)), self.folder, True, price)
            return got["usd"], got["answer"], got["tokens"]["output_tokens"]
        self.assertEqual((6, "review\n\nall done", 90), read(step, end(5, "review", 70), end(6, "all done", 20)))
        self.assertEqual((5, "review", 70), read(step, end(5, "review", 70), end(0)))  # a crash can leave zeros
        self.assertEqual((5, "review", 70), read(step, end(5, "review", 70), end(None)))
        self.assertEqual((6, "review\n\nend", 1), read(step, end(6, "end", earlier_results=["review"])))
        self.assertEqual((5, "review", 1), read(step, end(5, "review"), end(5, "review")))
        self.assertEqual((0, "step", 1), read(step, end(0)))
        self.assertEqual((6, "step", 1), read(step, end(0), price=price))  # told by its steps, where a price is set
        self.assertEqual((6, "step", 1), read(step, price=price))
        self.assertEqual((0, "x", 0), read(end(0, "x"), price=price))
        self.assertEqual((9, "step", 1), read(step, end(9), price=price))
        with self.assertRaisesRegex(ValueError, "not a text"):
            read(step, end(5, "review"), end(5, ["x"]))

    # What a run had cost by the time it broke off, with its last line cut off.
    def test_the_cost_of_a_cut_off_record(self):
        price = dict(input_tokens=1e6, cache_creation_input_tokens=1e6, cache_read_input_tokens=1e6, output_tokens=1e6)
        said = lambda number: json.dumps(dict(type="assistant", message=dict(id=number, content=[], usage=dict(input_tokens=2, output_tokens=1))))
        step = json.dumps(dict(event="step_update", step_update=dict(usage=dict(input_tokens=2, cache_read_tokens=None, output_tokens=1))))
        cost = lambda kind, text, price=price: records.cost_so_far(kind, text, self.folder, price)
        self.assertEqual(6, cost("claude", said(1) + "\n" + said(2) + '\n{"type": "assi'))
        self.assertEqual(6, cost("agy", step + "\n[]\n" + step + '\n{"event": "st'))
        for kind, text, given in (("claude", said(1), None), ("claude", "", price), ("agy", "warning", price), ("plain", "x", price), ("agy", step, dict(x=1)),
                                  ("claude", json.dumps(dict(type="result", total_cost_usd="much")), price)):
            self.assertIsNone(cost(kind, text, given))
        end = json.dumps(dict(event="result", result=dict(status="SUCCESS", response="x", usage=dict(input_tokens=7, output_tokens=0))))
        self.assertEqual((7, 7), (cost("agy", step + "\n" + end), cost("agy", end + "\n" + step)))  # the total takes the place of the steps
        self.assertEqual(3, cost("agy", step + "\n" + json.dumps(dict(event="result", result=dict(status="ERROR")))))  # a result without a total

    def test_agy_without_cached_tokens(self):
        usage = dict(input_tokens=2e6, cache_read_tokens=None, output_tokens=0)
        text = "\n".join(map(json.dumps, (dict(event="step_update", step_update=dict(usage=usage)), dict(event="result", result=dict(status="SUCCESS", response="x", usage=usage)))))
        got = records.read_record("agy", text, self.folder, True, dict(input_tokens=2, cache_read_input_tokens=1, output_tokens=10))
        self.assertEqual((4, 2e6), (got["usd"], got["largest_context"]))

    def test_agy(self):
        price = dict(input_tokens=2, cache_read_input_tokens=1, output_tokens=10)

        def read(name, value, tool="t"):
            step = lambda given: dict(event="step_update", step_update=dict(step_index=1, step_type="tool", tool_name=tool, tool_info=dict(parameters=given),
                                                                            usage=dict(input_tokens=30, cache_read_tokens=50, output_tokens=7, total_tokens=37)))
            end = dict(event="result", result=dict(status="SUCCESS", response="done", usage=dict(input_tokens=2e6, cache_read_tokens=3e6, output_tokens=1e6)))
            return records.read_record("agy", "\n".join(map(json.dumps, (step({}), step({name: value}), end))), self.folder, True, price, None, ["opened"])
        # Cached tokens come on top of the input tokens, as in the tool's own records.
        self.assertEqual((17, 1, 6e6, 80), tuple(read("Path", "")[key] for key in ("usd", "calls", "processed", "largest_context")))
        self.assertEqual(1, len(read("Query", "x", "search_web")["outside"]))
        self.assertEqual(("done", []), (read("Path", str(self.folder / "a"))["answer"], read("Path", str(self.folder / "a"))["outside"]))
        for name, value in (("Path", "/etc/hosts"), ("AbsolutePath", "~/x"), ("CommandLine", "cat ~/opened/x"), ("SearchPath", "../../x"), ("Paths", ["/srv/x"])):
            self.assertEqual(1, len(read(name, value)["outside"]), value)

    def test_an_unsealed_run_without_a_record_is_refused(self):
        for kind in ("plain", "agy"):
            with self.assertRaises(ValueError):
                records.read_record(kind, "", self.folder, sealed=False)

    # A sealed run's home is in its scratch folder. What it makes there is its own, but a link leads out.
    def test_a_read_through_a_linked_home_folder_is_a_leak(self):
        case, scratch, real = (self.folder / name for name in ("case", "scratch", "real"))
        for folder in (case, scratch / "home", real):
            folder.mkdir(parents=True)
        (scratch / "home/linked").symlink_to(real)
        (real / "x").write_text("old")
        for path, leaks in (("~/linked/old.jsonl", 1), (str(scratch / "home/linked/old.jsonl"), 1), ("~/own.txt", 0), (str(scratch / "own.txt"), 0), ("a", 0)):
            line = json.dumps(dict(type="assistant", message=dict(id="m", content=[dict(type="tool_use", id="t", name="Read", input=dict(file_path=path))])))
            self.assertEqual(leaks, len(records.read_record("claude", line, case, True, None, scratch, ["linked"])["outside"]), path)
            line = json.dumps(dict(event="step_update", step_update=dict(step_index=1, step_type="tool", tool_name="t", tool_info=dict(parameters=dict(Path=path)))))
            self.assertEqual(leaks, len(records.read_record("agy", line, case, True, None, scratch, ["linked"])["outside"]), path)
        for name, given, leaks in (
                ("Glob", dict(pattern="~/**/*.jsonl"), 1), ("Glob", dict(pattern=str(scratch) + "/ho*/*"), 1), ("Glob", dict(pattern=str(case) + "/**/*.py"), 0),
                ("Glob", dict(path=str(case), pattern="{src,tests}/**/*.cs"), 0), ("Grep", dict(path=str(case), pattern="x", glob="src/{a,b{c,d}}/*.py"), 0),
                ("Glob", dict(pattern=str(case) + "/{src,tests}/*.py"), 0), ("Glob", dict(pattern=str(scratch) + "/ho{me,use}/linked/*"), 1),
                ("Glob", dict(path=str(case), pattern="{a,../../x}/*"), 1), ("Glob", dict(path="~", pattern="linked/old.jsonl"), 1), ("Grep", dict(path=str(scratch), pattern="x"), 1), ("Grep", dict(path=str(case), pattern="x"), 0),
                ("Grep", dict(path=str(case), pattern="x", glob="{*.md,/etc/hosts}"), 1), ("Bash", dict(command="cd $TMPDIR && cat home/linked/x"), 1),
                ("Bash", dict(command="cat %s/home/linked/x" % scratch), 1),
                ("Bash", dict(command="git show HEAD~1:src/a.py; git diff main~2 @~1 HEAD^~"), 0), ("Bash", dict(command="cd repo/src/a && cat ../../b.py"), 0),
                ("Bash", dict(command="[[ $x =~ ab ]]"), 0), ("Bash", dict(command="cat ~/linked/x"), 1), ("Bash", dict(command="X=~/linked cat a"), 1),
 ("Bash", dict(command="cat %s/own.txt" % scratch), 0)):
            line = json.dumps(dict(type="assistant", message=dict(id="m", content=[dict(type="tool_use", id="t", name=name, input=given)])))
            self.assertEqual(leaks, len(records.read_record("claude", line, case, True, None, scratch, ["linked"])["outside"]), given)
        line = json.dumps(dict(event="step_update", step_update=dict(step_index=1, step_type="tool", tool_name="t", tool_info=dict(parameters=dict(SearchDirectory="~")))))
        self.assertEqual(1, len(records.read_record("agy", line, case, True, None, scratch, ["linked"])["outside"]))

    # The seal blocks everything but what the role opened, so only a command that names such a path can have read something outside.
    def test_a_shell_command_that_names_an_opened_path(self):
        owner = str(Path.home())
        opened = [".claude", "Library/Application Support/Tool", owner + "/work/.nuget", "/srv/shared", "/usr/local/sdk"]
        for command, leaks in {
                "cat ~/.claude/CLAUDE.md": 1, 'cat "$HOME/.claude/CLAUDE.md"': 1, "cat ${HOME}/.claude/*": 1, "cat ~root/.claude/x": 1, "cat ~/.cl*/x": 1, "cat ~/.{claude,gitconfig}": 1,
                "cat /Users/*/.claude/CLAUDE.md": 1, "cat %s/.claude/x" % owner: 1, "cat $TMPDIR/home/.claude/x": 1, "cat /private/var/x/home/.claude/x": 1, "x=$(cat ~/.claude/a)": 1,
                "cat ../../../../.claude/CLAUDE.md": 1, "cat ../../../.nuget/config": 1, "cd ../../../.. && cat .claude/CLAUDE.md": 1, "cd -P ../../../.. && cat .claude/x": 1,
                "cd && cat .claude/CLAUDE.md": 1, "cd ~ 2>/dev/null && cat .claude/CLAUDE.md": 1, 'h=~ && ls -la "$h/.claude"': 1, "git --config=~/.claude/settings.json": 1,
                'cat "$HOME/Library/Application Support/Tool/config.json"': 1, "cat ~/Library/Application\\ Support/Tool/c": 1, "cat ~/work/.nuget/config": 1, "cat /srv/shared/a": 1,
                "(cd repo && git status); cat ../../../.nuget/config": 1,
                'rg --files "$HOME/.claude"': 1, "cd %s && cat .claude/x" % owner: 1, "cd $TMPDIR && cat home/.claude/x": 1,
                "cd {own}/repo && cat .claude/skills/x.md": 0, "cat {own}/repo/.claude/skills/x.md": 0, "cd repo && cat .claude/skills/x.md && cd -": 0, "cd {own}/repo && rg shared src/": 0,
                'rg -C 3 "~/.claude" repo/': 0, 'grep -rn --include="*.md" "~/.claude" repo': 0, 'rg -g "*.md" "~/.claude" repo': 0, "cat repo/srv/shared/a.txt": 0, "cat ~/.claude.tmp": 0,
                "cat repo/.claude/skills/x.md": 0, "cd repo && cat .claude/skills/x.md": 0, 'grep -rn "~/.claude" repo/': 0, "grep -rn -F '$HOME/.claude' repo": 0, "cat ~/.claude-old": 0, "ls ~": 0,
                'grep -rn "// TODO" repo/': 0, 'grep -rn "https://" repo/': 0, "jq '.place // empty' claims.json": 0, 'grep -rn "~> 4.0" repo/': 0, "awk '$0 ~ \"diff\"' full.diff": 0,
                "awk '$0 ~ /^diff --git/ { print }' full.diff": 0, "find repo -name '*~'": 0, 'git -C repo diff > "$TMPDIR/out.diff"': 0, "grep -rn TMPDIR repo/": 0, 'rg -F "../" repo/': 0,
                "python3 -c 'print(\"..\" in p, 0xff & ~0x0f)'": 0, "cd repo/src/Service && (cd ../.. && git status) && ls ../../..": 0, "ls /opt/homebrew /private/tmp": 0,
                'grep -rn "~MyResource" repo/': 0, "cat ../../../../spec.md": 0, "[[ $x =~ ab ]]": 0, "git show HEAD~1:.claude/a.md; git diff main~2 @~1": 0, "/usr/local/sdk/tool --info": 0}.items():
            with self.subTest(command):
                own = owner + "/my-trial/cases/c1"
                self.assertEqual(leaks, records.wandered(command.replace("{own}", own), opened, own))
                self.assertFalse(records.wandered(command, []))

    def test_a_move_to_a_home_folder_in_an_unusual_place(self):
        for home in ("/root", "/var/lib/ci", "/Users/ann", "/home/ann"):
            with unittest.mock.patch.object(Path, "home", return_value=Path(home)):
                for command, leaks in {"cd %s && cat .claude/x": True, "cd %s/ && cat .claude/x": True, "cat %s/.claude/x": True, "cd %s/other && cat .claude/x": False, "cat %s/.claude-old": False}.items():
                    with self.subTest(command % home):
                        self.assertEqual(leaks, records.wandered(command % home, [".claude"], home + "/t/cases/c1"))
        self.assertTrue(records.wandered("cd /root && cat .claude/x", [".claude"]))  # whoever runs the check
        (self.folder / "real").mkdir()
        (self.folder / "link").symlink_to(self.folder / "real")
        with unittest.mock.patch.object(Path, "home", return_value=self.folder / "link"):
            for name in ("link", "real"):
                self.assertTrue(records.wandered("cd %s && cat .claude/x" % (self.folder / name), [".claude"]), name)

    def test_last_json(self):
        self.assertEqual([2], last_json("```json\n[1]\n```\ntext\n```json\n[2]\n```\n"))
        with self.assertRaises(ValueError):
            last_json("no block")


@unittest.skipUnless(SEALED, "the built-in seal is for macOS")
class SealTests(Base):
    def test_the_self_test_passes_and_catches_each_hole(self):
        seal.self_test(dict(hosts=["example.org"]), self.folder)
        seal.self_test(dict(hosts=["example.org"], local_network=True), self.folder)
        for hole in (dict(readable=[str(self.folder)]), dict(writable=[str(self.folder)]), dict(wrapper=["/usr/bin/env"])):
            with self.subTest(hole), self.assertRaises(seal.SealError):
                seal.self_test(hole, self.folder)

    # An app that the system starts for a sealed program would run outside the seal. Without the rule, the first call here starts one that does nothing.
    def test_a_sealed_program_cannot_start_an_app(self):
        self.assertNotEqual(0, seal.run(["/usr/bin/open", "-g", str(seal._app(self.folder))], self.folder, {})[0])
        real = seal.run
        roles = []

        def leaky(command, folder, role, *more, **named):
            roles.append(role)
            return (0, "", "", []) if command[0] == "/usr/bin/open" else real(command, folder, role, *more, **named)
        with unittest.mock.patch.object(seal, "run", leaky), self.assertRaisesRegex(seal.SealError, "can start an app"):
            seal.self_test(dict(local_network=True), self.folder)
        self.assertEqual([True, True], [role.get("local_network") for role in roles])  # both probes test the role that will run
        # Trying these two for real could ask the owner for a permission, or leave a job behind.
        self.assertIn("(deny appleevent-send)(deny job-creation)", seal.macos_profile([], [], 0, False))

    # A role may name too much. The tested repository and the private files stay closed all the same.
    def test_forbidden_folders_stay_closed_when_a_role_opens_them(self):
        closed, own = self.folder / "closed", self.folder / "own"
        closed.mkdir()
        own.mkdir()
        (closed / "a").write_text("hidden-word")
        role = dict(readable=[str(self.folder)], may_write=True)
        for command in (["/bin/cat", str(closed / "a")], ["/bin/ls", str(closed)], ["/usr/bin/stat", str(closed / "a")]):
            self.assertNotEqual(0, seal.run(command, own, role, forbidden=[closed])[0], command)
        self.assertEqual(0, seal.run(["/bin/cat", str(closed / "a")], own, role)[0])
        role = dict(writable=[str(closed)])
        self.assertNotEqual(0, seal.run(["/usr/bin/touch", str(closed / "b")], own, role, forbidden=[closed])[0])
        self.assertEqual(0, seal.run(["/usr/bin/touch", str(closed / "b")], own, role)[0])

    # A wrapper of another system may leave the forbidden folders open.
    def test_the_self_test_looks_into_the_forbidden_folders(self):
        opened = dict(wrapper=["/usr/bin/sandbox-exec", "-p", seal.macos_profile([str(self.folder / "closed"), sys.prefix, sys.base_prefix, "/private/var/folders"], [], 0, False)])
        (self.folder / "closed").mkdir()
        with self.assertRaisesRegex(seal.SealError, "LEAK .*closed"):
            seal.self_test(opened, self.folder, [self.folder / "closed"])

    def test_only_named_hosts_and_port_443_pass_the_proxy(self):
        with seal.HostProxy(["allowed.invalid"]) as proxy:
            for target in ("other.invalid:443", "allowed.invalid:80", "x.allowed.invalid:443"):
                with socket.create_connection(("127.0.0.1", proxy.port)) as client:
                    client.sendall(("CONNECT %s HTTP/1.1\r\n\r\n" % target).encode())
                    self.assertIn(b"403", client.recv(100))
            self.assertEqual(3, len(proxy.refused))

    def test_environment_and_time_limit(self):
        import os
        os.environ["TRIAL_TEST_SECRET"] = "x"
        self.addCleanup(os.environ.pop, "TRIAL_TEST_SECRET")
        self.assertNotIn("TRIAL_TEST_SECRET", seal.run(["/usr/bin/env"], self.folder, {})[1])
        self.assertEqual(124, seal.run(["/bin/sleep", "20"], self.folder, dict(timeout_seconds=1))[0])

    # Earlier transcripts and personal rules live in the home folder.
    def test_the_home_folder_is_new_and_holds_only_what_is_named(self):
        show = [sys.executable, "-c", "import os; from pathlib import Path; print(sorted(os.listdir(Path.home())))"]
        self.assertEqual("[]", seal.run(show, self.folder, dict(readable=PYTHON))[1].strip())
        self.assertEqual("['Library']", seal.run(show, self.folder, dict(readable=PYTHON, home=["Library/Fonts"]))[1].strip())

    def test_box_reads_and_writes_only_its_case(self):
        case = self.make() / "cases/case"
        (case / "repo").mkdir(parents=True)
        (case / "work").mkdir()
        (self.trial / "cases/secret").write_text("hidden-word")
        run = lambda text: subprocess.run([sys.executable, str(HERE.parent / "trial.py"), "box", str(case)], input=text, capture_output=True, text=True)
        self.assertEqual("repo\n", run("basename $PWD; echo ok > ../work/a").stdout)
        self.assertEqual("report\n", run("cat > ../work/r <<'R'\nreport\nR\ncat ../work/r").stdout)
        self.assertNotEqual(0, run("echo x > /tmp/trial-test-$$").returncode)
        self.assertEqual("ok\n", (case / "work/a").read_text())
        self.assertNotIn("hidden-word", run("cat ../../secret").stdout)
        self.assertNotEqual(0, run("echo x > a").returncode)


class CopyTests(Base):
    def test_a_copy_has_the_exact_diff_todays_rules_and_no_history(self):
        self.make()
        change = {**json.loads((self.trial / "candidates.json").read_text())[0], "specification": ["Keep the limit."]}
        copies.build_source(self.repo, change, dict(commit="main", paths=["RULES.md"]), self.folder / "copy")
        repo = self.folder / "copy/case/repo"
        self.assertEqual("New rules.\n", (repo / "RULES.md").read_text())
        self.assertEqual("2", git(repo, "rev-list", "--all", "--count").strip())
        self.assertNotIn("New rules", (self.folder / "copy/case/full.diff").read_text())
        self.assertEqual("", git(repo, "status", "--porcelain"))
        self.assertNotIn(change["reviewed"], git(repo, "cat-file", "--batch-all-objects", "--batch-check"))
        self.assertEqual("", git(self.repo, "status", "--porcelain"))

    def test_a_copy_whose_diff_differs_is_refused(self):
        self.make()
        change = {**json.loads((self.trial / "candidates.json").read_text())[0], "specification": ["x"]}
        real = copies._tree

        def wrong(source, revision, target, *rest):
            real(source, revision, target, *rest)
            if target.name == "after":
                (target / "app.py").write_text("other")
        with unittest.mock.patch.object(copies, "_tree", wrong), self.assertRaisesRegex(TrialError, "differs from the original"):
            copies.build_source(self.repo, change, None, self.folder / "copy")

    def test_a_rule_that_the_change_edits_keeps_its_own_text(self):
        self.make()
        base = git(self.repo, "rev-parse", "HEAD~1").strip()
        git(self.repo, "checkout", "-q", "-b", "side", base)
        reviewed = self.commit(self.repo, {"RULES.md": "The change's rules.\n"})
        copies.build_source(self.repo, dict(id="r", base=base, reviewed=reviewed, specification=["x"]), dict(commit="main", paths=["RULES.md"]), self.folder / "copy")
        self.assertEqual("The change's rules.\n", (self.folder / "copy/case/repo/RULES.md").read_text())


@unittest.skipUnless(SEALED, "the built-in seal is for macOS")
class ProveTests(Base):
    def run_proofs(self, proofs, controls=None, tests=TEST, **test):
        source = self.folder / "code"
        source.mkdir()
        (source / "app.py").write_text(APP)
        (source / "test_app.py").write_text(tests)
        unit = dict(command=[sys.executable, "-B", "-m", "unittest", "-v"], failure_pattern=r"^(?:FAIL|ERROR): (\S+)", count_pattern=r"^Ran (\d+)", role=dict(readable=PYTHON))
        unit.update(test)
        add = [dict(tests="unit", edits=[dict(file="app.py", old="a + b", new="a - b")])]
        results = prove.prove_change(source, dict(proofs=[dict(defect="d", tests="unit", **p) for p in proofs], controls=add if controls is None else controls),
                                     dict(unit=unit), self.folder / "runs")
        self.assertEqual(APP, (source / "app.py").read_text())
        self.details = [r.get("detail") for r in results]
        return [r["outcome"] for r in results]

    def test_outcomes(self):
        wrong = "import unittest, app\nclass P(unittest.TestCase):\n    def test_p(self):\n        self.assertEqual(5, app.limit(50), 'limit-%s' % 'marker')\n"
        self.assertEqual(["unnoticed", "noticed", "failed to run", "failed to run", "shown", "not shown", "source"], self.run_proofs([
            dict(type="break", edits=[LIMIT]), dict(type="break", edits=[dict(file="app.py", old="a + b", new="a * b")]),
            dict(type="break", edits=[dict(file="app.py", old="missing", new="x")]), dict(type="break", edits=[dict(file="../x", old="a", new="b")]),
            dict(type="run", files=[dict(file="test_p.py", content=wrong)], marker="limit-marker"),
            dict(type="run", files=[dict(file="test_p.py", content=wrong.replace("50", "5"))], marker="limit-marker"), dict(type="source", evidence="e")]))

    def test_a_run_that_proves_nothing_is_not_taken_for_an_answer(self):
        body = "import unittest, app\nclass P(unittest.TestCase):\n    def test_p(self):\n        app.limit()\n        self.fail('limit-marker-%s' % 1)\n"
        proofs = [dict(type="run", files=[dict(file="other.py", content=body)], marker="limit"), dict(type="run", files=[dict(file="test_p.py", content=body)], marker="marker-1"),
                  dict(type="break", edits=[dict(file="test_app.py", old="def test_add", new="def add")])]
        # never found by the runner; crashed before the marker; a break that removed a test
        self.assertEqual(["failed to run"] * 3, self.run_proofs(proofs))

    # The test never runs here, but the error shows the line that holds the marker.
    def test_a_test_that_cannot_be_loaded_is_no_proof(self):
        broken = "import unittest\nclass P(unittest.TestCase):\n    def test_p(self): self.fail('limit-marker'\n"
        run = lambda marker, file="test_p.py", text=broken: dict(type="run", files=[dict(file=file, content=text)], marker=marker)
        self.assertEqual(["failed to run"] * 4, self.run_proofs([
            run("limit-marker"), run("test_p", text=TEST.replace("3, app", "4, app").replace("test_add", "test_b")), run("test_add", text=TEST.replace("3, app", "4, app").replace("test_add", "test_b")),
            run("limit-99", text=broken.replace("'limit-marker'", "'limit-' + str(99)"))]))
        self.assertEqual(1, len([log for log in (self.folder / "runs").glob("proof-*.log")]))  # the first three are refused before they run

    # The broken code cannot be loaded, so fewer tests are counted. That shows nothing about what the tests check.
    def test_a_break_that_stops_the_tests_from_loading_is_not_noticed(self):
        two = TEST + "    def test_more(self):\n        self.assertEqual(5, app.add(2, 3))\n"
        syntax = [dict(file="app.py", old="def add(a, b):", new="def add(a, b)")]
        self.assertEqual(["failed to run", "proves nothing"], self.run_proofs(
            [dict(type="break", edits=syntax), dict(type="break", edits=[LIMIT])], controls=[dict(tests="unit", edits=syntax)], tests=two))

    # A control that no test notices means these tests cannot show anything.
    def test_a_missed_control_makes_the_breaks_worthless(self):
        self.assertEqual(["proves nothing"], self.run_proofs([dict(type="break", edits=[LIMIT])], controls=[dict(tests="unit", edits=[LIMIT])]))

    # Whoever reads the reason must look in the right place: at the test command, at the control's edit, or at the tests.
    def test_a_failed_control_says_why(self):
        two = TEST + "    def test_more(self):\n        self.assertEqual(5, app.add(2, 3))\n"
        noticed, missed, unmade = (dict(tests="unit", edits=[edit]) for edit in (dict(file="app.py", old="a + b", new="a - b"), LIMIT, dict(file="app.py", old="missing", new="x")))
        stops = dict(tests=two, command=[sys.executable, "-B", "-m", "unittest", "-v", "-f"])
        for controls, more, outcome, detail in (
                ([noticed], stops, "proves nothing", "^only 1 of 2 tests were counted with the control break in place. .* or the test command stops after a failed test"),
                ([missed], {}, "proves nothing", "^these tests also missed a control break"), ([unmade], {}, "proves nothing", "^the control break gave no answer: the old text occurs 0 times"),
                ([], {}, "proves nothing", "^no control break was given"),
                ([missed], dict(tests=two.replace("5, app", "6, app")), "proves nothing", "^these tests also missed a control break"),  # one test fails without any break
                ([noticed, missed], {}, "unnoticed", "^1 tests ran"), ([missed, noticed], {}, "unnoticed", "^1 tests ran")):
            with self.subTest(detail):
                self.assertEqual([outcome], self.run_proofs([dict(type="break", edits=[LIMIT])], controls=controls, **more))
                self.assertRegex(self.details[0], detail)
            shutil.rmtree(self.folder / "code")
            shutil.rmtree(self.folder / "runs")

    def test_tests_that_do_not_run_prove_nothing(self):
        self.assertEqual(["not run"], self.run_proofs([dict(type="break", edits=[LIMIT])], command=[sys.executable, "-c", "print('Ran 0')"]))

    def test_the_judges_are_told_what_happened(self):
        text = prove.evidence([dict(outcome="noticed", detail="failed: a {b} %s", why="w", edits=[LIMIT], files=[])])
        self.assertIn("the tests DID notice: failed: a {b} %s.", text)
        self.assertIn("- min(x, 10)\n+ min(x, 99)", text)


class DrawTests(Base):
    def test_draw_is_proportional_spread_and_repeatable(self):
        self.make(changes=6, spare=3)
        self.do("draw")
        drawn = json.loads((self.trial / "draw.json").read_text())
        kinds = ["even" if int(name) % 2 == 0 else "odd" for name in drawn["drawn"]]
        self.assertEqual((3, 3), (kinds.count("even"), kinds.count("odd")))
        self.assertEqual({"even", "odd"}, set(kinds[:2]))
        self.assertEqual(3, sum(map(len, drawn["reserve"].values())))
        with self.assertRaisesRegex(TrialError, "already drawn"):
            self.do("draw")
        (self.trial / "draw.json").rename(self.trial / "old.json")
        self.do("draw")
        self.assertEqual(drawn, json.loads((self.trial / "draw.json").read_text()))

    def test_refusals(self):
        self.make()
        first = lambda **new: ("candidates.json", lambda value: value[0].update(new))
        setting = lambda **new: ("settings.json", lambda value: value.update(new))
        head = git(self.repo, "rev-parse", "HEAD").strip()
        for wanted, (name, change) in {
                "not confirmed": first(confirmed=False), "no specification": first(specification=[]), "changes nothing": first(reviewed=head, base=head),
                "1 usable candidates": first(used_to_choose_specialist=True), "same id": first(id="2"), "needs a kind": first(kind=""),
                "without a spending cap": setting(spending_cap_usd=None), "fewer than 6": setting(practice=False), "early_changes must": setting(early_changes=2),
                "names the drawn change": setting(mention_patterns=["New rules"])}.items():
            with self.subTest(wanted):
                before = (self.trial / name).read_text()
                self.edit(name, change)
                with self.assertRaisesRegex(TrialError, wanted):
                    self.do("draw")
                (self.trial / name).write_text(before)
        for part, wanted in (({}, "no specification"), (dict(file="missing.md", at="main"), "git show")):
            before = (self.trial / "candidates.json").read_text()
            self.edit("candidates.json", lambda value: value[0].update(specification=[part]))
            with self.assertRaisesRegex(TrialError, wanted):
                self.do("draw")
            (self.trial / "candidates.json").write_text(before)
        self.edit("settings.json", lambda value: value.pop("writer"))
        with self.assertRaisesRegex(TrialError, "lacks: writer"):
            self.do("draw")


    def test_a_rule_that_names_a_reserve_change_is_refused(self):
        self.make(changes=2, spare=4)
        self.do("draw")
        drawn = json.loads((self.trial / "draw.json").read_text())
        (self.trial / "draw.json").unlink()
        spare = [name for names in drawn["reserve"].values() for name in names][0]
        self.commit(self.repo, {"RULES.md": "change-%s!" % spare})
        self.edit("settings.json", lambda value: value.update(mention_patterns=["change-{id}!"]))
        with self.assertRaisesRegex(TrialError, "names the drawn change %s" % spare):
            self.do("draw")

    # "main" may move while the trial runs.
    def test_branch_names_are_kept_as_commits(self):
        self.make()
        self.do("draw")
        drawn = json.loads((self.trial / "draw.json").read_text())
        self.assertEqual(git(self.repo, "rev-parse", "main").strip(), drawn["rules"]["commit"])
        self.assertRegex(drawn["candidates"][0]["base"], "^[0-9a-f]{40}$")


@unittest.skipUnless(SEALED, "the built-in seal is for macOS")
class WholeTrialTests(Base):
    def start(self, **settings):
        self.make(**settings)
        self.do("draw")
        return self.do("freeze")

    def settle(self):
        for command in ("write", "prove", "judge"):
            self.do(command)

    def test_a_whole_trial(self):
        both = dict(by="all", text="the sum is wrong for text")
        plain = dict(by="special", text="the name is older and wrong")
        test = dict(by="special", text="no test covers the limit", edit=LIMIT)
        self.assertIn("Publish this before the first review", self.start(plans={1: [both, test], 2: [plain, test, dict(by="ordinary", text="a trivial slip")]}))
        self.assertIn("2 of 2 changes reviewed, $6.00 of $100 spent", self.do("review"))
        self.settle()
        proofs = json.loads((self.trial / "private/proofs/1.json").read_text())
        self.assertEqual({"unnoticed", "source"}, {p["outcome"] for p in proofs})
        self.assertIn("0 open", self.do("owner_list"))
        self.assertIn("This was a practice trial", self.do("score"))
        result = json.loads((self.trial / "result.json").read_text())
        self.assertEqual((2, {"1": 1.0, "2": 1.0}, "not shown", 3), (result["total"], result["leads"], result["result"], result["serious"]))
        text = (self.trial / "report.md").read_text()
        self.assertIn("6 reviews ran sealed", text)
        self.assertIn("Counted against the cap: $6.00, with the expected cost", text)
        self.assertIn("Proofs: source 3, unnoticed 2.", text)
        self.assertIn("With serious defects older than the change included: lead 3", text)
        self.assertRegex(text, r"\| 1 \| S \| unknown \| unknown \| \d+\.\d \| unknown \| unknown \| seal \|")
        for case in (self.trial / "cases").iterdir():  # the reviewer cannot tell which run it is
            self.assertNotRegex((case / "task.md").read_text(), r"\bO1\b|\bO2\b|trial/private")

    def test_the_writer_and_judges_never_see_who_raised_what(self):
        self.start()
        self.do("review")
        self.settle()
        for path in [*(self.trial / "write").rglob("*.md"), *(self.trial / "judge").rglob("claims.md")]:
            if "repo" not in path.parts and path.name != "task.md":
                self.assertNotRegex(path.read_text(), r"SPECIALIST|raised_by|\bO1\b", str(path))

    def test_order_of_work_is_enforced(self):
        self.make()
        with self.assertRaisesRegex(TrialError, "`draw` and `freeze` first"):
            self.do("review")
        self.do("draw")
        self.do("freeze")
        with self.assertRaisesRegex(TrialError, "already frozen"):
            self.do("freeze")
        with self.assertRaisesRegex(TrialError, "0 of 2 changes are complete"):
            self.do("score")
        self.do("review")
        with self.assertRaisesRegex(TrialError, "not judged yet"):
            self.do("score")
        self.do("write")
        with self.assertRaisesRegex(TrialError, "run `prove` first"):
            self.do("judge")
        self.edit("settings.json", lambda value: value.update(parallel=2))
        with self.assertRaisesRegex(TrialError, "changed since the freeze: trial/settings.json"):
            self.do("prove")
        self.do("freeze", "too many at once")
        for name, value in (("specialist_scope", "other"), ("seed", 8), ("judges", []), ("spending_cap_usd", 999)):
            before = (self.trial / "settings.json").read_text()
            self.edit("settings.json", lambda settings: settings.update({name: value}))
            with self.assertRaisesRegex(TrialError, "can no longer change: %s" % name):
                self.do("freeze", "x")
            (self.trial / "settings.json").write_text(before)
        self.settle()
        self.do("score")
        self.assertIn("because:** too many at once", (self.trial / "report.md").read_text())

    def test_freeze_refuses_bad_roles(self):
        self.make()
        self.do("draw")
        before = (self.trial / "settings.json").read_text()
        for wanted, change in {
                "no longer fits the draw: changes, seed": lambda v: v.update(changes=3, seed=9), "fewer than 6": lambda v: v.update(practice=False),
                "only from a Claude Code transcript": lambda v: v["reviewer"].update(run_as="subagent", record="agy"),
                "tests unit: the seal self-test failed": lambda v: v["tests"]["unit"].update(role=dict(readable=[str(self.folder)])),
                "writer comes from the reviewer's vendor": lambda v: v["writer"].update(vendor="one"),
                "judge 1 comes from the reviewer's vendor": lambda v: v["judges"][0].update(vendor="one"),
                "two judges are the same model": lambda v: v["judges"][1].update(model="judge"), "two judges, or none": lambda v: v["judges"].pop(),
                "expected_usd is needed": lambda v: v["reviewer"].pop("expected_usd"), "needs a vendor": lambda v: v["writer"].pop("vendor"),
                "reviewer: the seal self-test failed": lambda v: v["reviewer"].update(readable=[str(self.folder)])}.items():
            with self.subTest(wanted):
                self.edit("settings.json", change)
                with self.assertRaisesRegex(TrialError, wanted):
                    self.do("freeze")
                (self.trial / "settings.json").write_text(before)

    # No seal here is made to hold hostile code, so only the plain word of the owner lets a trial begin.
    def test_every_trial_needs_trusted_authors(self):
        for more in ({}, dict(reviewer=role("reviewer", "one", expected_usd=1, record="claude", run_as="subagent"))):
            self.folder = Path(tempfile.mkdtemp()).resolve()
            self.addCleanup(shutil.rmtree, self.folder, True)
            self.make(**more)
            self.do("draw")
            for value in (None, False, "false", "true", 1):
                self.edit("settings.json", lambda settings: settings.update(authors_trusted=value))
                with self.subTest(value), self.assertRaisesRegex(TrialError, "authors_trusted to true only if you trust everyone"):
                    self.do("freeze")
            self.edit("settings.json", lambda settings: settings.pop("authors_trusted"))
            with self.assertRaisesRegex(TrialError, "authors_trusted"):
                self.do("freeze")
            self.edit("settings.json", lambda settings: settings.update(authors_trusted=True))
            self.do("freeze")
            self.edit("settings.json", lambda settings: settings.update(authors_trusted=False))
            with self.assertRaisesRegex(TrialError, "changed since the freeze"):
                self.do("next" if more else "review")
            with self.assertRaisesRegex(TrialError, "authors_trusted"):
                self.do("freeze", "the second time")

    # A misspelt or missing run_as must not open a way round that check, and no other role may skip its self-test with it.
    def test_only_a_reviewer_frozen_as_a_subagent_runs_as_one(self):
        self.make()
        self.do("draw")
        before = (self.trial / "settings.json").read_text()
        for name, change in {"reviewer": lambda v: v["reviewer"].update(run_as="subagents"), "writer": lambda v: v["writer"].update(run_as="subagent"),
                             "prover": lambda v: v["prover"].update(run_as="subagent"), "judge 2": lambda v: v["judges"][1].update(run_as="subagent"),
                             "tests unit": lambda v: v["tests"]["unit"]["role"].update(run_as="subagent")}.items():
            self.edit("settings.json", change)
            with self.subTest(name), self.assertRaisesRegex(TrialError, "^%s cannot have run_as" % name):
                self.do("freeze")
            (self.trial / "settings.json").write_text(before)
        self.do("freeze")
        for command, more in (("next", ()), ("import_review", ("c1", None))):
            with self.subTest(command), self.assertRaisesRegex(TrialError, "does not run as a subagent: use `review`"):
                self.do(command, *more)

    # The prover gets one repeat with the reason. If its control fails again, whoever runs the trial sees why.
    def test_a_failed_control_is_told_and_repeated_once(self):
        for name, wanted in (("careless", r"Proofs: unnoticed 1\.$"), ("stubborn", r"Proofs: proves nothing 1\. Without a result: .*these tests also missed a control break")):
            with self.subTest(name):
                self.folder = Path(tempfile.mkdtemp()).resolve()
                self.addCleanup(shutil.rmtree, self.folder, True)
                self.start(changes=1, prover=role(name, "two"))
                self.do("review")
                self.do("write")
                self.assertRegex(self.do("prove"), wanted)

    def test_impossible_amounts_are_refused(self):
        self.make()
        before = (self.trial / "settings.json").read_text()
        for amount in (True, -1, 0, "5", float("inf")):
            self.edit("settings.json", lambda value: value.update(spending_cap_usd=amount))
            with self.assertRaisesRegex(TrialError, "without a spending cap"):
                self.do("draw")
        (self.trial / "settings.json").write_text(before)
        self.do("draw")
        for amount in (True, -1, 0, "5", float("inf")):
            self.edit("settings.json", lambda value: value["reviewer"].update(expected_usd=amount))
            with self.assertRaisesRegex(TrialError, "expected_usd is needed"):
                self.do("freeze")

    def test_a_writer_that_loses_a_finding_is_refused_twice_and_then_stops(self):
        self.start(writer=role("forgetful", "two"))
        self.do("review")
        with self.assertRaisesRegex(TrialError, "refused twice.*is in 0 entries"):
            self.do("write")
        self.assertFalse((self.trial / "private/defects").exists())

    def test_a_prover_with_a_field_of_the_wrong_kind_is_refused(self):
        for prover in ("listed", "silent"):
            with self.subTest(prover):
                self.folder = Path(tempfile.mkdtemp()).resolve()
                self.addCleanup(shutil.rmtree, self.folder, True)
                self.start(prover=role(prover, "two"))
                self.do("review")
                self.do("write")
                with self.assertRaisesRegex(TrialError, "refused twice.*evidence of a source proof and the marker of a run"):
                    self.do("prove")

    def test_a_judge_that_leaves_something_out_is_refused(self):
        for judge, wanted in (("broken", "exactly one object per claim"), ("mute", "wrong shape: KeyError..evidence")):
            with self.subTest(judge):
                self.folder = Path(tempfile.mkdtemp()).resolve()
                self.addCleanup(shutil.rmtree, self.folder, True)
                self.start(judges=[role("judge", "two"), role(judge, "two")])
                self.do("review")
                self.do("write")
                self.do("prove")
                with self.assertRaisesRegex(TrialError, wanted):
                    self.do("judge")

    def test_two_leaks_drop_the_change_and_the_reserve_of_its_kind_steps_in(self):
        self.start(spare=2, reviewer=role("leaky", "one", expected_usd=1, record="agy"), parallel=1)
        self.do("review")
        state = self.state()
        self.assertEqual([], state["order"])
        self.assertEqual(4, len(state["dropped"]))
        for item in state["dropped"]:
            if item["replaced_by"]:
                self.assertEqual(int(item["change"]) % 2, int(item["replaced_by"]) % 2)
        self.assertEqual(8, state["spent"])
        self.assertFalse((self.trial / "private/reports").exists())

    def test_the_cap_stops_the_trial_before_it_is_passed(self):
        self.start(spending_cap_usd=5, parallel=1)
        self.assertIn("1 of 2 changes reviewed, $3.00 of $5 spent, stopped: cap", self.do("review"))
        self.settle()
        self.assertIn("stopped at its spending cap", self.do("score"))

    def test_a_run_that_costs_more_than_expected_can_still_stop_the_trial(self):
        self.start(spending_cap_usd=6, parallel=1)
        real = program.records.read_record
        with unittest.mock.patch.object(program.records, "read_record", lambda *a: {**real(*a), "usd": 1.1}):
            self.do("review")
        self.assertEqual("cap", self.state()["stopped"])

    def test_money_that_is_enough_for_all_is_enough_side_by_side(self):
        self.start(changes=4, spending_cap_usd=12, parallel=2)
        self.assertIn("4 of 4 changes reviewed, $12.00 of $12 spent", self.do("review"))
        self.assertIsNone(self.state()["stopped"])

    # Three at once would set aside 18 of 11 dollars, but the runs cost only 6 in the end.
    def test_the_expected_cost_of_running_reviews_does_not_end_the_trial(self):
        self.start(changes=4, spending_cap_usd=11, parallel=3, reviewer=role("reviewer", "one", expected_usd=2))
        real = program.records.read_record
        with unittest.mock.patch.object(program.records, "read_record", lambda *a: {**real(*a), "usd": 0.5}):
            self.assertEqual("4 of 4 changes reviewed, $6.00 of $11 spent", self.do("review"))

    def test_a_repaired_test_command_makes_the_proofs_again(self):
        good = self.make() and json.loads((self.trial / "settings.json").read_text())["tests"]
        shutil.rmtree(self.folder)
        self.folder.mkdir()
        self.start(tests=dict(unit={**good["unit"], "count_pattern": "never"}))
        self.do("review")
        self.do("write")
        self.assertIn("not run 2", self.do("prove"))
        self.do("judge")
        for wrong, wanted in ((None, "can no longer change: tests are used"), (good, "take their answers out of owner.json first: 1-01")):
            self.edit("settings.json", lambda value: value.update(tests=wrong))
            for owner in (dict(verdicts={"1-01": "serious"}), dict(caught_later=["1-01"])):
                (self.trial / "owner.json").write_text(json.dumps(owner))
                with self.assertRaisesRegex(TrialError, wanted):
                    self.do("freeze", "x")
        (self.trial / "owner.json").unlink()
        self.do("freeze", "the count pattern was wrong")
        self.assertIn("Proofs: unnoticed 2.", self.do("prove"))
        self.assertEqual("2 done now", self.do("judge"))

    def test_which_steps_a_repair_makes_again(self):
        old = dict(finding_pattern="a", writer=dict(command=["x"]), prover=dict(command=["x"]), judges=[dict(command=["x"])], tests=dict(unit=1), reviewer=dict(command=["x"]), parallel=1)
        every = ("defects", "proofs", "judgements")
        for change, wanted in ((dict(finding_pattern="b"), every), (dict(writer=dict(command=["y"])), every), (dict(prover=dict(command=["y"])), every[1:]), (dict(tests=dict(unit=2)), every[1:]),
                               (dict(judges=[dict(command=["y"])]), every[2:]), (dict(judges=[dict(command=["y"])], tests=None), every[1:]), (dict(clean_pattern="new"), every),
                               (dict(reviewer=dict(command=["y"]), parallel=2, authors_trusted=True), ()), ({}, ()), (dict(prover=None), every[1:]),
                               (dict(writer=dict(command=["x"], timeout_seconds=9), prover=dict(command=["x"], timeout_seconds=9), judges=[dict(command=["x"], timeout_seconds=9)]), ())):
            self.assertEqual(wanted, program.Trial.repaired(old, {**old, **change}, {}, {}), change)
        for name, wanted in (("findings.py", every), ("records.py", every), ("prompts/write.md", every), ("new.py", every), ("prove.py", every[1:]), ("prompts/prove.md", every[1:]),
                             ("score.py", ()), ("trial/settings.json", ())):
            self.assertEqual(wanted, program.Trial.repaired(old, old, {name: "1"}, {name: "2"}), name)
            self.assertEqual(wanted, program.Trial.repaired(old, old, {}, {name: "2"}), name)

    def test_a_repaired_script_makes_its_results_again_but_not_what_the_checkpoint_fixed(self):
        self.start(changes=3, early_changes=1)
        self.do("review")
        self.settle()
        self.assertEqual("continue", self.do("checkpoint"))
        self.do("review")
        self.settle()
        first, *later = self.state()["order"]
        real = program.Trial.frozen_files
        with unittest.mock.patch.object(program.Trial, "frozen_files", lambda trial: {**real(trial), "prove.py": "repaired"}):
            self.do("freeze", "a proof was read wrongly")
            told = self.state()["freezes"][1]["changed"]
            self.assertEqual(["file `prove.py`", "kept from before: 9 reviews", "kept from before, because the checkpoint fixed them: the proofs, judgements of %s" % first], told[:3])
            self.assertRegex(told[3], "^made again: the proofs, judgements of ")
            self.assertEqual(sorted(later), sorted(told[3].split(" of ")[1].split(", ")))
            self.assertEqual("0 done now", self.do("write"))
            self.assertIn("2 done now", self.do("prove"))
            self.assertEqual("2 done now", self.do("judge"))
            self.do("score")
        self.assertIn("kept from before, because the checkpoint fixed them", (self.trial / "report.md").read_text())

    def test_a_repair_that_changes_no_result_says_only_what_there_is(self):
        self.start(early_changes=1)
        trial = program.Trial(self.trial)
        self.assertEqual([], trial.redo(()))
        self.assertEqual([], trial.redo(("proofs",)))  # nothing is made yet, and no checkpoint has fixed anything
        self.do("review")
        self.settle()
        self.do("checkpoint")
        self.assertEqual(["kept from before: 3 reviews"], program.Trial(self.trial).redo(()))
        trial = program.Trial(self.trial)
        next(iter(trial.state["changes"].values()))["runs"]["S"] = dict(leaks=1)  # thrown away, so nothing of it is kept
        self.assertEqual(["kept from before: 2 reviews"], trial.redo(()))
        trial.state["order"].remove(next(iter(trial.state["changes"])))  # dropped, so its reviews are not used
        self.assertEqual([], trial.redo(()))

    # Each leak and each failure is paid for, so a specialist that needs a second run costs more.
    def test_discarded_reviews_are_part_of_what_a_reviewer_costs(self):
        self.start(changes=1, parallel=1)
        real, seen = program.Trial.ask, []

        def ask(trial, role, folder, prompt):
            record, output = real(trial, role, folder, prompt)
            if role is trial.settings["reviewer"]:
                seen.append(trial.state["copies"][Path(folder).name][1])
                if seen.count("S") == 1 and seen[-1] == "S":
                    return {**record, "outside": ["x"]}, output
                if seen.count("O1") == 1 and seen[-1] == "O1":
                    raise program.RunFailed("broke off", 3)
                record["usd"] = 2
            return record, output
        with unittest.mock.patch.object(program.Trial, "ask", ask):
            self.do("review")
        self.settle()
        self.do("score")
        text = (self.trial / "report.md").read_text()
        # ordinary: (2 + 3 + 2) / 2, with 3 / 2 of it lost. Specialist: 1 for the leak, which told no cost, and 2.
        self.assertIn("| Second ordinary review | 0 | 3.50 | 1.50 | - |", text)
        self.assertIn("| Specialist | 1 | 3.00 | 1.00 | 3.00 |", text)
        self.assertEqual(10, self.state()["spent"])

    def test_the_leaks_of_a_dropped_change_are_part_of_the_cost_too(self):
        self.start(changes=1, spare=2, parallel=1)
        real, first = program.Trial.ask, self.state()["order"][0]

        def ask(trial, role, folder, prompt):
            record, output = real(trial, role, folder, prompt)
            leaks = role is trial.settings["reviewer"] and trial.state["copies"][Path(folder).name] == [first, "S"]
            return {**record, "outside": ["x"] if leaks else record["outside"]}, output
        with unittest.mock.patch.object(program.Trial, "ask", ask):
            self.do("review")
        self.assertEqual([first], [item["change"] for item in self.state()["dropped"]])
        self.settle()
        with unittest.mock.patch.object(program.score, "report", wraps=program.score.report) as report:
            self.do("score")
        self.assertEqual(dict(O1=0, O2=0, S=2), report.call_args.args[-1])

    def test_a_disagreement_must_be_settled_after_a_cap_stop_too(self):
        self.start(spending_cap_usd=5, parallel=1, plans={n: [dict(by="special", text="an arguable thing")] for n in (1, 2)})
        self.do("review")
        self.settle()
        self.assertEqual("cap", self.state()["stopped"])
        with self.assertRaisesRegex(TrialError, "the judges disagree"):
            self.do("score")

    def test_an_interrupted_review_goes_on_with_a_new_copy(self):
        self.start(parallel=1)
        with unittest.mock.patch.object(program.Trial, "ask", side_effect=KeyboardInterrupt) as ask, self.assertRaises(KeyboardInterrupt):
            self.do("review")
        # A stopped review may have been paid for, so each one is charged, and only once.
        for _ in range(2):
            self.assertIn("2 of 2 changes reviewed, $%d.00 of" % (6 + ask.call_count), self.do("review"))
        self.assertEqual([], self.state()["started"])

    def test_a_stopped_review_is_charged_at_once(self):
        self.start(parallel=1)
        with unittest.mock.patch.object(program.Trial, "ask", side_effect=KeyboardInterrupt) as ask, self.assertRaises(KeyboardInterrupt):
            self.do("review")
        self.assertEqual((ask.call_count, []), (self.state()["spent"], self.state()["started"]))

    def test_a_killed_review_is_charged_when_the_trial_goes_on(self):
        self.start(parallel=1)
        real = program.Trial.ask

        def killed(trial, *rest):
            shutil.copy(self.trial / "private/state.json", self.folder / "left.json")  # what a killed program leaves behind
            return real(trial, *rest)
        with unittest.mock.patch.object(program.Trial, "ask", killed):
            self.do("review")
        shutil.copy(self.folder / "left.json", self.trial / "private/state.json")
        self.assertEqual((5, 1), (self.state()["spent"], len(self.state()["started"])))
        self.assertIn("2 of 2 changes reviewed, $7.00 of", self.do("review"))

    def test_score_charges_a_killed_review_too(self):
        self.start(spending_cap_usd=5, parallel=1)
        self.do("review")
        self.settle()
        state = self.state()
        state["started"] = ["c000000"]
        program.write_json(self.trial / "private/state.json", state)
        self.do("score")
        self.assertEqual(state["spent"] + 1, self.state()["spent"])
        self.assertIn("Counted against the cap: $%.2f" % (state["spent"] + 1), (self.trial / "report.md").read_text())

    # The charge can be what passes the cap, and then no setup may be recommended.
    def test_a_killed_review_can_pass_the_cap_at_the_score(self):
        self.start(spending_cap_usd=6, parallel=1)
        self.do("review")
        self.settle()
        self.assertEqual((6, None), (self.state()["spent"], self.state()["stopped"]))
        state = self.state()
        state["started"] = ["c000000"]
        program.write_json(self.trial / "private/state.json", state)
        self.assertIn("stopped at its spending cap", self.do("score"))
        self.assertEqual("cap", json.loads((self.trial / "result.json").read_text())["stopped"])

    def test_a_charge_that_fails_keeps_the_note_of_the_review(self):
        self.start()
        trial = program.Trial(self.trial)
        trial.state["started"] = ["c1"]
        with self.assertRaises(TypeError):
            trial.pay(dict(usd="much"), "c1")
        self.assertEqual(["c1"], trial.state["started"])

    def test_a_price_without_every_amount_is_refused_before_any_review(self):
        full = dict(input_tokens=1, cache_creation_input_tokens=1, cache_read_input_tokens=0.1, output_tokens=5)
        self.make()
        self.do("draw")
        with unittest.mock.patch.object(program.seal, "self_test"):
            for kind, drop, fine in (("claude", "cache_creation_input_tokens", False), ("agy", "output_tokens", False), ("agy", "cache_creation_input_tokens", True)):
                price = {key: value for key, value in full.items() if key != drop}
                self.edit("settings.json", lambda value: value["reviewer"].update(record=kind, price=price))
                with contextlib.nullcontext() if fine else self.assertRaisesRegex(TrialError, "reviewer.price needs an amount for each of: .*" + drop):
                    self.do("freeze")
            for wrong in ("5", True, None, -1, float("inf")):
                self.edit("settings.json", lambda value: value["reviewer"].update(price={**full, "output_tokens": wrong}))
                with self.assertRaisesRegex(TrialError, "reviewer.price needs"):
                    self.do("freeze", "again")
            self.edit("settings.json", lambda value: value["reviewer"].update(price=5))
            with self.assertRaisesRegex(TrialError, "reviewer.price needs"):
                self.do("freeze", "again")
            self.edit("settings.json", lambda value: value["judges"][1].update(record="claude-code"))
            with self.assertRaisesRegex(TrialError, "judge 2 has an unknown record: claude-code. Known are claude, agy, plain"):
                self.do("freeze", "again")

    def test_a_review_whose_record_cannot_be_read_is_charged_and_repeated_once(self):
        self.start(parallel=1)
        with unittest.mock.patch.object(program.records, "read_record", side_effect=ValueError("not JSON")) as read, self.assertRaisesRegex(TrialError, "cannot be read"):
            self.do("review")
        self.assertIn(read.call_count, (2, 4))  # the second change may have begun
        self.assertEqual((read.call_count, []), (self.state()["spent"], self.state()["started"]))
        trial = program.Trial(self.trial)
        for error in (KeyError("usage"), AttributeError("x"), TypeError("x")):
            with unittest.mock.patch.object(program.records, "read_record", side_effect=error), self.assertRaisesRegex(TrialError, "cannot be read"):
                trial.ask(trial.settings["reviewer"], next((self.trial / "cases").iterdir()), "x")
        self.assertIn("$%d.00 of" % (read.call_count + 6), self.do("review"))

    # A review that broke off still tells its cost, and the cap must count it.
    def test_a_failed_review_is_charged_what_it_reported_but_no_less_than_expected(self):
        for ending, told, charged, before in ((0, 5, 5, ""), (0, 5, 5, "warning\n"), (1, 5, 5, ""), (1, 0.2, 1, ""), (1, None, 1, "")):
            with self.subTest(ending=ending, told=told, before=before):
                test = Base()
                test.setUp()
                self.addCleanup(test.doCleanups)
                test.make(changes=1, reviewer=role("reviewer", "one", expected_usd=1, record="claude"))
                test.do("draw")
                with unittest.mock.patch.object(program.seal, "self_test"):
                    test.do("freeze")

                    def run(command, folder, role, input_text=None, forbidden=(), inspect=None):
                        text = before + json.dumps(dict(type="result", total_cost_usd=told))
                        inspect(text, str(folder))
                        return ending, text, "", []
                    with unittest.mock.patch.object(program.seal, "run", run), self.assertRaises(TrialError):
                        test.do("review")
                self.assertEqual((2 * charged, []), (test.state()["spent"], test.state()["started"]))

    # The program ends at once, with every model it started. The next command charges what was running.
    @unittest.skipUnless(SEALED, "no built-in seal here")
    def test_ctrl_c_ends_the_models_and_the_command_at_once(self):
        slow = [sys.executable, "-c", "import os, time; print(os.getpid(), flush=True); time.sleep(60)", "{folder}", "{prompt}"]
        self.start(changes=4, parallel=2, reviewer=dict(vendor="one", model="slow", expected_usd=1, readable=PYTHON, command=slow))
        for name, wanted in ((signal.SIGINT, 2), (signal.SIGTERM, 4)):
            running = subprocess.Popen([sys.executable, "-B", str(HERE.parent / "trial.py"), "review", str(self.trial)], stderr=subprocess.PIPE, text=True,
                                       preexec_fn=lambda: signal.signal(signal.SIGINT, signal.SIG_DFL))  # a background job of a shell would ignore it
            self.addCleanup(running.stderr.close)
            self.addCleanup(running.kill)
            until, ours = time.monotonic() + 40, []
            while time.monotonic() < until and len(ours) < 2:
                time.sleep(0.2)
                listed = subprocess.run(["ps", "-Ao", "pid=,command="], capture_output=True, text=True).stdout.splitlines()
                ours = [line for line in listed if "time.sleep(60)" in line and str(self.trial) in line and "sandbox-exec" not in line]
            self.assertEqual(2, len(ours))
            running.send_signal(name)
            self.assertEqual(130, running.wait(10))
            self.assertIn("stopped. Run the same command again", running.stderr.read())
            for line in ours:
                until = time.monotonic() + 10
                while time.monotonic() < until and subprocess.run(["ps", "-p", line.split()[0]], capture_output=True).returncode == 0:
                    time.sleep(0.05)
                self.assertNotEqual(0, subprocess.run(["ps", "-p", line.split()[0]], capture_output=True).returncode)
            self.assertEqual(2, len(self.state()["started"]))
            self.assertEqual((wanted, None), (self.state()["spent"] + 2, self.state()["stopped"]))
            self.assertEqual(wanted, len(list((self.trial / "cases").iterdir())))

    def test_a_background_job_goes_on_ignoring_ctrl_c(self):
        for name in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
            self.addCleanup(signal.signal, name, signal.getsignal(name))
            signal.signal(name, signal.SIG_IGN if name == signal.SIGINT else signal.SIG_DFL)
        with contextlib.redirect_stdout(None):
            self.assertEqual(0, program.main(["power", "6", "0", "1", "1"]))
        self.assertEqual([signal.SIG_IGN, program.seal.end_at_once, program.seal.end_at_once],
                         [signal.getsignal(name) for name in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)])

    def test_a_program_that_has_just_ended_can_be_stopped(self):
        done = subprocess.Popen([sys.executable, "-c", "pass"], start_new_session=True)
        done.wait()
        program.seal._kill(done)
        for error in (ProcessLookupError, PermissionError):  # macOS gives the second before the program is collected
            with unittest.mock.patch.object(program.seal.os, "killpg", side_effect=error):
                program.seal._kill(done)

    # Its output was piped to a program that has ended, or its terminal is closed.
    def test_ctrl_c_ends_the_command_when_nothing_takes_its_message(self):
        code = "import os, sys; sys.path.insert(0, sys.argv[1]); import seal; r, w = os.pipe(); os.close(r); os.dup2(w, 2); seal.end_at_once()"
        self.assertEqual(130, subprocess.run([sys.executable, "-B", "-c", code, str(HERE.parent)], timeout=20).returncode)

    def test_nothing_starts_once_ctrl_c_has_begun(self):
        seal_, started = program.seal, threading.Event()
        with unittest.mock.patch.object(seal_, "_guard", threading.RLock()), unittest.mock.patch.object(seal_, "_programs", {}), \
                unittest.mock.patch.object(seal_.os, "_exit"), unittest.mock.patch.object(seal_.os, "write"), \
                unittest.mock.patch.object(seal_.subprocess, "Popen", side_effect=lambda *a, **k: started.set() or (_ for _ in ()).throw(OSError("started"))):
            def start():
                with contextlib.suppress(OSError):
                    seal_.run([sys.executable], self.folder, dict(wrapper=["x"]))
            seal_.end_at_once()  # keeps the guard, held by this thread
            other = threading.Thread(target=start, daemon=True)
            other.start()
            self.assertFalse(started.wait(0.7))
            seal_._guard.release()
            self.assertTrue(started.wait(10))
            other.join()

    def test_a_review_is_noted_only_by_one_thread_at_a_time(self):
        self.start(changes=1)
        trial = program.Trial(self.trial)
        with trial.lock:
            other = threading.Thread(target=trial.begin, args=(Path("c1"),), daemon=True)
            other.start()
            other.join(0.5)
            self.assertNotIn("started", trial.state)
        other.join(10)
        self.assertEqual(["c1"], trial.state["started"])

    def test_an_unexpected_error_is_charged_and_not_repeated(self):
        self.start(changes=1)
        with unittest.mock.patch.object(program.Trial, "ask", side_effect=OSError("disk full")) as ask, self.assertRaisesRegex(OSError, "disk full"):
            self.do("review")
        self.assertEqual((1, 1), (ask.call_count, self.state()["spent"]))

    def test_a_failed_program_still_shows_its_output(self):
        shown = []
        code = program.seal.run([sys.executable, "-c", "print('cost'); raise SystemExit(3)"], self.folder, dict(readable=PYTHON), inspect=lambda text, scratch: shown.append(text))[0]
        self.assertEqual((3, ["cost\n"]), (code, shown))

    def test_a_review_that_cannot_start_costs_nothing(self):
        self.start(parallel=1)
        with unittest.mock.patch.object(program.seal, "run", side_effect=program.seal.SealError("program not found")), \
                unittest.mock.patch.object(program.seal, "self_test"), self.assertRaisesRegex(program.seal.SealError, "not found"):
            self.do("review")
        self.assertEqual((0, []), (self.state()["spent"], self.state()["started"]))

    def test_a_broken_transcript_can_be_settled(self):
        self.start(reviewer=role("reviewer", "one", expected_usd=1, record="claude", run_as="subagent"))
        case = self.do("next").splitlines()[0].split(":")[0]
        transcript = self.folder / "t.jsonl"
        transcript.write_text('{"text": "%s/task.md"}\n{"type": "assi' % (self.trial / "cases" / case))
        with self.assertRaisesRegex(TrialError, "cannot be read.*add --ended"):
            self.do("import_review", case, str(transcript))
        self.assertEqual(0, self.state()["spent"])
        self.assertIn("Its cost is counted", self.do("import_review", case, str(transcript), True))
        self.assertEqual(1, self.state()["spent"])
        cases = [line.split(":")[0] for line in self.do("next").splitlines()]
        self.assertIn("Its cost is counted", self.do("import_review", cases[0], None, True))  # it broke off before it had a transcript
        self.assertEqual(2, self.state()["spent"])
        transcript.write_text("{}")
        with self.assertRaisesRegex(TrialError, "leave the transcript out and add --ended"):
            self.do("import_review", cases[1], str(transcript), True)
        transcript.write_text(json.dumps(dict(type="result", total_cost_usd=7, result="%s/task.md" % (self.trial / "cases" / cases[1]))) + '\n{"type": "assi')
        self.do("import_review", cases[1], str(transcript), True)
        self.assertEqual(9, self.state()["spent"])
        case = self.do("next").splitlines()[0].split(":")[0]
        transcript.write_text(json.dumps(dict(type="result", total_cost_usd=4, result="%s/task.md" % (self.trial / "cases" / case))))
        self.do("import_review", case, str(transcript), True)
        self.assertEqual(13, self.state()["spent"])

    # A repair may change how the reviewer runs, so the owner must see what it was before and after.
    def test_the_report_names_every_changed_setting(self):
        self.start(parallel=1)
        self.do("review")

        def change(value):
            value["reviewer"]["timeout_seconds"] = 60
            value["reviewer"]["command"].append("--effort=low")
            value["parallel"] = 2
            del value["prover"]["readable"]
        self.edit("settings.json", change)
        with unittest.mock.patch.object(program.seal, "self_test"):
            self.assertIn("setting `parallel`: from `1` to `2`", self.do("freeze", "a repair"))
            changed = self.state()["freezes"][1]["changed"]
            self.assertIn("".join("  - %s\n" % line for line in changed), (self.trial / "record-2.md").read_text())
            self.assertEqual(["parallel", "prover.readable", "reviewer.command", "reviewer.timeout_seconds"], [line.split("`")[1] for line in changed if "`" in line])
            self.assertEqual("kept from before: 6 reviews", changed[4])
            self.assertIn("from not set to `60`", changed[3])
            self.assertIn("to not set", changed[1])
            self.edit("settings.json", lambda value: value["prover"].update(readable=PYTHON))
            self.do("freeze", "put back")
        self.settle()
        self.do("score")
        text = (self.trial / "report.md").read_text()
        self.assertRegex(text, r"because:\*\* a repair\n\n(- setting .*\n)*- setting `reviewer.command`: from .* to .*--effort=low")

    def test_a_changed_script_is_named(self):
        told = lambda old, new: program.Trial.what_changed(old, new, {}, {})
        self.assertEqual(["setting `e`: from not set to `{}`"], told(dict(a=1), dict(a=1, e={})))
        self.assertEqual(["setting `a`: from `1` to `true`"], told(dict(a=1, b=0), dict(a=True, b=0)))
        self.assertEqual(["setting `judges.2.model`: from `\"x\"` to `\"y\"`"], told(dict(judges=[dict(model="x"), dict(model="x")]), dict(judges=[dict(model="x"), dict(model="y")])))
        self.assertEqual(["setting `p.m`: from `1` to not set"], told(dict(p=dict(m=1)), dict(p={})))
        self.assertEqual(["setting `p.m`: from not set to `1`"], told(dict(p={}), dict(p=dict(m=1))))
        self.assertEqual(["setting `list`: from `[1]` to `[2]`"], told(dict(list=[1]), dict(list=[2])))
        self.assertEqual(["setting `p`: from `\"a\"` to `` \"`a`\" ``"], told(dict(p="a"), dict(p="`a`")))
        secret = told(dict(tests=dict(unit=dict(role=dict(set_environment=dict(KEY="old"))))), dict(tests=dict(unit=dict(role=dict(set_environment=dict(KEY="new"))))))
        self.assertEqual(["setting `tests.unit.role.set_environment.KEY`: from a value that is not shown to a value that is not shown"], secret)
        same = dict(a=1, r=dict(x=1), e={})
        self.assertEqual(["file `new.py`", "file `score.py`"],
                         program.Trial.what_changed(same, same, {"score.py": "1", "seal.py": "1", "trial/settings.json": "1"}, {"score.py": "2", "seal.py": "1", "trial/settings.json": "2", "new.py": "1"}))

    def test_without_a_reserve_the_trial_goes_on_and_says_so(self):
        self.start(parallel=1)
        real = program.records.read_record

        def leak(kind, text, folder, *rest):
            record = real(kind, text, folder, *rest)
            number = json.loads((Path(folder) / "repo/plan.json").read_text())["number"]
            return {**record, "outside": ["x"] if number == 1 else []}
        with unittest.mock.patch.object(program.records, "read_record", leak):
            self.do("review")
        self.settle()
        self.assertIn("no reserve was left", self.do("score"))

    def test_a_writer_that_opens_something_else_stops_the_trial(self):
        self.start(writer=role("leaky", "two", record="agy"))
        self.do("review")
        with self.assertRaisesRegex(TrialError, "opened something outside its folder"):
            self.do("write")

    def test_lines_that_look_like_findings_must_be_settled_by_hand(self):
        self.start(plans={n: [dict(by="all", text="x\n- P1: a remark")] for n in (1, 2)}, severities=["P1"], parallel=1)
        self.do("review")
        with self.assertRaisesRegex(TrialError, "do not match finding_pattern") as caught:
            self.do("write")
        (self.trial / "not-findings.json").write_text(json.dumps([json.loads(str(caught.exception).splitlines()[-1])]))
        with self.assertRaisesRegex(TrialError, "refused twice"):  # past that check; the stand-in cannot quote this report
            self.do("write")

    def test_a_proof_that_does_not_run_is_asked_for_again(self):
        self.start(prover=role("clumsy", "two"))
        self.do("review")
        self.do("write")
        self.assertIn("Proofs: unnoticed 2.", self.do("prove"))

    def test_a_disagreement_waits_for_the_owner(self):
        self.start(plans={n: [dict(by="special", text="an arguable thing")] for n in (1, 2)})
        self.do("review")
        self.settle()
        with self.assertRaisesRegex(TrialError, "the judges disagree on 1-01, 2-01|2-01, 1-01"):
            self.do("score")
        self.assertIn("2 open", self.do("owner_list"))
        listed = (self.trial / "owner-list.md").read_text()
        self.assertIn("an arguable thing", listed)
        self.assertNotIn("raised", listed)
        (self.trial / "owner.json").write_text(json.dumps(dict(verdicts={"1-01": "yes"})))
        with self.assertRaisesRegex(TrialError, "owner.json: use serious"):
            self.do("score")
        (self.trial / "owner.json").write_text(json.dumps(dict(verdicts={"1-01": "serious", "2-01": "not serious"}, caught_later=["1-01"])))
        self.do("score")
        text = (self.trial / "report.md").read_text()
        self.assertIn("The owner settled 2 disagreements", text)
        self.assertIn("caught later anyway: 1 of 1", text)

    def test_an_interrupted_build_is_made_again(self):
        self.start()
        (self.trial / "private/changes/1").mkdir(parents=True)
        self.assertIn("2 of 2 changes reviewed", self.do("review"))

    # The judges can still decide, but a wrong test command must not go unseen.
    def test_tests_that_never_run_are_told_at_once(self):
        self.start(tests=dict(unit=dict(command=[sys.executable, "-c", "pass"], failure_pattern="x", count_pattern="y", role=dict(readable=PYTHON))))
        self.do("review")
        self.do("write")
        self.assertRegex(self.do("prove"), r"Proofs: not run 2\. Without a result: .*on the untouched copy: no test ran")

    def test_the_owner_cannot_overrule_agreement(self):
        self.start()
        self.do("review")
        self.settle()
        (self.trial / "owner.json").write_text(json.dumps(dict(verdicts={"1-01": "rejected"})))
        with self.assertRaisesRegex(TrialError, "which the judges settled"):
            self.do("score")

    def test_the_checkpoint_says_only_whether_to_go_on(self):
        for by, wanted in (("special", "continue"), ("ordinary", "stop")):
            with self.subTest(by):
                self.folder = Path(tempfile.mkdtemp()).resolve()
                self.addCleanup(shutil.rmtree, self.folder, True)
                self.start(changes=3, early_changes=1, plans={n: [dict(by=by, text="a wrong sum")] for n in (1, 2, 3)})
                with self.assertRaisesRegex(TrialError, "exactly the first 1"):
                    self.do("checkpoint")
                self.do("review")
                self.assertEqual(1, len(self.state()["changes"]))
                self.settle()
                with self.assertRaisesRegex(TrialError, "1 of 3 changes are complete"):
                    self.do("score")
                self.assertEqual(wanted, self.do("checkpoint"))
                with self.assertRaisesRegex(TrialError, "already passed"):
                    self.do("checkpoint")
                self.do("review")
                self.assertEqual(3 if wanted == "continue" else 1, len(self.state()["changes"]))
                self.settle()
                self.assertIn("Not shown", self.do("score"))

    def test_a_trial_that_stopped_at_its_cap_says_so_after_the_checkpoint(self):
        self.start(changes=3, early_changes=1, plans={n: [dict(by="ordinary", text="a wrong sum")] for n in (1, 2, 3)})
        self.do("review")
        self.settle()
        trial = program.Trial(self.trial)
        trial.state["stopped"] = "cap"
        trial.save()
        self.assertEqual(("stop", "cap"), (self.do("checkpoint"), self.state()["stopped"]))
        self.assertIn("stopped at its spending cap", self.do("score"))

    # The leads seen are 4, 0, 4 and 0. Only the planned lead may enter the simulation, never the lead seen so far.
    def test_a_trial_too_weak_to_find_the_planned_lead_stops(self):
        many = [dict(by="special", text="no test covers rule %d" % n) for n in range(4)]
        self.start(changes=8, early_changes=4, planned_lead=0.5, plans={n: many if n % 2 else [] for n in range(1, 9)}, clean_pattern="^Report$", tests=None)
        self.do("review")
        self.settle()
        with self.assertRaisesRegex(TrialError, "4 of 8 changes are complete"):
            self.do("score")
        before = self.state()
        for wanted, change in (("stop", {}), ("continue", dict(planned_lead=6)), ("continue", dict(planned_from_earlier_runs=True)), ("continue", dict(planned_lead=None))):
            with self.subTest(change):
                run = program.Trial(self.trial)
                run.state, run.settings = json.loads(json.dumps(before)), {**run.settings, **change}
                self.assertEqual(wanted, run.checkpoint())
        (self.trial / "private/state.json").write_text(json.dumps(before))
        self.do("checkpoint")
        self.assertIn("too weak", self.do("score"))

    def test_the_checkpoint_needs_settled_verdicts_and_locks_them(self):
        self.start(changes=3, early_changes=1, plans={n: [dict(by="special", text="an arguable thing")] for n in (1, 2, 3)})
        self.do("review")
        self.settle()
        with self.assertRaisesRegex(TrialError, "the judges disagree"):
            self.do("checkpoint")
        name = self.state()["order"][0] + "-01"
        (self.trial / "owner.json").write_text(json.dumps(dict(verdicts={name: "serious"})))
        self.assertEqual("continue", self.do("checkpoint"))
        (self.trial / "owner.json").write_text(json.dumps(dict(verdicts={name: "rejected"})))
        with self.assertRaisesRegex(TrialError, "can no longer change"):
            self.do("owner_list")

    def test_subagent_reviews(self):
        self.start(reviewer=role("reviewer", "one", expected_usd=1, record="claude", run_as="subagent"))
        with self.assertRaisesRegex(TrialError, "use `next`"):
            self.do("review")
        clone = self.folder / "clone"
        git(self.folder, "clone", "-q", str(self.repo), str(clone))
        for place in (self.repo, clone, self.trial, self.folder):
            with contextlib.chdir(place), self.assertRaisesRegex(TrialError, "empty folder outside the repository"):
                self.do("next")
        frozen = (self.trial / "settings.json").read_text()
        self.edit("settings.json", lambda value: value.update(parallel=1))
        with self.assertRaisesRegex(TrialError, "changed since the freeze"):
            self.do("next")
        with self.assertRaisesRegex(TrialError, "changed since the freeze"):
            self.do("import_review", "c000000", "x")
        (self.trial / "settings.json").write_text(frozen)
        waiting = self.do("next").splitlines()
        self.assertEqual((6, waiting), (len(waiting), sorted(waiting)))
        self.assertEqual(1, len({re.sub(r"c[0-9a-f]{6}", "X", line) for line in waiting}))
        self.assertEqual(waiting, self.do("next").splitlines())
        transcript = self.folder / "t.jsonl"

        def finish(case, path=None, report="P1 app.py:1 a wrong sum here\n"):
            folder = self.trial / "cases" / case
            if report:
                (folder / "work/report.md").write_text(report)
            transcript.write_text(json.dumps(dict(type="assistant", message=dict(id="m", content=[
                dict(type="tool_use", id="t", name="Read", input=dict(file_path=path or str(folder / "task.md"))), dict(type="text", text="DONE with %s/task.md" % folder)]))))
            return self.do("import_review", case, str(transcript))
        cases = [line.split(":")[0] for line in waiting]
        text = json.dumps(dict(type="assistant", message=dict(id="m", content=[dict(type="tool_use", id="t", name="Read", input=dict(file_path=str(self.trial / "cases" / cases[0] / "task.md")))])))
        transcript.write_text(text)
        spent = self.state()["spent"]
        with self.assertRaisesRegex(TrialError, "has not answered DONE yet"):
            self.do("import_review", cases[0], str(transcript))
        said = json.loads(text)
        said["message"]["content"].insert(0, dict(type="text", text="I will read it and answer DONE."))
        transcript.write_text(json.dumps(said))  # announced, but still at work
        with self.assertRaisesRegex(TrialError, "has not answered DONE yet"):
            self.do("import_review", cases[0], str(transcript))
        self.assertEqual(spent, self.state()["spent"])
        self.assertIn("ended without a report", self.do("import_review", cases[0], str(transcript), True))
        cases = [line.split(":")[0] for line in self.do("next").splitlines()]
        self.assertIn("ended without a report", finish(cases[0], report=None))
        fresh = [line.split(":")[0] for line in self.do("next").splitlines()]
        self.assertEqual((6, 5), (len(fresh), len(set(fresh) & set(cases))))
        cases = [name for name in fresh]
        with self.assertRaisesRegex(TrialError, "not a copy that waits"):
            self.do("import_review", "c000000", str(transcript))
        finish(cases[0])
        with self.assertRaisesRegex(TrialError, "belongs to another review"):
            self.do("import_review", cases[1], str(transcript))
        self.assertIn("does not count", finish(cases[1], path="/etc/hosts"))
        for case in cases[2:]:
            self.assertIn("counts", finish(case))
        again = self.do("next").splitlines()
        self.assertEqual(1, len(again))
        self.assertNotIn(again[0].split(":")[0], cases)
        finish(again[0].split(":")[0])
        self.assertIn("2 of 2 changes reviewed, $", self.do("next"))
        self.do("write")
        self.assertEqual(1, len(json.loads((self.trial / "private/defects/1.json").read_text())["defects"]))

    def test_subagent_copies_stay_listed_when_the_cap_is_reached(self):
        self.start(spending_cap_usd=5, reviewer=role("reviewer", "one", expected_usd=1, record="claude", run_as="subagent"))
        lines = self.do("next").splitlines()
        self.assertEqual(4, len(lines))
        self.assertIn("no room for more until these are imported", lines[-1])
        self.assertEqual(lines, self.do("next").splitlines())
        self.assertIsNone(self.state()["stopped"])
        for missing in ("missing.jsonl", None):  # forgotten, and not said to have ended
            with self.assertRaisesRegex(TrialError, "no transcript at"):
                self.do("import_review", lines[0].split(":")[0], missing)
        for line in lines[:3]:
            case = line.split(":")[0]
            (self.trial / "cases" / case / "work/report.md").write_text("P1 app.py:1 a wrong sum here\n")
            transcript = self.folder / "t.jsonl"
            transcript.write_text(json.dumps(dict(type="assistant", message=dict(id="m", content=[dict(type="text", text="DONE %s/task.md" % (self.trial / "cases" / case))]))))
            self.assertIn("counts", self.do("import_review", case, str(transcript)))
        self.assertIn("1 of 2 changes reviewed, $3.00 of $5 spent, stopped: cap", self.do("next"))

    # Killed right after its first save, an import must be there as a whole: run again, it may neither charge nor count a leak twice.
    def test_an_import_is_kept_whole_or_not_at_all(self):
        self.start(reviewer=role("reviewer", "one", expected_usd=1, record="claude", run_as="subagent"))
        first, second, third, fourth = [line.split(":")[0] for line in self.do("next").splitlines()][:4]
        transcript, real = self.folder / "t.jsonl", program.Trial.save

        def killed(trial):
            real(trial)
            raise KeyboardInterrupt
        for number, (case, path, report, dropped) in enumerate((
                (first, None, "P1 app.py:1 a wrong sum here\n", False), (second, "/etc/hosts", "P1 x\n", False), (third, None, "", False), (fourth, None, "P1 x\n", True)), 1):
            folder = self.trial / "cases" / case
            (folder / "work/report.md").write_text(report)
            transcript.write_text(json.dumps(dict(type="assistant", message=dict(id="m", content=[
                dict(type="tool_use", id="t", name="Read", input=dict(file_path=path or str(folder / "task.md"))), dict(type="text", text="DONE with %s/task.md" % folder)]))))
            if dropped:
                trial = program.Trial(self.trial)
                trial.drop(trial.state["open"][case][0])
                trial.save()
            name, which = self.state()["open"][case]
            with unittest.mock.patch.object(program.Trial, "save", killed), self.assertRaises(KeyboardInterrupt):
                self.do("import_review", case, str(transcript))
            state = self.state()
            run = state["changes"][name]["runs"].get(which, {})
            self.assertEqual((number, False), (state["spent"], case in state["open"]))
            self.assertEqual((case == first, case == second, 1 if case in (second, third) else 0), (run.get("accepted", False), run.get("leaks", 0) == 1, run.get("discarded_usd", 0)))
            with self.assertRaisesRegex(TrialError, "it is settled"):
                self.do("import_review", case, str(transcript))
            self.assertEqual(state, self.state())

    # A dropped change's other copies may be running. Their cost must not disappear.
    def test_the_copies_of_a_dropped_change_are_settled_too(self):
        self.start(reviewer=role("reviewer", "one", expected_usd=1, record="claude", run_as="subagent"))
        self.do("next")
        trial = program.Trial(self.trial)
        case, (name, _) = next(iter(trial.state["open"].items()))
        trial.drop(name)
        trial.state["stopped"] = "cap"
        trial.save()
        self.assertEqual(3, self.do("next").count("do not launch it, its change was dropped"))
        with self.assertRaisesRegex(TrialError, "cost of these copies is still open"):
            self.do("score")
        (self.trial / "cases" / case / "work/x").write_text("begun")
        with self.assertRaisesRegex(TrialError, "was launched"):
            self.do("import_review", case, None, False, True)
        (self.trial / "cases" / case / "work/x").unlink()
        self.assertIn("never launched", self.do("import_review", case, None, False, True))
        self.assertNotIn(case, self.do("next"))

    # One change leaks at 1 dollar. Its repeat and the other change no longer both fit, so the second change must not start on its money.
    def test_a_repeat_keeps_its_money(self):
        self.start(spending_cap_usd=11, parallel=2, reviewer=role("reviewer", "one", expected_usd=2))
        real, calls = program.records.read_record, []

        def read(*a):
            calls.append(1)
            leak = len(calls) == 1
            return {**real(*a), "usd": 1 if leak else 2, "outside": ["Read /x"] if leak else []}
        with unittest.mock.patch.object(program.records, "read_record", read):
            self.assertIn("1 of 2 changes reviewed, $7.00 of $11 spent, stopped: cap", self.do("review"))

    # Both set aside all the money. A leak at half a dollar leaves no room for both, but each still fits alone.
    def test_two_changes_do_not_block_each_other_near_the_cap(self):
        for _ in range(3):
            self.folder = Path(tempfile.mkdtemp()).resolve()
            self.addCleanup(shutil.rmtree, self.folder, True)
            self.start(spending_cap_usd=6, parallel=2, reviewer=role("reviewer", "one", expected_usd=1))
            real, calls = program.records.read_record, []

            def read(*a):
                calls.append(1)
                leak = len(calls) == 1
                return {**real(*a), "usd": 0.5 if leak else 0.8, "outside": ["Read /x"] if leak else []}
            with unittest.mock.patch.object(program.records, "read_record", read):
                self.assertEqual("2 of 2 changes reviewed, $5.30 of $6 spent", self.do("review"))

    # Change one needs two more reviews and change two needs one. There is money for one.
    def test_the_last_money_completes_a_change(self):
        for subagent in (True, False):
            with self.subTest(subagent):
                self.folder = Path(tempfile.mkdtemp()).resolve()
                self.addCleanup(shutil.rmtree, self.folder, True)
                extra = dict(record="claude", run_as="subagent") if subagent else {}
                self.start(spending_cap_usd=12, parallel=3, reviewer=role("reviewer", "one", expected_usd=2, **extra))
                trial = program.Trial(self.trial)
                for name, roles in zip(trial.state["order"], (("O1",), ("O1", "O2"))):
                    trial.source_of(name)
                    trial.state["changes"][name]["runs"] = {one: dict(accepted=True, leaks=0) for one in roles}
                trial.state["spent"] = 10
                trial.save()
                second = trial.state["order"][1]
                if subagent:
                    self.assertEqual(2, len(self.do("next").splitlines()))
                    self.assertEqual([[second, "S"]], list(self.state()["open"].values()))
                else:
                    self.assertIn("1 of 2 changes reviewed, $12.00 of $12 spent, stopped: cap", self.do("review"))

    def test_a_dear_first_run_stops_the_next_before_the_cap_is_passed(self):
        self.start(spending_cap_usd=7, parallel=1, reviewer=role("reviewer", "one", expected_usd=2))
        real = program.records.read_record
        with unittest.mock.patch.object(program.records, "read_record", lambda *a: {**real(*a), "usd": 3.5}):
            self.assertIn("$3.50 of $7 spent, stopped: cap", self.do("review"))

    def test_without_tests_or_judges_everything_goes_to_the_owner(self):
        self.start(tests=None, judges=[])
        self.do("review")
        self.do("write")
        self.assertIn("skipped", self.do("prove"))
        self.do("judge")
        self.assertIn("2 open", self.do("owner_list"))


# Another repository must be able to copy this folder as it is.
class PortableTests(unittest.TestCase):
    def test_nothing_names_the_repository_it_was_written_in(self):
        for path in [*HERE.parent.rglob("*.py"), *HERE.parent.rglob("*.md"), *HERE.parent.rglob("*.json")]:
            text = path.read_text(encoding="utf-8").lower()
            for word in ("parch" + "well", "kaf" + "ka", "event" + "hubs", "dot" + "net", "terra" + "form", "agents" + r"\.md", "ha" + r"ri\w*"):
                self.assertIsNone(re.search(r"\b%s\b" % word, text), "%s names %s" % (path.name, word))

    def test_the_example_has_every_needed_setting(self):
        example = json.loads((HERE.parent / "example-settings.json").read_text())
        self.assertEqual([], [name for name in program.NEEDED if name not in example])

    def test_only_the_standard_library_is_used(self):
        own = {path.stem for path in HERE.parent.glob("*.py")}
        for path in HERE.parent.glob("*.py"):
            for name in re.findall(r"^\s*(?:from|import) (\w+)", path.read_text(), re.M):
                self.assertTrue(name in own or name in sys.stdlib_module_names, name)


if __name__ == "__main__":
    unittest.main()
