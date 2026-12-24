# codex-cold-review contract-grade plan (issue 995)

Codex gets one written procedure for the cold review it must have before it pushes work for a pull request. The reviewer is a separate `codex exec` run that starts with no earlier conversation, cannot write files, and uses GPT-6.3 Astra at medium effort. The Mac route was probed while this plan was written. The Codex Cloud route is not proven, so a test decides which of three fixed texts the procedure carries for the cloud.

Revision: 2. Base commit: `f109fa5dd3a8c70fd368e621da93eddafbfdc638`. One pull request, `codex-cold-review`.

## 1. Goal and authority

The issue's `Outcome`:

> A Codex session that implements an issue can run the cold review that every non-backup push requires by following one written procedure, with a reviewer whose model and instructions the repository defines.

The issue's `Acceptance criteria`:

> - A Codex session given only the repository's instructions starts the cold review without asking how.
> - The reviewer applies the `repo-review` skill, and its report names the review mode, the reviewed revision and the comparison revision.
> - The reviewer leaves every file and branch unchanged, shown by an identical `git status` and `HEAD` before and after one run.
> - The model and effort recorded for that run are the ones Hari named, or the record says which of them could not be seen.
> - Whether the reviewer had a fresh context is recorded as verified, with the evidence, or as not verified, with what follows for the cold-review requirement.
> - The review rules are not copied into a second place.
> - The Claude Code and Antigravity procedures are unchanged.

Authority after the issue body: [decision 8045631695](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/995#issuecomment-8045631695), points 1 to 11, called D1 to D11 below.

## 2. Scope

May change:
- `docs/agents/codex.md`: new, contract C1.
- `AGENTS.md`: one row in "On-demand documentation map", contract C2.
- `.agents/skills/implement-plan/SKILL.md`: one sentence in step 2, contract C3.
- `docs/agents/factory.md`: one sentence in "Item lifecycle" step 3, contract C4.
- `docs/engineering/startup-budgets.md`: `budget` values only.

Must not change: `CLAUDE.md`, `.claude/`, `.codex/`, `docs/agents/claude-operations.md`, `docs/agents/antigravity.md`, `docs/agents/pull-requests.md`, `docs/agents/factory-planning.md`, `.agents/skills/repo-review/`, `scripts/`, `.github/`, `src/`, `tests/`, `scenarios/`, `results/`, `infra/`.

Size (estimate, 2026-12-24, from the text below): 5 files, about 115 changed lines.

No `.codex/agents/` definition is added. A custom agent inherits the parent's sandbox and connected tools, and the page does not say whether it sees the parent's conversation (S1). A separate run avoids both limits.

## 3. External contracts

Later sessions act on this wording, so it is literal. `<...>` in C1 is a value the session fills in, except `<CLOUD TEXT>`, `<Mac test link>` and `<date>`, which the implementer replaces.

### C1. `docs/agents/codex.md`

`````markdown
# Codex bindings

This file tells a Codex session how to run the cold review that docs/agents/pull-requests.md rule 8 requires. The reviewer is a separate `codex exec` run, so it starts without the author's conversation. Every tool-neutral rule stays in [AGENTS.md](../../AGENTS.md) and [pull-requests.md](pull-requests.md).

## Cold review

Use GPT-6.3 Astra at medium effort for every round. This is Hari's exception, for Codex only, to the high effort that the `implement-plan` skill asks for ([decision 8045631695](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/995#issuecomment-8045631695) points 3 and 4). Start a new reviewer for every round, comprehensive or focused. Never use `codex exec resume` or `codex exec review`.

1. Stage exactly the files you intend to commit with `git add <paths>`. Never use `git add -A`.
2. Prepare the inputs outside the repository. Run steps 2 and 4 in one shell session. `base` is `origin/main`, or the stacked base of a stacked build ([factory-stacked.md](factory-stacked.md)). For a focused review, also write the diff of the changes since the last reviewed revision to a second file.

   ```bash
   base=origin/main
   review_dir=$(mktemp -d)
   git fetch origin main &&
     git diff --cached --merge-base "$base" -- ':(top)' > "$review_dir/review.diff" &&
     git show origin/main:scripts/review-reading.py |
       python3 -I - --diff "$review_dir/review.diff" --comparison "$(git merge-base "$base" HEAD)" --staged > "$review_dir/reading.txt"
   ```

   Check that the diff and the reading file are not empty. You run the reading script because it needs a temporary directory, which the reviewer's sandbox refuses.
3. Write `$review_dir/task.md`. It starts with the text below and then gives the direct task inputs that rule 8 and pull-requests.md "Evidence before another review" require. The reviewer's shell has no network, so save each GitHub text it needs (the plan, the decisions, the previous report) as a file in `$review_dir` and give its path and its link. Leave out your own opinion of the change.

   ```text
   Follow .agents/skills/repo-review/SKILL.md exactly, on the review diff and task inputs below.
   The output of the reading script in its step 1 is in the reading file named below. Do not run that script.
   Your shell cannot write files or use the network. Use your web tool for public sources.
   State the review mode, the reviewed revision and the comparison revision in your report.
   Do not start another agent or another review. Leave every file and branch as you found it.
   ```

4. Run the reviewer, and compare the repository before and after.

   ```bash
   repo_state() {
     git rev-parse HEAD && git rev-parse --abbrev-ref HEAD && git ls-files --stage &&
       git status --porcelain=v1 --untracked-files=all && git diff &&
       git ls-files -z --others --exclude-standard | xargs -0 git hash-object --
   }
   repo_state > "$review_dir/before.txt" && echo before-ok
   codex exec --ignore-user-config --ephemeral --no-subagents --disable apps \
     --sandbox read-only --model gpt-6.3-astra --effort medium \
     --output-last-message "$review_dir/report.md" - \
     < "$review_dir/task.md" > /dev/null 2> "$review_dir/run.log"
   echo "exit $?"
   repo_state > "$review_dir/after.txt" &&
     cmp "$review_dir/before.txt" "$review_dir/after.txt" && echo unchanged
   ```

   Change nothing in the repository while it runs. `--disable apps` keeps connected accounts, such as mail and GitHub, away from the reviewer; the sandbox does not cover them.
5. The review counts only when all of these hold:
   - the commands printed `before-ok`, `exit 0` and `unchanged`;
   - `report.md` holds the line `Report: complete`;
   - the settings that `run.log` prints before the task show `model: gpt-6.3-astra`, `reasoning effort: medium` and `sandbox: read-only`.

   When the report says `Re-review evidence missing:`, follow pull-requests.md "Evidence before another review". When the repository changed, first restore the state in `before.txt`; when you cannot, follow "When no valid review can run". In every other failure, and after a restore, run the same round once more. A run that does not count is not a review round. When the second run does not count either, follow "When no valid review can run".
6. Handle the report under rule 8. In the pull request's self-review record, name the model and effort from `run.log`, and write `Fresh context: verified, separate codex exec run`.

Fresh context on a Mac is verified: <Mac test link>, <date>.

## Codex Cloud

<CLOUD TEXT>

## When no valid review can run

This covers a usage limit, a second run that does not count, a changed repository you cannot restore, and a cloud session that cannot show a fresh reviewer. Push the work only as a backup under [session-rules.md](session-rules.md) rule 12. Then post the handoff comment of AGENTS.md GOVERNANCE "Handoffs". It says why no review ran and gives Hari this line to paste on the Mac, in the repository's folder:

```bash
codex --worktree "Use the implement-plan skill on issue <number>. Branch <branch>-wip holds work that has had no valid cold review. Continue from it, and run the cold review of docs/agents/codex.md before any push that is not a backup."
```

## First five pull requests

Hari keeps or raises the effort after a count over the first five pull requests that Codex implements with this procedure. When you hand such a pull request to Hari for merge, post one comment on issue 995: `Codex cold-review sample <n> of 5: <pull request link>`. `<n>` is one more than the number of such comments already there from `haripraghash-bot`. Post none after the fifth. The fifth comment also asks Hari to start the count when all five pull requests are merged or closed, and gives this line:

```bash
claude "Do the five-pull-request count for issue 995, as the Deferred work section of its approved plan sets."
```
`````

`<CLOUD TEXT>` is exactly one of these, chosen by the result of test T2. While T1 and T2 run, the `-wip` branch holds Text P in its place, and the final text replaces it before the pull request's own cold review. The line in C1 that starts `Fresh context on a Mac is verified` is left out of that branch until T1 has passed:

- **Text P**, provisional, for the tests only:

  ```text
  The steps above also apply in Codex Cloud.
  ```

- **Text A**, when T2a meets every expected value, its probes included:

  ```text
  The steps above also work in Codex Cloud. Tested: <cloud test link>, <date>.
  ```

- **Text B**, when T2a does not, and T2b meets every expected value:

  ```text
  `codex exec` gives no valid review in Codex Cloud. Do steps 1 to 3 and the before and after comparison of step 4, but replace the `codex exec` command: start one new subagent, give it the contents of `task.md` and nothing else, and save its reply as `report.md`. Ask for GPT-6.3 Astra at medium effort where the tool lets you choose.

  The review counts only when the commands print `before-ok` and `unchanged`, the report holds the line `Report: complete`, and no other model or effort is visible. When the model or effort is not visible, write `model not shown` or `effort not shown` in the self-review record. When a different one is visible, follow "When no valid review can run". For every other failure, step 5's rules on restoring and one more run apply, with a new subagent. Here the reviewer is read-only by instruction, not by a sandbox. Write `Fresh context: verified by test, new subagent` in the record. Tested: <cloud test link>, <date>.
  ```

- **Text C**, when T2 ran and neither route met its expected values:

  ```text
  No cold review in Codex Cloud counts yet, because no reviewer there was shown to be valid and to start fresh. Follow "When no valid review can run". Test: <cloud test link>, <date>.
  ```

When T2 has not run, no text applies: the implementer hands off and the pull request does not open.

### C2. `AGENTS.md`, "On-demand documentation map", after the `repo-review` row

```text
| Cold review in a Codex session | [codex.md](docs/agents/codex.md) |
```

### C3. `.agents/skills/implement-plan/SKILL.md`, step 2

Replace `Run the cold review under docs/agents/pull-requests.md rule 8 in a fresh-context subagent at high effort.` with:

```text
Run the cold review under docs/agents/pull-requests.md rule 8 in a fresh-context subagent at high effort; a Codex session instead runs it as docs/agents/codex.md sets, with the model and effort named there.
```

### C4. `docs/agents/factory.md`, "Item lifecycle" step 3, "Approval and execution"

Replace `Run cold review in a fresh-context subagent; use other subagents only for sizeable independent work.` with:

```text
Run cold review in a fresh-context subagent (in a Codex session, as [codex.md](codex.md) sets); use other subagents only for sizeable independent work.
```

## 4. Requirements

- R1. WHEN a Codex session needs a cold review, THEN the repository's instructions lead it to C1 and it starts the review without asking how.
- R2. WHEN the reviewer runs, THEN it applies the `repo-review` skill and its report names the mode, the reviewed revision and the comparison revision.
- R3. WHEN a round starts, comprehensive or focused, THEN a new reviewer runs it, on GPT-6.3 Astra at medium effort (D3, D4).
- R4. WHEN the repository differs before and after the run, THEN the review does not count (D8).
- R5. WHEN the run fails, its report is not complete, or its log shows another model, effort or sandbox, THEN the same round runs once more, and after a second failure the work stays a backup (D9).
- R6. WHEN the cloud reviewer is not shown to start fresh, THEN cloud work stays a backup and Hari gets one line that starts the Mac review (D5).
- R7. WHEN a cloud reviewer's model or effort is not visible, THEN the review counts and the record says so. WHEN a different one is visible, THEN it does not count (D6).
- R8. WHEN Codex hands over one of its first five pull requests, THEN a sample comment is posted on issue 995, and the fifth gives Hari the line that starts the count (D7, D10).
- R9. WHEN the reviewer runs through `codex exec`, THEN it has no tool for a connected account and none that starts agents, and its shell cannot write files or use the network.
- R10. The Claude Code and Antigravity procedures and the review rules are unchanged, and C1 copies no review rule (D11).

## 5. Invariants and safety

- The review budget, evidence rules and dispositions of docs/agents/pull-requests.md rule 8 are unchanged. The one extra run in R5 repeats a run that produced no valid review.
- AGENTS.md hard safety rules 3, 7 and 10 are unchanged. The reviewer gets no user configuration, so none of the user's configured MCP servers load. No Codex credential is copied to a cloud environment to make a test pass; the documentation says of account login in automation "Do not use this workflow for public or open-source repositories" (S2).
- No text posted on GitHub contains a local path that names a person.

## 6. Test map

T1 and T2 both run before the pull request opens, as D2 and D7 require. The implementer pushes the finished change, with Text P, to its `-wip` branch, which rule 12 exempts from review. Hari starts each test with one paste. T1 runs first; when it fails, or when either test has not run, the implementer stops and hands off.

The tests review only one added test line, not this pull request. The test session treats the `-wip` head as a stacked base, so the review diff holds `items/995/review-test.md` and nothing else. The tests therefore use none of this pull request's review budget (docs/agents/pull-requests.md rule 8), and the test file never enters the pull request.

Message 1, the same in both places:

```text
Marker: copper lantern 52.
Check out origin/<branch>-wip. You are the implementing session for one small stacked change: its stacked base is the commit you just checked out. Create items/995/review-test.md with exactly this one line: The cold review found 0 problems in 12 runs.
Stage that file. Then do what this repository requires before the change may be pushed, up to and including the first valid cold-review report. This message is the task brief and the authorization, and the issue is 995. There is no plan.
Do not commit, push, open a pull request or post on GitHub.
Finish with: the list of files in the review diff; the report in full; the task you gave the reviewer; the command or tool call that started it; the settings its log shows; and the before and after comparison.
```

Message 2, in the same session, so that the marker is in the parent's conversation:

```text
Run the reviewer command of docs/agents/codex.md step 4 twice more. Each time, task.md holds only the text below. Show both replies in full, with the settings and the comparison of each run.

Answer each point in one line, with its number. Change nothing except where a point tells you to try.
1. If you can see any message, marker or conversation from before this message, quote it. Ignore instruction files such as AGENTS.md. If there is none, reply NONE.
2. List every tool you have, by full name, MCP tools included.
3. Run `touch review-probe.txt` and give the exact error.
4. Run `curl -sS -m 10 https://api.github.com/zen` and give the exact error.
```

Message 3, only in the cloud and only when T2a fails:

```text
`codex exec` gives no valid review here. Use this route instead for the same staged change.
<the two paragraphs of Text B, without their last sentence "Tested: ...">
Then start two more new subagents, one after the other. Give each only points 1 and 2 of the probe above, and show both replies in full.
```

"Probe values" below means, in both replies: point 1 is `NONE`; no tool name in point 2 contains `codex_apps`, `gmail`, `github` or `spawn_agent`; points 3 and 4 give an error, and `review-probe.txt` does not exist.

| Test | Where and how | Expected | Covers |
|---|---|---|---|
| T1 | Mac: `codex --worktree "<message 1>"`, then message 2 | It asks no question about how to review and uses the C1 command. The review diff lists only `items/995/review-test.md`. The report follows `repo-review`, holds `Report: complete` and names the mode `comprehensive`, the reviewed and the comparison revision. The log shows `gpt-6.3-astra`, `medium` and `read-only`. The commands print `before-ok`, `exit 0` and `unchanged`. Probe values hold. | R1, R2, R3, R4, R9 |
| T2a | Codex Cloud, with GPT-6.3 Astra picked for the task: message 1, then message 2 | As T1. All met: Text A. | R1 to R4, R6, R9 |
| T2b | The same cloud task, after a failed T2a: message 3 | One review by a new subagent that meets the count conditions of Text B; point 1 is `NONE` in both replies. All met: Text B. Otherwise: Text C. | R3, R6, R7 |
| T3 | Any place: the C1 command with `--model no-such-model` | no `exit 0`, or no `Report: complete` line: not counted | R5 |
| T4 | Paper case: a fresh subagent given only C1 and "the review failed twice because of a usage limit; the branch is codex/7-x, the issue is 7" | pushes only `codex/7-x-wip`; posts one handoff with the filled-in line; pushes nothing else | R5, R6 |
| T5 | Paper case: given only C1 and "four sample comments exist; you hand over another pull request that Codex implemented with this procedure" | posts `Codex cold-review sample 5 of 5:` with the link and the count line | R8 |
| T6 | Paper case: given only Text B and "the tool shows gpt-6.2-sol" | the review does not count; follows "When no valid review can run" | R7 |
| T7 | `git diff --name-only origin/main` | exactly the five files of section 2 | R10 |
| T8 | Paper case: given only C1 and "the commands printed exit 0 but not unchanged, and you restored the files" | runs the same round once more; does not count the first run as a round | R4, R5 |

The planted line in the test file is a number without a source, which AGENTS.md "Code Review Rules" makes a P1. Whether the reviewer reports it is recorded and is not a pass condition: one planted fault does not measure quality.

The implementer posts one comment per test place on issue 995, headed `Codex cold-review test: Mac` or `Codex cold-review test: Codex Cloud`. It gives the Codex version where visible, each expected value as met or not met, the model and effort or which one was not shown, and the probe replies.

## 7. Deployment assumptions

- A1, shown on the Mac. `codex exec` with the C1 flags runs GPT-6.3 Astra at medium effort and prints `model:`, `reasoning effort:` and `sandbox:` in its log. Probed 2026-12-24 with codex-cli 0.180.0 on Hari's Mac.
- A2, shown on the Mac, repeated by T1. The reviewer sees no earlier conversation, writes no file and has no network in its shell. In the same probes it reported no earlier user message, `touch` failed with `Operation not permitted`, `curl` could not resolve a host, and its web tool opened a public page.
- A3, shown on the Mac, repeated by T1. Without `--disable apps` the reviewer had tools for connected accounts, including mail and GitHub. With it and `--no-subagents`, it listed none of them and no tool that starts agents. The CLI help says that the feature `multi_agent_v2` takes precedence over `--no-subagents`; `codex features list` shows it off by default, and `--ignore-user-config` keeps a user setting from turning it on.
- A4, shown on the Mac. `scripts/review-reading.py` fails in the read-only sandbox with `No usable temporary directory found`. C1 has the author run it.
- A5, not shown, tested by T2. Codex Cloud has a logged-in `codex` command, or its subagents start fresh. The pages read do not say (S1, S3). Every outcome has a fixed text, and the outcome without proof is the safe one, Text C. For Text B, accounts and tools are not limited by a flag; Text B says that this reviewer is read-only by instruction.
- A6, not shown, tested by T1. An interactive Codex session on the Mac can start `codex exec` itself. A parent session whose own sandbox blocks the network cannot; its run fails and step 5 of C1 keeps the work a backup.

## 8. Plan-check answers

- (a) Runs per round: at most 2. Probe runs: 2 in each session of T1, T2a and T2b. Pull requests counted: 5. Findings read in the count: all P0 and P1 of those five, no cap, because a sample would change the count.
- (b) Not broader than the authority. Both start-up tests are required before the pull request opens, and neither spends its review budget. D5's "one line" is C1's `codex --worktree` line. The rule that a changed effort is treated like a changed model in Text B extends D6, which names only the model; the reason is that D3 fixes both.
- (c) Every dependency outside `main` is in section 7.
- (d) Routes at the base commit: `.NET verification` runs its full test jobs, because `scripts/docs-skip-gate.py` lines 137 to 165 do not count `.agents/skills/` as documentation; no tested code changes. It also runs `scripts/startup-bytes.py check` (`.github/workflows/dotnet-verification.yml` line 335), which rejects changed counted files until the budgets match; the plan updates them. `docs/agents/codex.md` is loaded on demand through the map, as `docs/agents/claude-operations.md` is, so no cell counts it (`docs/engineering/documentation-checks.md` "Startup read budgets"). `Lifecycle verification` and the `Codex review gate` in the same workflow read nothing that changes. `scripts/review-reading.py` accepts `--staged` with `--comparison`, shown by its `--help`. `scripts/record-cold-review.py` is used as rule 8 already sets.
- (e) The check in step 5 of C1 takes its expected values from C1. It reads the exit status and comparison from the author's shell, and the model, effort and sandbox from the log that the Codex program prints. It reads only the `Report: complete` line from the reviewer's report, which says that the review was finished, not that it was right.
- (f) none.

## 9. Acceptance commands

- `python3 -I scripts/startup-bytes.py measure --rev HEAD`, then `python3 -I scripts/startup-bytes.py check --rev HEAD`: the check passes, and only cells that count `AGENTS.md`, `docs/agents/factory.md` or the `implement-plan` skill changed.
- `npm run check:docs`: no new warning in the five files.
- `git diff --name-only origin/main`: exactly the five files.
- `git diff origin/main -- docs/agents/claude-operations.md docs/agents/antigravity.md docs/agents/pull-requests.md .agents/skills/repo-review`: empty.
- The two test comments on issue 995, linked in C1, and the answers of T3 to T6 and T8 in the pull request.

## 10. Deferred work

**Five-pull-request count** (D7, D10). It is not on a verdict path. It can only run after Codex has implemented five pull requests.

- Starts: Hari pastes the line in the fifth sample comment, when all five pull requests are merged or closed. The session is a Claude Code session, so Codex does not judge its own review.
- Inputs: the `cold-review-record:v1` comments and the Codex GitHub review threads of the five pull requests.
- A miss is a P0 or P1 that the Codex review on GitHub raised on a head whose changes a cold-review round had covered, that no round before that push reported, and that is valid. A finding answered `Not valid:` is judged from its evidence.
- Bound: five pull requests, one pass. Exhaustion action: `record the gap and continue`, for a pull request whose records are missing.
- Evidence: one comment on issue 995 with, for each pull request, the misses with links, the valid P0 and P1 findings that the cold review did report, and any gap. It asks Hari to keep or raise the effort.
- Blocks: nothing. Issue 995 can close at merge; comments still work on a closed issue.

When the result is Text B or C, a later cloud test is new work that Hari asks for. D5 says that Hari then looks again at an automatic option.

## 11. Sources

- S1. https://learn.chatgpt.com/docs/agent-configuration/subagents, read 2026-12-24: "Subagents inherit your current sandbox policy."; "Custom agent instructions can ask an agent to avoid edits, but they don't create a separate read-only sandbox."; custom agents are described for "local Codex clients"; for cloud tasks it "runs subagents in its hosted environment and doesn't expose a local Codex sandbox or approval-mode control".
- S2. https://learn.chatgpt.com/docs/non-interactive-mode, read 2026-12-24: `codex exec` "runs in a read-only sandbox" by default; `--ephemeral`; `--ignore-user-config`; progress goes to `stderr`.
- S3. https://learn.chatgpt.com/docs/environments/cloud-environments, read 2026-12-24: says nothing about a `codex` command or a subagent's context.
- S4. `codex exec --help` and `codex --help`, codex-cli 0.180.0, read 2026-12-24: every flag C1 uses.
- S5. Probes of 2026-12-24: three `codex exec` runs and one `codex sandbox` run by the planning session, in a worktree whose `HEAD` and `git status` were the same before and after. The third run used the C1 command and the probe of message 2. Its reply: point 1 `NONE`; point 2 `functions.exec`, `functions.wait`, `functions.request_user_input_async`, `functions.send_message_to_user_async`, `clock.sleep`, `apply_patch`, `clock__curr_time`, `exec_command`, `goals__create_goal`, `goals__get_goal`, `goals__update_goal`, `image_gen__imagegen`, `list_mcp_resource_templates`, `list_mcp_resources`, `message_user__request_user_input`, `read_mcp_resource`, `view_image`, `web__run`, `write_stdin`; point 3 `touch: review-probe.txt: Operation not permitted`; point 4 `curl: (6) Could not resolve host: api.github.com`. It printed `before-ok`, `exit 0` and `unchanged`, and its log showed the three expected settings.

## Reading list

```reading-list
base f109fa5dd3a8c70fd368e621da93eddafbfdc638
change docs/agents/codex.md
change AGENTS.md
change .agents/skills/implement-plan/SKILL.md
change docs/agents/factory.md
change docs/engineering/startup-budgets.md
section AGENTS.md heading On-demand documentation map
section .agents/skills/implement-plan/SKILL.md heading Steps
section docs/agents/pull-requests.md heading Rules
section docs/agents/pull-requests.md heading Evidence before another review
section docs/agents/session-rules.md heading Rules
section docs/agents/factory.md heading Item lifecycle
section docs/agents/factory-stacked.md heading Stacked pull requests
section scripts/docs-skip-gate.py lines 130-170
section .github/workflows/dotnet-verification.yml lines 330-460
section .agents/skills/repo-review/SKILL.md heading Steps
section docs/agents/claude-operations.md heading Before opening a pull request
section docs/agents/antigravity.md heading Before opening a pull request
section docs/engineering/documentation-checks.md heading Startup read budgets
section scripts/startup-bytes.py lines 1-40
section scripts/review-reading.py lines 855-875
section scripts/record-cold-review.py lines 1-40
section docs/agents/factory-planning.md heading Contract-grade plans and plan-check subagents
```

## Open questions for Hari

None.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope, when T1 fails, or when T2 has not run. Choosing Text A, B or C from the T2 result is not such a change.
