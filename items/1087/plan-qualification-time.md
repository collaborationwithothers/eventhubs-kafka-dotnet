# Issue 1087: qualification-time contract-grade plan

This plan makes the slow check `Mutation runtime qualification` do the same tests with far fewer processes. The mutation tooling starts one `git show` process for every file it reads; it will read the same bytes in batches instead. The check also gets a stated time, 480 s, past which a pull request run fails with a clear message, long before the 15 min limit cancels it.

Revision: r1
Base commit: `9b8a23fd67b8fa46575cd032c6695da0049c8ebe` (`main`, 2026-12-29)
Plan branch: `claude/1087-plan`
Pull request name: `qualification-time` (one pull request, no split)
Planning model: `claude-opus-5-6` (CLAUDE.md "Model bindings", Plan drafting row)

The "runner" below is `scripts/run-mutation-tests.py`, which runs each test class in its own process on 4 workers. The "runtime" is `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py`, the code under test. The "step time" is the runner's own total, printed on its last line.

## Goal and authority

Authorities, in creation order:

1. The body of [issue 1087](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1087), sections `Outcome` and `Acceptance criteria`. The rest of the body is context.
2. Item approval: `ready-for-agent` applied by `haripraghash` at 2026-12-29T07:33:00Z (event 41085153758).

`python3 scripts/decision-log.py --issue 1087` prints no decision or approval comment. [Comment 8178190245](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1087#issuecomment-8178190245) is a `## Control action` without a marker line, so it is context and not authority. It asks the plan to state the overlap with `c09-run-verifier`; "Merge order" below does. No comment names a tool, so Claude Code implements.

Quoted from the issue body:

> ## Outcome
>
> The check finishes well inside its current time limit again, and adding a scenario no longer pushes it back towards that limit unnoticed. It still catches everything that it catches today.
>
> ## Acceptance criteria
>
> 1. In ten consecutive runs that execute the check in full, the longest takes less than 10 min from job start to job end. The 10 min comes from the aim of #784 and is a policy value.
> 2. The cause of the slower unchanged tests is stated with measurements, or it is stated that none was found and what was ruled out.
> 3. When the check's time grows past a stated value below its limit, someone sees it before a run is cancelled for time.
> 4. Every test that the check runs before the change still runs after it, or its removal is listed with the reason and approved by Hari.
> 5. The time limit of the check is not raised.
> 6. No test assertion is loosened, and no mutation gate, required check or workflow trigger is weakened or removed.

## Measurements

All figures were taken on 2026-12-29. "Hosted" is a GitHub `ubuntu-24.04` runner. "Local" is this session's 4-core Linux container with Python 3.13 and a full-history clone; its seconds are not hosted seconds, so only its ratios are used.

**Why unchanged tests are slower (criterion 2).** Three causes were found:

1. *Runner speed.* The issue compares two single runs, and those two ran on runners of different speed. In 19 hosted runs of 2026-12-28 and 2026-12-29 the step time of the same 744 tests ranged from 549 to 826 s (median 642 s). Over 6 runs of 2026-12-07 and those 19, the 66 classes whose test count is the same in every run took a median of 1293 s then and 1384 s now, summed: 7 percent more, not the 44 to 68 percent that the issue's two runs show for its three unchanged classes.
2. *More git processes per test.* The runtime starts one `git show` per file it reads. On one machine at the same time, the code of 2026-12-07 (`428f9023`) and the base commit were compared:

   | Class, 5 tests both times | 2026-12-07 | Base commit |
   |---|---|---|
   | `CampaignValidatorRecoveryTests` | 85.3 s; 19531 `git show`, 38 `git ls-tree` | 104.2 s; 21064 `git show`, 1708 `git ls-tree` |
   | `HistoricalRunnerBridgeTests` | 129.8 s; 40384 `git show`, 101 `git ls-tree` | 139.0 s; 40503 `git show`, 168 `git ls-tree` |

   The `git ls-tree` calls took 11.0 s of the first class at the base commit and 0.2 s before. `is_pertest_single_workflow`, added in `153eb9bd` on 2026-12-16, lists the whole tree on each call (inference from the code: it is the new caller of `files`).
3. *More input files.* `input_maps` reads 439 shared files at the base commit and 407 on 2026-12-07, one process each.

The rest of the growth is new work: classes that did not exist in every run of 2026-12-07 add a median of 909 s to the summed class time.

**Where the time goes.** `HistoricalRunnerBridgeTests` spent 134 of its 164 s in 40503 `git show` calls for 4425 different files. `SyntheticC06SourceTests` made 37601 calls for 11964 files.

**What the change gives.** A scratch prototype of C1 to C3 ran the full suite on the same machine as the unchanged base commit, one after the other:

| | Base commit | Prototype |
|---|---|---|
| Result | 744 tests passed | 749 tests passed (the same 744 and 5 new) |
| Step time | 718 s | 334 s |
| Summed class time | 2744 s | 1314 s |
| `input_maps` at the base commit | 1.16 s, about one process per file | 0.20 s, 4 processes |

| Slowest classes at the base commit | Base, s | Prototype, s |
|---|---|---|
| `SyntheticC07SourceTests` | 265 | 170 |
| `SyntheticC06SourceTests` | 258 | 124 |
| `SyntheticC02SourceTests` | 225 | 138 |
| `ConsumerTargetBridgeTests` | 214 | 133 |
| `ObservedTailLedgerTests` | 186 | 106 |
| `SyntheticC04SourceTests` | 183 | 102 |
| `HistoricalRunnerBridgeTests` | 148 | 13 |
| `RenewalV2Tests` | 121 | 43 |
| `CampaignValidatorRecoveryTests` | 112 | 32 |
| `SyntheticC14SourceTests` | 109 | 55 |
| `FullSuiteQualificationTests` | 107 | 39 |
| `C14AdditiveRuleTests` | 104 | 84 |

The prototype takes 47 percent of the base step time. **Estimate, 2026-12-29:** applied to the hosted range above, the step takes 256 to 385 s, and the job about 30 s more. That leaves the slowest runner 185 s below the 10 min of criterion 1. Basis: the local ratio times the hosted times; a hosted runner can have another ratio, which R8 checks before merge.

A slow checkout is not covered. In run 52468340329 the checkout alone took 369 s; this plan does not change it.

Hosted runs read: 2026-12-07: 47778119657, 47789533004, 47907410764, 47929217808, 47936693770, 47945696186; 2026-12-28 and 2026-12-29: 52328244946, 52340981295, 52345051280, 52347796510, 52350239891, 52363110391, 52397050099, 52400773696, 52403062020, 52403225082, 52409956711, 52451208729, 52451254902, 52463497978, 52463668509, 52465621322, 52465850343, 52470749012, 52472561172.

## Scope

Files allowed to change:

| File | Change |
|---|---|
| `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` | How `blob`, `files` and `input_maps` read git (C1); two caches (C2). No rule, constant, pin or verdict changes. |
| `tests/Parchwell.Verifier.Tests/Mutation/test_c5_blob_reader.py` | New file: the tests of C1 and C2. |
| `scripts/run-mutation-tests.py` | The order list `SLOW_FIRST` (C3) and the slow-run report (C4). |
| `scripts/tests/test_run_mutation_tests.py` | New test methods for C4. No existing method changes. |
| `docs/engineering/dotnet-verification.md` | The bullet on `Mutation runtime qualification` in "Hosted CI and completion" states C4. |

Paths that must not change: `.github/`, every other file under `tests/Parchwell.Verifier.Tests/Mutation/` (so `test_c5_runtime.py`, `c5_workflow.py`, `stryker-c5-config.json` and `c5-runtime-qualification.json` stay as they are), `src/`, `scenarios/`, `results/`, and every file not in the table.

No workflow file changes. The step `Qualify verifier mutation runtime` already sets `PARCHWELL_EVENT` in the environment of the runner, which is all C4 needs. That also leaves the pinned hash of the workflow in `infra/scripts/phase/tests/test_workflow.py` alone.

Every changed file is a Hari-only path, so Hari merges, and this plan is reserved to him (docs/agents/factory-control.md "Plan approval", item 2: `/scripts/` and `/docs/engineering/` are in row H2).

Size, estimate of 2026-12-29 from a scratch prototype: about 260 changed lines in 5 files, most of them tests.

## External contracts

### C1. Reading committed files

`blob(ref, path)` and `files(ref)` keep their names, arguments, return types and results. Which source they read is set by two conditions, both of which must hold for the batch path:

1. `ref` is exactly 40 lowercase hexadecimal characters.
2. The module's `git` function is the module's own, directly or under a `functools` cache wrapper (`inspect.unwrap` returns it). A test that replaces `git` with a stand-in gets today's calls, with today's arguments.

On the batch path the commit's tree is listed once with `git ls-tree -r -z <commit>` and kept per commit. Each file's bytes are read with `git cat-file --batch` and kept per blob object ID. A git object ID is computed from the object's content, so kept bytes cannot go stale. `input_maps` asks for all of its inputs in one batch before it reads them one by one.

Every case that the batch path does not serve goes to today's `git show <ref>:<path>`: a name such as `HEAD`, a path that is not in the tree, an entry that is not a file, a replaced `git`. An unknown commit or a missing path therefore still raises `subprocess.CalledProcessError`. A batch answer whose header is not `<the ID asked for> blob <size>` raises `subprocess.CalledProcessError` too. A failure is never kept.

### C2. Two caches

- `execution_runner(data)` keeps its result per input bytes. It is a pure function from bytes to bytes.
- `proof_tree(ref)` keeps every commit it has read; today it keeps 32. `proof_tree.cache_clear()` still works, because tests call it.

### C3. Order of the slow classes

`SLOW_FIRST` starts with these ten names in this order, and the other names that it holds today follow in their present order:

```text
SyntheticC07SourceTests
SyntheticC02SourceTests
ObservedTailLedgerTests
ConsumerTargetBridgeTests
SyntheticC06SourceTests
C04RunnerTransitionTests
RenewalV2Tests
QualificationTests
SyntheticC04SourceTests
C14AdditiveRuleTests
```

No name that it holds today is removed. The list sets only the order: `discover` finds the classes, so a class that is missing from the list still runs.

### C4. The slow-run report

The runner gets one option, `--slow-after SECONDS`, a positive integer with the default 480. An invalid value exits 2, as `--workers` does. After every class has passed and the present `PASS` line is printed, the runner compares its step time with that value. When the step time is greater, it prints this line, on one line, to standard output:

```text
run-mutation-tests: SLOW <step time, 2 decimals>s is over <SECONDS>s; make the tests faster or ask Hari (issue #1087)
```

What follows depends on the environment variable `PARCHWELL_EVENT`, which the workflow step sets to the event name:

| `PARCHWELL_EVENT` | Annotation line on standard output | Exit |
|---|---|---|
| `pull_request` | `::error title=Mutation tests are slow::<the text after "run-mutation-tests: ">` | 1 |
| any other nonempty value | `::warning title=Mutation tests are slow::<the text after "run-mutation-tests: ">` | 0 |
| unset or empty | none | 0 |

A run with a failed class prints today's `FAIL` line, no slow line, and exits 1 as today. A step time equal to the value is not slow.

## Requirements

- R1. WHEN `blob` or `files` is called for a commit and path that exist, THEN the result equals that of `git show <commit>:<path>` or `git ls-tree -r --name-only <commit>`.
- R2. WHEN the path or the commit does not exist, THEN `blob` raises `subprocess.CalledProcessError`.
- R3. WHEN a test replaces `runtime.git` with a stand-in, THEN `blob` calls the stand-in with `('show', '<ref>:<path>')`.
- R4. WHEN `input_maps` reads a commit for the first time in a process, THEN it starts fewer than 20 processes, whatever the number of input files. This is the guard against the growth that this issue reports, and it does not depend on the runner's speed.
- R5. WHEN the whole suite runs, THEN every test of the base commit runs and passes, and `test_c5_runtime.py` and `test_c5_workflow.py` are byte-identical to `main`.
- R6. WHEN all classes pass and the step time is over the C4 value, THEN the runner prints and exits as the C4 table states. WHEN it is not, THEN output and exit are as today.
- R7. WHEN a class fails in a slow run, THEN the runner reports the failure and prints no slow line.
- R8. WHEN the pull request's own hosted run executes the check in full, THEN the job takes less than 600 s from its `started_at` to its `completed_at`. IF it takes 600 s or more, THEN the implementer stops and hands off with the class times.

## Invariants and safety rules

- No workflow, trigger, time limit, required check, mutation threshold, qualification record or pin changes. The new exit in C4 makes the check stricter, never weaker.
- No existing test method, helper, fixture or assertion changes. Gate G2 rejects a changed test body or helper under `tests/Parchwell.Verifier*/`.
- Standing fixture rule: if a C1, C2 or C4 change makes an existing test's fixture fail, the implementer does exactly one of: (a) change the fixture so that it passes, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keep the input and change the expected values to exactly what this plan's checks produce. It never removes a case, loosens an assertion or changes a check. None is expected: the prototype passes all 744 tests with no test edited. Because `test_c5_runtime.py` is outside the allowed files, a case found there stops the work.
- The new code reads git objects only. It starts no network call and holds no Azure identity.
- ASCII punctuation only in every added line.

## Test map

The new test file holds no module-level or class-level assignment (question (d), route 1). `HISTORICAL` below is commit `a346c0b320fe366f48f5d56a88285f063447b312`, which existing tests already read. `HEAD` is resolved to its full ID first.

| Req | Test | Input | Expected |
|---|---|---|---|
| R1 | `BlobReaderTests.test_batch_read_equals_git_show` | Every path under `src/Parchwell.Verifier/` at `HISTORICAL` and at `HEAD` | Same bytes as `git show`, one subtest per path |
| R1 | `BlobReaderTests.test_files_equal_git_ls_tree` | `HISTORICAL` | Same set of names |
| R1 | `BlobReaderTests.test_a_ref_name_reads_like_its_commit` | `HEAD` and `global.json` | Same bytes as for the full ID |
| R2 | `BlobReaderTests.test_missing_path_and_missing_commit_fail_as_before` | (`HISTORICAL`, `no/such/file`); (40 zeros, `global.json`) | `subprocess.CalledProcessError` for both |
| R3 | `BlobReaderTests.test_replaced_git_is_used` | A stand-in that returns `b'synthetic'` | `b'synthetic'`, and one call `('show', '<HISTORICAL>:global.json')` |
| R1, R3 | `BlobReaderTests.test_cached_git_uses_the_batch_read` | `runtime.git` replaced by `functools.cache(runtime.git)` | Same bytes as `git show`, and no `show` process |
| R1 | `BlobReaderTests.test_a_foreign_batch_answer_is_rejected` | A stand-in process whose batch header is `<asked ID> missing`, and one whose header names another ID | `subprocess.CalledProcessError` for both, and a later good read of the same path succeeds |
| R4 | `BlobReaderTests.test_input_maps_starts_a_bounded_number_of_processes` | `input_maps(HEAD)` with empty caches, counting `subprocess.run` calls | Fewer than 20 (the prototype starts 4), and more than 400 inputs in the result |
| C2 | `BlobReaderTests.test_execution_runner_is_a_function_of_its_bytes` | The mutation runner's bytes at `HEAD`, twice, then with one byte added in a comment | Equal results for the first two; the third differs |
| R6 | `RunnerTests.test_slow_run_fails_a_pull_request` | One class that sleeps 1.5 s, `--slow-after 1`, `PARCHWELL_EVENT=pull_request` | Exit 1; output holds `PASS 1 tests`, `SLOW`, `::error title=Mutation tests are slow::` |
| R6 | `RunnerTests.test_slow_run_warns_outside_pull_requests` | The same with `merge_group`, then with `push` | Exit 0; `::warning title=Mutation tests are slow::` |
| R6 | `RunnerTests.test_slow_run_without_event_prints_only_the_line` | The same with the variable unset, then empty | Exit 0; `SLOW`, and no `::` |
| R6 | `RunnerTests.test_fast_run_is_not_reported` | One class with no sleep, `--slow-after 600`, `pull_request` | Exit 0; no `SLOW` |
| R6 | `RunnerTests.test_slow_limit_is_a_strict_bound` | The function that makes the C4 decision, called with 480.0 and 480.01 against 480 | Not slow; slow |
| R6 | `RunnerTests.test_default_slow_limit_is_480_seconds` | The parsed arguments with no option | 480 |
| R6 | `RunnerTests.test_invalid_slow_limit_exits_two` | `0`, `-1`, `x` | Exit 2 |
| R7 | `RunnerTests.test_failure_in_a_slow_run_reports_the_failure` | One failing class that sleeps 1.5 s, `--slow-after 1`, `pull_request` | Exit 1; `FAIL 1 of 1 classes failed`, no `SLOW` |
| R5 | A1 and A2 below | Final head | As stated there |
| R8 | A6 below | Final head | As stated there |

## Plan-check answers

- (a) Steps whose effort scales with an unknown number: the ten runs of "Deferred work". The cap is ten runs. Everything else is fixed.
- (b) Stricter or broader than the outcome: C4 fails a pull request run, where criterion 3 asks only that "someone sees it". Question Q1 puts that choice to Hari. R4 is a test, not a gate of its own.
- (c) Tests that depend on something outside `main` and the pull request: R8 depends on hosted runner speed. It is measured on the pull request's own run before merge.
- (d) Routes, all read on `main` at the base commit:
  1. Gate G2, `scripts/check-verifier-tests.py`, function `py_body_fails` (lines 962 to 1008). It rejects a new test file that has a module-level or class-level assignment, so `test_c5_blob_reader.py` holds only imports, functions, classes and methods; a constant is returned by a function. With that shape, and with the prototype's edit of `c5_runtime.py`, the gate printed `0 findings` and exited 0.
  2. Gate G3, `scripts/mutation-gate-inputs.py`, rules R1 to R10 in its header (lines 17 to 53). It compares three data files and the build list, and this plan changes none. It passed on the prototype.
  3. Gate G5, `scripts/check-tests.py` (lines 4 to 8), covers folders under `tests/` except the verifier's. It printed `0 findings`.
  4. The step `Qualify verifier mutation runtime`, `.github/workflows/dotnet-verification.yml` lines 231 to 245: `set -euo pipefail`, then the runner, then `c5_runtime.py check`. A slow pull request run exits 1 there, so the later `check` does not run until the time is fixed or the run repeated.
  5. `c5_runtime.py check`, function `check` (line 5494): no changed file is a mutation input or in its `relevant` list, so it answers `not_applicable`, as A5 shows.
  6. The step `Test the mutation test runner` (workflow line 350) runs the C4 tests by file name.
  7. `scripts/check-dotnet-matrix.py` line 182 requires the job result `success`. A warning keeps the job successful, so a merge queue run is not stopped by C4.
  8. Merge-group reuse, `scripts/merge-group-reuse.py` lines 49 to 54: a pull request run that C4 failed is not a successful run, so it is never reused.
  9. `verifier-c5-sizing.yml` line 123 calls `c5_runtime.py local-shard`. Its command line and results do not change; the existing `LocalShardTests` cover it.
- (e) Inputs of each check the plan adds: C4 judges the step time that the runner measures with a monotonic clock. Its limit is a constant in the runner or a command-line value, and its event name comes from the workflow. None is read from the tests it judges. The header check in C1 compares git's answer with the ID that was asked for, which comes from the commit's tree.
- (f) None. The plan deletes no rule text from a file read at startup.

## Merge order with c09-run-verifier

The pull request may merge before or after `c09-run-verifier` ([issue 1066](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066)), and that work does not have to measure again because of it.

- `input_maps` at the base commit returns 439 shared inputs and 39 targets. None of the five files in Scope is among them (read by script on 2026-12-29). So the timing records that `c09-run-verifier` measures do not bind to anything changed here.
- Both pull requests edit `c5_runtime.py` and `scripts/run-mutation-tests.py`, in different places: that plan adds a C09 rule and one `SLOW_FIRST` name. The one that merges second merges `main` into its branch and keeps both sides. In `SLOW_FIRST` the C09 name keeps its place after the ten names of C3.
- New tests go in a new file, so `test_c5_runtime.py`, which `c09-run-verifier` also edits, does not conflict.

## Deployment assumptions

- D1. The hosted job uses 4 workers. Shown by a read: job 162304870542 of run 52465621322, 2026-12-29, label `ubuntu-24.04`, log line "discovered 744 tests in 95 classes; running with 4 workers".
- D2. The hosted git supports `git cat-file --batch`. Shown by a read: the log of job 162304870542 prints `git version 2.56.1`, later than the 2.43.0 of the local tests. R1 runs the batch form on the pull request's own hosted run before merge.
- D3. `PARCHWELL_EVENT` is set for the runner. Shown by the workflow at the base commit, step `Qualify verifier mutation runtime`, key `env`.

No assumption waits for Hari.

## Deferred work

- Ten consecutive runs (criterion 1). On the path to closing the issue, and only possible after merge, because the runs must follow each other on the merged code. Responsible: the implementing session, or the control session if that one has ended. Work: read the next ten `.NET verification` runs that execute the job in full, from the jobs API; start none for this purpose. Evidence: a table of run ID, job time and step time on the issue. Bound: ten runs. When one takes 600 s or more, record its step times and hand off on the issue. It blocks closing issue 1087, not the merge.
- Sharing the historical proof (optional, not on the path). `prior_qualification` starts the checker of a historical commit as a separate process. Eight such processes start in one full run, in seven classes. The process for commit `a346c0b3`, which each of the seven starts, took 54 s and 60 s in the two local measurements. That is now the largest single cost, and it does not shrink with C1, because it runs the old commit's own code. Not taken here, because sharing one result between classes needs a new trusted input, and an existing test requires its class to start that process itself. No session owes it.

## Acceptance commands

Run in a clone with full history, on Linux with Python 3.12 or later.

- A1. `python3 -B scripts/run-mutation-tests.py --start-dir tests/Parchwell.Verifier.Tests/Mutation --pattern 'test_c5_*.py'`. Evidence: exit 0, and a `PASS` line whose test count is 744 plus the number of new methods in `test_c5_blob_reader.py`, or the count of the then current `main` plus that number.
- A2. `git diff --stat origin/main...HEAD`. Evidence: only the five files of Scope.
- A3. `python3 -I -m unittest discover -s scripts/tests -p test_run_mutation_tests.py -v`. Evidence: exit 0, all old and new methods listed.
- A4. `python3 -I scripts/check-verifier-tests.py`, `python3 -I scripts/check-tests.py` and `python3 -I scripts/mutation-gate-inputs.py check --base origin/main --head HEAD`. Evidence: exit 0 and no finding for each.
- A5. `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base $(git merge-base origin/main HEAD) --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`. Evidence: `{"reasons": [], "status": "not_applicable"}`, the same as without the change.
- A6. The jobs API for the pull request's own run. Evidence: job `Mutation runtime qualification` succeeded, its duration is below 600 s, and the log has the `PASS` line and no `SLOW` line.
- A7. `npm run check:docs`. Evidence: no new warning for the changed document.

## Sources

- `git cat-file --batch`: "Print object information and contents for each object provided on stdin." Output `<oid> SP <type> SP <size> LF <contents> LF`, and `<object> SP missing LF` for an object that does not exist. git 2.43.0 documentation, https://raw.githubusercontent.com/git/git/v2.43.0/Documentation/git-cat-file.txt, sections "OPTIONS" and "BATCH OUTPUT", read with `curl` on 2026-12-29.
- Annotations: `::warning file={name},line={line},endLine={endLine},title={title}::{message}`, and the same form for `error`. The page gives defaults for `file`, `line` and `endLine`, so C4 leaves them out (inference). GitHub documentation, https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-commands, "Setting a warning message" and "Setting an error message", read with WebFetch on 2026-12-29.
- Hosted class times: the logs of the job `Mutation runtime qualification` in the 25 runs listed under "Measurements".
- No Kafka, librdkafka, Confluent.Kafka or Azure behaviour is relied on.

## Reading list

```reading-list
base 9b8a23fd67b8fa46575cd032c6695da0049c8ebe
change tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_blob_reader.py
change scripts/run-mutation-tests.py
change scripts/tests/test_run_mutation_tests.py
change docs/engineering/dotnet-verification.md
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol git
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol blob
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol files
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol execution_runner
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol input_maps
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol proof_tree
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol is_pertest_single_workflow
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol prior_qualification
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol check
section tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py symbol RequiredCheckIntegrationTests
section tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py symbol ConsumerTargetBridgeTests.setUpClass
section tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py lines 5255-5275
section scripts/run-mutation-tests.py lines 1-60
section scripts/run-mutation-tests.py symbol run
section scripts/tests/test_run_mutation_tests.py symbol RunnerTests
section scripts/check-verifier-tests.py symbol py_body_fails
section scripts/check-tests.py lines 1-20
section scripts/mutation-gate-inputs.py lines 1-60
section scripts/check-dotnet-matrix.py lines 170-190
section scripts/merge-group-reuse.py lines 40-56
section infra/scripts/phase/tests/test_workflow.py lines 942-956
section .github/workflows/dotnet-verification.yml lines 199-245
section .github/workflows/dotnet-verification.yml lines 347-351
section .github/workflows/verifier-c5-sizing.yml lines 115-130
section docs/engineering/dotnet-verification.md heading Hosted CI and completion
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory-merge-autonomy.md heading Merge autonomy
```

## Open questions for Hari

**Q1. When a run takes more than 480 s, what should happen?** Criterion 3 leaves the value and the means open.

- (a) *Recommended, and what C4 says.* A pull request run fails with the message; a merge queue or push run only warns. The session that owns the pull request must act, so growth is seen before it merges, and a merge is never lost to it. The cost: a slow runner can fail a pull request, and then the run is repeated.
- (b) Every run only warns. Nothing is ever blocked. But a warning on a green check is easy to miss, and no session has to read it, so criterion 3 would rest on someone looking.

The value 480 s is proposed because it lies above the estimated slowest step (385 s) and, with about 30 s of other steps, below the 600 s of criterion 1 and the 900 s limit. If Hari chooses (b), the `pull_request` row of the C4 table takes the values of the row below it, and `test_slow_run_fails_a_pull_request` expects exit 0 and the warning.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope, when an existing test fails for a reason that the standing fixture rule does not cover, or when R8 is not met.
