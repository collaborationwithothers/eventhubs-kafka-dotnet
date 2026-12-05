# review-gate contract-grade plan (issue #17)

Revision: r5

Changes since r4: applies [decision 7439178874](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7439178874), answering [plan check 7439144431](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7439144431). Point 1 adds `docs/engineering/dotnet-verification.md` to the scope with the literal edits of section 3.6. Point 2 rewrites R16 to read `userContentEdits`, rewrites its tests, and narrows DA6 to token access; section 14 states `None`. From that check: section 3.5 edit 2 says where the reaction is, and section 12(b) lists R16, R17 and the binding failures.

Changes since r3 (in r4): applies [decision 7438698598](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7438698598), answering [plan check 7438152953](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7438152953). Point 1 adds R16 (`comment-edited-by-other`) and R17 (`finding-missing`), their tests, DA6, and a step to A4. Point 2 marks DA5 accepted. From that check: `test_unexpected_json_shape` added to the test map, the R8 consequence stated in section 5, the node ID source corrected in section 13, and the actionlint route added to section 8. Section 14 holds one open question, on DA6, as point 1 of that decision requires when no page shows the editor of a bot comment.

Changes since r2 (in r3): applies [decision 7438008023](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7438008023). Answers 1 and 5 change R9 and R11 into R9a, R9b and R11, add the failure name `blocking-finding-raised`, change the test map and edit 1 of 3.5 to match. Answers 2 and 3 move R6 and DA1, DA2 from open questions to decided text. Answer 4 settles the scope. Applying answer 1 needs a way to tell security findings apart, so r3 adds DA5 and its tests, and asks Hari to accept DA5 by name (section 14). The two `apply in implementation` P2s of [plan check 7437834258](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7437834258) are written into the test map. Section 14 holds one new open question, on DA5.

Changes since r1 (in r2): check findings 4, 5 and 6 of that check applied as their literal texts; its findings 1 and 2 added as open questions.
Base commit: `27e8dc70825ed79bee03b54bbc0663f92d7070a0` (`main`, 2026-12-05). r1 to r3 were written against `d9eb130adbf77bfe148db44f2c90eabf465e0871`; `git diff --name-only d9eb130 27e8dc7` lists only `.github/workflows/verifier-c5-sizing.yml`, its mirror and operations page, and two files under `tests/Parchwell.Verifier.Tests/Mutation/`, none of which this plan changes or cites as a route.

This plan adds one required-check candidate, the `Codex review gate` job, that fails a merge-group commit whose pull request head has no completed Codex code and security review, or on which Codex ever raised a P0 or P1 finding, or that has an unresolved Codex security finding. It is gate G1 of docs/agents/factory-implementation.md "Merge autonomy". It covers the "Codex clean signal" item of the issue body and the G1 acceptance; the escapes metric, the PR #6 baseline and the merge workflow move to a later plan of this issue under [decision 7438008023](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7438008023) answer 4.

## 1. Goal and authority

Goal: a deterministic check, on Hari-only paths, that rejects a merge-group commit whose pull request head lacks a completed Codex review or carries an unresolved blocking Codex finding, and that binds the merge-group commit to the reviewed pull request head. Once Hari adds it as a required status check, G1 meets bar conditions 1 to 3 of "Merge autonomy".

Authority, in creation order:

1. Issue body (author `haripraghash`; body text read 2026-12-05 and unchanged through this revision): "Codex clean signal: a thumbs-up carries no commit; require a completed review for the head commit and no unresolved P0 or P1 Codex finding on it (P2s may remain, per the merge rule)." The body also names the escapes metric and the PR #6 baseline.
2. [Decision 7437569876](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7437569876) (thumbs-up from `haripraghash` confirmed by `scripts/decision-log.py --issue 17`, exit 0): point 2, plan this issue now; point 3, "The plan covers the G1 acceptance in comment 7436716453 together with the issue body." It links and adopts [comment 7436716453](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7436716453): (a) a required status check or ruleset rule meeting bar conditions 1 to 3, with its code on Hari-only paths; (b) it fails on a head commit with no completed Codex review, an unresolved P0 or P1 Codex finding, or an unresolved High security finding; (c) the design states how the check, which runs on the merge-group commit, binds to the reviewed pull request head.
3. [decision 7438008023](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7438008023) (thumbs-up from `haripraghash` at or after its last edit, confirmed by `scripts/decision-log.py --issue 17`, exit 0), answering the five open questions of r2: (1) every Codex security finding blocks until resolved, whatever its badge; (2) a completed security review on the head is required for every pull request; (3) DA1 and DA2 are accepted by name; (4) this plan covers G1 and the clean-signal item only, and the rest moves to a later plan of this issue; (5) any P0 or P1 Codex finding ever raised on a pull request fails the gate, so that pull request merges only through Hari.
4. [decision 7438698598](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7438698598) (thumbs-up from `haripraghash` at or after its last edit, confirmed by `scripts/decision-log.py --issue 17`, exit 0): (1) the gate fails when any Codex comment it reads was last edited by an account other than the Codex app, read from GraphQL edit history, and when Codex's state line says a review has findings but no Codex finding comment of that kind exists; the residual, deleting one of several findings of the same review, is accepted by name; without a page showing that GraphQL exposes the editor of a bot comment to the workflow token, that is a deployment assumption for Hari; (2) DA5 is accepted by name.
5. [decision 7439178874](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7439178874) (no confirmation line: it adds scope and tightens a requirement, relaxes no gate and accepts no risk): (1) `docs/engineering/dotnet-verification.md` joins the scope with the two literal replacements of handoff 7439153583; (2) R16 reads `userContentEdits` and fails when any edit's `editor` is not the Codex app (`Bot`, `databaseId` 199175422), or is null; DA6 then covers only token access, which A4 checks live before merge.
6. [Control action 7437582547](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7437582547) records the thumbs-up check and starts this session. It carries neither control-action marker line, so it changes no authority.

Not authority (no `## Decision` or `## Approval` heading, docs/agents/factory.md "Item lifecycle" step 3): the October 2026 scope comments 6140284979, 6149970101, 6150841258, 6150874603, 6151453059, 6151677591, 6207796342 and 6228735959, and the proposal 7404325088. Under answer 4 of [decision 7438008023](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7438008023), the later plan of this issue says which of them it takes up.

No approved item plan exists for this issue. Hari applied `ready-for-agent` at 2026-12-05T12:31:33Z; [control action 7438020463](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7438020463) records that no implementing session starts until Hari's `## Approval` names a revision of this plan and its commit SHA.

Name of this pull request: `review-gate`. The plan is one pull request; it is not a split.

## 2. Scope

Files allowed to change:

- `scripts/codex-review-gate.py` (new)
- `scripts/tests/test_codex_review_gate.py` (new)
- `.github/workflows/dotnet-verification.yml` (one new job; one new step in the `dotnet-verification` job)
- `infra/scripts/phase/tests/test_workflow.py` (the byte pin of `dotnet-verification.yml` and its comment only)
- `docs/agents/factory-implementation.md` (the four edits in section 3.5 only)
- `docs/engineering/dotnet-verification.md` (the two edits in section 3.6 only)

Paths that must not change: every other path, in particular the `on:` block of every workflow, every workflow under `docs/operations/workflows/`, `AGENTS.md`, `CLAUDE.md`, `docs/agents/factory.md`, `docs/agents/factory-control.md`, `results/`, every `expected.yaml`, and `infra/scripts/lifecycle/check-offline.sh`.

Out of scope: the escapes script and its normalisation, the PR #6 escape classification, the `same-vendor-review` label automation, the `**Review unavailable:**` timeout, the `escape` issue label, any change to the live ruleset (Hari's), and any change to AGENTS.md GOVERNANCE "Merge rule".

## 3. External contracts

### 3.1 Workflow job

Added to `.github/workflows/dotnet-verification.yml` under `jobs:`, after `lifecycle-verification` or anywhere among the jobs, with exactly this content (indentation two spaces per level as in the file):

```yaml
  codex-review-gate:
    name: Codex review gate
    if: github.event_name == 'pull_request' || github.event_name == 'merge_group'
    runs-on: ubuntu-24.04
    timeout-minutes: 10
    permissions:
      contents: read
      issues: read
      pull-requests: read
    steps:
      - name: Check out repository
        uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          ref: ${{ github.event.pull_request.head.sha || github.sha }}
          persist-credentials: false
      - name: Check Codex review of the pull request head
        env:
          GH_TOKEN: ${{ github.token }}
        run: python3 scripts/codex-review-gate.py
```

The check name is `Codex review gate`. The workflow's `on:` block and top-level `permissions:` do not change.

Added to the `dotnet-verification` job (name `.NET verification`), directly after the step `Install pinned offline tools`, which puts the pinned tool environment, including PyYAML, on `PATH` (the same job's `Qualify verifier mutation runtime` step runs `test_c5_runtime.py`, which imports `yaml`, after it):

```yaml
      - name: Test the Codex review gate
        run: python3 -m unittest discover -s scripts/tests -p test_codex_review_gate.py -v
```

### 3.2 Script inputs

`scripts/codex-review-gate.py` takes no arguments. It uses only the Python standard library. It reads these environment variables, which GitHub Actions sets except `GH_TOKEN`: `GITHUB_EVENT_NAME`, `GITHUB_EVENT_PATH`, `GITHUB_REPOSITORY`, `GITHUB_SHA`, `GH_TOKEN`, and optionally `GITHUB_API_URL` (default `https://api.github.com`), `GITHUB_GRAPHQL_URL` (default `https://api.github.com/graphql`) and `GITHUB_STEP_SUMMARY`.

Modes: `GITHUB_EVENT_NAME` `merge_group` is enforce mode; `pull_request` is report mode. Any other value, or a missing `GITHUB_EVENT_PATH`, `GITHUB_REPOSITORY`, `GITHUB_SHA` or `GH_TOKEN`, is a usage error.

Why report mode on `pull_request`: GitHub states that a pull request is added to the queue "Once a pull request has passed all required branch protection checks" (managing-a-merge-queue page). At push time Codex has not reviewed the head, so an enforcing `pull_request` leg would fail and need a re-run before queue entry. The merge decision is the `merge_group` run, which the queue waits for ("A merge queue will wait for required checks to be reported before it can proceed with merging", same page). Report mode keeps the result visible without blocking queue entry.

### 3.3 Output and exit status

Every line the script prints starts with `codex-review-gate: `. Exactly one result line, then zero or more detail lines:

- Pass, enforce mode: `codex-review-gate: PASS pr=<number> head=<sha>`, exit 0.
- Fail, enforce mode: `codex-review-gate: FAIL pr=<number or unknown> head=<sha or unknown> failures=<name>[,<name>...]`, exit 1. Then one line `codex-review-gate: detail <name>: <text>` per failure, `<text>` free.
- Report mode: the same lines with `REPORT ` after the prefix, for example `codex-review-gate: REPORT FAIL pr=7 head=<sha> failures=summary-missing`; exit 0 whatever the result.
- Usage error: one line `codex-review-gate: usage <text>`, exit 2, in either mode.

`<sha>` is the full 40-character lowercase hexadecimal SHA. Failure names appear in `failures=` in this fixed order, each at most once: `binding-parents`, `binding-pull-request`, `api-error`, `summary-missing`, `summary-ambiguous`, `summary-malformed`, `comment-edited-by-other`, `code-review-not-on-head`, `security-review-not-on-head`, `finding-missing`, `finding-unclassified`, `blocking-finding-raised`, `unresolved-blocking-finding`. When `GITHUB_STEP_SUMMARY` is set, the script also appends the result line to that file.

### 3.4 Pinned constants

- Codex account: a comment counts as Codex's only when `user.id` is `199175422` and `user.type` is `Bot` (AGENTS.md hard safety rule 12). The login is not used.
- State marker: a line of the comment body that starts with `<!-- codex-review-state:v1 ` and ends with ` -->`. The text between is a JSON object.
- Badge: the regular expression `!\[P([0-3]) Badge\]`; the first match in a comment body gives its priority.
- Page size 100 for every REST list and GraphQL connection; at most 50 pages per list.

### 3.5 Documentation edits in docs/agents/factory-implementation.md

Edit 1, "Escalation" item 2: after the sentence "Any unresolved P0 or P1 code review finding, or High security review finding, blocks agent merge." insert:

> The `Codex review gate` job of `.github/workflows/dotnet-verification.yml` checks this on the merge-group commit, by the rules in `scripts/codex-review-gate.py`, and more strictly: a pull request on which Codex ever raised a P0 or P1 finding fails it, so that pull request merges only through Hari, and every Codex security finding fails it until resolved, whatever its badge ([decision 7438008023](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7438008023)). On a pull request event it only reports. It enforces only while it is a required status check in "Ruleset".

Edit 2, "Escalation", list "Verification still tracked by #17": replace the bullet "whether Codex posts anything when it finds no issues, and whether its reviews can block a merge, so the merge step cannot race ahead of the review." with:

> - whether Codex posts anything when it finds no issues: on a clean pull request it posted a summary comment whose machine-readable state line names the reviewed commit and the status `completed`, and a thumbs-up reaction on the pull request ([#732 comment 7436770506](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/732#issuecomment-7436770506)). The `Codex review gate` reads that state line, so once it is a required status check the merge step cannot race ahead of the review.

Edit 3, "Merge autonomy" table, row G1, column "Meets the bar now": replace "No: GOVERNANCE "Merge rule" requires it, and no required status check enforces it" with:

> No: the `Codex review gate` job (#17) checks it, but it is not a required status check in "Ruleset" yet

Edit 4, "Ruleset" table, row "Merge queue", column "Reason": append:

> The `Codex review gate` binds the merge-group commit to one pull request head, so it needs maximum group size 1; a larger group needs the gate changed first.

### 3.6 Documentation edits in docs/engineering/dotnet-verification.md

Both edits are in the paragraph at line 175 on the base commit ([decision 7439178874](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7439178874) point 1).

Edit 5: replace "Its sole repository permission is `contents: read`;" with:

> Its workflow permission is `contents: read`; the `Codex review gate` job alone adds `issues: read` and `pull-requests: read`, to read Codex's review state;

Edit 6: replace "Besides the lifecycle and Terraform verification jobs," with:

> Besides the lifecycle and Terraform verification jobs and the `Codex review gate` job,

## 4. Requirements

Notation: H is the pull request head SHA, M the merge-group commit SHA (`GITHUB_SHA` in enforce mode), N the pull request number.

R1 Binding, enforce mode. WHEN mode is enforce THEN the script reads commit M (`GET /repos/{repo}/commits/{M}`). WHEN its `parents` array does not have exactly 2 entries THEN result FAIL `binding-parents`, and no further check runs. OTHERWISE H is the SHA of `parents[1]`.

R2 Pull request, enforce mode. WHEN R1 passes THEN the script lists `GET /repos/{repo}/commits/{H}/pulls`. WHEN the list has not exactly one entry with `state` `open`, `head.sha` equal to H and `base.ref` `main` THEN FAIL `binding-pull-request`, and no further check runs. OTHERWISE N is that entry's `number`.

R3 Pull request, report mode. WHEN mode is report THEN N is `pull_request.number` and H is `pull_request.head.sha` from the event file; R1 and R2 do not run.

R4 Summary. WHEN N and H are known THEN the script lists the issue comments of N (`GET /repos/{repo}/issues/{N}/comments`) and keeps those from the Codex account (3.4) whose body has a state marker line. WHEN none is kept THEN `summary-missing`. WHEN more than one THEN `summary-ambiguous`. WHEN the one kept fails to parse as a JSON object holding objects `code_review` and `security_review`, each with string `commit_sha` and string `status` THEN `summary-malformed`. A comment with the marker from any other account is ignored.

R5 Code review on head. WHEN R4 found one well-formed state AND NOT (`code_review.commit_sha` equals H exactly AND `code_review.status` equals `completed`) THEN `code-review-not-on-head`.

R6 Security review on head. WHEN R4 found one well-formed state AND NOT (`security_review.commit_sha` equals H exactly AND `security_review.status` equals `completed`) THEN `security-review-not-on-head` ([decision 7438008023](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7438008023) answer 2).

R7 Findings. WHEN N and H are known THEN the script lists the review comments of N (`GET /repos/{repo}/pulls/{N}/comments`) and keeps those from the Codex account whose `in_reply_to_id` is absent or null: the findings. This runs whatever R4 to R6 found.

R8 Unclassified finding. WHEN a finding has no badge match (3.4) THEN `finding-unclassified`, with the comment `id` in the detail line.

R9a Raised P0 or P1. WHEN any finding's badge is P0 or P1, whether or not it carries the security marker `<!-- codex-security-review-finding:v1 -->`, THEN `blocking-finding-raised`, with the comment `id`s in the detail line, whatever its thread state or commit ([decision 7438008023](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7438008023) answer 5). No later commit, review or thread resolution clears it.

R9b Security finding. A security finding is a finding whose body contains the security marker, or whose `pull_request_review_id` names a review by the Codex account whose body contains the text `Codex Security Review`; the script lists the reviews of N (`GET /repos/{repo}/pulls/{N}/reviews`) for this (DA5). WHEN a security finding with badge P2 or P3 is unresolved THEN `unresolved-blocking-finding`, with the comment `id`s in the detail line ([decision 7438008023](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7438008023) answer 1). It is resolved only when both hold: its review thread has `isResolved` true, and its `original_commit_id` differs from H. A security finding whose thread is not found is unresolved.

R10 Threads. The script reads `pullRequest(number: N).reviewThreads` through GraphQL, with each thread's `isResolved` and the `id` of its first comment, and matches a finding to the thread whose first comment `id` equals the finding's REST `node_id`.

R11 Code P2 and P3. A finding that is not a security finding under R9b and whose badge is P2 or P3 never fails the gate.

R16 Edited by another account ([decision 7439178874](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7439178874) point 2, refining [decision 7438698598](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7438698598) point 1). The Codex comments the gate reads are the summary kept by R4, every finding of R7, and every Codex review whose body R9b reads. For each, the script finds the GraphQL object by its REST `node_id` and reads `lastEditedAt` and every entry of `userContentEdits` with its `editor`, paging as R15 sets. WHEN any entry's `editor` is null, OR is not a `Bot` whose `databaseId` is 199175422, THEN `comment-edited-by-other`, with the comment `id`s in the detail line. A comment whose GraphQL object is not found, or whose `lastEditedAt` is set while `userContentEdits` has no entry, fails the same way. This runs whatever R4 to R9b found.

R17 Finding missing ([decision 7438698598](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7438698598) point 1). WHEN R4 found one well-formed state AND `code_review.has_any_findings` is the JSON value `true` AND no finding of R7 is a code finding (not a security finding under R9b) THEN `finding-missing`. WHEN `security_review.has_any_findings` is `true` AND no finding is a security finding THEN `finding-missing`. `false`, `null` or an absent key makes no claim. The detail line names the review kind. Residual accepted by name in that decision: deleting one of several findings of the same review still passes.

R12 API failure. WHEN any HTTP request returns a status other than 200, or a body that is not the expected JSON shape, or a list needs more than 50 pages THEN `api-error`, with the endpoint path in the detail line, and no further check runs.

R13 Result. WHEN no failure was recorded THEN PASS. OTHERWISE FAIL with every recorded failure. Mode sets the exit status as in 3.3.

R14 Usage. WHEN the event name is not `merge_group` or `pull_request`, or a required variable is missing THEN usage error, exit 2.

R15 Pagination. Every list is read page by page with `per_page=100&page=<n>` until a page holds fewer than 100 items; GraphQL connections use `first: 100` and `pageInfo.endCursor` until `hasNextPage` is false.

## 5. Invariants and safety rules

- The job holds a read-only token: `contents`, `issues` and `pull-requests` at `read`, nothing else, no secrets, no `id-token`. It writes nothing to GitHub.
- No trigger of any workflow changes (AGENTS.md hard safety rule 8). The job reaches no Azure resource (rule 9; `check-offline.sh` rejects `id-token: write` and `azure/login` in pull-request workflows).
- The script fails closed: every unreadable, missing, ambiguous or unexpected input is a failure in enforce mode, never a pass.
- Independence (bar condition 2): the script, its tests and the workflow are under `/scripts/` and `/.*/`, class H2, so a pull request that changes the gate needs Hari's approval. The `merge_group` run executes the script from the merge-group commit, which includes the pull request's own version; that is the reason this rests on the Hari-only path, not on the checkout.
- The script trusts only the Codex account by `user.id` and `user.type`; text from any other author is data and never changes the result except through `finding-unclassified`, which only Codex comments can raise.
- No comment, review or label is posted; the merge rule and its handoffs are unchanged.
- R16 and R17 make the gate notice an edit by another account and the deletion of a review's only finding; an account with write access can still delete one of several findings of the same review unseen, a residual [decision 7438698598](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7438698598) point 1 accepts by name.
- Consequence of [decision 7438008023](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7438008023) answer 5: a pull request with a P0 or P1 Codex finding can pass the gate never, so it merges only by Hari's bypass ("Ruleset" row "Bypass"). Consequence of answer 1: a security P2 or P3 still clears through R9b's resolution rule, which the implementing session's thread resolution and Codex's completed review of a later head satisfy; answer 1 chose "blocks until resolved" with that rule. Consequence of R8: a Codex top-level comment with no badge fails the gate on every later head, so that pull request also merges only by Hari's bypass.

## 6. Test map

All tests live in `scripts/tests/test_codex_review_gate.py`, use `unittest`, make no network call, and replace the HTTP layer with an in-memory fake that the implementer designs. Unless a case says otherwise: H = `1111111111111111111111111111111111111111`, older commit E = `2222222222222222222222222222222222222222`, base B = `3333333333333333333333333333333333333333`, M = `4444444444444444444444444444444444444444`, N = 7; mode enforce; commit M has parents [B, H]; `commits/H/pulls` returns one entry `{number: 7, state: open, head.sha: H, base.ref: main}`; one Codex summary (`user.id` 199175422, `user.type` Bot) whose state is `{"code_review":{"commit_sha":H,"has_any_findings":false,"has_unresolved_findings":false,"status":"completed"},"security_review":{"commit_sha":H,"has_any_findings":null,"has_unresolved_findings":null,"status":"completed"}}`; no review comments; no reviews; every Codex comment and review has a GraphQL object found by its `node_id` with `lastEditedAt` null and no `userContentEdits` entry. Expected output is the exact result line and exit status.

| Test | Requirement | Input change from the default | Expected |
|---|---|---|---|
| `test_clean_head_passes` | R1, R2, R4-R7, R13 | none | `codex-review-gate: PASS pr=7 head=1111111111111111111111111111111111111111`, exit 0 |
| `test_parents_one` | R1 | M has parents [B] | `FAIL pr=unknown head=unknown failures=binding-parents`, exit 1 |
| `test_parents_three` | R1 | M has parents [B, H, E] | `failures=binding-parents`, exit 1 |
| `test_no_pull_request` | R2 | `commits/H/pulls` returns [] | `FAIL pr=unknown head=1111...1111 failures=binding-pull-request`, exit 1 |
| `test_two_pull_requests` | R2 | two entries, numbers 7 and 8, both open, head H, base main | `failures=binding-pull-request`, exit 1 |
| `test_closed_pull_request` | R2 | entry `state: closed` | `failures=binding-pull-request`, exit 1 |
| `test_pull_request_head_differs` | R2 | entry `head.sha: E` | `failures=binding-pull-request`, exit 1 |
| `test_pull_request_other_base` | R2 | entry `base.ref: release` | `failures=binding-pull-request`, exit 1 |
| `test_summary_missing` | R4 | no issue comments | `FAIL pr=7 head=1111...1111 failures=summary-missing`, exit 1 |
| `test_summary_impersonated` | R4 | only summary has `user.id` 1, `user.type` User | `failures=summary-missing`, exit 1 |
| `test_summary_wrong_type` | R4 | only summary has `user.id` 199175422, `user.type` User | `failures=summary-missing`, exit 1 |
| `test_summary_ambiguous` | R4 | two Codex summaries, both well formed | `failures=summary-ambiguous`, exit 1 |
| `test_summary_malformed_json` | R4 | marker line holds `{"code_review":` | `failures=summary-malformed`, exit 1 |
| `test_summary_missing_key` | R4 | state lacks `security_review` | `failures=summary-malformed`, exit 1 |
| `test_code_review_older_commit` | R5 | `code_review.commit_sha` E | `failures=code-review-not-on-head`, exit 1 |
| `test_code_review_short_sha` | R5 | `code_review.commit_sha` `1111111` | `failures=code-review-not-on-head`, exit 1 |
| `test_code_review_in_progress` | R5 | `code_review.status` `in_progress` | `failures=code-review-not-on-head`, exit 1 |
| `test_security_review_older_commit` | R6 | `security_review.commit_sha` E | `failures=security-review-not-on-head`, exit 1 |
| `test_security_review_pending` | R6 | `security_review.status` `pending` | `failures=security-review-not-on-head`, exit 1 |
| `test_both_reviews_off_head` | R5, R6, R13 | both `commit_sha` E | `failures=code-review-not-on-head,security-review-not-on-head`, exit 1 |
| `test_p1_on_head_unresolved` | R9a | Codex comment id 101, `![P1 Badge]`, `original_commit_id` H, thread unresolved | `failures=blocking-finding-raised`; detail names 101; exit 1 |
| `test_p1_on_head_resolved` | R9a | as above, thread resolved | `failures=blocking-finding-raised`, exit 1 |
| `test_p0_on_older_unresolved` | R9a | id 102, `![P0 Badge]`, `original_commit_id` E, thread unresolved | `failures=blocking-finding-raised`, exit 1 |
| `test_p1_on_older_resolved` | R9a, R13 | id 103, `![P1 Badge]`, `original_commit_id` E, thread resolved | `failures=blocking-finding-raised`; detail names 103; exit 1 |
| `test_security_p1_on_older_resolved` | R9a | id 104, body starts with the security marker, `![P1 Badge]`, `original_commit_id` E, resolved | `failures=blocking-finding-raised`, exit 1 |
| `test_security_p1_on_head_unresolved` | R9a | id 105, security marker, `![P1 Badge]`, `original_commit_id` H, unresolved | `failures=blocking-finding-raised`, exit 1 |
| `test_security_p2_on_older_resolved` | R9b, R13 | id 115, security marker, `![P2 Badge]`, `original_commit_id` E, resolved | `PASS`, exit 0 |
| `test_security_p2_on_older_unresolved` | R9b | id 116, security marker, `![P2 Badge]`, `original_commit_id` E, unresolved | `failures=unresolved-blocking-finding`; detail names 116; exit 1 |
| `test_security_p2_on_head_resolved` | R9b | id 117, security marker, `![P2 Badge]`, `original_commit_id` H, resolved | `failures=unresolved-blocking-finding`, exit 1 |
| `test_security_by_review_body` | R9b | id 119, no security marker, `![P2 Badge]`, `original_commit_id` E, unresolved, `pull_request_review_id` 900; Codex review 900 has body `### Codex Security Review` | `failures=unresolved-blocking-finding`; detail names 119; exit 1 |
| `test_code_review_body_not_security` | R9b, R11 | id 120, no security marker, `![P2 Badge]`, `original_commit_id` H, unresolved, `pull_request_review_id` 901; Codex review 901 has body `### Codex Review` | `PASS`, exit 0 |
| `test_security_review_body_other_author` | R9b, R11 | as `test_security_by_review_body`, but review 900 has `user.id` 2 | `PASS`, exit 0 |
| `test_security_p3_on_older_unresolved` | R9b | id 118, security marker, `![P3 Badge]`, `original_commit_id` E, unresolved | `failures=unresolved-blocking-finding`, exit 1 |
| `test_raised_and_unresolved_both` | R9a, R9b, R13 | id 101 as in `test_p1_on_head_unresolved`, and id 116 as in `test_security_p2_on_older_unresolved` | `failures=blocking-finding-raised,unresolved-blocking-finding`, exit 1 |
| `test_thread_not_found` | R9b, R10 | id 106, security marker, `![P2 Badge]`, `original_commit_id` E; no thread has its `node_id` | `failures=unresolved-blocking-finding`, exit 1 |
| `test_p2_on_head_unresolved` | R11 | id 107, `![P2 Badge]`, `original_commit_id` H, unresolved | `PASS`, exit 0 |
| `test_p3_on_head_unresolved` | R11 | id 108, `![P3 Badge]`, H, unresolved | `PASS`, exit 0 |
| `test_first_badge_wins` | R9a, R11 | id 109, no security marker, body `![P2 Badge] ... ![P1 Badge]`, H, unresolved | `PASS`, exit 0 |
| `test_unclassified_finding` | R8 | id 110, Codex top-level comment with no badge | `failures=finding-unclassified`; detail names 110; exit 1 |
| `test_codex_reply_ignored` | R7 | id 111, Codex, `in_reply_to_id` 101, no badge | `PASS`, exit 0 |
| `test_other_author_p1_ignored` | R7 | id 112, `user.id` 2, `![P1 Badge]`, H, unresolved | `PASS`, exit 0 |
| `test_findings_with_summary_missing` | R4, R7, R13 | no summary, plus id 101 as in `test_p1_on_head_unresolved` | `failures=summary-missing,blocking-finding-raised`, exit 1 |
| `test_comment_pagination` | R15, R9a | 100 Codex P2 comments without the security marker on page 1, comment id 113 `![P1 Badge]` on H unresolved on page 2 | `failures=blocking-finding-raised`; detail names 113; exit 1 |
| `test_thread_pagination` | R15, R10 | id 115 as in `test_security_p2_on_older_resolved`, its thread on the second GraphQL page after 100 other threads | `PASS`, exit 0 |
| `test_page_limit` | R12 | issue comments return 100 items on every page | `failures=api-error`, exit 1 |
| `test_page_limit_boundary` | R12, R15 | issue-comment pages 1 to 49 each return 100 comments with `user.id` 2, `user.type` `User`, body `x`; page 50 returns 98 such comments and the default Codex summary | `codex-review-gate: PASS pr=7 head=1111111111111111111111111111111111111111`, exit 0 |
| `test_http_500` | R12 | `commits/M` returns 500 | `FAIL pr=unknown head=unknown failures=api-error`, exit 1 |
| `test_http_500_after_binding` | R12 | issue comments return 500 | `FAIL pr=7 head=1111...1111 failures=api-error`, exit 1 |
| `test_report_mode_fail_exit_zero` | R3, R13 | event `pull_request`, event file `{pull_request: {number: 7, head: {sha: H}}}`, no summary | `codex-review-gate: REPORT FAIL pr=7 head=1111...1111 failures=summary-missing`, exit 0 |
| `test_report_mode_pass` | R3 | event `pull_request`, defaults otherwise; no `commits/M` call is made | `codex-review-gate: REPORT PASS pr=7 head=1111...1111`, exit 0 |
| `test_report_mode_api_error` | R3, R12 | event `pull_request`, issue comments return 500 | `REPORT FAIL ... failures=api-error`, exit 0 |
| `test_unsupported_event` | R14 | event `push` | one line starting `codex-review-gate: usage `, exit 2 |
| `test_missing_token` | R14 | `GH_TOKEN` unset | `codex-review-gate: usage ...`, exit 2 |
| `test_edited_by_other_summary` | R16 | the summary's `userContentEdits` holds one entry whose `editor` is a `User` with login `someone`; `lastEditedAt` set | `failures=comment-edited-by-other`, exit 1 |
| `test_edited_by_codex_summary` | R16 | the summary's `userContentEdits` holds two entries, each `editor` a `Bot` with `databaseId` 199175422; `lastEditedAt` set | `PASS`, exit 0 |
| `test_edited_by_other_bot` | R16 | one entry, `editor` a `Bot` with `databaseId` 5 | `failures=comment-edited-by-other`, exit 1 |
| `test_edited_editor_null` | R16 | one entry with `editor` null | `failures=comment-edited-by-other`, exit 1 |
| `test_never_edited` | R16 | every Codex comment has `lastEditedAt` null and no `userContentEdits` entry | `PASS`, exit 0 |
| `test_other_edit_before_codex_edit` | R16 | the summary's entries, newest first: Codex `Bot` 199175422, then a `User` | `failures=comment-edited-by-other`, exit 1 |
| `test_edited_without_history` | R16 | the summary has `lastEditedAt` set and no `userContentEdits` entry | `failures=comment-edited-by-other`, exit 1 |
| `test_edit_history_pagination` | R16, R15 | the summary's `userContentEdits` holds 100 Codex entries on page 1 and one `User` entry on page 2 | `failures=comment-edited-by-other`, exit 1 |
| `test_edited_finding` | R16, R11 | id 107 as in `test_p2_on_head_unresolved`, its `userContentEdits` holding one `User` entry | `failures=comment-edited-by-other`; detail names 107; exit 1 |
| `test_edited_security_review_body` | R16, R9b | id 119 as in `test_security_by_review_body`, but review 900's `userContentEdits` holding one `User` entry | `failures=comment-edited-by-other,unresolved-blocking-finding`, exit 1 |
| `test_edit_object_not_found` | R16 | no GraphQL object has the summary's `node_id` | `failures=comment-edited-by-other`, exit 1 |
| `test_code_finding_missing` | R17 | state `code_review.has_any_findings` `true`; no review comments | `failures=finding-missing`, exit 1 |
| `test_security_finding_missing` | R17 | state `security_review.has_any_findings` `true`; id 107 (a code P2) only | `failures=finding-missing`, exit 1 |
| `test_code_finding_present` | R17, R11 | state `code_review.has_any_findings` `true`; id 107 present | `PASS`, exit 0 |
| `test_security_finding_present` | R17, R9b | state `security_review.has_any_findings` `true`; id 115 as in `test_security_p2_on_older_resolved` | `PASS`, exit 0 |
| `test_has_any_findings_null` | R17 | `security_review.has_any_findings` `null`, no review comments | `PASS`, exit 0 |
| `test_unexpected_json_shape` | R12 | `commits/M` returns HTTP 200 with body `[]` | `codex-review-gate: FAIL pr=unknown head=unknown failures=api-error`, exit 1 |
| `test_step_summary_written` | 3.3 | `GITHUB_STEP_SUMMARY` set to a temporary file | the file ends with the result line |
| `test_workflow_job_contract` | 3.1 | parse `.github/workflows/dotnet-verification.yml` with `yaml.safe_load` (no skip) | job `codex-review-gate` equals the mapping in 3.1 (name, `if`, `runs-on`, `timeout-minutes`, permissions, two steps, `run` text); the trigger keys are exactly `pull_request`, `push`, `merge_group`, `workflow_dispatch`, read as `set(workflow[True])` because PyYAML's resolver reads the bare key `on` as the boolean true |

`1111...1111` in the table stands for H written in full; the test asserts the full 40 characters.

Existing test: `infra/scripts/phase/tests/test_workflow.py` class `B10AbruptWorkflowTests` pins the SHA-256 of `.github/workflows/dotnet-verification.yml` in `BASE_WORKFLOWS` (line 856) and asserts it at line 990. The implementer replaces the pinned value with the SHA-256 of the new file bytes, computed by `sha256sum .github/workflows/dotnet-verification.yml`, and appends to the comment above `BASE_WORKFLOWS` ", and the Codex review gate of issue #17" before the final period of its third line. No other line of that file changes.

Standing fixture rule (plan rule 2): when an existing test's fixture is rejected by a check this plan adds, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what this plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it. The cold review and Codex review check each listed change. Model: [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2. The byte-pin update above is required by this plan, not by the fixture rule.

## 7. Deployment assumptions

DA1 Codex state comment. Codex's review app posts one summary comment per pull request with a `codex-review-state:v1` line whose `commit_sha` and `status` describe the latest code and security reviews. Evidence: recorded comments read through REST on 2026-12-05, on closed pull requests, not under load: [#732 7436770506](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/732#issuecomment-7436770506) (clean; no receipt comment, only this summary and a thumbs-up), #724 7432939488, #721 7426002400, #706 7412990663, #727 7433486186. No official page describes it: the Codex GitHub page and the security review page read on 2026-12-05 state no machine-readable comment. Offline test: a changed format fails closed (`test_summary_missing`, `test_summary_malformed_json`, `test_summary_missing_key`). Residual risk: Codex writes `completed` on H before the review is complete; no test can cover that. Accepted by name in [decision 7438008023](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7438008023) answer 3. Evidence taking (plan rule 3): stored GitHub records and a completed run, read after the fact through fresh REST connections, idle; no evidence was taken under load.

DA2 Finding form. Every Codex P0 or P1 finding, code or security, is a top-level pull request review comment whose body carries the badge `![P0 Badge]` or `![P1 Badge]`. Evidence: P2 code finding [PR #706 review comment 4800486897](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/706#discussion_r4800486897), P2 security findings 4800995148 (#706) and 4809598218 (#727), read 2026-12-05; the Codex GitHub page states "Codex flags only P0 and P1 issues" and shows a "[P1]" example. No P0 or P1 badge was observed in this session; the P1 form is inferred from the P2 form. Offline test: a top-level Codex comment with no badge fails closed (`test_unclassified_finding`). Residual risk: a P0 or P1 stated only in a review body or an issue comment is not seen. Accepted by name in [decision 7438008023](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7438008023) answer 3. Evidence taking (plan rule 3): stored GitHub records and a completed run, read after the fact through fresh REST connections, idle; no evidence was taken under load.

DA3 Merge-group commit shape. With maximum group size 1 and merge method merge commit ("Ruleset", row "Merge queue"), the merge-group commit is a two-parent merge whose second parent is the pull request head. Evidence: run [47514196278](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/47514196278), event `merge_group`, head branch `gh-readonly-queue/main/pr-732-fc322ab032e855cc3010ace22f0fc99294379d7d`, ran `.NET verification` on `d9eb130adbf77bfe148db44f2c90eabf465e0871`, whose parents are `fc322ab032e855cc3010ace22f0fc99294379d7d` and `5b73a9644939ef1819f227f13c7f81e36a907646`, the head of #732 (git and REST, read 2026-12-05). GitHub's merge-queue pages read on 2026-12-05 do not state the commit shape or the branch name format. Offline tests: any other shape fails closed (`test_parents_one`, `test_parents_three`, the `binding-pull-request` tests). This is a liveness risk only, so it is accepted by its tests and needs no acceptance by name. Evidence taking (plan rule 3): stored GitHub records and a completed run, read after the fact through fresh REST connections, idle; no evidence was taken under load.

DA4 Token permissions. `contents`, `issues` and `pull-requests` at `read` let the job read the commit, the associated pull requests, issue comments, review comments and review threads. The REST pages read on 2026-12-05 state no permission for these endpoints. Offline test: none; a missing permission fails closed as `api-error`. Live evidence: acceptance A4 below, on this pull request's own `pull_request` run, before merge. Evidence taking (plan rule 3): documentation pages read through fresh connections, idle; acceptance A4 takes the live evidence on a fresh connection, idle.

DA5 Security finding form. Every Codex security finding carries the marker `<!-- codex-security-review-finding:v1 -->` in its body, or belongs to a Codex review whose body contains `Codex Security Review`. Evidence: security review comments 4800995148 (#706, review 6190560150) and 4809598218 (#727, review 6201153636) carry both; the code-review comment 4800486897 (#706, review 6189905388, body heading "Codex Review") carries neither; read 2026-12-05 through REST. No official page describes either signal. Offline tests: `test_security_by_review_body`, `test_code_review_body_not_security`. Residual risk: a security finding with neither signal is read as a code finding, and a P2 or P3 one then passes R11 unresolved. No test can cover that. Needed because answer 1 of [decision 7438008023](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7438008023) requires telling security findings from code findings; answer 3 accepted DA1 and DA2 only. Accepted by name in [decision 7438698598](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7438698598) point 2. Evidence taking (plan rule 3): stored GitHub records, read after the fact through fresh REST connections, idle; no evidence was taken under load.

DA6 Edit-history access ([decision 7439178874](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7439178874) point 2). The workflow token with `contents`, `issues` and `pull-requests` at `read` can read `lastEditedAt` and `userContentEdits` with each entry's `editor`, including the `Bot` type and `databaseId`, for an `IssueComment`, `PullRequestReviewComment` and `PullRequestReview` written by the Codex app. Evidence: GitHub's issues reference (https://docs.github.com/en/graphql/reference/issues, read 2026-12-05) lists `userContentEdits`, "A list of edits to this content.", and `lastEditedAt` on the Comment interface; the users reference documents `UserContentEdit.editor` and `editedAt` ([plan check 7439144431](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7439144431), finding 2; not read in this session); the apps reference (https://docs.github.com/en/graphql/reference/apps) gives `Bot.databaseId`. No page read states the token permission. Offline tests: R16's tests; a missing permission or field fails closed. Live evidence before merge: A4's added step reads a summary that Codex itself has edited. Evidence taking (plan rule 3): documentation pages read through fresh connections, idle; A4 takes live evidence on a fresh connection, idle.

## 8. Question (d): routes

Answered at `d9eb130adbf77bfe148db44f2c90eabf465e0871`; every file cited below is unchanged at the base `27e8dc70825ed79bee03b54bbc0663f92d7070a0`.

- `.NET verification` (required): `.github/workflows/dotnet-verification.yml` lines 133-136 run Python unit tests with `python3 -m unittest discover -s scripts/tests -p <file> -v`, and lines 137-140 put the pinned tool environment on `PATH` before the mutation step imports `yaml` (`infra/scripts/lifecycle/install-tools.sh` lines 31 and 129 install and check PyYAML 6.0.3 for CPython 3.12); the new step uses the same form after that install, and the script itself is stdlib-only. Accepts.
- `Lifecycle verification` (required): `.github/workflows/dotnet-verification.yml` line 211 runs `unittest discover -s infra/scripts/tests`, which includes `infra/scripts/phase/tests` through `infra/scripts/tests/test_phase_bridge.py`, and line 217 runs `infra/scripts/lifecycle/check-offline.sh`. `check-offline.sh` lines 72-121 require the `dotnet-verification.yml` triggers to stay exactly as they are (line 89), which this plan keeps, and reject `id-token: write` or `azure/login` in pull-request workflows (lines 113-120), which the job has neither of. `infra/scripts/phase/tests/test_workflow.py` lines 856 and 989-990 reject any change to the workflow bytes; requirement in section 6 updates that pin. `infra/scripts/tests/test_tools_offline.py` and `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py` lines 80-81 read named jobs and steps of the workflow that this plan does not change. Accepts with the pin update.
- `Lifecycle verification`, actionlint: `infra/scripts/lifecycle/check-offline.sh` lines 174-181 run the pinned actionlint 1.7.12 (`install-tools.sh` line 24) on the workflows; its permission scopes include `issues` and `pull-requests` with `read`, and the checkout expression of 3.1 is already used at `dotnet-verification.yml` line 53 (checked by plan check 7438152953 at `d9eb130`). Accepts.
- `docs-advisory.yml`: advisory only, not required.
- Merge queue (ruleset, "Ruleset" row "Merge queue"): the `merge_group` run executes the new job; DA3 and its tests cover the binding.
- After merge, the ruleset's required status checks: Hari adds `Codex review gate`. A pull request cannot change the live ruleset; see "Deferred work" item 1.
- Codex's hosted review: an external producer, not a route on `main`; DA1 and DA2.

## 9. Acceptance commands

A1 `python3 -m unittest discover -s scripts/tests -p test_codex_review_gate.py -v` exits 0 and lists every test named in section 6.

A2 `python3 -m unittest discover -s infra/scripts/phase/tests -p test_workflow.py` exits 0.

A3 `git diff --name-only origin/main...HEAD` lists only the six files in section 2; `git diff origin/main...HEAD -- .github/workflows/dotnet-verification.yml` adds only the lines in 3.1 and removes none; `npm run check:docs` warnings are dispositioned under docs/agents/pull-requests.md rule 8.

A4 On this pull request, after Codex has completed both reviews of the final head, a run of the `Codex review gate` job for the `pull_request` event (a re-run of that job if the first ran before the review) prints `codex-review-gate: REPORT PASS pr=<this PR> head=<final head>`, or a `REPORT FAIL` naming only failures that the Codex state at that head explains. A line naming `api-error` blocks the pull request: the implementer stops and hands off with the log. The same run's line must not name `comment-edited-by-other` or `api-error` for this pull request, whose Codex comments only Codex has edited (its summary is edited by Codex as reviews progress); if it does, DA6 does not hold for this deployment, and the implementer stops and hands off with the log. The run link goes in the PR description.

A5 The hosted `.NET verification` and `Lifecycle verification` checks pass on the final head (docs/agents/pull-requests.md "Verification gates" step 3).

## 10. Deferred work

1. Make the check required. Evidence: a status check enforces only when the ruleset lists it ("Merge autonomy" condition 1). On the verdict path: no; it is on the merge-autonomy path of #696. Why deferred: adding the check name before the job is on `main` would leave every other open pull request's merge group without the check, because the merge-group commit lacks the job until this pull request merges (inferred from DA3: the group commit is `main` plus the pull request). Responsible: Hari, after merge. Completion evidence: a read of the live ruleset listing `Codex review gate`, and the `merge_group` run of the next queued pull request printing `codex-review-gate: PASS`. Then a documentation pull request updates "Ruleset" row "Required status checks" and the G1 row; G1's condition 3 cites the tests of A1 on `main`. Gate it blocks: G1, and every class of "Merge autonomy" that needs G1.
2. Escapes metric, PR #6 baseline and merge workflow (`same-vendor-review`, `**Review unavailable:**`). Evidence: the issue body and "Escalation" assign them to #17. On the verdict path: no. Why deferred: [decision 7438008023](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7438008023) answer 4. Responsible: a later planning session of #17, whose plan proposes the escapes normalisation and says which October 2026 scope comments it takes up. Gate it blocks: none of G1.

## 11. Size estimate

Estimate, 2026-12-05, based on `scripts/decision-log.py` (237 lines) and its test (349 lines): script about 400 lines, tests about 780 lines, workflow 21 added lines, `test_workflow.py` 2 changed lines, `factory-implementation.md` 4 changed lines, `dotnet-verification.md` 1 changed line; 6 files, about 1210 changed lines. Size is reported, not enforced.

## 12. Plan-check questions

(a) Runtime-sized work: pagination of REST lists and GraphQL threads; cap 50 pages of 100 per list (R12, R15), exhaustion action: `api-error`, the gate fails closed. No other step scales with a runtime count.

(b) Stricter than the parent plan: there is no parent plan. Against GOVERNANCE "Merge rule": R6 requires a completed security review on H for every pull request, where the merge rule's third bullet requires it only for closed-list paths ([decision 7438008023](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7438008023) answer 2); R8 fails a Codex comment it cannot classify; R9a fails a pull request that ever drew a P0 or P1, where the merge rule lets a fixed and re-reviewed finding pass (answer 5); R9b blocks every security finding until resolved, where the merge rule names High severity (answer 1); R16 and R17 fail on an edited Codex comment or a missing finding ([decision 7438698598](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7438698598) point 1, [decision 7439178874](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7439178874) point 2); R1 and R2 fail when the merge-group commit cannot be bound to exactly one open pull request head on `main` (G1 acceptance (c)).

(c) Tests depending on code, data or behaviour neither on `main` nor in the pull request: none of the unit tests; each uses in-memory responses. The live behaviour they model is DA1 to DA6.

(d) Routes: section 8.

## 13. Sources

- GitHub, "Managing a merge queue", https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue, read 2026-12-05 through a reader subagent: "Once a pull request has passed all required branch protection checks, a user with write access" can add it; "A merge queue will wait for required checks to be reported before it can proceed with merging."; workflows reporting required checks need `merge_group` "as an additional trigger".
- GitHub, "Events that trigger workflows", `merge_group` row, https://docs.github.com/en/actions/writing-workflows/choosing-when-your-workflow-runs/events-that-trigger-workflows, read 2026-12-05: `GITHUB_SHA` is "SHA of the merge group".
- GitHub REST, commits, https://docs.github.com/en/rest/commits/commits, read 2026-12-05: "Get a commit" returns `parents`; "List pull requests associated with a commit": "If the commit is not present in the default branch, it will return merged and open pull requests associated with the commit."
- GitHub REST, pull request review comments, https://docs.github.com/en/rest/pulls/comments, read 2026-12-05: fields `commit_id`, `original_commit_id`, `in_reply_to_id`.
- GitHub GraphQL, pulls reference, https://docs.github.com/en/graphql/reference/pulls, read 2026-12-05 from a truncated fetch, summary only: `PullRequest.reviewThreads`, `PullRequestReviewThread.isResolved` and `comments`. GitHub, "Using global node IDs", https://docs.github.com/en/graphql/guides/using-global-node-ids, read 2026-12-05: "In REST, the global node ID field is named `node_id`. In GraphQL, it's an `id` field on the `node` interface."; its example passes a REST `node_id` to `node(id:)`. `test_thread_not_found` and `test_edit_object_not_found` make a mismatch fail closed.
- OpenAI, "Review GitHub pull requests with Codex", https://learn.chatgpt.com/codex/third-party/github, read 2026-12-05: "In GitHub, Codex flags only P0 and P1 issues"; no clean-result signal, check or state comment is stated.
- OpenAI, "Security Review", https://learn.chatgpt.com/docs/security/security-review, read 2026-12-05: severities **Critical**, **High**, **Medium**, **Low**; "By default, automatic Codex Security Reviews report **High** and **Critical** findings"; "The reporting threshold controls what Codex posts to GitHub."; no mapping to P badges; this repository's configured threshold is not known to this plan; "Check the task status and full report before interpreting an empty comment result as a completed review with no findings."
- Repository records read 2026-12-05 through REST: the comments and run cited in section 7.

Tools: GitHub REST through `gh api`, git, and web-fetch reader subagents for the documentation pages. No Kafka, librdkafka, Confluent.Kafka or Event Hubs behaviour is relied on (plan rule 1 does not apply).

## 14. Open questions for Hari

None. The questions of r2, r3 and r4 are answered by [decision 7438008023](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7438008023), [decision 7438698598](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7438698598) and [decision 7439178874](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7439178874).

## 15. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope of this plan, including any failure name, output line, pinned constant, file outside section 2, or the workflow text in 3.1; when acceptance A4 shows `api-error`; or when an open question above has no answer in a `## Decision` or `## Approval` on the issue.
