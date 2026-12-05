Revision: 3

Changes since revision 2 (`dafcbcf636851a308213d242e78a67fdc7ff43ae`), applying Hari's [decision 7438691182](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7438691182) (`Confirmation: thumbs-up required`; `scripts/decision-log.py --issue 651` reports his thumbs-up, exit 0) on [check 7438452117](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7438452117) and [handoff 7438464987](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7438464987):
- Points 1, 2 and 4: Q1 (a), Q2 (a), Q4, Q5, Q6 with loop threshold 2 and the "induced" wording, Q7, Q8, Q9 and Q10 are recorded as answered (section 11a); section 11 is `None`.
- Point 3: a new gate in section 2, 3.11 and section 12: no Azure dispatch until the full local rehearsal under #736 has run both redesigned configurations and each produced a counted repeat.
- Point 5: the deployment assumptions are accepted (section 7), and D-C1-2 names how it is confirmed before the dispatch.
- Point 6: check 7438452117 finding 1 fixed with the recommended pod-time evidence and stop-length bounds 10.0 s and 20.0 s (P2, P3, P5, P6, W8, W9); finding 2: Hari merges `c04r-workflow` as a rule of this plan (section 2).
- Point 7: P2-1 to P2-7 of check 7438452117 written in (6.1, 2.2, P3, P6, W4, 3.8).
- Point 8: the mutation campaign is approved at its estimated size (Q7).
- Base commit moved to the current `main`; the three commits between the two bases change only the mutation sizing workflow, its document and copy, and `c5_sizing_rows.py` with its test, none of which this plan cites or changes.

This revision changes a gate, the workflow contract and the open questions, so it is design-changing and gets a fresh check.

It plans a redesigned C04 run for one more dispatch, as options for Hari with a recommendation each. It does not change the approved c04-run plan (`items/651/plan-c04-run.md`, revision 4 at `dbc7b9c598d9a32b65754a63dc3779be80a3f374`), whose five pull requests are merged.

# c04-redesign: a C04 run whose C0 repeats can be counted and whose C1 subject is made to time out

The C04 run of 2026-12-05 counted no C0 repeat and saw no rebalance in C1, so H1 is inconclusive and the verdict is likely `untestable`. This plan proposes three pull requests that would let one more dispatch count C0 and test the guidance's "no error during constant rebalancing" claim: a longer C04 load, a workflow-induced pause of the C1 subject longer than its session timeout, and the expected outcome that describes both. Every policy value, the expected outcome, the blueprint amendment, the mutation campaign and the dispatch are Hari's decisions (section 11); the plan decides none of them.

Base commit: `main` at `27e8dc70825ed79bee03b54bbc0663f92d7070a0`. Every repository citation below is read at that commit unless another ref is named. Readers of section 9 checked the code; the planning session checked each claim it relies on against the cited lines.

## 1. Goal and authority

Goal. After the three pull requests merge and the mutation acceptance campaign passes, one dispatch of `.github/workflows/scenario.yml` with scenario `C04` runs five C0 repeats that the verifier can mark `complete_valid`, and five C1 repeats in which the subject's process is stopped twice for 15 s at `session.timeout.ms` 6000, so the witness's rebalance count can reach the loop threshold and H3 can be judged. No pull request dispatches anything or publishes a result.

What the last run showed (run [47503551219](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/47503551219), head `51af6c28`):
- C0: every repeat `incomplete`, reason `consumer_commit_frontier_short`, because 15 or 16 of 32 partitions had no committed offset ([diagnosis 7437798334](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7437798334)). Section 3.1 gives the cause from the load schedule.
- C1: every repeat `complete_valid`, and every member's `rebalance_events` is `{"assigned":0,"revoked":0,"lost":0}` with `member_consumer_errors` 0 in all five repeats (artifact `c04-C1-candidate-47503551219-1`, `candidate.json`, read in this session). No repeat meets "witness revoked + lost >= 2". Nothing induced a time-out, so a loop could appear only by chance.

Authority, in creation order (decision log `python3 scripts/decision-log.py --issue 651`, exit 0, read 2026-12-05):
- The issue body of #651: split entry 4 of #597; two configurations only; the 20 minute environment wait before every job; the expected outcome, every verdict rule, the workflow change, every policy value or timeout and every dispatch not named by an approved plan are Hari's.
- Decisions [7406390957](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7406390957), [7406395627](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7406395627) (thumbs-up reported) and [7406982569](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7406982569) (thumbs-up reported): Q2 kill count 20, Q3 three subject instances, Q4 subject 6000 and witness baseline 30000, Q5 expected-outcome rules, Q6 the C0 budget, Q10 end confirmation; the #597 standing rule adopted on #651 (a revision whose newest fresh check states `Blocking findings: none` with open questions `None` is approved; point 3 of that rule still sends scope, money, dispatches, expected outcomes, thresholds, time limits and workflow changes to Hari).
- [Approval 7407399371](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7407399371) of the c04-run plan, and decisions 7409767478, 7411053483, 7418934071, 7419683939, 7420945062, 7421973120, 7423114177, 7425773824, 7432897135, 7433810007 and 7433942021 on its implementation and mutation route. This plan changes none of them.
- [Decision 7437844333](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7437844333): no further C04 dispatch now; the verdict work proceeds on run 47503551219's C1 repeats with H1 inconclusive; whether a redesigned run "(a C0 design that can reach `complete_valid`, and an induced delay for C1) is worth one more dispatch is decided after the verdict reads the C1 counts. It is not approved here." This plan therefore proposes, and does not assume, that dispatch (section 11, Q8).
- [Decision 7438691182](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7438691182) (thumbs-up reported): Hari's answers to this plan's revision 2 handoff; section 11a.
- Not authority: the control session's prompt for this plan relays that Hari "has said the scenario needs a redesign", and its message adding the local-rehearsal option (issue #736). Neither is a recorded decision.

Evidence, not authority: [issue #736](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/736) body (a proposed local rehearsal gate; its label is on that issue, not this one).

## 2. Scope

An ordered set of three pull requests under docs/agents/factory.md "Item lifecycle" step 3 "Split by scope", for the recommended answers of section 11. Merge order: `c04r-design`, `c04r-workflow`, `c04r-expected`. Gate (Q10): implementation starts only after Hari answers Q8, and no pull request of this plan merges before the verdict pull request for run 47503551219 (#597 split entry 7) merges, because that verdict reads `scenarios/C04/expected.yaml`, the C04 definition and the latest mutation run as they are now (docs/agents/factory.md "Evidence pack", lines 197 and 209). A second gate (decision 7438691182 point 3): the dispatch of Q8 does not run until the full local rehearsal under #736 has run both redesigned configurations, C0 and C1 (with a Toxiproxy or pause-induced eviction for C1), and each produced a repeat the verifier counts (3.11). `c04r-design` (docs/blueprint.md and three csproj files) and `c04r-expected` (`expected.yaml`, label `verdict`) touch Hari-only paths. `c04r-workflow` touches none (docs/agents/factory.md "Ruleset"), but as a rule of this plan Hari merges it too, because it sends signals inside the Azure dispatch (decision 7438691182 point 6); its implementer does not enable auto-merge or merge it. If Hari picks another option in section 11, the plan is revised before implementation.

### 2.1 Pull request 1: `c04r-design` (branch `claude/651-c04r-design`)

Files allowed to change:
1. `docs/blueprint.md`: ADR-022 "Amendment 1", the two bullets of 3.4 only; ADR-020, the one sentence of 3.4 only.
2. `scenarios/profiles/c04-consumer.yaml` (new, 3.2).
3. `scenarios/C04/scenario.yaml` (3.3).
4. `src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs` and the contract record it fills in `src/Parchwell.Scenarios/Contracts/` (3.5).
5. `src/Parchwell.Enrichment/Parchwell.Enrichment.csproj` line 18, `src/Parchwell.LoadGen/Parchwell.LoadGen.csproj` line 35, `src/Parchwell.Verifier/Parchwell.Verifier.csproj` line 35: one `Content` entry each for the new profile, beside the `c01-consumer.yaml` entry.
6. `docs/operations/scenario-contract.md`: the C04 shape prose (line 151), the literal table (lines 169 to 172, and line 155, which splits into "`window_ms`, C03, C10, C01, C18 and C06 | `360000`" and "`window_ms`, C04 | `420000`", with new rows "`pause.after_start_line_ms`, C04, C1 | `[60000, 150000]`" and "`pause.duration_ms`, C04, C1 | `15000`"), check 4 (line 183), check 6 (line 185, whose C04 clause ends "and the C1 entry exactly `subject_instances`, `debug` and `pause`, a mapping with exactly `after_start_line_ms` and `duration_ms` (`consumer_processing_shape`, ...)") and check 7 (line 186, which gains "for C04 C1, `pause.after_start_line_ms` the flow sequence `[60000, 150000]` and `pause.duration_ms` the plain scalar `15000` (`consumer_processing_literal`, path `consumer_processing.configurations.C1.pause.<field>`)").
7. Tests: `tests/Parchwell.Scenarios.Tests/C04ConsumerProcessingDefinitionTests.cs`, `tests/Parchwell.Scenarios.Tests/ConsumerProcessingDefinitionTests.cs`, the Enrichment and Verifier plan-source tests that load C04 (`tests/Parchwell.Enrichment.Tests/ConsumerProcessing/ScenarioKillPlanSourceTests.cs`, `tests/Parchwell.Verifier.Tests/Consumer/ScenarioRebalanceVerificationPlanSourceTests.cs`), one new LoadGen test file `tests/Parchwell.LoadGen.Tests/Host/C04LoadScheduleTests.cs`, and one new verifier test file `tests/Parchwell.Verifier.Tests/Consumer/ConsumerC04RedesignJudgementTests.cs` (6.1).
8. `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, only as `renew` writes it (3.6).

### 2.2 Pull request 2: `c04r-workflow` (branch `claude/651-c04r-workflow`)

Files allowed to change: `infra/scripts/phase/consumer_repeat.py`, `infra/scripts/phase/archive.py`, `infra/scripts/phase/archive_pack.py` (only where it lists the subject's files, if it does), `docs/operations/archive-smoke.md` line 113 (its C04 sentence gains "In C1 it reads the subject's `pause.json` and archives it as `consumer_pause`."), `infra/scripts/phase/tests/test_consumer_repeat.py`, a new `infra/scripts/phase/tests/test_c04_pause_scripts.py` (W8), the archive tests under `infra/scripts/phase/tests/` that cover `pod-stop.json`, and `docs/operations/consumer-workflow.md` (lines 42, 60 and the C04 rows).

### 2.3 Pull request 3: `c04r-expected` (branch `claude/651-c04r-expected`, label `verdict`)

Files allowed to change: `scenarios/C04/expected.yaml`, with exactly the changes of 3.8, which Hari decided (decision 7438691182, Q6).

### 2.4 Paths that must not change

Every file under `src/Parchwell.Verifier/` except `Parchwell.Verifier.csproj`, which changes only as 2.1 item 5 states (no verifier source change; in particular the mutation targets `VerifyRun/Consumer/Judgement/ConsumerJudgement.cs`, `Judge/ConsumerPhaseEvidence.cs`, `VerifyRun/Consumer/ConsumerRepeatExtension.cs`, `VerifyRun/VerifyRunHandler.cs`, `Judge/PhaseJudge.cs`); `src/Parchwell.Enrichment/ConsumerProcessing/` (no worker change); `src/Parchwell.Kafka/`; `scenarios/profiles/c01-consumer.yaml` (shared by C01, C06 and C18); every other scenario's files; `.github/workflows/` (no workflow file changes; the pause lives in `infra/scripts/phase/`); `charts/`; `infra/` outside `infra/scripts/phase/`; `tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py`, `c5_runtime.py` and `c5_campaign.py`; everything under `results/`.

## 3. External contracts

### 3.1 Why C0 cannot complete today, and the condition a redesign must meet

The verifier's completion rule (`ConsumerJudgement.cs` line 103; docs/blueprint.md line 780) needs, for every partition with start below end, a committed offset at or beyond the end. The members store offsets after processing and auto-commit every 5000 ms (`BaselineSettingsCatalog.cs` lines 179, 181, 183), and reset to `latest` when a partition has no committed offset (line 185; S8). So a partition passes only if, after its last change of owner, either a commit existed before that change or a message arrives while the new owner holds it and that owner commits it before its window ends.

The load schedule is deterministic (reader report, `src/Parchwell.LoadGen/Run/Workload/WorkloadGenerator.cs` lines 135 to 150): document N has key `tenant01-dN`, its five events are due at N times 1.25 s plus 0, 0.25, 0.5, 0.75 and 1.0 s, and all five go to partition `crc32(key) % 32` under `partitioner` `consistent_random` (`BaselineSettingsCatalog.cs` line 113; the same CRC-32 helper is in `tests/Parchwell.LoadGen.Tests/Host/C03AdmissionTests.cs` lines 117 to 127, whose assertions at lines 160 to 183 the script below reproduces). Computed by script (`arrivals.py`, section 8 A6), not measured:
- With the 150 s stage, the latest document on partition 24 starts at 100.0 s, the earliest "last document" of any partition; no partition receives a document starting after 148.75 s.
- In run 47503551219, the witness took partitions 0 to 15 between 179.5 s and 189.8 s after the load generator's container started (reader script over `c04-C0-pods-47503551219-1`; 56.0 to 56.8 s after the third kill). The load had ended 26.5 to 37.8 s earlier. So every subject partition without a commit was reset to its end and never committed, which matches the 15 or 16 partitions at -1001.

The condition C0 must meet is therefore: the last ownership change of every partition comes before a document arrives on it, with margin, and the witness can process and commit that document before its window ends.

### 3.2 Exact content of `scenarios/profiles/c04-consumer.yaml` (recommended Q1 a)

```yaml
schema_version: 1
id: c04-consumer
seed: 1402
tenants:
  - {id: tenant01, weight: 1}
documents_per_burst: 2000
payloads:
  uploaded:
    - {size_bytes: 1024, weight: 1}
  ocr-started:
    - {size_bytes: 1024, weight: 1}
  ocr-finished:
    - {size_bytes: 150000, weight: 99}
    - {size_bytes: 900000, weight: 1}
  classified:
    - {size_bytes: 1024, weight: 1}
  indexed:
    - {size_bytes: 1024, weight: 1}
stages:
  - {id: steady4, offered_attempts_per_second: 4, duration_seconds: 330}
consumer:
  processing_delay_ms: 100
```

It differs from `c01-consumer.yaml` only in `id`, `duration_seconds` (150 to 330) and `processing_delay_ms` (200 to 100). The first 150 s of the schedule are identical to the last run's, because the key and due-time sequence depends only on the ordinal (3.1).

### 3.3 Exact content of `scenarios/C04/scenario.yaml`

Lines 1 to 33 unchanged except line 8, which becomes `profile: profiles/c04-consumer.yaml`. Lines 34 to 44 become:

```yaml
consumer_processing:
  window_ms: 420000
  completion_deadline_ms: 30000
  configurations:
    C0:
      kill_count: 20
      subject_instances: 3
      debug: cgrp
    C1:
      subject_instances: 1
      debug: cgrp
      pause: {after_start_line_ms: [60000, 150000], duration_ms: 15000}
```

`fault.live` and `fault.component` stay `{kind: none}`: the loader rejects any live fault on a consumer-processing item (`ConsumerProcessingDefinitionReader.cs` lines 112 to 116), and the pause is a consumer-processing declaration of the subject's configuration, as `kill_count` is.

### 3.4 Blueprint text (`c04r-design`)

ADR-022 "Amendment 1", after the bullet "Crash in sequence." (line 822), a new bullet:

"- Pause. In C04's C1 the workflow stops the subject's process twice for a fixed time longer than the subject's `session.timeout.ms` and shorter than the witness's: it sends SIGSTOP to the worker process through `kubectl exec` into the subject's container at each declared time after the start line, and SIGCONT after the declared duration. The pause is a workflow action, like C18's pod delete; the worker sends no signal and changes no behaviour. A repeat in which any SIGSTOP or SIGCONT did not succeed has no verifier result (reason `consumer_pause_failed`). The rebalances that follow are induced; C04 does not claim that a low session timeout causes a loop without a stall."

ADR-020 line 648, the sentence "Workflows own Terraform, AKS credentials, Helm, Kubernetes Job execution, pod logs and pod JSON." becomes "Workflows own Terraform, AKS credentials, Helm, Kubernetes Job execution, pod logs and pod JSON, and, for C04's C1 only, the timed SIGSTOP and SIGCONT of the subject's worker process through `kubectl exec` (ADR-022 Amendment 1, "Pause")."

No other blueprint text changes. Section 12's C04 rows stay (section 11, Q5).

### 3.5 Loader contract

- `window_ms` is `420000` for C04 and stays `360000` for C01, C03, C06, C10 and C18 (today one literal for all, `ConsumerProcessingDefinitionReader.cs` lines 10 and 56 to 57). Any other value gives the existing `consumer_processing_literal` error, whose message names the item's value: "The window must be 420000 milliseconds." for C04, unchanged text for the others. The definition carries the item's value.
- `pause` is admitted only under C04's `C1`. C04's configuration check (lines 241 to 252) then expects exactly `subject_instances`, `debug` and `pause` in C1; a missing or extra field gives the existing `consumer_processing_shape` error, with its message extended to name `pause` in C1. Inside `pause`, any field other than `after_start_line_ms` and `duration_ms` is `consumer_processing_shape`; a list other than `[60000, 150000]` or a duration other than `15000` is `consumer_processing_literal` ("The pauses must start 60000 and 150000 milliseconds after the start line." and "The pause must last 15000 milliseconds."). `pause` under C04 C0 is `consumer_processing_shape`; under any other item, the item's own shape check rejects it as today. The definition exposes the pause (two start offsets in ms and one duration in ms) to the workflow's tests; no worker or verifier reads it.
- `docs/operations/scenario-contract.md` states both rules once; `consumer-workflow.md` cites it.

### 3.6 Mutation qualification

`scenarios/C04/scenario.yaml`, `scenarios/profiles/*.yaml`, the `src/Parchwell.Scenarios` sources and the verifier test files are shared mutation inputs (`tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, `shared_inputs`); no target source changes (2.4). The implementer runs `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base BASE_SHA --head HEAD_SHA --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`; if it reports the change relevant, `renew --head HEAD_SHA --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json --basis "C04 redesign (issue 651, items/651/plan-c04-redesign.md): a C04-only profile and window, a C1 pause declaration and tests; no verifier target source changes. The consumer measurements it keeps are those of items/650/plan-c06-run.md at issues/650#issuecomment-7305212763 and of items/651/plan-c04-run.md at issues/651#issuecomment-7425773824."`, commits what it writes, and runs `check` again, which must report `qualified`. A target re-measurement is a stop (section 13). After `c04r-design` merges, mutation acceptance needs a passing campaign on `main` (docs/agents/factory.md "Evidence pack", line 209) before any C04 evidence pack that includes this change is published (section 11, Q7).

### 3.7 Workflow contract (`c04r-workflow`)

For C04 phase C1 only. C0 and every other scenario keep today's order; `test_c04_c1_generic` (`test_consumer_repeat.py` lines 1613 to 1621), which asserts C04 C1 runs no extra command, change to assert exactly the commands below.
- P0. Prepare. Before the start line, read the subject's pod as `stop_prepare` does (`consumer_repeat.py` lines 453 to 485): exactly one Running pod of the subject Job, its name and uid recorded.
- P1. Schedule. When the start line returns complete, record `start_line_returned_at` (UTC) and schedule pause k (k = 1, 2) at `start_line_returned_at` plus `PAUSE_AFTER_START_LINE_SECONDS` = (60, 150), on one thread started beside the load generator, as `stop_schedule` and `stop_delete` do (lines 487 to 504, `wait_until` lines 445 to 451). The constants equal the scenario's `after_start_line_ms` divided by 1000, and `PAUSE_SECONDS` = 15 equals `duration_ms` divided by 1000; a test loads `scenarios/C04/scenario.yaml` and asserts both.
- P2. Stop. At each scheduled time: `kubectl exec -n parchwell <pod> -c enrichment-consumer --request-timeout=30s -- bash -c "$STOP_SCRIPT"` with a 60 s bound, where `STOP_SCRIPT` is a module constant with exactly this text:

  ```bash
  m=""
  for d in /proc/[0-9]*; do
    p=${d#/proc/}
    [ "$p" = "$$" ] && continue
    IFS= read -r -d '' a0 < "$d/cmdline" 2>/dev/null || continue
    [ "${a0##*/}" = "Parchwell.Enrichment" ] && m="$m $p"
  done
  set -- $m
  [ "$#" -eq 1 ] || exit 3
  echo "$1"
  date +%s.%N
  kill -STOP "$1"
  ```

  It matches only a process whose first `cmdline` field (its program) has the basename `Parchwell.Enrichment`; the exec's own `bash` has first field `bash`, so it cannot match. Zero or several matches exit 3. Record the send time, exit code, printed PID and printed pod time (seconds since the epoch, the pod's clock, taken just before the signal).
- P3. Resume. `PAUSE_SECONDS` after P2's send time, whatever P2's exit code (a stop may have taken effect even if the exec failed), `kubectl exec ... -- bash -c "$CONT_SCRIPT" _ <pid>` with the same bounds, where `CONT_SCRIPT` is exactly:

  ```bash
  IFS= read -r -d '' a0 < "/proc/$1/cmdline" || exit 3
  [ "${a0##*/}" = "Parchwell.Enrichment" ] || exit 3
  date +%s.%N
  kill -CONT "$1"
  ```

  When P2 printed no PID, the CONT exec runs `STOP_SCRIPT` with `-STOP` replaced by `-CONT` (constant `CONT_ANY_SCRIPT`). If it fails, retry it at most twice more, 5 s apart. Record each attempt with its send time, exit code and printed pod time. The stop length of a pause is the first successful CONT's pod time minus the STOP's pod time, both on the pod's clock. A retried CONT only resumes the process; its stop length is above 20 s, so the pause is `pause_failed`.
- P4. Join. The thread is joined after the load generator returns and before S6, as the stop thread is (lines 399 to 400). Its worst case (two waits, two bounded exec pairs with retries) is added to `worst_case_seconds(scenario, phase="C0")`, which gains a `phase` keyword defaulting to `"C0"` so that `test_worst_case` keeps its C0 value, as `max(loadgen_ends, pause_thread_ends)` for `("C04", "C1")`; `budget("C04", "C1")` keeps (7200, 5100) unless that sum exceeds 5100, in which case the implementer stops (section 13).
- P5. Evidence. `pause.json` beside the subject's other files: a closed object with exactly `dialect` (`"c04_pause"`), `pod`, `pod_uid`, `start_line_returned_at`, `pauses` (a list of exactly two objects, each with exactly `index`, `scheduled_at`, `stop_sent_at`, `stop_exit_code`, `pid`, `stop_pod_time` (number or null), `stop_length_seconds` (number or null), `cont_attempts` (a list of objects with exactly `sent_at`, `exit_code` and `pod_time` (number or null))), and `outcome` (`"complete"`, `"pause_failed"` or `"not_run"`). Times are ISO 8601 UTC strings or null.
- P6. Gate. WHEN `outcome` is `pause_failed` (any STOP exit code not 0, no successful CONT within three attempts, a stop length below 10.0 s or above 20.0 s, a missing pod time, or P0 found no single Running pod; once a pause fails, the later pause does not run and its entry has null times; when P0 fails, the start line, load generator and members still run, no exec is sent, and `pause.json` is written with `outcome` `pause_failed` and null pod and times), THEN verify is `not_attempted` with reason `consumer_pause_failed`, the subject Job is deleted and confirmed as at the end of a repeat, and later repeats still run. The workflow is the enforcer of the ADR text in 3.4, as it is for C0's end confirmation.
- P7. Archive. `archive.py` admits `pause.json` for C04 C1 subject destinations with its closed keys, as `read_pod_stop` admits `pod-stop.json` (lines 1735 and 1848 to 1849), under artifact kind `consumer_pause`; any other key or dialect is `InvalidArchiveConfig`.

### 3.8 `scenarios/C04/expected.yaml` changes (decided: decision 7438691182, Q6)

Changes against `main`, each a replacement of the named block's text; every other line unchanged:
- `assessment_rules.evidence`: "360000 ms window" becomes "420000 ms window".
- `assessment_rules.low_timeout` becomes: "In C1 one subject instance runs session.timeout.ms 6000 and heartbeat.interval.ms 3000; the witness runs the baseline, session.timeout.ms 30000. Neither is killed. The workflow stops the subject's process with SIGSTOP for 15 s at 60 s and again at 150 s after the start line returns, then resumes it with SIGCONT. 15 s is longer than the subject's session timeout and shorter than the witness's. A repeat whose pause did not succeed has no verifier result."
- `verdict.untestable_when` becomes: "H3 is not_tested, because no counted C1 repeat showed a rebalance loop although the subject's process was stopped twice for 15 s at session.timeout.ms 6000."
- `verdict.text_must_state`, the item "The workload is synthetic and its load lasts 150 s, the same as C01's." becomes "The workload is synthetic: 4 messages per second for 330 s with a 100 ms processing delay, longer and faster than C01's 150 s at 200 ms, so that every partition receives messages after the last restart."
- `verdict.text_must_state` gains: "The rebalances in C1 were induced by stopping the subject's process; the run does not show that a low session timeout alone causes a self-sustaining loop." and "A process stop is not a platform or VM freeze; inventory item K08 is not tested."
- `sources` gains `https://github.com/confluentinc/librdkafka/blob/v2.16.0/CHANGELOG.md`.

Hari chose loop threshold 2 with the "induced" wording (decision 7438691182 point 2), which is the text above; H2's threshold and H3's question stay. If the verdict pull request for run 47503551219 changes `untestable_when` or `text_must_state` before `c04r-expected`, these replacements are rebased on that text, and A2 compares against Hari's decided text (decision 7438691182 point 7).

### 3.9 C0 per-repeat timeline walk (decided design)

Times from the load generator's container start t0 unless stated. Observed values are from run 47503551219 (reader timeline script over the C0 pods artifact); the rest are estimates labelled so. Each row names the verifier rule it meets, with `ConsumerJudgement.cs` lines unless another file is named.

| Step | Time | Rule met |
|---|---|---|
| Witness and instance 1 start, register, subscribe; window starts at subscribe (`ConsumerProcessingWorker.cs` lines 66, 73) | t0 minus 21 to 32 s (observed) | One witness and S registrations (lines 32 to 36) |
| Start line; snapshot's two reads in the start-line Job (`StartLineHandler.cs` line 44) | t0 minus 7 to 13 s (observed) | `ValidStart`: two start members, each partition held by exactly one, no partition event between the reads (lines 82 to 84, 159 to 168) |
| Instance kills at 20th message; workflow confirms each end before the next instance | about t0 + 11, + 63 to 73, + 123 to 133 s (observed; the first 150 s of schedule are unchanged) | Each subject instance ends at its only `kill_intent`, with 19 processed rows and no completion (lines 76 to 77); order by `RegisteredUtc` (lines 42 to 51) |
| Witness assigned 0 to 31, no further rebalance | t0 + 179.5 to 189.8 s (observed) | `restart_rebalance` for instances 2 and 3 (lines 315 to 325); counted only when complete_valid (lines 120, 139) |
| Every partition receives a document while the witness holds it | last documents start 275.0 to 329 s (computed, D5); margin over the latest observed takeover 85.2 s (computed) | Precondition of completion (3.1) |
| Witness keeps up alone | 4 messages/s offered; at 100 ms processing the witness's capacity is above 4/s (inference: the observed rate bound after takeover was 3.75 to 8.25 per s at 200 ms) | Processed rows inside [start, end) and joined to the ledger (lines 63, 65) |
| Load ends | t0 + 330 s | End line read by the verifier after the load (`VerifyRunHandler.cs` line 124 anchors the completion deadline at the high-watermark read) |
| Witness window ends, closes, commits, writes completion | at least t0 + 388 s: window 420 s from a subscribe no earlier than the witness container start, which was 21 to 32 s before t0; the load ends about t0 + 332 to 333 s (the 2 to 3 s load generator overhead beyond its stage, observed, added to 330 s); margin at least 55 s (script `margin.py` over the five repeats' pod times; estimate) | Witness ends with completion and no `kill_intent` (lines 76 to 77); final commit recorded and equal to the broker's value (lines 100 to 102) |
| Verify reads group offsets within 30 s of its end-line read | after the witness Job ends (`consumer_repeat.py` S7 then verify) | Not `consumer_completion_deadline` (line 95); every non-empty partition's committed offset at or beyond its end (line 103) |
| `rebalance_events` boundary B | earliest registration + 420 s, before every member's final close (close is at its own subscribe + 420 s, after its registration) | Final close not counted (line 302) |

Can a repeat be counted? Yes, under these conditions, each listed as a deployment assumption (section 7): the takeover stays before 275 s (D-C0-1), the witness drains the backlog of its revoked periods before its window ends (D-C0-2), and the instance cycle is unchanged by the faster processing (D-C0-3). Partitions reset to `latest` at an ownership change lose the messages in between; those are `committed_never_processed` and appear on the finding line, not as incompleteness. With all five repeats complete_valid, J3 sees the three C0 subject keys (`ConsumerPhaseEvidence.cs` lines 110, 228) and `j10_consumer_counts_unavailable` is not set (lines 358 to 375).

### 3.10 C1 per-repeat timeline walk (decided design)

| Step | Time | Rule met |
|---|---|---|
| Subject and witness register; start line and snapshot | as C0 | Two registrations; `ValidStart` |
| Load starts | 7 to 13 s after the start line returns (observed in C0 of the last run; inference for C1) | |
| Pause 1: SIGSTOP at start-line return + 60 s, about t0 + 47 to 53 s | | First pause after the snapshot's second read, so no partition event between the reads (D8) |
| Broker removes the subject 6 s after its last heartbeat; witness rejoins and is assigned 0 to 31 (eager: witness revoked, assigned) | about t0 + 53 to 62 s (inference from S6 line 131) | Witness rows counted after its first `assigned` row (lines 309 to 311) |
| SIGCONT 15 s after SIGSTOP; the subject finds its session timed out, its member id is reset, its assignment is marked lost and revoked (S9), it records `lost`, rejoins; witness revoked and reassigned 16 to 31 | about t0 + 62 to 68 s, rebalance done within tens of seconds (inference) | `lost` accepted by the codec (`ConsumerArtifactCodec.cs` line 55); offsets of a lost assignment are never committed (S9), so no stale commit |
| Pause 2 at start-line return + 150 s | about t0 + 137 to 143 s, last rebalance before about t0 + 203 s (estimate, using the 45 s worst rebalance pause seen in C0) | Same as pause 1 |
| Every partition receives a document after the last ownership change | last documents 275.0 to 329 s (D5); margin at least 72 s (estimate) | Precondition of completion (3.1) |
| Subject processes to its window end, closes, writes completion; the window is monotonic, so the 30 s of stops count against it (inference) | subject window end at least t0 + 388 s (as the witness's, 3.9) | C1 subject: no `kill_intent`, completion receipt (lines 76 to 77) |
| Commits: any commit the subject recorded as failed is excluded; the broker's final value comes from a later recorded commit, because every partition gets a document after the last ownership change | | Commit agreement (lines 100 to 102) |
| Witness and subject final commits at or beyond end | after load end at t0 + 330 s | Frontier (line 103) |
| H2 and H3 | witness revoked 2 per pause, so 4 (inference); loop threshold "witness revoked + lost >= 2" met; `member_consumer_errors` per member decides H3 | expected.yaml H2, H3; `rebalance_events` window bound B (line 302) |

Can a repeat be counted? Yes, if the pause runs (W1 to W3 make a failed pause visible and uncounted) and D-C1-1 to D-C1-4 hold. A message the subject was processing when stopped may be processed again by the witness; `processed_again` is recorded only (lines 122 to 133).

### 3.11 Local rehearsal gate (decision 7438691182 point 3)

The dispatch of Q8 runs only after a local rehearsal under #736, against the ADR-016 local broker, has run both redesigned configurations: C0 with three sequential self-killing subject instances and the witness, and C1 with a Toxiproxy-induced or pause-induced eviction of the subject; and each produced at least one repeat the verifier marks `complete_valid`. Its plan, harness and pull requests belong to #736, not to this plan. The control session records the passing rehearsal (its pull request or run and the verifier result of each configuration) in a `## Control action` comment before it dispatches. The targeted offline checks of this plan (D5 to D8, W8) stay and do not replace the rehearsal.

## 4. Requirements

### 4A. `c04r-design`

- D1. WHEN the loader reads `scenarios/C04/scenario.yaml` of 3.3, THEN it returns a definition with profile `c04-consumer`, window 420000, completion deadline 30000, C0 kill count 20 and 3 subject instances, and C1 pause starts [60000, 150000] and duration 15000.
- D2. WHEN C04 declares any `window_ms` other than 420000, or C01, C03, C06, C10 or C18 any value other than 360000, THEN the loader rejects it with `consumer_processing_literal`, naming the item's value.
- D3. WHEN `pause` is missing from C04 C1, appears under C04 C0 or under any other item, or has another field, THEN the loader rejects it with `consumer_processing_shape`; WHEN its list is other than [60000, 150000] or its duration other than 15000, THEN with `consumer_processing_literal`.
- D4. WHEN the three images are built, THEN each contains `scenarios/profiles/c04-consumer.yaml`, and the profile reader accepts it (id equals slug).
- D5. WHEN the load generator's schedule for `c04-consumer` is computed with the repository's CRC-32 helper, THEN 1320 attempts and 264 documents are scheduled, every one of the 32 partitions has a document whose first message is due at or after 275.0 s, the minimum over partitions of the last document's first due time is 275.0 s on partition 28, and only 31 partitions have a document due at or after 276.0 s.
- D6. WHEN the verifier judges a synthetic C04 C0 repeat built by the existing consumer fixtures with the 3.9 timeline (three instances killed at their 20th message, the witness assigned 0 to 31 at 190 s after the load starts, every partition's final commit at its end offset), THEN the repeat is `complete_valid`, `restart_rebalance` has two entries with non-null `registered_to_assigned_microseconds` and witness revoked at least 1 in each.
- D7. WHEN the verifier judges a synthetic C04 C1 repeat with the 3.10 timeline (two subject `lost` rows and two `assigned` rows, four witness `revoked` and four `assigned` rows after its first assignment, a failed subject commit entry, two subject `consumer_error` rows, ten messages processed by both members, every partition's final commit at its end offset), THEN the repeat is `complete_valid`, `rebalance_events.witness.revoked` is 4, `rebalance_events.subject_1.lost` is 2, `member_consumer_errors.subject_1` is 2, and `processed_again` is 10.
- D8. WHEN the same C1 repeat has a `partition_event` row between the start snapshot's first and second read, THEN it is invalid with `consumer_start_assignment_invalid` (unchanged rule, `ConsumerJudgement.cs` lines 82 to 84 and 159 to 168).
- D9. WHEN `check` runs on the final head, THEN it reports `qualified` after `renew` (3.6).

### 4B. `c04r-workflow`

- W1. WHEN a C04 C1 repeat's start line returns complete, THEN exactly two pauses run at 60 s and 150 s after `start_line_returned_at`, each a STOP exec, then a CONT exec 15 s after the STOP's send time, in that order.
- W2. WHEN every STOP and one CONT per pause exit 0, THEN `pause.json` has `outcome` `complete` and verify runs as today.
- W3. WHEN a STOP exits non-zero, no CONT of a pause exits 0 after three attempts, or P0 finds zero or two Running pods, THEN `outcome` is `pause_failed` and verify is `not_attempted` with reason `consumer_pause_failed`.
- W4. WHEN the start line does not return complete, THEN no exec runs, the repeat follows today's path, and `pause.json` is written with `outcome` `not_run` and every pause time null.
- W5. WHEN the scenario is C04 phase C0, or any other scenario, THEN no exec runs (unchanged command lists).
- W6. WHEN the archive reads a C04 C1 subject destination with a valid `pause.json`, THEN it is archived as `consumer_pause`; WHEN the file has another key or dialect, THEN `InvalidArchiveConfig`.
- W7. WHEN `worst_case_seconds("C04", phase="C1")` is computed, THEN it equals the formula of P4, and stays at or below 5100; `worst_case_seconds("C04")` stays 9151.
- W8. WHEN `STOP_SCRIPT` runs under `bash` with one real child process whose program basename is `Parchwell.Enrichment`, THEN it exits 0, prints that PID, and the child's `/proc/<pid>/stat` state is `T`; WHEN `CONT_SCRIPT` then runs with that PID, THEN it exits 0 and the state is not `T`; WHEN there are zero or two such children, THEN `STOP_SCRIPT` exits 3 and stops nothing; WHEN `CONT_SCRIPT` gets the PID of a process with another program, THEN it exits 3.
- W9. WHEN a pause's stop length (CONT pod time minus STOP pod time) is below 10.0 s or above 20.0 s, or a pod time is missing, THEN `outcome` is `pause_failed` and a later pause does not run; at 10.0 s and 20.0 s the pause counts.

### 4C. `c04r-expected`

- E1. WHEN the pull request is opened, THEN `scenarios/C04/expected.yaml`, parsed, equals the file on `main` parsed with exactly the 3.8 changes applied to the parsed string values (each replaced text found exactly once, each added list item appended), every other key and value unchanged (A2), and the pull request carries the `verdict` label.

## 5. Invariants and safety rules

- No verifier source change, no worker change, no change to `expected.yaml` outside `c04r-expected`, nothing under `results/` (AGENTS.md "Verdict integrity").
- No workflow file under `.github/workflows/` changes, so hard safety rule 8's trigger rules are untouched; the C04 dispatch stays `workflow_dispatch` on `main`, one run, approved by decision 7438691182 behind the gates of section 2, 3.11 and D-C1-2 (section 11a, Q8). The pause runs only inside an already-approved C04 dispatch, against the subject pod of that run's namespace.
- The pause never targets the witness, the load generator or the verifier, and never runs in C0.
- Standing fixture rule. When an existing test's fixture is rejected by a new check of this plan (D2, D3), the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. It never removes a case, loosens an assertion or changes a check. The PR implementation notes list each change with the check that forces it, and the cold review and Codex review check each (#404 decision 6830544567 point 2).
- Hard safety rules 2 and 3: no agent session holds Azure credentials or applies infrastructure; the exec runs only inside the scenario workflow under its OIDC identity.

## 6. Test map

### 6.1 `c04r-design`

| Req | Test (file, name) | Inputs | Literal expected values and boundaries |
|---|---|---|---|
| D1 | `C04ConsumerProcessingDefinitionTests.LoadsTheRedesignedC04` | `scenarios/C04/scenario.yaml` of 3.3 | profile `profiles/c04-consumer.yaml`; window 420000; deadline 30000; C0 kill 20, instances 3; C1 pause [60000, 150000], 15000 |
| D2 | `ConsumerProcessingDefinitionTests.WindowIsPerItem` | C04 at 419999, 420000, 420001, 360000; C01 at 359999, 360000, 360001, 420000 | accepted only C04 420000 and C01 360000; each rejection names the item's value |
| D3 | `C04ConsumerProcessingDefinitionTests.PauseIsClosed` | pause missing in C1; under C0; under C01 C1; extra field `count` | `consumer_processing_shape` each |
| D3 | `C04ConsumerProcessingDefinitionTests.PauseValuesAreLiteral` | [60000]; [60000, 150000, 240000]; [59999, 150000]; [60000, 150001]; duration 14999 and 15001 | `consumer_processing_literal` each; the 3.3 value accepted |
| D4 | `C04ConsumerProcessingDefinitionTests.ProfileShipsInEveryImage` | the three csproj files | each has exactly one `Content` entry with `Include="../../scenarios/profiles/c04-consumer.yaml"` and `Link="scenarios/profiles/c04-consumer.yaml"` |
| D5 | `C04LoadScheduleTests.EveryPartitionGetsALateDocument` | profile `c04-consumer`, CRC-32 helper of `C03AdmissionTests` | 1320 attempts; 264 documents; 32 partitions with a document due at or after 275.0 s; minimum last-document due time 275.0 s on partition 28; 31 partitions at 276.0 s |
| D6 | `ConsumerC04RedesignJudgementTests.C0RepeatWithLateTakeoverIsComplete` | existing fixtures, 3.9 timeline | `complete_valid`; two `restart_rebalance` entries, each non-null time, witness revoked >= 1; boundary: the same repeat with one partition's final commit at end minus 1 is `incomplete` `consumer_commit_frontier_short` |
| D7 | `ConsumerC04RedesignJudgementTests.C1RepeatWithTwoPausesIsComplete` | existing fixtures, 3.10 timeline | `complete_valid`; witness revoked 4, assigned 4, lost 0; subject_1 lost 2, assigned 2; errors subject_1 2, witness 0; processed_again 10; boundary: the failed commit entry's offset made the broker's final value gives `consumer_commit_record_disagreement` |
| D8 | `ConsumerC04RedesignJudgementTests.PauseBeforeSecondReadIsInvalid` | D7 with the first `lost` row between the snapshot reads | invalid, `consumer_start_assignment_invalid` |
| D9 | acceptance A3 | final head | `qualified` |

Existing test literals that change with the data of 3.2 and 3.3 (check 7438452117 P2-1, adopted by decision 7438691182 point 7): in `ScenarioKillPlanSourceTests.cs`, test `Given_C04_subject_When_asked_for_the_plan_Then_it_carries_the_kill_count_the_replaced_setting_and_the_debug_context`, `Assert.Equal(200, plan.ProcessingDelayMs)` becomes `Assert.Equal(100, plan.ProcessingDelayMs)` and `Assert.Equal(360000, plan.WindowMs)` becomes `Assert.Equal(420000, plan.WindowMs)` (lines 70 and 71); in `ScenarioRebalanceVerificationPlanSourceTests.cs` line 42 the tuple's `360000` becomes `420000`; in `C04ConsumerProcessingDefinitionTests.cs`, `Profile` becomes `"scenarios/profiles/c04-consumer.yaml"` and `ProfileSlug` `"c04-consumer"` (lines 12 and 13), the `C1Entry` constant gains the `pause` line of 3.3, and line 22's `360000` becomes `420000`. No assertion is removed or loosened.

### 6.2 `c04r-workflow`

| Req | Test (`test_consumer_repeat.py` unless named) | Literal expected values |
|---|---|---|
| W1 | `test_c04_c1_runs_two_pauses_in_order` | fake clock; commands in order: STOP at +60 s, CONT at +75 s, STOP at +150 s, CONT at +165 s after `start_line_returned_at`; each exec names `-c enrichment-consumer` and the pod from P0 |
| W2 | `test_c04_c1_pause_complete_writes_evidence` | `pause.json` keys exactly as P5; `outcome` `complete`; verify runs |
| W3 | `test_c04_c1_pause_failed_skips_verify` (three cases: STOP exit 1; CONT exit 1 three times; two Running pods) | `outcome` `pause_failed`; verify `not_attempted`, reason `consumer_pause_failed`; three CONT attempts 5 s apart in case two |
| W4 | `test_c04_c1_no_pause_without_start_line` | no exec command; `pause.json` `outcome` `not_run`, every pause time null |
| W5 | the existing C0 and other-scenario command-list tests, unchanged | unchanged lists |
| W6 | archive test beside the `pod-stop.json` tests | valid file archived as `consumer_pause`; extra key or dialect `c06_pod_stop` gives `InvalidArchiveConfig` |
| W7 | `test_c04_c1_worst_case_includes_pause_thread` | value equal to P4's formula over the constants of lines 42 to 93; at most 5100; `worst_case_seconds('C04')` 9151 |
| W8 | `test_c04_pause_scripts.test_c04_pause_scripts_against_a_real_process` (class decorated `@unittest.skipUnless(sys.platform.startswith('linux'), 'needs /proc')`; `Lifecycle verification` runs on Linux) | copies `/bin/sleep` to a temporary `Parchwell.Enrichment` and starts it; runs the module constants under `bash` | STOP: exit 0, stdout the child's PID then a pod time within 5 s of the test's clock, stat state `T`; CONT: exit 0, state not `T`; no child: exit 3; two children: exit 3, neither stopped; CONT with the test's own PID: exit 3 |
| W9 | `test_c04_c1_stop_length_bounds` | fake pod times: stop lengths 9.9, 10.0, 20.0, 20.1 s; and a STOP output without a pod time | 9.9: `pause_failed`; 10.0 and 20.0: `complete`; 20.1: `pause_failed`, pause 2 entry with null times; missing pod time: `pause_failed` |
| P1 | `test_c04_pause_constants_match_scenario` | (60, 150) and 15 equal `scenarios/C04/scenario.yaml` values divided by 1000 |

### 6.3 `c04r-expected`

E1: acceptance A2.

## 7. Deployment assumptions

None has an offline test that settles it. Hari accepted each by name in [decision 7438691182](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7438691182) point 5 (thumbs-up reported), with D-C1-2 confirmed first, as its entry states.
- D-C0-1. The witness takes partitions 0 to 15 before 275 s after load start in every repeat. Evidence: 179.5 to 189.8 s in the five repeats of run 47503551219 (pods artifact, taken under load, members on fresh connections). The faster processing could shorten each instance's life slightly; it cannot lengthen the rebalance waits, which are bounded by the dead member's 30000 ms session timeout (inference).
- D-C0-2. At 100 ms processing, one witness processes 4 messages per second and drains the backlog of its revoked periods (about 45 s at 2 per s each, inference) before its window ends, at least 55 s after the load (3.9). Evidence: no measurement at 100 ms; at 200 ms the witness's rate after takeover was bounded at 3.75 to 8.25 per s (commit-tick bounds, idle after the load, open connections).
- D-C0-3. Instances still reach their 20th message: the schedule is unchanged for the first 150 s (3.2), so yes for the observed instance times (inference; the times are from run 47503551219, taken under load, members on fresh connections).
- D-C1-1. The enrichment image (`mcr.microsoft.com/dotnet/aspnet:10.0.13-noble`, `Parchwell.Enrichment.csproj` line 8) has `bash` and reads `/proc`; acceptance A7 checks the base image offline. Not taken live.
- D-C1-2. The workflow's Kubernetes identity may create `pods/exec` in namespace `parchwell`. The cluster uses Azure RBAC (`infra/cluster/aks.tf` lines 20 to 22) and no role for that principal is in the repository; the RBAC page names the subresource but not the verb (S11). Not taken live. How it is confirmed before the dispatch (decision 7438691182 point 5): agent sessions hold no Azure credentials (hard safety rule 3), so Hari reads the role assignments of the scenario workflow's OIDC principal on the AKS cluster and records in a `## Decision` comment that one of them grants the pods data actions in namespace `parchwell` or at cluster scope: the built-in "Azure Kubernetes Service RBAC Writer" lists `Microsoft.ContainerService/managedClusters/pods/*` among its data actions and "Azure Kubernetes Service RBAC Admin" lists `Microsoft.ContainerService/managedClusters/*` (S13), or a custom role with a matching data action. The control session does not dispatch without that comment. If the permission is missing, P6 makes every C1 repeat `consumer_pause_failed`, so C1 is uncounted, not wrong.
- D-C1-3. A process in the subject's container running as UID 1654 can send SIGSTOP and SIGCONT to the worker, which runs as the same UID with all capabilities dropped (`charts/parchwell/templates/_consumer.tpl` lines 46, 50 to 66). The Kubernetes page says signalling another container's process "requires the SYS_PTRACE capability" (S10); whether that applies within the same container and UID is not verified. Not taken live.
- D-C1-4. SIGSTOP stops the whole process, so librdkafka sends no heartbeat, and SIGCONT resumes it. POSIX and Linux sources could not be read in this session (section 9); unverified. Not taken live. W8 shows it offline on the Linux CI runner for a real child process.
- D-C1-5. After SIGCONT the subject detects its own session timeout, marks its assignment lost and rejoins (S9: "On a client-side session timeout ... the member id is reset, the assignment is marked lost, and its partitions are revoked"); how long the two rebalances take on Event Hubs with all members alive is not measured. Not taken live.

## 8. Acceptance commands

- A1 (`c04r-design`): `./scripts/verify-dotnet.sh --project Parchwell.Scenarios.Tests`, `--project Parchwell.LoadGen.Tests`, `--project Parchwell.Verifier.Tests` and `--project Parchwell.Enrichment.Tests` as partial runs (docs/agents/pull-requests.md "Verification gates" step 1); `npm run check:docs`.
- A2 (`c04r-expected`): a script kept outside the repository loads `scenarios/C04/expected.yaml` from `main` and from the head with `yaml.safe_load`, applies the 3.8 changes at the approved plan commit to the `main` values, and prints `equal`; any other output fails. An ASCII scan of the file finds nothing.
- A3 (`c04r-design`, `c04r-workflow`): `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base BASE_SHA --head HEAD_SHA --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` reports `qualified` (after `renew`, 3.6); output in the implementation notes.
- A4 (`c04r-workflow`): `python3 -m pytest infra/scripts/phase/tests infra/scripts/tests -q`; `bash infra/scripts/lifecycle/check-offline.sh`.
- A5 (each): the hosted `.NET verification` check green on the final head.
- A6 (`c04r-design`): the script of 3.1, kept outside the repository, prints for stage 330 s: minimum last-document start 275.0 on partition 28; 32 partitions at 275.0; 31 at 276.0; and for 150 s: 100.0. The D5 test is the committed form.
- A7 (`c04r-workflow`): `docker run --rm --entrypoint bash mcr.microsoft.com/dotnet/aspnet:10.0.13-noble@<digest of Parchwell.Enrichment.csproj line 8> -c 'test -r /proc/1/cmdline && type kill'` exits 0; and the entrypoint of the enrichment image as published by `dotnet publish /t:PublishContainer` (`docker inspect --format '{{json .Config.Entrypoint}}'`, or the SDK's generated image configuration) is `["/app/Parchwell.Enrichment"]`. Output in the implementation notes. If Docker is not available, the implementer records that and D-C1-1 stays open.
- A8 (each): `git diff --name-only <merge base>` lists only the files of section 2 for that pull request; an ASCII scan finds nothing.

## 9. Sources

Tools: Microsoft Learn MCP (`microsoft_docs_fetch`) for S1 and S2; WebFetch of raw GitHub files at the tags for S6, S8, S9 and S12 and of kubernetes.io for S10 and S11, by a reader subagent; GitHub REST (`gh api`) for run and job data. Read 2026-12-05. man7.org, docs.cilium.io and pubs.opengroup.org were refused by the session's network, so the SIGSTOP definition (D-C1-4) and Cilium's handling of established connections (Q2 b) are not verified.
- S1. Microsoft Learn, [Apache Kafka client configurations for Azure Event Hubs](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-configurations): `session.timeout.ms` recommended 30000, constraint 6000 to 300000 (as cited in the c04-run plan; not re-read).
- S2. Microsoft Learn, [Apache Kafka troubleshooting guide for Event Hubs](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-troubleshooting-guide), "No records received": "There's no exception or error when it happens, but the Kafka logs will show that the consumers are stuck trying to rejoin the group and assign partitions"; "Having these settings too low could cause consumer time-outs, which then cause rebalances (which then cause more time-outs, which cause more rebalancing, and so on)".
- S6. librdkafka v2.16.0 [CONFIGURATION.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md): line 131 `session.timeout.ms` ("If no hearts are received by the broker for a group member within the session timeout, the broker will remove the consumer from the group and trigger a rebalance"); line 132 `heartbeat.interval.ms` default 3000; line 137 `max.poll.interval.ms` default 300000; line 139 `auto.commit.interval.ms` default 5000; line 140 `enable.auto.offset.store`; line 206 `auto.offset.reset`.
- S8. librdkafka v2.16.0 [INTRODUCTION.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/INTRODUCTION.md) lines 1646 to 1659, "Auto offset reset"; lines 1613 to 1619 automatic commit of stored offsets; line 1640 "Only greater offsets are committed"; lines 1783 to 1786: "In the classic protocol, the client stopped fetching when session timeout expired."
- S9. librdkafka v2.16.0 [CHANGELOG.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CHANGELOG.md) lines 58 to 78: "On a client-side session timeout, or when `max.poll.interval.ms` is exceeded, the member id is reset, the assignment is marked lost, and its partitions are revoked"; "the offsets of a lost assignment are never committed".
- S10. Kubernetes, [Share Process Namespace between Containers in a Pod](https://kubernetes.io/docs/tasks/configure-pod-container/share-process-namespace/): "You can signal processes in other containers ... This requires the SYS_PTRACE capability."; "kill -HUP 1 will signal the pod sandbox".
- S11. Kubernetes, [Using RBAC Authorization](https://kubernetes.io/docs/reference/access-authn-authz/rbac/): subresources such as `pods/exec`; the verb is not stated there. [Debug Running Pods](https://kubernetes.io/docs/tasks/debug/debug-application/debug-running-pod/): `kubectl exec` needs the executable in the container.
- S12. Confluent.Kafka v2.16.0 [ConsumerBuilder.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/ConsumerBuilder.cs) lines 626 to 642: the lost handler "will be called when the consumer detects that it has lost ownership of its partition assignment (fallen out of the group)".
- S13. Microsoft Learn, [Azure built-in roles for Containers](https://learn.microsoft.com/azure/role-based-access-control/built-in-roles/containers), "Azure Kubernetes Service RBAC Writer" (DataActions include `Microsoft.ContainerService/managedClusters/pods/*`) and "Azure Kubernetes Service RBAC Admin" (DataActions `Microsoft.ContainerService/managedClusters/*`), read 2026-12-05 with `microsoft_docs_search`.
- Run data: run 47503551219 jobs API and artifacts `c04-C0-candidate`, `c04-C1-candidate`, `c04-C0-pods` (read by a reader subagent as data); mutation runs 47492807096 and 47498237638 jobs API.
- Repository: the files cited in sections 1 to 7 at the base commit.

Confirmed and inferred. Confirmed by a cited source: S2's statements; S6's session removal and defaults; S8's reset rule and classic client-side session timeout; S9's lost assignment on client-side session timeout; S10's SYS_PTRACE sentence; the load schedule from the repository code. Inferred, and labelled where used: the takeover and rebalance times of a redesigned run; the witness's capacity at 100 ms; that the eager rebalance revokes the witness twice per pause; that a stopped process sends no heartbeat; that the exec can signal the worker.

## 10. Plan-check answers

- (a) Steps whose effort scales with a number unknown at planning time: none in the pull requests. The mutation campaign is fixed at one companion and one coordinator dispatch (Q7); the dispatch at one (Q8). Cold-review rounds follow docs/agents/pull-requests.md rule 8.
- (b) Stricter than the parent (the approved c04-run plan): the workflow gate P6 adds `consumer_pause_failed`, which makes a repeat without its fault uncounted; the c04-run plan had no fault. The window and profile become C04-specific where the parent shared C01's.
- (c) Tests depending on code, data or behaviour neither on `main` nor in the pull request: none offline; D5 to D8 use the repository's own generator, CRC-32 helper and verifier fixtures. The live behaviour is listed in section 7.
- (d) Routes: (1) the required `.NET verification` check, which runs every test changed (`.github/workflows/dotnet-verification.yml` lines 15 to 63) and the qualification check `c5_runtime.py check` (accepts shared-input changes after `renew` with the C06 citation pair, `docs/operations/verifier-mutation.md` line 87, `c5_runtime.py` `renew` and `renew_v2` at lines 3694 and 3763, `additive_assessment_errors` at lines 3295 to 3346); (1a) the required `Lifecycle verification` check (`dotnet-verification.yml` line 211 runs `infra/scripts/tests`, whose `test_phase_bridge.py` discovers `infra/scripts/phase/tests`), which runs W1 to W8; (2) `docs-advisory.yml` for docs; (3) the mutation acceptance campaign on `main` (`verifier-c5-mutation-companion.yml`, `verifier-c5-mutation.yml`), which accepts any mutation-input change once it passes (docs/agents/factory.md line 209); (4) `scenario.yml` dispatch: the C04 options, artifacts and consumer route exist on `main` (lines 20, 84, 226, 537, 571); the pause is inside `consumer_repeat.py`, which the workflow already runs; it needs D-C1-1 to D-C1-3 at runtime (deployment assumptions); (5) the verifier and judge accept the redesigned repeats without code change (3.9, 3.10, D6, D7); (6) the archive admits `pause.json` only after W6; (7) the verdict route (#597 split entry 7) reads `expected.yaml` as changed by `c04r-expected`.

## 11. Open questions for Hari

None.

## 11a. Questions answered by Hari

From [decision 7438691182](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7438691182) (thumbs-up reported), on revision 2's questions:
- Q1, C0 design: (a), a C04-only profile of 330 s at 4 per s with 100 ms processing, window 420000 (3.2, 3.3, 3.5).
- Q2, C1 induction: (a), the workflow pause by `kubectl exec`, SIGSTOP for 15 s at 60 s and 150 s after the start line, then SIGCONT; the published text states that the evictions were induced (3.4, 3.7, 3.8).
- Q3, local rehearsal: changed from the recommendation. No Azure dispatch until the full rehearsal under #736 has run C0 and C1 and each produced a counted repeat (3.11); the targeted offline checks stay.
- Q4, deployment assumptions: accepted, D-C1-2 confirmed first (section 7).
- Q5, scope: C04 keeps its row; K08 stays traced; the text says a process stop is not a VM freeze (3.8).
- Q6, expected outcome: the 3.8 text with loop threshold 2 and the "induced" wording; the policy values 330 s, 100 ms, 420000 ms, pauses at 60 s and 150 s, 15 s, and stop-length bounds 10.0 s and 20.0 s (point 6).
- Q7, mutation campaign: approved at the plan's estimated size (estimate 10,361 job-minutes, 2026-12-05): one dispatch of `verifier-c5-mutation-companion.yml` and then one of `verifier-c5-mutation.yml`, each with `suite` `full`, on `main` after `c04r-workflow` merges, with no merge between them (as decision 7433942021). A re-run or second attempt needs a new decision.
- Q8, dispatch: one `scenario.yml` dispatch with scenario `C04` on `main` by the control session, after the gates of section 2 and 3.11, the D-C1-2 confirmation, the passing campaign and the three merges; a second dispatch is Hari's decision. Cost estimate from run 47503551219 (2026-12-05; basis: its 10,096 s wall time, including two 20 minute environment waits, and 7,659 s of job time, plus 60 s per repeat for the longer window): about 10,700 s, 2.97 h wall, and 138 job-minutes, plus the AKS and ephemeral infrastructure time those cover.
- Q9, blueprint text: 3.4 as written.
- Q10, order: the verdict for run 47503551219 first; implementation starts after this answer, and no pull request of this plan merges before that verdict pull request merges (section 2).
- Check 7438452117 finding 1: the pod-time evidence and the 10.0 s and 20.0 s bounds (3.7); finding 2: Hari merges `c04r-workflow` (section 2); P2-1 to P2-7 written in.

## 12. Deferred work

- Full local rehearsal (3.11). On the verdict path: it gates the dispatch. Evidence: decision 7438691182 point 3. Deferral is permitted because its harness is the scope of #736, which has its own plan, and it needs none of this plan's pull requests to start (it rehearses the redesigned definition once `c04r-design` and `c04r-workflow` are on `main`, or their branches). Responsible: the #736 planning and implementing sessions, then the control session of this issue, which records the result. Workload bound and exhaustion action: as #736's approved plan sets. Completion evidence: a verifier `complete_valid` repeat for each of C0 and C1 from the rehearsal. Gate it blocks: the Q8 dispatch.
- D-C1-2 confirmation (section 7). Responsible: Hari, recorded by a `## Decision` comment. Gate it blocks: the Q8 dispatch.
- The verdict pull request for this run, if dispatched: split entry 7 of #597, after Q8. Gate: publication.

## 13. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope; when `check` asks for a target re-measurement; when a verifier or worker source would need to change; when `worst_case_seconds("C04", phase="C1")` exceeds 5100; when A7 fails or shows an entrypoint whose first argument is not `/app/Parchwell.Enrichment`; when W8 fails; or when a fixture change falls outside the standing fixture rule.

## 14. Size estimate

Estimates, 2026-12-05, by analogy with the c04-run pull requests of the same kind (`items/651/plan-c04-run.md` at `dbc7b9c5`, section 14), not measured; size is reported, not enforced.
- `c04r-design`: about 14 files, about 600 changed lines (loader 60, tests 450, data and docs 90).
- `c04r-workflow`: about 6 files, about 450 changed lines (script 150, archive 50, tests 220, docs 30).
- `c04r-expected`: 1 file, about 15 changed lines.
