# C06 verdict contract-grade plan

Revision: 1. Base commit: `main` at `e59c6641598022e9530733a679f4a6cc8c275a91`.

This plan covers one pull request, `c06-verdict`. It publishes the C06 evidence pack and proposed verdict from run 47200909496: recomputed from the two phase candidates, both hypotheses hold, so the expected outcome selects `confirmed`. Separately, the `committed_never_processed` finding is present (2 messages in repeat 2 of C0), and which partitions held those 2 messages is not in the run's public evidence; open question Q1 asks Hari how the report meets the expected outcome's "with the partitions concerned".

Item: C06, static group membership across one stop and one rejoin of Job members, dynamic membership (C0) versus a shared `group.instance.id` (C1) [issue #680; parent #597, split entry 6]. Workload data is synthetic. Every number below is copied from a pinned run artifact or a cited source, or computed from them by script on 2026-12-04; no number is an estimate unless labelled.

## 1. What changed

Revision 1, the first revision. No earlier plan exists on #680.

## 2. Goal and authority

Goal: publish C06's proposed verdict with the evidence pack that docs/agents/factory.md "Evidence pack" requires, from run 47200909496 only, so Hari can approve or reject it.

Authority, in creation order. Files at `items/<issue>/state.md` are historical and not read (docs/agents/factory.md "Decision log", last paragraph).

1. [Issue body](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/680), author `haripraghash-bot` (`MEMBER`), created 2026-12-04T05:05:19Z, `updated_at` 2026-12-04T05:05:19Z when read. It names `Parent items: #597`, `Split entry: 6 (C06 verdict pull request)`, predecessor pull requests #672, #673 and #674, and the predecessor run 47200909496. Requirements: (1) `scenarios/C06/expected.yaml`, the verdict rules and anything under `results/` other than this verdict's new report are not changed, and a difference from the expected outcome is a finding; (2) each hypothesis is judged by the decision rules in `expected.yaml` against the candidates of run 47200909496, with the archive receipts cited, and inferences are labelled. Claude Code plans and implements; Hari approves the verdict and the report and merges.
2. The decisions the body cites, applied through the body: [#597 decision 7254869823](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7254869823) point 1 (each verdict follows its own scenario run; thumbs-up reported by `scripts/decision-log.py --issue 680 --issue 597`, exit 0), and [#650 decision 7392107383](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7392107383) (thumbs-up reported by `scripts/decision-log.py --issue 650`, exit 0). Point 3 of the latter keeps with Hari any change to `scenarios/C06/expected.yaml`, a verdict or `results/`, the verdict pull request itself and every merge of a Hari-only path.
3. The parent's split and batch decisions, through the body's `Split entry:` line: [#597 decision 7235680921](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7235680921) point 2 (the folds not tested are published as not tested) and [#597 decision 7236013792](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7236013792) point 2 (split entry 6 is one verdict pull request for C06).

No `## Decision` or `## Approval` comment exists on #680. Its one comment, [7401988115](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/680#issuecomment-7401988115), is a `## Control action` without the line `Engineering choice: decided by the control session`; it sets the route of this item and is read as evidence of that route, not as authority for this plan's content. Under docs/agents/factory.md "Item lifecycle" step 3, a parent decision changes this child's plan only when a decision on #680 adopts it; none does, so the parent decisions above apply only as the issue body restates them.

Predecessors: #672 (`c06-scenario`), #673 (`c06-workflow`) and #674 (`c06-verifier`) are merged (body; checked again by the implementer, section 11). The run head `e59c6641598022e9530733a679f4a6cc8c275a91` is the base commit, so `scenarios/`, `src/`, `charts/` and `infra/` are as the run used them.

Run evidence handed over: [#650 control action 7401978889](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7401978889) reports per-phase values and the artifact digests. It is not a source; every number here was re-read from the artifacts by script, and they agree. [#650 control action 7391979290](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7391979290) reports the mutation campaign; its values were re-read from the summary artifact (section 4.7).

Precedent: the C18 verdict, `items/649/plan-c18-verdict.md` revision 3 at `bf146e6a56aa1cb484da5a8caec701fd187c9859`, implemented by pull request #660. This plan follows its pull request 2 shape: a generator with a self-test, a receipt, the results JSON and report, and one README row.

Design authority on `main` at the base commit: `scenarios/C06/expected.yaml`, `scenarios/C06/scenario.yaml`; docs/blueprint.md ADR-022 (line 743) and "Amendment 1" (line 804), section 12 rows at lines 1227 and 1334; docs/agents/factory.md "Evidence pack"; AGENTS.md GOVERNANCE "Verdict integrity" and hard safety rules 2, 3, 7, 8 and 11.

Candidate selection: #680 is a child of the #597 split, entry 6, with no plan comment yet, so `plan-pr` selects its one pull request. It is one coherent piece (one evidence pack), so no split.

Implementing tool: Claude Code (issue body). Planning on `claude-opus-5-5`; implementation on `claude-sonnet-5-5` (CLAUDE.md "Model bindings").

## 3. Scope

| Path | Change | Protected |
|---|---|---|
| `results/C06/2026-12-03.json` | new | yes, `/results/` |
| `results/C06/2026-12-03.md` | new | yes, `/results/` |
| `README.md` | line 35, the C06 row, only | yes, `/*.md` |
| `docs/operations/evidence/issue-680-c06-verdict/make_results.py` | new | no |
| `docs/operations/evidence/issue-680-c06-verdict/receipt.md` | new | no |

The date is the run's UTC creation date, 2026-12-03 (run `created_at` 2026-12-03T20:54:22Z), as the C18 report used its run's date. The generator may start from a copy of `docs/operations/evidence/issue-649-c18-verdict/make_results.py` at the base commit (1330 lines by `wc -l`), with its attribution and extract parts removed.

Size estimate (estimate, 2026-12-04; basis: the C18 verdict files at the base commit by `wc -l`: a 1330-line generator, a 57-line receipt and a 204-line report, less the C18 attribution and guidance parts this item does not have): about 900 lines for `make_results.py`, 60 for `receipt.md`, 160 for the report, 1 changed line in `README.md`. The results JSON is generator output and is not estimated. Five files.

Paths that must not change: `scenarios/` (all, including `scenarios/C06/expected.yaml`), `src/`, `tests/`, `charts/`, `infra/`, `scripts/`, `.github/`, `docs/blueprint.md`, `docs/agents/`, `docs/operations/` except the new directory above, every other path under `results/` and `items/`, and every other line of `README.md`. No expected outcome, decision rule, verifier output or candidate is edited (AGENTS.md GOVERNANCE "Verdict integrity"). The implementer dispatches no workflow.

The results files are generator output, kept because the verdict step requires them (docs/agents/pull-requests.md rule 8, paragraph beginning "Some Code Review Rules flag work that only Hari can approve"). The pull request description lists those findings and leaves the merge to Hari.

## 4. External contracts

### 4.1 Inputs

The generator reads only these inputs from one directory `$IN`, each pinned by SHA-256. Each ZIP was downloaded on 2026-12-04 through `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/artifacts/<id>/zip`, and each ZIP hash equals the artifact API `digest`. Logs came from `gh api .../actions/jobs/<id>/logs`.

| File in `$IN` | Source | SHA-256 |
|---|---|---|
| `c06-C0-candidate.zip` | artifact 15779791027, `c06-C0-candidate-47200909496-1` | `3f3e142c804d2f9f7813c070b6f28be3d09870e0f416b0b2d901d1872cc3a53c` |
| its member `candidate.json` | | `1ec29156ec12c2ddfb8598e4de6fb1ef2fde48d3bba7c59920f790edd5b06c67` |
| `c06-C1-candidate.zip` | artifact 15785132085, `c06-C1-candidate-47200909496-1` | `f48902fbb41ffdcb413acae3ed7b0bb12d1e4a552fb9b7c0fc4ddcf19f2d41be` |
| its member `candidate.json` | | `9761e7726b9611b70687845988afd4bb966d601cb006e3f49946e06c900577b0` |
| `c06-C0-archive.zip` | artifact 15777759271, `c06-C0-archive-47200909496-1` | `d7046d38a05b9c75d680d53760a98a335d84847cf46f03f0e854cac68182a9c4` |
| its member `archive-receipt.json` | | `41271c7c8aa0f341afde9825f303a1de99919d2ac292561944a7e83dea99660f` |
| its member `archive-manifest.json` | | `55190d1ae02ea223f1adea335a5299e7dd486ea799c41b2acb17fc37779260b5` |
| `c06-C1-archive.zip` | artifact 15786842098, `c06-C1-archive-47200909496-1` | `872e2a65d65a905950f6268efabc45a84f74ce03bc14391d218772f147a31064` |
| its member `archive-receipt.json` | | `0fe172b7d464cfa0993bd436cb9522e653df627ba17e3e0108d26ef20b4ec56a` |
| its member `archive-manifest.json` | | `4b1a953b56cedec7fc91ffe442256d9ffeeeddd394191dd515f06db93582c50d` |
| `c06-C0-pods.zip` | artifact 15779816011, `c06-C0-pods-47200909496-1` | `3b2d55a9dc7a5f2dc0eb60c55ce0836c79555657ac3ae0bfdfc02a85682fb8ab` |
| `c06-C1-pods.zip` | artifact 15785391747, `c06-C1-pods-47200909496-1` | `067918e1e3f118d4e1892483be3c1bf65ae8c5229af51fc3dea43abdd8fa7e87` |
| `probe.log` | job 144591970822 (`probe`, ran C0) | `46a943e90462fb78f571987ec65c0ef987f37199baad3baa7c6c7961e514cdf7` |
| `full-C3.log` | job 144653711959 (`full-C3`, ran C1) | `78027d978234ab051c4e85df3b0783ea940b4c6e31ad5564ac70e6203b146e7f` |
| `c5-summary.zip` | artifact 15767051505, `c5-summary-47182649063-1`, of mutation run 47182649063 (section 4.7) | `4d3b265a6e19c705a8b093667d7401c943035734b1e694735cf241f1aa8e3335` |
| its member `summary.json` | | `8e989314a86bdf226e56a4760e354bdb98a34fd8b1a8994e239326f3d964bad2` |
| `scenarios/C06/expected.yaml` | working tree, equal to the base commit and the run head | `c5e262e6b6d16f1193ae7d7d76d47442498683ea741b2b7d477a652ef233159d` |
| `scenarios/C06/scenario.yaml` | working tree, equal to the base commit and the run head | `f24899c64177ec481d7cc4b14d4fb3f138319adceddab1bf0f0f71c8d2bbd83d` |

The generator holds every pinned hash as a constant and takes no hash argument. Each archive receipt's `manifest.sha256` equals its manifest member hash. Inside each pods ZIP, covered by its hash, the generator reads for each repeat `r` and phase digit `n` (0 for C0, 1 for C1): `c06-47200909496-1-c<n>-r<r>-consumer-subject/pod-stop.json` and `.../pods.stop.json`; `c06-47200909496-1-c<n>-r<r>-consumer-subject.successor/pods.json`; `c06-47200909496-1-c<n>-r<r>-consumer-witness/pods.json`; and the one member ending `.containers.enrichment-consumer.log` in each of the `consumer-subject.successor` and `consumer-witness` directories of that repeat (section 4.3). Run artifacts expire 2027-03-03T20:54:23Z. Phase mapping: `probe` ran C0 (2026-12-03T21:14:28Z to 22:32:04Z) and `full-C3` ran C1 (22:52:09Z to 2026-12-04T00:03:00Z); jobs `batch`, `batch-stop` and `full-C0` were skipped.

If any pinned hash differs from a fresh download, the implementer stops under section 11.

### 4.2 Pinned outcomes

The generator recomputes each rule of `scenarios/C06/expected.yaml` from the candidates, exactly as written there, and requires these results (G3):

| Rule | Recomputed result |
|---|---|
| `configurations.C1.H1_static_successor_rejoins_without_rebalance` | `holds` |
| `configurations.C1.successor_late` (finding) | no finding |
| `configurations.C0.H2_dynamic_stop_rebalances` | `holds` |
| `both.committed_never_processed` (finding) | finding: C0 `[0, 2, 0, 0, 0]`, C1 `[0, 0, 0, 0, 0]` |
| `both.processed_again` (recorded only) | C0 `[0, 0, 0, 0, 0]`, C1 `[0, 0, 0, 0, 0]` |
| `both.reassignment` (recorded only) | C0 microseconds `[1986679, 738089, 1284248, 2768708, 1173507]`, member `witness` in all five; C1 microseconds `[7537339, 7420698, 7392152, 7651681, 7649473]`, member `successor` in all five |
| `both.shutdown_margin` (recorded only) | receipt C0 `[303143, 233106, 82117, 132778, 34620]`, C1 `[155151, 143876, 103133, 110819, 71737]`; process end C0 `[39432, 463656, 292907, 37652, -290834]`, C1 `[440071, -512895, -357847, -377216, 112903]`; `shutdown_outcome` `ok` in all ten |
| `both.consumer_errors` (recorded only) | 0 for subject, successor and witness in all ten repeats |
| `both.partition_events` (recorded only) | C0 each repeat: subject `{assigned 0, revoked 1, lost 0}`, successor `{1, 2, 0}`, witness `{2, 3, 0}`; C1 each repeat: subject `{0, 1, 0}`, successor `{1, 2, 0}`, witness `{0, 1, 0}` |
| `verdict` | `confirmed` |

Values are microseconds. Also pinned and recorded, not judged: `witness_rebalance` C0 each repeat `{assigned 2, revoked 2, lost 0, observed_microseconds 117000000}`, C1 each repeat `{0, 0, 0, 117000000}`; `successor_same_partitions` true in all ten; `subject_commit_entries_after_stop` 15 in all ten.

Evaluation. A repeat is `complete_valid` when its candidate repeat `status` and `consumer.status` are both `complete_valid`. Under `assessment_rules.counted_repeats`, a repeat is counted when it is `complete_valid` and `consumer.reassignment.microseconds` is not null; H1's `contradicted_when` reads every `complete_valid` repeat. "All 5 repeats" means exactly repeats 1 to 5. For each hypothesis: `holds` when its `holds_when` is true; else `contradicted` when its `contradicted_when` is true; else `inconclusive`. With `w` the repeat's `witness_rebalance` and `ra` its `reassignment`:
- H1 (C1) holds when all 5 are counted and in each `ra.member` is `successor`, `ra.microseconds < 117000000`, `successor_same_partitions` is true, `w.observed_microseconds == 117000000`, and `w.assigned`, `w.revoked` and `w.lost` are each 0. Contradicted when in at least one `complete_valid` repeat `w.observed_microseconds == 117000000` and `w.assigned + w.revoked + w.lost >= 1`.
- `successor_late` (C1) is a finding when at least one counted repeat has `ra.microseconds >= 117000000` and `w.assigned`, `w.revoked` and `w.lost` each 0.
- H2 (C0) holds when all 5 are counted and in each `ra.member` is `witness`, `ra.microseconds < 117000000` and `w.assigned >= 1`. Contradicted when all 5 are counted and in at least one `w.observed_microseconds == 117000000` and `w.assigned`, `w.revoked` and `w.lost` are each 0.
- `committed_never_processed` is a finding when at least one counted repeat of either configuration has `counts.committed_never_processed >= 1`.
- The verdict is `confirmed` when H1 and H2 each hold, `contradicted` when H1 is contradicted and H2 holds, and otherwise `no_verdict` (`verdict.no_verdict_when`).

G3 also requires these preconditions, in this order:
1. In every repeat, `consumer.kill_count` is null, `consumer.reassignment.unavailable_reason` is null and `consumer.offset_read.outcome` is `success` with 32 `offsets` entries, each with `offset >= 0` and `error_code` 0.
2. In every repeat, `processed_once + processed_again + committed_never_processed` equals the repeat's producer `counts.ok`, which is 600, and `processed_again_extra_rows` equals `processed_again`.
3. In every repeat, `pod-stop.json` has `delete_exit_code` 0, `deletion_grace_period_seconds` 30 and `terminated.exit_code` 0; `pods.stop.json`, the successor's `pods.json` and the witness's `pods.json` each list one pod whose `enrichment-consumer` container terminated with exit code 0; and the subject's `pod-stop.json` `node` equals the successor's and the witness's pod `spec.nodeName`.
4. Each archive manifest has `archive_complete` true and no object with a non-null `gap_code`.

### 4.3 Partition evidence for the `committed_never_processed` finding

`expected.yaml` `configurations.both.committed_never_processed.text` says the finding "is reported on its own line, with the partitions concerned". The candidate gives counts only. The per-message consumer records that would name the 2 messages' partitions are in the private evidence archive (C0 manifest above); no session can read it, and C18 needed a separate workflow and Hari's acceptances to extract them ([#649 decision 7255375561](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/649#issuecomment-7255375561) point 1). How the report meets that sentence is open question Q1. This section pins the public evidence the report uses under Q1's recommended answer (a).

Rule. Every member ran `debug: cgrp` (`scenarios/C06/scenario.yaml` lines 43 and 47). For each repeat, the generator reads the successor's and the witness's `enrichment-consumer` logs (section 4.1) and selects each line matching, in full, the regular expression `^%7\|(\d+\.\d+)\|OFFSETFETCH\|[^|]*\| \[thrd:main\]: Adding document-events \[(\d+)\] back to pending list with offset (\S+)$` whose first group, read as seconds since 1970-01-01T00:00:00Z and compared in whole milliseconds, is at or after the subject's `pod-stop.json` `issued_at`, and whose third group is `INVALID`. The partitions of those lines form the repeat's set `P0` (partitions assigned after the stop with no committed offset). Inference, labelled in the report: such a line records that the group had no committed offset for that partition when the member was assigned it (librdkafka v2.16.0 `src/rdkafka_assignment.c` lines 215 to 220, the source comment on the branch whose debug call at lines 223 to 228 writes this line; source text, not documentation); with `auto.offset.reset` `latest` (`src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` line 185) the member then starts at the partition's end (librdkafka v2.16.0 `CONFIGURATION.md` line 206). The run does not log the reset itself.

Pinned result (G11), with the matching log line numbers (1-based) in the named member's log:

| Configuration | Repeat | `P0` | Lines |
|---|---|---|---|
| C0 | 1 | `[12, 26]` | 12: successor 153, witness 1283; 26: witness 1297, 1943 |
| C0 | 2 | `[12, 26]` | 12: successor 153, witness 1244; 26: witness 1258, 1833 |
| C0 | 3 | `[12, 26]` | 12: witness 1244; 26: witness 1258, 1833 |
| C0 | 4 | `[12, 26]` | 12: successor 153, witness 1245; 26: witness 1259, 1833 |
| C0 | 5 | `[12, 26]` | 12: witness 1289; 26: witness 1303, 1878 |
| C1 | 1 | `[12]` | 12: successor 153 |
| C1 | 2 | `[12]` | 12: successor 152 |
| C1 | 3 | `[12]` | 12: successor 152 |
| C1 | 4 | `[12]` | 12: successor 152 |
| C1 | 5 | `[12]` | 12: successor 152 |

What this shows and does not show: `P0` is the same in all five C0 repeats, and only repeat 2 had messages marked done without being processed. So `P0` names the partitions where the expected outcome's explanation could apply, not the partitions that held the 2 messages, and the split of the 2 messages between partitions 12 and 26 (or whether both were on one) is not in the public evidence. The report says exactly that (section 4.5, `## Messages marked done without being processed`).

### 4.4 `results/C06/2026-12-03.json`

Written as `json.dumps(document, indent=2, ensure_ascii=True) + "\n"`. Top-level keys exactly `publication` and `candidates`, in that order; `candidates` has exactly `C0` and `C1`, each JSON-equal to its pinned `candidate.json` member. `publication` has exactly these keys, in this order; `<...>` marks a value copied from the named input.

```
item: "C06"
workload: "synthetic"
run: {workflow_run_id: 47200909496, attempt: 1, event: "workflow_dispatch", ref: "main",
      head_sha: "e59c6641598022e9530733a679f4a6cc8c275a91", created_at: "2026-12-03T20:54:22Z",
      conclusion: "success", run_id: "c06-47200909496-1"}
expected_outcome: {path: "scenarios/C06/expected.yaml", sha256: "c5e262e6b6d16f1193ae7d7d76d47442498683ea741b2b7d477a652ef233159d"}
scenario_definition: {path: "scenarios/C06/scenario.yaml", sha256: "f24899c64177ec481d7cc4b14d4fb3f138319adceddab1bf0f0f71c8d2bbd83d"}
proposed_verdict: "confirmed"
rule: "scenarios/C06/expected.yaml verdict.confirmed_when: H1 and H2 each hold."
stop_point: <expected.yaml assessment_rules.stop_point, verbatim, whitespace folded as YAML folds it>
window_policy: <expected.yaml assessment_rules.window_policy, folded likewise>
hypotheses:
  H1_static_successor_rejoins_without_rebalance: {configuration: "C1", result: "holds", below_microseconds: 117000000}
  H2_dynamic_stop_rebalances: {configuration: "C0", result: "holds", below_microseconds: 117000000}
successor_late: {C1: {finding: false, repeats: []}, separate_line: true}
committed_never_processed: {finding: true, separate_line: true, C0: [0, 2, 0, 0, 0], C1: [0, 0, 0, 0, 0],
                            partitions_concerned: null,
                            partition_evidence: {rule: "items/680/plan-c06-verdict.md section 4.3", inference: true,
                                                 entries: <section 4.3 table: per configuration and repeat, {repeat, partitions, lines: [{partition, member, line}]}>}}
processed_again: {mode: "recorded_only", C0: [0, 0, 0, 0, 0], C1: [0, 0, 0, 0, 0]}
reassignment: {mode: "recorded_only", separate_line: true, C0: <per repeat {repeat, microseconds, member}>, C1: <same>}
witness_rebalance: <per configuration, per repeat, the candidate's witness_rebalance>
shutdown_margin: {mode: "recorded_only", separate_line: true, grace_seconds: 30, C0: <per repeat {repeat, shutdown_outcome, receipt_microseconds, process_end_microseconds}>, C1: <same>}
consumer_errors: <per configuration, per repeat {repeat, subject, successor, witness}>
partition_events: <per configuration, per repeat, the candidate's partition_events, successor_same_partitions and subject_commit_entries_after_stop>
archives: {C0: {archive_complete: true, gaps: [], manifest_sha256: "55190d1ae02ea223f1adea335a5299e7dd486ea799c41b2acb17fc37779260b5"},
           C1: {archive_complete: true, gaps: [], manifest_sha256: "4b1a953b56cedec7fc91ffe442256d9ffeeeddd394191dd515f06db93582c50d"}}
pod_stop: <per configuration, per repeat: issued_at, terminated.finished_at, terminated.exit_code, node, from pod-stop.json>
producer_counts: <per configuration, per repeat {repeat, ok, loss, phantom, reported_failure, duplicate, reorder}>
broker_connection_counts: <per configuration, per repeat: {repeat, role, maximum, first_post_drain, lower_bound} from broker_count>
environment: {namespace_sku: "Premium", processing_units: 1, region: "uksouth",
              node_size: "Standard_D4ds_v5", node_size_source: "inferred from infra/cluster/aks.tf lines 35, 44 and 51 at the base commit; not captured by the run"}
versions: <C0 candidate versions object; G2 requires the C1 object to be equal>
mutation_acceptance: {workflow_run_id: 47182649063, commit: "e59c6641598022e9530733a679f4a6cc8c275a91", measurement_complete: true, break_passed: true,
                      summary_sha256: "8e989314a86bdf226e56a4760e354bdb98a34fd8b1a8994e239326f3d964bad2", relevance_check: {base: "e59c6641598022e9530733a679f4a6cc8c275a91", head: "e59c6641598022e9530733a679f4a6cc8c275a91", status: "not_applicable"}}
inputs: <one object per pinned input: name, source, sha256>
```

`partitions_concerned` is `null` because the evidence does not determine it (section 4.3); it is never an empty list. Absent never becomes zero: no key holds 0 or an empty list for an unavailable measurement. `gaps: []` is the receipt's own list and `successor_late.repeats: []` the computed empty set. If Hari answers Q1 other than (a), the revision that applies it pins this key and section 4.3 again.

### 4.5 `results/C06/2026-12-03.md`

ASCII only. A time is `microseconds / 1e6` with Python `'.3f'`, in seconds; a range is `<min> to <max>` over a configuration's five repeats. Here: C1 successor hold `7.392 to 7.652`; C0 witness takeover `0.738 to 2.769`; receipt margin C0 `0.035 to 0.303`, C1 `0.072 to 0.155`; process-end margin C0 `-0.291 to 0.464`, C1 `-0.513 to 0.440`.

Title line, exactly:

`# C06: with a shared group.instance.id the restarted consumer got its partitions back 7.392 to 7.652 s after the stop and the other member saw no rebalance; without it the other member took them over 0.738 to 2.769 s after the stop through a rebalance`

Then this three-sentence summary, exactly, with ranges rendered:

> In run 47200909496 on Event Hubs Premium, a consumer in a two-member group was stopped by deleting its pod 60 s after the start line and then replaced by a new Job with the same name, in five repeats for each of two settings. With a shared `group.instance.id` (C1) the replacement held the stopped consumer's partitions {C1 hold} s after the stop and the other member saw no partition change for 117 s, and without it (C0) the other member took them over {C0 takeover} s after the stop through a rebalance, so both predictions held and the proposed verdict is `confirmed`. Separately, in one repeat without `group.instance.id`, 2 messages were marked done without being processed, which does not change the verdict; the workload is synthetic, and the result covers one stop and one rejoin, not a rolling deploy.

Then the line ``Proposed verdict: `confirmed`.``

Then `## In plain words`, before any section that uses a verifier term. Paragraphs, exactly:

1. `**What was tested.** Two consumers share a group: the subject and the witness. The subject's pod is deleted 60 s after the start line, which sends it SIGTERM with the chart's 30 s grace. It finishes the message in progress, calls \`Close\` and exits. The workflow then starts a replacement, a new Job with the same name. In the first setting (C0) no member sets \`group.instance.id\`, so the subject's \`Close\` tells the group it is leaving. In the second (C1) the subject and its replacement share one \`group.instance.id\` and the witness has its own; librdkafka documents that such a static member sends no leave request on close and can rejoin within \`session.timeout.ms\`, 120000 ms for the subject here, without a rebalance. "Marked done" means the group's committed offset for a partition has moved past a message, so no member will read it again.`
2. `**What was measured.** With a shared \`group.instance.id\`, the replacement held the subject's partitions {C1 hold} s after the stop, and the witness's partitions did not change in the 117 s after the stop. Without it, the witness took over the subject's partitions {C0 takeover} s after the stop, and the witness was assigned partitions twice and had them revoked twice in those 117 s. No message was processed twice in any repeat. Each repeat sent 600 synthetic messages over 150 s.`
3. `**Messages marked done without being processed.** In repeat 2 without \`group.instance.id\`, 2 messages were marked done without being processed. The published evidence does not show which partitions they were on. In all five repeats of that setting, partitions 12 and 26 had no committed offset when a member was assigned them after the stop, and every other partition had one; only repeat 2 lost messages. See "Messages marked done without being processed".`
4. `**What the verdict means and does not mean.** The 117 s window is the subject's 120000 ms session timeout less the 3000 ms heartbeat interval; the 120000 ms is a policy value sized from the C06 smokes, not a measurement of this run. The result shows that on Event Hubs, in this setup, a static member that stops and comes back as a new Job with the same \`group.instance.id\` gets its partitions back without the other member seeing a rebalance, and a dynamic member's stop makes the group rebalance. It covers one stop and one rejoin of Job members, not a rolling deploy.`

Then these sections, in order:
1. `## What was tested`: the stop point and the window policy, each verbatim from `assessment_rules` with YAML folding, preceded by `Stop point (from the expected outcome):` and `Window policy (from the expected outcome):`; and the sentences "The workload is synthetic and its load lasts 150 s, the same as C01's." and "The result covers one stop and one rejoin of Job members, not a rolling deploy. That a successor Job looks the same to the broker as a rolled pod is inference."
2. `## What Microsoft and librdkafka say`, exactly these four items:
   - `- Microsoft's [Apache Kafka client configurations for Azure Event Hubs](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-configurations) (read 2026-12-04), troubleshooting row "Frequent consumer rebalancing": "Consider setting unique \`group.instance.id\` per consumer instance to reduce rebalances from transient disconnections". The same page gives \`session.timeout.ms\` a constraint of 6000 to 300000 and recommends 30000.`
   - `- librdkafka v2.16.0 \`CONFIGURATION.md\` line 129, \`group.instance.id\`: "Static group members are able to leave and rejoin a group within the configured \`session.timeout.ms\` without prompting a group rebalance."`
   - `- librdkafka v2.16.0 \`INTRODUCTION.md\` lines 1688 to 1691: "Consumers with \`group.instance.id\` set will not send a leave group request on close - session timeout, change of subscription, or a new group member joining the group, are the only mechanisms that will trigger a group rebalance for static consumer groups."`
   - `- Microsoft's [Frequently asked questions - Event Hubs for Apache Kafka](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-frequently-asked-questions) (read 2026-12-04) says Event Hubs "doesn't use any Apache Kafka code", so librdkafka's description of static membership describes the client, not the broker.`
3. `## Results by repeat`: one table per configuration (`C0, no group.instance.id` and `C1, shared group.instance.id`) with columns `Repeat`, `Status`, `Partitions held by`, `Held after (s)`, `Same partitions`, `Witness assigned`, `Witness revoked`, `Witness lost`, `Observed (s)`, `Processed again`, `Committed, never processed`, `Shutdown outcome`, `Receipt margin (s)`, `Process end margin (s)`. Then: "Held after is the verifier's `reassignment`, from the subject's `stop_observed` row to the earliest assignment, at the witness or the successor, that holds every partition the subject held. The witness columns count its partition events from the stop for 117 s. The process-end margin compares two clocks at one-second precision, so a small negative value is expected."
4. `## Hypotheses`, one line each, exactly:
   - `- H1, a static successor rejoins without a rebalance (C1): holds. In all five repeats the successor held the same partitions {C1 hold} s after the stop, below 117 s, and the witness had no partition event in the 117 s.`
   - `- H2, a dynamic stop rebalances (C0): holds. In all five repeats the witness held the subject's partitions {C0 takeover} s after the stop, below 117 s, and was assigned partitions at least once.`
   - `- Successor late, a finding on its own line: none. No successor under C1 was assigned at or after 117 s.`
   - `- Committed, never processed, a finding on its own line: present without group.instance.id only ([0, 2, 0, 0, 0] under C0, [0, 0, 0, 0, 0] under C1). See "Messages marked done without being processed".`
5. `## Messages marked done without being processed`: the finding's text from `expected.yaml`, verbatim with YAML folding, preceded by `Expected outcome text:`; the section 4.3 table with its columns `Configuration`, `Repeat`, `Partitions with no committed offset when assigned after the stop`, `Log lines`, and log members named by path inside the pods artifact; then exactly: "The verifier's candidate gives counts only. The per-message records that would show the 2 messages' partitions are in the run's private evidence archive and are not published. Each listed line is written when the committed offset a member fetched for the partition after the stop was INVALID, which the librdkafka v2.16.0 source states means there was no committed offset for this partition (`src/rdkafka_assignment.c` lines 215 to 220). With `auto.offset.reset` `latest` (`src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` line 185), the member then starts at the partition's end (librdkafka v2.16.0 `CONFIGURATION.md` line 206), so a message that arrived there before it would be skipped; this is inferred, and the run does not record the reset. Partitions 12 and 26 are the only ones with no committed offset in every repeat without `group.instance.id`, and only repeat 2 had messages marked done without being processed, so the evidence does not show which of the two held the 2 messages."
6. `## Shutdown and partition events`: per repeat, the two margins against the 30 s grace; the consumer-error counts (0 in every repeat); the partition-event counts by member and kind, `successor_same_partitions` and the subject commits after the stop; and the sentence "In C0 the successor's join and the witness's own close are expected to add rebalances; they are not judged."
7. `## Producer side and broker connections`: as in the C18 report, from each repeat's `counts` and `broker_count`.
8. `## Run validity and evidence`: both candidates `complete_valid` with no reasons; both archive receipts `archive_complete` true with no gaps, each with its manifest SHA-256; per configuration, links to the three artifacts and the member paths of each repeat's `pod-stop.json`, `pods.stop.json`, successor `pods.json` and witness `pods.json`; the sentence "All three consumers of every repeat ran on the same `workload` node; every subject, successor and witness container exited with code 0."; `Artifacts expire 2027-03-03T20:54:23Z.`
9. `## Environment and versions`: Namespace SKU Premium, 1 processing unit and region uksouth, cited by log line number (`probe.log` lines 1607, 1592 and 1601; `full-C3.log` lines 1414, 1399 and 1408), no log text quoted; node size `Standard_D4ds_v5`, inferred from `infra/cluster/aks.tf` lines 35, 44 and 51 and not captured; the `versions` object; `source_commit`; each phase's `worker_started_utc` and `judge_completed_utc`.
10. `## Mutation acceptance`: run 47182649063, commit `e59c6641598022e9530733a679f4a6cc8c275a91`, `measurement_complete` true, `break_passed` true, the summary SHA-256, and "The mutation campaign measured the run head itself, so the relevance check from that commit to the run head reports `not_applicable` (docs/agents/factory.md \"Evidence pack\")."
11. `## Not tested`, exactly:
    - `- Deployment versus StatefulSet for group.instance.id (K-23): not tested.`
    - `- Rolling update surge (K-22): not tested.`
    - `- Node drain and AKS upgrade with a PodDisruptionBudget (K-29, K-30): not tested.`
    - `- Duplicate group.instance.id fencing (K-24): not tested.`
    - `- Which member led the group: the scientific run does not judge it; no step reads the role from the members' logs. The two C06 smokes, runs 46363532853 and 46386950289, saw no rebalance on a static restart in three trials with the stopped member a follower and three with the stopped member the leader (once the subject, twice the witness through its failure path). Those are smoke observations, not this verdict.`
12. `## Sources`: the run and its artifacts and job logs; `scenarios/C06/scenario.yaml` and `expected.yaml` at the run head with their SHA-256; the three sources of section 2 items 2 and 3; the two Microsoft pages with their read date; librdkafka v2.16.0 `CONFIGURATION.md` lines 129 and 206, `INTRODUCTION.md` lines 1681 to 1683 and 1688 to 1691, and `src/rdkafka_assignment.c` lines 215 to 220 (SHA-256 `315e5b2a8ca68c974c9048ac8647aee6202d2e84a3c5215b05871a2d49fecb6f`); this repository at the base commit: `scenarios/C06/scenario.yaml` lines 43 and 47, `BaselineSettingsCatalog.cs` line 185, `infra/cluster/aks.tf` lines 35, 44 and 51, docs/blueprint.md lines 1227 and 1334; the mutation run; the generator and receipt.

The report names no earlier C06 run as a result (AGENTS.md GOVERNANCE "Verdict integrity"); the two smoke runs appear only in the `text_must_state` sentence above. `text_must_state` maps as follows: stop point and window policy to "What was tested"; synthetic workload and 150 s to "What was tested" and paragraph 2; one stop and one rejoin, and the successor-Job inference, to "What was tested" and paragraph 4; the four untested folds and the leader sentence to "Not tested"; the Apache Kafka code sentence to "What Microsoft and librdkafka say".

### 4.6 `README.md` line 35

Replace line 35 with the row the generator prints, exactly:

`| C06 | Static group membership | With a shared \`group.instance.id\`, a consumer stopped by SIGTERM and replaced by a new Job got its partitions back 7.392 to 7.652 s after the stop and the other member saw no rebalance; without it, the other member took them over 0.738 to 2.769 s after the stop through a rebalance. One stop and one rejoin of Job members, not a rolling deploy. Separately, 2 messages in one repeat without \`group.instance.id\` were marked done without being processed. Synthetic workload. | confirmed | [Report](results/C06/2026-12-03.md) |`

The generator prints the row; acceptance step 2 compares it with line 35 byte for byte.

### 4.7 Mutation acceptance (prerequisite)

Evidence, read 2026-12-04: run [47182649063](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/47182649063) of `verifier-c5-mutation.yml`, `workflow_dispatch` on `main` at `e59c6641598022e9530733a679f4a6cc8c275a91`, `success`, is the newest run in the workflow's runs list. Its summary artifact 15767051505 holds `summary.json` with `commit` `e59c6641598022e9530733a679f4a6cc8c275a91`, `measurement_complete` true and `break_passed` true (hashes in section 4.1). That commit is the run head. `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base e59c6641598022e9530733a679f4a6cc8c275a91 --head e59c6641598022e9530733a679f4a6cc8c275a91 --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, run from the repository root, printed `{"reasons": [], "status": "not_applicable"}`. The generator requires the summary values (G10); the implementer requires that no newer completed run on `main` failed.

## 5. Requirements

- R1. WHEN the generator starts, THEN it checks every pinned hash, and fails `G1` on any difference.
- R2. WHEN both candidates are read, THEN each has `scenario_id` `C06`, `configuration_id` and `phase` equal to its configuration, `run_id` `c06-47200909496-1`, `source_commit` `e59c6641598022e9530733a679f4a6cc8c275a91`, `synthetic` true, root `status` and `consumer.status` `complete_valid` with empty `reasons`, and exactly repeats 1 to 5, each `complete_valid` with empty `reasons`; and the two `versions` objects are equal. Otherwise `G2`.
- R3. WHEN the rules of section 4.2 are recomputed, THEN each result, recorded value and precondition equals section 4.2. G3 compares rules in the table's row order, then the other pinned values of section 4.2 (`witness_rebalance`, `successor_same_partitions`, `subject_commit_entries_after_stop`, in that order, as rule names `witness_rebalance`, `successor_same_partitions` and `subject_commit_entries_after_stop`), then preconditions in order, and reports the first difference as `FAIL G3: <rule> <computed>, expected <pinned>` or `FAIL G3: precondition <n>`. Otherwise the implementer stops (a finding, not a fix).
- R4. WHEN root counts are compared, THEN each root `counts` and `consumer.counts` key equals the sum over repeats. Otherwise `G4`.
- R5. WHEN the archive receipts are read, THEN each has `archive_complete` true, `gaps` `[]`, `kind` `run_evidence_archive_receipt`, `identity` with `github_run_id` `"47200909496"`, `github_run_attempt` 1, `phase` equal to its configuration, `run_id` `c06-47200909496-1` and `source_commit` `e59c6641598022e9530733a679f4a6cc8c275a91`, and `manifest.sha256` equal to the manifest member hash. Otherwise `G5`.
- R6. WHEN run with `--check`, THEN the rendered JSON and report equal the committed files byte for byte, and the printed README row equals line 35. Otherwise `G7`.
- R7. WHEN the report and README row are rendered, THEN they contain only ASCII. Otherwise `G8`.
- R8. WHEN the report is rendered, THEN it contains verbatim the title, summary, the fixed text of `## In plain words`, the four items of `## What Microsoft and librdkafka say`, the four hypothesis lines, the fixed paragraph of `## Messages marked done without being processed` and the five "Not tested" lines; `## In plain words` precedes `## What was tested`; and no text before `## In plain words` contains `committed_never_processed`, `reassignment`, `complete_valid`, `witness_rebalance`, `H1` or `processed_again`. Otherwise `G9`.
- R9. WHEN the mutation summary is read, THEN `measurement_complete` and `break_passed` are true and `commit` is `e59c6641598022e9530733a679f4a6cc8c275a91`. Otherwise `G10`.
- R10. WHEN the partition evidence of section 4.3 is computed, THEN each repeat's set `P0` and its lines equal the section 4.3 table, and for every repeat with `committed_never_processed >= 1` the set `P0` is not empty. Otherwise `G11`, and the implementer stops (a finding).
- R11. The checks run in the order G1, G2, G3, G4, G5, G10, G11, then rendering, G8, G9, and G7 only with `--check`. The first failure prints `FAIL G<n>: <reason>` and exits 1. G6 is not used, so the numbers match the C18 generator's.
- R12. `--self-test` runs the real inputs, printing `PASS real_inputs`, then each case of section 7 on an in-memory copy (hash cases before G1, others after), printing `PASS <case>` when it fails at its expected check with the expected reason prefix, or for `p0_at_stop` when G11 passes, and exits 0 only if every case matched. A `successor_late` finding can never be G3's first difference: a C1 value at or above 117000000 already changes H1's row, which G3 compares first (`h1_at_bound`); the receipt states this unreachable case.

## 6. Invariants and safety rules

- No edit to an expected outcome, verdict rule, verifier output or candidate; `scenarios/C06/expected.yaml` stays as on `main` (AGENTS.md GOVERNANCE "Verdict integrity"; issue requirement 1). A recomputation that disagrees with a candidate or section 4.2 is a finding: stop under section 11.
- No dispatch by the implementer, no Azure access, no secret, tenant ID or subscription ID (hard safety rules 2, 3 and 7). Log lines are cited by number. The generator copies no job-log text; from the pods artifact it publishes only partition numbers and line numbers, never a log line.
- No number that was not measured or computed by script (hard safety rule 11; docs/agents/pull-requests.md rule 4). Every causal step the run did not measure is labelled an inference with its source (docs/agents/pull-requests.md rule 2; issue requirement 2).
- The report states no partition as "concerned" in the 2 lost messages; it names `P0` for what it is (section 4.3).
- The published results show run 47200909496 only. The pull request is labelled `verdict`, touches protected paths and is merged by Hari only.

## 7. Test map

The tests are the generator's `--self-test` cases; each changes one value in memory. No existing test changes. Standing fixture rule: when an existing test's fixture is rejected by a new check, the implementer does exactly one of (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises, or (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check; the implementation notes list each change with the check that forces it, and the cold review and Codex review check each one. This pull request adds no test outside the generator, so the rule is expected not to apply.

| Req | Case | Change | Expected |
|---|---|---|---|
| R1 | `hash_c0_candidate` | one byte of the C0 `candidate.json` member | `FAIL G1` |
| R1 | `expected_yaml_edit` | one byte of `expected.yaml` | `FAIL G1` |
| R1 | `mutation_hash` | one byte of `summary.json` | `FAIL G1` |
| R1 | `pods_hash` | one byte of `c06-C0-pods.zip` | `FAIL G1` |
| R2 | `c1_repeat_status` | C1 repeat 3 `consumer.status` to `incomplete` | `FAIL G2` |
| R2 | `versions_differ` | C1 `versions.librdkafka` to `2.15.0` | `FAIL G2` |
| R3 | `h1_at_bound` | C1 repeat 5 `reassignment.microseconds` to 117000000 | `FAIL G3: configurations.C1.H1_static_successor_rejoins_without_rebalance inconclusive, expected holds` |
| R3 | `h1_below_bound` | C1 repeat 5 `reassignment.microseconds` to 116999999 | `FAIL G3: both.reassignment` (H1 still holds) |
| R3 | `h1_witness_event` | C1 repeat 2 `witness_rebalance.revoked` to 1 | `FAIL G3: configurations.C1.H1_static_successor_rejoins_without_rebalance contradicted, expected holds` |
| R3 | `h1_short_window` | C1 repeat 2 `witness_rebalance.observed_microseconds` to 116999999 | `FAIL G3: configurations.C1.H1_static_successor_rejoins_without_rebalance inconclusive, expected holds` |
| R3 | `h1_member_witness` | C1 repeat 1 `reassignment.member` to `witness` | `FAIL G3: configurations.C1.H1_static_successor_rejoins_without_rebalance inconclusive, expected holds` |
| R3 | `h1_not_same` | C1 repeat 4 `successor_same_partitions` to false | `FAIL G3: configurations.C1.H1_static_successor_rejoins_without_rebalance inconclusive, expected holds` |
| R3 | `h1_null` | C1 repeat 1 `reassignment.microseconds` null, `unavailable_reason` `different_nodes` | `FAIL G3: configurations.C1.H1_static_successor_rejoins_without_rebalance inconclusive, expected holds` |
| R3 | `h2_at_bound` | C0 repeat 4 `reassignment.microseconds` to 117000000 | `FAIL G3: configurations.C0.H2_dynamic_stop_rebalances inconclusive, expected holds` |
| R3 | `h2_below_bound` | C0 repeat 4 `reassignment.microseconds` to 116999999 | `FAIL G3: both.reassignment` (H2 still holds) |
| R3 | `h2_no_assign` | C0 repeat 3 `witness_rebalance` to `{assigned 0, revoked 0, lost 0, observed_microseconds 117000000}` | `FAIL G3: configurations.C0.H2_dynamic_stop_rebalances contradicted, expected holds` |
| R3 | `h2_assign_one` | C0 repeat 3 `witness_rebalance.assigned` to 1 | `FAIL G3: witness_rebalance` (H2 still holds at 1) |
| R3 | `h2_member_successor` | C0 repeat 2 `reassignment.member` to `successor` | `FAIL G3: configurations.C0.H2_dynamic_stop_rebalances inconclusive, expected holds` |
| R3 | `cnp_zero` | C0 repeat 2 `committed_never_processed` to 0, `processed_once` to 600 | `FAIL G3: both.committed_never_processed` |
| R3 | `processed_again_one` | C1 repeat 1 `processed_again` and `processed_again_extra_rows` to 1, `processed_once` to 599 | `FAIL G3: both.processed_again` |
| R3 | `margin_changed` | C1 repeat 3 `process_end_microseconds` to -357846 | `FAIL G3: both.shutdown_margin` |
| R3 | `error_counted` | C0 repeat 1 `consumer_errors.successor` to 1 | `FAIL G3: both.consumer_errors` |
| R3 | `kill_count_set` | C1 repeat 4 `kill_count` to 1 | `FAIL G3: precondition 1` |
| R3 | `offsets_short` | remove the last entry of C0 repeat 1 `consumer.offset_read.offsets` | `FAIL G3: precondition 1` |
| R3 | `count_sum_short` | C0 repeat 3 `processed_once` 600 to 599 | `FAIL G3: precondition 2` |
| R3 | `delete_failed` | C0 repeat 2 `pod-stop.json` `delete_exit_code` to 1 | `FAIL G3: precondition 3` |
| R3 | `successor_exit` | C1 repeat 2 successor `enrichment-consumer` exit code to 1 | `FAIL G3: precondition 3` |
| R3 | `node_split` | C1 repeat 1 witness `spec.nodeName` to another name | `FAIL G3: precondition 3` |
| R3 | `manifest_gap` | the first object's `gap_code` in the C1 manifest to `"x"` | `FAIL G3: precondition 4` |
| R4 | `root_sum` | C0 root `consumer.counts.committed_never_processed` 2 to 1 | `FAIL G4` |
| R5 | `archive_gap` | C0 receipt `gaps` to `["x"]` | `FAIL G5` |
| R5 | `receipt_phase` | C1 receipt `identity.phase` to `C0` | `FAIL G5` |
| R9 | `mutation_incomplete` | summary `measurement_complete` to false | `FAIL G10` |
| R10 | `p0_line_removed` | the C0 repeat 2 witness log line 1258 replaced by an empty line | `FAIL G11` |
| R10 | `p0_before_stop` | C0 repeat 2 `pod-stop.json` `issued_at` to `2026-12-03T21:37:56.300Z`, after the witness's handover lines (time 1796333876.290) | `FAIL G11` |
| R10 | `p0_at_stop` | C0 repeat 2 `pod-stop.json` `issued_at` to `2026-12-03T21:37:56.290Z`, equal to the handover lines' time | G11 computes the pinned set and lines for that repeat (equality is included); the case passes when no `FAIL G11` occurs |
| R7 | `non_ascii` | an en dash in the rendered report | `FAIL G8` |
| R8 | `verifier_term_early` | `reassignment` inserted in the summary | `FAIL G9` |
| R6 | `report_edit` | one table cell of the committed report, with `--check` | `FAIL G7` |

Boundaries: H1 reads `reassignment` 116999999 as holding and 117000000 as inconclusive; `observed_microseconds` 117000000 as complete and 116999999 as not; witness events 0 (holds) and 1 (contradicted). H2 reads `reassignment` 116999999 and 117000000, and `witness_rebalance.assigned` 1 (holds) and 0 with no other event (contradicted). `successor_late` is unreachable as a first difference (R12). The finding reads the counts as run and all 0; the count precondition reads 600 and 599. G11 reads a stop time after the handover lines (fails) and equal to their time (included).

## 8. Deployment assumptions

None: the pull request deploys nothing, and all its evidence is recorded output pinned by hash. Q1's answer (b) would add a live archive read; its assumptions would then be stated in that revision.

## 9. Acceptance

Run from the repository root, with the inputs of section 4.1 in a scratch directory `$IN` outside the repository.

1. `sha256sum` of each ZIP, member and log equals section 4.1, and each ZIP hash equals its artifact API `digest`. Evidence: the output in the receipt.
2. `python3 -I docs/operations/evidence/issue-680-c06-verdict/make_results.py --inputs "$IN"` writes the two results files and prints the README row. Evidence: exit 0.
3. The same with `--check`. Evidence: exit 0 and `PASS check`.
4. The same with `--self-test`. Evidence: `PASS real_inputs` and one `PASS <case>` per case of section 7, exit 0.
5. `python3 -m json.tool results/C06/2026-12-03.json > /dev/null`. Evidence: exit 0.
6. The mutation relevance check of section 4.7 from `e59c6641598022e9530733a679f4a6cc8c275a91` to the run head and to `origin/main` prints `not_applicable`, and the runs list shows 47182649063 as the newest completed `verifier-c5-mutation.yml` run on `main`. Evidence: outputs in the receipt.
7. `npm run check:docs`. Evidence: no warning on a changed file, or each explained.
8. `LC_ALL=C grep -rnP '[^\x00-\x7F]' results/C06/ docs/operations/evidence/issue-680-c06-verdict/` and the same on line 35 of `README.md`. Evidence: no output.
9. `git diff --name-only origin/main...HEAD` lists exactly the five paths of section 3, and `git diff origin/main...HEAD -- README.md` changes only line 35.
10. Cold review under AGENTS.md "Before opening a pull request" rule 8, with the review rounds [#680 control action 7401988115](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/680#issuecomment-7401988115) point 2 describes; Codex review and Codex security review requested as hard safety rule 10 allows; the pull request labelled `verdict`.

`scripts/verify-dotnet.sh` is not required: no file under `src/` or `tests/` changes (docs/agents/pull-requests.md "Verification gates", last paragraph).

## 10. Sources

- Run [47200909496](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/47200909496), its artifacts, jobs and job logs, read 2026-12-04 through the GitHub REST API; the section 4.3 lines read by script from the two pods ZIPs.
- Mutation run [47182649063](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/47182649063) and the runs list of `verifier-c5-mutation.yml`, read 2026-12-04.
- librdkafka v2.16.0 [`CONFIGURATION.md`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md) (SHA-256 `b68b3e195018f0b77f32ddf9f2dde9c71642631e963571e5e382255a5d326f89`) lines 129 and 206, and [`INTRODUCTION.md`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/INTRODUCTION.md) (SHA-256 `109a00994a9c8eed91564b11af7b95251363dac6e514740563fb4f69b378de31`) lines 1681 to 1683 and 1688 to 1691, and [`src/rdkafka_assignment.c`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_assignment.c) (SHA-256 `315e5b2a8ca68c974c9048ac8647aee6202d2e84a3c5215b05871a2d49fecb6f`) lines 215 to 220, source text, not documentation; each fetched with `curl` from `raw.githubusercontent.com` on 2026-12-04.
- Microsoft, [Apache Kafka client configurations for Azure Event Hubs](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-configurations) (fetched with the Microsoft Learn MCP tool `microsoft_docs_fetch`) and [Frequently asked questions - Event Hubs for Apache Kafka](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-frequently-asked-questions) (read through `microsoft_docs_search`, section "Does Azure Event Hubs run on Apache Kafka?"), read 2026-12-04 (plan rule 1). The first page writes the `session.timeout.ms` range with a non-ASCII dash, so the report states it in words.
- This repository at the base commit: `scenarios/C06/expected.yaml`, `scenarios/C06/scenario.yaml` (lines 43 and 47), `src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` line 185, `infra/cluster/aks.tf` lines 35, 44 and 51, docs/blueprint.md lines 743, 804, 1227 and 1334, `docs/operations/evidence/issue-649-c18-verdict/make_results.py`, `README.md` line 35.

## 11. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope; when a pinned hash differs from a fresh download; when G2 to G5, G10 or G11 fails on the real inputs (a finding under "Verdict integrity", not a fix); when #672, #673 or #674 is not merged; when a `verifier-c5-mutation.yml` run on `main` newer than 47182649063 has completed without success; or when an open question below is unanswered.

## 12. Choices made under "Act or ask"

Ordinary reversible choices within authority (docs/agents/factory.md "Act or ask"); Hari may change any when he reviews the pull request.

1. Shape: the C18 verdict shape, date 2026-12-03, one pull request.
2. Times are rendered to milliseconds (`'.3f'`), as in the C18 report.
3. A `## What Microsoft and librdkafka say` section quotes the guidance the `expected.yaml` subject paraphrases, so the reader sees what was tested against; every quote was read on 2026-12-04.
4. "Marked done" is defined once in paragraph 1, as in the C18 report; verifier names appear only after the plain words.

## 13. Plan-check answers

(a) Effort that scales with a number unknown at planning time: none. The inputs are 6 artifacts, 2 logs and 1 mutation summary, fixed by section 4.1; the section 4.3 scan reads 20 named log members (10 repeats, 2 members each). The run needs no dispatch.

(b) The parent split row names one verdict pull request for C06. This plan is stricter: it adds the recomputation of every `expected.yaml` rule, the archive and mutation checks, the plain-words order check, the self-test and the section 4.3 partition evidence, as docs/agents/pull-requests.md rules 2 and 4, AGENTS.md "Verdict integrity" and the issue body's requirement 2 require.

(c) Dependencies neither on `main` nor in the pull request: the run's artifacts and logs, recorded output pinned by hash and retained until 2027-03-03T20:54:23Z; the mutation summary of run 47182649063, pinned by hash; the librdkafka files, pinned by tag and hash; the Microsoft pages, not versioned, read 2026-12-04. No deployed container, image, chart or runtime is assumed.

## 14. Open questions for Hari

Q1. **How the report meets "with the partitions concerned".** `expected.yaml` `configurations.both.committed_never_processed.text` says the finding "is reported on its own line, with the partitions concerned". The run's public evidence does not show which partitions held the 2 messages of C0 repeat 2 (section 4.3). Options:
- (a) Recommended. Publish as sections 4.3 to 4.5 pin: the count, `partitions_concerned: null`, and the partitions with no committed offset when assigned after the stop (12 and 26 in every C0 repeat), with the statement that the evidence does not show which held the 2 messages. Effect: no new workflow, dispatch or risk; the verdict pull request can follow this plan at once. The report then does not name the partitions concerned, which is a departure from that sentence of the expected outcome that Hari accepts by answering (a).
- (b) Do as C18 did: a prerequisite pull request adds a `workflow_dispatch`-only workflow that reads the C0 repeat 2 consumer records from the private archive and uploads the rows the attribution needs, Hari merges it, and one dispatch runs before the archive objects are deleted (the manifest's `retention_days` is 90; 90 days after the run's creation date, 2026-12-03, is 2027-03-03, computed by script). Effect: the exact partitions and a per-message label as in the C18 report. Cost: a new workflow and a dispatch, which need Hari's merge and his acceptance by name of the synthetic consumer rows becoming public and of the archive read's two live assumptions, as [#649 decision 7255375561](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/649#issuecomment-7255375561) point 1 and [decision 7255780033](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/649#issuecomment-7255780033) point 1 did for C18. This plan would get a revision with that pull request and a new check.
- (c) Publish the count only, without section 4.3's evidence. Not recommended: it drops public evidence that bounds where the 2 messages could have been.

The finding does not change the verdict under either option (`verdict.separate_lines`).
