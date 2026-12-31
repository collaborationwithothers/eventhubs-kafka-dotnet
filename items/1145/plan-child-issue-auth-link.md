# child-issue-auth-link contract-grade plan

Tightens child-issue authorization in Gate G6 (`scripts/plan-scope-gate.py`) so that `Parent items:` in an editable child issue body cannot delegate Hari's `ready-for-agent` authorization unless Hari also authenticated the child link. Updates unit tests in `scripts/tests/test_plan_scope_gate.py` and the G6 contract row in `docs/agents/factory-merge-autonomy.md`.

- **Revision:** rev 2
- **Base commit (`main`):** `921a852bcabc43a3ccff4009a57412e11592bfa3`
- **Issue:** [#1145](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1145)
- **PR name:** `child-issue-auth-link`

## 1. Goal and authority

### Authorities in creation order

1. [Issue #1145](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1145) body (`updated_at: 2026-12-31T06:02:22Z`, authored by `haripraghash-bot`, trusted `MEMBER`), labeled `ready-for-agent` by `haripraghash` (`id=32069184`, `type=User`) at `2026-12-31T06:02:14Z` (event `41335651731`), with tool assignment `Tool: Antigravity` in comment [#8245928203](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1145#issuecomment-8245928203).
2. No `## Decision`, `## Approval`, or `## Control action` comments exist on issue #1145 (`scripts/decision-log.py --issue 1145` exited 0 with zero decision or approval comments).

### Quoted binding sections of issue #1145

> ## Outcome
>
> A child issue may inherit Hari's `ready-for-agent` authorization from `Parent items:` only when the child link itself is authenticated by Hari.
>
> ## Acceptance criteria
>
> - [ ] When `Parent items:` is present in a child issue body, `scripts/plan-scope-gate.py` requires **both** every listed parent issue to carry Hari's active `ready-for-agent` authorization **and** either (a) the child issue itself carries Hari's active `ready-for-agent` label or (b) an immutable Hari-authored (`id=32069184`, `type=User`) comment on the parent issue links the child issue.
> - [ ] Unit tests in `scripts/tests/test_plan_scope_gate.py` verify that an unlabeled child issue naming an unrelated authorized parent in `Parent items:` fails closed with `issue-not-authorized`, while an authenticated child link passes.
> - [ ] The approved contract in `docs/agents/factory-merge-autonomy.md` (`G6`) matches the tightened check.

### Downstream dependency note

This pull request touches class H2 Hari-only paths (`/scripts/` and `/docs/agents/`), so Hari's review approval is required to merge it. Per issue #1145 context, this fix must land on `main` before the separate class-admission pull request for `A1` through `A4` (issue #1133) takes effect. No work is deferred out of this pull request.

## 2. Scope

### Files allowed to change

- `scripts/plan-scope-gate.py`
- `scripts/tests/test_plan_scope_gate.py`
- `docs/agents/factory-merge-autonomy.md`

### Paths that must not change

Every other file in the repository, including `.github/workflows/`, `scripts/gate-route.py`, `scripts/codex-review-gate.py`, `docs/engineering/startup-budgets.md`, `AGENTS.md`, `src/`, `tests/`, `scenarios/`, and `results/`.

### Size estimate

Estimate: 140 to 190 changed lines across 3 files (basis: ~40 lines in `scripts/plan-scope-gate.py`, ~100 to 145 lines of new unit tests and fake-transport support in `scripts/tests/test_plan_scope_gate.py`, and 1 table-row update in `docs/agents/factory-merge-autonomy.md`; estimated 2026-12-31).

## 3. External contracts

### CLI, exit codes, and failure names

- Command: `python3 -I scripts/plan-scope-gate.py check` (unchanged).
- Exit codes: `0` (pass or skip), `1` (rejected), `2` (usage or git/CLI error) (unchanged).
- Output prefix: `plan-scope-gate: ` (unchanged).
- `FAILURE_NAMES`: unchanged; child-link authentication rejections emit `issue-not-authorized`, and GitHub API read failures or page-cap exhaustion emit `api-error`.

### GitHub REST endpoints read for child-issue authorization

1. `GET /repos/{repo}/issues/{plan_issue}` (already read).
2. `GET /repos/{repo}/issues/{parent}` and `GET /repos/{repo}/issues/{parent}/events?per_page=100&page=N` for each listed parent in `Parent items:` (already read, capped at `MAX_PARENTS = 20` and `MAX_PAGES = 50`).
3. `GET /repos/{repo}/issues/{plan_issue}/events?per_page=100&page=N` when `plan_issue` currently carries the `ready-for-agent` label, to verify branch (a) (capped at `MAX_PAGES = 50`).
4. `GET /repos/{repo}/issues/{parent}/comments?per_page=100&page=N` when `Parent items:` is present, every listed parent passes `is_issue_authorized`, and branch (a) is false (read via `read_list_all`, `PAGE_SIZE = 100`, `MAX_PAGES = 50`, stopping on the first listed parent that contains a qualifying Hari-authored comment).

### Child-link matching contract on parent comments

A comment on a listed authorized parent authenticates `plan_issue` if and only if both hold:

1. **Immutable Hari authorship:** `is_hari_author(comment)` is true, meaning `comment["user"]` is a dict with `id == 32069184` (`HARI_ID`) and `type == "User"` (`HARI_TYPE`). `user.login` is never trusted.
2. **Child issue link outside fenced code blocks:** Over top-level lines returned by `iter_top_level_lines(str(comment.get("body") or ""))` (skipping backtick and tilde fenced code blocks), at least one line matches either:
   - Shorthand same-repo issue reference: `(?<![A-Za-z0-9_/#-])#<plan_issue>(?![0-9])`
   - Full same-repo GitHub issue URL: `(?<![A-Za-z0-9._/-])https://github\.com/{re.escape(repo)}/issues/{plan_issue}(?![0-9A-Za-z_/-])`

Examples that match for `plan_issue = 1133` and `repo = "collaborationwithothers/eventhubs-kafka-dotnet"`:
- `Created child issue #1133 for PR 2.`
- `Track in (#1133) and [#1133].`
- `See https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1133`
- `See https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1133#issuecomment-99`

Examples that do not match:
- `#11330` (prefix collision)
- `other/repo#1133` or `foo#1133` or `##1133`
- `https://github.com/other/repo/issues/1133` (different repository)
- `https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/1133` (pull request URL)
- `https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1001#issuecomment-1133` (comment ID, not issue link)
- `#1133` appearing only inside a fenced code block (`` ``` `` or `~~~`)

### Rule pointer text (`scripts/plan-scope-gate.py`)

`RULE_POINTERS["issue-not-authorized"]` keeps target `("docs/agents/factory-merge-autonomy.md", "Merge autonomy", "G6")` and uses this single-line ASCII fix text:

```text
ask Hari to apply the ready-for-agent label on the plan issue (and every Parent items parent, or link the child issue from a Hari-authored comment on an authorized parent), or to approve this head commit
```

### Contract wording (`docs/agents/factory-merge-autonomy.md`, `## Merge autonomy`, `G6` row)

In the `What it rejects` cell of the `G6 Plan scope and provenance` row (currently line 22), replace:

```text
an issue (or child `Parent items:` parent) without Hari's active `ready-for-agent` authorization;
```

with:

```text
an issue without Hari's active `ready-for-agent` authorization, or a child issue with `Parent items:` where any listed parent lacks Hari's active `ready-for-agent` authorization or where neither the child issue itself carries Hari's active `ready-for-agent` authorization nor an immutable Hari-authored (`id=32069184`, `type=User`) comment on a listed parent links the child issue;
```

No other row, heading, or section in `docs/agents/factory-merge-autonomy.md` changes.

## 4. Requirements

- **R1 (Non-child issue unchanged):** WHEN `plan_issue` has no stripped body line starting with `Parent items:`, THEN `verify_issue_authorization` verifies `plan_issue` carries Hari's active `ready-for-agent` authorization via `is_issue_authorized` and returns `None` if authorized or the failure detail (emitted as `issue-not-authorized`) if not.
- **R2 (Every listed parent must be authorized):** WHEN `plan_issue` has one or more stripped body lines starting with `Parent items:`, THEN `verify_issue_authorization` extracts deduplicated positive integer parent numbers in order (rejecting an empty list or `len(parents) > MAX_PARENTS` with `issue-not-authorized`) and calls `is_issue_authorized(get, repo, parent)` for every listed parent. WHEN any listed parent is not authorized (missing label, non-Hari actor, unlabeled by Hari, or pull request), THEN `verify_issue_authorization` immediately returns `f"parent {detail}"` (emitted as `issue-not-authorized`) without reading parent comments, even if `plan_issue` itself carries Hari's `ready-for-agent` label or another parent links `plan_issue`.
- **R3 (Branch (a): child issue itself carries Hari's active `ready-for-agent` authorization):** WHEN `Parent items:` is present and every listed parent passes `is_issue_authorized`, THEN `verify_issue_authorization` checks whether `plan_issue` itself passes `is_issue_authorized`. WHEN that check passes, THEN `verify_issue_authorization` returns `None` (authorized) without reading any parent issue's comments.
- **R4 (Branch (b): immutable Hari-authored comment on a listed authorized parent links the child):** WHEN `Parent items:` is present, every listed parent passes `is_issue_authorized`, and branch (a) fails (for example, child lacks the `ready-for-agent` label, or the label was applied by a bot or later removed by Hari), THEN `verify_issue_authorization` iterates through `parents` in order, fetches `/repos/{repo}/issues/{parent}/comments` with `read_list_all`, and checks whether any comment satisfies the child-link matching contract in Section 3 (`is_hari_author(comment)` and shorthand or full same-repo URL match outside fenced code blocks). WHEN a listed parent has such a comment, THEN `verify_issue_authorization` immediately returns `None` (authorized) and stops fetching comments for remaining parents.
- **R5 (Fail-closed when unauthenticated or on API failure):** WHEN `Parent items:` is present, every listed parent passes `is_issue_authorized`, branch (a) fails, and no listed parent has a qualifying Hari-authored comment linking `plan_issue`, THEN `verify_issue_authorization` returns a non-empty detail string naming `plan_issue`, which `run()` emits as `FAIL issue-not-authorized` (exit 1). WHEN any parent comment read fails (non-200 HTTP status, non-list/non-dict JSON, or hitting the `MAX_PAGES = 50` full-page cap), THEN `read_list_all` raises `ApiError` and `run()` emits `FAIL api-error` (exit 1).
- **R6 (Pointer and contract alignment):** WHEN `issue-not-authorized` is emitted, THEN `RULE_POINTERS["issue-not-authorized"]` matches Section 3, and the `G6` row in `docs/agents/factory-merge-autonomy.md` matches Section 3.
- **R7 (Standing fixture rule):** When an existing test's fixture is rejected by a new check, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; or (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion, or changing a check. The PR implementation notes list each change with the check that forces it. (Note: existing child-parent tests `both_ok` and `parents_20` in `scripts/tests/test_plan_scope_gate.py` already have Hari's active `ready-for-agent` label on `ISSUE` by default in `FakeGitHub.__init__`, so they satisfy R3 without fixture changes; `FakeGitHub.get` adds `/repos/{REPOSITORY}/issues/{num}/comments` handling for `extra_issues` to test R4 and R5 offline.)

## 5. Invariants and safety rules

- **No untrusted delegation:** Editable `Parent items:` text in a child issue body never authorizes the child on its own.
- **Immutable identity only:** Both label events (`actor.id == 32069184`, `actor.type == "User"`) and parent comments (`user.id == 32069184`, `user.type == "User"`) check immutable numeric ID and actor type, never `login`.
- **Fail-closed on partial or failed reads:** Any HTTP error, malformed JSON, or 50-page cap exhaustion emits `api-error` and rejects (exit 1).
- **Bounded work:** At most `MAX_PARENTS = 20` parents and `MAX_PAGES = 50` pages of `100` comments per parent.
- **Standard library and offline tests:** `scripts/plan-scope-gate.py` uses only the Python standard library; `scripts/tests/test_plan_scope_gate.py` makes zero network calls.
- **Protected scope:** No changes to `.github/workflows/`, `docs/engineering/startup-budgets.md`, `scenarios/`, or `results/`.

## 6. Test map

All tests live in `scripts/tests/test_plan_scope_gate.py`. Existing `test_issue_authorization_and_child_parents` stays intact. Add a new test method `test_child_issue_parent_link_authentication` in `PlanScopeGateTests` (extending `FakeGitHub.get` to serve `info.get("comments", [])` on `/repos/{REPOSITORY}/issues/{num}/comments` for `extra_issues`):

| Req | Test case in `test_child_issue_parent_link_authentication` | Inputs | Literal expected result | Wrong implementation it rejects |
|---|---|---|---|---|
| R5 | Unlabeled child naming unrelated authorized parent | `issue_body="Parent items: #1001\n"`, `issue_labels=()`, `issue_events=[]`, `#1001` authorized with `comments=[]` | `rc == 1`, `FAIL issue-not-authorized`, `rule issue-not-authorized`, `fix issue-not-authorized`, `rejected: findings 1` | Current `main` behavior that trusts `Parent items:` without authenticating the child link |
| R5 | Bot-labeled child naming unrelated authorized parent | `issue_body="Parent items: #1001\n"`, `issue_labels=("ready-for-agent",)`, `issue_events=[labeled by BOT]`, `#1001` authorized with `comments=[]` | `rc == 1`, `FAIL issue-not-authorized` | Checking `"ready-for-agent" in labels` on child without verifying Hari's label event |
| R5 | Hari-unlabeled child naming unrelated authorized parent | `issue_body="Parent items: #1001\n"`, `issue_labels=("ready-for-agent",)`, `issue_events=[labeled by HARI, unlabeled by HARI]`, `#1001` authorized with `comments=[]` | `rc == 1`, `FAIL issue-not-authorized` | Accepting any historical Hari `labeled` event instead of the newest Hari event |
| R4 | Unlabeled child with Hari shorthand link `#1133` on authorized parent | `issue_labels=()`, `issue_events=[]`, `#1001` authorized with Hari comment `"Created child #1133."` | `rc == 0`, `lines[-1].startswith("plan-scope-gate: PASS ")` | Requiring branch (a) unconditionally and ignoring branch (b) |
| R4 | Unlabeled child with Hari full issue URL on authorized parent | `issue_labels=()`, `issue_events=[]`, `#1001` authorized with Hari comment `"Track https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1133"` | `rc == 0`, `lines[-1].startswith("plan-scope-gate: PASS ")` | Matching only `#1133` shorthand and rejecting full URLs |
| R4 | Unlabeled child with Hari full issue URL plus `#issuecomment-99` fragment | `issue_labels=()`, `issue_events=[]`, `#1001` authorized with Hari comment `"See https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1133#issuecomment-99"` | `rc == 0`, `lines[-1].startswith("plan-scope-gate: PASS ")` | Rejecting `#` fragment suffix on full issue URL |
| R4 | Unlabeled child with two authorized parents, link on second parent | `Parent items: #1001, #1002`, both authorized, `#1001` `comments=[]`, `#1002` has Hari comment `"Child #1133"` | `rc == 0`, `lines[-1].startswith("plan-scope-gate: PASS ")` | Checking only `parents[0]` or requiring every parent to comment |
| R2 | Unlabeled child with two parents, first links child, second unauthorized | `Parent items: #1001, #1002`, `#1001` authorized + Hari comment `"Child #1133"`, `#1002` `labels=[]`, `events=[]` | `rc == 1`, `FAIL issue-not-authorized` | Returning authorized on first parent comment match before verifying all listed parents |
| R2 | Hari-labeled child with one unauthorized parent | `Parent items: #1001`, child authorized by Hari, `#1001` `labels=[]`, `events=[]` | `rc == 1`, `FAIL issue-not-authorized` | Treating branch (a) as OR with parent authorization instead of AND |
| R3 | Hari-labeled child with authorized parent skips parent comment fetch | `Parent items: #1001`, child authorized by Hari, `#1001` authorized (no comments route needed) | `rc == 0`, zero requests to `/repos/{REPOSITORY}/issues/1001/comments` | Fetching parent comments even when branch (a) already passes |
| R5 | Non-Hari or spoofed parent comment authors (4 subtests: `BOT`, `COLLABORATOR`, spoofed `login="haripraghash"` with `id=999999`, Hari `id=32069184` with `type="Bot"`) | `issue_labels=()`, `issue_events=[]`, `#1001` authorized with comment `"Child #1133"` by each non-Hari/spoofed author | Each subtest: `rc == 1`, `FAIL issue-not-authorized` | Checking `user.login`, `is_recognized_author`, or `is_trusted_non_codex` instead of `is_hari_author` |
| R5 | Non-matching link forms in Hari comment (6 subtests: `#11330`, `https://github.com/{REPOSITORY}/issues/1001#issuecomment-1133`, `https://github.com/other/repo/issues/1133`, `other/repo#1133`, `https://github.com/{REPOSITORY}/pull/1133`, fenced `` ```\n#1133\n``` ``) | `issue_labels=()`, `issue_events=[]`, `#1001` authorized with Hari comment containing each non-matching text | Each subtest: `rc == 1`, `FAIL issue-not-authorized` | Substring match `f"#{plan_issue}" in body`, unanchored regex, or ignoring fenced code blocks |
| R5 | Parent comments API HTTP 500 error | `issue_labels=()`, `issue_events=[]`, `#1001` authorized, override returns `(500, None)` for `/issues/1001/comments` | `rc == 1`, `FAIL api-error` | Swallowing API errors or treating them as empty comment lists |
| R5 | Parent comments 50-page cap exhaustion | `issue_labels=()`, `issue_events=[]`, `#1001` authorized, override returns 100 filler comments on every page of `/issues/1001/comments` | `rc == 1`, `FAIL api-error`, exactly `50` requests to `/issues/1001/comments` | Reading only page 1 or omitting `MAX_PAGES = 50` enforcement |
| R6 | Existing `RulePointerTests` in `scripts/tests/test_gate_route.py` | Unchanged test suite run against updated `scripts/plan-scope-gate.py` and `docs/agents/factory-merge-autonomy.md` | `rc == 0`, 43 tests pass (`test_every_code_has_a_pointer`, `test_every_pointer_names_an_existing_section`, `test_pointer_lines_are_ascii`) | Non-ASCII punctuation or newline in `RULE_POINTERS`, or broken `## Merge autonomy` heading |

## 7. Deployment assumptions

None. This change uses only GitHub REST endpoints already called by `scripts/plan-scope-gate.py` inside the existing `.NET verification` job. No container image, Helm chart, Azure resource, or new GitHub runtime behavior is assumed.

## 8. Acceptance commands

1. `python3 -I -m unittest discover -s scripts/tests -p test_plan_scope_gate.py -v`
   - Evidence: exits 0; all tests pass (17 tests: 16 existing + `test_child_issue_parent_link_authentication`).
2. `python3 -I -m unittest discover -s scripts/tests -p test_gate_route.py -v`
   - Evidence: exits 0; all 43 tests pass.
3. `python3 -I scripts/startup-bytes.py check --rev HEAD`
   - Evidence: exits 0; prints `startup-bytes: PASS 15 cells`.
4. On Mac (partial run per `docs/agents/session-rules.md` rule 13): `./scripts/mac-checks.sh --python scripts/tests/test_plan_scope_gate.py --python scripts/tests/test_gate_route.py`
   - Evidence: exits 0 (reported as partial run, not the CI gate).
5. CI checks on the PR (`dotnet-verification.yml` and `docs-advisory.yml`):
   - Evidence: `.NET verification` (including `Test the plan scope gate`, `Test the gate routing`, `Check admitted-path plan scope and provenance`, and `startup-bytes.py`), `Codex review gate`, and `docs-advisory` (`npm run test:docs && npm run check:docs`) all pass.

## 9. Plan-check questions (a) to (f)

- **(a) Steps whose effort scales with an unknown runtime count, and their caps:**
  - Parent authorization and parent comment scans scale with the number of parent issues in `Parent items:`, capped at `MAX_PARENTS = 20` (exhaustion returns `issue-not-authorized`).
  - Reading `/repos/{repo}/issues/{parent}/comments` and `/repos/{repo}/issues/{plan_issue}/events` scales with comments/events per issue, capped at `MAX_PAGES = 50` pages of `PAGE_SIZE = 100` (exhaustion raises `ApiError` and fails closed with `api-error`).
  - No other step scales with an unknown count.
- **(b) Strictness or breadth compared with authority:**
  - Matches issue #1145 `Outcome` and `Acceptance criteria` without broadening scope. Requires every listed parent to carry Hari's active `ready-for-agent` authorization AND either (a) child carries Hari's active `ready-for-agent` authorization or (b) at least one listed parent has an immutable Hari-authored (`id=32069184`, `type=User`) comment linking the child issue. Pinning link syntax to `#<plan_issue>` or `https://github.com/{repo}/issues/{plan_issue}` outside fenced code blocks prevents spoofing via prefix collisions, comment-ID fragments, cross-repo links, or PR URLs while accepting every normal GitHub issue link.
- **(c) Dependencies outside `main` and the pull request:**
  - None. All unit tests run offline against in-memory fakes; no external service or unmerged branch is required.
- **(d) Routes on `main` (`921a852bcabc43a3ccff4009a57412e11592bfa3`) that must accept this change:**
  1. `.github/workflows/dotnet-verification.yml` lines 285 (`gate-route.py --gate G6 -- python3 -I scripts/plan-scope-gate.py check`), 323 (`test_plan_scope_gate.py`), 333 (`test_gate_route.py`), and 365 (`startup-bytes.py check --rev HEAD`): accepts the change because all unit tests pass, `FAILURE_NAMES` is unchanged, and no startup-budget file is modified.
  2. `scripts/tests/test_gate_route.py` lines 363-425 (`RulePointerTests`): accepts the change because `RULE_POINTERS` keys equal `set(FAILURE_NAMES) | {"usage", "error"}`, `docs/agents/factory-merge-autonomy.md` keeps `## Merge autonomy`, and `RULE_POINTERS["issue-not-authorized"]` stays single-line ASCII.
  3. `docs/engineering/startup-budgets.md` lines 8-536: does not list `docs/agents/factory-merge-autonomy.md` in any cell's `reads`, so `scripts/startup-bytes.py` accepts the change unchanged.
  4. `.github/workflows/docs-advisory.yml` lines 1-23 (`npm run test:docs && npm run check:docs`): accepts the change because the `G6` row edit uses ASCII punctuation only and valid markdown table syntax.
  5. `docs/agents/factory-implementation.md` "Ruleset" lines 24-45 (line 33 `Required reviewers`): `/scripts/` and `/docs/agents/` are Hari-only paths, so the ruleset requires Hari's approval to merge; this is expected.
- **(e) Inputs of checks defined by this plan:**
  - Check: `verify_issue_authorization` child-link check in `scripts/plan-scope-gate.py`.
  - Fixed independent inputs: `HARI_ID = 32069184`, `HARI_TYPE = "User"`, `MAX_PARENTS = 20`, `MAX_PAGES = 50`, `PAGE_SIZE = 100`, `PARENT_ITEMS_PREFIX = "Parent items:"` (module constants); `repo` (`GITHUB_REPOSITORY` env var); `plan_issue` (integer parsed from the PR's linked plan path, verified against GitHub issue records).
  - Untrusted data judged: `issue["body"]` (`Parent items:` text). It cannot select a rule that accepts itself because every listed parent must pass `is_issue_authorized` (GitHub labels + immutable Hari actor events) AND either `plan_issue` itself passes `is_issue_authorized` (immutable Hari actor events) OR a parent comment passes `is_hari_author` (immutable Hari `id`/`type`) and links `plan_issue`.
- **(f) Rule text moved out of a startup-read file:**
  - `none` (`docs/agents/factory-merge-autonomy.md` is not listed under `reads` in any cell of `docs/engineering/startup-budgets.md` on `main` at `921a852bcabc43a3ccff4009a57412e11592bfa3`).

## 10. Sources

- [Issue #1145](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1145) (and comment [#8245928203](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1145#issuecomment-8245928203))
- `scripts/plan-scope-gate.py` at `921a852bcabc43a3ccff4009a57412e11592bfa3`: `RULE_POINTERS` (lines 81-134), `is_hari_author` (lines 393-395), `iter_top_level_lines` (lines 443-459), `is_issue_authorized` (lines 575-603), `verify_issue_authorization` (lines 606-633)
- `scripts/tests/test_plan_scope_gate.py` at `921a852bcabc43a3ccff4009a57412e11592bfa3`: `FakeGitHub.get` (lines 311-376), `test_issue_authorization_and_child_parents` (lines 638-700)
- `docs/agents/factory-merge-autonomy.md` at `921a852bcabc43a3ccff4009a57412e11592bfa3`: `## Merge autonomy` (`G6` row, line 22)
- `.github/workflows/dotnet-verification.yml` at `921a852bcabc43a3ccff4009a57412e11592bfa3` (lines 282-366)
- `scripts/tests/test_gate_route.py` at `921a852bcabc43a3ccff4009a57412e11592bfa3`: `RulePointerTests` (lines 360-425)
- `docs/engineering/startup-budgets.md` at `921a852bcabc43a3ccff4009a57412e11592bfa3` (lines 8-536)
- `.github/workflows/docs-advisory.yml` at `921a852bcabc43a3ccff4009a57412e11592bfa3` (lines 1-23)
- `docs/agents/factory-implementation.md` at `921a852bcabc43a3ccff4009a57412e11592bfa3`: `## Ruleset` (lines 24-45; `Required reviewers` at line 33)

## 11. Reading list

```reading-list
base 921a852bcabc43a3ccff4009a57412e11592bfa3
change scripts/plan-scope-gate.py
change scripts/tests/test_plan_scope_gate.py
change docs/agents/factory-merge-autonomy.md
section scripts/plan-scope-gate.py lines 80-135
section scripts/plan-scope-gate.py symbol is_hari_author
section scripts/plan-scope-gate.py symbol iter_top_level_lines
section scripts/plan-scope-gate.py symbol is_issue_authorized
section scripts/plan-scope-gate.py symbol verify_issue_authorization
section scripts/tests/test_plan_scope_gate.py symbol FakeGitHub
section scripts/tests/test_plan_scope_gate.py lines 638-700
section docs/agents/factory-merge-autonomy.md heading Merge autonomy
section .github/workflows/dotnet-verification.yml lines 282-366
section scripts/tests/test_gate_route.py symbol RulePointerTests
section docs/engineering/startup-budgets.md lines 1-20
section .github/workflows/docs-advisory.yml lines 1-23
section docs/agents/factory-implementation.md heading Ruleset
section scripts/decision-log.py lines 1-20
section scripts/startup-bytes.py lines 29-38
section scripts/gate-route.py lines 80-115
section docs/agents/session-rules.md heading Rules
section scripts/mac-checks.sh lines 73-87
```

## 12. Open questions for Hari

None

## 13. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" if it needs to change a contract in Section 3, a requirement in Section 4, or the allowed file scope in Section 2.
