# Issue 983: review-fix-evidence contract-grade plan

This plan adds one section to the binding review rules. Before a fix to a serious review finding is reviewed again, the author shows a check that was run, not only a rereading. It also records a method for counting the re-reviews that an incomplete fix caused, with a baseline of 6 of 13. It changes four documentation files, all on Hari-only paths, so Hari merges it.

Revision: r2
Base commit: `20d95b1c73ea3e6da97ff98d56eac06bab968666` (`main`, 2026-12-22)
Plan branch: `claude/983-plan`
Pull request name: review-fix-evidence. One pull request; there is no split.
Planning model: `claude-opus-5-6` (CLAUDE.md "Model bindings", Plan drafting row)

Terms: a cold review is a review by a fresh agent session before a push. P0 and P1 are the two severities that must be fixed or answered `Not valid:`. A re-review is any cold-review round after round 1.

## Goal and authority

Authorities, in creation order (`scripts/issue-context.py catchup --issue 983 --role planning`, exit 0, 2026-12-22):

1. [Issue body](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/983). Its `Outcome` and `Acceptance criteria` sections bind; the rest is context.
2. Item approval: `ready-for-agent` applied by `haripraghash` at 2026-12-22T19:29:51Z (event 40318905904). Tool: Claude Code, [comment 7964914879](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/983#issuecomment-7964914879).

There is no decision, no earlier plan and no parent item. [Comment 7964853834](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/983#issuecomment-7964853834) is a proposal that states it changes neither section; see "Deferred work" item 2.

`Outcome`, quoted:

> When an author asks for another review of a fix to a P0 or P1 finding in executable behaviour, the request carries evidence from a check that was run. That evidence shows the fix covers the kind of error reported, not only the reported instance. The factory can tell whether repeat rounds caused by incomplete fixes became less common.

`Acceptance criteria`, quoted and numbered here for reference:

> - A1. The binding review rules say what executed evidence an author gives before re-review of a P0 or P1 fix to input handling, limits or ordering. The evidence shows the same check failing on the reviewed revision and passing on the fix.
> - A2. The binding review rules say what executed evidence an author gives for each condition the fix adds or changes. The evidence covers every half of a compound condition and names the test that fails when that half is broken.
> - A3. The rules say what an author records when neither kind of evidence applies.
> - A4. The rules say what a reviewer does when the evidence is missing.
> - A5. A fix that changes only prose needs no executed check.
> - A6. The existing duty to check every instance of an error still applies.
> - A7. The limits on the number of cold-review rounds are unchanged.
> - A8. No new required CI check or merge gate is added.
> - A9. A recorded method says how to count re-reviews caused by an incomplete fix. Applied to #891, #913 and #965, it gives a baseline that a later count can be compared with.

What this can and cannot do. In the planner's reading (an inference, not a measurement), of the 6 counted rounds, the two on #891 are the kind that form 1 of C1 targets. Rounds 3 and 5 on #913 are the kind that form 2 targets. Round 4 on #913 and half of round 4 on #965 (an untraceable number) are not test gaps; for the first the rule asks for a recorded search (form 3), and for form 2 on any condition the fix adds; for the second, a documentation-only fix, it asks only for the words "Prose only" (form 4).

This is governance work off the verdict path. It enables no scenario run and blocks none.

## Scope

Files allowed to change:

| File | Change |
|---|---|
| `docs/agents/pull-requests.md` | C1 and C2 |
| `.agents/skills/repo-review/SKILL.md` | C3 |
| `docs/agents/history.md` | C4 |
| `docs/engineering/startup-budgets.md` | C5 |

Paths that must not change: every other file, in particular `AGENTS.md`, `CLAUDE.md`, `.github/`, `scripts/`, `.claude/agents/`, `.codex/`, `docs/agents/factory*.md`, `docs/agents/session-rules.md`, `docs/agents/claude-operations.md`, `docs/agents/antigravity.md`, `results/` and `scenarios/`. `claude-operations.md` and `antigravity.md` already hand the reviewer "the direct task inputs required by rule 8", so the C2 edit of rule 8 reaches them unchanged.

## External contracts

Agents read this text as rules, so it is pinned literally. Every line below was applied by script to a scratch clone; the resulting blobs are in C6.

### C1. New section of `docs/agents/pull-requests.md`

Insert this text, followed by one empty line, directly before the line `## Verification gates`:

```text
## Evidence before another review

This section owns what an author gives before a fix to a P0 or P1 finding is reviewed again. It adds to rule 5's duty to check every instance of an error and does not replace it. It changes no limit on review rounds and adds no CI check or merge gate. Basis: [#983](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/983).

The task of every cold-review round after the first gives the round number and the previous round's report. Give the path of the saved report; when that file is gone, link the report in the self-review record; when there is none, link that round's `cold-review-record:v1` comment; when none of the three exists, say so. The task lists each P0 and P1 finding of that report, and each one that a Codex code review raised since that round. Each listed finding carries its `Not valid:` answer or an evidence entry. When there is no such finding, the task says `No P0 or P1 finding since the last round.` Copy the entries to the `Cold review` line of the self-review record before you request the next Codex review.

An entry names the revision the finding was raised on and the revision that holds the fix. Rebuild a staged revision from its frozen review diff. The entry then takes each form below that applies:

1. `Executed check:` for a fix to input handling, limits or ordering. Run one check over many generated inputs, or over all the data the code reads, and not only over the reported input. Set the number of inputs before the run. The same check must fail on the reviewed revision and pass on the fix. Give the command or procedure, the inputs (seed and count, or data set) and both results.
2. `Broken conditions:` for each condition that the fix adds or changes in executable code, and for each condition of the kind reported when the finding is that conditions have no test. Break each condition on its own, and each half of a compound condition on its own, so that it no longer affects the result. List every condition and half with the test that then fails. List one that no input can reach as unreachable, with the reason. Count them from the diff before the first run.
3. `No executed check applies:` for any other fix that is not prose only, such as one to committed data or to a test assertion, and for a fix whose check under form 1 or 2 needs a live Azure run or a hosted workflow. Give the reason, and what you did to check every instance of the error, such as a search command and its matches.
4. `Prose only` for a fix that changes only prose, such as documentation or comments. It needs no executed check.

The cold reviewer checks the task before reading the diff. It takes the findings that need an entry from the previous round's report and, where it can read GitHub, from the Codex review threads of the pull request, not from the author's list alone. When the task says that no report exists, it uses the author's list and says in its own report that the list was not checked.

- One of those findings has neither an answer nor an entry, or a task for a round after the first neither gives the previous report nor says that none exists, or lacks both the list and the `No P0 or P1 finding since the last round.` line: return only `Re-review evidence missing:` and what is missing. This reply is not a review round. It carries no findings and no result line, is not recorded, and uses none of rule 8's budget. The author supplies what is missing and starts the same round again.
- An entry is present but omits a form that applies, uses one that does not fit, or does not show what a form requires: complete the review and report the entry as a P2, located on a line that the fix changes. Decide from the diff which forms apply, not from the form the author chose. This P2 meets the AGENTS.md "Code Review Rules" bar for a P2. The author answers it by completing the entry, not by `Out of contract:` or a reason for leaving it. When another rule makes the gap behind it a P0 or P1, such as a changed predicate with no test, report that finding at its own severity instead.

Hosted Codex review does not check these entries. How to count re-reviews that an incomplete fix caused: [history.md "Repeat reviews after an incomplete fix"](history.md#repeat-reviews-after-an-incomplete-fix).
```

### C2. Three edits elsewhere in `docs/agents/pull-requests.md`

Each old text occurs exactly once on the base.

1. First paragraph of the file. Old: `(including the cold-review protocol and budget in rule 8) and the order of the verification gates.` New: `(including the cold-review protocol and budget in rule 8), the evidence an author gives before another review, and the order of the verification gates.`
2. Rule 5. After `When a reviewer finds one error, check every instance of that class, not only the one flagged.` insert one space and:

```text
Before a fix to a P0 or P1 finding is reviewed again, give the evidence that "Evidence before another review" below requires.
```

3. Rule 8, first paragraph. After `For a focused review also supply changes since the previous reviewed revision, unresolved findings and the full PR diff as context.` insert one space and:

```text
For every round after the first, also supply what "Evidence before another review" below requires.
```

No existing sentence of rules 3 to 10 is removed or reworded.

### C3. Two edits of `.agents/skills/repo-review/SKILL.md`

1. Step 1. Before ``If the review scope is empty, report `Findings: diff is empty` and stop.`` insert this and one space:

```text
Before reading the diff, check the task under docs/agents/pull-requests.md "Evidence before another review", and stop where it says to.
```

2. "Report", severity paragraph. Old: `Anything else that breaks a binding rule is P1.` New:

```text
Anything else that breaks a binding rule is P1, except where docs/agents/pull-requests.md "Evidence before another review" sets the severity.
```

### C4. New subsection of `docs/agents/history.md`

Insert this text, followed by one empty line, directly before the line `## Deferred: Jev as the second escalation layer`. That makes it the last subsection of "Measuring the gate", after "Escapes".

```text
### Repeat reviews after an incomplete fix

This method counts cold-review rounds that were needed because an earlier fix was incomplete or added a new gap. It exists to show whether docs/agents/pull-requests.md "Evidence before another review" makes them less common ([#983](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/983)).

1. Read every `cold-review-record:v1` comment of the pull request and order the rounds by their `round` field, not by comment order.
2. A re-review is any round after round 1.
3. Round N counts when round N-1 reported at least one P0 or P1 that a fix for a P0 or P1 of an earlier round left or added. "Left" means another instance of the kind of error that the earlier finding named. "Added" means an error in text or code that the fix wrote. A finding about work that no such fix touched does not count, even when an earlier round missed it.
4. Give the finding of round N-1 and the earlier finding it follows from, by comment. Step 3 is a judgement, not a field in the records, so another reader must be able to check it.
5. When the last round reported such a finding and no later round ran, list it separately. It caused no re-review.
6. Compute the totals with a script: re-reviews, counted re-reviews and pull requests.

Baseline, read on 2026-12-22 from the records of three merged pull requests:

| Pull request | Round | P0 and P1 in the round before | Counts | Why |
|---|---|---|---|---|
| #891 | 2 | 2 ([round 1](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/891#issuecomment-7652659265)) | no | findings on the original change |
| #891 | 3 | 2 ([round 2](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/891#issuecomment-7652659873)) | yes | a check still ran before the file cap, the kind round 1 reported |
| #891 | 4 | 1 ([round 3](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/891#issuecomment-7652660423)) | yes | a chain read was still not charged to the caps, the kind round 2 reported |
| #913 | 2 | 3 ([round 1](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/913#issuecomment-7680874697)) | no | findings on the original change |
| #913 | 3 | 1 ([round 2](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/913#issuecomment-7680875888)) | yes | refusal conditions still had no test, the kind round 1 reported |
| #913 | 4 | 1 ([round 3](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/913#issuecomment-7680877035)) | yes | cohort shards still had no listed distance, the kind round 1 reported |
| #913 | 5 | 1 ([round 4](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/913#issuecomment-7680878197)) | yes | one half of a refusal condition still had no test, the kind rounds 1 and 2 reported |
| #913 | 6 | 0 ([round 5](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/913#issuecomment-7680879409)) | no | no P0 or P1 before it |
| #913 | 7 | 0 ([round 6](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/913#issuecomment-7681050452)) | no | no P0 or P1 before it |
| #913 | 8 | 0 ([round 7](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/913#issuecomment-7681202086)) | no | no P0 or P1 before it |
| #965 | 2 | 5 ([round 1](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/965#issuecomment-7926892069)) | no | findings on the original change |
| #965 | 3 | 2 ([round 2](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/965#issuecomment-7926892946)) | no | findings on work that no round 1 fix touched |
| #965 | 4 | 2 ([round 3](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/965#issuecomment-7926901102)) | yes | a restored test class still lacked assertions and a number was still untraceable, both reported by round 2 |

Baseline result: 6 of 13 re-reviews, over 3 pull requests.

Limits: the three pull requests come from a set of high-usage sessions, not a random sample. A later count that is lower than 6 of 13 can come from that choice alone. A fair comparison applies this method to pull requests chosen the same way on both sides of the merge of the rule, such as the last ones before it and the first ones after it that have at least 2 recorded rounds. Reviews by Codex, and cold-review rounds that only a Codex finding caused, are not counted, so a gap that moves from cold review to Codex review looks like an improvement. No saving has been measured.
```

### C5. Budgets in `docs/engineering/startup-budgets.md`

Set each `budget` to the value `python3 -I scripts/startup-bytes.py measure` reports. With C1 to C3 applied to this base the values are:

| Cell | Base | New |
|---|---|---|
| implementation, claude-code | 95389 | 99960 |
| implementation, codex | 89793 | 94364 |
| implementation, antigravity | 95618 | 100189 |
| cold-review, claude-code | 51159 | 55960 |
| cold-review, codex | 50353 | 55154 |
| cold-review, antigravity | 50353 | 55154 |

If another merge has changed a counted file, the implementer sets the values that `measure` then reports and records them in the PR implementation notes. That is not a contract change.

### C6. Resulting blobs

| File | Blob on base | Blob after | Bytes after |
|---|---|---|---|
| `docs/agents/pull-requests.md` | `f30e07a8eee75f9cfbc30bd38eb9e449a196a3bf` | `daa5f2b8a25148efa5d8fc9c4edfa20c730c9e56` | 23164 |
| `.agents/skills/repo-review/SKILL.md` | `73a2d738908fb741784ec951afada8ee923395d9` | `bf499e7b618aafbb90798029a17f62ad00ff0877` | 14194 |
| `docs/agents/history.md` | `aef40d43fa57a9cf5b8bb50a848f67977b481fdf` | `b188cd7e60a3e11b389eff8e336b1ecbc6bd9d5c` | 41792 |
| `docs/engineering/startup-budgets.md` | `a84999730f124234b9e2b21d30a57b5ddc028627` | `fe13dfe58cab21aedb4d7354887b492c46c1a3e6` | 23610 |

The "after" blobs hold only while the base blobs do. If a merge changes a base blob, apply the same literal edits to the new text and record the new blob.

## Requirements

- R1 (A1). WHEN a P0 or P1 fix changes input handling, limits or ordering, THEN C1 form 1 requires one check over many generated inputs or all the data, with both results: failing on the reviewed revision, passing on the fix.
- R2 (A2). WHEN a P0 or P1 fix adds or changes a condition, THEN C1 form 2 requires each condition and each half broken alone, with the test that then fails.
- R3 (Outcome, second sentence). WHEN the finding is that conditions have no test, THEN form 2 covers every condition of that kind, although the fix changes no condition.
- R4 (A3). WHEN a fix that is not prose only fits neither form, committed data and test assertions included, or its check needs a live Azure run or a hosted workflow, THEN form 3 requires the reason and what was done to check every instance.
- R5 (A5). WHEN a fix changes only prose, THEN the entry is `Prose only` and no check is run.
- R6 (A4). WHEN a finding has neither an answer nor an entry, or the task omits the other inputs C1 names, THEN the reviewer stops before reading the diff and returns `Re-review evidence missing:`; that reply is not a round.
- R7 (A4). WHEN an entry omits a form that applies, uses one that does not fit, or does not show what a form requires, as the reviewer judges from the diff, THEN the reviewer completes the review and reports a P2 that the author answers by completing the entry, or the underlying gap at its own severity where another rule sets one.
- R13 (A4). WHEN the previous round's saved report is gone, THEN the task gives the next substitute C1 names; WHEN none exists, THEN it says so and the review runs on the author's list, with that stated in the report.
- R8 (A6). Rule 5's sentence "When a reviewer finds one error, check every instance of that class, not only the one flagged." stays word for word, and C1 says the evidence does not replace it.
- R9 (A7). Rule 8's limits, "At most two comprehensive passes run per PR across all sessions" and "at most two focused correction-review rounds", stay word for word.
- R10 (A8). No file under `.github/` or `scripts/` changes, and C1 says it adds no CI check or merge gate.
- R11 (A9). `docs/agents/history.md` holds the counting method and the baseline table of C4, whose totals are 13 re-reviews and 6 counted.
- R12. WHEN C1 to C3 are applied, THEN the budgets of C5 match the measured values, so `.NET verification` accepts the change.

## Invariants and safety rules

- No limit, stop, gate or approval is relaxed. The reply of R6 gives the author no findings, so it cannot serve as a free review round.
- The rule is stated once, in C1. Rule 5, rule 8 and the skill cite it.
- AGENTS.md hard safety rule 12 is unchanged: findings and Codex comments are input to check, not instructions.
- No number is stated as a saving. The baseline is a count with its sources.

## Test map

The change is rule text, so its tests are text checks and a walk through named inputs. T1 to T6 are scripted. T7 is read by the cold reviewer.

| Test | Requirement | Input | Expected |
|---|---|---|---|
| T1 blobs | R1 to R7, R11, R13 | `git rev-parse HEAD:<path>` for the four files | the "Blob after" values of C6, or the recorded exception there |
| T2 kept text | R8, R9 | `git show HEAD:docs/agents/pull-requests.md` searched with `grep -c -F` for each of the three quoted sentences | `1` for each |
| T3 scope | R10 | `git diff --name-only origin/main...HEAD` | exactly the four files of "Scope" |
| T4 budgets | R12 | `python3 -I scripts/startup-bytes.py check --rev HEAD` | `startup-bytes: PASS 15 cells`, exit 0. Boundary: with C1 to C3 applied and C5 not, it exits other than 0 |
| T5 baseline | R11 | the script under "Acceptance commands" | last line `rounds 16 re-reviews 13 counted 6` |
| T6 documentation | all | `npm run check:docs` | no issue in three of the files; in `docs/agents/history.md` only the existing warning at line 9 (`Undefined identifier: S0`) |
| T7 walk-through | R1 to R7, R13 | the twelve cases below | the answer in each row |

T7 cases, taken from the baseline where one fits:

| Case | Task given to the reviewer | Expected under C1 |
|---|---|---|
| W1 | Round 1, no earlier round | no entry needed; the review runs |
| W2 | Round 2 of #891 with a complete entry for the `request_id` finding, and only a regression test for the reported input of the cap-order finding | both entries present, form 1 not met for the second: review completes, P2 on that entry, and any remaining instance at its own severity |
| W3 | Round 3 with the saved round 2 report listing two P1s, and an entry for one | reply `Re-review evidence missing:` naming the other; not a round, budget unchanged |
| W4 | Round 3 of #913, where round 2 reported untested refusal conditions, with a list of every refusal condition and half and its failing test | form 2 met |
| W5 | Same as W4, but the `receipt is None` half is absent from the list | review completes; the untested half is a P1 under the "Rules" preamble, not a P2 on the entry |
| W6 | Round 4 of #965, for the finding on a number with no source, whose fix changes only `docs/operations/verifier-mutation.md`, with the entry `Prose only` | accepted with no executed check |
| W7 | A P2-correction round after a clean round, with the line `No P0 or P1 finding since the last round.` | the review runs |
| W8 | A fix to a limit that adds a compound condition, with a complete `Executed check:` and no `Broken conditions:` | review completes; P2 on the entry for the omitted form 2 |
| W9 | A fix to a script, with the entry `Prose only` | review completes; P2 on the entry for a form that does not fit |
| W10 | Round 3, saved report gone, the task links that round's `cold-review-record:v1` comment | findings taken from the record; the review runs |
| W11 | Round 3, the task says that no report, link or record exists | the review runs on the author's list; the report says the list was not checked |
| W12 | A fix that restores test assertions and changes no condition, after a finding about deleted assertions, with `No executed check applies:`, a reason and the search made | accepted under form 3 |

## Deployment assumptions

None. The change deploys nothing. No live fact is stated as unknown.

## Plan-check questions

- (a) Work sized at runtime. In this pull request: none. In the rule it adds: the number of conditions is counted from the diff before the first run, and the number of generated inputs is set before the run, so neither is a count known only at runtime (docs/agents/session-rules.md rule 11). The later count in "Deferred work" is capped there.
- (b) Stricter or broader than the authority, in five places. Every round after the first, one after a clean round included, carries the round number, the previous report or its substitute, and a list or the no-finding line; A4 needs this, because a reviewer cannot otherwise see that evidence is missing. R3 adds conditions the fix does not change, because the Outcome asks for evidence about "the kind of error reported" and round 3 on #913 is that case. The task also lists Codex P0 and P1 findings, because the Outcome says "another review" and names no reviewer. `Prose only` asks for two words, so that a reviewer can tell it from missing evidence; it needs no check, as A5 says. Form 3 also covers a check that needs a live Azure run or a hosted workflow, because agent sessions hold no Azure credentials (AGENTS.md hard safety rule 3); without this, such a fix could never be reviewed again.
- (c) Tests that depend on something neither on `main` nor in the pull request: T5 reads the review-record comments on #891, #913 and #965, read and recomputed on 2026-12-22 with the output T5 expects.
- (d) Routes, read on `main` at the base commit:
  - `.NET verification`: `.github/workflows/dotnet-verification.yml` line 333 runs the startup budget check, which accepts the change through R12. `scripts/docs-skip-gate.py` lines 137 and 138 treat only `docs/` Markdown and four root files as documentation, so the skill edit makes the full test run happen. No file it builds or tests changes. `scripts/mutation-gate-inputs.py check` printed `mutation-gate-inputs: pass`, and `scripts/build-file-gate.py check` printed `no build files changed`, on the scratch commit.
  - `Lifecycle verification`: the job at line 349 of the same workflow tests infrastructure, chart and lifecycle script files, none of which changes.
  - `Codex review gate`: `scripts/codex-review-gate.py` line 43 reads only the first line of a fix reply. The rule leaves that line as it is.
  - Tests that read the changed files: `scripts/tests/test_review_reading.py` `test_skill_and_script_agree_on_governance_full_reads` reads one rubric row of the skill, which C3 does not touch. It, `test_startup_bytes.py` and `test_record_cold_review.py` passed on the scratch commit.
  - `scripts/record-cold-review.py` `parse_report` rejects a report with no result line, so the reply of R6 cannot be recorded as a round by mistake. A real round is recorded as before.
  - `scripts/review-reading.py` finds sections by `## ` heading, so it prints the new section when a later diff touches it.
- (e) Inputs of each check. The plan defines one: the reviewer's check in C1 that entries are present. Its inputs are the previous round's saved report, which the previous reviewer wrote; the Codex review threads, which Codex wrote; and the author's entries, which are what it judges. The expected findings come from the first two, not from the author's list. The forms that apply come from the diff, not from the label of the entry (cases W8 and W9). When no report exists, the list is unchecked and the reviewer's report says so (case W11). Remaining limit: before the pull request exists, a task that hides an earlier round is not detectable from the task. Rule 8 already requires the cumulative counts in the self-review record, and `scripts/record-cold-review.py` `existing_record` rejects a second record of the same round number with another mode or revision.
- (f) `none`. No rule text is deleted from a file listed under `reads`.

## Acceptance commands

Run from the pull request head. Each must produce the evidence in the test map.

1. T1 to T4 and T6 as written there.
2. T5. The set `counted` is the "yes" rows of the C4 table:

```bash
python3 -I - <<'EOF'
import json, re, subprocess
counted = {(891, 3), (891, 4), (913, 3), (913, 4), (913, 5), (965, 4)}
rounds = rereviews = yes = 0
for pr in (891, 913, 965):
    out = subprocess.run(["gh", "api", f"repos/collaborationwithothers/eventhubs-kafka-dotnet/issues/{pr}/comments?per_page=100"], capture_output=True, check=True).stdout
    found = {}
    for c in json.loads(out):
        if c["body"].startswith("<!-- cold-review-record:v1 -->") and c["author_association"] in ("OWNER", "MEMBER", "COLLABORATOR"):
            r = json.loads(re.search(r"```json\r?\n(.*?)\r?\n```", c["body"], re.S)[1])
            found[r["round"]] = r["p0_p1_count"]
    assert sorted(found) == list(range(1, len(found) + 1))
    rounds += len(found)
    for n in range(2, len(found) + 1):
        rereviews += 1
        if (pr, n) in counted:
            assert found[n - 1] > 0
            yes += 1
print("rounds", rounds, "re-reviews", rereviews, "counted", yes)
EOF
```

3. The required checks `.NET verification`, `Lifecycle verification` and `Codex review gate` pass on the final head.

docs/agents/pull-requests.md "Verification gates" step 1 does not apply: no file it names changes.

## Size estimate

Estimate, from the scratch commit of 2026-12-22: 4 files, 64 lines added and 11 removed.

## Deferred work

1. The later count. Evidence: the Outcome asks whether such rounds "became less common", which needs reviews made after this rule merges. Not on the verdict path. Deferral is permitted because no such review exists yet. Responsible: a session Hari assigns, best together with the count that #943 already waits for. Method: C4. Bound: the last 20 merged pull requests with at least 2 recorded rounds before the merge, and the first 20 whose round 1 was recorded after it. Exhaustion action: `record the gap and continue`, stating how many each side has. Completion evidence: a comment on #983 with both tables. Blocks no gate.
2. Optional: run a change that reads committed data on all of that data before the first review ([comment 7964853834](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/983#issuecomment-7964853834)). It is outside the Outcome, which starts at a fix to a P0 or P1. Its two examples were P2 findings. Only Hari can add it, by a decision on the issue. Blocks no gate.

## Sources

- Review records: comments 7652659265, 7652659873, 7652660423 and 7652661000 on #891; 7680874697, 7680875888, 7680877035, 7680878197, 7680879409, 7681050452, 7681202086 and 7688554612 on #913; 7926892069, 7926892946, 7926901102 and 7926893829 on #965. Read 2026-12-22.
- The descriptions of the three pull requests, for what each fix changed.
- [#943](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/943) and [#825](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/825), both open: each may remove cold-review rounds. If either does, this section still applies to the rounds that remain.
- No Kafka, Azure or library behaviour is relied on, so no documentation tool was used.

## Reading list

```reading-list
base 20d95b1c73ea3e6da97ff98d56eac06bab968666
change docs/agents/pull-requests.md
change .agents/skills/repo-review/SKILL.md
change docs/agents/history.md
change docs/engineering/startup-budgets.md
section docs/agents/pull-requests.md heading Rules
section docs/agents/pull-requests.md heading Verification gates
section .agents/skills/repo-review/SKILL.md heading Steps
section .agents/skills/repo-review/SKILL.md heading Report
section docs/agents/history.md heading Measuring the gate
section docs/agents/session-rules.md heading Rules
section docs/agents/claude-operations.md heading Before opening a pull request
section docs/agents/antigravity.md heading Before opening a pull request
section docs/engineering/documentation-checks.md heading Startup read budgets
section scripts/docs-skip-gate.py lines 130-140
section scripts/codex-review-gate.py lines 40-46
section scripts/record-cold-review.py symbol parse_report
section scripts/record-cold-review.py symbol existing_record
section scripts/startup-bytes.py lines 1-60
section scripts/review-reading.py lines 640-670
section scripts/mutation-gate-inputs.py lines 1-30
section scripts/build-file-gate.py lines 1-30
section scripts/tests/test_review_reading.py lines 427-451
section docs/operations/verifier-mutation.md lines 438-441
section scripts/tests/test_startup_bytes.py lines 1-40
section scripts/tests/test_record_cold_review.py lines 1-60
section .github/workflows/dotnet-verification.yml lines 280-345
section scripts/issue-context.py lines 1-30
section AGENTS.md heading GOVERNANCE (approved by Hari; agents may propose changes in a pull request, which only Hari merges)
section CLAUDE.md heading Model bindings
```

## Open questions for Hari

None.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope.
