# Issue 839: repository-settings contract-grade plan

This plan moves the repository name and the two GitHub account names out of seven factory scripts and into one settings file, `scripts/repository.json`. Every one of those scripts stops with an error when the file is missing or malformed, before it reads GitHub. In this repository the scripts behave as they do now.

Revision: r1
Base commit: `ecd01f43d2854034a8e6cf0ceefdab0f06ebefab` (`main`, 2026-12-25)
Plan branch: `claude/839-plan`
Pull request name: `repository-settings` (one pull request, no split)
Planning model: `claude-opus-5-6` (CLAUDE.md "Model bindings", Plan drafting row)

Terms. The settings file is `scripts/repository.json`. The loader is the new script that reads and checks it. The owner account is the GitHub login of the person whose decisions and approvals count (here `haripraghash`). The agent account is the login that agent sessions post as (here `haripraghash-bot`).

## Goal and authority

Authorities, in creation order:

1. The body of [issue 839](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/839). It has neither an `Outcome` nor an `Acceptance criteria` heading, so all of it is context.
2. [#843 decision 7543374486](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/843#issuecomment-7543374486) point 2, which parked the issue. The next decision links it and changes that point for the first step only.
3. [Decision 8072141851](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/839#issuecomment-8072141851), which allows the first step, sets its content (points 1 and 2), keeps the rest parked (point 3) and requires Hari's approval of this plan (point 4).

Outcome read from the issue: the seven factory scripts that decision 8072141851 lists take the repository name, the owner account and the agent account from one settings file that each repository supplies. When a setting is missing, a script stops with an error and never falls back to this repository's name or accounts. Nothing else of the issue is delivered.

When this plan was written the issue had no `ready-for-agent` label and no tool-naming comment. Hari asked for the plan in the session chat on 2026-12-25. Implementation still needs the label and Hari's `## Approval`.

## Scope

Files allowed to change:

| File | Change |
|---|---|
| `scripts/repository.json` | New settings file (C1). |
| `scripts/repository-settings.py` | New loader (C2). |
| `scripts/decision-log.py` | Repository, owner and agent accounts from the loader; repository name escaped in the comment URL pattern (C3). |
| `scripts/issue-context.py` | Repository and owner account from the loader. |
| `scripts/factory-baseline.py` | Default of `--repo`, owner and agent accounts from the loader. |
| `scripts/record-cold-review.py` | Default of `--repo` from the loader. |
| `scripts/cleanup-wip-branches.py` | Repository from the loader. |
| `scripts/project-claude-cloud-close.py` | Repository from the loader. |
| `scripts/analyze-claude-local-usage.py` | Repository URL built from the loader's repository. |
| `scripts/tests/test_repository_settings.py` | New tests (test map). |
| `.github/workflows/dotnet-verification.yml` | One step added to the job `dotnet-verification` (C4). Nothing else. |
| `infra/scripts/phase/tests/test_workflow.py` | In `B10AbruptWorkflowTests`, the `BASE_WORKFLOWS` value for that workflow and the comment above the dictionary (C5). Nothing else. |
| `docs/operations/factory-braintrust.md` | One sentence (C6). Nothing else. |
| `docs/adr/review-map.md` | Two rows (C7). Nothing else. |

Paths that must not change: every existing test other than `test_workflow.py`, `AGENTS.md`, `CLAUDE.md`, `docs/agents/`, `.github/workflows/cleanup-wip-branches.yml`, `results/`, `scenarios/`, and every file not in the table. `docs/agents/factory.md` "Decision log" names the two accounts and stays correct for this repository.

Not in scope, because decision 8072141851 names only the repository name and the account names of the factory scripts:

- `scripts/gate-route.py:83` holds Hari's numeric GitHub user ID, which is not an account name. It decides who may approve past a merge gate.
- `scripts/cleanup-wip-branches.py` holds this repository's ruleset ID and reviewed ruleset timestamp. Elsewhere they make the script refuse to delete anything.
- `scripts/project-claude-cloud-close.py:27` holds a telemetry environment name, and `scripts/factory-baseline.py` a default cutoff commit.
- `infra/scripts/phase/c18_attribution_extract.py:25` and `scripts/verification/ValidateKafkaDocumentation.cs:71` serve this repository's scenarios and Kafka documents, not the factory.

## External contracts

### C1. The settings file

`scripts/repository.json`, UTF-8 JSON, one object with exactly these keys:

```json
{
  "repository": "collaborationwithothers/eventhubs-kafka-dotnet",
  "owner_login": "haripraghash",
  "agent_login": "haripraghash-bot"
}
```

It is under `/scripts/`, so it is a Hari-only path like the constants it replaces (`.github/CODEOWNERS:13`).

### C2. The loader

`scripts/repository-settings.py`, Python 3.12 standard library only, no network, no environment variables, no arguments. It reads `repository.json` from its own folder, never from the working directory. It must load under `python3 -I`, which leaves the script's folder off the import path.

It applies these checks in order. The first that fails decides the reason:

| # | Check | Reason |
|---|---|---|
| 1 | The file exists | `file is missing` |
| 2 | The file can be read as UTF-8 text | `file cannot be read` |
| 3 | The text is JSON | `file is not valid JSON` |
| 4 | The value is an object with exactly the three keys | `expected exactly the keys agent_login, owner_login, repository` |
| 5 | `repository` is a string that in full matches `[A-Za-z0-9._-]+/[A-Za-z0-9._-]+`, and neither part is `.` or `..` | `repository must be OWNER/NAME` |
| 6 | `owner_login` is a string that in full matches `[a-z0-9_-]+(\[bot\])?` | `owner_login must be a lowercase GitHub login` |
| 7 | `agent_login` matches the same pattern | `agent_login must be a lowercase GitHub login` |

Logins are lowercase in the file because the scripts compare them with a lowercased comment author.

On a failed check it writes one line to standard error and the process exits 2 with empty standard output:

```text
repository-settings: error: scripts/repository.json: <reason>
```

### C3. The seven scripts

Each script loads the settings before it parses arguments, runs git, calls `gh` or opens a connection. A failed check therefore ends every one of them, `--help` included, with exit 2 and the C2 line. No script holds a fallback value. `--repo` on `factory-baseline.py` and `record-cold-review.py` still overrides the repository name, but does not remove the need for the settings file.

`decision-log.py` puts the repository name into a regular expression. It escapes the name, so that `.` in a name matches only `.`.

With the C1 file, output, exit codes and options of the seven scripts are unchanged.

### C4. The workflow step

Inserted in the job `dotnet-verification` (check name `.NET verification`), directly before the step `Test the mutation gate input check`, with no `if`, `env` or `continue-on-error` key:

```yaml
      - name: Test the repository settings
        run: python3 -I -m unittest discover -s scripts/tests -p test_repository_settings.py -v
```

### C5. The pinned workflow hash

The `BASE_WORKFLOWS` value becomes the SHA-256 of the final workflow bytes. With C4 applied to the base commit it is:

```text
773ae0a16d3c8dbba5a1c68e8740599b3334b1a1904ae74ad6df97f3319ae404
```

In the comment above the dictionary, the ending `, and the K03-producer workflow admission of issue #982.` becomes `, and the K03-producer workflow admission of issue #982, and the repository settings tests of issue #839.`

### C6. The operator sentence

In `docs/operations/factory-braintrust.md`, in the paragraph that starts "It prints one aggregate JSON packet and never row content.", this sentence is inserted directly after the sentence that lists the exit codes:

```text
When `scripts/repository.json` is missing or malformed, it prints no packet, writes one error line to standard error and exits 2.
```

### C7. The review map rows

Added to the table of `docs/adr/review-map.md` that holds the `scripts/` rows. ADR-023 bears on them because the settings name the account whose approval of an Azure run counts:

```text
| `scripts/repository.json` | 023 | Names the account that approves Azure runs |
| `scripts/repository-settings.py` | 023 | Reads the account that approves Azure runs |
```

## Requirements

- R1. WHEN the settings file is missing, THEN each of the seven scripts exits 2 with empty standard output and the C2 line with reason `file is missing`, and calls neither `gh` nor git.
- R2. WHEN the settings file fails any of checks 2 to 7, THEN the loader exits 2 with that check's reason.
- R3. WHEN the settings file names another repository, THEN each of the seven scripts uses that name in every place that used this repository's name.
- R4. WHEN the settings file names other accounts, THEN `decision-log.py`, `issue-context.py` and `factory-baseline.py` recognise those accounts and no longer recognise `haripraghash` or `haripraghash-bot`.
- R5. WHEN the seven scripts are read, THEN none holds this repository's name or either account name outside a comment line.
- R6. WHEN the settings file is the C1 file, THEN every existing test of the seven scripts passes with no edit.
- R7. WHEN the configured repository name holds a `.`, THEN `decision-log.py` treats a comment URL that has another character in that place as a URL of a different repository.
- R8. WHEN `.NET verification` runs, THEN it runs the new tests, and a failing test fails the required check.
- R9. WHEN `main` has moved and the workflow or the C5 comment differs from the base commit, THEN the implementer applies C4 to the current workflow, recomputes the C5 hash from the final bytes and appends the C5 clause to the current comment. This is not a change of contract.

## Invariants and safety rules

- Who counts as an approver does not change in this repository: C1 holds the values that `scripts/decision-log.py:14,16`, `scripts/factory-baseline.py:32-33` and `scripts/issue-context.py:300` hold at the base commit.
- The settings file is read from the script's own checkout, as the constants are today. A branch that edits it can mislead only runs of that branch's scripts, which was already true of the constants, and Hari merges any change to it.
- `cleanup-wip-branches.py` deletes branches. It still requires `GITHUB_REPOSITORY` and the origin URL to equal the configured name, and the workflow's own `if` still names this repository, so a wrong name in the settings file stops the run.
- Existing workflow triggers do not change (AGENTS.md hard safety rule 8). The new step has no Azure identity, secret or network use.
- The settings file holds public names only: no secret, token, tenant ID or subscription ID.
- Standing fixture rule: if an existing test's fixture is rejected by a new check, the implementer either (a) changes the fixture so that it passes, keeping every assertion and the boundary the test exercises, or (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what this plan's checks produce. It never removes a case, loosens an assertion or changes a check. The PR implementation notes list each change with the check that forces it. The C5 hash is the only expected value known to change. R6 expects no other edit, so any other needed edit to an existing test falls under the stop rule.
- ASCII punctuation only in every added line.

## Test map

New tests are in `scripts/tests/test_repository_settings.py`. Each copies the `.py` files of `scripts/` into a temporary `scripts` folder, writes the settings file it needs there, and runs the copy with `python3 -I` and a stand-in `gh` that records its calls, except where the row says otherwise. No test uses the network. The other-repository settings are `example-org/other.repo`, `example-owner` and `example-agent`.

| Req | Test | Input | Expected |
|---|---|---|---|
| R1 | `test_missing_file_stops_every_script` | No settings file; each of the seven scripts with `--help` | exit 2; empty standard output; standard error exactly `repository-settings: error: scripts/repository.json: file is missing` and a newline; no `gh` or git call recorded |
| R2 | `test_rejected_settings` | Bytes `ff`; text `{`; `[]`; the C1 object without `agent_login`; the C1 object plus a key `extra` | exit 2 with the reasons of checks 2, 3, 4, 4, 4 |
| R2 | `test_repository_boundaries` | `a/b`; `A.b_c-1/x.y`; then `a`, `a/b/c`, `/b`, `a/`, `a b/c`, `../b`, `a/.`, `a/b` with a trailing newline, and the number `1` | the first two load; each other exits 2 with the reason of check 5 |
| R2 | `test_login_boundaries` | For each login key: `a`, `a-1`, `a_b`, `app[bot]`; then an empty string, `Upper`, `a b`, `a[bot]x`, `a` with a trailing newline, and `null` | the first four load; each other exits 2 with the reason of check 6 or 7 for that key |
| R2 | `test_reads_its_own_folder` | Valid file beside the loader; an invalid `scripts/repository.json` under the working directory | loads |
| R3, R4 | `test_decision_log_uses_settings` | `--issue 7`; comments headed `## Decision` by `example-owner`, `example-agent`, `haripraghash` and `haripraghash-bot`; the first carries `Confirmation: thumbs-up required` and has a later `+1` from `example-owner` | exit 0; exactly two entries, the first two; the line `Confirmation: thumbs-up from example-owner.`; every `gh` route starts `repos/example-org/other.repo/` |
| R7 | `test_decision_log_escapes_the_name` | A decision by `example-owner` that links `https://github.com/example-org/otherXrepo/issues/7#issuecomment-9` | exit 0; no `Linked from comment` line; no route that ends `/comments/9` |
| R3, R4 | `test_issue_context_uses_settings` | `catchup` on an issue with two decisions that ask for a thumbs-up, one with `+1` from `example-owner`, one with `+1` from `haripraghash` | exit 0; report `repository` is `example-org/other.repo`; confirmation status `confirmed` for the first and `unconfirmed` for the second; every route starts `repos/example-org/other.repo/` |
| R3, R4 | `test_factory_baseline_uses_settings` | No `--repo`; one merged pull request with an `APPROVED` review by `example-owner` and one by `haripraghash` | exit 0; report `repository` is `example-org/other.repo`; `hari_pr_approvals` is 1 for that pull request; every route starts `repos/example-org/other.repo/` |
| R3 | `test_repo_option_overrides_settings` | `factory-baseline.py` and `record-cold-review.py` with `--repo example-org/third` | every route starts `repos/example-org/third/` |
| R3 | `test_record_cold_review_uses_settings` | A clean report, no `--repo`, `--dry-run` | every route starts `repos/example-org/other.repo/`; no POST |
| R3 | `test_cleanup_uses_settings` | The copied module's context check, on `refs/heads/main` with origin `https://github.com/example-org/other.repo.git` and `GITHUB_REPOSITORY` `example-org/other.repo`; then with `GITHUB_REPOSITORY` naming this repository | accepted; then refused with `cleanup requires this repository on refs/heads/main` |
| R3 | `test_cloud_close_uses_settings` | A valid synthetic bundle whose launch `repository` is `example-org/other.repo`; then this repository's name | accepted; then exit 3 with `project-claude-cloud-close: incomplete evidence` |
| R3 | `test_local_usage_uses_settings` | Synthetic rows whose repository URL is `https://github.com/example-org/other.repo`; then rows with this repository's URL | rows counted; then exit 3 with reason `no_counted_rows` |
| R5 | `test_scripts_hold_no_identity` | The seven scripts of the checkout, without lines whose first non-space character is `#` | neither `collaborationwithothers/eventhubs-kafka-dotnet` nor `haripraghash` occurs |
| R4, C1 | `test_committed_settings` | The checkout's settings file | equals the C1 object |
| R6 | The existing test files of the seven scripts | Final head, files unedited | all pass |
| R8 | Hosted log of the pull request's `.NET verification` job | Final head | the C4 step name, a `Ran 16 tests` line, job success |
| R8, R9 | `test_workflow.B10AbruptWorkflowTests` | Final workflow | `OK`; before the C5 edit the same class fails on the hash |

The tests of the cleanup, cloud-close and local-usage scripts may import the copied module in the test process, as the existing tests of the cleanup and local-usage scripts do, and may reuse the fixture builders of the existing test files by importing them.

## Deployment assumptions

- A1. The cleanup workflow finds the settings file, because it checks out the whole repository at `github.sha` before it runs the script (`.github/workflows/cleanup-wip-branches.yml:19-26`). No sparse checkout is set. Shown by source.
- A2. Loading a sibling script by path works under `python3 -I` and passes its exit code through. Shown offline on 2026-12-25: in a scratch copy, a loader stub that exits 2 made all seven scripts exit 2 with empty standard output and only its line on standard error.

Nothing deployed changes. No assumption waits for Hari.

## Plan-check questions

- (a) Every step has a fixed size: seven scripts, one loader, 16 tests. No step scales with a number unknown now.
- (b) Stricter than decision 8072141851 in one place: it asks for an error when a setting is missing, and C2 also rejects a malformed or unknown one. A misspelt key or an uppercase login would otherwise act as a wrong setting with no error. The escaping in R7 is needed because the name stops being a fixed value. No outcome is broadened.
- (c) None. Every test uses code in the pull request or fixtures it writes.
- (d) Routes, at the base commit. A scratch clone held C4, the C5 hash and two placeholder files at the new `scripts/` paths. On 2026-12-25, in that clone:
  - `.NET verification`, gate G2 (`scripts/check-verifier-tests.py`), G3 (`scripts/mutation-gate-inputs.py check`), G4 (`scripts/build-file-gate.py check`) and G5 (`scripts/check-tests.py`): each exited 0. G5 judges only `tests/` (`scripts/check-tests.py:71-86`).
  - `.NET verification`, the tests that read the workflow: `test_gate_route.py` (40), `test_docs_skip_gate.py` (14), `test_run_mutation_tests.py` (12), `test_codex_review_gate.py` (180) and `test_check_dotnet_matrix.py` (54) passed. `test_gate_route.py` requires the step after `Test the mutation gate input check` to be `Test the gate routing`; C4 inserts before the first of them, so that holds.
  - `.NET verification`, startup budgets (`scripts/startup-bytes.py check`): passed. No counted file changes.
  - `Lifecycle verification`: runs `infra/scripts/tests`, which holds the cleanup tests and, through discovery, `test_workflow.py` (`.github/workflows/dotnet-verification.yml:418`). C5 changes its pinned value. That test refuses to run on macOS, so this plan did not run it; the hash is computed from the bytes.
  - `Codex review gate`: its conclusion depends on a review, which is not a route.
  - Ruleset: `/scripts/`, `/.github/` and `/docs/` except `docs/operations/` are Hari-only, so Hari merges.
- (e) The loader is the one check. Its key set, patterns and messages are fixed in the loader's code, and its path is fixed relative to that code. The settings file supplies only the judged values. The scripts that then use the values are not checks of the settings file.
- (f) none

## Deferred work

None of these is on a verdict path, and none blocks this pull request. All stay parked under decision 8072141851 point 3 until Hari decides otherwise.

- Moving Hari's numeric user ID out of `scripts/gate-route.py`. Evidence: line 83. It changes a merge gate, so it needs its own decision. Until then, in another repository the gate would accept Hari's approval and nobody else's.
- Detecting a settings file copied unchanged from another repository. The loader cannot see this: a copied C1 file is valid, and the scripts would again read this repository. Decision 8072141851 point 1 makes each repository supply its own file. The issue's third scope item, the adoption instructions, is where that step is written down.
- Splitting the rule documents, separating the tests that need this repository's files, and moving the core to another repository.

## Acceptance commands

On Hari's Mac, or on Linux without the wrapper:

| Command | Evidence |
|---|---|
| `python3 -I -m unittest discover -s scripts/tests -p test_repository_settings.py -v` | `Ran 16 tests`, `OK` |
| The same command for `test_decision_log.py`, `test_issue_context.py`, `test_factory_baseline.py`, `test_record_cold_review.py`, `test_analyze_claude_local_usage.py` and `test_project_claude_cloud_close.py` | `OK` for each |
| `./scripts/mac-checks.sh --python infra/scripts/tests/test_cleanup_wip_branches.py --python infra/scripts/phase/tests/test_workflow.py` | both pass |
| `python3 scripts/decision-log.py --issue 839` on the base commit and on the final head | identical output, exit 0 |
| `npm run check:docs` | no new warning |
| The required checks on the final head | success |

Size, estimate of 2026-12-25 from the scope table: about 450 changed lines in 14 files, most of them tests.

## Sources

- Code at the base commit: the seven scripts, their tests, `.github/workflows/dotnet-verification.yml`, `.github/workflows/cleanup-wip-branches.yml`, `.github/CODEOWNERS`, `infra/scripts/phase/tests/test_workflow.py`, `docs/adr/review-map.md`, `docs/operations/factory-braintrust.md`.
- Python `-I`: "In isolated mode, Python does not prepend the potentially unsafe path `sys._path0` to `sys.path`" ([Python 3.12 command line](https://docs.python.org/3.12/using/cmdline.html#cmdoption-I), read 2026-12-25). The existing scripts already load siblings by path for this reason (`scripts/check-tests.py:29-36`).

No Kafka, Event Hubs or Azure behaviour is relied on.

## Reading list

```reading-list
base ecd01f43d2854034a8e6cf0ceefdab0f06ebefab
change scripts/repository.json
change scripts/repository-settings.py
change scripts/decision-log.py
change scripts/issue-context.py
change scripts/factory-baseline.py
change scripts/record-cold-review.py
change scripts/cleanup-wip-branches.py
change scripts/project-claude-cloud-close.py
change scripts/analyze-claude-local-usage.py
change scripts/tests/test_repository_settings.py
change .github/workflows/dotnet-verification.yml
change infra/scripts/phase/tests/test_workflow.py
change docs/operations/factory-braintrust.md
change docs/adr/review-map.md
section scripts/decision-log.py lines 1-75
section scripts/decision-log.py symbol confirmation
section scripts/issue-context.py lines 18-24
section scripts/issue-context.py symbol confirmation
section scripts/issue-context.py symbol arguments
section scripts/factory-baseline.py lines 22-36
section scripts/factory-baseline.py symbol parse_args
section scripts/record-cold-review.py lines 19-40
section scripts/record-cold-review.py symbol parse_args
section scripts/cleanup-wip-branches.py lines 20-40
section scripts/cleanup-wip-branches.py symbol validate_context
section scripts/project-claude-cloud-close.py lines 15-30
section scripts/project-claude-cloud-close.py lines 200-222
section scripts/analyze-claude-local-usage.py lines 20-30
section scripts/analyze-claude-local-usage.py symbol read_rows
section scripts/gate-route.py lines 80-86
section scripts/check-tests.py lines 26-90
section .github/workflows/dotnet-verification.yml lines 296-345
section .github/workflows/dotnet-verification.yml lines 405-430
section .github/workflows/cleanup-wip-branches.yml lines 1-28
section .github/CODEOWNERS lines 1-19
section infra/scripts/phase/tests/test_workflow.py lines 903-917
section infra/scripts/phase/c18_attribution_extract.py lines 20-28
section scripts/verification/ValidateKafkaDocumentation.cs lines 64-76
section docs/operations/factory-braintrust.md lines 84-92
section docs/adr/review-map.md lines 140-162
section docs/agents/factory.md heading Decision log
section scripts/check-verifier-tests.py lines 1-40
section scripts/mutation-gate-inputs.py lines 1-90
section scripts/build-file-gate.py lines 1-60
section scripts/startup-bytes.py lines 1-40
section infra/scripts/tests/test_cleanup_wip_branches.py lines 15-45
section infra/scripts/tests/test_phase_bridge.py lines 1-9
section AGENTS.md heading GOVERNANCE (approved by Hari; agents may propose changes in a pull request, which only Hari merges)
section CLAUDE.md heading Model bindings
```

## Open questions for Hari

None

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope.
