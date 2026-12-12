# Contract-grade plan: checker-omit (issue #893)

Revision 2. It applies plan check 7656865867: blocking finding 1 (C3 `basis` now cites the Bash output limit), findings 3, 4 and 5 (`apply in revision`, applied as written), both non-blocking reading-list findings, and the note that C2's commit was ambiguous at first read. Finding 2 is open question 1, still for Hari.

The Claude Code `plan-checker` subagent loads three instruction files at start: the operator's `~/.claude/CLAUDE.md`, this repository's `CLAUDE.md` and, through its import, `AGENTS.md`. In the 2026-12-12 measured session they were 33,411 of the 73,457 characters of its first request. This plan sets `omitClaudeMd: true` on `plan-checker`, as `repo-reviewer` already has, and tells the checker to read `AGENTS.md` in full itself, because the plan-check skill applies `AGENTS.md` rules. The checker then stops loading the two `CLAUDE.md` files, which it does not need, and keeps every `AGENTS.md` rule.

## Goal and authority

- **Issue:** #893, cut 2. **Pull request name:** `checker-omit`, one pull request.
- **Base commit:** `main` at `3d7c1a1bd7e9634c3f28fa9bc6122571f42810f7`.
- **Authorities, in creation order** (catch-up by `python3 scripts/issue-context.py catchup --issue 893 --role planning`, `complete: true`; no comment on #893 is headed `## Decision` or `## Approval`; no comment needs a thumbs-up, because no `parchwell-scenarios` run is involved):
  1. The issue body. Its "Cuts, in order" item 2 asks "whether `plan-checker` can run with `omitClaudeMd: true`, as `repo-reviewer` does, given that it applies repository rules", and its authority notice says cut 2 needs a plan and Hari's approval.
  2. Comments 7656294201, 7656444492 and 7656635973: cut 1 measurements. Comment 7656635973 names the instruction files as the largest part left that the repository controls. None of them decides anything for cut 2.
- **Answer to the issue's question:** yes, with one condition. Without the instruction files the checker would lose `AGENTS.md`, which it needs, for example hard safety rule 10 before it posts its check comment and rule 12 when it marks comment authors. The pull request keeps `AGENTS.md` by an explicit read. It drops the two `CLAUDE.md` files, whose rules bind the main session's model, pull request and handoff steps; the checker spawns no subagent, opens no pull request and posts no handoff (`.agents/skills/plan-check/SKILL.md` step 7 returns the comment link to the planning session).
- **Merge authority.** Both files are Hari-only paths: `.claude/` (`.github/CODEOWNERS` line 7, `/.*/`) and `docs/` (line 5). Hari merges. Implementer: Claude Code (no tool-naming comment on #893).

## Scope

Files allowed to change:

| Path | Change |
|---|---|
| `.claude/agents/plan-checker.md` | frontmatter `omitClaudeMd: true` (R1); one instruction to read `AGENTS.md` in full first (R2) |
| `docs/engineering/startup-budgets.md` | the `plan-check` / `claude-code` cell only (R3) |

Paths that must not change: `.agents/skills/plan-check/SKILL.md` and `.claude/skills/plan-check/` (shared with Codex and Antigravity, which load `AGENTS.md` natively); `.codex/agents/plan-checker.toml`; `.claude/agents/repo-reviewer.md`; `CLAUDE.md`; `AGENTS.md`; `docs/agents/`; `scripts/`; `.github/`; every other cell of `startup-budgets.md`; every other file.

Out of scope: the `repo-reviewer` definition; the other roles; slimming `AGENTS.md` (#826); the wording in `CLAUDE.md` and `docs/agents/history.md` line 42 that says `omitClaudeMd` is not verified in this repository (see "Deferred work").

## External contracts

C1. **Subagent frontmatter.** `.claude/agents/plan-checker.md` frontmatter holds the line `omitClaudeMd: true`, in addition to its current `name`, `description`, `tools` and `model` lines, which stay byte for byte. Sources: code.claude.com/docs/en/tools-reference, "Output limits" (a valid Bash result arrives "Inline up to roughly 30,000 characters by default"), fetched with `curl` on 2026-12-12; and code.claude.com/docs/en/sub-agents, "Supported frontmatter fields" (`omitClaudeMd`: "start this subagent without the user, project, and local CLAUDE.md files in its initial context ... Requires Claude Code v2.1.271 or later") and "What loads at startup" ("A subagent whose definition sets `omitClaudeMd` loads only the managed policy files"); fetched with `curl` on 2026-12-12.

C2. **Checker instruction.** The body of `.claude/agents/plan-checker.md` keeps its current sentences and adds, before them, this sentence exactly:

> Before anything else, read `AGENTS.md` in full with `git show <commit>:AGENTS.md`, where `<commit>` is the output of `git rev-parse origin/main` when you start; this definition sets `omitClaudeMd`, so `AGENTS.md` is not in your context until you read it.

C3. **Start-up budget cell.** In the JSON block of `docs/engineering/startup-budgets.md`, the cell `cells["plan-check"]["claude-code"]`:
- drops the read whose `path` is `CLAUDE.md`;
- keeps the read whose `path` is `AGENTS.md`, with `loading` `verified` and `basis` exactly `Read whole with git show by the instruction in .claude/agents/plan-checker.md; Bash output reaches the subagent inline up to roughly 30,000 characters (code.claude.com/docs/en/tools-reference, Output limits, read 2026-12-12); omitClaudeMd stops the launch load (code.claude.com/docs/en/sub-agents, read 2026-12-12)`. The whole-read basis holds while `AGENTS.md` stays under 30,000 characters (19,671 bytes at the base commit, ASCII);
- keeps every other read unchanged, in the same order;
- sets `budget` to the value `python3 -I scripts/startup-bytes.py measure --rev HEAD` prints for that cell on the pull request head.

## Requirements

R1. WHEN `plan-checker` is spawned THEN its definition carries `omitClaudeMd: true` (C1).

R2. WHEN `plan-checker` starts THEN its definition tells it to read `AGENTS.md` in full at the `main` commit the check reads, before anything else (C2).

R3. WHEN the pull request changes `.claude/agents/plan-checker.md` THEN the `plan-check` / `claude-code` cell matches C3, and `python3 -I scripts/startup-bytes.py check --rev HEAD` exits 0. WHEN any other cell's measured value differs from its budget THEN the implementer stops (stop rule): this pull request changes no file another cell counts, so a difference means a wrong change.

R4. WHEN the check fails for any other reason THEN the implementer fixes the change, not the check or a budget outside C3.

## Invariants and safety rules

- No `AGENTS.md` rule leaves the checker's context. Hard safety rules 10 and 12 apply to the check comment it posts.
- The plan-check skill, the Codex `plan_checker` and the Antigravity check contract do not change, so the checker's procedure is the same for all three tools.
- `repo-reviewer` keeps its definition; the two subagents differ only in that the plan checker reads `AGENTS.md` at a named commit.
- Operator rules in `~/.claude/CLAUDE.md` no longer reach the checker. They govern chat with Hari; the check comment is GitHub text, which `AGENTS.md` "Writing standards" governs.

## Test map

There is no code. Each requirement maps to a scripted check that the implementer runs and pastes into the pull request description.

| Requirement | Check | Expected |
|---|---|---|
| R1 | `git show HEAD:.claude/agents/plan-checker.md \| awk '/^---$/{n++; next} n==1' \| grep -cx 'omitClaudeMd: true'` (frontmatter lines only) | `1` |
| R1 | `git diff origin/main...HEAD -- .claude/agents/plan-checker.md` shows the `name`, `description`, `tools` and `model` lines unchanged | no `-` line among them |
| R2 | `grep -cF 'Before anything else, read' .claude/agents/plan-checker.md` and `grep -cF 'git rev-parse origin/main' .claude/agents/plan-checker.md` | `1` and `1` |
| R3 | `python3 -I scripts/startup-bytes.py check --rev HEAD` | exit 0 |
| R3 | `python3 -I scripts/startup-bytes.py measure --rev HEAD --details` | the `plan-check` / `claude-code` row lists 6 files and no `CLAUDE.md`; every other cell equals its value at `origin/main` |
| R3 | `python3 -I -m unittest discover -s scripts/tests -p test_startup_bytes.py -v` | all pass, no test changed |

Existing tests: this plan adds no check and tightens none, so the standing fixture rule has no case. If `test_startup_bytes.py` fails, the implementer stops (stop rule).

## Deployment assumptions

D1. **`omitClaudeMd` takes effect for `plan-checker` in the Claude desktop Code tab.** Evidence: the documentation under C1, and the measured session's Claude Code version 2.1.345 (issue body), which is later than the required 2.1.271. No test in this plan covers it, and no captured request of a subagent with `omitClaudeMd` exists: the raw-body folder now holds 4 main-thread requests only (`query_source` `sdk`, read 2026-12-12 by script; sizes and names only), and `docs/agents/history.md` line 42 says the effect is not verified in this repository. The evidence is documentation, not a fresh or open connection, and taken idle. **If it does not hold**, the checker still loads `AGENTS.md` at launch and reads it again: correctness holds, the saving is absent, and the C3 cell undercounts by the size of `CLAUDE.md` (8,452 bytes at the base commit). Listed under "Open questions for Hari" until he accepts this risk by name. The post-merge measurement in "Deferred work" settles it.

## Plan-check questions

(a) **Effort that scales with an unknown number:** none. Two files, one cell.

(b) **Stricter than the parent plan:** no parent plan. The issue body asks only "whether"; this plan adds the explicit `AGENTS.md` read because the skill applies `AGENTS.md` rules (Goal).

(c) **Tests or checks that depend on code, data or behaviour neither on `main` nor in the pull request:** the start-up saving depends on Claude Code honouring `omitClaudeMd` (D1). The R1 to R3 checks depend only on files on `main` and in the pull request.

(d) **Routes:**
1. The required `.NET verification` job: step "Check startup read budgets" runs `python3 -I scripts/startup-bytes.py check --rev HEAD` (`.github/workflows/dotnet-verification.yml` line 331 at the base commit), and "Test the startup read budget script" runs `test_startup_bytes.py` (line 333). R3 changes the cell so the check accepts the change; `docs/engineering/documentation-checks.md` "Startup read budgets" (lines 55 to 60) states that a pull request that changes a counted file sets the affected budget to the measured value. The job's "Docs skip gate" does not skip this step, which carries no `if:` (lines 330 to 331).
2. The plan-check route itself: `.agents/skills/plan-pr/SKILL.md` step 5 spawns `plan-checker` with the issue number, plan path and commit SHA; `docs/agents/factory-planning.md` "Contract-grade plans and plan-check subagents" names `.claude/agents/` as its home. Neither reads the definition's frontmatter or depends on the instruction files, so both accept the change.

## Acceptance commands

1. The six checks in the test map, each with its expected output pasted.
2. `git diff --stat origin/main...HEAD` lists exactly the two files under "Scope".

## Deferred work

1. **Measure cut 2.** Evidence: issue body "Cuts, in order" requires a measured session after each cut. Not on any verdict path; it is factory cost. Responsible: the next Claude Code planning session that spawns `plan-checker` with raw-body capture on, under the `claude-local-stream` runbook, after this pull request merges. Completion evidence: a comment on #893 giving the checker's first request size against the 73,457-character baseline, and whether `AGENTS.md` text arrives as a tool result rather than as launch context (sizes and names only). Workload bound: one session; if capture is off, record the gap on #893 and continue. Gate it blocks: none; it settles D1.
2. **Verified wording.** `CLAUDE.md` ("not yet verified in this repository") and `docs/agents/history.md` line 42 say `omitClaudeMd` is not verified. After item 1 shows the effect, a separate Hari-only pull request may update both; deferring it changes no behaviour. Responsible: the session that posts item 1's completion comment on #893 states there whether item 1 shows the effect; Hari decides whether to open that pull request. Gate it blocks: none.

## Reading list

```reading-list
base 3d7c1a1bd7e9634c3f28fa9bc6122571f42810f7
change .claude/agents/plan-checker.md
change docs/engineering/startup-budgets.md
section .claude/agents/repo-reviewer.md lines 1-11
section .agents/skills/plan-check/SKILL.md heading Steps
section docs/engineering/documentation-checks.md heading Startup read budgets
section .github/workflows/dotnet-verification.yml lines 328-334
section .github/CODEOWNERS lines 1-19
section AGENTS.md heading Hard safety rules
section .agents/skills/plan-pr/SKILL.md heading Steps
section .codex/agents/plan-checker.toml lines 1-5
section scripts/startup-bytes.py lines 1-40
section scripts/issue-context.py lines 1-30
section scripts/tests/test_startup_bytes.py lines 1-30
section docs/agents/history.md line 42
section CLAUDE.md heading Before opening a pull request
section docs/agents/factory-planning.md heading Contract-grade plans and plan-check subagents
```

## Sources

- https://code.claude.com/docs/en/tools-reference, "Output limits", fetched with `curl` on 2026-12-12.
- https://code.claude.com/docs/en/sub-agents, "Supported frontmatter fields" and "What loads at startup", fetched with `curl` on 2026-12-12 (the tool this session had; no Kafka, librdkafka, Confluent.Kafka or Event Hubs behaviour is relied on).
- Issue #893 body and comment 7656635973 for the measured sizes.
- Raw-body folder `~/.factory-private/raw-bodies`, read by script on 2026-12-12 for `query_source` counts only.

## Open questions for Hari

1. Do you accept, by name, deployment assumption D1: that `omitClaudeMd` takes effect for `plan-checker` in the Claude desktop Code tab, unverified until the post-merge measurement, with the stated failure mode (no saving, a budget cell that undercounts by 8,452 bytes, no loss of rules)?

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope, including any cell other than the one C3 names, or any test.

## Size estimate

Estimate, 2026-12-12, from the scope above: 2 files, about 3 lines added in `.claude/agents/plan-checker.md`, and about 8 lines changed in `docs/engineering/startup-budgets.md`.
