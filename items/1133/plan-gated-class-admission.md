# Plan: gated-class-admission (Issue #1133)

- **Issue:** [#1133](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1133)
- **Short name:** `gated-class-admission`
- **Plan branch:** `antigravity/1133-plan`
- **Revision:** 2
- **Date:** 2026-12-30
- **Base commit (`main`):** `902fa3eb5e2eb94b18f55feeb0bb46db940c1989`

## 1. Goal and authority

This plan splits issue #1133 into two ordered pull requests (`plan-scope-gate` and `admit-gated-classes`) so that the new deterministic plan-scope and provenance gate (`G6`) lands and proves condition 3 on `main` before the four gated protected-path classes (`A1` through `A4`, including deterministic NuGet lockfiles outside `H4`) are admitted to the closed list of agent-mergeable paths. Once both pull requests merge and Hari applies the two-team required-reviewers update to `main-protection`, pull requests touching only unprotected paths and admitted gated classes can be planned, approved by an independent control session or Standing Approval on an authorized issue, verified by merge-queue gates `G1` through `G6`, and merged without human plan approval or human pull-request approval.

### Binding issue authority

Quoted verbatim from issue #1133 (`updated_at: 2026-12-30T21:22:11Z`, author `haripraghash-bot`, `author_association: MEMBER`):

> ## Outcome
>
> Pull requests whose protected-path changes fall strictly within the four gated classes (project and solution files, lockfile updates caused solely by allowlisted reference changes, mutation test machinery, verifier test suites, and reference documents) can be planned, approved by an independent control session or Standing Approval on an issue Hari marked ready for agent work, verified by deterministic merge-queue gates including automated plan-scope enforcement, and merged without human plan approval or human pull-request approval. Any change that fails a deterministic gate, lacks cross-vendor review, or touches a gated path outside the approved plan's scope routes automatically to Hari's pull-request approval.
>
> ## Acceptance criteria
>
> - [ ] Live branch protection requires no human pull-request review on the four admitted gated path classes (and lockfile diffs proven deterministic from allowlisted reference additions), while keeping every publication, gate-definition, Azure persistent/identity/network, build-guard property, and verifier-judgement source path protected by human-only reviewer teams that exclude agent bot accounts.
> - [ ] Control-session plan approval and Standing Approval may approve non-reserved plans touching the admitted gated classes on issues carrying Hari's active ready-for-agent authorization, without requiring a separate human `## Approval` per plan.
> - [ ] An enforced, independent merge-group check verifies before merge that any pull request touching an admitted gated path belongs to an authorized issue, matches the approved plan commit's allowed scope, carries cross-vendor implementation trailers, and has completed Codex code and security reviews alongside existing gates.
> - [ ] A recorded test or run demonstrates the new scope check rejecting an out-of-plan edit to an admitted path and routing the pull request to Hari's head-commit approval.
> - [ ] Verifier judgement source code, published results, expected outcomes, gate scripts, governance rules, and persistent or network/identity infrastructure never merge without Hari's approval.

### Authorities in creation order

1. Issue #1133 body (`updated_at: 2026-12-30T21:22:11Z`, `Outcome` and `Acceptance criteria` bind; `Why` is context).
2. Label event `41296475294` on issue #1133 (`2026-12-30T21:21:59Z`, actor `haripraghash`, id `32069184`): labeled `ready-for-agent`.
3. Comment [`8235059378`](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1133#issuecomment-8235059378) (`2026-12-30T21:22:10Z`, author `haripraghash`): `Tool: Antigravity`.
4. No `## Decision`, `## Approval`, or `## Control action` comments exist on issue #1133 as of 2026-12-30.

## 2. Scope

The work splits into two coherent, independently green pull requests under `docs/agents/factory.md` "Item lifecycle" step 3 ("Split by scope"). Pull request 2 opens only after pull request 1 merges to `main`, because `docs/agents/factory-merge-autonomy.md` "Merge autonomy" requires an admission pull request to name the commit on `main` and the test or run showing condition 3 for every gate the admitted classes depend on.

### Pull request 1: `plan-scope-gate`

Adds deterministic gate `G6` (`scripts/plan-scope-gate.py`), extends `scripts/gate-route.py` to route `G6`, wires `G6` and its unit test suite into the required `.NET verification` check of `.github/workflows/dotnet-verification.yml`, and adds `G6` to the gate table and gate-routing text of `docs/agents/factory-merge-autonomy.md`.

Files allowed to change or create:
- `scripts/plan-scope-gate.py` (new)
- `scripts/tests/test_plan_scope_gate.py` (new)
- `scripts/gate-route.py`
- `scripts/tests/test_gate_route.py`
- `.github/workflows/dotnet-verification.yml`
- `infra/scripts/phase/tests/test_workflow.py`
- `docs/agents/factory-merge-autonomy.md`

### Pull request 2: `admit-gated-classes`

Admits classes `A1` (with `packages.lock.json` and `packages.*.lock.json` moved from `H2` to `A1`, subject to `H4` first-match precedence), `A2`, `A3`, and `A4` into the closed list of agent-mergeable paths; retires the closed-list reservation on Control-session plan approval and Standing Approval and the manual control-session scope-match action superseded by `G6`; records the two-team human-only `main-protection` required-reviewers pattern split and matching `.github/CODEOWNERS`; updates every statement that the closed list holds no path; and updates exact startup read budgets in `docs/engineering/startup-budgets.md`.

Files allowed to change:
- `docs/agents/factory-merge-autonomy.md`
- `docs/agents/factory-implementation.md`
- `docs/agents/factory-control.md`
- `docs/agents/merge-procedure.md`
- `docs/agents/factory.md`
- `docs/adr/ADR-018.md`
- `.agents/skills/control-session/SKILL.md`
- `.github/CODEOWNERS`
- `docs/operations/factory-overview/receipt.md`
- `docs/engineering/startup-budgets.md`

### Paths that must not change

- `AGENTS.md` (currently 14083 of 14085 max bytes; its "Merge rule" section already delegates to `docs/agents/merge-procedure.md`) and `CLAUDE.md`.
- Any file under `src/`, `tests/`, `results/`, `scenarios/`, or `charts/`, and any file under `infra/` except `infra/scripts/phase/tests/test_workflow.py` in pull request 1.
- Existing gate scripts (`scripts/codex-review-gate.py`, `scripts/build-file-gate.py`, `scripts/check-verifier-tests.py`, `scripts/mutation-gate-inputs.py`, `scripts/check-tests.py`, `scripts/docs-skip-gate.py`, `scripts/merge-group-reuse.py`, `scripts/azure-trigger-gate.py`, `scripts/startup-bytes.py`, `scripts/factory-baseline.py`) and existing allowlist (`scripts/build-file-allowlist.txt`).
- Any trigger (`on:`) or Azure-related job in `.github/workflows/dotnet-verification.yml`, or any other workflow under `.github/workflows/`.
- `docs/operations/factory-overview/generate-diagrams.py` and its generated SVG files (none of their labels claim the closed list is empty).
- Live GitHub repository ruleset `main-protection` and organization teams during implementation (only Hari modifies those post-merge; see section 8).

### Size estimate

Estimate dated 2026-12-30, based on existing gate scripts (`scripts/gate-route.py` 338 lines, `scripts/build-file-gate.py` 490 lines, `scripts/codex-review-gate.py` 726 lines) and the edit sites counted in section 2; not a measurement:
- Pull request 1 (`plan-scope-gate`): 7 files, estimate +960 / -28 lines (`scripts/plan-scope-gate.py` ~425 lines, `scripts/tests/test_plan_scope_gate.py` ~470 lines, small targeted edits to the other 5 files).
- Pull request 2 (`admit-gated-classes`): 10 files, estimate +140 / -90 lines (targeted governance, ruleset, CODEOWNERS, receipt, and startup-budget edits).

## 3. External contracts

### E1. `scripts/plan-scope-gate.py` CLI, environment, exit codes, and output

- Command invoked by CI: `python3 -I scripts/plan-scope-gate.py check` (wrapped by `scripts/gate-route.py --gate G6 --`).
- Dependencies: Python 3 standard library only; writes nothing to GitHub; runs git with `GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL=/dev/null`, and `GIT_LITERAL_PATHSPECS=1`.
- Output prefix: every stdout line starts with `plan-scope-gate: `.
- Environment variables read:
  - `GITHUB_EVENT_NAME`:
    - `push` or `workflow_dispatch`: print `plan-scope-gate: skipped event=<event>` and exit `0`.
    - `pull_request`: requires `GITHUB_EVENT_PATH`, `GITHUB_REPOSITORY`, `GH_TOKEN`.
    - `merge_group`: requires `GITHUB_REPOSITORY`, `GITHUB_SHA`, `GH_TOKEN`.
    - Any other or unset value: emit usage pointers and `plan-scope-gate: error: unsupported event <value>` and exit `2`.
  - Optional: `GITHUB_API_URL` (default `https://api.github.com`), `GITHUB_GRAPHQL_URL` (default `https://api.github.com/graphql`).
- Exit codes:
  - `0`: passed or skipped (`push`/`workflow_dispatch`).
  - `1`: rejected (one or more findings; `gate-route.py` routes to Hari's head-commit approval).
  - `2`: usage or git/CLI error (`gate-route.py` also treats exit `2` as a failed gate and routes to Hari).
- Pass output:
  - When no changed file matches an admitted gated class (`A1` to `A4` after `H1` to `H4` first-match precedence):
    `plan-scope-gate: PASS no admitted gated paths changed`
  - When one or more changed files match an admitted gated class and all checks pass:
    - On `pull_request`:
      `plan-scope-gate: info codex-review deferred to merge_group`
      `plan-scope-gate: PASS pr=<n> issue=<issue> plan=<plan_sha> approval=<hari|control-session|standing> files=<count>`
    - On `merge_group`:
      `plan-scope-gate: PASS pr=<n> issue=<issue> plan=<plan_sha> approval=<hari|control-session|standing> files=<count>`
- Rejection output order:
  1. One line per finding, sorted by `(FAILURE_NAMES.index(code), detail)`:
     `plan-scope-gate: FAIL <code>: <detail>`
  2. Two rule-pointer lines per distinct failure code in order of first appearance:
     `plan-scope-gate: rule <code>: docs/agents/factory-merge-autonomy.md "Merge autonomy" G6`
     `plan-scope-gate: fix <code>: <ASCII single-line guidance>`
  3. Final line:
     `plan-scope-gate: rejected: findings <N>`
- Error output order (exit `2`, for `usage` or `error`):
  1. Two rule-pointer lines for `usage` or `error`.
  2. `plan-scope-gate: error: <detail>`

### E2. First-match path classification

Every changed path from `git -c core.quotePath=false diff --name-status --no-renames --no-ext-diff -z <base> <target>` is checked so its status token is in `{"A", "M", "D", "T"}` and its path decodes strictly as UTF-8 and is valid (non-empty, no leading `/`, no trailing `/`, no `\\`, no `//`, no `.` or `..` path segment). Any invalid status or path triggers `invalid-diff-path`.

Each valid path is assigned the first matching class below (matching `docs/agents/factory-merge-autonomy.md` "Merge autonomy" after PR 2, with every human-only class preceding `A1` to `A4`):
1. `H1`: path starts with `results/`, `docs/traces/`, or `docs/research/`; or basename equals `expected.yaml`; or path equals `README.md`.
2. `H2`: path in `{"AGENTS.md", "CLAUDE.md", "docs/blueprint.md", "skills-lock.json"}`; or path starts with `docs/agents/`, `docs/engineering/`, `docs/adr/`, or `scripts/`; or root dot-directory (`len(parts) >= 2` and `parts[0].startswith(".")` and `parts[0] not in (".", "..")`); or basename in `{"Directory.Build.props", "Directory.Build.targets", "Directory.Packages.props"}`.
3. `H3`: path starts with `infra/persistent/`; or `len(parts) == 3 and parts[0] == "infra" and parts[1] == "ephemeral"` and `fnmatchcase(parts[2], "identity*.tf")` or `fnmatchcase(parts[2], "network*.tf")`.
4. `H4`: `len(parts) >= 3 and parts[0] == "src" and parts[1].startswith("Parchwell.Verifier")`.
5. `H-unmatched` (human-only, per `docs/agents/factory-merge-autonomy.md` "A protected path that no class matches stays with Hari"): any path starting with `docs/` that does not start with `docs/operations/` or `docs/networking/` (for example `docs/threat-model.md`), or any root `*.md` file (`len(parts) == 1` and path ends with `.md`) other than `CONTEXT.md` (for example `SECURITY.md`).
6. `A1` (admitted): lowercased basename ends with `.csproj`, matches `*.sln*`, equals `packages.lock.json`, or matches `packages.*.lock.json` (same predicate as `scripts/build-file-gate.py` `kind_of`).
7. `A2` (admitted): path starts with `tests/Parchwell.Verifier.Tests/Mutation/`.
8. `A3` (admitted): `len(parts) >= 3 and parts[0] == "tests" and parts[1].startswith("Parchwell.Verifier")`.
9. `A4` (admitted): path starts with `docs/networking/` or path equals `CONTEXT.md`.
10. `unprotected`: any other valid path.

`G6` activates whenever at least one changed path in the diff classifies as `A1`, `A2`, `A3`, or `A4`. Because `H1` to `H4` and `H-unmatched` precede `A1` to `A4`, files inside `src/Parchwell.Verifier*/` (including `Parchwell.Verifier.csproj` and its lockfiles) classify as `H4`, and protected `/docs/` or root `/*.md` paths outside `docs/operations/`, `docs/networking/`, and `CONTEXT.md` classify as `H-unmatched`; all stay human-only.

### E3. Failure codes and `RULE_POINTERS`

`FAILURE_NAMES` tuple (exact order):
```text
invalid-diff-path
binding-parents
binding-pull-request
api-error
plan-link-missing
issue-not-authorized
plan-not-current
plan-not-approved
plan-reading-list-invalid
out-of-plan-scope
same-vendor-trailer
missing-tool-trailer
codex-review-incomplete
```
`RULE_POINTERS` maps every code in `set(FAILURE_NAMES) | {"usage", "error"}` to `("docs/agents/factory-merge-autonomy.md", "Merge autonomy", "G6", <ASCII fix string>)`.

### E4. Pull request plan-link format

Fetched from `GET /repos/{repo}/pulls/{number}` (`body` field, never trusting an older cached event body alone):
- Locate lines whose horizontally stripped text starts with `**Approved plan/specification:**`. Exactly 1 such line must exist (else `plan-link-missing`).
- On that line, extract all unique matches of `https://github.com/<repo>/blob/([0-9a-f]{40})/(items/([1-9][0-9]*)/plan-[A-Za-z0-9._-]+\.md)(?![A-Za-z0-9._/-])`. Exactly 1 unique `(plan_sha, plan_path, plan_issue)` must exist (else `plan-link-missing`).
- On that same line, extract all unique matches of `https://github.com/<repo>/issues/([1-9][0-9]*)#issuecomment-([1-9][0-9]*)(?![0-9])` whose issue number equals `plan_issue`. At least one linked comment ID must identify a trusted non-Codex contract-grade plan comment on `plan_issue` (else `plan-link-missing`); if more than one linked comment on that line is a contract-grade plan comment, fail `plan-link-missing`.

### E5. Independent GitHub API verification rules

Fixed policy values (internal identifier names are left to the implementer; only `FAILURE_NAMES` and `RULE_POINTERS` are imported externally by `RulePointerTests`):
- Hari GitHub identity: user id `32069184`, type `User`.
- Codex GitHub identity: bot id `199175422`, type `Bot`.
- Trusted author associations: `OWNER`, `MEMBER`, `COLLABORATOR`.
- Recognized decision/approval/control-action logins: `haripraghash`, `haripraghash-bot`.
- Qualified plan-branch prefixes for Control-session approval and Standing Approval: `("claude/",)` (matching current `docs/agents/factory-control.md` "Plan approval" condition 1 until #1132 qualifies other tools).
- Pagination and parent caps: page size `100`, maximum `50` pages per list endpoint, maximum `20` parent issues on `Parent items:`.

Verification rules:
1. **Diff binding:**
   - `merge_group`: verify `GITHUB_SHA` via `GET /repos/{repo}/commits/{GITHUB_SHA}` has exactly 2 parents `[p1, p2]` (else `binding-parents`); verify `git rev-list --parents -n 1 <GITHUB_SHA>` matches `[GITHUB_SHA, p1, p2]`; compute diff over `p1..GITHUB_SHA`; bind open PR `<number>` via `GET /repos/{repo}/commits/{p2}/pulls?per_page=100` requiring exactly one open PR with `head.sha == p2` and `base.ref == "main"` (else `binding-pull-request`).
   - `pull_request`: read `pull_request.number`, `pull_request.head.sha`, `pull_request.base.ref`, `pull_request.base.sha` from `GITHUB_EVENT_PATH`; verify `HEAD` equals `pull_request.head.sha`; compute `base = git merge-base refs/remotes/origin/main <head>` (when `base.ref == "main"` and `refs/remotes/origin/main` resolves, else `git merge-base <base.sha> <head>`); compute diff over `base..head`.
2. **Issue authorization (`issue-not-authorized`):**
   - Fetch `GET /repos/{repo}/issues/{plan_issue}`. Reject if `"pull_request" in issue`.
   - If the issue body contains any line whose stripped text starts with `Parent items:`, extract all `#?([1-9][0-9]*)` integers on `Parent items:` lines (deduplicated in order; 0 or > 20 fails `issue-not-authorized`) and verify every listed parent issue; otherwise verify `plan_issue` itself.
   - An issue is authorized only when (a) `"pull_request" not in issue`, (b) `"ready-for-agent"` is present in `issue["labels"]`, and (c) across all pages of `GET /repos/{repo}/issues/{n}/events?per_page=100&page=P` (up to 50 pages), filtering to events where `event in ("labeled", "unlabeled")`, `label.name == "ready-for-agent"`, `actor.id == 32069184`, and `actor.type == "User"`, at least one such event exists and the last such event has `event == "labeled"`.
3. **Current plan comment and file (`plan-not-current`):**
   - Fetch all pages of `GET /repos/{repo}/issues/{plan_issue}/comments?per_page=100&page=P` (up to 50 pages). Ignore untrusted comments (`author_association` not in `OWNER`/`MEMBER`/`COLLABORATOR`) and Codex comments (`user.id == 199175422` and `user.type == "Bot"`).
   - A trusted comment is a contract-grade plan comment when its first non-empty line matches `^#{1,6}\s+.+ contract-grade plan$`.
   - The linked plan comment must be a trusted contract-grade plan comment whose body contains exactly one unique `blob/<40-hex>/<plan_path>` link for `plan_path`, and that link's SHA must equal `plan_sha` (two different blob SHAs for `plan_path` in the same comment fail closed with `plan-not-current`).
   - No later trusted contract-grade plan comment on `plan_issue` may reference `plan_path`.
   - Fetch the plan file at `plan_sha` via `GET /repos/{repo}/contents/{plan_path}?ref={plan_sha}` (must be a base64 file decodable as UTF-8) and verify commit `plan_sha` exists via `GET /repos/{repo}/commits/{plan_sha}`.
4. **Plan reading list (`plan-reading-list-invalid`):**
   - Extract the fenced ```` ```reading-list ```` block (using the exact grammar of `scripts/plan-reading.py`: exactly one block opened by ```` ```reading-list ```` and closed by ```` ``` ````, first non-empty line `base <40 lowercase hex>`, subsequent non-empty lines matching `change <path>` or `section <path> (heading|symbol|lines|line) <value>`).
   - Require at least one `change <path>` entry, and every `change` path must pass the E2 valid-path check.
   - `allowed_paths` is the set of all `change <path>` entries.
5. **Plan approval (`plan-not-approved`):**
   Scan trusted comments of `plan_issue` in creation order. A trusted `## Plan check` comment counts as passing for `(plan_path, sha)` when it references `#issuecomment-<plan_comment_id>` or `plan_path`, names both `plan_path` and `sha`, has a top-level line (outside fenced code blocks) equal to `Blocking findings: none`, and has no top-level line equal to `Blocking findings:`. A `## Plan check` comment counts as a standing-approval check when its body also contains the case-insensitive substring `standing approval` (from the quoted prompt required by `docs/agents/factory-planning.md` "Item lifecycle step 1: Plan and plan check" and "Contract-grade plans and plan-check subagents").
   Approval succeeds on the first matching route below (preferring `hari` > `control-session` > `standing` for reporting):
   - **Route A (`hari`):** A trusted comment with `user.login` in `("haripraghash", "haripraghash-bot")` whose first non-empty line starts with `## Approval`, whose body contains `#issuecomment-<plan_comment_id>` and `plan_sha`. If its body has a line equal to `Confirmation: thumbs-up required`, fetch `GET /repos/{repo}/issues/comments/{id}/reactions` and require a reaction with `content == "+1"`, `user.id == 32069184`, `user.type == "User"`, and `created_at >= comment.updated_at`.
   - **Route B (`control-session`):** Requires all of:
     - A trusted comment with `user.login` in `("haripraghash", "haripraghash-bot")` whose first non-empty line starts with `## Control action`, containing the exact line `Plan approval: decided by the control session` and neither `Engineering choice: decided by the control session` nor `Check cap extension: decided by the control session`, linking `#issuecomment-<plan_comment_id>` and naming `plan_sha`, and linking `#issuecomment-<check_id>` of the newest passing `## Plan check` comment below.
     - Newest trusted `## Plan check` comment referencing `#issuecomment-<plan_comment_id>` or `plan_path` passes for `(plan_path, plan_sha)`.
     - Qualified plan branch: for at least one qualified prefix (`"claude/"`), `GET /repos/{repo}/compare/{plan_sha}...{prefix}{plan_issue}-plan` returns HTTP 200 with `status in ("identical", "ahead")`.
     - Non-reserved check: no path in `allowed_paths` classifies as `H1`, `H2`, `H3`, `H4`, `H-unmatched`, or starts with `scenarios/`; PR labels do not include `verdict`; no earlier revision of this plan was approved other than under control-session approval (no trusted `## Approval` comment on `plan_issue` references `#issuecomment-<plan_comment_id>` or `plan_path` with a different 40-hex commit SHA, and no earlier passing standing-approval `## Plan check` comment for `plan_path`/`plan_comment_id` names a different 40-hex commit SHA); and the plan file at `plan_sha` has exactly one top-level `Open questions for Hari` heading (`^## (?:\d+[A-Za-z]?\.\s+)?Open questions for Hari\s*$`, outside fenced code blocks) whose non-empty body lines up to the next `## ` heading (or EOF) equal `["None"]` or `["None."]`.
   - **Route C (`standing`):** Requires all of:
     - Newest trusted `## Plan check` comment referencing `#issuecomment-<plan_comment_id>` or `plan_path` passes for `(plan_path, plan_sha)` AND is a standing-approval check (body contains case-insensitive `standing approval`).
     - Qualified plan branch and non-reserved path / `verdict` label / `Open questions for Hari` = `None` checks identical to Route B.
     - No prior approval of an earlier revision (`docs/agents/factory-implementation.md` "Standing approval": "A plan revised after it is approved is an amendment and needs Hari's approval"): no trusted `## Approval` comment, no trusted `## Control action` carrying `Plan approval: decided by the control session`, and no earlier passing trusted `## Plan check` comment referencing `#issuecomment-<plan_comment_id>` or `plan_path` names a 40-hex commit SHA different from `plan_sha`. (Earlier failing `## Plan check` comments, such as the `apply in revision` flow under Standing Approval, are allowed.)
6. **Plan scope match (`out-of-plan-scope`):**
   - Every changed path `p` in the PR diff must satisfy `p in allowed_paths`. Each path not in `allowed_paths` emits one `out-of-plan-scope` finding naming the path and its class (for example `tests/Parchwell.Verifier.Tests/ExtraTests.cs (A3) not in approved plan reading-list`).
7. **Cross-vendor implementation trailers (`same-vendor-trailer`, `missing-tool-trailer`):**
   - Fetch all pages of `GET /repos/{repo}/pulls/{number}/commits?per_page=100&page=P` (up to 50 pages). If empty, emit `missing-tool-trailer`.
   - For each commit whose `parents` list has length `<= 1` (skipping merge commits with 2+ parents):
     - Scan every line of `commit.message` matching `(?i)^[ \t]*co-authored-by:[ \t]*(.+?)[ \t]*$`. If any captured value starts (case-insensitively) with `codex`, emit `same-vendor-trailer` naming the commit SHA (even when authored by Hari).
     - Otherwise, check whether `commit["author"]` is a dict with `id == 32069184` and `type == "User"`. If not Hari's account, inspect the trailing trailer paragraph (the lines after the last blank line once trailing blank lines are stripped) for a line matching `(?i)^[ \t]*co-authored-by:[ \t]*(claude|antigravity)\b`; if none is present, emit `missing-tool-trailer` naming the commit SHA.
8. **Codex code and security reviews (`codex-review-incomplete`):**
   - On `merge_group` only: load `scripts/codex-review-gate.py` via `importlib` (reusing its exact `Client`, `Result`, and `check()` with the same `get`/`post` transport) in enforce mode for the merge-group commit. If `result.failures` is non-empty, emit `codex-review-incomplete` listing `",".join(result.names())`.
   - On `pull_request`: do not fail for pending asynchronous Codex review; print `plan-scope-gate: info codex-review deferred to merge_group` when all other checks pass, so passing PRs do not produce spurious `ROUTED-TO-HARI` lines before Codex finishes reviewing.

### E6. `scripts/gate-route.py` and `.github/workflows/dotnet-verification.yml` contracts (PR 1)

- `scripts/gate-route.py`:
  - `GATES = ("G2", "G3", "G4", "G5", "G6")`
  - `RULE_POINTERS["usage"]` updated to `<G2, G3, G4, G5 or G6>`
  - `parse_arguments` error text updated to `--gate <G2|G3|G4|G5|G6> is required before --`
- `.github/workflows/dotnet-verification.yml`, inside job `dotnet-verification`:
  - Immediately after step `Check other tests against main` (G5) and immediately before step `Download verification reports`:
    ```yaml
          - name: Check admitted-path plan scope and provenance
            env:
              GH_TOKEN: ${{ github.token }}
            run: python3 -I scripts/gate-route.py --gate G6 -- python3 -I scripts/plan-scope-gate.py check
    ```
  - Immediately after step `Test the wider test gate` and immediately before step `Test the aggregate checker`:
    ```yaml
          - name: Test the plan scope gate
            run: python3 -I -m unittest discover -s scripts/tests -p test_plan_scope_gate.py -v
    ```

### E7. Admitted classes, two-team ruleset patterns, and governance rules (PR 2)

Let `<second-team>` denote the second human-only GitHub organization team slug confirmed by Hari in Open question 1 (recommended: `repo-owners-gates`). Both `repo-owners` and `<second-team>` contain only `haripraghash` (id `32069184`) and exclude `haripraghash-bot` (id `303996504`).

- **Live `main-protection` Required reviewers (17 patterns across 2 human-only teams, each requiring 1 approval and within GitHub's 15-pattern-per-reviewer cap):**
  - Team 1 (`repo-owners`, 11 patterns, in order):
    `/docs/`, `!/docs/operations/`, `!/docs/networking/`, `/.*/`, `/*.md`, `!/CONTEXT.md`, `/skills-lock.json`, `/scripts/`, `Directory.Build.props`, `Directory.Build.targets`, `Directory.Packages.props`
  - Team 2 (`<second-team>`, 6 patterns, in order):
    `/results/`, `expected.yaml`, `/infra/persistent/`, `/infra/ephemeral/identity*.tf`, `/infra/ephemeral/network*.tf`, `/src/Parchwell.Verifier*/`
- **`.github/CODEOWNERS` (matching the union of both teams; paths with no owner have no owner):**
  ```text
  /docs/                            @haripraghash
  /docs/operations/
  /docs/networking/
  /.*/                              @haripraghash
  /*.md                             @haripraghash
  /CONTEXT.md
  /skills-lock.json                 @haripraghash
  /scripts/                         @haripraghash
  Directory.Build.props             @haripraghash
  Directory.Build.targets           @haripraghash
  Directory.Packages.props          @haripraghash
  /results/                         @haripraghash
  expected.yaml                     @haripraghash
  /infra/persistent/                @haripraghash
  /infra/ephemeral/identity*.tf     @haripraghash
  /infra/ephemeral/network*.tf      @haripraghash
  /src/Parchwell.Verifier*/         @haripraghash
  ```
- **Closed list of agent-mergeable paths** (in `docs/agents/factory-implementation.md` "Ruleset" and `docs/agents/factory-merge-autonomy.md` "Merge autonomy", effective once a live read of `main-protection` and both teams confirms the settings above):
  - `A1`: `*.csproj`, `*.sln*`, `packages.lock.json`, `packages.*.lock.json` (subject to `H4` first-match precedence, so `src/Parchwell.Verifier*/` stays human-only; gated by `G1`, `G4`, `G6`)
  - `A2`: `/tests/Parchwell.Verifier.Tests/Mutation/` (gated by `G1`, `G2`, `G3`, `G6`)
  - `A3`: `/tests/Parchwell.Verifier*/` (gated by `G1`, `G2`, `G6`)
  - `A4`: `/docs/networking/`, `/CONTEXT.md` (gated by `G1`, `G6`)
- **Rule changes (stated once in owning files, cited elsewhere):**
  - `docs/agents/factory-merge-autonomy.md`: move `packages.lock.json` out of `H2` and add `packages.lock.json`, `packages.*.lock.json` to `A1`; mark `A1` through `A4` admitted with commit SHAs on `main` and condition-3 test evidence for `G1` through `G6` (including PR 1's merged commit SHA for `G6`); update the admission paragraph for two human-only required-reviewer teams (<= 15 patterns each, excluding `haripraghash-bot`), and state that Control-session plan approval and Standing Approval may approve non-reserved plans touching `A1` to `A4` while `G6` enforces scope, authorization, trailers, and Codex reviews at merge time.
  - `docs/agents/factory-control.md`: in "Plan approval" reserved item 2, remove `; or is on the closed list of agent-mergeable paths in docs/agents/factory-implementation.md "Ruleset"`; in condition 5, replace `the 15 patterns of the row "Required reviewers"` with the multi-team required-reviewers patterns and note `!/docs/operations/` and `!/docs/networking/`.
  - `docs/agents/merge-procedure.md`: update "Merge rule" bullet 3 to name admitted classes `A1` to `A4` (once live ruleset matches) and update bullet 4 so admitted-path PRs require an approved plan (Hari's `## Approval`, control-session plan approval, or Standing Approval on an issue with Hari's active `ready-for-agent` authorization), passing `G6` on the recorded head, and cross-vendor Claude/Antigravity trailers (retiring the manual per-plan `## Approval` and manual control-session scope-match action).
  - `docs/agents/factory-implementation.md`: update "Ruleset" row "Required reviewers" with both teams, the 11 + 6 patterns, and the closed list (`A1` to `A4`); update "Escalation" item 1 to reference both human-only teams and `G6`.
  - `docs/agents/factory.md`: update "Modes of work" to reflect the non-empty closed list (`A1` to `A4`, once live ruleset matches) while keeping `H1` to `H4` Hari-only.
  - `docs/adr/ADR-018.md`: update "Consequences" bullet 2 to reflect admitted classes `A1` to `A4` with cross-vendor Claude/Antigravity trailers enforced by `G6`, while `H1` to `H4` stay Hari-only.
  - `.agents/skills/control-session/SKILL.md`: remove the retired manual scope-match control action clause from "Act or ask" item 1 (superseded by `G6`).
  - `docs/operations/factory-overview/receipt.md`: update line 90 and append an `#1133` amendment entry under `## Amendments`.
  - `docs/engineering/startup-budgets.md`: update the byte budgets of every cell whose files changed (`docs/agents/factory.md`, `docs/agents/factory-implementation.md`, `docs/agents/factory-control.md`, `.agents/skills/control-session/SKILL.md`) to the exact values reported by `python3 -I scripts/startup-bytes.py measure --rev HEAD`.

## 4. Enforced checks (`scripts/plan-scope-gate.py`)

Closed numbered list enforced by `G6` whenever a PR diff touches at least one admitted gated path (`A1` to `A4` after `H1` to `H4` first-match precedence):

1. Every changed path in the diff is valid UTF-8 and well-formed (`invalid-diff-path`).
2. On `merge_group`, the merge commit has exactly 2 parents and its second parent binds to exactly one open PR targeting `main` (`binding-parents`, `binding-pull-request`).
3. Every GitHub REST and GraphQL read succeeds with expected JSON shape within `MAX_PAGES = 50` (`api-error`).
4. The PR body contains exactly one `**Approved plan/specification:**` line with one valid contract-grade plan blob link and an unambiguous plan comment link on the same issue (`plan-link-missing`).
5. The plan's issue (or every `Parent items:` parent of a child issue, 1 to 20 parents) is an issue carrying Hari's (`id=32069184`) active `ready-for-agent` authorization (`issue-not-authorized`).
6. The linked plan comment is the newest trusted non-Codex contract-grade plan comment for that plan file on the issue, points to the exact `plan_sha`, and the plan file at `plan_sha` is readable (`plan-not-current`).
7. The plan file at `plan_sha` holds one valid ```` ```reading-list ```` block with a 40-hex `base` commit and at least one valid `change <path>` entry (`plan-reading-list-invalid`).
8. The plan commit `plan_sha` holds recognized approval under Route A (`## Approval`, with Hari `+1` reaction if `Confirmation: thumbs-up required`), Route B (`## Control action` `Plan approval: decided by the control session` + newest passing qualified `## Plan check` + non-reserved + `None` open questions + no earlier non-control-session approval), or Route C (Standing Approval: newest passing qualified `## Plan check` quoting `standing approval` + non-reserved + `None` open questions + no earlier revision approved by any route) (`plan-not-approved`).
9. Every changed path in the PR diff belongs to the approved plan commit's `change <path>` set (`out-of-plan-scope`).
10. No non-merge PR commit carries a `Co-Authored-By: Codex` trailer (`same-vendor-trailer`).
11. Every non-merge PR commit not authored by Hari (`author.id == 32069184`, `type == "User"`) carries a `Co-Authored-By: Claude` or `Co-Authored-By: Antigravity` trailer, and the PR has at least one commit (`missing-tool-trailer`).
12. On `merge_group` enforce mode, `scripts/codex-review-gate.py`'s `check()` passes with zero failures for both code and security reviews on the head commit (`codex-review-incomplete`).

## 5. Requirements

### Pull request 1 (`plan-scope-gate`)

- **R1 (Skip non-PR events):** WHEN `GITHUB_EVENT_NAME` is `push` or `workflow_dispatch`, THEN `scripts/plan-scope-gate.py check` prints `plan-scope-gate: skipped event=<event>` and exits `0` without calling GitHub.
- **R2 (Usage and env validation):** WHEN `GITHUB_EVENT_NAME` is unset or unsupported, a required env var (`GH_TOKEN`, `GITHUB_REPOSITORY`, `GITHUB_SHA` for `merge_group`, or `GITHUB_EVENT_PATH` for `pull_request`) is missing, or the CLI arguments are invalid, THEN `scripts/plan-scope-gate.py` prints `usage` rule pointers and `plan-scope-gate: error: ...` and exits `2`.
- **R3 (No admitted paths touched):** WHEN the diff touches only `unprotected` paths and/or `H1` to `H4` paths (including `src/Parchwell.Verifier/Parchwell.Verifier.csproj` and `src/Parchwell.Verifier/packages.lock.json`, which match `H4` before `A1`), THEN `plan-scope-gate.py` prints `plan-scope-gate: PASS no admitted gated paths changed` and exits `0` without calling GitHub.
- **R4 (Admitted path detection and invalid diff paths):** WHEN the diff touches any path classifying as `A1` (`*.csproj`, `*.sln*`, `packages.lock.json`, `packages.*.lock.json` outside `H4`, case-insensitive), `A2` (`tests/Parchwell.Verifier.Tests/Mutation/*`), `A3` (`tests/Parchwell.Verifier*/*`), or `A4` (`docs/networking/*`, `CONTEXT.md`), THEN `plan-scope-gate.py` runs checks 1 to 12; WHEN any diff path is non-UTF-8 or malformed, THEN it emits `invalid-diff-path` and exits `1`.
- **R5 (Merge-group binding):** WHEN `GITHUB_EVENT_NAME` is `merge_group` and `GITHUB_SHA` does not have 2 parents or the second parent does not bind to one open PR targeting `main`, THEN `plan-scope-gate.py` emits `binding-parents` or `binding-pull-request` and exits `1`.
- **R6 (Plan link parsing):** WHEN the PR body lacks `**Approved plan/specification:**`, has multiple such lines, lacks a single unique `blob/<40-hex>/items/<N>/plan-<slug>.md` link, or lacks an unambiguous plan comment link on issue `<N>`, THEN `plan-scope-gate.py` emits `plan-link-missing` and exits `1`.
- **R7 (Authorized issue and child parent items):** WHEN the plan issue (or any `Parent items:` parent of a child issue, or an empty/>20 `Parent items:` list) is a PR, lacks the `ready-for-agent` label, or has no `labeled` event for `ready-for-agent` by Hari (`id=32069184`) after his latest `unlabeled` event, THEN `plan-scope-gate.py` emits `issue-not-authorized` and exits `1`.
- **R8 (Current plan comment and file):** WHEN the linked plan comment is untrusted, authored by Codex, lacks a `contract-grade plan` heading, disagrees with `<plan_sha>`/`<plan_path>`, is superseded by a newer trusted contract-grade plan comment for `<plan_path>`, or `<plan_path>` cannot be read at `<plan_sha>`, THEN `plan-scope-gate.py` emits `plan-not-current` and exits `1`.
- **R9 (Reading list validation):** WHEN the plan file at `<plan_sha>` has 0 or >1 ```` ```reading-list ```` blocks, lacks a valid `base <40-hex>` line, has 0 `change` entries, or contains a malformed `change` path, THEN `plan-scope-gate.py` emits `plan-reading-list-invalid` and exits `1`.
- **R10 (Plan approval routes A, B, C):** WHEN `<plan_sha>` satisfies Route A (`hari`), Route B (`control-session`), or Route C (`standing`) under E5, THEN approval passes and reports the matched route label; WHEN no route holds (including: missing `+1` reaction from Hari when `Confirmation: thumbs-up required` is present, non-qualified plan branch such as `antigravity/<N>-plan` without Hari's `## Approval`, regular `plan-pr` passing check without `"standing approval"` prompt quote and without `## Control action`, stale or failing newest `## Plan check`, non-`None` open questions, reserved `H1`..`H4`, `H-unmatched` (such as `docs/threat-model.md` or `SECURITY.md`), or `scenarios/` path in `allowed_paths`, `verdict` PR label, earlier revision approved by Hari's `## Approval`, or for Route C any earlier revision already approved by any route), THEN `plan-scope-gate.py` emits `plan-not-approved` and exits `1`.
- **R11 (Out-of-plan scope rejection):** WHEN any changed file in the PR diff (including an admitted path or an added/deleted/renamed file) is absent from `allowed_paths`, THEN `plan-scope-gate.py` emits `out-of-plan-scope` for each such file and exits `1`.
- **R12 (Cross-vendor trailers):** WHEN any non-merge PR commit carries a `Co-Authored-By: Codex` trailer (including Hari-authored commits), THEN `plan-scope-gate.py` emits `same-vendor-trailer` and exits `1`; WHEN any non-merge commit not authored by Hari (`id=32069184`) lacks a `Claude` or `Antigravity` trailer (or the PR has 0 commits), THEN it emits `missing-tool-trailer` and exits `1`; merge commits (2+ parents) and untrailed Hari commits pass.
- **R13 (Codex code and security reviews):** WHEN `GITHUB_EVENT_NAME` is `merge_group` and `scripts/codex-review-gate.py` `check()` reports any failure (missing/incomplete code or security review on head, or blocking findings), THEN `plan-scope-gate.py` emits `codex-review-incomplete` and exits `1`; WHEN `GITHUB_EVENT_NAME` is `pull_request` and checks 1 to 11 pass, THEN `plan-scope-gate.py` prints `plan-scope-gate: info codex-review deferred to merge_group` and the `PASS` line and exits `0`.
- **R14 (Fail-closed API errors):** WHEN any GitHub REST/GraphQL request returns a non-expected status, malformed JSON, network error, or full 50th page, THEN `plan-scope-gate.py` emits `api-error` and exits `1`.
- **R15 (Gate routing, workflow wiring, and workflow hash pin):** WHEN `scripts/gate-route.py --gate G6` wraps `scripts/plan-scope-gate.py check` in `.github/workflows/dotnet-verification.yml`, THEN an out-of-plan edit to an admitted path fails `G6` (`exit 1`), routes to `G6 FAIL pr=<n> head=<h> reason=not-approved` on `merge_group` (and `G6 REPORT ROUTED-TO-HARI` on `pull_request`), and passes as `G6 APPROVED` only when Hari's newest non-comment review approves `<h>`; `WorkflowContractTests` and `RulePointerTests` in `scripts/tests/test_gate_route.py` enforce `G6` wiring, isolation (`python3 -I`), mutant `M13`, and rule pointers; and `infra/scripts/phase/tests/test_workflow.py` updates `BASE_WORKFLOWS['.github/workflows/dotnet-verification.yml']` (and the authorization comment directly above it) to the SHA-256 of the edited `.github/workflows/dotnet-verification.yml` while keeping every other workflow hash and `test_all_preexisting_workflows_unchanged` intact.
- **R16 (Gate table documentation):** WHEN PR 1 adds `G6` to `docs/agents/factory-merge-autonomy.md` "Merge autonomy" (gate table and Gate routing paragraph), THEN every `plan-scope-gate` rule pointer resolves to an existing section and `RulePointerTests` passes.

### Pull request 2 (`admit-gated-classes`)

- **R17 (Lockfiles moved from H2 to A1):** WHEN `docs/agents/factory-merge-autonomy.md` class table is updated, THEN `packages.lock.json` is removed from `H2`, `packages.lock.json` and `packages.*.lock.json` join `A1` (with `H4` remaining above `A1`), and `H2` keeps unanchored `Directory.Build.props`, `Directory.Build.targets`, and `Directory.Packages.props`.
- **R18 (Classes A1 to A4 admitted with gate citations):** WHEN `docs/agents/factory-merge-autonomy.md` is updated, THEN `A1` to `A4` are marked admitted, each gate `G1` through `G6` cites its commit SHA on `main` (including PR 1's merged commit SHA for `G6`) and its condition-3 test file, and the admission paragraph records the two human-only required-reviewer teams (<= 15 patterns each, excluding `haripraghash-bot`) and `G6` enforcement.
- **R19 (Plan approval and Standing Approval unblocked for A1 to A4):** WHEN `docs/agents/factory-control.md` "Plan approval" reserved item 2 removes the closed-list exclusion and updates condition 5 to read the multi-team required-reviewers patterns, THEN both Control-session plan approval and Standing Approval (which delegates its reservation check to `docs/agents/factory-control.md` "Plan approval") may approve non-reserved plans touching `A1` to `A4` on issues with Hari's active `ready-for-agent` authorization, while keeping `H1` to `H4` and `/scenarios/` reserved to Hari.
- **R20 (Merge rule updated for G6):** WHEN `docs/agents/merge-procedure.md` "Merge rule" bullets 3 and 4 are updated, THEN admitted-path merges require an approved plan under `docs/agents/factory.md` "Item lifecycle" step 3 on an authorized issue, passing `G6`, and cross-vendor Claude/Antigravity trailers, retiring the manual per-plan `## Approval` and manual control-session scope-match action.
- **R21 (Ruleset and Escalation docs):** WHEN `docs/agents/factory-implementation.md` "Ruleset" and "Escalation" are updated, THEN "Required reviewers" lists both human-only teams (`repo-owners` with 11 patterns and `<second-team>` with 6 patterns, both containing only `haripraghash` and excluding `haripraghash-bot`), states the closed list of agent-mergeable paths (`A1` to `A4`, active once live ruleset reads match), and "Escalation" reflects both teams and `G6`.
- **R22 (CODEOWNERS sync):** WHEN `.github/CODEOWNERS` is updated to E7, THEN it matches the exact union of both human-only teams' 17 patterns, with `/docs/operations/`, `/docs/networking/`, and `/CONTEXT.md` unowned and every `H1` to `H4` path owned by `@haripraghash`.
- **R23 (Cross-document consistency):** WHEN `docs/agents/factory.md` ("Modes of work"), `docs/adr/ADR-018.md` ("Consequences"), `.agents/skills/control-session/SKILL.md` ("Act or ask"), and `docs/operations/factory-overview/receipt.md` (line 90 and `## Amendments`) are updated, THEN no active governance statement claims the closed list is empty or requires the retired manual scope-match control action.
- **R24 (Startup read budgets):** WHEN PR 2 edits the four startup-counted files (`docs/agents/factory.md`, `docs/agents/factory-implementation.md`, `docs/agents/factory-control.md`, `.agents/skills/control-session/SKILL.md`), THEN `docs/engineering/startup-budgets.md` is updated to the exact values printed by `python3 -I scripts/startup-bytes.py measure --rev HEAD` and `python3 -I scripts/startup-bytes.py check --rev HEAD` exits `0`.
- **R25 (Documentation checks):** WHEN both PR 1 and PR 2 are checked with `npm run check:docs`, THEN zero new warnings are introduced (ASCII punctuation only, valid links and headings, valid ordered lists, `AGENTS.md` unchanged at <= 14085 bytes).

### Standing fixture rule (PR 1)

Modeled on [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2 (`plan-pr` Plan rule 2): when adding `G6` to `scripts/gate-route.py` and `.github/workflows/dotnet-verification.yml` causes an existing test fixture in `scripts/tests/test_gate_route.py` (`"unknown gate"` in `UsageTests.test_usage_errors`, `FIXES["usage"]`) or `infra/scripts/phase/tests/test_workflow.py` (`BASE_WORKFLOWS['.github/workflows/dotnet-verification.yml']`) to fail, the implementer does exactly one of:
- (a) changes the fixture input (`"G6"` -> `"G9"`) so it still exercises the unknown-gate rejection boundary with every assertion intact; or
- (b) where the expected literal matches the new planned contract (`FIXES["usage"]` string pin, or `BASE_WORKFLOWS['.github/workflows/dotnet-verification.yml']` SHA-256), updates the expected literal value to match the planned change.

Never remove a test case, loosen an assertion, or weaken a check. List every such fixture update in the PR implementation notes with the requirement that forces it (`R15`).

## 6. Invariants and safety rules

- **Hard safety rules 1 to 12:** No Azure credentials, no `terraform apply`/`destroy`, no changes to `.github/workflows/dotnet-verification.yml` triggers (`on:`), no `@codex` misuse, untrusted authors and Codex comments never qualify as authority or plan comments, and no external linked files/archives are downloaded or run.
- **Human-only preservation (`H1` to `H4`):** Verifier judgement source (`src/Parchwell.Verifier*/`), published results (`results/`), expected outcomes (`expected.yaml`), gate scripts (`scripts/`), governance rules (`AGENTS.md`, `CLAUDE.md`, `docs/agents/`, `docs/engineering/`, `docs/blueprint.md`, `docs/adr/`, `/.*/`), build-guard properties (`Directory.Build.props`, `Directory.Build.targets`, `Directory.Packages.props` at any depth), and persistent/identity/network infrastructure (`infra/persistent/`, `infra/ephemeral/identity*.tf`, `infra/ephemeral/network*.tf`) remain protected by human-only teams containing only `haripraghash` and excluding `haripraghash-bot`.
- **Single-source rules:** Gate `G6`'s specification lives once in `docs/agents/factory-merge-autonomy.md` "Merge autonomy"; `docs/agents/merge-procedure.md` and `docs/agents/factory-implementation.md` cite it rather than duplicating its check list.
- **Fail closed:** Every missing, unreadable, malformed, ambiguous, or truncated API or git input in `scripts/plan-scope-gate.py` returns exit `1` or `2` and routes to Hari's head-commit approval, never exit `0`.

## 7. Test map

Every requirement maps to named tests with concrete inputs and literal expected outcomes.

### Pull request 1 (`scripts/tests/test_plan_scope_gate.py` and `scripts/tests/test_gate_route.py`)

| Req | Named test | Inputs and boundaries | Literal expected outcome | Wrong implementation rejected |
|---|---|---|---|---|
| R1 | `test_skip_push_and_workflow_dispatch` | `GITHUB_EVENT_NAME=push` and `workflow_dispatch`, no `GH_TOKEN` | Exit `0`, stdout `["plan-scope-gate: skipped event=push"]` (and `workflow_dispatch`), 0 API calls | Running git/API checks on `push` or exiting `2` |
| R2 | `test_usage_errors` | Unset event, `issue_comment`, missing `GH_TOKEN`, missing `GITHUB_EVENT_PATH`, missing subcommand | Exit `2`, `rule usage:` + `fix usage:` + `plan-scope-gate: error: ...` | Exiting `0` or omitting rule pointers on bad env |
| R3 | `test_no_admitted_paths_passes_without_api` | Diff touching `src/Parchwell.LoadGen/A.cs`, `docs/operations/x.md`, `src/Parchwell.Verifier/Parchwell.Verifier.csproj`, `src/Parchwell.Verifier/packages.lock.json` | Exit `0`, `["plan-scope-gate: PASS no admitted gated paths changed"]`, 0 API calls | Checking `A1` before `H4` (misclassifying Verifier csproj/lockfile as `A1`) |
| R4 | `test_admitted_classes_and_invalid_path` | One fixture each for `A1` (`*.csproj`, `*.slnx`, `packages.lock.json`, `Packages.Linux-X64.Lock.JSON`), `A2`, `A3`, `A4` (`docs/networking/a.md`, `CONTEXT.md`); plus non-UTF-8/malformed path (`../x`) | Each `A1`..`A4` activates checks; malformed path exits `1` with `FAIL invalid-diff-path:` | Missing `packages.*.lock.json` case-insensitive match or skipping `CONTEXT.md` |
| R5 | `test_merge_group_binding_errors` | Merge commit with 1 parent; 2-parent commit whose head has 0 open PRs or 2 open PRs on `main` | Exit `1`, `FAIL binding-parents:` or `FAIL binding-pull-request:` | Accepting 1-parent commit or closed PR |
| R6 | `test_plan_link_parsing_rejections` | Missing `**Approved plan/specification:**` line, 2 such lines, 2 blob links, blob link without matching comment link, comment link to wrong issue | Exit `1`, `FAIL plan-link-missing:` | Accepting PR body without `**Approved plan/specification:**` or mismatched issue number |
| R7 | `test_issue_authorization_and_child_parents` | (a) Issue labeled `ready-for-agent` by Hari (`32069184`) -> pass; (b) labeled by bot (`303996504`) -> fail; (c) labeled then unlabeled by Hari -> fail; (d) label absent despite old event -> fail; (e) child issue with 2 parents: both authorized -> pass, 1 unauthorized -> fail, empty `Parent items:` -> fail; (f) PR number given as issue -> fail | Unauthorized cases exit `1`, `FAIL issue-not-authorized:` | Trusting `labels` alone without Hari `actor.id == 32069184` event check |
| R8 | `test_plan_not_current_rejections` | Untrusted plan comment (`NONE`), Codex plan comment (`199175422`), comment with wrong SHA, newer contract-grade plan comment for same path, 404 on `contents/<path>?ref=<sha>` | Exit `1`, `FAIL plan-not-current:` | Accepting stale superseded plan comment or untrusted author |
| R9 | `test_reading_list_validation` | 0 reading-list blocks, 2 blocks, invalid `base` SHA, 0 `change` entries, `change ../escape.cs` | Exit `1`, `FAIL plan-reading-list-invalid:` | Accepting plan with empty `change` list or path traversal |
| R10 | `test_approval_routes_hari_control_standing` | (a) Hari `## Approval` on `antigravity/1133-plan` -> pass (`approval=hari`); (b) `## Approval` with `Confirmation: thumbs-up required` without `+1` or with stale `+1` before `updated_at` -> fail; with Hari `+1` at/after `updated_at` -> pass; (c) Control-session `## Control action` + passing `claude/` check + `None` open questions -> pass (`approval=control-session`), including a control-session amendment of an earlier control-session-approved revision; (d) Standing Approval with passing `claude/` check quoting `standing approval` + `None` open questions (including after an earlier failing check) -> pass (`approval=standing`); (e) regular `plan-pr` passing check without `standing approval` and without `## Control action` -> fail; (f) Standing amendment (earlier passing check or earlier `## Control action` for a different SHA) or Control amendment after earlier Hari `## Approval` or earlier standing approval -> fail; (g) Standing/Control on non-qualified `antigravity/` branch -> fail; (h) Standing/Control with non-`None` open questions, `H4`/`H-unmatched` (`docs/threat-model.md`, `SECURITY.md`)/`scenarios/` in `allowed_paths`, `verdict` PR label, or failing newest `## Plan check` -> fail | Pass cases exit `0` with exact `approval=` label; fail cases exit `1`, `FAIL plan-not-approved:` | Allowing regular `plan-pr` check without `## Control action`, allowing post-approval standing amendment, or allowing `H-unmatched` (`docs/threat-model.md`, `SECURITY.md`) under Route B/C |
| R11 | `test_out_of_plan_scope_rejected_and_routed` | PR touches `tests/Parchwell.Verifier.Tests/PlannedTests.cs` (in `allowed_paths`) AND `tests/Parchwell.Verifier.Tests/UnplannedTests.cs` (not in `allowed_paths`); also test renamed admitted file where new path is unlisted; also test end-to-end through `scripts/gate-route.py --gate G6` on `merge_group` without Hari approval and then with Hari head approval | `plan-scope-gate` exits `1` with `FAIL out-of-plan-scope: tests/Parchwell.Verifier.Tests/UnplannedTests.cs (A3) not in approved plan reading-list`; via `gate-route` without Hari approval exits `1` with `gate-route: G6 FAIL pr=7 head=<h> reason=not-approved`; with Hari head approval exits `0` with `gate-route: G6 APPROVED pr=7 head=<h> review=11` | Checking only first changed file or allowing out-of-plan admitted path |
| R12 | `test_cross_vendor_trailers` | (a) Claude trailer -> pass; (b) Antigravity trailer -> pass; (c) Codex trailer on agent commit or Hari commit -> `FAIL same-vendor-trailer:`; (d) untrailed bot commit -> `FAIL missing-tool-trailer:`; (e) untrailed Hari commit (`author.id == 32069184`) -> pass; (f) 2-parent merge commit with no trailer -> pass; (g) 0 commits -> `FAIL missing-tool-trailer:` | Exact exit `0` or exit `1` with expected code | Skipping Codex trailer check on Hari commit or trusting `git` author name instead of GitHub `author.id` |
| R13 | `test_codex_review_enforce_vs_report` | Same PR with incomplete Codex code or security review: on `pull_request` -> exit `0` with `plan-scope-gate: info codex-review deferred to merge_group` and `PASS`; on `merge_group` -> exit `1` with `FAIL codex-review-incomplete:` naming Codex failure; on `merge_group` with completed clean Codex code + security reviews -> exit `0` with `PASS` | Exact stdout and exit codes | Failing `pull_request` on pending Codex review or skipping Codex check on `merge_group` |
| R14 | `test_api_errors_and_page_cap` | HTTP 500 on issue/events/comments/commits; malformed JSON; full 50th page of comments/events | Exit `1`, `FAIL api-error:` (never `0`) | Treating 50th full page as complete or swallowing HTTP 500 |
| R15, R16 | `SixthGateTests`, `RulePointerTests`, `WorkflowContractTests` (`scripts/tests/test_gate_route.py`) and `B10AbruptWorkflowTests.test_all_preexisting_workflows_unchanged` (`infra/scripts/phase/tests/test_workflow.py`) | `G6` enforce pass/fail/approved/exit-2, report pass/routed, `plan-scope-gate` in `RulePointerTests`, `G6` in `REQUIRED_GATES`, `test_plan_scope_gate.py` in `GATE_TEST_FILES`, mutant `M13` removing G6 step, `UsageTests` using `G9`, updated SHA-256 of `.github/workflows/dotnet-verification.yml` in `BASE_WORKFLOWS` | All tests pass; `M13` yields exactly 1 violation (`R4 dotnet-verification: --gate G6`); `test_all_preexisting_workflows_unchanged` passes on edited workflow | Removing G6 step from `.github/workflows/dotnet-verification.yml`, breaking rule pointers, or leaving stale workflow SHA-256 in `test_workflow.py` |

### Pull request 2 (`admit-gated-classes`)

| Req | Verification check | Inputs and boundaries | Literal expected outcome |
|---|---|---|---|
| R17, R18, R21, R22 | Pattern parity script check (`git check-ignore`) across all tracked files + synthetic paths (`src/Foo/Directory.Build.props`, `Directory.Build.targets`, `src/Parchwell.Verifier/Parchwell.Verifier.csproj`, `src/Parchwell.Verifier/packages.lock.json`, `src/Parchwell.LoadGen/packages.lock.json`, `tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json`, `docs/networking/hub-firewall.md`, `CONTEXT.md`) | Team 1 (11 patterns) + Team 2 (6 patterns) and `.github/CODEOWNERS` | Every `H1`..`H4` path (including nested `Directory.*` and `src/Parchwell.Verifier/*`) matched as human-only; every `A1`..`A4` path outside `H4` unmatched; Team 1 <= 15 patterns, Team 2 <= 15 patterns |
| R19, R20, R23 | Cross-reference grep + `RulePointerTests` | Grep for stale "closed list is empty" / "holds no path" / manual scope-match action across modified governance docs + `test_gate_route.py` | Zero stale assertions in modified active governance docs; `RulePointerTests` passes |
| R24 | `python3 -I scripts/startup-bytes.py check --rev HEAD` | Committed PR 2 head | Exit `0`, stdout `startup-bytes: PASS 15 cells` |
| R25 | `npm run check:docs` (and `wc -c AGENTS.md`) | PR 1 and PR 2 committed heads | Zero warnings in changed files; `AGENTS.md` unchanged (14083 <= 14085 bytes) |

## 8. Acceptance commands

Run locally on Linux (or on macOS via `./scripts/mac-checks.sh --python` where needed under `docs/agents/session-rules.md` rule 13, cited as a partial run; hosted `.NET verification` and `Lifecycle verification` are the final pre-merge gates).

### Pull request 1 (`plan-scope-gate`)

1. `python3 -I -m unittest discover -s scripts/tests -p test_plan_scope_gate.py -v`
   - Expected evidence: all R1 to R14 tests pass, including `test_out_of_plan_scope_rejected_and_routed` (Acceptance Criterion 4).
2. `python3 -I -m unittest discover -s scripts/tests -p test_gate_route.py -v`
   - Expected evidence: all tests pass including `SixthGateTests`, `RulePointerTests` (covering `plan-scope-gate`), and `WorkflowContractTests` (13 mutants rejected).
3. `python3 -I -m unittest discover -s scripts/tests -p test_docs_skip_gate.py -v && python3 -I -m unittest discover -s scripts/tests -p test_merge_group_reuse.py -v && python3 -I -m unittest discover -s scripts/tests -p test_run_mutation_tests.py -v && python3 -I -m unittest discover -s scripts/tests -p test_startup_bytes.py -v`
   - Expected evidence: all cross-platform standard-library workflow-contract and budget tests pass with zero regressions.
4. Linux-only and pinned-tool workflow-contract suites (`test_check_verifier_tests.py`, `test_mutation_gate_inputs.py`, `test_azure_trigger_gate.py`, `test_codex_review_gate.py`, `infra/scripts/phase/tests/test_workflow.py`): run on macOS via `./scripts/mac-checks.sh --python scripts/tests/test_check_verifier_tests.py scripts/tests/test_mutation_gate_inputs.py infra/scripts/phase/tests/test_workflow.py` (cited as a partial run under `docs/agents/session-rules.md` rule 13), and verified in full by the hosted `.NET verification` and `Lifecycle verification` checks.
5. `python3 -I scripts/startup-bytes.py check --rev HEAD`
   - Expected evidence: exit `0`, `startup-bytes: PASS 15 cells`.
6. `npm run check:docs` (where Node dev dependencies are installed, or in hosted `docs-advisory.yml`)
   - Expected evidence: 0 warnings in changed files.

### Pull request 2 (`admit-gated-classes`)

1. `python3 -I scripts/startup-bytes.py check --rev HEAD`
   - Expected evidence: exit `0`, `startup-bytes: PASS 15 cells`.
2. `python3 -I -m unittest discover -s scripts/tests -p test_gate_route.py -v && python3 -I -m unittest discover -s scripts/tests -p test_startup_bytes.py -v`
   - Expected evidence: all `RulePointerTests` and startup-budget tests pass.
3. Pattern verification script against Team 1 (11 patterns), Team 2 (6 patterns), and `.github/CODEOWNERS` on tracked and synthetic paths (per section 7).
   - Expected evidence: every `H1`..`H4` path matched; every `A1`..`A4` path outside `H4` unmatched; Team 1 has 11 <= 15 patterns, Team 2 has 6 <= 15 patterns.
4. `npm run check:docs` (where Node dev dependencies are installed, or in hosted `docs-advisory.yml`) and `wc -c AGENTS.md`.
   - Expected evidence: 0 warnings in changed files; `AGENTS.md` unchanged at 14083 bytes.

## 9. Deferred work

1. **Live GitHub organization team creation and `main-protection` ruleset update (Acceptance Criterion 1 completion):**
   - **Evidence:** Live reads on 2026-12-30 (`GET /orgs/collaborationwithothers/teams`, `GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/rules/branches/main`) confirm only one team (`repo-owners`, id `20044389`) and 15 patterns exist today; `haripraghash-bot` has `admin: false` and cannot edit organization teams or `main-protection` (`docs/agents/antigravity.md` "Identity").
   - **On verdict path and why deferral is permitted:** Required to complete issue #1133 Acceptance Criterion 1; cannot run before PR 2 merges because `docs/agents/factory-merge-autonomy.md` "Merge autonomy" requires Hari to merge the admission pull request and then edit the live ruleset to match, after which admission takes effect upon a live read.
   - **Responsible owner and stage:** Hari, immediately after merging PR 2 (`admit-gated-classes`), followed by a verification read by Hari or the control session.
   - **Prerequisites:** PR 1 (`plan-scope-gate`) merged and green on `main`; PR 2 (`admit-gated-classes`) merged by Hari; second team slug decided in Open question 1.
   - **Completion evidence:** Live REST reads of `GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/rules/branches/main`, `GET /orgs/collaborationwithothers/teams/repo-owners/members`, and `GET /orgs/collaborationwithothers/teams/<second-team>/members` recorded on issue #1133 showing both teams contain only `haripraghash` (`id: 32069184`), exclude `haripraghash-bot` (`id: 303996504`), and enforce the exact 11 + 6 patterns.
   - **Gate blocked:** Admission of classes `A1` through `A4` does not take effect until this live verification read succeeds.
2. **Optional / separate roadmap items (not on #1133 acceptance path):**
   - Qualifying Antigravity and Codex plan-check subagents for Control-session plan approval and Standing Approval (extending the qualified plan-branch prefixes in `scripts/plan-scope-gate.py` and `docs/agents/factory-control.md` condition 1): tracked separately by open issue #1132.
   - Updating `scripts/factory-baseline.py` historical classifier (`H2_BUILD_LOCK_BASENAMES`) after admission goes live: optional measurement follow-up outside #1133's acceptance criteria.

## 10. Deployment assumptions and live facts

### Live facts read on 2026-12-30

All reads were executed on fresh REST/git calls while idle (`haripraghash-bot`):

1. `GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/rules/branches/main` (2026-12-30): active ruleset `main-protection` (id `24907776`) enforces `deletion`, `non_fast_forward`, `pull_request` (`required_approving_review_count: 0`, `dismiss_stale_reviews_on_push: true`, 1 `required_reviewers` entry for Team `20044389` with 15 patterns, `require_code_owner_review: true`, `required_review_thread_resolution: true`), `required_status_checks` (`.NET verification`, `Lifecycle verification`, `Codex review gate`), and `merge_queue` (`MERGE`, `max_entries_to_merge: 1`).
2. `GET /orgs/collaborationwithothers/teams` (2026-12-30): returns 1 team (`repo-owners`, id `20044389`, privacy `closed`).
3. `GET /orgs/collaborationwithothers/teams/repo-owners/members` (2026-12-30): returns 1 member (`haripraghash`, id `32069184`, type `User`); excludes `haripraghash-bot` (`id: 303996504`).
4. Gate commits on `origin/main` (`902fa3eb5e2eb94b18f55feeb0bb46db940c1989`, read via `git log -n 1` on 2026-12-30):
   - `G1` (`scripts/codex-review-gate.py`): `a01793ee6d0b6e70fd9d4ce65631a4dd4fb98490` (2026-12-10; tests in `scripts/tests/test_codex_review_gate.py`).
   - `G2` (`scripts/check-verifier-tests.py`): `a01793ee6d0b6e70fd9d4ce65631a4dd4fb98490` (2026-12-10; tests in `scripts/tests/test_check_verifier_tests.py`).
   - `G3` (`scripts/mutation-gate-inputs.py`): `a01793ee6d0b6e70fd9d4ce65631a4dd4fb98490` (2026-12-10; tests in `scripts/tests/test_mutation_gate_inputs.py`).
   - `G4` (`scripts/build-file-gate.py`): `a01793ee6d0b6e70fd9d4ce65631a4dd4fb98490` (2026-12-10; tests in `scripts/tests/test_build_file_gate.py`).
   - `G5` (`scripts/check-tests.py`): `bfef601e5f4daae044cc209d4dc5cc8cfccb6253` (2026-12-25; tests in `scripts/tests/test_check_tests.py`).

### Deployment assumptions

- **D1 (GitHub `main-protection` two-team required reviewers and negation evaluation):** Assumes GitHub's live `main-protection` ruleset accepts two distinct team entries in `required_reviewers` (11 patterns on `repo-owners` and 6 patterns on `<second-team>`) and evaluates `!/docs/operations/`, `!/docs/networking/`, and `!/CONTEXT.md` within `repo-owners` in gitignore order so PRs touching only `A1` to `A4` require zero human reviews while PRs touching any `H1` to `H4` path require 1 human review. Basis: official GitHub Rulesets documentation (`search_web` against `docs.github.com` on 2026-12-30, idle) plus live `main-protection` already using `/docs/` + `!/docs/operations/` (read via fresh REST call on 2026-12-30, idle); not yet tested live with two teams or `!/CONTEXT.md`. Listed under Open questions for Hari (Q2) until Hari accepts D1 by name or verifies it after applying the ruleset.

## 11. Plan-check questions (a) to (f)

- **(a) Effort scaling with unknown runtime counts and caps:**
  - Every GitHub REST list endpoint in `scripts/plan-scope-gate.py` (`issues/{n}/events`, `issues/{n}/comments`, `issues/comments/{id}/reactions`, `pulls/{n}/commits`, `commits/{head}/pulls`) is capped at `50` pages of `100` items; a full 50th page fails closed with `api-error`.
  - Child-issue `Parent items:` resolution is capped at `20` parents; exceeding 20 fails closed with `issue-not-authorized`.
  - Qualified plan-branch lookup iterates the fixed qualified prefix list (`("claude/",)`, length 1 today).
  - Codex review verification delegates to `scripts/codex-review-gate.py`, which already caps all REST and GraphQL pagination at `50` pages (exhaustion action: `api-error`).
- **(b) Strictness or breadth vs binding authority:**
  - Matches Issue #1133's `Outcome` and `Acceptance criteria` without broadening: `G6` triggers only on admitted classes `A1` to `A4` (after `H1` to `H4` first-match precedence), keeps `H1` to `H4` human-only, keeps existing `claude/` plan-check isolation qualification intact (leaving multi-tool plan-check qualification to issue #1132), and checks every changed file in a PR touching an admitted path against the approved plan commit's `reading-list` `change` entries (matching AC 3 "matches the approved plan commit's allowed scope" and the contract-grade stop rule).
- **(c) External dependencies not on `main` or in the PR:**
  - PR 1 tests depend on nothing outside `main` and PR 1 (all GitHub API interactions are tested offline with in-memory fakes and temporary git repositories).
  - PR 2 depends on PR 1 having merged to `main` (so PR 2 cites PR 1's merged commit SHA on `main` for `G6`) and on Hari creating `<second-team>` and updating live `main-protection` post-merge (listed as deployment assumption D1 and Open questions Q1/Q2).
- **(d) Routes on `main` (`902fa3eb5e2eb94b18f55feeb0bb46db940c1989`):**
  1. `.github/workflows/dotnet-verification.yml` (lines 250-379, required check `.NET verification`): PR 1 adds `G6` right after `G5` (lines 278-281) and before `Download verification reports` (line 282), and adds `Test the plan scope gate` right after `Test the wider test gate` (lines 316-317) and before `Test the aggregate checker` (line 318). Runs unconditionally including on `docs_only=true` (`A4`) and reused merge-group runs.
  2. `scripts/tests/test_gate_route.py` (`UsageTests` lines 228-257, `RulePointerTests` lines 336-400, `WorkflowContractTests` lines 424-589): PR 1 updates `test_gate_route.py` (R15) so R1-R6, `RulePointerTests`, `SixthGateTests`, and mutant `M13` pass.
  3. `infra/scripts/phase/tests/test_workflow.py` (`B10AbruptWorkflowTests.BASE_WORKFLOWS` lines 1047-1060 and `test_all_preexisting_workflows_unchanged` lines 1185-1187, discovered via `infra/scripts/tests/test_phase_bridge.py` lines 1-9 in required check `Lifecycle verification` at `.github/workflows/dotnet-verification.yml` lines 440-445): PR 1 updates `BASE_WORKFLOWS['.github/workflows/dotnet-verification.yml']` and its authorization comment (R15) so `test_all_preexisting_workflows_unchanged` accepts PR 1's workflow edit.
  4. `scripts/tests/test_azure_trigger_gate.py` (`WiringTests` lines 491-505): requires `Check Azure workflow triggers` + `Test the Azure trigger gate` between `Check every test project passed` and `Test the verifier test gate`; untouched by PR 1.
  5. `scripts/tests/test_check_verifier_tests.py` (`ErrorAndWiringTests.test_t50_workflow_wiring` lines 670-685): requires `checkout < mutation < verifier_gate < check_every_test_project < Test the verifier test gate < Test the aggregate checker`; preserved by PR 1's placement.
  6. `scripts/tests/test_docs_skip_gate.py` (`DocsSkipGateTests.test_t14_workflow_contract_wiring` lines 251-311): checks job ordering, header before `jobs:`, `codex-review-gate` job unchanged, and step adjacency from `Test the gate routing` onward; preserved because PR 1's test step sits before `Test the aggregate checker`.
  7. `scripts/merge-group-reuse.py` (`REQUIRED_JOBS` lines 33-42) and `scripts/tests/test_merge_group_reuse.py` (workflow checks lines 600-698): no new job is added and `Test the docs skip gate` -> `Test the merge-group reuse decision` adjacency is untouched; passes.
  8. `scripts/tests/test_mutation_gate_inputs.py` (`WorkflowStepTests` lines 606-651) and `scripts/tests/test_run_mutation_tests.py` (lines 233-242) and `scripts/tests/test_codex_review_gate.py` (`WorkflowContractTests` lines 1287-1311): untouched steps/jobs; pass.
  9. `scripts/startup-bytes.py` (`run` lines 384-406, invoked at `.github/workflows/dotnet-verification.yml` lines 356-357): PR 1 touches no startup-counted file; PR 2 updates `docs/engineering/startup-budgets.md` to exact measured byte counts (R24).
  10. `infra/scripts/lifecycle/check-offline.sh` (`check_workflows` lines 76-126, `actionlint` lines 166-176, required check `Lifecycle verification`): checks `dotnet-verification.yml` triggers (unchanged), no Azure identity on PR/merge_group jobs (unchanged), and `actionlint` syntax (valid YAML/expressions).
  11. `scripts/docs-rules.mjs` (lines 1-129, `docs-advisory.yml` / `npm run check:docs`): `AGENTS.md` is untouched (14083 <= 14085 bytes); all new/edited prose uses ASCII punctuation, valid links/headings, and sequential ordered lists.
  12. `main-protection` live ruleset (id `24907776`): PR 1 and PR 2 touch `H2` paths and require Hari's merge; live post-merge ruleset acceptance is tracked as deployment assumption D1 and Deferred work item 1.
- **(e) Sources of every input to `G6` (`scripts/plan-scope-gate.py`):**
  - Diff paths and parent commits: read from local git objects (`GITHUB_SHA` / `merge-base`), independent of PR text.
  - Path classification (`H1`..`H4`, `H-unmatched`, `A1`..`A4`): fixed constants in `scripts/plan-scope-gate.py` (protected `H2` path).
  - PR body `**Approved plan/specification:**` line: read from the PR (untrusted pointer only), NEVER trusted as authority or scope! Every claim it points to is verified independently via GitHub API:
    - Issue authorization: read from GitHub issue events API (`actor.id == 32069184`, unforgeable by agents).
    - Current plan comment and commit SHA: read from trusted non-Codex comments on the issue and verified against GitHub `contents` and `commits` APIs at immutable `plan_sha`.
    - Allowed scope (`allowed_paths`): read from the ```` ```reading-list ```` block of the immutable approved plan file at `plan_sha` (not from the PR diff or PR body).
    - Plan approval: verified from trusted issue comments (`## Approval` / `## Control action` / newest `## Plan check`), Hari `+1` reactions where required, qualified `claude/<N>-plan` branch via GitHub `compare` API, and non-reserved path check on `allowed_paths`.
    - Cross-vendor trailers and Hari authorship: read from GitHub `/pulls/{n}/commits` API (`commit.message` and verified GitHub `author.id == 32069184`).
    - Codex code and security reviews: verified via `scripts/codex-review-gate.py` against `user.id == 199175422` (`Bot`) and GraphQL edit history.
  - Tests proving a crafted PR body cannot select a rule that accepts wrongly formed or out-of-plan data: `test_plan_link_parsing_rejections`, `test_issue_authorization_and_child_parents`, `test_plan_not_current_rejections`, `test_approval_routes_hari_control_standing`, and `test_out_of_plan_scope_rejected_and_routed`.
- **(f) Rule text moved out of startup files (`docs/agents/plan-check-moved-rules.md`):**
  - `none`. Checked against `docs/engineering/startup-budgets.md` at base commit `902fa3eb5e2eb94b18f55feeb0bb46db940c1989`: PR 1 modifies no file listed under any cell's `reads`; PR 2 modifies `docs/agents/factory.md`, `docs/agents/factory-implementation.md`, `docs/agents/factory-control.md`, and `.agents/skills/control-session/SKILL.md` in place and retires (rather than moving to a non-startup file) the closed-list plan-approval reservation and the manual control-session scope-match action superseded by `G6`.

## 12. Sources

- Repository files read at base commit `902fa3eb5e2eb94b18f55feeb0bb46db940c1989` (all listed in section 13).
- Issue #1133 body, label event `41296475294`, and comment `8235059378`.
- Live GitHub REST API reads on 2026-12-30: `GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/rules/branches/main`, `GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/rulesets`, `GET /orgs/collaborationwithothers/teams`, `GET /orgs/collaborationwithothers/teams/repo-owners/members`.
- Official GitHub Rulesets documentation on `required_reviewers`, `file_patterns`, and `!` negation order (`docs.github.com`, verified via `search_web` tool on 2026-12-30).

## 13. Reading list

```reading-list
base 902fa3eb5e2eb94b18f55feeb0bb46db940c1989
change scripts/plan-scope-gate.py
change scripts/tests/test_plan_scope_gate.py
change scripts/gate-route.py
change scripts/tests/test_gate_route.py
change .github/workflows/dotnet-verification.yml
change infra/scripts/phase/tests/test_workflow.py
change docs/agents/factory-merge-autonomy.md
change docs/agents/factory-implementation.md
change docs/agents/factory-control.md
change docs/agents/merge-procedure.md
change docs/agents/factory.md
change docs/adr/ADR-018.md
change .agents/skills/control-session/SKILL.md
change .github/CODEOWNERS
change docs/operations/factory-overview/receipt.md
change docs/engineering/startup-budgets.md
section AGENTS.md heading Merge rule
section CLAUDE.md lines 1-5
section docs/agents/antigravity.md heading Identity
section docs/agents/factory.md heading Modes of work
section docs/agents/factory.md heading Item lifecycle
section docs/agents/factory-planning.md heading Item lifecycle step 1: Plan and plan check
section docs/agents/factory-planning.md heading Contract-grade plans and plan-check subagents
section docs/agents/factory-merge-autonomy.md heading Merge autonomy
section docs/agents/factory-implementation.md heading Standing approval
section docs/agents/factory-implementation.md heading Escalation
section docs/agents/factory-implementation.md heading Ruleset
section docs/agents/factory-control.md heading Plan approval
section docs/agents/merge-procedure.md heading Merge rule
section docs/agents/session-rules.md heading Rules
section docs/agents/plan-check-moved-rules.md heading Question (f)
section docs/adr/ADR-018.md lines 20-28
section .agents/skills/control-session/SKILL.md heading Act or ask
section .github/CODEOWNERS lines 1-19
section .github/workflows/dotnet-verification.yml lines 250-379
section .github/workflows/dotnet-verification.yml lines 440-445
section infra/scripts/phase/tests/test_workflow.py lines 1047-1060
section infra/scripts/phase/tests/test_workflow.py symbol B10AbruptWorkflowTests.test_all_preexisting_workflows_unchanged
section infra/scripts/tests/test_phase_bridge.py lines 1-9
section docs/operations/factory-overview/receipt.md lines 85-95
section docs/operations/factory-overview/receipt.md heading Amendments
section docs/operations/factory-overview/generate-diagrams.py lines 1-15
section docs/engineering/startup-budgets.md lines 1-20
section scripts/gate-route.py lines 1-125
section scripts/gate-route.py symbol parse_arguments
section scripts/tests/test_gate_route.py symbol UsageTests
section scripts/tests/test_gate_route.py symbol RulePointerTests
section scripts/tests/test_gate_route.py symbol WorkflowContractTests
section scripts/codex-review-gate.py symbol check
section scripts/build-file-gate.py symbol kind_of
section scripts/build-file-allowlist.txt lines 1-4
section scripts/check-verifier-tests.py lines 1-30
section scripts/mutation-gate-inputs.py lines 1-30
section scripts/check-tests.py lines 1-30
section scripts/docs-skip-gate.py symbol classify_diff
section scripts/merge-group-reuse.py lines 33-42
section scripts/azure-trigger-gate.py lines 1-30
section scripts/plan-reading.py symbol parse_block
section scripts/startup-bytes.py symbol run
section scripts/factory-baseline.py symbol classify_protected_path
section scripts/docs-rules.mjs lines 1-129
section scripts/tests/test_azure_trigger_gate.py symbol WiringTests
section scripts/tests/test_check_verifier_tests.py symbol ErrorAndWiringTests.test_t50_workflow_wiring
section scripts/tests/test_docs_skip_gate.py symbol DocsSkipGateTests.test_t14_workflow_contract_wiring
section scripts/tests/test_merge_group_reuse.py lines 600-698
section scripts/tests/test_mutation_gate_inputs.py symbol WorkflowStepTests
section scripts/tests/test_run_mutation_tests.py lines 230-245
section scripts/tests/test_codex_review_gate.py symbol WorkflowContractTests
section scripts/tests/test_build_file_gate.py lines 1-30
section scripts/tests/test_check_tests.py lines 1-30
section scripts/tests/test_startup_bytes.py lines 1-30
section scripts/mac-checks.sh lines 1-20
section CONTEXT.md lines 1-4
section Directory.Build.props lines 1-5
section Directory.Packages.props lines 1-5
section README.md lines 1-5
section docs/blueprint.md lines 1-5
section docs/networking/hub-firewall.md lines 1-5
section skills-lock.json lines 1-5
section src/Parchwell.LoadGen/packages.lock.json lines 1-5
section src/Parchwell.Verifier/Parchwell.Verifier.csproj lines 1-5
section src/Parchwell.Verifier/packages.lock.json lines 1-5
section tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json lines 1-5
section infra/scripts/lifecycle/check-offline.sh lines 76-126
section infra/scripts/lifecycle/check-offline.sh lines 166-176
```

## 14. Open questions for Hari

1. **Second human-only required-reviewer team slug:** Live reads on 2026-12-30 confirm only `repo-owners` exists today (`haripraghash` only). What slug should PR 2 record in `docs/agents/factory-implementation.md` "Ruleset" for the second human-only GitHub team (recommended: `repo-owners-gates`, containing only `haripraghash` and excluding `haripraghash-bot`, protecting the 6 publication, Azure persistent/identity/network, and verifier-source patterns while `repo-owners` protects the 11 docs, governance, scripts, and build-guard patterns)?
2. **Deployment assumption D1:** Do you accept deployment assumption D1 by name (that GitHub `main-protection` accepts two required-reviewer team entries with 11 + 6 patterns and evaluates `!/docs/operations/`, `!/docs/networking/`, and `!/CONTEXT.md` on `repo-owners` in gitignore order, verified by live REST reads after you apply the ruleset post-merge), or do you want a throwaway verification PR after the live ruleset edit?

## 15. Stop rule

The implementer stops and hands off under `AGENTS.md` GOVERNANCE "Handoffs" whenever implementation requires changing an external contract (section 3), an enforced check (section 4), a requirement (section 5), or the allowed file scope (section 2). Pull request 1 (`plan-scope-gate`) does not depend on Open questions 1 or 2; pull request 2 (`admit-gated-classes`) must not open until pull request 1 has merged to `main` and Hari's recorded decision or approval answers Open questions 1 and 2.
