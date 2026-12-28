# test-gaps contract-grade plan (issue #1051)

This plan adds seven targeted tests across five existing test files so that breaking any one of the seven rules named in issue #1051 makes at least one test fail. No production code, chart schema, or existing test is modified. All seven rules already hold on `main`; this pull request closes the test-coverage gaps and proves each gap is closed by breaking one rule at a time in a scratch working copy.

- Base commit on `main`: `03018d5b32483dd1dfa92b47d0f33dddd1443693`
- Size estimate: 6 files changed (5 test files plus the renewed `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`), about 120 test lines added plus qualification renewal entries, 0 test lines deleted (estimate, 2026-12-28; basis: six new xUnit test methods across four C# test files, one new refusal case in `charts/parchwell/tests/test_producer_subject_chart.py`, and renewal of one `shared_inputs` hash in `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`).
- Merge authority: Hari-only path because `tests/Parchwell.Verifier.Tests/Judge/ConsumerPhaseJudgeTests.cs` matches `Parchwell.Verifier*/` in `.github/CODEOWNERS`.

## Goal and authority

Quoted verbatim from issue #1051:

> ## Outcome
>
> Breaking any one of these seven rules makes at least one test fail.
>
> ## Acceptance criteria
>
> - If the publisher stops waiting for a running producer to end, at least one test fails.
> - If `prepared` is written after the `Produce` call, at least one test fails.
> - If a failed journal writer no longer ends the run with an error, at least one test fails.
> - If a role that does not match the command is accepted, at least one test fails.
> - If the judge accepts a K04 block whose `absolute_a` differs from the sum of its rows while every other total is consistent, at least one test fails.
> - If the judge accepts a K04 `consumer_errors` record with an extra key, at least one test fails.
> - If the chart accepts `runtime.producer_subject` on an unrelated scenario, at least one test fails.
> - Each of the seven is shown by breaking that rule alone and naming the test that fails.
> - With the code unchanged, these tests pass in the repository's Linux verification.
> - The behaviour of the producer subject, its publisher, the phase judge and the chart does not change.
> - No existing test assertion is loosened, skipped or deleted without an equal or stricter one in its place.

Authorities in creation order:

1. Issue #1051 body (`updated_at: 2026-12-28T10:04:43Z`, author `haripraghash-bot`, trusted): `Outcome` and `Acceptance criteria` bind.
2. Comment `8146671890` (`created_at: 2026-12-28T10:04:40Z`, author `haripraghash`, trusted): `Tool: Antigravity`.
3. Label event `40968865428` (`2026-12-28T10:04:43Z`, actor `haripraghash`): `ready-for-agent`.
4. No `## Decision` or `## Approval` comments exist on issue #1051.

Approval note: `tests/Parchwell.Verifier.Tests/Judge/ConsumerPhaseJudgeTests.cs` is a Hari-only path (`Parchwell.Verifier*/` in `.github/CODEOWNERS`), and plans checked by an Antigravity subagent require Hari's `## Approval` under `docs/agents/antigravity.md` "Plan check".

Downstream dependency: because `tests/Parchwell.Verifier.Tests/Judge/ConsumerPhaseJudgeTests.cs` is a mutation input (`shared_inputs`), `docs/agents/factory-scenarios.md` "Evidence pack" line 20 requires a passing applicable `verifier-c5-mutation.yml` (or eligible scoped) run on `main` covering the merge commit before future evidence-pack publication (not a blocker to this PR's merge or issue #1051's outcome).

## Scope

### Files allowed to change

1. `tests/Parchwell.LoadGen.Tests/ProducerSubject/ProducerSubjectPublisherTests.cs`
2. `tests/Parchwell.LoadGen.Tests/ProducerSubject/ProducerSubjectRunTests.cs`
3. `tests/Parchwell.LoadGen.Tests/ProducerSubject/ProducerSubjectOptionsTests.cs`
4. `tests/Parchwell.Verifier.Tests/Judge/ConsumerPhaseJudgeTests.cs`
5. `charts/parchwell/tests/test_producer_subject_chart.py`
6. `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` (renewed via `c5_runtime.py renew` for the updated `ConsumerPhaseJudgeTests.cs` SHA-256 only, keeping `budget_seconds` unchanged).

### Paths that must not change

- All files under `src/`, `charts/parchwell/values.schema.json`, `charts/parchwell/templates/`, `scenarios/`, `results/`, `docs/`, `.github/`, `scripts/`, `infra/`, `*.csproj`, `Directory.*.props`, `*.sln*`, and `skills-lock.json`.
- Within the five allowed test files: no existing test method, `[InlineData]` case, helper, or assertion may be edited, renamed, skipped, loosened, or deleted. Only new test methods (in the four C# files) and one new yielded case in `refusals()` (in `charts/parchwell/tests/test_producer_subject_chart.py`) are added.

## External contracts

No wire format, JSON schema, CLI flag, configuration key, or Kafka client setting is changed. The new tests assert only existing contract literals already on `main`:

- `ProducerSubjectPublisher`:
  - Blob order: `["registration.json", "journal.jsonl", "manifest.json", "completion.json"]`.
  - Manifest fields: `producer_process: "ended"`, `journal_status: "published"`, `journal_bytes: 24`.
  - Poll interval: `250 ms` (`TimeSpan.FromMilliseconds(250)`).
- `ProducerSubjectRun`:
  - Main-writer journal kinds: `registration`, `window_start`, `prepared` (with `index`), `accepted` (with `index`), `window_end`, `producer_end`.
  - Writer-fault exception: `InvalidOperationException` with exact message `"k03_producer_subject_writer_failed"`.
- `ProducerSubjectOptions`:
  - Role-mismatch exception: `InvalidOperationException` with exact message `"k03_producer_subject_configuration_invalid:Role"`.
- `ConsumerPhaseJudge` / `ConsumerPhaseEvidence`:
  - Repeat check key: `checks.j3_verifier_receipt` (`bool`).
- Chart `helm template`:
  - Schema refusal exits with nonzero return code and empty stdout.

## Requirements

- **R1 (Publisher waits for running producer).** WHEN `ProducerSubjectPublisher.PublishAsync` observes a running producer PID (found on the first search with `findAfter: 0`, then two consecutive non-zombie reads with the same start time ticks `100`, states `'R'` then `'S'`, before returning `null`), and the 24-byte journal file (`"{\"kind\":\"registration\"}\n"`) is written only during the second poll wait just before the producer ends, THEN at both poll waits `PublishAsync` is not yet completed and `store.Blobs` holds only `["registration.json"]`; after `PublishAsync` completes, `store.Blobs` holds `["registration.json", "journal.jsonl", "manifest.json", "completion.json"]`, `delay` ran exactly `2` times, `clock.Elapsed` equals `500 ms`, `manifest.producer_process` equals `"ended"`, `manifest.journal_status` equals `"published"`, and `manifest.journal_bytes` equals `24`.
- **R2 (`prepared` written before `Produce` call).** WHEN `ProducerSubjectRun.Execute` runs a three-message `from_start` window (`Load()`, message indices `0`, `1`, `2`) and the test reads `MainKinds()` from the journal file inside each `FakeProducer.OnProduce` callback, THEN at call `0` `MainKinds()` equals `["registration", "window_start", "prepared 0"]`, at call `1` equals `["registration", "window_start", "prepared 0", "accepted 0", "prepared 1"]`, at call `2` equals `["registration", "window_start", "prepared 0", "accepted 0", "prepared 1", "accepted 1", "prepared 2"]` (so `accepted i` is absent during call `i`), and `Execute` returns `0`.
- **R3 (Background journal writer failure ends run).** WHEN a `ProducerSubjectJournal` constructed with a `beforeLock` hook throws `IOException("synthetic_writer_failure")` for a background writer (`"sampler"` or `"delivery"`, while `"main"` writes succeed), and the test ensures that writer runs before `Stop` (for `"delivery"`, by delivering message `0` inside `OnProduce` or `onSleep`; for `"sampler"`, by waiting on a signal set inside `beforeLock` before completing the window), THEN `ProducerSubjectRun.Execute` throws `InvalidOperationException` with exact message `"k03_producer_subject_writer_failed"` and inner exception `IOException` with message `"synthetic_writer_failure"`, `producer.Disposed` is `true`, and `MainKinds()` does not contain `"producer_end"`.
- **R4 (Mismatched command role refused as `Role`).** WHEN `ProducerSubjectOptions.Read` receives a complete valid environment for `"publisher"` (including `ProcessLifetimeSeconds="840"`) with command role `"producer"`, or a complete valid environment for `"producer"` (including `ProcessLifetimeSeconds="600"`) with command role `"publisher"`, THEN `Read` throws `InvalidOperationException` with exact message `"k03_producer_subject_configuration_invalid:Role"`.
- **R5 (K04 `absolute_a` matches row sum independently of `resolutions`).** WHEN `JudgeK04("C1", ...)` judges a repeat-2 K04 block whose `subject.dns.absolute_a` and `subject.dns.resolutions` are both set to `57` (one below row sum `58`) or both set to `59` (one above row sum `58`) while every other field and total (`absolute_aaaa=58`, `search_a=232`, `search_aaaa=232`, `event_hubs=580`, `other=9`) remains valid and equal to its row sum, THEN repeat `2` has `checks.j3_verifier_receipt == false` and repeat `1` has `checks.j3_verifier_receipt == true`.
- **R6 (K04 `consumer_errors` rejects extra key).** WHEN `JudgeK04("C1", ...)` judges a repeat-2 K04 block whose `subject.consumer_errors` or `witness.consumer_errors` gains an extra key `"extra": 1` while `rows`, `fatal_rows`, `codes`, and all other fields remain valid, THEN repeat `2` has `checks.j3_verifier_receipt == false` and repeat `1` has `checks.j3_verifier_receipt == true`.
- **R7 (Chart refuses `runtime.producer_subject` on unrelated scenario).** WHEN `charts/parchwell/tests/test_producer_subject_chart.py` renders a copy of `FIXTURE` (`scenario_id: "A01"`, `configuration_id: "C0"`, `runtime.mode: "loadgen"`, `runtime.phase: "C0"`, `runtime.repeat: 1`, `runtime.bounds: DEFAULTS`) with `runtime.producer_subject: {"memory_limit_mib": 512, "stall_mode": "after_warmup"}`, THEN `helm template` exits with nonzero return code and empty stdout.
- **R8 (Single-rule fault-injection proof in PR description).** WHEN each of the seven rules is broken alone on a temporary uncommitted working copy (matching the seven mutations in issue #1051's table), THEN the corresponding named test from the test map fails; each temporary mutation is reverted immediately after recording the failing test name, and the PR description records each proof (file/line, mutation, command, failing test name) under `docs/agents/pull-requests.md` rule 8.
- **R9 (Renew C5 runtime qualification).** WHEN `tests/Parchwell.Verifier.Tests/Judge/ConsumerPhaseJudgeTests.cs` is updated with the new R5 and R6 tests and committed, THEN `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` is renewed by running `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py renew --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json --basis "Issue #1051 (test-gaps): two new K04 verifier tests in ConsumerPhaseJudgeTests.cs; no target source changes."` and committed, keeping `budget_seconds` unchanged, before running `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base origin/main --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` and `python3 -I scripts/mutation-gate-inputs.py check --base origin/main --head HEAD` so both pass.

## Invariants and safety rules

- Production code and chart schema stay byte-for-byte identical to `origin/main` (`git diff origin/main -- src/ charts/parchwell/values.schema.json` is empty).
- No existing test method, `[InlineData]` case, helper, or assertion is modified, loosened, skipped, or deleted (preserving the acceptance criteria and gates G2 and G5).
- No new project, assembly reference, NuGet package, or Azure workflow run is introduced.
- All new C# tests use `Given_When_Then` naming (`docs/engineering/dotnet.md`), compile with warnings as errors, and pass `TestContext.Current.CancellationToken` to async waits.
- Temporary fault-injection edits for R8 are never committed or pushed.

## Test map

| Req | File | New test / case | Inputs & boundaries | Literal expected values | Single-rule break that must fail it |
|---|---|---|---|---|---|
| R1 | `tests/Parchwell.LoadGen.Tests/ProducerSubject/ProducerSubjectPublisherTests.cs` | `Given_ARunningProducer_When_Publishing_Then_PublicationWaitsUntilTheProducerEnds` | `ScriptedProcesses(findAfter: 0, new('R', 100), new('S', 100), null)`; write 24-byte journal on poll wait 2 before returning from delay | At both poll waits: `publishing.IsCompleted == false`, `Names == ["registration.json"]`. After completion: `pollCount == 2`, `clock.Elapsed == 500 ms`, `Names == ["registration.json", "journal.jsonl", "manifest.json", "completion.json"]`, `manifest.producer_process == "ended"`, `manifest.journal_status == "published"`, `manifest.journal_bytes == 24` | `src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectPublisher.cs` line 59: reverse `current.StartTimeTicks == first!.StartTimeTicks` |
| R2 | `tests/Parchwell.LoadGen.Tests/ProducerSubject/ProducerSubjectRunTests.cs` | `Given_ThreeMessages_When_ProduceIsCalled_Then_PreparedIsAlreadyInTheJournalBeforeAccepted` | `from_start`, `Load()` (3 messages), snapshot `MainKinds()` inside `FakeProducer.OnProduce` for calls 0, 1, 2 | Call 0: `["registration", "window_start", "prepared 0"]`; Call 1: `["registration", "window_start", "prepared 0", "accepted 0", "prepared 1"]`; Call 2: `["registration", "window_start", "prepared 0", "accepted 0", "prepared 1", "accepted 1", "prepared 2"]`; `exit == 0` | `src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectRun.cs` lines 163-186: move `main.Append("prepared", ...)` after `producer.Produce(...)` |
| R3 | `tests/Parchwell.LoadGen.Tests/ProducerSubject/ProducerSubjectRunTests.cs` | `Given_ABackgroundWriterFails_When_Run_Then_RunThrowsWriterFailedAndWritesNoProducerEnd` with `[InlineData("sampler")]`, `[InlineData("delivery")]` | `ProducerSubjectJournal` `beforeLock` throws `IOException("synthetic_writer_failure")` for matching writer name; ensure writer runs before `Stop` | Throws `InvalidOperationException("k03_producer_subject_writer_failed")` with `InnerException` of type `IOException("synthetic_writer_failure")`; `producer.Disposed == true`; `MainKinds()` does not contain `"producer_end"` | `src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectRun.cs` lines 311-314: make `ThrowIfWriterFaulted()` a no-op |
| R4 | `tests/Parchwell.LoadGen.Tests/ProducerSubject/ProducerSubjectOptionsTests.cs` | `Given_ValidSettingsForTheOtherRole_When_Read_Then_RefusedAsRole` with `[InlineData("publisher", "producer")]`, `[InlineData("producer", "publisher")]` | `ProducerSubjectFixture.Environment(envRole)` passed to `ProducerSubjectOptions.Read(environment, commandRole)` | Throws `InvalidOperationException` with exact message `"k03_producer_subject_configuration_invalid:Role"` | `src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectOptions.cs` line 118: remove `&& (role is null || value == role)` |
| R5 | `tests/Parchwell.Verifier.Tests/Judge/ConsumerPhaseJudgeTests.cs` | `Given_AK04BlockWhoseAbsoluteAAndResolutionsDifferFromTheRows_When_Judged_Then_J3FailsForThatSlot` with `[InlineData(57)]`, `[InlineData(59)]` | `JudgeK04("C1", ...)` setting both `subject.dns.absolute_a` and `subject.dns.resolutions` to `value` (row sum is `58`) | Repeat 2 `checks.j3_verifier_receipt == false`; repeat 1 `checks.j3_verifier_receipt == true` | `src/Parchwell.Verifier/Judge/ConsumerPhaseEvidence.cs` line 490: remove `Total("absolute_a") == Sum(row => row is { Class: "absolute", Type: "A" })` |
| R6 | `tests/Parchwell.Verifier.Tests/Judge/ConsumerPhaseJudgeTests.cs` | `Given_AK04ConsumerErrorsWithAnExtraKey_When_Judged_Then_J3FailsForThatSlot` with `[InlineData("subject")]`, `[InlineData("witness")]` | `JudgeK04("C1", ...)` setting `k04[member]["consumer_errors"]["extra"] = 1` | Repeat 2 `checks.j3_verifier_receipt == false`; repeat 1 `checks.j3_verifier_receipt == true` | `src/Parchwell.Verifier/Judge/ConsumerPhaseEvidence.cs` line 475: remove `!HasExactly(errors, ["rows", "fatal_rows", "codes"])` |
| R7 | `charts/parchwell/tests/test_producer_subject_chart.py` | New case yielded by `refusals()` | `deepcopy(FIXTURE)` with `runtime['bounds'] = deepcopy(DEFAULTS)` and `runtime['producer_subject'] = {'memory_limit_mib': 512, 'stall_mode': 'after_warmup'}` | `helm template` exits with `returncode != 0` and empty stdout | `charts/parchwell/values.schema.json` line 991: remove `{ "required": ["producer_subject"] }` |

## Deployment assumptions

None.

## Acceptance commands

On macOS (partial runs, cited as partial runs under `docs/agents/session-rules.md` rule 13):

- `./scripts/mac-checks.sh --project Parchwell.LoadGen.Tests --project Parchwell.Verifier.Tests` (the fast tier of both projects passes with zero failures and zero skips; none of the four modified C# test files carries a `Trait` attribute, so the new tests run in this tier).
- `./scripts/mac-checks.sh --group chart` (`check-offline.sh`, including `test_producer_subject_chart.py` and `kubeconform`, passes).

On Linux / hosted CI (final pre-merge gates):

- `.NET verification` workflow (`.github/workflows/dotnet-verification.yml`) passes on the final PR head, including:
  - `Parchwell.LoadGen.Tests--rest`
  - `Parchwell.Verifier.Tests--rest`
  - `Check verifier tests against main` (`python3 -I scripts/check-verifier-tests.py`, 0 findings)
  - `Check other tests against main` (`python3 -I scripts/check-tests.py`, 0 findings)
  - `Mutation runtime qualification` (`scripts/mutation-gate-inputs.py`, `test_c5_*.py`, and `c5_runtime.py check`, pass)
  - `Lifecycle verification` (`bash infra/scripts/lifecycle/check-offline.sh`, including `charts/parchwell/tests/check.sh`)
- `Codex review gate` passes on the final PR head.

Local checks before PR / cold review:

- `python3 -I scripts/check-verifier-tests.py` exits `0` with `0 findings`.
- `python3 -I scripts/check-tests.py` exits `0` with `0 findings`.
- `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base origin/main --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` exits `0`.
- `python3 -I scripts/mutation-gate-inputs.py check --base origin/main --head HEAD` exits `0` (`mutation-gate-inputs: pass`).
- `npm run check:docs` passes (or explains any warning in untouched files with one blanket line).
- `git diff origin/main -- src/ charts/parchwell/values.schema.json` is empty.
- R8 single-rule fault-injection checks: apply each mutation from the test map alone, run the corresponding named test (e.g., `dotnet test` with `--filter` or `python3 charts/parchwell/tests/test_producer_subject_chart.py`), verify that the named test fails, revert the mutation with `git checkout -- <file>`, and record all seven proofs in the PR description.

## Plan-check questions (a) to (f)

- **(a) Effort scaling with an unknown number:** None. The plan covers exactly seven fixed rules, five test files, seven new tests/cases, and seven single-rule fault-injection proofs.
- **(b) Stricter or broader than authority:** None. Every requirement maps directly to one bullet in issue #1051's `Acceptance criteria`. Testing both background writers for R3 (`"sampler"` and `"delivery"`), both roles for R4 (`"publisher"` as `"producer"` and `"producer"` as `"publisher"`), both sides of the boundary for R5 (`57` and `59` around row sum `58`), and both K04 members for R6 (`"subject"` and `"witness"`) exercises the exact seven rules cleanly without broadening the outcome or modifying production code.
- **(c) Tests or checks depending on code/data not on `main` or in the PR:** None. All seven tests exercise code already on `main` at `03018d5b32483dd1dfa92b47d0f33dddd1443693` and helpers already in the five test files.
- **(d) Routes the plan depends on:**
  - `Docs skip gate`: `.github/workflows/dotnet-verification.yml` lines 15-46 and `scripts/docs-skip-gate.py` lines 136-167 and 190. Because test files are not allowlisted docs, `docs_only` is `false` and test jobs run.
  - `.NET tests`: `.github/workflows/dotnet-verification.yml` lines 47-141 and `scripts/dotnet-test-shards.tsv` lines 1-19. The new C# tests run in shards `Parchwell.LoadGen.Tests--rest` and `Parchwell.Verifier.Tests--rest`.
  - `Check verifier tests against main` (Gate G2): `.github/workflows/dotnet-verification.yml` lines 274-277 and `scripts/check-verifier-tests.py` lines 39-58, 136-142, 1040-1088. Adding new test methods in `tests/Parchwell.Verifier.Tests/Judge/ConsumerPhaseJudgeTests.cs` without modifying, renaming, skipping, or deleting any existing test method, `[InlineData]` case, helper, or assertion passes G2.
  - `Check other tests against main` (Gate G5): `.github/workflows/dotnet-verification.yml` lines 278-281 and `scripts/check-tests.py` lines 67-80, 89, 801-844. Adding new C# test methods under `tests/Parchwell.LoadGen.Tests/` without removing assertions/cases or adding skips passes G5. `charts/parchwell/tests/test_producer_subject_chart.py` is outside `tests/`, so `path_class` returns `None` and G5 ignores it.
  - `Mutation runtime qualification` / `Reject weakened mutation gate inputs` (Gate G3): `.github/workflows/dotnet-verification.yml` lines 199-245 and 263-273, `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` lines 386-391 (`NON_RENEWABLE` excludes `ConsumerPhaseJudgeTests.cs`), lines 955-1005 (`input_maps` hashes `ConsumerPhaseJudgeTests.cs` as a `shared_input`), lines 1412-1416 (`K03H_SHARED_PINS` excludes `ConsumerPhaseJudgeTests.cs`), lines 2500-2550 (`provenance_errors`), and lines 5584-5700 (`renew` and `renew_v2` renew `shared_inputs` and `timing_inputs.*.assessments.shared_inputs` and run `check` before writing). Requirement R9 renews `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` without changing `budget_seconds`, which Gate G3 (`scripts/mutation-gate-inputs.py` lines 341-374) and Gate G2 (`scripts/check-verifier-tests.py` lines 56-58, allowing files under `tests/Parchwell.Verifier.Tests/Mutation/`) both accept.
  - `Build-file gate` (Gate G4): `.github/workflows/dotnet-verification.yml` lines 159-198. No `.csproj`, `Directory.*.props`, or lock file is touched.
  - `Lifecycle verification`: `.github/workflows/dotnet-verification.yml` lines 381-467, `infra/scripts/lifecycle/check-offline.sh` line 210, and `charts/parchwell/tests/check.sh` line 20. Runs `charts/parchwell/tests/test_producer_subject_chart.py`, which picks up the new `refusals()` case.
  - `Check startup read budgets`: `.github/workflows/dotnet-verification.yml` lines 356-357 and `docs/engineering/startup-budgets.md` lines 1-60. No startup-budget file is modified.
  - `Codex review gate`: `.github/workflows/dotnet-verification.yml` lines 468-486 (`docs/agents/factory-implementation.md` line 36). Required status check; satisfied by Codex review on the final PR head.
- **(e) Input sources for new/changed checks:** `none`. No validator, verifier predicate, shape/schema check, or gate is added or changed.
- **(f) Rule text moved out of startup-budget files:** `none`. No rule text is deleted from any startup-budget file.

## Sources

- Issue #1051 (`https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1051`), body updated `2026-12-28T10:04:43Z`.
- Repository files read at `03018d5b32483dd1dfa92b47d0f33dddd1443693` (listed in Reading list below).

## Reading list

```reading-list
base 03018d5b32483dd1dfa92b47d0f33dddd1443693
change tests/Parchwell.LoadGen.Tests/ProducerSubject/ProducerSubjectPublisherTests.cs
change tests/Parchwell.LoadGen.Tests/ProducerSubject/ProducerSubjectRunTests.cs
change tests/Parchwell.LoadGen.Tests/ProducerSubject/ProducerSubjectOptionsTests.cs
change tests/Parchwell.Verifier.Tests/Judge/ConsumerPhaseJudgeTests.cs
change charts/parchwell/tests/test_producer_subject_chart.py
change tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json
section src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectPublisher.cs lines 1-86
section src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectRun.cs lines 1-343
section src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectJournal.cs lines 1-149
section src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectOptions.cs lines 1-162
section src/Parchwell.Verifier/Judge/ConsumerPhaseEvidence.cs lines 450-550
section charts/parchwell/values.schema.json lines 960-1040
section charts/parchwell/tests/fixture.yaml lines 1-24
section tests/Parchwell.LoadGen.Tests/ProducerSubject/ProducerSubjectPublisherTests.cs lines 1-183
section tests/Parchwell.LoadGen.Tests/ProducerSubject/ProducerSubjectRunTests.cs lines 1-322
section tests/Parchwell.LoadGen.Tests/ProducerSubject/ProducerSubjectOptionsTests.cs lines 1-173
section tests/Parchwell.LoadGen.Tests/ProducerSubject/ManagedOutOfMemoryTests.cs lines 1-160
section tests/Parchwell.LoadGen.Tests/ProducerSubject/ProducerSubjectFixture.cs lines 1-113
section tests/Parchwell.Verifier.Tests/Judge/ConsumerPhaseJudgeTests.cs lines 1440-1620
section charts/parchwell/tests/test_producer_subject_chart.py lines 1-100
section charts/parchwell/tests/test_producer_subject_chart.py lines 230-338
section charts/parchwell/tests/test_chart.py lines 1-100
section charts/parchwell/tests/check.sh lines 1-21
section infra/scripts/lifecycle/check-offline.sh lines 1-212
section .github/CODEOWNERS lines 1-19
section .github/workflows/dotnet-verification.yml lines 1-554
section scripts/docs-skip-gate.py lines 136-195
section scripts/dotnet-test-shards.tsv lines 1-19
section scripts/check-verifier-tests.py lines 1-65
section scripts/check-verifier-tests.py lines 130-150
section scripts/check-verifier-tests.py lines 1035-1100
section scripts/check-tests.py lines 60-95
section scripts/check-tests.py lines 800-850
section scripts/mutation-gate-inputs.py lines 341-374
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 386-391
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 955-1005
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 1412-1416
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 2500-2550
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 5584-5700
section tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json lines 340-355
section scripts/mac-checks.sh lines 1-30
section package.json lines 1-18
section docs/agents/factory-implementation.md lines 25-45
section docs/agents/factory-scenarios.md lines 1-30
section AGENTS.md heading Handoffs
section skills-lock.json lines 1-5
section docs/engineering/startup-budgets.md lines 1-60
section docs/engineering/dotnet.md heading Testing
section docs/agents/antigravity.md heading Plan check
section docs/agents/pull-requests.md heading Rules
section docs/agents/session-rules.md heading Rules
```

## Open questions for Hari

None.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement, or the scope.
