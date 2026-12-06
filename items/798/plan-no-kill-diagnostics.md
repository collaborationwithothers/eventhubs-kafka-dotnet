# Issue 798 contract-grade plan: no-kill diagnostics

Revision: r2. Base commit: `e34c3494dcbe39161a61c0dae24fb7153b0af0f6` (`main` on 2026-12-06).

This plan does not fix the race that issue 798 asks for, because the cause could not be found. The failing run did not record why the producer stopped, and 2,200 local repetitions of the producer run did not fail. The plan adds one pull request that makes the next failure of this kind print the no-kill reason and the exceptions the producer swallowed on the way, and asks Hari whether to accept that in place of the fix for now (Open question 1).

The pull request changes only files under `tests/Parchwell.LoadGen.Tests/Abrupt/`. No path matches a pattern of the "Required reviewers" row of docs/agents/factory-implementation.md "Ruleset" (line 48 at the base commit). No project file, no `Parchwell.Verifier*` path and no other Hari-only path is touched. So the pull request stays eligible as the live test of the agent merge route of issue 774.

## Changes in r2

r2 answers the plan check [7461836312](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/798#issuecomment-7461836312) of r1. Its blocking finding 3 is design-changing, so r2 needs a new check.

- Finding 3: the contract of section 4 gains `first_chance` (the producer's swallowed exceptions with their `Attach` throw site and facts); new R6, T1 expectations and T4; finding 4 in section 2.1 states why the `no_kill` reason alone is coarse; Open question 1 option (a) states the remaining limit.
- N1: the repetition count is 2,200 (section 2.2, computed by script), not 1,600.
- N2: section 10 names "Sequence to start the factory" step 6.
- N3: section 13 names who notices a recurrence.
- N4: section 2.2 states that no requirement depends on the uncommitted probes.
- Findings 1 and 2 (the open questions) stand for Hari. Size estimate updated.

## 1. Goal and authority

Goal: when the B10 abrupt-exit producer test fixture returns without the simulated self-kill, the test failure names the journal's `no_kill` reason and the frame sequence that led to it. Every existing assertion keeps its pass and fail condition.

Authority:

- The issue body of #798 (author `haripraghash-bot`, created 2026-12-06T17:10:34Z), opened under [decision 7461369011](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/774#issuecomment-7461369011) on issue 774. This session did not read that decision's body; it is cited by the issue body only.
- The `## Control action` comment [7461374799](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/798#issuecomment-7461374799) that started this planning session. It is not a decision.
- `scripts/decision-log.py --issue 798` on 2026-12-06 printed no decision or approval comments.
- `haripraghash` applied `ready-for-agent` to the issue at 2026-12-06T17:13:32Z (issue events API), with no later `unlabeled` event and no comment naming an implementing tool, so the implementing tool is Claude Code (docs/agents/factory.md "Item lifecycle" step 2).
- This plan still waits for Hari: its "Open questions for Hari" is not `None` (docs/agents/factory.md "Control session" "Plan approval", condition 2), and it departs from the issue's scope (reserved item 9).

The plan departs from the issue's scope items 2 and 3 (fix the race; a regression that fails before the fix). That departure is Open question 1. The plan decides nothing about it.

## 2. Findings

### 2.1 Established from source and the failing log

1. The failure is `Assert.Throws() Failure: No exception was thrown` for `SimulatedDeathException` at `tests/Parchwell.LoadGen.Tests/Abrupt/B10AbruptWireProducerTests.cs` line 215, called from line 74 ([job log of run 47349072643](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/47349072643), job 145096416410, log lines 280 to 286 as fetched on 2026-12-06). That file is identical at the failing head `76ed8fb2` and the base commit: `git diff --stat 76ed8fb280771ce95ebf54aebd2e6995df430860 e34c3494dcbe39161a61c0dae24fb7153b0af0f6 -- tests/Parchwell.LoadGen.Tests/Abrupt/ src/Parchwell.LoadGen/Run/Abrupt/` lists no file.
2. `B10AbruptProducer.RunFirstAsync` (`src/Parchwell.LoadGen/Run/Abrupt/B10AbruptProducer.cs` lines 64 to 101) returns normally only in two places. Line 85 (`return 4`) follows `selfKill()`, but the fixture's `selfKill` always throws `SimulatedDeathException` (`tests/Parchwell.LoadGen.Tests/Abrupt/B10AbruptProducerTests.cs` line 1045). The other place is the catch block at lines 87 to 99, which runs only when no `kill_intent` frame exists, appends a `no_kill` frame with a reason, and returns 3. So the failing run took the `no_kill` path: some step before the kill intent threw.
3. An exception thrown after `kill_intent`, for example inside `AtKill`, propagates unchanged (line 87 filter). xUnit would then report a type mismatch, not "No exception was thrown". So the cause is before the kill intent, not in `terminalAtKill`, which only acts inside `AtKill` (`B10AbruptWireProducerTests.cs` line 207).
4. The `no_kill` reason alone is coarse. `RunFirstAsync` keeps only the failure name of the exception it catches and maps every name outside `B10AbruptWire.NoKillReasons` to `b10_abrupt_guard_failed` (`B10AbruptProducer.cs` lines 89 to 90). `B10AbruptParent.FailureName` maps any exception whose message prefix it does not list to `b10_abrupt_capture_gap`, and any `OperationCanceledException` to `b10_abrupt_deadline_exhausted` (`src/Parchwell.LoadGen/Run/Abrupt/B10AbruptParent.cs` lines 118 to 130). The exception itself and the facts `B10AbruptDiagnostics.Attach` registered for it (`B10AbruptDiagnostics.cs` lines 58 to 64) are dropped. So the plan also captures the swallowed exceptions (section 4, `first_chance`).
5. Which of the twelve reasons in `B10AbruptWire.NoKillReasons` (`src/Parchwell.LoadGen/Run/Abrupt/B10AbruptWire.cs` line 122) was written is not known. The test does not print it, and the job's artifact download was refused by this session's network proxy (host `productionresultssa14.blob.core.windows.net`). The `b10_abrupt_stage` lines in the job log come from other tests in the same process and cannot be tied to the failing test.
6. The fix for issue #456 (pull request #669) serialized report capture in `Fixture.Observe` (`B10AbruptProducerTests.cs` lines 1073 to 1084). It removed one interleaving: report timestamps published out of order. It did not touch any other concurrency in the fixture, so it cannot rule out a different no-kill reason.

### 2.2 Measured locally (synthetic workload, this cloud session, 4 cores, .NET runtime 10.0.13, Release build, 2026-12-06)

Each probe was a temporary test file, removed before the plan was written. None is committed, so a plan check cannot rerun them; they explain why the plan does not propose a fix, and no requirement depends on them. Repetitions of the producer run: 1,000 + 600 + 600 = 2,200 in the stress probes, plus 300 instrumented runs (computed by script).

- 1,000 sequential runs of the plain fixture's first run (`new Fixture()`, `ConfigureControl()`, `StartReports()`, `RunFirstAsync`): 1,000 simulated deaths, 0 returns.
- Under six busy-loop processes: 600 runs of the plain fixture and 600 runs of `ProduceAsync(root, token, terminalAtKill: true)` in parallel: 0 failures.
- Hypothesis tested and not supported: the report pump (`B10AbruptProducerTests.cs` lines 1107 to 1128) moves the clock to the cut's release time and then 10 ms past it before the producer reads the clock in `WaitForReleaseAsync` (`B10AbruptProducer.cs` line 511). That read would then throw `b10_abrupt_control_incomplete`. In 300 runs with the export fixture's flush hook (`B10AbruptWireProducerTests.cs` lines 287 to 297), the producer wrote the cut while running inside the pump's own loop in 300 of 300, identified by the pump's `StartReports` frame in the stack. While the producer runs there, the pump cannot advance the clock. So this interleaving needs a scheduling this session did not observe. An earlier classifier that looked for `HarnessClock.Advance` in the stack reported "other thread" runs; one captured stack showed that frame inlined away, so those counts are not evidence.

## 3. Scope

One pull request, short name `no-kill-diagnostics`.

Files allowed to change:

- `tests/Parchwell.LoadGen.Tests/Abrupt/B10AbruptProducerTests.cs`
- `tests/Parchwell.LoadGen.Tests/Abrupt/B10AbruptWireProducerTests.cs`
- `tests/Parchwell.LoadGen.Tests/Abrupt/B10AbruptFatalCaptureTests.cs`
- `tests/Parchwell.LoadGen.Tests/Abrupt/B10AbruptJournalTests.cs`
- `tests/Parchwell.LoadGen.Tests/Abrupt/B10AbruptProducerPolicyTests.cs`
- `tests/Parchwell.LoadGen.Tests/Abrupt/B10AbruptWarmLeaderTests.cs`

Paths that must not change: everything else, in particular `src/`, every `*.csproj`, `scripts/`, `scenarios/`, `results/`, `docs/`, `.github/`, and every `expected.yaml`.

Out of scope: any change to the B10 scenario, its expected outcome or results (issue body); any change to production code; any change to the report pump, the clocks or the flush hook.

## 4. External contracts

One contract: the text of the exception that the new fixture method throws, because it is what a CI log shows on a recurrence and what the next planning session reads.

- Exception type: `System.InvalidOperationException`.
- Message: the literal prefix `b10_fixture_returned_without_kill ` (with one trailing space), then one JSON object on one line, serialized with `System.Text.Json` defaults except that property names are exactly as below, in this order:
  - `return_value`: the integer `RunFirstAsync` returned.
  - `no_kill`: the `Data` of the last journal frame whose `Kind` is `no_kill`, as a JSON object exactly as journaled, or `null` when none exists.
  - `frames`: an array with one object per frame of `Journal.Frames`, in order, each `{"sequence": <Frame.Sequence>, "kind": <Frame.Kind>, "observed_utc": <Frame.ObservedUtc>}`.
  - `exits`: the array of integers in `Fixture.Exits`, in order.
  - `clock_utc`: `Fixture.Advancing.GetUtcNow()` formatted with the round-trip format `"O"` and the invariant culture.
  - `first_chance`: an array of the last 16 or fewer exceptions recorded under R6, oldest first, each `{"type": <the exception type's FullName>, "message": <Exception.Message>, "diagnostic": <the object B10AbruptDiagnostics.Bounded returns for that exception>}`. The `diagnostic` value is serialized as `B10AbruptDiagnostics.PlainSuffix` serializes it (`src/Parchwell.LoadGen/Run/Abrupt/B10AbruptDiagnostics.cs` line 173, with `B10AbruptWire.JsonOptions`); it carries the throw site and the facts that `Attach` registered. When computing `diagnostic` throws, the value is `null`.

No other output format changes.

## 5. Requirements

R1. WHEN a test calls the new `Fixture` method `RunFirstOrDescribeAsync(CancellationToken cancellationToken)` and `Runner.RunFirstAsync(Profile(), Identity, Options, cancellationToken)` throws, THEN the method lets that exception propagate unchanged: same instance, same type.

R2. WHEN `Runner.RunFirstAsync` returns a value, THEN the method throws the exception of section 4, built after the return from the fixture's state at that moment.

R3. WHEN the exception of R2 is thrown inside `Assert.ThrowsAsync<SimulatedDeathException>`, THEN the assertion still fails, because the type differs. Measured: with xunit.v3 4.0.2 (the version pinned in `tests/Parchwell.LoadGen.Tests/packages.lock.json`), both the in-process runner and `dotnet test` print `Assert.Throws() Failure: Exception type was not an exact match`, the expected and actual types, and a line `---- System.InvalidOperationException : <message>` (local run, 2026-12-06).

R4. WHEN this pull request merges, THEN each of the eight call sites below passes `() => fixture.RunFirstOrDescribeAsync(<the token the site passes today>)` to the same `Assert.ThrowsAsync<...SimulatedDeathException>` in place of `() => fixture.Runner.RunFirstAsync(...)`. Every site passes `Profile()`, `fixture.Identity` and `fixture.Options` today, as the method does.
   - `B10AbruptFatalCaptureTests.cs` line 76
   - `B10AbruptJournalTests.cs` line 279
   - `B10AbruptProducerPolicyTests.cs` line 106
   - `B10AbruptProducerTests.cs` lines 235 and 254
   - `B10AbruptWarmLeaderTests.cs` lines 22 and 112
   - `B10AbruptWireProducerTests.cs` line 215 (inside `ProduceAsync`, used by 13 call sites in 4 files)

R6. WHILE `RunFirstOrDescribeAsync` awaits `RunFirstAsync`, THEN it records each exception raised by the `AppDomain.CurrentDomain.FirstChanceException` event whose handler runs in this call's asynchronous flow, identified by an `AsyncLocal` value that the method sets before calling `RunFirstAsync`. It keeps only the last 16. The handler catches every exception it could raise and never rethrows, because an exception escaping that handler raises the event recursively ([AppDomain.FirstChanceException](https://learn.microsoft.com/en-us/dotnet/api/system.appdomain.firstchanceexception?view=net-10.0), Remarks, read 2026-12-06 with the Microsoft Learn documentation tool). The method removes the handler in a `finally` block on every path. Exceptions of parallel tests are excluded because their flow does not carry this call's `AsyncLocal` value ([AsyncLocal<T>](https://learn.microsoft.com/en-us/dotnet/api/system.threading.asynclocal-1?view=net-10.0): "ambient data that is local to a given asynchronous control flow"). Inferred, not stated by that page: producer continuations that run inside the report pump's clock advance run under the producer's execution context, as the `ExecutionContextCallback` frames of the stacks captured in section 2.2 show; T1 tests the capture end to end.

R5. WHEN a site's `fixture` is not a `B10AbruptProducerTests.Fixture`, or passes arguments other than those in R4, THEN the implementer leaves that site unchanged and records it in the PR implementation notes. It does not widen the method.

## 6. Invariants and safety rules

- No assertion is loosened, deleted or skipped (AGENTS.md "Code Review Rules"). Each test passes and fails under exactly the conditions it does at the base commit: R1 keeps the pass path identical, and R2 and R3 keep the failure a failure.
- No production file changes. No test input, fixture timing, clock, pump or flush hook changes.
- Standing fixture rule (plan rule 2): this plan adds no check that rejects input, so no existing fixture can be rejected by it. If an existing test nevertheless fails because of this change, the implementer does exactly one of: (a) change the fixture so it passes, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keep the input and change the expected values to exactly what the plan's checks produce. Never remove a case, loosen an assertion or change a check. The PR implementation notes list each such change with the check that forces it.
- No secrets, no Azure access, no workflow change.

## 7. Test map

T1 (R2, section 4). New test in `B10AbruptProducerTests`: `Given_GuardFailureBeforeKill_When_DescribingFirstRun_Then_MessageNamesNoKillReason`.
- Input: the setup of the existing test `Given_MissingPersistenceOnGenuineCallback_When_Running_Then_GuardBlocksControl` (`B10AbruptProducerTests.cs` lines 632 to 639): `new Fixture()`, `StartReports()`, `Native.OnProduce = (_, callback) => callback(Report(status: null))`.
- Call: `await Assert.ThrowsAsync<InvalidOperationException>(() => fixture.RunFirstOrDescribeAsync(TestContext.Current.CancellationToken))`.
- Expected literal values: the message starts with `b10_fixture_returned_without_kill `; the JSON after that prefix has `return_value` `3`; `no_kill.reason` `"b10_abrupt_guard_failed"`; `no_kill.cross_restart_admitted` `false`; the last element of `frames` has `kind` `"no_kill"`; `frames` has the same count as `fixture.Journal.Frames` and the same kinds in order; each `sequence` equals the frame's position plus 1; `exits` is `[]`; `clock_utc` parses with `DateTimeOffset.ParseExact(value, "O", CultureInfo.InvariantCulture)`; `first_chance` has at most 16 elements and contains an element with `type` `"System.IO.InvalidDataException"` whose `message` starts with `"b10_abrupt_guard_failed"` and whose `diagnostic` is not `null`.
- Boundary: the no-kill path with no kill admitted (line 99 of `B10AbruptProducer.cs`, not line 93).

T2 (R1). The eight sites of R4 are the regression for the pass path: each still expects `SimulatedDeathException` and passes on the branch. A change that swallowed or replaced the death exception would fail all eight.

T3 (R1, propagation of a different exception). New test in `B10AbruptProducerTests`: `Given_ExceptionAfterKillIntent_When_DescribingFirstRun_Then_ExceptionPropagatesUnchanged`.
- Input: `new Fixture()`, `ConfigureControl()`, `StartReports()`, and `AtKill = () => throw new InvalidDataException("synthetic_at_kill")`. `AtKill` runs after the `kill_intent` frame, so `RunFirstAsync` does not catch it (`B10AbruptProducer.cs` line 87).
- Expected: `Assert.ThrowsAsync<InvalidDataException>` with message `"synthetic_at_kill"`, and no exception of type `InvalidOperationException` is thrown.

T4 (R6, flow scoping). In T1's setup, the test throws and catches `new InvalidOperationException("synthetic_before_call")` in its own flow immediately before calling `RunFirstOrDescribeAsync`. Expected: no element of `first_chance` has `message` `"synthetic_before_call"`. The removal of the handler in `finally` has no test; the cold review checks it against R6.

The coverage rules of docs/agents/pull-requests.md for verifier predicates do not apply: no verifier predicate changes.

## 8. Deployment assumptions

None. The plan relies on no deployed container, image, chart or runtime. The CI runner's printing of inner exception messages is covered by R3's local measurement with the same pinned package; the first CI run of the pull request shows only passing tests, so it does not observe that output.

## 9. Acceptance commands

Run from the repository root on the pull request branch.

1. `./scripts/verify-dotnet.sh --tier sandbox` passes. Evidence: exit code 0 and the summary line, linked in the pull request.
2. `git diff --name-only origin/main...HEAD` prints only paths from section 3.
3. `git grep -n 'ThrowsAsync<.*SimulatedDeathException>' -- tests` prints the eight sites of R4, and `git grep -n -A1 'ThrowsAsync<.*SimulatedDeathException>' -- tests | grep -c 'RunFirstOrDescribeAsync'` prints `8`, unless R5 left a site unchanged, which the notes then name.
4. `npm run check:docs`, with each warning in a changed file fixed or explained (docs/agents/pull-requests.md rule 8).
5. The required status checks of the pull request pass: `.NET verification`, `Lifecycle verification` and `Codex review gate` (docs/agents/factory-implementation.md "Ruleset", row "Required status checks", line 51 at the base commit).

## 10. Routes (plan-check question d)

- `.NET verification` and `Lifecycle verification` (`.github/workflows/dotnet-verification.yml`). The test shard map `scripts/dotnet-test-shards.tsv` (lines 9 to 19 at the base commit) names one LoadGen class, `B10AbruptEndToEndTests`, in shard `b10-end-to-end`; every other LoadGen class runs in the implicit `rest` shard (lines 2 to 3). The plan adds no class, so no shard entry is needed.
- G4 build-file gate (`dotnet-verification.yml` line 179, `scripts/build-file-gate.py`): judges only `*.csproj`, `*.sln*` and NuGet lock files (`build-file-gate.py` line 8). None changes.
- G3 mutation inputs (`dotnet-verification.yml` lines 210 to 212 and 258 to 260, `scripts/mutation-gate-inputs.py` lines 76 to 79): reads only files under `tests/Parchwell.Verifier.Tests/`. None changes.
- G2 verifier tests (`dotnet-verification.yml` line 265, `scripts/check-verifier-tests.py`): judges Verifier tests. None changes.
- Merge route: AGENTS.md GOVERNANCE "Merge rule" and docs/agents/factory-implementation.md "Sequence to start the factory" step 6 (line 114): agent merge applies to a pull request that touches no protected path.

## 11. Plan-check questions

(a) Runtime-sized work: none in the pull request. The local probing of section 2.2 is finished and is not part of implementation.
(b) Stricter than a parent plan: there is no parent plan. The plan is narrower than the issue body, not stricter; Open question 1.
(c) Tests that depend on code or data neither on `main` nor in the pull request: none. T1 and T3 use only the fixture and production code at the base commit.
(d) Routes: section 10.

## 12. Size estimate

Estimate, 2026-12-06, basis: eight one-line call-site edits, a method of about 45 lines with the first-chance capture, and three tests of about 15 lines each: about 100 changed lines in 6 files.

## 13. Deferred work

1. Fix the cause of the recurrence (issue scope items 2 and 3).
   - Evidence: section 2; no cause established.
   - Verdict path: no. It is a flaky test in CI; it makes `.NET verification` fail intermittently and does not change any result.
   - Why deferral is proposed: without the `no_kill` reason, any fix would be speculative, and no regression could be shown to fail before it. Whether to defer is Open question 1.
   - Responsible: a new planning session on issue 798, started by its control session. Noticing the recurrence: any session whose `.NET verification` run fails with a message containing `b10_fixture_returned_without_kill` posts the job log link on issue 798; the control session of issue 798 checks `dotnet-verification.yml` runs on `main` for that text when it next acts on the issue.
   - Stage and prerequisite: after this pull request merges and a CI log shows a failure whose message contains `b10_fixture_returned_without_kill`.
   - Workload bound: none in this plan.
   - Completion evidence: a merged pull request with a regression that fails on the code before it and passes after it.
   - Gate it blocks: closing issue 798.

## 14. Sources

- Issue #798 body; [run 47349072643](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/47349072643), job 145096416410 log.
- Pull request #669 description and file list (one file, `B10AbruptProducerTests.cs`).
- Files at the base commit, cited by line above.
- `AppDomain.FirstChanceException` and `AsyncLocal<T>`: Microsoft Learn pages cited in R6, read 2026-12-06 with the Microsoft Learn documentation tool.
- xunit.v3 4.0.2 failure output: measured locally (R3). Documentation tools: Context7 was queried for the xUnit assertion library and returned no matching page, so the claim rests on the local measurement only.
- No Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour is relied on (plan rule 1 does not apply).

## 15. Open questions for Hari

1. The cause was not found, so this plan cannot deliver issue scope items 2 (fix the race) and 3 (a regression that fails before the fix). Options:
   - (a) Recommended: approve this diagnostics pull request now and keep issue 798 open. The next recurrence prints its `no_kill` reason, the swallowed exceptions with their throw sites and facts, and the frame sequence, and a new plan then fixes it with a real regression. Cost: the flake can recur once more before it is fixed. Limit: this names the step that failed, not the thread interleaving behind it, so the next plan may still need reasoning from source to find the race.
   - (b) Authorize a bounded reproduction attempt, for example a stated number of `workflow_dispatch` runs of `dotnet-verification.yml` on `main`, before any plan. Cost: runner time, with no assurance of a failure at a rate of about 1 in 100 runs.
   - (c) Keep the issue's scope and send the plan back for a speculative fix. Not recommended: no regression could be shown to fail before it.
2. With option (a), does this pull request still serve as the live test of the agent merge route of issue 774? It touches no protected path (first section).

## 16. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope, including any production file, any path outside section 3, or the message format of section 4.
