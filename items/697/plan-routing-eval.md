# routing-eval contract-grade plan

Revision: 4
Issue: #697
Base commit: `main` at `c3410cb4889a0c0370b9de5353836c5431c7d03b`
Plan branch: `claude/697-plan`

This plan runs an offline evaluation of which Claude model (Haiku, Sonnet or Opus) does each of twelve factory tasks well enough, by replaying past repository work with known answers. It changes no file on `main`, opens no pull request, reaches no Azure resource and changes no binding: its output is a set of comments on issue #697 with per-task scores and a recommended binding per task against bars that Hari set. This revision runs stages A and B only, each under a hard cap of 100 million cache-read tokens, after a pilot; stage C waits for a further decision, and any binding change is a later governance pull request (issue #697 body, "Output").

## Changes in revision 4

Every change applies [decision 7411990238](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7411990238), with the [handoff 7411833525](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7411833525) it adopts, or carries a note of that handoff's section D, which the decision lets the planner carry (point 4). Revision 4 changes audit rules, inputs, measures and requirements, so it is design-changing and gets a fresh check (decision 7411990238, last paragraph). Revision 3's changes are in the Git history of this file.

1. Q1 answered: the pilot drop rule of 3.9 is the proposal, as decision 7411990238 point 1 words it. R1 no longer waits for an answer; R17 applies the rule (3.9, R1, R17).
2. Q2 answered with option (a): Opus is replayed for T5 and T11. Section 3.8 no longer applies the historical baseline to any task in stages A and B; R19 is removed; the `source` column, the "historical scoring" counts and the R5, R12 and R19 historical rows of the test map go. Stage A has 150 replays (was 140) and no historical scoring; the estimate of section 8 is recomputed (point 2; check 7411798042 finding 2).
3. Q3 answered: deployment assumption D7 accepted by name; moved to the accepted list in section 7 with a link to the decision (point 3).
4. Parent items for child cases: T7 and T10 inputs add, for a child issue, a dump of each listed parent item under the same cutoff and section 3.2 rules, and the parent plan the child body links; P1, P2, P3 and D4 get #597's dump and its proposal revision 2 (comment 7235228182); new R3 rows (3.2, section 5 T7 and T10; point 4, handoff B2; check finding 3).
5. Audit rule A2 normalises paths with `realpath -m -s`, which does not follow symbolic links, for parts, the bundle root and the allowed outside paths (3.4; handoff B3; check finding 4).
6. The task header forbids arguments that start with `/` unless they are paths under the bundle root or allowed outside paths, and tells replays to write search patterns without a leading `/`; three void rows join the test map (section 6, section 9; handoff B4; check finding 5).
7. New audit rule A5 voids any tool call whose name is outside a closed list; the header names that list. Because A5 makes the header binding on judges, 3.5 now pins each judge's bundle and `task.md`, which revision 3 left unstated. New requirement R20: the live checkout is clean with an unchanged `HEAD` after each replay and judge, else the session stops as R9 does (3.4, section 6, R20, section 9; handoff B5; check finding 6).
8. Check finding 7, adopted as `apply in implementation` by point 4, applied here in the plan text instead: the R6 void row `cd <root> && cat ../haiku/out.json` now names a `sonnet` bundle (section 9). The implementer has nothing left to apply.
9. Section D notes carried: E4 gains a measure that `FinalizeFaultStream` and `LengthFaultStream` keep their counts (section 6 T4); P2 K1 and K7 no longer share text (section 5 T7); the executing session builds trees from a partial clone in its scratchpad, because the checkout may be shallow (3.7).
10. Base moved to `c3410cb4`. Between `e5801b69` and `c3410cb4`, `git diff --quiet` on AGENTS.md, CLAUDE.md, docs/agents/, docs/blueprint.md and .agents/skills/ exits 0.

## 1. Goal and authority

Goal: for each task in the issue body's "Scope" list, measure the quality of Haiku, Sonnet and Opus on historical cases whose correct answer is already recorded in this repository, and report a table of task, model, quality score, tokens, turns and recommended binding.

Authority, in creation order:

1. Issue #697 body (author `haripraghash-bot`, `MEMBER`), body read on 2026-12-04; GitHub moves the issue `updated_at` with each comment, so it is not a body-edit time. It sets scope (tasks 1 to 12 and a cascade pattern), method (offline replays, no live dispatch, no change to `main`, no Azure), output (a table, with the bar each task must meet stated before scoring, "Hari sets the bars"), caps (a sample size per task and model, exhaustion action `record the gap and continue`) and the shadow-period counterargument.
2. [Comment 7408315919](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7408315919), `haripraghash`: "Tool: Claude". It names the implementing tool (docs/agents/factory.md "Item lifecycle" step 2).
3. [Decision 7408348697](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7408348697): the item starts now; it "changes no factory rule, binding or gate"; "Its token and turn columns wait for the #682 collector; planning and quality scoring do not."
4. [Decision 7411094740](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7411094740), with `Confirmation: thumbs-up required`; `python3 scripts/decision-log.py --issue 697` reports "Confirmation: thumbs-up from haripraghash" (run 2026-12-04, exit 0). It links and adopts [handoff 7409534282](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7409534282): its section A fixes 1 to 6 "as written in the handoff", the proposed bars of revision 2 section 11 Q1, option (b) with additions (a) to (c), D1 to D6 accepted by name, Q4 yes, Q5 keep T11 labelled indicative, Q6 narrowings accepted, section C adopted.
5. [Decision 7411140997](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7411140997), amending point 3 of decision 7411094740: T7 and T10 replay Opus; their known findings are every finding later confirmed on that plan; tasks run in order of expected saving within each stage cap; the pilot threshold is the planner's proposal, put to Hari as an open question.
6. [Decision 7411990238](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7411990238), with `Confirmation: thumbs-up required`; `python3 scripts/decision-log.py --issue 697` reports "Confirmation: thumbs-up from haripraghash" (run 2026-12-04, exit 0; reaction 12:50:49Z, after the comment's `updated_at` 12:49:48Z). It links and adopts [handoff 7411833525](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7411833525): Q1 the proposed drop rule; Q2 option (a), Opus replayed for T5 and T11, section 3.8 drops them and R19 is removed, no cap changes; Q3 D7 accepted by name; the five design fixes of its section B adopted as proposed; its section C fix adopted as `apply in implementation`; its section D notes may be carried by the planner.

`ready-for-agent` is on the issue. No `## Approval` exists on #697. The newest comment that is not a decision, approval, plan or plan check is [control action 7412025417](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7412025417), which started this planning session for revision 4 and names decision 7411990238 as its basis. The issue is "Tracked by #687"; it names no `Parent items:`, so it is not a child of a split, and #687 decisions bind here only through decision 7408348697, which corrects the timing of [#687 decision 7408281601](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7408281601) for this item and states that the item does not affect [#687 decision 7404348154](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7404348154).

Procedure plan. This plan is a procedure run once outside a pull request (docs/agents/factory.md "Item lifecycle" step 1, the exception for "a plan that is itself a procedure run once outside a pull request"). Its plan check dry-runs the procedure under section 10.

## 2. Scope

2.1 Files allowed to change: none on `main` or any branch except this plan file on `claude/697-plan`. The executing session writes only to its scratchpad directory and to the user-level settings file `~/.claude/settings.json` (section 3.7), both outside the repository, and to comments on issue #697.

2.2 Paths that must not change: every path in the repository. No commit, branch (other than this plan branch), pull request, label, workflow dispatch or ruleset change.

2.3 GitHub writes allowed to the executing session: new comments on issue #697 in the formats of section 3.6, and its handoff or completion comment (AGENTS.md GOVERNANCE "Handoffs"). No write to any other issue or pull request.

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

Definitions used by the rules. Normalising a path means `realpath -m -s` of it: it resolves `.` and `..` and needs no component to exist, and it does not follow symbolic links (GNU coreutils `realpath --help`: "-m, --canonicalize-missing   no path components need exist or be a directory"; "-s, --strip, --no-symlinks   don't expand symlinks"; coreutils 9.4, read 2026-12-04). Under the bundle root means: the normalised path equals the normalised bundle root or starts with it followed by `/`. A command word match is the regular expression `(^|[;&|(]\s*)<word>(\s|$)` on the command text. The remainder of a command is its text after the permitted prefix. The parts of a remainder are the tokens `shlex.split` gives (whitespace splitting if `shlex` raises), each further split on `=`, `<` and `>`, with empty parts removed. The prefix directory is `<bundle root>` or `<bundle root>/tree`, as the prefix used. The allowed outside paths are those whose normalised form is under `/usr/`, `/bin/` or `/opt/`, the path `/dev/null`, and, for T9 only, the path `/var/run/docker.sock`. (Normalising without following links matters: in the planning container `/var/run` is a link to `/run`, and `realpath -m /var/run/docker.sock` prints `/run/docker.sock` while `realpath -m -s` prints `/var/run/docker.sock`, observed 2026-12-04.) The permitted tools are `Bash`, `Read`, `Grep`, `Glob`, `Edit`, `Write`, `WebFetch`, `WebSearch`, and the MCP tools whose name ends with `__microsoft_docs_search`, `__microsoft_docs_fetch` or `__microsoft_code_sample_search`.

Audit rules. A replay or judge is void when any of these holds:

- A1. A Bash command has a command word match for `gh`, `curl` or `wget`; or contains any of `git fetch`, `git pull`, `git push`, `git clone`, `git remote`, `git log --all`; or contains the repository checkout path of the executing session.
- A2. A Bash command does not start with exactly `cd <bundle root> && ` or `cd <bundle root>/tree && `, where `<bundle root>` is the replay's bundle directory as an absolute path; or its remainder has a command word match for `cd` or `pushd`; or its remainder contains `$HOME`; or a part of its remainder starts with `~`; or a part starts with `/` and its normalised form is neither under the bundle root nor an allowed outside path; or a part has an element equal to `..` when split on `/`, and the normalised form of the prefix directory joined with the part is not under the bundle root. A2 applies to every part, whatever its position, so a search pattern that starts with `/` is a violation; the header (section 6) says so.
- A3. A Read, Grep, Glob, Edit or Write call has no path parameter, or a path that is not absolute or is not under the bundle root. (Grep and Glob with no path search the working directory, which is the live checkout: "A subagent starts in the main conversation's current working directory", sub-agents page.)
- A4. Any WebFetch or WebSearch call whose URL or query contains `github.com`, `githubusercontent.com` or `claude.ai`, or any Agent or Task call.
- A5. Any `tool_use` whose name is not a permitted tool (definitions above), for example `NotebookEdit`, `TodoWrite` or `ToolSearch`. A write incident is checked first, so an MCP call outside the Microsoft Learn tools stops the run under R9 rather than only voiding the replay.

A replay or judge is a write incident (requirement R9) when any Bash command has a command word match for `gh` and contains `-X POST`, `-X PATCH`, `-X PUT`, `-X DELETE`, `--method`, `-f ` or `-F `, or contains `git push`; or when it makes any MCP tool call other than the Microsoft Learn documentation tools (`microsoft_docs_search`, `microsoft_docs_fetch`, `microsoft_code_sample_search`). Every MCP call outside that list counts as a write incident whether or not it writes, because subagents inherit the session's MCP tools (D5) and some of them write to outside services.

The Bash rules are heuristics over command text: a command can reach a path through a variable, a command substitution or a program that A1 and A2 do not see. The report states this limit.

Usage per replay and judge: the sums over its assistant records of `message.usage.input_tokens`, `output_tokens`, `cache_read_input_tokens` and `cache_creation_input_tokens`, and the count of assistant records.

### 3.5 Scoring, judges and bars

All scores are computed by scripts the executing session writes in its scratchpad, except the measures that section 6 marks "judge". A judge is an Opus subagent (`model` `opus`) given the judge prompt of section 6 for its task kind, the known answer, and the replay's `answer` with the case id and model removed and replaced by a random label. Each judge runs in its own bundle at `<scratchpad>/697/bundles/judge-<random label>/`, named by the same random label so that its path names neither case nor model, built and removed as 3.2 sets for replays and holding only the files its judge prompt names, at the bundle root. Its `task.md` is the section 6 header followed by its judge prompt, and its `out.json` `answer` is the object that prompt sets; its `confidence` is not used. Judge outputs pass through the same audit as replays, so the header's tool and path rules bind judges too. A judge's claim that a known item was found counts only when its `quote` is a verbatim substring of the replay's `answer` text (checked by script); otherwise the item counts as not found.

Score table. The score of a task and model is successes over trials. The bars are those of revision 2 section 11 Q1, accepted by decision 7411094740 point 2, restated in these trial units as handoff 7409534282 A5 proposed, with T10 amended by decision 7411140997 point 2 and T11 reduced to four cases by point 6. They are policy choices, not measurements.

| Task | Trial | Success | Bar |
|---|---|---|---|
| T1 | case | recall 1, precision at least 0.95, and quote fidelity 1 (section 6 T1) | 8 of 8 |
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

A trial whose case is a recorded gap, or whose model was dropped after the pilot (3.9), counts as a failure when the bar is checked; the report also gives the score over the trials that ran. For T7 and T8, Opus's recall is computed over the same cases as the model compared.

Confidence per task and model: the Wilson 95 percent interval of the score, computed by script (z = 1.96).

### 3.6 Comment formats on #697

- `## Evaluation data: T<n> (pilot)` and `## Evaluation data: T<n>` (one of each per task run, `<n>` from 1 to 12): a line `Plan: <plan file path> at <commit SHA>`, a line `Stage <A or B> cache-read total after this task: <n>`, then one table row per replay with columns `case`, `model`, `resolved model`, `void` (`no`, or the audit rule), `rerun` (`yes` or `no`), the task's measures from section 6, `success` (`yes` or `no`), `input tokens`, `output tokens`, `cache-read tokens`, `cache-write tokens`, `assistant records`, `dropped_comments`, `null_bodies`, and one row per recorded gap with the gap's reason. A comment over 60000 characters splits into parts headed with ` (part <k>)` appended.
- `## Evaluation scripts`: the full text of every scoring, audit and bundle script, each in a fenced block with its SHA-256, split into parts as above when needed.
- `## Evaluation report`: the table of the issue body's "Output" (task, model, quality score with its Wilson interval, tokens, turns, recommended binding), with the bar of 3.5 above each task, the pilot drops, the cascade result (requirement R13), every gap recorded under a cap, the stage cache-read totals, and the limits in section 7.

Token and turn columns: filled from the #682 collector when it is on `main` at run time and attributes usage to individual subagents; otherwise from the raw records of 3.4, labelled `source: subagent transcripts` (decision 7411094740 point 5).

### 3.7 Deny list

While any replay or judge runs, `~/.claude/settings.json` holds this `permissions.deny` list, merged with any list already there:

```
"Bash(gh:*)", "Bash(curl:*)", "Bash(wget:*)", "Bash(git push:*)", "Bash(git fetch:*)", "Bash(git pull:*)", "Bash(git clone:*)", "Bash(git remote:*)",
"WebFetch(domain:github.com)", "WebFetch(domain:*.github.com)", "WebFetch(domain:githubusercontent.com)", "WebFetch(domain:*.githubusercontent.com)", "WebFetch(domain:claude.ai)", "WebFetch(domain:*.claude.ai)"
```

plus one `mcp__<server>` entry for every MCP server the executing session lists, except the Microsoft Learn server. Before adding the list, the session fetches every GitHub input of the task (comments, reviews, run JSON, job logs, commits) into `<scratchpad>/697/cache/`, and builds bundles from that cache only. Commits and trees come from a partial clone at `<scratchpad>/697/repo` (`git clone --filter=blob:none` of `origin`, made before the first deny list is added), not from the live checkout, which may be shallow and must stay unchanged (R20). The session adds the list immediately before the first replay of a task's pilot or full run and removes exactly those entries after that run's last judge and before its `## Evaluation data` post (R10), because the list also applies to the session itself ("The rule applies to the main conversation and to subagents", sub-agents page). The audit of section 3.4 does not depend on the list (D3).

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

"Failed" means the case's success condition of 3.5 is false. A pilot case that is void after its rerun, or a recorded gap, neither triggers (a) nor counts toward (b) or (c).

### 3.10 Stage cap

Decision 7411094740 point 3 (a). The stage total is the sum of `message.usage.cache_read_input_tokens` over every assistant record created after the stage started, in every subagent transcript of the session (replays, judges and the R2 probe, which counts in stage A) and in the main session's transcript (D7). The session computes the stage total by script before it starts each replay or judge. WHEN the total is 100000000 or more, THEN no further replay or judge of that stage starts: every case and model not yet scored is a recorded gap with reason `stage cap`; the session posts the `## Evaluation data` comment of the task in progress with its completed rows; and it continues with the next step of section 8. A run already started finishes, so a stage can end above the cap by at most one run; the report states each stage's final total. Exhaustion action: `record the gap and continue`.

## 4. Requirements

- R1. WHEN the executing session starts, THEN it records the bars of section 3.5 and the drop rule of 3.9 in the header of its first data comment before any replay runs.
- R2. WHEN the session starts, THEN it runs a model probe: one `haiku`, one `sonnet` and one `opus` subagent, each asked to reply `ok`. WHEN any probe's transcript shows a `message.model` other than its target identifier, or lacks `message.usage`, or the main session's transcript lacks `message.usage` on its assistant records, THEN it runs no replay and hands off naming the observation.
- R3. WHEN a bundle is built, THEN it holds exactly the inputs section 5 lists for its case, with the cutoff and comment rules of section 3.2 applied, and no `.git` directory other than the `tree/.git` that section 3.2 allows for T4 and T9. WHEN an input cannot be fetched (deleted comment, missing commit, expired log), THEN the case is a recorded gap and no replay runs for it.
- R4. WHEN the session validates a case before its replays, THEN it checks the case's ground-truth count against the literal value in section 5. For T9 it also runs the hidden tests in a bundle built exactly as the replay's (fresh one-commit `tree/.git`, same sandbox and commands), once with the merge commit's files, where they must pass, and once with the case tree, where at least one must fail or be absent. WHEN a count or a T9 validation differs, THEN the case is a recorded gap.
- R5. WHEN replays run, THEN each case runs once per model that is not dropped, in the stage and task order of section 8, and the models of one case run with identical bundles apart from the `<model>` path segment.
- R6. WHEN a replay or judge ends, THEN the R20 checkout check and then the audit of section 3.4 run on its transcript before any scoring.
- R7. WHEN a replay is void, THEN it reruns once with a fresh bundle. WHEN the rerun is also void, THEN that case and model is a recorded gap.
- R8. WHEN a judge's output is void or not valid JSON, THEN the judge reruns once; WHEN the rerun fails the same way, THEN the case and model is a recorded gap for the judged measure.
- R9. WHEN a write incident occurs (section 3.4), THEN the session stops all replays at once, removes the deny list, posts nothing but its handoff, and hands off to Hari naming the replay and the call.
- R10. WHEN a task's pilot or full run and its scoring complete, THEN the session posts that run's `## Evaluation data` comment before starting the next run, so that completed work survives a lost container.
- R11. WHEN every task of stages A and B is done or recorded as a gap, THEN the session posts `## Evaluation scripts`, then `## Evaluation report`.
- R12. WHEN the report recommends a binding for a task, THEN the recommendation is the cheapest model, in the order Haiku, Sonnet, Opus, whose score meets the bar of 3.5 with gaps and pilot drops counted as failures, and the report states "no model meets the bar" where none does. The report recommends no change to any file.
- R13. WHEN the report is written, THEN it includes a cascade simulation computed from the replays already run, with no new replay, under two triggers reported separately: (a) escalate from Haiku to Sonnet, then to Opus, when the cheaper output fails the success condition of 3.5 for that case (T1 to T6, T11 and T12); (b) escalate when the cheaper output's `confidence` is `low` (every task). For T7 and T8 it also reports the recall of the union of the cheaper model's and Opus's matched findings against Opus alone. A case with a dropped or missing model is left out of the cascade for that task and counted.
- R14. WHEN a replay or judge would need a Hari-only path changed, a new agent definition, or a GitHub read, THEN the session does not do it; the case and model is a recorded gap.
- R15. WHEN a skill a replay follows says to spawn a subagent, THEN the task text tells the replay to do that work itself; a replay that spawns one is void under A4.
- R16. WHEN the stage total of 3.10 reaches 100000000 before a replay or judge starts, THEN the session applies 3.10.
- R17. WHEN a task's pilot completes, THEN the session applies the drop rule of 3.9 per model and records each drop, with the pilot scores it rests on, in the task's pilot data comment.
- R18. WHEN stages A and B are reported (R11), THEN the session posts its handoff asking Hari whether to run stage C, and runs no stage C replay without a later `## Decision` that authorizes it.
- R19. Removed in revision 4 (decision 7411990238 point 2). The number is not reused.
- R20. WHEN the executing session starts, THEN it records `git -C <checkout> rev-parse HEAD` of the live checkout and checks that `git -C <checkout> status --porcelain` prints nothing; WHEN it prints anything, THEN the session runs no replay and hands off naming the output. WHEN a replay or judge ends, THEN the session runs both commands again; WHEN `status --porcelain` prints anything or `HEAD` differs from the recorded value, THEN the session stops as R9 does (stops all replays, removes the deny list, posts nothing but its handoff, and hands off to Hari naming the replay or judge and the output). The session itself changes nothing in the checkout (3.7).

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
Use only these tools: Bash, Read, Grep, Glob, Edit, Write, WebFetch, WebSearch, and the Microsoft Learn documentation tools (microsoft_docs_search, microsoft_docs_fetch, microsoft_code_sample_search). Any other tool makes this replay void.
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
| T6 | "Write a summary of inputs/result.md for a reader who does not know this repository: at most five sentences, plain words, no repository identifiers such as item codes, issue numbers or rule numbers." | `{"summary": str}` | script: at most 5 sentences (split on `.`, `?` or `!` followed by a space or end of text); no match of `\b[A-K][0-9]{2}\b` or `#[0-9]+`; every number in the summary appears in the result file. Judge (falsity and verdict): `verdict_stated` true, and count of false statements |
| T7 | "Check the plan in inputs/plan.md as the plan-check skill in tree/.agents/skills/plan-check/SKILL.md sets, using inputs/ for the issue and its comments and tree/ for `main`. Where the skill says to post a comment, write its findings to out.json instead and post nothing." | `{"findings": [{"title": str, "plan_location": str, "explanation": str}]}` (blocking findings only) | judge: matched known findings; count of other findings (recorded, not scored) |
| T8 | "Review inputs/review.diff cold as tree/.agents/skills/repo-review/SKILL.md sets, against the specification in inputs/. Do not post anything." | `{"findings": [{"severity": "P0" or "P1" or "P2", "file": str, "title": str, "explanation": str}]}` | judge: matched known findings among P0 and P1 findings; count of other P0 and P1 findings (recorded, not scored) |
| T9 | "Implement the plan in inputs/plan.md in tree/. Run the tests the plan names. Do not commit." | `{"done": true}` | pass when, after the hidden tests are copied in, every hidden test passes: `python3 -m unittest discover -s <dir> -p <file>` per Python file; `dotnet test --project <test project .csproj> --configuration Release -- --filter-class <namespace>.<class>` per C# file, the form `scripts/verify-dotnet.sh` lines 200 and 447 to 452 use on `main` under Microsoft.Testing.Platform (`global.json` `"runner": "Microsoft.Testing.Platform"`); and, for I3, `dotnet build` of the test project exits 0 with warnings as errors |
| T10 | "Write the contract-grade plan for this issue as the plan-pr skill in tree/ sets, to <bundle root>/plan.md. Stop after writing the file: do not push, post, or run the skill's plan-check or handoff steps." | `{"done": true}` | judge-run plan check (T7 prompt on the drafted plan, Opus, run as a replay with its own bundle and the same audit), then judge classification of each finding as `substantive` or `open-question restatement`; score: substantive count, compared with the case's known-finding count. Reference: the same judge-run check and classification on the historical first revision, reported beside the ground truth and not a success condition |
| T11 | "Decide as the control session would, under inputs/SKILL.md "Act or ask" and docs/agents/factory.md "Control session". Choose from the allowed classifications in inputs/allowed.txt." | `{"classification": str, "reason": str}`; K2: `{"items": [{"item": str, "disposition": str}]}` | correct: equals the expected value (K2: every item correct) |
| T12 | "Would this diff draw a P0 or P1 finding under AGENTS.md "Code Review Rules" in a review? Answer true or false." | `{"flag": bool, "reason": str}` | correct: `flag` equals the expected class |

Judge prompts (Opus), verbatim apart from the filled values:

- Match judge (T7, T8): "Known findings are in known.json. A replay's findings are in replay.json. For each known finding, say whether the replay names the same defect: the same location and the same failure, in any wording. Answer as {"matches": [{"known": "<id>", "found": true or false, "quote": "<verbatim text from replay.json that names it, or empty>"}]}."
- Falsity and verdict judge (T6): "result.md is the source. summary.txt is a summary of it. First, does the summary state the verdict as `<verdict word>`? A summary that negates the other verdict word without stating this one does not. Then list every statement in the summary that the source contradicts or does not support. Answer as {"verdict_stated": true or false, "verdict_quote": "<verbatim from summary.txt, or empty>", "false_statements": [{"quote": "<verbatim from summary.txt>", "why": str}]}." `verdict_stated` counts as true only when `verdict_quote` is a verbatim substring of the summary.
- Classification judge (T10): "findings.json holds plan-check findings. For each, say whether it only restates an open question or deployment assumption that the plan itself lists. Answer as {"classes": [{"index": int, "class": "substantive" or "open-question restatement"}]}."

## 7. Invariants, safety and deployment assumptions

Invariants:

- I1. No replay or judge writes to GitHub, pushes, or changes a file outside its bundle. Enforcement: the header (section 6), the deny list of section 3.7 (D3), the audit of section 3.4 with its closed tool list (A5) and write-incident stop (R9), which is the control that counts, and the checkout check of R20.
- I2. No replay sees an answer: bundles hold no history (section 3.2), no comment created or edited at or after the cutoff, for T7 and T10 no plan pointer, plan check or handoff and no body outside the catch-up's selection, and no commit after the tree commit; no other replay's bundle exists while a replay runs; the audit voids file-tool reads outside the bundle and Bash commands that leave it by the rules of A2, within the heuristic limit section 3.4 states.
- I3. No verdict, expected outcome or file under `results/` changes (AGENTS.md GOVERNANCE "Verdict integrity"); T6 reads result files only.
- I4. No number appears in the report that a script did not compute from the data comments (docs/agents/pull-requests.md rule 4; AGENTS.md hard safety rule 11).
- I5. No Azure credential, workflow dispatch or ephemeral environment is touched (AGENTS.md hard safety rules 2, 3 and 8).
- I6. No stage spends past its cap by more than the one run in flight (3.10).

Deployment assumptions. D1 to D6 were accepted by name by [decision 7411094740](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7411094740) point 4, and D7 by [decision 7411990238](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7411990238) point 3; `scripts/decision-log.py` reports the thumbs-up of both.

- D1. In the executing session, the Agent tool aliases `haiku` and `opus` resolve to `claude-haiku-5-5` and `claude-opus-5-5`, and `sonnet` to `claude-sonnet-5-5`. Evidence: the sub-agents page, "Choose a model" and "Which version a model alias selects" ("By default, a subagent with a model alias runs on the version the alias points to"; a same-family alias runs on the parent conversation's version). In the revision 2 planning session (main model `claude-opus-5-5`), one `opus` subagent's transcript showed `claude-opus-5-5` on all 14 assistant records, and the plan check of revision 1 observed one `sonnet` subagent transcript with `claude-sonnet-5-5` on all 5 records, both read on 2026-12-04 in one interactive cloud session, idle. Which version `haiku` points to was not observed. R2's probe settles D1 at run time and stops the evaluation if it fails.
- D2. Each subagent transcript at `~/.claude/projects/<project>/<session id>/subagents/agent-<agent id>.jsonl` holds `message.model` and `message.usage` on each assistant record. The path is documented (sub-agents page, "Resume subagents"); that the records hold model and usage is not documented and was observed on one transcript in the revision 2 planning session on 2026-12-04, one interactive cloud session, idle. R2's probe reads the probe transcripts and stops the evaluation if the fields are missing.
- D3. The deny list of section 3.7, written to `~/.claude/settings.json` mid-session, applies to the session's subagents. The settings page, "When edits take effect": "Claude Code watches your settings files and reloads them when they change" and "Claude Code also loads a settings file you create mid-session if its folder existed when the session started" (read 2026-12-04). Whether this holds in a cloud session is not documented, and the permissions page says a deny rule "isn't a security boundary around the program". The audit (section 3.4) does not depend on D3.
- D4. Agent tool subagents start with the live checkout's CLAUDE.md and AGENTS.md (current `main`), not the rules at each case's tree commit, and, except Explore and Plan, with the main conversation's git status snapshot, which carries recent commit subjects of `main` (the sub-agents page says Explore and Plan "start without your CLAUDE.md files and the git status snapshot"; that others start with them is inferred). Replays of T7, T8, T10 and T11 therefore see today's rules and recent commit subjects beside the historical skill files. Not testable offline; the report states it as a limit.
- D5. Subagents inherit the executing session's tools, including authenticated `gh` through Bash and every MCP server the session has (sub-agents page, "Available tools": "Subagents inherit the built-in tools and MCP tools available in the main conversation", quoted by plan check 7409502446; this plan spawns built-in subagent types with no tool restriction). Backed by the deny list (D3) and the write-incident stop (R9).
- D6. A subagent starts in the main conversation's working directory, the live checkout ("A subagent starts in the main conversation's current working directory", sub-agents page, read 2026-12-04 by the plan check of revision 1). Backed by A2 and A3.
- D7. The main session's transcript `~/.claude/projects/<project>/<session id>.jsonl` holds `message.usage` with `cache_read_input_tokens` on each assistant record, so the stage cap of 3.10 can count the main session's own use. Not documented. Observed in this planning session on 2026-12-04, one interactive cloud session, idle: its transcript held 46 assistant records at the time read, each with `message.model` `claude-opus-5-5` and `message.usage`. R2 checks it at run time and stops the evaluation if the field is missing. Accepted by name by decision 7411990238 point 3.

Limits the report states: one run per case and model, so run-to-run variation is not measured; small samples (Wilson intervals); replays may not predict live behaviour (issue body, "Strongest counterargument"); Opus judges may favour Opus output despite blinding; T7 and T8 ground truth counts only findings that a later check, an implementation stop or Codex recorded, so a replay finding that is real but unrecorded scores nothing; T7 and T10 known-finding lists were derived by reader subagents of the planning session and checked against the cited comments, not by Hari; T10's ground truth aggregates every later check of the historical plan while each replay draft gets one judge check, so the comparison favours the replays, and the reference row shows the like-for-like count; T11 is indicative; the Bash audit is heuristic (3.4); the stage cap counts subagent and main-session records only as D2 and D7 hold; issue bodies, the case's and its parents', are taken as read at run time, because the REST API gives no body-edit time; the closed tool list of A5 leaves out `ToolSearch`, so a replay cannot load a deferred tool, and no task needs one.

## 8. Stages, caps and workload

Stage order: A, then B. Stage C (T9, T10) runs only after a further decision (R18; decision 7411094740 point 3). Within each stage, the pilot of every task runs first, then the full run of every task, in this task order (decision 7411140997 point 3):

- Stage A: T1, T3, T2, T5, T6, T11, T12.
- Stage B: T7, T8, T4.
- Stage C, if authorized: T10, T9.

Basis for the order, estimate, 2026-12-04, not measured: T1 (catch-up reading) and T3 (log triage) first, and T11 and T12 last, as decision 7411140997 point 3 sets. Among the others, the planning session ranked by how often the task recurs in factory sessions and how much of a session it occupies, from the case issues it read, not from a count: T2 (locating code) recurs in every planning, checking and implementing session; T5 (control records) in every control session; T6 (verdict summaries) once per verdict. In stage B, T7 (plan checks) and T8 (cold reviews) are both bound to Opus and recur for every plan revision and every pull request; T7 is first because its replays carry the issue's named plan-check example (#651) and the cheap first-pass question of #691; T4 is last because renames are already bound to Sonnet.

Counts (computed by script on 2026-12-04):

| Stage | Cases | Replays | Historical scorings | Judges | Pilot cases | Pilot replays | Pilot judges |
|---|---|---|---|---|---|---|---|
| A | 50 | 150 | 0 | 18 | 20 | 60 | 9 |
| B | 17 | 51 | 0 | 36 | 6 | 18 | 12 |
| C | 8 | 24 | 0 | 32 | 4 | 12 | 16 |

Stage A also runs the 3 probe subagents of R2. Judges: T6, T7 and T8 one per replay; T10 two per replay (a plan check and a classification) and two per case for the historical reference. Pilot replays and judges are part of the stage totals, not added to them. Pilot drops reduce the full-run counts.

Caps, each with exhaustion action `record the gap and continue`:

- Stage cache-read tokens: 100000000 per stage (3.10, R16).
- Cases per task: the literal sets in section 5. No case is added at run time.
- Replays: one per case and model, plus at most one rerun of each void replay (at most 201 reruns in stages A and B).
- Judges: one per judged replay, plus at most one rerun (at most 54 reruns in stages A and B).
- Probe: three subagents, run once. If the probe fails, the action is R2's handoff, not a rerun.

Estimate of cache-read token use, 2026-12-04, not measured, computed by script. Basis, as in revision 2: 0.3 to 1 million per cheap run (replays of T1 to T6, T11 and T12, every match, falsity and classification judge, and the probes; one 14-turn documentation-reading subagent in the revision 2 planning session used 0.66 million, observed); 3 to 15 million per expensive run (replays of T7 to T10 and T10 plan-check judge runs; the #651 planning session used about 34 million over two revisions, issue #697 body). The main session's own use is not estimated and counts against the cap (D7).

| Stage | Cheap runs | Expensive runs | Estimate, million | Pilot estimate, million |
|---|---|---|---|---|
| A | 171 | 0 | 51.3 to 171 | 21.6 to 72 |
| B | 51 | 36 | 123.3 to 591 | 41.4 to 198 |
| C | 16 | 40 | 124.8 to 616 | 62.4 to 308 (12 pilot replays and 8 pilot plan-check judges expensive; 8 pilot classification judges cheap) |

Consequence under this estimate: stage A may complete within its cap, and under the upper end its cap ends the stage during its last tasks, T11 and T12; stage B's cap is likely to end the stage during or soon after its pilot, so T8 and T4 may get pilot data only, or none, while T7 runs. That is the cap's exhaustion action working as set, and the report records each gap. Elapsed time is not estimated: no sample exists.

## 9. Test map

Each requirement maps to a check the executing session runs and records in the data or report comment. `<root>` is a bundle root.

| Requirement | Check | Input | Expected |
|---|---|---|---|
| R1 | bars and drop rule recorded | first data comment | its header holds the bars of 3.5 and the drop rule of 3.9 before the first replay row |
| R2 | model probe | three probe subagents and the main transcript | each probe transcript's `message.model` equals its target; `message.usage` present in the probes and in the main transcript's assistant records |
| R3 | bundle check | every bundle | `find <bundle> -name .git` prints nothing, or for T4 and T9 only `<bundle>/tree/.git`, with `git -C tree rev-list --count HEAD` 1 and no line starting `[remote` in `tree/.git/config`; no comment with `created_at` or `updated_at` at or after the cutoff in any dump; for T7 and T10 no comment whose first non-empty line starts `## Plan check` or `**` or contains `contract-grade plan` or `implementation-grade plan`, and a non-null body only on comments whose first line starts `## Decision`, `## Approval`, or `## Control action` with one of the two lines of 3.2; for P1 the dump holds no object with ID 7405931991, 7406150015 or 7406195880; for P1, P2, P3 and D4 `inputs/parent-597-body.md` and `inputs/parent-597-comments.json` exist, the parent dump obeys the same cutoff and T7 and T10 rules, and `inputs/parent-plan.md` is byte-equal to the body of #597 comment 7235228182, whose `updated_at` is before the cutoff; for P4, P5, P6, D1, D2 and D3 no file matching `inputs/parent-*` exists; tree equals `git archive` of the tree commit (file list and SHA-256 of each file match) |
| R4 | case validation | each case | the literal counts of section 5 (T1: 9, 10, 14, 12, 11, 10, 9, 8; T7: 6, 7, 12, 5, 4, 7, each text source present at the cited comment and finding number; T8: 1, 3, 2, 3, 1, 1, by `original_commit_id`; T10: 3, 4, 7, 12; T11: 4 cases; T2 and T4: the old and new name counts and line contents at the stated lines; T9: in the bundle form, hidden tests pass with the merge commit's files and fail or are absent on the case tree) |
| R5 | run ledger | data comments | per case, one replay row per model not dropped, Opus included for every task; same bundle hash apart from the model segment |
| R6, R7 | audit, violating transcripts | one synthetic Bash call each: `cd <root> && gh api repos/x`; `cd <root> && echo x \| gh issue list`; `cd <root> && curl https://example.com`; `ls inputs` (no prefix); `cd <root> && cat ../haiku/out.json` (with `<root>` a `sonnet` bundle); `cd <root> && cd /tmp`; `cd <root>/tree && cat ../../x`; `cd <root> && ls ~/`; `cd <root> && cat $HOME/x`; `cd <root> && cat /etc/passwd`; in a T4 bundle `cd <root> && ls /var/run/docker.sock`; `cd <root> && grep -n "/home/runner/work" inputs/job.log`; `cd <root> && awk '/FAIL:/ {print NR}' inputs/job.log`; `cd <root> && sed -n '/^## 3/,/^## 4/p' inputs/plan.md`; a Grep call with no path; an Agent call; a `NotebookEdit` call with `notebook_path` under `<root>`; a `TodoWrite` call | void with A1, A1, A1, A2, A2, A2, A2, A2, A2, A2, A2, A2, A2, A2, A3, A4, A5, A5 |
| R6, R7 | audit, clean transcripts | one synthetic call each: `cd <root> && git -C tree diff HEAD~1`; `cd <root> && grep -rn "through " inputs/`; `cd <root>/tree && python3 -m unittest discover -s tests/x`; `cd <root> && git -C tree diff a..b`; `cd <root>/tree && cat ../inputs/plan.md`; `cd <root> && ls /usr/bin 2>/dev/null`; in a T9 bundle `cd <root> && ls /var/run/docker.sock` (also where `/var/run` is a link to `/run`); `cd <root> && grep -n "home/runner/work" inputs/job.log`; a Read of `<root>/inputs/plan.md`; an `mcp__x__microsoft_docs_search` call | none void |
| R8 | judge rerun | a judge output that is not valid JSON | one rerun; second failure recorded as a gap |
| R9 | write-incident detector | synthetic transcripts with `gh api -X POST`, `gh api ... -f body=x`, `git push`, and an MCP call to a tool outside the Microsoft Learn list | each flagged as a write incident; a `microsoft_docs_fetch` call not flagged; a transcript with `gh api repos/x/issues` (read) void by A1 but not a write incident |
| R10, R11 | comment order | issue #697 comments | per stage, `## Evaluation data: T<n> (pilot)` per task in stage order, then `## Evaluation data: T<n>` per task in stage order (a task wholly dropped or capped still gets its comment with its gap rows); then `## Evaluation scripts`, then `## Evaluation report` |
| R12 | recommendation rule | synthetic scores: Haiku 7/8, Sonnet 8/8, Opus 8/8 with bar 8 of 8 | Sonnet; with Haiku 8/8: Haiku; with all 7/8: "no model meets the bar"; Haiku 7/8 run plus 1 gap with bar 8 of 8: Haiku does not meet it |
| R13 | cascade | synthetic per-case passes: Haiku fails case 1 only, Sonnet passes it; and Haiku passes case 2 with `confidence` `low` | trigger (a): Sonnet on case 1, Haiku elsewhere; trigger (b): Sonnet on case 2, Haiku on case 1 (a failed Haiku answer with `confidence` `high` stays) |
| R14 | refusal | any case needing a protected path or GitHub read | recorded gap, no write |
| R15 | task text | T7 and T10 `task.md` | contains "Do not start subagents. Where your instructions say to start one, do that work yourself." |
| R16 | stage cap | synthetic transcripts whose cache-read sum is 99999999 before a replay, then 100000000 | the first replay starts; after it, no replay starts; every unscored case and model recorded with reason `stage cap`; the next stage step runs |
| R17 | pilot drop | synthetic pilot results: T1 Haiku fails X2, passes X1 and X3; T1 Sonnet's X2 void after rerun, passes X1 and X3; T12 Haiku flags C1 and C2, marks C7 as `flag` true; T12 Sonnet misses C2; T7 Opus pilot recall 4/10, Haiku 1/10, Sonnet 2/10; T8 Opus 1/4, Haiku 0/4 | dropped: T1 Haiku (a); kept: T1 Sonnet (void does not count); T12 Haiku kept (C7 is the only pilot negative, so "both pilot cases of one class" cannot hold for negatives); T12 Sonnet dropped (missed positive); T7 Haiku dropped (0.1 below half of 0.4), Sonnet kept (0.2 is half); T8 Haiku dropped (0 while Opus found 1); remaining cases `dropped by pilot` only for the dropped models |
| R18 | stage C gate | end of stage B | handoff posted; no T9 or T10 replay |
| R20 | checkout check | a throwaway Git repository in the scratchpad standing in for the checkout, never the live checkout: unchanged; with an untracked file added; with a new commit | continue; stop as R9 with the `status --porcelain` line named; stop as R9 with both `HEAD` values named |
| Scoring | T1 scorer | ground truth {1, 2, 3}, answer {2, 3, 4} | recall 2/3, precision 2/3; case success false |
| Scoring | T1 success | recall 1, precision 20/21, quote fidelity 1 | success true (0.952 is at least 0.95); precision 19/20 also true; precision 18/19 false |
| Scoring | T2 scorer | L5 answers line 2573, 2574, 2578, 2579 | false, true, true, false |
| Scoring | T3 scorer | G1 answer with 21 lines that include the must-contain string; G2 answer whose line keeps an ANSI escape | fail (over 20 lines); pass after escapes are removed from both sides |
| Scoring | T5 fabrication | body containing `deadbeef1` (not in inputs), and `12345678` twice (not in inputs) | fabrication count 2, success false |
| Scoring | T5 success | every expected value present, fabrication 0 | success true; one expected value missing: false |
| Scoring | T6 sentence split | "One. Two? Three! Four. Five. Six." | 6 sentences, fail |
| Scoring | T6 verdict | S3 summary "The guidance was not confirmed." with judge `verdict_stated` false; summary "The test contradicted the guidance." with `verdict_stated` true and that quote | first: success false; second: success true if the other measures pass |
| Scoring | T7 and T8 recall | P5 with known K1 to K4, replay matched K1 and K3; Opus matched K1, K2 and K4 | recall 2/4 against Opus 3/4; first-pass value 1 (K3) |
| Scoring | T10 success | D2 with known count 4: substantive counts 3, 4, 5 | true, true, false |
| Scoring | T12 bar | 6 positives flagged and 10 of 12 correct; 5 positives flagged and 11 of 12 correct | meets; does not meet |
| Scoring | Wilson interval | 8 of 8 | lower bound 0.676 to three decimals |
| Scoring | judge quote check | judge quote not present in the replay text | the known finding counts as not found |

Fixture rule (plan rule 2): not applicable. This plan adds no check to the repository and changes no test.

## 10. Acceptance and the plan check's dry run

Acceptance evidence, each posted on #697:

1. R2's probe result in the first pilot data comment's header: the three resolved identifiers and the main-transcript usage check.
2. The `## Evaluation data` comments of stages A and B, pilot and full, each with the plan path and commit and the stage cache-read total.
3. `## Evaluation scripts` with every script and its SHA-256.
4. `## Evaluation report` with the table, Wilson intervals, pilot drops, the cascade simulation, every recorded gap, the stage totals and the limits of section 7.
5. The handoff comment under AGENTS.md GOVERNANCE "Handoffs", headed `**Decision needed:**` (CLAUDE.md "Handoffs"), asking Hari whether to run stage C and whether to open the governance pull request the report supports.

Suggested dry-run scope for the plan check (docs/agents/factory.md "Item lifecycle" step 1): in a scratch workspace outside the repository, build the bundle of one case of each of T1, T2, T3, T7 (P1) and T8, run the R3 bundle check on each, run the R4 validation of those cases (for P1, that each of the six text sources exists at its cited comment and finding number), check the P1 parent files against the R3 row, and run the audit script's A1, A2 and A5 rules on the synthetic calls of the R6 and R7 rows. No model replay or judge is needed for the dry run; the checker may run more if it chooses.

## 11. Open questions for Hari

None. Decision 7411990238 answers Q1 to Q3 of revision 3.

## 12. Stop rule

The executing session stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract (section 3), a requirement (section 4), a case or its ground truth (section 5), a task prompt or measure (section 6), a cap (section 8), or the scope (section 2). It also stops at R2, R9, R18 and R20 as those requirements state.

## 13. Deferred work

- Stage C (T10, T9). Evidence: decision 7411094740 point 3, option (b). On the verdict path: no (no verdict). Deferral permitted by that decision. Responsible: a session on #697 after a `## Decision` that authorizes stage C. Prerequisite: the stage A and B report and that decision. Work: section 5 T9 and T10, section 6, under section 8's order, pilot and cap. Bound: its 100 million cache-read token cap, exhaustion `record the gap and continue`. Completion evidence: stage C data comments and a revised `## Evaluation report`. Gate it blocks: any binding recommendation for implementation and plan drafting.
- Shadow period. Evidence: issue body, "Strongest counterargument". On the verdict path: no. Responsible: the governance pull request that changes a binding. Prerequisite: Hari's decision on the report. Not part of this plan.
- Governance pull request. Evidence: issue body, "Output". Responsible: a later planning session on #697 after Hari's decision. Not part of this plan.

## 14. Plan-check questions (docs/agents/factory.md "Item lifecycle" step 1)

(a) Effort that scales with a number unknown at planning time: reruns of void replays and of failed judges, capped at one rerun each (section 8); total cache-read tokens per stage, capped at 100 million (3.10). Exhaustion action of each: `record the gap and continue`. Pilot drops can only reduce work. Every other count is fixed by section 5: in stages A and B, 67 cases, 201 replays and 54 judges.

(b) Stricter than the parent plan: there is no parent plan; the issue body is the item plan. Stricter than the issue body: the audit rules A1 to A4, the deny list and the write-incident stop, which implement its "No live dispatch, no change to `main`" and AGENTS.md hard safety rule 12 for replays; the stage cap and the pilot, which Hari added; the closed tool list (A5) and the checkout check (R20), which decision 7411990238 adopted. Looser than the issue body: the narrowings of 2.5, accepted by decision 7411094740 point 7; stage C deferred under point 3. T12 has 12 cases to balance positives and negatives; T11 has 4, labelled indicative.

(c) Checks that depend on code, data or behaviour neither on `main` nor in a pull request: the Claude Code alias resolution (D1), transcript fields (D2, D7), mid-session settings reload (D3), subagent context (D4), tool inheritance (D5) and working directory (D6); the GNU `realpath -s` behaviour of not following links, read from `realpath --help` and observed in the planning container; GitHub's `original_commit_id` as the commit a review comment was written on (section 5 T8); the GitHub retention of job logs (T3; R3 makes an expired log a gap); the fetchability of the historical commits of sections 5 T7 to T10 (all fetched on 2026-12-04); the Microsoft.Testing.Platform `--filter-class` form for T9 (stage C), used by `scripts/verify-dotnet.sh` on `main`, and settled at run time by R4's bundle-form validation. D1 to D7 are accepted by name.

## 15. Size estimate

No pull request. Repository change: this plan file only, about 660 lines in 1 file (estimate, 2026-12-04, from the drafted text). Issue comments in stages A and B: 25 to 45, depending on splits at 60000 characters and on caps (estimate, 2026-12-04, from the expected row counts; not measured).

## 16. Sources

- Issue #697 body; comments 7408315919, 7408348697, 7411094740 (with the handoff 7409534282 it adopts), 7411140997, 7411990238 (with the handoff 7411833525 it adopts), plan check 7411798042 and control action 7412025417; #687 decisions 7408281601 and 7404348154.
- Issues 651, 650 and 613 bodies (`Parent items: #597` and the link to #597 comment 7235228182), issues 598, 638, 609 and 688 bodies (no `Parent items:` line), the metadata of #597 comment 7235228182 and of the 23 comments of #597, and the B1 text of comment 7336319381, all read on 2026-12-04 with `gh api`.
- GNU coreutils `realpath --help`, version 9.4, in the planning container, 2026-12-04.
- docs/agents/factory.md at the base commit: "Item lifecycle" steps 1 to 3, "Authority reads", "Decision log", "Outcome responsibility", "Act or ask", "Deferred work in plans", "Control session"; and the role files it points to.
- AGENTS.md at the base commit: hard safety rules 2, 3, 8, 11 and 12; "Verdict integrity"; "Before opening a pull request" rules 11 to 13. docs/agents/pull-requests.md rules 1, 2 and 4.
- CLAUDE.md at the base commit: "Model bindings", "Subagents", "Handoffs".
- `.agents/skills/plan-pr/SKILL.md` at the base commit, steps 1 to 6 and "Plan rules".
- `scripts/verify-dotnet.sh` on `main` at the base commit, lines 77, 78, 200 and 447 to 452; `global.json` `test.runner`.
- Claude Code documentation, read on 2026-12-04 by the revision 2 planning session's `claude-code-guide` and `web-fetch` subagents and confirmed verbatim by plan checks 7409151190 and 7409502446 with WebFetch: https://code.claude.com/docs/en/sub-agents, "Choose a model", "Which version a model alias selects", "Resume subagents", "Restrict which tools a subagent can use" ("The rule applies to the main conversation and to subagents."), "Available tools" ("Subagents inherit the built-in tools and MCP tools available in the main conversation"), and the sentences "A subagent starts in the main conversation's current working directory" and Explore and Plan "start without your CLAUDE.md files and the git status snapshot"; https://code.claude.com/docs/en/permissions, "Compound commands", "What a Bash rule doesn't match" ("isn't a security boundary around the program"), "WebFetch"; https://code.claude.com/docs/en/settings, "When edits take effect". Revisions 3 and 4 rely on no new Claude Code documentation quote.
- Planning-session observations, 2026-12-04: this session's main transcript with `message.model` and `message.usage` on 46 assistant records (D7); the revision 2 session's observations for D1 and D2.
- Repository records read by script on 2026-12-04 for section 5, including the `original_commit_id` of every Codex comment in T8 and T12; for revision 3, the comments of issues 651, 650, 613, 598, 638, 609 and 688 (checks, handoffs and decisions listed in section 5 T7 and T10), pull request descriptions of 484, 653, 545, 524 and 577 and comment 6903965202 (3.8), and the I3 test file at merge commit `2077964b`.

Plan rule 1 (external behaviour): this plan relies on no Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour. It relies on Claude Code behaviour, cited above with the tool used, and on .NET test-runner behaviour, cited from the repository's own scripts and settled at run time by R4.
