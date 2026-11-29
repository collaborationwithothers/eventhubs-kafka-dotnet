# Producer registration tests under load: contract-grade plan

Revision: r2. Base commit: `fa38b1caa7d9cd64ff6fdbb9d7f38d39e9ecd465` on `main`. The planning session read the code and took the reproduction of section 3 at `94c40bdaf7e255c500f2297f03b35fed03bc0030`; `git diff --quiet 94c40bda fa38b1ca -- tests/Parchwell.LoadGen.Tests src/Parchwell.LoadGen charts/parchwell/values.yaml tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py scripts/verify-dotnet.sh` exits 0, so every path this plan changes or cites is the same at both commits.

One pull request makes two tests of `tests/Parchwell.LoadGen.Tests/Host/ProducerRegistrationTests.cs` independent of process speed. A reproduction under CPU load shows the cause: the tests give the worker a 100 ms cleanup budget on the real clock, and when the worker's evidence read-back takes longer than that, the run fails before the step the test checks. The fix changes only test code: the two tests run with a test clock under which no worker finalisation deadline fires, and with 10-second budgets for the deadlines that clock does not control; no assertion is loosened or removed.

## 1. Goal and authority

Goal: `Given_NormalPublicationFails_When_WorkerPublishesDiagnostics_Then_RunFailureAndNoCompletionArePreserved` still proves what the issue names (when normal publication fails, the worker's diagnostics publication preserves the run failure and writes no completion) and passes whatever the CPU load. The same holds for its sibling `Given_RegistrationSuccess_When_ConstructingProducer_Then_RegistrationAlreadyCompleted`, which fails under the same load for the same reason (section 3).

Authority, in creation order:

1. The body of issue #633 (Evidence, Acceptance, Out of scope), labelled `ready-for-agent` by `haripraghash` at 2026-11-29T06:34:11Z (issue events).

At this revision the issue has no comments: no decision, no approval and no implementing-tool comment (`python3 scripts/decision-log.py --issue 633`, 2026-11-29: "No decision or approval comments", exit 0). Under docs/agents/factory.md "Item lifecycle" step 2 the implementing tool is Claude Code. There is no item plan and no parent plan: this is a test-fix issue, and the issue body is the specification. The plan is written under "Item lifecycle" step 3 "Standing approval".

Scope choice, under docs/agents/factory.md "Outcome responsibility" "Act or ask": the issue names one test. The reproduction found the same cause, at the same deadline, in the sibling test of the same class (section 3). The issue exists so that a later measured trial of concurrent verification stages can be adopted ("Out of scope"); a second failing test with the same cause would block that trial again. Fixing the sibling is a reversible change in the same file, inside the issue's purpose, with no tradeoff that needs Hari. The other tests of the class did not fail under the same load (section 3) and are not changed.

## 2. Scope

The pull request is named "Producer registration tests under load". Its branch is `claude/633-producer-registration-load`.

Files allowed to change:

| File | Protected | Change |
|---|---|---|
| `tests/Parchwell.LoadGen.Tests/Host/ProducerRegistrationTests.cs` | no (no entry in `.github/CODEOWNERS` matches it) | R1 to R6 |

Paths that must not change: everything under `src/`; every other file under `tests/`, including `tests/Parchwell.LoadGen.Tests/Host/LoadGenHostProcessTests.cs` (whose `CreateInputs` the class reads); `charts/**`; `scripts/**`; `.github/**`; `docs/**`; `results/**`; every `scenarios/*/expected.yaml`; AGENTS.md and CLAUDE.md. Inside the allowed file: the test methods `Given_RegistrationFailure_When_StartingWorker_Then_ConstructsNoProducerAndWritesNoCompletion` and `Given_FinalisationDeadlineExpires_When_WorkerReturnsFailedResult_Then_AttemptsDiagnostics`, and their inputs, do not change.

Out of scope, as the issue sets: adopting concurrent stages in `scripts/verify-dotnet.sh`. Also out of scope: any change to production timeouts or to `LoadGenWorker`, `RunExecutor`, `RunEvidenceSession` or `LocalLedgerStore`, because the cause is the test's fixture (section 3, last point).

The file is not protected, so the merge follows AGENTS.md GOVERNANCE "Merge rule" for an agent merge.

## 3. Cause, from evidence

The recorded failure. The issue's evidence gives the failing test and its duration, 0.201 s, but not its assertion or message, and the trial's `results.xml` is not committed (agents commit no program output; the `-wip` branch `claude/435-verification-speed-wip` at `28f09a26f09c2a1abc72284ce15466acb4e21c89` holds no result file). So the cause was found by reproduction.

Reproduction, by the planning session on 2026-11-29, at `94c40bdaf7e255c500f2297f03b35fed03bc0030`, in a cloud container with `nproc` 4 and 15 GiB of memory (`free -g`), idle apart from the load below:

- Build: `dotnet build tests/Parchwell.LoadGen.Tests/Parchwell.LoadGen.Tests.csproj -c Release`.
- Idle: `dotnet test --project tests/Parchwell.LoadGen.Tests/Parchwell.LoadGen.Tests.csproj --configuration Release --no-build -- --filter-class Parchwell.LoadGen.Tests.Host.ProducerRegistrationTests` passed 14 of 14, in 2.751 s.
- Load: 12 background shell busy loops (`(while :; do :; done) &`), then sequential fresh `dotnet test ... --no-build -- --filter-method <full method name> --report-xunit-xml` runs; results read from each `results.xml` by a script.
- `Given_NormalPublicationFails_...`: failed 14 of 20 runs. Every failure was the assertion at line 117 (`Assert.True(lifecycle.DiagnosticsResult is { ExitCode: 0 }, ...)`), with the message's diagnostics part exactly `evidence_readback_failed:OperationCanceledException;request_evidence_unsupported;broker_lifecycle_inventory_unproven`.
- `Given_RegistrationSuccess_...`: failed 5 of 10 runs, each at line 70 (`Assert.Equal(0, exitCode)`, actual 1); each failing run's log holds `evidence_readback_failed:OperationCanceledException`.
- The whole class, 10 runs under the same load: `Given_NormalPublicationFails_...` failed 8 of 10 with the same message; the other 13 cases passed every run (130 of 130), `Given_RegistrationSuccess_...` included. Inferred, not measured: the success test passes in a class run because another test has already compiled the read-back code by then.

Mechanism, from the source at the base commit:

- `CreateHost` sets `LoadGen__CleanupTimeout` to `00:00:00.100` (test line 222) for every test of the class. The other budgets keep the values of `LoadGenHostProcessTests.CreateInputs` (`LoadGenHostProcessTests.cs` lines 270 to 272: producer drain, ledger drain, evidence completion and statistics completion 1 s; `CreateHost` line 223 sets the upload timeout to 1 s). Neither test injects a clock, so `TimeProvider` is the host's default system clock.
- `RunExecutor` reads the persisted evidence back under `new CancellationTokenSource(options.CleanupTimeout, clock)` (`src/Parchwell.LoadGen/Run/Execution/RunExecutor.cs` line 461). The countdown starts in the constructor (S1). When the read-back takes 100 ms or more, `ValidatePersistedAsync` throws, the executor adds `evidence_readback_failed:OperationCanceledException` (line 473) and returns exit code 1 (line 540).
- In `Given_NormalPublicationFails_...`, `LoadGenWorker` then throws `worker_run_incomplete` (`LoadGenWorker.cs` line 180) before normal publication, and publishes diagnostics with that failed result (line 198), so line 117 of the test fails. In `Given_RegistrationSuccess_...` the worker's exit code is 1, so line 70 fails.
- The same 100 ms budget, on the real clock, also bounds producer disposal (`RunExecutor.cs` line 431), ledger read-back (line 497), manifest save (line 528), worker session cleanup (`LoadGenWorker.cs` line 165), registration (line 140) and, in `Program.RunAsync`, which the success test calls, the host stop (`src/Parchwell.LoadGen/Program.cs` lines 129 to 133). The reproduction saw only the evidence read-back expire; the fix covers all of them.
- Consistent with the recorded failure, inferred: that run lasted 0.201 s, and every budget on the path other than the 100 ms cleanup budget is at least 1 s, so no other budget could have expired in that time on the real clock. Whether the recorded failure was the evidence read-back or another 100 ms deadline is not established; the fix removes every one of them from both tests.
- A test defect, not a production defect. Production sets `CleanupTimeout: 00:00:10` and `LedgerDrainTimeout: 00:00:10` (`charts/parchwell/values.yaml` lines 42 and 38); the 100 ms value exists only in this test class. The issue's last acceptance point (report a production defect before any production change) is therefore not engaged.
- Why the other tests are left alone. The registration-failure theory's `timeout` case relies on the 100 ms registration deadline firing (`RecordingLifecycle.RegisterAsync` waits forever, test line 360); its other cases fail before the run. The finalisation-deadline theory expects exit code 1 and already uses `WorkerDeadlineTimeProvider`, under which every finalisation deadline but the selected one never fires (test lines 490 and 494 to 496). Both passed every run under load.

Prototype, by the planning session, not committed: the design of section 4 applied in a scratch worktree at `94c40bda` (one file, 30 lines added and 8 removed by `git diff --stat`) built with no warning, passed the whole class idle (14 of 14), and passed 20 of 20 runs of each of the two tests under the same 12-loop load. An earlier prototype in which the "no selection" clock matched timers with no operation tag fired the success test's process watchdog at once (`loadgen_process_lifetime_watchdog_expired`, exit code 124); R1's "never fires" wording rules that out.

## 4. Design

Two changes to the two tests' fixture, nothing else:

1. A clock that never fires a finalisation deadline. `WorkerDeadlineTimeProvider` gains a mode with no selected operation. In that mode every timer created inside one of the eight worker finalisation operations with a finite due time returns a timer that never fires, as the class already does for the non-selected operations (test line 490, which also covers timers with an infinite due time), and every other timer goes to `TimeProvider.System`. The worker reads the operation from the current activity's `operation` tag (test line 460), which `LoadGenTelemetry.Begin` sets (`src/Parchwell.LoadGen/Run/Execution/LoadGenTelemetry.cs`) and which exists only while a listener samples the `Parchwell.Workers` source (S3). This removes the reproduced cause by construction: the evidence read-back, ledger read-back, manifest save, producer disposal, ledger drain, statistics completion and evidence completion deadlines can no longer expire.
2. Ten-second budgets for the deadlines that clock does not control: the worker session cleanup and registration deadlines (created inside the `run` and `registration` operations), the upload deadline, the ledger store's own drain deadline (`new CancellationTokenSource(options.DrainTimeout)` with no clock, `src/Parchwell.LoadGen/Run/Ledger/LocalLedgerStore.cs` line 68), the producer drain loop's elapsed-time check (`RunExecutor.cs` line 304), and the success test's host-stop deadline (`Program.cs` line 130). 10 s is the production `CleanupTimeout` (`charts/parchwell/values.yaml` line 42), 49.8 times the recorded failing run's 0.201 s (computed by script).

What the tests prove is unchanged: the clock and budgets bound steps the tests expect to succeed, and every assertion stays. One assertion is added to `Given_NormalPublicationFails_...`: the publisher was called exactly once. Without it, a slow session cleanup that throws before publication would still satisfy every existing assertion while skipping the path the test is named for (`LoadGenWorker.cs` lines 165 to 174 throw before line 186).

Residual dependence on real time, stated so no reader takes the tests as proof against any delay: a step the tests expect to succeed would have to stall for 10 s or more, or a scheduled send would have to start more than 5 s late (LoadGen__MaxScheduleLateness 00:00:05, test line 221; RunExecutor.cs lines 153 to 156 stop admission and line 518 then leaves the bookkeeping incomplete); and in the success test, the process watchdog (`Program.cs` lines 95 to 109, `ProcessLifetimeTimeout` 15 s from test line 219) ends the test process with exit code 124 if the whole run takes 15 s or more. None is changed; under the reproduction load the longest run of either test in the prototype took 2.67 s (`results.xml` `time`).

Rejected alternatives:

- Raising `CleanupTimeout` alone. It narrows the race at the reproduced deadline but leaves it, and leaves the 1 s budgets.
- Changing the shared default in `CreateHost` for every test. The registration `timeout` case relies on the 100 ms deadline firing, and a longer value would make it wait that long.
- Changing production deadlines or injecting a clock into `LocalLedgerStore`. Production is not defective (section 3), and the issue requires a report to Hari before any production change.

## 5. External contracts

This pull request changes no wire format, failure name, stage name, configuration key, CLI flag, Kafka client setting, verifier predicate or production code. It uses the existing configuration keys `LoadGen__CleanupTimeout`, `LoadGen__ProducerDrainTimeout`, `LoadGen__LedgerDrainTimeout`, `LoadGen__StatisticsCompletionTimeout`, `LoadGen__EvidenceCompletionTimeout` and `LoadGen__UploadTimeout` (`src/Parchwell.LoadGen/Run/Input/LoadGenHostOptions.cs` lines 50 to 55) as test inputs, with the value `00:00:10`, which `LoadGenHostOptions.Validate` accepts (positive and finite, lines 138 to 143 and 159 to 162).

It is not a mutation input: at the base commit `input_maps` (`tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` lines 523 to 547) selects from `tests/Parchwell.LoadGen.Tests` only `packages.lock.json`, through its lock-file pattern (line 535); the planning session ran it on `HEAD` at `94c40bda` and found no other LoadGen test path. So `c5-runtime-qualification.json` does not change and no mutation acceptance run is needed (docs/agents/factory.md "Evidence pack"). The hosted `.NET verification` check decides this on the pull request.

## 6. Requirements

R1. WHEN `WorkerDeadlineTimeProvider` is created with no selected operation THEN `CreateTimer` never invokes the callback of any timer, returns a timer that never fires for every finite-due-time timer whose current activity's `operation` tag is one of `producer_drain`, `ledger_drain`, `statistics_completion`, `producer_dispose`, `evidence_completion`, `evidence_readback`, `ledger_readback` or `manifest_save`, passes every other timer (including a timer with no current activity or no `operation` tag) to `TimeProvider.System` unchanged, and `ExpiredOperations` stays empty. WHEN it is created with one of the eight selections of test lines 471 to 482 THEN it behaves exactly as at the base commit, and an unknown selection still throws `InvalidOperationException("worker_deadline_operation_unknown")`.

R2. WHEN a test asks `CreateHost` for load-independent budgets THEN the host's inputs hold `00:00:10` for each of the six keys of section 5, after the values `CreateHost` sets at test lines 219 to 223 and before `SyncNativeMonitoring`. WHEN a test does not ask THEN every input is as at the base commit (`LoadGen__CleanupTimeout` `00:00:00.100`, `LoadGen__UploadTimeout` `00:00:01`, the other four from `CreateInputs`). How the test asks is the implementer's choice.

R3. WHEN `Given_NormalPublicationFails_...` runs THEN its host uses the R1 clock with no selected operation and the R2 budgets; its run id, listener, lifecycle and publisher inputs are as at the base commit; every assertion at test lines 112 to 120 is kept with its text; and one assertion is added: the publisher's `PublishAsync` was called exactly once (expected literal `1`).

R4. WHEN `AvailablePublisher.PublishAsync` is called THEN it counts the call first, before `cancellationToken.ThrowIfCancellationRequested()`, and otherwise behaves as at the base commit (test lines 387 to 394). The count is readable by the test that holds the publisher.

R5. WHEN `Given_RegistrationSuccess_...` runs THEN, for the whole test, an `ActivityListener` with `ShouldListenTo` true only for the source named `Parchwell.Workers` and `ActivitySamplingResult.AllData` for both sampling callbacks is registered with `ActivitySource.AddActivityListener` and disposed at the end of the test; its host uses the R1 clock with no selected operation and the R2 budgets; and every assertion at test lines 63 and 70 to 74 is kept with its text. The listener records nothing.

R6. WHEN the pull request merges THEN `Given_RegistrationFailure_...` and `Given_FinalisationDeadlineExpires_...` keep their test bodies, inline data and inputs as at the base commit, every existing assertion in the file is kept with its text, and no test is added, removed or renamed. Comments that the change makes false are corrected ([Code comments](../../docs/engineering/code-comments.md) "Review"); a comment on the no-selection mode, if added, states R1 truthfully.

R7. WHEN the head commit that holds R1 to R6 exists THEN the implementer runs the load comparison of section 7 on the base commit and on that head commit, and records its counts in the pull request description. Every head run must pass.

R8. WHEN R7 has passed THEN the implementer runs the concurrent-stage approximation of section 7 once on the head commit and records it in the pull request description. Both tests must pass in it.

R9. WHEN any of R1 to R8 cannot be met without changing a file outside section 2, a production file, an existing assertion or an input that R6 freezes THEN the implementer stops under section 15.

## 7. Test map

| Req | Test | Inputs | Expected, literal |
|---|---|---|---|
| R1, R2, R3, R4 | `Given_NormalPublicationFails_When_WorkerPublishesDiagnostics_Then_RunFailureAndNoCompletionArePreserved` (Fact) | `RecordingLifecycle("success", diagnosticsFails: true)`; publisher failing with `IOException("synthetic_normal_publication_failure")`; run id `registration-` plus 16 hex digits; R1 clock with no selection; R2 budgets | worker `ExitCode` 1; producer factory called; `DiagnosticsAttempts` 1; `CompletionAttempts` 0; diagnostics activities exactly `[ActivityStatusCode.Error]`; `DiagnosticsResult` not null with `ExitCode` 0; `manifest.json` exists; publisher calls 1. Passes idle, in every head run of the load comparison and in the concurrent approximation. |
| R1, R2, R5 | `Given_RegistrationSuccess_When_ConstructingProducer_Then_RegistrationAlreadyCompleted` (Fact) | `RecordingLifecycle("success")`; registration-complete check before producer construction; listener of R5; R1 clock with no selection; R2 budgets; `Program.RunAsync` with a `StringWriter` | exit code 0; `RegistrationResult` `"success"`; producer factory called; `CompletionAttempts` 1; completion output `""`. Passes idle, in every head run of the load comparison and in the concurrent approximation. |
| R1, R6 | `Given_FinalisationDeadlineExpires_When_WorkerReturnsFailedResult_Then_AttemptsDiagnostics` (Theory, 8 rows, unchanged) | as at the base commit | as at the base commit: `ExpiredOperations` exactly `[operation]`, exit code 1, the expected diagnostic per row; all 8 rows pass. |
| R6 | `Given_RegistrationFailure_When_StartingWorker_Then_ConstructsNoProducerAndWritesNoCompletion` (Theory, 4 rows, unchanged) | as at the base commit, including the 100 ms registration deadline | as at the base commit; all 4 rows pass. |

Boundaries: R1's boundary is the operation set. The eight finalisation operations get a never-firing timer; a timer with no operation tag (the process watchdog and the host-stop deadline) or with another operation tag (the scheduling delays and the session cleanup and upload deadlines, tagged run, and the registration deadline, tagged registration) still runs on the system clock, which the success test exercises through its watchdog and host stop and which the earlier failed prototype in section 3 shows matters. The selected-operation boundary is exercised by the 8 unchanged theory rows. R2's boundary is that only the two tests that ask get the 10 s budgets; the registration `timeout` row still needs its 100 ms deadline to fire and still passes. No new test is added: the issue asks for the existing test to be made deterministic.

Load comparison (R7). Machine: the implementer's Linux workspace; record `nproc` and the date. For each of the two commits, in a separate checkout (`git worktree add --detach <path> <commit>`, outside the repository), build with `dotnet build tests/Parchwell.LoadGen.Tests/Parchwell.LoadGen.Tests.csproj --configuration Release`. Start 3 times `nproc` background busy loops (`sh -c 'while :; do :; done' &`; 12 on a 4-core machine, as in section 3), run each of the two tests 20 times, each run a fresh process: `dotnet test --project tests/Parchwell.LoadGen.Tests/Parchwell.LoadGen.Tests.csproj --configuration Release --no-build --results-directory <dir> -- --filter-method Parchwell.LoadGen.Tests.Host.ProducerRegistrationTests.<method> --report-xunit-xml --report-xunit-xml-filename results.xml`, then stop the loops. Count passes and failures, and each failure's first message line, from the `results.xml` files by a script. Expected: on the head commit, 20 of 20 passes for each test. On the base commit the counts are recorded, not required; section 3's 14 of 20 and 5 of 10 are the planning session's sample. Caps, policy values and not measurements: 80 runs, each run at most 120 s, and 1800 s for the whole comparison. Exhaustion action: `record the gap and continue`, recording the runs completed; a head failure is a stop under section 15, not a gap.

Concurrent-stage approximation (R8). On the head checkout of R7, with `docker info` exiting 0: `dotnet build Parchwell.slnx --configuration Release`, then start at the same moment, each in its own process and results directory, the test command of `scripts/verify-dotnet.sh` lines 443 to 447 for each of `Parchwell.ArchitectureTests`, `Parchwell.Enrichment.Tests`, `Parchwell.Kafka.Tests`, `Parchwell.LoadGen.Tests`, `Parchwell.Scenarios.Tests` and `Parchwell.Verifier.Tests`, with `--filter-not-trait Tier=CGroupV2` (the sandbox tier, line 77), and wait for all. This approximates the issue's concurrent stages; it is not the #435 trial's procedure, which is not on any branch (the `-wip` branch's `scripts/verify-dotnet.sh` has no concurrent stage). Record each project's exit code and wall time, and from the LoadGen `results.xml` by a script the result of every `ProducerRegistrationTests` case. Expected: all 14 `ProducerRegistrationTests` cases pass. A failure in another test is recorded in the pull request description and not fixed (out of scope; open a follow-up issue only if none tracks it). Cap, a policy value: one run, 2700 s. Exhaustion action, including Docker unavailable: `record the gap and continue`. A `ProducerRegistrationTests` failure is a stop under section 15.

Standing fixture rule (modelled on [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2): when an existing test's fixture is rejected by a check this plan adds or changes, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it, and the cold review and Codex review check each listed change. This plan adds no production check; its only fixture changes are R1 to R5.

## 8. Invariants and safety rules

- No existing assertion in the test file is changed, loosened, deleted or skipped (AGENTS.md "Code Review Rules"; the issue's third acceptance point). One assertion is added (R3).
- No file under `src/` changes, so no production deadline, failure name or diagnostic changes.
- No workflow dispatch, Azure access or infrastructure step. Hard safety rules 1 to 3, 5, 6 and 8 are not engaged.
- No number is stated in the pull request that was not measured, except estimates labelled as such (hard safety rule 11). The reproduction counts are one sample each, not a failure rate.

## 9. Sources

Documentation tool: the Microsoft Learn MCP server (`microsoft_docs_fetch`, `microsoft_docs_search`), read 2026-11-29. No Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour is relied on.

- S1. [CancellationTokenSource constructors](https://learn.microsoft.com/dotnet/api/system.threading.cancellationtokensource.-ctor?view=net-10.0), `CancellationTokenSource(TimeSpan, TimeProvider)`: `timeProvider` is "The TimeProvider with which to interpret the delay", and "The countdown for the delay starts during the call to the constructor." Inferred, not stated by the page: the constructor creates its timer through `TimeProvider.CreateTimer`. The unchanged finalisation-deadline theory depends on the same inference and passes on `main` (section 3, idle class run 14 of 14).
- S2. [Activity.Current](https://learn.microsoft.com/dotnet/api/system.diagnostics.activity.current?view=net-10.0): "Gets or sets the current operation (Activity) for the current thread. This flows across async calls."
- S3. [ActivitySource.StartActivity](https://learn.microsoft.com/dotnet/api/system.diagnostics.activitysource.startactivity?view=net-11.0), `StartActivity(String, ActivityKind)`, Returns: "The created activity object, if it had active listeners, or `null` if it has no event listeners."
- Repository, at the base commit: `tests/Parchwell.LoadGen.Tests/Host/ProducerRegistrationTests.cs` lines 57 to 126, 209 to 224, 347 to 395 and 447 to 497; `tests/Parchwell.LoadGen.Tests/Host/LoadGenHostProcessTests.cs` lines 249 to 293; `src/Parchwell.LoadGen/Run/Execution/LoadGenWorker.cs` lines 139 to 211; `src/Parchwell.LoadGen/Run/Execution/RunExecutor.cs` lines 299 to 320, 350 to 369, 425 to 475, 491 to 541 and 572 to 589; `src/Parchwell.LoadGen/Run/Execution/LoadGenTelemetry.cs` (`OperationScope`); `src/Parchwell.LoadGen/Run/Evidence/RunEvidenceSession.cs` lines 330 to 354 and 377 to 407; `src/Parchwell.LoadGen/Run/Ledger/LocalLedgerStore.cs` line 68; `src/Parchwell.LoadGen/Program.cs` lines 95 to 139; `src/Parchwell.LoadGen/Run/Input/LoadGenHostOptions.cs` lines 49 to 56 and 138 to 162; `charts/parchwell/values.yaml` lines 37 to 43; `scripts/verify-dotnet.sh` lines 77 and 443 to 447; `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` lines 523 to 547; `.github/CODEOWNERS`.
- Evidence: issue #633 body, "Evidence"; the planning session's reproduction and prototype of section 3 (not committed; their commands are in section 3 and section 7).

## 10. Estimates

- Suite time. Estimate, 2026-11-29, basis: the change adds one counter and one listener and changes no delay that a passing run waits for; the budgets bound steps that finish well inside them. No measurable change expected against the idle class run of 2.751 s at the base commit (section 3). Not measured on the head; R7 and R8 record head timings.
- Load comparison time. Estimate, 2026-11-29, basis: section 3's loaded runs took about 7.6 s per fresh process (151.0 s for 20 runs, from log timestamps, computed by script): about 10 minutes for 80 runs, plus two builds of about 1 minute each.
- Concurrent approximation time. Estimate, 2026-11-29, basis: the issue's concurrent sandbox runs of 863 s and 847 s, which also built the solution: about 15 minutes.
- Size. Estimate, 2026-11-29, basis: the prototype of section 3. One pull request, 1 file, about 30 lines added and 8 removed. Size is reported, not enforced.

## 11. Deferred work

- D1. A measured trial of concurrent verification stages. Evidence: the issue's "Out of scope" sets that adopting concurrent stages "needs its own measured trial after this fix". On the verdict path: no; it changes local verification time only. Why deferral is permitted: the issue excludes it, and R8 already checks this fix under an approximation of that load. Responsible: a session that Hari directs on the issue that tracks verification speed. Stage: after this pull request merges. Completion evidence: that trial's record. Gate it blocks: adoption of concurrent stages only.
- D2. The success test's process watchdog (section 4, residual). Evidence: `Program.cs` lines 95 to 109 exit the test process with code 124 when a run takes 15 s or more. On the verdict path: no. Optional; no session is assigned, and nothing is blocked. Changing it would change an input the test shares with the production watchdog path and is not needed: the longest loaded run in the prototype took 2.67 s.

## 12. Acceptance commands

| # | Command | Evidence it must produce |
|---|---|---|
| A1 | `./scripts/verify-dotnet.sh --tier fast --project Parchwell.LoadGen.Tests` while the change moves (docs/agents/pull-requests.md "Verification gates" step 1; a partial run) | Exit 0; all 14 `ProducerRegistrationTests` cases pass. |
| A2 | `git diff --name-only origin/main...HEAD` | Exactly `tests/Parchwell.LoadGen.Tests/Host/ProducerRegistrationTests.cs`. |
| A3 | `git diff -U0 origin/main...HEAD -- tests/Parchwell.LoadGen.Tests/Host/ProducerRegistrationTests.cs \| grep -E '^-.*Assert\.'` | No output: no existing assertion line is removed or changed. One added line holds the R3 assertion. |
| A4 | The load comparison of section 7 (R7) | Base and head counts per test, `nproc`, date and command in the pull request description; head 20 of 20 for each test, or the gap recorded. |
| A5 | The concurrent-stage approximation of section 7 (R8) | Per-project exit codes and walls, and all 14 `ProducerRegistrationTests` cases passed, in the pull request description; or the gap recorded. |
| A6 | Cold review under docs/agents/pull-requests.md rule 8, then `./scripts/verify-dotnet.sh --tier sandbox` once on the cleared source (gate step 3; a partial run excluding `Tier=CGroupV2`) | Clean review round recorded; exit 0. |
| A7 | Hosted `.NET verification` on the final head (gate step 4) and Codex review | Pass; recorded in the pull request description. |

The pull request description records the section 3 evidence (the reproduction counts and the failure message) and the A4 base counts, as docs/agents/pull-requests.md rule 8 asks for facts that affect a decision, so the issue's first acceptance point is met in the pull request.

## 13. Plan-check questions

(a) Steps whose effort scales with a number unknown at planning time: none uncapped. The load comparison is fixed at 2 builds and 80 runs, capped at 120 s per run and 1800 s in all; exhaustion: `record the gap and continue`. The concurrent approximation is one run, capped at 2700 s; exhaustion: `record the gap and continue`. A failure of a changed test in either is a stop, not a cap.

(b) Where the plan is stricter than its parent: there is no parent plan. Against the issue body, the plan also fixes the sibling success test (section 1, scope choice), adds one assertion that the publisher was called (section 4), pins the clock's no-selection behaviour so a timer with no operation tag is never fired (R1), and adds a bounded pre-fix and post-fix load comparison and a concurrent approximation (R7, R8).

(c) Tests or checks that depend on code, data or behaviour neither on `main` nor in the pull request: the .NET 10 runtime's timer-based cancellation (S1, with the inferred `CreateTimer` path, which the unchanged theory already depends on), activity flow and sampling (S2, S3); the issue's recorded trial figures, which come from the #435 session's report and were not read by this session; and the planning session's reproduction and prototype, recorded in section 3 and repeated by R7. No deployment assumption about a container, image, chart or cluster runtime: the change runs only in test processes.

## 14. Open questions for Hari

None.

## 15. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope: for example when a production file would have to change, when an existing assertion or an input that R6 freezes would have to change, when a file outside section 2 would have to change, when any head run of the load comparison fails, or when a `ProducerRegistrationTests` case fails in the concurrent approximation, because that would mean the cause in section 3 is incomplete.
