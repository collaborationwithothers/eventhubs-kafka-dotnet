# mutation-renewal-resilience contract-grade plan

This plan makes the verifier mutation checker tests survive valid qualification renewals without loosening any check, and adds a CLI subcommand so planning and plan-checking sessions can query the exact citations an active additive bridge requires for a given commit. It covers all three items of issue 751 in one pull request. It does not change the qualification file or any mutation input, because `c5_runtime.py` and `test_c5_runtime.py` are not in `input_maps` on `main`.

- **Issue**: [#751](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/751)
- **PR short name**: `mutation-renewal-resilience`
- **Revision**: Revision 1
- **Base commit on `main`**: `11f467c0849df9098914641a7a92c42d13cb4111`

## Goal and authority

### Authorities in creation order

1. Issue #751 body (`haripraghash-bot`, `author_association: MEMBER`, `updated_at: 2026-12-05T17:30:04Z`), labelled `ready-for-agent` by `haripraghash`.
2. Issue #751 comment [7442214938](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/751#issuecomment-7442214938) (`haripraghash`, `2026-12-05T17:29:59Z`): `"Antigravity implements this issue."`

No `## Decision`, `## Approval`, or `## Control action` comments exist on issue #751 (`scripts/decision-log.py --issue 751`).

### Verified facts from `main` (`11f467c0849df9098914641a7a92c42d13cb4111`)

1. **Git history of the brittle test**: `git log -s --oneline -L 5295,5360:tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py` shows two commits on `main`: `d002165e` (added `ConsumerTargetBridgeTests.test_consumer_bridge_carries_the_sizing_renewal_basis_and_authority`) and `c105a492` (C04 adjusted citation stripping and shifted the index slice back by one to `[*original[:-3], original[-2]]`). Pull request #748 then appended another renewal line and broke two subtests of the same method.
2. **Audit of all 11 `test_c5_*.py` files**: An AST scan of every `ast.Slice` and negative `ast.Subscript` across all 11 files in `tests/Parchwell.Verifier.Tests/Mutation/test_c5_*.py` confirmed that the only index slices over a renewal `basis` or ledger list are in `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py` at lines 5324 (`original[1:]`), 5327 (`[*original[:-3], original[-2]]`), and 5355 (`earlier[-1:]`). No other `test_c5_*.py` file slices a basis or ledger list.
3. **Qualification renewal applicability**: The issue body states: "The checker and its tests are shared mutation inputs, so the pull request renews the qualification itself." Reading `input_maps` (`tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py:568-613`) and `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` on `main` proves that neither `c5_runtime.py`, `test_c5_runtime.py`, nor `docs/operations/verifier-mutation.md` is in `shared_inputs`, `targets`, or `NON_RENEWABLE` (`c5_runtime.py:373-376, 568-613`). The only `.py` files in `shared_inputs` are `c5_campaign.py`, `c5_projection.py`, and `c5_workflow.py`. Therefore, `c5_runtime.py renew` on a head that changes only the three files in scope returns `{"renewed": [], "status": "unchanged"}` (`c5_runtime.py:3780-3783`), and `c5-runtime-qualification.json` must not change. Full-head `c5_runtime.py check` still validates `consumer_launcher(blob(head, RUNTIME))` against `CONSUMER_S2`, `CONSUMER_S3`, `CONSUMER_S4`, `C06_S`, and `C04_S` (`c5_runtime.py:2540, 2604, 2685`), which this plan preserves (R7).

## Scope

### Files allowed to change

- `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py`
- `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py`
- `docs/operations/verifier-mutation.md`

### Paths that must not change

- `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`
- `tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py`
- `tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py`
- `tests/Parchwell.Verifier.Tests/Mutation/c5_projection.py`
- `tests/Parchwell.Verifier.Tests/Mutation/c5_equivalence.py`
- `tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json`
- `tests/Parchwell.Verifier.Tests/Mutation/c5-fast-suite-excluded.json`
- All other `tests/Parchwell.Verifier.Tests/Mutation/test_c5_*.py` files (audit confirmed zero basis/ledger index slices)
- `src/**`, `.github/**`, `scripts/**`, `infra/**`, `results/**`, `scenarios/**`, `AGENTS.md`, `CLAUDE.md`, `docs/agents/**`, `docs/blueprint.md`

### Size estimate

Estimate (dated 2026-12-05, based on reading `c5_runtime.py:2472-2515, 2820-2845, 3295-3346, 4280-4351`, `test_c5_runtime.py:5295-5360`, and `docs/operations/verifier-mutation.md:14-20, 91`): 3 files changed, approximately +145 / -15 lines (about 160 changed lines total).

## External contracts

### 1. CLI subcommand: `c5_runtime.py renewal-citations`

Invocation:

```bash
python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py renewal-citations --head HEAD_REF
```

- `--head` is required and accepts any Git commit ref resolvable by `git rev-parse --verify <head>^{commit}` (matching `check` at `c5_runtime.py:3622` and `renew` at `c5_runtime.py:3697`).
- Does not create a `git worktree`, does not call `prior_qualification()`, and does not modify any file.
- **Success (exit code `0`)**: writes one JSON object to stdout formatted with `json.dumps(result, sort_keys=True)` (matching `check` at `c5_runtime.py:4326` and `renew` at `c5_runtime.py:4330`), with these exact top-level keys:
  - `"active_bridge"`: `null` when `active_additive_bridge(head)` returns `None`; otherwise `{"keys": list(keys), "prior": prior}` where `prior, keys = entry`.
  - `"bridge_target_and_config_citations"`: `[]` when no bridge is active; otherwise `list(ADDITIVE_BASIS_CITATIONS.get(keys, ()))`.
  - `"c04"`: `bool`, equal to `entry == CONSUMER_BRIDGE and c04_runner_head(head)`.
  - `"c06"`: `bool`, equal to `entry == CONSUMER_BRIDGE and c06_descends(head)`.
  - `"head"`: string, the resolved 40-character lowercase hex commit SHA.
  - `"renewable_shared_input_citation_sets"`: list of lists of strings. Each inner list is one complete accepted citation set for a renewable shared input under `additive_assessment_errors` (`c5_runtime.py:3328-3342`); satisfying all substrings in any one set satisfies the bridge citation requirement:
    - No active bridge (or empty `bridge_citations`): `[]`.
    - `CONSUMER_BRIDGE` active, `c06=False`: `[["items/598/plan-consumer-c5-targets.md", "issues/598#issuecomment-7185528103"]]`.
    - `CONSUMER_BRIDGE` active, `c06=True`: `[["items/598/plan-consumer-c5-targets.md", "issues/598#issuecomment-7185528103"], ["items/650/plan-c06-run.md", "issues/650#issuecomment-7305212763"]]`.
  - `"runner_citations"`: list of deduplicated strings in order for `tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py` under `additive_assessment_errors` (`c5_runtime.py:3308-3318`):
    - `entry != CONSUMER_BRIDGE` (including `None`): `[]`.
    - `CONSUMER_BRIDGE`, `c06=False`, `c04=False`: `["items/598/plan-consumer-c5-targets.md", "issues/598#issuecomment-7263711022"]`.
    - `CONSUMER_BRIDGE`, `c06=True`, `c04=False`: `["items/598/plan-consumer-c5-targets.md", "issues/598#issuecomment-7263711022", "items/650/plan-c06-run.md", "issues/650#issuecomment-7336058091"]`.
    - `CONSUMER_BRIDGE`, `c04=True`: `["items/598/plan-consumer-c5-targets.md", "issues/598#issuecomment-7263711022", "items/650/plan-c06-run.md", "issues/650#issuecomment-7336058091", "items/651/plan-c04-run.md", "issues/651#issuecomment-7425773824"]`.
- **Failure (exit code `1`)**: when `--head` cannot be resolved as a commit or another Git/parse error occurs (`ValueError`, `OSError`, `subprocess.SubprocessError`), writes the error message to stderr, writes nothing to stdout, and exits `1`.

### 2. Single source of truth for bridge citation sets

`c5_runtime.py` defines shared pure helper functions used by both `additive_assessment_errors` and `renewal_citations` so the CLI output cannot drift from what `check` enforces:
- `renewable_basis_citation_sets(bridge_citations, c06)` returning the tuple of accepted citation tuples.
- `consumer_runner_citations(c06, c04)` returning the deduplicated tuple of required runner citations (fixing the duplicate `C06_RUNNER_CITATIONS` concatenation on `c5_runtime.py:3315` when both `bridge.c06` and `bridge.c04` are true, while keeping the set of checked substrings identical).

### 3. `consumer_launcher` AST invariance

Adding the `renewal-citations` subcommand to `main()` in `c5_runtime.py` must leave `consumer_launcher(blob(head, RUNTIME))` byte-for-byte / tuple-equal to `consumer_launcher(blob(ref, RUNTIME))` for `ref` in `(CONSUMER_S2, CONSUMER_S3, CONSUMER_S4, C06_S, C04_S)` (`c5_runtime.py:2472-2515, 2540, 2604, 2685`). Per `c5_runtime.py:2483-2500`, the new subparser assignment must be `<var> = commands.add_parser('renewal-citations')` followed by `<var>.add_argument('--head', required=True)`, and its `if args.command == 'renewal-citations':` dispatch block must be placed after `if args.command == 'local-shard':` (so `consumer_launcher` breaks out of the `main.body` loop before reaching it).

### 4. Documentation update (`docs/operations/verifier-mutation.md`)

- Add `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py renewal-citations --head HEAD_SHA` to the command block at `docs/operations/verifier-mutation.md:14-20`.
- In the version 2 `renew` paragraph (`docs/operations/verifier-mutation.md:91`), add two plain ASCII sentences stating that `renewal-citations --head HEAD_SHA` prints the JSON citation sets the active additive bridge requires for a renewal basis at that commit, without creating a worktree or changing any file.

## Requirements

- **R1 (Content-based stripping checks)**: WHEN `ConsumerTargetBridgeTests.test_consumer_bridge_carries_the_sizing_renewal_basis_and_authority` tests removal of carried-forward basis lines for `src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs` and `src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs`, THEN it selects lines to remove by content against `carried = runtime.consumer_preparation_renewals()[binding][path]['basis']` (never by negative index slices over `original` or `earlier`):
  1. Dropping the first carried-forward line (`[line for line in original if line != carried[0]]`) returns `{'unaccounted_inputs'}`.
  2. Dropping the last carried-forward line (`[line for line in original if line != carried[-1]]`) returns `{'unaccounted_inputs'}`.
  3. Dropping all carried-forward lines (`[line for line in original if line not in carried]`) returns `{'unaccounted_inputs'}`.
  4. In the subsequent-change / removal loop (`test_c5_runtime.py:5344-5359`), replacing `earlier[-1:]` with `[line for line in earlier if line not in carried]` (keeping only appended lines without the carried-forward prefix) returns `{'unaccounted_inputs'}`.
  5. Every existing citation-stripping case (`test_c5_runtime.py:5313-5323`) remains unchanged and returns `{'unaccounted_inputs'}`.

- **R2 (Reordering and duplication rejection)**: WHEN `ConsumerTargetBridgeTests.test_consumer_bridge_carries_the_sizing_renewal_basis_and_authority` mutates `basis` by reordering or duplicating carried-forward lines, THEN `provenance_errors` returns `{'unaccounted_inputs'}` for every case:
  1. Reordering carried-forward lines (swapping `carried[0]` and `carried[1]`: `[carried[1], carried[0], *carried[2:], *appended]`).
  2. Moving appended renewal lines ahead of the carried-forward prefix (`[*appended, *carried]`).
  3. Duplicating the first carried-forward line at the start (`[carried[0], *original]`).
  4. Replacing the last carried-forward line with a duplicate of the first (`[carried[0], *carried[1:-1], carried[0], *appended]`).
  5. Appending a duplicate of a carried-forward line without any bridge citation (`[*carried, carried[0]]`).

- **R3 (Appended correct renewal line survival)**: WHEN a synthetic correct renewal line is appended to `original` (`extended = [*original, 'Synthetic subsequent renewal line for future PR.']`), THEN:
  1. `provenance_errors` accepts `extended` (returns `set()`).
  2. Running every stripping (R1.1-R1.3, citation stripping), reordering (R2.1-R2.2), and duplication (R2.3-R2.5) check against `extended` still returns `{'unaccounted_inputs'}` for every broken case.

- **R4 (`renewal-citations` happy paths)**: WHEN `c5_runtime.py renewal-citations --head <REF>` is invoked with a valid commit ref, THEN it exits `0`, does not call `prior_qualification`, does not modify any file, and prints deterministic sorted-key JSON matching External Contract 1 for:
  1. `main` / `C04_S` (`active_bridge` = `CONSUMER_BRIDGE`, `c06=True`, `c04=True`, both citation sets, all 6 deduplicated `runner_citations`).
  2. `C06_S` (`active_bridge` = `CONSUMER_BRIDGE`, `c06=True`, `c04=False`, both citation sets, 4 `runner_citations`).
  3. `CONSUMER_S4` (`active_bridge` = `CONSUMER_BRIDGE`, `c06=False`, `c04=False`, 1 citation set, 2 `runner_citations`).
  4. `CONSUMER_BRIDGE[0]` (`active_bridge=None`, `c06=False`, `c04=False`, empty lists).

- **R5 (`renewal-citations` failure paths)**: WHEN `c5_runtime.py renewal-citations --head <INVALID_REF>` is invoked with an unresolvable ref (such as `0000000000000000000000000000000000000000` or `not-a-valid-ref`), THEN it prints a nonempty error message to stderr, prints nothing to stdout, and exits `1`.

- **R6 (Single source of truth)**: WHEN `additive_assessment_errors` evaluates renewable shared-input citations and runner citations (`c5_runtime.py:3308-3342`), THEN it calls the same helpers as `renewal_citations()`, produces no duplicate entries in `runner_citations` when `c06` and `c04` are both true, and preserves all existing acceptance and rejection behaviour of `additive_assessment_errors`.

- **R7 (`consumer_launcher` invariance)**: WHEN `c5_runtime.py` is modified on the PR branch, THEN `consumer_launcher(Path(runtime.RUNTIME).read_bytes())` equals `consumer_launcher(runtime.blob(runtime.C04_S, runtime.RUNTIME))`, and `c5_runtime.py check --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` exits `0` with `"status": "qualified"`.

- **R8 (Operator documentation)**: WHEN `docs/operations/verifier-mutation.md` is updated with `renewal-citations --head HEAD_SHA`, THEN it uses ASCII punctuation only and passes `npm run check:docs` with zero new warnings.

## Invariants and safety rules

- No existing assertion in `tests/Parchwell.Verifier.Tests/Mutation/test_c5_*.py` is loosened, deleted, or skipped (`AGENTS.md` "Code Review Rules", P1).
- **Standing fixture rule** (`plan-pr` Plan rule 2): This plan does not add or tighten a production validation check in `c5_runtime.py`, so no existing test fixture is expected to fail. If any existing test fixture were rejected by a changed check, the implementer must do exactly one of: (a) update the fixture so it passes while keeping every assertion and boundary, or (b) where invalid input is the test's purpose, keep the input and update expected values to match the plan's checks; never remove a case, loosen an assertion, or weaken a check, and list every fixture change in the PR implementation notes.
- No secrets, no Azure credentials, no `terraform apply`/`destroy`, no workflow changes, and no workflow dispatches.
- `tests/Parchwell.Verifier.Tests/Mutation/` is a Hari-only protected path (`docs/agents/factory-implementation.md` "Ruleset", pattern `Parchwell.Verifier*/`; class A2 in "Merge autonomy"). The pull request waits for Hari's approval and merge under `AGENTS.md` GOVERNANCE "Merge rule" and `docs/agents/antigravity.md` "Merging".

## Test map

All unit tests live in `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py`.

| Req | Test method | Inputs and boundaries | Literal expected values |
|---|---|---|---|
| R1 | `ConsumerTargetBridgeTests.test_consumer_bridge_carries_the_sizing_renewal_basis_and_authority` | For each of `ScenarioContracts.cs` and `ConsumerProcessingDefinitionReader.cs`, compute `carried = runtime.consumer_preparation_renewals()[binding][path]['basis']` (length 3 on `main`). Assert `len(carried) >= 2` and `original[:len(carried)] == carried`. Test: drop `carried[0]` by content; drop `carried[-1]` by content; drop all `carried` by content; keep existing citation-stripping pairs; in subsequent-change/removal loop (`current='2'*64` and `None`), replace `earlier[-1:]` with `[line for line in earlier if line not in carried]`. | `runtime.provenance_errors(...) == {'unaccounted_inputs'}` for every stripped case; `set()` for valid `original` and valid `[*earlier, 'Synthetic evidence for the subsequent input change.']`. |
| R2 | `ConsumerTargetBridgeTests.test_consumer_bridge_carries_the_sizing_renewal_basis_and_authority` | For each of the two paths, with `appended = original[len(carried):]`: (1) `[carried[1], carried[0], *carried[2:], *appended]`; (2) `[*appended, *carried]`; (3) `[carried[0], *original]`; (4) `[carried[0], *carried[1:-1], carried[0], *appended]`; (5) `[*carried, carried[0]]`. | `runtime.provenance_errors(...) == {'unaccounted_inputs'}` for all 5 cases on both paths. |
| R3 | `ConsumerTargetBridgeTests.test_consumer_bridge_carries_the_sizing_renewal_basis_and_authority` | For each of the two paths, construct `extended = [*original, 'Synthetic subsequent renewal line for future PR.']`. Check acceptance of `extended`, then run the exact same content-based stripping (R1.1-R1.3, citation stripping), reordering (R2.1-R2.2), and duplication (R2.3-R2.5) cases derived from `extended`. | `set()` for `extended`; `{'unaccounted_inputs'}` for every broken variant derived from `extended`. |
| R4 | `RenewalCitationsTests.test_renewal_citations_reports_exact_bridge_rules_by_head` | Run `runtime.renewal_citations(ref)` and CLI `main()` with `['c5_runtime.py', 'renewal-citations', '--head', ref]` for 4 commits: `runtime.C04_S` (and `HEAD`), `runtime.C06_S`, `runtime.CONSUMER_S4`, and `runtime.CONSUMER_BRIDGE[0]`. Mock `runtime.prior_qualification` to raise `AssertionError` if called. | Exit code `0` for all 4; `prior_qualification` not called. Exact JSON dicts: (a) `C04_S`: `active_bridge={'keys': ['consumer-judgement', 'consumer-phase-evidence', 'consumer-repeat-extension'], 'prior': 'a346c0b320fe366f48f5d56a88285f063447b312'}`, `c06=True`, `c04=True`, `bridge_target_and_config_citations=['items/598/plan-consumer-c5-targets.md', 'issues/598#issuecomment-7185528103']`, `renewable_shared_input_citation_sets=[['items/598/plan-consumer-c5-targets.md', 'issues/598#issuecomment-7185528103'], ['items/650/plan-c06-run.md', 'issues/650#issuecomment-7305212763']]`, `runner_citations=['items/598/plan-consumer-c5-targets.md', 'issues/598#issuecomment-7263711022', 'items/650/plan-c06-run.md', 'issues/650#issuecomment-7336058091', 'items/651/plan-c04-run.md', 'issues/651#issuecomment-7425773824']`; (b) `C06_S`: `c06=True`, `c04=False`, same 2 renewable sets, first 4 `runner_citations`; (c) `CONSUMER_S4`: `c06=False`, `c04=False`, first 1 renewable set, first 2 `runner_citations`; (d) `CONSUMER_BRIDGE[0]`: `active_bridge=None`, `c06=False`, `c04=False`, all 3 citation lists `[]`. |
| R5 | `RenewalCitationsTests.test_renewal_citations_rejects_unknown_head` | Invoke CLI `main()` with `['c5_runtime.py', 'renewal-citations', '--head', '0' * 40]` and `['c5_runtime.py', 'renewal-citations', '--head', 'not-a-valid-ref']`. | Exit code `1`, stdout `""`, stderr nonempty. |
| R6 | `RenewalCitationsTests.test_runner_citations_are_deduplicated_and_match_checker` | Call `runtime.consumer_runner_citations(True, True)` and verify `len(result) == len(set(result)) == 6`; verify `runtime.renewable_basis_citation_sets(runtime.ADDITIVE_BASIS_CITATIONS[runtime.CONSUMER_BRIDGE[1]], True)` equals the 2 expected tuples. | Exact tuple equality and no duplicate entries. |
| R7 | `RenewalCitationsTests.test_consumer_launcher_unchanged_after_adding_subcommand` | Compare `runtime.consumer_launcher(Path(runtime.RUNTIME).read_bytes())` against `runtime.consumer_launcher(runtime.blob(runtime.C04_S, runtime.RUNTIME))` and `runtime.consumer_launcher(runtime.blob(runtime.C06_S, runtime.RUNTIME))`. | Exact tuple equality (`assertEqual`). |
| R8 | `npm run check:docs` (acceptance command) | Current working tree with updated `docs/operations/verifier-mutation.md`. | Exit code `0`, zero new warnings on `docs/operations/verifier-mutation.md`. |

## Deployment assumptions

None. All changes are offline Python checker code, offline unit tests, and an operations markdown file.

## Plan-check questions

- **(a) Steps whose effort scales with a runtime-unknown count**: None. All counts are fixed and known at planning time (3 files in scope; all 11 `test_c5_*.py` files already audited by AST scan; bounded unit-test cases in the Test map).
- **(b) Where the plan is stricter than its parent plan**: None. There is no parent plan; this plan implements all three items of issue #751's Ask and enforces its Constraints, while documenting with source proof why `c5-runtime-qualification.json` does not need renewal.
- **(c) Tests or checks depending on code, data, or behaviour neither on `main` nor in the PR**: None. All tests run offline against commits already on `main` (`CONSUMER_BRIDGE[0]`, `CONSUMER_S4`, `C06_S`, `C04_S`, `HEAD`) and the PR's own changes.
- **(d) Routes the plan depends on** (all verified on `main` at `11f467c0849df9098914641a7a92c42d13cb4111`):
  1. `.github/workflows/dotnet-verification.yml:143-156` (`.NET verification` -> `Qualify verifier mutation runtime`): runs `python3 -m unittest discover -s tests/Parchwell.Verifier.Tests/Mutation -p 'test_c5_*.py' -v` (line 151) and `c5_runtime.py check --head "$PARCHWELL_HEAD_SHA" --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json [--base "$PARCHWELL_BASE_SHA"]` (lines 152-156). Accepts the PR because: (i) all `test_c5_*.py` pass (R1-R7); (ii) on `pull_request` (`--base` set), `c5_runtime.py:568-613, 3647-3660` shows none of the 3 changed files is in `input_maps`, `{RUNNER} | CAMPAIGN_LIMITS.keys()`, or `c5-runtime-qualification.json`, so `check` returns `status: not_applicable` and exits `0` (`c5_runtime.py:4327`); (iii) on `merge_group` / `main` (no `--base`), `c5_runtime.py:3664` runs full-head `validate()`, whose only check on `c5_runtime.py` is `consumer_launcher(blob(head, RUNTIME))` at `c5_runtime.py:2540, 2604, 2685`, which R7 preserves, so `check` returns `status: qualified` and exits `0`.
  2. `.github/workflows/dotnet-verification.yml:169-222` (`Lifecycle verification`): runs offline shell, workflow, and Helm checks under `infra/`, `scripts/`, and `charts/`; unaffected by the 3 files in scope.
  3. `.github/workflows/docs-advisory.yml:21-23` (`docs-advisory`): runs `npm run test:docs` and `npm run check:docs`; R8 requires `docs/operations/verifier-mutation.md` to pass with zero new warnings.
  4. `docs/agents/factory.md:239` (`Evidence pack` mutation acceptance) and `docs/operations/verifier-mutation.md:10`: defines mutation inputs as configured target sources, `input_maps` shared inputs, `c5_workflow.py`, and `.github/workflows/verifier-c5-mutation.yml`. Because none of the 3 files in scope is a mutation input, no post-merge `verifier-c5-mutation.yml` run on `main` is required.

## Acceptance commands

1. `python3 -m unittest discover -s tests/Parchwell.Verifier.Tests/Mutation -p 'test_c5_*.py' -v`
   - Expected evidence: exit code `0`, all tests pass including `ConsumerTargetBridgeTests.test_consumer_bridge_carries_the_sizing_renewal_basis_and_authority` and all `RenewalCitationsTests` methods.
2. `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`
   - Expected evidence: exit code `0`, JSON stdout contains `"status": "qualified"` and `"reasons": []`.
3. `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py renewal-citations --head HEAD`
   - Expected evidence: exit code `0`, JSON stdout matches External Contract 1 for `C04_S` / `main` (`c06=true`, `c04=true`, 2 renewable citation sets, 6 deduplicated `runner_citations`).
4. `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py renew --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json --basis "verification check"`
   - Expected evidence: exit code `0`, JSON stdout is `{"renewed": [], "status": "unchanged"}`, and `git status --porcelain tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` is empty.
5. `npm run check:docs`
   - Expected evidence: exit code `0`, zero new warnings on `docs/operations/verifier-mutation.md`.

## Sources

- Issue [#751](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/751) and comment [7442214938](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/751#issuecomment-7442214938)
- `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` on `main` (`11f467c0849df9098914641a7a92c42d13cb4111`): lines 373-376, 568-613, 2472-2515, 2540, 2604, 2685, 2820-2845, 3030, 3039-3040, 3285-3346, 3619-3680, 3694-3804, 4280-4351
- `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py` on `main` (`11f467c0849df9098914641a7a92c42d13cb4111`): lines 5295-5360
- `docs/operations/verifier-mutation.md` on `main` (`11f467c0849df9098914641a7a92c42d13cb4111`): lines 10, 14-20, 91
- `.github/workflows/dotnet-verification.yml` on `main` (`11f467c0849df9098914641a7a92c42d13cb4111`): lines 143-222
- `.github/workflows/docs-advisory.yml` on `main` (`11f467c0849df9098914641a7a92c42d13cb4111`): lines 1-23
- `docs/agents/factory.md` ("Item lifecycle" steps 1-3, "Authority reads", "Evidence pack")
- `docs/agents/factory-implementation.md` ("Ruleset", "Merge autonomy")
- `docs/agents/antigravity.md` ("Identity", "Attribution", "Merging", "Plan check")

## Open questions for Hari

None.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement, or the scope.
