# gate-routing contract-grade plan (issue #752)

Revision 2. Base commit: `main` at `6367c1a72aa2c648a072648824ab82c74c90615c` (the merge of pull request #745).

Changes since revision 1: see section 15.

This plan turns the merge-autonomy gates G2, G3 and G4 from walls into routers. A gate that passes lets an agent merge; a gate that fails sends the pull request to Hari, and Hari's approval of the exact head commit counts as a pass. It adds one routing script, brings G3 (merged in pull request #745) to this design, removes the exception-file route from the rule, and sets the contract that pull requests #750 (G2) and #747 (G4) must meet before they merge.

## 1. Goal and authority

Goal: the issue body's "Direction", points 1 to 5, and its three "The plan must prove" items.

Authority, in creation order:

1. Issue #752 body (author `haripraghash-bot`, `updated_at` 2026-12-05T17:23:53Z), "Direction" points 1 to 6.
2. [Decision 7442105628](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/752#issuecomment-7442105628) (2026-12-05T17:23:00Z, `Confirmation: thumbs-up required`). `scripts/decision-log.py --issue 752` exited 0 and printed "Confirmation: thumbs-up from haripraghash." It adopts the body's direction, amends the #696 merge-autonomy rule (approval [7436654565](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/696#issuecomment-7436654565), point 2(a), the exception-file route) by dropping the exception route, holds #750 and #747, lets #745 merge as built, and reserves the plan to Hari.
3. Linked and adopted in part: #696 approval 7436654565. Its points other than 2(a) stand, including the four classes A1 to A4 and the admission procedure.

No `ready-for-agent` label event exists on #752 (events read 2026-12-05). No split is approved on the issue, so this plan covers the whole issue as one pull request. The plan is reserved to Hari (decision 7442105628 point 4; also `docs/agents/factory.md` "Control session" "Plan approval" reserved items 1, 2 and 8).

Comment `7442119612` (`## Control action`, no marker line) is the newest non-decision comment. It records the thumbs-up check and the start of this session; it carries no continuation.

## 2. Scope

One pull request, named `gate-routing`.

Predecessor: pull request #745 (issue #729), merged at 2026-12-05T17:41:40Z as `6367c1a72aa2c648a072648824ab82c74c90615c`, the base commit. Its files on `main` equal those at its head `fbee268a674ae826ebadd6e3096cdb2326f67b0c` (checked by script, blob by blob, for every file this plan changes).

Files allowed to change:

- `scripts/gate-route.py` (new)
- `scripts/tests/test_gate_route.py` (new)
- `scripts/mutation-gate-inputs.py`
- `scripts/tests/test_mutation_gate_inputs.py`
- `scripts/mutation-gate-input-exceptions.txt` (deleted)
- `.github/workflows/dotnet-verification.yml`
- `infra/scripts/phase/tests/test_workflow.py` (the hash pin of the workflow and its comment only)
- `docs/agents/factory-implementation.md` ("Merge autonomy" only)
- `docs/engineering/dotnet-verification.md` ("Hosted CI and completion", first paragraph only)

Paths that must not change: every other path, and in particular `AGENTS.md`, `CLAUDE.md`, `docs/agents/factory.md`, `scripts/codex-review-gate.py`, `scripts/tests/test_codex_review_gate.py`, the triggers (`on:`) of every workflow, every file under `docs/operations/workflows/`, `.github/CODEOWNERS`, and the files that pull requests #747 and #750 add. The live `main-protection` ruleset is not changed.

Out of scope (issue body "Direction" point 6): raising G2's pass rate.

Size estimate (estimate, by analogy with `scripts/codex-review-gate.py` at 435 lines and its test file, 2026-12-05; not measured): about 900 changed lines across 9 files.

## 3. External contracts

### 3.1 `scripts/gate-route.py` command line

```
python3 scripts/gate-route.py --gate <G2|G3|G4> -- <gate command> [<argument> ...]
```

- `--gate` takes exactly one of `G2`, `G3`, `G4`.
- Everything after `--` is the gate command. It is run once, as a child process, with no shell, inheriting the step's standard output, standard error and environment. Its exit status is the gate result: 0 is a pass; any other status, including 2 (error), is a fail.
- The script uses only the Python standard library and writes nothing to GitHub.

### 3.2 Modes, from `GITHUB_EVENT_NAME`

| Event | Mode |
|---|---|
| `merge_group` | enforce |
| `pull_request` | report |
| `push`, `workflow_dispatch` | pass-through |
| any other value, or unset | usage error |

Environment the script needs before it runs the gate command. Enforce: `GITHUB_REPOSITORY`, `GITHUB_SHA`, `GH_TOKEN`. Report: `GITHUB_EVENT_PATH`, `GITHUB_REPOSITORY`, `GH_TOKEN`. Pass-through: none beyond `GITHUB_EVENT_NAME`.

### 3.3 Output lines and exit status

Every line the script prints starts with `gate-route: `. `<g>` is the `--gate` value, `<n>` the pull request number, `<h>` the full 40-character head SHA, `<id>` the review ID. Exactly one route line is printed after the gate command ends, and it is the last line.

| Mode | Case | Route line | Exit |
|---|---|---|---|
| enforce | gate passes | `gate-route: <g> PASS` | 0 |
| enforce | gate fails, Hari approved the head | `gate-route: <g> APPROVED pr=<n> head=<h> review=<id>` | 0 |
| enforce | gate fails, no approval | `gate-route: <g> FAIL pr=<n> head=<h> reason=not-approved` | 1 |
| enforce | gate fails, binding fails | `gate-route: <g> FAIL pr=<n or unknown> head=<h or unknown> reason=<binding-parents or binding-pull-request>` | 1 |
| enforce | gate fails, a read fails | `gate-route: <g> FAIL pr=<n or unknown> head=<h or unknown> reason=api-error` | 1 |
| report | gate passes | `gate-route: <g> REPORT PASS` | 0 |
| report | gate fails, Hari approved the head | `gate-route: <g> REPORT APPROVED pr=<n> head=<h> review=<id>` | 0 |
| report | gate fails, no approval or a read fails | `gate-route: <g> REPORT ROUTED-TO-HARI pr=<n> head=<h> reason=<not-approved or api-error>` | 0 |
| pass-through | gate passes | `gate-route: <g> PASS` | 0 |
| pass-through | gate fails | `gate-route: <g> FAIL reason=gate-failed` | 1 |
| any | usage error | `gate-route: usage <text>` | 2 |

Usage errors, each detected before the gate command runs: an unsupported or unset `GITHUB_EVENT_NAME`; a missing environment variable that 3.2 requires; `--gate` missing or not one of the three values; no gate command after `--`; in report mode, an event file without an integer `pull_request.number` and a 40-hex `pull_request.head.sha`. A gate command that cannot be started (an `OSError`) is also a usage error.

When `GITHUB_STEP_SUMMARY` is set, the route line is appended to that file.

When the gate passes, the script makes no API request.

### 3.4 Binding and approval

Binding, in enforce mode: read `GET /repos/{GITHUB_REPOSITORY}/commits/{GITHUB_SHA}`. It must have exactly 2 parents, else `binding-parents`. The head `<h>` is the second parent's SHA. Read `GET /repos/{GITHUB_REPOSITORY}/commits/<h>/pulls?per_page=100`, one page only. Exactly one listed pull request must have `state` `open`, `head.sha` equal to `<h>` and `base.ref` `main`, else `binding-pull-request`. This is the binding rule of `scripts/codex-review-gate.py` `bind` on `main` (lines 251 to 276), stated here so that the two scripts agree; it relies on the merge queue's maximum group size of 1 ("Ruleset").

Binding, in report mode: `<n>` and `<h>` are `pull_request.number` and `pull_request.head.sha` from the event file.

Approval. Read every review of `<n>` with `GET /repos/{GITHUB_REPOSITORY}/pulls/<n>/reviews?per_page=100&page=<p>`, for `p` from 1, until a page holds fewer than 100 items. When page 50 holds 100 items, the read stops without requesting page 51 and is `api-error`. Hari is the user with `user.id` 32069184 and `user.type` `User`. Ignore reviews whose `state` is `COMMENTED` or `PENDING`. Of Hari's remaining reviews, take the last in the order the API returns them. Hari approved the head when that review's `state` is `APPROVED` and its `commit_id` equals `<h>`; `<id>` is its `id`. Every other outcome is `not-approved`.

A read fails (`api-error`) on: an HTTP status other than 200, a body that is not JSON of the expected type, or a network error. A fail never becomes a pass.

### 3.5 Workflow step for G3

In the `dotnet-verification` job of `.github/workflows/dotnet-verification.yml`, the step "Reject weakened mutation gate inputs" becomes exactly:

```
      - name: Reject weakened mutation gate inputs
        if: ${{ !cancelled() }}
        env:
          PARCHWELL_EVENT: ${{ github.event_name }}
          GH_TOKEN: ${{ github.token }}
        run: |
          if [ "$PARCHWELL_EVENT" = merge_group ]; then
            python3 scripts/gate-route.py --gate G3 -- python3 scripts/mutation-gate-inputs.py check --merge-group --head HEAD
          else
            python3 scripts/gate-route.py --gate G3 -- python3 scripts/mutation-gate-inputs.py check --base refs/remotes/origin/main --head HEAD
          fi
```

It keeps its place: the first step after "Check out repository". The `dotnet-verification` job gains exactly:

```
    permissions:
      contents: read
      issues: read
      pull-requests: read
```

placed after `timeout-minutes: 20`. `issues: read` is not needed by any read the script makes, as far as the endpoints' paths show (inferred; GitHub's REST pages state no fine-grained permission, S5 and S6). It is granted so that the job holds exactly the permission set with which the `Codex review gate` job made the same three reads in a recorded run (section 7, DA1). All three are read-only. A new step is added immediately after the step "Test the mutation gate input check":

```
      - name: Test the gate routing
        run: python3 -m unittest discover -s scripts/tests -p test_gate_route.py -v
```

No trigger, no other job and no other step changes.

### 3.6 Contract for G2 and G4 (pull requests #750 and #747)

Recorded here so their amendments have one source; those pull requests make the changes, not this one (section 9). Each of G2 and G4 runs its gate command through `python3 scripts/gate-route.py --gate G2 -- ...` or `--gate G4 -- ...`, in the step that runs the gate today, with `GH_TOKEN: ${{ github.token }}` in that step's environment, and its job's `permissions` block stating exactly `contents: read`, `issues: read` and `pull-requests: read` (a job-level block replaces the workflow-level `contents: read`, so the whole block is stated). Neither has an exception file, an exception rule, or a hash command that exists only for exceptions. The G4 allowlist `scripts/build-file-allowlist.txt` is not an exception file and stays.

### 3.7 Rule text in `docs/agents/factory-implementation.md` "Merge autonomy"

Six literal edits, against the text on `main` at the base commit.

E1. In the first paragraph, replace `Where an automated gate meets the bar below, it replaces that stop; where none can, the path stays with Hari.` with `Where an automated gate meets the bar below, it replaces that stop for each change it passes, and a change it fails still waits for Hari's approval ("Gate routing" below); where no gate can, the path stays with Hari.`

E2. Replace condition 1 `1. Enforced: it is part of a required status check in "Ruleset", or it is a ruleset rule, so a pull request cannot merge while it fails.` with `1. Enforced: it is part of a required status check in "Ruleset", or it is a ruleset rule, so a pull request cannot merge while it fails, unless Hari has approved the pull request's head commit under "Gate routing" below.`

E3. In the G2 row, delete `, unless an exception names the change`. In the G4 row, delete `, unless an exception names the change`.

E4. In the G3 row, replace `; and a `.cs` file moved to a path that the Verifier test project's mutation-only build removes; unless an exception in `scripts/mutation-gate-input-exceptions.txt` names the change. The rules are in` with `; and a `.cs` file moved to a path that the Verifier test project's mutation-only build removes. The rules are in`, and replace `runs it before any file outside `scripts/` runs` with `runs it, through `scripts/gate-route.py`, before any file outside `scripts/` runs`.

E5. Replace the whole paragraph that starts `Each of G2, G3 and G4 passes a change that an exception file under` with:

```
Gate routing. A gate decides who merges a change, not whether it can merge ([decision 7442105628](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/752#issuecomment-7442105628)). Each of G2, G3 and G4 runs through `scripts/gate-route.py`, whose rules are in that script. On the merge-group run, a pass lets the check go on. A fail passes only when Hari's newest review of the pull request, other than a comment, is an approval whose commit is the pull request's head commit, read from the GitHub reviews API; otherwise the required check fails and the merge queue removes the pull request. No agent can produce that approval. A push after the approval changes the head commit, so the approval no longer counts, and a dismissed approval never counts. On a pull request event the script only reports, because a pull request enters the merge queue only after its required checks pass; its line `ROUTED-TO-HARI` means that the pull request waits for Hari's approval of its head. When the pull request touches a path of the "Required reviewers" row in "Ruleset", AGENTS.md GOVERNANCE "Merge rule" applies unchanged: the session may enable auto-merge, the required reviewers rule holds the merge until Hari approves, and that approval also passes the routed gate in the same merge-group run. When it touches no such path, the session does not enable auto-merge or enter the pull request in the queue, because the queue would test it at once and remove it; it hands off under AGENTS.md GOVERNANCE "Handoffs", asking Hari to approve the head commit, and after that approval the next session for the pull request checks it and enters the pull request in the queue under AGENTS.md "GitHub issues and pull requests". No exception file exists. Before a class is admitted, the required reviewers rule in "Ruleset" already requires Hari's approval for its paths, so routing adds no stop. After admission the routed gate is the stop: the required check fails on the merge-group commit unless the gate passes or Hari has approved the head. The gate scripts and `scripts/gate-route.py` are under `/scripts/`, class H2, so a pull request that changes them needs Hari's approval (condition 2).
```

E6. No other text of the section changes; the "Kinds only G1 covers" table and the admission paragraph stay as they are on `main` after #745.

### 3.8 Other documentation

D-edit 1. In `docs/engineering/dotnet-verification.md` "Hosted CI and completion", replace `the `Codex review gate` job alone adds `issues: read` and `pull-requests: read`, to read Codex's review state;` with `the `Codex review gate` job adds `issues: read` and `pull-requests: read`, to read Codex's review state, and the `.NET verification` job adds `issues: read` and `pull-requests: read`, so that `scripts/gate-route.py` can read Hari's review of a pull request whose gate fails (docs/agents/factory-implementation.md "Merge autonomy");`.

D-edit 2. In `infra/scripts/phase/tests/test_workflow.py`, `B10AbruptWorkflowTests`, append `, and the gate routing of issue #752` before the final `.` of the comment line that ends `and the mutation gate input check of issue #729.`, and set the `.github/workflows/dotnet-verification.yml` value of `BASE_WORKFLOWS` to the SHA-256 of the new workflow bytes, computed by script.

D-edit 3. In `scripts/mutation-gate-inputs.py`: remove the `hash` command, R11, R12, the exceptions file constant, `invalid_exception_line` and the `EXCUSED` output; renumber nothing (R11 and R12 become `R11. Removed (issue #752).` and `R12. Removed (issue #752).`); replace R14 with `R14. The workflow step runs this script through scripts/gate-route.py, which decides the step's exit (docs/agents/factory-implementation.md "Merge autonomy").`; in R15 replace `cannot change a rename or a hash.` with `cannot change a rename.`; in the usage block delete the `hash` line; the `check` output and exit codes for every other case stay as they are. A `check` with no failure prints `mutation-gate-inputs: pass`; with failures it prints each `FAIL` line, sorted as today, then `mutation-gate-inputs: rejected (<count> failures)`.

## 4. Requirements

R0. WHEN implementation starts, THEN `git diff --quiet 6367c1a72aa2c648a072648824ab82c74c90615c origin/main --` on the nine files of section 2 exits 0, or the implementer reads the diff and finds that each literal anchor of 3.5, 3.7 and 3.8 still occurs exactly once. WHEN neither holds, THEN the implementer stops and hands off (stop rule).

R1. WHEN `GITHUB_EVENT_NAME` is `merge_group` and the gate command exits 0, THEN the script prints `gate-route: <g> PASS`, makes no API request and exits 0.

R2. WHEN the event is `merge_group`, the gate command exits non-zero, binding succeeds and Hari approved the head (3.4), THEN the script prints the `APPROVED` line and exits 0.

R3. WHEN the event is `merge_group`, the gate command exits non-zero and Hari's last non-comment review is not `APPROVED`, or its `commit_id` differs from the head, or Hari has no such review, THEN the script prints `FAIL ... reason=not-approved` and exits 1.

R4. WHEN the event is `merge_group`, the gate fails and binding fails, THEN the script prints `FAIL` with `reason=binding-parents` or `reason=binding-pull-request` and exits 1.

R5. WHEN any API read fails while the gate has failed, THEN in enforce mode the script prints `FAIL ... reason=api-error` and exits 1, and in report mode it prints `REPORT ROUTED-TO-HARI ... reason=api-error` and exits 0.

R6. WHEN the event is `pull_request`, THEN the script exits 0 in every case except a usage error, and prints the report line of 3.3.

R7. WHEN the event is `push` or `workflow_dispatch`, THEN the script exits 0 when the gate passes and 1 when it fails, and reads no API.

R8. WHEN a usage error of 3.3 occurs, THEN the script prints `gate-route: usage <text>`, does not run the gate command, and exits 2.

R9. WHEN a review by a user other than `user.id` 32069184, whatever its login, approves the head, THEN it does not count.

R10. WHEN the reviews span more than one page, THEN every page is read before the decision.

R11. WHEN `GITHUB_STEP_SUMMARY` is set, THEN the route line is appended to it.

R12. WHEN `scripts/mutation-gate-inputs.py check` finds a failure, THEN no file, including a file at the former path `scripts/mutation-gate-input-exceptions.txt`, excuses it.

R13. WHEN `scripts/mutation-gate-inputs.py hash ...` is run, THEN it exits 2 with a `mutation-gate-inputs: error: ` line on standard error.

R14. The workflow, the documentation and the test pin match 3.5, 3.7 and 3.8 exactly.

## 5. Invariants and safety rules

- No workflow trigger changes (AGENTS.md hard safety rule 8). The design needs none: GitHub does not list a review among `pull_request` activity types (source S4), and the merge-group run, which starts when the pull request enters the queue, reads the approval at that time.
- The token in the G3 step can only read: job permissions `contents: read`, `issues: read` and `pull-requests: read`. `persist-credentials: false` on checkout stays.
- A gate fail or any read failure is never turned into a pass, except by Hari's approval of the exact head commit.
- The script and the gate scripts live under `/scripts/`, a required-reviewers pattern, so a pull request cannot change its own router or gate without Hari (independence, condition 2).
- The binding relies on the merge queue's maximum group size of 1, as the `Codex review gate` does ("Ruleset" row "Merge queue").
- Moving G3 from failing the pull request check to reporting does not let more changes merge: the merge-group run enforces the same rules, and no pull request can merge without it.

## 6. Test map

Fixtures for `scripts/tests/test_gate_route.py`: `H = "a" * 40` (head), `O = "b" * 40` (an older head), `P = "c" * 40` (first parent), `M = "d" * 40` (`GITHUB_SHA`), repository `collaborationwithothers/eventhubs-kafka-dotnet`, pull request 7. The API is faked; the gate command is `sys.executable -c "raise SystemExit(<k>)"`. "Hari" is `{"login": "haripraghash", "id": 32069184, "type": "User"}`; "bot" is `{"login": "haripraghash-bot", "id": 303996504, "type": "User"}`. Unless a test says otherwise, the commit `M` has parents `[P, H]` and the pulls list for `H` is `[{"number": 7, "state": "open", "head": {"sha": H}, "base": {"ref": "main"}}]`. Expected output is the route line only; the gate command's own output is not asserted.

| Test | Requirement | Input | Expected |
|---|---|---|---|
| test_enforce_pass_reads_nothing | R1 | merge_group, gate 0 | exit 0, `gate-route: G3 PASS`, zero API requests |
| test_enforce_approved | R2 | merge_group, gate 1, reviews `[Hari APPROVED H id 11]` | exit 0, `gate-route: G3 APPROVED pr=7 head=H review=11` |
| test_enforce_gate_error_is_routed | R2 | merge_group, gate 2, reviews `[Hari APPROVED H id 11]` | exit 0, `gate-route: G3 APPROVED pr=7 head=H review=11` |
| test_enforce_older_head_approval | R3 | merge_group, gate 1, `[Hari APPROVED O id 11]` | exit 1, `gate-route: G3 FAIL pr=7 head=H reason=not-approved` |
| test_enforce_changes_requested_after_approval | R3 | gate 1, `[Hari APPROVED H id 11, Hari CHANGES_REQUESTED H id 12]` | exit 1, `... reason=not-approved` |
| test_enforce_dismissed | R3 | gate 1, `[Hari DISMISSED H id 11]` | exit 1, `... reason=not-approved` |
| test_enforce_comment_after_approval | R2 | gate 1, `[Hari APPROVED H id 11, Hari COMMENTED H id 12]` | exit 0, `... APPROVED pr=7 head=H review=11` |
| test_enforce_unknown_state_after_approval | R3 | gate 1, `[Hari APPROVED H id 11, Hari "SOMETHING" H id 12]` | exit 1, `... reason=not-approved` |
| test_enforce_no_reviews | R3 | gate 1, `[]` | exit 1, `... reason=not-approved` |
| test_bot_approval_ignored | R9 | gate 1, `[bot APPROVED H id 11]` | exit 1, `... reason=not-approved` |
| test_login_without_id_ignored | R9 | gate 1, `[{"login": "haripraghash", "id": 1, "type": "User"} APPROVED H id 11]` | exit 1, `... reason=not-approved` |
| test_binding_one_parent | R4 | gate 1, commit `M` parents `[P]` | exit 1, `gate-route: G3 FAIL pr=unknown head=unknown reason=binding-parents` |
| test_binding_no_pull_request | R4 | gate 1, pulls `[]` | exit 1, `gate-route: G3 FAIL pr=unknown head=H reason=binding-pull-request` |
| test_binding_two_pull_requests | R4 | gate 1, two matching pulls, numbers 7 and 8 | exit 1, `... pr=unknown head=H reason=binding-pull-request` |
| test_enforce_api_error | R5 | gate 1, reviews request returns HTTP 500 | exit 1, `gate-route: G3 FAIL pr=7 head=H reason=api-error` |
| test_pagination | R10 | gate 1, page 1: 100 reviews by bot `COMMENTED`; page 2: `[Hari APPROVED H id 11]` | exit 0, `... APPROVED pr=7 head=H review=11`; requests for page 1 and page 2 |
| test_page_cap | R10 | gate 1, every page holds 100 bot `COMMENTED` reviews | exit 1, `... reason=api-error`; exactly 50 review-page requests, none for page 51 |
| test_report_pass | R6 | pull_request, event file number 7 head H, gate 0 | exit 0, `gate-route: G3 REPORT PASS` |
| test_report_approved | R6 | pull_request, gate 1, `[Hari APPROVED H id 11]` | exit 0, `gate-route: G3 REPORT APPROVED pr=7 head=H review=11` |
| test_report_routed | R6 | pull_request, gate 1, `[]` | exit 0, `gate-route: G3 REPORT ROUTED-TO-HARI pr=7 head=H reason=not-approved` |
| test_report_api_error | R5, R6 | pull_request, gate 1, reviews HTTP 500 | exit 0, `gate-route: G3 REPORT ROUTED-TO-HARI pr=7 head=H reason=api-error` |
| test_pass_through | R7 | push gate 0; push gate 1; workflow_dispatch gate 1 | exits 0, 1, 1; lines `gate-route: G3 PASS`, `gate-route: G3 FAIL reason=gate-failed` twice; zero API requests |
| test_usage_errors | R8 | event `issue_comment`; `--gate G5`; no command after `--`; merge_group without `GH_TOKEN`; pull_request event file without `pull_request` | each exits 2, one line starting `gate-route: usage `, gate command not run (a marker file it would create is absent) |
| test_step_summary | R11 | merge_group, gate 0, `GITHUB_STEP_SUMMARY` set to a temporary file | the file ends with `gate-route: G3 PASS\n` |
| test_workflow_contract | R14 | `.github/workflows/dotnet-verification.yml`, read as text; the test file imports only Python standard library modules, because its step runs before "Install pinned offline tools" puts pinned PyYAML on `PATH` | the job text, taken as `WorkflowStepTests.job_steps` in `scripts/tests/test_mutation_gate_inputs.py` takes it (split on `"\n  dotnet-verification:\n"`, then on the next `"\n  [a-z][a-z0-9-]*:\n"`), contains `"    timeout-minutes: 20\n    permissions:\n      contents: read\n      issues: read\n      pull-requests: read\n"`; the step list holds `"      - name: Test the gate routing\n        run: python3 -m unittest discover -s scripts/tests -p test_gate_route.py -v\n"` at the index immediately after the step named "Test the mutation gate input check" |

Changes to `scripts/tests/test_mutation_gate_inputs.py`. The exception route is removed by decision 7442105628, so the tests of that route change as follows. No assertion of any other test changes. Each change is listed in the pull request's implementation notes as "forced by the removal of the exception route (decision 7442105628)", for the cold review and Codex review.

| Test | Change | Expected after |
|---|---|---|
| `ExceptionTests.hash_of` | becomes a module-level function `hash_of(repo, path=CONFIG)` that runs the git diff command `test_t11c` holds today and returns the SHA-256 hex digest of its output, not the `hash` command; `ExceptionTests` and `test_former_exception_does_not_excuse` call it | returns the same 64-hex digest |
| `test_t11a_named_change_is_excused` | renamed `test_t11a_exception_line_no_longer_excuses`; same setup | exit 1, out `[f"FAIL threshold_lowered {CONFIG}: break 60 -> 59", "mutation-gate-inputs: rejected (1 failures)"]` (R12) |
| `test_t11b_different_hash_excuses_nothing` | unchanged except through `hash_of` | as today |
| `test_t11c_hash_matches_documented_command` | renamed `test_t11c_hash_command_removed` | `repo.run("hash", "--base", "main", "--head", "head", "--path", CONFIG)` meets `assertError` (exit 2, empty stdout, stderr starts `mutation-gate-inputs: error: `) (R13) |
| `test_t12_invalid_exception_line` | renamed `test_t12_former_exception_path_is_ignored`; same change | `assertPass` |
| `test_t19b_hash_ignores_attributes` | renamed `test_t19b_attributes_cannot_hide_threshold`; same change (`.gitattributes` `*.json -diff`, threshold lowered), then `check` | exit 1, out `[f"FAIL threshold_lowered {CONFIG}: break 60 -> 59", "mutation-gate-inputs: rejected (1 failures)"]` |
| `test_failures_print_before_excused_lines` | renamed `test_former_exception_does_not_excuse`; same changes; the digest is computed with `hash_of(repo, path=EXCL)` | exit 1, out `[f"FAIL excluded_entry_removed {EXCL}: T.One", f"FAIL threshold_lowered {CONFIG}: break 60 -> 59", "mutation-gate-inputs: rejected (2 failures)"]` |
| `WorkflowStepTests.STEP` | set to the step text of 3.5 | `test_t17_step_text_and_placement` passes unchanged otherwise |

Standing fixture rule. When an existing test's fixture is rejected by a new check of this plan, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what this plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The implementation notes list each change with the check that forces it; the cold review and Codex review check each one. Model: [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2. The table above is the only change this plan itself forces on existing tests.

## 7. Deployment assumptions

DA1. The `GITHUB_TOKEN` of the `dotnet-verification` job, with `contents: read`, `issues: read` and `pull-requests: read`, can read `commits/{sha}`, `commits/{sha}/pulls` and `pulls/{n}/reviews` on `merge_group` and `pull_request` runs of this workflow. Evidence: the `Codex review gate` job of the same workflow, with exactly that permission set, read all three in merge_group run 47540960599, job 145738885881 (log line `codex-review-gate: FAIL pr=743 head=46e8b999f7c618067675c36c5a840840898e6a76 failures=blocking-finding-raised`, a finding, not `api-error`; `scripts/codex-review-gate.py` reads the reviews at line 316, before that decision; read 2026-12-05). That is one completed run, read after it ended; GitHub's token permissions are per job, so the evidence carries to a job with the same set (inferred). If it is wrong, every read fails, so a gate that fails cannot pass through Hari's approval and Hari merges by his bypass ("Ruleset" row "Bypass"); a gate that passes is unaffected. This fails closed, so no decision is needed.

DA2. Review `state` strings. GitHub's REST page does not enumerate them (S5). Evidence of values, read 2026-12-05 from this repository's reviews: `APPROVED` and `DISMISSED` by `haripraghash` (`user.id` 32069184; for example pull request 706, review 6190399511 `DISMISSED` with its original `commit_id`) and `COMMENTED` by other accounts. The rule in 3.4 fails closed for any other value: only `APPROVED` passes, and an unknown state after an approval cancels it (test `test_enforce_unknown_state_after_approval`). No decision is needed because no outcome of a wrong guess lets a change merge without Hari.

## 8. Acceptance commands

Run from the repository root on the implementation branch; each must exit 0.

1. `python3 -m unittest discover -s scripts/tests -p test_gate_route.py -v`: every test of section 6 passes.
2. `python3 -m unittest discover -s scripts/tests -p test_mutation_gate_inputs.py -v`: passes, with the renamed tests.
3. `python3 -m unittest discover -s scripts/tests -p test_codex_review_gate.py -v`: passes, unchanged.
4. `python3 -m unittest discover -s infra/scripts/phase/tests -p test_workflow.py -v`: passes with the new hash pin.
5. `bash infra/scripts/lifecycle/check-offline.sh` with the pinned tools: actionlint accepts `.github/workflows/dotnet-verification.yml`.
6. `git diff --name-only origin/main...HEAD` prints exactly the files of section 2, with `scripts/mutation-gate-input-exceptions.txt` deleted.
7. `git diff origin/main...HEAD -- .github/workflows/dotnet-verification.yml` shows no change under `on:`.
8. `grep -n "exception" docs/agents/factory-implementation.md` shows, inside "Merge autonomy", only the "Gate routing" paragraph of 3.7 E5, whose only match is the sentence "No exception file exists."; no G2, G3 or G4 row and no other line of the section names an exception file or an exception route.
9. The pull request's required checks pass on the pull request and on the merge group.

## 9. Routes (plan-check question (d))

On `main` at `6367c1a72aa2c648a072648824ab82c74c90615c`:

- Required status checks `.NET verification` and `Lifecycle verification` ("Ruleset", `docs/agents/factory-implementation.md` line 51). `.NET verification` runs the G3 step and the new test step (3.5).
- Inside `.NET verification`, step "Qualify verifier mutation runtime" (`.github/workflows/dotnet-verification.yml` line 155) runs `tests/Parchwell.Verifier.Tests/Mutation/test_c5_*.py`; `test_c5_runtime.py` `RequiredCheckIntegrationTests` (lines 77 to 85) reads only the job name, the checkout's `fetch-depth: 0` and its own step, all unchanged, so it accepts.
- Inside `.NET verification`, `test_t17_step_text_and_placement` of `scripts/tests/test_mutation_gate_inputs.py`: changed by this plan (section 6, `WorkflowStepTests.STEP`). The job-level `permissions:` lines are indented four spaces, so `job_steps`' split on two-space keys is unaffected.
- `Lifecycle verification` runs `infra/scripts/lifecycle/check-offline.sh` (workflow line 231). Its `check_workflows` (lines 72 to 126) requires the exact trigger map of `dotnet-verification.yml` (line 89) and no `id-token: write` or `azure/login` (lines 113 to 120); this plan changes neither, so it accepts. It runs actionlint on the workflow (lines 174 to 182); the planned `permissions` block is standard workflow syntax.
- `Lifecycle verification` runs `infra/scripts/tests/test_tools_offline.py` (workflow line 225), which copies the workflows and runs `check_workflows`, and reads steps only of the lifecycle and Terraform jobs (lines 154 to 157, 173 and 188), so it accepts.
- Merge queue on `merge_group` with maximum group size 1 ("Ruleset" row "Merge queue", line 52). The enforce mode depends on it, as `scripts/codex-review-gate.py` `bind` (lines 251 to 276) does.
- `Codex review gate` job: unchanged, not a required check.
- The workflow hash pin in `infra/scripts/phase/tests/test_workflow.py`: changed by this plan (3.8, D-edit 2). No required check runs that directory (`git grep` found no workflow that runs `infra/scripts/phase/tests`), so it is acceptance command 4.
- Pull request #745: merged; its files are the base of this plan (R0).

## 10. Plan-check questions

(a) Effort scaled by a number unknown at planning time: the reviews pagination, capped at 50 pages with exhaustion action `api-error` (a fail). No other step scales.

(b) Stricter than the authorities: Hari is identified by `user.id`, not login; a pull request that touches no "Required reviewers" path is not entered in the queue until Hari approves its routed head (E5); a gate error (exit 2) is treated as a fail that Hari's approval may pass, which the issue's "When it fails" covers; any state other than `COMMENTED` or `PENDING` after an approval cancels it; G3 reports on pull request events instead of failing them, which the issue does not state but its point 1 needs (section 5, last invariant, and S1).

(c) Dependencies not on `main` and not in the pull request: the API behaviour in DA1 and DA2, both failing closed. The files of #745 are now on `main`.

(d) Section 9.

## 11. Deferred work

- Amend pull request #750 (G2, issue #728) to 3.6. On the verdict path of the A3 admission, not of this item. Responsible: the implementing session of #728, after its plan is revised under #728's decisions. Prerequisite: this pull request merged. Completion evidence: #750's G2 step runs through `scripts/gate-route.py --gate G2` and #750 adds no exception file. Gate it blocks: #750's merge (decision 7442105628 point 3). No workload bound applies.
- Amend pull request #747 (G4, issue #730) to 3.6. Same fields, with `--gate G4`, issue #730, and the A1 admission.
- Raise G2's pass rate (issue body "Direction" point 6). Not on this item's path. A later item Hari opens.

## 12. Sources

- S1. GitHub Docs, "Managing a merge queue", "About merge queues": "Once a pull request has passed all required branch protection checks, a user with write access to the repository can add the pull request to the queue."; "Failing CI": "if there are failed required status checks or conflicts with the base branch, the pull request will be removed from the queue." https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue, read 2026-12-05 by a web-fetch subagent.
- S2. GitHub Docs, "Merging a pull request with a merge queue", "Adding a pull request to a merge queue": "If the pull request can't be added to the queue immediately, GitHub enables auto-merge and adds the pull request to the queue when requirements are met." https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/incorporating-changes-from-a-pull-request/merging-a-pull-request-with-a-merge-queue, read 2026-12-05.
- S3. GitHub Docs, "Available rules for rulesets", "Require a pull request before merging": stale approvals are dismissed when the diff changes, "for example, because a contributor pushes new changes to the pull request branch or clicks Update branch, or because a related pull request is merged into the target branch". https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets, read 2026-12-05.
- S4. GitHub Docs, "Events that trigger workflows", `pull_request`: "For activity related to pull request reviews, pull request review comments, or pull request comments, use the `pull_request_review`, `pull_request_review_comment`, or `issue_comment` events instead." https://docs.github.com/en/actions/writing-workflows/choosing-when-your-workflow-runs/events-that-trigger-workflows, read 2026-12-05. The `pull_request_review` section was read only as a summary and is not relied on.
- S5. GitHub REST Docs, "List reviews for a pull request": "The list of reviews returns in chronological order."; `state` is "required, string" with no listed values; `commit_id` is "required, string or null"; no fine-grained permission is stated. https://docs.github.com/en/rest/pulls/reviews, read 2026-12-05.
- S6. GitHub REST Docs, "Get a commit" ("You must have read access for the repository to use this endpoint.") and "List pull requests associated with a commit" (no permission stated). https://docs.github.com/en/rest/commits/commits, read 2026-12-05.
- Repository sources on `main` at the base commit: `docs/agents/factory-implementation.md` lines 23 to 104; `.github/workflows/dotnet-verification.yml`; `scripts/codex-review-gate.py` lines 1 to 30, 251 to 276 and 372 to 435; `infra/scripts/lifecycle/check-offline.sh` lines 152 to 182; `docs/engineering/dotnet-verification.md` line 175. Pull requests #745 (`fbee268a674ae826ebadd6e3096cdb2326f67b0c`), #747 (`b59fb1b1d9a31c367b66c365f160edc591bbe19a`) and #750 (`2fe87c8f33657824de019d1193f20c6fd2f715bd`), files read through git.

Plan rule 1 (external behaviour): only GitHub behaviour is relied on; no Kafka, librdkafka, Confluent.Kafka or Event Hubs behaviour. Tool used: a web-fetch subagent reading GitHub Docs. Where the docs are silent, the plan says so and uses recorded output (DA1, DA2).

## 13. Open questions for Hari

None.

## 14. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope, or when R0 does not hold.

## 15. Changes since revision 1

Each answers the [plan check 7442411384](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/752#issuecomment-7442411384) of revision 1.

1. Finding 1 (Q1, DA1): the job gets `issues: read` as well, so its permission set equals the one recorded reading the same endpoints; DA1 restated; Q1 removed; 3.5, 3.6, invariants, D-edit 1 and `test_workflow_contract` updated. Design-changing (an external contract).
2. Finding 2: E5 keeps the AGENTS.md GOVERNANCE "Merge rule" auto-merge route for a pull request that touches a "Required reviewers" path; the hold-and-next-session step applies only to one that touches none. Design-changing (rule text).
3. Finding 3: acceptance command 8 replaced with the check's literal text.
4. P2-1 and P2-2: the check's exact fixes are written into the test map (`test_workflow_contract` reads the workflow as text with the standard library; `hash_of` is a module-level function).
5. Pull request #745 merged after revision 1; the base commit moves to its merge, R0 becomes a drift check, and route line numbers are re-read on the new base. Routes the check found and revision 1 omitted are added to section 9.
6. 3.4: the pull-request list for the bound head is read as one page of 100, failing closed, as the check noted.
