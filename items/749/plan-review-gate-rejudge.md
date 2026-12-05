# review-gate-rejudge contract-grade plan (issue #749)

Revision: r5

Changes since r4, applying [decision 7443456175](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/749#issuecomment-7443456175), which answers [handoff 7442678202](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/749#issuecomment-7442678202) on [check 7442667475](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/749#issuecomment-7442667475):

1. Point 1: R19 and R20 detect an edit of a trusted reply or review request from its GraphQL `lastEditedAt`, read by `node_id` as R16 does for Codex items, not from `updated_at`; a missing node counts as edited and a failed read is `api-error`. DA6 extends to these comments. Tests use `lastEditedAt`.
2. Point 2, the check's non-blocking notes: E1 and E2 say a repeat fails only while its pushback reply stands; E1 cites decision 7442457320 point 6 and no longer says "rules" twice; R9e tests give each fix reply its own `id`; a test covers a round with no valid time; section 8 says the `merge_group` run checks out the merge-group commit and lists the "Qualify verifier mutation runtime" step; section 11 is recomputed.
3. Base moved to `7386e2350eda769192353c314907fd2396768756`. The text E1 to E4 replace is unchanged there; section 8's line numbers are rebased.

Changes since r3 (in r4), applying [decision 7442457320](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/749#issuecomment-7442457320) points 1 to 7, which answers [handoff 7442370876](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/749#issuecomment-7442370876) on [check 7442356862](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/749#issuecomment-7442356862):

1. Point 1: `test_review_receipt_other_kind` expects `failures=blocking-finding-raised,unresolved-blocking-finding`.
2. Point 2: `docs/agents/factory.md` joins the scope for "Escapes" line 274 only (edit E4).
3. Points 3 and 4: E2 gains "Rule 6 applies first." and the check's text for its handoff sentence.
4. Point 5: a fix reply's commit must come after the finding's commit in the commits list (R19, DA11); section 5 names the residuals accepted by name.
5. Point 6: R9e counts one round per reviewed commit, that is, per distinct `original_commit_id` of the P0 or P1 findings.
6. Point 7: the check's minor notes: section 5's wording on edited receipts, `OWNER` and `COLLABORATOR` tests in the repeat case, and completion evidence for deferred item 2.
7. Base moved to `6367c1a72aa2c648a072648824ab82c74c90615c` (PRs #745 and #746 merged); section 8's line numbers are rebased and the new mutation-input route is added.

Changes since r2 (in r3), applying [decision 7442154684](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/749#issuecomment-7442154684) points 1 to 8:

1. Point 1: section 8's `.NET verification` bullet takes the handoff's literal text (the test file imports `yaml`). The `Lifecycle verification` bullet now names the bridge that runs the byte-pin test.
2. Point 2: E2 takes the replacement text of [check 7442009038](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/749#issuecomment-7442009038) finding 1, limited to Codex code findings, with point 5's rounds and pushback rule written into its last sentences.
3. Point 3: a receipt clears a finding only when it is later than a trusted Codex review request that follows the session's reply (R20, R9a). The remaining window is accepted by name (DA8).
4. Point 4: the boundary and fail-closed tests of the handoff are in section 6.
5. Point 5: R9d now fires only after a pushback reply, not after a fix reply; R19 classifies replies, fail-closed; new R9e fails a pull request whose fourth Codex review raises a P0 or P1 (`fix-rounds-exceeded`).
6. Points 6 to 8: DA9's residual is accepted by name; E3 is in scope; R9b keeps decision 7438008023 point 1. Section 14 states `None`.

Changes since r1 (in r2), answering [plan check 7441847216](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/749#issuecomment-7441847216): no receipt clears a finding before a trusted reply or from the finding's own review; DA8 rewritten; a repeat fails on every later head; R9b applies to every security finding.

Base commit: `7386e2350eda769192353c314907fd2396768756` (`main`, 2026-12-05). r1 to r3 were written against `11f467c0849df9098914641a7a92c42d13cb4111` and r4 against `6367c1a72aa2c648a072648824ab82c74c90615c`. Between `11f467c` and `7386e23`, `AGENTS.md`, `docs/agents/factory.md`, `docs/agents/factory-implementation.md`, `.github/workflows/dotnet-verification.yml`, `infra/scripts/phase/tests/test_workflow.py` and `scripts/mutation-gate-inputs.py` changed, and `scripts/gate-route.py` was added. The text this plan replaces in E1 to E4 is unchanged at `7386e23` (AGENTS.md line 53, factory.md line 274, pull-requests.md line 40, factory-implementation.md line 32); the workflow's line numbers moved (section 8). `scripts/codex-review-gate.py` and its test file are unchanged.

This plan changes the `Codex review gate` so that a P0 or P1 Codex finding blocks only while Codex's own latest review of the head says so. A finding that the implementing session fixed or answered, and that Codex's later review of the head did not raise again, no longer sends the pull request to Hari. The pull request goes to Hari when Codex raises a finding again after the session pushed back without a fix, when a fourth Codex review raises a P0 or P1, or when Codex's state line still reports unresolved findings. Security findings keep the #17 rule that they block until resolved, whatever their badge.

## 1. Goal and authority

Goal: replace requirement R9a of the approved #17 plan ("any P0 or P1 finding ever raised fails") with a rule under which Codex's later completed review of the head is the judge, as the direction in the issue body and decision 7442154684 set, keeping every other check of the gate. Hari stays out of routine work; no agent passes a guardrail by its own action alone; unclear cases fail safe (Hari's goal, recorded in decision 7442154684). The gate stays outside the required checks until this pull request merges.

Authority, in creation order:

1. Issue body (author `haripraghash-bot`; body text unchanged since the session's first read). Direction points 1 to 5 and the four constraints.
2. [Decision 7441572991](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/749#issuecomment-7441572991) (thumbs-up from `haripraghash` at or after its last edit, confirmed by `python3 scripts/decision-log.py --issue 749`, exit 0): (1) the issue is planned with the direction in its body, loosening [decision 7438008023](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7438008023) point 5; (2) "The residual risk is accepted by name: a valid P0 or P1 finding that Codex drops on its re-review of the head passes the gate."; (3) `Codex review gate` is not made a required status check until this issue's pull request merges; (4) planning starts now.
3. [Control action 7441588143](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/749#issuecomment-7441588143): records the thumbs-up check and starts this session. It carries no control-action marker line, so it changes no authority.
4. [Decision 7442154684](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/749#issuecomment-7442154684) (thumbs-up from `haripraghash` at or after its last edit, confirmed by `python3 scripts/decision-log.py --issue 749`, exit 0), answering [handoff 7442026026](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/749#issuecomment-7442026026): points 1 to 8 as listed under "Changes since r2"; point 9, this revision gets one fresh check and then returns to Hari, with no r4 without his answer.
5. [Control action 7442166544](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/749#issuecomment-7442166544): records the thumbs-up check and sends the decision to this session. No marker line; no authority.
6. [decision 7442457320](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/749#issuecomment-7442457320) (thumbs-up from `haripraghash` at or after its last edit, confirmed by `python3 scripts/decision-log.py --issue 749`, exit 0): points 1 to 7 as listed under "Changes since r3"; point 5 accepts by name the ordering assumption DA11 and two residuals (section 5); point 8, this revision gets one fresh check and returns to Hari, with no r5 without his answer.
7. [Control action 7442473907](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/749#issuecomment-7442473907): records the thumbs-up check. No marker line; no authority.
8. [decision 7443456175](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/749#issuecomment-7443456175) (no confirmation line: it makes edit detection exact and relaxes no gate; the extended DA6 is checked live by A4): points 1 and 2 as listed under "Changes since r4"; point 3, this revision gets one fresh check, then returns to Hari for approval.

Linked and adopted: [decision 7438008023](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7438008023), whose point 5 this plan loosens. Its points 1 to 4 stay in force.

Parent plan: none. The gate's current contract is the approved #17 plan, `items/17/plan-review-gate.md` at `07a1c5e0bb7b87b2d8adb4683134bbb35bd9e228` (r5), cited below as "the #17 plan". Every requirement of that plan not named in section 4 stays as it is on `main`.

No approved item plan exists for this issue, and the issue has no `ready-for-agent` label event (events read 2026-12-05). The plan is reserved to Hari under docs/agents/factory.md "Control session" "Plan approval" reserved items 1, 2 and 8.

Name of this pull request: `review-gate-rejudge`. The plan is one pull request; it is not a split.

## 2. Scope

Files allowed to change:

- `scripts/codex-review-gate.py` (requirements R9a to R9e, R16 and R18 to R20 of section 4, the failure order of 3.1, and the module docstring)
- `scripts/tests/test_codex_review_gate.py` (the tests of section 6, and the in-memory fake's support for the pull request commits list)
- `docs/agents/factory-implementation.md` (edit E1 of 3.3 only)
- `docs/agents/pull-requests.md` (edit E2 of 3.3 only)
- `AGENTS.md` (edit E3 of 3.3 only; decision 7442154684 point 7)
- `docs/agents/factory.md` (edit E4 of 3.3 only; decision 7442457320 point 2)

Paths that must not change: every other path, in particular every file under `.github/workflows/` and `docs/operations/workflows/`, `infra/scripts/phase/tests/test_workflow.py`, `CLAUDE.md`, `results/`, and every `expected.yaml`.

Out of scope: making `Codex review gate` a required status check (Hari, after merge; section 10), the live ruleset, the escapes metric and the merge workflow of #17, and any change to R1 to R8, R10 to R15 or R17 of the #17 plan.

## 3. External contracts

### 3.1 Output

The output lines of the #17 plan section 3.3 are unchanged. The fixed order of failure names in `failures=` becomes:

`binding-parents`, `binding-pull-request`, `api-error`, `summary-missing`, `summary-ambiguous`, `summary-malformed`, `comment-edited-by-other`, `code-review-not-on-head`, `security-review-not-on-head`, `finding-missing`, `finding-unclassified`, `blocking-finding-raised`, `blocking-finding-repeated`, `fix-rounds-exceeded`, `codex-reports-unresolved`, `unresolved-blocking-finding`.

Three names are new: `blocking-finding-repeated` (R9d), `fix-rounds-exceeded` (R9e) and `codex-reports-unresolved` (R9c). The meaning of `blocking-finding-raised` changes to R9a below.

### 3.2 Pinned constants

The constants of the #17 plan section 3.4 are unchanged. Added:

- Receipt marker: the text `<!-- codex-review-receipt:v1 -->` anywhere in a body.
- Reviewed-commit line: a line of a body that matches the Python raw string `` r"^\*\*Reviewed commit:\*\* `([0-9a-f]{7,40})`\s*$" ``, applied per line.
- Security receipt text: `Codex Security Review`, the constant the script already uses for R9b.
- Fix-reply line: the first line of a reply body, matched by the Python raw string `` r"^Fixed in `([0-9a-f]{7,40})`" `` at its start.
- Review-request lines: the first line of an issue comment body, with leading and trailing white space removed, equal to `@codex review` or to `@codex security review`.
- Trusted associations: `OWNER`, `MEMBER`, `COLLABORATOR` (AGENTS.md hard safety rule 12, without the Codex account).
- Time format: a string that matches `^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$`. Two such strings are compared as text.
- Fix-round limit: 3. A fourth reviewed commit on which Codex raises a P0 or P1 fails (decision 7442154684 point 5 and decision 7442457320 point 6; a governance choice by Hari, not a measurement).

### 3.3 Documentation edits

E1, docs/agents/factory-implementation.md "Escalation" item 2. Replace the text "and more strictly: a pull request on which Codex ever raised a P0 or P1 finding fails it, so that pull request merges only through Hari, and every Codex security finding fails it until resolved, whatever its badge ([decision 7438008023](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7438008023))." with:

> as follows: a P0 or P1 finding fails it only while Codex raised it on the head commit and no Codex review of that commit, requested after the session's reply, has cleared it, or while Codex's latest completed review of the head reports unresolved findings, so Codex's own later review decides ([decision 7441572991](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/749#issuecomment-7441572991)); a pull request fails it, so it merges only through Hari, on every later head when Codex has raised P0 or P1 findings on a fourth commit, and while the session's pushback reply stands when Codex raises a P0 or P1 finding again on the same file after that pushback ([decision 7442154684](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/749#issuecomment-7442154684); [decision 7442457320](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/749#issuecomment-7442457320) points 5 and 6); and every Codex security finding fails it until resolved, whatever its badge ([decision 7438008023](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7438008023)). A valid finding that Codex wrongly drops on its re-review of the head passes; decisions 7441572991 and 7442154684 accept that risk and its variants by name.

E2, docs/agents/pull-requests.md rule 10, line 40 on the base commit. Replace the bullet "- P0 or P1: fix it, or answer `Not valid:` with evidence (rule 9). Rule 8's third paragraph still applies." with:

> - P0 or P1: fix it, or answer `Not valid:` with evidence (rule 9). For a Codex code review finding, then resolve its review thread and request a new Codex code review of the head, in the form AGENTS.md hard safety rule 10 allows. Start a reply that reports a fix with `Fixed in` and the fixing commit's SHA in backticks, for example ``Fixed in `8d8c0f4`.``; the `Codex review gate` counts every other reply, and every edited reply, as a pushback. A new P0 or P1 after a fix is a further fix round: fix it and request a new review again, up to three fix rounds on the pull request. Rule 6 applies first. Answer no further round, and hand off to Hari under AGENTS.md GOVERNANCE "Handoffs", linking the findings and your replies, when a fourth Codex review raises a P0 or P1, when any Codex review raises a P0 or P1 code finding on the same file again after a pushback, or when Codex's state line for its latest completed review of the head reports `has_unresolved_findings` true. The `Codex review gate` fails such a pull request as `fix-rounds-exceeded` on every later head, as `blocking-finding-repeated` while the pushback reply stands, or as `codex-reports-unresolved` (docs/agents/factory-implementation.md "Escalation" item 2). Rule 8's third paragraph still applies.

E2 starts from the text of check 7442009038 finding 1 (decision 7442154684 point 2). Its sentence "When that review raises a P0 or P1 code finding on the same file again, ... answer no further round" is replaced by the fix-round and pushback sentences, because point 5 of the same decision replaces that rule. "Rule 6 applies first." and the handoff sentence are the literal texts of decision 7442457320 points 3 and 4. r5 changes the gate's failure clause at the end of E2 only to say that a repeat lasts while the pushback reply stands (decision 7443456175 point 2). E2 says "a fourth Codex review" where R9e counts reviewed commits; a session can therefore hand off before the gate would fail, never after.

E3, AGENTS.md GOVERNANCE "Merge rule", line 53 on the base commit. Replace "- Codex's review raised no P0 or P1 finding, or each finding is resolved in a later commit and Codex has re-reviewed;" with:

> - Codex's review raised no P0 or P1 finding, or the implementing session fixed or answered each one under docs/agents/pull-requests.md rule 10 and Codex's later completed review of the head commit did not raise it again;

E4, docs/agents/factory.md "Escapes", line 274 on the base commit (decision 7442457320 point 2). Replace "- A `Not valid:` reply does not clear a P0 or P1 for merge. The merge rule in AGENTS.md still applies, so a disputed finding waits for Hari." with:

> - A `Not valid:` reply clears a P0 or P1 for merge only as AGENTS.md "Merge rule" and docs/agents/pull-requests.md rule 10 set: Codex's later completed review of the head does not raise it again.

E3 exists because direction point 2 lets the session answer a finding with reasons, without a new commit, and then "Hari does nothing". AGENTS.md says "Never ask for the gate to be relaxed"; this edit applies Hari's own decision and asks for nothing beyond it.

## 4. Requirements

Notation as in the #17 plan: H is the pull request head SHA, N the pull request number. A finding is a Codex review comment kept by R7. Its kind is security when R9b's test calls it a security finding, otherwise code. "P0 or P1 finding" means a finding whose badge (#17 plan 3.4) is P0 or P1. A time is "valid" when it is a string in the time format of 3.2.

R18 Receipts. A receipt is one of:
- a review receipt: a Codex review, from the reviews list R9b reads, whose body contains the receipt marker and whose `submitted_at` is valid. Its commit is its `commit_id`; its time is its `submitted_at`.
- a comment receipt: a Codex issue comment, from the list R4 reads, whose body contains the receipt marker and has a reviewed-commit line, and whose `created_at` is valid. Its commit matches a SHA when that SHA starts with the captured text; its time is its `created_at`.

A receipt's kind is security when its body contains `Codex Security Review`, otherwise code. Any other item is not a receipt.

R19 Replies and their class. A trusted reply to a finding F is a review comment of N whose `in_reply_to_id` equals F's `id`, whose author is not the Codex account, whose `author_association` is a trusted association (3.2), and whose `created_at` is valid. A trusted reply is a fix reply WHEN all hold: it is not edited (below); its body's first line matches the fix-reply line; exactly one commit in the commits list of N (`GET /repos/{repo}/pulls/{N}/commits`, read once per run after R7 and paged as R15 sets) has a `sha` that starts with the captured text; F's `original_commit_id` is the `sha` of a commit in that list; and the named commit's position in the list is after that commit's (decision 7442457320 point 5; DA11). Every other trusted reply is a pushback reply, including one the script cannot classify (decision 7442154684 point 5, fail-closed).

Edited (R19, R20; decision 7443456175 point 1). A trusted reply or a candidate review request is edited WHEN the GraphQL object found by its REST `node_id`, with the query R16 uses, is not found, or has `lastEditedAt` set (not null). A failed GraphQL request, or a response with an `errors` array, is `api-error` under R12. `updated_at` is not read. The script reads this only for trusted replies whose first line matches the fix-reply line and for issue comments that would otherwise be review requests.

R20 Review requests. A review request is an issue comment of N, from the list R4 reads, whose author is not the Codex account, whose `author_association` is a trusted association, whose `created_at` is valid, that is not edited (R19), and whose first line is a review-request line (3.2).

R9a Raised on the head (replaces R9a of the #17 plan). For each P0 or P1 finding F that is not a repeat under R9d: WHEN `original_commit_id` of F equals H AND no receipt clears F THEN `blocking-finding-raised`, with the comment `id`s in the detail line. A receipt clears F only WHEN all hold: its kind equals F's kind; its commit matches H; it is not F's own review (a review receipt whose `id` equals F's `pull_request_review_id` never clears F); F's `created_at` is valid; F has a trusted reply P; a review request Q exists whose time is later than P's `created_at`; and the receipt's time is later than Q's `created_at` (decision 7442154684 point 3). A P0 or P1 finding whose `original_commit_id` differs from H never fails under R9a; R5 and R6 require Codex's completed reviews of H, and R9c reads them.

R9c Codex still reports unresolved. WHEN at least one P0 or P1 finding exists, of any commit, AND R4 found one well-formed state AND, for `code_review` or for `security_review`, `commit_sha` equals H, `status` equals `completed` and `has_unresolved_findings` is the JSON value `true` THEN `codex-reports-unresolved`, with the review kinds (`code`, `security`) in the detail line. Any other value, including `false`, `null`, an absent key and the string `"true"`, makes no claim. With no P0 or P1 finding, R9c never fails, so R11 is unchanged.

R9d Repeat after a pushback. A P0 or P1 finding G is a repeat WHEN an earlier P0 or P1 finding F exists with all of: F's `id` differs from G's; F's and G's `created_at` are valid and F's is earlier; F has a pushback reply (R19) whose `created_at` is earlier than G's; F's `path` and G's `path` are equal strings; and F's kind equals G's kind. WHEN any finding is a repeat THEN `blocking-finding-repeated`, whatever G's `original_commit_id`, whatever receipt or reply follows G, and whatever later commit is pushed (direction point 3; decision 7442154684 point 5). The detail line names G's `id` and the `id` of each such F. A P0 or P1 after a fix reply only is not a repeat; R9e counts it as a further round.

R9e Fix rounds. A round is a distinct `original_commit_id` among the P0 or P1 findings, code and security together: one round per reviewed commit (decision 7442457320 point 6). WHEN the pull request has more than 3 rounds THEN `fix-rounds-exceeded`, with the `id`s of the P0 or P1 findings of the fourth and later rounds in the detail line, whatever later receipt, reply or commit follows. Rounds are ordered by the earliest valid `created_at` of their findings; a round with no valid time is ordered last.

R9b Security finding (changed only in its badge scope). The definition of a security finding and the resolution rule are as in the #17 plan. WHEN a security finding of any badge is unresolved under that rule THEN `unresolved-blocking-finding` ([decision 7438008023](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7438008023) point 1; kept by decision 7442154684 point 8). So a security P0 or P1 raised on the head clears only with a new commit. A security P0 or P1 is also judged by R9a, R9c, R9d and R9e.

R16 Edited by another account: unchanged, except that the Codex items it checks also include every receipt that clears a finding under R9a. An edited receipt fails as `comment-edited-by-other`.

R12 API failure: unchanged; it also covers the commits list of R19.

R13 Result: unchanged. Every name of 3.1 fails the gate in enforce mode.

## 5. Invariants and safety rules

- The workflow, its trigger, its job and its permissions do not change (AGENTS.md hard safety rules 8 and 9). The script still writes nothing to GitHub.
- Fail closed: a missing, malformed or unexpected receipt, and a malformed, edited or untrusted reply or request, never clears a finding; a reply the script cannot classify as a fix is a pushback. A receipt edited by another account fails the gate under R16. Every case the gate cannot judge stays a failure.
- No agent passes the gate by its own action alone. Clearing needs a receipt from the Codex account; the agent's reply and request only open the window for one. A fourth round (R9e) fails on every later head. A repeat (R9d) fails on every later head while the pushback reply that makes it a repeat exists and is classified as a pushback; two agent actions can remove it, and decision 7442457320 point 5 accepts both by name: (a) the agent account deletes its own pushback reply, which the gate cannot see; (b) the agent starts a reply with "Fixed in" and any commit of the pull request that comes after the finding's commit, whether or not it fixes the finding. Both stay bounded by R9e, and a pass still needs Codex's later review not to raise the finding.
- Only the Codex account (`user.id` 199175422, `user.type` `Bot`) can produce a receipt, a finding or a state line. Thread resolution is read only by R9b, as before. R9a, R9d and R9e never read thread state, so a thread resolved by the agent account cannot by itself make a P0 or P1 finding pass (issue constraint 1). It can change what Codex writes in the state line at its next review (DA9).
- Residual accepted by name in decision 7441572991 point 2: a valid P0 or P1 finding that Codex drops on its re-review of the head passes.
- Residual accepted by name in decision 7442154684 point 3: a Codex run that started before the session's review request and finished after it can still clear a finding.
- Residual accepted by name in decision 7442154684 point 6: a finding Codex still counts on the head but neither re-posts nor reports as unresolved passes, including when the agent account resolved its thread first. PR #706 shows such a state: Codex's re-review of `ca585a3f` posted "Didn't find any major issues" while its state line read `has_any_findings` true, `has_unresolved_findings` false.
- A fix reply's commit is checked only for being a commit of the pull request after the finding's own commit; the script does not judge whether it fixes the finding. Codex's next review does that.
- The #17 residuals stay: deleting one of several findings of the same review, and DA1, DA2 and DA5 to DA6 of the #17 plan.

## 6. Test map

All tests stay in `scripts/tests/test_codex_review_gate.py` with the #17 plan's defaults (H, E, M, N = 7, enforce mode, clean summary, no review comments, no reviews). Added defaults: the commits list of N holds one commit with `sha` H; a finding has `path` `scripts/a.py` and `created_at` 2026-12-05T10:00:00Z where the case gives them; the state helper accepts `has_unresolved_findings` for each review, default `false` for code and `null` for security, as today. Expected output is the exact result line and exit status. `1111...1111` means H in full. F5 = `5555555555555555555555555555555555555555`, F6 = `6666666666666666666666666666666666666666`, F7 = `7777777777777777777777777777777777777777`.

Bodies, written with `\n` for a newline:

- RC (code comment receipt): `<!-- codex-review-receipt:v1 -->\n\nCodex Review: Didn't find any major issues.\n\n**Reviewed commit:** `1111111111`\n`
- RS (security comment receipt): `<!-- codex-review-receipt:v1 -->\n\n### Codex Security Review\n\nSecurity review completed. No security issues were found in this pull request.\n\n**Reviewed commit:** `1111111111`\n`
- RV (code review receipt body): `<!-- codex-review-receipt:v1 -->\n\n### Codex Review\n\n**Reviewed commit:** `1111111111`\n`
- PB (pushback reply body): `Not valid: the approved plan sets this.`
- FX5 (fix reply body): `Fixed in `5555555`.` and likewise FX6 and FX7 with `6666666` and `7777777`.
- RQ (review request body): `@codex review\n\n---\nfooter`

"Reply 201" is a review comment with `id` 201, `user.id` 2, `user.type` User, `author_association` `MEMBER`, `in_reply_to_id` 101, body PB, `created_at` and `updated_at` both the time the case gives, and a GraphQL object found by its `node_id` with `lastEditedAt` null. "Request 960" is an issue comment with `id` 960, `user.id` 2, `user.type` User, `author_association` `MEMBER`, body RQ, `created_at` and `updated_at` both the time the case gives, and a GraphQL object found by its `node_id` with `lastEditedAt` null.

Changed tests (expected values change because R9a and R9b change; each change is required by decision 7441572991 or by decision 7438008023 point 1 as kept by decision 7442154684 point 8, not by the fixture rule):

| Test | Input | Expected on `main` | Expected after this plan |
|---|---|---|---|
| `test_p0_on_older_unresolved` | unchanged | `failures=blocking-finding-raised`, exit 1 | `codex-review-gate: PASS pr=7 head=1111...1111`, exit 0 |
| `test_p1_on_older_resolved` | unchanged | `failures=blocking-finding-raised`, detail names 103, exit 1 | `PASS`, exit 0; the detail assertion is removed with the failure |
| `test_security_p1_on_older_resolved` | unchanged | `failures=blocking-finding-raised`, exit 1 | `PASS`, exit 0 (R9b: thread resolved and commit E) |
| `test_security_p1_on_head_unresolved` | unchanged | `failures=blocking-finding-raised`, exit 1 | `failures=blocking-finding-raised,unresolved-blocking-finding`, exit 1 |

Unchanged tests whose expected values stay as on `main`: `test_p1_on_head_unresolved`, `test_p1_on_head_resolved`, `test_raised_and_unresolved_both`, `test_first_badge_wins`, `test_findings_with_summary_missing`, `test_comment_pagination`, and every other test of the #17 plan. Their P0 or P1 findings are on H with no reply and no receipt, so R9a still fails them.

New tests, clearing (R9a, R18, R19, R20). "The first case" is the first row.

| Test | Input change from the default | Expected |
|---|---|---|
| `test_p1_on_head_cleared_by_comment_receipt` | finding 101 P1 code on H, `created_at` 2026-12-05T10:00:00Z, `pull_request_review_id` 900; Codex review 900 body RV, `commit_id` H, `submitted_at` 2026-12-05T10:00:00Z; reply 201 at 2026-12-05T10:15:00Z; request 960 at 2026-12-05T10:20:00Z; Codex issue comment 950 body RC, `created_at` 2026-12-05T10:30:00Z | `PASS`, exit 0 |
| `test_receipt_without_reply` | the first case without reply 201 | `failures=blocking-finding-raised`; detail names 101; exit 1 |
| `test_receipt_without_request` | the first case without request 960 | `failures=blocking-finding-raised`, exit 1 |
| `test_request_before_reply` | the first case, request 960 at 2026-12-05T10:10:00Z | `failures=blocking-finding-raised`, exit 1 |
| `test_request_same_second_as_reply` | the first case, request 960 at 2026-12-05T10:15:00Z | `failures=blocking-finding-raised`, exit 1 |
| `test_receipt_same_second_as_request` | the first case, 950 `created_at` 2026-12-05T10:20:00Z | `failures=blocking-finding-raised`, exit 1 |
| `test_receipt_before_request` | the first case, request 960 at 2026-12-05T10:35:00Z | `failures=blocking-finding-raised`, exit 1 |
| `test_request_security_form` | the first case, request 960 body `@codex security review` | `PASS`, exit 0 |
| `test_request_other_text` | the first case, request 960 body `please @codex review` | `failures=blocking-finding-raised`, exit 1 |
| `test_request_untrusted` | the first case, request 960 `author_association` `NONE` | `failures=blocking-finding-raised`, exit 1 |
| `test_request_edited` | the first case, request 960 `lastEditedAt` 2026-12-05T10:25:00Z | `failures=blocking-finding-raised`, exit 1 |
| `test_request_updated_at_only` | the first case, request 960 `updated_at` 2026-12-05T10:20:32Z, `lastEditedAt` null | `PASS`, exit 0 |
| `test_request_node_missing` | the first case, no GraphQL object has request 960's `node_id` | `failures=blocking-finding-raised`, exit 1 |
| `test_request_edit_read_error` | the first case, the GraphQL read for request 960's `node_id` returns an `errors` array | `failures=api-error`, exit 1 |
| `test_reply_untrusted` | the first case, reply 201 `author_association` `NONE` | `failures=blocking-finding-raised`, exit 1 |
| `test_reply_by_codex` | the first case, reply 201 by the Codex account | `failures=blocking-finding-raised`, exit 1 |
| `test_reply_owner` | the first case, reply 201 `author_association` `OWNER` | `PASS`, exit 0 |
| `test_reply_collaborator` | the first case, reply 201 `author_association` `COLLABORATOR` | `PASS`, exit 0 |
| `test_reply_bad_time` | the first case, reply 201 `created_at` `2026-12-05 10:15:00` | `failures=blocking-finding-raised`, exit 1 |
| `test_own_review_not_clearing` | the first case without comment 950, review 900 `submitted_at` 2026-12-05T10:40:00Z | `failures=blocking-finding-raised`, exit 1 |
| `test_receipt_other_commit` | the first case, RC with reviewed commit `2222222222` | `failures=blocking-finding-raised`, exit 1 |
| `test_receipt_prefix_seven` | the first case, RC with reviewed commit `1111111` | `PASS`, exit 0 |
| `test_receipt_prefix_six` | the first case, RC with reviewed commit `111111` | `failures=blocking-finding-raised`, exit 1 |
| `test_receipt_other_kind` | the first case, 950 body RS | `failures=blocking-finding-raised`, exit 1 |
| `test_receipt_other_author` | the first case, 950 `user.id` 2, `user.type` User | `failures=blocking-finding-raised`, exit 1 |
| `test_receipt_without_marker` | the first case, 950 body RC without its first line | `failures=blocking-finding-raised`, exit 1 |
| `test_receipt_bad_time` | the first case, 950 `created_at` `2026-12-05 10:30:00` | `failures=blocking-finding-raised`, exit 1 |
| `test_finding_without_created_at` | the first case, finding 101 has no `created_at` | `failures=blocking-finding-raised`, exit 1 |
| `test_cleared_by_later_review_receipt` | the first case without comment 950; Codex review 902 body RV, `commit_id` H, `submitted_at` 2026-12-05T10:30:00Z; finding 130 P2 code on H, review 902, `created_at` 2026-12-05T10:30:00Z | `PASS`, exit 0 |
| `test_review_receipt_older_commit` | as above, review 902 `commit_id` E | `failures=blocking-finding-raised`, exit 1 |
| `test_review_receipt_no_submitted_at` | as `test_cleared_by_later_review_receipt`, review 902 without `submitted_at` | `failures=blocking-finding-raised`, exit 1 |
| `test_review_receipt_bad_submitted_at` | as `test_cleared_by_later_review_receipt`, review 902 `submitted_at` `2026-12-05 10:30:00` | `failures=blocking-finding-raised`, exit 1 |
| `test_review_receipt_other_author` | as `test_cleared_by_later_review_receipt`, review 902 `user.id` 2, `user.type` User | `failures=blocking-finding-raised`, exit 1 |
| `test_review_receipt_other_kind` | as `test_cleared_by_later_review_receipt`, review 902 body RV with `### Codex Security Review` in place of `### Codex Review` | `failures=blocking-finding-raised,unresolved-blocking-finding`, exit 1 (finding 130 is then a security finding on H) |
| `test_security_p1_cleared_on_head_still_unresolved` | finding 105 P1 security on H, `created_at` 2026-12-05T10:00:00Z, thread resolved; reply 202 as reply 201 but to 105, at 2026-12-05T10:15:00Z; request 960 at 2026-12-05T10:20:00Z; Codex issue comment 951 body RS, `created_at` 2026-12-05T10:30:00Z | `failures=unresolved-blocking-finding`, exit 1 (R9b: commit H) |
| `test_security_p1_older_unresolved` | finding 106 P1 security on E, thread unresolved; state `security_review.has_unresolved_findings` null | `failures=unresolved-blocking-finding`, exit 1 |
| `test_edited_receipt` | the first case, comment 950's `userContentEdits` holds one `User` entry | `failures=comment-edited-by-other`, exit 1 |

New tests, repeats and reply classes (R9d, R19). "The repeat case" is: finding 101 P1 code on E, `created_at` 2026-12-05T09:00:00Z, path `scripts/a.py`, review 901; reply 201 at 2026-12-05T09:30:00Z; finding 131 P1 code on H, `created_at` 2026-12-05T10:00:00Z, path `scripts/a.py`, review 902.

| Test | Input change | Expected |
|---|---|---|
| `test_repeat_same_path` | the repeat case | `failures=blocking-finding-repeated`; detail names 131 and 101; exit 1 |
| `test_repeat_cleared_still_fails` | the repeat case, plus reply 203 as reply 201 but to 131, at 2026-12-05T10:15:00Z, request 960 at 2026-12-05T10:20:00Z, and Codex issue comment 950 body RC, `created_at` 2026-12-05T10:30:00Z | `failures=blocking-finding-repeated`, exit 1 |
| `test_repeat_on_older_commit` | the repeat case, 131 `original_commit_id` E | `failures=blocking-finding-repeated`, exit 1 |
| `test_repeat_needs_reply` | the repeat case without reply 201 | `failures=blocking-finding-raised`, exit 1 |
| `test_repeat_reply_after_finding` | the repeat case, reply 201 at 2026-12-05T10:05:00Z | `failures=blocking-finding-raised`, exit 1 |
| `test_repeat_reply_same_second` | the repeat case, reply 201 at 2026-12-05T10:00:00Z | `failures=blocking-finding-raised`, exit 1 |
| `test_repeat_reply_bad_time` | the repeat case, reply 201 `created_at` `2026-12-05 09:30:00` | `failures=blocking-finding-raised`, exit 1 |
| `test_repeat_earlier_finding_bad_time` | the repeat case, finding 101 `created_at` `2026-12-05 09:00:00` | `failures=blocking-finding-raised`, exit 1 |
| `test_repeat_untrusted_reply` | the repeat case, reply 201 `author_association` `NONE` | `failures=blocking-finding-raised`, exit 1 |
| `test_repeat_owner_reply` | the repeat case, reply 201 `author_association` `OWNER` | `failures=blocking-finding-repeated`, exit 1 |
| `test_repeat_collaborator_reply` | the repeat case, reply 201 `author_association` `COLLABORATOR` | `failures=blocking-finding-repeated`, exit 1 |
| `test_repeat_other_path` | the repeat case, 131 path `scripts/b.py` | `failures=blocking-finding-raised`, exit 1 |
| `test_repeat_other_kind` | the repeat case, 101 carries the security marker and its thread is resolved | `failures=blocking-finding-raised`, exit 1 |
| `test_repeat_and_new` | the repeat case, plus finding 132 P1 code on H, `created_at` 2026-12-05T10:00:00Z, path `scripts/c.py`, review 902 | `failures=blocking-finding-raised,blocking-finding-repeated`, exit 1 |
| `test_after_fix_is_round` | the repeat case, reply 201 body FX5, commits list [E, F5, H] | `failures=blocking-finding-raised`, exit 1 |
| `test_after_fix_cleared` | as `test_after_fix_is_round`, plus reply 203 as reply 201 but to 131 with body PB at 2026-12-05T10:15:00Z, request 960 at 2026-12-05T10:20:00Z, Codex issue comment 950 body RC at 2026-12-05T10:30:00Z | `PASS`, exit 0 |
| `test_fix_reply_unknown_commit` | the repeat case, reply 201 body FX5, commits list [E, H] | `failures=blocking-finding-repeated`, exit 1 |
| `test_fix_reply_names_finding_commit` | the repeat case, reply 201 body `Fixed in `2222222`.`, commits list [E, H] | `failures=blocking-finding-repeated`, exit 1 |
| `test_fix_reply_ambiguous_prefix` | the repeat case, reply 201 body FX5, commits list [E, `5555555a` + 32 zeros, `5555555b` + 32 zeros, H] | `failures=blocking-finding-repeated`, exit 1 |
| `test_fix_reply_not_first_line` | the repeat case, reply 201 body `Thanks.\nFixed in `5555555`.`, commits list [E, F5, H] | `failures=blocking-finding-repeated`, exit 1 |
| `test_fix_reply_commit_before_finding` | the repeat case, reply 201 body FX5, commits list [F5, E, H] | `failures=blocking-finding-repeated`, exit 1 |
| `test_fix_reply_finding_commit_not_listed` | the repeat case, reply 201 body FX5, commits list [F5, H] | `failures=blocking-finding-repeated`, exit 1 |
| `test_fix_reply_edited` | as `test_after_fix_is_round`, reply 201 `lastEditedAt` 2026-12-05T09:45:00Z | `failures=blocking-finding-repeated`, exit 1 |
| `test_fix_reply_updated_at_only` | as `test_after_fix_is_round`, reply 201 `updated_at` 2026-12-05T09:30:01Z, `lastEditedAt` null | `failures=blocking-finding-raised`, exit 1 |
| `test_fix_reply_node_missing` | as `test_after_fix_is_round`, no GraphQL object has reply 201's `node_id` | `failures=blocking-finding-repeated`, exit 1 |
| `test_fix_reply_edit_read_error` | as `test_after_fix_is_round`, the GraphQL read for reply 201's `node_id` returns an `errors` array | `failures=api-error`, exit 1 |
| `test_fix_and_pushback_replies` | as `test_after_fix_is_round`, plus reply 204 as reply 201 (body PB) at 2026-12-05T09:40:00Z | `failures=blocking-finding-repeated`, exit 1 |
| `test_commits_list_http_500` | as `test_after_fix_is_round`, the commits list returns 500 | `failures=api-error`, exit 1 |

New tests, fix rounds (R9e). C1 = `aaaa...aaaa`, C2 = `bbbb...bbbb`, C3 = `cccc...cccc`, C4 = `dddd...dddd` (40 characters each). In each case the commits list is [C1, F5, C2, F6, C3, F7, C4, H]; every P0 or P1 finding is a code finding with one fix reply, as reply 201 but with `id` equal to the finding's `id` plus 1000 and `in_reply_to_id` the finding's `id`, at 2026-12-05T09:05:00Z, naming a listed commit after its own; the paths differ, so no repeat or R9a failure applies. FXH is `Fixed in `1111111`.`.

| Test | Input change | Expected |
|---|---|---|
| `test_three_rounds_pass` | findings 141, 142, 143 P1 on C1, C2, C3, reviews 911, 912, 913, `created_at` 09:00, 09:10, 09:20 on 2026-12-05, paths `scripts/a.py`, `scripts/b.py`, `scripts/c.py`, fix replies FX5, FX6, FX7 | `PASS`, exit 0 |
| `test_fourth_round_fails` | as above, plus finding 144 P1 on C4, review 914, `created_at` 2026-12-05T09:30:00Z, path `scripts/d.py`, fix reply FXH | `failures=fix-rounds-exceeded`; detail names 144; exit 1 |
| `test_fourth_round_on_head_cleared_still_fails` | as `test_three_rounds_pass`, plus finding 144 P1 on H, review 914, `created_at` 2026-12-05T09:30:00Z, path `scripts/d.py`, with a reply PB at 2026-12-05T09:35:00Z, request 960 at 2026-12-05T09:40:00Z and Codex issue comment 950 body RC at 2026-12-05T09:50:00Z | `failures=fix-rounds-exceeded`, exit 1 |
| `test_one_commit_many_reviews_is_one_round` | findings 141 to 144 P1, all on C1, reviews 911 to 914, paths `scripts/a.py` to `scripts/d.py`, fix replies FX5 | `PASS`, exit 0 |
| `test_code_and_security_same_commit_one_round` | as `test_three_rounds_pass`, plus finding 146 P1 security on C3, review 916, path `scripts/e.py`, thread resolved, fix reply FX7 | `PASS`, exit 0 |
| `test_p2_commits_not_rounds` | as `test_three_rounds_pass`, plus finding 145 P2 code on C4, review 915 | `PASS`, exit 0 |
| `test_rounds_one_review_four_commits` | findings 141 to 144 P1 on C1 to C4, all review 911, paths `scripts/a.py` to `scripts/d.py`, fix replies FX5, FX6, FX7, FXH | `failures=fix-rounds-exceeded`, exit 1 |
| `test_round_without_time_ordered_last` | findings 141, 142, 143 as in `test_three_rounds_pass`, plus finding 140 P1 on C4, review 910, no `created_at`, path `scripts/e.py`, fix reply FXH | `failures=fix-rounds-exceeded`; detail names 140 and none of 141, 142, 143; exit 1 |

New tests, Codex's unresolved report (R9c):

| Test | Input change | Expected |
|---|---|---|
| `test_codex_reports_unresolved_code` | finding 103 P1 code on E, thread resolved; state `code_review.has_unresolved_findings` true | `failures=codex-reports-unresolved`; detail names `code`; exit 1 |
| `test_codex_reports_unresolved_security` | finding 103 as above; state `security_review.has_unresolved_findings` true | `failures=codex-reports-unresolved`; detail names `security`; exit 1 |
| `test_unresolved_without_p0_p1` | finding 107 P2 code on H, unresolved; state `code_review.has_unresolved_findings` true | `PASS`, exit 0 |
| `test_unresolved_off_head_no_claim` | finding 103 as above; state `code_review.commit_sha` E, `has_unresolved_findings` true | `failures=code-review-not-on-head`, exit 1 |
| `test_unresolved_false_no_claim` | finding 103 as above; both `has_unresolved_findings` false | `PASS`, exit 0 |
| `test_unresolved_null_no_claim` | finding 103 as above; both `has_unresolved_findings` null | `PASS`, exit 0 |
| `test_unresolved_absent_no_claim` | finding 103 as above; both review objects without the `has_unresolved_findings` key | `PASS`, exit 0 |
| `test_unresolved_string_no_claim` | finding 103 as above; `code_review.has_unresolved_findings` the string `"true"` | `PASS`, exit 0 |

Standing fixture rule (plan rule 2): when an existing test's fixture is rejected by a check this plan adds, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what this plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it. The cold review and Codex review check each listed change. Model: [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2. The four changed tests above are required by this plan, not by the fixture rule; the pull request description lists them for the "Code Review Rules" P1 on loosened assertions.

## 7. Deployment assumptions

Evidence below was read on 2026-12-05 through REST (`gh api`), from stored GitHub records of closed or open pull requests, on fresh connections, idle; no evidence was taken under load (plan rule 3). The sample is the 17 pull requests from #600 to #748 on which Codex left at least one finding comment; seven of them drew a P0 or P1 finding (#611, #619, #625, #653, #674, #743, #744). The counts are by script over that range.

DA7 Receipt form. Each completed Codex review that the session requests posts a receipt of R18: a review receipt when it has findings (for example review 6204110401 on #743 and review 6204253354 on #744), and a comment receipt with a reviewed-commit line when it has none (comments 7241865953 on #619, 7414038629 on #706, 7252941219 on #639, and the security receipt 7440793933 on #743). [Check 7442009038](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/749#issuecomment-7442009038) found all 126 Codex receipt comments on pull requests #600 to #748 in this form. Not every review posts one: the clean re-review of `526e5db2` on #744 and the clean review on #732 updated only the state line. Consequence: a finding on H that no receipt clears keeps failing, and the pull request goes to Hari. Liveness only, covered by the fail-closed tests.

DA8 Re-review of the same head. After a reply, a review request on an unchanged head starts a new review of that head and posts a receipt. Evidence: Codex reviews one commit more than once: on #744, commit `e55b3a8798` got a clean security comment receipt (7441007404, 16:05:33Z) and then a security review with a finding (6204253354, 16:07:06Z), after requests at 15:58:23Z and 15:58:24Z. No case was found of a re-review requested after a reply-only pushback. Liveness consequence if false: a reply-only pushback cannot clear a finding on the same head, and the pull request goes to Hari. Safety: R9a counts only a receipt later than a trusted request that follows the reply (decision 7442154684 point 3; `test_receipt_without_request`, `test_request_before_reply`, `test_receipt_before_request`). The remaining window, a run that started before that request and finished after it, is accepted by name in that decision.

DA9 Meaning of `has_unresolved_findings`. Codex sets it at review time from whether its findings' threads are resolved, and does not refresh it when a thread is resolved later. Evidence, inference only: on #617 the state line's last update (12:17:03Z) says `true` with a P2 finding on the head, and `haripraghash-bot`, which cannot bypass the ruleset, merged it at 12:34:45Z, so its thread was resolved after that update if conversation resolution was required then; #626 and #665 show the same state but were merged by Hari, who can bypass; on #639 and #706 it reads `false` with a finding the session had answered. No official page describes the field. Liveness: a session that resolves the thread after the re-review leaves `true` on H, and R9c fails the pull request; E2 orders resolve before re-review. Also, once any P0 or P1 has been raised, an unresolved P2 raised on the final head keeps the flag `true` and sends the pull request to Hari. Safety: resolving a thread before the re-review can turn `true` into `false`; that residual is accepted by name in decision 7442154684 point 6.

DA10 Pull request commits list. `GET /repos/{repo}/pulls/{N}/commits` returns the pull request's commits with their `sha` to the job's token. Evidence: GitHub's pulls reference, section 13, which states no token permission for it. The list holds at most 250 commits (section 13); a pull request with more commits gives fix replies that match no listed commit, which count as pushbacks (fail-closed; liveness only). Token access is checked live by A4, which reads the list on every run.

DA11 Commits list order (decision 7442457320 point 5, accepted by name). `GET /repos/{repo}/pulls/{N}/commits` lists the pull request's commits oldest first, so a later position means a later commit. GitHub's page does not state the order. Evidence: on #674 (26 commits) and #653 (5 commits) the list's committer dates are in ascending order, read 2026-12-05 by script through REST on a fresh connection, idle. A force push that drops a finding's commit from the list makes every fix reply to it a pushback (fail-closed, `test_fix_reply_finding_commit_not_listed`). If the order were different, a fix reply naming an earlier commit could count as a fix; that is within the accepted residual (b) of section 5.

DA6 extended (decision 7443456175 point 1). DA6 of the #17 plan, edit-history access for the workflow token, now also covers `lastEditedAt` of the trusted replies and review requests that R19 and R20 read, which are `PullRequestReviewComment` and `IssueComment` objects written by trusted accounts. A missing node fails closed; a failed read is `api-error`. Live evidence: acceptance A4.

DA1, DA2, DA3, DA5 and DA6 of the #17 plan stay as accepted there. DA4 (token permissions) now also covers the commits list of R19, under `pull-requests: read`; A4 checks it.

## 8. Question (d): routes

At the base commit `7386e2350eda769192353c314907fd2396768756`:

- `.NET verification` (required): `.github/workflows/dotnet-verification.yml` lines 156-161 (lines 137-142 at `11f467c`, the text decision 7442154684 point 1 adopted) install the pinned tool environment, which provides the `yaml` module that `scripts/tests/test_codex_review_gate.py` imports, and then run `python3 -m unittest discover -s scripts/tests -p test_codex_review_gate.py -v`. The new tests live in that file and use only the standard library and `yaml`, as the current ones do. Accepts.
- `Lifecycle verification` (required): `.github/workflows/dotnet-verification.yml` line 232 runs `unittest discover -s infra/scripts/tests`, which includes `infra/scripts/phase/tests` through `infra/scripts/tests/test_phase_bridge.py` lines 5-9; there `infra/scripts/phase/tests/test_workflow.py` lines 856 and 989-990 pin the bytes of `dotnet-verification.yml`, and this plan changes no workflow, so the pin holds. Line 238 runs `infra/scripts/lifecycle/check-offline.sh`, which checks workflow triggers and permissions, which do not change. Accepts.
- `.NET verification`, step "Reject weakened mutation gate inputs" (lines 137-146, run through `scripts/gate-route.py --gate G3`): `scripts/mutation-gate-inputs.py` lines 3-8 and 76-78 compare only three data files under `tests/Parchwell.Verifier.Tests/Mutation/` and the Verifier test project's mutation build list; this plan changes none of them. Accepts.
- `.NET verification`, step "Qualify verifier mutation runtime" (lines 162-175): runs the tests under `tests/Parchwell.Verifier.Tests/Mutation` and `c5_runtime.py check`; [check 7442667475](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/749#issuecomment-7442667475) found that none of this plan's files is a mutation input. This session did not trace `c5_runtime.py`'s input list itself. Accepts.
- `Codex review gate` (not required, decision 7441572991 point 3): its `pull_request` run checks out the pull request head and its `merge_group` run checks out the merge-group commit (`ref: ${{ github.event.pull_request.head.sha || github.sha }}`, workflow lines 242-260); both contain this pull request's script (#17 plan section 5, "Independence"). Report mode exits 0; enforce mode does not block the queue while the check is not required.
- `docs-advisory.yml`: advisory only.
- Merge queue: unchanged; group size 1 as the #17 plan requires.
- After merge, the required status check: Hari adds `Codex review gate` to the ruleset (section 10).
- Codex's hosted review: an external producer, not a route on `main`; DA7 to DA9.

## 9. Acceptance commands

A1 `python3 -m unittest discover -s scripts/tests -p test_codex_review_gate.py -v` exits 0 and lists every test named in section 6 and every test on `main` in that file.

A2 `python3 -m unittest discover -s infra/scripts/phase/tests -p test_workflow.py` exits 0.

A3 `git diff --name-only origin/main...HEAD` lists only the six files of section 2. `git diff origin/main...HEAD -- AGENTS.md docs/agents/` shows exactly edits E1 to E4 and nothing else. `npm run check:docs` warnings are dispositioned under docs/agents/pull-requests.md rule 8.

A4 On this pull request, after Codex has completed both reviews of the final head, a run of the `Codex review gate` job for the `pull_request` event (a re-run of that job if the first ran before the review) prints `codex-review-gate: REPORT PASS pr=<this PR> head=<final head>`, or a `REPORT FAIL` naming only failures that the Codex comments at that head explain. A line naming `api-error` blocks the pull request: the implementer stops and hands off with the log. Before that run, the implementer posts on the pull request one trusted review request, so the run reads at least one `lastEditedAt` under R20 (extended DA6). The run link goes in the PR description.

A5 The hosted `.NET verification` and `Lifecycle verification` checks pass on the final head (docs/agents/pull-requests.md "Verification gates" step 3).

## 10. Deferred work

1. Make `Codex review gate` a required status check. Evidence: decision 7441572991 point 3 holds it out until this pull request merges; #17 plan section 10 item 1 sets the same step. On the verdict path: no. Responsible: Hari, after merge. Completion evidence: a read of the live ruleset listing `Codex review gate`, and the next queued pull request's `merge_group` run printing `codex-review-gate: PASS`. Gate it blocks: G1 of docs/agents/factory-implementation.md "Merge autonomy".
2. Measure how often each new failure fires. Evidence: decision 7438008023 point 5 asked for measured frequency; this plan adds three failure names. On the verdict path: no. Responsible: the later plan of #17 that adds the escapes script (#17 plan section 10 item 2). Completion evidence: that script's output on `main` giving, for each failure name of 3.1, the count of merged pull requests whose last `merge_group` run printed it. Gate it blocks: none.

## 11. Size estimate

Estimate, 2026-12-05, based on the current script (435 lines) and test file (562 lines): script about 150 changed lines, tests about 600 added and 8 changed lines, the four documents 4 changed lines in total; 6 files, about 760 changed lines (150 + 600 + 8 + 4 = 762). Size is reported, not enforced.

## 12. Plan-check questions

(a) Runtime-sized work: one new list, the commits of N, read once and paged under R12 and R15 (cap 50 pages of 100, exhaustion `api-error`). The receipts, replies and requests come from lists the gate already pages. R9d and R9e compare findings from those bounded lists.

(b) Stricter than the parent plan: there is no parent plan. Against the #17 plan the change is looser by decisions 7441572991 and 7442154684. It is stricter in these places: R9d fails a repeat after a pushback on every later head; R9e fails a fourth reviewed commit with a P0 or P1 on every later head; R9c fails on Codex's own unresolved report once a P0 or P1 exists; R9a clears only after a trusted reply and a trusted request (R19, R20); R19 counts every unclassifiable or edited reply as a pushback; and E2 makes the session hand off in those cases. R9b is unchanged in effect: every security finding still blocks until resolved.

(c) Tests depending on code, data or behaviour neither on `main` nor in the pull request: none of the unit tests; each uses in-memory responses. The live behaviour they model is DA7 to DA11, including the order of Codex's runs on one head (DA8).

(d) Routes: section 8.

## 13. Sources

- GitHub REST, pull request reviews, https://docs.github.com/en/rest/pulls/reviews, read 2026-12-05 through a reader subagent: "List reviews for a pull request" returns `id`, `node_id`, `user`, `body`, `commit_id` and `submitted_at` (`submitted_at` is not required; a pending review has none). Create-review `commit_id`: "The SHA of the commit that needs a review."
- GitHub REST, pull request review comments, https://docs.github.com/en/rest/pulls/comments, read 2026-12-05: each item has `path`, `created_at` (date-time), `updated_at`, `original_commit_id`, `commit_id`, `pull_request_review_id`, `author_association`, and `in_reply_to_id` on replies.
- GitHub REST, issue comments, https://docs.github.com/en/rest/issues/comments, read 2026-12-05: each item has `created_at` and `updated_at` (date-time).
- GitHub REST, pull requests, https://docs.github.com/en/rest/pulls/pulls, "List commits on a pull request", read 2026-12-05 through a reader subagent: "Lists a maximum of 250 commits for a pull request."; `per_page` "max 100", `page`; each item has `sha` (required). The fetched text states no token permission (DA10).
- Repository records read 2026-12-05 through REST: the comments, reviews and pull requests cited in sections 5 and 7.
- The #17 plan, `items/17/plan-review-gate.md` at `07a1c5e0bb7b87b2d8adb4683134bbb35bd9e228`, and `scripts/codex-review-gate.py` at the base commit.

Tools: GitHub REST through `gh api`, git, and web-fetch reader subagents for the documentation pages. No Kafka, librdkafka, Confluent.Kafka or Event Hubs behaviour is relied on (plan rule 1 does not apply).

## 14. Open questions for Hari

None. The questions of r1 and r2 are answered by [decision 7442154684](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/749#issuecomment-7442154684) points 5 to 8, whose points 3 and 6 accept by name the residuals of DA8 and DA9. The design points of check 7442356862 are answered by [decision 7442457320](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/749#issuecomment-7442457320), whose point 5 accepts DA11 and the residuals of section 5 by name. The finding of check 7442667475 is answered by [decision 7443456175](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/749#issuecomment-7443456175).

## 15. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope of this plan, including any failure name, output line, pinned constant, file outside section 2, or the text of E1 to E4; when acceptance A4 shows `api-error`; or when a `## Decision` or `## Approval` on the issue leaves a point of this plan open.
