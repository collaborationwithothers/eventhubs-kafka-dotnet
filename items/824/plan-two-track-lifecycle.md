# two-track-lifecycle contract-grade plan

This plan defines a two-track factory lifecycle for issue `#824`, separating routine, unprotected runbook changes (Fast Track) from high-stakes Azure, scenario, harness, test, and governance work (Full Track) with a deterministic CI gate (`G5`). It splits delivery into two ordered pull requests so `G5` is enforced and verified on `main` before governance documents enable Fast Track. Because `#824` and its addendum are unapproved proposals with six open policy choices (`OQ1` to `OQ6`), implementation waits for Hari's decisions on `OQ1` to `OQ6`, his `## Approval`, and `ready-for-agent`.

- Issue: `#824` (`Proposal: split factory work into a Fast Track for routine PRs and a Full Track for high-stakes items`)
- Short name: `two-track-lifecycle`
- Revision: `2`
- Base commit: `8083b6a2501e629604b3f7072d646365dc1c9d93`
- Split: 2 ordered pull requests (`PR 1: track-classifier-gate`, `PR 2: two-track-governance`)

## 1. Goal and authority

**Goal.** Reduce multi-session planning and cold-review ceremony on routine unprotected work by introducing a two-track lifecycle in `docs/agents/factory.md`, backed by a deterministic diff-time CI classifier and routed gate `G5` (`scripts/track-gate.py` through `scripts/gate-route.py` in `.NET verification`), while keeping all protected paths, source code, scenarios, infrastructure, charts, tests, and Azure runs on the Full Track.

**Authorities in creation order** (`docs/agents/factory.md` "Item lifecycle" step 3):

1. `#824` issue body (author `haripraghash-bot`, `user.id` `303996504`, `user.type` `User`, `author_association` `MEMBER`, created `2026-12-07T13:30:41Z`, `updated_at` `2026-12-08T22:05:43Z`). Carries explicit authority notice: "This is a proposal only. It authorizes no branch, code edit, or governance change until Hari approves it." Proposes defining a Fast Track for routine, low-risk work, reserving Full Contract-Grade Track for high-stakes work, and adding explicit Fast Track vs Full Track triage criteria. Note on line references in the issue body: it cited pre-`#819`/`#822` lines `docs/agents/factory-implementation.md:49,52`; on base `8083b6a2501e629604b3f7072d646365dc1c9d93`, `Required reviewers` is `docs/agents/factory-implementation.md:33` and `Required status checks` is `docs/agents/factory-implementation.md:36`.

**Non-authority context read in catch-up** (`docs/agents/factory.md` "Authority reads"):

- Comment `7532732892` (author `haripraghash-bot`, `MEMBER`, created `2026-12-08T22:05:43Z`, heading `## Proposal addendum: merge-history data, classifier design constraints, and open risk trade-off`). Selected by planning catch-up as the newest comment not headed `## Decision`, `## Approval`, plan, or plan check; carries explicit notice that it authorizes no branch, code edit, or governance change until Hari approves it. Supplies merge-history measurements, three classifier design constraints (reuse `docs/agents/factory-merge-autonomy.md`, separate issue-time triage from diff-time CI backstop, exclude non-deterministic triggers), Full Track floor additions (`src/`, `scenarios/`, `infra/`, `charts/`, `parchwell-scenarios` runs, and all of `tests/` pending `#841`), and the open risk trade-off on small protected pull requests.

**Decision log and label state:**

- `python3 scripts/decision-log.py --issue 824` (exited 0, `Read 1 comments`, `No decision or approval comments.`).
- `gh api 'repos/collaborationwithothers/eventhubs-kafka-dotnet/issues/824/events?per_page=100&page=1'` (read 2026-12-08): returned `[]` (no `ready-for-agent` label event).
- There is no approved item plan and no parent issue.

**Baseline repository measurements at `8083b6a2501e629604b3f7072d646365dc1c9d93`** (computed by script on `2026-12-08`):

- Across `1,535` tracked files: `689` match the 15 `Required reviewers` patterns (`docs/agents/factory-implementation.md:33`, verified live in ruleset `24907776`) and `846` do not. Under the `H1`-`H4` and `A1`-`A4` path classes of `docs/agents/factory-merge-autonomy.md:28-35`, `702` tracked files match (`689` plus `13` `packages*.lock.json` files under `src/` and non-verifier `tests/`, which `docs/agents/factory-merge-autonomy.md:29` classifies as `H2` while noting the live ruleset currently protects only root `Directory.*.props` and `Parchwell.Verifier*/packages.lock.json`).
- Of the `846` files outside the 15 ruleset patterns: `39` are ordinary `.md` runbooks under `docs/operations/` outside `evidence/`, `workflows/`, and `phantom-spike/` (excluding `factory-overview/*.svg`, `generate-diagrams.py`, and `*-runtime-limits.json`, which sit in the `29` non-runbook files under `docs/operations/`); the remaining files outside the 15 ruleset patterns are in `src/` (`202` total: `194` `F-src` plus `8` `H2` lock files), `tests/` non-verifier (`275` total: `270` `F-tests-*` plus `5` `H2` lock files), `infra/` (`91`), `scenarios/` (`31`), `charts/` (`25`), `items/` (`145`), and `9` root config/pin files (`.editorconfig`, `.gitattributes`, `.gitignore`, `.remarkrc.mjs`, `.terraform-version`, `.tflint.hcl`, `global.json`, `package.json`, `package-lock.json`).
- Across all `55` first-parent merges present in this `203`-commit shallow clone: `48/55` (`87.3%`) touched at least one of the 15 ruleset patterns; `7/55` (`12.7%`) touched only unprotected paths (`1` runbook-only PR `#805` in `docs/operations/factory-braintrust.md`, `2` LoadGen test PRs `#804` and `#813`, `4` `infra/scripts/phase/` PRs `#758`, `#763`, `#769`, `#783`); `14/55` (`25.5%`) changed `<= 2` files (`11` touching protected patterns). Comment `7532732892` also records wider counts on `428f902` (`100` merges: `89` protected, `3` runbook-only, `8` unprotected harness/test, `25` with `<= 2` files) and on `8083b6a` (`82` merges: `74` protected, `2` runbook-only, `2` LoadGen tests, `4` `infra/scripts/phase/`, `22` with `<= 2` files of which `18` protected).

**Approval route.** Reserved to Hari under `docs/agents/factory-control.md` "Plan approval" reserved items 1 (no `ready-for-agent` event by `haripraghash`), 2 (changed files match `/scripts/`, `/.*/`, and `/docs/` in `docs/agents/factory-implementation.md:33` and class `H2` in `docs/agents/factory-merge-autonomy.md:29`, with no class `A1`-`A4` path), and 8 (exempts Fast Track pull requests from `plan-pr`/`plan-check` and under baseline `OQ2` Option 2A from `repo-review` cold review), and under `docs/agents/antigravity.md` "Plan check" (Antigravity plan-check subagents require Hari's `## Approval`). Both pull requests touch Hari-only paths (`/.*/`, `/scripts/`, `/docs/`), so Hari approves the plan, applies `ready-for-agent` (with tool assignment comment per `AGENTS.md` "Implementer and reviewer"), and merges both pull requests. No new ADR is created because factory workflow rules live in `docs/agents/factory*.md` (consistent with `#691`, `#696`, `#737`, `#800`, `#818`, `#822`).

**Downstream prerequisites (`docs/agents/factory.md` "Outcome responsibility"):**

- PR 1 (`track-classifier-gate`) MUST merge to `main` before PR 2 (`two-track-governance`) opens or merges, so gate `G5` is enforced, independent, and shown on `main` (`docs/agents/factory-merge-autonomy.md:9-13`) before governance enables Fast Track.
- Extending deterministic test-weakening detection (`G2`) to all of `tests/` (`#841`) is NOT a premerge prerequisite under baseline `OQ3` Option 3A because Option 3A keeps all of `tests/` in Full Track. If Hari selects `OQ3` Option 3B, he accepts hosted Codex review as the sole weakening check on non-verifier `tests/` until `#841` lands.
- No live Azure run or Azure spend is part of this plan.

## 2. Split by scope and size estimates

Two ordered, independently reviewable and green-merging pull requests (`docs/agents/factory.md` "Item lifecycle" step 3 "Split by scope"):

### PR 1: `track-classifier-gate`

Adds the deterministic diff-time classifier and CI gate `G5` (`scripts/track-gate.py`), adds `G5` to `scripts/gate-route.py`, wires `G5` and its unit tests into `.github/workflows/dotnet-verification.yml`, adds `scripts/tests/test_track_gate.py`, updates `scripts/tests/test_gate_route.py` and `infra/scripts/phase/tests/test_workflow.py`, and records `G5` in `docs/agents/factory-merge-autonomy.md`. Merges green on its own because missing `**Track:**` lines in existing pull request descriptions default safely to `Full Track` under baseline `OQ4` Option 4A.

**Files allowed to change in PR 1 (7 files):**

1. `scripts/track-gate.py` (new): deterministic classifier and `G5` pull-request/merge-group check.
2. `scripts/tests/test_track_gate.py` (new): Python 3.12 standard-library-only (no `yaml`, using string/regex workflow assertions as in `scripts/tests/test_gate_route.py:5-6`, because `Test the track gate` runs before `Install pinned offline tools`) offline unit and workflow-contract tests for `scripts/track-gate.py`.
3. `scripts/gate-route.py` (lines 4, 8, 76, 208): add `G5` to `GATES`, usage text, and header comment.
4. `scripts/tests/test_gate_route.py`: line 211 (change unknown-gate fixture `"G5"` to `"G6"`), lines 277-288 (`GATE_TEST_FILES` adds `"test_track_gate.py"`, `REQUIRED_GATES` adds `("dotnet-verification", "--gate G5 ")`), add `G5` routing unit tests, and add workflow mutants `M12` and `M13` updating line 401 (`len(mutants)` from `11` to `13`).
5. `.github/workflows/dotnet-verification.yml`: in job `dotnet-verification` only, insert step `Check track classification against main` immediately after line 265 (`Check verifier tests against main`) and before line 266 (`Download verification reports`), and insert step `Test the track gate` immediately after line 309 (`Test the docs skip gate`) and before line 310 (`Install pinned offline tools`). Change no triggers, permissions, concurrency, or other jobs.
6. `infra/scripts/phase/tests/test_workflow.py`: line 865 provenance comment (append `, and the track gate of issue #824`) and line 870 (`BASE_WORKFLOWS['.github/workflows/dotnet-verification.yml']` SHA-256 updated to match the exact new bytes of `.github/workflows/dotnet-verification.yml`).
7. `docs/agents/factory-merge-autonomy.md`: insert `G5 Track classification` row in the gates table after line 20 (`G4 Build files`), and update line 22 (`Each of G2, G3 and G4` -> `Each of G2, G3, G4 and G5`).

**Must not change in PR 1:** `AGENTS.md`, `CLAUDE.md`, `docs/agents/factory.md`, `docs/agents/factory-planning.md`, `docs/agents/factory-implementation.md`, `docs/agents/factory-control.md`, `docs/agents/pull-requests.md`, `docs/agents/merge-procedure.md`, `docs/agents/antigravity.md`, `docs/agents/history.md`, `.agents/skills/`, `.claude/`, `.codex/`, `.github/pull_request_template.md`, `.github/CODEOWNERS`, any other file under `.github/workflows/`, `docs/blueprint.md`, `docs/adr/`, `src/`, `tests/`, `scenarios/`, `results/`, `infra/persistent/`, `infra/ephemeral/`, `infra/cluster/`, `charts/`, `items/`.

### PR 2: `two-track-governance`

Depends on PR 1 merged to `main`. States the Two-track lifecycle rule once in `docs/agents/factory.md`, cites it from `docs/agents/factory-planning.md`, `docs/agents/factory-implementation.md`, `docs/agents/pull-requests.md`, `.agents/skills/implement-plan/SKILL.md`, and `.agents/skills/plan-pr/SKILL.md`, adds `**Track:** <Fast Track | Full Track>` to `.github/pull_request_template.md`, and updates `scripts/tests/timeline.test.mjs`.

**Files allowed to change in PR 2 (8 files):**

1. `docs/agents/factory.md`: line 26 (`Hari's touchpoints per item` row), line 122 (`Item lifecycle` step 3), and insert `## Two-track lifecycle` before line 138 (`## Plan template`).
2. `docs/agents/factory-planning.md`: line 7 (`1. **Plan.**`) and line 13 (`## Contract-grade plans and plan-check subagents`).
3. `docs/agents/factory-implementation.md`: line 7 (`## Standing approval`) and line 15 (`## Escalation` item 1).
4. `docs/agents/pull-requests.md`: line 19 (rule 7), line 20 (rule 8, under baseline `OQ2` Option 2A; omitted if Hari picks Option 2B), and line 42 (rule 10).
5. `.agents/skills/implement-plan/SKILL.md`: line 18 (step 1) and line 19 (step 2). `.claude/skills/implement-plan` is a symlink (`../../.agents/skills/implement-plan`, verified via `ls -l .claude/skills/`) and is not edited separately.
6. `.agents/skills/plan-pr/SKILL.md`: line 18 (step 1). `.claude/skills/plan-pr` is a symlink (`../../.agents/skills/plan-pr`) and is not edited separately.
7. `.github/pull_request_template.md`: insert `**Track:** <Fast Track | Full Track>` immediately before line 3 (`**Approved plan/specification:**`).
8. `scripts/tests/timeline.test.mjs`: lines 702-703 (`test("template_line")`).

**Must not change in PR 2:** `AGENTS.md` (must remain `19,671` bytes, under the `20,480`-byte cap in `scripts/docs-rules.mjs:7`), `CLAUDE.md`, `docs/agents/antigravity.md`, `docs/agents/factory-control.md`, `docs/agents/factory-merge-autonomy.md`, `docs/agents/merge-procedure.md`, `docs/agents/history.md`, `.agents/skills/control-session/SKILL.md`, `.agents/skills/plan-check/SKILL.md`, `.agents/skills/repo-review/SKILL.md`, `.github/CODEOWNERS`, `.github/workflows/`, `scripts/` (other than `scripts/tests/timeline.test.mjs`), `docs/blueprint.md`, `docs/adr/`, `src/`, `tests/`, `scenarios/`, `results/`, `infra/`, `charts/`, `items/`.

**Size estimates (`plan-pr` rule 4; `AGENTS.md` hard safety rule 11):**

- **PR 1 (`track-classifier-gate`) estimate (2026-12-08, basis: exact script-computed diffs for 4 modified files, line inspection of `scripts/tests/test_gate_route.py`, and existing 208-to-414-line gate/test scripts `scripts/docs-skip-gate.py`, `scripts/gate-route.py`, `scripts/tests/test_docs_skip_gate.py`, `scripts/tests/test_gate_route.py`):**
  - `7` files (`2` new, `5` modified): modified files exact `+23 -7` (`scripts/gate-route.py` `+4 -4`, `.github/workflows/dotnet-verification.yml` `+15 -0`, `infra/scripts/phase/tests/test_workflow.py` `+2 -2`, `docs/agents/factory-merge-autonomy.md` `+2 -1`) plus estimated `+22 -2` in `scripts/tests/test_gate_route.py` = `~45` added / `~9` deleted across modified files; new files `~260` lines (`scripts/track-gate.py`) and `~320` lines (`scripts/tests/test_track_gate.py`); total estimate `~625` added / `~9` deleted lines.
- **PR 2 (`two-track-governance`) estimate (2026-12-08, basis: exact script-computed diff of the pinned Section 4 contracts against `8083b6a2501e629604b3f7072d646365dc1c9d93`):**
  - `8` files (`0` new, `8` modified): `+25 -14` lines (`docs/agents/factory.md` `+11 -2`, `docs/agents/factory-planning.md` `+2 -2`, `docs/agents/factory-implementation.md` `+2 -2`, `docs/agents/pull-requests.md` `+3 -3`, `.agents/skills/implement-plan/SKILL.md` `+2 -2`, `.agents/skills/plan-pr/SKILL.md` `+1 -1`, `.github/pull_request_template.md` `+1 -0`, `scripts/tests/timeline.test.mjs` `+3 -2`).

## 3. External contracts: PR 1 (`track-classifier-gate`)

Every identifier, output line, exit code, classification class, YAML block, and documentation line below is pinned verbatim.

### 3.1 `scripts/track-gate.py` CLI, git isolation, and REST transport

- Standard library only (`argparse`, `fnmatch`, `http.client`, `json`, `os`, `re`, `subprocess`, `sys`, `urllib.error`, `urllib.request`). Never reads working-tree files, never runs repository code, and writes nothing to GitHub.
- CLI modes:
  - `python3 -I scripts/track-gate.py classify --base <rev> --head <rev>`
  - `python3 -I scripts/track-gate.py classify --merge-group --head <rev>`
  - `python3 -I scripts/track-gate.py check --pull-request --base <rev> --head <rev>`
  - `python3 -I scripts/track-gate.py check --merge-group --head <rev>`
- Every line printed starts with `"track-gate: "`.
- Exit codes:
  - `0`: `classify` completed, or `check` passed.
  - `1`: `check` rejected (`track-ambiguous`, `track-invalid`, `fast-track-verdict-label`, or `fast-track-disallowed-path`).
  - `2`: error (`usage`, `git-failed`, `missing-base`, `binding-parents`, `binding-pull-request`, `head-mismatch`, `api-error`).
- Error line format (on stdout or stderr, exact prefix): `track-gate: ERROR <code>: <detail>`.
- Git command isolation environment: `GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL=/dev/null`, `GIT_ATTR_NOSYSTEM=1`, `GIT_LITERAL_PATHSPECS=1` (matching `scripts/build-file-gate.py:49` and `scripts/mutation-gate-inputs.py:96-98`).
- Revision resolution and diff range:
  - Reject any `<rev>` starting with `"-"` or empty with `missing-base` (exit 2). Resolve `<rev>` via `git rev-parse --verify --quiet --end-of-options <rev>^{commit}`, requiring lowercase 40-hex or 64-hex SHA, else `missing-base` (exit 2).
  - For `--base <rev> --head <rev>`: compute `M = git merge-base <base_sha> <head_sha>` (else `git-failed`, exit 2). Diff range is `M..head_sha`.
  - For `--merge-group --head <rev>`: inspect `git rev-list --parents -n 1 <head_sha>`; require exactly 3 SHAs (`head_sha`, `p0`, `p1`), else `binding-parents` (exit 2). Diff range is `p0..head_sha`, and PR head is `pr_head = p1`.
  - Changed entries are read exclusively via `git -c core.quotePath=false diff --raw --no-renames --no-ext-diff -z <M> <H>` (matching `scripts/docs-skip-gate.py:142`). Nonzero exit or malformed raw records raise `git-failed` (exit 2).
- PR binding and REST fetch (only in `check`):
  - Required environment variables:
    - `--pull-request`: `GITHUB_EVENT_PATH`, `GITHUB_REPOSITORY`, `GH_TOKEN`.
    - `--merge-group`: `GITHUB_REPOSITORY`, `GH_TOKEN`.
    - Missing/empty env var -> `usage` (exit 2).
  - HTTP helper: `urllib.request.urlopen(request, timeout=30)` against `GITHUB_API_URL` (default `https://api.github.com`) with headers `Authorization: Bearer <GH_TOKEN>`, `Accept: application/vnd.github+json`, `X-GitHub-Api-Version: 2022-11-28`, `User-Agent: parchwell-track-gate`. Any HTTP status other than `200`, network/timeout/OS error, or non-JSON / wrong-type body raises `api-error` (exit 2).
  - For `--pull-request`: read `GITHUB_EVENT_PATH` JSON; require `pull_request.number` (positive `int`, not `bool`) and `pull_request.head.sha` (40-hex lowercase), else `usage` (exit 2). Require `pull_request.head.sha == head_sha`, else `head-mismatch` (exit 2). Then fetch live PR `GET /repos/{GITHUB_REPOSITORY}/pulls/{number}`.
  - For `--merge-group`: fetch `GET /repos/{GITHUB_REPOSITORY}/commits/{pr_head}/pulls?per_page=100`; filter for dicts where `state == "open"`, `head.sha == pr_head`, and `base.ref == "main"`; require exactly 1 match with positive `int` (not `bool`) `number`, else `binding-pull-request` (exit 2). Then fetch live PR `GET /repos/{GITHUB_REPOSITORY}/pulls/{number}`.
  - Live PR validation: require response is `dict`, `body` is `str` or `None`, `labels` is `list` of `dict` each with `str` `"name"`, else `api-error` (exit 2).

### 3.2 Deterministic path classification rules (`scripts/track-gate.py`)

For an empty raw diff (`raw == b""`), return disqualifier `("<empty>", "F-empty-diff")` and `required="full-track"`.

For each raw entry `(old_mode, new_mode, status, raw_path)`:

1. Decode `raw_path` as strict UTF-8; validate `path` is nonempty, does not start or end with `"/"`, has no `"\\"`, no `"//"`, no `"."` or `".."` segment, and no control character (`ord(c) < 0x20` or `ord(c) == 0x7f`). Failure yields class `"F-invalid"`.
2. Validate file modes and status: require `old_mode in ("000000", "100644", "100755")`, `new_mode in ("000000", "100644")`, and `status in ("A", "M", "D")`. Anything else (symlinks `120000`, submodules `160000`, executable new/modified files `100755`, type-changes `T`, unexpected statuses) yields class `"F-non-regular-mode"`.
3. Otherwise classify `path` (`parts = path.split("/")`, `basename = parts[-1]`, `basename_lower = basename.lower()`) in strict first-match order:
   1. `H1`: `parts[0] == "results"`, OR `basename == "expected.yaml"`, OR `path == "README.md"`, OR (`len(parts) >= 2` and `parts[0] == "docs"` and `parts[1] in ("traces", "research")`).
   2. `H2`: `path in ("AGENTS.md", "CLAUDE.md", "skills-lock.json")`, OR (`len(parts) >= 2` and `parts[0] == "docs"` and `parts[1] in ("agents", "engineering", "adr")`), OR `path == "docs/blueprint.md"`, OR (`len(parts) >= 2` and `parts[0].startswith(".")`), OR `parts[0] == "scripts"`, OR `basename in ("Directory.Build.props", "Directory.Build.targets", "Directory.Packages.props")`, OR (`len(parts) == 1` and `fnmatchcase(basename, "Directory.*.props")`), OR `basename_lower == "packages.lock.json"` OR `fnmatchcase(basename_lower, "packages.*.lock.json")`.
   3. `H3`: (`len(parts) >= 2` and `parts[0] == "infra"` and `parts[1] == "persistent"`), OR (`len(parts) == 3` and `parts[0] == "infra"` and `parts[1] == "ephemeral"` and (`fnmatchcase(basename, "identity*.tf")` or `fnmatchcase(basename, "network*.tf")`)).
   4. `H4`: `len(parts) >= 3` and `parts[0] == "src"` and `parts[1].startswith("Parchwell.Verifier")`.
   5. `A1`: `fnmatchcase(basename_lower, "*.csproj")` or `fnmatchcase(basename_lower, "*.sln*")`.
   6. `A2`: `len(parts) >= 4` and `parts[0] == "tests"` and `parts[1] == "Parchwell.Verifier.Tests"` and `parts[2] == "Mutation"`.
   7. `A3`: `len(parts) >= 3` and `parts[0] == "tests"` and `parts[1].startswith("Parchwell.Verifier")`.
   8. `A4`: (`len(parts) >= 2` and `parts[0] == "docs"` and `parts[1] == "networking"`) OR `path == "CONTEXT.md"`.
   9. `H-other`: `any(seg.startswith("Parchwell.Verifier") for seg in parts[:-1])`, OR (`len(parts) == 1` and `basename.endswith(".md")`), OR (`len(parts) >= 2` and `parts[0] == "docs"` and `parts[1] != "operations"`).
   10. `F-src`: `parts[0] == "src"`.
   11. `F-scenarios`: `parts[0] == "scenarios"`.
   12. `F-infra`: `parts[0] == "infra"`.
   13. `F-charts`: `parts[0] == "charts"`.
   14. `F-config`: `len(parts) == 1` OR `any(seg.startswith(".") for seg in parts)`.
   15. `F-tests-arch`: `len(parts) >= 2` and `parts[0] == "tests"` and `parts[1] in ("Parchwell.ArchitectureTests", "terraform", "fixtures", "verification-fixtures")`.
   16. `F-tests-non-verifier`: `parts[0] == "tests"` (baseline `OQ3` Option 3A -> Full Track).
   17. `F-ops-non-runbook`: `len(parts) >= 3` and `parts[0] == "docs"` and `parts[1] == "operations"` and (`parts[2] in ("evidence", "workflows", "phantom-spike")` or `not basename.endswith(".md")`).
   18. `FT-runbook`: `len(parts) >= 3` and `parts[0] == "docs"` and `parts[1] == "operations"` and `parts[2] not in ("evidence", "workflows", "phantom-spike")` and `basename.endswith(".md")`.
   19. `F-unknown`: any other path (including `items/` on `main`).

- `FAST_TRACK_CLASSES = frozenset(("FT-runbook",))`.
- Required track is `"fast-track"` if and only if at least 1 entry was inspected and every entry classified in `FAST_TRACK_CLASSES`; otherwise `"full-track"`, with `disqualifiers` sorted by `(path, cls)` containing every entry whose class is not in `FAST_TRACK_CLASSES` (or `[("<empty>", "F-empty-diff")]` for an empty diff).
- `classify` prints one line per disqualifier: `track-gate: DISQUALIFIER <cls> <path>`, followed by:
  `track-gate: CLASSIFY required=<fast-track|full-track> files=<n> disqualifiers=<k>` (exit `0`).

### 3.3 PR `**Track:**` declaration parsing and `check` outputs

- Normalize `body or ""` (`\r\n` -> `\n`, `\r` -> `\n`). Iterate lines in order; stop scanning at the first line whose stripped text starts with `<details>` (so lines inside the collapsed self-review record never count as a top-level declaration).
- Match lines against regex `^\*\*Track:\*\*(.*)$`.
- `0` matches: `declared = "full-track-default"` (baseline `OQ4` Option 4A; passes exit 0).
- `> 1` matches: failure reason `"track-ambiguous"` (exit 1).
- `1` match with `val = match.group(1).strip()`:
  - `val == "Fast Track"` -> `declared = "fast-track"`
  - `val == "Full Track"` -> `declared = "full-track"`
  - Anything else (including `""` and `"<Fast Track | Full Track>"`) -> failure reason `"track-invalid"` (exit 1).
- When `declared == "fast-track"`:
  - If any label has `label["name"].lower() == "verdict"`: add failure reason `"fast-track-verdict-label"`.
  - If `required == "full-track"`: add failure reason `"fast-track-disallowed-path"` and emit one line per disqualifier in sorted `(path, cls)` order: `track-gate: FAIL fast-track-disallowed-path <cls> <path>`.
- Ordered reason names (`FAILURE_ORDER`):
  `("track-ambiguous", "track-invalid", "fast-track-verdict-label", "fast-track-disallowed-path")`
- If any failure reason was recorded (note: `track-ambiguous` and `track-invalid` end track enforcement before Fast Track checks):
  - Print `track-gate: FAIL <reason> <detail>` for `track-ambiguous`, `track-invalid`, or `fast-track-verdict-label` (plus each `fast-track-disallowed-path` line above).
  - Final line: `track-gate: FAIL declared=<declared_or_invalid> required=<required> findings=<count> reasons=<comma-joined-ordered-reasons>`, exit `1`.
- Otherwise print `track-gate: PASS declared=<declared> required=<required> files=<n>`, exit `0`.

### 3.4 `scripts/gate-route.py` exact edits

- Line 4: replace `A merge-autonomy gate (G2, G3 or G4 of docs/agents/factory-implementation.md` with `A merge-autonomy gate (G2, G3, G4 or G5 of docs/agents/factory-merge-autonomy.md`.
- Line 8: replace `--gate <G2|G3|G4>` with `--gate <G2|G3|G4|G5>`.
- Line 76: replace `GATES = ("G2", "G3", "G4")` with `GATES = ("G2", "G3", "G4", "G5")`.
- Line 208: replace `raise UsageError("--gate <G2|G3|G4> is required before --")` with `raise UsageError("--gate <G2|G3|G4|G5> is required before --")`.

### 3.5 `.github/workflows/dotnet-verification.yml` exact edits

Insert immediately after line 265 (`run: python3 -I scripts/gate-route.py --gate G2 -- python3 -I scripts/check-verifier-tests.py`) and before line 266 (`- name: Download verification reports`):

```yaml
      - name: Check track classification against main
        if: ${{ !cancelled() }}
        env:
          PARCHWELL_EVENT: ${{ github.event_name }}
          GH_TOKEN: ${{ github.token }}
        run: |
          if [ "$PARCHWELL_EVENT" = merge_group ]; then
            python3 -I scripts/gate-route.py --gate G5 -- python3 -I scripts/track-gate.py check --merge-group --head HEAD
          elif [ "$PARCHWELL_EVENT" = pull_request ]; then
            python3 -I scripts/gate-route.py --gate G5 -- python3 -I scripts/track-gate.py check --pull-request --base refs/remotes/origin/main --head HEAD
          else
            echo "track-gate: not applied to $PARCHWELL_EVENT events"
          fi
```

Insert immediately after line 309 (`run: python3 -I -m unittest discover -s scripts/tests -p test_docs_skip_gate.py -v`) and before line 310 (`- name: Install pinned offline tools`):

```yaml
      - name: Test the track gate
        run: python3 -I -m unittest discover -s scripts/tests -p test_track_gate.py -v
```

### 3.6 `scripts/tests/test_gate_route.py` and `infra/scripts/phase/tests/test_workflow.py` edits

- `scripts/tests/test_gate_route.py`:
  - Line 211: change `"unknown gate": dict(event="push", argv=["--gate", "G5", "--"] + command),` to `"unknown gate": dict(event="push", argv=["--gate", "G6", "--"] + command),`.
  - Lines 277-288 (`WorkflowContractTests`): add `"test_track_gate.py",` to `GATE_TEST_FILES` and `("dotnet-verification", "--gate G5 "),` to `REQUIRED_GATES`.
  - Add unit tests exercising `--gate G5` in `pass-through`, `report`, and `enforce` modes.
  - Add `M12` and `M13` to `WorkflowContractTests.mutants()` and update line 401 `self.assertEqual(len(mutants), 11)` to `13`:
    - `M12`: `[("python3 -I scripts/gate-route.py --gate G5 -- python3 -I scripts/track-gate.py check --merge-group", "python3 scripts/gate-route.py --gate G5 -- python3 -I scripts/track-gate.py check --merge-group")]` (unique string occurring once; triggers 1 violation `R3`).
    - `M13`: `[(track_gate_step, "")]` where `track_gate_step` is the exact `Check track classification against main` YAML block (triggers 1 violation `R4`).
- `infra/scripts/phase/tests/test_workflow.py`:
  - Line 865: append `, and the track gate of issue #824` before the trailing period.
  - Line 870: update `.github/workflows/dotnet-verification.yml` SHA-256 hex digest to the exact SHA-256 of the edited workflow file.

### 3.7 `docs/agents/factory-merge-autonomy.md` exact edits

Insert row immediately after line 20 (`G4 Build files`):

```markdown
| G5 Track classification | A pull request whose description carries an ambiguous or invalid `**Track:**` value, or declares `**Track:** Fast Track` while carrying the `verdict` label or changing any path outside the Fast Track allowlist (`FT-runbook`, ordinary `.md` runbooks under `docs/operations/` outside `evidence/`, `workflows/` and `phantom-spike/`) in `scripts/track-gate.py` | Yes. The `.NET verification` job of `.github/workflows/dotnet-verification.yml` runs `scripts/track-gate.py` through `scripts/gate-route.py --gate G5` unconditionally, including on docs-only pull requests (condition 1); the workflow (`/.*/`) and scripts (`/scripts/`) are class H2 Hari-only paths (condition 2); `scripts/tests/test_track_gate.py`, run in `.NET verification`, shows each rejection (condition 3) | #824 |
```

Line 22: replace ``Each of G2, G3 and G4 runs through `scripts/gate-route.py` `` with ``Each of G2, G3, G4 and G5 runs through `scripts/gate-route.py` ``.

## 4. External contracts: PR 2 (`two-track-governance`)

Every prose addition and template change below uses ASCII punctuation only and is pinned verbatim.

### 4.1 `docs/agents/factory.md`

1. Line 26 (table row `| Hari's touchpoints per item |`):
   - Old: `| Hari's touchpoints per item | Approve the item plan with \`ready-for-agent\`; approve each contract-grade plan that docs/agents/factory-control.md "Plan approval" reserves to him; approve the verdict from the evidence pack |`
   - New: `| Hari's touchpoints per item | Approve the item plan with \`ready-for-agent\` (including Fast Track triage when applicable; see [Two-track lifecycle](#two-track-lifecycle)); approve each Full Track contract-grade plan that docs/agents/factory-control.md "Plan approval" reserves to him; approve the verdict from the evidence pack |`
2. Line 122 (`## Item lifecycle`, item 3):
   - Old: `3. **Implement.** Each plan, which covers one pull request or a set under "Split by scope" below, is written in a planning session, and each of its pull requests is built in an implementing session, run by the \`plan-pr\` and \`implement-plan\` skills (#85 decision 6; AGENTS.md "Skills"), or in one session under docs/agents/factory-implementation.md "Standing approval" (#104).`
   - New: `3. **Implement.** On the Full Track, each plan, which covers one pull request or a set under "Split by scope" below, is written in a planning session, and each of its pull requests is built in an implementing session, run by the \`plan-pr\` and \`implement-plan\` skills (#85 decision 6; AGENTS.md "Skills"), or in one session under docs/agents/factory-implementation.md "Standing approval" (#104). Routine items eligible under [Two-track lifecycle](#two-track-lifecycle) follow the Fast Track instead.`
3. Insert new section immediately before line 138 (`## Plan template`):

```markdown
## Two-track lifecycle

Every item uses one of two tracks: **Full Track** (default; contract-grade plan, independent plan check, cold review, hosted CI, and hosted Codex review) or **Fast Track** (routine, low-risk work where the approved issue plus pull request diff is the contract, skipping `plan-pr`, `plan-check`, and `repo-review` cold review). Basis: [#824](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/824) and Hari's approval of its plan.

- **Fast Track allowlist:** Regular non-executable (`100644`) runbooks with a lowercase `.md` extension under `docs/operations/` outside `docs/operations/evidence/`, `docs/operations/workflows/`, and `docs/operations/phantom-spike/`, with no dot-prefixed path segment and no `Parchwell.Verifier*` directory segment.
- **Full Track floor:** Every protected path (`H1`-`H4`, `A1`-`A4`, and all 15 `Required reviewers` patterns in docs/agents/factory-implementation.md "Ruleset"), all of `src/`, `scenarios/`, `infra/`, `charts/`, root config and tool pins, `docs/operations/` non-runbook files, all of `tests/`, `items/` on `main`, any issue naming a run in `parchwell-scenarios`, any pull request labelled `verdict`, any multi-PR design, and any issue without an explicit Fast Track triage.
- **Issue-time triage and mid-work escalation:** An issue enters Fast Track only when its body or a `## Decision` comment declares `Track: Fast Track`, names its target files or directory, has no Full Track trigger, and receives `ready-for-agent` from `haripraghash` (plus tool assignment under AGENTS.md "Implementer and reviewer"); a later `## Decision` requiring Full Track overrides it. If an implementing session on Fast Track discovers it needs any path outside the Fast Track allowlist or hits any Full Track trigger, it stops before editing that path, opens no Fast Track pull request, and hands off under AGENTS.md GOVERNANCE "Handoffs" to switch the issue to Full Track (`plan-pr`).
- **Diff-time CI backstop:** Every pull request declares `**Track:** Fast Track` or `**Track:** Full Track` in its description (`.github/pull_request_template.md`). Gate `G5` (`scripts/track-gate.py`, routed through `scripts/gate-route.py --gate G5` in `.NET verification`; [factory-merge-autonomy.md "Merge autonomy"](factory-merge-autonomy.md#merge-autonomy)) rejects any pull request with an ambiguous or invalid `**Track:**` value, or declaring `Fast Track` while carrying `verdict` or touching any path outside the allowlist, routing it to Hari's approval of the head commit. Fast Track never relaxes AGENTS.md hard safety rules, GOVERNANCE "Merge rule", `Codex review gate`, or `npm run check:docs`.
```

### 4.2 `docs/agents/factory-planning.md`

1. Line 7:
   - Old: `1. **Plan.** An agent drafts the plan as a comment on the item's issue, using the template below.`
   - New: `1. **Plan.** For items on the Full Track (see [factory.md "Two-track lifecycle"](factory.md#two-track-lifecycle); Fast Track items skip \`plan-pr\` and \`plan-check\`), an agent drafts the plan as a comment on the item's issue, using the template below.`
2. Line 13:
   - Old: `   - A planning session, or a planning subagent under [factory-implementation.md "Standing approval"](factory-implementation.md#standing-approval), writes or revises a contract-grade plan for one pull request`
   - New: `   - A planning session, or a planning subagent under [factory-implementation.md "Standing approval"](factory-implementation.md#standing-approval), writes or revises a contract-grade plan for one Full Track pull request ([factory.md "Two-track lifecycle"](factory.md#two-track-lifecycle))`

### 4.3 `docs/agents/factory-implementation.md`

1. Line 7 (`## Standing approval`):
   - Old: `Standing approval (#104). An \`implement-plan\` session verifies item-level approval and tool assignment under docs/agents/factory.md "Item lifecycle" step 2 first; these are unchanged.`
   - New: `Standing approval (#104). An \`implement-plan\` session verifies item-level approval and tool assignment under docs/agents/factory.md "Item lifecycle" step 2 first; these are unchanged. If the issue is on the Fast Track under [factory.md "Two-track lifecycle"](factory.md#two-track-lifecycle), the session implements directly on the branch without a contract-grade plan and follows that section's mid-work escalation rule.`
2. Line 15 (`## Escalation` item 1):
   - Old: `(G4 in docs/agents/factory-merge-autonomy.md "Merge autonomy"), and rejects a loosened, deleted or skipped test assertion only in \`tests/Parchwell.Verifier*/\` (G2 there).`
   - New: `(G4 in docs/agents/factory-merge-autonomy.md "Merge autonomy"), rejects a loosened, deleted or skipped test assertion only in \`tests/Parchwell.Verifier*/\` (G2 there), and enforces Fast Track path and label rules through \`scripts/track-gate.py\` (G5 there).`

### 4.4 `docs/agents/pull-requests.md`

1. Line 19 (rule 7):
   - Old: `7. Keep the description short: what changed, why, what to read first, what you are least sure about. Link the selected plan and recognized later decisions under docs/agents/factory.md "Item lifecycle" step 3, or the actual authorization, task brief and issue for directly authorized governance work without an approved item plan.`
   - New: `7. Keep the description short: what changed, why, what to read first, what you are least sure about. Declare \`**Track:** Fast Track\` or \`**Track:** Full Track\` (\`.github/pull_request_template.md\`), and link the selected plan and recognized later decisions under docs/agents/factory.md "Item lifecycle" step 3, the originating issue and Fast Track triage under [factory.md "Two-track lifecycle"](factory.md#two-track-lifecycle), or the actual authorization, task brief and issue for directly authorized governance work without an approved item plan.`
2. Line 20 (rule 8, under baseline `OQ2` Option 2A; if Hari picks Option 2B, omit this edit):
   - Old: `8. Every non-backup push needs applicable cold-review coverage under the protocol below; rule 12 defines backup pushes.`
   - New: `8. Every non-backup push needs applicable cold-review coverage under the protocol below, except a Fast Track pull request under [factory.md "Two-track lifecycle"](factory.md#two-track-lifecycle) (which records \`Track: Fast Track (cold review exempt)\` in its self-review record while still running \`npm run check:docs\`, hosted CI, and hosted Codex review); rule 12 defines backup pushes.`
3. Line 42 (rule 10):
   - Old: `    The pull request description links its approved plan. A pull request with no approved plan, such as a governance or documentation change, has no plan checks, so its P2 findings take the last case.`
   - New: `    The pull request description links its approved plan. A pull request with no approved plan, such as a Fast Track, governance, or documentation change, has no plan checks, so its P2 findings take the last case.`

### 4.5 `.agents/skills/implement-plan/SKILL.md`

1. Line 18 (step 1):
   - Old: `If selection has no candidate, apply docs/agents/factory-implementation.md "Standing approval", including its \`apply in revision\` exception, before handing off.`
   - New: `If the issue qualifies for Fast Track under docs/agents/factory.md "Two-track lifecycle", skip contract-grade plan selection, implement directly on the branch, and obey that section's mid-work escalation stop. Otherwise, if selection has no candidate, apply docs/agents/factory-implementation.md "Standing approval", including its \`apply in revision\` exception, before handing off.`
2. Line 19 (step 2):
   - Old: `2. Implement on the branch under docs/agents/factory.md "Item lifecycle" step 3, including its reference to factory-planning.md step 1's \`apply in implementation\` findings. Use subagents at high effort, including for the cold review under docs/agents/pull-requests.md rule 8.`
   - New: `2. Implement on the branch under docs/agents/factory.md "Item lifecycle" step 3 (or docs/agents/factory.md "Two-track lifecycle" for Fast Track, where \`**Track:** Fast Track\` applies and cold review is skipped under docs/agents/pull-requests.md rule 8), including the reference to factory-planning.md step 1's \`apply in implementation\` findings. On Full Track, use subagents at high effort, including for the cold review under docs/agents/pull-requests.md rule 8.`

### 4.6 `.agents/skills/plan-pr/SKILL.md`

1. Line 18 (step 1):
   - Old: `1. Catch up on the issue under factory.md "Authority reads", using its planning reading list, including any parent items for a child issue. Done when the initial read and snapshot are complete, the authorities are listed in creation order, and candidate selection under factory.md "Item lifecycle" step 3 is complete.`
   - New: `1. Catch up on the issue under factory.md "Authority reads", using its planning reading list, including any parent items for a child issue. If the issue is triaged \`Track: Fast Track\` under factory.md "Two-track lifecycle" with no Full Track trigger and no \`## Decision\` requesting a contract-grade plan, stop and hand off under AGENTS.md GOVERNANCE "Handoffs" stating that Fast Track applies. Done when the initial read and snapshot are complete, the authorities are listed in creation order, and candidate selection under factory.md "Item lifecycle" step 3 is complete.`

### 4.7 `.github/pull_request_template.md` and `scripts/tests/timeline.test.mjs`

- `.github/pull_request_template.md`: insert `**Track:** <Fast Track | Full Track>` immediately before line 3 (`**Approved plan/specification:**`).
- `scripts/tests/timeline.test.mjs` (lines 702-703):
  - Old:
    ```js
      assert.equal(l[14], "- Hosted Codex review and final-head CI (separate from cold review):");
      assert.equal(l[15], "- Models, with effort where visible: authoring session; cold reviewer; Codex:");
    ```
  - New:
    ```js
      assert.equal(l[2], "**Track:** <Fast Track | Full Track>");
      assert.equal(l[15], "- Hosted Codex review and final-head CI (separate from cold review):");
      assert.equal(l[16], "- Models, with effort where visible: authoring session; cold reviewer; Codex:");
    ```

## 5. Numbered requirements

### PR 1 requirements

- **R1.1 (Git isolation and diff reading):** WHEN `scripts/track-gate.py` resolves revisions or reads diff entries THEN it executes only sanitized git subprocesses (`rev-parse`, `merge-base`, `rev-list`, `diff --raw --no-renames --no-ext-diff -z`) with `GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL=/dev/null`, `GIT_ATTR_NOSYSTEM=1`, `GIT_LITERAL_PATHSPECS=1`, never reads working-tree files, and exits `2` (`missing-base` or `git-failed`) on failure.
- **R1.2 (Empty diff, invalid paths, non-regular modes):** WHEN the diff is empty, contains a non-UTF-8/control/traversal path, or contains a symlink (`120000`), submodule (`160000`), executable target mode (`100755`), or type-change (`T`) THEN `classify` reports `required=full-track` with `F-empty-diff`, `F-invalid`, or `F-non-regular-mode`.
- **R1.3 (Protected class precedence and parity):** WHEN any changed path matches `H1`-`H4`, `A1`-`A4`, or `H-other` (including nested `expected.yaml`, `Parchwell.Verifier*/`, `Directory.Build.props`, `packages*.lock.json`, `*.csproj`, `*.sln*`) THEN it classifies in that protected class before any Fast Track rule and yields `required=full-track`.
- **R1.4 (Full Track floor and fail-closed default):** WHEN any changed path is under `src/`, `scenarios/`, `infra/`, `charts/`, `tests/`, root config/dotfile, `docs/operations/{evidence,workflows,phantom-spike}`, non-`.md` under `docs/operations/`, `items/`, or any unknown path THEN it classifies in `F-*` and yields `required=full-track`.
- **R1.5 (Fast Track allowlist):** WHEN the diff is nonempty and every changed file is a regular `100644` (or deleted `100644`/`100755`) file with a lowercase `.md` extension under `docs/operations/` outside `evidence/`, `workflows/`, and `phantom-spike/` with no dot-prefixed path segment and no `Parchwell.Verifier*` directory segment THEN `classify` reports `required=fast-track` and exits `0`.
- **R1.6 (PR binding and live REST fetch):** WHEN `check` runs in `--pull-request` or `--merge-group` mode THEN it validates `head.sha == resolved(HEAD)` (`--pull-request`) or 2 parents with 1 open PR targeting `main` (`--merge-group`) and reads the live PR JSON over REST, exiting `2` (`binding-parents`, `binding-pull-request`, `head-mismatch`, or `api-error`) on any binding, HTTP, timeout, or JSON error.
- **R1.7 (Track declaration parsing boundaries):** WHEN PR body has zero `**Track:**` lines before `<details>` (including `body: null`) THEN `check` uses `full-track-default` (exit `0`); WHEN it has `> 1` lines before `<details>` THEN `check` fails `track-ambiguous` (exit `1`); WHEN it has `1` line other than `Fast Track` or `Full Track` THEN `check` fails `track-invalid` (exit `1`).
- **R1.8 (Fast Track enforcement):** WHEN `declared=fast-track` and the PR carries the `verdict` label (case-insensitive) THEN `check` fails `fast-track-verdict-label` (exit `1`); WHEN `declared=fast-track` and `required=full-track` THEN `check` emits each sorted disqualifier and fails `fast-track-disallowed-path` (exit `1`); WHEN `declared=fast-track`, no `verdict` label, and `required=fast-track` THEN `check` emits `PASS` and exits `0`.
- **R1.9 (`gate-route.py` integration):** WHEN `scripts/gate-route.py` receives `--gate G5` THEN it accepts `G5` identically to `G2`, `G3`, and `G4` in `enforce`, `report`, and `pass-through` modes, and rejects unknown gates such as `G6` with exit `2`.
- **R1.10 (Workflow wiring):** WHEN `.NET verification` runs on `pull_request` or `merge_group` (including when `docs_only == 'true'`) THEN it runs `Check track classification against main` (`--gate G5`) contiguously after `G2` and before `Download verification reports`, and runs `Test the track gate` after `Test the docs skip gate` using `python3 -I`, without changing triggers, permissions, or any other job.
- **R1.11 (Workflow hash preservation):** WHEN `Lifecycle verification` runs `infra/scripts/phase/tests/test_workflow.py` THEN `test_all_preexisting_workflows_unchanged` passes with the updated SHA-256 of `.github/workflows/dotnet-verification.yml`.
- **R1.12 (Merge-autonomy documentation):** WHEN `docs/agents/factory-merge-autonomy.md` is updated THEN `G5 Track classification` appears in the gates table and "Gate routing" cites `G2, G3, G4 and G5`, with zero new `npm run check:docs` warnings.

### PR 2 requirements

- **R2.1 (Single rule owner):** WHEN `docs/agents/factory.md` is updated THEN it defines `## Two-track lifecycle` once and links it from `## Decisions taken` and `## Item lifecycle`.
- **R2.2 (Governance citations):** WHEN `docs/agents/factory-planning.md`, `docs/agents/factory-implementation.md`, and `docs/agents/pull-requests.md` are updated THEN they cite `docs/agents/factory.md` "Two-track lifecycle" and `G5` without restating the allowlist/floor rules.
- **R2.3 (Skill citations):** WHEN `.agents/skills/implement-plan/SKILL.md` and `.agents/skills/plan-pr/SKILL.md` are updated THEN they enforce Fast Track selection, mid-work escalation stop, and Fast Track no-plan handoff by citing `docs/agents/factory.md` "Two-track lifecycle".
- **R2.4 (Template and test update):** WHEN `.github/pull_request_template.md` adds `**Track:** <Fast Track | Full Track>` at line 3 THEN `scripts/tests/timeline.test.mjs` `template_line` asserts `l[2]`, `l[15]`, and `l[16]` and passes.
- **R2.5 (Documentation checks and size cap):** WHEN PR 2 runs `npm run test:docs` and `npm run check:docs` THEN `AGENTS.md` remains untouched (`19,671` bytes <= `20,480` bytes), all changed `.md` files use ASCII punctuation only, all local heading links resolve, and zero new warnings appear.
- **R2.6 (Merge order):** WHEN PR 2 opens and merges THEN PR 1 is already merged on `main`, and `python3 -I scripts/track-gate.py classify --base origin/main --head HEAD` on PR 2 reports `required=full-track`.

## 6. Invariants, safety rules, and standing fixture rule

- **Hard safety rules (`AGENTS.md` GOVERNANCE "Hard safety rules"):** Zero Azure triggers on `pull_request`, `pull_request_target`, or `merge_group` (`scripts/azure-trigger-gate.py` continues passing); workflow triggers of `.github/workflows/dotnet-verification.yml` remain unchanged; zero secrets, Azure credentials, or disallowed Codex mentions on issues (AGENTS.md hard safety rule 10); all changes under `.github/workflows/`, `/scripts/`, and `/docs/` (except `docs/operations/`) wait for Hari's merge.
- **Protected-path parity invariant:** Every path matched by the 15 `Required reviewers` patterns in `docs/agents/factory-implementation.md:33` classifies into `H1`-`H4`, `A1`-`A4`, or `H-other` and NEVER into `FT-runbook` (`fast-track`).
- **Fail-closed invariant:** Empty diffs, malformed records, symlinks, submodules, executable files, unmapped top-level directories, PR binding mismatches, and GitHub API failures never produce `fast-track` or an untracked pass.
- **Standing fixture rule (`plan-pr` rule 2, modeled on `#404 decision 6830544567` point 2):** When an existing test's fixture is rejected by a new check, the implementer does exactly one of:
  - (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises;
  - (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce.
  This rule never permits removing a case, loosening an assertion, or changing a check. The PR implementation notes list each change with the check that forces it, and the cold review and Codex review check each listed change. Pre-identified fixture updates under this rule:
  1. `scripts/tests/test_gate_route.py:211`: `"G5"` -> `"G6"` (unknown-gate fixture under `R1.9`, case (a), because `G5` is now a valid gate).
  2. `infra/scripts/phase/tests/test_workflow.py:870`: `.github/workflows/dotnet-verification.yml` expected SHA-256 (exact-bytes fixture under `R1.10`/`R1.11`, case (a)).
  3. `scripts/tests/timeline.test.mjs:702-703`: template line indices `l[14]`/`l[15]` -> `l[15]`/`l[16]` (template index fixture under `R2.4`, case (a)).

## 7. Test map

### PR 1 (`scripts/tests/test_track_gate.py`, `scripts/tests/test_gate_route.py`, `infra/scripts/phase/tests/test_workflow.py`)

All tests in `scripts/tests/test_track_gate.py` import only the Python 3.12 standard library (no third-party `yaml`), because `Test the track gate` runs unconditionally before `Install pinned offline tools`.

- **T1.1 (`test_classify_fast_track_runbook_add_modify_delete`, covers `R1.5`):** Synthetic git repo adding `docs/operations/sample-runbook.md` (`100644`), modifying `docs/operations/sub/guide.md` (`100644`), and deleting a `100755` runbook -> exit `0`, `track-gate: CLASSIFY required=fast-track files=3 disqualifiers=0`.
- **T1.2 (`test_classify_rejects_empty_diff`, covers `R1.2`):** `--base H --head H` -> exit `0`, stdout `track-gate: DISQUALIFIER F-empty-diff <empty>\ntrack-gate: CLASSIFY required=full-track files=0 disqualifiers=1\n`.
- **T1.3 (`test_classify_rejects_non_regular_modes_and_exec_bit`, covers `R1.2`):** Symlink (`120000`) at `docs/operations/link.md`, executable (`100755`) at `docs/operations/exec.md`, and type-change (`T`) -> each produces `F-non-regular-mode` and `required=full-track`.
- **T1.4 (`test_classify_protected_classes_h1_to_a4_and_h_other`, covers `R1.3`):** Literal inputs across every protected class: `results/A01/r.md` (`H1`), `docs/operations/expected.yaml` (`H1`), `README.md` (`H1`), `docs/traces/t.md` (`H1`), `docs/research/r.md` (`H1`), `AGENTS.md` (`H2`), `.github/workflows/x.yml` (`H2`), `scripts/x.py` (`H2`), `docs/operations/Directory.Build.props` (`H2`), `docs/operations/packages.lock.json` (`H2`), `infra/persistent/main.tf` (`H3`), `infra/ephemeral/identity.tf` (`H3`), `infra/ephemeral/network_pe.tf` (`H3`), `src/Parchwell.Verifier/Program.cs` (`H4`), `docs/operations/fake.csproj` (`A1`), `Parchwell.slnx` (`A1`), `tests/Parchwell.Verifier.Tests/Mutation/x.py` (`A2`), `tests/Parchwell.Verifier.Tests/FooTests.cs` (`A3`), `docs/networking/hub-firewall.md` (`A4`), `CONTEXT.md` (`A4`), `docs/operations/Parchwell.Verifier.Notes/a.md` (`H-other`), `NOTES.md` (`H-other`), `docs/guide.md` (`H-other`). All classify to the named class and `required=full-track`.
- **T1.5 (`test_classify_full_track_floor_and_unknown`, covers `R1.4`):** Literal inputs: `src/Parchwell.LoadGen/Foo.cs` (`F-src`), `scenarios/A01/scenario.yaml` (`F-scenarios`), `infra/cluster/main.tf` / `infra/ephemeral/main.tf` / `infra/scripts/phase/phase.py` (`F-infra`), `charts/parchwell/values.yaml` / `charts/smoke/Chart.yaml` (`F-charts`), `global.json` / `package.json` / `.editorconfig` / `docs/operations/.hidden/a.md` (`F-config`), `tests/Parchwell.ArchitectureTests/A.cs` / `tests/terraform/persistent/a.tftest.hcl` / `tests/fixtures/a.json` / `tests/verification-fixtures/a.json` (`F-tests-arch`), `tests/Parchwell.LoadGen.Tests/A.cs` (`F-tests-non-verifier`), `docs/operations/a01-runtime-limits.json` / `docs/operations/evidence/issue-1/receipt.md` / `docs/operations/workflows/scenario.yml.txt` / `docs/operations/phantom-spike/README.md` / `docs/operations/README.MD` (`F-ops-non-runbook`), `items/999/state.md` / `newdir/file.txt` (`F-unknown`). All yield `required=full-track`.
- **T1.6 (`test_live_repo_required_reviewers_parity`, covers `R1.3`, `R1.5`):** Runs `git check-ignore --no-index` with the 15 `Required reviewers` patterns (with `/docs/` written as `/docs/*` per `docs/agents/factory-control.md:35`, because `git check-ignore` cannot re-include `docs/operations/` while `/docs/` is excluded) on all `git ls-files` entries; asserts zero matched files classify as `FT-runbook` or `F-*`, and all `39` non-evidence/non-workflow/non-phantom-spike `.md` files under `docs/operations/` classify as `FT-runbook`.
- **T1.7 (`test_gitattributes_cannot_blind_classifier`, covers `R1.1`):** Commits `.gitattributes` with `* -diff binary`; asserts `F-config .gitattributes` and `required=full-track`.
- **T1.8 (`test_check_track_parsing_boundaries`, covers `R1.7`, `R1.8`):** Fake GitHub transport testing: `body=None` (exit `0`, `declared=full-track-default`), absent `**Track:**` (exit `0`, `declared=full-track-default`), `**Track:** Full Track` with `H2` file (exit `0`, `PASS`), `**Track:** Fast Track` only inside `<details>` (ignored -> `full-track-default`, exit `0`), two `**Track:**` lines before `<details>` (exit `1`, `track-ambiguous`), `**Track:** <Fast Track | Full Track>` / `**Track:** Fast` / `**Track:**` empty (exit `1`, `track-invalid`), `**Track:** Fast Track` + `verdict` label (exit `1`, `fast-track-verdict-label`), `**Track:** Fast Track` + mixed runbook and `src/Parchwell.Kafka/A.cs` (exit `1`, `fast-track-disallowed-path F-src src/Parchwell.Kafka/A.cs`), `**Track:** Fast Track` + runbook-only diff (exit `0`, `PASS`).
- **T1.9 (`test_check_binding_and_api_errors`, covers `R1.6`):** `--pull-request` head mismatch (`head-mismatch`, exit `2`), HTTP 500 / malformed JSON / timeout (`api-error`, exit `2`), `--merge-group` 1-parent or 3-parent commit (`binding-parents`, exit `2`), `--merge-group` 0 or 2 open PRs (`binding-pull-request`, exit `2`), `--merge-group` valid 2-parent commit + 1 open PR (`PASS`/`FAIL` matching diff).
- **T1.10 (`test_gate_route_g5_and_workflow_contract` in `scripts/tests/test_gate_route.py` and `test_workflow_wiring` in `scripts/tests/test_track_gate.py`, covers `R1.9`, `R1.10`):** Verifies `gate-route.py --gate G5` across `enforce`/`report`/`pass-through`, unknown gate `G6` exit `2`, `WorkflowContractTests` (`R1`-`R6` + 13 mutants `M1`-`M13`), and exact workflow YAML steps for `G5` and `Test the track gate`.
- **T1.11 (`test_all_preexisting_workflows_unchanged` in `infra/scripts/phase/tests/test_workflow.py`, covers `R1.11`):** Verifies updated SHA-256 of `.github/workflows/dotnet-verification.yml`.

### PR 2 (`scripts/tests/timeline.test.mjs`, `scripts/tests/docs-check.test.mjs`, `npm run check:docs`)

- **T2.1 (`scripts/tests/timeline.test.mjs` `template_line` & `skill_section`, covers `R2.3`, `R2.4`):** Asserts `l[2] == "**Track:** <Fast Track | Full Track>"`, `l[15]`, `l[16]`, negative assertions (`Timeline record`, `scripts/timeline/render.sh`), and `implement-plan/SKILL.md` `\n## Steps\n`.
- **T2.2 (`npm run test:docs` and `npm run check:docs`, covers `R2.1`, `R2.2`, `R2.5`):** Verifies `docs-check.test.mjs` passes, `AGENTS.md` byte length `19,671 <= 20,480`, ASCII punctuation across all changed files, and zero missing-heading or undefined-ID warnings across all 8 changed files.

## 8. Deployment assumptions and live facts (`plan-pr` rules 1, 3, and 8)

- **Plan rule 1 (`External behaviour`):** `Not applicable` (no Kafka, librdkafka, Confluent.Kafka, or Azure Event Hubs behaviour is relied upon).
- **Live facts verified on 2026-12-08 (`docs/agents/factory-planning.md` "Live facts"):**
  1. `gh api 'repos/collaborationwithothers/eventhubs-kafka-dotnet/labels?per_page=100&page=1'` (2026-12-08): 13 labels (`bug`, `deferred`, `documentation`, `duplicate`, `enhancement`, `good first issue`, `help wanted`, `invalid`, `question`, `ready-for-agent`, `same-vendor-review`, `verdict`, `wontfix`); neither `fast-track` nor `full-track` exists.
  2. `gh api 'repos/collaborationwithothers/eventhubs-kafka-dotnet/rules/branches/main'` (2026-12-08): `ruleset_id` `24907776`; 15 `Required reviewers` patterns matching `docs/agents/factory-implementation.md:33`; 3 required status checks (`.NET verification`, `Lifecycle verification`, `Codex review gate`); merge queue `MERGE`, `max_entries_to_merge: 1`.
  3. `gh api 'repos/collaborationwithothers/eventhubs-kafka-dotnet/issues/824/events?per_page=100&page=1'` (2026-12-08): `[]` (no `ready-for-agent` label event).
  4. `gh api 'repos/collaborationwithothers/eventhubs-kafka-dotnet/pulls/838'` (2026-12-08): confirmed REST PR object schema (`number`, `state`, `head.sha`, `base.ref`, `labels[].name`, `body`).
- **Deployment assumptions:** `None` awaiting Hari. All GitHub Actions event inputs (`GITHUB_EVENT_NAME`, `GITHUB_EVENT_PATH`, `GITHUB_REPOSITORY`, `GITHUB_SHA`, `GH_TOKEN`) and workflow permissions (`contents: read`, `issues: read`, `pull-requests: read`) are already proven on `main` by `scripts/gate-route.py` and `scripts/codex-review-gate.py` in `.github/workflows/dotnet-verification.yml:234-265`. No container, Helm chart, or Azure runtime is changed.

## 9. Acceptance commands and required evidence

### PR 1 (`track-classifier-gate`)

1. `python3 -I -m unittest discover -s scripts/tests -p test_track_gate.py -v` -> all unit and parity tests pass, exit `0`.
2. `python3 -I -m unittest discover -s scripts/tests -p test_gate_route.py -v` -> all tests pass including `WorkflowContractTests` with 13 mutants, exit `0`.
3. `python3 -I -m unittest discover -s scripts/tests -p test_docs_skip_gate.py -v`, `test_check_verifier_tests.py`, `test_mutation_gate_inputs.py`, `test_run_mutation_tests.py`, `test_codex_review_gate.py` -> all pass, exit `0`.
4. `python3 -m unittest discover -s infra/scripts/tests -p 'test_*.py'` (in the CI pinned-tools venv or equivalent environment with PyYAML 6.0.3, and in hosted `Lifecycle verification`) -> passes including `test_all_preexisting_workflows_unchanged`, exit `0`.
5. `npm ci --ignore-scripts && npm run test:docs && npm run check:docs` -> all doc tests pass, zero new warnings in `docs/agents/factory-merge-autonomy.md`, exit `0`.
6. Hosted CI on final PR 1 head: `.NET verification` (running `Check track classification against main` and `Test the track gate`), `Lifecycle verification`, `Codex review gate`, and `docs-advisory` all green.

### PR 2 (`two-track-governance`)

1. `node --test scripts/tests/timeline.test.mjs` -> all tests pass including `template_line` and `skill_section`, exit `0`.
2. `npm ci --ignore-scripts && npm run test:docs && npm run check:docs` -> all tests pass, `AGENTS.md` untouched at `19,671` bytes, zero new warnings in the 8 changed files, exit `0`.
3. `python3 -I scripts/track-gate.py classify --base origin/main --head HEAD` -> prints `track-gate: CLASSIFY required=full-track` (confirming PR 2 itself classifies as Full Track), exit `0`.
4. Hosted CI on final PR 2 head: `.NET verification` (including `G5`), `Lifecycle verification`, `Codex review gate`, and `docs-advisory` all green.

## 10. Deferred work

1. **All-`tests/` deterministic test-weakening gate (`#841`):**
   - **Evidence:** `scripts/check-verifier-tests.py:114-116` (`G2`) covers only `tests/Parchwell.Verifier*/`; `#841` is open and unapproved.
   - **Verdict path & why deferral is permitted:** Not on `#824` baseline verdict path because baseline `OQ3` Option 3A retains all of `tests/` in Full Track. Deferral changes no existing gate.
   - **Owner & execution stage:** Issue `#841` (separate planning/PR lifecycle).
   - **Prerequisites & gate blocked:** Must land on `main` and meet `docs/agents/factory-merge-autonomy.md:9-13` conditions 1-3 before any future issue admits non-verifier test paths (`F-tests-non-verifier`) to Fast Track.
2. **Escape-rate measurement and ~50-PR labelled dataset for Jev shadow mode (`docs/agents/history.md:93-102`, `#17`):**
   - **Evidence:** `docs/agents/history.md:97-102` requires ~50 labelled pull requests and measured escape data before starting Jev shadow mode.
   - **Verdict path & why deferral is permitted:** Post-merge empirical observation across ~50 future pull requests cannot be executed before `#824` merges.
   - **Owner & execution stage:** `#17` escape-counting automation and future post-rollout review after ~50 merged pull requests carry `**Track:**`.
   - **Workload bound:** At least 50 merged pull requests carrying `**Track:**`; does not block PR 1 or PR 2, blocks starting Jev shadow mode or expanding Fast Track to protected paths.

## 11. Answers to the four plan-check questions (`docs/agents/factory-planning.md` step 1)

- **(a) Steps whose effort scales with a runtime-unknown number:** None. Every classifier rule iterates over the finite set of files in one pull request diff (`test_live_repo_required_reviewers_parity` iterates over the fixed `1,535` tracked files on `main`), and `scripts/track-gate.py` reads at most 1 page of 100 PRs on `--merge-group` and 1 PR object over REST.
- **(b) Where the plan is stricter than its parent plan:** There is no approved item plan or parent issue. Against the `#824` proposal body, this plan is stricter in three places backed by addendum `7532732892`: (1) all of `src/`, `scenarios/`, `infra/`, `charts/`, `tests/`, and non-runbook `docs/operations/` stay in Full Track rather than admitting small code or non-verifier test fixes; (2) gate `G5` is wired into required `.NET verification` via `scripts/gate-route.py` unconditionally (including on docs-only PRs) rather than relying on prose triage alone; and (3) delivery splits into two ordered pull requests so `G5` runs on `main` before PR 2 enables Fast Track.
- **(c) Tests or checks depending on code, data, or behaviour neither on `main` nor in the pull request:** None. Every unit, workflow-contract, and documentation check in PR 1 runs against `main` (`8083b6a2501e629604b3f7072d646365dc1c9d93`) plus PR 1's synthetic git repos and in-memory fake GitHub HTTP transport (`scripts/tests/test_track_gate.py`, `scripts/tests/test_gate_route.py`, `infra/scripts/phase/tests/test_workflow.py`), and every check in PR 2 runs against `main` plus PR 1 merged (`scripts/track-gate.py`, `scripts/tests/timeline.test.mjs`, `npm run test:docs`, `npm run check:docs`).
- **(d) Routes on `main` at `8083b6a2501e629604b3f7072d646365dc1c9d93` this plan depends on:**
  1. **`.NET verification` `scope-gate` (`.github/workflows/dotnet-verification.yml:15-34`, `scripts/docs-skip-gate.py:136-138`):** In PR 1, `scripts/`, `docs/agents/factory-merge-autonomy.md`, `.github/workflows/dotnet-verification.yml`, and `infra/scripts/phase/tests/test_workflow.py` are not `docs_only`, so `docs_only=false` and every job runs. In PR 2, `.agents/skills/*.md`, `.github/pull_request_template.md`, and `scripts/tests/timeline.test.mjs` are outside `ROOT_DOCS` and `docs/**/*.md`, so `docs_only=false` and every job runs. For future Fast Track runbooks (`docs/operations/*.md`), `scope-gate` returns `docs_only=true`, skipping costly `.NET tests`, `worker-images`, `build-file-gate`, and `terraform-verification`, while `dotnet-verification` and `G5` (`Check track classification against main`) still run unconditionally (`.github/workflows/dotnet-verification.yml:236-265`).
  2. **`.NET verification` `build-file-gate` (`G4`, `.github/workflows/dotnet-verification.yml:147-186`, `scripts/build-file-gate.py:108-120`):** Neither PR 1 nor PR 2 changes any `*.csproj`, `*.sln*`, or `packages*.lock.json` file, so `check` outputs `no build files changed` (exit `0`).
  3. **`.NET verification` `mutation-qualification` (`G3` and `c5_runtime.py`, `.github/workflows/dotnet-verification.yml:187-233`, `scripts/mutation-gate-inputs.py:76-80`, `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py:77-103`):** Neither PR changes mutation data files, `tests/Parchwell.Verifier*/`, or `c5-runtime-qualification.json` `shared_inputs`, and the `Qualify verifier mutation runtime` step uses `workflow['jobs']['mutation-qualification']` only, unaffected by adding steps to `dotnet-verification`.
  4. **`.NET verification` aggregate job & gate unit-test steps (`.github/workflows/dotnet-verification.yml:234-331`, `scripts/check-dotnet-matrix.py:179-358`, `scripts/tests/test_gate_route.py:253-410`, `scripts/tests/test_azure_trigger_gate.py:444-457`, `scripts/azure-trigger-gate.py:17-59`, `scripts/tests/test_check_verifier_tests.py:625-640`, `scripts/tests/test_mutation_gate_inputs.py:569-592`, `scripts/tests/test_docs_skip_gate.py:251-308`, `scripts/tests/test_run_mutation_tests.py:232-241`):** Inserting `Check track classification against main` after line 265 (`G2`) and before line 266 (`Download verification reports`) keeps `gate_at` contiguous, keeps `Download verification reports` and `Check every test project passed` immediately after the last `gate-route.py` step (`test_gate_route.py:343-348`), keeps `Check Azure workflow triggers` -> `Test the verifier test gate` intact (`test_azure_trigger_gate.py:448-455`), and keeps `Check verifier tests against main` < `Check every test project passed` (`test_check_verifier_tests.py:634-638`). Inserting `Test the track gate` after line 309 (`Test the docs skip gate`) and before line 310 (`Install pinned offline tools`) keeps `next_step("Test the gate routing") == "Test the docs skip gate"` and `next_step("Test the Codex review gate") == "Test the mutation test runner"` (`test_docs_skip_gate.py:286-287`, `test_run_mutation_tests.py:237-238`). PR 1 updates `test_gate_route.py` as required by `R1.9`/`R1.10`.
  5. **`Lifecycle verification` (`.github/workflows/dotnet-verification.yml:332-406`, `infra/scripts/lifecycle/check-offline.sh:72-121,161-171`, `infra/scripts/tests/test_phase_bridge.py:5-9`, `infra/scripts/phase/tests/test_workflow.py:862-875,1001-1003`, `infra/scripts/tests/test_tools_offline.py:66-76,137-169`):** `check-offline.sh:89` verifies `dotnet-verification.yml` triggers match `{'pull_request': '', 'push': {'branches': ['main']}, 'merge_group': {'types': ['checks_requested']}, 'workflow_dispatch': ''}` (unchanged by PR 1), and `actionlint` (`check-offline.sh:169`) validates the updated YAML. `test_tools_offline.py:137-169` checks `lifecycle-verification` and `terraform-verification` installer steps (unchanged). `test_workflow.py:870,1001-1003` checks exact SHA-256 of `.github/workflows/dotnet-verification.yml` and is explicitly updated in PR 1 (`R1.11`, Standing fixture rule #2).
  6. **`Terraform verification` (`.github/workflows/dotnet-verification.yml:426-494`):** Unaffected (no `.tf` or `tests/terraform/` files change).
  7. **`docs-advisory` (`.github/workflows/docs-advisory.yml:1-24`, `scripts/check-docs.mjs:9-30`, `scripts/docs-rules.mjs:59-99`, `scripts/tests/docs-check.test.mjs`):** Checks all tracked `.md` files (excluding `skills-lock.json` skills and `raw/`). PR 1 and PR 2 keep `AGENTS.md` unchanged (`19,671 <= 20,480` bytes), use ASCII punctuation only, and ensure heading `[Two-track lifecycle](#two-track-lifecycle)` exists in `docs/agents/factory.md` where cited.
  8. **`scripts/tests/timeline.test.mjs` (`lines 691-706`):** `skill_section` requires `\n## Steps\n` in `.agents/skills/implement-plan/SKILL.md` and forbids timeline script mentions (preserved by PR 2); `template_line` checks `l[14]` and `l[15]` in `.github/pull_request_template.md`, which PR 2 updates explicitly (`R2.4`, Standing fixture rule #3).
  9. **`Codex review gate` (`.github/workflows/dotnet-verification.yml:407-425`, `scripts/tests/test_codex_review_gate.py:1211-1234`) and `main-protection` ruleset (`ruleset_id` `24907776`):** `codex-review-gate` job and `on:` triggers remain untouched (`test_docs_skip_gate.py:306-307`, `test_codex_review_gate.py:1211-1234`), and both PRs route through Hari's approval under the ruleset (`H2` paths).

## 12. Sources

All file citations below are on `origin/main` at `8083b6a2501e629604b3f7072d646365dc1c9d93` unless otherwise stated:

- `#824` issue body and addendum comment `7532732892` (`https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/824#issuecomment-7532732892`)
- `#841` (`https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/841`) and `#687` (`https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687`)
- `AGENTS.md` (19,671 bytes), `docs/agents/factory.md:1-145`, `docs/agents/factory-planning.md:1-34`, `docs/agents/factory-implementation.md:1-50`, `docs/agents/factory-merge-autonomy.md:1-50`, `docs/agents/factory-control.md:1-60`, `docs/agents/pull-requests.md:1-64`, `docs/agents/antigravity.md:1-35`, `docs/agents/history.md:93-102`
- `.agents/skills/implement-plan/SKILL.md:1-26`, `.agents/skills/plan-pr/SKILL.md:1-45`, `.github/pull_request_template.md:1-19`, `.github/CODEOWNERS:1-20`
- `.github/workflows/dotnet-verification.yml:1-494`, `.github/workflows/docs-advisory.yml:1-24`
- `scripts/gate-route.py:1-300`, `scripts/docs-skip-gate.py:1-208`, `scripts/check-dotnet-matrix.py:179-363`, `scripts/azure-trigger-gate.py:1-60`, `scripts/check-verifier-tests.py:1-140,1260-1345`, `scripts/build-file-gate.py:1-130`, `scripts/mutation-gate-inputs.py:1-180`, `scripts/check-docs.mjs:1-31`, `scripts/docs-rules.mjs:1-100`
- `scripts/tests/test_gate_route.py:170-414`, `scripts/tests/test_docs_skip_gate.py:245-333`, `scripts/tests/test_check_verifier_tests.py:75-105,615-660`, `scripts/tests/test_mutation_gate_inputs.py:545-597`, `scripts/tests/test_azure_trigger_gate.py:1-100,400-462`, `scripts/tests/test_run_mutation_tests.py:1-70,200-246`, `scripts/tests/test_codex_review_gate.py:1205-1239`, `scripts/tests/timeline.test.mjs:691-722`, `infra/scripts/phase/tests/test_workflow.py:862-875,1001-1004`, `infra/scripts/lifecycle/check-offline.sh:72-121,161-171`, `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py:77-120`
- Live GitHub REST reads on 2026-12-08: `rules/branches/main` (ruleset `24907776`), `issues/824/events`, `labels`, `pulls/838`.

## 13. Open questions for Hari

These six choices are left open by `#824` and addendum `7532732892`. This plan pins the conservative baseline options (`1A`, `2A`, `3A`, `4A`, `5A`, `6A`) so contracts are unambiguous if approved as-is; none of these is decided until Hari rules:

1. **OQ1 (Fast Track scope vs risk trade-off):**
   - **Option 1A (baseline pinned, recommended):** Strict unprotected Fast Track (`FT-runbook`, ordinary `.md` runbooks under `docs/operations/` outside `evidence/`, `workflows/`, `phantom-spike/`). Preserves full planning and review on all protected paths (`87.3%` to `90.2%` of recent merges), `src/`, `scenarios/`, `infra/`, `charts/`, and `tests/`, while capturing ~2-5% of PRs cleanly (`#805`).
   - **Option 1B:** Expand Fast Track to `<= 2` files on selected protected classes (such as `docs/agents/` or `tests/Parchwell.Verifier*/`, ~25% of recent merges). Requires Hari to accept by name that hosted Codex review and CI become the sole content review on those PRs, since Hari reads neither plans nor diffs (`#696`).
   - **Option 1C:** Decline Fast Track workflow exemptions and optionally adopt only PR `**Track:**` labelling for future Jev dataset collection (`docs/agents/history.md:98`).
2. **OQ2 (Cold review on Fast Track):**
   - **Option 2A (baseline pinned, recommended with 1A):** Skip `plan-pr`, `plan-check`, AND `repo-review` cold review on Fast Track (matching `#824`'s 1-session target), keeping `npm run check:docs`, `G5`, and hosted Codex review mandatory.
   - **Option 2B (recommended if 1B):** Skip `plan-pr` and `plan-check`, but keep `repo-review` cold review on Fast Track.
3. **OQ3 (Non-verifier `tests/` before `#841` lands):**
   - **Option 3A (baseline pinned, recommended):** Keep all `tests/` (`F-tests-arch` and `F-tests-non-verifier`) in Full Track until `#841` merges and satisfies `docs/agents/factory-merge-autonomy.md:9-13` on `main`.
   - **Option 3B:** Admit `tests/Parchwell.{Enrichment,Kafka,LoadGen,Scenarios}.Tests/` (`~2%` of recent merges, e.g. `#804`, `#813`) to Fast Track immediately, accepting hosted Codex review as the only test-weakening check until `#841` lands.
4. **OQ4 (`G5` routing consequence and absent `**Track:**` handling):**
   - **Option 4A (baseline pinned, recommended):** Route `G5` through `scripts/gate-route.py` to Hari's approval of the head commit, and default an absent `**Track:**` line to `Full Track` (`full-track-default`) so non-templated or legacy PRs never fail. (Sub-choice: optionally add a follow-up requirement making missing `**Track:**` fail as `track-missing` after PR 2 merges.)
   - **Option 4B:** Make `G5` a hard block without `gate-route.py` override (no `scripts/gate-route.py` edit).
5. **OQ5 (Issue-time triage location):**
   - **Option 5A (baseline pinned, recommended):** Keep triage rules in `docs/agents/factory.md` ("Two-track lifecycle") using `Track: Fast Track` in issue bodies or `## Decision` comments confirmed by Hari's `ready-for-agent`.
   - **Option 5B:** Also add `.github/ISSUE_TEMPLATE/factory-item.md` with a `Track` field (expanding PR 2 scope by 1 file under `/.*/`).
6. **OQ6 (PR track recording for Jev calibration data):**
   - **Option 6A (baseline pinned, recommended):** Record `**Track:** <Fast Track | Full Track>` in `.github/pull_request_template.md` only (parsed deterministically by `G5`, no new repository labels).
   - **Option 6B:** Also create `fast-track` and `full-track` repository labels and require sessions to apply them (note: agents cannot create repo labels without permissions; `G5` could read them once created).

## 14. Stop rule

The implementing session stops and hands off under `AGENTS.md` GOVERNANCE "Handoffs" whenever it needs to change an external contract, a numbered requirement, or the scope of PR 1 or PR 2, or when a diff check between base commit `8083b6a2501e629604b3f7072d646365dc1c9d93` and current `main` shows a merged change that contradicts the plan (`.agents/skills/implement-plan/SKILL.md:19`, `docs/agents/factory-planning.md:14`).

## 15. Changes since Revision 1

Answers [plan check 7533477305](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/824#issuecomment-7533477305) on Revision 1 (`9402908ee0ce75a62d5ec0e896ac865065d2b563`):

1. Blocking Finding 1 (Section 7 `T1.6`): specified `/docs/*` in place of `/docs/` when running `git check-ignore --no-index` against the 15 `Required reviewers` patterns (`docs/agents/factory-control.md:35`).
2. Blocking Finding 2 (Section 4.1, Section 5 `R1.5`): aligned `docs/agents/factory.md` and `R1.5` with Section 3.2 lines 138 and 147 to specify `Parchwell.Verifier*` directory segment (`parts[:-1]`, matching `Parchwell.Verifier*/`) and a lowercase `.md` extension (`basename.endswith(".md")`). Design-changing (published wording and requirement), so Revision 2 gets a fresh plan check.
3. Non-blocking P2 #1 (Section 2, Section 7): specified that `scripts/tests/test_track_gate.py` imports only the Python 3.12 standard library (no `yaml`), because `Test the track gate` runs before `Install pinned offline tools`.
4. Non-blocking P2 #2 (Section 4.1): added ambiguous or invalid `**Track:**` values to the `G5` summary in `docs/agents/factory.md` so it matches `docs/agents/factory-merge-autonomy.md`.

