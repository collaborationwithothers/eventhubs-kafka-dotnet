# claude-md-slim contract-grade plan

Revision: `r3`
Base commit (`origin/main`): `4d3da7bfa5c7ce664b0c0be2189ed1e041c33e05`

This plan defines Cut 3 of issue `#826`: slimming `CLAUDE.md` by moving four pull-request and end-of-session Claude Code sections (`Merging`, `Before opening a pull request`, `Handoffs`, and `Attribution`) into a new on-demand file, `docs/agents/claude-operations.md`. `CLAUDE.md` keeps `@AGENTS.md`, `Model bindings`, `Identity`, `Subagents`, `Task tracking`, and a compact four-row on-demand pointer table (`56 lines / 5,470 bytes`, `-3,286` bytes). All three Claude Code startup cells that count `CLAUDE.md` (`planning`, `implementation`, and `control-session`) drop by `3,263` to `3,286` bytes in `docs/engineering/startup-budgets.md`, while four non-Claude cells absorb small pointer-length raises (`+23` to `+64` bytes) from updating two active pointers, with no rule deleted, no `AGENTS.md` edit, and no `.claude/settings.json` change.

## Goal and authority

Goal: reduce the bytes every Claude Code session loads at startup by moving only the Claude-only sections needed by some roles or end-of-session steps out of `CLAUDE.md` into `docs/agents/claude-operations.md`, keeping `## Subagents` and `## Task tracking` in `CLAUDE.md`, recording a per-section role table, updating active pointers to the four moved sections, and updating the seven affected startup budgets to their measured values.

Non-goals: modifying `AGENTS.md` or `agentsMaxBytes`, changing `.claude/settings.json`, changing `docs/agents/history.md`, modifying skill definitions or scripts, or condensing `docs/agents/factory.md` (Cut 4).

### Authority chain (in creation order)

1. Issue `#826` body (`author`: `haripraghash-bot`, trusted): proposal for standing rule retirement, fix-it pointers, prose tightening, and loading checks.
2. `#826` [Decision `7580792334`](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7580792334) (`2026-12-10T09:02:40Z`): sets UTF-8 startup bytes per role and tool as the target, counts whole files, enforces failing startup budgets in CI, and requires one PR per cut lowering affected budgets (any raise is made in the same PR, on a path only Hari merges).
3. `#826` [Decision `7612631237`](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7612631237) (`2026-12-11T06:52:01Z`), point 6: specifies the `CLAUDE.md` cut so `CLAUDE.md` stays a small file holding the `@AGENTS.md` import, Claude's identity, and the model bindings, while `"Claude-only rules that only some roles need"` move to Claude-only places read on demand rather than to `AGENTS.md`.
4. `#893` [Decision `7668403439`](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/893#issuecomment-7668403439) (`2026-12-13T07:44:40Z`), adopted for Cut 3 by `#826` Decision `7893906398` point 2.3: folds the two-sentence `omitClaudeMd` verification wording update into the next `CLAUDE.md` change. Verified on `origin/main` at `4d3da7bfa5c7ce664b0c0be2189ed1e041c33e05`: **already applied** at `CLAUDE.md:43` and `docs/agents/history.md:42` by Cut 2 (PR `#963`). Cut 3 preserves that verified wording verbatim when relocating `## Before opening a pull request` and does not need to edit `docs/agents/history.md`.
5. `#826` [Decision `7893906398`](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7893906398) (`2026-12-20T20:23:44Z`): lifts the `#826` pause, sets the four-cut order (Cut 1 `AGENTS.md` tighten, Cut 2 `docs/agents/pull-requests.md` split, Cut 3 slim `CLAUDE.md`, Cut 4 condense `docs/agents/factory.md`), and requires one PR per cut.
6. `#826` [Decision `7904021856`](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7904021856) (`2026-12-21T06:42:26Z`), point 1: amends Decision `7612631237` point 3 so lowering `agentsMaxBytes` applies only to cuts meant to shrink `AGENTS.md`. Cut 3 leaves `AGENTS.md` and `agentsMaxBytes` unchanged.
7. `#826` [Decision `7926985711`](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7926985711) (`2026-12-21`), answering [plan check `7926688033`](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7926688033): keeps both `## Subagents` and `## Task tracking` in `CLAUDE.md`, moves only the four pull-request and end-of-session sections (`## Merging`, `## Before opening a pull request`, `## Handoffs`, `## Attribution`) to `docs/agents/claude-operations.md`, updates the two internal `"Subagents"` references on `CLAUDE.md:43` to point to `CLAUDE.md "Subagents"`, leaves `docs/agents/factory-implementation.md` line 7 unchanged, adds a per-section role table, recomputes all 15 startup budgets (`CLAUDE.md` `5,470` bytes, `-3,286` bytes), and folds in the P2 tightening of acceptance commands 2 and 3.

## Scope

### Files allowed to change (5 files)

All 5 files are Hari-only protected paths under `.github/CODEOWNERS:5-19` (`/docs/`, `/*.md`).

1. `CLAUDE.md` (modified)
2. `docs/agents/claude-operations.md` (created)
3. `docs/agents/factory-implementation.md` (modified: line 17 pointer only; line 7 unchanged)
4. `docs/agents/antigravity.md` (modified: line 19 pointer only)
5. `docs/engineering/startup-budgets.md` (modified: `budget` integer values of the 7 changed cells only)

Why `.claude/settings.json` is not changed: `AGENTS.md` "Implementer and reviewer" requires `Co-Authored-By: Claude <model name> <noreply@anthropic.com>`, where `<model name>` varies by role. Moving `## Attribution` (`217` bytes) to `docs/agents/claude-operations.md#attribution` instead of `.claude/settings.json` preserves that variable trailer format, avoids adding an unverified runtime setting assumption, and keeps all edits in root/docs Markdown so `scripts/docs-skip-gate.py` takes the `docs_only=true` path.

Why `docs/agents/history.md` is not changed: the `#893` Decision `7668403439` wording update is already on `origin/main` at `docs/agents/history.md:42` and `CLAUDE.md:43`.

### Per-section role table (`CLAUDE.md` on `4d3da7bfa5c7ce664b0c0be2189ed1e041c33e05`)

| Section | Bytes | Roles that need it | Disposition | Reason |
|---|---:|---|---|---|
| `## Model bindings` (`L7-27`) | 2,109 | planning, implementation, control-session | Keep in `CLAUDE.md` | Decision `7612631237` point 6 |
| `## Identity` (`L28-31`) | 382 | planning, implementation, control-session | Keep in `CLAUDE.md` | Decision `7612631237` point 6 |
| `## Subagents` (`L45-49`) | 1,107 | planning, plan-check (readers), implementation, control-session | Keep in `CLAUDE.md` | Decision `7926985711`; applies to every spawn, so moving it forces an extra mid-session read across spawning roles |
| `## Task tracking` (`L50-59`) | 1,030 | cloud/background main sessions | Keep in `CLAUDE.md` | Decision `7926985711`; rule 1 requires `TaskCreate` before any other tool call, so reading an on-demand file first would break it |
| `## Merging` (`L32-35`) | 450 | implementation, control-session (merge time only) | Move to `docs/agents/claude-operations.md` | Used only when enabling or disabling auto-merge |
| `## Before opening a pull request` (`L36-44`) | 2,207 | implementation (PR / cold-review time only) | Move to `docs/agents/claude-operations.md` | Not needed by planning, plan-check, or control-session |
| `## Handoffs` (`L60-65`) | 1,049 | any role posting end-of-session handoff/completion | Move to `docs/agents/claude-operations.md` | End-of-session only; Stop hook enforces in GitHub Actions or when `PARCHWELL_HANDOFF=enforce` |
| `## Attribution` (`L66-68`) | 217 | roles committing changes (commit time only) | Move to `docs/agents/claude-operations.md` | Needed only when writing a commit trailer |

Total-read tradeoff (computed by script): a session that loads `docs/agents/claude-operations.md` mid-task (for example, an implementing session opening a PR) reads `5,470 + 4,205 = 9,675` bytes (`+919` bytes compared to `8,756` today, plus one extra file read). Planning, plan-check, and control sessions save `3,286` bytes at startup and do not load `docs/agents/claude-operations.md` when spawning subagents or tracking tasks.

### Paths that must not change

- `AGENTS.md`
- `docs/agents/history.md` and every other file under `docs/agents/` not listed in Files allowed to change
- `.agents/skills/`, `.claude/`, `.codex/`, `.github/`
- `scripts/`, `docs/engineering/documentation-checks.md`
- `src/`, `tests/`, `scenarios/`, `results/`, `infra/`
- `docs/operations/factory-overview/` (historical diagram and receipt files; untouched)

### Size estimate

Estimate (`2026-12-21`, basis: exact byte and line counts of `CLAUDE.md`, `docs/agents/factory-implementation.md`, and `docs/agents/antigravity.md` at `4d3da7bfa5c7ce664b0c0be2189ed1e041c33e05` measured by script): 5 files, `76` diff lines (`45` added or replaced, `31` deleted or replaced: `CLAUDE.md` 22 deleted + 10 added, `docs/agents/claude-operations.md` 26 added, `docs/agents/factory-implementation.md` 1 replaced, `docs/agents/antigravity.md` 1 replaced, `docs/engineering/startup-budgets.md` 7 replaced). `CLAUDE.md` drops from 68 lines / `8,756` bytes to 56 lines / `5,470` bytes (`-3,286` bytes); `docs/agents/claude-operations.md` is created at 26 lines / `4,205` bytes; `docs/agents/factory-implementation.md` grows by `+23` bytes (`14,384` -> `14,407`); `docs/agents/antigravity.md` grows by `+41` bytes (`5,629` -> `5,670`). Across the 15 startup cells, **7 cells change** (`planning`/`claude-code` `95556` -> `92270`, `planning`/`antigravity` `92429` -> `92470`, `implementation`/`claude-code` `105086` -> `101823`, `implementation`/`codex` `96330` -> `96353`, `implementation`/`antigravity` `101959` -> `102023`, `control-session`/`claude-code` `87933` -> `84647`, `control-session`/`antigravity` `84806` -> `84847`) and **8 cells remain unchanged**.

## External contracts

### `CLAUDE.md`

Keep `CLAUDE.md:1-31` verbatim (line 31 is already a blank line), followed immediately by `CLAUDE.md:45-59` verbatim (`## Subagents` and `## Task tracking`; line 59 is already a blank line), followed immediately by this exact section (no extra blank line):

```markdown
## On-demand Claude bindings

Load only the section your task triggers; this file holds only startup bindings.

| When | Read |
|---|---|
| Merging or enabling auto-merge | [claude-operations.md#merging](docs/agents/claude-operations.md#merging) |
| Opening a PR or running cold review | [claude-operations.md#before-opening-a-pull-request](docs/agents/claude-operations.md#before-opening-a-pull-request) |
| Posting a handoff or completion comment | [claude-operations.md#handoffs](docs/agents/claude-operations.md#handoffs) |
| Commit trailer format | [claude-operations.md#attribution](docs/agents/claude-operations.md#attribution) |
```

### `docs/agents/claude-operations.md`

Create the file with this exact header and intro:

```markdown
# Claude Code on-demand bindings

This file holds Claude-specific bindings that only some roles or end-of-session steps need, loaded on demand rather than at startup and referenced from [CLAUDE.md](../../CLAUDE.md#on-demand-claude-bindings). Where repository rules cite Claude bindings moved from `CLAUDE.md`, this file counts as part of `CLAUDE.md`.
```

Follow it with a blank line and the exact text of `CLAUDE.md:32-44` followed by `CLAUDE.md:60-68` on `4d3da7bfa5c7ce664b0c0be2189ed1e041c33e05` (`## Merging`, `## Before opening a pull request`, `## Handoffs`, `## Attribution`), including the verified `omitClaudeMd` sentence from `CLAUDE.md:43`, with only these six replacements applied:

- `](docs/agents/history.md#` -> `](history.md#` (4 occurrences: line 34 in `## Merging`, twice on line 43 in `## Before opening a pull request`, and line 64 in `## Handoffs`)
- `](docs/agents/session-rules.md)` -> `](session-rules.md)` (1 occurrence: line 38 in `## Before opening a pull request`)
- `](docs/agents/pull-requests.md)` -> `](pull-requests.md)` (1 occurrence: line 38 in `## Before opening a pull request`)
- `](docs/agents/factory-stacked.md)` -> `](factory-stacked.md)` (1 occurrence: line 42 in `## Before opening a pull request`)
- `as the one exception to "Subagents" below` -> `as the one exception to CLAUDE.md "Subagents"` (1 occurrence: line 43 in `## Before opening a pull request`)
- `as "Subagents" requires` -> `as CLAUDE.md "Subagents" requires` (1 occurrence: line 43 in `## Before opening a pull request`)

No other wording in the four relocated sections changes.

### Pointer updates

- `docs/agents/factory-implementation.md` line 17: replace `CLAUDE.md "Handoffs"` with `docs/agents/claude-operations.md "Handoffs"`. Leave `docs/agents/factory-implementation.md` line 7 unchanged (`CLAUDE.md "Model bindings"` and `CLAUDE.md "Subagents"` both remain in `CLAUDE.md`).
- `docs/agents/antigravity.md` line 19: replace ``in `CLAUDE.md` come`` with `in [claude-operations.md](claude-operations.md#merging) come`.

### `docs/engineering/startup-budgets.md`

- Leave every `reads` array, `loading` value, and `basis` string unchanged (`docs/agents/claude-operations.md` is on-demand, not a startup read).
- Set only the `budget` integer values of the 7 changed cells to the exact values printed by `python3 -I scripts/startup-bytes.py measure --rev HEAD`.

## Requirements

- **R1 (`CLAUDE.md` slimming).** WHEN `CLAUDE.md` is updated, THEN it contains `CLAUDE.md:1-31` and `CLAUDE.md:45-59` from base `4d3da7bfa5c7ce664b0c0be2189ed1e041c33e05` verbatim, followed immediately by `## On-demand Claude bindings` with the exact 4-row table in External contracts (no `Subagents` or `Task tracking` rows), and no other section. WHEN `CLAUDE.md` is measured, THEN it is exactly `56` lines and `5,470` UTF-8 bytes (`-3,286` bytes vs `8,756`).
- **R2 (`docs/agents/claude-operations.md` creation).** WHEN `docs/agents/claude-operations.md` is created, THEN it opens with the exact `# Claude Code on-demand bindings` heading and two-sentence intro in External contracts, contains the four relocated sections (`## Merging`, `## Before opening a pull request`, `## Handoffs`, `## Attribution`) from `CLAUDE.md:32-44` + `CLAUDE.md:60-68` verbatim including the verified `omitClaudeMd` sentence from `CLAUDE.md:43`, applies only the six replacements listed in External contracts, is exactly `26` lines and `4,205` UTF-8 bytes, contains no remaining `](docs/agents/` links, and contains ASCII-only characters. IF any relocated rule sentence or the `omitClaudeMd` wording differs beyond those six replacements, THEN the implementation fails verification and must be restored before review.
- **R3 (Stale pointer updates).** WHEN active governance docs are updated, THEN `docs/agents/factory-implementation.md` line 17 and `docs/agents/antigravity.md` line 19 match External contracts verbatim, `docs/agents/factory-implementation.md` line 7 is unchanged, and the stale-pointer `git grep` command in Acceptance commands exits `1` (0 matches). IF any match appears in the scanned active paths, THEN that stale pointer must be fixed or, if outside the 5 allowed files, the implementer stops under Stop rule.
- **R4 (Startup budget ratchet).** WHEN `docs/engineering/startup-budgets.md` is updated, THEN only the `budget` integers of the 7 changed cells change: all three Claude Code cells that read `CLAUDE.md` drop (`planning`/`claude-code` `95556` -> `92270`, `implementation`/`claude-code` `105086` -> `101823`, `control-session`/`claude-code` `87933` -> `84647`), the four non-Claude cells reading `docs/agents/factory-implementation.md` (`+23` bytes) and/or `docs/agents/antigravity.md` (`+41` bytes) take the exact pointer-length raises (`planning`/`antigravity` `92429` -> `92470`, `implementation`/`codex` `96330` -> `96353`, `implementation`/`antigravity` `101959` -> `102023`, `control-session`/`antigravity` `84806` -> `84847`), and the other 8 cells remain at baseline. Those four non-Claude raises are made in the same Hari-only PR under `#826` Decision `7580792334` point 5 and authorized by Hari's `## Approval` of this plan and merge of the PR. `python3 -I scripts/startup-bytes.py check --rev HEAD` exits `0` and prints `startup-bytes: PASS 15 cells`, and the PR description includes the before-and-after table for every changed cell. IF any other cell changes, any budget differs from the measured value, or `check` fails, THEN the change fails verification.
- **R5 (Documentation checks and docs-only gate).** WHEN verification runs on the branch commit, THEN `npm run check:docs` exits `0` with 0 warnings in the 5 changed files (pre-existing warnings in unchanged files receive one blanket line in the PR description under `docs/agents/pull-requests.md` rule 8), `npm run test:docs` exits `0`, and `git diff --name-only origin/main...HEAD` lists only the 5 allowed paths, all matching `scripts/docs-skip-gate.py` allowlist rules (`CLAUDE.md` in `ROOT_DOCS` and 4 `docs/*.md` files).

## Invariants and safety rules

- No binding rule is deleted or weakened; all four moved sections remain byte-identical except for the four relative link prefixes and the two internal `"Subagents"` cross-references on `CLAUDE.md:43`.
- `CLAUDE.md` keeps `@AGENTS.md` on line 1, `## Model bindings`, `## Identity`, `## Subagents`, and `## Task tracking` verbatim.
- `AGENTS.md` and `agentsMaxBytes` (`14085`) do not change (`#826` Decision `7904021856` point 1).
- No edit touches `.claude/`, `.codex/`, `.agents/skills/`, `.github/`, `scripts/`, `scenarios/`, `results/`, or `infra/`.
- All 5 changed files are Hari-only protected paths (`.github/CODEOWNERS:5-19`), so Hari approves the PR; auto-merge may be enabled once all other conditions of `docs/agents/merge-procedure.md` "Merge rule" hold on the recorded head.
- ASCII punctuation only; no em/en dashes.

## Baseline on `origin/main` (`4d3da7bfa5c7ce664b0c0be2189ed1e041c33e05`)

Measured with `python3 -I scripts/startup-bytes.py measure --rev origin/main` (`startup-bytes: PASS 15 cells`) and `git show 4d3da7bfa5c7ce664b0c0be2189ed1e041c33e05:CLAUDE.md | wc -c` (`8756` bytes):

| Role | Tool | Bytes | Files | Unverified loads | Expected after Cut 3 (estimate) |
|---|---|---:|---:|---:|---:|
| planning | claude-code | 95556 | 6 | 0 | 92270 |
| planning | codex | 86800 | 5 | 4 | 86800 |
| planning | antigravity | 92429 | 6 | 2 | 92470 |
| plan-check | claude-code | 85010 | 6 | 0 | 85010 |
| plan-check | codex | 85162 | 6 | 6 | 85162 |
| plan-check | antigravity | 83963 | 5 | 2 | 83963 |
| implementation | claude-code | 105086 | 7 | 0 | 101823 |
| implementation | codex | 96330 | 6 | 5 | 96353 |
| implementation | antigravity | 101959 | 7 | 2 | 102023 |
| cold-review | claude-code | 50791 | 5 | 0 | 50791 |
| cold-review | codex | 49985 | 4 | 4 | 49985 |
| cold-review | antigravity | 49985 | 4 | 2 | 49985 |
| control-session | claude-code | 87933 | 6 | 0 | 84647 |
| control-session | codex | 79177 | 5 | 4 | 79177 |
| control-session | antigravity | 84806 | 6 | 2 | 84847 |

`CLAUDE.md` section byte counts on `4d3da7bfa5c7ce664b0c0be2189ed1e041c33e05` (by script):

- Preamble (`L1-6`): `205` bytes
- `## Model bindings` (`L7-27`): `2,109` bytes
- `## Identity` (`L28-31`): `382` bytes
- `## Merging` (`L32-35`): `450` bytes
- `## Before opening a pull request` (`L36-44`): `2,207` bytes
- `## Subagents` (`L45-49`): `1,107` bytes
- `## Task tracking` (`L50-59`): `1,030` bytes
- `## Handoffs` (`L60-65`): `1,049` bytes
- `## Attribution` (`L66-68`): `217` bytes

## Test map

| Requirement | Check | Input / scope | Literal expected value / boundary |
|---|---|---|---|
| R1 | Byte size, line count, and kept-sections check | `CLAUDE.md` vs `4d3da7bfa5c7ce664b0c0be2189ed1e041c33e05:CLAUDE.md` | `c[:31] == b[:31]`, `c[31:46] == b[44:59]`, `56` lines, `5470` bytes |
| R2 | Header/intro, relocated-text, cross-ref, and ASCII check | `docs/agents/claude-operations.md` vs `CLAUDE.md:32-44` + `CLAUDE.md:60-68` | Starts with exact `# Claude Code on-demand bindings` header+intro; ends with transformed `CLAUDE.md:32-44` + `CLAUDE.md:60-68`; `26` lines, `4205` bytes; `0` `](docs/agents/` links; `0` non-ASCII characters |
| R3 | Stale-pointer `git grep` | Active paths (`AGENTS.md`, `CLAUDE.md`, `docs/agents/`, `docs/engineering/`, `.agents/skills/`, `.claude/`, `.codex/`, `scripts/`) | Exit `1` (`0` matches) for stale-pointer regex covering the 4 moved sections and ``in `CLAUDE.md` come`` |
| R4 | `python3 -I scripts/startup-bytes.py check --rev HEAD` | `docs/engineering/startup-budgets.md` at `HEAD` | Exit `0`; stdout ends with `startup-bytes: PASS 15 cells`; 7 changed cells equal `92270`, `92470`, `101823`, `96353`, `102023`, `84647`, `84847`; other 8 cells equal baseline |
| R4 | `python3 -I -m unittest discover -s scripts/tests -p test_startup_bytes.py -v` | `scripts/tests/test_startup_bytes.py` | Exit `0`; all unit tests pass |
| R5 | `npm run check:docs` | All tracked Markdown files | Exit `0`; `0` warnings in the 5 changed files (including link checks for the new `#` anchors in `CLAUDE.md`, `docs/agents/claude-operations.md`, and `docs/agents/antigravity.md`) |
| R5 | `npm run test:docs` | `scripts/tests/docs-check.test.mjs` | Exit `0`; all unit tests pass |
| R5 | Diff scope check | `git diff --name-only origin/main...HEAD` | Exactly the 5 allowed paths; all satisfy `scripts/docs-skip-gate.py:16-18,136-138` (`docs_only=true`) |

## Deployment assumptions

None. `CLAUDE.md` launch loading in Claude Code is already recorded as `verified` in `docs/engineering/startup-budgets.md:34-36`, and `.claude/settings.json` is not modified.

## Deferred work

- **Tool loading probe repeat (`#826` Decision `7580792334` point 8):** Repeat the loading probe for `docs/agents/session-rules.md` and `docs/agents/claude-operations.md` (no startup budget cell currently lists `docs/agents/claude-operations.md`, and `docs/agents/session-rules.md` remains `"assumption"` for Codex and Antigravity). Not on the Cut 3 verdict path; deferred until after Cut 4 (`docs/agents/factory.md` condense), consistent with Cut 2's approved plan. Responsible step: post-Cut-4 probe follow-up under `#826` (one probe per tool; exhaustion action: record any unverified tool assumption as `"assumption"`). Blocks: marking those loads `"verified"`.
- **Cut 4 (`docs/agents/factory.md` condense):** Follows Cut 3 merge per `#826` Decision `7893906398` point 2.4. Responsible step: next `/plan-pr` session on `#826` after Cut 3 merges. Blocks: completing the `#826` four-cut sequence.

## Acceptance commands

Run after committing on the implementation branch (all 8 must succeed):

1. `git diff --name-only 4d3da7bfa5c7ce664b0c0be2189ed1e041c33e05...HEAD` -> lists only the 5 allowed files.
2. `python3 -c 'import subprocess; b=subprocess.check_output(["git","show","4d3da7bfa5c7ce664b0c0be2189ed1e041c33e05:CLAUDE.md"]).decode().splitlines(True); c=open("CLAUDE.md",encoding="utf-8").read(); cl=c.splitlines(True); assert cl[:31]==b[:31] and cl[31:46]==b[44:59]; assert len(c.encode())==5470 and len(c.splitlines())==56; print("CLAUDE.md OK:",len(c.encode()),"bytes,",len(c.splitlines()),"lines")'` -> exits `0`, prints `CLAUDE.md OK: 5470 bytes, 56 lines`.
3. `python3 -c 'import re,subprocess; b=subprocess.check_output(["git","show","4d3da7bfa5c7ce664b0c0be2189ed1e041c33e05:CLAUDE.md"]).decode().splitlines(True); d=open("docs/agents/claude-operations.md",encoding="utf-8").read(); assert all(ord(ch)<=127 for ch in d); hdr="# Claude Code on-demand bindings\n\nThis file holds Claude-specific bindings that only some roles or end-of-session steps need, loaded on demand rather than at startup and referenced from [CLAUDE.md](../../CLAUDE.md#on-demand-claude-bindings). Where repository rules cite Claude bindings moved from `CLAUDE.md`, this file counts as part of `CLAUDE.md`.\n\n"; exp="".join(b[31:44]+b[59:68]).replace("](docs/agents/history.md#","](history.md#").replace("](docs/agents/session-rules.md)","](session-rules.md)").replace("](docs/agents/pull-requests.md)","](pull-requests.md)").replace("](docs/agents/factory-stacked.md)","](factory-stacked.md)").replace("as the one exception to \"Subagents\" below","as the one exception to CLAUDE.md \"Subagents\"").replace("as \"Subagents\" requires","as CLAUDE.md \"Subagents\" requires"); assert d==hdr+exp; assert not re.search(r"\]\(docs/agents/", d); assert len(d.encode())==4205 and len(d.splitlines())==26; print("claude-operations.md OK:",len(d.encode()),"bytes,",len(d.splitlines()),"lines")'` -> exits `0`, prints `claude-operations.md OK: 4205 bytes, 26 lines`.
4. `git grep -n -E 'CLAUDE\.md[^A-Za-z0-9_-]*("?(Before opening a pull request|Handoffs|Merging|Attribution)"?|#(before-opening-a-pull-request|handoffs|merging|attribution))|in `CLAUDE\.md` come' HEAD -- AGENTS.md CLAUDE.md docs/agents/ docs/engineering/ .agents/skills/ .claude/ .codex/ scripts/` -> exits `1` (0 hits).
5. `python3 -I scripts/startup-bytes.py check --rev HEAD` -> exits `0`, prints `startup-bytes: PASS 15 cells`.
6. `python3 -I scripts/startup-bytes.py measure --rev HEAD` -> exits `0`, prints 15-cell table (copy changed-cell before/after values into PR description).
7. `python3 -I -m unittest discover -s scripts/tests -p test_startup_bytes.py -v` -> exits `0`.
8. `npm run test:docs && npm run check:docs` -> exits `0`, with 0 warnings in the 5 changed files.

## Plan-check questions

- **(a) Effort scaling with a number unknown at planning time:** None. The scope is fixed at 5 files, 4 relocated sections, 2 pointer edits, and 7 changed `budget` integers.
- **(b) Where the plan is stricter or broader than its parent plan or authorizing decisions:** Nowhere. It follows `#826` Decision `7612631237` point 6, Decision `7893906398` point 2.3, Decision `7904021856` point 1, and Decision `7926985711`. Both `## Subagents` and `## Task tracking` remain in `CLAUDE.md`; only the four sections needed by some roles or end-of-session steps move to `docs/agents/claude-operations.md`. Keeping `## Attribution` in `docs/agents/claude-operations.md` rather than `.claude/settings.json` preserves the variable `<model name>` trailer required by `AGENTS.md` "Implementer and reviewer".
- **(c) Tests or checks depending on code, data, or behaviour neither on `main` nor in the PR:** None. Every acceptance command runs existing scripts on `origin/main` at `4d3da7bfa5c7ce664b0c0be2189ed1e041c33e05`.
- **(d) Routes the plan depends on (all verified on `origin/main` at `4d3da7bfa5c7ce664b0c0be2189ed1e041c33e05`):**
  1. **Docs skip gate** (`scripts/docs-skip-gate.py:16-18,136-138`; `.github/workflows/dotnet-verification.yml:15-34`): `CLAUDE.md` is in `ROOT_DOCS` and the other 4 files match `path.startswith("docs/") and path.endswith(".md") and not path.startswith("docs/operations/workflows/")`. Result: accepts the change as `docs_only=true`.
  2. **Startup read budget check** (`scripts/startup-bytes.py:29-48,290-355,399-406`; `.github/workflows/dotnet-verification.yml:332-335`): runs unconditionally even when `docs_only=true`, validates the JSON block in `docs/engineering/startup-budgets.md`, verifies no skill's first body line or `repo-review` `anything` row names an uncounted file (`undeclared_reads`), and checks exact byte equality for all 15 cells. None of the skills are edited or reference `docs/agents/claude-operations.md`; the PR updates the 7 changed `budget` integers (3 Claude Code drops, 4 small non-Claude pointer-induced raises). Result: accepts the change.
  3. **Docs advisory checks** (`scripts/check-docs.mjs:15-18,28-50`, `scripts/docs-rules.mjs:5-22`, `.github/workflows/docs-advisory.yml:22-23`): scans tracked `.md` files (including the new `docs/agents/claude-operations.md`), validates links and headings, checks `AGENTS.md` against `agentsMaxBytes = 14085` (`AGENTS.md` is untouched), and runs `npm run test:docs`. Result: accepts the change.
  4. **Cold-review reading helper** (`scripts/review-reading.py:324,329,598,727`): classifies `CLAUDE.md` and `docs/agents/*.md` as governance markdown and prints `CLAUDE.md` in full plus touched sections of `docs/agents/*.md`. Result: accepts the change.
  5. **Codex review gate** (`.github/workflows/dotnet-verification.yml:423-441`): runs `python3 scripts/codex-review-gate.py` on `pull_request` and `merge_group`. Unchanged by this plan; result depends on the hosted Codex review of the PR head.
  6. **Required reviewers (`main-protection` / CODEOWNERS)** (`.github/CODEOWNERS:5-19`; `docs/agents/factory-implementation.md:15,33`): all 5 changed files are Hari-only protected paths (`/docs/`, `/*.md`), so `main-protection` requires Hari's approval before merge. Result: accepted once Hari approves.
  7. **Lifecycle verification** (`.github/workflows/dotnet-verification.yml:348-367`, listed as a required status check at `docs/agents/factory-implementation.md:36`): accepts `docs_only == 'true'` by reporting "Docs-only change: lifecycle verification skipped." and exiting `0`. Result: accepts the change.
- **(e) Inputs of checks the plan defines:** `none` (this plan defines or changes no validator, verifier predicate, shape/schema check, or gate).

## Sources

- `#826` Decision `7580792334`: https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7580792334
- `#826` Decision `7612631237`: https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7612631237
- `#893` Decision `7668403439`: https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/893#issuecomment-7668403439
- `#826` Decision `7893906398`: https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7893906398
- `#826` Decision `7904021856`: https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7904021856
- `#826` Plan check `7926688033`: https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7926688033
- `#826` Decision `7926985711`: https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7926985711
- Files read on `origin/main` at `4d3da7bfa5c7ce664b0c0be2189ed1e041c33e05`: `CLAUDE.md`, `AGENTS.md`, `docs/agents/history.md`, `docs/agents/factory-implementation.md`, `docs/agents/antigravity.md`, `docs/agents/merge-procedure.md`, `docs/agents/pull-requests.md`, `docs/engineering/startup-budgets.md`, `scripts/startup-bytes.py`, `scripts/docs-skip-gate.py`, `scripts/check-docs.mjs`, `scripts/docs-rules.mjs`, `scripts/review-reading.py`, `.github/workflows/dotnet-verification.yml`, `.github/workflows/docs-advisory.yml`, `.github/CODEOWNERS`.

## Reading list

```reading-list
base 4d3da7bfa5c7ce664b0c0be2189ed1e041c33e05
change CLAUDE.md
change docs/agents/claude-operations.md
change docs/agents/factory-implementation.md
change docs/agents/antigravity.md
change docs/engineering/startup-budgets.md
section CLAUDE.md lines 1-68
section docs/agents/factory-implementation.md line 7
section docs/agents/factory-implementation.md line 15
section docs/agents/factory-implementation.md line 17
section docs/agents/factory-implementation.md lines 24-30
section docs/agents/factory-implementation.md lines 33-36
section docs/agents/antigravity.md line 19
section docs/agents/history.md line 42
section docs/agents/merge-procedure.md lines 5-18
section docs/agents/pull-requests.md line 20
section docs/engineering/startup-budgets.md lines 1-6
section docs/engineering/startup-budgets.md lines 34-36
section docs/engineering/startup-budgets.md lines 238-240
section docs/engineering/startup-budgets.md lines 437-439
section AGENTS.md lines 75-85
section scripts/docs-skip-gate.py lines 16-18
section scripts/docs-skip-gate.py lines 136-138
section scripts/startup-bytes.py lines 29-48
section scripts/startup-bytes.py lines 290-355
section scripts/startup-bytes.py lines 399-406
section scripts/check-docs.mjs lines 15-18
section scripts/check-docs.mjs lines 28-50
section scripts/docs-rules.mjs lines 5-22
section scripts/codex-review-gate.py lines 1-10
section scripts/tests/test_startup_bytes.py lines 1-10
section scripts/tests/docs-check.test.mjs lines 1-10
section docs/engineering/documentation-checks.md lines 1-10
section docs/agents/factory.md lines 1-5
section docs/agents/factory-stacked.md lines 1-5
section docs/agents/session-rules.md lines 1-3
section .claude/settings.json lines 1-5
section scripts/review-reading.py line 324
section scripts/review-reading.py line 329
section scripts/review-reading.py line 598
section scripts/review-reading.py line 727
section .github/workflows/dotnet-verification.yml lines 15-34
section .github/workflows/dotnet-verification.yml lines 332-335
section .github/workflows/dotnet-verification.yml lines 348-367
section .github/workflows/dotnet-verification.yml lines 423-441
section .github/workflows/docs-advisory.yml lines 1-23
section .github/CODEOWNERS lines 5-19
```

## Open questions for Hari

None

## Stop rule

The implementer stops and hands off under `AGENTS.md` GOVERNANCE "Handoffs" when it needs to change a contract, a requirement, or the scope.
