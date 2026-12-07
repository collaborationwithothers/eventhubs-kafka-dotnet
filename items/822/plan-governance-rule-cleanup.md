# Plan: governance-rule-cleanup (issue #822)

This contract-grade plan defines the single pull request for issue #822 that applies Hari's approved governance cleanups (21 Table A items and 8 Table B items from proposal comment 7483702080, plus the carried CLAUDE.md citation fix from decision 7478248568) and updates the stale G4 build-file gate status in `docs/agents/factory-merge-autonomy.md` and `docs/agents/factory-implementation.md`. Rejected items (`A14`, `B1`, `B2`, `B8`, `B9`, `B11`) remain unchanged on `main`. Because every touched path is Hari-only (`AGENTS.md`, `CLAUDE.md`, `docs/`, `.agents/skills/`, `.github/`, `scripts/`), Hari approves this plan and merges the resulting pull request.

- **PR short name:** `governance-rule-cleanup`
- **Revision:** `Revision 2`
- **Plan branch:** `antigravity/822-plan`
- **Base commit (`main`):** `3286582f8e18c8e9428bdd02ad0d96cedb768f5d`
- **Pull requests in plan:** `1` (single pull request per issue #822 scope item 4 and decision 7491663933)
- **Plan approval:** Reserved to Hari (`docs/agents/factory-control.md` "Plan approval" item 2 and `docs/agents/antigravity.md` "Plan check"; open questions `OQ1` to `OQ3` below)

---

## 1. Goal and authority

### Authorities in creation order

1. **Issue #822 body** (`updated_at: 2026-12-07T18:49:13Z`, author `haripraghash-bot`, `MEMBER`, label `ready-for-agent`): scopes the follow-up pull request to implementing only the rows Hari approved, with Hari merging the resulting pull request because it touches Hari-only paths.
2. **Decision `7478248568`** (`2026-12-07T09:52:36Z`, `haripraghash-bot`, `MEMBER`, https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/822#issuecomment-7478248568): carried item from pull request #819 requiring restoration of the `https://code.claude.com/docs/en/sub-agents`, `"Choose a model"` citation in `CLAUDE.md:48` (`d6f565ccdefae04e8ba51132471195d0e66732d1:CLAUDE.md:50`).
3. **Decision `7491663933`** (`2026-12-07T18:15:30Z`, `haripraghash-bot`, `MEMBER`, https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/822#issuecomment-7491663933): records Hari's rulings on proposal comment `7483702080` (`2026-12-07T13:34:54Z`):
   - **Table A approved (21 rows):** `A1, A2, A3, A4, A5, A6, A7, A8, A9, A10, A11, A12, A13, A15, A16, A17, A18, A19, A20, A21, A22`.
   - **Table A rejected (1 row, must not change):** `A14` (`AGENTS.md:48` hook-coverage sentences in hard safety rule 10).
   - **Table B approved (8 rows):** `B3`, `B4`, `B5`, `B6`, `B7` (conditional on a scripted search for every plain-text citation of moved headings across the repository, including `ADR-018` and `docs/operations/`, and updating callers so no plain-text citation breaks), `B10`, `B12` (retaining `.agents/skills/control-session/SKILL.md:43` check-cap example row), and `B13`.
   - **Table B rejected (5 rows, must not change):** `B1`, `B2`, `B8`, `B9`, `B11`.
   - **Additional item in scope:** verify whether build-file gate `G4` (`scripts/build-file-gate.py` and `scripts/tests/test_build_file_gate.py`, run in `.github/workflows/dotnet-verification.yml:147-186` under `.NET verification` at line 236) meets condition 3 of `docs/agents/factory-merge-autonomy.md`, and update the stale `G4` row at `docs/agents/factory-merge-autonomy.md:20` and `docs/agents/factory-implementation.md:30`.
- **Tool-naming comment `7492634086`** (`2026-12-07T18:49:12Z`, `haripraghash`, `MEMBER`): `tool: Antigravity`.
- No workflow using the `parchwell-scenarios` environment is named or dispatched, so `Confirmation: thumbs-up required` (`docs/agents/factory.md:136`) does not apply.

### Verification of build-file gate G4 against `docs/agents/factory-merge-autonomy.md:9-13`

1. **Condition 1 (Enforced):** `.github/workflows/dotnet-verification.yml:147-186` defines job `build-file-gate` (`Build-file gate`), running whenever `docs_only != 'true'`. In `scripts/docs-skip-gate.py:136-138,164-166`, `is_allowlisted_doc` returns `true` only for `ROOT_DOCS` (`AGENTS.md`, `CLAUDE.md`, `CONTEXT.md`, `README.md`) and `docs/**/*.md` excluding `docs/operations/workflows/`, so any diff touching `*.csproj`, `*.sln*`, or `packages*.lock.json` sets `docs_only=false`. On `pull_request` and `merge_group`, `build-file-gate` runs `python3 -I scripts/gate-route.py --gate G4 -- python3 -I scripts/build-file-gate.py check --base "$base" --head "$PARCHWELL_HEAD_SHA"` (`.github/workflows/dotnet-verification.yml:177-179`). `.NET verification` (`dotnet-verification.yml:234-236,278-280`) lists `build-file-gate` in `needs` and passes `BUILD_FILE_GATE_RESULT` to `scripts/check-dotnet-matrix.py:181-183`, which fails whenever any job result is not `success`. `.NET verification` is a required status check in `docs/agents/factory-implementation.md:52`.
2. **Condition 2 (Independent):** `.github/workflows/dotnet-verification.yml` matches `/.*/`, and `scripts/build-file-gate.py`, `scripts/build-file-allowlist.txt`, `scripts/gate-route.py`, `scripts/check-dotnet-matrix.py`, and `scripts/docs-skip-gate.py` match `/scripts/`; all are class H2 Hari-only paths (`docs/agents/factory-implementation.md:49`, `docs/agents/factory-merge-autonomy.md:29`).
3. **Condition 3 (Shown):** `scripts/tests/test_build_file_gate.py` contains 39 `unittest` cases demonstrating rejection of unlisted `.csproj` property/item/package edits (`T1` to `T6`), `VersionOverride` attributes/elements in `.csproj` or the allowlist (`T7`, `T7b`, `T7c`), lock-file edits without allowlisted reference changes (`T8`), lock-file mismatches, deletions, untracked lock files, or non-JSON lock files (`T13` to `T14f`), added/deleted/mode-changed build files (`T17`, `T17b`), misplaced XML references (`T18`, `T19`), case-insensitive extensions (`T21`), malformed XML (`T23`), unlisted `.slnx`/`.sln` edits (`T25`, `T26`), blank added lines (`T28`), and `.gitattributes -diff` bypass attempts (`T29`). All 39 tests passed locally on `3286582f8e18c8e9428bdd02ad0d96cedb768f5d` and ran on `main` at `3286582f8e18c8e9428bdd02ad0d96cedb768f5d` in `.github/workflows/dotnet-verification.yml` run `47796583527` (`2026-12-07T10:05:27Z`, job `146551835415` `Build-file gate`, step `Test the build-file gate` conclusion `success`, job `146557401513` `.NET verification` `success`, verified via GitHub REST API under `Live facts`). Updating row `G4` to `Yes` does not admit class `A1`; class admission remains a separate pull request under `docs/agents/factory-merge-autonomy.md:49`.

### Baseline handling of open questions `OQ1` to `OQ3`

The full-repo `B7` citation scan found three boundary cases affecting immutable `results/` and `scenarios/*/expected.yaml` files (`OQ1`), C5 mutation-input comments in `src/Parchwell.Scenarios/` (`OQ2`), and the dated 2026-11-06 validation receipt `docs/operations/factory-overview/receipt.md` (`OQ3`). Sections 2 through 6 specify the zero-regression baseline (`Option 1A + Option 2B + Option 3A`). Section 11 presents all options and pins exact contract deltas for `Option 1B`, `Option 1C`, `Option 2A`, `Option 2C`, and `Option 3B` without deciding them.

---

## 2. Scope

### Files allowed to change (31 files under baseline `1A + 2B + 3A`)

1. `AGENTS.md` (`A10`)
2. `CLAUDE.md` (`A1`, `A12`, `A13`)
3. `docs/agents/antigravity.md` (`A12`, `B7`)
4. `docs/agents/factory.md` (`A2`, `A3`, `A7`, `A11`, `A18`, `A19`, `A20`, `B4`, `B5`, `B6`, `B7`)
5. `docs/agents/factory-planning.md` (`A4`, `B7`, `B13`)
6. `docs/agents/factory-implementation.md` (`A2`, `A3`, `A5`, `A6`, `A7`, `A10`, `A15`, `A16`, `A17`, `B7`, `G4`)
7. `docs/agents/factory-control.md` (`A8`, `A17`, `A20`, `B4`, `B5`, `B6`, `B7`)
8. `docs/agents/factory-merge-autonomy.md` (`A2`, `B7`, `G4`)
9. `docs/agents/merge-procedure.md` (`A2`)
10. `docs/agents/pull-requests.md` (`A7`, `A9`, `A17`, `A22`, `B6`, `B13`)
11. `docs/agents/history.md` (`A2`, `A15`, `A16`, `A17`, `A20`, `A22`, `B4`, `B5`, `B6`, `B12`, `B13`)
12. `.agents/skills/control-session/SKILL.md` (`A21`, `B7`, `B12`)
13. `.agents/skills/implement-plan/SKILL.md` (`B3`)
14. `.agents/skills/plan-pr/SKILL.md` (`B10`)
15. `.agents/skills/plan-check/SKILL.md` (`B10`)
16. `.github/pull_request_template.md` (`B3`)
17. `.github/CODEOWNERS` (`B7`)
18. `scripts/tests/timeline.test.mjs` (`B3`)
19. `scripts/decision-log.py` (`B7`)
20. `docs/adr/ADR-013.md` (`B7`)
21. `docs/adr/ADR-018.md` (`B4`, `B6`, `B7`)
22. `docs/adr/ADR-019.md` (`B7`)
23. `docs/engineering/dotnet.md` (`B7`)
24. `docs/traces/D04.md` (`B7`)
25. `docs/operations/lifecycle.md` (`A3`)
26. `docs/operations/phantom-spike/README.md` (`B7`)
27. `docs/operations/probe-v2-smoke-contract.md` (`B7`)
28. `docs/operations/scenario-contract.md` (`B7`)
29. `docs/operations/single-action-contract.md` (`B7`)
30. `docs/operations/verifier-contract.md` (`B7`)
31. `docs/operations/verifier-mutation.md` (`B7`)

### Paths that must not change (under baseline `1A + 2B + 3A`)

- `AGENTS.md:48` (hard safety rule 10 hook-coverage sentences; `A14` rejected).
- `docs/agents/pull-requests.md` rule 8 cold-review round rules (`L22` first sentence, `L26`, `L30-36`; `B1` rejected).
- `.agents/skills/repo-review/SKILL.md` (`B2` rejected).
- `docs/agents/factory-implementation.md:9` (`apply in revision` standing-approval exception) and `docs/agents/factory-planning.md:7` (`apply in revision` marker rules; `B8` rejected).
- `docs/agents/factory-implementation.md:63-65` (`## Merge autonomy` stub; outside `B7`).
- `docs/agents/factory-edge-cases.md` and `Check cap extension` clauses in `.agents/skills/plan-pr/SKILL.md`, `.agents/skills/control-session/SKILL.md:43`, and `docs/agents/factory.md` (`B9` rejected).
- Pre-`#412` and pre-`#691` grandfather clauses in `docs/agents/factory.md:132` and `docs/agents/factory-planning.md:7` (`B11` rejected).
- `docs/agents/factory.md:123` (`1. **Plan.**` stub; outside `B7`, preserves numbered list `1.` to `5.`).
- `.agents/skills/control-session/SKILL.md:91` (model-bindings line; outside `B12`'s `L78-90`).
- `.claude/skills/*` symlinks (follow `.agents/skills/*` without modification), `.claude/agents/*`, `.codex/*`, `.github/workflows/*`, `scripts/timeline/*`, `scripts/build-file-*`, `scripts/gate-route.py`, `docs/agents/factory-scenarios.md`, `docs/agents/factory-stacked.md`, `docs/blueprint.md`.
- `results/**` and `scenarios/**` (under baseline `1A`).
- `src/**` and `tests/**` (including C5 mutation inputs `src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs` and `src/Parchwell.Scenarios/Loading/DefinitionReader.cs`, untouched under baseline `2B`).
- `items/**` (excluding `items/822/` on plan branch only; historical `items/*/state.md`, plans, and receipts on `main` stay frozen per `docs/agents/factory.md:117`).
- `docs/operations/factory-overview/**` and `docs/operations/evidence/**` (under baseline `3A`).
- `infra/**`, `charts/**`, `*.csproj`, `*.sln*`, `packages*.lock.json`, `Directory.*.props`, `package.json`, `package-lock.json`, `skills-lock.json`.

### B7 scripted citation search record (on `main` at `3286582f8e18c8e9428bdd02ad0d96cedb768f5d`)

Two deterministic searches were run across all tracked files (`git ls-files -z`) on `2026-12-07`:

1. **Proposal 7483702080 query reproduction** (`git grep -n -F factory.md -- AGENTS.md CLAUDE.md docs .agents .claude .codex .github scripts README.md` filtered by the 13 moved heading names `"Stacked pull requests"`, `"Contract-grade plans and plan-check subagents"`, `"Standing approval"`, `"Control session"`, `"Engineering choices"`, `"Plan approval"`, `"Plan revisions"`, `"Plan template"`, `"Evidence pack"`, `"Cohort source pins"`, `"Escalation"`, `"Ruleset"`, `"Hard safety rule 8: basis and decision history"`): **38 lines** matched outside `docs/agents/factory.md`:
   - 10 lines in `.agents/skills/` (`control-session/SKILL.md:6,28`, `implement-plan/SKILL.md:10,18,19`, `plan-check/SKILL.md:10,20`, `plan-pr/SKILL.md:10,20`, `repo-review/SKILL.md:25`)
   - 8 lines in `docs/agents/`, `.github/`, and `scripts/` (`antigravity.md:26`, `factory-control.md:3`, `factory-implementation.md:9`, `factory-merge-autonomy.md:49`, `factory-planning.md:7,13`, `.github/CODEOWNERS:2`, `scripts/decision-log.py:21`)
   - 7 lines in ADRs, engineering, and traces (`ADR-013.md:37`, `ADR-018.md:20,23`, `ADR-019.md:28,37`, `docs/engineering/dotnet.md:55`, `docs/traces/D04.md:28`)
   - 13 lines in `docs/operations/`: `docs/operations/verifier-mutation.md:264,293,8175`, `docs/operations/evidence/issue-649-c18-verdict/make_results.py:222`, and 9 lines in `docs/operations/factory-overview/receipt.md` (`L11,83,87,89,90,91,93,108,109`). (`10 + 8 + 7 + 13 = 38` lines total.)
2. **Full repository scan** across all `git ls-files` including Markdown `#anchor` links, case variants (`plan template`), multi-line `factory.md` + heading pairs, and `A2`/`A3`/`A7`/`A20`/`B4`/`B5`/`B6` headings (`Sequence to start the factory`, `#138 entry`, `Execution and review record`, `Outcome responsibility pilot`, `Measuring the gate`, `Escapes`, `Deferred: Jev`):
   - **Active non-historical callers (all updated in Section 3):** all plain-text and link callers across `AGENTS.md`, `docs/agents/*`, `.agents/skills/*`, `.github/CODEOWNERS`, `scripts/decision-log.py`, `docs/adr/{ADR-013,ADR-018,ADR-019}.md`, `docs/engineering/dotnet.md`, `docs/traces/D04.md`, `docs/operations/lifecycle.md:11`, `docs/operations/phantom-spike/README.md:172`, `docs/operations/probe-v2-smoke-contract.md:39`, `docs/operations/scenario-contract.md:43,101`, `docs/operations/single-action-contract.md:49`, `docs/operations/verifier-contract.md:20`, and `docs/operations/verifier-mutation.md:10,90,138,264,293,8175` (two historical check-output log lines in `verifier-mutation.md:4930,6505` stay untouched).
   - **Immutable `results/` and `scenarios/*/expected.yaml` (`OQ1`):** `9` Markdown `#evidence-pack` links across `8` `results/*.md` files, `22` plain-text `factory.md` + `Evidence pack` lines across `22` `results/` files, and `17` lines across `15` `scenarios/*/expected.yaml` files.
   - **`.cs` comments (`OQ2`):** `src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs:306` and `src/Parchwell.Scenarios/Loading/DefinitionReader.cs:46` (both hashed in `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json:19197,19202`), plus `tests/Parchwell.Scenarios.Tests/ScenarioLoaderTests.cs:137` (not a mutation input).
   - **Historical records (`OQ3` + `items/`):** `docs/operations/factory-overview/receipt.md` (`16` moved-heading `factory.md` lines + `2` `CLAUDE.md` item 2 lines, dated 2026-11-06), `docs/operations/evidence/{issue-649-c18-verdict,issue-680-c06-verdict,issue-782-c04-verdict}/make_results.py` (`3` lines), and `items/` (`100` lines across `33` historical item files).
   - Note: `docs/agents/factory-control.md:3` (`This file holds...`), `AGENTS.md:17` (`Control session`), `AGENTS.md:46` (`#hard-safety-rule-8` + `docs/agents/factory.md "Item lifecycle"`), and the 18 active lines that name `factory.md` for `"Item lifecycle"` / `"Authority reads"` / `"Modes of work"` on the same line as an already-qualified `factory-*.md` citation remain valid after all edits, leaving **0** broken active citations.

---

## 3. External contracts

Every replacement below matches uniquely (`count == 1`) on `main` at `3286582f8e18c8e9428bdd02ad0d96cedb768f5d`.

### 3.1 `AGENTS.md` (`A10`)

- Delete line 80 verbatim:
  `- The planned merge workflow (issue #17; [factory-implementation.md](docs/agents/factory-implementation.md#escalation)) reads those trailers to manage the \`same-vendor-review\` label, ignoring merge commits and untrailed commits authored by Hari's account (a trailer on his commit still counts); Codex reviewing an Antigravity pull request is independent and does not trigger \`same-vendor-review\`. The trailer is a signal every agent commit already carries, not a proof. Agents never apply or remove that label.`
- Leave line 48 (`A14` rejected) untouched. Result length is `19,671` bytes (below the `20,480`-byte `docs:agents-size` limit in `scripts/docs-rules.mjs:7`).

### 3.2 `CLAUDE.md` (`A1`, `A12`, `A13`)

- Replace lines 40-41 with:
  `1. In an interactive session, run the cold review (AGENTS.md "Before opening a pull request" rule 8) as follows.`
- In line 48 (`## Subagents`), replace:
  `An Agent tool call cannot pass a full ID; pass an explicit alias (\`sonnet\`, \`opus\`, \`haiku\` or \`fable\`). An alias resolves to the version it points to, except when the main conversation's model belongs to the same family: then the subagent runs on the main conversation's exact model (an Opus session passing \`opus\` gets its own Opus version).`
  with:
  `An Agent tool call cannot pass a full ID (https://code.claude.com/docs/en/sub-agents, "Choose a model"); pass an explicit alias (\`sonnet\`, \`opus\`, \`haiku\` or \`fable\`). An alias resolves to the version it points to, except when the main conversation's model belongs to the same family: then the subagent runs on the main conversation's exact model (same page; an Opus session passing \`opus\` gets its own Opus version).`

### 3.3 `docs/agents/antigravity.md` (`A12`, `B7`)

- Delete line 23 (`1. Apply [docs/agents/pull-requests.md](pull-requests.md) "Verification gates" for the required checks and their order.`) and renumber line 24 from `2.` to `1.`.
- On line 26, replace `docs/agents/factory.md "Item lifecycle" step 3 "Stacked pull requests"` with `docs/agents/factory-stacked.md "Stacked pull requests"`.

### 3.4 `docs/agents/factory.md` (`A2`, `A3`, `A7`, `A11`, `A18`, `A19`, `A20`, `B4`, `B5`, `B6`, `B7`)

- Update split list lines 7, 8, and 13 and preamble line 15:
  - Line 7: `- [factory-implementation.md](factory-implementation.md): standing approval, escalation, and the ruleset.`
  - Line 8: `- [factory-control.md](factory-control.md): control session rules (\`Engineering choices\`, \`Plan approval\`, \`Plan revisions\`).`
  - Line 13: `- [history.md](history.md): amendment logs and rule basis citations (do not load during routine sessions).`
  - Line 15 (baseline `1A + 2B`): `Wherever a rule names \`docs/agents/factory.md\` as a whole, the split role files count as part of it. Only the "Plan template" and "Evidence pack" heading pointers remain below for immutable published results, expected.yaml files, and C5 mutation-input comments.`
- Line 26 (`Decisions taken` table): replace `approve each contract-grade plan that "Control session" "Plan approval" reserves to him` with `approve each contract-grade plan that docs/agents/factory-control.md "Plan approval" reserves to him`.
- Delete lines 28-29 (`Merging` and `Escalation` rows, `A19`).
- Line 47 (`Modes of work`): replace `in "Ruleset" holds no path` with `in docs/agents/factory-implementation.md "Ruleset" holds no path`.
- Line 62 (`Outcome responsibility`): replace both `"Evidence pack"` occurrences with `docs/agents/factory-scenarios.md "Evidence pack"`.
- Delete line 88 (`Every step also reads the AGENTS.md, factory.md, pull-requests.md ...`, `A18`).
- Line 105 (`Reader subagents`): replace `"Item lifecycle" step 3 "Standing approval"` with `docs/agents/factory-implementation.md "Standing approval"`.
- Line 125 (`Item lifecycle` step 2, `A11`): replace the tool-naming sentence (`Before applying the label, he names ... does not claim the issue`) with `The implementing tool is named as AGENTS.md "Implementer and reviewer" sets` (keeping ` (ADR-018; [#726 decision 7433244066](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/726#issuecomment-7433244066)).`).
- Line 126: replace `under "Standing approval" below (#104).` with `under docs/agents/factory-implementation.md "Standing approval" (#104).`.
- Delete line 131 (`- Stacked pull requests. Moved to ...`), line 134 (`- Contract-grade plan writing ...`), line 135 (`- Standing approval (#104). Moved to ...`), and lines 137-138 (`**#138 entry.** Moved to ...`).
- In line 132: replace `("Stacked pull requests" above)` with `(docs/agents/factory-stacked.md "Stacked pull requests")`, `that "Stacked pull requests" above selects` with `that docs/agents/factory-stacked.md "Stacked pull requests" selects`, and `except as "Standing approval" below provides` with `except as docs/agents/factory-implementation.md "Standing approval" provides` (keep the pre-#412 `implementation-grade plan` clause untouched per `B11` rejection).
- In line 133: replace `"Control session" "Engineering choices"` with `docs/agents/factory-control.md "Engineering choices"` and `"Control session" "Plan approval"` with `docs/agents/factory-control.md "Plan approval"`.
- In line 136: replace all three `"Control session" "Plan approval"` occurrences with `docs/agents/factory-control.md "Plan approval"`, `"Standing approval"` with `docs/agents/factory-implementation.md "Standing approval"`, and `"Escalation"` with `docs/agents/factory-implementation.md "Escalation"`.
- In line 141 (step 5 `Verdict`): replace `under "Evidence pack"` with `under docs/agents/factory-scenarios.md "Evidence pack"`.
- Delete lines 145-163 (`## Control session`, `### Engineering choices`, `### Plan approval`, `### Plan revisions`, `## Execution and review record`).
- Under baseline `1A + 2B`, retain lines 165-171 (`## Plan template` + pointer and `## Evidence pack` + pointer) and delete lines 173-207 (`### Cohort source pins`, `## Escalation`, `## Ruleset`, `## Measuring the gate`, `### Outcome responsibility pilot`, `### Escapes`, `## Deferred: Jev as the second escalation layer`, `## Sequence to start the factory`, `## Hard safety rule 8: basis and decision history`).

### 3.5 `docs/agents/factory-planning.md` (`A4`, `B7`, `B13`)

- Line 3: delete `Each moved section keeps its heading or list place in [factory.md](factory.md) with a pointer to this file. `.
- Line 7: replace all three `step 3 "Standing approval"` occurrences with `[factory-implementation.md "Standing approval"](factory-implementation.md#standing-approval)` and `"Control session" "Engineering choices"` with `[factory-control.md "Engineering choices"](factory-control.md#engineering-choices)` (keep the pre-#691 grandfather clause and `apply in revision` rules untouched per `B8` and `B11` rejections).
- Line 9 (`A4`): delete `This rule applies to plans approved after the #156 C0 pull request merges. For #138 itself, gate 1 is that smoke run: C1, C2 and CT may merge before it; C3 to C6 are planned only after it passes. `.
- Line 13 (`B13`): delete ` No workflow runs on that branch: on \`main\` at 4163cd1afcfb4a3564c80f0eda9aff76cb0a9fe0, every workflow under \`.github/workflows/\` triggers only on pull requests, pushes to \`main\`, \`workflow_dispatch\` or \`schedule\`.` (moved to `history.md`).
- Line 24 (`Plan template`): replace `in "Evidence pack";` with `in [factory-scenarios.md "Evidence pack"](factory-scenarios.md#evidence-pack);`.

### 3.6 `docs/agents/factory-implementation.md` (`A2`, `A3`, `A5`, `A6`, `A7`, `A10`, `A15`, `A16`, `A17`, `B7`, `G4`)

- Replace lines 3-5 with:
  `This file holds the factory rules that implementing sessions and merges apply: standing approval, escalation and the ruleset; merge autonomy moved to [factory-merge-autonomy.md](factory-merge-autonomy.md). The rules every role shares stay in [factory.md](factory.md). Wherever a rule names \`docs/agents/factory.md\` as a whole, this file counts as part of it.`
  (provenance line 5 moves to `history.md` under `A17`).
- Line 9: replace `docs/agents/factory.md "Control session" "Plan approval"` with `docs/agents/factory-control.md "Plan approval"` (keep `apply in revision` exception intact per `B8` rejection).
- Delete lines 12-14 (`## #138 entry` stub, `A3`) and lines 16-22 (`## Execution and review record`, `A5`, `A6`, `A7`).
- Line 30 (`G4`): replace the three stale sentences starting `No required status check yet rejects a new NuGet package.` through `"Merge autonomy" below plans a gate for build files (G4).` with:
  `The \`.NET verification\` check rejects unlisted build-file changes, including unlisted NuGet packages, in \`*.csproj\`, \`*.sln*\` and \`packages.lock.json\` (G4 in docs/agents/factory-merge-autonomy.md "Merge autonomy"), and rejects a loosened, deleted or skipped test assertion only in \`tests/Parchwell.Verifier*/\` (G2 there). "Code Review Rules" also has Codex review and the cold review flag a new NuGet package, and a test assertion loosened, deleted or skipped in the same pull request as the code it tests.`
- Line 31 (`A2`, `A10`): delete ` and added by Hari at step 4 of "Sequence to start the factory"`; add `(a trailer on his commit still counts)` after `untrailed commits authored by Hari's account`; shorten `(AGENTS.md "Implementer and reviewer" defines the trailers and the ignored commits)` to `(AGENTS.md "Implementer and reviewer" defines the trailers)`; insert `The trailer is a signal every agent commit already carries, not a proof.` directly before `Agents never apply or remove that label.`.
- Line 32 (`A2`, `A15`): delete `The check depends on Codex posting a completed review on a clean pull request, which the pilot verifies (third bullet below). `, replace `Agent merge is enabled under GOVERNANCE "Merge rule" and "Sequence to start the factory" step 6;` with `Agent merge is enabled under AGENTS.md GOVERNANCE "Merge rule";`, and delete ` If the pilot finds that Codex posts only a reaction on a clean pull request, ... before the merge rule can pass; that is a design item under issue #17.` (moved to `history.md`).
- Delete line 38 (third bullet of `Verification still tracked by #17`, `A15`, moved to `history.md`) and change line 37's trailing semicolon (`not blocked;`) to a period (`not blocked.`).
- Line 60 (`A16`): replace `It reviewed the test pull requests ... (ADR-018, S38). It stays off because of the conversation-resolution problem and because of cost:` with `It stays off because of the conversation-resolution problem (its threads would block agent merges under "Ruleset" above) and because of cost:` (moved sentences go to `history.md`).
- Keep lines 63-65 (`## Merge autonomy` stub) untouched.
- Delete lines 67-74 (`## Sequence to start the factory`, `A2`, moved to `history.md`).

### 3.7 `docs/agents/factory-control.md` (`A8`, `A17`, `A20`, `B4`, `B5`, `B6`, `B7`)

- Replace lines 3-5 with:
  `This file holds the factory rules for the control role: "Control session" ("Engineering choices", "Plan approval", "Plan revisions"). The shared core rules stay in [factory.md](factory.md). Wherever a rule names \`docs/agents/factory.md\` as a whole, this file counts as part of it.`
  (provenance line 5 moves to `history.md` under `A17`).
- Lines 41 and 43: replace both bare `"Evidence pack"` occurrences with `docs/agents/factory-scenarios.md "Evidence pack"`.
- Delete lines 64-102 (`## Measuring the gate`, `### Outcome responsibility pilot`, `### Escapes` including `A8`'s line 90, and `## Deferred: Jev as the second escalation layer`). Move `L64-68`, `L70-79`, `L81-89`, `L91-93`, and `L95-102` (omitting `L90` per `A8`) to `docs/agents/history.md`.

### 3.8 `docs/agents/factory-merge-autonomy.md` (`A2`, `B7`, `G4`)

- Lines 11, 17, 22, and 49: qualify every bare `"Ruleset"` reference as `docs/agents/factory-implementation.md "Ruleset"`.
- Line 20 (`G4`): replace the `Meets the bar now` cell (`No: no check exists; \`tests/Parchwell.ArchitectureTests/FoundationTests.cs\` asserts some build properties, but it is on a path that is not protected`) with:
  `Yes. The \`Build-file gate\` job of \`.github/workflows/dotnet-verification.yml\` runs \`scripts/build-file-gate.py\` through \`scripts/gate-route.py --gate G4\`, and \`.NET verification\` checks its result via \`scripts/check-dotnet-matrix.py\` (condition 1); the workflow (\`/.*/\`) and scripts and allowlist (\`/scripts/\`) are class H2 Hari-only paths (condition 2); \`scripts/tests/test_build_file_gate.py\`, run in the \`Build-file gate\` job of \`.NET verification\`, shows each rejection (condition 3). Class A1 admission remains a separate pull request under the admission rule below`
- Line 49 (`A2`): remove `docs/agents/factory-implementation.md "Sequence to start the factory" step 6, ` from the parenthetical list.

### 3.9 `docs/agents/merge-procedure.md` (`A2`)

- Line 14: replace `- the pull request follows docs/agents/factory-implementation.md "Escalation" and "Sequence to start the factory".` with `- the pull request follows docs/agents/factory-implementation.md "Escalation".`.

### 3.10 `docs/agents/pull-requests.md` (`A7`, `A9`, `A17`, `B6`, `A22`, `B13`)

- Delete line 5 provenance paragraph (`A17`, moved to `history.md`).
- Line 21 (rule 7, `A7`): insert after `what you are least sure about.`: ` Link the selected plan and recognized later decisions under docs/agents/factory.md "Item lifecycle" step 3, or the actual authorization, task brief and issue for directly authorized governance work without an approved item plan.`
- Line 22 (rule 8, `B6`): insert after `rule 12 defines backup pushes.`: ` A push that violates this rule is recorded as a process breach in the pull request description.` (keep rule 8 cold-review round rules untouched per `B1` rejection).
- Line 37 (rule 9, `A9`): delete ` Escapes are not counted by hand; a script will compute them (docs/agents/factory.md, "Measuring the gate", "Escapes").`.
- Line 50 (rule 12, `B13`): delete ` No workflow runs on it: on \`main\` at 8cbde949d8fca424dda33accbd01c1a995495678, \`dotnet-verification.yml\` triggers on pull requests, pushes to \`main\` and manual dispatch, and \`docs-advisory.yml\` on pull requests.` (moved to `history.md`).
- Line 51 (rule 13, `A22`): delete ` In one [Codex CLI sample on 2026-10-31](...) ... applies it to the AGENTS.md split.` (moved to `history.md`).

### 3.11 `docs/agents/history.md` (`A2`, `A15`, `A16`, `A17`, `A20`, `A22`, `B4`, `B5`, `B6`, `B12`, `B13`)

- Append to `## Factory amendment log` (`A17`): record the third governance pull request for issue `#264` (`pull-requests.md:5`, rules 1 to 10 moved from `AGENTS.md` to `pull-requests.md`, decision `6570202237`) and the split moves under issue `#689` (`2026-12-06`) and issue `#818` (`PR #819`, merged `2026-12-07` at `3286582f8e18c8e9428bdd02ad0d96cedb768f5d`; `pull-requests.md`, `factory-planning.md`, and `Control session`).
- Append historical sections preserving moved text (`docs/agents/factory-control.md:78`'s `docs/agents/factory.md "Escapes"` updates to `"Escapes" below`, and `factory-implementation.md:70,74` `"Ruleset"` links update to `[factory-implementation.md "Ruleset"](factory-implementation.md#ruleset)` so all internal links resolve):
  - `## Sequence to start the factory` (`A2`)
  - `## Escalation and ruleset historical notes` (`A15`, `A16`, preserving `` `@codex review` `` inside double backticks)
  - `## Measuring the gate`, `### Outcome responsibility pilot`, `### Escapes` (`B4`, `A20`, `B6`, excluding `L90` deleted by `A8`)
  - `## Deferred: Jev as the second escalation layer` (`B5`)
  - `## Control-session worked cases and working method` (`B12`, from `.agents/skills/control-session/SKILL.md:34-42` and `L78-89`)
  - `## Per-item measurement method (#264) and pinned-commit workflow trigger observations` (`A22`, `B13`, noting `dotnet-verification.yml` added `merge_group` under `#618` while `push` remains limited to `main`)

### 3.12 Skills (`.agents/skills/`)

- `.agents/skills/control-session/SKILL.md` (`A21`, `B7`, `B12`):
  - Line 28: replace `except as "Engineering choices" and "Plan approval" there set` with `except as docs/agents/factory-control.md "Engineering choices" and "Plan approval" set`, and append at the end of the paragraph: ` For an intervention Hari makes in chat that is not a decision or approval, post a \`## Control action\` comment quoting his words and stating that it records his intervention, in place of stating that he has not seen it; record a decision or approval he gives in chat under the \`implement-plan\` skill's "Decisions given in chat".`
  - Lines 34-43: change `Worked cases from issues #404 and #651:` to `Worked case from issue #651:`, delete table rows `L38-42` (moved to `history.md`), and keep `L43` (`#651 check 7406833029`) intact per `B9` rejection.
  - Delete lines 61-70 (`## Measures`, `A21`).
  - Lines 76-91: delete lines 78-89 (moved to `history.md`) while keeping `## Working method` (`L76`) and line 91 (`Sessions you start use the model CLAUDE.md "Model bindings" gives their role.`) intact.
- `.agents/skills/implement-plan/SKILL.md` (`B3`): delete lines 27-31 (`## Timeline record` and its two paragraphs, plus preceding blank line).
- `.agents/skills/plan-pr/SKILL.md` (`B10`): delete ` Use reader subagents at high effort, under factory.md "Authority reads" "Reader subagents".` from line 18.
- `.agents/skills/plan-check/SKILL.md` (`B10`): delete ` Use reader subagents at high effort, under factory.md "Authority reads" "Reader subagents".` from line 18.

### 3.13 Coupled `B3` files (`.github/pull_request_template.md`, `scripts/tests/timeline.test.mjs`)

- `.github/pull_request_template.md`: delete line 16 (`- Timeline record (one block per session from \`scripts/timeline/render.sh\`; implement-plan "Timeline record"):`).
- `scripts/tests/timeline.test.mjs:691-711`: replace `SKILL_SECTION`, `skill_section`, and `template_line` with:
  ```js
  test("skill_section", () => {
    const text = readFileSync(join(repoRoot, ".agents/skills/implement-plan/SKILL.md"), "utf8");
    assert.ok(text.indexOf("\n## Steps\n") >= 0);
    assert.equal(text.includes("## Timeline record"), false);
    assert.equal(text.includes("scripts/timeline/event.sh"), false);
    assert.equal(text.includes("scripts/timeline/render.sh"), false);
  });

  test("template_line", () => {
    const raw = readFileSync(join(repoRoot, ".github/pull_request_template.md"), "utf8");
    const l = raw.split("\n");
    assert.equal(l[14], "- Hosted Codex review and final-head CI (separate from cold review):");
    assert.equal(l[15], "- Models, with effort where visible: authoring session; cold reviewer; Codex:");
    assert.equal(raw.includes("Timeline record"), false);
    assert.equal(raw.includes("scripts/timeline/render.sh"), false);
  });
  ```
  All other 34 tests in `scripts/tests/timeline.test.mjs` remain unchanged.

### 3.14 Active callers outside `docs/agents/` and `.agents/skills/` (`B7`, `A3`, `B4`, `B6`)

Update every active caller (under baseline `1A + 2B + 3A`) as follows:

- `.github/CODEOWNERS:2`: `docs/agents/factory.md, "Ruleset"` -> `docs/agents/factory-implementation.md, "Ruleset"`.
- `scripts/decision-log.py:21`: `# docs/agents/factory.md "Control session", "Engineering choices".` -> `# docs/agents/factory-control.md "Control session", "Engineering choices".`.
- `docs/adr/ADR-013.md:37`: `(docs/agents/factory.md, "Evidence pack")` -> `(docs/agents/factory-scenarios.md, "Evidence pack")`.
- `docs/adr/ADR-018.md:20`: `docs/agents/factory.md "Escalation"` -> `docs/agents/factory-implementation.md "Escalation"`, `defined in docs/agents/factory.md by PR #38` -> `defined in docs/agents/history.md by PR #38`, and `docs/agents/factory.md "Escapes"` -> `docs/agents/history.md "Escapes"`.
- `docs/adr/ADR-018.md:23`: `docs/agents/factory.md "Escalation"` -> `docs/agents/factory-implementation.md "Escalation"`.
- `docs/adr/ADR-018.md:25`: `docs/agents/factory.md, "Measuring the gate"` -> `docs/agents/history.md, "Measuring the gate"`.
- `docs/adr/ADR-019.md:22`: `(docs/agents/factory.md, plan template)` -> `(docs/agents/factory-planning.md, "Plan template")`.
- `docs/adr/ADR-019.md:28`: `docs/agents/factory.md "Evidence pack"` -> `docs/agents/factory-scenarios.md "Evidence pack"`.
- `docs/adr/ADR-019.md:37`: `[docs/agents/factory.md "Evidence pack"](../agents/factory.md#evidence-pack)` -> `[docs/agents/factory-scenarios.md "Evidence pack"](../agents/factory-scenarios.md#evidence-pack)`.
- `docs/engineering/dotnet.md:55`: `[factory.md "Evidence pack"](../agents/factory.md#evidence-pack)` -> `[factory-scenarios.md "Evidence pack"](../agents/factory-scenarios.md#evidence-pack)`.
- `docs/traces/D04.md:28`: `[factory.md](../agents/factory.md) "Evidence pack"` -> `[factory-scenarios.md](../agents/factory-scenarios.md) "Evidence pack"`.
- `docs/operations/lifecycle.md:11`: `[factory.md's #138 entry rule](../agents/factory.md#item-lifecycle)` -> `[history.md's #138 entry rule](../agents/history.md#138-entry)`.
- `docs/operations/phantom-spike/README.md:172`: `[factory]: ../../agents/factory.md#plan-template` -> `[factory]: ../../agents/factory-planning.md#plan-template`.
- `docs/operations/probe-v2-smoke-contract.md:39`: `[the factory policy](../agents/factory.md#evidence-pack)` -> `[the factory policy](../agents/factory-scenarios.md#evidence-pack)`.
- `docs/operations/scenario-contract.md:43`: `../agents/factory.md#plan-template` -> `../agents/factory-planning.md#plan-template`.
- `docs/operations/scenario-contract.md:101`: `../agents/factory.md#evidence-pack` -> `../agents/factory-scenarios.md#evidence-pack`.
- `docs/operations/single-action-contract.md:49`: `../agents/factory.md#evidence-pack` -> `../agents/factory-scenarios.md#evidence-pack`.
- `docs/operations/verifier-contract.md:20`: `../agents/factory.md#evidence-pack` -> `../agents/factory-scenarios.md#evidence-pack`.
- `docs/operations/verifier-mutation.md` (leave historical check-output quotes at lines 4930 and 6505 untouched):
  - Lines 10 and 90: `[Evidence pack](../agents/factory.md#evidence-pack)` -> `[Evidence pack](../agents/factory-scenarios.md#evidence-pack)`.
  - Line 138: `[factory.md](../agents/factory.md#evidence-pack)` -> `[factory-scenarios.md](../agents/factory-scenarios.md#evidence-pack)`.
  - Line 264: `[factory.md "Evidence pack"](../agents/factory.md#evidence-pack)` -> `[factory-scenarios.md "Evidence pack"](../agents/factory-scenarios.md#evidence-pack)`.
  - Lines 293 and 8175: `([docs/agents/factory.md](../agents/factory.md) "Evidence pack")` -> `([docs/agents/factory-scenarios.md](../agents/factory-scenarios.md) "Evidence pack")`.

---

## 4. Requirements

- **R1 (`A1`):** WHEN `CLAUDE.md` is updated, THEN line 48 cites `https://code.claude.com/docs/en/sub-agents`, `"Choose a model"` on the full-ID restriction and `(same page; ...)` on family alias resolution.
- **R2 (`A2`):** WHEN `Sequence to start the factory` is retired, THEN `docs/agents/factory-implementation.md:67-74` moves to `docs/agents/history.md`, the pointer in `docs/agents/factory.md:201-203` is deleted, and all citing clauses (`merge-procedure.md:14`, `factory-implementation.md:3,31,32`, `factory-merge-autonomy.md:49`, `factory.md:7`) are removed.
- **R3 (`A3`):** WHEN `#138 entry` stubs are retired, THEN `docs/agents/factory.md:138`, `docs/agents/factory-implementation.md:12-14`, and both mentions (`factory.md:13`, `factory-implementation.md:3`) are deleted while `docs/agents/history.md` retains `## #138 entry` and `docs/operations/lifecycle.md:11` links `../agents/history.md#138-entry`.
- **R4 (`A4`):** WHEN `docs/agents/factory-planning.md:9` is updated, THEN the two post-`#156`/`#138` bootstrap sentences are deleted while the live-smoke prerequisite and its `#138` basis remain intact.
- **R5 (`A5`):** WHEN `docs/agents/factory-implementation.md` is updated, THEN the `#247` pilot paragraph (`L22`) is deleted.
- **R6 (`A6`):** WHEN `docs/agents/factory-implementation.md` is updated, THEN the duplicate review-protocol paragraph (`L18`) is deleted while `docs/agents/pull-requests.md` retains all referenced rules.
- **R7 (`A7`):** WHEN `Execution and review record` is retired, THEN its unique authorization-link sentence merges into `docs/agents/pull-requests.md` rule 7 (`L21`), and its heading/body (`factory-implementation.md:16,20`), pointer (`factory.md:161-163`), and preamble mention (`factory.md:7`, `factory-implementation.md:3`) are deleted.
- **R8 (`A8`):** WHEN `docs/agents/factory-control.md` is updated, THEN duplicate `Not valid:` clearing sentence (`L90`) is deleted while `docs/agents/merge-procedure.md:12` and `docs/agents/pull-requests.md:40` retain it.
- **R9 (`A9`):** WHEN `docs/agents/pull-requests.md` rule 9 (`L37`) is updated, THEN its last sentence (`Escapes are not counted by hand...`) is deleted while `docs/agents/history.md` retains the moved `Escapes` section.
- **R10 (`A10`):** WHEN `AGENTS.md` is updated, THEN line 80 moves its `signal, not a proof` sentence into `docs/agents/factory-implementation.md:31` along with `(a trailer on his commit still counts)`, leaving `AGENTS.md:79` and line 81 intact.
- **R11 (`A11`):** WHEN `docs/agents/factory.md:125` is updated, THEN the tool-naming rule cites `AGENTS.md "Implementer and reviewer"` instead of duplicating its three clauses.
- **R12 (`A12`):** WHEN `CLAUDE.md:40` and `docs/agents/antigravity.md:23` are deleted, THEN the cold-review item in each file becomes `1.`.
- **R13 (`A13`):** WHEN `CLAUDE.md` item 1 (formerly item 2) is updated, THEN `The steps for GitHub Actions are not written yet (issue #27).` is deleted.
- **R14 (`A15`):** WHEN `docs/agents/factory-implementation.md` is updated, THEN the closed clean-PR Codex pilot sentences in line 32 and the third bullet in line 38 move to `docs/agents/history.md`.
- **R15 (`A16`):** WHEN `docs/agents/factory-implementation.md:60` is updated, THEN the two 2026-10-12 Copilot history sentences move to `docs/agents/history.md` while keeping the rule and its two current reasons.
- **R16 (`A17`):** WHEN split provenance notes (`factory-implementation.md:5`, `factory-control.md:5`, `pull-requests.md:5`) are retired, THEN they move into `docs/agents/history.md` `## Factory amendment log`.
- **R17 (`A18`):** WHEN `docs/agents/factory.md:88` is deleted, THEN `AGENTS.md` "On-demand documentation map", skill preambles, `factory.md:13`, and `history.md:3` retain the active load rules.
- **R18 (`A19`):** WHEN `docs/agents/factory.md:28-29` (`Merging`, `Escalation` rows) are deleted, THEN `AGENTS.md` "Merge rule", `merge-procedure.md`, and `factory-implementation.md` "Escalation" remain authoritative.
- **R19 (`A20`, `A21`):** WHEN `Outcome responsibility pilot` (`factory-control.md:70-79`) moves to `history.md` and `.agents/skills/control-session/SKILL.md` `## Measures` (`L61-70`) is deleted, THEN `SKILL.md:70`'s chat-intervention rule merges into `SKILL.md:28` and the `factory.md` pointer/mentions are removed.
- **R20 (`A22`):** WHEN `docs/agents/pull-requests.md:51` is updated, THEN the closed `#264` measurement-method sentences move to `docs/agents/history.md` while keeping rule 13's budget, repetition, and cost-complaint rules.
- **R21 (`B3`):** WHEN `.agents/skills/implement-plan/SKILL.md` `## Timeline record` (`L27-31`) and `.github/pull_request_template.md:16` are removed, THEN `scripts/tests/timeline.test.mjs:691-711` updates `skill_section` and `template_line` to assert their absence, and all 36 tests in `scripts/tests/timeline.test.mjs` pass.
- **R22 (`B4`, `B5`, `B6`):** WHEN `Measuring the gate` (`L64-68`), `Escapes` (`L81-89,91-93`), and `Deferred: Jev` (`L95-102`) move from `factory-control.md` to `history.md` (with `factory.md` pointers and mentions removed), THEN `docs/agents/pull-requests.md:22` retains the process-breach clause.
- **R23 (`B7`):** WHEN all moved-section pointer stubs (except `## Plan template` and `## Evidence pack` under baseline `1A + 2B`) are deleted from `docs/agents/factory.md`, THEN every non-historical active caller in Section 3 (including `docs/adr/ADR-013.md`, `docs/adr/ADR-018.md`, `docs/adr/ADR-019.md`, `docs/engineering/dotnet.md`, `docs/traces/D04.md`, `docs/operations/`, `.github/CODEOWNERS`, `scripts/decision-log.py`, and `.agents/skills/`) is updated to the owning file so 0 active broken citations remain.
- **R24 (`B10`):** WHEN `.agents/skills/plan-pr/SKILL.md:18` and `.agents/skills/plan-check/SKILL.md:18` drop the unconditional reader-subagent sentence, THEN readers stay optional under `docs/agents/factory.md:105-111`.
- **R25 (`B12`, `B13`):** WHEN `.agents/skills/control-session/SKILL.md:38-42,78-89` and pinned-commit workflow observations (`pull-requests.md:50`, `factory-planning.md:13`) move to `history.md`, THEN `SKILL.md:43` (`#651 check 7406833029`), `SKILL.md:76` (`## Working method`), and `SKILL.md:91` remain intact.
- **R26 (`G4`):** WHEN `docs/agents/factory-merge-autonomy.md:20` and `docs/agents/factory-implementation.md:30` update the `G4` status, THEN row `G4` states `Yes` with verified conditions 1 to 3 and explicitly preserves class `A1` as requiring a separate admission pull request.
- **R27 (Rejected items preservation):** WHEN the pull request is checked against `3286582f8e18c8e9428bdd02ad0d96cedb768f5d`, THEN zero edits occur in `A14` (`AGENTS.md:48`), `B1` (`pull-requests.md` rule 8 round/budget rules), `B2` (`repo-review/SKILL.md`), `B8` (`apply in revision`), `B9` (`factory-edge-cases.md`, `Check cap extension`, `control-session/SKILL.md:43`), or `B11` (pre-`#412` / pre-`#691` clauses).
- **R28 (Docs lint & size invariant):** WHEN `npm run test:docs` and `npm run check:docs` run on the branch, THEN `test:docs` passes (`30/30`), `AGENTS.md` is `<= 20,480` bytes (`19,671` bytes), and `check:docs` produces 0 new warnings compared with `main` (only the 5 pre-existing unrelated warnings remain).
- **R29 (Failure-path stop):** IF any acceptance script, `timeline.test.mjs`, `test_decision_log.py`, `test:docs`, or `check:docs` fails, OR if any `git grep` scan shows an un-updated active caller to a deleted heading in `factory.md`, `factory-control.md`, `factory-implementation.md`, or skills, THEN the implementer stops before push/merge (or follows Section 10 stop rule if a contract change is needed).
- **R30 (Decision / script invariants):** WHEN `scripts/decision-log.py` runs unit tests (`test_decision_log.py`), THEN all 28 tests pass without functional change (`scripts/decision-log.py` touches only comment line 21).

---

## 5. Invariants and safety rules

- AGENTS.md hard safety rules 1 to 12 stay intact; in particular, rule 10 (`AGENTS.md:48`) keeps its hook-coverage sentences (`A14` rejected), and no session writes the `@codex` mention string in any GitHub issue comment or unauthorized PR comment.
- AGENTS.md Verdict integrity stays intact; baseline `1A + 2B + 3A` leaves `results/**` and `scenarios/**` untouched.
- No `.github/workflows/**` file changes (`check-offline.sh` trigger and permission invariants hold).
- No Azure dispatch, no persistent/ephemeral Terraform change, no new NuGet package or `.csproj`/`.sln*` change (under baseline `1A + 2B + 3A`).
- `.claude/skills/*` symlinks remain intact symlinks to `.agents/skills/*`.
- Class `A1` is NOT admitted by this pull request (`docs/agents/factory-merge-autonomy.md:49`).

---

## 6. Test map

| Requirement | Named test / check | Input | Literal expected value & boundary |
|---|---|---|---|
| `R1` to `R20`, `R22` to `R26` | Python contract-verification script (run in acceptance step) | All 31 edited files on PR branch vs Section 3 contracts | Exit `0`; every Section 3 `new` string occurs `>= 1` time (`1` where unique), zero deleted strings remain in active files, and `docs/agents/history.md` contains all moved sections |
| `R10`, `R28` | `npm run test:docs` (`scripts/tests/docs-check.test.mjs`) & `npm run check:docs` (`scripts/check-docs.mjs`) | Full tracked Markdown tree | `test:docs`: `30` pass, `0` fail; `AGENTS.md` size `19671` bytes (`<= 20480`, boundary `20480` pass / `20481` fail per `docs-check.test.mjs:299`); `check:docs`: `0` new warnings beyond the 5 pre-existing (`factory-scenarios.md:10`, `history.md:9`, `items/404/pr2-receipt.md:80`, `items/435/plan-verification-speed.md:80`, `items/471/state.md:2`) |
| `R21` | `node --test scripts/tests/timeline.test.mjs` (`skill_section`, `template_line`, and 34 existing tests) | `.agents/skills/implement-plan/SKILL.md`, `.github/pull_request_template.md`, `scripts/timeline/{event.sh,render.mjs}` | `36` pass, `0` fail; `SKILL.md` contains `\n## Steps\n` and excludes `## Timeline record`, `scripts/timeline/event.sh`, `scripts/timeline/render.sh`; PR template `l[14]` and `l[15]` match lines 15-16 and exclude `Timeline record` |
| `R23` | Python B7 caller & Markdown link audit script | All tracked active files (excluding `docs/agents/history.md`, `items/**`, `docs/operations/evidence/**`, `docs/operations/factory-overview/receipt.md`, and under baseline `1A+2B` excluding `results/`, `scenarios/*/expected.yaml`, `src/`, `tests/`) | `0` citations linking or pairing `factory.md`, `factory-control.md`, `factory-implementation.md`, or `SKILL.md` with any deleted/moved heading; `0` broken local `#anchor` links |
| `R27` | `git diff 3286582f8e18c8e9428bdd02ad0d96cedb768f5d...HEAD` line-preservation check | Protected lines for `A14`, `B1`, `B2`, `B8`, `B9`, `B11`, `control-session/SKILL.md:43,91`, `factory.md:123`, `factory-implementation.md:63-65` | Byte-for-byte identical to `3286582f8e18c8e9428bdd02ad0d96cedb768f5d` |
| `R26` | `python3 -I -m unittest discover -s scripts/tests -p test_build_file_gate.py -v` | Existing 39 G4 test cases on `main` | Exit `0`, `Ran 39 tests ... OK` |
| `R30` | `python3 -m unittest discover -s scripts/tests -p test_decision_log.py -v` | Existing 28 decision-log tests + updated `scripts/decision-log.py:21` comment | Exit `0`, `Ran 28 tests ... OK` |
| `R29` | Hosted `.NET verification` + `docs-advisory` | PR diff against `main` | `docs_only=false`, `Build-file gate` (`no build files changed`, `39` tests), `mutation-qualification` pass, `.NET verification` pass, `Lifecycle verification` pass, `Terraform verification` pass, `Codex review gate` pass on merge group |

---

## 7. Deployment assumptions

`None.` All `G4` live facts were verified via GitHub REST API against completed `main` run `47796583527` / job `146551835415` (`2026-12-07T10:05:27Z`, `3286582f8e18c8e9428bdd02ad0d96cedb768f5d`) before drafting Revision 2.

---

## 8. Acceptance commands

1. `npm run test:docs` -> exits `0` (`30` tests pass, `0` fail).
2. `npm run check:docs` -> exits `0` (`Documentation scan completed. Warnings are advisory; external URLs were not checked.`, `5` pre-existing warnings only, `0` warnings in changed files other than pre-existing `docs/agents/history.md:9` `S0`).
3. `node --test scripts/tests/timeline.test.mjs` -> exits `0` (`36` tests pass, `0` fail; required locally because no CI workflow runs `timeline.test.mjs`).
4. `python3 -m unittest discover -s scripts/tests -p test_decision_log.py -v` -> exits `0` (`Ran 28 tests ... OK`).
5. `python3 -I -m unittest discover -s scripts/tests -p test_build_file_gate.py -v` -> exits `0` (`Ran 39 tests ... OK`).
6. Read-only Python verification script checking:
   - `git diff --name-only origin/main...HEAD` matches the exact allowed file set;
   - all rejected texts (`A14`, `B1`, `B2`, `B8`, `B9`, `B11`, `control-session/SKILL.md:43,91`) match `3286582f8e18c8e9428bdd02ad0d96cedb768f5d`;
   - `AGENTS.md` size is `<= 20480` bytes (`19671` under baseline);
   - zero active broken `B7` citations or local Markdown `#anchor` links remain;
   - zero non-ASCII punctuation exists in any changed file.
7. Pre-PR cold review (`docs/agents/pull-requests.md` rule 8) and final-head hosted CI (`docs-advisory`, `.NET verification`, `Lifecycle verification`, `Terraform verification`, `Codex review gate`).

---

## 9. Plan-check questions (`docs/agents/factory-planning.md` step 1)

- **(a) Steps whose effort scales with a number unknown at planning time, and cap/sample size:**
  None inside the implementation changes: all edited files (`31` files under baseline `1A + 2B + 3A`; bounded alternatives in Section 11), all deleted/moved rules, and all test assertions are fixed at planning time. Cold review uses the fixed cumulative budget in `docs/agents/pull-requests.md:30` (at most 2 comprehensive passes plus 2 focused rounds), and hosted Codex review uses the fixed limit in `docs/agents/pull-requests.md:40` (at most 3 fix rounds).
- **(b) Where the plan is stricter than its parent plan, and why:**
  Not applicable (no parent item plan; issue `#822` is a standalone issue governed by its body, Decision `7478248568`, and Decision `7491663933`). Under Decision `7491663933`'s `B7` condition ("update all callers so no plain-text citation breaks"), baseline `1A + 2B + 3A` retains the two 3-line stubs (`## Plan template` and `## Evidence pack`) in `factory.md` and leaves dated historical receipt `docs/operations/factory-overview/receipt.md` unchanged to avoid editing immutable `results/`, existing `expected.yaml` (`AGENTS.md:126` P0), C5 mutation inputs (`src/Parchwell.Scenarios/`), or historical point-in-time records without Hari's explicit choice in `OQ1` to `OQ3`.
- **(c) Tests or checks depending on code, data, or behaviour neither on `main` nor in the pull request:**
  `None.` All local acceptance checks (`npm run test:docs`, `npm run check:docs`, `node --test scripts/tests/timeline.test.mjs`, `test_decision_log.py`, `test_build_file_gate.py`) and hosted `.NET verification` / `docs-advisory` jobs run on files already on `main` plus this pull request's changes. (`Codex review gate` waits on the hosted GitHub Codex app, which operates outside the codebase for every PR.)
- **(d) Routes on `main` at `3286582f8e18c8e9428bdd02ad0d96cedb768f5d` this plan depends on:**
  1. **`.NET verification` - `scope-gate` (`Docs skip gate`):** `.github/workflows/dotnet-verification.yml:15-34` runs `scripts/docs-skip-gate.py`. At `scripts/docs-skip-gate.py:136-138`, `is_allowlisted_doc` returns `true` only for `ROOT_DOCS` and `docs/**/*.md` excluding `docs/operations/workflows/`. Because this PR edits `.agents/skills/*.md`, `.github/CODEOWNERS`, `.github/pull_request_template.md`, `scripts/decision-log.py`, and `scripts/tests/timeline.test.mjs`, `docs_only` is `false`, so all `.NET verification` jobs run.
  2. **`.NET verification` - `build-file-gate` (`G4`):** `.github/workflows/dotnet-verification.yml:147-186` runs `scripts/gate-route.py --gate G4 -- python3 -I scripts/build-file-gate.py check` and `scripts/tests/test_build_file_gate.py`. Under baseline `1A + 2B + 3A`, no `*.csproj`, `*.sln*`, or `packages*.lock.json` file is modified (`scripts/build-file-gate.py:108-119,386-389`), so `check` outputs `no build files changed` and exits `0`, and `test_build_file_gate.py` passes (`39/39`).
  3. **`.NET verification` - `mutation-qualification` (`G3` & `c5_runtime.py`):** `.github/workflows/dotnet-verification.yml:187-233` runs `scripts/mutation-gate-inputs.py` and `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check`. Under baseline `1A + 2B + 3A`, no file in `stryker-c5-config.json`, `c5-runtime-qualification.json`, `c5-fast-suite-excluded.json`, `tests/Parchwell.Verifier*/`, or `c5-runtime-qualification.json`'s `shared_inputs` (including `src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs:306` and `src/Parchwell.Scenarios/Loading/DefinitionReader.cs:46`) changes, so `mutation-qualification` accepts the PR. (If Hari picks `OQ2` Option `2C`, `c5-runtime-qualification.json` must be renewed and a post-merge `verifier-c5-mutation.yml` run on `main` becomes required.)
  4. **`.NET verification` - `dotnet-tests`, `worker-images`, and aggregate `.NET verification` (`G2`, `check-dotnet-matrix.py`, `azure-trigger-gate.py`, `test_decision_log.py`):** `.github/workflows/dotnet-verification.yml:35-146,234-331`. Under baseline `1A + 2B + 3A`, no `.cs`, `.csproj`, or `.github/workflows/*.yml` file changes; `scripts/decision-log.py` modifies only comment line 21 while leaving constants and logic untouched, so `test_decision_log.py` (`28/28`) and all remaining `.NET verification` unit checks pass (`check-dotnet-matrix.py`, `azure-trigger-gate.py`, `check-verifier-tests.py`, `test_gate_route.py`, `test_docs_skip_gate.py`, `test_codex_review_gate.py`, `test_run_mutation_tests.py`).
  5. **`Lifecycle verification`:** `.github/workflows/dotnet-verification.yml:332-406` runs `infra/scripts/lifecycle/check-offline.sh`, `infra/scripts/tests/`, `test_azure_cli_session.py`, and `charts/parchwell/tests/check-loadgen-host.sh`. None of those scripts or tests read governance markdown files, `.github/CODEOWNERS`, `.github/pull_request_template.md`, `scripts/decision-log.py`, or `scripts/tests/timeline.test.mjs`, and no workflow/infra/chart file changes (`check-offline.sh:72-120` trigger checks stay green).
  6. **`Terraform verification`:** `.github/workflows/dotnet-verification.yml:426-494` validates `infra/{persistent,ephemeral,cluster}` and `tests/terraform`, which are untouched.
  7. **`Codex review gate` (`G1`) and `main-protection` ruleset:** `.github/workflows/dotnet-verification.yml:407-425`, `scripts/codex-review-gate.py`, and `docs/agents/factory-implementation.md:49,52`. Baseline `1A + 2B + 3A` leaves `results/**` and existing `scenarios/*/expected.yaml` untouched (`AGENTS.md:126` P0 avoided; under `1C`, Hari's explicit authorization and merge resolves the P0 escalation). Required reviewers (`repo-owners`) routes merge to Hari because Hari-only paths are modified.
  8. **`docs-advisory` / `npm run check:docs` / `npm run test:docs`:** `.github/workflows/docs-advisory.yml:1-24`, `scripts/check-docs.mjs:10-30`, `scripts/docs-rules.mjs:69-98`, `.remarkrc.mjs:5-7`. Validates `AGENTS.md <= 20480` bytes (`19,671` bytes), ASCII punctuation, `ADR-NNN`/`SNN` definitions against `docs/blueprint.md` (verified: 0 new undefined identifiers in any changed file), and `remark-validate-links` relative file/heading anchors. Retaining `#plan-template` and `#evidence-pack` in `docs/agents/factory.md` under baseline `1A + 2B` keeps all `results/*.md` links valid (`0` new `missing-heading` warnings; Option `1B` would trigger 9 new `missing-heading` warnings in `results/*.md`).
  9. **`scripts/tests/timeline.test.mjs` (local Node test suite):** `scripts/tests/timeline.test.mjs:691-711` asserts the deleted `implement-plan` `## Timeline record` text and `.github/pull_request_template.md:16`. Updating `skill_section` and `template_line` per Decision `7491663933` (`B3`) ensures this check passes (`36/36`) instead of rejecting the PR.

---

## 10. Stop rule

If the implementer needs to change any external contract, requirement, scope boundary, or rejected item (`A14`, `B1`, `B2`, `B8`, `B9`, `B11`), or if an acceptance command or CI route fails unexpectedly, the implementer stops and hands off on issue `#822` under `AGENTS.md` GOVERNANCE "Handoffs".

---

## 11. Open questions for Hari

### OQ1 (`B7`): `## Evidence pack` stub (`docs/agents/factory.md:169-171`, `104` bytes) vs immutable `results/` and `scenarios/*/expected.yaml`

- **Evidence (`3286582`):** A full-repo scan found `9` Markdown `#evidence-pack` links across `8` published `results/*.md` files (`B01`, `B03`, `B05`, `B08`, `C12`, `E01`, `F04` [2 links], `F06`), `22` plain-text `factory.md` + `Evidence pack` lines across `22` `results/` files, and `17` lines across `15` `scenarios/*/expected.yaml` files. `AGENTS.md:126` flags any edit under `results/` or to an existing `expected.yaml` outside a `verdict` PR as P0; deleting `## Evidence pack` from `factory.md` without updating `results/*.md` causes `remark-validate-links` (`npm run check:docs` and `docs-advisory.yml`) to report `9` new `missing-heading` warnings and breaks clickable links in published verdicts.
- **Options:**
  - **Option 1A (Recommended, plan baseline):** Keep the 3-line `## Evidence pack` pointer stub (`104` bytes) in `docs/agents/factory.md` for immutable published results and `expected.yaml` files while updating all active callers in Section 3 to `factory-scenarios.md`. `0` P0s, `0` new `check:docs` warnings, `0` broken links in `results/`.
  - **Option 1B:** Delete `## Evidence pack` from `docs/agents/factory.md` (`-168` bytes total vs `1A`, `-4` lines in `factory.md`: delete `factory.md:169-171` and change `factory.md:15`'s second sentence to `Only the "Plan template" heading pointer remains below for immutable C5 mutation-input comments.`) and leave `results/` and `scenarios/*/expected.yaml` untouched, accepting `9` permanent `missing-heading` warnings in `results/*.md` (noted as one blanket disposition in the PR description under `pull-requests.md` rule 8) and broken `factory.md#evidence-pack` links in published verdicts.
  - **Option 1C:** Delete `## Evidence pack` from `docs/agents/factory.md` and explicitly authorize updating the `8` `results/*.md` files (plus optionally the `22` plain-text `results/` files and `15` `expected.yaml` files) in this PR, accepting the Code Review Rules P0 escalation on Hari's merge (`pull-requests.md` rule 8 paragraph 3).

### OQ2 (`B7`): `## Plan template` stub (`docs/agents/factory.md:165-167`, `102` bytes) vs `src/Parchwell.Scenarios/` C5 mutation inputs

- **Evidence (`3286582`):** Two C# comment lines inside `src/Parchwell.Scenarios/` (`Contracts/ScenarioContracts.cs:306` and `Loading/DefinitionReader.cs:46`) cite `docs/agents/factory.md` Plan template, and both files are hashed `shared_inputs` in `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json:19197,19202`. A third comment in `tests/Parchwell.Scenarios.Tests/ScenarioLoaderTests.cs:137` also cites `docs/agents/factory.md` Plan template (not a mutation input). Editing the two `src/Parchwell.Scenarios/` files triggers `c5_runtime.py check` failure unless `c5-runtime-qualification.json` is renewed and requires a post-merge `verifier-c5-mutation.yml` campaign on `main` before the next verdict (`docs/agents/factory-scenarios.md:20`).
- **Options:**
  - **Option 2B (Recommended, plan baseline):** Keep the 3-line `## Plan template` pointer stub (`102` bytes) in `docs/agents/factory.md` while updating all Markdown callers (`ADR-019.md:22`, `phantom-spike/README.md:172`, `scenario-contract.md:43`) to `factory-planning.md`. `0` `.cs` edits, `0` C5 mutation-input churn.
  - **Option 2A:** Delete `## Plan template` (`-151` bytes vs `2B`, `-4` lines in `factory.md`: delete `factory.md:165-167` and change `factory.md:15`'s second sentence to `Only the "Evidence pack" heading pointer remains below for immutable published results and expected.yaml files.`; if chosen together with `1B`, delete the entire `Only the ...` sentence in `factory.md:15`, leaving only `Wherever a rule names \`docs/agents/factory.md\` as a whole, the split role files count as part of it.`, saving `367` bytes / `8` lines vs `1A + 2B`), update `tests/Parchwell.Scenarios.Tests/ScenarioLoaderTests.cs:137` (`+9` bytes) if desired, and leave the two `src/Parchwell.Scenarios/` comments relying on the whole-file rule (`factory.md:15`) until the next PR touching `Parchwell.Scenarios`.
  - **Option 2C:** Delete `## Plan template` from `factory.md`, update all three `.cs` comment lines, renew `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, and run `verifier-c5-mutation.yml` on `main` after merge.

### OQ3 (`B7`, `A2`, `A12`, `B4`, `B5`, `B6`): Historical 2026-11-06 validation receipt (`docs/operations/factory-overview/receipt.md`) and verdict scripts (`docs/operations/evidence/*/make_results.py`)

- **Evidence (`3286582`):** `docs/operations/factory-overview/receipt.md` is a dated 2026-11-06 validation receipt for issue `#394` (line 101 records pre-`#270` single-account authorship, line 102 cites retired `"Item state file"`, line 116 says `read 2026-11-06`). It contains `16` lines pairing `docs/agents/factory.md` with moved headings (`L11,83,84,87,88,89,90,91,93,108,109,110,111,113,114,123`), `2` lines citing `CLAUDE.md "Before opening a pull request" item 2` (`L85,121`), and `0` Markdown `#anchor` links to `factory.md`. `docs/operations/evidence/issue-{649-c18,680-c06,782-c04}-verdict/make_results.py` contain `3` generator lines matching published results.
- **Options:**
  - **Option 3A (Recommended, plan baseline):** Leave `docs/operations/factory-overview/receipt.md` and `docs/operations/evidence/*/make_results.py` unchanged as historical point-in-time records (consistent with `items/*/state.md` and `items/*/receipt.md`).
  - **Option 3B:** Update the `16` moved-heading `factory.md` lines and `2` `CLAUDE.md` item 2 lines in `docs/operations/factory-overview/receipt.md` to their new owning files/item numbers (`+18/-18` lines in `receipt.md`) while keeping `docs/operations/evidence/` and `items/` untouched.

---

## 12. Sources and live-fact reads

- Base `main` commit `3286582f8e18c8e9428bdd02ad0d96cedb768f5d`: all 31 files in Section 2 plus `.agents/skills/repo-review/SKILL.md`, `docs/agents/factory-scenarios.md`, `docs/agents/factory-stacked.md`, `docs/agents/factory-edge-cases.md`, `docs/blueprint.md`, `.github/workflows/dotnet-verification.yml`, `.github/workflows/docs-advisory.yml`, `scripts/docs-skip-gate.py`, `scripts/check-dotnet-matrix.py`, `scripts/build-file-gate.py`, `scripts/tests/test_build_file_gate.py`, `scripts/gate-route.py`, `scripts/docs-rules.mjs`, `scripts/check-docs.mjs`, `.remarkrc.mjs`, `infra/scripts/lifecycle/check-offline.sh`, `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, `docs/operations/factory-overview/receipt.md`, `src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs`, `src/Parchwell.Scenarios/Loading/DefinitionReader.cs`, `tests/Parchwell.Scenarios.Tests/ScenarioLoaderTests.cs`.
- Historical commit `d6f565ccdefae04e8ba51132471195d0e66732d1:CLAUDE.md:50` (source citation for `A1` / Decision `7478248568`).
- GitHub REST live-fact read (`docs/agents/factory-planning.md` step 1 `Live facts`):
  - Endpoint: `GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/workflows/dotnet-verification.yml/runs?branch=main&per_page=10` and `GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/47796583527/jobs?per_page=100&page=1`.
  - Newest completed `main` run executing `Build-file gate`: run `47796583527`, `head_sha: 3286582f8e18c8e9428bdd02ad0d96cedb768f5d`, `created_at: 2026-12-07T10:05:27Z`, `status: completed`, `conclusion: success`, `event: push`.
  - Job `146551735755` (`Docs skip gate`): `conclusion: success`; job `146551835415` (`Build-file gate`): `conclusion: success` (steps `Check build files against the allowlist` and `Test the build-file gate` both `success`); job `146557401513` (`.NET verification`): `conclusion: success` (`Report docs-only verification skip` `skipped`).
- Issue `#822` body (`2026-12-07T18:49:13Z`), comments `7478248568`, `7483702080`, `7491663933`, `7492634086`, and Revision 1 check `7493614290`.

---

## 13. Size estimate (`plan-pr` rule 4)

All counts below are **estimates** computed by script on `2026-12-07` against `main` at `3286582f8e18c8e9428bdd02ad0d96cedb768f5d` (`pull-requests.md` rule 4) under baseline `Option 1A + Option 2B + Option 3A`:

- **Estimated changed files:** `31` files (`14` active core governance/skill files, `16` other active caller/template/test files, and `1` archival file `docs/agents/history.md`).
- **Estimated active-file line delta (30 active files, excluding `history.md`):** `+81` / `-258` lines (net `-177` lines).
- **Estimated active-file byte delta (30 active files, excluding `history.md`):** `-22,555` bytes (`-21,074` bytes across the 14 active governance/skill files; `-1,481` bytes across the 16 other active files including `-1,667` bytes in `scripts/tests/timeline.test.mjs`). `AGENTS.md` shrinks by `511` bytes (`20,182` -> `19,671` bytes).
- **Estimated total PR line and byte delta (all 31 files including `history.md`):** `+168` / `-259` lines (net `-91` lines), net `-8,373` bytes (`docs/agents/history.md` gains `+14,182` bytes / `+87` / `-1` lines).

---

## 14. Deferred work

`None` under baseline `Option 1A + Option 2B + Option 3A`.

- Class `A1` admission (`docs/agents/factory-merge-autonomy.md:49`) is outside issue #822's scope and remains a separate pull request under that rule.
- Conditional only if Hari overrides the baseline on `OQ1` or `OQ2`: selecting `Option 1B` defers updating `results/*.md` / `expected.yaml` (left permanently with 9 advisory `missing-heading` warnings unless later changed in a verdict PR); selecting `Option 2A` defers updating the two `src/Parchwell.Scenarios/` comment lines to the next pull request that modifies `Parchwell.Scenarios`.

---

## 15. Changes since Revision 1

Revision 2 addresses all four blocking findings and all four non-blocking findings from plan check `7493614290` (`https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/822#issuecomment-7493614290`):

1. **Blocking finding 1 (Section 1, Section 7, Section 12):** Updated live-fact citations to run `47796583527` (`3286582f8e18c8e9428bdd02ad0d96cedb768f5d`, `2026-12-07T10:05:27Z`, `Build-file gate` job `146551835415`, `.NET verification` job `146557401513`), removing the erroneous `was docs_only` claim.
2. **Blocking finding 2 (Section 3.4):** Updated `docs/agents/factory.md:136` instruction from `both` to `all three` occurrences of `"Control session" "Plan approval"`.
3. **Blocking finding 3 (Section 3.5):** Updated `docs/agents/factory-planning.md:7` instruction from `both` to `all three` occurrences of `step 3 "Standing approval"`.
4. **Blocking finding 4 (Section 3.14):** Pinned exact label-and-URL replacements for all six `docs/operations/verifier-mutation.md` lines (`10, 90, 138, 264, 293, 8175`), leaving historical check-output lines `4930` and `6505` untouched.
5. **Non-blocking findings 1 to 4:** Preserved the third `#264` PR provenance in `docs/agents/history.md` (`Section 3.11`), changed `docs/agents/factory-implementation.md:37`'s trailing semicolon to a period (`Section 3.6`), pinned exact conditional `factory.md:15` text for `OQ1 Option 1B` and `OQ2 Option 2A` (`Section 11`), and recomputed exact Section 13 byte/line estimates by script.
