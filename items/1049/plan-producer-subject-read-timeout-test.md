# Contract-grade plan: producer-subject-read-timeout-test

This plan fixes the blind test for the 30-second published-object read time limit in `ProducerSubjectJudgeHandlerTests`. The existing `never_returns` case puts its clock assertions inside the fake ledger, where `ProducerSubjectJudgeHandler.ReadAsync` catches and swallows any exception, so a wrong limit still passes. The plan adds a new three-case theory that records cancellation observations outside the handler and asserts them after the host returns, without changing the 30-second limit or any existing test.

## Goal and authority

- **Issue:** #1049
- **Plan name:** `producer-subject-read-timeout-test`
- **Base commit:** `03018d5b32483dd1dfa92b47d0f33dddd1443693` (`origin/main`)
- **Size estimate:** Estimate ~55 lines added in `tests/Parchwell.Verifier.Tests/ProducerSubject/ProducerSubjectJudgeHandlerTests.cs`, plus automated renewal updates in `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` (2 files; estimate as of 2026-12-28 based on `ProducerSubjectJudgeHandlerTests.cs` at `03018d5b32483dd1dfa92b47d0f33dddd1443693`).

Authorities in creation order:

1. Issue #1049 body (author `haripraghash-bot`, `author_association` `MEMBER`, trusted; `updated_at` `2026-12-28T10:04:27Z`).
2. Issue #1049 comment `8146666354` (`Tool: Antigravity`, author `haripraghash`, `author_association` `MEMBER`, trusted; `2026-12-28T10:04:27Z`).
3. Label event `40968816558` (`ready-for-agent` applied by `haripraghash`, `2026-12-28T10:04:11Z`).

No `## Decision` or `## Approval` comments exist on issue #1049 at catch-up.

### Quoted `Outcome`

> The tests of the producer-subject judge fail when the time limit on a published-object read is not the fixed 30 seconds.

### Quoted `Acceptance criteria`

> - With the read time limit doubled, at least one test of the producer-subject judge fails.
> - With the read time limit halved, at least one test of the producer-subject judge fails.
> - Each of the three published objects (manifest, completion and journal) still has a case for a read that never returns.
> - With the limit unchanged, all tests of the producer-subject judge pass.
> - A read that never returns still costs only its own repeat, and the other repeats are still judged.
> - The 30 second limit is not changed.
> - No existing test assertion is loosened, skipped or deleted without an equal or stricter one in its place.

## Scope

### Files allowed to change

- `tests/Parchwell.Verifier.Tests/ProducerSubject/ProducerSubjectJudgeHandlerTests.cs`
- `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` (renewed via `c5_runtime.py renew` only; `budget_seconds` unchanged)

### Paths that must not change

- `src/Parchwell.Verifier/VerifyRun/ProducerSubject/ProducerSubjectJudgeHandler.cs` (the 30-second limit and handler logic stay unchanged; temporary local edits during red/green verification are reverted before commit)
- `src/Parchwell.Verifier/VerifyRun/ProducerSubject/ProducerSubjectJudgeOptions.cs`
- Any other file under `src/`, `scenarios/`, `.github/workflows/`, or any `.csproj`, `packages.lock.json`, `stryker-c5-config.json`, or `c5-fast-suite-excluded.json` file
- Any existing test method, `LedgerFaults()`, `Ledger`, or existing assertion in `tests/Parchwell.Verifier.Tests/ProducerSubject/ProducerSubjectJudgeHandlerTests.cs` (preserved verbatim for Gate G2 and acceptance criterion 7)

## External contracts

No external contract is changed. This plan relies on the following existing repository interfaces and behaviors on `main` at `03018d5b32483dd1dfa92b47d0f33dddd1443693`:

- `IProducerSubjectLedger.ReadAsync(string path, long maximum, CancellationToken token)` (`src/Parchwell.Verifier/VerifyRun/ProducerSubject/ProducerSubjectJudgeHandler.cs`, lines 14-19)
- `ProducerSubjectJudgeOptions` fixed `Limits__BlobIoSeconds = "30"` (`src/Parchwell.Verifier/VerifyRun/ProducerSubject/ProducerSubjectJudgeOptions.cs`, line 38)
- `ProducerSubjectJudgeHandler.WithinIoLimitAsync`, which creates `new CancellationTokenSource(TimeSpan.FromSeconds(options.Limits.BlobIoSeconds), clock)` and awaits `operation(linked.Token).WaitAsync(linked.Token)` (`src/Parchwell.Verifier/VerifyRun/ProducerSubject/ProducerSubjectJudgeHandler.cs`, lines 107-112)
- `ProducerSubjectJudgeHandler.ReadAsync`, which catches `Exception` when `!cancellationToken.IsCancellationRequested` and returns `null` (`src/Parchwell.Verifier/VerifyRun/ProducerSubject/ProducerSubjectJudgeHandler.cs`, lines 97-105)
- `ManualKafkaTimeProvider.Advance(int milliseconds)` (`tests/Parchwell.Verifier.Tests/Support/KafkaSessionTestSupport.cs`, lines 149-185)

## Requirements

- **R1:** WHEN `ProducerSubjectJudgeHandler` reads a targeted published object (`manifest.json`, `completion.json`, or `journal.jsonl`) for repeat 2 through a stalling `IProducerSubjectLedger` wrapper around `Fixture.Ledger`, THEN the wrapper advances `ManualKafkaTimeProvider` by `29999` ms, records `CancelledBeforeDeadline = token.IsCancellationRequested`, advances by `1` ms (total `30000` ms), records `CancelledAtDeadline = token.IsCancellationRequested`, and appends the observation to a list held outside `ProducerSubjectJudgeHandler`, so the test asserts `CancelledBeforeDeadline == false` and `CancelledAtDeadline == true` after `ProducerSubjectJudgeHost.RunAsync` returns (outside `ProducerSubjectJudgeHandler.ReadAsync`'s `catch (Exception)`).
- **R2:** WHEN `CancelledAtDeadline` is `false` after advancing `30000` ms (for example, when the read time limit is doubled to 60 seconds or raised above 30,000 ms), THEN the stalling wrapper returns `Task.FromResult<byte[]?>(null)` rather than an uncompleted `TaskCompletionSource<byte[]?>`, so `RunAsync` completes without hanging and the post-run assertion `Assert.True(observation.CancelledAtDeadline)` fails cleanly.
- **R3:** WHEN `CancelledAtDeadline` is `true` after advancing `30000` ms (at the fixed 30-second limit, or when halved to 15 seconds or any limit below 30,000 ms), THEN the stalling wrapper returns `new TaskCompletionSource<byte[]?>().Task` so `WithinIoLimitAsync` must cancel the never-returning task via `linked.Token`; at 30 seconds both post-run deadline assertions pass, and when halved (or below 30,000 ms) `CancelledBeforeDeadline` is `true` so `Assert.False(observation.CancelledBeforeDeadline)` fails.
- **R4:** WHEN any of `manifest.json`, `completion.json`, or `journal.jsonl` stalls for repeat 2 under the unchanged 30-second limit, THEN the stalling wrapper records exactly one observation for the targeted path (`Assert.Single(observations)`), non-targeted paths delegate to `Fixture.Ledger.ReadAsync` (preserving its `maximum` byte-limit assertions), `RunAsync` returns `1`, `judge-completion.json` has `status` equal to `"invalid"`, `fixture.Statuses` equals `["complete_valid", "invalid", "complete_valid", "complete_valid", "complete_valid"]`, and repeat 2's `reasons` equal `["publication_incomplete"]`.
- **R5:** WHEN adding the new test and helper members (`Fixture.RunWithStallingReadAsync`, the stalling `IProducerSubjectLedger` wrapper, and the observation type) to `tests/Parchwell.Verifier.Tests/ProducerSubject/ProducerSubjectJudgeHandlerTests.cs`, THEN no existing test method, `LedgerFaults()`, `Ledger.ReadAsync`, or existing assertion is modified, removed, loosened, or skipped, and no setup member (`ProducerSubjectJudgeHandlerTests` constructor, `InitializeAsync`, `DisposeAsync`, `Dispose`) is added, so Gate G2 (`scripts/check-verifier-tests.py`) reports `0 findings`.
- **R6:** WHEN `tests/Parchwell.Verifier.Tests/ProducerSubject/ProducerSubjectJudgeHandlerTests.cs` is changed, THEN `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` is renewed using `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py renew --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json --basis "<basis>"` without changing `budget_seconds`, so `c5_runtime.py check` exits `0` with `"status": "qualified"` and Gate G3 (`scripts/mutation-gate-inputs.py`) passes.

## Invariants and safety rules

- The fixed 30-second limit (`Limits__BlobIoSeconds = "30"`) is unchanged; no `src/` file is modified in the pull request.
- No existing test assertion is loosened, skipped, or deleted.
- Standing fixture rule (Plan rule 2): not applicable because this plan adds no new production check, tightens no existing check, and modifies no existing test fixture.
- `Parchwell.Verifier*/` is a Hari-only protected path (`.github/CODEOWNERS`, line 16), and the plan check runs on an Antigravity subagent (`docs/agents/antigravity.md` "Plan check"). Both Hari's approval of this plan and Hari's review and merge of the pull request are required.

## Test map

| Requirement | Test | Inputs | Literal expected values and boundaries |
| --- | --- | --- | --- |
| R1, R2, R3, R4, R5 | `ProducerSubjectJudgeHandlerTests.Given_AReadThatNeverReturns_When_HostRuns_Then_TheReadIsCancelledAtThirtySeconds(string name)` (new `[Theory]` with `[InlineData("manifest.json")]`, `[InlineData("completion.json")]`, `[InlineData("journal.jsonl")]`) | Target path `$"{Run}/C1/r2/producer-subject/{PodName(2)}/{name}"`; clock steps `29999` ms then `1` ms | Unchanged 30 s limit: `exitCode == 1`, `fixture.Receipt.GetProperty("status").GetString() == "invalid"`, `fixture.Statuses == ["complete_valid", "invalid", "complete_valid", "complete_valid", "complete_valid"]`, repeat 2 `reasons == ["publication_incomplete"]`, `Assert.Single(observations)`, `observation.CancelledBeforeDeadline == false`, `observation.CancelledAtDeadline == true`. Boundaries: `29999` ms not cancelled (`false`), `30000` ms cancelled (`true`); doubled limit (60 s) yields `CancelledAtDeadline == false` (fails `Assert.True` without hanging); halved limit (15 s) yields `CancelledBeforeDeadline == true` (fails `Assert.False`). |
| R5 | Existing `ProducerSubjectJudgeHandlerTests.Given_AReadThatFailsForOneRepeat_When_HostRuns_Then_TheOthersAreStillJudged` (unchanged `[Theory, MemberData(nameof(LedgerFaults))]`, 12 cases) | Unchanged | Unchanged; all 12 cases continue to pass. |
| R6 | `c5_runtime.py check` and `test_c5_*.py` | `HEAD` vs `origin/main` with renewed `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` | `c5_runtime.py check` exits `0` with `"status": "qualified"`; `test_c5_*.py` exits `0`. |

## Deployment assumptions

None. All tests are offline unit tests using `ManualKafkaTimeProvider` and in-memory fakes.

## Acceptance commands

1. **Unchanged limit:**
   - On Mac (partial run): `./scripts/mac-checks.sh --project Parchwell.Verifier.Tests`
   - On Linux: `./scripts/verify-dotnet.sh --project Parchwell.Verifier.Tests --shard rest`
   - Expected evidence: exit `0`, 35 tests in `ProducerSubjectJudgeHandlerTests` pass (32 existing plus 3 new theory cases), 0 skipped.
2. **Temporary red/green verification (revert `src/Parchwell.Verifier/VerifyRun/ProducerSubject/ProducerSubjectJudgeHandler.cs` immediately after):**
   - Change `TimeSpan.FromSeconds(options.Limits.BlobIoSeconds)` (line 109) to `TimeSpan.FromSeconds(options.Limits.BlobIoSeconds * 2)` and run `ProducerSubjectJudgeHandlerTests`: all 3 cases of `Given_AReadThatNeverReturns_When_HostRuns_Then_TheReadIsCancelledAtThirtySeconds` fail (`CancelledAtDeadline` is `false`) without hanging.
   - Change `TimeSpan.FromSeconds(options.Limits.BlobIoSeconds)` (line 109) to `TimeSpan.FromSeconds(options.Limits.BlobIoSeconds / 2.0)` and run `ProducerSubjectJudgeHandlerTests`: all 3 cases fail (`CancelledBeforeDeadline` is `true`).
   - Revert `src/Parchwell.Verifier/VerifyRun/ProducerSubject/ProducerSubjectJudgeHandler.cs` and confirm `git diff -- src/` is empty.
3. **Gate G2 (verifier tests):**
   - `python3 -I scripts/check-verifier-tests.py --base origin/main --head HEAD`
   - Expected evidence: exit `0`, `check-verifier-tests: 0 findings`.
4. **Gate G3 (mutation gate inputs):**
   - `python3 -I scripts/mutation-gate-inputs.py check --base origin/main --head HEAD`
   - Expected evidence: exit `0`, `mutation-gate-inputs: pass`.
5. **Mutation runtime qualification:**
   - `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base origin/main --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`
   - Expected evidence: exit `0`, `"status": "qualified"`.
6. **Mutation unit tests:**
   - `python3 scripts/run-mutation-tests.py --start-dir tests/Parchwell.Verifier.Tests/Mutation --pattern 'test_c5_*.py'`
   - Expected evidence: exit `0`.

## Plan-check questions

- **(a) Effort scaling:** None. The change touches a fixed 2 files, adds a fixed 3-case theory, and requires 2 fixed manual red/green checks.
- **(b) Stricter or broader than authority:** None. The plan is strictly scoped to published-object reads for `manifest.json`, `completion.json`, and `journal.jsonl`; it does not broaden to candidate write timeouts or change the 30-second limit.
- **(c) Unmerged or external dependencies:** None. All depended-on types and members exist on `main` at `03018d5b32483dd1dfa92b47d0f33dddd1443693`.
- **(d) Dependent routes (all cited on `main` at `03018d5b32483dd1dfa92b47d0f33dddd1443693`):**
  1. `.NET tests (Parchwell.Verifier.Tests--rest)` in `.github/workflows/dotnet-verification.yml` (lines 45-87) and `scripts/dotnet-test-shards.tsv` (lines 1-19): accepts `ProducerSubjectJudgeHandlerTests` in the implicit `rest` shard.
  2. Gate G2 (`scripts/check-verifier-tests.py`, lines 1026-1085 and 1281-1289): allows `.cs` files and files under `tests/Parchwell.Verifier.Tests/Mutation/`, and accepts the PR when existing test methods, assertions, `LedgerFaults()`, `Ledger`, and setup keys are unchanged (R5).
  3. Gate G3 (`scripts/mutation-gate-inputs.py`, lines 366-374 and 423-438): accepts renewed `c5-runtime-qualification.json` when `budget_seconds` is an integer not raised above `main` (R6).
  4. Gate G4 (`scripts/build-file-gate.py`, lines 1-14): no build file (`.csproj`, `.sln*`, `packages.lock.json`) is changed, so G4 passes.
  5. Gate G5 (`scripts/check-tests.py`, lines 63-80): skips `tests/Parchwell.Verifier*` (leaves verifier tests to G2).
  6. Mutation runtime qualification (`tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py`, lines 955-975, 5494-5502, 5655-5665, 5694-5697): accepts the changed shared test file once `c5-runtime-qualification.json` is renewed via `renew` (R6).
  7. Docs skip gate (`scripts/docs-skip-gate.py`, lines 1-19): classifies the diff as non-docs-only so the required `.NET verification` jobs run.
- **(e) Check inputs:** `none`. No production validator, verifier predicate, shape or schema check, or gate is added or changed.
- **(f) Rule text moved from startup-read files:** `none`. No file listed in `docs/engineering/startup-budgets.md` is changed.

## Deferred work

- **Post-merge mutation acceptance run on `main`:**
  - **Evidence:** `tests/Parchwell.Verifier.Tests/ProducerSubject/ProducerSubjectJudgeHandlerTests.cs` appears in `shared_inputs` in `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` (line 379).
  - **Verdict path and why deferral is permitted:** Not part of a #1049 verdict; under `docs/agents/factory-scenarios.md` "Evidence pack", mutation acceptance runs on `main` only after merge.
  - **Responsible session / successor action:** Control session or post-merge operator dispatches the applicable run on `main`.
  - **Execution stage and prerequisites:** After this PR merges to `main`, with `c5-runtime-qualification.json` renewed by R6.
  - **Workload bound and exhaustion action:** 1 eligible `verifier-c5-mutation-scoped.yml` run or 1 full `verifier-c5-mutation.yml` run; if failed or incomplete, open a fix issue.
  - **Completion evidence:** `summary.json` naming a commit on `main` that includes the merge commit, with `measurement_complete: true` and `break_passed: true`.
  - **Gate blocked:** Subsequent evidence-pack publication until the applicable mutation run passes.

## Sources

- Issue #1049 body and comment `8146666354`.
- Repository files at `03018d5b32483dd1dfa92b47d0f33dddd1443693` listed in the reading list below.
- Plan rule 1 (external Kafka, librdkafka, Confluent.Kafka, or Azure Event Hubs behavior): none relied on.

## Reading list

```reading-list
base 03018d5b32483dd1dfa92b47d0f33dddd1443693
change tests/Parchwell.Verifier.Tests/ProducerSubject/ProducerSubjectJudgeHandlerTests.cs
change tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json
section src/Parchwell.Verifier/VerifyRun/ProducerSubject/ProducerSubjectJudgeHandler.cs lines 14-19
section src/Parchwell.Verifier/VerifyRun/ProducerSubject/ProducerSubjectJudgeHandler.cs lines 97-112
section src/Parchwell.Verifier/VerifyRun/ProducerSubject/ProducerSubjectJudgeOptions.cs lines 32-48
section tests/Parchwell.Verifier.Tests/ProducerSubject/ProducerSubjectJudgeHandlerTests.cs lines 143-161
section tests/Parchwell.Verifier.Tests/ProducerSubject/ProducerSubjectJudgeHandlerTests.cs lines 312-336
section tests/Parchwell.Verifier.Tests/Support/KafkaSessionTestSupport.cs lines 149-185
section tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json lines 379-379
section .github/CODEOWNERS lines 16-16
section .github/workflows/dotnet-verification.yml lines 45-87
section scripts/dotnet-test-shards.tsv lines 1-19
section scripts/check-verifier-tests.py lines 1026-1085
section scripts/check-verifier-tests.py lines 1281-1289
section scripts/mutation-gate-inputs.py lines 366-374
section scripts/mutation-gate-inputs.py lines 423-438
section scripts/build-file-gate.py lines 1-14
section scripts/check-tests.py lines 63-80
section scripts/docs-skip-gate.py lines 1-19
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 955-975
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 5494-5502
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 5655-5665
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 5694-5697
section docs/agents/antigravity.md heading Plan check
section docs/agents/factory-scenarios.md heading Evidence pack
section docs/engineering/startup-budgets.md lines 1-10
section scripts/run-mutation-tests.py lines 1-10
section AGENTS.md heading Handoffs
```

## Open questions for Hari

None

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement, or the scope.
