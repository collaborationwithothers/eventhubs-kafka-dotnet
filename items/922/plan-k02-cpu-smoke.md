Revision: 3

Changes since revision 2 (`7b04d40d337b19f4069b4d733e11de7bca37fe9a`, approved in [approval 7760241445](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7760241445)), for [handoff 7784833049](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7784833049):
- Adds pull request 4, `k02-readiness-fix` (sections R3.2 to R3.6). It makes the smoke read a member's record blob without the ETag race that failed trials 2 to 4 of run [49884512136](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/49884512136), and records how often each readiness condition occurred.
- Replaces the dispatches of revision 2 section 3D, which are used up, with the dispatches of R3.7.
- Adds one deferred item: the same race in the scenario repeat's record poll, for the K02 scenario plan (R3.12).
- Keeps the text of revision 2 below as the record of pull requests 925, 926 and 927, all merged. Its pull requests are not rebuilt and its sections are not changed, except that its section 3D is replaced by R3.7 and its reading list by the one at the end of this file.

This revision changes the scope, a protocol sequence (the record read and the readiness loop) and the dispatches, so it gets one fresh check (docs/agents/factory-planning.md step 1).

# k02-cpu-smoke, revision 3: the readiness read fix and the re-dispatch

The K02 CPU smoke ran twice and produced no complete evidence. The second run, 49884512136, observed trial 1 and then failed readiness in trials 2, 3 and 4, because the smoke's read of a member's record blob races the member's own appends. This revision adds one pull request that reads the record blob in a way the appends cannot break, and asks Hari to approve one more rehearsal and one more smoke dispatch on the commit that holds it.

Base commit for revision 3: `main` at `dc4cbb9bcf27b7f67f37eb8d448e2308b1b6030c` (the merge of pull request 928). Every repository citation in sections R3.1 to R3.14 is read at that commit unless another ref is named. The revision 2 record below keeps its own base, `65e59575fc87c8c83e3ec4d741399610aea98218`.

## R3.1 Goal and authority

Goal. After `k02-readiness-fix` merges, one `Rehearsal K02` run passes on a `main` commit that holds it, and one dispatch of `.github/workflows/k02-cpu-smoke.yml` on that commit produces `k02-cpu-smoke.json` with four trials, as revision 2 section 1 sets. The smoke's design, bounds and evidence are those of revision 2, with the two changes of R3.4.

What failed, from reads of this repository's records on 2026-12-16 (docs/agents/factory-planning.md "Live facts"):
- Run 49884512136, head `dc4cbb9bcf27b7f67f37eb8d448e2308b1b6030c`, concluded `failure`. Its `smoke` job (id 153728726468) ran from 2026-12-16T19:47:14Z to 20:25:31Z, 38.3 min; its `stop` job (id 153771804120) took 0.9 min and succeeded (REST `actions/runs/49884512136/jobs`; minutes computed by script).
- Its evidence artifact `k02-cpu-smoke-49884512136-1` (id 17045226767, read through REST as data): trial 1 `observed`, readiness `ready` after 6 polls and 54 s; trials 2, 3 and 4 `not_attempted`, reason `readiness_not_observed`, each with 33 polls, 295 s and `last_condition` `list_failed`.
- Its `smoke` job log (REST `actions/jobs/153728726468/logs`), counted by script. Per trial, the record `az storage blob list` commands: 7, 32, 32 and 32. The record `az storage blob download` commands, each run as `show` then `download --if-match <ETag>` by `Phase.download_blob` (`infra/scripts/phase/phase.py` lines 1541 to 1568), and how each ended:

  | Trial | Subject: ConditionNotMet / succeeded | Witness: ConditionNotMet / succeeded |
  |---|---|---|
  | 1 | 5 / 3 | 5 / 3 |
  | 2 | 26 / 5 | 26 / 4 |
  | 3 | 28 / 3 | 27 / 3 |
  | 4 | 24 / 6 | 26 / 5 |

  The log has 167 lines with `ErrorCode:ConditionNotMet`.

Cause. The member's record is an append blob that gets a new block for every row (`src/Parchwell.Enrichment/ConsumerProcessing/BlobConsumerRecordStore.cs` lines 22 to 50). A K02 member appends a resource row every 1000 ms (`scenarios/K02/scenario.yaml`, `resource_interval_ms`). Each append changes the blob's ETag, and the `show` and the `download` are two `az` processes about 0.9 s apart in the log. So the download's `--if-match` fails on most reads, `read_record` returns `download_failed`, and readiness needs one poll in which both members' reads won the race. In trial 1 a poll did; in trials 2 to 4 none did (inference from the counts above, which fit no other cause the log shows).

Why the evidence says `list_failed`. In each failed trial the log holds 32 list commands for 33 polls. The 33rd poll began after the 5 s sleep with 5 s or less left before the readiness deadline, so `Phase.run` refused its list command and returned 124 (`phase.py` lines 372 to 379, `TERMINATION_RESERVE` 5 at line 73), and `read_record` reported `list_failed` (`infra/scripts/phase/k02_cpu_smoke.py` lines 408 and 409). The real condition of the other 32 polls was `download_failed`, which the evidence does not show. This misled the first reading of the failure, so R3.4 also fixes the loop and records every condition.

Not the cause: the CPU limit. Trial 1 ran at 1500 millicores and trials 2 to 4 at 400, 200 and 100, but the race does not depend on the limit, and the same race occurred in trial 1. Whether a member under 100 millicores becomes ready within 300 s is still unknown; the re-dispatch shows it.

Authority, in creation order (catch-up of #922 on 2026-12-16: `python3 scripts/issue-context.py catchup --issue 922 --role planning`, complete, 20 comments on #922; `python3 scripts/decision-log.py --issue 922`, exit 0):
- The issue body of #922, as revision 2 section 1 states it. It reserves every dispatch not already decided, spend and every protected-path merge to Hari.
- [Decision 7747858892](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7747858892), adopting nine decisions of #911, as revision 2 section 1 states.
- [Approval 7760241445](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7760241445) of revision 2, thumbs-up reported by `scripts/decision-log.py`. It answered revision 2's open questions 1 to 7, accepted D1, D2 and D3 by name, and approved one rehearsal cap of 2 and one smoke dispatch. The smoke dispatch is used (run [49864513026](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/49864513026), failed in the ephemeral apply, [handoff 7782921197](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7782921197)).
- [Decision 7782990216](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7782990216), thumbs-up reported: one more smoke dispatch, unchanged. It is used (run 49884512136). Its exhaustion action allows no further dispatch.
- No `## Control action` on #922 carries an `Engineering choice`, `Check cap extension` or `Plan approval` line (checked by script on 2026-12-16 over its six control actions, 7760436167, 7762695504, 7764336170, 7779456564, 7780379163 and 7783019543: none carries one).

Evidence, not authority: [handoff 7784833049](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7784833049), which names three possible fixes and proposes the re-dispatch. Its reading of `list_failed` is corrected above.

Candidate selection. The three pull requests of revision 2 are merged, so no unmerged pull request of the approved plan remains. The plan's goal, the four-trial evidence, is not reached, and the handoff asks for a revision. I read that as an amendment of the approved k02-cpu-smoke plan: a fourth pull request and new dispatches, approved by Hari (docs/agents/factory.md "Item lifecycle" step 3, "Amendments also need Hari's approval"). The plan keeps its name.

Choice of fix (docs/agents/factory.md "Act or ask": an ordinary reversible choice that the evidence supports). The handoff named three:
- Read the blob's first L bytes, where L is the length `show` reported, with a range download and no `--if-match`. Chosen. An append blob's existing blocks never change ("Updating or deleting of existing blocks is not supported", S68), and the record blob is created once with `If-None-Match: *` and never replaced (`BlobConsumerRecordStore.cs` lines 31 to 34). So bytes 0 to L-1 are the same whenever they are read, and the read cannot race (inference from S68 and the code). Each append is one whole row ending in a newline (lines 24 and 43 to 48), so L ends on a row boundary (inference: a committed length is a sum of committed blocks, S69 Append Block).
- Retry `show` and `download` within a poll. Rejected. On the counts above about 16 % of downloads succeeded, so a retry only makes success more likely, at about 1.7 s per attempt (estimate from the log's timestamps, 2026-12-16), and the final read of a member that has not ended has the same problem.
- Read readiness from a blob that does not change, or stop resource rows before readiness. Rejected. Readiness needs the `partition_event` rows, which only the record blob holds, and stopping resource rows changes the member contract of ADR-022 Amendment 3 "Resource rows".

Approval route. Revision 3 names a run of a workflow whose job uses the `parchwell-scenarios` environment, so it is reserved to Hari (docs/agents/factory-control.md "Plan approval", reserved items 4 and 6), and its `## Approval` needs his thumbs-up (docs/agents/factory.md "Item lifecycle" step 3). Pull request 4 changes no protected path (R3.2).

## R3.1a Plan template

```
Item: K02 CPU limits: CPU smoke (diagnostic, before the K02 scenario plan), revision 3
Hypothesis: none decided; as revision 2 section 1a. Recorded only.
Decision rules: recorded only; the evidence decides no validity and no verdict.
Configurations: as revision 2 section 1a: scenario K02, configuration C0; subject CPU limits 1500, 400, 200 and 100 millicores in trials 1 to 4.
Fault injected: none.
Measures: the evidence file of revision 2 section 3B.4, with the readiness key of R3.4.2.
Repeats: 4 trials in one dispatch, one per limit, as revision 2.
Repeat timeline: revision 2 section 3B.3, "Timeline", unchanged; R3.4.2 changes only which poll is the last (R3.10 (f)).
Harness changes needed: the record blob read and the readiness loop of the smoke module, and one emulator command form of the rehearsal runner (R3.4).
Enforced checks: none added. The read's length and size checks of R3.4.1 replace Phase.download_blob's for record blobs and keep its bounds.
Expected outcome file: none; the smoke is not scientific (revision 2 section 3B.7).
```

## R3.2 Scope: pull request 4, `k02-readiness-fix`

Built after this revision is approved. One pull request.

Files allowed to change:
1. `infra/scripts/phase/k02_cpu_smoke.py`: the record blob read of `Smoke.read_record` (R3.4.1), `Smoke.await_readiness` (R3.4.2), the readiness shape in `TRIAL_SHAPE` and in the blank trial, and the module docstring.
2. `infra/scripts/phase/rehearsal.py`: `Emulator.blob` (the method at lines 514 to 548) and its docstring only (R3.4.3).
3. `infra/scripts/phase/tests/test_k02_cpu_smoke.py` and `infra/scripts/phase/tests/test_rehearsal.py`: the tests of R3.8, and existing assertions only as R3.6's fixture rule allows.
4. `docs/operations/k02-cpu-smoke.md` and `docs/operations/rehearsal.md` (R3.4.4).

Paths that must not change: `infra/scripts/phase/phase.py` (including `Phase.download_blob` and `Phase.run`), `c06_static_smoke.py`, `c14_fencing_smoke.py`, `c18_stop_smoke.py`, `consumer_repeat.py`, `b10_abrupt.py`, every other module under `infra/scripts/`, `.github/workflows/`, `src/`, `charts/`, `scenarios/`, `results/`, `tests/` outside `infra/scripts/phase/tests/`, `docs/adr/`, `docs/blueprint.md`, `AGENTS.md`, `CLAUDE.md`. None of the four allowed paths is protected: `infra/scripts` is unprotected and `docs/operations/` is outside the protected `docs/` pattern (docs/agents/factory.md "Modes of work", line 45).

## R3.3 External contracts

The evidence file key of R3.4.2 and the emulator command form of R3.4.3. The command lines of R3.4.1 are pinned because the emulator must answer them. Everything else in revision 2 section 3 stands.

## R3.4 Changes

### R3.4.1 The record blob read

In `k02_cpu_smoke.py`, `Smoke.read_record` reads each record blob (the names matching `c06.RECORD_BLOB`) through a new read in the module, not through `self.p.download_blob`. For a blob `<name>`, with `<account>` from `self.p.blob_host()` as today:
1. Run, through `self.p.run` with 60 s, `output` a file under `self.p.private` and `maximum` `MIB`:
   `az storage blob show --account-name <account> --container-name consumer-record --name <name> --auth-mode login --query properties --only-show-errors -o json`
   (the arguments of `Phase.download_blob`'s `show`, `phase.py` lines 1548 and 1549).
2. Parse the output with `strict_json`. Let L be `contentLength`. The read fails when the command exits non-zero, the output is not a JSON object, or L is not an `int` with 0 <= L <= `c06.RECORD_BLOB_MAXIMUM`. The `etag` is not read.
3. WHEN L is 0, THEN the content is the empty bytes and no download command runs.
4. WHEN L > 0, THEN run, through `self.p.run` with 60 s:
   `az storage blob download --account-name <account> --container-name consumer-record --name <name> --file <partial> --auth-mode login --start-range 0 --end-range <L-1> --overwrite false --only-show-errors -o none`
   where `<partial>` is a path under `self.p.private` that does not exist when the command runs. The read fails when the command exits non-zero or the file's size is not exactly L. Otherwise the content is the file's bytes.
5. The partial file is removed on every path out of the read. The read never raises; any `OSError`, `ValueError`, `KeyError`, `TypeError`, `UnicodeError` or `Failure` is a failed read, as in `Phase.download_blob` (lines 1564 and 1565).

A failed read gives the member `download_failed`, as today. A successful read is parsed by `parse_rows` as today; the rows of a read are those of the first L bytes. Both commands go through `self.p.run`, so they keep honouring `self.p.command_deadline`, which `await_readiness` and `final_read` set.

`Smoke.read_object` (registration.json) keeps `self.p.download_blob`: that blob is uploaded once with `If-None-Match: *` and never changes (`BlobConsumerRecordStore.cs` lines 61 to 69), so its ETag cannot move.

### R3.4.2 The readiness loop and its record

`Smoke.await_readiness`:
- Before every poll except the first, the loop ends without polling WHEN `started + READINESS_CAP_SECONDS - self.monotonic()` is at most `c06.TERMINATION_RESERVE`. The first poll always runs; the existing check after a poll stays. So no poll starts whose list command `Phase.run` would refuse for the deadline.
- The readiness record gains the key `condition_counts`: an object with exactly the keys `ready`, `list_failed`, `download_failed`, `row_invalid`, `member_count`, `not_assigned`, `overlap` and `coverage`, each the number of polls whose condition was that value. All eight start at 0. After the loop, the sum of the eight values equals `polls`.
- `outcome`, `polls`, `elapsed_seconds` and `last_condition` keep their meaning and rules.

In `k02-cpu-smoke.json` (revision 2 section 3B.4), a trial's `readiness` is then an object with exactly the keys `outcome`, `polls`, `elapsed_seconds`, `last_condition` and `condition_counts`, or null when step 2 did not run, as today. `TRIAL_SHAPE` and the blank trial gain the key, so `collect` writes and checks it. `schema_version` stays 1: the smoke file has no reader but the K02 scenario planner (revision 2 section 12), and the bounds are unchanged.

The eight keys are the conditions that `c06.Smoke.readiness_condition` (`c06_static_smoke.py` lines 625 to 645) and K02's `read_record` can return. WHEN a poll returns any other value, THEN the readiness record counts nothing for it and `collect` fails its shape check (inference: no such value exists at the base commit; the test of F6 shows the eight).

### R3.4.3 The rehearsal emulator

`Emulator.blob` in `rehearsal.py` answers one more form of `az storage blob download`: the option set exactly `--account-name`, `--container-name`, `--name`, `--file`, `--auth-mode`, `--start-range`, `--end-range`, `--overwrite`, `--only-show-errors` and `-o`. WHEN `--start-range` and `--end-range` are decimal integers s and e with 0 <= s <= e < the stored file's size, THEN it writes bytes s to e of the stored file, both inclusive (S70), to `--file` and returns exit 0. WHEN the file does not exist or the range is not so, THEN it returns exit 1 and writes nothing. The existing `--if-match` form and the `list` and `show` forms are unchanged. A command that holds both `--if-match` and a range option matches no form and stays unsupported. The docstring names the four forms.

What the rehearsal shows for this fix. It runs the smoke's new read against the emulator's file store, where a member's host appends to the stored record file while the smoke reads it, so it exercises the two commands and the emulator form end to end. It cannot show Azure Storage's behaviour for a range read of an append blob; that rests on S68 to S70.

### R3.4.4 Documentation

- `docs/operations/k02-cpu-smoke.md`: the plan reference of its opening paragraph names revision 3 and this file's commit; "Trials and bounds" step 2 states the loop's new end rule; "Evidence file" adds `condition_counts` to the readiness keys; one new paragraph (under "Trials and bounds" or a new heading "Record read", the implementer's choice) states the read of R3.4.1, why it cannot race (the appended rows of an append blob never change, S68), and that `registration.json` keeps the ETag read.
- `docs/operations/rehearsal.md`: the emulation row `` `az storage blob list`, `show`, `download` `` becomes `` `az storage blob list`, `show`, `download` (with `--if-match`, or with an inclusive `--start-range` and `--end-range`) ``, with the same emulation text.

## R3.5 Requirements

- R4-1. WHEN `read_record` reads a record blob whose `show` reports length L > 0, THEN it issues exactly the download command of R3.4.1 step 4, with `--end-range` L-1 and no `--if-match`, and keeps the first L bytes.
- R4-2. WHEN the blob grows between the `show` and the `download`, THEN the read still succeeds and holds exactly the rows of the first L bytes.
- R4-3. WHEN L is 0, THEN no download command runs and the member has no rows and no failure from that blob.
- R4-4. WHEN `show` fails or reports a length that is not an int within 0 to `c06.RECORD_BLOB_MAXIMUM`, or the download fails or writes a file whose size is not L, THEN the member's failure is `download_failed`, no exception escapes, and no partial file remains.
- R4-5. WHEN `read_object` reads `registration.json`, THEN it still uses `Phase.download_blob` with `--if-match`.
- R4-6. WHEN fewer than or exactly `c06.TERMINATION_RESERVE` seconds remain before the readiness deadline before a poll other than the first, THEN no poll runs; WHEN readiness is never reached, THEN every poll's list command is issued, and `last_condition` is the condition of the last issued poll.
- R4-7. WHEN the readiness loop ends, THEN `condition_counts` holds exactly the eight keys, and each holds the number of polls with that condition, summing to `polls`.
- R4-8. WHEN the emulator gets the range form, THEN it answers as R3.4.3 sets; its other forms answer as today.

## R3.6 Invariants and safety rules

- No pull request dispatches a workflow, applies or destroys infrastructure, or holds Azure credentials (AGENTS.md hard safety rules 2 and 3).
- No identity, network, role or private endpoint changes. The range read uses the same identity and the same `az storage blob` commands as today, with a range in place of a precondition.
- Every other module's blob reads, including `Phase.download_blob` and the scenario repeat's record poll, are unchanged.
- No expected outcome, verdict or file under `results/` changes (AGENTS.md "Verdict integrity").
- Standing fixture rule. When an existing test's fixture is rejected by a check this revision adds or tightens (the shape check of the readiness object, the end rule of the loop, the emulator's form matching), the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the checks of this revision produce. An assertion that compares a whole readiness object or its key list gains `condition_counts` with exactly the counts this revision's rule gives for that fixture, and nothing else in it changes. The rule never permits removing a case, loosening an assertion or changing a check. The pull request's implementation notes list each such change with the check that forces it; the cold review and Codex review check each listed change ([#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2). Two existing assertions were checked against this revision at the base commit: `test_s4_readiness_that_never_comes_is_reported_after_300_seconds_with_no_load` (`test_k02_cpu_smoke.py` lines 439 to 448) asserts `polls >= 59` and 295 to 300 s; with polls that take no fake time, the new end rule gives polls at 0, 5, ..., 290 s, that is 59 polls, and an elapsed time of 295 s, so it holds unchanged. The exact readiness dictionary at line 530 gains `condition_counts`.

## R3.7 The dispatches

After `k02-readiness-fix` merges, and only once a `## Approval` of revision 3 with Hari's thumbs-up exists (Q8). These replace revision 2 section 3D, whose dispatches and the one of decision 7782990216 are used.
1. The control session of #911 dispatches `scenario-rehearsal.yml` on `main` with `scenario` `K02`, on a commit that holds the merge of `k02-readiness-fix`. Cap: 2 rehearsal dispatches under revision 3. A second only after the first concluded other than `success`, or after `main` moved past the first's commit before step 2 dispatched the smoke. It uses no Azure resource (docs/operations/rehearsal.md). Exhaustion action: no third rehearsal dispatch; the control session hands off to Hari with every run link (AGENTS.md GOVERNANCE "Handoffs").
2. Once a rehearsal concluded `success`, it dispatches `k02-cpu-smoke.yml` on `main` at that rehearsal's commit with `confirm_cpu_smoke` `true`, and records the dispatch in a `## Control action` comment with the run link (AGENTS.md hard safety rule 8). Cap: 1 dispatch. Exhaustion action: a failed or incomplete run gets no second dispatch; the control session hands off to Hari with the links of runs 49864513026, 49884512136 and this run, and the evidence file if any.
3. The evidence artifact is downloaded before it expires and its path recorded in the handoff that starts the K02 scenario plan (revision 2 section 12).

Environment time: about 1 hour. Estimate dated 2026-12-16. Basis: run 49884512136's `smoke` job took 38.3 min, of which 14.1 min passed before trial 1's first apply (19:47:14Z to 20:01:17Z) and trial 1 took 6.4 min from its first apply to trial 2's (20:01:17Z to 20:07:45Z, from the log, computed by script); four observed trials at about 6.5 to 10 min each, plus setup and destroy, give 45 to 65 min. The revision 2 estimate of 1 to 1.5 hours (2026-12-15) bounds it from above. Worst case bounded by the job's 360 min.

Trial 1 of run 49884512136 may be cited by the K02 scenario planner as evidence from a failed run, labelled as such. The smoke still needs all four trials from one run.

## R3.8 Test map

Literal values are the plan's; test names and placement within the allowed test files are the implementer's. Tests use the fake phase and clock of `test_k02_cpu_smoke.py` and the emulator tests of `test_rehearsal.py`.

- F1 (R4-1). A record blob of 3 rows, 180 bytes in all: the fake `show` returns `{"contentLength": 180, "etag": "e1"}`; the recorded download command equals the R3.4.1 step 4 line with `--end-range 179`, and no recorded command holds `--if-match` for that blob.
- F2 (R4-2). The race. The fake store holds 2 rows (120 bytes) at `show`; between `show` and `download` the fake appends a third row (the blob becomes 180 bytes, and the fake's ETag changes from `e1` to `e2`); the fake download honours the range. Result: failure None, the member holds exactly the 2 rows of the first 120 bytes. The same case with the old read (`Phase.download_blob`, whose `--if-match e1` the fake rejects after the append) gives `download_failed`, shown by calling `Phase.download_blob` directly in the test, so the test fails without the fix.
- F3 (R4-3). `show` returns `contentLength` 0: no download command is recorded, failure None, the member's four row lists are empty.
- F4 (R4-4). Each of these gives `download_failed`, no exception, and no file under `private` whose name ends `.partial` (or the implementer's partial name) after the read: `show` exits 1; `show` returns `contentLength` `"180"`; `show` returns `contentLength` `c06.RECORD_BLOB_MAXIMUM + 1`; `show` returns -1; download exits 1; download writes 179 bytes for L 180.
- F5 (R4-5). A full observed trial: the download recorded for `registration.json` holds `--if-match`, and those for `record/000000.jsonl` hold `--start-range 0`.
- F6 (R4-6, R4-7). Readiness never reached, every poll taking 0 fake s: polls at fake times 0, 5, ..., 290 s, so 59 polls, 59 list commands recorded for the trial's prefix, `elapsed_seconds` 295, and `condition_counts` with `member_count` 59 and the other seven 0 when the fake lists no member. A second case where each poll takes 4 fake s (the fake clock advances 4 s in each list command): no list command is recorded at a fake time with 5 s or less left before the deadline, `last_condition` is never `list_failed` when no list command failed, and the sum of `condition_counts` equals `polls`. A third case with conditions in order `download_failed`, `download_failed`, `not_assigned`, `ready`: `condition_counts` `{"ready": 1, "list_failed": 0, "download_failed": 2, "row_invalid": 0, "member_count": 0, "not_assigned": 1, "overlap": 0, "coverage": 0}`, `polls` 4.
- F7 (R4-7). The written evidence file of a full observed trial has readiness keys exactly `condition_counts`, `elapsed_seconds`, `last_condition`, `outcome`, `polls`; a trial whose step 2 did not run has readiness null.
- F8 (R4-8). `test_rehearsal.py`: with a stored file of 10 bytes `0123456789`, the range form with 0 and 9 writes all 10 bytes and exits 0; 2 and 4 writes `234`; 0 and 10 exits 1 and writes nothing; 5 and 4 exits 1; `-1` and 3 exits 1; `a` and 3 exits 1; a missing blob exits 1; a form with both `--if-match` and `--start-range` returns the unsupported result; the existing `--if-match` form with a matching ETag still copies the file.
- F9 (rehearsal end to end). `test_rehearsal.py`'s existing K02 rehearsal case keeps passing; R2-9's test (revision 2 S9) is unchanged.

## R3.9 Deployment assumptions

Revision 2's D1, D2 and D3 stand as accepted by name in approval 7760241445. Trial 1 of run 49884512136 is consistent with D1 (`cgroup_v2` true, `cpu.max` `150000 100000` on the subject; handoff 7784833049, from the artifact).

No new assumption about the deployed container, image or runtime. Two facts the fix relies on, with how each is shown:
- Azure Storage keeps an append blob's existing bytes and returns the requested inclusive range: documentation, S68 to S70, read 2026-12-16 with WebFetch; not observed on our account. The re-dispatch shows it: a range read that returned other bytes would fail `parse_rows` or the size check, which `condition_counts` and `record_read` record.
- The runner's Azure CLI accepts `--start-range` and `--end-range` on `az storage blob download`: the `smoke` job log of run 49884512136 (job 153728726468, 2026-12-16) shows `az version` reporting `"azure-cli": "2.93.0"` on runner image `ubuntu-26.04` version 20261129.15.1, and S70 documents both options for the current CLI. That a CLI of version 2.93.0 holds them is inference from S70 being the `latest` page; the emulator test cannot show it. If it does not hold, every record read fails as `download_failed` and the run stops at readiness, as run 49884512136 did, at the cost of about 40 min of environment time (estimate, from that run).

## R3.10 Plan-check answers

(a) Effort that scales with an unknown number. Polls per trial: at most 60, bounded by the 300 s cap and the 5 s sleep. Commands per poll: one list and at most two per record blob per member (`show`, `download`); the blobs per member are bounded by `c06.LIST_LIMIT` 1000 and in practice 1 (about 360 rows per member, far below 40000 rows per blob). Rehearsal dispatches: cap 2; smoke dispatches: cap 1, each with an exhaustion action (R3.7). Tests: fixed.

(b) Stricter than the parent. The approved revision 2 sets the readiness rule; R3.4.2 only stops a poll that could not run and adds a count. The range read is not stricter than `Phase.download_blob`: it keeps its length bounds and size check and drops only the ETag precondition, whose purpose the range over immutable bytes serves (S68).

(c) Dependencies neither on `main` nor in the pull request: Azure Storage's range read of an append blob (S68 to S70, documentation) and the runner CLI's range options (R3.9, read from the run log). Neither is settled by the repository's source; both are stated in R3.9 with their evidence, and neither is an assumption about the deployed container, image or chart.

(d) Routes, at `dc4cbb9bcf27b7f67f37eb8d448e2308b1b6030c`:
- `.NET verification`, the Python suites: `.github/workflows/dotnet-verification.yml` line 408 runs `unittest discover -s infra/scripts/tests -p 'test_*.py'`, and `infra/scripts/tests/test_phase_bridge.py` (line 9) discovers the phase suite, so `test_k02_cpu_smoke.py` and `test_rehearsal.py` run there. It accepts the change when those tests pass. No `src/`, `*.csproj` or chart file changes, so the .NET tests, the build-file gate and the mutation qualification see no input change (`scripts/build-file-gate.py` reads build files; `c5_runtime.py` hashes `src/` inputs).
- `Docs skip gate` (`scope-gate`): the pull request changes Python files, so it is not docs-only and the full check runs.
- `Lifecycle verification` / `infra/scripts/lifecycle/check-offline.sh`: no workflow or list it pins changes.
- The rehearsal gate: `phase.py` `require_rehearsal` and `REHEARSAL_GATED` already hold K02 (pull request 927); `scenario-rehearsal.yml` already offers K02. The `Rehearsal K02` run of R3.7 step 1 runs the new read through the emulator form of R3.4.3; without that form the emulator returns exit 97 and the rehearsal ends `rehearsal_command_unsupported` (docs/operations/rehearsal.md "The runner"), which is why the form is in scope.
- The K02 CPU smoke workflow (`.github/workflows/k02-cpu-smoke.yml`): runs `phase.sh run-k02-cpu-smoke`, which loads `k02_cpu_smoke.py` from the dispatched commit; unchanged.
- Later step: the K02 scenario plan, which reads the evidence (revision 2 section 12, and R3.12).

(e) Inputs of each check this revision defines.
- The read's length check: L comes from `show`, the blob's own properties, and is checked against `c06.RECORD_BLOB_MAXIMUM`, a module constant, and against 0. The size check compares the downloaded file with L. Taking L from the blob is the point of the read: the check judges whether the download returned the L bytes asked for, and any L within the bound selects the same rule. A wrong L can only shorten or lengthen the read to a row boundary that `parse_rows` then judges (F2, F4).
- The readiness shape check: its keys are the constant `TRIAL_SHAPE`, not read from the data.
- The emulator's range form: its rule is fixed in code; s and e come from the command, the size from the stored file, which is the thing read, not judged.

(f) Repeat timeline. Revision 2 section 3B.3's bounds are unchanged. The new end rule only drops a last poll that `Phase.run` would refuse; the readiness cap, poll interval and every bound are the same, so `TRIAL_WORST_CASE_SECONDS` 4410 and `RUN_BUDGET_SECONDS` 16200 stand.

## R3.11 Sources

Read with WebFetch through a fetch subagent on 2026-12-16; its quotes were checked against the headings it named. No Context7 tool is available in this session.
- S68: Azure Storage REST, [Understanding block blobs, append blobs, and page blobs](https://learn.microsoft.com/en-us/rest/api/storageservices/understanding-block-blobs--append-blobs--and-page-blobs), "About append blobs": "When you modify an append blob, blocks are added to the end of the blob only, via the Append Block operation. Updating or deleting of existing blocks is not supported."
- S69: Azure Storage REST, [Append Block](https://learn.microsoft.com/en-us/rest/api/storageservices/append-block): "The `Append Block` operation commits a new block of data to the end of an existing append blob."; "Remarks": "The block of data is immediately available after the call succeeds on the server." [Get Blob Properties](https://learn.microsoft.com/en-us/rest/api/storageservices/get-blob-properties), "Response headers": `Content-Length` "The size of the blob in bytes"; `ETag` "contains a value that you can use to perform operations conditionally". [Get Blob](https://learn.microsoft.com/en-us/rest/api/storageservices/get-blob), "Request headers": `x-ms-range` "Return the bytes of the blob only in the specified range"; a range read returns 206. The Get Blob page does not state whether offsets are inclusive; S70 does for the CLI.
- S70: Azure CLI, [az storage blob download](https://learn.microsoft.com/en-us/cli/azure/storage/blob?view=azure-cli-latest#az-storage-blob-download), "Optional Parameters": `--start-range` and `--end-range`: "The start_range and end_range params are inclusive. Ex: start_range=0, end_range=511 will download first 512 bytes of blob."; "If end_range is given, start_range must be provided."; `--if-match` is optional ("Precondition Arguments").
- Repository: the files of R3.2 at the base commit; `phase.py` `Phase.run` and `Phase.download_blob`; `BlobConsumerRecordStore.cs`; `c06_static_smoke.py` `Smoke.readiness_condition`; `consumer_repeat.py` lines 1503 to 1510; run 49884512136's records as R3.1 states.

## R3.12 Deferred work

Revision 2 section 12 stands. One item is added:
- The same race in the scenario repeat's record poll. Evidence: `consumer_repeat.py` lines 1503 to 1510 read each record blob with `self.p.download_blob`, the `show` then `--if-match` read of R3.1, and K02 scenario members will append a resource row every 1000 ms (`scenarios/K02/scenario.yaml`). On the verdict path: yes. Why deferral is permitted: `consumer_repeat.py` is shared by every consumer scenario, and the K02 scenario plan already owns its K02 admission (revision 2 section 12); changing it here would widen this pull request into a shared module with no K02 scenario to exercise it. Responsible: the planning session of the K02 scenario plan, which must make the repeat's record poll read K02 record blobs without the race (for example with the read of R3.4.1) before any K02 scenario dispatch. Execution stage: that plan's pull requests, before its first dispatch. Prerequisites: this revision's smoke evidence. Completion evidence: that plan's requirement and test for the poll. Gate it blocks: the K02 scenario dispatch.

## R3.13 Open questions for Hari

8. The dispatches of R3.7: one or, if the first fails or `main` moves, two `scenario-rehearsal.yml` runs with `scenario` K02 (no Azure), then one `k02-cpu-smoke.yml` run with `confirm_cpu_smoke` `true` on the rehearsed commit holding pull request 4. The approval of revision 3 names them, so it needs Hari's thumbs-up (docs/agents/factory.md "Item lifecycle" step 3). Environment time about 1 hour (estimate, R3.7). Recommended: approve. Alternative: approve the pull request only and decide the dispatch after it merges, which adds one decision round.

Questions 1 to 7 of revision 2 are answered by approval 7760241445 and stay answered.

## R3.14 Stop rule, size estimate

Stop rule. The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope of this revision: any file outside R3.2, any command line, key or rule pinned in R3.4, a test's literal values in R3.8, or any path R3.2 says must not change. It also stops when a fixture change is needed that R3.6's fixture rule does not cover.

Size estimate, dated 2026-12-16, from the size of the affected methods and the existing tests, not measured: about 300 changed lines in 6 files (module about 50, its tests about 170, emulator about 15 and its tests about 40, docs about 25).

## R3.15 The revision 2 record

The text below is revision 2 as approved, unchanged except that its headings are one level lower and its reading list is removed. Its section 3D is replaced by R3.7. Its pull requests are merged: `k02-member` as [pull request 925](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/925), `k02-smoke-script` as [926](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/926), and `k02-smoke-workflow` as [927](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/927).


This plan covers the smoke that K02 needs before its lower CPU limit can be chosen ([#911 decision 7680251244](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680251244) point 5). It is an ordered set of three pull requests: the subject's CPU-bound processing and cgroup records, a smoke module that runs a two-member group at four subject CPU limits under load, and the manual workflow that runs it. After they merge, one dispatch records, for each limit, how much CPU the subject used, how often it was throttled, what `Environment.ProcessorCount` and the thread pool reported, and whether the group lost partitions or raised errors.

No pull request of this plan dispatches anything, changes a verifier or an expected outcome, or publishes a result. The K02 scenario plan (C1 value, verifier, workflow admission, scenario rehearsal, expected outcome) is written after the smoke result exists, as the C14 scenario plan followed its fencing smoke (section 12).

Base commit: `main` at `65e59575fc87c8c83e3ec4d741399610aea98218` (the merge of pull request 921, the last pull request of split entry 1), for both revisions. Every repository citation below is read at that commit unless another ref is named.

### 1. Goal and authority

Goal. After the three pull requests merge, a `Rehearsal K02` run passes on a `main` commit, and one dispatch of `.github/workflows/k02-cpu-smoke.yml` on that commit produces `k02-cpu-smoke.json` with four trials. In each trial a subject and a witness run as one consumer group with the K02 scenario's identity (scenario K02, configuration C0). The subject computes on the CPU for each message's processing time and has the trial's CPU limit; the witness keeps the chart's resources and waits as today. The load generator offers the `c01-consumer` load. Each member records its cgroup limits, `Environment.ProcessorCount` and thread pool sizes at start, and its cgroup's `cpu.stat` counters every second. The evidence answers three facts the K02 scenario plan needs:
- the subject's CPU use and throttling at each candidate limit, from which that plan chooses C1 ([#911 decision 7680251244](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680251244) point 5);
- whether the `workload` pool's containers expose cgroup v2 files at `/sys/fs/cgroup`, which ADR-022 Amendment 3's resource rows read (docs/adr/ADR-022.md "Amendment 3", "Resource rows");
- what `Environment.ProcessorCount` returns under each limit (ADR-022 Amendment 3 consequence: "That `Environment.ProcessorCount` reads the Kubernetes CPU limit is inference from S60; K02 records it").

Today none of this runs:
- Processing is a wait: `await Task.Delay(TimeSpan.FromMilliseconds(duration), clock, WorkToken())` in `ProcessAsync` (`src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs`).
- Every consumer member has the chart's fixed resources, requests `cpu: 500m`, `memory: 1Gi`, limits `cpu: "1500m"`, `memory: 4Gi` (`charts/parchwell/templates/_consumer.tpl`, the `resources` block of the member Job), and a chart test pins them (`charts/parchwell/tests/test_consumer_chart.py`).
- No production code under `src/` reads `cpu.stat`, `cpu.max` or `memory.max`, or calls `Environment.ProcessorCount` or `ThreadPool.GetMinThreads` (searched with `git grep` at the base commit; the only cgroup reader is B10's `src/Parchwell.LoadGen/Run/Abrupt/B10AbruptCgroup.cs`, internal to the load generator, which the architecture tests forbid the enrichment consumer to reference: `tests/Parchwell.ArchitectureTests/ProjectModel.cs`, `ProjectRules.ForbiddenReferences`).
- No `scenarios/K02/` exists, and the worker, loader, load generator, chart and phase scripts admit no K02.

Authority, in creation order (catch-up of #922 with parent #911 on 2026-12-15: `python3 scripts/issue-context.py catchup --issue 922 --role planning`, complete; `python3 scripts/decision-log.py --issue 922 --issue 911`, exit 0, 26 comments read):
- The issue body of #922: split entry 2 of #911 ("K02: per-configuration subject CPU limit, CPU-bound processing, cgroup reader, smoke, rehearsal and gate entry, verifier, scenario and expected outcome"); predecessors #917, #918, #920 and #921, all merged (read through the REST API: merged 2026-12-15 at 06:29:26Z, 07:37:57Z, 19:18:47Z and 19:51:16Z); "C1 is a lower subject limit, chosen from a smoke"; the witness stays on the baseline; the plan reads the cgroup version on the `workload` pool, "or its smoke shows it, before it relies on it"; the plan carries the `Repeat timeline:` field; the item adds itself to the rehearsal runner, `REHEARSAL_GATED` and the rehearsal workflow's input before its first dispatch; each Azure dispatch, smokes included, waits for a passing rehearsal of the dispatched `main` commit (#736); the plan states what the rehearsal can and cannot show for K02; the expected outcome, hypotheses, decision rules, verdict, every dispatch not already decided, spend and every protected-path merge are Hari's.
- [#922 decision 7747858892](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7747858892) links and adopts, as written on #911, nine decisions:
  - [7680251244](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680251244): point 1, batch K02, K03, K04; point 4, "in K02 and K03 the changed limit applies to the subject only, with the witness on the baseline"; point 5, "each plan chooses its C1 CPU or memory limit from a smoke".
  - [7680346850](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680346850), [7680363449](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680363449), [7680390461](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680390461): K01 and K03; nothing for K02.
  - [7680406943](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680406943) point 2: for K02, "every CPU limit other than the two tested, and production-shaped CPU load (the load is synthetic)" are published as not tested.
  - [7680537128](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680537128): K03 only.
  - [7680682399](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680682399): the split order (entry 2 is K02); the `ready-for-agent` label on #911 (event by `haripraghash` at 2026-12-13T21:26:06Z) is the item approval for every child; point 4, a plan is approved only by Hari's `## Approval` or by the control session under docs/agents/factory-control.md "Plan approval"; implementation by Claude Code.
  - [7680779863](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680779863) point 4: "The rehearsal runner runs only `containers[0]` of each rendered Job as a local host process"; each dispatch still waits for a passing rehearsal of its `main` commit (#736).
  - [7688749440](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7688749440): the #912 plan's 28 answers; for K02, those became ADR-022 Amendment 3.
- No `## Control action` on #911 or #922 carries an `Engineering choice`, `Check cap extension` or `Plan approval` line (checked by script over the twelve control actions of #911; #922 has none).
- docs/adr/ADR-022.md "Amendment 3: K02, K03-consumer and K04": "Subject resources" (the workflow renders the subject's pod with the configuration's limit; the witness keeps the chart's resources; each item plan chooses its lower limit from a smoke; each member's registration marker records the CPU and memory limits it reads from its own cgroup at start), "CPU-bound processing" ("In K02 the subject spends each message's processing time computing on the CPU, for the profile's processing delay, instead of waiting. The witness keeps the wait."), "Resource rows" (in K02 each member appends a resource row at the interval its item plan fixes, holding `nr_periods`, `nr_throttled` and `throttled_usec` from its cgroup's `cpu.stat`; the registration marker records `Environment.ProcessorCount` and the thread pool's minimum and maximum worker threads; resource rows decide no validity on their own), and its consequences. docs/blueprint.md section 12, the K02 row and the K02 note.

Evidence, not authority: [proposal revision 2](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680483441) and [revision 1](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7679997588) "New capability per item", K02 ("C1 limit: chosen from a smoke that records the subject's CPU use at the baseline"); the approved C14 fencing smoke plan ([c14-fencing-smoke r4](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/08d5940274e63b830a89fdc349076d07f15bde60/items/846/plan-c14-fencing-smoke.md), branch `claude/846-plan` at `08d5940274e63b830a89fdc349076d07f15bde60`), whose module, workflow and rehearsal shape this plan copies; commit `65fdd9b7` ("C14 fencing smoke: add the smoke module, its commands and its rehearsal"), whose rehearsal branch for a smoke `ccdce4f4` later removed.

Reading taken. The issue names "smoke" inside split entry 2 and decision 7680251244 point 5 says C1 is chosen from a smoke. I read that as: the smoke is planned first, as its own contract-grade plan with its own pull requests and approval, and the K02 scenario plan follows its result, as #613 (C18), #650 (C06) and #846 (C14) did. The reasons: C1, the evidence keys the verifier must judge and the expected outcome all depend on facts only the smoke shows (cgroup v2 on the `workload` pool, whether the CPU-bound load is throttled at all, what `ProcessorCount` reads). The member changes of the first pull request are the ones the scenario needs, so nothing is built twice. Hari may prefer one plan for both; Q6 asks.

Approval route. This plan names a run of a workflow whose job uses the `parchwell-scenarios` environment, so it is reserved to Hari (docs/agents/factory-control.md "Plan approval", reserved item 4), and its `## Approval` needs Hari's thumbs-up (docs/agents/factory.md "Item lifecycle" step 3). Pull requests 1 and 3 change protected paths (`*.csproj`; `.github/workflows/`), which Hari merges.

### 1a. Plan template

```
Item: K02 CPU limits: CPU smoke (diagnostic, before the K02 scenario plan)
Hypothesis: none decided. The smoke records the subject's CPU use and CFS throttling at four CPU limits under a CPU-bound load, the cgroup files it can read, Environment.ProcessorCount and the thread pool sizes, and the group's partition events and consumer errors. Recorded only.
Decision rules: recorded only; the evidence decides no validity and no verdict.
Configurations: one: scenario K02, configuration C0 (no Kafka override); the subject's CPU limit is the trial's: 1500, 400, 200 and 100 millicores in trials 1 to 4 (Q2); the witness keeps the chart's resources.
Fault injected: none; the subject's CPU limit and its CPU-bound processing are the conditions.
Measures: the evidence file of 3B.4.
Repeats: 4 trials in one dispatch, one per limit (a diagnostic, not a scientific run; Q2).
Repeat timeline: section 3B.3, "Timeline".
Harness changes needed: CPU-bound processing, cgroup reads, resource rows and registration fields in the worker; K02 in the loader, load generator and chart; a per-trial subject CPU limit in the chart and phase.py (3A); the smoke module and its rehearsal (3B); the smoke workflow, the rehearsal option and the gate (3C).
Enforced checks: (1) the loader's closed K02 entry (3A.2); (2) the chart schema rule for the subject CPU limit value (3A.5); (3) phase.py's refusal of a subject CPU limit outside K02 consumer-subject (3B.1). Each extends an existing closed check; listed in section 4.
Expected outcome file: none; the smoke is not scientific (3B.7).
```

### 2. Scope

Three pull requests, merged in this order: `k02-member` (2.1), `k02-smoke-script` (2.2) and `k02-smoke-workflow` (2.3). Each has its own files, contracts, requirements and tests, and each merges green on its own. Each is built only after the one before it has merged.

#### 2.1 Pull request 1: `k02-member`

Files allowed to change:
1. `scenarios/K02/scenario.yaml` (new; 3A.1 byte for byte).
2. `src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs` and `src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs` (3A.2).
3. `src/Parchwell.Enrichment/Program.cs` (only to register the cgroup reader and CPU-usage source the worker takes), and `src/Parchwell.Enrichment/ConsumerProcessing/`: `ConsumerProcessingOptions.cs`, `ScenarioConsumerProcessingPlanSource.cs`, `ConsumerProcessingPlan.cs`, `ConsumerProcessingWorker.cs`, `ConsumerRecordCodec.cs`, and new files in that folder for the cgroup and runtime reads (3A.3, 3A.4).
4. `src/Parchwell.Enrichment/Parchwell.Enrichment.csproj` and `src/Parchwell.LoadGen/Parchwell.LoadGen.csproj`: one `Content` line each for `scenarios/K02/scenario.yaml`, in the form of the C14 line.
5. `src/Parchwell.LoadGen/Run/Input/LoadGenHostOptions.cs`: `IsAcceptedPair` and its summary comment admit K02 as they admit C14 (3A.6).
6. `charts/parchwell/templates/_consumer.tpl`, `charts/parchwell/values.schema.json`, `charts/parchwell/tests/test_consumer_chart.py` (3A.5).
7. Tests: `tests/Parchwell.Scenarios.Tests/` (one new file `K02ConsumerProcessingDefinitionTests.cs`, and the negative item lists of the existing per-item definition tests under the fixture rule of section 5); `tests/Parchwell.Enrichment.Tests/ConsumerProcessing/` (new files for 3A.3 and 3A.4, and new cases in `ConsumerRecordCodecTests.cs` and `ConsumerRecordCodecStopTests.cs`); `tests/Parchwell.LoadGen.Tests/Host/C03AdmissionTests.cs` (K02 cases); `tests/Parchwell.ArchitectureTests/DeploymentContracts/EnrichmentScenarioPackagingTests.cs` (one `InlineData("K02")`) and `ChartContractTests.cs` (the chart schema scenario list gains K02).
8. `docs/operations/scenario-contract.md` "Consumer processing declarations" and `docs/operations/chart-contract.md` (3A.7).
9. `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, only by what `renew` writes under 3A.8.

#### 2.2 Pull request 2: `k02-smoke-script`

Files allowed to change:
1. `infra/scripts/phase/k02_cpu_smoke.py` (new; 3B.2 to 3B.6).
2. `infra/scripts/phase/phase.py`: `SCENARIOS`, `CONSUMER_SCENARIOS`, `Phase.values` and `Phase.render` (3B.1), and the `smoke` table in `main` (the three commands of 3B.2). Nothing else.
3. `infra/scripts/phase/rehearsal.py` (3B.6).
4. `infra/scripts/phase/tests/test_k02_cpu_smoke.py` (new), `test_rehearsal.py` (K02 cases), `test_phase.py` (the `CONSUMER_SCENARIOS` pin and the cases of 6.2).
5. `docs/operations/k02-cpu-smoke.md` (new; 3B.8) and `docs/operations/rehearsal.md` (3B.6).

#### 2.3 Pull request 3: `k02-smoke-workflow`

Files allowed to change:
1. `.github/workflows/k02-cpu-smoke.yml` (new; 3C.1). Protected by `/.*/`, so Hari merges this pull request. Its only trigger is `workflow_dispatch` (AGENTS.md hard safety rule 8).
2. `.github/workflows/scenario-rehearsal.yml`: the option `- K02` after `- C14` in the `scenario` input, and nothing else.
3. `infra/scripts/phase/phase.py`: `REHEARSAL_GATED` gains `"K02"` at its end, and the comment above it gains `; K02 from pull request 3 of plan k02-cpu-smoke, for the CPU smoke workflow`. Nothing else.
4. `infra/scripts/lifecycle/dispatch-state.py`: `"k02-cpu-smoke.yml"` appended to `WORKFLOWS`.
5. `infra/scripts/lifecycle/check-offline.sh`: `'k02-cpu-smoke.yml'` appended to the `required` tuple of `check_queue`; `.github/workflows/k02-cpu-smoke.yml` appended to the actionlint list and to the `case` pattern beside `.github/workflows/c14-fencing-smoke.yml`.
6. Tests: `infra/scripts/tests/test_dispatch_state.py` (the `WORKFLOWS` assertion gains `"k02-cpu-smoke.yml"` at its end; the `evaluate` helper gains `runs_path("k02-cpu-smoke.yml"): page("workflow_runs", [])`; each `assertEqual(<n>, len(http.calls))` whose lookup requests `k02-cpu-smoke.yml` becomes `<n + 1>`, and no other assertion changes; the implementation notes list each changed line with its old and new value); `infra/scripts/phase/tests/test_storage_readiness_workflow.py` (the expected map gains `('k02-cpu-smoke.yml', 'smoke'): None`); `infra/scripts/phase/tests/test_workflow.py` (the rehearsal options assertion gains `'K02'` at its end); `infra/scripts/phase/tests/test_phase.py` (the cases of 6.3); `infra/scripts/tests/test_k02_cpu_smoke_workflow.py` (new, in the form of `test_c14_fencing_smoke_workflow.py`).
7. `docs/operations/k02-cpu-smoke.md` ("Workflow" section) and `docs/operations/rehearsal.md` ("The workflow" option list and "The gate") (3C.3).

This is the form plan c14-fencing-smoke 2.3 items 2 to 10 used for `c14-fencing-smoke.yml`; every list above already holds `c14-fencing-smoke.yml` or `C14` at the base commit (`dispatch-state.py` line 19; `check-offline.sh` lines 54, 161 and 164; `test_storage_readiness_workflow.py` line 37; `test_dispatch_state.py` lines 90 and 192; `scenario-rehearsal.yml` line 18).

Paths that must not change in any of the three: `results/`, every `expected.yaml`, every `scenario.yaml` other than `scenarios/K02/scenario.yaml`, `scenarios/profiles/`, `src/Parchwell.Verifier*/`, `tests/Parchwell.Verifier.Tests/` other than `c5-runtime-qualification.json` under 3A.8, `src/Parchwell.Kafka/` (no Kafka setting changes; K02 is already in `FrozenInventory.cs`), `.github/workflows/scenario.yml`, every workflow other than those of 2.3, `infra/scripts/phase/consumer_repeat.py`, `c06_static_smoke.py`, `c14_fencing_smoke.py`, `c18_stop_smoke.py`, `pod_watch.py`, `archive.py`, `archive_pack.py`, `infra/scripts/lifecycle/lifecycle.sh`, `infra/persistent/`, `infra/ephemeral/`, `infra/cluster/`, `docs/adr/`, `docs/blueprint.md`, `AGENTS.md`, `CLAUDE.md`. `src/` and `charts/` change only in `k02-member`; `rehearsal.py` and `k02_cpu_smoke.py` only in `k02-smoke-script`; `phase.py` only as 2.2 item 2 and 2.3 item 3 state.

The module may import and call existing functions and classes of `phase.py`, `consumer_repeat.py` and `c06_static_smoke.py` without changing them, as `c14_fencing_smoke.py` does: for example `prepare_shared`, `render`, `run_mode`, `mode_job`, `blob_host`, `download_blob`, `ConsumerRepeats.storage_access`, `ConsumerRepeats.safety_stop`, `ConsumerRepeats.delete_check_job`, and the C06 module's `Smoke.read_record`, `Smoke.read_object`, `Smoke.readiness_condition`, `Smoke.running_pod`, `parse_time`, `stamp` and `clean`.

### 3. External contracts

#### 3A. `k02-member`

##### 3A.1 Exact content of `scenarios/K02/scenario.yaml`

```yaml
schema_version: 1
id: K02
baseline: Parchwell.Kafka
roles:
  - LoadGenProducer
  - EnrichmentConsumer
  - VerifierConsumer
profile: profiles/c01-consumer.yaml

configurations:
  C0: {}
  C1: {}

fault:
  live: {kind: none}
  component: {kind: none}

repeats: 5

gate: {kind: none}

measures:
  - {id: ledger.delivery_error_code, role: LoadGenProducer}
  - {id: client.fatal_error, role: LoadGenProducer}
  - {id: verifier.ok, role: VerifierConsumer}
  - {id: verifier.loss, role: VerifierConsumer}
  - {id: verifier.phantom, role: VerifierConsumer}
  - {id: verifier.reported_failure, role: VerifierConsumer}
  - {id: verifier.duplicate, role: VerifierConsumer}
  - {id: verifier.reorder, role: VerifierConsumer}

consumer_processing:
  window_ms: 360000
  completion_deadline_ms: 30000
  configurations:
    C0:
      processing: cpu_bound
      resource_interval_ms: 1000
    C1:
      processing: cpu_bound
      resource_interval_ms: 1000
```

Why these values:
- C0 and C1 differ in nothing yet. The difference between them is the subject's CPU limit, which the K02 scenario plan adds to both configurations once the smoke has shown which C1 to choose (section 12). The resolver has no rule that configurations differ: `no_op_override` applies to one override equal to the baseline (`src/Parchwell.Scenarios/Resolution/ScenarioResolver.cs`), and `C0: {}` is already used by C02, C04 and C14. The fixed-experiment check of the loader requires repeats 5, no fault, no gate, the three roles and the eight measures (`ConsumerProcessingDefinitionReader.cs`, `MeasuresAreFixed` and the check before it), so those are copied from C02.
- The profile, window and deadline are C02's and C14's, so a K02 C0 repeat runs the same load as the C-series consumer items: 4 offered attempts per second for 150 s, processing delay 200 ms (`scenarios/profiles/c01-consumer.yaml` lines 20 and 22). Q5 asks whether K02 keeps this load.
- `resource_interval_ms` 1000 is the interval ADR-022 Amendment 3 "Resource rows" leaves to the item plan. With a 360000 ms window it gives about 360 rows per member, far below the 40000 rows per record blob (`BlobConsumerRecordStore.cs`). Estimate from the configured values, 2026-12-15.

##### 3A.2 Loader

`ConsumerProcessingDefinitionReader.cs`:
- K02 is a new item kind, a CPU item, with its own flag beside the existing `is` flags, included in `declares`. Its window is `WindowMs` (360000) and its deadline 30000, as for C02.
- Each of C0 and C1 must hold exactly the two keys `processing` and `resource_interval_ms`. `processing` must be the string `cpu_bound` and `resource_interval_ms` the integer 1000. A missing or extra key, or a value of another type, is `consumer_processing_shape`; another value is `consumer_processing_literal`; a missing configuration is `consumer_processing_configurations`. These are the existing error codes; no new one is added.
- `ExpectedOverrides` gives `[]` for K02 C0 and C1 (the `_ => []` arm), so any Kafka override in a K02 configuration fails the existing fixed-overrides check.
- `ConsumerProcessingDefinition` (`ScenarioContracts.cs`) gains two init properties: the set of configurations whose subject processes CPU-bound, and the resource interval per configuration. Their names and types are the implementer's; their doc comments cite ADR-022 Amendment 3 "CPU-bound processing" and "Resource rows". For every item other than K02 both are empty, so every existing definition is unchanged.
- `EveryMemberSettings` stays false for K02: the witness keeps the baseline settings (ADR-022 Amendment 3 does not apply Amendment 2's "Group settings").

##### 3A.3 Worker: admission, plan and CPU-bound processing

- `ConsumerProcessingOptions.Validate` and the `GetPlan` guard of `ScenarioConsumerProcessingPlanSource.cs` admit `K02` with configuration `C0` or `C1`, as they admit C14. The overlap and zombie rules do not admit K02.
- `RecordsConsumerErrors` is true for K02 (ADR-022 Amendment 3 applies Amendment 1, whose "Consumer errors" bullet records every `ConsumeException` and error-handler call).
- The plan gains two fields: CPU-bound processing, true only for the subject of a configuration in the definition's CPU-bound set; and the resource interval, set for every member (subject and witness) of a K02 configuration from the definition, and absent for every other scenario.
- CPU-bound processing. WHEN the plan's CPU-bound field is true and the message's processing duration is greater than 0, THEN `ProcessAsync` does not wait. It reads `Environment.CpuUsage.TotalTime` once, then computes on the calling thread until `Environment.CpuUsage.TotalTime` has advanced by at least the duration in milliseconds, and only then records the processing end, as the wait path does. The computation and how the compiler is kept from removing it are the implementer's; it allocates nothing per iteration and calls no `Task.Delay`, `Thread.Sleep` or `Task.Yield`. It checks `WorkToken()` at least every 10 ms of elapsed time (by `clock.GetElapsedTime`), and a cancelled token ends it the way a cancelled `Task.Delay` ends the wait path today. Q1 asks whether the duration is CPU time, as here, or elapsed time.
- `processing_started_utc` and `processing_ended_utc` keep their meaning: the times before and after the processing step. Under CPU-bound processing their difference is the elapsed time the subject took to consume the duration in CPU time, which grows when the subject is throttled (inference from S61 `cpu.stat` and S59).
- The witness and every other scenario keep the `Task.Delay` path byte for byte.

##### 3A.4 Worker: cgroup reads, registration fields and resource rows

Reads. A reader in the `ConsumerProcessing` folder (feature slice rules: `tests/Parchwell.ArchitectureTests/CompiledArchitectureTests.cs`) reads these files of the member's own cgroup, at `/sys/fs/cgroup` (deployment assumption D1):
- `cgroup.controllers`: only whether it exists. It "exists on all cgroups" of cgroup v2 (S61, `cgroup.controllers`).
- `cpu.max`: its text with one trailing newline removed. Format `$MAX $PERIOD`, default `max 100000` (S61, `cpu.max`).
- `memory.max`: its text with one trailing newline removed (S61, `memory.max`).
- `cpu.stat`: the integer values of the flat keys `usage_usec`, `nr_periods`, `nr_throttled` and `throttled_usec` (S61, `cpu.stat`; "All time durations are in microseconds").
A file that does not exist, cannot be read, or is larger than 4096 bytes reads as null; a `cpu.stat` key that is absent or not a nonnegative 64-bit integer reads as null for that key. No read throws to the worker. The root path is a constructor parameter, so tests read a temporary directory.

Registration fields. WHEN the scenario is K02, THEN the registration marker carries six more keys, inserted after `group_id` (and after `shutdown_mode`, which K02 does not set) and before `effective_settings`, in this order:

| Key | Value |
|---|---|
| `cgroup_v2` | `true` when `cgroup.controllers` exists, else `false` |
| `cpu_max` | the `cpu.max` text, or null |
| `memory_max` | the `memory.max` text, or null |
| `processor_count` | `Environment.ProcessorCount` |
| `thread_pool_min_worker_threads` | the `workerThreads` value of `ThreadPool.GetMinThreads` |
| `thread_pool_max_worker_threads` | the `workerThreads` value of `ThreadPool.GetMaxThreads` |

All six are read once, before the marker is written, so before the consumer is constructed (ADR-022 "Registration"). For every other scenario the marker is byte-equal to today's. The key set and order of a K02 marker are pinned by a test (6.1 M9).

Resource rows. WHEN the plan's resource interval is set, THEN the member appends rows of a new kind `resource`. A row holds the common fields (`schema_version` 1, `kind` `"resource"`, `instance_id`, `row_sequence`) and then, in this order, `usage_usec`, `nr_periods`, `nr_throttled`, `throttled_usec` (each an integer or null, from one read of `cpu.stat`) and `event_utc` (the time of that read, in the codec's UTC format). Timing:
- the first resource row is appended right after the registration marker is written, before `Subscribe`;
- further rows follow every `resource_interval_ms` while the consume loop runs, from a timer driven by the injected `TimeProvider`; a tick that finds an earlier tick's append still running is skipped, not queued;
- the last resource row is appended after the consumer's close returns and before the completion receipt; no resource row follows the completion receipt, and the timer is disposed before it is written.
Each row is appended through the worker's existing `Append`, under its lock, so `row_sequence` stays dense and ordered with every other row (ADR-022 "Record"). WHEN a resource-row append fails, THEN the member ends as for any failed append (ADR-022 "Durability": "A failed append ends the member with a non-zero exit"): the failure is not thrown on the timer thread; the consume loop observes it before its next message and ends the member with a non-zero exit, without a completion receipt.

Resource rows and the six registration fields decide no validity (ADR-022 Amendment 3 "Resource rows"); nothing in this plan reads them but the smoke.

##### 3A.5 Chart

- `_consumer.tpl` `parchwell.consumerScenarios` gains `K02` at its end (`C01 C02 C03 C04 C06 C07 C10 C14 C18 K02`), and the two `fail` messages that list the consumer scenarios name K02.
- A new optional runtime value `consumer_cpu_limit_millicores`. WHEN it is set, THEN the member container's `resources` are: `requests.cpu` = `"<R>m"` with R = min(500, value), `limits.cpu` = `"<value>m"`, and `requests.memory` `1Gi` and `limits.memory` `4Gi` unchanged. WHEN it is not set, THEN `resources` are byte-equal to today's. The request is lowered with the limit so that it never exceeds it (S59: a request is copied from the limit when absent; that Kubernetes refuses a request above the limit is not stated in the pages read, so the plan avoids the case instead of relying on it).
- `values.schema.json`: `K02` joins, after `C18`, each of its three scenario lists that name C14 for the consumer route: the top-level `scenario_id` enum, the nested `scenario_id` enum of the non-idle `else` branch, and the `enum` of the rule that requires `enrichment_image` and the consumer service accounts for consumer scenarios. No rule that names C14 by `const` changes. `runtime.consumer_cpu_limit_millicores` is an integer from 100 to 1500 inclusive; and one new rule admits it only when `scenario_id` is `K02` and `runtime.mode` is `consumer-subject`. A values file that sets it otherwise fails schema validation.
- The storage-check Job's resources do not change.

##### 3A.6 Load generator

`LoadGenHostOptions.IsAcceptedPair` admits `K02` with phase C0 or C1 and the configuration of the same name, as it admits C14; its summary comment names K02. The load is the scenario's profile, `profiles/c01-consumer.yaml`.

##### 3A.7 Documentation

`docs/operations/scenario-contract.md` "Consumer processing declarations": K02 joins the item list and the loader's admission list; the field table gains the rows `| processing, K02, C0 and C1 | cpu_bound |` and `| resource_interval_ms, K02, C0 and C1 | 1000 |`; the replacements table gains `| K02 | none | none |`; one sentence after the table states that in K02 the subject's processing computes on the CPU for the profile's processing delay and every member writes resource rows, citing ADR-022 Amendment 3 and this plan. `docs/operations/chart-contract.md`: K02 joins the accepted consumer scenarios, and the runtime values table gains `consumer_cpu_limit_millicores` with the rule of 3A.5.

##### 3A.8 Mutation runtime qualification

`k02-member` changes `src/Parchwell.Scenarios/` (the loader and contracts), which the verifier's mutation qualification hashes as shared inputs (`c5-runtime-qualification.json` names `ConsumerProcessingDefinitionReader` and `ScenarioContracts`), and no mutation target. After the cold review clears the pull request, the implementer runs A3 at the head. WHEN it reports only shared inputs, THEN it runs `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py renew --head HEAD_SHA --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json --basis "K02 member (issue 922, items/922/plan-k02-cpu-smoke.md): shared inputs only; no consumer target changes."` and commits what it writes, and A3 then reports `qualified`. WHEN A3 reports a target re-measurement, THEN the implementer stops (section 13). This is the route plan c02-run 3A.7 used.

#### 3B. `k02-smoke-script`

##### 3B.1 phase.py

- `SCENARIOS` gains `"K02": {"C0": "C0"}` after `C14`: one phase, the smoke's. `scenario()` then accepts `PARCHWELL_SCENARIO` `K02`, which the workflow's `smoke` and `stop` jobs set, so `prepare-stop`, `stop-cluster` and `report` run for the smoke as they do for every scenario (`phase.py` `scenario`, `prepare_stop` and `report`; check 7748572715 finding 1). `.github/workflows/scenario.yml` and `check-offline.sh` line 82 do not list K02, so no scientific K02 dispatch is possible. The K02 scenario plan adds C1.
- `CONSUMER_SCENARIOS` gains `"K02"` at its end. With it, `allow_images` requires the enrichment digest and `Phase.values` passes the enrichment image for a K02 phase, as for every consumer scenario.
- `Phase.values` and `Phase.render` gain one keyword parameter, `subject_cpu_limit_millicores`, default `None`, passed from `render` to `values`. WHEN it is not `None`, the phase's scenario is `K02` and the mode is `consumer-subject`, THEN `runtime["consumer_cpu_limit_millicores"]` is set to it. WHEN it is not `None` otherwise, THEN `values` raises `Failure("subject_cpu_limit_unsupported")`, which `render` raises on, as it does for a values failure in every mode but the stop and overlap verify modes (`Phase.render`). WHEN it is `None`, THEN `values` returns exactly what it returns today. No caller other than the smoke passes it.
- The `smoke` table in `main` gains `"prepare-k02-cpu-smoke"`, `"run-k02-cpu-smoke"` and `"collect-k02-cpu-smoke"`, mapped to `("k02_cpu_smoke.py", "prepare")`, `("k02_cpu_smoke.py", "run")` and `("k02_cpu_smoke.py", "collect")`.

##### 3B.2 Commands

`Smoke(phase, Failure)` in `k02_cpu_smoke.py` subclasses `c06_static_smoke.Smoke`, loaded by path as `c14_fencing_smoke.py` loads it.
- `prepare` returns `self.p.prepare_shared("K02", "C0", "C0", "k02s", purpose="k02_cpu_smoke", run_kind="smoke")`.
- `run` runs the storage access check and the four trials as `c14_fencing_smoke.Smoke.run` does (a failed storage check or a safety stop records every trial not run as `not_attempted` with reason `consumer_storage_access_not_ready` or `safety_stop`), saves each trial in the phase state under `k02_cpu_smoke`, and returns the exit status of 3B.5.
- `collect` writes `<artifacts>/k02-cpu-smoke/k02-cpu-smoke.json` (3B.4) from the saved trials and returns 0, or prints `k02_cpu_smoke collect failed: <error type>` and returns 1, as the C14 module's `collect` does.

##### 3B.3 Trial

Constants: `TRIALS = (1, 2, 3, 4)`; `LIMITS = {1: 1500, 2: 400, 3: 200, 4: 100}` (millicores; Q2); `READINESS_CAP_SECONDS = 300`; `POLL_INTERVAL_SECONDS = 5`; `MEMBER_END_CAP_SECONDS = 900`; `FINAL_READ_CAP_SECONDS = 300`; `TRIAL_WORST_CASE_SECONDS = 4410`; `RUN_BUDGET_SECONDS = 16200`; `ROW_LIMIT = 64`.

Run budget. `run` notes the monotonic time when it starts. Before trial n it checks the safety stop, then whether the elapsed time plus `TRIAL_WORST_CASE_SECONDS` exceeds `RUN_BUDGET_SECONDS`; if so, trial n and every later trial are `not_attempted` with reason `run_budget_exhausted`, and no Job of them is applied.

Steps of trial n, with subject Job `mode_job(phase, "consumer-subject", n)` and witness Job `mode_job(phase, "consumer-witness", n)`:
1. Render and apply the subject with `self.p.render("consumer-subject", n, subject_cpu_limit_millicores=LIMITS[n])`, then the witness with `self.p.render("consumer-witness", n)`, each applied as the C06 module's `apply` does. A failed render ends the trial with reason `render_failed`; a failed apply with `apply_failed`.
2. Readiness: poll with the C06 module's `readiness_condition` every 5 s, for at most `READINESS_CAP_SECONDS` from the start of the witness apply, until both members hold disjoint assignments covering partitions 0 to 31. Otherwise the reason is `readiness_not_observed`. The cap is 300 s, not the C06 smoke's 120 s, because a .NET start under a 100 millicore limit may be slow (inference; no start time under a limit is measured).
3. Read each member's one running pod with `running_pod`; otherwise the reason is `pod_not_running`.
4. Load: `self.p.run_mode("loadgen", n)`. Its record's `outcome` is kept, and the load generator container's `startedAt` and `finishedAt` are read from the `pods.json` that `run_mode`'s collect wrote for the load generator Job (3B.4 `loadgen`). A load that does not complete does not end the trial.
5. Member ends: for the subject, then the witness, `bash infra/scripts/lifecycle/lifecycle.sh wait-job <job> <s>` with s the seconds left of `MEMBER_END_CAP_SECONDS` from the start of the witness apply (at least 1), then `bash infra/scripts/lifecycle/lifecycle.sh collect-job <job>` (210 s), through `self.p.run`. The wait's exit code gives `job_end`: 0 `complete`, 1 `failed`, any other `unknown`.
6. Final read, with `self.p.command_deadline` set to `FINAL_READ_CAP_SECONDS` from its start: for each member, its `registration.json` (with `read_object`), its record blobs and its `completion.json` presence, under the trial's prefix `<run_id>/C0/r<n>/consumer/`, and its `pods.json` from the collect of step 5. A read cut by the cap gives that member `record_read` `download_failed` or `list_failed`. Section 3B.4 sets what is kept.
7. On every path out of the trial, each Job the trial may have created is deleted and confirmed gone with `ConsumerRepeats.delete_check_job`, subject then witness; a failure sets the safety stop, as it does for every caller.

A trial whose steps 1 to 3 succeeded is `observed`, whatever steps 4 to 6 found; any other trial is `not_attempted` with the reason of the step that stopped it.

Timeline (one trial). The bounds are configured caps, not measurements, each cited at the base commit:
- Render 120 s and apply 60 s per member (`infra/scripts/phase/consumer_repeat.py` lines 106 and 107, `RENDER_SECONDS` and `APPLY_SECONDS`; `phase.py` `Phase.render` and `Phase.run_mode` use the same 120 s and 60 s). Each member's 360000 ms window starts at its own `Subscribe` (3A.1; ADR-022 "Stop and observation boundary").
- Readiness: at most 300 s from the start of the witness apply (`READINESS_CAP_SECONDS` above). Pod reads: 30 s each (`consumer_repeat.py` line 113, `POD_READ_SECONDS`).
- Load: render 120 s, apply 60 s, wait for the Job deadline 1140 s (`charts/parchwell/values.yaml` line 101, `loadgen_job_seconds`) plus 90 s (`consumer_repeat.py` line 61, `WAIT_MARGIN_SECONDS`, which `run_mode` adds), collect 210 s (line 62, `COLLECT_SECONDS`), and on an unknown end a delete of 120 s and a confirm of 30 s (`Phase.run_mode`). The profile offers load for 150 s (`scenarios/profiles/c01-consumer.yaml` line 20).
- Member ends: waits capped at 900 s from the start of the witness apply, then a 210 s collect each. 900 s covers 300 s of readiness, the 360 s window and the worker's watchdog margin of 120 s after its window (`ConsumerProcessingWorker.cs`, the watchdog timer at `WindowMs + 120000`), with 120 s to spare.
- Final read 300 s; deletes 120 s plus 30 s each (`consumer_repeat.py` `delete_check_job`, whose two commands are bounded at 120 s and 30 s).
- Worst case of one trial, the sum of the bounds above with the member waits counted whole: 2 x (120 + 60) + 300 + 2 x 30 + (120 + 60 + 1230 + 210 + 150) + 900 + 2 x 210 + 300 + 2 x 150 = 4410 s (computed by script, 2026-12-15). This is `TRIAL_WORST_CASE_SECONDS`.
- Worst case of the run: the storage access check, at most 1800 s (`consumer_repeat.py` line 50, `STORAGE_CHECK_CAP_SECONDS`), runs inside `run`, so it counts against `RUN_BUDGET_SECONDS`. `RUN_BUDGET_SECONDS` 16200 s (270 min) leaves 90 min of the `smoke` job's 360 min (`.github/workflows/c14-fencing-smoke.yml` line 22, which 3C.1 copies) for the steps before and after `run`. In the C14 fencing smoke run 48487255371 the whole `smoke` job, those steps and three trials included, took 24.1 min (job start and end times from the REST API, computed by script, 2026-12-15). At the worst case three trials fit the budget and the fourth is skipped as `run_budget_exhausted`; at the expected times all four fit.
- Expected time: about 10 min per trial (estimate, 2026-12-15, from the 360 s window plus readiness and collection; not measured).

Whether the load falls inside both windows. The windows start before readiness. The 150 s of load lies inside both 360 s windows only when the time from the later member's `Subscribe` to the start of the load is at most 210 s (computed by script). The readiness cap allows 300 s, so a slow start, most likely in trial 4, can leave part of the load after a window ends. The evidence records each member's first resource row, which directly precedes its `Subscribe` (3A.4), and the load generator container's start and end (3B.4), so a reader can tell for each trial; such a trial still counts as `observed`.

What the load demands. With 4 offered attempts per second shared by two members over 32 partitions, the subject receives about 2 messages per second, and at 200 ms of CPU time each demands about 0.4 core (estimate, 2026-12-15, from the profile's configured values, assuming an even split of partitions and one message per attempt; not measured). Under that estimate, trial 1 (1500 m) is not short of CPU, trial 2 (400 m) is at its limit, and trials 3 and 4 are throttled. The smoke measures what the estimate assumes.

##### 3B.4 Evidence file

`k02-cpu-smoke.json`, one JSON object, keys sorted, two-space indent, as the C14 module writes its file:
- `dialect` `"k02_cpu_smoke"`, `schema_version` 1, `run_id`, `source_commit`, `scenario` `"K02"`, `configuration` `"C0"`;
- `bounds`: `trials` 4, `limits_millicores` `[1500, 400, 200, 100]`, `readiness_cap_seconds` 300, `poll_interval_seconds` 5, `member_end_cap_seconds` 900, `final_read_cap_seconds` 300, `trial_worst_case_seconds` 4410, `run_budget_seconds` 16200, `row_limit` 64;
- `consumer_storage_access`: as the C14 file holds it, or null when no trial was saved;
- `trials`: four objects, in trial order.

A trial object has exactly these keys: `trial`, `subject_cpu_limit_millicores`, `outcome` (`observed` or `not_attempted`), `reason` (null when observed, else one of `run_not_started`, `consumer_storage_access_not_ready`, `safety_stop`, `run_budget_exhausted`, `render_failed`, `apply_failed`, `readiness_not_observed`, `pod_not_running`), `subject_job`, `witness_job`, `readiness` (`outcome`, `polls`, `elapsed_seconds`, `last_condition`, as the C06 module records it, or null when step 2 did not run), `loadgen` (null when step 4 did not run, else exactly `outcome`, the run-mode outcome string, and `started_at` and `finished_at`, the load generator container's `state.terminated.startedAt` and `finishedAt` from its `pods.json`, each null when absent), and `members` with exactly `subject` and `witness`, each a member object or null when its step 3 read did not happen.

A member object has exactly these keys:
- `pod`, `pod_uid`, `node`: from step 3.
- `registration`: an object with exactly the six keys of 3A.4 and their values, or null when `registration.json` was not read or lacks one of them.
- `record_read`: null when every record blob was read, else `list_failed`, `download_failed` or `row_invalid`.
- `resource`: `rows` (the number of `resource` rows), `first` and `last` (the first and last `resource` row by `row_sequence`, each with exactly `event_utc`, `usage_usec`, `nr_periods`, `nr_throttled`, `throttled_usec`, or null when there is none).
- `processed`: `rows` (the number of `processed` rows) and `duration_microseconds_min` and `duration_microseconds_max` (over those rows, the floor in microseconds of `processing_ended_utc` minus `processing_started_utc`; null when there is no row).
- `partition_events`: exactly `assigned`, `revoked` and `lost`, each the number of `partition_event` rows with that `event`.
- `consumer_errors`: `rows`, `fatal_rows` and `codes` (the distinct `error_code` values, ascending, at most 64).
- `completion_receipt`: whether `completion.json` exists for the member.
- `job_end`: `complete`, `failed`, `unknown`, or null when step 5 did not run.
- `container`: `state` (`running`, `terminated` or `waiting`), `reason` and `exit_code` of the member container's state in `pods.json` (null fields when absent), or null when `pods.json` holds no container status.
- `pod_phase` and `pod_reason`: the pod's `status.phase` and `status.reason` from `pods.json` (for example `Evicted`), each null when absent.

A row of an unknown kind is ignored. A `resource` or `processed` row without the fields above, or with a value of the wrong type, makes the read `row_invalid`, as the C06 module's `parse_rows` treats a malformed `partition_event` row. The module never writes a member's rows, logs or blob contents into the evidence beyond these keys.

##### 3B.5 Exit status

`run` returns 1 when any trial is not `observed`, else 0. Throttling, partition loss and consumer errors are findings, not failures.

##### 3B.6 Rehearsal of the smoke

`rehearsal.py`:
- `SUPPORTED` gains `"K02"`; the module docstring names it.
- A rehearsal of `K02` rehearses the CPU smoke, not a scenario, as commit `65fdd9b7` did for C14 (its runner branch, which `ccdce4f4` later removed): it has one configuration, named `C0`, for which the runner writes the phase inputs of scenario K02, phase C0, configuration C0 (with the keys `prepare_shared` writes that the module reads), builds `Smoke(phase, Failure)` from `k02_cpu_smoke.py` with `phase.run` replaced by the emulator as `repeat` does, and calls `run` and then `collect`. It does not call `prepare`.
- The report entry for that configuration is `{"configuration": "C0", "outcome": <o>, "verify_wait": null, "root_status": null, "consumer_status": null, "reasons": <r>}`: `<o>` is `counted` when `run` and `collect` both returned 0, `not_counted` when either did not, and `not_run` when the broker did not start; `<r>` lists, in trial order, `observed` or `not_attempted:<reason>` for each trial, read from the written evidence file, or null when no file was written.
- The emulator gains a command form only when the module issues one no existing form matches; each added form gets a row in docs/operations/rehearsal.md and a test (6.2). The module should use the existing forms (`helm template`, `kubectl apply`, `kubectl get pods -l job-name=`, the record list and download forms, `lifecycle.sh wait-job` and `collect-job` as `run_mode` issues them, `kubectl delete job`), so that no form is added; the implementation notes state which, if any, was added.

What a K02 rehearsal can and cannot show. The rehearsal runs each Job's first container as a local process against a local Apache Kafka, with no Kubernetes (docs/operations/rehearsal.md "Limits": resource limits and real pod status are not rehearsed; decision 7680779863 point 4). So it shows that the module's sequence, the worker's CPU-bound path, the resource rows, the registration fields and the evidence file work end to end. It cannot show a CPU limit, throttling, the `workload` pool's cgroup files, `ProcessorCount` under a limit, or pod status: the members read the runner host's own cgroup files. Unless the emulator writes a `pods.json` for `collect-job`, the `container`, `pod_phase`, `pod_reason` and `loadgen` start and end keys are null in a rehearsal; the implementation notes state which they are. A rehearsal is never evidence about K02.

`docs/operations/rehearsal.md`: "The runner" states that `K02` rehearses the CPU smoke as above, the lists of rehearsable scenarios gain K02 with that note, and "Limits" gains "A K02 rehearsal runs the CPU smoke without CPU limits; its resource rows and registration fields describe the runner host, not a pod."

##### 3B.7 Not scientific

The smoke is a diagnostic. It writes nothing under `results/`, has no `expected.yaml`, and produces no archive, judge or candidate. Its telemetry in the persistent Application Insights carries `scenario_id` K02, with run IDs that start `k02s-`.

##### 3B.8 Operations page

`docs/operations/k02-cpu-smoke.md` states, citing this plan: the purpose; the trial steps and bounds of 3B.3; the evidence keys of 3B.4; the exit status; what the rehearsal shows (3B.6); that the smoke is not scientific (3B.7); and how a reader computes CPU use from it (the difference of `usage_usec` between `first` and `last`, divided by the microseconds between their `event_utc`, is the mean CPU in cores over the member's run), stated as the meaning of the counters (S61), not as a result.

#### 3C. `k02-smoke-workflow`

##### 3C.1 Workflow

File `.github/workflows/k02-cpu-smoke.yml`. It is `.github/workflows/c14-fencing-smoke.yml` at the base commit with exactly these changes:
- `name: K02 CPU smoke`.
- The one input is `confirm_cpu_smoke`: `description: Confirm the K02 CPU smoke, which applies and destroys the ephemeral environment`, `type: boolean`, `required: true`, `default: false`.
- `smoke` env: `PARCHWELL_SCENARIO: K02`, `PARCHWELL_PHASE: C0`, `PARCHWELL_CONFIGURATION: C0`, `PARCHWELL_PURPOSE: k02_cpu_smoke`, and `PARCHWELL_CONFIRM_CPU_SMOKE: ${{ inputs.confirm_cpu_smoke && 'true' || 'false' }}` in place of `PARCHWELL_CONFIRM_FENCING_SMOKE`; the `guard` step tests `PARCHWELL_CONFIRM_CPU_SMOKE` = `true`. `PARCHWELL_RUN_KIND: smoke` is unchanged.
- The rehearsal gate step keeps its form, with `PARCHWELL_SCENARIO: K02`.
- `stop` job env: `PARCHWELL_SCENARIO: K02` and `PARCHWELL_PHASE: C0` in place of `C06` and `C1`.
- Step `prepare` runs `bash infra/scripts/phase/phase.sh prepare-k02-cpu-smoke`; step `smoke_run`, named `Run the four CPU trials`, runs `run-k02-cpu-smoke`; step `collect`, named `Collect the CPU smoke evidence`, runs `collect-k02-cpu-smoke`.
- Step `upload_smoke`, named `Upload the CPU smoke evidence`, uploads artifact `k02-cpu-smoke-${{ github.run_id }}-${{ github.run_attempt }}` from `${{ env.PARCHWELL_ARTIFACT_DIRECTORY }}/k02-cpu-smoke`; its other lines are unchanged.

Everything else is byte for byte the C14 file's: the trigger (`workflow_dispatch` only), permissions, concurrency, both jobs' environments and `timeout-minutes: 360`, the other steps, their ids, order, text and `if` conditions, and the `stop` job. There is no `pull_request`, `pull_request_target` or `merge_group` trigger (AGENTS.md hard safety rule 9).

The gate. `require-rehearsal` reads `PARCHWELL_SCENARIO` (`phase.py` `require_rehearsal`). With K02 in `REHEARSAL_GATED` it passes only when a `scenario-rehearsal.yml` run titled `Rehearsal K02` concluded `success` on the dispatched commit. On its failure nothing in the `smoke` job reaches Azure, as plan c14-fencing-smoke 3C.1 "The gate" sets out for the C14 file.

##### 3C.2 Rehearsal workflow and gate list

`scenario-rehearsal.yml` gains the option `- K02` after `- C14`; its `run-name: Rehearsal ${{ inputs.scenario }}` then titles a K02 rehearsal `Rehearsal K02`. `REHEARSAL_GATED` gains `"K02"` (2.3 item 3). `scenario.yml` cannot select K02, so this changes no scenario dispatch.

##### 3C.3 Documentation

`docs/operations/k02-cpu-smoke.md` gains "Workflow": the file, its one input, the guard, the rehearsal gate step and what an operator must do (dispatch `scenario-rehearsal.yml` with K02 on `main` and wait for `success` before dispatching the smoke on the same commit), the shared concurrency group, the sweeper's `WORKFLOWS` entry, and that only a merged workflow on `main` is dispatched, under an approved plan that names the run or a `## Decision` with Hari's thumbs-up (AGENTS.md hard safety rule 8). `docs/operations/rehearsal.md` "The workflow" option list gains K02, and "The gate" gains one paragraph stating that the K02 CPU smoke workflow runs the gate as a step of its `smoke` job with `PARCHWELL_SCENARIO` `K02`.

#### 3D. The dispatch

After `k02-smoke-workflow` merges, and only once a `## Approval` of this plan with Hari's thumbs-up exists (Q3):
1. The control session of #922 dispatches `scenario-rehearsal.yml` on `main` with `scenario` `K02`. Cap: 2 dispatches on one commit; a second only after a failure whose cause a merged pull request has fixed. It uses no Azure resource (docs/operations/rehearsal.md).
2. Once that rehearsal concluded `success`, it dispatches `k02-cpu-smoke.yml` on `main` at the same commit with `confirm_cpu_smoke` true, once, and records the dispatch in a `## Control action` comment with the run link (AGENTS.md hard safety rule 8). Cap: 1 dispatch. Exhaustion action: a failed or incomplete run gets no second dispatch; the control session hands off to Hari with the run link and the evidence file, if any (AGENTS.md GOVERNANCE "Handoffs").
3. The evidence artifact is downloaded before it expires and its path recorded in the handoff that starts the K02 scenario plan (section 12).

### 4. Requirements

#### 4A. `k02-member`

- R1-1. WHEN the loader reads `scenarios/K02/scenario.yaml` of 3A.1, THEN it returns a definition whose CPU-bound set is {C0, C1}, whose resource interval is 1000 for C0 and C1, with window 360000 and deadline 30000, and `EveryMemberSettings` false.
- R1-2. WHEN a K02 configuration's entry lacks a key, has an extra key, or holds a value of the wrong type, THEN the loader fails with `consumer_processing_shape`; WHEN `processing` is another string or `resource_interval_ms` another integer, THEN `consumer_processing_literal`; WHEN a configuration is missing, THEN `consumer_processing_configurations`; WHEN a K02 configuration declares a Kafka override, THEN the existing fixed-overrides check fails it.
- R1-3. WHEN any existing scenario file is loaded, THEN its definition is unchanged and both new properties are empty.
- R1-4. WHEN the worker's options name K02 and C0 or C1, THEN they validate; the subject's plan is CPU-bound and both members' plans carry the resource interval 1000; `RecordsConsumerErrors` is true.
- R1-5. WHEN a CPU-bound subject processes a message with duration d > 0, THEN it does not call the wait path, `Environment.CpuUsage.TotalTime` has advanced by at least d ms between its start and its end, and its processed row is written after that.
- R1-6. WHEN the work token is cancelled during CPU-bound processing, THEN processing ends within 10 ms of elapsed time plus one iteration, through the same exception path as a cancelled wait.
- R1-7. WHEN the scenario is K02, THEN the registration marker holds the six keys of 3A.4 in that order between `group_id` and `effective_settings`; WHEN it is any other scenario, THEN the marker is byte-equal to today's.
- R1-8. WHEN a cgroup file is missing, unreadable or larger than 4096 bytes, THEN its value is null (or `cgroup_v2` false), and the member still registers and consumes.
- R1-9. WHEN the resource interval is set, THEN the first resource row directly follows registration and precedes `Subscribe`, rows follow at each interval tick while the loop runs, and the last resource row follows the close and precedes the completion receipt; `row_sequence` stays dense over all rows.
- R1-10. WHEN a resource-row append fails, THEN no exception escapes the timer thread, the member consumes no further message and ends with a non-zero exit, without a completion receipt.
- R1-11. WHEN `consumer_cpu_limit_millicores` is set for a K02 `consumer-subject` member, THEN `limits.cpu` is `"<value>m"` and `requests.cpu` is `"<min(500, value)>m"`, and memory is unchanged; WHEN it is not set, THEN the resources are today's.
- R1-12. WHEN `consumer_cpu_limit_millicores` is set with another scenario or mode, or outside 100 to 1500, THEN the chart's schema validation fails.
- R1-13. WHEN the load generator's options name K02 with phase C0 or C1 and the same configuration, THEN `IsAcceptedPair` is true; WHEN the configuration differs from the phase, THEN false.
- R1-14. The enrichment and load generator images publish `scenarios/K02/scenario.yaml`.
- R1-15. WHEN the chart is rendered for scenario K02, configuration C0, in modes `consumer-storage-check`, `consumer-subject` (with and without the limit), `consumer-witness` and `loadgen`, THEN `helm template` succeeds.

#### 4B. `k02-smoke-script`

- R2-1. WHEN `values` gets `subject_cpu_limit_millicores` for a K02 phase and mode `consumer-subject`, THEN the runtime holds `consumer_cpu_limit_millicores` with that value; for any other scenario or mode, `values` and `render` raise `Failure("subject_cpu_limit_unsupported")`; WHEN it is `None`, THEN the values are those of today.
- R2-2. WHEN `run` executes, THEN it runs trials 1 to 4 in order with limits 1500, 400, 200 and 100, each as 3B.3 sets, and saves each trial before the next starts.
- R2-3. WHEN the storage access check fails, or the safety stop is set before a trial, THEN every trial not run is `not_attempted` with reason `consumer_storage_access_not_ready` or `safety_stop`, and no Job of it is applied.
- R2-4. WHEN a step 1 to 3 fails, THEN the trial is `not_attempted` with that step's reason, and steps 4 to 6 do not run.
- R2-5. WHEN a trial ends by any path, THEN every Job it may have created is deleted and confirmed with `delete_check_job`.
- R2-6. WHEN `collect` runs, THEN it writes the file of 3B.4 with exactly its keys, every enumerated value one 3B.4 allows, lists cut to 64, and returns 0; WHEN it cannot write, THEN it returns 1.
- R2-7. WHEN a record holds a malformed `resource` or `processed` row, THEN that member's `record_read` is `row_invalid` and its row-derived keys hold what was read before the row, or their empty values.
- R2-8. `run` returns the status of 3B.5.
- R2-9. WHEN a rehearsal of K02 runs, THEN the runner calls `run` and `collect` of the smoke against the local broker and reports one configuration `C0` as 3B.6 sets.
- R2-10. WHEN `PARCHWELL_SCENARIO` is `K02`, THEN `scenario()` returns `K02`, and `prepare-stop` and `report` run as for C14.
- R2-11. WHEN the elapsed time of `run` plus 4410 s exceeds 16200 s before a trial, THEN that trial and every later one are `not_attempted` with reason `run_budget_exhausted` and none of their Jobs is applied.

#### 4C. `k02-smoke-workflow`

- R3-1. The workflow is the C14 file with exactly the changes of 3C.1.
- R3-2. WHEN the gate step finds no successful `Rehearsal K02` of the dispatched commit, THEN no step of the `smoke` job reaches Azure.
- R3-3. `REHEARSAL_GATED`, the rehearsal options, `WORKFLOWS`, the `check-offline.sh` lists and the storage-readiness map hold K02 or `k02-cpu-smoke.yml` as 2.3 sets, and nothing else changes in them.

### 5. Invariants and safety rules

- No pull request dispatches a workflow, applies or destroys infrastructure, or holds Azure credentials (AGENTS.md hard safety rules 2 and 3).
- The new workflow triggers only on `workflow_dispatch` and runs under the `parchwell-scenarios` environment and the `parchwell-ephemeral` concurrency group, as the C14 smoke workflow does, so at most one ephemeral environment exists (hard safety rules 5, 8 and 9).
- No identity, network, private endpoint or role changes. The subject's CPU limit narrows its resources; nothing widens.
- The witness keeps the chart's resources and the wait path in every trial ([#911 decision 7680251244](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680251244) point 4).
- Every existing scenario's scenario file, worker behaviour, registration marker, chart output and load generator admission are unchanged.
- No expected outcome, verdict or file under `results/` changes (AGENTS.md "Verdict integrity").
- Standing fixture rule. When an existing test's fixture is rejected by a check this plan adds or tightens (the loader's K02 entry, the chart schema rule, the `values` refusal), the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. A test that pins a list this plan extends (a scenario list, `CONSUMER_SCENARIOS`, `WORKFLOWS`, the rehearsal options) gains K02 or `k02-cpu-smoke.yml` at the place this plan gives, and nothing else. The pull request's implementation notes list each such change with the check or list that forces it; the cold review and Codex review check each listed change ([#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2).

### 6. Test map

Literal values are the plan's; test names and file placement within the allowed files are the implementer's.

#### 6.1 `k02-member`

- M1 (R1-1). Load `scenarios/K02/scenario.yaml`: CPU-bound set {C0, C1}; intervals {C0: 1000, C1: 1000}; window 360000; deadline 30000; `EveryMemberSettings` false.
- M2 (R1-2). In a copy of the file: drop `resource_interval_ms` from C1 -> `consumer_processing_shape`; add `zombie: true` to C0 -> `consumer_processing_shape`; `resource_interval_ms: "1000"` -> `consumer_processing_shape`; `processing: wait` -> `consumer_processing_literal`; `resource_interval_ms: 999` and `1001` -> `consumer_processing_literal`; remove C1 from `consumer_processing.configurations` -> `consumer_processing_configurations`; add `EnrichmentConsumer: {session.timeout.ms: 45000}` to C1 -> the existing fixed-overrides failure.
- M3 (R1-3). Every existing `scenarios/*/scenario.yaml` loads with both new properties empty (one theory over the existing items).
- M4 (R1-4). Options K02/C0 and K02/C1 validate; phase C2 fails with `consumer_identity_invalid`, as for every item today; the subject plan is CPU-bound, the witness plan is not; both carry interval 1000; `RecordsConsumerErrors` true.
- M5 (R1-5). With a fake CPU-usage source that advances 1 ms per read and a processing duration of 200 ms, the CPU-bound path ends after the source has advanced at least 200 ms; the `TimeProvider` delay path is never called (a fake clock records zero delays); with duration 0 no computation runs.
- M6 (R1-6). With a CPU-usage source that never advances, whose every read also advances the fake `TimeProvider` by 1 ms, and a token cancelled when the fake elapsed time reaches 5 ms, processing ends with the cancellation exception the wait path raises.
- M7 (R1-5, witness). The witness of K02 and the subject of C02 process through the delay path with the profile's delay (existing behaviour).
- M8 (R1-8). Reader over a temporary root: `cgroup.controllers` present, `cpu.max` `"40000 100000\n"`, `memory.max` `"4294967296\n"`, `cpu.stat` with `usage_usec 123`, `nr_periods 10`, `nr_throttled 4`, `throttled_usec 5678` -> `true`, `"40000 100000"`, `"4294967296"`, 123, 10, 4, 5678. Empty root -> `false`, null, null, and four nulls. `cpu.stat` with `nr_periods -1` and `nr_throttled x` -> those two null, the others read. A `cpu.max` of 4097 bytes -> null; of 4096 bytes -> its text.
- M9 (R1-7). K02 marker key order: `schema_version kind run_id scenario_id configuration_id phase repeat_number role instance_id job_name pod_name pod_uid node_name source_commit group_id cgroup_v2 cpu_max memory_max processor_count thread_pool_min_worker_threads thread_pool_max_worker_threads effective_settings registered_utc`; `processor_count` equals `Environment.ProcessorCount` in the test process. The existing `RegistrationFields` and shutdown-mode tests pass unchanged for C02 and C18.
- M10 (R1-9). With a fake `TimeProvider` and a fake reader, a K02 member that registers, consumes for 3500 fake ms and closes writes, in `row_sequence` order: registration, resource row 0, partition and processed rows, resource rows at 1000, 2000 and 3000 ms, a resource row after close, then the completion receipt; sequences are dense from 0. A C02 member writes no resource row.
- M11 (R1-10). A store that fails the second resource-row append: no unobserved task exception and no exception on the timer thread; the member processes no message after the failure, exits non-zero and writes no completion receipt.
- M12 (R1-11). Chart: subject K02 with value 1500 -> requests `{cpu: 500m, memory: 1Gi}`, limits `{cpu: 1500m, memory: 4Gi}`; 400 -> requests cpu `400m`, limits cpu `400m`; 100 -> `100m` and `100m`; 501 -> requests `500m`, limits `501m`; witness K02 without the value -> today's resources.
- M13 (R1-12). Schema rejects the value with the witness mode, with scenario C02, and with 99 and 1501; accepts 100 and 1500 for a K02 subject.
- M14 (R1-13). `IsAcceptedPair("K02", "C0", "C0")` and `("K02", "C1", "C1")` true; `("K02", "C0", "C1")` false.
- M16 (R1-15). `test_consumer_chart.py`: one render each of the five K02 C0 mode cases of R1-15 succeeds, and the rendered Job's `metadata.name` ends with the mode's suffix; scenario K02 with configuration C1 and mode `loadgen` also renders (the schema's `oneOf` admits C1).
- M15 (R1-14). Packaging test `InlineData("K02")` for the enrichment project; the load generator project holds the same `Content` form.

#### 6.2 `k02-smoke-script`

Tests with a fake phase and fake clock, as `test_c14_fencing_smoke.py` builds them.
- S1 (R2-1). `values` with 400 for K02 `consumer-subject` -> `runtime["consumer_cpu_limit_millicores"] == 400`; with 400 for `consumer-witness` -> `Failure("subject_cpu_limit_unsupported")` from `render`; for scenario C02 -> the same failure; with None -> the same dictionary as before the change for a C02 subject and a K02 witness.
- S2 (R2-2). Four trials in order with `subject_cpu_limit_millicores` 1500, 400, 200, 100 passed to the subject render and none to the witness render.
- S3 (R2-3). Storage access fails -> four `not_attempted` trials, reason `consumer_storage_access_not_ready`, no render; safety stop set after trial 2 -> trials 3 and 4 `safety_stop`.
- S4 (R2-4). Render failure of the subject -> `render_failed`, no witness render; apply failure of the witness -> `apply_failed`, both Jobs deleted; readiness never ready -> `readiness_not_observed` after polls covering 300 fake s and no load; `running_pod` None -> `pod_not_running`.
- S5 (R2-5). An exception in step 5 still deletes and confirms both Jobs, subject first.
- S6 (R2-6). A full observed trial built from fixture blobs, with a load generator `pods.json` whose container terminated with `startedAt` `2026-12-15T10:00:00Z` and `finishedAt` `2026-12-15T10:02:40Z` (-> `loadgen` `{outcome: complete, started_at: 2026-12-15T10:00:00Z, finished_at: 2026-12-15T10:02:40Z}`): registration with the six keys; record with resource rows (`usage_usec` 1000 then 41000; `nr_periods` 0 then 40; `nr_throttled` 0 then 30; `throttled_usec` 0 then 900000), three processed rows of 200000, 450000 and 800000 microseconds, partition events assigned 1, revoked 1, lost 0, consumer errors codes [-185, -185, 25] with one fatal; `completion.json` present; `pods.json` with a terminated container (`Completed`, exit 0) and pod phase `Succeeded` -> the member object holds `rows` 2, `first` and `last` as given, `processed` 3 / 200000 / 800000, `partition_events` 1/1/0, `consumer_errors` 3 / 1 / [-185, 25], `completion_receipt` true, `container` `{state: terminated, reason: Completed, exit_code: 0}`, `pod_phase` `Succeeded`, `pod_reason` null. An evicted pod fixture (`status.phase` `Failed`, `status.reason` `Evicted`, no container state) -> `container` null, `pod_phase` `Failed`, `pod_reason` `Evicted`. The written file has exactly the keys of 3B.4.
- S7 (R2-7). A `resource` row with `nr_throttled` `"4"` -> `record_read` `row_invalid`.
- S8 (R2-8). One `not_attempted` trial -> `run` returns 1; four observed trials with throttling and a lost partition -> 0.
- S9 (R2-9). `test_rehearsal.py`: a K02 rehearsal with a fake smoke whose `run` and `collect` return 0 and whose file holds four observed trials -> one entry `C0`, `counted`, reasons `["observed", "observed", "observed", "observed"]`; `run` returning 1 -> `not_counted`.
- S10 (R2-10). `scenario()` with `PARCHWELL_SCENARIO` `K02` returns `K02`; `prepare_stop` with that environment does not raise `unsupported scenario`; `report`'s first line names `K02`.
- S11 (R2-11). A fake clock that reports 13000 s elapsed before trial 2 -> trials 2 to 4 `run_budget_exhausted`, no render after trial 1; 11790 s -> trial 2 runs (11790 + 4410 = 16200, not exceeding).

#### 6.3 `k02-smoke-workflow`

- W1 (R3-1). `test_k02_cpu_smoke_workflow.py`: the workflow file differs from `c14-fencing-smoke.yml` at the base commit only in the lines 3C.1 names (compared as parsed YAML with those keys masked, and the trigger is exactly `workflow_dispatch`).
- W2 (R3-2). `test_phase.py`: `require_rehearsal` with `PARCHWELL_SCENARIO` `K02` and no successful run -> exit 1; with a run titled `Rehearsal K02` at the commit, conclusion `success` -> exit 0.
- W3 (R3-3). The list assertions of 2.3 item 6.

### 7. Deployment assumptions

- D1. The member container's own cgroup is mounted at `/sys/fs/cgroup`, as cgroup v2 with a private cgroup namespace, on the `workload` pool. Evidence: the B10 abrupt trial run [43322351104](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/43322351104) (2026-11-12), artifact `b10-abrupt-diagnostic-43322351104-1`, `termination.json` of pod `b10d-43322351104-1-c1-r1-loadgen-restart-rmhdj` on node `aks-loadgen-12846443-vmss000016`: `"cgroup_path":"/sys/fs/cgroup"` with an `oom_kill` read from `memory.events.local`, a cgroup v2 file. That is the `loadgen` pool, not `workload`, one month before this plan; the cluster's node image is not pinned in `infra/cluster/aks.tf` (no `os_sku` or `kubelet_config`). How the evidence was taken: read by the B10 parent at its process start, before it produced, so idle and with no Kafka connection involved; a fresh cgroup, not a connection property. Not covered by any test. Live facts reads: section 10 (c). If it does not hold, the smoke records `cgroup_v2` false or null files, which is itself the answer the issue asks for; no trial fails on it. Q4 asks Hari to accept it by name.
- D2. `Environment.CpuUsage.TotalTime` advances with the process's CPU time inside a container, including under CFS throttling. Source: S66 ("time the process has spent utilizing the CPU"), read from the documentation, not observed on our nodes. How the evidence was taken: no run of this repository has read it; the smoke itself, under load and on fresh connections, shows it through `processing.duration_microseconds_*` against the `cpu.stat` deltas. Process-wide, so the librdkafka threads' CPU during a spin shortens the spin's own CPU slightly (inference). Not covered by any test on a node. Q7 asks Hari to accept it by name.
- D3. The worker's process is the only CPU consumer in the member container's cgroup, so `cpu.stat` of `/sys/fs/cgroup` describes it. `shareProcessNamespace: true` is set (`_consumer.tpl`), but the pod's other process is the pause container, in its own container cgroup (inference from Kubernetes' per-container limits, S59; no source read states the cgroup layout). How the evidence was taken: none; no record of this repository shows the processes of a member's cgroup. Not covered by any test. Q7 asks Hari to accept it by name.

### 8. Acceptance commands

- A1 (each pull request). `./scripts/verify-dotnet.sh --tier fast` on `k02-member` (partial run; the architecture tests included through a run with no `--project`), and `python3 -m unittest discover -s infra/scripts/phase/tests -p 'test_*.py'` and `python3 -m unittest discover -s infra/scripts/tests -p 'test_*.py'` on all three. Evidence: exit 0 and the test counts in the PR's implementation notes.
- A2 (`k02-member`). `bash charts/parchwell/tests/check.sh` (it runs `test_consumer_chart.py`; `check-offline.sh` line 205 runs it in CI). Evidence: exit 0.
- A3 (`k02-member`). `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base $(git merge-base origin/main HEAD) --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`. Evidence: `qualified` after 3A.8.
- A4 (`k02-smoke-workflow`). `bash infra/scripts/lifecycle/check-offline.sh`. Evidence: exit 0, actionlint clean for `k02-cpu-smoke.yml`.
- A5 (every pull request). `npm run check:docs` (docs/agents/pull-requests.md rule 8).
- A6 (after merge, 3D). The `Rehearsal K02` run concluded `success`, then the smoke run concluded with its evidence artifact uploaded. Evidence: the two run links in the control action.

### 9. Sources

Read with WebFetch (through a fetch subagent whose quotes were checked against the pages' headings) and, for the kernel file, `curl` of the raw file at the pinned commit, on 2026-12-15. No Context7 tool is available in this session.
- S59 (blueprint): Kubernetes, Resource Management for Pods and Containers: "`cpu` limits are enforced by CPU throttling"; "1 CPU unit is equivalent to 1 physical CPU core, or 1 virtual core"; "If you specify a limit for a resource, but do not specify any request ... Kubernetes copies the limit you specified and uses it as the requested value". The page does not state that a request above the limit is refused (3A.5).
- S60 (blueprint): Environment.ProcessorCount, "Remarks".
- S61 (blueprint): Linux `Documentation/admin-guide/cgroup-v2.rst` at commit `e1a93c1918306748a44cba93fdb3acc0cbfc2c68`: `cgroup.controllers` "exists on all cgroups" (lines 933 to 935); `cpu.stat` reports `usage_usec` always and `nr_periods`, `nr_throttled`, `throttled_usec` "when the controller is enabled", "All time durations are in microseconds" (lines 1140 to 1159); `cpu.max` "$MAX $PERIOD", default "max 100000", "exists on non-root cgroups" (lines 1214 to 1222); `memory.max` default "max", "exists on non-root cgroups" (lines 1407 to 1409).
- S66 (new, cited by this plan only; the K02 scenario plan adds it to docs/blueprint.md section 13 if it relies on it): .NET API, [Environment.CpuUsage](https://learn.microsoft.com/en-us/dotnet/api/system.environment.cpuusage) (versions .NET 9, 10 and 11) and [Environment.ProcessCpuUsage](https://learn.microsoft.com/en-us/dotnet/api/system.environment.processcpuusage): "Represents the CPU usage statistics of a process"; `TotalTime` "Gets the amount of time the process has spent utilizing the CPU, including the process time spent in the application code and in the operating system code". Read 2026-12-15.
- S67 (new, as S66): .NET API, [ThreadPool.GetMinThreads](https://learn.microsoft.com/en-us/dotnet/api/system.threading.threadpool.getminthreads) ("By default, the minimum number of threads is set to the number of processors on a system") and [ThreadPool.GetMaxThreads](https://learn.microsoft.com/en-us/dotnet/api/system.threading.threadpool.getmaxthreads) (`workerThreads`: "The maximum number of worker threads in the thread pool"). Read 2026-12-15.
- Repository: docs/adr/ADR-022.md Amendment 3; the files of section 2 at the base commit; plan c14-fencing-smoke r4 (branch `claude/846-plan`); commit `65fdd9b7`.

### 10. Plan-check answers

(a) Effort that scales with a number unknown at planning time. The smoke has 4 trials, fixed, and a run budget of 16200 s that skips a trial which might not fit (3B.3). Rows per member are bounded by the window (about 360 resource rows; processed rows bounded by the load, 600 attempts in total per trial at 4 per second for 150 s, computed by script); the evidence keeps counts and two rows, and lists are cut to 64. Rehearsal dispatches: cap 2; smoke dispatch: cap 1 (3D). Mutation: shared inputs only, renewed once (3A.8); a target re-measurement is a stop.

(b) Stricter than the parent. The proposal and decisions set no smoke design. The readiness cap of 300 s is longer than the C06 and C14 smokes' 120 s (3B.3, why). The chart lowers the subject's CPU request with its limit (3A.5), which no decision names; it changes the subject's request only when the limit is below 500 m.

(c) Dependencies neither on `main` nor in the pull requests. The cgroup layout of the `workload` pool's containers (D1), `Environment.CpuUsage` under throttling (D2), the container's processes (D3). Live facts read for D1 (docs/agents/factory-planning.md "Live facts"): the newest completed `scenario.yml` run, [49096081010](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/49096081010) (2026-12-13, C14), artifact `c14-C0-pods-49096081010-1` (id 16671061957): 31 pod records, 26 on node `aks-workload-29100019-vmss00001v`; `grep -i cgroup` over the artifact finds nothing, so it does not show the cgroup version. The B10 trial run 43322351104 (2026-11-12), artifact id 13991708544, shows the `loadgen` pool fact quoted in D1. No record read shows the `workload` pool's cgroup; the smoke shows it.

(d) Routes.
- Required status checks of each pull request: `.NET verification` (`.github/workflows/dotnet-verification.yml`, job `dotnet-verification`, which needs `scope-gate`, `dotnet-tests`, `worker-images`, `build-file-gate` and `mutation-qualification`). It accepts the change when the tests pass and the mutation qualification step (`c5_runtime.py check`, `dotnet-verification.yml` lines 219 to 233) reports `qualified`; 3A.8 is the plan's route to that for `k02-member`, as plan c02-run 3A.7 was.
- `Lifecycle verification`, running `infra/scripts/lifecycle/check-offline.sh`: its pinned `scenario.yml` options list (line 82) is unchanged; `k02-smoke-workflow` extends its workflow lists (2.3 item 5).
- The rehearsal gate: `phase.py` `require_rehearsal` and `REHEARSAL_GATED`; `k02-smoke-workflow` adds K02 (2.3 item 3), and `scenario-rehearsal.yml` must offer K02 (2.3 item 2).
- The sweeper's dispatch-completion lookup: `infra/scripts/lifecycle/dispatch-state.py` `WORKFLOWS` (line 19), extended (2.3 item 4), so the sweeper waits for a running smoke before it destroys the ephemeral layer (AGENTS.md hard safety rule 6).
- Later step: the K02 scenario plan, which reads the evidence file (section 12). It is a later plan, not a route this plan's pull requests must pass.

(e) Inputs of each check this plan defines.
- Loader K02 entry (3A.2): the keys and literals are constants in the reader; the item comes from the file's `id`, which the loader already requires to equal the requested inventory ID (`DefinitionReader.cs`, `scenario_id_mismatch`), and the configuration names from the fixed set C0, C1. No expected value is read from the entry it judges.
- Chart schema rule (3A.5): it admits `consumer_cpu_limit_millicores` only when `scenario_id` is `K02` and `runtime.mode` is `consumer-subject`, both read from the values file it judges. The rule only permits a key; a values file with K02, a subject mode and the key is exactly the accepted shape, and every other combination is rejected (M13). `phase.py` builds `scenario_id` and `mode` from `phase.json` and its own mode argument, not from the limit (3B.1).
- `values` refusal (3B.1): reads the phase's scenario from `phase.json` and the mode from its argument, independent of the limit it judges.
- The smoke's evidence shapes (3B.4) judge nothing; they cut and enumerate.

### 11. Open questions for Hari

1. CPU-bound processing: what "for the profile's processing delay" (ADR-022 Amendment 3) measures. Recommended: CPU time, as 3A.3 pins: the subject computes until the process has used 200 ms of CPU per message, so a throttled subject takes longer per message and its backlog grows, as a real CPU-bound consumer would (inference). Alternative: elapsed time: the subject spins for 200 ms of wall-clock time whatever CPU it gets, so throttling never slows its processing and only the client's own threads feel the limit. The choice changes 3A.3, R1-5, M5 and M6.
2. Candidate limits and trials: recommended four trials, one each at 1500 m (the chart's limit, C0), 400 m, 200 m and 100 m, in that order. Basis: the estimate of 3B.3 (about 0.4 core of demand; not measured). Alternative: other limits, or two trials per limit (each added trial adds about 10 minutes, estimate).
3. The dispatches of 3D: `scenario-rehearsal.yml` with `scenario` K02 (cap 2, no Azure), then `k02-cpu-smoke.yml` on `main` with `confirm_cpu_smoke` true, once, after the rehearsal passed on the same commit. The approval of this plan names them, so it needs Hari's thumbs-up (docs/agents/factory.md "Item lifecycle" step 3). Environment time, estimate dated 2026-12-15: about 1 to 1.5 hours. Basis: the C14 fencing smoke run [48487255371](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/48487255371), whose `smoke` job took 24.1 min and `stop` job 0.9 min for three trials of at most 150 s of observation each (job start and end times from the REST API, computed by script), plus four trials of about 10 minutes here. Worst case bounded by the job's 360 minutes.
4. Accept deployment assumption D1 by name: the container's cgroup is at `/sys/fs/cgroup` on the `workload` pool. Recommended: accept; the smoke's `cgroup_v2` and `cpu_max` keys show it, and a failure costs only a smoke whose resource keys are null.
5. Load for K02: recommended: keep `profiles/c01-consumer.yaml` (4 attempts per second for 150 s, 200 ms processing), so K02 is comparable with the C-series consumer items and C1 is chosen against that load. Alternative: a K02 profile with a heavier load, which needs a new profile file and its plan.
6. Two plans or one: recommended as this plan does: the smoke plan now, the K02 scenario plan (C1, verifier, workflow, scenario rehearsal, expected outcome) after the smoke. Alternative: one plan for both, approved once, with C1 chosen after the smoke by a rule written now; that rule and the expected outcome would be fixed before any K02 data exists.
7. Accept deployment assumptions D2 and D3 by name (section 7): that `Environment.CpuUsage` counts the process's CPU time under throttling, and that the worker is the only CPU consumer in its container's cgroup. Recommended: accept both; neither can be shown before the smoke, and the smoke's own numbers show a violation of either (processing durations that do not grow with `throttled_usec`, or CPU use well above the processed rows' demand).

### 12. Deferred work

- The K02 scenario plan. Evidence: decision 7680251244 point 5 (C1 from a smoke); the issue body's split entry. On the verdict path: yes. Why deferral is permitted: C1, the verifier's evidence keys and the expected outcome depend on the smoke's facts (section 1, "Reading taken"); writing them before is the preventable rework this plan avoids, not preparation that could be done earlier. Responsible: a new `plan-pr` session on #922, started by the control session once the smoke evidence exists. Execution stage: after the smoke dispatch of 3D. Prerequisites: the three pull requests merged and the smoke artifact downloaded. Its scope, from ADR-022 Amendment 3 and this plan: the subject CPU limit per configuration in `scenarios/K02/scenario.yaml` and the loader; `phase.py` passing it from the scenario; `SCENARIOS`, `scenario.yml`, `check-offline.sh`, `consumer_repeat.py`, `archive.py` and `archive_pack.py` admission; the verifier (admission, limits fidelity against `cpu_max`, eviction, resource and heartbeat evidence keys, with the mutation route); the scenario rehearsal replacing the smoke rehearsal of 3B.6; the expected outcome. Completion evidence: that plan's approval. Gate it blocks: the K02 dispatch and verdict.
- Heartbeat-related statistics (the K02 note's "heartbeat-related statistics"). Not collected by the smoke; the K02 scenario plan decides how the run records them. On the verdict path: yes; deferral permitted because the smoke chooses only C1. Same responsible session and gate as above.

### 13. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope of this plan: any file outside section 2, any key, value, literal, error code, order or bound pinned in section 3, a test's literal values in section 6, or a protected path beyond those named. It also stops when A3 reports a target re-measurement (3A.8), and when a fixture change is needed that the standing fixture rule (section 5) does not cover.

### 14. Size estimate

Estimates, dated 2026-12-15, from the C02 and C14 smoke pull requests' scope, not measured:
- `k02-member`: about 900 changed lines in about 30 files (worker and reader about 300, loader about 80, chart about 40, tests about 450, docs about 30).
- `k02-smoke-script`: about 1100 changed lines in 7 files (module about 450, its tests about 500, phase.py and rehearsal.py about 80, docs about 70).
- `k02-smoke-workflow`: about 450 changed lines in 12 files (workflow about 260, tests about 150, lists and docs about 40).

## Reading list

```reading-list
base dc4cbb9bcf27b7f67f37eb8d448e2308b1b6030c
change infra/scripts/phase/k02_cpu_smoke.py
change infra/scripts/phase/rehearsal.py
change infra/scripts/phase/tests/test_k02_cpu_smoke.py
change infra/scripts/phase/tests/test_rehearsal.py
change docs/operations/k02-cpu-smoke.md
change docs/operations/rehearsal.md
section infra/scripts/phase/k02_cpu_smoke.py symbol Smoke.read_record
section infra/scripts/phase/k02_cpu_smoke.py symbol Smoke.await_readiness
section infra/scripts/phase/k02_cpu_smoke.py symbol Smoke.read_object
section infra/scripts/phase/k02_cpu_smoke.py symbol Smoke.final_read
section infra/scripts/phase/k02_cpu_smoke.py lines 1-92
section infra/scripts/phase/rehearsal.py symbol Emulator.blob
section infra/scripts/phase/rehearsal.py lines 250-260
section infra/scripts/phase/phase.py symbol Phase.run
section infra/scripts/phase/phase.py symbol Phase.download_blob
section infra/scripts/phase/phase.py lines 70-75
section infra/scripts/phase/c06_static_smoke.py symbol Smoke.readiness_condition
section infra/scripts/phase/c06_static_smoke.py lines 40-70
section infra/scripts/phase/consumer_repeat.py lines 1490-1515
section src/Parchwell.Enrichment/ConsumerProcessing/BlobConsumerRecordStore.cs lines 1-70
section scenarios/K02/scenario.yaml lines 1-41
section infra/scripts/phase/tests/test_k02_cpu_smoke.py lines 123-195
section infra/scripts/phase/tests/test_k02_cpu_smoke.py lines 439-448
section infra/scripts/phase/tests/test_k02_cpu_smoke.py lines 520-535
section infra/scripts/phase/tests/test_consumer_repeat.py lines 70-92
section infra/scripts/tests/test_phase_bridge.py lines 1-9
section .github/workflows/dotnet-verification.yml lines 404-410
section docs/operations/k02-cpu-smoke.md heading K02 CPU smoke
section docs/operations/k02-cpu-smoke.md heading Trials and bounds
section docs/operations/k02-cpu-smoke.md heading Evidence file
section docs/operations/rehearsal.md heading The runner
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory.md heading Item lifecycle
section docs/agents/factory.md heading Act or ask
```
