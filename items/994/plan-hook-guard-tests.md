# Issue 994: hook-guard-tests contract-grade plan

This plan makes the required `.NET verification` check run the tests of the two hook scripts that can block an agent session. It adds two steps to one existing job, updates the test that pins that workflow's bytes, and corrects one sentence of the history file. No trigger, guard or guard test changes, and Hari merges the pull request.

Revision: r1
Base commit: `062a8ff15bd8de20424279c00c6b84e09ad15ad7` (`main`, 2026-12-23)
Plan branch: `claude/994-plan`
Pull request name: `hook-guard-tests` (one pull request, no split)
Planning model: `claude-opus-5-6` (CLAUDE.md "Model bindings", Plan drafting row)

A hook is a script that Claude Code runs before a tool call and that can refuse the call. The "model guard" below is `scripts/agent-model-guard.py`. The "mention guard" is `scripts/codex-mention-guard.py`.

## Goal and authority

Authorities, in creation order:

1. The body of [issue 994](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/994), sections `Outcome` and `Acceptance criteria`. The rest of the body is context.
2. Tool: Claude Code, [comment 7982884246](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/994#issuecomment-7982884246).
3. Item approval: `ready-for-agent` applied by `haripraghash` at 2026-12-23T06:52:02Z (event 40386871922).

`python3 scripts/decision-log.py --issue 994` prints no decision or approval comment. The body links decision 7960092119 of issue 978 as background. No decision on this issue adopts it, and its point 4 only leaves this question undecided.

Quoted from the issue body:

> ## Outcome
>
> A pull request that breaks either of the two guards, so that it crashes, refuses what it should allow or allows what its tests say it should refuse, gets a failing required check before it can merge.
>
> ## Acceptance criteria
>
> - On a pull request, a hosted check runs the tests of both guards, and its log shows how many tests ran for each.
> - A deliberate fault in either guard makes that check fail. The evidence is a recorded run or an equivalent local run of the same command.
> - The check also runs when a pull request changes only a guard script, only its test, or only the hook settings.
> - A failure of that check blocks the merge queue.
> - No existing workflow trigger is added, removed or changed.
> - No guard test is loosened, deleted or skipped.
> - The recorded statement that no workflow runs the subagent guard's test is no longer presented as current.

## Scope

Files allowed to change:

| File | Change |
|---|---|
| `.github/workflows/dotnet-verification.yml` | Two steps added to the job `dotnet-verification` (C1). Nothing else. |
| `infra/scripts/phase/tests/test_workflow.py` | In `B10AbruptWorkflowTests`, the `BASE_WORKFLOWS` value for `.github/workflows/dotnet-verification.yml` and the comment above the dictionary (C2). Nothing else. |
| `docs/agents/history.md` | The last sentence of the bullet "Agent model guard (issue #978)" (C3). Nothing else. |

Paths that must not change: `scripts/`, `.claude/`, `.codex/`, `results/`, `scenarios/`, every other workflow, and every file not in the table.

Not in scope: the six other test files that the issue lists under "Also seen". The issue states that they are "context, not part of the outcome". This plan defers nothing, so it has no `Deferred work` section.

## External contracts

### C1. The two workflow steps

Inserted in the job `dotnet-verification` (check name `.NET verification`), directly after the step `Test the cold review reading wrapper` and directly before the step `Install pinned offline tools`:

```yaml
      - name: Test the agent model guard
        run: python3 -I -m unittest discover -s scripts/tests -p test_agent_model_guard.py -v
      - name: Test the Codex mention guard
        run: python3 -I -m unittest discover -s scripts/tests -p test_codex_mention_guard.py -v
```

Neither step has an `if`, `continue-on-error` or `env` key.

### C2. The pinned workflow hash

The `BASE_WORKFLOWS` value becomes the SHA-256 of the final workflow bytes. With C1 applied to the base commit it is:

```text
e8c32e56daa93e8d3e67922849b07d54893a674ba7981a9454c0df0755a915fb
```

In the comment above the dictionary, the ending `, and the K03 mutation target of issue #946.` becomes `, and the K03 mutation target of issue #946, and the hook guard tests of issue #994.`

### C3. The history sentence

In `docs/agents/history.md`, the ending

```text
Test: `scripts/tests/test_agent_model_guard.py`; no workflow runs it.
```

becomes

```text
Test: `scripts/tests/test_agent_model_guard.py`, run in the required `.NET verification` check since issue #994.
```

## Requirements

- R1. WHEN `.NET verification` runs and no earlier step has failed, THEN it runs both commands of C1, and the log shows a `Ran <N> tests` line for each.
- R2. WHEN a guard crashes, refuses what a test says it must allow, or allows what a test says it must refuse, THEN the C1 command for that guard exits nonzero, so its step and the required check fail.
- R3. WHEN one of the two test files is missing or holds no test, THEN its C1 command exits nonzero.
- R4. WHEN a pull request changes only a guard script, only a guard test, only `.claude/settings.json`, or only documentation, THEN both steps still run.
- R5. WHEN the merge queue tests a pull request, THEN the same steps run on the `merge_group` event, and a failure stops the merge.
- R6. WHEN the workflow changes, THEN its `on:` block and its other jobs keep their exact text, and `BASE_WORKFLOWS` holds the hash of the final bytes.
- R7. WHEN the pull request merges, THEN `docs/agents/history.md` holds the C3 sentence and no text saying that no workflow runs the model guard's test.
- R8. WHEN `main` has moved and the workflow or the comment of C2 differs from the base commit, THEN the implementer applies the same insertion and the same clause to the new text, recomputes the hash by script, and records the new value and why it differs in the PR implementation notes. IF the step `Test the cold review reading wrapper` is no longer directly followed by `Install pinned offline tools`, THEN it stops and hands off.

## Invariants and safety rules

- Existing workflow triggers do not change (AGENTS.md hard safety rule 8). The job has no Azure identity, and these steps add no secret, token or network use.
- No guard script and no guard test changes. No assertion is loosened, deleted or skipped.
- Deliberate faults are made only in a scratch copy outside the repository. They are never committed or pushed.
- Standing fixture rule: if an existing test's fixture is rejected by the new steps, the implementer either (a) changes the fixture so that it passes, keeping every assertion and the boundary the test exercises, or (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what this plan's checks produce. It never removes a case, loosens an assertion or changes a check. The C2 hash is the only expected value known to change, and it is case (b): the test's purpose is to notice any edit of the workflow, and this edit is approved here.
- ASCII punctuation only in every added line.

## Test map

"Model command" and "mention command" are the two `run` values of C1. Expected values were measured on 2026-12-23 with Python 3.12.16 on Linux, in the container image `python:3.12-slim-bookworm` with no network, on copies of the base commit's files.

| Req | Test | Input | Expected |
|---|---|---|---|
| R1 | Model command | Unchanged guard | exit 0, `Ran 5 tests`, `OK` |
| R1 | Mention command | Unchanged guard | exit 0, `Ran 96 tests`, `OK` |
| R1 | Hosted log of the pull request's `.NET verification` job | Final head | Both step names, `Ran 5 tests` and `Ran 96 tests`, job success |
| R2 crash | Model command | Fault F1 in the model guard | exit 1, `Ran 5 tests`, `FAILED (failures=20)` |
| R2 crash | Mention command | Fault F1 in the mention guard | exit 1, `Ran 96 tests`, `FAILED (failures=96)` |
| R2 allows too much | Model command | Fault F2 | exit 1, `Ran 5 tests`, `FAILED (failures=12)` |
| R2 allows too much | Mention command | Fault F3 | exit 1, `Ran 96 tests`, `FAILED (failures=6)` |
| R2 refuses too much | Model command | Fault F4 | exit 1, `Ran 5 tests`, `FAILED (failures=4)` |
| R2 refuses too much | Mention command | Fault F5 | exit 1, `Ran 96 tests`, `FAILED (failures=4)` |
| R3 | Both commands | A copy whose `scripts/tests` holds no test file | exit 5, `Ran 0 tests`, `NO TESTS RAN` |
| R4 | `test_docs_skip_gate.py`, and reading the C1 steps | Final workflow | Test file passes; the steps have no `if`, and the job has `if: always()` |
| R5 | Reading the workflow and the live ruleset | Final head | `merge_group` in `on:`; `.NET verification` among the required checks |
| R6 | `test_workflow.B10AbruptWorkflowTests` | Final workflow | `OK`; before the C2 edit the same class fails on the hash |
| R6 | `git diff origin/main...HEAD -- .github/workflows/dotnet-verification.yml` | Final head | Exactly the 4 added lines of C1, no removed line |
| R7 | `git grep -n "no workflow runs it" -- docs/agents/history.md` | Final head | No output, exit 1 |

Faults, each a single replacement of text that occurs once in the guard:

| Fault | File | Replace | With |
|---|---|---|---|
| F1 | either guard | the line `import json` | that line, then the line `raise RuntimeError("fault")` |
| F2 | model guard | `if normalise(agent) == normalise(name):` | `if False:` |
| F3 | mention guard | `raise Block("codex-mention-edit")` | `return` |
| F4 | model guard | `if tool != "Agent" or model is None or not agent:` | `if tool != "Agent" or not agent:` |
| F5 | mention guard | `if count == 0:` | `if count < 0:` |

A failure count can exceed the test count because `unittest` counts each failing subtest.

## Deployment assumptions

- A1. Both test files pass on the hosted runner. Shown offline by the Linux runs in the test map, and shown again before merge by the pull request's own hosted run, because the pull request that adds the steps also runs them. The mention guard's tests put a stand-in `gh` first on `PATH`, so they need no token and no network.
- A2. The runner's `python3` is Python 3.12. This matters for R3 only: the Python 3.12 documentation gives exit code 5 for a run with no tests, and other versions were not checked. Shown by a read: the step `Install and verify pinned offline tools` asserts version 3.12 on the same `ubuntu-24.04` label (workflow line 383), and its job `Lifecycle verification` (job 158349217330) succeeded in run 51262937631 on 2026-12-23.

No assumption waits for Hari.

## Plan-check questions

- (a) No step's effort scales with a number unknown at planning time. The edits and the ten local fault and baseline runs are fixed.
- (b) Stricter or broader than the outcome: no. The hash test and the history sentence are edits that the outcome and the last criterion require. R3 is a property of the C1 command, not an added check. The plan does not test that `.claude/settings.json` points at the scripts, because the issue asks only that the check runs when that file changes.
- (c) Nothing depends on code or data that is neither on `main` nor in the pull request, except the runner facts A1 and A2.
- (d) Routes, at the base commit:
  - `.NET verification`: job at `.github/workflows/dotnet-verification.yml` lines 234 to 347, with `if: always()` at line 237. The new steps have no `if`, as with the neighbouring test steps at lines 298 to 317. The job's `timeout-minutes` is 20 (line 239); in run 51262937631 the job took 109 seconds. The two commands took about 14 seconds together in the Linux container.
  - Docs skip gate: `scripts/docs-skip-gate.py` lines 136 to 138 class only root documents and `docs/**/*.md` as documentation. So a change to `scripts/` or `.claude/settings.json` takes the full path. The new steps run on the documentation path too.
  - Tests that read this workflow's step order: `scripts/tests/test_docs_skip_gate.py` lines 251 to 310, `test_gate_route.py` lines 391 to 484, `test_azure_trigger_gate.py` lines 488 to 502, `test_check_verifier_tests.py` lines 667 to 684, `test_mutation_gate_inputs.py` lines 618 to 640, `test_run_mutation_tests.py` lines 232 to 242 and `test_codex_review_gate.py` lines 1287 to 1310. None pins the pair of steps that C1 separates. All seven files were run with C1 and C2 applied to a scratch clone on macOS. Five passed. `test_check_verifier_tests.py` (`test_t68`) and `test_mutation_gate_inputs.py` (`test_t14b`, `test_t16`) had failures, and the same tests failed on the unchanged base commit, so C1 did not cause them. Their hosted steps passed in run 51262937631.
  - `Lifecycle verification`: it reaches the hash test through `infra/scripts/tests/test_phase_bridge.py`, which loads `infra/scripts/phase/tests`. C2 updates the hash; all of `test_workflow.py` passed in the scratch clone. The whole phase suite does not pass on this macOS machine and was not compared with the base commit there, so the hosted `Lifecycle verification` job is the evidence for the rest of it. `infra/scripts/lifecycle/check-offline.sh` line 89 pins the triggers, which do not change. `actionlint` accepted the changed workflow.
  - `Codex review gate`: its job text does not change.
  - Merge queue: `GET /repos/{owner}/{repo}/rules/branches/main`, read 2026-12-23, lists `.NET verification` as a required status check and a merge queue with a maximum group size of 1. The workflow runs on `merge_group` (line 7).
- (e) The checks this plan adds are the two C1 steps. Each reads a guard script and its test file. The expected exit codes and messages are literals in the test file, not values read from the guard. A pull request can edit the test file too, but `scripts/` needs Hari's approval (docs/agents/factory-implementation.md "Ruleset"), and AGENTS.md "Code Review Rules" flags a loosened assertion as P1. The C2 hash is a literal compared with the workflow's bytes.
- (f) none. The plan deletes no rule text from a file that docs/engineering/startup-budgets.md lists.

## Acceptance commands

Run on the pull request head. Put the output of 1 to 4 in the pull request description.

1. The two C1 commands. Expected: `Ran 5 tests` and `Ran 96 tests`, both `OK`.
2. The same commands in a scratch copy with each fault F1 to F5, one at a time (F1 once per guard). Expected: exit 1 every time. The failure counts should equal the test map's; a different nonzero count is recorded, not a failure.
3. `cd infra/scripts/phase/tests && python3 -m unittest test_workflow.B10AbruptWorkflowTests` with PyYAML installed. Expected: `OK`.
4. `git diff --numstat origin/main...HEAD`. Expected on an unmoved base: `4 0` for the workflow, `2 2` for `test_workflow.py`, `1 1` for `history.md`.
5. `npm run check:docs`. Expected: no warning on a changed line.
6. After the push, the pull request's hosted run: link the `.NET verification` job, and confirm the two `Ran` lines in its log. After merge, the completion comment links the `merge_group` run.

## Size estimate

Estimate, 2026-12-23, from the scratch-clone diff: 3 files, 7 added and 3 removed lines. Not enforced.

## Sources

- Repository files at the base commit, as cited above.
- Python 3.12 documentation, `unittest`, https://docs.python.org/3.12/library/unittest.html: exit code 5 when no tests run. The same result was measured in the container above.
- GitHub REST reads on 2026-12-23: the branch rules of `main`; run 51262937631 (`merge_group`, success) with jobs 158356518275 (`.NET verification`) and 158349217330 (`Lifecycle verification`).

No Kafka, librdkafka or Event Hubs behaviour is relied on.

## Reading list

```reading-list
base 062a8ff15bd8de20424279c00c6b84e09ad15ad7
change .github/workflows/dotnet-verification.yml
change infra/scripts/phase/tests/test_workflow.py
change docs/agents/history.md
section .github/workflows/dotnet-verification.yml lines 1-34
section .github/workflows/dotnet-verification.yml lines 234-347
section .github/workflows/dotnet-verification.yml lines 378-414
section infra/scripts/phase/tests/test_workflow.py lines 862-877
section docs/agents/history.md heading CLAUDE.md amendment and tool-metadata history
section .claude/settings.json lines 80-109
section scripts/agent-model-guard.py lines 1-56
section scripts/tests/test_agent_model_guard.py lines 1-65
section scripts/codex-mention-guard.py symbol decide_write
section scripts/tests/test_codex_mention_guard.py lines 1-115
section scripts/docs-skip-gate.py lines 130-139
section scripts/tests/test_docs_skip_gate.py lines 251-310
section scripts/tests/test_gate_route.py lines 385-484
section scripts/tests/test_azure_trigger_gate.py lines 486-502
section scripts/tests/test_check_verifier_tests.py lines 667-684
section scripts/tests/test_mutation_gate_inputs.py lines 618-640
section scripts/tests/test_run_mutation_tests.py lines 232-242
section scripts/tests/test_codex_review_gate.py lines 1286-1312
section infra/scripts/tests/test_phase_bridge.py lines 1-9
section infra/scripts/lifecycle/check-offline.sh lines 80-95
section docs/agents/factory-implementation.md heading Ruleset
section AGENTS.md heading Code Review Rules
section CLAUDE.md heading Model bindings
section scripts/decision-log.py lines 1-20
section docs/engineering/startup-budgets.md lines 1-40
```

## Open questions for Hari

None.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope, and in the case R8 names.
