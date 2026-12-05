# Sizing rows contract-grade plan

Revision: 2. Base commit: `d9eb130adbf77bfe148db44f2c90eabf465e0871` (`main` when this plan was written, 2026-12-05).

This plan moves the shard rows of the C5 sizing diagnostic out of the workflow file and into a rows file in the source commit that a dispatch measures. After it merges, a new sizing campaign changes no file under `.github/workflows/`. No gate in `c5_runtime.py` relies on the workflow pinning its rows; one documented step does, and section 2 says how the plan keeps it.

The plan covers one pull request, named `sizing-rows`.

## 1. What changed

Revision 2 applies [plan check 7437825831](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/731#issuecomment-7437825831) of revision 1 (commit `059952521cae4dcdddbd58ef5a53dabf96984299`):

- Blocking finding 1 (`apply in revision`): section 2's first bullet and section 10 (d) route 3 now name "Lifecycle verification", which lints every workflow; section 9 gains acceptance command 7; section 13 cites the two lifecycle scripts. Route 3 also records the lint run on the assembled workflow text: actionlint 1.7.12 with shellcheck 0.11.0, exit 0, no output.
- The two P2 findings marked `apply in implementation` are applied here instead: a third replacement in section 4.4 Edit 2 (the runbook's "default source" sentence), and tests T3h, T4d and T12c in section 7.
- The note on line numbers: `local-shard`'s shard check is cited at lines 4136-4137.
- Section 8's DA3 basis and output-size remark cite the check's verbatim quotes of the workflow-syntax page.

None of these is design-changing under docs/agents/factory.md "Item lifecycle" step 1: they correct route evidence and sources, add an acceptance command that runs a lint the required check already runs, add test cases in the plan's own new test file without changing any check or failure name, and reword one runbook sentence in a file already in scope. No protocol sequence, gate, policy value, verdict rule, safety property, external contract or scope changes, and no open question is added, removed or answered. Blocking findings 2 and 3 are open questions Q1 and Q2 for Hari.

## 2. Goal and authority

Goal: the acceptance list of issue #731. The workflow `verifier-c5-sizing.yml` reads its shard rows and their target hashes from a file in the dispatched source commit. It keeps `workflow_dispatch` as its only trigger, `contents: read`, and its `refs/heads/main` guard. Its copy under `docs/operations/workflows/` changes byte for byte with it. The workflow stays with Hari (class H2 of docs/agents/factory-implementation.md "Merge autonomy", line 85 at the base commit).

Authority, in creation order:

1. The issue body of #731 (author `haripraghash-bot`, `updated_at` read 2026-12-05). It records the acceptance above and "Paths: Hari-only; Hari merges."
2. [Decision 7437570057](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/731#issuecomment-7437570057): Hari's "yes lift deferred and start both"; this issue is planned now. It carries `Confirmation: thumbs-up required`; `scripts/decision-log.py --issue 731` reported Hari's thumbs-up and exited 0. It links [#687 decision 7404348154](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7404348154) (one change at a time) and [#691 decision 7436093639](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/691#issuecomment-7436093639) (a precedent for the confirmation line) as context; neither sets a requirement for this plan.

The issue has no parent plan and no approved item plan. Its body cites the merge-autonomy plan of #696 (`items/696/plan-merge-autonomy.md` at `7c0e96b8985c1f4aa62c7719d07c1fd6395f6e80`, section 5, C5 item 4) as where the issue text came from. That plan sets no rule for this one beyond the issue text.

### The check the issue asks for: does any gate rely on the workflow pinning the rows?

Read at the base commit (`c5_runtime.py`, `c5_workflow.py`, `docs/operations/verifier-c5-sizing.md`, `docs/operations/verifier-mutation.md`, and every test that reads a workflow file):

- No check reads the rows of `verifier-c5-sizing.yml` or its copy. `infra/scripts/lifecycle/check-offline.sh`, run by the required check "Lifecycle verification", reads the workflow only for its triggers, `queue`, environments and Azure identity (`check_workflows`, lines 92-120) and lints it with `actionlint` (lines 174-181); neither reads a shard row or the source pin. `git grep -n "c5-sizing"` finds only the workflow, its copy, and prose in `docs/operations/verifier-c5-sizing.md` (lines 3, 17, 37, 41) and `docs/operations/verifier-mutation.md`. The only workflow paths `c5_runtime.py` names are `WORKFLOW` and `COMPANION_WORKFLOW` (lines 328-329), the main and companion mutation workflows.
- An admitted sizing receipt is bound by the checker's own pins, written after the run: `C04_S` (`c5_runtime.py` line 2970), `C04_RECEIPTS` (lines 2971-3021) and the inventory digest checked in `consumer_receipt_inventory` (line 2766). `consumer_timing_linked` (lines 2791-2822) requires the receipt's `source_commit` to equal the pin and its canonical digest to equal the pinned digest. Target bytes are read from the git tree at the pinned source (line 928). The checker never reads the run, its `workflow_sha` or the workflow file.
- `local-shard` checks that the shard is in `workflow.SHARDS` (lines 4136-4137) and that the checkout is clean and committed (lines 4149-4151). It compares the commit and target with no external pin.
- One documented step relies on the workflow file: `docs/operations/verifier-c5-sizing.md` line 3, "After the protected workflow change merges, the control session verifies the pinned source and the 50 matrix rows, checks for an existing run and dispatches once on `main` if needed." Hari's merge of the workflow was the reviewed statement of which commit and which rows a dispatch may measure.

So no gate in `c5_runtime.py` relies on the workflow pinning the rows. The plan keeps the documented step: R12 moves the control session's verification to before the dispatch, against the rows file at `source_sha`. What it does not keep is Hari's merge as a review of each campaign's source and rows before the run. Open question Q1 asks Hari to accept that.

A target hash read from the same commit as the target is circular: it shows only that the rows file matches its own targets. The plan keeps the hash check for that purpose (a stale rows file after a re-cut fails), and states it in the runbook (R12).

## 3. Scope

One pull request, `sizing-rows`.

Files allowed to change:

- `.github/workflows/verifier-c5-sizing.yml`
- `docs/operations/workflows/verifier-c5-sizing.yml.txt`
- `docs/operations/verifier-c5-sizing.md`
- `tests/Parchwell.Verifier.Tests/Mutation/c5_sizing_rows.py` (new)
- `tests/Parchwell.Verifier.Tests/Mutation/test_c5_sizing_rows.py` (new)

Paths that must not change: every other path, and in particular `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py`, `tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py`, `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, every other file under `.github/workflows/`, `docs/agents/`, `AGENTS.md`, `CLAUDE.md`, `scripts/`.

The pull request adds no rows file on `main`. A campaign adds `tests/Parchwell.Verifier.Tests/Mutation/c5-sizing-rows.json` on its own source branch.

Why the validator lives under `tests/Parchwell.Verifier.Tests/Mutation/` and not under `scripts/`: `.github/workflows/dotnet-verification.yml` line 149 runs every `test_c5_*.py` in that folder, so its test runs in the required check with no change to another workflow. A test under `scripts/tests/` runs only when named in that workflow (lines 134 and 136), which would add a second workflow change. The validator is not a gate on any result: receipts are admitted only through the checker's pins above.

Size, an estimate dated 2026-12-05 under AGENTS.md hard safety rule 11, based on the base-commit workflow (253 lines, of which 150 are the 50 three-line matrix rows: `grep -c "          - shard:"` gives 50) and on the requirements below: about 200 changed lines in the workflow and 200 in its copy, about 110 lines of validator, about 300 lines of tests and about 15 lines of runbook; 5 files. Size is reported, not enforced.

## 4. External contracts

### 4.1 Rows file

Path in the source commit: `tests/Parchwell.Verifier.Tests/Mutation/c5-sizing-rows.json`. Format, UTF-8 JSON:

```json
{"rows": [{"shard": "consumer-judgement-p1", "target": "VerifyRun/Consumer/Judgement/ConsumerJudgement.cs", "target_sha256": "a050f2bf4a3f5bd2b12451d3ca3aa4e4a0e263d3b005eb4c947b8c868653fab9"}]}
```

- The top level is an object with exactly one key, `rows`.
- `rows` is an array of 1 to 256 row objects. 256 is GitHub's limit: "A job matrix can generate a maximum of 256 jobs per workflow run" ([Actions limits](https://docs.github.com/en/actions/reference/limits), read 2026-12-05).
- Each row has exactly the keys `shard`, `target` and `target_sha256`, each a string.
- `shard` is a physical shard name of `SHARDS` in the source commit's `tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py` (base commit line 318), and `target` equals `SHARDS[shard]`: a path relative to `src/Parchwell.Verifier/`.
- `target_sha256` is 64 lowercase hexadecimal characters, the SHA-256 of the target file's bytes in that commit.

### 4.2 Validator CLI

Command: `python3 -I tests/Parchwell.Verifier.Tests/Mutation/c5_sizing_rows.py --source <directory>`, where `<directory>` is the root of a checkout of the source commit. `--source` is the only argument and is required.

On success: exit 0; stdout is exactly one line, `matrix=` followed by `{"include":[...]}` in compact JSON (separators `,` and `:`, no spaces), one object per row in file order, each with keys in the order `shard`, `target`, `target_sha256`; stderr is empty.

On failure: exit 1; stdout is empty; stderr is exactly one line, `c5 sizing rows: <failure name>`. Failure names, in the order checked (the first that applies is reported):

1. `sizing rows missing`: the rows file does not exist as a regular file.
2. `sizing rows malformed`: not UTF-8, not valid JSON, a duplicate key at any level, a non-finite number, a top level that is not an object with exactly the key `rows`, or `rows` not an array.
3. `sizing rows count`: `rows` has fewer than 1 or more than 256 entries.
4. `sizing shards unavailable`: `SHARDS` could not be read from the source (see R4).

Then, for each row in file order, the first that applies:

5. `sizing row malformed`: the row is not an object with exactly the keys `shard`, `target`, `target_sha256`, each a string.
6. `sizing row shard invalid`: `shard` does not match `^[a-z0-9]+(?:-[a-z0-9]+)*$`.
7. `sizing row shard duplicate`: an earlier row has the same `shard`.
8. `sizing row unknown shard`: `shard` is not a key of `SHARDS`.
9. `sizing row target mismatch`: `target` differs from `SHARDS[shard]`.
10. `sizing row target invalid`: `target` is empty, starts with `/`, has an empty, `.` or `..` path segment, or contains a character outside `A-Z a-z 0-9 _ . / -`.
11. `sizing row hash invalid`: `target_sha256` does not match `^[0-9a-f]{64}$`.
12. `sizing row target missing`: `src/Parchwell.Verifier/<target>` under the source directory is not a regular file.
13. `sizing row target hash mismatch`: the SHA-256 of that file differs from `target_sha256`.

### 4.3 Workflow

The new workflow, in full except for the unchanged steps named below. Lines 1 to 200 at the base commit are replaced by this text:

```yaml
name: C5 hosted timing diagnostic

on:
  workflow_dispatch:
    inputs:
      source_sha:
        description: Full lowercase commit SHA whose tests/Parchwell.Verifier.Tests/Mutation/c5-sizing-rows.json lists the selections
        required: true
        type: string

permissions:
  contents: read

jobs:
  rows:
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-24.04
    timeout-minutes: 10
    outputs:
      matrix: ${{ steps.rows.outputs.matrix }}
    env:
      SOURCE_SHA: ${{ inputs.source_sha }}
    steps:
      - name: Validate dispatch
        shell: bash
        run: |
          set -euo pipefail
          [[ "$GITHUB_REF" == refs/heads/main ]]
          [[ "$SOURCE_SHA" =~ ^[0-9a-f]{40}$ ]]
      - name: Check out row validator
        uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1
        with:
          ref: ${{ github.sha }}
          path: gate
          persist-credentials: false
      - name: Check out sizing source
        uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1
        with:
          ref: ${{ inputs.source_sha }}
          path: source
          fetch-depth: 0
          persist-credentials: false
      - name: Verify source is on a branch of this repository
        shell: bash
        run: |
          set -euo pipefail
          [[ "$(git -C source rev-parse HEAD)" == "$SOURCE_SHA" ]]
          git -C source fetch --no-tags --quiet origin '+refs/heads/*:refs/remotes/origin/*'
          if [[ -z "$(git -C source branch --remotes --contains "$SOURCE_SHA")" ]]; then
            printf 'source commit is not on a branch of this repository\n' >&2
            exit 1
          fi
      - name: Build matrix from sizing rows
        id: rows
        shell: bash
        run: |
          set -euo pipefail
          python3 -I gate/tests/Parchwell.Verifier.Tests/Mutation/c5_sizing_rows.py --source source >> "$GITHUB_OUTPUT"

  diagnostic:
    needs: rows
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-24.04
    timeout-minutes: 50
    strategy:
      fail-fast: false
      matrix: ${{ fromJSON(needs.rows.outputs.matrix) }}
    env:
      SOURCE_SHA: ${{ inputs.source_sha }}
      SHARD: ${{ matrix.shard }}
      TARGET: ${{ matrix.target }}
      TARGET_SHA256: ${{ matrix.target_sha256 }}
    steps:
      - name: Initialize evidence and validate dispatch
        shell: bash
        run: |
          set -euo pipefail
          DIAGNOSTIC_DIR="$RUNNER_TEMP/c5-sizing"
          printf 'DIAGNOSTIC_DIR=%s\n' "$DIAGNOSTIC_DIR" >> "$GITHUB_ENV"
          mkdir -p "$DIAGNOSTIC_DIR"
          printf 'incomplete\n' > "$DIAGNOSTIC_DIR/status.txt"
          {
            printf 'purpose=diagnostic; not acceptance or qualification\n'
            printf 'workflow_sha=%s\nworkflow_ref=%s\nsource_sha=%s\n' "$GITHUB_SHA" "$GITHUB_REF" "$SOURCE_SHA"
            printf 'run_id=%s\nrun_attempt=%s\nshard=%s\n' "$GITHUB_RUN_ID" "$GITHUB_RUN_ATTEMPT" "$SHARD"
            printf 'runner_os=%s\nrunner_arch=%s\nimage_os=%s\nimage_version=%s\n' "$RUNNER_OS" "$RUNNER_ARCH" "${ImageOS:-unknown}" "${ImageVersion:-unknown}"
            uname -a
            lscpu
            for file in /sys/fs/cgroup/cpu.max /sys/fs/cgroup/cpu/cpu.cfs_quota_us /sys/fs/cgroup/cpu/cpu.cfs_period_us; do
              if [[ -r "$file" ]]; then printf '%s: ' "$file"; cat "$file"; fi
            done
          } > "$DIAGNOSTIC_DIR/metadata.txt"
          [[ "$GITHUB_REF" == refs/heads/main ]]
```

Lines 201 to 253 at the base commit (from `      - name: Check out diagnostic source` to the end) stay byte for byte. The only removed checks are the input default (line 10) and `[[ "$SOURCE_SHA" == e3f04e8e386767e98c721e24de95dd0b0d52088b ]]` (line 200); "Verify source identity" (lines 206-211) still checks the commit and the target hash in each shard job.

The source of this text, the GitHub Actions behaviour it relies on:

- A matrix from a previous job's output: the documented pattern is a job output set through `$GITHUB_OUTPUT` and `matrix: ${{ fromJSON(needs.job1.outputs.matrix) }}`, with a JSON value beginning `{"include":[...]}` ([expressions](https://docs.github.com/en/actions/reference/workflows-and-actions/expressions), "fromJSON", read 2026-12-05; [run job variations](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/run-job-variations), "Using an output to define two matrices", read 2026-12-05). Neither page states that `fail-fast: false` applies to a matrix built this way: deployment assumption DA1.
- `fetch-depth: 0`: "Number of commits to fetch. 0 indicates all history for all branches and tags." ([actions/checkout README at the pinned commit](https://github.com/actions/checkout/blob/3d3c42e5aac5ba805825da76410c181273ba90b1/README.md), read 2026-12-05). The README does not state that this creates `refs/remotes/origin/*`, so the step fetches the branch refs itself; whether that anonymous fetch succeeds in the job is deployment assumption DA2.
- `path`: "Relative path under $GITHUB_WORKSPACE to place the repository" (same README).

Tool used for these sources: a web-fetch subagent reading the pages above on 2026-12-05. No Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour is involved (plan rule 1).

### 4.4 Runbook text

`docs/operations/verifier-c5-sizing.md`, two edits.

Edit 1: insert after line 1 (`# C5 hosted timing diagnostic`) and its following blank line, before the paragraph that starts `` `verifier-c5-sizing.yml` measures the 50 ``:

```markdown
## How a campaign is defined

Since issue 731, a sizing campaign is defined by a file in the source commit it measures, not by the workflow. The dispatch input `source_sha` names that commit and has no default. The commit holds `tests/Parchwell.Verifier.Tests/Mutation/c5-sizing-rows.json`, which lists the selections to measure, 1 to 256 rows: `{"rows": [{"shard": "<physical shard>", "target": "<path under src/Parchwell.Verifier/>", "target_sha256": "<64 lowercase hex>"}]}`. Each shard must be in `SHARDS` of that commit's `c5_workflow.py`, with that target.

A first job, `rows`, refuses a source commit that no branch of this repository contains. It checks the rows with `tests/Parchwell.Verifier.Tests/Mutation/c5_sizing_rows.py` taken from the workflow's own `main` commit, not from the source commit, and builds the matrix from them. Each shard job then checks out the source commit, checks its SHA and the SHA-256 of its target, and measures the selection.

The target hashes come from the same commit as the targets. They show only that the rows file matches its own targets, for example that it was updated after a re-cut; they do not show which commit may be measured. Before a dispatch, the control session of the campaign's issue checks that an approved plan or decision of that issue authorizes the campaign, reads `c5-sizing-rows.json` at `source_sha`, and records `source_sha` and the number of rows in a `## Control action` comment on that issue, then the run link after the dispatch. A receipt counts only when `c5_runtime.py` pins its source commit and receipt digest, as before (`C04_S` and `C04_RECEIPTS` for issue 651).

## Current campaign
```

Edit 2: in the paragraph that starts `` `verifier-c5-sizing.yml` measures the 50 ``, replace the sentence

`After the protected workflow change merges, the control session verifies the pinned source and the 50 matrix rows, checks for an existing run and dispatches once on `main` if needed.`

with

`Under the workflow of that time, which pinned the source and the 50 matrix rows, the control session verified them after the protected workflow change merged, checked for an existing run and dispatched once on `main` if needed.`

and, in the paragraph that starts `The workflow checks the source commit and the SHA-256 of each target before it runs the selection.`, replace that first sentence with

`Each shard job checks the source commit and the SHA-256 of its target before it runs the selection.`

and, in the paragraph that starts `` `verifier-c5-sizing.yml` measures the 50 ``, replace

`The default source is `e3f04e8e386767e98c721e24de95dd0b0d52088b`, the commit of`

with

`The source was `e3f04e8e386767e98c721e24de95dd0b0d52088b`, the commit of`

No other line of the runbook changes.

## 5. Requirements

R1. WHEN the workflow file and its copy are compared THEN they are byte-identical (AGENTS.md hard safety rule 8).

R2. WHEN the workflow is read THEN its only trigger is `workflow_dispatch` with the single input `source_sha` (required, string, no default), its only permission is `contents: read`, and both jobs carry `if: github.ref == 'refs/heads/main'`; the text of section 4.3 is used, and lines 201 to 253 of the base commit stay byte for byte.

R3. WHEN the workflow is read THEN it contains no shard row and no 40-character hexadecimal string other than the commit pins of `uses: actions/...` lines.

R4. WHEN the validator reads `SHARDS` THEN it runs a child process `python3 -I` that adds `<source>/tests/Parchwell.Verifier.Tests/Mutation` to `sys.path`, imports `c5_workflow`, and prints `SHARDS` as JSON; the validator never imports source code in its own process. WHEN the module is missing, the import fails, the child exits non-zero, or `SHARDS` is not a JSON object whose keys and values are all strings THEN the failure is `sizing shards unavailable`.

R5. WHEN the rows file and source satisfy section 4.1 THEN the validator succeeds with the output of section 4.2.

R6. WHEN any condition of section 4.2 items 1 to 13 holds THEN the validator fails with that failure name and output, in the order of section 4.2, and the file-level checks 1 to 3 run before `SHARDS` is read (check 4).

R7. WHEN the rows job runs THEN the validator is taken from the `gate` checkout of `${{ github.sha }}`, never from the source checkout.

R8. WHEN `source_sha` is not 40 lowercase hexadecimal characters, or the dispatch ref is not `refs/heads/main` THEN the rows job fails in "Validate dispatch" and no shard job runs.

R9. WHEN no branch of this repository contains `source_sha` THEN the rows job fails with the stderr line `source commit is not on a branch of this repository` and no shard job runs.

R10. WHEN the validator fails THEN the rows job fails and no shard job runs (DA3).

R11. WHEN the rows job succeeds THEN one shard job runs per row, each with the env values `SOURCE_SHA`, `SHARD`, `TARGET`, `TARGET_SHA256` and the steps of base-commit lines 180 to 199 and 201 to 253, minus the removed check of line 200 (DA1).

R12. WHEN the runbook is read THEN it carries the text of section 4.4 exactly.

## 6. Invariants and safety rules

- Hard safety rule 8: the workflow keeps `workflow_dispatch` as its only trigger and its copy changes byte for byte. It uses no environment, so the dispatch rules for `parchwell-scenarios` do not apply. Agents dispatch it only against `main`.
- Hard safety rules 3 and 9: no Azure credential, no secret, no `pull_request`, `pull_request_target` or `merge_group` trigger.
- Hard safety rule 12: R9 keeps the property the removed source pin gave, that the workflow runs only code that an account with push access put on a branch here. A commit reachable only from a fork pull request ref is refused.
- Every action pin, runner label, timeout (10 and 50 minutes, 2690 and 2650 seconds), artifact name and one-day retention is unchanged, apart from the new `rows` job's 10-minute limit.
- Verdict integrity: no expected outcome, verdict, `results/` file, checker pin or qualification file changes.

## 7. Test map

All tests are in `tests/Parchwell.Verifier.Tests/Mutation/test_c5_sizing_rows.py`, run by `.github/workflows/dotnet-verification.yml` line 149. Validator tests run the CLI as a subprocess (`sys.executable -I <validator> --source <tmp>`) and assert exit code, exact stdout and exact stderr.

Fixture F, a temporary directory:

- `tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py` with the text `SHARDS = {'alpha-p1': 'A/Alpha.cs', 'alpha-p2': 'A/Alpha.cs', 'beta-crossing': 'B/Beta.cs'}` and a newline.
- `src/Parchwell.Verifier/A/Alpha.cs` with bytes `class Alpha {}\n`, SHA-256 `5a234229c5d8fbc9bc29e25613d164ff492a29d159d06728832afc89b8122355`.
- `src/Parchwell.Verifier/B/Beta.cs` with bytes `class Beta {}\n`, SHA-256 `5c6507633b305423831e46f1598240d5f71a6f4bbbf89eac173c7412c5155aa9`.
- `tests/Parchwell.Verifier.Tests/Mutation/c5-sizing-rows.json`: rows `alpha-p2` (target `A/Alpha.cs`, Alpha's hash), then `beta-crossing` (target `B/Beta.cs`, Beta's hash).

The SHA-256 values were computed by script (`hashlib.sha256`) on 2026-12-05; a third value, `559e13b58d6de5b4b81928c67b1b3e6fbe77b91daed639f04f3262531617c834`, is the SHA-256 of `class Alpha { }\n`.

| Req | Test | Input (changes to F) | Expected |
|---|---|---|---|
| R5 | T1 valid | F | exit 0; stdout `matrix={"include":[{"shard":"alpha-p2","target":"A/Alpha.cs","target_sha256":"5a234229c5d8fbc9bc29e25613d164ff492a29d159d06728832afc89b8122355"},{"shard":"beta-crossing","target":"B/Beta.cs","target_sha256":"5c6507633b305423831e46f1598240d5f71a6f4bbbf89eac173c7412c5155aa9"}]}` and a newline; stderr empty |
| R6 item 1 | T2 missing | rows file deleted | exit 1; stdout empty; stderr `c5 sizing rows: sizing rows missing` and a newline |
| R6 item 2 | T3a syntax | rows file `{"rows": [}` | `sizing rows malformed` |
| R6 item 2 | T3b duplicate key | `{"rows": [<alpha-p2 row>], "rows": [<alpha-p2 row>]}` | `sizing rows malformed` |
| R6 item 2 | T3c extra key | F's object plus `"note": "x"` | `sizing rows malformed` |
| R6 item 2 | T3d top-level array | `[<alpha-p2 row>]` | `sizing rows malformed` |
| R6 item 2 | T3e rows not array | `{"rows": {}}` | `sizing rows malformed` |
| R6 item 2 | T3f not UTF-8 | bytes `{"rows": ["\xff"]}` | `sizing rows malformed` |
| R6 item 2 | T3g non-finite | `{"rows": [NaN]}` | `sizing rows malformed` |
| R6 item 2 | T3h duplicate key in a row | first row written as `{"shard": "alpha-p2", "shard": "alpha-p2", "target": "A/Alpha.cs", "target_sha256": "5a234229c5d8fbc9bc29e25613d164ff492a29d159d06728832afc89b8122355"}` | `sizing rows malformed` |
| R6 item 3 | T4a empty | `{"rows": []}` | `sizing rows count` |
| R6 item 3 | T4d one row, boundary | `{"rows": [<alpha-p2 row>]}` | exit 0; stdout `matrix={"include":[{"shard":"alpha-p2","target":"A/Alpha.cs","target_sha256":"5a234229c5d8fbc9bc29e25613d164ff492a29d159d06728832afc89b8122355"}]}` and a newline; stderr empty |
| R6 item 3 | T4b 256 rows, boundary | `c5_workflow.py` defines `SHARDS = {f'gamma-p{i}': 'A/Alpha.cs' for i in range(1, 258)}`; 256 rows `gamma-p1` to `gamma-p256`, each with Alpha's hash | exit 0; the decoded `include` has 256 entries, first `gamma-p1`, last `gamma-p256` |
| R6 item 3 | T4c 257 rows | as T4b with 257 rows, `gamma-p1` to `gamma-p257` | `sizing rows count` |
| R4 | T5a no module | `c5_workflow.py` deleted | `sizing shards unavailable` |
| R4 | T5b import fails | `c5_workflow.py` text `raise RuntimeError('x')` | `sizing shards unavailable` |
| R4 | T5c non-string value | `SHARDS = {'alpha-p1': 1}` | `sizing shards unavailable` |
| R4 | T5d not a mapping | `SHARDS = ['alpha-p1']` | `sizing shards unavailable` |
| R6 item 5 | T6a missing key | first row without `target_sha256` | `sizing row malformed` |
| R6 item 5 | T6b extra key | first row plus `"note": "x"` | `sizing row malformed` |
| R6 item 5 | T6c non-string | first row `"shard": 1` | `sizing row malformed` |
| R6 item 5 | T6d not an object | first row `"alpha-p2"` | `sizing row malformed` |
| R6 item 6 | T7a uppercase | first row shard `Alpha-p2` | `sizing row shard invalid` |
| R6 item 6 | T7b empty segment | first row shard `alpha--p2` | `sizing row shard invalid` |
| R6 item 6 | T7c trailing space | first row shard `alpha-p2 ` | `sizing row shard invalid` |
| R6 item 7 | T8 duplicate | rows `alpha-p2`, `alpha-p2` (both valid) | `sizing row shard duplicate` |
| R6 item 8 | T9 unknown | first row shard `alpha-p3` | `sizing row unknown shard` |
| R6 item 9 | T10 target mismatch | first row `alpha-p2` with target `B/Beta.cs` and Beta's hash | `sizing row target mismatch` |
| R6 item 10 | T11a parent segment | `SHARDS` adds `'delta-p1': '../escape.cs'`; one row `delta-p1`, target `../escape.cs`, Alpha's hash | `sizing row target invalid` |
| R6 item 10 | T11b absolute | as T11a with `'/etc/x.cs'` | `sizing row target invalid` |
| R6 item 10 | T11c character | as T11a with `'A/Al pha.cs'` | `sizing row target invalid` |
| R6 item 11 | T12a uppercase hash | first row hash `5A234229C5D8FBC9BC29E25613D164FF492A29D159D06728832AFC89B8122355` | `sizing row hash invalid` |
| R6 item 11 | T12b 63 characters | first row hash Alpha's hash without its last character | `sizing row hash invalid` |
| R6 item 11 | T12c 65 characters | first row hash `5a234229c5d8fbc9bc29e25613d164ff492a29d159d06728832afc89b81223550` (Alpha's hash followed by `0`) | `sizing row hash invalid` |
| R6 item 12 | T13 target missing | `src/Parchwell.Verifier/B/Beta.cs` deleted | `sizing row target missing` |
| R6 item 13 | T14 hash mismatch | first row hash `559e13b58d6de5b4b81928c67b1b3e6fbe77b91daed639f04f3262531617c834` | `sizing row target hash mismatch` |
| R6 order | T15a row order | rows: `alpha-p3` (unknown), then a row without `target` | `sizing row unknown shard` |
| R6 order | T15b file before shards | `{"rows": []}` and `c5_workflow.py` deleted | `sizing rows count` |
| R6 order | T15c missing before shards | rows file and `c5_workflow.py` both deleted | `sizing rows missing` |
| R1 | T16 copy | repository files | bytes of `.github/workflows/verifier-c5-sizing.yml` equal bytes of `docs/operations/workflows/verifier-c5-sizing.yml.txt` |
| R2 | T17 trigger | the copy | the lines from `on:` up to the next empty line are exactly: `on:`, `  workflow_dispatch:`, `    inputs:`, `      source_sha:`, `        description: Full lowercase commit SHA whose tests/Parchwell.Verifier.Tests/Mutation/c5-sizing-rows.json lists the selections`, `        required: true`, `        type: string` |
| R2 | T18 permissions | the copy | contains `permissions:\n  contents: read\n\njobs:\n`; `permissions:` occurs once |
| R2, R8 | T19 guards | the copy | `    if: github.ref == 'refs/heads/main'` occurs exactly 2 times; `          [[ "$GITHUB_REF" == refs/heads/main ]]` occurs exactly 2 times; `          [[ "$SOURCE_SHA" =~ ^[0-9a-f]{40}$ ]]` occurs once |
| R3 | T20 no pins | the copy | no line matches `^\s+- shard:`; every match of `[0-9a-f]{40}` is on a line that starts with `        uses: actions/` |
| R7 | T21 validator source | the copy | `          python3 -I gate/tests/Parchwell.Verifier.Tests/Mutation/c5_sizing_rows.py --source source >> "$GITHUB_OUTPUT"` occurs once; `          ref: ${{ github.sha }}` occurs once |
| R9 | T22 branch check | the copy | `            printf 'source commit is not on a branch of this repository\n' >&2` occurs once |
| R11 | T23 matrix | the copy | `      matrix: ${{ fromJSON(needs.rows.outputs.matrix) }}` occurs once; `    needs: rows` occurs once |
| R2, R11 | T24 unchanged tail | the copy and the base commit | the copy's text from `      - name: Check out diagnostic source` to the end equals lines 201 to 253 of the workflow at `d9eb130adbf77bfe148db44f2c90eabf465e0871`, held in the test as a literal |
| R12 | none | runbook prose | checked by the cold review against section 4.4; no test |

R8, R9 and R10 are tested only as text (T19, T22) and by DA1 to DA3: a workflow run cannot be started offline.

Standing fixture rule (plan rule 2): this plan adds checks only in new files, so no existing test's fixture should be rejected. If one is, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what this plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it, and the cold review and Codex review check each listed change ([#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2).

## 8. Deployment assumptions

None of these has an offline test: a `workflow_dispatch` workflow runs only from `main` (AGENTS.md hard safety rule 8), so the first evidence is the first dispatch after merge. No live evidence was taken; there is no connection or load involved (plan rule 3). Each is listed under "Open questions for Hari" until a decision or approval accepts it by name.

- DA1. A matrix built with `fromJSON` from the `rows` job's output, with `fail-fast: false`, starts one job per `include` entry, sets `matrix.shard`, `matrix.target` and `matrix.target_sha256`, and does not cancel the other jobs when one fails. Basis: the fromJSON matrix example on the expressions page; `fail-fast` with such a matrix is not stated on the pages read.
- DA2. In the `rows` job, after `actions/checkout` with `persist-credentials: false`, `git -C source fetch --no-tags --quiet origin '+refs/heads/*:refs/remotes/origin/*'` succeeds without credentials, because the repository is public, and `git branch --remotes --contains` then lists each branch that contains `source_sha`.
- DA3. When the `rows` job fails, the `diagnostic` job that `needs` it does not run. Basis, inferred from two documented statements quoted in [plan check 7437825831](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/731#issuecomment-7437825831): the workflow-syntax page, under `jobs.<job_id>.needs`, "If a job fails or is skipped, all jobs that need it are skipped" "unless the jobs use a conditional expression that causes the job to continue"; the expressions page, "A default status check of `success()` is applied unless you include one of these functions." The `diagnostic` job's condition holds no status function.

The job output is at most 256 rows of about 200 bytes, about 51 KB, an estimate dated 2026-12-05 from the row format in section 4.1. The workflow-syntax page states "Outputs can be a maximum of 1 MB per job" (quoted in the same check).

## 9. Acceptance commands

Run in the implementing session's workspace, on the pull request head:

1. `python3 -m unittest discover -s tests/Parchwell.Verifier.Tests/Mutation -p 'test_c5_sizing_rows.py' -v`: every test of section 7 passes.
2. `cmp .github/workflows/verifier-c5-sizing.yml docs/operations/workflows/verifier-c5-sizing.yml.txt`: exit 0.
3. `git diff --name-only d9eb130adbf77bfe148db44f2c90eabf465e0871 HEAD` (or the merge base with `origin/main` if `main` has moved): exactly the five files of section 3.
4. `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base "$(git merge-base origin/main HEAD)" --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`: status `not_applicable` (route 2 below).
5. `npm run check:docs`: each warning fixed or explained under docs/agents/pull-requests.md rule 8.
6. The required checks ".NET verification" and "Lifecycle verification" pass on the pull request.
7. With the pinned tools installed by `bash infra/scripts/lifecycle/install-tools.sh "$RUNNER_TEMP/tools" ci` (or any directory outside the repository) and that directory on `PATH`: `actionlint .github/workflows/verifier-c5-sizing.yml`: exit 0 and no output.

## 10. Plan-check questions

(a) Effort that scales with a number unknown at planning time: none. The rows file has at most 256 rows by contract (R6 item 3), and the pull request dispatches no workflow.

(b) Stricter than the parent: there is no parent plan. Against the issue body, the plan adds R9 (the branch check), the validator's checks R4 to R6, and the workflow text tests T16 to T24. R9 is added because removing the source pin would otherwise let a dispatch run code from any commit GitHub serves, including a fork pull request's commit; the pin gave that protection before (section 6, hard safety rule 12).

(c) Tests that depend on code, data or behaviour neither on `main` nor in the pull request: none of the tests. The validator tests use fixture F only. The real sizing source `e3f04e8e386767e98c721e24de95dd0b0d52088b` has no rows file and is not used. The live behaviour is DA1 to DA3.

(d) Routes the plan depends on, read at `d9eb130adbf77bfe148db44f2c90eabf465e0871`:

1. ".NET verification", unit tests: `.github/workflows/dotnet-verification.yml` line 149 runs `python3 -m unittest discover -s tests/Parchwell.Verifier.Tests/Mutation -p 'test_c5_*.py' -v`, which picks up `test_c5_sizing_rows.py`. It accepts the change when the tests pass (acceptance command 1).
2. ".NET verification", C5 qualification: lines 150-154 run `c5_runtime.py check`, with `--base` on a pull request. In `check` (`c5_runtime.py` lines 3647-3660), with a base, the result is `not_applicable` unless `input_maps` differ, `RUNNER` or a key of `CAMPAIGN_LIMITS` changed (line 330: `WORKFLOW` and `COMPANION_WORKFLOW`, the mutation workflows), or the qualification file changed. `input_maps` (lines 568-604) selects named files and, under project roots, only `.cs`, `.csproj`, `.props`, `.targets` and `.resx` files, so the two new `.py` files, the sizing workflow and the runbook do not enter it. On `merge_group` there is no base, and the check validates the head; its inputs equal `main`'s, so it returns what it returns on `main`. The projection export bound `MAX_FILES = 4096` (`c5_projection.py` line 18) is not reached: `git ls-files | wc -l` gives 1415 at the base commit.
3. "Lifecycle verification": `.github/workflows/dotnet-verification.yml` lines 215-217 run `infra/scripts/lifecycle/check-offline.sh`. Its `check_workflows` (lines 92-120) reads every `.github/workflows/*.yml`; `verifier-c5-sizing.yml` has no entry in `expected_triggers` (lines 73-91), and the new text has no `queue`, no `environment`, no `pull_request`, `pull_request_target` or `merge_group` trigger and no duplicate key, so it accepts. Lines 174-181 run `actionlint` 1.7.12 with shellcheck 0.11.0 (`infra/scripts/lifecycle/install-tools.sh` lines 24-25) on the workflow. Run in the planning session on 2026-12-05: the text of section 4.3 followed by base lines 201-253 (146 lines, SHA-256 `aa129965557ed06d3a21bfc118e47b011e32fc1e2613ffba7d7d2d61fc3ca291`), linted by actionlint 1.7.12 and shellcheck 0.11.0 downloaded from the URLs in `install-tools.sh` lines 24-25 and matched to their SHA-256 values there, gave exit 0 and no output; the same command reported SC2086 on a probe copy with an unquoted variable, which shows shellcheck ran. Acceptance command 7 repeats the lint on the pull request's file. No other step reads the changed paths (`git grep -n "c5-sizing"` at the base commit finds no script or test). "Terraform verification" reads only `infra` and `tests/terraform` (`dotnet-verification.yml` lines 259-286).
4. The next sizing campaign, a later step the goal depends on: the workflow itself (DA1 to DA3), and admission of its receipts, which stays with the checker's pins (`C04_S` pattern, `c5_runtime.py` lines 2970-3029) and changes in that campaign's own pull request.

## 11. Deferred work

- D1. First live use. Execution permitted only after merge. Responsible: the control session of the next issue whose approved plan or decision authorizes a sizing campaign, under section 4.4. Prerequisites: that campaign's source branch holds `c5-sizing-rows.json`. Completion evidence: the run's `rows` job succeeds and the run has one `diagnostic` job per row, which settles DA1 and DA2; DA3 is settled only by a failing `rows` job and stays an accepted assumption until one occurs. Workload bound: the campaign's own approved cap on runs; exhaustion action: as that plan states. Not on the verdict path of this item; it blocks only that campaign's receipts.
- D2. A re-run at the C04 source `e3f04e8e386767e98c721e24de95dd0b0d52088b` is no longer possible: that commit has no rows file. No re-run is pending; the C04 receipts are pinned (`C04_RECEIPTS`, `c5_runtime.py` lines 2971-3021). Any future measurement uses a new source commit with a rows file. No gate blocked.

## 12. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract (section 4), a requirement (section 5) or the scope (section 3), including when a route of section 10 (d) rejects the change.

## 13. Sources

- Issue #731 body; [decision 7437570057](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/731#issuecomment-7437570057).
- At `d9eb130adbf77bfe148db44f2c90eabf465e0871`: `.github/workflows/verifier-c5-sizing.yml` (lines 1-253), `.github/workflows/dotnet-verification.yml` (lines 134-154), `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` (lines 328-330, 568-604, 928, 2766, 2791-2822, 2970-3029, 3618-3670, 4135-4151), `tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py` (lines 311-318), `tests/Parchwell.Verifier.Tests/Mutation/c5_projection.py` (line 18), `docs/operations/verifier-c5-sizing.md`, `docs/agents/factory-implementation.md` "Merge autonomy" (line 85), `infra/scripts/lifecycle/check-offline.sh` (lines 72-127, 152-183), `infra/scripts/lifecycle/install-tools.sh` (lines 24-25).
- `items/696/plan-merge-autonomy.md` at `7c0e96b8985c1f4aa62c7719d07c1fd6395f6e80`, section 5, C5 item 4.
- [GitHub Actions limits](https://docs.github.com/en/actions/reference/limits); [expressions, fromJSON](https://docs.github.com/en/actions/reference/workflows-and-actions/expressions); [run job variations](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/run-job-variations); [workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax) (read through a summary in this session; the passages relied on are quoted verbatim in plan check 7437825831); [actions/checkout README at 3d3c42e5aac5ba805825da76410c181273ba90b1](https://github.com/actions/checkout/blob/3d3c42e5aac5ba805825da76410c181273ba90b1/README.md). All read 2026-12-05.

## 14. Open questions for Hari

- Q1. Accept that Hari's merge of the workflow no longer reviews each campaign's source commit and rows before the run. What replaces it: the control session's check against the campaign's approved plan or decision and its `## Control action` record before the dispatch (section 4.4), the rows validator and branch check in the workflow (R4 to R9), and, as before, the checker's pins in a pull request Hari merges before any receipt counts. This is the effect the issue asks for; the plan does not decide it because it removes a review that the runbook relied on (section 2). Recommendation: accept.
- Q2. Accept deployment assumptions DA1, DA2 and DA3 (section 8) by name, until the first dispatch after merge settles them (D1).
