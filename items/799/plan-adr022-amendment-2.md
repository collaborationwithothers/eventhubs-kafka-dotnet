# Plan: ADR-022 amendment 2 for C02, C07 and C14

Issue: [#799](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/799), child of [#794](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794), split entry 1. Pull request name: `adr022-amendment-2`. This is the contract-grade plan for that one pull request under docs/agents/factory.md "Item lifecycle" step 3.

Revision 2. Base: `main` at e34c3494dcbe39161a61c0dae24fb7153b0af0f6, unchanged since revision 1. Line numbers below are on that commit.

Changes since revision 1 (commit 527bf169f859b7f01b7abe1f7c1aeb7f42ec55d3), applying #799 [decision 7461717882](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/799#issuecomment-7461717882), by its point, and nothing else:

- Point 1: the twelve open questions are answered as recommended; section 11 now states `None`, and section 11a keeps the questions as a record.
- Point 2: the 3.2 context's first paragraph names the verifier as the source of the replaced holdings (the [revision 1 plan check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/799#issuecomment-7461672608)'s finding 2 literal).
- Point 3: the 3.7 C07 row names the `Func` revoked and lost handler variants; the 3.9 S56 row adds `SetPartitionsLostHandler`; section 9 item 1 quotes it (finding 3).
- Point 4: 3.2 "Fenced ending" applies only with neither a stop time nor a kill count (finding 4).
- Point 5: the 3.2 header cites decision 7461717882 (finding 5).
- Point 6: 3.2 "Overlap" adds "A scenario that names an overlap names two subject instances."; 3.2 "Fenced ending" adds "For these repeats a fenced receipt stands where ADR-020 reads a completion receipt for worker success."; section 10 (d) adds the two `.NET verification` steps that run on a docs-only change.
- Section 1 lists decision 7461717882; sections 10 (b) and 13 are updated. The size estimate is recomputed by script and is unchanged.

This pull request adds "Amendment 2: C02, C07 and C14" to ADR-022, so the consumer oracle covers C02 (`heartbeat.interval.ms` changed from default), C07 (eager versus `cooperative-sticky` under bursts, with the broker-side half of K-22) and C14 (zombie consumer, and duplicate `group.instance.id` fencing, K-24). It also extends ADR-019's consumer fidelity to those items, records in docs/blueprint.md section 12 which folds of C02, C07 and C14 are tested and which are not, with reasons, and records K05's disposition. It changes only prose, pinned literally below. The issue body makes every protocol sequence, failure name, invalid-run condition and verdict rule Hari's to decide; revision 1 carried a recommended answer for each point the decisions left open, and Hari's decision 7461717882 adopts them, with the plan check's fixes (section 11a).

## 1. Goal and authority

Goal: record the design of the every-member settings, cooperative holdings, overlapping subject instances, the zombie member and the fenced ending that C02, C07 and C14 need, as an amendment to ADR-022 in the format of Amendment 1 (context, options, decision, consequences; AGENTS.md "Skills"), so the C02, C07 and C14 children cite one design authority.

Authorities, in creation order (factory.md "Item lifecycle" step 3, child issues), read in full in this session:

1. #799 body (created 2026-12-06T17:13:11Z, `updated_at` 2026-12-06T17:13:22Z): `Parent items: #794`, `Split entry: 1`, `Predecessor PRs: none`. The ADR text, every protocol sequence, failure name, invalid-run condition and verdict rule are Hari's to decide; the plan lists each open point and decides none. Protected path; Hari merges.
2. #794 body: a request for a proposal; authorizes no branch, code, label, dispatch, expected outcome or verdict.
3. #794 [decision 7460439937](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7460439937), adopting [#499 decision 7234963031](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/499#issuecomment-7234963031) for #794: plan approval by label on a fresh check with `Blocking findings: none` and open questions `None`; literal in-scope fixes; what still goes to Hari; Claude Code implements, implementation on `claude-sonnet-5-5`, planning on `claude-opus-5-5`.
4. #794 [decision 7461393530](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461393530): "yes to all" on the seven questions of the [decision request](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7460522589), each as recommended: (1) batch and order C02, C07, C14; (2) K05 out of this batch, its form decided after it; (3) C02's C1 is `heartbeat.interval.ms` 10000 with `session.timeout.ms` 30000; (4) K-22's broker-side half tested in C07 with overlapping Jobs, the Deployment controller half stated as not tested; (5) a C14 fencing smoke before the C14 plan is approved; (6) each item adds itself to the rehearsal runner, `REHEARSAL_GATED` and the rehearsal workflow's input before its first dispatch; (7) the folds in the proposal's narrowing table are tested and the others published as not tested, with the reasons given.
5. #794 [decision 7461409221](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461409221): "go" for split entry 1. It states that ADR and blueprint text stay with Hari, and does not decide whether the #794 label covers this child.
6. #799 [decision 7461414159](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/799#issuecomment-7461414159): links and adopts authorities 3, 4 and 5 for this child. "Whether the `ready-for-agent` label on #794 covers this child is not decided."
7. #794 [decision 7461431864](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461431864): Hari's "every piece": the #794 label (event by `haripraghash` at 2026-12-06T17:12:14Z) is the label point 1 of the standing decision reads for every child that adopts this decision.
8. #799 [decision 7461432651](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/799#issuecomment-7461432651): links and adopts authority 7 for this child. It supersedes authority 6's "not decided" on that point.
9. #799 [decision 7461717882](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/799#issuecomment-7461717882) (posted 2026-12-06T17:34:21Z): Hari's "yes to all" on the [revision 1 decision request](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/799#issuecomment-7461686151): the twelve open questions as recommended; the [revision 1 plan check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/799#issuecomment-7461672608)'s findings 2 to 5 as recommended; and its three non-blocking notes. It is not an approval; approval follows authorities 3, 7 and 8.

Also read, not adopted on this child: #794 [decision 7461519041](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461519041) ("keep it": C02 stays; authority 4 point 1 unchanged). It changes nothing here. #794 [control action 7461519262](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461519262) (no marker line; not authority) notes for the C02 plan that other group responses may start a rejoin before the next heartbeat; the amendment's fourth consequence records that as unverified and leaves it to the C02 plan.

Evidence, not authority: [proposal revision 1](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7460519809). Decision 7461393530 adopts the seven recommendations its decision request lists, including (point 7) the proposal's narrowing table; it does not adopt the rest of the proposal, such as its "New capability per item" text. Also read: #794 control actions [7460888158](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7460888158) and [7461416847](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461416847) (no marker line; not authority). The format example is [#605's plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/77a7c4458183b006e72341959bf1886c38e14abe/items/605/plan-adr022-amendment.md), which produced Amendment 1.

There is no parent plan: #794 holds a proposal.

Approval route. Under authorities 3, 7 and 8, the revision whose newest fresh check states `Blocking findings: none`, with open questions `None`, is approved by Hari's #794 label, and the control session records it. Section 11 states `None` in this revision. The plan is also reserved to Hari under docs/agents/factory.md "Control session" "Plan approval", reserved item 2 (`/docs/`, `.github/CODEOWNERS` line 5), so the control session's own approval route of that section does not apply.

Downstream prerequisites (factory.md "Outcome responsibility"). None blocks this pull request, which changes prose and runs nothing. Each belongs to a later split entry and is recorded in the amendment's consequences or in the proposal's "Prerequisites" table, which the control session classified in [control action 7460888158](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7460888158):
- Which subject instance Event Hubs fences on a duplicate `group.instance.id`: the fencing smoke before the C14 plan is approved (authority 4, point 5). That smoke is a dispatch gated by AGENTS.md hard safety rule 8 and needs its own decision with Hari's thumbs-up.
- Every verifier use of partition-event rows, and whether the consumer scenario path accepts a multi-stage profile: read in the C07 plan.
- Rehearsal support for the pod delete, the overlap and the zombie, and gate entry: each item before its first dispatch (authority 4, point 6).
- Workflow, chart, worker and verifier changes for the overlap, the zombie and the fenced ending: the C02, C07 and C14 children, under the amendment's last consequence.

## 2. Scope

Files this pull request may change:
- `docs/adr/ADR-022.md`: line 16 (3.1) and the end of the file, after line 105 (3.2).
- `docs/adr/ADR-019.md`: lines 22, 24 and 36 (3.3).
- `docs/blueprint.md`: after line 16 (3.4), after line 651 (3.5), after line 731 (3.6), line 745 (3.7), line 748 (3.8), and after line 898 (3.9).

Must not change: any other line of those three files, including the ADR-022 index entry in docs/blueprint.md section 4 (lines 261 to 263), whose title is unchanged as it was for Amendment 1; every other file under `docs/`, including `docs/adr/ADR-020.md`, `docs/adr/ADR-017.md` and `docs/operations/`; `AGENTS.md`, `CLAUDE.md`; `src/`, `tests/`, `scenarios/`, `results/`, `infra/`, `charts/`, `scripts/`, `.github/`, `items/`.

Why ADR-020 is unchanged: the amendment adds no signal and no process launch; overlapping and zombie Jobs are "Kubernetes Job execution", which ADR-020 line 20 already gives to workflows.

Protected: `/docs/` is in `.github/CODEOWNERS` line 5, so Hari merges (AGENTS.md GOVERNANCE "Merge rule").

## 3. External contracts

The published text is pinned literally. "Replace" means replace the exact anchor text, which occurs the stated number of times in the file. "Insert after line N" means insert the block's lines between base line N and base line N+1. Every block keeps its exact bytes; the fences are not part of it.

### 3.1 ADR-022 decision line (`docs/adr/ADR-022.md` line 16)

Replace, once, at the end of line 16:

```
; and for repeats of C18, C06 and C04 as "Amendment 1: C18, C06 and C04" below sets.
```

with:

```
; for repeats of C18, C06 and C04 as "Amendment 1: C18, C06 and C04" below sets; and for repeats of C02, C07 and C14 as "Amendment 2: C02, C07 and C14" below sets.
```

The rest of line 16 is unchanged.

### 3.2 ADR-022 amendment 2 (`docs/adr/ADR-022.md`, after line 105)

Line 105 is the last line of the file, Amendment 1's last consequence. Append one empty line, then this block, and end the file with one newline:

```markdown
**Amendment 2: C02, C07 and C14.** Under [#794 decision 7461393530](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461393530), adopted on #799 by [decision 7461414159](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/799#issuecomment-7461414159), and [#799 decision 7461717882](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/799#issuecomment-7461717882). For repeats of C02, C07 and C14 the decision above and "Amendment 1: C18, C06 and C04" apply with the changes below; where they differ, these bullets win for those items. C03, C10, C01, C18, C06 and C04 are unchanged.

*Context.* C02 asks how long the member that stays takes to hold a stopped member's partitions with `heartbeat.interval.ms` at the baseline 3000 and at 10000, and whether the changed value causes a rebalance or a consumer error in a steady run. C07 asks how many partitions the member that stays has revoked, and how long it stops processing, when one member leaves and a new one joins during a load burst, with the eager baseline `range,roundrobin` against `cooperative-sticky`. C14 asks what the application misses while a zombie member shares its `group.id`, and which of two subject instances with the same `group.instance.id` Event Hubs fences. The decision, Amendment 1 and the verifier that implements them rule out five things these need: the witness runs only the baseline settings; the verifier replaces a member's holdings with each assigned row (ConsumerJudgement.cs); a later subject instance starts only after the previous one's process has terminated; every member processes what it consumes; and a member that a fatal error ends has no completion receipt, so its repeat is invalid.

Microsoft recommends `heartbeat.interval.ms` 3000, "keep default", with the note "Don't change this value", and `session.timeout.ms` 30000, with a constraint of 6000 to 300000 (Fact: S1). Microsoft lists the symptom "Not receiving all data from all partitions" with the likely cause "Zombie consumer application running in your environment with the same `group.id`" (Fact: S1). Apache Kafka's client documentation says heartbeats "facilitate rebalancing when new consumers join or leave the group", and that the interval "typically should be set no higher than 1/3" of `session.timeout.ms` (Fact: S58); it describes the Java client and an Apache Kafka broker, and Event Hubs is neither. librdkafka's default `partition.assignment.strategy` is `range,roundrobin`, and cooperative and eager strategies "must not be mixed" (Fact: S6). Under cooperative rebalancing the partitions passed to the assigned handler "are an incremental assignment - are in addition to those already being consumed from" (Fact: S56). If a new consumer joins with the same `group.instance.id` as an existing consumer, "the existing consumer will be fenced and raise a fatal error" (Fact: S53); a fenced consumer "will automatically stop consuming", and the application "should simply destroy the consumer instance" (Fact: S57). Both describe the client with Apache Kafka's group coordinator; no Microsoft source read states what Event Hubs does. A Kubernetes Job may sometimes start the same program twice (Fact: S24).

*Options considered.*
1. Each item plan adds its own checks under ADR-019's closed list, with no change here. An item plan can only add checks; it cannot change the witness's settings, the sequential-instance rule or the end conditions above.
2. Cause the overlap with a Deployment rollout or a Kubernetes Job double start. A Deployment needs an exception to ADR-017, and a double start cannot be caused on cue.
3. The workflow starts an overlapping subject instance and a zombie member as Jobs; every member of C02 and C07 runs the configuration's settings; holdings follow the assignment protocol; and a fenced subject instance ends with a fenced receipt.

*Decision.* Option 3.
- Group settings. In C02 and C07, every member, the witness included, runs the consumer settings that the selected configuration names, and the baseline for the rest. In C14 the witness keeps the baseline, as Amendment 1 sets.
- Holdings. In a configuration whose `partition.assignment.strategy` is `cooperative-sticky`, an assigned row adds its partitions to the member's holdings. Under an eager strategy an assigned row replaces them, as before. Under either, a revoked or lost row removes its partitions. Every rule of the decision and its amendments that reads a member's holdings, "Start order" and "Takeover timing" included, reads them this way.
- Overlap. In a configuration whose scenario names an overlap start time J, the workflow starts the second subject instance as a new Job J seconds after the start line, while the first subject instance still runs. For that instance this replaces Amendment 1's rule that a later instance starts only after the previous instance's process has terminated. With a stop time T configured as well, T is later than J, and the first instance stops under Amendment 1's "Stop". At most two subject instances run at once. A scenario that names an overlap names two subject instances. Each runs the subject's configuration, `group.instance.id` included when the configuration names one.
- Zombie. In a configuration whose scenario names a zombie, one zombie member runs with the same image, identity and `group.id` as the other members, the baseline consumer settings and no `group.instance.id`, and its registration marker records the role `zombie`. It starts with the witness and the first subject instance and takes part in "Start order". For each message `Consume` returns, it appends a zombie-consumed row with its instance ID, row sequence number, partition, offset and time, does no processing, and then stores that message's offset. It writes partition-event, commit and consumer-error rows as every member does, and ends as "Stop and observation boundary" sets, with its completion receipt.
- Zombie class. A message that the ledger records as delivered and that the verifier consumed in the run window, with no processed row, at least one zombie-consumed row, and an observed group offset greater than its offset, is "consumed by a zombie", not "committed but never processed". A zombie-consumed row is never a processed row. The zombie's commit entries count in "Commit agreement" as every member's do. Each item plan's decision rules say how the count is judged.
- Fenced ending. In C14, in a configuration with an overlap, a `group.instance.id`, and neither a stop time nor a kill count, a subject instance to which `Consume` raises a fatal error, or whose error handler reports one (S52, S57), appends its consumer-error row with the fatal flag, consumes no further message, disposes its consumer without calling `Close`, and writes a fenced receipt as its last action. The fenced receipt holds the error code, the reason, the time of the fatal error and the time the receipt is written. After its fenced receipt the instance holds no partition. For these repeats a fenced receipt stands where ADR-020 reads a completion receipt for worker success. Everywhere else a fatal error keeps its present effect.
- Members. Amendment 1's "Members" bullet also covers each overlapping subject instance and the zombie. Amendment 1's "Takeover timing" applies to C02 as it does to C18 and C06.
- Configuration fidelity. In C02 and C07, every member's effective settings must match the selected configuration and the baseline. The zombie's must match the baseline, with no `group.instance.id`. Otherwise Amendment 1's "Configuration fidelity" applies.
- Invalid run. These conditions replace Amendment 1's conditions for these items; the decision's other conditions stay:
  - other than one witness, S subject instances and, when the scenario names a zombie, one zombie registered, with S equal to 1 when the scenario names none;
  - for a later subject instance that "Overlap" does not start, the workflow did not confirm that the previous subject instance's process had terminated before it started that instance;
  - with an overlap configured, the workflow did not confirm that the first subject instance's process was still running when it started the second;
  - with a kill count configured, a subject instance ended other than at its kill-intent row;
  - with a stop time configured, the first subject instance wrote a kill-intent row, a completion receipt or a fenced receipt, or ended without a stop-observed row; or a later subject instance ended without its completion receipt;
  - with neither configured, a subject instance wrote a kill-intent row, or ended without its completion receipt or, where "Fenced ending" applies, its fenced receipt;
  - a member to which "Fenced ending" does not apply wrote a fenced receipt;
  - the witness or the zombie ended without its completion receipt;
  - the zombie wrote a processed row, or another member wrote a zombie-consumed row;
  - a subject instance's registration marker records a shutdown mode other than the configuration's.

  Which subject instance was fenced, and whether both or neither were, decides no validity; each item plan's decision rules judge it.

*Consequences.*
- C07's overlap stands in for the broker-side half of a rolling update surge (K-22): a new member joins before the old one leaves. That overlapping Jobs look to the broker like a Deployment's surge is inference; the Deployment controller's behaviour is not tested.
- C14's overlap stands in for a Kubernetes Job started twice (K-08, S24). That the broker sees the same thing is inference; the double start itself is not caused.
- Which subject instance Event Hubs fences on a duplicate `group.instance.id`, if either, and with what error, is not verified. A smoke before the C14 plan is approved settles it ([decision 7461393530](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461393530), point 5). The rehearsal's local broker is Apache Kafka ([rehearsal](../operations/rehearsal.md)), so a rehearsal of C14 shows Apache Kafka's fencing, not Event Hubs'.
- That the member that stays learns of a rebalance at its next heartbeat on Event Hubs is not verified (inference from S58), and other group responses may start its rejoin earlier. The C02 plan states how its timeline and decision rules account for that.
- The worker, verifier, chart, workflow and scenario changes land in the #794 children. This amendment records the design before them; it does not claim they work.
```

### 3.3 ADR-019 item lists (`docs/adr/ADR-019.md` lines 22, 24 and 36)

Replace each of the three occurrences of:

```
C03, C10, C01, C18, C06 and C04
```

with:

```
C03, C10, C01, C18, C06, C04, C02, C07 and C14
```

### 3.4 Approval record (`docs/blueprint.md`, insert after line 16)

Line 16 is Amendment 1's approval record and line 17 is empty. Insert after line 16 one empty line, then this line, so line 17's empty line follows it:

```
ADR-022's amendment 2 for C02, C07 and C14, the ADR-019 references to those items, the C02 and K05 notes and the narrowed C07 and C14 rows in section 12, and sources S56 to S58 follow #794 [decision 7461393530](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461393530), adopted on #799 by [decision 7461414159](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/799#issuecomment-7461414159), and the #799 decisions that approve the adr022-amendment-2 plan. Hari's merge of this pull request records approval of them.
```

### 3.5 C02 note (`docs/blueprint.md`, insert after line 651)

Line 650 is the C19 row, line 651 is empty and line 652 is `**D. Topic management and capacity**`. Insert after line 651 this line, then one empty line:

```
**C02 note** ([#794 decision 7461393530](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461393530), points 3 and 7). C02 compares `heartbeat.interval.ms` 3000 with 10000, each with `session.timeout.ms` 30000 on every member, by the time the member that stays takes to hold a stopped member's partitions after a `Close` stop, and by rebalances and consumer errors in a steady run. Every other heartbeat value is not tested, because C02 runs two configurations. A heartbeat against a `session.timeout.ms` near its 6000 floor is not tested in C02, because C04 already ran a 6000 session timeout.
```

### 3.6 K05 note (`docs/blueprint.md`, insert after line 731)

Line 730 is the K10 row, line 731 is empty and line 732 is `**Folded into existing items** ...`. Insert after line 731 this line, then one empty line:

```
**K05 note** ([#794 decision 7461393530](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461393530), point 2). K05 is not part of the batch of C02, C07 and C14. Its form is decided after that batch. Its row above is unchanged.
```

### 3.7 C07 fold row (`docs/blueprint.md` line 745)

Replace the whole line:

```
| C07 | Rolling update surge with cooperative assignment (K-22); eager to cooperative migration: Confluent documents two rolling restarts with both assignors listed, which librdkafka v2.16.0 rejects, so the test question is which migration librdkafka permits and what it costs (K-26); Confluent.Kafka handler limits under cooperative rebalancing (K-27) |
```

with:

```
| C07 | Rolling update surge with cooperative assignment (K-22); eager to cooperative migration: Confluent documents two rolling restarts with both assignors listed, which librdkafka v2.16.0 rejects, so the test question is which migration librdkafka permits and what it costs (K-26); Confluent.Kafka handler limits under cooperative rebalancing (K-27). Narrowed for #794 ([decision 7461393530](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461393530), points 4 and 7): the broker-side half of a rolling update surge, a new member joining before the old one leaves, is tested with overlapping subject Jobs started by the workflow (K-22). The Deployment controller's half of K-22 (surge percentages, readiness) is not tested, because it needs a Deployment, which ADR-017 rejects for test workloads. Eager to cooperative migration (K-26) is not tested, because a mixed group would be a third configuration and librdkafka says cooperative and eager strategies must not be mixed (S6). Confluent.Kafka handler limits under cooperative rebalancing (K-27) are not tested, because the worker sets the `Action` handler variants, not the `Func` revoked and lost handler variants, which Confluent.Kafka says may not be specified when incremental rebalancing is in use (S56), so a run cannot exercise them |
```

### 3.8 C14 fold row (`docs/blueprint.md` line 748)

Replace the whole line:

```
| C14 | Job double start as a source of concurrent members (K-08, K-24) |
```

with:

```
| C14 | Job double start as a source of concurrent members (K-08, K-24). Narrowed for #794 ([decision 7461393530](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461393530), point 7): the consequence of a double start, two subject instances with the same `group.instance.id` running at once, is tested with overlapping subject Jobs started by the workflow (K-24). The cause, a Kubernetes Job started twice (K-08), is not tested, because it cannot be caused on cue. Fencing under the KIP-848 consumer protocol is not tested, because our namespace did not offer that protocol ([C08 result](../results/C08/2026-10-28.md)) |
```

### 3.9 Sources S56 to S58 (`docs/blueprint.md`, after line 898)

Line 898 is the S55 row, the last line of the file. Append these three lines, ending the file with one newline:

```
| S56 | Confluent.Kafka v2.16.0 [ConsumerBuilder.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/ConsumerBuilder.cs#L440-L462), `SetPartitionsAssignedHandler` XML documentation (eager and cooperative assignment), and [lines 534 to 546](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/ConsumerBuilder.cs#L534-L546), `SetPartitionsRevokedHandler` XML documentation (the `Func` variant under cooperative rebalancing), and [lines 625 to 643](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/ConsumerBuilder.cs#L625-L643), `SetPartitionsLostHandler` XML documentation (the `Func` variant under cooperative rebalancing) | tag v2.16.0, read 2026-12-06 |
| S57 | librdkafka v2.16.0 [INTRODUCTION.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/INTRODUCTION.md), section "Fatal consumer errors" | tag v2.16.0, read 2026-12-06 |
| S58 | Apache Kafka [CommonClientConfigs.java](https://github.com/apache/kafka/blob/57babd98dbd6c80b55d98790ec29f25ff88bc09e/clients/src/main/java/org/apache/kafka/clients/CommonClientConfigs.java#L216-L224), `HEARTBEAT_INTERVAL_MS_DOC` | commit 57babd98dbd6c80b55d98790ec29f25ff88bc09e, read 2026-12-06 |
```

## 4. Requirements

1. WHEN the pull request merges THEN `docs/adr/ADR-022.md` contains the 3.2 block exactly once, after Amendment 1's last consequence, and it is the end of the file.
2. WHEN a later C02, C07 or C14 child cites every-member settings, holdings, the overlap, the zombie, the zombie class, the fenced ending, members, takeover timing, fidelity or invalid-run conditions THEN Amendment 2's text (3.2) is the source.
3. WHEN ADR-022's decision line is read THEN it keeps its C03, C10, C01, C18, C06 and C04 authority and names C02, C07 and C14 with a pointer to Amendment 2 (3.1).
4. WHEN ADR-019's closed list, check 1 or its fidelity consequence is read for C02, C07 or C14 THEN each covers them as it covers C03, C10, C01, C18, C06 and C04 (3.3).
5. WHEN section 12 is read THEN the C07 and C14 fold rows keep their original text and add what is tested and what is not, with reasons, as decision 7461393530 points 4 and 7 set (3.7, 3.8); a C02 note states C02's tested comparison and the folds not tested, with reasons (3.5); and a K05 note records K05's disposition under point 2, with K05's row unchanged (3.6).
6. WHEN the status header is read THEN it records what this pull request adds and that Hari's merge approves it (3.4).
7. WHEN Amendment 2 or the fold rows cite S56 to S58 THEN each is a row in the sources table (3.9), and every S and ADR identifier in the changed files is defined (`npm run check:docs`, `docs:undefined-id`).
8. WHEN any line outside section 2's list differs from the base THEN the pull request is out of scope and check A8 fails.

## 5. Invariants and safety rules

- ADR-022's decision and Amendment 1 are unchanged for C03, C10, C01, C18, C06 and C04; Amendment 2 adds bullets that win only for C02, C07 and C14. ADR-012, ADR-013, ADR-017, ADR-020 and ADR-021 are unchanged.
- No verdict, expected outcome or `results/` file changes (AGENTS.md "Verdict integrity").
- No new inventory item, and no inventory row changes (AGENTS.md GOVERNANCE "Scope"). The C07 and C14 fold rows keep their original text and gain a narrowing note, as the C04, C06 and C18 rows did; C02 and K05 get notes after their tables, as D01 and G01 did.
- No configuration, workflow change, dispatch, smoke or expected outcome is approved by this text (authority 4, "What this does not decide"; authority 5).
- ASCII punctuation only, no em or en dashes (AGENTS.md "Writing standards").

## 6. Test map

The change is prose; there is no code. Each requirement maps to a scripted text check on the pull request head (section 8). This is not verifier work, so docs/agents/pull-requests.md's predicate coverage does not apply.

| Requirement | Check | Input | Literal expected value |
|---|---|---|---|
| 1, 2 | A1 | `docs/adr/ADR-022.md` | the 3.2 block occurs exactly once; the line before its first line is empty and the line before that starts `- The worker, verifier, chart, workflow and scenario changes land in the #597 children.`; the file ends with the block's last line and one newline |
| 3 | A2 | `docs/adr/ADR-022.md` | the 3.1 new text occurs once, at the end of the line that starts `**Decision.** Option 5, for repeats of C03, C10 and C01 only, under the`; the 3.1 old text occurs zero times |
| 4 | A3 | `docs/adr/ADR-019.md` | the 3.3 new text occurs 3 times, on the lines starting `- The verifier's checks are a closed list`, `  1. Configuration fidelity.` and `- Configuration fidelity covers producer settings`; the 3.3 old text occurs zero times |
| 5 | A4 | `docs/blueprint.md` | the 3.7 and 3.8 new rows each occur once and their old rows zero times; the 3.5 line occurs once, two lines after the line starting `| C19 |`; the 3.6 line occurs once, two lines after the line starting `| K10 |`; the line starting `| K05 |` is byte-identical to the base |
| 6 | A5 | `docs/blueprint.md` | the 3.4 line occurs once, and is line 18 of the file |
| 7 | A6 | `docs/blueprint.md` | the three 3.9 rows occur once each, in order, as the last three lines; the file ends with one newline |
| 7 | A7 | `npm run check:docs` output | no warning in `docs/adr/ADR-019.md`, `docs/adr/ADR-022.md` or `docs/blueprint.md` |
| 8 | A8 | the base files and the head files | applying 3.1 to 3.9 to the three base files by script gives the three head files byte for byte |
| 8 | A9 | `git diff --name-only origin/main...HEAD` | exactly `docs/adr/ADR-019.md`, `docs/adr/ADR-022.md` and `docs/blueprint.md` |
| style | A10 | added lines | no byte outside printable ASCII, tab and newline |

Existing tests: no test asserts on the wording of these three files. `scripts/docs-rules.mjs` reads the blueprint's ADR and source definitions; A7 runs it. The plan adds no code check, so the plan-pr standing fixture rule (plan rule 2) has no case.

## 7. Deployment assumptions

None for this pull request: the change is prose, and no deployed component is involved. The amendment names deployment questions for later children (which member Event Hubs fences; that the member that stays learns of a rebalance at its next heartbeat; that overlapping Jobs look to the broker like a surge or a double start; how other group responses affect the takeover). Each is settled, or published as inference, in its child, as section 1 states. No check here relies on any of them, so plan rule 3 has no case.

## 8. Acceptance commands

Run on the pull request branch before the cold review.

1. A1 to A6 and A10: one script that reads the three files, counts each literal of section 3 by exact string match and checks the stated positions, printing `PASS <id>` or `FAIL <id>: <reason>`. Evidence: seven `PASS` lines and exit status 0.
2. A8: a script that applies 3.1 to 3.9 to `git show origin/main:<file>` for the three files and compares each with the head file. Evidence: `identical` for each file. In this planning session the same application was run in a scratch worktree of the base: `git diff --stat` printed `3 files changed, 56 insertions(+), 6 deletions(-)`.
3. A9: `git fetch origin main && git diff --name-only origin/main...HEAD`. Evidence: the printed list.
4. A7: `npm run check:docs`. Evidence: the summary line and no warning in the three files. On the base, and with 3.1 to 3.9 applied in this session's scratch worktree, it reported the same 5 warnings, none in the three files.
5. Verification gates (docs/agents/pull-requests.md "Verification gates"): steps 1 and 3 do not apply, because no file under `src/`, `tests/` or the other paths of its last paragraph changes. Step 2, the cold review under rule 8, applies. Step 4, the hosted required checks on the final head, runs as section 10 (d) describes.

## 9. Sources

External behaviour (plan rule 1). Tools: `curl` of raw GitHub files at the pinned tag or commit for 1 to 4, read in this session on 2026-12-06, and the Microsoft Learn documentation fetch tool for 5.

1. Confluent.Kafka v2.16.0 [ConsumerBuilder.cs lines 440 to 462](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/ConsumerBuilder.cs#L440-L462): "Kafka supports two rebalance protocols: EAGER (range and roundrobin assignors) and COOPERATIVE (incremental) (cooperative-sticky assignor)"; under cooperative rebalancing "These partitions are an incremental assignment - are in addition to those already being consumed from". [Lines 534 to 546](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/ConsumerBuilder.cs#L534-L546): "The Func partitions revoked handler variant is not supported in the incremental rebalancing (COOPERATIVE) case." [Lines 625 to 643](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/ConsumerBuilder.cs#L625-L643), `SetPartitionsLostHandler`: "This partitions lost handler variant may not be specified when incremental rebalancing is in use" (lines 632 to 633); lines 543 to 544 say the same of the revoked variant. Becomes S56.
2. librdkafka v2.16.0 [INTRODUCTION.md lines 1693 to 1697](https://github.com/confluentinc/librdkafka/blob/v2.16.0/INTRODUCTION.md?plain=1#L1693-L1697), "Static consumer groups" (already S53): "If a new consumer joins the group with same `group.instance.id` as an existing consumer, the existing consumer will be fenced and raise a fatal error." [Lines 2393 to 2412](https://github.com/confluentinc/librdkafka/blob/v2.16.0/INTRODUCTION.md?plain=1#L2393-L2412), "Fatal consumer errors": the fatal error is propagated through `error_cb` and the poll result; "The consumer will automatically stop consuming when a fatal error has occurred"; "the application should simply destroy the consumer instance and terminate the application since it has been replaced by a newer instance". Becomes S57.
3. librdkafka v2.16.0 [CONFIGURATION.md lines 130 and 132](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md?plain=1#L130-L132) (already S6): `partition.assignment.strategy` default `range,roundrobin`, "Cooperative and non-cooperative (eager)strategies must not be mixed"; `heartbeat.interval.ms` default 3000, "Group session keepalive heartbeat interval".
4. Apache Kafka [CommonClientConfigs.java lines 216 to 224](https://github.com/apache/kafka/blob/57babd98dbd6c80b55d98790ec29f25ff88bc09e/clients/src/main/java/org/apache/kafka/clients/CommonClientConfigs.java#L216-L224), at commit 57babd98dbd6c80b55d98790ec29f25ff88bc09e (the commit the proposal cites): heartbeats are used "to facilitate rebalancing when new consumers join or leave the group"; the value "typically should be set no higher than 1/3 of that value". Becomes S58.
5. [Apache Kafka client configurations for Azure Event Hubs](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-configurations) (blueprint S1), fetched 2026-12-06: librdkafka consumer table, `heartbeat.interval.ms` default 3000, recommended "3000 (keep default)", note "Don't change this value"; `session.timeout.ms` recommended 30000, constraint 6000 to 300000 (the page writes an en dash); troubleshooting row "Not receiving all data from all partitions", likely cause "Zombie consumer application running in your environment with the same `group.id`", solution "Isolate and kill the zombie application".
6. Kubernetes [Jobs](https://kubernetes.io/docs/concepts/workloads/controllers/job/) (blueprint S24, also cited by ADR-017 line 19), kubernetes/website at ee8a16e892f40c5da58832f70c85c5cc31f852ca, `job.md` lines 487 to 489: "the same program may sometimes be started twice".

Repository, at e34c3494dcbe39161a61c0dae24fb7153b0af0f6:

7. `docs/adr/ADR-022.md` lines 16, 64 to 105 (Amendment 1); `docs/adr/ADR-019.md` lines 22, 24, 36; `docs/adr/ADR-020.md` lines 19 and 20; `docs/blueprint.md` lines 14 to 16, 261 to 263, 633, 638, 645, 650 to 652, 725, 730 to 732, 745, 748, 840 to 898.
8. `src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs` lines 154 to 158: holdings are replaced by each assigned row and reduced by every other partition-event row; the basis of "Holdings".
9. `src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs` line 56 (`consumer_fatal_error`) and lines 232 to 240 (a fatal `ConsumeException` is rethrown): the basis of the context's fifth point.
10. `src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingHandlers.cs` lines 8 to 13 and 23 to 25: the revoked and lost handlers are `Action` delegates; the basis of the K-27 reason.
11. `src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` lines 147 to 152: baseline `partition.assignment.strategy` `range,roundrobin`, `session.timeout.ms` 30000, `heartbeat.interval.ms` 3000.
12. `scenarios/C04/scenario.yaml` line 14: `session.timeout.ms: 6000`; the basis of the C02 note's last sentence.
13. `results/C08/2026-10-28.md` line 1: "Not supported on our Event Hubs Premium namespace: C08 KIP-848 subscribe"; the basis of the C14 row's KIP-848 reason.
14. `docs/operations/rehearsal.md` line 135: "the local broker is Apache Kafka".
15. `.github/CODEOWNERS` line 5; `scripts/docs-rules.mjs` lines 26 to 54 and 57 to 89.

## 10. Plan-check questions (factory.md "Item lifecycle" step 1)

(a) Steps whose effort scales with a number unknown at planning time: none. The pull request changes nine pinned places in three files.

(b) Where the plan goes beyond its authority. Authority 4 decides points 1 to 7 but no ADR or blueprint text, and the issue body reserves every protocol sequence, failure name, invalid-run condition and verdict rule to Hari. Revision 1 carried every other design point of 3.2 as a recommendation and asked it in section 11; authority 9 adopts each as recommended, with the check fixes. The fold rows and notes (3.5 to 3.8) follow points 2, 3, 4 and 7 of authority 4 and the proposal's narrowing table, which point 7 adopts, and question 11 as authority 9 answers it. The plan is stricter than none of its authorities.

(c) Tests or checks that depend on code, data or behaviour neither on `main` nor in this pull request: none. Every check in section 6 reads only the base and head text of the three files, and A7 runs `scripts/docs-rules.mjs` on `main`. The amendment describes behaviour that later children implement and test.

(d) Routes. The plan's goal is reached when the pull request merges; no later step on `main` must accept it. The routes are its required status checks, all in `.github/workflows/dotnet-verification.yml` on e34c3494dcbe39161a61c0dae24fb7153b0af0f6 (required set: docs/agents/factory-implementation.md line 51), and the script of acceptance command 4:
- Docs skip gate: `scripts/docs-skip-gate.py` lines 136 to 138 classify a path under `docs/` ending `.md`, outside `docs/operations/workflows/`, as documentation, so all three files make the change docs-only.
- `.NET verification` (workflow lines 234 to 314): its build and test jobs are skipped when `docs_only` is `true` (lines 38, 133, 150, 215, 220, 294, 299), and the job itself runs with `if: always()`. Two of its steps run whatever `docs_only` is: "Reject weakened mutation gate inputs" (lines 251 to 260, `scripts/mutation-gate-inputs.py`, which compares only files under `tests/Parchwell.Verifier.Tests/`) and "Check verifier tests against main" (lines 262 to 265, `scripts/check-verifier-tests.py`, paths `tests/Parchwell.Verifier*`). This pull request changes none of those paths, so both accept it.
- `Lifecycle verification` (lines 315 to 330): requires a passing scope gate and reports a docs-only skip.
- `Codex review gate` (line 390 onward): runs on `pull_request` and `merge_group`; it judges Codex's review, which is a judgement, not a route.
- `npm run check:docs`: `scripts/docs-rules.mjs` lines 57 to 89 require every `S<n>` and `ADR-<NNN>` in prose to be defined; 3.9 defines S56 to S58, and the scratch run in section 8 showed no warning in the three files.
Whether a docs-only head passes `.NET verification` and `Lifecycle verification` end to end is shown by their sources above, not by a run; the merge queue runs them.

## 11. Open questions for Hari

None. The twelve questions of revision 1 are answered by #799 [decision 7461717882](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/799#issuecomment-7461717882) point 1, each as recommended, and the revision 1 check's findings 2 to 5 by its points 2 to 5.

## 11a. Answered questions (record)

The questions as revision 1 asked them. Each recommended answer was adopted by decision 7461717882 point 1. Question 7's fenced ending is narrowed under its point 4 and gains the ADR-020 sentence under point 6; question 4's overlap gains the two-instance sentence under point 6.

1. Placement. Recommended: one "Amendment 2: C02, C07 and C14" block after Amendment 1, whose bullets win for those items, and a pointer in the decision line (3.1, 3.2); ADR-022's title and index entry unchanged. Alternative: a separate ADR for the three items, at the cost of a third place a reader must combine.
2. Group settings. Recommended: in C02 and C07 every member, the witness included, runs the configuration's consumer settings; in C14 the witness keeps the baseline ("Group settings", "Configuration fidelity"). Alternative: only the subject runs the configuration in C02, which leaves the takeover timed on a baseline witness and, in C07, mixes eager and cooperative members, which librdkafka says must not be mixed.
3. Holdings. Recommended: under `cooperative-sticky` an assigned row adds partitions; under eager it replaces them; a revoked or lost row removes them under either; every holdings rule reads them this way. Alternative: leave the rule to the C07 plan, which would then change a rule ADR-022 governs.
4. Overlap. Recommended: the scenario names an overlap start time J; the workflow starts the second subject instance J seconds after the start line while the first still runs; with a stop time T as well, T is later than J; at most two instances run at once; the run is invalid when the workflow did not confirm that the first instance was still running at that start. Alternative: base validity on member timestamps, which compares clocks of different pods.
5. Zombie. Recommended: one zombie member from the start, same image, identity and `group.id`, baseline settings, no `group.instance.id`, role `zombie`, part of "Start order"; for each consumed message it appends a zombie-consumed row, does no processing and then stores the offset; it ends with its completion receipt. Alternatives: the zombie joins at a declared time after the start line; or it keeps the default auto offset store, so offsets are stored before its row.
6. Zombie class. Recommended: a delivered message with no processed row, at least one zombie-consumed row and an observed group offset beyond it is "consumed by a zombie", not "committed but never processed", and the zombie's commits count in "Commit agreement". Alternative: count such messages as "committed but never processed", which ADR-022 calls consumer loss and would publish Microsoft's zombie symptom as loss.
7. Fenced ending. Recommended: only in C14 with an overlap and a `group.instance.id`; on a fatal error from `Consume` or the error handler, the instance writes its fatal consumer-error row, consumes no more, disposes its consumer without `Close` (S57: "simply destroy the consumer instance"), and writes a fenced receipt with code, reason, error time and write time; it then holds no partition; elsewhere a fatal error keeps its present effect. Alternative: call `Close` before `Dispose`, which librdkafka says returns the fatal error again (S57).
8. Takeover timing for C02. Recommended: Amendment 1's "Takeover timing" applies to C02 as to C18 and C06. Alternative: C02's plan defines its own timing under ADR-019's closed list.
9. Invalid-run conditions. Recommended: the ten conditions of 3.2 "Invalid run", which replace Amendment 1's conditions for these items, with no new failure name; which instance was fenced decides no validity. Alternative: a named incomplete reason for an overlap the workflow could not confirm, like Amendment 1's `consumer_stop_receipt_missing`.
10. Names. Recommended: the row and receipt names in prose ("zombie-consumed row", "fenced receipt", role `zombie`); each child pins its record format, as the #597 children did for the stop-observed row and stop receipt. Alternative: pin JSON field names here.
11. Section 12 text. Recommended: the C07 and C14 rows keep their text and add what is tested and what is not, with reasons (3.7, 3.8); C02 and K05, which have no fold row, get notes after their tables (3.5, 3.6), as D01 and G01 did; K05's row is unchanged. Alternative: add C02 and K05 rows to "Folded into existing items", which lists catalogue folds only.
12. New sources. Recommended: S56 (Confluent.Kafka assignment handlers), S57 (librdkafka "Fatal consumer errors") and S58 (Apache Kafka heartbeat documentation), with S1, S6, S24 and S53 reused. Alternative: drop S58 and the Apache Kafka sentence, so the context gives no reason for 10000 beyond decision 7461393530 point 3.

## 12. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it would need to change any literal in section 3, any requirement or the file scope, or when a check in section 6 cannot pass on the pinned text.

## 13. Size estimate

Estimate, 2026-12-06, recomputed for revision 2, from applying the section 3 literals of this revision to the base by script in a scratch worktree and reading `git diff --stat`: 56 added and 6 removed lines across 3 files (`docs/adr/ADR-022.md` 42 added, 1 removed; `docs/adr/ADR-019.md` 3 and 3; `docs/blueprint.md` 11 added, 2 removed, as counted by `git diff --numstat`). Size is reported, not enforced.
