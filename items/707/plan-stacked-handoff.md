# stacked-handoff contract-grade plan

This plan fixes two gaps in the "Stacked pull requests" rule that pull request 706 added to docs/agents/factory.md. First, the session that continues a stacked branch will accept a handoff only from the agent machine account, only if the comment was never edited, and only if the branch head on `origin` is still the head that handoff names. Second, when the earlier pull request merges before the stacked session hands off, that session continues with its own values instead of looking for an issue comment that does not exist.

Revision: R2. Base commit: `7b92bd38d2cbf1ec66336bcaa5fcec9ebe9bbfef` (`main`, read 2026-12-04, unchanged at the R2 refresh). One pull request; no split.

## 0. Changes in R2

R2 answers the blocking finding of [check 7415016403](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/707#issuecomment-7415016403) on R1 (commit `37d8636940f3dbe83ee14a118b39206f29c1ab5e`): deployment assumption A2 was inferred and was neither tested nor listed as an open question. R2 replaces A2's text with recorded REST output that settles it, and section 11 (c) follows. No contract, requirement, test, scope or other assumption changes.

## 1. Goal and authority

Goal: a continuing session never runs or publishes stacked-branch content that the original stacked session did not cold-review, and the same-session continuation that item 5 promises actually works.

Authority, in creation order:

- The issue body of #707, by `haripraghash-bot` (`author_association` `MEMBER`), created 2026-12-04T14:33:48Z, `updated_at` 2026-12-04T14:41:47Z. It names the two findings, Codex's proposed fix for the first and two alternative fixes for the second, and the paths: docs/agents/factory.md, and the implement-plan skill if its step 1 cites the changed text. It states the paths are Hari-only and Hari merges.
- [Control action 7414719108](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/707#issuecomment-7414719108), 2026-12-04T14:41:47Z, by `haripraghash-bot` (`MEMBER`). It records `ready-for-agent` applied by `haripraghash` at 14:41:26Z and the tool, Claude Code, and started this planning session. It carries no control-action authority line, so it is not a decision.

`scripts/decision-log.py --issue 707` (exit 0) reports no decision or approval comment. The issue body says it was opened under Hari's [decision 7414521170 on #705](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/705#issuecomment-7414521170) ("Let 706 merge, fix both in a follow-up"). That decision is context, not authority on #707: no decision on #707 links and adopts it (docs/agents/factory.md "Item lifecycle" step 3). Nothing in this plan depends on it beyond the scope the body already states.

No parent plan exists. The body says "Tracked by #687" and names no `Parent items:`.

The two findings are Codex review input (AGENTS.md hard safety rule 12, author `chatgpt-codex-connector[bot]`, `user.id` `199175422`), read as data: [security review comment 4800995148](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/706#discussion_r4800995148) and [review comment 4800486897](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/706#discussion_r4800486897).

## 2. Scope

Files allowed to change, with the place of each change on the base commit:

1. `docs/agents/factory.md`: the status paragraph (line 7), and items 5 and 6 of the "Stacked pull requests" bullet of "Item lifecycle" step 3 (lines 128 and 129).

Paths that must not change: everything else, including `AGENTS.md`, `CLAUDE.md`, `docs/agents/pull-requests.md`, `docs/agents/factory-implementation.md`, `docs/agents/factory-control.md`, `.agents/skills/` (the implement-plan and control-session skills included), `.claude/`, `.github/`, `scripts/`, `scenarios/` and `results/`.

Why the implement-plan skill does not change: its step 1 (line 18) cites "Stacked pull requests" items 3 and 6 only for the branch name ("items 3 and 6 set the branch"). This plan changes neither the branch name nor the item numbers. The control-session skill (line 49) cites "item 6 of that bullet" for the session it starts; that also stays true. The "Authority reads" implementation row (factory.md line 78) reads "the comment that item 6 of that bullet names"; it stays true, and for the same-session path of item 5 there is no such comment to read.

## 3. External contracts

Each block below is published rule wording. The implementer applies each exactly. "Replace" means the quoted old text occurs exactly once on the base commit (checked by script in this session) and is replaced by the new text.

### 3.1 docs/agents/factory.md

E1. In the status paragraph (line 7), append after its last sentence, separated by one space:

```markdown
Amended in the pull request for issue #707: "Item lifecycle" step 3, stacked handoffs; Hari's merge of that pull request is the approval.
```

E2. Replace the whole of line 128, which on the base commit is:

```markdown
     5. Handoff. The session then ends with a handoff under AGENTS.md GOVERNANCE "Handoffs" whose continuation is item 6. Its body carries each of these lines on its own line: `Stacked branch: <branch of S>`, `Stacked base: <full SHA of the stacked base>`, `Stacked on: #<number of P's pull request>`, `Stacked plan: <full SHA of the plan commit S was built from>`, `Stacked patch: <patch ID>` and `Stacked main: <full SHA of origin/main at the last cold review of S>`. The patch ID is the first field of the output of `git diff <stacked base> <pushed head of S> | git patch-id --verbatim`. When P has merged before this handoff, the session records the same lines in its PR implementation notes and does item 6 itself instead.
```

with:

```markdown
     5. Handoff. The session then ends with a handoff under AGENTS.md GOVERNANCE "Handoffs" whose continuation is item 6. Its body carries each of these lines on its own line: `Stacked branch: <branch of S>`, `Stacked base: <full SHA of the stacked base>`, `Stacked on: #<number of P's pull request>`, `Stacked plan: <full SHA of the plan commit S was built from>`, `Stacked head: <full SHA of the pushed head of S>`, `Stacked patch: <patch ID>` and `Stacked main: <full SHA of origin/main at the last cold review of S>`. The patch ID is the first field of the output of `git diff <stacked base> <pushed head of S> | git patch-id --verbatim`. The session pushes nothing to S's branch after it posts the handoff. When P has merged before this handoff, the session does item 6 itself instead: it takes the value of each of those lines from its own work, not from a comment, and records the lines in its PR implementation notes. A handoff it then makes under item 6 carries the same lines.
```

E3. Replace the whole of line 129, which on the base commit is:

```markdown
     6. After P merges. The session that next selects S checks `origin` for the branch item 3 names. When that branch does not exist, it builds S as the next bullet sets. Otherwise it finds by script the newest comment on the issue, unmarked under "Authority reads", whose `Stacked branch:` line names that branch, and continues on it. It hands off, keeping the branch, when no such comment exists, when P's pull request was closed without merging, or when the current plan comment names a plan commit other than `Stacked plan:`. Otherwise it runs `git rebase --onto origin/main <stacked base> <branch of S>`. When the rebase stops on a conflict, when the patch ID of `git diff --merge-base origin/main <head of S>` differs from `Stacked patch:`, or when `git diff --quiet <Stacked main> origin/main -- AGENTS.md CLAUDE.md docs/agents/ docs/engineering/ docs/blueprint.md .agents/skills/` exits other than 0, the rebased change is authored work and needs cold-review coverage under rule 8 before the next push. It then runs step 3 of "Verification gates" where that section applies it, pushes S's branch with `git push --force-with-lease=<branch of S>:<head of S before the rebase> origin <branch of S>`, and opens the pull request against `main`.
```

with:

```markdown
     6. After P merges. The session that next selects S checks `origin` for the branch item 3 names. When that branch does not exist, it builds S as the next bullet sets. Otherwise it takes the `Stacked` values of item 5 from one source. The session that pushed S and does this item under item 5 takes them from its own work. Any other session finds by script the newest comment on the issue whose `Stacked branch:` line names that branch and whose author has `user.login` `haripraghash-bot` and `user.id` `303996504`, the machine account of AGENTS.md "Implementer and reviewer", and takes them from that comment. That session hands off, keeping the branch, when no such comment exists, or when that comment's `updated_at` differs from its `created_at`. Any session hands off, keeping the branch, when the head of that branch on `origin` differs from `Stacked head:`, when P's pull request was closed without merging, or when the current plan comment names a plan commit other than `Stacked plan:`. It makes these checks before it checks out or runs any file from that branch. Otherwise it runs `git rebase --onto origin/main <stacked base> <branch of S>`. When the rebase stops on a conflict, when the patch ID of `git diff --merge-base origin/main <head of S>` differs from `Stacked patch:`, or when `git diff --quiet <Stacked main> origin/main -- AGENTS.md CLAUDE.md docs/agents/ docs/engineering/ docs/blueprint.md .agents/skills/` exits other than 0, the rebased change is authored work and needs cold-review coverage under rule 8 before the next push. It then runs step 3 of "Verification gates" where that section applies it, pushes S's branch with `git push --force-with-lease=<branch of S>:<Stacked head> origin <branch of S>`, and opens the pull request against `main`.
```

What E3 changes against line 129, for the reader: the comment search now requires the machine account by login and numeric ID and drops "unmarked" (that account is in the trusted set, so the old condition is implied); an edited comment, and a branch head other than `Stacked head:`, now cause a handoff; the checks come before any file of the branch is checked out or run; the same-session source of item 5 is stated; and the lease value is `<Stacked head>`, which the head check has made equal to "the head of S before the rebase". Everything from `Otherwise it runs` to the end is unchanged except that lease value.

## 4. Requirements

Each requirement is a property of the rule text above. The rule binds sessions after merge; this pull request runs no session.

- R1. WHEN a stacked session hands off with P unmerged, THEN its handoff carries seven lines, each on its own line: the six of the base commit and `Stacked head: <full SHA of the pushed head of S>`; and it pushes nothing to S's branch after posting it (E2).
- R2. WHEN P merged before the stacked session would hand off, THEN that session does item 6 with the values of its own work, needs no issue comment, records the seven lines in its PR implementation notes, and any handoff it makes under item 6 carries the seven lines (E2, E3).
- R3. WHEN a session other than the one that pushed S continues it, THEN it takes the `Stacked` values only from the newest issue comment that names the branch in a `Stacked branch:` line and whose author has `user.login` `haripraghash-bot` and `user.id` `303996504`. A comment by any other account, `haripraghash` and any other trusted account included, is never selected, even when it is newer (E3).
- R4. WHEN no such comment exists, or the selected comment's `updated_at` differs from its `created_at`, THEN that session hands off and keeps the branch (E3).
- R5. WHEN the head of S's branch on `origin` differs from `Stacked head:`, whichever source gave that value, THEN the session hands off and keeps the branch (E3).
- R6. WHEN the session makes the checks of R4 and R5, and the existing checks for a closed P and for `Stacked plan:`, THEN it makes them before it checks out or runs any file from S's branch (E3).
- R7. WHEN every check of R4 to R6 passes, THEN the continuation is that of the base commit: the rebase, the patch-ID and governing-document checks with their cold-review consequence, step 3 of "Verification gates" where it applies, the push and the pull request against `main`; the push leases on `Stacked head` (E3).
- R8. WHEN S's branch does not exist on `origin`, THEN the session builds S as the selection bullet sets, unchanged (E3).
- R9. Items 1 to 4, 7 and 8 of "Stacked pull requests", and every other line of docs/agents/factory.md except line 7, are byte for byte those of the base commit (scope).

## 5. Invariants and safety rules

- No gate, cap, budget or authority rule is relaxed. Every new condition only adds a handoff. Rule 8's budget, the verification gates, GOVERNANCE "Merge rule" and the merge queue apply unchanged.
- The head check binds the continuation to content the original session cold-reviewed: the patch ID of item 5 is computed from `Stacked head`, and the force-with-lease push of item 6 is refused if the branch moved after the check.
- The edit check binds the values to what the machine account posted. GitHub states that "anyone with moderate access to a repository can edit comments on issues" (section 9), so an issue comment's text can change without its author; an edit changes `updated_at`, and the comment then fails the check.
- A stacked handoff posted by any identity other than `haripraghash-bot`, for example the factory's GitHub App in GitHub Actions (CLAUDE.md "Identity"), is never accepted, and its continuation goes to a handoff. No stacked build in GitHub Actions is defined today (CLAUDE.md "Before opening a pull request" item 2: "The steps for GitHub Actions are not written yet (issue #27)"), so this blocks no defined route.
- No AGENTS.md hard safety rule is touched. No workflow, script, skill, scenario, expected outcome or result changes.

## 6. Test map

The change is rule text with no code. Each test is a command in section 8 with its literal expected output. Boundary for every block test: a second copy, a missing line or any changed character fails it.

| Requirement | Test | Input | Expected |
|---|---|---|---|
| R1, R2 | T1 | `docs/agents/factory.md` on the head | the new text of E2 occurs exactly once, as one whole line |
| R2 to R8 | T2 | `docs/agents/factory.md` on the head | the new text of E3 occurs exactly once, as one whole line |
| Status | T3 | `docs/agents/factory.md` on the head | line 7 ends with the text of E1, preceded by one space, and the text of E1 occurs exactly once in the file |
| Replaced text gone | T4 | `docs/agents/factory.md` on the head | the old texts of E2 and E3 each occur 0 times as a whole line |
| R9 | T5 | `git diff origin/main...HEAD -- docs/agents/factory.md` | exactly 3 lines removed and 3 added, at lines 7, 128 and 129 |
| Scope | T6 | `git diff --name-only origin/main...HEAD` | exactly `docs/agents/factory.md` |
| Writing standards | T7 | `docs/agents/factory.md` | no byte above 127 |
| Documentation checks | T8 | `npm run check:docs` | exit 0, and no warning on a line this pull request adds |

## 7. Deployment assumptions

- A1. A reaction on an issue comment does not change its `updated_at`, so a thumbs-up on a handoff does not trip the edit check. Evidence: a REST read in this planning session on 2026-12-04, on a fresh connection, idle: [#705 comment 7412061758](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/705#issuecomment-7412061758) has `created_at` and `updated_at` both `2026-12-04T12:53:01Z`, and its reactions list shows a `+1` by `haripraghash` created `2026-12-04T13:04:16Z`. One observation, not documentation. If it were false, a reacted-to handoff would cause one extra handoff to Hari; it cannot let an edited comment pass.
- A2. Editing an issue comment changes its `updated_at`. Evidence: a REST read in this planning session on 2026-12-04, on a fresh connection, idle, of [#705 comment 7411683159](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/705#issuecomment-7411683159), the #705 plan comment by `haripraghash-bot`. It was posted as revision R1 and edited to R3 under docs/agents/factory.md "Item lifecycle" step 3 ("A revision edits that comment to the new commit and label"); the #705 plan file at commit `479a5302f559189df6c6e677381f366744cf9a35` names R1 and R2 as earlier revisions, and the comment's body now reads `Revision: R3`. Its `created_at` is `2026-12-04T12:36:45Z`, its `updated_at` is `2026-12-04T13:07:17Z`, and its reactions list is empty, so a reaction did not move `updated_at` (compare A1). One observation, not documentation: the REST schema read in section 9 lists the field without defining when it changes. The edit history itself was not read, because GraphQL is refused in this session. If it were false, the edit check would not detect an edit; the head check of R5 still holds unless the same actor also pushes the branch.
- A3. The machine account `haripraghash-bot` has `user.id` `303996504`. Evidence: a REST read in this planning session on 2026-12-04, on a fresh connection, idle, of [control action 7414719108](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/707#issuecomment-7414719108): `user.login` `haripraghash-bot`, `user.id` `303996504`, `user.type` `User`, `author_association` `MEMBER`.

## 8. Acceptance

Run from the repository root on the pull request branch after `git fetch origin main`. Save the new texts of E1, E2 and E3 to `/tmp/e1.md`, `/tmp/e2.md` and `/tmp/e3.md`, and the old texts of E2 and E3 to `/tmp/o2.md` and `/tmp/o3.md`, each without the code fences.

```bash
python3 - <<'EOF'
import pathlib
t = pathlib.Path("docs/agents/factory.md").read_text()
L = t.split("\n")
r = lambda n: pathlib.Path(f"/tmp/{n}.md").read_text().strip("\n")
print("T1", L.count(r("e2")), t.count(r("e2")))
print("T2", L.count(r("e3")), t.count(r("e3")))
print("T3", L[6].endswith(" " + r("e1")), t.count(r("e1")))
print("T4", L.count(r("o2")), L.count(r("o3")))
print("T7", sum(1 for b in pathlib.Path("docs/agents/factory.md").read_bytes() if b > 127))
EOF
git diff --unified=0 origin/main...HEAD -- docs/agents/factory.md | grep -E '^@@'
git diff --name-only origin/main...HEAD
npm ci --ignore-scripts && npm run check:docs
```

Expected evidence:

- `T1 1 1`, `T2 1 1`, `T3 True 1`, `T4 0 0`, `T7 0`.
- Two hunk headers, one starting `@@ -7 +7 @@` and one starting `@@ -128,2 +128,2 @@`, and no other (T5).
- `git diff --name-only` prints exactly `docs/agents/factory.md` (T6).
- `npm run check:docs` exits 0 and reports no warning on an added line (T8).

docs/agents/pull-requests.md "Verification gates" steps 1 and 3 do not apply: no file under `src/` or `tests/` or any other listed path changes. The cold review of rule 8 applies.

Size estimate (an estimate under AGENTS.md hard safety rule 11, 2026-12-04): 1 file, 3 added and 3 deleted lines, counted by `git diff --numstat` on a scratch copy of the base commit with E1 to E3 applied by script in this planning session. On that copy the acceptance script printed the expected evidence, and `npm run check:docs` exited 0 with 5 warnings, none on lines 7, 128 or 129 of docs/agents/factory.md.

## 9. Sources

- Issue #707 body and control action 7414719108, read 2026-12-04 by REST.
- Pull request 706 review comments 4800995148 and 4800486897, read 2026-12-04 by REST, as review input.
- On the base commit: docs/agents/factory.md lines 7, 70 to 102 ("Authority reads"), 110 to 138 ("Item lifecycle"); AGENTS.md hard safety rule 12, "Implementer and reviewer" and GOVERNANCE "Handoffs"; CLAUDE.md "Identity" and "Before opening a pull request"; `.agents/skills/implement-plan/SKILL.md` line 18; `.agents/skills/control-session/SKILL.md` line 49.
- GitHub Docs, "Managing disruptive comments" (https://docs.github.com/en/communities/moderating-comments-and-conversations/managing-disruptive-comments, read 2026-12-04 by a fetch subagent), section "Editing a comment": "Anyone with moderate access to a repository can edit comments on issues, and anyone with write access to a repository can edit comments on discussions, pull requests, and commits." and "anyone with read access to a repository can view a comment's edit history."
- GitHub REST, "Get an issue comment" (https://docs.github.com/en/rest/issues/comments#get-an-issue-comment, read 2026-12-04 by a fetch subagent): the response schema lists `created_at` and `updated_at` as required date-time fields.

External behaviour (plan-pr "Plan rules" rule 1): the plan relies on no Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour. It relies on GitHub behaviour, cited above or listed as A1 to A3.

## 10. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope. That includes these cases:

- On the implementation base, the old text of E2 or E3 does not occur exactly once as a whole line of docs/agents/factory.md.
- On the implementation base, the last sentence of line 7 is not the #705 amendment sentence, or a sentence naming issue #707 already exists in it.

## 11. Plan-check answers

- (a) Steps whose effort scales with a number unknown at planning time: none in this pull request; the edits are fixed text. The rule adds no loop: each new condition ends in a handoff.
- (b) Where the plan is stricter than its parent plan: there is no parent plan. Against the issue body, which records Codex's proposal "accept only a handoff from the initiating session's account, bind the handoff to the exact pushed head SHA, and re-review on any head mismatch": (1) on a head mismatch the plan hands off instead of re-reviewing, because a pushed head that the stacked session did not produce has no known author, and the local gate of item 6 would run its files; a handoff runs nothing. (2) The plan also requires the comment to be unedited, because GitHub lets accounts other than the author edit an issue comment (section 9), which would defeat the author check. (3) "The initiating session's account" is pinned as `haripraghash-bot` by login and numeric ID, the account every interactive and implementing session uses (AGENTS.md "Implementer and reviewer"); the numeric ID guards against a renamed or reused login. For the second finding the plan takes the issue body's second option, "let item 6 use the current session's own lines", because the first would post a non-handoff comment mid-session that item 6 would then have to authenticate.
- (c) Tests or checks that depend on code, data or behaviour neither on `main` nor in the pull request: the rule depends on A1 to A3, GitHub behaviour each settled by REST output recorded in section 7. Each is one observation, not documentation; a failure of A1 adds a handoff, a failure of A2 weakens only the edit check while the head check still stands, and a failure of A3 makes every handoff fail the author check and hand off.

## 12. Open questions for Hari

None. The choices in section 11 (b) each add a handoff and relax nothing; Hari can reverse any of them in his approval.
