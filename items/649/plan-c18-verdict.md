# C18 verdict contract-grade plan

Revision: 1. Base commit: `main` at `5827218da825efe2dc1489f9f3bf4d91f3dcf66d`.

This plan writes the C18 evidence pack and verdict pull request from run 46239450604, whose two phases are both `complete_valid`. Recomputed from the phase candidates, all four hypotheses hold, so the expected outcome selects `confirmed`; the `committed_never_processed` finding is present in both configurations (6 messages under `Close`, 70 under `Dispose`). The plan cannot yet be implemented in full: the per-message attribution the issue requires needs the consumer records, which exist only in the private Azure evidence archive that no agent session can read (open question 1).

Item: C18, graceful shutdown on SIGTERM, `Close` (C0) versus `Dispose` only (C1) [issue #649; parent #597, split entry 5]. Workload data is synthetic. Every number below is copied from a pinned run artifact or a cited source, or computed from them by script on 2026-11-29; no number is an estimate unless labelled.

## 1. What changed

Revision 1. No earlier revision.

## 2. Goal and authority

Goal: publish C18's proposed verdict with the evidence pack that docs/agents/factory.md "Evidence pack" requires, from run 46239450604 only, with the two requirements the issue body carries, so Hari can approve or reject it.

Authority, in creation order. Files at `items/<issue>/state.md` are historical and not read (docs/agents/factory.md "Decision log", last paragraph).

1. [Issue body](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/649), author `haripraghash-bot` (`author_association` `MEMBER`), created 2026-11-29T11:05:23Z, `updated_at` 2026-11-29T11:05:36Z. It names `Parent items: #597`, `Split entry: 5 (C18 verdict pull request)`, the predecessor pull requests #612, #616, #617, #622, #626 and #631, and the predecessor run. It carries three requirements: (1) attribution of every `committed_never_processed` message to mechanism A, mechanism B or neither, from per-partition evidence; (2) the guidance status of `enable.auto.offset.store` and `auto.offset.reset`; (3) no change to `scenarios/C18/expected.yaml`, the verdict rules or anything under `results/` other than this verdict's new report. It names Claude Code for planning and implementation. The issue has no comments at this plan's read (snapshot: 0 comments).
2. The issue body cites the requirement sources, which this plan applies through the body and not as independent authority: [#613 control action 7254741536](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/613#issuecomment-7254741536) (attribution, with the definitions of mechanisms A and B and the per-partition fields: partition, offsets, the subject's last processed and stored positions, and the witness's first position) and [#613 decision 7254840798](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/613#issuecomment-7254840798) (guidance status, classification, context).
3. [#597 decision 7254869823](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7254869823), carrying `Confirmation: thumbs-up required`; `scripts/decision-log.py --issue 649 --issue 597` (exit 0, run 2026-11-29) reports Hari's thumbs-up. Point 1 sets this entry's predecessor to the C18 run. Under docs/agents/factory.md "Item lifecycle" step 3, a parent decision changes a child's plan only when a decision on the child links and adopts it; #649 has none, so this plan relies on the issue body, which restates that predecessor, and not on the parent decision itself.

Approval route. The #597 standing decision ([7235176688](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7235176688), adopting [#499 7234963031](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/499#issuecomment-7234963031)) and the label decision [7237175612](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7237175612) cover a child only when a `## Decision` on that child links and adopts them; no such comment exists on #649. Until one does, a clean plan check does not approve this plan; Hari's `## Approval` naming the revision and commit does. This plan has open questions, so it is not approvable under either route as it stands.

Predecessors: #612, #616, #617, #622, #626 and #631 all merged (read 2026-11-29 through the REST API; the last at 2026-11-29T06:58:03Z). The run head `0f16553f64a0a636e0699c58c06b9f7f941dc2d4` is an ancestor of the base commit (`git merge-base --is-ancestor`, exit 0).

Run evidence handed over: [#613 control action 7254680413](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/613#issuecomment-7254680413) reports the per-repeat values. It is not a source; every number here was re-read from the artifacts by script, and they agree.

Design authority on `main` at the base commit, each equal to the run head (`git diff 0f16553f 5827218 -- scenarios/ src/ charts/ infra/` is empty): `scenarios/C18/expected.yaml`, `scenarios/C18/scenario.yaml`, `scenarios/profiles/c01-consumer.yaml`; docs/blueprint.md ADR-005 (line 244), ADR-022 (line 743) and its "Amendment 1" (line 804), and section 12 rows at lines 1239 and 1339; docs/operations/verifier-contract.md line 128 (consumer block, C18 keys); docs/agents/factory.md "Evidence pack".

Candidate selection: #649 is a child of the #597 split, entry 5, with no plan. Its one pull request is named `C18 verdict`. It is one coherent piece: one evidence pack for one run. If Hari chooses option A of open question 1, a prerequisite pull request joins this plan as a split under "Item lifecycle" step 3 "Split by scope", in a later revision.

Implementing tool: Claude Code (issue body). Planning: `claude-opus-5-5`; implementation: `claude-sonnet-5-5` (CLAUDE.md "Model bindings").

## 3. Scope

Files allowed to change, and only these:

| Path | Change | Protected |
|---|---|---|
| `results/C18/2026-11-29.json` | new | yes, `/results/` |
| `results/C18/2026-11-29.md` | new | yes, `/results/` |
| `README.md` | line 47, the C18 row, only | yes, `/*.md` |
| `docs/operations/evidence/issue-649-c18-verdict/make_results.py` | new | no |
| `docs/operations/evidence/issue-649-c18-verdict/receipt.md` | new | no |

The date is the run's UTC creation date, 2026-11-29 (run `created_at` 2026-11-29T07:45:33Z), as in `results/C01/2026-11-23.md`. The generator may start from a copy of `docs/operations/evidence/issue-513-c01-verdict/make_results.py`; the C01 file does not change.

Size estimate (estimate, 2026-11-29; basis: the C01 verdict commit 4cadadf, which added a 1272-line generator, a 78-line receipt and a 213-line report by `git show --stat`, and this plan's smaller rule set plus the attribution section): about 1000 lines for `make_results.py`, 70 for `receipt.md`, 200 for the report and 1 changed line in `README.md`. The results JSON is generator output and is not estimated. Five files.

Paths that must not change: `scenarios/` (all, including `scenarios/C18/expected.yaml`), `src/`, `tests/`, `charts/`, `infra/`, `scripts/`, `.github/`, `docs/blueprint.md`, `docs/agents/`, `docs/operations/` outside the new evidence folder (including `docs/operations/consumer-workflow.md`; open question 3), every other path under `results/` and `items/`. The implementer dispatches no workflow. No expected outcome, decision rule, verifier output or candidate is edited (AGENTS.md GOVERNANCE "Verdict integrity").

The results files are generator output. docs/agents/pull-requests.md rule 8's paragraph beginning "Some Code Review Rules flag work that only Hari can approve" keeps such work because the verdict step requires it, as in every earlier verdict pull request. The pull request description lists those findings and leaves the merge to Hari.

## 4. External contracts

### 4.1 Inputs

The generator reads only these inputs from one directory `$IN`, each pinned by SHA-256. Each ZIP was downloaded on 2026-11-29 through `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/artifacts/<id>/zip`, and each ZIP hash equals the artifact API `digest`. Logs came from `gh api .../actions/jobs/<id>/logs`.

| File in `$IN` | Source | SHA-256 |
|---|---|---|
| `c18-C0-candidate.zip` | artifact 15303795772, `c18-C0-candidate-46239450604-1` | `9775ae41bcb4bb7476db53999400ec6e1452f228b34b08c1095eef2f672ac31d` |
| its member `candidate.json` | | `abd69e3d603ec6f92e8b43977549661ab9705ba452fc0124b7db11ff4470c328` |
| `c18-C1-candidate.zip` | artifact 15305504614, `c18-C1-candidate-46239450604-1` | `6ba3be45016ebb2e0ac864d1f35edca11e0b880e40895180ea5657c5c83ea89f` |
| its member `candidate.json` | | `24ee54646c1b5651f6b417f4e057240bd6d621bf70a8a9dd1eae8a7a044250ba` |
| `c18-C0-archive.zip` | artifact 15303504765, `c18-C0-archive-46239450604-1` | `1de85e7c720a47275162d7f18cfb4e0a92ea307bcf8608b39cd75f63f71c5424` |
| its member `archive-receipt.json` | | `e30cefefc6ccd7ef817d7825c0069f1778567d6c70d7eb3dc40b70dac016ac10` |
| its member `archive-manifest.json` | | `5c1ed1f49c056fe5183a25e7813e37af51a9a66f1a5355f7400cc2d05734a274` |
| `c18-C1-archive.zip` | artifact 15306881303, `c18-C1-archive-46239450604-1` | `a606592e668f0905af4132a43c86742e7e5039c8fb3a907b71e3fbde3ab3ba45` |
| its member `archive-receipt.json` | | `c9a0054317a424a4bf0a1ef974ea8a0dec283a488cdb3d0c156227bd0cf05a70` |
| its member `archive-manifest.json` | | `112552bff324adbd1a26131c770fcce045b5164212167948620ead5724621f21` |
| `c18-C0-pods.zip` | artifact 15303641709, `c18-C0-pods-46239450604-1` | `bf823e3386b9134b5c67af353e6a1ed6c2b09e79d6a81adf52377e15a1e2fae8` |
| `c18-C1-pods.zip` | artifact 15305409764, `c18-C1-pods-46239450604-1` | `11e938fdf10df69037355c63a37982adb87feef67159ebba59227323882024fe` |
| `probe.log` | job 141272716754 (`probe`, ran C0) | `8da7fc71625e91d1e4d84d22b2b259289cdf7f2d2449351a4f004d21e3f38d72` |
| `full-C3.log` | job 141293866451 (`full-C3`, ran C1) | `383b6a308c7e5c55d3ace93d48ec19f43a0a75d043085cf93ae147e8c254ecca` |
| `c5-summary.zip` | artifact `c5-summary-46235885927-1` of mutation run 46235885927 (section 4.8); its ID and hashes are pinned by the implementer at acceptance step 1 and recorded in the receipt | to be pinned |
| attribution inputs | open question 1 | to be pinned in a revision |
| `scenarios/C18/expected.yaml` and `scenarios/C18/scenario.yaml` | working tree, equal to the base commit and the run head | pinned by the generator from the working tree at acceptance step 1 |

The generator holds every pinned hash as a constant and takes no hash argument. Each archive receipt's `manifest.sha256` equals its manifest member hash above. The generator reads, inside each pods ZIP and covered by its hash, for each repeat `r`: `c18-46239450604-1-c<n>-r<r>-consumer-subject/pod-stop.json` and `.../pods.stop.json`, and `c18-46239450604-1-c<n>-r<r>-consumer-witness/pods.json`. Run artifacts expire 2027-02-27T07:45:34Z (artifact API `expires_at`). Phase mapping: `probe` ran C0 (08:05:38Z to 09:12:12Z) and `full-C3` ran C1 (09:32:17Z to 10:32:48Z) on 2026-11-29; jobs `batch`, `batch-stop` and `full-C0` were skipped.

If any pinned hash differs from a fresh download, the implementer stops under section 11.

### 4.2 Pinned outcomes

The generator recomputes each rule of `scenarios/C18/expected.yaml` from the candidates, exactly as written there, and requires these results (G3):

| Rule | Recomputed result |
|---|---|
| `configurations.C0.H1_close_hands_over_before_session_timeout` | `holds` |
| `configurations.C0.H3_close_commits_final_offsets` | `holds` |
| `configurations.C1.H2_dispose_waits_for_session_timeout` | `holds` |
| `configurations.C1.early_removal` (finding) | no finding |
| `configurations.C1.H4_dispose_skips_final_commit` | `holds` |
| `both.committed_never_processed` (finding) | finding: C0 `[6, 0, 0, 0, 0]`, C1 `[20, 10, 10, 10, 20]` |
| `both.reassignment` (recorded only) | C0 `[1340736, 883708, 1045788, 229922, 2985770]`, C1 `[37008312, 34790002, 40611114, 39646183, 40808314]` |
| `both.shutdown_margin` (recorded only) | receipt C0 `[193520, 91581, 101138, 114808, 198167]`, C1 `[74534, 55547, 19649, 273695, 78182]`; process end C0 `[190296, -33507, 415486, 377337, -101787]`, C1 `[344387, 193229, -248719, 150317, 389560]`; `shutdown_outcome` `ok` in all ten |
| `both.consumer_errors` (recorded only) | 0 for subject and witness in all ten repeats |
| `both.partition_events` (recorded only) | C0 each repeat: subject `{assigned 0, revoked 1, lost 0}`, witness `{assigned 1, revoked 2, lost 0}`; C1 each repeat: subject `{0, 0, 0}`, witness `{1, 2, 0}`; `subject_commit_entries_after_stop` C0 `[14, 15, 15, 15, 15]`, C1 `[0, 0, 0, 0, 0]` |
| `verdict` | `confirmed` |

Values are microseconds. `processed_again` per repeat: C0 `[0, 0, 0, 0, 0]`, C1 `[1, 1, 0, 1, 2]` (sum 5).

Evaluation. A repeat is `complete_valid` when its candidate repeat `status` and `consumer.status` are both `complete_valid`. Under `assessment_rules.counted_repeats`, a repeat counts for H1 and H2 when it is `complete_valid` and `consumer.reassignment.microseconds` is not null; for H3, H4 and the findings, when it is `complete_valid`. "All 5 repeats" means exactly repeats 1 to 5. For each hypothesis: `holds` when its `holds_when` is true; else `contradicted` when its `contradicted_when` is true; else `inconclusive`.
- H1 holds when all 5 are counted and each value is `< 27000000`; contradicted when all 5 are counted and at least one is `>= 27000000`.
- H3 holds when all 5 are `complete_valid` and each `counts.processed_again` is 0; contradicted when all 5 are and at least one is `>= 1`.
- H2 holds when all 5 are counted and each value is `>= 27000000` and `< 45000000`; contradicted when all 5 are counted and at least one is `>= 45000000`.
- `early_removal` is a finding when at least one counted C1 repeat is `< 27000000`.
- H4 holds when all 5 are `complete_valid` and the sum of `counts.processed_again` is `>= 1`; contradicted when all 5 are and each is 0.
- `committed_never_processed` is a finding when at least one counted repeat of either configuration has `counts.committed_never_processed >= 1`.
- The verdict is `confirmed` when H1, H2, H3 and H4 each hold, `contradicted` when any is contradicted, and otherwise `no_verdict`.

G3 also requires these preconditions, in this order:
1. In every repeat, `consumer.kill_count` is null, `consumer.reassignment.unavailable_reason` is null and `consumer.offset_read.outcome` is `success` with 32 `offsets` entries, each with `offset >= 0` and `error_code` 0.
2. In every repeat, `processed_once + processed_again + committed_never_processed` equals the repeat's producer `counts.ok`, which is 600, and `processed_again_extra_rows` equals `processed_again`.
3. In every repeat, `pod-stop.json` has `delete_exit_code` 0, `deletion_grace_period_seconds` 30 and `terminated.exit_code` 0; `pods.stop.json` and the witness's `pods.json` each list one pod whose `enrichment-consumer` container terminated with exit code 0; and the subject's `pod-stop.json` `node` equals the witness pod's `spec.nodeName`.
4. Each archive manifest has `archive_complete` true and no object with a non-null `gap_code`.

### 4.3 Attribution (issue requirement 1)

This section fixes the rule. Its inputs and their pinned values wait on open question 1. The rule uses only the records the worker writes (`src/Parchwell.Enrichment/ConsumerProcessing/ConsumerRecordCodec.cs` lines 75 to 106 at the base commit) and the verifier's per-partition window (`ConsumerJudgement.cs` line 94): for each repeat, the subject's and witness's `record/*.jsonl` rows of kinds `processed` (`partition`, `offset`), `commit` (`error_code`, `offsets[]` of `partition`, `offset`, `error_code`, and `event_utc`), `partition_event` (`event`, `partitions`, `event_utc`) and `stop_observed` (`event_utc`), and the repeat's `result.json` `consumer.partitions` (`partition`, `start`, `end`).

Definitions, per repeat:
- N, the never-processed set: every `(p, o)` with `start_p <= o < end_p` and no `processed` row at `(p, o)` in either member. The generator requires `|N|` to equal the candidate's `committed_never_processed` (G11).
- Handover time `H_p`: the `event_utc` of the witness's first `assigned` row after the subject's `stop_observed` row whose `partitions` include `p`; none when no such row exists.
- `S_last(p)`: the largest subject `processed` offset on `p`, or none.
- `C_sub(p)`: the largest `offset` among successful subject commit entries on `p` (row `error_code` 0, entry `error_code` 0, `offset >= 0`) with `event_utc` before `H_p`, or none. A committed offset is the next offset to read (librdkafka `CONFIGURATION.md` line 140).
- `W_first(p)`: the smallest witness `processed` offset on `p` with `processing_started_utc` at or after `H_p`, or none.

Each `(p, o)` in N gets exactly one label, tested in this order:
1. `B`: `C_sub(p)` is not none and `C_sub(p) > o`. A subject commit passed a message the subject never processed.
2. `A`: `H_p` is not none, `C_sub(p)` is none, and `W_first(p)` is none or `W_first(p) > o`. The partition had no subject commit when it changed hands, and the witness started after the message.
3. `neither`: every other case.

The JSON `attribution` object (section 4.5) and the report table (section 4.6) carry, per repeat and partition with at least one member of N: `partition`, `never_processed_offsets` as `[first, last]` with `count`, `subject_last_processed`, `subject_committed_before_handover`, `witness_first_after_handover`, `handover_utc` and `label`. Totals per configuration and label.

Configuration fact relied on, confirmed from source: mechanism B as #613 control action 7254741536 states it needs `enable.auto.offset.store` at its default `true`. Both C18 members ran it `false`. `BaselineSettingsCatalog.cs` line 183 sets `enable.auto.offset.store` `false` explicitly for the `EnrichmentConsumer` role, whose entries `GetEntries` returns for every enrichment consumer (lines 207 to 214); the `["C10", "C03"]` on line 183 is the `inventoryIds` argument (`KafkaSettingDefinition.cs` line 38), not a list of scenarios the value applies to, so the control session's reading of that line was wrong. `scenarios/C18/scenario.yaml` declares no override (`configurations: C0: {}`, `C1: {}`); the only enrichment consumer override in `ConsumerProcessingDefinitionReader.cs` is C10's C1 (line 127). `scenarios/C18/expected.yaml` `assessment_rules.stop_point` states the same value. With it `false`, the worker stores an offset only after appending the message's `processed` row (`ConsumerProcessingWorker.cs` lines 282 to 289). Inference from the verifier's source, not read from the run: a `complete_valid` repeat passed the effective-settings comparison in `ConsumerJudgement.cs` lines 118 to 126, so each member's registered effective settings matched the plan's. A message the evidence labels `B` therefore needs a cause other than that setting, and the report says so.

Rendering of label outcomes (section 4.6 paragraph 3) is fixed by case: every message `A`; some `B`; some `neither`. The implementer renders the case the data gives and invents no cause.

### 4.4 Guidance status (issue requirement 2)

Read on 2026-11-29 with the Microsoft Learn MCP tools `microsoft_docs_fetch` and `microsoft_docs_search` (plan rule 1). The report states, exactly:

- `enable.auto.offset.store`. Microsoft's [Apache Kafka client configurations for Azure Event Hubs](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-configurations) (read 2026-11-29) does not mention it. The page says: "If a configuration isn't listed here, use the Kafka client default value." The librdkafka v2.16.0 default is `true` ("Automatically store offset of last message provided to application", `CONFIGURATION.md` line 140). C18 ran `false` on both members, set explicitly in this repository (`src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` line 183, ADR-005), which differs from that default.
- `auto.offset.reset`. The same page names it only in its troubleshooting table, row "Unexpected offset reset": "Ensure `auto.offset.reset` is configured appropriately; increase retention or process data before offsets expire." It recommends no value. [Migrate to Azure Event Hubs for Apache Kafka](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-migration-guide) (read 2026-11-29), step 4, says "Configure `auto.offset.reset` based on your needs" and lists `earliest` and `latest` without recommending either. The librdkafka v2.16.0 default is `largest`, for which `latest` is an alias (`CONFIGURATION.md` line 206). C18 ran `latest` on both members, set explicitly in this repository to the default's alias (`BaselineSettingsCatalog.cs` line 185).

The classification sentence that follows (decision 7254840798 point 2) depends on open question 2 and on the attribution labels.

### 4.5 `results/C18/2026-11-29.json`

Written as `json.dumps(document, indent=2, ensure_ascii=True) + "\n"`. Top-level keys exactly `publication` and `candidates`, in that order; `candidates` has exactly `C0` and `C1`, each JSON-equal to its pinned `candidate.json` member. `publication` has exactly these keys, in this order; `<...>` marks a value copied from the named input.

```
item: "C18"
workload: "synthetic"
run: {workflow_run_id: 46239450604, attempt: 1, event: "workflow_dispatch", ref: "main",
      head_sha: "0f16553f64a0a636e0699c58c06b9f7f941dc2d4", created_at: "2026-11-29T07:45:33Z",
      conclusion: "success", run_id: "c18-46239450604-1"}
expected_outcome: {path: "scenarios/C18/expected.yaml", sha256: <pinned>}
scenario_definition: {path: "scenarios/C18/scenario.yaml", sha256: <pinned>}
requirement_sources: [{comment_id: 7254741536, url: "https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/613#issuecomment-7254741536"},
                      {comment_id: 7254840798, url: "https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/613#issuecomment-7254840798"}]
proposed_verdict: "confirmed"
rule: "scenarios/C18/expected.yaml verdict.confirmed_when: H1, H2, H3 and H4 each hold."
stop_point: <expected.yaml assessment_rules.stop_point, verbatim, whitespace folded as YAML folds it>
window_policy: <expected.yaml assessment_rules.window_policy, folded likewise>
hypotheses:
  H1_close_hands_over_before_session_timeout: {configuration: "C0", result: "holds", below_microseconds: 27000000}
  H3_close_commits_final_offsets: {configuration: "C0", result: "holds"}
  H2_dispose_waits_for_session_timeout: {configuration: "C1", result: "holds", window_microseconds: [27000000, 45000000]}
  H4_dispose_skips_final_commit: {configuration: "C1", result: "holds", processed_again_sum: 5}
early_removal: {C1: {finding: false, repeats: []}, separate_line: true}
committed_never_processed: {finding: true, separate_line: true, C0: [6, 0, 0, 0, 0], C1: [20, 10, 10, 10, 20]}
attribution: <section 4.3; pending open question 1>
guidance_status: <section 4.4, as data: setting, guidance_quote or null, pages with read date, value_run, value_source>
reassignment_microseconds: {mode: "recorded_only", separate_line: true, C0: [...], C1: [...]}
shutdown_margin: {mode: "recorded_only", separate_line: true, grace_seconds: 30, C0: <per repeat {repeat, shutdown_outcome, receipt_microseconds, process_end_microseconds}>, C1: <same>}
consumer_errors: <per configuration, per repeat {repeat, subject, witness}>
partition_events: <per configuration, per repeat, the candidate's partition_events and subject_commit_entries_after_stop>
archives: {C0: {archive_complete: true, gaps: [], manifest_sha256: "5c1ed1f49c056fe5183a25e7813e37af51a9a66f1a5355f7400cc2d05734a274"},
           C1: {archive_complete: true, gaps: [], manifest_sha256: "112552bff324adbd1a26131c770fcce045b5164212167948620ead5724621f21"}}
pod_stop: <per configuration, per repeat: issued_at, terminated.finished_at, terminated.exit_code, node, from pod-stop.json>
broker_connection_counts: <per configuration, per repeat: {repeat, role, maximum, first_post_drain, lower_bound} from broker_count>
environment: {namespace_sku: "Premium", processing_units: 1, region: "uksouth",
              node_size: "Standard_D4ds_v5", node_size_source: "inferred from infra/cluster/aks.tf lines 35, 44 and 51 at the base commit; not captured by the run"}
versions: <C0 candidate versions object; G2 requires the C1 object to be equal>
mutation_acceptance: {workflow_run_id: 46235885927, commit: "fa38b1caa7d9cd64ff6fdbb9d7f38d39e9ecd465", measurement_complete: true, break_passed: true,
                      summary_sha256: <pinned>, relevance_check: {base: "fa38b1caa7d9cd64ff6fdbb9d7f38d39e9ecd465", head: "0f16553f64a0a636e0699c58c06b9f7f941dc2d4", status: "not_applicable"}}
inputs: <one object per pinned input: name, source, sha256>
```

Absent never becomes zero: no key holds 0 or an empty list for an unavailable measurement. `gaps: []` is the receipt's own list and `early_removal.repeats: []` the computed empty set.

### 4.6 `results/C18/2026-11-29.md`

ASCII only. A time is `microseconds / 1e6` with Python `'.3f'`, in seconds; a range is `<min> to <max>` over a configuration's five repeats. Here: takeover C0 `0.230 to 2.986`, C1 `34.790 to 40.808`; receipt margin C0 `0.092 to 0.198`, C1 `0.020 to 0.274`; process-end margin C0 `-0.102 to 0.415`, C1 `-0.249 to 0.390`.

Title line, exactly:

`# C18: with Close the other member took over 0.230 to 2.986 s after the stop and processed nothing twice; with Dispose only it took over 34.790 to 40.808 s after and processed 5 messages again; in both, some messages were marked done without being processed`

Then this three-sentence summary, exactly, with ranges rendered:

> In run 46239450604 on Event Hubs Premium, a consumer in a two-member group was stopped by deleting its pod 60 s after the start line, and the other member took over its partitions {C0 takeover} s after the stop when it called `Close`, and {C1 takeover} s after when it called only `Dispose`, in five repeats each. All four predictions held, so the proposed verdict is `confirmed`: `Close` handed over before the session timeout and committed its final offsets, and `Dispose` waited for the session timeout and left 5 processed messages to be processed again. Separately, 6 messages under `Close` and 70 under `Dispose` were marked done without being processed, which does not change the verdict; the workload is synthetic.

Then the line ``Proposed verdict: `confirmed`.``

Then `## In plain words`, before any section that uses a verifier term. Paragraphs, exactly:

1. `**What was tested.** Two consumers share a group. The subject's pod is deleted 60 s after the start line, which sends it SIGTERM with the chart's 30 s grace. It finishes the message in progress and shuts down. In the first setting (C0) it calls \`Close\`, which commits its offsets and tells the group it is leaving. In the second (C1) it calls only \`Dispose\`, which does neither, so the group waits for the session timeout of 30000 ms to remove it. "Marked done" means the group's committed offset for a partition has moved past a message, so no member will read it again.`
2. `**What was measured.** With \`Close\`, the other member held the subject's partitions {C0 takeover} s after the stop, and no message was processed twice. With \`Dispose\` only, it held them {C1 takeover} s after the stop, and {C1 again by repeat} messages were processed again in the five repeats. In each repeat the subject wrote its shutdown receipt {receipt margin} s after the stop and its process ended {process-end margin} s after, against the 30 s grace. Each repeat sent 600 synthetic messages over 150 s.`
3. `**Messages marked done without being processed.**` followed by the attribution result in the case section 4.3 names, then the guidance status of section 4.4, then the classification of open question 2. Pending open questions 1 and 2.
4. `**What the verdict means and does not mean.** The 27 s and 45 s bounds come from the session timeout, the heartbeat interval and a 15 s rebalance allowance; the allowance is a policy value chosen before the run, not a measurement. The result shows how \`Close\` and \`Dispose\` hand over partitions on Event Hubs in this setup. It does not test a grace period shorter than the shutdown, so it does not show what happens when SIGKILL arrives before \`Close\` returns.`

Then these sections, in order:
1. `## What was tested`: the stop point and the window policy, each verbatim from `assessment_rules` with YAML folding, preceded by `Stop point (from the expected outcome):` and `Window policy (from the expected outcome):`; and the sentence "The workload is synthetic and its load lasts 150 s, the same as C01's."
2. `## Results by repeat`: one table per configuration (`C0, Close` and `C1, Dispose only`) with columns `Repeat`, `Status`, `Takeover (s)`, `Processed again`, `Committed, never processed`, `Shutdown outcome`, `Receipt margin (s)`, `Process end margin (s)`, `Subject commits after stop`. Then the sentence: "Takeover is the verifier's `reassignment`, from the subject's `stop_observed` row to the witness's first assignment that holds the subject's partitions. The process-end margin compares two clocks at one-second precision, so a small negative value is expected."
3. `## Hypotheses`, one line each, exactly:
   - `- H1, Close hands over before the session timeout (C0): holds. All five takeovers, {C0 takeover} s, are below 27 s.`
   - `- H3, Close commits final offsets (C0): holds. No message was processed twice in any repeat.`
   - `- H2, Dispose waits for the session timeout (C1): holds. All five takeovers, {C1 takeover} s, are in the window from 27 s up to but not including 45 s.`
   - `- H4, Dispose skips the final commit (C1): holds. 5 messages were processed again over the five repeats.`
   - `- Early removal, a finding on its own line: none. No takeover under Dispose came before 27 s.`
   - `- Committed, never processed, a finding on its own line: present in both configurations ({C0 list} under Close, {C1 list} under Dispose). See "Messages marked done without being processed".`
4. `## Messages marked done without being processed`: the attribution table of section 4.3, the label totals, and the guidance status of section 4.4.
5. `## Shutdown and partition events`: per repeat, the two margins against the 30 s grace; the sentence "The C18 smoke measured an idle member only; the margins here are the first measurement with a message in flight."; the consumer-error counts (0 in every repeat); the partition-event counts and subject commits after the stop; and the K-28 text of `text_must_state`, verbatim.
6. `## Producer side and broker connections`: as in the C01 report, from each repeat's `counts` and `broker_count`.
7. `## Run validity and evidence`: both candidates `complete_valid` with no reasons; both archive receipts `archive_complete` true with no gaps, each with its manifest SHA-256; per configuration, links to the three artifacts and the member paths of each repeat's `pod-stop.json`, `pods.stop.json` and witness `pods.json`; the sentence "Both consumers of every repeat ran on the same `workload` node; every subject and witness container exited with code 0."; `Artifacts expire 2027-02-27T07:45:34Z.`
8. `## Environment and versions`: Namespace SKU Premium, 1 processing unit and region uksouth, cited by log line number (`probe.log` lines 1605, 1590 and 1599; `full-C3.log` lines 1411, 1396 and 1405), no log text quoted; node size `Standard_D4ds_v5`, inferred from `infra/cluster/aks.tf` lines 35, 44 and 51 and not captured; the `versions` object; `source_commit`; each phase's `worker_started_utc` and `judge_completed_utc`.
9. `## Mutation acceptance`: run 46235885927, commit `fa38b1caa7d9cd64ff6fdbb9d7f38d39e9ecd465`, `measurement_complete` true, `break_passed` true, the summary SHA-256, and the sentence "The mutation relevance check from that commit to the run head `0f16553f64a0a636e0699c58c06b9f7f941dc2d4` reports `not_applicable`, so no mutation input changed in between (docs/agents/factory.md \"Evidence pack\")."
10. `## Not tested`, exactly these lines, from `text_must_state` and the blueprint section 12 C18 row (line 1339):
    - `- A grace period shorter than the shutdown (K-03): not tested; only the margin is measured.`
    - `- A shell-form \`ENTRYPOINT\` image (K-02): not tested.`
    - `- Producer flush on shutdown (K-04): not tested.`
    - `- Shutdown commit with auto-commit off (K-56): not tested.`
    - `- The lost half of K-28: not tested; no configuration loses its partitions while still running.`
11. `## Sources`: the run and its artifacts; `scenarios/C18/scenario.yaml` and `expected.yaml` at the run head with their SHA-256; the two requirement sources; Confluent.Kafka v2.16.0 and librdkafka v2.16.0 sources listed in `expected.yaml` `sources`, and librdkafka `CONFIGURATION.md` lines 138, 139, 140 and 206; the two Microsoft pages with their read date; this repository at the base commit: `BaselineSettingsCatalog.cs` lines 179, 181, 183, 185 and 207 to 214, `KafkaSettingDefinition.cs` line 38, `ConsumerProcessingWorker.cs` lines 79 to 96 and 282 to 289, `ConsumerRecordCodec.cs` lines 75 to 106, `ConsumerJudgement.cs` lines 94, 99 to 110 and 118 to 126, `infra/cluster/aks.tf` lines 35, 44 and 51; the mutation run; the generator and receipt.

The report names no earlier C18 run (AGENTS.md GOVERNANCE "Verdict integrity"). Each `text_must_state` item maps as follows: stop point and window policy to "What was tested"; synthetic workload and 150 s to "What was tested" and paragraph 2; the four untested folds to "Not tested"; each repeat's two margins to "Results by repeat" and "Shutdown and partition events"; the smoke sentence and K-28 text to "Shutdown and partition events".

### 4.7 `README.md` line 47

Replace line 47 with exactly the row the generator prints, of the form `| C18 | Graceful shutdown | <text> | confirmed | [Report](results/C18/2026-11-29.md) |`, where `<text>` is pinned in the revision that answers open questions 1 and 2, because it states the attribution and classification.

### 4.8 Mutation acceptance (prerequisite)

Evidence, 2026-11-29: run [46235885927](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/46235885927) of `verifier-c5-mutation.yml`, `workflow_dispatch` on `main` at `fa38b1caa7d9cd64ff6fdbb9d7f38d39e9ecd465`, `success`, is the newest run in the workflow's runs list. `fa38b1ca` is an ancestor of the run head. `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base fa38b1caa7d9cd64ff6fdbb9d7f38d39e9ecd465 --head <sha> --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, run from the repository root, printed `{"reasons": [], "status": "not_applicable"}` for head `0f16553f64a0a636e0699c58c06b9f7f941dc2d4` and for head `5827218da825efe2dc1489f9f3bf4d91f3dcf66d`. The implementer reads the summary artifact and requires `measurement_complete` true, `break_passed` true and `commit` `fa38b1caa7d9cd64ff6fdbb9d7f38d39e9ecd465` (G10), and that no newer completed run on `main` failed.

## 5. Requirements

- R1. WHEN the generator starts, THEN it checks every pinned hash, and fails `G1` on any difference.
- R2. WHEN both candidates are read, THEN each has `scenario_id` `C18`, `configuration_id` and `phase` equal to its configuration, `run_id` `c18-46239450604-1`, `source_commit` `0f16553f64a0a636e0699c58c06b9f7f941dc2d4`, `synthetic` true, root `status` and `consumer.status` `complete_valid` with empty `reasons`, and exactly repeats 1 to 5, each `complete_valid` with empty `reasons`; and the two `versions` objects are equal. Otherwise `G2`.
- R3. WHEN the rules of section 4.2 are recomputed, THEN each result, recorded value and precondition equals section 4.2. G3 compares rules in the table's row order, then preconditions in order, and reports the first difference as `FAIL G3: <rule> <computed>, expected <pinned>` or `FAIL G3: precondition <n>`. Otherwise the implementer stops (a finding, not a fix).
- R4. WHEN root counts are compared, THEN each root `counts` and `consumer.counts` key equals the sum over repeats. Otherwise `G4`.
- R5. WHEN the archive receipts are read, THEN each has `archive_complete` true, `gaps` `[]`, `kind` `run_evidence_archive_receipt`, `identity` with `github_run_id` `"46239450604"`, `github_run_attempt` 1, `phase` equal to its configuration, `run_id` `c18-46239450604-1` and `source_commit` `0f16553f64a0a636e0699c58c06b9f7f941dc2d4`, and `manifest.sha256` equal to the manifest member hash. Otherwise `G5`.
- R6. WHEN the attribution inputs are read, THEN each matches the `sha256` its archive manifest records for that object. Otherwise `G6`. Pending open question 1.
- R7. WHEN run with `--check`, THEN the rendered JSON and report equal the committed files byte for byte, and the printed README row equals line 47. Otherwise `G7`.
- R8. WHEN the report and README row are rendered, THEN they contain only ASCII. Otherwise `G8`.
- R9. WHEN the report is rendered, THEN it contains verbatim the title, summary, the fixed paragraphs of `## In plain words`, the quotations, the six hypothesis lines and the five "Not tested" lines; `## In plain words` precedes `## What was tested`; and no text before `## In plain words` contains `committed_never_processed`, `reassignment`, `complete_valid`, `H1` or `processed_again`. Otherwise `G9`.
- R10. WHEN the mutation summary is read, THEN `measurement_complete` and `break_passed` are true and `commit` is `fa38b1caa7d9cd64ff6fdbb9d7f38d39e9ecd465`. Otherwise `G10`.
- R11. WHEN N is computed for a repeat, THEN its size equals that repeat's `committed_never_processed`, and each member of N has exactly one label. Otherwise `G11`, and the implementer stops (a finding).
- R12. The checks run in the order G1, G2, G3, G4, G5, G6, G10, G11, then rendering, G8, G9, and G7 only with `--check`. The first failure prints `FAIL G<n>: <reason>` and exits 1.
- R13. `--self-test` runs the real inputs, printing `PASS real_inputs`, then each case of section 7 on an in-memory copy (hash cases before G1, others after), printing `PASS <case>` when it fails at its expected check with the expected reason prefix, and exits 0 only if every case matched.

## 6. Invariants and safety rules

- No edit to an expected outcome, verdict rule, verifier output or candidate; `scenarios/C18/expected.yaml` stays as on `main` (AGENTS.md GOVERNANCE "Verdict integrity"; issue requirement 3). A recomputation that disagrees with a candidate or section 4.2 is a finding: stop under section 11.
- No dispatch by the implementer, no Azure access, no secret, tenant ID or subscription ID (hard safety rules 2, 3 and 7). Log lines are cited by number; the generator copies no log text.
- No number that was not measured or computed by script (hard safety rule 11; docs/agents/pull-requests.md rule 4). Every causal step the run did not measure is labelled an inference with its source (docs/agents/pull-requests.md rule 2).
- The attribution labels describe what the records show. The report states no cause beyond the label rule and the cited sources (decision 7254840798 point 3).
- The published results show run 46239450604 only. The pull request is labelled `verdict`, touches protected paths and is merged by Hari only.

## 7. Test map

The tests are the generator's `--self-test` cases; each changes one value in memory. No existing test changes. Standing fixture rule (plan rule 2), should an existing test's fixture be rejected by a new check: the implementer does exactly one of (a) change the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises, or (b) where invalid input is the test's purpose, keep the input and change the expected values to exactly what the checks produce. It never removes a case, loosens an assertion or changes a check, and lists each change with the check that forces it in the PR implementation notes, which the cold review and Codex review check.

| Req | Case | Change | Expected |
|---|---|---|---|
| R1 | `hash_c0_candidate` | one byte of the C0 `candidate.json` member | `FAIL G1` |
| R1 | `expected_yaml_edit` | one byte of `expected.yaml` | `FAIL G1` |
| R1 | `mutation_hash` | one byte of `summary.json` | `FAIL G1` |
| R2 | `c1_repeat_status` | C1 repeat 3 `consumer.status` to `incomplete` | `FAIL G2` |
| R2 | `versions_differ` | C1 `versions.librdkafka` to `2.15.0` | `FAIL G2` |
| R3 | `h1_at_bound` | C0 repeat 5 `reassignment.microseconds` to 27000000 | `FAIL G3: configurations.C0.H1_close_hands_over_before_session_timeout contradicted, expected holds` |
| R3 | `h1_below_bound` | C0 repeat 5 to 26999999 | `FAIL G3: both.reassignment` (H1 still holds) |
| R3 | `h1_null` | C0 repeat 1 `microseconds` null, `unavailable_reason` `different_nodes` | `FAIL G3: configurations.C0.H1_close_hands_over_before_session_timeout inconclusive, expected holds` |
| R3 | `h3_one` | C0 repeat 2 `processed_again` and `processed_again_extra_rows` to 1, `processed_once` to 599 | `FAIL G3: configurations.C0.H3_close_commits_final_offsets contradicted, expected holds` |
| R3 | `h2_lower_bound` | C1 repeat 2 to 27000000 | `FAIL G3: both.reassignment` (H2 holds; no early removal) |
| R3 | `h2_early` | C1 repeat 2 to 26999999 | `FAIL G3: configurations.C1.H2_dispose_waits_for_session_timeout inconclusive, expected holds` |
| R3 | `h2_below_upper` | C1 repeat 5 to 44999999 | `FAIL G3: both.reassignment` (H2 holds) |
| R3 | `h2_at_upper` | C1 repeat 5 to 45000000 | `FAIL G3: configurations.C1.H2_dispose_waits_for_session_timeout contradicted, expected holds` |
| R3 | `h4_zero` | all C1 `processed_again` and extra rows to 0, `processed_once` raised by the same amount | `FAIL G3: configurations.C1.H4_dispose_skips_final_commit contradicted, expected holds` |
| R3 | `cnp_zero` | every repeat's `committed_never_processed` to 0, `processed_once` raised to keep the sum 600 | `FAIL G3: both.committed_never_processed` |
| R3 | `margin_changed` | C1 repeat 3 `process_end_microseconds` to -248718 | `FAIL G3: both.shutdown_margin` |
| R3 | `count_sum_short` | C0 repeat 3 `processed_once` 600 to 599 | `FAIL G3: precondition 2` |
| R3 | `kill_count_set` | C1 repeat 4 `kill_count` to 1 | `FAIL G3: precondition 1` |
| R3 | `delete_failed` | C0 repeat 2 `pod-stop.json` `delete_exit_code` to 1 | `FAIL G3: precondition 3` |
| R3 | `node_split` | C1 repeat 1 witness `spec.nodeName` to another name | `FAIL G3: precondition 3` |
| R4 | `root_sum` | C1 root `consumer.counts.committed_never_processed` 70 to 69 | `FAIL G4` |
| R5 | `archive_gap` | C0 receipt `gaps` to `["x"]` | `FAIL G5` |
| R10 | `mutation_incomplete` | summary `measurement_complete` to false | `FAIL G10` |
| R8 | `non_ascii` | an en dash in the rendered report | `FAIL G8` |
| R9 | `verifier_term_early` | `reassignment` inserted in the summary | `FAIL G9` |
| R7 | `report_edit` | one table cell of the committed report, with `--check` | `FAIL G7` |

Attribution cases (R6, R11), each on a synthetic two-partition fixture held in the generator, with literal labels: subject commit offset 13 on partition 4 before handover and never-processed offset 12 there gives `B`; no subject commit on partition 4, witness first offset 15 after handover and never-processed offsets 12 to 14 give `A` for each; subject commit offset 12 on partition 4 (so 12 is not passed), witness first offset 15 and never-processed offset 12 give `neither`; boundary `C_sub = o + 1` gives `B` and `C_sub = o` does not; boundary `W_first = o + 1` gives `A` and `W_first = o` is impossible (o would be processed) and is rejected as `FAIL G11`; a never-processed set one larger than the candidate's count gives `FAIL G11`; an attribution input with a changed byte gives `FAIL G6`. The full case list with literal values is pinned in the revision that answers open question 1, because the fixture rows take the record shape the chosen input route yields.

Boundaries: H1 reads 27000000 as contradicted and 26999999 as holding; H2 reads 27000000 as inside, 26999999 as early, 44999999 as inside and 45000000 as contradicted; H3 reads `processed_again` 0 and 1; H4 reads the sum 5 (pass) and 0; the finding reads the counts as run and all 0; the count precondition reads 600 and 599.

## 8. Deployment assumptions

None. The pull request deploys nothing and runs no code against a container, image, chart or runtime. All live evidence is recorded output of the completed run, pinned by hash; no assumption about an open or fresh connection, or an idle or loaded state, is relied on.

## 9. Acceptance

Run from the repository root, with the inputs of section 4.1 in a scratch directory `$IN` outside the repository.

1. `sha256sum` of each ZIP, member and log equals section 4.1, each ZIP hash equals its artifact API `digest`, and the mutation summary and attribution inputs are pinned. Evidence: the output in the receipt.
2. `python3 -I docs/operations/evidence/issue-649-c18-verdict/make_results.py --inputs "$IN"` writes the two results files and prints the README row. Evidence: exit 0.
3. The same with `--check`. Evidence: exit 0 and `PASS check`.
4. The same with `--self-test`. Evidence: `PASS real_inputs` and one `PASS <case>` per case, exit 0.
5. `python3 -m json.tool results/C18/2026-11-29.json > /dev/null`. Evidence: exit 0.
6. The mutation relevance check of section 4.8 from `fa38b1caa7d9cd64ff6fdbb9d7f38d39e9ecd465` to the run head and to `origin/main` prints `not_applicable`, and the runs list shows 46235885927 as the newest completed `verifier-c5-mutation.yml` run on `main`. Evidence: outputs in the receipt.
7. `npm run check:docs`. Evidence: no warning on a changed file, or each explained in the pull request.
8. `LC_ALL=C grep -rnP '[^\x00-\x7F]' results/C18/ docs/operations/evidence/issue-649-c18-verdict/` and the same on line 47 of `README.md`. Evidence: no output.
9. `git diff --name-only origin/main...HEAD` lists exactly the five paths of section 3, and `git diff origin/main...HEAD -- README.md` changes only line 47.
10. Cold review under AGENTS.md "Before opening a pull request" rule 8; Codex review and Codex security review requested as hard safety rule 10 allows; the pull request labelled `verdict`.

`scripts/verify-dotnet.sh` is not required: no file under `src/` or `tests/` changes (docs/agents/pull-requests.md "Verification gates", last paragraph).

## 10. Sources

- Run [46239450604](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/46239450604), its artifacts and job logs, read 2026-11-29 through the GitHub REST API.
- Mutation run [46235885927](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/46235885927) and the runs list of `verifier-c5-mutation.yml`, read 2026-11-29.
- librdkafka v2.16.0 [`CONFIGURATION.md`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md) (SHA-256 `b68b3e195018f0b77f32ddf9f2dde9c71642631e963571e5e382255a5d326f89`, fetched with `curl` from `raw.githubusercontent.com` on 2026-11-29), lines 138, 139, 140 and 206.
- Microsoft, [Apache Kafka client configurations for Azure Event Hubs](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-configurations) and [Migrate to Azure Event Hubs for Apache Kafka](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-migration-guide), read 2026-11-29 with the Microsoft Learn MCP tools.
- This repository at the base commit: the files and lines cited in sections 4.3, 4.4 and 4.6.
- `scenarios/C18/expected.yaml`, `scenarios/C18/scenario.yaml`, docs/blueprint.md lines 244, 743, 804, 1239 and 1339, and docs/operations/verifier-contract.md line 128.

## 11. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope; when a pinned hash differs from a fresh download; when G2 to G6, G10 or G11 fails on the real inputs (a finding under "Verdict integrity", not a fix); when a predecessor pull request is not merged; when a `verifier-c5-mutation.yml` run on `main` newer than 46235885927 has completed without success; or when any open question below is unanswered.

## 12. Choices made under "Act or ask"

Ordinary reversible choices within authority (docs/agents/factory.md "Act or ask"); Hari may change any when he reviews the verdict pull request.

1. Shape: the C01 verdict shape, five files, date 2026-11-29.
2. Times are rendered to milliseconds (`'.3f'`), because the C0 takeovers are near 1 s and one decimal would hide their spread.
3. "Marked done" is defined once in paragraph 1, as in the C01 report; verifier names appear only after the plain words.
4. The attribution rule of section 4.3 makes the issue's mechanism definitions testable. Label `B` tests the effect mechanism B describes (a commit past an unprocessed message) whatever its cause, so a `B` label is reported even though its stated cause is excluded by configuration.

## 13. Deferred work

1. The stale sentence in `docs/operations/consumer-workflow.md` line 57, reported in [#613 7252675919](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/613#issuecomment-7252675919): not on the verdict path (no published number or rule depends on it); out of this plan's scope; Hari decides under open question 3. Completion evidence: the line no longer says the judge and verifier do not accept C18. Blocks no gate.

## 14. Plan-check answers

(a) No step's effort scales with a number unknown at planning time once open question 1 is answered: the inputs are two candidates, two archive receipts and manifests, two pods artifacts, two logs, one mutation summary and, for the attribution, at most two records and one `result.json` per repeat (30 objects for ten repeats). The never-processed set has 76 members in total (the candidates' counts), so the attribution work is bounded by that number.

(b) The parent split row says only one verdict pull request each for C18, C06 and C04. This plan is stricter: it adds the recomputation of every `expected.yaml` rule, archive and mutation checks, the plain-words order check and the self-test, as docs/agents/pull-requests.md rules 2 and 4 and AGENTS.md "Verdict integrity" require; and the attribution and guidance sections, which the issue body requires.

(c) Dependencies neither on `main` nor in the pull request: the run's artifacts and logs, recorded output pinned by hash and retained until 2027-02-27T07:45:34Z; the mutation summary of run 46235885927, to be pinned; the archived consumer records and `result.json` objects, which no session can read today (open question 1); the librdkafka file, pinned by tag and hash; the Microsoft pages, not versioned, read 2026-11-29. No deployment assumption exists (section 8).

## 15. Open questions for Hari

1. **How does the evidence for the attribution reach the generator?** Why it is open: the per-message evidence the issue requires (each member's `processed` and `commit` rows, and each repeat's partition window) exists only in the private run-evidence archive (`archive-manifest.json` objects of kind `consumer_record` and `verifier_output`, account `stparchwellarca01prod1`, container `run-evidence`). The GitHub artifacts hold only counts and offsets read at the end, and the consumer pod logs are empty. No agent session holds Azure credentials (AGENTS.md hard safety rule 3), so neither this planner nor the implementer can read them. Options:
   - A (recommended): a prerequisite pull request adds a `workflow_dispatch`-only workflow that, on `main`, reads the named archive objects of run 46239450604 for the six repeats with messages in N (C0 repeat 1 and C1 repeats 1 to 5) with the existing evidence-reader identity, checks each against its manifest SHA-256, and uploads them as a GitHub artifact; then one dispatch. It needs your merge of a new workflow (hard safety rule 8) and a dispatch decision naming the workflow, its inputs and one run. It also makes those records public: they hold synthetic keys, partitions, offsets, pod names and timestamps; the registrations also hold effective settings, including `bootstrap.servers`. Whether that is acceptable is your call; a variant uploads only the `processed`, `commit`, `partition_event` and `stop_observed` rows without registrations.
   - B: you download those objects yourself and commit them under `docs/operations/evidence/issue-649-c18-verdict/inputs/` on a branch, which the implementer pins by hash.
   - C: publish without message-level attribution. The report states that mechanism B's stated cause is excluded by configuration (section 4.3), that mechanism A is consistent with `expected.yaml` but not shown per message, and that the per-message evidence exists in the archive unpublished. This relaxes issue requirement 1.
   Effect on the verdict route: none on the verdict, which the candidates decide; it decides when and how the separate finding is published.
2. **How is the finding classified when the setting is the client default and the guidance names no value?** Decision 7254840798 point 2 offers two classes: against the guidance (the guidance recommends the value), or against client defaults the guidance leaves unaddressed. For `auto.offset.reset`, the configurations page names no value but says "If a configuration isn't listed here, use the Kafka client default value", and C18 ran the default's alias `latest`. Options: (a, recommended) "against a client default that Microsoft's page does not name, although its general rule is to keep unlisted settings at their defaults", quoting both; (b) "against Microsoft's guidance", reading the general rule as a recommendation of `latest`; (c) "against client defaults the guidance leaves unaddressed", omitting the general rule. For any message labelled `B`, the classification is "not explained by either setting", because both ran as stated in section 4.4.
3. **Does the verdict pull request also fix `docs/operations/consumer-workflow.md` line 57?** It says the judge and verifier do not accept C18 "yet", which has been false since #631 merged. Options: (a, recommended) add that one sentence to this pull request's scope, replaced by "The `judge` step and the verifier accept C01, C03, C10 and C18."; (b) leave it to a separate change.
