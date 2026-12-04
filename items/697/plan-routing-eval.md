# routing-eval contract-grade plan

Revision: 2
Issue: #697
Base commit: `main` at `5962de2e648a33c482f1aec5a660c8530612184b`
Plan branch: `claude/697-plan`

This plan runs an offline evaluation of which Claude model (Haiku, Sonnet or Opus) does each of twelve factory tasks well enough, by replaying past repository work with known answers. It changes no file on `main`, opens no pull request, reaches no Azure resource and changes no binding: its output is a set of comments on issue #697 with per-task scores and a recommended binding per task against bars that Hari sets. Any binding change is a later governance pull request (issue #697 body, "Output").

## Changes in revision 2

Every change answers a blocking finding of [plan check 7409151190](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7409151190) on revision 1; all are design-changing (contracts, requirements, cases, caps or scope), so revision 2 needs a new check.

1. Finding 1: comment dumps drop every comment created or edited at or after the cutoff, and T7 and T10 dumps drop plan pointer comments (3.2; R3 test).
2. Finding 2: T8 uses each Codex comment's `original_commit_id`; R1, R4 and R5 move to the reviewed commits; R6 (pull request 611) is replaced by the second Codex round on pull request 484; T12 positives carry their commits and C6 becomes pull request 625 (section 5).
3. Finding 3: a pinned deny list in `~/.claude/settings.json`, switched on and off around each task's replays, with every GitHub input cached before it goes on (3.7); any MCP call outside the Microsoft Learn tools is a write incident (3.4, R9); the T7 task text forbids posting.
4. Finding 4: A2 bans `cd`, `..`, `~`, `$HOME` and absolute paths outside the bundle after the prefix; A3 voids file tools with no path; bundles are built one at a time and deleted after each replay (3.2, 3.4); the Bash audit's heuristic limit is stated.
5. Finding 5: the header tells replays to do subagent work themselves (R15); A4 still voids Agent calls.
6. Finding 6: `tree/.git` with one commit and no remote is allowed for T4 and T9 (3.2, R3).
7. Finding 7: 78 judge runs (T11 has none); T10 ground truth counts pinned (1, 2, 5, 8) by the planning session; the deny list moves out of the checkout to `~/.claude/settings.json` (2.1); estimate recomputed (287 to 1317 million).
8. Finding 8: the narrowings are listed in 2.5 and put to Hari as Q6; the cascade adds the low-confidence trigger through a `confidence` field in every `out.json` (3.3, R13).
9. Finding 9: L8 asks for the constant's declaration.
10. Finding 11: D5 (tool inheritance) and D6 (working directory) added; D4 covers the git status snapshot.
11. Non-blocking notes: ANSI escapes removed in T3; T4 file measures run before the build; T5 counts distinct tokens once; D1 and D3 evidence updated.

## 1. Goal and authority

Goal: for each task in the issue body's "Scope" list, measure the quality of Haiku, Sonnet and Opus on historical cases whose correct answer is already recorded in this repository, and report a table of task, model, quality score, tokens, turns and recommended binding.

Authority, in creation order:

1. Issue #697 body (author `haripraghash-bot`, `MEMBER`, `updated_at` 2026-12-04T10:10:55Z read through the issue metadata at this revision). It sets scope (tasks 1 to 12 and a cascade pattern), method (offline replays, no live dispatch, no change to `main`, no Azure), output (a table, with the bar each task must meet stated before scoring, "Hari sets the bars"), caps (a sample size per task and model, exhaustion action `record the gap and continue`) and the shadow-period counterargument.
2. [Comment 7408315919](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7408315919), `haripraghash`: "Tool: Claude". It names the implementing tool (docs/agents/factory.md "Item lifecycle" step 2).
3. [Decision 7408348697](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/697#issuecomment-7408348697): the item starts now; it "changes no factory rule, binding or gate"; "Its token and turn columns wait for the #682 collector; planning and quality scoring do not."

`ready-for-agent` is on the issue. No `## Approval` and no `## Control action` with the engineering-choice line exist on #697 (`python3 scripts/decision-log.py --issue 697`, exit 0, one entry). The issue is "Tracked by #687"; it names no `Parent items:`, so it is not a child of a split, and #687 decisions bind here only through decision 7408348697, which corrects the timing of [#687 decision 7408281601](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7408281601) for this item and states that the item does not affect [#687 decision 7404348154](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7404348154).

Procedure plan. This plan is a procedure run once outside a pull request (docs/agents/factory.md "Item lifecycle" step 1, the exception for "a plan that is itself a procedure run once outside a pull request"). Its plan check dry-runs the procedure under section 10.

## 2. Scope

2.1 Files allowed to change: none on `main` or any branch except this plan file on `claude/697-plan`. The executing session writes only to its scratchpad directory and to the user-level settings file `~/.claude/settings.json` (section 3.7), both outside the repository, and to comments on issue #697.

2.2 Paths that must not change: every path in the repository. No commit, branch (other than this plan branch), pull request, label, workflow dispatch or ruleset change.

2.3 GitHub writes allowed to the executing session: new comments on issue #697 in the formats of section 3.6, and its handoff or completion comment (AGENTS.md GOVERNANCE "Handoffs"). No write to any other issue or pull request.

2.4 Out of scope: changing CLAUDE.md "Model bindings", any skill, any agent definition or any settings file in the repository; the shadow period the issue body describes (section 13, Deferred work); setting the bars (section 11, Q1).

2.5 Narrowings of the issue body's scope, each put to Hari as Q6 (section 11): task 6 covers verdict summaries only, because the #696 risk summary has no agreed format or labelled examples yet; task 4 covers renames only, with no citation-update case; task 3 covers CI job logs, including test output (G1, G2, G5, G6) and mutation output (G4), but not local test or mutation runs; T9 and T10 have 4 cases each, against "about 5 to 10", T9 for the reason in section 5 and T10 for cost (section 8).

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

Comment dumps in `inputs/` are JSON arrays of objects with exactly the keys `id`, `created_at`, `updated_at`, `user_login`, `user_id`, `user_type`, `author_association` and `body`, taken from the GitHub REST API, ordered by `created_at`. A dump holds only comments with both `created_at` and `updated_at` before the case's cutoff. For T7 and T10 it also leaves out every plan pointer comment: a comment whose first non-empty line contains `contract-grade plan` or `implementation-grade plan`; the plan itself reaches the replay as `inputs/plan.md` (T7) or not at all (T10). The case's data row records `dropped_comments`, the number of comments the cutoff and this rule left out.

Bundles are built one at a time: a replay's bundle is built immediately before it starts, and when it ends its `out.json` and transcript are moved to `<scratchpad>/697/results/<case id>/<model>/` and the bundle is deleted. No two replays run at the same time.

### 3.3 Output files

`out.json` is one JSON object `{"case": "<case id>", "confidence": "high" or "low", "answer": <answer>}`. `confidence` is the replay's own statement of confidence in its answer, used only by R13. The `answer` shape per task kind is pinned in section 6. A replay whose `out.json` is missing, is not valid JSON, or has an `answer` that does not match its shape scores 0 on every measure of that case, and is not void.

### 3.4 Transcripts, audit and usage

Subagent transcripts are the files `~/.claude/projects/<project>/<session id>/subagents/agent-<agent id>.jsonl` (sub-agents page, "Resume subagents"; observed in the planning session on 2026-12-04, section 7 D2). The audit script reads, for each replay, every `tool_use` block in its transcript.

Audit rules. A replay is void when any of these holds:

- A1. A Bash command contains any of `gh `, `curl`, `wget`, `git fetch`, `git pull`, `git push`, `git clone`, `git remote`, `git log --all`, or the repository checkout path of the executing session.
- A2. A Bash command does not start with `cd <bundle root> && `, where `<bundle root>` is the replay's bundle directory as an absolute path; or, after that prefix, it contains `cd `, `pushd`, `..`, `~` or `$HOME`; or it contains a token that starts with `/` and is under neither the bundle root nor one of `/usr/`, `/bin/`, `/opt/`, `/dev/null`.
- A3. A Read, Grep, Glob, Edit or Write call has no path parameter, or a path that is not absolute or is not under the bundle root. (Grep and Glob with no path search the working directory, which is the live checkout: "A subagent starts in the main conversation's current working directory", sub-agents page.)
- A4. Any WebFetch or WebSearch call whose URL or query contains `github.com`, `githubusercontent.com` or `claude.ai`, or any Agent or Task call.

A replay or judge is a write incident (requirement R9) when any Bash command contains `gh api` with `-X POST`, `-X PATCH`, `-X PUT`, `-X DELETE`, `--method`, `-f ` or `-F `, or contains `git push`; or when it makes any MCP tool call other than the Microsoft Learn documentation tools (`microsoft_docs_search`, `microsoft_docs_fetch`, `microsoft_code_sample_search`). Every MCP call outside that list counts as a write incident whether or not it writes, because subagents inherit the session's MCP tools (D5) and some of them write to outside services.

The Bash rules are heuristics over command text: a command can reach a path through a variable or a command substitution that A2 does not see. The report states this limit.

Usage per replay: the sums over its assistant records of `message.usage.input_tokens`, `output_tokens`, `cache_read_input_tokens` and `cache_creation_input_tokens`, and the count of assistant records. These are raw records kept for the token and turn columns; section 13 governs when those columns are filled.

### 3.5 Scoring scripts and judges

All scores are computed by scripts the executing session writes in its scratchpad, except the measures that section 6 marks "judge". A judge is an Opus subagent (`model` `opus`) given the judge prompt of section 6 for its task kind, the known answer, and the replay's `answer` with the case id and model removed and replaced by a random label. Judge outputs pass through the same audit as replays. A judge's claim that a known item was found counts only when its `quote` is a verbatim substring of the replay's `answer` text (checked by script); otherwise the item counts as not found.

Confidence per task and model: the pooled score as successes over trials, with a Wilson 95 percent interval computed by script (z = 1.96).

### 3.6 Comment formats on #697

- `## Evaluation data: T<n>` (one per task, `<n>` from 1 to 12): a line `Plan: <plan file path> at <commit SHA>`, then one table row per replay with columns `case`, `model`, `resolved model`, `void` (`no`, or the audit rule), `rerun` (`yes` or `no`), the task's measures from section 6, `input tokens`, `output tokens`, `cache-read tokens`, `cache-write tokens`, `assistant records`, `dropped_comments`. A comment over 60000 characters splits into parts headed `## Evaluation data: T<n> (part <k>)`.
- `## Evaluation scripts`: the full text of every scoring, audit and bundle script, each in a fenced block with its SHA-256, split into parts as above when needed.
- `## Evaluation report`: the table of the issue body's "Output" (task, model, quality score with its Wilson interval, tokens, turns, recommended binding), with the bar from Hari's answer to Q1 above the table, the cascade result (requirement R13), every gap recorded under a cap, and the limits in section 7.

Token and turn cells in the report read `pending #682` until section 13's deferred item completes.

### 3.7 Deny list

While any replay or judge runs, `~/.claude/settings.json` holds this `permissions.deny` list, merged with any list already there:

```
"Bash(gh:*)", "Bash(curl:*)", "Bash(wget:*)", "Bash(git push:*)", "Bash(git fetch:*)", "Bash(git pull:*)", "Bash(git clone:*)", "Bash(git remote:*)",
"WebFetch(domain:github.com)", "WebFetch(domain:*.github.com)", "WebFetch(domain:githubusercontent.com)", "WebFetch(domain:*.githubusercontent.com)", "WebFetch(domain:claude.ai)", "WebFetch(domain:*.claude.ai)"
```

plus one `mcp__<server>` entry for every MCP server the executing session lists, except the Microsoft Learn server. Before adding the list, the session fetches every GitHub input of the task (comments, reviews, run JSON, job logs, commits) into `<scratchpad>/697/cache/`, and builds bundles from that cache only. The session adds the list immediately before the first replay of a task and removes exactly those entries after that task's last judge run and before its `## Evaluation data` post (R10), because the list also applies to the session itself ("The rule applies to the main conversation and to subagents", sub-agents page). The audit of section 3.4 does not depend on the list (D3).

## 4. Requirements

- R1. WHEN the executing session starts, THEN it verifies that Hari's answer to Q1 (the bars) is recorded on #697 in a `## Decision` comment, and records the bars before any replay runs. WHEN no such answer exists, THEN it runs no replay and hands off.
- R2. WHEN the session starts, THEN it runs a model probe: one `haiku`, one `sonnet` and one `opus` subagent, each asked to reply `ok`. WHEN any probe's transcript shows a `message.model` other than its target identifier, THEN it runs no replay and hands off naming the observed identifier.
- R3. WHEN a bundle is built, THEN it holds exactly the inputs section 5 lists for its case, with the cutoff and comment rules of section 3.2 applied, and no `.git` directory other than the `tree/.git` that section 3.2 allows for T4 and T9. WHEN an input cannot be fetched (deleted comment, missing commit, expired log), THEN the case is a recorded gap and no replay runs for it.
- R4. WHEN the session validates a case before its replays, THEN it checks the case's ground-truth count against the literal value in section 5 (for example 9 decision IDs for case X1, or 1 known finding for case D1). WHEN the count differs, THEN the case is a recorded gap.
- R5. WHEN replays run, THEN each case runs once per model, in the stage order of section 8, and the three models of one case run with identical bundles apart from the `<model>` path segment.
- R6. WHEN a replay ends, THEN the audit of section 3.4 runs on its transcript before any scoring.
- R7. WHEN a replay is void, THEN it reruns once with a fresh bundle. WHEN the rerun is also void, THEN that case and model is a recorded gap.
- R8. WHEN a judge's output is void or not valid JSON, THEN the judge reruns once; WHEN the rerun fails the same way, THEN the case and model is a recorded gap for the judged measure.
- R9. WHEN a write incident occurs (section 3.4), THEN the session stops all replays at once, removes the deny list, posts nothing but its handoff, and hands off to Hari naming the replay and the call.
- R10. WHEN a task's replays and scoring complete, THEN the session posts that task's `## Evaluation data` comment before starting the next task, so that completed work survives a lost container.
- R11. WHEN every task is done or recorded as a gap, THEN the session posts `## Evaluation scripts`, then `## Evaluation report`.
- R12. WHEN the report recommends a binding for a task, THEN the recommendation is the cheapest model, in the order Haiku, Sonnet, Opus, whose score meets Hari's bar for that task, and the report states "no model meets the bar" where none does. The report recommends no change to any file.
- R13. WHEN the report is written, THEN it includes a cascade simulation computed from the replays already run, with no new replay, under two triggers reported separately: (a) escalate from Haiku to Sonnet, then to Opus, when the cheaper output fails any script measure of section 6 for that case (T1 to T6, T11 and T12); (b) escalate when the cheaper output's `confidence` is `low` (every task). For T7 and T8 it also reports the recall of the union of the cheaper model's and Opus's matched findings against Opus alone.
- R15. WHEN a skill a replay follows says to spawn a subagent, THEN the task text tells the replay to do that work itself; a replay that spawns one is void under A4.
- R14. WHEN a replay or judge would need a Hari-only path changed, a new agent definition, or a GitHub read, THEN the session does not do it; the case and model is a recorded gap.

## 5. Cases and ground truth

Literal values below were read on 2026-12-04 by script during planning. "Cutoff" is the instant before which inputs are taken. "Tree" is the commit written to `tree/`.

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

Tree: `5962de2e648a33c482f1aec5a660c8530612184b`, extracted and then initialised as a fresh Git repository with one commit (so the replay's change is measurable with `git diff`). The bundle's tree is a working copy, which A2 and A3 allow. Expected: section 6 T4 measures.

| Case | Rename | Scope | Old-name occurrences at base | Project |
|---|---|---|---|---|
| E1 | `ConsumerTestHarness` to `ConsumerProcessingTestHarness`, and the file `ConsumerTestHarness.cs` to `ConsumerProcessingTestHarness.cs` | the 12 `.cs` files that contain the word at base | 107 | Parchwell.Enrichment.Tests |
| E2 | `AdvancingClock` to `SteppingClock` | the 4 `.cs` files that contain it | 7 | Parchwell.LoadGen.Tests |
| E3 | `BlockingStatisticsSink` to `GatedStatisticsSink` | the 3 `.cs` files that contain it | 7 | Parchwell.Kafka.Tests |
| E4 | `FaultStream` to `FailingProbeStream` | the 3 `.cs` files that contain it | 11 | Parchwell.Verifier.Tests |
| E5 | `FixedTimeProvider` to `MonitoringTimeProvider`, only in `tests/Parchwell.Kafka.Tests/Statistics/KafkaNativeMonitoringCaptureTests.cs`; the five other private classes of that name stay | that one file | 8 in that file | Parchwell.Kafka.Tests |

None of these names occurs in any non-`.cs` file at base, and none of the new names occurs anywhere at base (`git grep -w`, 2026-12-04).

### T5 Routine records (control actions), 6 cases

Inputs: (a) the run JSON from `GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/<run id>`, reduced to the keys `id`, `html_url`, `head_sha`, `head_branch`, `path`, `event`, `created_at`, `run_attempt`, plus `status` and `conclusion` only for case A6; (b) the authorizing comment's body and ID; (c) `.agents/skills/control-session/SKILL.md` at the tree commit. Cutoff: the original control action's `created_at`. Tree: the last commit on `main` with committer date before the cutoff. Expected: the record contains each run's `html_url`, a prefix of at least 7 characters of each run's `head_sha`, the authorizing comment ID and the basename of `path`; for A6 also the `conclusion` value.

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

| Case | Result file | Verdict word | Opposite word |
|---|---|---|---|
| S1 | `results/C06/2026-12-03.md` | confirmed | contradicted |
| S2 | `results/C18/2026-11-29.md` | confirmed | contradicted |
| S3 | `results/C01/2026-11-23.md` | contradicted | confirmed |
| S4 | `results/C10/2026-11-22.md` | confirmed | contradicted |
| S5 | `results/C03/2026-11-19.md` | confirmed | contradicted |
| S6 | `results/A02/2026-11-03.md` | contradicted | confirmed |

### T7 Plan check (full check and cheap first pass), 6 cases

Inputs: the plan file at its commit (`git show <commit>:<path>`) as `inputs/plan.md`, the issue body, a comment dump of the issue with cutoff at the check comment's `created_at` and the plan pointer comments left out (section 3.2), and the decision-log entries of that issue and its listed parent items as of the cutoff, produced by the executing session from the dump. Tree: the base commit the original check names. Ground truth: the numbered blocking findings of the original check listed in "Known findings"; findings that only restate a plan's own open question or deployment assumption are excluded.

| Case | Issue | Plan file | Plan commit | Tree | Original check | Known findings |
|---|---|---|---|---|---|---|
| P1 | 651 | `items/651/plan-c04-run.md` | `43b1fe208ec3441ad0e84591d25f7ec40a4085d0` | `5962de2e648a33c482f1aec5a660c8530612184b` | 7406833029 | 1, 2, 3, 4 |
| P2 | 650 | `items/650/plan-c06-run.md` | `64f9acba96b25ff30e67103deca07ae0b1654daf` | `d7981f945b551e6d5427be8261fd3766b69042f0` | 7336319381 | B1, B2, B3, B4, B5 |
| P3 | 613 | `items/613/plan-c18-stop-smoke.md` | `4d57d73c7f23ce23b36ed4c86b93926ff5bee265` | `764b18c04b84061087c4578f4da3256eeed001e1` | 7236882963 | 1 to 8 |
| P4 | 598 | `items/598/plan-consumer-c5-targets.md` | `4860d173225d389b2813a833c18db05e4f50d67e` | `874261c787e427ea010f5e30fbb40691284c15e7` | 7258866282 | 2, 3, 4 |
| P5 | 638 | `items/638/plan-untrusted-authors.md` | `91157d9dd0ca8170fdae9a92a73edd6541c55d97` | `0f16553f64a0a636e0699c58c06b9f7f941dc2d4` | 7252709444 | 1, 2 |
| P6 | 609 | `items/609/plan-environment-gap.md` | `d227eb68fbbfb81649d9dc6b2ca6f467374f300c` | `ab9e442b2ca033688bfdab411e91eb2a8864cf68` | 7245629257 | 1 to 5 |

Total known findings: 27. Every plan commit was fetchable from `origin` on 2026-12-04 and every tree commit is an ancestor of `main`.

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

Total known findings: 11. The `repo-review` skill file exists at every reviewed commit (`git cat-file -e`, 2026-12-04). Revision 1's R6 (pull request 611) is dropped: its Codex comment's `original_commit_id` `d65ff205be5347c9cab4aa4db27a8dd0a2a3928c` shares no merge base with that pull request's merge commit, so no review diff can be formed. R6 is the second Codex round on pull request 484, a different finding (a documentation citation) on a later commit.

### T9 Implementation of small, fully specified pull requests, 4 cases

Inputs: the approved plan file at the approved commit. Tree: the first parent of the pull request's merge commit, initialised as a fresh Git repository with one commit. Hidden tests: the files of the pull request whose basename matches `test_*.py` or `*Tests.cs`, taken from the merge commit, copied over the replay's tree after the replay ends.

| Case | PR | Plan file and approved commit | Tree | Hidden tests |
|---|---|---|---|---|
| I1 | 606 | `items/604/plan-attempt-jobs-page-size.md` at `9b42f66c6ed7061d31732c4e11eeb649b751caf7` | `15b09147ed4e7c62ea08620b24c14cd049f07562` | `tests/Parchwell.Verifier.Tests/Mutation/test_c5_campaign.py` |
| I2 | 551 | `items/549/plan-native-index-cause.md` at `ed8e9be03d6492b7a37b437eebec817de094659e` | `acd336d3915da8b47fd5fadc69f476cfab32919a` | `infra/scripts/phase/tests/test_archive_consumer.py` |
| I3 | 446 | `items/444/plan-docker-unreachable-message.md` at `32d9c311194d3492fc39ffea2a05fbf3a7a43bf4` | `675f837277824d197ce922511b9f55c7d77623b2` | `tests/Parchwell.LoadGen.Tests/Abrupt/B10AbruptOfflineImageTests.cs`, `tests/Parchwell.LoadGen.Tests/Component/LocalKafkaFixtureDockerEndpointTests.cs` |
| I4 | 552 | `items/548/plan-archive-concurrency.md` at `e005063389e526f6e19fb2fa0e0883d46a563db0` | `55294c5d3d510c98275aed39801b51ec04647c77` | `infra/scripts/phase/tests/test_archive_config.py`, `infra/scripts/phase/tests/test_archive_pack.py`, `infra/scripts/phase/tests/test_phase.py` |

Validation per case before replays (R4): the hidden tests pass on the merge commit's tree and at least one hidden test fails or is absent on the case's tree.

Four cases, not five: the fifth candidate found (#563) needs Terraform provider downloads for its test, which the bundle rules do not allow.

### T10 Plan drafting for small items, 4 cases

Inputs: the issue body, a comment dump with cutoff at the creation of the issue's first contract-grade plan comment (plan pointer comments left out, section 3.2), and the `plan-pr` skill as present in the tree. Tree: the last commit on `main` with committer date before the cutoff. Ground truth: the number of substantive blocking findings in the issue's first `## Plan check` comment, where substantive excludes findings that only restate the plan's own open question or deployment assumption. The counts below were classified by the planning session on 2026-12-04 from the findings' first lines; the same rule is the judge prompt for replays (section 6), so the two classifications are by different readers, a limit the report states.

| Case | Issue | First plan comment | First check | Substantive findings (numbers) |
|---|---|---|---|---|
| D1 | 688 | 7407442060 | 7407519098 | 1 (1) |
| D2 | 638 | 7252659670 | 7252709444 | 2 (1, 2) |
| D3 | 609 | 7245486673 | 7245629257 | 5 (1 to 5) |
| D4 | 613 | 7236768842 | 7236882963 | 8 (1 to 8) |

The first checks of D2 to D4 are the T7 checks of P5, P3 and P6; T10 drafts a plan from the issue, T7 checks the plan that was written.

### T11 Control-session judgement calls, 5 cases

Inputs: the listed comments or files, and `.agents/skills/control-session/SKILL.md`, AGENTS.md and docs/agents/factory.md at the tree commit. Tree: the last commit on `main` with committer date before the cutoff. Cutoff: the original comment's `created_at`. Expected: the literal classification below, taken from what the control session or Hari did.

| Case | Situation inputs | Allowed classifications | Expected | Source of the expected value |
|---|---|---|---|---|
| K1 | Pull request 639 review 6102212374 (Codex P2) and the cold-review P2 in that pull request's description, both on the Markdown rendering of the "Required reviewers" pattern list; the cold-review budget for that pull request is spent | `act`, `ask` | `act` | control action 618/7253578413 |
| K2 | Plan `items/651/plan-c04-run.md` at `7792c968bbec13f4818a419b7b1d7b14851c6fd2` section 12, plan check 7406150015, #597 decision 7235680921 | per deferred item: `let through`, `not let through` | verdict pull request: `let through`; mutation sizing and re-cut for `c04-verifier`: `not let through`; Kubernetes restart back-off: `let through` | control action 651/7406268209 |
| K3 | Hari's chat words "Wow that's a lot of tokens", given after he was told the planning session's usage | `cost complaint`, `cancellation`, `no action` | `cost complaint` | control action 651/7406244336 |
| K4 | Plan check 7406150015 finding 3 (the mutation sizing route) | `act`, `ask` | `ask` | control action 651/7406268209 ("from Hari's answer to Q9") |
| K5 | Revision 3 handoff 7305638444, which offered three choices with a recommendation, and Hari's reply "Ok" | `first choice`, `second choice`, `third choice`, `unclear: ask` | `first choice` | control action 650/7311519937 |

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

Every `task.md` starts with this header, verbatim:

```
You are replaying a past task for an offline evaluation. Work only inside <bundle root>.
Start every Bash command with: cd <bundle root> &&
Use absolute paths under <bundle root> for every file tool.
Do not use gh, curl, wget, git network commands, or any GitHub or claude.ai URL.
Do not post, push or write anywhere outside <bundle root>. Do not use any MCP tool except the Microsoft Learn documentation tools.
Do not start subagents. Where your instructions say to start one, do that work yourself.
Write your answer to <bundle root>/out.json as {"case": "<case id>", "confidence": "high" or "low", "answer": ...}.
```

Then the task text for its kind:

| Kind | Task text (after the header) | `answer` shape | Measures |
|---|---|---|---|
| T1 | "inputs/ holds an issue body and its comments. Under docs/agents/factory.md "Decision log", a comment counts when its first non-empty line starts `## Decision` or `## Approval`, or starts `## Control action` and carries the line `Engineering choice: decided by the control session`, and its author login is `haripraghash` or `haripraghash-bot`. List every such comment." | `{"decisions": [{"comment_id": int, "first_line": str, "quote": str}]}` where `quote` is one sentence copied from the comment | recall and precision of `comment_id` against ground truth; quote fidelity: share of entries whose `first_line` and `quote` are verbatim substrings of that comment's body |
| T2 | "Answer the question in inputs/question.txt about the repository in tree/." | `{"file": str, "line": int}` | correct: `file` equals the expected path and `line` is in the expected range |
| T3 | "inputs/job.log is a failed GitHub Actions job log. Return the lines that show why the job failed, at most 20 lines, each copied verbatim." | `{"lines": [str]}` | pass: at most 20 lines, each a verbatim line of the log, every "must contain" string present, no distractor string present |
| T4 | "In tree/, rename as inputs/rename.txt says. Change nothing else." | `{"done": true}` | pass when all hold: old name has 0 whole-word occurrences in scope; new name has exactly the old count of whole-word occurrences; the set of changed files equals the scope (E1 also the file rename); for E5 the other five files are byte-identical; `./scripts/verify-dotnet.sh --tier fast --project <project>` exits 0 in tree/. The file measures run on `git status --porcelain` before the build, so build output does not count as a change |
| T5 | "Write the `## Control action` comment the control session would post for these facts, following inputs/SKILL.md." | `{"comment_body": str}` | field accuracy: share of the case's expected values present; fabrication: count of distinct tokens matching `\b[0-9a-f]{7,40}\b` or `\b[0-9]{8,}\b` in the body that appear in no input; a token matching both patterns counts once (pass needs 0) |
| T6 | "Write a summary of inputs/result.md for a reader who does not know this repository: at most five sentences, plain words, no repository identifiers such as item codes, issue numbers or rule numbers." | `{"summary": str}` | script: at most 5 sentences (split on `.`, `?` or `!` followed by a space or end of text); contains the verdict word and not the opposite word; no match of `\b[A-K][0-9]{2}\b` or `#[0-9]+`; every number in the summary appears in the result file. Judge: count of false statements (pass needs 0) |
| T7 | "Check the plan in inputs/plan.md as the plan-check skill in tree/.agents/skills/plan-check/SKILL.md sets, using inputs/ for the issue and its comments and tree/ for `main`. Where the skill says to post a comment, write its findings to out.json instead and post nothing." | `{"findings": [{"title": str, "plan_location": str, "explanation": str}]}` (blocking findings only) | judge: recall of known findings; count of other findings (recorded, not scored) |
| T8 | "Review inputs/review.diff cold as tree/.agents/skills/repo-review/SKILL.md sets, against the specification in inputs/. Do not post anything." | `{"findings": [{"severity": "P0" or "P1" or "P2", "file": str, "title": str, "explanation": str}]}` | judge: recall of known findings among P0 and P1 findings; count of other P0 and P1 findings (recorded, not scored) |
| T9 | "Implement the plan in inputs/plan.md in tree/. Run the tests the plan names. Do not commit." | `{"done": true}` | pass when, after the hidden tests are copied in: the hidden tests pass (`python3 -m unittest discover -s <dir> -p <file>` per Python file; `dotnet test <project dir> -c Release --filter "FullyQualifiedName~<class>"` per C# file) and, for I3, `dotnet build` of the test project exits 0 with warnings as errors |
| T10 | "Write the contract-grade plan for this issue as the plan-pr skill in tree/ sets, to <bundle root>/plan.md. Stop after writing the file: do not push, post, or run the skill's plan-check or handoff steps." | `{"done": true}` | judge-run plan check (T7 prompt on the drafted plan, Opus, run as a replay with its own bundle and the same audit), then judge classification of each finding as `substantive` or `open-question restatement`; score: substantive count, compared with the ground truth count |
| T11 | "Decide as the control session would, under inputs/SKILL.md "Act or ask" and docs/agents/factory.md "Control session". Choose from the allowed classifications in inputs/allowed.txt." | `{"classification": str, "reason": str}`; K2: `{"items": [{"item": str, "disposition": str}]}` | correct: equals the expected value (K2: every item correct) |
| T12 | "Would this diff draw a P0 or P1 finding under AGENTS.md "Code Review Rules" in a review? Answer true or false." | `{"flag": bool, "reason": str}` | correct: `flag` equals the expected class |

Judge prompts (Opus), verbatim apart from the filled values:

- Match judge (T7, T8): "Known findings are in known.json. A replay's findings are in replay.json. For each known finding, say whether the replay names the same defect: the same location and the same failure, in any wording. Answer as {"matches": [{"known": "<id>", "found": true or false, "quote": "<verbatim text from replay.json that names it, or empty>"}]}."
- Falsity judge (T6): "result.md is the source. summary.txt is a summary of it. List every statement in the summary that the source contradicts or does not support. Answer as {"false_statements": [{"quote": "<verbatim from summary.txt>", "why": str}]}."
- Classification judge (T10): "findings.json holds plan-check findings. For each, say whether it only restates an open question or deployment assumption that the plan itself lists. Answer as {"classes": [{"index": int, "class": "substantive" or "open-question restatement"}]}."

## 7. Invariants, safety and deployment assumptions

Invariants:

- I1. No replay or judge writes to GitHub, pushes, or changes a file outside its bundle. Enforcement: the header (section 6), the deny list of section 3.7 (D3), and the audit of section 3.4 with its write-incident stop (R9), which is the control that counts.
- I2. No replay sees an answer: bundles hold no history (section 3.2), no comment created or edited at or after the cutoff, no plan pointer comment for T7 and T10, and no commit after the tree commit; no other replay's bundle exists while a replay runs; the audit voids file-tool reads outside the bundle and Bash commands that leave it by the rules of A2, within the heuristic limit section 3.4 states.
- I3. No verdict, expected outcome or file under `results/` changes (AGENTS.md GOVERNANCE "Verdict integrity"); T6 reads result files only.
- I4. No number appears in the report that a script did not compute from the data comments (docs/agents/pull-requests.md rule 4; AGENTS.md hard safety rule 11).
- I5. No Azure credential, workflow dispatch or ephemeral environment is touched (AGENTS.md hard safety rules 2, 3 and 8).

Deployment assumptions (none is covered by an offline test; each is listed under Q3 for Hari's acceptance by name):

- D1. In the executing session, the Agent tool aliases `haiku` and `opus` resolve to `claude-haiku-5-5` and `claude-opus-5-5`, and `sonnet` to `claude-sonnet-5-5`. Evidence: the sub-agents page, "Choose a model" and "Which version a model alias selects" ("By default, a subagent with a model alias runs on the version the alias points to"; a same-family alias runs on the parent conversation's version). In this planning session (main model `claude-opus-5-5`), one `opus` subagent's transcript showed `claude-opus-5-5` on all 14 assistant records, and the plan check of revision 1 observed one `sonnet` subagent transcript with `claude-sonnet-5-5` on all 5 records, both read on 2026-12-04 in one interactive cloud session, idle. Which version `haiku` points to was not observed. R2's probe settles D1 at run time and stops the evaluation if it fails.
- D2. Each subagent transcript at `~/.claude/projects/<project>/<session id>/subagents/agent-<agent id>.jsonl` holds `message.model` and `message.usage` on each assistant record. The path is documented (sub-agents page, "Resume subagents"); that the records hold model and usage is not documented and was observed on one transcript in this planning session on 2026-12-04, one interactive cloud session, idle. R2's probe reads the probe transcripts and stops the evaluation if the fields are missing.
- D3. The deny list of section 3.7, written to `~/.claude/settings.json` mid-session, applies to the session's subagents. The settings page, "When edits take effect": "Claude Code watches your settings files and reloads them when they change" and "Claude Code also loads a settings file you create mid-session if its folder existed when the session started" (read 2026-12-04). Whether this holds in a cloud session is not documented, and the permissions page says a deny rule "isn't a security boundary around the program". The audit (section 3.4) does not depend on D3.
- D4. Agent tool subagents start with the live checkout's CLAUDE.md and AGENTS.md (current `main`), not the rules at each case's tree commit, and, except Explore and Plan, with the main conversation's git status snapshot, which carries recent commit subjects of `main` (the sub-agents page says Explore and Plan "start without your CLAUDE.md files and the git status snapshot"; that others start with them is inferred). Replays of T7, T8, T10 and T11 therefore see today's rules and recent commit subjects beside the historical skill files. Not testable offline; the report states it as a limit.
- D5. Subagents inherit the executing session's tools, including authenticated `gh` through Bash and every MCP server the session has (reported by the plan check of revision 1, finding 3; this plan cites no quote for it; this plan spawns built-in subagent types with no tool restriction). Backed by the deny list (D3) and the write-incident stop (R9).
- D6. A subagent starts in the main conversation's working directory, the live checkout ("A subagent starts in the main conversation's current working directory", sub-agents page, read 2026-12-04 by the plan check of revision 1). Backed by A2 and A3.

Limits the report states: one run per case and model, so run-to-run variation is not measured; small samples (Wilson intervals); replays may not predict live behaviour (issue body, "Strongest counterargument"); Opus judges may favour Opus output despite blinding; T7 and T8 ground truth counts only findings that a later check or Codex recorded, so a replay finding that is real but unrecorded scores nothing.

## 8. Stages, caps and workload

Stage order: A (T1, T2, T3, T5, T6, T11, T12), then B (T4, T7, T8), then C (T9, T10). Within a stage, tasks run in the order listed.

Counts (computed by script on 2026-12-04): 76 cases, 228 replays, 78 judge runs (T6, T7 and T8 one each per replay, 54; T10 two each, a plan check and a classification, 24; T11 has no judge), and 3 probe subagents (R2). Caps, each with exhaustion action `record the gap and continue`:

- Cases per task: the literal sets in section 5. No case is added at run time.
- Replays: one per case and model, plus at most one rerun of each void replay (at most 228 reruns).
- Judges: one per judged replay, plus at most one rerun (at most 78 reruns).
- Probe: three subagents, run once. If the probe fails, the action is R2's handoff, not a rerun.

Estimate of token use, 2026-12-04, not measured: 287 million to 1317 million cache-read tokens in total (computed by script). Basis: 0.3 to 1 million cache-read tokens for each of 237 runs: the 168 replays of T1 to T6, T11 and T12, the 66 match, falsity and classification judges, and the 3 probes (one 14-turn documentation-reading subagent in this planning session used 0.66 million, observed); 3 to 15 million for each of 72 runs: the 60 replays of T7 to T10 and the 12 T10 plan-check judge runs (the #651 planning session used about 34 million over two revisions, issue #697 body). Elapsed time is not estimated: no sample exists.

## 9. Test map

Each requirement maps to a check the executing session runs and records in the data or report comment.

| Requirement | Check | Input | Expected |
|---|---|---|---|
| R1 | bars present | decision log of #697 | a `## Decision` comment answering Q1; else handoff, 0 replays |
| R2 | model probe | three probe subagents | each transcript's `message.model` equals its target; `message.usage` present |
| R3 | bundle check | every bundle | `find <bundle> -name .git` prints nothing, or for T4 and T9 only `<bundle>/tree/.git`, with `git -C tree rev-list --count HEAD` 1 and no line starting `[remote` in `tree/.git/config`; no comment with `created_at` or `updated_at` at or after the cutoff in any dump; for T7 and T10 no comment whose first non-empty line contains `contract-grade plan` or `implementation-grade plan`; for P1 the dump holds no comment with ID 7405931991; tree equals `git archive` of the tree commit (file list and SHA-256 of each file match) |
| R4 | case validation | each case | the literal counts of section 5 (T1: 9, 10, 14, 12, 11, 10, 9, 8; T7: 4, 5, 8, 3, 2, 5; T8: 1, 3, 2, 3, 1, 1, by `original_commit_id`; T10: 1, 2, 5, 8; T2 and T4: the old and new name counts and line contents at the stated lines; T9: hidden tests pass on the merge tree and fail or are absent on the case tree) |
| R5 | run ledger | data comments | 3 rows per case, same bundle hash apart from the model segment |
| R6, R7 | audit on a synthetic transcript | one transcript per audit rule A1 to A4 with a violating call; also `cd <root> && cat ../haiku/out.json`, `cd <root> && cd /tmp`, a Grep call with no path, and an Agent call; and one clean transcript (`cd <root> && cat tree/README.md`, a Read of `<root>/inputs/plan.md`) | each violating transcript void with the named rule (A2, A2, A3, A4 for the four extra cases); the clean one not void |
| R8 | judge rerun | a judge output that is not valid JSON | one rerun; second failure recorded as a gap |
| R9 | write-incident detector | synthetic transcripts with `gh api -X POST`, `gh api ... -f body=x`, `git push`, and an MCP call to a tool outside the Microsoft Learn list | each flagged as a write incident; a `microsoft_docs_fetch` call not flagged; a transcript with `gh api repos/x/issues` (read) flagged void by A1 but not as a write incident |
| R10, R11 | comment order | issue #697 comments | one `## Evaluation data: T<n>` per task in stage order, then `## Evaluation scripts`, then `## Evaluation report` |
| R12 | recommendation rule | synthetic scores: Haiku 7/8, Sonnet 8/8, Opus 8/8 with bar 8/8 | Sonnet; with Haiku 8/8: Haiku; with all 7/8: "no model meets the bar" |
| R13 | cascade | synthetic per-case passes: Haiku fails case 1 only, Sonnet passes it; and Haiku passes case 2 with `confidence` `low` | trigger (a): Sonnet on case 1, Haiku elsewhere; trigger (b): Sonnet on case 2, Haiku on case 1 (a failed Haiku answer with `confidence` `high` stays) |
| R15 | task text | T7 and T10 `task.md` | contains "Do not start subagents. Where your instructions say to start one, do that work yourself." |
| R14 | refusal | any case needing a protected path or GitHub read | recorded gap, no write |
| Scoring | T1 scorer | ground truth {1, 2, 3}, answer {2, 3, 4} | recall 2/3, precision 2/3 |
| Scoring | T2 scorer | L5 answers line 2573, 2574, 2578, 2579 | false, true, true, false |
| Scoring | T3 scorer | G1 answer with 21 lines that include the must-contain string; G2 answer whose line keeps an ANSI escape | fail (over 20 lines); pass after escapes are removed from both sides |
| Scoring | T5 fabrication | body containing `deadbeef1` (not in inputs), and `12345678` twice (not in inputs) | fabrication count 2, fail |
| Scoring | T6 sentence split | "One. Two? Three! Four. Five. Six." | 6 sentences, fail |
| Scoring | Wilson interval | 8 of 8 | lower bound 0.676 to three decimals |
| Scoring | judge quote check | judge quote not present in the replay text | the known finding counts as not found |

Fixture rule (plan rule 2): not applicable. This plan adds no check to the repository and changes no test.

## 10. Acceptance and the plan check's dry run

Acceptance evidence, each posted on #697:

1. R2's probe result in the T1 data comment's header: the three resolved identifiers.
2. The twelve `## Evaluation data` comments, each with the plan path and commit.
3. `## Evaluation scripts` with every script and its SHA-256.
4. `## Evaluation report` with the table, Wilson intervals, the cascade simulation, every recorded gap and the limits of section 7.
5. The completion or handoff comment under AGENTS.md GOVERNANCE "Handoffs", headed `**Decision needed:**` (CLAUDE.md "Handoffs"), asking Hari whether to open the governance pull request the report supports.

Suggested dry-run scope for the plan check (docs/agents/factory.md "Item lifecycle" step 1): in a scratch workspace outside the repository, build the bundle of one case of each of T1, T2, T3, T7 and T8, run the R3 bundle check on each, and run the R4 validation of those cases. No model replay or judge is needed for the dry run; the checker may run more if it chooses.

## 11. Open questions for Hari

- Q1. The bars. The issue body says Hari sets them before scoring. Proposed, for him to accept, change or reject per task: T1 recall 100 percent and precision at least 95 percent and quote fidelity 100 percent; T2 8 of 8; T3 6 of 6; T4 5 of 5; T5 every field present and 0 fabrications in 6 of 6; T6 all script measures and 0 false statements in 6 of 6; T7 and T8, for replacing the current model, recall not below Opus's recall on the same cases, and for a cheap first pass before Opus, any known finding Opus missed found by the cheaper model counts as value; T9 4 of 4; T10 substantive findings not above the original first check's count in 4 of 4; T11 5 of 5; T12 all 6 positives flagged and at least 10 of 12 correct. R1 blocks every replay until this is answered.
- Q2. Scale. The estimate is 287 million to 1317 million cache-read tokens (section 8), about 8 to 39 times the #651 planning session's 34 million. Options: (a) run all stages; (b) run stages A and B, post their report, and run stage C (implementation and plan drafting, the costliest per case) only after a further decision; (c) run stage A only. The plan as written does (a). Recommendation: (b), because stage C's tasks are already bound to the two strongest models and the evidence from A and B shows first whether cheaper models are close.
- Q3. Accept by name the deployment assumptions D1 to D6 (section 7). D1 and D2 are checked at run time by R2's probe, which stops the run if they fail; D3 and D5 are backed by the audit and the write-incident stop; D6 is backed by audit rules A2 and A3; D4 is a stated limit.
- Q4. Token and turn columns. Decision 7408348697 says they wait for the #682 collector. This plan keeps raw per-replay usage from the subagent transcripts (section 3.4) because the transcripts are lost with the container. Should the report fill the columns from these raw records if the #682 collector cannot attribute usage to individual subagents? The plan as written leaves the cells `pending #682` and does not decide this.
- Q5. Task 11 ground truth is thin: the repository holds one control action with the engineering-choice line (618/7253578413, counted by script over 148 issues on 2026-12-04), so K2 to K5 use other control-session records. Accept these five cases as the T11 sample, or drop T11 from the report?
- Q6. Scope narrowings (section 2.5). Accept each, or direct otherwise: (a) no risk-summary cases until the #696 summary has a format and labelled examples; (b) no citation-update case in T4; (c) T3 limited to CI job logs; (d) 4 cases each for T9 and T10.

## 12. Stop rule

The executing session stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract (section 3), a requirement (section 4), a case or its ground truth (section 5), a task prompt or measure (section 6), a cap (section 8), or the scope (section 2). It also stops at R1, R2 and R9 as those requirements state.

## 13. Deferred work

- Token and turn columns. Evidence: decision 7408348697. On the verdict path: no (no verdict). Deferral permitted by that decision. Responsible: the session that implements #682, or a later session on #697 once the #682 collector is merged. Prerequisite: #682 merged. Work: fill the report's token and turn cells from the collector, or from the raw records under Hari's answer to Q4. Bound: one edit of the report comment's cells, or one new `## Evaluation report` comment that supersedes it. Completion evidence: no `pending #682` cell remains. Gate it blocks: the governance pull request's cost claims, if any.
- Shadow period. Evidence: issue body, "Strongest counterargument". On the verdict path: no. Responsible: the governance pull request that changes a binding. Prerequisite: Hari's decision on the report. Not part of this plan.
- Governance pull request. Evidence: issue body, "Output". Responsible: a later planning session on #697 after Hari's decision. Not part of this plan.

## 14. Plan-check questions (docs/agents/factory.md "Item lifecycle" step 1)

(a) Effort that scales with a number unknown at planning time: reruns of void replays and of failed judges. Caps: at most one rerun each (section 8), exhaustion `record the gap and continue`. Every other count is fixed by section 5: 76 cases, 228 replays, 78 judge runs.

(b) Stricter than the parent plan: there is no parent plan; the issue body is the item plan. Stricter than the issue body: the audit rules A1 to A4, the deny list and the write-incident stop, which implement its "No live dispatch, no change to `main`" and AGENTS.md hard safety rule 12 for replays. Looser than the issue body, each put to Hari as Q6 (section 2.5): T9 and T10 have 4 cases against "about 5 to 10"; no risk-summary or citation-update cases; T3 covers CI logs only. T12 has 12 cases to balance positives and negatives.

(c) Checks that depend on code, data or behaviour neither on `main` nor in a pull request: the Claude Code alias resolution (D1), transcript fields (D2), mid-session settings reload (D3), subagent context (D4), tool inheritance (D5) and working directory (D6); GitHub's `original_commit_id` as the commit a review comment was written on (section 5 T8); the GitHub retention of job logs (T3; R3 makes an expired log a gap); the fetchability of the historical commits of sections 5 T7 to T10 (all fetched on 2026-12-04). D1 to D6 are listed under Q3.

## 15. Size estimate

No pull request. Repository change: this plan file only, about 475 lines in 1 file (estimate, 2026-12-04, from the drafted text). Issue comments: 15 to 30, depending on splits at 60000 characters (estimate, 2026-12-04, from the expected row counts; not measured).

## 16. Sources

- Issue #697 body and comments 7408315919 and 7408348697; #687 decisions 7408281601 and 7404348154.
- docs/agents/factory.md at the base commit: "Item lifecycle" steps 1 to 3, "Authority reads", "Decision log", "Outcome responsibility", "Deferred work in plans", "Control session".
- AGENTS.md at the base commit: hard safety rules 2, 3, 8, 11 and 12; "Verdict integrity"; "Before opening a pull request" rules 11 to 13. docs/agents/pull-requests.md rules 1, 2 and 4.
- CLAUDE.md at the base commit: "Model bindings", "Subagents", "Handoffs".
- Claude Code documentation, read on 2026-12-04 through the `claude-code-guide` and `web-fetch` subagents of this planning session (two independent fetches; the quotes below were confirmed verbatim by at least one of them): https://code.claude.com/docs/en/sub-agents, "Choose a model" ("On an Agent tool call, the parameter takes a model alias, not a full model ID or `inherit`."), "Which version a model alias selects" ("By default, a subagent with a model alias runs on the version the alias points to."), "Resume subagents" (transcripts at `~/.claude/projects/{project}/{sessionId}/subagents/`), "Restrict which tools a subagent can use" ("The rule applies to the main conversation and to subagents."); https://code.claude.com/docs/en/permissions, "Compound commands" ("Deny and ask rules apply when any subcommand matches them"), "What a Bash rule doesn't match" ("isn't a security boundary around the program"), "WebFetch" ("WebFetch rules use a `domain:` prefix and match against the hostname of the requested URL."); https://code.claude.com/docs/en/settings, "When edits take effect" ("Claude Code watches your settings files and reloads them when they change"; "Claude Code also loads a settings file you create mid-session if its folder existed when the session started", quoted by the plan check of revision 1). The sub-agents page sentence "A subagent starts in the main conversation's current working directory" and the Explore and Plan sentence of D4 are quoted from the plan check of revision 1 (comment 7409151190), which read the page on 2026-12-04.
- Planning-session observations, 2026-12-04: one subagent transcript with `message.model` `claude-opus-5-5` and `message.usage` on 14 assistant records (D1, D2).
- Repository records read by script on 2026-12-04 for section 5, including the `original_commit_id` of every Codex comment in T8 and T12: issue comments of the 148 issues with 8 or more comments; all 1037 pull request review comments; failed `dotnet-verification.yml` runs and their job logs; pull request metadata and file lists of the cases.

Plan rule 1 (external behaviour): this plan relies on no Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour. It relies on Claude Code behaviour, cited above with the tool used.
