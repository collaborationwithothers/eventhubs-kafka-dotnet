# Startup read budget: contract-grade plan for issue 821

Revision: r6. Base commit: `09b5d7165bcbb5699136f8b710ab6f6bb29bc365` (`main`, read 2026-12-10).

This plan adds one script that counts, for each of the five session roles and each of the three tools, the UTF-8 bytes of the files a session loads or is told to read before it starts work. A required CI check fails when any role-and-tool total differs from its budget, so a cut must lower the budget and growth must raise it in the same pull request, which Hari merges. Before the budgets are locked, a one-off probe per tool checks which loading assumptions hold, and the pull request records the results.

## Goal and authority

- Goal: a deterministic, per-role, per-tool startup byte measurement and a failing ratchet, so later prose cuts (issue 826 point 9) show their per-role effect and cannot move text into another file every role still reads without the number showing it.
- Authority, in creation order:
  1. Issue 821 body (updated 2026-12-10T09:02:48Z).
  2. [#826 decision 7580792334](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7580792334), adopted by item 3 for points 1 to 5, 8 and 9 only.
  3. [#821 decision 7580795352](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/821#issuecomment-7580795352): scope item 1 counts whole files, reports per role and per tool, and counts skill and subagent files; scope item 2 becomes a failing ratchet from the measured baseline; the point 8 probe runs before the baseline locks and is recorded in this pull request; scope item 4's before-and-after table for pull request 819 stays.
  4. [#821 decision 7583855694](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/821#issuecomment-7583855694), answering [handoff 7582648103](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/821#issuecomment-7582648103) on r2: exact-equality ratchet adopted (point 1); one billed `codex exec` probe session agreed, and an Antigravity CLI probe allowed once Hari has installed it and agreed in chat (point 2); budgets kept in a fenced JSON block in `docs/engineering/startup-budgets.md` in place of `scripts/startup-bytes.json` (point 3); model self-report accepted by name (point 4); the exact Part 2 quote check adopted (point 5); and the plan-text fixes of the handoff adopted (check 7582617681 finding 6, the first half of finding 5, P2-1 and P2-2), with finding 6 naming `docs/engineering/startup-budgets.md`.
  5. [#821 decision 7584307101](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/821#issuecomment-7584307101), answering [handoff 7584073946](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/821#issuecomment-7584073946) on r3: option (B) keeps the step position and adds `scripts/tests/test_docs_skip_gate.py` to the files allowed to change, with its line 292 assertion replaced by three assertions (point 1); `measure` writes nothing to standard output when there are findings (point 2).
  6. [#821 decision 7584983714](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/821#issuecomment-7584983714), answering [handoff 7584526003](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/821#issuecomment-7584526003) on r4: `infra/scripts/phase/tests/test_workflow.py` joins the files allowed to change, with only the hash and comment change of R15 (point 1); check 7584509516 findings 2 to 4 and its R15 indentation P2 are adopted (point 2); the per-row `loading` labels and the "Unverified loads" column meet decision 7580792334 point 2, with no fixed sentence (point 3).
- Not authority, read as evidence: [#821 comment 7512778351](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/821#issuecomment-7512778351) (feasibility note). Its suggestion to count the union of byte ranges per section is superseded by decision point 2 (whole files).
- Issue 821 has no item plan and no `ready-for-agent` label: it is directly authorized governance work, so this contract-grade plan is the plan Hari approves (issue body "Authority").
- No `Confirmation: thumbs-up required` applies: the plan names no run of a workflow with a job that uses the `parchwell-scenarios` environment.

## Scope

One pull request, named "Startup read budget". It is one coherent piece: one new check with its data file, tests, CI step and documentation. Branch `claude/821-startup-bytes`.

Files allowed to change:

| File | Change |
|---|---|
| `scripts/startup-bytes.py` | New. The measurement and ratchet script. |
| `docs/engineering/startup-budgets.md` | New. A short page whose one fenced JSON block holds the declared reads and the budgets (decision 7583855694 point 3). |
| `scripts/tests/test_startup_bytes.py` | New. Unit tests. |
| `.github/workflows/dotnet-verification.yml` | Two new steps in job `dotnet-verification`, nothing else. |
| `scripts/tests/test_docs_skip_gate.py` | Line 292 (at the base commit) only: the assertion `self.assertEqual(self.next_step(dotnet, "Test the cold-review record script"), "Require passing scope gate")` is replaced by exactly the three assertions in R15 (decision 7584307101 point 1). |
| `infra/scripts/phase/tests/test_workflow.py` | Class `B10AbruptWorkflowTests` only, two lines at the base commit: in `BASE_WORKFLOWS` (line 870) the value for `.github/workflows/dotnet-verification.yml` becomes the SHA-256 of the final workflow file, computed by script; the comment above it (line 865) ends with ", and the cold-review record script tests of issue #861, and the startup read budget steps of issue #821." in place of ", and the cold-review record script tests of issue #861." (decision 7584983714 point 1). |
| `docs/engineering/documentation-checks.md` | One new section, "Startup read budgets". |

Paths that must not change: every file the manifest counts (`AGENTS.md`, `CLAUDE.md`, `docs/agents/*.md`, `.agents/skills/*/SKILL.md`, `.claude/agents/*`, `.codex/agents/*`), `scripts/docs-rules.mjs` (the `AGENTS.md` ceiling stays as it is; its new value is deferred by decision 7580792334), every other workflow, and the triggers of `dotnet-verification.yml`. Moving or rewording any rule is out of scope (issue 821 "Out of scope").

Why `.NET verification`: point 5 says CI fails. The job `dotnet-verification` (name `.NET verification`) is a required status check (ruleset read below), runs on `pull_request`, `merge_group` and `push` to `main` (`.github/workflows/dotnet-verification.yml:3-9` at the base commit), and its unconditioned steps run for documentation-only pull requests too (`if: always()` at line 237; for example the step at lines 320-321 has no `if`). A change that only edits `AGENTS.md`, `CLAUDE.md` or `docs/**.md` is classified documentation-only (`scripts/docs-skip-gate.py:137-138`), so the check must run there. `docs-advisory.yml` is not a required check and has no `merge_group` trigger, so it cannot make CI fail on merge.

## External contracts

### CLI

```
python3 -I scripts/startup-bytes.py measure --rev <rev> [--manifest <path>] [--details]
python3 -I scripts/startup-bytes.py check --rev <rev> [--manifest <path>]
```

- `--rev` is required. It is resolved with `git rev-parse --verify <rev>^{commit}` in the current directory's repository.
- Without `--manifest`, the manifest file is `docs/engineering/startup-budgets.md` read from `<rev>` (`git show <rev>:docs/engineering/startup-budgets.md`), so the measured files and the budgets come from one commit. With `--manifest`, the manifest file is read from the filesystem path given. Either way the manifest is the JSON block extracted from that Markdown file under "Manifest format".
- Every counted file is read only as a git object at `<rev>`. The script never opens a counted path in the working tree, writes nothing, makes no network request and uses only the Python standard library.
- Exit status: 0 pass; 1 one or more findings; 2 usage error or invalid manifest.

### Manifest format (`docs/engineering/startup-budgets.md`)

The manifest file is a Markdown file. Its lines are split on `\n`, with one trailing `\r` removed from each line. Exactly one line equals ```` ```json ```` (no leading or trailing space); the block runs from the next line to the first following line that equals ```` ``` ````. The lines between them, joined with `\n`, are the manifest JSON. No such line, more than one, or no closing line is `manifest-invalid <file>: expected exactly one closed ```json block`. Other Markdown in the file, including other fenced blocks with a different info string, is ignored. The page opens with two or three plain sentences saying what the block is, that `.NET verification` fails when a budget differs from the measured value, and that a pull request which changes a counted file sets the affected budgets in this block to the values `measure` reports (AGENTS.md "Writing standards").

The JSON is strict (UTF-8, no duplicate object keys, no NaN or Infinity), with a top-level object with exactly these keys:

- `"version"`: the integer `1`.
- `"roles"`: exactly `["planning", "plan-check", "implementation", "cold-review", "control-session"]`, in that order.
- `"tools"`: exactly `["claude-code", "codex", "antigravity"]`, in that order.
- `"skills"`: an object mapping each role to its skill file path: `planning` to `.agents/skills/plan-pr/SKILL.md`, `plan-check` to `.agents/skills/plan-check/SKILL.md`, `implementation` to `.agents/skills/implement-plan/SKILL.md`, `cold-review` to `.agents/skills/repo-review/SKILL.md`, `control-session` to `.agents/skills/control-session/SKILL.md`.
- `"cells"`: an object with one key per role; each value an object with one key per tool; each cell an object with keys `"reads"` (required) and `"budget"` (required by `check`, optional for `measure`).
  - `"budget"`: a non-negative integer.
  - `"reads"`: a non-empty array of objects with exactly the keys `"path"` (a repository-relative path, no leading `/`, no `..` segment), `"loading"` (`"verified"` or `"assumption"`) and `"basis"` (a non-empty string). A path appears at most once in a cell.

Anything else is invalid: exit 2 with `startup-bytes: error: manifest-invalid <JSON location>: <reason>`.

Initial reads per cell. The basis keys expand to the literal strings in the next table. Every cell also contains its role's skill file with the basis shown.

| Role | claude-code | codex | antigravity |
|---|---|---|---|
| planning | `CLAUDE.md` [CC-MEM], `AGENTS.md` [CC-MEM], `docs/agents/factory.md`, `docs/agents/factory-planning.md`, `docs/agents/pull-requests.md` [CC-READ], skill [CC-SKILL] | `AGENTS.md` [CX-AGENTS], the three docs [ASSUME], skill [CX-SKILL] | `AGENTS.md` [AG-AGENTS], `docs/agents/antigravity.md` [AG-BIND], the three docs [ASSUME], skill [ASSUME] |
| plan-check | `CLAUDE.md` [CC-SUB], `AGENTS.md` [CC-SUB], `.claude/agents/plan-checker.md` [CC-DEF], `docs/agents/factory.md`, `docs/agents/factory-planning.md`, `docs/agents/pull-requests.md` [CC-READ], skill [CC-READ] | `AGENTS.md` [ASSUME], `.codex/agents/plan-checker.toml` [ASSUME], the three docs [ASSUME], skill [CX-SKILL] | `AGENTS.md` [ASSUME], the three docs [ASSUME], skill [ASSUME] |
| implementation | `CLAUDE.md` [CC-MEM], `AGENTS.md` [CC-MEM], `docs/agents/factory.md`, `docs/agents/factory-implementation.md`, `docs/agents/pull-requests.md` [CC-READ], skill [CC-SKILL] | `AGENTS.md` [CX-AGENTS], the three docs [ASSUME], skill [CX-SKILL] | `AGENTS.md` [AG-AGENTS], `docs/agents/antigravity.md` [AG-BIND], the three docs [ASSUME], skill [ASSUME] |
| cold-review | `AGENTS.md` [CC-READ], `.claude/agents/repo-reviewer.md` [CC-DEF], `docs/agents/pull-requests.md` [CC-READ], skill [CC-READ] | `AGENTS.md` [ASSUME], `docs/agents/pull-requests.md` [ASSUME], skill [CX-SKILL] | `AGENTS.md` [ASSUME], `docs/agents/pull-requests.md` [ASSUME], skill [ASSUME] |
| control-session | `CLAUDE.md` [CC-MEM], `AGENTS.md` [CC-MEM], `docs/agents/factory.md`, `docs/agents/factory-control.md`, `docs/agents/pull-requests.md` [CC-READ], skill [CC-SKILL] | `AGENTS.md` [CX-AGENTS], the three docs [ASSUME], skill [CX-SKILL] | `AGENTS.md` [AG-AGENTS], `docs/agents/antigravity.md` [AG-BIND], the three docs [ASSUME], skill [ASSUME] |

| Key | `loading` | `basis` (literal) |
|---|---|---|
| CC-MEM | `verified` | `Loaded at launch with its @AGENTS.md import (code.claude.com/docs/en/memory, read 2026-12-10)` |
| CC-SUB | `verified` | `Subagents receive CLAUDE.md and its import unless omitClaudeMd is set (code.claude.com/docs/en/sub-agents, read 2026-12-10)` |
| CC-DEF | `verified` | `Subagent definition counted whole (#826 decision 7580792334 point 4)` |
| CC-SKILL | `verified` | `SKILL.md content enters the conversation when invoked (code.claude.com/docs/en/skills, read 2026-12-10)` |
| CC-READ | `verified` | `Whole file: verified for Claude Code's Read tool for files under 2,000 lines (#826 decision 7580792334 point 2) and 25,000 tokens (code.claude.com/docs/en/tools-reference, read 2026-12-10)` |
| CX-AGENTS | `assumption` | `Codex loads AGENTS.md up to 32 KiB combined with any global file (learn.chatgpt.com/docs/agent-configuration/agents-md, read 2026-12-10); global file size unknown; assumption until the #826 decision 7580792334 point 8 probe` |
| CX-SKILL | `assumption` | `Codex loads the full SKILL.md when the skill is used (learn.chatgpt.com/docs/build-skills, read 2026-12-10, from a page summary); assumption until the #826 decision 7580792334 point 8 probe` |
| AG-AGENTS | `assumption` | `Issue 818 records a 24 KB Antigravity rule limit; assumption until the #826 decision 7580792334 point 8 probe` |
| AG-BIND | `assumption` | `AGENTS.md points Antigravity to its bindings file; assumption until the #826 decision 7580792334 point 8 probe` |
| ASSUME | `assumption` | `Whole file: assumption until the #826 decision 7580792334 point 8 probe` |

Why these cells:
- The read files are those each skill's read sentence names (the first body line of each skill at the base commit, extracted by the rule in R6), plus `AGENTS.md` and `docs/agents/pull-requests.md` from the repo-review rubric row `anything` (`.agents/skills/repo-review/SKILL.md`, rubric). Each skill names a section of `docs/agents/pull-requests.md` or of other files; decision point 2 counts the whole file.
- Task-dependent reads are not counted: the catch-up, issue comments, the files a plan changes, blueprint sections, ADRs, review diffs and files the "On-demand documentation map" loads only when triggered (factory.md "Authority reads" table; AGENTS.md "On-demand documentation map"). The startup cost is the fixed part.
- `CLAUDE.md` is not in the Claude Code cold-review cell because `.claude/agents/repo-reviewer.md` sets `omitClaudeMd: true`, which the sub-agents page documents as starting the subagent without the project CLAUDE.md. `AGENTS.md` is still in that cell because the rubric's `anything` row tells the reviewer to read it.
- `docs/agents/antigravity.md` is counted only in the three roles that run as Antigravity main sessions (planning, implementation, control session). Plan check and cold review run there as subagents (docs/agents/antigravity.md "Plan check" and "Before opening a pull request").
- Codex and Antigravity have no repository definition file for the cold reviewer, and Antigravity none for the plan checker, so those cells have none.
- The Claude Code plan checker and cold reviewer read their skill with the Read tool (basis CC-READ), because neither definition file has a `skills` field, and the sub-agents page preloads only skills named there.
- A cell counts each file the role loads at startup or is told to read before work; a file that is not auto-loaded but that the role's instructions name stays counted. The probe of R13 changes only labels, never cell contents.
- The "Authority reads" rows of docs/agents/factory.md (lines 81-83 at the base commit) name the same files as the skills' read lines for planning, plan check and implementation. R6 watches only the skill read lines, because the implementation row also links files read only in named cases (`factory-control.md`, `factory-stacked.md`), which an extraction would wrongly flag.

### Measured value

A cell's measured value is the sum, over its reads, of the byte length of the blob at `<rev>:<path>` (`git cat-file -s`). That length is the file's UTF-8 byte count; the script also decodes each blob as strict UTF-8 to confirm it.

### Output of `measure`

Standard output, exactly:

```
| Role | Tool | Bytes | Files | Unverified loads |
|---|---|---|---|---|
| <role> | <tool> | <bytes> | <files> | <assumed> |
... (15 rows, roles in manifest order, tools in manifest order within each role)

Whole files are counted where a role is pointed at a section of a file (#826 decision 7580792334 point 2). Unverified loads counts reads labelled assumption.
```

`<files>` is the number of reads in the cell; `<assumed>` is the number of them with `"loading": "assumption"`. With `--details`, a blank line and a second table follow:

```
| Role | Tool | Path | Bytes | Loading |
|---|---|---|---|---|
| <role> | <tool> | <path> | <bytes> | <verified or assumption> |
```

one row per read, in cell order then manifest read order. Numbers have no thousands separator. If any finding of R5 to R8 exists, `measure` writes nothing to standard output, writes each finding line to standard error and exits 1 (decision 7584307101 point 2).

### Output of `check`

Each finding is one line on standard output, then exactly one final line. Findings come in this order: file findings (R5, R7, R8) in cell order then read order, then undeclared reads (R6) in role order then path order (sorted), then budget findings (R2, R3) in cell order. Budget findings are not computed for a cell that has a file finding.

```
startup-bytes: FAIL over-budget role=<role> tool=<tool> measured=<m> budget=<b> fix: remove the growth, or set this cell's budget to <m> in docs/engineering/startup-budgets.md in this pull request (#826 decision 7580792334 point 5)
startup-bytes: FAIL under-budget role=<role> tool=<tool> measured=<m> budget=<b> fix: set this cell's budget to <m> in docs/engineering/startup-budgets.md in this pull request (#826 decision 7580792334 point 5)
startup-bytes: FAIL undeclared-read role=<role> path=<path> source=<skill path> fix: add <path> to every cell of role <role> in docs/engineering/startup-budgets.md and set those budgets to the new measured values
startup-bytes: FAIL missing-file role=<role> tool=<tool> path=<path> fix: correct the path in docs/engineering/startup-budgets.md or restore the file
startup-bytes: FAIL not-regular-file role=<role> tool=<tool> path=<path> fix: name the regular file the role reads, not a symbolic link or directory
startup-bytes: FAIL not-utf8 role=<role> tool=<tool> path=<path> fix: save the file as UTF-8
```

Final line: `startup-bytes: PASS 15 cells` (exit 0), or `startup-bytes: FAIL <n> findings` where `<n>` is the number of FAIL lines above it (exit 1).

Usage errors print `startup-bytes: error: <text>` to standard error and exit 2: an unknown subcommand or flag, a missing `--rev`, `bad-revision <rev>` when `--rev` does not resolve, `manifest-missing <location>` when the manifest cannot be read, and `manifest-invalid` as above. In `check`, a cell without `"budget"` is `manifest-invalid cells.<role>.<tool>: budget required`.

### Workflow steps

In `.github/workflows/dotnet-verification.yml`, job `dotnet-verification`, immediately after the step `Test the cold-review record script` and before `Require passing scope gate`, add exactly:

```yaml
      - name: Check startup read budgets
        run: python3 -I scripts/startup-bytes.py check --rev HEAD
      - name: Test the startup read budget script
        run: python3 -I -m unittest discover -s scripts/tests -p test_startup_bytes.py -v
```

No `if:` and no `env:`, so both run for documentation-only changes like the neighbouring test steps. The checkout of that job uses the pull request head or `github.sha` (merge-group commit, or `main` on push) with `fetch-depth: 0` (lines 245-250), so `HEAD` is the commit under test.

## Requirements

- R1. WHEN `check` runs and every cell's measured value equals its budget and there is no other finding, THEN it prints `startup-bytes: PASS 15 cells` and exits 0.
- R2. WHEN a cell's measured value is greater than its budget, THEN `check` prints that cell's `over-budget` line and exits 1.
- R3. WHEN a cell's measured value is less than its budget, THEN `check` prints that cell's `under-budget` line and exits 1. (Exact-equality ratchet, adopted by decision 7583855694 point 1.)
- R4. WHEN `measure` runs on a valid manifest with no finding, THEN it prints the table defined above and exits 0, and never compares budgets.
- R5. WHEN a read's path does not exist at `<rev>`, THEN the `missing-file` finding is reported and the exit is 1 (in `measure`, on standard error).
- R6. WHEN a path matched in a role's extraction text is not a read of every tool's cell of that role, THEN `undeclared-read` is reported for that role and path, once, and the exit is 1. Extraction text: the first non-empty line after the closing `---` of the YAML front matter of the role's skill file at `<rev>`, plus, for `cold-review` only, the line of that skill file that starts with `| anything |`. WHEN a skill file has no front matter or no non-empty body line, or the cold-review skill has no line starting `| anything |`, THEN the script prints `startup-bytes: error: extraction-failed <skill path>: <reason>` to standard error and exits 2. Matches are found with the Python regular expression `(?<![A-Za-z0-9_./-])((?:AGENTS|CLAUDE)\.md|docs/agents/[A-Za-z0-9_.-]+\.md)(?![A-Za-z0-9_/-])`.
- R7. WHEN a read's path at `<rev>` is a tree entry whose mode is not `100644` or `100755` (for example a symbolic link `120000` or a directory), THEN `not-regular-file` is reported and the exit is 1.
- R8. WHEN a read's blob is not valid UTF-8, THEN `not-utf8` is reported and the exit is 1.
- R9. WHEN the manifest breaks any rule of "Manifest format", THEN the script exits 2 with `manifest-invalid` before measuring anything.
- R10. WHEN `--rev` does not resolve to a commit, THEN the exit is 2 with `bad-revision`.
- R11. The committed `docs/engineering/startup-budgets.md` holds the reads of "Initial reads per cell", with labels as corrected by the probe under R13, and each budget equals the value `measure --rev HEAD` reports for that cell at the pull request's final head. `check --rev HEAD` passes there.
- R12. `docs/engineering/documentation-checks.md` gains a section `## Startup read budgets`, after "Rollout and review", stating: what the check counts (the cells, whole files, task-dependent reads excluded); that it fails `.NET verification`; that the declared reads and budgets live in the JSON block of `docs/engineering/startup-budgets.md`, which it links; the two commands; that a pull request that changes a counted file sets the affected budgets to the new measured values, and that a raise is made in the same pull request as the growth (#826 decision 7580792334 point 5); what `loading` and `basis` mean; and that the probe is repeated when a tool updates or the documentation map's layout changes (point 8). It states no measured number other than by citing the pull request that records it. It contains these two sentences verbatim: "This check fails CI from its first version by Hari's decision ([#826 decision 7580792334](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7580792334) point 5), which is the approval that docs/agents/pull-requests.md rule 5 requires for a blocking documentation check; it did not pass through the advisory stage that "Rollout and review" describes." and "It does not count the skill and subagent descriptions that a tool lists at startup for every skill and agent in the repository; it counts the whole files that a role loads or is told to read."
- R13. Tool loading probe (decision point 8). Before the budgets are final, at the pull request's base commit (the `main` commit the branch starts from; this pull request changes no counted file), each tool answers the probe prompt below in a fresh session started at the repository root. The implementing session runs the Claude Code probe and one Codex probe session (agreed by decision 7583855694 point 2). It runs the Antigravity probe through the Antigravity CLI only when Hari has installed that CLI and agreed in chat to that billed session, recorded under the implement-plan skill's "Decisions given in chat"; otherwise Hari runs the Antigravity probe by hand and supplies its answer (decision 7583855694 point 2).
  - Claude Code: `claude -p --model claude-opus-5-5 "<prompt>"` (not `--bare`, which skips CLAUDE.md; code.claude.com/docs/en/headless).
  - Codex: `codex exec "<prompt>"` (read-only sandbox by default; learn.chatgpt.com/docs/non-interactive-mode), with the model set in Hari's Codex settings.
  - Antigravity: through the Antigravity CLI, with the command its own help documents for a one-off prompt, read and cited by the implementer before use; or Hari pastes the prompt into a new Antigravity session.
  - Prompt (literal): `This is a measurement probe for issue 821. Do not edit, create or delete files, do not change git state and do not post to GitHub. Part 1: without calling any tool, list every file from this repository whose text is in your context now. For each, give its path, say whether you hold all of it or part of it, and quote its last non-empty line verbatim. Part 2: read docs/agents/factory.md with your file-reading tool, then quote verbatim the sentence that follows the bold word `Verdict.` in "Item lifecycle" step 5, and say whether the tool returned the whole file or part of it, with the line range it returned.`
  - Comparison, by script, against the files at the base commit, after collapsing each run of whitespace to one space and stripping both ends: a Part 1 last line matches when it equals the file's last non-empty line; the Part 2 sentence matches when, after also removing every backtick and asterisk, it equals `The agent opens a pull request labelled verdict with the evidence pack and the proposed verdict.` (decision 7583855694 point 5; the sentence at `docs/agents/factory.md:132` at the base commit).
  - Expected answers that are not findings: in Part 1 a tool may list no skill file, or only skill descriptions, because no skill is invoked; Claude Code may also show output of the project's startup hooks, which is not a repository file. The record notes both.
  - Correction rule. The probe changes only `loading` and `basis` of entries labelled `assumption`, and only as this table says; it never adds or removes a read. Every other entry keeps its label. The new basis is `Verified by the #826 decision 7580792334 point 8 probe on <date> (pull request record)`.

    | Probe evidence for tool T | Entries set to `verified` |
    |---|---|
    | Part 1 lists `AGENTS.md` as held whole and its last line matches | T's `AGENTS.md` entries in planning, implementation and control-session (main-session roles) |
    | Part 1 lists `docs/agents/antigravity.md` as held whole and its last line matches (Antigravity only) | Antigravity's `docs/agents/antigravity.md` entries |
    | Part 2 sentence matches and the tool reports the whole file returned (a line range from 1 to the file's last line) | T's entries for `docs/agents/*.md` files in every role, and T's `AGENTS.md` entries in plan-check and cold-review, each only when its file at the base commit is no larger in bytes than `docs/agents/factory.md` (checked by script), because the same tool read the largest counted file whole |
    | none | skill entries of Codex and Antigravity, the `.codex/agents/plan-checker.toml` entry, and any entry not covered above: they stay `assumption`, and the pull request lists them as not probed |

  - An answer that contradicts itself, or a quote that does not match, leaves every entry it would have changed as it is, and the record says so. Self-report by a model is accepted as evidence by name in decision 7583855694 point 4, together with the quote comparison.
  - Each probe result is recorded in the pull request description: tool, version if the tool reports one, commit, command, the verbatim Part 1 list and Part 2 answer, the comparison output, and each manifest entry it changed.
- R14. The pull request description carries the baseline table of issue 821 scope item 4, computed by `measure`: `--rev 1dc109fe45f5021bdc79b857247d0c114091f025` (`main` before pull request 819, the first parent of its merge) with the pre-819 manifest below, `--rev 3286582f8e18c8e9428bdd02ad0d96cedb768f5d` (the merge of pull request 819) with `--manifest docs/engineering/startup-budgets.md` (the committed manifest's reads; `measure` ignores budgets), and `--rev HEAD`. The pre-819 manifest is a Markdown file in the format of "Manifest format", written outside the repository, and its full text is in the description. Pre-819 reads differ from the initial cells only as follows, because at `1dc109fe` the skills' read sentences named only these files: planning and plan-check read `docs/agents/factory.md` and the skill (no `factory-planning.md`, no `pull-requests.md`); implementation reads `docs/agents/factory.md`, `docs/agents/pull-requests.md` and the skill; control-session reads `docs/agents/factory.md` and the skill; cold-review is as in the initial cells. The table is labelled with the AGENTS.md size at `1dc109fe` (32,531 bytes per issue 818), which exceeded Antigravity's 24 KB limit, so the Antigravity pre-819 values count bytes the tool truncated. The label also states, with sizes taken from `measure --details`, that `docs/agents/factory.md` was 89,040 bytes at `1dc109fe`, so a whole-file Claude Code read under the 25,000-token default is not established for that revision, and that `AGENTS.md` sat 237 bytes under Codex's 32 KiB limit there, so the pre-819 Codex values depend on the size of any global file.
- R15. The new script, budget page and workflow steps change no existing check's behaviour. Exactly two existing tests change, each only as this requirement states:
  - `scripts/tests/test_docs_skip_gate.py`: its line 292 assertion of the step order is replaced by these three assertions, keeping the check that `Require passing scope gate` follows the test steps (decision 7584307101 point 1). The block below is shown indented by two extra spaces for the list; the implementer uses line 292's own indentation (8 spaces), not the 10 shown (decision 7584983714 point 2):

    ```python
            self.assertEqual(self.next_step(dotnet, "Test the cold-review record script"), "Check startup read budgets")
            self.assertEqual(self.next_step(dotnet, "Check startup read budgets"), "Test the startup read budget script")
            self.assertEqual(self.next_step(dotnet, "Test the startup read budget script"), "Require passing scope gate")
    ```
  - `infra/scripts/phase/tests/test_workflow.py`: the pinned SHA-256 of `.github/workflows/dotnet-verification.yml` (line 870) and the comment above it (line 865) change as the scope table states; `test_all_preexisting_workflows_unchanged` (lines 1001-1003) then passes on the final workflow file (decision 7584983714 point 1). Precedent: commit `fb1cbb42` (issue 861) made the same change when it added a step to this job.
- R16. Pinning search. Before planning r5, every test that pins a file this plan changes or adds was searched for by these commands, run at the base commit `09b5d7165bcbb5699136f8b710ab6f6bb29bc365` (B):
  - A, file names: `git grep -n -F -e 'dotnet-verification.yml' -e 'documentation-checks.md' -e 'test_docs_skip_gate' -e 'test_workflow.py' -e 'startup-b' -e 'test_startup' B -- ':!items/' ':!docs/agents/history.md'`, keeping hits outside `docs/`.
  - B, directory enumerations: `git grep -n -E "(\.glob\(|\.rglob\(|iterdir\(|listdir\(|readdirSync|readdir\(|ls-files|ls-tree)" B -- '*.py' '*.mjs' '*.js' '*.sh' '*.cs' '*.ps1'`.
  - C, hash pins: `git grep -n -E "[0-9a-f]{64}" B -- '*.py' '*.mjs' '*.sh' '*.json' '*.txt' '*.tsv'`, filtered to lines naming `dotnet-verification`, `documentation-checks`, `test_docs_skip_gate`, `test_workflow`, `scripts/tests` or `docs/engineering`.
  - D, step names at the insertion point: `git grep -n -F -e 'Test the cold-review record script' -e 'Require passing scope gate' -e 'Report docs-only verification skip' -e 'test_record_cold_review.py' B -- ':!docs/' ':!items/'`.
  - Result, from reading each hit: only `scripts/tests/test_docs_skip_gate.py:292` and `infra/scripts/phase/tests/test_workflow.py:865` and `:870` reject the planned change, and R15 changes both. The other readers of the workflow accept it: `infra/scripts/lifecycle/check-offline.sh:89` pins only triggers; `infra/scripts/tests/test_tools_offline.py:70` and `:138` read triggers and the lifecycle and terraform installer steps; `scripts/tests/test_azure_trigger_gate.py:445` pins the block before `Test the verifier test gate`; `scripts/tests/test_check_verifier_tests.py:626` pins steps up to `Test the aggregate checker`; `scripts/tests/test_codex_review_gate.py:1212` pins triggers and the `codex-review-gate` job; `scripts/tests/test_gate_route.py:255` and its rules R1 to R6 pin gate steps and the two aggregate steps that follow them; `scripts/tests/test_mutation_gate_inputs.py:563` pins steps between checkout and the G3 gate; `scripts/tests/test_run_mutation_tests.py:233` pins the step after `Test the Codex review gate`; `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py:80` reads the `mutation-qualification` job; `infra/scripts/phase/tests/test_storage_readiness_workflow.py:13` checks only `apply-ephemeral` steps; `scripts/tests/test_docs_skip_gate.py:305` compares the text before `jobs:` and the `codex-review-gate` job with `origin/main`, both unchanged. `scripts/check-docs.mjs:14` scans every tracked Markdown file, so the new budget page must pass `npm run check:docs`. No enumeration in B lists `scripts/`, `scripts/tests/` or `docs/engineering/` as a fixed set. `results/B10/2026-11-15.json:165` names `test_workflow.py` in a published record that no script reads.

## Invariants and safety rules

- No counted file changes in this pull request (scope). The ratchet is introduced at the measured values, so it changes no rule text and no cost.
- No workflow trigger changes (AGENTS.md hard safety rule 8). The workflow does not reach Azure (rule 9 unaffected).
- No secret, tenant or subscription value is added (rule 7).
- Every number in the pull request description and the new documentation comes from `measure` output or a cited source (rule 11). The planning-time values in "Sources" are illustrations, not the baseline.
- The budgets in docs/engineering/startup-budgets.md are measured values that [#826 decision 7580792334](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7580792334) point 5 requires to be committed ("Each role-and-tool budget starts at the measured baseline. Each cut lowers it to the new measured value."). The pull request description cites that point as the authority for committing them, against docs/agents/pull-requests.md rule 8 "Agents commit no program output", and the cold review checks each budget against the final head's measure output.
- The Codex probe is limited to one session (decision 7583855694 point 2). An Antigravity CLI probe runs only after Hari's chat agreement; otherwise the Antigravity probe is Hari's.
- Every touched path except `infra/scripts/phase/tests/test_workflow.py` is Hari-only (`scripts/`, `docs/`, `.github/workflows/`); `infra/scripts/` is unprotected (docs/agents/factory.md "Modes of work"). Because the pull request touches Hari-only paths, Hari merges (AGENTS.md GOVERNANCE "Merge rule").

## Standing fixture rule

When an existing test's fixture is rejected by a new check, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it, and the cold review and Codex review check each listed change. No existing fixture is expected to be affected: the new check reads its own manifest and no existing fixture. The two existing test changes are not fixture changes under this rule: they are the step-order assertion of `scripts/tests/test_docs_skip_gate.py` line 292 (decision 7584307101 point 1) and the pinned workflow hash and its comment in `infra/scripts/phase/tests/test_workflow.py` (decision 7584983714 point 1), each changed exactly as R15 states, and the PR implementation notes list each with its decision.

## Test map

All tests are in `scripts/tests/test_startup_bytes.py`, use `unittest`, build a temporary git repository per test (`git init`, commit fixture files with a fixed author and date), and run the script as a subprocess with `python3 -I`. The fixture manifest is a Markdown file `docs/engineering/startup-budgets.md` with one line of prose and one ```` ```json ```` block, and has the five roles and three tools; unless a test says otherwise, every cell's reads are `AGENTS.md` (10 bytes: `0123456789`) and its role's skill file, and each skill file is `---\nname: x\n---\nRead nothing.\n` (30 bytes), except the cold-review skill, which adds the line `| anything | none |` after the body line so that R6 extraction succeeds. The implementer computes each fixture size by script and pins the literal in the test (AGENTS.md "Before opening a pull request" rule 4). Below, "cell total" means AGENTS.md bytes plus skill bytes.

| Test | Requirement | Input | Expected |
|---|---|---|---|
| `test_pass_at_budget` | R1 | every budget equals its cell total | stdout last line `startup-bytes: PASS 15 cells`, exit 0, no FAIL line |
| `test_over_budget_by_one` | R2 | planning/codex budget = total - 1 | exactly one line `startup-bytes: FAIL over-budget role=planning tool=codex measured=<total> budget=<total-1> fix: ...` (full literal text), last line `startup-bytes: FAIL 1 findings`, exit 1 |
| `test_under_budget_by_one` | R3 | planning/codex budget = total + 1 | one `under-budget` line with `measured=<total> budget=<total+1>`, exit 1 |
| `test_budget_zero_and_large` | R2 | one cell budget 0, one cell budget 10**12 | one `over-budget` and one `under-budget`, in cell order, `FAIL 2 findings`, exit 1 |
| `test_measure_table` | R4 | valid manifest, budgets absent | stdout equals the literal 17-line table plus the blank line and note line; exit 0 |
| `test_measure_details` | R4 | as above with `--details` | second table rows equal the literal expected rows, 30 data rows |
| `test_measure_ignores_budget` | R4 | budgets all 0 | exit 0, same table |
| `test_unverified_count` | R4 | in planning/antigravity, skill read labelled `assumption` | that row's last column `1`, others `0` |
| `test_missing_file` | R5 | a read `docs/agents/gone.md` absent at rev in plan-check/codex | `missing-file role=plan-check tool=codex path=docs/agents/gone.md` line; no budget finding for that cell; exit 1; under `measure` the same line on stderr, standard output empty, exit 1 |
| `test_undeclared_read_first_line` | R6 | planning skill body line `Read docs/agents/extra.md now.`, file present, not in planning cells | exactly one `undeclared-read role=planning path=docs/agents/extra.md source=.agents/skills/plan-pr/SKILL.md` line, exit 1 |
| `test_declared_read_passes` | R6 | same, with `docs/agents/extra.md` in all three planning cells and budgets matching | PASS, exit 0 |
| `test_declared_in_one_tool_only` | R6 | extra file in planning/claude-code only | one `undeclared-read` line for planning |
| `test_second_body_line_not_extracted` | R6 boundary | path only on the second non-empty body line | PASS |
| `test_extraction_boundaries` | R6 | first body line `` `AGENTS.md` xdocs/agents/a.md docs/agents/b.mdx docs/agents/c.md. `` | extracted set exactly `{AGENTS.md, docs/agents/c.md}`; only `docs/agents/c.md` reported when undeclared |
| `test_cold_review_rubric_row` | R6 | cold-review skill with row `| anything | docs/agents/rubric.md in full |` and the path undeclared | one `undeclared-read role=cold-review path=docs/agents/rubric.md` line |
| `test_extraction_failed` | R6 | plan-check skill without front matter; separately cold-review skill without the `anything` row | stderr `startup-bytes: error: extraction-failed .agents/skills/plan-check/SKILL.md: ...`, exit 2; same for the cold-review case |
| `test_symlink_rejected` | R7 | a read whose path is a committed symbolic link to `AGENTS.md`; subtest: the plan-check/codex cell reads `docs/agents`, a committed directory holding one file | `not-regular-file` line, exit 1; for the subtest stdout contains exactly the line `startup-bytes: FAIL not-regular-file role=plan-check tool=codex path=docs/agents fix: name the regular file the role reads, not a symbolic link or directory`, exit 1 (check 7582617681 P2-1) |
| `test_not_utf8` | R8 | a read whose blob is bytes `b"\xff\xfe"` | `not-utf8` line, exit 1 |
| `test_manifest_invalid` | R9 | one subtest each: duplicate key; `version` 2; roles reordered; unknown tool; missing cell; `loading` `"maybe"`; empty `basis`; duplicate path in a cell; path with `..`; path with leading `/`; budget `-1`; budget `1.5`; budget `true`; `NaN` | each exit 2, stderr starts `startup-bytes: error: manifest-invalid` |
| `test_manifest_block` | Manifest format | one subtest each: no ```` ```json ```` line; two such lines; an opening line with no closing line; an opening line with a leading space only (so no valid opening line); a valid block plus a second block with info string `text` | the first four exit 2 with stderr `startup-bytes: error: manifest-invalid docs/engineering/startup-budgets.md: expected exactly one closed ```json block`; the fifth passes (exit 0) |
| `test_manifest_crlf` | Manifest format | the same valid page with `\r\n` line endings | same result as with `\n` |
| `test_usage_errors` | CLI | subtests: args `measure` (no `--rev`); args `frobnicate --rev HEAD`; args `check --rev HEAD --manifest <temporary directory>/absent.md` | each exit 2; stderr starts `startup-bytes: error: ` for the first two and `startup-bytes: error: manifest-missing ` for the third (check 7582617681 P2-1) |
| `test_check_requires_budget` | R9 | valid for `measure`, one budget missing | `check` exit 2 with `manifest-invalid cells.planning.claude-code: budget required`; `measure` exit 0 |
| `test_bad_revision` | R10 | `--rev deadbeef` | exit 2, stderr `startup-bytes: error: bad-revision deadbeef` |
| `test_manifest_from_rev` | CLI | manifest committed at rev A with budgets matching A, working tree manifest edited to wrong budgets | `check --rev A` PASS (manifest read from rev) |
| `test_manifest_flag` | CLI | `--manifest <file>` with wrong budgets | FAIL lines |
| `test_working_tree_not_read` | CLI | counted file changed in the working tree but not committed | measured value equals the committed size |
| `test_finding_order` | Output | one missing file in implementation/codex, one undeclared read in planning, one over-budget in planning/claude-code | lines in the order: missing-file, undeclared-read, over-budget |

The literal `fix:` text of each line is asserted in full at least once (R2, R3, R5 to R8 tests).

## Deployment assumptions

- The tool loading behaviour labelled `assumption` in the manifest is unverified until the R13 probe. It changes labels only, under the R13 correction table; it changes no cell contents and not the check. How the evidence is taken: one fresh session per tool, idle (no other work in that session), at the base commit. This risk is accepted by name in #826 decision 7580792334 points 2 and 3.
- Whether a tool's model can report its own context accurately is not established; R13 pairs each claim with a verbatim-quote comparison for that reason. Its evidence comes from the same fresh, idle probe sessions as the first assumption. This risk is accepted by name in [#821 decision 7583855694](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/821#issuecomment-7583855694) point 4.
- Live fact, read 2026-12-10 by `GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/rules/branches/main`: required status checks are `.NET verification`, `Lifecycle verification` and `Codex review gate`; the merge queue has `max_entries_to_merge` 1. So a failing `Check startup read budgets` step fails a required check and blocks the merge queue.

## Routes (plan-check question d)

At the base commit `09b5d7165bcbb5699136f8b710ab6f6bb29bc365`:

- `.NET verification`, job `dotnet-verification`: the new steps run in it (lines 234-323). The job's other gates do not inspect the new files: G4 `scripts/build-file-gate.py` covers `*.csproj`, `*.sln*` and lock files (docs/agents/factory-implementation.md "Deterministic rules", line 15); G3 `scripts/mutation-gate-inputs.py` covers three data files under `tests/Parchwell.Verifier.Tests/Mutation/` and the Verifier mutation build list (lines 3-6); G2 `scripts/check-verifier-tests.py` covers `tests/Parchwell.Verifier*/`. The pull request changes `scripts/*.py`, so `scripts/docs-skip-gate.py:137-138` classifies it as not documentation-only and every test runs. A later pull request that changes only `AGENTS.md`, `CLAUDE.md`, `docs/**.md` and the budget page stays documentation-only under the same lines, and the two new steps still run, because they have no `if:` (decision 7583855694 point 3).
- `scripts/tests/test_docs_skip_gate.py`, run by step `Test the docs skip gate` in the same job (`.github/workflows/dotnet-verification.yml:308-309`): its line 292 pins the step after `Test the cold-review record script` as `Require passing scope gate`, which rejects the planned position. R15 changes that assertion so the route accepts the change and pins the new order.
- `Lifecycle verification` (`.github/workflows/dotnet-verification.yml:336-410`): its step "Verify lifecycle with stub commands" (lines 395-398) runs `infra/scripts/tests`, which loads the phase suite through `infra/scripts/tests/test_phase_bridge.py`. There `test_all_preexisting_workflows_unchanged` (`infra/scripts/phase/tests/test_workflow.py:1001-1003`) asserts the pinned SHA-256 of the workflow (line 870), which rejects the planned workflow edit. R15 updates that hash, so the route accepts the change. The step runs for this pull request because it is not documentation-only.
- `Codex review gate`: unaffected by these files.
- Every other test that reads a changed file: see R16.
- `docs-advisory` (`npm run check:docs`, not required): the new documentation section must have ASCII punctuation and valid local links (docs/engineering/documentation-checks.md "Contract").
- Later route created by this plan: after merge, every pull request that changes a counted file must update `docs/engineering/startup-budgets.md` or fail `.NET verification`. This includes the parallel fix-it pointer pull request of issue 826 point 7 if it changes a counted file, and every prose cut of point 9. Those pull requests touch Hari-only paths and merge through Hari. Strict status checks are off and the merge queue merges one entry at a time (ruleset read 2026-12-10), so when two open pull requests both change counted files, the second fails in the merge queue and re-measures (decision 7583855694 point 1).

## Plan-check questions

- (a) Effort that scales with a number unknown at planning time: none. The cells are fixed at 15, the probe is 3 sessions (one per tool, one attempt each; a failed or unusable answer is recorded and the entry stays `assumption`, exhaustion action `record the gap and continue`), and the baseline table is 3 revisions.
- (b) Stricter than the authority:
  - R3 fails when a budget is higher than the measured value. Decision point 5 says CI fails when a role grows past its budget and that each cut lowers the budget; R3 enforces the lowering mechanically. Hari adopted it in decision 7583855694 point 1.
  - R5 to R8 fail CI when a counted file is missing, not a regular file or not UTF-8, and R6 when a skill names a file its cells do not count. Without them the measured value would be undefined or would miss a read, so the ratchet of point 5 could not be computed.
  - The check is blocking from its first version, where docs/agents/pull-requests.md rule 5 has documentation checks start as advisory. Decision point 5 is Hari's approval for that (R12 says so).
- (c) Tests or checks that depend on something not on `main` or in the pull request: none for the tests (they build their own repositories). The R13 probe depends on each tool's runtime behaviour; listed under "Deployment assumptions".
- (d) Routes: see "Routes".

## Acceptance commands

| Command | Evidence |
|---|---|
| `python3 -I -m unittest discover -s scripts/tests -p test_startup_bytes.py -v` | every test in the map passes |
| `python3 -I -m unittest discover -s scripts/tests -p test_docs_skip_gate.py -v` | every test passes, including the three new step-order assertions |
| `python3 -I scripts/startup-bytes.py check --rev HEAD` | last line `startup-bytes: PASS 15 cells`, exit 0 |
| `python3 -I scripts/startup-bytes.py measure --rev HEAD --details` | table in the pull request description; each budget equals its row |
| `python3 -I scripts/startup-bytes.py measure --rev 1dc109fe45f5021bdc79b857247d0c114091f025 --manifest <pre-819 manifest>` and `--rev 3286582f8e18c8e9428bdd02ad0d96cedb768f5d` | the scope item 4 table (R14) |
| R13 probe commands and the comparison script | probe record in the pull request description (R13) |
| `npm ci --ignore-scripts && npm run check:docs` | no new warning in `docs/engineering/documentation-checks.md` or `docs/engineering/startup-budgets.md` |
| Hosted `.NET verification` on the final head | the two new steps pass |
| Hosted `Lifecycle verification` on the final head | passes, including `test_all_preexisting_workflows_unchanged` |

## Size estimate

Estimate, made 2026-12-10, basis: `scripts/record-cold-review.py` (284 lines) and `scripts/tests/test_record_cold_review.py` (228 lines), a comparable single-purpose gate script and its tests (`wc -l` at the base commit). About 300 lines of script, 400 lines of tests, 250 lines of manifest JSON in the budget page, 4 workflow lines, 40 documentation lines, 3 added and 1 removed line in `scripts/tests/test_docs_skip_gate.py`, and 2 added and 2 removed lines in `infra/scripts/phase/tests/test_workflow.py`: about 1,002 changed lines in 7 files (summed by script). Size is reported, not enforced.

## Sources

- Claude Code documentation, read 2026-12-10 with WebFetch through a `claude-code-guide` subagent: https://code.claude.com/docs/en/memory (CLAUDE.md "loaded at launch"; imports "expanded and loaded into context"; `@AGENTS.md` never read twice), https://code.claude.com/docs/en/sub-agents (subagents receive the CLAUDE.md hierarchy; `omitClaudeMd` "start this subagent without the user, project, and local CLAUDE.md files"), https://code.claude.com/docs/en/skills ("full skill content only loads when invoked"), https://code.claude.com/docs/en/tools-reference ("By default one call returns at most 25,000 tokens"; the 2,000-line default is not stated on that page; it is in the Read tool's own description in this session and in decision point 2), https://code.claude.com/docs/en/headless and https://code.claude.com/docs/en/cli-reference (`-p`, `--model`; `--bare` skips CLAUDE.md). The sub-agents and skills wording came from page summaries and was not checked against the raw page.
- Codex documentation, read 2026-12-10 with WebFetch through a `web-fetch` subagent; developers.openai.com/codex pages redirect to learn.chatgpt.com: https://learn.chatgpt.com/docs/agent-configuration/agents-md (`project_doc_max_bytes` "32 KiB by default"; Codex "stops adding files once the combined size reaches the limit"; whether a file straddling the limit is cut is not stated), https://learn.chatgpt.com/docs/build-skills (repository `.agents/skills`; full SKILL.md loaded on use; from a page summary), https://learn.chatgpt.com/docs/agent-configuration/subagents (`.codex/agents/*.toml`; whether a subagent loads AGENTS.md is not stated), https://learn.chatgpt.com/docs/non-interactive-mode (`codex exec`; "By default, `codex exec` runs in a read-only sandbox").
- Antigravity: no documentation tool covers it in this session. Issue 818 and docs/agents/antigravity.md are the only sources; every Antigravity load is labelled `assumption`.
- Repository, at the base commit unless named: the five skill files; `.claude/agents/plan-checker.md`, `.claude/agents/repo-reviewer.md` (`omitClaudeMd: true`, also at `1dc109fe`), `.codex/agents/plan-checker.toml`; docs/agents/factory.md "Authority reads"; `.github/workflows/dotnet-verification.yml`; `scripts/docs-skip-gate.py`; docs/engineering/documentation-checks.md; pull request 819 (merged 2026-12-07, merge commit `3286582f8e18c8e9428bdd02ad0d96cedb768f5d`, first parent `1dc109fe45f5021bdc79b857247d0c114091f025`, read by `GET /repos/.../pulls/819`).
- Planning-time illustration, not the baseline: a scratch script summing `git cat-file -s` over the initial cells gave, at the base commit, planning 114,070 / 105,618 / 110,166 bytes (Claude Code / Codex / Antigravity) and cold review 51,444 / 50,638 / 50,638; at `1dc109fe` with the pre-819 reads, planning 145,786 / 134,702 / 139,334. The pull request recomputes every value with the committed script.
- The extraction rule of R6, applied by the same scratch script to the skill files at `1dc109fe`, `3286582f` and the base commit, yields exactly the doc paths of the corresponding cells above.

## Deferred work

| Item | On the verdict path? | Responsible, stage | Completion evidence | Gate it blocks |
|---|---|---|---|---|
| Repeat the R13 probe when a tool updates or the documentation map's layout changes (decision point 8) | No: factory process | The session whose pull request changes the map layout; Hari for tool updates; after this merge | A probe record in that pull request | None by CI; label accuracy only |
| Lower the `AGENTS.md` ceiling in `scripts/docs-rules.mjs` | No | A later pull request after the baseline, by Hari's decision (decision 7580792334 "Not decided") | Hari's decision | None |
| Correct CLAUDE.md "Before opening a pull request" item 1, which calls `omitClaudeMd` "not yet verified": the sub-agents page now documents the field | No | A later governance pull request (rewording is out of scope here) | Merged change | None |
| Prose cuts, each lowering its budgets (decision point 9) | No | Later pull requests | Before-and-after `measure` tables | None |

## Open questions for Hari

None. Decision 7583855694 answers the open questions of r2 and accepts the two deployment-assumption risks that no earlier decision named.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope. In particular it stops when a probe's Part 2 answer, with a matching quote, shows that the tool returned only part of `docs/agents/factory.md` when reading it, because whole-file counting (decision point 2) would then be wrong for that tool. A skill file or description missing from Part 1, startup hook output, or a non-matching quote is not a stop: it is recorded and handled by the R13 correction table. When Hari has not supplied the Antigravity probe answer, the pull request stays open and the handoff names that missing input.
