# Chain test for issue 860

This test shows whether a session that a cloud session started can start a session itself, and how long such a chain can get. Each link starts the next one and does nothing else. It settles the assumptions D9 and D10 of `plan-control-handover.md`, except workflow dispatch, which it does not try.

Your prompt names your link number, N. The session that starts link 1 is the root and follows the steps with N = 0.

## Rules

- Change no file. Create no branch, commit, pull request, issue, comment, label or workflow run.
- This is not a control session. Do not load the `control-session` skill.
- Start at most one session, once. The test starts at most 9 sessions, so link 9 starts none.
- When a tool refuses or fails, copy its exact result and do not try another way.
- State only what a tool result shows.

## Steps

1. Read your own session with `mcp__claude-code-remote__get_session`. Report your session ID and the `lineage` value exactly.
2. When N is 9, report `cap reached` and go to step 5.
3. Load the schema of `mcp__claude-code-remote__create_session`. When you have no such tool, report `no create_session tool` and go to step 5.
4. Call it once, with these values and no others. M is N plus 1, and SHA is the commit ID in your own prompt.
   - `title`: `Chain test link M`
   - `model`: `claude-opus-5-6`
   - `source_url`: `https://github.com/collaborationwithothers/eventhubs-kafka-dotnet`
   - `prompt`: `Run git fetch origin claude/860-plan, then git show SHA:items/860/chain-test.md, and follow it as link M.`

   Report the exact result.
5. End your turn. Do not wait for the next link and do not read its log.

## How it is judged

The planning session of issue 860 reads each link's event log, from the root on.

- **D10, starting sessions:** shown when link 1 starts link 2.
- **D9:** the limit is real when a link's start is refused and the result names the chain or its depth. The depth of that link is the limit. When link 9 starts, the value 8 does not limit the chain. When a start fails for another reason, D9 stays not shown.
