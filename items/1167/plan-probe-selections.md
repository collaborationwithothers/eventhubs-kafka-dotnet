# Probe selections from a clean start

Run every admitted probe selection offline before merge. Let the phase scripts create their own working files so a missing directory fails the test even when a different selection would have created it.

## Goal and authority

[Issue 1167](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1167), body only, in creation order. No split or later decisions. One PR, probe-selections. Base main 572748e5324753118326f11b900e66b76b166700.

> ## Outcome
>
> A step that depends on a file or folder made by another item, or by a test fixture, fails before an Azure run and not during one.
>
> ## Acceptance criteria
>
> - A test fixture of the phase scripts creates only what the runner has before the first step. What the code must create itself, the fixture does not create.
> - Each item selection that `scenario.yml` admits for the probe batches runs offline from start to end with stubbed commands, starting from an empty private folder.
> - The new check fails on `infra/scripts/phase/probe_v2.py` at `9dc28e553be36c8f218b8742608e7abb8c744851`.
>
> This is a governance and test proposal for Hari. It starts no work. The defect itself is fixed under #1104.

## Scope

Add only `infra/scripts/phase/tests/test_probe_selections.py`. The fixture and the cases using it are one check in existing lifecycle discovery. The guardrail is executable. Keep all other paths unchanged, including existing tests, governance text, production, workflow and mirror, scenarios, expected outcomes and results. No new inventory or dispatch. Estimate on 2026-12-31: 650 added lines in one file, based on adapting the command fixtures for the distinct batch paths (test_batch_live.py:31-157 and test_probe_v2.py:40-99,1863-1927) plus selection generation and assertions. Size is advisory.

Dispatch budget: none

## External contracts

No production contract changes. Exercise the item-dependent phase path from dispatch resolution through seed and batch return, including the selected outputs. The job's infrastructure, publishing, archive, upload and teardown are outside the item loop (.github/workflows/scenario.yml:843-867,884-997,998-1056). Supply their prerequisite inputs only at the corresponding producer boundary. No inference about real service or client behavior.

### Input matrix

Use exact tuples (batch, kind, items, capture, refresh, native). Flags in workflow order are false unless stated. Subsets means every nonempty subsequence in the order printed, comma joined without spaces. Include the explicit full string separately from `all`. These are independent test inputs, never filtered through the system under test.

- `probe-batch`, each of smoke and batch: all and subsets of B01,B03,B05,C08,C12,F04.
- `probe-batch-2`, batch: all and subsets of B08,E01,F06. Smoke: all, plus authentication-controls selecting F06 with (true,false,false), (true,true,false), (true,false,true).
- `probe-batch-3`, both kinds: A05, A06, A05,A06. Smoke also: D01, D03, D01,D03. Each comma-joined pair here is one selector.

Computed by enumerating combinations and running resolution, validation and preparation at base on 2026-12-31: (smoke,batch) counts (64,64), (4,8), (6,3), total 149. Inputs follow scenario.yml:10-42,1182-1205, charts/parchwell/scenario-registry.json:681-710 and phase.py:141-183,451-462,2027-2040,2080-2121.

### Expected work

Filter these fixed sequences by selected items, preserving the order below. Ranges are inclusive and ascending. Compare the full ordered (item, configuration, mode or stage) list, including multiplicity, against both recorded modes and actual Job submissions. No other Jobs.

- First batch (phase.py:52-64,1598-1687): prepend F04 C2 single-action-seed iff F04 selected. Then single-action, single-action-judge per B01 C0-C1, B03 C1-C4, B05 C1, C08 C0-C1, C12 C1-C2, F04 C0-C4.
- Later batches (probe_v2.py:18-26,49-51,329-347,1188-1296): B08 C0-C1 action/read/judge. E01 C0-C1 seed/seedread/action/read/judge. F06 C0-C5 action/read/judge, C6-C8 seed/action/judge, C9-C11 action/judge. Authentication controls take just C6 and C9, appending nativejwt/nativeimds/nativeimdsnode immediately after the C6 judge only for native=true.
- A05 C0-C2 and A06 C0-C1 action/read/judge. D01 C0-C2 action only. D03 has no Job. Run D01 before D03 when paired (namespace_batch.py:292-352,398-455,459-488).

## Requirements and test map

Each named test below is a test-map label. Enforce all numbered checks. Use synthetic data throughout.

1. WHEN constructing the cases THEN require exact set equality with the matrix, no duplicates and the counts above. **Selection coverage** compares the executed tuples with an independent expansion of the table and checks registry item order and explicit batch 3 selectors against it. For every admitted tuple require resolve-dispatch --github-output with a fresh output file to return 0 and emit run_batch=true, validate-batch to return 0 and prepare-batch to return 0. Reject a missing singleton even if replaced by a duplicate full run. Boundary controls: first batch smoke B03,B01 and B01,B01, second smoke authentication-controls with all flags true, third batch kind batch D01,D03 and smoke all must each return 2 at resolution and launch nothing (phase.py:91-94,141-183,2243-2280).
2. WHEN starting each admitted case THEN use an isolated runner temp root, fresh environment and empty output channels. **Clean preparation** observes the private directory empty at allocation, consumes the real exported paths and checks distinct empty candidate and fresh artifact roots before any item runs (allow preparation's phase-status.json). Assert exact ordered phase items, kind and scenario. At preparation exit probe-v2 exists only for second-batch smoke, mode 0700 there, with no optional scope input supplied. No fixture creates it. Reject copying a prepared tree between runs or precreating probe-v2 even on a paired run. Use actual prepare-batch for the initial files (phase.py:495-612). Supply synthetic runner settings as in test_phase.py:207-223. Only then supply synthetic image metadata and cluster and ephemeral outputs as the workflow would, with namespace data roles true iff E01 or F06 selected. No stage output, candidate, seed, scope snapshot or audit is preloaded.
3. WHEN seed and batch execute THEN run real single-action-seed and run-single-action-batch in order with saved state and fresh Phase instances. **Complete selections** requires exits (0,0), expected work above, every mode (outcome,apply,wait,collect) = (complete,0,0,0), safety_stop=false and no missing output parent. Check the following terminal results too. This rejects returning success after skipping a seed, collection, last judge or Job-free item.
   - First smoke: smoke_valid=true on every mode and exactly one image_smoke gap per selected configuration. First batch kind batch: accepted=true with candidate and judge receipt per selected configuration, no gap. For F04 require seed_gap=false in either kind. Use valid smoke markers or the synthetic transport example in test_batch_live.py:31-78, with matching identities (phase.py:924-990,1442-1483,1623-1636,1689-1695,1770-1820).
   - For each later judge require exactly one accepted candidate with smoke_valid=true for smoke or evidence_valid=true for batch. Require capture_complete=true on every non-judge. Use synthetic complete_valid deterministic candidates without security findings, matching receipts and digests, smoke_only with null assessment or full_experiment with final assessment verdict confirmed and hypotheses holds for each required label. Bind F06 batch diagnostics to the complete synthetic access projection. Exercise real policy setup/removal and address resolution through stubbed external responses for the network cases. Require evidence_passed=true in probe-v2-smoke.json or probe-v2-batch.json according to kind, except authentication controls require authentication-metadata-collection.json transport_passed=true instead. Exclude namespace selections from these judge and summary expectations (probe_v2.py:616-700,811-890,1033-1186,1208-1296).
   - Namespace smoke: use the synthetic unchanged listing, local error -165 and refusal above 200 from test_probe_v2.py:1863-1927. Require exactly the selected d01-outcome.json and/or d03-outcome.json in both artifacts and candidates, matching copies, complete=true and reasons=[], D01 security_finding=false, D03 cycle status complete with refused attempt and matched clean listing. Require D01 wait and pod files for every action. Reject success on an empty D03 loop (namespace_batch.py:378-488).
4. WHEN a command must write to a missing parent THEN the stub must record the relative target and fail the command without creating the parent. **Missing parent** sends a synthetic output to absent/probe.json under a fresh root and requires status 1, that exact missing path and absent still missing. Repeat with the parent present and require 0 and exact bytes b"{}" (the same input in both cases). This rejects a permissive stub. **Historical comparison** uses the same complete-selection test for smoke D01 alone and D01,D03. Require both to fail with first missing target probe-v2/<run>-d01-c0-action-wait.json on the historical file, and both to pass with no missing target on the PR. Do not abort before the write by asserting the directory at apply. See phase.py:416-427, lifecycle/command.py:61-68 and probe_v2.py:703-740,811-879.

## Invariants and safety

Stub only external command and service effects, time, sleep and host identity. Keep the phase file operations, routing, clock checks, stage loops, transfers, collection and judgement real. Intercept direct process calls too (namespace_batch.py:196-220). Simulate command-owned files when that command runs. Read required input files before acknowledging the command. Never repair missing inputs or parents. Use matching synthetic pod identities, captures and receipts, stable boot identity and nonexpiring simulated deadlines. Never contact the network, use credentials, start real workloads or invoke infrastructure. Fail unexpected calls. Preserve a sticky error per case even if production catches an exception, retries or later writes succeed. Missing, unreadable, late, duplicate or conflicting required evidence, partial execution or any unexpected exit fails the case. Report tuple, step and first offending relative path or mismatched value without payloads. Isolate cases even after failure.

Existing fixtures rejected by a new check follow the plan-pr skill's Plan rules 2. Preserve every assertion, case and boundary while correcting setup, or for intentionally invalid input retain it and expect exactly the specified rejection. List each change and forcing check in PR implementation notes for cold and Codex review. No existing file edit is authorized here. A needed edit outside scope triggers the stop rule.

## Acceptance and evidence

From the PR root on Linux with the repository's Python test prerequisites, run:

```sh
python3 -B -m unittest discover -s infra/scripts/phase/tests -p test_probe_selections.py -v
```

Require exit 0, all named checks discovered, all 149 distinct positive tuples completed, all boundary cases checked and no skips. Include the tuple counts by batch and kind in the test output. For the comparison use clean exports of the committed PR, from its root:

```sh
set -eo pipefail
scratch=$(mktemp -d)
git archive HEAD infra/scripts charts/parchwell scenarios docs/operations | tar -x -C "$scratch"
old=9dc28e553be36c8f218b8742608e7abb8c744851
git show "$old:infra/scripts/phase/probe_v2.py" > "$scratch/old.py"
cd "$scratch"
check_namespace() {
  python3 -B -m unittest discover -s infra/scripts/phase/tests -p test_probe_selections.py -k d01 -v
}
check_namespace
cp old.py infra/scripts/phase/probe_v2.py
if check_namespace; then exit 1; else test "$?" = 1; fi
```

Make the lowercase d01 filter select just the two positive D01 paths above. Record both passing names and both expected assertion failures with their first missing paths. A filter matching nothing, import failure, unrelated failure or error is not evidence. Record PR SHA, old blob source, commands and results in implementation notes. Run the comparison in a separate Bash process. The comparison is premerge evidence only. CI must not need history. Require the final hosted checks below, including full lifecycle discovery within its existing timeout.

## Deployment assumptions and plan-check answers

None. The outcome is offline detection. Synthetic responses test filesystem and orchestration behavior only. No live step or published claim depends on this PR for authorization.

- (a) Fixed matrix and controls, no sampling. For runtime failures allow up to 5 distinct root causes and 2 focused reruns per cause (planning bounds). On either exhaustion with unresolved work, push -wip and hand off to the next session. Existing review budgets remain separate.
- (b) No broader outcome. Exact stage order and a historical failure signature show that every selection finished and the intended defect was caught. The new fixture starts at the runner boundary. Isolated tests of downstream consumers may still supply their producer inputs.
- (c) Only the negative comparison needs another revision. At the issue SHA, probe_v2.py:811-817 lacks the directory creation at base lines 814-815. In a scratch export on 2026-12-31 the existing paired test at test_probe_v2.py:1863-1927 passed at base and failed first on probe-synthetic-d01-c0-action-wait.json with that file substituted. This does not certify the planned tests.
- (d) Required checks at base (docs/agents/factory-implementation.md:36): .github/workflows/dotnet-verification.yml:15-39,247-300,389-404,448-451,477-494. The Python path takes normal verification (scripts/docs-skip-gate.py:136-165). Lifecycle verification discovers test_phase_bridge.py which discovers phase test_*.py (infra/scripts/tests/test_phase_bridge.py:1-9), including the new file. The 600 s wrapper is unchanged. The .NET matrix and image inputs stay unchanged. This addition is outside build files, verifier tests, mutation inputs and root tests (scripts/build-file-gate.py:142-154, scripts/check-verifier-tests.py:148-151, scripts/mutation-gate-inputs.py:1-19, scripts/check-tests.py:68-73). No admitted path triggers provenance checks (scripts/plan-scope-gate.py:217-258,1118-1121). Codex review gate reports on PR and enforces on merge group, requiring passing review evidence (scripts/codex-review-gate.py:674-714). No workflow dispatch is needed.
- (e) No production validator. Test expectations come from the literal tables and fixed synthetic responses above, independent of observed files, commands, return codes and registry. Use actual run-specific roots only to locate outputs.
- (f) None.

## Sources

All repository citations above and below use the named base unless explicitly historical. The issue supplies the historical SHA. The blueprint inventory (docs/blueprint.md:674-676) stays unchanged.

## Reading list

```reading-list
base 572748e5324753118326f11b900e66b76b166700
change infra/scripts/phase/tests/test_probe_selections.py
section docs/blueprint.md lines 674-676
section .github/workflows/scenario.yml lines 10-42
section .github/workflows/scenario.yml lines 843-867
section .github/workflows/scenario.yml lines 884-997
section .github/workflows/scenario.yml lines 998-1056
section .github/workflows/scenario.yml lines 1182-1205
section charts/parchwell/scenario-registry.json lines 681-710
section infra/scripts/phase/phase.py lines 52-64
section infra/scripts/phase/phase.py lines 91-94
section infra/scripts/phase/phase.py lines 141-183
section infra/scripts/phase/phase.py lines 416-427
section infra/scripts/phase/phase.py lines 451-462
section infra/scripts/phase/phase.py lines 495-612
section infra/scripts/phase/phase.py lines 924-990
section infra/scripts/phase/phase.py lines 1442-1483
section infra/scripts/phase/phase.py lines 1598-1695
section infra/scripts/phase/phase.py lines 1770-1820
section infra/scripts/phase/phase.py lines 2027-2040
section infra/scripts/phase/phase.py lines 2080-2121
section infra/scripts/phase/phase.py lines 2243-2280
section infra/scripts/phase/probe_v2.py lines 18-26
section infra/scripts/phase/probe_v2.py lines 49-51
section infra/scripts/phase/probe_v2.py lines 329-347
section infra/scripts/phase/probe_v2.py lines 395-434
section infra/scripts/phase/probe_v2.py lines 467-521
section infra/scripts/phase/probe_v2.py lines 616-700
section infra/scripts/phase/probe_v2.py lines 703-740
section infra/scripts/phase/probe_v2.py lines 790-890
section infra/scripts/phase/probe_v2.py lines 1033-1186
section infra/scripts/phase/probe_v2.py lines 1188-1296
section infra/scripts/phase/namespace_batch.py lines 196-220
section infra/scripts/phase/namespace_batch.py lines 237-261
section infra/scripts/phase/namespace_batch.py lines 292-352
section infra/scripts/phase/namespace_batch.py lines 378-488
section infra/scripts/lifecycle/command.py lines 61-68
section infra/scripts/phase/tests/test_phase.py lines 207-223
section infra/scripts/phase/tests/test_batch_live.py lines 31-157
section infra/scripts/phase/tests/test_probe_v2.py lines 40-99
section infra/scripts/phase/tests/test_probe_v2.py lines 1863-1927
section docs/agents/factory-implementation.md lines 36-36
section .github/workflows/dotnet-verification.yml lines 15-39
section .github/workflows/dotnet-verification.yml lines 247-300
section .github/workflows/dotnet-verification.yml lines 389-404
section .github/workflows/dotnet-verification.yml lines 448-451
section .github/workflows/dotnet-verification.yml lines 477-494
section scripts/docs-skip-gate.py lines 136-165
section infra/scripts/tests/test_phase_bridge.py lines 1-9
section scripts/build-file-gate.py lines 142-154
section scripts/check-verifier-tests.py lines 148-151
section scripts/mutation-gate-inputs.py lines 1-19
section scripts/check-tests.py lines 68-73
section scripts/plan-scope-gate.py lines 217-258
section scripts/plan-scope-gate.py lines 1118-1121
section scripts/codex-review-gate.py lines 674-714
section .agents/skills/plan-pr/SKILL.md lines 35-44
section AGENTS.md lines 67-69
```

## Open questions for Hari

None.

## Stop rule

If a contract, requirement or scope must change, stop and hand off under AGENTS.md GOVERNANCE "Handoffs". Report any newly exposed production defect with its failing tuple and evidence. Do not mask it in the stub.
