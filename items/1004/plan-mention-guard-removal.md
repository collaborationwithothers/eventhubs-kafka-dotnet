# Issue 1004: mention-guard-removal contract-grade plan

This plan deletes the hook script that checks GitHub posts for stray Codex mentions, together with its settings, its tests and its CI step. The written rule stays: no mention in an issue comment, and only the two review commands on a pull request. The rule text and its recorded basis change to match what was observed on 2026-12-23. Hari merges the pull request.

Revision: r2
Base commit: `f66bb9bc98d3b1e7d2a99db47b2bb874db758db2` (`main`, 2026-12-23)
Plan branch: `claude/1004-plan`
Pull request name: `mention-guard-removal` (one pull request, no split)
Planning model: `claude-opus-5-6` (CLAUDE.md "Model bindings", Plan drafting row)

A hook is a script that Claude Code or Codex CLI runs before a tool call and that can refuse the call. The "mention guard" is `scripts/codex-mention-guard.py`. A "mention" is the at-sign followed by `codex`. "Rule 10" is AGENTS.md hard safety rule 10.

## Goal and authority

Authorities, in creation order:

1. The body of [issue 1004](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1004), sections `Outcome` and `Acceptance criteria`. The rest of the body is context.
2. Tool: Claude Code, [comment 8007893319](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1004#issuecomment-8007893319).
3. Item approval: `ready-for-agent` applied by `haripraghash` at 2026-12-23T20:34:56Z (event 40483364350).

`python3 scripts/decision-log.py --issue 1004` prints no decision or approval comment.

Quoted from the issue body:

> ## Outcome
>
> Agents can post to GitHub without a mention check on their commands. The written rule on Codex mentions stays, and matches what was observed.
>
> ## Acceptance criteria
>
> - No Claude Code or Codex CLI hook checks commands for Codex mentions.
> - A GitHub post whose text comes from a file named by a variable is no longer blocked by this repository's hooks.
> - The written rule still bans mentions in issue comments and allows only the two review commands on pull requests.
> - The rule's recorded basis includes the 2026-12-23 test and its limits, and says to repeat the test if the Codex setup changes.
> - No document or hosted check refers to the removed guard as active.
> - All other hooks, and their hosted tests, still run.
> - Codex reviews are requested and recorded as before, and cold review records still handle mentions as they do today.
> - No workflow trigger changes.

**One point where the sources differ from the body's context.** The body says that OpenAI's documentation still says other mentions start a cloud chat, and cites `docs/adr/ADR-018.md`. That ADR records a reading of 2026-10-13. The page it cites, read again on 2026-12-23 at https://learn.chatgpt.com/docs/third-party/github, describes the review commands and does not say what any other mention does. C3 and C4 below follow the page as it reads now. The ADR keeps its dated text.

The [check of r1](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1004#issuecomment-8008372590) is evidence, not authority. This revision applies its one blocking and three non-blocking findings.

## Scope

Files allowed to change:

| File | Change |
|---|---|
| `scripts/codex-mention-guard.py` | Deleted. |
| `scripts/tests/test_codex_mention_guard.py` | Deleted, with the script it tests. |
| `.claude/settings.json` | The `PreToolUse` entry with matcher `^(Bash\|mcp__.*)$` is removed (C1). |
| `.codex/hooks.json` | Deleted. The guard is its only hook. |
| `.github/workflows/dotnet-verification.yml` | The step `Test the Codex mention guard` is removed (C2). |
| `infra/scripts/phase/tests/test_workflow.py` | The pinned hash of that workflow and the comment above it (C2). |
| `AGENTS.md` | Rule 10 (C3). |
| `docs/agents/history.md` | The rule 10 bullet under "Hard safety rules and identity basis" (C4). |
| `docs/agents/antigravity.md` | The paragraph under "Hooks" (C5). |
| `scripts/record-cold-review.py` | One comment line (C6). No code. |
| `docs/engineering/startup-budgets.md` | The 15 `budget` values (C7). |

Paths that must not change: `results/`, `scenarios/`, `docs/adr/`, `docs/blueprint.md`, `scripts/codex-review-gate.py`, `scripts/agent-model-guard.py`, `.claude/hooks/`, `.codex/agents/`, every other workflow, and every file not in the table.

This plan defers nothing, so it has no `Deferred work` section. The issue records that Hari did not choose a narrower guard; this plan adds no replacement check.

## External contracts

### C1. Hook settings

`.claude/settings.json` loses exactly the first entry of `hooks.PreToolUse`, the one whose command runs `scripts/codex-mention-guard.py`. The entry with matcher `Agent` and every other event stay byte for byte. `.codex/hooks.json` no longer exists.

### C2. The workflow and its pinned hash

These two lines are removed from the job `dotnet-verification` (check name `.NET verification`), and nothing else changes:

```yaml
      - name: Test the Codex mention guard
        run: python3 -I -m unittest discover -s scripts/tests -p test_codex_mention_guard.py -v
```

In `B10AbruptWorkflowTests`, the `BASE_WORKFLOWS` value for `.github/workflows/dotnet-verification.yml` becomes the SHA-256 of the final bytes. With C2 applied to the base commit it is:

```text
4cc7889c1c939a47a668ed8d011a8ff30748b885cffd4b5d1222b235b776ba6f
```

In the comment above the dictionary, the ending `, and the hook guard tests of issue #994.` becomes `, and the hook guard tests of issue #994, and the mention guard removal of issue #1004.`

### C3. Rule 10 in AGENTS.md

The whole rule becomes:

```text
10. Never write `@codex` in an issue comment. On a PR, write `@codex` only as `@codex review` or `@codex security review`. Any other mention may start a Codex cloud chat (ADR-018), though none did in a test on 2026-12-23. Review fixes are made by the session that owns the branch, whichever tool it runs. No hook checks this rule. Basis: [history.md](docs/agents/history.md#hard-safety-rules-and-identity-basis).
```

### C4. The recorded basis in history.md

The bullet that starts "- Hard safety rule 10 (" becomes this one line:

```text
- Hard safety rule 10 (`@codex` ban): from October to 29 November 2026 Codex's connector answered issue comments containing `@codex` with a request to create an environment for this repository (https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/80#issuecomment-6235975803, https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/80#issuecomment-6245200871, https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/85#issuecomment-6250013487, https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/638#issuecomment-7253017915). On 2026-10-13 OpenAI's page said that any mention other than a review command starts a cloud chat (ADR-018, S32). Read on 2026-12-23, the page describes the review commands and does not say what another mention does (https://learn.chatgpt.com/docs/third-party/github). Test on 2026-12-23: Hari posted a mention that asked for a one-word reply on a [closed issue](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/646#issuecomment-7988186487), a [merged pull request](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/998#issuecomment-7988207146) and an [open issue](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/658#issuecomment-7998517427). None had a reply or reaction after about 11 minutes, none had one when read again at 20:38 UTC that day, and Hari found no new chat in Codex. Limits: the test covers one day and Hari's account only, and why Codex stayed silent is not known. Whatever Codex does, GitHub subscribes the user account `codex` to a thread that mentions it (https://docs.github.com/en/subscriptions-and-notifications/concepts/about-notifications). Repeat the test and update this entry if the Codex setup changes, for example a cloud environment for this repository, the GitHub connection or Codex's GitHub settings. The test needs a mention that the rule bans, so Hari posts it. A hook script checked GitHub writes for this rule from [issue #646](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/646) until [issue #1004](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1004) removed it, because most of its blocks in local Claude Code sessions from 2026-12-09 to 2026-12-23 were posts whose text it could not read. No hook checks the rule now.
```

### C5. The Antigravity paragraph

In `docs/agents/antigravity.md` "Hooks":

- ``The hooks in `.claude/settings.json` and `.codex/hooks.json` do not run`` becomes ``The hooks in `.claude/settings.json` do not run``.
- `check AGENTS.md hard safety rule 10 and GOVERNANCE "Handoffs" explicitly` becomes `check AGENTS.md hard safety rule 10, which no hook checks in any tool, and GOVERNANCE "Handoffs" explicitly`.

### C6. The comment in record-cold-review.py

The line `# Matches the restricted mention the way scripts/codex-mention-guard.py does:` becomes `# Matches the mention that AGENTS.md hard safety rule 10 restricts:`. The line after it, `MENTION_RE` and all code stay as they are.

### C7. Startup budgets

Each `budget` value becomes what `python3 -I scripts/startup-bytes.py measure --rev HEAD` reports. With C3 and C5 applied to the base commit:

| Role | claude-code | codex | antigravity |
|---|---|---|---|
| planning | 87936 | 82340 | 88176 |
| plan-check | 81126 | 81278 | 80079 |
| implementation | 100427 | 94831 | 100667 |
| cold-review | 56449 | 55630 | 55630 |
| control-session | 78152 | 72556 | 78392 |

## Requirements

- R1. WHEN a Claude Code or Codex CLI session starts, and both its own checkout and the main checkout it is linked to hold the merged change, THEN no hook runs before a Bash or MCP tool call.
- R2. WHEN a session that meets the condition of R1 posts to GitHub with text from a file named by a variable, for example `gh pr comment 7 --body-file "$BODY_FILE"`, THEN no hook of this repository blocks the call.
- R3. WHEN a session reads rule 10, THEN it reads the C3 text: mentions are banned in issue comments, and only the two review commands are allowed on a pull request.
- R4. WHEN a reader follows the basis link of rule 10, THEN history.md gives the test of 2026-12-23, its limits and the instruction to repeat it (C4).
- R5. WHEN the tracked files are searched for the guard's name, THEN there is no match. The only remaining mentions of a mention guard are the C4 sentence that says it was removed and the C2 clause.
- R6. WHEN `.NET verification` runs, THEN it runs the agent model guard's tests and every other step it ran before, except the removed one.
- R7. WHEN a Claude Code session starts, stops, takes a prompt, ends or spawns an agent, THEN the same hooks run as before.
- R8. WHEN a cold review record is built, THEN it removes or refuses mentions exactly as before. WHEN a Codex review is requested, THEN the `Codex review gate` accepts the same two commands as before.
- R9. WHEN the workflow changes, THEN its `on:` block and its other steps keep their exact text, and `BASE_WORKFLOWS` holds the hash of the final bytes.
- R10. WHEN the implementer edits, THEN it saves C1 before it deletes the script. IF a tool call then fails with `can't open file` and the guard's path, THEN the session still holds the old hook setting: it restarts the session and does not work around the hook.
- R11. WHEN `main` has moved, THEN the implementer applies the same edits to the new text, recomputes the C2 hash and the C7 values by script, and records each value that differs, with the reason, in the PR implementation notes. IF the text that C1, C3, C4 or C5 replaces has itself changed on `main`, THEN it stops and hands off.
- R12. WHEN the pull request is opened, THEN its description says: "On each machine, update the main checkout first, then restart running sessions. Update the main checkout before starting a Codex CLI session in a worktree that contains this change. Until then Codex can load the old hook from the main checkout and fail on the deleted script, and a restart does not help." The completion comment repeats this text.

Why R10 and R12 exist: Python exits with code 2 when a script is missing (measured below), and Claude Code treats exit code 2 from a `PreToolUse` hook as a block. A session that kept the old setting after the script was gone would therefore have its Bash and MCP calls blocked. Claude Code's documentation says hook edits are "normally picked up automatically by the file watcher"; this plan does not rely on that. It also says that a worktree session started from the desktop app reads hooks from the main checkout, and Codex's says that a linked worktree "can read hooks from the corresponding directory in the main checkout". So editing a worktree does not by itself change the hooks of such a session.

Codex CLI needs the main checkout updated first. `.codex/hooks.json` line 10 finds the script through `git rev-parse --show-toplevel`, which is the worktree, while Codex can read that setting from an older main checkout. The setting would then name a script that the worktree no longer has. This is inferred from the file and the two pages, and was not reproduced. For a desktop worktree session, Claude Code takes both the hooks and `$CLAUDE_PROJECT_DIR` from the main checkout, so its setting and script stay together.

## Invariants and safety rules

- No workflow trigger changes (AGENTS.md hard safety rule 8). The job has no Azure identity, and no secret, token or network use is added.
- The ban in rule 10 does not get weaker. Only its stated consequence and its enforcement note change.
- AGENTS.md stays at or below 14085 bytes, the limit in `scripts/docs-rules.mjs`. With C3 it is 14044 bytes, down from 14057.
- Deleting `test_codex_mention_guard.py` deletes test assertions in the same pull request as the code they test, which AGENTS.md "Code Review Rules" lists as P1. Here the tested code is deleted too, and the issue's outcome requires that. If a reviewer raises it, the answer is `Not valid:` with a link to this plan's approval, and the pull request description lists it. No other test file loses an assertion.
- Standing fixture rule: if an existing test's fixture is rejected by a changed check, the implementer either (a) changes the fixture so that it passes, keeping every assertion and the boundary the test exercises, or (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what this plan's checks produce. It never removes a case, loosens an assertion or changes a check. The PR implementation notes list each change with the check that forces it. The C2 hash and the C7 budgets are the only expected values known to change.
- Issue comments about this work never contain the mention. The plan file, the diff and the pull request's files do.
- ASCII punctuation only in every added line.

## Test map

"Local" results were measured by the planning session on 2026-12-23, on macOS, in a scratch clone of the base commit with C1 to C7 applied, and compared with an unchanged clone.

| Req | Test | Input | Expected |
|---|---|---|---|
| R1 | Acceptance command 1 | Final `.claude/settings.json` | Prints `['Agent']` |
| R1 | `git ls-files .codex` | Final head | Exactly `.codex/agents/plan-checker.toml` |
| R2 | Before: the guard at the base commit | Hook input for `gh pr comment 7 --body-file "$BODY_FILE"` | Exit 2 with `codex-mention-unreadable`. Local: confirmed |
| R2 | After: R1's two rows | Final head | No hook matches a Bash call, so nothing can block it |
| R3 | `git grep -c -F` of the C3 line in `AGENTS.md` | Final head | `AGENTS.md:1` |
| R4 | `git grep -c -F` of the C4 line in `docs/agents/history.md` | Final head | `docs/agents/history.md:1` |
| R5 | `git grep -nIi -e 'codex-mention' -e 'codex_mention'` | Final head | No output, exit 1. Local: confirmed |
| R6 | `test_agent_model_guard.py` | Final head | `Ran 5 tests`, `OK`. Local: confirmed |
| R6 | Hosted log of the pull request's `.NET verification` job | Final head | Step `Test the agent model guard` with `Ran 5 tests`; no step `Test the Codex mention guard`; job success |
| R7 | `git diff --numstat` for `.claude/settings.json` and `.claude/hooks/` | Final head | `0 11` for the settings file; nothing for the hooks folder. Local: confirmed |
| R8 | `test_record_cold_review.py` | Final head, test file unchanged | `Ran 17 tests`, `OK`. Local: confirmed |
| R8 | `test_codex_review_gate.py`, hosted step `Test the Codex review gate` | Final head, script and test unchanged | Step passes |
| R9 | `test_workflow.B10AbruptWorkflowTests` | Final head | `Ran 6 tests`, `OK`. Local: confirmed |
| R9 | `git diff --numstat` for the workflow | Final head | `0 2`. Local: confirmed |
| C7 | `scripts/startup-bytes.py check --rev HEAD` | Final head | `startup-bytes: PASS 15 cells`. Local: confirmed |

R10 to R12 are procedure. R10's missing-script exit code was measured: `python3` on a path that does not exist prints `can't open file` and exits 2.

## Deployment assumptions

None. The plan does not depend on which checkout a tool reads its hooks from, or on when a running session reloads them. After the order in R12, neither the worktree nor the main checkout holds the hook setting, so a session started then finds no hook in either. Two things are not claimed: that a running session picks the change up without a restart, and that a Codex CLI session works in an updated worktree while the main checkout is older.

## Plan-check questions

- (a) No step's effort scales with a number unknown at planning time.
- (b) Stricter or broader than the outcome: two points, neither of which adds a check. C4 says that Hari posts the repeat test, because rule 10 bans agents from posting that mention. C3 drops the pointers to docs/blueprint.md S32 and S47, which ADR-018 cites. The C2 hash and the C7 budgets are edits that existing checks force.
- (c) No test depends on code or data that is neither on `main` nor in the pull request. The effect on a machine depends on the state of its main checkout, which R1, R2 and R12 state.
- (d) Routes, at the base commit:
  - `.NET verification`: job at `.github/workflows/dotnet-verification.yml` line 234. The removed step is at lines 320 and 321, between `Test the agent model guard` and `Install pinned offline tools`. No later step uses it.
  - Startup budgets: `scripts/startup-bytes.py` fails on a difference in either direction, so C7 is required. Run locally with C7: pass.
  - Docs skip gate: `scripts/docs-skip-gate.py` lines 136 to 138 class only root documents and `docs/**/*.md` as documentation, so this pull request takes the full path.
  - Tests that read the workflow: `test_docs_skip_gate.py` (14 tests) and `test_gate_route.py` (36 tests) pass locally with the change. `test_azure_trigger_gate.py` fails on this Mac with 96 failures both with and without the change, so the hosted step is its evidence.
  - The other readers of the workflow file were also run on both clones. `test_codex_review_gate.py` (180 tests) and `test_run_mutation_tests.py` (12 tests) pass. `test_check_verifier_tests.py` (`test_t68`), `test_mutation_gate_inputs.py` (`test_t14b`, `test_t16`) and `infra/scripts/tests/test_tools_offline.py` fail on this Mac with the same named tests on both clones, so the hosted steps are their evidence. `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py` reads the job names and steps of `mutation-qualification`, which do not change; its local run did not finish within two minutes and is not claimed.
  - `Lifecycle verification`: it loads `infra/scripts/phase/tests`, which holds the C2 hash test. `infra/scripts/lifecycle/check-offline.sh` pins the workflow's triggers at line 90, and they do not change.
  - `Codex review gate`: `scripts/codex-review-gate.py` line 44 names the two review commands and does not read the guard.
  - Merge: the ruleset's required reviewers patterns in docs/agents/factory-implementation.md "Ruleset" cover `/scripts/`, `/.*/`, `/*.md` and `/docs/`, so Hari approves the pull request.
- (e) none. The plan adds no check. The C2 hash and the C7 budgets are literals of existing checks.
- (f) none. The plan deletes two texts from AGENTS.md, which every cell reads: the pointer to the guard, which names no duty and is not restated anywhere, and the statement of what another mention does, which C3 restates in the same rule. No rule moves to another file.

## Acceptance commands

Run on the pull request head. Put the output of 1 to 5 in the pull request description or its self-review record.

1. `python3 -I -c "import json; print([g['matcher'] for g in json.load(open('.claude/settings.json'))['hooks']['PreToolUse']])"`. Expected: `['Agent']`.
2. `git ls-files .codex` and the R5 search. Expected: as in the test map.
3. `python3 -I -m unittest discover -s scripts/tests -p test_agent_model_guard.py` and the same with `test_record_cold_review.py`. Expected: `OK`.
4. `cd infra/scripts/phase/tests && python3 -m unittest test_workflow.B10AbruptWorkflowTests` with PyYAML installed. Expected: `OK`.
5. `python3 -I scripts/startup-bytes.py check --rev HEAD` after committing. Expected: `startup-bytes: PASS 15 cells`.
6. `npm run check:docs`. Expected: no warning on a changed line. The planning session did not run it.
7. After the push, the pull request's hosted run: link the `.NET verification`, `Lifecycle verification` and `Codex review gate` jobs.

## Size estimate

Estimate, 2026-12-23, from the scratch-clone diff: 11 files, 21 added and 1473 removed lines. The two deleted Python files account for 1421 of the removed lines. Not enforced.

## Sources

- Repository files at the base commit, as cited above.
- OpenAI, read 2026-12-23 with `curl`: https://learn.chatgpt.com/docs/third-party/github (review commands) and https://learn.chatgpt.com/docs/hooks (hook locations, linked worktrees, exit code 2).
- Anthropic, read 2026-12-23 with `curl`: https://code.claude.com/docs/en/hooks (exit code 2, file watcher) and https://code.claude.com/docs/en/worktrees ("What worktrees share with the main checkout").
- GitHub, read 2026-12-23 with `curl`: https://docs.github.com/en/subscriptions-and-notifications/concepts/about-notifications ("Default subscriptions").
- GitHub REST reads on 2026-12-23 at 20:38 UTC: comments 7988186487, 7988207146 and 7998517427, each with 0 reactions; the later comments on issues 646 and 658 and pull request 998, none from Codex; comments 6235975803, 6245200871, 6250013487 and 7253017915, posted by the Codex account on 2026-10-17, 2026-10-18 (two) and 2026-11-29. The last one was read after the first plan check.
- The 11-minute observation, the search for a new chat and the block counts are Hari's record in the issue body. The planning session did not repeat them.

No Kafka, librdkafka or Event Hubs behaviour is relied on.

## Reading list

```reading-list
base f66bb9bc98d3b1e7d2a99db47b2bb874db758db2
change scripts/codex-mention-guard.py
change scripts/tests/test_codex_mention_guard.py
change .claude/settings.json
change .codex/hooks.json
change .github/workflows/dotnet-verification.yml
change infra/scripts/phase/tests/test_workflow.py
change AGENTS.md
change docs/agents/history.md
change docs/agents/antigravity.md
change scripts/record-cold-review.py
change docs/engineering/startup-budgets.md
section scripts/codex-mention-guard.py lines 1-40
section scripts/tests/test_codex_mention_guard.py lines 1-20
section .claude/settings.json lines 80-109
section .codex/hooks.json lines 1-18
section .github/workflows/dotnet-verification.yml lines 1-12
section .github/workflows/dotnet-verification.yml lines 234-242
section .github/workflows/dotnet-verification.yml lines 314-331
section infra/scripts/phase/tests/test_workflow.py lines 862-877
section AGENTS.md heading Hard safety rules
section AGENTS.md heading Code Review Rules
section docs/agents/history.md heading Hard safety rules and identity basis
section docs/agents/antigravity.md heading Hooks
section scripts/record-cold-review.py lines 50-57
section scripts/record-cold-review.py symbol clean_text
section scripts/startup-bytes.py lines 1-24
section scripts/docs-skip-gate.py lines 130-139
section scripts/codex-review-gate.py lines 40-48
section scripts/docs-rules.mjs lines 1-12
section .codex/agents/plan-checker.toml lines 1-5
section docs/engineering/startup-budgets.md lines 1-9
section scripts/agent-model-guard.py lines 1-20
section scripts/tests/test_agent_model_guard.py lines 1-60
section scripts/decision-log.py lines 1-20
section scripts/tests/test_docs_skip_gate.py lines 251-310
section scripts/tests/test_gate_route.py lines 385-484
section scripts/tests/test_azure_trigger_gate.py lines 486-502
section scripts/tests/test_check_verifier_tests.py lines 667-684
section scripts/tests/test_mutation_gate_inputs.py lines 618-640
section scripts/tests/test_run_mutation_tests.py lines 232-242
section scripts/tests/test_codex_review_gate.py lines 1286-1312
section infra/scripts/tests/test_tools_offline.py lines 145-156
section tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py lines 79-92
section scripts/tests/test_record_cold_review.py lines 1-20
section infra/scripts/lifecycle/check-offline.sh lines 78-95
section docs/agents/factory-implementation.md heading Ruleset
section docs/adr/ADR-018.md lines 1-9
section docs/blueprint.md line 897
section CLAUDE.md heading Model bindings
```

## Open questions for Hari

None.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope, and in the case R11 names.
