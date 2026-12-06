# Azure trigger gate: contract-grade plan

This plan adds one deterministic check to the required `.NET verification` status check. The check fails when a workflow under `.github/workflows/` that reaches Azure has a `pull_request`, `pull_request_target` or `merge_group` trigger (AGENTS.md hard safety rule 9). From revision r3, a job that runs on the private-network runner, or on any runner the check cannot show to be GitHub-hosted, also counts as reaching Azure. A rule-9 check already exists in `infra/scripts/lifecycle/check-offline.sh`, but it misses some workflow forms and lives on a path that is not protected; this plan does not remove it.

Revision: r4. Base commit: `e34c3494dcbe39161a61c0dae24fb7153b0af0f6` (`main`, 2026-12-06). Pull requests: one, named "Azure trigger gate". It is already open as pull request #796 (head `8a1bafd9a13e1b59c8bc00b17903c27de54d1554`, built from r2); the implementing session amends it to r3 and opens no new pull request (decision 7461309014 point 3).

## Changes since r3

r3 is commit `4bed8e3c6b7dabb132c87992d5e0c89aebc66cbb`, checked by [plan check 7461503492](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/683#issuecomment-7461503492). r4 applies that check:

1. Its blocking finding 1: the assumption that the private-network runner carries none of the 20 hosted labels moves from "Limits of the runner markers" to "Deployment assumptions" and "Open questions for Hari", as docs/agents/factory.md "Item lifecycle" step 3 requires for an assumption no test covers.
2. Its N1: the size total reads about 830 lines, the sum of its parts.
3. Its N2: "Prototype evidence" names the r2 session and the r2 base commit.
4. Its N3: S10 cites GitHub's statement that labels are case-insensitive.

None of these changes a protocol sequence, gate, policy value, verdict rule, scientific text, safety property, external contract or the scope: the marker table, R1 to R13 and the test map are unchanged. So check 7461503492 still covers r4 under step 1.

## Changes since r2

r2 is commit `8fe23ffedb38361f3505a685ff21292fdf1e27ea`, approved by approval 7460311336. r3 applies decision 7461309014:

1. Five `runs-on:` markers (M6), the list of 20 hosted labels with its source S9, requirement R13, the `runs-on` condition in R2, and the marker order in R5.
2. Tests T30 to T39 for R13, including the reproduction of Codex's finding (T30) and negative cases (T34, T38).
3. The base commit moves to `e34c3494dcbe39161a61c0dae24fb7153b0af0f6`. `main` gained the docs skip gate (#785), so line references, R12's comment ending and route 1 change, route 1 adds `scripts/tests/test_docs_skip_gate.py`, and R11 adds one sentence to the docs-only paragraph. That sentence answers the gap that the implementing session reported in [handoff 7460536251](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/683#issuecomment-7460536251): the new steps run on docs-only changes too, and that paragraph did not say so.
4. Deployment assumptions cite the green hosted run of the r2 build on pull request #796; the size estimate starts from that pull request; limits of the runner markers and Deferred work item 5 are added.

R10's block, the output contract, M1 to M5 and T1 to T29 are unchanged, except for fixture changes that the standing fixture rule permits.

## Goal and authority

Goal: a required, deterministic check for hard safety rule 9, with tests that include a negative case for each marker and trigger form.

Authorities, in creation order:

1. The issue body of #683, read 2026-12-06 (issue `updated_at` 2026-12-06T17:06:33Z, moved by comments; the body text is unchanged since r1).
2. [Decision 7457397807](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/683#issuecomment-7457397807). It narrows the issue to this one check. It drops the byte-identity check, the `docs/adr/` check and the advisory checks. It keeps the issue body's constraints: the workflow, tests with a negative case, read-only diff access, and "rules stay in Code Review Rules until Hari removes them". It excludes the issue body's "Claim to check" section.
3. [Approval 7460311336](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/683#issuecomment-7460311336) of r2, commit `8fe23ffedb38361f3505a685ff21292fdf1e27ea`. It does not approve r3.
4. [Decision 7461309014](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/683#issuecomment-7461309014), Hari's option (b) of [handoff 7460666834](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/683#issuecomment-7460666834). Point 1: a job whose `runs-on` uses `${{ vars.PARCHWELL_RUNNER_LABEL }}` reaches Azure, with tests including a negative case. Point 2: fail closed; a `runs-on` value that is an expression or variable, or a label that is not a known GitHub-hosted runner label, reaches Azure; the plan names the accepted GitHub-hosted labels and cites their source. Point 3: a fresh plan check, Hari's approval, then the implementing session amends pull request #796. Its basis is Codex's security finding on pull request #796, review comment 4817645877 (author `chatgpt-codex-connector[bot]`, review input under AGENTS.md hard safety rule 12, adopted by this decision).

The control actions [7457400802](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/683#issuecomment-7457400802) and [7461313666](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/683#issuecomment-7461313666) record the start of the planning sessions of r1 and r3. They are not authority for the plan's content.

No parent plan applies: the issue body names no `Parent items:`. `haripraghash` applied `ready-for-agent` at 2026-12-06T15:57:37Z (issue events), so docs/agents/factory.md "Item lifecycle" step 2 approval exists. No tool-naming comment exists, so the implementer is Claude Code.

### What already exists (read on `main` at the base commit)

- `infra/scripts/lifecycle/check-offline.sh` lines 113-120 fail a workflow that has a `pull_request`, `pull_request_target` or `merge_group` trigger and either `id-token: write` (workflow or job level) or a step whose `uses` starts with `azure/login@`. Lines 99-103 fail a `parchwell-scenarios` environment job on any trigger but `workflow_dispatch`.
- That script runs in the `Lifecycle verification` job, step "Verify shell, workflows and rendered Kubernetes schemas" (`.github/workflows/dotnet-verification.yml` lines 382-385). `Lifecycle verification` is a required status check (docs/agents/factory-implementation.md "Ruleset", row "Required status checks").
- `infra/scripts/tests/test_tools_offline.py` lines 86-152 test those rules.

The gaps in that existing check, each read from the lines above:

1. It reads only `*.yml` (line 92: `glob('*.yml')`). GitHub also runs `.yaml` workflow files (source S1).
2. It fails `permissions: write-all` (or any string `permissions`) under a forbidden trigger only by an uncaught `AttributeError` at lines 116 and 119, not by a finding; `main()` catches only `ValueError` and `OSError` (lines 143-147). It does not see a `parchwell-sweeper` environment on a pull-request trigger, `Azure/login` written with capitals, a reference to Azure credential secrets, a job that calls a reusable workflow, or a job that runs on the private-network runner `${{ vars.PARCHWELL_RUNNER_LABEL }}`.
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
4. `docs/engineering/dotnet-verification.md`: one sentence group added to the `.NET verification` bullet and one sentence to the docs-only paragraph (R11).
5. `infra/scripts/phase/tests/test_workflow.py`: the pinned SHA-256 of `dotnet-verification.yml` and its comment line (R12).

Paths that must not change: `AGENTS.md` (Code Review Rules stay as they are, per decision 7457397807 point 1), `infra/scripts/lifecycle/check-offline.sh`, `infra/scripts/tests/test_tools_offline.py`, every other file under `.github/workflows/`, every file under `docs/operations/workflows/`, `scripts/gate-route.py` and its tests, and the `main-protection` ruleset.

Size: estimate, about 830 changed lines in 5 files (script about 280, tests about 530, workflow 17, documentation 2 lines, hash test 2 lines). Basis: pull request #796 at head `8a1bafd9a13e1b59c8bc00b17903c27de54d1554` (script 239 lines, tests 369 lines, from the pull request's file list), plus about 40 script lines and about 160 test lines for R13 and its tests, estimated by this session on 2026-12-06. Size is reported, not enforced.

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
| `runs-on:parchwell-runner` | a job's `runs-on` has a string, as R13 reads it, that contains `${{` and matches `vars\s*(\.\s*|\[\s*['"])parchwell_runner_label\b` without case |
| `runs-on:expression` | a job's `runs-on` has a string that contains `${{` and does not match that expression |
| `runs-on:mapping` | a job's `runs-on` is a mapping (the `group` or `labels` form) |
| `runs-on:label` | a job's `runs-on` has a string without `${{` that is not exactly, with case, one of the hosted labels below |
| `runs-on:missing` | a job has neither `runs-on` nor `uses` |

Below, M1 means the three environment markers, M2 `id-token:write`, M3 `azure/login`, M4 `secrets:azure`, M5 the `reusable:` markers and M6 the five `runs-on:` markers.

A job's environment name is its `environment` value when that is a string, or the `name` value when `environment` is a mapping.

The environments `parchwell-scenarios` and `parchwell-sweeper` are the two environments used by the workflows on `main` that log in to Azure (`git grep -n 'environment:' .github/workflows` at the base commit; for example `.github/workflows/sweeper.yml` line 18 and its `azure/login` step at line 89). `parchwell-wait-timer-test` (`.github/workflows/wait-timer-test.yml` lines 9 and 21) has no Azure login and is not a marker.

Hosted labels. These 20 labels, exactly, are the accepted GitHub-hosted runner labels: `ubuntu-slim`, `ubuntu-latest`, `ubuntu-24.04`, `ubuntu-22.04`, `ubuntu-26.04`, `windows-latest`, `windows-2025`, `windows-2025-vs2026`, `windows-2022`, `ubuntu-24.04-arm`, `ubuntu-22.04-arm`, `ubuntu-26.04-arm`, `windows-11-arm`, `windows-11-vs2026-arm`, `macos-15-intel`, `macos-26-intel`, `macos-latest`, `macos-15`, `macos-26`, `xcode-27`. They are the "Workflow label" column of the table "Standard GitHub-hosted runners for public repositories" (source S9), read 2026-12-06. The script holds them as one literal set; adding or removing a label is a change to this contract.

The private-network runner. Eight workflows on `main` run their jobs on `${{ vars.PARCHWELL_RUNNER_LABEL }}` (`git grep -l PARCHWELL_RUNNER_LABEL .github/workflows` at the base commit: `archive-smoke.yml`, `b10-abrupt-trial.yml`, `c06-static-smoke.yml`, `c18-attribution-extract.yml`, `c18-stop-smoke.yml`, `cluster-smoke.yml`, `scenario.yml`, `sweeper.yml`). That variable's value is a repository setting and is not in the repository. The marker matches the selector, not the value.

## Requirements

R1. File set. WHEN the check runs, THEN it reads every regular file at any depth under `<root>/.github/workflows` whose name, compared without case, ends in `.yml` or `.yaml`, in ascending order of the relative path string. Other files are not read and not counted.

R2. Parsing. WHEN a selected file is read, THEN it is parsed with PyYAML 6.0.3 `yaml.BaseLoader`, so `on` stays the string key `on` and no value is converted to a boolean or number. WHEN any of these holds, THEN the file yields exactly one `unreadable` finding and no other finding: the text is not valid YAML; a mapping has a duplicate key; any mapping has the key `<<`; the document is not a mapping; it has no `on` key; `on` is not a string, a list of strings or a mapping; `jobs` is missing or not a mapping; a job is not a mapping; a job's `steps` is present and not a list of mappings; a job's `environment` is present and is neither a string nor a mapping with a string `name`; a `permissions` value is neither a string nor a mapping; a job's `uses` is present and not a string; a job's `runs-on` is present and is not a string, a non-empty list of strings, or a non-empty mapping.

R3. Events. WHEN `on` is a string, THEN the events are that string; a list, its items; a mapping, its keys. Events are compared without case. WHEN the events include `pull_request`, `pull_request_target` or `merge_group`, THEN each of those present is a forbidden event, reported in lower case.

R4. Finding. WHEN a readable file has at least one forbidden event and at least one marker, THEN it yields one `forbidden-trigger` finding per forbidden event. WHEN it has no forbidden event, or no marker, THEN it yields no finding.

R5. Marker list. WHEN markers are reported, THEN each appears once, in this order: environment markers in order of first appearance by job order in the file; `id-token:write`; `azure/login`; `secrets:azure`; the `runs-on:` markers in the fixed order `runs-on:parchwell-runner`, `runs-on:expression`, `runs-on:mapping`, `runs-on:label`, `runs-on:missing`; `reusable:` markers in job order.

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

R11. Documentation. In `docs/engineering/dotnet-verification.md`, in the bullet that starts `` - `.NET verification`, a required check, is an aggregate job. `` (line 185 at the base commit), directly after the sentence ``Its `Test the mutation test runner` step runs the runner's unit tests after `Test the Codex review gate`.``, insert one space and then:

```text
Directly after `Check every test project passed`, and unless the run is cancelled, its `Check Azure workflow triggers` step downloads the PyYAML 6.0.3 wheel, checks it against the SHA-256 written in the step, installs it in a virtual environment under `$RUNNER_TEMP`, and runs `scripts/azure-trigger-gate.py`. That script fails when a workflow under `.github/workflows/` that reaches Azure has a `pull_request`, `pull_request_target` or `merge_group` trigger (AGENTS.md hard safety rule 9); the script defines the markers that make a workflow reach Azure. This step is not a routed gate: it does not run through `scripts/gate-route.py`, and no approval passes a failure. Its `Test the Azure trigger gate` step then runs that script's tests in the same environment.
```

In the same file, in the paragraph that starts `For a docs-only change,` (line 179 at the base commit), directly after the sentence `` `.NET verification` still runs G3, G2, the fast Python gate tests, and its required check reporter; it skips report download, matrix aggregation, pinned tool installation, and the Codex review gate unit tests. ``, insert one space and then:

```text
Its `Check Azure workflow triggers` and `Test the Azure trigger gate` steps also run, and download and install their own pinned PyYAML wheel.
```

R12. Hash pin. In `infra/scripts/phase/tests/test_workflow.py`, class `B10AbruptWorkflowTests`, the `BASE_WORKFLOWS` value for `.github/workflows/dotnet-verification.yml` becomes the SHA-256 of the file's bytes after R10, computed with `sha256sum`, and the comment line that lists authorized changes ends `..., and the docs skip gate of issue #785, and the Azure trigger gate of issue #683.` No other value of that dictionary changes.

R13. Runner markers. WHEN a job has `runs-on`, THEN the strings it is read from are: the value itself when it is a string; each item when it is a list. Each such string yields `runs-on:parchwell-runner` or `runs-on:expression` when it contains `${{`, as the marker table sets, and otherwise `runs-on:label` when it is not exactly, with case, one of the 20 hosted labels. A string that is exactly a hosted label yields no marker. WHEN `runs-on` is a mapping, THEN the job yields `runs-on:mapping` and its keys and values are not read further. WHEN a job has neither `runs-on` nor `uses`, THEN it yields `runs-on:missing`. WHEN a job has `uses`, THEN a `runs-on` on the same job is still read under this rule. Strings are not trimmed or otherwise normalised before the comparison.

## Invariants and safety rules

- No workflow trigger changes (AGENTS.md hard safety rule 8). `infra/scripts/lifecycle/check-offline.sh` line 89 pins the triggers of `dotnet-verification.yml`; they stay as they are.
- The new steps get no `env`, no `GH_TOKEN` and no `secrets` reference. The job's permissions (`contents`, `issues`, `pull-requests`, all `read`) do not change.
- No Python code outside `/scripts/` runs in the job before the new step. The steps before it are checkout and the `scripts/` steps G3, G2 and `scripts/check-dotnet-matrix.py`, plus the artifact download, which runs no repository code.
- The script never imports, executes or builds a file it reads, and makes no network call.
- The existing gate order rules hold: `scripts/tests/test_gate_route.py` rules R1 to R6 (method `violations`, lines 314-353), `scripts/tests/test_check_verifier_tests.py` test `test_t50_workflow_wiring` (lines 625-640), `scripts/tests/test_mutation_gate_inputs.py` `test_t17_step_text_and_placement` (from line 569), `scripts/tests/test_run_mutation_tests.py` `test_workflow_runs_runner_unit_tests` (lines 232-241), and `scripts/tests/test_docs_skip_gate.py` `test_t14_workflow_contract_wiring` (lines 251-308). R10's position after `Check every test project passed` keeps each of them true.
- AGENTS.md "Code Review Rules" keeps its rule-9 bullet.

### Standing fixture rule (plan-pr skill, "Plan rules" 2)

When an existing test's fixture is rejected by a new check of this plan, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it. The cold review and Codex review check each listed change. Model: [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2. No existing fixture outside `scripts/tests/test_azure_trigger_gate.py` is expected to be rejected: the new script reads only `.github/workflows/`. R12 is a planned change to a pinned value, not a fixture change. The rule also covers the fixtures of that test file as pull request #796 has them: a fixture of T2 to T29 that R13 newly marks or R2 newly rejects is changed under (a), for example by giving a job `runs-on: ubuntu-24.04`, and each such change is listed.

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
| T30 private-network runner | R13, M6 | `on: pull_request`, `W` with job `run`'s `runs-on` replaced; subcases: `'${{ vars.PARCHWELL_RUNNER_LABEL }}'` (the reproduction of review comment 4817645877); `'${{vars.parchwell_runner_label}}'`; `"${{ vars['PARCHWELL_RUNNER_LABEL'] }}"`; `['${{ vars.PARCHWELL_RUNNER_LABEL }}']` | each exit 1; stderr exactly `L(a.yml, pull_request, runs-on:parchwell-runner)` |
| T31 other expressions | R13, M6 | as T30 with `runs-on` subcases `'${{ matrix.os }}'`; `'${{ vars.PARCHWELL_RUNNER_LABEL_2 }}'`; `'${{ inputs.runner }}'` | each `L(a.yml, pull_request, runs-on:expression)` |
| T32 mapping | R13, M6 | as T30 with `runs-on` subcases `{group: build-runners}`; `{labels: ubuntu-24.04}`; `{group: g, labels: [ubuntu-24.04]}` | each `L(a.yml, pull_request, runs-on:mapping)` |
| T33 unknown labels | R13, M6 | as T30 with `runs-on` subcases `self-hosted`; `Ubuntu-24.04`; `ubuntu-20.04`; `[ubuntu-24.04, gpu]`; `'ubuntu-24.04 '` | each `L(a.yml, pull_request, runs-on:label)` |
| T34 hosted labels pass | R13 boundary | as T30 with one subcase per hosted label as a scalar `runs-on` (20 subcases), plus `[ubuntu-24.04]` and `[ubuntu-latest, ubuntu-latest]` | each exit 0, pass line with `1` |
| T35 missing runner | R13, M6 | `on: pull_request`, job `run` with only `steps: [{run: 'true'}]` | `L(a.yml, pull_request, runs-on:missing)` |
| T36 runner marker order | R5, R13 | `on: pull_request`, jobs in this order: `a` with `runs-on: self-hosted`, `b` with no `runs-on` and no `uses`, `c` with `runs-on: {group: g}`, `d` with `runs-on: '${{ matrix.os }}'`, `e` with `runs-on: '${{ vars.PARCHWELL_RUNNER_LABEL }}'`, `f` with `runs-on: [self-hosted, linux]`, each with `steps: [{run: 'true'}]` | stderr exactly `L(a.yml, pull_request, runs-on:parchwell-runner,runs-on:expression,runs-on:mapping,runs-on:label,runs-on:missing)` |
| T37 runner in a called workflow | R6, R13 | `a.yml`: `on: pull_request`, job `call: {uses: ./.github/workflows/b.yml}`; `b.yml`: `on: workflow_call`, `W` with `runs-on: '${{ vars.PARCHWELL_RUNNER_LABEL }}'` | exit 1; stderr exactly `L(a.yml, pull_request, reusable:./.github/workflows/b.yml)` |
| T38 private runner without forbidden trigger passes | R4 boundary, R13 | `on: {workflow_dispatch: {}, schedule: [{cron: '0 0 * * *'}]}`, `W` with `runs-on: '${{ vars.PARCHWELL_RUNNER_LABEL }}'` | exit 0, pass line with `1` |
| T39 unreadable runner | R2, R13 | `on: pull_request`, `W` with `runs-on` subcases `[]`; `[[a]]`; `[{a: b}]`; `{}` | each: exit 1; stdout empty; stderr one line that starts with `azure-trigger-gate: unreadable: .github/workflows/a.yml: ` and has a non-empty reason |

In T30 to T39, `W` keeps its `steps` and only the named key changes; `L(...)` is as defined above. In T26 the stderr order follows R8 because `.github/workflows/a.yml` sorts before `.github/workflows/b.yml`. In T23, ascending order of the path string puts `A.YML` before `b.yaml` because upper-case letters sort first.

The test file needs PyYAML 6.0.3 only through the script it runs; the test file itself may import PyYAML to build fixtures.

## Deployment assumptions

One assumption waits for a decision by Hari (assumption 3 below). Two runtime facts were checked against recorded output, and the pull request's own hosted run checks them again, because R10's step runs on that pull request. R10 is unchanged in r3, and the r2 build of it has already run green on the hosted runner: [run 47671649454](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/47671649454) (`pull_request`, head `8a1bafd9a13e1b59c8bc00b17903c27de54d1554`), job 146155280888 `.NET verification`, steps `Check Azure workflow triggers` and `Test the Azure trigger gate` both `success`, and job 146151967380 `Lifecycle verification`, step `Verify shell, workflows and rendered Kubernetes schemas` (actionlint with shellcheck on that file) `success`. Taken on a fresh hosted runner, idle.

1. The `ubuntu-24.04` hosted runner's `python3` is CPython 3.12 and can create a virtual environment with pip. Evidence: the `Lifecycle verification` job asserts `sys.version_info[:2] == (3, 12)` (`.github/workflows/dotnet-verification.yml` line 350) and runs `install-tools.sh`, which runs `python -m venv` and `pip install --no-index --no-deps <wheel>` (`infra/scripts/lifecycle/install-tools.sh` lines 126-128). That job passed in [run 47646832872](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/47646832872) on `main` at the r2 base commit `794e56a72235f6517e01a6fcefc827fd9e6d853e` (job 146073601479, conclusion `success`), and in run 47671649454 above. Taken on a fresh hosted runner, idle.
2. The runner can download the pinned wheel URL from `files.pythonhosted.org`. Evidence: the same job downloads the same URL and checks the same SHA-256 (`install-tools.sh` lines 31-32 and 125), in the same run. Taken on a fresh connection, idle.
3. The private-network runner that `PARCHWELL_RUNNER_LABEL` selects carries none of the 20 hosted labels, so a job that asks for one of them does not run on it. R13 relies on this when it gives a hosted label no marker. Evidence: none. The runner's labels are a live setting; nothing in the repository registers them (plan check 7461503492, finding 1), no test covers them, and the sources read do not say how GitHub routes a job when a self-hosted runner carries a label equal to a hosted label. Listed under "Open questions for Hari" until Hari accepts the risk by name or confirms the labels. Taken: not taken.

If PyPI is unreachable, the required check fails closed; it never passes without running the script.

Dry run by the r2 planning session on 2026-12-06, in a scratch worktree of the r2 base commit with the R10 block inserted: the download and `sha256sum --check` passed (`...whl: OK`); `pip install` then refused the wheel with "is not a supported wheel on this platform", because the sandbox Python is 3.13.18. So a runner whose `python3` is not 3.12 fails the step; it does not skip the check. In the same worktree, `test_gate_route.py`, `test_check_verifier_tests.py`, `test_run_mutation_tests.py` and `test_t17` of `test_mutation_gate_inputs.py` passed with the block inserted. shellcheck was not installed in the sandbox, so actionlint's shellcheck pass is left to the hosted `Lifecycle verification` run.

Limits of the runner markers, stated for Hari and not deployment assumptions of a test:

- A runner label is configurable on a self-hosted runner (S10: "You may pass in the `--no-default-labels` flag to prevent the `self-hosted` label from being applied"). The check treats the 20 hosted labels as GitHub-hosted; that is deployment assumption 3.
- GitHub adds and retires hosted labels. A workflow that uses a label added after 2026-12-06 and has a forbidden trigger fails the check until the list is updated; the list changes only through a pull request to `/scripts/`, which is a Hari-only path. A retired label stays accepted, which is harmless because GitHub then does not run the job on it.

## Plan-check questions (docs/agents/factory.md "Item lifecycle" step 1)

(a) Work that scales with a number unknown at planning time: the check's work scales with the number of workflow files, 17 at the base commit (`git ls-tree -r --name-only origin/main .github/workflows | wc -l`, by script), and with the depth of reusable calls, bounded by the loop rule of R6. No cap is needed. Implementation has no runtime-sized step.

(b) Stricter than a parent plan: there is no parent plan. Against the issue body, which suggests the `parchwell-scenarios` environment or `azure/login` as markers, the plan adds `parchwell-sweeper`, `environment:expression`, `id-token:write`, `secrets:azure`, `reusable:` and the `runs-on:` markers, and fails unreadable files. Reason: rule 9 is a safety rule, so the check fails closed on any form it cannot rule out. Against decision 7461309014 point 2, the plan is stricter in two places: `runs-on:mapping` marks every `group` or `labels` mapping, also one with only hosted labels, and `runs-on:missing` marks a job with no runner. Each can only add findings. No workflow on `main` with a forbidden trigger uses either form: `docs-advisory.yml` runs its one job on `ubuntu-latest`, and every job of `dotnet-verification.yml` runs on `ubuntu-24.04` (a `BaseLoader` read of every workflow at the base commit, by script).

(c) Dependencies outside `main` and the pull request: the PyYAML 6.0.3 wheel and the hosted runner, settled by recorded output under "Deployment assumptions". GitHub's own parsing of workflow YAML is not reproduced exactly; the plan errs toward failing (R2), and the sources show where it relies on GitHub behaviour.

(d) Routes, at the base commit `e34c3494dcbe39161a61c0dae24fb7153b0af0f6`:

1. Required check `.NET verification` (aggregate job). It must run the new steps and pass. `.github/workflows/dotnet-verification.yml` lines 234-313 hold the job; R10 adds to it between line 280 (end of `Check every test project passed`, lines 273-280) and line 281 (`Test the verifier test gate`). Within it, `scripts/tests/test_gate_route.py` (run at line 290) checks R1 to R6 of the gate order; R10's block contains no `scripts/gate-route.py`, lies after the last gate step and after the two steps R6 of that test pins (`AGGREGATE_STEPS`, line 289, checked in lines 343-352), so those rules still hold. `scripts/tests/test_check_verifier_tests.py` `test_t50_workflow_wiring` (lines 625-640) needs only that `Test the verifier test gate` comes after `Check every test project passed` and before `Test the aggregate checker`; R10 inserts between the first two and keeps that order. `scripts/tests/test_run_mutation_tests.py` lines 232-241 need `Test the mutation test runner` directly after `Test the Codex review gate`; R10 inserts elsewhere. `scripts/tests/test_docs_skip_gate.py` `test_t14_workflow_contract_wiring` (lines 251-308, run at line 292) pins the job order, the `if` conditions of `Download verification reports`, `Check every test project passed`, `Install pinned offline tools` and `Test the Codex review gate`, the step that follows `Test the gate routing`, `Test the Codex review gate`, `Test the mutation test runner` and `Require passing scope gate`, the text before `jobs:` and the `codex-review-gate` job; R10 changes none of these. On a docs-only change the R10 steps still run (`if: ${{ !cancelled() }}`), and R11 documents that. Pull request #796 already passed this route with the R10 block (run 47671649454).
2. Required check `Lifecycle verification`. It runs `infra/scripts/lifecycle/check-offline.sh` (line 385), which pins the triggers of `dotnet-verification.yml` (line 89, unchanged) and runs `actionlint` on it (lines 174-183), which runs shellcheck on `run` blocks when shellcheck is on `PATH` (it is installed by line 152's check). R10's shell passed it in run 47671649454 job 146151967380; T29 does not run actionlint, so the hosted run is the evidence. It also runs `infra/scripts/tests` discovery (line 377), which reaches `infra/scripts/phase/tests/test_workflow.py` through `infra/scripts/tests/test_phase_bridge.py`; that file pins the SHA-256 of `dotnet-verification.yml` (line 873). R12 changes that pin, so the route accepts the change.
3. Required check `Codex review gate` (lines 390-408). It reads review state only; the change does not affect it.
4. The merge queue runs the same checks on `merge_group` (lines 7-8); the new step runs there too and passes on the merged tree, as on the pull request.
5. `scripts/tests/test_codex_review_gate.py` `WorkflowContractTests` (lines 1210-1234) pins the triggers and the `codex-review-gate` job only; R10 changes neither.
6. `docs-advisory.yml` runs `npm run check:docs` on pull requests; it is advisory, not required.

## Acceptance commands

Each command runs on the implementation branch.

1. `python3 -I scripts/azure-trigger-gate.py` with PyYAML 6.0.3 importable. Evidence: exit 0 and `azure-trigger-gate: pass: 17 workflow files checked` (17 at the base commit; the count is the number of `.yml` and `.yaml` files then present).
2. `python3 -I -m unittest discover -s scripts/tests -p test_azure_trigger_gate.py -v`. Evidence: T1 to T39 pass, no skips.
3. `python3 -I -m unittest discover -s scripts/tests -p test_gate_route.py -v`, `python3 -I -m unittest discover -s scripts/tests -p test_check_verifier_tests.py -v`, `python3 -I -m unittest discover -s scripts/tests -p test_mutation_gate_inputs.py -v`, `python3 -I -m unittest discover -s scripts/tests -p test_run_mutation_tests.py -v`, `python3 -I -m unittest discover -s scripts/tests -p test_docs_skip_gate.py -v`. Evidence: all pass.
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
- S9. GitHub Docs, "GitHub-hosted runners reference", table "Standard GitHub-hosted runners for public repositories", column "Workflow label". https://docs.github.com/en/actions/reference/runners/github-hosted-runners, read 2026-12-06: this session fetched the page with `curl` and extracted the table rows by script, giving the 20 labels under "Hosted labels"; a web-fetch subagent's reading of the same page gave the same 20.
- S10. GitHub Docs, "Workflow syntax for GitHub Actions", section `jobs.<job_id>.runs-on`, read 2026-12-06 the same way: "You can provide `runs-on` as: A single string; A single variable containing a string; An array of strings, variables containing strings, or a combination of both; A `key: value` pair using the `group` or `labels` keys"; "If you specify an array of strings or variables, your workflow will execute on any runner that matches all of the specified `runs-on` values"; "Runner groups can only have larger runners or self-hosted runners as members"; and, under "Choosing self-hosted runners", "When setting up a self-hosted runner, by default we will include the label `self-hosted`. You may pass in the `--no-default-labels` flag to prevent the `self-hosted` label from being applied." The page read does not state that `runs-on` is required; `runs-on:missing` marks a job without it, which can only add findings. GitHub's self-hosted labels page states "Labels are case-insensitive." (https://docs.github.com/en/actions/how-tos/manage-runners/self-hosted-runners/apply-labels, read 2026-12-06 by plan check 7461503492, not re-read by this session); R13 compares with case, so `Ubuntu-24.04` gets a `runs-on:label` finding (T33), which can only add findings.
- Environment name case: not stated on https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments (read 2026-12-06). M1 compares without case, which can only add findings.

GitHub pages were read through a web-fetch subagent; its quotes were short and verbatim. Microsoft Learn pages were read with the Microsoft Learn documentation tool. No Kafka, librdkafka or Confluent.Kafka behaviour is relied on.

Prototype evidence: a 50-line scratch version of R1 to R6, run by the r2 planning session at `794e56a72235f6517e01a6fcefc827fd9e6d853e`, read 17 files and found markers in the 8 workflows that log in to Azure and in none of `docs-advisory.yml` and `dotnet-verification.yml`, the only two with a forbidden trigger. The prototype is not committed.

## Deferred work

1. Remove the duplicate rule-9 code from `infra/scripts/lifecycle/check-offline.sh` lines 113-120. Optional; not on the verdict path. Deferral is permitted because keeping the existing check can only add failures; it never removes a failure of the new check. Responsible: a later item if Hari wants it. No gate blocked.
2. A separately named required status check for this script. Optional; it changes visibility, not enforcement, and needs Hari's ruleset edit. Responsible: Hari's decision. No gate blocked.
3. Listing this check as a gate in docs/agents/factory-implementation.md "Merge autonomy". Optional; no class admission needs it. Responsible: a later governance item. No gate blocked.
4. The issue body's "Claim to check" about docs/agents/factory.md "Escalation". Excluded by decision 7457397807 point 3. Not on this plan's path.
5. Reading the live value of `PARCHWELL_RUNNER_LABEL` and the runner group's repository and fork settings. Optional; not on the verdict path. Codex's finding states that exploitation depends on those live settings, which are not in the repository. R13 marks the selector whatever its value, so the check does not depend on them. Responsible: Hari, if he wants the live settings confirmed. No gate blocked.

## Open questions for Hari

1. Deployment assumption 3. Does Hari accept by name the risk that the private-network runner may carry a label equal to one of the 20 hosted labels, so that a job on that label with a forbidden trigger is not marked? Options: (a) accept it by name in the `## Approval` of this revision, for example "I accept the risk that the private-network runner may carry a label equal to one of the 20 hosted labels; a job on that label is not marked"; (b) confirm the runner's live labels first, which is Deferred work item 5 done before approval. The plan's text, requirements and tests are the same under either answer.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope of this plan. That includes any change to the marker table, the output lines, the R10 block or the R11 text, and any finding that a workflow on `main` fails the check.
