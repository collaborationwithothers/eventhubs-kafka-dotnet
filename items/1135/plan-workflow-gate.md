# Issue #1135 PR 2 (`workflow-gate`) contract-grade plan

- **Issue:** #1135
- **PR name:** `workflow-gate` (PR 2 of 3 in the approved split)
- **Revision:** `r4`
- **Base commit (`main`):** `725c4465ccb26c1048717d309377945e4ee66c67`

## Goal and authority

### Quoted issue body (`Outcome` and `Acceptance criteria`)

> ## Outcome
>
> Scenario identifiers, execution phases, rehearsal membership, and infrastructure feature flags are defined in one single source of truth so onboarding or updating a standard scenario, rehearsal, or smoke run requires zero workflow file edits and zero synchronized list edits across tests and schemas. When a scenario genuinely needs a new or modified non-gate manual-dispatch workflow, agents can merge that workflow autonomously once an enforced, independent merge-queue workflow gate deterministically verifies its trigger, pinned actions, pre-Azure dispatch-budget guard, and unconditional teardown structure, while all CI gate workflows and scheduled cleanup workflows remain strictly human-approved.
>
> ## Acceptance criteria
>
> - [ ] Adding or updating a standard scenario's harness, smoke run, or rehearsal reads from one declarative scenario registry validated offline in CI, requiring no edits to workflow definitions or duplicated scenario-identifier lists across chart tests.
> - [ ] Branch protection keeps all CI verification gate workflows, mutation and offline-image gate workflows, merge-enqueue workflows, and scheduled cleanup workflows protected by human-only reviewer teams excluding agent bot accounts, while permitting agent merges on non-gate manual-dispatch workflows that pass the automated workflow gate.
> - [ ] An enforced, independent merge-group workflow gate rejects (and routes to Hari's head-commit approval) any change to a non-gate workflow unless its only trigger is manual dispatch, every external action reference is SHA-pinned to an approved allowlist, and every Azure-reaching job enforces `main`-only ref checking, depends on the pre-login dispatch-budget check, and preserves unconditional ephemeral teardown.
> - [ ] Recorded tests demonstrate the workflow gate rejecting `push`, `schedule`, `pull_request`, `pull_request_target`, and `merge_group` triggers, unpinned actions, missing dispatch-budget dependencies, and removed teardown guards on non-gate workflows.
> - [ ] No pull request can modify any workflow or script that judges its own merge eligibility without Hari's approval.

### Authorities in creation order

1. Issue #1135 body (`Outcome` and `Acceptance criteria`, updated `2026-12-31T09:32:45Z`).
2. `ready-for-agent` label event `41296506569` applied by `haripraghash` (`2026-12-30T21:22:21Z`).
3. Tool assignment comment `8235067382` by `haripraghash` (`2026-12-30T21:22:30Z`): `Tool: Antigravity`.
4. Approval comment `8235877267` (`2026-12-30T21:56:24Z`) confirming the three-PR split for issue #1135: PR 1 (`scenario-registry`, merged as PR #1140 at `5f89771ba796b87fe2b57654b505160f4f41e281`), PR 2 (`workflow-gate`, unblocked now that issue #1134 is closed and merged on `main`), and PR 3 (`workflow-admission`, deferred until PR 2, #1132, and #1133 merge to `main` under `docs/agents/factory-merge-autonomy.md`).
5. PR 1-scoped implementation decisions (`8236487608`, `8245684988`, `8245889615`, `8246526721`, `8246936368`, `8246944583`, `8248052668`) do not alter PR 2 scope. (Decision `8246526721` point 2's deferred `authorize` job for `.github/workflows/scenario-smoke.yml` is already present on `main` at `725c4465ccb26c1048717d309377945e4ee66c67`.)
6. Decision `8251229448` (`2026-12-31T10:20:15Z`, authorizing `r3` and check #3) and Decision `8253556508` (`2026-12-31T12:08:20Z`, authorizing `r4` to incorporate both security-hardening findings from check #3 `8251394975` and one fresh plan check). (Continuation comment `8250197840` is context only, not authority.)

### PR 2 goal

Deliver Gate `G7` (`scripts/workflow-gate.py`) with its SHA-pinned action allowlist (`scripts/workflow-action-allowlist.txt`), wire `G7` through `scripts/gate-route.py` into the required `.NET verification` check in `.github/workflows/dotnet-verification.yml`, document `G7` in `docs/agents/factory-merge-autonomy.md`, and add comprehensive offline tests demonstrating every rejection and routing case required by Acceptance criteria 3 and 4 while preserving Acceptance criterion 5 (all gate code, allowlist, and workflow files stay on class H2 Hari-only paths).

## Scope

### Allowed files (8 files)

- Create `scripts/workflow-gate.py`
- Create `scripts/workflow-action-allowlist.txt`
- Create `scripts/tests/test_workflow_gate.py`
- Modify `scripts/gate-route.py`
- Modify `scripts/tests/test_gate_route.py`
- Modify `.github/workflows/dotnet-verification.yml`
- Modify `docs/agents/factory-merge-autonomy.md`
- Modify `infra/scripts/phase/tests/test_workflow.py`

### Paths that must not change

- `.github/CODEOWNERS`, `AGENTS.md`, `CLAUDE.md`, `docs/agents/factory.md`, `docs/agents/factory-implementation.md`, `docs/agents/merge-procedure.md`, `docs/engineering/startup-budgets.md`, `docs/adr/ADR-018.md`, `docs/operations/factory-overview/receipt.md` (reserved for PR 3 `workflow-admission` after `G7` meets the bar on `main`).
- Every workflow under `.github/workflows/` other than `.github/workflows/dotnet-verification.yml`.
- `scripts/azure-trigger-gate.py`, `scripts/tests/test_azure_trigger_gate.py`, `scripts/dispatch-budget-gate.py`, `scripts/plan-scope-gate.py`, `scripts/docs-skip-gate.py`, `scripts/tests/test_docs_skip_gate.py`, `scripts/check-dotnet-matrix.py`, `scripts/merge-group-reuse.py`, `scripts/startup-bytes.py`.
- `infra/` (except `infra/scripts/phase/tests/test_workflow.py`), `charts/`, `src/`, `tests/`, `scenarios/`, `results/`.

### Size estimate

Estimate (as of 2026-12-31, based on `scripts/azure-trigger-gate.py` at 338 lines and `scripts/tests/test_azure_trigger_gate.py` at 509 lines): 8 files, approximately 970-1,280 lines added/modified across the gate script (~430 lines), allowlist (~12 lines), unit tests (~540 lines), `gate-route.py` + `test_gate_route.py` (~65 lines), `dotnet-verification.yml` (~25 lines), `factory-merge-autonomy.md` (~10 lines), and `test_workflow.py` (~3 lines).

## External contracts

### C1: `scripts/workflow-gate.py` CLI and output contract

- Command forms:
  - `python3 -I scripts/workflow-gate.py check` (used by `.github/workflows/dotnet-verification.yml` via `scripts/gate-route.py --gate G7`). Reads `GITHUB_EVENT_NAME` and inspects workflow files changed in the event diff:
    - `push` or `workflow_dispatch`: prints `workflow-gate: skipped event=<event>` to stdout and exits `0`.
    - `pull_request`: reads `GITHUB_EVENT_PATH` (`pull_request.head.sha`, `pull_request.base.ref`, `pull_request.base.sha`), verifies local `HEAD` matches `pull_request.head.sha`, computes `merge-base` against `refs/remotes/origin/main` (when `base.ref == "main"` and ref exists) or `base.sha`, and inspects changed `.github/workflows/*` paths in `git diff --raw --no-renames --no-ext-diff -z <base> <head>`.
    - `merge_group`: reads `GITHUB_SHA`, verifies `git rev-list --parents -n 1 <GITHUB_SHA>` has exactly 2 parents (`p1`, `p2`), and inspects changed `.github/workflows/*` paths in `git diff --raw --no-renames --no-ext-diff -z <p1> <GITHUB_SHA>`.
    - Any other or unset `GITHUB_EVENT_NAME`: usage error (exit `2`).
  - `python3 -I scripts/workflow-gate.py check --base <rev> --head <rev>` (for offline/test git diff checks without GitHub event env vars).
  - `python3 -I scripts/workflow-gate.py check --root <dir> --files <relpath> [<relpath> ...]` (for offline unit tests checking workflow files directly under `<dir>`, plus `--allowlist <path>` optional override defaulting to `scripts/workflow-action-allowlist.txt` relative to `scripts/workflow-gate.py`).
- Uses only the Python standard library plus PyYAML (`yaml.BaseLoader`), importing `yaml` lazily inside runtime functions (never at module top level) so `scripts/tests/test_gate_route.py` `RulePointerTests` can import `FAILURE_NAMES` and `RULE_POINTERS` under stdlib-only `python3 -I`. Makes zero network calls and writes nothing to GitHub.
- Every output line starts with `PREFIX = "workflow-gate: "`.
- Exit codes: `0` pass or skipped, `1` rejection (one or more findings), `2` usage, missing PyYAML, allowlist error, or git error.
- On pass with no changed `.github/workflows/*` files: stdout `workflow-gate: PASS no workflow files changed\n`, exit `0`.
- On pass when only non-gate workflows were deleted (0 non-deleted workflow files checked): stdout `workflow-gate: PASS 0 workflow file(s) checked\n`, exit `0`.
- On pass with `N >= 1` changed non-deleted workflow files: stdout `workflow-gate: PASS <N> workflow file(s) checked\n`, exit `0`.
- On rejection (exit `1`): each finding written to stderr as `workflow-gate: <code>: <path>: <detail>\n`, followed by rule pointer lines from `RULE_POINTERS` for each distinct code in order of first appearance:
  - `workflow-gate: rule <code>: docs/agents/factory-merge-autonomy.md "Merge autonomy" G7\n`
  - `workflow-gate: fix <code>: <ASCII fix text>\n`
- On error/usage (exit `2`): stderr `workflow-gate: <code>: <detail>\n` (`code` in `{"usage", "error"}`) followed by its `rule`/`fix` pointer lines.
- Exports module-level `FAILURE_NAMES` tuple and `RULE_POINTERS` dict covering every `FAILURE_NAMES` entry plus `"usage"` and `"error"` (checked by `scripts/tests/test_gate_route.py` `RulePointerTests`).

### C2: `scripts/workflow-action-allowlist.txt`

- UTF-8 text file in `/scripts/` (class H2 Hari-only).
- Blank lines and lines whose stripped text starts with `#` are ignored.
- Every other stripped line must match `^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_./-]+)?@[0-9a-f]{40}$` (40 lowercase hex SHA). Any invalid line, empty allowlist, or unreadable file fails closed with exit `2` (`error`).
- Initial entries (exact 5 external actions used across the 20 non-gate workflows on `main` at `725c4465ccb26c1048717d309377945e4ee66c67`):
  - `actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1`
  - `actions/setup-dotnet@a98b56852c35b8e3190ac28c8c2271da59106c68`
  - `actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02`
  - `azure/login@7184910d9eb2b1c5e48f7073824a90609bb9b6d6`
  - `hashicorp/setup-terraform@dfe3c3f87815947d99a8997f908cb6525fc44e9e`

### C3: Human-reserved workflow set (`RESERVED_WORKFLOWS`)

`RESERVED_WORKFLOWS` in `scripts/workflow-gate.py` is the frozenset of basenames:
- `b10-offline-image.yml`
- `cleanup-wip-branches.yml`
- `docs-advisory.yml`
- `dotnet-verification.yml`
- `sweeper.yml`
- `verifier-c5-mutation-scoped.yml`
- `verifier-c5-mutation.yml`
- `verifier-c5-sizing.yml`
- `wait-timer-test.yml`

(When issue #1132 merges a merge-enqueue workflow, that workflow's filename will be added to `RESERVED_WORKFLOWS` in #1132 or PR 3 `workflow-admission`.)

### C4: `scripts/gate-route.py` and `scripts/tests/test_gate_route.py` update

- `GATES = ("G2", "G3", "G4", "G5", "G6", "G7")`
- Docstring, `parse_arguments` error text (`--gate <G2|G3|G4|G5|G6|G7> is required before --`), and `RULE_POINTERS["usage"]` fix text (`run as gate-route.py --gate <G2, G3, G4, G5, G6 or G7> -- <gate command> on a merge_group, pull_request, push or workflow_dispatch event`) updated to include `G7`.
- In `scripts/tests/test_gate_route.py`:
  - `RulePointerTests.SCRIPTS` adds `"workflow-gate"`, and `test_every_code_has_a_pointer` adds `expected["workflow-gate"] = set(self.modules["workflow-gate"].FAILURE_NAMES) | {"usage", "error"}`.
  - `WorkflowContractTests.REQUIRED_GATES` adds `("dotnet-verification", "--gate G7 ")`.
  - `WorkflowContractTests.GATE_TEST_FILES` (6 stdlib test files matching `        run: python3 -I -m unittest discover -s scripts/tests -p {name} -v\n`) stays unchanged; `WorkflowContractTests` adds `PYYAML_GATE_TEST_FILES = ("test_workflow_gate.py",)` checked in `violations()` R5 against the exact isolated venv line `        run: "$RUNNER_TEMP/azure-trigger-gate/bin/python" -I -m unittest discover -s scripts/tests -p {name} -v\n` (requiring exactly 1 matching line).
  - `WorkflowContractTests.mutants()` adds `M14` removing the G7 step and `test_gate_rules_reject_mutants` updates `assertEqual(len(mutants), 14)`.

### C5: `.github/workflows/dotnet-verification.yml` wiring

- In job `dotnet-verification`, immediately after `Check admitted-path plan scope and provenance` (G6) and immediately before `Download verification reports`, add:
  - Step name: `Check non-gate workflows`
  - `env: { GH_TOKEN: ${{ github.token }} }`
  - `shell: bash`
  - Downloads and SHA-256-verifies the exact pinned PyYAML 6.0.3 wheel already pinned in `Check Azure workflow triggers` (`pyyaml-6.0.3-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl`, SHA-256 `ba1cc08a7ccde2d2ec775841541641e4548226580ab850948cbfda66a1befcdc`), creates `$RUNNER_TEMP/workflow-gate` via `python3 -I -m venv`, installs with `--no-index --no-deps --disable-pip-version-check`, and runs:
    `python3 -I scripts/gate-route.py --gate G7 -- "$RUNNER_TEMP/workflow-gate/bin/python" -I scripts/workflow-gate.py check`
  - Uses `python3 -I ` for every `python3` invocation in the step so `WorkflowContractTests` R1, R2, R3, R4, and R6 in `scripts/tests/test_gate_route.py` hold.
- In job `dotnet-verification`, immediately after `Test the plan scope gate` and before `Test the aggregate checker`, add:
  - Step name: `Test the workflow gate`
  - `if: ${{ !cancelled() }}`
  - `run: "$RUNNER_TEMP/azure-trigger-gate/bin/python" -I -m unittest discover -s scripts/tests -p test_workflow_gate.py -v`
  - Keeps `Test the Azure trigger gate` -> `Test the verifier test gate` adjacency intact for `scripts/tests/test_azure_trigger_gate.py` `test_t29_wiring`, and keeps `Test the gate routing` -> `Test the docs skip gate` adjacency intact for `scripts/tests/test_docs_skip_gate.py` `test_t14_workflow_contract_wiring`.

### C6: `docs/agents/factory-merge-autonomy.md` update

- Add a `G7 Non-gate workflows` row to the gate table under `## Merge autonomy` documenting what G7 rejects and how conditions 1, 2, and 3 are satisfied (noting `workflow-gate.py`, `workflow-action-allowlist.txt`, and `dotnet-verification.yml` are class H2 Hari-only, and PR 3 `workflow-admission` records the `main` commit SHA when admitting non-gate workflows).
- Update the `Gate routing` sentence from `Each of G2, G3, G4, G5 and G6 runs through scripts/gate-route.py` to `Each of G2, G3, G4, G5, G6 and G7 runs through scripts/gate-route.py`.

## Enforced checks

`FAILURE_NAMES` in `scripts/workflow-gate.py`:
`("invalid-diff-path", "binding-parents", "reserved-workflow", "unreadable-workflow", "forbidden-trigger", "unpinned-action", "disallowed-action", "missing-dispatch-budget", "missing-main-ref-guard", "missing-teardown-guard")`

1. **E1 (`invalid-diff-path`):** Every changed path in `git diff --raw --no-renames --no-ext-diff -z` must decode as valid UTF-8 and satisfy path hygiene (non-empty, no NUL, no `\`, no `//`, no leading or trailing `/`, no `.` or `..` segments). Any invalid path fails closed with `invalid-diff-path`.
2. **E2 (`binding-parents`):** On `merge_group`, `GITHUB_SHA` must have exactly 2 local parents (`git rev-list --parents -n 1`). Otherwise fail with `binding-parents`.
3. **E3 (`reserved-workflow`):** Any changed path under `.github/workflows/` whose basename is in `RESERVED_WORKFLOWS` (whether added, modified, type-changed, or deleted) fails with `reserved-workflow`.
4. **E4 (`unreadable-workflow`):** Any non-deleted changed path under `.github/workflows/` that (a) has a non-regular git mode (outside `{"000000", "100644", "100755"}`), (b) is in a subdirectory (more than 3 `/`-separated segments) or does not end in `.yml` or `.yaml` (case-insensitive), (c) cannot be read as UTF-8, (d) fails strict `yaml.BaseLoader` parsing (rejecting duplicate mapping keys, `<<` merge keys, non-string mapping keys, invalid YAML, or recursion errors), or (e) fails schema typing (`document` mapping, `on` str/list-of-str/dict, `jobs` non-empty mapping of job mappings, `steps` list of step mappings, `environment` str or dict with str `name`, `permissions` str or dict, `uses` str, `runs-on` str/non-empty list-of-str/non-empty dict, `needs` str or list-of-str, `if` str, `env` dict, `outputs` dict, `continue-on-error` str or bool, `defaults` dict, `defaults.run` dict, `defaults.run.shell` str, `defaults.run.working-directory` str, step `with` dict, step `shell` str, step `run` str, step `working-directory` str) fails with `unreadable-workflow`.
5. **E5 (`forbidden-trigger`):** Normalized lowercase `on` event list must be strictly `["workflow_dispatch"]`. Any other trigger (`push`, `schedule`, `pull_request`, `pull_request_target`, `merge_group`, `workflow_call`, `workflow_run`, `repository_dispatch`, empty list, or multiple triggers) fails with `forbidden-trigger`.
6. **E6 (`unpinned-action`):** Every `step.uses` and job-level `uses` must match `^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_./-]+)?@[0-9a-f]{40}$`. Tags (`@v4`), branches (`@main`), short SHAs, `docker://`, local `./` actions, and `${{ ... }}` expressions fail with `unpinned-action`.
7. **E7 (`disallowed-action`):** Any job-level `uses` (reusable workflow call, even if SHA-pinned) fails with `disallowed-action`. Any SHA-pinned `step.uses` not present in `scripts/workflow-action-allowlist.txt` fails with `disallowed-action`.
8. **E8 (`missing-dispatch-budget`):** A job is **Azure-reaching** if any of the following holds: (a) it defines `environment` (any non-empty string or mapping), (b) the workflow or job grants `id-token: write` or `permissions: write-all`, (c) any step `uses` matches `^azure/login(@|/|$)` (case-insensitive), (d) `runs-on` triggers any `azure-trigger-gate.py` runner marker (contains `${{`, is a mapping, is missing, or contains a label outside `HOSTED_LABELS`), or (e) any job/step `run`, `env`, or `with` string matches `secrets\s*(\.\s*|\[\s*['"])(azure|arm)_` (case-insensitive). If the workflow has at least one Azure-reaching job:
   - The workflow must define a job named `authorize` that is NOT Azure-reaching, has no `if`, has no `container`, has `continue-on-error` absent or case-insensitive `"false"`, has no workflow-level or `authorize`-level `defaults.run.shell` other than omitted or `"bash"`, has no workflow-level or `authorize`-level `defaults.run.working-directory`, has no `authorize` job-level `env`, has no hijack key (`PATH`, `BASH_ENV`, `ENV`, `IFS`, `SHELLOPTS`, any `LD_*`, any `*_PROXY`, any `SSL_*`, or any `GITHUB_*` other than `GITHUB_TOKEN`, all case-insensitive) in workflow-level `env`, and has `steps` of length 2 where:
     - step 0 has `uses` matching `actions/checkout@<allowlisted SHA>`, `with.ref == "${{ github.sha }}"`, no `with.path`, no `with.repository`, no `env`, no `run`, no `if`, and `continue-on-error` absent or case-insensitive `"false"`;
     - step 1 has a non-empty string `id` (`<bid>`), no `if`, `continue-on-error` absent or case-insensitive `"false"`, `shell` omitted or `"bash"`, no `working-directory`, `env` keys (if present) a subset of `{"GITHUB_TOKEN", "ISSUE_NUMBER", "SMOKE_TARGET", "SCENARIO", "RUN_KIND"}`, and a single-line stripped `run` containing no `${{`, no newlines, and no shell metacharacters (`;`, `&`, `|`, `<`, `>`, `` ` ``, `$(`, `#`), split on ASCII whitespace into raw tokens (without quote-erasure) whose first 3 tokens are `["python3", "-I", "scripts/dispatch-budget-gate.py"]` and whose remaining tokens consist exclusively of strict `--flag value` pairs (no `--flag=value`, no `--offline`, no unknown flags, no positional arguments, no duplicate flags) where:
       - `--workflow` appears once with exact raw value `<this-workflow-basename>`,
       - `--github-output` appears once with exact raw value `"$GITHUB_OUTPUT"`,
       - `--step-summary` (optional, at most once) has exact raw value `"$GITHUB_STEP_SUMMARY"`,
       - each optional flag in `{"--issue-number", "--target", "--scenario", "--run-kind"}` (at most once each) has a raw value matching either an exact double-quoted simple variable `^"\$[A-Z_][A-Z0-9_]*"$` or a plain literal `^[A-Za-z0-9._-]+$`;
     - `authorize.outputs.authorized_attempt` equals `${{ steps.<bid>.outputs.authorized_attempt }}`.
   - Every Azure-reaching job must include `"authorize"` in `needs` and must have a job-level `if` whose top-level `&&` conjuncts (after stripping optional outer `${{ ... }}`, rejecting any top-level `||`) contain `needs.authorize.outputs.authorized_attempt == github.run_attempt` and, whenever any top-level conjunct contains `always()`, also contain `needs.authorize.result == 'success'`.
9. **E9 (`missing-main-ref-guard`):** For every Azure-reaching job:
   - The job must not define `container`; no hijack key (`GITHUB_REF`, `PATH`, `BASH_ENV`, `ENV`, `IFS`, `SHELLOPTS`, or any `LD_*`, all case-insensitive) may appear in workflow-level `env`, job-level `env`, or any step-level `env` in that job; neither workflow-level nor job-level `defaults.run.shell` may be set to anything other than `"bash"`; and neither workflow-level nor job-level `defaults.run.working-directory` may be set.
   - Step index `0` (`steps[0]`, with zero steps before it) must have no `if`, `continue-on-error` absent or case-insensitive `"false"`, `shell` omitted or `"bash"`, no `working-directory`, and `run` whose first two non-empty stripped lines are `set -euo pipefail` and `test "$GITHUB_REF" = refs/heads/main`.
10. **E10 (`missing-teardown-guard`):** For every Azure-reaching job (requiring no job-level `container`, workflow-level and job-level `defaults.run.shell` omitted or `"bash"`, workflow-level and job-level `defaults.run.working-directory` absent, and no key in `{"PATH", "BASH_ENV", "ENV", "IFS", "SHELLOPTS"}` or `LD_*` case-insensitively in workflow-level, job-level, or step-level `env`):
    - **Stop job** (`environment` name case-insensitively equals `parchwell-sweeper`): must not mention `apply-ephemeral` in any step `run`; job-level `if` top-level `&&` conjuncts must include `always()` and contain no literal `false` conjunct (case-insensitive); and must have a step with `always()` in its top-level `&&` `if` conjuncts (no top-level `||`, no literal `false` conjunct), `continue-on-error` absent or case-insensitive `"false"`, `shell` omitted or `"bash"`, no `working-directory`, and stripped `run` equal to `bash infra/scripts/lifecycle/lifecycle.sh stop-cluster` or `PARCHWELL_PRIVATE_DIRECTORY="$STOP_PRIVATE_DIRECTORY" bash infra/scripts/lifecycle/lifecycle.sh stop-cluster`.
    - **All other Azure-reaching jobs** (including `parchwell-scenarios` and any job with `azure/login`, `id-token: write`, or self-hosted runner): must have a step with `always()` in its top-level `&&` `if` conjuncts (no top-level `||`, no literal `false` conjunct), `continue-on-error` absent or case-insensitive `"false"`, `shell` omitted or `"bash"`, no `working-directory`, stripped `run` equal to `bash infra/scripts/lifecycle/lifecycle.sh destroy-ephemeral`, and step index strictly greater than every step whose `run` mentions `apply-ephemeral` or invokes `phase.sh` with a subcommand outside the post-destroy cleanup/reporting set (`report`, `disable-dns-logging`, `delete-policies`, or `cleanup-*`, matching `.github/workflows/scenario.yml` lines 806, 812, 830, 842). Additionally, if any step in the job mentions `start-cluster`, either the same job has an `if: always()...` `stop-cluster` step (`shell` omitted or `"bash"`, no `working-directory`) at a strictly greater index than `start-cluster`, or another job `K` in the same workflow includes this job in `K.needs`, has `always()` and no literal `false` conjunct (case-insensitive) in `K.if` top-level `&&` conjuncts, and has a valid `if: always()...` `stop-cluster` step (`shell` omitted or `"bash"`, no `working-directory`).
11. **E11 (`usage` / `error`):** Invalid CLI invocation, unsupported `GITHUB_EVENT_NAME`, missing required env vars, local `HEAD` mismatch on `pull_request`, missing/invalid allowlist, unimportable PyYAML, or failed git subprocess exits `2` (routed as fail by `scripts/gate-route.py`).

## Numbered requirements

- **R1:** WHEN `scripts/workflow-gate.py check` runs on `push` or `workflow_dispatch`, THEN it prints `workflow-gate: skipped event=<event>` and exits `0`.
- **R2:** WHEN `scripts/workflow-gate.py check` runs on `pull_request` or `merge_group` and no `.github/workflows/*` path changed (or only a non-gate workflow was deleted), THEN it prints `workflow-gate: PASS ...` and exits `0`.
- **R3:** WHEN a changed `.github/workflows/*` path is in `RESERVED_WORKFLOWS` (including deletion), THEN the gate emits `reserved-workflow` and exits `1`.
- **R4:** WHEN a changed non-gate workflow file is unreadable, non-regular, nested, non-`.yml`/`.yaml`, invalid YAML, has duplicate keys or `<<` merge keys, or has invalid field types, THEN the gate emits `unreadable-workflow` and exits `1`.
- **R5:** WHEN a changed non-gate workflow declares any trigger other than `workflow_dispatch` alone (including `push`, `schedule`, `pull_request`, `pull_request_target`, `merge_group`, `workflow_call`, or `workflow_dispatch` combined with another trigger), THEN the gate emits `forbidden-trigger` and exits `1`.
- **R6:** WHEN a changed non-gate workflow contains an unpinned `uses` (tag, branch, short SHA, `docker://`, local `./`, expression) or a disallowed/reusable `uses`, THEN the gate emits `unpinned-action` or `disallowed-action` respectively and exits `1`.
- **R7:** WHEN a changed non-gate workflow contains an Azure-reaching job without a valid `authorize` job (no `container`, exact checkout with no `with.path`/`with.repository`/`env`, strict raw-token non-offline `dispatch-budget-gate.py --workflow <basename> --github-output "$GITHUB_OUTPUT"` with no `${{`, no unquoted `$VAR`, no `#`/duplicate/unknown flags, allowlisted `authorize.steps[1].env` keys only, no `working-directory` or hijack `env:` keys, and `outputs.authorized_attempt`) or without `needs: [..., authorize]` and unbypassable `if:` conjuncts (`needs.authorize.outputs.authorized_attempt == github.run_attempt`, plus `needs.authorize.result == 'success'` when `always()` is present), THEN the gate emits `missing-dispatch-budget` and exits `1`.
- **R8:** WHEN a changed non-gate workflow contains an Azure-reaching job without an unconditional step-index-`0` `set -euo pipefail` + `test "$GITHUB_REF" = refs/heads/main` guard step (or sets `container`, `working-directory`, non-`"bash"` `shell`, or hijack `env:` keys `GITHUB_REF`/`PATH`/`BASH_ENV`/`ENV`/`IFS`/`SHELLOPTS`/`LD_*`), THEN the gate emits `missing-main-ref-guard` and exits `1`.
- **R9:** WHEN a changed non-gate workflow contains an Azure-reaching job missing unconditional (`always()` top-level `&&` conjunct, no literal `false` conjunct) `destroy-ephemeral` (or `stop-cluster` for `parchwell-sweeper` stop jobs and `start-cluster` jobs, including no literal `false` conjunct on stop-job `if:`, no `container`, no `working-directory`, and no `PATH`/`BASH_ENV`/`ENV`/`IFS`/`SHELLOPTS`/`LD_*` overrides), THEN the gate emits `missing-teardown-guard` and exits `1`.
- **R10:** WHEN `scripts/gate-route.py --gate G7 -- <cmd>` runs on `merge_group` and `<cmd>` exits non-zero, THEN `gate-route.py` exits `1` (`G7 FAIL ... reason=not-approved`) unless Hari (`id=32069184`, `type=User`) approved the PR head commit (`G7 APPROVED ...`, exit `0`); on `pull_request` it reports `G7 REPORT ROUTED-TO-HARI` and exits `0`.
- **R11:** WHEN `.github/workflows/dotnet-verification.yml` runs, THEN `G7` runs in job `dotnet-verification` immediately after `G6` and before `Download verification reports` using `python3 -I` and the SHA-256-pinned PyYAML 6.0.3 wheel, and `test_workflow_gate.py` runs in the same job after `Test the plan scope gate`.

## Invariants and safety rules

- **Hard safety rule 8 & 9:** `.github/workflows/dotnet-verification.yml` keeps its exact existing triggers (`pull_request`, `push` on `main`, `merge_group`, `workflow_dispatch`); `scripts/azure-trigger-gate.py` remains untouched and enforced.
- **AC5 independence:** `scripts/workflow-gate.py`, `scripts/workflow-action-allowlist.txt`, `scripts/gate-route.py`, and `.github/workflows/dotnet-verification.yml` all live on class H2 Hari-only paths (`/.*/`, `/scripts/`). No agent PR can modify G7 or its allowlist without Hari's approval.
- **Zero network / read-only:** `scripts/workflow-gate.py` makes no network calls and modifies no files.
- **Standing fixture rule (Plan rule 2):** When updating `scripts/tests/test_gate_route.py` for `G7` (`FIXES["usage"]`, `RulePointerTests.SCRIPTS`, `RulePointerTests.test_every_code_has_a_pointer`, `WorkflowContractTests.REQUIRED_GATES`, `WorkflowContractTests.PYYAML_GATE_TEST_FILES`, and `mutants`) and `infra/scripts/phase/tests/test_workflow.py` (`B10AbruptWorkflowTests.BASE_WORKFLOWS['.github/workflows/dotnet-verification.yml']` and the comment above it), the implementer may only: (a) update expected usage strings, gate/test lists, and the `dotnet-verification.yml` SHA-256 entry to reflect the exact `G7` contract above while keeping every existing assertion, other `BASE_WORKFLOWS` entry, and boundary intact, or (b) add new assertions/mutants for `G7`. Removing any existing test case, loosening any assertion, or weakening any existing mutant `M1`-`M13` is forbidden. Every edit to `scripts/tests/test_gate_route.py` and `infra/scripts/phase/tests/test_workflow.py` must be listed in the PR implementation notes.

## Test map

All new tests live in `scripts/tests/test_workflow_gate.py` (plus `G7` routing, rule-pointer, and workflow-wiring tests in `scripts/tests/test_gate_route.py`).

| ID | Covers | Named test | Inputs & boundaries | Literal expected result |
|---|---|---|---|---|
| T1 | R1, E11 | `test_push_and_workflow_dispatch_skip` | `GITHUB_EVENT_NAME=push` and `workflow_dispatch`, `argv=["check"]` | Exit `0`, stdout `workflow-gate: skipped event=push\n` / `workflow-gate: skipped event=workflow_dispatch\n`, stderr `""` |
| T2 | R2 | `test_no_workflow_changes_and_non_gate_delete_pass` | Temp git repo: commit editing `README.md`; commit deleting `.github/workflows/temp-smoke.yml` | Exit `0`, stdout `workflow-gate: PASS no workflow files changed\n` / `workflow-gate: PASS 0 workflow file(s) checked\n` |
| T3 | R3, E3 | `test_reserved_workflows_rejected_on_modify_and_delete` | Each of the 9 `RESERVED_WORKFLOWS` modified, plus `sweeper.yml` deleted | Exit `1`, stderr starts with `workflow-gate: reserved-workflow: .github/workflows/<name>: ` and ends with `G7` rule/fix pointer lines |
| T4 | R4, E1, E4 | `test_unreadable_duplicate_key_merge_key_nested_and_symlink_rejected` | Duplicate YAML key, `<<` merge key, invalid YAML syntax, nested `.github/workflows/sub/a.yml`, `.txt` file, symlink mode `120000` | Exit `1`, stderr code `unreadable-workflow` with `G7` pointers |
| T5 | R5, E5 | `test_forbidden_triggers_rejected` | Non-gate workflow with each of `push`, `schedule`, `pull_request`, `pull_request_target`, `merge_group`, `workflow_call`, and `[workflow_dispatch, push]` | Exit `1`, stderr code `forbidden-trigger` for each case |
| T6 | R6, E6, E7 | `test_unpinned_and_disallowed_actions_rejected` | `actions/checkout@v4`, `actions/checkout@main`, `actions/checkout@1234567`, `docker://alpine`, `./local`, `${{ inputs.act }}` (`unpinned-action`); unknown 40-hex SHA action and job-level `uses: org/repo/.github/workflows/x.yml@<40-hex>` (`disallowed-action`) | Exit `1`, exact `unpinned-action` vs `disallowed-action` codes |
| T7 | R7, E8 | `test_missing_or_bypassed_dispatch_budget_rejected` | Azure job with: missing `authorize` job; `authorize` missing `dispatch-budget-gate.py`; wrong `--workflow other.yml`; `--offline ./forged`; `--offline=./forged`; duplicate `--workflow`; `#` comment in `run`; unknown flag `--foo bar`; positional argument; unquoted `$EXTRA` word-splitting; `${{ inputs.issue_number }}` interpolation in `run`; `container:` on `authorize`; `LD_PRELOAD`/`HTTPS_PROXY`/`EXTRA` in `authorize` `env:`; shell chaining `&& true`; single `&` backgrounding (`... & python3 -c "..."`); custom `shell: bash -c 'true' {0}` on `authorize` step 1; non-`"bash"` `defaults.run.shell`; `defaults.run.working-directory` or step `working-directory` on `authorize` step 1; `actions/checkout` `with.path` or `with.repository`; `PATH`/`BASH_ENV`/`ENV`/`GITHUB_OUTPUT` in workflow `env:`; `continue-on-error: true` on budget step; spoofed `outputs.authorized_attempt: ${{ github.run_attempt }}`; Azure job missing `needs: authorize`; missing `if:`; `if: true \|\| needs.authorize.outputs.authorized_attempt == github.run_attempt`; `if: always() && needs.authorize.outputs.authorized_attempt == github.run_attempt` (missing `needs.authorize.result == 'success'`) | Exit `1`, stderr code `missing-dispatch-budget` for every subcase |
| T8 | R8, E9 | `test_missing_or_late_main_ref_guard_rejected` | Azure job with: no `refs/heads/main` step; pre-guard `run:` step at index `0` (guard at index `1`); guard step after `azure/login`; guard step with `if: always()`; guard step with `continue-on-error: true`; guard step without `set -euo pipefail`; custom `shell:` on guard step; non-`"bash"` `defaults.run.shell`; `defaults.run.working-directory` or step `working-directory` on guard step; job-level `container:`; `GITHUB_REF`, `PATH`, `BASH_ENV`, `ENV`, `IFS`, `SHELLOPTS`, or `LD_PRELOAD` in workflow/job/step `env:` | Exit `1`, stderr code `missing-main-ref-guard` for every subcase |
| T9 | R9, E10 | `test_missing_or_weakened_teardown_guard_rejected` | `parchwell-scenarios` job with: no `destroy-ephemeral` step; `destroy-ephemeral` without `always()`; `destroy-ephemeral` with `if: false && always()`; `destroy-ephemeral` with `if: always() \|\| false`; `destroy-ephemeral` with `continue-on-error: true`; custom `shell:` on `destroy-ephemeral` or non-`"bash"` `defaults.run.shell`; `defaults.run.working-directory` or step `working-directory` on `destroy-ephemeral`; job-level `container:`; `PATH`/`BASH_ENV`/`ENV`/`IFS`/`SHELLOPTS`/`LD_PRELOAD` in workflow/job/step `env:`; `destroy-ephemeral` ordered before `apply-ephemeral`; `start-cluster` with no `stop-cluster` in same job or downstream `always()` job; `parchwell-sweeper` or downstream `K` stop job with `if: always() && false && ...`, without `always()` on job `if:`, without `stop-cluster`, with custom `shell:`, with `working-directory`, or with `container:` | Exit `1`, stderr code `missing-teardown-guard` for every subcase |
| T10 | R2, E5-E10 | `test_committed_tree_non_gate_workflows` | All 14 standard non-gate workflows on `main` (`archive-smoke.yml`, `b10-abrupt-trial.yml`, `c06-static-smoke.yml`, `c14-fencing-smoke.yml`, `c18-stop-smoke.yml`, `cluster-smoke.yml`, `k02-cpu-smoke.yml`, `k03-heap-cluster-trial.yml`, `k03-heap-trial.yml`, `k03-memory-smoke.yml`, `k03-producer-smoke.yml`, `scenario-rehearsal.yml`, `scenario-smoke.yml`, `scenario.yml`) pass; all 6 read-only extract workflows (`c05-throttle-extract.yml`, `c18-attribution-extract.yml`, `h02-client-lag.yml`, `h02-lag-log.yml`, `judge-recount.yml`, `published-inputs-smoke.yml`) fail with `missing-teardown-guard` (routing to Hari) | Exact pass (`0`) for all 14, exact `missing-teardown-guard` (`1`) for all 6 |
| T11 | E2, E11 | `test_merge_group_binding_and_usage_errors` | `merge_group` commit with 1 parent (`binding-parents`, exit `1`); unsupported event, bad CLI flag, missing/invalid allowlist (exit `2`) | Exact exit codes and codes |
| T12 | R10, C4 | `test_gate_route_g7_end_to_end` (in `test_workflow_gate.py` and `test_gate_route.py`) | `gate-route.py --gate G7` on `merge_group` failing without Hari approval (`1`, `G7 FAIL ... reason=not-approved`), passing with Hari head approval (`0`, `G7 APPROVED ... review=11`), and `pull_request` reporting (`0`, `G7 REPORT ROUTED-TO-HARI ...`) | Exact exit codes and last stdout lines |
| T13 | C1, C4, C5, R11 | `RulePointerTests` and `WorkflowContractTests` in `scripts/tests/test_gate_route.py` | `"workflow-gate"` in `RulePointerTests.SCRIPTS` and `test_every_code_has_a_pointer`; `("dotnet-verification", "--gate G7 ")` in `REQUIRED_GATES`; `test_workflow_gate.py` in `PYYAML_GATE_TEST_FILES` checked by R5; mutant `M14` removing G7 step produces exactly 1 violation (`len(mutants) == 14`) | All existing + new assertions pass |
| T14 | C5, R11 | `B10AbruptWorkflowTests.test_all_preexisting_workflows_unchanged` in `infra/scripts/phase/tests/test_workflow.py` | `BASE_WORKFLOWS['.github/workflows/dotnet-verification.yml']` updated to SHA-256 of modified `.github/workflows/dotnet-verification.yml` | Exit `0`, all 6 `BASE_WORKFLOWS` hashes match |

## Plan-check questions (a) to (f)

- **(a) Effort scaling:** Zero unbounded loops or runtime-sized work. `scripts/workflow-gate.py` processes only the changed `.github/workflows/*` files in one PR diff (and 20 committed non-gate workflows in `T10`), makes zero network calls, and runs offline in under 2 seconds.
- **(b) Scope alignment vs authority:** Matches issue #1135 `Outcome` and `Acceptance criteria` 3, 4, and 5 and approval `8235877267`'s PR 2 (`workflow-gate`) scope. Does not broaden scope into PR 3 (`workflow-admission` ruleset/CODEOWNERS/doc changes). Read-only archive-extract workflows (`c05-throttle-extract.yml`, `c18-attribution-extract.yml`, `h02-client-lag.yml`, `h02-lag-log.yml`, `judge-recount.yml`, `published-inputs-smoke.yml`) are not exempted from teardown checks and therefore route safely to Hari's head-commit approval when modified, preserving AC3 without adding an unapproved exemption.
- **(c) External dependencies:** None. `scripts/dispatch-budget-gate.py`, `scripts/gate-route.py`, `.github/workflows/dotnet-verification.yml`, and the SHA-256-pinned `pyyaml-6.0.3` wheel are all already on `main` at `725c4465ccb26c1048717d309377945e4ee66c67`.
- **(d) Routes on `main` (at `725c4465ccb26c1048717d309377945e4ee66c67`):**
  - `main-protection` ruleset (`gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/rules/branches/main`, read `2026-12-31`): requires `.NET verification`, `Lifecycle verification`, `Codex review gate`, merge queue (`max_entries_to_merge: 1`), and `repo-owners` approval for `/.*/`, `/scripts/`, `/docs/` (PR 2 merges via Hari's approval).
  - `.github/workflows/dotnet-verification.yml` (lines 1-562): hosts G7 step in `dotnet-verification` job (before `Download verification reports`) and `Test the workflow gate` step (after `Test the plan scope gate`).
  - `scripts/docs-skip-gate.py` (lines 138-140): `.github/workflows/` and `scripts/` are non-doc paths -> `docs_only=false`, so full verification runs.
  - `scripts/tests/test_docs_skip_gate.py` (lines 251-312): `test_t14_workflow_contract_wiring` checks top-of-file triggers/permissions, `codex-review-gate` job, and `Test the gate routing` -> `Test the docs skip gate` adjacency; all preserved by C5.
  - `scripts/tests/test_azure_trigger_gate.py` (lines 492-505): `test_t29_wiring` checks `Check Azure workflow triggers` -> `Test the Azure trigger gate` -> `Test the verifier test gate` adjacency; preserved by C5.
  - `infra/scripts/phase/tests/test_workflow.py` (lines 985-1010, 1135-1145, run by `Lifecycle verification` via `infra/scripts/lifecycle/check-offline.sh`): `B10AbruptWorkflowTests.test_all_preexisting_workflows_unchanged` hashes `.github/workflows/dotnet-verification.yml`; updated in PR 2 (T14) to the new SHA-256.
  - `scripts/tests/test_gate_route.py` (lines 360-627): `RulePointerTests` and `WorkflowContractTests` updated in PR 2 (C4, R11, T13) to cover `G7`, `workflow-gate.py`, and `PYYAML_GATE_TEST_FILES`.
  - `scripts/check-dotnet-matrix.py` and `scripts/merge-group-reuse.py`: no new job is added to `dotnet-verification.yml`; the 4 upstream job names (`dotnet-tests`, `worker-images`, `build-file-gate`, `mutation-qualification`) are unchanged.
  - `scripts/plan-scope-gate.py` (lines 204-244): PR 2 touches only H2 Hari-only paths (`/.*/`, `/scripts/`, `/docs/agents/`) and unprotected `infra/scripts/phase/tests/test_workflow.py`, zero A1-A4 paths, so G6 passes with `no admitted gated paths changed`.
  - `scripts/startup-bytes.py` and `docs/engineering/startup-budgets.md`: none of the 8 files in PR 2 appears in any startup cell, so startup read budgets pass unchanged.
  - `npm run check:docs`: `docs/agents/factory-merge-autonomy.md` uses ASCII punctuation and valid links.
- **(e) Input sources for every check (`E1`-`E11`):**
  - `E1`-`E6`, `E9`, `E10`, `E11`: every expected value, reserved workflow name, allowlisted action SHA, hosted runner label, required trigger, `refs/heads/main` guard lines, and `lifecycle.sh` teardown command is fixed in `scripts/workflow-gate.py` and `scripts/workflow-action-allowlist.txt` (both class H2 Hari-only), independent of the workflow YAML under test.
  - `E7`/`E8`: the expected `--workflow <basename>` argument comes from the git diff path (outside the YAML), not from inside the YAML. The budget step id `<bid>` is read from `authorize.steps[1].id`, which cannot accept wrongly formed data because `E8` independently requires `authorize.steps` to have length 2, `steps[0]` to be allowlisted `actions/checkout`, `steps[1]` to be the exact single-line `python3 -I scripts/dispatch-budget-gate.py --workflow <basename> ... --github-output "$GITHUB_OUTPUT"` command with no `if` and no `continue-on-error: true`, and `authorize.outputs.authorized_attempt` to equal `${{ steps.<bid>.outputs.authorized_attempt }}` (tested in `T7`).
- **(f) Moved startup rules:** `none` (PR 2 deletes no rule text from any file listed in `docs/engineering/startup-budgets.md`).

## Deployment assumptions

None. The PyYAML 6.0.3 wheel URL and SHA-256 (`ba1cc08a7ccde2d2ec775841541641e4548226580ab850948cbfda66a1befcdc`) are already verified on `main` in `.github/workflows/dotnet-verification.yml` lines 306-310 and used in every `.NET verification` run.

## Acceptance commands

1. Mac partial run (in ARM64 Linux container with pinned Python 3.12.3 + PyYAML):
   - `./scripts/mac-checks.sh --python scripts/tests/test_workflow_gate.py --python scripts/tests/test_gate_route.py --python scripts/tests/test_azure_trigger_gate.py --python scripts/tests/test_docs_skip_gate.py --python scripts/tests/test_plan_scope_gate.py --python infra/scripts/phase/tests/test_workflow.py`
   - Evidence: exit `0`, every selected unittest suite reports `passed` with 0 skipped tests.
2. Docs and startup budget checks:
   - `python3 -I scripts/startup-bytes.py check --rev HEAD && ([ -d node_modules ] || npm ci) && npm run check:docs`
   - Evidence: both exit `0` with 0 errors.
3. Hosted CI merge gate (on PR and `merge_group`):
   - `.NET verification` (running `Check non-gate workflows` via `G7` and `Test the workflow gate`), `Lifecycle verification`, and `Codex review gate` all pass, with Hari's head-commit approval (since PR 2 modifies class H2 Hari-only paths).

## Deferred work

1. **PR 3 (`workflow-admission`): Non-gate manual-dispatch workflow admission and ruleset update (Acceptance criteria 2 and 5)**
   - **Evidence:** `docs/agents/factory-merge-autonomy.md` ("Merge autonomy", final paragraph) mandates that a path-admission PR may be opened only after every gate it needs meets all three bars on `main` and must cite the `main` commit SHA of the gate. Issue #1132 (merge-enqueue workflow filename) is also still open on `main` at `725c4465ccb26c1048717d309377945e4ee66c67` (`gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/issues/1132`, read `2026-12-31`).
   - **Verdict path and why deferral is permitted:** Required to complete issue #1135 AC2 and AC5 (not on any scenario verdict path). Deferral is mandated by `docs/agents/factory-merge-autonomy.md` and confirmed by approval `8235877267`.
   - **Responsible session / successor action:** A fresh `plan-pr` session on issue #1135 plans PR 3 (`workflow-admission`) after PR 2 and #1132 merge to `main`, updating `AGENTS.md`, `docs/agents/factory-merge-autonomy.md`, `docs/agents/factory-implementation.md`, `docs/agents/factory.md`, `docs/agents/merge-procedure.md`, `docs/adr/ADR-018.md`, `docs/operations/factory-overview/receipt.md`, `docs/engineering/startup-budgets.md`, and `.github/CODEOWNERS`; Hari merges PR 3 and updates live `main-protection` patterns across human-only teams.
   - **Execution stage and prerequisites:** Planned and opened only after PR 2 (`workflow-gate`) and issue #1132 merge to `main`.
   - **Workload bound and exhaustion action:** Standard single-PR planning and implementation caps under `docs/agents/session-rules.md` rule 11 and `docs/agents/pull-requests.md` rule 8 (exhaustion: push `-wip` and hand off to Hari).
   - **Completion evidence:** Merged PR 3 on `main` plus a live `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/rules/branches/main` read confirming human-only reviewer teams protect all CI/mutation/offline-image/merge-enqueue/scheduled workflows while admitting non-gate manual-dispatch workflows gated by `G1`, `G6`, and `G7`.
   - **Gate blocked:** Blocks closing issue #1135.

## Sources

- Issue #1135 body and comments `8235067382`, `8235877267`, `8250197840`.
- Live branch protection ruleset: `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/rules/branches/main` (read `2026-12-31`).
- Live issue #1132 status: `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/issues/1132` (read `2026-12-31`, state `open`).
- Repository files at `725c4465ccb26c1048717d309377945e4ee66c67` listed in the reading list below.

## Reading list

```reading-list
base 725c4465ccb26c1048717d309377945e4ee66c67
change scripts/workflow-gate.py
change scripts/workflow-action-allowlist.txt
change scripts/tests/test_workflow_gate.py
change scripts/gate-route.py
change scripts/tests/test_gate_route.py
change .github/workflows/dotnet-verification.yml
change docs/agents/factory-merge-autonomy.md
change infra/scripts/phase/tests/test_workflow.py
section infra/scripts/phase/tests/test_workflow.py lines 985-1010
section infra/scripts/phase/tests/test_workflow.py lines 1135-1150
section infra/scripts/lifecycle/check-offline.sh lines 225-260
section scripts/gate-route.py lines 1-115
section scripts/gate-route.py lines 215-245
section scripts/tests/test_gate_route.py lines 35-55
section scripts/tests/test_gate_route.py lines 320-425
section scripts/tests/test_gate_route.py lines 470-627
section .github/workflows/dotnet-verification.yml lines 245-355
section docs/agents/factory-merge-autonomy.md heading Merge autonomy
section scripts/azure-trigger-gate.py lines 15-85
section scripts/azure-trigger-gate.py lines 105-260
section scripts/tests/test_azure_trigger_gate.py lines 450-509
section scripts/dispatch-budget-gate.py lines 1-95
section scripts/dispatch-budget-gate.py lines 920-970
section scripts/plan-scope-gate.py lines 1-100
section scripts/plan-scope-gate.py lines 200-250
section scripts/plan-scope-gate.py lines 1050-1120
section scripts/docs-skip-gate.py lines 130-150
section scripts/tests/test_docs_skip_gate.py lines 250-325
section scripts/check-dotnet-matrix.py lines 1-30
section scripts/merge-group-reuse.py lines 1-35
section scripts/startup-bytes.py lines 1-30
section docs/engineering/startup-budgets.md lines 1-30
section scripts/mac-checks.sh lines 340-365
section .github/CODEOWNERS lines 1-22
section .github/workflows/scenario-smoke.yml lines 1-100
section .github/workflows/scenario-smoke.yml lines 290-404
section .github/workflows/cluster-smoke.yml lines 1-65
section .github/workflows/cluster-smoke.yml lines 225-258
section .github/workflows/c05-throttle-extract.yml lines 1-65
section .github/workflows/scenario-rehearsal.yml lines 1-61
section .github/workflows/k03-heap-trial.yml lines 1-61
section .github/workflows/scenario.yml lines 1-85
section .github/workflows/scenario.yml lines 785-845
section .github/workflows/sweeper.yml lines 1-30
section .github/workflows/archive-smoke.yml lines 1-60
section .github/workflows/b10-abrupt-trial.yml lines 1-60
section .github/workflows/b10-offline-image.yml lines 1-30
section .github/workflows/c06-static-smoke.yml lines 1-60
section .github/workflows/c14-fencing-smoke.yml lines 1-60
section .github/workflows/c18-attribution-extract.yml lines 1-60
section .github/workflows/c18-stop-smoke.yml lines 1-60
section .github/workflows/cleanup-wip-branches.yml lines 1-28
section .github/workflows/docs-advisory.yml lines 1-23
section .github/workflows/h02-client-lag.yml lines 1-60
section .github/workflows/h02-lag-log.yml lines 1-60
section .github/workflows/judge-recount.yml lines 1-60
section .github/workflows/k02-cpu-smoke.yml lines 1-60
section .github/workflows/k03-heap-cluster-trial.yml lines 1-60
section .github/workflows/k03-memory-smoke.yml lines 1-60
section .github/workflows/k03-producer-smoke.yml lines 1-60
section .github/workflows/published-inputs-smoke.yml lines 1-60
section .github/workflows/verifier-c5-mutation-scoped.yml lines 1-30
section .github/workflows/verifier-c5-mutation.yml lines 1-30
section .github/workflows/verifier-c5-sizing.yml lines 1-30
section .github/workflows/wait-timer-test.yml lines 1-25
section README.md lines 1-5
section infra/scripts/lifecycle/lifecycle.sh lines 1-20
section scripts/tests/test_plan_scope_gate.py lines 1-25
section AGENTS.md heading Hard safety rules
section CLAUDE.md lines 1-15
section docs/agents/factory.md heading Item lifecycle
section docs/agents/factory-implementation.md heading Ruleset
section docs/agents/merge-procedure.md heading Merge rule
section docs/agents/session-rules.md heading Rules
section docs/agents/pull-requests.md heading Rules
section docs/adr/ADR-018.md lines 1-28
section docs/operations/factory-overview/receipt.md lines 80-100
```

## Open questions for Hari

None.

## Stop rule

The implementer stops and hands off under `AGENTS.md` GOVERNANCE "Handoffs" when it needs to change any external contract (C1-C6), any enforced check (E1-E11), any numbered requirement (R1-R11), or the allowed file scope of PR 2.
