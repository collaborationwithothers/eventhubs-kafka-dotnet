"""Propose new span cuts for one mutation target from its measured shard times.

When a campaign grows a target file, some of its shards run longer. This script
prices every tested mutant of a local Stryker report of the grown text from the
committed receipts of the last sizing run, and proposes cuts that bring every
span shard's estimate under an aim. It is diagnostic only: its figures are
estimates, never acceptance evidence, and the checker does not read them.

Inputs, all from the repository or the local disk, never downloaded:
- `c5-runtime-qualification.json`: per measured shard, its main mutants, main
  work seconds, setup seconds, isolated seconds and parallelism, and the
  commit it measured.
- The target text and the runner's cut tables at that commit, read with
  `git show` and parsed as literals, never executed.
- The target text in the working tree and a Stryker report of that text.
"""

from __future__ import annotations

import argparse
import ast
import bisect
import datetime
import difflib
import hashlib
import json
import math
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import c5_workflow as workflow

# Decision 7516040698 point 1 (issue 810): cut every shard to an estimate of at
# most 1,400 seconds, so that a 50 percent slowdown stays under 2,150 seconds.
AIM_SECONDS = 1400
# Point 2 of the same decision judges each sizing receipt against 2,150 seconds.
# It is a fixed line from that decision, not 1.5 times the aim.
SLOWDOWN_SECONDS = 2150
# The hosted ceiling no consumer shard estimate or receipt may pass
# (`consumer_timing_within_limits` in c5_runtime.py).
CEILING_SECONDS = 2650
RUNNER = "tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py"
QUALIFICATION = "tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json"
TARGET_ROOT = "src/Parchwell.Verifier"
WORKFLOWS = (".github/workflows/verifier-c5-mutation.yml",
             ".github/workflows/verifier-c5-mutation-companion.yml",
             ".github/workflows/verifier-c5-mutation-companion2.yml")
COMMIT = re.compile(r"[0-9a-f]{40}")


class Refusal(Exception):
    """The script cannot propose cuts for this target; the message says why.

    `basis` labels any figure in the message as an estimate with its basis and
    date, once the inputs that give it are known.
    """

    def __init__(self, message: str, basis: str | None = None):
        super().__init__(message)
        self.basis = basis


class UsageError(Exception):
    """The command named a target or report that does not exist."""


@dataclass(frozen=True)
class Priced:
    """One tested mutant: its UTF-16 node span and the seconds it is expected to cost.

    `seconds` is worker seconds for a main mutant (divided by parallelism in an
    estimate) and wall seconds for a static-field mutant, which runs on its own.
    """
    start: int
    end: int
    seconds: float
    static: bool
    new_code: bool


@dataclass(frozen=True)
class Span:
    start: int
    end: int
    tested: int
    static: int
    new_code: int
    estimate: int
    fixed: bool
    # Why the script did not resize this span, or None for a proposed span.
    reason: str | None = None


@dataclass(frozen=True)
class Proposal:
    count: int
    cuts: tuple[int, ...]
    spans: tuple[Span, ...]
    crossing: Span


@dataclass(frozen=True)
class Rates:
    main: dict[int, float]
    slowest: float
    isolated: dict[int, float]
    setup: float
    parallelism: int


def estimate(mutants: list[Priced], *, setup: float, parallelism: int) -> int:
    """Setup, plus main work spread over the workers, plus static work run one at a time, rounded up.

    This is the form `estimate_work` in c5_runtime.py uses for a shard estimate.
    """
    main = sum(m.seconds for m in mutants if not m.static)
    isolated = sum(m.seconds for m in mutants if m.static)
    return math.ceil(setup + main / parallelism + isolated)


def candidates(text: str, *, lower: int) -> list[int]:
    """Line starts after `lower` and before the end, outside every static-field region.

    The runner isolates static-field mutants per declaration, so each
    declaration must lie wholly inside one span; `primary_spans` in the runner
    rejects a cut inside one.
    """
    length = workflow.utf16_length(text)
    regions = workflow.static_regions(text)
    return [start for start in workflow.line_starts(text)
            if lower < start < length and not any(low < start < high for low, high in regions)]


def shard_rates(measured: dict[str, dict], key: str) -> Rates:
    """Seconds per main mutant for each measured span index of `key`, combining cohort shards of one owner.

    The slowest rate, which new code takes, also counts the crossing shard's
    rate, because its mutants run in the same target. The crossing rate is
    not a span rate: no kept line maps to the crossing shard.
    """
    work: dict[int, list[float]] = {}
    crossing_rate = None
    isolated: dict[int, float] = {}
    # A split target names its shards `key-pN` (cohort shards `key-pN-a`); a
    # target never split has one shard named `key` itself, which is span 1.
    pattern = re.compile(re.escape(key) + r"(?:-p(\d+)(?:-[a-z])?)?")
    parallelism = {item["parallelism"] for item in measured.values()}
    if len(parallelism) != 1:
        raise Refusal(f"{key}: measured shards differ in parallelism {sorted(parallelism)}")
    for name, item in measured.items():
        if name == f"{key}-crossing":
            if item["main_mutants"]:
                crossing_rate = item["main_work_seconds"] / item["main_mutants"]
            continue
        match = pattern.fullmatch(name)
        if match is None:
            continue
        index = int(match.group(1) or 1)
        totals = work.setdefault(index, [0.0, 0.0])
        totals[0] += item["main_work_seconds"]
        totals[1] += item["main_mutants"]
        isolated[index] = isolated.get(index, 0.0) + item["isolated_seconds"]
    main = {index: seconds / count for index, (seconds, count) in sorted(work.items()) if count}
    if not main:
        raise Refusal(f"{key}: no measured shard tested a main mutant")
    return Rates(main=main, slowest=max([*main.values(), *([crossing_rate] if crossing_rate is not None else [])]),
                 isolated={index: seconds for index, seconds in isolated.items() if seconds},
                 setup=max(item["setup_seconds"] for item in measured.values()),
                 parallelism=parallelism.pop())


def line_map(old_text: str, new_text: str) -> list[int | None]:
    """For each line of the new text, the index of the identical old line it came from, or None for new code."""
    old_lines, new_lines = old_text.split("\n"), new_text.split("\n")
    mapping: list[int | None] = [None] * len(new_lines)
    matcher = difflib.SequenceMatcher(None, old_lines, new_lines, autojunk=False)
    for old_start, new_start, size in matcher.get_matching_blocks():
        for offset in range(size):
            mapping[new_start + offset] = old_start + offset
    return mapping


def changed_static_declarations(old_text: str, new_text: str) -> int:
    """How many static-field declarations of the measured text are not wholly kept in the new text.

    The receipts record each shard's isolated seconds but not how many static
    mutants produced them, so the static rate divides those seconds by the
    static mutants of the new report on kept lines. When a declaration was
    edited or deleted, that count no longer matches the measured one and the
    static rate can be too high or missing.
    """
    kept = {old for old in line_map(old_text, new_text) if old is not None}
    old_starts = workflow.line_starts(old_text)
    changed = 0
    for low, high in workflow.static_regions(old_text):
        lines = range(bisect.bisect_left(old_starts, low), bisect.bisect_left(old_starts, high))
        if not all(line in kept for line in lines):
            changed += 1
    return changed


def priced_row(row: dict) -> bool:
    """A mutant that costs run time: tested in the main run, or filtered there to run isolated."""
    return row["status"] in workflow.TESTED or (row["status"], row.get("statusReason")) == workflow.FILTERED


def price(rows: list[dict], *, new_text: str, old_text: str, old_cuts: tuple[int, ...], rates: Rates) -> list[Priced]:
    """Price each tested mutant at the rate of the measured shard that held its line.

    A mutant on a line the diff does not match to the measured text is new code
    and takes the target's slowest measured rate. A static-field mutant takes
    the slowest isolated seconds per static mutant among the measured shards.
    """
    starts = workflow.line_starts(new_text)
    length = workflow.utf16_length(new_text)
    old_starts = workflow.line_starts(old_text)
    regions = workflow.static_regions(new_text)
    mapping = line_map(old_text, new_text)
    placed = []
    for row in rows:
        if not priced_row(row):
            continue
        start, end = workflow.node_span(row, starts, length)
        old_line = mapping[row["location"]["start"]["line"] - 1]
        index = None if old_line is None else bisect.bisect_right(old_cuts, old_starts[old_line]) + 1
        static = any(low <= start and end <= high for low, high in regions)
        placed.append((start, end, index, static))
    static_counts: dict[int, int] = {}
    for _, _, index, static in placed:
        if static and index is not None:
            static_counts[index] = static_counts.get(index, 0) + 1
    static_rates = [seconds / static_counts[index] for index, seconds in rates.isolated.items()
                    if static_counts.get(index)]
    if any(static for *_, static in placed) and not static_rates:
        raise Refusal("static-field mutants found but no measured shard gives isolated seconds per static mutant "
                      "(for example, an edited or deleted static declaration leaves no kept static mutant to "
                      "divide by, or the measured shards ran no static work)")
    static_rate = max(static_rates, default=0.0)
    return [Priced(start, end,
                   static_rate if static else (rates.slowest if index is None else rates.main.get(index, rates.slowest)),
                   static, index is None)
            for start, end, index, static in placed]


class Segments:
    """Estimates of the spans between candidate positions, with crossing mutants left out.

    A mutant belongs to the span that holds its whole node. One that crosses a
    chosen cut belongs to the crossing shard instead, so a span's estimate
    depends only on its two ends.
    """

    def __init__(self, positions: list[int], mutants: list[Priced], *, setup: float, parallelism: int):
        self.positions = positions
        self.setup = setup
        self.parallelism = parallelism
        count = len(positions)
        self.by_start: list[list[Priced]] = [[] for _ in range(count)]
        for mutant in mutants:
            bucket = bisect.bisect_right(positions, mutant.start) - 1
            if bucket >= 0:
                self.by_start[bucket].append(mutant)
        self.crossing_at: list[list[tuple[int, Priced]]] = [[] for _ in range(count)]
        for bucket, held in enumerate(self.by_start):
            for mutant in held:
                for index in range(bucket + 1, count):
                    if positions[index] >= mutant.end:
                        break
                    self.crossing_at[index].append((bucket, mutant))
        self.main = [0.0]
        self.static = [0.0]
        for held in self.by_start:
            self.main.append(self.main[-1] + sum(m.seconds for m in held if not m.static))
            self.static.append(self.static[-1] + sum(m.seconds for m in held if m.static))
        self._cache: dict[tuple[int, int], int] = {}

    def cost(self, first: int, last: int) -> int:
        key = (first, last)
        if key not in self._cache:
            main = self.main[last] - self.main[first]
            static = self.static[last] - self.static[first]
            for bucket, mutant in self.crossing_at[last]:
                if bucket >= first:
                    if mutant.static:
                        static -= mutant.seconds
                    else:
                        main -= mutant.seconds
            self._cache[key] = math.ceil(self.setup + main / self.parallelism + static)
        return self._cache[key]

    def members(self, first: int, last: int) -> list[Priced]:
        end = self.positions[last]
        return [m for bucket in range(first, last) for m in self.by_start[bucket] if m.end <= end]


def propose(text: str, mutants: list[Priced], *, aim: int, current_count: int, fixed: tuple[int, ...],
            setup: float, parallelism: int) -> Proposal:
    """Cuts that meet the aim with the fewest added spans, then the smallest largest estimate.

    The fixed cuts bound spans the script must not move (the cohort-owner spans).
    A segment between neighbouring candidates whose estimate is over the aim
    cannot be split; it becomes a span of its own, marked not resized, and the
    rest of the target is still cut. The count of the other spans is the larger
    of their current count and the fewest that meet the aim. At that count, a
    dynamic program over candidate positions minimises the largest estimate of
    the resized spans, then the sum of their squared estimates. Remaining ties
    keep the smaller cut, deciding from the last span backwards.
    """
    mutants = sorted(mutants, key=lambda m: (m.start, m.end, m.seconds, m.static))
    length = workflow.utf16_length(text)
    lower = fixed[-1] if fixed else 0
    positions = [lower, *candidates(text, lower=lower), length]
    segments = Segments(positions, mutants, setup=setup, parallelism=parallelism)
    last = len(positions) - 1
    # Segments no cut can bring under the aim. A span holding one of them and
    # anything else is over the aim too, so each stands alone.
    stuck = {index for index in range(last) if segments.cost(index, index + 1) > aim}

    # Fewest spans at the aim: from each start, reach as far as the aim allows.
    # The estimate grows as a span's end moves right, so this greedy is optimal.
    fewest, index = 0, 0
    while index < last:
        reach = index + 1
        while index not in stuck and reach < last and segments.cost(index, reach + 1) <= aim:
            reach += 1
        index, fewest = reach, fewest + 1

    count = max(current_count - len(fixed), fewest)
    if count > last:
        raise Refusal(f"too few line starts for {count} spans after offset {lower}")

    def reachable(start: int, limit: int) -> range:
        """Span ends from `start` whose estimate is at most `limit`; a stuck segment only reaches its own end."""
        if start in stuck:
            return range(start + 1, start + 2)
        end = start + 1
        while end <= last and segments.cost(start, end) <= limit:
            end += 1
        return range(start + 1, end)

    def solve(score, limit):
        # best[k][j]: best score of k spans that cover positions[0]..positions[j].
        infinity = (math.inf,)
        best = [[infinity] * (last + 1) for _ in range(count + 1)]
        back = [[-1] * (last + 1) for _ in range(count + 1)]
        best[0][0] = score(None, 0)
        for spans in range(1, count + 1):
            for start in range(last):
                if best[spans - 1][start] == infinity:
                    continue
                for end in reachable(start, limit):
                    if end > last - (count - spans):
                        break
                    # A stuck segment is not resized, so its estimate does not
                    # count towards the score of the resized spans.
                    cost = 0 if start in stuck else segments.cost(start, end)
                    value = score(best[spans - 1][start], cost)
                    if value < best[spans][end] or (value == best[spans][end] and start < back[spans][end]):
                        best[spans][end], back[spans][end] = value, start
        if best[count][last] == infinity:
            # Not reached today: fewest <= count <= last, and splitting a span
            # never raises an estimate, so `count` spans within `limit` exist.
            # Kept so a later change to the scoring fails loudly, not silently.
            raise Refusal(f"no {count} spans after offset {lower} meet {limit} seconds")
        ends, end = [], last
        for spans in range(count, 0, -1):
            ends.append(end)
            end = back[spans][end]
        return best[count][last], list(reversed(ends))

    largest, _ = solve(lambda previous, cost: (0,) if previous is None else (max(previous[0], cost),), aim)
    _, ends = solve(lambda previous, cost: (0,) if previous is None else (previous[0] + cost * cost,), largest[0])

    spans = []
    bounds = [0, *fixed]
    inside = set()
    for start, end in zip(bounds, bounds[1:]):
        held = [m for m in mutants if start <= m.start and m.end <= end]
        inside.update(map(id, held))
        spans.append(summary(start, end, held, setup=setup, parallelism=parallelism, fixed=True,
                             reason=COHORT_REASON))
    first = 0
    for end in ends:
        held = segments.members(first, end)
        inside.update(map(id, held))
        spans.append(summary(positions[first], positions[end], held, setup=setup, parallelism=parallelism, fixed=False,
                             reason=STUCK_REASON if first in stuck else None))
        first = end
    crossing = [m for m in mutants if id(m) not in inside]
    cuts = (*fixed, *(positions[end] for end in ends[:-1]))
    return Proposal(count=len(spans), cuts=cuts, spans=tuple(spans),
                    crossing=summary(0, length, crossing, setup=setup, parallelism=parallelism, fixed=True,
                                     reason=CROSSING_REASON))


COHORT_REASON = ("cohort span: it runs as cohort shards, which only the owner changes; "
                 "the estimate is for the whole span as one job, not for any cohort shard")
COHORT_SHARD_REASON = ("cohort shard: only the owner changes it; its estimate is the one its committed "
                       "receipt records, for unchanged text")
STUCK_REASON = "no line start outside a static-field region splits it under the aim"
CROSSING_REASON = "the crossing shard holds mutants across cuts and is not resized"


def summary(start: int, end: int, held: list[Priced], *, setup: float, parallelism: int, fixed: bool,
            reason: str | None = None) -> Span:
    return Span(start, end, tested=len(held), static=sum(m.static for m in held),
                new_code=sum(m.new_code for m in held),
                estimate=estimate(held, setup=setup, parallelism=parallelism), fixed=fixed, reason=reason)


def git_show(repository: Path, commit: str, path: str) -> bytes:
    if COMMIT.fullmatch(commit) is None:
        raise Refusal(f"source commit {commit!r} is not 40 lowercase hex")
    result = subprocess.run(["git", "-C", str(repository), "show", f"{commit}:{path}"],
                            capture_output=True, check=False)
    if result.returncode != 0:
        raise Refusal(f"cannot read {path} at {commit}: {result.stderr.decode(errors='replace').strip()}")
    return result.stdout


def decoded_target(data: bytes, where: str) -> str:
    try:
        return workflow.target_text(data)
    except ValueError as error:  # UnicodeDecodeError is a ValueError
        raise Refusal(f"target text {where} is not readable: {type(error).__name__}") from None


def runner_tables(data: bytes) -> tuple[dict, dict]:
    """TARGETS and PRIMARY_CUTS of a runner, parsed as literals; the runner is never executed."""
    # SyntaxError covers bad syntax and null bytes; MemoryError and
    # RecursionError cover source nested too deeply for the parser.
    try:
        module = ast.parse(data.decode("utf-8"))
    except (UnicodeDecodeError, SyntaxError, MemoryError, RecursionError) as error:
        raise Refusal(f"runner is not parseable Python: {type(error).__name__}") from None
    tables = {}
    for node in module.body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id in ("TARGETS", "PRIMARY_CUTS")):
            try:
                value = ast.literal_eval(node.value)
            # ValueError: not a literal; TypeError: an unhashable dict key.
            # Nesting too deep for literal_eval is stopped by ast.parse first.
            except (ValueError, TypeError):
                raise Refusal(f"runner's {node.targets[0].id} is not a literal") from None
            if not isinstance(value, dict):
                raise Refusal(f"runner's {node.targets[0].id} is not a dict literal")
            tables[node.targets[0].id] = value
    if set(tables) != {"TARGETS", "PRIMARY_CUTS"}:
        raise Refusal("runner has no literal TARGETS and PRIMARY_CUTS")
    return tables["TARGETS"], tables["PRIMARY_CUTS"]


def fixed_cuts(key: str, cuts: tuple[int, ...]) -> tuple[int, ...]:
    """The cuts that bound this target's cohort-owner spans, which only the owner may move."""
    owners = {owner for owner, _ in workflow.COHORTS.values() if owner.startswith(f"{key}-p")}
    indices = sorted(int(owner.rsplit("-p", 1)[1]) for owner in owners)
    if indices != list(range(1, len(indices) + 1)):
        raise Refusal(f"{key}: cohort owners {indices} are not the first spans")
    return tuple(cuts[:len(indices)])


def free_rows(repository: Path) -> dict[str, int] | None:
    """Free matrix rows per mutation workflow, or None when the workflows are not in this tree."""
    import c5_runtime as runtime
    limits = {**runtime.CAMPAIGN_LIMITS, runtime.COMPANION2_WORKFLOW: runtime.COMPANION2_LIMIT}
    rows = {}
    for path in WORKFLOWS:
        file = repository / path
        if not file.exists():
            return None
        rows[path] = limits[path] - len(runtime.workflow_matrix(file.read_bytes()))
    return rows


def run(repository: Path, key: str, report_path: Path, aim: int, today: str) -> tuple[dict, list[str]]:
    """The proposal for `key` and its notes; `result["refused"]` is set when the layout would not fit the workflows."""
    targets, current_cuts = runner_tables((repository / RUNNER).read_bytes())
    if key not in targets:
        raise UsageError(f"unknown target {key!r}: not a key in TARGETS")
    path, current_count = targets[key]
    text = decoded_target((repository / TARGET_ROOT / path).read_bytes(), f"{path} in the working tree")
    try:
        report_bytes = report_path.read_bytes()
    except OSError as error:
        raise UsageError(f"cannot read report {report_path}: {error.strerror}") from None
    try:
        report = json.loads(report_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise Refusal(f"report is not UTF-8 JSON: {error}") from None
    try:
        rows = workflow.report_records(report, path, source_sha256=hashlib.sha256(text.encode()).hexdigest())
    except ValueError as error:
        raise Refusal(f"report source does not match the working-tree target, or the report is malformed: {error}")

    qualification = json.loads((repository / QUALIFICATION).read_text(encoding="utf-8"))
    measured = qualification.get("targets", {}).get(path, {}).get("shards")
    if not measured:
        raise Refusal(f"{key}: {path} has no measured shards in c5-runtime-qualification.json")
    missing = sorted(shard for shard in measured if shard not in qualification.get("timing_evidence", {}))
    if missing:
        raise Refusal(f"{key}: no timing_evidence entry for {missing}")
    evidence = {shard: qualification["timing_evidence"][shard] for shard in measured}
    unmeasured = sorted(shard for shard, item in evidence.items() if item.get("kind") != "measured")
    if unmeasured:
        raise Refusal(f"{key}: shards {unmeasured} have timing_evidence that is not of kind measured; "
                      "every shard must be measured at one source commit")
    commits = {item.get("source_commit") for item in evidence.values()}
    if len(commits) != 1:
        raise Refusal(f"{key}: the shards were measured at {len(commits)} source commits "
                      f"{sorted(map(str, commits))}; old lines map from one commit only")
    commit = commits.pop()
    old_targets, old_cuts_table = runner_tables(git_show(repository, commit, RUNNER))
    if old_targets.get(key, (None,))[0] != path:
        raise Refusal(f"{key}: the runner at {commit} has another path for this target")
    old_text = decoded_target(git_show(repository, commit, f"{TARGET_ROOT}/{path}"), f"{path} at {commit}")
    old_cuts = tuple(old_cuts_table.get(key, ()))

    fixed = fixed_cuts(key, tuple(current_cuts.get(key, ())))
    if fixed and (fixed != old_cuts[:len(fixed)]
                  or text.encode("utf-16-le")[:2 * fixed[-1]] != old_text.encode("utf-16-le")[:2 * fixed[-1]]):
        raise Refusal(f"{key}: text or cuts before the cohort-owner spans changed; the owner decides that re-cut")

    basis = (f"estimate, {today}: receipts of {len(measured)} shards measured at {commit} "
             f"(c5-runtime-qualification.json), local report sha256 {hashlib.sha256(report_bytes).hexdigest()}")
    try:
        rates = shard_rates(measured, key)
        priced = price(rows, new_text=text, old_text=old_text, old_cuts=old_cuts, rates=rates)
        proposal = propose(text, priced, aim=aim, current_count=current_count, fixed=fixed,
                           setup=rates.setup, parallelism=rates.parallelism)
        static_changed = changed_static_declarations(old_text, text)
    except Refusal as refusal:
        raise Refusal(str(refusal), basis=basis) from None
    except KeyError as error:
        raise Refusal(f"{key}: a measured shard record has no field {error}", basis=basis) from None
    except ValueError as error:
        # The runner's text helpers raise ValueError for a mutant location
        # outside the target or an unterminated static declaration.
        raise Refusal(f"{key}: the report or target text is malformed: {error}", basis=basis) from None

    # `build_parts` in the runner names a one-span target by its key and gives
    # it no crossing row; a split target has rows `key-p1` to `key-pN` plus
    # `key-crossing`. Cohort rows of fixed spans are unchanged either way.
    def rows(count: int) -> int:
        return 1 if count == 1 else count + 1

    split = proposal.count > 1
    names = [f"{key}-p{index}" for index in range(1, proposal.count + 1)] if split else [key]
    added = rows(proposal.count) - rows(current_count)
    notes = []
    if static_changed:
        notes.append(f"{static_changed} static-field declarations changed since {commit}; static mutants are priced "
                     "from the kept ones only, so static estimates may be off.")
    rows_free = free_rows(repository)
    refused = None
    if rows_free is None:
        notes.append(f"Adds {added} rows; the workflow files are not in this tree, so free rows were not checked."
                     if added > 0 else "The workflow files are not in this tree, so free rows were not checked.")
    else:
        notes.append(f"Free rows per workflow: {rows_free}." + (f" The proposal adds {added} rows." if added > 0 else ""))
        if added > sum(rows_free.values()):
            refused = f"{key}: adds {added} rows but the three workflows have {sum(rows_free.values())} free"

    def row(shard: str, reason: str, estimate_seconds: int) -> dict:
        return {"shard": shard, "reason": reason, "estimate_seconds": estimate_seconds,
                "under_2150_by_seconds": SLOWDOWN_SECONDS - estimate_seconds,
                "under_2650_by_seconds": CEILING_SECONDS - estimate_seconds}

    not_resized = []
    for name, span in zip(names, proposal.spans):
        if span.reason == COHORT_REASON:
            # A cohort span runs as several cohort shards, so the span's own
            # estimate is no job's time. Each cohort shard is listed with the
            # estimate its committed receipt records; the text and cuts before
            # the cohort spans are unchanged (checked above), so it still holds.
            for shard in sorted(item for item, (owner, _) in workflow.COHORTS.items() if owner == name):
                receipt = measured.get(shard)
                estimate_seconds = None if receipt is None else receipt.get("estimated_seconds")
                if type(estimate_seconds) is not int:
                    raise Refusal(f"{key}: cohort shard {shard} has no receipt estimate", basis=basis)
                not_resized.append(row(shard, COHORT_SHARD_REASON, estimate_seconds))
        elif span.reason is not None:
            not_resized.append(row(name, span.reason, span.estimate))
    if split:
        not_resized.append(row(f"{key}-crossing", proposal.crossing.reason, proposal.crossing.estimate))
    result = {
        "target": key, "path": path, "source_commit": commit, "aim_seconds": aim, "basis": basis,
        "count": proposal.count, "current_count": current_count, "cuts": list(proposal.cuts),
        "new_code_mutants": sum(m.new_code for m in priced),
        "spans": [{"shard": name, "span": [span.start, span.end], "tested": span.tested, "static": span.static,
                   "new_code": span.new_code, "estimate_seconds": span.estimate, "fixed": span.fixed,
                   "resized": span.reason is None}
                  for name, span in zip(names, proposal.spans)],
        "crossing": {"shard": f"{key}-crossing", "tested": proposal.crossing.tested,
                     "estimate_seconds": proposal.crossing.estimate} if split else None,
        "added_rows": added,
        "not_resized": not_resized,
        "free_rows": rows_free,
        "refused": refused,
    }
    return result, notes


def render(result: dict, notes: list[str]) -> str:
    lines = [workflow.LOCAL_PURPOSE, ""]
    if result["refused"] is not None:
        lines += [f"Refused: {result['refused']}", ""]
    lines += [f"Proposed cuts for {result['target']} ({result['path']}), aim {result['aim_seconds']} seconds.",
              f"Basis: {result['basis']}.", "",
              "| Shard | Span (UTF-16) | Tested mutants | Static | New code | Estimate (seconds) |",
              "|---|---|---|---|---|---|"]
    for span in result["spans"]:
        marker = " (fixed)" if span["fixed"] else "" if span["resized"] else " (not resized)"
        lines.append(f"| {span['shard']}{marker} | {span['span'][0]}..{span['span'][1]} | {span['tested']} | "
                     f"{span['static']} | {span['new_code']} | {span['estimate_seconds']} |")
    crossing = result["crossing"]
    if crossing is not None:
        lines.append(f"| {crossing['shard']} (not resized) | crossing | {crossing['tested']} | | | "
                     f"{crossing['estimate_seconds']} |")
    lines += ["", "Not resized; the owner decides. A negative distance is over that limit.", "",
              "| Shard | Reason | Estimate (seconds) | Under 2,150 by (seconds) | Under 2,650 by (seconds) |",
              "|---|---|---|---|---|"]
    for item in result["not_resized"]:
        lines.append(f"| {item['shard']} | {item['reason']} | {item['estimate_seconds']} | "
                     f"{item['under_2150_by_seconds']} | {item['under_2650_by_seconds']} |")
    lines += ["", *notes, "", "```json", json.dumps(result, indent=2, sort_keys=True), "```", ""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=workflow.LOCAL_PURPOSE)
    commands = parser.add_subparsers(dest="command", required=True)
    propose_command = commands.add_parser("propose", help="propose cuts for one target")
    propose_command.add_argument("--target", required=True, help="key in TARGETS, for example consumer-judgement")
    propose_command.add_argument("--report", required=True, type=Path,
                                 help="local Stryker report (mutation-report.json) of the working-tree target")
    propose_command.add_argument("--aim-seconds", type=int, default=AIM_SECONDS)
    propose_command.add_argument("--repository", type=Path, default=Path(__file__).resolve().parents[3])
    propose_command.add_argument("--date", default=None, help="date for the estimate label (default: today, UTC)")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exit_:
        return int(exit_.code or 0)
    today = args.date or datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    try:
        result, notes = run(args.repository, args.target, args.report, args.aim_seconds, today)
    except UsageError as error:
        print(error, file=sys.stderr)
        return 2
    except Refusal as refusal:
        print(workflow.LOCAL_PURPOSE)
        print(f"Refused: {refusal}")
        if refusal.basis is not None:
            print(f"Basis: {refusal.basis}.")
        return 3
    print(render(result, notes), end="")
    return 0 if result["refused"] is None else 3


if __name__ == "__main__":
    sys.exit(main())
