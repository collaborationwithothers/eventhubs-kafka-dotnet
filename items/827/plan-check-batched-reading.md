# Contract-grade plan: plan-check-batched-reading (issue #827)

Revision 3. Changes since Revision 2, from [decision 7600931399](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/827#issuecomment-7600931399): E3 gains a `== changed since base ==` section and the summary counts it (point 2), with requirement P9 and test `test_changed_since_base`; the startup-cost estimate is re-measured by script (point 4, check 7600067460 finding 2); open question 1 is answered with option (i) and moved into `Deferred work` (point 1); handoff points 2 and 4 are recorded as accepted (point 4).

Revision 2. Changes since Revision 1, from [plan check 7599851129](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/827#issuecomment-7599851129): R-2 adds a pin search for a changed file with no `change` entry (finding 1); R-3 limits non-blocking omissions to changed or cited files, states its override of skill step 3, keeps a missing list blocking, and moves after the open-question sentence (finding 2); E2 treats an unclosed opener as no block; `test_errors` gains the `--max-lines` and unclosed-fence cases (the `apply in implementation` P2, applied here); question (a) adds the output-size estimate; four line and byte corrections. Open question 1 (finding 3) is unchanged and waits for Hari.

This plan makes a plan check read its inputs in one batched call instead of many file reads. Pull request 1 adds a wrapper script that prints every section a plan's reading list names and every pin of each file the plan changes. Pull request 2 changes the plan-check rules so that contract-grade plans carry that reading list and checks start from the wrapper's output. The target is fewer model requests and fewer newly read tokens per plan check, judged by a fixed pass mark after merge.

## Goal and authority

- **Issue:** #827. **Set name:** `plan-check-batched-reading`, an ordered set of two pull requests under docs/agents/factory.md "Item lifecycle" step 3 "Split by scope":
  1. `plan-reading-wrapper`: `scripts/plan-reading.py`, its test and its CI step.
  2. `plan-check-reading-rule`: the rule text in `docs/agents/factory-planning.md` and `.agents/skills/plan-check/SKILL.md`, and the startup budgets those edits move.
  Pull request 2 names `scripts/plan-reading.py`, so it is built from `main` after pull request 1 merges. Pull request 1 depends on nothing.
- **Base commit:** `main` at `fc5a74902935d1436a9358438c3c587b4bf4981b`.
- **Authorities, in creation order** (catch-up by `scripts/issue-context.py catchup --issue 827 --role planning --format compact`, exit 0, and `scripts/decision-log.py --issue 827`, exit 0, both on 2026-12-10; no comment needs a thumbs-up, as no `parchwell-scenarios` run is involved):
  1. Issue body (`haripraghash-bot`, `MEMBER`). A proposal only.
  2. [Decision 7587253287](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/827#issuecomment-7587253287). Points 3 (rule part), 4 and 5 are this plan's scope; point 3 rejects an LLM reader subagent; its closing line puts the rule files on Hari-only paths.
  3. [Decision 7592792497](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/827#issuecomment-7592792497) point 2: this plan waits for a successful before-measurement. Satisfied by [comment 7595320783](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/827#issuecomment-7595320783) (the reading estimate run, cited in [note 7596057813](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/827#issuecomment-7596057813) point 2).
  4. [Approval 7594079314](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/827#issuecomment-7594079314) of the tools plan; its scripts merged (`scripts/doc-section.py`, `scripts/pin-search.py` on the base commit).
  5. [Decision 7596073714](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/827#issuecomment-7596073714) gates this plan on a spot-check comment; [decision 7596495005](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/827#issuecomment-7596495005) point 1 lets the interim comparison satisfy it. Satisfied by [comment 7596642894](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/827#issuecomment-7596642894).
  6. [Decision 7599410478](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/827#issuecomment-7599410478), the latest. Point 1 sets the target (newly read tokens and model requests per check). Point 2 sets one batched call through a new wrapper, leaving the two scripts unchanged. Point 3 sets the reading list and its three safeguards. Point 4 limits the rule to plan checks and defers the extension. Point 5 sets the pass mark.
  7. [Decision 7600931399](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/827#issuecomment-7600931399), answering handoff 7600085502 on Revision 2. Point 1 answers open question 1 with option (i). Point 2 adds the changed-since-base output to the script. Point 3 authorises this revision and one fresh check beyond the 2-check cap. Point 4 carries the startup-cost fix and accepts handoff points 2 (the pass mark counts contract-grade plan checks only) and 4 (plans in flight get one revision to add the list).
- **Merge authority.** Pull request 1 changes `scripts/` and `.github/workflows/`, both Hari-only paths, and `infra/scripts/phase/tests/test_workflow.py`, which is not (docs/agents/factory.md line 45); pull request 2 changes `docs/` and `.agents/`, both Hari-only. Hari merges both. Implementer: Claude Code (no tool-naming comment on #827).

## Scope

| Pull request | Files allowed to change | Size estimate |
|---|---|---|
| 1 `plan-reading-wrapper` | new `scripts/plan-reading.py`, new `scripts/tests/test_plan_reading.py`, `.github/workflows/dotnet-verification.yml` (one step, E6), `infra/scripts/phase/tests/test_workflow.py` (the hash and its comment, E7) | 4 files, about 450 to 600 changed lines |
| 2 `plan-check-reading-rule` | `docs/agents/factory-planning.md` (R-1 to R-4), `.agents/skills/plan-check/SKILL.md` (S-1, S-2), `docs/engineering/startup-budgets.md` (six `budget` values only) | 3 files, about 10 to 20 changed lines |

Estimate, 2026-12-10, basis: `scripts/doc-section.py` (275 lines) and `scripts/pin-search.py` (201 lines) at the base commit, and the pinned text below. Size is reported, not enforced.

Startup cost, estimate, 2026-12-10, basis: the byte lengths of the pinned new text below, measured by script: pull request 2 adds about 2,150 bytes to `docs/agents/factory-planning.md` and about 220 to `.agents/skills/plan-check/SKILL.md`, so each planning cell grows by about 2,150 bytes and each plan-check cell by about 2,370 (re-measured for Revision 3 by applying R-1 to R-4, S-1 and S-2 to the base files: 2,147 and 222 bytes) (B-1 records the measured values). That text is read on every request of those sessions, so it works against the target; it is kept short for that reason.

Paths that must not change: `scripts/doc-section.py`, `scripts/pin-search.py` (decision 7599410478 point 2; no need was found), `AGENTS.md`, `CLAUDE.md`, `.agents/skills/plan-pr/SKILL.md`, `.agents/skills/repo-review/SKILL.md`, `.agents/skills/implement-plan/SKILL.md`, `.claude/`, `.codex/`, `docs/agents/antigravity.md`, `docs/agents/factory.md`, `docs/agents/pull-requests.md`, `src/`, `tests/`, `scenarios/`, `results/`, and every file outside its pull request's row. The plan-checker definitions (`.claude/agents/plan-checker.md` line 8, `.codex/agents/plan-checker.toml` line 13) defer to the skill's step 2 for what a checker may run, and `docs/agents/antigravity.md` line 30 has the checker follow the skill exactly, so none needs a change.

## External contracts

### Pull request 1: `scripts/plan-reading.py`

Python 3.12 standard library only, read-only, safe under `python3 -I`, no network, no LLM or subagent (decision 7587253287 point 3). It runs `scripts/doc-section.py` and `scripts/pin-search.py` as subprocesses (`sys.executable -I`), found next to its own file, and does not import them.

- **E1. CLI.** `python3 -I scripts/plan-reading.py PLAN --plan-rev SHA [--rev REV] [--max-lines N]`. `PLAN` is the repository-relative plan path, read as `git show <plan commit>:PLAN`. `--plan-rev` is required. `--rev` names the commit whose files are read; default: the block's `base` SHA. `--max-lines` is passed to `pin-search.py` (default 200, range 1 to 10000).
- **E2. Block.** The plan holds exactly one fenced block whose opening line is exactly ```` ```reading-list ````, closed by a line that is exactly ```` ``` ````. An opening line with no closing line counts as no block. Its first non-empty line is `base <40 lowercase hex>`. Every later non-empty line is one entry, trailing whitespace ignored:
  - `change <path>`: a file the plan changes or creates.
  - `section <path> <selector> <value>`: `<selector>` is `heading`, `symbol`, `lines` or `line`; `<value>` is the rest of the line, passed as the argument of `doc-section.py --<selector>`.
  `<path>` has no whitespace.
- **E3. Output** (stdout, UTF-8, every line ends in a newline), in this order:
  1. `== plan-reading: <PLAN> at <plan SHA, 40 hex>; files at <REV SHA, 40 hex> ==`
  2. `== changed since base ==`, then one row `<path>\t<state>` for each distinct path that any entry names whose blob differs between the `base` commit and REV, sorted by path, with `<state>` `modified` (present at both, different blob id), `added` (absent at `base`, present at REV) or `deleted` (present at `base`, absent at REV). Blob ids are compared as `git rev-parse <commit>:<path>` gives them; a path absent at both has no row. When REV is the `base` commit the section has no rows.
  3. For each `section` entry that resolves, in list order: the stdout of `doc-section.py <path> --<selector> <value> --rev <REV SHA>`, verbatim.
  4. `== pins ==`, then for each `change` entry in list order the stdout of `pin-search.py --rev <REV SHA> --max-lines <N> <path>`, verbatim.
  5. `== unlisted ==`, then one row `<path>\tplan line <N>` for each file tracked at REV (`git ls-tree -r --name-only`) whose full path appears in the plan outside the block, and that no entry names, with `<N>` the first plan line where it appears, sorted by path. A match counts only where the character before is not in `[A-Za-z0-9._/-]` and the character after is not in `[A-Za-z0-9_/-]` (start and end of line count as boundaries).
  6. `== unresolved ==`, then one row `plan line <N>\t<entry text>\t<reason>` per entry that printed nothing, in plan order. Reasons: `malformed entry` (not E2 grammar); `duplicate entry` (same text as an earlier entry); or the first stderr line of the failed `doc-section.py` or `pin-search.py` run, verbatim.
  7. `== summary ==`, then `sections <printed> of <section entries>\tchanged since base <rows>\tchanged files <change entries>\tunlisted <rows>\tunresolved <rows>`.
- **E4. Exit codes.** 0 when the block was read, whether or not rows are unlisted or unresolved. 1 when the plan has no block, more than one, or no valid `base` line. 2 for a usage error, or when `--plan-rev` or `--rev` does not name a commit. 3 when the plan cannot be read at the plan commit, the `base` commit is not in the local repository, or `git ls-tree` fails. On 1 to 3 stdout is empty and stderr is one line starting `plan-reading: error: `; exit 1 messages: `no reading-list block in <PLAN>`, `<n> reading-list blocks in <PLAN>`, `the reading-list block must start with "base <40-hex SHA>"`.
- **E5. `--help`** documents E1 to E4 in its epilog.
- **E6. CI step.** In job `dotnet-verification` of `.github/workflows/dotnet-verification.yml`, directly after `Test the pin search` and before `Install pinned offline tools`, with no `if:`:

  ```yaml
      - name: Test the plan reading wrapper
        run: python3 -I -m unittest discover -s scripts/tests -p test_plan_reading.py -v
  ```

- **E7. Workflow hash.** `infra/scripts/phase/tests/test_workflow.py` line 870 takes the SHA-256 of the changed workflow, and the comment at line 865 gains `, and the plan reading wrapper tests of issue #827` before its final period.

### Pull request 2: rule text

Each old text occurs once at the base commit. New text is pinned exactly; the link targets are the decision comment URLs given above.

- **R-1.** `docs/agents/factory-planning.md` line 7: `A plan check is read-only: it builds, runs and tests no code.` becomes `A plan check is read-only: it builds, runs and tests no code. Running scripts/plan-reading.py, scripts/doc-section.py or scripts/pin-search.py is a read, not a run of code.` (the three paths in backticks).
- **R-2.** Same line, directly after `part c.`, insert: ``A check of a contract-grade plan starts with one run of `python3 -I scripts/plan-reading.py <plan path> --plan-rev <commit SHA>`, with `--rev` naming the `main` commit it reads when `main` has moved past the plan's base commit. That output is its starting reading, not a ceiling: the check reads each place the plan changes or cites through it or through `scripts/doc-section.py`, opens a whole file only where a finding needs it, and reads each path the output lists as unlisted or unresolved where the plan cites it. For each file the plan changes or creates that has no `change` entry, the check also runs `python3 -I scripts/pin-search.py --rev <commit> <path>`. Basis: [#827 decision 7599410478](<url>) points 2 and 3.``
- **R-3.** Same line, directly after `where that rule covers it.` (the sentence after ``otherwise it lists each such finding under `Blocking findings:`.``), insert: ``A check of a contract-grade plan also lists, under a line `Non-blocking plan findings:`, each place where the plan pastes surrounding text or pins text that nothing outside the pull request reads or depends on, and each repository file the plan changes or cites as a source that its reading list omits; it leaves that line out when it has none. Such a finding requires no revision and no new check on its own, although the plan-check skill's step 3 treats an unmet plan rule as blocking; the planner applies it in the next revision made for another reason. A plan with no reading list is still a blocking finding. Basis: [#827 decision 7587253287](<url>) points 4 and 5.``
- **R-4.** Line 14: `sources; open questions; and the stop rule.` becomes `sources; the reading list; open questions; and the stop rule.`; and directly after `It answers the four plan-check questions in step 1.` insert: ``The reading list is a `## Reading list` section holding one fenced block with the info string `reading-list`, in the format `python3 -I scripts/plan-reading.py --help` prints: a `base` line with the plan's base commit, then one `change` entry per file the plan changes or creates and one `section` entry per place it changes or cites. The planner writes it while drafting. It names places, not pins; the script finds the pins.``
- **S-1.** `.agents/skills/plan-check/SKILL.md` line 19: `2. Read every file and source the plan changes or cites, at the version it names. Do not build, run or test code, except the dry run that factory-planning.md step 1 allows.` becomes ``2. For a contract-grade plan file, start with the one `scripts/plan-reading.py` run that factory-planning.md step 1 sets. Read every file and source the plan changes or cites, at the version it names, as that step sets. Do not build, run or test code, except the dry run and the reading scripts that factory-planning.md step 1 allows.`` The rest of the line is unchanged.
- **S-2.** Line 23: ``Include the `Blocking findings:` line that format requires.`` becomes ``Include the `Blocking findings:` line that format requires, and its `Non-blocking plan findings:` line when it has any.``
- **B-1.** `docs/engineering/startup-budgets.md`: the `budget` of each of the six cells whose reads include `docs/agents/factory-planning.md` or `.agents/skills/plan-check/SKILL.md` (planning and plan-check, for each of the three tools) becomes the value `python3 -I scripts/startup-bytes.py measure --rev HEAD` reports at the head. No other value, read or basis changes.

## Requirements

- **P1.** WHEN the plan has one valid block, THEN stdout is exactly E3 and exit is 0.
- **P2.** WHEN a `section` entry fails in `doc-section.py`, or an entry is malformed or duplicated, THEN it is an `unresolved` row and the other entries still print.
- **P3.** WHEN a tracked path appears in the plan outside the block and no entry names it, THEN it is an `unlisted` row; WHEN the match fails the E3 boundary rule, or appears only inside the block, THEN it is not.
- **P4.** WHEN a `change` path is absent at REV, THEN its pin output is `pin-search.py`'s `absent` summary and it is not unresolved.
- **P5.** WHEN `--rev` is given, THEN sections and pins are read at it and the header names it.
- **P6.** WHEN the block is missing, repeated, or lacks a valid `base` line, THEN exit 1 with the E4 message; WHEN `--plan-rev` or `--rev` names no commit, or `--max-lines` is outside 1 to 10000, THEN exit 2; WHEN the plan is absent at the plan commit or `base` is not local, THEN exit 3; stdout is empty in each case.
- **P7.** WHEN CI runs, THEN the E6 step runs the tests and `test_workflow.py` passes with the E7 hash.
- **P8.** WHEN pull request 2 merges, THEN R-1 to R-4, S-1 and S-2 are on `main` verbatim and `Check startup read budgets` passes with B-1.
- **P9.** WHEN REV is not the `base` commit, THEN `== changed since base ==` lists exactly the named paths whose blob differs, with their state; WHEN REV is `base`, THEN it has no rows.

## Invariants and safety rules

- **I1.** The wrapper writes nothing to disk or GitHub, and makes no network call. No Azure, no secrets, no trigger change (AGENTS.md hard safety rules 3, 7 and 8).
- **I2.** `scripts/doc-section.py` and `scripts/pin-search.py` are unchanged; the wrapper prints their output verbatim, so a check sees the same text a direct call would show.
- **I3.** Safeguards of decision 7599410478 point 3: pins come only from `pin-search.py` on the `change` paths (a); unlisted paths are computed from the plan text, not the list (b); R-2 makes the output a starting reading, not a ceiling (c).
- **I4.** The rule applies to plan checks only (point 4). Cold reviews and implementation sessions read as before.
- **I5. Standing fixture rule** (plan-pr "Plan rules" rule 2). When an existing test's fixture is rejected by a new check, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it; the cold review and Codex review check each listed change. No existing fixture is expected to change.
- **I6.** If another change to `dotnet-verification.yml` merges first, pull request 1 rebases, recomputes the E7 hash from its own bytes and keeps every comment phrase and step.

## Test map

All tests are in `scripts/tests/test_plan_reading.py`, offline, on a temporary git repository built by the test. Base commit `BASE` holds `docs/a.md` (`# Top`, `intro`, `## Alpha`, `alpha text`, `## Beta`, `beta text`, one per line), `docs/other.md` (`other`), `scripts/b.py` (`def f():`, `    return 1`) and `tests/pin.txt` (`docs/a.md`). Commit `PLAN` adds `items/1/plan.md` with these 13 lines: `# Plan`; `Cites docs/other.md and docs/a.md.`; empty; `## Reading list`; empty; ```` ```reading-list ````; `base <BASE>`; `section docs/a.md heading Alpha`; `section scripts/b.py symbol f`; `section docs/a.md heading Gamma`; `change docs/a.md`; `bogus line`; ```` ``` ````.

| Requirement | Test | Input | Expected |
|---|---|---|---|
| P1, P2, P3 | `test_full_output` | `plan-reading.py items/1/plan.md --plan-rev PLAN` | exit 0; stdout, with `\t` a tab: `== plan-reading: items/1/plan.md at PLAN; files at BASE ==`, `== changed since base ==`, `== docs/a.md lines 3-4 (BASE) ==`, `3\t## Alpha`, `4\talpha text`, `== scripts/b.py lines 1-2 (BASE) ==`, `1\tdef f():`, `2\t    return 1`, `== pins ==`, `docs/a.md\tpath\ttests/pin.txt:1\tdocs/a.md`, `docs/a.md\tsummary\tpresent\t1 files\t1 hits`, `== unlisted ==`, `docs/other.md\tplan line 2`, `== unresolved ==`, `plan line 10\tsection docs/a.md heading Gamma\tdoc-section: error: 0 headings match 'Gamma'; candidates:`, `plan line 12\tbogus line\tmalformed entry`, `== summary ==`, `sections 2 of 3\tchanged since base 0\tchanged files 1\tunlisted 1\tunresolved 2` |
| P2 | `test_duplicate_entry` | the fixture plan with line 8 repeated after line 8 | the repeated line is `plan line 9\tsection docs/a.md heading Alpha\tduplicate entry`; Alpha prints once |
| P3 | `test_unlisted_boundaries` | plan line 2 replaced by `See xdocs/other.md, docs/other.mdx and docs/other.md.` | `docs/other.md\tplan line 2` only; a plan whose only mention of `docs/other.md` is a `change` entry has an empty `== unlisted ==` section |
| P4 | `test_change_absent_file` | extra entry `change scripts/new.py` | pins include `scripts/new.py\tsummary\tabsent\t0 files\t0 hits`; it is not unresolved; summary `changed files 2` |
| P5 | `test_rev_override` | `--rev PLAN` | header ends `files at PLAN ==`; section headers read `(PLAN)`; `== changed since base ==` has no rows, because PLAN changes no named path |
| P9 | `test_changed_since_base` | the fixture plan with the extra entry `change scripts/new.py`; commit `NEXT` after PLAN appends the lines `## Gamma` and `gamma text` to `docs/a.md`, deletes `scripts/b.py` and adds `scripts/new.py` (`x = 1`); `--rev NEXT` | exit 0; the `== changed since base ==` section is exactly `docs/a.md\tmodified`, `scripts/b.py\tdeleted`, `scripts/new.py\tadded`; the summary line contains `\tchanged since base 3\t` |
| P6 | `test_errors` | plan with no block; with two blocks; with `base main`; `--plan-rev 0000000000000000000000000000000000000000`; `--rev nosuchref`; `--max-lines 0`; `--max-lines 10001`; a plan path absent at PLAN; `base` set to 40 `f` characters; an opening ```` ```reading-list ```` with no closing fence | exit 1 `plan-reading: error: no reading-list block in items/1/plan.md`; exit 1 `plan-reading: error: 2 reading-list blocks in items/1/plan.md`; exit 1 `plan-reading: error: the reading-list block must start with "base <40-hex SHA>"`; exit 2; exit 2; exit 2, one stderr line starting `plan-reading: error: `; the same for 10001; exit 3; exit 3; exit 1 `plan-reading: error: no reading-list block in items/1/plan.md`; stdout empty in each |
| P7 | `infra/scripts/phase/tests/test_workflow.py` `test_all_preexisting_workflows_unchanged` | the changed workflow | passes with the E7 hash |
| P8 | acceptance commands below | pull request 2 head | as stated there |

## Deployment assumptions

- **D1.** A checker's local repository holds the plan commit and the base commit. The plan-checker definitions already read the plan with `git show <SHA>:<path>`. Where a commit is missing, the wrapper exits 3 (P6, `test_errors`) and the checker fetches it or reads as before, so the risk is one extra request, not a wrong reading. No live fact is involved.
- No other deployed or runtime behaviour is assumed. No Kafka, librdkafka, Confluent.Kafka or Event Hubs behaviour is relied on (plan-pr "Plan rules" rule 1 has no case).

## Plan-check questions

- **(a) Runtime-scaled effort.** Wrapper output grows with the list, which the plan bounds; pins are capped per kind by `--max-lines` in rows, not bytes. Estimate, 2026-12-10, from check 7599851129 (by script, pin-search's path and basename rules at the base commit): about 98,000 bytes of pins for this plan's seven `change` entries, 88 of the rows from the `SKILL.md` basename. That is under a tenth of the 1.2 MB reading estimate in comment 7596642894; the pass mark measures the net effect, and pull request 1's acceptance command records the byte size. The pass-mark measurement is capped at 3 checks (Deferred work). Nothing else scales.
- **(b) Stricter than the parent.** Decision 7599410478 point 3(b) asks for paths missing from the list; this plan also reports malformed and duplicate entries, so a typo cannot silently drop a section. R-2 adds `--rev main` when `main` has moved, keeping the existing rule that a check reads on `main`. R-3 sends a reading-list omission of a changed or cited file to the non-blocking list, because the checker still reads that file (safeguard (c)) and R-2 still searches a changed file's pins (safeguard (a)), so nothing is lost; a missing reading list stays blocking. Plans in flight when pull request 2 merges get one revision to add the list (accepted, decision 7600931399 point 4). R-3 names the label `Non-blocking plan findings:`, which decision 7587253287 point 5 does not name.
- **(c) Tests that depend on code or data not on `main` or in the pull request.** None. Every test builds its own repository.
- **(d) Routes.**
  - Required checks: `.NET verification`, `Lifecycle verification`, `Codex review gate` (live fact: `GET repos/collaborationwithothers/eventhubs-kafka-dotnet/rules/branches/main`, read 2026-12-10; its `required_status_checks` rule lists exactly these).
  - `.NET verification`, pull request 1: E6 runs the new tests. `scripts/tests/test_docs_skip_gate.py` lines 285-297 pin step adjacencies; none names `Test the pin search` or the step after it (`git grep -n "Test the pin search"` at base: no hit outside the workflow).
  - `.NET verification`, pull request 2: `Check startup read budgets` (`.github/workflows/dotnet-verification.yml` lines 328-329) fails when a budget differs from the measured value (`docs/engineering/startup-budgets.md` line 3); B-1 sets them. `scripts/startup-bytes.py` line 34 and `scripts/tests/test_startup_bytes.py` line 25 pin only the skill path, which does not change. No other tracked file pins either rule file's content (`python3 -I scripts/pin-search.py docs/agents/factory-planning.md .agents/skills/plan-check/SKILL.md` at base: hits are citations of the path, the budget manifest, and old plans and receipts under `items/`).
  - `Lifecycle verification`, pull request 1: `infra/scripts/phase/tests/test_workflow.py` lines 1001-1003 reject a workflow change unless line 870 changes with it; E7 changes it. `infra/scripts/lifecycle/check-offline.sh` lines 162-172 run `actionlint` on the workflow; a plain `run` step (inferred, not run).
  - Docs skip gate: `scripts/docs-skip-gate.py` lines 136-138 class a change docs-only only when every path is a root doc or `docs/**.md`; pull request 2's `.agents/` path makes it full verification.
  - Later step the goal depends on: the plan-checker definitions let a checker run what the skill's step 2 allows (`.claude/agents/plan-checker.md` line 8, `.codex/agents/plan-checker.toml` line 13), and `docs/agents/antigravity.md` line 30 has it follow the skill exactly; S-1 allows the wrapper.
  - Codex review gate: judgement, not a route.

## Acceptance commands

Each pull request records the command, its head SHA and the result in its description.

- Pull request 1:
  - `python3 -I -m unittest discover -s scripts/tests -p test_plan_reading.py -v`: all pass.
  - `python3 -I scripts/plan-reading.py items/827/plan-check-batched-reading.md --plan-rev <this plan's commit>`: exit 0; recorded with its byte size and its `== summary ==` line (a measurement, not a gate).
  - `python3 -m unittest infra/scripts/phase/tests/test_workflow.py` (needs PyYAML): passes.
- Pull request 2:
  - `python3 -I scripts/startup-bytes.py check --rev HEAD`: exit 0; the six changed budgets recorded before and after.
  - `npm run check:docs`: no new warning in the two rule files.
  - `git diff origin/main -- docs/agents/factory-planning.md .agents/skills/plan-check/SKILL.md` shows only R-1 to R-4, S-1 and S-2.

## Deferred work

- **Pass-mark measurement (decision 7599410478 point 5).** Not on the verdict path.
  - Who: the session Hari directs after pull request 2 merges; pull request 2's implementing session names it in its completion comment.
  - Stage: after the first 3 measurable plan checks of contract-grade plans posted after pull request 2's merge time (contract-grade only: decision 7600931399 point 4, accepting handoff point 2).
  - How: per check, API requests and the sums of `cache_creation_input_tokens` and `cache_read_input_tokens`, from the local `plan-checker` transcript with the script of comment 7596642894, or from Braintrust once #873 lands.
  - Pass mark: a check passes when requests are below 53, newly cached tokens below 198,621 and cache-read tokens below 6,748,715. The rule passes when all 3 pass. A failure is examined for its cause before anyone proposes a revert; a revert is Hari's decision.
  - Cap and exhaustion: 3 measured checks, examining at most 6 checks in all; a check neither source can measure (run by Codex or Antigravity, or with no transcript) is skipped and the next one taken (decision 7600931399 point 1). If 6 are examined without 3 measured: `record the gap and continue`.
  - Completion evidence: one comment on #827 with the per-check numbers and pass or fail, aggregate only, no private path or session ID.
  - Gate it blocks: the extension below.
- **Extension to cold reviews, then implementation sessions (decision 7599410478 point 4).** Not on the verdict path. Who: a later plan on #827 or an issue Hari names. Prerequisites: the pass-mark comment reports a pass, and before-numbers exist for the session type being extended. Completion evidence: that plan's approval. Gate: none in this set.

## Reading list

```reading-list
base fc5a74902935d1436a9358438c3c587b4bf4981b
section docs/agents/factory-planning.md heading Item lifecycle step 1: Plan and plan check
section docs/agents/factory-planning.md heading Contract-grade plans and plan-check subagents
section .agents/skills/plan-check/SKILL.md heading Steps
section docs/engineering/startup-budgets.md lines 1-9
section .github/workflows/dotnet-verification.yml lines 308-331
section infra/scripts/phase/tests/test_workflow.py lines 862-873
section infra/scripts/phase/tests/test_workflow.py symbol B10AbruptWorkflowTests.test_all_preexisting_workflows_unchanged
section scripts/tests/test_docs_skip_gate.py lines 270-311
section scripts/docs-skip-gate.py lines 130-139
section infra/scripts/lifecycle/check-offline.sh lines 160-172
section scripts/doc-section.py lines 27-39
section scripts/pin-search.py lines 26-38
section .claude/agents/plan-checker.md lines 8-8
section .codex/agents/plan-checker.toml lines 10-15
section docs/agents/factory.md lines 126-126
section docs/agents/antigravity.md heading Plan check
section scripts/startup-bytes.py lines 30-38
section scripts/tests/test_startup_bytes.py lines 22-30
change scripts/plan-reading.py
change scripts/tests/test_plan_reading.py
change .github/workflows/dotnet-verification.yml
change infra/scripts/phase/tests/test_workflow.py
change docs/agents/factory-planning.md
change .agents/skills/plan-check/SKILL.md
change docs/engineering/startup-budgets.md
```

## Sources

- #827 decisions 7587253287, 7592792497, 7596073714, 7596495005, 7599410478; approval 7594079314; comments 7595320783, 7596057813, 7596642894 (links above).
- Files at the base commit, as the reading list names them, plus `.claude/agents/plan-checker.md` line 8, `.codex/agents/plan-checker.toml` line 13, `docs/agents/antigravity.md` line 30, `scripts/startup-bytes.py` line 34 and `scripts/tests/test_startup_bytes.py` line 25.

## Open questions for Hari

None. Open question 1 of Revision 2 is answered by decision 7600931399 point 1 and applied in `Deferred work`.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract (E1 to E7, R-1 to R-4, S-1, S-2, B-1), a requirement, an invariant or the scope above, including any file outside its pull request's row.
