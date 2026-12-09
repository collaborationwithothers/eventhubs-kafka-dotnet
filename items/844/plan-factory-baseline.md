# Factory baseline read-only script contract-grade plan

- Issue: #844 (Parent items: #843, #687; Related: #821, #17)
- PR short name: `factory-baseline`
- Revision: 4
- Base commit: `7dfb6fa4f5cc9006b1b8099cee7e1583300ec2c2`
- Changes since Revision 3: applied Hari's [decision 7563622493](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/844#issuecomment-7563622493) (rebased `main` citation to `7dfb6fa4f5cc9006b1b8099cee7e1583300ec2c2`, switched E4 plan-comment detection to `scripts/issue-context.py:191-195`, switched plan file path/commit extraction to `/blob/<sha>/items/...` links with unified revision parsing and `bytes = null` when absent, narrowed REST HTTP 404 tolerance strictly to E4 plan-file `contents` fetches, added `.agents/skills/` and `.claude/skills/` to E2 `touched_governance`, and applied Check 3's PyYAML acceptance-command, `test_workflow.py` trailing-period, and Question (d) citation fixes).

## Goal and authority

Add one read-only Python 3.12 standard-library script (`scripts/factory-baseline.py`), its offline `unittest` suite (`scripts/tests/test_factory_baseline.py`), and one CI step in `.github/workflows/dotnet-verification.yml` (with its two workflow-pinning test updates). The script measures pull-request and item lead times, Hari's manual touches, protected-path class breakdown, per-item plan weight, `Codex P0/P1 findings and dispositions`, and repo-wide `escape` label status across the last `N` (default 50) merged pull requests on `main`.

Authority in creation order:
1. Issue #844 body (2026-12-09).
2. Issue #843 [decision 7543374486](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/843#issuecomment-7543374486) (2026-12-09, approves 4-step direction and Step 1 baseline script).
3. Issue #687 [decision 7543379007](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7543379007) (2026-12-09, adopts #843 decision and places #844 first).
4. Issue #844 [decision 7561023979](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/844#issuecomment-7561023979) (2026-12-09, settles Revision 3 scope and metric rules).
5. Issue #844 [decision 7563622493](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/844#issuecomment-7563622493) (2026-12-09, authorizes Revision 4 and one fresh check, settling E2/E4/R2/acceptance/route fixes).

Single coherent PR under `docs/agents/factory.md` "Item lifecycle" step 3 "Split by scope". Reserved to Hari for `## Approval`, `ready-for-agent`, and PR merge because it touches `/scripts/` and `.github/workflows/` (`/.*/`) (class H2 in `docs/agents/factory-merge-autonomy.md:29`; hard safety rule 8 in `AGENTS.md:46`) and uses an Antigravity plan-check subagent (`docs/agents/antigravity.md:30`, `docs/agents/factory-control.md:17-20, 31`).

## Scope

Allowed files (5 files):
1. `scripts/factory-baseline.py` (new)
2. `scripts/tests/test_factory_baseline.py` (new)
3. `.github/workflows/dotnet-verification.yml` (insert the exact 2-line step immediately after line 319 `Test the mutation test runner` inside job `dotnet-verification`, keeping all triggers and permissions unchanged):
   ```yaml
         - name: Test the factory baseline script
           run: python3 -I -m unittest discover -s scripts/tests -p test_factory_baseline.py -v
   ```
4. `scripts/tests/test_docs_skip_gate.py` (line 290 in `test_t14_workflow_contract_wiring`: replace `self.assertEqual(self.next_step(dotnet, "Test the mutation test runner"), "Require passing scope gate")` with two consecutive `next_step` assertions: `Test the mutation test runner` -> `Test the factory baseline script`, and `Test the factory baseline script` -> `Require passing scope gate`).
5. `infra/scripts/phase/tests/test_workflow.py` (insert `, and the factory baseline script tests of issue #844` immediately before the trailing period on line 865, and update line 870 `BASE_WORKFLOWS['.github/workflows/dotnet-verification.yml']` from `'161f6763f8b727ca8c7246d4ebb91222244df56d67deabe934e3915a7f5d086c'` to `'ffac8a4d1a5b0e03509991cd95367957f5a8d2ba5d01fbcad31715011a7d3d5a'`).

Forbidden paths: `AGENTS.md`, `CLAUDE.md`, `docs/`, every other file under `.github/`, `scripts/`, and `infra/`, plus `src/`, `tests/`, `scenarios/`, `results/`, and `charts/`.

Size estimate (AGENTS.md hard safety rule 11; estimate dated 2026-12-09; basis: `scripts/decision-log.py` 238 lines and `scripts/tests/test_decision_log.py` 356 lines on `7dfb6fa4f5cc9006b1b8099cee7e1583300ec2c2`): 5 files, ~400-550 lines in `scripts/factory-baseline.py`, ~350-500 lines in `scripts/tests/test_factory_baseline.py`, +2 lines in `.github/workflows/dotnet-verification.yml`, +2/-1 lines in `scripts/tests/test_docs_skip_gate.py`, +2/-2 lines in `infra/scripts/phase/tests/test_workflow.py`. Reported only, not enforced.

## External contracts

### E1. CLI, exit codes, and transport

```text
python3 -I scripts/factory-baseline.py [--limit N] [--rev REV] [--repo OWNER/NAME] [--format {json,markdown}] [--max-pages N]
```

- `--limit`: int, default `50`, valid `1..200`. `--rev`: git rev, default `HEAD`.
- `--repo`: matches `^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$`, default `collaborationwithothers/eventhubs-kafka-dotnet`.
- `--format`: `{json,markdown}`, default `json`. `--max-pages`: int, default `20`, valid `1..100`.
- Exit codes: `0` complete report on stdout; `2` invalid CLI/repo/rev (`factory-baseline: error: ` on stderr); `3` git/REST failure (including HTTP `404` on every endpoint except `E4` plan-file `contents` fetches), malformed JSON payload, or pagination cap hit while final page returned 100 items (`incomplete_pagination`).
- Python 3.12 stdlib only (`python3 -I` safe); GitHub REST via `gh api <route>` with `per_page=100&page=P` only (never `--paginate`, never GraphQL, `AGENTS.md:113-114`); zero writes to disk, git, or GitHub.

### E2. Pull request selection, window metadata, linked issues, and lead times

- Select merged PRs from first-parent merges reachable from `--rev` via `git log --first-parent --merges -n <scan_cap> --format=%H%x00%P%x00%ct%x00%s <rev>` with `scan_cap = max(limit * 2, 200)`. Match `^Merge pull request #(\d+) from ` (first `limit`, newest first). `pull_request_selection_capped = true` iff `< limit` matched after scanning `scan_cap` merge commits.
- Changed files per PR: `git diff --name-only --no-renames -z <parent1> <merge_commit>`.
- Governance marker: `touched_governance = true` iff any changed path equals `AGENTS.md` or `CLAUDE.md`, or starts with `docs/agents/`, `.github/workflows/`, `.agents/skills/`, or `.claude/skills/` (`AGENTS.md:95, 109`). `window = {"earliest_merged_at": min_iso_or_null, "latest_merged_at": max_iso_or_null, "governance_change_prs": [pr_numbers_newest_first]}`.
- Linked issue extraction scans regex matches left-to-right per step, skipping any match equal to `pr_number` (skipped self-links fall through to later matches/steps):
  1. `head.ref` matching `^(?:claude|codex|antigravity)/(?:issue-)?(\d+)(?:[-/]|$)`.
  2. PR title: first `(?i)\b(?:issue\s*#?|closes\s+#|fixes\s+#|resolves\s+#)(\d+)\b`; if no non-self match, `(?<!\w)#(\d+)\b`.
  3. PR body matching `(?i)\b(?:issue\s*#?|closes\s+#|fixes\s+#|resolves\s+#)(\d+)\b`.
  If no candidate resolves, `linked_issue = null`. If `GET repos/{repo}/issues/{candidate}` contains `"pull_request"`, set `linked_issue = null` without falling through.
- Timing (UTC ISO-8601 to seconds, hours rounded to 2 decimals; negative duration -> `null`):
  - Per PR (`pull_requests[]`): `pr_open_to_merge_hours` only (no per-PR issue lead time).
  - Per deduplicated linked issue (`issues[]`, sorted by `number` ascending): `prs` (sorted PR numbers in window), `prs_in_window_count`, `issue_state`, `issue_closed_at`, `latest_pr_merged_at` (max `pr.merged_at` across `prs`), `item_window_lead_time_hours` (`latest_pr_merged_at - issue.created_at`), `item_closed_lead_time_hours` (`issue.closed_at - issue.created_at` when `issue_state == "closed"`, else `null`).
- Summary stats helper over non-null numbers: `{"count": n, "median": ..., "p90": ..., "mean": ..., "min": ..., "max": ...}` (`p90` index `ceil(0.9 * n) - 1`; when `n == 0`, non-count fields are `null`). Always include `count` beside every statistic (`pr_open_to_merge_hours`, `item_window_lead_time_hours`, `item_closed_lead_time_hours`, `prs_per_item`).

### E3. Protected-path and class classification

Live 15 `Required reviewers` patterns evaluated in ruleset order (`docs/agents/factory-implementation.md:33`, `.github/CODEOWNERS:5-19`):
1. `/docs/` -> 2. `!/docs/operations/` -> 3. `/.*/` (root dot-directory with `/`, not root dot-files) -> 4. `/*.md` -> 5. `/skills-lock.json` -> 6. `/infra/persistent/` -> 7. `/infra/ephemeral/identity*.tf` -> 8. `/infra/ephemeral/network*.tf` -> 9. `/scripts/` -> 10. `/results/` -> 11. `expected.yaml` -> 12. `Parchwell.Verifier*/` -> 13. `/Directory.*.props` -> 14. `*.sln*` -> 15. `*.csproj`.

A path is protected iff a positive pattern matches and is not negated by a later negation pattern. Record surviving positive patterns in `matched_ruleset_patterns`.

First-match class table per protected path (`docs/agents/factory-merge-autonomy.md:24-35`):
- `H1`: `results/...`, basename `expected.yaml`, `README.md`, `docs/traces/...`, `docs/research/...` (plus PR label `verdict` adds `H1`).
- `H2`: `AGENTS.md`, `CLAUDE.md`, `docs/agents/...`, `docs/engineering/...`, `docs/blueprint.md`, `docs/adr/...`, `/.*/` root dot-dirs, `skills-lock.json`, `scripts/...`, basename in `{"Directory.Build.props", "Directory.Build.targets", "Directory.Packages.props", "packages.lock.json"}`.
- `H3`: `infra/persistent/...`, `infra/ephemeral/identity*.tf`, `infra/ephemeral/network*.tf`.
- `H4`: `src/Parchwell.Verifier*/...`.
- `A1`: basename `*.csproj` or `*.sln*`.
- `A2`: `tests/Parchwell.Verifier.Tests/Mutation/...`.
- `A3`: `tests/Parchwell.Verifier*/...` (after `A2`).
- `A4`: `docs/networking/...`, `CONTEXT.md`.
- Fallback for other ruleset-protected paths: `unmatched_protected`.

PR `path_bucket`: `"h_reserved"` if label `verdict` or any class in `{"H1", "H2", "H3", "H4", "unmatched_protected"}`; `"a_only"` if protected and all classes in `{"A1", "A2", "A3", "A4"}`; else `"unprotected"`.

### E4. Trust filtering, Hari touches, and plan weight

- Trusted authors (`AGENTS.md:50`, `scripts/codex-review-gate.py:30-31, 40`): `author_association` in `{"OWNER", "MEMBER", "COLLABORATOR"}` or Codex bot (`user.id == 199175422` and `user.type == "Bot"`). Untrusted items ignored. Hari login: `haripraghash`; bot login: `haripraghash-bot` (`scripts/decision-log.py:14-16`).
- Per PR: `hari_pr_reviews`, `hari_pr_approvals` (`state == "APPROVED"`), `hari_pr_comments` (`issues/{pr}/comments` + `pulls/{pr}/comments`), `hari_merged` (`merged_by.login == "haripraghash"`), `hari_pr_touch_total = hari_pr_reviews + hari_pr_comments + (1 if hari_merged else 0)`.
- Per deduplicated linked issue (`issues[]`):
  - `hari_direct_comments`, `decision_or_approval_comments_by_hari`, `decision_or_approval_comments_by_bot` (first non-empty line starts with `## Decision` or `## Approval`), `decision_or_approval_comments_total`.
  - `hari_ready_for_agent_labels`: from `GET repos/{repo}/issues/{I}/events?per_page=100&page=P`, count events with `event == "labeled"`, `label.name == "ready-for-agent"`, `actor.login == "haripraghash"` (`docs/agents/factory.md:121`).
  - `hari_confirmation_thumbs_up`: for each trusted comment on `issues/{I}/comments` having a stripped line equal to `Confirmation: thumbs-up required` (`scripts/decision-log.py:19, 70-71`), fetch `GET repos/{repo}/issues/comments/{id}/reactions?per_page=100&page=P` and count comments having at least one reaction with `content == "+1"`, `user.login.lower() == "haripraghash"`, and `created_at >= comment.updated_at` (`scripts/decision-log.py:137-142`).
  - `total_hari_touches_across_issue_and_prs = hari_direct_comments + decision_or_approval_comments_by_bot + hari_ready_for_agent_labels + hari_confirmation_thumbs_up + sum(pr.hari_pr_touch_total for pr in linked_prs)` (avoids double-counting Hari's own `## Decision`/`## Approval` comments).
- Plan weight per deduplicated linked issue (from trusted `issues/{I}/comments`):
  - Define comment `heading` as the first non-empty stripped line of `body` (`scripts/issue-context.py:178-183`).
  - `plan_comments_count`: trusted comments on `issues/{I}/comments` where `heading.endswith("contract-grade plan") or "implementation-grade plan" in heading` (`scripts/issue-context.py:194-195`; includes legacy `implementation-grade plan` comments per `docs/agents/factory.md:127` and excludes `**Decision needed:**` handoffs).
  - `plan_checks_count`: trusted comments on `issues/{I}/comments` where `heading.startswith("## Plan check")` (`scripts/issue-context.py:191-193`).
  - For each matched plan comment:
    - `revision`: first match of ``(?im)^(?:[-*]\s+)?(?:\*\*)?Revision(?:\s+label)?(?:\*\*)?\s*:?(?:\*\*)?\s*`?(?:Revision\s+|R)?([1-9]\d*)`?\b`` parsed as positive `int` (default `1` if absent).
    - `commit` and `path`: first match of `https://github\.com/{re.escape(repo)}/blob/([0-9a-fA-F]{7,40})/(items/[^\s)\]>"'#?]+)` in `body`, with `path = match.group(2).rstrip(".,;:")` (scoping to `items/...` per `docs/agents/factory-planning.md:13`).
    - If no matching `/blob/<sha>/items/...` link is present, set `path = null`, `commit = null`, and `bytes = null` without calling `contents`.
    - Otherwise call `GET repos/{repo}/contents/{path}?ref={commit}`: HTTP 200 JSON dict with non-boolean `int` `size >= 0` -> `bytes = size`; HTTP 404 detected via `(?m)^gh: [^\r\n]* \(HTTP 404\)\r?$` on stderr (`scripts/issue-context.py:269`) -> `bytes = null`; any other REST failure or malformed payload exits `3`.
  - Per-item fields: `plan_comments_count`, `plan_revisions_recorded` (sum of `revision`, `0` if `plan_comments_count == 0`), `plan_checks_count`, `plan_files` (`[{comment_id, revision, path, commit, bytes}]`), `plan_file_bytes_total` (sum of `bytes` when `plan_comments_count > 0` and all entries have non-null `bytes`, else `null`), `plan_file_bytes_unavailable_count` (count of `plan_files` entries where `bytes is None`, whether from missing `/blob/<sha>/items/...` link or HTTP 404 on `contents`).
  - `summary.plan_weight`: `{items_with_plan, items_without_plan, items_with_unavailable_plan_bytes}`, plus stats `{count, median, p90, mean, min, max}` over items with `plan_comments_count > 0` for `plan_revisions_recorded`, `plan_checks_count`, and non-null `plan_file_bytes_total`.

### E5. Vendor split, Codex P0/P1 findings and dispositions, and escape label check

- Vendor split per PR from `pulls/{pr}/commits` (`docs/agents/factory-implementation.md:16`, `docs/adr/ADR-018.md:20`, `AGENTS.md:78-79`): ignore merge commits (`len(parents) > 1`) and untrailed commits with `author.login == "haripraghash"` (tool trailers on Hari's commits still count). Parse `(?im)^co-authored-by:\s*(.+)$` for values starting with `Claude`, `Codex`, or `Antigravity` (exact case). Yield `"hari_only"` (no remaining commits), `"same_vendor_or_untrailed"` (any remaining `Codex` or untrailed commit), or `"cross_vendor"`.
- Codex findings per PR (`codex_p0_p1_findings`, NOT called escapes; `scripts/codex-review-gate.py:30-43, 259-261, 293-295, 353-361`):
  - From `pulls/{pr}/comments` authored by Codex (`user.id == 199175422` and `user.type == "Bot"`): `codex_security_findings_count` (contains `<!-- codex-security-review-finding:v1 -->`), and top-level (`in_reply_to_id is None`) P0/P1 findings matching `![P0 Badge]` or `![P1 Badge]`.
  - Disposition from trusted non-Codex replies (`in_reply_to_id == root.id`, sorted by `created_at` asc): `"fixed"` if any reply's first line matches `` ^Fixed in `([0-9a-f]{7,40})` `` (`scripts/codex-review-gate.py:38`); else if any starts with `Not valid:`, `"disputed_hari_replied"` if any reply after the first `Not valid:` has `user.login == "haripraghash"`, else `"disputed_unconfirmed"`; else `"other_or_no_reply"`. Aggregated by `vendor_split`.
- Repo-wide post-merge escape label check (NEVER split by vendor): fetch `GET repos/{repo}/labels?per_page=100&page=P`. If no label has `name == "escape"`, set `post_merge_escape_status = "label_missing"` and `post_merge_escape_issues = null`. If present, fetch `GET repos/{repo}/issues?labels=escape&state=all&per_page=100&page=P`, count items without `"pull_request"`, and set `post_merge_escape_status = "measured"` and `post_merge_escape_issues = count` (`docs/agents/history.md:87`).

### E6. JSON and Markdown outputs

- `json`: strict JSON (`allow_nan=False`, `indent=2`), keys: `schema` (`"factory-baseline-v1"`), `repository`, `revision`, `requested_limit`, `measured_pull_requests`, `pull_request_selection_capped`, `window`, `summary` (`timing`, `hari_touches`, `path_classes`, `plan_weight`, `codex_p0_p1_findings`, `post_merge_escapes`), `pull_requests`, `issues`.
- `markdown`: deterministic ASCII-only Markdown tables showing `window`, timing with `count` beside every stat, Hari touches (`ready-for-agent` and thumbs-up included), protected-path classes/patterns, plan weight, `Codex P0/P1 findings and dispositions` by vendor split, and repo-wide `post_merge_escapes`.

## Requirements

- **R1 (CLI bounds):** WHEN `--limit` is outside `1..200`, `--max-pages` is outside `1..100`, `--repo` is invalid, or `--rev` fails to resolve, THEN exit `2` with `factory-baseline: error: ` on stderr.
- **R2 (Read-only transport and pagination):** WHEN querying GitHub, THEN invoke only `gh api <rest>` with `per_page=100&page=P`, never `--paginate` or GraphQL, write nothing, and exit `3` (`incomplete_pagination`) if page `--max-pages` returns 100 items or any non-200 or malformed REST response occurs (including HTTP `404` on `pulls/{pr}`, `labels`, `issues/{candidate}`, `issues/{I}/comments`, `issues/{I}/events`, and `reactions`), with the sole exception that HTTP `404` (`(?m)^gh: [^\r\n]* \(HTTP 404\)\r?$`) on `E4`'s plan-file `GET repos/{repo}/contents/{path}?ref={commit}` call yields `bytes = null`.
- **R3 (Selection, window, linked issues, and item lead time):** WHEN `--rev` resolves, THEN select up to `--limit` PR merges (`scan_cap = max(limit * 2, 200)`), populate `window` (`earliest_merged_at`, `latest_merged_at`, `governance_change_prs` matching E2's `AGENTS.md`, `CLAUDE.md`, `docs/agents/`, `.github/workflows/`, `.agents/skills/`, and `.claude/skills/` rules), resolve `linked_issue` per E2 with self-link fallthrough and PR-as-issue rejection without fallthrough, and compute PR `pr_open_to_merge_hours` plus deduplicated item `prs_in_window_count`, `item_window_lead_time_hours`, `item_closed_lead_time_hours`, and `{count, ...}` summaries (`null` when negative/absent).
- **R4 (Ruleset and path classes):** WHEN classifying `git diff --name-only --no-renames -z`, THEN evaluate E3's 15 live patterns and first-match classes (`H1..H4`, `A1..A4`, `unmatched_protected`, plus `verdict` -> `H1`) into `h_reserved`, `a_only`, or `unprotected`.
- **R5 (Trust filter, Hari touches, and plan weight):** WHEN aggregating PR and deduplicated issue touches, THEN ignore untrusted authors, avoid double-counting Hari's own `## Decision`/`## Approval` comments, count `haripraghash-bot` decisions, count `ready-for-agent` label events and valid `haripraghash` `+1` confirmation reactions (`created_at >= updated_at`), and compute plan weight via `scripts/issue-context.py:191-195` heading rules and E4's revision and `/blob/<sha>/items/...` parsers (`bytes = null` when link absent or `contents` returns HTTP 404; `plan_file_bytes_total = null` if any entry has `bytes = null`).
- **R6 (Vendor split):** WHEN classifying PR commits, THEN ignore merge commits and untrailed `haripraghash` commits (keeping trailers on Hari commits), yielding `hari_only`, `cross_vendor`, or `same_vendor_or_untrailed`.
- **R7 (Codex P0/P1 findings and repo-wide escape check):** WHEN counting Codex findings (`id == 199175422`), THEN classify P0/P1 dispositions and security findings by `vendor_split`, and set `post_merge_escapes` to `label_missing`/`null` when the `escape` label is absent or `measured`/non-PR issue count when present.
- **R8 (Formats):** WHEN formatting `json` or `markdown`, THEN emit `allow_nan=False` JSON matching E6 or ASCII-only Markdown tables with `count` beside every stat.
- **R9 (CI workflow wiring and pinned workflow tests):** WHEN `.github/workflows/dotnet-verification.yml` adds the 2-line `Test the factory baseline script` step after line 319, THEN update `scripts/tests/test_docs_skip_gate.py:290` adjacency assertions and `infra/scripts/phase/tests/test_workflow.py:865, 870` SHA-256 pin to `'ffac8a4d1a5b0e03509991cd95367957f5a8d2ba5d01fbcad31715011a7d3d5a'` without changing triggers, permissions, or loosening any test assertion.

## Invariants and safety rules

- Strictly read-only (zero disk, git, or GitHub writes); no secrets or credentials; no `--paginate` or GraphQL (`AGENTS.md:45, 113-114`).
- Untrusted GitHub authors ignored (`AGENTS.md:50`). Missing/unverified metrics report `null`, never `0` (`AGENTS.md:49`).
- Workflow triggers, permissions, and Azure rules stay untouched (`AGENTS.md:46-47`). Output JSON uses `allow_nan=False`; Markdown satisfies `.isascii()`.

## Test map

Unit tests in `scripts/tests/test_factory_baseline.py` (`unittest.TestCase`) use temporary git repos and a fake `gh` on `PATH` (`scripts/tests/test_decision_log.py:18-55`) with zero network calls:

| Req | Test method(s) | Exact inputs and boundaries | Literal expected result |
|---|---|---|---|
| R1 | `test_cli_bounds` | `--limit 0,1,200,201`; `--max-pages 0,1,100,101`; `--repo bad`; `--rev missing` | `0`, `201`, `101`, `bad`, `missing` exit `2`; `1`, `200`, `100` exit `0` |
| R2 | `test_pagination_cap_and_rest_only` | 100 items on page 1 (`--max-pages 1`); 2-page run checking recorded fake `gh` argv; `GET repos/{repo}/labels` returning `gh: Not Found (HTTP 404)` | Cap hit exits `3` (`incomplete_pagination`); never calls `--paginate` or `graphql`; labels 404 exits `3` (not `label_missing`) |
| R3 | `test_pr_selection_window_and_linked_issues` | (a) `--limit 3` w/ 2 PRs + 1 non-PR merge; (b) `--limit 2` w/ 199 non-PRs + 1 PR; (c) PRs `#101..#107` (`claude/810-x`, `Fix (#17)`, `Fixes #687`, self-link `#104`+`Fixes #500`, `Only #105`, PR-as-issue `#200`, unlinked); (d) PRs touching `AGENTS.md`, `.agents/skills/repo-review/SKILL.md`, `.claude/skills/plan-pr`, `.claude/hooks/factory-telemetry.py`, and `src/a.cs` | (a) `measured=2, capped=False`; (b) `measured=1, capped=True`; (c) linked `[810, 17, 687, 500, None, None, None]`; (d) `window.governance_change_prs == [pr_agents, pr_agent_skill, pr_claude_skill]` (excludes `.claude/hooks/...` and `src/a.cs`), exact `earliest_merged_at`/`latest_merged_at` |
| R3 | `test_item_lead_time_dedup_and_stats` | Issue 810 open w/ 2 PRs (`merged_at` t+10h, t+25h); Issue 10 closed w/ 1 PR (t+5h, closed t+6h); negative `issue_to_merge` PR (`issue.created_at > merged_at`) | `issues` deduplicated; Issue 810 `prs_in_window_count=2`, `item_window_lead_time_hours=25.0`, `item_closed_lead_time_hours=None`; Issue 10 `item_closed_lead_time_hours=6.0`; negative -> `None`; `summary.timing` includes `count` |
| R4 | `test_ruleset_and_class_boundaries` | `docs/x.md`, `docs/operations/a.md`, `.github/x.yml`, `.tflint.hcl`, `README.md`, `Directory.Build.props`, `src/a/Directory.Build.props`, `src/Parchwell.Verifier/A.cs`, `tests/Parchwell.Verifier.Tests/Mutation/m.py`, `tests/Parchwell.Verifier.Tests/T.cs`, `docs/networking/n.md`, `CONTEXT.md`, plus `verdict` label | `docs/operations/a.md`, `.tflint.hcl`, `src/a/Directory.Build.props` unprotected; `docs/x.md`->`unmatched_protected`; `.github/x.yml`->`H2`; `src/Parchwell.Verifier/A.cs`->`H4`; `Mutation/m.py`->`A2`; `T.cs`->`A3`; `n.md`->`A4`; buckets `h_reserved`/`a_only`/`unprotected` |
| R5 | `test_hari_touches_labels_reactions_and_plan_weight` | PR1 (`haripraghash` `APPROVED`+comment+`merged_by`) + PR2 (0 touches) on Issue 10 (`haripraghash` `## Decision` + `haripraghash-bot` `## Decision` w/ `Confirmation: thumbs-up required` + stale `+1` + valid `+1` + `ready-for-agent` by `haripraghash` + untrusted `NONE` + `**Decision needed:** ... [factory-baseline contract-grade plan, Revision 2]...` handoff + `## ci-parallelization contract-grade plan` w/ `- **Revision:** \`Revision 2\`` & `[plan](https://github.com/<repo>/blob/<sha1>/items/10/plan-a.md)` 200 `size=1200` + `## foo contract-grade plan` w/ `Revision R3.` & bare `https://github.com/<repo>/blob/<sha2>/items/10/plan-b.md.` 404 + legacy `## implementation-grade plan` w/ only `/blob/<sha3>/src/A.cs` link + `## Plan check`); plus Issue 11 w/ single `Revision: 2` plan pointer returning 200 `size=2500` | Untrusted, stale `+1`, and handoff ignored; zero `contents` fetch for `src/A.cs`; PR1 `hari_pr_touch_total=3`, PR2 `0`; Issue 10 `hari_ready_for_agent_labels=1`, `hari_confirmation_thumbs_up=1`, `total_hari_touches_across_issue_and_prs=7`, `plan_comments_count=3`, `plan_revisions_recorded=6`, `plan_checks_count=1`, `plan_file_bytes_total=None`, `plan_file_bytes_unavailable_count=2`; Issue 11 `plan_comments_count=1`, `plan_revisions_recorded=2`, `plan_file_bytes_total=2500`, `plan_file_bytes_unavailable_count=0`; `summary.plan_weight.items_with_plan=2, items_with_unavailable_plan_bytes=1` |
| R6 | `test_vendor_split` | Commits: (a) merge+Hari untrailed; (b) Claude+Antigravity trailers; (c) Hari w/ Codex trailer; (d) untrailed non-Hari | `["hari_only", "cross_vendor", "same_vendor_or_untrailed", "same_vendor_or_untrailed"]` |
| R7 | `test_codex_dispositions_and_escape_label` | 4 Codex P0/P1 (`Fixed in \`abcdef1\``, `Not valid:` no Hari, `Not valid:` + Hari, `Fixed in abcdef1` no backticks) + P2 + security + bot `999`; Run A without `escape` label; Run B with `escape` label + 1 issue + 1 PR | `p0_p1_total=4`, `{"fixed":1, "disputed_unconfirmed":1, "disputed_hari_replied":1, "other_or_no_reply":1}`, `security=1`; Run A `label_missing`/`None`; Run B `measured`/`1` |
| R8 | `test_markdown_output` | `--format markdown` | Exit `0`, `isascii()` true, shows window range, `count`, `Codex P0/P1 findings and dispositions`, and `label_missing` |
| R9 | Existing tests in `test_docs_skip_gate.py` & `test_workflow.py` | Updated workflow `.github/workflows/dotnet-verification.yml` + lines 290 / 865, 870 | Both suites exit `0` with updated workflow SHA-256 `ffac8a4d1a5b0e03509991cd95367957f5a8d2ba5d01fbcad31715011a7d3d5a` |

Standing fixture rule (`plan-pr` Rule 2): the two existing-test updates in `scripts/tests/test_docs_skip_gate.py:290` and `infra/scripts/phase/tests/test_workflow.py:865, 870` are forced by adding the new step to `.github/workflows/dotnet-verification.yml` under R9; they preserve every step-adjacency and workflow-integrity assertion with no loosened or deleted check.

## Deployment assumptions

None. Runs locally and in CI with Python 3.12 stdlib, local `git`, and existing GitHub REST endpoints verified on PR #842, issues #806 and #810, repo labels, and read-only across all 42 plan comments on the 24 linked issues of the last 50 merges plus #844 (42/42 matched, 42/42 HTTP 200, 0 false positives on handoffs) at `7dfb6fa4f5cc9006b1b8099cee7e1583300ec2c2`.

## Acceptance commands and evidence

1. `python3 -I -m unittest discover -s scripts/tests -p test_factory_baseline.py -v` -> exit 0.
2. `python3 -I -m unittest discover -s scripts/tests -p test_docs_skip_gate.py -v`, `test_gate_route.py`, and `test_run_mutation_tests.py` -> exit 0; `test_azure_trigger_gate.py` under a PyYAML 6.0.3 env (matching `.github/workflows/dotnet-verification.yml:291-297`) -> exit 0.
3. `python3 -m unittest discover -s infra/scripts/tests -p test_phase_bridge.py -v` (under PyYAML 6.0.3 env or in hosted `Lifecycle verification`) -> exit 0.
4. `python3 -I scripts/factory-baseline.py --limit 50 --format markdown` -> exit 0, ASCII-only baseline table recorded in PR implementation notes without committing generated output.
5. `npm run check:docs` and `npm run test:docs` -> exit 0.
6. Hosted required checks `.NET verification` (including `Test the factory baseline script`), `Lifecycle verification` (`test_phase_bridge.py` and `check-offline.sh`), and `Codex review gate` pass on PR head.

## Bounds and plan-check questions

- **(a) Effort scaling with runtime-unknown counts:** Merge scan bounded by `--limit` (`<= 200`) and `scan_cap = max(limit * 2, 200)`; REST pagination bounded by `per_page=100` and `--max-pages` (`<= 100`, fail closed exit `3` on truncated page); linked-issue fetches deduplicated (`<= limit`); reaction fetches run only on trusted issue comments carrying `Confirmation: thumbs-up required`; `contents` fetches run only on trusted plan comments carrying a `/blob/<sha>/items/...` link on linked issues.
- **(b) Stricter than parent authorities:** Adds explicit input bounds (`--limit <= 200`, `--max-pages <= 100`), fail-closed pagination and non-`contents` HTTP 404 (`exit 3`), `label_missing`/`null` guard for absent `escape` label, stale-reaction timestamp check matching `scripts/decision-log.py:137-142`, and exact workflow-pin preservation in R9.
- **(c) Uncommitted/external dependencies:** None. Unit tests are 100% offline with temp git repos and fake `gh`; live REST fields verified on `7dfb6fa4f5cc9006b1b8099cee7e1583300ec2c2`, PR #842, issues #806/#810, repo labels, and the 42 real plan comments across recent merges.
- **(d) Routes depended on (`7dfb6fa4f5cc9006b1b8099cee7e1583300ec2c2`):**
  1. `Docs skip gate` (`.github/workflows/dotnet-verification.yml:15-34`, `scripts/docs-skip-gate.py:136-138, 164-165, 190-197`): non-doc files set `docs_only=false` so full verification runs; `scripts/tests/test_docs_skip_gate.py:290` updated by R9 to accept the inserted step.
  2. `.NET verification` (`.github/workflows/dotnet-verification.yml:35-331, 426-494`; `scripts/build-file-gate.py:108-135`; `scripts/mutation-gate-inputs.py:76-80`; `scripts/check-verifier-tests.py:114-116`; `scripts/tests/test_check_verifier_tests.py:625-640`; `scripts/azure-trigger-gate.py:17-59, 202-250`; `scripts/tests/test_azure_trigger_gate.py:445-457`; `scripts/tests/test_gate_route.py:269, 314-356`; `scripts/tests/test_run_mutation_tests.py:232-242`; `scripts/tests/test_mutation_gate_inputs.py:562-592`; `scripts/tests/test_codex_review_gate.py:1210-1235`; `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py:77-88`): no `.csproj`/`.sln*`/lockfile, mutation input, or Verifier test change; workflow triggers, `needs`, and `Test the Codex review gate` -> `Test the mutation test runner` adjacency preserved; `Test the Azure trigger gate` passes because triggers and `azure-trigger` markers are unchanged.
  3. `Lifecycle verification` (`.github/workflows/dotnet-verification.yml:332-406`, `infra/scripts/tests/test_phase_bridge.py:1-10`, `infra/scripts/phase/tests/test_workflow.py:865, 870, 1001-1003`, `infra/scripts/tests/test_tools_offline.py:70-74, 138`, `infra/scripts/lifecycle/check-offline.sh:89, 95-120, 156-171`): `test_workflow.py` updated by R9 with SHA-256 `ffac8a4d1a5b0e03509991cd95367957f5a8d2ba5d01fbcad31715011a7d3d5a`; `check-offline.sh` accepts unchanged triggers and valid YAML via `actionlint`.
  4. `Codex review gate` (`.github/workflows/dotnet-verification.yml:407-425`, `scripts/codex-review-gate.py:1-21`).
  5. `docs-advisory` (`.github/workflows/docs-advisory.yml:1-24`, `scripts/check-docs.mjs:14-30`, `scripts/docs-rules.mjs:59-98`).
  6. Python 3.12 runtime (`.github/workflows/dotnet-verification.yml:367`).

## Sources

- `AGENTS.md:45-51, 78-79, 95, 109, 113-114`; `docs/agents/antigravity.md:1-35`; `docs/agents/factory.md:115-134`; `docs/agents/factory-planning.md:1-34`; `docs/agents/factory-implementation.md:15-35`; `docs/agents/factory-merge-autonomy.md:24-35`; `docs/agents/factory-control.md:13-39`; `docs/agents/history.md:80-91`.
- `.github/CODEOWNERS:1-20`; `.github/workflows/dotnet-verification.yml:15-494`; `.github/workflows/docs-advisory.yml:1-24`.
- `scripts/decision-log.py:13-71, 109-148`; `scripts/issue-context.py:178-195, 266-271`; `scripts/tests/test_decision_log.py:18-55`; `scripts/codex-review-gate.py:29-46, 259-295, 353-361`; `scripts/tests/test_codex_review_gate.py:1210-1235`; `scripts/tests/test_check_verifier_tests.py:625-640`; `scripts/tests/test_docs_skip_gate.py:251-308`; `scripts/tests/test_gate_route.py:255-356`; `scripts/tests/test_run_mutation_tests.py:232-242`; `scripts/tests/test_azure_trigger_gate.py:443-458`; `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py:77-88`; `infra/scripts/tests/test_phase_bridge.py:1-10`; `infra/scripts/phase/tests/test_workflow.py:862-875, 1001-1004`; `infra/scripts/lifecycle/check-offline.sh:89-171`.
- Issues and decisions: `#844` (`issuecomment-7563622493`, `issuecomment-7561464039`, `issuecomment-7561402690`, `issuecomment-7561023979`), `#843` (`issuecomment-7543374486`), `#687` (`issuecomment-7543379007`).

## Open questions for Hari

None.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" whenever fulfilling the task requires changing a contract, requirement, scope path, or external boundary in this plan.
