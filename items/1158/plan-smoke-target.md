# Bind the smoke dispatch budget to the selected registry key

Authorize the exact smoke key before entering either protected environment. Carry that key to the resolver and count earlier attempts against the matching allowance.

## Goal and authority

Base main `072de1c96fc889142593c232ec024cfe1ddbf347`. The [issue](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1158) supplies the sole binding outcome. No split, parent plan or subsequent decision.

> ## Outcome
>
> A dispatch of the generic scenario smoke workflow is authorized, counted, and enforced against a budget entry tied to the specific smoke target selected for that run. Running a different smoke target than the one approved, or running a target without a matching budget entry, is refused before Azure access, and downstream resolution uses the authorized target rather than trusting an unbound input.
>
> ## Acceptance criteria
>
> - [ ] A budget entry for the generic scenario smoke workflow identifies a specific smoke target and does not authorize a different smoke target on the same issue.
> - [ ] Dispatching the generic scenario smoke workflow for a target with no approved budget for that target fails closed before any Azure-reaching job or environment is entered.
> - [ ] Dispatching two different smoke targets on the same issue tracks their consumed run counts independently against each target's own budget.
> - [ ] A substituted or mismatched target cannot bypass authorization between the pre-environment check and target resolution.
> - [ ] The offline workflow contract check rejects removing or loosening the target binding from the generic scenario smoke workflow's pre-environment authorization step.
> - [ ] Existing authorization, rehearsal, and run-budget behavior for the main scenario workflow and all other manual-dispatch workflows is not weakened or broken.
> - [ ] No live Azure dispatch is required solely to prove the target-binding rejection and independent counting rules.

## Scope

One PR, smoke-target. The parser, producer, consumer and offline contract must switch together. Only the change entries below may change. Keep triggers, other workflows, registry, resolver code, infrastructure, scenario definitions, expected outcomes, results and all other paths unchanged. This is a protected gate change for Hari (merge autonomy H2). No dispatch or verdict work.

Estimate on 2026-12-31, 341 changed lines in 7 files based on 80 for gate logic, 170 for fixture cases, 65 for wiring and validation and 26 for documentation. No size limit.

Dispatch budget: none

## External contracts and numbered enforced checks

1. WHEN validating the generic workflow CLI THEN require exactly one `--target <T>` matching the whole ASCII pattern `[a-z0-9][a-z0-9-]*` and an exact key in the checked-out registry's smokes object. No trimming, case folding, alias or default. Missing, empty, unknown, invalid or combined with scenario/run-kind flags gives exit 1 `invalid_target`. Forbid --target on all other workflows with the same result. Repeated --target or missing option argument is usage error 2. Preserve registry startup errors. An absent/non-object smokes map gives invalid_target for this workflow. Only a validated key can reach budget lookup.
2. WHEN parsing either budget prefix THEN support exactly `Dispatch budget: workflow=scenario-smoke.yml target=<T> runs=<N>` and `Dispatch extra budget: workflow=scenario-smoke.yml target=<T> runs=<N>` under existing spacing, positive count, fence, approval and confirmation rules. Validate spelling by the pattern in 1. Registry membership is checked at dispatch so a retired key cannot disable unrelated budgets. Forbid target tokens everywhere else. Preserve parsing of the former workflow-only smoke entry as an inert distinct key so historical mixed plans remain usable. It never matches any dispatch or stacks with targeted lines. All other invalid forms give malformed_budget_line. Preserve none, edit, duplicate and trust checks. Use (workflow,T) throughout equality, duplicate detection, parent selection, confirmed issue extras, sums and window selection. Distinct keys coexist. No matching funds gives no_approved_budget.
3. WHEN counting earlier eligible generic runs THEN skip only a string display_title fully matching `Scenario smoke \(([a-z0-9][a-z0-9-]*)\) issue #([1-9][0-9]*)` with a different key. Do not partition by issue (shared parent budgets). Missing, malformed or non-string titles count conservatively. Keep branch, path, time and ID boundaries, prior current-run attempts, rejected-attempt exclusion, API failures, caps and used + 1 > allowed unchanged. Never infer authorization from titles.
4. WHEN the generic gate passes THEN retain all outputs, append `authorized_target=<T>` with LF and report `target=scenario-smoke.yml:<T>` in the existing pass line. On any refusal preserve the existing failure protocol and emit no authorization. In authorize's budget step add only `SMOKE_TARGET: ${{ inputs.target }}` to env and insert `--target "$SMOKE_TARGET"` immediately after the issue argument. Export `authorized_target: ${{ steps.budget.outputs.authorized_target }}` alongside authorized_attempt. Keep the exact run-name at base line 2.
5. WHEN resolving THEN source PARCHWELL_SMOKE_TARGET only from `${{ needs.authorize.outputs.authorized_target }}`. Add REQUESTED_TARGET from `${{ inputs.target }}` solely for comparison. In the existing bash guard after confirmation require `test -n "$PARCHWELL_SMOKE_TARGET"` then `test "$PARCHWELL_SMOKE_TARGET" = "$REQUESTED_TARGET"` under the existing strict mode. Missing or unequal fails before dispatch. Keep the pinned checkout and resolve-smoke command and outputs. No later raw target read. Keep exact needs and conditions for resolve, smoke and stop, including successful resolution for stop. Failed authorization or resolution cannot enter either environment.
6. WHEN checking scenario-smoke.yml offline THEN require the exact title, required string input, budget command, env, exports, resolve binding, guard and dependency conditions in 4-5 against independent literals. Check even if the environment marker is removed. Require the base authorize and resolve step sequences, shells, checkout settings, commands, output mappings and env with just those deltas. Reject extra steps, overrides, failure suppression, conditional skips and alternate target paths there. Require unchanged job set and environment placement. Raise ValueError prefixed `scenario-smoke.yml:` for a binding violation. Retain all existing checks including the exact non-generic contracts.
7. WHEN documenting THEN update the operations gate reference (syntax, field ordering, CLI, failures, pass output, counting and legacy behavior) to own the contract above. In the planning template replace lines 32 and 36 respectively with the following author-facing forms citing that contract. Preserve intervening lines. Combined byte count stays 990 including both LFs.

```text
Dispatch budget: <none, or one line per Azure workflow target as below>
The gate reads `Dispatch budget:` outside Markdown fences from the newest pre-approval item-plan comment (`updated_at <= T_approved`). See [dispatch-budget-gate.md](../operations/dispatch-budget-gate.md). Use `Dispatch budget: none` alone for no Azure dispatch. Otherwise use one line per target in exact order with single ASCII spaces and positive integer `<N>`: `Dispatch budget: workflow=scenario-smoke.yml target=<T> runs=<N>` for a registered smoke key, `Dispatch budget: workflow=scenario.yml scenario=<S> runs=<N>` for non-batch scenarios, `Dispatch budget: workflow=scenario.yml scenario=<S> run_kind=<smoke|batch> runs=<N>` for batches (`probe-batch`, `probe-batch-2`, `probe-batch-3`, `idle-observation`, `ledger-batch`), or `Dispatch budget: workflow=<file.yml> runs=<N>` for all other workflows. Use the exact key from `smokes` in `charts/parchwell/scenario-registry.json` for `<T>`, including its suffix.
```

## Invariants and safety

Retain main-only dispatch, read-only pre-environment jobs, attempt matching, confirmation, rehearsal, concurrency, cleanup and stop. The generic gate retains rehearsal=not_applicable and the existing registry-driven require-rehearsal step remains in smoke. No changes to other rehearsal mappings. No new permissions, credentials, packages or live execution. Follow AGENTS.md Governance and hard safety rules.

For an existing fixture rejected by a new check, change only the fixture to pass while preserving every assertion and boundary, or for intentionally invalid input keep it and change expectations to exactly the new result. Never drop a case, loosen an assertion or change a check. List each change and forcing check in PR implementation notes for cold and Codex review.

## Test map

Use synthetic gate fixtures in the listed gate test file. Unless varied use make_env for scenario-smoke.yml, issue 100 open, trusted plan at 10:00 UTC before owner approval at 10:05 UTC on 2026-12-30, current ID 200 attempt 1, empty history, A=c18-stop-smoke, B=c06-static-smoke. A:1 means the exact standard line in 2 with T=A and N=1. Gate refusals below require exit 1, exact reason and untouched output. Each named case rejects the mistake in parentheses.

- 1,4 smoke_cli (workflow-only pass). A:1 with A returns 0, standard=1 extra=0 used=0 attempt=1 rehearsal=not_applicable, target=scenario-smoke.yml:c18-stop-smoke and ordered LF lines authorized=true, authorized_attempt=1, budget_allowed=1, budget_used=1, issue_number=100, authorized_target=c18-stop-smoke. Omit target, supply empty, C18-stop-smoke, A plus trailing space, unknown-smoke even with its own line, add --scenario C03 or --run-kind smoke separately, omit smokes or set it to [] in a registry copy, or add --target A to valid scenario.yml H02 or cluster-smoke.yml calls => invalid_target. Repeat flag with A then B or end argv with bare --target => 2, no output.
- 2 smoke_lines (fallback or key collision). A:1 alone requesting B and legacy runs=1 alone requesting A => no_approved_budget. Legacy plus A:1 gives allowed 1 for A. Legacy plus cluster-smoke.yml runs=1 still passes that workflow with allowed 1 and no authorized_target. Repeat A:1 => duplicate_budget_entry. Empty target value, uppercase A key, extra scenario=C03 token, runs=0, swapped target and runs or target on cluster-smoke.yml => malformed_budget_line for either prefix in its proper comment type.
- 2 smoke_sources (pooling). Approved open parents 101 and 102 with A:1 and B:1 respectively give A standard=1, B standard=1 separately. Both A:1 => ambiguous_parent_budget for A. With no standard entry a trusted issue Decision carrying extra A:1, confirmation marker and owner +1 at last edit gives A standard=0 extra=1, B no_approved_budget. Remove reaction => A no_approved_budget.
- 3 smoke_history (shared counter or optimistic parsing). A:1 and B:1 together. Earlier main run 199 at 10:10 UTC with completed successful Authorize dispatch and title `Scenario smoke (c18-stop-smoke) issue #100` gives A budget_exhausted allowed=1 used=1 and B pass used=0 budget_used=1. Reverse keys and repeat. For A, changing issue to 101, omitting title, null, integer 7, empty, B title with trailing text or #0 each still exhaust. At 10:05 exactly exhaust, at 10:04:59 pass used=0. Completed authorize failure with all others skipped passes used=0. Current attempt 2 with only a successful first attempt exhausts. A:2 with one prior success passes budget_used=2.
- 4-6 scenario_smoke_binding in the tools test file (raw input reuse or a checker accepting a weakened gate). Run check_workflows on committed workflows then separately mutate a fresh copy for each: constant title, missing target input, absent target flag, literal B argument, extra flag, constant env key value B, missing or raw-input authorized_target output, raw or constant resolver target, missing comparison, case-insensitive comparison, dispatch step env override, inserted step, guard continue-on-error true, conditional budget skip, removed resolve dependency on authorize, smoke without resolve, stop without resolve success. Each must raise ValueError containing scenario-smoke.yml. Execute just the real resolve guard locally with main ref and true confirmation. Bound/requested A/A exits 0, A/B, A/uppercase A, empty/empty and absent bound/A exit 1. Existing test_smoke_targets_and_rejections must still resolve A to C03, B to C06, and reject empty with (2, empty output).
- 7 template_consistency (stale workflow-only example). Compare template lines to 7 and both operations forms to 2, require exact matches, no generic workflow-only grant and startup check PASS. Existing gate and workflow suites must remain green including batch, extra, retry, rehearsal and stop cases.

## Acceptance commands and evidence

From repo root on Linux at the implementation commit run each once and record exits and summaries. Require unittest OK with named cases executed and both scripts passing. Record the template comparison in the PR. CI must pass its full checks.

```sh
python3 -I -m unittest discover -s scripts/tests -p test_dispatch_budget_gate.py
python3 -m unittest discover -s infra/scripts/tests -p test_tools_offline.py -k dispatch_gate -k committed_scenario -k scenario_smoke
python3 -m unittest discover -s infra/scripts/phase/tests -p test_workflow.py -k ScenarioSmokeWorkflowTests
python3 -I scripts/azure-trigger-gate.py
python3 -I scripts/startup-bytes.py check --rev HEAD
python3 -m unittest discover -s infra/scripts/phase/tests -p test_registry.py -k smoke
```

## Deployment assumptions and plan-check answers

(a) Fixed cases and suites. For runtime-sized fixture repairs cap at 10 cases and for new failure investigations at 5 distinct failures, each exhaustion action is push -wip and hand off to the next session. Existing review budgets remain binding.
(b) No parent or broader outcome. The exact comparison prevents substitution even between two approved keys. Inert legacy parsing preserves other workflows.
(c) No new deployment assumptions or external behavior under test. Offline synthetic REST records exercise the existing title convention and conservative fallback. No live connection, load or Azure behavior claim.
(d) At the base below, dotnet-verification.yml lines 282-285, 313-317, 348-349, 364-365 and 427-459 route scope, triggers, unit, startup and lifecycle checks. plan-scope-gate.py 217-259 and 1118-1121 admit no gated class here. azure-trigger-gate.py 22 and 304-330 exclude no manual-only workflow. startup-bytes.py 336-355 requires equality, met by 7. check-offline.sh 222-242, 272-284 and 311-315 retains trigger validation and lint with unchanged trigger and valid env references, covered by 6 and CI. Workflow tests 1280-1352 keep their guards and pins. Registry validation and phase.py 2131-2160 accept the unchanged target string and confirmation, exercised by registry tests 520-608. No change to build inputs, verifier, mutation, Terraform or publication.
(e) CLI and budget strings are judged against fixed workflow branches, grammar and independent registry keys. Requested key selects only matching trusted grants under existing approval, timestamp, parent and reaction checks. History supplies observed titles, jobs and attempts against the CLI key, fixed grammar and approved window, never the allowance. Resolver compares the independent original input with gate output before registry lookup. Offline checker selects by repository filename and compares parsed YAML to fixed contracts, never deriving expectations from that YAML.
(f) None. Template retains all rules in place.

## Sources

The quoted issue and the base locations below. The design boundary is the blueprint's Scenario runner and ADR-023 pre-environment gate. The operations reference owns budget syntax.

## Open questions for Hari

None.

## Stop rule

Stop and hand off under AGENTS.md GOVERNANCE "Handoffs" if a contract, requirement or scope must change. Before implementation verify tool assignment under AGENTS.md "Implementer and reviewer".

## Reading list

```reading-list
base 072de1c96fc889142593c232ec024cfe1ddbf347
change .github/workflows/scenario-smoke.yml
section .github/workflows/scenario-smoke.yml lines 1-106
section .github/workflows/scenario-smoke.yml lines 140-147
section .github/workflows/scenario-smoke.yml lines 301-306
change scripts/dispatch-budget-gate.py
section scripts/dispatch-budget-gate.py lines 147-159
section scripts/dispatch-budget-gate.py lines 233-254
section scripts/dispatch-budget-gate.py lines 295-362
section scripts/dispatch-budget-gate.py lines 621-650
section scripts/dispatch-budget-gate.py lines 674-706
section scripts/dispatch-budget-gate.py lines 753-860
section scripts/dispatch-budget-gate.py lines 866-928
change scripts/tests/test_dispatch_budget_gate.py
section scripts/tests/test_dispatch_budget_gate.py lines 31-46
section scripts/tests/test_dispatch_budget_gate.py lines 95-157
section scripts/tests/test_dispatch_budget_gate.py lines 474-492
section scripts/tests/test_dispatch_budget_gate.py lines 823-840
change infra/scripts/lifecycle/check-offline.sh
section infra/scripts/lifecycle/check-offline.sh lines 40-55
section infra/scripts/lifecycle/check-offline.sh lines 76-196
section infra/scripts/lifecycle/check-offline.sh lines 222-242
section infra/scripts/lifecycle/check-offline.sh lines 272-284
section infra/scripts/lifecycle/check-offline.sh lines 311-315
change infra/scripts/tests/test_tools_offline.py
section infra/scripts/tests/test_tools_offline.py lines 19-42
section infra/scripts/tests/test_tools_offline.py lines 54-68
section infra/scripts/tests/test_tools_offline.py lines 238-260
change docs/operations/dispatch-budget-gate.md
section docs/operations/dispatch-budget-gate.md lines 7-91
change docs/agents/factory-planning.md
section docs/agents/factory-planning.md lines 31-36
section infra/scripts/phase/phase.py lines 2131-2160
section infra/scripts/phase/registry.py lines 53-53
section infra/scripts/phase/registry.py lines 297-317
section infra/scripts/phase/registry.py lines 364-384
section charts/parchwell/scenario-registry.json lines 732-779
section infra/scripts/phase/tests/test_workflow.py lines 1280-1352
section infra/scripts/phase/tests/test_registry.py lines 520-551
section infra/scripts/phase/tests/test_registry.py lines 597-608
section infra/scripts/phase/tests/test_registry.py lines 658-696
section docs/blueprint.md lines 175-177
section docs/adr/ADR-023.md line 16
section .github/workflows/dotnet-verification.yml lines 282-285
section .github/workflows/dotnet-verification.yml lines 313-317
section .github/workflows/dotnet-verification.yml lines 348-349
section .github/workflows/dotnet-verification.yml lines 364-365
section .github/workflows/dotnet-verification.yml lines 427-430
section .github/workflows/dotnet-verification.yml lines 448-459
section scripts/azure-trigger-gate.py lines 22-22
section scripts/azure-trigger-gate.py lines 304-330
section scripts/plan-scope-gate.py lines 138-142
section scripts/plan-scope-gate.py lines 217-259
section scripts/plan-scope-gate.py lines 1118-1121
section scripts/startup-bytes.py lines 336-355
section docs/engineering/startup-budgets.md lines 1-5
section docs/agents/factory-merge-autonomy.md lines 64-72
section AGENTS.md lines 67-69
section AGENTS.md lines 77-80
```
