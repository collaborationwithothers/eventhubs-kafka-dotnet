# session-reuse contract-grade plan

This plan adds one rule: for a plan revision, the control session sends the work to the planning session that wrote the current revision, when that session can still take it and has room in its context, and otherwise starts a new one. The rule lives in docs/agents/factory.md "Control session", and the control-session skill cites it. The plan check of each revision stays a new fresh-context subagent, and every authority refresh stays as it is.

Revision: R3. Base commit: `5962de2e648a33c482f1aec5a660c8530612184b` (`main`, read 2026-12-04).

## 1. What changed

R3 applies Hari's [decision 7407963196](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/690#issuecomment-7407963196), which carries `Confirmation: thumbs-up required` and has his thumbs-up (`scripts/decision-log.py --issue 690`, exit 0). It answers [check 7407699120](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/690#issuecomment-7407699120) on R2 and the four open questions:

- Point 1: section 2, second bullet, replaced with the check's literal text.
- Point 2: condition 7 in section 4.1 now ends ", within at most 5 pages of 100 events; if the first page is not reached within 5 pages, the condition fails"; R2b added; answer (a) in section 12 names the cap and its exhaustion action.
- Points 3 to 5: questions 1 to 3 answered; section 8 records A1 to A4 as accepted by name; the stop rule case for a share other than 50 percent removed.
- Point 6: decision 7407145612 on #687 is now adopted authority in section 2; question 4 answered.
- Not from the decision: #688's plan revision 3 inserts a subsection "Consequence changes" at the same place in docs/agents/factory.md and appends a row to the same table in the control-session skill. Both are on its plan branch, not on `main`. This plan is still written against `main`, but section 3 now places each insertion by the heading that follows it, T3 checks the heading inside "Control session" whatever other subsections it holds, and the stop rule no longer names #688.

R3 changes rule text and a test, so it needs a new check under docs/agents/factory.md "Item lifecycle" step 1.

## 2. Goal and authority

Goal: save the second full catch-up read when the planning session that wrote the previous revision is still idle and has room in its context. The saving is not measured, and none is claimed (AGENTS.md hard safety rule 11).

Authority, in creation order:

- The issue body of #690, by `haripraghash-bot` (`author_association` `MEMBER`), `updated_at` 2026-12-04T09:18:34Z. It proposes the rule, names the two paths, and leaves open "a stated share of its window" and what "still available" means.
- At the refresh before the R2 push, issue #690 held two comments, both by `haripraghash-bot` (`author_association` `MEMBER`): the plan comment 7407480149 and the R1 plan check 7407563371. Neither is a decision or approval. `scripts/decision-log.py --issue 690` printed "No decision or approval comments" and exited 0.
- [decision 7407963196](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/690#issuecomment-7407963196), 2026-12-04T09:53:49Z, by `haripraghash-bot` (`MEMBER`), records Hari's answer in chat, "690: all recommended.", as six points, with `Confirmation: thumbs-up required` and his thumbs-up at or after its last edit (`scripts/decision-log.py --issue 690`, exit 0). It does not approve the plan.
- [Decision 7407145612 on #687](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7407145612), linked and adopted by point 6 of decision 7407963196, with Hari's thumbs-up: this item proceeds in parallel with the tracker, and its pull request merges one after another with #688's.

Not authority for this plan: decisions 7404348154 and 7407184281 on tracker #687. No decision on #690 links and adopts them (docs/agents/factory.md "Item lifecycle" step 3).

No parent plan exists. The issue body says "Tracked by #687"; it names no `Parent items:`.

## 3. Scope

Files allowed to change:

1. `docs/agents/factory.md`: insert the subsection in section 4.1 immediately before the line `## Execution and review record` (line 144 on the base commit, after the "Engineering choices" paragraph at line 142), whatever other subsection of "Control session" stands before that line on the implementation base.
2. `.agents/skills/control-session/SKILL.md`: insert the section in section 4.2 immediately before the line `## Deferred work in plans` (line 42 on the base commit, after the "Worked cases" table whose last row is at line 40), whatever rows that table holds on the implementation base.

Both are Hari-only paths (AGENTS.md GOVERNANCE "Merge rule"). `.claude/skills/control-session` is a symlink to the second file and does not change.

Paths that must not change: everything else, including `AGENTS.md`, `CLAUDE.md`, `docs/agents/pull-requests.md`, `.agents/skills/plan-pr/`, `.agents/skills/plan-check/`, `.claude/agents/`, `.github/workflows/`, `scripts/`, `scenarios/` and `results/`.

The change adds lines only. It deletes or edits no existing line.

## 4. External contracts

The two texts below are published rule wording. The implementer inserts each exactly, with one blank line before and after it.

### 4.1 docs/agents/factory.md

```markdown
### Plan revisions

When a contract-grade plan of the issue needs a revision under "Item lifecycle" step 3, the control session sends the revision to the planning session that wrote the current revision when every condition below holds. Otherwise it starts a new planning session. Basis: [#690](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/690) and Hari's approval of its plan.

1. The control session started that session itself, with the `create_session` tool, for the `plan-pr` skill on this issue.
2. The final text of that session's newest `result` event, read with the `list_events` tool, names the commit SHA that the current plan comment names.
3. The `get_session` tool reports `session_status` `SESSION_STATUS_IDLE` and `external_metadata.cross_session_inbound` `available` for that session.
4. Its `session_context.model` and `external_metadata.last_served_model` are both the plan-drafting model in CLAUDE.md "Model bindings".
5. Its `external_metadata.context_usage.used_tokens` is below 50 percent of `external_metadata.context_usage.max_tokens`.
6. `git diff --quiet <base> origin/main -- AGENTS.md CLAUDE.md docs/agents/ docs/blueprint.md .agents/skills/plan-pr/` exits 0 after `git fetch origin main`, where `<base>` is the base commit that the plan file names.
7. No event of that session that the `list_events` tool returns with `kinds` `["other"]`, read from the newest page back to the first, has the type `compaction`, within at most 5 pages of 100 events; if the first page is not reached within 5 pages, the condition fails.

A value that cannot be read counts as a failed condition. The message names the `plan-pr` skill and the issue number only, as a prompt that starts a session does (AGENTS.md "Skills"). The `## Control action` comment that records the step gives the values read for conditions 3 to 5. If the reused session's turn ends without editing the plan comment to a new commit and without posting a handoff comment on the issue under AGENTS.md GOVERNANCE "Handoffs", the control session starts a new planning session.

The reused session runs the `plan-pr` skill again. It refreshes authority from its saved snapshot under "Authority reads". When its context no longer holds that snapshot and the text it read, for example after compaction, it performs the catch-up of a fresh session and reads again on `main` every file the plan will change. Otherwise it reads again on `main` each file the plan will change that differs between the plan's base commit and the current `main`, and reads on `main` each file the plan will change that it has not read in this session. Either way it names the current `main` as the plan's new base commit. The plan check of the revision is still a new fresh-context subagent under "Item lifecycle" step 3.

The 50 percent is a governance policy choice, not a measurement. The field names and values are those the tools returned in one cloud session on 2026-12-04; they are tool output, not official documentation.
```

### 4.2 .agents/skills/control-session/SKILL.md

```markdown
## Plan revisions

For a plan revision, send the revision to the planning session that wrote the current revision, or start a new planning session, as docs/agents/factory.md "Control session" "Plan revisions" sets.
```

The skill cites the rule and does not restate it (AGENTS.md "Skills": a repository-owned skill "cites a rule by file and section and never paraphrases a rule that stops, caps or gates work").

## 5. Requirements

Each requirement is a property of the inserted rule text. The rule binds sessions after merge; this pull request runs no session.

- R1. WHEN a plan revision is needed and conditions 1 to 7 of section 4.1 all hold, THEN the control session sends that planning session a message that names the `plan-pr` skill and the issue number only.
- R2. WHEN any of conditions 1 to 7 fails, or a value it needs cannot be read, THEN the control session starts a new planning session under docs/agents/factory.md "Item lifecycle" step 3.
- R2a. WHEN `list_events` with `kinds` `["other"]` returns any event of type `compaction` for that session, THEN condition 7 fails and R2 applies, whatever `used_tokens` reads.
- R2b. WHEN the control session has read 5 pages of 100 events with `kinds` `["other"]` and `has_more` is still true, THEN condition 7 fails and R2 applies. WHEN it reaches the first page within 5 pages and finds no event of type `compaction`, THEN condition 7 holds.
- R3. WHEN the reused session's turn ends without editing the plan comment to a new commit and without posting a handoff comment on the issue, THEN the control session starts a new planning session. WHEN it ends with such a handoff comment, THEN the control session acts on that handoff and starts no new planning session for that reason.
- R4. WHEN the control session reuses a session, THEN its `## Control action` comment gives the values read for conditions 3 to 5.
- R5. WHEN the reused session runs and its context holds its saved snapshot, THEN it refreshes authority from that snapshot under docs/agents/factory.md "Authority reads", reads again each file the plan will change that differs between the base commit and the current `main`, reads on `main` each file the plan will change that it has not read in this session, and names the current `main` as the new base commit.
- R6. WHEN the reused session runs and its context no longer holds its snapshot and the text it read, THEN it performs the catch-up of a fresh session, reads again on `main` every file the plan will change, and names the current `main` as the new base commit.
- R7. WHEN the reused session has pushed a revision that needs a check, THEN the check is a new fresh-context subagent, as docs/agents/factory.md "Item lifecycle" step 3 already requires.
- R8. WHEN the control-session skill meets a plan revision, THEN it applies docs/agents/factory.md "Control session" "Plan revisions" through the citation in section 4.2.

## 6. Invariants and safety rules

- No gate, cap, check requirement or authority rule changes. "Authority reads", "Item lifecycle" step 1 and step 3, and the fresh-context plan check stay as they are on the base commit.
- The control session's authority is unchanged. Messaging a planning session falls under the skill's "Act or ask" condition 1, "starts, stops or redirects a planning, plan-check, implementation or diagnosis session" (`.agents/skills/control-session/SKILL.md` line 18).
- The model bindings are unchanged. Condition 4 keeps a reused session on the plan-drafting model in CLAUDE.md "Model bindings".
- No AGENTS.md hard safety rule is touched. No workflow, script, scenario, expected outcome or result changes.
- A failed or unreadable condition falls back to today's practice, a new planning session.

## 7. Test map

The change is rule text with no code. Each test is a command in section 9 with its literal expected output.

| Requirement | Test | Input | Expected |
|---|---|---|---|
| R1 to R7, R2a, R2b | T1 | `docs/agents/factory.md` on the pull request head | the text block of section 4.1 occurs exactly once, byte for byte |
| R8 | T2 | `.agents/skills/control-session/SKILL.md` on the head | the text block of section 4.2 occurs exactly once, byte for byte |
| R8 | T3 | `docs/agents/factory.md` on the head | between the line `## Control session` and the next line that starts `## `, the `###` headings include `### Plan revisions` exactly once and it is the last of them, so the skill's citation resolves |
| Scope | T4 | `git diff --numstat origin/main...HEAD` | exactly two lines, for the two files of section 3, each with 0 deletions |
| Writing standards | T5 | the two files | no byte outside ASCII |
| Documentation checks | T6 | `npm run check:docs` | exit 0, and no warning on a line this pull request adds |

Boundary for T1 and T2: a second copy, a missing line or any changed character fails the test.

## 8. Deployment assumptions

Hari accepted A1 to A4 by name in [decision 7407963196](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/690#issuecomment-7407963196) point 5: a missing field fails its condition and falls back to a new planning session. They concern the hosted tools the rule reads, and no offline test can cover them.

- A1. `get_session` returns `session_status`, `external_metadata.cross_session_inbound`, `session_context.model`, `external_metadata.last_served_model` and `external_metadata.context_usage` with `used_tokens` and `max_tokens` for an idle session. Evidence: one read, 2026-12-04, of one already-open idle session (the control session of #687): `SESSION_STATUS_IDLE`, `available`, `claude-opus-5-5` in both model fields, `used_tokens` 128664 and `max_tokens` 400000. The same tool on this running session returned `used_tokens` 0 and `max_tokens` 1000000, so the value may be written only at turn end; the rule reads only idle sessions.
- A2. A message sent with `send_message` to an idle planning session makes it run `plan-pr` and revise the plan. Evidence: one observation on #651, an already-open idle session: control action 7407045637 at 2026-12-04T09:14:39Z, plan comment 7405931991 edited at 09:17:13Z, plan check 7407227205 at 09:22:14Z.
- A3. The newest `result` event from `list_events` carries the session's final text. Evidence: one read, 2026-12-04, of one already-open idle session (the control session of #687), whose newest `result` event held its final report.
- A4. A compaction in a session appears among the events `list_events` returns with `kinds` `["other"]`, as an event of type `compaction`. Evidence: the `list_events` tool's own parameter description, read 2026-12-04 in this planning session, lists `compaction` among the types of kind `other`. It is tool metadata, not documentation, and no compaction event was observed. If A4 is false, a compacted session can pass conditions 5 and 7; the reused session's own duty in section 4.1 paragraph 3 (R6) is then the only guard.

## 9. Acceptance

Run from the repository root on the pull request branch after `git fetch origin main`. Save the two text blocks of section 4 to `/tmp/b1.md` and `/tmp/b2.md`, without the code fences.

```bash
python3 - <<'EOF'
import pathlib, re, sys
f = pathlib.Path("docs/agents/factory.md").read_text()
s = pathlib.Path(".agents/skills/control-session/SKILL.md").read_text()
b1 = pathlib.Path("/tmp/b1.md").read_text().strip("\n")
b2 = pathlib.Path("/tmp/b2.md").read_text().strip("\n")
print("T1", f.count(b1))
print("T2", s.count(b2))
i = f.index("\n## Control session\n"); j = f.index("\n## ", i + 1)
h = re.findall(r"^### .+$", f[i:j], re.M)
print("T3", h.count("### Plan revisions"), h[-1])
for p in ("docs/agents/factory.md", ".agents/skills/control-session/SKILL.md"):
    print("T5", p, sum(1 for c in pathlib.Path(p).read_bytes() if c > 127))
EOF
git diff --numstat origin/main...HEAD
npm ci --ignore-scripts && npm run check:docs
```

Expected evidence:

- `T1 1` and `T2 1`.
- `T3 1 ### Plan revisions`.
- `T5 docs/agents/factory.md 0` and `T5 .agents/skills/control-session/SKILL.md 0`.
- `git diff --numstat` prints two lines: `.agents/skills/control-session/SKILL.md` and `docs/agents/factory.md`, each with `0` in the deletions column.
- `npm run check:docs` exits 0 and reports no warning on an added line.

docs/agents/pull-requests.md "Verification gates" steps 1 and 3 do not apply, because no file under `src/` or `tests/` or any other listed path changes. The cold review of rule 8 applies.

Size estimate (an estimate under AGENTS.md hard safety rule 11, from the text in section 4, 2026-12-04): 2 files, 22 added lines, 0 deleted, counted by `git diff --numstat` on a scratch copy with the section 4 text applied.

## 10. Sources

- Issue #690 body, read 2026-12-04.
- docs/agents/factory.md on the base commit: "Control session" and "Engineering choices" (lines 136 to 142), "Authority reads" (lines 68 to 101), "Item lifecycle" step 1 (line 112) and step 3 (lines 116 to 129).
- `.agents/skills/control-session/SKILL.md` on the base commit, lines 12 to 42.
- AGENTS.md "Skills" on the base commit, the paragraph on repository-owned skills.
- CLAUDE.md "Model bindings" on the base commit.
- #651 comments 7407045637, 7405931991 (edit time only) and 7407227205 (creation time only), read 2026-12-04.
- Output of the `get_session` and `list_events` tools in this planning session, 2026-12-04. Tool output, not documentation.

External behaviour (plan-pr "Plan rules" rule 1): the plan relies on no Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour. It relies on the hosted session tools of section 8. No official documentation page for those fields was read. None of the topics in the `read_documentation` tool's topic list covers them. They are tool observations only.

## 11. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope. That includes these cases:

- On the implementation base, `## Control session` or `### Engineering choices` is no longer in docs/agents/factory.md, for example after the split proposed in #689 merges. The citation in section 4.2 would then name the wrong place.
- On the implementation base, `## Execution and review record` is no longer in docs/agents/factory.md, `## Deferred work in plans` is no longer in the control-session skill, or a heading `### Plan revisions` or `## Plan revisions` already exists in either file.

## 12. Plan-check answers

- (a) Steps whose effort scales with a number unknown at planning time: none in this pull request; the two insertions are fixed text. In the rule, condition 7 pages through `list_events`, whose page count is known only at runtime: its cap is 5 pages of 100 events ([decision 7407963196](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/690#issuecomment-7407963196) point 2, a policy choice, not measured), and its exhaustion action is that the condition fails and a new planning session starts (R2b). The catch-up a reused session may trigger is the existing one.
- (b) Where the plan is stricter than its parent plan: there is no parent plan. Against the issue body, conditions 1, 2, 3 (`cross_session_inbound`), 4, 6 and 7, R3 and R6 are additions the body leaves open; [decision 7407963196](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/690#issuecomment-7407963196) point 4 adopts them.
- (c) Tests or checks that depend on code, data or behaviour neither on `main` nor in the pull request: the rule depends on the hosted tool behaviour of A1 to A4. No offline test can check it; each is listed in section 8, and [decision 7407963196](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/690#issuecomment-7407963196) point 5 accepts them by name.

## 13. Open questions for Hari

None. [decision 7407963196](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/690#issuecomment-7407963196) answered the four questions of R2:

1. The share in condition 5: 50 percent of `max_tokens` (point 3), a policy choice, not measured. On the one idle session read, the autocompact threshold was 367000 of 400000 `max_tokens`, 91.75 percent (computed by script).
2. Conditions 1, 2, 3, 4, 6 and 7, the R3 fallback and the R6 compaction rule: adopted (point 4).
3. Deployment assumptions A1 to A4: accepted by name (point 5).
4. Timing: decision 7407145612 on #687 linked and adopted (point 6).
