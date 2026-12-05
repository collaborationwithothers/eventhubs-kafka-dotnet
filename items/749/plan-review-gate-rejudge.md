# review-gate-rejudge contract-grade plan (issue #749)

Revision: r2

Changes since r1, answering [plan check 7441847216](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/749#issuecomment-7441847216): finding 1, a receipt now clears a finding only when it comes after a trusted pushback reply and is not the finding's own review (new R19, R9a); finding 2, DA8 rewritten with the #744 evidence; finding 3, a repeat now fails whatever later receipt or commit (R9d, `test_repeat_cleared`, E2); finding 4, R9b applies to every security finding whatever its badge, as decision 7438008023 point 1 requires, and Q4 asks whether to loosen that (E1, section 6). Finding 5 is section 14.

Base commit: `11f467c0849df9098914641a7a92c42d13cb4111` (`main`, 2026-12-05, the merge of PR #743).

This plan changes the `Codex review gate` so that a P0 or P1 Codex finding blocks only while Codex's own latest review of the head says so. A finding that the implementing session fixed or answered, and that Codex's later completed review of the head did not raise again, no longer sends the pull request to Hari. When Codex raises the same finding again after the session pushed back, or its state line still reports unresolved findings, the gate fails and the pull request goes to Hari. Security findings keep the #17 rule that they block until resolved, whatever their badge.

## 1. Goal and authority

Goal: replace requirement R9a of the approved #17 plan ("any P0 or P1 finding ever raised fails") with a rule under which Codex's latest completed review of the head is the judge, as the direction in the issue body sets, keeping every other check of the gate. The gate stays outside the required checks until this pull request merges.

Authority, in creation order:

1. Issue body (author `haripraghash-bot`, `updated_at` 2026-12-05T16:46:49Z as read). Direction points 1 to 5 and the four constraints, quoted where used below.
2. [Decision 7441572991](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/749#issuecomment-7441572991) (thumbs-up from `haripraghash` at or after its last edit, confirmed by `python3 scripts/decision-log.py --issue 749`, exit 0): (1) the issue is planned with the direction in its body, loosening [decision 7438008023](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7438008023) point 5; (2) "The residual risk is accepted by name: a valid P0 or P1 finding that Codex drops on its re-review of the head passes the gate."; (3) `Codex review gate` is not made a required status check until this issue's pull request merges; (4) planning starts now.
3. [Control action 7441588143](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/749#issuecomment-7441588143) records the thumbs-up check and starts this session. It carries no control-action marker line, so it changes no authority.

Linked and adopted by decision 7441572991: [decision 7438008023](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7438008023), whose point 5 this plan loosens. Its points 1 to 4 stay in force.

Parent plan: none. The gate's current contract is the approved #17 plan, `items/17/plan-review-gate.md` at `07a1c5e0bb7b87b2d8adb4683134bbb35bd9e228` (r5), cited below as "the #17 plan". Every requirement of that plan not named in section 4 stays as it is on `main`.

No approved item plan exists for this issue, and the issue has no `ready-for-agent` label event (events read 2026-12-05). The plan is reserved to Hari under docs/agents/factory.md "Control session" "Plan approval" reserved items 1 and 2.

Name of this pull request: `review-gate-rejudge`. The plan is one pull request; it is not a split.

## 2. Scope

Files allowed to change:

- `scripts/codex-review-gate.py` (requirements R9a, R9b, R9c, R9d, R16, R18 and R19 of section 4, the failure order of 3.1, and the module docstring)
- `scripts/tests/test_codex_review_gate.py` (the tests of section 6 only)
- `docs/agents/factory-implementation.md` (edit E1 of 3.3 only)
- `docs/agents/pull-requests.md` (edit E2 of 3.3 only)
- `AGENTS.md` (edit E3 of 3.3 only; see open question Q3)

Paths that must not change: every other path, in particular every file under `.github/workflows/` and `docs/operations/workflows/`, `infra/scripts/phase/tests/test_workflow.py`, `CLAUDE.md`, `docs/agents/factory.md`, `results/`, and every `expected.yaml`.

Out of scope: making `Codex review gate` a required status check (Hari, after merge; section 10), the live ruleset, the escapes metric and the merge workflow of #17, and any change to R1 to R8, R10 to R15 or R17 of the #17 plan.

## 3. External contracts

### 3.1 Output

The output lines of the #17 plan section 3.3 are unchanged. The fixed order of failure names in `failures=` becomes:

`binding-parents`, `binding-pull-request`, `api-error`, `summary-missing`, `summary-ambiguous`, `summary-malformed`, `comment-edited-by-other`, `code-review-not-on-head`, `security-review-not-on-head`, `finding-missing`, `finding-unclassified`, `blocking-finding-raised`, `blocking-finding-repeated`, `codex-reports-unresolved`, `unresolved-blocking-finding`.

Two names are new: `blocking-finding-repeated` (R9d) and `codex-reports-unresolved` (R9c). The meaning of `blocking-finding-raised` changes to R9a below.

### 3.2 Pinned constants

The constants of the #17 plan section 3.4 are unchanged. Added:

- Receipt marker: the text `<!-- codex-review-receipt:v1 -->` anywhere in a body.
- Reviewed-commit line: a line of a body that matches the regular expression `^\*\*Reviewed commit:\*\* ` followed by a backtick, `([0-9a-f]{7,40})`, a backtick, and `\s*$`. Written as one Python raw string: `` r"^\*\*Reviewed commit:\*\* `([0-9a-f]{7,40})`\s*$" ``, applied per line.
- Security receipt text: `Codex Security Review`, the constant the script already uses for R9b.
- Time format: a string that matches `^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$`. Two such strings are compared as text.

### 3.3 Documentation edits

E1, docs/agents/factory-implementation.md "Escalation" item 2. Replace the text "and more strictly: a pull request on which Codex ever raised a P0 or P1 finding fails it, so that pull request merges only through Hari, and every Codex security finding fails it until resolved, whatever its badge ([decision 7438008023](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7438008023))." with:

> with these rules: a P0 or P1 finding fails it only while Codex raised it on the head commit and no Codex review of that commit after the session's answer has cleared it, or while Codex's latest completed review of the head reports unresolved findings, so Codex's own later review decides ([decision 7441572991](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/749#issuecomment-7441572991)); a P0 or P1 finding that Codex raises again on the same file after the session answered an earlier one fails it on every later head, so that pull request merges only through Hari; and every Codex security finding fails it until resolved, whatever its badge ([decision 7438008023](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7438008023)). A valid finding that Codex wrongly drops on its re-review of the head passes; decision 7441572991 accepts that risk by name.

E2, docs/agents/pull-requests.md rule 10, line 40 on the base commit. Replace the bullet "- P0 or P1: fix it, or answer `Not valid:` with evidence (rule 9). Rule 8's third paragraph still applies." with:

> - P0 or P1: fix it, or answer `Not valid:` with evidence (rule 9). Then resolve its review thread and request a new Codex review of the head: `@codex review` for a code finding, `@codex security review` for a security finding. When that review raises a P0 or P1 finding of the same kind on the same file again, or Codex's state line for that review reports `has_unresolved_findings` true, answer no further round: hand off to Hari under AGENTS.md GOVERNANCE "Handoffs", linking the findings and your replies. The `Codex review gate` fails such a pull request as `blocking-finding-repeated`, on every later head, or as `codex-reports-unresolved` (docs/agents/factory-implementation.md "Escalation" item 2). Rule 8's third paragraph still applies.

E3, AGENTS.md GOVERNANCE "Merge rule", line 53 on the base commit. Replace "- Codex's review raised no P0 or P1 finding, or each finding is resolved in a later commit and Codex has re-reviewed;" with:

> - Codex's review raised no P0 or P1 finding, or the implementing session fixed or answered each one under docs/agents/pull-requests.md rule 10 and Codex's later completed review of the head commit did not raise it again;

E3 exists because direction point 2 lets the session answer a finding with reasons, without a new commit, and then "Hari does nothing". The current bullet requires "resolved in a later commit", so without E3 an agent could not merge such a pull request even with the gate passing. AGENTS.md says "Never ask for the gate to be relaxed"; this edit applies Hari's own decision and asks for nothing beyond it.

## 4. Requirements

Notation as in the #17 plan: H is the pull request head SHA, N the pull request number. A finding is a Codex review comment kept by R7. Its kind is security when R9b's test calls it a security finding, otherwise code. "P0 or P1 finding" means a finding whose badge (#17 plan 3.4) is P0 or P1.

R18 Receipts. A receipt is one of:
- a review receipt: a Codex review, from the reviews list R9b reads, whose body contains the receipt marker. Its commit is its `commit_id`; its time is its `submitted_at`.
- a comment receipt: a Codex issue comment, from the list R4 reads, whose body contains the receipt marker and has a reviewed-commit line. Its commit matches a SHA when that SHA starts with the captured text; its time is its `created_at`.

A receipt's kind is security when its body contains `Codex Security Review`, otherwise code. A Codex item that lacks the marker, a comment that lacks the reviewed-commit line, and any item from another account are not receipts. A receipt whose time is not in the time format of 3.2 is not a receipt.

R19 Pushback. A pushback on a finding F is a review comment of N whose `in_reply_to_id` equals F's `id`, whose author is not the Codex account, whose `author_association` is `OWNER`, `MEMBER` or `COLLABORATOR` (the trusted set of AGENTS.md hard safety rule 12, without the Codex account), and whose `created_at` is in the time format. F is answered when it has at least one pushback.

R9a Raised on the head (replaces R9a of the #17 plan). For each P0 or P1 finding F: WHEN `original_commit_id` of F equals H AND no receipt clears F THEN F fails as `blocking-finding-raised`, with the comment `id`s in the detail line. A receipt clears F only WHEN all hold: its kind equals F's kind; its commit matches H; it is not F's own review (a review receipt whose `id` equals F's `pull_request_review_id` never clears F); F has a pushback; and F's `created_at`, that pushback's `created_at` and the receipt's time are all in the time format, with the receipt's time later than both. A finding whose `created_at` is not in the time format is never cleared. A receipt earlier than every pushback on F, such as a concurrent Codex run on the same head, never clears F. A P0 or P1 finding whose `original_commit_id` differs from H never fails under R9a; R5 and R6 require Codex's completed reviews of H, and R9c reads them. A finding that is a repeat under R9d is reported under R9d instead.

R9c Codex still reports unresolved. WHEN at least one P0 or P1 finding exists, of any commit, AND R4 found one well-formed state AND, for `code_review` or for `security_review`, `commit_sha` equals H, `status` equals `completed` and `has_unresolved_findings` is the JSON value `true` THEN `codex-reports-unresolved`, with the review kinds (`code`, `security`) in the detail line. `false`, `null` or an absent key makes no claim. With no P0 or P1 finding, R9c never fails, so R11 is unchanged.

R9d Repeat. A P0 or P1 finding G is a repeat WHEN an earlier P0 or P1 finding F exists with all of: F's `id` differs from G's; F has a pushback (R19); F's `created_at`, the `created_at` of a pushback on F and G's `created_at` are in the time format, and that pushback is earlier than G; F's `path` and G's `path` are equal strings; and F's kind equals G's kind. WHEN any finding is a repeat THEN `blocking-finding-repeated`, whatever G's `original_commit_id`, whatever receipt or pushback follows G, and whatever later commit is pushed. No later review clears it, so that pull request merges only through Hari (direction point 3). The detail line names G's `id` and the `id` of each such F.

R9b Security finding (changed only in its badge scope). The definition of a security finding and the resolution rule are as in the #17 plan. WHEN a security finding of any badge is unresolved under that rule THEN `unresolved-blocking-finding` ([decision 7438008023](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7438008023) point 1, "every Codex security finding blocks until resolved, whatever its badge"). On `main`, R9a of the #17 plan failed every security P0 or P1, so this keeps point 1 in force for them; a security P0 or P1 is also judged by R9a, R9c and R9d. Open question Q4 asks whether to loosen this.

R16 Edited by another account: unchanged, except that the Codex items it checks also include every receipt that clears a finding under R9a. An edited receipt fails as `comment-edited-by-other`.

R13 Result: unchanged. Every name of 3.1 fails the gate in enforce mode.

## 5. Invariants and safety rules

- The workflow, its trigger, its job and its permissions do not change (AGENTS.md hard safety rules 8 and 9). The script still writes nothing to GitHub.
- Fail closed: a missing, malformed or unexpected receipt never clears a finding, and no receipt clears a finding before a trusted pushback on it (R19). Every case the gate cannot judge stays a failure.
- A repeat (R9d) fails on every later head; only Hari's bypass merges that pull request.
- Only the Codex account (`user.id` 199175422, `user.type` `Bot`) can produce a receipt, a finding or a state line. Thread resolution is read only by R9b, as before. R9a never reads thread state, and R9c reads only Codex's own state line, so a thread resolved by the agent account cannot by itself make a P0 or P1 finding pass (issue constraint 1). It can change what Codex writes in the state line at its next review: see DA9.
- Residual accepted by name in decision 7441572991 point 2: a valid P0 or P1 finding that Codex drops on its re-review of the head passes.
- Residual named for Hari (Q2): a finding that Codex still counts on the head but neither re-posts nor reports as unresolved passes. PR #706 shows such a state: after the session left a P2 code finding unfixed with a reply, Codex's re-review of `ca585a3f` posted "Didn't find any major issues" and its state line read `has_any_findings` true, `has_unresolved_findings` false.
- The #17 residuals stay: deleting one of several findings of the same review, and DA1, DA2 and DA5 to DA6 of the #17 plan.

## 6. Test map

All tests stay in `scripts/tests/test_codex_review_gate.py` with the #17 plan's defaults (H, E, M, N = 7, enforce mode, clean summary, no review comments, no reviews). Added defaults for the tests below: a finding has `path` `scripts/a.py` and `created_at` `2026-12-05T10:00:00Z` where the case gives them; the state helper accepts `has_unresolved_findings` for each review, default `false` for code and `null` for security, as today. Expected output is the exact result line and exit status. `1111...1111` means H in full.

Receipt bodies, written with `\n` for a newline:

- RC (code comment receipt): `<!-- codex-review-receipt:v1 -->\n\nCodex Review: Didn't find any major issues.\n\n**Reviewed commit:** `1111111111`\n`
- RS (security comment receipt): `<!-- codex-review-receipt:v1 -->\n\n### Codex Security Review\n\nSecurity review completed. No security issues were found in this pull request.\n\n**Reviewed commit:** `1111111111`\n`
- RV (code review receipt body): `<!-- codex-review-receipt:v1 -->\n\n### Codex Review\n\n**Reviewed commit:** `1111111111`\n`

Changed tests (expected values change because R9a and R9b change; each change is required by decision 7441572991 or by keeping decision 7438008023 point 1 in force, not by the fixture rule):

| Test | Input | Expected on `main` | Expected after this plan |
|---|---|---|---|
| `test_p0_on_older_unresolved` | unchanged | `failures=blocking-finding-raised`, exit 1 | `codex-review-gate: PASS pr=7 head=1111...1111`, exit 0 |
| `test_p1_on_older_resolved` | unchanged | `failures=blocking-finding-raised`, detail names 103, exit 1 | `PASS`, exit 0; the detail assertion is removed with the failure |
| `test_security_p1_on_older_resolved` | unchanged | `failures=blocking-finding-raised`, exit 1 | `PASS`, exit 0 (R9b: thread resolved and commit E) |
| `test_security_p1_on_head_unresolved` | unchanged | `failures=blocking-finding-raised`, exit 1 | `failures=blocking-finding-raised,unresolved-blocking-finding`, exit 1 |

Unchanged tests whose expected values stay as on `main`: `test_p1_on_head_unresolved`, `test_p1_on_head_resolved`, `test_raised_and_unresolved_both`, `test_first_badge_wins`, `test_findings_with_summary_missing`, `test_comment_pagination`, and every other test of the #17 plan. Their P0 or P1 findings are on H with no pushback and no receipt, so R9a still fails them.

New tests. "Reply 201" means a review comment with `id` 201, `user.id` 2, `user.type` User, `author_association` `MEMBER`, `in_reply_to_id` 101 and the `created_at` the case gives.

| Test | Requirement | Input change from the default | Expected |
|---|---|---|---|
| `test_p1_on_head_cleared_by_comment_receipt` | R9a, R18, R19 | finding 101 P1 code on H, `created_at` 2026-12-05T10:00:00Z, `pull_request_review_id` 900; Codex review 900 body RV, `commit_id` H, `submitted_at` 2026-12-05T10:00:00Z; reply 201 at 2026-12-05T10:15:00Z; Codex issue comment 950 body RC, `created_at` 2026-12-05T10:30:00Z | `PASS`, exit 0 |
| `test_receipt_without_pushback` | R9a, R19 | as above without reply 201 | `failures=blocking-finding-raised`; detail names 101; exit 1 |
| `test_receipt_before_pushback` | R9a, R19 | as the first, reply 201 at 2026-12-05T10:45:00Z | `failures=blocking-finding-raised`, exit 1 |
| `test_receipt_same_second_as_pushback` | R9a | as the first, 950 `created_at` 2026-12-05T10:15:00Z | `failures=blocking-finding-raised`, exit 1 |
| `test_pushback_untrusted` | R19 | as the first, reply 201 `author_association` `NONE` | `failures=blocking-finding-raised`, exit 1 |
| `test_pushback_by_codex` | R19 | as the first, reply 201 by the Codex account | `failures=blocking-finding-raised`, exit 1 |
| `test_own_review_not_clearing` | R9a | as the first without comment 950, review 900 `submitted_at` 2026-12-05T10:20:00Z | `failures=blocking-finding-raised`, exit 1 |
| `test_receipt_other_commit` | R9a, R18 | as the first, RC with reviewed commit `2222222222` | `failures=blocking-finding-raised`, exit 1 |
| `test_receipt_prefix_seven` | R18 | as the first, RC with reviewed commit `1111111` | `PASS`, exit 0 |
| `test_receipt_prefix_six` | R18 | as the first, RC with reviewed commit `111111` | `failures=blocking-finding-raised`, exit 1 |
| `test_receipt_other_kind` | R9a, R18 | as the first, 950 body RS | `failures=blocking-finding-raised`, exit 1 |
| `test_receipt_other_author` | R18 | as the first, 950 `user.id` 2, `user.type` User | `failures=blocking-finding-raised`, exit 1 |
| `test_receipt_without_marker` | R18 | as the first, 950 body RC without its first line | `failures=blocking-finding-raised`, exit 1 |
| `test_receipt_bad_time` | R18 | as the first, 950 `created_at` `2026-12-05 10:30:00` | `failures=blocking-finding-raised`, exit 1 |
| `test_finding_without_created_at` | R9a | as the first, finding 101 has no `created_at` | `failures=blocking-finding-raised`, exit 1 |
| `test_cleared_by_later_review_receipt` | R9a, R18, R11 | as the first without comment 950; Codex review 902 body RV, `commit_id` H, `submitted_at` 2026-12-05T10:30:00Z; finding 130 P2 code on H, review 902, `created_at` 2026-12-05T10:30:00Z | `PASS`, exit 0 |
| `test_review_receipt_older_commit` | R9a, R18 | as above, review 902 `commit_id` E | `failures=blocking-finding-raised`, exit 1 |
| `test_security_p1_cleared_on_head_still_unresolved` | R9a, R9b | finding 105 P1 security on H, `created_at` 2026-12-05T10:00:00Z, thread resolved; a reply 202 as reply 201 but to 105, at 2026-12-05T10:15:00Z; Codex issue comment 951 body RS, `created_at` 2026-12-05T10:30:00Z | `failures=unresolved-blocking-finding`, exit 1 (R9b: commit H) |
| `test_security_p1_older_unresolved` | R9b | finding 106 P1 security on E, thread unresolved; state `security_review.has_unresolved_findings` null | `failures=unresolved-blocking-finding`, exit 1 |
| `test_repeat_same_path` | R9d | finding 101 P1 code on E, `created_at` 2026-12-05T09:00:00Z, path `scripts/a.py`; reply 201 at 2026-12-05T09:30:00Z; finding 131 P1 code on H, `created_at` 2026-12-05T10:00:00Z, path `scripts/a.py` | `failures=blocking-finding-repeated`; detail names 131 and 101; exit 1 |
| `test_repeat_cleared_still_fails` | R9d | as above, plus reply 203 as reply 201 but to 131, at 2026-12-05T10:15:00Z, and Codex issue comment 950 body RC, `created_at` 2026-12-05T10:30:00Z | `failures=blocking-finding-repeated`, exit 1 |
| `test_repeat_on_older_commit` | R9d | as `test_repeat_same_path`, 131 `original_commit_id` E | `failures=blocking-finding-repeated`, exit 1 |
| `test_repeat_needs_pushback` | R9d | as `test_repeat_same_path` without reply 201 | `failures=blocking-finding-raised`, exit 1 |
| `test_repeat_pushback_after_finding` | R9d | as `test_repeat_same_path`, reply 201 at 2026-12-05T10:05:00Z | `failures=blocking-finding-raised`, exit 1 |
| `test_repeat_untrusted_pushback` | R9d, R19 | as `test_repeat_same_path`, reply 201 `author_association` `NONE` | `failures=blocking-finding-raised`, exit 1 |
| `test_repeat_other_path` | R9d | as `test_repeat_same_path`, 131 path `scripts/b.py` | `failures=blocking-finding-raised`, exit 1 |
| `test_repeat_other_kind` | R9d | as `test_repeat_same_path`, 101 carries the security marker and its thread is resolved | `failures=blocking-finding-raised`, exit 1 |
| `test_repeat_and_new` | R9a, R9d, R13 | as `test_repeat_same_path`, plus finding 132 P1 code on H, `created_at` 2026-12-05T10:00:00Z, path `scripts/c.py` | `failures=blocking-finding-raised,blocking-finding-repeated`, exit 1 |
| `test_codex_reports_unresolved_code` | R9c | finding 103 P1 code on E, thread resolved; state `code_review.has_unresolved_findings` true | `failures=codex-reports-unresolved`; detail names `code`; exit 1 |
| `test_codex_reports_unresolved_security` | R9c | finding 103 as above; state `security_review.has_unresolved_findings` true | `failures=codex-reports-unresolved`; detail names `security`; exit 1 |
| `test_unresolved_without_p0_p1` | R9c, R11 | finding 107 P2 code on H, unresolved; state `code_review.has_unresolved_findings` true | `PASS`, exit 0 |
| `test_unresolved_off_head_no_claim` | R9c, R5 | finding 103 as above; state `code_review.commit_sha` E, `has_unresolved_findings` true | `failures=code-review-not-on-head`, exit 1 |
| `test_unresolved_false_no_claim` | R9c | finding 103 as above; both `has_unresolved_findings` false | `PASS`, exit 0 |
| `test_edited_receipt` | R16 | as `test_p1_on_head_cleared_by_comment_receipt`, comment 950's `userContentEdits` holds one `User` entry | `failures=comment-edited-by-other`, exit 1 |

Standing fixture rule (plan rule 2): when an existing test's fixture is rejected by a check this plan adds, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what this plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it. The cold review and Codex review check each listed change. Model: [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2. The four changed tests above are required by this plan, not by the fixture rule; the pull request description lists them for the "Code Review Rules" P1 on loosened assertions.

## 7. Deployment assumptions

Evidence below was read on 2026-12-05 through REST (`gh api`), from stored GitHub records of closed or open pull requests, on fresh connections, idle; no evidence was taken under load (plan rule 3). The sample is the 17 pull requests from #600 to #748 on which Codex left at least one finding comment; seven of them drew a P0 or P1 finding (#611, #619, #625, #653, #674, #743, #744). The counts are by script over that range.

DA7 Receipt form. Each completed Codex review that the session requests posts a receipt of R18: a review receipt when it has findings (for example review 6204110401 on #743, `commit_id` `46e8b999...`, and review 6204253354 on #744), and a comment receipt with a reviewed-commit line when it has none (comments 7241865953 on #619, 7414038629 on #706, 7252941219 on #639, and the security receipt 7440793933 on #743). Not every review posts one: the clean re-review of `526e5db2` on #744 and the clean review on #732 updated only the state line. Consequence: a finding on H that a clean review of H does not clear by a receipt keeps failing, and the pull request goes to Hari. This is a liveness risk only, covered by the fail-closed tests; it needs no acceptance by name.

DA8 Re-review of the same head. After a reply-only pushback, `@codex review` on an unchanged head starts a new review of that head and posts a receipt. Evidence: Codex does review one commit more than once. On #744, commit `e55b3a8798` got a clean security comment receipt (7441007404, 16:05:33Z) and then a security review with a finding (6204253354, 16:07:06Z), apparently from two security runs started by the session's code and security requests at 15:58:23Z and 15:58:24Z ([plan check 7441847216](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/749#issuecomment-7441847216) finding 2). No case was found of a re-review requested after a reply-only pushback. Liveness consequence if false: a reply-only pushback cannot clear a finding on the same head, and the pull request goes to Hari. Safety consequence of concurrent runs: in the reverse order, a clean receipt could follow a finding with no answer; R9a closes this by clearing only with a receipt later than a trusted pushback (`test_receipt_without_pushback`, `test_receipt_before_pushback`). A concurrent clean run that finishes after the pushback but started before it still clears; that is Codex's review of the head not raising the finding, within the risk decision 7441572991 point 2 accepts. Evidence taking as stated at the top of this section.

DA9 Meaning of `has_unresolved_findings`. Codex sets it at review time from whether its findings' threads are resolved, and does not refresh it when a thread is resolved later. Evidence, inference only: on #617 the state line's last update (12:17:03Z) says `true` with a P2 finding on the head, and `haripraghash-bot`, which cannot bypass the ruleset, merged it at 12:34:45Z, so its thread was resolved after that update if conversation resolution was required then ("Ruleset" row "Require conversation resolution"); #626 and #665 show the same state but were merged by Hari, who can bypass; on #639 and #706 it reads `false` with a finding the session had answered. No official page describes the field. Two consequences. Liveness: a session that resolves the thread after the re-review leaves `true` on H, and R9c fails the pull request; E2 therefore orders resolve before re-review. Safety: the agent account resolving a thread before the re-review can turn `true` into `false`; then only a re-posted finding (R9a) blocks. That is the residual of section 5 that Q2 asks Hari about. No test can cover it.

DA1, DA2, DA3, DA5 and DA6 of the #17 plan stay as accepted there. DA4 is unchanged: no new endpoint is read; receipts come from the issue-comment and review lists the gate already reads.

## 8. Question (d): routes

At the base commit `11f467c0849df9098914641a7a92c42d13cb4111`:

- `.NET verification` (required): `.github/workflows/dotnet-verification.yml` lines 137-142 install the pinned tool environment and then run `python3 -m unittest discover -s scripts/tests -p test_codex_review_gate.py -v`. The new tests live in that file and use only the standard library, as the current ones do. Accepts.
- `Lifecycle verification` (required): `infra/scripts/phase/tests/test_workflow.py` lines 856 and 989-990 pin the bytes of `dotnet-verification.yml`; this plan changes no workflow, so the pin holds. `infra/scripts/lifecycle/check-offline.sh` checks workflow triggers and permissions, which do not change. Accepts.
- `Codex review gate` (not required, decision 7441572991 point 3): its `pull_request` and `merge_group` runs of this pull request run the changed script from the pull request's own commit (#17 plan section 5, "Independence"). Report mode exits 0; enforce mode does not block the queue while the check is not required.
- `docs-advisory.yml`: advisory only.
- Merge queue: unchanged; group size 1 as the #17 plan requires.
- After merge, the required status check: Hari adds `Codex review gate` to the ruleset (section 10).
- Codex's hosted review: an external producer, not a route on `main`; DA7 to DA9.

## 9. Acceptance commands

A1 `python3 -m unittest discover -s scripts/tests -p test_codex_review_gate.py -v` exits 0 and lists every test named in section 6 and every test on `main` in that file.

A2 `python3 -m unittest discover -s infra/scripts/phase/tests -p test_workflow.py` exits 0.

A3 `git diff --name-only origin/main...HEAD` lists only the five files of section 2. `git diff origin/main...HEAD -- AGENTS.md docs/agents/` shows exactly edits E1, E2 and E3 and nothing else. `npm run check:docs` warnings are dispositioned under docs/agents/pull-requests.md rule 8.

A4 On this pull request, after Codex has completed both reviews of the final head, a run of the `Codex review gate` job for the `pull_request` event (a re-run of that job if the first ran before the review) prints `codex-review-gate: REPORT PASS pr=<this PR> head=<final head>`, or a `REPORT FAIL` naming only failures that the Codex comments at that head explain. A line naming `api-error` blocks the pull request: the implementer stops and hands off with the log. The run link goes in the PR description.

A5 The hosted `.NET verification` and `Lifecycle verification` checks pass on the final head (docs/agents/pull-requests.md "Verification gates" step 3).

## 10. Deferred work

1. Make `Codex review gate` a required status check. Evidence: decision 7441572991 point 3 holds it out until this pull request merges; #17 plan section 10 item 1 sets the same step. On the verdict path: no. Responsible: Hari, after merge. Completion evidence: a read of the live ruleset listing `Codex review gate`, and the next queued pull request's `merge_group` run printing `codex-review-gate: PASS`. Gate it blocks: G1 of docs/agents/factory-implementation.md "Merge autonomy".
2. Measure how often each new failure fires. Evidence: decision 7438008023 point 5 asked for measured frequency; this plan adds two failure names. On the verdict path: no. Responsible: the later plan of #17 that adds the escapes script (#17 plan section 10 item 2). Gate it blocks: none.

## 11. Size estimate

Estimate, 2026-12-05, based on the current script (435 lines) and test file (562 lines): script about 90 changed lines, tests about 330 added and 8 changed lines, the three documents 3 changed lines in total; 5 files, about 430 changed lines. Size is reported, not enforced.

## 12. Plan-check questions

(a) Runtime-sized work: none new. The receipts come from lists the gate already pages under R12 and R15 (cap 50 pages of 100, exhaustion `api-error`). R9d compares each failing finding with earlier findings; the count is bounded by the same page cap.

(b) Stricter than the parent plan: there is no parent plan. Against the #17 plan the change is looser by decision 7441572991. It is stricter in four places: R9d fails a repeat on every later head; R9c fails on Codex's own unresolved report once a P0 or P1 exists; R9a clears only after a trusted pushback (R19); and E2 makes the session hand off after one pushback round on a repeated finding. R9b is unchanged in effect: every security finding still blocks until resolved.

(c) Tests depending on code, data or behaviour neither on `main` nor in the pull request: none of the unit tests; each uses in-memory responses. The live behaviour they model is DA7 to DA9, including the order of Codex's runs on one head (DA8).

(d) Routes: section 8.

## 13. Sources

- GitHub REST, pull request reviews, https://docs.github.com/en/rest/pulls/reviews, read 2026-12-05 through a reader subagent: "List reviews for a pull request" returns `id`, `node_id`, `user`, `body`, `commit_id` and `submitted_at` (`submitted_at` is not required; a pending review has none). Create-review `commit_id`: "The SHA of the commit that needs a review."
- GitHub REST, pull request review comments, https://docs.github.com/en/rest/pulls/comments, read 2026-12-05: each item has `path`, `created_at` (date-time), `original_commit_id`, `commit_id`, `pull_request_review_id`, and `in_reply_to_id` on replies.
- GitHub REST, issue comments, https://docs.github.com/en/rest/issues/comments, read 2026-12-05: each item has `created_at` and `updated_at` (date-time).
- Repository records read 2026-12-05 through REST: the comments, reviews and pull requests cited in sections 5 and 7.
- The #17 plan, `items/17/plan-review-gate.md` at `07a1c5e0bb7b87b2d8adb4683134bbb35bd9e228`, and `scripts/codex-review-gate.py` at the base commit.

Tools: GitHub REST through `gh api`, git, and a web-fetch reader subagent for the documentation pages. No Kafka, librdkafka, Confluent.Kafka or Event Hubs behaviour is relied on (plan rule 1 does not apply).

## 14. Open questions for Hari

Q1 How "the same finding raised again" is recognised (issue constraint 2). This plan proposes R9d: a P0 or P1 finding on the head of the same kind, on the same file, as an earlier P0 or P1 finding that a non-Codex account answered in its thread. It is deterministic and does not miss a re-raise on the same file. It over-counts: on #653, Codex raised three P1s on `scripts/codex-mention-guard.py`, the session answered them, and Codex's next review raised three different P1s on the same file; R9d would call those repeats, so that pull request would go to Hari after one round. Alternatives: (b) any P0 or P1 after one pushback goes to Hari, simpler and stricter; (c) the same title text, which misses a reworded re-raise. Recommendation: (a), as written.

Q2 Accept by name the residual of section 5 and DA9: a finding that Codex still counts on the head but neither re-posts nor reports as unresolved passes, including when the agent account resolved its thread before the re-review. Alternative: R9c also fails on `has_any_findings` true; then a pull request that ever drew a P0 or P1 and keeps any finding Codex still counts, including a P2 left with a reason under rule 10, goes to Hari (#706's state would fail). Recommendation: accept; the residual is close to the one decision 7441572991 point 2 already accepts, and the alternative undoes much of the decision's aim.

Q3 Confirm that AGENTS.md "Merge rule" joins the scope with edit E3. Without it, a reply-only pushback that Codex accepts still needs Hari's merge, which contradicts "Hari does nothing" in direction point 2. Recommendation: include E3.

Q4 Should security findings of P0 or P1 be judged by Codex's later review alone? This plan keeps [decision 7438008023](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7438008023) point 1 in force: every security finding, whatever its badge, also needs R9b's resolution (thread resolved and raised on an earlier commit). So a security P0 or P1 raised on the head clears only with a new commit, even after a clean security re-review (`test_security_p1_cleared_on_head_still_unresolved`). Loosening it would let a reply-only pushback clear a security P0 or P1, as direction point 2 does for code findings. It would also make a security P1 easier to clear than a security P2 unless R9b were loosened too. Recommendation: keep point 1 as written; loosen only by a decision that names the security badges it covers.

## 15. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope of this plan, including any failure name, output line, pinned constant, file outside section 2, or the text of E1, E2 or E3; when acceptance A4 shows `api-error`; or when an open question above has no answer in a `## Decision` or `## Approval` on the issue.
