# Issue 798 contract-grade plan: release-wait gate

Revision: r2. Base commit: `f302391cf3ee02c61292ab29344d8e6695ab578b` (`main` on 2026-12-06).

The recurring failure is a race in the test fixture, not in the producer. The fixture's report pump jumps the test clock to the 120 s release time as soon as it sees the `cut` frame, and then keeps adding 10 ms per loop. When the producer runs on another thread and has not yet read the clock, it reads a time past the release and stops with `b10_abrupt_control_incomplete`. This plan makes the pump wait until the producer has registered its release wait before it jumps, and adds a regression that fails on the current code and passes with the fix.

The pull request changes only two files under `tests/Parchwell.LoadGen.Tests/Abrupt/`. No path matches a pattern of the "Required reviewers" row of docs/agents/factory-implementation.md "Ruleset". No project file, no `Parchwell.Verifier*` path, no file under `src/` and no other Hari-only path is touched.

## Changes in r2

r2 applies blocking findings B1, B2 and B3 of plan check [7466321852](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/798#issuecomment-7466321852), each marked `apply in revision`, with the literal text that check gives. None is design-changing under docs/agents/factory.md "Item lifecycle" step 1: each corrects a statement of fact or a citation, and no requirement, scope, contract, gate or open question changes.

- B1 (section 7, T2): no existing test exercises R3; the WarmLeader citation is lines 138 to 148.
- B2 (sections 4 and 10): the `Lifecycle verification` load generator host check also runs `B10AbruptWireProducerTests`, with a 120 s bound; added as a runner and a route.
- B3 (section 7, T1 step 3): the release wait's due time is at most 119.8 s.

## 1. Goal and authority

Goal: issue 798 scope items 1 to 3. Explain the recurrence from source and the recorded diagnostics (section 2), fix the race in the fixture without loosening, deleting or skipping an assertion (R1 to R3), and add a regression that fails against the current code and passes with the fix (T1).

Authority, in creation order:

- The issue body of #798 (author `haripraghash-bot`, MEMBER, `updated_at` 2026-12-06T22:15:17Z as read by `scripts/issue-context.py catchup --role planning` on 2026-12-06).
- [Approval 7461972340](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/798#issuecomment-7461972340), point 1: the diagnostics plan was approved as diagnostics only, and issue scope items 2 and 3 "stay open on this issue for a later plan once a recurrence prints its diagnostics". This plan is that later plan. Points 2 and 3 applied to that plan's pull request (#804, merged) and do not bind this plan.
- `scripts/decision-log.py --issue 798`, exit 0, prints that approval as the only decision or approval comment.
- `ready-for-agent` was applied by `haripraghash` at 2026-12-06T17:13:32Z with no later `unlabeled` event (the earlier plan checks read the issue events; this session's catch-up found no change). No comment names an implementing tool, so the implementing tool is Claude Code (docs/agents/factory.md "Item lifecycle" step 2).
- Not authority, read as continuation: the `## Control action` [7465972546](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/798#issuecomment-7465972546), which reports the recurrence and started this planning session.

Approval route (a statement, not a decision): this plan adds no open question and changes no scenario, so whether it is reserved to Hari is for the control session to judge under docs/agents/factory.md "Control session" "Plan approval". It does not depart from the issue body: it delivers scope items 2 and 3, which approval 7461972340 left open.

## 2. Findings

### 2.1 The recorded recurrence

Merge-group run [47701795848](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/47701795848), job 146247332647, `.NET tests (Parchwell.LoadGen.Tests--rest)`, log line 285 (fetched with `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/jobs/146247332647/logs` on 2026-12-06). The diagnostics of #804 printed:

- `return_value` 3, `no_kill.reason` `b10_abrupt_control_incomplete`, `cross_restart_admitted` false, `exits` `[]`.
- `first_chance`: three `System.IO.InvalidDataException` `b10_abrupt_control_incomplete`, each from `B10AbruptProducer.WaitForReleaseAsync`, `B10AbruptProducer.cs` line 512, facts `remaining_milliseconds` -10 and `arm` 1.
- Frames 1 to 20 end with `prepared` (17), `accepted` (18), `cut` (19) at `21:09:16.5456378` and `no_kill` (20) at `21:11:16.5756408`. The gap is 120.030003 s (computed by script: `python3 -c "print(16.5756408-16.5456378)"` printed `0.030002999999997115`, plus 120 s).

### 2.2 Cause, from source at the base commit

1. `arm` 1 is the control arm, so the throw is the line 512 branch `remaining < TimeSpan.Zero` with `successor` false (`src/Parchwell.LoadGen/Run/Abrupt/B10AbruptProducer.cs` lines 508 to 513). `remaining` is `release - clock.GetUtcNow()` (line 511), and `release` is the `cut` frame's `release_utc` (lines 149 to 154), which the journal sets to the cut's own time plus 120 s (`src/Parchwell.LoadGen/Run/Abrupt/B10AbruptJournal.cs` lines 55 to 60). So between writing the cut and line 511, the producer's clock moved 120.010 s.
2. Only the fixture's report pump moves the clock that far. `StartReports` (`tests/Parchwell.LoadGen.Tests/Abrupt/B10AbruptProducerTests.cs` lines 1239 to 1260) loops: `Advance(10 ms)` while no `no_kill` frame exists (lines 1246 to 1247), `Observe()`, then, the first time it sees a `cut` frame, `AdvanceTo(release)` and `Advance(TimeSpan.Zero)` (lines 1250 to 1255), then `Task.Delay(1)`. `HarnessClock.GetUtcNow` is `initial + offset` (`tests/Parchwell.LoadGen.Tests/Abrupt/B10AbruptWireProducerTests.cs` line 366), and `AdvanceTo` sets `offset` to the release (line 371). The next loop adds 10 ms. A producer that reads line 511 after that reads `remaining` = -10 ms, which matches the recorded fact.
3. The recorded times agree. After the jump the clock is exactly the release (`21:11:16.5456378`). The `no_kill` frame was stamped 30.003 ms later: three pump loops of 10 ms, each with `Observe()` adding 1 microsecond (line 1211). So the producer read line 511 after the first of those loops and wrote `no_kill` after the third.
4. The race needs the producer to run on a thread other than the pump. `HarnessClock.CreateTimer` runs a timer with due time above 1 ms as a manual timer, fired inside `Advance` on the calling thread (`B10AbruptWireProducerTests.cs` lines 379 to 392 and 397). So a producer continuation released by the pump's `Advance(10 ms)` runs on the pump thread, and the pump cannot overtake it. A timer of 1 ms or less goes to the system timer (line 387), and its continuation runs elsewhere. `OriginalsAsync` waits between originals with `Task.Delay(Ceiling(remaining ms))` (`B10AbruptProducer.cs` lines 127 to 133), which is 1 ms when the remaining pacing is at most 1 ms. Inferred, not observed: the fifth original's pacing wait was such a 1 ms system timer, so the fifth original, the cut and the read of line 511 ran on a thread-pool thread while the pump ran on its own. This is consistent with the earlier local finding that in 300 of 300 instrumented runs the producer wrote the cut inside the pump's own loop (plan r2 of [no-kill-diagnostics](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/cdfd1f2acce28b4ec2c2c56cf16b368034a873fd/items/798/plan-no-kill-diagnostics.md), section 2.2).
5. The missing `terminal` frame between frames 17 and 18 is by design, not a cause. `ConfigureControl` holds the fifth original's callback in `pending` (`B10AbruptProducerTests.cs` line 1226) and delivers it only at the resend (line 1229).
6. The producer is not at fault. In production the clock is real, so `remaining` at line 511 is 120 s minus the time since the cut was written. It goes negative only after a stall of 120 s, which `b10_abrupt_control_incomplete` correctly reports. No file under `src/` changes.
7. Why #669 did not cover it: #669 (merge `b565e5668c6e3bc7f55e81e0202cc47f56356a7a`) serialized `Observe()` under a lock, so two observers could not publish reports out of timestamp order (`git diff b565e566^1 b565e566` changes `Observe` and adds one test). It did not touch the release jump. The first failure on 2026-12-04 printed no reason ("No exception was thrown"), so whether it had this cause is not known; it fits the same no-kill path.

### 2.3 Measured locally (synthetic workload, this cloud session, 4 cores, .NET runtime 10.0.13, Release build, 2026-12-06)

These probes are not committed and no requirement depends on them; T1 and acceptance command 1 repeat them in the pull request.

- The T1 test of section 7, added to the base commit without the fix, failed 3 of 3 runs at its assertion that the clock is still before the release.
- With the fix of R1 and R2 (about 10 lines in the two fixture files), T1 passed 3 of 3 runs, and the whole `Parchwell.LoadGen.Tests.Abrupt` namespace ran 627 tests with 3 failures and 1 skip. The 3 failures need a real Kafka broker, local cgroup files or a built container image (`B10AbruptLocalCgroupCaptureTests`, `B10AbruptOfflineImageTests`, `B10AbruptEndToEndTests`); none is in a changed file or uses the report pump.
- A first regression design that stalled the producer inside its `cut_written` timeline line deadlocked for its 10 s bound, because the producer was running on the pump thread (finding 4). That design is not used.

## 3. Scope

Files allowed to change:

- `tests/Parchwell.LoadGen.Tests/Abrupt/B10AbruptProducerTests.cs` (the `Fixture` class and one new test).
- `tests/Parchwell.LoadGen.Tests/Abrupt/B10AbruptWireProducerTests.cs` (the `HarnessClock` class only).

Paths that must not change: everything else, including `src/`, every `*.csproj`, `packages.lock.json`, `tests/Parchwell.Verifier*`, `scenarios/`, `results/`, `.github/`, `docs/`, the B10 scenario and its expected outcome.

## 4. External contracts

None changes. The fixture is test code. Two runners outside the pull request run the built `Parchwell.LoadGen.Tests.dll` class `B10AbruptWireProducerTests` to export wire artifacts: the Verifier tests (`tests/Parchwell.Verifier.Tests/Host/B10AbruptRejectionTests.cs` lines 92 to 99, with a 60 s bound at line 104; `tests/Parchwell.Verifier.Tests/Support/B10AbruptVerifyEvidence.cs` line 177), and the `Lifecycle verification` load generator host check (`.github/workflows/dotnet-verification.yml` lines 403 to 406; `charts/parchwell/tests/test_loadgen_host.py` line 218; `charts/parchwell/tests/test_b10_abrupt_host.py` lines 100 to 106, with a 120 s bound at line 103). Their exported bytes describe the same run; R3 keeps the pass path, and T2 covers it.

## 5. Requirements

R1. WHEN the report pump started by `Fixture.StartReports(advanceClock: true)` sees a `cut` frame, and the fixture's producer clock is `Advancing` (the fixture was built without a `clock` argument), THEN the pump performs the release jump (`BeforeAdvanceRelease`, `AdvanceTo(ReleaseTarget(release))`, `Advance(TimeSpan.Zero)`) only once a release wait has been registered under R2. Until then the pump keeps every other step of its loop unchanged, including the 10 ms advance and `Observe()`.

R2. A release wait is registered WHEN `HarnessClock.CreateTimer` creates a manual timer (the existing branch for a due time other than 0 to 1 ms while in manual mode) with a due time greater than 1 s and at most 120 s, while the fixture's journal holds a `cut` frame. THEN the fixture records that registration, and it stays recorded for the fixture's life. `HarnessClock` exposes the creation of each manual timer, with its due time, to an optional observer that is `null` by default; with no observer, `HarnessClock` behaves exactly as at the base commit.

R3. WHEN the fixture was built with a `clock` argument (its producer runs on that clock, not on `Advancing`), THEN the pump's release jump is unchanged from the base commit: it happens the first time the pump sees a `cut` frame.

R4. WHEN the producer fails before registering a release wait, THEN the pump never jumps and keeps advancing 10 ms per loop until a `no_kill` frame exists, as at the base commit. No wait in the fixture depends on the jump in that case.

Basis for the bounds of R2: the release wait registers `Task.Delay(Bound(delay), clock, ...)` with `delay` at most 120 s (`B10AbruptProducer.cs` lines 511 to 520, `ReleaseDelay` line 32). Between the cut and the release wait the producer creates no timer (lines 150 to 154). Timers the producer creates on that clock before the cut are the child deadline of 690 s (line 73, `ChildBudget` line 41) and the initial-report deadline of 1 s (line 114: `StatisticsCompletionTimeout` is unset, so it is the fixture's `CleanupTimeout` of 1 s, the third `TimeSpan` argument at `B10AbruptProducerTests.cs` line 1094; parameter order at `src/Parchwell.LoadGen/Run/Execution/RunExecutionOptions.cs` lines 7 to 9 and 19); both fall outside the bounds and are created before any `cut` frame exists. The same bounds are used by the existing `CutRaceClock` (`B10AbruptProducerTests.cs` line 1283).

## 6. Invariants and safety rules

- No assertion is loosened, deleted or skipped (AGENTS.md "Code Review Rules"). No test input or expected value of an existing test changes.
- The producer's behaviour and every file under `src/` stay unchanged (finding 6).
- The pump never moves the clock past the release before the producer has read its remaining wait: under R1 and R2 the producer reads line 511 before it creates the timer that R2 detects (`B10AbruptProducer.cs` lines 511 and 520).
- No new wait can hang a test: before the jump the pump keeps advancing 10 ms per loop (R1, R4), so every manual timer still fires in finite time.
- Standing fixture rule (plan rule 2): R1 and R2 add a gate to the fixture. When an existing test fails because of it, the implementer does exactly one of: (a) changes the fixture setup of that test so it passes, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the gate produces. The rule never permits removing a case, loosening an assertion or changing the gate. The PR implementation notes list each change with the requirement that forces it. The cold review and Codex review check each listed change. Modelled on [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2. Local measurement (section 2.3) found no such test.
- No secrets, no Azure access, no workflow change.

## 7. Test map

T1 (R1, R2; the regression). New test in `B10AbruptProducerTests`: `Given_CutWithoutReleaseWait_When_ReportPumpRuns_Then_ClockStaysBeforeReleaseUntilWaitRegisters`.

- Input: `new Fixture()`; `await fixture.StartJournalAsync()`; `cut = await fixture.Journal.AppendCutAsync("synthetic-cut", cancellation)`; `written` = `cut.ObservedUtc` parsed; `release` = `cut.Data.release_utc` parsed; `fixture.StartReports()`.
- Step 1: wait, with `SpinWait.SpinUntil` bounded at 10 s of real time, until `fixture.Clock.GetUtcNow() >= written + 200 ms`. Expected: the wait returns `true`.
- Step 2. Expected: `fixture.Clock.GetUtcNow() < release`. Boundary: the pump has run at least 20 loops after the cut with no release wait registered. At the base commit this assertion fails, because the pump jumps to the release on the first loop that sees the cut (section 2.3).
- Step 3: register the release wait as the producer does: `Task.Delay(release - fixture.Clock.GetUtcNow(), fixture.Clock, cancellation)`. Its due time is at most 119.8 s, because step 1 left the clock at least 200 ms past the cut, and greater than 1 s unless the pump advanced the clock by more than 118.8 s between step 1 and step 3 (computed by script: `python3 -c "print(round(120-0.2,3), round(120-0.2-1,3))"` printed `119.8 118.8`), so R2 applies. Expected: that task completes within 10 s of real time (`WaitAsync(TimeSpan.FromSeconds(10), cancellation)` does not throw), and afterwards `fixture.Clock.GetUtcNow() >= release`.

T2 (R1, R4; the pass path). The existing tests that drive the release through the pump keep their inputs and expected values and pass on the branch, among them `Given_TerminalAfterCheckpointBeforeEof_When_Reconciling_Then_NoReplaySelectionIsPublished` (`B10AbruptWireProducerTests.cs` lines 68 to 82, the failing test), `Given_CompletedControlOriginal_When_ReleaseArrives_Then_ResendsOnceAndAdmitsKillWithoutCleanup` with `terminalAfterCut` false and true (`B10AbruptProducerTests.cs` lines 227 to 248, which covers `BeforeAdvanceRelease` after the gate), `Given_ClockAtReportCapture_When_FirstCrossRestartBinds_Then_ExportFixtureKeepsStrictTimestampOrder` (`B10AbruptWireProducerTests.cs` lines 26 to 57, a custom `ReleaseTarget`), and `Given_DeadlineReachedDuringRelease_When_Running_Then_NoKillFlushGetsZeroTime` (`B10AbruptWarmLeaderTests.cs` lines 138 to 148, a release target past the child deadline). No existing test exercises R3: every fixture built with a `clock` argument either never starts the report pump or starts it with `advanceClock: false` (the two `Fixture.ForCutRace` tests, `B10AbruptProducerTests.cs` lines 266 and 333), so the pump never jumps there, at the base commit or with the fix. R3 keeps the base behaviour for such a fixture; no test in this plan covers it.

No test is added for the race's thread interleaving itself: section 2.3 shows that a producer stall cannot be placed off the pump thread from a test seam without changing `src/`. T1 tests the fixture property that removes the race whatever thread the producer runs on.

The coverage rules of docs/agents/pull-requests.md for verifier predicates do not apply: no verifier predicate changes.

## 8. Deployment assumptions

None. The plan relies on no deployed container, image, chart or runtime.

## 9. Acceptance commands

Run from the repository root on the pull request branch.

1. `./scripts/verify-dotnet.sh --tier sandbox` passes, or, where the local environment lacks a broker, cgroup files or container images, `./scripts/verify-dotnet.sh --project Parchwell.LoadGen.Tests` fails only in the three classes section 2.3 names, and the pull request states that. Evidence: exit code and summary line, linked or quoted in the pull request; the hosted `.NET verification` run is the gate.
2. A controlled pre-fix comparison, recorded in the pull request under docs/agents/pull-requests.md rule 8: T1 alone, run against the base test files with only T1 added, fails at the step 2 assertion; with the fix it passes. Evidence: the two commands and their result lines.
3. `git diff --name-only origin/main...HEAD` prints only the two paths of section 3.
4. `npm run check:docs`, with each warning in a changed file fixed or explained (docs/agents/pull-requests.md rule 8).
5. The required status checks of the pull request pass: `.NET verification`, `Lifecycle verification` and `Codex review gate` (docs/agents/factory-implementation.md "Ruleset", row "Required status checks").

## 10. Routes (plan-check question d)

Read on `main` at `f302391cf3ee02c61292ab29344d8e6695ab578b`.

- `.NET verification` and `Lifecycle verification` (`.github/workflows/dotnet-verification.yml` lines 1, 235 and 333). The shard map `scripts/dotnet-test-shards.tsv` line 9 names one LoadGen class, `B10AbruptEndToEndTests`; every other LoadGen class runs in the implicit `rest` shard (lines 2 to 3), and `scripts/check-dotnet-matrix.py` checks the map (workflow line 280). The plan adds no class, so no shard entry changes.
- Docs skip gate (workflow line 34, `scripts/docs-skip-gate.py` line 17 and line 137): the changed `.cs` files are not docs, so the tests run.
- G4 build-file gate (workflow line 179; `scripts/build-file-gate.py` lines 8 to 9): judges only `*.csproj`, `*.sln*` and NuGet lock files. None changes.
- G3 mutation inputs (workflow lines 210, 212, 258 and 260; `scripts/mutation-gate-inputs.py` lines 76 to 80): files under `tests/Parchwell.Verifier.Tests/` only. None changes. The mutation runtime qualification (workflow line 233, `c5_runtime.py`) depends on the Verifier test project closure, which does not reference `Parchwell.LoadGen.Tests` (plan check [7461836312](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/798#issuecomment-7461836312), routes); this plan changes no file in that closure.
- G2 verifier tests (workflow line 265; `scripts/check-verifier-tests.py` lines 114 to 116, `in_scope` is `tests/Parchwell.Verifier*` only). None changes.
- Verifier tests that run `B10AbruptWireProducerTests` from the built LoadGen test assembly (section 4). They go through `ProduceAsync` and `ExportFixture` (`B10AbruptWireProducerTests.cs` lines 164 to 215 and 287 to 297), which R1 and R2 change only in when the pump jumps. T2 covers that path.
- `Lifecycle verification` load generator host check (`.github/workflows/dotnet-verification.yml` lines 403 to 406; `charts/parchwell/tests/check-loadgen-host.sh` line 11; `charts/parchwell/tests/test_loadgen_host.py` line 218; `charts/parchwell/tests/test_b10_abrupt_host.py` lines 22, 26 and 100 to 106). It builds `Parchwell.LoadGen.Tests` and runs the class `B10AbruptWireProducerTests` within 120 s. R1 and R2 change only when the pump jumps on that path; T2 covers it.
- Merge route: AGENTS.md GOVERNANCE "Merge rule"; no changed path matches a "Required reviewers" pattern of docs/agents/factory-implementation.md "Ruleset", so the implementing session may merge through the merge queue under AGENTS.md "GitHub issues and pull requests".

## 11. Plan-check questions

(a) Runtime-sized work: none. Two files, a fixed set of edits and one new test. The local probes of section 2.3 are finished and are not part of implementation.
(b) Stricter than a parent plan: there is no parent plan.
(c) Tests that depend on code or data neither on `main` nor in the pull request: none. T1 and T2 use only the fixture and the production code at the base commit. That `Task.Delay(TimeSpan, TimeProvider, CancellationToken)` creates its timer through `TimeProvider.CreateTimer` is inferred, not stated by its Microsoft Learn page (section 14); the existing `CutRaceClock` and `ManualClock.WaitForTimerAsync` already rely on it, and T1 step 3 fails if it does not hold.
(d) Routes: section 10.

## 12. Size estimate

Estimate, 2026-12-06, basis: the local prototype of section 2.3 (26 added lines and 1 changed line in 2 files, by `git diff --stat`) plus a code comment and the PR's own wording: about 35 changed lines in 2 files.

## 13. Deferred work

None.

## 14. Sources

- Issue #798 body; approval 7461972340; control action 7465972546.
- Job 146247332647 log, line 285, fetched through the GitHub REST API on 2026-12-06.
- Files at the base commit, cited by line above; #669 merge diff `b565e566^1..b565e566`.
- `Task.Delay(TimeSpan, TimeProvider, CancellationToken)`: "The TimeProvider with which to interpret `delay`" ([Microsoft Learn](https://learn.microsoft.com/dotnet/api/system.threading.tasks.task.delay?view=net-11.0), read 2026-12-06 with the Microsoft Learn documentation tool). The page does not state that the method calls `CreateTimer`; that part is inferred (section 11 (c)).
- No Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour is relied on (plan rule 1 does not apply).

## 15. Open questions for Hari

None.

## 16. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope, including any file under `src/`, any path outside section 3, or any input or expected value of an existing test beyond what the standing fixture rule allows.
