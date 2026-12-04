# stacked-prs contract-grade plan

This plan lets a second implementing session build the next pull request of a split while the earlier one is open and waiting for checks, review or Hari's approval. The next pull request is built and cold-reviewed on a branch based on the earlier one's head, and is opened against `main` only after the earlier one merges, after a rebase. The rule lives in docs/agents/factory.md "Item lifecycle" step 3; the implement-plan skill, the control-session skill and CLAUDE.md cite it.

Revision: R2. Base commit: `c3410cb4889a0c0370b9de5353836c5431c7d03b` (`main`, read 2026-12-04, unchanged at the R2 refresh). One pull request; no split.

## 0. Changes in R2

R2 answers [check 7411785511](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/705#issuecomment-7411785511) on R1. It changes published rule wording, so it needs a new check under docs/agents/factory.md "Item lifecycle" step 1.

- Finding 3: E9 now cites E3 item 2 instead of restating its conditions; the text is the check's suggested replacement, with item 6 named.
- Finding 4: E3 item 2 no longer tests "the branch for S", which no rule names. It hands off when `origin` has any open work branch of the issue other than P's: a branch named `claude/<issue number>-...` or `codex/<issue number>-...`, other than P's head branch, `-plan` and `-wip` branches, and branches already merged into `origin/main` (option (a) of the finding). R2, R3, R12 and E9 follow.
- Finding 5: E3 item 2 also hands off when S's pull request has a child issue; new R14.
- Finding 6: E3 item 5 records a sixth line, `Stacked main:`, the `origin/main` commit at the last cold review, and E3 item 6 requires cold-review coverage of the rebased change when the governing documents differ between that commit and `origin/main`; new R13.
- Section 2: the timeline test spans lines 668 to 682.
- Findings 1 and 2 stay as open questions 1 and 2.

## 1. Goal and authority

Goal: let the next pull request of a split be built while the earlier one waits, so that its implementation and cold review overlap that wait. The saving is not measured, and none is claimed (AGENTS.md hard safety rule 11).

Authority, in creation order:

- The issue body of #705, by `haripraghash-bot` (`author_association` `MEMBER`), created 2026-12-04T12:24:06Z. It proposes the change and five points for the plan (selection, base and rebase, review, merge, depth) and names three paths. Hari applied `ready-for-agent` at 2026-12-04T12:24:35Z, as control action 7411425187 states.
- At the catch-up, the issue held one comment, control action 7411425187 by `haripraghash-bot` (`MEMBER`), which started this planning session. It is not a decision or approval and carries neither control-action authority line. `scripts/decision-log.py --issue 705` printed "No decision or approval comments" and exited 0.

No parent plan exists. The body says "Tracked by #687"; it names no `Parent items:`. Decisions on #687 are not authority here: no decision on #705 links and adopts them (docs/agents/factory.md "Item lifecycle" step 3).

## 2. Scope

Files allowed to change, with the place of each change on the base commit:

1. `docs/agents/factory.md`: the status paragraph (line 7), the "Implementation (`implement-plan`)" row of the "Authority reads" table (line 78), a new bullet after the "Split by scope" bullet of "Item lifecycle" step 3 (after line 122), and two sentences of the selection bullet (line 123).
2. `.agents/skills/implement-plan/SKILL.md`: "Inputs" (line 10), and steps 2 and 3 (lines 19 and 20).
3. `.agents/skills/control-session/SKILL.md`: a new section immediately before the line `## Deferred work in plans` (line 47).
4. `CLAUDE.md`: "Before opening a pull request" item 2, second bullet (line 42).

All four are Hari-only paths (AGENTS.md GOVERNANCE "Merge rule"). The issue body names the first three; `CLAUDE.md` is added because its review-diff command hard-codes `--merge-base origin/main`, which for a stacked branch would put the earlier pull request's changes into the cold review (section 11 (b)). `.claude/skills/implement-plan` and `.claude/skills/control-session` are symlinks to files 2 and 3 and do not change.

Paths that must not change: everything else, including `AGENTS.md`, `docs/agents/pull-requests.md`, `docs/agents/factory-implementation.md`, `docs/agents/factory-control.md`, `.agents/skills/plan-pr/`, `.agents/skills/plan-check/`, `.agents/skills/repo-review/`, `.claude/agents/`, `.github/`, `scripts/`, `scenarios/` and `results/`.

`.agents/skills/implement-plan/SKILL.md` must still end with its "Timeline record" section, byte for byte: `scripts/tests/timeline.test.mjs` test `skill_section` asserts it (lines 668 to 682 on the base commit).

## 3. External contracts

Each block below is published rule wording. The implementer applies each exactly. "Replace" means the quoted text occurs exactly once on the base commit (checked by script) and is replaced by the new text.

### 3.1 docs/agents/factory.md

E1. In the status paragraph (line 7), append after its last sentence, separated by one space:

```markdown
Amended in the pull request for issue #705: "Authority reads" and "Item lifecycle" step 3, stacked pull requests; Hari's merge of that pull request is the approval.
```

E2. In the "Implementation (`implement-plan`)" row (line 78), replace `for its `apply in revision` findings ("Item lifecycle" step 1). |` with:

```markdown
for its `apply in revision` findings ("Item lifecycle" step 1). For a session that continues a stacked branch under "Item lifecycle" step 3 "Stacked pull requests", also the comment that item 6 of that bullet names. |
```

E3. Insert immediately after the "Split by scope" bullet (the line that starts `   - Split by scope.`, line 122) and before the line that starts `   - A prompt names the skill`, as its own bullet at the same indentation:

```markdown
   - Stacked pull requests. While a pull request of a split is open, an implementing session may build the next pull request of the same plan on a branch based on the open one's head. Basis: [#705](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/705) and Hari's approval of its plan.
     1. Start. A session builds a stacked pull request only when its prompt names the `implement-plan` skill, the issue number and the word `stacked`. Without that word, a session selects as the next bullet sets.
     2. Selection. The session selects the approved plan and its earliest unmerged pull request, P, as the next bullet sets, and builds the pull request that follows P in the plan's order, S. It hands off under AGENTS.md GOVERNANCE "Handoffs", without building, when any of these holds: the issue is a child issue; an issue lists this issue under `Parent items:` and names S in `Split entry:`; P has no pull request on GitHub that is open and not a draft; the plan lists no pull request after P; or `origin` has a branch whose name starts with `claude/<issue number>-` or `codex/<issue number>-`, other than the head branch of P's pull request, a branch whose name ends in `-plan` or `-wip`, and a branch whose head is an ancestor of `origin/main`.
     3. Base. S's branch starts at the head commit of P's pull request when the session starts: the stacked base. The session does not move S onto a later head of P.
     4. Before P merges. S's authored diff is the change from the stacked base to S's head, and the cold review of AGENTS.md "Before opening a pull request" rule 8 reviews that diff; its rounds count toward the budget of S's pull request. The session runs steps 1 and 2 of docs/agents/pull-requests.md "Verification gates" where that section applies them, and pushes S's branch. It opens no pull request for S while P is unmerged.
     5. Handoff. The session then ends with a handoff under AGENTS.md GOVERNANCE "Handoffs" whose continuation is item 6. Its body carries each of these lines on its own line: `Stacked branch: <branch of S>`, `Stacked base: <full SHA of the stacked base>`, `Stacked on: #<number of P's pull request>`, `Stacked plan: <full SHA of the plan commit S was built from>`, `Stacked patch: <patch ID>` and `Stacked main: <full SHA of origin/main at the last cold review of S>`. The patch ID is the first field of the output of `git diff <stacked base> <pushed head of S> | git patch-id --verbatim`. When P has merged before this handoff, the session records the same lines in its PR implementation notes and does item 6 itself instead.
     6. After P merges. The session that next selects S finds by script the newest comment on the issue, unmarked under "Authority reads", whose `Stacked branch:` line names S's branch, and continues on that branch. It hands off, keeping the branch, when no such comment exists, when P's pull request was closed without merging, or when the current plan comment names a plan commit other than `Stacked plan:`. Otherwise it runs `git rebase --onto origin/main <stacked base> <branch of S>`. When the rebase stops on a conflict, when the patch ID of `git diff --merge-base origin/main <head of S>` differs from `Stacked patch:`, or when `git diff --quiet <Stacked main> origin/main -- AGENTS.md CLAUDE.md docs/agents/ docs/engineering/ docs/blueprint.md .agents/skills/` exits other than 0, the rebased change is authored work and needs cold-review coverage under rule 8 before the next push. It then runs step 3 of "Verification gates" where that section applies it, pushes S's branch with `git push --force-with-lease=<branch of S>:<head of S before the rebase>`, and opens the pull request against `main`.
     7. Merge. S's pull request is opened only after P merges, so it cannot merge first. AGENTS.md GOVERNANCE "Merge rule" and the merge queue apply to it unchanged.
     8. Depth. At most one stacked branch exists per plan at a time, and a stacked branch is never based on another stacked branch.
```

E4. In the selection bullet (line 123), replace `A prompt names the skill and the issue number; the session derives everything else from the issue.` with:

```markdown
A prompt names the skill and the issue number, and for a stacked build the word `stacked` ("Stacked pull requests" above); the session derives everything else from the issue.
```

E5. In the same bullet, replace `and implements the earliest such pull request in the plan's order.` with:

```markdown
and implements the earliest such pull request in the plan's order, or for a stacked build the pull request that "Stacked pull requests" above selects.
```

### 3.2 .agents/skills/implement-plan/SKILL.md

E6. In "Inputs" (line 10), replace `The only input is the issue number.` with:

```markdown
The only input is the issue number, plus the word `stacked` for a stacked build under docs/agents/factory.md "Item lifecycle" step 3 "Stacked pull requests".
```

E7. In step 2 (line 19), replace `Record the result in the PR implementation notes.` with:

```markdown
For a stacked build, also diff those files between the plan's base commit and the stacked base; a change of the earlier pull request that the plan expects is not a contradiction. Record the result in the PR implementation notes.
```

E8. In step 3 (line 20), replace `Open the pull request and carry it to merge or handoff` with:

```markdown
Open the pull request, for a stacked build only as docs/agents/factory.md "Item lifecycle" step 3 "Stacked pull requests" allows, and carry it to merge or handoff
```

### 3.3 .agents/skills/control-session/SKILL.md

E9. Insert immediately before the line `## Deferred work in plans`, with one blank line before and after:

```markdown
## Stacked pull requests

When docs/agents/factory.md "Item lifecycle" step 3 "Stacked pull requests" item 2 lets a stacked build of the next pull request of a split start, you may start one with the prompt `Use the implement-plan skill on issue <number>, stacked.` After the earlier pull request merges and the stacked session has handed off, start the session that continues it under item 6 of that bullet.
```

### 3.4 CLAUDE.md

E10. In "Before opening a pull request" item 2, second bullet (line 42), replace `Check that the diff command succeeded before going on.` with:

```markdown
For a stacked build under docs/agents/factory.md "Item lifecycle" step 3 "Stacked pull requests", before its rebase onto `main`, write `git diff --cached <stacked base> -- ':(top)' > <file>` instead, where `<stacked base>` is the commit that bullet names. Check that the diff command succeeded before going on.
```

## 4. Requirements

Each requirement is a property of the rule text above. The rule binds sessions after merge; this pull request runs no session.

- R1. WHEN an `implement-plan` prompt does not contain the word `stacked`, THEN selection is unchanged from the base commit (E3 item 1, E4, E5).
- R2. WHEN the prompt contains `stacked`, the issue is not a child issue, S's pull request has no child issue, P has an open, non-draft pull request, the plan lists a pull request S after P, and `origin` has no branch of the issue other than those E3 item 2 excludes, THEN the session builds S on a branch that starts at P's head (E3 items 2 and 3).
- R3. WHEN the prompt contains `stacked` and any condition of R2 fails, THEN the session hands off without building (E3 item 2).
- R4. WHEN the stacked session cold-reviews S before P merges, THEN the review diff is the change from the stacked base to S's head, written with the command in E10, and the rounds count toward S's pull request budget (E3 item 4, E10).
- R5. WHEN P is unmerged, THEN no pull request exists for S (E3 items 4 and 7, E8).
- R6. WHEN the stacked session ends with P unmerged, THEN its handoff carries the six `Stacked ...:` lines of E3 item 5, each on its own line.
- R7. WHEN P merged before the stacked session would hand off, THEN that session records the six lines in its PR implementation notes and does item 6 itself.
- R8. WHEN a continuing session finds no comment whose `Stacked branch:` names S's branch, or P's pull request was closed without merging, or the plan comment names a commit other than `Stacked plan:`, THEN it hands off and keeps the branch (E3 item 6).
- R9. WHEN the rebase onto `origin/main` completes without conflict, the verbatim patch ID equals `Stacked patch:`, and the governing documents listed in E3 item 6 are the same at `Stacked main:` and `origin/main`, THEN the existing cold-review coverage stands, and the session runs step 3 of "Verification gates" where it applies, pushes with force-with-lease, and opens the pull request against `main`.
- R10. WHEN the rebase stops on a conflict, or the patch ID differs, THEN the rebased change needs cold-review coverage under rule 8 before the next push.
- R11. WHEN E3 item 2 lets a stacked build start, THEN the control session may start one with the prompt of E9; after the earlier one merges and the stacked session has handed off, it starts the continuing session (E9).
- R12. WHEN `origin` has a branch of the issue other than those E3 item 2 excludes, such as a stacked branch or the branch of a session building another pull request, THEN no stacked build starts, so at most one stacked branch exists per plan and none is based on a stacked branch (E3 items 2 and 8).
- R13. WHEN any of `AGENTS.md`, `CLAUDE.md`, `docs/agents/`, `docs/engineering/`, `docs/blueprint.md` or `.agents/skills/` differs between `Stacked main:` and `origin/main` at the rebase, THEN the rebased change needs cold-review coverage under rule 8 before the next push, whatever the patch ID (E3 item 6).
- R14. WHEN an issue lists this issue under `Parent items:` and names S in `Split entry:`, THEN the stacked session hands off without building (E3 item 2).

## 5. Invariants and safety rules

- No gate, cap, budget or authority rule changes. Rule 8's budget, the verification gates, GOVERNANCE "Merge rule" and the merge queue apply unchanged; S's cold-review rounds before P merges count toward S's budget, not a new one.
- The control session gains no authority. Starting an implementing session is already in its "Act or ask" condition 1 (`.agents/skills/control-session/SKILL.md` line 18).
- Prompts stay minimal: the only new word is `stacked`, as `plan-pr` already accepts the words "standing approval".
- A force push touches only S's own branch, and only before S's pull request exists. `main` keeps "block force pushes" (docs/agents/factory-implementation.md "Ruleset").
- No AGENTS.md hard safety rule is touched. No workflow, script, scenario, expected outcome or result changes.

## 6. Test map

The change is rule text with no code. Each test is a command in section 8 with its literal expected output. Boundary for every block test: a second copy, a missing line or any changed character fails it.

| Requirement | Test | Input | Expected |
|---|---|---|---|
| R1 to R10, R12 to R14 | T1 | `docs/agents/factory.md` on the head | each of the blocks E1 to E5 occurs exactly once |
| R1, R5, R2 | T2 | `.agents/skills/implement-plan/SKILL.md` on the head | each of the blocks E6 to E8 occurs exactly once |
| R11 | T3 | `.agents/skills/control-session/SKILL.md` on the head | block E9 occurs exactly once, and the next `## ` line after it is `## Deferred work in plans` |
| R4 | T4 | `CLAUDE.md` on the head | block E10 occurs exactly once |
| E3 place | T5 | `docs/agents/factory.md` on the head | the line that starts `   - Stacked pull requests.` comes after the line that starts `   - Split by scope.` and before the line that starts `   - A prompt names the skill`, with no line starting `   - ` between them |
| Replaced text gone | T6 | the four files | 0 occurrences of each of: `A prompt names the skill and the issue number; the session`, `The only input is the issue number. Derive`, `Open the pull request and carry it` |
| Timeline test | T7 | `node --test scripts/tests/timeline.test.mjs` | exit 0 |
| Scope | T8 | `git diff --name-only origin/main...HEAD` | exactly the four files of section 2 |
| Writing standards | T9 | the four files | no byte above 127 |
| Documentation checks | T10 | `npm run check:docs` | exit 0, and no warning on a line this pull request adds |

## 7. Deployment assumptions

- A1. A force-with-lease push to an agent's own non-`main` branch is accepted, which E3 item 6 needs after the rebase. Evidence: one probe from this planning session on 2026-12-04 at about 12:30Z, on a fresh push connection, idle: a commit pushed to `claude/705-plan-wip`, then a rewritten commit pushed with `--force-with-lease=claude/705-plan-wip:ff282b8af89b657e62083d98e08ae7a684dc3efb`, reported "(forced update)", and `git ls-remote` showed the new head `0d77e1303dba175e0895a7b69345dd61e24bf901`. The deletion of that branch afterwards was refused by the session proxy ("the remote end hung up unexpectedly"). One sample, from a Claude Code cloud session; a Codex session's push route is not tested. No offline test can cover it, so it is open question 2 until Hari accepts it by name.
- A2. The pull request API reports `state`, `draft`, `merged` and `head.sha`, which E3 items 2, 3 and 6 read. Evidence: the "Create a pull request" response schema, which "Get a pull request" reuses, lists `state` (enum `open`, `closed`), `draft` (boolean, not marked required), `merged`, `merged_at` and `head` with `sha` (https://docs.github.com/en/rest/pulls/pulls, read 2026-12-04 by a fetch subagent). `draft` is not marked required; the rule's condition "open and not a draft" reads a missing `draft` as not shown to be a non-draft, so the session hands off. Documentation, not a live read; it needs no decision.

## 8. Acceptance

Run from the repository root on the pull request branch after `git fetch origin main`. Save each block E1 to E10 of section 3 to `/tmp/e<n>.md`, without the code fences.

```bash
python3 - <<'EOF'
import pathlib, re
F = {"f": "docs/agents/factory.md", "i": ".agents/skills/implement-plan/SKILL.md",
     "c": ".agents/skills/control-session/SKILL.md", "m": "CLAUDE.md"}
t = {k: pathlib.Path(p).read_text() for k, p in F.items()}
e = {n: pathlib.Path(f"/tmp/e{n}.md").read_text().strip("\n") for n in range(1, 11)}
for n, k in [(1,"f"),(2,"f"),(3,"f"),(4,"f"),(5,"f"),(6,"i"),(7,"i"),(8,"i"),(9,"c"),(10,"m")]:
    print(f"E{n}", t[k].count(e[n]))
c = t["c"]; i = c.index(e[9]) + len(e[9])
print("T3", re.search(r"^## .+$", c[i:], re.M).group(0))
L = t["f"].split("\n")
a = next(n for n, l in enumerate(L) if l.startswith("   - Split by scope."))
s = next(n for n, l in enumerate(L) if l.startswith("   - Stacked pull requests."))
b = next(n for n, l in enumerate(L) if l.startswith("   - A prompt names the skill"))
print("T5", a < s < b, [l[:20] for l in L[a+1:b] if l.startswith("   - ")])
for x in ("A prompt names the skill and the issue number; the session",
          "The only input is the issue number. Derive", "Open the pull request and carry it"):
    print("T6", sum(v.count(x) for v in t.values()))
for p in F.values():
    print("T9", p, sum(1 for ch in pathlib.Path(p).read_bytes() if ch > 127))
EOF
node --test scripts/tests/timeline.test.mjs
git diff --name-only origin/main...HEAD
npm ci --ignore-scripts && npm run check:docs
```

Expected evidence:

- `E1 1` to `E10 1`, ten lines (T1, T2, T4).
- `T3 ## Deferred work in plans`.
- `T5 True ['   - Stacked pull re']`.
- `T6 0`, three times.
- `T9 <path> 0` for each of the four files.
- `node --test scripts/tests/timeline.test.mjs` exits 0 (T7).
- `git diff --name-only` prints exactly `.agents/skills/control-session/SKILL.md`, `.agents/skills/implement-plan/SKILL.md`, `CLAUDE.md` and `docs/agents/factory.md` (T8).
- `npm run check:docs` exits 0 and reports no warning on an added line (T10).

docs/agents/pull-requests.md "Verification gates" steps 1 and 3 do not apply: no file under `src/` or `tests/` or any other listed path changes. The cold review of rule 8 applies.

Size estimate (an estimate under AGENTS.md hard safety rule 11, 2026-12-04): 4 files, 20 added and 7 deleted lines, counted by `git diff --numstat` on a scratch worktree of the base commit with E1 to E10 applied by script. On that copy the acceptance script above printed the expected evidence, `node --test scripts/tests/timeline.test.mjs` passed 34 of 34, and `npm run check:docs` reported 5 warnings, none on an added line.

## 9. Sources

- Issue #705 body and control action 7411425187, read 2026-12-04.
- On the base commit: docs/agents/factory.md lines 7, 70 to 102 ("Authority reads"), 110 to 129 ("Item lifecycle"); docs/agents/pull-requests.md rules 8 and 12 and "Verification gates"; docs/agents/factory-implementation.md "Ruleset"; AGENTS.md "Skills", GOVERNANCE "Merge rule" and "Handoffs"; CLAUDE.md "Before opening a pull request"; `.agents/skills/implement-plan/SKILL.md`; `.agents/skills/control-session/SKILL.md`; `scripts/tests/timeline.test.mjs` lines 665 to 682.
- git 2.43.0 documentation, `Documentation/git-patch-id.txt` and `Documentation/git-rebase.txt` at tag `v2.43.0` of the git project (raw.githubusercontent.com/git/git/v2.43.0, read 2026-12-04; git-scm.com was not reachable from this session). patch-id: "A "patch ID" is nothing but a sum of SHA-1 of the file diffs associated with a patch, with line numbers ignored"; `--verbatim`: "Calculate the patch-id of the input as it is given, do not strip any whitespace"; `--stable`: "All whitespace within the patch is ignored". rebase: `--onto <newbase>` is the "Starting point at which to create the new commits".
- GitHub REST "Pull requests" page (https://docs.github.com/en/rest/pulls/pulls, read 2026-12-04): the `head` filter "in the format of user:ref-name or organization:ref-name", `state` values `open`, `closed`, `all`, and the response fields in A2.
- Scratch experiment in this session with git 2.43.0 (outside the repository; observation, not documentation): a stacked commit rebased with `git rebase --onto main <old base>` after its base branch gained two lines above it and merged with a merge commit kept the same `--verbatim` patch ID (`852bbf73...`), although line numbers and `index` lines changed. A whitespace-only change kept the `--stable` ID but changed the `--verbatim` ID. A change by the base branch on the line next to the stacked change made the rebase stop with a conflict.

External behaviour (plan-pr "Plan rules" rule 1): the plan relies on no Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour. It relies on git and GitHub behaviour, cited above. The documentation does not state that `index` lines are ignored by patch-id; that part rests on the scratch experiment only. If it were false, a clean rebase would show a changed patch ID and cost one extra focused review round; it cannot let a changed diff pass unreviewed.

## 10. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope. That includes these cases:

- On the implementation base, any text that E2, E4 to E8 or E10 replaces does not occur exactly once, the line that starts `   - Split by scope.` or `   - A prompt names the skill` is missing from docs/agents/factory.md, or `## Deferred work in plans` is missing from the control-session skill.
- A heading or bullet named "Stacked pull requests" already exists in any of the four files.

## 11. Plan-check answers

- (a) Steps whose effort scales with a number unknown at planning time: none in this pull request; the edits are fixed text. In the rule, the rebase conflicts and re-review are bounded by rule 8's existing cumulative budget for S's pull request; the rule adds no loop.
- (b) Where the plan is stricter than its parent plan: there is no parent plan. Against the issue body: child issues, and an S with its own child issue, are excluded (E3 item 2); any other unmerged work branch of the issue blocks a stacked build, which is stricter than "one stacked pull request at a time" because no rule names S's branch in advance (E3 item 2); a change to the governing documents between the last cold review and the rebase forces re-review (E3 item 6); S's pull request opens only after P merges (open question 1); the stacked session does not chase later heads of P but rebases once, after P merges, with a patch-ID test deciding re-review; and `CLAUDE.md` is added to the paths, because its review-diff command would otherwise review P's changes too.
- (c) Tests or checks that depend on code, data or behaviour neither on `main` nor in the pull request: the rule depends on A1 (force-with-lease accepted) and A2 (pull request fields). A1 is open question 2. A2 rests on GitHub's documentation. The patch-ID behaviour rests on git's documentation and the scratch experiment (section 9).

## 12. Deferred work

- Stacked builds for child issues of a split. Evidence: E3 item 2 excludes them, because their `Predecessor PRs:` check (docs/agents/factory.md line 123) requires every predecessor merged before implementing. Not on any verdict path; optional. Responsible: a later issue, if Hari wants it. No gate blocks on it.

## 13. Open questions for Hari

1. When the stacked pull request opens (check 7411785511 finding 1). This plan opens it only after the earlier one merges and S is rebased onto `main` (E3 items 4, 6 and 7). The issue's point 3 ("how that diff is defined while its base is unmerged") may assume it opens earlier. Recommended: as planned. It needs no change to the merge queue, to GitHub's base retargeting or to the ruleset, cannot merge first, and Codex reviews only S's own diff against `main`. Cost: hosted CI and Codex review of S start only after the earlier pull request merges. The alternative, opening S against the earlier pull request's branch, is not specified in this plan: that branch is unprotected, so S could be merged into it by mistake, and a retarget when the earlier branch is deleted is not verified here.
2. Accept A1 by name (check 7411785511 finding 2): the continuing session force-pushes S's own branch with `--force-with-lease`, before S's pull request exists. Evidence in section 7, one sample from a Claude Code session; the Codex route is untested. Recommended: accept. Without it, the rule needs a merge of `origin/main` into S instead of a rebase, which carries P's commits in S's history.
