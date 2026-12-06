# Plan: move the cleanup ruleset pin to the reviewed revision

Issue: [#797](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/797). Pull request short name: `ruleset-pin`. Revision 2.

Changes since Revision 1, all from [plan check 7461437049](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/797#issuecomment-7461437049):
- Finding 2: D2 is listed under "Open questions for Hari" as Q2, for acceptance by name.
- Finding 3: D2 states that its evidence was taken idle (plan rule 3), with the check's literal text.
- Finding 4: section 9's exhaustion action uses the form AGENTS.md "Before opening a pull request" rule 11 sets, with the check's literal text; the behaviour is unchanged.

The backup-branch cleanup script refuses to delete anything because the `main-protection` ruleset changed on 2026-12-05 and the script only trusts the revision it was reviewed against. No check the workflow token can make replaces that pin (section 12), and Hari has now reviewed the new revision's bypass list, so this plan moves the pinned revision to `2026-12-05T22:02:24.519Z` and moves the tests with it. Nothing else in the script changes; one run of the cleanup workflow on `main` after merge shows that it deletes merged backups again.

Base commit: all line references are on `main` at `e34c3494dcbe39161a61c0dae24fb7153b0af0f6`.

## 1. Goal and authority

Goal: `scripts/cleanup-wip-branches.py` establishes `main` protection again at the current ruleset revision, so `cleanup-wip-branches.yml` deletes backup branches whose head is an ancestor of `main` (AGENTS.md "Before opening a pull request" rule 12).

Authority, in creation order:
- The issue body of #797 (author `haripraghash-bot`, `MEMBER`, `updated_at` 2026-12-06T17:07:39Z; its text is unchanged from the first read). It was opened under [decision 7460678760](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/774#issuecomment-7460678760) point 2 on issue 774. That decision is linked from the issue body, which is authority in its own right; it adds nothing to this plan beyond the issue body.
- [Decision 7461299222](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/797#issuecomment-7461299222) (created 2026-12-06T17:05:35Z, heading `## Decision`). It records Hari's review of scope item 1: every bypass actor of ruleset 24907776 is pull-request-only, read on 2026-12-06 at revision `2026-12-05T22:02:24.519Z`. It sets: "the pin may move to `2026-12-05T22:02:24.519Z` only. If `updated_at` read at implementation differs from that value, the ruleset changed after this review and the implementing session stops and hands off." It needs no thumbs-up (docs/agents/factory.md "Item lifecycle" step 3): this plan names no run of a workflow with a `parchwell-scenarios` job.
- [Control action 7461301920](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/797#issuecomment-7461301920) started this planning session. It carries none of the marker lines that make a control action authority, so it is a continuation, not authority.
- [Decision 7461329865](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/797#issuecomment-7461329865) (created 2026-12-06T17:07:39Z, heading `## Decision`, Hari's "option 1"). It turns scope item 3 from an open question into one the plan must answer: can the script establish that `main` is safe to clean around from data the workflow token can read, without a pin that Hari re-reviews after each ruleset change? If no, the plan moves the pin under decision 7461299222 and states why no bot-checkable replacement exists. Either way the change is Hari's to approve. Section 12 answers it: no.

Item approval: the issue has no `ready-for-agent` label (issue events read 2026-12-06, none). Hari's approval of this plan is the approval; the plan is reserved to him under docs/agents/factory.md "Control session" "Plan approval" items 1 and 2 (no `ready-for-agent`; `scripts/` matches the "Required reviewers" pattern `/scripts/`).

Correction to the issue body: it places the pin at line 29. On `main` the constant is at line 31; lines 29 and 30 are its comment.

## 2. Scope

Files allowed to change:
- `scripts/cleanup-wip-branches.py`: the value of `REVIEWED_RULESET_UPDATED_AT` (line 31) and the comment above it (lines 29 and 30).
- `infra/scripts/tests/test_cleanup_wip_branches.py`: the timestamp literals in `test_hidden_bypass_actors_require_reviewed_policy_and_safe_caller` (lines 627 to 666) and `test_reviewed_policy_is_rechecked_before_deletion` (lines 668 to 686), as section 6 sets.

Paths that must not change: every other file, and in particular every other line of `scripts/cleanup-wip-branches.py`, `.github/workflows/cleanup-wip-branches.yml` and its copy `docs/operations/workflows/cleanup-wip-branches.yml.txt`, and the `main-protection` ruleset itself (issue body, "Out of scope"). No backup branch is deleted by any route but the workflow (issue body, "Out of scope").

Hari-only path: yes. `/scripts/` is in the "Required reviewers" row of docs/agents/factory-implementation.md "Ruleset" and in class H2 of "Merge autonomy". Hari merges.

Size estimate (estimate, from the lines named above, 2026-12-06): 2 files, about 4 changed lines in the script and about 10 in the test file. Size is reported, not enforced.

## 3. External contracts

- C1. The constant `REVIEWED_RULESET_UPDATED_AT` in `scripts/cleanup-wip-branches.py` has the exact value `'2026-12-05T22:02:24.519Z'`. `reviewed_policy_timestamp` (lines 166 to 174) is unchanged, so `2026-12-05T22:02:24.519+00:00` stays equal to it.
- C2. The run summary and diagnostics of the script are unchanged, including `main protection could not be established` (line 38) and `ruleset: bypass list is hidden and reviewed policy or caller status does not match` (line 259).
- C3. The comment above the constant states that every bypass actor was verified as pull-request-only at this revision, and links decision 7461299222 as the review. It keeps the sentence "A changed revision requires a new review; hidden metadata is never an empty list." Its other wording is the implementer's.

## 4. Requirements

- R1. WHEN the implementing session starts, and again before each push and before it enables auto-merge, THEN it reads `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/rulesets/24907776 --jq .updated_at`. WHEN the value is not `2026-12-05T22:02:24.519Z` THEN it changes nothing further, pushes nothing further and hands off to Hari under AGENTS.md GOVERNANCE "Handoffs" (decision 7461299222).
- R2. WHEN the ruleset response has no `bypass_actors` field, `updated_at` equals `2026-12-05T22:02:24.519Z` (as `Z` or `+00:00`), `current_user_can_bypass` is `never` or `pull_requests_only`, and the other protection checks pass, THEN `Protection.check` returns and a backup whose head is an ancestor of `main` is deleted.
- R3. WHEN the ruleset response has no `bypass_actors` field and `updated_at` is `2026-11-29T07:05:19.014Z` (the old pin), `2026-12-05T22:02:24.518Z`, `2026-12-05T22:02:24.520Z`, `None` or absent, THEN the script deletes nothing, exits 1, and reports `main protection could not be established` with a diagnostic.
- R4. WHEN the first ruleset read matches the reviewed revision and the read before deletion returns `2026-12-05T22:02:24.520Z` THEN nothing is deleted, the exit is 1 and the diagnostic is `ruleset: bypass list is hidden and reviewed policy or caller status does not match`.
- R5. Every other behaviour of the script is unchanged; every other test in the file passes unchanged.

## 5. Invariants and safety rules

- The fail-closed design stays: a hidden bypass list is trusted only at the reviewed revision. This plan does not change that design (issue body scope item 3; section 12).
- No workflow file changes (AGENTS.md hard safety rule 8). The cleanup workflow has no `parchwell-scenarios` job (`.github/workflows/cleanup-wip-branches.yml` lines 13 to 28), so its dispatch needs no decision under that rule.
- No secret, token or identifier is added (hard safety rule 7). The ruleset ID 24907776 is already on `main` at line 24.

Standing fixture rule (plan rule 2): when an existing test's fixture is rejected by the new pin, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it; the cold review and Codex review check each listed change. Basis: [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2. Section 6 already names every fixture the pin forces; the rule covers any that section missed.

## 6. Test map

All in `infra/scripts/tests/test_cleanup_wip_branches.py`. Every assertion now in each test stays.

- T1 (R2, R3), `test_hidden_bypass_actors_require_reviewed_policy_and_safe_caller`:
  - Accepting loop: callers `('never', 'pull_requests_only')` by timestamps `('2026-12-05T22:02:24.519Z', '2026-12-05T22:02:24.519+00:00')`, replacing `2026-11-29T07:05:19.014Z` and `2026-11-29T07:05:19.014+00:00`. Expected: exit code 0, backup status `deleted`, backup ref gone.
  - `baseline['updated_at'] = '2026-12-05T22:02:24.519Z'`.
  - Rejected `updated_at` values: `('2026-12-05T22:02:24.518Z', '2026-12-05T22:02:24.520Z', '2026-11-29T07:05:19.014Z', None)`. The first two replace `.013Z` and `.015Z`, keeping the one-millisecond boundary on each side; the third is new and shows the old pin is no longer trusted. The `updated_at`-absent variant stays. Expected for each, unchanged: exit code 1, row reason `main protection could not be established`, backup ref unchanged, no push, diagnostics not empty.
- T2 (R4), `test_reviewed_policy_is_rechecked_before_deletion`: first ruleset read `2026-12-05T22:02:24.519Z`, later reads `2026-12-05T22:02:24.520Z`. Expected, unchanged: exit code 1, backup ref unchanged, no push, diagnostics contain `ruleset: bypass list is hidden and reviewed policy or caller status does not match`.
- T3 (R5): every other test in the file passes unchanged, including `test_workflow_contract_and_mirror`.

## 7. Deployment assumptions

- D1. The workflow's own token reads the ruleset as the failing run did: `bypass_actors` hidden, and `current_user_can_bypass` `never` or `pull_requests_only`. Evidence, taken on fresh workflow runs on `main`, idle (no load): `scripts/cleanup-wip-branches.py` and the workflow are identical between run [47378161804](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/47378161804) (2026-12-04, head `ef68e4380c6f8f8ea83cb40af593caba7ad84edc`, success, `deleted: 4`) and run [47670951708](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/47670951708) (2026-12-06, head `e34c3494dcbe39161a61c0dae24fb7153b0af0f6`, failure) (`git diff --stat` between the two heads on those two files is empty). The failing run passed line 249 and stopped at line 259, so the caller status was safe or absent; a 2026-12-04 success through the hidden-list branch needs it safe. Inferred, not shown: that the caller status was safe rather than absent, and that it has not changed. No offline test covers the workflow token. Risk if wrong: the cleanup keeps refusing, fails closed and deletes nothing. The post-merge run (section 8, item 6) shows it. This assumption waits for Hari's acceptance by name (Q1).
- D2. The ruleset stays at revision `2026-12-05T22:02:24.519Z` until the post-merge run. Read as `haripraghash-bot` at 2026-12-06T17:06:52Z on a fresh request, idle (no load): `updated_at` `2026-12-05T22:02:24.519Z`, no `bypass_actors`, `current_user_can_bypass` `never`, enforcement `active`, conditions `~DEFAULT_BRANCH`, rules include `deletion` and `non_fast_forward`; effective rules for `main` carry both with source `Repository` and ruleset 24907776. R1 covers a change before merge; a change after merge makes the run fail closed again, which the run reports. No offline test covers the interval from merge to the post-merge run; this assumption waits for Hari's acceptance by name (Q2).

## 8. Acceptance commands

1. `python3 -m unittest discover -s infra/scripts/tests -p test_cleanup_wip_branches.py -v`: every test passes.
2. `git grep -n "2026-11-29T07:05:19" -- scripts/cleanup-wip-branches.py`: exit 1 (no match).
3. `git diff --name-only origin/main...HEAD`: exactly `infra/scripts/tests/test_cleanup_wip_branches.py` and `scripts/cleanup-wip-branches.py`.
4. `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/rulesets/24907776 --jq .updated_at`: `2026-12-05T22:02:24.519Z`, at each point R1 names.
5. `npm run check:docs` under docs/agents/pull-requests.md rule 8, and the cold review of that rule.
6. After merge, once: `gh api -X POST repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/workflows/cleanup-wip-branches.yml/dispatches -f ref=main`. Evidence: the run's conclusion is `success`, its summary has no `Error:` line and `retained_error: 0`. Any count of `deleted` is accepted, zero included, because it depends on which backups are merged at that time. Section 9 sets who runs it.

## 9. Deferred work

- Post-merge cleanup run (acceptance command 6; issue body scope item 2). Evidence it is needed: the failing run 47670951708. On the verdict path: no; it is factory upkeep. Deferral is permitted because the workflow runs only on `refs/heads/main` (`.github/workflows/cleanup-wip-branches.yml` line 15) and checks out the dispatched `main` revision (line 22), so the new pin cannot run before merge. Responsible: the control session of issue 797; with none running, the next session Hari starts on this issue. Prerequisite: the pull request has merged and R1's read still returns the reviewed revision. Cap: one run. Exhaustion action: `record the gap and continue`. A second dispatch is a decision beyond authority, so the session records the run link and its summary in a `## Control action` comment and hands off to Hari under AGENTS.md GOVERNANCE "Handoffs"; there is no second dispatch without his decision. Completion evidence: a `## Control action` comment on this issue with the run link and its summary counts. It blocks no gate.

## 10. Plan-check questions

- (a) Work sized at runtime: the post-merge run touches as many backups as exist (61 enumerated on 2026-12-06), bounded by the script's own `BRANCH_LIMIT` of 100 (line 33) and `RUN_SECONDS` of 900 (line 34), and capped at one run in section 9.
- (b) Stricter than a parent plan: there is no parent plan. The plan is stricter than the issue body in one place: T1 adds the old pin as a rejected value.
- Decision 7461329865: answered in section 12.
- (c) Dependencies not on `main` or in the pull request: the workflow token's view of the ruleset (D1) and the ruleset revision (D2).
- (d) Routes, on `main` at `e34c3494dcbe39161a61c0dae24fb7153b0af0f6`:
  - `Docs skip gate` (`.github/workflows/dotnet-verification.yml` lines 15 to 34): `scripts/docs-skip-gate.py` lines 136 to 138 and 159 to 165 class any path that is not an allowlisted document as `non_doc_path`, so this change runs every check.
  - `Lifecycle verification` (same file, job `lifecycle-verification`, lines 315 to 389): runs `python3 -m unittest discover -s infra/scripts/tests -p 'test_*.py'` on the pull request head, so the updated tests run there and must pass.
  - `.NET verification` aggregate (same file, job `dotnet-verification`, lines 234 to 314): its gate steps judge verifier tests, mutation inputs and build files; this change touches none of their paths, and they run on any change.
  - `Codex review gate` (same file, from line 390) and the required reviewers rule: their outcome is a review or approval, so they are not routes.
  - `cleanup-wip-branches.yml` after merge: lines 3, 4 and 15 allow a `workflow_dispatch` on `main`; `Protection.check` lines 229 to 259 accept the ruleset as read in D2 once line 31 holds the new value. Whether the workflow token reads it the same way is D1.

## 11. Sources

- `scripts/cleanup-wip-branches.py`, `infra/scripts/tests/test_cleanup_wip_branches.py`, `.github/workflows/cleanup-wip-branches.yml`, `.github/workflows/dotnet-verification.yml`, `scripts/docs-skip-gate.py`, on `main` at the base commit.
- Runs 47378161804 and 47670951708: run metadata and job logs read with `gh api` on 2026-12-06.
- Ruleset 24907776 and effective rules for `main`: read with `gh api` as `haripraghash-bot` on 2026-12-06 (D2).
- GitHub REST documentation, "Get a repository ruleset", https://docs.github.com/en/rest/repos/rules#get-a-repository-ruleset, read 2026-12-06 with the WebFetch tool through a subagent: "To prevent leaking sensitive information, the bypass_actors property is only returned if the user making the API request has write access to the ruleset." The page lists no permission for the endpoint and does not describe `current_user_can_bypass` beyond its values `always`, `pull_requests_only`, `never`, `exempt`.
- GitHub REST documentation, "Get repository ruleset history" and "Get repository ruleset version", same page, and "List repository rule suites", https://docs.github.com/en/rest/repos/rule-suites, read 2026-12-06 with the WebFetch tool through a subagent: history versions list `version_id`, `actor` and `updated_at`; a version's `state` is "required, object" with no fields listed; rule suite `result` is one of `pass`, `fail`, `bypass`. Neither page states a required permission.
- GitHub Actions documentation, "Workflow syntax", section `permissions`, https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions#permissions, read 2026-12-06 the same way: the `GITHUB_TOKEN` permission keys listed in section 12; `administration` is not among them.
- Ruleset history and rule suites: `gh api` as `haripraghash-bot` on 2026-12-06, both HTTP 403 "Resource not accessible by integration"; repository permissions read the same day: `admin` false, `maintain` false, `push` true.
- Plan rule 1 (external behaviour): the plan relies on no Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour.

## 12. Scope item 3: can a check the bot can make replace the pin?

Answer: no. This plan therefore keeps the per-revision pin and moves it (decision 7461329865 point 3).

The protection property the pin gives. The script deletes a backup only when its head is an ancestor of `main` (lines 279 and 280), so after deletion its commits survive only in `main`. That holds only while nobody can rewrite or delete `main`. The ruleset's `deletion` and `non_fast_forward` rules (lines 244 to 247) block that for everyone except bypass actors whose bypass is not limited to pull requests. When the token can read the bypass list, lines 252 to 256 require every actor to be `pull_request` only. When it cannot, lines 257 to 259 accept the ruleset only at the revision a person read as pull-request-only (comment, lines 29 and 30), and only for a caller whose own status is `never` or `pull_requests_only` (lines 248 to 251). So the pin stands in for a read of the bypass list that the token cannot make.

Why no data the workflow token can read does the same:
- The bypass list itself. GitHub: "the bypass_actors property is only returned if the user making the API request has write access to the ruleset" (section 11). The workflow token's permission keys are `actions`, `artifact-metadata`, `attestations`, `checks`, `code-quality`, `contents`, `copilot-requests`, `deployments`, `id-token`, `issues`, `discussions`, `packages`, `pages`, `pull-requests`, `security-events`, `statuses` and `vulnerability-alerts`; none is `administration` (section 11). Observed: run 47670951708 reached line 257, which runs only when `bypass_actors` is absent, so the list was hidden from the workflow token. The bot account (`push` true, `admin` false) also gets no `bypass_actors` (D2).
- `current_user_can_bypass`. It describes only the caller. It says nothing about the organization admin or repository admin roles that Hari's review lists, which are the actors who could rewrite `main`.
- Ruleset history (`GET .../rulesets/24907776/history`). Its versions carry `version_id`, `actor` and `updated_at`; a version's `state` is documented only as an object, and the page does not say whether it includes `bypass_actors` (section 11). Read as the bot on 2026-12-06: HTTP 403 "Resource not accessible by integration". Not read with the workflow token. Even if it were readable, the bot could show only that a newer revision exists, not that its bypass list is still pull-request-only, unless `state` included the list, which the documentation does not state.
- Rule suites (`GET .../rulesets/rule-suites`). They report pushes whose result was `bypass` (section 11). Read as the bot on 2026-12-06: HTTP 403 "Resource not accessible by integration". Not read with the workflow token. Even if readable, they show a bypass after it happened; they do not show that a bypass cannot happen after the backup is deleted, which is the property the pin protects.

What would work, outside this plan. A credential with write access to the ruleset would let the script read the list on every run, and lines 252 to 256 already check it. Such a credential can also change `main` protection, so it would sit in a workflow that deletes branches. That is not data the workflow token can read, so decision 7461329865 does not ask for it; it would be a new issue for Hari.

The cost of keeping the pin. Every ruleset change stops the cleanup until Hari reviews the bypass list and a pull request under `/scripts/` moves the pin; backups accumulate in between (61 enumerated on 2026-12-06, run 47670951708).

## 13. Open questions for Hari

- Q1. Accept D1 by name: the workflow token's caller status is inferred, not shown, and only the post-merge run shows it. If it is wrong, the cleanup fails closed and deletes nothing.
- Q2. Accept D2 by name: nothing tests that the ruleset stays at revision `2026-12-05T22:02:24.519Z` from merge to the post-merge run. If it changes, the run fails closed, deletes nothing and reports it; the pin then needs a new review.

## 14. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope, or when R1's read differs from `2026-12-05T22:02:24.519Z`.
