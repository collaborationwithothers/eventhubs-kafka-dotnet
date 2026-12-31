# Dispatch inputs

Document the authorizing issue number in each affected runbook. Keep the source run ID required for both lag workflows.

## Goal and authority

[Issue #1146](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1146), approved at item level by Hari's ready-for-agent label. No later decisions. The issue states:

> ## Outcome
>
> Each of the 5 operational runbooks accurately documents the required `issue_number` `workflow_dispatch` input alongside any existing workflow inputs.
>
> ## Acceptance criteria
>
> - [ ] All 5 listed runbooks under `docs/operations/` state that `issue_number` is a required `workflow_dispatch` input and no longer claim the workflow takes no inputs or only `source_run_id`.
> - [ ] `npm run check:docs` reports zero warnings on the updated files.

## Scope

One documentation PR. Only change the dispatch descriptions in the five files marked `change` below. Leave every other path unchanged, including workflows and scripts. Estimate on 2026-12-31, 12 changed lines across 5 files from replacing each of the 6 matching paragraphs on its own line (search for `has one trigger` or `takes one input`).

## External contracts

The workflow files own the existing inputs. Each `issue_number` is the authorizing GitHub issue number. Each `source_run_id` identifies the run to read. Both keys have string type wherever present. No new contract.

## Requirements

1. WHEN documenting the throttle extract, attribution extract, judge recount and published inputs smoke under "What runs", THEN identify `issue_number` as the sole required `workflow_dispatch` input and explain its meaning above. Remove the no-input claim.
2. WHEN documenting the lag log under "What runs" and client lag under "The extract", THEN state separately for each that `workflow_dispatch` requires both `issue_number` and `source_run_id`. Explain the authorizing issue number and keep the source ID constraints explicitly tied to `source_run_id`.
3. WHEN checking the runbooks, THEN require zero warnings in every changed file. A failed scan, missing or contradictory input description, or warning in any changed file blocks acceptance.

## Invariants and safety

Keep the workflow links, main-only restriction, sole trigger, approvals, run limits and failure instructions intact. Do not assign a fixed issue number, change policy or dispatch anything.

## Test map and acceptance commands

From the repository root on the implementation branch with the locked docs dependencies installed and Node >=24:

- R1, Single input. Use `git diff 725c4465ccb26c1048717d309377945e4ee66c67 -- docs/operations` and read each resulting runbook against the corresponding YAML in the reading list. For c05-throttle-extract, c18-attribution-extract, judge-recount and published-inputs-smoke expect exactly the required set `{issue_number}` under `workflow_dispatch` and the meaning above. Reject optional wording, extra inputs and any remaining no-input claim.
- R2, Lag inputs. In the same comparison check h02-lag-log and h02-client-lag independently in h02-lag-log.md. Expect exactly the required set `{issue_number, source_run_id}` and meanings above in each, with unchanged respective source patterns. Fail if only one passage is corrected or either still claims a single input.
- R3, Docs scan. Run `npm run check:docs` and inspect both output streams. Expect exit 0 and zero warnings on the five paths, even if warnings elsewhere are advisory. Reject an exit 0 with a warning on any of those paths. Record the comparisons and scan result in the PR.

## Deployment assumptions

None. No runtime or external service behavior needed.

## Sources and plan-check answers

All line references below use the reading list base. The input definitions are lines 3-9 of the matching workflows and 3-13 for both lag workflows. The corresponding lines of prose are in the reading list.

(a) Fixed comparisons and scan. Cap warning dispositions in changed files at 6 (one per planned edit as a workload allowance). On exhaustion with any remaining, push -wip and hand off to the next session. Unchanged files get a blanket note.

(b) No broader change. (c) No external behavior under test. (e) No enforced checks added or changed. (f) No startup rule moves.

(d) Routes:

- package.json:5-8 invokes scripts/check-docs.mjs:10-50 on tracked Markdown including these files. The plugins in .remarkrc.mjs:1-7 and scripts/docs-rules.mjs:74-128 allow plain ASCII prose and inline code with unchanged links and numbering.
- Required checks per docs/agents/factory-implementation.md:36. Regular operations Markdown qualifies under scripts/docs-skip-gate.py:136-166. In .github/workflows/dotnet-verification.yml:15-42,246-408 the docs path skips aggregate and lifecycle work. The remaining checks still apply. The edits touch neither workflow triggers nor startup reads (scripts/azure-trigger-gate.py:2-8, scripts/startup-bytes.py:274-282, docs/engineering/startup-budgets.md JSON block).
- The test and mutation inputs are unchanged (scripts/check-verifier-tests.py:2-14, scripts/check-tests.py:2-14, scripts/mutation-gate-inputs.py:113-117). The operations paths are unprotected under scripts/plan-scope-gate.py:240-258,1118-1121. Passing checks return success through scripts/gate-route.py:279-300.
- The same workflow at 476-493 runs scripts/codex-review-gate.py:677-714. It reports on the PR and requires a passing review record on the merge group. No path exemption assumed.

## Reading list

```reading-list
base 725c4465ccb26c1048717d309377945e4ee66c67
change docs/operations/c05-throttle-extract.md
section docs/operations/c05-throttle-extract.md line 7
section .github/workflows/c05-throttle-extract.yml lines 3-9
change docs/operations/c18-attribution-extract.md
section docs/operations/c18-attribution-extract.md line 7
section .github/workflows/c18-attribution-extract.yml lines 3-9
change docs/operations/judge-recount.md
section docs/operations/judge-recount.md line 7
section .github/workflows/judge-recount.yml lines 3-9
change docs/operations/published-inputs-smoke.md
section docs/operations/published-inputs-smoke.md line 17
section .github/workflows/published-inputs-smoke.yml lines 3-9
change docs/operations/h02-lag-log.md
section docs/operations/h02-lag-log.md lines 9-13
section docs/operations/h02-lag-log.md line 126
section .github/workflows/h02-lag-log.yml lines 3-13
section .github/workflows/h02-client-lag.yml lines 3-13
section package.json lines 5-8
section scripts/check-docs.mjs lines 10-50
section .remarkrc.mjs lines 1-7
section scripts/docs-rules.mjs lines 74-128
section docs/agents/factory-implementation.md line 36
section scripts/docs-skip-gate.py lines 136-166
section .github/workflows/dotnet-verification.yml lines 15-42
section .github/workflows/dotnet-verification.yml lines 246-408
section .github/workflows/dotnet-verification.yml lines 476-493
section scripts/azure-trigger-gate.py lines 2-8
section scripts/startup-bytes.py lines 274-282
section docs/engineering/startup-budgets.md lines 1-537
section scripts/check-verifier-tests.py lines 2-14
section scripts/check-tests.py lines 2-14
section scripts/mutation-gate-inputs.py lines 113-117
section scripts/plan-scope-gate.py lines 240-258
section scripts/plan-scope-gate.py lines 1118-1121
section scripts/gate-route.py lines 279-300
section scripts/codex-review-gate.py lines 677-714
section AGENTS.md lines 67-69
```

## Open questions for Hari

None

## Stop rule

Stop and hand off under AGENTS.md GOVERNANCE "Handoffs" if the contract, requirements or scope must change.
