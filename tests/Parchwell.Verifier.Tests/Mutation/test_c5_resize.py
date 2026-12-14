"""Checks for the C5 re-cut proposal script.

The pricing and proposal tests use synthetic text and mutants. The command-line
test builds a throwaway git repository with a measured commit and a grown
working tree, because the script reads the measured text with `git show`.
"""

from __future__ import annotations

import contextlib
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import c5_resize as resize
import c5_workflow as workflow


def line(text: str, number: int) -> int:
    """UTF-16 offset of 1-based line `number` in `text`."""
    return workflow.line_starts(text)[number - 1]


def priced(start: int, end: int, seconds: float, static: bool = False) -> resize.Priced:
    return resize.Priced(start, end, seconds, static, False)


# Ten lines of ten characters each, so line n starts at offset 10 * (n - 1).
TEN = "".join(f"line {n:03d}.\n" for n in range(1, 11))


class EstimateTests(unittest.TestCase):
    def test_estimate_adds_setup_main_work_over_parallelism_and_static_work(self):
        mutants = [priced(0, 5, 100.0), priced(10, 15, 60.0), priced(20, 25, 30.0, static=True)]
        # 50 + (100 + 60) / 2 + 30 = 160
        self.assertEqual(resize.estimate(mutants, setup=50.0, parallelism=2), 160)

    def test_estimate_rounds_up(self):
        self.assertEqual(resize.estimate([priced(0, 5, 1.0)], setup=10.0, parallelism=2), 11)

    def test_empty_span_costs_setup(self):
        self.assertEqual(resize.estimate([], setup=12.0, parallelism=2), 12)


class CandidateTests(unittest.TestCase):
    def test_candidates_are_line_starts_after_start_and_before_end(self):
        self.assertEqual(resize.candidates(TEN, lower=0), [10, 20, 30, 40, 50, 60, 70, 80, 90])

    def test_candidates_respect_lower_bound(self):
        self.assertEqual(resize.candidates(TEN, lower=40), [50, 60, 70, 80, 90])

    def test_no_candidate_strictly_inside_a_static_region(self):
        text = ("class C\n{\n    private static readonly int[] A =\n        { 1 };\n"
                "    void M() { }\n}\n")
        start, end = workflow.static_regions(text)[0]
        found = resize.candidates(text, lower=0)
        self.assertIn(start, found)
        self.assertIn(end, found)
        self.assertFalse(any(start < cut < end for cut in found))


class ProposeTests(unittest.TestCase):
    def propose(self, mutants, *, aim, current, fixed=(), setup=0.0):
        return resize.propose(TEN, mutants, aim=aim, current_count=current, fixed=fixed,
                              setup=setup, parallelism=1)

    def test_keeps_the_count_when_it_meets_the_aim_and_balances_the_spans(self):
        mutants = [priced(line(TEN, n), line(TEN, n) + 5, 10.0) for n in range(1, 11)]
        result = self.propose(mutants, aim=60, current=2)
        self.assertEqual(result.count, 2)
        self.assertEqual(result.cuts, (50,))
        self.assertEqual([span.estimate for span in result.spans], [50, 50])

    def test_adds_the_fewest_spans_that_meet_the_aim(self):
        mutants = [priced(line(TEN, n), line(TEN, n) + 5, 10.0) for n in range(1, 11)]
        result = self.propose(mutants, aim=40, current=2)
        self.assertEqual(result.count, 3)
        self.assertTrue(all(span.estimate <= 40 for span in result.spans))
        self.assertEqual(max(span.estimate for span in result.spans), 40)

    def test_never_lowers_the_count(self):
        mutants = [priced(0, 5, 1.0)]
        self.assertEqual(self.propose(mutants, aim=1000, current=4).count, 4)

    def test_aim_boundary_below_at_and_above(self):
        mutants = [priced(line(TEN, n), line(TEN, n) + 5, 10.0) for n in range(1, 11)]
        self.assertEqual(self.propose(mutants, aim=50, current=1).count, 2)   # at: 50 fits
        self.assertEqual(self.propose(mutants, aim=49, current=1).count, 3)   # below
        self.assertEqual(self.propose(mutants, aim=100, current=1).count, 1)  # whole file at the aim

    def test_ties_on_largest_estimate_go_to_the_smaller_sum_of_squares(self):
        # Spans of 30/30/40 and 40/40/20 share the largest estimate 40; 30/30/40 has the smaller sum of squares.
        mutants = [priced(line(TEN, n), line(TEN, n) + 5, 10.0) for n in range(1, 11)]
        result = self.propose(mutants, aim=40, current=3)
        self.assertEqual(sorted(span.estimate for span in result.spans), [30, 30, 40])

    def test_sum_of_squares_decides_between_layouts_with_the_same_largest_estimate(self):
        # Found by search: minimising only the largest estimate ends with spans 20 and 35 instead of 30 and 25.
        weights = [30, 5, 30, 30, 5, 30, 20, 10, 5, 20]
        mutants = [priced(line(TEN, n), line(TEN, n) + 5, float(w)) for n, w in enumerate(weights, start=1)]
        result = self.propose(mutants, aim=40, current=2)
        self.assertEqual(result.cuts, (10, 30, 40, 60, 80))
        self.assertEqual([span.estimate for span in result.spans], [30, 35, 30, 35, 30, 25])

    def test_same_input_gives_the_same_cuts(self):
        mutants = [priced(line(TEN, n), line(TEN, n) + 5, float(n)) for n in range(1, 11)]
        first = self.propose(mutants, aim=20, current=2)
        second = self.propose(list(reversed(mutants)), aim=20, current=2)
        self.assertEqual(first.cuts, second.cuts)

    def test_a_mutant_across_a_cut_goes_to_the_crossing_shard(self):
        mutants = [priced(line(TEN, 1), line(TEN, 9), 10.0)] + [
            priced(line(TEN, n), line(TEN, n) + 5, 10.0) for n in range(1, 11)]
        result = self.propose(mutants, aim=60, current=2)
        self.assertEqual(result.crossing.tested, 1)
        self.assertEqual(sum(span.tested for span in result.spans), 10)

    def test_a_segment_no_cut_can_split_stands_alone_and_the_rest_is_still_cut(self):
        weights = [10, 10, 500, 10, 10, 10, 10, 10, 10, 10]
        mutants = [priced(line(TEN, n), line(TEN, n) + 5, float(w)) for n, w in enumerate(weights, start=1)]
        result = self.propose(mutants, aim=30, current=1)
        stuck = [span for span in result.spans if span.reason is not None]
        self.assertEqual([(span.start, span.end, span.estimate) for span in stuck], [(20, 30, 500)])
        self.assertEqual(stuck[0].reason, resize.STUCK_REASON)
        resized = [span for span in result.spans if span.reason is None]
        # The stuck span does not raise the bar for the others: each stays at or under the aim.
        self.assertTrue(resized and all(span.estimate <= 30 for span in resized))
        self.assertEqual(result.count, 1 + 1 + 3)  # lines 1-2, line 3, then lines 4-10 in three spans

    def test_stuck_segment_boundary_below_at_and_above_the_aim(self):
        # Line 1 sits exactly at the aim, so a span must start at line 3 and the
        # segment there is judged on its own.
        for weight, alone in ((29.0, False), (30.0, False), (31.0, True)):
            with self.subTest(weight=weight):
                mutants = [priced(line(TEN, 1), line(TEN, 1) + 5, 30.0),
                           priced(line(TEN, 3), line(TEN, 3) + 5, weight)]
                result = self.propose(mutants, aim=30, current=1)
                stuck = [(span.start, span.end) for span in result.spans if span.reason == resize.STUCK_REASON]
                self.assertEqual(stuck, [(20, 30)] if alone else [])

    def test_fixed_cuts_stay_and_their_spans_are_not_resized(self):
        mutants = [priced(line(TEN, n), line(TEN, n) + 5, 10.0) for n in range(1, 11)]
        result = self.propose(mutants, aim=30, current=3, fixed=(20,))
        self.assertEqual(result.cuts[0], 20)
        self.assertTrue(result.spans[0].fixed)
        self.assertEqual(result.spans[0].reason, resize.COHORT_REASON)
        self.assertTrue(all(span.estimate <= 30 for span in result.spans[1:]))
        self.assertEqual(result.spans[0].estimate, 20)

    def test_static_work_is_not_divided_by_parallelism(self):
        mutants = [priced(0, 5, 100.0, static=True)]
        result = resize.propose(TEN, mutants, aim=1000, current_count=1, fixed=(), setup=0.0, parallelism=4)
        self.assertEqual(result.spans[0].estimate, 100)
        self.assertEqual(result.spans[0].static, 1)

    def test_too_few_candidates_for_the_count_is_refused(self):
        with self.assertRaisesRegex(resize.Refusal, "too few line starts"):
            self.propose([], aim=10, current=20)


class PricingTests(unittest.TestCase):
    MEASURED = {
        "t-p1": {"main_mutants": 2, "main_work_seconds": 20.0, "isolated_seconds": 0, "setup_seconds": 5.0, "parallelism": 2},
        "t-p2": {"main_mutants": 2, "main_work_seconds": 60.0, "isolated_seconds": 90.0, "setup_seconds": 7.0, "parallelism": 2},
        "t-crossing": {"main_mutants": 0, "main_work_seconds": 0, "isolated_seconds": 0, "setup_seconds": 6.0, "parallelism": 2},
    }

    def test_rates_are_main_work_per_main_mutant(self):
        rates = resize.shard_rates(self.MEASURED, "t")
        self.assertEqual(rates.main, {1: 10.0, 2: 30.0})
        self.assertEqual(rates.slowest, 30.0)
        self.assertEqual(rates.setup, 7.0)
        self.assertEqual(rates.parallelism, 2)

    def test_cohort_shards_of_one_owner_are_combined(self):
        measured = {
            "t-p1-a": {"main_mutants": 1, "main_work_seconds": 10.0, "isolated_seconds": 0, "setup_seconds": 1.0, "parallelism": 2},
            "t-p1-b": {"main_mutants": 3, "main_work_seconds": 50.0, "isolated_seconds": 0, "setup_seconds": 1.0, "parallelism": 2},
        }
        self.assertEqual(resize.shard_rates(measured, "t").main, {1: 15.0})

    def test_a_target_with_one_measured_shard_uses_its_rate_everywhere(self):
        rates = resize.shard_rates({"t-p1": self.MEASURED["t-p1"]}, "t")
        self.assertEqual((rates.main, rates.slowest), ({1: 10.0}, 10.0))
        prices = resize.price([self.row(1), self.row(2)], new_text="aaaa\nNEW!\n", old_text="aaaa\n", old_cuts=(),
                              rates=rates)
        self.assertEqual([(p.seconds, p.new_code) for p in prices], [(10.0, False), (10.0, True)])

    def test_shards_with_no_main_mutant_are_refused(self):
        measured = {"t-p1": {**self.MEASURED["t-p1"], "main_mutants": 0, "main_work_seconds": 0}}
        with self.assertRaisesRegex(resize.Refusal, "no measured shard tested a main mutant"):
            resize.shard_rates(measured, "t")

    def test_an_unsplit_target_shard_named_by_its_key_is_span_one(self):
        measured = {"t": self.MEASURED["t-p2"], "t-crossing": self.MEASURED["t-crossing"],
                    "tx-p1": self.MEASURED["t-p1"]}
        rates = resize.shard_rates(measured, "t")
        self.assertEqual(rates.main, {1: 30.0})
        self.assertEqual(rates.isolated, {1: 90.0})

    def test_unsplit_targets_in_the_repository_get_rates(self):
        repository = Path(resize.__file__).resolve().parents[3]
        qualification = json.loads((repository / resize.QUALIFICATION).read_text(encoding="utf-8"))
        shards = qualification["targets"]["VerifyRun/Consumer/ConsumerRepeatExtension.cs"]["shards"]
        rates = resize.shard_rates(shards, "consumer-repeat-extension")
        receipt = shards["consumer-repeat-extension"]
        self.assertEqual(rates.main, {1: receipt["main_work_seconds"] / receipt["main_mutants"]})

    def test_a_slower_crossing_shard_sets_the_slowest_rate_but_no_span_rate(self):
        measured = {**self.MEASURED, "t-crossing": {**self.MEASURED["t-crossing"], "main_mutants": 2,
                                                     "main_work_seconds": 100.0}}
        rates = resize.shard_rates(measured, "t")
        self.assertEqual(rates.main, {1: 10.0, 2: 30.0})
        self.assertEqual(rates.slowest, 50.0)

    def test_mixed_parallelism_is_refused(self):
        measured = dict(self.MEASURED)
        measured["t-p3"] = {**measured["t-p1"], "parallelism": 1}
        with self.assertRaisesRegex(resize.Refusal, "parallelism"):
            resize.shard_rates(measured, "t")

    def test_mutants_on_kept_lines_take_their_old_shard_rate_and_new_lines_the_slowest(self):
        old = "aaaa\nbbbb\ncccc\n"
        new = "aaaa\nNEW!\nbbbb\ncccc\n"
        rows = [self.row(1), self.row(2), self.row(3), self.row(4)]
        rates = resize.shard_rates(self.MEASURED, "t")
        prices = resize.price(rows, new_text=new, old_text=old, old_cuts=(10,), rates=rates)
        # Old line 1 and 2 ("aaaa", "bbbb") are in t-p1 (offsets 0 and 5 < 10); "cccc" (offset 10) in t-p2.
        self.assertEqual([p.seconds for p in prices], [10.0, 30.0, 10.0, 30.0])
        self.assertEqual([p.new_code for p in prices], [False, True, False, False])

    def test_static_mutants_take_the_slowest_static_rate(self):
        old = "class C\n{\n    static readonly int A = 1;\n    void M() { }\n}\n"
        rows = [self.row(3, column=29), self.row(4, column=14)]
        rates = resize.shard_rates(self.MEASURED, "t")
        prices = resize.price(rows, new_text=old, old_text=old, old_cuts=(10,), rates=rates)
        # One static mutant maps into t-p2, whose 90 isolated seconds give 90 seconds per static mutant.
        self.assertEqual([(p.static, p.seconds) for p in prices], [(True, 90.0), (False, 30.0)])

    def test_static_mutants_with_no_measured_static_rate_are_refused(self):
        old = "class C\n{\n    static readonly int A = 1;\n}\n"
        measured = {"t-p1": self.MEASURED["t-p1"], "t-p2": self.MEASURED["t-p1"]}
        with self.assertRaisesRegex(resize.Refusal, "static"):
            resize.price([self.row(3, column=29)], new_text=old, old_text=old, old_cuts=(10,),
                         rates=resize.shard_rates(measured, "t"))

    def test_changed_static_declarations_are_counted(self):
        old = "class C\n{\n    static readonly int A = 1;\n    static readonly int B =\n        2;\n}\n"
        cases = ((old, 0),
                 (old.replace("A = 1", "A = 9"), 1),
                 (old.replace("    static readonly int A = 1;\n", ""), 1),
                 (old.replace("        2;", "        3;"), 1),
                 ("class C\n{\n}\n", 2))
        for new, changed in cases:
            with self.subTest(new=new):
                self.assertEqual(resize.changed_static_declarations(old, new), changed)

    def test_untested_mutants_are_not_priced(self):
        rows = [self.row(1, status="CompileError"), self.row(1, status="Killed")]
        prices = resize.price(rows, new_text="aaaa\n", old_text="aaaa\n", old_cuts=(),
                              rates=resize.shard_rates(self.MEASURED, "t"))
        self.assertEqual(len(prices), 1)

    @staticmethod
    def row(line_number, column=1, status="Killed"):
        return {"id": str(line_number * 100 + column), "status": status, "mutatorName": "m", "replacement": "r",
                "location": {"start": {"line": line_number, "column": column},
                             "end": {"line": line_number, "column": column + 2}}}


class FixedCutTests(unittest.TestCase):
    def test_cuts_of_the_first_cohort_owner_spans_are_fixed(self):
        cohorts = {"t-p1-a": ("t-p1", ()), "t-p1-b": ("t-p1", ()), "t-p2-a": ("t-p2", ()), "u-p3-a": ("u-p3", ())}
        with mock.patch.object(resize.workflow, "COHORTS", cohorts):
            self.assertEqual(resize.fixed_cuts("t", (10, 20, 30)), (10, 20))
            self.assertEqual(resize.fixed_cuts("v", (10, 20, 30)), ())

    def test_cohort_owners_that_are_not_the_first_spans_are_refused(self):
        with mock.patch.object(resize.workflow, "COHORTS", {"t-p2-a": ("t-p2", ())}):
            with self.assertRaisesRegex(resize.Refusal, "not the first spans"):
                resize.fixed_cuts("t", (10, 20, 30))


class RepositoryReadTests(unittest.TestCase):
    def test_a_runner_without_literal_tables_is_refused(self):
        with self.assertRaisesRegex(resize.Refusal, "no literal TARGETS"):
            resize.runner_tables(b"TARGETS = {}\n")
        for source, message in ((b"TARGETS = {}\nPRIMARY_CUTS = make()\n", "PRIMARY_CUTS is not a literal"),
                                (b"TARGETS = {[1]: 2}\nPRIMARY_CUTS = {}\n", "TARGETS is not a literal"),
                                (b"TARGETS = []\nPRIMARY_CUTS = {}\n", "TARGETS is not a dict literal"),
                                (b"TARGETS = {\n", "not parseable"),
                                (b"TARGETS = " + b"-" * 20000 + b"1\nPRIMARY_CUTS = {}\n", "not parseable"),
                                (b"\xff\xfe", "not parseable")):
            with self.subTest(source=source), self.assertRaisesRegex(resize.Refusal, message):
                resize.runner_tables(source)
        self.assertEqual(resize.runner_tables(b"TARGETS = {'a': ('b', 1)}\nPRIMARY_CUTS = {}\n"),
                         ({"a": ("b", 1)}, {}))

    def test_a_commit_that_is_not_40_lowercase_hex_is_refused(self):
        for commit in ("A" * 40, "a" * 39, "a" * 41):
            with self.subTest(commit=commit), self.assertRaisesRegex(resize.Refusal, "40 lowercase hex"):
                resize.git_show(Path("."), commit, "x")


class FreeRowTests(unittest.TestCase):
    def test_free_rows_are_the_limit_less_the_matrix_rows_of_each_workflow(self):
        import c5_runtime as runtime
        repository = Path(resize.__file__).resolve().parents[3]
        rows = resize.free_rows(repository)
        limits = {**runtime.CAMPAIGN_LIMITS, runtime.COMPANION2_WORKFLOW: runtime.COMPANION2_LIMIT}
        self.assertEqual(set(rows), set(resize.WORKFLOWS))
        for path, free in rows.items():
            matrix = runtime.workflow_matrix((repository / path).read_bytes())
            self.assertEqual(free, limits[path] - len(matrix))

    def test_free_rows_are_unknown_without_the_workflows(self):
        with tempfile.TemporaryDirectory() as directory:
            self.assertIsNone(resize.free_rows(Path(directory)))


RUNNER_TEMPLATE = "TARGETS = {targets!r}\nPRIMARY_CUTS = {cuts!r}\n"
TARGET = "Sample/Grow.cs"


def git(repository: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repository), *args], check=True,
                          capture_output=True, text=True).stdout.strip()


class CommandLineTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.repository = Path(self.directory.name)
        git(self.repository, "init", "-q")
        git(self.repository, "config", "user.email", "test@example.invalid")
        git(self.repository, "config", "user.name", "test")
        self.old = "".join(f"    int F{n}() => {n};\n" for n in range(1, 9))
        self.write_tree(self.old, cuts=(4 * 19,), count=2)
        git(self.repository, "add", "-A")
        git(self.repository, "commit", "-q", "-m", "measured")
        self.commit = git(self.repository, "rev-parse", "HEAD")
        self.new = self.old + "".join(f"    int G{n}() => {n};\n" for n in range(1, 9))
        (self.repository / resize.TARGET_ROOT / TARGET).write_text(self.new, encoding="utf-8")
        self.write_qualification()
        self.report = self.repository / "report.json"
        self.write_report()

    def tearDown(self):
        self.directory.cleanup()

    def write_tree(self, text, *, cuts, count, target=TARGET):
        source = self.repository / resize.TARGET_ROOT / target
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_text(text, encoding="utf-8")
        runner = self.repository / resize.RUNNER
        runner.parent.mkdir(parents=True, exist_ok=True)
        runner.write_text(RUNNER_TEMPLATE.format(targets={"grow": (target, count)}, cuts={"grow": cuts}),
                          encoding="utf-8")

    def write_qualification(self, target=TARGET):
        shards = {}
        timing = {}
        for name in ("grow-p1", "grow-p2", "grow-crossing"):
            mutants = 0 if name == "grow-crossing" else 4
            shards[name] = {"main_mutants": mutants, "main_work_seconds": 40.0 * mutants,
                            "isolated_seconds": 0, "setup_seconds": 100.0, "parallelism": 2}
            timing[name] = {"kind": "measured", "source_commit": self.commit}
        path = self.repository / resize.QUALIFICATION
        path.write_text(json.dumps({"targets": {target: {"shards": shards}}, "timing_evidence": timing}),
                        encoding="utf-8")

    def write_report(self, text=None, target=TARGET):
        text = self.new if text is None else text
        mutants = [{"id": str(n), "status": "Killed", "mutatorName": "m", "replacement": "r",
                    "location": {"start": {"line": n, "column": 17}, "end": {"line": n, "column": 18}}}
                   for n in range(1, 17)]
        report = {"schemaVersion": "2", "projectRoot": "/src",
                  "files": {f"/src/{target}": {"language": "cs", "source": text, "mutants": mutants}}}
        self.report.write_text(json.dumps(report), encoding="utf-8")

    def run_main(self, *extra):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            code = resize.main(["propose", "--repository", str(self.repository), "--target", "grow",
                                "--report", str(self.report), "--date", "2026-12-13", *extra])
        return code, output.getvalue()

    def test_proposes_cuts_with_labelled_estimates(self):
        code, output = self.run_main("--aim-seconds", "300")
        self.assertEqual(code, 0)
        self.assertTrue(output.startswith(workflow.LOCAL_PURPOSE))
        self.assertIn("Estimate (seconds)", output)
        self.assertIn("estimate, 2026-12-13", output)
        proposal = json.loads(output[output.index("```json") + len("```json"):output.rindex("```")])
        self.assertEqual(proposal["target"], "grow")
        self.assertEqual(proposal["source_commit"], self.commit)
        # 16 mutants at 40 seconds over 2 workers, plus 100 seconds setup: each span holds at most 10 mutants.
        self.assertEqual(proposal["count"], 2)
        self.assertTrue(all(span["estimate_seconds"] <= 300 for span in proposal["spans"]))
        self.assertEqual(proposal["new_code_mutants"], 8)
        crossing = proposal["not_resized"][-1]
        self.assertEqual(crossing["shard"], "grow-crossing")
        self.assertEqual(crossing["under_2150_by_seconds"], 2150 - crossing["estimate_seconds"])
        self.assertEqual(crossing["under_2650_by_seconds"], 2650 - crossing["estimate_seconds"])
        self.assertIn("Under 2,150 by (seconds)", output)
        self.assertIsNone(proposal["free_rows"])
        self.assertIn("free rows were not checked", output)

    @staticmethod
    def payload(output):
        return json.loads(output[output.index("```json") + len("```json"):output.rindex("```")])

    def test_free_rows_boundary_below_at_and_above_the_added_rows(self):
        # Aim 200: 100 seconds setup plus 20 seconds per mutant fits five mutants, so 16 mutants need 4 spans.
        code, output = self.run_main("--aim-seconds", "200")
        self.assertEqual(code, 0)
        added = self.payload(output)["count"] - 2
        self.assertEqual(added, 2)
        for free, expected in ((added - 1, 3), (added, 0), (added + 1, 0)):
            with self.subTest(free=free), mock.patch.object(resize, "free_rows", return_value={"w": free}):
                code, output = self.run_main("--aim-seconds", "200")
                self.assertEqual(code, expected)
                self.assertEqual("Refused:" in output, expected == 3)
                self.assertIn("Under 2,650 by (seconds)", output)  # the table is still listed when refused

    def test_a_refusal_with_figures_prints_their_basis_and_date(self):
        self.write_tree(self.new, cuts=(4 * 19,), count=40)
        code, output = self.run_main()
        self.assertEqual(code, 3)
        self.assertIn("too few line starts", output)
        self.assertIn(f"Basis: estimate, 2026-12-13: receipts of 3 shards measured at {self.commit}", output)

    def edit_qualification(self, change):
        path = self.repository / resize.QUALIFICATION
        data = json.loads(path.read_text(encoding="utf-8"))
        change(data)
        path.write_text(json.dumps(data), encoding="utf-8")

    def test_a_shard_with_no_timing_evidence_is_refused(self):
        self.edit_qualification(lambda data: data["timing_evidence"].pop("grow-p2"))
        code, output = self.run_main()
        self.assertEqual(code, 3)
        self.assertIn("no timing_evidence entry for ['grow-p2']", output)

    def test_a_shard_not_measured_is_refused_even_at_one_commit(self):
        self.edit_qualification(lambda data: data["timing_evidence"]["grow-p2"].update(kind="estimated"))
        code, output = self.run_main()
        self.assertEqual(code, 3)
        self.assertIn("shards ['grow-p2'] have timing_evidence that is not of kind measured", output)

    def test_a_measured_commit_git_cannot_show_is_refused(self):
        def change(data):
            for item in data["timing_evidence"].values():
                item["source_commit"] = "0" * 40
        self.edit_qualification(change)
        code, output = self.run_main()
        self.assertEqual(code, 3)
        self.assertIn("cannot read", output)

    def test_a_receipt_missing_a_field_is_refused_with_its_basis(self):
        self.edit_qualification(lambda data: data["targets"][TARGET]["shards"]["grow-p1"].pop("setup_seconds"))
        code, output = self.run_main()
        self.assertEqual(code, 3)
        self.assertIn("has no field 'setup_seconds'", output)
        self.assertIn("Basis: estimate, 2026-12-13", output)

    def test_a_report_that_is_not_json_is_refused(self):
        for content in (b"not json", b"\xff\xfe"):
            with self.subTest(content=content):
                self.report.write_bytes(content)
                code, output = self.run_main()
                self.assertEqual(code, 3)
                self.assertIn("not UTF-8 JSON", output)

    def add_cohort_receipt(self, estimated):
        def change(data):
            data["targets"][TARGET]["shards"]["grow-p1-a"] = {
                **data["targets"][TARGET]["shards"]["grow-p1"], "estimated_seconds": estimated}
            data["timing_evidence"]["grow-p1-a"] = {"kind": "measured", "source_commit": self.commit}
        self.edit_qualification(change)

    def test_cohort_shards_without_a_receipt_estimate_are_refused(self):
        # No receipt at all, a receipt with no integer estimate, and a bool, which is not a count of seconds.
        for estimated in ("no receipt", None, True):
            with self.subTest(estimated=estimated):
                self.write_qualification()
                if estimated != "no receipt":
                    self.add_cohort_receipt(estimated)
                with mock.patch.object(resize.workflow, "COHORTS", {"grow-p1-a": ("grow-p1", ())}):
                    code, output = self.run_main("--aim-seconds", "300")
                self.assertEqual(code, 3)
                self.assertIn("cohort shard grow-p1-a has no receipt estimate", output)
                self.assertIn("Basis: estimate, 2026-12-13", output)

    def test_cohort_spans_are_fixed_and_listed_not_resized(self):
        self.add_cohort_receipt(500)
        with mock.patch.object(resize.workflow, "COHORTS", {"grow-p1-a": ("grow-p1", ())}):
            code, output = self.run_main("--aim-seconds", "300")
        self.assertEqual(code, 0)
        proposal = self.payload(output)
        self.assertEqual(proposal["cuts"][0], 4 * 19)
        self.assertEqual(proposal["spans"][0]["fixed"], True)
        # Each cohort shard is listed with its own receipt estimate, not the span's.
        self.assertEqual(proposal["not_resized"][0], {
            "shard": "grow-p1-a", "reason": resize.COHORT_SHARD_REASON, "estimate_seconds": 500,
            "under_2150_by_seconds": 1650, "under_2650_by_seconds": 2150})
        self.assertNotIn("grow-p1", [item["shard"] for item in proposal["not_resized"]])

    def test_moved_cuts_before_the_cohort_spans_are_refused(self):
        # Same text as measured before offset 95, but the cohort cut moved from 76 to 95.
        self.write_tree(self.new, cuts=(5 * 19,), count=2)
        with mock.patch.object(resize.workflow, "COHORTS", {"grow-p1-a": ("grow-p1", ())}):
            code, output = self.run_main()
        self.assertEqual(code, 3)
        self.assertIn("before the cohort-owner spans changed", output)

    def test_a_change_before_the_cohort_spans_is_refused(self):
        changed = self.new.replace("F1() => 1", "F1() => 9")
        (self.repository / resize.TARGET_ROOT / TARGET).write_text(changed, encoding="utf-8")
        self.write_report(changed)
        with mock.patch.object(resize.workflow, "COHORTS", {"grow-p1-a": ("grow-p1", ())}):
            code, output = self.run_main()
        self.assertEqual(code, 3)
        self.assertIn("before the cohort-owner spans changed", output)

    def test_a_target_whose_runner_path_changed_is_refused(self):
        moved = "Sample/Moved.cs"
        self.write_tree(self.new, cuts=(4 * 19,), count=2, target=moved)
        self.write_qualification(target=moved)
        self.write_report(target=moved)
        code, output = self.run_main()
        self.assertEqual(code, 3)
        self.assertIn("another path", output)

    def test_a_target_with_no_measured_shards_is_refused_not_called_unknown(self):
        path = self.repository / resize.QUALIFICATION
        path.write_text(json.dumps({"targets": {}, "timing_evidence": {}}), encoding="utf-8")
        code, output = self.run_main()
        self.assertEqual(code, 3)
        self.assertIn("no measured shards", output)

    def test_a_mutant_location_outside_the_target_is_refused_with_its_basis(self):
        report = json.loads(self.report.read_text(encoding="utf-8"))
        report["files"][f"/src/{TARGET}"]["mutants"][0]["location"]["end"]["line"] = 10000
        self.report.write_text(json.dumps(report), encoding="utf-8")
        code, output = self.run_main()
        self.assertEqual(code, 3)
        self.assertIn("malformed", output)
        self.assertIn("Basis: estimate, 2026-12-13", output)

    def test_a_static_declaration_changed_since_the_measured_commit_is_noted(self):
        code, output = self.run_main("--aim-seconds", "300")
        self.assertEqual(code, 0)
        self.assertNotIn("static-field declarations changed", output)
        with mock.patch.object(resize, "changed_static_declarations", return_value=2):
            code, output = self.run_main("--aim-seconds", "300")
        self.assertEqual(code, 0)
        self.assertIn(f"2 static-field declarations changed since {self.commit}", output)

    def test_a_missing_report_is_a_usage_error(self):
        self.report.unlink()
        code, output = self.run_main()
        self.assertEqual(code, 2)
        self.assertIn("cannot read report", output)

    def test_a_report_of_other_text_is_refused(self):
        self.write_report(self.old)
        code, output = self.run_main()
        self.assertEqual(code, 3)
        self.assertIn("report source", output)

    def test_a_target_measured_at_two_commits_is_refused(self):
        path = self.repository / resize.QUALIFICATION
        data = json.loads(path.read_text(encoding="utf-8"))
        data["timing_evidence"]["grow-p2"]["source_commit"] = "0" * 40
        path.write_text(json.dumps(data), encoding="utf-8")
        code, output = self.run_main()
        self.assertEqual(code, 3)
        self.assertIn("measured at 2 source commits", output)

    def make_unsplit(self):
        """Re-measure the target as never split: one shard named by its key, no cuts, no crossing shard."""
        self.write_tree(self.old, cuts=(), count=1)
        git(self.repository, "add", "-A")
        git(self.repository, "commit", "-q", "-m", "unsplit")
        self.commit = git(self.repository, "rev-parse", "HEAD")
        (self.repository / resize.TARGET_ROOT / TARGET).write_text(self.new, encoding="utf-8")
        path = self.repository / resize.QUALIFICATION
        path.write_text(json.dumps({
            "targets": {TARGET: {"shards": {"grow": {"main_mutants": 8, "main_work_seconds": 320.0,
                                                     "isolated_seconds": 0, "setup_seconds": 100.0,
                                                     "parallelism": 2}}}},
            "timing_evidence": {"grow": {"kind": "measured", "source_commit": self.commit}}}), encoding="utf-8")

    def test_an_unsplit_target_that_still_fits_keeps_its_bare_name_and_no_crossing(self):
        self.make_unsplit()
        code, output = self.run_main("--aim-seconds", "1000")
        self.assertEqual(code, 0)
        proposal = self.payload(output)
        self.assertEqual(proposal["count"], 1)
        self.assertEqual([span["shard"] for span in proposal["spans"]], ["grow"])
        self.assertIsNone(proposal["crossing"])
        self.assertEqual(proposal["added_rows"], 0)
        self.assertNotIn("grow-crossing", output)

    def test_first_splitting_a_target_counts_the_new_crossing_row(self):
        self.make_unsplit()
        code, output = self.run_main("--aim-seconds", "300")
        self.assertEqual(code, 0)
        proposal = self.payload(output)
        self.assertEqual(proposal["count"], 2)
        self.assertEqual([span["shard"] for span in proposal["spans"]], ["grow-p1", "grow-p2"])
        self.assertEqual(proposal["crossing"]["shard"], "grow-crossing")
        # One row (grow) becomes three (grow-p1, grow-p2, grow-crossing).
        self.assertEqual(proposal["added_rows"], 2)
        for free, expected in ((1, 3), (2, 0)):
            with self.subTest(free=free), mock.patch.object(resize, "free_rows", return_value={"w": free}):
                self.assertEqual(self.run_main("--aim-seconds", "300")[0], expected)

    def test_a_target_text_that_is_not_utf8_is_refused(self):
        (self.repository / resize.TARGET_ROOT / TARGET).write_bytes(b"    int F() => 1;\n\xff\n")
        code, output = self.run_main()
        self.assertEqual(code, 3)
        self.assertIn("is not readable: UnicodeDecodeError", output)

    def test_an_unknown_target_is_a_usage_error(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()):
            code = resize.main(["propose", "--repository", str(self.repository), "--target", "nope",
                                "--report", str(self.report)])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
