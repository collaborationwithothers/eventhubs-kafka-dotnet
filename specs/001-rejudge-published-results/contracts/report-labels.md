# Contract: report and labels

`report.json` holds: `schema_version`; `scenario_id`; run ID; `judge_commit`; `scenario_commit`; the published file's path and SHA-256; for each phase the archive manifest SHA-256, `archive_complete`, the gaps and every input file name with its SHA-256; `values`; `checks`; `not_compared`.

Each entry of `values` and `checks` has `path`, `published`, `new`, `equal`, `label` and, where a value was carried over, `reason`.

**Labels**: `rechecked`, `rebuilt from the producer's list`, `carried over, not rechecked`. A field with no rule fails the report, so no value is left unlabelled.

## Old results (no message list)

| Value or check | Label | Reason |
|---|---|---|
| `consumer.counts.*` of a repeat and of the phase | rebuilt | plan.md Part 5; carried over where a condition fails |
| C14 `consumer.zombie.consumed_messages` | rebuilt | positions come from the window |
| `counts.*` (`ok`, `loss`, `phantom`, `reported_failure`, `duplicate`, `reorder`) and `duplicate_breakdown.*` | carried over | the rebuilt list assumes them |
| Checks 9, 10 and 11 (offsets, drain, end offsets) | carried over | they judge the live Kafka read |
| The message-list part of check 6 | carried over | the rebuilt list assumes it |
| `consumer_processed_unjoined`, the message-list half | carried over | the rebuilt list is made from the same rows; the ledger half is rechecked |
| `consumer.offset_read.*` | carried over | the original live read is the input |
| `consumer_completion_deadline` | carried over | the start of the watermark read was not stored; the replay uses a derived start with which this check cannot fail |
| Every `status` and `reasons` | see below | they join checks of different labels |
| All other compared fields | rechecked | computed again from stored files |

**Status rule.** A status joins redone and carried checks. If it is equal to the published one, it is `carried over, not rechecked`, because not all of its checks were redone. If a redone check changes it, the new status is `rechecked`, because the stored data alone shows the difference. The report lists the redone checks one by one.

## Future results (message list, settings and live readings stored)

Every value and check is `rechecked`. The live reads themselves cannot be made again; the checks on them are redone from the recorded readings. When the message list is incomplete, the report names the gap and carries over each value that needs it. It does not use the rebuilt list, because then the condition on the original counts cannot be trusted.

## K03-producer

Every value and check is `rechecked`. This judge reads only stored files and settings.

## Not compared

`timings` (they describe when a judge ran) and the SHA-256 of files that the judge itself writes. The report lists these paths under `not_compared`.

The original receipts are checked first and separately: `verify-completion.json` must name the SHA-256 of the original `result.json`, and `judge-completion.json` that of the original `candidate.json`. The outcome is one entry in `checks`.
