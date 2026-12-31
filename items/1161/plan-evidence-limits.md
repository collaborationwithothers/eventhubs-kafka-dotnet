# evidence-limits contract-grade plan

A repeat must still observe its terminal result when its client error sample fills. Keep a bounded sample and count omissions, then check whether the evidence supports a verdict. Require future plans to address every fault-driven evidence limit before a run.

## Goal and authority

[Issue #1161](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1161), trusted body, binding sections quoted below. The [tool assignment](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1161#issuecomment-8259598577) names Codex. The [decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1161#issuecomment-8259787668) selects both remedies. Revise the whole issue under the existing name. No earlier approved split or implementation approval.

> ## Outcome
>
> A scenario whose fault makes a client report many errors no longer loses its repeats to a limit on recorded evidence that nobody measured before the Azure run.
>
> ## Acceptance criteria
>
> - Hari has chosen between the two proposed changes, both, or neither, and the choice is recorded.
> - If the plan rule is chosen, a planner and a plan checker can each tell from the rule alone whether a given evidence limit needs a measured rate.
> - If the harness property is chosen, a repeat whose client reports more errors than the limit still reaches its terminal result, and its evidence says how many errors were not recorded.
> - The change covers every limit of this kind, not only the client error limit of A06.
> - No published result, approved expected outcome or verdict changes.
> - No new Azure run is needed to accept the change.


## Scope and order

Revision 2 against main `3fc3479b05b2d39d92c1f6174dd296fe4f8e39e9`. This includes the [A06 totals repair](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/1169). The [second review of revision 1](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1161#issuecomment-8259844880) identified the missing scope, unclear test timing and route gaps. Use one approval for the following ordered, independently green PRs. Start each on main after its predecessor merges. Each owns only its listed files. The reading list gives their full paths. All other files stay fixed, including results, scenarios, expected outcomes, verdicts, client settings, limits tables, workflows and mutation targets. No change to deadlines, scenario configuration, hypotheses or terminal rules. No reopening past runs.

The planning rule covers every kind of fault-driven evidence limit. Runtime changes apply to every client error count limit that can cut a repeat short on either single-action route, including the distinct-text table. Other kinds of evidence cannot generically be sampled. Idle observation already counts excess rows (IdleObservationCapture.cs:28-41). The separate producer sampler's queue discards without ending a repeat (ProducerSubjectRun.cs:26-42). Neither needs a new terminal path. No change to independent byte, queue, statistic, cleanup, or evidence completeness failures.

## PR 1 - evidence-limits-rule

Allowed changes only:

- `docs/agents/factory-planning.md` - append the contract below to "Item lifecycle step 1: Plan and plan check" after the infrastructure paragraph, before the next heading.
- `docs/engineering/startup-budgets.md` - update only affected JSON budget values in the same PR.

Estimate (2026-12-31) of 20 changed lines in 2 files, from a scratch diff with 8 insertions and 6 replacements counted both ways.

Dispatch budget: none

## External contracts

Insert this rule once, verbatim, as Markdown paragraphs with one blank line between paragraphs and around the insertion. It binds both roles under their existing step 1 reads. No new template field, comment marker, protocol or runtime format.

```markdown
**Limits on recorded evidence.** For each fault and configuration under test, the item or contract-grade plan traces every limit on recording evidence through capture, transfer and judgement. Include inherited limits and shared capacity. Cite the source or planned contract for the unit, first amount that triggers the limit, reset window, writers and effect. The checker independently traces the same paths and reports omissions.

A measured rate is required if the fault can drive recording to that trigger and triggering it can end the repeat early or leave it incomplete or invalid. Treat an unknown maximum as reachable. A proved maximum below the trigger needs no rate. A limit also needs no rate if its contract and boundary test show that terminal observation, required evidence and all checks survive at and beyond the trigger. For unchanged behaviour cite both on main. For new or changed behaviour, specify the contract, test inputs and expected results in the contract-grade test map or in the item plan under `Harness changes needed:`. Either plan may rely on that planned test only if it requires a pass before merge of the change and before any affected run. The implementing plan must carry the same obligation. Continuing with evidence the judge rejects does not qualify.

Where required, cite an observed rate for that fault under applicable conditions, with amount, elapsed time and source. Show how it applies to the planned load, bursts and full exposure between resets. Include prior occupancy and all writers in the same units. Compare the resulting demand with the trigger. A projection is an estimate, never proof of a maximum. If the measurement indicates the trigger can be hit in the planned exposure, revise the design or capacity and reassess before approval. Apply the existing deployment assumption rules to residual uncertainty.

The checker reports a blocking finding for any missing, unreadable, inconsistent or insufficient support. An estimate alone or naming a risk cannot replace a required measurement. Check each limit separately. One unresolved limit blocks the plan.
```

## Requirements and enforced checks

1. WHEN the set is approved THEN add the shared text exactly once. Otherwise stop.
2. WHEN planning or checking a fault THEN apply the first paragraph to the full recording path, even if no limit appears in the draft. If there is no applicable limit, no measurement is due.
3. WHEN a limit exists THEN apply paragraphs two through four independently per limit. Report any unmet obligation under the existing blocking findings format. Reassess on new evidence before clearing the finding. An incomplete trace never establishes an exemption.
4. WHEN the rule changes startup bytes THEN remeasure the committed tree and set every affected budget to its measured value. A failed read or partial update cannot pass.

## Invariants and safety

Keep the verifier's authority over captured evidence intact. No permission to discard required data, change a verdict, relax a test, spend money or run Azure. Hari reviews and merges the protected paths. For any existing test fixture rejected by a new check, preserve every case, assertion and boundary while correcting the fixture, or for intentionally invalid input retain it and change only expected values to the exact new results. Never loosen assertions or change checks. List each change and forcing check in PR implementation notes for cold and Codex review. No fixture edits in PR 1. Apply this standing fixture rule to the whole set.

## Test map

Manual, synthetic paper cases. For each, use the inserted text alone to write the planner obligation and independently derive the checker outcome. PASS means no finding under this rule alone. BLOCK means a blocking finding. Unless varied, the supplied facts stand for cited contracts and a complete trace. Each store starts empty with one writer, resets after the repeat and stops the repeat on recording entry 4. The injected fault can produce unbounded entries. No real service behaviour is assumed.

- T1 (R1) Read the approval and compare the installed text byte for byte with the block. Both remedies with approval and exact insertion -> PASS. Missing approval -> stop. Missing checker paragraph -> BLOCK. Catches treating tool assignment as approval or addressing planners alone.
- T2 (R2,R3) No store limit -> no rate, PASS. Proven maximum 3 -> no rate, PASS. Maximum 4 or unknown with only an estimated rate and named risk -> rate required, BLOCK. Change to a store allowing 4 and stopping on 5 with proved maximum 4 -> no rate, PASS. Catches confusing capacity with first failure.
- T3 (R3) Synthetic observation log A for this fault at the planned load records entries at 0.2, 0.5 and 0.8 s over the entire 1 s exposure. Cite A with all timestamps, 3 entries per 1 s, same burst and window, estimated demand 3 and residual variation handled under existing risk rules -> rate required, PASS. With one entry already present, projected total 4 -> BLOCK. With an additional simultaneous writer producing the same trace, total 6 -> BLOCK. With only an unrelated fault log, a missing interval, conflicting records without reconciliation or an unreadable citation -> BLOCK. Catches accepting just any citation or ignoring contention.
- T4 (R2,R3) A diagnostic sample stops growing at 4. Its contract and tests at 4 and 5 show terminal result and every required check and record preserved -> no rate, PASS. Instead let the judge invalidate on truncation at 5 -> rate required, BLOCK without it. Omit the beyond-limit test and provide no other support -> BLOCK. Catches treating continued execution as sufficient.
- T5 (R2,R3) Alongside the safe sample add an inherited transfer file that invalidates the repeat at 4 bytes, with one byte per fault event. Omit it from the plan -> BLOCK. Listing the sample twice still blocks. Supply log A and its T3 analysis in bytes before approval -> rate required for the file alone, PASS. Catches reliance on the draft's inventory or a client-error-only rule.
- T6 (R4) With only the exact rule inserted on this base and old budgets expect exit 1 and six over-budget findings. Correct every affected value -> exit 0 and `startup-bytes: PASS 15 cells`. Catches updating just the drafting role.


T4 also tests the timing of proof. For unchanged behaviour, a proposed test alone -> BLOCK. For a change in an item plan put the T4 safe contract, inputs and results in `Harness changes needed:` and require a pass before merge and any affected run -> PASS without a measured rate. Carry those same obligations into the contract-grade test map -> PASS. Remove the pre-run condition or give only a promise to fix it in either plan -> BLOCK. A failing test bars the affected merge and run. This rejects treating a promise as proof.

## Acceptance commands and evidence

From the repository root on Linux with Git and Python 3, use a local commit containing the insertion before updating budgets. Run `python3 -I scripts/startup-bytes.py measure --rev HEAD` and retain the table. For T6 run `python3 -I scripts/startup-bytes.py check --rev HEAD` before and after committing the budget corrections. On this base the expected bytes in claude-code, codex, antigravity order are planning (95502, 89906, 97797) and plan-check (87183, 87322, 86123), measured in a scratch clone. On a changed base use its measured table and account for any differences. Keep other cells unchanged.

Record T1-T5 inputs and outcomes in PR notes. With BASE set to the implementation merge base, run `git diff --check "$BASE" HEAD` (clean exit 0) and `git diff --numstat "$BASE" HEAD` (only the allowed paths, on this base 8/0 and 6/6 respectively). Compare the diff to R1 and R4. Do not push a partial edit. Retain normal PR checks and review.

## PR 2 - single-action-error-count

Allowed files in the reading list by basename: SingleActionCapture.cs, SingleActionHandler.cs, SingleActionCaptureTests.cs, SingleActionLifecycleTests.cs, SingleActionHandlerTests.cs, single-action-contract.md, verifier-contract.md and c5-runtime-qualification.json. Estimate (2026-12-31) of 320 changed lines across 8 files from the capture and handler branches, boundary and host tests and shared-input renewal. Keep the schema-one producer and its reader in one PR so the first new capture can be judged.

### External contracts and enforced checks

5. WHEN a single-action repeat receives callbacks THEN retain the first 64 client error rows in callback admission order. Under the existing lock count each further callback once in the required nonnegative Int64 `client_errors_dropped` through the final snapshot, including after a terminal result. Reset each repeat. No queued work or retained text per omission. No count-triggered limit flag, diagnostic, exit failure or early end. Keep the first-error rule's current early return for omitted rows. Keep all independent limits for standard and window rules, including the 4096-byte reason bound. A counter beyond Int64 capacity must fail closed as `capture_limit`, never wrap or report an exact count. This representation failure is distinct from filling the sample.
6. WHEN an omitted callback could decide an outcome THEN process that observation under the same lock and timing and first-event ordering as a retained callback. Preserve first-error-or-delivery, consumer fatal versus assignment, producer delivery, synchronous exception and timeout semantics. Never infer silence after errors. Continue statistics, cleanup and publication on the original clocks. Do not manufacture a terminal outcome when the window expires.
7. WHEN the verifier handler judges schema one THEN accept positive dropped counts only alongside exactly 64 rows, including under `standard` and `window_end_no_outcome`. Zero follows existing checks. Never extend `no_outcome` to allow any row or drop. Keep negative or short-sample positives invalid with `p7_outcome_record`, overlong lists or malformed counts invalid with `p3_capture_file`. For the two newly eligible rules only, validate the count and full sample in the handler and consume that validated count before applying the existing row predicates (a local projection with zero outstanding drops only for this exact positive/full case, excluding no_outcome). Never alter stored evidence, change the terminal rule, filter existing failures or turn an invalid outcome into a valid one by clearing reasons. The existing first-error path and lower-level predicate stay intact. The source of the rule is the loaded scenario. A valid count cannot cure missing completion, statistics, identity or settings.
8. WHEN documenting the exception THEN replace the dropped-error restriction at single-action-contract.md:31,76 with R5-R7 and point verifier-contract.md:17 to it. Keep diagnostic counts in the capture. No new candidate field.

### Test map

All new inputs are synthetic. Hold other fields valid. Each test must pass before merge and before an affected run.

- S1 (R5,R6) Standard producer, local nonfatal callbacks with distinct short reasons before delivery at 7 ms. For 0,63,64,65,66,5800 expect (rows,dropped) (0,0),(63,0),(64,0),(64,1),(64,2),(64,5736), exact ordered prefix, terminal success at 7, null error and no capture_limit. Repeat with 65 after delivery and on both sides (65 each -> 66 omitted). Next empty repeat -> (0,0). Host with 65 after delivery in each slot -> exit 0 and completion, all five counts 1. Catches stopping, off-by-one and cross-repeat leakage. At counter max minus one accept one more to max, then fail closed on another using a seeded test state, never a long loop.
- S2 (R5,R6) With 65 errors and no delivery expect nonterminal, 330000 ms, action_window_elapsed, 64/1. With first-error rule keep the existing 66-callback expectation including oversized omitted text. Standard omitted reason of 4095 or 4096 ASCII bytes counts normally, 4097 -> capture_limit. Statistics report 65 still sets capture_limit even after a full error sample. A consumer fatal callback at 7 ms after 64 nonfatal callbacks before assignment -> terminal error with that callback's exact code, fatality, origin and reason, 64/1. Assignment first -> success. No assignment or fatal after 65 nonfatal callbacks -> no silence classification. Catches early return before terminal processing.
- S3 (R7,R8) Run SingleActionHandlerTests through real capture bytes. Standard success and window-rule terminal error with 64 rows and drops 0,1,2,9223372036854775806,9223372036854775807 -> complete_valid and unchanged outcome. Drops -1 or positive with 0 or 63 rows -> invalid p7_outcome_record. Missing, null, string, fractional, duplicate, 9223372036854775808 or 65 rows -> invalid p3_capture_file. Valid overflow with no terminal and no statistics -> incomplete p4_no_terminal_outcome and p6_broker_count. With terminal but no statistics -> incomplete p6_broker_count. With failed completion -> incomplete p2_completion. With no_outcome and 64/1 -> invalid p7_outcome_record. Preserve raw counts and other slots. Catches unconditional normalization. Compare both contract edits to R5-R7.
- Existing exact expectations that the decision reverses in SingleActionCaptureTests.cs:165-175,193-223,246-262,359-396,598-607 must assert S1/S2 instead. Preserve both delivery orderings (success at 0 for both), the 7 ms post-delivery case, disposal, row and statistics assertions. Only the errors/65 boundary changes to false for limit. For SingleActionLifecycleTests.cs:64-90,266,348-349 keep the failed-publication case and all assertions by triggering 65 statistics reports after delivery. Add the separate S1 host success test for the original error burst. Keep existing direct predicate tests unchanged. Record each expected-value change and its requirement for review.

## PR 3 - probe-error-count

Allowed files by basename: ProbeV2Capture.cs, both ProbeV2Wire.cs files, ProbeV2Inputs.cs, ProbeV2Handler.cs, ProbeV2CaptureTests.cs, ProbeV2LifecycleTests.cs, ProbeV2InputsTests.cs, ProbeV2HandlerTests.cs, probe_v2.py, test_probe_v2.py, test_archive_inventory_integration.py, single-action-contract.md and c5-runtime-qualification.json. Estimate (2026-12-31) of 570 changed lines across 14 files from the paired codecs, capture, dependency, judge, transport, archive integration, boundary cases and renewal. These readers must accept the same envelope as the writer at merge.

### External contracts and enforced checks

9. WHEN any attempted V2 stage records errors THEN use its independently fixed per-repeat capacity N (32 for A05/A06/D01/D03, 8 otherwise). Keep exactly the first N rows or all if fewer, in order. Under the capture lock increment sequence for every admitted callback even after N. Preserve redaction and MaxErrorBytes validation, fatal terminal selection including after N, and statistics, delivery and read ordering. Count later rows through snapshot exactly as R5, without per-omission diagnostics or changes to the action clock. All valid omitted callbacks count, including a fatal stored separately as terminal error. Keep the first terminal result. Retain existing failures for independent limits. A dropped callback must never authorize `no_outcome`. Suppress that selection if drops already exist. If drops arrive after selection keep the raw observation and reject it in judgement.
10. WHEN a required slot has exactly N client_errors THEN its schema-two capture repeat also has exactly one `client_errors_dropped` JSON integer in [0,9223372036854775807], including 0 at N. Otherwise the key is absent, including on skips. Absent means zero only below capacity or on skips. Use the same conditional key and value on the corresponding client-report repeat when a report is produced. No null, boolean, string, fractional or exponent form, duplicate, or additional key. No other wire changes. Missing at capacity fails closed, including on old input. Never mix versions or reprocess historical results. Count full rows omitted, even if represented by totals.
11. WHEN transferring or archiving THEN enforce R10 using the frozen job item and bound stage, retaining existing row and byte ceilings. Reject wrong shape as `v2_evidence_transport` on transfer and unavailable actor projection on archive. WHEN reading dependencies THEN enforce the same count shape against the configured item and source stage, on failure use the existing unavailable source path (`not_attempted_dependency`). Preserve all existing admission checks. A valid count alone neither establishes nor suppresses a delivered location.
12. WHEN judging THEN enforce R10 independently of transfer. Structural failures (including explicit null and duplicates) -> invalid `v2_wire`. Keep the existing overlong array limit reason `v2_capture_limit` for a bare overlong list. A positive count with no_outcome -> invalid `v2_terminal`. Otherwise drops alone change no status, except R13. Retain every existing reason, including the old rejection diagnostic mapping. Do not convert invalid to incomplete or suppress a measured security finding because of a count discrepancy in otherwise well-shaped evidence.
13. WHEN an attempted A06 action counts errors THEN keep its closed totals schema and normalization and every existing V14 check. If a new group would exceed 16 or one count would exceed 2147483647, leave that entry unrecorded, continue counting representable groups and all raw callbacks, and still observe the terminal event. No eviction or wrapping. At all row counts require sum of group counts minus retained rows to equal the dropped count (implicit zero below N). Any deficit, excess or missing group -> invalid `v2_error_totals`, including when a group is lost before N. This check in the handler supplements ProbeV2ErrorTotals.Defective. Keep the terminal observation and any security finding. For A05 action, a positive count loses required individual times and texts (scenarios/A05/expected.yaml:47-50). Retain the terminal result but add `v2_client_error_limit` and mark incomplete unless already invalid. Do not present a sample as the full record. These cases require measured support or a different evidence design before planning a run under PR 1. The remedy does not waive completeness. The A06 reporting distinction follows the [specific reporting decision, point 2](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8253059294), not a general waiver.
14. WHEN updating single-action-contract.md THEN specify R9-R13 at the repeat and report keys, callback and totals rules, V9, V14 and runtime limits (lines 104,117-119,141,215,259,266-274). Replace the statements that the extra row or group ends the repeat. Keep everything else, including logs and strict capture sizes.

### Test map

Use synthetic data, otherwise valid evidence and the real configured limits. Each test must pass before merge and before an affected run.

- V1 (R9,R10) For F06 and A05 exercise 0,N-1,N,N+1,N+2 and 5800 nonfatal callbacks, then delivery success at 7 ms. Expect prefix sizes 0,N-1,N,N,N,N, key absent, absent, 0,1,2 and respectively 5792 or 5768. No limit, no rejection diagnostics. Assert exact sequence and row texts, one terminal result and a later admitted statistic. At N+1 make the last callback fatal at 7 ms -> terminal error with that same sequence, code, reason, origin and fatality. Delivery first -> retained success and count 1. Verify reset and snapshot isolation with the next slot. Repeat through worker/host on a valid ordinary V2 produce fixture with 9 callbacks per slot -> exit 0, count 1 each, cleanup complete. Seed the counter as in S1. After N errors, 1023/1024 ASCII bytes pass and 1025 still stops with MaxErrorBytes. Catches a hidden early return. Replace only the old limit and diagnostic outcomes at ProbeV2CaptureTests.cs:34-49 with these exact outcomes, retaining all cases.
- V2 (R10-R12,R14) At both N values run the following through both codecs, dependency admission, handler, Python shape and transfer, and actor-log archive validation. Exact N and 0,1,2,9223372036854775806 or 9223372036854775807 omitted -> preserve raw integer, transfer succeeds, projection available, valid persisted source admits required read at its actual offset. Use B08 and D01 for ordinary shape and judgement with appropriate stages, and F06 and A05 for source-dependent reads. Unrelated fields and redaction unchanged. At N delete the key, duplicate it, or use null, true, "1", -1, 1.5, 1e0 or 9223372036854775808 -> R11 rejection, invalid v2_wire on direct judge input. Same rejection for any count at 0 or N-1 rows or on a skip. N+1 rows without the key -> transport refuses, direct judgement incomplete v2_capture_limit. Keep frozen B08 with a claimed A05 identity rejecting 9. Check A05/A06 report keys at N-1,N,N+1 callbacks and unchanged unrelated keys. Compare contract to these cases. Catches a permissive reader or false zero. Retain the skipped transport fixtures at test_probe_v2.py:1325-1350 and test_archive_inventory_integration.py:625-659 and add attempted cases separately.
- V3 (R9,R12) Valid ordinary slot overflow plus terminal success -> complete_valid. Missing terminal and statistic -> incomplete with v2_terminal and v2_statistics. Failed cleanup adds v2_completion. Old capture_limit plus named MaxClientErrors diagnostic still gives v2_capture_limit and v2_client_error_limit. For F06 C10 silence use all rows at 120001 ms with window ending at 120000 ms. At N and zero drops, otherwise valid silence remains complete_valid. At N+1 before selection no silence, after selection invalid v2_terminal. In-window callback at 119999 or 120000 prevents silence even without drops. Catches treating truncated evidence as silence.
- V4 (R13) A06 action with 31,32,33 identical callbacks -> totals 31,32,33 and absent,0,1 dropped. Existing 5800 callback handler fixture -> 32 retained and 5768 dropped, complete_valid with unchanged terminal error. Supply that count in ProbeV2HandlerTests.cs:226-254 without changing assertions. Totals 32,33,34 against 32 rows plus 1 dropped -> invalid v2_error_totals, complete_valid, invalid v2_error_totals respectively (use a single matching group with equal timestamps). With 15,16,17 distinct texts keep 15,16,17 rows and 15,16,16 groups, no count key, no limit, delivery still observed. Only the last is invalid v2_error_totals. Update ProbeV2CaptureTests.cs:132-146 accordingly. After 32 rows spanning 16 groups, a new 17th group then another callback in an existing group -> 2 drops, sum 33, invalid v2_error_totals. Seed group at 2147483646 and matching row/drop state, then two matching callbacks -> 2147483647 then unchanged, second creates a deficit. Public A06 C1 delivery with deficit and otherwise faithful evidence -> security finding true. A05 action at 32 and 33 -> no new reason then incomplete v2_client_error_limit. Combine the latter with bad settings -> invalid, both reasons. Catches evicting a group, concealing missing evidence or losing a security observation.

## Acceptance commands and evidence for PRs 2 and 3

R15. WHEN either runtime PR changes shared verifier inputs THEN renew the checked runtime qualification in that PR using the existing tool, with no custom layout computation or timing layout change. Keep measured maps, timing estimates, cuts, selectors, targets, exclusions and budgets fixed. Approval of this set explicitly accepts the limited timing uncertainty of reusing the measurements for these shared handler, wire and test edits. Extra work per test can affect runtime even with unchanged mutation targets. Preserve this basis and the approval link. On rejection do not edit hashes by hand or merge.

Q1 (R15) From a clean committed source head in a full Linux checkout, run the following. Set APPROVAL to the approving issue comment URL. Capture the citations output (empty citation sets on this base). If a later base requires citations include the emitted applicable references in the basis. Require renewal status renewed for changed inputs, with only the scoped shared changes, then commit the generated file with the required trailer and check the resulting HEAD. Unchanged applies only if already current. Require qualified, exit 0 and no reasons. This rejects stale inputs even if unit tests pass.

```bash
M=tests/Parchwell.Verifier.Tests/Mutation
python3 "$M/c5_runtime.py" renewal-citations --head HEAD
python3 "$M/c5_runtime.py" renew --head HEAD --qualification "$M/c5-runtime-qualification.json" --basis "Issue 1161 evidence-limits revision 2, $APPROVAL accepts shared handler, wire and test timing uncertainty with unchanged mutation targets."
# After committing the renewed qualification
python3 "$M/c5_runtime.py" check --head HEAD --qualification "$M/c5-runtime-qualification.json"
```

Q2 (R5-R15) Use .NET SDK 10.0.402, Python 3.12 and the pinned CI tools including Helm 4.3.1. Run from root. For both PRs run the first command and retain exit 0 and partial_passed in summary.json with the named tests discovered and passing. For PR 3 run the Python commands too, require OK and the V2 shape, transfer, report and archive cases passing. Keep the archive test name for the existing case and exercise its added cases via subtests. Record diff checks as in PR 1 against each PR's own allowed set. This local run cannot replace the required CI checks. Evidence of any failed gate or missing test blocks acceptance.

```bash
PARCHWELL_BUILD_MAX_CPU=3 ./scripts/verify-dotnet.sh --tier fast --project Parchwell.LoadGen.Tests --project Parchwell.Verifier.Tests
python3 -m unittest discover -s infra/scripts/phase/tests -p test_probe_v2.py
python3 -m unittest discover -s infra/scripts/phase/tests -p test_archive_inventory_integration.py -k test_v2_actor_error_limit_follows_the_unit_item
```

## Deployment assumptions

None. This set changes offline evidence handling and plans no deployment or real fault. Inputs are synthetic observations supplied at repository boundaries. It makes no claim about client retry rates or Azure behaviour. PR 1's rule applies to future fault plans, including the residual limits above. It cannot turn a failed measurement or missing evidence into a valid result.

## Deferred work

Only the existing post-merge mutation acceptance remains for publication (factory-scenarios.md:20-22). The control session must obtain applicable passing main evidence covering each merged verifier change before publishing a dependent result. One later covering run can serve both. This is impossible on the unmerged source and needs no Azure. Use the existing full main campaign (verifier-c5-mutation.yml, suite fast) under separate dispatch authority if no applicable passing evidence exists. This plan grants no dispatch. Allow one covering campaign per uncovered head, no retries. On exhaustion record the gap and continue with independent work only. On incomplete or failed run open the required fix issue. Publication stays blocked until the applicable summary.json identifies the tested main descendant covering the latest inputs with measurement_complete and break_passed both true. No change to the separate A06 run authority.

## Sources and plan-check answers

(a) Named tests, fixed projects, manifest and explicit input cases. For each PR cap discretionary failure diagnosis at one pass per named test, fixture corrections at the listed cases and qualification renewal at one per changed committed source head. At exhaustion push -wip and hand off to the next session. No mutation survivor work or discretionary retries here. Existing required review and verification rules remain in force.

(b) Both remedies follow the recorded decision. For adoption with this plan, tracing includes harmless and inherited limits in both kinds of plans so the checker can detect omissions. Unknown maxima are treated as reachable. A projection showing exhaustion requires reassessment. These are deliberately conservative interpretations. Only loss of optional detail is harmless. No new scientific judgement or data-plane capability. Evidence authority follows docs/blueprint.md:173 and docs/adr/ADR-019.md:17-22.

(c) No unmerged prerequisite. Main already includes the A06 totals path. Q1 depends only on the committed tree, its history and the recorded approval. Q2 uses existing test fixtures and the CI toolchain. No dependency on external service behaviour.

(d) All file and line references use the named base. GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/rules/branches/main on 2026-12-31 lists .NET verification, Lifecycle verification and Codex review gate. Compatibility evidence follows.

- Both roles load the owner file and apply step 1 (.agents/skills/plan-pr/SKILL.md:6,20 and .agents/skills/plan-check/SKILL.md:6,20). The blocking channel is factory-planning.md:7. The template at 17-34 already has the harness field.
- In .github/workflows/dotnet-verification.yml:15-50,246-409 the docs-only path (scripts/docs-skip-gate.py:136-166) applies to PR 1 alone. All PRs still check startup budgets (scripts/startup-bytes.py:273-287,318-355,384-406), covered by T6. Workflow lines 301-317 check unchanged workflows only (scripts/azure-trigger-gate.py:4-8,285-290). The Python suites at 318-349,358-367 exercise unchanged gate and reader interfaces, including isolated Git fixtures at scripts/tests/test_startup_bytes.py:106-109 and scripts/tests/test_review_reading.py:89-94. No script, skill or read set change. Docs advisory is separate (.github/workflows/docs-advisory.yml:10-23).
- Runtime PRs take workflow lines 48-245,286-300,350-357,389-463. The project matrix runs existing test classes via scripts/verify-dotnet.sh:584-656, with the same report and shard contract (scripts/check-dotnet-matrix.py:311-357) and locked worker image entry points (scripts/verify-worker-images.sh:36-60). No build file, image startup or shared library change. Lifecycle installs pinned tools (infra/scripts/lifecycle/install-tools.sh:23,131) and discovers the phase tests through infra/scripts/tests/test_phase_bridge.py:1-9. Offline workflow/chart checks use unchanged orchestration and host settings (infra/scripts/lifecycle/check-offline.sh:408-461, charts/parchwell/tests/check-loadgen-host.sh:11-15, charts/parchwell/tests/test_loadgen_host.py:84-101).
- G2 covers verifier tests and permits the qualification path (scripts/check-verifier-tests.py:1-14,1278-1344). G3 keeps budget_seconds fixed (scripts/mutation-gate-inputs.py:341-376), G4 sees no build files (scripts/build-file-gate.py:142-154). G5 compares existing cases and assertions (scripts/check-tests.py:1-15,639-676). Exact replacements may flag G2/G5. Preserve each case, document exact before and after expectations, and require Hari's approving review on the final PR head for the routed findings, never waive a genuine weakening. scripts/gate-route.py:215-232,279-330 reports on PRs and checks head approval on merge groups.
- G6 (scripts/plan-scope-gate.py:138-154,217-257,510-575,630-657,701-755,826-840,1118-1121,1174-1241) has no admitted path for PR 1. For both runtime PRs require Hari's active ready label and Route A approval naming this pointer and SHA, with Hari's current +1 if bot-authored or marked. Use the Markdown plan heading, unique blob and pointer links on the single `**Approved plan/specification:**` line, only reading-list change paths and correct trailers. Codex review gate at workflow lines 476-494 and scripts/codex-review-gate.py:514-648,695-714 needs valid head code and security review evidence and no outstanding gate failures.
- Q1 uses docs/operations/verifier-mutation.md:104-106,114 and c5_runtime.py:5656-5716,5746-5764,5817-5859,6354-6395. The qualification's shared inputs (c5-runtime-qualification.json:235-242,406-417) change, the targets in stryker-c5-config.json:17-24 do not. Only shared-input assessment renewal by the existing command, no separate layout calculation (factory-scenarios.md:37-39). Post-merge full campaign uses .github/workflows/verifier-c5-mutation.yml:3-23,225-287 and c5_workflow.py:1778-1792. It consumes the same targets and emits the required summary.
- Schema one retains the wire and archive reader (SingleActionWire.cs:12-14,32-51 on the verifier side, archive.py:2717-2723). SingleActionCapture.cs:47-68,106-146 feeds SingleActionWorker.cs:49-64,90-145,165-233. SingleActionHandler.cs:58-66,104-123 applies R7 before the existing row checks at SingleActionRepeatJudgement.cs:13-58. Configuration and security checks at SingleActionConfigurationJudgement.cs:21-55 keep their original evidence.
- V2 capacities come from ProbeV2Options.cs:35-42 and the verifier's :135-150. ProbeV2Stage.cs:13-39 and ProbeV2Worker.cs:155-159,230-257,328-332 retain existing stages and clocks. ProbeV2Capture.cs:49-90,147-156,213-231 and both ProbeV2Wire.cs repeat types need R9-R10. ProbeV2Host.cs:125-164 checks actual limit diagnostics. ProbeV2Inputs.cs:11-41,65-95, probe_v2.py:297-310,552-608,648-715 and archive.py:2165-2181 need R11 via the shared Python shape check and paired C# readers. ProbeV2Handler.cs:82-94,135-155 must apply R12-R13 alongside ProbeV2ErrorTotals.cs:16-42. The existing judge checks order and evidence (SingleActionRepeatJudgement.cs:129-162,196-251) and propagates invalidity and security independently (SingleActionConfigurationJudgement.cs:273-301,362-375).

(e) For PR 1 use independent scenario definitions, contracts, code, observation logs and approval as in T1-T5. For proposed changes compare test inputs and results with the issue, existing consumers and fixed rule, never a draft's own safety label. For PRs 2-3 use fixed limits and resolved declarations from SingleActionDefinitionReader.cs:99-118 and the V2 sources above, frozen job and dependency coordinates, and registered identity. The data supplies rows, counts, group keys, times, outcome, diagnostics and admission. It cannot select capacity. A false skip cannot excuse a valid attempted row because the judge independently checks admission, empty skipped fields and source delivery (SingleActionRepeatJudgement.cs:154-165, SingleActionConfigurationJudgement.cs:303-325). Test a forged skip with full rows and missing count -> invalid v2_wire and no accepted outcome. Group agreement checks consistency only. No claim to reconstruct events absent from the capture. Q1 compares independent committed inputs to stored measurements.

(f) None. No startup rule deleted or moved.

## Reading list

```reading-list
base 3fc3479b05b2d39d92c1f6174dd296fe4f8e39e9
section AGENTS.md lines 63-69
change docs/agents/factory-planning.md
section docs/agents/factory-planning.md lines 5-11
section docs/agents/factory-planning.md lines 17-34
change docs/engineering/startup-budgets.md
section docs/engineering/startup-budgets.md lines 1-233
section docs/blueprint.md line 173
section docs/adr/ADR-019.md lines 17-22
section .agents/skills/plan-pr/SKILL.md line 6
section .agents/skills/plan-pr/SKILL.md line 20
section .agents/skills/plan-check/SKILL.md line 6
section .agents/skills/plan-check/SKILL.md line 20
section .github/workflows/dotnet-verification.yml lines 15-50
section .github/workflows/dotnet-verification.yml lines 51-158
section .github/workflows/dotnet-verification.yml lines 159-245
section .github/workflows/dotnet-verification.yml lines 246-300
section .github/workflows/dotnet-verification.yml lines 301-367
section .github/workflows/dotnet-verification.yml lines 368-409
section .github/workflows/dotnet-verification.yml lines 410-463
section .github/workflows/dotnet-verification.yml lines 476-494
section .github/workflows/docs-advisory.yml lines 10-23
section scripts/docs-skip-gate.py lines 136-166
section scripts/startup-bytes.py lines 273-287
section scripts/startup-bytes.py lines 318-355
section scripts/startup-bytes.py lines 384-406
section scripts/azure-trigger-gate.py lines 4-8
section scripts/azure-trigger-gate.py lines 285-290
section scripts/tests/test_startup_bytes.py lines 106-109
section scripts/tests/test_review_reading.py lines 89-94
section scripts/check-verifier-tests.py lines 1-14
section scripts/check-verifier-tests.py lines 1278-1344
section scripts/check-tests.py lines 1-15
section scripts/check-tests.py lines 639-676
section scripts/mutation-gate-inputs.py lines 341-376
section scripts/build-file-gate.py lines 142-154
section scripts/plan-scope-gate.py lines 138-154
section scripts/plan-scope-gate.py lines 217-257
section scripts/plan-scope-gate.py lines 510-575
section scripts/plan-scope-gate.py lines 630-657
section scripts/plan-scope-gate.py lines 701-755
section scripts/plan-scope-gate.py lines 826-840
section scripts/plan-scope-gate.py lines 1118-1121
section scripts/plan-scope-gate.py lines 1174-1241
section scripts/gate-route.py lines 215-232
section scripts/gate-route.py lines 279-330
section scripts/codex-review-gate.py lines 514-648
section scripts/codex-review-gate.py lines 695-714
section scripts/verify-dotnet.sh lines 8-25
section scripts/verify-dotnet.sh lines 584-656
section scripts/check-dotnet-matrix.py lines 311-357
section scripts/verify-worker-images.sh lines 36-60
section infra/scripts/lifecycle/install-tools.sh line 23
section infra/scripts/lifecycle/install-tools.sh line 131
section infra/scripts/tests/test_phase_bridge.py lines 1-9
section infra/scripts/lifecycle/check-offline.sh lines 408-461
section charts/parchwell/tests/check-loadgen-host.sh lines 11-15
section charts/parchwell/tests/test_loadgen_host.py lines 84-101
section docs/agents/factory-scenarios.md lines 20-22
section docs/agents/factory-scenarios.md lines 37-39
section docs/operations/verifier-mutation.md lines 104-106
section docs/operations/verifier-mutation.md line 114
section .github/workflows/verifier-c5-mutation.yml lines 3-23
section .github/workflows/verifier-c5-mutation.yml lines 225-287
section tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py lines 1778-1792
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 5656-5716
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 5746-5764
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 5817-5859
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 6354-6395
change tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json
section tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json lines 1-6
section tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json lines 235-242
section tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json lines 406-417
section tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json lines 3240-3270
section tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json lines 17-24
change docs/operations/single-action-contract.md
section docs/operations/single-action-contract.md lines 27-31
section docs/operations/single-action-contract.md lines 68-76
section docs/operations/single-action-contract.md lines 104-119
section docs/operations/single-action-contract.md line 141
section docs/operations/single-action-contract.md line 215
section docs/operations/single-action-contract.md line 259
section docs/operations/single-action-contract.md lines 266-274
change docs/operations/verifier-contract.md
section docs/operations/verifier-contract.md lines 11-21
section scenarios/A05/expected.yaml lines 47-50
section src/Parchwell.LoadGen/IdleObservation/IdleObservationCapture.cs lines 28-41
section src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectRun.cs lines 26-42
section src/Parchwell.Scenarios/Loading/SingleActionDefinitionReader.cs lines 99-118
change src/Parchwell.LoadGen/SingleAction/SingleActionCapture.cs
section src/Parchwell.LoadGen/SingleAction/SingleActionCapture.cs lines 8-68
section src/Parchwell.LoadGen/SingleAction/SingleActionCapture.cs lines 106-146
section src/Parchwell.LoadGen/SingleAction/SingleActionWorker.cs lines 49-64
section src/Parchwell.LoadGen/SingleAction/SingleActionWorker.cs lines 90-145
section src/Parchwell.LoadGen/SingleAction/SingleActionWorker.cs lines 165-233
section src/Parchwell.Verifier/Common/SingleAction/SingleActionWire.cs lines 12-14
section src/Parchwell.Verifier/Common/SingleAction/SingleActionWire.cs lines 32-51
change src/Parchwell.Verifier/VerifyRun/SingleAction/SingleActionHandler.cs
section src/Parchwell.Verifier/VerifyRun/SingleAction/SingleActionHandler.cs lines 58-66
section src/Parchwell.Verifier/VerifyRun/SingleAction/SingleActionHandler.cs lines 104-123
section src/Parchwell.Verifier/VerifyRun/SingleAction/SingleActionRepeatJudgement.cs lines 13-58
section src/Parchwell.Verifier/VerifyRun/SingleAction/SingleActionRepeatJudgement.cs lines 129-165
section src/Parchwell.Verifier/VerifyRun/SingleAction/SingleActionRepeatJudgement.cs lines 196-251
section src/Parchwell.Verifier/VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs lines 21-55
section src/Parchwell.Verifier/VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs lines 273-301
section src/Parchwell.Verifier/VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs lines 303-325
section src/Parchwell.Verifier/VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs lines 362-375
change tests/Parchwell.LoadGen.Tests/SingleAction/SingleActionCaptureTests.cs
section tests/Parchwell.LoadGen.Tests/SingleAction/SingleActionCaptureTests.cs lines 165-175
section tests/Parchwell.LoadGen.Tests/SingleAction/SingleActionCaptureTests.cs lines 193-223
section tests/Parchwell.LoadGen.Tests/SingleAction/SingleActionCaptureTests.cs lines 246-262
section tests/Parchwell.LoadGen.Tests/SingleAction/SingleActionCaptureTests.cs lines 359-396
section tests/Parchwell.LoadGen.Tests/SingleAction/SingleActionCaptureTests.cs lines 573-607
section tests/Parchwell.LoadGen.Tests/SingleAction/SingleActionCaptureTests.cs lines 843-865
section tests/Parchwell.LoadGen.Tests/SingleAction/SingleActionCaptureTests.cs lines 902-925
change tests/Parchwell.LoadGen.Tests/SingleAction/SingleActionLifecycleTests.cs
section tests/Parchwell.LoadGen.Tests/SingleAction/SingleActionLifecycleTests.cs lines 64-90
section tests/Parchwell.LoadGen.Tests/SingleAction/SingleActionLifecycleTests.cs lines 156-178
section tests/Parchwell.LoadGen.Tests/SingleAction/SingleActionLifecycleTests.cs lines 265-267
section tests/Parchwell.LoadGen.Tests/SingleAction/SingleActionLifecycleTests.cs lines 342-350
change tests/Parchwell.Verifier.Tests/SingleAction/SingleActionHandlerTests.cs
section tests/Parchwell.Verifier.Tests/SingleAction/SingleActionHandlerTests.cs lines 48-90
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Options.cs lines 35-42
section src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Options.cs lines 135-150
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Stage.cs lines 13-39
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Worker.cs lines 155-159
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Worker.cs lines 230-257
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Worker.cs lines 328-332
change src/Parchwell.LoadGen/SingleActionV2/ProbeV2Capture.cs
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Capture.cs lines 8-24
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Capture.cs lines 49-90
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Capture.cs lines 147-156
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Capture.cs lines 213-231
change src/Parchwell.LoadGen/SingleActionV2/ProbeV2Wire.cs
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Wire.cs lines 22-65
change src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Wire.cs
section src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Wire.cs lines 22-42
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Host.cs lines 125-164
change src/Parchwell.LoadGen/SingleActionV2/ProbeV2Inputs.cs
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Inputs.cs lines 11-41
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Inputs.cs lines 65-95
change src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Handler.cs
section src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Handler.cs lines 82-94
section src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Handler.cs lines 135-155
section src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2ErrorTotals.cs lines 16-42
change infra/scripts/phase/probe_v2.py
section infra/scripts/phase/probe_v2.py lines 297-310
section infra/scripts/phase/probe_v2.py lines 552-608
section infra/scripts/phase/probe_v2.py lines 648-715
section infra/scripts/phase/archive.py lines 2165-2181
section infra/scripts/phase/archive.py lines 2717-2723
change infra/scripts/phase/tests/test_probe_v2.py
section infra/scripts/phase/tests/test_probe_v2.py lines 44-57
section infra/scripts/phase/tests/test_probe_v2.py lines 1325-1350
section infra/scripts/phase/tests/test_probe_v2.py lines 1657-1713
section infra/scripts/phase/tests/test_probe_v2.py lines 1730-1756
change infra/scripts/phase/tests/test_archive_inventory_integration.py
section infra/scripts/phase/tests/test_archive_inventory_integration.py lines 625-659
change tests/Parchwell.LoadGen.Tests/SingleActionV2/ProbeV2CaptureTests.cs
section tests/Parchwell.LoadGen.Tests/SingleActionV2/ProbeV2CaptureTests.cs lines 13-49
section tests/Parchwell.LoadGen.Tests/SingleActionV2/ProbeV2CaptureTests.cs lines 69-157
change tests/Parchwell.LoadGen.Tests/SingleActionV2/ProbeV2LifecycleTests.cs
section tests/Parchwell.LoadGen.Tests/SingleActionV2/ProbeV2LifecycleTests.cs lines 23-45
section tests/Parchwell.LoadGen.Tests/SingleActionV2/ProbeV2LifecycleTests.cs lines 630-655
section tests/Parchwell.LoadGen.Tests/SingleActionV2/ProbeV2LifecycleTests.cs lines 892-940
change tests/Parchwell.LoadGen.Tests/SingleActionV2/ProbeV2InputsTests.cs
section tests/Parchwell.LoadGen.Tests/SingleActionV2/ProbeV2InputsTests.cs lines 59-95
change tests/Parchwell.Verifier.Tests/SingleAction/ProbeV2HandlerTests.cs
section tests/Parchwell.Verifier.Tests/SingleAction/ProbeV2HandlerTests.cs lines 205-283
section tests/Parchwell.Verifier.Tests/SingleAction/ProbeV2HandlerTests.cs lines 352-366
```

## Open questions for Hari

None. The decision selects both changes. Approval of this revision is still required.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope. If a partial change would strand a reader or lose required evidence, do not merge it. Keep each PR independently green.
