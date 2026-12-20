# agents-tighten contract-grade plan

Tighten `AGENTS.md` from 19,671 bytes toward 10 KB (at most 14,500 UTF-8 bytes, aiming as close to 10 to 12 KB as safely possible) while preserving every binding rule and heading anchor, lower `agentsMaxBytes` in `scripts/docs-rules.mjs` to the new exact byte size, widen `.agents/skills/repo-review/SKILL.md` "Prose retirement", and ratchet all 15 startup budgets in `docs/engineering/startup-budgets.md` to the new measured values. This is Cut 1 of the unpaused #826 sequence and also delivers Cut 3 of #893.

## Goal and authority

- **PR name:** `agents-tighten`
- **Issue:** #826 (`https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826`)
- **Base commit:** `55d1e6d19c0f614f4561669881ab3c18c89b8dc1` (`origin/main`)
- **Plan branch:** `antigravity/826-plan`
- **Goal:** Reduce `AGENTS.md` from 19,671 UTF-8 bytes to at most 14,500 UTF-8 bytes (aiming as close to 10 to 12 KB as safely possible) without deleting or weakening any binding rule or breaking any heading anchor, move `parchwell-scenarios` dispatch mechanics to `docs/agents/factory-control.md`, widen `.agents/skills/repo-review/SKILL.md` "Prose retirement", lower `agentsMaxBytes` in `scripts/docs-rules.mjs` to the new exact byte length `N` of `AGENTS.md`, and set all 15 role-and-tool budgets in `docs/engineering/startup-budgets.md` to the new measured values (each strictly lower than baseline).

### Authority chain (in creation order)

1. Issue #826 body (proposal baseline, 10 KB target direction, and lowering `agentsMaxBytes`).
2. [#826 decision 7580792334](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7580792334) (2026-12-10): measure UTF-8 bytes per role and per tool, enforce a failing CI budget ratchet in both directions, keep a lowered `AGENTS.md` ceiling (`agentsMaxBytes`), and enforce prose retirement through the `repo-review` rubric.
3. [#826 decision 7597559639](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7597559639) (2026-12-10): three widenings to `.agents/skills/repo-review/SKILL.md` "Prose retirement" (owning-rule keys, `docs/engineering/` search scope, and .NET analyzer diagnostic IDs).
4. [#826 decision 7612631237](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7612631237) (2026-12-11), point 3: lower `agentsMaxBytes` in `scripts/docs-rules.mjs` to the current size of `AGENTS.md` and lower it again by each later cut of `AGENTS.md`.
5. [#826 decision 7615491980](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7615491980) (2026-12-11): paused #826 until #873 telemetry was in place (lifted by decision 7893906398).
6. [#826 decision 7893906398](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7893906398) (2026-12-20): unpaused #826 and set cut order 1-4, starting with tightening `AGENTS.md` toward 10 KB and lowering `agentsMaxBytes` in `scripts/docs-rules.mjs` (also covering Cut 3 of #893), one pull request per cut.
7. [#826 decision 7895343518](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7895343518) (2026-12-20): explicitly authorizes bundling the three `.agents/skills/repo-review/SKILL.md` "Prose retirement" widenings from decision 7597559639 into Cut 1 (`agents-tighten`) as an exception to decision 7893906398 point 4, and confirms Cut 1's scope.

## Scope

### Files allowed to change (7 files)

1. `AGENTS.md`
2. `docs/agents/factory-control.md`
3. `.agents/skills/repo-review/SKILL.md`
4. `scripts/docs-rules.mjs`
5. `scripts/tests/docs-check.test.mjs`
6. `docs/engineering/documentation-checks.md`
7. `docs/engineering/startup-budgets.md`

### Paths that must not change

Every path outside the 7 files listed above, including workflow files under `.github/workflows/`, application and test projects under `src/` and `tests/`, infrastructure under `infra/`, `scenarios/`, `results/`, and all other governance, skill, and script files.

### Size estimate

Estimate, 2026-12-20, basis: 7 files and roughly 150 to 220 changed lines across prose tightening in `AGENTS.md`, one new subsection in `docs/agents/factory-control.md`, one widened paragraph in `.agents/skills/repo-review/SKILL.md`, one constant update in `scripts/docs-rules.mjs`, one updated row in `docs/engineering/documentation-checks.md`, one boundary test update in `scripts/tests/docs-check.test.mjs`, and 15 updated integer budget fields in `docs/engineering/startup-budgets.md`. Size is reported, not enforced.

## External contracts

- **`AGENTS.md` headings and anchors:** Every existing `##` and `###` heading in `AGENTS.md` at `55d1e6d19c0f614f4561669881ab3c18c89b8dc1` stays present verbatim (17 headings total, including `# AGENTS.md`, `## On-demand documentation map`, `## GOVERNANCE (approved by Hari; agents may propose changes in a pull request, which only Hari merges)`, `### What this repo is`, `### Scope`, `### Hard safety rules`, `### Verdict integrity`, `### Merge rule`, `### Handoffs`, `### Truth and verification`, `## Implementer and reviewer`, `## Engineering standards`, `## Skills`, `## GitHub issues and pull requests`, `## Before opening a pull request`, `## Code Review Rules`, `## Writing standards`), so all 117 files that reference `AGENTS.md` keep valid links and rule citations.
- **`AGENTS.md` `## Code Review Rules`:** Stays in `AGENTS.md` because Codex reads it natively. Every P0, P1, and P2 rule and exception stays preserved in meaning, including the first `scenarios/<ID>/expected.yaml` exception and the `Parchwell.Kafka` public-member exception.
- **`scripts/docs-rules.mjs`:** Exports `rulePointers` with the exact 7 keys (`agents-size`, `duplicate-id`, `missing-file`, `missing-heading`, `missing-heading-in-file`, `punctuation`, `undefined-id`). The `agentsMaxBytes` constant is set to the exact integer UTF-8 byte length `N` of the tightened `AGENTS.md`. The warning text format remains ``AGENTS.md is ${bytes} bytes, exceeding the ${agentsMaxBytes}-byte limit``.
- **`docs/engineering/startup-budgets.md`:** Preserves the version-1 JSON schema consumed by `scripts/startup-bytes.py` (`version`, `roles`, `tools`, `skills`, `cells`) and changes only the 15 `budget` integers to match `python3 -I scripts/startup-bytes.py measure --rev HEAD`.
- **`.agents/skills/repo-review/SKILL.md`:** Preserves YAML frontmatter and all five `##` headings (`## Steps`, `## Rubric`, `## Governance read set`, `## Prose retirement`, `## Report`).

## Requirements

- **R1 (Tighten `AGENTS.md` and relocate non-startup dispatch mechanics):** WHEN `AGENTS.md` is tightened, THEN:
  1. Its UTF-8 byte length `N` MUST be `<= 14500` bytes (down from 19,671 bytes at `55d1e6d19c0f614f4561669881ab3c18c89b8dc1`), aiming as close to 10 to 12 KB as safely possible without weakening any rule.
  2. Every existing heading in `AGENTS.md` at `55d1e6d19c0f614f4561669881ab3c18c89b8dc1` (17 headings total) MUST remain verbatim. `### Hard safety rules` intentionally skips rule number 4 (`1, 2, 3, 5-12`); keep the existing numbering and do not renumber.
  3. No binding safety, governance, scope, verdict-integrity, merge, handoff, truth/verification, implementer/reviewer, engineering-standard, skill, GitHub-API, pull-request, Code Review, or writing-standard rule may be removed or weakened.
  4. Hard safety rule 8 MUST retain: (a) the `.github/workflows/` protected-path rule; (b) allowing a new `workflow_dispatch`-only workflow that Hari merges; (c) the ban on changing existing workflow triggers, including the explicit trigger-shape clause (`the workflows that reach Azure carry only workflow_dispatch and schedule`, citing `docs/blueprint.md` section 3 "Scenario runner"; rule 9 bars pull-request triggers), the `#618` amendment clause (`dotnet-verification.yml` keeps its triggers including `merge_group`), and `docs-advisory.yml` keeping its own; (d) the `main`-only dispatch ban; and (e) the `parchwell-scenarios` gate summary citing a new `### Scenario workflow dispatch` subsection in `docs/agents/factory-control.md` (under `## Control session`). That subsection MUST carry the moved `parchwell-scenarios` dispatch mechanics in full substance: the two permitted dispatch routes (control session dispatching a plan-named run within its cap and recording `## Control action` with the run link; or a `## Decision` / `## Approval` comment under `docs/agents/factory.md` "Item lifecycle" step 3 with Hari's thumbs-up naming workflow, inputs, and run count, covering unplanned runs, runs over cap, re-runs, and second attempts), the sentence `"The approved plan or that decision is the gate for the run."` (ADR-023), `main`-only environment admission, required reviewer (ADR-023), `workflow_dispatch`-only trigger requirement, and the basis link to `docs/agents/history.md#hard-safety-rule-8-basis-and-decision-history`.
  5. Hard safety rule 10 MUST retain the `@codex` ban on issue comments, the `@codex review` / `@codex security review` allowance on pull requests, the clause `"review fixes are made by the session that owns the branch, whichever tool it runs"` (ADR-018), the reference to `scripts/codex-mention-guard.py`, and the basis link `docs/agents/history.md#hard-safety-rules-and-identity-basis`. It drops the duplicate hook-verification status prose already recorded in `docs/agents/antigravity.md` "Hooks" and `docs/agents/history.md` "Hard safety rules and identity basis".
  6. `## Skills` MUST replace the per-skill bullet descriptions of the five repository-owned skills with one sentence naming them (`repo-review`, `plan-pr`, `plan-check`, `implement-plan`, `control-session`), keeping the citation rule (cite by file and section, never paraphrase a rule that stops, caps, or gates work) and the rule that adding or removing a skill goes to Hari. It MUST condense the ADR format bullet while preserving `docs/adr/ADR-<NNN>.md`, the next three-digit number rule, the four sections (context, options, decision, consequences), and the `docs/blueprint.md` section 4 ADR index entry (`### ADR-<NNN>: <title>` plus link).
  7. **Failure path:** If tightening cannot reach `N <= 14500` bytes without removing or weakening a binding rule, stop and hand off under the stop rule instead of weakening any rule.

- **R2 (Lower `agentsMaxBytes` ceiling, contract doc, and boundary test):** WHEN `AGENTS.md` reaches final UTF-8 byte length `N <= 14500`, THEN:
  1. `agentsMaxBytes` in `scripts/docs-rules.mjs` MUST be updated from `20480` to `N`.
  2. The `AGENTS.md size` row of `docs/engineering/documentation-checks.md` "Contract" MUST replace `20480` with `N` and cite `#826` decision 7893906398 alongside the historical basis.
  3. The `AGENTS.md` size boundary test in `scripts/tests/docs-check.test.mjs` MUST update its test title and literals from `20480` / `20481` to `N` / `N + 1`, preserving both assertions (quiet at `N` bytes, warning `AGENTS.md is <N+1> bytes, exceeding the <N>-byte limit` at `N + 1` bytes).
  4. **Standing fixture rule** (`plan-pr` Plan rule 2): when an existing test's fixture is rejected by a tightened check, the implementer does exactly one of: (a) changes the fixture so it passes the new check while keeping every assertion and the boundary the test exercises; or (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the new check produces. No test case may be removed, no assertion loosened, and no check changed. Record each fixture change with the check that forced it in the PR implementation notes.

- **R3 (Widen `.agents/skills/repo-review/SKILL.md` "Prose retirement"):** WHEN `## Prose retirement` in `.agents/skills/repo-review/SKILL.md` is updated per `#826` decision 7597559639, THEN:
  1. Step 2 ("Search") MUST add the owning rule's section heading and link anchor as `git grep` keys, built the same way as "Governance read set" (heading cut before the first ` (`, in double quotes; anchor form `#` plus the cut heading in lower case with spaces replaced by `-` and characters other than letters, digits, or `-` removed).
  2. Step 2 ("Search") MUST add `docs/engineering/` to the `git grep` path list: `-- AGENTS.md CLAUDE.md docs/agents docs/engineering .agents/skills .claude .codex`.
  3. Step 2 ("Search") MUST explicitly name .NET analyzer diagnostic IDs as failure-code keys.
  4. The section MUST record the known limit that a passage rewording a rule without naming the check or citing its section is found only by reading.

- **R4 (Ratchet startup read budgets):** WHEN edits to `AGENTS.md`, `docs/agents/factory-control.md`, and `.agents/skills/repo-review/SKILL.md` are committed on the implementation branch, THEN:
  1. `docs/engineering/startup-budgets.md` MUST set all 15 `budget` integers to the exact values reported by `python3 -I scripts/startup-bytes.py measure --rev HEAD`.
  2. Every one of the 15 budgets MUST be strictly lower than its `55d1e6d19c0f614f4561669881ab3c18c89b8dc1` baseline (`planning`: 119166 / 110714 / 116280; `plan-check`: 108924 / 109076 / 107877; `implementation`: 110033 / 101581 / 107147; `cold-review`: 55480 / 54674 / 54674; `control-session`: 110308 / 101856 / 107422).
  3. `python3 -I scripts/startup-bytes.py check --rev HEAD` MUST exit 0 and print `startup-bytes: PASS 15 cells`.
  4. **Failure path:** If any cell equals or exceeds its baseline (for example, because `### Scenario workflow dispatch` in `docs/agents/factory-control.md` grew more than `AGENTS.md` shrank), or if `check` fails, stop and fix before pushing.

- **R5 (Documentation and script verification):** WHEN all changes are committed, THEN `npm run test:docs`, `npm run check:docs`, `test_startup_bytes.py`, `test_gate_route.py`, and `test_review_reading.py` MUST exit 0, and `npm run check:docs` MUST emit zero warnings on every file changed by this pull request.

## Invariants and safety rules

- All 7 changed files are protected Hari-only paths (`AGENTS.md`, `docs/agents/`, `.agents/skills/`, `scripts/`, `docs/engineering/`); the pull request waits for Hari's merge under `AGENTS.md` GOVERNANCE "Merge rule".
- No hard safety rule is deleted or weakened. Moving `parchwell-scenarios` dispatch mechanics to `docs/agents/factory-control.md` preserves them in full with a direct cross-reference in Hard safety rule 8.
- Do not add `docs/agents/factory-control.md` to any startup read sentence of any role other than `control-session`, so `scripts/startup-bytes.py` does not flag undeclared reads.
- No workflow file under `.github/workflows/` is modified.
- ASCII punctuation only. No em or en dashes. No unmeasured numbers.

## Test map

| Requirement | Test or command | Input | Literal expected output / boundary |
|---|---|---|---|
| R1 (size) | `python3 -c 'import pathlib; b=len(pathlib.Path("AGENTS.md").read_bytes()); assert b<=14500, b; print(b)'` | Tightened `AGENTS.md` | Exit 0; printed integer `N <= 14500` (boundary: 14500 passes, 14501 fails). |
| R1 (headings) | Heading-diff script comparing `^#{1,3} ` lines of `55d1e6d19c0f614f4561669881ab3c18c89b8dc1:AGENTS.md` and `HEAD:AGENTS.md` | Base and head `AGENTS.md` | Exit 0; empty diff (all 17 heading lines identical in order). |
| R2 (ceiling test) | `npm run test:docs` (`scripts/tests/docs-check.test.mjs`) | Fixture `AGENTS.md` at `N` bytes and `N + 1` bytes | Exit 0; at `N` bytes, no `agents-size` warning; at `N + 1` bytes, output matches `AGENTS.md is <N+1> bytes, exceeding the <N>-byte limit`. |
| R3 (rubric) | `npm run check:docs` and `python3 -I -m unittest discover -s scripts/tests -p test_review_reading.py -v` | Updated `.agents/skills/repo-review/SKILL.md` | Exit 0; zero `check:docs` warnings on changed files; all `test_review_reading.py` tests pass. |
| R4 (ratchet) | `python3 -I scripts/startup-bytes.py measure --rev HEAD` and `check --rev HEAD` | Committed PR branch | Exit 0; `check` outputs `startup-bytes: PASS 15 cells`; all 15 measured values strictly less than base values in R4.2. |
| R5 (gates) | `python3 -I -m unittest discover -s scripts/tests -p test_startup_bytes.py -v` and `test_gate_route.py -v` | Repository at PR head | Exit 0; all tests pass (including `RulePointerTests.test_every_pointer_names_an_existing_section`). |

## Deployment assumptions

None. Every check runs offline against repository files with Node and Python standard tooling.

## Acceptance commands

1. `python3 -c 'import pathlib; b=len(pathlib.Path("AGENTS.md").read_bytes()); assert b<=14500, b; print(b)'` -> exit 0, prints `N <= 14500`.
2. `diff <(git show 55d1e6d19c0f614f4561669881ab3c18c89b8dc1:AGENTS.md | grep -E '^#{1,3} ') <(grep -E '^#{1,3} ' AGENTS.md)` -> exit 0, empty output.
3. `npm run test:docs` -> exit 0.
4. `npm run check:docs` -> exit 0, zero warnings on any changed file.
5. `python3 -I scripts/startup-bytes.py measure --rev HEAD` -> exit 0, all 15 cells strictly below the `55d1e6d19c0f614f4561669881ab3c18c89b8dc1` baseline.
6. `python3 -I scripts/startup-bytes.py check --rev HEAD` -> exit 0, `startup-bytes: PASS 15 cells`.
7. `python3 -I -m unittest discover -s scripts/tests -p test_startup_bytes.py -v` -> exit 0.
8. `python3 -I -m unittest discover -s scripts/tests -p test_gate_route.py -v` -> exit 0.
9. `python3 -I -m unittest discover -s scripts/tests -p test_review_reading.py -v` -> exit 0.

## Plan-check questions (a) to (e)

- **(a) Effort scaling:** None. Work is bounded to 7 named files and 15 fixed startup-budget cells.
- **(b) Stricter than parent plan:** Sets a concrete `<= 14,500`-byte ceiling for `AGENTS.md` (toward the 10 KB direction in issue #826, aiming as close to 10 to 12 KB as safely possible) and bundles the `#826` decision 7597559639 rubric widening as authorized by `#826` decision 7895343518.
- **(c) External code/data dependencies:** None. All checks run against repository files on `main` plus this pull request.
- **(d) Routes the plan depends on** (at `55d1e6d19c0f614f4561669881ab3c18c89b8dc1`):
  1. `.github/workflows/dotnet-verification.yml` lines 332-335 (`scripts/startup-bytes.py check --rev HEAD` and `test_startup_bytes.py`): accepted because R4 sets all 15 budgets in `docs/engineering/startup-budgets.md` to exact measured values at `HEAD`.
  2. `scripts/startup-bytes.py` lines 290-355 (`extraction_text`, `undeclared_reads`, `budget_findings`, using constants/regex at lines 29-48): accepted because R3 edits `## Prose retirement` rather than the first body line or `| anything |` rubric row, and `docs/agents/factory-control.md` is not added to any role's startup read sentence outside `control-session`.
  3. `.github/workflows/dotnet-verification.yml` lines 306-307 and 316-317 (`test_gate_route.py` and `test_review_reading.py`): accepted because `rulePointers` keys in `scripts/docs-rules.mjs` lines 13-21, `docs/engineering/documentation-checks.md` `## Contract`, all `AGENTS.md` headings, and `.agents/skills/repo-review/SKILL.md` headings remain intact (verified by R5).
  4. `.github/workflows/docs-advisory.yml` lines 22-23 (`npm run test:docs` and `npm run check:docs`, via `.remarkrc.mjs` line 3 importing `scripts/docs-rules.mjs`): accepted because R2 updates the boundary test in `scripts/tests/docs-check.test.mjs` to `N` / `N + 1` and R5 requires zero `check:docs` warnings on changed files.
  5. `scripts/docs-skip-gate.py` lines 17 and 136-166 (`Docs skip gate` job in `.github/workflows/dotnet-verification.yml` lines 15-34): non-allowlisted files (`.agents/skills/repo-review/SKILL.md`, `scripts/docs-rules.mjs`, `scripts/tests/docs-check.test.mjs`) emit `docs_only != true`, running full `.NET verification`; does not reject the planned change.
  6. `Lifecycle verification` (`.github/workflows/dotnet-verification.yml` lines 348-422, required check per `docs/agents/factory-implementation.md` "Ruleset"): runs when `docs_only != true`; does not reject any of the 7 changed paths.
  7. `Codex review gate` (`.github/workflows/dotnet-verification.yml` lines 423-441, required check per `docs/agents/factory-implementation.md` "Ruleset"): runs `scripts/codex-review-gate.py` on PR/merge-group events; evaluates review state, not the 7 changed files' prose.
- **(e) Check inputs and sources:**
  1. `scripts/docs-rules.mjs` lines 7 and 83-88 (`agents-size`): compares `AGENTS.md` UTF-8 bytes against literal constant `agentsMaxBytes` in `scripts/docs-rules.mjs` line 7 (independent source).
  2. `scripts/startup-bytes.py` lines 29-48 and 336-355 (`startup-bytes check`): compares measured UTF-8 byte lengths of counted files at `--rev` against literal `budget` integers in `docs/engineering/startup-budgets.md` (independent source).

## Deferred work

- **Cuts 2, 3, and 4 of #826** (`docs/agents/pull-requests.md` split, `CLAUDE.md` slimming plus the folded-in `omitClaudeMd` wording update from #893 decision 7668403439, and `docs/agents/factory.md` condensation): not on this pull request's verdict/merge path; separate pull requests per `#826` decision 7893906398.
- **#893 Cut 3 live-session measurement:** after this pull request merges to `main`, one measured Claude desktop Code tab session under `docs/operations/factory-braintrust.md` "Stream a local Claude Code session" records the before-and-after start-up context size on #893 to satisfy its "Done when" criterion. Owner: Hari or an interactive session. Workload bound: one measured session. Blocks closing #893; does not block merging this pull request.

## Sources

- `AGENTS.md` (lines 1-144 at `55d1e6d19c0f614f4561669881ab3c18c89b8dc1`; 19,671 bytes; rule 8 is 1,724 bytes; rule 10 is 922 bytes; `## Skills` is 1,992 bytes)
- `docs/agents/factory-control.md` (lines 1-59)
- `docs/agents/factory-implementation.md` (`## Ruleset`)
- `docs/agents/antigravity.md` (`## Hooks`)
- `docs/agents/history.md` (`## Hard safety rules and identity basis`)
- `.agents/skills/repo-review/SKILL.md` (`## Prose retirement`)
- `scripts/docs-rules.mjs` (`agentsMaxBytes`, `rulePointers`, `repositoryRules`)
- `scripts/tests/docs-check.test.mjs` (`rulePointers` and `AGENTS.md` size boundary tests)
- `scripts/tests/test_gate_route.py` (`RulePointerTests`)
- `scripts/startup-bytes.py` (lines 29-48, 290-355)
- `scripts/docs-skip-gate.py` (lines 17, 136-166)
- `.remarkrc.mjs` (line 3)
- `docs/engineering/documentation-checks.md` (`## Contract`, `## Startup read budgets`)
- `docs/engineering/startup-budgets.md` (lines 1-507)
- `.github/workflows/dotnet-verification.yml` (lines 15-34, 306-307, 316-317, 332-335, 348-441)
- `.github/workflows/docs-advisory.yml` (lines 22-23)
- `https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826`
- `https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7580792334`
- `https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7597559639`
- `https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7612631237`
- `https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7615491980`
- `https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7893906398`
- `https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7895343518`
- `https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/893#issuecomment-7668403439`

## Reading list

```reading-list
base 55d1e6d19c0f614f4561669881ab3c18c89b8dc1
change AGENTS.md
change docs/agents/factory-control.md
change .agents/skills/repo-review/SKILL.md
change scripts/docs-rules.mjs
change scripts/tests/docs-check.test.mjs
change docs/engineering/documentation-checks.md
change docs/engineering/startup-budgets.md
section AGENTS.md lines 1-144
section docs/agents/factory-control.md heading Control session
section docs/agents/factory-implementation.md heading Ruleset
section docs/agents/antigravity.md heading Hooks
section docs/agents/history.md heading Hard safety rules and identity basis
section .agents/skills/repo-review/SKILL.md heading Prose retirement
section scripts/docs-rules.mjs lines 1-22
section scripts/docs-rules.mjs lines 80-90
section scripts/tests/docs-check.test.mjs lines 88-92
section scripts/tests/docs-check.test.mjs lines 346-361
section scripts/tests/test_gate_route.py lines 306-350
section scripts/startup-bytes.py lines 29-48
section scripts/startup-bytes.py lines 290-355
section scripts/docs-skip-gate.py lines 15-20
section scripts/docs-skip-gate.py lines 136-166
section .remarkrc.mjs lines 1-5
section docs/engineering/documentation-checks.md heading Contract
section docs/engineering/documentation-checks.md heading Startup read budgets
section docs/engineering/startup-budgets.md lines 1-507
section .github/workflows/dotnet-verification.yml lines 15-34
section .github/workflows/dotnet-verification.yml lines 306-336
section .github/workflows/dotnet-verification.yml lines 348-441
section .github/workflows/docs-advisory.yml lines 1-23
section docs/blueprint.md line 179
section scripts/codex-mention-guard.py lines 1-9
section docs/operations/factory-braintrust.md heading Stream a local Claude Code session
section docs/agents/factory.md line 128
section CLAUDE.md line 1
section docs/agents/pull-requests.md line 1
section scripts/codex-review-gate.py lines 1-10
```

## Open questions for Hari

None.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement, or the scope (including if tightening `AGENTS.md` cannot reach at most 14,500 bytes without removing or weakening a binding rule, or if any startup-budget cell fails to drop below its `55d1e6d19c0f614f4561669881ab3c18c89b8dc1` baseline).
