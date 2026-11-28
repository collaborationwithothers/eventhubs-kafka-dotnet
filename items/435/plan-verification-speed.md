# Plan: verification speed (issue 435, remaining pull request)

Revision 1. Base commit: `main` at `2c2a77515470cb903c13fcfdc11aa13da101606d`.

This pull request does three things to the .NET verification loop. It makes the B10 offline image test report a skip instead of a vacuous pass when its image is not supplied. It tries running the test projects of `scripts/verify-dotnet.sh` at the same time, and keeps that only if measured runs are faster with no new failure. It finds why the two slow B10 Verifier test groups never run at the same time, and fixes that only under the same measured rule and without changing any assertion, test input or real delay.

One point needs Hari before this plan can be approved: the report check rejects every skipped test, so the skip that the decision asks for would fail the mandatory gate unless the check gets a narrow exception or the test leaves the gate. That choice is open question 1.

## 1. Goal and authority

Goal: shorten the local verification loop without weakening any check, as issue 435 states.

Authority, in creation order:

1. The issue body ([#435](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/435), `updated_at` 2026-11-28T18:31:39Z).
2. [Decision 7242260485](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/435#issuecomment-7242260485), confirmed by Hari's thumbs-up as `scripts/decision-log.py` reported on 2026-11-28. It drops pull requests 2 and 3 of the earlier plan `items/435/plan-verification-tiers.md` and, in point 3, orders the skip: "One pull request replaces that early return with a skip, following `B10AbruptProcessTests.cs` line 100 (`Assert.SkipUnless`). No assertion changes; `b10-offline-image.yml` still sets the variable and runs it in full." Points 4 and 5 answer open questions 1 and 3 of the earlier plan with no.
3. [Decision 7242835305](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/435#issuecomment-7242835305). Point 1 sets this pull request's scope: (a) the skip above; (b) "a measured trial of running the independent test-project stages of `scripts/verify-dotnet.sh` concurrently, recording wall time and any new failures, adopted only if the measurement shows a gain with no new failure"; (c) "finding why the two B10 Verifier collections above do not overlap, and fixing it only where no assertion, test input or real delay changes". Point 2: no assertion is loosened, removed or skipped other than (a), no deliberate real delay is shortened, and "the hosted `.NET verification` gate is unchanged". Point 3: every figure is measured and cited; the decision's own figures are one sample and not a baseline.
4. `ready-for-agent` applied by `haripraghash` at 2026-11-28T18:31:39Z (issue events). No comment names an implementing tool, so the implementer is Claude Code (docs/agents/factory.md "Item lifecycle" step 2).

The completion comment [6820687713](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/435#issuecomment-6820687713) is evidence, not authority. No docs/blueprint.md section governs the verification script; docs/engineering/dotnet-verification.md is the owning document.

## 2. Scope

Files this pull request may change:

| File | Part | Change |
|---|---|---|
| `tests/Parchwell.LoadGen.Tests/Abrupt/B10AbruptOfflineImageTests.cs` | (a) | Line 30 only (R1) |
| `scripts/dotnet-verification.proj` | (a) | The `ValidateXunitReport` task only (R2 to R4), under option B of open question 1 |
| `scripts/test-validate-report.sh` (new) | (a) | Report check regression script (section 7) |
| `tests/verification-fixtures/reports/` (new, XML fixtures only) | (a) | Inputs of that script |
| `scripts/verify-dotnet.sh` | (b) | Concurrent project stages and `--serial` (R5 to R13) |
| `scripts/test-verify-dotnet.sh` | (b) | New stub cases (section 7) and the fixture rule of section 7.4 |
| `tests/Parchwell.Verifier.Tests/Component/B10AbruptVerifyBoundaryTests.cs` | (c) | Line 10 only (R14) |
| `scripts/dotnet-test-shards.tsv` | (c) | Comment lines 6 and 7 only (R15) |
| `docs/engineering/dotnet-verification.md` | all | The sentences of R4, R13 and R16 |
| `items/435/plan-verification-speed.md` | | This plan |

A file of part (b) or (c) changes only when that part is adopted under R17 or R18. A part that is not adopted leaves its files exactly as on `main`.

Must not change: any assertion, expected value, test input, test body other than R1's line, or real delay; any other file under `tests/`, including every file under `tests/Parchwell.Verifier.Tests/Mutation/` and `tests/Parchwell.Verifier.Tests/Component/MutationExcluded/`; `.github/`; `scripts/check-dotnet-matrix.py`; `AGENTS.md`, `CLAUDE.md`, `docs/agents/`; `results/`; `scenarios/`; any `.csproj`, `Directory.*.props`, `*.sln*` or lock file; the Stryker configuration. None of the allowed files is a C5 mutation input: `c5-runtime-qualification.json` on the base commit names none of them, and the mutation-only build removes `Component/**/*.cs` (`tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj` line 21) apart from `Component/MutationExcluded/`, which this plan does not touch.

`scripts/`, `docs/` (outside `docs/operations/`) and `tests/Parchwell.Verifier.Tests/` are protected paths (`.github/CODEOWNERS`), so Hari merges this pull request.

## 3. External contracts

1. Hosted CI calls `./scripts/verify-dotnet.sh --project <name>` with an optional `--shard <shard>` (`.github/workflows/dotnet-verification.yml` line 61). Every such call selects one test project, so its stages, their order, its `summary.json` keys that `scripts/check-dotnet-matrix.py` checks (lines 62 to 75) and its exit status are unchanged by this plan.
2. The skip reason of R1 is the literal `Set PARCHWELL_B10_OFFLINE_IMAGE to run this test; the B10 offline image workflow sets it.`
3. The test identity of R2: assembly `Parchwell.LoadGen.Tests`, `<test>` attribute `type` = `Parchwell.LoadGen.Tests.Abrupt.B10AbruptOfflineImageTests`, attribute `method` = `Given_BuiltImage_When_ParentChildAndSuccessorRunInContainers_Then_JournalExitAndResendsAreObserved`, attribute `result` = `Skip`, child element `reason` whose text is the literal of contract 2.
4. New option, only if (b) is adopted: `--serial`. No value form; `--serial=<anything>` is an unknown argument. Help line, inserted after the `--shard` lines of the usage text:
   `  --serial        Run the test projects one after another. Without it, a run of more than one`
   `                  test project runs them at the same time.`
5. New `summary.json` key, only if (b) is adopted: `concurrent_projects`, boolean, placed after `parchwell_build_max_cpu`. `schema_version` stays `1`, because the hosted checker reads only the keys in contract 1 and ignores others (lines 62 to 75).
6. Shard file comment, only if (c) is adopted: lines 6 and 7 become
   `# The nine Verifier classes are the xUnit collection "B10 abrupt verifier". Its tests run one at a`
   `# time and each class keeps its own fixture, so they are split across two shards by whole class.`
7. The `b10-offline-image.yml` workflow is unchanged and still requires exactly one passed offline image test (its lines 37 to 58).

## 4. Requirements

### (a) Offline image skip

R1. WHEN `PARCHWELL_B10_OFFLINE_IMAGE` is unset or empty THEN `B10AbruptOfflineImageTests` ends through `Assert.SkipUnless` with the reason of contract 2, in place of `if (string.IsNullOrEmpty(image)) return;` at line 30. WHEN it is set THEN every later line runs as on `main`.

R2. (Option B of open question 1.) WHEN `ValidateReport` reads a report for `ExpectedAssembly` `Parchwell.LoadGen.Tests` that has exactly one skipped test, and that test matches contract 3 exactly, THEN the report passes provided every other check holds with the skip counted: assembly `passed` > 0; `failed`, `not-run` and `errors` are 0; `skipped` is 1; `total` equals `passed` + 1; the number of `<test>` elements equals `total`; every other `<test>` has `result` `Pass`; no `error` or `failure` element exists; the collection totals sum to the assembly `total`; and each collection's `passed`, `skipped` and `total` equal the counts of its own `<test>` elements by result, with `failed` and `not-run` 0.

R3. WHEN any report has a skipped test that does not match contract 3 in every field, or more than one skipped test, or the matching skip in a report whose `ExpectedAssembly` is not `Parchwell.LoadGen.Tests`, or a not-run test of any identity THEN `ValidateReport` fails with a message that starts `Test report rejected:`, as on `main`. A report with no skipped test is checked exactly as on `main`.

R4. docs/engineering/dotnet-verification.md "Enforced gates" (line 129) owns the rule. Its first sentence becomes: "Fresh machine-readable xUnit reports must identify the expected test assembly, contain a positive passed-test count, and have no failed or not-run tests and no runner errors. They have no skipped test, with one exception: the `Parchwell.LoadGen.Tests` report may hold exactly one skipped test, `B10AbruptOfflineImageTests`, skipped with the reason `Set PARCHWELL_B10_OFFLINE_IMAGE to run this test; the B10 offline image workflow sets it.`, because only `.github/workflows/b10-offline-image.yml` supplies its image, and that workflow requires it to pass." In line 36, "a separate report check therefore requires passing tests and rejects skips" becomes "a separate report check therefore requires passing tests and rejects skips, apart from the one exception under [Enforced gates](#enforced-gates)".

### (b) Concurrent test-project stages (only if adopted under R17)

A project group is, for one test project, the stages that `run_tests` runs for it on `main`: for LoadGen `Published LoadGen fixture` first; then `<name> tests`; for Kafka the spike evidence publication; then `<name> report` and `<name> test list`, with the same conditions that skip a later stage after a failed one.

R5. WHEN a run selects more than one test project after the scaffold inventory (no `--project`, or `--project` given for two or more projects that have tests) and `--serial` is not given THEN every selected project group starts without waiting for another, each in its own process, and `concurrent_projects` is `true`.

R6. WHEN `--serial` is given, or the run selects at most one test project THEN every stage runs in the order of `main` and `concurrent_projects` is `false`.

R7. WHEN project groups run at the same time THEN the mutation-only build and tests, the full-suite build and tests and the warning control start only after every project group has ended, in the order of `main`.

R8. WHEN project groups run at the same time THEN, after all have ended, each group's lines are appended to `stage-timing.tsv` and to `summary.json` `stages` in project order (`Parchwell.ArchitectureTests`, then the order of `unit-projects.txt`), each group's lines in its stage order. Each line keeps the stage's real elapsed seconds and UTC start and end.

R9. WHEN project groups run at the same time THEN `failed_stages`, the failed-stage list printed at the end and the exit status are those the same failures give in a serial run: project order, and the exit status of the first failed stage in that order.

R10. WHEN project groups run at the same time THEN each group's console output, the same lines a serial run prints for that group, is printed as one block per project in project order once all groups have ended. Apart from the elapsed seconds and UTC times, the whole standard output and standard error of a concurrent run equal those of a serial run of the same stub outcomes.

R11. WHEN project groups run at the same time THEN each test process sees the environment a serial run gives it: `PARCHWELL_SPIKE_EVIDENCE_DIRECTORY` only for `Parchwell.Kafka.Tests`, `PARCHWELL_B10_ABRUPT_PUBLISHED_APPHOST` only for `Parchwell.LoadGen.Tests`.

R12. WHEN the script receives SIGINT or SIGTERM while project groups run THEN it ends every process it started for them before it exits, and exits non-zero.

R13. docs/engineering/dotnet-verification.md "Tiers, partial runs and failure reporting" gains, after the paragraph at line 83, the paragraph: "A run of more than one test project runs the project stages, from the LoadGen fixture publication to each project's test list, for all projects at the same time. The mutation-only and full-suite Verifier stages and the warning control start after every project has finished. Stage lines, `stage-timing.tsv`, `summary.json` and the failure list keep project order, so a concurrent run reports the same stages in the same order as a serial one; the UTC start and end of each stage show the overlap. `--serial` runs the projects one after another. Hosted CI runs one project per job, so it is not affected." The `summary.json` table gains, after the `parchwell_build_max_cpu` row, the row: "| `concurrent_projects` | `true` when the project stages ran at the same time, `false` otherwise |".

### (c) B10 Verifier collections (only if adopted under R18)

Cause, from documentation: the collection `B10 abrupt verifier` is defined with `DisableParallelization = true` (`B10AbruptVerifyBoundaryTests.cs` line 10). xUnit states that "Any test which is opted out of parallelism will be guaranteed not to run in parallel against any other test", and that a collection definition with parallelism turned off opts all its tests out (source S1). `B10FinalSweepHandlerTests` is in its own implicit collection, so it cannot run while the nine classes run. R18's measurement checks this cause before any fix is kept.

R14. The collection definition at line 10 becomes `[CollectionDefinition("B10 abrupt verifier")]`. Nothing else in the Verifier tests changes. The nine classes stay in the one collection, so their tests still run one at a time against each other (S1: "tests within a single test collection will not be run in parallel against each other"), and each class keeps its own class fixture.

R15. `scripts/dotnet-test-shards.tsv` lines 6 and 7 become the text of contract 6. No data line changes, so the hosted shards keep the same classes.

R16. No other document states the collection's parallelization; none changes for (c).

### Adoption rules

R17. (b) is adopted only when trial T-b (section 7.3) gives, in each of its two pairs, a concurrent run whose wall time (`summary.json` `ended_utc` minus `started_utc`) is shorter than the paired serial run's, every run of both pairs exits 0, and no stage fails. Otherwise every (b) change is removed before the cold review, and the pull request description records the trial.

R18. (c) is adopted only when trial T-c (section 7.3) gives, in each of its two pairs: an overlap of zero seconds in the baseline run, an overlap greater than zero in the changed run, a `Parchwell.Verifier.Tests tests` stage `elapsed_s` in the changed run lower than in its paired baseline run, and exit 0 for both runs. Otherwise R14 and R15 are reverted before the cold review, and the pull request description records the trial and the overlap figures. The overlap is defined in section 7.3.

## 5. Invariants and safety rules

- Every test that runs in the full gate on `main` still runs in it, with the same assertions. The one change in outcome is R1's skip, which Hari's decision orders.
- The hosted `.NET verification` gate is unchanged: the workflow, the matrix checker, the shard data lines and the one-project calls of contract 1.
- A partial run can never print the full-gate pass line; the tier and project rules of `main` stay.
- No Azure access, no workflow dispatch and no change under `.github/` (AGENTS.md hard safety rules 3 and 8).
- Every figure written into the pull request or a document is measured in this work and computed by script (docs/agents/pull-requests.md rule 4; AGENTS.md hard safety rule 11). Agents commit no program output; trial figures go in the pull request description.

## 6. Deployment assumptions

None. The pull request changes no deployed container, image, chart or runtime: it changes a test, the local and hosted verification script and its documentation. Execution prerequisites are in section 7.3 and the stop rule.

## 7. Test map

### 7.1 Report check, `scripts/test-validate-report.sh` (needs SDK 10.0.402, no Docker)

Each case runs `dotnet msbuild scripts/dotnet-verification.proj -t:ValidateReport "-p:Report=<fixture>" "-p:ExpectedAssembly=<name>" -nologo` against one fixture in `tests/verification-fixtures/reports/`, and checks the exit status and, for a rejection, that the output contains `Test report rejected:`. Each fixture has the `<assemblies>/<assembly>/<collection>/<test>` shape of the pinned writer (S2), with consistent counts unless the case says otherwise.

| Case | Fixture content | ExpectedAssembly | Expected |
|---|---|---|---|
| V1 pass-only | 2 passed tests, no skip | `Parchwell.LoadGen.Tests` | exit 0 |
| V2 offline-skip | 2 passed, 1 skip matching contract 3 | `Parchwell.LoadGen.Tests` | exit 0 (R2) |
| V3 other-assembly | V2's tests, assembly name `Parchwell.Verifier.Tests` | `Parchwell.Verifier.Tests` | rejected (R3) |
| V4 other-method | 2 passed, 1 skip with method `Given_Other_When_Run_Then_Skips` in the same class | `Parchwell.LoadGen.Tests` | rejected |
| V5 other-class | 2 passed, 1 skip with V2's method in type `Parchwell.LoadGen.Tests.Abrupt.B10AbruptProcessTests` | `Parchwell.LoadGen.Tests` | rejected |
| V6 wrong-reason | V2 with reason `Set PARCHWELL_B10_OFFLINE_IMAGE to run this test.` | `Parchwell.LoadGen.Tests` | rejected |
| V7 two-skips | V2 plus V4's skip | `Parchwell.LoadGen.Tests` | rejected |
| V8 skip-only | 0 passed, V2's skip | `Parchwell.LoadGen.Tests` | rejected (passed must be > 0) |
| V9 not-run | 2 passed, V2's identity with `result="NotRun"`, `not-run` 1 | `Parchwell.LoadGen.Tests` | rejected |
| V10 bad-total | V2 with assembly `total` 2 | `Parchwell.LoadGen.Tests` | rejected |
| V11 bad-collection | V2 with the skip's collection `skipped` 0 | `Parchwell.LoadGen.Tests` | rejected |

Real run: the pre-PR local gate's LoadGen `results.xml` (section 8, A5) holds exactly one `<test>` with `result="Skip"`, and it matches contract 3, checked by a script over the file.

### 7.2 Script behaviour, `scripts/test-verify-dotnet.sh` (stub `dotnet`, no SDK, no Docker; only if (b) is adopted)

The stub gains, for each `test` call, start and end markers with a timestamp of at least millisecond resolution, an optional `STUB_TEST_SLEEP` in seconds, and a log of the two environment variables of R11.

| Case | Input | Expected |
|---|---|---|
| C1 overlap | no option, `STUB_TEST_SLEEP=2` | all 6 test start markers precede the first test end marker; `concurrent_projects == true` (R5) |
| C2 serial | `--serial`, `STUB_TEST_SLEEP=1` | each test end marker precedes the next start marker; `concurrent_projects == false` (R6) |
| C3 one project | `--project Parchwell.Scenarios.Tests` | `concurrent_projects == false` (R6) |
| C4 order | no option, and `--serial`, same stub | `[.stages[].label]` equal in both; output equal after removing elapsed seconds and UTC times (R8, R10) |
| C5 failures | `STUB_FAIL` for `Parchwell.Kafka.Tests` and `Parchwell.Verifier.Tests`, with and without `--serial` | `failed_stages` labels equal `["Parchwell.Kafka.Tests","Parchwell.Verifier.Tests"]` in both; exit status equal; output equal as in C4 (R9) |
| C6 later stages | no option, `STUB_TEST_SLEEP=2` | the mutation-only build call and the warning control calls are logged after every test end marker (R7) |
| C7 environment | no option, and `--serial` | `PARCHWELL_SPIKE_EVIDENCE_DIRECTORY` non-empty only in the Kafka test call; `PARCHWELL_B10_ABRUPT_PUBLISHED_APPHOST` non-empty only in the LoadGen test call (R11) |
| C8 rejected form | `--serial=yes` | exit 2; output contains `Unknown argument: --serial=yes`; the stub log is empty |
| C9 signal | no option, `STUB_TEST_SLEEP=30`; SIGTERM to the script once 6 test start markers exist | script exits non-zero within 10 s; no process started by the stub for this case remains (R12) |
| C10 help | `--help` | output contains both lines of contract 4 |

### 7.3 Trials (real SDK and Docker, in the implementing session's workspace)

Prerequisites: SDK 10.0.402, and `docker info` exits 0. Every run of a trial uses the same machine, a clean committed tree (`source_dirty` false) and `--tier sandbox`. The figures come from each run's `summary.json` and, for T-c, its Verifier `results.xml`, read by a script.

T-c, before T-b. Baseline: the head without R14. Changed: the head with R14. Command: `./scripts/verify-dotnet.sh --tier sandbox --project Parchwell.Verifier.Tests`, plus `--serial` when the head carries (b). Pair 1 runs the baseline first; pair 2 runs the changed head first. Overlap, per run: let A be the `<test>` elements whose `type` is one of the nine classes of `scripts/dotnet-test-shards.tsv` lines 9 to 17, and B those whose `type` is `Parchwell.Verifier.Tests.Component.B10FinalSweepHandlerTests`; interval A runs from the earliest `start-rtf` to the latest `finish-rtf` in A, and likewise for B; the overlap is `max(0, min(endA, endB) - max(startA, startB))` in seconds. Also record, per run, the number of `<test>` elements outside A whose `start-rtf` to `finish-rtf` intersects interval A. Adoption: R18.

T-b, on the head that carries (a) and the T-c outcome. Serial: `./scripts/verify-dotnet.sh --tier sandbox --serial`. Concurrent: `./scripts/verify-dotnet.sh --tier sandbox`. Pair 1 runs serial first; pair 2 runs concurrent first. Record per run: wall time, every stage's `elapsed_s` and exit code, `failed_stages`, `nproc`, `mem_total_kib`. Adoption: R17.

Cap (plan-check question a): T-c and T-b have exactly two pairs each, eight runs in all, and no run is repeated. A run that fails is recorded with its failed stages and is not rerun; the part it tests is not adopted. Exhaustion action for both trials, including a missing prerequisite: `record the gap and continue`. The pull request then carries (a) alone, or (a) with the part that was adopted. Estimate, 2026-11-28, basis: the one sandbox run of decision 7242835305 (sum of stages 2386 s, Verifier tests 1154 s) and the unmeasured concurrent wall time: about 4 to 5 hours for the eight runs. This is not a measurement.

### 7.4 Existing tests (standing fixture rule)

When an existing test's fixture is rejected by a new check of this plan, or an existing case of `scripts/test-verify-dotnet.sh` asserts an order of stub calls that R5 makes concurrent, the implementer does exactly one of:

- (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; for an order assertion of `scripts/test-verify-dotnet.sh` this means adding `--serial` to that case's arguments;
- (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what this plan's checks produce.

The rule never permits removing a case, loosening an assertion or changing a check. The pull request implementation notes list each change with the requirement that forces it. The cold review and Codex review check each listed change. Basis: [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2.

## 8. Acceptance commands

| ID | Command | Evidence |
|---|---|---|
| A1 | `./scripts/test-validate-report.sh` | exit 0; all of V1 to V11 pass |
| A2 | `./scripts/test-verify-dotnet.sh` | exit 0; when (b) is adopted, C1 to C10 included |
| A3 | Trials T-c and T-b of section 7.3 | per run: source SHA, command, wall time, the figures listed there, exit code; the adoption result of R17 and R18; in the pull request description |
| A4 | `npm run check:docs` | each warning in a changed file fixed or explained (docs/agents/pull-requests.md rule 8) |
| A5 | `./scripts/verify-dotnet.sh --tier sandbox`, once, on the source the cold review cleared (docs/agents/pull-requests.md "Verification gates" step 3) | exit 0; recorded as a partial run without the `Tier=CGroupV2` tests; the LoadGen report check of section 7.1 |
| A6 | Hosted `.NET verification` on the final head | passes; the `Parchwell.LoadGen.Tests--rest` artifact's `results.xml` holds the one skip of contract 3; the mutation runtime qualification step passes |
| A7 | `git diff --name-only <base>...HEAD` | only files of section 2 |

## 9. Plan-check questions

(a) Effort that scales with a number unknown at planning time: none in (a). The trials have a fixed count of eight runs with the cap and exhaustion action of section 7.3; their duration is unknown and estimated there. Failures found by a trial are recorded, not diagnosed, so no diagnosis loop exists.

(b) Stricter than the parent: decision 7242835305 sets the "gain with no new failure" rule for (b) only. This plan applies it to (c) as well (R18), because a parallelization change without a measured gain only adds the risk of interference between tests. It reads "a gain" as a shorter run in each of two pairs, not on average, and counts a failing serial baseline as no evidence of a gain. It adds the report-check regression cases V1 to V11, which no test covers on `main`.

(c) Dependencies on code, data or behaviour neither on `main` nor in the pull request: xUnit's parallelization rule (S1), checked by T-c's measured overlap before (c) is kept; xUnit's XML form of a skipped test, `result="Skip"` with a `reason` child (S2, read at the commit the repository's documentation pins as the writer), checked by A5 on the real report; the stub behaviour of `scripts/test-verify-dotnet.sh`, which is in the pull request. The hosted runner's environment is unchanged and A6 checks the result.

## 10. Sources

Documentation tools used: WebFetch and `curl` for xUnit pages and source; no Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour is relied on.

- S1. xUnit.net, "Running Tests in Parallel", https://xunit.net/docs/running-tests-in-parallel, read 2026-11-28: "Any test which is opted out of parallelism will be guaranteed not to run in parallel against any other test."; "To opt all the tests from a test collection out of parallelism, create a collection definition with parallelism turned off"; "In parallel mode `collections`, tests within a single test collection will not be run in parallel against each other, but tests in different test collections will run in parallel against each other." The page is not versioned. That it describes the pinned `xunit.v3.mtp-v2` 4.0.2 is inferred from its v3 content, such as parallel mode `all`.
- S2. xUnit `XmlV2ResultWriterMessageHandler.cs` at `0c7aa4991fa340689155d52043ce88f52f2f7421`, lines 80 to 84 (`result`, `start-rtf`, `finish-rtf`) and 264 to 271 (`Skip` with a `reason` element), the commit docs/engineering/dotnet-verification.md links as `[xml-fields]`.
- Repository, on the base commit: `tests/Parchwell.LoadGen.Tests/Abrupt/B10AbruptOfflineImageTests.cs` lines 23 to 30; `tests/Parchwell.LoadGen.Tests/Abrupt/B10AbruptProcessTests.cs` line 100; `scripts/dotnet-verification.proj` lines 42 to 57; `scripts/verify-dotnet.sh` lines 7 to 73, 427 to 464 and 602 to 640; `scripts/check-dotnet-matrix.py` lines 62 to 75 and 146 to 161; `scripts/dotnet-test-shards.tsv` lines 6 to 17; `tests/Parchwell.Verifier.Tests/Component/B10AbruptVerifyBoundaryTests.cs` line 10; `tests/Parchwell.Verifier.Tests/Component/B10FinalSweepHandlerTests.cs` line 12; `.github/workflows/dotnet-verification.yml` lines 57 to 61; `.github/workflows/b10-offline-image.yml` lines 37 to 58; `docs/engineering/dotnet-verification.md` lines 36, 83, 104 and 129.

## 11. Open questions for Hari

1. How should the offline image skip pass the gate? On `main`, `ValidateReport` rejects any report with a skipped test (`scripts/dotnet-verification.proj` lines 42 to 44), and no gate run sets `PARCHWELL_B10_OFFLINE_IMAGE` (only `b10-offline-image.yml` line 39 does). So the skip of decision 7242260485 point 3, applied alone, fails every full gate, every sandbox gate and the hosted `Parchwell.LoadGen.Tests--rest` job, against decision 7242835305 point 2. Options:
   - A. Leave the test out of the gate: the script filters it out in every tier and the hosted matrix checker stops expecting it. This changes the gate's test set and the required check's code.
   - B. (Recommended.) Narrow exception in the report check, R2 to R4: exactly this one test, in this one assembly, with this one reason, may be skipped. Every report then shows it as skipped with its reason, which is the visibility the decision asks for, and any other skip is still rejected. This relaxes the no-skip check for one named test, so it needs a decision carrying `Confirmation: thumbs-up required`.
   - C. Keep the early return and drop point 3.

   The plan is written for B. A or C changes R2 to R4 and the test map, which is a design change and needs a new plan check.

## 12. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope of this plan, including any change to an assertion, test input or real delay, to a file outside section 2, or to the hosted gate. A trial outcome is not a reason to stop: R17 and R18 decide it. A missing trial prerequisite follows the exhaustion action of section 7.3.

## 13. Size estimate

Estimate, 2026-11-28, basis: the current lengths of the files changed (`scripts/verify-dotnet.sh` 648 lines, `scripts/test-verify-dotnet.sh` 450 lines) and the requirement count; not measured. With both (b) and (c) adopted: about 350 to 500 changed lines in about 18 files, 11 of them small XML fixtures. With neither adopted: about 120 to 180 lines in about 15 files. Size is reported, not enforced.
