# lean-planning contract-grade plan

Revision: 2
Issue: #1131 ("Factory: lean data-grounded planning and implementation autonomy within outcome intent")
Base commit: `9162c07cd9f5e495638846c5af1f658560d592d4`
Pull requests (ordered split):
1. `plan-preflight-tooling` -- Deterministic plan pre-check validator, ADR path-mode lookup, strict single-plan docs check, tests, and CI wiring.
2. `lean-planning-governance` -- Governance and skill updates for planner/control engineering authority, empirical pre-flight checks, throwaway scratch verification, lean test-behavior pinning and non-protected coupled-file stop rule, mandatory preflight enforcement, and updated startup read budgets.

## Goal and authority

### Authorities in creation order

1. Issue #1131 body (`2026-12-30T21:18:11Z`, authored by `haripraghash-bot`, `author_association: MEMBER`, trusted). Not a child issue; no parent items.
2. Comments on issue #1131: 0 comments (`scripts/decision-log.py --issue 1131` reported 0 decision or approval comments; `scripts/issue-context.py catchup --issue 1131 --role planning` complete).

### Binding issue outcome (quoted verbatim)

> Issues state only the problem, desired outcome, and acceptance criteria, while planners and control sessions own the engineering, edge-case, contract, and test decisions needed to achieve that outcome without escalating to Hari unless a choice alters the scientific question, public claim truthfulness, hard safety boundaries, or spend. Before an independent AI plan check runs, plans verify empirical assumptions against existing repository or run records (and optional throwaway scratch execution), pass deterministic reading-coverage, decision-record, and documentation validation, and stay concise by pinning external contracts, invariants, timing bounds, and behaviors to test rather than literal unit-test values or rigid test-file guesses.

### Binding acceptance criteria (quoted verbatim)

> - [ ] An engineering choice or edge-case refinement that serves an approved issue outcome without changing scientific hypotheses, public claim accuracy, safety boundaries, or spend is decided by the planner or control session with recorded evidence and judged by the plan checker on technical merit rather than flagged as an authority gap.
> - [ ] Every timing, backlog, count, or historical-data assumption in a plan is checked by a read-only query against existing run artifacts or repository records before the first AI plan check runs, or explicitly stated as unmeasured where no record exists.
> - [ ] Planners may test throwaway scratch edits outside tracked branches during planning so coupled compilation and architecture tests are discovered before scope is proposed.
> - [ ] Plans pin outcomes, cross-component contracts, scenario timing math, safety and spend bounds, and required test behaviors, and no longer stop implementation solely because an unpredicted coupled test or non-protected internal file requires updating to satisfy existing checks, or because unit-test literal fixture values were left to code and review gates.
> - [ ] A deterministic pre-check validation blocks pushing a plan revision or starting an AI plan check when reading-list entries are missing or unresolved, applicable decision records were not listed, required sections or check answers are absent, or documentation formatting and link checks fail.
> - [ ] Agent authority never permits changing a scientific hypothesis, altering a public claim, relaxing a safety or verification gate, or authorizing new spend without Hari's explicit decision.
> - [ ] Existing open issue #902 is not closed or rewritten without Hari's explicit decision.

### Acceptance-criteria mapping

- AC1 (planner/control engineering authority, technical-merit plan checks): PR 2 (`R2.1`, `R2.2`, `R2.3`, `R2.5`).
- AC2 (empirical pre-flight verification of assumptions): PR 2 (`R2.1`, `R2.4`, `R2.5`).
- AC3 (optional throwaway scratch edits outside tracked branches): PR 2 (`R2.1`, `R2.4`).
- AC4 (lean pinning of contracts/invariants/timing/test behaviors and non-protected coupled-file stop rule): PR 2 (`R2.1`, `R2.6`, `R2.7`, `R2.8`).
- AC5 (deterministic pre-check validation blocking push and AI plan check): PR 1 (`R1.1` to `R1.12`) and PR 2 (`R2.1`, `R2.4`, `R2.5`).
- AC6 (Hari's reserved boundary never relaxed): PR 1 (`R1.11`, Invariants) and PR 2 (`R2.1`, `R2.2`, `R2.3`, Invariants).
- AC7 (issue #902 untouched): Invariants across both PRs.

## Scope

This issue splits into two ordered pull requests under `docs/agents/factory.md` "Item lifecycle" step 3 "Split by scope". PR 1 delivers the standalone, tested deterministic pre-check tooling and CI test step; PR 2 depends on PR 1 merging to `main` first and updates the governance documents, skills, and startup read budgets to enforce the new planning and implementation model. Both PRs touch Hari-only class `H2` paths (`scripts/`, `.github/workflows/`, `docs/engineering/`, `docs/agents/`, `.agents/skills/`), so Hari reviews and merges each PR.

### PR 1: `plan-preflight-tooling`

Files allowed to change (8 class `H2` Hari-only paths plus 1 unprotected workflow-hash test file):
- `scripts/adr-reading.py` (modified; class `H2`)
- `scripts/check-docs.mjs` (modified; class `H2`)
- `scripts/plan-preflight.py` (added; class `H2`)
- `scripts/tests/test_plan_preflight.py` (added; class `H2`)
- `scripts/tests/test_review_reading.py` (modified; class `H2`)
- `scripts/tests/docs-check.test.mjs` (modified; class `H2`)
- `docs/engineering/documentation-checks.md` (modified; class `H2`)
- `.github/workflows/dotnet-verification.yml` (modified; class `H2`)
- `infra/scripts/phase/tests/test_workflow.py` (modified; unprotected -- update only the `.github/workflows/dotnet-verification.yml` SHA-256 pin and comment on line 1255)

Size estimate (estimate, basis: existing sizes of `scripts/plan-reading.py` at 288 lines, `scripts/adr-reading.py` at 314 lines, `scripts/check-docs.mjs` at 50 lines, and `scripts/tests/test_plan_reading.py` at 246 lines on `9162c07cd9f5e495638846c5af1f658560d592d4`, dated 2027-01-01): 9 files, roughly 700 to 1,000 changed lines (including tests).

### PR 2: `lean-planning-governance`

Predecessor: PR 1 (`plan-preflight-tooling`) merged to `main`.

Files allowed to change (all 10 class `H2` Hari-only):
- `docs/agents/factory.md` (modified)
- `docs/agents/factory-planning.md` (modified)
- `docs/agents/factory-control.md` (modified)
- `docs/agents/pull-requests.md` (modified)
- `.agents/skills/plan-pr/SKILL.md` (modified)
- `.agents/skills/plan-check/SKILL.md` (modified)
- `.agents/skills/implement-plan/SKILL.md` (modified)
- `.agents/skills/control-session/SKILL.md` (modified)
- `.agents/skills/repo-review/SKILL.md` (modified)
- `docs/engineering/startup-budgets.md` (modified)

Size estimate (estimate, basis: targeted rule edits across 9 governance/skill files plus measured budget updates in `docs/engineering/startup-budgets.md` on `9162c07cd9f5e495638846c5af1f658560d592d4`, dated 2027-01-01): 10 files, roughly 210 to 400 changed lines.

### Paths and items that must not change

- `AGENTS.md` and `CLAUDE.md` (kept untouched; `AGENTS.md` already measures 14,378 bytes vs the 14,085-byte advisory limit in `scripts/docs-rules.mjs`).
- `scripts/plan-scope-gate.py` (Gate G6 stays untouched; no verification gate is relaxed).
- `scripts/plan-reading.py` (existing exit-0 reporting contract stays untouched; `scripts/plan-preflight.py` consumes its output and enforces strict failure).
- `scripts/startup-bytes.py`, `scripts/docs-rules.mjs`, `scripts/docs-skip-gate.py`, `scripts/workflow-gate.py`, `scripts/azure-trigger-gate.py`, `scripts/check-tests.py`, `scripts/check-verifier-tests.py`, `scripts/mutation-gate-inputs.py`, `scripts/build-file-gate.py`, `scripts/codex-review-gate.py`, `scripts/review-reading.py`.
- `package.json` and `package-lock.json` (no new Node packages or dependency changes).
- `docs/adr/`, `docs/blueprint.md`, `scenarios/`, `results/`, `src/`, `tests/`, `charts/`, `infra/persistent/`, `infra/cluster/`, `infra/ephemeral/`, `infra/scripts/` (except the `.github/workflows/dotnet-verification.yml` SHA-256 pin in `infra/scripts/phase/tests/test_workflow.py` in PR 1), `.github/CODEOWNERS`, `.claude/`, `.codex/`.
- Existing open issue #902 (must not be closed, edited, or rewritten).

## External contracts

### C1.1: `scripts/adr-reading.py --paths-stdin` (PR 1)

Extends `scripts/adr-reading.py` with a path-list mode so preflight can determine applicable ADRs from `docs/adr/review-map.md` before any implementation diff exists:

- CLI flags:
  - Existing diff modes unchanged: `--comparison <REV> (--reviewed <REV> | --staged) [--main-rev <REV>]`.
  - New path-list mode: `--paths-stdin [--main-rev <REV>]`.
  - `--paths-stdin` joins the mutually exclusive mode group with `--reviewed` and `--staged`.
  - `--comparison` becomes optional in `argparse`, then validated in `parse_args`: required (exit `2`) for `--reviewed` and `--staged`; rejected (exit `2`) when combined with `--paths-stdin`.
- Stdin format:
  - UTF-8 lines, one repository-relative file path per line. Blank or whitespace-only lines are ignored; trailing `\r` is stripped; duplicate paths are deduplicated preserving sorted processing order in `select`.
  - Any path containing `\0`, leading `/`, trailing `/`, `//`, `\\`, or `.` / `..` path segments fails with exit `2` (`adr-reading: error: invalid path ...; read every record in docs/adr/`).
  - If stdin yields zero paths, exit `1` with `adr-reading: error: no file changed; read every record in docs/adr/`.
- Blob lookup and selection:
  - Resolves `--main-rev` (default `origin/main`) to `main_sha`.
  - For each input path `p`, queries `git ls-tree -z --full-tree <main_sha> -- <paths>`. If `p` is a regular blob (`kind == "blob"` and `mode != "160000"`), sets `changed[p] = (blob_id, None)`; if `p` does not yet exist at `main_sha` (a planned new file) or is not a blob, sets `changed[p] = (None, None)`.
  - Calls the existing `main_files`, `read_blobs`, `parse_record_rows`, `parse_path_rows`, and `select` unchanged, and emits the exact same stdout format (`read <K> of <N> records, <B> bytes, from <main_sha>` followed by `docs/adr/ADR-<NNN>.md\t<size> bytes\t<reason>` rows, or `read 0 of <N> records` followed by `none\t...` rows).
- Exit codes: `0` success, `1` no paths supplied, `2` usage error / invalid path / unknown `--main-rev`, `3` git or review-map failure.

### C1.2: `scripts/check-docs.mjs --frail --plan <PLAN> --plan-rev <SHA>` (PR 1)

Extends `scripts/check-docs.mjs` with a single-plan git-blob validation mode while keeping zero-argument `npm run check:docs` completely unchanged:

- CLI modes:
  - No arguments: exact existing full-repository advisory scan (`frail: false`, exits `0` on warnings).
  - Plan mode: `--plan <PLAN> --plan-rev <SHA> [--frail]`.
  - Validation (exit `2`, single line to stderr starting `check-docs: error: `): unknown flag, duplicate flag, missing flag value, `--plan` without `--plan-rev`, `--plan-rev` without `--plan`, `--frail` without `--plan`, or invalid `<PLAN>` (must be a clean repository-relative path with no `\0`, leading `/`, trailing `/`, `//`, `\\`, `.` or `..` segments, ending in `.md` case-insensitively).
- Git blob read (no working-tree checkout required):
  - Resolves `<SHA>` via `git rev-parse --verify --quiet --end-of-options <SHA>^{commit}` (failure -> exit `2`).
  - Verifies `git cat-file -t <commit>:<PLAN>` equals `blob` (failure -> exit `2`).
  - Reads `git show <commit>:<PLAN>` and decodes strictly as UTF-8 (`TextDecoder('utf-8', {fatal: true})`; decode failure -> exit `2`).
- Engine execution and message isolation:
  - Passes `files: [new VFile({cwd: root, path: resolve(root, planPath), value: planText})]` to `unified-engine` (`rcPath: resolve(root, '.remarkrc.mjs')`, `detectConfig: false`, `detectIgnore: false`, `out: false`, `output: false`, `frail: false`, `silent: true`).
  - Because `remark-validate-links` transitively adds linked target files (such as `AGENTS.md`) to the `fileSet` to verify cross-file headings, the callback locates only the target `VFile` where `resolve(root, file.path) === resolve(root, planPath)` and inspects ONLY `target.messages` sorted by `reportOrder`. Findings on transitively loaded linked files never fail the plan.
  - Prints each message in `target.messages` as `<planPath>:<line>:<column> <error|warning> <reason> (<ruleId>)` to stdout (using `0` when line or column is unset, and `msg.ruleId || msg.source || 'remark'`), followed by deduplicated `check-docs: rule <id>: ...` and `check-docs: fix <id>: ...` lines for distinct known `ruleId` values in `reportOrder`.
- Exit codes in plan mode:
  - `0`: zero messages (or non-fatal warnings only when `--frail` is omitted). Prints `Documentation scan completed for <PLAN> at <commit>.`.
  - `1`: at least one fatal message, or at least one warning when `--frail` is passed.
  - `2`: usage error, invalid git commit/blob/UTF-8, or engine/configuration error.

### C1.3: `scripts/plan-preflight.py` (PR 1)

Standalone read-only Python 3 standard-library CLI script that validates a contract-grade plan commit before push or AI plan check.

- Usage:
  `python3 -I scripts/plan-preflight.py <PLAN> --plan-rev <SHA> [--rev <REV>] [--docs-runner <PATH>]`
  - `<PLAN>`: repository-relative path of the plan file.
  - `--plan-rev <SHA>`: required commit rev holding the plan file (e.g., `HEAD` before push or pushed commit SHA during check).
  - `--rev <REV>`: optional commit rev against which repo files and `docs/adr/review-map.md` are read (default: the `base` SHA in the plan's `reading-list` block).
  - `--docs-runner <PATH>`: optional path to an executable replacing `[node, scripts/check-docs.mjs]`, invoked directly without a shell as `[runner, "--frail", "--plan", plan, "--plan-rev", plan_sha]` (for offline deterministic unit testing in environments without `node_modules`).
- Canonical contract-grade plan `##` sections (13 required, matched outside backtick/tilde fenced code blocks, ignoring optional leading `\d+[A-Za-z]?\.\s+`, case-insensitive):
  1. `Goal and authority`
  2. `Scope`
  3. `External contracts`
  4. `Requirements`
  5. `Invariants and safety rules`
  6. `Test map`
  7. `Deployment assumptions`
  8. `Acceptance commands`
  9. `Plan-check questions`
  10. `Sources`
  11. `Reading list`
  12. `Open questions for Hari`
  13. `Stop rule`
- Plan-check question answer grammar inside `Plan-check questions` (outside fenced code blocks):
  - Each answer opens on a line matching `^(?:[-*]\s+|###\s+)?(?:\*\*)?\(([a-f])\)(?:\*\*)?(?:[:.\s]+(.*))?$`.
  - All six lowercase letters `a`, `b`, `c`, `d`, `e`, `f` must each appear exactly once and have non-empty answer text either in group 2 on the same line or on at least one non-empty line before the next `(a)` to `(f)` opener or next `## ` heading.
- Enforced checks (numbered list):
  1. **Readable UTF-8 plan blob** (`plan-unreadable`, exit `2`): resolve `--plan-rev` (and `--rev` if given) as valid commits; verify `<plan_sha>:<PLAN>` is a valid UTF-8 git blob.
  2. **Valid reading-list block** (`reading-list-invalid`, exit `1`): run `python3 -I scripts/plan-reading.py <PLAN> --plan-rev <plan_sha>` (plus `--rev <rev_sha>` when `--rev` is passed). Nonzero exit emits `reading-list-invalid` with `plan-reading.py`'s stderr line and skips checks 3, 4, and 5 while still running checks 6, 7, and 8 so all deterministic findings are reported in one pass.
  3. **Zero unlisted tracked files** (`reading-list-unlisted`, exit `1`): locate the tail `== unlisted ==`, `== unresolved ==`, and `== summary ==` section headers by scanning backwards from the end of `plan-reading.py` stdout for exact whole lines (so a cited file containing literal `== unlisted ==`, such as `scripts/plan-reading.py` itself, cannot confuse the parser); every line between `== unlisted ==` and `== unresolved ==` emits one `reading-list-unlisted` finding naming the path and plan line.
  4. **Zero unresolved, duplicate, or malformed reading-list entries** (`reading-list-unresolved`, exit `1`): every line between `== unresolved ==` and `== summary ==` emits one `reading-list-unresolved` finding naming the plan line, entry, and reason.
  5. **All applicable decision records listed** (`adr-missing`, exit `1`; `adr-check-failed`, exit `2`): collect all `change <path>` entries from the `reading-list` block that (i) satisfy `C1.1`'s clean repository-relative path syntax (no `\0`, leading `/`, trailing `/`, `//`, `\\`, or `.`/`..` segments) and (ii) were not reported under `== unresolved ==` by `plan-reading.py` (so an invalid or duplicate `change` entry is reported only as exit `1` `reading-list-unresolved` by check 4 rather than causing exit `2` `adr-check-failed`), deduplicated. If non-empty, run `python3 -I scripts/adr-reading.py --paths-stdin --main-rev <effective_rev>` with those paths on stdin. Exit code other than `0` emits `adr-check-failed` (exit `2`). For each `docs/adr/ADR-<NNN>.md\t...` output row, verify `(?<![A-Za-z0-9_])ADR-<NNN>(?![0-9])` appears in the plan text outside the `reading-list` block; absence emits `adr-missing` with the ADR file and reason from `adr-reading.py`.
  6. **All 13 canonical sections present, unique, and non-empty** (`missing-section`, `duplicate-section`, `empty-section`, exit `1`): verify each canonical heading appears exactly once outside fenced code blocks and has at least one non-empty line before the next `## ` heading.
  7. **All six plan-check question answers `(a)` to `(f)` present, unique, and non-empty** (`missing-check-answer`, `duplicate-check-answer`, `empty-check-answer`, exit `1`): when `Plan-check questions` exists uniquely, verify each of `a` through `f` appears once with non-empty text.
  8. **Strict documentation formatting and link check passes** (`docs-check-failed`, exit `1`; `docs-check-unavailable`, exit `2`): run `node scripts/check-docs.mjs --frail --plan <PLAN> --plan-rev <plan_sha>` (or `--docs-runner`). Exit `0` passes; exit `1` emits `docs-check-failed` with the reported findings; missing binary (`FileNotFoundError`) or any other exit code (including missing `node_modules` module load failure) emits `docs-check-unavailable` (exit `2`) telling the operator to run `npm ci --ignore-scripts`.
- Output format:
  - Every output line starts with `plan-preflight: `.
  - On pass (exit `0`):
    `plan-preflight: PASS plan=<PLAN> rev=<plan_sha> base=<effective_rev> changes=<C> adrs=<A> sections=13/13 answers=6/6 docs=ok`
  - On findings (exit `1`): one `plan-preflight: FAIL <code>: <detail>` line per finding, followed by one `plan-preflight: rule <code>: docs/agents/factory-planning.md "Item lifecycle step 1: Plan and plan check"` and `plan-preflight: fix <code>: <remediation>` pair per distinct code, followed by `plan-preflight: FAIL findings=<N>`.
  - On operational/usage error (exit `2`): `plan-preflight: error: <detail>` on stderr (and any prior operational failure line). If both exit-1 plan findings and an exit-2 operational error (such as `docs-check-unavailable` or `adr-check-failed`) occur, exit `2` wins so an incomplete check never looks like a complete finding list.

### C1.4: Documentation contract, CI test wiring, and workflow hash pin (PR 1)

- `docs/engineering/documentation-checks.md` (`## Contract` and `## Boundaries`): document `node scripts/check-docs.mjs --frail --plan <PLAN> --plan-rev <SHA>` and note that single-plan `--frail` mode checks only the named plan blob while cross-file heading resolution still loads linked local Markdown files without attributing warnings in those linked files to the plan.
- `.github/workflows/dotnet-verification.yml` (`dotnet-verification` job, adjacent to `Test the plan reading wrapper`): add step `Test the plan preflight validator` running `python3 -I -m unittest discover -s scripts/tests -p test_plan_preflight.py -v`.
- `infra/scripts/phase/tests/test_workflow.py` (`B10AbruptWorkflowTests.BASE_WORKFLOWS`, line 1255): update the SHA-256 pin for `.github/workflows/dotnet-verification.yml` to the new workflow file's SHA-256 and note issue #1131 in the accompanying comment, keeping every other hash and assertion unchanged.

### C2.1: Owning governance rules (PR 2)

Each new or revised rule is stated once in its owning startup file and cited elsewhere:

1. `docs/agents/factory.md` (`## Outcome responsibility`, `### Act or ask`):
   - **Hari's reserved boundary (single canonical owner):** State the 5-clause `Hari's reserved boundary` once here (in `docs/agents/factory.md`, which is already listed in the startup `reads` of all 12 `planning`, `plan-check`, `implementation`, and `control-session` cells in `docs/engineering/startup-budgets.md`, so zero rules move out of any role's startup reads): (a) changing a scientific hypothesis, expected outcome (`expected.yaml`), verdict rule, or public claim (`results/`, `README.md`, `docs/research/`, `docs/traces/`); (b) relaxing, raising, or removing a safety property (AGENTS.md hard safety rules), a verification gate, a ruleset rule, a cap, or a stop rule; (c) authorizing new spend or an unbudgeted, input-changing, or cap-raising Azure or paid-model run; (d) broadening the approved issue outcome itself, altering an ADR or a risk accepted by name, or contradicting an explicit `## Decision` or `## Approval` by Hari; (e) editing an unlisted protected path (`H1` to `H4`, `H-unmatched`, `/scenarios/`, `A1` to `A4`) or claiming merge authority over a Hari-only path.
2. `docs/agents/factory-planning.md` (`## Item lifecycle step 1: Plan and plan check`):
   - **Planner engineering authority:** State that within an issue's approved `Outcome` and `Acceptance criteria` (or `Outcome read from the issue:` when neither heading exists), the planner owns engineering choices, edge-case refinements, internal contracts, requirements, and test designs that serve that outcome, backed by recorded evidence, provided nothing crosses `Hari's reserved boundary` (`docs/agents/factory.md` "Outcome responsibility", "Act or ask").
   - **Question (b):** Revise so an engineering choice or edge-case refinement serving the approved outcome within planner authority (with recorded evidence) is judged on technical merit (correctness, evidence, fit with surrounding code, ADRs, and routes) rather than flagged as an authority gap; broadening the outcome itself, dropping a qualifier or condition of an explicit authority requirement, or crossing `Hari's reserved boundary` without Hari's decision remains a blocking finding.
   - **Empirical assumptions:** Require every timing, backlog, count, artifact-shape, or historical-data assumption in a plan to be checked before the first AI plan check by a read-only query against existing repository records or existing GitHub Actions run records/logs/artifacts (within AGENTS.md hard safety rules 3 and 12), recording command/endpoint, commit SHA or run/job/artifact ID, date, and observed result -- or explicitly stated as `unmeasured (no record exists)` with attempted reads and classified under `Deployment assumptions`. Unchecked assumptions or claims unsupported by the cited query are blocking findings. (`Live facts` and `Limits on recorded evidence` stay in full.)
   - **Allowed read-only scripts in `plan-check`:** Add `scripts/plan-preflight.py` to the read-only sentence in step 1 so `Running scripts/plan-preflight.py, scripts/plan-reading.py, scripts/doc-section.py or scripts/pin-search.py is a read, not a run of code.`
   - **Deterministic pre-check validation:** Mandate running `python3 -I scripts/plan-preflight.py <plan path> --plan-rev <SHA>` (adding `--rev <main SHA>` when `main` moved past `base`) before pushing any plan revision and before starting an AI plan check. In `plan-pr`, install `node_modules` via `npm ci --ignore-scripts` if absent before running preflight, and do not push or post/edit the pointer comment while `plan-preflight.py` exits nonzero (`1` or `2`). In read-only `plan-check`, distinguish exit `1` from exit `2`: on exit `1` (deterministic plan findings), stop before the AI review pass and post `## Plan check` listing the preflight findings under `Blocking findings:`; on exit `2` (operational or environment unavailability, such as `docs-check-unavailable` when `node_modules` is absent in a read-only checkout), do NOT post a `## Plan check` rejection (so a valid plan is neither rejected nor charged against the 2-check cap for a checker environment gap) and instead report or hand off the operational/environment block so the prerequisite is restored before checking. Remove unlisted reading-list paths from `Non-blocking plan findings:` since `scripts/plan-preflight.py` now blocks them deterministically (keep `Non-blocking plan findings:` for over-pinned surrounding text).
3. `docs/agents/factory-planning.md` (`## Contract-grade plans and plan-check subagents`):
   - **Optional throwaway scratch edits:** Preserve the rule that planning commits no code changes to `main` or any tracked branch (the plan branch holds only `items/<issue>/plan-<short name>.md`) and opens no pull request, while permitting optional throwaway scratch edits in a temporary directory or detached scratch worktree outside tracked branches to test compilation, analyzer, and architecture-test couplings before proposing scope, discarded before committing or pushing so the repository working tree and branch list stay clean.
   - **What a plan pins vs leaves to implementation:** Pin outcomes, cross-component/external contracts (wire/JSON formats, failure names, stage names, configuration keys, CLI flags, Kafka client settings, published/contract wording, verifier predicates), scenario timing math and bounds (`Repeat timeline:` when applicable), invariants, safety and spend bounds, protected paths in scope, and required test behaviors and boundary conditions (with literal values only where fixed by an external contract, wire format, failure code, or verifier predicate). Leave code text, method bodies, private names, internal file structure, and unit-test literal fixture values not fixed by an external contract to implementation and code/review gates.
   - **Canonical 13 `##` sections:** List the exact 13 section headings checked by `scripts/plan-preflight.py` (`Goal and authority`, `Scope`, `External contracts`, `Requirements`, `Invariants and safety rules`, `Test map`, `Deployment assumptions`, `Acceptance commands`, `Plan-check questions`, `Sources`, `Reading list`, `Open questions for Hari`, `Stop rule`, plus `Deferred work` when applicable).
   - **Scope and Stop rule:** `Scope` lists a closed set of protected paths (`H1` to `H4`, `H-unmatched`, `/scenarios/`, `A1` to `A4`), planned non-protected paths, and paths that must not change. The implementer stops and hands off when it needs to change a pinned external contract, a requirement, an invariant, a safety or spend bound, or any protected path outside Scope. It does not stop solely because an unpredicted coupled non-protected test (outside `tests/Parchwell.Verifier*/`) or non-protected internal file requires updating to satisfy existing compilation, analyzer, architecture, or regression checks, or because unit-test literal fixture values were left to code and review gates -- provided no pinned contract, requirement, invariant, safety/spend bound, or test-weakening gate (G5) is violated, and each unpredicted coupled non-protected file update is recorded (path, reason, check satisfied) in PR implementation notes. Explicitly note that when a PR also touches an admitted `A1` to `A4` path, Gate G6 (`scripts/plan-scope-gate.py`) checks every changed file against the approved plan's `reading-list` `change` entries and routes unlisted files to Hari unless the plan is amended or split.
   - **Open questions for Hari:** Planners decide engineering choices and edge-case refinements within planner authority with recorded evidence; list under `Open questions for Hari` only unresolved choices crossing `Hari's reserved boundary` (`docs/agents/factory.md` "Outcome responsibility", "Act or ask") or remaining materially uncertain after required reads (or `None`).
4. `docs/agents/factory-control.md` (`### Engineering choices`):
   - Allow the control session of an issue to decide a plan-check finding or question from a planning or implementing session on an engineering choice, edge-case refinement, internal contract, requirement, non-gate timeout/failure name/internal policy value, or test behavior of an unapproved contract-grade plan (or non-contract implementation question), backed by recorded evidence, when it serves the approved issue outcome and crosses nothing in `Hari's reserved boundary` (`docs/agents/factory.md` "Outcome responsibility", "Act or ask"), does not amend an already-approved plan, and stays within existing control-session limits (no `## Approval`, no merge, no gate/cap relaxation, no new spend).

### C2.2: Citing skills, pull-request handover, and startup read budgets (PR 2)

- `.agents/skills/control-session/SKILL.md` (`## Act or ask`): replace the `#404` ask list's blanket exclusion of non-gate internal timeouts, failure names, policy values, and protocol sequences with a citation to `Hari's reserved boundary` in `docs/agents/factory.md` "Outcome responsibility" ("Act or ask") and `docs/agents/factory-control.md` "Engineering choices" (without duplicating the 5-clause boundary text), while keeping the control-role-specific exclusions (posting `## Approval`, merging, waiving/changing a gate or cap, unbudgeted/retry/input-changing Azure runs, and reserved plans under `docs/agents/factory-control.md` "Plan approval"). Keep the first non-empty body line's file list unchanged.
- `.agents/skills/plan-pr/SKILL.md` (`## Steps` step 3, `## Trying the draft`, `## Plan rules` rule 8): cite `docs/agents/factory-planning.md` for planner engineering authority, empirical assumption queries, optional throwaway scratch edits outside tracked branches (discarded before committing/pushing), canonical 13 sections and test-behavior pinning, and mandatory pre-push `python3 -I scripts/plan-preflight.py <plan path> --plan-rev HEAD` gate (ensuring `node_modules` is installed via `npm ci --ignore-scripts` if absent, and blocking push/pointer comment on exit `1` or `2`). Keep the first non-empty body line's file list unchanged.
- `.agents/skills/plan-check/SKILL.md` (`## Steps` steps 2 and 3): run `python3 -I scripts/plan-preflight.py <plan path> --plan-rev <commit SHA>` (with `--rev <main SHA>` if `main` moved past `base`) before `scripts/plan-reading.py`; on exit `1`, stop and post `## Plan check` with the deterministic preflight findings under `Blocking findings:`; on exit `2` (operational/environment error such as `docs-check-unavailable`), do not post a `## Plan check` rejection and instead report/hand off the environment block; on exit `0`, run `scripts/plan-reading.py` and apply technical-merit review of planner engineering choices, empirical-assumption checks, and test-behavior checks per `docs/agents/factory-planning.md`. Keep the first non-empty body line's file list unchanged.
- `.agents/skills/implement-plan/SKILL.md` (`## Steps` step 2): cite the updated stop rule in `docs/agents/factory-planning.md` "Contract-grade plans and plan-check subagents" and record each unpredicted coupled non-protected file update (path, reason, check satisfied) in PR implementation notes. Keep the first non-empty body line's file list unchanged.
- `.agents/skills/repo-review/SKILL.md` (`## Steps` step 4): verify recorded unpredicted coupled non-protected file updates against the stop rule in `docs/agents/factory-planning.md` "Contract-grade plans and plan-check subagents" (confirming no protected path, contract, requirement, invariant, safety/spend bound, or test-weakening rule was violated). Keep the first non-empty body line and `| anything |` rubric row unchanged.
- `docs/agents/pull-requests.md` (`## Rules` rule 8): include unpredicted coupled non-protected file updates alongside required implementer choices and fixture-change explanations supplied to the cold reviewer and recorded in PR implementation notes.
- `docs/engineering/startup-budgets.md`: update every affected cell `budget` in the JSON block to the exact value reported by `python3 -I scripts/startup-bytes.py measure --rev HEAD` so `python3 -I scripts/startup-bytes.py check --rev HEAD` exits `0`.

## Requirements

### PR 1 (`plan-preflight-tooling`)

- **R1.1** WHEN `scripts/adr-reading.py --paths-stdin [--main-rev <REV>]` receives one or more valid repository-relative paths on stdin, THEN it resolves existing blobs at `--main-rev`, treats absent paths as `(None, None)`, selects applicable ADRs via `docs/adr/review-map.md` and `select`, prints the standard `adr-reading.py` output, and exits `0`.
- **R1.2** WHEN `scripts/adr-reading.py --paths-stdin` receives zero non-blank lines on stdin, THEN it prints `adr-reading: error: no file changed; read every record in docs/adr/` to stderr and exits `1`.
- **R1.3** WHEN `scripts/adr-reading.py` is called with `--paths-stdin` combined with `--comparison`, `--reviewed`, or `--staged`, OR with an invalid path on stdin (absolute, trailing slash, `..`, `.`, `\\`, `//`, or `\0`), OR with `--reviewed`/`--staged` without `--comparison`, THEN it prints an `adr-reading: error:` line to stderr and exits `2`.
- **R1.4** WHEN `scripts/check-docs.mjs --frail --plan <PLAN> --plan-rev <SHA>` runs on a valid UTF-8 Markdown blob at `<SHA>:<PLAN>` with zero findings on that plan file (even when a linked repository file such as `AGENTS.md` has a pre-existing warning), THEN it prints `Documentation scan completed for <PLAN> at <commit>.` and exits `0`.
- **R1.5** WHEN `scripts/check-docs.mjs --frail --plan <PLAN> --plan-rev <SHA>` finds non-ASCII punctuation, a broken local file link, a broken local or cross-file heading link, a duplicate or undefined `ADR-NNN`/`S<N>` identifier, or an ordered-list numbering error in `<PLAN>`, THEN it prints each finding and its `check-docs: rule`/`fix` pointers and exits `1`.
- **R1.6** WHEN `scripts/check-docs.mjs` is invoked with invalid plan-mode flags (`--plan` without `--plan-rev`, `--plan-rev` without `--plan`, `--frail` without `--plan`, unknown flag, invalid `<PLAN>` path, unknown `<SHA>`, non-blob target, or invalid UTF-8), THEN it writes `check-docs: error: ...` to stderr and exits `2`; invoking it with no arguments preserves existing advisory behavior (`exit 0` on warnings).
- **R1.7** WHEN `scripts/plan-preflight.py <PLAN> --plan-rev <SHA>` runs on a valid contract-grade plan whose `plan-reading.py` output has `unlisted 0` and `unresolved 0`, whose applicable ADRs from `adr-reading.py --paths-stdin` are all cited as `ADR-<NNN>` outside the `reading-list` block, which contains all 13 canonical `##` sections uniquely and non-emptily, which contains all 6 non-empty answers `(a)` to `(f)` uniquely inside `Plan-check questions`, and whose docs check exits `0`, THEN it prints the `plan-preflight: PASS ...` line and exits `0`.
- **R1.8** WHEN `scripts/plan-reading.py` fails (exit nonzero), reports any `== unlisted ==` row, or reports any `== unresolved ==` row (missing heading/symbol, duplicate, or malformed entry), THEN `scripts/plan-preflight.py` emits `reading-list-invalid`, `reading-list-unlisted`, or `reading-list-unresolved` findings with rule/fix pointers and exits `1`.
- **R1.9** WHEN `scripts/adr-reading.py --paths-stdin` reports any applicable `docs/adr/ADR-<NNN>.md` whose `ADR-<NNN>` token is absent from the plan text outside the `reading-list` block, THEN `scripts/plan-preflight.py` emits `adr-missing` naming that ADR and reason and exits `1`; WHEN a `change <path>` entry fails `C1.1` path syntax or is reported under `== unresolved ==` by `plan-reading.py` (such as `change ../escape.py`), THEN Check 5 excludes that path so it produces exit `1` `reading-list-unresolved` rather than exit `2` `adr-check-failed`; WHEN the plan has zero valid resolved `change` entries, THEN zero ADRs are required from `change` paths; WHEN `adr-reading.py` fails operationally, THEN `scripts/plan-preflight.py` emits `adr-check-failed` and exits `2`.
- **R1.10** WHEN any of the 13 canonical `##` sections is missing, duplicated, or empty (ignoring headings inside backtick/tilde fences and optional leading `\d+[A-Za-z]?\.\s+`), OR any of `(a)` through `(f)` inside `Plan-check questions` is missing, duplicated, or empty, THEN `scripts/plan-preflight.py` emits the corresponding `missing-section`, `duplicate-section`, `empty-section`, `missing-check-answer`, `duplicate-check-answer`, or `empty-check-answer` finding and exits `1`.
- **R1.11** WHEN the docs check exits `1`, THEN `scripts/plan-preflight.py` emits `docs-check-failed` and exits `1`; WHEN the docs runner is missing or exits with any code other than `0` or `1` (including missing `node_modules`), THEN `scripts/plan-preflight.py` fails closed with `docs-check-unavailable` and exits `2` (taking precedence over exit `1` findings); WHEN CLI arguments, `--plan-rev`, `--rev`, or the plan blob are invalid/non-UTF-8, THEN it exits `2`.
- **R1.12** WHEN `.github/workflows/dotnet-verification.yml` runs on a pull request, push to `main`, or merge group, THEN the `dotnet-verification` job executes `python3 -I -m unittest discover -s scripts/tests -p test_plan_preflight.py -v`, `infra/scripts/phase/tests/test_workflow.py` holds the exact SHA-256 of the updated `.github/workflows/dotnet-verification.yml` (so `Lifecycle verification` passes), and `docs/engineering/documentation-checks.md` documents the new `check-docs.mjs` plan-mode contract.

### PR 2 (`lean-planning-governance`)

- **R2.1** WHEN a planner drafts a contract-grade plan under `docs/agents/factory.md` and `docs/agents/factory-planning.md`, THEN `docs/agents/factory.md` ("Outcome responsibility", "Act or ask") owns the single canonical 5-clause `Hari's reserved boundary`, and `docs/agents/factory-planning.md` establishes planner engineering authority within that boundary, technical-merit review under question (b), mandatory read-only empirical assumption queries (`Empirical assumptions`), optional throwaway scratch edits outside tracked branches, lean pinning of external contracts/invariants/timing/test behaviors, the 13 canonical `##` sections, the updated Stop rule for non-protected coupled files (with explicit Gate G6 note), `scripts/plan-preflight.py` in step 1's allowed read-only scripts list, and mandatory `scripts/plan-preflight.py` validation before push and before AI plan check (distinguishing exit `1` plan findings from exit `2` operational/environment blocks in read-only `plan-check`).
- **R2.2** WHEN a control session decides a finding or question under `docs/agents/factory-control.md` "Engineering choices", THEN it may decide engineering choices, edge-case refinements, internal contracts, requirements, non-gate internal timeouts/failure names/policy values, and test behaviors for an unapproved plan (or non-contract implementation question) with recorded evidence, while remaining barred from `Hari's reserved boundary` (`docs/agents/factory.md`), amending an already-approved plan, posting `## Approval`, or merging.
- **R2.3** WHEN `.agents/skills/control-session/SKILL.md` "Act or ask" is read, THEN its ask list cites `Hari's reserved boundary` in `docs/agents/factory.md` ("Outcome responsibility", "Act or ask") and `docs/agents/factory-control.md` "Engineering choices" so the longer-exclusion rule does not re-block non-gate internal engineering choices while keeping every reserved boundary and control-role exclusion intact.
- **R2.4** WHEN `.agents/skills/plan-pr/SKILL.md` is executed, THEN step 3, "Trying the draft", and "Plan rules" require ensuring `node_modules` is installed via `npm ci --ignore-scripts` (if absent) and running `python3 -I scripts/plan-preflight.py <plan path> --plan-rev HEAD` (blocking push and pointer comment on exit `1` or `2`), permit optional throwaway scratch edits outside tracked branches discarded before commit/push, and cite `docs/agents/factory-planning.md` for planner authority, empirical checks, and lean pinning.
- **R2.5** WHEN `.agents/skills/plan-check/SKILL.md` is executed on a contract-grade plan, THEN step 2 runs `python3 -I scripts/plan-preflight.py <plan path> --plan-rev <commit SHA>` (adding `--rev <main SHA>` if `main` moved past `base`) before `scripts/plan-reading.py`: on exit `1` it stops and posts `## Plan check` with the deterministic preflight findings under `Blocking findings:`; on exit `2` (operational/environment unavailability such as `docs-check-unavailable`) it posts no `## Plan check` rejection and instead reports/hands off the environment block; on exit `0` it runs `scripts/plan-reading.py` and step 3 applies technical-merit review of planner engineering choices, empirical-assumption checks, and test-behavior checks per `docs/agents/factory-planning.md`.
- **R2.6** WHEN `.agents/skills/implement-plan/SKILL.md` is executed, THEN step 2 applies the updated Stop rule in `docs/agents/factory-planning.md` (continuing on unpredicted coupled non-protected tests or internal non-protected files needed to satisfy existing checks, recording each update in PR implementation notes, and still stopping on any contract, requirement, invariant, safety/spend bound, or unlisted protected path).
- **R2.7** WHEN `.agents/skills/repo-review/SKILL.md` step 4 and `docs/agents/pull-requests.md` rule 8 are applied, THEN PR implementation notes supply unpredicted coupled non-protected file updates to cold review, and cold review verifies they alter no protected path, contract, requirement, invariant, safety/spend bound, or test strength.
- **R2.8** WHEN `python3 -I scripts/startup-bytes.py check --rev HEAD` runs on PR 2, THEN it exits `0` (`startup-bytes: PASS 15 cells`), with every affected cell budget in `docs/engineering/startup-budgets.md` matching `measure --rev HEAD` and zero `undeclared-read` findings.
- **R2.9** WHEN `docs/agents/factory-planning.md` retires unlisted reading-list paths from `Non-blocking plan findings:` in favor of `scripts/plan-preflight.py`, THEN no prose copy contradicting `scripts/plan-preflight.py` remains in the changed files, and no rule is moved out of startup files into an uncounted file.

### Standing fixture rule (`plan-pr` Plan rule 2)

When an existing test's fixture is rejected by a new or tightened check introduced by this plan, the implementer does exactly one of:
- (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises;
- (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce.

The rule never permits removing a case, loosening an assertion, or changing a check. The PR implementation notes list each change with the check that forces it, and cold review and Codex review check each listed change (modeled on #404 decision 6830544567 point 2).

## Invariants and safety rules

- **Hari's reserved boundary (AC6):** Neither PR permits any agent or control session to change a scientific hypothesis, edit `expected.yaml`, verdicts, or `results/`, relax or remove any hard safety rule (AGENTS.md hard safety rules 1 to 12), relax any verification gate (G1 to G7, `startup-bytes.py`, `azure-trigger-gate.py`, `dispatch-budget-gate.py`), authorize new spend or Azure dispatches, or merge any Hari-only path.
- **Issue #902 preserved (AC7):** Neither PR nor any implementation session closes, edits, or rewrites existing open issue #902.
- **No new spend or Azure reachability:** Neither PR adds or modifies any Azure-reaching workflow, secret, OIDC permission, or paid model call. `.github/workflows/dotnet-verification.yml` keeps its exact existing triggers (`pull_request`, `push` on `main`, `merge_group`, `workflow_dispatch`) and zero Azure credentials (AGENTS.md hard safety rules 8 and 9).
- **Read-only deterministic tooling:** `scripts/plan-preflight.py`, `scripts/adr-reading.py --paths-stdin`, and `scripts/check-docs.mjs --frail --plan --plan-rev` write no repository files, make no network or GitHub API calls, and fail closed on missing dependencies or unreadable inputs.
- **Decision records checked (`docs/adr/review-map.md`):**
  - PR 1 applicable ADRs computed by `adr-reading.py` logic on `9162c07cd9f5e495638846c5af1f658560d592d4`: ADR-001, ADR-002, ADR-003, ADR-004, ADR-005, ADR-006, ADR-007, ADR-008, ADR-009, ADR-010, ADR-011, ADR-012, ADR-013, ADR-014, ADR-015, ADR-016, ADR-017, ADR-018, ADR-019, ADR-020, ADR-021, ADR-022, ADR-023, ADR-024 (24 records; triggered by `.github/workflows/dotnet-verification.yml`, `docs/engineering/documentation-checks.md`, `ADR-001` in `scripts/tests/docs-check.test.mjs`, `ADR-009` in `scripts/tests/test_review_reading.py`, and unchecked `ADR-022` hash on `main`). None is contradicted: `expected.yaml` and scenario data stay untouched (ADR-014), Codex review and cross-vendor merge gates stay unchanged (ADR-018), no production .NET code changes (ADR-019, ADR-020), and Azure dispatch gating stays unchanged (ADR-023).
  - PR 2 applicable ADRs computed by `adr-reading.py` logic on `9162c07cd9f5e495638846c5af1f658560d592d4`: ADR-003, ADR-004, ADR-005, ADR-006, ADR-007, ADR-010, ADR-011, ADR-012, ADR-014, ADR-015, ADR-016, ADR-017, ADR-018, ADR-019, ADR-020, ADR-021, ADR-022, ADR-023, ADR-024 (19 records). None is contradicted: every scenario prediction/protection rule (ADR-014), cross-vendor review and plan-based model rule (ADR-018), and Azure dispatch budget gate rule (ADR-023) remains strictly preserved.

## Test map

### PR 1 (`plan-preflight-tooling`)

| Req | Named test and file | Inputs and boundaries | Literal expected result |
|---|---|---|---|
| R1.1 | `AdrReadingTests.test_paths_stdin_existing_and_new_files` in `scripts/tests/test_review_reading.py` | Stdin with existing `setUp()` files (`src/special/had.txt` holding scope word `zebra`, `src/special/mentions.txt` naming `ADR-005`), absent planned new files (`src/new.cs`, `docs/design/new.md`), duplicate `src/new.cs`, and blank lines; `--main-rev <base>` | Exit `0`, stderr empty, stdout lists exact records `["001", "002", "003", "004", "005"]` matching `docs/adr/review-map.md` with exact byte total and header |
| R1.2 | `AdrReadingTests.test_paths_stdin_empty_exits_1` in `scripts/tests/test_review_reading.py` | Stdin `""` and `"   \n\n"` with `--paths-stdin --main-rev <base>` | Exit `1`, stdout empty, stderr `adr-reading: error: no file changed; read every record in docs/adr/` |
| R1.3 | `AdrReadingTests.test_paths_stdin_usage_and_invalid_paths` in `scripts/tests/test_review_reading.py` | `--paths-stdin --comparison <base>`; `--reviewed <rev>` without `--comparison`; stdin paths `/abs.py`, `dir/`, `a/../b.py`, `a//b.py`, `a\\b.py`, `a\0b.py` | Exit `2`, stdout empty, stderr starts with `adr-reading: error:` |
| R1.4 | `plan mode passes on clean committed blob even when linked AGENTS.md exceeds limit` in `scripts/tests/docs-check.test.mjs` | Temp git repo with oversized `AGENTS.md` (14,086 bytes), valid `docs/blueprint.md` defining `ADR-001` and `S1`, valid `docs/guide.md` with `## Target`, and committed `items/1/plan-test.md` (NOT checked out in working tree after checkout back to base) linking `[guide](../../docs/guide.md#target)` and `[agents](../../AGENTS.md)` with ASCII punctuation and `ADR-001` | Exit `0`, stdout contains `Documentation scan completed for items/1/plan-test.md at <sha>.`, no `agents-size` error or warning |
| R1.5 | `plan mode --frail fails on punctuation, broken local/heading links, undefined ids, and bad ordered list` in `scripts/tests/docs-check.test.mjs` | Separate committed plan blobs each introducing one defect: (a) non-ASCII quote `\u201cx\u201d`, (b) `[bad](../../missing.md)`, (c) `[bad](../../docs/guide.md#absent)`, (d) `ADR-999` and `S999`, (e) `1. a\n3. b` | Each case exits `1`, stdout includes the defect line and corresponding `check-docs: rule <id>:` and `check-docs: fix <id>:` lines (`punctuation`, `missing-file`, `missing-heading-in-file`, `undefined-id`, `ordered-list-numbering`) |
| R1.6 | `plan mode validates CLI flags, commit, blob, and UTF-8; default mode unchanged` in `scripts/tests/docs-check.test.mjs` | `--plan items/1/p.md` (missing `--plan-rev`); `--plan-rev HEAD` (missing `--plan`); `--frail` alone; `--unknown`; `--plan ../escape.md --plan-rev HEAD`; `--plan items/1/missing.md --plan-rev HEAD`; non-UTF-8 blob committed at `items/1/bad.md` | Each invalid call exits `2` with stderr starting `check-docs: error: `; existing zero-arg tests still exit `0` on warnings |
| R1.7 | `PlanPreflightTests.test_valid_plan_passes` in `scripts/tests/test_plan_preflight.py` | Temp git repo with `docs/adr/review-map.md`, `ADR-001`, `ADR-002`, tracked files, valid plan committed at `plan_sha` with all 13 canonical sections (testing both unnumbered and numbered `## 1. Goal and authority` forms), `(a)` to `(f)` answers, zero unlisted/unresolved reading-list entries, applicable `ADR-001` cited outside reading-list, and stub `--docs-runner` exiting `0` | Exit `0`, stderr empty, stdout `plan-preflight: PASS plan=items/1/plan-ok.md rev=<plan_sha> base=<base> changes=1 adrs=1 sections=13/13 answers=6/6 docs=ok` |
| R1.8 | `PlanPreflightTests.test_reading_list_invalid_unlisted_and_unresolved` in `scripts/tests/test_plan_preflight.py` | Four commits: (a) missing reading-list block plus missing `Stop rule` (confirming checks 6 to 8 still run alongside `reading-list-invalid`); (b) prose citing tracked `docs/other.md` absent from reading-list; (c) reading-list with nonexistent heading, duplicate entry, and malformed line; (d) valid plan citing a file whose content includes the literal text `== unlisted ==` | (a) to (c) exit `1` with `reading-list-invalid` (+ `missing-section`), `reading-list-unlisted`, and `reading-list-unresolved` plus matching `rule`/`fix` lines; (d) exits `0` |
| R1.9 | `PlanPreflightTests.test_applicable_adrs_missing_zero_changes_and_error` in `scripts/tests/test_plan_preflight.py` | (a) `change src/a.cs` requiring `ADR-001` omitted outside reading-list (including negative boundary where `ADR-001` appears only inside the reading-list block); (b) invalid `change ../escape.py` entry in `reading-list`; (c) plan with 0 valid `change` entries; (d) broken `docs/adr/review-map.md` causing `adr-reading.py` exit `3` | (a) Exit `1` with `plan-preflight: FAIL adr-missing:`; (b) Exit `1` with `reading-list-unresolved` and NOT exit `2` `adr-check-failed`; (c) Exit `0` with `changes=0 adrs=0`; (d) Exit `2` with `adr-check-failed` |
| R1.10 | `PlanPreflightTests.test_sections_and_plan_check_answers_boundaries` in `scripts/tests/test_plan_preflight.py` | (a) Missing `Stop rule` (plus a `## Stop rule` hidden inside a fenced code block so fenced headings cannot satisfy the check); (b) duplicate `## Scope`; (c) empty `## Sources`; (d) missing `(d)` answer, duplicate `(a)` answer, and empty `(f)` answer inside `Plan-check questions`; (e) multi-line answer under `(b)` with blank text on the opener line | (a) to (d) exit `1` with exact codes `missing-section`, `duplicate-section`, `empty-section`, `missing-check-answer`, `duplicate-check-answer`, `empty-check-answer`; (e) exits `0` |
| R1.11 | `PlanPreflightTests.test_docs_check_fail_unavailable_and_usage_errors` in `scripts/tests/test_plan_preflight.py` | (a) Stub `--docs-runner` exiting `1` with finding text; (b) stub `--docs-runner` exiting `2` (simulating missing `node_modules`) combined with a missing section; (c) nonexistent `--docs-runner` path; (d) unknown `--plan-rev`, unknown `--rev`, missing blob, non-UTF-8 plan blob | (a) Exit `1` with `plan-preflight: FAIL docs-check-failed:`; (b) and (c) exit `2` with `docs-check-unavailable` (exit `2` wins over exit `1`); (d) exits `2` with `plan-preflight: error:` on stderr |
| R1.12 | `.NET verification` CI job (`Test the plan preflight validator`), `infra/scripts/phase/tests/test_workflow.py` (`B10AbruptWorkflowTests`), and `npm run test:docs` / `npm run check:docs` | PR 1 head commit in CI and local commands | `test_plan_preflight.py`, `test_review_reading.py`, `test_workflow.py`, `docs-check.test.mjs`, and `check-docs.mjs` all pass |

### PR 2 (`lean-planning-governance`)

| Req | Verification method | Inputs and boundaries | Expected result |
|---|---|---|---|
| R2.1 to R2.7 | Cold review (`repo-review` skill) + `scripts/review-reading.py` + `scripts/plan-preflight.py` | PR 2 staged diff against `origin/main` (after PR 1 merged); run `scripts/plan-preflight.py items/1131/plan-lean-planning.md --plan-rev <plan_sha> --rev HEAD` | Cold review reports `Findings: none at P0 or P1` with specification comparison confirming AC1 to AC7, single rule ownership, and zero contradictions across `factory-planning.md`, `factory-control.md`, `pull-requests.md`, and all 5 skills; `plan-preflight.py` exits `0` on this plan itself |
| R2.8 | `python3 -I scripts/startup-bytes.py check --rev HEAD` and `test_startup_bytes.py` | PR 2 head commit with updated `docs/engineering/startup-budgets.md` | Exit `0`, stdout `startup-bytes: PASS 15 cells`; `test_startup_bytes.py` exits `0` |
| R2.9 | `npm run check:docs` + `repo-review` "Prose retirement" grep | PR 2 head commit | Zero warnings introduced in changed files; `git grep` confirms no stale prose copy contradicts `scripts/plan-preflight.py` and no rule moved out of startup files |

## Deployment assumptions

No live Azure deployment, container image, Helm chart, or runtime cluster behavior is changed by this plan.

### Empirical checks completed on base commit `9162c07cd9f5e495638846c5af1f658560d592d4` (2027-01-01)

1. `unified-engine` 11.2.2 in-memory `VFile` behavior: verified directly in installed pinned source `node_modules/unified-engine/lib/file-pipeline/read.js` (lines 29 to 35) and `node_modules/unified-engine/lib/finder.js` (lines 403 to 414) that passing `new VFile({cwd, path, value})` skips both `fs.stat` and `fs.readFile`, allowing git-blob validation without checking out the plan branch.
2. `remark-validate-links` 13.1.0 transitive file loading: verified directly in `node_modules/remark-validate-links/lib/index.js` (lines 209 to 211, 481 to 487) that `fileSet.add(...)` automatically loads linked Markdown files to validate cross-file headings, which means `scripts/check-docs.mjs` MUST filter findings to the target `VFile` so pre-existing warnings in linked files (such as `AGENTS.md`) do not fail a plan.
3. Current `AGENTS.md` size: `wc -c AGENTS.md` measured `14378` bytes on `9162c07cd9f5e495638846c5af1f658560d592d4` (exceeding the 14,085-byte limit in `scripts/docs-rules.mjs` line 7), confirming both why `AGENTS.md` must stay untouched and why target-file isolation in `C1.2` is essential.
4. Current startup read budgets: `python3 -I scripts/startup-bytes.py check --rev HEAD` exited `0` (`startup-bytes: PASS 15 cells`).
5. Applicable ADRs for planned changed files: simulated `scripts/adr-reading.py`'s `select()` against `docs/adr/review-map.md` on `9162c07cd9f5e495638846c5af1f658560d592d4`, yielding 24 applicable ADRs for PR 1 and 19 for PR 2 (including `ADR-022` whose version hash in `review-map.md` currently differs from `main`). This confirmed that `plan-preflight.py` should require `ADR-<NNN>` citations in plan text outside the `reading-list` rather than forcing 19 to 24 full ADR `section` entries into `reading-list`.
6. Existing baseline unit tests: `python3 -I -m unittest discover -s scripts/tests -p test_plan_reading.py -v` (10 tests, OK), `test_review_reading.py` (46 tests, OK), and `test_startup_bytes.py` (28 tests, OK) all pass on `9162c07cd9f5e495638846c5af1f658560d592d4`.
7. SHA-256 pin scan via `scripts/pin-search.py` across every file changed by PR 1 and PR 2: found one live pin (`infra/scripts/phase/tests/test_workflow.py` line 1255 pinning `.github/workflows/dotnet-verification.yml`, added to PR 1 Scope) and one archive-only pin (`evals/repo-reviewer/test_exam.py` lines 617 to 622, which hashes `01.txt` inside `.tar.xz` archives rather than live `.agents/skills/repo-review/SKILL.md`).

### Local environment assumption (offline-tested, fail-closed)

- Running `scripts/plan-preflight.py` with its default docs runner requires Node >= 24 (`package.json` line 5) and installed `node_modules` via `npm ci --ignore-scripts` (`docs/engineering/documentation-checks.md` line 3). In CI, `.github/workflows/dotnet-verification.yml` does not run `npm ci`, so `test_plan_preflight.py` tests `plan-preflight.py` using `--docs-runner` stubs while `.github/workflows/docs-advisory.yml` runs `npm ci --ignore-scripts && npm run test:docs` to exercise real `check-docs.mjs --frail --plan --plan-rev`. When `node` or `node_modules` is absent locally, `plan-preflight.py` fails closed with exit `2` (`docs-check-unavailable`).

## Acceptance commands

### PR 1 (`plan-preflight-tooling`)

1. `python3 -I -m unittest discover -s scripts/tests -p test_plan_preflight.py -v`
   - Evidence: exits `0`, all tests in `PlanPreflightTests` pass, 0 skipped.
2. `python3 -I -m unittest discover -s scripts/tests -p test_review_reading.py -v`
   - Evidence: exits `0`, all existing 46 tests plus new `test_paths_stdin_*` tests pass, 0 skipped.
3. `python3 -I -m unittest discover -s scripts/tests -p test_plan_reading.py -v`
   - Evidence: exits `0`, all 10 existing tests pass unchanged.
4. `npm ci --ignore-scripts && npm run test:docs && npm run check:docs`
   - Evidence: `test:docs` exits `0` with all existing and new plan-mode tests passing; `check:docs` exits `0` with zero new warnings in changed files.
5. `python3 -I scripts/plan-preflight.py items/1131/plan-lean-planning.md --plan-rev <approved plan SHA> --rev HEAD`
   - Evidence: exits `0` with `plan-preflight: PASS ... sections=13/13 answers=6/6 docs=ok` (dogfooding the validator against this plan itself).
6. `python3 -I scripts/startup-bytes.py check --rev HEAD`
   - Evidence: exits `0`, `startup-bytes: PASS 15 cells`.
7. `python3 -m unittest discover -s infra/scripts/phase/tests -p test_workflow.py -v` (requires PyYAML in offline tools venv on Linux or via `./scripts/mac-checks.sh --python infra/scripts/phase/tests/test_workflow.py` on macOS)
   - Evidence: exits `0`, `B10AbruptWorkflowTests` accepts the updated `.github/workflows/dotnet-verification.yml` SHA-256 pin.
8. Hosted CI on PR 1 final head: `.NET verification` (including new `Test the plan preflight validator` step), `Lifecycle verification`, `Codex review gate`, and `docs-advisory` all pass (noting G7 `ROUTED-TO-HARI` on `.github/workflows/dotnet-verification.yml` resolved by Hari's approval).

On macOS, run Python suites via `./scripts/mac-checks.sh --python scripts/tests/test_plan_preflight.py --python scripts/tests/test_review_reading.py --python scripts/tests/test_plan_reading.py --python infra/scripts/phase/tests/test_workflow.py` (cited as a partial run per `docs/agents/session-rules.md` rule 13) and run `npm ci --ignore-scripts && npm run test:docs && npm run check:docs` directly.

### PR 2 (`lean-planning-governance`)

1. `python3 -I scripts/startup-bytes.py measure --rev HEAD && python3 -I scripts/startup-bytes.py check --rev HEAD`
   - Evidence: exits `0`, `startup-bytes: PASS 15 cells`.
2. `python3 -I -m unittest discover -s scripts/tests -p test_startup_bytes.py -v && python3 -I -m unittest discover -s scripts/tests -p test_review_reading.py -v`
   - Evidence: exits `0`, all tests pass, 0 skipped.
3. `npm ci --ignore-scripts && npm run test:docs && npm run check:docs`
   - Evidence: exits `0`, zero warnings introduced in any file touched by PR 2.
4. `python3 -I scripts/plan-preflight.py items/1131/plan-lean-planning.md --plan-rev <approved plan SHA> --rev HEAD`
   - Evidence: exits `0` (`plan-preflight: PASS ...`).
5. Hosted CI on PR 2 final head: `.NET verification`, `Lifecycle verification`, `Codex review gate`, and `docs-advisory` all pass.

## Plan-check questions

- **(a)** Effort scaling with an unknown runtime count:
  - In `scripts/plan-preflight.py`, work scales with the number of `change` and `section` entries in one plan file (bounded by `scripts/plan-reading.py`'s `--max-lines` default 200, max 10,000, and the finite tracked file tree) and the number of ADRs in `docs/adr/` (currently 24). No network calls, no GitHub pagination, and no multi-commit history walks occur.
  - In PR 2, no step scales with an unknown runtime count; `scripts/startup-bytes.py` measures exactly 15 fixed cells.
- **(b)** Scope and strictness vs issue #1131 authority:
  - Every requirement in PR 1 and PR 2 directly implements issue #1131's `Outcome` and `Acceptance criteria` (AC1 to AC7) without dropping any qualifier or broadening the outcome.
  - Gate G6 (`scripts/plan-scope-gate.py`) is intentionally left untouched (preserving AC6 "never relaxes a verification gate") while AC4's non-protected coupled-file rule applies to all non-protected files and explicitly documents G6's routing behavior when a PR also touches an admitted `A1` to `A4` path.
  - Existing open issue #902 is untouched (AC7).
- **(c)** Dependencies on code, data, or behavior neither on `main` nor in the PR:
  - PR 1 depends only on Python 3 stdlib, `git`, and Node >= 24 with pinned dependencies in `package.json` and `package-lock.json` on `main` (`unified-engine` 11.2.2 and `remark-validate-links` 13.1.0, both verified directly from installed source).
  - PR 2 depends on PR 1 (`scripts/plan-preflight.py`) merging to `main` first (ordered split).
- **(d)** Routes on `main` (`9162c07cd9f5e495638846c5af1f658560d592d4`) that must accept the planned changes:
  - `.github/workflows/dotnet-verification.yml` (lines 257 to 367): runs `docs-skip-gate.py`, `gate-route.py` for G2/G3/G5/G6/G7, `azure-trigger-gate.py`, `startup-bytes.py check --rev HEAD`, and Python unit tests without `npm ci`. PR 1's `test_plan_preflight.py` uses `--docs-runner` stubs so it runs cleanly without `node_modules`; PR 1 adds its unittest step here (`R1.12`); PR 2 updates `docs/engineering/startup-budgets.md` (`R2.8`).
  - `scripts/docs-skip-gate.py` (lines 138 to 140): PR 1 touches `scripts/` and `.github/workflows/`, and PR 2 touches `.agents/skills/`, so both classify as `docs_only=false` and run full verification.
  - `scripts/azure-trigger-gate.py`: `.github/workflows/dotnet-verification.yml` has no Azure environment or `id-token: write`, so PR 1 passes.
  - `scripts/workflow-gate.py` (Gate G7, `docs/agents/factory-merge-autonomy.md` line 24): `dotnet-verification.yml` is a human-reserved workflow, so G7 emits `ROUTED-TO-HARI` on PR 1; PR 1 already touches class `H2` Hari-only paths (`scripts/`, `docs/engineering/`, `.github/workflows/`), so Hari's approval passes both the ruleset and G7.
  - `scripts/plan-scope-gate.py` (Gate G6, lines 1114 to 1117): neither PR touches any class `A1` to `A4` path, so G6 returns `PASS no admitted gated paths changed`.
  - `scripts/check-tests.py` (G5), `scripts/check-verifier-tests.py` (G2), `scripts/mutation-gate-inputs.py` (G3), `scripts/build-file-gate.py` (G4): neither PR touches `tests/`, `*.csproj`, `*.sln*`, or `packages.lock.json`, so all four pass.
  - `scripts/startup-bytes.py` (lines 259 to 310, 340 to 360): PR 1 touches no counted startup file; PR 2 keeps every skill's first non-empty body line and `repo-review`'s `| anything |` row free of undeclared `docs/agents/*.md` reads and sets all 15 cell budgets to `measure --rev HEAD` (`R2.8`).
  - `scripts/review-reading.py` (lines 431, 889 to 892): invokes `scripts/adr-reading.py` with `--comparison` and `--reviewed`/`--staged` (preserved unchanged by `C1.1`) and looks up `docs/agents/factory-planning.md`, `docs/agents/factory-control.md` `"Engineering choices"`, and `.agents/skills/plan-pr/SKILL.md` `"Plan rules"` (all headings preserved unchanged by PR 2).
  - `.github/workflows/docs-advisory.yml` (lines 19 to 23) and `package.json` (lines 6 to 8): runs `npm ci --ignore-scripts`, `npm run test:docs`, and `npm run check:docs`; zero-argument `check-docs.mjs` stays unchanged (`R1.6`), and new plan-mode tests run in `docs-check.test.mjs`.
  - `Lifecycle verification` (`.github/workflows/dotnet-verification.yml` line 435 -> `infra/scripts/tests/test_phase_bridge.py` line 5 -> `infra/scripts/phase/tests/test_workflow.py` line 1255): pins the SHA-256 of `.github/workflows/dotnet-verification.yml`; PR 1 updates that pin under `C1.4` and `R1.12`.
  - `evals/repo-reviewer/test_exam.py` (lines 617 to 622): verifies only `01.txt` inside stored `.tar.xz` archives, not live `.agents/skills/repo-review/SKILL.md`, so PR 2's edit to `repo-review/SKILL.md` does not break it.
  - `scripts/tests/test_gate_route.py` (lines 360 to 402): verifies `## Contract` exists in `docs/engineering/documentation-checks.md` and checks rule pointers of the 9 existing gate scripts; PR 1 keeps `## Contract` and leaves those 9 scripts unchanged.
  - `scripts/tests/timeline.test.mjs` (lines 688 to 705): verifies `.agents/skills/implement-plan/SKILL.md` keeps `## Steps` and omits removed timeline references; PR 2 edits only step 2 inside `## Steps`.
- **(e)** Input provenance for every check added or changed:
  - `scripts/plan-preflight.py`:
    - 13 canonical `##` section names and 6 question labels `(a)` to `(f)`: fixed constants in `scripts/plan-preflight.py`, independent of the plan data.
    - Tracked file list for `reading-list-unlisted` and file contents for `reading-list-unresolved`: read from `git ls-tree` and git blobs at `--rev` via `scripts/plan-reading.py`, independent of the plan text.
    - `base <40-hex SHA>`: read from the plan's `reading-list` by default, validated against git commits, and overridable by `--rev <main SHA>` during `plan-check`.
    - Applicable ADR set: read from `docs/adr/review-map.md` and `docs/adr/ADR-*.md` at `--rev` via `scripts/adr-reading.py --paths-stdin`, keyed by the plan's `reading-list` `change` entries. A plan cannot hide a tracked file from `change` without either triggering `reading-list-unlisted` (if mentioned in prose) or failing `plan-check` scope review and PR-time `adr-reading.py` on the actual git diff (`test_plan_preflight.py` verifies `adr-missing` when an applicable ADR appears only inside `reading-list` and not in the plan body).
    - Documentation rules (`scripts/docs-rules.mjs`, `.remarkrc.mjs`, `docs/blueprint.md` index, and repository link targets): fixed in the repository independently of the plan blob.
  - `scripts/adr-reading.py --paths-stdin`: reads `docs/adr/review-map.md`, `docs/adr/ADR-*.md`, and existing file blobs from `--main-rev` (independent of stdin paths); validates each stdin path against strict path-syntax rules.
  - `scripts/check-docs.mjs --frail --plan <PLAN> --plan-rev <SHA>`: rules and `docs/blueprint.md` definitions are fixed in the repository; target-file isolation matches `resolve(root, file.path) === resolve(root, planPath)` using the validated CLI `<PLAN>` argument so warnings in linked files cannot pollute the plan result and warnings in the plan file cannot be dropped.
- **(f)** Rule text moved out of startup files (`docs/engineering/startup-budgets.md` at `9162c07cd9f5e495638846c5af1f658560d592d4`):
  - PR 1 edits no file listed in `docs/engineering/startup-budgets.md` (`none`).
  - PR 2 edits startup-counted files (`docs/agents/factory.md`, `docs/agents/factory-planning.md`, `docs/agents/factory-control.md`, `docs/agents/pull-requests.md`, and the 5 skill files). The single canonical `Hari's reserved boundary` rule is placed in `docs/agents/factory.md` (`### Act or ask`), which is already listed under `reads` in all 12 `planning`, `plan-check`, `implementation`, and `control-session` cells at base commit `9162c07cd9f5e495638846c5af1f658560d592d4` (so replacing inline exclusions in `docs/agents/factory-control.md` and `.agents/skills/control-session/SKILL.md` with citations to `docs/agents/factory.md` moves zero rule text out of any `control-session` startup cell: `+0` reads, `+0` uncounted bytes). Every other revised rule stays owned in its existing startup file (`docs/agents/factory-planning.md` for `planning`/`plan-check`, `docs/agents/factory-control.md` for `control-session`, and `docs/agents/pull-requests.md` for `implementation`/`cold-review`), and `scripts/plan-preflight.py` enforces the checklist stated in `docs/agents/factory-planning.md` with rule pointers back to it. Therefore no rule text moves out of any startup cell (`none` moved out of startup files).

## Sources

- Issue #1131: https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1131
- Base commit: `9162c07cd9f5e495638846c5af1f658560d592d4`
- Planning and governance files on `9162c07cd9f5e495638846c5af1f658560d592d4`: `docs/agents/factory.md`, `docs/agents/factory-planning.md`, `docs/agents/factory-control.md`, `docs/agents/factory-implementation.md`, `docs/agents/factory-merge-autonomy.md`, `docs/agents/pull-requests.md`, `docs/agents/session-rules.md`, `docs/agents/plan-check-moved-rules.md`, `docs/engineering/documentation-checks.md`, `docs/engineering/startup-budgets.md`, `.agents/skills/plan-pr/SKILL.md`, `.agents/skills/plan-check/SKILL.md`, `.agents/skills/implement-plan/SKILL.md`, `.agents/skills/control-session/SKILL.md`, `.agents/skills/repo-review/SKILL.md`.
- Scripts, tests, and workflows on `9162c07cd9f5e495638846c5af1f658560d592d4`: `scripts/plan-reading.py`, `scripts/adr-reading.py`, `scripts/check-docs.mjs`, `scripts/docs-rules.mjs`, `scripts/startup-bytes.py`, `scripts/plan-scope-gate.py`, `scripts/docs-skip-gate.py`, `scripts/review-reading.py`, `scripts/tests/test_plan_reading.py`, `scripts/tests/test_review_reading.py`, `scripts/tests/docs-check.test.mjs`, `package.json`, `package-lock.json`, `.github/workflows/dotnet-verification.yml`, `.github/workflows/docs-advisory.yml`, `docs/adr/review-map.md`.
- Applicable ADRs checked (see Invariants and safety rules): ADR-001 through ADR-024 (key governing records read in full: `docs/adr/ADR-014.md`, `docs/adr/ADR-018.md`, `docs/adr/ADR-023.md`).
- Pinned Node dependencies verified in installed source (`package-lock.json` on `9162c07cd9f5e495638846c5af1f658560d592d4`): `unified-engine` 11.2.2 (`lib/file-pipeline/read.js`, `lib/finder.js`), `remark-validate-links` 13.1.0 (`lib/index.js`).

## Reading list

```reading-list
base 9162c07cd9f5e495638846c5af1f658560d592d4
change scripts/adr-reading.py
change scripts/check-docs.mjs
change scripts/plan-preflight.py
change scripts/tests/test_plan_preflight.py
change scripts/tests/test_review_reading.py
change scripts/tests/docs-check.test.mjs
change docs/engineering/documentation-checks.md
change .github/workflows/dotnet-verification.yml
change infra/scripts/phase/tests/test_workflow.py
change docs/agents/factory.md
change docs/agents/factory-planning.md
change docs/agents/factory-control.md
change docs/agents/pull-requests.md
change .agents/skills/plan-pr/SKILL.md
change .agents/skills/plan-check/SKILL.md
change .agents/skills/implement-plan/SKILL.md
change .agents/skills/control-session/SKILL.md
change .agents/skills/repo-review/SKILL.md
change docs/engineering/startup-budgets.md
section docs/agents/factory.md heading Outcome responsibility
section docs/agents/factory.md heading Item lifecycle
section docs/agents/factory-planning.md heading Item lifecycle step 1: Plan and plan check
section docs/agents/factory-planning.md heading Contract-grade plans and plan-check subagents
section docs/agents/factory-control.md heading Engineering choices
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory-implementation.md heading Ruleset
section docs/agents/factory-merge-autonomy.md heading Merge autonomy
section docs/agents/pull-requests.md heading Rules
section docs/agents/session-rules.md heading Rules
section docs/agents/plan-check-moved-rules.md heading Question (f)
section docs/engineering/documentation-checks.md heading Contract
section docs/engineering/documentation-checks.md heading Boundaries
section docs/engineering/startup-budgets.md lines 1-30
section .agents/skills/plan-pr/SKILL.md heading Steps
section .agents/skills/plan-pr/SKILL.md heading Trying the draft
section .agents/skills/plan-pr/SKILL.md heading Plan rules
section .agents/skills/plan-check/SKILL.md heading Steps
section .agents/skills/implement-plan/SKILL.md heading Steps
section .agents/skills/control-session/SKILL.md heading Act or ask
section .agents/skills/repo-review/SKILL.md heading Steps
section .agents/skills/repo-review/SKILL.md heading Prose retirement
section scripts/adr-reading.py symbol parse_args
section scripts/adr-reading.py symbol render
section scripts/check-docs.mjs lines 1-50
section scripts/docs-rules.mjs lines 1-25
section scripts/plan-reading.py symbol render
section scripts/startup-bytes.py symbol extraction_text
section scripts/startup-bytes.py symbol undeclared_reads
section scripts/plan-scope-gate.py lines 1105-1195
section scripts/docs-skip-gate.py symbol is_allowlisted_doc
section scripts/review-reading.py lines 425-440
section scripts/review-reading.py lines 885-900
section scripts/tests/test_plan_reading.py lines 1-40
section scripts/tests/test_review_reading.py lines 1020-1120
section scripts/tests/test_gate_route.py lines 360-405
section scripts/tests/timeline.test.mjs lines 688-705
section scripts/tests/docs-check.test.mjs lines 1-55
section .github/workflows/dotnet-verification.yml lines 320-370
section .github/workflows/dotnet-verification.yml lines 430-445
section infra/scripts/tests/test_phase_bridge.py lines 1-9
section infra/scripts/phase/tests/test_workflow.py lines 1245-1265
section evals/repo-reviewer/test_exam.py lines 615-626
section scripts/pin-search.py lines 1-30
section scripts/doc-section.py lines 1-20
section .github/workflows/docs-advisory.yml lines 1-23
section .remarkrc.mjs lines 1-7
section README.md lines 1-10
section package.json lines 1-18
section package-lock.json lines 2314-2320
section docs/adr/review-map.md heading How the links are used
section docs/adr/ADR-014.md lines 1-23
section docs/adr/ADR-018.md lines 1-28
section docs/adr/ADR-023.md lines 1-24
section AGENTS.md heading GOVERNANCE (approved by Hari; agents may propose changes in a pull request, which only Hari merges)
section CLAUDE.md lines 1-10
section docs/blueprint.md lines 1-10
section .github/CODEOWNERS lines 1-20
section scripts/azure-trigger-gate.py lines 1-30
section scripts/build-file-gate.py lines 1-30
section scripts/check-tests.py lines 1-30
section scripts/check-verifier-tests.py lines 1-30
section scripts/codex-review-gate.py lines 1-30
section scripts/decision-log.py lines 1-30
section scripts/dispatch-budget-gate.py lines 1-30
section scripts/issue-context.py lines 1-30
section scripts/mac-checks.sh lines 1-30
section scripts/mutation-gate-inputs.py lines 1-30
section scripts/workflow-gate.py lines 1-30
section scripts/tests/test_startup_bytes.py lines 1-30
```

## Open questions for Hari

None

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a pinned external contract (`C1.1` to `C1.4`, `C2.1`, `C2.2`), a numbered requirement (`R1.1` to `R1.12`, `R2.1` to `R2.9`), an invariant or safety rule, or any file outside the pull request's Scope list (all 10 files in PR 2 and 8 of 9 files in PR 1 are Hari-only class `H2` paths; `infra/scripts/phase/tests/test_workflow.py` in PR 1 is unprotected). If PR 2's prerequisite (PR 1 merged to `main`) is not yet met on `main`, the implementer stops and hands off naming PR 1 as unmerged.
