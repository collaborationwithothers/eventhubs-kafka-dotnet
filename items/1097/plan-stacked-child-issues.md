# Plan: stacked-child-issues (issue #1097)

Revision: 2

Change since revision 1, from finding 1 and the non-blocking finding of [plan check 8186303281](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1097#issuecomment-8186303281): the second condition of E2 now also refuses a `Predecessor PRs:` line that neither says `none` nor names a pull request, and says which forms name one. R1 to R3, T3, the section 8 script and answers (b), (d) and (e) follow.

A child issue that holds its own approved plan may have its next pull request built while the previous one is open. One condition in one file changes: docs/agents/factory-stacked.md item 2. Every other stacking rule stays as it is.

Base commit: `5299ee53e7c0a6c6398aab63bdd544fd4e53ba4a` (`main`, read 2026-12-29). Line numbers below are at that commit.

## 1. Goal and authority

Authority: the body of [#1097](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1097), sections `Outcome` and `Acceptance criteria`. `haripraghash` applied `ready-for-agent` on 2026-12-29 at 12:51:23 UTC. The issue had no comments when this plan was written, and it is not a child issue.

Outcome, quoted:

> A child issue that holds its own approved plan with several pull requests can have its next pull request built while the previous one is open, under the same safeguards as an issue that is not a child.

Acceptance criteria, quoted, with labels added:

- AC1: "For a child issue with its own approved plan, whose predecessors have all merged and whose current pull request is open and not a draft, the rules allow a stacked build of the next one."
- AC2: "For a child issue with an unmerged predecessor, the rules still refuse a stacked build."
- AC3: "For a child issue without its own plan, the rules still refuse a stacked build."
- AC4: "A pull request of a plan that has its own child issue is still not built as a stacked one."
- AC5: "A session building a stacked pull request on a child issue reads the same decisions and approvals as one building it unstacked."
- AC6: "The stacked pull request still opens only after the previous one merges, and no more than one stacked branch exists per plan."
- AC7: "No review, required check, approval or merge rule is relaxed."
- AC8: "The rules do not contradict each other on when a child issue may stack."

One pull request, named `stacked-child-issues`. It touches docs/agents/, a Hari-only path (class H2 in docs/agents/factory-merge-autonomy.md "Merge autonomy"), so Hari approves this plan and the merge.

## 2. Scope

Allowed to change: `docs/agents/factory-stacked.md`. Nothing else.

Must not change: every other path. In particular:

- docs/agents/factory.md. Its `Predecessor PRs:` check (line 123) and its reads for a split child issue (lines 82 and 96) already apply to a stacked session.
- `.agents/skills/control-session/SKILL.md` line 46 and `.agents/skills/implement-plan/SKILL.md` lines 10, 18 and 20. They defer to docs/agents/factory-stacked.md and do not mention an exclusion of child issues.
- docs/agents/history.md. The basis goes in docs/agents/factory-stacked.md, next to the basis that is there now.

Not in scope: stacking for a child that stands for one pull request of its parent's plan, stacking on a pull request that has its own child issue, stacking across plans or issues, and GitHub native stacks ([#981](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/981)).

## 3. External contracts

The contract is the rule text that sessions of every tool follow. Two replacements, E1 and E2, each exact. Each old text occurs exactly once in the file at the base commit (counted by script).

E1, the basis sentence. Old text:

```text
Basis: [#705](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/705) and Hari's approval of its plan.
```

New text:

```text
Basis: [#705](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/705) and Hari's approval of its plan; for child issues, [#1097](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1097) and Hari's approval of its plan.
```

E2, the child issue condition in item 2. Old text:

```text
the issue is a child issue;
```

New text:

```text
the issue is a child issue and the comment of the selected plan is not on that issue; the issue is a child issue whose `Predecessor PRs:` line is missing, neither says `none` nor names a pull request (by its number or as the pull request of an issue), or names one that is not verified as merged;
```

The conditions of item 2 are joined by "when any of these holds". Each new condition is one entry of that list, so the grouping of the others does not change.

## 4. Requirements

A child issue is an issue whose body has the `Parent items:` line of docs/agents/factory.md "Item lifecycle" step 3. P and S are the pull requests that docs/agents/factory-stacked.md item 2 names.

- R1 (AC1). WHEN the prompt says `stacked`, the issue is a child issue, the selected plan's comment is on that issue, its `Predecessor PRs:` line says `none` or names only pull requests that have merged, and no other condition of item 2 holds, THEN the session builds S. "The pull request of #N" names a pull request: the session finds it on GitHub. When issue N has several, the line names all of them.
- R2 (AC2). WHEN the `Predecessor PRs:` line names a pull request that is not verified as merged, THEN the session hands off without building.
- R3. WHEN a child issue has no `Predecessor PRs:` line, or has one that neither says `none` nor names a pull request, THEN the session hands off without building.
- R4 (AC3). WHEN the selected plan's comment is not on the child issue, for example because the child stands for one entry of its parent's plan, THEN the session hands off without building.
- R5 (AC4). WHEN an issue lists this issue under `Parent items:` and names S in `Split entry:`, THEN the session hands off without building. This condition is unchanged and now also applies to a child issue with its own plan.
- R6 (AC5). WHEN a session builds or continues S on a child issue, THEN it makes the same authority reads as an unstacked one. No text changes for this. The existing rules already say so:
  - docs/agents/factory.md line 82, the Implementation row, has one list for all builds, with the parent items for a child. A stacked branch adds reads and removes none.
  - docs/agents/factory.md line 96 makes a session read the parent items' bodies, decisions and approvals and include them in each refresh.
  - `.agents/skills/implement-plan/SKILL.md` line 20 requires that refresh before each push, pull request creation or merge.
  - docs/agents/factory-stacked.md item 6 stops the continuing session when the current plan comment names another plan commit.
- R7 (AC6, AC7). Items 1 and 3 to 8 of docs/agents/factory-stacked.md, and the other conditions of item 2, are byte-identical before and after.
- R8 (AC8). After the change, docs/agents/factory-stacked.md item 2 is the only rule text that says when a child issue may stack.

## 5. Invariants and safety rules

- S's pull request opens only after P merges (items 4, 6 and 7), and at most one stacked branch exists per plan (item 8).
- Cold review, Codex review, required checks, plan approval and the merge rule are unchanged.
- No AGENTS.md hard safety rule is touched. No workflow, script, scenario, result or expected outcome changes, and the plan names no workflow run.

## 6. Test map

T1 and T2 run by script. T3 is a reading, recorded in the PR implementation notes, because no program executes these rules.

- T1 (R7, and the text of R1 to R5). Input: docs/agents/factory-stacked.md at the merge base and at the head. Expected: applying E1 and E2 to the merge-base text gives exactly the head text, and each old text occurs exactly once at the merge base.
- T2 (scope). Input: the pull request's diff against the merge base. Expected: exactly one path, `docs/agents/factory-stacked.md`, with 2 added and 2 deleted lines.
- T3 (R1 to R6). Walk item 2 as changed for each row. Unless the row says otherwise: the prompt says `stacked`, the approved plan lists S after P, P's pull request is open and not a draft, and `origin` has no unmerged branch with the issue's stacked prefix.

| Case | Input | Expected |
|---|---|---|
| 1 | Child; plan comment on the child; `Predecessor PRs: none` | Build S |
| 2 | Child; plan comment on the child; the one named predecessor has merged | Build S |
| 3 | Case 2, but the named predecessor is open | Hand off, second new condition |
| 4 | Case 2, but the predecessor was closed without merging | Hand off, second new condition |
| 5 | Case 1, but the body has no `Predecessor PRs:` line | Hand off, second new condition |
| 6 | Case 1, but the line is `Predecessor PRs:` with nothing after it | Hand off, second new condition |
| 7 | Case 1, but the line is `Predecessor PRs: entry 3 (C06) merged` | Hand off, second new condition |
| 8 | Case 1, but the line is `Predecessor PRs: the pull request of #1065, which has no number yet`, and that issue's pull request, #1070, has merged | Build S |
| 9 | Child; the selected plan's comment is on the parent | Hand off, first new condition |
| 10 | Case 1, but another issue lists this child under `Parent items:` and names S | Hand off, existing condition |
| 11 | Case 1, but P's pull request is a draft | Hand off, existing condition |
| 12 | Case 1, but `origin` has an unmerged `claude/<issue number>-stacked-` branch | Hand off, existing condition |
| 13 | Not a child issue | Build S, as before |

- T4 (R8). Input: the output of the search in section 8. Expected: no line outside docs/agents/factory-stacked.md states when a child issue may or may not stack. At the base commit the search prints three lines, and this holds for each: docs/agents/factory.md line 82 lists reads; its line 123 sets candidate selection and has every session, stacked or not, verify a child's predecessors; and `.agents/skills/implement-plan/SKILL.md` line 18 sets the catch-up and the branch.

No existing test covers this text, and the plan adds no validator, so no fixture rule is needed.

## 7. Deployment assumptions

None. The change relies on no new GitHub, git or runtime behaviour. The force-with-lease push that item 6 needs is unchanged; Hari accepted it by name in [decision 7412061758](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/705#issuecomment-7412061758) point 2.

## 8. Acceptance commands

Run at the pull request's head, after `git fetch origin main`.

T1 and T2. Expected output: `T1 PASS`, then `2	2	docs/agents/factory-stacked.md` as the only numstat line.

```bash
python3 -I - <<'PY'
import subprocess
p = 'docs/agents/factory-stacked.md'
def git(*a):
    return subprocess.run(['git', *a], check=True, capture_output=True, text=True).stdout
base = git('merge-base', 'origin/main', 'HEAD').strip()
old, new = git('show', f'{base}:{p}'), git('show', f'HEAD:{p}')
u = 'https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/'
b = f"Basis: [#705]({u}705) and Hari's approval of its plan"
pairs = [
    (b + '.', b + f"; for child issues, [#1097]({u}1097) and Hari's approval of its plan."),
    ('the issue is a child issue;',
     'the issue is a child issue and the comment of the selected plan is not on that issue; '
     'the issue is a child issue whose `Predecessor PRs:` line is missing, neither says `none` nor names '
     'a pull request (by its number or as the pull request of an issue), or names one that is not '
     'verified as merged;'),
]
for a, r in pairs:
    assert old.count(a) == 1, a
    old = old.replace(a, r)
assert old == new
print('T1 PASS')
PY
git diff --numstat --merge-base origin/main HEAD
```

T4. Expected: only the lines that T4 names, each read and confirmed.

```bash
git grep -n -i -E 'stacked.*child|child.*stacked' HEAD -- AGENTS.md CLAUDE.md docs/agents docs/engineering .agents .claude .codex ':!docs/agents/history.md' ':!docs/agents/factory-stacked.md' | cut -c1-160
```

Documentation checks. Expected: `npm run check:docs` prints `docs/agents/factory-stacked.md: no issues found`; the second command prints `startup-bytes: PASS 15 cells`.

```bash
npm ci --ignore-scripts && npm run check:docs
python3 -I scripts/startup-bytes.py check --rev HEAD
```

docs/agents/pull-requests.md rule 8 (cold review) applies. No path that needs its test gates changes.

Size estimate (estimate, 2026-12-29): 1 file, 2 added and 2 deleted lines. Basis: E1 and E2 applied by script to a scratch worktree of the base commit and counted with `git diff --numstat`. On that copy `npm run check:docs` reported no issue in the file, and the T1, T2, T4 and startup budget commands printed the expected output.

## 9. Sources

All read on 2026-12-29. Repository files are at the base commit.

- docs/agents/factory-stacked.md, whole file; docs/agents/factory.md lines 76 to 98 and 117 to 125.
- `.agents/skills/control-session/SKILL.md` lines 44 to 46; `.agents/skills/implement-plan/SKILL.md` lines 10 to 20.
- [Plan of #705](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/479a5302f559189df6c6e677381f366744cf9a35/items/705/plan-stacked-prs.md) line 257: child issues were excluded because of their `Predecessor PRs:` check, and left to "a later issue, if Hari wants it".
- [Decision 8186025808](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066#issuecomment-8186025808) on #1066, context only: a one-off exception for `c09-run-rehearsal`. This plan neither needs nor changes it.
- The `Predecessor PRs:` lines of #651, #1066 and #1078.
- `scripts/docs-skip-gate.py`, `scripts/check-verifier-tests.py`, `scripts/mutation-gate-inputs.py`, `scripts/check-tests.py`, `scripts/azure-trigger-gate.py`, `scripts/codex-review-gate.py`, `scripts/startup-bytes.py`, `.github/workflows/dotnet-verification.yml`, and docs/agents/factory-implementation.md "Ruleset".

No Kafka, librdkafka, Confluent.Kafka or Azure behaviour is relied on.

## 10. Reading list

```reading-list
base 5299ee53e7c0a6c6398aab63bdd544fd4e53ba4a
change docs/agents/factory-stacked.md
section docs/agents/factory-stacked.md heading Stacked pull requests
section docs/agents/factory.md lines 76-98
section docs/agents/factory.md lines 117-125
section docs/agents/factory-implementation.md heading Ruleset
section docs/agents/factory-merge-autonomy.md lines 60-72
section docs/agents/pull-requests.md heading Rules
section .agents/skills/control-session/SKILL.md heading Stacked pull requests
section .agents/skills/implement-plan/SKILL.md lines 8-21
section scripts/docs-skip-gate.py symbol is_allowlisted_doc
section scripts/docs-skip-gate.py symbol classify_diff
section scripts/codex-review-gate.py symbol check
section scripts/startup-bytes.py lines 1-60
section scripts/check-verifier-tests.py lines 1-30
section scripts/mutation-gate-inputs.py lines 1-30
section scripts/check-tests.py lines 1-20
section scripts/azure-trigger-gate.py lines 1-20
section .github/workflows/dotnet-verification.yml lines 1-45
section docs/engineering/startup-budgets.md lines 1-8
```

## 11. Plan-check answers

- (a) Steps whose effort scales with an unknown number: none. The edit is two fixed replacements.
- (b) Stricter or broader than the outcome: one point is stricter. R3 refuses a child issue whose `Predecessor PRs:` line is missing, or neither says `none` nor names a pull request. The issue does not name that case. Without R3, such a child would pass the predecessor check with nothing checked. The real line of [#651](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651), `entry 3 (C06) merged`, would be refused. docs/agents/factory.md line 121 already requires the line on a child issue. Nothing is broader.
- (c) Tests that depend on something neither on `main` nor in the pull request: none.
- (d) Routes. The change reaches its goal once it merges, so the routes are the required status checks (docs/agents/factory-implementation.md "Ruleset") and the text that starts a stacked build.
  - `.NET verification` and `Lifecycle verification`: `scripts/docs-skip-gate.py` `is_allowlisted_doc` accepts a `docs/**.md` path outside docs/operations/workflows/, so the change is documentation-only and the heavy jobs are skipped. The gates G2, G3 and G5 (`scripts/check-verifier-tests.py`, `scripts/mutation-gate-inputs.py`, `scripts/check-tests.py`) compare files under tests/ and the mutation inputs, and `scripts/azure-trigger-gate.py` reads only .github/workflows/; the change touches none of these. The other steps test scripts that do not change, and `scripts/startup-bytes.py check` reads no cell that lists this file.
  - `Codex review gate`: `scripts/codex-review-gate.py` judges the Codex review of the head, whatever the path. Its result depends on that review, which is a judgement and not a route.
  - `.agents/skills/control-session/SKILL.md` line 46 lets the control session start a stacked build when item 2 allows one, so it accepts a child issue once E2 is on `main`. `.agents/skills/implement-plan/SKILL.md` line 10 takes the word `stacked` for any issue number.
- (e) Inputs of the checks the plan defines. The two new conditions of item 2 are the only ones.
  - First condition: the issue number comes from the prompt; the issue that holds the plan comment comes from GitHub. Neither is taken from the plan's own text.
  - Second condition: the list of predecessors comes from the child issue's body; whether each has merged comes from GitHub's pull request record, not from the body. A line that is missing, blank or names no pull request would make the list empty and select a pass, so R3 refuses it (T3 cases 5 to 7).
- (f) None. The plan deletes no rule text from a file that a startup budget cell lists; docs/agents/factory-stacked.md is in no cell.

## 12. Effect on work in progress

Item 6 of docs/agents/factory-stacked.md asks for cold-review coverage when anything under docs/agents/ changed on `main` between the last cold review of a stacked branch and its rebase. This pull request changes such a file. If it merges in that window of the stacked build of `c09-run-rehearsal` (#1066), that build needs cold-review coverage again before its next push. This is a cost, not a correctness risk. Merging before that build's last cold review, or after its pull request opens, avoids it.

## 13. Open questions for Hari

None.

## 14. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope. That includes an old text of E1 or E2 that does not occur exactly once on the implementation base.
