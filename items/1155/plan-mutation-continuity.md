# mutation-continuity contract-grade plan

This plan defines an ordered three-PR implementation for issue #1155 so merges to `main` do not need to freeze during verifier mutation campaigns or verdict preparation. The repository adds deterministic publication-grade mutation input equivalence and experiment-bound evidence validation in `tests/Parchwell.Verifier.Tests/Mutation/`, then adopts the standing continuity rule in the factory and mutation documents. All existing mutation thresholds, full-suite equivalence proofs, scoped guardrails, and execution budgets stay unchanged.

- Plan revision: r5
- Base commit on `main`: `09d64014e473e1fbeebf892c72148a7ff8cb36b1`
- Plan branch: `antigravity/1155-plan`
- Plan file: `items/1155/plan-mutation-continuity.md`

## Goal and authority

Issue #1155 has neither an `Outcome` nor an `Acceptance criteria` heading and carries the `ready-for-agent` label applied by `haripraghash` on `2027-01-02` plus `## Decision` comment `8304491134` (read via `GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/issues/1155`: `state: open`, `labels: ["ready-for-agent"]`). Under `docs/agents/factory.md` ("Item lifecycle" step 3, "Authority"), the issue body is context, `## Decision` comment `8304491134` decides all section 14 governance questions, the Phase 3 workflow choice, the r2 check findings, and the implementing tool (`Antigravity`), supplemental checks `8305058312` and `8306108096` record Hari's requests for `r4` and `r5` (campaigns-first ordering with confirmed suite and two-checkpoint `compare-inputs`, in-place lost-shard re-run recovery separated from new dispatches, and complete independently sourced `--history` / `--findings`), and Hari's `## Approval` of this revision settles the campaigns-first ordering and authorizes implementation of PR 1-PR 3.

Outcome read from the issue:

1. Allow otherwise eligible pull requests to merge to `main` throughout verifier mutation campaigns and verdict preparation, including pull requests that modify mutation inputs, without blanket freezes or publication-related merge holds.
2. Automate publication-grade mutation input equivalence across distinct immutable `main` commits, reusing existing mutation input discovery while separately covering mutation configuration, target declarations, shard cuts, exclusions, workflow matrices and behaviour, campaign validation, recovery, scoped orchestration, runtime helpers executed by campaigns, and equivalence proof code, failing closed on any difference or unsupported structure.
3. Bind scientific publication mutation evidence to the immutable scientific experiment revision (`source_commit`, `workflow_run_id`, `run_attempt`, and `verifier_image_digest`), preserving independently qualified historical evidence when later commits modify mutation inputs while still requiring later commits to earn their own applicable mutation coverage.
4. Preserve evidence integrity and invalidation: reject cherry-picking an older passing campaign over a newer failed or incomplete campaign applicable to the same input fingerprint, block or reopen publication when a credible later finding affects the experiment's verifier, enforce fail-closed handling of expired or unavailable artifacts alongside independent durable verified receipts, and keep existing 60% thresholds, full-suite equivalence proofs, scoped guardrails, weekly full sweeps, retry caps, and authorization rules mandatory.
5. Prevent concurrent control sessions from duplicating an already-covered or already-in-flight equivalent mutation campaign, evaluate combined fast-and-full single-dispatch execution without altering workflows unless separately approved, and remove superseded same-commit and merge-hold procedures from factory and mutation docs.

Authority list in creation order:

1. Issue #1155 body (`updated_at: 2026-12-31T08:37:48Z`, author `haripraghash-bot`, `author_association: MEMBER`, trusted).
2. `## Decision` comment `8304491134` (<https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1155#issuecomment-8304491134>, `created_at: 2027-01-02T10:12:20Z`, recorded from Hari's chat replies `"2. ok"` and `"Yes to all recommendations, use Antigravity"`, paired with `ready-for-agent` applied by `haripraghash`): approves D1 (pre-2026-12-17 pre-schema non-matching classification in history/API scans), D2 (independent durable receipt via `--durable-receipt` or `--main-ref` committed blob, mandatory `zip_path`/`digest` verification when `expired: false`, and `prove.json["excluded"] == len(committed_excluded_list)`), D3 (full scoped validation in `coverage-status` and explicit `--targets` + `--suite full` / mismatched-flag behaviour in `check-dispatch`), P1 (behaviour-only cache isolation in `c5_runtime.py`), Q1-Q6 (all six governance decisions in issue #1155 section 14), Q7 (retain separate `fast` and `full` dispatches with no workflow edits in this PR set), and Q8 (Antigravity named as the implementing tool for PR 1-PR 3). Authorizes no Azure (`parchwell-scenarios`) workflow dispatch and no workflow change.

All governance decisions requested by issue #1155 section 14 are resolved by `## Decision` comment `8304491134`.

## Scope

This plan splits issue #1155 into three ordered pull requests under `docs/agents/factory.md` ("Item lifecycle" step 3, "Split by scope"). Each pull request is a single coherent piece that merges green on its own without modifying non-renewable runtime-qualification inputs or protected workflows.

### Ordered pull request set (`mutation-continuity`)

| Order | PR name | Purpose | Files allowed to change | Path class | Size estimate (estimate, basis: comparable `c5_scoped.py` and doc updates on `main`, 2027-01-02) |
|---|---|---|---|---|---|
| PR 1 | `mutation-input-equivalence` | Add optional `repo_root` plumbing to `c5_runtime.py` input discovery (no behaviour change when omitted), and add publication-grade mutation input fingerprinting and cross-commit equivalence comparison with offline unit and historical regression tests (Phase 1, A1-A6, B1-B12, G1 input part, G4). | `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` (narrow `repo_root` support only), `tests/Parchwell.Verifier.Tests/Mutation/c5_publication.py` (new), `tests/Parchwell.Verifier.Tests/Mutation/test_c5_publication.py` (new) | Class A2 | 3 files, ~320 lines code, ~420 lines tests (~740 lines total) |
| PR 2 | `mutation-evidence-binding` | Add optional `declared_targets` parameter to `c5_scoped.verify_scoped_guards` (no behaviour change when omitted), extend `c5_publication.py` with durable experiment-bound evidence validation (mandatory independent inputs, full-campaign shard-report equivalence recomputation, cited-campaign history completeness, findings audit provenance), `export-history` live REST snapshot producer, historical-vs-current development coverage status, and duplicate-campaign / authorized re-run-vs-new-dispatch checks, and add PR 2 tests in a separate test file (Phase 2 + Phase 3 tooling, C1-C8, D1-D9, E1-E6, F1-F7, G1-G5). | `tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py` (narrow `declared_targets` param only), `tests/Parchwell.Verifier.Tests/Mutation/c5_publication.py` (edit), `tests/Parchwell.Verifier.Tests/Mutation/test_c5_publication_evidence.py` (new; `test_c5_publication.py` stays untouched for Gate G2) | Class A2 | 3 files, ~820 lines code, ~980 lines tests (~1,800 lines total) |
| PR 3 | `mutation-continuity-policy` | Adopt the standing continuity rule, campaigns-first ordering with two-checkpoint `compare-inputs` and in-place lost-shard re-run recovery, update mutation runbook and control-session procedures, record the Phase 3 combined-dispatch evaluation, and remeasure `control-session` startup read budgets. | `docs/agents/factory-scenarios.md`, `docs/agents/factory-control.md`, `docs/operations/verifier-mutation.md`, `docs/engineering/startup-budgets.md` | Class H2 + unprotected runbook (Hari-only merge) | 4 files, ~170 lines added/edited (~190 lines total) |

### Paths that must not change

- `.github/workflows/verifier-c5-mutation.yml`, `.github/workflows/verifier-c5-mutation-scoped.yml`, and every other file under `.github/workflows/` (non-renewable timing input, G7 human-reserved workflows, and issue #1155 section 14 states no workflow changes are authorized by issue approval).
- `tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py`, `tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py`, `tests/Parchwell.Verifier.Tests/Mutation/c5_projection.py`, `tests/Parchwell.Verifier.Tests/Mutation/c5_equivalence.py`, `tests/Parchwell.Verifier.Tests/Mutation/c5_recovered_artifacts.py` (reused by import without modification so `c5_runtime.py` timing qualification and `c5_scoped.py` baseline guards stay intact).
- `tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json`, `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, `tests/Parchwell.Verifier.Tests/Mutation/c5-fast-suite-excluded.json`, `tests/Parchwell.Verifier.Tests/xunit.runner.json` (Gate G3 mutation gate inputs).
- All existing test files under `tests/Parchwell.Verifier*/` (including `test_c5_publication.py` in PR 2, which must remain untouched after PR 1 merges so Gate G2 cannot flag `changed-test-body` or `changed-test-dependency`).
- `src/`, `scenarios/`, `results/`, `infra/`, `charts/`, `scripts/`, `AGENTS.md`, `CLAUDE.md`, `.agents/skills/`, `docs/adr/`, `docs/blueprint.md`, and all build/lock/solution files.

### Phase 3 evaluation of combined fast-and-full single-dispatch execution

Issue #1155 section 6 Part A and section 12 Phase 3 ask to evaluate executing `fast` and `full` sequentially within one dispatch on one captured commit. Based on reading `.github/workflows/verifier-c5-mutation.yml`, `tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py`, `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py`, and `tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py` on `09d64014e473e1fbeebf892c72148a7ff8cb36b1`, this plan retains separate `fast` and `full` dispatches in this PR set (confirmed by Hari in `## Decision` comment `8304491134` point 11):

1. Modifying `.github/workflows/verifier-c5-mutation.yml` or `tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py` touches non-renewable timing inputs in `c5_runtime.py` (`NON_RENEWABLE`, line 387), which fails `Mutation runtime qualification` unless new hosted sizing evidence or a reviewed timing pair is approved.
2. Modifying `.github/workflows/verifier-c5-mutation.yml` or `tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py` trips `EXACT_GUARD_PATHS` in `c5_scoped.py` (lines 39-51), invalidating existing full baselines for scoped runs until a new full campaign runs.
3. `c5_campaign.py` enforces a single-run 4,200 s wall-time budget (`BUDGET = 4200`, line 17), requires `run.get('conclusion') == 'success'` (`terminal_report`, line 357), and maps one `mutation (<shard>, <target>)` job name per shard (`validate_jobs`, lines 99-122). Running `fast` and `full` sequentially in one run would require separate per-suite job namespaces, separate budgets, separate partial-failure handling when `fast` passes and `full` fails, and rerun-failed-jobs attempt isolation across suites.
4. With automated cross-commit input equivalence (PR 1), experiment-revision binding (PR 2), and duplicate-dispatch protection (PR 2), non-mutation merges never break continuity between `fast` and `full`, and post-experiment mutation merges never invalidate a qualified experiment's verdict. If a future observation shows frequent verifier merges landing in the gap between `fast` and `full` dispatches, a separate bounded follow-up issue can add a combined dispatch mode (or dynamic `run-name:` recording suite) with its own workflow, `c5_campaign.py`, and timing-qualification plan.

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
  --record FILE --history FILE --findings FILE --candidate FILE \
  --artifact-catalog FILE [--durable-receipt FILE] \
  [--main-ref REF] [--repo-root DIR] [--output FILE]

python3 tests/Parchwell.Verifier.Tests/Mutation/c5_publication.py export-history \
  --repository OWNER/REPO --target-commit SHA [--include-run-id INT ...] \
  [--main-ref REF] [--repo-root DIR] [--output FILE]

python3 tests/Parchwell.Verifier.Tests/Mutation/c5_publication.py coverage-status \
  --head-commit SHA --history FILE [--main-ref REF] [--repo-root DIR] \
  [--now UTC_ISO] [--output FILE]

python3 tests/Parchwell.Verifier.Tests/Mutation/c5_publication.py check-dispatch \
  --head-commit SHA --suite fast|full [--targets TARGETS] [--baseline-run-id INT] \
  [--history FILE | --repository OWNER/REPO] \
  [--retry-auth-comment-id INT | --retry-auth-file FILE] \
  [--main-ref REF] [--repo-root DIR] [--now UTC_ISO] [--output FILE]
```

Exit codes for `verify-evidence`:
- `0`: `"eligible": true` (all publication checks passed using all five mandatory independent inputs, with all cited campaigns present in `--history` and valid audit provenance in `--findings`).
- `1`: `"eligible": false` (one or more named blocking reasons).
- `2`: operational, missing mandatory argument (`invalid_argument`), malformed input, git, or JSON error. Prints `c5_publication: <failure_name>: <detail>` to stderr and writes no `--output` file.

Exit codes for `export-history`:
- `0`: read-only GitHub Actions REST snapshot emitted in the pinned `--history` `schema: 1` format for `--target-commit` (bounded by `MAX_RUN_PAGES = 10` per workflow and `MAX_SUMMARY_INSPECTIONS = 10` matching/included runs per workflow).
- `2`: operational, invalid argument, invalid commit, GitHub API, incomplete paging, or summary inspection cap error (`api_unavailable_or_incomplete` or failure name; fail closed, writes no `--output` file).

Exit codes for `coverage-status`:
- `0`: `"status": "covered"` (no additional mutation campaign required for `--head-commit`).
- `1`: `"status": "coverage_required"` (at least one mutation campaign or periodic full sweep is required; output states exact `required_tier`, `required_targets`, and `changed_inputs`).
- `2`: operational, input, history, or git error (fail closed). Writes no `--output` file.

Exit codes for `check-dispatch`:
- `0`: `"action"` is `"dispatch_required"` (either no equivalent completed or active campaign exists, or a verified `mode=new_dispatch` retry authorization unlocked a fresh `workflow_dispatch` on current `main` within `MAX_ATTEMPTS = 5` total attempts), `"rerun_authorized"` (a verified `mode=rerun_failed_jobs` retry authorization unlocked re-running failed jobs of `matching_run` on its original commit within `MAX_ATTEMPTS = 5`), `"reuse_completed"` (`suite_confirmed: true`), `"reuse_in_flight"` (`suite_confirmed: true`, when `--history FILE` confirms active run suite and targets), or `"wait_for_in_flight"` (`suite_confirmed: false`, `matching_run.suite: null`, when `--repository` observes an active run on an equivalent commit whose `suite` or `targets` are not exposed by GitHub REST until completion; NEVER satisfies campaigns-first ordering).
- `1`: `"action": "blocked"` (ineligible scoped dispatch, invalid/unverified baseline, retry cap reached, genuine threshold failure ineligible for failed-job re-run, or latest applicable failed/cancelled/incomplete run blocking reuse without a valid retry authorization).
- `2`: operational, invalid argument combination (`invalid_argument`), GitHub API, incomplete paging, summary inspection cap exhaustion, or git error (`api_unavailable_or_incomplete` or failure name; fail closed, never recommends dispatch). Writes no `--output` file.

### 2. Publication-grade mutation input set (PR 1)

For any immutable 40-lowercase-hex Git commit `C` that is an ancestor of `--main-ref`, `fingerprint(C)` computes:

1. **Permitted ancestry check**: resolve `C^{commit}` and `main_ref^{commit}` inside `--repo-root`; verify `git merge-base --is-ancestor C main_ref` exits `0`.
2. **Literal runner declarations at `C`**: parse `C:tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py` with Python `ast.parse` (never executing historical code) to extract top-level literal assignments `TARGETS` and `PRIMARY_CUTS`, rejecting duplicate assignments, rebinding/deletion anywhere in the module, duplicate dictionary keys, non-literal values, invalid target tuples, empty `TARGETS`, duplicate target paths, or invalid cuts.
3. **Reuse existing input discovery with explicit `repo_root`**: call `c5_runtime.input_maps(C, declared_targets=TARGETS, repo_root=repo_root)` (reusing `c5_runtime.project_closure`, build-file XML validation, lockfile/profile/fixture/scenario/excluded-test discovery, and target source discovery without duplicating it or mutating `os.getcwd()`). In PR 1, `c5_runtime.py` accepts optional `repo_root: Path | None = None` (default `REPO`), isolates its internal git-object caches by repository root so distinct `--repo-root` directories never share cached entries, resolves `ProjectReference` / `Content` paths in `project_closure` relative to the explicit repository root rather than `os.getcwd()`, and remains backwards-compatible with existing `test_c5_runtime.py` mocks of `blob(ref, path)` and `files(ref)` when `repo_root is None`.
4. **Un-normalized raw SHA-256 replacement**: replace normalized hashes in `shared_inputs` with exact raw blob SHA-256 at `C` for:
   - `tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py`
   - `.github/workflows/verifier-c5-mutation.yml`
   - `tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py`
5. **Separately protected publication inputs (raw blob SHA-256 at `C`, all six required present)**:
   - `tests/Parchwell.Verifier.Tests/Mutation/c5-fast-suite-excluded.json` (also validated via `c5_equivalence.read_excluded` rules: strict JSON array of sorted, unique, non-empty strings containing no `(`)
   - `tests/Parchwell.Verifier.Tests/Mutation/c5_equivalence.py`
   - `tests/Parchwell.Verifier.Tests/Mutation/c5_recovered_artifacts.py`
   - `tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py`
   - `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` (imported and executed during full and scoped campaigns by `c5_campaign.py`, `c5_workflow.py`, `c5_recovered_artifacts.py`, and `c5_scoped.py`)
   - `.github/workflows/verifier-c5-mutation-scoped.yml`
   Absence of any required file at `C` fails closed with exit `2` (`missing_publication_input`). All six files are verified present at `09d64014e473e1fbeebf892c72148a7ff8cb36b1` and at every historical December 2026 commit used in the regression tests (`2ac3be69`, `ac5ce646`, `78819d6b`, `93b8c55b`, `9e5385d5`, `6d79aa6a`, `9d5e9d05`), and `c5_runtime.py` is byte-identical within each positive historical pair (`2ac3be69`/`ac5ce646` and `93b8c55b`/`9e5385d5`/`6d79aa6a`).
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
   - `c5-runtime-qualification.json`, `c5_publication.py`, `test_c5_*.py`, and files under `tests/Parchwell.Verifier.Tests/Mutation/layout/` are NOT part of `shared_inputs` or `publication_inputs` (they do not execute in mutation campaigns and do not affect mutation outcomes).

### 3. External JSON input and output schemas

#### `fingerprint` output (`schema: 1`, PR 1)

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

#### `compare-inputs` output (`schema: 1`, PR 1)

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

`"runtime_maps_equal"` compares `c5_runtime.input_maps(left, left_targets, repo_root=repo_root)` with `c5_runtime.input_maps(right, right_targets, repo_root=repo_root)` solely as a diagnostic field; `"equivalent"` is `true` ONLY when `left_fingerprint_sha256 == right_fingerprint_sha256` and every difference list in `"differences"` is empty.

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
    "rebased_verdict_head": "<optional 40 hex or null>"
  },
  "acceptance_campaign": {
    "workflow_path": ".github/workflows/verifier-c5-mutation.yml",
    "run_id": 52617743327,
    "run_attempt": 1,
    "commit": "<40 hex>",
    "suite": "fast",
    "summary_path": "<local path to summary.json>",
    "summary_sha256": "<64 hex>",
    "summary_artifact": {
      "id": 1,
      "name": "c5-summary-52617743327-1",
      "digest": "sha256:<64 hex>",
      "zip_path": "<local path to summary zip; required whenever expired is false, null allowed only when expired is true with a verified independent durable receipt>",
      "expired": false
    },
    "campaign_path": "<local path to campaign.json>",
    "campaign_sha256": "<64 hex>",
    "shard_artifacts": [
      {
        "shard": "<shard>",
        "id": 10,
        "name": "c5-mutation-52617743327-1-<shard>",
        "digest": "sha256:<64 hex>",
        "zip_path": "<optional local path to shard zip>",
        "expired": false
      }
    ],
    "baseline_campaign": null
  },
  "full_suite_campaign": {
    "workflow_path": ".github/workflows/verifier-c5-mutation.yml",
    "run_id": 52569151756,
    "run_attempt": 1,
    "commit": "<40 hex>",
    "suite": "full",
    "summary_path": "<local path to summary.json>",
    "summary_sha256": "<64 hex>",
    "summary_artifact": {
      "id": 2,
      "name": "c5-summary-52569151756-1",
      "digest": "sha256:<64 hex>",
      "zip_path": "<local path to summary zip; required whenever expired is false, null allowed only when expired is true with a verified independent durable receipt>",
      "expired": false
    },
    "campaign_path": "<local path to campaign.json>",
    "campaign_sha256": "<64 hex>",
    "shard_artifacts": [
      {
        "shard": "<shard>",
        "id": 20,
        "name": "c5-mutation-52569151756-1-<shard>",
        "digest": "sha256:<64 hex>",
        "zip_path": "<local path to shard zip; required whenever catalog expired is false so R12 recomputes prove from verified full-campaign shard reports>",
        "expired": false
      }
    ]
  },
  "equivalence_proof": {
    "full_run_id": 52569151756,
    "full_run_attempt": 1,
    "prove_path": "<local path to prove.json>",
    "prove_sha256": "<64 hex>",
    "excluded_list_sha256": "<64 hex>",
    "shard_report_sha256s": {"<shard>": "<64 hex>"},
    "source": "<issue comment URL or durable receipt path>"
  },
  "durable_receipt_commit_path": null,
  "approvals": []
}
```

`--record` contains no self-declared `durable_retained` bypass flag. Optional `durable_receipt_commit_path` (a repo-relative path without `..` or leading `/`, or `null`) is read ONLY as an immutable committed Git blob at `--main-ref` (never from the working tree) when `--durable-receipt FILE` is not supplied on the CLI. All artifact digests and expiration states are cross-checked against the mandatory external `--artifact-catalog FILE` (never trusted from `--record` alone).

When `acceptance_campaign.workflow_path == ".github/workflows/verifier-c5-mutation-scoped.yml"`, `baseline_campaign` MUST be a non-null object with exact fields:
- `workflow_path`: `".github/workflows/verifier-c5-mutation.yml"`
- `suite`: `"fast"` (must match `acceptance_campaign.suite`)
- `run_id` (positive int), `run_attempt` (positive int), `commit` (40-hex `main` ancestor of `acceptance_campaign.commit`)
- `summary_path`, `summary_sha256`, `summary_artifact` (same object schema as above), `campaign_path`, `campaign_sha256`

No free-text `completed_at` field exists in `--record`. Timestamps for the 7-day weekly full-sweep rule (R14) are read exclusively from the SHA-256-verified `campaign.json` files (`runs.coordinator.first_created_at` for schema 2 else `runs.coordinator.created_at`, cross-checked against `summary.json["campaign_manifest_sha256"]`).

Scoped `campaign.json` validation schema (`c5_scoped.py` lines 604-627):
- `schema` in `(1, 2)`, `scope == "targets"`, `repository`, `commit`
- `runs`: `{"coordinator": {"id": run_id, "attempt": run_attempt, "path": ".github/workflows/verifier-c5-mutation-scoped.yml", "created_at": <RFC 3339>, ["first_created_at": <RFC 3339> when schema == 2]}}`
- `shards`: exact physical shards for `summary.json["selected_targets"]` derived at `acceptance_campaign.commit` from its parsed `TARGETS`, `PRIMARY_CUTS`, and `.github/workflows/verifier-c5-mutation.yml` matrix (never `HEAD`'s `c5_workflow.TARGETS`), each entry having `{"target": <rel_path>, "run_id": str(run_id), "run_attempt": "<1..attempt>"}`
- `incomplete_reasons == []`

#### `--history FILE` input schema (`schema: 1`, mandatory for `verify-evidence`, produced by `export-history`, PR 2)

```json
{
  "schema": 1,
  "repository": "collaborationwithothers/eventhubs-kafka-dotnet",
  "source": "github_actions_rest",
  "generated_at_utc": "2027-01-02T12:00:00Z",
  "workflows_queried": [
    ".github/workflows/verifier-c5-mutation.yml",
    ".github/workflows/verifier-c5-mutation-scoped.yml"
  ],
  "runs": [
    {
      "run_id": 52617743327,
      "run_attempt": 1,
      "workflow_path": ".github/workflows/verifier-c5-mutation.yml",
      "commit": "<40 hex>",
      "status": "completed",
      "conclusion": "success",
      "created_at_utc": "2026-12-29T21:00:00Z",
      "completed_at_utc": "2026-12-29T21:55:00Z",
      "suite": "fast",
      "measurement_complete": true,
      "break_passed": true,
      "selected_targets": null,
      "baseline": null,
      "equivalence_proved": false
    }
  ]
}
```

Field rules and independent source for `--history FILE`:
- Independent source & producing step: produced by `c5_publication.py export-history --repository OWNER/REPO --target-commit <experiment.source_commit> [--include-run-id <baseline_run_id>] --output history.json` from read-only GitHub Actions REST (`GET /repos/{owner}/{repo}/actions/workflows/{workflow}/runs?branch=main&event=workflow_dispatch&per_page=100&page=N` for both `verifier-c5-mutation.yml` and `verifier-c5-mutation-scoped.yml`, capped at `MAX_RUN_PAGES = 10` per workflow), enriching every matching-fingerprint and `--include-run-id` completed run from its verified summary artifact zip (capped at `MAX_SUMMARY_INSPECTIONS = 10` per workflow).
- Top-level provenance fields required by `verify-evidence`: `repository` (matching `record["repository"]`), `source == "github_actions_rest"`, `generated_at_utc` (valid RFC 3339 UTC timestamp), and `workflows_queried` containing both `".github/workflows/verifier-c5-mutation.yml"` and `".github/workflows/verifier-c5-mutation-scoped.yml"`. In `verify-evidence`, `--history["runs"]` MUST contain every cited campaign (`acceptance_campaign`, `full_suite_campaign`, and scoped `baseline_campaign`); omitting any cited campaign (or passing an empty `runs: []`) fails closed with exit `1` (`history_missing_cited_campaign`).
- `status` in `("queued", "in_progress", "waiting", "requested", "pending", "completed")`.
- `conclusion`: `null` when `status != "completed"`; otherwise in `("success", "failure", "cancelled", "timed_out", "skipped", "neutral", "action_required", "startup_failure")`.
- `completed_at_utc`: `null` when `status != "completed"`; valid RFC 3339 UTC timestamp when `status == "completed"`.
- `suite`: `"fast"`, `"full"`, or `null` (unknown).
- `measurement_complete`, `break_passed`: `bool` or `null` (permitted `null` only for active runs, pre-schema runs, or non-matching runs whose summary artifact was not inspected).
- `selected_targets`: `null` for `verifier-c5-mutation.yml`; non-empty list of target keys for `verifier-c5-mutation-scoped.yml` when known (or `null` if unknown).
- `baseline`: `null` for `verifier-c5-mutation.yml`; `{"run_id": int, "run_attempt": int, "commit": "<40 hex>"}` for completed `verifier-c5-mutation-scoped.yml` (or `null` if unknown).
- `equivalence_proved`: bool (`true` permitted only when `workflow_path == ".github/workflows/verifier-c5-mutation.yml"`, `suite == "full"`, `status == "completed"`, `conclusion == "success"`, `measurement_complete is True`, `break_passed is True`).
- Any malformed structure, duplicate `(run_id, run_attempt)`, or unknown field type exits `2` (`invalid_json`).

#### `--findings FILE` input schema (`schema: 1`, mandatory for `verify-evidence`, PR 2)

```json
{
  "schema": 1,
  "repository": "collaborationwithothers/eventhubs-kafka-dotnet",
  "audited_at_utc": "2027-01-02T12:00:00Z",
  "source": "github_open_issues_audit",
  "open_issues_checked": [1155],
  "findings": [
    {
      "id": "F-2027-01",
      "status": "open",
      "summary": "Short factual description of the verifier defect.",
      "affected_commits": ["<40 hex>"],
      "affected_fingerprints": ["<64 hex>"],
      "affected_paths": {"src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Handler.cs": "<64 hex or null>"},
      "resolution_decision": null
    }
  ]
}
```

Field rules and independent source for `--findings FILE`:
- Independent source & producing step: produced at verdict preparation by auditing trusted open repository issues via read-only GitHub REST `GET /repos/{owner}/{repo}/issues?state=open&per_page=100&page=N` (capped at `MAX_ISSUE_PAGES = 10` pages, 1,000 issues; excluding pull requests via absence of `pull_request` key and filtering out untrusted authors per AGENTS.md hard safety rule 12) for any credible verifier defect affecting `experiment.source_commit`, recording the checked issue numbers and audit timestamp even when `findings` is `[]`.
- Required top-level provenance fields: `repository` (MUST equal `record["repository"]`), `source == "github_open_issues_audit"`, `audited_at_utc` (valid RFC 3339 UTC timestamp MUST be `>=` the verified `campaign.json` `runs.coordinator.created_at` timestamp of both `acceptance_campaign` and `full_suite_campaign`; a stale audit predating either campaign fails closed with exit `1`, `findings_audit_invalid`), and `open_issues_checked` (JSON array of unique positive integer issue numbers).
- `id`: non-empty string, unique across `findings`.
- `status`: `"open"` or `"resolved"`. When `"resolved"`, `resolution_decision` MUST be a non-empty string.
- `summary`: non-empty string.
- `affected_commits`: list of 40-lowercase-hex SHAs.
- `affected_fingerprints`: list of 64-lowercase-hex SHAs.
- `affected_paths`: JSON object mapping repo-relative path string -> 64-lowercase-hex blob SHA-256 (matches only if `experiment.source_commit` has that exact blob SHA-256 at that path) OR `null` (matches any version of that path present in `experiment`'s `shared_inputs`, `target_sources`, or `publication_inputs`).
- Fail-closed global rule: an `"open"` finding where `affected_commits == []`, `affected_fingerprints == []`, AND `affected_paths == {}` is treated as an unscoped open verifier defect and blocks publication (`open_verifier_finding`).
- Any malformed entry or missing top-level provenance field exits `2` (`invalid_json`).

#### `--candidate FILE` input schema (PR 2)

Accepts either:
1. A single verifier candidate JSON object (`{"source_commit": "<40 hex>", "image_digests": {"verifier": "sha256:<64 hex>", ...}, ...}`), or
2. A publication result JSON object containing a non-empty `"candidates"` object mapping configuration names (e.g. `"C0"`, `"C1"`) to candidate objects, each carrying `"source_commit"` and `"image_digests.verifier"` (matching `results/A06/2027-01-01.json` lines 702-715). Every entry under `"candidates"` MUST agree with `experiment.source_commit` and `experiment.verifier_image_digest`.

#### `--artifact-catalog FILE` input schema (`schema: 1`, mandatory for `verify-evidence`, PR 2)

```json
{
  "schema": 1,
  "runs": {
    "52617743327": {
      "head_sha": "<40 hex>",
      "artifacts": [
        {
          "id": 1,
          "name": "c5-summary-52617743327-1",
          "digest": "sha256:<64 hex>",
          "expired": false,
          "size_in_bytes": 12345,
          "workflow_run": {"id": 52617743327, "head_sha": "<40 hex>"}
        }
      ]
    }
  }
}
```

`--artifact-catalog FILE` is mandatory for `verify-evidence` (sourced from GitHub Actions `GET /repos/{owner}/{repo}/actions/runs/{run_id}/artifacts` for `acceptance_campaign.run_id`, `full_suite_campaign.run_id`, and scoped `baseline_campaign.run_id`; omitting it exits `2` with `invalid_argument`). `verify-evidence` independently checks every `summary_artifact` and `shard_artifacts` entry (`id`, `name`, `digest`, `expired`, `workflow_run.id`, `workflow_run.head_sha`) against this external catalog and treats the catalog's `digest` and `expired` values as authoritative (never validating a zip solely against a digest copied from `--record`).

#### `--durable-receipt FILE` (and committed `durable_receipt_commit_path`) input schema (`schema: 1`, optional unless any artifact is expired, PR 2)

```json
{
  "schema": 1,
  "repository": "collaborationwithothers/eventhubs-kafka-dotnet",
  "campaigns": [
    {
      "run_id": 52569151756,
      "run_attempt": 1,
      "commit": "<40 hex>",
      "suite": "full",
      "summary_sha256": "<64 hex>",
      "campaign_sha256": "<64 hex>",
      "prove_sha256": "<64 hex when suite == 'full', else null>",
      "excluded_list_sha256": "<64 hex when suite == 'full', else null>",
      "shard_report_sha256s": {"<shard>": "<64 hex>"}
    }
  ]
}
```

Field rules for durable receipts:
- Loaded from `--durable-receipt FILE` when that CLI flag is passed; otherwise, if `--record` carries a non-null `durable_receipt_commit_path`, loaded strictly from `git show <main_ref>:<durable_receipt_commit_path>` (an absent or uncommitted path does not count as a receipt and triggers `evidence_expired_or_unavailable` if any artifact is expired; invalid path syntax with `..` or leading `/` exits `2` with `invalid_json`).
- Strict JSON (`schema == 1`, non-empty `repository`, `campaigns` array with unique `(run_id, run_attempt)` positive ints, 40-hex `commit`, `suite` in `("fast", "full")`, 64-hex `summary_sha256` and `campaign_sha256`, and when `suite == "full"`: 64-hex `prove_sha256`, 64-hex `excluded_list_sha256`, and non-empty object `shard_report_sha256s` mapping shard names to 64-hex digests; `null` for those three fields when `suite == "fast"`). Any malformed receipt JSON exits `2` with `invalid_json`.

#### `--retry-auth-file FILE` / `--retry-auth-comment-id INT` schema (optional for `check-dispatch`, PR 2)

```json
{
  "id": 8309999999,
  "html_url": "https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1155#issuecomment-8309999999",
  "user": {"login": "haripraghash"},
  "author_association": "OWNER",
  "created_at": "2027-01-02T12:00:00Z",
  "updated_at": "2027-01-02T12:00:00Z",
  "body": "## Decision\n\nMutation retry: mode=rerun_failed_jobs run_id=53161229687 next_attempt=2 suite=fast\n",
  "reactions": []
}
```

Field and validation rules for retry authorization (applied identically whether loaded from `--retry-auth-file FILE` or fetched via read-only GitHub REST `GET /repos/{owner}/{repo}/issues/comments/{id}` in `--repository` mode):
- Trusted author (`scripts/decision-log.py` lines 16-62): `user.login.lower()` in `("haripraghash", "haripraghash-bot")` AND `author_association` in `("OWNER", "MEMBER", "COLLABORATOR")`, with `html_url` matching `https://github.com/{repository}/(issues|pull)/\d+#issuecomment-{id}`.
- Heading (`scripts/decision-log.py` lines 63-66): first non-empty line (stripped of leading spaces) starts with `## Decision` or `## Approval`.
- Binding line (separating in-place re-run of failed jobs from a brand-new `workflow_dispatch`): body contains ONE exact standalone line in one of two forms:
  1. **In-place re-run of failed jobs (preserves original `run_id` and `head_sha`, increments attempt):**
     `Mutation retry: mode=rerun_failed_jobs run_id=<int> next_attempt=<int> suite=<fast|full>` (plus ` targets=<comma-separated canonical targets>` when `--targets` is requested), where `run_id` equals `latest_failed_run.run_id`, `next_attempt` equals `latest_failed_run.run_attempt + 1`, `next_attempt <= 5`, `total_applicable_attempts < 5`, and `latest_failed_run` is NOT a genuine threshold failure (`measurement_complete is True and break_passed is False`). Unlocks `action: "rerun_authorized"`.
  2. **Brand-new `workflow_dispatch` on current `main` (new `run_id` starting at attempt 1):**
     `Mutation retry: mode=new_dispatch after_run_id=<int> suite=<fast|full>` (plus ` targets=<comma-separated canonical targets>` when `--targets` is requested), where `after_run_id` equals `latest_failed_run.run_id` and `total_applicable_attempts < 5` (across all completed applicable runs for `(head_fingerprint_sha256, suite)`). Unlocks `action: "dispatch_required"`.
- Timestamp: `created_at` is valid RFC 3339 UTC and `created_at >= latest_failed_at` (where `latest_failed_at` is `completed_at_utc` in `--history` mode or `updated_at` in `--repository` mode, so a pre-existing comment written before the failure never authorizes retrying it).
- Optional confirmation: if the body contains a standalone line `Confirmation: thumbs-up required`, a `+1` reaction by `haripraghash` with `reaction.created_at >= comment.updated_at` MUST be present (fetched from `GET /repos/{owner}/{repo}/issues/comments/{id}/reactions?per_page=100&page=1` in `--repository` mode, failing closed with `api_unavailable_or_incomplete` if reactions exceed 100 or HTTP fails; read from `reactions` array in `--retry-auth-file` mode).

#### `verify-evidence` output (`schema: 1`, PR 2)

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

#### `coverage-status` output (`schema: 1`, PR 2)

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

#### `check-dispatch` output (`schema: 1`, PR 2)

```json
{
  "action": "reuse_in_flight",
  "authorized_retry": null,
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
    "failed_or_cancelled_runs": 0,
    "latest_run_attempts": 0,
    "max_attempts": 5,
    "remaining_reruns_for_latest_run": 5,
    "remaining_total_attempts": 5,
    "total_applicable_attempts": 0
  },
  "schema": 1,
  "suite": "fast",
  "suite_confirmed": true
}
```

`"suite_confirmed"` is `true` for `"reuse_completed"` and `"reuse_in_flight"`, `false` for `"wait_for_in_flight"` (never satisfying campaigns-first), and `null` when `matching_run` is `null` (fresh `"dispatch_required"`). When an authorized retry unlocks `"rerun_authorized"`, `"authorized_retry"` is `{"mode": "rerun_failed_jobs", "comment_id": <int>, "comment_url": "<url>", "for_run_id": <int>, "next_attempt": <int>}`. When an authorized retry unlocks `"dispatch_required"`, `"authorized_retry"` is `{"mode": "new_dispatch", "comment_id": <int>, "comment_url": "<url>", "after_run_id": <int>, "next_attempt": 1}`.

### 4. Closed list of failure and blocking reason names

Fatal error names (exit `2`, stderr `c5_publication: <name>: <detail>`):
- `invalid_argument`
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
- `history_missing_cited_campaign`
- `findings_audit_invalid`
- `open_verifier_finding`
- `retry_cap_exceeded`
- `unauthorized_retry`

### 5. Exact policy wording for PR 3

1. **`docs/agents/factory-scenarios.md` (`## Evidence pack`, line 20)**:
   Amend the end of the mutation acceptance paragraph (preserving all two-tier scoped/full eligibility rules, weekly full-sweep rule, 60% threshold, and full-suite equivalence proof) to adopt the standing rule and campaigns-first ordering:
   - Mutation campaigns qualify the exact publication-grade mutation inputs they measured, verified across distinct immutable `main` commits by `tests/Parchwell.Verifier.Tests/Mutation/c5_publication.py compare-inputs` (which reuses `c5_runtime.py` input discovery and separately covers raw runner, workflow matrix, exclusion list, campaign, projection, recovery, scoped, runtime helper, and equivalence-proof files).
   - **Campaigns-first ordering and two-checkpoint verification:** Because mutation workflows execute only on current `main`, before dispatching a scientific scenario experiment whose verdict relies on mutation acceptance, ensure EACH suite (`fast` and `full`) independently has a confirmed campaign on inputs equal to current `main`: either `c5_publication.py check-dispatch` returns `reuse_completed` (`suite_confirmed: true`) or `reuse_in_flight` (`suite_confirmed: true`), OR the session itself dispatches the missing campaign with that explicit `suite` input and records its run ID and `head_sha` (matching A06 on `9162c07c`, where `fast` was complete, `full` was dispatched at `2027-01-01T16:47:17Z`, and the experiment was dispatched at `2027-01-01T16:48:09Z`). **`wait_for_in_flight` (`suite: null`, `suite_confirmed: false`) NEVER satisfies campaigns-first for either suite:** if an active run's suite is unknown via GitHub REST, wait for it to finish so `check-dispatch` inspects its `summary.json` (and dispatch the missing suite if needed) before dispatching the experiment. Immediately before dispatching the experiment (Checkpoint 1), run `c5_publication.py compare-inputs` between BOTH campaign commits and current `origin/main`; if either differs, DO NOT dispatch the experiment (re-confirm or dispatch campaigns for current `main` first). Immediately after GitHub creates the experiment run and exposes its actual `head_sha` (Checkpoint 2), repeat `compare-inputs` between BOTH campaign commits and that actual `experiment.source_commit`; if either differs because a mutation-input merge raced into the dispatch window, note the mismatch immediately rather than relying on an unmatched run (dispatching matching campaigns if `main` still equals `experiment.source_commit`, or stopping and handing off to Hari if `main` has moved on). **Subsequent merges to `main`, including mutation-input merges, are free only after Checkpoint 2 passes.** Trade-off: mutation campaign runner time is spent even if the scientific experiment later fails.
   - **Post-start campaign failure recovery:** If an in-flight campaign later fails, cancels, or ends incomplete after the experiment starts:
     1. For a lost shard or cancelled/interrupted job (NOT a genuine threshold or equivalence failure), first recover in place by re-running failed jobs of the original campaign run under `docs/operations/verifier-mutation.md` line 42 (at most four re-runs, attempt 5 at most, within GitHub's 30-day re-run window). Because GitHub Actions re-runs preserve the exact original `GITHUB_SHA` and `GITHUB_REF`, this recovers the campaign on `experiment.source_commit` even after later mutation-input merges on `main` (verified by run `46219723157` attempt 2 at `94c40bda`).
     2. For a genuine threshold failure (`break_passed: false`) or equivalence failure (`lost` non-empty), re-running failed jobs cannot fix the defect; stop, open a fix issue, and do not publish.
     3. When in-place re-run is unavailable or exhausted (attempt 5 reached or >30 days old): (a) if `compare-inputs` confirms current `main` still equals `experiment.source_commit`, obtain retry authorization (`Mutation retry: mode=new_dispatch ...`) within the 5-attempt total cap for that fingerprint and dispatch a replacement campaign on current `main` without rerunning Azure; (b) if a mutation-input merge has since landed on `main` (`compare-inputs` returns `equivalent: false`), no fresh `main` dispatch can match `experiment.source_commit` (`verify-evidence` fails closed with `inputs_not_equivalent`), so stop and hand off to Hari to choose either a new scientific experiment on the newly qualified `main` commit (under its own Azure dispatch authority) or an explicit individual exception decision by Hari (as in K04 approval `8114571240`).
   - A scientific evidence pack binds its mutation acceptance and full-suite equivalence evidence to the experiment's immutable `source_commit`, `workflow_run_id`, `run_attempt`, and `verifier_image_digest`, validated by running `tests/Parchwell.Verifier.Tests/Mutation/c5_publication.py verify-evidence` with all five mandatory independent inputs: `--record`, `--candidate` (from the experiment's results/candidate output), `--artifact-catalog` (from GitHub Actions `/runs/{run_id}/artifacts`), `--history` (produced by `c5_publication.py export-history --repository OWNER/REPO --target-commit <experiment.source_commit>` containing every cited campaign), and `--findings` (produced by auditing trusted open repository issues via GitHub REST with `audited_at_utc` and `open_issues_checked`), plus `--durable-receipt` or a committed `durable_receipt_commit_path` on `main` if any artifact is expired.
   - Subsequent merges to `main`, including merges that change mutation inputs, do not invalidate independently qualified historical evidence solely because `main` advanced, and a verdict pull request rebased onto newer `main` retains the experiment's actual `source_commit` and measurement identities.
   - A later `main` commit that modifies any mutation input requires its own applicable mutation coverage (`tests/Parchwell.Verifier.Tests/Mutation/c5_publication.py coverage-status`) before any scientific experiment executed at or after that commit may rely on mutation acceptance.
   - Publication remains blocked whenever inputs differ, verifier image provenance is missing or mismatched, a required campaign or shard artifact is missing, expired without durable verified retention, failed, or incomplete, the 60% break threshold or full-suite equivalence proof (recomputed from verified full-campaign shard reports or bound by durable receipt shard hashes) fails, the exclusion list changed without a fresh proof, `--history` omits a cited campaign or shows a newer failed/incomplete applicable campaign (no selecting an older passing campaign over a newer failure), `--findings` is stale or reports an open finding affecting the experiment's verifier (triggering reassessment and escalation to Hari).
   - Control sessions and plans do not hold otherwise eligible merges or monitor the merge queue solely to preserve mutation campaign or publication continuity.
2. **`docs/agents/factory-control.md` (`## Control session`, after `**Separate smoke and science.**`, line 77)**:
   Add a `**Mutation campaigns.**` paragraph (owner of the rule remains `docs/agents/factory-scenarios.md` "Evidence pack", which this paragraph cites):
   - Never hold otherwise eligible merges or monitor the merge queue solely to preserve mutation campaign or publication continuity (`docs/agents/factory-scenarios.md` "Evidence pack").
   - Follow campaigns-first ordering and its two `compare-inputs` checkpoints (`docs/agents/factory-scenarios.md` "Evidence pack"): before dispatching a scientific scenario run, run `tests/Parchwell.Verifier.Tests/Mutation/c5_publication.py check-dispatch` against live `main` history for BOTH `fast` and `full` (never treating `wait_for_in_flight` with `suite_confirmed: false` as confirmation of either suite), confirm or dispatch both suites, run `compare-inputs` against current `main` immediately before experiment dispatch and again against the experiment run's actual `head_sha` once created (merges are free only after that second comparison passes), use in-place failed-job re-runs first for lost shards/cancelled jobs within `docs/operations/verifier-mutation.md` line 42 before escalating, and pass `--retry-auth-comment-id` to `check-dispatch` for any approved retry (`mode=rerun_failed_jobs` or `mode=new_dispatch`, within the 5-attempt cap).
   - Bind each verdict's mutation evidence to the scientific experiment's immutable `source_commit` and `verifier_image_digest` using `c5_publication.py verify-evidence` with all five mandatory independent inputs (`--record`, `--candidate`, `--artifact-catalog`, `--history` from `c5_publication.py export-history`, and `--findings` from the open-issues audit); assess later `main` changes separately with `c5_publication.py coverage-status`.
3. **`docs/operations/verifier-mutation.md` (`### Full-suite check before publication`, lines 892-905)**:
   - Update step 1 to remove the requirement that fast and full campaigns share the exact same commit SHA and remove the blanket merge-hold assumption: allow different `main` commits when `c5_publication.py compare-inputs` returns `equivalent: true`, adopt campaigns-first ordering with both `compare-inputs` checkpoints (`wait_for_in_flight` never confirms a suite) and in-place failed-job re-run recovery (citing line 42), and require `c5_publication.py check-dispatch` (with `--retry-auth-comment-id` for authorized `mode=rerun_failed_jobs` or `mode=new_dispatch` retries) before dispatching.
   - Add a `### Publication-grade equivalence and experiment-bound evidence` subsection documenting all six `c5_publication.py` subcommands (`fingerprint`, `compare-inputs`, `export-history`, mandatory five-input `verify-evidence` with shard-report `prove` recomputation, `coverage-status`, `check-dispatch` with `rerun_authorized` vs `dispatch_required`), the exact producing steps for `--history` (`export-history`), `--findings` (open-issues REST audit), `--artifact-catalog`, and `--candidate`, durable retention across the 90-day GitHub Actions artifact retention window, and the Phase 3 evaluation explaining why separate `fast` and `full` dispatches are retained.
4. **`docs/engineering/startup-budgets.md`**:
   - Update the three `control-session` cell `budget` integers (`claude-code`, `codex`, `antigravity`) to the exact values printed by `python3 -I scripts/startup-bytes.py measure`. No `reads` entry is removed or changed.

## Requirements

### PR 1: `mutation-input-equivalence`

- **R1 (Immutable `main` commit validation)**: WHEN `fingerprint` or `compare-inputs` receives a commit that is not a 40-lowercase-hex SHA, does not resolve to a commit object, or is not an ancestor of `--main-ref` (or when `--main-ref` cannot be resolved or git history is shallow/missing for the commit), THEN it exits `2` with `invalid_commit`, `commit_not_on_main`, or `missing_history` and writes no output file.
- **R2 (Single-source input discovery reuse with explicit `repo_root`)**: WHEN `fingerprint` discovers shared project dependencies, verifier tests (including `Component/MutationExcluded/**/*.cs`), fixtures, scenario profiles, included `scenarios/*/scenario.yaml`, `docs/operations/a01-runtime-limits.json`, `.csproj`, `.props`, `.targets`, `NuGet.config`, `packages.lock.json`, `global.json`, `.config/dotnet-tools.json`, `xunit.runner.json`, and target sources at commit `C`, THEN it parses `TARGETS` and `PRIMARY_CUTS` from `C:tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py` via AST without executing historical code and delegates project closure and input discovery to `c5_runtime.input_maps(C, declared_targets=TARGETS, repo_root=repo_root)` without mutating `os.getcwd()` or sharing cache entries across distinct repository roots.
- **R3 (Un-normalized publication-grade inputs)**: WHEN `fingerprint` hashes inputs at commit `C`, THEN it uses raw blob SHA-256 bytes (never `execution_runner`, `execution_workflow`, or `campaign_validator_is_reviewed` normalization) for `c5_workflow.py`, `.github/workflows/verifier-c5-mutation.yml`, and `c5_campaign.py`, and records raw blob SHA-256 bytes for all six required `publication_inputs`: `c5-fast-suite-excluded.json`, `c5_equivalence.py`, `c5_recovered_artifacts.py`, `c5_scoped.py`, `c5_runtime.py`, and `.github/workflows/verifier-c5-mutation-scoped.yml`.
- **R4 (Contract cross-consistency)**: WHEN `stryker-c5-config.json` `mutate` differs from `TARGETS` paths, `thresholds.break < 60`, `verifier-c5-mutation.yml` matrix is empty, exceeds 256 shards, references an undeclared target, or omits a declared target, `build_parts(TARGETS, PRIMARY_CUTS)` fails, or `c5-fast-suite-excluded.json` fails `c5_equivalence.read_excluded` rules, THEN `fingerprint` exits `2` with `inconsistent_mutation_contract`, `invalid_runner_declaration`, `invalid_json`, or `invalid_excluded_list`.
- **R5 (Unsupported structure fail-closed)**: WHEN `c5_runtime.project_closure` or `c5_runtime.input_maps` raises `ValueError` or `ET.ParseError` (for example unsupported `.csproj` inclusion, namespaced build XML, missing referenced project, or missing target source), THEN `fingerprint` and `compare-inputs` exit `2` with `unsupported_project_structure` or `missing_publication_input`.
- **R6 (Deterministic comparison across intervening merges)**: WHEN `compare-inputs` compares two valid `main` commits `A` and `B`, THEN it returns exit `0` with `"equivalent": true` and empty difference lists if and only if all six sections (`shared_inputs`, `target_sources`, `publication_inputs`, `declared_targets`, `primary_cuts`, `workflow_matrix`) and `input_fingerprint_sha256` match identically; otherwise it returns exit `1` with `"equivalent": false` and exact sorted `added`, `changed`, and `removed` entries per section (detecting added, deleted, renamed, and retargeted inputs and reporting `equivalent: false` even when `runtime_maps_equal` is `true`).
- **R7 (Non-mutation merges ignored)**: WHEN commits `A` and `B` differ only in documentation, factory scripts/skills outside mutation inputs, Terraform/infrastructure, `results/`, `scenarios/*/expected.yaml`, `c5-runtime-qualification.json`, `c5_publication.py`, `test_c5_*.py`, or `tests/Parchwell.Verifier.Tests/Mutation/layout/`, THEN `compare-inputs` exits `0` with `"equivalent": true`.

### PR 2: `mutation-evidence-binding`

- **R8 (Experiment provenance binding and mandatory candidate verification)**: WHEN `verify-evidence` validates an evidence record, THEN `--candidate FILE` is mandatory (omitting it exits `2` with `invalid_argument` and writes no `--output` file). It requires non-empty valid `experiment.workflow_run_id` (positive int), `experiment.run_attempt` (positive int), `experiment.source_commit` (valid `main` ancestor commit), and `experiment.verifier_image_digest` (`sha256:<64 hex>`), verifies `scenario_definition` and `expected_outcome` blobs at `experiment.source_commit` match their recorded SHA-256 digests, and verifies every candidate entry in `--candidate` (`source_commit` and `image_digests.verifier`, either at top level or across every entry under `candidates`) matches `experiment.source_commit` and `experiment.verifier_image_digest`; any missing or mismatched field adds `experiment_provenance_missing` or `experiment_provenance_mismatch` and fails with exit `1`.
- **R9 (Rebased verdict preservation)**: WHEN `experiment.rebased_verdict_head` is present and non-null, THEN `verify-evidence` verifies it is a valid `main` commit descending from `experiment.source_commit` and evaluates mutation equivalence against `experiment.source_commit` (NOT `rebased_verdict_head`), so later mutation-input merges between `experiment.source_commit` and `rebased_verdict_head` do not invalidate independently qualified historical evidence.
- **R10 (Input equivalence for both campaigns)**: WHEN `verify-evidence` validates `acceptance_campaign` and `full_suite_campaign`, THEN it runs `compare-inputs` between `experiment.source_commit` and `acceptance_campaign.commit` AND between `experiment.source_commit` and `full_suite_campaign.commit`; if either is not equivalent (even when mutation scores or `c5_runtime.input_maps` match), it adds `inputs_not_equivalent` and returns exit `1`. Operational disclosure: because workflows run only on `main`, an input-changing merge between an experiment and a later campaign dispatch causes R10 to reject the pair with `inputs_not_equivalent` (for example K04's experiment at `2ac3be69773487fec0fe02e56945d94a925bd5b4` vs its post-PR-#1047 full campaign at `78819d6ba450e1d67b5fc7804b46aa412be8091f`, which differed in 12 inputs and relied on Hari's individual exception `8114571240`); PR 3's campaigns-first ordering prevents this race on future experiments.
- **R11 (Campaign completeness, threshold, manifest, shard integrity, and mandatory external artifact catalog)**: WHEN `verify-evidence` validates `acceptance_campaign`, `full_suite_campaign`, and (if scoped) `baseline_campaign`, THEN `--artifact-catalog FILE` is mandatory (omitting it exits `2` with `invalid_argument` and writes no `--output` file). For each campaign it checks: `repository`, `workflow_path`, `commit`, `run_id`, `run_attempt`, `suite` (`fast` for acceptance/baseline, `full` for full-suite); strict JSON `summary.json` matching `summary_sha256` with `commit == campaign.commit`, `run_id == str(campaign.run_id)`, `run_attempt == str(campaign.run_attempt)`, `suite == campaign.suite`, `measurement_complete is True`, `break_passed is True`, `incomplete_reasons == []`, `100 * numerator >= 60 * denominator`, `denominator > 0`, and `campaign_manifest_sha256 == campaign_sha256`; strict JSON `campaign.json` matching `campaign_sha256` with `incomplete_reasons == []` validated via `c5_campaign.validate_manifest` (for full workflow) or the pinned scoped `campaign.json` schema (for scoped workflow, deriving expected physical shards from `campaign.commit`'s `TARGETS`/`PRIMARY_CUTS`/`workflow_matrix`) preserving lost-shard schema 2 attempt origins and `attempt <= 5`; exact shard artifact set matching `campaign.json["shards"]` with valid `name`, `digest`, and `summary.json["shards"][shard]["report_sha256"]` (valid 64-hex) for `acceptance_campaign` and `full_suite_campaign` (`baseline_campaign` verifies `summary_artifact`, `summary.json`, and `campaign.json` against `--artifact-catalog` and R13 without requiring `shard_artifacts`); every campaign's `run_id` MUST exist in `--artifact-catalog["runs"]` with `head_sha == campaign.commit`, and every `summary_artifact` and (for `acceptance_campaign` and `full_suite_campaign`) `shard_artifacts` entry MUST match the external catalog's `id`, `name`, `digest`, `expired`, `workflow_run.id`, and `workflow_run.head_sha` (treating the catalog's `digest` and `expired` values as authoritative); and whenever any shard `zip_path` is supplied (which is mandatory for every shard of `full_suite_campaign` when catalog `expired is False`), verifying `sha256(zip_path) == catalog_digest`, rejecting unsafe zip member paths (`..`, absolute paths, or symlinks), and verifying `stryker/reports/mutation-report.json` inside the zip matches `summary.json["shards"][shard]["report_sha256"]`. Any failure or contradiction adds the exact blocking reason (`campaign_incomplete`, `campaign_threshold_failed`, `campaign_identity_mismatch`, `manifest_invalid`, `shard_evidence_incomplete`, `artifact_digest_mismatch`) and returns exit `1`.
- **R12 (Full-suite equivalence proof bound to verified full-campaign shard reports and exclusion list)**: WHEN `verify-evidence` validates `equivalence_proof`, THEN it verifies:
  - `full_suite_campaign.workflow_path == ".github/workflows/verifier-c5-mutation.yml"` and `suite == "full"` (rejecting any scoped campaign as full-suite proof with `scoped_full_proof_disallowed`).
  - `equivalence_proof.full_run_id == full_suite_campaign.run_id`, `equivalence_proof.full_run_attempt == full_suite_campaign.run_attempt`, and `equivalence_proof.shard_report_sha256s` equals `{shard: summary["shards"][shard]["report_sha256"]}` for every shard in `full_suite_campaign`'s `campaign.json["shards"]` (else `equivalence_proof_invalid`).
  - `excluded_list_sha256` equals both `full_suite_campaign`'s and `experiment.source_commit`'s committed `c5-fast-suite-excluded.json` SHA-256 (else `excluded_list_mismatch`).
  - Strict JSON `prove.json` matches `prove_sha256` with `schema == 1`, `status == "equivalent"`, `lost == []`, `reports > 0`, and integer (non-bool) `excluded == len(committed_excluded_list)` where `committed_excluded_list` is parsed from `experiment.source_commit:tests/Parchwell.Verifier.Tests/Mutation/c5-fast-suite-excluded.json` (rejecting non-empty `lost` with `equivalence_lost_kills`, missing/wrong-type `excluded` or malformed/non-equivalent proof with `equivalence_proof_invalid`, and integer `excluded != len(committed_excluded_list)` with `excluded_list_mismatch`).
  - **Cryptographic proof binding to full-campaign shard reports**: whenever `full_suite_campaign`'s shard artifacts are unexpired in `--artifact-catalog` (or whenever all `full_suite_campaign.shard_artifacts[i].zip_path` exist locally), extract every `*mutation-report.json` member safely from the catalog-digest-verified shard zips into a temporary directory, run `c5_equivalence.prove(...)` against `experiment.source_commit`'s committed `c5-fast-suite-excluded.json`, and require (i) recomputed `status == "equivalent"` and `lost == []` (else `equivalence_lost_kills` / `equivalence_proof_invalid`), AND (ii) deep equality `loaded_prove == recomputed_prove` across all seven fields (`schema`, `status`, `reports`, `killed`, `excluded`, `lost`, `timeouts`; else `equivalence_proof_invalid`, rejecting any proof taken from a different campaign). Whenever `full_suite_campaign`'s shard artifacts are expired in `--artifact-catalog` and local shard zips are absent, require the verified independent durable receipt (R13) to bind exact `prove_sha256`, `excluded_list_sha256`, AND `shard_report_sha256s` matching `summary.json["shards"][shard]["report_sha256"]` for every shard (else `evidence_expired_or_unavailable` / `equivalence_proof_invalid`).
  - Copies `prove.json`'s `timeouts` list verbatim into `timeout_identities` for disclosure.
- **R13 (Artifact expiration and independent durable retention)**: WHEN `verify-evidence` validates `acceptance_campaign`, `full_suite_campaign`, and (if scoped) `baseline_campaign`, THEN `--artifact-catalog`'s `expired` and `digest` fields are authoritative:
  - Whenever catalog `expired is False` for `summary_artifact`, `summary_artifact.zip_path` MUST exist as a regular file, its SHA-256 MUST equal the external catalog's `digest`, and the `summary.json` and `campaign.json` members extracted from `summary_artifact.zip_path` MUST match `summary_sha256` and `campaign_sha256` (failing closed with `evidence_expired_or_unavailable` or `artifact_digest_mismatch` otherwise), even if an independent durable receipt is also supplied. Likewise, whenever catalog `expired is False` for `full_suite_campaign`'s shard artifacts, every shard `zip_path` MUST exist and hash-match its catalog `digest` for R12 recomputation.
  - Whenever catalog `expired is True` for `summary_artifact` OR any entry in `shard_artifacts`, eligibility is permitted ONLY when an independent durable receipt (supplied via `--durable-receipt FILE` or verified as an immutable committed blob at `--main-ref` via `durable_receipt_commit_path`, never an unverified string or boolean inside `--record`) has `repository == record.repository` and contains a `campaigns` entry binding exact `(run_id, run_attempt, commit, suite, summary_sha256, campaign_sha256)`, and for `full_suite_campaign`, exact `prove_sha256 == equivalence_proof.prove_sha256`, `excluded_list_sha256 == equivalence_proof.excluded_list_sha256`, and `shard_report_sha256s` matching `summary.json["shards"][shard]["report_sha256"]` for every shard, AND local `summary_path`, `campaign_path`, and (for `full_suite_campaign`) `prove_path` all exist as regular files whose SHA-256 digests match `summary_sha256`, `campaign_sha256`, and `prove_sha256` (else fails closed with `evidence_expired_or_unavailable` or `artifact_digest_mismatch`).
- **R14 (Scoped acceptance provenance, commit-scoped guards, and verified-manifest weekly sweep)**: WHEN `acceptance_campaign.workflow_path == ".github/workflows/verifier-c5-mutation-scoped.yml"`, THEN `verify-evidence` requires `baseline_campaign` to be a passing complete full `verifier-c5-mutation.yml` run on a `main` ancestor commit of `acceptance_campaign.commit` with `baseline_campaign.suite == acceptance_campaign.suite` (verified against `--artifact-catalog` and R13 just like the primary campaigns), runs `c5_scoped.verify_scoped_guards(baseline_commit, scoped_commit, selected_targets, baseline_targets, repo_root=repo_root, declared_targets=scoped_targets_at_commit)` (using PR 2's optional `declared_targets` parameter so historical scoped runs never depend on `HEAD`'s `c5_workflow.TARGETS`; rejecting guarded changes with `scoped_guard_failed` and uncovered changed/added targets with `scoped_target_uncovered`), verifies `summary.json` `scope == "targets"` and baseline binding (`scoped_baseline_invalid`), and reads `baseline_ts` and `scoped_ts` from their verified `campaign.json` manifests (`first_created_at` for schema 2 else `created_at`) requiring `0 <= (scoped_ts - baseline_ts).total_seconds() <= 604800` (else `periodic_full_sweep_due` or `scoped_baseline_invalid` when `scoped_ts < baseline_ts`).
- **R15 (Mandatory anti-cherry-picking, cited-campaign completeness, `export-history` producer, and pre-schema history handling)**: WHEN `verify-evidence` runs, THEN `--history FILE` is mandatory (omitting it exits `2` with `invalid_argument` and writes no `--output` file). It validates top-level provenance (`repository == record["repository"]`, `source == "github_actions_rest"`, valid `generated_at_utc`, and `workflows_queried` covering both `verifier-c5-mutation.yml` and `verifier-c5-mutation-scoped.yml`; missing or malformed provenance exits `2` with `invalid_json`), and verifies that EVERY cited campaign (`acceptance_campaign`, `full_suite_campaign`, and scoped `baseline_campaign`) is present in `--history["runs"]` with matching `(run_id, run_attempt, workflow_path, commit, suite)`, `status == "completed"`, `conclusion == "success"`, `measurement_complete is True`, and `break_passed is True` (an empty `runs: []` or any omitted/contradicted cited campaign fails closed with exit `1`, adding `history_missing_cited_campaign`). For every entry in `--history["runs"]`, it validates `commit` against `--main-ref` in `--repo-root` (still exiting `2` on `invalid_commit`, `commit_not_on_main`, or `missing_history`, while `experiment.source_commit` and all cited campaign/baseline commits always require full `fingerprint()`). If a history entry's `commit` IS a valid `main` ancestor present in local Git history AND is provably pre-schema (missing at least one of the six `publication_inputs` at that commit OR containing retired `.github/workflows/verifier-c5-mutation-companion.yml`), it is classified as non-matching rather than aborting the scan with exit `2`; any post-schema commit that fails `fingerprint()` still exits `2`. Among matching completed `main` runs whose `commit` has `input_fingerprint_sha256 == experiment_fingerprint_sha256`, for both `fast` and `full` suites it orders them deterministically by `(completed_at_utc, run_id, run_attempt)`. If the latest completed run in that order is NOT passing and complete (`conclusion != "success"` or `measurement_complete is not True` or `break_passed is not True`), THEN `verify-evidence` adds `newer_applicable_campaign_failed` and returns exit `1`. Separately, `c5_publication.py export-history --repository OWNER/REPO --target-commit SHA [--include-run-id INT ...]` produces `--history FILE` via read-only GitHub Actions REST (bounded by `MAX_RUN_PAGES = 10` per workflow and `MAX_SUMMARY_INSPECTIONS = 10` matching/included runs per workflow, failing closed with exit `2` `api_unavailable_or_incomplete` on any HTTP/paging/cap error).
- **R16 (Mandatory later-finding invalidation vs isolation and audit provenance)**: WHEN `verify-evidence` runs, THEN `--findings FILE` is mandatory (omitting it exits `2` with `invalid_argument` and writes no `--output` file). It validates the pinned `--findings` schema including top-level audit provenance (`repository == record["repository"]`, `source == "github_open_issues_audit"`, valid RFC 3339 UTC `audited_at_utc`, and `open_issues_checked` list of unique positive ints; malformed or missing fields exit `2` with `invalid_json`), and requires `audited_at_utc` to be `>=` the verified `campaign.json` `runs.coordinator.created_at` timestamp of both `acceptance_campaign` and `full_suite_campaign` (a stale audit predating either campaign adds `findings_audit_invalid` and exits `1`). For every finding with `status == "open"`, if all three selectors (`affected_commits`, `affected_fingerprints`, `affected_paths`) are empty, OR `experiment.source_commit` is in `affected_commits`, OR `experiment_fingerprint_sha256` is in `affected_fingerprints`, OR any `(path, expected_sha)` in `affected_paths` matches `experiment.source_commit` (exact blob SHA-256 match when `expected_sha` is a 64-hex string, or path present in `experiment`'s `shared_inputs`, `target_sources`, or `publication_inputs` when `expected_sha` is `null`), THEN `verify-evidence` adds `open_verifier_finding` and returns exit `1`. Open findings targeting only a different implementation (such as a later commit or a blob SHA-256 absent at `experiment.source_commit`) and `"resolved"` findings do not block eligibility.
- **R17 (Current development coverage separation, pre-schema history handling, and strict scoped validation)**: WHEN `coverage-status` inspects `--head-commit` against `--history`, THEN it runs full `fingerprint()` on `--head-commit` (exit `2` on any failure) and classifies each `--history` entry using the same pre-schema rule as R15 (`invalid_commit`, `commit_not_on_main`, `missing_history`, or post-schema `fingerprint()` errors still exit `2`; valid local `main` ancestor commits provably missing any of the six `publication_inputs` or containing `.github/workflows/verifier-c5-mutation-companion.yml` are classified as non-matching and ineligible as post-schema baselines). It then checks whether the latest completed applicable campaign on `main` covers `--head-commit`'s `input_fingerprint_sha256`:
  - A completed `verifier-c5-mutation-scoped.yml` run `R` in `--history` is eligible to count as a covering campaign ONLY when ALL hold: `R.conclusion == "success"`, `R.measurement_complete is True`, `R.break_passed is True`, `R.commit` matches `head_fingerprint_sha256`, `R.selected_targets` is a non-null non-empty list of valid target keys at `R.commit`, `R.baseline` is a non-null object referencing an existing passing complete post-schema full `verifier-c5-mutation.yml` run `B` in `--history` whose `B.suite == R.suite`, `B.commit` is a `main` ancestor of `R.commit`, and `0 <= (R.completed_at_utc - B.completed_at_utc).total_seconds() <= 604800`, AND `c5_scoped.verify_scoped_guards(B.commit, R.commit, R.selected_targets, baseline_targets_at_B, repo_root=repo_root, declared_targets=run_targets_at_R)` passes without error. Any completed scoped run matching `head_fingerprint_sha256` that fails any of these checks fails closed and NEVER produces `status: "covered"`.
  - If a valid passing complete campaign (full `verifier-c5-mutation.yml`, or validated scoped run per above) matches `--head-commit`'s `input_fingerprint_sha256` (with no newer failed/incomplete campaign for that fingerprint and no overdue weekly full sweep `> 604800` s after scoped runs since the latest passing full campaign), it exits `0` with `status: "covered"`, `required_tier: "none"`, `required_targets: []`, `changed_inputs: []`, and `publication_full_proof_required` set to `false` iff a passing full `verifier-c5-mutation.yml` run with `suite == "full"` and `equivalence_proved is True` matches `--head-commit`'s fingerprint.
  - Otherwise it exits `1` with `status: "coverage_required"` and lists exact sorted `changed_inputs` relative to the latest passing post-schema full `verifier-c5-mutation.yml` baseline on an ancestor commit (or `"no_covering_campaign"` in `reasons` when no such ancestor full baseline exists). It computes `changed_targets` (target keys in `TARGETS` at `--head-commit` whose source changed or that are newly added since that baseline) and classifies `required_tier`:
    - `"scoped"` with `required_targets` in canonical `TARGETS` order ONLY when ALL hold: a verified passing post-schema ancestor full baseline exists, weekly full sweep is not overdue (`<= 604800` s), `c5_scoped.verify_scoped_guards(..., declared_targets=head_targets)` passes, AND `changed_targets` is non-empty.
    - `"full"` with `required_targets: []` otherwise (including whenever only non-target shared inputs changed and `changed_targets` is empty, such as PR #1126 `9d5e9d05`, because `c5_scoped.parse_targets` requires non-empty targets and shared changes can affect untouched targets).
- **R18 (Duplicate-dispatch prevention, argument validation, pre-schema history/API handling, live GitHub REST artifact inspection, authorized retry verification, retry accounting, and API fail-closed)**: WHEN `check-dispatch` evaluates a planned dispatch for `--head-commit` and `--suite` against `--history` OR live GitHub REST API (`--repository`, using `c5_scoped.make_transport`, `c5_scoped.github_get_json`, `c5_scoped._list_run_artifacts`, and `c5_scoped.download_artifact_zip` with explicit `per_page=100&page=N` paging, never `--paginate`), THEN:
  - **Argument and head-commit validation**: validate `--head-commit` with full `fingerprint()` (exit `2` on any failure). If neither or both of `--history` and `--repository` are supplied, OR `--baseline-run-id` is supplied without `--targets` (for either `--suite fast` or `--suite full`), OR `--suite fast` has `--targets` without `--baseline-run-id`, OR `--targets` is empty, OR `--baseline-run-id <= 0`, OR both `--retry-auth-comment-id` and `--retry-auth-file` are supplied, OR `--retry-auth-comment-id` is supplied with `--history`, OR `--retry-auth-comment-id <= 0`, exit `2` with `invalid_argument` and write no `--output` file. If `--targets` is supplied with `--suite full` (with or without `--baseline-run-id`), exit `1` with JSON output `action: "blocked"` and `blocking_reasons: ["scoped_full_proof_disallowed"]`.
  - **Bounded live REST reads (`--repository`) and pre-schema run classification**: list up to `MAX_RUN_PAGES = 10` pages (1,000 runs) per workflow from `GET /repos/{owner}/{repo}/actions/workflows/{workflow}/runs?branch=main&event=workflow_dispatch&per_page=100&page=N` for `verifier-c5-mutation.yml` and (when `--suite fast`) `verifier-c5-mutation-scoped.yml`. If any HTTP/JSON error occurs, `total_count > 1000`, any page is truncated, or any run's `head_sha`/`commit` fails `invalid_commit`, `commit_not_on_main`, or `missing_history`, exit `2` with `api_unavailable_or_incomplete` (or the commit error name). Apply the same pre-schema classification rule as R15 to every run in `--history` and `--repository`: only when a run's `commit`/`head_sha` IS a valid `main` ancestor present in local Git history AND is provably pre-schema (missing any of the six `publication_inputs` or containing retired `.github/workflows/verifier-c5-mutation-companion.yml`), classify it as non-matching rather than aborting the scan with exit `2`; any post-schema commit that fails `fingerprint()` still exits `2`.
  - **Active runs**:
    - In `--history` mode (where `suite` and `selected_targets` are present in the history file): apply coverage dominance (a full `verifier-c5-mutation.yml` run covers both full and scoped requests of the same `suite` and `input_fingerprint_sha256`; a `verifier-c5-mutation-scoped.yml` run covers only a scoped `--suite fast` request whose `--targets` are a subset of `selected_targets` with a verified baseline, and NEVER covers a full request or `--suite full`). If an active (`queued`, `in_progress`, `waiting`, `requested`, `pending`) `main` run covers the request, select the newest by `(created_at_utc, run_id, run_attempt)` and exit `0` with `action: "reuse_in_flight"`, `suite_confirmed: true`, and `matching_run`.
    - In `--repository` mode (where GitHub REST does not expose `workflow_dispatch` inputs `suite`/`targets` on in-flight runs because workflows have static `name`/`display_title`): if ANY active `verifier-c5-mutation.yml` run exists on a commit with `input_fingerprint_sha256 == head_fingerprint_sha256` (or any active `verifier-c5-mutation-scoped.yml` run on an equivalent commit when `--targets` is requested), fail conservatively against duplicate dispatch and exit `0` with `action: "wait_for_in_flight"`, `suite_confirmed: false`, `matching_run` (with `suite: null`), and `blocking_reasons: []`. `wait_for_in_flight` (`suite_confirmed: false`) NEVER confirms that the requested `--suite` is in flight and NEVER satisfies campaigns-first ordering.
  - **Completed runs in `--repository` mode**: sort matching-fingerprint completed runs newest-first by `(updated_at, id, run_attempt)` and inspect at most `MAX_SUMMARY_INSPECTIONS = 10` completed runs per workflow (exhaustion action: exit `2` with `api_unavailable_or_incomplete`). For each inspected run, fetch its summary artifact (`c5-summary-<id>-<attempt>` or `c5-scoped-summary-<id>-<attempt>`) via `c5_scoped._list_run_artifacts` and `c5_scoped.download_artifact_zip`, parse `summary.json`, and extract verified `suite`, `selected_targets`, `baseline`, `measurement_complete`, and `break_passed`. If a completed run with `conclusion != "success"` on an equivalent commit has no readable unexpired summary artifact, treat its suite as unknown/unverified and pass it to the failed-run retry evaluation below (which fails closed with `retry_cap_exceeded` if `latest.run_attempt >= 5` or `total_applicable_attempts >= 5`, else `unauthorized_retry`, unless a valid retry authorization explicitly binds that exact `run_id` and `--suite`).
  - **Completed run evaluation and authorized re-run vs new-dispatch verification (both modes)**:
    - If the latest completed applicable `main` run covering the request passes (`conclusion == "success"`, `measurement_complete is True`, `break_passed is True`), exit `0` with `action: "reuse_completed"`, `suite_confirmed: true`, and `matching_run`.
    - Else if the latest applicable run for `head_fingerprint_sha256` and `suite` (or an unreadable failed run on an equivalent commit in `--repository` mode) failed, was cancelled, or was incomplete, compute `latest_run_attempts = latest.run_attempt`, `total_applicable_attempts = sum(r.run_attempt for r in applicable_completed_runs)`, `failed_or_cancelled_runs`, `remaining_reruns_for_latest_run = max(0, 5 - latest_run_attempts)`, and `remaining_total_attempts = max(0, 5 - total_applicable_attempts)` in `retry_accounting`:
      1. If `latest_run_attempts >= 5` OR `total_applicable_attempts >= 5`, ALWAYS exit `1` with `action: "blocked"` and `blocking_reasons: ["retry_cap_exceeded"]` (no retry authorization can override `MAX_ATTEMPTS = 5` for either in-place re-runs or new dispatches).
      2. Else if `--retry-auth-comment-id` (fetched via read-only `GET /repos/{owner}/{repo}/issues/comments/{id}`, plus `GET .../reactions?per_page=100&page=1` if `Confirmation: thumbs-up required` appears in body; HTTP/JSON error or `> 100` reactions exits `2` with `api_unavailable_or_incomplete`) OR `--retry-auth-file` is provided, validate all retry-authorization rules in External contracts section 3 (trusted author `haripraghash`/`haripraghash-bot` + `OWNER`/`MEMBER`/`COLLABORATOR`, valid repo comment `html_url`, `## Decision` or `## Approval` heading, `created_at >= latest_failed_at`, post-edit `+1` by `haripraghash` when `Confirmation: thumbs-up required` is present, and exact `Mutation retry:` binding line):
         - For `mode=rerun_failed_jobs run_id=<latest.run_id> next_attempt=<latest.run_attempt + 1> suite=<--suite>[ targets=<canonical_csv>]`: if `latest` is a genuine threshold failure (`measurement_complete is True and break_passed is False`), exit `1` with `action: "blocked"` and `blocking_reasons: ["campaign_threshold_failed"]` (re-running failed jobs cannot fix a genuine threshold failure); otherwise exit `0` with `action: "rerun_authorized"` and populated `authorized_retry` (`mode: "rerun_failed_jobs"`).
         - For `mode=new_dispatch after_run_id=<latest.run_id> suite=<--suite>[ targets=<canonical_csv>]`: if scoped guards and baseline pass (when scoped), exit `0` with `action: "dispatch_required"` and populated `authorized_retry` (`mode: "new_dispatch"`, `next_attempt: 1`).
         - If the comment fails any validation check or is absent, exit `1` with `action: "blocked"` and `blocking_reasons: ["unauthorized_retry"]` (never automatically converting a failed/cancelled/incomplete campaign into an unrestricted retry).
    - Else for a scoped request whose guards fail or baseline is invalid, exit `1` with `action: "blocked"` and `scoped_guard_failed` / `scoped_baseline_invalid`.
    - Else exit `0` with `action: "dispatch_required"`, `suite_confirmed: null`, and `authorized_retry: null`.

### PR 3: `mutation-continuity-policy`

- **R19 (Evidence-pack policy amendment)**: WHEN `docs/agents/factory-scenarios.md` `## Evidence pack` is updated, THEN it states the standing rule once (automatic cross-commit input equivalence via `c5_publication.py`, campaigns-first ordering requiring confirmed suite for both `fast` and `full` with `wait_for_in_flight` disallowed, two-checkpoint `compare-inputs` before experiment dispatch and after experiment `head_sha` is observed so merges are free only after Checkpoint 2, post-start failure recovery using in-place failed-job re-runs first per `docs/operations/verifier-mutation.md` line 42 before escalating or dispatching a replacement, experiment-revision binding using mandatory five-input `verify-evidence` with named independent sources for `--history` and `--findings`, independent current-development coverage, latest-applicable-campaign and later-finding invalidation, fail-closed expiration / durable retention, preservation of 60% thresholds, full-campaign-bound equivalence proofs, scoped guardrails, weekly full sweeps, and budgets, and prohibition on mutation-related merge freezes).
- **R20 (Control-session procedure update)**: WHEN `docs/agents/factory-control.md` is updated, THEN it adds `**Mutation campaigns.**` citing `docs/agents/factory-scenarios.md` "Evidence pack", campaigns-first ordering with both `compare-inputs` checkpoints (`wait_for_in_flight` never confirms a suite), in-place failed-job re-run recovery, `c5_publication.py check-dispatch` (with `--retry-auth-comment-id` for authorized `mode=rerun_failed_jobs` or `mode=new_dispatch` retries), mandatory five-input `verify-evidence` (with `export-history` and open-issues `--findings` audit), and `coverage-status`, without deleting any existing rule text.
- **R21 (Runbook update)**: WHEN `docs/operations/verifier-mutation.md` is updated, THEN `### Full-suite check before publication` replaces the same-commit / single-active-campaign merge-hold assumption with `c5_publication.py` equivalence, campaigns-first ordering with both `compare-inputs` checkpoints, in-place failed-job re-run recovery (citing line 42), and duplicate-dispatch / authorized-retry checks, documents all six `c5_publication.py` subcommands (including `export-history`, mandatory five-input `verify-evidence`, shard-report `prove` recomputation, open-issues `--findings` audit, and `mode=rerun_failed_jobs` vs `mode=new_dispatch` retry format) and durable retention, and records the Phase 3 combined-dispatch evaluation.
- **R22 (Startup read budgets remeasurement)**: WHEN `docs/agents/factory-control.md` changes in PR 3, THEN `docs/engineering/startup-budgets.md` updates the three `control-session` cell budgets to the exact values measured by `python3 -I scripts/startup-bytes.py measure`, so `python3 -I scripts/startup-bytes.py check --rev HEAD` exits `0`.

## Invariants and safety rules

1. **No workflow, Azure, or budget weakening**: No workflow file under `.github/workflows/` changes; hard safety rules 1-12 in `AGENTS.md` remain intact; dispatch remains `main`-only; mutation thresholds (`break: 60`), `c5-fast-suite-excluded.json`, `c5_equivalence.py`, `c5_campaign.py`, `c5_workflow.py`, and `MAX_ATTEMPTS = 5` remain unchanged.
2. **Fail closed everywhere**: Unknown commits, non-`main` commits, shallow history, unsupported `.csproj`/build XML, duplicate JSON keys, missing or expired artifacts without verified durable retention, mismatched digests, API errors, truncated paging, exhausted summary inspection cap, unscoped open verifier findings, or ambiguous applicability NEVER produce `equivalent: true`, `eligible: true`, `status: "covered"`, or `action: "dispatch_required"`.
3. **No execution of historical code**: Inspecting historical commits reads Git blobs only (`git show` / `git ls-tree` / `git cat-file`) and parses literal declarations with `ast.parse` / `ast.literal_eval`. It never checks out historical commits or imports/executes historical Python modules.
4. **No secret or network side effects in offline modes**: `fingerprint`, `compare-inputs`, `verify-evidence`, `coverage-status`, and `check-dispatch --history` make zero network calls and write nothing except `--output` when requested. `export-history` and `check-dispatch --repository` perform read-only GitHub REST GET calls with explicit `per_page=100&page=N` pagination (never `gh api --paginate`) and never dispatch any workflow.
5. **Backwards compatibility of narrow PR 1 / PR 2 helper additions**: `c5_runtime.py` (`repo_root=None`) and `c5_scoped.py` (`declared_targets=None`) preserve 100% existing behaviour when the new optional parameters are omitted, keeping all existing `test_c5_*.py` tests green without editing any existing test file.
6. **Standing existing-test fixture rule** (per `plan-pr` Plan rule 2, modelled on [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2): PR 1 and PR 2 must not modify, weaken, delete, or skip any existing test or fixture (and PR 2 leaves `test_c5_publication.py` completely untouched by adding `test_c5_publication_evidence.py`). If any check added or tightened in this plan ever rejects an existing test fixture in a later revision or PR, the implementer does exactly one of: (a) changes the fixture so it passes the new checks while keeping every assertion and the boundary the test exercises; or (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. Never remove a case, loosen an assertion, or change a check; list each such change with the forcing check in PR implementation notes for cold review and Codex review.
7. **Applicable ADR reconciliation** (every ADR reported by `scripts/adr-reading.py` for the planned `change` paths at `09d64014e473e1fbeebf892c72148a7ff8cb36b1`):
   - `ADR-001`, `ADR-002`, `ADR-003`, `ADR-004`, `ADR-005`, `ADR-006`, `ADR-007`, `ADR-010`, `ADR-011`, `ADR-012`, `ADR-013`, `ADR-015`, `ADR-016`, `ADR-017`, `ADR-021`, `ADR-022`, `ADR-024`: unchanged by this plan; no Kafka client setting, topic, Terraform module, worker host, verifier judgement rule, or scenario-specific rule is altered, and `c5_publication.py` treats all verifier targets and scenario inputs covered by those ADRs as protected mutation inputs.
   - `ADR-014`: preserved; `scenarios/*/expected.yaml` remains protected and assessment-only, and `verify-evidence` binds each experiment's `expected.yaml` SHA-256 at `experiment.source_commit`.
   - `ADR-018`: preserved; cross-vendor Codex review and Hari-only protection for H2 governance docs in PR 3 remain enforced.
   - `ADR-019`: preserved; the verifier remains the sole judge of live run evidence, and `c5_publication.py` verifies mutation qualification of the verifier rather than changing verifier judgement checks (noting ADR-019's existing D01/D03 exception stays unchanged).
   - `ADR-020`: preserved; durable evidence retention aligns with ADR-020's 90-day public artifact retention and persistent archive rules without modifying infrastructure workflows.
   - `ADR-023`: preserved and aligned with #1154; Azure workflow dispatch authorization and `main`-only execution remain independent of mutation campaign eligibility, and both #1154 and #1155 identify scientific runs by immutable `source_commit` and `verifier_image_digest`.

## Test map

All PR 1 tests live in `tests/Parchwell.Verifier.Tests/Mutation/test_c5_publication.py`, and all PR 2 tests live in `tests/Parchwell.Verifier.Tests/Mutation/test_c5_publication_evidence.py`. Both are discovered and run by `scripts/run-mutation-tests.py --start-dir tests/Parchwell.Verifier.Tests/Mutation --pattern 'test_c5_*.py'`. Synthetic campaign fixtures are explicitly tagged `"synthetic": true` in test helpers (AGENTS.md hard safety rule 11).

### PR 1 tests (`test_c5_publication.py`)

| Test method | Req / Issue ID | Inputs & boundaries | Literal expected values | Wrong implementation rejected |
|---|---|---|---|---|
| `test_unrelated_doc_tooling_and_infra_merges_are_equivalent` | R6, R7 / A1, A2, A3, B1 | Synthetic git repo outside `cwd` (`--repo-root DIR`, verifying `c5_runtime.input_maps` works without `os.chdir`): commit A baseline; commit B edits `README.md`; commit C edits `scripts/helper.py`; commit D edits `infra/ephemeral/main.tf`; commit E edits `c5-runtime-qualification.json`, `c5_publication.py`, and `tests/Parchwell.Verifier.Tests/Mutation/layout/999_tmp.py`. | `compare-inputs` exits `0`, `equivalent == True`, all 6 `differences` buckets empty for `(A,B)`, `(A,C)`, `(A,D)`, `(A,E)` and multi-hop `(A,E)` (A6). | Rejects an implementation that compares raw commit SHAs/tree hashes or fails when `--repo-root` differs from `os.getcwd()`. |
| `test_verifier_target_and_shared_dependency_changes_detected` | R2, R6 / A4, B2, B3 | Synthetic git repo: commit B edits a C5 target `.cs` file; commit C edits a shared `src/Parchwell.Kafka/*.cs` file; commit D edits a non-target `src/Parchwell.Verifier/*.cs` file. | Each pair `(A,B)`, `(A,C)`, `(A,D)` exits `1`, `equivalent == False`, exact changed path in `target_sources.changed` (B) or `shared_inputs.changed` (C, D). | Rejects an implementation that hashes only C5 targets and omits `Parchwell.Kafka` or non-target verifier sources. |
| `test_verifier_test_fixture_and_profile_changes_detected` | R2, R6 / B4, B5 | Synthetic git repo: separate commits editing a verifier unit test `.cs`, a `Component/MutationExcluded/*.cs` file, a `tests/fixtures/verifier-v1/` file, `scenarios/profiles/a01.yaml`, an included `scenarios/*/scenario.yaml`, and `docs/operations/a01-runtime-limits.json`. | Each exits `1`, `equivalent == False`, exact path in `shared_inputs.changed`. | Rejects an implementation that drops `Component/MutationExcluded/` or omits fixture/profile files. |
| `test_build_lockfile_sdk_and_project_reference_changes_detected` | R2, R6 / B6 | Synthetic git repo: separate commits editing `packages.lock.json`, `Directory.Build.props`, `Directory.Packages.props`, `global.json`, `.config/dotnet-tools.json`, `NuGet.config`, and adding a `ProjectReference` in `Parchwell.Verifier.csproj`. | Each exits `1`, `equivalent == False`, exact modified/added paths listed in `shared_inputs`. | Rejects an implementation that hashes only `.cs` files and ignores build/SDK/lockfile inputs. |
| `test_publication_protected_inputs_detected_even_when_runtime_maps_equal` | R3, R6 / B7, B8, B12 | Synthetic git repo: separate commits editing (1) `c5-fast-suite-excluded.json`, (2) `c5_equivalence.py`, (3) `c5_scoped.py`, (4) `c5_runtime.py`, (5) `.github/workflows/verifier-c5-mutation-scoped.yml`, (6) `PRIMARY_CUTS` in `c5_workflow.py`, (7) matrix row order/shard in `.github/workflows/verifier-c5-mutation.yml`, (8) `stryker-c5-config.json` setting, (9) `xunit.runner.json`. | For (1)-(7): `runtime_maps_equal == True` AND `equivalent == False` (exit `1`), exact path/key in `publication_inputs.changed`, `primary_cuts.changed`, `workflow_matrix`, or `shared_inputs.changed`. For (8)-(9): `equivalent == False` (exit `1`). | Rejects an implementation that relies solely on `c5_runtime.input_maps()` or omits `c5_runtime.py` from `publication_inputs`. |
| `test_added_deleted_renamed_and_retargeted_inputs_detected` | R2, R6 / B9 | Synthetic git repo: commit adds a new verifier `.cs` file; commit deletes a test `.cs` file; commit renames a shared `.cs` file with identical content; commit retargets a `TARGETS` key to a different path (updating `mutate` and matrix consistently). | Every case exits `1`, `equivalent == False`, with exact `added`, `removed`, or `changed` entries in `shared_inputs`/`declared_targets`/`target_sources`. | Rejects an implementation that hashes only concatenated blob contents without file paths or ignores deletions. |
| `test_missing_history_non_main_and_unsupported_project_fail_closed` | R1, R4, R5 / B10 | (1) Non-40-hex SHA; (2) nonexistent 40-hex SHA; (3) valid commit on a side branch not an ancestor of `--main-ref`; (4) `.csproj` with `<Import Project="x.props"/>`; (5) `stryker-c5-config.json` `mutate` missing a `TARGETS` entry; (6) `c5-fast-suite-excluded.json` unsorted or with `(`; (7) `c5_workflow.py` missing `TARGETS`; (8) missing `c5_runtime.py` in `publication_inputs`. | Every case exits `2`, writes no `--output` file, stderr starts with `c5_publication: ` and exact error name (`invalid_commit`, `missing_history`, `commit_not_on_main`, `unsupported_project_structure`, `inconsistent_mutation_contract`, `invalid_excluded_list`, `invalid_runner_declaration`, `missing_publication_input`). | Rejects an implementation that catches exceptions and falls back to `equivalent: True` or ignores branch ancestry. |
| `test_historical_equivalence_and_negative_cases_from_real_git_history` | R6, R7 / G1, G4 | Real commits in this repository (ancestor of `09d64014e473e1fbeebf892c72148a7ff8cb36b1`): K04 run `2ac3be69773487fec0fe02e56945d94a925bd5b4` vs fast `ac5ce646f6de2e94b1922efc3482b472e637faf2`; H02 fast `9e5385d5351d2aa83394f6385e135918e1e386ca` vs full `6d79aa6ab4f5f866a8b6cc3d7a475ea64f9b226a`; H02 run `93b8c55b5cd6c112825aefeb7e91d738193b9215` vs fast `9e5385d5351d2aa83394f6385e135918e1e386ca`; negative case 1: H02 run `93b8c55b5cd6c112825aefeb7e91d738193b9215` vs PR #1126 merge `9d5e9d05e157f3a218fff77e6269bb332e0bdc94`; negative case 2: K04 run `2ac3be69773487fec0fe02e56945d94a925bd5b4` vs K04 post-PR-#1047 full campaign `78819d6ba450e1d67b5fc7804b46aa412be8091f`. | First three pairs exit `0` with `equivalent == True`; H02 vs PR #1126 exits `1` with `equivalent == False` and `shared_inputs.changed` containing `src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Handler.cs` and `src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Options.cs`; K04 `2ac3be69` vs `78819d6b` exits `1` with `equivalent == False`, reporting `src/Parchwell.Verifier/Parchwell.Verifier.csproj` in `shared_inputs.changed`, `VerifyRun/ProducerSubject/ProducerSubjectJudgement.cs` in `target_sources.changed`, and `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` in `publication_inputs.changed`. | Rejects an implementation whose parser fails on real repository history or fails to detect PR #1126's or PR #1047's mutation-input changes. |

### PR 2 tests (`test_c5_publication_evidence.py`)

| Test method | Req / Issue ID | Inputs & boundaries | Literal expected values | Wrong implementation rejected |
|---|---|---|---|---|
| `test_publication_remains_eligible_across_unrelated_and_verifier_merges` | R8, R9, R10 / C1, C2, C5, A5 | Synthetic repo: commit A has complete passing `fast` + `full` + `prove` + verified local zips + scientific experiment (`source_commit=A`, `verifier_image_digest=sha256:...`). Commit B adds docs; commit C modifies a verifier target. Verdict record has `experiment.source_commit=A` and `rebased_verdict_head=C`. Also verifies active full campaign running at A while C merges. | `verify-evidence` exits `0`, `eligible == True`, `experiment_commit == A`, `blocking_reasons == []`. | Rejects an implementation that compares mutation evidence against `rebased_verdict_head` (C) instead of `experiment.source_commit` (A). |
| `test_later_verifier_commit_cannot_claim_earlier_coverage` | R10, R17 / C3, C4, B11 | Synthetic repo: commit A has passing `fast` + `full` (score 80%); commit B modifies a verifier target (even with synthetic summary showing identical 80% score); commit C modifies only a shared non-target `.cs` file. (1) `verify-evidence` with `experiment.source_commit=B` citing A's campaigns; (2) `coverage-status --head-commit B`; (3) `coverage-status --head-commit C`. | (1) Exits `1`, `eligible == False`, `inputs_not_equivalent`. (2) Exits `1`, `status == "coverage_required"`, `required_tier == "scoped"`, modified target in `required_targets`, `publication_full_proof_required == True`. (3) Exits `1`, `status == "coverage_required"`, `required_tier == "full"`, `required_targets == []`. | Rejects an implementation that accepts matching score (B11), lets commit B inherit commit A's coverage, or recommends `"scoped"` with empty targets on a shared-only change. |
| `test_candidate_provenance_and_revalidation_mismatch_blocked` | R8, R11, R15, R16 / C6 | (1) Omitting each mandatory `verify-evidence` flag one by one (`--history`, `--findings`, `--candidate`, `--artifact-catalog`); (2) missing `verifier_image_digest`; (3) single `--candidate` JSON `image_digests.verifier` differs; (4) multi-config `--candidate` JSON where `C0` matches and `C1` has mismatched `source_commit`; (5) `expected.yaml` SHA-256 differs from blob at `experiment.source_commit`; (6) `--artifact-catalog` missing a campaign's `run_id` or disagreeing on `digest`/`expired`/`head_sha`. | Every omitted mandatory flag in (1) exits `2` with `invalid_argument` and writes no `--output` file; (2)-(5) exit `1` with `experiment_provenance_missing` or `experiment_provenance_mismatch`; (6) exits `1` with `artifact_digest_mismatch` or `campaign_identity_mismatch`. | Rejects an implementation that silently skips checks when any mandatory flag is omitted, checks only one configuration in `candidates`, or trusts self-sourced digests from `--record`. |
| `test_later_finding_blocks_affected_verifier_and_preserves_unaffected` | R16 / C7 | (1) Open finding naming `experiment.source_commit`; (2) open finding naming a path + blob SHA-256 present at A; (3) open finding with all-empty selectors (global unscoped defect); (4) open finding naming only commit C and a blob SHA-256 absent at A; (5) resolved finding with non-empty `resolution_decision`; (6) stale `--findings` whose `audited_at_utc` predates `acceptance_campaign` / `full_suite_campaign`; (7) malformed finding or missing provenance (`source` / `open_issues_checked`). | (1), (2), (3) exit `1` with `open_verifier_finding`; (4), (5) exit `0` with `eligible == True`; (6) exits `1` with `findings_audit_invalid`; (7) exits `2` with `invalid_json`. | Rejects an implementation that ignores `--findings`, accepts stale/un-audited empty findings, lets an unscoped open finding pass, or blocks historical publications on unrelated later-commit findings. |
| `test_older_passing_campaign_cannot_hide_newer_failed_applicable_run` | R15 / C8 | (1) `--history` has passing `fast` run 100 at A1, then failed (or incomplete) `fast` run 101 at A2 where `inputs(A1) == inputs(A2) == inputs(experiment)` (record cites run 100); (2) boundary where run 102 later passes on A3 with equal inputs (record cites run 102); (3) empty `--history` (`runs: []`); (4) `--history` containing `acceptance_campaign` but omitting `full_suite_campaign`; (5) `--history` containing `full_suite_campaign` but omitting `acceptance_campaign`; (6) scoped `--history` omitting `baseline_campaign`; (7) `export-history` with stubbed GitHub REST producing valid `history.json` containing matching and `--include-run-id` runs while failing closed (`exit 2`, `api_unavailable_or_incomplete`) on HTTP/truncation errors. | (1) Exits `1`, `newer_applicable_campaign_failed`; (2) exits `0`, `eligible == True`; (3)-(6) all exit `1`, `history_missing_cited_campaign`; (7) emits `schema: 1` `history.json` with `source == "github_actions_rest"` and fails closed on API errors. | Rejects an implementation that accepts an empty `--history`, allows omitting a cited campaign from `--history`, or accepts an older passing run over a newer failed run. |
| `test_campaign_completeness_identity_digest_threshold_and_expiration` | R11, R12, R13 / D1-D9 | Separate negative cases (all passing mandatory `--history`, `--findings`, `--candidate`, `--artifact-catalog`): (D1) `measurement_complete: false`, non-empty `incomplete_reasons`, or `campaign.json` `incomplete_reasons` non-empty; (D2) missing shard in `shard_artifacts`, missing `report_sha256` in `summary.json`, shard zip missing `mutation-report.json`, or shard zip containing `../` path traversal; (D3) wrong `commit`, `run_id`, `run_attempt`, `workflow_path`, `suite`, or `repository`; (D4) tampered `summary_artifact.zip_path` digest, `--record` digest differing from `--artifact-catalog` digest, or `--artifact-catalog` `expired` disagreement; (D5) `numerator=59, denominator=100` (59% < 60% boundary vs `60/100` passing boundary); (D6a) `prove.json` with `status: "not_equivalent"` and 1 lost kill; (D6b) passing `prove.json` taken from a different campaign (different `killed`/`reports`/`timeouts` counts OR full-campaign shard zips that actually lose a kill) paired with `full_suite_campaign`'s verified shard zips -> recomputed `c5_equivalence.prove` rejects it; (D6c) `equivalence_proof.full_run_id` or `shard_report_sha256s` mismatch; (D7) `prove.json` with 2 `timeouts` entries matching recomputed proof preserved verbatim; (D8a) `excluded_list_sha256` differs from committed `c5-fast-suite-excluded.json`; (D8b) `prove.json["excluded"]` differs from `len(committed_excluded_list)` even when `record.equivalence_proof.excluded_list_sha256` matches; (D9a) catalog `expired: true` with no durable receipt, fabricated/uncommitted `durable_receipt_commit_path`, or durable receipt missing/mismatched `summary_sha256`/`prove_sha256`/`shard_report_sha256s`; (D9b) catalog `expired: false` with missing or tampered `summary_artifact.zip_path` or missing full-campaign shard zip even when a valid `--durable-receipt` is supplied; (D9c) catalog `expired: true` with valid independent `--durable-receipt FILE` (and committed `durable_receipt_commit_path` at `--main-ref`, binding `shard_report_sha256s` + `prove_sha256` + `excluded_list_sha256`) plus matching local `summary.json`, `campaign.json`, and `prove.json`. | Each negative case exits `1` with its exact blocking reason (`campaign_incomplete`, `shard_evidence_incomplete`, `campaign_identity_mismatch`, `artifact_digest_mismatch`, `campaign_threshold_failed`, `equivalence_lost_kills`, `equivalence_proof_invalid`, `excluded_list_mismatch`, `evidence_expired_or_unavailable`); `60/100` boundary passes; D7 preserves exact `timeout_identities`; D6b rejects a proof swapped from another campaign; D9b rejects missing/tampered zips even with valid receipt; D9c passes only with verified independent receipt and valid local hashes. | Rejects an implementation that accepts an unbound `prove.json` from another campaign, trusts self-sourced record digests without `--artifact-catalog`, lets a durable receipt skip `zip_path` verification when catalog `expired: false`, accepts uncommitted/fabricated receipts, or skips `prove.json["excluded"] == len(committed_excluded_list)`. |
| `test_scoped_acceptance_guards_ancestry_weekly_sweep_and_full_proof` | R12, R14 / E1-E6 | Synthetic repo with verified full baseline at B0 and later commit B4 adding a new target (verifying historical scoped commit B1 still validates against B1's `TARGETS`, not `HEAD`'s): (E1) valid scoped run at B1 modifying 1 target listed in `selected_targets` -> `eligible == True`, `scoped_provenance` populated; (E2) commit B2 edits `Directory.Build.props` -> `scoped_guard_failed`; (E3) commit B3 edits target T2 not in `selected_targets` -> `scoped_target_uncovered`; (E4) baseline on non-ancestor side branch -> `scoped_baseline_invalid`; (E5) verified `campaign.json` timestamps 8 days (`691200` s) apart vs exact 7 days (`604800` s) boundary -> 8 days fails `periodic_full_sweep_due`, 7 days passes; (E6) scoped run supplied as `full_suite_campaign` -> `scoped_full_proof_disallowed`. | Exact exit codes (`0` for E1 and 7-day boundary; `1` for E2, E3, E4, 8-day boundary, E6) and exact blocking reason names. | Rejects an implementation that relies on `HEAD`'s `c5_workflow.TARGETS`, reads self-declared `completed_at`, bypasses `c5_scoped.verify_scoped_guards`, or lets scoped runs replace full-suite proof. |
| `test_budgets_retry_accounting_duplicate_guard_and_live_rest_fail_closed` | R15, R17, R18 / F1-F7 | (F1) `coverage-status` after unrelated merge -> `status == "covered"`, `required_tier == "none"`; (F2a) `coverage-status` after target change vs shared-only change vs build-file change -> exact `required_tier` (`scoped` vs `full` vs `full`) and `changed_inputs`; (F2b) `coverage-status` with completed scoped runs in `--history` having `selected_targets: null`, `baseline: null`, non-passing/missing baseline, or uncovered changed target -> all fail closed (`exit 1`, `status == "coverage_required"`); (F3, F4) `check-dispatch` with cancelled run (attempt 1) -> `action == "blocked"`, `unauthorized_retry`, `failed_or_cancelled_runs == 1`, `latest_run_attempts == 1`, `total_applicable_attempts == 1`, `remaining_reruns_for_latest_run == 4`, `remaining_total_attempts == 4`, and attempt 5 failed -> `retry_cap_exceeded`, `remaining_reruns_for_latest_run == 0`, `remaining_total_attempts == 0`; (F3b) authorized retry via `--retry-auth-file` (offline) and `--retry-auth-comment-id` (stubbed REST `GET .../issues/comments/{id}`): (i) `Mutation retry: mode=rerun_failed_jobs run_id=<id> next_attempt=2 suite=fast` on incomplete/cancelled run -> exits `0`, `action == "rerun_authorized"`, `authorized_retry["mode"] == "rerun_failed_jobs"`, `next_attempt == 2`; (ii) `Mutation retry: mode=new_dispatch after_run_id=<id> suite=fast` -> exits `0`, `action == "dispatch_required"`, `authorized_retry["mode"] == "new_dispatch"`, `next_attempt == 1`; (iii) `mode=rerun_failed_jobs` on a genuine threshold failure (`measurement_complete: true, break_passed: false`) -> exits `1`, `action == "blocked"`, `campaign_threshold_failed`; (iv) negative retry-auth cases: untrusted author, wrong `run_id`, wrong `next_attempt`, comment predating failure, missing `Mutation retry:` line, missing `+1` when `Confirmation: thumbs-up required`, and cap exhaustion across multiple runs (run 1 attempt 3 + run 2 attempt 2 -> `total_applicable_attempts == 5` blocks BOTH `mode=rerun_failed_jobs` and `mode=new_dispatch` with `retry_cap_exceeded`) -> exit `1`; `--retry-auth-comment-id` in `--history` mode or both retry-auth flags together -> exit `2`, `invalid_argument`; (F4b) `check-dispatch --suite full --targets <t>` (with or without `--baseline-run-id`) -> exit `1`, `action == "blocked"`, `scoped_full_proof_disallowed`; `check-dispatch --suite fast` with only `--targets` or only `--baseline-run-id`, AND `check-dispatch --suite full --baseline-run-id <N>` (without `--targets`) -> exit `2`, `invalid_argument`, no `--output` file; (F5) lost-shard schema 2 manifest with shard origin attempt 1 and attempt 2 -> accepted when digests/origins match and rejected when origin attempt > run attempt; (F6a) `--history` active run matching suite -> `action == "reuse_in_flight"`, `suite_confirmed is True`; (F6b) `--repository` stubbed GitHub REST `/runs` returning standard 35-key payload (no `suite` field) with an active `fast` run on `verifier-c5-mutation.yml` when caller requests `--suite full` -> exits `0`, `action == "wait_for_in_flight"`, `matching_run["suite"] is None`, `suite_confirmed is False` (proving active `fast` run never reports `full` confirmed in flight); (F6c) `--repository` stubbed `/runs` + `/artifacts` + zip download with completed passing `fast` summary -> `action == "reuse_completed"`, `suite_confirmed is True`; (F6d) pre-2026-12-17 `main` commit `d1aca798fbe7aa2736add94d1696f3095f9e6694` mixed into `--repository` `/runs` and `--history` for `check-dispatch`, `coverage-status`, and `verify-evidence` -> classified as non-matching without aborting, while passing `d1aca798fbe7aa2736add94d1696f3095f9e6694` as `--head-commit` / `experiment.source_commit` still exits `2` (`missing_publication_input`) and unknown/non-`main` commit in `--history`/`--repository` still exits `2` (`missing_history` / `commit_not_on_main`); (F7) stub transport raising network error, returning truncated page (`total_count=150`, only 100 returned), or exceeding `MAX_SUMMARY_INSPECTIONS = 10` -> exits `2`, stderr `api_unavailable_or_incomplete`. | Exact actions, exit codes, `suite_confirmed`, `authorized_retry`, `retry_accounting` integers, and error names. | Rejects an implementation that treats an active `fast` run as confirming `full` in flight, conflates re-run vs new dispatch, allows re-running a genuine threshold failure or bypassing `total_applicable_attempts == 5`, silently ignores `--suite full --baseline-run-id <N>`, crashes on pre-2026-12-17 live `main` runs, counts invalid scoped history entries as covering, invents a `suite` field on GitHub `/runs`, allows duplicate in-flight dispatches, loses schema 2 provenance, or fails open on API errors. |
| `test_historical_dec27_and_dec30_regressions_and_no_queue_hold` | R8-R18 / G1, G2, G3, G5 | Real historical commit IDs from this repository with clearly labelled `"synthetic": true` campaign artifacts (and mandatory `--history`, `--findings`, `--candidate`, `--artifact-catalog`): (G1a) Dec 27 K04 equivalent sequence (`2ac3be69773487fec0fe02e56945d94a925bd5b4` vs `ac5ce646f6de2e94b1922efc3482b472e637faf2`) with intervening unrelated commits -> `eligible == True`; (G1b) real K04 full-campaign mismatch (`experiment.source_commit = 2ac3be69773487fec0fe02e56945d94a925bd5b4`, fast `ac5ce646f6de2e94b1922efc3482b472e637faf2`, full `78819d6ba450e1d67b5fc7804b46aa412be8091f` after PR #1047) -> exits `1`, `eligible == False`, `inputs_not_equivalent`; (G2) Dec 30 H02 sequence (`93b8c55b5cd6c112825aefeb7e91d738193b9215`, fast `9e5385d5351d2aa83394f6385e135918e1e386ca`, full `6d79aa6ab4f5f866a8b6cc3d7a475ea64f9b226a`) rebased onto PR #1126 merge `9d5e9d05e157f3a218fff77e6269bb332e0bdc94` -> H02 remains `eligible == True`; (G3) `coverage-status --head-commit 9d5e9d05e157f3a218fff77e6269bb332e0bdc94` against H02 history -> `status == "coverage_required"`, `required_tier == "full"`, `required_targets == []`, `changed_inputs` includes `ProbeV2Handler.cs` and `ProbeV2Options.cs`; (G5) `check-dispatch` on `93b8c55b...` returns `reuse_completed` / `wait_for_in_flight` using only Git + Actions run/artifact APIs, with zero merge-queue API calls. | Exact exit codes and outputs for G1a, G1b, G2, G3, G5; stub transport asserts no merge-queue or pull-request queue endpoint is ever queried. | Rejects an implementation that allows K04's post-PR-#1047 full campaign (`78819d6b`) to pass R10 automatically, invalidates H02 when PR #1126 merges, misclassifies PR #1126 as `"scoped"`, or depends on inspecting the merge queue. |

## Deployment assumptions

1. **Live GitHub Actions REST API schema for `check-dispatch --repository` (verified live fact)**:
   - Read on `2027-01-02` via `GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/workflows/verifier-c5-mutation.yml/runs?branch=main&event=workflow_dispatch&per_page=100&page=1` (newest completed runs `53168295059` and `53161229687`, `2027-01-01`, `total_count: 92`, of which `71` runs through `2026-12-17` run `50183669448` at `d1aca798fbe7aa2736add94d1696f3095f9e6694` predate `2653545da2b1c471dd46434cc99d374a1d1548c5` and lack `c5_scoped.py` / `verifier-c5-mutation-scoped.yml`) and `GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/workflows/verifier-c5-mutation-scoped.yml/runs?branch=main&event=workflow_dispatch&per_page=2&page=1` (newest completed run `50465342916`, `2026-12-19`, `total_count: 1`). Both return the 35 standard GitHub workflow-run keys (`id`, `run_attempt`, `name`, `display_title`, `head_sha`, `status`, `conclusion`, `created_at`, `updated_at`, etc.) with static `name`/`display_title` and no `suite`, `selected_targets`, `measurement_complete`, or `break_passed` fields.
   - `check-dispatch --repository` matches this live schema exactly: it uses `c5_scoped.make_transport` / `c5_scoped.github_get_json` (`tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py` lines 54-64) with fresh HTTPS requests per invocation (idle, no long-lived connection pool), classifies provably pre-schema `main` ancestor runs (like the 71 pre-2026-12-17 runs) as non-matching under R18 without aborting the scan, returns conservative `wait_for_in_flight` on active equivalent runs whose suite is unobservable via REST, downloads/verifies `c5-summary-<id>-<attempt>` / `c5-scoped-summary-<id>-<attempt>` via `c5_scoped._list_run_artifacts` (lines 185-229) and `c5_scoped.download_artifact_zip` for completed runs (capped at 10 inspected runs per workflow), and when `--retry-auth-comment-id` is supplied, fetches `GET /repos/{owner}/{repo}/issues/comments/{id}` (and `/reactions?per_page=100&page=1` if confirmation is required) matching the GitHub comment schema already verified by `scripts/decision-log.py` lines 44-74 and live read of comment `8304491134` on `2027-01-02`. Covered offline by realistic 35-key stub transport tests in `test_c5_publication_evidence.py`, including mixing `d1aca798fbe7aa2736add94d1696f3095f9e6694` into `--repository` and `--history`.
2. **Git history availability in runners and local workspaces**: `compare-inputs`, `verify-evidence`, `coverage-status`, and `check-dispatch` require local Git history containing the compared commits and `--main-ref`. Shallow clones lacking the referenced commit fail closed with exit `2` (`missing_history` / `commit_not_on_main`), verified offline by unit tests. Existing mutation jobs that need history already check out with `fetch-depth: 0` (`.github/workflows/verifier-c5-mutation-scoped.yml` line 41; `.github/workflows/dotnet-verification.yml` line 214).
3. **No external Kafka/Event Hubs runtime dependency**: This plan does not rely on Kafka, librdkafka, Confluent.Kafka, or Azure Event Hubs runtime behaviour (Plan rule 1: not applicable).

## Deferred work

| Item | Evidence | On verdict path / why deferral is permitted | Responsible session / successor action | Execution stage & prerequisites | Workload bound & exhaustion action | Completion evidence | Gate blocked |
|---|---|---|---|---|---|---|---|
| Optional combined single-dispatch `fast` + `full` mode (or dynamic `run-name:` recording `suite`) in `.github/workflows/verifier-c5-mutation.yml` | Phase 3 evaluation in `## Scope` above; `c5_runtime.py` line 387 (`NON_RENEWABLE`), `c5_campaign.py` lines 17, 99-122, 357, `c5_scoped.py` lines 39-51; `## Decision` `8304491134` point 11 | Not on the verdict path (optional optimization). Automated cross-commit equivalence (PR 1), experiment-revision binding (PR 2), and duplicate-dispatch protection (PR 2) already eliminate blanket freezes and publication merge holds without touching protected workflows or non-renewable timing inputs; Hari confirmed keeping separate dispatches in `## Decision` `8304491134` point 11. | Separate follow-up issue opened only if later operational data shows frequent verifier merges landing between separate `fast` and `full` dispatches. | Post-merge optional enhancement; requires separate issue approval, workflow/campaign design, and bounded timing qualification plan. | Bounded by that future issue's approved sizing plan (0 runs authorized here). | Not applicable unless separately opened and approved. | None (optional improvement outside verdict path). |
| Live `check-dispatch --repository` read against real GitHub Actions history during the next routine scenario mutation campaign | Offline stub tests in PR 2 cover realistic 35-key `/runs` paging, `wait_for_in_flight`, summary-artifact zip inspection, and fail-closed errors; live read requires merged `c5_publication.py` on `main`. | Permitted after merge: read-only operational use during the next routine scenario control session (no extra mutation campaign or spend authorized by issue #1155 section 14). | Next scenario control session using `c5_publication.py check-dispatch` and `verify-evidence` after PR 1-PR 3 merge. | Post-merge routine operation after PR 1, PR 2, and PR 3 merge to `main`. | 0 extra workflow dispatches; read-only GitHub REST calls bounded by `MAX_RUN_PAGES = 10` pages per workflow and `MAX_SUMMARY_INSPECTIONS = 10` completed summary artifacts per workflow. Exhaustion action: fail closed (`exit 2`, `api_unavailable_or_incomplete`) and hand off. | Recorded `c5_publication.py` JSON output in the next scenario's control action / verdict receipt. | Does not block PR 1-PR 3 merge; gates the next verdict's reuse of different-commit mutation runs under PR 3 policy. |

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
   Expected evidence: exits `0`, discovers and passes `test_c5_publication.py` alongside all existing `test_c5_*.py` classes (verifying `c5_runtime.py` optional `repo_root` plumbing breaks zero existing tests) within the 480 s pull-request slow limit.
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

1. Run the new PR 2 test module:
   ```bash
   python3 -m unittest discover -s tests/Parchwell.Verifier.Tests/Mutation -p 'test_c5_publication_evidence.py' -v
   ```
   Expected evidence: every PR 2 test method in `## Test map` passes with `0` failures and `0` skips.
2. Run commands 2-4 from PR 1 above (`scripts/run-mutation-tests.py`, `c5_runtime.py check`, `scripts/check-verifier-tests.py`, `scripts/mutation-gate-inputs.py`).
   Expected evidence: all existing `test_c5_*.py` classes plus `test_c5_publication.py` and `test_c5_publication_evidence.py` pass with `0` failures and `0` skips (verifying `c5_scoped.py` optional `declared_targets` breaks zero existing tests); `c5_runtime.py check` returns `not_applicable` vs `origin/main` and `qualified` on `HEAD`; Gate G2 exits `0` with zero `changed-test-body` or `changed-test-dependency` findings; Gate G3 exits `0`.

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
3. Verify zero gate regressions:
   ```bash
   python3 -I scripts/mutation-gate-inputs.py check --base origin/main --head HEAD
   ```
   Expected evidence: exits `0` (`mutation-gate-inputs: pass`).

## Plan-check questions

- **(a)** No step in PR 1, PR 2, or PR 3 has unbounded runtime-scaled effort. File discovery in `c5_publication.py` is bounded by the repository's committed file tree at the compared commits (reusing `c5_runtime.input_maps`). Live REST reads in `check-dispatch --repository` and `export-history --repository` are double-capped: at most `MAX_RUN_PAGES = 10` pages of 100 runs per workflow (1,000 runs, matching `c5_scoped._list_run_artifacts` at `tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py` lines 185-229) AND at most `MAX_SUMMARY_INSPECTIONS = 10` completed matching/included summary artifact downloads per workflow, both with exhaustion action fail closed (`exit 2`, `api_unavailable_or_incomplete`). The open-issues REST audit producing `--findings` is capped at `MAX_ISSUE_PAGES = 10` pages of 100 issues (1,000 open issues). Retry accounting preserves `c5_campaign.MAX_ATTEMPTS = 5` (`tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py` line 19) for both per-run failed-job re-runs and total attempts across new dispatches. No live mutation campaigns or paid model runs are executed.
- **(b)** The issue body has neither `Outcome` nor `Acceptance criteria` headings, so `## Goal and authority` states `Outcome read from the issue:` covering every requirement of issue #1155 sections 1-14 and `Definition of done` without widening scope into `#1154`, threshold reductions, workflow trigger changes, or budget increases (section 13 out of scope). All six section 14 governance decisions (Q1-Q6), the Phase 3 separate-dispatch decision (Q7), the implementing tool (`Antigravity`, Q8, paired with `ready-for-agent`), and r2 technical design resolutions (D1-D3, P1) are authorized by Hari's `## Decision` comment `8304491134`, including the full 8-cell CLI flag matrix of D3 in R18. Operational strictness disclosure: R10 requires both campaigns to match `experiment.source_commit` (strictly rejecting post-experiment input-changing merges such as K04's `2ac3be69` vs `78819d6b`, where Hari granted individual exception `8114571240`); PR 3 adopts the campaigns-first ordering with both `compare-inputs` checkpoints and in-place failed-job re-run recovery (`docs/operations/verifier-mutation.md` line 42) requested by Hari in supplemental checks `8305058312` and `8306108096` so future experiments preserve existing lost-shard recovery and avoid the pre-experiment merge race; Hari's `## Approval` of `r5` settles that ordering.
- **(c)** No test or acceptance command in PR 1, PR 2, or PR 3 depends on code, data, or behaviour outside `main` and the pull request. All historical regression tests use commits already present on `main` at `09d64014e473e1fbeebf892c72148a7ff8cb36b1` (including K04 full-campaign commit `78819d6ba450e1d67b5fc7804b46aa412be8091f` and pre-2026-12-17 commit `d1aca798fbe7aa2736add94d1696f3095f9e6694`) plus self-contained synthetic JSON fixtures tagged `"synthetic": true`. Live GitHub REST behaviour for `check-dispatch --repository` and `export-history` was directly verified on `2027-01-02` against `verifier-c5-mutation.yml` (all `92` runs, including runs `53168295059`, `53161229687`, `52079986856`, `46219723157` attempt 2 at `94c40bda`, and the `71` pre-2026-12-17 runs through `50183669448`), `verifier-c5-mutation-scoped.yml` (run `50465342916`), and `scenario.yml` (A06 run `53168397515` at `2027-01-01T16:48:09Z`, K04 run `51993562432` at `2026-12-26T18:58:57Z`), and offline tests mock that exact 35-key `/runs` payload plus `/artifacts`, zip download, and `/issues/comments/{id}` responses. GitHub Actions re-run preservation of `GITHUB_SHA` and `GITHUB_REF` up to 30 days is documented at <https://docs.github.com/en/actions/how-tos/manage-workflow-runs/re-run-workflows-and-jobs>.
- **(d)** Routes depended on at `main` commit `09d64014e473e1fbeebf892c72148a7ff8cb36b1`:
  1. `Docs skip gate` (`scripts/docs-skip-gate.py` lines 128-161): PR 1 and PR 2 touch `tests/Parchwell.Verifier.Tests/Mutation/*.py` (`is_allowlisted_doc` false -> full CI runs); PR 3 touches only `docs/*.md` outside `docs/operations/workflows/` (`is_allowlisted_doc` true -> docs-only skip applies while required gates and `startup-bytes.py` still run).
  2. `Mutation runtime qualification` (`.github/workflows/dotnet-verification.yml` lines 199-245; `scripts/run-mutation-tests.py` lines 187-273; `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` lines 1100-1157 and 5656-5716): `run-mutation-tests.py` discovers `test_c5_publication.py` and `test_c5_publication_evidence.py` (`test_c5_*.py`) and runs them in parallel under the 480 s limit; `c5_runtime.input_maps()` selects only `.cs`/`.csproj`/`.props`/`.targets`/`.resx` plus `c5_workflow.py`, `c5_projection.py`, `c5_campaign.py`, and `stryker-c5-config.json` (excluding `c5_runtime.py`, `c5_scoped.py`, `c5_publication.py`, and `test_c5_*.py`), so PR 1 and PR 2 return `not_applicable` vs `origin/main` and `qualified` on `HEAD`.
  3. Gate G2 (`scripts/check-verifier-tests.py` lines 1126-1185 and 1280-1290): allows `.py` files under `tests/Parchwell.Verifier.Tests/Mutation/` and rejects `deleted-test`, `changed-test-body`, and `changed-test-dependency`; PR 1 adds new `test_c5_publication.py` and PR 2 adds new `test_c5_publication_evidence.py` without editing any existing test file -> passes with zero G2 findings.
  4. Gate G3 (`scripts/mutation-gate-inputs.py` lines 115-118 and 250-290): checks only `stryker-c5-config.json`, `c5-runtime-qualification.json`, `c5-fast-suite-excluded.json`, and renames into mutation-excluded paths; none of PR 1-PR 3 changes those files -> passes.
  5. Gate G4 (`scripts/build-file-gate.py`), Gate G5 (`scripts/check-tests.py`), Gate G7 (`scripts/workflow-gate.py` lines 39-52): none of PR 1-PR 3 edits build/lock files, tests outside `tests/Parchwell.Verifier*/`, or `.github/workflows/` -> all pass.
  6. Gate G6 (`scripts/plan-scope-gate.py` lines 137, 252-253, 530-555, 945-964): covers PR 1 and PR 2 (Class A2 `/tests/Parchwell.Verifier.Tests/Mutation/`). Accepts via Route A once Hari posts `## Approval` naming the plan comment and r5 commit SHA (`ready-for-agent` is already applied by `haripraghash`), the PR links that plan comment and SHA whose `reading-list` `change` entries cover every modified file (`c5_runtime.py`, `c5_scoped.py`, `c5_publication.py`, `test_c5_publication.py`, `test_c5_publication_evidence.py`), commits carry an Antigravity trailer (named in `## Decision` `8304491134` point 12, never Codex per line 949), and G1 Codex reviews pass on `merge_group`. PR 3 touches H2 Hari-only paths (`docs/agents/`, `docs/engineering/`), so required reviewers route PR 3 to Hari.
  7. Startup read budget check (`.github/workflows/dotnet-verification.yml` lines 384-385; `scripts/startup-bytes.py` lines 1-30; `docs/engineering/startup-budgets.md` lines 433-537): `docs/agents/factory-control.md` is counted in the three `control-session` cells (`claude-code`: `95337`, `codex`: `89741`, `antigravity`: `97632` at `09d64014e473e1fbeebf892c72148a7ff8cb36b1`); PR 3 updates `docs/agents/factory-control.md` and remeasures all three via `scripts/startup-bytes.py measure` -> passes `check --rev HEAD`.
  8. Documentation checks (`.github/workflows/docs-advisory.yml` lines 1-23; `scripts/check-docs.mjs` lines 1-60; `scripts/docs-rules.mjs` lines 1-110): PR 3 obeys ASCII punctuation, valid relative links/headings, defined `ADR-NNN`/`S<N>` identifiers, and sequential ordered lists -> passes.
  9. Downstream runtime, publication, and dispatch routes (`c5_runtime.input_maps`, `c5_scoped.verify_scoped_guards`, `c5_scoped.parse_targets`, `c5_equivalence.prove`, `scripts/decision-log.py`, `docs/operations/verifier-mutation.md` line 42, live GitHub Actions REST API): PR 1 adds explicit `repo_root` support to `c5_runtime.py`; PR 2 adds explicit `declared_targets` to `c5_scoped.verify_scoped_guards`, recomputes `c5_equivalence.prove` directly from catalog-verified full-campaign shard zips without editing `c5_equivalence.py`, produces `--history` via `export-history`, distinguishes `wait_for_in_flight` (`suite_confirmed: false`) from confirmed suites, distinguishes `rerun_authorized` (`mode=rerun_failed_jobs`) from `dispatch_required` (`mode=new_dispatch`) under the 5-attempt cap, validates retry authorizations via `GET /repos/{owner}/{repo}/issues/comments/{id}` using `scripts/decision-log.py` trust rules, handles pre-2026-12-17 live `verifier-c5-mutation.yml` runs without aborting, and PR 3's two-checkpoint campaigns-first ordering plus in-place failed-job re-run recovery keeps the experiment dispatch and publication routes intact.
- **(e)** Checks defined by this plan and the independent source of every input each check reads:
  1. `c5_publication.py fingerprint` / `compare-inputs` (PR 1): reads Git objects solely from immutable commits verified against `--main-ref` (independent CLI/repo parameter) using fixed repository path constants (including all six `publication_inputs`, `c5_runtime.py` included) and `c5_runtime.input_maps(..., repo_root=repo_root)` discovery rules. Cross-consistency checks compare three independent files at commit `C` (`c5_workflow.py` AST literals, `stryker-c5-config.json`, and `.github/workflows/verifier-c5-mutation.yml` matrix). No expected input set is derived from a campaign's own summary or verdict record.
  2. `c5_publication.py verify-evidence` (PR 2): requires ALL FIVE external inputs (`--record`, `--history`, `--findings`, `--candidate`, `--artifact-catalog`; omitting any exits `2` with `invalid_argument`) and judges `--record` solely against independent sources: (i) Git commits and blobs resolved from `--repo-root` and `--main-ref` (`source_commit`, `expected.yaml`, `scenario.yaml`, `c5-fast-suite-excluded.json` hash and excluded count `len(committed_excluded_list)`, `c5_workflow.py` `TARGETS`/`PRIMARY_CUTS`, workflow matrices, `c5_scoped.verify_scoped_guards`); (ii) fixed policy constants (`break >= 60%`, `MAX_ATTEMPTS = 5`, weekly sweep `604800` s, full workflow path `.github/workflows/verifier-c5-mutation.yml`, `c5_equivalence.SCHEMA = 1`); (iii) mandatory `--artifact-catalog` (from GitHub Actions `/runs/{run_id}/artifacts`) as the authoritative source of `id`, `name`, `digest`, `expired`, and `workflow_run.{id,head_sha}` for every summary and shard artifact (including scoped `baseline_campaign`), verifying local zip SHA-256 against the catalog's `digest` whenever catalog `expired is False`, extracting `summary.json`/`campaign.json` (timestamps solely from verified `campaign.json`) and full-campaign shard `*mutation-report.json` files, and recomputing `c5_equivalence.prove` directly over those verified shard reports to assert deep equality with `prove.json`; (iv) mandatory `--candidate` (from the scenario run's candidate/results output), mandatory `--history` (produced by `c5_publication.py export-history` from live GitHub Actions REST, verified to carry `source == "github_actions_rest"`, both workflow paths, and EVERY cited campaign so empty/omitted histories fail closed with `history_missing_cited_campaign`), and mandatory `--findings` (produced by auditing trusted open repository issues via GitHub REST, verified to carry `source == "github_open_issues_audit"`, `open_issues_checked`, and `audited_at_utc >=` campaign timestamps so stale/un-audited findings fail closed with `findings_audit_invalid`); and (v) when any artifact is expired in `--artifact-catalog`, an independent durable receipt (`--durable-receipt FILE` outside `--record` or an immutable committed blob read strictly from `--main-ref` via `durable_receipt_commit_path`, binding `summary_sha256`, `campaign_sha256`, and for full-suite `prove_sha256`, `excluded_list_sha256`, and `shard_report_sha256s`). Zero checks take their rule selection, expected digest, expiration state, proof validity, history completeness, findings audit, matrix, exclusion count/hash, timestamp, shard report presence, or input fingerprint from unverified self-declared fields in `--record`.
  3. `c5_publication.py export-history` / `coverage-status` / `check-dispatch` (PR 2): computes expected inputs, changed targets, and scoped eligibility from `--head-commit` / `--target-commit` in Git and fixed `c5_scoped` guard rules independently of `--history` or GitHub API responses, requires full scoped guard/baseline/target validation on completed scoped runs in `--history` before counting them as covering (R17), validates all 8 CLI flag combinations deterministically (R18), marks `wait_for_in_flight` with `suite_confirmed: false` so unknown-suite active runs never satisfy campaigns-first, validates retry authorization comments independently from GitHub REST (`--retry-auth-comment-id`) or `--retry-auth-file` separating `mode=rerun_failed_jobs` (`rerun_authorized`, rejecting genuine threshold failures) from `mode=new_dispatch` (`dispatch_required`) while enforcing `MAX_ATTEMPTS = 5` on both, classifies provably pre-schema `main` ancestor runs as non-matching while still failing closed on unknown/non-`main`/post-schema errors (R15/R17/R18), and inspects verified `summary.json` inside SHA-256-checked artifact zips in `--repository` mode.
- **(f)** `none`. Read `docs/engineering/startup-budgets.md` on `main` at `09d64014e473e1fbeebf892c72148a7ff8cb36b1`: the only startup-budget file modified by this plan is `docs/agents/factory-control.md` (in PR 3), and PR 3 only adds the `**Mutation campaigns.**` paragraph without deleting or moving any existing rule text out of any startup-budget file.

## Sources

- Issue #1155: <https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1155>
- Revision r1 plan check (`8301521816`): <https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1155#issuecomment-8301521816>
- Revision r2 plan check (`8301755435`): <https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1155#issuecomment-8301755435>
- `## Decision` comment (`8304491134`): <https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1155#issuecomment-8304491134>
- Revision r3 plan check (`8304736719`): <https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1155#issuecomment-8304736719>
- Supplemental r3 plan check requesting r4 (`8305058312`): <https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1155#issuecomment-8305058312>
- Revision r4 plan check (`8305343033`): <https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1155#issuecomment-8305343033>
- Supplemental r4 plan check requesting r5 (`8306108096`): <https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1155#issuecomment-8306108096>
- GitHub Actions re-run documentation (preserves `GITHUB_SHA` and `GITHUB_REF`, up to 30 days): <https://docs.github.com/en/actions/how-tos/manage-workflow-runs/re-run-workflows-and-jobs>
- Related issue #1154 (merged commits `17786ad79`, `fb064be3e`, `087f22e96`): <https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1154>
- Historical different-commit approvals and evidence packs:
  - K04 DNS verdict approval: <https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1023#issuecomment-8114571240> (`results/K04/2026-12-26.json`, `results/K04/2026-12-26.md` lines 225-260)
  - C09 commit-throttling verdict approval: <https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066#issuecomment-8200464767> (`results/C09/2026-12-29.json`)
  - H02 consumer lag mutation decision: <https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8212520470> (`results/H02/2026-12-29.json`)
  - A06 verdict evidence pack and campaigns-first ordering: `results/A06/2027-01-01.json`, `results/A06/2027-01-01.md` lines 177-192
  - PR #1126 merge commit `9d5e9d05e157f3a218fff77e6269bb332e0bdc94`: <https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/1126>
  - Existing-test fixture rule precedent: <https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567>
  - Issue #602 fast-suite equivalence decisions: <https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/602#issuecomment-7224014847> and <https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/602#issuecomment-7256902057>
- Repository files read at `09d64014e473e1fbeebf892c72148a7ff8cb36b1`: all files listed in `## Reading list` below, plus `docs/blueprint.md` section 4 and `docs/adr/review-map.md`.

## Reading list

```reading-list
base 09d64014e473e1fbeebf892c72148a7ff8cb36b1
change tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py
change tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py
change tests/Parchwell.Verifier.Tests/Mutation/c5_publication.py
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_publication.py
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_publication_evidence.py
change docs/agents/factory-scenarios.md
change docs/agents/factory-control.md
change docs/operations/verifier-mutation.md
change docs/engineering/startup-budgets.md
section docs/agents/factory-scenarios.md heading Evidence pack
section docs/agents/factory-control.md heading Scenario workflow dispatch
section docs/operations/verifier-mutation.md heading Runtime qualification diagnostics
section docs/operations/verifier-mutation.md lines 37-43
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
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol blob
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol files
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 328-396
section tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py lines 230-240
section tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py lines 355-375
section tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py symbol validate_manifest
section tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py symbol validate_jobs
section tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py symbol terminal_report
section tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py lines 13-22
section tests/Parchwell.Verifier.Tests/Mutation/c5_equivalence.py symbol read_excluded
section tests/Parchwell.Verifier.Tests/Mutation/c5_equivalence.py symbol prove
section tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py symbol verify_scoped_guards
section tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py symbol load_verified_baseline
section tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py symbol parse_targets
section tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py symbol make_transport
section tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py symbol github_get_json
section tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py symbol _list_run_artifacts
section tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py symbol download_artifact_zip
section tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py lines 39-51
section tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py lines 604-627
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
section src/Parchwell.Verifier/VerifyRun/ProducerSubject/ProducerSubjectJudgement.cs lines 1-20
section docs/operations/a01-runtime-limits.json lines 1-20
section .github/workflows/verifier-c5-mutation.yml lines 1-25
section .github/workflows/verifier-c5-mutation.yml lines 205-289
section .github/workflows/verifier-c5-mutation-scoped.yml lines 1-55
section .github/workflows/dotnet-verification.yml lines 199-245
section .github/workflows/dotnet-verification.yml lines 380-390
section .github/workflows/docs-advisory.yml lines 1-23
section scripts/docs-skip-gate.py lines 128-161
section scripts/run-mutation-tests.py lines 187-273
section scripts/check-verifier-tests.py lines 1126-1185
section scripts/check-verifier-tests.py lines 1280-1290
section scripts/mutation-gate-inputs.py lines 115-118
section scripts/mutation-gate-inputs.py lines 250-290
section scripts/build-file-gate.py lines 1-25
section scripts/check-tests.py lines 1-25
section scripts/workflow-gate.py lines 39-52
section scripts/plan-scope-gate.py lines 135-155
section scripts/plan-scope-gate.py lines 245-260
section scripts/plan-scope-gate.py lines 530-555
section scripts/plan-scope-gate.py lines 945-965
section scripts/startup-bytes.py lines 1-30
section scripts/check-docs.mjs lines 1-60
section scripts/docs-rules.mjs lines 1-110
section scripts/adr-reading.py lines 1-25
section scripts/decision-log.py lines 1-80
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
section results/K04/2026-12-26.md lines 225-260
section results/C09/2026-12-29.json lines 1-20
section results/H02/2026-12-29.json lines 1-20
section results/A06/2027-01-01.json lines 702-715
section results/A06/2027-01-01.md lines 177-192
```

## Open questions for Hari

None

## Stop rule

The implementer stops and hands off under `AGENTS.md` GOVERNANCE "Handoffs" whenever it needs to change an external contract, a numbered requirement, a failure or blocking reason name, the scope (files allowed to change or paths that must not change), or any non-renewable runtime-qualification input or workflow file.
