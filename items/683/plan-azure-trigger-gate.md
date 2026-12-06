# Azure trigger gate: contract-grade plan

This plan adds one deterministic check to the required `.NET verification` status check. The check fails when a workflow under `.github/workflows/` that reaches Azure has a `pull_request`, `pull_request_target` or `merge_group` trigger (AGENTS.md hard safety rule 9). A rule-9 check already exists in `infra/scripts/lifecycle/check-offline.sh`, but it misses some workflow forms and lives on a path that is not protected; this plan does not remove it.

Revision: r2. Base commit: `794e56a72235f6517e01a6fcefc827fd9e6d853e` (`main`, 2026-12-06). Pull requests: one, named "Azure trigger gate".

## Goal and authority

Goal: a required, deterministic check for hard safety rule 9, with tests that include a negative case for each marker and trigger form.

Authorities, in creation order:

1. The issue body of #683, `updated_at` 2026-12-06T12:28:51Z.
2. [Decision 7457397807](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/683#issuecomment-7457397807). It narrows the issue to this one check. It drops the byte-identity check, the `docs/adr/` check and the advisory checks. It keeps the issue body's constraints: the workflow, tests with a negative case, read-only diff access, and "rules stay in Code Review Rules until Hari removes them". It excludes the issue body's "Claim to check" section.

The [control action 7457400802](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/683#issuecomment-7457400802) records the start of this planning session. It is not authority for the plan's content.

No parent plan applies: the issue body names no `Parent items:`. The issue has no `ready-for-agent` label event (catch-up of 2026-12-06), so docs/agents/factory.md "Item lifecycle" step 2 approval is still missing.

### What already exists (read on `main` at the base commit)

- `infra/scripts/lifecycle/check-offline.sh` lines 113-120 fail a workflow that has a `pull_request`, `pull_request_target` or `merge_group` trigger and either `id-token: write` (workflow or job level) or a step whose `uses` starts with `azure/login@`. Lines 99-103 fail a `parchwell-scenarios` environment job on any trigger but `workflow_dispatch`.
- That script runs in the `Lifecycle verification` job, step "Verify shell, workflows and rendered Kubernetes schemas" (`.github/workflows/dotnet-verification.yml` lines 317-319). `Lifecycle verification` is a required status check (docs/agents/factory-implementation.md "Ruleset", row "Required status checks").
- `infra/scripts/tests/test_tools_offline.py` lines 86-152 test those rules.

The gaps in that existing check, each read from the lines above:

1. It reads only `*.yml` (line 92: `glob('*.yml')`). GitHub also runs `.yaml` workflow files (source S1).
2. It fails `permissions: write-all` (or any string `permissions`) under a forbidden trigger only by an uncaught `AttributeError` at lines 116 and 119, not by a finding; `main()` catches only `ValueError` and `OSError` (lines 143-147). It does not see a `parchwell-sweeper` environment on a pull-request trigger, `Azure/login` written with capitals, a reference to Azure credential secrets, or a job that calls a reusable workflow.
3. Its path, `infra/scripts/`, matches no pattern of the "Required reviewers" row of docs/agents/factory-implementation.md "Ruleset". A pull request can weaken it without Hari's approval. Its PyYAML comes from `infra/scripts/lifecycle/install-tools.sh`, also unprotected.

The new check closes these gaps. It lives under `/scripts/`, a Hari-only path (class H2 of docs/agents/factory-implementation.md "Merge autonomy"), and installs its own hash-pinned PyYAML in a step under `/.github/`, also Hari-only.

### Choices made under docs/agents/factory.md "Act or ask"

- Where the check runs. The decision requires a required check. The plan puts the check in the aggregate job `dotnet-verification` (name `.NET verification`), which is already a required status check. This needs no ruleset change. The alternative, a separately named required check, needs Hari to edit the `main-protection` ruleset and adds nothing to enforcement. A separate check would show its own name in the pull request's check list; that is listed under "Deferred work".
- No gate routing. The step does not run through `scripts/gate-route.py`. Hard safety rule 9 has no approval exception, so no review should pass a failure.
- Whole tree, not diff. The check reads every workflow file of the checked-out commit, not only changed files. This is stricter than a diff check. The prototype run below shows that every workflow on `main` passes.
- "Read-only diff access" is read as: the check reads only files of the commit that `actions/checkout` fetched, with `persist-credentials: false`, and its step receives no token. It builds nothing and calls no API.
- The existing rule-9 code in `check-offline.sh` stays unchanged.

## Scope

Files allowed to change:

1. `scripts/azure-trigger-gate.py` (new).
2. `scripts/tests/test_azure_trigger_gate.py` (new).
3. `.github/workflows/dotnet-verification.yml`: two steps added to the `dotnet-verification` job, as R10 gives them. Nothing else in the file changes, including its triggers.
4. `docs/engineering/dotnet-verification.md`: one sentence group added to the `.NET verification` bullet (R11).
5. `infra/scripts/phase/tests/test_workflow.py`: the pinned SHA-256 of `dotnet-verification.yml` and its comment line (R12).

Paths that must not change: `AGENTS.md` (Code Review Rules stay as they are, per decision 7457397807 point 1), `infra/scripts/lifecycle/check-offline.sh`, `infra/scripts/tests/test_tools_offline.py`, every other file under `.github/workflows/`, every file under `docs/operations/workflows/`, `scripts/gate-route.py` and its tests, and the `main-protection` ruleset.

Size: estimate, about 550 changed lines in 5 files (script about 180, tests about 330, workflow 17, documentation 1 line, hash test 2 lines). Basis: the scratch prototype of this session (50 lines of core logic) and the test map below; 2026-12-06. Size is reported, not enforced.

## External contracts

### Command line

`python -I scripts/azure-trigger-gate.py [--root DIR]`

- `--root DIR`: the repository root to read. Default: the current directory.
- No other option or argument is accepted. A usage error exits 2.

### Output and exit status

The workflow path in every line is the path relative to the root, with `/` separators, for example `.github/workflows/x.yml`.

| Case | Exit | Standard output | Standard error |
|---|---|---|---|
| No finding | 0 | exactly one line `azure-trigger-gate: pass: <N> workflow files checked`, where `<N>` is the number of files R1 selects | empty |
| One or more findings | 1 | empty | one line per finding, in the order R8 sets |
| `<root>/.github/workflows` is not a directory | 2 | empty | exactly `azure-trigger-gate: error: no workflow directory` |
| Usage error | 2 | empty | not pinned |

Finding lines:

- `azure-trigger-gate: forbidden-trigger: <path>: <event> with <markers>`
- `azure-trigger-gate: unreadable: <path>: <reason>`. The prefix up to and including `<path>: ` is pinned; `<reason>` is the implementer's text and is not empty.

`<event>` is one of `pull_request`, `pull_request_target`, `merge_group`. `<markers>` is the list R5 sets, joined by `,` with no spaces.

### Markers

A workflow reaches Azure when it has at least one marker. Marker names are pinned:

| Marker | Present when |
|---|---|
| `environment:parchwell-scenarios` | a job's environment name, compared without case, is `parchwell-scenarios` |
| `environment:parchwell-sweeper` | a job's environment name, compared without case, is `parchwell-sweeper` |
| `environment:expression` | a job's environment name contains `${{` |
| `id-token:write` | the workflow-level or any job-level `permissions` is the string `write-all`, or is a mapping whose `id-token` value is `write`; both compared without case |
| `azure/login` | any step's `uses` matches the regular expression `^azure/login(@|/|$)` without case |
| `secrets:azure` | the file text matches `secrets\s*(\.\s*|\[\s*['"])(azure|arm)_` without case |
| `reusable:<uses>` | a job's `uses` (a reusable workflow call), written as in the file, that R6 resolves as reaching Azure |

Below, M1 means the three environment markers, M2 `id-token:write`, M3 `azure/login`, M4 `secrets:azure` and M5 the `reusable:` markers.

A job's environment name is its `environment` value when that is a string, or the `name` value when `environment` is a mapping.

The environments `parchwell-scenarios` and `parchwell-sweeper` are the two environments used by the workflows on `main` that log in to Azure (`git grep -n 'environment:' .github/workflows` at the base commit; for example `.github/workflows/sweeper.yml` line 18 and its `azure/login` step at line 89). `parchwell-wait-timer-test` (`.github/workflows/wait-timer-test.yml` lines 9 and 21) has no Azure login and is not a marker.

## Requirements

R1. File set. WHEN the check runs, THEN it reads every regular file at any depth under `<root>/.github/workflows` whose name, compared without case, ends in `.yml` or `.yaml`, in ascending order of the relative path string. Other files are not read and not counted.

R2. Parsing. WHEN a selected file is read, THEN it is parsed with PyYAML 6.0.3 `yaml.BaseLoader`, so `on` stays the string key `on` and no value is converted to a boolean or number. WHEN any of these holds, THEN the file yields exactly one `unreadable` finding and no other finding: the text is not valid YAML; a mapping has a duplicate key; any mapping has the key `<<`; the document is not a mapping; it has no `on` key; `on` is not a string, a list of strings or a mapping; `jobs` is missing or not a mapping; a job is not a mapping; a job's `steps` is present and not a list of mappings; a job's `environment` is present and is neither a string nor a mapping with a string `name`; a `permissions` value is neither a string nor a mapping; a job's `uses` is present and not a string.

R3. Events. WHEN `on` is a string, THEN the events are that string; a list, its items; a mapping, its keys. Events are compared without case. WHEN the events include `pull_request`, `pull_request_target` or `merge_group`, THEN each of those present is a forbidden event, reported in lower case.

R4. Finding. WHEN a readable file has at least one forbidden event and at least one marker, THEN it yields one `forbidden-trigger` finding per forbidden event. WHEN it has no forbidden event, or no marker, THEN it yields no finding.

R5. Marker list. WHEN markers are reported, THEN each appears once, in this order: environment markers in order of first appearance by job order in the file; `id-token:write`; `azure/login`; `secrets:azure`; `reusable:` markers in job order.

R6. Reusable workflows. WHEN a job has `uses` that fully matches `^\./\.github/workflows/[A-Za-z0-9._-]+\.ya?ml$`, THEN the called file is `<root>/` followed by the value without its leading `./`, and the job yields `reusable:<uses>` when that file is missing or not a regular file, is unreadable under R2, is already being resolved in the current chain of calls (a loop), or has any marker under the table above, this rule included. WHEN a job's `uses` does not fully match that expression, THEN the job yields `reusable:<uses>`.

R7. Pass. WHEN no file yields a finding, THEN the check exits 0 with the pass line.

R8. Order of findings. WHEN there are findings, THEN they are written in ascending order of path, and for one path in the order `pull_request`, `pull_request_target`, `merge_group`. Then the check exits 1.

R9. No workflow directory. WHEN `<root>/.github/workflows` is not a directory, THEN the check exits 2 with the error line.

R10. Wiring. The `dotnet-verification` job of `.github/workflows/dotnet-verification.yml` gets exactly this block, inserted directly after the step `Check every test project passed` and directly before `      - name: Test the verifier test gate`:

```yaml
      - name: Check Azure workflow triggers
        if: ${{ !cancelled() }}
        shell: bash
        run: |
          set -euo pipefail
          wheel_name=pyyaml-6.0.3-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl
          mkdir -p "$RUNNER_TEMP/azure-trigger-gate-wheel"
          wheel="$RUNNER_TEMP/azure-trigger-gate-wheel/$wheel_name"
          curl --fail --silent --show-error --location --proto '=https' --output "$wheel" "https://files.pythonhosted.org/packages/8b/9d/b3589d3877982d4f2329302ef98a8026e7f4443c765c46cfecc8858c6b4b/$wheel_name"
          printf '%s  %s\n' ba1cc08a7ccde2d2ec775841541641e4548226580ab850948cbfda66a1befcdc "$wheel" | sha256sum --check --strict
          python3 -I -m venv "$RUNNER_TEMP/azure-trigger-gate"
          "$RUNNER_TEMP/azure-trigger-gate/bin/python" -I -m pip install --no-index --no-deps --disable-pip-version-check "$wheel"
          "$RUNNER_TEMP/azure-trigger-gate/bin/python" -I scripts/azure-trigger-gate.py
      - name: Test the Azure trigger gate
        if: ${{ !cancelled() }}
        run: |
          "$RUNNER_TEMP/azure-trigger-gate/bin/python" -I -m unittest discover -s scripts/tests -p test_azure_trigger_gate.py -v
```

The wheel URL and SHA-256 are those of `infra/scripts/lifecycle/install-tools.sh` lines 31-32 at the base commit. WHEN the download fails, the hash differs, or the check exits other than 0, THEN the step fails and the required `.NET verification` check fails.

R11. Documentation. In `docs/engineering/dotnet-verification.md`, in the bullet that starts `` - `.NET verification`, a required check, is an aggregate job. `` (line 181 at the base commit), directly after the sentence ``Its `Test the mutation test runner` step runs the runner's unit tests after `Test the Codex review gate`.``, insert one space and then:

```text
Directly after `Check every test project passed`, and unless the run is cancelled, its `Check Azure workflow triggers` step downloads the PyYAML 6.0.3 wheel, checks it against the SHA-256 written in the step, installs it in a virtual environment under `$RUNNER_TEMP`, and runs `scripts/azure-trigger-gate.py`. That script fails when a workflow under `.github/workflows/` that reaches Azure has a `pull_request`, `pull_request_target` or `merge_group` trigger (AGENTS.md hard safety rule 9); the script defines the markers that make a workflow reach Azure. This step is not a routed gate: it does not run through `scripts/gate-route.py`, and no approval passes a failure. Its `Test the Azure trigger gate` step then runs that script's tests in the same environment.
```

R12. Hash pin. In `infra/scripts/phase/tests/test_workflow.py`, class `B10AbruptWorkflowTests`, the `BASE_WORKFLOWS` value for `.github/workflows/dotnet-verification.yml` becomes the SHA-256 of the file's bytes after R10, computed with `sha256sum`, and the comment line that lists authorized changes ends `..., and the CI parallelization of issue #784, and the Azure trigger gate of issue #683.` No other value of that dictionary changes.

## Invariants and safety rules

- No workflow trigger changes (AGENTS.md hard safety rule 8). `infra/scripts/lifecycle/check-offline.sh` line 89 pins the triggers of `dotnet-verification.yml`; they stay as they are.
- The new steps get no `env`, no `GH_TOKEN` and no `secrets` reference. The job's permissions (`contents`, `issues`, `pull-requests`, all `read`) do not change.
- No Python code outside `/scripts/` runs in the job before the new step. The steps before it are checkout and the `scripts/` steps G3, G2 and `scripts/check-dotnet-matrix.py`, plus the artifact download, which runs no repository code.
- The script never imports, executes or builds a file it reads, and makes no network call.
- The existing gate order rules hold: `scripts/tests/test_gate_route.py` rules R1 to R6 (method `violations`, lines 314-353), `scripts/tests/test_check_verifier_tests.py` test `test_t50_workflow_wiring` (lines 625-640), `scripts/tests/test_mutation_gate_inputs.py` `test_t17_step_text_and_placement` (from line 569), and `scripts/tests/test_run_mutation_tests.py` `test_workflow_runs_runner_unit_tests` (lines 232-241). R10's position after `Check every test project passed` keeps each of them true.
- AGENTS.md "Code Review Rules" keeps its rule-9 bullet.

### Standing fixture rule (plan-pr skill, "Plan rules" 2)

When an existing test's fixture is rejected by a new check of this plan, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it. The cold review and Codex review check each listed change. Model: [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2. No existing fixture is expected to be rejected: the new script reads only `.github/workflows/`. R12 is a planned change to a pinned value, not a fixture change.

## Test map

All tests are in `scripts/tests/test_azure_trigger_gate.py`. Each synthetic case writes files under a temporary root at `.github/workflows/`, runs the script as a subprocess with the test's Python and `-I`, and asserts the exit status, the exact standard output and the exact standard error. `W` below means the YAML lines:

```yaml
jobs:
  run:
    runs-on: ubuntu-24.04
    steps:
      - run: 'true'
```

with the named change. `L(p, e, m)` means the line `azure-trigger-gate: forbidden-trigger: .github/workflows/<p>: <e> with <m>`.

| Test | Requirement | Input | Expected |
|---|---|---|---|
| T1 committed tree | R1, R7 | the repository root | exit 0; stdout `azure-trigger-gate: pass: <N> workflow files checked`, where the test computes `<N>` by its own walk of `.github/workflows` for `.yml` and `.yaml` names; stderr empty |
| T2 environment | R3, R4, M1 | `a.yml`: `on: pull_request`, `W` with `environment: parchwell-scenarios` on job `run` | exit 1; stderr `L(a.yml, pull_request, environment:parchwell-scenarios)` |
| T3 environment mapping and case | M1 | `a.yml`: `on: [merge_group]`, `environment: {name: Parchwell-Sweeper}` | `L(a.yml, merge_group, environment:parchwell-sweeper)` |
| T4 environment expression | M1 | `a.yml`: `on: {pull_request_target: {}}`, `environment: '${{ inputs.target }}'` | `L(a.yml, pull_request_target, environment:expression)` |
| T5 other environment passes | M1 boundary | `a.yml`: `on: pull_request`, `environment: parchwell-wait-timer-test` | exit 0; stdout `azure-trigger-gate: pass: 1 workflow files checked` |
| T6 workflow id-token | M2 | `a.yml`: `on: pull_request`, top-level `permissions: {id-token: write}` | `L(a.yml, pull_request, id-token:write)` |
| T7 job id-token | M2 | `a.yml`: `on: pull_request`, job `permissions: {id-token: WRITE}` | `L(a.yml, pull_request, id-token:write)` |
| T8 write-all | M2 | two subcases: top-level `permissions: write-all`; job `permissions: Write-All` | each `L(a.yml, pull_request, id-token:write)` |
| T9 id-token none and read-all pass | M2 boundary | subcases `permissions: {id-token: none}` and `permissions: read-all`, `on: pull_request` | exit 0, pass line with `1` |
| T10 azure/login | M3 | subcases for step `uses`: `azure/login@v2`, `Azure/Login@7184910d9eb2b1c5e48f7073824a90609bb9b6d6`, `azure/login`; `on: pull_request` | each `L(a.yml, pull_request, azure/login)` |
| T11 lookalike action passes | M3 boundary | step `uses: azure/login-helper@v1`, `on: pull_request` | exit 0, pass line with `1` |
| T12 secrets | M4 | subcases: a step `env` value `${{ secrets.AZURE_CLIENT_ID }}`; `${{ secrets [ 'arm_tenant_id' ] }}`; `on: pull_request` | each `L(a.yml, pull_request, secrets:azure)` |
| T13 other secret passes | M4 boundary | `${{ secrets.GITHUB_TOKEN }}` and `${{ secrets.AZUREISH }}`, `on: pull_request` | exit 0, pass line with `1` |
| T14 local reusable reaching Azure | R6 | `a.yml`: `on: pull_request`, job `call: {uses: ./.github/workflows/b.yml}`; `b.yml`: `on: workflow_call`, `W` with `azure/login@v2` step | exit 1; stderr `L(a.yml, pull_request, reusable:./.github/workflows/b.yml)` only (`b.yml` has no forbidden event) |
| T15 local reusable without markers passes | R6 boundary | as T14 with `b.yml` = `on: workflow_call` and `W` | exit 0, pass line with `2` |
| T16 missing callee | R6 | `a.yml` as T14, no `b.yml` | `L(a.yml, pull_request, reusable:./.github/workflows/b.yml)` |
| T17 loop | R6 | `a.yml`: `on: pull_request`, job uses `./.github/workflows/b.yml`; `b.yml`: `on: workflow_call`, job uses `./.github/workflows/a.yml` | `L(a.yml, pull_request, reusable:./.github/workflows/b.yml)` |
| T18 other repository and other forms | R6 | subcases for job `uses`: `octo-org/repo/.github/workflows/x.yml@v1`; `./.github/workflows/../x.yml`; `./.github/workflows/sub/x.yml` | each `L(a.yml, pull_request, reusable:<that value>)` |
| T19 trigger forms | R3 | `azure/login@v2` step with subcases `on: merge_group`; `on: [push, Pull_Request_Target]`; `on: {pull_request: {types: [opened]}, workflow_dispatch: {}}` | `L(a.yml, merge_group, azure/login)`; `L(a.yml, pull_request_target, azure/login)`; `L(a.yml, pull_request, azure/login)` |
| T20 allowed triggers pass | R4 boundary | `on: {workflow_dispatch: {}, schedule: [{cron: '0 0 * * *'}], push: {branches: [main]}}` with every marker of M1 to M4 | exit 0, pass line with `1` |
| T21 no marker passes | R4 boundary | `on: [pull_request, pull_request_target, merge_group]`, `W` | exit 0, pass line with `1` |
| T22 several events and markers | R5, R8 | `a.yml`: `on: [merge_group, pull_request]`, job `x` with `environment: parchwell-sweeper` and `permissions: {id-token: write}`, job `y` with `environment: parchwell-scenarios`, step `azure/login@v2`, a step `env` `${{ secrets.AZURE_X }}`, job `z` with `uses: ./.github/workflows/c.yml` and no `c.yml` | stderr exactly two lines: `L(a.yml, pull_request, environment:parchwell-sweeper,environment:parchwell-scenarios,id-token:write,azure/login,secrets:azure,reusable:./.github/workflows/c.yml)` then the same with `merge_group` |
| T23 file order and extensions | R1, R8 | `b.yaml`, `A.YML` and `sub/c.yml`, each `on: pull_request` with an `azure/login@v2` step; `d.txt` with the same text | stderr exactly three lines in this order: `L(A.YML, ...)`, `L(b.yaml, ...)`, `L(sub/c.yml, ...)`, each with `pull_request with azure/login` |
| T24 ignored files pass | R1 | only `d.txt` with a forbidden trigger and `azure/login@v2` | exit 0; stdout `azure-trigger-gate: pass: 0 workflow files checked` |
| T25 unreadable | R2 | one subcase per R2 condition: `on: [`; duplicate `on`; a `<<: *x` merge key; top-level list; no `on`; `on: [{a: b}]` (a list item that is not a string); no `jobs`; `jobs: [a]`; a job that is a list; `steps` that is a mapping; `steps: [a]` on job `run`; `environment: {url: x}`; `permissions: [a]`; job `uses: [a]` | each: exit 1; stdout empty; stderr one line that starts with `azure-trigger-gate: unreadable: .github/workflows/a.yml: ` and has a non-empty reason |
| T26 unreadable callee | R2, R6 | `a.yml` as T14; `b.yml` text `on: [` | exit 1; stderr two lines in order: `L(a.yml, pull_request, reusable:./.github/workflows/b.yml)`, then the `unreadable` line for `b.yml` |
| T27 no workflow directory | R9 | an empty temporary root | exit 2; stdout empty; stderr exactly `azure-trigger-gate: error: no workflow directory` |
| T28 usage error | CLI | argument `--unknown` | exit 2; stdout empty |
| T29 wiring | R10 | the text of `.github/workflows/dotnet-verification.yml` | the R10 block occurs exactly once; it starts after the end of the step `Check every test project passed` and ends directly before `      - name: Test the verifier test gate\n`; both are inside the `dotnet-verification` job; the block contains no `GH_TOKEN`, `secrets.` or `env:` |

In T26 the stderr order follows R8 because `.github/workflows/a.yml` sorts before `.github/workflows/b.yml`. In T23, ascending order of the path string puts `A.YML` before `b.yaml` because upper-case letters sort first.

The test file needs PyYAML 6.0.3 only through the script it runs; the test file itself may import PyYAML to build fixtures.

## Deployment assumptions

None waits for a decision. Two runtime facts were checked against recorded output, and the pull request's own hosted run checks them again, because R10's step runs on that pull request:

1. The `ubuntu-24.04` hosted runner's `python3` is CPython 3.12 and can create a virtual environment with pip. Evidence: the `Lifecycle verification` job asserts `sys.version_info[:2] == (3, 12)` (`.github/workflows/dotnet-verification.yml` line 287) and runs `install-tools.sh`, which runs `python -m venv` and `pip install --no-index --no-deps <wheel>` (`infra/scripts/lifecycle/install-tools.sh` lines 126-128). That job passed in [run 47646832872](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/47646832872) on `main` at the base commit (job 146073601479, conclusion `success`). Taken on a fresh hosted runner, idle.
2. The runner can download the pinned wheel URL from `files.pythonhosted.org`. Evidence: the same job downloads the same URL and checks the same SHA-256 (`install-tools.sh` lines 31-32 and 125), in the same run. Taken on a fresh connection, idle.

If PyPI is unreachable, the required check fails closed; it never passes without running the script.

Dry run by this planning session on 2026-12-06, in a scratch worktree of the base commit with the R10 block inserted: the download and `sha256sum --check` passed (`...whl: OK`); `pip install` then refused the wheel with "is not a supported wheel on this platform", because the sandbox Python is 3.13.18. So a runner whose `python3` is not 3.12 fails the step; it does not skip the check. In the same worktree, `test_gate_route.py`, `test_check_verifier_tests.py`, `test_run_mutation_tests.py` and `test_t17` of `test_mutation_gate_inputs.py` passed with the block inserted. shellcheck was not installed in the sandbox, so actionlint's shellcheck pass is left to the hosted `Lifecycle verification` run.

## Plan-check questions (docs/agents/factory.md "Item lifecycle" step 1)

(a) Work that scales with a number unknown at planning time: the check's work scales with the number of workflow files, 17 at the base commit (`ls .github/workflows | wc -l`, by script), and with the depth of reusable calls, bounded by the loop rule of R6. No cap is needed. Implementation has no runtime-sized step.

(b) Stricter than a parent plan: there is no parent plan. Against the issue body, which suggests the `parchwell-scenarios` environment or `azure/login` as markers, the plan adds `parchwell-sweeper`, `environment:expression`, `id-token:write`, `secrets:azure` and `reusable:`, and fails unreadable files. Reason: rule 9 is a safety rule, so the check fails closed on any form it cannot rule out.

(c) Dependencies outside `main` and the pull request: the PyYAML 6.0.3 wheel and the hosted runner, settled by recorded output under "Deployment assumptions". GitHub's own parsing of workflow YAML is not reproduced exactly; the plan errs toward failing (R2), and the sources show where it relies on GitHub behaviour.

(d) Routes, at the base commit `794e56a72235f6517e01a6fcefc827fd9e6d853e`:

1. Required check `.NET verification` (aggregate job). It must run the new steps and pass. `.github/workflows/dotnet-verification.yml` lines 205-268 hold the job; R10 adds to it. Within it, `scripts/tests/test_gate_route.py` (run at line 260) checks R1 to R6 of the gate order; R10's block contains no `scripts/gate-route.py`, lies after the last gate step and after the two steps R6 of that test pins (`AGGREGATE_STEPS`, line 289, checked in lines 343-352), so those rules still hold. `scripts/tests/test_check_verifier_tests.py` `test_t50_workflow_wiring` (lines 625-640) needs only that `Test the verifier test gate` comes after `Check every test project passed` and before `Test the aggregate checker`; R10 inserts between the first two and keeps that order. `scripts/tests/test_run_mutation_tests.py` lines 232-241 need `Test the mutation test runner` directly after `Test the Codex review gate`; R10 inserts elsewhere.
2. Required check `Lifecycle verification`. It runs `infra/scripts/lifecycle/check-offline.sh` (line 319), which pins the triggers of `dotnet-verification.yml` (line 89, unchanged) and runs `actionlint` on it (lines 174-183), which runs shellcheck on `run` blocks when shellcheck is on `PATH` (it is installed by line 152's check). R10's shell is written to pass shellcheck; T29 does not run actionlint, so the hosted run is the evidence. It also runs `infra/scripts/tests` discovery (line 313), which reaches `infra/scripts/phase/tests/test_workflow.py` through `infra/scripts/tests/test_phase_bridge.py`; that file pins the SHA-256 of `dotnet-verification.yml` (line 873). R12 changes that pin, so the route accepts the change.
3. Required check `Codex review gate` (lines 323-341). It reads review state only; the change does not affect it.
4. The merge queue runs the same checks on `merge_group` (lines 7-8); the new step runs there too and passes on the merged tree, as on the pull request.
5. `scripts/tests/test_codex_review_gate.py` `WorkflowContractTests` (lines 1210-1234) pins the triggers and the `codex-review-gate` job only; R10 changes neither.
6. `docs-advisory.yml` runs `npm run check:docs` on pull requests; it is advisory, not required.

## Acceptance commands

Each command runs on the implementation branch.

1. `python3 -I scripts/azure-trigger-gate.py` with PyYAML 6.0.3 importable. Evidence: exit 0 and `azure-trigger-gate: pass: 17 workflow files checked` (17 at the base commit; the count is the number of `.yml` and `.yaml` files then present).
2. `python3 -I -m unittest discover -s scripts/tests -p test_azure_trigger_gate.py -v`. Evidence: T1 to T29 pass, no skips.
3. `python3 -I -m unittest discover -s scripts/tests -p test_gate_route.py -v`, `python3 -I -m unittest discover -s scripts/tests -p test_check_verifier_tests.py -v`, `python3 -I -m unittest discover -s scripts/tests -p test_mutation_gate_inputs.py -v`, `python3 -I -m unittest discover -s scripts/tests -p test_run_mutation_tests.py -v`. Evidence: all pass.
4. `python3 -m unittest infra.scripts.phase.tests.test_workflow` from the repository root, or the hosted `Lifecycle verification` run. Evidence: `B10AbruptWorkflowTests` passes with the R12 hash.
5. `npm run check:docs`. Evidence: no new warning in `docs/engineering/dotnet-verification.md`, or each disposed of under docs/agents/pull-requests.md rule 8.
6. Hosted: `.NET verification` and `Lifecycle verification` pass on the pull request head. Evidence: the run link, and the `Check Azure workflow triggers` step log showing the pass line.

## Sources

- S1. GitHub Docs, "Workflow syntax for GitHub Actions", section "About YAML syntax for workflows": "Workflow files use YAML syntax, and must have either a `.yml` or `.yaml` file extension." and "You must store workflow files in the `.github/workflows` directory of your repository." https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax, read 2026-12-06. Whether subdirectories are read is not stated; R1 reads them anyway, which can only add findings.
- S2. Same page, section "`on`": examples `on: push` and `on: [push, fork]`, and mappings under `on.<event_name>.types`.
- S3. Same page, `permissions`: `id-token` "Fetch an OpenID Connect (OIDC) token. This requires `id-token: write`."; `write-all` gives write "for all of the available permissions". That `write-all` includes `id-token` is inferred from that wording, not stated; the plan treats it as a marker, which can only add findings.
- S4. Microsoft Learn, "Deploy ARM templates by using GitHub Actions": "`id-token: write` lets Azure Login request an OpenID Connect token". https://learn.microsoft.com/azure/azure-resource-manager/templates/deploy-github-actions, read 2026-12-06 with the Microsoft Learn documentation tool.
- S5. Microsoft Learn, "Use GitHub Actions to connect to Azure": the Azure Login action supports OpenID Connect, a managed identity on a self-hosted runner, and "a service principal and secret". https://learn.microsoft.com/azure/developer/github/connect-from-azure, read 2026-12-06 with the same tool. A secret-based login needs no `id-token`, which is why `secrets:azure` is a marker.
- S6. GitHub Docs, "Reuse workflows", section "Calling a reusable workflow": "you call reusable workflows directly within a job, and not from within job steps", with forms `./.github/workflows/{filename}` and `{owner}/{repo}/.github/workflows/{filename}@{ref}`; section "Nesting reusable workflows": "Loops in the workflow tree are not permitted." https://docs.github.com/en/actions/how-tos/reuse-automations/reuse-workflows, read 2026-12-06.
- S7. GitHub Docs, "Reusing workflow configurations", section "`github` context": "When a reusable workflow is triggered by a caller workflow, the `github` context is always associated with the caller workflow." https://docs.github.com/en/actions/reference/workflows-and-actions/reusing-workflow-configurations, read 2026-12-06. So a called workflow runs on the caller's event, which is why R6 marks the caller.
- S8. Same page, section "YAML anchors and aliases": anchors and aliases are supported. Merge keys (`<<`) are not stated; R2 treats them as unreadable.
- Environment name case: not stated on https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments (read 2026-12-06). M1 compares without case, which can only add findings.

GitHub pages were read through a web-fetch subagent; its quotes were short and verbatim. Microsoft Learn pages were read with the Microsoft Learn documentation tool. No Kafka, librdkafka or Confluent.Kafka behaviour is relied on.

Prototype evidence: a 50-line scratch version of R1 to R6, run by this planning session on the base commit, read 17 files and found markers in the 8 workflows that log in to Azure and in none of `docs-advisory.yml` and `dotnet-verification.yml`, the only two with a forbidden trigger. The prototype is not committed.

## Deferred work

1. Remove the duplicate rule-9 code from `infra/scripts/lifecycle/check-offline.sh` lines 113-120. Optional; not on the verdict path. Deferral is permitted because keeping the existing check can only add failures; it never removes a failure of the new check. Responsible: a later item if Hari wants it. No gate blocked.
2. A separately named required status check for this script. Optional; it changes visibility, not enforcement, and needs Hari's ruleset edit. Responsible: Hari's decision. No gate blocked.
3. Listing this check as a gate in docs/agents/factory-implementation.md "Merge autonomy". Optional; no class admission needs it. Responsible: a later governance item. No gate blocked.
4. The issue body's "Claim to check" about docs/agents/factory.md "Escalation". Excluded by decision 7457397807 point 3. Not on this plan's path.

## Open questions for Hari

None.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope of this plan. That includes any change to the marker table, the output lines, the R10 block or the R11 text, and any finding that a workflow on `main` fails the check.
