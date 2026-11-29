# Plan: gate wording (issue 435, wording pull request)

Revision: Gate wording r1. Base commit: `main` at `0f16553f64a0a636e0699c58c06b9f7f941dc2d4`.

This pull request corrects two sentences of docs/agents/pull-requests.md "Verification gates" so they state what the gates run after pull request #635. The pre-PR local gate (step 3) leaves out the `Tier=CGroupV2` tests and the B10 offline image test; the hosted `.NET verification` check (step 4) runs every test except the B10 offline image test, which only `.github/workflows/b10-offline-image.yml` runs. It changes wording only, no gate, no script and no test.

Nothing is open for Hari. Hari merges, because `/docs/` is a protected path.

## 1. Goal and authority

Goal: make steps 3 and 4 of docs/agents/pull-requests.md "Verification gates" true of the gate as `main` runs it at the base commit.

Authority, in creation order (docs/agents/factory.md "Item lifecycle" step 3):

1. The issue body ([#435](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/435)). Its "Not in scope" line: "changing any test assertion, the Stryker mutation workflow, or cold-review limits".
2. [Decision 7242260485](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/435#issuecomment-7242260485), confirmed by Hari's thumbs-up as `scripts/decision-log.py --issue 435` reported on 2026-11-29. Point 1 dropped the earlier governance-wording pull request because "Verification gates" steps 3 and 4 already covered it.
3. [Decision 7242835305](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/435#issuecomment-7242835305). It set the work that pull request #635 merged. Not changed by this plan.
4. [Decision 7244062141](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/435#issuecomment-7244062141), confirmed by Hari's thumbs-up as the same log reported. Point 1: the B10 offline image test "is left out of every `scripts/verify-dotnet.sh` gate run (full, sandbox and the hosted `.NET verification` jobs)". Point 3: "`b10-offline-image.yml` still runs the test in full with the image."
5. [Decision 7252620348](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/435#issuecomment-7252620348), which sets this pull request. Point 1: "One more pull request on this issue corrects docs/agents/pull-requests.md "Verification gates" steps 3 and 4 (lines 54 and 55 on `main` at `0f16553f`) so they state what the gate runs after #635: the sandbox tier leaves out `Tier=CGroupV2` tests and the B10 offline image test, and the hosted `.NET verification` check runs every test except the B10 offline image test, which only `b10-offline-image.yml` runs. Any skill or document that repeats those two statements changes to match in the same pull request. It changes wording only, no gate. It is planned and implemented under docs/agents/factory.md "Item lifecycle" step 3 "Standing approval"; the issue is reopened for it, and `ready-for-agent` is still applied. Hari merges (protected path)." It needs no thumbs-up (its last line). Point 2 (one dispatch of `b10-offline-image.yml` by the control session) is not part of this pull request.
6. `ready-for-agent` applied by `haripraghash` at 2026-11-28T18:31:39Z (issue events); the issue was closed at 2026-11-29T07:39:14Z and reopened at 2026-11-29T07:40:35Z with the label kept. No comment on the issue names Codex as the implementing tool, so the implementer is Claude Code (docs/agents/factory.md "Item lifecycle" step 2).

Evidence, not authority: completion comment [7252611118](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/435#issuecomment-7252611118) for #635. The plan files `items/435/plan-verification-tiers.md` and `items/435/plan-verification-speed.md` belong to merged work and are not changed. No docs/blueprint.md section governs the verification gates; docs/agents/pull-requests.md "Verification gates" owns their order and what each one is (its line 50).

Candidate selection: decision 7252620348 point 1 names one pull request with no current plan, and no split is approved for it, so it is the only candidate. This is a new plan with its own file and plan comment; the plan comment [7244032808](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/435#issuecomment-7244032808) stays the plan of the merged pull request #635.

## 2. Scope

Files this pull request may change:

| File | Change |
|---|---|
| `docs/agents/pull-requests.md` | Lines 50, 54 and 55 only, as section 3 gives them (R1 to R3) |

Must not change: every other line of `docs/agents/pull-requests.md`, including lines 52, 53 and 56 to 59 of "Verification gates"; every other file, in particular `scripts/verify-dotnet.sh`, `scripts/check-dotnet-matrix.py`, every file under `.github/`, `tests/` and `src/`, AGENTS.md, CLAUDE.md, every skill under `.agents/skills/`, docs/engineering/dotnet-verification.md, and every file under `items/`. The plan file itself is on the plan branch only and is not part of the pull request.

Places checked for a repeat of the two statements, and why each stays unchanged (decision 7252620348 point 1, second sentence). Found by `grep -rnE 'full gate|every test|partial run|Verification gates|pre-merge gate|pre-PR local gate|\.NET verification|CGroupV2|tier sandbox'` over the repository outside `src/` and `tests/`, at the base commit:

| Place | Text on `main` | Why unchanged |
|---|---|---|
| `.agents/skills/control-session/SKILL.md` line 73 | "The sandbox cannot run `Tier=CGroupV2`, so hosted CI is the full gate (docs/agents/pull-requests.md "Verification gates", steps 3 and 4)." | It lists neither gate's test set. Both clauses stay true: the sandbox tier still filters `Tier=CGroupV2` (`scripts/verify-dotnet.sh` line 78), and "full gate" is defined as "every test project and every test but one" (docs/engineering/dotnet-verification.md line 50). It cites steps 3 and 4, which carry the corrected text. |
| `.agents/skills/implement-plan/SKILL.md` lines 19 and 20 | "Run the verification gates in the order docs/agents/pull-requests.md "Verification gates" sets"; "The pull request's pre-merge gate is step 4 of docs/agents/pull-requests.md "Verification gates"." | Cites only; states no test set. |
| CLAUDE.md line 39 | "Run the verification gates in the order docs/agents/pull-requests.md "Verification gates" sets" | Cites only. |
| docs/engineering/dotnet-verification.md lines 50, 65, 69 and 179 | Line 50 "every test project and every test but one, the B10 offline image test"; line 65 "`--tier sandbox` passes `--filter-not-trait Tier=CGroupV2` to every test project"; line 69 "Every run of the script leaves out one test, in every tier, shard and project selection"; line 179 the aggregate checker's exclusion | Already state the gate after #635 (merged in it). Line 65 describes the filter argument, which is unchanged, and line 69 states the exclusion for every tier. |
| `scripts/verify-dotnet.sh` help, lines 11 to 25 | "--tier sandbox  Leave out only tests marked with the xUnit trait Tier=CGroupV2"; last line "Every run leaves out the B10 offline image test; only .github/workflows/b10-offline-image.yml runs it." | A script, not a skill or document; its last line already states the exclusion, and `scripts/test-verify-dotnet.sh` lines 185 and 349 test the help text. |
| `items/` records (`items/404/`, `items/435/`, `items/440/`, `items/445/`, `items/452/`) | Receipts, plans and historical state files of merged work | Records of their time; docs/agents/factory.md "Decision log" (line 104) makes the state files historical, and the receipts and plans record what was true when written. |

`/docs/` is a protected path (`.github/CODEOWNERS` line 5), so Hari merges this pull request. The implementer may enable auto-merge on it under AGENTS.md GOVERNANCE "Merge rule".

## 3. External contracts

This pull request's only contract is published wording. Each block below is one whole line of `docs/agents/pull-requests.md`, without the fence.

C1. Line 54, on `main`:

```
3. The pre-PR local gate, once, on the source the cold review cleared: `./scripts/verify-dotnet.sh --tier sandbox`, which runs every test except those marked with the xUnit trait `Tier=CGroupV2`. The Docker tests stay in it. Record it as a partial run with that exclusion, never as the full gate.
```

becomes:

```
3. The pre-PR local gate, once, on the source the cold review cleared: `./scripts/verify-dotnet.sh --tier sandbox`, which runs every test except those marked with the xUnit trait `Tier=CGroupV2` and the B10 offline image test, which no run of the script runs ([Tiers, partial runs and failure reporting](../engineering/dotnet-verification.md#tiers-partial-runs-and-failure-reporting)). The Docker tests stay in it. Record it as a partial run with those two exclusions, never as the full gate.
```

C2. Line 55, on `main`:

```
4. The pre-merge gate: the hosted `.NET verification` check on the pull request's final head, which runs every test, the `Tier=CGroupV2` tests included. GOVERNANCE "Merge rule" is unchanged.
```

becomes:

```
4. The pre-merge gate: the hosted `.NET verification` check on the pull request's final head, which runs every test, the `Tier=CGroupV2` tests included, except the B10 offline image test. Only `.github/workflows/b10-offline-image.yml` runs that test. GOVERNANCE "Merge rule" is unchanged.
```

C3. Line 50: the substring

```
which sets when the pre-PR local gate runs again. The order is a governance choice;
```

becomes

```
which sets when the pre-PR local gate runs again. Steps 3 and 4 name the B10 offline image test under [decision 7252620348](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/435#issuecomment-7252620348) on issue #435, point 1. The order is a governance choice;
```

and the rest of line 50 is unchanged.

The exclusion itself is stated once, in its owning file, docs/engineering/dotnet-verification.md line 69, which names the test by its fully qualified name; C1 links that section and C2 relies on the same exclusion. The anchor `#tiers-partial-runs-and-failure-reporting` is the heading at docs/engineering/dotnet-verification.md line 48 and is already linked within that file (line 179).

## 4. Requirements

R1. WHEN the pull request is applied to the base commit, THEN line 54 of `docs/agents/pull-requests.md` equals the second block of C1 exactly.

R2. WHEN the pull request is applied, THEN line 55 equals the second block of C2 exactly.

R3. WHEN the pull request is applied, THEN line 50 equals the base commit's line 50 with the first block of C3 replaced by its second block, exactly once.

R4. WHEN the pull request's diff against its merge base with `origin/main` is listed, THEN it names exactly one file, `docs/agents/pull-requests.md`, with exactly 3 lines added and 3 lines deleted, and the file has the same number of lines (59) as on the base commit.

R5. WHEN `npm run check:docs` runs on the head, THEN it prints `docs/agents/pull-requests.md: no issues found`. A warning in that file is fixed, not explained (the file has none on the base commit, and the planning session's trial of C1 to C3 produced none). Warnings in files the pull request does not change take one blanket line in the pull request (docs/agents/pull-requests.md rule 8).

R6. WHEN the changed lines are scanned for bytes outside ASCII, THEN none is found (AGENTS.md "Writing standards").

R7 (failure path). WHEN `main` has moved and lines 50, 54 or 55 on the new `main` no longer equal the base commit's text that C1 to C3 replace, or the facts in section 5 item 3 no longer hold on the new `main`, THEN the implementer stops and hands off under the stop rule (section 12), naming the differing line or fact.

## 5. Invariants and safety rules

1. No gate changes: no file under `scripts/`, `.github/`, `src/` or `tests/` changes, so no test set, filter, workflow trigger or required check changes. AGENTS.md hard safety rule 8 is untouched; no workflow is edited or dispatched by this pull request.
2. The gate order and the last two paragraphs of "Verification gates" (lines 57 and 59) are unchanged; `scripts/tests/timeline.test.mjs` line 672 and the implement-plan skill cite them.
3. The new wording is true of the base commit, read in this planning session:
   - The sandbox tier passes `--filter-not-trait "Tier=CGroupV2"` and nothing else as its tier filter (`scripts/verify-dotnet.sh` line 78).
   - Every `Parchwell.LoadGen.Tests` test stage passes `--filter-not-method` with the offline image test's fully qualified name, whatever the tier (`scripts/verify-dotnet.sh` lines 439 to 445), so no run of the script runs it, in the sandbox tier or in hosted jobs.
   - Each hosted `.NET tests (<unit>)` job runs `./scripts/verify-dotnet.sh --project "$PARCHWELL_TEST_PROJECT"` with an optional `--shard` and no `--tier` (`.github/workflows/dotnet-verification.yml` line 63), so it runs tier `all`, whose tier filter is empty (`scripts/verify-dotnet.sh` line 76); the `Tier=CGroupV2` tests are therefore included.
   - The aggregate checker removes exactly that test from the `Parchwell.LoadGen.Tests` listing and reports `excluded-test-run` if a job runs it (`scripts/check-dotnet-matrix.py` lines 27 to 33; docs/engineering/dotnet-verification.md line 179).
   - `.github/workflows/b10-offline-image.yml` runs that test by `--filter-method` (line 46) and requires exactly one passed result (line 57). No other workflow under `.github/workflows/` names it (grep at the base commit).
   - One recorded real run of the sandbox gate after the exclusion showed 0 of 1898 `Parchwell.LoadGen.Tests` results were that test (completion comment 7252611118). Recorded evidence, one run.
4. No claim about Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs is added, so plan rule 1 of the `plan-pr` skill does not apply. The new text relies on xUnit filter behaviour only through docs/engineering/dotnet-verification.md line 69, which already cites the runner help for `-method-`; this pull request adds no such claim.

## 6. Deployment assumptions

None. The pull request changes prose only and nothing runs it.

## 7. Test map

No test file changes and no check is added or tightened, so the fixture rule of the `plan-pr` skill's plan rule 2 does not apply. Each requirement is checked by an acceptance command in section 8.

| Requirement | Check | Input | Literal expected result |
|---|---|---|---|
| R1 | A1 | line 54 of the head file | equal to the second block of C1 |
| R2 | A1 | line 55 of the head file | equal to the second block of C2 |
| R3 | A1 | line 50 of the head file and of the base commit | head line equals base line with C3's replacement applied once; the first block of C3 occurs exactly once in the base line |
| R4 | A2 | `git diff --numstat` against the merge base | exactly one line: `3	3	docs/agents/pull-requests.md`; `wc -l` of the head file prints `59` |
| R5 | A3 | `npm run check:docs` | output contains the line `docs/agents/pull-requests.md: no issues found` |
| R6 | A4 | lines 50, 54 and 55 of the head file | no byte above 0x7F; the command prints nothing |
| R7 | A0 | lines 50, 54 and 55 of `origin/main` before the first edit; the files of section 5 item 3 | the three base texts of C1 to C3 present exactly; the facts of section 5 item 3 hold |

## 8. Acceptance commands

Run from the repository root. Literal texts are those of section 3; the implementer may write them to files outside the repository and compare by script.

- A0, before the first edit: `git fetch origin main`, then `git diff 0f16553f64a0a636e0699c58c06b9f7f941dc2d4 origin/main -- docs/agents/pull-requests.md scripts/verify-dotnet.sh scripts/check-dotnet-matrix.py .github/workflows/dotnet-verification.yml .github/workflows/b10-offline-image.yml docs/engineering/dotnet-verification.md`. Evidence: empty output, or a read of the diff showing that lines 50, 54 and 55 and the facts of section 5 item 3 are unchanged; otherwise R7 applies.
- A1: a Python script that reads `docs/agents/pull-requests.md` on the head and `git show 0f16553f64a0a636e0699c58c06b9f7f941dc2d4:docs/agents/pull-requests.md`, and asserts R1, R2 and R3 by string equality. Evidence: the script exits 0.
- A2: `git diff --numstat "$(git merge-base HEAD origin/main)" HEAD` and `wc -l < docs/agents/pull-requests.md`. Evidence: the literal results of the R4 row.
- A3: `npm run check:docs`. Evidence: the R5 line, and the total warning count for the blanket line.
- A4: `sed -n '50p;54p;55p' docs/agents/pull-requests.md | LC_ALL=C grep -nP '[^\x00-\x7F]'`. Evidence: no output (exit 1).
- A5, the cold review under AGENTS.md "Before opening a pull request" rule 8, on the staged diff, with this plan file at its commit and decision 7252620348 as the direct task inputs. Evidence: the review report in the self-review record.
- A6, after the pull request opens: the hosted `.NET verification` check and Codex review on the final head (AGENTS.md GOVERNANCE "Merge rule"). Evidence: the run link and reviewed SHA in the description.

Verification gates: steps 1 and 3 of "Verification gates" do not apply, because no file in its line 59 list changes. Rule 13 decides the verification, which is A0 to A4; rule 8's documentation checks apply (A3).

## 9. Plan-check questions

(a) Steps whose effort scales with a number unknown at planning time: the dispositions of `npm run check:docs` warnings. Warnings in files the pull request does not change take one blanket line, whatever their count (rule 8); the base commit has 5, in `docs/agents/factory.md`, `items/404/pr2-receipt.md`, `items/435/plan-verification-speed.md` and `items/471/state.md` (planning run on 2026-11-29). Warnings in the changed file are bounded by one file of 59 lines, and the planning trial of C1 to C3 produced none; cap: every such warning is fixed under R5, at most the warnings of that one file; exhaustion action: push -wip and hand off to the next session. Cold-review rounds follow rule 8's budget. No other step scales.

(b) Stricter than the parent: there is no parent plan. Against decision 7252620348 the plan adds the basis sentence of C3 and R5's fix-only rule for the changed file. C3 records the authority in the section that owns the text, as the section's own line 50 does for #440; R5 keeps the one changed file warning-free, as it is on the base commit. Neither changes a gate.

(c) Tests or checks that depend on code, data or behaviour that is neither on `main` nor in the pull request: none. Every fact the new wording states is read from `main` at the base commit (section 5 item 3).

## 10. Sources

- `docs/agents/pull-requests.md` lines 48 to 59 at `0f16553f64a0a636e0699c58c06b9f7f941dc2d4`.
- `scripts/verify-dotnet.sh` lines 8 to 26, 75 to 82 and 436 to 450 at the same commit.
- `scripts/check-dotnet-matrix.py` lines 27 to 33 at the same commit.
- `.github/workflows/dotnet-verification.yml` lines 15 to 63 and `.github/workflows/b10-offline-image.yml` lines 37 to 58 at the same commit.
- docs/engineering/dotnet-verification.md lines 48 to 69 and 175 to 181 at the same commit.
- `.agents/skills/control-session/SKILL.md` line 73, `.agents/skills/implement-plan/SKILL.md` lines 19 and 20, CLAUDE.md line 39, `.github/CODEOWNERS`, at the same commit.
- Issue 435 decisions 7242260485, 7242835305, 7244062141 and 7252620348, and completion comment 7252611118.
- Documentation tools: none used; the plan relies on no external behaviour (section 5 item 4).

## 11. Open questions for Hari

None.

## 12. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract (section 3), a requirement (section 4) or the scope (section 2), including when R7 applies, or when a reviewer finding would need a file outside section 2's table.

## 13. Size estimate

Estimate, 2026-11-29, basis: the planning session's trial application of C1 to C3 to the base commit (`git diff --stat`): 1 file, 3 lines added and 3 lines deleted.
