# Plan: ADR-022 amendment 4 for C09 (adr022-amendment-4)

Issue: [#1065](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1065), child of [#1061](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061), split entry 3. Plan name: `adr022-amendment-4`. This is the contract-grade plan for one pull request.

Revision 3. Base: `main` at 03018d5b32483dd1dfa92b47d0f33dddd1443693. Line numbers below are on that commit.

The pull request adds the design that C09 (offset commit throttling) needs to ADR-022, before any C09 harness work. It changes prose only, and section 3 pins every changed word. Hari decided each protocol sequence, failure name, invalid-run condition and verdict rule in [decision 8148360020](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1065#issuecomment-8148360020); section 3 carries those answers, and section 11 maps each one to its text.

Two findings shaped the design:

- **A plain rate check would give the wrong answer.** The explicit commit call blocks until its result arrives. If Event Hubs enforces the limit by delaying the response, the measured rate drops to the limit, and a check for "more than 2 per second" says that the limit was never tested. The design therefore has three rate states, not two.
- **A backlog at the stop can make every repeat incomplete.** Where a partition had no committed offset when it changed hands in C18, the other member's first message there came after the messages the group had not processed ([results/C18/2026-11-29.md](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/03018d5b32483dd1dfa92b47d0f33dddd1443693/results/C18/2026-11-29.md) line 13). A C09 member that is stopped with a backlog can leave partitions in that state. The design makes the load commit on every loaded partition first.

## Changes since revision 2

Revision 2 is at commit f20a5fccae33291bdb940cbf4b3482937858d000. Its [plan check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1065#issuecomment-8147954600) reported three blocking findings. Hari then answered its 16 questions as recommended, with changes A to D ([decision 8148360020](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1065#issuecomment-8148360020)). The changes alter verdict and failure-name rules, so this revision needs a new check, which that decision allows.

1. Change A (finding 1): a statistics report that covers at least one stretch of over-limit commits is enough, and the result says up to what time it covers. A repeat in which no member had such a stretch now gets `unavailable`.
2. Change B (finding 2): the reasons that the verifier contract already sets for a stop repeat come before the new ones, so `consumer_stop_before_processing` wins over `consumer_last_commit_unavailable`.
3. Change C: `demand_above_limit` opens the gate to the full dispatch only from a set of 21 calls with no call for another partition between them.
4. Change D: a throttle time that was not recorded is `none recorded`, never 0. A new bullet, "Meaning of `none recorded`", sets what the result may say about it.
5. Section 11 has no open question left (finding 3). The amendment header, the approval record and the C09 row cite the decision.
6. Non-blocking findings: offset fetch and leave-group responses are named as other sources of the `GroupCoordinator` statistic; the consequences say why the gate is stricter than the state; the reading list has the verifier's judgement and contract.
7. Section 12 gives the C09 plan two duties that changes C and D create: showing whether a set was uninterrupted, and evidence of the OffsetCommit version in the published run, not only in the smoke.

## 1. Goal and authority

Goal: C09's harness work can be planned with no design question left open. The issue's binding sections, quoted:

> ## Outcome
>
> The design authority states how C09's evidence is recorded, judged and rejected, so that C09's harness work can be planned without a design question left open.
>
> ## Acceptance criteria
>
> - The design covers both configurations, the explicit commit record, the shutdown of each configuration and the invalid-run conditions.
> - It says how a repeat proves that its commit rate exceeded the limit, and what the repeat counts as when it did not.
> - It says what is published if the limit is exceeded and the client sees nothing.
> - It lists what C09 does not test, including the 1 MB log size limit.
> - The rules for items that ADR-022 already covers are unchanged.
> - It adds nothing for H02 and no item from the inventory's deferred list.
> - It contains no expected outcome or verdict for C09.
> - Hari has approved each protocol sequence, failure name, invalid-run condition and verdict rule in it.

Authorities, in creation order, each read in full on 2026-12-28:

1. #1065 body: `Parent items: #1061`, `Split entry: 3`, `Predecessor PRs: none`.
2. #1061 [decision 8143867528](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8143867528), points 1 and 2: C09 is in the batch; one dispatch of two configurations, baseline auto-commit and an explicit commit after each message, both with a shutdown, so K-56 is covered; the two-configuration limit is not lifted.
3. #1061 [decision 8147126914](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8147126914), points 1 and 3: B09 and C05 first, then this amendment, then C09; H02 is on hold.
4. #1065 [decision 8147203607](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1065#issuecomment-8147203607): adopts those points of authorities 2 and 3 for this issue, and keeps expected outcome, hypotheses, decision rules, verdict, dispatches, spend and protected-path merges with Hari.
5. #1065 [decision 8148360020](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1065#issuecomment-8148360020): answers the 16 questions of revision 2 as recommended, with the recommended text of changes A, B and C in the [planning session's request](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1065#issuecomment-8147972441) and the recommended option of change D in the [control session's request](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1065#issuecomment-8147989996). It does not approve the plan.

`python3 scripts/decision-log.py --issue 1065 --issue 1061` listed these decisions and no other. No decision names a workflow run, so none needs a thumbs-up.

Evidence, not authority: [proposal revision 1](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8143762851). Its C09 section is the source of the two-configuration table and the risks. Its smoke condition, that the smoke must show more than 2 calls per second before the full dispatch, is settled by authority 5, change C, in a different form (section 10, answer (b)).

Order: authority 3 puts B09 and C05 planning first. Both plans were posted before this one ([control action 8147491236](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8147491236)).

Approval route: the plan is reserved to Hari (docs/agents/factory-control.md "Plan approval", reserved items 1 and 2). `ready-for-agent` is not on #1061 yet, so implementation may not start ([request 8147144397](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8147144397)). Hari merges the pull request, because `/docs/` is protected (`.github/CODEOWNERS` line 5).

Downstream route: this pull request unblocks the C09 plan (#1066). It is not a verdict. Section 12 lists what the C09 plan must settle.

## 2. Scope

Files the pull request may change:

- `docs/adr/ADR-022.md`: the decision line (line 16) and the end of the file (after line 182).
- `docs/adr/ADR-019.md`: the three item lists (lines 22, 24 and 36).
- `docs/adr/review-map.md`: the rows of records 019 and 022.
- `docs/blueprint.md`: one approval record in the status header, the C09 row of "Folded into existing items" (line 770), and sources S72 and S73 at the end of the sources table.

Must not change: any other line of those files; every other file. This includes `docs/adr/ADR-005.md` (the baseline stays auto-commit), `docs/adr/ADR-020.md` (its text already covers the workflow stop, and C09 adds no signal and no process), the C09 inventory row (line 652), `scenarios/`, `results/`, `src/`, `tests/`, `infra/`, `charts/`, `scripts/` and `.github/`.

## 3. External contracts

"Replace, once" means the anchor text occurs exactly once in the file at the base; replace it with the second block. "Insert after the line starting" means exactly one line starts with the first block; insert the second block directly after that line. "Append" means add the block at the end of the file. Blocks keep their exact bytes; the fences are not part of them. A first empty line in a block is part of it. Every file ends with one newline.

### 3.1 Decision line (`docs/adr/ADR-022.md`)

Replace, once:

```
; and for repeats of K02, K03-consumer and K04 as "Amendment 3: K02, K03-consumer and K04" below sets.
```

with:

```
; for repeats of K02, K03-consumer and K04 as "Amendment 3: K02, K03-consumer and K04" below sets; and for repeats of C09 as "Amendment 4: C09" below sets.
```

### 3.2 Amendment 4 (`docs/adr/ADR-022.md`)

Append:

```

**Amendment 4: C09.** Under [#1061 decisions 8143867528](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8143867528) and [8147126914](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8147126914), adopted on #1065 by [decision 8147203607](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1065#issuecomment-8147203607); its rules follow [#1065 decision 8148360020](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1065#issuecomment-8148360020). For repeats of C09 the decision above and "Amendment 1: C18, C06 and C04" apply with the changes below; where they differ, these bullets win for C09. "Amendment 2: C02, C07 and C14" and "Amendment 3: K02, K03-consumer and K04" do not apply to it. Every other item is unchanged.

*Context.* C09 asks what a consumer sees when it commits after every message and goes over the offset commit limit, and what happens to its last commit when it is stopped. It has two configurations. C0 is the baseline: auto-commit every 5000 ms of offsets stored after processing (ADR-005). C1 sets `enable.auto.commit` to `false` and commits explicitly after each message. The decision and Amendment 1 leave four things open that C09 needs: when a member makes an explicit commit and what it does when one fails; how a repeat shows that it went over the limit; where a throttle time would appear; and how a repeat is classed when a slow commit outlasts the stop.

Microsoft states: "Offset commits are throttled to 2 calls/second per partition with a maximum internal log size of 1 MB" (Fact: S2). It gives no averaging interval, and does not say whether the client gets a delay, an error or nothing. The same page says that throttled produce and fetch responses carry the delay in `throttle_time_ms` (Fact: S2); it does not say so for commits. `Commit` of a consume result commits that message's offset plus 1, takes no timeout, and raises an exception when the request or the partition fails (Fact: S73). Confluent.Kafka waits for the result of `Commit` without a time limit (Fact: S50). librdkafka can also send a commit again by itself after some errors (Fact: S72). It reads the throttle time of an OffsetCommit response of version 3 or later and adds a value above 0 to the `throttle` statistic of the broker handle that sent the request, and it sends commits on a separate handle named `GroupCoordinator`; heartbeat, join, sync, offset fetch and leave-group responses feed the same statistic of that handle (Fact: S72). It can use OffsetCommit versions 0 to 9 (Fact: S72). Which version it uses with Event Hubs is not known yet. The handler that reports automatic commits is not called for explicit ones (Fact: S50). `Close` commits offsets if auto-commit is enabled (Fact: S52).

*Options considered.*
1. Call the limit exceeded only when the measured rate is above 2 calls per second. The commit call blocks. If the service delays its response, the measured rate falls to the limit, and the repeat would look as if it never reached it.
2. Commit asynchronously, so that a delay cannot slow the calls. It tests a different client pattern, not a commit after each message.
3. Record the start and end of every explicit commit, and judge both the measured rate and the rate that the member would have reached without the time it spent in commit calls.

*Decision.* Option 3.
- Group settings. In C1 every member, the witness included, runs `enable.auto.commit` `false` and commits explicitly. In C0 every member runs the baseline. The two configurations differ in nothing else.
- Explicit commit. In C1 a member handles each message in this order: it processes the message, appends the processed row, calls the synchronous `Commit` for that message, and appends one commit row. It does not call `StoreOffset`. It consumes the next message only after the commit row is appended. The commit row is the explicit commit row that "Record" above allows, and also holds the start and end times of the call.
- Failed commit. A commit that raises a non-fatal exception gets its commit row with the error, and the member goes on to the next message. The harness does not retry it. The commit of a later message on the same partition covers its offset. A fatal error keeps its present effect.
- Commit rate. The verifier judges the rate of each C1 repeat from the explicit commit rows, for one member and one partition at a time, by that member's own clock. The limit is 2 calls per second per partition (S2). The interval of 10 s is a policy value, not a measurement. The repeat has the first state that applies:
  - `above_limit`: some member had 21 or more successful commit calls for one partition that started and ended within one interval of 10 s. This state, and only this one, proves that the commit rate exceeded the limit.
  - `demand_above_limit`: some member made 21 commit calls for one partition, failed calls included, with no other call of its own for that partition between them, and spent at most 10 s outside commit calls from the start of the first to the end of the last. Calls for other partitions may fall between the 21. The time outside commit calls is the elapsed time less the duration of every commit call the member made in it, for any partition. The member asked for more than the limit, and the commit calls held it back or failed. This does not prove that the service throttled it.
  - `not_reached`: neither. The repeat is incomplete with reason `consumer_commit_rate_not_reached`. It says nothing about the limit.
- Published rate. For each C1 repeat the verifier gives its rate state, and the largest number of successful calls in any 10 s for one member and one partition. C0 has no rate state.
- What the client saw. For each C1 repeat the verifier gives three things: the count of failed explicit commits by error code; the median and the largest duration of an explicit commit call; and the throttle time. The throttle time is the largest value in the commit-statistics rows of both members when that is above 0; otherwise it is `none recorded` when those rows cover the calls, as "Commit-statistics rows" below sets, and `unavailable` when they do not. It is never 0. No duration counts as throttling on its own. Each item plan's decision rules say how the three are judged.
- Meaning of `none recorded`. The client adds a throttle time to the statistic only when it is above 0 (Fact: S72). The published result therefore says that the client recorded no throttle time above 0, and that this is not a measured zero. It says that the service returned no throttle time above 0 only when the run's evidence shows OffsetCommit version 3 or later, and only for the calls that the reports cover. When that evidence shows a lower version, the result says that the client could not have seen a throttle time for a commit. When it shows no version, the result says that whether the client could have seen one is not known.
- Limit exceeded and nothing seen. A complete, valid repeat with the state `above_limit`, no failed commit and a throttle time of `none recorded` is a result. It is published as: the client committed faster than the documented limit, at the measured rate, got no error and recorded no throttle time above 0, with the statements that "Meaning of `none recorded`" above requires. When the throttle time is `unavailable` instead, it is published as: the client got no error, and whether it got a throttle time is not known. The commit durations are published beside either. Neither is reported as untested or incomplete.
- Commit-statistics rows. In both configurations each member appends one commit-statistics row for each librdkafka statistics callback it receives before `Close` returns, with its instance ID, row sequence number and time. The row holds the report's own `time`, and for the `GroupCoordinator` handle only, the count of OffsetCommit requests sent and the largest value and the sample count of the `throttle` window (Fact: S72). A report without that handle gives a row with those three values null. The row never holds a host name. These rows decide no validity on their own. The rows cover the calls when at least one member had a set of 21 calls meeting the repeat's rate state, and every member that had one has a row with those values whose report `time` is at or after the end of the last call of at least one such set. The published result gives the `time` of each such member's last report, and says that the throttle time does not cover later calls. The report `time` is in whole seconds, rounded down, so such a report was built after the call ended. A window whose sample count is 0 recorded no throttle time, and its largest value of 0 is not a measurement.
- Stop. Both configurations name the same stop time and the shutdown mode `close`, under Amendment 1's "Stop". In C0 the last commit is the one that `Close` makes. In C1 it is the explicit commit of the message in progress, made before the stop-observed row; the member then calls `Close` and makes no further commit, because that would commit the same offset again only to create evidence.
- Last commit. For each partition that the subject held when it observed the stop and on which it had processed a message, the verifier gives the subject's highest processed offset, its highest successfully committed offset, and the number of messages it had processed at or above that committed offset. In C1 it also gives the duration of the last explicit commit, and the number of successful commits for that partition in the 10 s before the stop-observed row. When that number is 20 or less, the published result says that the last commit was not made while the subject was over the limit. When no such partition exists, in either configuration, the repeat is incomplete with reason `consumer_last_commit_unavailable`.
- Unfinished commit at the stop. In C1, when the workflow deleted the subject's pod and the subject ended with a processed row that has no commit row as its last row, the repeat is incomplete with reason `consumer_commit_unresolved_at_stop`, not invalid. A commit that outlasts the termination grace is something C09 may observe, not a harness fault. The number of such repeats is published.
- Load. The item plan sets one load for both configurations. The load puts messages on partitions of both members. Before the stop time, each member has a successful commit on every partition it holds that carries messages. At the stop time the subject has a backlog. The load is sized so that a member whose every commit call takes 500 ms, the pace of 2 calls per second, still finishes before its window and the completion deadline end. The item plan sizes it from a smoke, and says how the load reaches both members, because this contract does not fix which member gets which partition. No full C09 dispatch starts until a smoke repeat of C1 has the state `above_limit`, or has the state `demand_above_limit` from a set of 21 calls with no call for another partition between them.
- Slow commits. A C1 repeat that is incomplete with reason `consumer_commit_frontier_short` or `consumer_completion_deadline` still has its commit rate and "What the client saw" published, as diagnostics of an incomplete repeat. They support no verdict.
- Order of incomplete reasons. When more than one applies, the repeat gets the first of: `consumer_commit_unresolved_at_stop`; a reason that the verifier contract already sets for a stop repeat, `consumer_record_unavailable` and `consumer_stop_before_processing` included; `consumer_commit_rate_not_reached`; `consumer_last_commit_unavailable`. The last one is therefore left for a subject that processed messages, but none on a partition it still held at the stop. An invalid-run condition still comes before all of them.
- Configuration fidelity. Every member's effective settings must match the selected configuration and the baseline.
- Invalid run. These conditions add to Amendment 1's conditions for C09, each with reason `consumer_explicit_commit_record_invalid`, except that "Unfinished commit at the stop" replaces "ended without a stop-observed row" for a subject that ended that way:
  - in C1, a processed row is not directly followed, among the member's processed, explicit commit and stop-observed rows, by one explicit commit row for that message's partition and its offset plus 1; the subject's last processed row under "Unfinished commit at the stop" is exempt;
  - in C1, an explicit commit row follows no such processed row, or its end time is before its start time;
  - in C0, a member wrote an explicit commit row.

  In C1 a commit row whose source is the automatic callback decides no validity. It would show that the client committed by itself with auto-commit off, and the item plan's decision rules judge it.

*Consequences.*
- C09 does not test: the 1 MB internal log size; asynchronous commits, or a commit after every several messages; C0's shutdown while over the limit, because one commit from `Close` cannot exceed 2 calls per second (inference); a shutdown without `Close`; several consumer groups that commit to the same partition; or an Event Hubs tier other than the one the run uses.
- A successful call shows that the service answered at least one commit request. The rows do not count the requests that librdkafka sent again by itself, so the measured rate is a lower bound on requests (inference from S72). The OffsetCommit request count in the commit-statistics rows is per broker handle, not per partition.
- The 10 s interval is our choice, because Microsoft gives none. A service that allows a longer burst than 10 s could show the state `above_limit` with nothing seen and still throttle a longer run. The published result names the interval.
- `demand_above_limit` can also come from commit calls that are slow for another reason, or from ordinary commits spread over many partitions, because it leaves out the time spent in commits for other partitions. That is why the gate in "Load" accepts it only from an uninterrupted set. Only a throttle time above 0, or an error that says so, points to throttling.
- A throttle time above 0 on the `GroupCoordinator` handle can come from a heartbeat, join, sync, offset fetch or leave-group response instead of a commit. The statistics do not separate them (inference from S72), so the published result says that the coordinator returned a throttle time, not that a commit did.
- A throttle time that arrives after a member's last statistics report is not recorded. The baseline callback interval is 15000 ms, and a subject that commits until its stop closes soon after its last commit, so its last commits are usually not covered (inference). This is why the published result gives the time of the last report.
- In C1 each message costs two appends and one commit in sequence, and one member commits one message at a time across all its partitions. The rate per partition therefore depends on how few partitions carry the load (inference). No rate is measured yet; the smoke measures it.
- A partition with no committed offset when the subject stops can leave the witness at the end of that partition, because `auto.offset.reset` is `latest` (inference from S6; the C18 result reports the same pattern). The witness then has nothing to commit there, and the repeat is incomplete with reason `consumer_commit_frontier_short`. This is why "Load" needs a commit on every loaded partition before the stop.
- A commit that the service applied but whose response was lost can make a repeat invalid with reason `consumer_commit_record_disagreement`, as for the items above.
- The worker, verifier, chart, workflow and scenario changes land with C09 (#1066). This amendment records the design before them; it does not claim they work.
```

### 3.3 Closed list (`docs/adr/ADR-019.md`)

Replace, once:

```
K02, K03-consumer and K04, that source category also includes
```

with:

```
K02, K03-consumer, K04 and C09, that source category also includes
```

### 3.4 Check 1 (`docs/adr/ADR-019.md`)

Replace, once:

```
K02, K03-consumer and K04, it also covers
```

with:

```
K02, K03-consumer, K04 and C09, it also covers
```

### 3.5 Fidelity consequence (`docs/adr/ADR-019.md`)

Replace, once:

```
K02, K03-consumer and K04 also the consumer members' settings (ADR-022)
```

with:

```
K02, K03-consumer, K04 and C09 also the consumer members' settings (ADR-022)
```

### 3.6 Approval record (`docs/blueprint.md`)

Insert after the line starting:

```
The K03 note in section 12 and the ADR-024 and ADR-019 text on K03-heap-limit follow 
```

this block:

```

ADR-022's amendment 4 for C09, the ADR-019 references to it, the narrowed C09 row in section 12's "Folded into existing items", and sources S72 and S73 follow the #1061 decisions [8143867528](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8143867528) and [8147126914](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8147126914), adopted on #1065 by [decision 8147203607](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1065#issuecomment-8147203607), [decision 8148360020](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1065#issuecomment-8148360020) on its rules, and the #1065 approval of the adr022-amendment-4 plan. Hari's merge of its pull request records approval of them.
```

### 3.7 C09 row (`docs/blueprint.md`)

Replace, once:

```
with auto-commit on (`Close` commits) and off (explicit commit) as separate configurations (K-56) |
```

with:

```
with auto-commit on (`Close` commits) and off (explicit commit) as separate configurations (K-56). Narrowed for #1061 ([decision 8143867528](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8143867528), point 2, for the two configurations; [#1065 decision 8148360020](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1065#issuecomment-8148360020), point 1, for the parts not tested): only the explicit-commit configuration is driven over the limit; the shutdown with auto-commit on is tested, but not while over the limit; the 1 MB internal log size and asynchronous commits are not tested (ADR-022 Amendment 4) |
```

### 3.8 Sources (`docs/blueprint.md`)

Append:

```
| S72 | librdkafka v2.16.0: [rdkafka_request.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_request.c), `rd_kafka_handle_OffsetCommit` (throttle time read at lines 1713 and 1714; retry actions), `rd_kafka_OffsetCommitRequest` (versions 0 to 9, line 1819) and `rd_kafka_handle_OffsetFetch` (lines 1212 and 1213); [rdkafka_op.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_op.c#L1022-L1031), `rd_kafka_op_throttle_time`; [rdkafka_cgrp.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_cgrp.c), the `GroupCoordinator` handle (line 550), the commit and the offset fetch sent on it (lines 4705 and 7502) and the heartbeat, join, sync and leave-group responses (lines 3843, 2322, 2045 and 995); [rdkafka_offset.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_offset.c), `rd_kafka_commit_queue`; [STATISTICS.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md), top-level `time` (line 56), broker fields `req` (line 106) and `throttle` (line 115) and "Window stats" | tag v2.16.0, read 2026-12-28 |
| S73 | Confluent.Kafka v2.16.0: [IConsumer.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/IConsumer.cs), XML documentation of `Commit(ConsumeResult)` | version 2.16.0, read 2026-12-28 in the NuGet package's documentation file |
```

### 3.9 Review map (`docs/adr/review-map.md`)

In the row of record 022, replace `C07, C10` with `C07, C09, C10`. In the rows of records 019 and 022, replace the version with the value that `git hash-object docs/adr/ADR-019.md` and `git hash-object docs/adr/ADR-022.md` print for the text the pull request merges. After sections 3.1 to 3.5 are applied to the base, those values are:

```
019 e22e6e0c0287ac7644c885946fb5eafd691b2f68
022 b1fa51046ca9a3994b16b37a2f4a8e31a1e007ef
```

## 4. Requirements

1. WHEN the pull request merges THEN ADR-022's decision line names C09 with a pointer to Amendment 4 (3.1), and the file ends with the 3.2 block, once.
2. WHEN the C09 plan needs the commit order, the explicit commit record, the handling of a failed commit, the stop of either configuration, the last-commit evidence or an invalid-run condition THEN Amendment 4 states it.
3. WHEN a C1 repeat is judged THEN Amendment 4 gives exactly one rate state, says which state proves that the limit was exceeded, and says that `not_reached` makes the repeat incomplete with a named reason.
4. WHEN the limit is exceeded and the client sees no error and records no throttle time THEN Amendment 4 says what is published, never as a throttle time of 0, and names the evidence that a statement about the service needs.
5. WHEN a reader looks for what C09 does not test THEN Amendment 4's first consequence and the C09 row of "Folded into existing items" (3.7) list it, with the 1 MB log size.
6. WHEN ADR-019's closed list, check 1 or its fidelity consequence is read THEN each covers C09 (3.3 to 3.5).
7. WHEN the blueprint's status header and sources are read THEN they hold the approval record (3.6) and S72 and S73 (3.8).
8. WHEN `scripts/adr-reading.py` reads the review map on `main` after the merge THEN records 019 and 022 are listed at their merged versions, and a file that names C09 selects record 022 (3.9).
9. WHEN any line outside section 3 differs from the base THEN check A1 fails.
10. WHEN a changed file cites an `S<n>` or `ADR-<NNN>` identifier THEN it is defined.

## 5. Invariants and safety rules

- ADR-022's decision and amendments 1 to 3 keep their text, apart from the pointer in 3.1. Their items keep their rules.
- No expected outcome, hypothesis, verdict or `results/` file is added or changed. "Limit exceeded and nothing seen" states how one observation is reported. It predicts nothing and names no verdict.
- Nothing is added for H02, and no inventory item is added.
- No dispatch, smoke, workflow change or spend is approved by this text. The smoke that "Load" names needs its own approved plan (AGENTS.md hard safety rule 8).
- No identity scope, network exposure or private endpoint setting changes.
- ASCII punctuation only (AGENTS.md "Writing standards").

## 6. Test map

The change is prose, so docs/agents/pull-requests.md's code coverage rules do not apply. Each requirement maps to a scripted check of the pull request's head against its base.

| Requirement | Check | Input | Literal expected value |
|---|---|---|---|
| 1 to 7, 9 | A1 | base and head text of the four files | applying sections 3.1 to 3.9 to the base, with every anchor count asserted to be 1, gives the head files byte for byte |
| 9 | A2 | `git diff --name-only origin/main...HEAD` | exactly `docs/adr/ADR-019.md`, `docs/adr/ADR-022.md`, `docs/adr/review-map.md`, `docs/blueprint.md` |
| 8 | A3 | `git hash-object` of the two records at the head | equal to the versions in their review-map rows |
| 10 | A4 | `npm run check:docs` | no warning in a changed file |
| style | A5 | the lines the pull request adds | no byte outside printable ASCII and tab |

If `main` changes one of the four files before the merge, the hashes in 3.9 are computed again from the merged text, and A1 uses those values. That is not a design change.

The plan adds no code check, so plan rule 2 of the `plan-pr` skill (existing tests) has no case.

## 7. Deployment assumptions

None for this pull request: it changes prose, and nothing is deployed. The amendment states each unknown about Event Hubs as unknown. Section 12 gives the step that settles it. The plan raises no live fact.

## 8. Acceptance commands

Run on the pull request's branch before its cold review.

1. A1: a script kept outside the repository, as section 6 describes. Evidence: `identical` for each file.
2. A2: `git fetch origin main && git diff --name-only origin/main...HEAD`. Evidence: the list.
3. A3: `git hash-object docs/adr/ADR-019.md docs/adr/ADR-022.md`. Evidence: the two values and the two rows.
4. A4: `npm ci --ignore-scripts && npm run check:docs`. Evidence: the warnings. The base has 5 warnings, none in a file this plan changes.
5. A5: `git diff origin/main...HEAD | grep '^+' | LC_ALL=C grep -nP '[^\x09\x20-\x7E]'`. Evidence: no output.
6. The cold review under docs/agents/pull-requests.md rule 8, and the required checks on the final head.

This session applied section 3 of this revision to a scratch worktree of the base on 2026-12-28. Every anchor occurred once. `git diff --shortstat` printed `4 files changed, 61 insertions(+), 7 deletions(-)`. `npm run check:docs` gave the same 5 warnings as the base, and check A5 printed nothing.

## 9. Sources

External behaviour (plan rule 1). Tools: `curl` in this session on 2026-12-28, of learn.microsoft.com, the NuGet registry and the npm registry. GitHub access in this session covers this repository only, so the client sources were read from packages, not from GitHub: librdkafka 2.16.0 from the source tree inside the npm package `@confluentinc/kafka-javascript` 1.11.1 (`rdkafka.h` line 170, `RD_KAFKA_VERSION 0x021000ff`), and Confluent.Kafka 2.16.0 from `lib/net8.0/Confluent.Kafka.xml` in its NuGet package. The [revision 2 plan check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1065#issuecomment-8147954600) compared the six librdkafka C files, `STATISTICS.md` and `CONFIGURATION.md` with tag v2.16.0 and found them identical. This session read the npm package again on the same date for the lines that changes A to D rest on.

1. Microsoft, [Apache Kafka troubleshooting guide for Event Hubs](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-troubleshooting-guide): the commit limit sentence; `throttle_time_ms` in "the produce/fetch response". The [quotas page](https://learn.microsoft.com/en-us/azure/event-hubs/event-hubs-quotas) has no text on offset commits. Blueprint S2 is the troubleshooting guide.
2. librdkafka 2.16.0: `src/rdkafka_request.c` lines 1713 and 1714 (throttle time from version 3), line 1819 (versions 0 to 9), lines 1212 and 1213 (offset fetch) and `rd_kafka_handle_OffsetCommit_error` (which errors are sent again); `src/rdkafka_op.c` lines 1022 to 1031 (only values above 0 are added); `src/rdkafka_cgrp.c` line 550 (`GroupCoordinator`), line 4705 (commit sent on that handle) and lines 4213 to 4244 (a commit waits for a missing coordinator for up to the session timeout); `src/rdkafka_cgrp.c` lines 995, 2045, 2322 and 3843 (leave-group, sync, join and heartbeat responses also read a throttle time) and line 7502 (offset fetch sent to the coordinator); `src/rdkafka_offset.c`, `rd_kafka_commit_queue`; `src/rdkafka.c` lines 1946 to 1948 (each handle reports its own fields); `src/rdkafka_broker.c` line 2976 (request counter); `STATISTICS.md` lines 56, 106, 115 and 119 to 129; `CONFIGURATION.md` lines 138, 139 and 206.
3. Confluent.Kafka 2.16.0 XML documentation: `IConsumer.Commit(ConsumeResult)`, `IConsumer.Close`, `ConsumerBuilder.SetOffsetsCommittedHandler` ("It is not called as a result of the use of the Commit method"). The wait without a time limit is `SafeKafkaHandle.cs` lines 941 and 953 at v2.16.0 (`commit_queue`, then `queue_poll` with -1), a file that blueprint S50 lists. The [revision 1 plan check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1065#issuecomment-8147802916), finding 5, read those lines; this session could not, because the package holds no source.

Repository, at the base commit:

4. `docs/adr/ADR-022.md` lines 16, 21, 37 to 40, 43 to 53, 64 to 105 and 148 to 182; `docs/adr/ADR-019.md` lines 22, 24 and 36; `docs/adr/ADR-005.md`; `docs/adr/review-map.md`; `docs/blueprint.md` lines 22 to 24, 652, 770 and 938.
5. `src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs` (`ProcessAsync`: processed row, then `StoreOffset`, no `Commit`; the stop-observed row follows the message in progress; `Close` has a 30 s limit); `ConsumerProcessingPlan.cs` lines 62 to 72 (no `enable.auto.commit`); `ConsumerRecordCodec.cs` line 266 (only `callback` written) and `Connections` (per-handle fields without a broker name).
6. `src/Parchwell.Verifier/Common/Consumer/ConsumerArtifactCodec.cs` lines 82 to 90: the verifier already reads a commit row with source `explicit`, outcomes `returned`, `partition_exception` and `request_exception`, and the submitted offsets. It has no start time for the call, so the C09 plan adds one.
7. `src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` lines 143, 179, 181 and 185 (statistics every 15000 ms, auto-commit on, every 5000 ms, `auto.offset.reset` `latest`); `infra/ephemeral/eventhubs.tf` line 15 (32 partitions).
8. `src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs` lines 120, 124 and 249 to 253, and `docs/operations/verifier-contract.md` line 325: the existing reasons of a stop repeat; `consumer_stop_before_processing` "replaces any other incomplete reason".
9. `results/C18/2026-11-29.md` lines 13 and 17: partitions with no committed offset at the handover.

The threshold of 21 calls is arithmetic: 2 calls per second for 10 s is 20 calls, and 21 is the first whole number above it.

## 10. Plan-check questions (factory-planning.md "Item lifecycle step 1")

(a) Steps whose effort scales with a number unknown at planning time: none. The pull request changes pinned places in four files.

(b) Where the plan is stricter or broader than its authority. The decisions settle the two configurations, the shutdown in both and K-56. Decision 8148360020 settles every protocol sequence, failure name, invalid-run condition and verdict rule beyond them (section 11). The exact words of "Meaning of `none recorded`" are this plan's, as change D asks. The plan departs from the proposal in two places. The first is the table: the table says "A last explicit `Commit`, then `Close`" for C1, and the plan makes the commit of the message in progress that last commit, with no extra one (answer 3). The second is the smoke gate: the proposal asks for more than 2 calls per second, and the plan also accepts an uninterrupted `demand_above_limit` set (answer 12, change C). The review-map change is not in the issue; the map itself requires it when a record changes.

(c) Tests or checks that depend on code, data or behaviour neither on `main` nor in the pull request: none.

(d) Routes. The goal is reached when the pull request merges. The C09 plan then reads the text, which no script on `main` has to accept. All lines are at the base commit.
- `.NET verification`, `Lifecycle verification` and `Codex review gate` are the required checks (docs/agents/factory-implementation.md line 36). `scripts/docs-skip-gate.py`, `is_allowlisted_doc`, accepts a path under `docs/` that ends in `.md` and is outside `docs/operations/workflows/`. All four files match, so the change is docs-only and the test, image and build-file jobs are skipped (`.github/workflows/dotnet-verification.yml` lines 50, 145 and 162). The script tests that still run include `scripts/tests/test_review_reading.py`, which reads the real review map and needs what the next bullet states. `Lifecycle verification` reports a docs-only skip (the same file, lines 395 to 399). `Codex review gate` judges a review, which is a judgement, not a route.
- `scripts/adr-reading.py` lines 173 to 193 read the review map on `main`: each version must be a blob ID, and the quoted sentence must occur in the record at that version. The sentences quoted for 019 and 022 are not changed, and 3.9 sets the versions.
- `npm run check:docs` is advisory (`.github/workflows/docs-advisory.yml`). `scripts/docs-rules.mjs` needs every `S<n>` to be defined; 3.8 defines S72 and S73.

(e) Inputs of the checks the plan defines. The pull request adds no code. The amendment states rules that the C09 verifier implements, and the C09 plan answers this question for its code. The inputs the text fixes:
- Rate state: the limit, the interval and the call count are constants in the ADR. The configuration comes from the scenario file, which selects whether a repeat has a rate state. The call times come from the member's rows, which are the data judged. A wrong clock cannot be ruled out from the rows alone; the check compares only times of one member.
- Explicit commit record: the expected order and the offset plus 1 come from the ADR and from the processed row, which the join to the produce ledger checks separately. The configuration decides whether explicit rows are expected, not the rows.
- Unfinished commit at the stop: the workflow's record of the pod delete, which is independent of the member's record, and the member's last row.
- Configuration fidelity: the scenario file and the baseline, against the registration marker.
- Throttle time available or not: the report's own `time` and the end of the last call, both from the member. A missing or stale report, or a repeat with no qualifying set, can only give `unavailable`. An empty window gives `none recorded`, never 0.
- What the result may say about the service: the OffsetCommit version in the run's evidence, which is separate from the statistics rows. No version can only give "not known".
- Last commit: the partitions the subject held and the rows it wrote. No row can only give `consumer_last_commit_unavailable`, never a passing repeat.

(f) none. The plan deletes no rule text from a startup file.

## 11. Open questions for Hari

None.

[Decision 8148360020](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1065#issuecomment-8148360020) answered the 16 questions of [revision 2](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/f20a5fccae33291bdb940cbf4b3482937858d000/items/1065/plan-adr022-amendment-4.md). Each answer is in section 3.2 under the bullet named here, except where the table names another place:

| # | Question | Answer | Where |
|---|---|---|---|
| 1 | Who commits explicitly in C1 | Both members | Group settings |
| 2 | What follows a failed commit | It is recorded; no retry | Failed commit |
| 3 | C1's last commit | The one for the message in progress, then `Close` | Stop |
| 4 | Proof that the limit was exceeded | 21 successful calls for one partition by one member within 10 s | Commit rate, `above_limit` |
| 5 | Commits that kept the rate down themselves | The repeat counts, as `demand_above_limit` | Commit rate; Load (change C) |
| 6 | Neither state reached | Incomplete, `consumer_commit_rate_not_reached` | Commit rate, `not_reached` |
| 7 | Limit exceeded and nothing seen | Published as that finding | Limit exceeded and nothing seen; Meaning of `none recorded` (changes A and D) |
| 8 | How a throttle time is recorded | `GroupCoordinator` handle only | Commit-statistics rows; What the client saw (changes A and D) |
| 9 | Record faults that make a repeat invalid | The three listed, `consumer_explicit_commit_record_invalid` | Invalid run |
| 10 | A last commit that outlasts the grace period | Incomplete, `consumer_commit_unresolved_at_stop` | Unfinished commit at the stop |
| 11 | Slow commits that stop a repeat from finishing | Existing incomplete reasons; diagnostics only | Slow commits; Load |
| 12 | Gate between the smoke and the full dispatch | Yes | Load (change C) |
| 13 | The not-tested list and the narrowed C09 row | Yes | First consequence; section 3.7 |
| 14 | Evidence about the last commit | Processed, committed and the difference | Last commit (change B) |
| 15 | What the load must do | Reach both members, commit early, leave a backlog | Load |
| 16 | Which incomplete reason wins | The order given | Order of incomplete reasons (change B) |

## 12. Deferred work

All of it belongs to the C09 plan (#1066), which waits for this pull request. None of it can be settled by prose, and none blocks this merge. Each item, except the log format test, is on C09's verdict path and blocks approval of the C09 run plan or its full dispatch.

| Work | Settled by | Evidence of completion |
|---|---|---|
| Worker, verifier, scenario, chart and workflow support for Amendment 4, with the field names of the new rows, and an output that shows whether a `demand_above_limit` set had a call for another partition between its calls, which the gate in "Load" needs | C09 implementation | merged pull requests with their tests |
| The commit rate a member reaches on one partition | C09 smoke, under its own approved plan | a C1 smoke repeat's rate state |
| The load: few enough partitions, a commit on each before the stop, a backlog at the stop, 500 ms per commit | C09 plan, from the smoke | the plan's `Repeat timeline:` |
| Whether the `AzureDiagnostics` log format names the partition and the consumer group of a lag row (authority 3, point 3). This decides H02, not C09, so it does not block C09's verdict | C09 smoke | the log rows, or a recorded gap |
| Which OffsetCommit version the client uses with Event Hubs. Version 3 or later is needed for a throttle time to exist. The full dispatch needs this evidence too, because "Meaning of `none recorded`" reads the run's own evidence | C09 plan chooses the source, for example the client's debug log; C09 smoke tries it | the version, or a recorded gap; with a gap, the result says that it is not known |

## 13. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when a change is needed to section 3's text, a requirement or the scope, except for the hashes as section 6 allows. It also stops when an anchor does not occur exactly once.

## 14. Size estimate

Estimate, from the scratch application of section 3 on 2026-12-28: `4 files changed, 61 insertions(+), 7 deletions(-)`.

## Reading list

```reading-list
base 03018d5b32483dd1dfa92b47d0f33dddd1443693
change docs/adr/ADR-022.md
change docs/adr/ADR-019.md
change docs/adr/review-map.md
change docs/blueprint.md
section docs/adr/ADR-022.md lines 16-53
section docs/adr/ADR-022.md lines 64-105
section docs/adr/ADR-022.md lines 148-182
section docs/adr/ADR-019.md line 22
section docs/adr/ADR-019.md line 24
section docs/adr/ADR-019.md line 36
section docs/adr/review-map.md lines 1-45
section docs/blueprint.md lines 20-24
section docs/blueprint.md line 652
section docs/blueprint.md line 770
section docs/blueprint.md lines 864-870
section docs/blueprint.md lines 917-938
section docs/adr/ADR-005.md lines 1-18
section docs/adr/ADR-020.md lines 19-20
section .github/CODEOWNERS lines 1-8
section .github/workflows/dotnet-verification.yml lines 15-50
section .github/workflows/dotnet-verification.yml lines 142-166
section .github/workflows/dotnet-verification.yml lines 380-400
section scripts/tests/test_review_reading.py lines 1315-1345
section .github/workflows/docs-advisory.yml lines 1-23
section scripts/docs-skip-gate.py symbol is_allowlisted_doc
section scripts/adr-reading.py lines 173-200
section scripts/docs-rules.mjs lines 1-80
section scripts/decision-log.py lines 1-40
section AGENTS.md lines 40-75
section docs/agents/factory-implementation.md line 36
section docs/agents/factory-planning.md lines 1-33
section docs/agents/factory-control.md lines 13-42
section docs/agents/pull-requests.md lines 1-20
section .agents/skills/plan-pr/SKILL.md lines 1-44
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs lines 150-300
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs lines 470-512
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingPlan.cs lines 58-80
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerRecordCodec.cs lines 255-280
section src/Parchwell.Verifier/Common/Consumer/ConsumerArtifactCodec.cs lines 78-92
section src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs lines 78-125
section src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs lines 235-254
section docs/operations/verifier-contract.md line 325
section src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs lines 140-188
section infra/ephemeral/eventhubs.tf lines 15-15
section results/C18/2026-11-29.md lines 9-17
```
