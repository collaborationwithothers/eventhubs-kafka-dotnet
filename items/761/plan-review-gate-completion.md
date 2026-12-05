# review-gate-completion contract-grade plan (issue #761)

Revision: r2

Changes since r1, answering [plan check 7444990281](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/761#issuecomment-7444990281):

1. Finding 1: DA12 records that the running security review on PR #760 was a manual request while the later receipt says "Automatically triggered", so the receipt may come from a second run while the first was still running. The section 5 residual is widened to any review of the head still running when R21 (b) counts a later receipt, whether it started before or after that receipt. Section 14 item 1 asks Hari to accept that wider residual.
2. Finding 2: DA12 joins section 14 item 1.
3. Non-blocking notes: R21 reads the commits list before it records `fail(K)`, so `test_stale_state_commits_list_error_fails` expects `api-error` alone; R22's detail text lists receipts in ascending `id` order, and a security-kind test is added; section 8 adds the verifier-test check and the build-file gate.

Base commit: `0eb28cfd7b6682de02cbed5ef7c85b575df868d8` (`main`, 2026-12-05).

Predecessor: [PR #760](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/760) (issue #749, branch `claude/749-review-gate-rejudge`), open and unmerged at the base commit, reviewed head `9b41aec84723e4ace8660a1f2066c31ab0b1d320`. This plan changes text and code that PR #760 adds, so it is written against that head and is implemented only after PR #760 merges (requirement R0).

This plan makes the `Codex review gate` count a Codex review as complete on the head when Codex's summary state line is stale but Codex posted a receipt for the head after the state line last changed. It also states in one place where a pull request that cannot clear Codex review goes, and makes the other rules cite that place. The gate stays outside the required checks until this pull request merges.

## 1. Goal and authority

Goal: close the two gaps the issue body names before `Codex review gate` becomes a required status check. Gap 1: the gate reads only the state line, and on PR #760 that line still said the security review was `running` after Codex had posted its clean security receipt for the head. Gap 2: the rule text PR #760 adds sends a fourth round, a repeat after a pushback and an unresolved report to Hari, while docs/agents/pull-requests.md rule 10's last paragraph and AGENTS.md "Before opening a pull request" rule 11 send a pull request that cannot clear Codex review to the next session.

Authority, in creation order:

1. Issue body (author `haripraghash-bot`, `MEMBER`; issue `updated_at` 2026-12-05T20:21:54Z at the session's read). Direction points 1 to 3. Point 3 extends [decision 7441572991](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/749#issuecomment-7441572991) point 3 to this issue: Hari makes `Codex review gate` a required status check only after this issue's pull request merges.
2. [Decision 7444753074](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/761#issuecomment-7444753074): (1) the issue is planned with the direction in its body, as a plan-pr session on `claude-opus-5-5`; (2) `Codex review gate` stays out of the required checks until this issue's pull request merges. It needs no thumbs-up under docs/agents/factory.md "Item lifecycle" step 3. `python3 scripts/decision-log.py --issue 761` printed it and exited 0.
3. [Control action 7444754563](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/761#issuecomment-7444754563): starts this session. It carries no control-action marker line, so it changes no authority.

The gate's current contract: the #17 plan, `items/17/plan-review-gate.md` at `07a1c5e0bb7b87b2d8adb4683134bbb35bd9e228`, as amended by the approved #749 plan, `items/749/plan-review-gate-rejudge.md` at `0565367005ca1d0da94da0088a273bd7d5c95fb3` ([approval 7443688536](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/749#issuecomment-7443688536)), which PR #760 implements. They are cited below as "the #17 plan" and "the #749 plan". Every requirement of those plans not named in section 4 stays as PR #760 leaves it. Neither is a parent plan of this issue; this issue is not a child issue.

Reading taken for direction point 2. The #749 decisions that PR #760's rule text implements send the gate's failure cases to Hari: [decision 7442154684](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/749#issuecomment-7442154684) point 5 ("a P0 or P1 after the third goes to Hari"; a repeat after a pushback "goes to Hari at once"). Those decisions are later than the rule 11 sentence they conflict with, so this plan keeps Hari as the route for a pull request that cannot clear Codex review, and states that route once. A session that stops while Codex findings are still answerable keeps the next-session continuation of rule 11; that pull request has not failed to clear review.

No approved item plan exists, and the issue has no `labeled` event for `ready-for-agent` (events read 2026-12-05). The plan is reserved to Hari under docs/agents/factory.md "Control session" "Plan approval" reserved items 1, 2 (`/scripts/`, `/AGENTS.md`, `/docs/agents/`) and 8 (R21 passes a pull request that R5 and R6 fail today).

Name of this pull request: `review-gate-completion`. The plan is one pull request; it is not a split.

## 2. Scope

Files allowed to change:

- `scripts/codex-review-gate.py` (R21, R22, the R16 extension of section 4, and the module docstring)
- `scripts/tests/test_codex_review_gate.py` (the tests of section 6, and a `summary` helper argument that sets `updated_at`)
- `docs/agents/pull-requests.md` (edits D1 and D2 of 3.3 only)
- `AGENTS.md` (edit D3 of 3.3 only)
- `docs/agents/factory-implementation.md` (edit D4 of 3.3 only)

Paths that must not change: every other path, in particular every file under `.github/workflows/` and `docs/operations/workflows/`, `infra/scripts/phase/tests/test_workflow.py`, `CLAUDE.md`, `docs/agents/factory.md`, `.agents/skills/`, `results/`, and every `expected.yaml`.

Out of scope: making `Codex review gate` a required status check (Hari, after merge; section 10), the live ruleset, the merge workflow and escapes script of #17, and every requirement of the #17 and #749 plans not named in section 4.

## 3. External contracts

### 3.1 Output

Unchanged from PR #760: the output lines, exit statuses and the fixed order of failure names. No failure name is added. `code-review-not-on-head` and `security-review-not-on-head` keep their names and detail text and change their condition (R21). `finding-missing` gains one condition (R22) and keeps its name.

### 3.2 Pinned constants

Unchanged from PR #760, including the receipt marker, the reviewed-commit line, the security receipt text `Codex Security Review` and the time format (a string matching `^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$`, compared as text). No constant is added.

### 3.3 Documentation edits

Each edit replaces the quoted text as it stands on PR #760's head `9b41aec84723e4ace8660a1f2066c31ab0b1d320`, at the line named there.

D1, docs/agents/pull-requests.md rule 10, the bullet that starts "P0 or P1:", line 40. Replace the sentence:

> Answer no further round, and hand off to Hari under AGENTS.md GOVERNANCE "Handoffs", linking the findings and your replies, when a fourth Codex review raises a P0 or P1, when any Codex review raises a P0 or P1 code finding on the same file again after a pushback, or when Codex's state line for its latest completed review of the head reports `has_unresolved_findings` true.

with:

> Answer no further round when a fourth Codex review raises a P0 or P1, when any Codex review raises a P0 or P1 code finding on the same file again after a pushback, or when Codex's state line for its latest completed review of the head reports `has_unresolved_findings` true; the pull request then cannot clear Codex review, and the last paragraph of this rule sets its route.

The rest of the bullet is unchanged.

D2, docs/agents/pull-requests.md rule 10, last paragraph, line 46. Replace:

> A pull request that cannot clear Codex review uses rule 11, subject to rule 8's review-budget handoff to Hari.

with:

> A pull request cannot clear Codex review when the P0 or P1 bullet above says to answer no further round, or when rule 8's review budget is exhausted or safe focused review is impossible. Such a pull request goes to Hari: save unpublished work under rule 12 and hand off to Hari under AGENTS.md GOVERNANCE "Handoffs", linking the findings, your replies and the reviewed head, and stating what rule 8 requires when its budget or focus is the cause. A session that stops for another reason while Codex findings are still open hands off to the next session under rule 11; the next session continues within the same fix rounds and review budget, which a new session does not reset. This paragraph is the one statement of this route; other rules cite it.

D3, AGENTS.md "Before opening a pull request" rule 11, line 123. Replace the sentence:

> A pull request that cannot clear Codex review pushes -wip and hands off to the next session with the findings, except that rule 8's review-budget exhaustion or unsafe focus hands off to Hari; a new session cannot reset that budget.

with:

> A pull request that cannot clear Codex review takes the route that docs/agents/pull-requests.md rule 10, last paragraph, sets.

The rest of rule 11 is unchanged. Its sentence "rule 8's review-budget handoff remains an exception to next-session continuation" and GOVERNANCE "Handoffs" stay true under D2.

D4, docs/agents/factory-implementation.md "Escalation", the bullet under "Verification still tracked by #17" that starts "whether Codex posts anything when it finds no issues", line 37. Replace the sentence:

> The `Codex review gate` reads that state line, so once it is a required status check the merge step cannot race ahead of the review.

with:

> The `Codex review gate` reads that state line and, when the line does not show a completed review of the head, a Codex receipt for the head posted after the line last changed ([issue 761](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/761)), so once it is a required status check the merge step cannot race ahead of the review.

## 4. Requirements

Notation as in the #17 and #749 plans: H is the pull request head SHA, N the pull request number, S the one well-formed state R4 found, and "the summary" the Codex comment R4 kept. A receipt, its kind, commit and time are as R18 of the #749 plan defines them. "The commits list" is the list of N's commits that R19 of the #749 plan reads. A time is valid when it matches the time format of 3.2. For each review kind K, `key(K)` is `code_review` for code and `security_review` for security, and `fail(K)` is `code-review-not-on-head` for code and `security-review-not-on-head` for security.

R0 Predecessor. WHEN the implementing session starts AND PR #760 has not merged into `main` THEN it builds nothing and hands off under AGENTS.md GOVERNANCE "Handoffs". WHEN PR #760 has merged AND any text that D1 to D4 replace is not found verbatim, exactly once, in its file on `origin/main` (checked with `git grep -c -F`) THEN it stops under section 15. WHEN `scripts/codex-review-gate.py` on `origin/main` lacks the function `receipts` or the commits-list read of R19 THEN it stops under section 15.

R21 Completion on the head (replaces R5 and R6 of the #17 plan). WHEN R4 found S THEN, for each kind K, review K is complete on H WHEN either holds:
- (a) `S[key(K)].commit_sha` equals H exactly AND `S[key(K)].status` equals `completed` (unchanged from R5 and R6); or
- (b) (a) does not hold, AND the summary's `updated_at` is valid, AND a completion receipt for K exists. A completion receipt for K is a receipt of kind K whose time is later than the summary's `updated_at`, and that names H: a review receipt whose `commit_id` equals H, or a comment receipt whose captured text is a prefix of H and of no other `sha` in the commits list.

WHEN neither holds THEN `fail(K)`, with the detail text R5 and R6 give today. The script reads the commits list before it records `fail(K)` for any kind, so a failed read of that list is `api-error` with no `fail(K)` recorded. Under (b) the values of `S[key(K)].status` and `S[key(K)].commit_sha` are not read. WHEN R4 found no well-formed state THEN R21 makes no claim, as R5 and R6 make none today.

R22 Receipt with no finding (adds to R17). WHEN review K is complete only under R21 (b) AND some completion receipt for K is a review receipt AND no finding of R7 of kind K has `pull_request_review_id` equal to that receipt's `id` THEN `finding-missing`, with one detail text `<kind> review receipt <id> has no finding` per such receipt (`<kind>` is `code` or `security`, `<id>` the review `id`), code before security and each kind in ascending `id` order, joined as the script joins detail texts of one failure today (`; `). A comment receipt makes no claim under R22.

R16 Edited by another account: unchanged, except that the Codex items it checks also include every completion receipt for a kind that is complete only under R21 (b). An edited receipt fails as `comment-edited-by-other`.

R12 API failure: unchanged. A failed read of the commits list while R21 (b) needs it is `api-error`.

R13 Result: unchanged.

## 5. Invariants and safety rules

- The workflow, its triggers, its job and its permissions do not change (AGENTS.md hard safety rules 8 and 9). The script still writes nothing to GitHub.
- Only the Codex account (`user.id` 199175422, `user.type` `Bot`) can produce the summary, a receipt or a finding (R18 and R4 of the earlier plans). No agent action can make R21 (b) hold: the summary's `updated_at` and the receipt's time are set by GitHub when the Codex account writes, and an edit by any other account fails R16.
- Fail closed. A summary without a valid `updated_at`, a receipt at the same second as or before the summary's last change, a receipt of the other kind, a receipt of another account, a receipt for another commit, and a comment receipt whose captured text matches more than one listed commit never complete a review. The state line wins whenever it shows a completed review of H.
- R21 (b) resolves exactly one disagreement: the state line does not show a completed review of H, and Codex posted a receipt for H after the line last changed. Every other disagreement keeps today's failure.
- R9c of the #749 plan reads `has_unresolved_findings` only when the state line shows a completed review of H; a review complete only under R21 (b) makes no claim under R9c. R9a, R9b, R9d and R9e still judge every finding from the findings list, so a finding Codex posted is still judged.
- Residual, for Hari to accept by name (section 14): a Codex review of the head that is still running when R21 (b) counts a later receipt of the same kind, whether that run started before or after the receipt, does not stop the receipt from counting. A finding that run posts before the `merge_group` run is still judged; a finding it posts after the merge is not. PR #760 may be such a case (DA12).
- The #17 and #749 residuals stay as accepted there.

## 6. Test map

All tests go in `scripts/tests/test_codex_review_gate.py`, with the defaults PR #760 leaves (H = `1111111111111111111111111111111111111111`, N = 7, enforce mode, clean summary, the commits list `[H]`, no review comments, no reviews) and its helpers `state`, `summary`, `finding`, `review`, `codex_comment`, `at` and the bodies `RC`, `RS`, `RV`. The `summary` helper gains an optional `updated` argument; when given, the comment carries `updated_at` with that value, and when not given it carries no `updated_at`, as today. Expected output is the exact result line and exit status. `PASS` below means the line `codex-review-gate: PASS pr=7 head=1111111111111111111111111111111111111111` and exit 0. `FAIL x` means the line `codex-review-gate: FAIL pr=7 head=1111111111111111111111111111111111111111 failures=x` and exit 1.

Unless a case says otherwise, "stale security" means the summary built from `state(security_status="running")` with `updated=at("19:32:23")`, and the security receipt is `codex_comment(970, RS, "19:33:37")`, with `created_at` 2026-12-05T19:33:37Z.

| Test | Requirement | Input | Expected |
|---|---|---|---|
| `test_stale_security_state_later_comment_receipt_passes` | R21 (b), gap 1 | stale security, the security receipt | PASS |
| `test_stale_security_state_receipt_same_second_fails` | R21 (b) boundary | stale security; receipt `codex_comment(970, RS, "19:32:23")` | FAIL `security-review-not-on-head` |
| `test_stale_security_state_receipt_one_second_later_passes` | R21 (b) boundary | stale security; receipt `codex_comment(970, RS, "19:32:24")` | PASS |
| `test_stale_security_state_earlier_receipt_fails` | R21 (b) | stale security; receipt `codex_comment(970, RS, "19:32:22")` | FAIL `security-review-not-on-head` |
| `test_stale_security_state_no_update_time_fails` | R21 (b) | `state(security_status="running")`, no `updated`; the security receipt | FAIL `security-review-not-on-head` |
| `test_stale_security_state_invalid_update_time_fails` | R21 (b) | stale security but `updated="2026-12-05T19:32:23.000Z"`; the security receipt | FAIL `security-review-not-on-head` |
| `test_stale_security_state_receipt_other_commit_fails` | R21 (b) | stale security; receipt body `RS` with `1111111111` replaced by `2222222222`, at 19:33:37 | FAIL `security-review-not-on-head` |
| `test_stale_security_state_receipt_prefix_ambiguous_fails` | R21 (b) | stale security; the security receipt; commits list `["1111111111" + "0" * 30, H]` | FAIL `security-review-not-on-head` |
| `test_stale_security_state_code_receipt_fails` | R21 (b), kind | stale security; `codex_comment(970, RC, "19:33:37")` | FAIL `security-review-not-on-head` |
| `test_stale_security_state_receipt_other_account_fails` | R21 (b), R18 | stale security; the security receipt with `user` `{"id": 2, "type": "User"}` | FAIL `security-review-not-on-head` |
| `test_security_state_on_earlier_commit_later_receipt_passes` | R21 (b) | `state(security_sha="2" * 40)` with `updated=at("19:32:23")`; the security receipt | PASS |
| `test_stale_code_state_later_review_receipt_with_finding_passes` | R21 (b), R22 | `state(code_status="running")` with `updated=at("10:29:59")`; `review(980, RV, commit=H, submitted=at("10:30"))`; `finding(981, badge="P2", review=980)` | PASS |
| `test_stale_code_state_review_receipt_without_finding_fails` | R22 | as the previous case without finding 981 | FAIL `finding-missing`; detail line `codex-review-gate: detail finding-missing: code review receipt 980 has no finding` |
| `test_stale_security_state_review_receipt_without_finding_fails` | R22, security kind | stale security; `review(982, "<!-- codex-review-receipt:v1 -->\n\n### Codex Security Review\n\n**Reviewed commit:** `1111111111`\n", commit=H, submitted=at("19:33:37"))`, no finding | FAIL `finding-missing`; detail line `codex-review-gate: detail finding-missing: security review receipt 982 has no finding` |
| `test_stale_code_state_review_receipt_other_commit_fails` | R21 (b) | as the passing case, but `review(980, RV, commit="2" * 40, submitted=at("10:30"))` | FAIL `code-review-not-on-head` |
| `test_both_states_stale_both_receipts_pass` | R21 (b) | `state(code_status="running", security_status="running")` with `updated=at("10:30")`; `codex_comment(970, RC, "10:31")`, `codex_comment(971, RS, "10:32")` | PASS |
| `test_completed_state_ignores_receipts` | R21 (a), R22 | default summary with `updated=at("10:30")`; `review(980, RV, commit=H, submitted=at("10:31"))`, no finding | PASS |
| `test_completion_receipt_edited_by_other_fails` | R16 | stale security; the security receipt; edit history of `node-970` with one entry by `EDITOR_PERSON` | FAIL `comment-edited-by-other` |
| `test_stale_state_commits_list_error_fails` | R12 | stale security; the security receipt; the commits list route returns status 500 | FAIL `api-error` |
| `test_report_mode_stale_security_state_later_receipt` | R21 (b), report mode | event `pull_request` with number 7 and head H; stale security; the security receipt | line `codex-review-gate: REPORT PASS pr=7 head=1111111111111111111111111111111111111111`, exit 0 |

Every existing test of the file keeps its inputs and expected values. In each of them the summary has no `updated_at`, so R21 (b) cannot hold and R22 cannot fire.

Standing fixture rule (plan rule 2): when an existing test's fixture is rejected by a check this plan adds, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what this plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it. The cold review and Codex review check each listed change. Model: [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2.

## 7. Deployment assumptions

Evidence below was read on 2026-12-05 through REST (`gh api`), from stored GitHub records, on fresh connections, idle; none was taken under load (plan rule 3).

DA12 Stale state line. Codex's state line can keep a review `running` after Codex posted the receipt of that review. Evidence: on PR #760 the summary 7444034640 (`updated_at` 2026-12-05T19:32:23Z) shows `security_review` `status` `running` on `9b41aec84723e4ace8660a1f2066c31ab0b1d320`, and the Codex comment 7444086005, created 2026-12-05T19:33:37Z, is a security comment receipt for `9b41aec847` that reads "Security review completed. No security issues were found in this pull request." A script over pull requests #700 to #760 found 35 with exactly one Codex summary; PR #760 is the only one whose state line shows a review not completed together with a later receipt of that kind. The two records label their runs differently: the summary's table row for the security review reads "Running since 2026-12-05T19:30:02.780820Z" with trigger "Manual request", after the trusted requests 7444033265 (`@codex review`, 19:29:45Z) and 7444034061 (security review request, 19:29:49Z); the receipt's heading reads "Codex Security Review" with "Automatically triggered". So the receipt may come from a second, automatic run that completed while the manual run was still running, and the state line may not have been stale. Nothing read settles which. Either way R21 (b) counts the receipt; the section 5 residual covers the second reading. Consequence if staleness takes another form, for example a receipt posted before the line's last change: the gate fails as today and the pull request goes to Hari. This assumption is listed in section 14.

DA13 A receipt means a completed review. A Codex receipt of kind K that names H is posted only when a Codex review of kind K of H has completed, with its findings posted. Evidence: the receipt texts ("Security review completed.", "Here are some automated review suggestions"), and DA7 of the #749 plan (all 126 Codex receipt comments on pull requests #600 to #748 in R18's form). On PR #760 the code review receipt 6205474895 carries the P1 finding 4812939831 (`pull_request_review_id` 6205474895). No official page describes these receipts. Safety consequence if false: R21 (b) counts a review that did not complete. R22 covers one form of that (a review receipt without its findings). This assumption is listed in section 14.

DA14 The summary's `updated_at` moves with every state-line change. Evidence: summary 7444034640 was created at 19:29:52Z and has `updated_at` 19:32:23Z, one second after the 19:32:22.646350Z completion time its own table gives for the code review. GitHub's issue comments reference lists `updated_at`; that it changes on every edit by the comment's author is inference. Safety consequence if false: a state line changed without moving `updated_at` could hide a newer run started after the receipt; that run reviews the same head (residual of section 5). This assumption is listed in section 14.

DA7 to DA11 of the #749 plan stay as accepted there.

## 8. Question (d): routes

At the base commit `0eb28cfd7b6682de02cbed5ef7c85b575df868d8`, which PR #760 does not change in these places:

- `.NET verification` (required): `.github/workflows/dotnet-verification.yml` lines 200-205 install the pinned offline tools, which provide the `yaml` module the test file imports, and run `python3 -m unittest discover -s scripts/tests -p test_codex_review_gate.py -v`. The new tests live in that file and use only what the current tests use. Accepts.
- `.NET verification`, step "Reject weakened mutation gate inputs" (line 175 onward): `scripts/mutation-gate-inputs.py` lines 3-20 compare three data files under `tests/Parchwell.Verifier.Tests/Mutation/` and the Verifier test project's mutation build list. This plan changes none of them. Accepts.
- `.NET verification`, step "Qualify verifier mutation runtime" (lines 206-219): `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` lines 568-592 select the mutation inputs from project files, build files, `scenarios/profiles/*.yaml` and named mutation files; no path of section 2 is among them. Accepts.
- `.NET verification`, step "Check verifier tests against main" (line 189): `scripts/check-verifier-tests.py` (run through `scripts/gate-route.py --gate G2`) compares `tests/Parchwell.Verifier*/` between head and base (its docstring, line 4); this plan changes no file there. Accepts.
- `Build-file gate` (lines 120-155, needed by `.NET verification` at line 160): `scripts/build-file-gate.py` checks build files, that is project, solution and NuGet lock files (its docstring, line 8); this plan changes none. Accepts.
- `Lifecycle verification` (required): line 277 runs `unittest discover -s infra/scripts/tests`, which reaches `infra/scripts/phase/tests/test_workflow.py`; its line 856 pins the SHA-256 of `.github/workflows/dotnet-verification.yml`, which this plan does not change. Accepts.
- `Codex review gate` (not required; decision 7444753074 point 2): lines 287-305; it runs `python3 scripts/codex-review-gate.py` from the checked-out pull request head or merge-group commit, so it runs this pull request's script. Report mode exits 0.
- `docs-advisory.yml`: advisory only.
- After merge, the required status check: Hari adds `Codex review gate` to the ruleset (section 10).
- PR #760 merging is a prerequisite, not a route; R0 checks it.

## 9. Acceptance commands

A1 `python3 -m unittest discover -s scripts/tests -p test_codex_review_gate.py -v` exits 0 and lists every test named in section 6 and every test on `main` in that file.

A2 `python3 -m unittest discover -s infra/scripts/phase/tests -p test_workflow.py` exits 0.

A3 `git diff --name-only origin/main...HEAD` lists only the five files of section 2. `git diff origin/main...HEAD -- AGENTS.md docs/agents/` shows exactly edits D1 to D4 and nothing else. `npm run check:docs` warnings are dispositioned under docs/agents/pull-requests.md rule 8.

A4 On this pull request, after Codex has completed both reviews of the final head, a run of the `Codex review gate` job for the `pull_request` event (a re-run of that job if the first ran before the reviews) prints `codex-review-gate: REPORT PASS pr=<this PR> head=<final head>`, or a `REPORT FAIL` naming only failures that the Codex comments at that head explain. A line naming `api-error` blocks the pull request: the implementer stops and hands off with the log. The run link goes in the pull request description.

A5 The hosted `.NET verification` and `Lifecycle verification` checks pass on the final head (docs/agents/pull-requests.md "Verification gates" step 3).

## 10. Deferred work

1. Make `Codex review gate` a required status check. Evidence: decision 7444753074 point 2 and direction point 3 hold it out until this pull request merges. On the verdict path: no. Responsible: Hari, after merge. Completion evidence: a read of the live ruleset listing `Codex review gate`, and the next queued pull request's `merge_group` run printing `codex-review-gate: PASS`. Gate it blocks: G1 of docs/agents/factory-implementation.md "Merge autonomy".

## 11. Size estimate

Estimate, 2026-12-05, based on PR #760's script (634 lines at its head, counted with `wc -l`), of which the change touches the R5, R6, R16 and R17 code only, and its test helpers: script about 45 changed lines, tests about 230 added lines, the three documents 4 changed lines; 5 files, about 279 changed lines (45 + 230 + 4, computed by script). Size is reported, not enforced.

## 12. Plan-check questions

(a) Runtime-sized work: none new. R21 and R22 read the issue comments, reviews, review comments and commits list that PR #760 already reads and pages under R12 and R15 (cap 50 pages of 100, exhaustion `api-error`).

(b) Stricter than the parent plan: there is no parent plan. Against the #17 and #749 plans, R21 (b) is looser: it passes a review that R5 or R6 fails today. It is stricter in R22 (a review receipt with no finding fails) and in R21 (b)'s prefix check (a comment receipt must match exactly one listed commit, which R18 alone does not require).

(c) Tests depending on code, data or behaviour neither on `main` nor in the pull request: every test depends on PR #760's code (R0). None depends on live behaviour; each uses in-memory responses. The live behaviour they model is DA12 to DA14.

(d) Routes: section 8.

## 13. Sources

- PR #760 at head `9b41aec84723e4ace8660a1f2066c31ab0b1d320`: `scripts/codex-review-gate.py` (functions `receipts`, `review_requests`, `is_fix_reply`, `check`), `scripts/tests/test_codex_review_gate.py` (helpers), and the texts D1 to D4 replace, read 2026-12-05 with git.
- PR #760 records read 2026-12-05 through REST: issue comments 7444034640 and 7444086005, review 6205474895, review comment 4812939831.
- [Handoff 7444440111](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/749#issuecomment-7444440111) on #749, items 2 and 3, and [job 145806742858](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/47559898247/job/145806742858) as that handoff reports it (the job log was not read in this session).
- The #17 plan at `07a1c5e0bb7b87b2d8adb4683134bbb35bd9e228` (R4 to R7, R12, R15 to R17) and the #749 plan at `0565367005ca1d0da94da0088a273bd7d5c95fb3` (R18 to R20, R9a to R9e, sections 5 to 8).
- GitHub REST, issue comments, https://docs.github.com/en/rest/issues/comments: each item has `created_at` and `updated_at` (date-time), as section 13 of the #749 plan records it, read 2026-12-05 in that session; not re-read in this session.
- The scan of pull requests #700 to #760 in DA12: a script that reads each pull request's issue comments and reviews through `gh api` and compares the state line with the Codex receipts; run 2026-12-05.

Tools: GitHub REST through `gh api`, and git. No Kafka, librdkafka, Confluent.Kafka or Event Hubs behaviour is relied on (plan rule 1 does not apply).

## 14. Open questions for Hari

1. Accept by name DA12 (Codex's state line can stay `running` after the receipt of that review, or a second run's receipt can arrive while the first run still shows `running`), DA13 (a later Codex receipt for the head means that review kind completed on the head), DA14 (the summary's `updated_at` moves with every state-line change), and the section 5 residual (a Codex review of the head still running when R21 (b) counts a later receipt of the same kind, whether it started before or after that receipt, does not stop the receipt from counting, and a finding it posts after the merge is not judged). No offline test can check Codex's or GitHub's behaviour. Recommendation: accept. The alternative is that gap 1 stays open: a stale state line keeps sending reviewed pull requests to Hari.

## 15. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope of this plan, including any failure name, output line, detail text, file outside section 2, or the text of D1 to D4; when R0 finds PR #760 unmerged, a replaced text missing, or PR #760's `receipts` function or commits-list read missing; when acceptance A4 shows `api-error`; or when a `## Decision` or `## Approval` on the issue leaves a point of this plan open.
