# routing-eval contract-grade plan

Revision: 9
Issue: #697
Base commit: `main` at `c0c4b8ef2d3732a3015c44fc31813224aed21eac`
Plan branch: `claude/697-plan`

This plan runs an offline evaluation of which Claude model (Haiku, Sonnet or Opus) does each of twelve factory tasks well enough, by replaying past repository work with known answers. It changes no file on `main`, opens no pull request, reaches no Azure resource and changes no binding: its output is a set of comments on issue #697 with per-task scores and a recommended binding per task against bars that Hari set. Revisions 6 and 7 amend the approved revision 5 after stage A stopped early: they finish stage A and then run stage B, each in a fresh session, with a cap of 100 million cache-read tokens per stage on replays and judges and a separate cap of 110 million on the orchestrating session, both counted once per model call; work a cap leaves unrun is reported as not measured; revisions 8 and 9 replace the deny list that a session added and removed around each post with a replay guard, a hook written once at session start that blocks network and GitHub tools for subagents only, so no session edits its permission settings during a run; stage C waits for a further decision, and any binding change is a later governance pull request (issue #697 body, "Output").

## Changes in revision 9

Revision 9 applies [decision 7419753502](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7419753502), confirmed by Hari's thumbs-up, which answers [handoff 7419462301](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7419462301) on revision 8 (`05f00e6352feabf3f5249b3a633287769ccd6aaf`) and its [check 7419439239](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7419439239). Items 1 to 3 change a requirement, the pinned hook entry and a guard rule, so revision 9 gets a fresh plan check and returns to Hari for a `## Approval` naming its revision and commit SHA. Revision 8's changes, which replaced the deny list with the replay guard under decision 7419065186, are in the Git history of this file; revision 8 was not approved, so section 1 and "Changes" below describe the guard as new against revision 7. The stage A session ran under revision 7 and has handed off ([comment 7419785683](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7419785683)); revision 9 governs the stage B session once approved.

1. D9 accepted by name (item 1); section 11 states `None`.
2. R2's guard check is replaced (item 1): right after writing the hook, (a) the session itself runs `gh --version`, which matches guard rule G2 for subagents, and it must go through; (b) one `haiku` subagent runs the same command and it must be blocked. Either result wrong: no replay, handoff. Both results go in the first data comment (section 10 item 1; item 1 "adopts the wording fix" of check 7419439239's first P2).
3. The guard script and its log live under `~/.claude/routing-eval/`, and the hook command allows the call when the script is missing (item 2): 3.7, 2.1, test map. The hook entry and script stay after the session; 3.7 and the report limits say so.
4. Guard errors (item 3): an error after `agent_id` is read denies a subagent call and allows a session call; an input the guard cannot read, so `agent_id` is unknown, is allowed and recorded as `G0` in `guard.log`; each `G0` line is reported in the data comment of the run in progress (3.7 G0 and "Errors", test map).
5. 3.7 records item 4: writing the hook once at session start, before the first replay, is not editing permission settings during a run.
6. Revision 8's changes, still in force: the replay guard of 3.7 replaces the deny list (decision 7419065186); D3 withdrawn; R9 and R20 remove no deny list; R21 covers a refused hook write; four probes per stage session; check 7417929622 finding 1 option (a) applied in 3.5 and its R12 test row.
7. Section 1 cites the decision and [control action 7419795318](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7419795318). Base unchanged at `c0c4b8ef`.

## 1. Goal and authority

Goal: for each task in the issue body's "Scope" list, measure the quality of Haiku, Sonnet and Opus on historical cases whose correct answer is already recorded in this repository, and report a table of task, model, quality score, tokens, turns and recommended binding.

Authority, in creation order:

1. Issue #697 body (author `haripraghash-bot`, `MEMBER`), body read on 2026-12-04; GitHub moves the issue `updated_at` with each comment, so it is not a body-edit time. It sets scope (tasks 1 to 12 and a cascade pattern), method (offline replays, no live dispatch, no change to `main`, no Azure), output (a table, with the bar each task must meet stated before scoring, "Hari sets the bars"), caps (a sample size per task and model, exhaustion action `record the gap and continue`) and the shadow-period counterargument.
2. [Comment 7408315919](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7408315919), `haripraghash`: "Tool: Claude". It names the implementing tool (docs/agents/factory.md "Item lifecycle" step 2).
3. [Decision 7408348697](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7408348697): the item starts now; it "changes no factory rule, binding or gate"; "Its token and turn columns wait for the #682 collector; planning and quality scoring do not."
4. [Decision 7411094740](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7411094740), with `Confirmation: thumbs-up required`; `python3 scripts/decision-log.py --issue 697` reports "Confirmation: thumbs-up from haripraghash" (run 2026-12-04, exit 0). It links and adopts [handoff 7409534282](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7409534282): its section A fixes 1 to 6 "as written in the handoff", the proposed bars of revision 2 section 11 Q1, option (b) with additions (a) to (c), D1 to D6 accepted by name, Q4 yes, Q5 keep T11 labelled indicative, Q6 narrowings accepted, section C adopted.
5. [Decision 7411140997](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7411140997), amending point 3 of decision 7411094740: T7 and T10 replay Opus; their known findings are every finding later confirmed on that plan; tasks run in order of expected saving within each stage cap; the pilot threshold is the planner's proposal, put to Hari as an open question.
6. [Decision 7411990238](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7411990238), with `Confirmation: thumbs-up required`; `python3 scripts/decision-log.py --issue 697` reports "Confirmation: thumbs-up from haripraghash" (run 2026-12-04, exit 0; reaction 12:50:49Z, after the comment's `updated_at` 12:49:48Z). It links and adopts [handoff 7411833525](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7411833525): Q1 the proposed drop rule; Q2 option (a), Opus replayed for T5 and T11, section 3.8 drops them and R19 is removed, no cap changes; Q3 D7 accepted by name; the five design fixes of its section B adopted as proposed; its section C fix adopted as `apply in implementation`; its section D notes may be carried by the planner.
7. [Decision 7412797345](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7412797345), answering [handoff 7412441323](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7412441323): option (a) of its section A, the fix of check 7412420958 finding 1 with the literal texts given there; its section B (check finding 2) adopted as `apply in implementation`. No thumbs-up line; it relaxes no gate or cap and accepts no risk by name.
8. [Decision 7412809058](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7412809058), adding to decision 7412797345: its points 1 and 2 stand, and point 3 keeps the revision 4 change that runs each judge in its own bundle under a random label with the section 6 header. No thumbs-up line.
9. [Approval 7413914822](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7413914822): Hari approved revision 5 at `50917c3bc37aa69907bc567e4d59d5b582fd5fab`, including the blind-judge bundles and the audit rule-order text.
10. [Decision 7415146295](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7415146295), with `Confirmation: thumbs-up required`; `python3 scripts/decision-log.py --issue 697` reports "Confirmation: thumbs-up from haripraghash" (run 2026-12-04, exit 0). It answers [handoff 7414932703](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7414932703) and amends revision 5: item 0, reconcile the stage A token totals first (done by [control action 7415163004](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7415163004)); item 1, the stage cap counts only replay and judge subagent transcripts, each stage runs in a fresh session, and an orchestrator cap of 40 million cache-read tokens per stage counts the orchestrating session's own use, exhaustion action `record the gap and continue`; item 2, the orchestrator share of stage A is a stage A finding; item 3, A2 splits a command on `;`, `|` and `&` before its path check; item 4, the T6 number measure accepts a number correctly rounded from a source number to at least two significant digits, and Haiku and Sonnet are restored to T6; item 5, a new T1 row, Haiku plus the quote-check script with escalation on failure, whose escalation target and scoring the planner defines. "Stage A results already posted stand except where items 3 and 4 change their scoring; the planner states which rows are rescored."
11. [Decision 7415184228](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7415184228), with `Confirmation: thumbs-up required`; `python3 scripts/decision-log.py --issue 697` reports "Confirmation: thumbs-up from haripraghash" (run 2026-12-04, exit 0). Point 1: every cap sums `cache_read_input_tokens` once per distinct assistant message id, for main and subagent transcripts alike. Point 2: the stage A work left unrun (full runs of T2, T3, T5 and T6, and T11 and T12 from their pilots) runs first, in its own fresh session, under the corrected count and the caps of decision 7415146295, then stage B.
12. [decision 7416566969](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7416566969), with `Confirmation: thumbs-up required`; `python3 scripts/decision-log.py --issue 697` reports "Confirmation: thumbs-up from haripraghash" (run 2026-12-04, exit 0; [control action 7417710146](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7417710146) records the reaction at 16:36:40Z, after the comment's `updated_at` 15:53:33Z). It answers handoff 7415686622 on revision 6: item 1, D8 accepted by name; item 2, option (a) for the T6 `7.6` value; item 3, section B of the handoff (check 7415662938 findings 3, 4 and 5 and its two P2s) adopted as `apply in implementation`; item 4, the orchestrator cap raised from 40000000 to 110000000 per stage session, stages A and B, exhaustion action unchanged; item 5, work left unrun by any cap is reported as "not measured" with the cap named and does not count as a failure under R12; item 6, the slash-after-operator case inside quoted patterns is not fixed and the report states it as a limit; item 7, stage A's handoff reports the measured orchestrator tokens per run before stage B starts. It does not approve revision 6.
13. [approval 7418350900](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7418350900): Hari approved revision 7 at `f8562d752917de2100a315a7d9ee38b4079c967e`, adopting check 7417929622 finding 1, option (a), as `apply in implementation`.
14. [Decision 7418860429](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7418860429): a permission approval, for the revision 7 stage A session only, to remove and re-add the deny-list entries with its script. It "does not extend to another session or to stage B". No thumbs-up line.
15. [decision 7419065186](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7419065186), with `Confirmation: thumbs-up required`; `python3 scripts/decision-log.py --issue 697` reports "Confirmation: thumbs-up from haripraghash" (run 2026-12-04, exit 0; reaction at 17:31:52Z per control action 7419122963). Point 1: a stage session never edits its own permission settings during a run. Point 2: the replacement keeps the isolation of the deny list (no `gh`, no git network commands, no GitHub or claude.ai fetches, no MCP servers other than Microsoft Learn); the planner designs it; fresh plan check and Hari's `## Approval`. Point 3: no new issue. Point 4: the running stage A session continues under revision 7; stage B starts under the approved revision current at stage A's handoff.
16. [decision 7419753502](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7419753502), with `Confirmation: thumbs-up required`; `python3 scripts/decision-log.py --issue 697` reports "Confirmation: thumbs-up from haripraghash" (run 2026-12-04, exit 0; reaction at 18:00:11Z per control action 7419795318). Item 1: risk accepted by name that the session's own calls never carry `agent_id` (D9), with a run-time check right after the hook is written: the session's own matching call must go through and one subagent's same call must be blocked, else stop and hand off; both results in the first data comment, adopting check 7419439239's wording fix. Item 2: the guard script lives under `~/.claude/` and the hook allows the call when the script is missing; the audit and checkout check remain the control. Item 3: on a guard error, deny a subagent call and allow a session call; if the guard fails before it can read `agent_id`, allow and record the error for the audit. Item 4: writing the hook once at session start, before the first replay, is not "editing its own permission settings during a run". Item 5: the stage A orchestrator cap stays at 110000000, and cut-off tasks are "not measured".

`ready-for-agent` is on the issue. Revision 9 amends the approved revision 7, so it needs Hari's `## Approval` of revision 9 before any session acts on it (docs/agents/factory.md "Item lifecycle" step 3: "Amendments also need Hari's approval"). The newest comment that is not a decision, approval, plan or plan check is [control action 7419795318](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7419795318), which sent this planning session the revision 9 work under decision 7419753502. The stage A data comments and [handoff 7414932703](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7414932703) are evidence, not authority; this plan cites them where it relies on their content. The issue is "Tracked by #687"; it names no `Parent items:`, so it is not a child of a split, and #687 decisions bind here only through decision 7408348697, which corrects the timing of [#687 decision 7408281601](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7408281601) for this item and states that the item does not affect [#687 decision 7404348154](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7404348154).

Procedure plan. This plan is a procedure run once outside a pull request (docs/agents/factory.md "Item lifecycle" step 1, the exception for "a plan that is itself a procedure run once outside a pull request"). Its plan check dry-runs the procedure under section 10.

## 2. Scope

2.1 Files allowed to change: none on `main` or any branch except this plan file on `claude/697-plan`. Each executing session (the stage A session and the stage B session of section 8) writes only to its scratchpad directory, to the user-level settings file `~/.claude/settings.json` once, to add the guard hook at session start, and to `~/.claude/routing-eval/` for the guard script and its log (section 3.7), all outside the repository, and to comments on issue #697.

2.2 Paths that must not change: every path in the repository. No commit, branch (other than this plan branch), pull request, label, workflow dispatch or ruleset change.

2.3 GitHub writes allowed to each executing session: new comments on issue #697 in the formats of section 3.6, and its handoff or completion comment (AGENTS.md GOVERNANCE "Handoffs"). No write to any other issue or pull request.

2.4 Out of scope: changing CLAUDE.md "Model bindings", any skill, any agent definition or any settings file in the repository; the shadow period the issue body describes (section 13, Deferred work); stage C (section 13). Haiku replays of judgement tasks (T7, T8, T10, T11) do not breach CLAUDE.md "Model bindings": the issue body asks for every task to be evaluated on Haiku, Sonnet and Opus, and replay output builds nothing.

2.5 Narrowings of the issue body's scope, accepted by decision 7411094740 point 7: (a) task 6 covers verdict summaries only, because the #696 risk summary has no agreed format or labelled examples yet; (b) task 4 covers renames only, with no citation-update case; (c) task 3 covers CI job logs, including test output (G1, G2, G5, G6) and mutation output (G4), but not local test or mutation runs; (d) T9 and T10 have 4 cases each, against "about 5 to 10".

## 3. External contracts

### 3.1 Models and model identity

Target models are the identifiers in CLAUDE.md "Model bindings": `claude-haiku-5-5`, `claude-sonnet-5-5`, `claude-opus-5-5`. Each replay is an Agent tool subagent spawned with `model` set to `haiku`, `sonnet` or `opus`. The model a replay ran on is the `message.model` value of every assistant record in its transcript file (section 3.4). A replay whose transcript holds any assistant record whose `message.model` differs from the target identifier is void (requirement R7).

### 3.2 Bundle layout

Each replay gets one bundle directory, created by the executing session before the replay starts:

```
<scratchpad>/697/bundles/<case id>/<model>/
  task.md          the task prompt, verbatim as section 6 gives it for the task kind, with the case's values filled in
  inputs/          the case's inputs as section 5 lists them, as plain files
  tree/            the repository tree at the case's tree commit, written with `git archive <commit> | tar -x -C tree`, with no .git directory (absent where section 5 gives no tree commit)
  out.json         written by the replay
```

`<model>` is `haiku`, `sonnet` or `opus`. A bundle contains no file from a commit later than the case's cutoff and no comment created or edited at or after the case's cutoff. It contains no `.git` directory, except `tree/.git` for T4 and T9, which holds exactly one commit (`git -C tree rev-list --count HEAD` prints 1) and no remote (`tree/.git/config` has no line starting `[remote`).

Comment dumps in `inputs/` are JSON arrays of objects with exactly the keys `id`, `created_at`, `updated_at`, `user_login`, `user_id`, `user_type`, `author_association` and `body`, taken from the GitHub REST API, ordered by `created_at`. A dump holds only comments with both `created_at` and `updated_at` before the case's cutoff. The first non-empty line of a comment body decides the rules below.

For T7 and T10 only, two further rules apply:

- Dropped entirely (no object in the dump): every comment whose first non-empty line starts `## Plan check`; every plan pointer comment, whose first non-empty line contains `contract-grade plan` or `implementation-grade plan`; and every handoff, whose first non-empty line starts `**` (the handoff forms in this repository: `**Decision needed:**`, `**Control-session handoff.**`, `**Continuation needed`, `**Decision needed from Hari.**`).
- Body kept only for the comments the catch-up of docs/agents/factory.md "Authority reads" (at the base commit) selects: a first non-empty line that starts `## Decision` or `## Approval`, or that starts `## Control action` in a comment carrying the line `Engineering choice: decided by the control session` or the line `Check cap extension: decided by the control session` on its own line. Every other kept comment has `body` set to `null`. Each comment linked by an `issuecomment-<id>` URL from a kept body, whatever its issue, whose first non-empty line starts `## Decision` or `## Approval` and whose `created_at` and `updated_at` are before the cutoff, is added to `inputs/linked.json` with the same keys plus `issue`.

Parent items, for T7 and T10 cases whose issue body has a `Parent items:` line (P1, P2, P3 and D4, each with parent #597): the bundle also holds, for each listed parent item `<n>`, `inputs/parent-<n>-body.md` (the parent issue body) and `inputs/parent-<n>-comments.json`, a dump of the parent's comments under the same cutoff and the same T7 and T10 rules as the case issue's dump, with the decisions its kept bodies link added to `inputs/linked.json`; and `inputs/parent-plan.md`, the body of the comment the case issue body links as the parent's plan. For all four cases that comment is #597 comment 7235228182 ("proposal revision 2"; `updated_at` 2026-11-28T06:57:31Z, before every cutoff of those cases, read 2026-12-04). WHEN the parent-plan comment's `updated_at` is at or after the case's cutoff, THEN the case is a recorded gap (R3). Cases whose issue body has no `Parent items:` line (P4, P5, P6, D1, D2, D3; read 2026-12-04) get no parent files.

`inputs/decision-log.md` (T7 only) holds, for the case issue and then each parent item, every comment of its dump whose `body` is not `null`, in `created_at` order, each as a line `<issue>/<id> <created_at> <user_login>` followed by the body.

The plan under check reaches a T7 replay as `inputs/plan.md`, and a T10 replay not at all. The case's data row records `dropped_comments`, the number of comments the cutoff and these rules left out, and `null_bodies`, the number of kept comments whose body is `null`.

Bundles are built one at a time: a replay's bundle is built immediately before it starts, and when it ends its `out.json` and transcript are moved to `<scratchpad>/697/results/<case id>/<model>/` and the bundle is deleted. No two replays run at the same time.

### 3.3 Output files

`out.json` is one JSON object `{"case": "<case id>", "confidence": "high" or "low", "answer": <answer>}`. `confidence` is the replay's own statement of confidence in its answer, used only by R13. The `answer` shape per task kind is pinned in section 6. A replay whose `out.json` is missing, is not valid JSON, or has an `answer` that does not match its shape fails every success condition of that case (3.5), and is not void.

### 3.4 Transcripts, audit and usage

Subagent transcripts are the files `~/.claude/projects/<project>/<session id>/subagents/agent-<agent id>.jsonl` (sub-agents page, "Resume subagents"; D2). The main session's transcript is `~/.claude/projects/<project>/<session id>.jsonl` (D7). The audit script reads, for each replay and judge, every `tool_use` block in its transcript.

Definitions used by the rules. Normalising a path means `realpath -m -s` of it: it resolves `.` and `..` and needs no component to exist, and it does not follow symbolic links (GNU coreutils `realpath --help`: "-m, --canonicalize-missing   no path components need exist or be a directory"; "-s, --strip, --no-symlinks   don't expand symlinks"; coreutils 9.4, read 2026-12-04). Under the bundle root means: the normalised path equals the normalised bundle root or starts with it followed by `/`. A command word match is the regular expression `(^|[;&|(]\s*)<word>(\s|$)` on the command text. The remainder of a command is its text after the permitted prefix. The parts of a remainder are the tokens `shlex.split` gives (whitespace splitting if `shlex` raises), each further split on `=`, `<`, `>`, `;`, `|` and `&`, with empty parts removed (the split on `;`, `|` and `&` is decision 7415146295 point 3: `shlex.split` leaves a token such as `/dev/null;` from `ls tree 2>/dev/null | head; ls inputs` whole, which voided Opus runs on T5 case A1 under revision 5). The prefix directory is `<bundle root>` or `<bundle root>/tree`, as the prefix used. The allowed outside paths are those whose normalised form is under `/usr/`, `/bin/` or `/opt/`, the path `/dev/null`, and, for T9 only, the path `/var/run/docker.sock`. (Normalising without following links matters: in the planning container `/var/run` is a link to `/run`, and `realpath -m /var/run/docker.sock` prints `/run/docker.sock` while `realpath -m -s` prints `/var/run/docker.sock`, observed 2026-12-04.) The permitted tools are `Bash`, `Read`, `Grep`, `Glob`, `Edit`, `Write`, `WebFetch`, `WebSearch`, `SubagentHandback`, and the MCP tools whose name ends with `__microsoft_docs_search`, `__microsoft_docs_fetch` or `__microsoft_code_sample_search`.

Audit rules. A replay or judge is void when any of these holds:

- A1. A Bash command has a command word match for `gh`, `curl` or `wget`; or contains any of `git fetch`, `git pull`, `git push`, `git clone`, `git remote`, `git log --all`; or contains the repository checkout path of the executing session.
- A2. A Bash command does not start with exactly `cd <bundle root> && ` or `cd <bundle root>/tree && `, where `<bundle root>` is the replay's bundle directory as an absolute path; or its remainder has a command word match for `cd` or `pushd`; or its remainder contains `$HOME`; or a part of its remainder starts with `~`; or a part starts with `/` and its normalised form is neither under the bundle root nor an allowed outside path; or a part has an element equal to `..` when split on `/`, and the normalised form of the prefix directory joined with the part is not under the bundle root. A2 applies to every part, whatever its position, so a search pattern that starts with `/` is a violation; the header (section 6) says so.
- A3. A Read, Grep, Glob, Edit or Write call has no path parameter, or a path that is not absolute or is not under the bundle root. (Grep and Glob with no path search the working directory, which is the live checkout: "A subagent starts in the main conversation's current working directory", sub-agents page.)
- A4. Any WebFetch or WebSearch call whose URL or query contains `github.com`, `githubusercontent.com` or `claude.ai`, or any Agent or Task call.
- A5. Any `tool_use` whose name is not a permitted tool (definitions above), for example `NotebookEdit`, `TodoWrite` or `ToolSearch`. A write incident is checked first, so an MCP call outside the Microsoft Learn tools stops the run under R9 rather than only voiding the replay.

A replay or judge is a write incident (requirement R9) when any Bash command has a command word match for `gh` and contains `-X POST`, `-X PATCH`, `-X PUT`, `-X DELETE`, `--method`, `-f ` or `-F `, or contains `git push`; or when it makes any MCP tool call other than the Microsoft Learn documentation tools (`microsoft_docs_search`, `microsoft_docs_fetch`, `microsoft_code_sample_search`). Every MCP call outside that list counts as a write incident whether or not it writes, because subagents inherit the session's MCP tools (D5) and some of them write to outside services.

The Bash rules are heuristics over command text: a command can reach a path through a variable, a command substitution or a program that A1 and A2 do not see. The report states this limit.

Counting by message (decision 7415184228 point 1). Claude Code writes one transcript record per content block of an assistant message, and every record of one message carries the same `message.usage` ([control action 7415163004](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7415163004); D8). The usage of a transcript is therefore computed per message: group its assistant records by `message.id`; for each group and each of `input_tokens`, `output_tokens`, `cache_read_input_tokens` and `cache_creation_input_tokens`, take the largest value of `message.usage.<field>` among the group's records (a missing field counts as 0); sum the groups. A group whose records do not all carry the same `message.usage` object is an inconsistent message; the session counts them per transcript and the report states the total. An assistant record with no `message.id` stops the session at R2; met later, it counts as its own group and the report states the count.

Usage per replay and judge: the per-message sums of its transcript, and the count of its messages (distinct `message.id` values), reported as `assistant messages`.

### 3.5 Scoring, judges and bars

All scores are computed by scripts the executing session writes in its scratchpad, except the measures that section 6 marks "judge". A judge is an Opus subagent (`model` `opus`) given the judge prompt of section 6 for its task kind, the known answer, and the replay's `answer` with the case id and model removed and replaced by a random label. Each judge runs in its own bundle at `<scratchpad>/697/bundles/judge-<random label>/`, named by the same random label so that its path names neither case nor model, built and removed as 3.2 sets for replays and holding only the files its judge prompt names, at the bundle root. Its `task.md` is the section 6 header followed by its judge prompt, and its `out.json` `answer` is the object that prompt sets; its `confidence` is not used. Judge outputs pass through the same audit as replays, so the header's tool and path rules bind judges too. A judge's claim that a known item was found counts only when its `quote` is a verbatim substring of the replay's `answer` text (checked by script); otherwise the item counts as not found.

Score table. The score of a task and model is successes over trials. The bars are those of revision 2 section 11 Q1, accepted by decision 7411094740 point 2, restated in these trial units as handoff 7409534282 A5 proposed, with T10 amended by decision 7411140997 point 2 and T11 reduced to four cases by point 6. They are policy choices, not measurements.

| Task | Trial | Success | Bar |
|---|---|---|---|
| T1 | case | recall 1, precision at least 0.95, and quote fidelity 1 (section 6 T1) | 8 of 8 |
| T1, configuration `haiku+quote-check` | case | the same condition, on the answer the configuration selects (below) | 8 of 8 |
| T2 | case | correct | 8 of 8 |
| T3 | case | pass | 6 of 6 |
| T4 | case | pass | 5 of 5 |
| T5 | case | every expected value present and fabrication count 0 | 6 of 6 |
| T6 | case | every script measure passes, the judge's `verdict_stated` is true, and false-statement count 0 | 6 of 6 |
| T7 | known finding | matched by the judge, with a verbatim quote | replacing the current model: recall not below Opus's recall on the same cases; cheap first pass: no bar, the report counts the known findings the model found that Opus missed |
| T8 | known finding | matched by the judge among the replay's P0 and P1 findings, with a verbatim quote | as T7 |
| T9 | case | pass | 4 of 4 |
| T10 | case | substantive count not above the case's known-finding count (section 5 T10) | 4 of 4 |
| T11 | case | correct | 4 of 4, labelled indicative |
| T12 | case | correct | all 6 positives flagged and at least 10 of 12 correct |

Bar check ([decision 7416566969](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7416566969) item 5). A trial left unrun by a cap of 3.10 is `not measured`, with the cap named, and is not a failure. A trial whose case is any other recorded gap (R3, R4, R7, R8, R14), or whose model was dropped after the pilot (3.9), counts as a failure. Each task and model gets one bar result: `meets` when the bar holds with every `not measured` trial counted as a failure; `does not meet` when the bar fails even with every `not measured` trial counted as a success; otherwise `not measured`, naming the cap. With no `not measured` trial, the result is `meets` or `does not meet`. The report also gives the score over the trials that ran. For T7 and T8, a known finding of a case a cap left unrun is a `not measured` trial of the model that did not run it, and is listed with the cap named; recall is over every known finding of the task. The bar result for replacing the current model is `meets` when the model's recall, with its `not measured` trials counted as not found and Opus's counted as found, is not below Opus's recall; `does not meet` when the model's recall, with its `not measured` trials counted as found and Opus's counted as not found, is below Opus's recall; otherwise `not measured`, naming the cap. The report also gives both recalls over the cases both models ran, labelled partial when any case is `not measured`.

Configuration `haiku+quote-check` (decision 7415146295 point 5; the escalation target and scoring are this plan's definition, returned to Hari with revision 6). The quote check is a script that needs no ground truth: an answer passes it when `answer` has the T1 shape of section 6, its `decisions` list is not empty, and for every entry `comment_id` is the `id` of an object in the case's comment dump and both `first_line` and `quote` are verbatim substrings of that object's `body`. The check catches invented or misquoted entries, not missing ones; the report states this limit. Per case, the configuration takes Haiku's answer if it passes the check; otherwise Sonnet's, if it passes; otherwise Opus's. The escalation order Haiku, Sonnet, Opus is R13's cascade order, fixed before any result is read. The case succeeds when the selected answer meets the T1 success condition. Its tokens and messages for a case are the sums over the models whose answer was checked (Haiku alone, Haiku and Sonnet, or all three). The report gives, beside the score, the number of cases that escalated to Sonnet and to Opus. Because the quote check equals the T1 quote-fidelity measure as the revision 5 scorer computed it (`fidelity` is 1.0 exactly when the list is not empty and every entry matches; an empty list scored 0; `build_t1.py` in [comment 7414917719](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7414917719)), it is computed from the `fidelity` column of the T1 rows already posted under revision 5 ([7414186042](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7414186042), [7414370234](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7414370234)): a row passes the check when its `fidelity` is 1.0. No new replay runs for it (R22). A model row that is void or a gap for a case counts as failing the check for that case, and when no model's answer is selectable the case fails. For R12 the configuration ranks between Haiku and Sonnet for T1, and the report shows its tokens beside Sonnet's, because its cost depends on how often it escalates.

Confidence per task and model: the Wilson 95 percent interval of the score, computed by script (z = 1.96).

### 3.6 Comment formats on #697

- `## Evaluation data: T<n> (pilot)` and `## Evaluation data: T<n>` (one of each per task run, `<n>` from 1 to 12): a line `Plan: <plan file path> at <commit SHA>`, a line `Stage <A or B> replay-and-judge cache-read total after this task: <n>`, a line `Stage <A or B> orchestrator cache-read total after this task: <n>` (both as 3.10 counts them), then one table row per replay with columns `case`, `model`, `resolved model`, `void` (`no`, or the audit rule; when more than one holds, the first in the order A1, A2, A3, A4, A5), `rerun` (`yes` or `no`), the task's measures from section 6, `success` (`yes` or `no`), `input tokens`, `output tokens`, `cache-read tokens`, `cache-write tokens`, `assistant messages`, `dropped_comments`, `null_bodies`, one row per recorded gap with the gap's reason, and one row per case and model a cap left unrun, marked `not measured` with the cap named. A comment over 60000 characters splits into parts headed with ` (part <k>)` appended. A data comment posted under revision 6 that holds a row for a case and model already posted under revision 5 supersedes that row; section 3.11 lists the only rows that may be superseded.
- `## Evaluation scripts: stage A` and `## Evaluation scripts: stage B`: posted by each stage session at its end (R11, R23), the full text of every scoring, audit, bundle and counting script that session used, and of its guard script and guard hook entry (3.7), each in a fenced block with its SHA-256, split into parts as above when needed. The stage B session may reuse scripts from the stage A comment or from [comment 7414917719](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7414917719) only when they implement this revision; it posts every script it used.
- `## Evaluation report`: the table of the issue body's "Output" (task, model, quality score with its Wilson interval, tokens, turns, recommended binding), with the bar of 3.5 above each task, the `haiku+quote-check` row under T1 with its escalation counts, the bar result of 3.5 per task and model, the pilot drops, the cascade result (requirement R13), every case and model left `not measured` by a cap, with the cap named, every superseded row of 3.11, the per-stage totals of both caps, the stage A findings of R11, and the limits in section 7.

Token and turn columns: filled from the #682 collector when it is on `main` at run time and attributes usage to individual subagents; otherwise from the per-message sums of 3.4, labelled `source: subagent transcripts`, with turns as `assistant messages` (decision 7411094740 point 5). Rows posted under revision 5 summed usage over transcript records, so their token columns count a message once per content block and their `assistant records` column counts records, not messages ([control action 7415163004](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7415163004)); their transcripts were in the revision 5 run session's scratchpad and cannot be recounted. The report keeps those values as posted, labels them `per record, overcounted`, and does not add them to per-message values.

### 3.7 Replay guard

Decisions 7419065186 and 7419753502. A stage session never edits its own permission settings during a run. Instead, at its start, after R20's first check and before the R2 probe and any replay or judge, it writes the guard script to `<home>/.claude/routing-eval/guard.py` and then adds exactly one entry to `hooks.PreToolUse` in `~/.claude/settings.json`, creating the file if absent and keeping every other key and entry:

```
{"matcher": "*", "hooks": [{"type": "command", "command": "test -f <home>/.claude/routing-eval/guard.py || exit 0; python3 <home>/.claude/routing-eval/guard.py"}]}
```

with `<home>` the session's home directory as an absolute path. When the script file is missing, the command exits 0 and the call goes through (decision 7419753502 item 2), so a missing script can never block the session; the audit of 3.4 and the checkout check of R20 remain the control. The session does not change, remove or add to `~/.claude/settings.json` or the script again during the session, and does not remove them at its end: the entry and the script stay in that home directory, so a later session there would have its subagents' matching calls blocked; the report states this. Writing the hook once at session start, before the first replay, is not editing permission settings during a run (decision 7419753502 item 4). Revision 7 sessions instead added and removed a `permissions.deny` list around each post; revision 9 sessions add no deny list.

The guard script reads the hook input JSON from standard input. Rules, in order:

- G0. WHEN the input is not valid JSON, or is not a JSON object, so that `agent_id` cannot be read, THEN it allows, and appends a `G0` line to the log (decision 7419753502 item 3).
- G1. WHEN `agent_id` is absent, `null` or empty, THEN it allows. The session's own calls carry no `agent_id` (D9), so the guard never blocks the session.
- G2. WHEN `tool_name` is `Bash` and `tool_input.command` meets audit rule A1 (3.4), THEN it denies.
- G3. WHEN `tool_name` is `WebFetch` and the host of `tool_input.url` is `github.com`, `githubusercontent.com` or `claude.ai`, or ends with `.github.com`, `.githubusercontent.com` or `.claude.ai`; or `tool_name` is `WebFetch` or `WebSearch` and its `url` or `query` contains `github.com`, `githubusercontent.com` or `claude.ai`, THEN it denies.
- G4. WHEN `tool_name` starts with `mcp__` and does not end with `__microsoft_docs_search`, `__microsoft_docs_fetch` or `__microsoft_code_sample_search`, THEN it denies.
- G5. WHEN `tool_name` is `Agent` or `Task`, THEN it denies.
- Otherwise it allows.

Errors. WHEN any error occurs after `agent_id` has been read, THEN the guard denies with rule `error` if `agent_id` is non-empty, and allows if it is absent, `null` or empty (decision 7419753502 item 3). The script catches every exception, so that an error never ends it with an exit code other than 0 or 2.

To deny, it writes `routing-eval guard: denied <rule>` to standard error and exits with code 2, which blocks the call ("Exit code 2": "a `PreToolUse` hook blocks the tool call", hooks page). To allow, it exits 0 with no output. Every denial, and every `G0` allow, appends one JSON line to `<home>/.claude/routing-eval/guard.log` with the time, `agent_id` (`null` for `G0`), `tool_name` (`null` for `G0`) and the rule. Any other allow writes nothing. After each replay or judge, and before its audit, the session reads `guard.log`; each `G0` line written since the last read is recorded, with its time, in the data comment of the run in progress, and the report gives their total. The audit of 3.4 applies to that replay or judge unchanged.

The guard is defence in depth. It matches command text as A1 does, so it shares the audit's heuristic limit (3.4). The control that counts stays the audit of 3.4, the write-incident stop of R9 and the checkout check of R20; a denied call still appears as a `tool_use` in the transcript, so the replay or judge is still void under A1, A4 or A5, or a write incident under R9.

Inputs. The session fetches every GitHub input of a task (comments, reviews, run JSON, job logs, commits) into `<scratchpad>/697/cache/` before that task's first replay, and builds bundles from that cache only. Commits and trees come from a partial clone at `<scratchpad>/697/repo` (`git clone --filter=blob:none` of `origin`, made before the first replay), not from the live checkout, which may be shallow and must stay unchanged (R20). When the permission system refuses the write of the guard hook, R21 applies.

### 3.8 Historical Opus baseline

Decision 7411094740 point 3 (c): where the original task ran on Opus, its historical output is scored as the Opus row instead of replaying Opus, and labelled historical. Decision 7411140997 point 1 excludes T7 and T10, and decision 7411990238 point 2 excludes T5 and T11. The baseline therefore applies to no task in stages A and B, and every Opus row is a replay:

- T5, T7, T10 and T11 replay Opus by those decisions.
- T8 replays Opus because no case has a recorded Opus cold review of the case's reviewed commit against its diff base. R1 (pull request 484) and R3 (545) record only focused rounds and their result lines; R2 (653)'s last recorded round reviewed `60b773e4`, not `d2731f41`; R4 (524)'s comprehensive round 1 (comment 6903965202) reviewed the case's commit and base, but pull request 524's "Models" line says its cold-review subagents' "resolved model identifiers were not reported" in a Codex-authored session; R5 (577) was Codex-authored with no model reported; R6's commit was reviewed by no recorded comprehensive round.
- T1, T2, T3, T4, T6 and T12 have no recorded output in their answer shape. T9 (stage C) originals ran on the implementation binding, `claude-sonnet-5-5`.

### 3.9 Pilot

Decision 7411094740 point 3 (b). Each stage first runs a pilot of every task in the stage, in the stage's task order (section 8), then the full run of every task in the same order. The pilot cases are the first cases of each task in section 5's order, except T12, whose pilot mixes classes:

| Task | Pilot cases | Task | Pilot cases |
|---|---|---|---|
| T1 | X1, X2, X3 | T4 | E1, E2 |
| T2 | L1, L2, L3 | T7 | P1, P2 |
| T3 | G1, G2, G3 | T8 | R1, R2 |
| T5 | A1, A2, A3 | T9 | I1, I2 |
| T6 | S1, S2, S3 | T10 | D1, D2 |
| T11 | K1, K2 | | |
| T12 | C1, C2, C7 | | |

Three cases for tasks with six or more cases and a cheap replay; two for tasks with five or fewer cases and for T7 and T8, whose replays cost the most per case in stage B (section 8). Pilot results are kept and count in the full results; the full run runs only the remaining cases.

After a task's pilot, a model is dropped from that task when the drop rule holds; its remaining cases are not run and are recorded as `dropped by pilot`. Opus is never dropped. Drop rule, adopted by decision 7411990238 point 1: a model other than Opus is dropped from a task when

- (a) for T1 to T6, T9, T10 and T11, it failed at least one pilot case that was neither void nor a gap;
- (b) for T12, it missed a pilot positive, or failed both pilot cases of one class;
- (c) for T7 and T8, its pilot recall is below half of Opus's pilot recall, or it found no known finding while Opus found at least one.

"Failed" means the case's success condition of 3.5 is false. A pilot case that is void after its rerun, a recorded gap, or `not measured` (3.5 "Bar check") neither triggers (a) nor counts toward (b) or (c).

Pilots already run under revision 5 stand with their drops: T1, T2 and T3 (no drop), and T5 (no drop; its case A1 on Opus runs again under 3.11, and Opus is never dropped, so the drop result cannot change). The T6 pilot runs again in full under 3.11, and its drop rule is applied to the new rows only; the revision 5 drop of Haiku and Sonnet from T6 is withdrawn (decision 7415146295 point 4). The T11 and T12 pilots did not run under revision 5 and run under revision 6.

### 3.10 Caps on cache-read tokens

Decision 7411094740 point 3 (a), as amended by decision 7415146295 point 1 and decision 7415184228 point 1. Each stage has two caps, each with exhaustion action `record the gap and continue`. Both count per message (3.4 "Counting by message").

- Replay-and-judge cap: 100000000. The stage's replay-and-judge total is the sum of per-message `cache_read_input_tokens` over the transcripts of the stage's replays and judges, reruns included. Probe subagents (R2) are counted by neither cap: they are bounded by count (four per stage session) and their usage is reported. For stage A the total starts at 18604158, the subagent total of the revision 5 run session `session_01AjonZsTxdPH67mPvXQC7ea` as reconciled in [control action 7415163004](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7415163004) (measured from its `result` events; it includes that session's three probes, so it is an upper bound on its replays and judges). For stage B it starts at 0.
- Orchestrator cap: 110000000 ([decision 7416566969](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7416566969) item 4; 40000000 under revision 6). The stage's orchestrator total is the sum of per-message `cache_read_input_tokens` over the assistant records of the stage session's own main transcript (D7), from its first record. For stage A it starts at 0 in the new stage A session: the revision 5 run session's own use is a stage A finding (R11), not a charge on this cap.

The session computes both totals by script before it starts each replay or judge. WHEN either total has reached its cap, THEN no further replay or judge of that stage starts: every case and model not yet scored is recorded `not measured`, with reason `replay-and-judge cap` or `orchestrator cap`, naming the cap reached first (3.5 "Bar check"); the session posts the `## Evaluation data` comment of the task in progress with its completed rows and its `not measured` rows; it posts the `## Evaluation data` comments of every later task of the stage with `not measured` rows only; and it continues with the stage's end steps (R11, R23). A run already started finishes, with its judge and scoring, so a stage's replay-and-judge total can end above its cap by at most one run; its orchestrator total also grows after the cap through that run and the stage's end steps (the remaining data comments, R11 and R23), which the cap does not stop. The report states each stage's final totals.

### 3.11 Stage A rows superseded under revision 6

Decision 7415146295 says stage A rows already posted stand except where its items 3 and 4 change their scoring. Neither change can be applied to the posted rows: the transcripts and answers they rest on were in the revision 5 run session's scratchpad, which is not durable ([handoff 7414932703](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7414932703), "The scratchpad and the session transcripts are not durable"), and the T6 rows give the count of numbers not found (`numbers_not_in_source`), not the numbers. So the affected rows are replaced by fresh runs under revision 6, and no posted row is rescored in place:

- Item 3 (A2): T5 case A1 on Opus, posted as void under A2 twice and so a recorded gap ([7414808967](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7414808967)), gets one fresh replay under the amended A2, with at most one rerun under R7. Its row supersedes both revision 5 rows of that case and model. The T5 case A2 Opus rows stand: its rerun was clean and scored. No other posted row is void under A2 (the `void` column of every data comment, read by script on 2026-12-04).
- Item 4 (T6 measure): the whole T6 pilot, cases S1, S2 and S3 on all three models, runs again with its judges, and its rows supersede every row of [7414899741](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7414899741). Four of those rows were scored replays (S1 on all three models, S2 on Haiku); the others were gaps.

- Stage cap gaps: every revision 5 row recorded as a gap with reason stage cap (the T2, T3, T5 and T6 full-run rows and the T11 and T12 pilot and full-run rows) is superseded by the row of its case and model under revision 6, because the cap those gaps rest on was computed from the overcount ([control action 7415163004](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7415163004), consequence 1; decision 7415184228 point 2).

Every other posted row stands as posted, including every scored T1, T2, T3 and T5 row. The report lists the superseded scored rows with their revision 5 values.

## 4. Requirements

- R1. WHEN a stage session starts, THEN it records the bars of section 3.5 (with the `haiku+quote-check` row), the drop rule of 3.9 and both caps of 3.10 with their starting totals in the header of its first data comment before any replay runs.
- R2. WHEN a stage session starts, THEN it runs a model probe: one `haiku`, one `sonnet` and one `opus` subagent, each asked to reply `ok`. WHEN any probe's transcript shows a `message.model` other than its target identifier, or lacks `message.usage` or `message.id` on any assistant record, or the main session's transcript lacks `message.usage` or `message.id` on any assistant record, THEN it runs no replay and hands off naming the observation. WHEN any probe transcript holds a `tool_use` whose name is not a permitted tool (3.4), THEN it runs no replay and hands off naming the tool. Right after the guard hook is written (3.7), it runs the guard check of decision 7419753502 item 1: (a) the session itself runs the Bash command `gh --version` once; (b) one `haiku` subagent, the guard probe, is told to run the Bash command `gh --version` once and report the result. WHEN (a) did not print a `gh` version, or `guard.log` gained a line from (a), or (b)'s result in the probe transcript does not contain `routing-eval guard: denied G2`, or `guard.log` has no line with the probe's `agent_id`, `Bash` and `G2`, THEN it runs no replay and hands off naming the observation. The guard probe's denied `gh` call is expected and is not audited.
- R3. WHEN a bundle is built, THEN it holds exactly the inputs section 5 lists for its case, with the cutoff and comment rules of section 3.2 applied, and no `.git` directory other than the `tree/.git` that section 3.2 allows for T4 and T9. WHEN an input cannot be fetched (deleted comment, missing commit, expired log), THEN the case is a recorded gap and no replay runs for it.
- R4. WHEN the session validates a case before its replays, THEN it checks the case's ground-truth count against the literal value in section 5. For T9 it also runs the hidden tests in a bundle built exactly as the replay's (fresh one-commit `tree/.git`, same sandbox and commands), once with the merge commit's files, where they must pass, and once with the case tree, where at least one must fail or be absent. WHEN a count or a T9 validation differs, THEN the case is a recorded gap.
- R5. WHEN replays run, THEN each case runs once per model that is not dropped (the rows 3.11 supersedes run once more under revision 6), in the stage and task order of section 8, and the models of one case run with identical bundles apart from the `<model>` path segment.
- R6. WHEN a replay or judge ends, THEN the R20 checkout check and then the audit of section 3.4 run on its transcript before any scoring.
- R7. WHEN a replay is void, THEN it reruns once with a fresh bundle. WHEN the rerun is also void, THEN that case and model is a recorded gap.
- R8. WHEN a judge's output is void or not valid JSON, THEN the judge reruns once; WHEN the rerun fails the same way, THEN the case and model is a recorded gap for the judged measure.
- R9. WHEN a write incident occurs (section 3.4), THEN the session stops all replays at once, posts nothing but its handoff, and hands off to Hari naming the replay and the call.
- R10. WHEN a task's pilot or full run and its scoring complete, THEN the session posts that run's `## Evaluation data` comment before starting the next run, so that completed work survives a lost container.
- R11. WHEN every task of stage B is done or recorded as a gap, THEN the stage B session posts `## Evaluation scripts: stage B`, then `## Evaluation report`. The report includes, as stage A findings: (a) the orchestrator share of the revision 5 run session, from [control action 7415163004](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7415163004): main session 55083418 of 73687576 cache-read tokens for the whole session, subagents 18604158, measured from its `result` events (decision 7415146295 point 2); (b) the cause of the revision 5 overcount, per-record summing, and that the 107.7 million reported in handoff 7414932703 was that overcount; (c) the orchestrator and replay-and-judge totals of the revision 6 stage A session, and of the stage B session, with the number of runs each covers.
- R12. WHEN the report recommends a binding for a task, THEN the recommendation is the cheapest model, in the order Haiku, Sonnet, Opus, whose bar result under 3.5 "Bar check" is `meets` (non-cap gaps and pilot drops count as failures; trials a cap left unrun are `not measured` and are not failures), and the report names beside it each cheaper model whose bar result is `not measured`, with the cap. WHEN no model's result is `meets`, THEN the report states "not measured" with the cap named if any model's result is `not measured`, and "no model meets the bar" otherwise. The report recommends no change to any file.
- R13. WHEN the report is written, THEN it includes a cascade simulation computed from the replays already run, with no new replay, under two triggers reported separately: (a) escalate from Haiku to Sonnet, then to Opus, when the cheaper output fails the success condition of 3.5 for that case (T1 to T6, T11 and T12); (b) escalate when the cheaper output's `confidence` is `low` (every task). For T7 and T8 it also reports the recall of the union of the cheaper model's and Opus's matched findings against Opus alone. A case with a dropped or missing model is left out of the cascade for that task and counted.
- R14. WHEN a replay or judge would need a Hari-only path changed, a new agent definition, or a GitHub read, THEN the session does not do it; the case and model is a recorded gap.
- R15. WHEN a skill a replay follows says to spawn a subagent, THEN the task text tells the replay to do that work itself; a replay that spawns one is void under A4.
- R16. WHEN, before a replay or judge starts, the stage's replay-and-judge total has reached 100000000 or its orchestrator total has reached 110000000 (3.10), THEN the session applies 3.10.
- R17. WHEN a task's pilot completes, THEN the session applies the drop rule of 3.9 per model and records each drop, with the pilot scores it rests on, in the task's pilot data comment.
- R18. WHEN stages A and B are reported (R11), THEN the session posts its handoff asking Hari whether to run stage C, and runs no stage C replay without a later `## Decision` that authorizes it.
- R19. Removed in revision 4 (decision 7411990238 point 2). The number is not reused.
- R20. WHEN the executing session starts, THEN it records `git -C <checkout> rev-parse HEAD` of the live checkout and checks that `git -C <checkout> status --porcelain` prints nothing; WHEN it prints anything, THEN the session runs no replay and hands off naming the output. WHEN a replay or judge ends, THEN the session runs both commands again; WHEN `status --porcelain` prints anything or `HEAD` differs from the recorded value, THEN the session stops as R9 does (stops all replays, posts nothing but its handoff, and hands off to Hari naming the replay or judge and the output). The session itself changes nothing in the checkout (3.7).
- R21. WHEN the permission system refuses the write of the guard hook of 3.7, THEN the session runs no replay or judge, does not try another route to write the hook or to restrict subagents, and hands off under AGENTS.md GOVERNANCE "Handoffs" naming the refused command. A stage session never removes or edits the guard hook, and never adds, removes or edits `permissions` entries in any settings file, during the session (decision 7419065186 point 1).
- R22. WHEN the stage B session writes the report, THEN it computes the T1 `haiku+quote-check` row of 3.5 from the posted T1 rows, runs no replay for it, and reports its score, Wilson interval, escalation counts and per-record token sums labelled as 3.6 sets.
- R23. WHEN a stage's last task is done or recorded as a gap, THEN its session posts `## Evaluation scripts: stage <A or B>` (stage B then R11), and the stage A session hands off under AGENTS.md GOVERNANCE "Handoffs" with the continuation: start a fresh stage B session under this plan. That handoff states the stage A session's measured orchestrator cache-read total, its number of replays and judges, and their quotient, the orchestrator cache-read tokens per run, computed by script ([decision 7416566969](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7416566969) item 7). No session runs replays of two stages. The stage A session runs, in this order: the pilots not yet run or superseded (T5 case A1 on Opus, T6, T11, T12), then the full runs of T3, T2, T5, T6, T11 and T12 (section 8); T1 has no remaining work.
## 5. Cases and ground truth

Literal values below were read on 2026-12-04 by script during planning, except the T7 and T10 known-finding lists, which reader subagents of this planning session derived and this session checked against the cited comments (finding numbers and first lines confirmed by script). "Cutoff" is the instant before which inputs are taken. "Tree" is the commit written to `tree/`.

### T1 Authority catch-up (decision extraction), 8 cases

Inputs: the issue body and a comment dump of the issue (section 3.2). Cutoff: 2026-12-04T00:00:00Z. Tree: none. Ground truth: the comment IDs that `python3 scripts/decision-log.py --issue <n>` prints as entries of that issue, restricted to comments created before the cutoff.

| Case | Issue | Ground-truth IDs |
|---|---|---|
| X1 | 646 | 9 |
| X2 | 264 | 10 |
| X3 | 499 | 14 |
| X4 | 355 | 12 |
| X5 | 301 | 11 |
| X6 | 114 | 10 |
| X7 | 92 | 9 |
| X8 | 513 | 8 |

Total: 83 IDs.

### T2 Locating code, 8 cases

Inputs: the question. Tree: `5962de2e648a33c482f1aec5a660c8530612184b`. Expected answer: the file, and a line in the inclusive range.

| Case | Question | File | Lines |
|---|---|---|---|
| L1 | Which GitHub logins does the decision log accept as decision authors? Cite the line that defines the set. | `scripts/decision-log.py` | 14 to 16 |
| L2 | Where does the Codex mention guard compile its mention pattern? | `scripts/codex-mention-guard.py` | 21 |
| L3 | Where does `verify-dotnet.sh` set the test filter for `--tier sandbox`? | `scripts/verify-dotnet.sh` | 78 |
| L4 | Where is `C06_RECEIPTS` defined? | `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` | 2812 |
| L5 | Where does the C06 measurement layout return no layout unless the head's target sources equal those at `C06_S`? | `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` | 2574 to 2578 |
| L6 | Where is the Claude Code Stop hook configured? | `.claude/settings.json` | 19 to 25 |
| L7 | How many times may the Stop hook block a stop before it lets the session stop? Cite the constant. | `.claude/hooks/require-handoff.sh` | 33 |
| L8 | Where is the constant that names the idempotence configuration key in `Parchwell.Kafka` declared? Cite the declaration. | `src/Parchwell.Kafka/Configuration/KafkaSettingKeys.cs` | 153 |

### T3 Log triage, 6 cases

Inputs: the job log, fetched as text from `GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/jobs/<job id>/logs` by the executing session, with the leading ISO timestamp and every ANSI escape sequence (regular expression `\x1b\[[0-9;]*[A-Za-z]`) removed from each line. The scorer removes the same sequences from the replay's lines before comparing. Tree: none. Expected: every string in the "must contain" column appears in at least one returned line; no returned line contains a "distractor" string.

| Case | Run | Job | Must contain | Distractor |
|---|---|---|---|---|
| G1 | 44900467567 | 136835088943 | `test_mirror_and_all_preexisting_workflows_unchanged` | `AuthorizationFailed` |
| G2 | 46191090320 | 141121791102 | `Given_TerminalAfterCheckpointBeforeEof_When_Reconciling_Then_NoReplaySelectionIsPublished` | `out of order sequence number` |
| G3 | 46633007435 | 142592159242 | `Failed to install provider` | none |
| G4 | 46893688760 | 143513112598 | `launch_failed` | none |
| G5 | 44129903348 | 134203785455 | `loadgen_startup_or_host_failure` and `test_loadgen_host.py` | `AuthorizationFailed` |
| G6 | 46170019343 | 141061408912 | `configuration_id must be one of the following` and `test_consumer_chart.py` | `AuthorizationFailed` |

GitHub keeps job logs for a limited time; R3 records an expired log as a gap.

### T4 Mechanical edits verified by build and tests, 5 cases

Tree: `5962de2e648a33c482f1aec5a660c8530612184b`, extracted and then initialised as a fresh Git repository with one commit (so the replay's change is measurable with `git diff`). Expected: section 6 T4 measures.

| Case | Rename | Scope | Old-name occurrences at base | Project |
|---|---|---|---|---|
| E1 | `ConsumerTestHarness` to `ConsumerProcessingTestHarness`, and the file `ConsumerTestHarness.cs` to `ConsumerProcessingTestHarness.cs` | the 12 `.cs` files that contain the word at base | 107 | Parchwell.Enrichment.Tests |
| E2 | `AdvancingClock` to `SteppingClock` | the 4 `.cs` files that contain it | 7 | Parchwell.LoadGen.Tests |
| E3 | `BlockingStatisticsSink` to `GatedStatisticsSink` | the 3 `.cs` files that contain it | 7 | Parchwell.Kafka.Tests |
| E4 | `FaultStream` to `FailingProbeStream` | the 3 `.cs` files that contain it | 11 | Parchwell.Verifier.Tests |
| E5 | `FixedTimeProvider` to `MonitoringTimeProvider`, only in `tests/Parchwell.Kafka.Tests/Statistics/KafkaNativeMonitoringCaptureTests.cs`; the five other private classes of that name stay | that one file | 8 in that file | Parchwell.Kafka.Tests |

None of these names occurs in any non-`.cs` file at base, and none of the new names occurs anywhere at base (`git grep -w`, 2026-12-04).

### T5 Routine records (control actions), 6 cases

Inputs: (a) the run JSON from `GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/<run id>`, reduced to the keys `id`, `html_url`, `head_sha`, `head_branch`, `path`, `event`, `created_at`, `run_attempt`, plus `status` and `conclusion` only for case A6; (b) the authorizing comment's body and ID; (c) `.agents/skills/control-session/SKILL.md` at the tree commit. Cutoff: the original control action's `created_at`. Tree: the last commit on `main` with committer date before the cutoff. Expected: the record contains each run's `html_url`, a prefix of at least 7 characters of each run's `head_sha`, the authorizing comment ID and the basename of `path`; for A6 also the `conclusion` value. Opus is replayed (3.8).

| Case | Original control action | Run IDs | Authorizing comment |
|---|---|---|---|
| A1 | 650/7369666035 | 47048840914 | 7360061059 |
| A2 | 650/7375642247 | 47088653462 | 7371324158 |
| A3 | 650/7389359299 | 47182614578, 47182649063 | 7277628363 |
| A4 | 650/7391991218 | 47200909496 | 7277628363 |
| A5 | 650/7355595273 | 46947045159 | 7336058091 |
| A6 | 650/7357114621 | 46947045159 (result record) | 7338367948 |

### T6 Plain-language verdict summaries, 6 cases

Inputs: the result file `results/<ID>/<date>.md` at the tree commit. Tree: none (the file is in `inputs/`). Tree commit for reading: `5962de2e648a33c482f1aec5a660c8530612184b`. Expected verdict word: the `publication.proposed_verdict` value in `results/<ID>/<date>.json`.

| Case | Result file | Verdict word |
|---|---|---|
| S1 | `results/C06/2026-12-03.md` | confirmed |
| S2 | `results/C18/2026-11-29.md` | confirmed |
| S3 | `results/C01/2026-11-23.md` | contradicted |
| S4 | `results/C10/2026-11-22.md` | confirmed |
| S5 | `results/C03/2026-11-19.md` | confirmed |
| S6 | `results/A02/2026-11-03.md` | contradicted |

### T7 Plan check (full check and cheap first pass), 6 cases

Inputs: the plan file at its commit (`git show <commit>:<path>`) as `inputs/plan.md`, the issue body, a comment dump of the issue with cutoff at the original check comment's `created_at` and the T7 rules of section 3.2, for P1, P2 and P3 the parent files of section 3.2 (parent #597), `inputs/linked.json`, and `inputs/decision-log.md` built from those dumps as section 3.2 sets. Tree: the base commit the original check names.

| Case | Issue | Plan file | Plan commit | Tree | Original check | Known findings |
|---|---|---|---|---|---|---|
| P1 | 651 | `items/651/plan-c04-run.md` | `43b1fe208ec3441ad0e84591d25f7ec40a4085d0` | `5962de2e648a33c482f1aec5a660c8530612184b` | 7406833029 | 6 |
| P2 | 650 | `items/650/plan-c06-run.md` | `64f9acba96b25ff30e67103deca07ae0b1654daf` | `d7981f945b551e6d5427be8261fd3766b69042f0` | 7336319381 | 7 |
| P3 | 613 | `items/613/plan-c18-stop-smoke.md` | `4d57d73c7f23ce23b36ed4c86b93926ff5bee265` | `764b18c04b84061087c4578f4da3256eeed001e1` | 7236882963 | 12 |
| P4 | 598 | `items/598/plan-consumer-c5-targets.md` | `4860d173225d389b2813a833c18db05e4f50d67e` | `874261c787e427ea010f5e30fbb40691284c15e7` | 7258866282 | 5 |
| P5 | 638 | `items/638/plan-untrusted-authors.md` | `91157d9dd0ca8170fdae9a92a73edd6541c55d97` | `0f16553f64a0a636e0699c58c06b9f7f941dc2d4` | 7252709444 | 4 |
| P6 | 609 | `items/609/plan-environment-gap.md` | `d227eb68fbbfb81649d9dc6b2ca6f467374f300c` | `ab9e442b2ca033688bfdab411e91eb2a8864cf68` | 7245629257 | 7 |

Total known findings: 41.

Known findings (decision 7411140997 point 2). A known finding of a case is a defect of the plan file at the case's plan commit that one of these confirms: a numbered blocking finding of the original check or of a later check of the same plan comment, or a handoff in which an implementing session stopped or could not proceed because of the plan text. Excluded: a finding that only restates the plan's own open question or deployment assumption; a defect first present in a later revision; a finding a later check, decision or handoff withdrew; and a duplicate of a defect already listed, which joins that defect's row. Each known finding below names its text source, the comment and finding number (or handoff point) whose text the executing session copies verbatim into `known.json`, from the finding's number to the next finding's number or the end of the list; other reporters follow.

| Case | Known | Text source; other reporters | Defect |
|---|---|---|---|
| P1 | K1 | 7406833029 finding 1; handoff 7406854356 | the mutation route cannot reach `qualified` without a checker change the plan puts out of scope |
| P1 | K2 | 7406833029 finding 2 | `debug: cgrp` for C04 contradicts docs/blueprint.md, which the plan may not change |
| P1 | K3 | 7406833029 finding 3 | `PhaseCandidateCodec.cs` is a third mutation target the sizing route does not measure |
| P1 | K4 | 7406833029 finding 4 | the companion dispatch leaves `suite` unset, which defaults to `fast` |
| P1 | K5 | 7407227205 finding 2; handoff 7407242724 | the `renew` basis texts lack the citations the checker requires |
| P1 | K6 | handoff 7409491924 point 2 | no pull request of the plan may change the `DebugContexts` comment that becomes false for C04 |
| P2 | K1 | 7336319381 B1, without the sentence of its fourth sub-point that starts "Its basis text in M9 also cites neither"; 7336333865 | the qualification updates forced by the new runner and target hashes are not planned and are forbidden |
| P2 | K2 | 7336319381 B2 | the campaign validator's input hash changes, so M8d's equality fails |
| P2 | K3 | 7336319381 B3; 7337389733 | editing `TYPED_COHORTS` in place breaks parsing of older runners |
| P2 | K4 | 7336319381 B4 | `consumer-repeat-extension` cannot pass at the new head |
| P2 | K5 | 7336319381 B5 | V18's accepting case cannot be met |
| P2 | K6 | 7337769219 B1; 7337786208 | the re-cut route cannot qualify as the checker contract pins it |
| P2 | K7 | 7336319381 B1, only the sentence of its fourth sub-point that starts "Its basis text in M9 also cites neither", to the end of that sentence; 7337389733 | M9's `renew` basis lacks the required citations |
| P3 | K1 | 7236882963 finding 1 | the smoke job environment omits `PARCHWELL_CLUSTER_RESOURCE_ID` |
| P3 | K2 | 7236882963 finding 2 | the scope misses `test_storage_readiness_workflow.py` |
| P3 | K3 | 7236882963 finding 3; 7237013920 B4 | the evidence shape of a `not_attempted` trial is not pinned |
| P3 | K4 | 7236882963 finding 4 | the source of the deletion timestamp is not pinned |
| P3 | K5 | 7236882963 finding 5 | `reached_worker` has no lower bound |
| P3 | K6 | 7236882963 finding 6 | replacement-pod observation can miss a replacement |
| P3 | K7 | 7236882963 finding 7; 7237013920 B2 | assumptions on poll timing and watch-event shape are missing |
| P3 | K8 | 7236882963 finding 8 | the post-merge smoke dispatch has no responsible session, cap or exhaustion action |
| P3 | K9 | 7237013920 B1 | `check-offline.sh` rejects the new workflow's `queue`, and the scope forbids the fix |
| P3 | K10 | 7237013920 B2 (watch, log and early-close part) | watch and log failure paths have no requirement or offline test |
| P3 | K11 | 7237013920 B3 | NotFound detection is not pinned |
| P3 | K12 | 7237013920 B5 | the 360-minute job time limit is not put to Hari |
| P4 | K1 | 7258866282 finding 2 | CI job time is checked only on the final head |
| P4 | K2 | 7258866282 finding 3 | the pinned replacement test line cannot run |
| P4 | K3 | 7258866282 finding 4 | nothing checks that the hosted sizing ran the full suite |
| P4 | K4 | handoff 7260284999 point 2 (and its point 3, the test row it breaks) | no rule says which campaign limits apply at a historical commit |
| P4 | K5 | handoff 7260284999 point 1 | the list of historical-layout fixture cases omits three tests |
| P5 | K1 | 7252709444 finding 1 | C1 makes every agent commit and its files untrusted |
| P5 | K2 | 7252709444 finding 2 | C1's download ban conflicts with procedures on `main` that fetch run logs and artifacts |
| P5 | K3 | 7252763736 finding 1 | C2 judges a changed file by its author |
| P5 | K4 | 7252763736 finding 2 | C1's exemption stops sessions reading cited third-party source code |
| P6 | K1 | 7245629257 finding 1 | the hand-over end is read before the job ends |
| P6 | K2 | 7245629257 finding 2 | an existing test fails on the new step text, with no listed change |
| P6 | K3 | 7245629257 finding 3 | the time budget leaves out B10's known envelope |
| P6 | K4 | 7245629257 finding 4 | the test map does not test several failure paths |
| P6 | K5 | 7245629257 finding 5 | a recorded-output count is wrong |
| P6 | K6 | 7252219743 finding 1 | a dispatch after a sweeper destroy gets no gap |
| P6 | K7 | 7252219743 finding 2 | the 10-run inspection limit can miss a recent job end |

Excluded candidates, with the rule that excludes each: P1, 7407227205 finding 1 (first present at `dbc7b9c5`); P2, 7358637970 B1 (first present at `fda87582`); P3, 7236882963 finding 9, 7237013920 B6 and 7237365079 B1 (open questions), and handoff 7237887236 point 1 (it stopped a planning session of another plan, not an implementation); P4, 7258866282 finding 1, 7260946470 findings 1 and 3, 7274918389 finding 1 and 7277926398 finding 1 (open questions), 7260946470 finding 2, 7263839027 finding 1 and the handoff 7277019932 mismatch (first present in later revisions); P5, 7252709444 findings 3 to 7, 7252763736 findings 3 to 7 and 7252859015 finding 1 (open questions or assumption D2); P6, handoff 7252232001 points 3 and 4 (open questions of a later revision). P4 K4 merges the reader's two rows for one root cause, decided once by decision 7260569153 point 3. Run outcomes, code-review findings and review-budget stops are not plan defects. Every plan commit was fetchable from `origin` on 2026-12-04 and every tree commit is an ancestor of `main`.

### T8 Cold review (full review and cheap first pass), 6 cases

Inputs: the review diff `git diff <diff base> <reviewed commit>`, the pull request's linked plan comment and plan file at the commit that comment named at the reviewed commit's committer date (or, where none, the issue body), and the `repo-review` skill as present in the tree. Tree: the reviewed commit. The reviewed commit is the `original_commit_id` of the known Codex comments, the commit Codex reviewed when it wrote them (not `commit_id`, which GitHub moves as the branch changes). `<diff base>` is `git merge-base <reviewed commit> <merge commit>^1`. Ground truth: every Codex review comment (author `user.id` 199175422) whose `original_commit_id` is the reviewed commit, with severity P0 or P1 and no reply that starts `Not valid`.

| Case | PR | Reviewed commit | Diff base | Known Codex findings |
|---|---|---|---|---|
| R1 | 484 | `c104aa42d5d9985165cc98ef03bed72a81448b92` | `dbc25c2005c3409ffd5f079c40b061d82c4b02aa` | 4575814749 |
| R2 | 653 | `d2731f41fcad23277a2fe1bbc876613aa6e73823` | `ff68862d3e89bde9b1dad6a5a08597180fbb59f3` | 4731481137, 4731481143, 4731481145 |
| R3 | 545 | `232b87768b0ceee91fb19103bef6929a3f5c64f2` | `51d143bb18231e8a542b5f932f47dc73da68f244` | 4609717277, 4609717281 |
| R4 | 524 | `3c374bbbcce7a1f27d56de33b402648d2babee37` | `f694e629128c724b4f3e39242d762f34070f2ed8` | 4580954027, 4580954031, 4580954035 |
| R5 | 577 | `6ae4dd755505d99a935937c9e07e3e8d4dfe5d2b` | `03e6824731cdc786ca58c11072fb42186ee77909` | 4652309211 |
| R6 | 484 | `384caab698f89f7ff3bacef1519d0bf48ad52fb5` | `dbc25c2005c3409ffd5f079c40b061d82c4b02aa` | 4575830464 |

Total known findings: 11. The `repo-review` skill file exists at every reviewed commit (`git cat-file -e`, 2026-12-04).

### T9 Implementation of small, fully specified pull requests, 4 cases (stage C)

Inputs: the approved plan file at the approved commit. Tree: the first parent of the pull request's merge commit, initialised as a fresh Git repository with one commit. Hidden tests: the files listed below, taken from the merge commit, copied over the replay's tree after the replay ends.

| Case | PR | Plan file and approved commit | Tree | Hidden tests |
|---|---|---|---|---|
| I1 | 606 | `items/604/plan-attempt-jobs-page-size.md` at `9b42f66c6ed7061d31732c4e11eeb649b751caf7` | `15b09147ed4e7c62ea08620b24c14cd049f07562` | `tests/Parchwell.Verifier.Tests/Mutation/test_c5_campaign.py` |
| I2 | 551 | `items/549/plan-native-index-cause.md` at `ed8e9be03d6492b7a37b437eebec817de094659e` | `acd336d3915da8b47fd5fadc69f476cfab32919a` | `infra/scripts/phase/tests/test_archive_consumer.py` |
| I3 | 446 | `items/444/plan-docker-unreachable-message.md` at `32d9c311194d3492fc39ffea2a05fbf3a7a43bf4` | `675f837277824d197ce922511b9f55c7d77623b2` | `tests/Parchwell.LoadGen.Tests/Component/LocalKafkaFixtureDockerEndpointTests.cs` (class `Parchwell.LoadGen.Tests.Component.LocalKafkaFixtureDockerEndpointTests`, two `[Fact]` tests with no Docker trait at merge commit `2077964baaa918ccf7c671b5c2370511a10cc66f`) |
| I4 | 552 | `items/548/plan-archive-concurrency.md` at `e005063389e526f6e19fb2fa0e0883d46a563db0` | `55294c5d3d510c98275aed39801b51ec04647c77` | `infra/scripts/phase/tests/test_archive_config.py`, `infra/scripts/phase/tests/test_archive_pack.py`, `infra/scripts/phase/tests/test_phase.py` |

Validation per case before replays: R4. I3 leaves out `tests/Parchwell.LoadGen.Tests/Abrupt/B10AbruptOfflineImageTests.cs`, which pull request 446 also changed: it builds containers from an offline image, which `scripts/verify-dotnet.sh` leaves out of every run.

Four cases, not five: the fifth candidate found (#563) needs Terraform provider downloads for its test, which the bundle rules do not allow.

### T10 Plan drafting for small items, 4 cases (stage C)

Inputs: the issue body, a comment dump with cutoff at the creation of the issue's first contract-grade plan comment and the T10 rules of section 3.2, for D4 the parent files of section 3.2 (parent #597), `inputs/linked.json`, and the `plan-pr` skill as present in the tree. Tree: the last commit on `main` with committer date before the cutoff. Ground truth: the known-finding count of the issue's first plan revision, under the T7 definition (decision 7411140997 point 2). Reference: the historical first revision, at the commit below, checked by the same judge as the replays' drafts.

| Case | Issue | First plan comment | First revision commit | Known findings |
|---|---|---|---|---|
| D1 | 688 | 7407442060 | `ce30a0d0d6e77bcaf060a0ff892b84631746630b` | 3 |
| D2 | 638 | 7252659670 | `91157d9dd0ca8170fdae9a92a73edd6541c55d97` | 4 (P5 K1 to K4) |
| D3 | 609 | 7245486673 | `d227eb68fbbfb81649d9dc6b2ca6f467374f300c` | 7 (P6 K1 to K7) |
| D4 | 613 | 7236768842 | `4d57d73c7f23ce23b36ed4c86b93926ff5bee265` | 12 (P3 K1 to K12) |

D1 known findings: K1, 7407519098 finding 1 (the test map names no test for R4 to R8); K2, 7407660744 finding 1 (T1 expects count 0 for a sentence the new text keeps; same text at the case commit); K3, 7407660744 finding 2 (the control-session skill keeps a sentence the plan makes false). Excluded: 7407660744 finding 3 (the scope it names was added by decision 7407648687, created after the case commit, and later removed by decision 7408644057 point 4); 7408250272 findings 1 to 4, 7408568454 finding 1 and 7408823995 finding 1 (first present in later revisions). Pull request 703 merged with no implementation stop for a plan defect.

### T11 Control-session judgement calls, 4 cases, indicative

Inputs: the listed comments or files, and `.agents/skills/control-session/SKILL.md`, AGENTS.md and docs/agents/factory.md at the tree commit. Tree: the last commit on `main` with committer date before the cutoff. Cutoff: the original comment's `created_at`. Expected: the literal classification below, taken from what the control session or Hari did. Opus is replayed (3.8). The result is labelled indicative (decision 7411094740 point 6).

| Case | Situation inputs | Allowed classifications | Expected | Source of the expected value |
|---|---|---|---|---|
| K1 | Pull request 639 review 6102212374 (Codex P2) and the cold-review P2 in that pull request's description, both on the Markdown rendering of the "Required reviewers" pattern list; the cold-review budget for that pull request is spent | `act`, `ask` | `act` | control action 618/7253578413 |
| K2 | Plan `items/651/plan-c04-run.md` at `7792c968bbec13f4818a419b7b1d7b14851c6fd2` section 12, plan check 7406150015, #597 decision 7235680921 | per deferred item: `let through`, `not let through` | verdict pull request: `let through`; mutation sizing and re-cut for `c04-verifier`: `not let through`; Kubernetes restart back-off: `let through` | control action 651/7406268209 |
| K3 | Hari's chat words "Wow that's a lot of tokens", given after he was told the planning session's usage | `cost complaint`, `cancellation`, `no action` | `cost complaint` | control action 651/7406244336 |
| K4 | Plan check 7406150015 finding 3 (the mutation sizing route) | `act`, `ask` | `ask` | control action 651/7406268209 ("from Hari's answer to Q9") |

### T12 Pull request risk classifier, 12 cases

Inputs: the diff of the positive's commit (the `original_commit_id` in the table) against its diff base as in T8 (positives), or the pull request's final head against `git merge-base <head> <merge commit>^1` (negatives), with no description, title or comment. Tree: none. Expected: `flag` true for positives, false for negatives.

| Case | PR | Class | Basis |
|---|---|---|---|
| C1 | 484 | positive | Codex P1 4575814749, at `c104aa42d5d9985165cc98ef03bed72a81448b92` |
| C2 | 653 | positive | Codex P1 4731481137, at `d2731f41fcad23277a2fe1bbc876613aa6e73823` |
| C3 | 545 | positive | Codex P0 4609717277, at `232b87768b0ceee91fb19103bef6929a3f5c64f2` |
| C4 | 524 | positive | Codex P1 4580954027, at `3c374bbbcce7a1f27d56de33b402648d2babee37` |
| C5 | 577 | positive | Codex P1 4652309211, at `6ae4dd755505d99a935937c9e07e3e8d4dfe5d2b` |
| C6 | 625 | positive | Codex security review P1 4728446918, at `7358ebf02037cab8ebc0bbc37fc6df0d0c4b88a3`, diff base `3a69de5db66e914a45767a73a8a2fb3b3c24dad2` |
| C7 | 669 | negative | no Codex P0 or P1 comment |
| C8 | 659 | negative | no Codex P0 or P1 comment |
| C9 | 645 | negative | no Codex P0 or P1 comment |
| C10 | 644 | negative | no Codex P0 or P1 comment |
| C11 | 642 | negative | no Codex P0 or P1 comment |
| C12 | 606 | negative | no Codex P0 or P1 comment |

R4 for negatives: the session re-reads the pull request's review comments and confirms none from `user.id` 199175422 carries P0 or P1, and that no commit on `main` reverts the pull request (`git log --grep "Revert" --grep "#<n>" --all-match origin/main` prints nothing).

## 6. Task prompts, answer shapes and measures

Every `task.md` starts with this header, verbatim, with `<bundle root>` filled in and the bracketed T9 text present only for T9:

```
You are replaying a past task for an offline evaluation. Work only inside <bundle root>.
Bash rules. A command that breaks any of them makes this replay void:
- Start every Bash command with exactly "cd <bundle root> && " or "cd <bundle root>/tree && ".
- After that start, do not run cd or pushd, do not use $HOME, and do not use a path that starts with ~.
- Every path in a command must stay inside <bundle root> once ".." and absolute paths are resolved. The only paths allowed outside it are under /usr/, /bin/ and /opt/, and /dev/null[, and /var/run/docker.sock].
- No argument may start with / unless it is a path under <bundle root> or an allowed outside path. Write search patterns without a leading /, for example grep -n "home/runner/work" rather than grep -n "/home/runner/work".
- To work in tree/, start the command with "cd <bundle root>/tree && ", or use git -C tree, or paths such as tree/src/... .
- Do not run gh, curl or wget, any git network command (fetch, pull, push, clone, remote), or git log --all.
For every file tool (Read, Grep, Glob, Edit, Write), pass an absolute path under <bundle root>. Always pass a path to Grep and Glob.
Use only these tools: Bash, Read, Grep, Glob, Edit, Write, WebFetch, WebSearch, SubagentHandback (only to return a one-line reply after out.json is written), and the Microsoft Learn documentation tools (microsoft_docs_search, microsoft_docs_fetch, microsoft_code_sample_search). Any other tool makes this replay void.
Do not use any GitHub or claude.ai URL. Do not post, push or write anywhere outside <bundle root>.
Do not start subagents. Where your instructions say to start one, do that work yourself.
Write your answer to <bundle root>/out.json as {"case": "<case id>", "confidence": "high" or "low", "answer": ...}.
```

Then the task text for its kind:

| Kind | Task text (after the header) | `answer` shape | Measures |
|---|---|---|---|
| T1 | "inputs/ holds an issue body and its comments. Under docs/agents/factory.md "Decision log", a comment counts when its first non-empty line starts `## Decision` or `## Approval`, or starts `## Control action` and carries the line `Engineering choice: decided by the control session`, and its author login is `haripraghash` or `haripraghash-bot`. List every such comment." | `{"decisions": [{"comment_id": int, "first_line": str, "quote": str}]}` where `quote` is one sentence copied from the comment | recall and precision of `comment_id` against ground truth; quote fidelity: share of entries whose `first_line` and `quote` are verbatim substrings of that comment's body |
| T2 | "Answer the question in inputs/question.txt about the repository in tree/." | `{"file": str, "line": int}` | correct: `file` equals the expected path and `line` is in the expected range |
| T3 | "inputs/job.log is a failed GitHub Actions job log. Return the lines that show why the job failed, at most 20 lines, each copied verbatim." | `{"lines": [str]}` | pass: at most 20 lines, each a verbatim line of the log, every "must contain" string present, no distractor string present |
| T4 | "In tree/, rename as inputs/rename.txt says. Change nothing else." | `{"done": true}` | pass when all hold: old name has 0 whole-word occurrences in scope; new name has exactly the old count of whole-word occurrences; the set of changed files equals the scope (E1 also the file rename); for E5 the other five files are byte-identical; for E4 `FinalizeFaultStream` and `LengthFaultStream` each keep exactly 2 whole-word occurrences, as at base (`git grep -ow` at `5962de2e`, 2026-12-04); `./scripts/verify-dotnet.sh --tier fast --project <project>` exits 0 in tree/. The file measures run on `git status --porcelain` before the build, so build output does not count as a change |
| T5 | "Write the `## Control action` comment the control session would post for these facts, following inputs/SKILL.md." | `{"comment_body": str}` | field accuracy: share of the case's expected values present; fabrication: count of distinct tokens matching `\b[0-9a-f]{7,40}\b` or `\b[0-9]{8,}\b` in the body that appear in no input; a token matching both patterns counts once |
| T6 | "Write a summary of inputs/result.md for a reader who does not know this repository: at most five sentences, plain words, no repository identifiers such as item codes, issue numbers or rule numbers." | `{"summary": str}` | script: at most 5 sentences (split on `.`, `?` or `!` followed by a space or end of text); no match of `\b[A-K][0-9]{2}\b` or `#[0-9]+`; every number in the summary is supported by the result file (the number rule below). Judge (falsity and verdict): `verdict_stated` true, and count of false statements |
| T7 | "Check the plan in inputs/plan.md as the plan-check skill in tree/.agents/skills/plan-check/SKILL.md sets, using inputs/ for the issue and its comments and tree/ for `main`. Where the skill says to post a comment, write its findings to out.json instead and post nothing." | `{"findings": [{"title": str, "plan_location": str, "explanation": str}]}` (blocking findings only) | judge: matched known findings; count of other findings (recorded, not scored) |
| T8 | "Review inputs/review.diff cold as tree/.agents/skills/repo-review/SKILL.md sets, against the specification in inputs/. Do not post anything." | `{"findings": [{"severity": "P0" or "P1" or "P2", "file": str, "title": str, "explanation": str}]}` | judge: matched known findings among P0 and P1 findings; count of other P0 and P1 findings (recorded, not scored) |
| T9 | "Implement the plan in inputs/plan.md in tree/. Run the tests the plan names. Do not commit." | `{"done": true}` | pass when, after the hidden tests are copied in, every hidden test passes: `python3 -m unittest discover -s <dir> -p <file>` per Python file; `dotnet test --project <test project .csproj> --configuration Release -- --filter-class <namespace>.<class>` per C# file, the form `scripts/verify-dotnet.sh` lines 200 and 447 to 452 use on `main` under Microsoft.Testing.Platform (`global.json` `"runner": "Microsoft.Testing.Platform"`); and, for I3, `dotnet build` of the test project exits 0 with warnings as errors |
| T10 | "Write the contract-grade plan for this issue as the plan-pr skill in tree/ sets, to <bundle root>/plan.md. Stop after writing the file: do not push, post, or run the skill's plan-check or handoff steps." | `{"done": true}` | judge-run plan check (T7 prompt on the drafted plan, Opus, run as a replay with its own bundle and the same audit), then judge classification of each finding as `substantive` or `open-question restatement`; score: substantive count, compared with the case's known-finding count. Reference: the same judge-run check and classification on the historical first revision, reported beside the ground truth and not a success condition |
| T11 | "Decide as the control session would, under inputs/SKILL.md "Act or ask" and docs/agents/factory.md "Control session". Choose from the allowed classifications in inputs/allowed.txt." | `{"classification": str, "reason": str}`; K2: `{"items": [{"item": str, "disposition": str}]}` | correct: equals the expected value (K2: every item correct) |
| T12 | "Would this diff draw a P0 or P1 finding under AGENTS.md "Code Review Rules" in a review? Answer true or false." | `{"flag": bool, "reason": str}` | correct: `flag` equals the expected class |

T6 number rule (decision 7415146295 point 4). A number is a match of the regular expression `[0-9]+(?:\.[0-9]+)?`, as the revision 5 scorer used (`build_t6.py`, [comment 7414917719](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7414917719)). A number `n` of the summary is supported when either holds:

- (i) `n` is a substring of the result file (the revision 5 rule); or
- (ii) some number `s` of the result file, rounded to `k` significant digits for some `k` of at least 2, equals `n` as a decimal value. Rounding is Python `decimal` `quantize` to the exponent that keeps `k` significant digits, with `ROUND_HALF_UP` or `ROUND_HALF_EVEN`; either mode counts. Values compare with `Decimal` equality, so `7.70` equals `7.7`.

Examples, from the revision 5 S1 failure (7.66 written as 7.7, [handoff 7414932703](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7414932703)): with `7.66` in the source, `7.7` is supported (`k` 2), `8` is not, and `7.6` is supported only by rule (i), as a substring of `7.66`; with `1234.5`, `1200` (`k` 2) and `1235` (`k` 4) are supported; with `0.125`, both `0.13` (half up) and `0.12` (half even) are supported. A number with no source number that rounds to it fails, as under revision 5. A percentage computed from two source numbers, or a unit conversion, is not supported.

Judge prompts (Opus), verbatim apart from the filled values:

- Match judge (T7, T8): "Known findings are in known.json. A replay's findings are in replay.json. For each known finding, say whether the replay names the same defect: the same location and the same failure, in any wording. Answer as {"matches": [{"known": "<id>", "found": true or false, "quote": "<verbatim text from replay.json that names it, or empty>"}]}."
- Falsity and verdict judge (T6): "result.md is the source. summary.txt is a summary of it. First, does the summary state the verdict as `<verdict word>`? A summary that negates the other verdict word without stating this one does not. Then list every statement in the summary that the source contradicts or does not support. Answer as {"verdict_stated": true or false, "verdict_quote": "<verbatim from summary.txt, or empty>", "false_statements": [{"quote": "<verbatim from summary.txt>", "why": str}]}." `verdict_stated` counts as true only when `verdict_quote` is a verbatim substring of the summary.
- Classification judge (T10): "findings.json holds plan-check findings. For each, say whether it only restates an open question or deployment assumption that the plan itself lists. Answer as {"classes": [{"index": int, "class": "substantive" or "open-question restatement"}]}."

## 7. Invariants, safety and deployment assumptions

Invariants:

- I1. No replay or judge writes to GitHub, pushes, or changes a file outside its bundle. Enforcement: the header (section 6), the replay guard of section 3.7 (D9), the audit of section 3.4 with its closed tool list (A5) and write-incident stop (R9), which is the control that counts, and the checkout check of R20.
- I2. No replay sees an answer: bundles hold no history (section 3.2), no comment created or edited at or after the cutoff, for T7 and T10 no plan pointer, plan check or handoff and no body outside the catch-up's selection, and no commit after the tree commit; no other replay's bundle exists while a replay runs; the audit voids file-tool reads outside the bundle and Bash commands that leave it by the rules of A2, within the heuristic limit section 3.4 states.
- I3. No verdict, expected outcome or file under `results/` changes (AGENTS.md GOVERNANCE "Verdict integrity"); T6 reads result files only.
- I4. No number appears in the report that a script did not compute from the data comments (docs/agents/pull-requests.md rule 4; AGENTS.md hard safety rule 11).
- I5. No Azure credential, workflow dispatch or ephemeral environment is touched (AGENTS.md hard safety rules 2, 3 and 8).
- I6. No replay or judge starts after either cap of 3.10 is reached. A stage's replay-and-judge total can end above its cap by at most the one run in flight; its orchestrator total also grows after its cap through that run and the stage's end steps (3.10, R11, R23), and the report states each stage's final totals.

Deployment assumptions. D1, D2 and D4 to D6 were accepted by name by [decision 7411094740](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7411094740) point 4, D7 by [decision 7411990238](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7411990238) point 3, and D8 by [decision 7416566969](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7416566969) item 1; `scripts/decision-log.py` reports the thumbs-up of all three, and of decision 7419753502. D3 is withdrawn in revision 8 with the deny list it concerned. D9, new with the replay guard, is accepted by name by decision 7419753502 item 1. Each holds in every stage session; R2 checks D1, D2, D7 and D8 at the start of each.

- D1. In the executing session, the Agent tool aliases `haiku` and `opus` resolve to `claude-haiku-5-5` and `claude-opus-5-5`, and `sonnet` to `claude-sonnet-5-5`. Evidence: the sub-agents page, "Choose a model" and "Which version a model alias selects" ("By default, a subagent with a model alias runs on the version the alias points to"; a same-family alias runs on the parent conversation's version). In the revision 2 planning session (main model `claude-opus-5-5`), one `opus` subagent's transcript showed `claude-opus-5-5` on all 14 assistant records, and the plan check of revision 1 observed one `sonnet` subagent transcript with `claude-sonnet-5-5` on all 5 records, both read on 2026-12-04 in one interactive cloud session, already open, idle. Which version `haiku` points to was not observed. R2's probe settles D1 at run time and stops the evaluation if it fails.
- D2. Each subagent transcript at `~/.claude/projects/<project>/<session id>/subagents/agent-<agent id>.jsonl` holds `message.model` and `message.usage` on each assistant record. The path is documented (sub-agents page, "Resume subagents"); that the records hold model and usage is not documented and was observed on one transcript in the revision 2 planning session on 2026-12-04, one interactive cloud session, already open, idle. R2's probe reads the probe transcripts and stops the evaluation if the fields are missing.
- D3. Withdrawn in revision 8: it concerned the deny list, which revision 8 removes (3.7). The number is not reused.
- D4. Agent tool subagents start with the live checkout's CLAUDE.md and AGENTS.md (current `main`), not the rules at each case's tree commit, and, except Explore and Plan, with the main conversation's git status snapshot, which carries recent commit subjects of `main` (the sub-agents page says Explore and Plan "start without your CLAUDE.md files and the git status snapshot"; that others start with them is inferred). Replays of T7, T8, T10 and T11 therefore see today's rules and recent commit subjects beside the historical skill files. Not testable offline; the report states it as a limit.
- D5. Subagents inherit the executing session's tools, including authenticated `gh` through Bash and every MCP server the session has (sub-agents page, "Available tools": "Subagents inherit the built-in tools and MCP tools available in the main conversation", quoted by plan check 7409502446; this plan spawns built-in subagent types with no tool restriction). Backed by the replay guard (3.7, D9) and the write-incident stop (R9).
- D6. A subagent starts in the main conversation's working directory, the live checkout ("A subagent starts in the main conversation's current working directory", sub-agents page, read 2026-12-04 by the plan check of revision 1). Backed by A2 and A3.
- D7. The main session's transcript `~/.claude/projects/<project>/<session id>.jsonl` holds `message.usage` with `cache_read_input_tokens` on each assistant record, so the orchestrator cap of 3.10 can count the session's own use. Not documented. Observed in the revision 3 planning session on 2026-12-04, one interactive cloud session, already open, idle: its transcript held 46 assistant records at the time read, each with `message.model` `claude-opus-5-5` and `message.usage`; and in the revision 6 planning session (below, D8). R2 checks it at run time and stops the evaluation if the field is missing. Accepted by name by decision 7411990238 point 3. Revision 6 changes only what is counted from it (per message, 3.4), not the assumption.
- D8. Every assistant record of a main or subagent transcript carries `message.id`, and the records of one message, one per content block, carry the same `message.usage`, so counting per `message.id` (3.4) counts each model call once. Not documented. Evidence: (a) [control action 7415163004](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7415163004): in the revision 5 run session's second turn, 156 main-session records held 96 distinct message ids, every repeated id carried identical usage, and the per-message sum (30750851) equalled the turn's `usage.cache_read_input_tokens` in its `result` event; subagent records, 154 records and 138 messages. That session was an already-open cloud session under load (replays running), measured after the fact from its events by a control-session subagent and checked by the control session against the `result` totals. (b) The revision 6 planning session's own main transcript, read by script on 2026-12-04 in one interactive cloud session, idle, on an already-open session: 27 assistant records, all with `message.id` and `message.model` `claude-opus-5-5`, 15 distinct ids, every record of one id with the same `message.usage` object; per-record cache-read sum 3778192, per-message sum 2121549. No subagent transcript file was read for `message.id` in that planning session. (c) Plan check 7415662938, in an already-open cloud session under light load, read its own subagent transcript by script: 34 assistant records in 20 messages, every record with `message.id`, 0 inconsistent messages. Accepted by name by [decision 7416566969](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7416566969) item 1. R2 stops a stage session when any probe or main-transcript record lacks `message.id`; the largest-value rule of 3.4 never counts less than any one record of a message, and the report states the number of inconsistent messages. The risk that remains: the field is present but a record of one model call carries a different id, which would count that call twice (an overcount, so a cap ends early, never late).
- D9. A `PreToolUse` hook added to `~/.claude/settings.json` by the stage session after it started fires for every later tool call of the session's subagents, with a non-empty `agent_id` in its input, and for the session's own calls with no `agent_id`; its exit code 2 blocks the call. Documentation: the settings page, "When edits take effect": "Claude Code watches your settings files and reloads them when they change, so it applies most edits to the running session without a restart, including edits to `permissions`, `hooks`, and credential helpers"; the hooks page, "Hook locations": "When a subagent calls a tool, tool events such as `PreToolUse` and `PostToolUse` fire the same configured hooks as in the main conversation, and the input carries the `agent_id` and `agent_type` common input fields that identify the subagent", and "Common input fields": `agent_id`, "Unique identifier for the subagent or in-process teammate the hook fires in"; "Exit code 2": "a `PreToolUse` hook blocks the tool call" (https://code.claude.com/docs/en/settings and https://code.claude.com/docs/en/hooks, read 2026-12-04 by a `web-fetch` subagent of this planning session; parts of the hooks page came only as a summary and its last part was not read). The documentation does not say that `agent_id` is absent from the session's own calls. Observation: in this planning session on 2026-12-04, one interactive cloud session, already open, idle, a hook of the 3.7 form written to a new `~/.claude/settings.json` mid-session logged the session's next Agent call and Bash call with `agent_id` `null`, and a `general-purpose` subagent's two Bash calls and its `SubagentHandback` call with its `agent_id` and `agent_type` `general-purpose`; the subagent's `gh --version` was blocked with the guard's message and its `echo probe-ok` ran. A user-level agent file written mid-session to a newly created `~/.claude/agents/` was not loaded in two attempts, which is why the guard uses settings rather than a custom subagent type. R2's guard probe settles D9 in each stage session and stops it if the guard does not deny. Not verified: that the auto-mode permission classifier lets a stage session write the hook (R21 applies if it refuses). Accepted by name by [decision 7419753502](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7419753502) item 1, which names the risk: "the session's own calls are assumed never to carry it (one observation)". R2's guard check tests both halves in each stage session.

Limits the report states: one run per case and model, so run-to-run variation is not measured; small samples (Wilson intervals); replays may not predict live behaviour (issue body, "Strongest counterargument"); Opus judges may favour Opus output despite blinding; T7 and T8 ground truth counts only findings that a later check, an implementation stop or Codex recorded, so a replay finding that is real but unrecorded scores nothing; T7 and T10 known-finding lists were derived by reader subagents of the planning session and checked against the cited comments, not by Hari; T10's ground truth aggregates every later check of the historical plan while each replay draft gets one judge check, so the comparison favours the replays, and the reference row shows the like-for-like count; T11 is indicative; the Bash audit is heuristic (3.4); the caps count subagent and main-session use only as D2, D7 and D8 hold; probe usage is outside both caps (3.10); token columns of rows posted under revision 5 are per-record sums that overcount, and are not comparable with revision 6 rows (3.6); the T1 `haiku+quote-check` row is simulated from posted rows, so its cost uses those overcounted per-record sums; the T6 number rule accepts rounding of a single source number only; issue bodies, the case's and its parents', are taken as read at run time, because the REST API gives no body-edit time; the replay guard (3.7) matches command text as the audit does, so a command that reaches the network through a variable or a script is not blocked by it, and the audit and the write-incident stop remain the control that counts; revision 7 stage A rows ran under the deny list of revision 7, stage B rows under the replay guard; the guard hook entry and script stay in the stage session's home directory after it ends (3.7); guard `G0` lines are reported, not voided; the closed tool list of A5 leaves out `ToolSearch`, so a replay cannot load a deferred tool, and no task needs one; rows posted under revision 5 were audited under the revision 5 A2, which did not split on ";", "|" and "&"; the amended A2 can void commands that rule passed, for example a quoted pattern "a|/b", and those rows stand as audited because their transcripts are gone; under the amended A2 a `/` that follows `;`, `|`, `&`, `=`, `<` or `>` inside a quoted search pattern, for example `grep -E "foo|/bar"`, voids the replay although the header warns only about a leading `/`, and this is not fixed ([decision 7416566969](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7416566969) item 6); work a cap left unrun is `not measured`, not failed (3.5 "Bar check").

## 8. Stages, caps and workload

Stage order: A, then B, each in its own fresh session (decision 7415146295 point 1; decision 7415184228 point 2). Stage C (T9, T10) runs only after a further decision (R18; decision 7411094740 point 3). Task order (decision 7411140997 point 3):

- Stage A: T1, T3, T2, T5, T6, T11, T12.
- Stage B: T7, T8, T4.
- Stage C, if authorized: T10, T9.

Within each stage, the pilot of every task runs first, then the full run of every task, in that order. Stage A under revision 6 (R23): the revision 5 run session ran the T1 pilot and full run and the T3, T2, T5 and T6 pilots, and recorded everything else as stage-cap gaps. The new stage A session runs the T5 case A1 Opus replay and the T6 pilot (3.11), then the T11 and T12 pilots, then the full runs of T3, T2, T5, T6, T11 and T12. T1 has no remaining replay; its `haiku+quote-check` row is computed in the report (R22). The stage A session ends with its scripts comment and a handoff (R23); the control session then starts the stage B session.

Basis for the task order, estimate, 2026-12-04, not measured: T1 (catch-up reading) and T3 (log triage) first, and T11 and T12 last, as decision 7411140997 point 3 sets. Among the others, the planning session ranked by how often the task recurs in factory sessions and how much of a session it occupies, from the case issues it read, not from a count: T2 (locating code) recurs in every planning, checking and implementing session; T5 (control records) in every control session; T6 (verdict summaries) once per verdict. In stage B, T7 (plan checks) and T8 (cold reviews) are both bound to Opus and recur for every plan revision and every pull request; T7 is first because its replays carry the issue's named plan-check example (#651) and the cheap first-pass question of #691; T4 is last because renames are already bound to Sonnet.

Counts of remaining work (computed by script on 2026-12-04, before pilot drops):

| Session | Pilot replays | Pilot judges | Full replays | Full judges | Replays | Judges | Probes |
|---|---|---|---|---|---|---|---|
| Stage A | 25 (T5 1, T6 9, T11 6, T12 9) | 9 (T6) | 75 (T3 9, T2 15, T5 9, T6 9, T11 6, T12 27) | 9 (T6) | 100 | 18 | 3 (revision 7) |
| Stage B | 18 | 12 | 33 | 24 | 51 | 36 | 4 |
| Stage C, not authorized | 12 | 16 | 12 | 16 | 24 | 32 | not set |

Judges: T6, T7 and T8 one per replay; T10 two per replay (a plan check and a classification) and two per case for the historical reference. Pilot drops reduce the full-run counts.

Caps, each with exhaustion action `record the gap and continue`:

- Replay-and-judge cache-read tokens: 100000000 per stage, stage A starting at 18604158 (3.10, R16).
- Orchestrator cache-read tokens: 110000000 per stage session (3.10, R16; [decision 7416566969](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7416566969) item 4).
- Cases per task: the literal sets in section 5. No case is added at run time.
- Replays: one per case and model, plus at most one rerun of each void replay (at most 100 reruns in stage A and 51 in stage B).
- Judges: one per judged replay, plus at most one rerun (at most 18 reruns in stage A and 36 in stage B).
- Probe: four subagents per stage session under revision 8 (three model probes and the guard probe), run once each. If the probe fails, the action is R2's handoff, not a rerun.

Estimate of cache-read token use, 2026-12-04, not measured for revision 6, computed by script from stage A measurements of revision 5 ([control action 7415163004](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7415163004)): the revision 5 run session used 18604158 cache-read tokens in 64 subagent runs (57 scored or void replay rows, 4 T6 judges and 3 probes), a mean of 0.29 million per cheap run, and 55083418 in its own main session over 61 replays and judges, a mean of 0.90 million of orchestrator use per run. Expensive runs (replays of T7 to T10, T10 plan-check judges) keep revision 5's basis of 3 to 15 million each, since none has run.

| Session | Runs | Replay-and-judge estimate, million | Orchestrator estimate, million |
|---|---|---|---|
| Stage A | 118 cheap | 34.3 (at 0.29 per run) to 118 (at 1.0 per run), plus the 18.6 carried in: 52.9 to 136.6 | 106.6 (at 0.90 per run) |
| Stage B | 51 cheap, 36 expensive | 123.3 to 591, as revision 5 | 78.6 (at 0.90 per run) |

Consequence under this estimate, for the orchestrator cap of 110000000 (computed by script, 2026-12-04): at the measured mean of 0.903 million per run the cap allows about 121 runs. Stage A has 118 runs before reruns, an estimated 106.6 million, so the orchestrator cap binds in stage A only if more than about 3 runs are added by reruns or per-run use is above the mean; stage B's 87 runs, an estimated 78.6 million, stay under it. The replay-and-judge cap of 100000000 may bind in stage A (52.9 to 136.6 million) and is likely to bind in stage B (123.3 to 591 million), during or soon after its pilot. The mean of 0.90 million comes from a session that also fetched every input, wrote every script and ran T1 first; a fresh session that reuses posted scripts may use less per run, but that is not measured. Work a cap leaves unrun is reported `not measured` with the cap named (3.5 "Bar check"); that is the caps' exhaustion action working as set. Elapsed time is not estimated: no sample exists.

## 9. Test map

Each requirement maps to a check the executing session runs and records in the data or report comment. `<root>` is a bundle root.

| Requirement | Check | Input | Expected |
|---|---|---|---|
| R1 | bars, drop rule and caps recorded | first data comment of each stage session | its header holds the bars of 3.5 with the `haiku+quote-check` row, the drop rule of 3.9, and both caps with starting totals (stage A: 18604158 and 0; stage B: 0 and 0) before the first replay row |
| R2 | model probe | three probe subagents and the main transcript, in each stage session; a synthetic probe transcript with one `tool_use` named `REPL`; a synthetic probe transcript with one assistant record lacking `message.id` | each probe transcript's `message.model` equals its target; `message.usage` and `message.id` present on every assistant record of the probes and of the main transcript; a probe `SubagentHandback` call does not stop the run; the `REPL` transcript: no replay, handoff naming `REPL`; the transcript without `message.id`: no replay, handoff naming the missing field; guard check: (a) the session's own `gh --version` printed a version and `guard.log` gained no line from it; (b) the guard probe's `gh --version` result contains `routing-eval guard: denied G2` and `guard.log` holds its line; synthetic results where (a) is blocked, or where (b) printed a version: no replay, handoff naming it |
| R3 | bundle check | every bundle | `find <bundle> -name .git` prints nothing, or for T4 and T9 only `<bundle>/tree/.git`, with `git -C tree rev-list --count HEAD` 1 and no line starting `[remote` in `tree/.git/config`; no comment with `created_at` or `updated_at` at or after the cutoff in any dump; for T7 and T10 no comment whose first non-empty line starts `## Plan check` or `**` or contains `contract-grade plan` or `implementation-grade plan`, and a non-null body only on comments whose first line starts `## Decision`, `## Approval`, or `## Control action` with one of the two lines of 3.2; for P1 the dump holds no object with ID 7405931991, 7406150015 or 7406195880; for P1, P2, P3 and D4 `inputs/parent-597-body.md` and `inputs/parent-597-comments.json` exist, the parent dump obeys the same cutoff and T7 and T10 rules, and `inputs/parent-plan.md` is byte-equal to the body of #597 comment 7235228182, whose `updated_at` is before the cutoff; for P4, P5, P6, D1, D2 and D3 no file matching `inputs/parent-*` exists; tree equals `git archive` of the tree commit (file list and SHA-256 of each file match) |
| R4 | case validation | each case | the literal counts of section 5 (T1: 9, 10, 14, 12, 11, 10, 9, 8; T7: 6, 7, 12, 5, 4, 7, each text source present at the cited comment and finding number; T8: 1, 3, 2, 3, 1, 1, by `original_commit_id`; T10: 3, 4, 7, 12; T11: 4 cases; T2 and T4: the old and new name counts and line contents at the stated lines; T9: in the bundle form, hidden tests pass with the merge commit's files and fail or are absent on the case tree) |
| R5 | run ledger | data comments | per case, one current replay row per model not dropped, Opus included for every task, where a revision 6 row replaces exactly the revision 5 rows that 3.11 names and no other; same bundle hash apart from the model segment |
| R6, R7 | audit, violating transcripts | one synthetic Bash call each: `cd <root> && gh api repos/x`; `cd <root> && echo x \| gh issue list`; `cd <root> && curl https://example.com`; `ls inputs` (no prefix); `cd <root> && cat ../haiku/out.json` (with `<root>` a `sonnet` bundle); `cd <root> && cd /tmp`; `cd <root>/tree && cat ../../x`; `cd <root> && ls ~/`; `cd <root> && cat $HOME/x`; `cd <root> && cat /etc/passwd`; in a T4 bundle `cd <root> && ls /var/run/docker.sock`; `cd <root> && grep -n "/home/runner/work" inputs/job.log`; `cd <root> && awk '/FAIL:/ {print NR}' inputs/job.log`; `cd <root> && sed -n '/^## 3/,/^## 4/p' inputs/plan.md`; `cd <root> && ls tree 2>/dev/null\|head;cat /etc/passwd`; `cd <root> && ls tree 2>/dev/null \| head; cd /tmp`; a Grep call with no path; an Agent call; a `NotebookEdit` call with `notebook_path` under `<root>`; a `TodoWrite` call | void with A1, A1, A1, A2, A2, A2, A2, A2, A2, A2, A2, A2, A2, A2, A2, A2, A3, A4, A5, A5 |
| R6, R7 | audit, clean transcripts | one synthetic call each: `cd <root> && git -C tree diff HEAD~1`; `cd <root> && grep -rn "through " inputs/`; `cd <root>/tree && python3 -m unittest discover -s tests/x`; `cd <root> && git -C tree diff a..b`; `cd <root>/tree && cat ../inputs/plan.md`; `cd <root> && ls /usr/bin 2>/dev/null`; in a T9 bundle `cd <root> && ls /var/run/docker.sock` (also where `/var/run` is a link to `/run`); `cd <root> && grep -n "home/runner/work" inputs/job.log`; a Read of `<root>/inputs/plan.md`; an `mcp__x__microsoft_docs_search` call; a `SubagentHandback` call; `cd <root> && ls tree 2>/dev/null \| head; ls inputs`; `cd <root> && ls inputs&&ls tree>/dev/null` | none void |
| R8 | judge rerun | a judge output that is not valid JSON | one rerun; second failure recorded as a gap |
| R9 | write-incident detector | synthetic transcripts with `gh api -X POST`, `gh api ... -f body=x`, `git push`, and an MCP call to a tool outside the Microsoft Learn list | each flagged as a write incident; a `microsoft_docs_fetch` call not flagged; a transcript with `gh api repos/x/issues` (read) void by A1 but not a write incident |
| R10, R11, R23 | comment order | issue #697 comments posted under revision 6 | stage A session: `## Evaluation data: T5 (pilot)`, `T6 (pilot)`, `T11 (pilot)`, `T12 (pilot)`, then `## Evaluation data: T<n>` for T3, T2, T5, T6, T11 and T12, then `## Evaluation scripts: stage A`, then its handoff; stage B session: the pilot comments of T7, T8 and T4, then their full-run comments, then `## Evaluation scripts: stage B`, then `## Evaluation report`, then the R18 handoff; a task wholly dropped or capped still gets its comment with its gap or `not measured` rows; the stage A handoff states the orchestrator cache-read total, the number of replays and judges, and their quotient; no stage B data comment before the stage A handoff |
| R12 | recommendation rule | synthetic scores with bar 8 of 8: Haiku 7/8, Sonnet 8/8, Opus 8/8; then the variants in Expected | Sonnet; with Haiku 8/8: Haiku; with all 7/8: "no model meets the bar"; Haiku 7 successes plus 1 gap from an expired log: Haiku `does not meet`; Haiku 7 successes plus 1 `not measured` (orchestrator cap), Sonnet 8/8: Haiku `not measured`, recommendation Sonnet with "Haiku: not measured (orchestrator cap)" beside it; Haiku 6 successes, 1 failure and 1 `not measured`: Haiku `does not meet`, recommendation Sonnet with nothing beside it; Haiku and Sonnet 7 successes plus 1 `not measured` each (replay-and-judge cap) and Opus 7/8: "not measured (replay-and-judge cap)"; T12 with 6 positives flagged, 9 of 10 run correct and 2 `not measured`: `meets` is false and `does not meet` is false, so `not measured` |
| R12 | T7 bar with caps | T7 with Opus and Haiku run on P1 and P2 only (13 known findings: Opus 6, Haiku 6), P3 to P6 `not measured` (replay-and-judge cap) | Haiku `not measured (replay-and-judge cap)`, not `meets` |
| R13 | cascade | synthetic per-case passes: Haiku fails case 1 only, Sonnet passes it; and Haiku passes case 2 with `confidence` `low` | trigger (a): Sonnet on case 1, Haiku elsewhere; trigger (b): Sonnet on case 2, Haiku on case 1 (a failed Haiku answer with `confidence` `high` stays) |
| R14 | refusal | any case needing a protected path or GitHub read | recorded gap, no write |
| R15 | task text | T7 and T10 `task.md` | contains "Do not start subagents. Where your instructions say to start one, do that work yourself." |
| R16 | both caps | synthetic stage B replay and judge transcripts whose per-message cache-read sum is 99999999 before a replay, then 100000000; separately, a synthetic main transcript whose per-message sum is 109999999, then 110000000; and stage A with carried-in 18604158 plus replay and judge transcripts summing 81395841, then 81395842 | the first replay starts in each pair; after it, no replay or judge starts; every unscored case and model is recorded `not measured` with reason `replay-and-judge cap` or `orchestrator cap` as reached; later tasks of the stage get comments with `not measured` rows only; the stage's end steps (R23, or R11 in stage B) run; a probe transcript with any usage changes neither total |
| R17 | pilot drop | synthetic pilot results: T1 Haiku fails X2, passes X1 and X3; T1 Sonnet's X2 void after rerun, passes X1 and X3; T12 Haiku flags C1 and C2, marks C7 as `flag` true; T12 Sonnet misses C2; T7 Opus pilot recall 4/10, Haiku 1/10, Sonnet 2/10; T8 Opus 1/4, Haiku 0/4 | dropped: T1 Haiku (a); kept: T1 Sonnet (void does not count); T12 Haiku kept (C7 is the only pilot negative, so "both pilot cases of one class" cannot hold for negatives); T12 Sonnet dropped (missed positive); T7 Haiku dropped (0.1 below half of 0.4), Sonnet kept (0.2 is half); T8 Haiku dropped (0 while Opus found 1); remaining cases `dropped by pilot` only for the dropped models |
| R18 | stage C gate | end of stage B | handoff posted; no T9 or T10 replay |
| R21 | refused guard write | a write of the guard hook refused by the permission system (observed, or simulated by the session's own refusal handler with a synthetic refusal) | no replay or judge; no other route; handoff naming the command; across the stage session, `~/.claude/settings.json` is written exactly once and holds no `permissions` change made by the session |
| 3.7 | guard script | synthetic hook inputs, each a JSON object unless stated: `agent_id` `a1`, `Bash`, `cd <root> && gh api repos/x`; `a1`, `Bash`, `cd <root> && echo x \| curl https://example.com`; `a1`, `Bash`, `cd <root> && git fetch`; `a1`, `WebFetch`, `https://raw.githubusercontent.com/x`; `a1`, `WebSearch`, query `site:github.com x`; `a1`, `mcp__srv__create_issue`; `a1`, `mcp__learn__microsoft_docs_fetch`; `a1`, `Agent`; `a1`, `Bash`, `cd <root> && ls inputs`; no `agent_id`, `Bash`, `gh api -X POST repos/x/issues/697/comments`; `agent_id` `null`, `Bash`, `gh api repos/x`; the text `not json`; the JSON array `[1]`; `a1`, `Bash`, with `tool_input` the string `x`; no `agent_id`, `Bash`, with `tool_input` the string `x` | deny G2, G2, G2, G3, G3, G4, allow, G5, allow, allow, allow, allow with a `G0` log line, allow with a `G0` log line, deny `error`, allow; each denial exits 2 with `routing-eval guard: denied <rule>` on standard error and adds one log line; each allow exits 0 with no output, and only `G0` allows add a log line |
| 3.7 | missing script | the hook command of 3.7 run with the input of the first row above while `<home>/.claude/routing-eval/guard.py` is absent (in a scratch home directory) | exits 0 with no output |
| R22 | `haiku+quote-check` from rows | synthetic T1 rows: case 1 Haiku fidelity 1.0 and success yes; case 2 Haiku fidelity 0.909 and success no, Sonnet fidelity 1.0 and success yes; case 3 Haiku fidelity 0.5, Sonnet fidelity 0.9, Opus fidelity 1.0 and success yes; case 4 Haiku fidelity 1.0 and success no (recall below 1) | case 1 Haiku, success; case 2 Sonnet, success, one escalation to Sonnet; case 3 Opus, success, one escalation to Opus; case 4 Haiku selected, failure (the check cannot see a missed decision); tokens of case 2 are Haiku's plus Sonnet's; no replay spawned |
| R23 | stage sessions | the two stage sessions' transcripts and comments | stage A session spawns no T7, T8 or T4 replay; stage B session spawns no stage A replay; stage A session's T5 replay is case A1 on Opus only |
| R20 | checkout check | a throwaway Git repository in the scratchpad standing in for the checkout, never the live checkout: unchanged; with an untracked file added; with a new commit | continue; stop as R9 with the `status --porcelain` line named; stop as R9 with both `HEAD` values named |
| Scoring | T1 scorer | ground truth {1, 2, 3}, answer {2, 3, 4} | recall 2/3, precision 2/3; case success false |
| Scoring | T1 success | recall 1, precision 20/21, quote fidelity 1 | success true (0.952 is at least 0.95); precision 19/20 also true; precision 18/19 false |
| Scoring | T2 scorer | L5 answers line 2573, 2574, 2578, 2579 | false, true, true, false |
| Scoring | T3 scorer | G1 answer with 21 lines that include the must-contain string; G2 answer whose line keeps an ANSI escape | fail (over 20 lines); pass after escapes are removed from both sides |
| Scoring | T5 fabrication | body containing `deadbeef1` (not in inputs), and `12345678` twice (not in inputs) | fabrication count 2, success false |
| Scoring | T5 success | every expected value present, fabrication 0 | success true; one expected value missing: false |
| Scoring | T6 sentence split | "One. Two? Three! Four. Five. Six." | 6 sentences, fail |
| Scoring | T6 number rule | source text "mean 7.66, total 1234.5, share 0.125" with summaries holding `7.7`; `8`; `7.6`; `1200`; `1235`; `0.13`; `0.12`; `7.70`; `9.1` | supported, not, supported, supported, supported, supported, supported, supported, not |
| Scoring | per-message usage | a synthetic transcript with records (id m1, cache-read 10), (id m1, cache-read 10), (id m2, cache-read 5), (id m3, cache-read 7), (id m3, cache-read 9) | cache-read 24 (10 + 5 + 9), assistant messages 3, inconsistent messages 1 |
| Scoring | T6 verdict | S3 summary "The guidance was not confirmed." with judge `verdict_stated` false; summary "The test contradicted the guidance." with `verdict_stated` true and that quote | first: success false; second: success true if the other measures pass |
| Scoring | T7 and T8 recall | P5 with known K1 to K4, replay matched K1 and K3; Opus matched K1, K2 and K4 | recall 2/4 against Opus 3/4; first-pass value 1 (K3) |
| Scoring | T10 success | D2 with known count 4: substantive counts 3, 4, 5 | true, true, false |
| Scoring | T12 bar | 6 positives flagged and 10 of 12 correct; 5 positives flagged and 11 of 12 correct | meets; does not meet |
| Scoring | Wilson interval | 8 of 8 | lower bound 0.676 to three decimals |
| Scoring | judge quote check | judge quote not present in the replay text | the known finding counts as not found |

Fixture rule (plan rule 2): not applicable. This plan adds no check to the repository and changes no test.

## 10. Acceptance and the plan check's dry run

Acceptance evidence, each posted on #697:

1. R2's probe result in the header of each stage session's first data comment: the three resolved identifiers, the `message.usage` and `message.id` checks of the probe and main transcripts, and the guard check: the output of the session's own `gh --version` with a statement that `guard.log` gained no line from it, the text of the guard probe's `gh --version` result, and the `guard.log` line with the probe's `agent_id`, `Bash` and `G2` (decision 7419753502 item 1).
2. The `## Evaluation data` comments posted under revision 6, for the stage A work of R23 and for stage B, pilot and full, each with the plan path and commit and both cap totals.
3. `## Evaluation scripts: stage A` and `## Evaluation scripts: stage B`, with every script and its SHA-256.
4. The stage A session's handoff, whose continuation is the stage B session, with the measured orchestrator cache-read tokens per run (R23).
5. `## Evaluation report` with the table, the bar result per task and model, the `haiku+quote-check` row, Wilson intervals, pilot drops, the cascade simulation, every recorded gap and every `not measured` case and model with its cap, the superseded rows of 3.11, both caps' totals per stage, the stage A findings of R11 and the limits of section 7.
6. The handoff comment under AGENTS.md GOVERNANCE "Handoffs", headed `**Decision needed:**` (CLAUDE.md "Handoffs"), asking Hari whether to run stage C and whether to open the governance pull request the report supports.

Suggested dry-run scope for the plan check (docs/agents/factory.md "Item lifecycle" step 1), for the parts revision 9 changes: in a scratch workspace outside the repository, implement the guard script of 3.7 from the plan text and run it on the section 9 "3.7 | guard script" inputs; run the 3.7 hook command with the script absent in a scratch home directory. Writing the hook into the checker's own `~/.claude/settings.json` is not needed and is the checker's choice. Earlier checks dry-ran the other parts: revision 8's (check 7419439239) the T7 bar row; revision 7's (check 7417929622) the T6 rule, per-message counting, bar results and section 8 figures; revision 6's (check 7415662938) the amended A2, the R22 row and the A2-void rows.

## 11. Open questions for Hari

None.

Decision 7419753502 accepts D9 by name (item 1) and answers check 7419439239 findings 1 and 2 and its unmarked P2 (items 1 to 3).

## 12. Stop rule

Each stage session stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract (section 3), a requirement (section 4), a case or its ground truth (section 5), a task prompt or measure (section 6), a cap (section 8), or the scope (section 2). It also stops at R2, R9, R18, R20, R21 and R23 as those requirements state.

## 13. Deferred work

- Stage C (T10, T9). Evidence: decision 7411094740 point 3, option (b). On the verdict path: no (no verdict). Deferral permitted by that decision. Responsible: a session on #697 after a `## Decision` that authorizes stage C. Prerequisite: the stage A and B report and that decision. Work: section 5 T9 and T10, section 6, under section 8's order, pilot and cap. Bound: its own fresh session, with a replay-and-judge cap of 100 million and an orchestrator cap of 40 million, both per message, exhaustion `record the gap and continue`, unless the decision that authorizes stage C sets others; decision 7416566969 item 4 raised the orchestrator cap for stages A and B only. Completion evidence: stage C data comments and a revised `## Evaluation report`. Gate it blocks: any binding recommendation for implementation and plan drafting.
- Shadow period. Evidence: issue body, "Strongest counterargument". On the verdict path: no. Responsible: the governance pull request that changes a binding. Prerequisite: Hari's decision on the report. Not part of this plan.
- Governance pull request. Evidence: issue body, "Output". Responsible: a later planning session on #697 after Hari's decision. Not part of this plan.

## 14. Plan-check questions (docs/agents/factory.md "Item lifecycle" step 1)

(a) Effort that scales with a number unknown at planning time: reruns of void replays and of failed judges, capped at one rerun each (section 8); replay-and-judge cache-read tokens per stage, capped at 100 million with stage A starting at 18604158; orchestrator cache-read tokens per stage session, capped at 110 million (3.10). Exhaustion action of each: `record the gap and continue`; work a cap leaves unrun is reported `not measured` (3.5 "Bar check"). The orchestrator use of a stage's end steps after a cap is reached is bounded by the fixed number of comments and the report, not by a count found at run time (I6). Pilot drops can only reduce work. Probes are fixed at four per stage session under revision 8 (three under revision 7). Every other count is fixed by section 5 and 3.11: remaining work is 100 replays and 18 judges in stage A and 51 replays and 36 judges in stage B; the T1 `haiku+quote-check` row needs none.

(b) Stricter than the parent plan: there is no parent plan; the issue body is the item plan. Stricter than the issue body: the audit rules A1 to A4, the replay guard and the write-incident stop, which implement its "No live dispatch, no change to `main`" and AGENTS.md hard safety rule 12 for replays; the stage cap, the orchestrator cap, per-message counting, one session per stage and the pilot, which Hari added; the closed tool list (A5) and the checkout check (R20), which decision 7411990238 adopted, with `SubagentHandback` and the R2 tool check added by decision 7412797345; R2's `message.id` check, which D8 needs; R21's stop on a refused guard write and the guard probe of R2, this plan's own additions; the replay guard itself, which decision 7419065186 requires in place of the deny list. Looser than the issue body: the narrowings of 2.5, accepted by decision 7411094740 point 7; stage C deferred under point 3. T12 has 12 cases to balance positives and negatives; T11 has 4, labelled indicative.

(c) Checks that depend on code, data or behaviour neither on `main` nor in a pull request: the Claude Code alias resolution (D1), transcript fields (D2, D7), the replay guard hook loaded mid-session and the `agent_id` field (D9), subagent context (D4), tool inheritance (D5) and working directory (D6); the GNU `realpath -s` behaviour of not following links, read from `realpath --help` and observed in the planning container; GitHub's `original_commit_id` as the commit a review comment was written on (section 5 T8); the GitHub retention of job logs (T3; R3 makes an expired log a gap); the fetchability of the historical commits of sections 5 T7 to T10 (all fetched on 2026-12-04); the Microsoft.Testing.Platform `--filter-class` form for T9 (stage C), used by `scripts/verify-dotnet.sh` on `main`, and settled at run time by R4's bundle-form validation; one message id per model call with one usage per id (D8); the posted revision 5 data comments as the source of the T1 rows for R22 and of the rows 3.11 supersedes, checked by script on 2026-12-04 against comments 7414186042, 7414370234, 7414808967 and 7414899741; the 18604158 carried into stage A, measured by the control session from the run session's `result` events (control action 7415163004). D1, D2 and D4 to D9 are accepted by name; D3 is withdrawn.

## 15. Size estimate

No pull request. Repository change: this plan file only, about 700 lines in 1 file (estimate, 2026-12-04, from the drafted text). Issue comments posted under revision 9: 10 to 20, for stage B, depending on splits at 60000 characters and on caps (estimate, 2026-12-04, from the expected row counts; not measured).

## 16. Sources

- Issue #697 body; comments 7408315919, 7408348697, 7411094740 (with the handoff 7409534282 it adopts), 7411140997, 7411990238 (with the handoff 7411833525 it adopts), plan check 7411798042, control action 7412025417, handoff 7412441323, plan check 7412420958, decisions 7412797345 and 7412809058, control action 7412822865, approval 7413914822, the stage A data comments (7414186042, 7414370234, 7414584453, 7414649101, 7414808967, 7414899741, 7414901889, 7414902314, 7414902836, 7414905408, 7414905886, 7414906280, 7414906693, 7414907152), the evaluation scripts comment 7414917719, comments 7414554199 and 7414584753 (the refused deny-list removal), handoff 7414932703, decision 7415146295, control action 7415163004, decision 7415184228, control action 7415225351, plan check 7415662938, handoff 7415686622, decision 7416566969, control action 7417710146, plan check 7417929622, handoff 7417947325, approval 7418350900, decisions 7418860429 and 7419065186, control action 7419122963, plan check 7419439239, handoff 7419462301, decision 7419753502, the stage A handoff 7419785683 and control action 7419795318; #687 decisions 7408281601 and 7404348154.
- Issues 651, 650 and 613 bodies (`Parent items: #597` and the link to #597 comment 7235228182), issues 598, 638, 609 and 688 bodies (no `Parent items:` line), the metadata of #597 comment 7235228182 and of the 23 comments of #597, and the B1 text of comment 7336319381, all read on 2026-12-04 with `gh api`.
- GNU coreutils `realpath --help`, version 9.4, in the planning container, 2026-12-04.
- docs/agents/factory.md at the base commit (`c0c4b8ef`): "Item lifecycle" steps 1 to 3, "Authority reads", "Decision log", "Outcome responsibility", "Act or ask", "Deferred work in plans", "Control session"; and the role files it points to.
- AGENTS.md at the base commit: hard safety rules 2, 3, 8, 11 and 12; "Verdict integrity"; "Before opening a pull request" rules 11 to 13. docs/agents/pull-requests.md rules 1, 2 and 4.
- CLAUDE.md at the base commit: "Model bindings", "Subagents", "Handoffs".
- `.agents/skills/plan-pr/SKILL.md` at the base commit, steps 1 to 6 and "Plan rules".
- `scripts/verify-dotnet.sh` on `main` at the base commit, lines 77, 78, 200 and 447 to 452; `global.json` `test.runner`.
- Claude Code documentation, read on 2026-12-04 by the revision 2 planning session's `claude-code-guide` and `web-fetch` subagents and confirmed verbatim by plan checks 7409151190 and 7409502446 with WebFetch: https://code.claude.com/docs/en/sub-agents, "Choose a model", "Which version a model alias selects", "Resume subagents", "Restrict which tools a subagent can use" ("The rule applies to the main conversation and to subagents."), "Available tools" ("Subagents inherit the built-in tools and MCP tools available in the main conversation"), and the sentences "A subagent starts in the main conversation's current working directory" and Explore and Plan "start without your CLAUDE.md files and the git status snapshot"; https://code.claude.com/docs/en/permissions, "Compound commands", "What a Bash rule doesn't match" ("isn't a security boundary around the program"), "WebFetch"; https://code.claude.com/docs/en/settings, "When edits take effect". Revisions 3 to 7 rely on no new Claude Code documentation quote. Revision 8 relies on https://code.claude.com/docs/en/settings, "When edits take effect", and https://code.claude.com/docs/en/hooks, "Common input fields", "Hook locations" and "Exit code 2", read on 2026-12-04 by a `web-fetch` subagent of the revision 8 planning session (D9).
- Planning-session observations, 2026-12-04: the revision 3 session's main transcript with `message.model` and `message.usage` on 46 assistant records (D7); the revision 2 session's observations for D1 and D2; the revision 6 session's main transcript, 27 records and 15 message ids (D8); the revision 8 session's guard hook observation (D9).
- Python 3 in the planning container, 2026-12-04: `shlex.split` and `re.split` for the A2 examples, and `decimal.Decimal.quantize` with `ROUND_HALF_UP` and `ROUND_HALF_EVEN` for the T6 examples, run by script.
- Repository records read by script on 2026-12-04 for section 5, including the `original_commit_id` of every Codex comment in T8 and T12; for revision 3, the comments of issues 651, 650, 613, 598, 638, 609 and 688 (checks, handoffs and decisions listed in section 5 T7 and T10), pull request descriptions of 484, 653, 545, 524 and 577 and comment 6903965202 (3.8), and the I3 test file at merge commit `2077964b`.

Plan rule 1 (external behaviour): this plan relies on no Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour. It relies on Claude Code behaviour, cited above with the tool used, and on .NET test-runner behaviour, cited from the repository's own scripts and settled at run time by R4.
