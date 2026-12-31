# Issue #1135 PR 2 (`workflow-gate`) contract-grade plan

- **Issue:** #1135
- **PR name:** `workflow-gate` (PR 2 of 3 in the approved split)
- **Revision:** `r6`
- **Base commit (`main`):** `f99bb8f1fbe351720942df7e3221b6f68dcecf18`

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

1. Issue #1135 body (`Outcome` and `Acceptance criteria`, updated `2026-12-31T18:42:13Z`).
2. `ready-for-agent` label event `41296506569` applied by `haripraghash` (`2026-12-30T21:22:21Z`).
3. Tool assignment comment `8235067382` by `haripraghash` (`2026-12-30T21:22:30Z`): `Tool: Antigravity`.
4. Approval comment `8235877267` (`2026-12-30T21:56:24Z`) confirming the three-PR split for issue #1135: PR 1 (`scenario-registry`, merged as PR #1140 at `5f89771ba796b87fe2b57654b505160f4f41e281`), PR 2 (`workflow-gate`), and PR 3 (`workflow-admission`, deferred until PR 2, #1132, and #1133 merge to `main` under `docs/agents/factory-merge-autonomy.md`).
5. PR 1-scoped implementation decisions (`8236487608`, `8245684988`, `8245889615`, `8246526721`, `8246936368`, `8246944583`, `8248052668`) do not alter PR 2 scope.
6. PR 2 planning decisions `8251229448` (`2026-12-31T10:20:44Z`, authorizing `r3` and check #3) and `8253556508` (`2026-12-31T12:08:49Z`, authorizing `r4` and check #4).
7. Approval comment `8254940414` (`2026-12-31T13:12:40Z`), approving `r4` (`552c28956a7aa1da3d105981ccd4c4b1ff06aa49`) and adopting both security-hardening findings from check #4 (`8253742793`): workflow basename / plain-literal regex tightening (`E4`/`E8`) and `env:` identifier / `BASHOPTS` / workflow-level `env:` hardening (`E8`/`E9`/`E10`).
8. PR 2 implementation decisions `8259136046` (`2026-12-31T16:08:54Z`, authorizing tightening `is_valid_always_step` and stop-job `if:` validation on PR #1170 to resolve Codex Code Review P1 `5109738316`) and `8259368867` (`2026-12-31T16:18:38Z`, authorizing additional focused cold-review rounds on PR #1170).
9. PR 2 planning decision `8263023294` (`2026-12-31T19:04:49Z`), authorizing revising `items/1135/plan-workflow-gate.md` to `r6` to incorporate all 3 findings from plan check #5 (`8262965707`) and running one fresh independent plan check on `r6`.
10. Context only (not authority): continuation handoff `8262546955` (`2026-12-31T18:42:13Z`) noting PR #1170 was paused after PR #1172 (`#1154`, merged at `fb064be3e39d1278743759afb0ec69f070c1e565`) introduced `qualify -> authorize` in 7 standard workflows, plus PR #1170 Codex Security Review P2 `5111715045` (terminal `stop-cluster` in `parchwell-sweeper` stop jobs) and PR #1171 (`#1132`, merged at `e4f4a8109`) adding `.github/workflows/factory-queue.yml` and `scripts/factory-queue.py`.

### PR 2 goal

Deliver Gate `G7` (`scripts/workflow-gate.py`) with its SHA-pinned action allowlist (`scripts/workflow-action-allowlist.txt`), wire `G7` through `scripts/gate-route.py` into the required `.NET verification` check in `.github/workflows/dotnet-verification.yml`, update `scripts/factory-queue.py` (and its tests) so merge-queue reconciliation recognizes and enforces `G7` reports alongside `G2`-`G6`, document `G7` in `docs/agents/factory-merge-autonomy.md`, and add comprehensive offline tests demonstrating every rejection and routing case required by Acceptance criteria 3 and 4 while preserving Acceptance criterion 5 (all gate code, allowlist, queue script, and workflow files stay on class H2 Hari-only paths).

## Scope

### Allowed files (10 files)

- Create `scripts/workflow-gate.py`
- Create `scripts/workflow-action-allowlist.txt`
- Create `scripts/tests/test_workflow_gate.py`
- Modify `scripts/gate-route.py`
- Modify `scripts/tests/test_gate_route.py`
- Modify `scripts/factory-queue.py`
- Modify `scripts/tests/test_factory_queue.py`
- Modify `.github/workflows/dotnet-verification.yml`
- Modify `docs/agents/factory-merge-autonomy.md`
- Modify `infra/scripts/phase/tests/test_workflow.py`

### Paths that must not change

- `.github/CODEOWNERS`, `AGENTS.md`, `CLAUDE.md`, `docs/agents/factory.md`, `docs/agents/factory-implementation.md`, `docs/agents/merge-procedure.md`, `docs/engineering/startup-budgets.md`, `docs/adr/ADR-018.md`, `docs/operations/factory-overview/receipt.md` (reserved for PR 3 `workflow-admission` after `G7` meets the bar on `main`).
- Every workflow under `.github/workflows/` other than `.github/workflows/dotnet-verification.yml`.
- `scripts/azure-trigger-gate.py`, `scripts/tests/test_azure_trigger_gate.py`, `scripts/dispatch-budget-gate.py`, `scripts/plan-scope-gate.py`, `scripts/docs-skip-gate.py`, `scripts/tests/test_docs_skip_gate.py`, `scripts/check-dotnet-matrix.py`, `scripts/merge-group-reuse.py`, `scripts/startup-bytes.py`.
- `infra/` (except `infra/scripts/phase/tests/test_workflow.py`), `charts/`, `src/`, `tests/`, `scenarios/`, `results/`.

### Size estimate

Estimate (as of 2026-12-31, based on PR #1170 at `cc1d43154f01793b65a0e7fc3fcf104fa8d223a8` plus the `#1154` staged `authorize` and `factory-queue.py` updates): 10 files, approximately 2,378-3,178 lines added/modified across `scripts/workflow-gate.py` (~1,150-1,550 lines), `scripts/workflow-action-allowlist.txt` (~15 lines), `scripts/tests/test_workflow_gate.py` (~1,100-1,500 lines), `scripts/gate-route.py` + `scripts/tests/test_gate_route.py` (~65 lines), `scripts/factory-queue.py` + `scripts/tests/test_factory_queue.py` (~10 lines), `.github/workflows/dotnet-verification.yml` (~25 lines), `docs/agents/factory-merge-autonomy.md` (~10 lines), and `infra/scripts/phase/tests/test_workflow.py` (~3 lines).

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
- Initial entries (exact 6 external actions used across the 20 non-gate workflows on `main` at `f99bb8f1fbe351720942df7e3221b6f68dcecf18`):
  - `actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1`
  - `actions/download-artifact@d3f86a106a0bac45b974a628896c90dbdf5c8093`
  - `actions/setup-dotnet@a98b56852c35b8e3190ac28c8c2271da59106c68`
  - `actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02`
  - `azure/login@7184910d9eb2b1c5e48f7073824a90609bb9b6d6`
  - `hashicorp/setup-terraform@dfe3c3f87815947d99a8997f908cb6525fc44e9e`

### C3: Human-reserved workflow set (`RESERVED_WORKFLOWS`)

`RESERVED_WORKFLOWS` in `scripts/workflow-gate.py` is the frozenset of 10 lowercase basenames (compared against changed workflow basenames case-insensitively):
- `b10-offline-image.yml`
- `cleanup-wip-branches.yml`
- `docs-advisory.yml`
- `dotnet-verification.yml`
- `factory-queue.yml`
- `sweeper.yml`
- `verifier-c5-mutation-scoped.yml`
- `verifier-c5-mutation.yml`
- `verifier-c5-sizing.yml`
- `wait-timer-test.yml`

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
  - Preserves `Test the Azure trigger gate` -> `Test the verifier test gate` adjacency (`scripts/tests/test_azure_trigger_gate.py` `test_t29_wiring`), `Test the gate routing` -> `Test the docs skip gate` adjacency (`scripts/tests/test_docs_skip_gate.py` `test_t14_workflow_contract_wiring`), and `Test factory queue` -> `Check gate jobs on a reused run` adjacency (`scripts/tests/test_factory_queue.py` `test_trusted_workflow`).

### C6: `scripts/factory-queue.py` and `scripts/tests/test_factory_queue.py` update

- In `scripts/factory-queue.py`:
  - Line 559: `REPORTS = {AGGREGATE: {"G2", "G3", "G5", "G6", "G7"}, "Mutation runtime qualification": {"G3"}, BUILD: {"G4"}}`
  - Line 620: `match = re.fullmatch(r"gate-route: (G[2-7]) REPORT (.+)", line)`
- In `scripts/tests/test_factory_queue.py`:
  - Line 195 (`ChecksAPI.__init__`): `self.gates = {1: ["G3", "G2", "G5", "G6", "G7"], 4: ["G3"], 5: ["G4"]}`
  - Line 294 (`test_only_current_approval_clears_routing_outside_admitted_paths`): `for gate in ("G5", "G6", "G7"):`

### C7: `docs/agents/factory-merge-autonomy.md` update

- Add a `G7 Non-gate workflows` row to the gate table under `## Merge autonomy` documenting what G7 rejects (including the 10 reserved workflows with `factory-queue.yml`, SHA-pinned allowlisted actions, both legacy and staged `qualify -> authorize` dispatch-budget shapes, step-0 `refs/heads/main`, and strict terminal teardown) and how conditions 1, 2, and 3 are satisfied (noting `scripts/workflow-gate.py`, `scripts/workflow-action-allowlist.txt`, `scripts/gate-route.py`, `scripts/factory-queue.py`, and `.github/workflows/dotnet-verification.yml` are class H2 Hari-only, and PR 3 `workflow-admission` records the `main` commit SHA when admitting non-gate workflows).
- Update the `Gate routing` sentence from `Each of G2, G3, G4, G5 and G6 runs through scripts/gate-route.py` to `Each of G2, G3, G4, G5, G6 and G7 runs through scripts/gate-route.py`.

## Enforced checks

`FAILURE_NAMES` in `scripts/workflow-gate.py`:
`("invalid-diff-path", "binding-parents", "reserved-workflow", "unreadable-workflow", "forbidden-trigger", "unpinned-action", "disallowed-action", "missing-dispatch-budget", "missing-main-ref-guard", "missing-teardown-guard")`

1. **E1 (`invalid-diff-path`):** Every changed path in `git diff --raw --no-renames --no-ext-diff -z` must decode as valid UTF-8 and satisfy path hygiene (non-empty, no NUL, no `\`, no `//`, no leading or trailing `/`, no `.` or `..` segments). Any invalid path fails closed with `invalid-diff-path`.
2. **E2 (`binding-parents`):** On `merge_group`, `GITHUB_SHA` must have exactly 2 local parents (`git rev-list --parents -n 1`). Otherwise fail with `binding-parents`.
3. **E3 (`reserved-workflow`):** Any changed path under `.github/workflows/` whose basename (lowercased) is in `RESERVED_WORKFLOWS` (whether added, modified, type-changed, or deleted) fails with `reserved-workflow`.
4. **E4 (`unreadable-workflow`):** Any non-deleted changed path under `.github/workflows/` that (a) has a non-regular git mode (outside `{"000000", "100644", "100755"}`) or is not a regular non-symlink file on disk, (b) is not directly under `.github/workflows/` (must have 3 `/`-separated segments) or has a basename not matching `^[A-Za-z0-9][A-Za-z0-9._-]*\.ya?ml$` (case-insensitive on extension), (c) cannot be read as UTF-8, (d) fails strict `yaml.BaseLoader` parsing (rejecting duplicate mapping keys, `<<` merge keys, non-string mapping keys, invalid YAML, or recursion errors), or (e) fails schema typing (`document` mapping, `on` str/list-of-str/dict, `jobs` non-empty mapping of job mappings, `steps` list of step mappings, `environment` str or dict with str `name`, `permissions` str or dict, `uses` str, `runs-on` str/non-empty list-of-str/non-empty dict, `needs` str or list-of-str, `if` str, `env` dict, `outputs` dict, `continue-on-error` str or bool, `defaults` dict, `defaults.run` dict, `defaults.run.shell` str, `defaults.run.working-directory` str, step `id` str, step `with` dict, step `shell` str, step `run` str, step `working-directory` str) fails with `unreadable-workflow`.
5. **E5 (`forbidden-trigger`):** Normalized lowercase `on` event list must be strictly `["workflow_dispatch"]`. Any other trigger (`push`, `schedule`, `pull_request`, `pull_request_target`, `merge_group`, `workflow_call`, `workflow_run`, `repository_dispatch`, empty list, or multiple triggers) fails with `forbidden-trigger`.
6. **E6 (`unpinned-action`):** Every `step.uses` and job-level `uses` must match `^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_./-]+)?@[0-9a-f]{40}$`. Tags (`@v4`), branches (`@main`), short SHAs, `docker://`, local `./` actions, and `${{ ... }}` expressions fail with `unpinned-action`.
7. **E7 (`disallowed-action`):** Any job-level `uses` (reusable workflow call, even if SHA-pinned) fails with `disallowed-action`. Any SHA-pinned `step.uses` not present in `scripts/workflow-action-allowlist.txt` fails with `disallowed-action`.
8. **E8 (`missing-dispatch-budget`):** A job is **Azure-reaching** if any of the following holds: (a) it defines `environment` (any non-empty string or mapping with non-empty `name`), (b) the workflow or job grants `id-token: write` or `permissions: write-all`, (c) any step `uses` matches `^azure/login(@|/|$)` (case-insensitive), (d) `runs-on` triggers any `scripts/azure-trigger-gate.py` runner marker (contains `${{`, is a mapping, is missing on a non-reusable job, or contains a label outside `HOSTED_LABELS`), or (e) any job/step `run`, `env`, or `with` string matches `secrets\s*(\.\s*|\[\s*['"])(azure|arm)_` (case-insensitive). If the workflow has at least one Azure-reaching job:
   - Workflow-level `env:` is forbidden (`"env" in document`). Workflow-level `defaults.run.shell` must be omitted or `"bash"`, and workflow-level `defaults.run.working-directory` must be absent.
   - The workflow must define a job named `authorize` that is NOT Azure-reaching, has no `container`, has `continue-on-error` absent or case-insensitive `"false"`, has `defaults.run.shell` omitted or `"bash"`, has no `defaults.run.working-directory`, and has no job-level `env`.
   - `authorize` must match **exactly one** of two approved shapes:
     - **Shape A (legacy 2-step `authorize`):**
       - `authorize` has no `needs` and no `if`.
       - `authorize.steps` has length `2`:
         - `steps[0]`: `uses` matches `actions/checkout@<allowlisted SHA>`, `with` mapping has `with.ref == "${{ github.sha }}"`, keys subset of `{"ref", "persist-credentials"}` (with `persist-credentials`, if present, stripped lowercase `"false"` or bool `False`), no `env`, no `run`, no `if`, and `continue-on-error` absent or case-insensitive `"false"`.
         - `steps[1]`: non-empty string `id` (`<bid>`) distinct from `steps[0].id`, no `uses`, no `if`, `continue-on-error` absent or case-insensitive `"false"`, `shell` omitted or `"bash"`, no `working-directory`, `env` keys (if present) all matching `^[A-Za-z_][A-Za-z0-9_]*$` and a subset of `{"GITHUB_TOKEN", "ISSUE_NUMBER", "SMOKE_TARGET", "TARGET", "SCENARIO", "RUN_KIND"}` (with `GITHUB_TOKEN`, if present, equal to `${{ github.token }}`), and single-line `run` matching the strict `dispatch-budget-gate.py` command parser below with `--stage` forbidden.
       - `authorize.outputs.authorized_attempt` (stripped) equals `${{ steps.<bid>.outputs.authorized_attempt }}`.
     - **Shape B (staged `#1154` 5-step `qualify -> authorize`):**
       - Workflow defines a job named `qualify` that is NOT Azure-reaching and has no `needs`.
       - `authorize` has normalized `needs` equal to `["qualify"]`.
       - `authorize.if` splits into top-level `&&` conjuncts (after stripping optional exact outer `${{ ... }}`, rejecting partial interpolation and top-level `||`) whose whitespace-normalized set is a subset of `{"success()", "needs.qualify.result == 'success'", "needs.qualify.outputs.checked_attempt == github.run_attempt"}` and contains both `needs.qualify.result == 'success'` and `needs.qualify.outputs.checked_attempt == github.run_attempt`.
       - `authorize.steps` has length `5`:
         - `steps[0]`: identical checkout check to Shape A `steps[0]`.
         - `steps[1]` (dispatch source check): no `uses`, no `if`, no `env`, `continue-on-error` absent or case-insensitive `"false"`, `shell` omitted or `"bash"`, no `working-directory`, and `run` (rejecting non-LF line separators `\r`, `\x0b`, `\x0c`, `\x1c`..`\x1e`, `\x85`, `\u2028`, `\u2029`) whose non-empty stripped lines equal `["set -euo pipefail", 'test "$GITHUB_REF" = refs/heads/main', 'test "$(git rev-parse HEAD)" = "$GITHUB_SHA"']`.
         - `steps[2]` (rehearsal evidence pre-download check): no `uses`, `if` splitting into exact single normalized conjunct `needs.qualify.outputs.required == 'true'`, `continue-on-error` absent or case-insensitive `"false"`, `shell` omitted or `"bash"`, no `working-directory`, `env` exact mapping `{"ARTIFACT_ID": "${{ needs.qualify.outputs.artifact_id }}", "BINDING_SHA256": "${{ needs.qualify.outputs.binding_sha256 }}", "ROUTE_SHA256": "${{ needs.qualify.outputs.route_sha256 }}", "GRANT_SHA256": "${{ needs.qualify.outputs.grant_sha256 }}", "REHEARSAL_SCENARIO": "${{ needs.qualify.outputs.rehearsal_scenario }}"}`, and `run` (no non-LF line separators) whose non-empty stripped lines equal `["set -euo pipefail", '[[ "$ARTIFACT_ID" =~ ^[1-9][0-9]*$ ]]', '[[ "$BINDING_SHA256" =~ ^[0-9a-f]{64}$ ]]', '[[ "$ROUTE_SHA256" =~ ^[0-9a-f]{64}$ ]]', '[[ "$GRANT_SHA256" =~ ^[0-9a-f]{64}$ ]]', 'test -n "$REHEARSAL_SCENARIO"', 'mkdir "$RUNNER_TEMP/qualification"']`.
         - `steps[3]` (rehearsal evidence download): `if` splitting into exact single normalized conjunct `needs.qualify.outputs.required == 'true'`, `uses` matching `actions/download-artifact@<allowlisted SHA>`, `with` exact keys `{"artifact-ids", "merge-multiple", "path"}` where `artifact-ids == "${{ needs.qualify.outputs.artifact_id }}"`, `merge-multiple` stripped lowercase `"true"` (or bool `True`), and `path == "${{ runner.temp }}/qualification"`, no `env`, no `run`, `continue-on-error` absent or case-insensitive `"false"`.
         - `steps[4]` (budget gate): non-empty string `id` (`<bid>`) distinct from every earlier step's `id` in `authorize.steps`, no `uses`, no `if`, `continue-on-error` absent or case-insensitive `"false"`, `shell` omitted or `"bash"`, no `working-directory`, `env` mapping whose keys all match `^[A-Za-z_][A-Za-z0-9_]*$` and are a subset of `{"QUALIFICATION", "PROOF_DIR", "DISPATCH_INPUTS", "GITHUB_TOKEN", "ISSUE_NUMBER", "SMOKE_TARGET", "TARGET", "SCENARIO", "RUN_KIND"}` and MUST contain exact values `QUALIFICATION == "${{ toJSON(needs.qualify) }}"`, `PROOF_DIR == "${{ runner.temp }}/qualification"`, `DISPATCH_INPUTS == "${{ toJSON(inputs) }}"`, `GITHUB_TOKEN == "${{ github.token }}"`, and single-line `run` matching the strict `dispatch-budget-gate.py` command parser below with `--stage authorize` required once (rejecting `--stage preflight` or any other `--stage` value).
       - `authorize.outputs.authorized_attempt` (stripped) equals `${{ steps.<bid>.outputs.authorized_attempt }}`.
   - **Strict `dispatch-budget-gate.py` command parser (shared by Shape A `steps[1]` and Shape B `steps[4]`):** single-line stripped `run` containing no `${{`, no newlines (`\n`/`\r`), and no shell metacharacters (`;`, `&`, `|`, `<`, `>`, `` ` ``, `$(`, `#`), split on ASCII whitespace into raw tokens (without quote-erasure) whose first 3 tokens are `["python3", "-I", "scripts/dispatch-budget-gate.py"]` and whose remaining tokens consist exclusively of strict `--flag value` pairs (no `--flag=value`, no `--offline`, no unknown flags, no positional arguments, no duplicate flags) where:
     - `--workflow` appears once with exact raw value `<this-workflow-basename>`,
     - `--github-output` appears once with exact raw value `"$GITHUB_OUTPUT"`,
     - `--step-summary` (optional, at most once) has exact raw value `"$GITHUB_STEP_SUMMARY"`,
     - `--stage` is forbidden in Shape A and required once with exact raw value `authorize` in Shape B,
     - each optional flag in `{"--issue-number", "--target", "--scenario", "--run-kind"}` (at most once each) has a raw value matching either an exact double-quoted simple variable `^"\$[A-Z_][A-Z0-9_]*"$` or a plain literal `^[A-Za-z0-9][A-Za-z0-9._-]*$`.
   - Every Azure-reaching job must include `"authorize"` in `needs` and must have a job-level `if` whose top-level `&&` conjuncts (after stripping optional exact outer `${{ ... }}`, rejecting partial interpolation and top-level `||`) contain `needs.authorize.outputs.authorized_attempt == github.run_attempt` and, whenever any top-level conjunct contains `always()`, also contain `needs.authorize.result == 'success'`.
9. **E9 (`missing-main-ref-guard`):** When the workflow has at least one Azure-reaching job:
   - Workflow-level `env:` is forbidden (`"env" in document`); workflow-level `defaults.run.shell` must be omitted or `"bash"`, and workflow-level `defaults.run.working-directory` must be absent.
   - For every Azure-reaching job: no `container`; job-level `defaults.run.shell` omitted or `"bash"`, `defaults.run.working-directory` absent; every key in job-level and step-level `env:` must match `^[A-Za-z_][A-Za-z0-9_]*$` and must not be in `{"GITHUB_REF", "PATH", "BASH_ENV", "ENV", "IFS", "SHELLOPTS", "BASHOPTS", "GITHUB_OUTPUT"}` or start with `LD_` or `BASH_FUNC_` (case-insensitive).
   - Step index `0` (`steps[0]`, with zero steps before it) must have no `if`, `continue-on-error` absent or case-insensitive `"false"`, `shell` omitted or `"bash"`, no `working-directory`, and `run` (rejecting non-LF line separators) whose first two non-empty stripped lines are `set -euo pipefail` and `test "$GITHUB_REF" = refs/heads/main`.
10. **E10 (`missing-teardown-guard`):** When the workflow has at least one Azure-reaching job:
    - Workflow-level `env:` is forbidden (`"env" in document`), workflow-level and job-level `defaults.run.shell` must be omitted or `"bash"`, workflow-level and job-level `defaults.run.working-directory` must be absent, each Azure-reaching job must have no `container`, and every key in job-level and step-level `env:` must match `^[A-Za-z_][A-Za-z0-9_]*$` and must not be in `{"PATH", "BASH_ENV", "ENV", "IFS", "SHELLOPTS", "BASHOPTS", "GITHUB_OUTPUT"}` or start with `LD_` or `BASH_FUNC_` (case-insensitive).
    - **`phase.sh` subcommand classification and `resolve-smoke` provenance:**
      - A job `<resolve_job>` is a **verified 3-step `resolve-smoke` job** when it has no `container`, `defaults.run.shell` omitted or `"bash"`, no `defaults.run.working-directory`, no forbidden job/step `env:` key (same identifier and hijack rules as `E9`), and `steps` of length `3` (each with no `if` and `continue-on-error` absent/false): `steps[0]` has no `uses`, `shell` omitted or `"bash"`, no `working-directory`, and `run` (no non-LF line separators) whose non-empty stripped lines equal `["set -euo pipefail", 'test "$GITHUB_REF" = refs/heads/main', 'test "$PARCHWELL_CONFIRM_SMOKE" = true', 'test -n "$PARCHWELL_SMOKE_TARGET"', 'test "$PARCHWELL_SMOKE_TARGET" = "$REQUESTED_TARGET"']`; `steps[1]` has no `run`, `uses` matching allowlisted `actions/checkout@<40-hex>`, `with.ref == "${{ github.sha }}"`, and no `with.path` or `with.repository`; and `steps[2]` has unique non-empty `id` (`<rid>`), `shell` omitted or `"bash"`, no `working-directory`, and stripped `run` equal to `python3 -I infra/scripts/phase/phase.py resolve-smoke --github-output "$GITHUB_OUTPUT"`.
      - Every `phase.sh` invocation in a step `run` falls into one of four disjoint classes:
        - **Setup:** literal subcommand matching `prepare*`, `allow-final`, or `use-images`; OR exact single-line stripped `run` `bash infra/scripts/phase/phase.sh "$PREPARE_CMD"` where `step.env.PREPARE_CMD == "${{ needs.<resolve_job>.outputs.prepare_cmd }}"`, `<resolve_job>` is in `job.needs` and is a verified 3-step `resolve-smoke` job, and `<resolve_job>.outputs.prepare_cmd` (stripped) equals `${{ steps.<rid>.outputs.prepare_cmd }}`.
        - **Post-destroy cleanup/reporting:** literal subcommand in `{"report", "disable-dns-logging", "delete-policies"}` or matching `cleanup-*`; OR exact single-line stripped `run` `bash infra/scripts/phase/phase.sh "$CLEANUP_CMD"` bound via `step.env.CLEANUP_CMD == "${{ needs.<resolve_job>.outputs.cleanup_cmd }}"` to a verified 3-step `resolve-smoke` job in `job.needs` with `<resolve_job>.outputs.cleanup_cmd == "${{ steps.<rid>.outputs.cleanup_cmd }}"`.
        - **`always()`-eligible post-workload (must still precede `destroy-ephemeral`):** literal subcommand in `{"judge", "candidate", "archive", "delete-workload"}` or matching `collect-*`; OR exact single-line stripped `run` `bash infra/scripts/phase/phase.sh "$COLLECT_CMD"` bound via `step.env.COLLECT_CMD == "${{ needs.<resolve_job>.outputs.collect_cmd }}"` to a verified 3-step `resolve-smoke` job in `job.needs` with `<resolve_job>.outputs.collect_cmd == "${{ steps.<rid>.outputs.collect_cmd }}"`.
        - **Primary workload:** every other literal `phase.sh` subcommand, exact `bash infra/scripts/phase/phase.sh "$RUN_CMD"` bound to `<resolve_job>.outputs.run_cmd`, and EVERY unbound, spoofed, or arbitrary dynamic `phase.sh` invocation (for example `"$PREPARE_CMD"` without the verified `resolve-smoke` binding).
    - **Strict teardown step `if:` allowlist (`is_valid_always_step`):** Step `if` must split into top-level `&&` conjuncts (no top-level `||`, no partial `${{ ... }}` interpolation) containing a standalone `always()` conjunct (`^always\s*\(\s*\)$`, case-insensitive). For a teardown step at index `limit_index`, define:
      - **Primary infrastructure steps:** steps before `limit_index` whose `run` mentions `apply-ephemeral`, `start-cluster`, or `apply-cluster`.
      - **Workload cutoff steps:** steps before `limit_index` containing any **primary workload** or **`always()`-eligible post-workload** `phase.sh` invocation (excluding setup and post-destroy steps).
      - **Cutoff index:** the earliest index across primary infrastructure steps and workload cutoff steps (or `limit_index` when both are empty).
      - **Status-checked step set:** the union of all primary infrastructure steps and all **primary workload** steps before `limit_index` (explicitly excluding `always()`-eligible post-workload steps `judge`, `candidate`, `archive`, `delete-workload`, `collect-*`, and verified `"$COLLECT_CMD"`).
      If any step in the status-checked step set has an `if:` containing a status-override function (`always()`, `failure()`, `cancelled()`, or `success()`, case-insensitive), then `pre_workload_ids` is empty. Otherwise, a step `<sid>` at index `< cutoff` with a unique `id` and `continue-on-error` absent/false enters `pre_workload_ids` iff either (a) it has no `if:`, or (b) its `if:` matches `^steps\.<gate_id>\.outputs\.[A-Za-z0-9_-]+\s*==\s*'[A-Za-z0-9._-]+'$` (with unique `<gate_id>` at index `< step_index`) AND the status-checked step set is non-empty and every step in the status-checked step set has that exact same `if:` string.
      Every non-`always()` top-level conjunct on the teardown step must be one of:
      - `steps.<sid>.outcome == 'success'` where `<sid>` is in `pre_workload_ids`;
      - *(Same-job `stop-cluster` only)* a parenthesized `||`-disjunction of `steps.<sid>.outputs.attempted == 'true'` covering every `start-cluster`/`apply-cluster` step in the job, where each `<sid>` is unique, precedes the `stop-cluster` step, has `shell` omitted or `"bash"` and no `working-directory`, and runs exact `set -euo pipefail\nprintf 'attempted=true\n' >> "$GITHUB_OUTPUT"\nbash infra/scripts/lifecycle/lifecycle.sh <start-cluster|apply-cluster>`.
      Step must also have `continue-on-error` absent or case-insensitive `"false"`, `shell` omitted or `"bash"`, no `working-directory`, and stripped `run` in the required teardown command set. This rejects `always() && success()`, `always() && failure()`, `always() && cancelled()`, `always() && false`, `always() && needs.<azure_job>.result == 'success'`, unbound dynamic `"$PREPARE_CMD"` setup steps, conditional setup steps whose gate is missing on a status-checked step, and workload-step `.outcome`/`.conclusion` predicates.
    - **Strict stop-job `if:` allowlist (`is_valid_stop_job_if`):** Stop-job `if` must split into top-level `&&` conjuncts (no top-level `||`, no partial interpolation) containing standalone `always()`. Every other whitespace-normalized conjunct must be one of:
      - `needs.authorize.outputs.authorized_attempt == github.run_attempt`;
      - `needs.<jid>.result == 'success'` where `<jid>` is in `stop_job.needs` and is an eligible unskippable non-Azure prerequisite: either `<jid> == "authorize"` (valid in both Shape A legacy `authorize` with no `needs`/`if` and Shape B staged `authorize` with `needs: [qualify]` and valid staged `if:`), or another non-Azure job whose `needs` is a subset of `{"authorize"}`, whose `if:` is absent or equals `needs.authorize.outputs.authorized_attempt == github.run_attempt`, that appears in `needs` of every Azure-reaching job in `stop_job.needs` (with at least one such Azure job), and none of those Azure jobs uses a status-override function (`always()`/`failure()`/`cancelled()`/`success()`) in its `if:`;
      - `needs.<jid>.outputs.<key> == '<val>'` where `<jid>` is an eligible non-Azure prerequisite other than `authorize`, `<key>` is declared in `<jid>.outputs`, and every Azure-reaching job in `stop_job.needs` carries a matching `needs.<jid>.outputs.<key> == '<val>'` gate (or, when `<jid>` is the exact 3-step `resolve` job running `python3 -I infra/scripts/phase/phase.py resolve-dispatch --github-output "$GITHUB_OUTPUT"` with bound outputs, the proven registry implication pairs: `run_batch_stop == 'true'` implied by `run_batch == 'true'`, and `run_full_c3 == 'true'` implied by `run_probe == 'true'` or `run_full_c0 == 'true'`).
      This rejects `false`, `success()`, `failure()`, `cancelled()`, and `needs.<azure_job>.result == 'success'` on stop jobs.
    - **Stop job** (`environment` name case-insensitively equals `parchwell-sweeper`): must NOT mention `apply-ephemeral`, `start-cluster`, or `apply-cluster` in ANY step `run`; job-level `if` must pass `is_valid_stop_job_if`; must have a valid `is_valid_always_step` step whose stripped `run` equals `bash infra/scripts/lifecycle/lifecycle.sh stop-cluster` or `PARCHWELL_PRIVATE_DIRECTORY="$STOP_PRIVATE_DIRECTORY" bash infra/scripts/lifecycle/lifecycle.sh stop-cluster`; and the accepted `stop-cluster` step must be terminal (every step strictly after the accepted `stop-cluster` step must be either stripped `run == "bash infra/scripts/phase/phase.sh report"` with no `uses`, `shell` omitted or `"bash"`, and no `working-directory`, OR `uses` matching allowlisted `actions/upload-artifact@...` with no `run`).
    - **All other Azure-reaching jobs** (including `parchwell-scenarios` and any job with `azure/login`, `id-token: write`, or self-hosted runner): must have a valid `is_valid_always_step` step whose stripped `run` equals `bash infra/scripts/lifecycle/lifecycle.sh destroy-ephemeral` at step index strictly greater than every step whose `run` mentions `apply-ephemeral` or contains any **primary workload** or **`always()`-eligible post-workload** `phase.sh` invocation (matching `.github/workflows/scenario.yml` lines 860-969 and `.github/workflows/scenario-smoke.yml` lines 380-431). Additionally, if any step in the job mentions `start-cluster` or `apply-cluster`: either the same job has a valid `is_valid_always_step` `stop-cluster` step (`allow_attempted_flags=True`) at index strictly greater than `max(start_indices + destroy_indices)` (so after all `start-cluster`, `apply-cluster`, and `destroy-ephemeral` steps), OR another job `K` in the same workflow includes this job in `K.needs`, passes the teardown job env/defaults/container checks, passes `is_valid_stop_job_if`, has a valid `is_valid_always_step` `stop-cluster` step, and ensures `K`'s accepted `stop-cluster` step is terminal (satisfies the `parchwell-sweeper` terminal stop rule when `K` is `parchwell-sweeper`, or has step index strictly greater than `max(K.start_indices + K.destroy_indices)` when `K` is non-sweeper).
11. **E11 (`usage` / `error`):** Invalid CLI invocation, unsupported `GITHUB_EVENT_NAME`, missing required env vars, local `HEAD` mismatch on `pull_request`, missing/invalid allowlist, unimportable PyYAML, or failed git subprocess exits `2` (routed as fail by `scripts/gate-route.py`).

## Numbered requirements

- **R1:** WHEN `scripts/workflow-gate.py check` runs on `push` or `workflow_dispatch`, THEN it prints `workflow-gate: skipped event=<event>` and exits `0`.
- **R2:** WHEN `scripts/workflow-gate.py check` runs on `pull_request` or `merge_group` and no `.github/workflows/*` path changed (or only a non-gate workflow was deleted), THEN it prints `workflow-gate: PASS ...` and exits `0`.
- **R3:** WHEN a changed `.github/workflows/*` path matches any of the 10 `RESERVED_WORKFLOWS` (including `factory-queue.yml` and deletions, case-insensitively), THEN the gate emits `reserved-workflow` and exits `1`.
- **R4:** WHEN a changed non-gate workflow file is unreadable, non-regular, symlinked, nested, has a basename outside `^[A-Za-z0-9][A-Za-z0-9._-]*\.ya?ml$`, is invalid YAML, has duplicate keys or `<<` merge keys, or has invalid field types, THEN the gate emits `unreadable-workflow` and exits `1`.
- **R5:** WHEN a changed non-gate workflow declares any trigger other than `workflow_dispatch` alone (including `push`, `schedule`, `pull_request`, `pull_request_target`, `merge_group`, `workflow_call`, or `workflow_dispatch` combined with another trigger), THEN the gate emits `forbidden-trigger` and exits `1`.
- **R6:** WHEN a changed non-gate workflow contains an unpinned `uses` (tag, branch, short SHA, `docker://`, local `./`, expression) or a disallowed/reusable `uses` (not in the 6-entry allowlist `C2`), THEN the gate emits `unpinned-action` or `disallowed-action` respectively and exits `1`.
- **R7:** WHEN a changed non-gate workflow contains an Azure-reaching job without a valid Shape A (legacy 2-step) or Shape B (staged `#1154` 5-step `qualify -> authorize`) `authorize` job meeting `E8` (including forbidden workflow-level `env:`, strict `with:` and `env:` bindings, `--stage authorize` required in Shape B and forbidden in Shape A, plain-literal values matching `^[A-Za-z0-9][A-Za-z0-9._-]*$`, and unique `<bid>`) or without `needs: [..., authorize]` and unbypassable `if:` conjuncts, THEN the gate emits `missing-dispatch-budget` and exits `1`.
- **R8:** WHEN a changed non-gate workflow contains an Azure-reaching job without an unconditional step-index-`0` `set -euo pipefail` + `test "$GITHUB_REF" = refs/heads/main` guard step (no non-LF line separators), or sets workflow-level `env:`, `container`, `working-directory`, non-`"bash"` `shell`, non-identifier `env:` keys (`BASH_FUNC_*%%`), or hijack `env:` keys (`GITHUB_REF`/`PATH`/`BASH_ENV`/`ENV`/`IFS`/`SHELLOPTS`/`BASHOPTS`/`GITHUB_OUTPUT`/`LD_*`), THEN the gate emits `missing-main-ref-guard` and exits `1`.
- **R9:** WHEN a changed non-gate workflow contains an Azure-reaching job failing `E10` (missing or bypassed `is_valid_always_step` teardown, disallowed `always() && success()` / `always() && steps.<workload>.outcome == 'success'` / `always() && needs.<azure>.result == 'success'` predicates, missing `stop-cluster` for `start-cluster` or `apply-cluster`, same-job `stop-cluster` ordered at or before `start-cluster`/`apply-cluster`/`destroy-ephemeral`, `parchwell-sweeper` stop job mentioning `apply-ephemeral`/`start-cluster`/`apply-cluster` or running a non-reporting step after `stop-cluster`, or forbidden `env:`/`container`/`working-directory`/`shell` overrides), THEN the gate emits `missing-teardown-guard` and exits `1`.
- **R10:** WHEN `scripts/gate-route.py --gate G7 -- <cmd>` runs on `merge_group` and `<cmd>` exits non-zero, THEN `gate-route.py` exits `1` (`G7 FAIL ... reason=not-approved`) unless Hari (`id=32069184`, `type=User`) approved the PR head commit (`G7 APPROVED ...`, exit `0`); on `pull_request` it reports `G7 REPORT ROUTED-TO-HARI` and exits `0`.
- **R11:** WHEN `.github/workflows/dotnet-verification.yml` runs, THEN `G7` runs in job `dotnet-verification` immediately after `G6` and before `Download verification reports` using `python3 -I` and the SHA-256-pinned PyYAML 6.0.3 wheel, and `test_workflow_gate.py` runs in the same job after `Test the plan scope gate`.
- **R12:** WHEN `scripts/factory-queue.py` evaluates `.NET verification` gate reports on a pull request, THEN `REPORTS[".NET verification"]` requires `"G7"` alongside `"G2"`, `"G3"`, `"G5"`, and `"G6"`, and `reports_clear` parses `gate-route: (G[2-7]) REPORT (.+)` so `G7 REPORT PASS` clears while `G7 REPORT ROUTED-TO-HARI` requires Hari's current head approval outside admitted paths and blocks admitted-path auto-queueing.

## Invariants and safety rules

- **Hard safety rule 8 & 9:** `.github/workflows/dotnet-verification.yml` keeps its exact existing triggers (`pull_request`, `push` on `main`, `merge_group`, `workflow_dispatch`); `scripts/azure-trigger-gate.py` remains untouched and enforced.
- **AC5 independence:** `scripts/workflow-gate.py`, `scripts/workflow-action-allowlist.txt`, `scripts/gate-route.py`, `scripts/factory-queue.py`, and `.github/workflows/dotnet-verification.yml` all live on class H2 Hari-only paths (`/.*/`, `/scripts/`). No agent PR can modify G7, its allowlist, or the queue report parser without Hari's approval.
- **Zero network / read-only:** `scripts/workflow-gate.py` makes no network calls and modifies no files.
- **Standing fixture rule (Plan rule 2):** When updating `scripts/tests/test_gate_route.py` (`FIXES["usage"]`, `RulePointerTests.SCRIPTS`, `RulePointerTests.test_every_code_has_a_pointer`, `WorkflowContractTests.REQUIRED_GATES`, `WorkflowContractTests.PYYAML_GATE_TEST_FILES`, and `mutants`), `scripts/tests/test_factory_queue.py` (`ChecksAPI.gates` and `test_only_current_approval_clears_routing_outside_admitted_paths`), and `infra/scripts/phase/tests/test_workflow.py` (`B10AbruptWorkflowTests.BASE_WORKFLOWS['.github/workflows/dotnet-verification.yml']` and the comment above it), the implementer may only: (a) update expected usage strings, gate/test lists, and the `dotnet-verification.yml` SHA-256 entry to reflect the exact `G7` contract above while keeping every existing assertion, other `BASE_WORKFLOWS` entry, and boundary intact, or (b) add new assertions/mutants for `G7`. Removing any existing test case, loosening any assertion, or weakening any existing mutant `M1`-`M13` is forbidden. Every edit to those three test files must be listed in the PR implementation notes.

## Test map

All new workflow-gate tests live in `scripts/tests/test_workflow_gate.py`, plus `G7` routing/wiring tests in `scripts/tests/test_gate_route.py` and `G7` report-clearance tests in `scripts/tests/test_factory_queue.py`.

| ID | Covers | Named test | Inputs & boundaries | Literal expected result |
|---|---|---|---|---|
| T1 | R1, E11 | `test_push_and_workflow_dispatch_skip` | `GITHUB_EVENT_NAME=push` and `workflow_dispatch`, `argv=["check"]` | Exit `0`, stdout `workflow-gate: skipped event=push\n` / `workflow-gate: skipped event=workflow_dispatch\n`, stderr `""` |
| T2 | R2 | `test_no_workflow_changes_and_non_gate_delete_pass` | Temp git repo: commit editing `README.md`; commit deleting `.github/workflows/temp-smoke.yml` | Exit `0`, stdout `workflow-gate: PASS no workflow files changed\n` / `workflow-gate: PASS 0 workflow file(s) checked\n` |
| T3 | R3, E3 | `test_reserved_workflows_rejected_on_modify_and_delete` | Each of the 10 `RESERVED_WORKFLOWS` (including `factory-queue.yml`) modified, case variant `SWEEPER.yml`, plus `sweeper.yml` and `factory-queue.yml` deleted | Exit `1`, stderr starts with `workflow-gate: reserved-workflow: .github/workflows/<name>: ` and ends with `G7` rule/fix pointer lines |
| T4 | R4, E1, E4 | `test_unreadable_duplicate_key_merge_key_nested_basename_and_symlink_rejected` | Duplicate YAML key, `<<` merge key, invalid YAML syntax, nested `.github/workflows/sub/a.yml`, `.txt` file, basename `$FOO.yml` and `-bad.yml`, symlink mode `120000` | Exit `1`, stderr code `unreadable-workflow` with `G7` pointers |
| T5 | R5, E5 | `test_forbidden_triggers_rejected` | Non-gate workflow with each of `push`, `schedule`, `pull_request`, `pull_request_target`, `merge_group`, `workflow_call`, and `[workflow_dispatch, push]` | Exit `1`, stderr code `forbidden-trigger` for each case |
| T6 | R6, E6, E7 | `test_unpinned_and_disallowed_actions_rejected` | `actions/checkout@v4`, `actions/checkout@main`, `actions/checkout@1234567`, `docker://alpine`, `./local`, `${{ inputs.act }}` (`unpinned-action`); unknown 40-hex SHA action and job-level `uses: org/repo/.github/workflows/x.yml@<40-hex>` (`disallowed-action`) | Exit `1`, exact `unpinned-action` vs `disallowed-action` codes |
| T7 | R7, E8 | `test_missing_or_bypassed_dispatch_budget_rejected` | Both Shape A and Shape B valid baselines pass; rejects: missing `authorize`; workflow-level `env:`; Shape A with `needs:`/`if:` or `--stage authorize` or `with.path`/`with.repository`/`persist-credentials: true`; Shape B with missing/Azure/`needs`-bearing `qualify`, missing `needs.qualify.result == 'success'` or `checked_attempt` in `authorize.if`, altered `steps[1]`/`steps[2]`/`steps[3]`, `steps[3].with.path: .`, tampered `PROOF_DIR`/`QUALIFICATION`/`DISPATCH_INPUTS`/`GITHUB_TOKEN` in `steps[4].env`, `--stage preflight` or omitted `--stage`, duplicate `<bid>`; wrong `--workflow`; `--offline`; duplicate/unknown/positional args; leading-`-` literal `--target -foo`; unquoted `$EXTRA`; `${{` in `run`; shell metacharacters `;`/`&`/`\|`/`#`; `container:` on `authorize`; `BASH_FUNC_python3%%`/`BASHOPTS`/`LD_PRELOAD`/`HTTPS_PROXY` in `env:`; `continue-on-error: true`; custom `shell:` or `working-directory`; spoofed `outputs.authorized_attempt`; Azure job missing `needs: authorize`, missing `if:`, `\|\|` bypass, or `always()` without `needs.authorize.result == 'success'` | Exit `0` for valid Shape A and Shape B baselines; exit `1`, stderr code `missing-dispatch-budget` for every negative subcase |
| T8 | R8, E9 | `test_missing_or_late_main_ref_guard_rejected` | Azure job with: no `refs/heads/main` step; pre-guard `run:` at index `0` (guard at index `1`); guard after `azure/login`; guard with `if: always()`; guard with `continue-on-error: true`; guard without `set -euo pipefail`; guard with CR/U+2028 line separator; custom `shell:` or `working-directory`; job `container:`; workflow-level `env:`; `GITHUB_REF`, `PATH`, `BASH_ENV`, `ENV`, `IFS`, `SHELLOPTS`, `BASHOPTS`, `GITHUB_OUTPUT`, `LD_PRELOAD`, or `BASH_FUNC_test%%` in job/step `env:` | Exit `1`, stderr code `missing-main-ref-guard` for every subcase |
| T9 | R9, E10 | `test_missing_or_weakened_teardown_guard_rejected` | Non-sweeper Azure job with: no `destroy-ephemeral`; without `always()`; `always() && success()`; `always() && failure()`; `always() && cancelled()`; `always() && false`; `always() \|\| false`; `always() && steps.<workload>.outcome == 'success'`; `always() && needs.<azure>.result == 'success'`; unbound or spoofed `phase.sh "$PREPARE_CMD"` referenced by `destroy` (no verified 3-step `resolve-smoke` binding); conditional setup step (`if: steps.allowed.outputs.workload == 'true'`) referenced by `destroy` when `apply-ephemeral` or a non-excluded primary workload step omits that gate or adds `always()`; `continue-on-error: true`; custom `shell:`/`working-directory`/`container:`; workflow `env:` or `PATH`/`BASH_ENV`/`ENV`/`IFS`/`SHELLOPTS`/`BASHOPTS`/`GITHUB_OUTPUT`/`LD_PRELOAD`/`BASH_FUNC_bash%%` in `env:`; `destroy-ephemeral` before `apply-ephemeral`; `start-cluster` or `apply-cluster` without same-job `stop-cluster` after both `start`/`apply-cluster` and `destroy-ephemeral` (including `stop-cluster` placed before `destroy-ephemeral` or before a trailing `start-cluster`) and without valid downstream stop job; `parchwell-sweeper` stop job with `if: always() && false`, `if: always() && needs.smoke.result == 'success'`, without `always()`, without `stop-cluster`, with `apply-ephemeral`, with `start-cluster` or `apply-cluster` (before or after `stop-cluster`), or with a non-reporting `run:` step after `stop-cluster` | Exit `1`, stderr code `missing-teardown-guard` for every subcase |
| T10 | R2, E5-E10 | `test_committed_tree_non_gate_workflows` | All 14 standard non-gate workflows on `main` at `f99bb8f1fbe351720942df7e3221b6f68dcecf18` (including all 7 `#1154` `qualify -> authorize` workflows, all 5 legacy `authorize` workflows, and 2 non-Azure workflows) pass; all 6 read-only extract workflows (`c05-throttle-extract.yml`, `c18-attribution-extract.yml`, `h02-client-lag.yml`, `h02-lag-log.yml`, `judge-recount.yml`, `published-inputs-smoke.yml`) fail with `missing-teardown-guard` only | Exact pass (`0`) for all 14, exact `missing-teardown-guard` (`1`) for all 6 |
| T11 | E2, E11 | `test_merge_group_binding_and_usage_errors` | `merge_group` commit with 1 parent (`binding-parents`, exit `1`); unsupported event, bad CLI flag, missing/invalid allowlist (exit `2`) | Exact exit codes and codes |
| T12 | R10, C4 | `test_gate_route_g7_end_to_end` (in `test_workflow_gate.py` and `test_gate_route.py`) | `gate-route.py --gate G7` on `merge_group` failing without Hari approval (`1`, `G7 FAIL ... reason=not-approved`), passing with Hari head approval (`0`, `G7 APPROVED ... review=11`), and `pull_request` reporting (`0`, `G7 REPORT ROUTED-TO-HARI ...`) | Exact exit codes and last stdout lines |
| T13 | C1, C4, C5, R11 | `RulePointerTests` and `WorkflowContractTests` in `scripts/tests/test_gate_route.py` | `"workflow-gate"` in `RulePointerTests.SCRIPTS` and `test_every_code_has_a_pointer`; `("dotnet-verification", "--gate G7 ")` in `REQUIRED_GATES`; `test_workflow_gate.py` in `PYYAML_GATE_TEST_FILES` checked by R5; mutant `M14` removing G7 step produces exactly 1 violation (`len(mutants) == 14`) | All existing + new assertions pass |
| T14 | C5, R11 | `B10AbruptWorkflowTests.test_all_preexisting_workflows_unchanged` in `infra/scripts/phase/tests/test_workflow.py` | `BASE_WORKFLOWS['.github/workflows/dotnet-verification.yml']` updated to SHA-256 of modified `.github/workflows/dotnet-verification.yml` | Exit `0`, all 6 `BASE_WORKFLOWS` hashes match |
| T15 | C6, R12 | `ChecksAndReports` in `scripts/tests/test_factory_queue.py` | `.NET verification` log includes `G7 REPORT PASS`; missing `G7` report fails clearance; `G7 REPORT ROUTED-TO-HARI` / `G7 REPORT APPROVED` enforces Hari's current head approval outside admitted paths and blocks admitted-path auto-queueing; `test_trusted_workflow` still passes | Exit `0`, every `test_factory_queue.py` test passes |

## Plan-check questions (a) to (f)

- **(a) Effort scaling:** Zero unbounded loops or runtime-sized work. `scripts/workflow-gate.py` inspects only the changed `.github/workflows/*` files in one PR diff (and 20 committed non-gate workflows in `T10`), makes zero network calls, and runs offline in under 2 seconds.
- **(b) Scope alignment vs authority:** Matches issue #1135 `Outcome` and `Acceptance criteria` 3, 4, and 5, approval `8235877267` (PR 2 `workflow-gate`), approval `8254940414` (adopting check #4 hardening), and decision `8259136046` (teardown `if:` allowlist tightening). Including `scripts/factory-queue.py` and `scripts/tests/test_factory_queue.py` (C6, R12, T15) is a required route update caused by PR #1171 (`#1132`) merging to `main`: without updating `REPORTS` and `G[2-6]` to `G[2-7]`, `factory-queue.yml` would reject every PR's `.NET verification` log once `G7` runs. Does not broaden scope into PR 3 (`workflow-admission`). Read-only archive-extract workflows remain rejected with `missing-teardown-guard` (routing safely to Hari) without inventing an unapproved exemption.
- **(c) External dependencies:** None. `scripts/dispatch-budget-gate.py` (including `--stage authorize`), `scripts/gate-route.py`, `scripts/factory-queue.py`, `.github/workflows/dotnet-verification.yml`, and the SHA-256-pinned `pyyaml-6.0.3` wheel are all on `main` at `f99bb8f1fbe351720942df7e3221b6f68dcecf18`.
- **(d) Routes on `main` (at `f99bb8f1fbe351720942df7e3221b6f68dcecf18`):**
  - `main-protection` ruleset (`gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/rules/branches/main`, read `2026-12-31`): ruleset `24907776` requires `.NET verification`, `Lifecycle verification`, `Codex review gate`, merge queue (`max_entries_to_merge: 1`), Team `21369301` (6 patterns), and Team `20044389` (`repo-owners`, 11 patterns including `/.*/`, `/scripts/`, `/docs/`). PR 2 merges via Hari's approval.
  - `.github/workflows/dotnet-verification.yml` (lines 251-385): hosts `G7` (`Check non-gate workflows`) immediately after `G6` and before `Download verification reports`, and `Test the workflow gate` after `Test the plan scope gate` and before `Test the aggregate checker`.
  - `scripts/factory-queue.py` (lines 556-635) and `scripts/tests/test_factory_queue.py` (lines 195-312, 966-975): `REPORTS` and `gate-route: (G[2-6]) REPORT (.+)` would reject `G7 REPORT PASS`; updated in PR 2 (`C6`, `R12`, `T15`), and `C5` preserves `Test factory queue` -> `Check gate jobs on a reused run` adjacency.
  - `scripts/tests/test_gate_route.py` (lines 35-55, 360-425, 472-627): updated in PR 2 (`C4`, `R11`, `T13`) for `G7`, `workflow-gate.py`, `PYYAML_GATE_TEST_FILES`, and mutant `M14`.
  - `infra/scripts/phase/tests/test_workflow.py` (lines 1245-1260, 1400-1403, run by `Lifecycle verification` via `infra/scripts/lifecycle/check-offline.sh`): `B10AbruptWorkflowTests.BASE_WORKFLOWS['.github/workflows/dotnet-verification.yml']` updated in PR 2 (`T14`).
  - `infra/scripts/lifecycle/check-offline.sh` (lines 456-462) and `infra/scripts/tests/test_tools_offline.py` (lines 315-323, 473-478): verify `dotnet-verification.yml` triggers (`pull_request`, `push` on `main`, `merge_group`, `workflow_dispatch`), no Azure identity, `actionlint`/`shellcheck`, and installer steps in `lifecycle-verification`/`terraform-verification`; all preserved by `C5`.
  - `scripts/azure-trigger-gate.py` (lines 15-85, 105-260) and `scripts/tests/test_azure_trigger_gate.py` (lines 450-509): `dotnet-verification.yml` adds no Azure markers, and `test_t29_wiring` adjacency (`Check every test project passed` -> `Check Azure workflow triggers` -> `Test the Azure trigger gate` -> `Test the verifier test gate`) is preserved by `C5`.
  - `scripts/docs-skip-gate.py` (lines 130-150) and `scripts/tests/test_docs_skip_gate.py` (lines 250-325): PR 2 is non-doc (`docs_only=false`), and `test_t14_workflow_contract_wiring` checks (top-of-file triggers/permissions, `codex-review-gate`, `Test the gate routing` -> `Test the docs skip gate` adjacency) are preserved by `C5`.
  - `scripts/tests/test_check_verifier_tests.py` (lines 670-686), `scripts/tests/test_mutation_gate_inputs.py` (lines 625-652), `scripts/tests/test_codex_review_gate.py` (lines 1288-1315), `scripts/tests/test_run_mutation_tests.py` (lines 233-243), `scripts/tests/test_merge_group_reuse.py` (lines 610-690), `scripts/check-dotnet-matrix.py` (lines 1-30), `scripts/merge-group-reuse.py` (lines 1-35), and `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py` (lines 78-95): all checked wiring invariants, step orderings, and job names in `dotnet-verification.yml` are preserved by `C5`.
  - `scripts/plan-scope-gate.py` (lines 200-250): PR 2 touches only class H2 Hari-only paths (`/.*/`, `/scripts/`, `/docs/agents/`) and unprotected `infra/scripts/phase/tests/test_workflow.py` (zero A1-A4 paths), so `G6` passes with `no admitted gated paths changed`.
  - `scripts/startup-bytes.py` (lines 1-30) and `docs/engineering/startup-budgets.md` (lines 1-30): none of PR 2's 10 files appears in any startup cell (`scripts/startup-bytes.py check --rev origin/main` passed 15 cells on `2026-12-31`).
  - `scripts/mac-checks.sh` (lines 15-95, 325-365): supports multiple `--python` arguments for `scripts/tests/test_*.py` and `infra/scripts/phase/tests/test_*.py`.
  - `docs-advisory.yml` / `npm run check:docs`: checks `docs/agents/factory-merge-autonomy.md` ASCII punctuation and links.
- **(e) Input sources for every check (`E1`-`E11`):**
  - `E1`-`E6`, `E9`, `E10`, `E11`: every reserved workflow name, allowlisted action SHA, hosted runner label, required trigger, `refs/heads/main` guard lines, `env:` identifier regex and hijack denylist, and `lifecycle.sh` teardown/report command is fixed in `scripts/workflow-gate.py` and `scripts/workflow-action-allowlist.txt` (both class H2 Hari-only), independent of the workflow YAML under test.
  - `E7`/`E8`: the expected `--workflow <basename>` comes from the git diff path (outside the YAML) and is constrained by `E4`'s basename regex `^[A-Za-z0-9][A-Za-z0-9._-]*\.ya?ml$`. In Shape A and Shape B, `<bid>` is read from the budget step's `id`, which cannot accept wrongly formed data because `E8` independently fixes the exact step count (`2` or `5`), exact checkout/source/evidence/download steps, exact `env:` bindings (`QUALIFICATION`, `PROOF_DIR`, `DISPATCH_INPUTS`, `GITHUB_TOKEN`), uniqueness of `<bid>` across `authorize.steps`, strict single-line `python3 -I scripts/dispatch-budget-gate.py` command tokens (with `--stage authorize` required in Shape B and forbidden in Shape A), and exact `authorize.outputs.authorized_attempt` binding (tested in `T7`).
  - `E10` pre-workload setup IDs, `resolve-smoke` provenance, and `resolve-dispatch` output pairs: setup IDs are restricted to unique unskippable steps strictly before the earliest primary-infra/workload cutoff (with conditional setup gates required identically on every status-checked primary-infra and primary-workload step and rejecting status-override functions); dynamic `phase.sh "$PREPARE_CMD"` / `"$COLLECT_CMD"` / `"$CLEANUP_CMD"` classification requires an exact verified 3-step `resolve-smoke` job with bound outputs; and `resolve` output implication pairs require an exact 3-step `resolve-dispatch` job with bound outputs (tested in `T9`).
- **(f) Moved startup rules:** `none` (PR 2 deletes no rule text from any file listed under `reads` in `docs/engineering/startup-budgets.md`).

## Deployment assumptions

None. The PyYAML 6.0.3 wheel URL and SHA-256 (`ba1cc08a7ccde2d2ec775841541641e4548226580ab850948cbfda66a1befcdc`) are already verified on `main` at `f99bb8f1fbe351720942df7e3221b6f68dcecf18` in `.github/workflows/dotnet-verification.yml` lines 306-310 and used in every `.NET verification` run.

## Acceptance commands

1. Mac partial run (in ARM64 Linux container with pinned Python 3.12.3 + PyYAML):
   - `./scripts/mac-checks.sh --python scripts/tests/test_workflow_gate.py --python scripts/tests/test_gate_route.py --python scripts/tests/test_factory_queue.py --python scripts/tests/test_azure_trigger_gate.py --python scripts/tests/test_docs_skip_gate.py --python scripts/tests/test_plan_scope_gate.py --python infra/scripts/phase/tests/test_workflow.py`
   - Evidence: exit `0`, every selected unittest suite reports `passed` with 0 skipped tests.
2. Docs and startup budget checks:
   - `python3 -I scripts/startup-bytes.py check --rev HEAD && ([ -d node_modules ] || npm ci) && npm run check:docs`
   - Evidence: both exit `0` with 0 errors.
3. Hosted CI merge gate (on PR and `merge_group`):
   - `.NET verification` (running `Check non-gate workflows` via `G7`, `Test the workflow gate`, and `Test factory queue`), `Lifecycle verification`, and `Codex review gate` all pass, with Hari's head-commit approval (since PR 2 modifies class H2 Hari-only paths).

## Deferred work

1. **PR 3 (`workflow-admission`): Non-gate manual-dispatch workflow admission and ruleset update (Acceptance criteria 2 and 5)**
   - **Evidence:** `docs/agents/factory-merge-autonomy.md` ("Merge autonomy", final paragraph) mandates that a path-admission PR may be opened only after every gate it needs meets all three bars on `main` and must cite the `main` commit SHA of the gate. Issue #1132 is also still `open` on `2026-12-31` (`gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/issues/1132`), although `.github/workflows/factory-queue.yml` merged in PR #1171 (`e4f4a8109`) and is already reserved in `C3`.
   - **Verdict path and why deferral is permitted:** Required to complete issue #1135 AC2 and AC5 (not on any scenario verdict path). Deferral is mandated by `docs/agents/factory-merge-autonomy.md` and confirmed by approval `8235877267`.
   - **Responsible session / successor action:** A fresh `plan-pr` session on issue #1135 plans PR 3 (`workflow-admission`) after PR 2 merges to `main`, updating `AGENTS.md`, `docs/agents/factory-merge-autonomy.md`, `docs/agents/factory-implementation.md`, `docs/agents/factory.md`, `docs/agents/merge-procedure.md`, `docs/adr/ADR-018.md`, `docs/operations/factory-overview/receipt.md`, `docs/engineering/startup-budgets.md`, and `.github/CODEOWNERS`; Hari merges PR 3 and updates live `main-protection` patterns across human-only teams.
   - **Execution stage and prerequisites:** Planned and opened only after PR 2 (`workflow-gate`) merges to `main` (and #1132 closes or confirms final workflow protection).
   - **Workload bound and exhaustion action:** Standard single-PR planning and implementation caps under `docs/agents/session-rules.md` rule 11 and `docs/agents/pull-requests.md` rule 8 (exhaustion: push `-wip` and hand off to Hari).
   - **Completion evidence:** Merged PR 3 on `main` plus a live `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/rules/branches/main` read confirming human-only reviewer teams protect all CI/mutation/offline-image/merge-enqueue/scheduled workflows while admitting non-gate manual-dispatch workflows gated by `G1`, `G6`, and `G7`.
   - **Gate blocked:** Blocks closing issue #1135.

## Sources

- Issue #1135 body and comments `8235067382`, `8235877267`, `8251229448`, `8253556508`, `8253742793`, `8254940414`, `8259136046`, `8259368867`, `8262546955`, `8262965707`, `8262985176`, `8263023294`, plus PR #1170 review comment `5111715045`.
- Live branch protection ruleset: `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/rules/branches/main` (read `2026-12-31`, ruleset `24907776`).
- Live related issue statuses (read `2026-12-31`): `#1132` (`open`, `factory-queue.yml` merged at `e4f4a8109`), `#1133` (`closed`), `#1134` (`closed`), `#1154` (`open`, PR #1172 merged at `fb064be3e39d1278743759afb0ec69f070c1e565`).
- Repository files at `f99bb8f1fbe351720942df7e3221b6f68dcecf18` listed in the reading list below.

## Reading list

```reading-list
base f99bb8f1fbe351720942df7e3221b6f68dcecf18
change scripts/workflow-gate.py
change scripts/workflow-action-allowlist.txt
change scripts/tests/test_workflow_gate.py
change scripts/gate-route.py
change scripts/tests/test_gate_route.py
change scripts/factory-queue.py
change scripts/tests/test_factory_queue.py
change .github/workflows/dotnet-verification.yml
change docs/agents/factory-merge-autonomy.md
change infra/scripts/phase/tests/test_workflow.py
section infra/scripts/phase/tests/test_workflow.py lines 1245-1265
section infra/scripts/phase/tests/test_workflow.py lines 1398-1405
section infra/scripts/lifecycle/check-offline.sh lines 455-465
section infra/scripts/tests/test_tools_offline.py lines 315-325
section infra/scripts/tests/test_tools_offline.py lines 473-480
section scripts/gate-route.py lines 1-115
section scripts/gate-route.py lines 215-245
section scripts/tests/test_gate_route.py lines 35-55
section scripts/tests/test_gate_route.py lines 320-425
section scripts/tests/test_gate_route.py lines 470-627
section scripts/factory-queue.py lines 555-635
section scripts/tests/test_factory_queue.py lines 190-210
section scripts/tests/test_factory_queue.py lines 270-315
section scripts/tests/test_factory_queue.py lines 965-976
section .github/workflows/dotnet-verification.yml lines 245-390
section docs/agents/factory-merge-autonomy.md heading Merge autonomy
section scripts/azure-trigger-gate.py lines 15-85
section scripts/azure-trigger-gate.py lines 105-260
section scripts/tests/test_azure_trigger_gate.py lines 450-509
section scripts/dispatch-budget-gate.py lines 1118-1268
section scripts/plan-scope-gate.py lines 200-250
section scripts/docs-skip-gate.py lines 130-150
section scripts/tests/test_docs_skip_gate.py lines 250-325
section scripts/tests/test_check_verifier_tests.py lines 670-686
section scripts/tests/test_mutation_gate_inputs.py lines 625-652
section scripts/tests/test_codex_review_gate.py lines 1288-1315
section scripts/tests/test_run_mutation_tests.py lines 233-243
section scripts/tests/test_merge_group_reuse.py lines 610-690
section scripts/check-dotnet-matrix.py lines 1-30
section scripts/merge-group-reuse.py lines 1-35
section scripts/startup-bytes.py lines 1-30
section docs/engineering/startup-budgets.md lines 1-30
section scripts/mac-checks.sh lines 15-95
section scripts/mac-checks.sh lines 325-365
section tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py lines 78-95
section .github/CODEOWNERS lines 1-22
section .github/workflows/scenario-smoke.yml lines 95-230
section .github/workflows/scenario-smoke.yml lines 295-435
section .github/workflows/scenario-smoke.yml lines 445-535
section .github/workflows/cluster-smoke.yml lines 1-65
section .github/workflows/cluster-smoke.yml lines 225-258
section .github/workflows/c05-throttle-extract.yml lines 1-65
section .github/workflows/scenario-rehearsal.yml lines 1-61
section .github/workflows/k03-heap-trial.yml lines 1-61
section .github/workflows/scenario.yml lines 50-205
section .github/workflows/scenario.yml lines 775-970
section .github/workflows/sweeper.yml lines 1-30
section .github/workflows/archive-smoke.yml lines 1-60
section .github/workflows/b10-abrupt-trial.yml lines 1-60
section .github/workflows/b10-offline-image.yml lines 1-30
section .github/workflows/c06-static-smoke.yml lines 1-60
section .github/workflows/c14-fencing-smoke.yml lines 95-185
section .github/workflows/c18-attribution-extract.yml lines 1-60
section .github/workflows/c18-stop-smoke.yml lines 1-60
section .github/workflows/cleanup-wip-branches.yml lines 1-28
section .github/workflows/docs-advisory.yml lines 1-23
section .github/workflows/factory-queue.yml lines 1-36
section .github/workflows/h02-client-lag.yml lines 1-60
section .github/workflows/h02-lag-log.yml lines 1-60
section .github/workflows/judge-recount.yml lines 1-60
section .github/workflows/k02-cpu-smoke.yml lines 95-185
section .github/workflows/k03-heap-cluster-trial.yml lines 95-185
section .github/workflows/k03-memory-smoke.yml lines 95-185
section .github/workflows/k03-producer-smoke.yml lines 95-185
section .github/workflows/published-inputs-smoke.yml lines 1-60
section .github/workflows/verifier-c5-mutation-scoped.yml lines 1-30
section .github/workflows/verifier-c5-mutation.yml lines 1-30
section .github/workflows/verifier-c5-sizing.yml lines 1-30
section .github/workflows/wait-timer-test.yml lines 1-25
section README.md lines 1-5
section infra/scripts/lifecycle/lifecycle.sh lines 1-20
section infra/scripts/phase/phase.py lines 1-30
section infra/scripts/phase/phase.sh lines 1-5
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

The implementer stops and hands off under `AGENTS.md` GOVERNANCE "Handoffs" when it needs to change any external contract (C1-C7), any enforced check (E1-E11), any numbered requirement (R1-R12), or the allowed file scope of PR 2.
