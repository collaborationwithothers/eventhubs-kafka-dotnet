# evidence-limits contract-grade plan

A fault can fill the evidence store before the repeat has an outcome. I recommend a planning rule that catches this risk before an Azure run. Hari still needs to choose the remedy.

## Goal and authority

[Issue #1161](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1161), trusted body, binding sections quoted below. The [tool assignment](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1161#issuecomment-8259598577) names Codex. No decision, approval, parent, split or earlier plan. Select the whole retrospective.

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

## Scope

Base main `572748e5324753118326f11b900e66b76b166700`. One protected governance PR conditional on the rule-only choice. The issue's account of a named risk backed by an estimate motivates testing that exact gap. A shared rule reaches other evidence limits too. A harness change could protect existing executions directly but would require deciding which data may be lost without invalidating evidence. The rule alone changes future planning and checking. It cannot rescue a run or guarantee that a measured rate will never be exceeded. The issue assigns the immediate A06 repair separately to #1103.

Allowed changes only:

- `docs/agents/factory-planning.md` - append the contract below to "Item lifecycle step 1: Plan and plan check" after the infrastructure paragraph, before the next heading.
- `docs/engineering/startup-budgets.md` - update only affected JSON budget values in the same PR.

All other paths frozen, including skills, workflows, harness, verifier, scenarios, expected outcomes, verdicts and results. No workflow dispatch or new measurement of a real fault. No new scenario or change to evidence validity. Estimate (2026-12-31) of 20 changed lines in 2 files, based on a scratch diff of the insertion and measured budget replacements (8 additions plus 6 replacements counted both ways).

Dispatch budget: none

## External contracts

Insert this rule once, verbatim, as Markdown paragraphs with one blank line between paragraphs and around the insertion. It binds both roles under their existing step 1 reads. No new template field, comment marker, protocol or runtime format.

```markdown
**Limits on recorded evidence.** For each fault and configuration under test, the item or contract-grade plan traces every limit on recording evidence through capture, transfer and judgement. Include inherited limits and shared capacity. Cite the source or planned contract for the unit, first amount that triggers the limit, reset window, writers and effect. The checker independently traces the same paths and reports omissions.

A measured rate is required if the fault can drive recording to that trigger and triggering it can end the repeat early or leave it incomplete or invalid. Treat an unknown maximum as reachable. A proved maximum below the trigger needs no rate. Neither does a limit shown by contract and boundary test to preserve terminal observation and all required evidence and checks at and beyond the trigger. Continuing with evidence the judge rejects does not qualify.

Where required, cite an observed rate for that fault under applicable conditions, with amount, elapsed time and source. Show how it applies to the planned load, bursts and full exposure between resets. Include prior occupancy and all writers in the same units. Compare the resulting demand with the trigger. A projection is an estimate, never proof of a maximum. If the measurement indicates the trigger can be hit in the planned exposure, revise the design or capacity and reassess before approval. Apply the existing deployment assumption rules to residual uncertainty.

The checker reports a blocking finding for any missing, unreadable, inconsistent or insufficient support. An estimate alone or naming a risk cannot replace a required measurement. Check each limit separately. One unresolved limit blocks the plan.
```

## Requirements and enforced checks

1. WHEN Hari records the rule-only choice and approves this plan THEN add the shared text. Otherwise do not implement this PR. A different remedy needs a fresh scope decision.
2. WHEN planning or checking a fault THEN apply the first paragraph to the full recording path, even if no limit appears in the draft. If there is no applicable limit, no measurement is due.
3. WHEN a limit exists THEN apply paragraphs two through four independently per limit. Report any unmet obligation under the existing blocking findings format. Reassess on new evidence before clearing the finding. An incomplete trace never establishes an exemption.
4. WHEN the rule changes startup bytes THEN remeasure the committed tree and set every affected budget to its measured value. A failed read or partial update cannot pass.

## Invariants and safety

Keep the verifier's authority over captured evidence intact. No permission to discard required data, change a verdict, relax a test, spend money or run Azure. Hari reviews and merges the protected paths. For any existing test fixture rejected by a new check, preserve every case, assertion and boundary while correcting the fixture, or for intentionally invalid input retain it and change only expected values to the exact new results. Never loosen assertions or change checks. List each change and forcing check in PR implementation notes for cold and Codex review. No fixture edits are in scope here.

## Test map

Manual, synthetic paper cases. For each, use the inserted text alone to write the planner obligation and independently derive the checker outcome. PASS means no finding under this rule alone. BLOCK means a blocking finding. Unless varied, the supplied facts stand for cited contracts and a complete trace. Each store starts empty with one writer, resets after the repeat and stops the repeat on recording entry 4. The injected fault can produce unbounded entries. No real service behaviour is assumed.

- T1 (R1) Read the approval and compare the installed text byte for byte with the block. Rule only with approval and exact insertion -> PASS. Missing choice, harness only, both or neither -> stop this implementation. Missing checker paragraph -> BLOCK. Catches treating tool assignment as approval or addressing planners alone.
- T2 (R2,R3) No store limit -> no rate, PASS. Proven maximum 3 -> no rate, PASS. Maximum 4 or unknown with only an estimated rate and named risk -> rate required, BLOCK. Change to a store allowing 4 and stopping on 5 with proved maximum 4 -> no rate, PASS. Catches confusing capacity with first failure.
- T3 (R3) Synthetic observation log A for this fault at the planned load records entries at 0.2, 0.5 and 0.8 s over the entire 1 s exposure. Cite A with all timestamps, 3 entries per 1 s, same burst and window, estimated demand 3 and residual variation handled under existing risk rules -> rate required, PASS. With one entry already present, projected total 4 -> BLOCK. With an additional simultaneous writer producing the same trace, total 6 -> BLOCK. With only an unrelated fault log, a missing interval, conflicting records without reconciliation or an unreadable citation -> BLOCK. Catches accepting just any citation or ignoring contention.
- T4 (R2,R3) A diagnostic sample stops growing at 4. Its contract and tests at 4 and 5 show terminal result and every required check and record preserved -> no rate, PASS. Instead let the judge invalidate on truncation at 5 -> rate required, BLOCK without it. Omit the beyond-limit test and provide no other support -> BLOCK. Catches treating continued execution as sufficient.
- T5 (R2,R3) Alongside the safe sample add an inherited transfer file that invalidates the repeat at 4 bytes, with one byte per fault event. Omit it from the plan -> BLOCK. Listing the sample twice still blocks. Supply log A and its T3 analysis in bytes before approval -> rate required for the file alone, PASS. Catches reliance on the draft's inventory or a client-error-only rule.
- T6 (R4) With only the exact rule inserted on this base and old budgets expect exit 1 and six over-budget findings. Correct every affected value -> exit 0 and `startup-bytes: PASS 15 cells`. Catches updating just the drafting role.

## Deployment assumptions

None. No deployed behaviour or external client semantics enter these tests.

## Acceptance commands and evidence

From the repository root on Linux with Git and Python 3, use a local commit containing the insertion before updating budgets. Run `python3 -I scripts/startup-bytes.py measure --rev HEAD` and retain the table. For T6 run `python3 -I scripts/startup-bytes.py check --rev HEAD` before and after committing the budget corrections. On this base the expected bytes in claude-code, codex, antigravity order are planning (95104, 89508, 97399) and plan-check (86785, 86924, 85725), measured in a scratch clone. On a changed base use its measured table and account for any differences. Keep other cells unchanged.

Record T1-T5 inputs and outcomes in PR notes. With BASE set to the implementation merge base, run `git diff --check "$BASE" HEAD` (clean exit 0) and `git diff --numstat "$BASE" HEAD` (only the allowed paths, on this base 8/0 and 6/6 respectively). Compare the diff to R1 and R4. Do not push a partial edit. Retain normal PR checks and review.

## Sources and plan-check answers

(a) Fixed cases and manifest, no variable search or remediation. For discretionary investigation of unexpected failures cap at one diagnostic pass per named test. On exhaustion push -wip and hand off to the next session. Existing mandatory review budgets remain unchanged.

(b) Only the conditional rule branch is proposed. The explicit treatment of a measurement predicting exhaustion and of uncertain reachability is a proposed interpretation for Hari to adopt with the rule. It prevents a citation from excusing a known shortfall. No compulsory harness change. The verifier boundary follows docs/blueprint.md:173 and docs/adr/ADR-019.md:17-22.

(c) No external test dependency. The decision is a prerequisite, never assumed.

(d) Sources below at the base above. Required contexts from GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/rules/branches/main on 2026-12-31. These show compatibility, not a prediction of CI success.

- Both skills read step 1 and apply it (.agents/skills/plan-pr/SKILL.md:7,20 and .agents/skills/plan-check/SKILL.md:7,20). The existing blocking findings channel in factory-planning.md:7 carries omissions.
- .github/workflows/dotnet-verification.yml:15-50,246-285,364-409 and scripts/docs-skip-gate.py:136-166 admit both ordinary Markdown edits for the docs-only .NET verification and Lifecycle verification paths. Startup checking still runs. scripts/startup-bytes.py:273-287,384-406 measures committed reads and requires budget agreement (T6). The test and mutation inputs stay unchanged (scripts/check-verifier-tests.py:1-10, scripts/check-tests.py:67-75, scripts/mutation-gate-inputs.py:113-117). Both paths are H2, so no admitted path for the scope gate (scripts/plan-scope-gate.py:138-142,217-230,1118-1121). Passing checks propagate through scripts/gate-route.py:279-288.
- Codex review gate in that workflow:476-494 and scripts/codex-review-gate.py:514-648,695-714 evaluates head review evidence, not prose. Require completed code and security reviews on head, a valid summary and no blocking findings or integrity failures.

(e) R2-R3 judge the plan's trace, measurements and reasoning. Independently derive configurations, faults, writers, units, thresholds, windows and consequences from scenario inputs, capture and judge sources and applicable approved contracts. For proposed changes compare the proposed contract and boundary tests to the independent issue requirements and unchanged consumers. Never let a draft's own safety label or selected inventory grant an exemption (T4-T5). Validate cited counts and times against the underlying observation record (T3). The fixed rule supplies the decision. R1 uses recorded authority. R4 uses measured Git blobs.

(f) None. Only prose insertion and numeric budgets, no rule removed or moved.

## Reading list

```reading-list
base 572748e5324753118326f11b900e66b76b166700
section AGENTS.md lines 63-69
change docs/agents/factory-planning.md
section docs/agents/factory-planning.md lines 5-11
change docs/engineering/startup-budgets.md
section docs/engineering/startup-budgets.md lines 1-233
section docs/blueprint.md line 173
section docs/adr/ADR-019.md lines 17-22
section .agents/skills/plan-pr/SKILL.md line 7
section .agents/skills/plan-pr/SKILL.md line 20
section .agents/skills/plan-check/SKILL.md line 7
section .agents/skills/plan-check/SKILL.md line 20
section .github/workflows/dotnet-verification.yml lines 15-50
section .github/workflows/dotnet-verification.yml lines 246-285
section .github/workflows/dotnet-verification.yml lines 364-409
section .github/workflows/dotnet-verification.yml lines 476-494
section scripts/docs-skip-gate.py lines 136-166
section scripts/startup-bytes.py lines 273-287
section scripts/startup-bytes.py lines 384-406
section scripts/check-verifier-tests.py lines 1-10
section scripts/check-tests.py lines 67-75
section scripts/mutation-gate-inputs.py lines 113-117
section scripts/plan-scope-gate.py lines 138-142
section scripts/plan-scope-gate.py lines 217-230
section scripts/plan-scope-gate.py lines 1118-1121
section scripts/gate-route.py lines 279-288
section scripts/codex-review-gate.py lines 514-648
section scripts/codex-review-gate.py lines 695-714
```

## Open questions for Hari

Choose and record rule only as written (recommended), harness only, both or neither. The first addresses every fault-driven recording limit before approval without changing the evidence contract. Harness protection would also change runtime behaviour. Neither leaves the reported planning gap. Only the first choice fits this PR.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope. Do not start with the choice or approval outstanding.
