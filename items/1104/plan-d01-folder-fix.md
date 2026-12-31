Revision: 1

# Plan: let the D01 and D03 smoke run on a fresh runner (d01-folder-fix)

The first D01 and D03 smoke failed because our script wrote a file into a folder that nobody had created. This plan is one small pull request that creates the folder before a client Job starts, and adds the test that would have caught it. It names no Azure run: the approved budget already allows a second smoke once this fix has merged.

Base commit: `main` at `510076c36eb06dea1d071fef224190d100166fe0`. Every repository citation is read at that commit. Plan branch: `claude/1104-plan`.

The [d01-d03-smoke plan, revision 2](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8232923236) stays in force. This plan changes none of its contracts, requirements or run rules.

## 1. Goal and authority

The issue's `Outcome`, quoted:

> Two published results say what the three Kafka admin calls do on Event Hubs Premium and whether permission decides the answer, and whether Azure enforces 200 partitions on one processing unit and with what error.

The issue's `Acceptance criteria`, quoted and numbered by this plan:

> 1. For each of the three admin calls the result gives the client's answer and, from Azure's own listing, whether anything changed on the namespace.
> 2. The D01 result separates "not supported" from "not allowed", or says that it could not.
> 3. The D01 result does not claim an exact minimum permission unless a run shows it.
> 4. If CreateTopics works, the conditional check ran within its three limits, and the result says which limit ended it.
> 5. The D03 result shows that the namespace held exactly 200 partitions before the last attempt, and gives Azure's answer to that attempt, whether it refused or accepted.
> 6. D01 and D03 did not change each other's starting state, and the evidence shows that state before each.
> 7. The extra permission is granted only if the smoke showed that it matters, only on the temporary namespace, and only for the runs an approved plan names.
> 8. Terraform remains the way this project creates topics.
> 9. Every Azure run is named, with its cap, in an approved plan or in a decision by Hari.
> 10. Hari has approved each expected outcome before the dispatch, and each verdict after it.

This plan meets none of these criteria alone. It removes the defect that stopped the smoke, and all of them depend on that smoke. Criteria 7 to 10 stay as they are: nothing here grants a permission, creates a topic, names a run or writes an expected outcome.

Authority, in creation order:
- Parent #1099: `ready-for-agent` by `haripraghash`, 2026-12-29T14:41:05Z.
- [Approval 8234386497](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8234386497): approves the d01-d03-smoke plan and up to 2 smoke runs, adopts the three #1099 decisions, and accepts risks R1 to R4 by name until the smoke tests them. `scripts/decision-log.py` reports Hari's thumbs-up.
- [Decision 8250016643](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8250016643): records the budget of those 2 runs. The second is allowed when the first ended without two `complete` outcomes and its cause "is fixed by a merged pull request". `scripts/decision-log.py` reports Hari's thumbs-up.
- Decisions [8245182038](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8245182038), [8245743374](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8245743374) and [8250016394](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8250016394) concern review rounds of #1142 and #1157 only.

The [control session's note 8254695793](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8254695793) asks for this plan. It is evidence, not authority. Predecessors: the pull requests of #1102 (#1122, #1126, #1130), and #1142 and #1157, have merged.

## 2. What failed

Run [52947792887](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52947792887), `probe-batch-3`, `smoke`, `D01,D03`, 2026-12-31, at `9dc28e553be36c8f218b8742608e7abb8c744851`, conclusion `failure`. Read: the log of job 163976066867 (`batch`) and the run's three artifacts.

1. The runner applied the D01 C0 Job.
2. `kubectl get job` was to be saved to `<private>/probe-v2/<job>-wait.json`. `infra/scripts/lifecycle/command.py` opens that file but creates no folder, so it failed with `FileNotFoundError`. The reads for `-pods.json` and `-confirm.json` failed the same way.
3. The runner could not confirm that the pod was gone, so it set `safety_stop`. D01 and D03 ended `complete` false. Every one of the 19 gaps in the archive manifest names something that this stop prevented.

**Why only D01.** In `infra/scripts/phase/probe_v2.py`, `private_json` (line 155) creates the folder of each file it writes. The other routes write such a file, or get the folder, before their first Job:

| Route | What creates `<private>/probe-v2` |
|---|---|
| `probe-batch-2`, `smoke` | `phase.py` line 595, when the run is prepared |
| `probe-batch-2` `batch`, and A05 and A06 | `scope` (line 467), which `run_batch` calls first |
| D01 and D03 | Nothing. `run_batch` starts `NamespaceBatch` before it reaches `scope` |

**Why no test failed.** `test_probe_v2.py` creates the folder in `setUp` (line 112), and `test_namespace_batch.py` replaces the whole client Job with a fake. No test ran the two together.

**Other files or folders that only A05 or A06 create.** I looked for each thing that the skipped part of `run_batch` makes, and for its reader:

| Made only outside the D01 and D03 route | Needed by D01 or D03 |
|---|---|
| `<private>/probe-v2` | Yes. This is the defect |
| ConfigMap `<run>-v2-role-scope` and `role-scope.json` | No. Only a `judge` Job mounts it (`charts/parchwell/templates/_probe-v2.tpl` lines 250 to 260 and 284 to 299). D01 and D03 have none |
| ConfigMap `<run>-v2-access-check` | No. Only the F06 `judge` in a `batch` run mounts it |
| `probe-v2-smoke.json` | No. No script or workflow reads it |
| `<private>/namespace-batch` | Not shared. `NamespaceBatch.send` creates it itself |
| `<private>/probe-v2/raw/<job>` | Created by `collect` |

The new test T1 runs the whole route offline, so it also covers a file that this table would have missed.

## 3. Scope

One pull request, `d01-folder-fix`. Files allowed to change:
- `infra/scripts/phase/probe_v2.py`
- `infra/scripts/phase/tests/test_probe_v2.py`

Every other path must not change, in particular `.github/`, `src/`, `charts/`, `scenarios/`, `results/`, `docs/`, `infra/scripts/phase/namespace_batch.py`, `infra/scripts/lifecycle/command.py` and every `expected.yaml`.

Size: 2 files and about 80 to 110 changed lines (estimate of 2026-12-31; the trial change of section 8 had 80).

**Not a mutation input.** `c5_runtime.input_maps` at the base commit lists 446 shared and 40 target files, and none is under `infra/`. So the merge hold of [approval 8254085313](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8254085313) point 3 does not hold back this pull request, and it needs no new mutation run.

**Overlap with #1103.** The approved a06-error-totals plan changes the same two files, in other functions (`capture_shape`, `transfer`, `client_report`). Whichever merges second takes in the new `main` and keeps both changes. This fix does not wait for that pull request. If it merges before the A06 batch run, it is part of the diff that the control session reads before that run (section 8 of that plan).

## 4. External contracts

None changes. The private folder name `probe-v2` and the names of the files in it stay. No published file, JSON format, failure name, workflow input or cluster object changes.

## 5. Requirements

- **F1.** WHEN `ProbeV2.run_stage` is about to start a Job, THEN `<private>/probe-v2` exists before `helm` or `kubectl` runs. A folder created here has mode 0700, like the other private folders.
- **F2.** WHEN the folder already exists, THEN it and its files stay as they are, and the stage goes on.
- **F3.** WHEN the folder cannot be created, THEN no command runs and no Job is applied. The stage record has `outcome` `unknown` and `apply` null, and `safety_stop` is not set. This is what `run_stage` does today for any file error before the Job is applied (lines 865 to 871).
- **F4.** WHEN a stage is skipped (`safety_stop`, a skip reason or a spent deadline), THEN nothing changes: it returns before F1 applies.

One place is enough. `wait`, `collect`, `stop_uncertain` and `apply_policy` are called only from `run_stage`, after F1. `delete_policy` runs only for a policy that `run_stage` made.

F3 for D01: `NamespaceBatch` already gives `not_attempted` to a configuration whose Job was not applied, and D01 is then not `complete`.

### Standing fixture rule

This plan adds no check that rejects input. It does take the folder out of the shared `setUp`, so the same rule applies to each test that then fails. The implementer does exactly one of:
- (a) changes the fixture so it passes, keeping every assertion and the boundary the test exercises;
- (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what this plan's requirements produce.

This never permits removing a case, loosening an assertion or changing a check. The implementation notes list each change with its cause, and the cold review and Codex review check each one. Model: [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567), point 2.

Known cases, all under (a). Each creates the folder in the test itself, with a reason that holds in a real run:

| Test | Why it may create the folder |
|---|---|
| `test_scope_is_private_bound_and_created_immutably_once` | It writes `effective-scope.json`, as `phase.py` lines 595 to 599 do |
| `test_superseded_or_commit_bound_confirmation_stays_a_gap` | The same |
| `test_collection_log_limit_is_inclusive_and_truncation_reports_safe_bound_details` | It calls `collect` without `run_stage` |

No other test may create it, except T2, which puts a file in its place.

## 6. Invariants and safety rules

- No Azure role, identity, network setting, workflow or Terraform file changes.
- The folder is private: it is never uploaded, and its mode stays 0700.
- The stop after an unconfirmed pod stays as it is. It worked in the failed run.
- No expected outcome, verdict or published result is written.

## 7. Test map

All in `infra/scripts/phase/tests/test_probe_v2.py`. All values are synthetic.

**Fixture.** `setUp` creates `private`, `artifacts` and `candidates`, and no longer `private/probe-v2`.

| ID | Requirement | Test | Input | Expected | A wrong fix that it rejects |
|---|---|---|---|---|---|
| T1 | F1 | New: `test_d01_and_d03_complete_on_a_run_that_made_no_folder_before` | See below | See below | Creating the folder only in `wait`, only after `kubectl apply`, or without the mode |
| T2 | F3 | New: `test_no_job_starts_when_the_private_folder_cannot_be_made` | A file at `private/probe-v2`; `run_stage('B08', 'C0', 'action', 'loadgen', 1980, ...)` | `outcome` `unknown`, `apply` null, no command, `safety_stop` false | Creating the folder only in `run_batch`, or after a command |
| T3 | F1 | Existing, unchanged: `test_real_stage_transport_is_bounded_and_redacts_public_identity` and `test_uncertain_job_cleanup_stops_every_later_admission` | No folder at the start | Their assertions of today | Creating the folder only for D01, or only in `run_batch` |
| T4 | F2 | T1 again: its second and third Jobs find the folder with the files of the first Job | | Three complete Jobs | A creation that fails when the folder exists |
| T5 | F4 | Existing, unchanged: `test_uncertain_job_cleanup_stops_every_later_admission`, for its second stage | `safety_stop` is set | `not_attempted`, reason `safety_stop`, no further command | Dropping the early return |

**T1 in detail.** It runs the real `run_batch`, `NamespaceBatch`, `NamespaceState`, `run_stage`, `wait`, `collect` and `transfer` for `probe-batch-3`, `smoke`, `D01,D03`. Only these are faked:
- `Phase.sleep` returns at once.
- `NamespaceBatch.send` changes a synthetic namespace that starts with `document-events` 32, `document-state` 32 and `document-events-dlq` 4 partitions. It refuses a create that would pass 200 partitions with `ERROR: Forbidden({"error":{"code":"X","message":"m"}})` and exit 1.
- `Phase.run` answers `az`, `helm` and `kubectl`. When the folder of its output file is missing it writes nothing and returns 1, as `command.py` did in run 52947792887. Each D01 Job ends `Complete`, and its log has a valid registration, admin line and capture. All five repeats of that capture end with the error code -165 and origin `local`.

The test first asserts that `private/probe-v2` does not exist. Expected afterwards:
- no output file had a missing folder;
- the Jobs applied are C0, C1 and C2, in that order, and at each apply the folder exists with mode 0700;
- each of the three Job records has `outcome` `complete`, `wait` 0, `collect` 0 and `capture_complete` true;
- `d01-outcome.json` and `d03-outcome.json` each have `complete` true and `reasons` empty;
- `run_batch` returns 0.

The new tests and the two of T3 must fail on the base code with the new fixture. The pull request shows that output.

## 8. Acceptance commands

Run on Linux from the repository root, with the pinned Helm of `infra/scripts/lifecycle/install-tools.sh` on `PATH`.

- **A-1, before the fix:** `python3 -m unittest infra/scripts/phase/tests/test_probe_v2.py` with the test change and without the change of `probe_v2.py`. Evidence: exactly four tests fail, those of T1, T2 and T3.
- **A-2:** the same command with the fix. Evidence: `OK`.
- **A-3:** `python3 -m unittest discover -s infra/scripts/phase/tests -p 'test_*.py'`. Evidence: `OK`.
- **A-4:** `git diff --name-only <merge base> <head>`. Evidence: exactly the two files of section 3.

**Tried on the base commit, 2026-12-31,** with a trial change in a scratch worktree, Helm 4.3.1 and Python 3.13:

| Command | Result |
|---|---|
| A-1 | 74 tests, 4 failures: the four tests named above |
| A-2 | 74 tests, `OK` |
| A-3 | 1409 tests, `OK`, 220 s |
| A-2 with the folder created without a mode | T1 fails |
| A-2 with the folder created after `kubectl apply` | T1, T2 and one test of T3 fail |
| A-2 with the folder created only in `run_batch` | T2 and both tests of T3 fail |

The trial change is not on any branch. `kubectl` and Azure were faked, so no command of this table reached a cluster.

## 9. After the merge

This plan authorizes no run. The control session may dispatch the second smoke under decision 8250016643 and section 7 of the d01-d03-smoke plan, once this pull request has merged and the environment is free. That run is the last of the 2. Its exhaustion action is already set there: `record the gap and continue`.

## 10. Deferred work

| Item | On the verdict path | Why it may wait | Who and when | Done when |
|---|---|---|---|---|
| The second smoke | Yes | It runs from `main`, so only after the merge | The control session, under the existing budget (1 run left) | Two `complete` outcomes and an archive without gaps |
| The second plan and the other deferred work of the d01-d03-smoke plan, section 8 | Yes | It is written from the smoke's evidence | As that section says | As that section says |

## 11. Deployment assumptions

None is new. The fix concerns a folder on the runner, and T1 covers it offline. The failed log shows that `command.py` creates no folder, and the source of `command.py` (lines 60 to 67 and 124 to 127) agrees.

R1 to R4 of the d01-d03-smoke plan stay accepted by approval 8234386497 point 2, "until the smoke tests them". The first smoke tested none of them: it sent no `az rest` request and its client record was not read.

## 12. Plan-check questions

(a) **Effort that scales.** None. This plan has no run, loop or mutation measurement.

(b) **Stricter or broader than the authority.** Narrower: it reaches no acceptance criterion alone (section 1). Broader than the note's one defect only in T1, which covers the whole D01 and D03 route, as the note asks. F1 sits in `run_stage`, which every V2 item uses. For the other items the folder already exists, so nothing changes for them.

(c) **Tests that depend on something not on `main` or in the pull request.** T1's failing `Phase.run` follows the recorded log and the source of `command.py`. Its Azure refusal text is the one that `test_namespace_batch.py` already uses, and its live form is risk R1.

(d) **Routes,** at the base commit:

| Route | Evidence that it accepts the change |
|---|---|
| `Lifecycle verification` | `dotnet-verification.yml` line 451 runs `infra/scripts/tests`, whose `test_phase_bridge.py` loads the phase tests. A-3 passes with the trial change |
| `.NET verification` | No .NET, test-project or build file changes, so gates G2 to G5 have nothing to compare. `infra/scripts/` is in no class of docs/agents/factory-merge-autonomy.md, so G6 finds no admitted path |
| `Codex review gate` | Reads reviews only |
| Merge rule | `infra/scripts/` matches no pattern of the row "Required reviewers" in docs/agents/factory-implementation.md "Ruleset" |
| Second smoke: admission and budget | Unchanged by this plan. Run 52947792887 passed both with the same inputs |
| Second smoke: client Job, collection and transfer | T1, with a faked cluster |
| Second smoke: archive | `archive.py` line 2156 reads the client log from `probe-v2/raw/<job>`, where `collect` still writes it. `test_archive_inventory_integration.py` lines 661 to 701 cover a full D01 and D03 archive |

(e) **Where each check's inputs come from.** none: the plan adds no check.

(f) **Rules moved out of a startup file.** none

## 13. Sources

- Run 52947792887: `GET /repos/{owner}/{repo}/actions/runs/52947792887`, `/jobs`, `/actions/jobs/163976066867/logs`, and the artifacts 18329973390 (archive receipt), 18330462134 (candidates) and 18331060972 (pods), read 2026-12-31.
- The repository files of section 14 at the base commit.
- No Kafka, librdkafka, Confluent.Kafka or Azure behaviour is claimed, so no external documentation is cited.

## 14. Reading list

```reading-list
base 510076c36eb06dea1d071fef224190d100166fe0
change infra/scripts/phase/probe_v2.py
change infra/scripts/phase/tests/test_probe_v2.py
section infra/scripts/phase/probe_v2.py symbol private_json
section infra/scripts/phase/probe_v2.py symbol ProbeV2.scope
section infra/scripts/phase/probe_v2.py symbol ProbeV2.wait
section infra/scripts/phase/probe_v2.py symbol ProbeV2.collect
section infra/scripts/phase/probe_v2.py symbol ProbeV2.stop_uncertain
section infra/scripts/phase/probe_v2.py symbol ProbeV2.run_stage
section infra/scripts/phase/probe_v2.py symbol ProbeV2.apply_policy
section infra/scripts/phase/probe_v2.py symbol ProbeV2.delete_policy
section infra/scripts/phase/probe_v2.py lines 1188-1220
section infra/scripts/phase/tests/test_probe_v2.py lines 105-135
section infra/scripts/phase/tests/test_probe_v2.py symbol ProbeV2Tests.test_scope_is_private_bound_and_created_immutably_once
section infra/scripts/phase/tests/test_probe_v2.py symbol ProbeV2Tests.test_superseded_or_commit_bound_confirmation_stays_a_gap
section infra/scripts/phase/tests/test_probe_v2.py symbol ProbeV2Tests.test_collection_log_limit_is_inclusive_and_truncation_reports_safe_bound_details
section infra/scripts/phase/tests/test_probe_v2.py symbol ProbeV2Tests.test_real_stage_transport_is_bounded_and_redacts_public_identity
section infra/scripts/phase/tests/test_probe_v2.py symbol ProbeV2Tests.test_uncertain_job_cleanup_stops_every_later_admission
section infra/scripts/phase/tests/test_probe_v2.py symbol ProbeV2Tests.test_d01_and_d03_run_through_the_namespace_runner
section infra/scripts/phase/tests/test_namespace_batch.py lines 48-140
section infra/scripts/phase/tests/test_archive_inventory_integration.py lines 655-705
section infra/scripts/phase/namespace_batch.py symbol NamespaceBatch.send
section infra/scripts/phase/namespace_batch.py symbol NamespaceBatch.run_configuration
section infra/scripts/phase/phase.py lines 416-430
section infra/scripts/phase/phase.py lines 590-600
section infra/scripts/phase/archive.py lines 2134-2160
section infra/scripts/lifecycle/command.py lines 45-135
section infra/scripts/lifecycle/install-tools.sh lines 1-30
section infra/scripts/tests/test_phase_bridge.py lines 1-9
section charts/parchwell/templates/_probe-v2.tpl lines 235-300
section .github/workflows/dotnet-verification.yml lines 440-460
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol input_maps
section AGENTS.md heading Handoffs
section docs/agents/factory-merge-autonomy.md lines 60-75
section docs/agents/factory-implementation.md heading Ruleset
section scripts/decision-log.py lines 1-30
```

## 15. Open questions for Hari

None

## 16. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change the scope of section 3 or a requirement of section 5, when a test outside the known cases of section 5 needs another fixture or expected value, or when T1 shows a second missing file or folder that F1 does not fix.
