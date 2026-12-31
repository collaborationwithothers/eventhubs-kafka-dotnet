Revision: 2

Changes since revision 1 (`a5b2b4684647d8266a9889d0990f46f70b3833a5`), for its [plan check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8251152374):
- F1: Q2 no longer says that only the counting is new. 30 harness files changed since the smoke. Run 2 now needs a reading of that diff, and Q2 asks for it.
- F2: the client report has null for a repeat that has no totals.
- F3: a defect in the totals gets its own reason, `v2_error_totals`, so it cannot hide a security finding. Gate point 2 looks at the sends again.
- F4: the check's text for the defect test is applied.
- F5: E1 cites Microsoft's port number for AKS nodes and its statement on closed connections.
- The reading list and the smaller points are corrected.

F1 to F3 change a gate and a contract, so this revision gets a new check.

# Plan: let the A06 client finish when it reports thousands of errors

The A06 smoke gave no evidence for the refused client, because each repeat stopped at its 33rd error, within 2.7 s. This plan makes an A06 repeat keep its first 32 errors in full, and count all of them by text, until the send itself ends. One pull request does that. One Azure run of A06 then gives the evidence for its verdict.

**Read this first.**
- **A higher limit is the wrong fix.** The client retries about every 50 ms, and the librdkafka source gives no reason for that to slow down (section 9, L2). That is about 4400 to 5800 errors for each repeat (estimate of 2026-12-31, from the smoke's mean gaps over 300 s).
- **No verdict rule and no `expected.yaml` changes.** One line of A06's approved text needs your reading (Q1).
- **I recommend no second smoke, but it is a real choice.** On this route a smoke runs the same Jobs for the same time as a batch, and its outcomes are never published. The harness around the client has changed since the first smoke (Q2).
- **The retries may use up the node's outbound ports.** That is a new named risk (E1, Q3).
- **A05, D01 and D03 do not change.** The plan holds whether A05 runs alone first or not.

Base commit: `main` at `9dc28e553be36c8f218b8742608e7abb8c744851`. Every repository citation is read at that commit. Plan branch: `claude/1103-plan`.

## 1. Goal and authority

The issue's `Outcome`, quoted:

> Two published results say what a Kafka client reports, and when, in two network faults: port 9093 is blocked before it first connects, and the namespace name resolves to the public address while public access is off. The first also says whether anything answers on port 9092.

The issue's `Acceptance criteria`, quoted and numbered by this plan:

> 1. Each fault has a control in the same run that connects normally.
> 2. Each result gives the error codes and texts the client reported and the time to the first one.
> 3. The A05 result claims a blocked path only. It says that no NSG was tested, although the inventory row names one.
> 4. The A05 result says on which address port 9092 was tried, and does not claim more.
> 5. The A06 result shows evidence that the client really used the public address, and says whether a TCP connection to it succeeded.
> 6. The A06 result says that it tests the effect, not the cause of a wrong DNS answer.
> 7. Where a result differs from docs/blueprint.md, the difference is reported and not hidden.
> 8. Neither fault reaches any pod other than the one under test. Public access stays off, and the real DNS records and private endpoint do not change.
> 9. Every Azure run is named, with its cap, in an approved plan or in a decision by Hari.
> 10. Hari has approved each expected outcome before the dispatch, and each verdict after it.

This plan serves the A06 half. Criterion 1 is met by A06 C0 in the same run. Criterion 2 by 3.1 and 3.3. Criterion 5 by the connection record and gate point 4 (section 8). Criterion 8 by section 5 and E1. Criterion 9 by section 8. Criteria 6, 7 and 10 bind the verdict plan. Criteria 3 and 4 concern A05 and stay with the [a05-a06 plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8232994298).

Goal. After the pull request merges and the batch run ends, the evidence for the A06 verdict exists, or the reason why it does not is recorded.

Authority, in creation order (`python3 scripts/decision-log.py --issue 1103`, 2026-12-31):
- The issue body.
- [Approval 8234385584](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8234385584), confirmed: the a05-a06 plan, both expected outcomes, and the three #1099 decisions it adopts. Its point 3 accepted "D3 for A06, 32 recorded errors are too few for a client that the service refuses" until the smoke tested it. The smoke showed that the risk is real.
- [Decision 8247050608](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8247050608), confirmed: a budget of one smoke and one batch. The smoke is used.
- [Decision 8248232261](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8248232261): for that batch run only, the control session judges the diff since the smoke.

Evidence, not authority: [the open request 8250705246](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8250705246), on running A05 alone, and [status note 8250754092](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8250754092). Section 10 answers the note's points.

Predecessors. The pull requests of #1102 and the four of the a05-a06 plan have merged.

Approval route. Reserved to Hari (docs/agents/factory-control.md "Plan approval"): the plan changes `src/Parchwell.Verifier/` (item 2) and names a new run that reaches Azure (item 4). The approval needs his thumbs-up, because it authorizes a run that uses `parchwell-scenarios`.

### What the smoke measured

Run [52926437930](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52926437930), 2026-12-31, on `7d750b406cfaaeb5badfe3039b61a38122b3da12`; artifact `probe-batch-pods` (18319022057), file `client-report.json` of each `action` Job; computed by script.

- A06 C1: 160 errors in five repeats. 155 have code 29, "SASL authentication error: The request was rejected by firewall checks." 5 have code -187, "1/1 brokers are down". Without the ending "(after 1ms in state AUTH_REQ)", these are 2 distinct texts.
- A06 C1, mean gap from the second error to the last, by repeat: 68.8, 51.3, 54.1, 51.5 and 51.6 ms. No repeat reached a terminal result.
- A05 C1 and C2: 10 errors in each repeat, all code -187. Each send ended with code -192 after 300105 to 300167 ms.

## 1a. Plan template

```
Item: A06 Private DNS resolves the public address with public access disabled
Hypothesis: H_tcp_open and H_kafka_refused, as scenarios/A06/expected.yaml holds them
Decision rules: scenarios/A06/expected.yaml, unchanged
Configurations: C0 control, normal resolution; C1 the namespace name mapped to its public address in the action pod
Fault injected: C1 only, the existing host alias in the action Job's pod
Measures: as before, and client_error_totals (3.1)
Repeats: 5 per configuration, no replacement
Repeat timeline: section 8
Harness changes needed: 3.1 to 3.3
Enforced checks: 3.2
Expected outcome file: scenarios/A06/expected.yaml (approved, unchanged)
```

The run budget is in section 8. The approval must carry it as a `Dispatch extra budget:` line, because the gate reads extra runs only from a decision or an approval (docs/operations/dispatch-budget-gate.md).

## 2. Scope

One pull request, `a06-error-totals`. The client, the transfer and the judge change together, because the two readers refuse any capture with an unknown or a missing field.

Files allowed to change:
- `src/Parchwell.LoadGen/SingleActionV2/`: `ProbeV2Capture.cs`, `ProbeV2Wire.cs`, `ProbeV2Worker.cs`.
- `tests/Parchwell.LoadGen.Tests/SingleActionV2/`: `ProbeV2CaptureTests.cs`, `ProbeV2LifecycleTests.cs`.
- `src/Parchwell.Verifier/VerifyRun/SingleAction/`: `ProbeV2Wire.cs`, `ProbeV2Handler.cs` and the new `ProbeV2ErrorTotals.cs`.
- `tests/Parchwell.Verifier.Tests/SingleAction/`: `ProbeV2Fixture.cs`, `ProbeV2HandlerTests.cs` and the new `ProbeV2ErrorTotalsTests.cs`.
- `infra/scripts/phase/probe_v2.py`, `infra/scripts/phase/tests/test_probe_v2.py`.
- `docs/operations/single-action-contract.md`.
- `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, by `renew` only.

Paths that must not change: everything under `.github/`, `scenarios/`, `results/`, `infra/persistent/`, `infra/cluster/`, `infra/ephemeral/`, `charts/`, `docs/adr/` and `src/Parchwell.Kafka/`; `docs/blueprint.md`; both limits files (`docs/operations/probe-v2-runtime-limits.json`, `docs/operations/probe-v2-batch-3-limits.json`); `ProbeV2Options.cs` in both projects; and the two mutation targets `SingleActionRepeatJudgement.cs` and `SingleActionConfigurationJudgement.cs`.

Size: 15 files and 350 to 600 changed lines (estimate of 2026-12-31, from the edit sites and the test map, not a measurement).

## 3. External contracts

### 3.1 The capture field `client_error_totals`

The rule applies to a repeat that is `required`, in the `action` stage, of item A06, in both configurations. Call it a counted repeat. Its JSON has one more key, `client_error_totals`. Every other repeat of every item keeps exactly the keys it has today, without this one.

The value is a list, empty when the client raised no error. It has one entry for each distinct combination of `code`, `is_fatal`, `origin` and `text`, in the order of first occurrence, and at most 16 entries. Each entry has exactly:

| Key | Value |
|---|---|
| `code`, `is_fatal`, `origin` | as in `client_errors` |
| `text` | the error's `reason` without its ending, by the rule below |
| `count` | how many client errors had this combination, 1 to 2147483647 |
| `first_elapsed_ms`, `last_elapsed_ms` | the times of the first and the last of them |

**Text rule.** One ending that matches this expression is removed, and nothing else: ` \(after [0-9]+ms in state [A-Z0-9_]+(, [0-9]+ identical error\(s\) suppressed)?\)$`, where `$` is the end of the text. librdkafka adds that ending to broker errors (L3).

**What a counted repeat does with a client error**, in this order:
1. A `reason` over 1024 bytes stops the repeat, as today (`MaxErrorBytes`).
2. An error that would need a 17th entry stops the repeat, with the diagnostics `capture_limit` and `capture_rejected:MaxClientErrorTotals:observed=17:allowed=16`.
3. The totals count the error. When fewer than 32 errors are in `client_errors`, it is added there too. An error after the 32nd is only counted. It does not stop the repeat and adds no diagnostic.
4. A fatal error ends the repeat as it does today, wherever it falls. After the 32nd error it is in `error` and in the totals, but not in `client_errors`.

A counted repeat never gives `capture_rejected:MaxClientErrors`. Errors after the terminal result, in the 20 s statistics window and the cleanup, are still counted.

`client_errors`, its limit of 32, `schema_version` and every other key keep their meaning.

### 3.2 Checks

**Transfer.** `probe_v2.py` refuses the capture with its existing reason `v2_evidence_transport` when a counted repeat lacks the key or has null, when any other repeat has it, or when a value is not the closed shape of 3.1 with its types and bounds (`text` at most 1024 bytes). The archive uses the same function, so it accepts exactly the same captures.

**Judge.** For each repeat the judge applies these checks. A failure adds the new reason `v2_error_totals` to that repeat and makes it `invalid`. The reason is not `v2_wire`, because a repeat with `v2_wire` raises no security finding (`SingleActionConfigurationJudgement.cs` lines 365 and 367). An A06 C1 send that got through stays a security finding when only its totals are wrong.
1. The key is present on a counted repeat and absent on every other one.
2. There are at most 16 entries, and no two have the same combination.
3. In each entry `code` is not 0, `origin` is `local` or `broker`, `text` is at most 1024 bytes and has no ending of the text rule, `count` is at least 1, and 0 <= `first_elapsed_ms` <= `last_elapsed_ms`.
4. Each row of `client_errors` has an entry with its combination, by the text rule. That entry's `count` is at least the number of such rows, its first time equals the first such row's time, and its last time is not before the last such row's time. When `count` equals the number of rows, the last times are equal.
5. The counts add up to the number of rows when there are fewer than 32 rows, and to at least 32 when there are 32.
6. An entry that has no row exists only when there are 32 rows, and its first time is not before the last row's time.

A value of the wrong JSON type, a missing or an extra key, or a count that is not an Int32 fails in the reader, as any such defect does today: `v2_wire` for the whole capture. The transfer refuses such a capture first, so the judge then has none. Gate point 2 covers both.

The checks change no verdict rule. They make contradictory evidence unusable. The candidate, the receipt and the assessment keep their keys.

### 3.3 The client report

In `client-report.json` of an A06 `action` Job, each repeat gets the key `client_error_totals`: the same entries for a counted repeat, and null for a repeat that is not one, such as `not_attempted_cleanup`. In `text`, IPv4 addresses are replaced as they are in `reason`. The report of every other Job keeps its keys. `first_error_ms` keeps its rule. It stays right, because the first error is always recorded.

### 3.4 What the A06 result will say

The published A06 result gives, for each repeat: the first 32 errors with code, text and time; for all errors, each distinct code and text with its count, first and last time; and the terminal error. It says that errors after the 32nd have no time of their own. Q1 asks whether that satisfies the approved text.

## 4. Requirements

- **T1.** WHEN a counted repeat raises more than 32 client errors THEN it goes on until its send ends or its window is over, and records them by 3.1.
- **T2.** WHEN a counted repeat raises a fatal error after the 32nd THEN that error is the terminal result.
- **T3.** WHEN a 17th distinct combination arrives, or a `reason` is over 1024 bytes, THEN the repeat stops with the diagnostics of 3.1 and is incomplete.
- **T4.** WHEN a repeat is not a counted repeat THEN its JSON, its limit and its diagnostics are what they are today.
- **T5.** WHEN the judge reads a capture THEN it applies 3.2, and a counted repeat with more than 32 errors and a terminal result is `complete_valid` when nothing else is wrong.
- **T6.** WHEN the transfer or the archive reads a capture THEN it applies 3.2 "Transfer". The item is the one of the frozen job record or archive unit. The stage is the document's, which both callers compare with their own record before they call the function.
- **T7.** WHEN an A06 C1 send got through over the public address and its totals are defective THEN the repeat is `invalid`, the candidate has `security_finding` true, and a batch assessment has no verdict, reason `security_finding_requires_hari`.
- **T8.** WHEN the report of an A06 `action` Job is written THEN it holds 3.3.
- **T9.** `single-action-contract.md` states 3.1 to 3.3 once, in "Raw envelopes", "Enforced evidence checks" and "Fault records and client report", with the reason `v2_error_totals`. Its limits paragraph no longer says that an A06 action repeat stops at the 33rd error.

**Standing fixture rule.** When an existing test's fixture is rejected by a new check, the implementer does exactly one of:
- (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises;
- (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce.

This never permits removing a case, loosening an assertion or changing a check. The implementation notes list each change with the check that forces it. The cold review and Codex review check each one. Model: [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567), point 2. Known case: `ProbeV2Fixture.Row` gives A06 `action` rows an empty list.

## 5. Invariants and safety rules

- No agent session holds Azure credentials or dispatches a workflow, except the control session's dispatches of section 8.
- Public access stays off. No DNS record, private endpoint, Terraform file, workflow or chart changes. The alias stays in one pod's own specification.
- No Kafka client setting changes. The retry rate is part of what A06 observes, so the harness does not slow it.
- No session edits `scenarios/A06/expected.yaml`. A result that differs is reported.
- An A05 capture has the same keys and values before and after this change, so the A05 smoke still speaks for A05.

## 6. Test map

"Refused" below means code 29, not fatal. `-187` is `Local_AllBrokersDown`, `-192` is `Local_MsgTimedOut`, `-150` is `Local_Fatal`.

| Req. | Test (file) | Inputs | Expected | Must reject |
|---|---|---|---|---|
| T1 | `Given_ThousandsOfErrors_When_Counted_Then_TheRepeatReachesItsTerminalResult` (`ProbeV2CaptureTests`) | At 440 ms one refused error "refused. (after 1ms in state AUTH_REQ)" and one -187 "1/1 brokers are down". Then 5798 refused errors, one each 50 ms, whose endings alternate between 0, 1 and 2 ms. A delivery error -192 at 300100 ms. Window 330000 ms | No limit and no diagnostic; 32 rows; two entries in this order: (29, broker, "refused.", 5799, 440, 290340) and (-187, local, "1/1 brokers are down", 1, 440, 440); result `error`, code -192, `elapsed_ms` 300100 | A total for each raw text, which passes 16; a count that stops at 32 |
| T1 | `Given_ErrorsAroundTheLimit_When_Counted_Then_RowsStopAndTheSumGoesOn` (same) | 31, 32 and 33 equal errors | rows 31, 32, 32; sums 31, 32, 33; never a limit | an off-by-one at 32 |
| T1 | `Given_ErrorAfterTheTerminalResult_When_Counted_Then_TotalsIncludeIt` (same) | 33 errors, a delivery error, 1 more error | sum 34; the terminal result is the delivery error | totals frozen at the terminal result |
| T2 | `Given_FatalErrorAfterTheLimit_When_Counted_Then_ItEndsTheRepeat` (same) | 32 refused, then fatal -150, then a delivery error | result `error`, code -150; not in the 32 rows; one entry with count 1 | a fatal error that is only counted |
| T3 | `Given_DistinctTexts_When_Counted_Then_TheSeventeenthStops` (same) | 16 and 17 distinct texts; a 1025-byte reason as the 33rd error | no limit; the diagnostics of 3.1 with 16 entries; `capture_rejected:MaxErrorBytes:observed=1025:allowed=1024` | a silent drop of a new text |
| T1 | `Given_ErrorText_When_Counted_Then_OnlyTheEndingIsRemoved` (same) and a copy for the judge's rule (`ProbeV2ErrorTotalsTests`) | "x (after 0ms in state AUTH_REQ)"; "x (after 30038ms in state CONNECT, 3 identical error(s) suppressed)"; "x (after 1ms in state AUTH_REQ) y"; "x (after ms in state A)"; "x (after 1ms in state AUTH_REQ)" and a newline; "x" | "x"; "x"; the next three unchanged; "x" | an expression that removes any bracket, or a `$` that matches before a final newline |
| T4 | `Given_ErrorsAtAndAboveTheLimit_When_Captured_Then_OnlyTheExcessIsRejected` (existing) | its F06 and A05 cases | unchanged | the new rule applied to A05 |
| T4 | `Given_Stage_When_Captured_Then_OnlyA06ActionHasTotals` (`ProbeV2LifecycleTests`) | full worker runs of A06 C0 and C1 `action`, A06 C1 `read`, A05 C1 `action` and B08 C0 `action`, read as JSON | the key is there for the first two, with an empty list; absent for the others, whose keys are `ScientificRepeatFields` | a null written for other items; a rule for C1 only |
| T5 | `Given_CountedErrors_When_Judged_Then_TheRepeatIsComplete` (`ProbeV2HandlerTests`) | A06 C1 `action` with 32 rows, totals as in the first test and a delivery error -192, in all five repeats | every repeat `complete_valid`, class `error`, -192, `local` | a judge that refuses more errors than rows |
| T5 | `Given_Totals_When_Judged_Then_EachDefectIsInvalid` (`ProbeV2ErrorTotalsTests`) | Two valid repeats. Long: 32 rows, which are "refused." at 440 ms, -187 "1/1 brokers are down" at 440 ms and 30 "refused." from 490 to 1940 ms, one each 50 ms; entries E1 (29, broker, "refused.", 31, 440, 1940), E2 (-187, local, "1/1 brokers are down", 1, 440, 440) and E3 without a row (-195, local, "late", 2, 2000, 2100). Short: 3 rows, "refused." at 440 and 490 ms and -187 at 440 ms; entries (29, broker, "refused.", 2, 440, 490) and (-187, local, "1/1 brokers are down", 1, 440, 440). One change each. Check 1: Long without totals. Check 2: Long with 14 more entries like E3 with other texts, 17 in all; Long with E3 twice. Check 3, all on E3: code 0; origin `construction`; a 1025-byte text; the text "late (after 1ms in state CONNECT)"; count 0; first -1; last 1999. Check 4, on Long: no E2; E1 count 30; E1 first 441; E1 count 32 and last 1939; E1 last 1950. Check 5: Short with count 3 in its first entry. Check 6: Short with E3 added; Long with E3 first 1939 | each is a defect; Long, Short, an empty repeat, and Long with exactly 16 entries of which one has a 1024-byte text are not | the removal of any one condition, except the three that the others imply: `0 <= first_elapsed_ms`, the sum of at least 32, and "only when there are 32 rows" |
| T5 | `Given_TotalsOnAnotherRepeat_When_Judged_Then_ItIsInvalid` (`ProbeV2HandlerTests`) | A05 C1 `action`, A06 C1 `read` and an A06 `action` repeat that was not attempted, each with an empty list in repeat 3 | `v2_error_totals` and `invalid` for repeat 3 only | a check that takes the rule from the capture |
| T7 | `Given_PublicSendWithDefectiveTotals_When_BatchJudged_Then_TheSecurityFindingStays` (`ProbeV2HandlerTests`) | A06 C1 batch, a public `connected` record, repeat 3 delivered and read back, its totals with a count one too high; the same with correct totals | both: `security_finding` true, no verdict, `security_finding_requires_hari`; repeat 3 is `invalid` in the first only | the reason `v2_wire`, which drops the finding |
| T6 | `test_error_totals_belong_to_a06_actions` (`test_probe_v2.py`) | A06 `action`: valid; no key; null; an extra key; 16 and 17 entries; count 0, true and 2147483648; a text of 1024 and 1025 bytes. A05 `action`, A06 `read` and B08 with the key | accepted for the valid one, 16 entries and 1024 bytes; refused for each other | a shape that only allows the key |
| T8 | `test_client_report_has_totals_for_a06_only` (same) | an A06 `action` with an entry whose text holds `20.0.0.1` in repeat 1 and `not_attempted_cleanup` in repeat 5; the A05 report | the entry with `<public-address>`; null in repeat 5, and the report is written; the A05 repeat keys unchanged | an address in a public artifact, or a `KeyError` that fails the batch |
| T9 | none; A-4, the cold review and Codex review | the contract document | states 3.1 to 3.3 | - |

## 7. Acceptance commands

Run on Linux from the repository root with full git history, and with the pinned tools of `infra/scripts/lifecycle/install-tools.sh` on `PATH`.

- **A-1**: `./scripts/verify-dotnet.sh`. Evidence: exit 0.
- **A-2**: `python3 -m unittest discover -s infra/scripts/phase/tests -p 'test_*.py'`. Evidence: `OK`.
- **A-3**: `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py renew --head <head> --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json --basis <text>`, a commit, then `check` with `--base <merge base> --head <head>` and the same file. Evidence: `status` is `qualified`.
- **A-4**: `npm run check:docs`. Evidence: each warning is fixed or explained.
- **A-5**: `git diff --name-only <merge base> <head>`. Evidence: only files of section 2.

**Tried on the base commit, 2026-12-31.**
- A-2 in part: `test_probe_v2.py` (72 tests), `test_archive_nonledger.py` (9) and `test_archive_inventory_integration.py` (27) pass with Helm 4.3.1 on `PATH`. Without Helm the first fails.
- A-3: in a scratch clone, a new verifier file and a changed `ProbeV2Wire.cs` gave `rejected` with `stale_inputs` and `unaccounted_inputs`. `renew` then renewed both, and `check` gave `qualified`. No sizing run is needed.
- The text rule, run over the 160 A06 errors of the smoke, leaves 2 distinct texts.
- A-1 in part: `--tier fast` with the two affected projects passes, 2273 tests in `Parchwell.LoadGen.Tests` and 11155 in `Parchwell.Verifier.Tests`. The new tests were traced against their wrong implementations, not written.
- A-4 and A-5 were traced, not run.

## 8. The runs

Each is on `main`, dispatched by the control session and recorded in a `## Control action` with its link.

| | Run | When | Cap | Exhaustion action |
|---|---|---|---|---|
| 1 | `verifier-c5-mutation.yml`, `suite: fast`. No Azure | After the pull request merges | 1; failed jobs re-run at most four times, for lost shards only | open a fix issue and hand off to Hari; no publication |
| 2 | `scenario.yml`: `scenario` `probe-batch-3`, `run_kind` `batch`, `items` `A06`, `issue_number` `1103`, every other input at its default. Uses `parchwell-scenarios` | After the merge and the reading of the diff below. It does not wait for run 1 | 1 | no second dispatch; hand off to Hari with the evidence |

A passing run of the same workflow and suite on a later `main` commit serves as run 1 when it covers this change.

**Reading of the diff, before run 2.** The a05-a06 plan let a batch start only when nothing had changed since the smoke. [Decision 8248232261](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8248232261) dropped that for one run and kept it for any other. That condition cannot hold here, because this plan itself changes `src`. In its place, the control session reads `git diff 7d750b406cfaaeb5badfe3039b61a38122b3da12 <commit of run 2>` over `src`, `infra`, `charts`, `scenarios`, `.github/workflows/scenario.yml` and the two limits files. It records the diff and, for each changed file on the A06 route, why the change cannot give a wrong result. A change that can only make the run fail is no obstacle. When it cannot say that for a file, run 2 does not start, and it hands off to Hari. It also names each newer `scenario.yml` run with `probe-batch-3`, and which of these changes that run used live.

**Together with A05.** When Hari decides that A05 waits for A06, run 2 is the run of `A05,A06` that decision 8247050608 already budgets, with the reading of the diff and the gate below in place of the old gate, for both items. Gate points 1 and 2 then cover the five candidates and also the A05 C1 sends, and `network-policy.json` must have `confirmed` and `delete_confirmed` true. It is then the only batch run, and the extra budget stays unused.

**Budget line for the approval** (outside a code block there): `Dispatch extra budget: workflow=scenario.yml scenario=probe-batch-3 run_kind=batch runs=1`.

**Gate between run 2 and a verdict plan.** The control session reads the artifacts. When a point fails, no verdict plan starts, and the handoff to Hari names the point.
1. Both A06 candidates are accepted, and all ten repeats are `complete_valid`.
2. No candidate has `security_finding` true, and no A06 C1 repeat has `result` `success` in `client-report.json`. The control session tells Hari at once when either fails, and also when the A06 C1 report or candidate is missing, because a send that got through could then go unseen.
3. `public-address.json` has `status` `resolved`.
4. The connection record of C1 agrees with the totals. An entry with code 29 whose text contains "SASL authentication error" means that TCP connected, because that answer arrives over the connection. When such an entry exists and the record has no `connected` attempt, the two disagree, and our own port use is the likely cause (E1).

**Repeat timeline** (bounds from `docs/operations/probe-v2-runtime-limits.json` and `ProbeV2Stage.cs`; unchanged by this plan).

| Phase of one `action` repeat | C0 | C1 |
|---|---|---|
| Client start to the terminal outcome | 86 to 1036 ms in the smoke; at most 330 s | about 300 s, the `message.timeout.ms` default; at most 330 s |
| Statistics after the terminal outcome | 20 s | 20 s |
| Client cleanup | at most 10 s | at most 10 s |
| Repeat, at most | 360 s | 360 s |

Five repeats take at most 1800 s and the connection check at most 50 s, inside the 1920 s process limit. The judge needs a terminal result inside the 330 s window and one statistics report in the 20 s after it (`SingleActionRepeatJudgement.cs` lines 200 to 217). The statistics interval is 15 s. There is no kill or restart.

**Time and cost (estimates of 2026-12-31, by script from the smoke's job and pod times).** 35.4 min before the first Job, 20.1 of them between the authorize job and the batch job; 4.1 min for C0; 27.5 min for C1, taken from A05 C1, which ran its full 300 s; and 8.9 min after the last Job. That is about 76 min. At the harness estimate of GBP 1.56 per hour it costs about GBP 1.45 without the 20.1 min wait, or GBP 1.97 with it. With A05 it is about 135 min.

## 8a. Deployment assumptions

- **E1. The retries do not use up the node's outbound ports, or do so without a false result.**
  - Each retry is a new TCP connection to one public address and port. At the measured gaps, 1024 connections take 53 to 70 s (by script).
  - Read: Azure Load Balancer gives 1,024 default SNAT ports to each instance of a pool of 1 to 50, and a port cannot be reused for another active connection to the same address and port. "New outbound connections to a destination IP fail when port exhaustion occurs" (S2). For AKS, "if a cluster has 50 or fewer nodes, 1024 ports are allocated to each node", and "The load balancer reclaims SNAT ports when a connection closes" (S3). That lowers the risk. It does not remove it: "if retries are too aggressive, connections may not have enough time to close and release SNAT ports for reuse" (S4). No page read gives a time for the release after a close.
  - Read: `infra/cluster/aks.tf` line 31 sets `outbound_type` `loadBalancer`, and no file under `infra/` sets a port count.
  - Not known: whether the ports run out, and whether such a connection times out or is refused.
  - If it is wrong: some retries time out, which librdkafka logs but does not raise. The send still ends with an error. The connection check, which runs last, could time out, which gives `untestable`. If it were refused, the judge would say `contradicted`, wrongly. Gate point 4 stops both.
  - Reach: `pods.json` of the smoke shows the A06 C1 `action` pod on a node of the pool `loadgen` and the `read` and `judge` pods on a node of the pool `workload`. Ports are counted for each node, so the pods that judge are not affected.
  - Evidence would come from run 2, on fresh connections, under the load of the retries.
- **E2. A refused client ends its send within 330 s.**
  - Read: a blocked client did, in 10 of 10 repeats of the smoke, after 300105 to 300167 ms. `message.timeout.ms` "is only enforced locally" (L4). No record shows a refused client that long.
  - If it is wrong: the repeat has no terminal result and is incomplete. There is no false verdict.
  - Evidence would come from run 2, on fresh connections, under the load of the retries.
- **E3. A refused client reports at most 16 distinct texts in 350 s.** The smoke shows 2 in the first 2.7 s. If it is wrong, the repeat is incomplete and its diagnostics name the limit. Evidence would come from run 2, as for E2.

Settled by the smoke, so no longer assumed: a public resolver answered (`cloudflare-https`), and a pod reached the public address on port 9093 over TCP.

## 8b. Deferred work

| Item | On the verdict path | Why it may wait | Who and when | Done when |
|---|---|---|---|---|
| Runs 1 and 2 | Yes | They are allowed only on `main` after the merge | The control session | Section 8 |
| `suite: full` mutation run | Yes | docs/operations/verifier-mutation.md "Full-suite check before publication" ties it to the publication's commit | The control session, before the A06 verdict pull request publishes | `prove` reports `equivalent` |
| The A06 verdict pull request | Yes | Its content is the evidence of run 2 | A planning session after the gate of section 8. It keeps the `limits` of `expected.yaml`, applies 3.4, embeds the files that section 3.7 of the a05-a06 plan names, and compares with FM-07. It opens before the artifact expires, 90 days after run 2 | Hari merges it |
| A05's batch run and verdict | Not for A06 | Hari's open choice in 8250705246 | Hari, then the control session | That decision |

## 8c. Plan-check questions

(a) **Effort that scales.** The number of errors in a repeat is unknown. Memory and output are bounded by 32 rows and 16 entries. Configurations, repeats and runs are fixed.

(b) **Stricter or broader than the authority.**
- Broader: the a05-a06 plan said that a repeat over the limit is incomplete. For A06 it no longer is. D3 named that limit as a risk to be tested, and it failed.
- Broader: errors after the 32nd have no time of their own (Q1).
- Different: the a05-a06 plan ran a smoke before the batch, and allowed no change between them. This one has no new smoke, and replaces the second rule by a reading of the diff (Q2).
- Stricter: a contradiction inside the totals makes a repeat invalid, although its send may be complete.
- The checks of 3.2 are in `ProbeV2ErrorTotals.cs`, which is not a mutation target. The point 7 correction in approval 8234385584 put the connection rule in a target, because that rule decides verdicts. These checks decide no verdict. A defect makes a repeat invalid, so the item gets no verdict, and T7 keeps the security finding. A target would need a new pinned measurement and a sizing run. The test map instead names one input for each condition.

(c) **Tests that depend on something not on `main` or in the pull request.** The error texts and their ending come from the smoke's recorded output and from L3.

(d) **Routes.** At the base commit:

| Route | Evidence that it accepts the change |
|---|---|
| Mutation qualification in `.NET verification` | Section 7, A-3: a trial change of the same files was accepted after `renew` |
| Verifier source gate | `src/Parchwell.Verifier*/` is class H4 (docs/agents/factory-merge-autonomy.md line 68). Hari merges this pull request |
| Transfer | `probe_v2.py` line 579 has a closed key list that refuses the new key today. T6 changes it |
| Archive | `archive.py` line 2179 calls the same `capture_shape` with the unit's item, after it compared the stage at line 2178. T6 covers it |
| Judge input | `ProbeV2Wire.cs` refuses unknown members (`SingleActionWire.cs`, `JsonOptions`). T5 adds the member |
| Judge limits | `SingleActionRepeatJudgement.cs` line 138 allows 32 rows, and its terminal order check accepts an `error` that is not among the rows. No change is needed |
| Candidate check and chart | The candidate and the chart values do not change |
| `scenario.yml` and `phase.py` | `charts/parchwell/scenario-registry.json` line 706 admits `A06`, and line 703 admits `batch` |
| Dispatch budget gate | It counts a `Dispatch extra budget:` line in a confirmed approval on this issue (docs/operations/dispatch-budget-gate.md). `probe-batch-3` needs no rehearsal (`scenario-registry.json` line 658). It counts by workflow, scenario and run kind, not by `items`, so with the unused budget of decision 8247050608 it would let two batch runs start. The control session enforces the cap |
| Merge gates G2 to G6 in `dotnet-verification.yml` | A failing gate goes to Hari and passes with his approving review (`scripts/gate-route.py`). He reviews this pull request anyway |
| The client's own `read` stage | `ProbeV2Inputs.cs` reads the `action` capture with the client's record type, which gains the key. The T4 lifecycle test runs an A06 `read` |
| Judge reason names | No reader of the candidate holds a closed list of reasons: `git grep` finds the two newest reasons only in the judge and its documents and tests |
| Mutation run on `main` | Section 8, run 1 |

(e) **Where each check's inputs come from.**

| Check | Inputs and sources |
|---|---|
| Which repeats are counted | The judge's own `ScenarioId` option and the stage of its own dependency table; in the transfer, the frozen job record, with which the document's stage was compared before. `admission` is read from the capture, and the existing checks compare it with the other fields of the repeat |
| Bounds of 16 entries, 1024 bytes and 32 rows | Constants, and the judge's fixed limits |
| Text rule | A constant in each project. Both test files hold the same cases |
| Agreement of totals and rows | Both are in the capture that is judged. The check finds a contradiction between them. It cannot prove the counts right. The verdict does not rest on the counts |

(f) **Rules moved out of a startup file.** None.

## 9. Sources

Read on 2026-12-31, the librdkafka files with `curl` and the Azure pages with the web-fetch agent.

- **L1.** librdkafka v2.16.0, [`src/rdkafka_request.c`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_request.c) lines 3491 to 3543: an error answer to SaslAuthenticate keeps the broker's code and text, and is raised as "SASL authentication error: %s" at `LOG_ERR`, which goes to the application.
- **L2.** Why the retries stay 50 ms apart. This is an inference from the source that fits the measured gaps. [`src/rdkafka_conf.c`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_conf.c) lines 4671 to 4675 set the sparse connection interval to half of `reconnect.backoff.ms`, which is 50 ms by default. [`src/rdkafka_broker.c`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_broker.c) lines 6197 to 6260 ask for a connection at that interval while no broker is up. Lines 3856 to 3858 then set the reconnect time to 0, so the growing backoff of lines 2307 to 2331 does not apply. Lines 633 to 636 hold back an identical error for 30 s. The smoke shows that this did not happen here, and this plan does not know why. The design also works with a lower count.
- **L3.** `src/rdkafka_broker.c` lines 641 to 672: the ending "after %dms in state %s" and ", %d identical error(s) suppressed".
- **L4.** [`CONFIGURATION.md`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md) lines 37 and 38 (`reconnect.backoff.ms` 100, `reconnect.backoff.max.ms` 10000) and line 192 (`message.timeout.ms` 300000).
- **S1.** `infra/cluster/aks.tf` lines 26 to 33.
- **S2.** Microsoft, [Outbound connections for Azure Load Balancer](https://learn.microsoft.com/en-us/azure/load-balancer/load-balancer-outbound-connections), "Default port allocation table", "Port reuse" and "Port exhaustion".
- **S3.** Microsoft, [Configure a public standard load balancer in AKS](https://learn.microsoft.com/en-us/azure/aks/configure-load-balancer-standard), "Configure the allocated outbound ports" and "Configure the load balancer idle timeout".
- **S4.** Microsoft, [Troubleshoot Azure Load Balancer outbound connectivity](https://learn.microsoft.com/en-us/troubleshoot/azure/load-balancer/troubleshoot-outbound-connection), "Modify the application to use less aggressive retry logic".
- Repository files, issues and runs, as cited.

## 10. Answers to the status note

- **Does the approved text still hold?** `expected.yaml` lists under `recorded_only` "the error codes, texts and times of the client errors and the delivery error". Codes and texts hold for all errors. Times hold for the first 32, and for the first and last error of each text. That is Q1.
- **Do A05, D01 and D03 change?** No. A05 C1 and C2 reported 10 errors in each repeat, under the limit of 32. D01 and D03 belong to #1104.
- **The first route's pattern.** `SingleActionCapture.cs` counts dropped errors in one number. That number cannot show a different error that comes later, so this plan counts by text.

## 11. Open questions for Hari

**Q1. Do you accept that the A06 result gives a time for each of the first 32 errors only, and for the rest a count, a first and a last time for each distinct text?** Recommended: yes. `expected.yaml` stays as approved, and the result says so. The line concerned is under `recorded_only`, so no verdict depends on it. Recording every error would need about 1.1 to 1.5 MB for each repeat (estimate, at the measured 253 bytes for each error), and five repeats would not fit the capture limit of 2 MB.

**Q2. Do you approve one batch run of A06 without a new smoke, about 76 minutes and GBP 1.45 to 1.97, after the control session has read what changed since the smoke?** Recommended: yes.
- **What this drops.** Your rule that nothing may change between the smoke and the batch. You dropped it once, for the old batch run only.
- **What is new since the smoke.** This pull request, and 30 files under `infra` and `charts` (4496 lines added, 611 removed), with `scenario.yml`. They change how a run is admitted, rendered and driven. None of it had run live when this plan was written. The client, the judge and the scenario files had not changed.
- **Why I still recommend it.** A smoke costs the same as the batch and cannot be published. If the new code fails, a batch loses what a smoke would have lost. If it works, the smoke has only delayed the result.
- **The risk you take.** A harness defect that gives a wrong result instead of a failure. The reading of the diff and the gate after the run are the guards.
- **The other choice** is a smoke first: about 76 minutes and GBP 1.45 to 1.97 more, and a second budget line.

**Q3. Do you accept three risks by name until that run tests them: E1, that thousands of retries use up the node's outbound ports; E2, that a refused client does not end its send in time; and E3, that it reports more than 16 distinct texts?** Recommended: yes. E2 and E3 give an incomplete repeat. E1 is the only one that could give a wrong assessment, and gate point 4 stops it before a verdict plan starts.

## 12. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract of section 3, a requirement of section 4 or the scope of section 2, when `renew` refuses a file, or when a test of another item needs a different expected value.

## 13. Reading list

```reading-list
base 9dc28e553be36c8f218b8742608e7abb8c744851
change src/Parchwell.LoadGen/SingleActionV2/ProbeV2Capture.cs
change src/Parchwell.LoadGen/SingleActionV2/ProbeV2Wire.cs
change src/Parchwell.LoadGen/SingleActionV2/ProbeV2Worker.cs
change tests/Parchwell.LoadGen.Tests/SingleActionV2/ProbeV2CaptureTests.cs
change tests/Parchwell.LoadGen.Tests/SingleActionV2/ProbeV2LifecycleTests.cs
change src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Wire.cs
change src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Handler.cs
change src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2ErrorTotals.cs
change tests/Parchwell.Verifier.Tests/SingleAction/ProbeV2Fixture.cs
change tests/Parchwell.Verifier.Tests/SingleAction/ProbeV2HandlerTests.cs
change tests/Parchwell.Verifier.Tests/SingleAction/ProbeV2ErrorTotalsTests.cs
change infra/scripts/phase/probe_v2.py
change infra/scripts/phase/tests/test_probe_v2.py
change docs/operations/single-action-contract.md
change tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json
section scenarios/A06/expected.yaml lines 1-86
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Capture.cs lines 1-110
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Capture.cs lines 180-230
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Wire.cs lines 1-60
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Worker.cs lines 134-330
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Inputs.cs lines 1-129
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Options.cs lines 33-55
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Stage.cs lines 1-57
section src/Parchwell.LoadGen/SingleAction/SingleActionCapture.cs lines 44-70
section src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Wire.cs lines 1-39
section src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Handler.cs lines 68-158
section src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Options.cs lines 100-155
section src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Matrix.cs lines 1-66
section src/Parchwell.Verifier/VerifyRun/SingleAction/SingleActionRepeatJudgement.cs lines 124-260
section src/Parchwell.Verifier/VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs lines 161-172
section src/Parchwell.Verifier/VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs lines 262-285
section src/Parchwell.Verifier/VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs lines 355-375
section .github/workflows/scenario.yml lines 1-120
section .github/workflows/verifier-c5-mutation.yml lines 1-40
section .github/workflows/dotnet-verification.yml lines 199-318
section infra/scripts/phase/phase.py lines 1-80
section infra/scripts/phase/registry.py lines 1-60
section scripts/gate-route.py lines 1-30
section src/Parchwell.Verifier/Common/SingleAction/SingleActionWire.cs lines 30-70
section tests/Parchwell.LoadGen.Tests/SingleActionV2/ProbeV2CaptureTests.cs lines 10-50
section tests/Parchwell.LoadGen.Tests/SingleActionV2/ProbeV2LifecycleTests.cs lines 18-40
section tests/Parchwell.Verifier.Tests/SingleAction/ProbeV2Fixture.cs lines 28-75
section tests/Parchwell.Verifier.Tests/SingleAction/ProbeV2HandlerTests.cs lines 262-300
section tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py lines 26-68
section infra/scripts/phase/probe_v2.py symbol client_report
section infra/scripts/phase/probe_v2.py symbol ProbeV2.capture_shape
section infra/scripts/phase/probe_v2.py symbol ProbeV2.transfer
section infra/scripts/phase/archive.py lines 2140-2190
section infra/scripts/phase/tests/test_probe_v2.py symbol capture
section charts/parchwell/scenario-registry.json lines 652-710
section infra/cluster/aks.tf lines 24-36
section docs/operations/probe-v2-runtime-limits.json lines 1-56
section docs/operations/probe-v2-batch-3-limits.json lines 1-5
section docs/operations/single-action-contract.md heading Raw envelopes
section docs/operations/single-action-contract.md heading Fault records and client report
section docs/operations/single-action-contract.md heading Enforced evidence checks
section docs/operations/dispatch-budget-gate.md heading Budget declaration syntax
section docs/operations/verifier-mutation.md heading Full-suite check before publication
section docs/blueprint.md lines 339-345
section docs/agents/factory-planning.md heading Contract-grade plans and plan-check subagents
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory-merge-autonomy.md lines 60-75
section docs/agents/factory-scenarios.md heading Evidence pack
section infra/scripts/lifecycle/install-tools.sh lines 1-30
section scripts/verify-dotnet.sh lines 1-40
section AGENTS.md heading Handoffs
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 590-625
section scripts/decision-log.py lines 1-20
```
