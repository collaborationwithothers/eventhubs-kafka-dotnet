Revision: 1

# review-reads-claude-ops: cold reviews of governance diffs read docs/agents/claude-operations.md in full

This plan covers one pull request, `review-reads-claude-ops`. It makes the cold review of any governance diff read `docs/agents/claude-operations.md` in full, as it already reads `CLAUDE.md` in full, in both the `repo-review` skill and its reading wrapper `scripts/review-reading.py`. A new test fails when the skill and the wrapper disagree about which files a governance diff reads in full, and the three cold-review startup budgets rise by the measured 115 bytes the skill grows.

## 1. Goal and authority

Goal. Restore the cold-review coverage that PR #967 removed. Before #967, a diff that touched `.claude/hooks/handoff-lib.sh` put the handoff rule in front of the cold reviewer because `CLAUDE.md` was read in full. After #967 that rule lives in `docs/agents/claude-operations.md` "Handoffs" (lines 18 to 23 on the base commit), and neither `.agents/skills/repo-review/SKILL.md` nor `scripts/review-reading.py` reads that file in full. `docs/agents/claude-operations.md` line 3 says "Where repository rules cite Claude bindings moved from `CLAUDE.md`, this file counts as part of `CLAUDE.md`", so reading it wherever `CLAUDE.md` is read in full keeps the rubric's intent.

Authority, in creation order (docs/agents/factory.md "Item lifecycle" step 3):
- The issue body of #968 (author `haripraghash-bot`, `MEMBER`, `updated_at` 2026-12-22T06:26:59Z). Proposed change 1 adds `docs/agents/claude-operations.md` wherever `CLAUDE.md` is read in full for governance diffs, in `.agents/skills/repo-review/SKILL.md` and `scripts/review-reading.py`, and asks that tests for `review-reading.py` be checked. Proposed change 2 updates `docs/engineering/startup-budgets.md` for any byte change to the skill.
- `ready-for-agent` applied by `haripraghash` at 2026-12-22T05:59:55Z (event 40220311279; the earlier label at 05:59:42Z was removed at 05:59:51Z and reapplied); tool named by `haripraghash` in [comment 7939086974](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/968#issuecomment-7939086974) (`Tool: Claude`).
- No `## Decision` or `## Approval` comment exists on #968 (`python3 scripts/decision-log.py --issue 968`, exit 0, "No decision or approval comments", run 2026-12-22).

Evidence, not authority:
- [Comment 7939190100](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/968#issuecomment-7939190100) (`haripraghash-bot`) suggests (1) one shared list of full-read governance files that the skill and the script both read, with a test for disagreement, and (2) keeping `docs/agents/claude-operations.md` out of the `cold-review` startup-budget cells. Point 2 is followed here because docs/engineering/documentation-checks.md "Startup read budgets" (line 51 on the base commit) already excludes task-dependent reads from the cells; see I3. Point 1 widens scope beyond the issue body, so it is Q1 under section 11; this plan adds only the disagreement test, which the issue body's "also check tests" covers.
- [Control action 7939740494](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/968#issuecomment-7939740494) started this planning session and routed the plan to Hari. It records no engineering choice.

Approval route. Reserved to Hari under docs/agents/factory-control.md "Plan approval" reserved item 2: every file in section 2 is under `/.agents/`, `/scripts/` or `/docs/engineering/`, matched by the control action above to row H2 of the class table in docs/agents/factory-merge-autonomy.md "Merge autonomy". The pull request is a Hari-only merge (AGENTS.md GOVERNANCE "Merge rule").

Base commit: `c0698b9a03364a6332e59e72a86291dd4e1a763d` (merge of PR #967, 2026-12-22T06:08:19Z).

## 1a. Plan template

```
Item: #968 Include docs/agents/claude-operations.md in cold-review governance reads
Hypothesis: none (governance tooling, no scenario)
Decision rules: none
Configurations: none
Fault injected: none
Measures: none
Repeats: none
Repeat timeline: not applicable (no scenario)
Harness changes needed: none
Enforced checks: none (the change widens what a reading wrapper prints; it rejects no input). The new test T3 is a test, not a check under docs/agents/factory-planning.md step 1 question (e).
Expected outcome file: none
```

## 2. Scope

Files allowed to change:
1. `.agents/skills/repo-review/SKILL.md` (C1)
2. `scripts/review-reading.py` (C2)
3. `scripts/tests/test_review_reading.py` (section 6)
4. `docs/engineering/startup-budgets.md` (C3)

Paths that must not change: everything else, in particular `CLAUDE.md`, `AGENTS.md`, `docs/agents/` (including `docs/agents/claude-operations.md`), `.claude/`, `.github/workflows/`, `scripts/startup-bytes.py`, `docs/engineering/documentation-checks.md`.

Lines the issue names that need no change, with the reason read on the base commit:
- `scripts/review-reading.py:323-326` (`has_governance`): already matches any path starting `docs/agents/`, so a diff touching `docs/agents/claude-operations.md` already selects the `governance` row.
- `scripts/review-reading.py:598` (`is_gov_md`): already true for every `docs/agents/*.md` path, so a touched section of `docs/agents/claude-operations.md` is already located and searched. That line decides touched-section handling, not full reads.
- `.agents/skills/repo-review/SKILL.md:43` ("Governance read set" item 1) already covers each Markdown file under `docs/agents/`.

Size estimate (estimate, by the planner from the changes below, 2026-12-22): about 90 changed lines across 4 files, most of them in `scripts/tests/test_review_reading.py`. Size is reported, not enforced.

## 3. External contracts

### C1. `.agents/skills/repo-review/SKILL.md`

Three replacements, each of a string that occurs exactly once in the file on the base commit:

1. "Steps" step 1, second paragraph (line 14). Replace
   `` `CLAUDE.md` when `governance` matches ``
   with
   `` `CLAUDE.md` and `docs/agents/claude-operations.md` when `governance` matches ``
2. "Rubric", the row whose first cell is `` `AGENTS.md`, `CLAUDE.md`, `docs/agents/`, `.agents/skills/`, `.claude/`, `.codex/` `` (line 26). Replace
   `AGENTS.md in full; CLAUDE.md in full; the governance read set`
   with
   `AGENTS.md in full; CLAUDE.md in full; docs/agents/claude-operations.md in full; the governance read set`
3. "Governance read set", first paragraph (line 41). Replace
   `AGENTS.md and CLAUDE.md are read in full under the rubric; this set decides what else is read.`
   with
   `AGENTS.md, CLAUDE.md and docs/agents/claude-operations.md are read in full under the rubric; this set decides what else is read.`

No other line of the skill changes. In particular the first body line (line 6) and the `| anything |` row (line 25) do not change, because `scripts/startup-bytes.py` checks the paths those two lines name (`extraction_text`, `scripts/startup-bytes.py:290-312`; `COLD_REVIEW_ROW_PREFIX`, line 49).

The file grows from 13,610 to 13,725 bytes (+115), measured by script on a scratch commit of these three replacements, 2026-12-22.

### C2. `scripts/review-reading.py`

1. The `governance` rubric-match note (line 329) becomes exactly:
   `prints CLAUDE.md and docs/agents/claude-operations.md from --main-rev and runs E5 governance read set`
   It is printed under `== rubric matches ==` as `governance<TAB><note>`.
2. When the `governance` row matches (lines 726-727), the script prints in full, through the existing full-file reader (`DocCollector.add_full_file`, lines 507-529), `CLAUDE.md` and then `docs/agents/claude-operations.md`, before any governance read-set section. Each block keeps the existing header form `--- <path> (<sha>) ---` and the existing fallback and warning behaviour of `add_full_file` (absent at `--main-rev`: fall back to the reviewed revision or staged index with the existing warning; absent at both: the existing warning `<path>: absent at <main sha> and <reviewed label>`, exit 0).
3. Both paths are held in one module-level tuple that the `governance` branch iterates. Its name is the implementer's choice.
4. Because `docs/agents/claude-operations.md` is added as a full file before the governance read set runs, a diff that touches a section of it prints the file once: `DocCollector.add_section` already returns early when the full file was printed (lines 533-534). No code change is needed for that; T4 shows it.

No new CLI flag, exit code, output section or failure name.

### C3. `docs/engineering/startup-budgets.md`

In the JSON block, only these three `budget` values change, each by +115:
- `cells` > `cold-review` > `claude-code` > `budget`: 50791 -> 50906
- `cells` > `cold-review` > `codex` > `budget`: 49985 -> 50100
- `cells` > `cold-review` > `antigravity` > `budget`: 49985 -> 50100

Values measured by `python3 -I scripts/startup-bytes.py measure --rev HEAD` on a scratch commit holding C1, 2026-12-22. No `reads` entry is added or removed: `docs/agents/claude-operations.md` is not added to any cell (I3).

## 4. Requirements

R1. WHEN a cold review runs the skill's manual reads on a diff touching `AGENTS.md`, `CLAUDE.md`, `docs/agents/`, `.agents/skills/`, `.claude/` or `.codex/`, THEN the rubric tells it to read `docs/agents/claude-operations.md` in full (C1 item 2), and "Steps" step 1 and "Governance read set" say the same (C1 items 1 and 3).

R2. WHEN `scripts/review-reading.py` runs on a diff that matches the `governance` row and `docs/agents/claude-operations.md` exists at `--main-rev`, THEN `== rubric documents ==` holds a block headed `--- docs/agents/claude-operations.md (<main sha>) ---` with the file's whole text, the `CLAUDE.md` block is still printed, `== rubric matches ==` holds the C2 item 1 note, and exit is 0.

R3. WHEN the diff matches no `governance` path, THEN no `docs/agents/claude-operations.md` block is printed (unchanged behaviour; row gating at lines 323-329).

R4. WHEN `docs/agents/claude-operations.md` is absent at `--main-rev` and at the reviewed revision, THEN `== warnings ==` holds the line `docs/agents/claude-operations.md: absent at <main sha> and <reviewed sha>`, the `CLAUDE.md` block is still printed, the summary `warnings` count equals the number of warning lines, and exit is 0.

R5. WHEN the diff touches a `##` section of `docs/agents/claude-operations.md`, THEN its full-file block appears exactly once in `== rubric documents ==` and no separate section block of it is printed, and the section's search keys still run under `== governance grep ==`.

R6. WHEN the set of paths that the skill's governance rubric row names as read in full (other than `AGENTS.md`) differs from the set of full-file blocks that `scripts/review-reading.py` prints for a governance diff (other than the touched file itself), THEN `test_review_reading.py` fails (T3).

R7. WHEN `python3 -I scripts/startup-bytes.py check --rev HEAD` runs on the pull request head, THEN it prints `startup-bytes: PASS 15 cells` and exits 0.

## 5. Invariants and safety rules

I1. No change to `CLAUDE.md`, `AGENTS.md` or any file under `docs/agents/`.
I2. `scripts/review-reading.py` keeps reading rule documents from `--main-rev` and helper scripts only from `--main-rev` (existing behaviour, lines 361 and 507-529).
I3. `docs/agents/claude-operations.md` is not added to any `reads` list in `docs/engineering/startup-budgets.md`. It is a task-dependent read (read only when a governance path is touched), which docs/engineering/documentation-checks.md "Startup read budgets" line 51 excludes; `CLAUDE.md` is likewise absent from the `cold-review` cells (lines 351-432 on the base commit).
I4. Neither the skill's first body line nor its `| anything |` row names `docs/agents/claude-operations.md`, so the `undeclared-read` check of `scripts/startup-bytes.py` stays clear.
I5. No existing test case is removed and no assertion is loosened. Standing fixture rule: when an existing test's fixture is affected by this change, the implementer does exactly one of: (a) changes the fixture so it passes, keeping every assertion and the boundary the test exercises; (b) where the affected input is the test's purpose, keeps the input and changes the expected values to exactly what this plan's behaviour produces. The rule never permits removing a case, loosening an assertion or changing behaviour this plan does not change. The PR implementation notes list each such change with the requirement that forces it. Modelled on [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2.
I6. ASCII punctuation only in every changed file (AGENTS.md "Writing standards").

## 6. Test map

All tests are new methods of `ReviewReadingTests` in `scripts/tests/test_review_reading.py`, run by `python3 -I -m unittest discover -s scripts/tests -p test_review_reading.py -v`. Method names are the implementer's choice; the names below are labels. The fixture `docs/agents/claude-operations.md` used below has the text:

```
# Claude operations
CLAUDE_OPERATIONS_SENTINEL
## Handoffs
handoff text
```

Where a test needs that file at `--main-rev`, the implementer either adds it to the `setUp` base fixture or commits it in the test and moves `refs/remotes/origin/main` to that commit (I5 applies to the first choice).

- T1 (R2, R3 boundary). Base holds the fixture above. Reviewed commit adds `.claude/hooks/handoff-lib.sh` with text `handoff_enforced() { :; }\n`. Run with `--diff <base..reviewed diff> --comparison <base> --reviewed <reviewed>`. Expect: exit 0; `== rubric documents ==` contains the line `--- docs/agents/claude-operations.md (<base sha>) ---` and the line `CLAUDE_OPERATIONS_SENTINEL`; it still contains `--- CLAUDE.md (<base sha>) ---`, and that line comes before the `claude-operations.md` header line; `== rubric matches ==` contains exactly the line `governance\tprints CLAUDE.md and docs/agents/claude-operations.md from --main-rev and runs E5 governance read set`; `== warnings ==` contains no line holding `claude-operations.md`.
- T2 (R4). `docs/agents/claude-operations.md` absent at `--main-rev` and at the reviewed revision; reviewed commit adds `.claude/hooks/handoff-lib.sh` as in T1. Expect: exit 0; `== warnings ==` contains exactly one line holding `claude-operations.md`, equal to `docs/agents/claude-operations.md: absent at <main sha> and <reviewed sha>`; `--- CLAUDE.md (<main sha>) ---` still printed; summary `warnings` value equals the number of lines under `== warnings ==`.
- T3 (R6). Reads the real `.agents/skills/repo-review/SKILL.md` from the repository working tree (`Path(__file__).resolve().parents[2]`). Selects the single line that starts with `` | `AGENTS.md`, `CLAUDE.md`, `` ; fails if there is not exactly one. Takes its second table cell (text between the second and third `|`), splits it on `; `, keeps each item that ends with ` in full` and whose text before ` in full` holds no space, strips the suffix, and removes `AGENTS.md`. Asserts that set equals `{"CLAUDE.md", "docs/agents/claude-operations.md"}`. Then runs the T1 fixture and asserts that the set of paths in `--- <path> (<sha>) ---` header lines under `== rubric documents ==`, minus the touched path `.claude/hooks/handoff-lib.sh`, equals the parsed set. Boundary: the second assertion fails if the script prints a full file the skill does not name, or omits one it does.
- T4 (R5). Base holds the fixture above. Reviewed commit changes `handoff text` to `handoff text updated`. Expect: exit 0; exactly one line under `== rubric documents ==` starts with `--- docs/agents/claude-operations.md`; no line under it starts with `== docs/agents/claude-operations.md lines ` (the section-block header form `scripts/doc-section.py` prints, for example `== docs/agents/claude-operations.md lines 18-23 (<sha>) ==`); `== governance grep ==` contains `-e "Handoffs"` and `-e #handoffs`.
- Existing tests: all existing methods pass unchanged except where I5 applies.

R1 and R7 are covered by acceptance commands A3 and A2, not by unit tests.

## 7. Deployment assumptions

None. The change runs only in cold-review sessions and in the `.NET verification` job; no deployed container, image, chart or runtime is involved.

## 8. Acceptance commands

- A1. `python3 -I -m unittest discover -s scripts/tests -p test_review_reading.py -v` exits 0 and lists T1 to T4 as `ok`.
- A2. `python3 -I scripts/startup-bytes.py check --rev HEAD` on a commit holding the change prints `startup-bytes: PASS 15 cells` and exits 0. `python3 -I scripts/startup-bytes.py measure --rev HEAD` shows the three `cold-review` rows at 50906, 50100 and 50100.
- A3. `git grep -n -F -e "docs/agents/claude-operations.md" HEAD -- .agents/skills/repo-review/SKILL.md` prints exactly three lines, at the C1 places (lines 14, 26 and 41).
- A4. `python3 -I -m unittest discover -s scripts/tests -p test_startup_bytes.py -v` exits 0 (unchanged script; confirms no fixture there depends on the real budgets).
- A5. A non-ASCII scan of the four changed files finds nothing: `LC_ALL=C grep -n -P '[^\x00-\x7F]' <the four paths>` prints nothing.

## 9. Sources

All read on the base commit `c0698b9a03364a6332e59e72a86291dd4e1a763d`:
- `.agents/skills/repo-review/SKILL.md` lines 6, 14, 25, 26, 41, 43.
- `scripts/review-reading.py` lines 320-329 (`match_rubric`), 361, 491-558 (`DocCollector.add_full_file`, `add_section`), 583-662 (`build_governance_read_set`), 721-756 (main flow).
- `scripts/tests/test_review_reading.py` lines 1-150 (fixture and helpers), 339-388 (`test_governance_read_set_grep`), 505-526 (summary counts).
- `scripts/startup-bytes.py` lines 42-49, 288-330.
- `docs/engineering/startup-budgets.md` lines 351-432 (`cold-review` cells).
- `docs/engineering/documentation-checks.md` "Startup read budgets" lines 44-62.
- `docs/agents/claude-operations.md` lines 1-26.
- `.claude/hooks/handoff-lib.sh` lines 1-9.
- `.github/workflows/dotnet-verification.yml` lines 14-34, 147-186, 234-347, 423-441.

External behaviour (plan rule 1): none. The plan relies on no Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour.

## 10. Plan-check answers

(a) Effort that scales with a number unknown at planning time: none. Four files, four new tests, three budget values.

(b) Stricter than the parent plan: there is no parent plan; the authority is the issue body. The plan is stricter than the issue body in one place: T3 adds a test that the skill and the script agree on the full-read list. Why: the issue body asks to "check tests for `review-reading.py`", and without T3 the two lists can drift again with no signal, which is the failure that produced this issue. T3 is a test, not a shared list; the shared list is Q1.

(c) Tests or checks depending on code, data or behaviour neither on `main` nor in the PR: none. T1 to T4 build their own temporary repositories with the real `doc-section.py`, `pin-search.py` and `plan-reading.py` copied in (`scripts/tests/test_review_reading.py:90-92`). T3 reads `.agents/skills/repo-review/SKILL.md` from the same working tree as the test.

(d) Routes on `main` that must accept the change:
1. `.NET verification` step "Test the cold review reading wrapper" (`.github/workflows/dotnet-verification.yml:316-317`) runs `test_review_reading.py`. The plan's tests T1 to T4 change it; A1 shows it passes.
2. `.NET verification` step "Check startup read budgets" (`.github/workflows/dotnet-verification.yml:332-333`). Accepts when the three `cold-review` budgets equal the measured values (C3). Its `undeclared-read` check reads only the skill's first body line and its `| anything |` row (`scripts/startup-bytes.py:290-312`), which C1 leaves unchanged (I4). Shown on a scratch commit of C1 on 2026-12-22: the only findings were the three `over-budget` lines with `measured=50906`, `50100`, `50100`, and no `undeclared-read` finding.
3. `.NET verification` step "Test the startup read budget script" (`.github/workflows/dotnet-verification.yml:334-335`): `scripts/tests/test_startup_bytes.py` builds its own fixtures (`MANIFEST` at line 20 names the path inside each fixture repository); the plan changes neither the script nor its tests. A4.
4. "Docs skip gate" (`.github/workflows/dotnet-verification.yml:15-34`, `scripts/docs-skip-gate.py`): classifies the change. A `scripts/` change makes it non-docs-only, so `.NET tests`, `Build-file gate` and `Mutation qualification` run; none is changed by this plan.
5. "Build-file gate" (`.github/workflows/dotnet-verification.yml:147-186`, `scripts/build-file-gate.py` line 8): judges only `*.csproj`, `*.sln*` and NuGet lock files; this plan touches none.
6. "Codex review gate" (`.github/workflows/dotnet-verification.yml:423-441`, `scripts/codex-review-gate.py`): needs a Codex review of the head. Its outcome rests on a review judgement, so it is not a route under question (d); listed for completeness.
No later step (verifier, mutation checker, scenario workflow) depends on this change.

(e) Inputs of each check the plan defines: none. The plan defines no validator, predicate, schema check or gate; T3 is a test in the test map.

## 11. Open questions for Hari

Q1. Shared full-read list ([comment 7939190100](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/968#issuecomment-7939190100) point 1). Context: the skill (prose) and `scripts/review-reading.py` (code) each name the files a governance diff reads in full. Cut 4 of #826 may move more text out of `CLAUDE.md` or `AGENTS.md` into on-demand files, and each move must then edit both places.
- Option A (this plan as written): add the path in both places, plus test T3, which fails when the two disagree. Cost: a future move still edits two files, but CI catches a missed edit.
- Option B: one data file (for example a list under `docs/agents/` or a constant the skill cites) that both read. Cost: a new file that the skill's prose must point at, a protected path either way, and a larger change than the issue body asks for. It needs a plan revision and a new check.
Recommendation: Option A. T3 already gives the signal the comment asks for, and a prose skill cannot "read" a data file without the reviewer opening it, so Option B still relies on prose.

## 12. Live facts and reads

None. The plan states no live fact.

## 13. Deferred work

None.

## 14. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract (section 3), a requirement (section 4) or the scope (section 2), including when a measured budget differs from C3 because `main` moved; in that last case it may instead set the budgets to the values `measure` reports on the rebased head and record the reason in the PR implementation notes, since docs/engineering/startup-budgets.md line 3 makes that the required action for a counted-file change.

## Reading list

```reading-list
base c0698b9a03364a6332e59e72a86291dd4e1a763d
change .agents/skills/repo-review/SKILL.md
change scripts/review-reading.py
change scripts/tests/test_review_reading.py
change docs/engineering/startup-budgets.md
section .agents/skills/repo-review/SKILL.md heading Steps
section .agents/skills/repo-review/SKILL.md heading Rubric
section .agents/skills/repo-review/SKILL.md heading Governance read set
section scripts/review-reading.py symbol match_rubric
section scripts/review-reading.py symbol DocCollector
section scripts/review-reading.py symbol build_governance_read_set
section scripts/review-reading.py lines 700-760
section scripts/tests/test_review_reading.py lines 1-150
section scripts/tests/test_review_reading.py lines 339-388
section scripts/tests/test_review_reading.py lines 505-526
section scripts/startup-bytes.py lines 40-50
section scripts/startup-bytes.py symbol extraction_text
section docs/engineering/startup-budgets.md lines 1-8
section docs/engineering/startup-budgets.md lines 351-432
section docs/engineering/documentation-checks.md heading Startup read budgets
section docs/agents/claude-operations.md lines 1-26
section .claude/hooks/handoff-lib.sh lines 1-9
section .github/workflows/dotnet-verification.yml lines 14-34
section .github/workflows/dotnet-verification.yml lines 147-186
section .github/workflows/dotnet-verification.yml lines 310-347
section .github/workflows/dotnet-verification.yml lines 423-441
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory-merge-autonomy.md lines 25-32
section scripts/tests/test_startup_bytes.py lines 15-25
section scripts/build-file-gate.py lines 1-12
section scripts/docs-skip-gate.py lines 1-30
section scripts/codex-review-gate.py lines 1-30
section scripts/doc-section.py lines 1-40
```
