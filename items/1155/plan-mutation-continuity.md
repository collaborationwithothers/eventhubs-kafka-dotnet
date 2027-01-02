# mutation-continuity contract-grade plan

This plan defines an ordered three-PR implementation for issue #1155 so merges to `main` do not need to freeze during verifier mutation campaigns or verdict preparation. The repository adds deterministic publication-grade mutation input equivalence and experiment-bound evidence validation in a new module under `tests/Parchwell.Verifier.Tests/Mutation/`, then adopts the standing continuity rule in the factory and mutation documents. All existing mutation thresholds, full-suite equivalence proofs, scoped guardrails, and execution budgets stay unchanged.

- Plan revision: r1
- Base commit on `main`: `515cf9ee843bdd7fc3b23750e489a1d147800f39`
- Plan branch: `antigravity/1155-plan`
- Plan file: `items/1155/plan-mutation-continuity.md`

## Goal and authority

Issue #1155 has neither an `Outcome` nor an `Acceptance criteria` heading and carries no decision, approval, or `ready-for-agent` label as of `2027-01-02` (read via `GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/issues/1155`: `state: open`, `labels: []`, `comments: 0`). Under `docs/agents/factory.md` ("Item lifecycle" step 3, "Authority"), the issue body is context and approval of this plan confirms the outcome read below.

Outcome read from the issue:

1. Allow otherwise eligible pull requests to merge to `main` throughout verifier mutation campaigns and verdict preparation, including pull requests that modify mutation inputs, without blanket freezes or publication-related merge holds.
2. Automate publication-grade mutation input equivalence across distinct immutable `main` commits, reusing existing mutation input discovery while separately covering mutation configuration, target declarations, shard cuts, exclusions, workflow matrices and behaviour, campaign validation, recovery, scoped orchestration, and equivalence proof code, failing closed on any difference or unsupported structure.
3. Bind scientific publication mutation evidence to the immutable scientific experiment revision (`source_commit`, `workflow_run_id`, `run_attempt`, and `verifier_image_digest`), preserving independently qualified historical evidence when later commits modify mutation inputs while still requiring later commits to earn their own applicable mutation coverage.
4. Preserve evidence integrity and invalidation: reject cherry-picking an older passing campaign over a newer failed or incomplete campaign applicable to the same input fingerprint, block or reopen publication when a credible later finding affects the experiment's verifier, enforce fail-closed handling of expired or unavailable artifacts alongside durable committed digests, and keep existing 60% thresholds, full-suite equivalence proofs, scoped guardrails, weekly full sweeps, retry caps, and authorization rules mandatory.
5. Prevent concurrent control sessions from duplicating an already-covered or already-in-flight equivalent mutation campaign, evaluate combined fast-and-full single-dispatch execution without altering workflows unless separately approved, and remove superseded same-commit and merge-hold procedures from factory and mutation docs.

Authority list in creation order:

1. Issue #1155 body (`updated_at: 2026-12-31T08:37:48Z`, author `haripraghash-bot`, `author_association: MEMBER`, trusted).
2. Decision log (`python3 -I scripts/decision-log.py --issue 1155`, read `2027-01-02`): 0 comments, no decisions or approvals.

Governance decisions requested by issue #1155 section 14 remain open under `## Open questions for Hari` and are not decided by this plan.

## Scope

This plan splits issue #1155 into three ordered pull requests under `docs/agents/factory.md` ("Item lifecycle" step 3, "Split by scope"). Each pull request is a single coherent piece that merges green on its own without modifying non-renewable runtime-qualification inputs or protected workflows.

### Ordered pull request set (`mutation-continuity`)

| Order | PR name | Purpose | Files allowed to change | Path class | Size estimate (estimate, basis: comparable `c5_scoped.py` and doc updates on `main`, 2027-01-02) |
|---|---|---|---|---|---|
| PR 1 | `mutation-input-equivalence` | Add publication-grade mutation input fingerprinting and cross-commit equivalence comparison with offline unit and historical regression tests (Phase 1, A1-A6, B1-B12, G1 input part, G4). | `tests/Parchwell.Verifier.Tests/Mutation/c5_publication.py` (new), `tests/Parchwell.Verifier.Tests/Mutation/test_c5_publication.py` (new) | Class A2 | 2 files, ~300 lines code, ~400 lines tests (~700 lines total) |
| PR 2 | `mutation-evidence-binding` | Extend `c5_publication.py` and `test_c5_publication.py` with durable experiment-bound evidence validation, historical-vs-current development coverage status, and in-flight duplicate-campaign dispatch checks (Phase 2 + Phase 3 tooling, C1-C8, D1-D9, E1-E6, F1-F7, G1-G5). | `tests/Parchwell.Verifier.Tests/Mutation/c5_publication.py` (edit), `tests/Parchwell.Verifier.Tests/Mutation/test_c5_publication.py` (edit) | Class A2 | 2 files, ~550 lines code, ~650 lines tests (~1,200 lines total) |
| PR 3 | `mutation-continuity-policy` | Adopt the standing continuity rule, update mutation runbook and control-session procedures, record the Phase 3 combined-dispatch evaluation, and remeasure `control-session` startup read budgets. | `docs/agents/factory-scenarios.md`, `docs/agents/factory-control.md`, `docs/operations/verifier-mutation.md`, `docs/engineering/startup-budgets.md` | Class H2 + unprotected runbook (Hari-only merge) | 4 files, ~120 lines added/edited (~140 lines total) |

### Paths that must not change

- `.github/workflows/verifier-c5-mutation.yml`, `.github/workflows/verifier-c5-mutation-scoped.yml`, and every other file under `.github/workflows/` (non-renewable timing input, G7 human-reserved workflows, and issue #1155 section 14 states no workflow changes are authorized by issue approval).
- `tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py`, `tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py`, `tests/Parchwell.Verifier.Tests/Mutation/c5_projection.py`, `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py`, `tests/Parchwell.Verifier.Tests/Mutation/c5_equivalence.py`, `tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py`, `tests/Parchwell.Verifier.Tests/Mutation/c5_recovered_artifacts.py` (reused by import without modification so `c5_runtime.py` timing qualification and `c5_scoped.py` baseline guards stay intact).
- `tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json`, `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, `tests/Parchwell.Verifier.Tests/Mutation/c5-fast-suite-excluded.json`, `tests/Parchwell.Verifier.Tests/xunit.runner.json` (Gate G3 mutation gate inputs).
- `src/`, `scenarios/`, `results/`, `infra/`, `charts/`, `scripts/`, `AGENTS.md`, `CLAUDE.md`, `.agents/skills/`, `docs/adr/`, `docs/blueprint.md`, and all build/lock/solution files.

### Phase 3 evaluation of combined fast-and-full single-dispatch execution

Issue #1155 section 6 Part A and section 12 Phase 3 ask to evaluate executing `fast` and `full` sequentially within one dispatch on one captured commit. Based on reading `.github/workflows/verifier-c5-mutation.yml`, `tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py`, `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py`, and `tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py` on `515cf9ee843bdd7fc3b23750e489a1d147800f39`, this plan recommends retaining separate `fast` and `full` dispatches in this PR set:

1. Modifying `.github/workflows/verifier-c5-mutation.yml` or `tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py` touches non-renewable timing inputs in `c5_runtime.py` (`NON_RENEWABLE`, line 387), which fails `Mutation runtime qualification` unless new hosted sizing evidence or a reviewed timing pair is approved.
2. Modifying `.github/workflows/verifier-c5-mutation.yml` or `tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py` trips `EXACT_GUARD_PATHS` in `c5_scoped.py` (lines 38-50), invalidating existing full baselines for scoped runs until a new full campaign runs.
3. `c5_campaign.py` enforces a single-run 4,200 s wall-time budget (`BUDGET = 4200`, line 15), requires `run.get('conclusion') == 'success'` (`terminal_report`, line 380), and maps one `mutation (<shard>, <target>)` job name per shard (`validate_jobs`, lines 98-119). Running `fast` and `full` sequentially in one run would require separate per-suite job namespaces, separate budgets, separate partial-failure handling when `fast` passes and `full` fails, and rerun-failed-jobs attempt isolation across suites.
4. With automated cross-commit input equivalence (PR 1), experiment-revision binding (PR 2), and duplicate-dispatch protection (PR 2), non-mutation merges never break continuity between `fast` and `full`, and post-experiment mutation merges never invalidate a qualified experiment's verdict. If a future observation shows frequent verifier merges landing in the gap between `fast` and `full` dispatches, a separate bounded follow-up issue can add a combined dispatch mode with its own workflow, `c5_campaign.py`, and timing-qualification plan.

This recommendation is explicitly confirmed or overridden in `## Open questions for Hari` (Q7).

## External contracts

All commands in `tests/Parchwell.Verifier.Tests/Mutation/c5_publication.py` use only the Python standard library plus sibling mutation modules (`c5_runtime`, `c5_campaign`, `c5_equivalence`, `c5_scoped`, `c5_workflow`, `c5_recovered_artifacts`). All JSON outputs use UTF-8, `sort_keys=True`, `ensure_ascii=True`, and a trailing newline. When `--output FILE` is given, it is written atomically via a temp file in the destination directory only after computation succeeds; on exit `2`, no `--output` file is created or left behind. Every subcommand accepts optional `--repo-root PATH` (default: repository root) and `--main-ref REF` (default: `origin/main`).

### 1. CLI subcommands and exit codes

#### PR 1 subcommands

```bash
python3 tests/Parchwell.Verifier.Tests/Mutation/c5_publication.py fingerprint \
  --commit SHA [--main-ref REF] [--repo-root DIR] [--output FILE]

python3 tests/Parchwell.Verifier.Tests/Mutation/c5_publication.py compare-inputs \
  --left-commit SHA --right-commit SHA [--main-ref REF] [--repo-root DIR] [--output FILE]
```

Exit codes for `fingerprint`:
- `0`: valid commit on permitted `main` ancestry; complete publication-grade input fingerprint emitted.
- `2`: error (invalid commit format, unknown commit, commit not an ancestor of `--main-ref`, missing or invalid mutation input, unsupported project/build structure, inconsistent target/config/matrix declarations, or I/O error). Prints `c5_publication: <failure_name>: <detail>` to stderr and writes no `--output` file.

Exit codes for `compare-inputs`:
- `0`: both commits valid on permitted `main` ancestry and publication-grade mutation inputs are identical (`"equivalent": true`).
- `1`: both commits valid on permitted `main` ancestry and at least one publication-grade mutation input differs (`"equivalent": false`).
- `2`: error (same fail-closed conditions as `fingerprint`, including missing history or unsupported project/build structure). Writes no `--output` file.

#### PR 2 subcommands

```bash
python3 tests/Parchwell.Verifier.Tests/Mutation/c5_publication.py verify-evidence \
  --record FILE [--history FILE] [--findings FILE] [--candidate FILE] \
  [--main-ref REF] [--repo-root DIR] [--now UTC_ISO] [--output FILE]

python3 tests/Parchwell.Verifier.Tests/Mutation/c5_publication.py coverage-status \
  --head-commit SHA --history FILE [--main-ref REF] [--repo-root DIR] \
  [--now UTC_ISO] [--output FILE]

python3 tests/Parchwell.Verifier.Tests/Mutation/c5_publication.py check-dispatch \
  --head-commit SHA --suite fast|full [--targets TARGETS] [--baseline-run-id INT] \
  [--history FILE | --repository OWNER/REPO] [--main-ref REF] [--repo-root DIR] \
  [--now UTC_ISO] [--output FILE]
```

Exit codes for `verify-evidence`:
- `0`: `"eligible": true` (all publication checks passed).
- `1`: `"eligible": false` (one or more named blocking reasons).
- `2`: operational/input/git/JSON error (`status: "error"`). Writes no `--output` file.

Exit codes for `coverage-status`:
- `0`: `"status": "covered"` (no additional mutation campaign required for `--head-commit`).
- `1`: `"status": "coverage_required"` (at least one mutation campaign or periodic full sweep is required; output states exact `required_tier`, `required_targets`, and `changed_inputs`).
- `2`: operational/input/history/git error (fail closed). Writes no `--output` file.

Exit codes for `check-dispatch`:
- `0`: `"action"` is `"dispatch_required"` (no equivalent completed or in-flight campaign exists; caller may dispatch only with applicable authorization), `"reuse_completed"`, or `"reuse_in_flight"`. (Callers read `"action"` directly; exit `0` means a deterministic decision was produced.)
- `1`: `"action": "blocked"` (ineligible scoped dispatch, invalid/unverified baseline, retry cap reached, missing required authorization marker, or newer failed campaign blocking reuse without retry decision).
- `2`: operational, GitHub API, incomplete paging, or git error (`reason: "api_unavailable_or_incomplete"` or failure name; fail closed, never recommends dispatch). Writes no `--output` file.

### 2. Publication-grade mutation input set (PR 1)

For any immutable 40-lowercase-hex Git commit `C` that is an ancestor of `--main-ref`, `fingerprint(C)` computes:

1. **Permitted ancestry check**: resolve `C^{commit}` and `main_ref^{commit}`; verify `git merge-base --is-ancestor C main_ref` exits `0`.
2. **Literal runner declarations at `C`**: parse `C:tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py` with Python `ast.parse` (never executing historical code) to extract top-level literal assignments `TARGETS` and `PRIMARY_CUTS`, rejecting duplicate assignments, rebinding/deletion anywhere in the module, duplicate dictionary keys, non-literal values, invalid target tuples, empty `TARGETS`, duplicate target paths, or invalid cuts.
3. **Reuse existing input discovery**: call `c5_runtime.input_maps(C, declared_targets=TARGETS)` (reusing `c5_runtime.project_closure`, build-file XML validation, lockfile/profile/fixture/scenario/excluded-test discovery, and target source discovery without duplicating it).
4. **Un-normalized raw SHA-256 replacement**: replace normalized hashes in `shared_inputs` with exact raw blob SHA-256 at `C` for:
   - `tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py`
   - `.github/workflows/verifier-c5-mutation.yml`
   - `tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py`
5. **Separately protected publication inputs (raw blob SHA-256 at `C`, all five required present)**:
   - `tests/Parchwell.Verifier.Tests/Mutation/c5-fast-suite-excluded.json` (also validated via `c5_equivalence.read_excluded` rules: strict JSON array of sorted, unique, non-empty strings containing no `(`)
   - `tests/Parchwell.Verifier.Tests/Mutation/c5_equivalence.py`
   - `tests/Parchwell.Verifier.Tests/Mutation/c5_recovered_artifacts.py`
   - `tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py`
   - `.github/workflows/verifier-c5-mutation-scoped.yml`
   Absence of any required file at `C` fails closed with exit `2` (`missing_publication_input`). All five files are verified present at `515cf9ee843bdd7fc3b23750e489a1d147800f39` and at every historical December 2026 commit used in the regression tests (`2ac3be69`, `ac5ce646`, `93b8c55b`, `9e5385d5`, `6d79aa6a`, `9d5e9d05`).
6. **Cross-consistency checks at `C`** (fail closed on mismatch):
   - `stryker-c5-config.json` parses as strict JSON with `stryker-config.mutate == [path for path, _ in TARGETS.values()]` and `thresholds.break >= 60`.
   - `c5_runtime.workflow_matrix(blob(C, '.github/workflows/verifier-c5-mutation.yml'))` parses cleanly, has `1 <= len(matrix) <= 256`, every matrix target is in `{path for path, _ in TARGETS.values()}`, and every declared target in `TARGETS` is covered by at least one matrix shard.
   - `c5_workflow.build_parts(TARGETS, PRIMARY_CUTS)` succeeds without error (rejecting singleton splits).
7. **Canonical fingerprint**:
   - `input_fingerprint_sha256` is the SHA-256 hex digest of canonical JSON (`sort_keys=True, ensure_ascii=True, separators=(',', ':')`) of:
     ```json
     {
       "declared_targets": {"<key>": ["<rel_path>", 1]},
       "primary_cuts": {"<key>": [1040]},
       "publication_inputs": {"<path>": "<raw_sha256>"},
       "schema": 1,
       "shared_inputs": {"<path>": "<raw_sha256>"},
       "target_sources": {"<rel_path>": "<raw_sha256>"},
       "workflow_matrix": {"<shard>": "<rel_path>"}
     }
     ```
   - `c5-runtime-qualification.json` and files under `tests/Parchwell.Verifier.Tests/Mutation/layout/` are NOT part of `shared_inputs` or `publication_inputs` (they do not execute in mutation campaigns and do not affect mutation outcomes).

### 3. JSON output schemas

#### `fingerprint` output (`schema: 1`)

```json
{
  "commit": "<40 hex>",
  "declared_targets": {"<key>": ["<rel_path>", 1]},
  "excluded_list_sha256": "<64 hex>",
  "input_fingerprint_sha256": "<64 hex>",
  "main_ref": "<resolved 40 hex>",
  "primary_cuts": {"<key>": [1040]},
  "publication_inputs": {"<path>": "<64 hex>"},
  "schema": 1,
  "shared_inputs": {"<path>": "<64 hex>"},
  "target_sources": {"<rel_path>": "<64 hex>"},
  "workflow_matrix": {"<shard>": "<rel_path>"}
}
```

#### `compare-inputs` output (`schema: 1`)

```json
{
  "differences": {
    "declared_targets": {"added": [], "changed": [], "removed": []},
    "primary_cuts": {"added": [], "changed": [], "removed": []},
    "publication_inputs": {"added": [], "changed": [], "removed": []},
    "shared_inputs": {"added": [], "changed": [], "removed": []},
    "target_sources": {"added": [], "changed": [], "removed": []},
    "workflow_matrix": {"added": [], "changed": [], "removed": []}
  },
  "equivalent": true,
  "left_commit": "<40 hex>",
  "left_fingerprint_sha256": "<64 hex>",
  "main_ref": "<resolved 40 hex>",
  "right_commit": "<40 hex>",
  "right_fingerprint_sha256": "<64 hex>",
  "runtime_maps_equal": true,
  "schema": 1
}
```

Note: `"runtime_maps_equal"` compares `c5_runtime.input_maps(left, left_targets)` with `c5_runtime.input_maps(right, right_targets)` solely as a diagnostic field; `"equivalent"` is `true` ONLY when `left_fingerprint_sha256 == right_fingerprint_sha256` and every difference list in `"differences"` is empty.

#### Durable mutation evidence record input schema (`--record`, `schema: 1`, PR 2)

```json
{
  "schema": 1,
  "repository": "collaborationwithothers/eventhubs-kafka-dotnet",
  "experiment": {
    "workflow_run_id": 52611712237,
    "run_attempt": 1,
    "source_commit": "<40 hex>",
    "verifier_image_digest": "sha256:<64 hex>",
    "scenario_definition": {"path": "scenarios/<ID>/scenario.yaml", "sha256": "<64 hex>"},
    "expected_outcome": {"path": "scenarios/<ID>/expected.yaml", "sha256": "<64 hex>"},
    "rebased_verdict_head": "<optional 40 hex>"
  },
  "acceptance_campaign": {
    "workflow_path": ".github/workflows/verifier-c5-mutation.yml",
    "run_id": 52617743327,
    "run_attempt": 1,
    "commit": "<40 hex>",
    "suite": "fast",
    "summary_path": "<path to summary.json>",
    "summary_sha256": "<64 hex>",
    "summary_artifact": {"id": 1, "name": "c5-summary-...", "digest": "sha256:<64 hex>", "expired": false, "durable_retained": false},
    "campaign_path": "<path to campaign.json>",
    "campaign_sha256": "<64 hex>",
    "shard_artifacts": [
      {"shard": "<shard>", "name": "c5-mutation-<run_id>-<origin_attempt>-<shard>", "digest": "sha256:<64 hex>", "expired": false, "has_mutation_report": true}
    ],
    "baseline_campaign": null
  },
  "full_suite_campaign": {
    "workflow_path": ".github/workflows/verifier-c5-mutation.yml",
    "run_id": 52569151756,
    "run_attempt": 1,
    "commit": "<40 hex>",
    "suite": "full",
    "summary_path": "<path to summary.json>",
    "summary_sha256": "<64 hex>",
    "summary_artifact": {"id": 2, "name": "c5-summary-...", "digest": "sha256:<64 hex>", "expired": false, "durable_retained": false},
    "campaign_path": "<path to campaign.json>",
    "campaign_sha256": "<64 hex>",
    "shard_artifacts": [
      {"shard": "<shard>", "name": "c5-mutation-<run_id>-<origin_attempt>-<shard>", "digest": "sha256:<64 hex>", "expired": false, "has_mutation_report": true}
    ]
  },
  "equivalence_proof": {
    "prove_path": "<path to prove.json>",
    "prove_sha256": "<64 hex>",
    "excluded_list_sha256": "<64 hex>",
    "source": "<issue comment URL or durable receipt path>"
  },
  "approvals": []
}
```

When `acceptance_campaign.workflow_path == ".github/workflows/verifier-c5-mutation-scoped.yml"`, `baseline_campaign` is a non-null object containing `run_id`, `run_attempt`, `commit`, `completed_at`, `summary_path`, `summary_sha256`, `summary_artifact`, `campaign_path`, and `campaign_sha256` of the verified full `verifier-c5-mutation.yml` baseline on an ancestor commit of `acceptance_campaign.commit`.

Retention and expiration contract (D9):
- For live publication assembly (`durable_retained: false`), every referenced summary and shard artifact MUST report `expired: false`, a valid `sha256:<64 hex>` digest, and a readable local file whose SHA-256 matches the pinned digest. Any `expired: true`, missing file, or digest mismatch fails closed with `evidence_expired_or_unavailable` or `artifact_digest_mismatch`.
- For post-publication durable verification (`durable_retained: true`), an expired Actions artifact (`expired: true`) is accepted ONLY when `summary_path`, `campaign_path`, and `prove_path` all exist locally as durable committed/archived files matching their pinned `summary_sha256`, `campaign_sha256`, and `prove_sha256` AND `experiment.rebased_verdict_head` or `approvals` records the durable retention receipt; missing local durable files still fail closed with `evidence_expired_or_unavailable`.

#### `verify-evidence` output (`schema: 1`)

```json
{
  "acceptance_commit": "<40 hex>",
  "acceptance_fingerprint_sha256": "<64 hex>",
  "blocking_reasons": [],
  "eligible": true,
  "experiment_commit": "<40 hex>",
  "experiment_fingerprint_sha256": "<64 hex>",
  "full_suite_commit": "<40 hex>",
  "full_suite_fingerprint_sha256": "<64 hex>",
  "known_limitations": [
    "Timeout and RuntimeError identities are outside c5_equivalence.py prove.",
    "Kept-test order independence is an accepted assumption (issue #602 decision 7224014847 point 2)."
  ],
  "schema": 1,
  "scoped_provenance": null,
  "timeout_identities": []
}
```

#### `coverage-status` output (`schema: 1`)

```json
{
  "changed_inputs": [],
  "covering_campaign": {
    "commit": "<40 hex>",
    "run_attempt": 1,
    "run_id": 52617743327,
    "suite": "fast",
    "workflow_path": ".github/workflows/verifier-c5-mutation.yml"
  },
  "head_commit": "<40 hex>",
  "head_fingerprint_sha256": "<64 hex>",
  "periodic_full_sweep_due": false,
  "publication_full_proof_required": false,
  "reasons": [],
  "required_targets": [],
  "required_tier": "none",
  "schema": 1,
  "status": "covered"
}
```

#### `check-dispatch` output (`schema: 1`)

```json
{
  "action": "reuse_in_flight",
  "blocking_reasons": [],
  "head_commit": "<40 hex>",
  "head_fingerprint_sha256": "<64 hex>",
  "matching_run": {
    "commit": "<40 hex>",
    "run_attempt": 1,
    "run_id": 53161229687,
    "status": "in_progress",
    "suite": "fast",
    "workflow_path": ".github/workflows/verifier-c5-mutation.yml"
  },
  "retry_accounting": {
    "completed_attempts": 0,
    "failed_or_cancelled_runs": 0,
    "max_attempts": 5,
    "remaining_retries_for_latest_run": 5
  },
  "schema": 1,
  "suite": "fast"
}
```

### 4. Closed list of failure and blocking reason names

Fatal error names (exit `2`, stderr `c5_publication: <name>: <detail>`):
- `invalid_commit`
- `commit_not_on_main`
- `missing_history`
- `missing_publication_input`
- `invalid_runner_declaration`
- `unsupported_project_structure`
- `inconsistent_mutation_contract`
- `invalid_json`
- `invalid_excluded_list`
- `api_unavailable_or_incomplete`
- `io_error`

Blocking reason names for `verify-evidence` / `coverage-status` / `check-dispatch` (exit `1`):
- `experiment_provenance_missing`
- `experiment_provenance_mismatch`
- `inputs_not_equivalent`
- `campaign_incomplete`
- `campaign_threshold_failed`
- `campaign_identity_mismatch`
- `manifest_invalid`
- `shard_evidence_incomplete`
- `artifact_digest_mismatch`
- `evidence_expired_or_unavailable`
- `equivalence_proof_invalid`
- `equivalence_lost_kills`
- `excluded_list_mismatch`
- `scoped_full_proof_disallowed`
- `scoped_baseline_invalid`
- `scoped_guard_failed`
- `scoped_target_uncovered`
- `periodic_full_sweep_due`
- `newer_applicable_campaign_failed`
- `open_verifier_finding`
- `retry_cap_exceeded`
- `unauthorized_retry`

### 5. Exact policy wording for PR 3

1. **`docs/agents/factory-scenarios.md` (`## Evidence pack`, line 20)**:
   Amend the end of the mutation acceptance paragraph (preserving all two-tier scoped/full eligibility rules, weekly full-sweep rule, 60% threshold, and full-suite equivalence proof) to adopt the standing rule:
   - Mutation campaigns qualify the exact publication-grade mutation inputs they measured, verified across distinct immutable `main` commits by `tests/Parchwell.Verifier.Tests/Mutation/c5_publication.py compare-inputs` (which reuses `c5_runtime.py` input discovery and separately covers raw runner, workflow matrix, exclusion list, campaign, projection, recovery, scoped, and equivalence-proof files).
   - A scientific evidence pack binds its mutation acceptance and full-suite equivalence evidence to the experiment's immutable `source_commit`, `workflow_run_id`, `run_attempt`, and `verifier_image_digest`, validated by `tests/Parchwell.Verifier.Tests/Mutation/c5_publication.py verify-evidence`.
   - Subsequent merges to `main`, including merges that change mutation inputs, do not invalidate independently qualified historical evidence solely because `main` advanced, and a verdict pull request rebased onto newer `main` retains the experiment's actual `source_commit` and measurement identities.
   - A later `main` commit that modifies any mutation input requires its own applicable mutation coverage (`tests/Parchwell.Verifier.Tests/Mutation/c5_publication.py coverage-status`) before any scientific experiment executed at or after that commit may rely on mutation acceptance.
   - Publication remains blocked whenever inputs differ, verifier image provenance is missing or mismatched, a required campaign or shard artifact is missing, expired without durable verified retention, failed, or incomplete, the 60% break threshold or full-suite equivalence proof fails, the exclusion list changed without a fresh proof, a newer completed campaign applicable to the same input fingerprint failed or was incomplete (no selecting an older passing campaign over a newer failure), or a credible later finding affects the experiment's verifier (triggering reassessment and escalation to Hari).
   - Control sessions and plans do not hold otherwise eligible merges or monitor the merge queue solely to preserve mutation campaign or publication continuity.
2. **`docs/agents/factory-control.md` (`## Control session`, after `**Separate smoke and science.**`, line 77)**:
   Add a `**Mutation campaigns.**` paragraph (owner of the rule remains `docs/agents/factory-scenarios.md` "Evidence pack", which this paragraph cites):
   - Never hold otherwise eligible merges or monitor the merge queue solely to preserve mutation campaign or publication continuity (`docs/agents/factory-scenarios.md` "Evidence pack").
   - Before dispatching `verifier-c5-mutation.yml` or `verifier-c5-mutation-scoped.yml` on `main`, run `tests/Parchwell.Verifier.Tests/Mutation/c5_publication.py check-dispatch` against live `main` campaign history so concurrent control sessions reuse an equivalent completed or in-flight campaign, respect retry and authorization caps, and fail closed on unavailable history.
   - Bind each verdict's mutation evidence to the scientific experiment's immutable `source_commit` and `verifier_image_digest` using `c5_publication.py verify-evidence`; assess later `main` changes separately with `c5_publication.py coverage-status`.
3. **`docs/operations/verifier-mutation.md` (`### Full-suite check before publication`, lines 892-905)**:
   - Update step 1 to remove the requirement that fast and full campaigns share the exact same commit SHA and remove the blanket merge-hold assumption: allow different `main` commits when `c5_publication.py compare-inputs` returns `equivalent: true`, and require `c5_publication.py check-dispatch` before dispatching so concurrent sessions do not duplicate an active or completed equivalent campaign.
   - Add a `### Publication-grade equivalence and experiment-bound evidence` subsection documenting `c5_publication.py` (`fingerprint`, `compare-inputs`, `verify-evidence`, `coverage-status`, `check-dispatch`), durable retention across the 90-day GitHub Actions artifact retention window, and the Phase 3 evaluation explaining why separate `fast` and `full` dispatches are retained.
4. **`docs/engineering/startup-budgets.md`**:
   - Update the three `control-session` cell `budget` integers (`claude-code`, `codex`, `antigravity`) to the exact values printed by `python3 -I scripts/startup-bytes.py measure`. No `reads` entry is removed or changed.

## Requirements

### PR 1: `mutation-input-equivalence`

- **R1 (Immutable `main` commit validation)**: WHEN `fingerprint` or `compare-inputs` receives a commit that is not a 40-lowercase-hex SHA, does not resolve to a commit object, or is not an ancestor of `--main-ref` (or when `--main-ref` cannot be resolved or git history is shallow/missing for the commit), THEN it exits `2` with `invalid_commit`, `commit_not_on_main`, or `missing_history` and writes no output file.
- **R2 (Single-source input discovery reuse)**: WHEN `fingerprint` discovers shared project dependencies, verifier tests (including `Component/MutationExcluded/**/*.cs`), fixtures, scenario profiles, included `scenarios/*/scenario.yaml`, `docs/operations/a01-runtime-limits.json`, `.csproj`, `.props`, `.targets`, `NuGet.config`, `packages.lock.json`, `global.json`, `.config/dotnet-tools.json`, `xunit.runner.json`, and target sources at commit `C`, THEN it parses `TARGETS` and `PRIMARY_CUTS` from `C:tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py` via AST without executing historical code and delegates project closure and input discovery to `c5_runtime.input_maps(C, declared_targets=TARGETS)`.
- **R3 (Un-normalized publication-grade inputs)**: WHEN `fingerprint` hashes inputs at commit `C`, THEN it uses raw blob SHA-256 bytes (never `execution_runner`, `execution_workflow`, or `campaign_validator_is_reviewed` normalization) for `c5_workflow.py`, `.github/workflows/verifier-c5-mutation.yml`, and `c5_campaign.py`, and records raw blob SHA-256 bytes for `c5-fast-suite-excluded.json`, `c5_equivalence.py`, `c5_recovered_artifacts.py`, `c5_scoped.py`, and `.github/workflows/verifier-c5-mutation-scoped.yml`.
- **R4 (Contract cross-consistency)**: WHEN `stryker-c5-config.json` `mutate` differs from `TARGETS` paths, `thresholds.break < 60`, `verifier-c5-mutation.yml` matrix is empty, exceeds 256 shards, references an undeclared target, or omits a declared target, `build_parts(TARGETS, PRIMARY_CUTS)` fails, or `c5-fast-suite-excluded.json` fails `c5_equivalence.read_excluded` rules, THEN `fingerprint` exits `2` with `inconsistent_mutation_contract`, `invalid_runner_declaration`, `invalid_json`, or `invalid_excluded_list`.
- **R5 (Unsupported structure fail-closed)**: WHEN `c5_runtime.project_closure` or `c5_runtime.input_maps` raises `ValueError` or `ET.ParseError` (for example unsupported `.csproj` inclusion, namespaced build XML, missing referenced project, or missing target source), THEN `fingerprint` and `compare-inputs` exit `2` with `unsupported_project_structure` or `missing_publication_input`.
- **R6 (Deterministic comparison across intervening merges)**: WHEN `compare-inputs` compares two valid `main` commits `A` and `B`, THEN it returns exit `0` with `"equivalent": true` and empty difference lists if and only if all six sections (`shared_inputs`, `target_sources`, `publication_inputs`, `declared_targets`, `primary_cuts`, `workflow_matrix`) and `input_fingerprint_sha256` match identically; otherwise it returns exit `1` with `"equivalent": false` and exact sorted `added`, `changed`, and `removed` entries per section (detecting added, deleted, renamed, and retargeted inputs and reporting `equivalent: false` even when `runtime_maps_equal` is `true`).
- **R7 (Non-mutation merges ignored)**: WHEN commits `A` and `B` differ only in documentation, factory scripts/skills outside mutation inputs, Terraform/infrastructure, `results/`, `scenarios/*/expected.yaml`, `c5-runtime-qualification.json`, or `tests/Parchwell.Verifier.Tests/Mutation/layout/`, THEN `compare-inputs` exits `0` with `"equivalent": true`.

### PR 2: `mutation-evidence-binding`

- **R8 (Experiment provenance binding)**: WHEN `verify-evidence` validates an evidence record, THEN it requires non-empty valid `experiment.workflow_run_id` (positive int), `experiment.run_attempt` (positive int), `experiment.source_commit` (valid `main` ancestor commit), and `experiment.verifier_image_digest` (`sha256:<64 hex>`), and verifies `scenario_definition` and `expected_outcome` blobs at `experiment.source_commit` match their recorded SHA-256 digests; when `--candidate` is supplied, it also verifies candidate `source_commit == experiment.source_commit` and `image_digests.verifier == experiment.verifier_image_digest`; any missing or mismatched field adds `experiment_provenance_missing` or `experiment_provenance_mismatch` and fails with exit `1`.
- **R9 (Rebased verdict preservation)**: WHEN `experiment.rebased_verdict_head` is present, THEN `verify-evidence` verifies it is a valid `main` commit descending from `experiment.source_commit` and evaluates mutation equivalence against `experiment.source_commit` (NOT `rebased_verdict_head`), so later mutation-input merges between `experiment.source_commit` and `rebased_verdict_head` do not invalidate independently qualified historical evidence.
- **R10 (Input equivalence for both campaigns)**: WHEN `verify-evidence` validates `acceptance_campaign` and `full_suite_campaign`, THEN it runs `compare-inputs` between `experiment.source_commit` and `acceptance_campaign.commit` AND between `experiment.source_commit` and `full_suite_campaign.commit`; if either is not equivalent (even when mutation scores or `c5_runtime.input_maps` match), it adds `inputs_not_equivalent` and returns exit `1`.
- **R11 (Campaign completeness, threshold, manifest, and shard integrity)**: WHEN `verify-evidence` validates `acceptance_campaign` and `full_suite_campaign`, THEN for each campaign it checks: `repository`, `workflow_path`, `commit`, `run_id`, `run_attempt`, `suite` (`fast` for acceptance, `full` for full-suite); strict JSON `summary.json` matching `summary_sha256` with `commit == campaign.commit`, `run_id == str(campaign.run_id)`, `run_attempt == str(campaign.run_attempt)`, `suite == campaign.suite`, `measurement_complete is True`, `break_passed is True`, `incomplete_reasons == []`, `100 * numerator >= 60 * denominator`, `denominator > 0`, and `campaign_manifest_sha256 == campaign_sha256`; strict JSON `campaign.json` with `incomplete_reasons == []` validated via `c5_campaign.validate_manifest` (for full workflow) or scoped manifest rules (for scoped workflow) against the exact workflow matrix at that campaign's commit (preserving lost-shard schema 2 attempt origins and `attempt <= 5`); and exact shard artifact coverage with valid digests and `has_mutation_report: true`. Any failure or contradiction adds the exact corresponding blocking reason (`campaign_incomplete`, `campaign_threshold_failed`, `campaign_identity_mismatch`, `manifest_invalid`, `shard_evidence_incomplete`, `artifact_digest_mismatch`) and returns exit `1`.
- **R12 (Full-suite equivalence proof and exclusion binding)**: WHEN `verify-evidence` validates `equivalence_proof`, THEN it verifies: `full_suite_campaign.workflow_path == ".github/workflows/verifier-c5-mutation.yml"` and `suite == "full"` (rejecting any scoped campaign as full-suite proof with `scoped_full_proof_disallowed`); strict JSON `prove.json` matching `prove_sha256` with `schema == 1`, `status == "equivalent"`, `lost == []`, and `reports > 0` (rejecting non-empty `lost` with `equivalence_lost_kills` and malformed/non-equivalent proof with `equivalence_proof_invalid`); `excluded_list_sha256` equals both `full_suite_campaign`'s and `experiment.source_commit`'s committed `c5-fast-suite-excluded.json` SHA-256 (else `excluded_list_mismatch`); and copies `prove.json`'s `timeouts` list verbatim into `timeout_identities` for disclosure.
- **R13 (Artifact expiration and durable retention)**: WHEN an artifact reports `expired: true` or a required local evidence file is missing, THEN if `durable_retained` is not `true` (or if any pinned local `summary_path`, `campaign_path`, or `prove_path` is missing or fails SHA-256 verification), `verify-evidence` adds `evidence_expired_or_unavailable` and returns exit `1`.
- **R14 (Scoped acceptance provenance and guards)**: WHEN `acceptance_campaign.workflow_path == ".github/workflows/verifier-c5-mutation-scoped.yml"`, THEN `verify-evidence` requires `baseline_campaign` to be a passing complete full `verifier-c5-mutation.yml` run on a `main` ancestor commit of `acceptance_campaign.commit` with matching `suite`, runs `c5_scoped.verify_scoped_guards` between `baseline_campaign.commit` and `acceptance_campaign.commit` against `selected_targets` and `baseline_targets` (rejecting ineligible guarded changes with `scoped_guard_failed` and uncovered changed/added targets with `scoped_target_uncovered`), verifies `summary.json` `scope == "targets"` and baseline binding (`scoped_baseline_invalid`), and verifies the baseline or latest passing full campaign is at most 7 days (`604800` seconds) before the scoped campaign timestamp (else `periodic_full_sweep_due`).
- **R15 (Anti-cherry-picking / latest applicable campaign)**: WHEN `--history` is supplied to `verify-evidence`, THEN for both `fast` (acceptance) and `full` (full-suite) suites it filters completed `main` runs whose `commit` has `input_fingerprint_sha256 == experiment_fingerprint_sha256` and orders them deterministically by `(completed_at_utc, run_id, run_attempt)` (an empty filtered list adds no failure; a malformed history entry exits `2` with `invalid_json`). If the latest completed run in that order is NOT passing and complete (`conclusion != "success"` or `measurement_complete is not True` or `break_passed is not True`), THEN `verify-evidence` adds `newer_applicable_campaign_failed` and returns exit `1`.
- **R16 (Later-finding invalidation vs isolation)**: WHEN `--findings` is supplied to `verify-evidence`, THEN every finding record must be a strict JSON object with string `id`, `status` in `("open", "resolved")`, and non-empty `summary` (else fail closed with exit `2`, `invalid_json`). For every finding with `status == "open"`, if it names `experiment.source_commit` in `affected_commits`, matches `experiment_fingerprint_sha256` in `affected_fingerprints`, or names any path in `affected_paths` whose blob SHA-256 at `experiment.source_commit` matches `affected_path_sha256` (or when `affected_path_sha256` is omitted, any path present in `experiment`'s `shared_inputs`, `target_sources`, or `publication_inputs`), THEN `verify-evidence` adds `open_verifier_finding` and returns exit `1`. Findings whose `affected_commits`, `affected_fingerprints`, and `affected_paths` affect only a different implementation (such as a later commit or a path hash not present at `experiment.source_commit`) do not block eligibility.
- **R17 (Current development coverage separation)**: WHEN `coverage-status` inspects `--head-commit` against `--history`, THEN it checks whether the latest completed applicable campaign on `main` covers `--head-commit`'s `input_fingerprint_sha256`:
  - If an existing passing complete campaign matches `--head-commit`'s `input_fingerprint_sha256` (with no newer failed/incomplete campaign for that fingerprint and no overdue weekly full sweep after scoped runs), it exits `0` with `status: "covered"`, `required_tier: "none"`, `changed_inputs: []`.
  - If `--head-commit` differs in mutation inputs from the latest passing full baseline (or `--history` has no passing covering campaign), it exits `1` with `status: "coverage_required"`, lists exact `changed_inputs` (or `"no_covering_campaign"` in `reasons` when no baseline exists), runs `c5_scoped.verify_scoped_guards` logic to classify `required_tier` as `"scoped"` (listing exact `required_targets`) when a verified full baseline exists, all scoped guards pass, and periodic full sweep is not overdue, or `"full"` otherwise, and sets `publication_full_proof_required: true` whenever no passing full-suite campaign with valid equivalence proof matches `--head-commit`'s fingerprint.
- **R18 (Duplicate-dispatch prevention, retry accounting, and API fail-closed)**: WHEN `check-dispatch` evaluates a planned dispatch for `--head-commit` and `--suite` against `--history` or live GitHub REST API (`--repository`, using `c5_scoped.make_transport` and `c5_scoped.github_get_json` with explicit `per_page=100&page=N` paging, never `--paginate`), THEN:
  - If GitHub API fails, returns malformed JSON, or truncates paging, it exits `2` with `api_unavailable_or_incomplete`.
  - Coverage dominance: a full `verifier-c5-mutation.yml` run covers both full and scoped requests of the same `suite` and `input_fingerprint_sha256`; a `verifier-c5-mutation-scoped.yml` run covers only a scoped `--suite fast` request whose `--targets` are a subset of the run's `selected_targets` with a verified baseline, and NEVER covers a full request or `--suite full`.
  - If an active (`queued`, `in_progress`, `waiting`, `requested`, `pending`) `main` run covers the request under the dominance rule above, it selects the newest active matching run by `(created_at_utc, run_id, run_attempt)` and exits `0` with `action: "reuse_in_flight"` and `matching_run`.
  - Else if the latest completed applicable `main` run covering the request passes (`conclusion == "success"`, `measurement_complete is True`, `break_passed is True`), it exits `0` with `action: "reuse_completed"` and `matching_run`.
  - Else if the latest applicable run for `head_fingerprint_sha256` and `suite` failed, was cancelled, or was incomplete, it accurately populates `retry_accounting` (`completed_attempts`, `failed_or_cancelled_runs`, `max_attempts: 5`, `remaining_retries_for_latest_run`) and exits `1` with `action: "blocked"` and `retry_cap_exceeded` (when `run_attempt >= 5`) or `unauthorized_retry` (never automatically converting a failed/cancelled/incomplete campaign into an unrestricted retry).
  - Else for a scoped request whose guards fail or baseline is invalid, it exits `1` with `action: "blocked"` and `scoped_guard_failed` / `scoped_baseline_invalid`.
  - Else it exits `0` with `action: "dispatch_required"`.

### PR 3: `mutation-continuity-policy`

- **R19 (Evidence-pack policy amendment)**: WHEN `docs/agents/factory-scenarios.md` `## Evidence pack` is updated, THEN it states the standing rule once (automatic cross-commit input equivalence via `c5_publication.py`, experiment-revision binding for historical publications, independent current-development coverage, latest-applicable-campaign and later-finding invalidation, fail-closed expiration / durable retention, preservation of 60% thresholds, equivalence proofs, scoped guardrails, weekly full sweeps, and budgets, and prohibition on mutation-related merge freezes).
- **R20 (Control-session procedure update)**: WHEN `docs/agents/factory-control.md` is updated, THEN it adds `**Mutation campaigns.**` citing `docs/agents/factory-scenarios.md` "Evidence pack" and `c5_publication.py check-dispatch` / `verify-evidence` / `coverage-status`, without deleting any existing rule text.
- **R21 (Runbook update)**: WHEN `docs/operations/verifier-mutation.md` is updated, THEN `### Full-suite check before publication` replaces the same-commit / single-active-campaign merge-hold assumption with `c5_publication.py` equivalence and duplicate-dispatch checks, documents all five `c5_publication.py` subcommands and durable retention, and records the Phase 3 combined-dispatch evaluation.
- **R22 (Startup read budgets remeasurement)**: WHEN `docs/agents/factory-control.md` changes in PR 3, THEN `docs/engineering/startup-budgets.md` updates the three `control-session` cell budgets to the exact values measured by `python3 -I scripts/startup-bytes.py measure`, so `python3 -I scripts/startup-bytes.py check --rev HEAD` exits `0`.

## Invariants and safety rules

1. **No workflow, Azure, or budget weakening**: No workflow file under `.github/workflows/` changes; hard safety rules 1-12 in `AGENTS.md` remain intact; dispatch remains `main`-only; mutation thresholds (`break: 60`), `c5-fast-suite-excluded.json`, `c5_equivalence.py`, `c5_campaign.py`, `c5_scoped.py`, and `MAX_ATTEMPTS = 5` remain unchanged.
2. **Fail closed everywhere**: Unknown commits, non-`main` commits, shallow history, unsupported `.csproj`/build XML, duplicate JSON keys, missing or expired artifacts without verified durable retention, mismatched digests, API errors, truncated paging, or ambiguous applicability NEVER produce `equivalent: true`, `eligible: true`, `status: "covered"`, or `action: "dispatch_required"`.
3. **No execution of historical code**: Inspecting historical commits reads Git blobs only (`git show` / `git ls-tree` / `git cat-file`) and parses literal declarations with `ast.parse` / `ast.literal_eval`. It never checks out historical commits or imports/executes historical Python modules.
4. **No secret or network side effects in offline modes**: `fingerprint`, `compare-inputs`, `verify-evidence`, `coverage-status`, and `check-dispatch --history` make zero network calls and write nothing except `--output` when requested. `check-dispatch --repository` performs read-only GitHub REST GET calls with explicit `per_page=100&page=N` pagination (never `gh api --paginate`) and never dispatches any workflow.
5. **Standing existing-test fixture rule** (per `plan-pr` Plan rule 2, modelled on [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2): PR 1 and PR 2 add a new module and new test file and must not modify, weaken, delete, or skip any existing test or fixture. If any check added or tightened in this plan ever rejects an existing test fixture in a later revision or PR, the implementer does exactly one of: (a) changes the fixture so it passes the new checks while keeping every assertion and the boundary the test exercises; or (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. Never remove a case, loosen an assertion, or change a check; list each such change with the forcing check in PR implementation notes for cold review and Codex review.
6. **Applicable ADR reconciliation** (every ADR reported by `scripts/adr-reading.py` for the planned `change` paths at `515cf9ee843bdd7fc3b23750e489a1d147800f39`):
   - `ADR-001`, `ADR-002`, `ADR-003`, `ADR-004`, `ADR-005`, `ADR-006`, `ADR-007`, `ADR-010`, `ADR-011`, `ADR-012`, `ADR-013`, `ADR-015`, `ADR-016`, `ADR-017`, `ADR-021`, `ADR-022`, `ADR-024`: unchanged by this plan; no Kafka client setting, topic, Terraform module, worker host, verifier judgement rule, or scenario-specific rule is altered, and `c5_publication.py` treats all verifier targets and scenario inputs covered by those ADRs as protected mutation inputs.
   - `ADR-014`: preserved; `scenarios/*/expected.yaml` remains protected and assessment-only, and `verify-evidence` binds each experiment's `expected.yaml` SHA-256 at `experiment.source_commit`.
   - `ADR-018`: preserved; cross-vendor Codex review and Hari-only protection for H2 governance docs in PR 3 remain enforced.
   - `ADR-019`: preserved; the verifier remains the sole judge of live run evidence, and `c5_publication.py` verifies mutation qualification of the verifier rather than changing verifier judgement checks (noting ADR-019's existing D01/D03 exception stays unchanged).
   - `ADR-020`: preserved; durable evidence retention aligns with ADR-020's 90-day public artifact retention and persistent archive rules without modifying infrastructure workflows.
   - `ADR-023`: preserved and aligned with #1154; Azure workflow dispatch authorization and `main`-only execution remain independent of mutation campaign eligibility, and both #1154 and #1155 identify scientific runs by immutable `source_commit` and `verifier_image_digest`.

## Test map

All automated tests live in `tests/Parchwell.Verifier.Tests/Mutation/test_c5_publication.py`, discovered and run by `scripts/run-mutation-tests.py --start-dir tests/Parchwell.Verifier.Tests/Mutation --pattern 'test_c5_*.py'`. Synthetic campaign fixtures are explicitly tagged `"synthetic": true` in test helpers (AGENTS.md hard safety rule 11).

### PR 1 tests (`test_c5_publication.py`, Part 1)

| Test method | Req / Issue ID | Inputs & boundaries | Literal expected values | Wrong implementation rejected |
|---|---|---|---|---|
| `test_unrelated_doc_tooling_and_infra_merges_are_equivalent` | R6, R7 / A1, A2, A3, B1 | Synthetic git repo on `main`: commit A baseline; commit B edits `README.md`; commit C edits `scripts/helper.py`; commit D edits `infra/ephemeral/main.tf`; commit E edits `c5-runtime-qualification.json` and `tests/Parchwell.Verifier.Tests/Mutation/layout/999_tmp.py`. | `compare-inputs` exits `0`, `equivalent == True`, all 6 `differences` buckets empty for `(A,B)`, `(A,C)`, `(A,D)`, `(A,E)` and multi-hop `(A,E)` (A6). | Rejects an implementation that compares raw `git rev-parse` commit SHAs or tree hashes instead of mutation inputs. |
| `test_verifier_target_and_shared_dependency_changes_detected` | R2, R6 / A4, B2, B3 | Synthetic git repo: commit B edits a C5 target `.cs` file; commit C edits a shared `src/Parchwell.Kafka/*.cs` file; commit D edits a non-target `src/Parchwell.Verifier/*.cs` file. | Each pair `(A,B)`, `(A,C)`, `(A,D)` exits `1`, `equivalent == False`, exact changed path in `target_sources.changed` (B) or `shared_inputs.changed` (C, D). | Rejects an implementation that hashes only C5 targets and omits `Parchwell.Kafka` or non-target verifier sources. |
| `test_verifier_test_fixture_and_profile_changes_detected` | R2, R6 / B4, B5 | Synthetic git repo: separate commits editing a verifier unit test `.cs`, a `Component/MutationExcluded/*.cs` file, a `tests/fixtures/verifier-v1/` file, `scenarios/profiles/a01.yaml`, an included `scenarios/*/scenario.yaml`, and `docs/operations/a01-runtime-limits.json`. | Each exits `1`, `equivalent == False`, exact path in `shared_inputs.changed`. | Rejects an implementation that drops `Component/MutationExcluded/` or omits fixture/profile files. |
| `test_build_lockfile_sdk_and_project_reference_changes_detected` | R2, R6 / B6 | Synthetic git repo: separate commits editing `packages.lock.json`, `Directory.Build.props`, `Directory.Packages.props`, `global.json`, `.config/dotnet-tools.json`, `NuGet.config`, and adding a `ProjectReference` in `Parchwell.Verifier.csproj`. | Each exits `1`, `equivalent == False`, exact modified/added paths listed in `shared_inputs`. | Rejects an implementation that hashes only `.cs` files and ignores build/SDK/lockfile inputs. |
| `test_publication_protected_inputs_detected_even_when_runtime_maps_equal` | R3, R6 / B7, B8, B12 | Synthetic git repo: separate commits editing (1) `c5-fast-suite-excluded.json`, (2) `c5_equivalence.py`, (3) `c5_scoped.py`, (4) `.github/workflows/verifier-c5-mutation-scoped.yml`, (5) `PRIMARY_CUTS` in `c5_workflow.py`, (6) matrix row order/shard in `.github/workflows/verifier-c5-mutation.yml`, (7) `stryker-c5-config.json` setting, (8) `xunit.runner.json`. | For (1)-(6): `runtime_maps_equal == True` AND `equivalent == False` (exit `1`), exact path/key in `publication_inputs.changed`, `primary_cuts.changed`, `workflow_matrix`, or `shared_inputs.changed`. For (7)-(8): `equivalent == False` (exit `1`). | Rejects an implementation that relies solely on `c5_runtime.input_maps()` (which normalizes `c5_workflow.py` and `verifier-c5-mutation.yml` and omits `c5-fast-suite-excluded.json` and `c5_equivalence.py`). |
| `test_added_deleted_renamed_and_retargeted_inputs_detected` | R2, R6 / B9 | Synthetic git repo: commit adds a new verifier `.cs` file; commit deletes a test `.cs` file; commit renames a shared `.cs` file with identical content; commit retargets a `TARGETS` key to a different path (updating `mutate` and matrix consistently). | Every case exits `1`, `equivalent == False`, with exact `added`, `removed`, or `changed` entries in `shared_inputs`/`declared_targets`/`target_sources`. | Rejects an implementation that hashes only concatenated blob contents without file paths or ignores deletions. |
| `test_missing_history_non_main_and_unsupported_project_fail_closed` | R1, R4, R5 / B10 | (1) Non-40-hex SHA; (2) nonexistent 40-hex SHA; (3) valid commit on a side branch not an ancestor of `--main-ref`; (4) `.csproj` with `<Import Project="x.props"/>`; (5) `stryker-c5-config.json` `mutate` missing a `TARGETS` entry; (6) `c5-fast-suite-excluded.json` unsorted or with `(`; (7) `c5_workflow.py` missing `TARGETS`. | Every case exits `2`, writes no `--output` file, stderr starts with `c5_publication: ` and the exact error name (`invalid_commit`, `missing_history`, `commit_not_on_main`, `unsupported_project_structure`, `inconsistent_mutation_contract`, `invalid_excluded_list`, `invalid_runner_declaration`). | Rejects an implementation that catches exceptions and falls back to `equivalent: True` or ignores branch ancestry. |
| `test_historical_equivalence_and_negative_cases_from_real_git_history` | R6, R7 / G1, G4 | Real commits in this repository (ancestor of `515cf9ee843bdd7fc3b23750e489a1d147800f39`): K04 run `2ac3be69773487fec0fe02e56945d94a925bd5b4` vs fast `ac5ce646f6de2e94b1922efc3482b472e637faf2`; H02 fast `9e5385d5351d2aa83394f6385e135918e1e386ca` vs full `6d79aa6ab4f5f866a8b6cc3d7a475ea64f9b226a`; H02 run `93b8c55b5cd6c112825aefeb7e91d738193b9215` vs fast `9e5385d5351d2aa83394f6385e135918e1e386ca`; negative case H02 run `93b8c55b5cd6c112825aefeb7e91d738193b9215` vs PR #1126 merge `9d5e9d05e157f3a218fff77e6269bb332e0bdc94`. | First three pairs exit `0` with `equivalent == True`; H02 vs PR #1126 exits `1` with `equivalent == False` and `shared_inputs.changed` containing `src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Handler.cs` and `src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Options.cs`. | Rejects an implementation whose parser fails on real repository history or fails to detect PR #1126's shared verifier changes. |

### PR 2 tests (`test_c5_publication.py`, Part 2)

| Test method | Req / Issue ID | Inputs & boundaries | Literal expected values | Wrong implementation rejected |
|---|---|---|---|---|
| `test_publication_remains_eligible_across_unrelated_and_verifier_merges` | R8, R9, R10 / C1, C2, C5, A5 | Synthetic repo: commit A has complete passing `fast` + `full` + `prove` + scientific experiment (`source_commit=A`, `verifier_image_digest=sha256:...`). Commit B adds docs; commit C modifies a verifier target. Verdict record has `experiment.source_commit=A` and `rebased_verdict_head=C`. Also test active full campaign running at A while C merges. | `verify-evidence` exits `0`, `eligible == True`, `experiment_commit == A`, `blocking_reasons == []`. | Rejects an implementation that compares mutation evidence against `rebased_verdict_head` (C) instead of `experiment.source_commit` (A). |
| `test_later_verifier_commit_cannot_claim_earlier_coverage` | R10, R17 / C3, C4, B11 | Synthetic repo: commit A has passing `fast` + `full` (score 80%); commit B modifies a verifier target (even with synthetic summary showing identical 80% score). (1) `verify-evidence` with `experiment.source_commit=B` citing A's campaigns; (2) `coverage-status --head-commit B`. | (1) Exits `1`, `eligible == False`, `inputs_not_equivalent` in `blocking_reasons`. (2) Exits `1`, `status == "coverage_required"`, `required_tier == "scoped"`, modified target in `required_targets`, `publication_full_proof_required == True`. | Rejects an implementation that accepts matching score (B11) or lets commit B inherit commit A's mutation evidence. |
| `test_candidate_provenance_and_revalidation_mismatch_blocked` | R8 / C6 | (1) Missing `verifier_image_digest`; (2) candidate JSON `image_digests.verifier` differs from record; (3) candidate JSON `source_commit` differs from record; (4) `expected.yaml` SHA-256 differs from blob at `experiment.source_commit`. | Each exits `1`, `eligible == False`, `experiment_provenance_missing` or `experiment_provenance_mismatch` in `blocking_reasons`. | Rejects an implementation that trusts the record's commit without verifying image digest, candidate binding, and scenario/expected blobs. |
| `test_later_finding_blocks_affected_verifier_and_preserves_unaffected` | R16 / C7 | (1) Open finding naming `experiment.source_commit` or a path hash present at A -> rejected; (2) open finding naming only commit C / path hash introduced at C (not present at A) -> allowed; (3) resolved finding on A -> allowed. | (1) Exits `1`, `open_verifier_finding` in `blocking_reasons`; (2) and (3) exit `0`, `eligible == True`. | Rejects an implementation that ignores `--findings` or blindly blocks all historical publications on any open finding. |
| `test_older_passing_campaign_cannot_hide_newer_failed_applicable_run` | R15 / C8 | `--history` has passing `fast` run 100 at A1, then failed (or incomplete) `fast` run 101 at A2 where `inputs(A1) == inputs(A2) == inputs(experiment)`. Record cites run 100. Also test boundary where run 102 later passes on A3 with equal inputs. | Without run 102: exits `1`, `newer_applicable_campaign_failed` in `blocking_reasons`. With passing run 102 on A3: exits `0`, `eligible == True` when citing run 102. | Rejects an implementation that accepts any passing run in history without checking whether a newer applicable run failed. |
| `test_campaign_completeness_identity_digest_threshold_and_expiration` | R11, R12, R13 / D1-D9 | Separate negative cases: (D1) `measurement_complete: false` or non-empty `incomplete_reasons`; (D2) missing shard artifact or `has_mutation_report: false`; (D3) wrong `commit`, `run_id`, `run_attempt`, `workflow_path`, `suite`, or `repository`; (D4) tampered `summary.json` / `artifact.digest`; (D5) `numerator=59, denominator=100` (59% < 60% boundary vs `60/100` passing boundary); (D6) `prove.json` with `status: "not_equivalent"` and 1 lost kill; (D7) `prove.json` with 2 `timeouts` entries preserved verbatim; (D8) `excluded_list_sha256` differs from committed `c5-fast-suite-excluded.json`; (D9) `expired: true` with `durable_retained: false`, vs `expired: true` with `durable_retained: true` and valid local digests vs missing local file. | Each negative case exits `1` with its exact blocking reason (`campaign_incomplete`, `shard_evidence_incomplete`, `campaign_identity_mismatch`, `artifact_digest_mismatch`, `campaign_threshold_failed`, `equivalence_lost_kills`, `excluded_list_mismatch`, `evidence_expired_or_unavailable`); `60/100` boundary passes; D7 preserves exact `timeout_identities`; D9 durable retention passes only when all pinned local files exist and hash-match. | Rejects an implementation that skips shard/digest/threshold/exclusion/expiration checks or drops timeout disclosures. |
| `test_scoped_acceptance_guards_ancestry_weekly_sweep_and_full_proof` | R12, R14 / E1-E6 | Synthetic repo with verified full baseline at B0: (E1) valid scoped run at B1 modifying 1 target listed in `selected_targets` -> `eligible == True`, `scoped_provenance` populated; (E2) commit B2 edits `Directory.Build.props` (guarded) -> `scoped_guard_failed`; (E3) commit B3 edits target T2 not in `selected_targets` -> `scoped_target_uncovered`; (E4) baseline on non-ancestor side branch -> `scoped_baseline_invalid`; (E5) baseline 8 days (`691200` s) before scoped run vs exact 7 days (`604800` s) boundary -> 8 days fails `periodic_full_sweep_due`, 7 days passes; (E6) scoped run supplied as `full_suite_campaign` -> `scoped_full_proof_disallowed`. | Exact exit codes (`0` for E1 and 7-day boundary; `1` for E2, E3, E4, 8-day boundary, E6) and exact blocking reason names. | Rejects an implementation that lets a scoped run bypass `c5_scoped.verify_scoped_guards`, exceed 7-day sweep freshness, or stand in for the full-suite equivalence campaign. |
| `test_budgets_retry_accounting_duplicate_guard_and_api_fail_closed` | R17, R18 / F1-F7 | (F1) `coverage-status` after unrelated merge -> `status == "covered"`, `required_tier == "none"`; (F2) `coverage-status` after target change vs build-file change -> exact `required_tier` (`scoped` vs `full`) and `changed_inputs`; (F3, F4) `check-dispatch` with cancelled run (attempt 1) -> `action == "blocked"`, `unauthorized_retry`, `failed_or_cancelled_runs == 1`, `remaining_retries_for_latest_run == 4`, and attempt 5 failed -> `retry_cap_exceeded`, `remaining_retries_for_latest_run == 0`; (F5) lost-shard schema 2 manifest with shard origin attempt 1 and attempt 2 -> accepted when digests/origins match and rejected when origin attempt > run attempt; (F6) `check-dispatch` when an `in_progress` run on `main` already matches `head_fingerprint_sha256` and `suite` -> exits `0`, `action == "reuse_in_flight"`; (F7) stub transport raising network error or returning truncated page (`total_count=150`, only 100 returned) -> exits `2`, stderr `api_unavailable_or_incomplete`. | Exact actions, exit codes, `retry_accounting` integers, and error names. | Rejects an implementation that allows duplicate in-flight dispatches, auto-retries failed/cancelled runs, loses schema 2 shard provenance, or fails open on API errors. |
| `test_historical_dec27_and_dec30_regressions_and_no_queue_hold` | R8-R18 / G1, G2, G3, G5 | Real historical commit IDs from this repository with clearly labelled `"synthetic": true` campaign artifacts: (G1) Dec 27 K04 sequence (`2ac3be69773487fec0fe02e56945d94a925bd5b4` vs `ac5ce646f6de2e94b1922efc3482b472e637faf2`) with intervening unrelated commits; (G2) Dec 30 H02 sequence (`93b8c55b5cd6c112825aefeb7e91d738193b9215`, fast `9e5385d5351d2aa83394f6385e135918e1e386ca`, full `6d79aa6ab4f5f866a8b6cc3d7a475ea64f9b226a`) rebased onto PR #1126 merge `9d5e9d05e157f3a218fff77e6269bb332e0bdc94` -> H02 remains `eligible == True`; (G3) `coverage-status --head-commit 9d5e9d05e157f3a218fff77e6269bb332e0bdc94` against H02 history -> `status == "coverage_required"`, `changed_inputs` includes `ProbeV2Handler.cs` and `ProbeV2Options.cs`; (G5) `check-dispatch` on `93b8c55b...` with in-flight/completed equivalent run returns `reuse_completed`/`reuse_in_flight` using only Git + Actions run API, with zero merge-queue API calls. | Exact exit codes and outputs for G1, G2, G3, G5; stub transport asserts no merge-queue or pull-request queue endpoint is ever queried. | Rejects an implementation that invalidates H02 when PR #1126 merges, fails to flag PR #1126 for its own coverage, or depends on inspecting the merge queue. |

## Deployment assumptions

1. **Offline and live GitHub Actions API parity for `check-dispatch --repository`**: `check-dispatch --repository` reads `GET /repos/{owner}/{repo}/actions/workflows/{workflow}/runs?branch=main&event=workflow_dispatch&per_page=100&page=N` using the same `c5_scoped.make_transport` / `c5_scoped.github_get_json` transport already proven on `main` (`tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py` lines 53-63) with fresh HTTPS requests per command invocation (idle, no long-lived connection pool). Covered offline by stubbed transport tests (including pagination, HTTP errors, and truncated responses) in `test_c5_publication.py` (`test_budgets_retry_accounting_duplicate_guard_and_api_fail_closed`). No live Azure or mutation campaign dispatch is required to verify this contract.
2. **Git history availability in runners and local workspaces**: `compare-inputs`, `verify-evidence`, `coverage-status`, and `check-dispatch` require local Git history containing the compared commits and `--main-ref`. Shallow clones lacking the referenced commit fail closed with exit `2` (`missing_history` / `commit_not_on_main`), verified offline by unit tests. Existing mutation jobs that need history already check out with `fetch-depth: 0` (`.github/workflows/verifier-c5-mutation-scoped.yml` line 37; `.github/workflows/dotnet-verification.yml` line 213).
3. **No external Kafka/Event Hubs runtime dependency**: This plan does not rely on Kafka, librdkafka, Confluent.Kafka, or Azure Event Hubs runtime behaviour (Plan rule 1: not applicable).

## Deferred work

| Item | Evidence | On verdict path / why deferral is permitted | Responsible session / successor action | Execution stage & prerequisites | Workload bound & exhaustion action | Completion evidence | Gate blocked |
|---|---|---|---|---|---|---|---|
| Optional combined single-dispatch `fast` + `full` mode in `.github/workflows/verifier-c5-mutation.yml` | Phase 3 evaluation in `## Scope` above; `c5_runtime.py` line 387 (`NON_RENEWABLE`), `c5_campaign.py` lines 15, 98-119, 380, `c5_scoped.py` lines 38-50 | Not on the verdict path (optional optimization). Automated cross-commit equivalence (PR 1), experiment-revision binding (PR 2), and duplicate-dispatch protection (PR 2) already eliminate blanket freezes and publication merge holds without touching protected workflows or non-renewable timing inputs; issue #1155 section 14 authorizes no workflow changes. | Separate follow-up issue opened only if Hari rejects the recommendation in Q7 or later operational data shows frequent verifier merges landing between separate `fast` and `full` dispatches. | Post-merge optional enhancement; requires separate issue approval, workflow/campaign design, and bounded timing qualification plan. | Bounded by that future issue's approved sizing plan (0 runs authorized here). | Not applicable unless separately opened and approved. | None (optional improvement outside verdict path). |
| Live `check-dispatch --repository` read against real GitHub Actions history during the next routine scenario mutation campaign | Offline stub tests in PR 2 cover paging, in-flight reuse, and fail-closed errors; live read requires merged `c5_publication.py` on `main`. | Permitted after merge: read-only operational use during the next routine scenario control session (no extra mutation campaign or spend authorized by issue #1155 section 14). | Next scenario control session using `c5_publication.py check-dispatch` and `verify-evidence` after PR 1-PR 3 merge. | Post-merge routine operation after PR 1, PR 2, and PR 3 merge to `main`. | 0 extra workflow dispatches; read-only GitHub REST calls bounded by 10 pages per workflow (same cap as `c5_scoped._list_run_artifacts`). Exhaustion action: fail closed (`api_unavailable_or_incomplete`) and hand off. | Recorded `c5_publication.py` JSON output in the next scenario's control action / verdict receipt. | Does not block PR 1-PR 3 merge; gates the next verdict's reuse of different-commit mutation runs under PR 3 policy. |

## Acceptance commands

Run from the repository root. On macOS, use `./scripts/mac-checks.sh` options where appropriate and cite any macOS run as a partial run, never as the CI gate (`docs/agents/session-rules.md` rule 13).

### PR 1 (`mutation-input-equivalence`)

1. Run the new publication unit and historical regression tests:
   ```bash
   python3 -m unittest discover -s tests/Parchwell.Verifier.Tests/Mutation -p 'test_c5_publication.py' -v
   ```
   Expected evidence: every PR 1 test method in `## Test map` passes with `0` failures and `0` skips.
2. Run the full parallel mutation test runner used by `.NET verification`:
   ```bash
   python3 scripts/run-mutation-tests.py --start-dir tests/Parchwell.Verifier.Tests/Mutation --pattern 'test_c5_*.py'
   ```
   Expected evidence: exits `0`, discovers and passes `test_c5_publication.py` alongside all existing `test_c5_*.py` classes within the 480 s pull-request slow limit.
3. Verify `c5_runtime.py` runtime qualification reports `not_applicable` against `origin/main` and `qualified` on full head:
   ```bash
   python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base origin/main --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json
   python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json
   ```
   Expected evidence: first command prints `{"reasons": [], "status": "not_applicable"}` (exit `0`); second command prints `"status": "qualified"` (exit `0`).
4. Verify Gate G2 and Gate G3 locally:
   ```bash
   python3 -I scripts/check-verifier-tests.py --base origin/main --head HEAD
   python3 -I scripts/mutation-gate-inputs.py check --base origin/main --head HEAD
   ```
   Expected evidence: both exit `0` with pass output.
5. Verify CLI smoke on real historical commits:
   ```bash
   python3 tests/Parchwell.Verifier.Tests/Mutation/c5_publication.py compare-inputs --left-commit 9e5385d5351d2aa83394f6385e135918e1e386ca --right-commit 6d79aa6ab4f5f866a8b6cc3d7a475ea64f9b226a
   python3 tests/Parchwell.Verifier.Tests/Mutation/c5_publication.py compare-inputs --left-commit 93b8c55b5cd6c112825aefeb7e91d738193b9215 --right-commit 9d5e9d05e157f3a218fff77e6269bb332e0bdc94
   ```
   Expected evidence: first exits `0` with `"equivalent": true`; second exits `1` with `"equivalent": false` listing `ProbeV2Handler.cs` and `ProbeV2Options.cs`.

### PR 2 (`mutation-evidence-binding`)

1. Run commands 1-4 from PR 1 above.
   Expected evidence: all PR 1 + PR 2 test methods in `test_c5_publication.py` pass with `0` failures and `0` skips; `scripts/run-mutation-tests.py` exits `0`; `c5_runtime.py check` returns `not_applicable` vs `origin/main` and `qualified` on `HEAD`; Gate G2 and Gate G3 exit `0`.

### PR 3 (`mutation-continuity-policy`)

1. Verify startup read budgets match the updated `docs/agents/factory-control.md`:
   ```bash
   python3 -I scripts/startup-bytes.py check --rev HEAD
   ```
   Expected evidence: prints `startup-bytes: PASS 15 cells` and exits `0`.
2. Verify documentation checks (in Linux CI / container with `node_modules` installed via `npm ci --ignore-scripts`):
   ```bash
   npm run test:docs && npm run check:docs
   ```
   Expected evidence: exits `0` with zero link, heading, punctuation, identifier, or ordered-list findings.
3. Verify docs-only classification and zero gate regressions:
   ```bash
   python3 -I scripts/mutation-gate-inputs.py check --base origin/main --head HEAD
   ```
   Expected evidence: exits `0` (`mutation-gate-inputs: pass`).

## Plan-check questions

- **(a)** No step in PR 1, PR 2, or PR 3 has unbounded runtime-scaled effort. File discovery in `c5_publication.py` is bounded by the repository's committed file tree at the two compared commits (reusing `c5_runtime.input_maps`, ~448 shared files and 40 targets on `515cf9ee843bdd7fc3b23750e489a1d147800f39`). Live REST paging in `check-dispatch --repository` is bounded to at most 10 pages of 100 runs per workflow (1,000 runs cap, matching `c5_scoped._list_run_artifacts` at `tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py` lines 169-189), with exhaustion action fail closed (`exit 2`, `api_unavailable_or_incomplete`). Retry accounting preserves `c5_campaign.MAX_ATTEMPTS = 5` (`tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py` line 17). No live mutation campaigns or paid model runs are executed.
- **(b)** The issue body has neither `Outcome` nor `Acceptance criteria` headings, so `## Goal and authority` states `Outcome read from the issue:` covering every requirement of issue #1155 sections 1-14 and `Definition of done` without widening scope into `#1154`, threshold reductions, workflow trigger changes, or budget increases (section 13 out of scope). The plan does not unilaterally adopt section 14's six governance decisions or the Phase 3 workflow choice; all are listed under `## Open questions for Hari`.
- **(c)** No test or acceptance command in PR 1, PR 2, or PR 3 depends on code, data, or behaviour outside `main` and the pull request. All historical regression tests in `test_c5_publication.py` use commits already present on `main` at `515cf9ee843bdd7fc3b23750e489a1d147800f39` plus self-contained synthetic JSON fixtures tagged `"synthetic": true`. Live GitHub REST paging in `check-dispatch --repository` is verified against stubbed transport responses matching GitHub's Actions runs API schema already used by `c5_scoped.py` lines 53-63 and 169-189.
- **(d)** Routes depended on at `main` commit `515cf9ee843bdd7fc3b23750e489a1d147800f39`:
  1. `Docs skip gate` (`scripts/docs-skip-gate.py` lines 128-161): PR 1 and PR 2 touch `tests/Parchwell.Verifier.Tests/Mutation/*.py` (`is_allowlisted_doc` false -> full CI runs); PR 3 touches only `docs/*.md` outside `docs/operations/workflows/` (`is_allowlisted_doc` true -> docs-only skip applies while required gates and `startup-bytes.py` still run).
  2. `Mutation runtime qualification` (`.github/workflows/dotnet-verification.yml` lines 199-243; `scripts/run-mutation-tests.py` lines 187-273; `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` lines 1100-1157 and 5656-5708): `run-mutation-tests.py` discovers `test_c5_publication.py` (`test_c5_*.py`) and runs it in parallel under the 480 s limit; `c5_runtime.input_maps()` selects only `.cs`/`.csproj`/`.props`/`.targets`/`.resx` and the explicit files `c5_workflow.py`, `c5_projection.py`, `c5_campaign.py`, `stryker-c5-config.json`, so PR 1 and PR 2 return `not_applicable` vs `origin/main` and `qualified` on `HEAD`.
  3. Gate G2 (`scripts/check-verifier-tests.py` lines 1126-1166 and 1280-1290): allows `.py` files under `tests/Parchwell.Verifier.Tests/Mutation/` and rejects only deleted/weakened/skipped tests; PR 1 adds new files and PR 2 only adds new code/tests without altering existing tests -> passes.
  4. Gate G3 (`scripts/mutation-gate-inputs.py` lines 115-118 and 250-415): checks only `stryker-c5-config.json`, `c5-runtime-qualification.json`, `c5-fast-suite-excluded.json`, and renames into mutation-excluded paths; none of PR 1-PR 3 changes those files -> passes.
  5. Gate G4 (`scripts/build-file-gate.py`), Gate G5 (`scripts/check-tests.py`), Gate G7 (`scripts/workflow-gate.py` lines 39-52): none of PR 1-PR 3 edits build/lock files, tests outside `tests/Parchwell.Verifier*/`, or `.github/workflows/` -> all pass.
  6. Gate G6 (`scripts/plan-scope-gate.py` lines 137, 252-253, 534-550): covers PR 1 and PR 2 (class A2 `/tests/Parchwell.Verifier.Tests/Mutation/`). Accepts when issue #1155 carries Hari's active `ready-for-agent` label (requested in `## Open questions for Hari`), the PR links the approved plan comment and commit SHA whose `reading-list` `change` entries cover `c5_publication.py` and `test_c5_publication.py`, commits carry a cross-vendor Claude or Antigravity trailer, and G1 Codex reviews pass on `merge_group`. PR 3 touches H2 Hari-only paths (`docs/agents/`, `docs/engineering/`), so required reviewers route PR 3 to Hari.
  7. Startup read budget check (`.github/workflows/dotnet-verification.yml` line 383; `scripts/startup-bytes.py` lines 1-30): PR 3 updates `docs/agents/factory-control.md` and remeasures the three `control-session` cell budgets in `docs/engineering/startup-budgets.md` via `scripts/startup-bytes.py measure` -> passes `check --rev HEAD`.
  8. Documentation checks (`.github/workflows/docs-advisory.yml` lines 1-23; `scripts/check-docs.mjs` lines 1-60; `scripts/docs-rules.mjs` lines 1-110): PR 3 obeys ASCII punctuation, valid relative links/headings, defined `ADR-NNN`/`S<N>` identifiers, and sequential ordered lists -> passes.
- **(e)** Checks defined by this plan and the independent source of every input each check reads:
  1. `c5_publication.py fingerprint` / `compare-inputs` (PR 1): reads Git objects solely from immutable commits verified against `--main-ref` (independent CLI/repo parameter) and uses fixed repository path constants and `c5_runtime.input_maps` discovery rules (independent of any campaign output or verdict JSON). Cross-consistency checks compare three independent files at commit `C` (`c5_workflow.py` AST literals, `stryker-c5-config.json`, and `.github/workflows/verifier-c5-mutation.yml` matrix). No expected input set is derived from a campaign's own summary or verdict record.
  2. `c5_publication.py verify-evidence` (PR 2): judges the submitted `--record` JSON against independent sources: (i) Git commits and blobs resolved from `--repo-root` and `--main-ref` (`source_commit`, `expected.yaml`, `scenario.yaml`, `c5-fast-suite-excluded.json`, workflow matrices, `c5_scoped.verify_scoped_guards`); (ii) independent fixed policy constants (`break >= 60%`, `MAX_ATTEMPTS = 5`, weekly sweep `604800` s, full workflow path `.github/workflows/verifier-c5-mutation.yml`, `c5_equivalence.SCHEMA = 1`); (iii) optional independent `--candidate`, `--history`, and `--findings` files supplied outside the record; and (iv) SHA-256 verification of the actual `summary.json`, `campaign.json`, and `prove.json` bytes against their pinned digests. The record cannot select its own expected workflow matrix, exclusion list, or input fingerprint (`test_publication_protected_inputs_detected_even_when_runtime_maps_equal`, `test_campaign_completeness_identity_digest_threshold_and_expiration`, `test_older_passing_campaign_cannot_hide_newer_failed_applicable_run`).
  3. `c5_publication.py coverage-status` / `check-dispatch` (PR 2): computes expected inputs and scoped eligibility from `--head-commit` in Git and fixed `c5_scoped` guard rules, independently of the run history entries in `--history` or the GitHub Actions API response, and checks each run's `head_sha` against Git objects at `--repo-root` rather than trusting any label or score field in the run payload.
- **(f)** `none`. Read `docs/engineering/startup-budgets.md` on `main` at `515cf9ee843bdd7fc3b23750e489a1d147800f39`: the only startup-budget file modified by this plan is `docs/agents/factory-control.md` (in PR 3), and PR 3 only adds the `**Mutation campaigns.**` paragraph without deleting or moving any existing rule text out of any startup-budget file.

## Sources

- Issue #1155: <https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1155>
- Related issue #1154 (merged commits `17786ad79`, `fb064be3e`, `087f22e96`): <https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1154>
- Historical different-commit approvals and evidence packs:
  - K04 DNS verdict approval: <https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1023#issuecomment-8114571240> (`results/K04/2026-12-26.json`)
  - C09 commit-throttling verdict approval: <https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066#issuecomment-8200464767> (`results/C09/2026-12-29.json`)
  - H02 consumer lag mutation decision: <https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8212520470> (`results/H02/2026-12-29.json`)
  - PR #1126 merge commit `9d5e9d05e157f3a218fff77e6269bb332e0bdc94`: <https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/1126>
  - Existing-test fixture rule precedent: <https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567>
  - Issue #602 fast-suite equivalence decisions: <https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/602#issuecomment-7224014847> and <https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/602#issuecomment-7256902057>
- Repository files read at `515cf9ee843bdd7fc3b23750e489a1d147800f39`: all files listed in `## Reading list` below, plus `docs/blueprint.md` section 4 and `docs/adr/review-map.md`.

## Reading list

```reading-list
base 515cf9ee843bdd7fc3b23750e489a1d147800f39
change tests/Parchwell.Verifier.Tests/Mutation/c5_publication.py
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_publication.py
change docs/agents/factory-scenarios.md
change docs/agents/factory-control.md
change docs/operations/verifier-mutation.md
change docs/engineering/startup-budgets.md
section docs/agents/factory-scenarios.md heading Evidence pack
section docs/agents/factory-control.md heading Scenario workflow dispatch
section docs/operations/verifier-mutation.md heading Runtime qualification diagnostics
section docs/operations/verifier-mutation.md heading Target-scoped acceptance workflow
section docs/operations/verifier-mutation.md heading Issue 602 fast-suite equivalence check
section docs/operations/verifier-mutation.md heading Full-suite check before publication
section docs/engineering/startup-budgets.md heading Startup read budgets
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol input_maps
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol check
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol project_closure
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol workflow_matrix
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol execution_runner
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol execution_workflow
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 328-396
section tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py symbol validate_manifest
section tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py symbol validate_jobs
section tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py symbol terminal_report
section tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py lines 13-22
section tests/Parchwell.Verifier.Tests/Mutation/c5_equivalence.py symbol read_excluded
section tests/Parchwell.Verifier.Tests/Mutation/c5_equivalence.py symbol prove
section tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py symbol verify_scoped_guards
section tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py symbol load_verified_baseline
section tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py symbol make_transport
section tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py symbol github_get_json
section tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py symbol _list_run_artifacts
section tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py lines 38-50
section tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py symbol build_parts
section tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py symbol aggregate
section tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py lines 25-70
section tests/Parchwell.Verifier.Tests/Mutation/c5_projection.py lines 1-20
section tests/Parchwell.Verifier.Tests/Mutation/c5_recovered_artifacts.py symbol Transport
section tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json lines 1-61
section tests/Parchwell.Verifier.Tests/Mutation/c5-fast-suite-excluded.json lines 1-14
section tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json lines 1-20
section tests/Parchwell.Verifier.Tests/xunit.runner.json lines 1-4
section tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj lines 1-27
section src/Parchwell.Verifier/Parchwell.Verifier.csproj lines 1-40
section src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Handler.cs lines 1-20
section src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Options.cs lines 1-20
section docs/operations/a01-runtime-limits.json lines 1-20
section .github/workflows/verifier-c5-mutation.yml lines 1-25
section .github/workflows/verifier-c5-mutation.yml lines 205-289
section .github/workflows/verifier-c5-mutation-scoped.yml lines 1-55
section .github/workflows/dotnet-verification.yml lines 199-245
section .github/workflows/dotnet-verification.yml lines 380-390
section .github/workflows/docs-advisory.yml lines 1-23
section scripts/docs-skip-gate.py lines 128-161
section scripts/run-mutation-tests.py lines 187-273
section scripts/check-verifier-tests.py lines 1126-1166
section scripts/check-verifier-tests.py lines 1280-1290
section scripts/mutation-gate-inputs.py lines 115-118
section scripts/mutation-gate-inputs.py lines 250-290
section scripts/build-file-gate.py lines 1-25
section scripts/check-tests.py lines 1-25
section scripts/workflow-gate.py lines 39-52
section scripts/plan-scope-gate.py lines 135-155
section scripts/plan-scope-gate.py lines 245-260
section scripts/plan-scope-gate.py lines 530-555
section scripts/startup-bytes.py lines 1-30
section scripts/check-docs.mjs lines 1-60
section scripts/docs-rules.mjs lines 1-110
section scripts/adr-reading.py lines 1-25
section scripts/decision-log.py lines 1-25
section scripts/mac-checks.sh lines 1-25
section AGENTS.md heading Hard safety rules
section CLAUDE.md lines 1-25
section README.md lines 1-15
section Directory.Build.props lines 1-16
section Directory.Packages.props lines 1-18
section global.json lines 1-10
section .config/dotnet-tools.json lines 1-12
section docs/agents/factory.md heading Item lifecycle
section docs/agents/session-rules.md heading Rules
section docs/blueprint.md heading 4. Key decisions
section docs/adr/review-map.md heading Records
section results/K04/2026-12-26.json lines 1-20
section results/C09/2026-12-29.json lines 1-20
section results/H02/2026-12-29.json lines 1-20
```

## Open questions for Hari

The six governance decisions requested by issue #1155 section 14, the Phase 3 workflow evaluation, and issue authorization are open for Hari's single batched approval:

1. **Q1 (Issue #1155 section 14.1: automatic cross-commit equivalence)**: Approve automatic reuse of qualifying mutation campaigns across different `main` commits when complete publication-grade mutation input equivalence is verified by `c5_publication.py compare-inputs`? (Recommended: yes.)
2. **Q2 (Issue #1155 section 14.2: experiment-revision binding)**: Approve binding mutation publication evidence to the actual scientific experiment revision (`source_commit`, `workflow_run_id`, `run_attempt`, and `verifier_image_digest`) via `c5_publication.py verify-evidence`? (Recommended: yes.)
3. **Q3 (Issue #1155 section 14.3: historical publication vs current development separation)**: Approve separating historical publication eligibility from the requirement to qualify subsequent verifier changes on `main` (so later verifier merges do not invalidate an independently qualified earlier experiment, while the later verifier commits still require their own applicable coverage via `c5_publication.py coverage-status`)? (Recommended: yes.)
4. **Q4 (Issue #1155 section 14.4: standing rule against merge freezes)**: Approve the standing rule that control sessions and plans do not hold otherwise eligible merges or monitor the merge queue solely to preserve mutation campaign or publication continuity? (Recommended: yes.)
5. **Q5 (Issue #1155 section 14.5: later-finding reassessment)**: Confirm that a credible later finding affecting the experiment's historical verifier must still block or reopen its evidence assessment and escalate to Hari? (Recommended: yes.)
6. **Q6 (Issue #1155 section 14.6: existing gates and budgets unchanged)**: Confirm that all existing mutation quality thresholds (60% break), full-suite equivalence proofs, scoped guardrails, weekly full sweeps, retry caps (`MAX_ATTEMPTS = 5`), and independent execution budgets remain mandatory? (Recommended: yes.)
7. **Q7 (Phase 3 combined fast-and-full workflow evaluation)**: Confirm keeping separate `fast` and `full` dispatches on `.github/workflows/verifier-c5-mutation.yml` in this PR set (avoiding non-renewable workflow/`c5_campaign.py` edits and baseline invalidation, and leaving any combined single-dispatch mode to a separate future issue if needed)? (Recommended: yes.)
8. **Q8 (Item authorization and implementing tool)**: Apply `ready-for-agent` to issue #1155 (required by `docs/agents/factory.md` "Item lifecycle" step 2 and Gate G6 `scripts/plan-scope-gate.py` for PR 1 and PR 2) and confirm the implementing tool (default: Claude Code if unnamed; or Antigravity / Codex)?

## Stop rule

The implementer stops and hands off under `AGENTS.md` GOVERNANCE "Handoffs" whenever it needs to change an external contract, a numbered requirement, a failure or blocking reason name, the scope (files allowed to change or paths that must not change), or any non-renewable runtime-qualification input or workflow file.
