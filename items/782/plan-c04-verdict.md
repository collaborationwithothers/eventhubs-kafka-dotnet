# C04 verdict contract-grade plan

Revision: 3. Base commit: `main` at `3e91b3b7e5d3b97c902f7c45accc42a7b16334f7`.

This plan covers one pull request, `c04-verdict`. It publishes the C04 evidence pack and proposed verdict from run 47620005983. Recomputed from the two phase candidates, H1 (each restart rebalances) holds, every C1 repeat shows a rebalance loop as `expected.yaml` defines it, and H3 (no consumer error during the loop) holds, so the expected outcome selects `confirmed`. Separately, the `committed_never_processed` finding is present in 9 of 10 repeats (C0 1925 messages, C1 16). Hari decided both open questions of revision 1 ([decision 7456358983](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/782#issuecomment-7456358983)): the partitions concerned come from archive objects he extracts by hand and the control session verifies by hash, and the pack publishes with both archive receipts at `archive_complete` false. Revision 3 pins the partition rows the control session posted after Hari's download (section 4.4).

Item: C04, constant rebalancing without an error and a crash-looping consumer, crash restarts (C0) versus a subject at `session.timeout.ms` 6000 stopped twice by the workflow (C1) [issue #782; parent items #597 and #651; #597 split entry 7]. Workload data is synthetic. Every number below is copied from a pinned run artifact or a cited source, or computed from them by script on 2026-12-06; no number is an estimate unless labelled.

## 1. What changed

Revision 3 applies [decision 7456915806](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/782#issuecomment-7456915806) (Hari, in the #651 control session chat on 2026-12-06: "fix yes") and pins the rows of [control action 7456994684](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/782#issuecomment-7456994684), the step that revision 2's section 15 deferred. Changes since revision 2 (commit `a9d196d172faa15815ae70a7c755e95c290fb931`):
- The partition rows are pinned in section 4.4 as constants, with check G11 (R13) against the candidate counts and the test cases of section 7; the JSON (`partitions_concerned`, section 4.5) and the report (section 4.6 item 5) render them; acceptance step 10 re-derives the download list from the pinned manifests. Revision 2's section 15 `Deferred work` is complete and removed; the stop rule (section 11) no longer waits for it.
- [Check 7456536942](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/782#issuecomment-7456536942) finding 1, with its literal text (sections 4.3, 4.6 items 8 and 12, 10); P2-2 (section 13 (d) cites gates G2, G3 and G4); P2-3 (section 13 (c) lists the rows). P2-1 is applied in implementation, as decision 7456915806 point 2 directs; R5 states it so that no implementer has to choose.

The revision changes published wording, a requirement and the test map, so it gets one fresh check (decision 7456915806 point 2).

Revision 2 history:

Revision 2 applies [decision 7456358983](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/782#issuecomment-7456358983) (Hari, in the #651 control session chat on 2026-12-06: "1 yes, 2 yes") and the findings of [check 7455693154](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/782#issuecomment-7455693154) on revision 1 (commit `b5026267546bad8e7ae11001256e29a9f12badba`), each with the check's literal text:
- Decision point 1 (Q1, option (a)): section 4.4 now states the route and provenance of the partition rows; the JSON key `partitions_concerned` (section 4.5) and the report text (section 4.6 item 5) gain the provenance wording; the rows themselves are pinned by a later revision (section 15, `Deferred work`). The download list is [comment 7456397026](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/782#issuecomment-7456397026).
- Decision point 2 (Q2, yes, no separate issue): section 4.3's last paragraph and section 14 change to match.
- Finding 3: the cause of the 1048576-byte witness log cut is the consumer Job collector's 1 MiB per-log cap (`infra/scripts/lifecycle/lifecycle.sh` lines 18, 354, 358 and 367), in sections 4.3, 4.6 items 8 and 12, and 10. The Q2 text that finding 3 also corrects is superseded by the decision.
- Finding 4: G3 checks preconditions first (R3, section 4.2); `cnp_zero`'s expected value and the unreachable-cases paragraph change (section 7).
- Finding 5: "lost its partitions at each stop" becomes "lost its partitions twice" (title, summary, README row); the C0 witness-event attribution sentence in section 4.6 item 6 is replaced.
- P2-1: section 4.3 and R5 pin the key sets of the witness `collection-status.json`. P2-2: R6 identifies each `consumer_pause` object by `source.name`. P2-3: section 4.6 item 5 cites `docs/operations/verifier-contract.md` line 128 for the 19 messages.

The revision changes published wording, a requirement, test-map values and the open questions, so it needs a new check (docs/agents/factory.md "Item lifecycle" step 1).

## 2. Goal and authority

Goal: publish C04's proposed verdict with the evidence pack that docs/agents/factory.md "Evidence pack" requires, from run 47620005983 only, so Hari can approve or reject it.

Authority, in creation order. Files at `items/<issue>/state.md` are historical and not read (docs/agents/factory.md "Decision log", last paragraph).

1. [Issue body](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/782), author `haripraghash-bot` (`MEMBER`), created 2026-12-06T09:50:44Z, `updated_at` 2026-12-06T09:50:44Z when read; the issue had no comments when read. It names `Parent items: #597, #651`, `Split entry: 7 (C04 verdict pull request)`, the predecessor pull requests #748, #758, #768, #754, #763, #766, #770 and #769, and the predecessor run 47620005983. Its five decided requirements: (1) `scenarios/C04/expected.yaml`, the verdict rules and anything under `results/` other than this verdict's new report are not changed, and a difference from the expected outcome is a finding; (2) each hypothesis is judged by the decision rules in `expected.yaml` against the candidates of run 47620005983, with the archive receipts cited, and inferences are labelled; (3) the published text states that the evictions were induced by pausing the subject; (4) where it applies, the wording rule of #651 decision 7437844333 point 2 carries over; (5) run 47503551219 is diagnosis evidence only and is not published. Known constraint: the planning session confirms it can read the run artifacts before it pins their hashes. Claude Code plans and implements; Hari approves the verdict and the report and merges.
2. The decisions the body cites, applied through the body:
   - [#597 decision 7254869823](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7254869823) point 1: each verdict follows its own scenario run (thumbs-up from `haripraghash` reported by `scripts/decision-log.py --issue 782 --issue 597 --issue 651`, exit 0).
   - [#651 decision 7440582594](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7440582594) points 1 and 2: the C04 result is published once, from the redesigned run; run 47503551219 is not published; point 2 of decision 7437844333 carries over where it applies.
   - [#651 decision 7437844333](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7437844333) point 2: the wording required "if the verdict is `untestable`". The recomputed verdict is `confirmed` (section 4.2), so the rule does not apply; if G3 finds `untestable`, the implementer stops (section 11) and the rule applies in the revision that follows.
   - [#651 decision 7438691182](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7438691182) point 2: the published text states that the evictions were induced (thumbs-up reported).
3. The parent's split and batch decisions, through the body's `Split entry:` line: [#597 decision 7235680921](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7235680921) points 2 and 4 (the folds not tested are published as not tested; Kubernetes restart back-off is stated as not tested) and [#597 decision 7236013792](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7236013792) point 2 (split entry 7 is one verdict pull request for C04).
4. [Decision 7456358983](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/782#issuecomment-7456358983) on #782, 2026-12-06T11:07:12Z, author `haripraghash-bot` (`MEMBER`), no confirmation line. Hari: "1 yes, 2 yes". Point 1: Q1 option (a); Hari downloads by hand the archive objects of option (a), the control session verifies each SHA-256 against the pinned manifest and posts, per repeat, the partitions with at least one never-processed offset and the count on each; Hari accepts that those rows become public; the report states that the objects were extracted by Hari by hand and verified against the manifest by hash, as for C06. Point 2: Q2 yes; the pack publishes with both receipts at `archive_complete` false, quoted verbatim, with the cause stated from the source as check 7455693154 finding 3 gives it; no separate issue on the cut logs. It relaxes no gate or cap and names no run, so it needs no thumbs-up (docs/agents/factory.md "Item lifecycle" step 3).
5. [Decision 7456915806](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/782#issuecomment-7456915806) on #782, 2026-12-06T11:51:38Z, author `haripraghash-bot` (`MEMBER`), no confirmation line. Hari: "fix yes". Point 1 adopts check 7456536942 finding 1 with its literal text; point 2 has this revision carry it with P2-2 and P2-3, applies P2-1 in implementation, and gives the revision one fresh check. It changes wording and a citation only, so it needs no thumbs-up.

The rows of section 4.4 enter through decision 7456358983 point 1, which directs the control session to post them: [control action 7456994684](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/782#issuecomment-7456994684), 2026-12-06T11:57:50Z, author `haripraghash-bot` (`MEMBER`). It carries no marker line; it is the data that point names, not a decision.

Read as evidence, not authority: the [c04-redesign plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/6221844dd0c7c8931bac5688d7076554b80ca3e4/items/651/plan-c04-redesign.md) revision 3, approved by [#651 approval 7439242037](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7439242037), whose point 3 passes check 7439223817's P2-3 to the verdict session: report the measured `stop_length_seconds` of the counted repeats, not only the declared 15 s. This plan carries P2-3 (sections 4.3 and 4.5) because hard safety rule 11 requires it independently. Control actions on #651 ([7453271794](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7453271794) with correction 7453429050, the rehearsal and dispatch; [7448843773](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7448843773), the mutation campaign; [7454432330](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7454432330) and [7455398209](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7455398209), the run's step output) carry no marker line; every value this plan uses from them was re-read from the artifacts by script, and they agree. No decision on #782 links and adopts a parent decision; decision 7456358983 cites #680 decision 7402762348 as a precedent for the route, not as an adoption. So no parent decision changes this plan except through the body (docs/agents/factory.md "Item lifecycle" step 3).

Predecessors: all eight pull requests the body names are merged (read 2026-12-06 through `gh api repos/.../pulls/<n>`: `merged` true for #748, #758, #768, #754, #763, #766, #770 and #769). The run head `d6cecec5e7b76fbfb7d982d499d22a9d1f5605e8` is the merge commit of #770. `git diff --stat d6cecec5e7b76fbfb7d982d499d22a9d1f5605e8 3e91b3b7e5d3b97c902f7c45accc42a7b16334f7` lists no file under `scenarios/`, `src/`, `charts/` or `infra/`, so those paths are as the run used them; `scenarios/C04/expected.yaml` and `scenario.yaml` have the same SHA-256 at both commits (section 4.1).

Precedent: the C06 verdict, `items/680/plan-c06-verdict.md` revision 3 at `cba0603b120078ae4b4f40eeafeced8989000057`, implemented by pull request #681. This plan follows its shape: a generator with a self-test, a receipt, the results JSON and report, and one README row.

Design authority on `main` at the base commit: `scenarios/C04/expected.yaml`, `scenarios/C04/scenario.yaml`; docs/blueprint.md ADR-022 "Amendment 1" (line 806) and section 12 rows at lines 1230, 1323 (K08) and 1338; docs/agents/factory.md "Evidence pack"; docs/operations/verifier-contract.md (the C04 consumer block, line 128); AGENTS.md GOVERNANCE "Verdict integrity" and hard safety rules 2, 3, 7, 8 and 11.

Candidate selection: #782 is a child of the #597 split, entry 7, with no plan comment, so `plan-pr` selects its one pull request. It is one coherent piece (one evidence pack), so no split.

Implementing tool: Claude Code (issue body). Planning on `claude-opus-5-5`; implementation on `claude-sonnet-5-5` (CLAUDE.md "Model bindings").

Approval route: the pull request is labelled `verdict`, so the plan is reserved to Hari (docs/agents/factory.md "Control session" "Plan approval", reserved item 3); it also changes `/results/` and `README.md`, protected paths (reserved item 2).

## 3. Scope

| Path | Change | Protected |
|---|---|---|
| `results/C04/2026-12-06.json` | new | yes, `/results/` |
| `results/C04/2026-12-06.md` | new | yes, `/results/` |
| `README.md` | line 33, the C04 row, only | yes, `/*.md` |
| `docs/operations/evidence/issue-782-c04-verdict/make_results.py` | new | no |
| `docs/operations/evidence/issue-782-c04-verdict/receipt.md` | new | no |

The date is the run's UTC creation date, 2026-12-06 (run `created_at` 2026-12-06T06:51:40Z), as the C06 report used its run's date. The generator may start from a copy of `docs/operations/evidence/issue-680-c06-verdict/make_results.py` at the base commit (1272 lines by `wc -l`), with its C06 rules, G11 and G12 removed.

Size estimate (estimate, 2026-12-06; basis: the C06 verdict files at the base commit by `wc -l`: a 1272-line generator, a 61-line receipt and a 220-line report, less the C06 partition-evidence parts, plus C04's three-member and instance-end checks): about 1000 lines for `make_results.py`, 60 for `receipt.md`, 200 for the report, 1 changed line in `README.md`. The results JSON is generator output and is not estimated. Five files. Size is reported, not enforced.

Paths that must not change: `scenarios/` (all, including `scenarios/C04/expected.yaml`), `src/`, `tests/`, `charts/`, `infra/`, `scripts/`, `.github/`, `docs/blueprint.md`, `docs/agents/`, `docs/operations/` except the new directory above, every other path under `results/` and `items/`, and every other line of `README.md`. No expected outcome, decision rule, verifier output or candidate is edited (AGENTS.md GOVERNANCE "Verdict integrity"). The implementer dispatches no workflow.

The results files are generator output, kept because the verdict step requires them (docs/agents/pull-requests.md rule 8, paragraph beginning "Some Code Review Rules flag work that only Hari can approve"). The pull request description lists those findings and leaves the merge to Hari.

## 4. External contracts

### 4.1 Inputs

The generator reads only these inputs from one directory `$IN`, each pinned by SHA-256. Each ZIP was downloaded on 2026-12-06 through `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/artifacts/<id>/zip`, and each ZIP hash equals the artifact API `digest`. Logs came from `gh api .../actions/jobs/<id>/logs`. This answers the issue's known constraint: this session read every artifact.

| File in `$IN` | Source | SHA-256 |
|---|---|---|
| `c04-C0-candidate.zip` | artifact 15977486598, `c04-C0-candidate-47620005983-1` | `af950b62e62331368308efcefed2e796c230ee1c7978e3676c6348c63a20b04b` |
| its member `candidate.json` | | `7c356c52b423873a1052bc6e1d89052f22ff2035420ccaf6586658dc533534c5` |
| `c04-C1-candidate.zip` | artifact 15981205527, `c04-C1-candidate-47620005983-1` | `a5fd9b34bc5f0abcb53b9d960da95832c6fbf9db6866772c61635ac5eb4abf9d` |
| its member `candidate.json` | | `2858ee4781d5f26660b6e3a02103dc211678da4281d4d51764942b300f20f098` |
| `c04-C0-archive.zip` | artifact 15978357033, `c04-C0-archive-47620005983-1` | `582dde23b519082b4ea91047f1388239778849cdae71371b599e9ab436d87812` |
| its member `archive-receipt.json` | | `898cc276d9aa74d09b71421e20b094ee4429f698441589678fff3f786bc2c305` |
| its member `archive-manifest.json` | | `4cea1d104abcbd227680d0dc7b6d20902fcc1edf4ffd74ff6ce662b5a5c164d2` |
| `c04-C1-archive.zip` | artifact 15981595696, `c04-C1-archive-47620005983-1` | `82a812dbaaf47ba4a4d19ec00a13b5a9da1a299289a0273ea6c0b62efc035e5f` |
| its member `archive-receipt.json` | | `fa4d469235fc228415679964ddedc3f1301bbfb870e868a22365c798fbd93555` |
| its member `archive-manifest.json` | | `776aedc752de948a487574d87bddad90cd6e5b9110094b2e297fd6546d141f52` |
| `c04-C0-pods.zip` | artifact 15977935203, `c04-C0-pods-47620005983-1` | `ced77a25a67fdb2bd2088e9af34f1d1742fdd189d29df8fbfd13e65664cad3c5` |
| `c04-C1-pods.zip` | artifact 15980493608, `c04-C1-pods-47620005983-1` | `299e301fd119284b3bc4391cad026784883872a5453ac4fcb3272bfb18551137` |
| `probe.log` | job 145988724324 (`probe`, ran C0) | `01be97f87260b521cbd2eeb06679e6fa5c169d1376abac56528e97ba1085ce1e` |
| `full-C3.log` | job 146012685303 (`full-C3`, ran C1) | `81c675ecddefbb802b99b5c959f198112307c0348e1dbff999a6c911ae73ae89` |
| `c5-summary.zip` | artifact 15960763792, `c5-summary-47582836865-1`, of mutation run 47582836865 (section 4.7) | `c89b1d52114f4ed0b5c284852ca46196859511844324a4eb82ac422ad7ceab61` |
| its member `summary.json` | | `443588b8c8de9cc07fd73863356dcdb8285c3e70e2aa499ee67bced511569251` |
| `scenarios/C04/expected.yaml` | working tree, equal to the base commit and the run head | `15ecedd227dbdb410c04164b55325026fab8b81c99ef92f1fc04a7a042801abe` |
| `scenarios/C04/scenario.yaml` | working tree, equal to the base commit and the run head | `84ad9201f16759b2d984761012c4c489089d7a5a8127060dbb76a135bfaff1f9` |

The generator holds every pinned hash as a constant and takes no hash argument. Each archive receipt's `manifest.sha256` equals its manifest member hash. Inside each pods ZIP, covered by its hash, the generator reads, for each repeat `r`: in C0, `c04-47620005983-1-c0-r<r>-consumer-subject/instance-end.json`, `.../consumer-subject.i2/instance-end.json` and `.../consumer-subject.i3/instance-end.json`; in C1, `c04-47620005983-1-c1-r<r>-consumer-subject/pause.json`; in both, `c04-47620005983-1-c<n>-r<r>-consumer-witness/collection-status.json` (`n` 0 or 1). Run artifacts expire 2027-03-06T06:51:41Z; the mutation summary expires 2027-03-05T23:30:59Z. Phase mapping: `probe` ran C0 (2026-12-06T07:11:45Z to 08:23:42Z) and `full-C3` ran C1 (08:43:46Z to 09:48:46Z); jobs `batch`, `batch-stop` and `full-C0` were skipped.

The five C1 `pause.json` members have SHA-256 `1210ecffcb64573a0ade34dac5e09491d0d7acbb3af33a5a25251249f043eeb4`, `ae3e05b9bb9f4163867715de93dc20f60adf3512210c2c184c4a9aad477e5b84`, `3baddb91919ce9002934b936354490b1801a801ea16a5c8a877eb28c2b853c11`, `8dcf63dfbaa8a996d825ad555a62ad62c5fa3c7c999bd20bbbfd60ab55333df2` and `0d0cdbc11b25895132860c83325d0d0b1e49fc5ce39f13e147ece776d190d94f` for repeats 1 to 5; each equals the `sha256` of the `consumer_pause` object of the pinned C1 manifest whose `source.name` is `c04-47620005983-1-c1-r<r>-consumer-subject/pause.json` (state `verified`; the object's `repeat` field is null), so the public copy is the archived one (G6).

If any pinned hash differs from a fresh download, the implementer stops under section 11.

### 4.2 Pinned outcomes

The generator recomputes each rule of `scenarios/C04/expected.yaml` from the candidates, exactly as written there, and requires these results (G3):

| Rule | Recomputed result |
|---|---|
| `configurations.C0.H1_restart_rebalances` | `holds` |
| `configurations.C1.H2_low_timeout_rebalances` (recorded only) | loop in repeats `[1, 2, 3, 4, 5]`; per repeat witness `{assigned 4, revoked 4, lost 0}`, `subject_1` `{assigned 2, revoked 0, lost 2}` |
| `configurations.C1.H3_no_error_during_loop` | `holds` |
| `configurations.C1.records_during_c1` (recorded only) | `processed_once` `[1306, 1313, 1313, 1314, 1317]`, `processed_again` `[9, 3, 3, 3, 3]` |
| `both.committed_never_processed` (finding) | finding: C0 `[366, 391, 381, 396, 391]`, C1 `[5, 4, 4, 3, 0]` |
| `both.processed_again` (recorded only) | C0 `[24, 28, 23, 24, 25]`, C1 `[9, 3, 3, 3, 3]` |
| `both.consumer_errors` (recorded only) | 0 for every member in all ten repeats (C0 `witness`, `subject_1`, `subject_2`, `subject_3`; C1 `witness`, `subject_1`) |
| `verdict` | `confirmed` |

Also pinned and recorded, not judged: C0 `restart_rebalance` per repeat, as `(instance, registered_to_assigned_microseconds, witness_assigned, witness_revoked, witness_lost)`: repeat 1 `(2, 33336221, 1, 1, 0)`, `(3, 46647655, 1, 1, 0)`; repeat 2 `(2, 46597068, 1, 1, 0)`, `(3, 44586642, 1, 1, 0)`; repeat 3 `(2, 41941566, 1, 1, 0)`, `(3, 45768120, 1, 1, 0)`; repeat 4 `(2, 47791474, 1, 1, 0)`, `(3, 45550628, 1, 1, 0)`; repeat 5 `(2, 46299927, 1, 1, 0)`, `(3, 44358328, 1, 1, 0)`; C0 `rebalance_events` per repeat: witness `{3, 3, 0}`, each subject instance `{0, 0, 0}`; `kill_count` 20 in every C0 repeat and null in every C1 repeat.

Evaluation. A repeat is counted when its candidate repeat `status` and `consumer.status` are both `complete_valid` (`assessment_rules.counted_repeats`). "All 5 repeats" means exactly repeats 1 to 5. For each hypothesis: `holds` when its `holds_when` is true; else `contradicted` when its `contradicted_when` is true; else its `otherwise` value.
- H1 (C0) holds when all 5 are counted and in each, every `restart_rebalance` entry has `registered_to_assigned_microseconds` not null and `witness_assigned + witness_revoked + witness_lost >= 1`. Contradicted when in at least one counted repeat an entry has `registered_to_assigned_microseconds` not null and the three witness counts each 0. Otherwise `inconclusive`.
- A C1 repeat shows a rebalance loop when it is counted and the witness's `rebalance_events.revoked + rebalance_events.lost >= 2` (H2).
- H3 (C1) holds when at least one counted repeat shows a loop and in every such repeat `member_consumer_errors` is 0 for every member. Contradicted when in at least one counted repeat that shows a loop some member's `member_consumer_errors` is at least 1. Otherwise `not_tested`.
- `committed_never_processed` is a finding when at least one counted repeat of either configuration has `consumer.counts.committed_never_processed >= 1`.
- The verdict is `no_verdict` when fewer than 5 C1 repeats are counted; else `confirmed` when H3 holds, `contradicted` when H3 is contradicted, and `untestable` when H3 is `not_tested`.

G3 checks these preconditions first, in this order, before it compares any rule:
1. In every repeat, `consumer.offset_read.outcome` is `success` with 32 `offsets` entries, each with `offset >= 0` and `error_code` 0; `kill_count` is 20 in every C0 repeat and null in every C1 repeat; every C0 repeat has exactly 2 `restart_rebalance` entries, with `instance` 2 and 3 in that order, and the `member_consumer_errors` and `rebalance_events` keys are exactly `witness`, `subject_1`, `subject_2`, `subject_3` in C0 and `witness`, `subject_1` in C1; no C1 repeat has `restart_rebalance`.
2. In every repeat, `processed_once + processed_again + committed_never_processed` equals the repeat's producer `counts.ok`, which is 1320, and `processed_again_extra_rows >= processed_again`.
3. In every C0 repeat, each of the three `instance-end.json` files has `dialect` `c04_instance_end`, `instance` 1, 2 and 3 for the files of `consumer-subject`, `.i2` and `.i3` respectively, `end_confirmed` true, `phase` `Failed` and `terminated.exit_code` 137.
4. In every C1 repeat, `pause.json` has `dialect` `c04_pause`, `outcome` `complete`, exactly two `pauses` with `index` 1 and 2, each with `stop_exit_code` 0, exactly one `cont_attempts` entry with `exit_code` 0, and `10.0 <= stop_length_seconds <= 20.0` (the policy bounds of decision 7438691182 point 6); its `start_line_returned_at` plus 60 s and plus 150 s equal the two `scheduled_at` values to the millisecond.

The measured stop lengths, pinned (G3, recorded): repeat 1 `15.966, 14.972`; repeat 2 `14.743, 14.715`; repeat 3 `14.825, 14.729`; repeat 4 `14.797, 14.989`; repeat 5 `14.899, 14.654`; range `14.654 to 15.966` s.

### 4.3 Archive receipts and witness logs (G5)

Both archive receipts report `archive_complete` false. Read by script on 2026-12-06:
- C0 `gaps`, exactly 8, in this order: code `monitoring_incomplete`, boundary `job collection failed`, units `c04-47620005983-1-c0-r<r>-consumer-witness` for r = 1, 2, 4, 5; then the same four units with boundary `job collection incomplete`; each `object_name` null.
- C1 `gaps`, exactly 10: the same pattern for r = 1 to 5.
- Every object of both manifests is `verified`, except 15 C0 objects of kind `native_monitoring_index` with `state` `missing`, `required` false and `gap_code` `configured_self_kill`, the expected absence for a self-killed subject (docs/operations/archive-smoke.md line 113). Manifest `totals`: C0 `expected_objects` 251 and `verified_objects` 251; C1 221 and 221.
- Each gap's unit has a `collection-status.json` in the pods artifact with exactly the keys `complete`, `smoke_marker_valid` and `gaps`: `complete` false, `smoke_marker_valid` false, and one gap with exactly the keys `kind` `truncated_log`, `pod` (the witness pod's name), `container` `enrichment-consumer` and `status` 125. The C0 repeat 3 witness has `complete` true, `smoke_marker_valid` false and `gaps` `[]`. Each truncated witness log member is 1048576 bytes. The consumer Job collector reads each container log with `--limit-bytes=1048577` and a maximum of 1048576 bytes (`infra/scripts/lifecycle/lifecycle.sh` lines 18 and 354), records `truncated_log` with status 125 (line 358) and writes `collection-status.json` (line 367), so the witness logs stop at its 1 MiB per-log cap. The `max_container_log_bytes` of 4194304 (`charts/parchwell/values.yaml` line 237) is read by `infra/scripts/phase/probe_v2.py` line 481, which did not write these files.

What this means, as the report states it: every expected evidence object, including every consumer record, registration, completion, verifier result and C1 pause record, was archived and verified; the gaps are 9 witness pod logs cut at 1048576 bytes. The verifier computes the counts, consumer errors and rebalance events from the consumer records, the producer ledger and its own read of the topic, not from pod logs (`ConsumerJudgement.cs` lines 122 to 133 and 299 to 326), so the counts and the verdict do not depend on the cut logs; pod logs are diagnostics (docs/agents/factory.md "Evidence pack", "Retention" paragraph). Hari decided that the pack publishes with these receipts, quoted verbatim, with that cause (decision 7456358983 point 2).

### 4.4 `committed_never_processed`: partitions concerned (decision 7456358983 point 1)

`expected.yaml` `configurations.both.committed_never_processed.text` says the finding "is reported on its own line, with the partitions concerned". The candidate gives counts only. The verifier's `result.json` holds each partition's window but not which offsets were never processed (`src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs` lines 117 and 122 to 133: `committed_never_processed` is computed from the consumer records and only its total is written). Naming the partitions needs the consumer record objects of the private archive, which no agent session can read (hard safety rule 3).

Route, as decided: Hari downloads the 78 objects of [comment 7456397026](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/782#issuecomment-7456397026) by hand (every consumer record, registration and completion and the verifier `result.json` of C0 repeats 1 to 5 and C1 repeats 1 to 4; 6124055 bytes; each name, byte count and SHA-256 copied by script from the pinned manifests). The control session verifies each SHA-256 against the pinned manifest and posts, per repeat, the partitions with at least one never-processed offset and the count on each. A revision of this plan then pins those rows as constants, with a check (G11) against the pinned manifests and the candidate counts: per repeat, the sum of the per-partition counts equals the candidate's `committed_never_processed`, and each partition is one of the 32 in the repeat's `offset_read`. That revision also pins the rows' rendering in section 4.5 `partitions_concerned.rows` and section 4.6 item 5.

Done: Hari downloaded the 78 objects, the control session checked each SHA-256 against the list (`sha256sum -c`, 78 `OK`) and posted the rows in control action 7456994684. Its method, as posted: for each repeat, the window `[start, end)` of each partition from `partitions` in the verifier `result.json`, minus the distinct offsets of `processed` rows in all consumer records of that repeat. Labelled inference, as posted: the method assumes every window offset is a delivered, consumed record, which the verifier checks and the control session could not (the consumed records and the ledger are not among the 78 objects). Support: in each of the nine repeats the row total equals the candidate's `committed_never_processed`. No session of this plan read the objects; the rows are pinned as posted, as #680 pinned its rows.

Pinned rows (`partition: count` of never-processed offsets; every other partition of the repeat has none; C1 repeat 5 has no row because its count is 0):

| Configuration | Repeat | Total | Rows |
|---|---|---|---|
| C0 | 1 | 366 | 0: 25, 1: 25, 2: 20, 3: 30, 4: 25, 5: 20, 6: 20, 8: 21, 9: 15, 10: 20, 12: 15, 13: 15, 14: 15, 15: 20, 16: 5, 19: 10, 20: 15, 22: 15, 23: 5, 24: 15, 28: 10, 31: 5 |
| C0 | 2 | 391 | 0: 30, 1: 25, 2: 20, 3: 30, 5: 20, 6: 20, 8: 21, 9: 15, 10: 20, 12: 20, 13: 15, 14: 15, 15: 25, 16: 10, 19: 10, 20: 15, 21: 10, 22: 5, 23: 20, 24: 15, 27: 15, 28: 10, 31: 5 |
| C0 | 3 | 381 | 0: 25, 1: 25, 2: 20, 3: 30, 5: 20, 6: 20, 8: 21, 9: 15, 10: 20, 12: 20, 13: 15, 14: 15, 15: 25, 16: 10, 19: 10, 20: 15, 21: 5, 22: 5, 23: 20, 24: 15, 27: 15, 28: 10, 31: 5 |
| C0 | 4 | 396 | 0: 30, 1: 25, 2: 25, 3: 30, 5: 20, 6: 20, 8: 21, 9: 15, 10: 20, 12: 20, 13: 15, 14: 15, 15: 25, 16: 10, 19: 10, 20: 15, 21: 10, 22: 5, 23: 20, 24: 15, 27: 15, 28: 10, 31: 5 |
| C0 | 5 | 391 | 0: 30, 1: 25, 2: 20, 3: 30, 5: 20, 6: 20, 8: 21, 9: 15, 10: 20, 12: 20, 13: 15, 14: 15, 15: 25, 16: 10, 19: 10, 20: 15, 21: 10, 22: 5, 23: 20, 24: 15, 27: 15, 28: 10, 31: 5 |
| C1 | 1 | 5 | 12: 5 |
| C1 | 2 | 4 | 12: 4 |
| C1 | 3 | 4 | 12: 4 |
| C1 | 4 | 3 | 12: 3 |

G11 checks, in this order (R13):
1. For each of C0 repeats 1 to 5 and C1 repeats 1 to 5, the sum of the repeat's row counts (0 for a repeat with no row) equals the candidate's `consumer.counts.committed_never_processed` of that repeat.
2. In each repeat, the partitions are distinct, in ascending order, each an integer from 0 to 31 and one of the `partition` values of the repeat's `consumer.offset_read.offsets`, and each count is at least 1.
3. Each count is at most the repeat's total.

The rows come from the private archive and only Hari and the control session read them; G11 cannot show that a partition is right, only that the rows agree with the candidate's counts. The report says so (section 4.6 item 5).

### 4.5 `results/C04/2026-12-06.json`

Written as `json.dumps(document, indent=2, ensure_ascii=True) + "\n"`. Top-level keys exactly `publication` and `candidates`, in that order; `candidates` has exactly `C0` and `C1`, each JSON-equal to its pinned `candidate.json` member. `publication` has exactly these keys, in this order; `<...>` marks a value copied from the named input.

```
item: "C04"
workload: "synthetic"
run: {workflow_run_id: 47620005983, attempt: 1, event: "workflow_dispatch", ref: "main",
      head_sha: "d6cecec5e7b76fbfb7d982d499d22a9d1f5605e8", created_at: "2026-12-06T06:51:40Z",
      conclusion: "success", run_id: "c04-47620005983-1"}
expected_outcome: {path: "scenarios/C04/expected.yaml", sha256: "15ecedd227dbdb410c04164b55325026fab8b81c99ef92f1fc04a7a042801abe"}
scenario_definition: {path: "scenarios/C04/scenario.yaml", sha256: "84ad9201f16759b2d984761012c4c489089d7a5a8127060dbb76a135bfaff1f9"}
proposed_verdict: "confirmed"
rule: "scenarios/C04/expected.yaml verdict.confirmed_when: H3 holds."
crash_point: <expected.yaml assessment_rules.crash_point, verbatim, whitespace folded as YAML folds it>
low_timeout: <expected.yaml assessment_rules.low_timeout, folded likewise>
hypotheses:
  H1_restart_rebalances: {configuration: "C0", result: "holds"}
  H3_no_error_during_loop: {configuration: "C1", result: "holds", loop_repeats: [1, 2, 3, 4, 5]}
H2_low_timeout_rebalances: {mode: "recorded_only", separate_line: true, loop_threshold: "witness revoked + lost >= 2",
                            C1: <per repeat {repeat, loop, witness: {assigned, revoked, lost}, subject_1: {assigned, revoked, lost}}>}
restart_rebalance: {mode: "recorded_only", separate_line: true, C0: <per repeat {repeat, entries: the candidate's restart_rebalance}>}
rebalance_events: {C0: <per repeat, the candidate's rebalance_events>, C1: <same>}
records_during_c1: {mode: "recorded_only", separate_line: true, processed_once: [1306, 1313, 1313, 1314, 1317], processed_again: [9, 3, 3, 3, 3]}
committed_never_processed: {finding: true, separate_line: true, C0: [366, 391, 381, 396, 391], C1: [5, 4, 4, 3, 0],
                            partitions_concerned: {decision: "https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/782#issuecomment-7456358983",
                                                   download_list: "https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/782#issuecomment-7456397026",
                                                   rows_comment: "https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/782#issuecomment-7456994684",
                                                   extracted_by: "Hari, by hand, from the private run-evidence archive",
                                                   verified_by: "the control session, SHA-256 against archive-manifest.json",
                                                   reread_by_implementer: false,
                                                   method: "window [start, end) of each partition from the verifier result.json, minus the distinct offsets of processed rows in all consumer records of the repeat",
                                                   inference: "assumes every window offset is a delivered, consumed record; supported by each repeat total equalling the candidate count",
                                                   rows: <section 4.4 table: per configuration, per repeat with a row, {repeat, total, partitions: [{partition, never_processed}]}, partitions ascending>}}
processed_again: {mode: "recorded_only", C0: [24, 28, 23, 24, 25], C1: [9, 3, 3, 3, 3]}
consumer_errors: {mode: "recorded_only", C0: <per repeat {repeat, witness, subject_1, subject_2, subject_3}>, C1: <per repeat {repeat, witness, subject_1}>}
pauses: {declared: {after_start_line_ms: [60000, 150000], duration_ms: 15000}, bounds_seconds: [10.0, 20.0],
         C1: <per repeat {repeat, start_line_returned_at, pauses: [{index, scheduled_at, stop_sent_at, stop_length_seconds, stop_exit_code, cont_exit_code}]}>,
         range_seconds: [14.654, 15.966], archived: true}
instance_ends: {C0: <per repeat, per instance {instance, phase, exit_code, end_confirmed_at, finished_at}>}
archives: {C0: {archive_complete: false, gaps: <receipt gaps, verbatim>, expected_objects: 251, verified_objects: 251, configured_self_kill_absences: 15,
                manifest_sha256: "4cea1d104abcbd227680d0dc7b6d20902fcc1edf4ffd74ff6ce662b5a5c164d2"},
           C1: {archive_complete: false, gaps: <receipt gaps, verbatim>, expected_objects: 221, verified_objects: 221, configured_self_kill_absences: 0,
                manifest_sha256: "776aedc752de948a487574d87bddad90cd6e5b9110094b2e297fd6546d141f52"},
           truncated_witness_logs: <per configuration, the repeats whose witness collection-status has a truncated_log gap: C0 [1, 2, 4, 5], C1 [1, 2, 3, 4, 5]>,
           truncated_log_bytes: 1048576}
producer_counts: <per configuration, per repeat {repeat, ok, loss, phantom, reported_failure, duplicate, reorder}>
broker_connection_counts: <per configuration, per repeat: {repeat, role, maximum, first_post_drain, lower_bound} from broker_count>
environment: {namespace_sku: "Premium", processing_units: 1, region: "uksouth",
              node_size: "Standard_D4ds_v5", node_size_source: "inferred from infra/cluster/aks.tf lines 35, 44 and 51 at the base commit; not captured by the run"}
versions: <C0 candidate versions object; G2 requires the C1 object to be equal>
mutation_acceptance: {workflow_run_id: 47582836865, commit: "8ecbbe26c0b180d97ed6a1fe54a58bb672a35788", measurement_complete: true, break_passed: true,
                      summary_sha256: "443588b8c8de9cc07fd73863356dcdb8285c3e70e2aa499ee67bced511569251",
                      relevance_check: {base: "8ecbbe26c0b180d97ed6a1fe54a58bb672a35788", head: "d6cecec5e7b76fbfb7d982d499d22a9d1f5605e8", status: "not_applicable"}}
inputs: <one object per pinned input: name, source, sha256>
```

Absent never becomes zero: no key holds 0 or an empty list for an unavailable measurement. Counts of 0 are the candidate's own values.

### 4.6 `results/C04/2026-12-06.md`

ASCII only. A time is `microseconds / 1e6` with Python `'.3f'`, in seconds; a range is `<min> to <max>`. Here: C0 restart registered-to-assigned `33.336 to 47.791`; C1 measured stop `14.654 to 15.966`.

Title line, exactly:

`# C04: a consumer at session.timeout.ms 6000 whose process was stopped twice lost its partitions twice and the other member's partitions were revoked 4 times, with no consumer error in five repeats; each restart of a crashing consumer caused a rebalance`

Then this three-sentence summary, exactly, with ranges rendered:

> In run 47620005983 on Event Hubs Premium, five repeats tested each of two settings with a synthetic load: a consumer that killed itself after 20 messages and was started again twice as a new Job (C0), and a consumer at `session.timeout.ms` 6000 whose process the workflow stopped twice, for {C1 stop} s as measured, beside a second member at the baseline 30000 (C1). Each restart was followed by a rebalance the other member saw, and in C1 the stopped consumer lost its partitions twice and the other member's partitions were revoked 4 times in every repeat, with no consumer error recorded by any member, so the proposed verdict is `confirmed` for the guide's statement that constant rebalancing raises no error. The rebalances in C1 were induced by stopping the process, so the run does not show that a low session timeout alone causes a self-sustaining loop; separately, messages were marked done without being processed in 9 of the 10 repeats, which does not change the verdict.

Then the line ``Proposed verdict: `confirmed`.``

Then `## In plain words`, before any section that uses a verifier term. Paragraphs, exactly:

1. `**What was tested.** Microsoft's troubleshooting guide says consumers that get no records and constantly rebalance raise no exception or error, and that a \`session.timeout.ms\` below 30000 could cause time-outs, then rebalances, then more time-outs. Two consumers share a group: the subject and the witness. In the first setting (C0) the subject kills itself after its 20th message, and the workflow starts it again as a new Job with the same name, twice, so three subject instances run in turn. In the second (C1) the subject runs \`session.timeout.ms\` 6000 and the witness the baseline 30000; the workflow stops the subject's process 60 s and 150 s after the start, for about 15 s each time, which is longer than the subject's session timeout and shorter than the witness's. "Marked done" means the group's committed offset for a partition has moved past a message, so no member will read it again.`
2. `**What was measured.** In C0, each subject instance after the first was assigned partitions {C0 restart} s after it registered, and in that time the witness had its partitions revoked once and was assigned partitions once, in every restart of every repeat. In C1 the two stops lasted {C1 stop} s as measured. In every repeat the subject lost its partitions twice and was assigned partitions twice, and the witness was assigned partitions 4 times and had them revoked 4 times, within 420 s of the first member joining. No member recorded a consumer error in any repeat. Each repeat sent 1320 synthetic messages over 330 s.`
3. `**Messages marked done without being processed.** In C0, 366 to 396 messages per repeat were marked done without being processed, 1925 in all; in C1, 0 to 5 per repeat, 16 in all. That this follows from \`auto.offset.reset\` \`latest\` on partitions that had no committed offset when their owner ended is an inference from the client's documented reset rule, as for C01, C18 and C06; the run does not record the reset. See "Messages marked done without being processed".`
4. `**What the verdict means and does not mean.** The rebalances in C1 were induced by stopping the subject's process; the run does not show that a low session timeout alone causes a self-sustaining loop. A confirmed verdict covers the constant-rebalance half of the guidance, not the "don't get any records" half: the verdict is judged on rebalances alone, and the C1 record counts are reported separately. A process stop is not a platform or VM freeze. Kubernetes restart back-off is not tested; the restarts are new Jobs started by the workflow.`

The ranges in paragraph 3 are computed: C0 min 366, max 396, sum 1925; C1 min 0, max 5, sum 16.

Then these sections, in order:
1. `## What was tested`: the crash point and the low-timeout settings, each verbatim from `assessment_rules` with YAML folding, preceded by `Crash point (from the expected outcome):` and `Low timeout (from the expected outcome):`; then exactly: "The workload is synthetic: 4 messages per second for 330 s with a 100 ms processing delay, longer and faster than C01's 150 s at 200 ms, so that every partition receives messages after the last restart." and "The witness runs the baseline session.timeout.ms 30000, not 6000. The verifier held every member to its registered effective settings: the subject to the configuration's settings and the witness to the baseline (`src/Parchwell.Verifier/Common/Consumer/ScenarioConsumerVerificationPlanSource.cs` lines 32 to 35; `src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs` lines 143 to 151), and a difference makes a repeat invalid; every repeat is valid." and "The declared stop is 15 s; the measured stops were {C1 stop} s, from the workflow's pause record of each repeat."
2. `## What Microsoft and librdkafka say`, exactly these five items:
   - `- Microsoft's [Apache Kafka troubleshooting guide for Event Hubs](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-troubleshooting-guide) (read 2026-12-06), "No records received": "You might see consumers not getting any records and constantly rebalancing. In this scenario, consumers don't get any records and constantly rebalance. There's no exception or error when it happens, but the Kafka logs will show that the consumers are stuck trying to rejoin the group and assign partitions."`
   - `- The same section: "Make sure that your \`request.timeout.ms\` is at least the recommended value of 60000 and your \`session.timeout.ms\` is at least the recommended value of 30000. Having these settings too low could cause consumer time-outs, which then cause rebalances (which then cause more time-outs, which cause more rebalancing, and so on)".`
   - `- Microsoft's [Apache Kafka client configurations for Azure Event Hubs](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-configurations) (read 2026-12-06), librdkafka consumer table: \`session.timeout.ms\` recommended 30000, with a constraint from 6000 to 300000; \`heartbeat.interval.ms\` 3000, "Don't change this value".`
   - `- librdkafka v2.16.0 \`CONFIGURATION.md\` line 191 lists \`request.timeout.ms\` as a producer property (\`P\`; legend at line 212), so for a librdkafka consumer only the \`session.timeout.ms\` half of the guide's advice applies (inference from CONFIGURATION.md).`
   - `- librdkafka v2.16.0 \`CONFIGURATION.md\` line 131, \`session.timeout.ms\`: "If no hearts are received by the broker for a group member within the session timeout, the broker will remove the consumer from the group and trigger a rebalance."`
3. `## Results by repeat`: two tables. C0 (`C0, crash restarts`), columns `Repeat`, `Status`, `Instance 2 assigned after (s)`, `Witness events at restart 2`, `Instance 3 assigned after (s)`, `Witness events at restart 3`, `Witness assigned`, `Witness revoked`, `Witness lost`, `Consumer errors`, `Processed again`, `Committed, never processed`; witness events rendered `assigned/revoked/lost`, consumer errors as the sum over members (0). C1 (`C1, session.timeout.ms 6000, process stopped twice`), columns `Repeat`, `Status`, `Stop 1 (s)`, `Stop 2 (s)`, `Subject assigned`, `Subject lost`, `Witness assigned`, `Witness revoked`, `Witness lost`, `Loop`, `Consumer errors`, `Processed once`, `Processed again`, `Committed, never processed`. Then: "Assigned after is the verifier's `restart_rebalance`, from the instance's registration to its first assignment that holds a partition; the witness events are counted in that span, both ends included. The member counts are each member's partition events after its first assignment and before the first member's registration plus 420 s. A repeat shows a loop when the witness's revoked plus lost is at least 2. Stop lengths come from the workflow's pause record, timed inside the pod."
4. `## Hypotheses`, one line each, exactly:
   - `- H1, each restart of the crashing subject causes a rebalance the witness observes (C0): holds. In all five repeats both restarted instances were assigned partitions {C0 restart} s after registering, and the witness had at least one partition event in each span.`
   - `- H2, the low session timeout rebalances (C1), recorded only: every repeat shows a loop; the witness's partitions were revoked 4 times and the subject lost its partitions twice in each.`
   - `- H3, no consumer error during the loop (C1): holds. All five repeats show a loop, and no member recorded a consumer error in any of them.`
   - `- Records during C1, recorded only: processed once [1306, 1313, 1313, 1314, 1317], processed again [9, 3, 3, 3, 3]. Whether records were delivered is not part of the loop test.`
   - `- Committed, never processed, a finding on its own line: present in both settings ([366, 391, 381, 396, 391] in C0, [5, 4, 4, 3, 0] in C1). See "Messages marked done without being processed".`
5. `## Messages marked done without being processed`: the finding's text from `expected.yaml`, verbatim with YAML folding, preceded by `Expected outcome text:`; then the per-repeat counts; then exactly: "Hari extracted the consumer records, registrations, completions and verifier result of each repeat with a non-zero count from the run's private evidence archive by hand. The control session checked each file's SHA-256 against the run's published archive manifest and posted, per repeat, the partitions with at least one message marked done without being processed and the count on each; this pull request did not read the files again."; then exactly: "The control session derived the rows from each repeat's verifier windows minus the offsets of processed rows in the consumer records. That every window offset was a delivered, consumed message is inferred; it is supported by each repeat's total equalling the verifier's count, and this pull request checks only that agreement."; then the rows of section 4.4 as a table with columns `Configuration`, `Repeat`, `Total` and `Partitions (partition: messages)`, one line per repeat with a row, the last column rendered as in section 4.4; then exactly: "Inferred, not measured: a member assigned a partition with no committed offset starts where `auto.offset.reset` says (librdkafka v2.16.0 `INTRODUCTION.md` lines 1648 to 1651), here `latest` (`src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` line 185), \"the next message to be produced\" (`INTRODUCTION.md` line 1655), so messages written between the owner's end and the next member's start position are skipped. In C0 each subject instance processes only 19 messages before it kills itself (`docs/operations/verifier-contract.md` line 128: a C0 instance ends at its `kill_intent` row with `kill_count` less 1 `processed` rows); that this leaves many of its partitions with no committed offset is inferred and not measured here."
6. `## Rebalance and error counts`: per repeat and member, `rebalance_events` and `member_consumer_errors`; the sentence "In C0 the witness's three revocations and three assignments per repeat are reported and not judged; the verifier does not record which membership change each belongs to."
7. `## Producer side and broker connections`: as in the C06 report, from each repeat's `counts` and `broker_count`.
8. `## Run validity and evidence`: both candidates `complete_valid` with no reasons; per configuration the archive receipt verbatim (`archive_complete` false, its gaps), the manifest SHA-256, `expected_objects` and `verified_objects`, the C0 `configured_self_kill` absences; then exactly: "Both archive receipts report the archive as incomplete. Every expected evidence object was archived and verified, including every consumer record, registration, completion, verifier result and pause record. The gaps are the witness's pod logs in 9 of the 10 repeats (all but C0 repeat 3), which the collector cut at 1048576 bytes; the verifier computes the counts from the consumer records, the producer ledger and its own read of the topic, and the consumer errors and rebalance events from the consumer records (`src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs` lines 122 to 133 and 299 to 326), not from pod logs, so the counts and the verdict do not depend on them. The collector of consumer Job logs caps each container log at 1048576 bytes (`infra/scripts/lifecycle/lifecycle.sh` lines 18 and 354)."; then the per-repeat member paths of `instance-end.json` (C0: phase `Failed`, exit code 137, end confirmed) and `pause.json` (C1); links to the six artifacts; `Artifacts expire 2027-03-06T06:51:41Z.`
9. `## Environment and versions`: Namespace SKU Premium, 1 processing unit and region uksouth, cited by log line number (`probe.log` lines 1600, 1585 and 1594; `full-C3.log` lines 1412, 1397 and 1406), no log text quoted; node size `Standard_D4ds_v5`, inferred from `infra/cluster/aks.tf` lines 35, 44 and 51 and not captured; the `versions` object; `source_commit`; each phase's `worker_started_utc` and `judge_completed_utc`.
10. `## Mutation acceptance`: run 47582836865, commit `8ecbbe26c0b180d97ed6a1fe54a58bb672a35788`, `measurement_complete` true, `break_passed` true, the summary SHA-256, and "The mutation campaign measured commit 8ecbbe26c0b180d97ed6a1fe54a58bb672a35788, before the run head; the relevance check from that commit to the run head reports `not_applicable`, so no mutation input changed in between (docs/agents/factory.md \"Evidence pack\")."
11. `## Not tested`, exactly:
    - `- The Kubernetes restart back-off itself (first half of K-09): not tested; the restarts are new Jobs started by the workflow (docs/blueprint.md section 12, C04 row).`
    - `- A platform or VM freeze (inventory item K08): not tested; a process stop is not a platform freeze.`
    - `- Whether a low session timeout alone, with no induced stop, causes a self-sustaining loop: not tested.`
    - `- The guide's "don't get any records" half: not judged; the C1 record counts are reported separately.`
12. `## Sources`: the run and its artifacts and job logs; `scenarios/C04/scenario.yaml` and `expected.yaml` at the run head with their SHA-256; the sources of section 2 items 2 and 3; the two Microsoft pages with their read date; librdkafka v2.16.0 `CONFIGURATION.md` lines 131, 191 and 212 and `INTRODUCTION.md` lines 1648 to 1651 and 1655; this repository at the base commit: `BaselineSettingsCatalog.cs` lines 149, 151 and 185, `ScenarioConsumerVerificationPlanSource.cs` lines 32 to 35, `ConsumerJudgement.cs` lines 117, 122 to 133, 143 to 151 and 299 to 326, `infra/scripts/lifecycle/lifecycle.sh` lines 18, 354, 358 and 367, `docs/operations/archive-smoke.md` line 113, `infra/cluster/aks.tf` lines 35, 44 and 51, docs/blueprint.md lines 806, 1230, 1323 and 1338; the mutation run; the generator and receipt.

The report names no other C04 run as a result; run 47503551219 does not appear (issue requirement 5; AGENTS.md GOVERNANCE "Verdict integrity"). `text_must_state` maps as follows: crash point and low-timeout settings to "What was tested"; synthetic workload sentence to "What was tested"; restart back-off to paragraph 4 and "Not tested"; the `request.timeout.ms` inference to "What Microsoft and librdkafka say"; the witness baseline to "What was tested"; the constant-rebalance half to paragraph 4 and "Not tested"; the induced rebalances to the summary, paragraph 4 and "Not tested" (issue requirement 3); the process stop and K08 to paragraph 4 and "Not tested".

### 4.7 `README.md` line 33

Replace line 33 with the row the generator prints, exactly:

`| C04 | Rebalancing without application errors | A consumer at \`session.timeout.ms\` 6000 whose process the workflow stopped twice, for 14.654 to 15.966 s, lost its partitions twice and the other member's partitions were revoked 4 times, and no member recorded a consumer error, in all five repeats. The rebalances were induced by the stops; a self-sustaining loop from a low timeout alone was not shown, and the "no records" half of the guidance was not judged. Each of two restarts of a crashing consumer, run as new Jobs, caused a rebalance the other member saw; Kubernetes restart back-off was not tested. Separately, messages were marked done without being processed in 9 of 10 repeats (1925 in C0, 16 in C1). Synthetic workload. | confirmed | [Report](results/C04/2026-12-06.md) |`

The generator prints the row; acceptance step 2 compares it with line 33 byte for byte.

### 4.8 Mutation acceptance (prerequisite)

Evidence, read 2026-12-06: run [47582836865](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/47582836865) of `verifier-c5-mutation.yml`, on `main` at `8ecbbe26c0b180d97ed6a1fe54a58bb672a35788`, `success`, is the newest run in the workflow's runs list on `main`. Its summary artifact 15960763792 holds `summary.json` with `commit` `8ecbbe26c0b180d97ed6a1fe54a58bb672a35788`, `measurement_complete` true and `break_passed` true (hashes in section 4.1). That commit is an ancestor of the run head. From the repository root, with full history, `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base 8ecbbe26c0b180d97ed6a1fe54a58bb672a35788 --head <head> --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` printed `{"reasons": [], "status": "not_applicable"}` for `<head>` `d6cecec5e7b76fbfb7d982d499d22a9d1f5605e8` and for `3e91b3b7e5d3b97c902f7c45accc42a7b16334f7`. The generator requires the summary values (G10); the implementer requires that no newer completed run on `main` failed, and reruns both checks against the then-current `origin/main` (acceptance step 6).

## 5. Requirements

- R1. WHEN the generator starts, THEN it checks every pinned hash, and fails `G1` on any difference.
- R2. WHEN both candidates are read, THEN each has `scenario_id` `C04`, `configuration_id` and `phase` equal to its configuration, `run_id` `c04-47620005983-1`, `source_commit` `d6cecec5e7b76fbfb7d982d499d22a9d1f5605e8`, `synthetic` true, `gate` null, root `status` and `consumer.status` `complete_valid` with empty `reasons`, and exactly repeats 1 to 5, each with repeat `status` and `consumer.status` `complete_valid` and empty `reasons`; and the two `versions` objects are equal. Otherwise `G2`.
- R3. WHEN the rules of section 4.2 are recomputed, THEN each result, recorded value and precondition equals section 4.2. G3 first checks preconditions 1 to 4 of section 4.2 in order, reporting the first failure as `FAIL G3: precondition <n>`; it then compares rules in the table's row order, then `restart_rebalance`, C0 `rebalance_events`, `kill_count` and the stop lengths, in that order, as rule names `restart_rebalance`, `rebalance_events`, `kill_count` and `stop_length_seconds`, and reports the first difference as `FAIL G3: <rule> <computed>, expected <pinned>`. Otherwise the implementer stops (a finding, not a fix).
- R4. WHEN root counts are compared, THEN each root `counts` and `consumer.counts` key equals the sum over repeats. Otherwise `G4`.
- R5. WHEN the archive receipts and manifests are read, THEN each receipt has `archive_complete` false, `kind` `run_evidence_archive_receipt`, `identity` with `github_run_id` `"47620005983"`, `github_run_attempt` 1, `phase` equal to its configuration, `run_id` `c04-47620005983-1` and `source_commit` `d6cecec5e7b76fbfb7d982d499d22a9d1f5605e8`, `manifest.sha256` equal to the pinned constant of section 4.1 for its manifest member (`4cea1d104abcbd227680d0dc7b6d20902fcc1edf4ffd74ff6ce662b5a5c164d2` for C0, `776aedc752de948a487574d87bddad90cd6e5b9110094b2e297fd6546d141f52` for C1; G1 has already matched that constant to the bytes read, so G5 does not hash the in-memory manifest; check 7456536942 P2-1), and `gaps` equal to section 4.3, in order; each manifest's `gaps` equals its receipt's; every object is `verified` except the 15 C0 `native_monitoring_index` objects with `state` `missing`, `required` false and `gap_code` `configured_self_kill`; `totals` equal section 4.3; and each witness `collection-status.json` has exactly the key sets and values of section 4.3. Otherwise `G5`, and the implementer stops (a finding).
- R6. WHEN the five C1 `pause.json` members are read, THEN each member's SHA-256 equals section 4.1 and the `sha256` of the `consumer_pause` object in the C1 manifest whose `source.name` is `c04-47620005983-1-c1-r<r>-consumer-subject/pause.json`, whose `state` is `verified`. Otherwise `G6`.
- R7. WHEN run with `--check`, THEN the rendered JSON and report equal the committed files byte for byte, and the printed README row equals line 33. Otherwise `G7`.
- R8. WHEN the report and README row are rendered, THEN they contain only ASCII. Otherwise `G8`.
- R9. WHEN the report is rendered, THEN it contains verbatim the title, summary, the fixed text of `## In plain words`, the five items of `## What Microsoft and librdkafka say`, the five hypothesis lines, the fixed paragraphs of `## What was tested`, `## Messages marked done without being processed` and `## Run validity and evidence`, and the four "Not tested" lines; `## In plain words` precedes `## What was tested`; no text before `## In plain words` contains `committed_never_processed`, `restart_rebalance`, `rebalance_events`, `complete_valid`, `H1`, `H3` or `processed_again`; and the string `47503551219` appears nowhere in the report or the JSON. Otherwise `G9`.
- R10. WHEN the mutation summary is read, THEN `measurement_complete` and `break_passed` are true and `commit` is `8ecbbe26c0b180d97ed6a1fe54a58bb672a35788`. Otherwise `G10`.
- R11. The checks run in the order G1, G2, G3, G4, G5, G6, G10, then rendering, G8, G9, and G7 only with `--check`. The first failure prints `FAIL G<n>: <reason>` and exits 1. G11 runs after G10: the order is G1, G2, G3, G4, G5, G6, G10, G11, then rendering, G8, G9, and G7 only with `--check`. G12 is not used.
- R13. WHEN the section 4.4 rows are checked, THEN each G11 check of section 4.4 holds, in its order. Otherwise `G11`, and the implementer stops (a finding).
- R12. `--self-test` runs the real inputs, printing `PASS real_inputs`, then each case of section 7 on an in-memory copy (hash cases before G1, others after), printing `PASS <case>` when it fails at its expected check with the expected reason prefix, or for a case whose expected result is a pass, when no failure occurs, and exits 0 only if every case matched.

## 6. Invariants and safety rules

- No edit to an expected outcome, verdict rule, verifier output or candidate; `scenarios/C04/expected.yaml` stays as on `main` (AGENTS.md GOVERNANCE "Verdict integrity"; issue requirement 1). A recomputation that disagrees with a candidate or section 4.2 is a finding: stop under section 11.
- No dispatch by the implementer, no Azure access, no secret, tenant ID or subscription ID (hard safety rules 2, 3 and 7). Log lines are cited by number. The generator copies no job-log or pod-log text; from the pods artifact it publishes only values of `instance-end.json`, `pause.json` and `collection-status.json` named in section 4.5, and byte counts.
- No number that was not measured or computed by script (hard safety rule 11; docs/agents/pull-requests.md rule 4). The declared 15 s is always accompanied by the measured stop lengths. Every causal step the run did not measure is labelled an inference with its source (docs/agents/pull-requests.md rule 2; issue requirement 2).
- The published results show run 47620005983 only (issue requirement 5). The pull request is labelled `verdict`, touches protected paths and is merged by Hari only.

## 7. Test map

The tests are the generator's `--self-test` cases; each changes one value in memory. Standing fixture rule: when an existing test's fixture is rejected by a new check, the implementer does exactly one of (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises, or (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check; the implementation notes list each change with the check that forces it, and the cold review and Codex review check each one. This pull request adds no test outside the generator and changes no existing test, so the rule is expected not to apply.

| Req | Case | Change | Expected |
|---|---|---|---|
| R1 | `hash_c1_candidate` | one byte of the C1 `candidate.json` member | `FAIL G1` |
| R1 | `expected_yaml_edit` | one byte of `expected.yaml` | `FAIL G1` |
| R1 | `mutation_hash` | one byte of `summary.json` | `FAIL G1` |
| R1 | `pods_hash` | one byte of `c04-C1-pods.zip` | `FAIL G1` |
| R2 | `c1_repeat_status` | C1 repeat 3 `consumer.status` to `incomplete` | `FAIL G2` |
| R2 | `versions_differ` | C1 `versions.librdkafka` to `2.15.0` | `FAIL G2` |
| R2 | `gate_set` | C0 `gate` to `{}` | `FAIL G2` |
| R3 | `h1_no_witness_event` | C0 repeat 2 entry for instance 3: `witness_assigned` and `witness_revoked` to 0 | `FAIL G3: configurations.C0.H1_restart_rebalances contradicted, expected holds` |
| R3 | `h1_one_witness_event` | C0 repeat 2 entry for instance 3: `witness_assigned` to 0 (revoked stays 1) | `FAIL G3: restart_rebalance` (H1 still holds at a sum of 1) |
| R3 | `h1_null` | C0 repeat 4 entry for instance 2: `registered_to_assigned_microseconds` to null | `FAIL G3: configurations.C0.H1_restart_rebalances inconclusive, expected holds` |
| R3 | `loop_at_threshold` | C1 repeat 1 witness `rebalance_events` to `{assigned 2, revoked 2, lost 0}` | `FAIL G3: configurations.C1.H2_low_timeout_rebalances` (repeat 1 still a loop; H3 still holds) |
| R3 | `loop_below_threshold` | C1 repeat 1 witness `rebalance_events` to `{assigned 1, revoked 1, lost 0}` | `FAIL G3: configurations.C1.H2_low_timeout_rebalances` (loop repeats `[2, 3, 4, 5]`; H3 still holds) |
| R3 | `loop_by_lost` | C1 repeat 1 witness `rebalance_events` to `{assigned 4, revoked 0, lost 2}` | `FAIL G3: configurations.C1.H2_low_timeout_rebalances` (still a loop at revoked + lost = 2) |
| R3 | `no_loop_any` | every C1 repeat's witness `rebalance_events` to `{assigned 1, revoked 1, lost 0}` | `FAIL G3: configurations.C1.H2_low_timeout_rebalances` (H2 is compared first; the case also asserts that H3 recomputes to `not_tested` and the verdict to `untestable`) |
| R3 | `error_in_loop` | C1 repeat 4 `member_consumer_errors.subject_1` to 1 | `FAIL G3: configurations.C1.H3_no_error_during_loop contradicted, expected holds` |
| R3 | `error_outside_loop` | C1 repeat 4 witness `rebalance_events` to `{assigned 1, revoked 1, lost 0}` and `member_consumer_errors.witness` to 1 | `FAIL G3: configurations.C1.H2_low_timeout_rebalances` (the case also asserts that H3 still recomputes to `holds`, because repeat 4 shows no loop) |
| R3 | `error_c0` | C0 repeat 1 `member_consumer_errors.subject_2` to 1 | `FAIL G3: both.consumer_errors` (H1 and H3 still hold) |
| R3 | `c1_four_counted` | C1 repeat 5 `consumer.status` to `incomplete` after G2 (G3 only) | `FAIL G3: configurations.C1.H2_low_timeout_rebalances` (the case also asserts that the verdict recomputes to `no_verdict`) |
| R3 | `cnp_zero` | every repeat's `committed_never_processed` to 0, `processed_once` raised by the same amount | `FAIL G3: configurations.C1.records_during_c1` (the case also asserts that `both.committed_never_processed` recomputes to no finding) |
| R3 | `records_changed` | C1 repeat 2 `processed_once` to 1312 and `processed_again` to 4, `processed_again_extra_rows` to 4 | `FAIL G3: configurations.C1.records_during_c1` |
| R3 | `kill_count_c1` | C1 repeat 2 `kill_count` to 20 | `FAIL G3: precondition 1` |
| R3 | `offsets_short` | remove the last entry of C0 repeat 1 `consumer.offset_read.offsets` | `FAIL G3: precondition 1` |
| R3 | `count_sum_short` | C0 repeat 3 `processed_once` 916 to 915 | `FAIL G3: precondition 2` |
| R3 | `instance_exit` | C0 repeat 2 `.i2/instance-end.json` `terminated.exit_code` to 0 | `FAIL G3: precondition 3` |
| R3 | `instance_unconfirmed` | C0 repeat 5 `consumer-subject/instance-end.json` `end_confirmed` to false | `FAIL G3: precondition 3` |
| R3 | `pause_cont_failed` | C1 repeat 3 pause 2 `cont_attempts[0].exit_code` to 1 | `FAIL G3: precondition 4` |
| R3 | `pause_short` | C1 repeat 5 pause 2 `stop_length_seconds` to 9.999 | `FAIL G3: precondition 4` |
| R3 | `pause_at_lower` | C1 repeat 5 pause 2 `stop_length_seconds` to 10.0 | `FAIL G3: stop_length_seconds` (precondition 4 passes at 10.0) |
| R3 | `pause_long` | C1 repeat 1 pause 1 `stop_length_seconds` to 20.001 | `FAIL G3: precondition 4` |
| R3 | `pause_at_upper` | C1 repeat 1 pause 1 `stop_length_seconds` to 20.0 | `FAIL G3: stop_length_seconds` (precondition 4 passes at 20.0) |
| R3 | `pause_late` | C1 repeat 2 pause 1 `scheduled_at` one millisecond later | `FAIL G3: precondition 4` |
| R4 | `root_sum` | C0 root `consumer.counts.committed_never_processed` 1925 to 1924 | `FAIL G4` |
| R5 | `archive_complete_true` | C0 receipt `archive_complete` to true | `FAIL G5` |
| R5 | `extra_gap` | append a copy of the first C1 gap to the C1 receipt `gaps` | `FAIL G5` |
| R5 | `object_missing` | the first C1 `consumer_record` object's `state` to `missing` | `FAIL G5` |
| R5 | `witness_r3_cut` | C0 repeat 3 witness `collection-status.json` `complete` to false | `FAIL G5` |
| R5 | `receipt_phase` | C1 receipt `identity.phase` to `C0` | `FAIL G5` |
| R6 | `pause_manifest_hash` | the C1 manifest `sha256` of the repeat 4 `consumer_pause` object changed | `FAIL G6` |
| R10 | `mutation_incomplete` | summary `measurement_complete` to false | `FAIL G10` |
| R10 | `mutation_commit` | summary `commit` to `d6cecec5e7b76fbfb7d982d499d22a9d1f5605e8` | `FAIL G10` |
| R8 | `non_ascii` | an en dash in the rendered report | `FAIL G8` |
| R9 | `verifier_term_early` | `restart_rebalance` inserted in the summary | `FAIL G9` |
| R9 | `diagnosis_run_named` | the string `47503551219` appended to the report's Sources section | `FAIL G9` |
| R13 | `rows_sum_short` | C0 repeat 2 row of partition 21 from 10 to 9 | `FAIL G11` |
| R13 | `rows_c1r5_extra` | add `12: 1` to C1 repeat 5 | `FAIL G11` |
| R13 | `rows_partition_32` | C1 repeat 1 row moved from partition 12 to 32 | `FAIL G11` |
| R13 | `rows_zero_count` | add `7: 0` to C0 repeat 1 | `FAIL G11` |
| R13 | `rows_unsorted` | swap the first two rows of C0 repeat 3 | `FAIL G11` |
| R13 | `candidate_count_moved` | C1 repeat 4 `committed_never_processed` 3 to 2 and `processed_once` 1314 to 1315, checked by G11 alone after G3 and G4 are bypassed | `FAIL G11` |
| R7 | `report_edit` | one table cell of the committed report, with `--check` | `FAIL G7` |

Boundaries: H1 reads the witness sum at 0 (contradicted) and 1 (holds), and a null time (inconclusive). The loop reads revoked + lost at 1 (no loop), 2 by revocations and 2 by losses (loop). H3 reads an error inside a loop repeat (contradicted), outside every loop repeat (still holds) and in C0 (does not decide H3); no loop at all gives `not_tested` and `untestable`; four counted C1 repeats give `no_verdict`. The count precondition reads 1320 and 1319. The stop bound reads 9.999 and 10.0, and 20.0 and 20.001. The receipts read `archive_complete` false (pinned) and true.

Unreachable as first failures, stated in the receipt: H3's verdict effects in `no_loop_any`, `error_outside_loop` and `c1_four_counted` cannot be G3's first difference, because H2's row precedes H3's in the table and changes first; those cases assert the recomputed H3 and verdict values directly, so the boundaries are still exercised. `c1_four_counted` bypasses G2, which would otherwise fail first on the real check order. `candidate_count_moved` bypasses G3 and G4, which compare the counts first; it shows that G11 reads the candidate, not a copy of section 4.2. G11 check 3 cannot fail first when checks 1 and 2 pass, because counts of at least 1 that sum to the total are each at most the total; the receipt states it. `cnp_zero`'s finding boundary cannot be G3's first difference, because raising `processed_once` changes the `records_during_c1` row first; the case asserts the recomputed finding directly.

## 8. Deployment assumptions

None: the pull request deploys nothing, and all its evidence is recorded output pinned by hash. Evidence was taken from completed artifacts and logs, not from a live connection.

## 9. Acceptance

Run from the repository root, with the inputs of section 4.1 in a scratch directory `$IN` outside the repository.

1. `sha256sum` of each ZIP, member and log equals section 4.1, and each ZIP hash equals its artifact API `digest`. Evidence: the output in the receipt.
2. `python3 -I docs/operations/evidence/issue-782-c04-verdict/make_results.py --inputs "$IN"` writes the two results files and prints the README row. Evidence: exit 0.
3. The same with `--check`. Evidence: exit 0 and `PASS check`.
4. The same with `--self-test`. Evidence: `PASS real_inputs` and one `PASS <case>` per case of section 7, exit 0.
5. `python3 -m json.tool results/C04/2026-12-06.json > /dev/null`. Evidence: exit 0.
6. The mutation relevance check of section 4.8 from `8ecbbe26c0b180d97ed6a1fe54a58bb672a35788` to the run head and to `origin/main` prints `not_applicable`, and the runs list shows 47582836865 as the newest completed `verifier-c5-mutation.yml` run on `main`. Evidence: outputs in the receipt.
7. `npm run check:docs`. Evidence: no warning on a changed file, or each explained.
8. `LC_ALL=C grep -rnP '[^\x00-\x7F]' results/C04/ docs/operations/evidence/issue-782-c04-verdict/` and the same on line 33 of `README.md`. Evidence: no output.
9. `git diff --name-only origin/main...HEAD` lists exactly the five paths of section 3, and `git diff origin/main...HEAD -- README.md` changes only line 33.
10. A script re-derives the download list from the two pinned manifests (objects of kind `consumer_record`, `consumer_registration` or `consumer_completion` with `repeat` in C0 1 to 5 or C1 1 to 4, and the verifier `result.json` of those repeats, each `verified`) and compares the 78 `(SHA-256, name after the prefix)` pairs and the 6124055-byte total with comment 7456397026. Evidence: equal, recorded in the receipt with the script.
11. Cold review under AGENTS.md "Before opening a pull request" rule 8; Codex review and Codex security review requested as hard safety rule 10 allows; the pull request labelled `verdict`.

`scripts/verify-dotnet.sh` is not required: no file under `src/` or `tests/` changes (docs/agents/pull-requests.md "Verification gates", last paragraph).

## 10. Sources

- Run [47620005983](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/47620005983), its artifacts, jobs and job logs, read 2026-12-06 through the GitHub REST API; members of the pods ZIPs read by script.
- Mutation run [47582836865](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/47582836865) and the runs list of `verifier-c5-mutation.yml`, read 2026-12-06.
- Microsoft, [Apache Kafka troubleshooting guide for Event Hubs](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-troubleshooting-guide) and [Apache Kafka client configurations for Azure Event Hubs](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-configurations), each fetched with the Microsoft Learn MCP tool `microsoft_docs_fetch` on 2026-12-06 (plan rule 1). The configurations page writes the `session.timeout.ms` range with a non-ASCII dash, so the report states it in words.
- librdkafka v2.16.0 [`CONFIGURATION.md`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md) (SHA-256 `b68b3e195018f0b77f32ddf9f2dde9c71642631e963571e5e382255a5d326f89`) lines 131, 191 and 212, and [`INTRODUCTION.md`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/INTRODUCTION.md) (SHA-256 `109a00994a9c8eed91564b11af7b95251363dac6e514740563fb4f69b378de31`) lines 1648 to 1651 and 1655, each fetched with `curl` from `raw.githubusercontent.com` on 2026-12-06.
- This repository at the base commit: `scenarios/C04/expected.yaml`, `scenarios/C04/scenario.yaml`, `src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` lines 149, 151 and 185, `src/Parchwell.Verifier/Common/Consumer/ScenarioConsumerVerificationPlanSource.cs` lines 32 to 35, `src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs` lines 117, 122 to 133, 143 to 151 and 299 to 326, `infra/scripts/lifecycle/lifecycle.sh` lines 18, 354, 358 and 367, `docs/operations/archive-smoke.md` line 113, `docs/operations/verifier-contract.md` line 128, `infra/cluster/aks.tf` lines 35, 44 and 51, docs/blueprint.md lines 806, 1230, 1323 and 1338, `docs/operations/evidence/issue-680-c06-verdict/make_results.py`, `README.md` line 33.

## 11. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope; when a pinned hash differs from a fresh download; when G2 to G6, G10 or G11 fails on the real inputs (a finding under "Verdict integrity", not a fix); when a predecessor pull request of section 2 is not merged; when a `verifier-c5-mutation.yml` run on `main` newer than 47582836865 has completed without success, or the relevance check of acceptance step 6 reports anything but `not_applicable`; or when an open question below is unanswered.

## 12. Choices made under "Act or ask"

Ordinary reversible choices within authority (docs/agents/factory.md "Act or ask"); Hari may change any when he reviews the pull request.

1. Shape: the C06 verdict shape, date 2026-12-06, one pull request.
2. Times are rendered to milliseconds (`'.3f'`), as in the C06 report.
3. A `## What Microsoft and librdkafka say` section quotes the guidance the `expected.yaml` subject paraphrases; every quote was read on 2026-12-06.
4. The measured stop lengths are published beside the declared 15 s (P2-3 of check 7439223817, passed to this session by approval 7439242037 point 3).

## 13. Plan-check answers

(a) Effort that scales with a number unknown at planning time: none in this pull request. The partition rows of section 4.4 are a fixed set of 78 named objects (comment 7456397026), and the number of rows they yield is bounded by 32 partitions times 9 repeats; the work of extracting them is Hari's and the control session's, not the implementer's. The inputs are 6 artifacts, 2 logs and 1 mutation summary, fixed by section 4.1; the pods members read are 15 `instance-end.json`, 5 `pause.json` and 10 witness `collection-status.json`, fixed by the run's 10 repeats. The run needs no dispatch.

(b) The parent split row names one verdict pull request for C04. This plan is stricter: it adds the recomputation of every `expected.yaml` rule, the archive, pause and mutation checks, the plain-words order check and the self-test, as docs/agents/pull-requests.md rules 2 and 4, AGENTS.md "Verdict integrity" and the issue body's requirement 2 require. It also publishes the measured stop lengths, which no authority requires but hard safety rule 11 does.

(c) Dependencies neither on `main` nor in the pull request: the run's artifacts and logs, recorded output pinned by hash and retained until 2027-03-06T06:51:41Z; the mutation summary of run 47582836865, pinned by hash, retained until 2027-03-05T23:30:59Z; the librdkafka files, pinned by tag and hash; the Microsoft pages, not versioned, read 2026-12-06; the partition rows of section 4.4, recorded data from control action 7456994684, pinned as constants and checked by G11 against the candidate counts (check 7456536942 P2-3). No deployed container, image, chart or runtime is assumed.

(d) Routes the plan depends on, read on `main` at `3e91b3b7e5d3b97c902f7c45accc42a7b16334f7` and again at `c8eb7c3d75eb3174e3676e8c7731c9e686022700`:
- Gates of the required `.NET verification` job added after #681 merged (check 7456536942 P2-2): G4 (`dotnet-verification.yml` lines 139 to 157; `scripts/build-file-gate.py` lines 8 to 10 judge only project, solution and NuGet lock files), G3 (lines 175 to 185; `scripts/mutation-gate-inputs.py` lines 4 to 8 compare three data files in `tests/Parchwell.Verifier.Tests/Mutation/` and the Verifier test project's build list) and G2 (lines 186 to 189; `scripts/check-verifier-tests.py` lines 4 to 7 compare `tests/Parchwell.Verifier*/`). The pull request changes none of those files, so each accepts it.
- `.github/workflows/dotnet-verification.yml` lines 3 to 9 (`pull_request` with no path filter) and its required `.NET verification` job: it builds and tests code the pull request does not change. The C06 verdict pull request #681, with the same five kinds of path (two `results/` files, one `README.md` row, a generator and a receipt under `docs/operations/evidence/`), merged as `5962de2e648a33c482f1aec5a660c8530612184b`, which shows the route accepts this shape.
- `.github/workflows/docs-advisory.yml` lines 3 to 5 (`pull_request`): `npm run check:docs`, advisory; acceptance step 7 runs it first.
- The Codex review gate job of `dotnet-verification.yml` (job `Codex review gate`, line 288; `scripts/codex-review-gate.py`): passes on Codex's completed review of the head, a judgement outside this plan.
- `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` `check` (acceptance step 6): printed `not_applicable` for both heads (section 4.8).
- The generator itself runs on the pinned inputs; this session read every input it needs (section 4.1).
- Later step: Hari's approval and merge of a `verdict` pull request, a judgement and not a route. No mutation input, verifier or workflow changes, so no mutation acceptance run is required for this pull request.

## 14. Open questions for Hari

None. Revision 1's Q1 and Q2 are answered by [decision 7456358983](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/782#issuecomment-7456358983): Q1 option (a), the route of section 4.4; Q2 yes, publish with both receipts at `archive_complete` false with the cause of section 4.3, and no separate issue on the cut logs.
