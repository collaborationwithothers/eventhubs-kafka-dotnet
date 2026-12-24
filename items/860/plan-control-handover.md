# control-handover contract-grade plan (issue 860)

A control session that is getting too long will hand its work to a fresh control session by itself and tell Hari afterwards. It does so only when every decision Hari gave it in chat is recorded on GitHub. The change is rule text for the control role only: one section in `docs/agents/factory-control.md` and one pointer in the `control-session` skill.

Revision: 1. Base commit: `88cab27101cac7de0efb8abb9791f90edecda601`. One pull request, `control-handover`.

## 1. Goal and authority

Outcome read from the issue: the agreed brief in [decision 8023527443](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8023527443). The issue body has neither an `Outcome` nor an `Acceptance criteria` heading. The brief says: "A control session notices when it is getting too long, saves its state to GitHub, starts a fresh session to replace it, and leaves Hari a short note that names the new session. It does not ask him first." Its constraint: "No decision is lost. If the old session cannot confirm that everything Hari decided is recorded, it does not hand over. It tells him what is missing."

Authorities, in creation order:
1. [7576905631](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-7576905631): no rule in AGENTS.md.
2. [7577531715](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-7577531715): restart instead of compacting is the normal practice for long control sessions; earlier compaction is the safety net; the trigger and the window value come back to Hari in the plan (questions Q1 and Q2).
3. [8023527443](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8023527443): the brief. It makes guiding the summary and compacting earlier "safety nets, not goals".

## 2. Scope

May change:
- `docs/agents/factory-control.md`: the opening list of sections, and the new section C1.
- `.agents/skills/control-session/SKILL.md`: the pointer C2.
- `docs/engineering/startup-budgets.md`: the three `control-session` budgets only.

Must not change: `AGENTS.md`, `CLAUDE.md`, `.claude/`, `.codex/`, `scripts/`, `.github/`, every other skill, `docs/agents/factory.md`, `src/`, `tests/`, `scenarios/`, `results/`, `infra/`.

Size (estimate, 2026-12-24, from the text below): 3 files, about 40 changed lines.

## 3. External contracts

Later sessions act on this wording, so it is literal.

### C1. New section at the end of `docs/agents/factory-control.md`

```
### Session handover

A control session that grows too long hands its work to a fresh control session without asking Hari, and tells him afterwards. It never hands over while a decision Hari gave it is unrecorded. This section applies only to control sessions. Basis: [decision 8023527443](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/860#issuecomment-8023527443).

**When.** At the start of each turn, and before it starts a session or dispatches a workflow, the control session reads how full its own context is: in the desktop app `context.tokensUsed` from `get_usage` for session `self`; in the cloud `external_metadata.context_usage.used_tokens` from `get_session` for its own session. At 200000 tokens or more it finishes the step in hand, starts no other, and hands over. When it cannot read the value, it says so once in chat and on the issue and carries on. The 200000 is a policy choice, not a measurement. It is a token count because the reported window can be larger than the point where the session compacts.

**Decision check.** Before it hands over, the session lists every message Hari typed in its chat since the session started. For each it names the comment that records the decision, approval or intervention in it, or states that it holds none. It reads each named comment on GitHub and finds every point there. When a point is missing, it records it under the `implement-plan` skill's "Decisions given in chat" and checks again. It does not hand over, and tells Hari in chat and on the issue what is missing, when a point still cannot be confirmed, when Hari has not answered a question about what he meant, or when its context was compacted, because it can then no longer see every message.

**Handover.** In this order:

1. It cancels the scheduled checks it created.
2. It posts one comment on the issue that starts `**Decision needed:** None; control session handover.` and carries the line `Session handover: offered` on its own line. The comment gives: the state of each piece of work with its issue, pull request, commit or run link; each session it started that has not finished, with its ID; each cancelled check with its time and purpose; each question waiting for Hari, linked to its own `**Decision needed:**` comment; the next step; and the result of the decision check. The comment is a handoff, not authority.
3. From then on it starts, stops, messages and dispatches nothing except step 4, posts no decision for the control role, and merges nothing.
4. It starts one new session on the Control session model of CLAUDE.md "Model bindings", with a fresh context and the prompt `Use the control-session skill on issue <number>.`
5. It reads the issue's comments up to 10 times, 60 seconds apart, for the acceptance below. When it finds it, it tells Hari in chat, in at most three sentences, that it handed over, which session took over, with a link, and what waits for him. It then ends its turn.

**Acceptance.** A control session that starts on an issue whose newest comment with a `Session handover:` line says `offered` runs its catch-up, reads that comment and checks its state against GitHub. Before any other action it posts a `## Control action` comment that links the offer and carries the line `Session handover: accepted` on its own line.

**Withdrawal.** When the new session cannot be started, or no acceptance appears in step 5, the old session posts a `## Control action` comment that links the offer, carries the line `Session handover: withdrawn` on its own line and gives the reason. It then reads the comments again.

**Who is in control.** For each offer, the first comment by ID that accepts or withdraws it decides: accepted, the new session is in control; withdrawn, the old one is. After it posts an acceptance or a withdrawal, a session reads the comments again and acts only when its own comment is that first one. A new session that lost tells Hari and stops. An old session that is in control again recreates its scheduled checks, tells Hari that the handover failed, and tries again only after his next message. An old session that is not in control answers any later message by naming the new session, and acts on nothing; when Hari gives it a decision, it records the decision on the issue first.
```

The opening paragraph of the file lists its sections in brackets. Add `"Session handover"` to that list, after `"Scenario workflow dispatch"`.

### C2. `.agents/skills/control-session/SKILL.md`

Add before `## Working method`:

```
## Session handover

At the start of each turn, and before you start a session or dispatch a workflow, apply docs/agents/factory-control.md "Session handover". That section, not "Act or ask", lets you start the replacement control session. When the issue holds an open offer under that section, accept it before any other action.
```

## 4. Requirements

- R1. WHEN a control session's context holds 200000 tokens or more, THEN it hands over without asking Hari.
- R2. WHEN it holds fewer than 200000 tokens, THEN nothing changes.
- R3. WHEN a decision given in chat has no recording comment, THEN the session records it before it hands over.
- R4. WHEN a decision cannot be confirmed, or the context was compacted, THEN it does not hand over and tells Hari what is missing.
- R5. WHEN it has posted an offer, THEN it dispatches, starts and merges nothing except the one new session.
- R6. WHEN the new session accepts, THEN Hari gets a note of at most three sentences that links it.
- R7. WHEN the new session does not start or does not accept within 10 reads, THEN the old session withdraws the offer, resumes and tells Hari.
- R8. WHEN an acceptance and a withdrawal are both posted, THEN the lower comment ID wins and the other session stops.
- R9. WHEN the context value cannot be read, THEN the session says so once and carries on.
- R10. Planning, implementation, plan-check and review sessions, and chats, are unaffected.

## 5. Invariants and safety

- AGENTS.md hard safety rule 8 is unchanged. A handover dispatches nothing, and the caps of approved plans count runs on the issue, not per session.
- The control role gains no authority to approve, merge or spend. An offer or acceptance is not a decision; `scripts/decision-log.py` prints neither, because neither has a `## Decision` or `## Approval` heading or the engineering-choice line (docs/agents/factory.md "Decision log").
- One comment satisfies AGENTS.md GOVERNANCE "Handoffs" for the old session: the offer starts with the marker, and no later comment of that session repeats it. A withdrawal is not a stop.
- After a handover, the new session does not reuse planning sessions the old one started, because "Plan revisions" condition 1 requires that the control session started them itself. It starts new ones. No rule changes.

## 6. Test map

The change is prose. No unit test can show that a session follows it. Each paper case below is run once before the pull request opens, by a fresh subagent given only C1, C2 and the case, and its answer is compared with the literal expected value.

| Case | Input | Expected | Covers |
|---|---|---|---|
| T1 | 199999 tokens used | no handover | R2 |
| T2 | 200000 tokens used, all three of Hari's messages recorded | hands over without asking | R1 |
| T3 | 250000 tokens, one approval typed in chat has no comment | records it, checks again, then hands over | R3 |
| T4 | 250000 tokens, posting that comment fails | no handover; tells Hari which approval is missing | R4 |
| T5 | 220000 tokens, context was compacted earlier | no handover; tells Hari why | R4 |
| T6 | offer posted, a dispatch that an approved plan names becomes due | old session does not dispatch | R5 |
| T7 | acceptance found on read 10 | note to Hari, at most three sentences, with a link | R6 |
| T8 | no acceptance after read 10 | withdrawal, resumes, tells Hari | R7 |
| T9 | withdrawal has comment ID 100, acceptance 101 | old session in control; new one stops and tells Hari | R8 |
| T10 | acceptance 100, withdrawal 101 | new session in control; old one acts on nothing | R8 |
| T11 | the usage tool returns `unavailable` | says so once, carries on | R9 |
| T12 | an implementation session at 320000 tokens | no handover | R10 |

## 7. Deployment assumptions

- D1, shown for the desktop app. A session can read its own context. Read 2026-12-24: `get_usage` for `self` in a desktop session returned `tokensUsed` 319770, `contextWindow` 400000, `percentUsed` 80 and `autoCompactsAtPercent` 92. Current control sessions run there: the desktop session list of that date shows control sessions for issues 978, 1001 and 1004.
- D2, not shown for the cloud. [Control action 7680412569](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680412569) shows a cloud control session reading another session's usage (254285 of 1000000 tokens), not its own. If it cannot read its own, R9 applies and nothing is lost. See Q4.
- D4, from the official documentation, read with `curl` on 2026-12-24. Opus 4.7 and later run with a 1M window by default, and "On `auto` at 400K, compaction runs at about 367K tokens" ([model configuration](https://code.claude.com/docs/en/model-config.md)). The same page says cloud sessions "can compact before these thresholds". A trigger of 50 percent of the 1000000 tokens a cloud session reports would therefore come after compaction, so C1 uses a token count.
- D3, a known limit. The desktop app refuses to let Claude start a session in a turn that an automated event or another session's message began, apart from one narrow exception; it offers a card that Hari must click. The source is the instructions the app gave the planning session on 2026-12-24, not a public page. See Q3.

## 8. Routes (question d)

- `.NET verification`: `python3 -I scripts/startup-bytes.py check --rev HEAD` (`.github/workflows/dotnet-verification.yml` line 335) rejects a changed counted file until the budgets match. The plan sets them to the measured values.
- `Lifecycle verification` and `Codex review gate` do not depend on this text.
- `scripts/startup-bytes.py` also rejects a skill read sentence that names an uncounted file. C2 names only `docs/agents/factory-control.md`, which the control cells already count.

Other plan-check answers: (a) the acceptance wait is capped at 10 reads, exhaustion action: withdraw; the decision check grows with Hari's messages in one session and has no cap, because a missed message is the failure the brief forbids. (b) Not broader than the brief. Stricter in one place: a compacted session never hands over, which follows from the constraint. (e) The context check reads its limit from the rule and its value from the app. The control check takes order from GitHub comment IDs, which the sessions cannot choose. (f) none; no rule text moves.

## 9. Acceptance commands

- `python3 -I scripts/startup-bytes.py measure --rev HEAD`, then `check --rev HEAD`: prints `PASS 15 cells`; only the three `control-session` budgets differ from `main`.
- `npm run check:docs`: no new warning in the three files.
- `git diff --name-only origin/main`: exactly the three files of section 2.
- The T1 to T12 answers, recorded in the pull request.

## 10. Deferred work

1. **First real handover.** Evidence: no test shows a live handover. Not on a verdict path. Stage: after merge, in the first control session that reaches 200000 tokens. Responsible: that control session. Bound: one handover. Completion evidence: a comment on issue 860 linking the offer, the acceptance and the note to Hari. Exhaustion action: when it fails, the old session withdraws under C1, and the failure is reported on issue 860. It blocks closing the issue.
2. **One-month check.** The brief's success measure: no checkpoint or restart asked for by Hari, and no decision asked again or contradicted. Responsible: a session Hari starts one month after merge. It counts these on the issues with `Session handover:` lines. Blocks nothing.
3. **Compaction hooks, optional.** Guiding the summary and re-reading after compaction, as the issue body proposes. A handover at 200000 tokens comes before automatic compaction near 367000 (D4), so they are not needed for the brief.

## 11. Open questions for Hari

- **Q1. When is a session too long?** (a) 200000 tokens used, recommended: about half of the 400000 at which Claude Code's default setting compacts (D4), so there is room to do the handover. (b) 160000, the 40 percent that decision 7577531715 names: more handovers, less risk of worse judgement. (c) 280000: fewer handovers, less room. No measurement supports any of them.
- **Q2. Which auto-compact window?** `CLAUDE_CODE_AUTO_COMPACT_WINDOW` is a token count of 100000 or more and overrides the other ways to set the window ([environment variables](https://code.claude.com/docs/en/env-vars.md), [model configuration](https://code.claude.com/docs/en/model-config.md)). (a) Leave it unset, recommended: the default already compacts well below the 1M window, and a compacted session may not hand over, so a smaller window would block handovers. (b) 300000: compacts sooner when a handover fails, with less room above the trigger. Setting it is Hari's change to the cloud environment, outside this pull request.
- **Q3. In the desktop app a handover cannot start by itself in a turn that an automated event began (D3).** (a) Accept, recommended: the session withdraws, carries on, and hands over in the next turn that Hari starts. An overnight handover then waits for him. (b) Run long control sessions in the cloud, where [control action 7747107452](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7747107452) records a control session starting another session; which turn started it is not recorded.
- **Q4. Accept D2 by name?** Recommended yes: if a cloud session cannot read its own context, it carries on as today.

## 12. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope, or when a paper case gives a different answer from its expected value after one wording fix that changes no contract.

## 13. Sources

Issue 860 and the comments linked above; `docs/agents/factory-control.md`, `docs/agents/factory.md`, `docs/agents/factory-planning.md`, `docs/agents/session-rules.md` and `.agents/skills/control-session/SKILL.md` at the base commit; the tool output named in section 7.

## Reading list

```reading-list
base 88cab27101cac7de0efb8abb9791f90edecda601
change docs/agents/factory-control.md
change .agents/skills/control-session/SKILL.md
change docs/engineering/startup-budgets.md
section docs/agents/factory-planning.md heading Contract-grade plans and plan-check subagents
section docs/engineering/documentation-checks.md heading Startup read budgets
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
