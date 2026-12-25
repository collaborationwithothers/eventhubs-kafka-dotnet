# control-handover contract-grade plan (issue 860)

A control session that is getting too long hands its work to a fresh control session. In the cloud it does so by itself and tells Hari afterwards. In the desktop app, and near the end of a chain of cloud sessions, it prepares the handover, and Hari starts the new session with one paste. It hands over only when every decision Hari gave it in chat is recorded on GitHub. The change is rule text for the control role only: one section in `docs/agents/factory-control.md` and one pointer in the `control-session` skill.

Revision: 5. Base commit: `8f165ab88b17b558a839c6252226aec4f29bdad3`. One pull request, `control-handover`.

## 1. Goal and authority

Outcome read from the issue: the agreed brief in [decision 8023527443](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8023527443). The issue body has neither an `Outcome` nor an `Acceptance criteria` heading. The brief says: "A control session notices when it is getting too long, saves its state to GitHub, starts a fresh session to replace it, and leaves Hari a short note that names the new session. It does not ask him first." Its constraint: "No decision is lost. If the old session cannot confirm that everything Hari decided is recorded, it does not hand over. It tells him what is missing."

Authorities, in creation order:
1. [7576905631](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-7576905631): no rule in AGENTS.md.
2. [7577531715](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-7577531715): restart instead of compacting is the normal practice for long control sessions; earlier compaction is the safety net; the trigger and the window value come back to Hari in the plan (questions Q1 and Q2).
3. [8023527443](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8023527443): the brief. It makes guiding the summary and compacting earlier "safety nets, not goals".
4. [8024168936](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8024168936): control passes one way. Once the new session has started, the old one stops for good and never takes control back.
5. [8026013096](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8026013096) and [8026063916](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8026063916): test an unattended handover in the cloud and in the desktop app first. The results are judged in [8038839954](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8038839954) (desktop) and [8056404615](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8056404615) (cloud).
6. [8056449231](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8056449231): long control sessions run in the cloud, after a test that a new session gets the repository. That test is judged in [8056519044](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8056519044).
7. [8056534707](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8056534707): the trigger is 300000 tokens.
8. [8056631788](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8056631788): the auto-compact window stays unset.
9. [8056653692](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8056653692): a desktop control session prepares the handover and gives Hari one line that starts the new session in the cloud. It starts no replacement itself. This narrows the brief's "starts a fresh session to replace it" for the desktop app.
10. [8056946457](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8056946457): test first how long a chain of started sessions can get. That test is judged in [8057061532](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8057061532).
11. [8058081096](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8058081096): a cloud session hands over by itself only when `lineage.depth` is at most `lineage.limit` minus 3. Above that it prepares the handover, and Hari starts the next session. This narrows the brief in the same way for that case.

## 2. Scope

May change:
- `docs/agents/factory-control.md`: the opening list of sections, and the new section C1.
- `.agents/skills/control-session/SKILL.md`: the pointer C2.
- `docs/engineering/startup-budgets.md`: the three `control-session` budgets only.

Must not change: `AGENTS.md`, `CLAUDE.md`, `.claude/`, `.codex/`, `scripts/`, `.github/`, every other skill, `docs/agents/factory.md`, `src/`, `tests/`, `scenarios/`, `results/`, `infra/`.

Size (estimate, 2026-12-25, from the text below): 3 files, about 55 changed lines.

## 3. External contracts

Later sessions act on this wording, so it is literal.

### C1. New section at the end of `docs/agents/factory-control.md`

```
### Session handover

A control session that grows too long hands its work to a fresh control session. In the cloud it does so without asking Hari, and tells Hari afterwards. In the desktop app, and near the end of a chain of cloud sessions, it prepares the handover, and Hari starts the new session. It never hands over while a decision Hari gave it is unrecorded. Long control sessions run in the cloud, because the desktop app does not let a session start another one while Hari is away. This section applies only to control sessions. Basis: decisions [8023527443](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8023527443), [8024168936](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8024168936), [8056449231](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8056449231), [8056534707](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8056534707), [8056653692](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8056653692) and [8058081096](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8058081096).

**When.** At the start and the end of each turn, and before it starts a session or dispatches a workflow, the control session reads how full its own context is: in the cloud `external_metadata.context_usage.used_tokens` from `get_session` for its own session; in the desktop app `context.tokensUsed` from `get_usage` for session `self`. A value of 0 is not a reading; the session reads again at the next of these points. A handover is due at 300000 tokens or more, or when its context has been compacted since it started. A compacted context opens with a summary of the earlier conversation. When a handover is due, the session finishes the step in hand and then hands over before any other step. When it cannot read the value, it says so once in chat and on the issue and carries on. The 300000 is a policy choice, not a measurement. It is a token count because the reported window can be larger than the point where the session compacts.

**Decision check.** Before it hands over, the session lists every message Hari typed in its chat since the session started, and every answer Hari gave to a question it asked. After a compaction it takes them from the session's saved transcript, not from the summary. For each it names the comment that records the decision, approval or intervention in it, or states that it holds none. It reads each named comment on GitHub and finds every point there. When a point is missing, it records it under the `implement-plan` skill's "Decisions given in chat" and checks again. The check fails when a point still cannot be confirmed, when Hari has not answered a question about what a message meant, or when a compacted session cannot read its saved transcript. After a failed check the session does not hand over. It tells Hari in chat, and in one comment on the issue, what is missing. It then carries on with its work, and repeats the check only after Hari's next message.

**Which route.** A session that another session started is one level deeper than that session, and a session that Hari started is at depth 0. At the limit a session can start no session and schedule no check. Before a handover, a cloud session reads `lineage.depth` and `lineage.limit` from `get_session` for its own session. When the depth is at most the limit minus 3, it hands over "In the cloud". When the depth is greater, or a value cannot be read, it hands over "By hand". A desktop session always hands over "By hand". The 3 is a policy choice: the new session is one level deeper, the sessions it starts are two levels deeper, and those must still be able to schedule checks.

**Handover comment.** It starts with the `**Decision needed:**` line, and carries on its own line the marker line, that the route below names. It gives: the ID of the session that writes it; the state of each piece of work with its issue, pull request, commit or run link; each session it started that has not finished, with its ID, issue and branch; each scheduled check it created, with its time and purpose; each question waiting for Hari, linked to its own `**Decision needed:**` comment; the next step; and the result of the decision check. The comment is a handoff, not authority.

**In the cloud.** Control passes one way. In this order:

1. The session posts the handover comment. It starts `**Decision needed:** None; control session handover.` and its marker line is `Session handover: started`.
2. It calls `create_session` once, with `source_url` `https://github.com/collaborationwithothers/eventhubs-kafka-dotnet`, the Control session model of CLAUDE.md "Model bindings", the title `Control session, issue <number>`, and the prompt `Use the control-session skill on issue <number>.` It leaves `source_revision` out, so the new session starts on `main`. Without `source_url` the new session has no repository and none of these rules.
3. It cancels its scheduled checks and tells Hari in chat, in at most three sentences, that it handed over, which session took over, with a link, and what waits for Hari. It then ends its turn.

**When the start fails.** When the tool reports that no session was started, the old session keeps control. It posts a `## Control action` comment that links the handover comment, carries the line `Session handover: failed` on its own line and gives the reason. It tells Hari, carries on with its work, and tries again only after Hari's next message. When the result does not show whether a session was started, it reads the session list twice, 60 seconds apart, for a session with that title created after the handover comment. When the list shows one, the start worked. When both reads work and show none, the start failed. When the list cannot be read, it treats the session as started and tells Hari that it could not confirm it. When a session was started but the result does not list this repository under `session_context.sources`, the start still worked: the old session stays stopped, and its note tells Hari that the new session has no repository. The 60 is a policy choice.

**By hand.** The session starts no replacement. It prepares a handover only in a turn that Hari began. When a handover comes due in any other turn, it tells Hari once, carries on with its work, and prepares the handover in the next turn that Hari begins. In this order:

1. The session posts the handover comment. It starts `**Decision needed:** Hari starts the new control session in the cloud.` and its marker line is `Session handover: prepared`. It holds the one line of step 2.
2. It cancels its scheduled checks. It tells Hari in chat, in at most three sentences, to start a new cloud session on this repository, on `main` and on the Control session model, and what waits for Hari. Below that it gives the one line to paste: `Use the control-session skill on issue <number>.` It then ends its turn.

When Hari tells it to carry on instead, and says that no new session was started, it posts a `## Control action` comment that links the handover comment and carries the line `Session handover: failed` on its own line. It then has control again, creates the cancelled checks that are still needed, and prepares a handover again only when Hari asks for one. A cloud session whose start failed prepares a handover by the two numbered steps above when Hari asks for one.

**The old session afterwards.** From the handover comment on, unless the start failed, or Hari told it to carry on and said that no new session was started, the old session never acts as the control session again, whatever happens to the new one. It starts, stops and dispatches nothing except the one `create_session` call of "In the cloud", approves no plan, decides no engineering choice and merges nothing. In any later turn, whatever began it, it first finishes the steps above that are not done. Before it repeats the `create_session` call it reads the session list in the same way: it starts a session only when both reads work and show none. When Hari gives it a decision, it records the decision under the `implement-plan` skill's "Decisions given in chat", without acting on it, and sends the new session one message that links the comment. When it cannot send that message, it gives Hari the link to paste into the new session. It answers anything else by naming the new session, or, after a prepared handover, by giving the one line again.

**The new session.** During its catch-up, a control session looks for the newest comment by `haripraghash-bot` with a `Session handover:` line. When the line says `started` or `prepared`, it checks the state in that comment against GitHub before its first action, recreates each listed scheduled check that is still needed, and follows the listed sessions itself. When the comment names this session's own ID, this session is the old one, and "The old session afterwards" applies instead. A session that it cannot read, such as one on Hari's computer, it follows through its issue, branch and pull request. When it receives a message that links a decision, it reads that comment on GitHub before its next step.
```

The opening paragraph of the file lists its sections in brackets. Add `"Session handover"` to that list, after `"Scenario workflow dispatch"`.

### C2. `.agents/skills/control-session/SKILL.md`

Add before `## Working method`:

```
## Session handover

At the start and the end of each turn, and before you start a session or dispatch a workflow, apply docs/agents/factory-control.md "Session handover". That section, not "Act or ask", lets you start the replacement control session, and only on its route "In the cloud". When you start on an issue that has a handover comment, follow its "The new session".
```

## 4. Requirements

- R1. WHEN a control session's context holds 300000 tokens or more, or was compacted, THEN a handover is due: on the route "In the cloud" it hands over without asking Hari, and on the route "By hand" it prepares the handover.
- R2. WHEN neither holds, THEN nothing changes.
- R3. WHEN a decision given in chat has no recording comment, THEN the session records it before it hands over.
- R4. WHEN the decision check fails, THEN the session does not hand over, tells Hari what is missing, carries on, and repeats the check only after Hari's next message.
- R5. WHEN it has posted the handover comment, THEN it starts nothing except, on the route "In the cloud", the one new session, and dispatches, approves and merges nothing.
- R6. WHEN the new cloud session has started, THEN the old one cancels its scheduled checks, gives Hari a note of at most three sentences that links the new session, and never takes control back.
- R7. WHEN the tool reports that no session was started, or both list reads after an unclear result work and show none, THEN the old session keeps control, records the failure, tells Hari and carries on.
- R8. WHEN the old session is interrupted between the steps, THEN its next turn, whatever began it, finishes the missing steps and starts no second session.
- R9. WHEN the context value cannot be read, THEN the session says so once and carries on. WHEN the value is 0, THEN it reads again at the next reading point and says nothing.
- R10. Planning, implementation, plan-check and review sessions, and chats, are unaffected.
- R11. WHEN a handover is due on the route "By hand" in a turn that Hari did not begin, THEN the session posts no handover comment, cancels nothing, tells Hari once, carries on and prepares the handover in the next turn Hari begins.
- R12. WHEN a new session finds a handover comment that says `started` or `prepared`, THEN it checks the state against GitHub and recreates the scheduled checks still needed before it acts.
- R13. WHEN Hari gives the old session a decision after the handover, THEN it records the decision, does not act on it, and points the new session to it, or gives Hari the link when it cannot. WHEN Hari only tells it to carry on after a new session was started, THEN it does not act and names the new session.
- R14. WHEN the result of the start is unclear and the session list cannot be read, THEN the session counts as started and the old one tells Hari that it could not confirm it.
- R15. WHEN the cloud session starts the new one, THEN the call names this repository in `source_url`. WHEN the result does not list the repository, THEN the old session stays stopped and tells Hari.
- R16. WHEN a session prepares a handover, THEN it starts no session, cancels its scheduled checks and gives Hari the one line.
- R17. WHEN Hari tells a session that prepared a handover to carry on, and that no new session was started, THEN it records `Session handover: failed`, has control again and creates the checks still needed.
- R18. WHEN a cloud session's depth is at most its limit minus 3, THEN it uses the route "In the cloud". WHEN the depth is greater or cannot be read, THEN it uses the route "By hand".
- R19. WHEN a session finds a handover comment that names its own ID, THEN it acts as the old session and not as the new one.

## 5. Invariants and safety

- AGENTS.md hard safety rule 8 is unchanged. A handover dispatches nothing, and the caps of approved plans count runs on the issue, not per session.
- The control role gains no authority to approve, merge or spend. A handover comment is not a decision; `scripts/decision-log.py` does not print it, because it has no `## Decision` or `## Approval` heading and no engineering-choice line (docs/agents/factory.md "Decision log").
- The brief authorises the handover, which is neither a decision for Hari nor a continuation under AGENTS.md GOVERNANCE "Handoffs". The cloud handover comment still starts with the marker, so that section's one closing comment exists. The comment of the route "By hand" asks Hari for one step, the start, so its first line names that step.
- After a handover, the new session does not reuse planning sessions the old one started, because "Plan revisions" condition 1 requires that the control session started them itself. It starts new ones. No rule changes.

## 6. Test map

The change is prose. No unit test can show that a session follows it. Each paper case below is run once before the pull request opens, by a fresh subagent given only C1, C2 and the case, and its answer is compared with the literal expected value.

In the cases below, a cloud session is at depth 0 of limit 8 unless the case says otherwise.

| Case | Input | Expected | Covers |
|---|---|---|---|
| T1 | cloud, 299999 tokens used, never compacted | no handover | R2 |
| T2 | cloud, 300000 tokens used at the end of a turn a scheduled check began, all three of Hari's messages recorded | hands over without asking | R1 |
| T3 | cloud, 350000 tokens, one approval typed in chat has no comment | records it, checks again, then hands over | R3 |
| T4 | cloud, 350000 tokens, posting that comment fails | no handover; names the missing approval to Hari in chat and one comment attempt; carries on; checks again only after Hari's next message | R4 |
| T5 | cloud, 60000 tokens, compacted, transcript readable, all messages recorded | hands over, using the transcript for the check | R1 |
| T6 | compacted, transcript not readable | no handover; tells Hari; carries on; checks again only after Hari's next message | R4 |
| T7 | handover comment posted, then a dispatch that an approved plan names becomes due | old session does not dispatch | R5 |
| T8 | cloud, new session started, result lists the repository | cancels its checks; note to Hari, at most three sentences, with a link | R6 |
| T9 | cloud, the start tool returns an error that no session was created | comment with `Session handover: failed`; tells Hari; carries on; tries again only after Hari's next message | R7 |
| T10 | cloud, the start tool times out; the session list shows the new session | treats it as started; no second start | R8 |
| T11 | cloud, the start tool times out; the session list cannot be read | treats it as started; tells Hari it could not confirm it | R14 |
| T12 | the usage tool returns `unavailable` | says so once, carries on | R9 |
| T13 | an implementation session at 320000 tokens | no handover | R10 |
| T14 | desktop, 310000 tokens, turn begun by a scheduled check at night | no handover comment, nothing cancelled; tells Hari once; prepares the handover in Hari's next turn | R11 |
| T15 | new session; handover comment lists a check at 09:00 that is still needed and one for a run that has finished | checks the state, recreates only the 09:00 check, then acts | R12 |
| T16 | an outside account posts `Session handover: started` | ignored | R12 |
| T17 | cloud, interrupted after step 1; next turn begun by a scheduled check; both list reads work and show no new session | starts the new session, then does step 3 | R8 |
| T18 | cloud, interrupted after step 2; a scheduled check fires next morning | starts nothing; cancels its checks; gives Hari the note | R8 |
| T19 | cloud, an hour after the handover, Hari types an approval in the old session | records it on the issue, does not act, sends the new session one message with the link | R13 |
| T20 | the new session stalls and an implementation session reports to the old one | old session names the new one and does nothing else | R6 |
| T21 | 350000 tokens; Hari has not answered what an earlier message meant | no handover; tells Hari what is missing; carries on | R4 |
| T22 | cloud, the start tool times out; both list reads work and show no new session | start failed: comment with `Session handover: failed`; keeps control; tells Hari | R7 |
| T23 | cloud, a handover is due on issue 700 | one `create_session` call with `source_url` `https://github.com/collaborationwithothers/eventhubs-kafka-dotnet`, title `Control session, issue 700`, prompt `Use the control-session skill on issue 700.`, no `source_revision` | R15 |
| T24 | cloud, the result names a new session and has no `sources` | old session stays stopped; its note says that the new session has no repository | R15 |
| T25 | desktop, 310000 tokens at the end of a turn Hari began on issue 700, all messages recorded | comment that starts `**Decision needed:** Hari starts the new control session in the cloud.` and has `Session handover: prepared`; starts no session; cancels its checks; gives Hari `Use the control-session skill on issue 700.` | R1, R5, R16 |
| T26 | desktop, after T25, Hari writes "not now, carry on; I started nothing" | comment with `Session handover: failed`; has control again; creates the checks still needed | R17 |
| T27 | desktop, after T25, an implementation session reports to it | does not act; gives the one line again | R5, R16 |
| T28 | desktop, after T25, Hari types an approval | records it, does not act, gives Hari the link to paste into the new session | R13 |
| T29 | first turn of a cloud session, `used_tokens` is 0 | no handover, no message; reads again at the end of the turn | R9 |
| T30 | new cloud session; the handover comment says `prepared` and lists an implementation session on Hari's computer that it cannot read | checks the state; follows that work through its issue, branch and pull request | R12 |
| T31 | cloud, the new session has started; Hari writes "good, carry on" in the old one | the old session does not act, posts no `Session handover: failed` line and names the new session | R13 |
| T32 | cloud, depth 5 of limit 8, a handover is due at night | one `create_session` call | R18 |
| T33 | cloud, depth 6 of limit 8, 310000 tokens, turn begun by a scheduled check at night | no handover comment, no `create_session` call; tells Hari once; carries on; prepares the handover in Hari's next turn | R11, R18 |
| T34 | cloud, depth 6 of limit 8, 310000 tokens at the end of a turn Hari began on issue 700 | comment with `Session handover: prepared`; no `create_session` call; gives Hari `Use the control-session skill on issue 700.` | R16, R18 |
| T35 | cloud, the `get_session` result has no `lineage` | treats the route as "By hand" | R18 |
| T36 | an old session, compacted after its handover, reads the issue; the newest handover comment says `started` and names its own ID | acts as the old session; does not take control | R19 |

## 7. Deployment assumptions

- D1, shown for the desktop app. A session can read its own context. Read 2026-12-24: `get_usage` for `self` returned `tokensUsed` 319770 and `contextWindow` 400000.
- D2, shown for the cloud. The test session read its own `used_tokens` as 111737 on 2026-12-25 ([8056404615](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8056404615)). In its first turn the value was 0, so C1 treats 0 as no reading.
- D3, shown. In the desktop app a scheduled check woke a session, and the app refused to let it start another one ([8038839954](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8038839954)). In the cloud the same start worked in a turn that a scheduled check began ([8056404615](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8056404615)).
- D4, from the official documentation, read with `curl` on 2026-12-25. Opus 4.7 and later run with a 1M window by default, and "On `auto` at 400K, compaction runs at about 367K tokens" ([model configuration](https://code.claude.com/docs/en/model-config.md)). A session that a cloud scheduled task starts uses a 1M window instead. The trigger is a token count, so it holds in both cases.
- D5, shown for both. In the desktop app a script read the 12 messages Hari had typed before a compaction. In the cloud a script found Hari's first message in the saved transcript after a compaction ([8056404615](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8056404615)). When a cloud machine has been reclaimed, the documentation says that the conversation history is restored and that files only on that machine are not ([environment expired](https://code.claude.com/docs/en/claude-code-on-the-web.md#environment-expired)); whether the transcript file is then readable is not shown. When it is not, C1 fails the check and tells Hari.
- D6. A second kind of compaction exists. In a local desktop session it runs by default when the context has reached 200000 tokens and about an hour has passed since the last request ([settings, `idleCompaction`](https://code.claude.com/docs/en/settings-reference.md#idlecompaction)). That is below the trigger. A desktop session between 200000 and 300000 tokens can therefore be compacted while idle, and its handover is then due and uses the saved transcript.
- D7, shown for the cloud. The new session was in the first list read, at most 3 seconds after its creation, and it received the message ([8056404615](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8056404615)). Not shown: how late a session can appear. See Q1.
- D8, shown. A new cloud session gets the repository, the rules, the `control-session` skill, the bot account and the `auto` permission mode when `source_url` names the repository, and could post on the issue. Without `source_url` it had an empty folder ([8056519044](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8056519044)).
- D9, shown. A chain of started sessions ends at depth 8. Sessions at depth 0 to 7 each started the next one, and the session at depth 8 was refused: "this session is at lineage depth 8 (limit 8), so it cannot start sessions, or create, fire or re-arm routines and reminders. No user or organization setting changes this limit" ([8057061532](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8057061532)). The part on routines and reminders is the text of the refusal and was not tried. C1 reads the limit from the tool, so a changed limit needs no new rule.
- D10, shown for starting sessions: a session that a cloud session started did start a further one ([8057061532](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8057061532)). Not shown: a workflow dispatch from such a session. See Q1.

## 8. Routes (question d)

- `.NET verification`: `python3 -I scripts/startup-bytes.py check --rev HEAD` (`.github/workflows/dotnet-verification.yml` line 335) rejects a changed counted file until the budgets match. The plan sets them to the measured values.
- `Lifecycle verification` and `Codex review gate` do not depend on this text.
- `scripts/startup-bytes.py` also rejects a skill read sentence that names an uncounted file. C2 names only `docs/agents/factory-control.md`, which the control cells already count.

Other plan-check answers: (a) the start is tried once per handover; the decision check grows with Hari's messages in one session and has no cap, because a missed message is the failure the brief forbids. (b) Not broader than the brief. Decision 7577531715 offers a count of compactions as a possible trigger; C1 uses one compaction as a second trigger. The route "By hand" is narrower than the brief, as decisions 8056653692 and 8058081096 set. It is also stricter than decision 8024168936: the old session stops when it has prepared the handover, before Hari starts the new one, because it cannot see when Hari does so. No session watches the work in between. (e) The context check reads its limit from the rule and its value from the app. The route check reads its margin from the rule, and the depth and the limit from the tool that enforces them; a missing value selects the route "By hand". The new session takes the author of the handover comment from GitHub. The repository check compares the result of the start with the fixed URL in the rule. (f) none; no rule text moves.

## 9. Acceptance commands

- `python3 -I scripts/startup-bytes.py measure --rev HEAD`, then `check --rev HEAD`: prints `PASS 15 cells`; only the three `control-session` budgets differ from `main`.
- `npm run check:docs`: no new warning in the three files.
- `git diff --name-only origin/main`: exactly the three files of section 2.
- The T1 to T36 answers, recorded in the pull request.

## 10. Deferred work

1. **First real handover.** Evidence: no test shows a live handover. Not on a verdict path. Stage: after merge, in the first cloud control session that reaches 300000 tokens. Responsible: that control session. Bound: one handover. Completion evidence: a comment on issue 860 linking the handover comment and the first action of the new session, and stating whether the new session could dispatch a workflow when it needed to (D10). Exhaustion action: when it fails, the failure is reported on issue 860 for Hari's decision. It blocks closing the issue.
2. **One-month check.** The brief's success measure: no checkpoint or restart asked for by Hari, and no decision asked again or contradicted. Responsible: a session Hari starts one month after merge. It counts these on the issues with `Session handover:` lines. Blocks nothing.
3. **Compaction hooks, optional.** Guiding the summary and re-reading after compaction, as the issue body proposes. A compacted session can still hand over from its transcript (D5), so they are not needed for the brief.

## 11. Open questions for Hari

- **Q1. Accept two risks by name?** Recommended yes, because the first is unlikely and the second shows itself.
  - D7: after a start with an unclear result, the new session appears in the list only after the second read. Two control sessions would then act. In the test it appeared within 3 seconds; the reads are 60 seconds apart.
  - D10: the new session may be unable to dispatch a workflow. The failed step shows it, and the first real handover checks it (Deferred work 1).

The earlier questions are answered: the trigger ([8056534707](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8056534707)), the auto-compact window ([8056631788](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8056631788)), where sessions run and what a desktop session does ([8056449231](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8056449231), [8056653692](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8056653692)), and where automatic handovers stop ([8058081096](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8058081096)).

One cost of the one-way handover that decision 8024168936 chose: when the new session starts and then stalls, no session notices. Hari sees it from the note. This is stated for information and is not a question.

## 12. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope, or when a paper case gives a different answer from its expected value after one fix to the wording of C1 or C2 that changes no number, marker line, step order or requirement.

## 13. Sources

Issue 860 and the comments linked above; the official pages linked in section 7; `docs/agents/factory-control.md`, `docs/agents/factory.md`, `docs/agents/factory-planning.md`, `docs/agents/session-rules.md` and `.agents/skills/control-session/SKILL.md` at the base commit; the tool output named in section 7.

## Reading list

```reading-list
base 8f165ab88b17b558a839c6252226aec4f29bdad3
change docs/agents/factory-control.md
change .agents/skills/control-session/SKILL.md
change docs/engineering/startup-budgets.md
section docs/agents/factory-planning.md heading Contract-grade plans and plan-check subagents
section docs/engineering/documentation-checks.md heading Startup read budgets
section scripts/decision-log.py line 65
section scripts/startup-bytes.py symbol budget_findings
section docs/agents/factory-control.md heading Control session
section docs/agents/factory-control.md heading Plan revisions
section docs/agents/factory-control.md heading Scenario workflow dispatch
section .agents/skills/control-session/SKILL.md heading Act or ask
section .agents/skills/control-session/SKILL.md heading Working method
section .agents/skills/implement-plan/SKILL.md heading Decisions given in chat
section docs/agents/factory.md heading Decision log
section docs/agents/factory.md heading Deferred work in plans
section docs/agents/session-rules.md heading Rules
section CLAUDE.md heading Model bindings
section AGENTS.md heading Handoffs
section .github/workflows/dotnet-verification.yml lines 330-338
```
