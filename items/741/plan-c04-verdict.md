# C04 verdict contract-grade plan

Revision: 2. Base commit: `main` at `50a0f3167236a186553a2ae09adfe272d1189e23`.

This plan covers one pull request, `c04-verdict`. It publishes the C04 evidence pack and proposed verdict from run 47503551219. Recomputed from the two phase candidates, no C1 repeat showed a rebalance loop, so H3 is `not_tested` and `scenarios/C04/expected.yaml` selects `untestable`; H1 (C0) is `inconclusive` because no C0 repeat was counted.

Item: C04, constant rebalancing at a low session timeout, and a crash-looping consumer [issue #741; parents #597 split entry 7, and #651]. Workload data is synthetic. Every number below is copied from a pinned run artifact or a cited source, or computed from them by script on 2026-12-05; no number is an estimate unless labelled.

## 0. What changed

Revision 2 applies [check 7440005978](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/741#issuecomment-7440005978) to revision 1 (commit `39b2c5c87dfc68951f31c3848ebcf82bdcfb1f2d`):
- Finding 1, with the check's literal text: section 3.3 precondition 8 names the header line as `module.eventhubs.azurerm_eventhub_namespace.this[0*** will be created`, as the masked logs hold it (no `]` after `***`).
- Finding 2 is a decision for Hari, not a plan change; it is listed as Q1 in section 13.
- The check's P2: section 10 now names the case where `scenarios/C04/expected.yaml` or `scenario.yaml` on `main` no longer equals its pinned hash.
- The check's two informational notes: section 1 cites the approved c04-run plan, and section 12 (d) adds the required `Lifecycle verification` check with the check's evidence.

Finding 1 changes the text of a gate check, so this revision needs a new check (docs/agents/factory.md "Item lifecycle" step 1).

## 1. Goal and authority

Goal: publish C04's proposed verdict with the evidence pack that docs/agents/factory.md "Evidence pack" requires, from run 47503551219 only, so Hari can approve or reject it. The pull request is labelled `verdict`, touches protected paths and goes to Hari, who merges it.

Authority, in creation order:

1. [Issue body](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/741), author `haripraghash-bot` (`MEMBER`), created 2026-12-05T14:40:02Z, no comments when read. It names `Parent items: #597, #651`, `Split entry: 7 (C04 verdict pull request)`, predecessor pull requests #702, #708, #710, #712, #718 and #723, and the predecessor run 47503551219 on `main` at `51af6c28b497a3250365f72c9887fb8380fc3dff`. Its requirements, carried here as IR1 to IR5:
   - IR1. `scenarios/C04/expected.yaml`, the verdict rules and anything under `results/` other than this verdict's new report are not changed. A difference from the expected outcome is a finding.
   - IR2. Each hypothesis is judged by the decision rules in `expected.yaml` against the candidates of run 47503551219, with the archive receipts cited. Inferences are labelled.
   - IR3. H1 is published as inconclusive with the reason stated: no C0 repeat reached `complete_valid` (`consumer_commit_frontier_short`), per [#651 decision 7437844333](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7437844333) point 1. The native `cgrp` log observations of the diagnosis are not evidence for H1; if mentioned, they are labelled as not a result.
   - IR4. If the verdict is `untestable`, the opening sentences state what decision 7437844333 point 2 requires: the guidance says a low session.timeout.ms could cause the loop; this run induced no fault; it shows only that a healthy consumer at 6000 ms did not loop on this namespace in five repeats; the no-error claim was not tested.
   - IR5. Nothing from the #651 redesign plan check (handoff 7439235939, P2-3) applies to this run.
   Claude Code plans and implements. The verdict and the report are Hari's to approve; he merges the pull request.
2. The decisions the body cites, applied through the body: [#597 decision 7254869823](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7254869823) point 1 (entry 7 follows the C04 run; thumbs-up from `haripraghash` reported by `scripts/decision-log.py --issue 741 --issue 597 --issue 651`, exit 0) and #651 decision 7437844333 points 1 and 2 (no thumbs-up line; it relaxes nothing). Its point 3 leaves any redesigned run to a later decision; this plan does not depend on it.
3. Parent decisions are context only: no `## Decision` or `## Approval` exists on #741, so no parent decision is adopted into this plan beyond what the body carries (docs/agents/factory.md "Item lifecycle" step 3). The #597 split ([decision 7236013792](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7236013792) point 2) makes entry 7 one verdict pull request. [#597 decision 7235680921](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7235680921) lists for C04 "the Kubernetes restart back-off itself (first half of K-09)" as published not tested.

Approval route: the plan is reserved to Hari under docs/agents/factory.md "Control session" "Plan approval" reserved items 2 (protected paths `/results/` and `README.md`) and 3 (the pull request is labelled `verdict`). It needs Hari's `## Approval`.

Evidence handed over, not sources: [#651 control action 7437706385](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7437706385) (job-log reading), the [C0 diagnosis 7437798334](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7437798334) and the [mutation control action 7434757476](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7434757476). Every value used here was re-read from the artifacts by script, and they agree.

The approved c04-run plan, `items/651/plan-c04-run.md` revision 4 at `dbc7b9c598d9a32b65754a63dc3779be80a3f374` (approval [7407399371](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7407399371)), lists this verdict under "Deferred work" with two prerequisites, the C04 dispatch and the mutation acceptance of its 3D.7 M11; both are met (run 47503551219; run 47498237638, section 3.6). Its `scenarios/C04/expected.yaml` text is the file this plan pins (section 3.1).

Precedent: the C06 verdict, `items/680/plan-c06-verdict.md` revision 3 at `cba0603b120078ae4b4f40eeafeced8989000057`, implemented by pull request #681 (merged 2026-12-04T07:39:43Z). This plan follows its shape: a generator with a self-test, a receipt, the results JSON and report, and one README row.

Design authority on `main` at the base commit: `scenarios/C04/expected.yaml`, `scenarios/C04/scenario.yaml`; docs/blueprint.md line 780 (commit frontier rule), ADR-022 "Amendment 1" (lines 804 to 843), section 12 rows at lines 1225 and 1333; docs/operations/verifier-contract.md line 128 (consumer block) and line 136 (phase reasons); docs/agents/factory.md "Evidence pack"; AGENTS.md GOVERNANCE "Verdict integrity" and hard safety rules 2, 3, 7 and 11.

Candidate selection: #741 is a child of the #597 split, entry 7, with no plan comment, so `plan-pr` selects its one pull request. Its predecessors #702, #708, #710, #712, #718 and #723 are merged (issue body; the implementer checks again, section 10). One coherent piece (one evidence pack), so no split.

The run head `51af6c28b497a3250365f72c9887fb8380fc3dff` differs from the base commit, but `git diff --quiet 51af6c28b497a3250365f72c9887fb8380fc3dff 50a0f3167236a186553a2ae09adfe272d1189e23 -- scenarios/C04 src charts infra/cluster docs/operations/verifier-contract.md` exits 0, so every file this plan cites from those paths is as the run used it.

Implementing tool: Claude Code (issue body). Planning on `claude-opus-5-5`; implementation on `claude-sonnet-5-5` (CLAUDE.md "Model bindings").

## 2. Scope

| Path | Change | Protected |
|---|---|---|
| `results/C04/2026-12-05.json` | new | yes, `/results/` |
| `results/C04/2026-12-05.md` | new | yes, `/results/` |
| `README.md` | line 33, the C04 row, only | yes, `/*.md` |
| `docs/operations/evidence/issue-741-c04-verdict/make_results.py` | new | no |
| `docs/operations/evidence/issue-741-c04-verdict/receipt.md` | new | no |

The date is the run's UTC creation date, 2026-12-05 (run `created_at` 2026-12-05T09:18:15Z), as the C06 report used its run's date. The generator may start from a copy of `docs/operations/evidence/issue-680-c06-verdict/make_results.py` at the base commit (1272 lines by `wc -l`), with its C06 rules, G11 log scan, G12 archive rows and C06 text removed.

Size estimate (estimate, 2026-12-05; basis: the C06 verdict files at the base commit by `wc -l`: a 1272-line generator, a 61-line receipt and a 220-line report, less the C06 G11, G12 and attribution parts this item does not have): about 900 lines for `make_results.py`, 60 for `receipt.md`, 170 for the report, 1 changed line in `README.md`. The results JSON is generator output and is not estimated. Five files.

Paths that must not change: `scenarios/` (all, including `scenarios/C04/expected.yaml`), `src/`, `tests/`, `charts/`, `infra/`, `scripts/`, `.github/`, `docs/blueprint.md`, `docs/agents/`, `docs/operations/` except the new directory above, every other path under `results/` and `items/`, and every other line of `README.md`. No expected outcome, decision rule, verifier output or candidate is edited (AGENTS.md GOVERNANCE "Verdict integrity"; IR1). The implementer dispatches no workflow.

The results files are generator output, kept because the verdict step requires them (docs/agents/pull-requests.md rule 8, paragraph beginning "Some Code Review Rules flag work that only Hari can approve"). The pull request description lists those findings and leaves the merge to Hari.

## 3. External contracts

### 3.1 Inputs

The generator reads only these inputs from one directory `$IN`, each pinned by SHA-256. Each ZIP was downloaded on 2026-12-05 through `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/artifacts/<id>/zip`, and each ZIP hash equals the artifact API `digest`. Logs came from `gh api .../actions/jobs/<id>/logs`.

| File in `$IN` | Source | SHA-256 |
|---|---|---|
| `c04-C0-candidate.zip` | artifact 15928192234, `c04-C0-candidate-47503551219-1` | `6286e89ec597c532f7bbe6ced3946c1a654a3d63775a44a95b69df74ce9a1757` |
| its member `candidate.json` | | `5a26bd17e3808c8e84901e2a2ca326df37ddb9f682b8207cea1cc0a50352354c` |
| `c04-C1-candidate.zip` | artifact 15931081749, `c04-C1-candidate-47503551219-1` | `af270cc23791b96a658224942aa13eb6c0d6b8b5fea9965ab750766765315f30` |
| its member `candidate.json` | | `782a06c51d5e0b4f7d988332f2e0463da40077ac6daa297b63b95e26e7634686` |
| `c04-C0-archive.zip` | artifact 15928802433, `c04-C0-archive-47503551219-1` | `58e73c233231c6c5d9cc902db6a526526299701489f84ae098164a82e90f9fd8` |
| its member `archive-receipt.json` | | `d568e46121d80a81242497d337aa3d8bab6ffcc3434faf799b3c56081fc0e097` |
| its member `archive-manifest.json` | | `79705efd784a0a07d312a7fc3fb5bf0c47f9387ee53b6361efc7e594e93d8df5` |
| `c04-C1-archive.zip` | artifact 15931377574, `c04-C1-archive-47503551219-1` | `fa504ba9d6677f8ec97f09ef7213bb3a7aba8d215d17dc2f37a33a3bdaec4bd2` |
| its member `archive-receipt.json` | | `3aac258875132509991c44c03a2a92335359d00f05527d6537798d3c4013d85f` |
| its member `archive-manifest.json` | | `a1b3e4fae514766f9a0344b8bdc1ab037a7310dc56510bd233ade340c334510b` |
| `c04-C0-pods.zip` | artifact 15928062587, `c04-C0-pods-47503551219-1` | `36c9853a6396b1737fd7d4be02702630143dd8fdf88cf599ddf078dcfff15ff3` |
| `c04-C1-pods.zip` | artifact 15931456014, `c04-C1-pods-47503551219-1` | `b6d6e4e1801f5a05483af24530e6b328f0b100720cd15aaa853b8660c0314d72` |
| `probe.log` | job 145622800597 (`probe`, ran C0) | `34a9ce7386e6f32868aa9f8633669555abfa237b66e420db23f7bb3327a1fb62` |
| `full-C3.log` | job 145646458250 (`full-C3`, ran C1) | `ea77c49b6f74621de167c9239e50d49f8d699e68200cdbb900d5c6fda9b927ed` |
| `c5-summary.zip` | artifact 15924839225, `c5-summary-47498237638-1`, of mutation run 47498237638 (section 3.6) | `cbff4ec1807c5c3cec73197b2298aa50b67b4824b5226469c164f123f0929ff6` |
| its member `summary.json` | | `50e976130544d92eedeb13ed449b363b1fd7417b52cac6ad936cd490f54aafc7` |
| `scenarios/C04/expected.yaml` | working tree, equal to the base commit and the run head | `694dae5e6e6d1597858952bdca2029ee6dd11cfe224b71889260fd929331d5e1` |
| `scenarios/C04/scenario.yaml` | working tree, equal to the base commit and the run head | `ac8cbcfd83cc5c12d6fbc57814b89ef7bdf94aa1c4c56d14bb5b8464e6e9efa3` |

The generator holds every pinned hash as a constant and takes no hash argument. Each archive receipt's `manifest.sha256` equals its manifest member hash. Inside each pods ZIP, covered by its hash, the generator reads for each repeat `r` (1 to 5):
- C0 (prefix `c04-47503551219-1-c0-r<r>-`): `consumer-subject/instance-end.json`, `consumer-subject.i2/instance-end.json`, `consumer-subject.i3/instance-end.json`, `consumer-witness/pods.json` and `loadgen/pods.json`;
- C1 (prefix `c04-47503551219-1-c1-r<r>-`): `consumer-subject/pods.json`, `consumer-witness/pods.json` and `loadgen/pods.json`.

The generator reads no consumer log text. Run artifacts expire 2027-03-05T09:18:16Z. Phase mapping: `probe` ran C0 (job 2026-12-05T09:38:44Z to 10:47:19Z) and `full-C3` ran C1 (11:07:26Z to 12:06:30Z); jobs `batch`, `batch-stop` and `full-C0` were skipped.

If any pinned hash differs from a fresh download, the implementer stops under section 10.

### 3.2 Evaluation of `expected.yaml`

The generator recomputes each rule of `scenarios/C04/expected.yaml` from the candidates, exactly as written there:

- A repeat is counted when its candidate repeat `status` and `consumer.status` are both `complete_valid` (`assessment_rules.counted_repeats`). "All 5 repeats" means exactly repeats 1 to 5.
- H1 (C0): `holds` when all 5 C0 repeats are counted and in each, every `consumer.restart_rebalance` entry has `registered_to_assigned_microseconds` not null and `witness_assigned + witness_revoked + witness_lost >= 1`. Else `contradicted` when at least one counted C0 repeat has an entry with `registered_to_assigned_microseconds` not null and `witness_assigned`, `witness_revoked` and `witness_lost` each 0. Else `inconclusive`.
- Loop: a counted C1 repeat shows a rebalance loop when `consumer.rebalance_events.witness.revoked + consumer.rebalance_events.witness.lost >= 2`.
- H3 (C1): `holds` when at least one counted C1 repeat shows a loop and in every such repeat every value of `consumer.member_consumer_errors` is 0. Else `contradicted` when at least one counted C1 repeat that shows a loop has a value at least 1. Else `not_tested`.
- `committed_never_processed` is a finding when at least one counted repeat of either configuration has `consumer.counts.committed_never_processed >= 1`.
- Verdict: `no_verdict` when fewer than 5 C1 repeats are counted; otherwise `confirmed` when H3 holds, `contradicted` when H3 is contradicted, and `untestable` when H3 is `not_tested`. This is the plan's reading of `verdict`, which lists the four outcomes without an order; the readings differ only when fewer than 5 C1 repeats are counted, which G2 makes unreachable on these inputs (section 7).
- Recorded-only values (H2, `records_during_c1`, `processed_again`, `consumer_errors`) are taken from counted repeats only. A configuration with no counted repeat has no recorded value: the key is absent, never zero.

### 3.3 Pinned outcomes (G3)

G3 compares, in this order, and reports the first difference:

| Order | Rule | Recomputed result |
|---|---|---|
| 1 | `configurations.C1.H3_no_error_during_loop` | `not_tested` |
| 2 | `verdict` | `untestable` |
| 3 | `configurations.C0.H1_restart_rebalances` | `inconclusive` |
| 4 | `counted` | C0 `[]`, C1 `[1, 2, 3, 4, 5]` |
| 5 | `loop_repeats` | C1 `[]` |
| 6 | `configurations.C1.H2_low_timeout_rebalances` (recorded) | each C1 repeat: `subject_1` `{assigned 0, revoked 0, lost 0}`, `witness` `{0, 0, 0}` |
| 7 | `configurations.C1.records_during_c1` (recorded) | `processed_once` `[600, 600, 600, 600, 600]`, `processed_again` `[0, 0, 0, 0, 0]` |
| 8 | `both.committed_never_processed` (finding) | no finding; C1 `[0, 0, 0, 0, 0]`; C0 absent |
| 9 | `both.processed_again` (recorded) | C1 `[0, 0, 0, 0, 0]`; C0 absent |
| 10 | `both.consumer_errors` (recorded) | each C1 repeat `{witness 0, subject_1 0}`; C0 absent |

Then the preconditions, in this order:
1. Each C1 repeat: `consumer.kill_count` null; `consumer.offset_read.outcome` `success` with 32 `offsets` entries for partitions 0 to 31, each `offset >= 0` and `error_code` 0; `member_consumer_errors` and `rebalance_events` each have exactly the keys `witness` and `subject_1`; no `restart_rebalance` key.
2. Each C1 repeat: `processed_once + processed_again + committed_never_processed` equals the repeat's producer `counts.ok`, which is 600, and `processed_again_extra_rows` equals `processed_again`.
3. Each C0 repeat: candidate repeat `status` `complete_valid` with empty `reasons`; `consumer.status` `incomplete` with `reasons` exactly `["consumer_commit_frontier_short"]`; `consumer.kill_count` 20; `consumer.offset_read.outcome` `success` with 32 entries for partitions 0 to 31, each `error_code` 0; no `counts`, `member_consumer_errors`, `rebalance_events` or `restart_rebalance` key.
4. Each C0 repeat: the three `instance-end.json` members have `instance` 1, 2 and 3, `end_confirmed` true, `phase` `Failed` and `terminated.exit_code` 137; the witness's and the load generator's `pods.json` each list one pod whose single container (`enrichment-consumer`, `loadgen`) terminated with exit code 0.
5. Each C1 repeat: the subject's, the witness's and the load generator's `pods.json` each list one pod whose single container terminated with exit code 0.
6. Each archive manifest has `archive_complete` true and `gaps` `[]`. The C1 manifest has no object with a non-null `gap_code`. The C0 manifest has exactly 15 such objects, 3 per repeat; each has `gap_code` `configured_self_kill`, `kind` `native_monitoring_index`, `required` false and `state` `missing`, and its `source.name` contains the `pod_uid` of one of that repeat's three `instance-end.json` members.
7. Every repeat of both configurations has producer `counts` `{ok 600, loss 0, phantom 0, reported_failure 0, duplicate 0, reorder 0}` and `broker_count` `{role "LoadGenProducer", maximum 16, first_post_drain 16, lower_bound true}`.
8. `probe.log` line 1585 ends with `sku = "Premium"`, line 1570 with `capacity = 1` and line 1579 with `location = "uksouth"`; `full-C3.log` lines 1411, 1396 and 1405 likewise, after removing ANSI escape sequences and folding runs of spaces to one. Each of those lines follows the line `module.eventhubs.azurerm_eventhub_namespace.this[0*** will be created` (probe.log line 1567, full-C3.log line 1393) by fewer than 25 lines. The generator copies no log text; the report cites the line numbers only.

### 3.4 Pinned C0 evidence (G11)

Computed from the C0 candidate and the C0 pods artifact. `no_commit` is the sorted list of partitions whose `consumer.offset_read` offset is -1001. `third_to_load_end_seconds` is the C0 loadgen container's `finishedAt` minus instance 3's `terminated.finished_at`, in whole seconds (both are whole-second timestamps).

| Repeat | `no_commit` | Instance ends, `finished_at` UTC on 2026-12-05 (1, 2, 3) | Load generator container | `third_to_load_end_seconds` |
|---|---|---|---|---|
| 1 | `[0, 1, 2, 3, 5, 6, 8, 9, 10, 12, 13, 14, 15, 24, 27]` | 09:53:52, 09:54:43, 09:55:43 | 09:53:40 to 09:56:13 | 30 |
| 2 | `[0, 1, 2, 3, 5, 6, 8, 9, 10, 12, 13, 14, 15, 23, 24, 27]` | 10:00:14, 10:01:10, 10:02:10 | 10:00:02 to 10:02:35 | 25 |
| 3 | same as repeat 2 | 10:06:39, 10:07:36, 10:08:36 | 10:06:28 to 10:09:00 | 24 |
| 4 | same as repeat 2 | 10:12:59, 10:14:01, 10:15:01 | 10:12:48 to 10:15:20 | 19 |
| 5 | same as repeat 2 | 10:19:26, 10:20:27, 10:21:27 | 10:19:14 to 10:21:47 | 20 |

The no-commit counts are 15, 16, 16, 16 and 16 of 32.

### 3.5 `results/C04/2026-12-05.json`

Written as `json.dumps(document, indent=2, ensure_ascii=True) + "\n"`. Top-level keys exactly `publication` and `candidates`, in that order; `candidates` has exactly `C0` and `C1`, each JSON-equal to its pinned `candidate.json` member. `publication` has exactly these keys, in this order; `<...>` marks a value copied or computed from the named input.

```
item: "C04"
workload: "synthetic"
run: {workflow_run_id: 47503551219, attempt: 1, event: "workflow_dispatch", ref: "main",
      head_sha: "51af6c28b497a3250365f72c9887fb8380fc3dff", created_at: "2026-12-05T09:18:15Z",
      conclusion: "success", run_id: "c04-47503551219-1"}
expected_outcome: {path: "scenarios/C04/expected.yaml", sha256: "694dae5e6e6d1597858952bdca2029ee6dd11cfe224b71889260fd929331d5e1"}
scenario_definition: {path: "scenarios/C04/scenario.yaml", sha256: "ac8cbcfd83cc5c12d6fbc57814b89ef7bdf94aa1c4c56d14bb5b8464e6e9efa3"}
proposed_verdict: "untestable"
rule: "scenarios/C04/expected.yaml verdict.untestable_when: H3 is not_tested, because no counted C1 repeat showed a rebalance loop."
crash_point: <expected.yaml assessment_rules.crash_point, verbatim, whitespace folded as YAML folds it>
low_timeout: <expected.yaml assessment_rules.low_timeout, folded likewise>
counted: {C0: [], C1: [1, 2, 3, 4, 5]}
hypotheses:
  H1_restart_rebalances: {configuration: "C0", result: "inconclusive", counted_repeats: 0,
                          reason: "consumer_commit_frontier_short", decision: "https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7437844333"}
  H2_low_timeout_rebalances: {configuration: "C1", mode: "recorded_only", loop_threshold: "witness revoked + lost >= 2", loop_repeats: [],
                              repeats: <per C1 repeat {repeat, subject_1, witness}, each {assigned, revoked, lost}>}
  H3_no_error_during_loop: {configuration: "C1", result: "not_tested", loop_repeats: []}
records_during_c1: {mode: "recorded_only", processed_once: [600, 600, 600, 600, 600], processed_again: [0, 0, 0, 0, 0]}
committed_never_processed: {finding: false, separate_line: true, C1: [0, 0, 0, 0, 0]}
processed_again: {mode: "recorded_only", C1: [0, 0, 0, 0, 0]}
consumer_errors: {mode: "recorded_only", C1: <per repeat {repeat, witness, subject_1}>}
c0_incomplete: {reason: "consumer_commit_frontier_short", rule: "docs/blueprint.md line 780",
                repeats: <per C0 repeat {repeat, status, reasons, kill_count, no_commit, no_commit_count,
                          instance_ends: [{instance, pod, exit_code, started_at, finished_at, end_confirmed_at}],
                          load_generator: {started_at, finished_at}, third_to_load_end_seconds}>,
                inference: true}
archives: {C0: {archive_complete: true, gaps: [], manifest_sha256: "79705efd784a0a07d312a7fc3fb5bf0c47f9387ee53b6361efc7e594e93d8df5",
                self_kill_gap_objects: 15, gap_code: "configured_self_kill"},
           C1: {archive_complete: true, gaps: [], manifest_sha256: "a1b3e4fae514766f9a0344b8bdc1ab037a7310dc56510bd233ade340c334510b"}}
producer_counts: <per configuration, per repeat {repeat, ok, loss, phantom, reported_failure, duplicate, reorder}>
broker_connection_counts: <per configuration, per repeat {repeat, role, maximum, first_post_drain, lower_bound} from broker_count>
environment: {namespace_sku: "Premium", processing_units: 1, region: "uksouth",
              job_log_lines: {C0: {log: "probe.log", sku: 1585, capacity: 1570, location: 1579}, C1: {log: "full-C3.log", sku: 1411, capacity: 1396, location: 1405}},
              node_size: "Standard_D4ds_v5", node_size_source: "inferred from infra/cluster/aks.tf lines 44 and 51 at the base commit; not captured by the run"}
versions: <C0 candidate versions object; G2 requires the C1 object to be equal>
mutation_acceptance: {workflow_run_id: 47498237638, companion_run_id: 47492807096, commit: "51af6c28b497a3250365f72c9887fb8380fc3dff",
                      measurement_complete: true, break_passed: true,
                      summary_sha256: "50e976130544d92eedeb13ed449b363b1fd7417b52cac6ad936cd490f54aafc7",
                      relevance_check: {base: "51af6c28b497a3250365f72c9887fb8380fc3dff", head: "51af6c28b497a3250365f72c9887fb8380fc3dff", status: "not_applicable"}}
inputs: <one object per pinned input: name, source, sha256>
```

Absent never becomes zero: no key holds 0 or an empty list for an unavailable measurement. `gaps: []` is the receipt's own list; `counted.C0: []` and the two `loop_repeats: []` are computed empty sets.

### 3.6 Mutation acceptance (prerequisite)

Evidence, read 2026-12-05: run [47498237638](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/47498237638) of `verifier-c5-mutation.yml`, `workflow_dispatch` on `main` at `51af6c28b497a3250365f72c9887fb8380fc3dff` with companion run 47492807096 (same head), `success`, is the newest run in the workflow's runs list on `main`. Its summary artifact 15924839225 holds `summary.json` with `commit` `51af6c28b497a3250365f72c9887fb8380fc3dff`, `measurement_complete` true and `break_passed` true (hashes in section 3.1). That commit is the run head and includes the merges of #702 to #723. `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base 51af6c28b497a3250365f72c9887fb8380fc3dff --head <h> --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, run from the repository root at the base commit, printed `{"reasons": [], "status": "not_applicable"}` for `<h>` equal to the run head and to `50a0f3167236a186553a2ae09adfe272d1189e23`. The generator requires the summary values (G10); the implementer requires that no newer completed run on `main` failed.

### 3.7 `results/C04/2026-12-05.md`

ASCII only. Every fixed text below is written into the report exactly. `{x}` marks a value the generator fills from the pinned outcomes.

Title line, exactly:

`# C04: a consumer at session.timeout.ms 6000 had no rebalance after joining in five repeats with no fault induced, so the rebalance loop the guidance warns of did not occur and its no-error claim was not tested`

Then this three-sentence summary, exactly:

> Microsoft's troubleshooting guide for Kafka on Event Hubs says a session.timeout.ms below the recommended 30000 could cause time-outs and then constant rebalancing, and that this raises no exception or error; in run 47503551219 on Event Hubs Premium, a consumer at session.timeout.ms 6000 shared a group with a consumer at 30000 through five repeats of a 150 s synthetic load, and no network delay, broker slowness or other fault was induced. Neither consumer had a partition assigned, revoked or lost after its first assignment in any repeat, so the run shows only that a healthy consumer at session.timeout.ms 6000 did not loop on this namespace in five repeats; the claim that a loop raises no error was not tested, and the proposed verdict is `untestable`. Separately, the crash-looping configuration produced no complete repeat, because about half of the partitions were left with no committed offset, so whether each restart of a crashing consumer causes a rebalance is inconclusive on this run.

Then the line ``Proposed verdict: `untestable`.``

Then `## In plain words`, before any section that uses a verifier term. Paragraphs, exactly:

1. `**What was tested.** Two consumers share a group: the subject and the witness. In the low-timeout setting (C1) the subject runs session.timeout.ms 6000, the lowest value Microsoft's stated constraint allows, with heartbeat.interval.ms 3000, and the witness runs the baseline, session.timeout.ms 30000. Neither is stopped or killed, and nothing slows the network or the broker. A rebalance moves partitions between members; the guidance says a timeout this low could make members time out, rebalance and time out again. In the crash-loop setting (C0) three subject instances run one after another, and each kills itself with SIGKILL at its 20th message; the question there is whether each restart makes the witness see a rebalance.`
2. `**What was measured.** In all five low-timeout repeats, neither consumer had a partition assigned, revoked or lost after its first assignment, so no rebalance loop occurred. Every member recorded 0 consumer errors, each repeat processed all 600 synthetic messages once and none twice. In all five crash-loop repeats the verifier could not count the repeat: about half of the 32 partitions had no committed offset when the repeat ended, and the verifier's completion rule requires one.`
3. `**What the verdict means and does not mean.** The guidance says a low session.timeout.ms could cause the loop; it does not say it always will. This run induced no fault, so it shows only that a healthy consumer at session.timeout.ms 6000 did not loop on this namespace in five repeats. Because no loop occurred, the guidance's claim that a loop raises no error was not tested, and the verdict is \`untestable\`, not \`contradicted\`. A \`confirmed\` verdict would have covered only the constant-rebalance half of the guidance, not the "don't get any records" half; the verdict is judged on rebalances alone, and the record counts are reported separately.`

Then these sections, in order:

1. `## What was tested`: the crash point and the low-timeout settings, each verbatim from `assessment_rules` with YAML folding, preceded by `Crash point (from the expected outcome):` and `Low timeout (from the expected outcome):`; then exactly: "The workload is synthetic and its load lasts 150 s, the same as C01's. The witness runs the baseline session.timeout.ms 30000, not 6000. The verifier rejects a repeat in which any member's registered effective settings differ from its configured ones (`src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs` lines 143 to 152), and every low-timeout repeat passed that check. Kubernetes restart back-off is not tested; the restarts are new Jobs started by the workflow (docs/blueprint.md section 12, C04 row)."
2. `## What Microsoft and librdkafka say`, exactly these four items:
   - `- Microsoft's [Apache Kafka troubleshooting guide for Event Hubs](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-troubleshooting-guide) (read 2026-12-05), section "No records received": "consumers don't get any records and constantly rebalance. There's no exception or error when it happens" and "Make sure that your \`request.timeout.ms\` is at least the recommended value of 60000 and your \`session.timeout.ms\` is at least the recommended value of 30000. Having these settings too low could cause consumer time-outs, which then cause rebalances (which then cause more time-outs, which cause more rebalancing, and so on)".`
   - `- Microsoft's [Apache Kafka client configurations for Azure Event Hubs](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-configurations) (read 2026-12-05) recommends session.timeout.ms 30000 for librdkafka consumers, with a constraint of 6000 to 300000, and heartbeat.interval.ms 3000.`
   - `- librdkafka v2.16.0 \`CONFIGURATION.md\` line 131, \`session.timeout.ms\`: "If no hearts are received by the broker for a group member within the session timeout, the broker will remove the consumer from the group and trigger a rebalance."`
   - `- librdkafka v2.16.0 \`CONFIGURATION.md\` line 191 marks \`request.timeout.ms\` as a producer property ("The ack timeout of the producer request in milliseconds"). Inferred from that: for a librdkafka consumer only the session.timeout.ms half of the guide's advice applies.`
3. `## Results by repeat`: one table for `C1, subject at session.timeout.ms 6000` with columns `Repeat`, `Status`, `Subject assigned`, `Subject revoked`, `Subject lost`, `Witness assigned`, `Witness revoked`, `Witness lost`, `Loop`, `Subject errors`, `Witness errors`, `Processed once`, `Processed again`, `Committed, never processed`; and one table for `C0, crash-looping subject` with columns `Repeat`, `Status`, `Reason`, `Kill count`, `Partitions with no committed offset`. Then exactly: "The C1 counts are the verifier's rebalance events: each member's partition events after its first assignment and before the earliest member registration plus the 360000 ms window, so no member's final close is counted. A repeat shows a loop when the witness's revoked plus lost is at least 2."
4. `## Hypotheses`, one line each, exactly:
   - `- H1, each restart of the crashing subject causes a rebalance the witness observes (C0): inconclusive. No C0 repeat was counted: each was \`incomplete\` with reason \`consumer_commit_frontier_short\`, so the verifier computed no restart values. See "Why the crash-loop repeats were not counted".`
   - `- H2, rebalance counts at session.timeout.ms 6000 (C1), recorded only: the subject and the witness each had 0 assigned, 0 revoked and 0 lost in all five repeats. No repeat showed a loop.`
   - `- H3, no consumer error during a rebalance loop (C1): not tested. No counted repeat showed a loop. Every member recorded 0 consumer errors, but there was no loop for that to describe.`
   - `- Records during C1, recorded only: 600 processed once and 0 processed again in each repeat. Whether records were delivered is not part of the loop test.`
   - `- Committed, never processed, a finding on its own line: none (0 in each of the five counted repeats). C0 repeats are not counted.`
5. `## Why the crash-loop repeats were not counted`: exactly: "Each of the five C0 repeats was \`incomplete\` with the one reason \`consumer_commit_frontier_short\`. The verifier requires, for every partition that received messages in the repeat's window, a committed offset at or beyond the window's end; a missing committed offset makes the repeat incomplete (docs/blueprint.md line 780). The group's committed offsets, read by the verifier after each repeat, had none on 15 of the 32 partitions in repeat 1 and on 16 in repeats 2 to 5. Every subject instance ended with exit code 137 at its kill, as designed, and the workflow confirmed each end before it started the next instance. In every repeat the third instance ended 19 to 30 s before the load generator's container ended, so for the rest of the load the witness was the only member."; then a table with columns `Repeat`, `Partitions with no committed offset`, `Instance 1 end`, `Instance 2 end`, `Instance 3 end`, `Load generator`, `Third end to load end (s)` from section 3.4; then exactly: "Inferred, not measured: a partition that no subject instance had committed then passed to the witness, which, with \`auto.offset.reset\` \`latest\` (\`src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs\` line 185), starts at the partition's end (librdkafka v2.16.0 \`CONFIGURATION.md\` line 206), so it had nothing there to process or commit. The run does not establish, partition by partition, why each listed partition had no commit. Under this design no C0 repeat can be counted, so whether each restart causes a rebalance is published as inconclusive (#651 decision 7437844333 point 1). No result for H1 is drawn from the consumers' own client logs."
6. `## Producer side and broker connections`: as in the C06 report, from each repeat's `counts` and `broker_count`, one row per configuration and repeat, followed by "Broker connection counts are the load generator producer's only, and are lower bounds, as each repeat's `broker_count.lower_bound` records."
7. `## Run validity and evidence`: the run line (id, attempt, event, ref, head, created, conclusion); "The C1 candidate is \`complete_valid\` with no reasons. The C0 candidate is \`incomplete\` with reasons \`consumer_commit_frontier_short\` and \`j10_consumer_counts_unavailable\`; the second is added whenever a phase has no consumer counts (docs/operations/verifier-contract.md line 136). Every repeat of both is \`complete_valid\` on the producer side."; both archive receipts `archive_complete` true with no gaps, each with its manifest SHA-256; then exactly: "The C0 archive manifest lists 15 optional native-monitoring objects as missing with gap code \`configured_self_kill\`, three per repeat, one for each subject instance that killed itself."; per configuration, links to the three artifacts; the per-repeat pod evidence as member paths inside each pods artifact (C0: the three `instance-end.json`, witness and loadgen `pods.json`; C1: subject, witness and loadgen `pods.json`); `Artifacts expire 2027-03-05T09:18:16Z.`
8. `## Environment and versions`: Namespace SKU Premium, 1 processing unit and region uksouth, cited by log line number (`probe.log` lines 1585, 1570 and 1579; `full-C3.log` lines 1411, 1396 and 1405), no log text quoted; node size `Standard_D4ds_v5`, inferred from `infra/cluster/aks.tf` lines 44 and 51 and not captured; the `versions` object; `source_commit`; each phase's `worker_started_utc` and `judge_completed_utc`.
9. `## Mutation acceptance`: run 47498237638 with companion run 47492807096, commit `51af6c28b497a3250365f72c9887fb8380fc3dff`, `measurement_complete` true, `break_passed` true, the summary SHA-256, and "The mutation campaign measured the run head itself, so the relevance check from that commit to the run head reports \`not_applicable\` (docs/agents/factory.md \"Evidence pack\")."
10. `## Not tested`, exactly:
    - `- A rebalance loop under an induced fault, such as network delay, broker slowness or a paused consumer: not tested. This run induced none.`
    - `- The claim that a rebalance loop raises no exception or error: not tested, because no loop occurred.`
    - `- Kubernetes restart back-off (first half of K-09): not tested; the restarts are new Jobs started by the workflow (docs/blueprint.md section 12, C04 row).`
    - `- The request.timeout.ms half of the guide's advice: not applicable to a librdkafka consumer, where request.timeout.ms is a producer property (inference from librdkafka v2.16.0 CONFIGURATION.md line 191).`
    - `- Whether each restart of a crashing consumer causes a rebalance: inconclusive on this run; no crash-loop repeat could be counted.`
11. `## Sources`: the run and its artifacts and job logs; `scenarios/C04/scenario.yaml` and `expected.yaml` at the run head with their SHA-256; the sources of section 1 items 1 and 2; the two Microsoft pages with their read date; librdkafka v2.16.0 `CONFIGURATION.md` (SHA-256 `b68b3e195018f0b77f32ddf9f2dde9c71642631e963571e5e382255a5d326f89`) lines 131, 191 and 206; this repository at the run head: `ConsumerJudgement.cs` lines 103 and 143 to 152, `BaselineSettingsCatalog.cs` lines 149, 151 and 185, `infra/cluster/aks.tf` lines 44 and 51, docs/blueprint.md lines 780, 1225 and 1333, docs/operations/verifier-contract.md lines 128 and 136; the mutation runs; the generator and receipt.

The report names no earlier C04 run or smoke as a result (AGENTS.md GOVERNANCE "Verdict integrity"). It does not mention the native `cgrp` log observations of the diagnosis beyond the last sentence of section 5 (IR3). `text_must_state` maps as follows: crash point and low-timeout settings to "What was tested"; synthetic workload and 150 s to "What was tested"; restart back-off to "What was tested" and "Not tested"; the request.timeout.ms inference to "What Microsoft and librdkafka say" and "Not tested"; witness 30000 to paragraph 1 and "What was tested"; the confirmed-covers-half sentence to paragraph 3. Decision 7437844333 point 2 maps to summary sentences 1 and 2 and paragraph 3.

### 3.8 `README.md` line 33

Replace line 33 with the row the generator prints, exactly:

`| C04 | Rebalancing without application errors | A consumer at session.timeout.ms 6000 had no rebalance after joining in five repeats, with no fault induced, so no rebalance loop occurred and the claim that a loop raises no error was not tested. The crash-loop half is inconclusive on this run: no repeat could be counted, because about half of the partitions were left with no committed offset. Synthetic workload. | untestable | [Report](results/C04/2026-12-05.md) |`

The generator prints the row; acceptance step 2 compares it with line 33 byte for byte, and `write_outputs` replaces line 33 only after checking that it starts with `| C04 |`.

## 4. Requirements

- R1. WHEN the generator starts, THEN it checks every pinned hash, and fails `G1` on any difference.
- R2. WHEN both candidates are read, THEN each has `scenario_id` `C04`, `configuration_id` and `phase` equal to its configuration, `run_id` `c04-47503551219-1`, `source_commit` `51af6c28b497a3250365f72c9887fb8380fc3dff` and `synthetic` true, exactly repeats 1 to 5, and equal `versions` objects; the C1 root `status` and `consumer.status` are `complete_valid` with empty `reasons`, and each C1 repeat `status` and `consumer.status` are `complete_valid` with empty `reasons`; the C0 root `status` and `consumer.status` are `incomplete` with `reasons` exactly `["consumer_commit_frontier_short", "j10_consumer_counts_unavailable"]` and the C0 root `consumer` has no `counts`. Otherwise `G2`.
- R3. WHEN the rules of section 3.2 are recomputed, THEN each result and recorded value equals section 3.3 in its order, then each precondition holds in its order. The first difference prints `FAIL G3: <rule> <computed>, expected <pinned>` or `FAIL G3: precondition <n>`. Otherwise the implementer stops (a finding, not a fix).
- R4. WHEN root counts are compared, THEN each root producer `counts` key equals the sum over repeats in both configurations, and each C1 root `consumer.counts` key equals the sum over repeats. Otherwise `G4`.
- R5. WHEN the archive receipts are read, THEN each has `archive_complete` true, `gaps` `[]`, `kind` `run_evidence_archive_receipt`, `identity` with `github_run_id` `"47503551219"`, `github_run_attempt` 1, `phase` equal to its configuration, `run_id` `c04-47503551219-1` and `source_commit` `51af6c28b497a3250365f72c9887fb8380fc3dff`, and `manifest.sha256` equal to the manifest member hash. Otherwise `G5`.
- R6. WHEN run with `--check`, THEN the rendered JSON and report equal the committed files byte for byte, and the printed README row equals line 33. Otherwise `G7`.
- R7. WHEN the report and README row are rendered, THEN they contain only ASCII. Otherwise `G8`.
- R8. WHEN the report is rendered, THEN it opens with the title, the summary, the verdict line and `## In plain words`, each verbatim; it contains verbatim every other fixed text of section 3.7; `## In plain words` precedes `## What was tested`; no text before `## In plain words` contains `consumer_commit_frontier_short`, `complete_valid`, `rebalance_events`, `restart_rebalance`, `member_consumer_errors`, `H1`, `H3` or `not_tested`; and the summary contains each of the phrases "could cause", "no network delay, broker slowness or other fault was induced", "shows only that a healthy consumer at session.timeout.ms 6000 did not loop on this namespace in five repeats" and "the claim that a loop raises no error was not tested" (IR4). Otherwise `G9`.
- R9. WHEN the mutation summary is read, THEN `measurement_complete` and `break_passed` are true and `commit` is `51af6c28b497a3250365f72c9887fb8380fc3dff`. Otherwise `G10`.
- R10. WHEN the C0 evidence of section 3.4 is computed, THEN each repeat's `no_commit`, instance ends, load generator times and `third_to_load_end_seconds` equal section 3.4, and `third_to_load_end_seconds` is above 0 in every repeat. Otherwise `G11`, and the implementer stops (a finding).
- R11. The checks run in the order G1, G2, G3, G4, G5, G10, G11, then rendering, G8, G9, and G7 only with `--check`. The first failure prints `FAIL G<n>: <reason>` and exits 1. G6 and G12 are not used, so the numbers match the C06 generator's.
- R12. `--self-test` runs the real inputs, printing `PASS real_inputs`, then each case of section 6 on an in-memory copy (hash cases before G1, others after), printing `PASS <case>` when it fails at its expected check with the expected reason prefix, and exits 0 only if every case matched.

## 5. Invariants and safety rules

- No edit to an expected outcome, verdict rule, verifier output or candidate; `scenarios/C04/expected.yaml` stays as on `main` (AGENTS.md GOVERNANCE "Verdict integrity"; IR1). A recomputation that disagrees with a candidate or section 3.3 is a finding: stop under section 10.
- No dispatch by the implementer, no Azure access, no secret, tenant ID or subscription ID (hard safety rules 2, 3 and 7). Job-log lines are cited by number; the generator copies no log text.
- No number that was not measured or computed by script (hard safety rule 11; docs/agents/pull-requests.md rule 4). Every causal step the run did not measure is labelled an inference with its source (docs/agents/pull-requests.md rule 2; IR2).
- The native `cgrp` observations of the C0 diagnosis are not used as evidence for any hypothesis (IR3).
- The published results show run 47503551219 only. The pull request is labelled `verdict`, touches protected paths and is merged by Hari only.

## 6. Test map

The tests are the generator's `--self-test` cases; each changes one value in memory. No existing test changes. Standing fixture rule: when an existing test's fixture is rejected by a new check, the implementer does exactly one of (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises, or (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check; the implementation notes list each change with the check that forces it, and the cold review and Codex review check each one. This pull request adds no test outside the generator, so the rule is expected not to apply.

| Req | Case | Change | Expected |
|---|---|---|---|
| R1 | `hash_c1_candidate` | one byte of the C1 `candidate.json` member | `FAIL G1` |
| R1 | `expected_yaml_edit` | one byte of `expected.yaml` | `FAIL G1` |
| R1 | `mutation_hash` | one byte of `summary.json` | `FAIL G1` |
| R1 | `pods_hash` | one byte of `c04-C0-pods.zip` | `FAIL G1` |
| R1 | `log_hash` | one byte of `probe.log` | `FAIL G1` |
| R2 | `c1_repeat_status` | C1 repeat 3 `consumer.status` to `incomplete`, `reasons` `["consumer_commit_frontier_short"]` | `FAIL G2` |
| R2 | `c0_root_reasons` | C0 root `reasons` without `j10_consumer_counts_unavailable` | `FAIL G2` |
| R2 | `versions_differ` | C1 `versions.librdkafka` to `2.15.0` | `FAIL G2` |
| R3 | `loop_at_two` | C1 repeat 2 `rebalance_events.witness.revoked` to 2 | `FAIL G3: configurations.C1.H3_no_error_during_loop holds, expected not_tested` |
| R3 | `loop_revoked_lost` | C1 repeat 2 `rebalance_events.witness.revoked` and `.lost` each to 1 | `FAIL G3: configurations.C1.H3_no_error_during_loop holds, expected not_tested` |
| R3 | `loop_below` | C1 repeat 2 `rebalance_events.witness.revoked` to 1 | `FAIL G3: configurations.C1.H2_low_timeout_rebalances` (no loop at 1, so `loop_repeats` still equals `[]`) |
| R3 | `loop_subject_only` | C1 repeat 4 `rebalance_events.subject_1.revoked` to 5 | `FAIL G3: configurations.C1.H2_low_timeout_rebalances` (the loop reads the witness only) |
| R3 | `loop_with_error` | C1 repeat 2 `rebalance_events.witness.revoked` to 2 and `member_consumer_errors.subject_1` to 1 | `FAIL G3: configurations.C1.H3_no_error_during_loop contradicted, expected not_tested` |
| R3 | `error_no_loop` | C1 repeat 1 `member_consumer_errors.witness` to 1 | `FAIL G3: both.consumer_errors` |
| R3 | `h1_all_counted` | every C0 repeat: `consumer.status` `complete_valid`, `reasons` `[]`, `counts` `{processed_once 600, processed_again 0, processed_again_extra_rows 0, committed_never_processed 0}`, `member_consumer_errors` `{witness 0, subject_1 0, subject_2 0, subject_3 0}`, `rebalance_events` zeros for those members, `restart_rebalance` `[{instance 2, registered_to_assigned_microseconds 1000000, witness_assigned 1, witness_revoked 1, witness_lost 0}, {instance 3, same}]` | `FAIL G3: configurations.C0.H1_restart_rebalances holds, expected inconclusive` |
| R3 | `h1_counted_zero` | as `h1_all_counted` in C0 repeat 1 only, with the instance 3 entry's witness counts each 0 | `FAIL G3: configurations.C0.H1_restart_rebalances contradicted, expected inconclusive` |
| R3 | `h1_counted_null` | as `h1_counted_zero`, with that entry's `registered_to_assigned_microseconds` null | `FAIL G3: counted` (H1 stays inconclusive: a null entry neither holds nor contradicts) |
| R3 | `cnp_one` | C1 repeat 3 `committed_never_processed` to 1, `processed_once` to 599 | `FAIL G3: configurations.C1.records_during_c1` |
| R3 | `processed_again_one` | C1 repeat 1 `processed_again` and `processed_again_extra_rows` to 1, `processed_once` to 599 | `FAIL G3: configurations.C1.records_during_c1` |
| R3 | `kill_count_set` | C1 repeat 4 `kill_count` to 1 | `FAIL G3: precondition 1` |
| R3 | `offsets_short` | remove the last entry of C1 repeat 1 `offset_read.offsets` | `FAIL G3: precondition 1` |
| R3 | `extra_rows` | C1 repeat 3 `processed_again_extra_rows` to 1 | `FAIL G3: precondition 2` |
| R3 | `c0_reason_extra` | C0 repeat 2 `consumer.reasons` adds `consumer_configuration_mismatch` | `FAIL G3: precondition 3` |
| R3 | `c0_kill_count` | C0 repeat 1 `kill_count` to 19 | `FAIL G3: precondition 3` |
| R3 | `instance_exit` | C0 repeat 3 instance 2 `terminated.exit_code` to 0 | `FAIL G3: precondition 4` |
| R3 | `instance_unconfirmed` | C0 repeat 5 instance 1 `end_confirmed` to false | `FAIL G3: precondition 4` |
| R3 | `c1_witness_exit` | C1 repeat 2 witness container exit code to 1 | `FAIL G3: precondition 5` |
| R3 | `manifest_gap_c1` | the first object's `gap_code` in the C1 manifest to `"x"` | `FAIL G3: precondition 6` |
| R3 | `manifest_gap_kind` | the first C0 gap object's `gap_code` to `"x"` | `FAIL G3: precondition 6` |
| R3 | `producer_loss` | C0 repeat 1 `counts.loss` to 1 | `FAIL G3: precondition 7` |
| R3 | `env_line` | in-memory `probe.log` line 1585 value `"Premium"` to `"Standard"` (after G1) | `FAIL G3: precondition 8` |
| R4 | `root_sum` | C1 root `consumer.counts.processed_once` 3000 to 2999 | `FAIL G4` |
| R5 | `archive_gap` | C0 receipt `gaps` to `["x"]` | `FAIL G5` |
| R5 | `receipt_phase` | C1 receipt `identity.phase` to `C0` | `FAIL G5` |
| R9 | `mutation_incomplete` | summary `measurement_complete` to false | `FAIL G10` |
| R9 | `mutation_commit` | summary `commit` to `50a0f3167236a186553a2ae09adfe272d1189e23` | `FAIL G10` |
| R10 | `c0_partition_committed` | C0 repeat 1 partition 0 offset to 25 | `FAIL G11` |
| R10 | `third_end_after_load` | C0 repeat 4 instance 3 `terminated.finished_at` to `2026-12-05T10:15:21Z` | `FAIL G11` |
| R10 | `third_end_at_load` | C0 repeat 4 instance 3 `terminated.finished_at` to `2026-12-05T10:15:20Z` | `FAIL G11` (0 is not above 0) |
| R7 | `non_ascii` | an en dash in the rendered report | `FAIL G8` |
| R8 | `verifier_term_early` | `complete_valid` inserted in the summary | `FAIL G9` |
| R8 | `ir4_phrase_missing` | "the claim that a loop raises no error was not tested" removed from the summary | `FAIL G9` |
| R6 | `report_edit` | one table cell of the committed report, with `--check` | `FAIL G7` |

Boundaries: the loop reads the witness's revoked plus lost 1 (no loop) and 2 (loop), with revoked alone and with revoked and lost together, and ignores the subject's counts. H3 reads a loop with errors 0 (holds) and 1 (contradicted). H1 reads all five counted with positive witness counts (holds), one counted with zero witness counts (contradicted) and one counted with a null time (inconclusive). G11 reads the third instance ending after, at and (on the real inputs) before the load end.

The receipt states that the verdict's `no_verdict` branch, and its overlap with `untestable`, are unreachable as first failures, because G2 requires all five C1 repeats to be `complete_valid`.

## 7. Deployment assumptions

None: the pull request deploys nothing, and all its evidence is recorded output pinned by hash.

## 8. Acceptance

Run from the repository root, with the inputs of section 3.1 in a scratch directory `$IN` outside the repository.

1. `sha256sum` of each ZIP, member and log equals section 3.1, and each ZIP hash equals its artifact API `digest`. Evidence: the output in the receipt.
2. `python3 -I docs/operations/evidence/issue-741-c04-verdict/make_results.py --inputs "$IN"` writes the two results files and line 33 and prints the README row. Evidence: exit 0.
3. The same with `--check`. Evidence: exit 0 and `PASS check`.
4. The same with `--self-test`. Evidence: `PASS real_inputs` and one `PASS <case>` per case of section 6, exit 0.
5. `python3 -m json.tool results/C04/2026-12-05.json > /dev/null`. Evidence: exit 0.
6. The mutation relevance check of section 3.6 from `51af6c28b497a3250365f72c9887fb8380fc3dff` to the run head and to `origin/main` prints `not_applicable`, and the runs list shows 47498237638 as the newest completed `verifier-c5-mutation.yml` run on `main`, or every newer one completed with `success`. Evidence: outputs in the receipt.
7. `npm run check:docs`. Evidence: no warning on a changed file, or each explained.
8. `LC_ALL=C grep -rnP '[^\x00-\x7F]' results/C04/ docs/operations/evidence/issue-741-c04-verdict/` and the same on line 33 of `README.md`. Evidence: no output.
9. `git diff --name-only origin/main...HEAD` lists exactly the five paths of section 2, and `git diff origin/main...HEAD -- README.md` changes only line 33.
10. Cold review under AGENTS.md "Before opening a pull request" rule 8; Codex review and Codex security review requested as hard safety rule 10 allows; the pull request labelled `verdict`.

`scripts/verify-dotnet.sh` is not required: no file under `src/` or `tests/` changes (docs/agents/pull-requests.md "Verification gates", last paragraph).

## 9. Sources

- Run [47503551219](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/47503551219), its artifacts, jobs and job logs, read 2026-12-05 through the GitHub REST API.
- Mutation runs [47498237638](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/47498237638) and [47492807096](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/47492807096), and the runs list of `verifier-c5-mutation.yml`, read 2026-12-05.
- Microsoft, [Apache Kafka troubleshooting guide for Event Hubs](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-troubleshooting-guide), section "No records received", and [Apache Kafka client configurations for Azure Event Hubs](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-configurations), "librdkafka configuration properties", "Consumer only" rows `heartbeat.interval.ms` and `session.timeout.ms`; each fetched with the Microsoft Learn MCP tool `microsoft_docs_fetch` on 2026-12-05 (plan rule 1). The configurations page writes the `session.timeout.ms` constraint with a non-ASCII dash, so the report states it in words.
- librdkafka v2.16.0 [`CONFIGURATION.md`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md) (SHA-256 `b68b3e195018f0b77f32ddf9f2dde9c71642631e963571e5e382255a5d326f89`) lines 131 (`session.timeout.ms`, C), 132 (`heartbeat.interval.ms`, C), 191 (`request.timeout.ms`, P), 206 (`auto.offset.reset`, C) and 212 (C/P legend), fetched with `curl` from `raw.githubusercontent.com` on 2026-12-05.
- This repository at the base commit, equal to the run head for these paths: `scenarios/C04/expected.yaml`, `scenarios/C04/scenario.yaml` (lines 12 to 14 and 37 to 44), `scenarios/profiles/c01-consumer.yaml` line 20 (150 s at 4 per second), `src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs` lines 103 and 143 to 152, `src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` lines 149, 151 and 185, `infra/cluster/aks.tf` lines 44 and 51, docs/blueprint.md lines 780, 804 to 843, 1225 and 1333, docs/operations/verifier-contract.md lines 128 and 136, `docs/operations/evidence/issue-680-c06-verdict/make_results.py`, `README.md` line 33.

## 10. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope; when a pinned hash differs from a fresh download; when `scenarios/C04/expected.yaml` or `scenarios/C04/scenario.yaml` on `main` no longer equals its pinned hash, for example after the #651 c04-redesign `c04r-expected` pull request merges (the published verdict then needs a new plan revision); when G2 to G5, G10 or G11 fails on the real inputs (a finding under "Verdict integrity", not a fix); when any of #702, #708, #710, #712, #718 or #723 is not merged; when a `verifier-c5-mutation.yml` run on `main` newer than 47498237638 has completed without success; or when an open question below is unanswered.

## 11. Choices made under "Act or ask"

Ordinary reversible choices within authority (docs/agents/factory.md "Act or ask"); Hari may change any when he reviews the pull request.

1. Shape: the C06 verdict shape, date 2026-12-05, one pull request.
2. The report leaves out the native `cgrp` log observations of the diagnosis; IR3 allows either, and leaving them out keeps every published statement on verifier or pod evidence. The C0 section states the measured pod times and labels the reset mechanism an inference.
3. The README "Guidance" cell stays `Rebalancing without application errors`; only the "Observed", "Verdict" and "Details" cells change.
4. G3 compares the judged rules before the recorded values, so the self-test reaches H3, the verdict and H1 as first differences.
5. The environment values are checked against the cited job-log lines (precondition 8), which the C06 generator held as unchecked constants.

## 12. Plan-check answers

(a) Effort that scales with a number unknown at planning time: none. The inputs are 6 artifacts, 2 logs and 1 mutation summary, fixed by section 3.1; the pods reads are 40 named members (25 in C0, 15 in C1). The run needs no dispatch.

(b) The parent split row names one verdict pull request for C04. This plan is stricter: it adds the recomputation of every `expected.yaml` rule, the archive, environment and mutation checks, the C0 evidence table, the plain-words order and IR4 phrase checks, and the self-test, as docs/agents/pull-requests.md rules 2 and 4, AGENTS.md "Verdict integrity" and IR2 and IR4 require.

(c) Dependencies neither on `main` nor in the pull request: the run's artifacts and logs, recorded output pinned by hash and retained until 2027-03-05T09:18:16Z; the mutation summary of run 47498237638, pinned by hash; the librdkafka file, pinned by tag and hash; the Microsoft pages, not versioned, read 2026-12-05. No deployed container, image, chart or runtime is assumed.

(d) Routes:
- The required `.NET verification` check: `.github/workflows/dotnet-verification.yml` lines 3 to 9 on `main` at `50a0f3167236a186553a2ae09adfe272d1189e23` trigger on every `pull_request` and `merge_group` with no path filter. No test under `tests/` reads `results/` or `README.md` (`git grep -n -E 'results/C|README\.md' -- tests` at that commit finds none). The C06 verdict pull request, which changed the same classes of path, passed every check on its head `ce2b89af607ba342aeaf930c484860897356acbd` (check-runs API, read 2026-12-05) and merged.
- The required `Lifecycle verification` check: `.github/workflows/dotnet-verification.yml` lines 167 to 220 at `50a0f3167236a186553a2ae09adfe272d1189e23` run `infra/scripts/tests`, `scripts/tests/test_azure_cli_session.py`, `infra/scripts/lifecycle/check-offline.sh` and the chart load-generator check; none reads `results/`, `README.md` or `docs/operations/evidence/` (check 7440005978, route list). #681 passed it.
- `npm run check:docs` (`scripts/` docs check, acceptance step 7): advisory, as in the C06 pull request.
- The mutation acceptance of docs/agents/factory.md "Evidence pack": satisfied by run 47498237638 on the run head (section 3.6); this pull request changes no mutation input.
- The merge queue route of AGENTS.md "GitHub issues and pull requests": Hari merges, as for #681.
- The `implement-plan` selection route (docs/agents/factory.md "Item lifecycle" step 3, item-level approval under step 2): not shown to accept until Q1 is answered.

## 13. Open questions for Hari

Q1. Item-level approval of #741 (check 7440005978 finding 2). `implement-plan` verifies item-level approval using the listed parent items (docs/agents/factory.md "Item lifecycle" steps 2 and 3). #741 lists #597 and #651. #597 carries `ready-for-agent` (event 2026-11-28T07:37:31Z, actor `haripraghash-bot`), and [#597 decision 7237175612](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7237175612) says that label covers every child of the batch, but a parent decision binds a child only when a decision or approval on the child links and adopts it, and #741 has none. #651 has no `ready-for-agent` event. Options:
- (a) Recommended: Hari's `## Approval` of this plan also links and adopts decision 7237175612 for #741, so the #597 label is the item approval of #741. It needs no new label and changes nothing else.
- (b) Hari applies `ready-for-agent` to #741.
Effect on the verdict route: without one of them, the implementing session may hand off at selection, and the verdict pull request waits.
