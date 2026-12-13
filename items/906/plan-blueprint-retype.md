# Contract-grade plan: blueprint-retype (issue #906)

Revision 3. Base commit: `79aed4d658b73d31d92a9b83e343524646270c6c` (`main` on 2026-12-13).

This plan retypes four inventory rows in docs/blueprint.md section 12 as Hari decided on 2026-12-13: C17 (poison message and dead-letter queue) and C15 (offsets expire beyond retention) to traced, and C13 (1,000 consumer groups per namespace) and K05 (scaling events) to out of scope. It then publishes trace write-ups and `untestable` reports for C15 and C17. It is an ordered set of three pull requests, all on Hari-only paths that Hari merges: `blueprint-retype`, `trace-writeups` and `trace-verdicts`.

## Goal and authority

Authorities, in creation order:

- Issue #906 body (author `haripraghash-bot`, `MEMBER`, updated 2026-12-13T17:19:56Z): the retypes of C17, C13 and K05, each with Hari's reason; the change note at line 4 in the form used for C11 and H01; a `git grep` search, command recorded, for other text that states or implies that an item is tested, with a disposition for each hit; `results/`, expected outcomes and verdicts out of scope (the `results/` exclusion is superseded by decision 7676720628 below).
- [#906 decision 7675587769](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/906#issuecomment-7675587769) (2026-12-13T16:05:18Z) links and adopts:
  - [#905 decision 7675566288](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/905#issuecomment-7675566288), all four points: C17 to `D` with the reason of [#905 decision 7675509689](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/905#issuecomment-7675509689) ("C17 is common sense and mist be designed", also "C17 adds no value"); C13 to `X` with the reason of [#905 decision 7675451877](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/905#issuecomment-7675451877) ("C13 makes no sense as it adds no value"); K05 retyped from `T`; one pull request to docs/blueprint.md that Hari merges.
  - [#905 decision 7675581648](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/905#issuecomment-7675581648), both points: K05 to `X`, with the reason from [#794 revision 1](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7460519809): its tested half repeats rebalances that C04 and C06 already observed, and its other half needs a Deployment and an autoscaler, which ADR-017 rejects for test workloads.
- [#906 decision 7676720628](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/906#issuecomment-7676720628) (2026-12-13T17:18:12Z) links and adopts [#905 decision 7675775668](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/905#issuecomment-7675775668), points 1 to 3. It sets: C15 to `D`, not tested because of cost, traced from the Microsoft and librdkafka sources that #905 decision 7675775668 point 2 names, with the length of the Kafka offset retention period stated as undocumented; step 1, the blueprint retypes of C13, C17, K05 and C15 with the change note; step 2, trace write-ups for C15 and C17 in the form of `docs/traces/C11.md` and `docs/traces/H01.md`, a report under `results/` for each in the form of `results/C11/2026-10-27.md`, and their README.md rows, with Hari approving the step-2 text and merging it; and the Kafka FAQ quote on offset storage, which this plan verified (section "Sources").
- [#906 decision 7676739817](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/906#issuecomment-7676739817) (2026-12-13T17:19:24Z): confirms decision 7676720628 and [#905 decision 7676720444](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/905#issuecomment-7676720444); answers open question 1 of revision 2 yes: README.md lines 42 and 83 (C13 and K05) change to `Unpublished (out of scope).` in step 1.
- Not authority, read as continuation: [control action 7675590698](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/906#issuecomment-7675590698) (approval of this plan is reserved to Hari under docs/agents/factory-control.md "Plan approval"), [control action 7675600131](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/906#issuecomment-7675600131) (Hari's "keep the separate issue") and [control action 7676748123](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/906#issuecomment-7676748123) (this planning session; #905 closes once this plan carries C15).
- No thumbs-up is needed: no decision above records a run that AGENTS.md hard safety rule 8 gates, and this plan names none.
- Goal: the three pull requests below reach `main` through Hari's merges, so that the published inventory no longer lists C13, C15, C17 or K05 as tested, and C15 and C17 carry published traces and proposed verdicts.

## Scope

An ordered set of three pull requests under docs/agents/factory.md "Item lifecycle" step 3 "Split by scope". Decision 7676720628 sets two steps; this plan splits its step 2 into two pull requests, because docs/agents/factory-scenarios.md "Evidence pack" (line 18) requires a traced item's report to link its write-up "as merged on `main`". That split is open question 1.

1. `blueprint-retype`. Files allowed to change: `docs/blueprint.md` lines 4, 315, 646, 648, 650, 729 and 736; `README.md` lines 42 and 83.
2. `trace-writeups`. Starts after `blueprint-retype` has merged. Files allowed to change: new `docs/traces/C15.md`, new `docs/traces/C17.md`, and `docs/blueprint.md` line 315.
3. `trace-verdicts`. Starts after `trace-writeups` has merged. Carries the label `verdict`. Files allowed to change: new `results/C15/<utc-date>.md`, new `results/C17/<utc-date>.md`, and `README.md` lines 44 and 46.

Paths that must not change in any of the three: every path not listed for that pull request, including every other file under `results/`, `scenarios/`, every `expected.yaml`, `docs/research/`, `docs/adr/`, `src/`, `tests/`, `scripts/`, `infra/`, `.github/`, AGENTS.md and CLAUDE.md.

## External contracts

The published text below is contract wording. The implementer copies it byte for byte. Each `old` line is the line on `main` at the base commit; each `new` line replaces it. Two placeholders occur, and the implementer fills them as stated: `<utc-date>` is the UTC date on which the report is written, as `YYYY-MM-DD` (docs/agents/factory-scenarios.md line 18); `<C15 write-up commit>` and `<C17 write-up commit>` are the full 40-character SHAs printed by `git log -1 --format=%H origin/main -- docs/traces/C15.md` and `-- docs/traces/C17.md` after `trace-writeups` has merged.

### Pull request 1: blueprint-retype

C1. Line 4, change note. Within line 4, replace exactly

```
C11 to D ([PR #218](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/218)), and H01 to D with K09's reason corrected ([#224](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/224)).
```

with

```
C11 to D ([PR #218](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/218)), H01 to D with K09's reason corrected ([#224](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/224)), and C17 to D, C15 to D, C13 to X and K05 to X ([#906](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/906)).
```

The rest of line 4 is unchanged.

C2. C13 row (line 646). Old:

```
| C13 | 1,000 Kafka consumer groups per namespace | S3 | T | S |
```

New:

```
| C13 | 1,000 Kafka consumer groups per namespace | S3 | X: adds no value ([#905 decision 7675451877](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/905#issuecomment-7675451877)) | - |
```

C8. C15 row (line 648). Old:

```
| C15 | Offsets expire beyond retention; librdkafka `auto.offset.reset` default `largest` skips silently | S1, S6 | T | M |
```

New:

```
| C15 | Offsets expire beyond retention; librdkafka `auto.offset.reset` default `largest` skips silently | S1, S6 | D: not tested because of cost ([#905 decision 7675775668](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/905#issuecomment-7675775668)) | M |
```

C3. C17 row (line 650). Old:

```
| C17 | Poison message and DLQ (FM-05) | design | T | M |
```

New:

```
| C17 | Poison message and DLQ (FM-05) | design | D: common sense that the design must include; a test adds no value ([#905 decision 7675509689](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/905#issuecomment-7675509689)) | M |
```

C4. K05 row (line 729). Old:

```
| K05 | Scaling events: replicas above the partition count, CPU-based HPA flapping, rebalance per scale event | K-20, K-21 | T | M |
```

New:

```
| K05 | Scaling events: replicas above the partition count, CPU-based HPA flapping, rebalance per scale event | K-20, K-21 | X: a rebalance per scale event repeats the rebalances that C04 and C06 observed, and scaling needs a scalable workload resource such as a Deployment with an autoscaler, while ADR-017 runs the workers as Jobs ([#905 decision 7675581648](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/905#issuecomment-7675581648)) | - |
```

C5. K05 note (line 736). Old:

```
**K05 note** ([#794 decision 7461393530](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461393530), point 2). K05 is not part of the batch of C02, C07 and C14. Its form is decided after that batch. Its row above is unchanged.
```

New:

```
**K05 note** ([#794 decision 7461393530](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461393530), point 2). K05 is not part of the batch of C02, C07 and C14. Its form was decided after that batch: out of scope, with the reason in its row above ([#905 decision 7675581648](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/905#issuecomment-7675581648)).
```

C7. FM-05 inventory line (line 315). Section 5 states "Each entry links to the inventory items that test it." (line 275). Old:

```
- Inventory: C17.
```

New:

```
- Inventory: none. C17 traces this failure mode from design.
```

C6. README rows (decision 7676739817 point 2). Line 42, old:

```
| C13 | Consumer group quota | Unpublished. | - | [Inventory](docs/blueprint.md#frozen-inventory) |
```

new:

```
| C13 | Consumer group quota | Unpublished (out of scope). | - | [Inventory](docs/blueprint.md#frozen-inventory) |
```

Line 83, old:

```
| K05 | Scaling and group rebalances | Unpublished. | - | [Inventory](docs/blueprint.md#inventory-amendment-1-approved-by-hari-2026-10-12) |
```

new:

```
| K05 | Scaling and group rebalances | Unpublished (out of scope). | - | [Inventory](docs/blueprint.md#inventory-amendment-1-approved-by-hari-2026-10-12) |
```

### Pull request 2: trace-writeups

C9. FM-05 inventory line (line 315), after C7 has merged. Old:

```
- Inventory: none. C17 traces this failure mode from design.
```

New:

```
- Inventory: none. C17 traces this failure mode from design ([write-up](traces/C17.md)).
```

C10. New file `docs/traces/C15.md`, exactly:

````
# C15: offsets expire beyond retention

Microsoft states that Event Hubs removes a Kafka consumer group's committed offset once it ages past an offset retention period, and lists expired offsets as a cause of an unexpected offset reset. This repository does not test it, because of cost. The main finding is that none of the Microsoft pages cited here gives the length of that period, so the wait a test would need is unknown.

Sources were read on 2026-12-13. Line numbers refer to the linked commit or tag. "Inference" marks a statement that no cited source makes.

## Claim

The [Event Hubs monitoring data reference](https://github.com/MicrosoftDocs/azure-docs/blob/346d27fe1d90ac889523b7054b4505f5f7e6f8ad/articles/event-hubs/monitor-event-hubs-reference.md) (`ms.date` 07/14/2025) says of Kafka consumer lag at line 245: "After a group's committed offset ages past the offset retention period, its entry is eventually removed and it stops being reported."

The [Apache Kafka client configurations page](https://github.com/MicrosoftDocs/azure-docs/blob/346d27fe1d90ac889523b7054b4505f5f7e6f8ad/articles/event-hubs/apache-kafka-configurations.md) (`ms.date` 12/17/2025) lists, in its troubleshooting table at line 141, the issue "Unexpected offset reset" with the likely cause "Consumer offsets expired beyond Event Hubs retention period".

The [librdkafka configuration reference](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md) at line 206 gives `auto.offset.reset` the default `largest` and describes it as the "Action to take when there is no initial offset in offset store or the desired offset is out of range". With `largest` or `latest` it will "automatically reset the offset to the largest offset"; with `error` it will "trigger an error (ERR__AUTO_OFFSET_RESET)".

## Where offsets and events are kept

The [Event Hubs for Apache Kafka FAQ](https://github.com/MicrosoftDocs/azure-docs/blob/346d27fe1d90ac889523b7054b4505f5f7e6f8ad/articles/event-hubs/apache-kafka-frequently-asked-questions.yml) (`ms.date` 03/06/2025) says at line 36: "For a unique pair of `group.id` and `topic-partition`, we store an offset in Azure Storage (3x replication)."

The [Event Hubs features page](https://github.com/MicrosoftDocs/azure-docs/blob/346d27fe1d90ac889523b7054b4505f5f7e6f8ad/articles/event-hubs/event-hubs-features.md) (`ms.date` 01/12/2026), section "Event retention" (lines 147 to 161), gives a default event retention of 1 hour for each tier in its table and a maximum of 90 days on Premium (line 154). It says "Events become unavailable exactly when the retention period expires" (line 161).

None of the five sources above gives the length of the offset retention period. The configurations page names the "Event Hubs retention period" and the monitoring reference names "the offset retention period"; neither says whether the two are the same period. Inference: a test would have to leave a consumer group without commits for longer than a period that no cited source states.

## Why it is traced, not tested

The reason in [docs/blueprint.md](../blueprint.md) section 12 is: "not tested because of cost". It follows [#905 decision 7675775668](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/905#issuecomment-7675775668), adopted on [#906](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/906) by [decision 7676720628](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/906#issuecomment-7676720628).

A related case is tested under C01. A consumer in a new group was killed before its first commit, and messages were marked done without being processed. The [C01 result](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/79aed4d658b73d31d92a9b83e343524646270c6c/results/C01/2026-11-23.md) infers from the librdkafka documentation that the member that took over found no committed offset and started at the end of each partition under `auto.offset.reset` `latest` (line 11). Section 12 "Folded into existing items" records that this case is tested under C01 ([docs/blueprint.md](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/79aed4d658b73d31d92a9b83e343524646270c6c/docs/blueprint.md) line 753). Inference: a group whose offsets have expired is in the same state, with no committed offset; C01 does not show that Event Hubs removes offsets.

## Trace

- Design: [ADR-005](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/79aed4d658b73d31d92a9b83e343524646270c6c/docs/adr/ADR-005.md) commits offsets automatically and stores each offset only after processing (lines 11 and 13). [ADR-013](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/79aed4d658b73d31d92a9b83e343524646270c6c/docs/adr/ADR-013.md) sets the verifier's `auto.offset.reset` to `error`, "so a start line that is no longer in the partition fails the run instead of being skipped", and tags that setting with C15 (line 23).
- .NET code: the enrichment consumer sets `auto.offset.reset` to `latest`, "the native alias for the pinned largest reset default", and the verifier sets it to `error` ([BaselineSettingsCatalog.cs](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/79aed4d658b73d31d92a9b83e343524646270c6c/src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs) lines 185 and 197).
- Terraform: `document-events` keeps events for 7 days ([docs/blueprint.md](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/79aed4d658b73d31d92a9b83e343524646270c6c/docs/blueprint.md) line 134; [eventhubs.tf](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/79aed4d658b73d31d92a9b83e343524646270c6c/infra/ephemeral/eventhubs.tf) line 15, `message_retention = 7`). Inference: there is no Terraform setting for the offset retention period, because no cited source names one.
- Security: none. The item changes no identity, network or credential setting.
- Symptom: Inference from the claim: once a group's committed offset for a partition has been removed, a consumer of that group finds no offset for it, and with `largest` or `latest` starts at the end of the partition. Events that are still retained but not yet processed are skipped, and no error is raised (librdkafka line 206).
- Detection: with `error`, librdkafka triggers `ERR__AUTO_OFFSET_RESET`, which the application receives when it consumes messages (librdkafka line 206). With `latest`, no error is raised. Inference: a group that stops being reported in Kafka consumer lag after a period without commits may have lost its offsets (monitoring reference line 245).
- Runbook: the configurations page gives the remedy "Ensure `auto.offset.reset` is configured appropriately; increase retention or process data before offsets expire" (line 141). Inference: a consumer that must not skip events can set `error` and choose its position after the error.
````

C11. New file `docs/traces/C17.md`, exactly:

````
# C17: poison message and dead-letter queue

This repository's design answers a poison message, an event the consumer cannot process, with bounded retries and then a write to a dead-letter queue (DLQ), a separate topic that holds such events, with the original headers. This repository does not test it, because handling it is common sense that the design must include, so a test adds no value. The main finding is that the design provisions the DLQ topic and the consumer's permission to send to it, but no consumer code in this repository writes to it.

Sources were read on 2026-12-13. Line numbers refer to the linked commit. "Inference" marks a statement that no cited source makes.

## Claim

The claim is this repository's design, not a Microsoft statement. Failure mode FM-05 in [docs/blueprint.md](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/79aed4d658b73d31d92a9b83e343524646270c6c/docs/blueprint.md) section 5 (lines 309 to 314) reads:

- Trigger: "an event the consumer cannot process".
- Blast radius: "the partition it sits on stalls".
- Detection: "repeated processing failures for one offset; lag on one partition only".
- Mitigation: "bounded retries, then DLQ with original headers".
- Not protected against: "a poison event that crashes the process before the DLQ write".

## Why it is traced, not tested

The reason in [docs/blueprint.md](../blueprint.md) section 12 is: "common sense that the design must include; a test adds no value". It follows [#905 decision 7675509689](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/905#issuecomment-7675509689), adopted on [#906](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/906) by [decision 7675587769](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/906#issuecomment-7675587769).

## Trace

- Design: docs/blueprint.md line 136 provisions the event hub `document-events-dlq` for "poison messages", with delete cleanup, 7 days retention and 4 partitions. [ADR-003](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/79aed4d658b73d31d92a9b83e343524646270c6c/docs/adr/ADR-003.md) gives `enrichment-consumer` the Azure Event Hubs Data Sender role on the DLQ (line 13). [ADR-012](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/79aed4d658b73d31d92a9b83e343524646270c6c/docs/adr/ADR-012.md) leaves the verifier's oracle for `document-events-dlq` to be decided "when an inventory item first needs them" (line 28). [ADR-022](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/79aed4d658b73d31d92a9b83e343524646270c6c/docs/adr/ADR-022.md) says the consumer members of the scenario harness "write nothing to `document-state` or `document-events-dlq`" (line 23).
- .NET code: none. `git grep -n -E 'document-events-dlq|Dlq|DeadLetter' 79aed4d658b73d31d92a9b83e343524646270c6c -- src/Parchwell.Enrichment` returns nothing, so the enrichment consumer has no DLQ write. Under `src/`, the topic is named only by the single-action probe that checks each identity's access to each topic, and by its verifier checks ([ProbeV2Stage.cs](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/79aed4d658b73d31d92a9b83e343524646270c6c/src/Parchwell.LoadGen/SingleActionV2/ProbeV2Stage.cs) line 35, [ProbeV2DefinitionReader.cs](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/79aed4d658b73d31d92a9b83e343524646270c6c/src/Parchwell.Scenarios/Loading/ProbeV2DefinitionReader.cs) line 107, [ProbeV2Matrix.cs](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/79aed4d658b73d31d92a9b83e343524646270c6c/src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Matrix.cs) line 51, [SingleActionConfigurationJudgement.cs](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/79aed4d658b73d31d92a9b83e343524646270c6c/src/Parchwell.Verifier/VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs) line 190).
- Terraform: [eventhubs.tf](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/79aed4d658b73d31d92a9b83e343524646270c6c/infra/ephemeral/eventhubs.tf) creates `document-events-dlq` with 4 partitions and `message_retention = 7` (line 16). [identity.tf](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/79aed4d658b73d31d92a9b83e343524646270c6c/infra/ephemeral/identity.tf) grants `enrichment-consumer` Azure Event Hubs Data Sender at that event hub's scope (line 10).
- Security: the send role is scoped to the one event hub (identity.tf line 10). F06 observed that `loadgen`, which holds no send role on it, was refused with error code 29 ([F06 result](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/79aed4d658b73d31d92a9b83e343524646270c6c/results/F06/2026-11-01.md) line 32).
- Symptom: the design states that the partition the poison event sits on stalls (FM-05, line 311).
- Detection: the design names repeated processing failures for one offset, and lag on one partition only (line 312).
- Runbook: the design's mitigation is bounded retries, then a DLQ write with the original headers (line 313). It is not protected against a poison event that crashes the process before the DLQ write (line 314).
````

### Pull request 3: trace-verdicts

C12. New file `results/C15/<utc-date>.md`, exactly, with `<C15 write-up commit>` filled:

````
# C15: offsets expire beyond retention

C15 is traced from documentation and design, and nothing ran for it. The proposed verdict is `untestable`, for the inventory reason: not tested because of cost ([#905 decision 7675775668](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/905#issuecomment-7675775668)). The [write-up](../../docs/traces/C15.md) records the claim, its pinned sources and the trace across design, .NET code, Terraform, security, symptom, detection and runbook.

Proposed verdict: `untestable`.

## Basis

- Inventory: [docs/blueprint.md](../../docs/blueprint.md) section 12 "Frozen inventory", row C15, type D.
- Write-up: [docs/traces/C15.md](../../docs/traces/C15.md), last changed on `main` in commit `<C15 write-up commit>`.
- Authority: [#906](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/906) and its [decision 7676720628](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/906#issuecomment-7676720628), which adopts [#905 decision 7675775668](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/905#issuecomment-7675775668).

## Run evidence

Nothing ran for this item. Under the traced-item rule in [docs/agents/factory.md](../../docs/agents/factory.md) "Evidence pack", its run evidence is not applicable and is absent, not zero.
````

C13. New file `results/C17/<utc-date>.md`, exactly, with `<C17 write-up commit>` filled:

````
# C17: poison message and dead-letter queue

C17 is traced from design, and nothing ran for it. The proposed verdict is `untestable`, for the inventory reason: common sense that the design must include; a test adds no value ([#905 decision 7675509689](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/905#issuecomment-7675509689)). The [write-up](../../docs/traces/C17.md) records the claim, its pinned sources and the trace across design, .NET code, Terraform, security, symptom, detection and runbook.

Proposed verdict: `untestable`.

## Basis

- Inventory: [docs/blueprint.md](../../docs/blueprint.md) section 12 "Frozen inventory", row C17, type D.
- Write-up: [docs/traces/C17.md](../../docs/traces/C17.md), last changed on `main` in commit `<C17 write-up commit>`.
- Authority: [#906](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/906) and its [decision 7675587769](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/906#issuecomment-7675587769), which adopts [#905 decision 7675566288](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/905#issuecomment-7675566288), and its [decision 7676720628](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/906#issuecomment-7676720628), which orders the write-up.

## Run evidence

Nothing ran for this item. Under the traced-item rule in [docs/agents/factory.md](../../docs/agents/factory.md) "Evidence pack", its run evidence is not applicable and is absent, not zero.
````

C14. README rows, with `<utc-date>` filled as in C12 and C13. Line 44, old:

```
| C15 | Offset retention and reset | Unpublished. | - | [Inventory](docs/blueprint.md#frozen-inventory) |
```

new:

```
| C15 | Trace: offset retention and reset | Not run: because of cost. | untestable | [Report](results/C15/<utc-date>.md) |
```

Line 46, old:

```
| C17 | Poison messages and dead-letter handling | Unpublished. | - | [Inventory](docs/blueprint.md#frozen-inventory) |
```

new:

```
| C17 | Trace: poison messages and dead-letter handling | Not run: common sense that the design must include; a test adds no value. | untestable | [Report](results/C17/<utc-date>.md) |
```

### Choices this plan makes, under docs/agents/factory.md "Act or ask"

- The Size of the two `X` rows becomes `-`. Every existing `X` row has Size `-` (H04, H05, H06, docs/blueprint.md lines 709 to 711). The two `D` rows keep Size `M`, as C11 and H01 kept theirs on becoming `D` (lines 644, 706).
- The totals lines (715 and 766) do not change. Line 778 states "The earlier totals describe their original inventory and amendment". After this change line 715 reads "Out of scope: 4" under a frozen table with five `X` rows, and line 766 reads "Out of scope: 4" with six `X` rows in the two tables; both remain statements about the original inventory and amendment 1 under line 778. A change from `T` to `D` moves neither count.
- The C17 reason in C3 keeps Hari's words "common sense" and "must be designed" (his "mist" read as "must") and "adds no value", joined into one sentence. The C15 reason in C8 is the reason decision 7676720628 point 1 states.
- FM-05 (C7) takes the H01 form of line 283 rather than the form of FM-12, which lists the `D` item G04 under `Inventory:` (lines 371 and 697). G04 was `D` from the start; H01 is the one earlier retype from `T` to `D`, and line 275 says the list names items that test the mode. C9 adds the write-up link that line 283 carries, once the write-up exists; a link in pull request 1 would point at a file that is not yet on `main`.
- The K05 reason in C4 says "a scalable workload resource such as a Deployment" rather than the decision's "a Deployment". The Kubernetes Horizontal Pod Autoscaling page (S56 in docs/research/kubernetes-kafka-clients.md line 156) states that a HorizontalPodAutoscaler "automatically updates a workload resource (such as a Deployment or StatefulSet)", as quoted by the plan check of revision 1 ([7675755213](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/906#issuecomment-7675755213), finding 5); the catalogue rows K-20 and K-21 (lines 45 and 46, `confirmed*`) record that CPU-based HPA can add pods. ADR-017 rejects Deployments for the workers and runs them as Jobs (docs/adr/ADR-017.md lines 1, 8 and 13).
- The write-ups follow the sections of docs/traces/C11.md and docs/traces/H01.md: a three-sentence opening, the read-date line, "Claim", "Why it is traced, not tested", and "Trace" with the seven fields. C15 adds one section, "Where offsets and events are kept", for the FAQ quote decision 7676720628 point 3 names and the event retention that #905 decision 7675775668 point 2 names. C17's claim is the design's FM-05 text, because its source column is "design" and no Microsoft page is cited for it.
- Microsoft sources are pinned to `MicrosoftDocs/azure-docs` commit `346d27fe1d90ac889523b7054b4505f5f7e6f8ad`, as earlier write-ups pin that repository; repository sources are pinned to the base commit.
- The README rows in C14 take the form of the traced rows C11 and H01 (README.md lines 40 and 71): a "Trace:" title, "Not run:" with the inventory reason, `untestable` and a report link. "Not run: because of cost." is shortened from the row reason to avoid "Not run: not tested".
- The reports' authority lines name the #906 decisions that adopt each item's #905 decision, as the C11 and H01 reports name the #224 decisions.

## Requirements

Pull request 1, `blueprint-retype`:

- R1. WHEN pull request 1 merges, THEN docs/blueprint.md line 4 contains the C1 new text and no longer contains the C1 old text.
- R2. WHEN pull request 1 merges, THEN the C13, C15, C17 and K05 rows are exactly the C2, C8, C3 and C4 new lines, and no line of docs/blueprint.md equals any C2, C8, C3 or C4 old line.
- R3a. WHEN pull request 1 merges, THEN docs/blueprint.md line 315 is exactly the C7 new line, and no line equals `- Inventory: C17.`.
- R3. WHEN pull request 1 merges, THEN the K05 note is exactly the C5 new line, and the string "Its row above is unchanged." no longer appears in docs/blueprint.md.
- R6. WHEN pull request 1 merges, THEN README.md lines 42 and 83 are exactly the C6 new lines.
- R4. WHEN pull request 1's diff is computed against its base, THEN it changes exactly seven lines of docs/blueprint.md (4, 315, 646, 648, 650, 729, 736) and two lines of README.md (42, 83), and no other file.

Pull request 2, `trace-writeups`:

- R8. WHEN pull request 2 is opened, THEN pull request 1 has merged; WHEN it has not, THEN the implementer does not start pull request 2 and hands off naming it.
- R9. WHEN pull request 2 merges, THEN `docs/traces/C15.md` and `docs/traces/C17.md` exist and are byte for byte the C10 and C11 text, each ending in one newline.
- R10. WHEN pull request 2 merges, THEN docs/blueprint.md line 315 is exactly the C9 new line.
- R11. WHEN pull request 2's diff is computed against its base, THEN it adds the two files of R9, changes one line of docs/blueprint.md, and changes no other file.
- R12 (failure path). WHEN the implementer re-reads a quoted source line at its pinned commit or tag and the quote in C10 or C11 does not appear there verbatim, or a cited repository line at the base commit does not hold what the write-up says of it, THEN it stops under the stop rule and does not reword the write-up.

Pull request 3, `trace-verdicts`:

- R13. WHEN pull request 3 is opened, THEN pull request 2 has merged; WHEN it has not, THEN the implementer does not start pull request 3 and hands off naming it.
- R14. WHEN pull request 3 merges, THEN `results/C15/<utc-date>.md` and `results/C17/<utc-date>.md` exist and are byte for byte the C12 and C13 text with the placeholders filled, each ending in one newline, and `<utc-date>` is one date shared by both files and both README links.
- R15. WHEN pull request 3 is opened, THEN `<C15 write-up commit>` and `<C17 write-up commit>` equal the output of `git log -1 --format=%H origin/main -- docs/traces/C15.md` and `-- docs/traces/C17.md`, read after fetching `main`.
- R16. WHEN pull request 3 merges, THEN README.md lines 44 and 46 are exactly the C14 new lines with `<utc-date>` filled.
- R17. WHEN pull request 3 is opened, THEN it carries the label `verdict` (AGENTS.md "Code Review Rules", first rule; GOVERNANCE "Verdict integrity": verdict pull requests go to Hari).
- R18. WHEN pull request 3's diff is computed against its base, THEN it adds the two files of R14, changes two lines of README.md, and changes no other file.

Every pull request:

- R5. WHEN `npm run check:docs` runs on the head, THEN it reports no warning in a changed or added line. In particular `ADR-017`, `ADR-003`, `ADR-005`, `ADR-012`, `ADR-013` and `ADR-022` in plain text resolve to the ADR index in docs/blueprint.md section 4, every relative link resolves, and all punctuation is ASCII.
- R7 (failure path). WHEN the implementer finds that a line named above differs on `main` from its `old` text (because `main` moved), THEN it applies the new text only if the difference is outside the replaced text; otherwise it stops under the stop rule.
- R19. WHEN any of the three pull requests is ready, THEN the implementer requests Hari's merge and does not merge it or enable auto-merge (Hari-only paths; AGENTS.md GOVERNANCE "Merge rule").

## Invariants and safety rules

- No change to any `expected.yaml`, any scenario, any existing verdict, or any existing file under `results/` (AGENTS.md GOVERNANCE "Verdict integrity"). Pull request 3 adds two new reports only, in a pull request labelled `verdict`.
- No change to `src/Parchwell.Kafka/Configuration/FrozenInventory.cs`: C13, C15, C17 and K05 stay in the inventory, as the `X` items H04 to H06 and the `D` items do (lines 18 to 28).
- No measured number is stated. The write-ups quote documented values (1 hour, 90 days, 7 days, 4 partitions, code 29) from their cited sources only (AGENTS.md hard safety rule 11).
- docs/blueprint.md, docs/traces/, README.md and results/ are Hari-only paths; the implementer does not merge or enable auto-merge.
- No workflow dispatch; no Azure access.

## Test map

There is no code change, so the tests are acceptance checks run by script on each head.

| Requirement | Check | Input | Expected |
|---|---|---|---|
| R1 | `grep -cF` of the C1 new text in docs/blueprint.md; same for the C1 old text | PR 1 head | 1; 0 |
| R2 | `grep -cxF` of each of the C2, C8, C3, C4 new lines; same for each old line | PR 1 head | 1 each; 0 each |
| R3a | `grep -cxF` of the C7 new line; `grep -cxF -- '- Inventory: C17.'` | PR 1 head | 1; 0 |
| R3 | `grep -cxF` of the C5 new line; `grep -cF 'Its row above is unchanged.'` | PR 1 head | 1; 0 |
| R6 | `grep -cxF` of each C6 new line and old line in README.md | PR 1 head | 1 each new; 0 each old |
| R4 | `git diff --numstat <base>...HEAD` | PR 1 diff | exactly two rows: `7	7	docs/blueprint.md` and `2	2	README.md` |
| R8 | `git merge-base --is-ancestor <PR 1 merge commit> origin/main` | before PR 2 | exit 0 |
| R9 | `cmp` of each new file against the C10 and C11 text extracted from this plan file at its approved commit | PR 2 head | no difference |
| R10 | `grep -cxF` of the C9 new line; `grep -cxF` of the C9 old line | PR 2 head | 1; 0 |
| R11 | `git diff --numstat <base>...HEAD` | PR 2 diff | exactly three rows: `1	1	docs/blueprint.md`, and `docs/traces/C15.md` and `docs/traces/C17.md` with 0 deletions |
| R12 | for each quoted source string in C10 and C11, `grep -cF` against the file fetched at its pinned commit or tag | sources | 1 or more each |
| R13 | `git merge-base --is-ancestor <PR 2 merge commit> origin/main` | before PR 3 | exit 0 |
| R14 | `cmp` of each new file against the C12 and C13 text with the placeholders filled; the four `<utc-date>` values compared by script | PR 3 head | no difference; one value |
| R15 | `git log -1 --format=%H origin/main -- docs/traces/C15.md` and the same for C17, compared by script with the commit in each report | PR 3 head | equal |
| R16 | `grep -cxF` of each C14 new line (filled) and old line in README.md | PR 3 head | 1 each new; 0 each old |
| R17 | `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/issues/<PR 3>/labels --jq '.[].name'` | PR 3 | includes `verdict` |
| R18 | `git diff --numstat <base>...HEAD` | PR 3 diff | exactly three rows: `2	2	README.md`, and the two reports with 0 deletions |
| R5 | `npm run check:docs` | each head | no warning whose location is a changed or added line |

R7 and R19 are procedure rules; the pull request description records that each held.

## Search for other text that claims the items are tested

Commands, run at the base commit on 2026-12-13:

```
git grep -n -w -E 'C13|C17|K05|FM-05|K-20|K-21' origin/main -- . ':!results/'
git grep -n -i -E 'poison|dead.letter|\bDLQ\b|consumer groups per namespace|1,000 (Kafka )?consumer groups|\bHPA\b|scaling event|scale event|autoscal' origin/main -- .
git grep -n -w -E 'C13|C17|K05|FM-05' origin/main -- results/
git grep -n -w -E 'C15|K-57' origin/main -- .
```

The third command found nothing. Dispositions of every hit of the others:

| Hit | Says or implies tested? | This plan |
|---|---|---|
| docs/blueprint.md lines 646, 648, 650, 729 (rows) | Yes: type `T` | Pull request 1 changes them (C2, C8, C3, C4) |
| docs/blueprint.md line 736 (K05 note: "Its row above is unchanged.") | Becomes false | Pull request 1 changes it (C5) |
| docs/blueprint.md line 18 (record that #794 added the C02 and K05 notes) | No: history of an earlier change | No change |
| docs/blueprint.md lines 309 to 315 (FM-05, "Inventory: C17.") | Yes: section 5 says each entry lists the items that test it (line 275) | Pull request 1 changes line 315 (C7); pull request 2 adds the write-up link (C9) |
| docs/blueprint.md line 14 (record that the #499 decisions added the C10/C15 note) | No: history | No change |
| docs/blueprint.md line 753 (C10, C15 in "Folded into existing items": "tested under C01 only for #499") | No: it states that the killed-before-first-commit half of C15 is tested under C01, which remains true ([C01 result](../../results/C01/2026-11-23.md)) | No change; the C15 write-up cites it |
| docs/research/kubernetes-kafka-clients.md line 82 (K-57, disposition "fold C15, C10") | No: the research disposition | No change |
| docs/blueprint.md line 136 (`document-events-dlq` topic) and the DLQ topic in infra, charts, scripts, src and tests | No: infrastructure for the design that C17 now traces | No change; the C17 write-up cites it |
| docs/blueprint.md line 586 (KEDA deferred) | No | No change |
| README.md lines 42 and 83 (`Unpublished.`, C13 and K05) | Implies a pending result | Pull request 1 changes them (C6) |
| README.md lines 44 and 46 (`Unpublished.`, C15 and C17) | Implies a pending tested result | Pull request 3 changes them (C14); until then they stay true, since no result is published |
| docs/adr/ADR-013.md line 23 (verifier settings tagged C13 and C15) | No: design constraints that guard against the behaviour | No change |
| docs/research/kubernetes-kafka-clients.md lines 45, 46 (K-20, K-21 disposition "new K05") | No: the research disposition that created K05 | No change |
| src/Parchwell.Kafka/Configuration/FrozenInventory.cs lines 22 to 27 | No: inventory membership, which includes `X` and `D` items | No change |
| src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs lines 177, 181, 185, 193, 197; tests/Parchwell.Kafka.Tests/Configuration/ApprovedConfigurationContract.cs lines 86, 88, 90, 95, 97; tests/Parchwell.Scenarios.Tests/ApprovedScenarioConfigurationContract.cs lines 84, 86, 88, 93, 95; scripts/test-kafka-documentation.sh lines 35, 36 | No: each setting names the items it guards against | No change |
| tests/Parchwell.Kafka.Tests/PhantomSpike/Experiment/DirectObserver.cs lines 29, 32, 34; tests/Parchwell.Verifier.Tests/Support/ComponentEvidenceBuilder.cs lines 289, 292, 294 (comments naming C13 and C15) | No | No change |
| src/Parchwell.Kafka/Configuration/KafkaSettingKeys.cs lines 281, 282, 291, 301 (XML remarks linking C09, C12, C13, C14, C15 at pinned commit b8a25359, and "Scenario results are pending; add published result links when available.") | No: the links name the items a setting serves, at a pinned blueprint commit | No change. Inference: a later result link for C15 could point at its trace report; that is outside this plan |
| docs/operations/idle-connection-capture-design.md lines 72, 79; docs/operations/terraform.md line 115 ("autoscaling disabled") | No: node pool settings | No change |
| docs/blueprint.md line 138 (S3 limits, "1,000 Kafka consumer groups per namespace") | No: a sourced limit, not a test | No change |
| The DLQ topic in docs/adr/ADR-003.md line 13, docs/adr/ADR-012.md line 28, docs/adr/ADR-022.md line 23, docs/operations/single-action-contract.md lines 94, 121, 221 and 224, docs/operations/terraform.md lines 101 and 117, docs/operations/chart-contract.md line 9, docs/operations/rehearsal.md line 77, docs/operations/verifier-mutation.md line 1252, scenarios/F06/scenario.yaml, results/F06/2026-11-01.md and results/F06/2026-11-01.json | No: the topic, its roles and F06's access checks on it; none names C17 | No change |
| results/C01/2026-11-23.md lines 11, 25 and 29 (K-57 tested under C01; Microsoft's "Unexpected offset reset" row quoted) | No: it states which half is tested under C01 | No change |
| docs/research/kubernetes-kafka-clients.md line 156 (S56, the Kubernetes Horizontal Pod Autoscaling page) | No: a source entry | No change |

## Deployment assumptions

None. The change is prose in Markdown files; no deployed code reads them.

## Plan-check questions

- (a) Steps whose effort scales with a number unknown at planning time: none. Pull request 1 edits nine fixed lines; pull request 2 adds two fixed files and one line; pull request 3 adds two fixed files and two lines.
- (b) Stricter than a parent plan: there is no item plan; the authorities are the issue body and the decisions. The plan is stricter than decision 7676720628 in one place: it splits that decision's step 2 into two pull requests, for docs/agents/factory-scenarios.md line 18 (open question 1). The K05 and C17 reasons are narrower than the decisions' wording, as "Choices" states.
- (c) Tests or checks that depend on code, data or behaviour neither on `main` nor in the pull request: pull request 2 depends on pull request 1, and pull request 3 on pull request 2, each merged on `main` (R8, R13). Nothing else.
- (d) Routes, at the base commit:
  - `Docs skip gate` (pull requests 1 and 2): `ROOT_DOCS` holds `README.md` and `is_allowlisted_doc` accepts `docs/*.md` outside `docs/operations/workflows/` (scripts/docs-skip-gate.py lines 17 and 136 to 138), so both are docs-only. Pull request 3 adds `results/*.md`, which `is_allowlisted_doc` does not accept, so it is not docs-only.
  - `.NET verification` (required). On docs-only (pull requests 1 and 2) it skips the test aggregate and tool installs and reports the docs-only skip (.github/workflows/dotnet-verification.yml lines 234 to 345). It still runs the steps with no `docs_only` condition (lines 251 to 315 and 324 to 333): the mutation-input check, which reads only the three files at scripts/mutation-gate-inputs.py lines 113 to 115; the verifier-test gate, which compares only `tests/Parchwell.Verifier*/` (scripts/check-verifier-tests.py lines 4 to 6); the Azure trigger gate and script unit tests, which read workflows and scripts; and `scripts/startup-bytes.py check --rev HEAD`, whose manifest in docs/engineering/startup-budgets.md lists none of the changed files. For pull request 3 it runs every test. Evidence that it accepts a `results/*.md` and `README.md` change: pull request #903 (label `verdict`; files `README.md`, `results/C14/2026-12-13.md`, `results/C14/2026-12-13.json` and three files under `docs/operations/evidence/`) had `.NET verification` `success` (check run 151094180568) and every `.NET tests` job `success` on head `842d2b508975c8d049cabc179188dd824cdfcb8f`, read through `GET repos/collaborationwithothers/eventhubs-kafka-dotnet/commits/842d2b508975c8d049cabc179188dd824cdfcb8f/check-runs` on 2026-12-13. Pull request 3 adds no file any test reads: no file under `tests/` reads a `results/*.md` file (`git grep -n -E '"results/' origin/main -- tests` lists only the PhantomSpike and verifier support files, which write their own output).
  - `Lifecycle verification` (required): on docs-only it reports the skip (dotnet-verification.yml lines 346 to 365); for pull request 3 it ran `success` on #903's head (same read).
  - `Codex review gate` (required): `scripts/codex-review-gate.py` (dotnet-verification.yml lines 421 to 439). Its outcome follows Codex's review, a judgement, not a route.
  - `npm run check:docs` (rule 8 and R5): the rules in scripts/docs-rules.mjs lines 73 to 113 resolve `ADR-` and `S` identifiers against the blueprint and flag non-ASCII punctuation; remark-validate-links checks relative links. Every `ADR-` identifier in C4, C10, C11 is declared in the ADR index of docs/blueprint.md section 4; the plan text uses no `S` identifier in prose outside the blueprint rows that already carry them. The relative links `../../docs/traces/C15.md` and `../../docs/traces/C17.md` resolve in pull request 3 because pull request 2 has merged (R13); `traces/C17.md` in C9 resolves in pull request 2, which adds the file.
  - AGENTS.md "Code Review Rules", first rule: a change under `results/` outside a pull request labelled `verdict` is P0. Pull request 3 carries the label (R17).
  - Required check names, live fact: `GET repos/collaborationwithothers/eventhubs-kafka-dotnet/rules/branches/main` at 2026-12-13T17:24Z returned required status checks `.NET verification`, `Lifecycle verification`, `Codex review gate`, and rule types `deletion`, `non_fast_forward`, `pull_request`, `required_status_checks`, `merge_queue`.
- (e) Checks the plan defines: none.

## Acceptance commands

Run from the repository root on each pull request head, with `BASE` set to the merge base of the head with `origin/main`:

```
git diff --numstat "$BASE"...HEAD
npm run check:docs
```

Pull request 1, in addition:

```
grep -cxF '| C13 | 1,000 Kafka consumer groups per namespace | S3 | T | S |' docs/blueprint.md
grep -cxF '| C17 | Poison message and DLQ (FM-05) | design | T | M |' docs/blueprint.md
grep -cF 'Its row above is unchanged.' docs/blueprint.md
```

Pull request 2, in addition: extract the C10 and C11 blocks from `items/906/plan-blueprint-retype.md` at the approved commit by script and `cmp` them with the new files; fetch each pinned source (`https://raw.githubusercontent.com/MicrosoftDocs/azure-docs/346d27fe1d90ac889523b7054b4505f5f7e6f8ad/articles/event-hubs/<page>` and `https://raw.githubusercontent.com/confluentinc/librdkafka/v2.16.0/CONFIGURATION.md`) into a scratch directory and `grep -cF` each quoted string.

Pull request 3, in addition: `git log -1 --format=%H origin/main -- docs/traces/C15.md` and the same for C17; extract the C12 and C13 blocks, fill the placeholders by script and `cmp` them with the new files; read the label list of R17.

Evidence: the numstat rows of R4, R11 and R18; the counts of the test map; `cmp` with no output; the check:docs output with no warning on a changed line. Each output goes in the pull request's self-review record.

## Size estimate

Estimate, 2026-12-13, from the contract text above: pull request 1, 2 files and 9 changed lines; pull request 2, 3 files, about 65 added lines and 1 changed line; pull request 3, 3 files, about 36 added lines and 2 changed lines.

## Reading list

```reading-list
base 79aed4d658b73d31d92a9b83e343524646270c6c
change docs/blueprint.md
change README.md
change docs/traces/C15.md
change docs/traces/C17.md
section docs/blueprint.md line 4
section docs/blueprint.md lines 134-138
section docs/blueprint.md line 14
section docs/blueprint.md line 18
section docs/blueprint.md line 243
section docs/blueprint.md line 275
section docs/blueprint.md line 283
section docs/blueprint.md lines 307-316
section docs/blueprint.md lines 365-372
section docs/blueprint.md line 586
section docs/blueprint.md lines 640-652
section docs/blueprint.md line 697
section docs/blueprint.md lines 704-716
section docs/blueprint.md lines 725-737
section docs/blueprint.md line 753
section docs/blueprint.md lines 776-778
section README.md lines 38-46
section README.md lines 68-84
section docs/traces/C11.md lines 1-30
section docs/traces/H01.md lines 1-20
section results/C11/2026-10-27.md lines 1-15
section results/H01/2026-10-27.md lines 1-15
section results/C01/2026-11-23.md line 11
section results/C01/2026-11-23.md line 25
section results/C01/2026-11-23.md line 29
section results/F06/2026-11-01.md line 32
section results/F06/2026-11-01.md lines 30-40
section results/F06/2026-11-01.json lines 300-303
section results/C04/2026-12-06.md line 11
section results/C06/2026-12-03.md line 11
section docs/agents/factory-scenarios.md heading Evidence pack
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory.md heading Act or ask
section AGENTS.md heading Code Review Rules
section AGENTS.md heading Hard safety rules
section CLAUDE.md heading Model bindings
section docs/adr/ADR-003.md line 13
section docs/adr/ADR-005.md lines 9-13
section docs/adr/ADR-012.md line 28
section docs/adr/ADR-013.md line 23
section docs/adr/ADR-017.md lines 1-14
section docs/adr/ADR-022.md line 23
section docs/research/kubernetes-kafka-clients.md lines 44-47
section docs/research/kubernetes-kafka-clients.md line 82
section docs/research/kubernetes-kafka-clients.md line 156
section infra/ephemeral/eventhubs.tf lines 15-16
section infra/ephemeral/identity.tf lines 10-10
section src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs lines 175-198
section src/Parchwell.Kafka/Configuration/FrozenInventory.cs lines 14-30
section src/Parchwell.Kafka/Configuration/KafkaSettingKeys.cs lines 279-302
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Stage.cs lines 35-35
section src/Parchwell.Scenarios/Loading/ProbeV2DefinitionReader.cs lines 107-107
section src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Matrix.cs lines 51-51
section src/Parchwell.Verifier/VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs lines 190-190
section tests/Parchwell.Kafka.Tests/Configuration/ApprovedConfigurationContract.cs lines 84-98
section tests/Parchwell.Scenarios.Tests/ApprovedScenarioConfigurationContract.cs lines 82-96
section tests/Parchwell.Kafka.Tests/PhantomSpike/Experiment/DirectObserver.cs lines 28-35
section tests/Parchwell.Verifier.Tests/Support/ComponentEvidenceBuilder.cs lines 288-295
section scripts/test-kafka-documentation.sh lines 33-37
section docs/operations/idle-connection-capture-design.md line 72
section docs/operations/idle-connection-capture-design.md line 79
section docs/operations/terraform.md line 115
section docs/operations/chart-contract.md line 9
section docs/operations/rehearsal.md line 77
section docs/operations/single-action-contract.md lines 94-94
section docs/operations/single-action-contract.md lines 121-121
section docs/operations/single-action-contract.md lines 221-224
section docs/operations/verifier-mutation.md line 1252
section scenarios/F06/scenario.yaml lines 86-100
section scripts/docs-skip-gate.py lines 15-18
section scripts/docs-skip-gate.py lines 136-138
section .github/workflows/dotnet-verification.yml lines 234-439
section scripts/mutation-gate-inputs.py lines 110-116
section scripts/check-verifier-tests.py lines 1-8
section scripts/codex-review-gate.py lines 1-30
section scripts/startup-bytes.py lines 1-20
section docs/engineering/startup-budgets.md heading Startup read budgets
section scripts/docs-rules.mjs lines 73-113
section tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json lines 1-20
section results/C14/2026-12-13.md lines 1-5
section results/C14/2026-12-13.json lines 1-5
section scripts/decision-log.py lines 1-10
section scripts/issue-context.py lines 1-10
```

## Sources

Documentation tool: Bash `curl` of `raw.githubusercontent.com` at the pinned commit or tag, on 2026-12-13. The `MicrosoftDocs/azure-docs` commit was read with `git ls-remote https://github.com/MicrosoftDocs/azure-docs refs/heads/main`, which returned `346d27fe1d90ac889523b7054b4505f5f7e6f8ad`. Each quote below was found verbatim in the fetched file at the stated line.

- Microsoft, Event Hubs monitoring data reference, `articles/event-hubs/monitor-event-hubs-reference.md` at `346d27fe`, `ms.date` 07/14/2025, line 245: "After a group's committed offset ages past the offset retention period, its entry is eventually removed and it stops being reported." Section "ConsumerLag", lines 236 to 245.
- Microsoft, Apache Kafka client configurations, `articles/event-hubs/apache-kafka-configurations.md` at `346d27fe`, `ms.date` 12/17/2025, line 141, in "Troubleshooting common issues" (line 126): "Unexpected offset reset | Consumer offsets expired beyond Event Hubs retention period | Ensure `auto.offset.reset` is configured appropriately; increase retention or process data before offsets expire".
- Microsoft, Event Hubs for Apache Kafka FAQ, `articles/event-hubs/apache-kafka-frequently-asked-questions.yml` at `346d27fe`, `ms.date` 03/06/2025, line 36: "For a unique pair of `group.id` and `topic-partition`, we store an offset in Azure Storage (3x replication)." This verifies the quote in decision 7676720628 point 3.
- Microsoft, Event Hubs features and terminology, `articles/event-hubs/event-hubs-features.md` at `346d27fe`, `ms.date` 01/12/2026, "Event retention", lines 147 to 161: table lines 151 to 155 (default 1 hour on Standard, Premium and Dedicated; Premium maximum 90 days at line 154), and line 161 "Events become unavailable exactly when the retention period expires".
- librdkafka v2.16.0, `CONFIGURATION.md`, line 206: `auto.offset.reset`, default `largest`, "Action to take when there is no initial offset in offset store or the desired offset is out of range: 'smallest','earliest' - automatically reset the offset to the smallest offset, 'largest','latest' - automatically reset the offset to the largest offset, 'error' - trigger an error (ERR__AUTO_OFFSET_RESET) which is retrieved by consuming messages and checking 'message->err'."
- Not found: none of these five files states the length of the offset retention period. The plan claims only that these sources do not state it, not that no Microsoft page does.
- Plan rule 1 (external behaviour): C10 relies on the five sources above; its symptom and detection statements beyond them are labelled inference. C4 keeps Hari's accepted reason that a rebalance per scale event repeats the rebalances C04 and C06 observed, resting on catalogue row K-20 (docs/research/kubernetes-kafka-clients.md line 45, citing librdkafka v2.16.0 INTRODUCTION.md as S02) and on results/C04/2026-12-06.md line 11 and results/C06/2026-12-03.md line 11. C11 relies on no Kafka, librdkafka, Confluent.Kafka or Event Hubs behaviour: its claim is the repository's design, and its F06 statement is a published result of this repository.
- Repository files at the base commit, as cited in C10 and C11 and in the reading list. docs/adr/ADR-017.md: option 1, Deployments, rejected; workers run as Jobs.
- Issue #906 body and the decisions under "Goal and authority", read through the GitHub REST API on 2026-12-13 with `scripts/issue-context.py catchup --issue 906 --role planning` (complete) and `scripts/decision-log.py --issue 906` (exit 0).
- Precedent for the split: #224's write-ups merged in pull request #227 (no label) before its reports in pull request #228 (label `verdict`), read through `GET repos/collaborationwithothers/eventhubs-kafka-dotnet/commits/{sha}/pulls` on 2026-12-13 for commits `2306b2769e` and `55aa24ffb2`.

## Deferred work

None. The closing of #905 is the control session's step under #905 decision 7675775668 point 3, not part of this plan.

## Changes since revision 2

From [decision 7676720628](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/906#issuecomment-7676720628) and [decision 7676739817](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/906#issuecomment-7676739817):

- C15 added: contract C8 (row 648), requirement R2 widened, C1 change note names C15, search disposition rows for C15 and K-57.
- README rows for C13 and K05 (C6, R6) are now required in pull request 1, since open question 1 of revision 2 was answered yes; R4 counts nine lines.
- The plan is now a set of three pull requests. Pull request 2 (`trace-writeups`) adds C9 to C11 and R8 to R12; pull request 3 (`trace-verdicts`) adds C12 to C14 and R13 to R18; R5, R7 and R19 apply to all three.
- New open question 1 on the split of decision 7676720628's step 2.
- Routes, invariants, size, sources and reading list updated for pull requests 2 and 3.

Scope, contract wording and a new external contract changed, so revision 3 gets a new check.

## Open questions for Hari

1. Two pull requests for step 2, or one? Decision 7676720628 point 2 puts the C15 and C17 write-ups, their reports and their README rows in one step-2 pull request. docs/agents/factory-scenarios.md line 18 says a traced item's report "links the item's write-up under `docs/traces/` as merged on `main`", and the C11 and H01 reports name the `main` commit that last changed the write-up. #224 did this in two pull requests, #227 then #228. Recommendation: approve this plan's split into `trace-writeups` and `trace-verdicts`. It costs one more pull request for you to merge. Alternative: one step-2 pull request, with the reports' "Write-up:" line naming the file without a commit; that needs your decision to set aside the "as merged on `main`" wording of line 18 for these two reports.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope, including any wording in C1 to C14; when R7 finds a replaced text changed on `main`; when R12 finds a quote or cited line that does not hold; or when R8 or R13 finds a predecessor pull request unmerged.
