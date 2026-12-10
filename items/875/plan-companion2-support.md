Revision: 2

Changes since revision 1 (`1f1ff40b896d1af072a67356007396db30c2cc3b`), each from [plan check 7599944635](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/875#issuecomment-7599944635):
- Finding 1 (design-changing, a gate): R10 and R11 are rewritten to the check's recommended direction. The head's `input_maps` hashes of the coordinator workflow and the campaign validator stay equal to the base commit's, through `execution_workflow` and `campaign_validator_is_reviewed`, as the existing precedents at `c5_runtime.py` lines 426 to 449 and 610 to 628 do. So no shared input changes, the qualification file does not change, and the retained-target branch at lines 4181 to 4182 sees the hashes it sees today. Raw pins remain only for the raw-blob comparisons at lines 2937 to 2939, 4040 and 4045. Section 2.2 drops the qualification file; T10, section 8, section 10 (d) and the stop rule follow.
- Finding 2 (`apply in revision`): T14 replaced with the check's text.
- Finding 3 (`apply in revision`): the size estimate is recomputed by script for this revision, which no longer changes the qualification file: 770 lines in 9 files.
- Non-blocking P2s taken: T12 and R13 pin `invalid_input`; T6's schema 1 case uses attempt 1; R2 names the template check; section 10 (d) states the qualification job's time headroom.

Revision 2 changes a gate, so it gets one fresh check (docs/agents/factory-planning.md step 1).

# companion2-support: checker support for a second C5 mutation companion workflow

This plan covers one pull request, `companion2-support`. It lets the C5 mutation campaign run as three pinned runs (coordinator, companion and a second companion) instead of two, so a later scenario can put new mutation shards in a second companion workflow once the first companion reaches GitHub's 256-job matrix limit. It does not create the second companion workflow file, move any existing shard, change any verifier target or dispatch anything; open question Q1 asks Hari to confirm that the file arrives with its first rows in C14's verifier pull request.

The plan is Hari's to approve: every file it changes is a Hari-only path (docs/agents/factory.md "Modes of work"), and the issue says so. Hari merges.

Base commit: `main` at `fc5a74902935d1436a9358438c3c587b4bf4981b`. Every file and line cited below is read at that commit unless stated. "C07_S" is `eae288655fe5ea7ead74341271e4f6971c80926a` (`c5_runtime.py` line 3409). "C14 plan" is `items/846/plan-c14-run.md` revision 3 at `95d16e99a514af259c13021355f662b773514ea0`.

## 1. Goal and authority

Goal: after this pull request merges, the C5 campaign tooling accepts a tree that has a second companion workflow at `.github/workflows/verifier-c5-mutation-companion2.yml`, and the coordinator can pin, poll, download and judge three runs. A tree without that file keeps today's two-run behaviour, byte for byte in its results. C14's verifier pull request can then add the file with its shards, under a C14 rule that uses the support built here (C14 plan 3D.7, to be revised under decision 7599444627 point 3).

Authority, in creation order:
- The issue body of #875 (author `haripraghash-bot`, `MEMBER`), item approved by Hari's `ready-for-agent` at 2026-12-10T20:28:51Z (issue event 38938932897). Its "Scope (for the plan to settle)" names three questions; section 2 answers them.
- [846 decision 7599444627](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7599444627), linked by the issue body as the reason for the item (Q5 route B). It is a decision on issue 846; no decision on #875 adopts it, so this plan reads it as the issue body's cited basis, not as a separate authority on #875.
- [Control action 7599477575](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/875#issuecomment-7599477575): starts this planning session and records that the plan, every workflow change and every dispatch are Hari's to approve. It is not a decision.

No `## Decision` or `## Approval` comment exists on #875 (`scripts/decision-log.py --issue 875`, exit 0, read 2026-12-10).

## 2. Scope

### 2.1 What the issue asked the plan to settle

1. A second `workflow_dispatch`-only companion workflow, and how the coordinator, the layout checks, the qualification and the evidence pack treat two companions. Answer: sections 3 and 4 add three-run support everywhere the campaign is checked. The workflow file itself is not added here (Q1): with no shard to put in it, its matrix would be empty, and GitHub's documentation does not say what an empty `include` list does (section 9, S1). The exact form the file must have is pinned here (3.2) and enforced by a checker function with tests, so C14 adds only rows.
2. How mutation acceptance on `main` dispatches and judges both. Answer: 3.5 and R12. With no second companion file on `main`, acceptance stays the two dispatches it is today, with the two new coordinator inputs left blank. Once the file exists, acceptance is three dispatches (companion, second companion, then coordinator) and the coordinator judges all three.
3. Which targets move, and whether receipts and estimates stay valid. Answer: no target and no shard moves. The coordinator and companion matrices stay byte-equal (I3). Section 5 explains why every retained receipt and estimate stays valid, and R10 to R11 add the one qualification rule needed.

### 2.2 Files allowed to change

- `tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py`
- `tests/Parchwell.Verifier.Tests/Mutation/c5_companion_artifacts.py`
- `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py`, outside `local_shard` and the `local-shard` parser path of `main` (I5)
- `.github/workflows/verifier-c5-mutation.yml`, outside its matrix and its `mutation` job (R8)
- `tests/Parchwell.Verifier.Tests/Mutation/test_c5_campaign.py`, `test_c5_companion_artifacts.py`, `test_c5_runtime.py`, `test_c5_workflow.py`
- `docs/operations/verifier-mutation.md`, section "Runtime qualification diagnostics" (3.6)

### 2.3 Paths that must not change

- `tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py` (the runner; non-renewable and pinned by `C07_RUNNER_EXECUTION_SHA256`, `c5_runtime.py` line 3513).
- `.github/workflows/verifier-c5-mutation-companion.yml`, `stryker-c5-config.json`, `c5_projection.py`, `c5_equivalence.py`, `c5-fast-suite-excluded.json`, `.config/dotnet-tools.json`, `verifier-c5-sizing.yml`, `c5_sizing_rows.py`.
- Everything under `src/`, `scenarios/`, `results/`, and `docs/agents/`.
- `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` (R11).
- No `.github/workflows/verifier-c5-mutation-companion2.yml` (Q1).

## 3. External contracts

### 3.1 Names

| Name | Exact value |
|---|---|
| Second companion workflow path | `.github/workflows/verifier-c5-mutation-companion2.yml` |
| Its workflow `name:` line | `name: C5 verifier mutation companion 2` |
| Campaign role key | `companion2` |
| `c5_runtime.py` path constant | `COMPANION2_WORKFLOW` |
| `c5_runtime.py` row limit constant | `COMPANION2_LIMIT = 256` (GitHub: "A matrix will generate a maximum of 256 jobs per workflow run.", S1) |
| `c5_campaign.py prepare` flags | `--companion2-run-id` and `--companion2-attempt`, integers, optional, given both or neither |
| Coordinator `workflow_dispatch` inputs | `companion2_run_id` and `companion2_run_attempt`: `type: string`, `required: false`, `default: ''`, descriptions `Second companion workflow run ID on the same main commit` and `Second companion workflow attempt number` |
| Manifest run key | `runs.companion2`, present exactly when the role is present |

`CAMPAIGN_LIMITS` keeps exactly its two keys and values (`{WORKFLOW: 178, COMPANION_WORKFLOW: 247}`, line 330), because `campaign_limits_at` (lines 470 to 498), `c02_companion_admitted` (line 2817), `c07_companion_admitted` (line 2910) and `additive_bridge` (line 4042) compare it as a two-key dict at pinned commits.

### 3.2 Template of the second companion file

A tree's second companion file is admitted only when its bytes equal the bytes of `.github/workflows/verifier-c5-mutation-companion.yml` in the same tree after two replacements: the first line `name: C5 verifier mutation companion` becomes `name: C5 verifier mutation companion 2`, and the matrix rows (the text `workflow_matrix` parses, between `        include:\n` and `    env:\n`) are its own rows. Its rows must parse under `workflow_matrix` (line 456), be non-empty, number at most `COMPANION2_LIMIT`, and share no shard name with the coordinator or companion matrix. The function that checks this is `companion2_template_matches(companion: bytes, companion2: bytes) -> bool` in `c5_runtime.py`.

### 3.3 Role presence

The role `companion2` is present in a tree exactly when `.github/workflows/verifier-c5-mutation-companion2.yml` exists in that tree. Every checker reads presence from the tree it checks: the working tree for `prepare`, `terminal` and the downloader (each already requires the working tree to equal the commit, `c5_campaign.py` lines 273 to 277 and 432 to 436), and `git ls-tree` at the ref for `c5_runtime.py`.

### 3.4 Manifest

`build_manifest` and `validate_manifest` keep schema 1 and 2 as today (lines 118 to 203), with the set of roles being the roles present. With `companion2` present: `runs` has keys `coordinator`, `companion`, `companion2`; all three run IDs differ; `shards` covers the union of the three matrices; `schema` is 2 when any role's attempt is above 1. With it absent, a manifest is byte-equal to the one today's code builds from the same inputs.

`validate_manifest(manifest, expected_commit, coordinator_matrix, companion_matrix, companion2_matrix=None)`: when `companion2_matrix` is `None` and the role is present in the working tree, it uses `matrices()['companion2']`. This keeps the call in `c5_workflow.py` `aggregate` (lines 1742 to 1743, two matrices, positional) byte-unchanged while returning origins for every shard in `SHARDS`.

### 3.5 Dispatch procedure (role present)

1. Dispatch `verifier-c5-mutation-companion.yml` and `verifier-c5-mutation-companion2.yml` on `main`, same commit, same `suite`.
2. Dispatch `verifier-c5-mutation.yml` on that commit with `companion_run_id`, `companion_run_attempt`, `companion2_run_id`, `companion2_run_attempt` and `suite`.
3. Recovery as today (`docs/operations/verifier-mutation.md` line 42), with "companion" read as either companion: re-run a lost companion shard's run first, then the coordinator's failed jobs.

With the role absent the procedure is today's, and the two new inputs stay blank.

### 3.6 Documentation

`docs/operations/verifier-mutation.md`, section "Runtime qualification diagnostics", gains: the second companion path and its template rule (3.2), the role-presence rule (3.3), and the three-run dispatch steps (3.5) next to the existing steps 1 to 4 (lines 39 to 42). The sentence at line 58 ("The coordinator and companion matrices and the campaign validator are mutation inputs. Both matrices must be disjoint ...") becomes: "The coordinator matrix, each companion matrix and the campaign validator are mutation inputs. The matrices must be disjoint and together match the runner's physical ownership table." docs/agents/factory-scenarios.md "Evidence pack" is unchanged: acceptance still reads the coordinator run's `summary.json`.

## 4. Requirements

### 4A. Campaign validator, `c5_campaign.py`

- R1. WHEN the role is absent, THEN `validate_layout`, `build_manifest`, `validate_manifest`, `prepare`, `terminal_report` and `terminal` accept and reject exactly what they accept and reject at the base commit, and the manifest and report bytes are equal.
- R2. WHEN the role is present, THEN `validate_layout` requires the three matrices non-empty, pairwise disjoint, coordinator at most `CAMPAIGN_LIMITS[WORKFLOW]`, companion at most `CAMPAIGN_LIMITS[COMPANION_WORKFLOW]`, second companion at most `COMPANION2_LIMIT` and matching 3.2 against the companion file (`companion2_template_matches`), and their union equal to `c5_workflow.SHARDS`; otherwise it raises `ValueError('overlapping or oversized matrices')` or, for the union, `ValueError('matrix does not cover C5 shards')`.
- R3. WHEN `prepare` runs with the role present and either `--companion2-*` flag missing, or with the role absent and either flag given, THEN it raises `ValueError('invalid pinned run identities')` before any API call. The same message applies when any two of the three run IDs are equal.
- R4. WHEN the role is present, THEN `prepare` validates the second companion run as it validates the companion run today (lines 283 to 318): path `PATHS['companion2']`, `workflow_dispatch`, `main`, the commit, the repository, latest-attempt promotion, polling to completion within the same `POLL_SECONDS` deadline. Its reasons are today's companion reasons with `companion` replaced by `companion2` (for example `companion2 run was not successful`, `companion2 polling timed out`, `companion2 attempt regressed`, `companion2 jobs: <error>`).
- R5. WHEN the role is present, THEN `terminal_report` requires all three runs complete and successful, validates each run's jobs, and measures `elapsed_seconds` from the earliest of the three starts to the latest of the three ends; `report['runs']` has three keys. `BUDGET` stays 4200.

### 4B. Downloader, `c5_companion_artifacts.py`

- R6. WHEN the role is present and the manifest is schema 1, THEN the downloader catalogues and downloads the companion's and the second companion's archives, each at its own run and attempt, with the existing naming, digest, size, expiry and foreign-run checks (lines 147 to 195). WHEN schema 2, THEN `recovered_catalog` treats `companion2` as it treats `companion`. Missing names from either run end with `missing companion artifacts: <names>` after the available archives are saved (line 292).
- R7. WHEN the role is absent, THEN the downloader's requests, outputs and messages equal today's.

### 4C. Coordinator workflow

- R8. `.github/workflows/verifier-c5-mutation.yml` gains the two inputs of 3.1. Its "Verify both C5 runs" step passes `--companion2-run-id "$C5_COMPANION2_ID" --companion2-attempt "$C5_COMPANION2_ATTEMPT"` to `c5_campaign.py prepare` exactly when `inputs.companion2_run_id` is not empty, taking both from new step `env` entries `C5_COMPANION2_ID: ${{ inputs.companion2_run_id }}` and `C5_COMPANION2_ATTEMPT: ${{ inputs.companion2_run_attempt }}`. The `on:` triggers, the `mutation` job, its matrix and every other step stay byte-equal. No other workflow changes.

### 4D. Runtime qualification, `c5_runtime.py`

- R9. Layout support. `workflow_layout(ref, paired, limits=None)` returns the union of all present matrices and raises `ValueError('overlapping or oversized C5 campaign matrices')` when the second companion fails 3.2 or the limits. `input_maps` selects `COMPANION2_WORKFLOW` when it exists in the tree, and hashes it through `execution_workflow` as it does the other two (line 607). `COMPANION2_WORKFLOW` joins `NON_RENEWABLE`. `validate` adds `COMPANION2_LIMIT` to its limit sum (line 4243) when the role is present. `expected_layout_at_head` raises its existing error (line 189) when either companion exists. With the file absent, every one of these returns what it returns at the base commit.
- R10. Unchanged timing fingerprint. At the head, `input_maps` records for `WORKFLOW` and for `CAMPAIGN_VALIDATOR` exactly the hashes it records at the base commit, so `input_maps(head)` equals `input_maps(fc5a7490...)` while the second companion file is absent. Two mechanisms, each following an existing precedent:
  - `execution_workflow` (lines 426 to 449) maps the reviewed new coordinator text back to the base text by exact replacement of the two new `workflow_dispatch` inputs and of the reviewed "Verify both C5 runs" step, as it already maps the reviewed companion-download step. Any other difference in those places leaves the replacement unmatched, so the hash differs.
  - `campaign_validator_is_reviewed` (lines 616 to 628) accepts the merged validator as a second reviewed validator, with its raw SHA-256 pinned as a literal `CAMPAIGN_VALIDATOR_COMPANION2_PIN`, under the conditions it already applies, plus: when the second companion file exists, it does not mention `c5_campaign`. `input_maps` then records `CAMPAIGN_VALIDATOR_BASE` (lines 610 to 611).
  Basis: shard jobs never run the validator (lines 341 to 344) and the coordinator's `mutation` job is byte-unchanged (R8), so the aggregate-only change cannot change a shard's elapsed time (I4).
- R11. Raw-byte comparisons. At a head that descends from C07_S, the three comparisons that require the raw coordinator or validator bytes to equal those at an earlier commit, `C04_UNCHANGED_FILES` in `c07_measurement_layout` (lines 2937 to 2939) and `additive_bridge` (lines 4040 and 4045), also accept the head carrying exactly the reviewed new bytes when the earlier commit carries the base bytes. The pins are a literal `COMPANION2_SUPPORT_PINS` dict: `{WORKFLOW: ('35ca316b4b016ef79e7433eb38251c1774fe04a3c819b94af07c5f916ef0e68a', <raw SHA-256 of the merged coordinator file>), CAMPAIGN_VALIDATOR: ('47ee18cd4ee3d5dd391bd3bdc6070f8a52da462b1ba48dc42c2387082a8cab84', <raw SHA-256 of the merged validator>)}`. The implementer fills the second values from the final files. No renewal is run and `c5-runtime-qualification.json` does not change. No other input, target, matrix, limit or runner difference is admitted.
- R12. Acceptance on `main` after merge: one dispatch of `verifier-c5-mutation-companion.yml`, then one of `verifier-c5-mutation.yml` with the two new inputs blank, both `suite: fast` and on the same `main` commit that includes the merge. Its `summary.json` must report `measurement_complete: true` and `break_passed: true` (docs/agents/factory-scenarios.md "Evidence pack", line 20). This is Deferred work D1; Q2 asks Hari to approve it.

### 4E. Failure paths

- R13. WHEN the second companion file exists but fails 3.2, THEN `c5_runtime.py check` returns `{'status': 'rejected', 'reasons': ['invalid_input']}` (the `ValueError` of R9 raised at line 4492 and caught at line 4524), `prepare` fails with `C5 campaign validation failed: overlapping or oversized matrices`, and the downloader fails before any download.
- R14. WHEN a three-run campaign loses the second companion's evidence, THEN `aggregate` (unchanged `c5_workflow.py`) writes an incomplete summary that keeps the verified coordinator and companion receipts, as it does today for a lost companion (`test_c5_workflow.py` lines 1912 to 2008).

## 5. Invariants and safety rules

- I1. No dispatch, no Azure access, no `parchwell-scenarios` environment. The coordinator keeps only its `workflow_dispatch` trigger (AGENTS.md hard safety rules 8 and 9).
- I2. `c5_workflow.py` is byte-unchanged, so `C07_RUNNER_EXECUTION_SHA256` and every runner pin hold.
- I3. The coordinator and companion matrices are byte-equal to the base commit, so every per-workflow matrix pin (`paired_tail_changes` line 1380, `paired_recovery_changes` lines 1405 to 1411, `measured_cut_changes` lines 1503 to 1507, `capacity_bridge` lines 1546 to 1551, `classifier_capacity_trees` lines 1774 to 1781) sees the matrices it sees today.
- I4. Retained receipts and estimates stay valid: the coordinator's `mutation` job is byte-equal and is the companion's `mutation` job (`test_c5_workflow.py` lines 1474 to 1476), and shard jobs never run the campaign validator (`c5_runtime.py` lines 341 to 344). Only the coordinator's aggregate job and its inputs change, and the aggregate does not time shards. This is the same argument the code records for the issue 602 workflow pairs (lines 345 to 349). Inference, not measurement; R12's run is its live check.
- I5. `consumer_launcher(c5_runtime.py)` (line 2539) is equal at the base and the head, as `c07_measurement_layout` requires (line 2942).
- I6. No mutation acceptance rule, verifier predicate, threshold, `BUDGET`, attempt cap or deadline changes. No test assertion is loosened.

## 6. Test map

Literal values are exact. "Fixture tree" means a temporary git repository built by the test, as the existing campaign tests do.

- T1 (R1, R7). Existing `test_c5_campaign.py` and `test_c5_companion_artifacts.py` pass unchanged with the role absent; plus one new test per module asserting that a two-role manifest built at the head is byte-equal to a stored expected manifest for `runs` ids 1 and 2, attempt 1 (no `companion2` key).
- T2 (R2). `validate_layout` with three matrices: coordinator `{'a': 'A.cs'}`, companion `{'b': 'B.cs'}`, companion2 `{'c': 'C.cs'}`, `SHARDS` patched to `{'a','b','c'}` passes; companion2 `{}` raises `overlapping or oversized matrices`; companion2 `{'b': 'B.cs'}` raises the same; companion2 with 256 rows passes and with 257 raises (boundary at `COMPANION2_LIMIT`); a union missing `c` raises `matrix does not cover C5 shards`.
- T3 (R3). `prepare` with the role present and `companion2_run_id=None` raises `invalid pinned run identities` with zero API calls (mocked `api` asserts not called); role absent and flags given raises the same; ids 10, 20, 20 raise the same.
- T4 (R4). Mocked API: second companion run `status: completed`, `conclusion: failure` gives `incomplete_reasons` exactly `['companion2 run was not successful']`; latest attempt 3 against pinned 2 promotes to 3; latest 1 against pinned 2 gives `companion2 attempt regressed`; polling past deadline gives `companion2 polling timed out`.
- T5 (R5). `terminal_report` with three successful runs created at 00:00:00, 00:00:10, 00:00:20 and updated at 01:00:00, 01:00:30, 01:10:00 UTC reports `elapsed_seconds` 4200.0 and `status` `met`; with the last update at 01:10:01, 4201.0 and `missed` with reason `campaign_exceeded_budget`; a failed second companion gives `incomplete` with `run is not complete and successful`.
- T6 (R6). Mocked transport: schema 1 with companion run 11 attempt 1 and second companion run 12 attempt 1 downloads `c5-mutation-11-1-b` and `c5-mutation-12-1-c`; a missing `c5-mutation-12-1-c` ends with exit 1 and stderr containing `missing companion artifacts: c5-mutation-12-1-c` after `c5-mutation-11-1-b` is saved; schema 2 with `c` at origin attempt 1 of run 12 (attempt 2) fetches `c5-mutation-12-1-c`.
- T7 (R8). YAML test: the coordinator's `on.workflow_dispatch.inputs` has exactly `companion_run_id`, `companion_run_attempt`, `companion2_run_id`, `companion2_run_attempt`, `suite`, with the 3.1 values for the two new ones; `on` has only `workflow_dispatch`; its `mutation` job equals the base commit's (parsed); the prepare step's `run` passes the `--companion2-*` flags only inside a test of `-n "$C5_COMPANION2_ID"`. A shell test runs that step's `run` text with `python3` replaced by a stub that prints its argv: blank inputs give argv with no `--companion2` token; inputs `12` and `1` give `--companion2-run-id 12 --companion2-attempt 1`.
- T8 (3.2). `companion2_template_matches`: the companion's bytes with the name line replaced and rows `- shard: c` / `target: C.cs` return `True`; one extra space anywhere outside the matrix, an unchanged name line, a changed `timeout-minutes`, or zero rows return `False`.
- T9 (R9). Fixture tree with a second companion file built by 3.2: `input_maps` includes `COMPANION2_WORKFLOW` with the `execution_workflow` hash; `workflow_layout` returns the three-way union; the same tree without the file returns the base result; `COMPANION2_WORKFLOW in NON_RENEWABLE` is `True`; `expected_layout_at_head` on a tree with only the second companion raises `use c5_campaign.py terminal for coordinated C5 runs`.
- T10 (R10, R11). (i) `input_maps('HEAD')[0]` equals `input_maps('fc5a74902935d1436a9358438c3c587b4bf4981b')[0]`, and the qualification file is byte-equal to the base commit's. (ii) `execution_workflow` of the head coordinator equals that of the base coordinator; with one byte changed inside either new input or the prepare step, it differs. (iii) `campaign_validator_is_reviewed` is `True` at the head; a validator one byte from the pin makes `input_maps` record its actual hash. (iv) The R11 predicate accepts (base raw, pinned raw) and rejects (base raw, pinned raw with one byte changed) and (pinned raw, base raw). The full `check --base ... --head ...` is acceptance command 2, which the required qualification job runs; T10 does not repeat it.
- T11 (R12 support). `test_workflow_keeps_stryker_logs_out_of_aggregate_input` gains: when a second companion file exists in the tree, its jobs are exactly `{'mutation'}` and its `mutation` steps equal the coordinator's.
- T12 (R13). Fixture tree with a second companion file whose name line is unchanged: `check` returns exactly `{'status': 'rejected', 'reasons': ['invalid_input']}`, and `prepare` exits 1 with `C5 campaign validation failed: overlapping or oversized matrices`.
- T13 (R14). The existing partial-aggregate test pattern (lines 1918 to 2008) with three roles: the second companion's archive missing gives `measurement_complete` false, and the coordinator's and companion's verified receipts are kept in the summary.
- T14 (I2, I3, I5). No unit test: acceptance command 4 checks I2 and I3 for this pull request, and T10 covers I5 through the C07 rule's launcher equality (c5_runtime.py line 2942). A permanent test would fail when C14's verifier pull request changes c5_workflow.py.

Existing tests: when an existing test's fixture is rejected by a new check, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. This never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it, and the cold review and Codex review check each listed change ([#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2).

## 7. Deployment assumptions

- A1. The coordinator workflow accepts optional `string` inputs with an empty default. Covered offline by T7 (shape) and by the existing two required string inputs (lines 6 to 13); GitHub's limit is 25 top-level inputs (S1), and the coordinator will have 5.
- A2. A three-run campaign completes on hosted runners within GitHub's concurrency. Not exercised by this pull request, because no second companion file exists after it merges; the first three-run campaign is C14's acceptance (C14 plan 3D.6 M7). A slower campaign is still valid mutation evidence and leaves only performance acceptance open (`docs/operations/verifier-mutation.md` line 37). Listed as Q3 for Hari to accept by name.

No live fact is stated as unknown, so no read under docs/agents/factory-planning.md "Live facts" is needed.

## 8. Acceptance commands

1. `git fetch --unshallow origin` (when shallow), then `python3 -m unittest discover -s tests/Parchwell.Verifier.Tests/Mutation -p 'test_c5_*.py'`: all pass, including T1 to T14.
2. `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base fc5a74902935d1436a9358438c3c587b4bf4981b --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`: `"status": "qualified"`, `"reasons": []`. (Base `check` at the base commit, run by the planning session: `qualified`, 64 s.)
3. `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --head HEAD --qualification ...` (no base, as on `main`): `qualified`.
4. `git diff --exit-code fc5a74902935d1436a9358438c3c587b4bf4981b HEAD -- tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py .github/workflows/verifier-c5-mutation-companion.yml src scenarios results docs/agents`: exit 0.
5. `test ! -e .github/workflows/verifier-c5-mutation-companion2.yml`: exit 0 (Q1).
6. `npm run check:docs`: warnings disposed under docs/agents/pull-requests.md rule 8.
7. Hosted `.NET verification` on the final head, including its "Mutation runtime qualification" job (`.github/workflows/dotnet-verification.yml` lines 187 to 233): success.

## 9. Sources

- S1. GitHub Docs, workflow syntax, `jobs.<job_id>.strategy.matrix`: "A matrix will generate a maximum of 256 jobs per workflow run." and, under `on.workflow_dispatch.inputs`, "The maximum number of top-level properties for `inputs` is 25". https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax, read 2026-12-10 with a web-fetch subagent (model alias `sonnet`). The page does not state what an empty matrix or an empty `include` list does. Limits page https://docs.github.com/en/actions/reference/limits, "Job Matrix", "256 jobs / workflow run", same read.
- No Kafka, librdkafka, Confluent.Kafka or Event Hubs behaviour is relied on.
- Repository sources: the files and lines cited inline, at the base commit; C14 plan sections 3D.6 and 3D.7 at `95d16e99`.

## 10. Plan-check answers

(a) Effort that scales with a number unknown at planning time: none. No renewal runs (R11); R12 is one run pair, cap 1 each, exhaustion action in D1.

(b) Stricter than the parent: no parent plan. Compared with the issue body, the plan does not add the workflow file (Q1) and adds R10's and R11's pinned admission, which the issue's scope line "the qualification ... treat two companion workflows" implies but does not name.

(c) Dependencies on code, data or behaviour neither on `main` nor in the pull request: none for the tests; A2 is the only runtime dependency and is not exercised before C14.

(d) Routes:
- `Mutation runtime qualification` job of `.github/workflows/dotnet-verification.yml` (lines 187 to 233): runs `scripts/mutation-gate-inputs.py` (G3), the `test_c5_*.py` suite, and `c5_runtime.py check` with base and head. Today it rejects the planned change: the planning session committed a one-line comment to `c5_campaign.py` on a scratch tree of the base commit and `check --base fc5a7490... --head <scratch>` returned `rejected` with `missing_measurement`, `stale_inputs`, `unaccounted_inputs`; a scratch tree that only adds a copy of the companion file at a new path returned `not_applicable`. The causes, read in source (plan check 7599944635 finding 1): a changed `input_maps` hash of a non-renewable input fails `c07_measurement_layout` (line 2935) and, for the 7 timing contexts of retained targets, `additive_assessment_errors` (lines 4181 to 4182, reached from line 4206, where `exact_timing_pairs` is skipped at lines 1956 to 1957); the raw blobs fail lines 2937 to 2939, 4040 and 4045. R10 keeps both `input_maps` hashes equal to the base commit's, so `stale_inputs`, `unaccounted_inputs` and line 2935 see today's values; R11 admits the raw blobs; T10 (i) to (iv) test each. Not run end to end before implementation: the plan check is read-only and the change does not exist yet; acceptance command 2 is the proof, and the stop rule applies if it fails. G3 (`scripts/mutation-gate-inputs.py` rules R3 to R9) checks only the Stryker config, the qualification file's `budget_seconds` and the excluded list; none changes. Time headroom: the job has `timeout-minutes: 15` (line 191) and took 469 s on `main` (run 48627511738, per plan check 7599944635); T10 adds no full `check` run.
- `.NET verification` aggregate check: depends on the job above.
- Mutation acceptance on `main` (R12): `verifier-c5-mutation.yml` aggregate runs `c5_campaign.py prepare`, `c5_companion_artifacts.py` and the unchanged `c5_workflow.py aggregate` (lines 443 to 497); R1 and R7 keep the role-absent path equal; T1 and T13 cover it offline.
- C14's verifier pull request (later step the goal depends on): its rule must admit the new file. This plan supplies `companion2_template_matches`, `COMPANION2_WORKFLOW` in `input_maps` and `NON_RENEWABLE`, and three-role layout support; the C14 plan revision (decision 7599444627 point 3) wires them into the C14 layout rule. Because `COMPANION2_WORKFLOW` is non-renewable and absent at C02_S and C07_S, the C07 rule's equality loops (lines 2935, 2842) see `None` at all three trees while the file is absent; the C14 rule must admit its appearance. Recorded in D2.
- Docs advisory workflow `docs-advisory.yml`: advisory only.

## 11. Open questions for Hari

- Q1. Second companion file. Recommended: add it in C14's verifier pull request with its first rows, in the form 3.2 pins; this pull request adds only the support. Alternatives: (B) add it now with one whole coordinator target moved into it, which changes the coordinator matrix and so breaks the per-workflow matrix pins of I3 for retained timing records, needing more admitted transitions and fresh evidence; (C) add it now with an empty `include` list, whose GitHub behaviour is not documented (S1). The issue's first scope line names the workflow, so this deviation is yours to accept.
- Q2. Acceptance run after merge (R12, D1): one `verifier-c5-mutation-companion.yml` and one `verifier-c5-mutation.yml` dispatch on `main`, `suite: fast`, cap 1 each, by the control session of issue 794 or the implementing session. Recommended, because this change modifies mutation inputs and any later evidence pack needs a passing run that includes it (docs/agents/factory-scenarios.md line 20). Alternative: rely on C14's M7 run, which also includes this change, and accept that any later evidence pack published before it is blocked.
- Q3. Accept by name the risk of A2: the three-run path's first live run is C14's acceptance run.

## 12. Deferred work

- D1. Acceptance run pair (R12). Evidence: docs/agents/factory-scenarios.md line 20. On the verdict path of every later evidence pack. Responsible: the control session of issue 794, or the session Hari names, after merge, under Q2. Cap: 1 dispatch of each workflow. Exhaustion action: open a fix issue and hand off to Hari. Completion evidence: the coordinator's `summary.json` with `measurement_complete: true`, `break_passed: true` and a commit that includes the merge. Gate it blocks: evidence-pack publication after this merge.
- D2. Creating the second companion file and admitting it in the qualification (Q1). Evidence: C14 plan 3D.6 M2 and decision 7599444627 points 2 and 3. On C14's verdict path. Responsible: the C14 plan revision of 3D.6 and 3D.7, then `c14-verifier`. Deferral is permitted because the file has no rows until C14 supplies them. Gate it blocks: C14 sizing and acceptance.

## 13. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract of section 3, a requirement or the scope; in particular when R10 and R11 do not make acceptance command 2 report `qualified` without admitting a difference beyond the two pinned files, or when `c5_workflow.py`, the companion file or either existing matrix would need to change.

## 14. Size estimate

Estimate (2026-12-10, from the functions listed in section 4 and the size of the existing tests for the same functions): about 770 changed lines in 9 files (summed by script): `c5_campaign.py` 90, `c5_companion_artifacts.py` 30, `c5_runtime.py` 130, the coordinator workflow 15, tests 480 across four files, `verifier-mutation.md` 25. Not enforced.
