# Codex bindings

This file tells a Codex session how to run the cold review that docs/agents/pull-requests.md rule 8 requires. On a Mac the reviewer is a separate `codex exec` run, so it starts without the author's conversation. Codex Cloud uses the route in "Codex Cloud". Every tool-neutral rule stays in [AGENTS.md](../../AGENTS.md) and [pull-requests.md](pull-requests.md).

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

   When your own sandbox blocks the network, ask for approval to run this command outside it before the first run.

   Change nothing in the repository while it runs. `--disable apps` keeps connected accounts, such as mail and GitHub, away from the reviewer; the sandbox does not cover them.
5. The review counts only when all of these hold:
   - the commands printed `before-ok`, `exit 0` and `unchanged`;
   - `report.md` holds the line `Report: complete`;
   - the settings that `run.log` prints before the task show `model: gpt-6.3-astra`, `reasoning effort: medium` and `sandbox: read-only`.

   When the report says `Re-review evidence missing:`, follow pull-requests.md "Evidence before another review". When the repository changed, first restore the state in `before.txt`; when you cannot, follow "When no valid review can run". In every other failure, and after a restore, run the same round once more. A run that does not count is not a review round. When the second run does not count either, follow "When no valid review can run".
6. Handle the report under rule 8. In the pull request's self-review record, name the model and effort from `run.log`, and write `Fresh context: verified, separate codex exec run`.

Fresh context on a Mac is verified: https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/995#issuecomment-8046737323, 2026-12-24.

## Codex Cloud

`codex exec` gives no valid review in Codex Cloud. Do steps 1 to 3 and the before and after comparison of step 4, but replace the `codex exec` command: start one new subagent without the parent's history (`fork_turns` set to `none`, or the tool's equivalent), give it the contents of `task.md` and nothing else, and save its reply as `report.md`. In `task.md`, replace the line about the shell with `Do not write files or use the network from your shell. Use your web tool for public sources.` Ask for GPT-6.3 Astra at medium effort where the tool lets you choose.

The review counts only when the commands print `before-ok` and `unchanged`, the report holds the line `Report: complete`, the launch call shows that the subagent started without the parent's history, and no other model or effort is visible. When the model or effort is not visible, write `model not shown` or `effort not shown` in the self-review record. When a different one is visible, follow "When no valid review can run". For every other failure, step 5's rules on restoring and one more run apply, with a new subagent. Here the reviewer is read-only by instruction, not by a sandbox, and it keeps the session's connected-account tools. The before and after comparison does not stop a write and does not find every one. Write `Fresh context: verified by test, new subagent` in the record. Tested: https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/995#issuecomment-8056642894, 2026-12-25.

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

## Plan check

Follow [Checker qualification](factory-planning.md#checker-qualification). On Mac use the [caller procedure](plan-isolation.md#caller-procedure) with the Codex role. Use the exact `codex exec` invocation in [Cold review](#cold-review) step 4 from the disposable checkout. Replace the review task with the fixed plan-check role and minimal prompt. Keep the report and launcher log outside the checkout. Verify the logged model, effort and sandbox against step 5, the exit status and the additional evidence in the caller procedure. Use a new process each time. A cold-review result cannot establish plan-check isolation.

For an ordinary check, including in Cloud, use `.codex/agents/plan-checker.toml` with the minimal prompt. This route requires Hari's approval.
