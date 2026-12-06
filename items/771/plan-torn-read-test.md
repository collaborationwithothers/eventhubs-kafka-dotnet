# Plan: deterministic C06 torn-read test

Issue: [#771](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/771). Pull request short name: `torn-read-test`. Revision 2.

This plan makes one unit test deterministic. The test injects three torn reads of the state file and expects the stop thread to retry past them; today a real torn read, caused by the main thread rewriting the same file, can use up the remaining retries and fail the test. The fix serializes the test's real reads and writes of the state file with a lock inside the test, so only the injected tears can fail a read, and adds one assertion that proves it. No product code changes.

Base commit: `main` at `2607b9770286927987fbbddf5085a87ea68b0888`. All line references are on that commit. The reproduction in section 8 ran on `85e5e9b55e0c50fe6fa4f4777f027441576f3df7`; `git diff --quiet 85e5e9b55e0c50fe6fa4f4777f027441576f3df7 2607b9770286927987fbbddf5085a87ea68b0888 -- infra/scripts .github/workflows` exits 0, so the code under test is identical.

Changes since Revision 1, from [plan check 7455258622](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/771#issuecomment-7455258622):
- Section 14: replaced by the literal text of blocking finding 1 (`apply in revision`).
- Sections 2, 3 and 12: the test method ends at line 1133, not 1135 (P2, line ranges). The binding limit of section 3, the first half at lines 1108 to 1121, is unchanged.
- Section 8: R2 and R3 set `SCRATCH` first (P2, `$SCRATCH`); R1 is the focused module run instead of the full suite that the required check runs (P2, R1; docs/agents/pull-requests.md "Verification gates").

None of these changes is design-changing under docs/agents/factory.md "Item lifecycle" step 1: section 14 restates the stop rule factory.md already sets and keeps every listed stop; the line correction changes no file or member allowed to change; the acceptance-command changes alter no gate, requirement, contract, policy value or verdict rule. So plan check 7455258622 stays the check of this revision.

## 1. Goal and authority

Goal: `C06SuccessorTests.test_a_torn_read_of_the_state_file_is_retried_and_an_unreadable_file_is_a_safety_stop` in `infra/scripts/phase/tests/test_consumer_repeat.py` (line 1107) passes or fails only on the behaviour it tests, so the required `Lifecycle verification` check stops failing unrelated pull requests and merge-queue runs.

Authority, in creation order (catch-up of 2026-12-06; one comment, not edited):
- The issue body (author `haripraghash-bot`, `author_association` `MEMBER`, `updated_at` 2026-12-06T09:27:02Z). Its "Ask": make the test deterministic without weakening what it proves; it must still show that a torn read is retried and that an unreadable file ends in a safety stop; no assertion loosened, deleted or skipped.
- [Decision 7455121967](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/771#issuecomment-7455121967) (2026-12-06T09:27:02Z): Hari's words "Done, yes plan the flaky test", recorded from the issue 687 control session chat. It authorizes this plan and states that the plan returns to Hari for approval.

The issue has no parent item, no split and no item plan. It has no `ready-for-agent` label event (issue events, read 2026-12-06), so this plan is reserved to Hari under docs/agents/factory.md "Control session" "Plan approval", reserved item 1. No comment names an implementing tool.

## 2. Root cause (verified in source and reproduced)

- The stop thread reads the safety stop with `safety_stop_from_thread` (`infra/scripts/phase/consumer_repeat.py` lines 246 to 255): up to `SAFETY_READ_ATTEMPTS = 20` attempts (line 76), each failure followed by `time.sleep(SAFETY_READ_RETRY_SECONDS)` (line 254); if all attempts fail it returns `(True, True)`, a safety stop.
- `safety_stop` reads `phase-status.json` through `Phase.state` (`infra/scripts/phase/phase.py` line 362), and the main thread writes it through `Phase.save_state` (line 365), which calls `write_private` (lines 244 to 248): open with `O_TRUNC`, then write. A read between the truncate and the write sees an empty or partial file and raises.
- The test patches `safety_stop` with `torn` (test lines 1112 to 1116): the first three calls from a non-main thread raise; later calls read the real file. It sets the retry sleep to 0 (line 1118). So after the three injected tears, the remaining 17 attempts run with no pause. If the main thread is descheduled between its truncate and its write, all 17 can land in that window. The thread then returns `(True, True)`, no successor is applied, and `run_repeats` returns 1. The assertion at line 1119 reports `0 != 1`, the failure signature in the issue body.
- Reproduction (section 8, R1): with the state-file write split by a 0.02 s pause, the test on the base commit failed 20 of 20 runs with `AssertionError: 0 != 1` at line 1119.

The second half of the test (lines 1124 to 1133) is deterministic: `unreadable` raises on every stop-thread call and never reads the file from that thread. It does not change.

## 3. Scope

Files this pull request may change:
- `infra/scripts/phase/tests/test_consumer_repeat.py`: only the body of `test_a_torn_read_of_the_state_file_is_retried_and_an_unreadable_file_is_a_safety_stop` (lines 1107 to 1133), and only its first half (lines 1108 to 1121), its leading comment included.

Paths that must not change: `infra/scripts/phase/consumer_repeat.py` and `infra/scripts/phase/phase.py` (no product change); every other test in `infra/scripts/phase/tests/`; `infra/scripts/tests/test_phase_bridge.py`; `.github/`; `scripts/`; `docs/`; `AGENTS.md`; `CLAUDE.md`; `results/`; `scenarios/`.

No path in scope is protected: `.github/CODEOWNERS` lists no pattern that matches `infra/scripts/`, and docs/agents/factory.md "Modes of work", last paragraph, states that `infra/scripts` is unprotected.

## 4. External contracts

None. The change is inside one test method. It changes no file format, failure name, configuration key, CLI flag, Kafka client setting or published wording. The values `SAFETY_READ_ATTEMPTS = 20` and `SAFETY_READ_RETRY_SECONDS = 0.05` stay as they are.

## 5. Requirements

1. WHEN the first half of the test runs, THEN every call the test makes to the real `safety_stop` (the saved original) from any thread, and every call to the real `Phase.save_state`, runs while holding one `threading.Lock` created inside the test, so a real read of `phase-status.json` never overlaps a write of it.
2. WHEN the first half runs, THEN exactly three stop-thread calls of the patched `safety_stop` raise `phase.Failure('torn')`, as today, and these injected failures are not taken under the lock.
3. WHEN the first half runs, THEN the test records, for each call of the patched `safety_stop` from a non-main thread, `'torn'` for an injected failure and `'read'` for a real read, in call order, and asserts that the record equals `['torn', 'torn', 'torn', 'read']`.
4. WHEN the first half runs, THEN the existing assertions stay, unchanged in value: `self.assertEqual(0, self.run_repeats(...))`, `self.assertEqual(2, self.fake.subject_applies)` and `self.assertEqual(0, failures['left'])`. The retry sleep stays patched to 0.
5. WHEN the second half runs, THEN it is unchanged: `unreadable` raises on every stop-thread call, and the three assertions `assert_no_successor_apply()`, `assert_not_attempted('consumer-successor', 'safety_stop')` and `assertTrue(self.state()['safety_stop'])` stay.
6. WHEN the stop thread's retry is broken, THEN the test fails: with `SAFETY_READ_ATTEMPTS` set to 1 or 3 it fails, and with 4 or more it passes (section 8, R3).
7. WHEN the state-file write is split by a pause (section 8, R2), THEN the test passes in every run.

Failure path: if the lock causes a deadlock or a hang, the test fails by the `Lifecycle verification` step's 600 s bound (`.github/workflows/dotnet-verification.yml` line 277). Section 8, R2 and the full-module run measured no hang.

## 6. Invariants and safety rules

- No assertion is loosened, deleted or skipped (issue body "Ask"; AGENTS.md "Code Review Rules", the P1 on loosened assertions). Requirement 3 adds one.
- The test still exercises the product retry loop and the product read: the injected tears go through `safety_stop_from_thread`, and the read that ends the loop is the real `safety_stop` reading the real file.
- Standing fixture rule (`plan-pr` skill "Plan rules" rule 2): the plan adds no check that rejects input, so no existing fixture can be rejected by a new check. If the implementer finds any other test of the module failing after this change, that is outside this plan and triggers the stop rule.

## 7. Test map

| Requirement | Test | Inputs | Expected |
|---|---|---|---|
| 1, 2, 3, 4 | `C06SuccessorTests.test_a_torn_read_of_the_state_file_is_retried_and_an_unreadable_file_is_a_safety_stop`, first half | one C06 repeat (`SLOTS = (1,)`), `failures = {'left': 3}`, retry sleep 0 | `run_repeats()` returns `0`; `subject_applies == 2`; `failures['left'] == 0`; stop-thread record `['torn', 'torn', 'torn', 'read']` |
| 5 | same test, second half | `unreadable` on every stop-thread call, retry sleep 0 | one subject apply; `consumer-successor` record `('not_attempted', 'safety_stop')`; `state()['safety_stop']` true |
| 6 | R3 probe of section 8, not committed | `SAFETY_READ_ATTEMPTS` set at run time to 1, 3, 4, 20 | fails for 1 and 3 with `AssertionError: 0 != 1`; passes for 4 and 20 |
| 7 | R2 reproduction of section 8, not committed | state-file write split by a 0.02 s pause, 20 runs | `failures 0 of 20` |

The R2 and R3 scripts are evidence for the cold review and the pull request description; agents commit no program output (docs/agents/pull-requests.md rule 8).

## 8. Acceptance commands

Run from the repository root on the pull request branch. Scripts R2 and R3 live outside the repository (the session scratchpad); their full text is below so the implementer and reviewers run the same code.

R1, the focused run of the changed module. Evidence: exit 0, `OK`. The full suite runs in the required `Lifecycle verification` check (`.github/workflows/dotnet-verification.yml` line 277), which is its gate (docs/agents/pull-requests.md "Verification gates").

```
(cd infra/scripts/phase/tests && python3 -m unittest test_consumer_repeat)
```

Before R2 and R3, set `SCRATCH` to an absolute directory outside the repository, for example `SCRATCH=$(mktemp -d)`.

R2, the widened torn-write window. Evidence: `failures 0 of 20` on the branch. On the base this planning session measured `failures 20 of 20`, each `AssertionError: 0 != 1` at line 1119 (run 2026-12-06, Python 3.13.18, 4 cores).

```
cat > "$SCRATCH/widen.py" <<'EOF'
import os, sys, time, unittest
sys.path.insert(0, sys.argv[1])
import test_consumer_repeat as t
phase = t.phase
original = phase.write_private
def slow(path, value):
    if str(path).endswith('phase-status.json'):
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        time.sleep(0.02)
        with os.fdopen(descriptor, 'w') as stream:
            stream.write(value)
    else:
        original(path, value)
phase.write_private = slow
name = 'test_a_torn_read_of_the_state_file_is_retried_and_an_unreadable_file_is_a_safety_stop'
fails = 0
for _ in range(int(sys.argv[2])):
    fails += not unittest.TextTestRunner(stream=open(os.devnull, 'w')).run(t.C06SuccessorTests(name)).wasSuccessful()
print('failures', fails, 'of', sys.argv[2])
EOF
(cd infra/scripts/phase/tests && python3 "$SCRATCH/widen.py" "$PWD" 20)
```

R3, the retry probe. Evidence: `FAILED` with `AssertionError: 0 != 1` for 1 and 3; `OK` for 4 and 20. It sets the module attribute at run time, not by editing the source, because an edit of one character within one second can leave stale bytecode in `__pycache__` (observed by this planning session on 2026-12-06).

```
cat > "$SCRATCH/probe.py" <<'EOF'
import sys, unittest
sys.path.insert(0, sys.argv[1])
import test_consumer_repeat as t
t.consumer_repeat.SAFETY_READ_ATTEMPTS = int(sys.argv[2])
name = 'test_a_torn_read_of_the_state_file_is_retried_and_an_unreadable_file_is_a_safety_stop'
unittest.TextTestRunner(stream=sys.stderr).run(t.C06SuccessorTests(name))
EOF
(cd infra/scripts/phase/tests && for a in 1 3 4 20; do echo "attempts=$a"; python3 "$SCRATCH/probe.py" "$PWD" $a 2>&1 | grep -E '^OK|^FAILED|Error:'; done)
```

A prototype of requirements 1 to 4 in this planning session (15 lines added, 2 removed in the test file, counted by `git apply --numstat`; reverted, not pushed) gave `failures 0 of 10` under R2, the R3 results above, and `Ran 101 tests ... OK` for `python3 -m unittest test_consumer_repeat`.

## 9. Plan-check questions

(a) Work that scales with a number unknown at planning time: none. R2 runs a fixed 20 times and R3 a fixed four values.

(b) Stricter than a parent plan: there is no parent plan. Against the issue body, the plan adds requirement 3, a new assertion. Reason: without it, a passing run does not show that the real reads stopped consuming retries; with it, a regression that lets real reads fail again is visible as a changed record.

(c) Tests or checks that depend on code, data or behaviour neither on `main` nor in the pull request: none. The test runs only repository code with fakes.

(d) Routes:
- Required status check `Lifecycle verification` (docs/agents/factory-implementation.md line 51): `.github/workflows/dotnet-verification.yml` lines 233 to 277 run `python3 -m unittest discover -s infra/scripts/tests -p 'test_*.py'` under a 600 s bound; `infra/scripts/tests/test_phase_bridge.py` lines 5 to 9 load every `test_*.py` under `infra/scripts/phase/tests/`, which includes `test_consumer_repeat.py`. The job asserts Python 3.12 (line 251); the change uses only `threading.Lock` and `unittest.mock.patch`, already used in this file (lines 11 and 15).
- Required status check `.NET verification` (lines 158 to 232): it runs only named test patterns under `scripts/tests` and `tests/Parchwell.Verifier.Tests/Mutation` (lines 204 to 227), none of which reads the changed file. `scripts/build-file-gate.py` and `scripts/mutation-gate-inputs.py` do not mention `infra` (`grep -l infra` returns neither).
- `Codex review gate` (lines 287 to 305): runs `scripts/codex-review-gate.py` on pull requests and merge groups; it depends on Codex's review, not on file paths.
- The merge queue: `merge_group` trigger of the same workflow, with the same jobs.

## 10. Deployment assumptions

None. The change is test-only and runs no deployed container, image, chart or runtime.

## 11. Size estimate

One file; about 15 to 20 changed lines. Estimate, basis the prototype's 17 changed lines (section 8), 2026-12-06. Size is reported, not enforced.

## 12. Sources

- `infra/scripts/phase/consumer_repeat.py` lines 76 to 77 and 246 to 255; `infra/scripts/phase/phase.py` lines 244 to 252 and 362 to 366; `infra/scripts/phase/tests/test_consumer_repeat.py` lines 1107 to 1133 and 945 to 970 (`run_repeats`); `infra/scripts/tests/test_phase_bridge.py` lines 5 to 9; `.github/workflows/dotnet-verification.yml` lines 158 to 305; docs/agents/factory-implementation.md line 51. All on `2607b9770286927987fbbddf5085a87ea68b0888`.
- External behaviour (`plan-pr` skill "Plan rules" rule 1): the plan relies on no Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour. No documentation tool was needed.

## 13. Open questions for Hari

None.

## 14. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope (docs/agents/factory.md "Item lifecycle" step 3). That includes a change that needs a file outside section 3, a change to product code, a change to `SAFETY_READ_ATTEMPTS` or `SAFETY_READ_RETRY_SECONDS`, a change to the literal record `['torn', 'torn', 'torn', 'read']` of requirement 3, and the removal or change of any assertion listed in requirements 4 and 5.
