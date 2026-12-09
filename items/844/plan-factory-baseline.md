# Factory baseline read-only script contract-grade plan

- Issue: #844 (Parent items: #843, #687; Related: #821, #17, #682)
- PR short name: `factory-baseline`
- Revision: 2
- Base commit: `b1ea1a7705071383d36b9b1710e7266e801594da`
- Changes since Revision 1: fixed E2 PR-title issue regex and self-link fallthrough semantics, aligned R3 test-map cases and scan-cap boundary, fixed E4/R7 backtick SHA matching and fixture, and tightened R4/R5 literal test expectations (addressing Check 1 comment 7543735759).

## Goal and authority

Add one read-only Python 3.12 standard-library script (`scripts/factory-baseline.py`) and its offline `unittest` suite (`scripts/tests/test_factory_baseline.py`). The script measures factory throughput, Hari's manual touches and protected-path class breakdown, per-role startup read sizes, Codex P0/P1 findings and escapes, and optional Braintrust Claude Cloud totals across the last `N` (default 50) merged pull requests on `main`.

Authority in creation order:
1. Issue #844 body (opened 2026-12-09).
2. Issue #843 [decision 7543374486](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/843#issuecomment-7543374486) (2026-12-09, approves the 4-step factory direction sequence and opens #844 as Step 1).
3. Issue #687 [decision 7543379007](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7543379007) (2026-12-09, adopts #843 decision 7543374486 and aligns #687 landing order with #844 first).

This plan defines one standalone script and its unit tests as a single coherent pull request under `docs/agents/factory.md` "Item lifecycle" step 3 "Split by scope". Because it adds files under `/scripts/` (Hari-only class H2 in `docs/agents/factory-merge-autonomy.md:29`) and is checked by an Antigravity plan-check subagent (`docs/agents/antigravity.md:30`), it is reserved to Hari for plan `## Approval`, `ready-for-agent`, and pull request merge (`docs/agents/factory-control.md:17-20, 31`).

## Scope

Files allowed to change (new files only):
- `scripts/factory-baseline.py`
- `scripts/tests/test_factory_baseline.py`

Paths that must not change:
- `AGENTS.md`, `CLAUDE.md`, `docs/`, `.github/`, `scripts/build-file-allowlist.txt`, every existing file under `scripts/`, `src/`, `tests/`, `scenarios/`, `results/`, `infra/`, and `charts/`.

Size estimate (AGENTS.md hard safety rule 11; estimate dated 2026-12-09; basis: comparison with `scripts/decision-log.py` at 238 lines, `scripts/issue-context.py` at 877 lines, and `scripts/tests/test_decision_log.py` at 356 lines on `b1ea1a7705071383d36b9b1710e7266e801594da`): 2 new files, approximately 450 to 650 lines in `scripts/factory-baseline.py` and 350 to 550 lines in `scripts/tests/test_factory_baseline.py` (roughly 800 to 1,200 lines total). Reported only, not enforced.

## External contracts

### E1. CLI interface and exit codes

Invocation:
```text
python3 -I scripts/factory-baseline.py [--limit N] [--rev REV] [--repo OWNER/NAME] [--braintrust-totals PATH] [--format {json,markdown}] [--max-pages N]
```

Options, defaults, and bounds:
- `--limit`: integer, default `50`, valid `1 <= N <= 200`.
- `--rev`: git revision string, default `HEAD`.
- `--repo`: repository `OWNER/NAME` matching `^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$`, default `collaborationwithothers/eventhubs-kafka-dotnet`.
- `--braintrust-totals`: optional path to a JSON file matching E6 (default omitted). Read-only; never writes files and never requires Braintrust credentials.
- `--format`: `{json,markdown}`, default `json`.
- `--max-pages`: integer, default `20`, valid `1 <= N <= 100`.

Exit codes:
- `0`: complete read-only report printed to stdout.
- `2`: invalid CLI arguments, out-of-range `--limit` or `--max-pages`, invalid `--repo`, unresolvable `--rev`, or missing, unreadable, or invalid `--braintrust-totals` file (error line on stderr prefixed `factory-baseline: error: `).
- `3`: git command failure, missing startup read-set file at `--rev`, GitHub REST `gh api` failure, malformed GitHub payload, or pagination cap exhausted while the last fetched page returned 100 items (`incomplete_pagination`; error line on stderr prefixed `factory-baseline: error: `).

Transport:
- Python 3.12 standard library only (`python3 -I` safe).
- GitHub reads invoke `gh api <route>` using REST routes with `per_page=100&page=P` only; never passes `--paginate` and never calls GraphQL (`AGENTS.md:113-114`).
- Writes nothing to disk, git, or GitHub.

### E2. Pull request selection, linked-issue resolution, and timing

- Select merged pull requests from first-parent merge commits reachable from `--rev` via:
  `git log --first-parent --merges -n <scan_cap> --format=%H%x00%P%x00%ct%x00%s <rev>`
  where `scan_cap = max(limit * 2, 200)`.
- Match commit subjects against `^Merge pull request #(\d+) from `, taking the first `limit` matches (newest first). Set `pull_request_selection_capped = true` iff fewer than `limit` pull request merges were found after scanning `scan_cap` merge commits.
- Changed files per pull request come from local git:
  `git diff --name-only --no-renames -z <parent1> <merge_commit>`.
- Linked issue extraction evaluates sources in order, scanning all regex matches left-to-right within each step and skipping any candidate equal to `pr_number` (a skipped self-link falls through to later matches in the same step and then to later steps):
  1. `head.ref` matching `^(?:claude|codex|antigravity)/(?:issue-)?(\d+)(?:[-/]|$)`.
  2. PR title: first try `(?i)\b(?:issue\s*#?|closes\s+#|fixes\s+#|resolves\s+#)(\d+)\b`; if no non-self match is found, try `(?<!\w)#(\d+)\b`.
  3. PR body matching `(?i)\b(?:issue\s*#?|closes\s+#|fixes\s+#|resolves\s+#)(\d+)\b`.
  If no step yields a non-self candidate, `linked_issue = null`. If the resolved candidate's `GET repos/{repo}/issues/{candidate}` payload contains `"pull_request"` (meaning it is a pull request rather than an issue), set `linked_issue = null` and do not fall through to later steps.
- Timing (UTC ISO-8601 timestamps parsed to seconds, rounded to 2 decimal places):
  - `pr_open_to_merge_hours = round((pr.merged_at - pr.created_at) / 3600, 2)` when both timestamps are valid and `pr.merged_at >= pr.created_at`, else `null`.
  - `issue_to_merge_hours = round((pr.merged_at - issue.created_at) / 3600, 2)` when `linked_issue` is a non-PR issue with valid `created_at` and `pr.merged_at >= issue.created_at`, else `null`.
- Summary stats helper over non-null values in a sequence: `count`, `median` (average of two middle elements when even), `p90` (nearest-rank index `ceil(0.9 * n) - 1` on sorted list), `mean`, `min`, `max` (each rounded to 2 decimal places). When `count == 0`, `median`, `p90`, `mean`, `min`, `max` are all `null`.

### E3. Protected-path and class classification

Live 15 `Required reviewers` patterns evaluated in ruleset order (`docs/agents/factory-implementation.md:33`, mirrored in `.github/CODEOWNERS:5-19`):
1. `/docs/` (matches `docs/...`)
2. `!/docs/operations/` (negation: removes match for `docs/operations/...`)
3. `/.*/` (matches `<dot-dir>/...` where top-level segment starts with `.` and contains `/`; does not match root dot-files without `/`)
4. `/*.md` (matches root-level `*.md` with no `/`)
5. `/skills-lock.json` (exact root path)
6. `/infra/persistent/` (prefix `infra/persistent/`)
7. `/infra/ephemeral/identity*.tf` (files directly in `infra/ephemeral/` matching `identity*.tf`)
8. `/infra/ephemeral/network*.tf` (files directly in `infra/ephemeral/` matching `network*.tf`)
9. `/scripts/` (prefix `scripts/`)
10. `/results/` (prefix `results/`)
11. `expected.yaml` (basename `expected.yaml` at any depth)
12. `Parchwell.Verifier*/` (any directory segment matching `Parchwell.Verifier*` with at least one path segment beneath it)
13. `/Directory.*.props` (root-level `Directory.*.props` with no `/`)
14. `*.sln*` (basename matching `*.sln*` at any depth)
15. `*.csproj` (basename matching `*.csproj` at any depth)

A path is protected under the live ruleset iff at least one positive pattern matches and is not negated by a later negation pattern. Record each positive pattern whose match stands after negation in `matched_ruleset_patterns`.

First-match class table per protected path (`docs/agents/factory-merge-autonomy.md:24-35`):
- `H1`: `results/...`, basename `expected.yaml`, `README.md`, `docs/traces/...`, `docs/research/...` (and any PR with label `verdict` adds `H1` to the PR's `path_classes`).
- `H2`: `AGENTS.md`, `CLAUDE.md`, `docs/agents/...`, `docs/engineering/...`, `docs/blueprint.md`, `docs/adr/...`, `/.*/` root dot-directories, `skills-lock.json`, `scripts/...`, basename in `{"Directory.Build.props", "Directory.Build.targets", "Directory.Packages.props", "packages.lock.json"}`.
- `H3`: `infra/persistent/...`, `infra/ephemeral/identity*.tf`, `infra/ephemeral/network*.tf`.
- `H4`: `src/Parchwell.Verifier*/...`.
- `A1`: basename `*.csproj` or `*.sln*`.
- `A2`: `tests/Parchwell.Verifier.Tests/Mutation/...`.
- `A3`: `tests/Parchwell.Verifier*/...` (evaluated after `A2`).
- `A4`: `docs/networking/...`, `CONTEXT.md`.
- Fallback for any other ruleset-protected path: `unmatched_protected`.

PR `path_bucket`:
- `"h_reserved"` if PR has label `verdict` or any matched class in `{"H1", "H2", "H3", "H4", "unmatched_protected"}`.
- `"a_only"` if not `"h_reserved"` and at least one protected path matched (all in `A1` to `A4`).
- `"unprotected"` if no protected path matched and no `verdict` label.

### E4. Hari touches, trust filtering, vendor split, and Codex findings

- Trusted accounts (`AGENTS.md:50`, `scripts/codex-review-gate.py:30-31, 40`): `author_association` in `{"OWNER", "MEMBER", "COLLABORATOR"}`, plus Codex bot (`user.id == 199175422` and `user.type == "Bot"`). Items outside the trusted set are ignored.
- Hari login: `haripraghash`; bot login: `haripraghash-bot` (`scripts/decision-log.py:14-16`).
- Per-PR Hari touches (from `GET repos/{repo}/pulls/{pr}`, `pulls/{pr}/reviews`, `issues/{pr}/comments`, `pulls/{pr}/comments`):
  - `hari_pr_reviews`: count of trusted PR reviews with `user.login == "haripraghash"`.
  - `hari_pr_approvals`: subset of `hari_pr_reviews` with `state == "APPROVED"`.
  - `hari_pr_comments`: count of trusted `issues/{pr}/comments` plus trusted `pulls/{pr}/comments` with `user.login == "haripraghash"`.
  - `hari_merged`: boolean `merged_by.login == "haripraghash"` (false if `merged_by` is null).
  - `hari_pr_touch_total = hari_pr_reviews + hari_pr_comments + (1 if hari_merged else 0)`.
- Per-linked-issue touches (deduplicated per issue across the selected pull requests, from `GET repos/{repo}/issues/{I}` and `issues/{I}/comments`):
  - `hari_direct_comments`: count of trusted comments on `issues/{I}/comments` authored by `haripraghash`.
  - `decision_or_approval_comments_by_hari`: count of trusted comments on `issues/{I}/comments` authored by `haripraghash` whose first non-empty line starts with `## Decision` or `## Approval` (`scripts/decision-log.py:61-64`).
  - `decision_or_approval_comments_by_bot`: same heading rule for `haripraghash-bot`.
  - `decision_or_approval_comments_total = decision_or_approval_comments_by_hari + decision_or_approval_comments_by_bot`.
  - `total_hari_touches_across_issue_and_prs = hari_direct_comments + decision_or_approval_comments_by_bot + sum(pr.hari_pr_touch_total for pr in linked_prs)` (avoids double-counting Hari's own `## Decision` or `## Approval` comments).
- Vendor split per PR from `GET repos/{repo}/pulls/{pr}/commits?per_page=100&page=P` (`docs/agents/factory-implementation.md:16`, `docs/adr/ADR-018.md:20`, `AGENTS.md:78-79`):
  - Ignore merge commits (`len(parents) > 1`).
  - Parse `(?im)^co-authored-by:\s*(.+)$` trailers; recognize trailer values starting with `Claude`, `Codex`, or `Antigravity` (exact case on tool prefix).
  - Ignore untrailed commits whose `author.login == "haripraghash"` (a tool trailer on Hari's commit still counts).
  - If no remaining commits: `"hari_only"`.
  - Else if any remaining commit has a `Codex` trailer or no recognized tool trailer: `"same_vendor_or_untrailed"`.
  - Else: `"cross_vendor"`.
- Codex findings per PR (`scripts/codex-review-gate.py:30-43, 259-261, 293-295, 353-361`, `docs/agents/history.md:80-91`):
  - Inspect `pulls/{pr}/comments` authored by Codex (`user.id == 199175422` and `user.type == "Bot"`).
  - Security finding: body contains `<!-- codex-security-review-finding:v1 -->` (`codex_security_findings_count`).
  - Pre-merge P0/P1 finding: top-level review comment (`in_reply_to_id` is None) matching `![P0 Badge]` or `![P1 Badge]`.
  - Thread disposition from trusted non-Codex replies where `in_reply_to_id == root.id`, sorted by `created_at` ascending:
    - `"fixed"` if any reply's first line matches `` ^Fixed in `([0-9a-f]{7,40})` `` (with literal backticks around the 7-to-40-hex SHA, matching `scripts/codex-review-gate.py:38`).
    - Else if any reply starts with `Not valid:`: `"disputed_hari_replied"` if any reply after the first `Not valid:` in that thread has `user.login == "haripraghash"`, else `"disputed_unconfirmed"`.
    - Else: `"other_or_no_reply"`.
  - Post-merge escapes: count of issues from `GET repos/{repo}/issues?labels=escape&state=all&per_page=100&page=P` excluding pull requests (`"pull_request" not in item`, `docs/agents/history.md:87`).

### E5. Per-role startup read sets at `--rev`

Read UTF-8 byte lengths via `git cat-file -s <resolved_sha>:<path>` (`AGENTS.md:9-23`, `CLAUDE.md:1-59`, `docs/agents/antigravity.md:1-35`, `docs/agents/factory.md:79-85`, `.agents/skills/*/SKILL.md` on `b1ea1a7705071383d36b9b1710e7266e801594da`). Whole files are measured because agent sessions load full files and section citations in `docs/agents/pull-requests.md` span most of the file.

Tool base files:
- `claude`: `["AGENTS.md", "CLAUDE.md"]`
- `codex`: `["AGENTS.md"]`
- `antigravity`: `["AGENTS.md", "docs/agents/antigravity.md"]`

Role files appended to tool base files:
- `planning`: `["docs/agents/factory.md", "docs/agents/factory-planning.md", "docs/agents/pull-requests.md", ".agents/skills/plan-pr/SKILL.md"]`
- `plan-check`: `["docs/agents/factory.md", "docs/agents/factory-planning.md", "docs/agents/pull-requests.md", ".agents/skills/plan-check/SKILL.md"]`
- `implementation`: `["docs/agents/factory.md", "docs/agents/factory-implementation.md", "docs/agents/pull-requests.md", ".agents/skills/implement-plan/SKILL.md"]`
- `cold-review`: `["docs/agents/pull-requests.md", ".agents/skills/repo-review/SKILL.md"]`
- `control-session`: `["docs/agents/factory.md", "docs/agents/factory-control.md", "docs/agents/pull-requests.md", ".agents/skills/control-session/SKILL.md"]`

### E6. Optional `--braintrust-totals` JSON schema

Input JSON object: `{"schema": "factory-braintrust-totals-v1", "entries": [...]}`.
- Each entry must be a dict with:
  - `status` in `{"verified", "incomplete", "unavailable"}`
  - `coverage` in `{"whole_session", "observed_window", None}`
  - at least one integer key `pr` (`>= 1`) or `issue` (`>= 1`) (booleans rejected)
  - optional integer (`>= 0`, booleans rejected) or `null` keys: `model_steps`, `input_tokens`, `output_tokens`, `cached_input_tokens`, `cache_write_input_tokens`.
- Any key containing `cost` (case-insensitive) or any schema other than `factory-braintrust-totals-v1` is rejected with exit 2 (`docs/agents/factory.md:134`).
- Matching per PR: match by `pr` first, else by `linked_issue`. Only entries with `status == "verified"` and `coverage == "whole_session"` supply numeric totals (`docs/operations/factory-braintrust.md:19, 23`); all other PRs report `status: "unavailable"` and `null` numeric fields.

### E7. Output schemas (`json` and `markdown`)

- `json`: strict JSON (`json.dumps(..., allow_nan=False, indent=2)`) with top-level keys:
  `schema` (`"factory-baseline-v1"`), `repository`, `revision`, `requested_limit`, `measured_pull_requests`, `pull_request_selection_capped`, `startup_read_sets`, `summary`, `pull_requests`, `issues`.
- `markdown`: deterministic ASCII-only Markdown tables summarizing metadata, timing (`pr_open_to_merge_hours`, `issue_to_merge_hours`), Hari touches and protected-path class/pattern counts (`h_reserved`, `a_only`, `unprotected`, and per-class/per-pattern counts), startup read sets per tool and role, Codex findings (`p0_p1_total`, dispositions, security findings, post-merge `escape` issues, split by vendor bucket), and Braintrust status/totals.

## Requirements

- **R1 (CLI bounds and validation):** WHEN invoked with `--limit` outside `1..200`, `--max-pages` outside `1..100`, `--repo` not matching `OWNER/NAME`, an unresolvable `--rev`, or a missing/malformed/`cost`-containing `--braintrust-totals` file, THEN the script exits with code `2` and prints a `factory-baseline: error: ` line to stderr.
- **R2 (Read-only transport and pagination bounds):** WHEN fetching GitHub REST data, THEN the script invokes only `gh api <rest-route>` with `per_page=100&page=P`, never passes `--paginate` or GraphQL, writes nothing to disk, git, or GitHub, and exits with code `3` (`incomplete_pagination`) if `--max-pages` is reached while the final page returned 100 items or if `gh api` exits non-zero or returns malformed JSON.
- **R3 (PR selection and timing):** WHEN `--rev` is resolved, THEN the script selects up to `--limit` merged pull requests matching `^Merge pull request #(\d+) from ` from first-parent merges (setting `pull_request_selection_capped` iff fewer than `--limit` match within `max(limit * 2, 200)` merges), resolves `linked_issue` in branch-prefix then PR-title (keyword first, then `(?<!\w)#(\d+)\b`) then PR-body-keyword order with self-link fallthrough and PR-as-issue rejection without fallthrough, and computes `pr_open_to_merge_hours`, `issue_to_merge_hours`, and `count`/`median`/`p90`/`mean`/`min`/`max` summaries (`null` when invalid or empty).
- **R4 (Ruleset and class matching):** WHEN classifying changed files from `git diff --name-only --no-renames -z <parent1> <merge_commit>`, THEN the script evaluates all 15 live ruleset patterns in order (including `!/docs/operations/` negation and `/.*/` directory-only dot matching), assigns first-match classes `H1..H4`, `A1..A4`, or `unmatched_protected`, adds `H1` for label `verdict`, and classifies each PR as `h_reserved`, `a_only`, or `unprotected`.
- **R5 (Trust filtering and Hari touch accounting):** WHEN counting reviews, comments, and `## Decision`/`## Approval` markers, THEN untrusted authors outside E4 are ignored, `haripraghash` review+approval are counted properly, Hari's own `## Decision`/`## Approval` comments are not double-counted against `hari_direct_comments`, `haripraghash-bot` decisions are included in `decision_or_approval_comments_total`, and linked-issue metrics are deduplicated in `issues`.
- **R6 (Vendor split):** WHEN classifying PR commit provenance, THEN merge commits and untrailed commits authored by `haripraghash` are ignored (while tool trailers on `haripraghash` commits still count), yielding `hari_only`, `cross_vendor`, or `same_vendor_or_untrailed`.
- **R7 (Codex findings and post-merge escapes):** WHEN reading PR review threads from Codex (`user.id == 199175422`, `user.type == "Bot"`) and `labels=escape` issues, THEN security markers, top-level P0/P1 findings (ignoring P2 and untrusted comments), thread dispositions (`fixed`, `disputed_hari_replied`, `disputed_unconfirmed`, `other_or_no_reply`), and non-PR `escape` issues are counted accurately and aggregated by vendor split.
- **R8 (Startup read sets):** WHEN computing `startup_read_sets`, THEN the script reads exact UTF-8 byte sizes from `git cat-file -s <resolved_sha>:<path>` for every tool (`claude`, `codex`, `antigravity`) and role (`planning`, `plan-check`, `implementation`, `cold-review`, `control-session`), exiting with code `3` if any required governance or skill file is absent at `--rev`.
- **R9 (Braintrust join):** WHEN `--braintrust-totals` is omitted, THEN every PR and summary reports `status: "unavailable"` and `null` totals; WHEN supplied, THEN only `status == "verified"` and `coverage == "whole_session"` entries contribute numeric totals, and non-verified or `observed_window` entries stay `null`.
- **R10 (JSON and Markdown formatting):** WHEN `--format json` is selected, THEN strict JSON matching E7 (`allow_nan=False`) is printed to stdout; WHEN `--format markdown` is selected, THEN ASCII-only Markdown summary tables are printed to stdout.

## Invariants and safety rules

- **Read-only guarantee:** Never mutates files on disk, git refs/config, or GitHub state; writes no cache or output artifact.
- **Network and credential safety (`AGENTS.md` hard safety rules 3, 7, 12):** Uses existing `gh` session read routes only; holds no Braintrust or Azure credentials; ignores untrusted GitHub authors (`author_association` outside `OWNER`/`MEMBER`/`COLLABORATOR`, except Codex bot `id=199175422, type=Bot`).
- **Truth and measurement integrity (`AGENTS.md` hard safety rule 11, `docs/agents/factory.md:134`):** Emits no cost fields (`cost` forbidden), sets no numeric targets, and sets missing/unverified durations or Braintrust metrics to `null` rather than `0`.
- **ASCII and strict JSON:** Markdown output must satisfy `.isascii()`; JSON output uses `allow_nan=False`.

## Test map

All tests live in `scripts/tests/test_factory_baseline.py` (`unittest.TestCase`), using temporary git repositories and a fake `gh` executable on `PATH` (modeled on `scripts/tests/test_decision_log.py:18-55`) with zero live network calls:

| Requirement | Test method(s) | Exact inputs and boundaries | Literal expected result |
|---|---|---|---|
| R1 | `test_cli_bounds_and_invalid_inputs` | `--limit 0`, `1`, `200`, `201`; `--max-pages 0`, `1`, `100`, `101`; `--repo bad`; `--rev missing-ref` | `0`, `201`, `101`, `bad`, `missing-ref` exit `2` with `factory-baseline: error: `; `1`, `200`, `100` accepted |
| R1, R9 | `test_braintrust_validation_rejects_cost_and_bad_json` | `--braintrust-totals` with unknown schema, invalid JSON, or `"cost_usd": 1.2` | Exit `2` with `factory-baseline: error: ` |
| R2 | `test_pagination_cap_and_no_paginate_or_graphql` | 100 items on page 1 with `--max-pages 1`; also valid 2-page run checking recorded fake `gh` args | Page cap exhausted exits `3` (`incomplete_pagination`); valid run never passes `--paginate` or `graphql` |
| R3 | `test_pr_selection_cap_and_linked_issue_precedence` | (a) `--limit 3` with 2 PR merges + 1 non-PR merge; (b) `--limit 2` with 199 non-PR merges + 1 PR merge (200 scanned); (c) 7 PRs: `#101` (`head.ref="claude/810-x"`, title `"Fix (#17)"`), `#102` (`head.ref="feature/misc"`, title `"Refactor (#17)"`), `#103` (`head.ref="feature/misc"`, title `"Cleanup"`, body `"Fixes #687"`), `#104` (`head.ref="claude/104-self"`, title `"Update (#104)"`, body `"Fixes #500"`), `#105` (`head.ref="claude/105-only"`, title `"Only #105"`, body `""`), `#106` (`head.ref="feature/misc"`, title `"Refs #200"` where `issues/200` has `"pull_request": {}`), `#107` (`head.ref="feature/misc"`, title `"Docs"`, body `""`); (d) negative duration boundary (`pr.created_at="2026-12-01T00:00:00Z"`, `pr.merged_at="2026-12-01T02:30:00Z"`, `issue.created_at="2026-12-01T03:00:00Z"`) | (a) `measured_pull_requests == 2`, `pull_request_selection_capped == False`; (b) `measured_pull_requests == 1`, `pull_request_selection_capped == True`; (c) linked issues `[810, 17, 687, 500, None, None, None]` for PRs `#101..#107`; (d) `pr_open_to_merge_hours == 2.5`, `issue_to_merge_hours is None` |
| R4 | `test_ruleset_and_class_precedence_boundaries` | Changed files covering `docs/x.md`, `docs/operations/a.md`, `.github/x.yml`, `.tflint.hcl`, `README.md`, `Directory.Build.props`, `src/a/Directory.Build.props`, `src/Parchwell.Verifier/A.cs`, `tests/Parchwell.Verifier.Tests/Mutation/m.py`, `tests/Parchwell.Verifier.Tests/T.cs`, `docs/networking/n.md`, `CONTEXT.md`, `docs/unknown/u.md`, plus `verdict` label | `docs/operations/a.md`, `.tflint.hcl`, and `src/a/Directory.Build.props` unprotected; `docs/x.md`->`unmatched_protected`; `.github/x.yml`->`H2`; `src/Parchwell.Verifier/A.cs`->`H4`; `Mutation/m.py`->`A2`; `T.cs`->`A3`; `n.md`->`A4`; `u.md`->`unmatched_protected`; buckets `h_reserved`, `a_only`, `unprotected` |
| R5 | `test_hari_touches_trust_filter_and_issue_dedup` | PR 1 (`haripraghash` 1 `APPROVED` review + 1 PR comment + `merged_by="haripraghash"`) and PR 2 (0 Hari touches), both linked to issue 10 (`haripraghash` 1 `## Decision` comment + `haripraghash-bot` 1 `## Decision` comment + 1 untrusted `NONE` comment) | Untrusted ignored; PR 1 `hari_pr_touch_total == 3`, PR 2 `hari_pr_touch_total == 0`; `issues` has 1 deduplicated entry for issue 10 with `hari_direct_comments == 1`, `decision_or_approval_comments_by_hari == 1`, `decision_or_approval_comments_by_bot == 1`, `decision_or_approval_comments_total == 2`, `total_hari_touches_across_issue_and_prs == 5` |
| R6 | `test_vendor_split_classification` | Commits: (a) merge + Hari untrailed only; (b) Claude trailer + Antigravity trailer; (c) Hari with Codex trailer; (d) untrailed non-Hari commit | `(a) == "hari_only"`, `(b) == "cross_vendor"`, `(c) == "same_vendor_or_untrailed"`, `(d) == "same_vendor_or_untrailed"` |
| R7 | `test_codex_findings_dispositions_and_escapes` | 4 Codex P0/P1 findings: P0 with reply `` Fixed in `abcdef1` ``, P1 with reply `Not valid: reason` and no Hari reply, P1 with reply `Not valid: reason` and later Hari reply, P1 with reply `Fixed in abcdef1` (no backticks); plus P2 (ignored), security marker, fake bot ID `999` (ignored), 1 `escape` issue + 1 `escape` PR | `p0_p1_total == 4`, `dispositions == {"fixed": 1, "disputed_unconfirmed": 1, "disputed_hari_replied": 1, "other_or_no_reply": 1}`, `codex_security_findings_count == 1`, `post_merge_escape_issues == 1` |
| R8 | `test_startup_read_sets_exact_bytes_and_missing_file` | Temp git repo with known byte sizes for all startup files; second case missing `AGENTS.md` | Exact byte sum for all 3 tools x 5 roles; missing file exits `3` |
| R9 | `test_braintrust_join_verified_vs_incomplete` | PR 1 verified `whole_session` (`input_tokens=100`); PR 2 `observed_window`; PR 3 unmatched | PR 1 shows `status="verified"` and `input_tokens=100`; PRs 2 and 3 show `status="unavailable"` and `null` tokens |
| R10 | `test_markdown_output_is_ascii_and_complete` | Run with `--format markdown` | Exit `0`, `output.isascii()` true, contains timing, touches, path-class, startup-bytes, and Codex summary sections |

Standing fixture rule (`plan-pr` Plan rule 2): this PR adds only new files under `scripts/` and `scripts/tests/` and tightens no existing check, so no existing test fixture is affected.

## Deployment assumptions

None. The script runs locally and in CI using Python 3.12 standard library, local `git`, and existing GitHub REST routes verified on merged pull request #842 at `b1ea1a7705071383d36b9b1710e7266e801594da`.

## Acceptance commands and evidence

1. `python3 -I -m unittest discover -s scripts/tests -p test_factory_baseline.py -v` -> exits `0` with all unit tests passing.
2. `python3 -I scripts/factory-baseline.py --limit 50 --format markdown` -> exits `0` and prints ASCII-only baseline report (recorded in the PR implementation notes without committing generated output).
3. `npm run check:docs` and `npm run test:docs` -> exit `0` with zero errors.
4. Hosted required status checks `.NET verification`, `Lifecycle verification`, and `Codex review gate` pass on the PR head.

## Bounds and plan-check questions

- **(a) Steps whose effort scales with a runtime-unknown count, and caps:**
  1. First-parent git merge scan is capped by `--limit` (`1..200`, default `50`) and `scan_cap = max(limit * 2, 200)`.
  2. GitHub REST pagination on PR commits, reviews, comments, linked-issue comments, and `escape` issues is bounded by `per_page=100` and `--max-pages` (`1..100`, default `20`); hitting the cap while page `--max-pages` has 100 items fails closed with exit `3`.
  3. Linked issues and `escape` queries deduplicate repeated issue IDs before fetching.
- **(b) Where this plan is stricter than its parent plans:**
  Parent proposals #843 and #687 request one read-only baseline script over the last ~50 merged pull requests without new telemetry infrastructure or targets. This plan enforces hard input caps (`--limit <= 200`, `--max-pages <= 100`), fails closed on truncated pagination or missing startup files, excludes non-verified or `observed_window` Braintrust rows, and bans `cost` keys to comply with `docs/agents/factory.md:134` and `docs/operations/factory-braintrust.md:19, 23`.
- **(c) Tests or checks depending on code, data, or behaviour not on `main` or in the PR:**
  None. Unit tests use local temporary git repositories and a fake `gh` binary; live GitHub REST endpoints (`/pulls/{n}`, `/pulls/{n}/reviews`, `/pulls/{n}/comments`, `/pulls/{n}/commits`, `/issues/{n}`, `/issues/{n}/comments`, `/issues?labels=escape`) are verified on `origin/main` and merged PR #842.
- **(d) Routes the plan depends on (verified on `b1ea1a7705071383d36b9b1710e7266e801594da`):**
  1. `Docs skip gate` (`.github/workflows/dotnet-verification.yml:15-34`, `scripts/docs-skip-gate.py:136-138, 164-165, 190-197`): `scripts/` files are not allowlisted docs, so `docs_only=false` and the full `.NET verification` jobs run.
  2. `.NET verification` script tests and gates (`.github/workflows/dotnet-verification.yml:179-320`, `scripts/build-file-gate.py:108-135`, `scripts/mutation-gate-inputs.py:76-80`, `scripts/check-verifier-tests.py:114-116`, `scripts/azure-trigger-gate.py:7-8`): adding files under `scripts/` and `scripts/tests/` touches no `.csproj`/`.sln*`/`packages.lock.json`, mutation input, `tests/Parchwell.Verifier*/`, or `.github/workflows/`, so G2, G3, G4, and the Azure trigger gate pass; existing `scripts/tests/` suites remain untouched. Note that `.github/workflows/dotnet-verification.yml` does not auto-discover `test_factory_baseline.py`, so `python3 -I -m unittest discover -s scripts/tests -p test_factory_baseline.py -v` runs as a required acceptance command before push.
  3. `Lifecycle verification` (`.github/workflows/dotnet-verification.yml:332-406`, `infra/scripts/lifecycle/check-offline.sh:156-160`): runs shellcheck only on `scripts/*.sh`; Python files under `scripts/` do not break it.
  4. `Codex review gate` (`.github/workflows/dotnet-verification.yml:407-425`, `scripts/codex-review-gate.py:1-17`): enforces completed Codex code and security review on the PR head; unrelated to `scripts/factory-baseline.py`.
  5. `docs-advisory` (`.github/workflows/docs-advisory.yml:1-24`, `scripts/docs-rules.mjs:59-98`): runs `npm run test:docs` and `npm run check:docs`; passes when no Markdown rule is violated.
  6. Local Python 3.12 runtime (`.github/workflows/dotnet-verification.yml:367`): Python 3.12 is installed for running `test_factory_baseline.py` locally with `-I`.

## Sources

- `AGENTS.md:9-23` ("On-demand documentation map"), `:38-51` ("Hard safety rules" 7, 10, 11, 12), `:73-80` ("Implementer and reviewer"), `:111-115` ("GitHub issues and pull requests").
- `CLAUDE.md:1-59`.
- `docs/agents/antigravity.md:1-35`.
- `docs/agents/factory.md:74-144` ("Authority reads", "Decision log", "Item lifecycle").
- `docs/agents/factory-planning.md:1-34`.
- `docs/agents/factory-implementation.md:15-35` ("Escalation", "Ruleset").
- `docs/agents/factory-merge-autonomy.md:24-35` (class table `H1..H4`, `A1..A4`).
- `docs/agents/factory-control.md:13-39` ("Plan approval").
- `docs/agents/history.md:80-91` ("Escapes").
- `docs/operations/factory-braintrust.md:11-24` (status table, `whole_session`).
- `.github/CODEOWNERS:1-20`.
- `scripts/decision-log.py:13-68`, `scripts/tests/test_decision_log.py:18-55`.
- `scripts/codex-review-gate.py:29-46, 259-295, 353-361`.
- `.github/workflows/dotnet-verification.yml:15-425`, `.github/workflows/docs-advisory.yml:1-24`, `scripts/docs-skip-gate.py:136-197`, `infra/scripts/lifecycle/check-offline.sh:156-160`.
- Issues and decisions: `#844`, `#843` (`issuecomment-7543374486`), `#687` (`issuecomment-7543379007`).

## Open questions for Hari

None.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" whenever fulfilling the task requires changing a contract, requirement, scope path, or external boundary in this plan.
