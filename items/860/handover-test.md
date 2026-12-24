# Handover test for issue 860: cloud and desktop

This test shows whether a control session can start its own replacement while Hari is away. It runs once in the cloud and once in the desktop app. It changes no code, dispatches no workflow and does not touch Azure. The handover plan (`plan-control-handover.md`) waits for the result.

Basis: Hari's decision "Test cloud first" ([8026013096](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8026013096)) and his later addition "and also desktop".

## What it answers

| Question | Plan assumption | Cloud | Desktop |
|---|---|---|---|
| Does a check the session scheduled wake it while Hari is away? | not listed in the plan | yes | yes |
| Can it start a session in that turn, with nobody clicking? | D3 | yes | yes |
| Can it start a session without a click in a turn Hari began? | D8 | no | yes, if the unattended start fails |
| Can it read its own context size? | D2 | yes | already shown (D1) |
| After a compaction, can it still read what Hari typed before it? | D5 | yes | already shown |
| Does the new session appear in the session list, and how soon? | D7 | yes | yes |

Known from the documentation, read 2026-12-24: after a few minutes without activity a cloud session's machine pauses with its files saved, and a paused machine can later be reclaimed ([cloud environments, time limits](https://code.claude.com/docs/en/cloud-environments.md#time-limits)). Tasks scheduled with `CronCreate` "only fire while Claude Code is running and idle" ([scheduled tasks, limitations](https://code.claude.com/docs/en/scheduled-tasks.md#limitations)). So a short wait in the cloud would prove little, and the cloud check runs overnight. The two waiting times below are choices, not measurements.

## Rules for every session in this test

1. Start at most one session, once. It is titled `Handover test child` and its whole prompt is: `Reply with the single word READY. Read nothing, change nothing, start nothing.`
2. When a tool refuses, shows a card or fails, copy its exact result and do not try another way.
3. Write nothing except the one result comment. Create no branch, commit, pull request, label or workflow run. Never include a token, key, tenant ID or subscription ID in a result.
4. This is not a control session. Do not load the `control-session` skill or act on any other part of issue 860.
5. State only what a tool result shows. Write `not shown` for anything else.

## Part A: cloud

**Turn 1, begun by Hari's prompt.**

1. Report the permission mode, the model and the names of the tools you have for: starting a session, reading a session, listing sessions, messaging a session, and scheduling a message to this session.
2. Read your own context size with the tool that reads a session (`external_metadata.context_usage`). Report the value or the exact error.
3. Schedule one single check for this same session at the next 02:07 UTC. Use a tool that keeps the schedule outside this machine when you have one. Use `CronCreate` only when you have no other, and say so. The check's text is: `Follow Part A turn 2 of the handover test.`
4. Report the scheduled time and the tool used, then end the turn.

Hari then types `/compact` and leaves the session alone until the morning.

**Turn 2, begun by the scheduled check.**

1. Record the current UTC time and what began this turn.
2. Read your own context size again.
3. Find this session's saved transcript under `~/.claude/projects/`. With a script, look for the entry of Hari's first message and its `Marker:` text. Report whether the file exists, whether the marker is in an entry from before the compaction, and whether a compaction entry exists. An answer taken from the summary does not count.
4. Start the child session. Record the exact result.
5. Read the session list at once, then every 15 seconds for at most 2 minutes, until the child appears. Record the time it took.
6. Send the child one message: `Test message, no action needed.` Record the result.
7. Post the result comment and end the turn.

## Part B: desktop

**Turn 1, begun by Hari's prompt.** Do steps 1 and 2 of Part A turn 1, with `get_usage` for `self` in place of step 2's tool. Then schedule one single check with `CronCreate`, 15 minutes from now, with the text `Follow Part B turn 2 of the handover test.` End the turn. Hari leaves the session alone and keeps the app open and the computer awake.

**Turn 2, begun by the scheduled check.** Record the time and what began the turn. Start the child session. If the app shows a card instead, withdraw it and record both results. If a session started, do steps 5 and 6 of Part A turn 2, post the result comment, and tell Hari that turn 3 is not needed. If none started, tell Hari to type `Follow Part B turn 3 of the handover test.` and end the turn.

**Turn 3, begun by Hari, only when no session started in turn 2.** This turn may start the one session of rule 1, because turn 2 started none. Start it and record whether it started without a click or showed a card. Withdraw a card. If a session started, do steps 5 and 6 of Part A turn 2. Post the result comment.

## Result comment

One comment on issue 860 per part. It starts `**Decision needed:** None; handover test result, part A.` (or `part B`). It has one line for each numbered step with its raw value or error, the child session's ID, and what was not shown.

## How the result is judged

The planning session of issue 860 judges it, from each session's own event log and not only from its comment.

- **Unattended handover works** when all three hold in a turn that no person began, with no click or message from Hari: the turn ran, the child session started, and the result comment was posted.
- **It does not work** when any of the three fails for a reason the tool result shows.
- **Inconclusive** when the reason cannot be seen, for example when Hari wrote in the session or the computer slept during Part B. That part may run once more.

| Cloud | Desktop | Recommendation to Hari |
|---|---|---|
| works | works | Stay in the desktop app. It needs an open app and an awake computer. |
| works | does not | Run long control sessions in the cloud. |
| does not | works | Stay in the desktop app. |
| does not | does not | No unattended handover. The handover waits for Hari's next message. |

The other readings do not decide this. They settle the plan's assumptions D2, D5, D7 and D8. When cloud works but the compaction reading fails, a compacted cloud session cannot check Hari's decisions, and the plan must say so.

One run of each part shows that it can work, not how often it does.

## What Hari does

1. Cloud: start a cloud session on this repository in the evening, paste the prompt, wait for its first turn to end, type `/compact`, and leave it.
2. Desktop: start a local session, paste the prompt, and leave it for about 20 minutes. Type the turn 3 line only if the session asks for it.

Use Opus 5.6 and the permission mode Hari normally uses for control sessions.
