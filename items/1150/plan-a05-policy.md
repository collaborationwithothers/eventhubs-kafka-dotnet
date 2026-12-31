# a05-policy contract-grade plan

Record the workflow's narrow permission to apply and delete the blocked-path policy. Keep the producer stall permission separate and unchanged.

## Goal and authority

[Issue #1150](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1150) is the sole item. No split or subsequent decision changes its scope.

> ## Outcome
>
> ADR-020 agrees with the policies that the workflows are authorised to apply.
>
> ## Acceptance criteria
>
> - A reader of ADR-020 can tell that the A05 blocked-path policy is permitted, and by which decision.
> - The text does not permit a policy that no plan or decision names.

## Scope

Base main: `725c4465ccb26c1048717d309377945e4ee66c67`. One PR, `a05-policy`. Change only the workflow ownership bullet of the Decision in `docs/adr/ADR-020.md:20`. All other paths stay unchanged, including the blueprint, scripts, workflows, scenarios and results. Size estimate on 2026-12-31: one file, two changed lines (replace one paragraph in place).

## External contracts

Insert exactly this published sentence after the existing sentence ending in "Stall". Keep the Markdown link.

```markdown
For A05 C1 only, workflows also apply and delete the blocked-path Kubernetes NetworkPolicy for the action Job's single pod ([decision 8188989593](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1099#issuecomment-8188989593), point 2).
```

## Requirements

1. WHEN reading the workflow responsibilities THEN the added sentence identifies both operations, the sole A05 configuration, stage and pod and the deciding source.
2. WHEN considering any other policy or target THEN the amendment grants no permission. Preserve the existing K03 producer-subject limitation and its ADR-024 reference verbatim. If the source or insertion point is missing, ambiguous or contradicted, stop before publishing a conflicting change.

## Invariants and safety

Keep infrastructure ownership with workflows. No new network permission, security group experiment, runtime assertion, dispatch, result or verdict. Hari retains merge authority. No enforced checks added or changed.

## Test map and acceptance

From the repository root with the proposed change present, set `base=725c4465ccb26c1048717d309377945e4ee66c67`. Run `git diff --check "$base"` (exit zero, no diagnostics), `git diff --name-status "$base"` (only M for the scoped path), and `git diff "$base" -- docs/adr/ADR-020.md`. Inspect that diff as follows. Any command error, missing evidence or mismatch fails acceptance.

- R1, decision trace. Compare the insertion to the literal sentence above including the destination and point. Expect exactly one copy at the specified boundary. Reject an omitted deletion, wrong decision or duplicate.
- R2, permission boundary. Removing that insertion and its separating space must recover the original file byte for byte. Expect no grant for A05 C0, C2, a judge pod or A06, and no change to K03. Reject even an otherwise correct insertion accompanied by removal of the K03 qualifier.

## Sources and route checks

All file lines refer to the base above.

- Scope evidence, not an additional issue decision: [Hari's decision on #1099, point 2](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1099#issuecomment-8188989593) specifies one pod and a blocked path. The inventory's NSG wording (docs/blueprint.md:625) does not describe this mechanism. See also workflow ownership and the existing index at lines 175-177 and 265-267. The restriction to C1 action follows infra/scripts/phase/probe_v2.py:29,817,839-845,873-876,897-901. The separate producer stall is in docs/adr/ADR-024.md:21.
- (a) No variable-size execution. (b) No broader outcome. The explicit configuration and stage reflect the existing script. (c) No off-branch behavior needed. The decision is documentary evidence. (e) No check inputs. (f) No startup rule moved.
- (d) Required statuses and protected review: docs/agents/factory-implementation.md:33-37,42. In .github/workflows/dotnet-verification.yml:33-42,48-50,143-145,160-162,215-232,247-286,350-376,390-409,496-498, the regular Markdown edit qualifies for docs-only handling via scripts/docs-skip-gate.py:136-166. Lifecycle reports the skip and .NET verification retains its unconditional checks and self-tests. No changed test inputs or build files.
- The aggregate's routed checks accept unchanged mutation inputs and no test moves (scripts/mutation-gate-inputs.py:113-117,441-457), no verifier or other test paths (scripts/check-verifier-tests.py:148-150 and scripts/check-tests.py:67-71), and no admitted paths (scripts/plan-scope-gate.py:240-244,1118-1121). Passing commands pass through scripts/gate-route.py:279-292. Trigger and startup checks (same workflow:301-318,364-365) read workflow YAML and listed reads, excluding this ADR (scripts/azure-trigger-gate.py:285-295, scripts/startup-bytes.py:273-287, docs/engineering/startup-budgets.md:7-537).
- Codex review gate (same workflow:476-494, scripts/codex-review-gate.py:486-538,674-714) reports on PRs and enforces in the merge group. It accepts a uniquely bound PR with valid review evidence and no gate failures irrespective of this document's content. Require actual review clearance. No subsequent runtime route.

## Deployment assumptions

None. This changes only the decision record.

## Reading list

```reading-list
base 725c4465ccb26c1048717d309377945e4ee66c67
change docs/adr/ADR-020.md
section docs/adr/ADR-020.md lines 17-21
section docs/adr/ADR-024.md line 21
section docs/blueprint.md lines 175-177
section docs/blueprint.md lines 265-267
section docs/blueprint.md line 625
section infra/scripts/phase/probe_v2.py lines 29-29
section infra/scripts/phase/probe_v2.py lines 817-817
section infra/scripts/phase/probe_v2.py lines 839-845
section infra/scripts/phase/probe_v2.py lines 873-876
section infra/scripts/phase/probe_v2.py lines 897-901
section docs/agents/factory-implementation.md lines 33-42
section .github/workflows/dotnet-verification.yml lines 33-50
section .github/workflows/dotnet-verification.yml lines 143-145
section .github/workflows/dotnet-verification.yml lines 160-162
section .github/workflows/dotnet-verification.yml lines 215-232
section .github/workflows/dotnet-verification.yml lines 247-286
section .github/workflows/dotnet-verification.yml lines 301-318
section .github/workflows/dotnet-verification.yml lines 350-376
section .github/workflows/dotnet-verification.yml lines 390-409
section .github/workflows/dotnet-verification.yml lines 476-498
section scripts/docs-skip-gate.py lines 136-166
section scripts/mutation-gate-inputs.py lines 113-117
section scripts/mutation-gate-inputs.py lines 441-457
section scripts/check-verifier-tests.py lines 148-150
section scripts/check-tests.py lines 67-71
section scripts/plan-scope-gate.py lines 240-244
section scripts/plan-scope-gate.py lines 1118-1121
section scripts/gate-route.py lines 279-292
section scripts/azure-trigger-gate.py lines 285-295
section scripts/startup-bytes.py lines 273-287
section docs/engineering/startup-budgets.md lines 7-537
section scripts/codex-review-gate.py lines 486-538
section scripts/codex-review-gate.py lines 674-714
section AGENTS.md lines 67-69
```

## Open questions for Hari

None.

## Stop rule

Stop and hand off under AGENTS.md "Handoffs" (lines 67-69) if a contract, requirement or scope needs changing.
