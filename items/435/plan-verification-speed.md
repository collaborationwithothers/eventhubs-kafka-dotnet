# Plan: verification speed (issue 435, remaining pull request)

Revision 2. Base commit: `main` at `3a69de5db66e914a45767a73a8a2fb3b3c24dad2`.

This pull request does three things to the .NET verification loop. It leaves the B10 offline image test out of every run of `scripts/verify-dotnet.sh`, by its fully qualified name, and makes that test fail instead of passing vacuously when its image is not supplied; the hosted aggregate checker is updated to agree. It tries running the test projects of the script at the same time, and keeps that only if measured runs are faster with no new failure. It finds why the two slow B10 Verifier test groups never run at the same time, and fixes that only under the same measured rule and without changing any assertion, test input or real delay.

Nothing is open for Hari. Hari chose how the offline image test leaves the gate (option A) in decision 7244062141, which this revision applies.

## 1. Goal and authority

Goal: shorten the local verification loop without weakening any check, as issue 435 states.

Authority, in creation order:

1. The issue body ([#435](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/435)).
2. [Decision 7242260485](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/435#issuecomment-7242260485), confirmed by Hari's thumbs-up as `scripts/decision-log.py` reported on 2026-11-28. It drops pull requests 2 and 3 of the earlier plan `items/435/plan-verification-tiers.md`. Its point 3 (the skip) is replaced by decision 7244062141 below. Points 4 and 5 answer open questions 1 and 3 of the earlier plan with no.
3. [Decision 7242835305](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/435#issuecomment-7242835305). Point 1 sets this pull request's scope: (a) the offline image test; (b) "a measured trial of running the independent test-project stages of `scripts/verify-dotnet.sh` concurrently, recording wall time and any new failures, adopted only if the measurement shows a gain with no new failure"; (c) "finding why the two B10 Verifier collections above do not overlap, and fixing it only where no assertion, test input or real delay changes". Point 2: no assertion is loosened, removed or skipped other than (a), no deliberate real delay is shortened, and "the hosted `.NET verification` gate is unchanged". Point 3: every figure is measured and cited; the decision's own figures are one sample and not a baseline.
4. [Decision 7244062141](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/435#issuecomment-7244062141), confirmed by Hari's thumbs-up as `scripts/decision-log.py` reported on 2026-11-28. It adopts option A of [handoff 7244041359](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/435#issuecomment-7244041359) on revision 1 and replaces point 3 of decision 7242260485. Point 1: the test "is left out of every `scripts/verify-dotnet.sh` gate run (full, sandbox and the hosted `.NET verification` jobs)". Point 2: "The exclusion names this one test, by its own trait or its fully qualified name. No broad pattern, folder or shared trait is used". Point 3: `b10-offline-image.yml` still runs the test in full; the early return "may stay or become a failure; the plan chooses and states why, and no assertion is loosened". Point 4: "`ValidateReport` in `scripts/dotnet-verification.proj` keeps rejecting every skipped test. Any CI shard or matrix checker is updated so it agrees with the exclusion, and a test shows the exclusion covers exactly this one test." Point 5: (b) and (c) are unchanged; a clean fresh check with "Open questions for Hari: None" approves the revision under docs/agents/factory.md "Item lifecycle" step 3 "Standing approval". As the later decision on the hosted gate's test set, it narrows decision 7242835305 point 2 for this one test only.
5. `ready-for-agent` applied by `haripraghash` at 2026-11-28T18:31:39Z (issue events). No comment names an implementing tool, so the implementer is Claude Code (docs/agents/factory.md "Item lifecycle" step 2).

The completion comment [6820687713](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/435#issuecomment-6820687713) and the handoff 7244041359 are evidence, not authority, apart from the option that decision 7244062141 adopts. No docs/blueprint.md section governs the verification script; docs/engineering/dotnet-verification.md is the owning document.

## 2. Scope

Files this pull request may change:

| File | Part | Change |
|---|---|---|
| `tests/Parchwell.LoadGen.Tests/Abrupt/B10AbruptOfflineImageTests.cs` | (a) | Line 30 only (R1) |
| `scripts/verify-dotnet.sh` | (a), (b) | The exclusion argument and help text (R2, R3); concurrent project stages and `--serial` (R6 to R14) |
| `scripts/check-dotnet-matrix.py` | (a) | The exclusion in the completeness check and the new finding (R4) |
| `scripts/tests/test_check_dotnet_matrix.py` | (a) | New cases X1 to X6 (section 7.1) |
| `scripts/test-verify-dotnet.sh` | (a), (b) | New cases E1 to E5 (section 7.2), C1 to C10 (section 7.3) and the fixture rule of section 7.5 |
| `tests/Parchwell.Verifier.Tests/Component/B10AbruptVerifyBoundaryTests.cs` | (c) | Line 10 only (R15) |
| `scripts/dotnet-test-shards.tsv` | (c) | Comment lines 6 and 7 only (R16) |
| `docs/engineering/dotnet-verification.md` | all | The sentences of R5, R14 and R17 |
| `items/435/plan-verification-speed.md` | | This plan |

A file of part (b) or (c) changes for that part only when the part is adopted under R18 or R19. A part that is not adopted leaves its changes out entirely.

Must not change: any assertion, expected value, test input, test body other than R1's line, or real delay; any other file under `tests/`, including every file under `tests/Parchwell.Verifier.Tests/Mutation/` and `tests/Parchwell.Verifier.Tests/Component/MutationExcluded/`; `scripts/dotnet-verification.proj` (decision 7244062141 point 4: `ValidateReport` keeps rejecting every skip); `.github/`, so `dotnet-verification.yml` and `b10-offline-image.yml` stay as on the base commit; `AGENTS.md`, `CLAUDE.md`, `docs/agents/`; `results/`; `scenarios/`; any `.csproj`, `Directory.*.props`, `*.sln*` or lock file; the Stryker configuration. None of the allowed files is a C5 mutation input: `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` on the base commit names none of them (it names `tests/Parchwell.LoadGen.Tests/packages.lock.json`, not the test file), and the mutation-only build removes `Component/**/*.cs` (`tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj` line 21) apart from `Component/MutationExcluded/`, which this plan does not touch.

`scripts/`, `docs/` (outside `docs/operations/`) and `tests/Parchwell.Verifier.Tests/` are protected paths (`.github/CODEOWNERS`), so Hari merges this pull request.

## 3. External contracts

1. Hosted CI calls `./scripts/verify-dotnet.sh --project <name>` with an optional `--shard <shard>` (`.github/workflows/dotnet-verification.yml` line 61). Every such call selects one test project, so its stages, their order, its `summary.json` keys that `scripts/check-dotnet-matrix.py` checks (lines 62 to 75) and its exit status are unchanged by this plan. The aggregate job's call of the checker (line 164) is unchanged.
2. The excluded test, by its fully qualified name, the string F: `Parchwell.LoadGen.Tests.Abrupt.B10AbruptOfflineImageTests.Given_BuiltImage_When_ParentChildAndSuccessorRunInContainers_Then_JournalExitAndResendsAreObserved`. It equals the `--filter-method` value of `.github/workflows/b10-offline-image.yml` line 46 and the `<type>.<method>` form of the test list stage.
3. The exclusion argument: every `dotnet test` call of a `Parchwell.LoadGen.Tests` test stage ends with the two arguments `--filter-not-method` and F, after `--report-xunit-xml --report-xunit-xml-filename results.xml`. No other `dotnet test`, `dotnet run` or `dotnet msbuild` call carries `--filter-not-method`.
4. The failure name of R1: `b10_offline_image_missing`.
5. The new aggregate checker finding: `excluded-test-run: <unit>: <F>`, one line on stderr with the checker's prefix, as every finding (`scripts/check-dotnet-matrix.py` lines 10 and 11). The success line and every other finding code are unchanged.
6. Help text of (a). Line 11 of the usage text becomes `With no options the script runs the full gate: every test project, every test but one (see the last line).` A new last line of the usage text, after `Each run writes summary.json and stage-timing.tsv to its results directory.`: `Every run leaves out the B10 offline image test; only .github/workflows/b10-offline-image.yml runs it.`
7. New option, only if (b) is adopted: `--serial`. No value form; `--serial=<anything>` is an unknown argument. Help line, inserted after the `--shard` lines of the usage text:
   `  --serial        Run the test projects one after another. Without it, a run of more than one`
   `                  test project runs them at the same time.`
8. New `summary.json` key, only if (b) is adopted: `concurrent_projects`, boolean, placed after `parchwell_build_max_cpu`. `schema_version` stays `1`, because the hosted checker reads only the keys in contract 1 and ignores others (lines 62 to 75).
9. Shard file comment, only if (c) is adopted: lines 6 and 7 become
   `# The nine Verifier classes are the xUnit collection "B10 abrupt verifier". Its tests run one at a`
   `# time and each class keeps its own fixture, so they are split across two shards by whole class.`
10. The `b10-offline-image.yml` workflow is unchanged and still requires exactly one passed offline image test (its lines 37 to 58). It does not call `scripts/verify-dotnet.sh`, so the exclusion does not reach it.

## 4. Requirements

### (a) Offline image test out of the gate

R1. WHEN `PARCHWELL_B10_OFFLINE_IMAGE` is unset or empty THEN `B10AbruptOfflineImageTests` fails through `Assert.False(string.IsNullOrEmpty(image), "b10_offline_image_missing")` in place of `if (string.IsNullOrEmpty(image)) return;` at line 30. WHEN it is set THEN every later line runs as on `main`. Why a failure and not the early return (decision 7244062141 point 3): once the gate leaves the test out, its one runner is `b10-offline-image.yml`, which sets the variable. A failure there means the workflow lost its image, which the early return would report as a pass. A failure anywhere else means the exclusion of R2 no longer matches the test's name, which the early return would hide. No assertion is loosened: the line adds one, in the form of lines 36 to 40.

R2. WHEN `run_tests` runs the test stage of `Parchwell.LoadGen.Tests`, in any tier (`all`, `fast`, `sandbox`), with or without `--project`, and with no shard, the `rest` shard or the `b10-end-to-end` shard THEN the `dotnet test` call ends with the arguments of contract 3. WHEN it runs any other project's test stage, the mutation-only or full-suite Verifier tests, or any test list stage THEN no call carries `--filter-not-method`. The test list stage of `Parchwell.LoadGen.Tests` therefore still lists F.

R3. The usage text changes as contract 6 states.

R4. In `scripts/check-dotnet-matrix.py`:
- WHEN the completeness check computes `method-not-run` findings for project `Parchwell.LoadGen.Tests` THEN F is removed from the listing first, so F missing from every unit's results gives no finding. For every other project the listing is used as on `main`. `methods-mismatch`, `method-in-two-shards` and `unlisted-test` are computed as on `main`.
- WHEN a unit of project `Parchwell.LoadGen.Tests` has a `results.xml` holding a `<test>` whose `type` and `method` give F THEN the checker reports `excluded-test-run: <unit>: <F>` (contract 5), in that unit's findings after its `shard-class-not-run` findings and before its `inventory-mismatch` finding, and exits 1.
- WHEN a unit of another project runs a test whose name equals F THEN no `excluded-test-run` finding is given.

R5. docs/engineering/dotnet-verification.md owns the rule.
- In line 50, "is the full gate: every test project and every test." becomes "is the full gate: every test project and every test but one, the B10 offline image test that the paragraph after the shard paragraph below names."
- After the paragraph at line 67, a new paragraph: "Every run of the script leaves out one test, in every tier, shard and project selection: `Parchwell.LoadGen.Tests.Abrupt.B10AbruptOfflineImageTests.Given_BuiltImage_When_ParentChildAndSuccessorRunInContainers_Then_JournalExitAndResendsAreObserved`. Each `Parchwell.LoadGen.Tests` test stage passes `--filter-not-method` with that fully qualified name after its other arguments; no other stage passes it. The test needs the LoadGen container image that only `.github/workflows/b10-offline-image.yml` builds and passes in `PARCHWELL_B10_OFFLINE_IMAGE`, and it fails when that variable is unset or empty. Hari decided the exclusion in [decision 7244062141](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/435#issuecomment-7244062141). The xUnit runner help cited above states that `-method-` does not run the test method it names by its fully qualified type and method name, and that filters of different types combine as AND. The test list stage still lists the test. The aggregate checker removes exactly this name from the `Parchwell.LoadGen.Tests` listing before it requires every listed method to run, and reports `excluded-test-run` when a job runs it. The report check still rejects every skipped test."
- At the end of the `.NET verification` bullet (line 177), the sentence: "The one test that every script run leaves out ([Tiers, partial runs and failure reporting](#tiers-partial-runs-and-failure-reporting)) is removed from the `Parchwell.LoadGen.Tests` listing before that comparison, and a job that runs it fails the check with `excluded-test-run`."
- Line 36 and line 129 are unchanged: the report check still rejects skips.

### (b) Concurrent test-project stages (only if adopted under R18)

A project group is, for one test project, the stages that `run_tests` runs for it on `main`: for LoadGen `Published LoadGen fixture` first; then `<name> tests`; for Kafka the spike evidence publication; then `<name> report` and `<name> test list`, with the same conditions that skip a later stage after a failed one.

R6. WHEN a run selects more than one test project after the scaffold inventory (no `--project`, or `--project` given for two or more projects that have tests) and `--serial` is not given THEN every selected project group starts without waiting for another, each in its own process, and `concurrent_projects` is `true`.

R7. WHEN `--serial` is given, or the run selects at most one test project THEN every stage runs in the order of `main` and `concurrent_projects` is `false`.

R8. WHEN project groups run at the same time THEN the mutation-only build and tests, the full-suite build and tests and the warning control start only after every project group has ended, in the order of `main`.

R9. WHEN project groups run at the same time THEN, after all have ended, each group's lines are appended to `stage-timing.tsv` and to `summary.json` `stages` in project order (`Parchwell.ArchitectureTests`, then the order of `unit-projects.txt`), each group's lines in its stage order. Each line keeps the stage's real elapsed seconds and UTC start and end.

R10. WHEN project groups run at the same time THEN `failed_stages`, the failed-stage list printed at the end and the exit status are those the same failures give in a serial run: project order, and the exit status of the first failed stage in that order.

R11. WHEN project groups run at the same time THEN each group's console output, the same lines a serial run prints for that group, is printed as one block per project in project order once all groups have ended. Apart from the elapsed seconds and UTC times, the whole standard output and standard error of a concurrent run equal those of a serial run of the same stub outcomes.

R12. WHEN project groups run at the same time THEN each test process sees the environment and arguments a serial run gives it: `PARCHWELL_SPIKE_EVIDENCE_DIRECTORY` only for `Parchwell.Kafka.Tests`, `PARCHWELL_B10_ABRUPT_PUBLISHED_APPHOST` only for `Parchwell.LoadGen.Tests`, and the exclusion of R2 only for `Parchwell.LoadGen.Tests`.

R13. WHEN the script receives SIGINT or SIGTERM while project groups run THEN it ends every process it started for them before it exits, and exits non-zero.

R14. docs/engineering/dotnet-verification.md "Tiers, partial runs and failure reporting" gains, after the paragraph at line 83, the paragraph: "A run of more than one test project runs the project stages, from the LoadGen fixture publication to each project's test list, for all projects at the same time. The mutation-only and full-suite Verifier stages and the warning control start after every project has finished. Stage lines, `stage-timing.tsv`, `summary.json` and the failure list keep project order, so a concurrent run reports the same stages in the same order as a serial one; the UTC start and end of each stage show the overlap. `--serial` runs the projects one after another. Hosted CI runs one project per job, so it is not affected." The `summary.json` table gains, after the `parchwell_build_max_cpu` row, the row: "| `concurrent_projects` | `true` when the project stages ran at the same time, `false` otherwise |".

### (c) B10 Verifier collections (only if adopted under R19)

Cause, from documentation: the collection `B10 abrupt verifier` is defined with `DisableParallelization = true` (`B10AbruptVerifyBoundaryTests.cs` line 10). xUnit states that "Any test which is opted out of parallelism will be guaranteed not to run in parallel against any other test", and that a collection definition with parallelism turned off opts all its tests out (source S1). `B10FinalSweepHandlerTests` is in its own implicit collection, so it cannot run while the nine classes run. R19's measurement checks this cause before any fix is kept.

R15. The collection definition at line 10 becomes `[CollectionDefinition("B10 abrupt verifier")]`. Nothing else in the Verifier tests changes. The nine classes stay in the one collection, so their tests still run one at a time against each other (S1: "tests within a single test collection will not be run in parallel against each other"), and each class keeps its own class fixture.

R16. `scripts/dotnet-test-shards.tsv` lines 6 and 7 become the text of contract 9. No data line changes, so the hosted shards keep the same classes.

R17. No other document states the collection's parallelization; none changes for (c).

### Adoption rules

R18. (b) is adopted only when trial T-b (section 7.4) gives, in each of its two pairs, a concurrent run whose wall time (`summary.json` `ended_utc` minus `started_utc`) is shorter than the paired serial run's, every run of both pairs exits 0, and no stage fails. Otherwise every (b) change is removed before the cold review, and the pull request description records the trial.

R19. (c) is adopted only when trial T-c (section 7.4) gives, in each of its two pairs: an overlap of zero seconds in the baseline run, an overlap greater than zero in the changed run, a `Parchwell.Verifier.Tests tests` stage `elapsed_s` in the changed run lower than in its paired baseline run, and exit 0 for both runs. Otherwise R15 and R16 are reverted before the cold review, and the pull request description records the trial and the overlap figures. The overlap is defined in section 7.4.

## 5. Invariants and safety rules

- Every test that runs in a gate run on `main` still runs in it, with the same assertions, except F, which decision 7244062141 leaves out. F still runs, in full, in `b10-offline-image.yml`.
- `ValidateReport` still rejects every skipped and every not-run test; `scripts/dotnet-verification.proj` does not change.
- The hosted `.NET verification` gate is unchanged apart from F: the workflow, the shard data lines, the one-project calls of contract 1, and every check of `scripts/check-dotnet-matrix.py` other than R4.
- The exclusion names F alone: no wildcard, class, namespace, folder or trait filter is added (decision 7244062141 point 2). F contains no `*`, the runner's wildcard (S3).
- A partial run can never print the full-gate pass line; the tier and project rules of `main` stay.
- No Azure access, no workflow dispatch and no change under `.github/` (AGENTS.md hard safety rules 3 and 8).
- Every figure written into the pull request or a document is measured in this work and computed by script (docs/agents/pull-requests.md rule 4; AGENTS.md hard safety rule 11). Agents commit no program output; trial figures go in the pull request description.

## 6. Deployment assumptions

None. The pull request changes no deployed container, image, chart or runtime: it changes a test, the local and hosted verification scripts and their documentation. The image that `b10-offline-image.yml` builds does not change. Execution prerequisites are in section 7.4 and the stop rule.

## 7. Test map

F is the string of contract 2.

### 7.1 Aggregate checker, `scripts/tests/test_check_dotnet_matrix.py` (Python only; runs in the hosted aggregate job, `.github/workflows/dotnet-verification.yml` line 132)

Each case starts from the module's valid fixture (`CheckerTestCase.setUp`) and changes only what the row says. L is `Parchwell.LoadGen.Tests`; M and N are `Parchwell.LoadGen.Tests.Other.M` and `Parchwell.LoadGen.Tests.Other.N`; a result `(t, m)` is a `<test>` with `type` t and `method` m, written with the module's `results_xml`.

| Case | Change | Expected |
|---|---|---|
| X1 excluded-not-run | L's `methods.json` `[F, M]`; L's results `(Parchwell.LoadGen.Tests.Other, M)` | success line, exit 0 |
| X2 excluded-run | X1 plus the result `(Parchwell.LoadGen.Tests.Abrupt.B10AbruptOfflineImageTests, Given_BuiltImage_When_ParentChildAndSuccessorRunInContainers_Then_JournalExitAndResendsAreObserved)` in L's results | exactly the finding `excluded-test-run: Parchwell.LoadGen.Tests: <F>`, exit 1 |
| X3 only-F | L's `methods.json` `[F, M, N]`; L's results hold M only | exactly `method-not-run: Parchwell.LoadGen.Tests: Parchwell.LoadGen.Tests.Other.N`, exit 1 |
| X4 other-project | Verifier's `methods.json` `[F]`; Verifier's results empty | exactly `method-not-run: Parchwell.Verifier.Tests: <F>`, exit 1 |
| X5 sharded | shard file `Parchwell.LoadGen.Tests\tb10-end-to-end\tParchwell.LoadGen.Tests.E`; L replaced by units `L--b10-end-to-end` (results `(Parchwell.LoadGen.Tests.E, M1)`) and `L--rest` (results `(Parchwell.LoadGen.Tests.Other, M)`), both with `methods.json` `[F, Parchwell.LoadGen.Tests.E.M1, M]` | success line, exit 0; then with F's result added to `L--rest`: exactly `excluded-test-run: Parchwell.LoadGen.Tests--rest: <F>`, exit 1 |
| X6 one name | reads `.github/workflows/b10-offline-image.yml` and `scripts/verify-dotnet.sh` from the repository | the workflow holds `--filter-method '<F>'` exactly once; the script holds F exactly once and holds no other `--filter-not-method` value; X1 to X5 pass with the literal F written in this test file, so the checker's exclusion, the script's argument and the workflow's test are one name |

### 7.2 Exclusion argument, `scripts/test-verify-dotnet.sh` (stub `dotnet`, no SDK, no Docker)

| Case | Input | Expected |
|---|---|---|
| E1 full | no option | the `TEST Parchwell.LoadGen.Tests` line ends with `--report-xunit-xml --report-xunit-xml-filename results.xml --filter-not-method <F>`; the whole stub log holds `--filter-not-method` exactly once (R2) |
| E2 tiers | `--tier fast`; `--tier sandbox` | as E1 for each run |
| E3 shards | `--project Parchwell.LoadGen.Tests --shard rest`; `--project Parchwell.LoadGen.Tests --shard b10-end-to-end` | the one `TEST` line ends as in E1 for each run |
| E4 other projects | `--project Parchwell.Kafka.Tests`; `--project Parchwell.Verifier.Tests` | the stub log holds no `--filter-not-method`, including the `MUTATION_TEST` and `FULL_SUITE_TEST` lines (R2) |
| E5 listing | no option | the `RUN Parchwell.LoadGen.Tests` line holds no `--filter-not-method` (R2) |
| E6 help | `--help` | output contains both lines of contract 6 |

### 7.3 Concurrency, `scripts/test-verify-dotnet.sh` (stub `dotnet`, no SDK, no Docker; only if (b) is adopted)

The stub gains, for each `test` call, start and end markers with a timestamp of at least millisecond resolution, an optional `STUB_TEST_SLEEP` in seconds, and a log of the two environment variables of R12.

| Case | Input | Expected |
|---|---|---|
| C1 overlap | no option, `STUB_TEST_SLEEP=2` | all 6 test start markers precede the first test end marker; `concurrent_projects == true` (R6) |
| C2 serial | `--serial`, `STUB_TEST_SLEEP=1` | each test end marker precedes the next start marker; `concurrent_projects == false` (R7) |
| C3 one project | `--project Parchwell.Scenarios.Tests` | `concurrent_projects == false` (R7) |
| C4 order | no option, and `--serial`, same stub | `[.stages[].label]` equal in both; output equal after removing elapsed seconds and UTC times (R9, R11) |
| C5 failures | `STUB_FAIL` for `Parchwell.Kafka.Tests` and `Parchwell.Verifier.Tests`, with and without `--serial` | `failed_stages` labels equal `["Parchwell.Kafka.Tests","Parchwell.Verifier.Tests"]` in both; exit status equal; output equal as in C4 (R10) |
| C6 later stages | no option, `STUB_TEST_SLEEP=2` | the mutation-only build call and the warning control calls are logged after every test end marker (R8) |
| C7 environment | no option, and `--serial` | `PARCHWELL_SPIKE_EVIDENCE_DIRECTORY` non-empty only in the Kafka test call; `PARCHWELL_B10_ABRUPT_PUBLISHED_APPHOST` non-empty only in the LoadGen test call; E1's expectation holds in both runs (R12) |
| C8 rejected form | `--serial=yes` | exit 2; output contains `Unknown argument: --serial=yes`; the stub log is empty |
| C9 signal | no option, `STUB_TEST_SLEEP=30`; SIGTERM to the script once 6 test start markers exist | script exits non-zero within 10 s; no process started by the stub for this case remains (R13) |
| C10 help | `--help` | output contains both lines of contract 7 |

### 7.4 Real runs and trials (real SDK and Docker, in the implementing session's workspace)

Exclusion on real runs (part (a)). On the sandbox run of A5: the `Parchwell.LoadGen.Tests` `results.xml` holds no `<test>` whose `type` is `Parchwell.LoadGen.Tests.Abrupt.B10AbruptOfflineImageTests`, its `methods.json` holds F, and its report stage passed; checked by a script over the two files. On the hosted run of A6: the aggregate check passes, and a script over the two `Parchwell.LoadGen.Tests` artifacts finds that the union of their `methods.json` minus the union of their `results.xml` methods is exactly `{F}`.

Trials, prerequisites: SDK 10.0.402, and `docker info` exits 0. Every run of a trial uses the same machine, a clean committed tree (`source_dirty` false) and `--tier sandbox`. The figures come from each run's `summary.json` and, for T-c, its Verifier `results.xml`, read by a script.

T-c, before T-b. Baseline: the head without R15. Changed: the head with R15. Command: `./scripts/verify-dotnet.sh --tier sandbox --project Parchwell.Verifier.Tests`, plus `--serial` when the head carries (b). Pair 1 runs the baseline first; pair 2 runs the changed head first. Overlap, per run: let A be the `<test>` elements whose `type` is one of the nine classes of `scripts/dotnet-test-shards.tsv` lines 9 to 17, and B those whose `type` is `Parchwell.Verifier.Tests.Component.B10FinalSweepHandlerTests`; interval A runs from the earliest `start-rtf` to the latest `finish-rtf` in A, and likewise for B; the overlap is `max(0, min(endA, endB) - max(startA, startB))` in seconds. Also record, per run, the number of `<test>` elements outside A whose `start-rtf` to `finish-rtf` intersects interval A. Adoption: R19.

T-b, on the head that carries (a) and the T-c outcome. Serial: `./scripts/verify-dotnet.sh --tier sandbox --serial`. Concurrent: `./scripts/verify-dotnet.sh --tier sandbox`. Pair 1 runs serial first; pair 2 runs concurrent first. Record per run: wall time, every stage's `elapsed_s` and exit code, `failed_stages`, `nproc`, `mem_total_kib`. Adoption: R18.

Cap (plan-check question a): T-c and T-b have exactly two pairs each, eight runs in all, and no run is repeated. A run that fails is recorded with its failed stages and is not rerun; the part it tests is not adopted. Exhaustion action for both trials, including a missing prerequisite: `record the gap and continue`. The pull request then carries (a) alone, or (a) with the part that was adopted. Estimate, 2026-11-28, basis: the one sandbox run of decision 7242835305 (sum of stages 2386 s, Verifier tests 1154 s) and the unmeasured concurrent wall time: about 4 to 5 hours for the eight runs. This is not a measurement.

### 7.5 Existing tests (standing fixture rule)

When an existing test's fixture is rejected by a new check of this plan, or an existing case of `scripts/test-verify-dotnet.sh` asserts an order of stub calls that R6 makes concurrent, the implementer does exactly one of:

- (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; for an order assertion of `scripts/test-verify-dotnet.sh` this means adding `--serial` to that case's arguments;
- (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what this plan's checks produce.

The rule never permits removing a case, loosening an assertion or changing a check. The pull request implementation notes list each change with the requirement that forces it. The cold review and Codex review check each listed change. Basis: [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2.

On the base commit no existing case is expected to need it for part (a): the existing `TEST` line assertions of `scripts/test-verify-dotnet.sh` (lines 133, 134, 177, 180 and 184) match substrings that end at `--report-xunit-xml` or check for `filter-not-trait`, `--filter-class` and `--filter-not-class`, which the appended arguments of contract 3 keep; and every existing fixture of `scripts/tests/test_check_dotnet_matrix.py` lists no F, so R4's removal changes none of their findings.

## 8. Acceptance commands

| ID | Command | Evidence |
|---|---|---|
| A1 | `python3 -m unittest discover -s scripts/tests -p test_check_dotnet_matrix.py -v` | exit 0; X1 to X6 and every existing case pass |
| A2 | `./scripts/test-verify-dotnet.sh` | exit 0; E1 to E6, and C1 to C10 when (b) is adopted, included |
| A3 | Trials T-c and T-b of section 7.4 | per run: source SHA, command, wall time, the figures listed there, exit code; the adoption result of R18 and R19; in the pull request description |
| A4 | `npm run check:docs` | each warning in a changed file fixed or explained (docs/agents/pull-requests.md rule 8) |
| A5 | `./scripts/verify-dotnet.sh --tier sandbox`, once, on the source the cold review cleared (docs/agents/pull-requests.md "Verification gates" step 3) | exit 0; recorded as a partial run without the `Tier=CGroupV2` tests and without F; the real-run exclusion check of section 7.4 |
| A6 | Hosted `.NET verification` on the final head | passes; the real-run exclusion check of section 7.4 on the two `Parchwell.LoadGen.Tests` artifacts; the mutation runtime qualification step passes |
| A7 | `git diff --name-only <base>...HEAD` | only files of section 2 |

## 9. Plan-check questions

(a) Effort that scales with a number unknown at planning time: none in (a). The trials have a fixed count of eight runs with the cap and exhaustion action of section 7.4; their duration is unknown and estimated there. Failures found by a trial are recorded, not diagnosed, so no diagnosis loop exists.

(b) Stricter than the parent: decision 7242835305 sets the "gain with no new failure" rule for (b) only. This plan applies it to (c) as well (R19), because a parallelization change without a measured gain only adds the risk of interference between tests. It reads "a gain" as a shorter run in each of two pairs, not on average, and counts a failing serial baseline as no evidence of a gain. For (a), decision 7244062141 point 3 lets the early return stay; this plan makes it a failure (R1, with the reason there), and adds the `excluded-test-run` finding (R4), which reports a gate run of F that the decision's exclusion forbids.

(c) Dependencies on code, data or behaviour neither on `main` nor in the pull request:
- xUnit's `-method-` filter and its AND combination with the class and trait filters (S3). Checked against recorded output: the planning session ran the base commit's LoadGen test assembly (built with `dotnet build tests/Parchwell.LoadGen.Tests/Parchwell.LoadGen.Tests.csproj --configuration Release -p:RestoreLockedMode=true`, SDK 10.0.402, 2026-11-28) with `-list methods/json -noColor`: with no filter the listing held 820 methods, F among them, and one method of the class; with `-method- <F>` it held 819, without F; with `-class Parchwell.LoadGen.Tests.Abrupt.B10AbruptOfflineImageTests -method- <F>` it was `[]`; with `-class- Parchwell.LoadGen.Tests.Abrupt.B10AbruptEndToEndTests -method- <F> -trait- Tier=CGroupV2` it held 817, without F and without any end-to-end method. One sample, listing only, not a test run. That the MTP option `--filter-not-method` maps to `-method-` is stated by the xUnit Microsoft Testing Platform page (S4) and checked on real test runs by A5 and A6.
- xUnit's parallelization rule (S1), checked by T-c's measured overlap before (c) is kept.
- The test list stage lists F although the test stage filters it: the listing call passes no filter (`scripts/verify-dotnet.sh` lines 420 to 423), checked by E5 and on real runs by A5 and A6.
- The stub behaviour of `scripts/test-verify-dotnet.sh`, which is in the pull request. The hosted runner's environment is unchanged and A6 checks the result.

## 10. Deferred work

1. docs/agents/pull-requests.md "Verification gates" steps 3 and 4 (lines 54 and 55 on the base commit; the hosted gate is now step 3) say the sandbox gate runs "every test except those marked with the xUnit trait `Tier=CGroupV2`" and the hosted gate "runs every test". After this pull request both also leave out F. Not on the verdict path: no scenario, result or verdict depends on the B10 offline image test, decision 7244062141 sets the gate's test set, and docs/engineering/dotnet-verification.md, which this pull request changes (R5), states the exclusion. Deferral is required, not chosen: `docs/agents/` is a governance path that this plan must not change. Responsible: Hari, or a governance pull request he directs, at any time after this one merges. Completion evidence: those two steps name the exclusion or cite the R5 paragraph. It blocks no gate.
2. Optional: one dispatch of `b10-offline-image.yml` on `main` after this pull request merges, to observe R1's line on its one runner. Not on the verdict path and not required: R1 changes only the path where the variable is unset, which that workflow never takes (its line 39 sets it), and every later line is unchanged. Responsible: the control session or Hari, after merge; hard safety rule 8 allows a dispatch against `main` only. Workload: one run, 60 minutes at most (the job's `timeout-minutes`). Exhaustion action: `record the gap and continue`. Completion evidence: the run's conclusion `success`. It blocks no gate.

## 11. Sources

Documentation tools used: WebFetch for the xUnit pages, Context7 (`/websites/xunit_net`) for the xUnit filter documentation, and the pinned runner's own help. No Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour is relied on.

- S1. xUnit.net, "Running Tests in Parallel", https://xunit.net/docs/running-tests-in-parallel, read 2026-11-28: "Any test which is opted out of parallelism will be guaranteed not to run in parallel against any other test."; "To opt all the tests from a test collection out of parallelism, create a collection definition with parallelism turned off"; "In parallel mode `collections`, tests within a single test collection will not be run in parallel against each other, but tests in different test collections will run in parallel against each other." The page is not versioned. That it describes the pinned `xunit.v3.mtp-v2` 4.0.2 is inferred from its v3 content, such as parallel mode `all`.
- S2. xUnit `XmlV2ResultWriterMessageHandler.cs` at `0c7aa4991fa340689155d52043ce88f52f2f7421`, lines 80 to 84 (`result`, `start-rtf`, `finish-rtf`), the commit docs/engineering/dotnet-verification.md links as `[xml-fields]`. Read for revision 1; used here for the T-c overlap only.
- S3. The in-process runner's help, `dotnet tests/Parchwell.LoadGen.Tests/bin/Release/net10.0/Parchwell.LoadGen.Tests.dll --help`, built from the base commit with SDK 10.0.402, read 2026-11-28: "If more than one simple filter type is specified, cross-filter type filters act as an AND operation"; `-method-`: "do not run a given test method (including the fully qualified type name; i.e., 'MyNamespace.MyClass.MyTestMethod'; wildcard '*' is supported at the beginning and/or end of the filter)", "if specified more than once, acts as an AND operation". docs/engineering/dotnet-verification.md line 67 cites the same help for the AND rule.
- S4. xUnit.net, "Microsoft Testing Platform", https://xunit.net/docs/getting-started/v3/microsoft-testing-platform, read 2026-11-28: `--filter-not-method "name"`: "Do not run a given test method". The page does not say how filters of different kinds combine; S3 does.
- Repository, on the base commit: `tests/Parchwell.LoadGen.Tests/Abrupt/B10AbruptOfflineImageTests.cs` lines 22 to 42; `scripts/verify-dotnet.sh` lines 7 to 26, 418 to 464 and 602 to 648; `scripts/check-dotnet-matrix.py` lines 10 and 11, 62 to 75, 146 to 161, 225 to 318; `scripts/tests/test_check_dotnet_matrix.py` lines 1 to 106; `scripts/test-verify-dotnet.sh` lines 17 to 85, 130 to 185 and 232 to 242; `scripts/dotnet-test-shards.tsv` lines 6 to 17; `scripts/dotnet-verification.proj` lines 42 to 57; `tests/Parchwell.Verifier.Tests/Component/B10AbruptVerifyBoundaryTests.cs` line 10; `tests/Parchwell.Verifier.Tests/Component/B10FinalSweepHandlerTests.cs` line 12; `.github/workflows/dotnet-verification.yml` lines 57 to 61, 132 and 164; `.github/workflows/b10-offline-image.yml` lines 37 to 58; `docs/engineering/dotnet-verification.md` lines 36, 50, 67, 69, 83, 129 and 177; `docs/agents/pull-requests.md` lines 54 and 55.

## 12. Open questions for Hari

None.

## 13. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope of this plan, including any change to an assertion other than R1's line, a test input or a real delay, to a file outside section 2, to `ValidateReport`, or to the hosted gate beyond R2 and R4. A trial outcome is not a reason to stop: R18 and R19 decide it. A missing trial prerequisite follows the exhaustion action of section 7.4. If A5 or A6 shows a test other than F missing, or F run, that is a contract failure of R2: the implementer stops and hands off.

## 14. Size estimate

Estimate, 2026-11-28, basis: the current lengths of the files changed (`scripts/verify-dotnet.sh` 648 lines, `scripts/test-verify-dotnet.sh` 450 lines, `scripts/check-dotnet-matrix.py` 352 lines, `scripts/tests/test_check_dotnet_matrix.py` 489 lines) and the requirement count; not measured. With both (b) and (c) adopted: about 350 to 500 changed lines in about 9 files. With neither adopted: about 100 to 160 lines in about 7 files. Size is reported, not enforced.

## Changes since revision 1

- Part (a) follows option A of decision 7244062141 instead of option B: the test is left out of every script run by `--filter-not-method` with its fully qualified name (R2, contracts 2 and 3), the aggregate checker removes that one name from the LoadGen listing and reports `excluded-test-run` (R4, contract 5), and the early return becomes the failure `b10_offline_image_missing` (R1). Revision 1's report-check exception (its R2 to R4), its regression script and XML fixtures are removed; `scripts/dotnet-verification.proj` must not change.
- New test cases X1 to X6 and E1 to E6 replace V1 to V11; the real-run check of section 7.4 replaces revision 1's skip check.
- Open question 1 is answered by decision 7244062141; "Open questions for Hari" states `None`.
- New section 10 "Deferred work" for the governance wording of docs/agents/pull-requests.md and an optional post-merge dispatch.
- Requirements of (b) and (c) are renumbered (R5 to R18 become R6 to R19) with unchanged text, except that R12 also keeps the exclusion to LoadGen and C7 checks it. The base commit moves to `3a69de5db66e914a45767a73a8a2fb3b3c24dad2`; no file this plan changes differs between the two base commits.
