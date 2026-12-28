Revision: 2

Changes since revision 1 (`84b35ee15cf50fcc8e2db80a420b57c053a587ea`), for [plan check 8147533621](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1064#issuecomment-8147533621):
- Finding 1: the coverage rule (5.4 and 5.5) now fails when a broker handle that sent Fetch requests disappears or restarts its count. Section 2 no longer claims full coverage, and the report names the remaining limit.
- Finding 2: fact 6 and the report text now rest on `req_timeouts`, because our clients close the connection at the first timed-out request.
- Finding 3: D1 cites the newest run.
- Findings 4 and 5 are still Hari's: section 14.
- Non-blocking points: the wording of R9, three more test cases, and one route's evidence.

Findings 1 and 2 change a verdict rule and scientific text, so this revision gets a fresh check.

# c05-throttle: C05 fetch throttling, answered from archived consumer statistics

This plan covers two pull requests, in order. The first adds a manual, read-only workflow that copies a small set of throttle and fetch counters out of the evidence archive for one finished run, and pins C05's decision rules before anyone sees the values. The second publishes the result, which can only be `untestable`: the statistics can show whether a throttle time was recorded, but not what a throttled fetch returned.

Item: C05, "Fetch throttling: empty record set, no error code" (docs/blueprint.md line 648). Issue #1064, child of #1061, split entry 2. Base commit: `main` at `03018d5b32483dd1dfa92b47d0f33dddd1443693`. Repository citations are read at that commit. librdkafka citations are at tag v2.16.0. Workload data is synthetic. Every number was read from a pinned source or computed by script on 2026-12-28; an estimate is labelled.

## 1. Goal and authority

The issue's `Outcome`:

> A published result for C05 says whether any fetch throttling appears in the archived client statistics of the chosen finished runs, and what that does and does not show about the inventory question.

The issue's `Acceptance criteria` (bullets there; the numbers are this plan's):

> 1. The evidence comes from finished runs. No new load, namespace or ephemeral layer is created for it.
> 2. The plan names which finished runs are read and why, and says how much of each run the statistics cover.
> 3. No agent session holds Azure credentials. The archive is only read, and nothing in it is changed or deleted.
> 4. The plan lists every field that becomes public, and Hari has approved that list.
> 5. Any workflow run that reads the archive is named, with its cap, in an approved plan or in a decision by Hari.
> 6. The result separates "no throttle value was recorded" from "a value of zero was recorded".
> 7. The result says that these runs were not built to stress fetching, and claims no throttling limit.
> 8. If a throttle value above zero appears, it goes to Hari as a finding before anything is published.
> 9. Published results and expected outcomes of the runs that are read are unchanged.
> 10. Hari has approved the verdict.

| Criterion | Met in |
|---|---|
| 1, 2 | Section 2 |
| 3 | Sections 5.1 and 7 |
| 4 | Section 5.3, Q1 |
| 5 | Section 10, Q3 |
| 6 | Sections 3, 5.4 and 6 (R9) |
| 7 | Section 5.6 |
| 8 | Section 5.4, R10, section 13 |
| 9 | Section 4 |
| 10 | Pull request 2 is labelled `verdict` |

Authority, in creation order, read on 2026-12-28 through GitHub REST, `scripts/issue-context.py catchup` (complete) and `scripts/decision-log.py --issue 1064 --issue 1061` (exit 0):

1. The issue body of #1064. No predecessor pull requests.
2. [#1064 decision 8147203164](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1064#issuecomment-8147203164). It adopts [8143867528](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8143867528) points 1 and 4 (C05 is published from archived consumer statistics), [8147126914](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8147126914) point 1 (C05 is planned alongside B09), and [#155 decision 6442094735](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/155#issuecomment-6442094735) points 1 and 2 (the family is parked; the plan proposes the smallest consumer-side evidence).

The same decision leaves the expected outcome, rules, verdict, dispatches and protected merges with Hari, and says that implementation may not start before `ready-for-agent` is on #1061. This plan is reserved to Hari under docs/agents/factory-control.md "Plan approval", items 1 to 4 and 9. It names a run of a workflow that uses `parchwell-scenarios`, so its approval needs Hari's thumbs-up (docs/agents/factory.md "Item lifecycle" step 3).

## 2. Which run, and how much of it is covered

The plan reads one run: K03's consumer run [51026268123](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/51026268123), `main` at `98de1552251e51ebf25544ce02df58135b6c0de8`, attempt 1, conclusion `success`, created 2026-12-22T09:48:21Z.

**Why this run.** It put by far the most bytes through consumers. `scenarios/profiles/k03-consumer.yaml` offers 300000-byte messages at 20 per second for 90 s, which is 6.0 MB/s and 540 MB per repeat. The other four consumer profiles under `scenarios/profiles/` (`c01`, `c03`, `c04` and `c07`) offer at most 0.13 MB/s. K03's members also start behind the load, so they fetch a backlog. Adding other runs would add pinned objects and review work, but no harder test of fetching.

**What the archive holds.** Two statements in the issue's "Why" section need correcting. That section is context, not a requirement.

- K03's consumer record objects hold no client statistics. The worker writes statistics rows into those records only for K02 and connection rows only for K04 (`src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs` lines 107 to 109). The full client reports are separate objects of kind `native_monitoring_raw`.
- The five killed subjects of C1 have no archived statistics at all; theirs do not merely stop early. The C1 manifest lists each one's monitoring index as `missing` with `gap_code` `subject_oom_killed`, and no raw object. The reports are written to storage only when the member finishes (`src/Parchwell.Kafka/Statistics/KafkaNativeMonitoringCapture.cs`, `CompleteAsync`).

| Members | Repeats | Statistics archived | Container lifetime |
|---|---|---|---|
| C0 subject and witness | 1 to 5 | 10 of 10 | 481 or 482 s |
| C1 witness | 1 to 5 | 5 of 5 | 481 or 482 s |
| C1 subject | 1 to 5 | 0 of 5 | 53 to 61 s, killed for memory |

So 15 of 20 members are covered. Lifetimes are from each member's `pods.json` in the run's public pods artifacts.

**How much of each covered member.** Statistics arrive every 15 s (`src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` line 143). Each report covers the time since the one before it, and the first covers the time since the broker handle was created (section 3, fact 3). So the reports of a member cover the handles they list, up to the last report. A handle that the client removes takes with it any value added after its last report (section 3, fact 7). The coverage rule in section 5.4 detects this for a handle that sent Fetch requests. The time from the last report to the end of the container is not covered. That is expected to be under about 20 s per member (estimate, 2026-12-28; basis: the 15 s interval plus shutdown). The result publishes the measured figure for each member.

Both archives report `archive_complete` true with no gaps. The archive step records a gap when a member's capture is incomplete (`infra/scripts/phase/archive.py` lines 2404 to 2407), so no captured report of the 15 members is known to be missing.

## 3. What the statistics can and cannot show

Microsoft, [Apache Kafka troubleshooting guide](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-troubleshooting-guide), read in MicrosoftDocs/azure-docs at `1c70df976690543481b719cf55038106e6eb177b`: line 13 says "The delay length is returned in milliseconds as `throttle_time_ms` in the produce/fetch response." Line 18 says "If fetch request's delay exceeds request time out, Event Hubs logs the request as throttled and responds with empty set of records and no error code."

So the inventory's claim is about a delay longer than the request timeout, not about every throttled fetch.

Facts from the librdkafka v2.16.0 source, fetched with `curl` from `raw.githubusercontent.com`:

1. For a Fetch response of version 1 or later, the client passes the response's throttle time to `rd_kafka_op_throttle_time` (`src/rdkafka_fetcher.c` lines 788 to 794).
2. That function adds the value to the broker's `throttle` window only when it is above 0 (`src/rdkafka_op.c` lines 1027 to 1031). A response that carries 0 leaves no trace.
3. Each report rolls the window over: it copies the values and clears them (`src/rdavg.h` line 139 onward; `src/rdkafka.c` line 2025). So `cnt` counts the values since the previous report, and `min`, `max` and `sum` are 0 when `cnt` is 0.
4. Other response types feed the same window (`src/rdkafka_buf.h`, `rd_kafka_buf_read_throttle_time`), so a value on a handle is not proof that a fetch was throttled.
5. `req.Fetch` counts the Fetch requests sent on each broker handle (`src/rdkafka.c` lines 1767 onward and 2027).
6. The client gives up on a Fetch after `socket.timeout.ms` plus `fetch.wait.max.ms` (`src/rdkafka_fetcher.c` lines 3601 to 3605), 60500 ms at our baseline (`BaselineSettingsCatalog.cs` lines 141 and 155). It counts the request in `req_timeouts`. It also closes the connection once the timed-out requests reach `socket.max.fails` (`src/rdkafka_broker.c`, `rd_kafka_broker_timeout_scan`, from line 1088), which our baseline sets to 1 (`BaselineSettingsCatalog.cs` line 75).
7. After a metadata response the client removes each configured broker handle once a learned one exists, and each learned handle whose broker the response no longer lists (`src/rdkafka_metadata.c` lines 474 to 532). A re-bootstrap removes both kinds (`src/rdkafka.c` line 2307). A report lists only the handles that still exist (`src/rdkafka.c` line 1921).

What follows from them (inference):

- `cnt` 0 means "no throttle time above zero was recorded". It does not mean "a throttle time of zero was measured". This client never records a zero, so the state "a value of zero was recorded" should not occur. The extract still tests for it, because the issue asks for the two to be kept apart.
- A very long delay could hide behind a client timeout, because the late response is normally never read. `req_timeouts` is the counter that shows this. It counts every request type, not only Fetch. `rxcorriderrs`, the count of responses that match no request, is published too, but 0 there is weak evidence, because the connection is already closed.
- The removal of the configured handle is normal and loses no Fetch value, because fetches go to partition leaders, which are learned handles. The removal of a learned handle could lose one.
- No field says whether a fetch returned an empty record set, or with which error code. So no value of these statistics can confirm or contradict the inventory's claim.

**Strongest argument against this work.** The verdict is known in advance to be `untestable`. The work buys a measured statement ("none recorded in 15 members at this load") in place of an assumption, at the cost of two pull requests and one short job. Hari chose this route in decision 8143867528 point 4, so the plan does not reopen it.

## 4. Scope

### Pull request 1, `c05-throttle-extract`

| Path | Change | Merge |
|---|---|---|
| `scenarios/C05/expected.yaml` | new, section 5.5 | Hari |
| `.github/workflows/c05-throttle-extract.yml` | new, section 5.1 | Hari (hard safety rule 8) |
| `infra/scripts/phase/c05_throttle_extract.py` | new, section 5.2 | - |
| `infra/scripts/tests/test_c05_throttle_extract.py` | new, section 8 | - |
| `docs/operations/c05-throttle-extract.md` | new, section 5.7 | - |
| `docs/adr/review-map.md` | one row after line 197, section 5.7 | Hari |

### Pull request 2, `c05-verdict`, labelled `verdict`

`<date>` is the UTC creation date of the extract run.

| Path | Change | Merge |
|---|---|---|
| `results/C05/<date>.json` | new, section 5.6 | Hari |
| `results/C05/<date>.md` | new, section 5.6 | Hari |
| `README.md` | the C05 row (line 34) only | Hari |
| `docs/operations/evidence/issue-1064-c05-verdict/make_results.py` | new | - |
| `docs/operations/evidence/issue-1064-c05-verdict/receipt.md` | new | - |

Paths that must not change, in both: everything else. In particular `results/K03/`, `scenarios/K03/`, `scenarios/profiles/`, every existing workflow, `infra/persistent/`, `infra/ephemeral/`, `src/`, `tests/`, `charts/`, `scripts/`, `AGENTS.md`, `docs/agents/` and `docs/blueprint.md`. `scenarios/C05/scenario.yaml` is not created, because nothing runs for C05.

Size (estimate, 2026-12-28; basis: `wc -l` of the C18 extract's workflow, script, tests and document, 67, 284, 251 and 40 lines): pull request 1, about 700 lines in 6 files. Pull request 2, about 750 lines in 5 files, leaving out the generated JSON (basis: the smallest recent verdict generator is 667 lines, and this one judges no verifier output).

## 5. External contracts

### 5.1 The workflow `.github/workflows/c05-throttle-extract.yml`

A copy of `.github/workflows/c18-attribution-extract.yml` with these differences and no others:

- `name: C05 throttle extract`.
- The `extract` step is named `Copy the throttle counters from the evidence archive` and runs `python3 infra/scripts/phase/c05_throttle_extract.py --out "$RUNNER_TEMP/c05-throttle"`.
- The `upload` step is named `Upload the throttle counters`, with artifact name `c05-throttle-51026268123-${{ github.run_id }}-${{ github.run_attempt }}` and path `${{ runner.temp }}/c05-throttle`.

So it keeps the single trigger `workflow_dispatch` with no inputs; permissions `contents: read`, `id-token: write`, `actions: read`; one job `extract` on `${{ vars.PARCHWELL_RUNNER_LABEL }}` in environment `parchwell-scenarios` with `timeout-minutes: 30`; the step ids `guard`, `checkout`, `login`, `azure_session`, `extract`, `upload`; the pinned action SHAs; 90 days of retention; and no concurrency group, because it changes nothing in Azure.

### 5.2 The script

Constants: source run `51026268123`, and for each phase the archive-manifest artifact and the SHA-256 of its member `archive-manifest.json`.

| Phase | Artifact ID | Member SHA-256 |
|---|---|---|
| C0 | 17542060369 | `9ac1747b83ee3cecaa8be891e7781ab3542daa1736849141e6659200ea1ee799` |
| C1 | 17547942871 | `d557e1301ae17a7233ed9649da71a7d6073a2f56e7ba74acc7f74231cd7da26e` |

It reads exactly these 15 objects, 44629522 bytes in total. The full `destination_name` is `v1/98de1552251e51ebf25544ce02df58135b6c0de8/51026268123/1/k03-51026268123-1/<phase>/objects/native-monitoring/k03-51026268123-1/<phase>/<job and pod UID>/native-monitoring/raw-000001-0000000001.jsonl`.

| Phase | Repeat | Role | Job and pod UID | Bytes | SHA-256 |
|---|---|---|---|---|---|
| C0 | 1 | subject | `k03-51026268123-1-c0-r1-consumer-subject/b7a7afa8-fb2e-46fd-9f8d-ba9d2c341ded` | 3004113 | `4ac88de899d1b3b390e3d196a50b8449fcd4d644f0efa106721739cb7225c07b` |
| C0 | 1 | witness | `k03-51026268123-1-c0-r1-consumer-witness/59febd5d-921a-4ad3-b6c6-4dd804830d35` | 3005760 | `8007a9dad172d2689bd164f7243ca655fbd7bf8866a731855c8d2533c4c3d025` |
| C0 | 2 | subject | `k03-51026268123-1-c0-r2-consumer-subject/c7b9e48b-efab-4761-8c7c-d297fc94dad9` | 2913473 | `c6f86a9dabeefb021e18be488d1b201ef7065cf0655e0629dd8ca8e1575285f3` |
| C0 | 2 | witness | `k03-51026268123-1-c0-r2-consumer-witness/8232eff0-099c-4237-9572-f495f128cad8` | 3008771 | `c8c5252b6c79c6bc70a44323af183da5e9475a28eab4d92b16d2c129760e0c4b` |
| C0 | 3 | subject | `k03-51026268123-1-c0-r3-consumer-subject/471d1649-6285-4732-9c85-7c7994fa4ff3` | 3009371 | `9930882ee2303a84907ff5ffbb94a2533636c0c2cfc5ba848f2910bb4794112a` |
| C0 | 3 | witness | `k03-51026268123-1-c0-r3-consumer-witness/4dd8eb68-24e1-46da-87d6-ee990cca2d08` | 2916995 | `5e4498b7383da47bfda2ebdd90970d1c55787e3f990f1f20c4f36ec224001a04` |
| C0 | 4 | subject | `k03-51026268123-1-c0-r4-consumer-subject/48f1369f-dd76-4796-9dfe-d1e86aa802e6` | 3008399 | `9fd6a1084531fdd8b11a70352745d8212761aba02071a49ac128e66abf3ef99e` |
| C0 | 4 | witness | `k03-51026268123-1-c0-r4-consumer-witness/6964abda-c668-4834-8deb-3c12d409b7c9` | 3009692 | `ff875c081c03c168f35a6cd3a44501719e87cfde2d7db0140195e2c5de85a6e5` |
| C0 | 5 | subject | `k03-51026268123-1-c0-r5-consumer-subject/47db70fa-a4dd-46e1-b156-0603c521c636` | 2914287 | `85e163a98f81ee69b12848bb6f54e9b05d6d7de10ed8753e8b1a91f16a063358` |
| C0 | 5 | witness | `k03-51026268123-1-c0-r5-consumer-witness/01cd9a6f-3be7-4764-a02c-85a5f61b9d03` | 3009703 | `f203076177e8802183e645e3999ade44d6a5fedeecea20afa8233590b2057354` |
| C1 | 1 | witness | `k03-51026268123-1-c1-r1-consumer-witness/e5352497-36c0-4f56-9169-79c0546f7cc5` | 2923730 | `7022bd95f7c06911a89b2cad420c390cc95559407bf696c9dab88ade86168f39` |
| C1 | 2 | witness | `k03-51026268123-1-c1-r2-consumer-witness/27c4dff4-a79b-4c58-a3e6-c989e937ae71` | 3021878 | `55802bcca5f0d6cab5581ce59fa58bf48ab9b075abc99a01c26c7c13b0e56585` |
| C1 | 3 | witness | `k03-51026268123-1-c1-r3-consumer-witness/f16da4c1-cf01-4895-8040-f5af531ee027` | 2929787 | `e4bc016fab271252ef45518f245f9d985da087d6ce82817acd3704c7b67d2a15` |
| C1 | 4 | witness | `k03-51026268123-1-c1-r4-consumer-witness/37eafc12-b5c1-4199-90d4-868c7654cf65` | 3024785 | `b9923006a16118a0cc02277d300336cd4b41972e137092d75e7db647e44a7240` |
| C1 | 5 | witness | `k03-51026268123-1-c1-r5-consumer-witness/c31e8adb-f767-4b11-b97e-2a96d6b0609d` | 2928778 | `79bc3b5819f7914e75ad275da462a2abab9b85f67695bcb957a560a029cfedc5` |

**Enforced checks.** The script runs them in this order and stops at the first failure. It then prints `c05_throttle_extract_failed reason=<reason>` to standard error, exits 1 and writes nothing under `--out`.

1. `manifest_hash_mismatch`: a manifest cannot be downloaded or read, or its SHA-256 differs from the constant.
2. `manifest_destination_invalid`: the manifest's container is not `run-evidence`, or its account host does not match `^[a-z0-9]{3,24}\.blob\.core\.windows\.net$`.
3. `manifest_object_mismatch`: one of the 15 objects is absent from its manifest, differs in name, bytes or SHA-256, or has a gap code.
4. `object_download_failed`: `az` exits non-zero.
5. `object_hash_mismatch`: a downloaded object differs in size or SHA-256.
6. `object_parse_failed`: a line is not a JSON object with exactly the keys `client_ordinal`, `report_ordinal` and `raw`; `client_ordinal` is not 1; `report_ordinal` does not run 1, 2, 3 and so on; `raw` is not text holding one JSON object; any object has a duplicate key; or the file has no line.
7. `statistics_shape_invalid`: a report's `type` is not `consumer`; `age` does not increase from report to report; `brokers` is not an object with at least one entry; a `source` is not `configured`, `learned`, `internal` or `logical`; a published number is absent, is not an integer (a boolean is not one), or is negative, except `nodeid`, which may be -1; or a `throttle` window has `cnt` 0 with a `min`, `max` or `sum` other than 0.

A throttle value above zero is not a failure. The script copies it like any other value.

The only Azure call is `az storage blob download --account-name <account> --container-name run-evidence --name <name> --file <spool path> --auth-mode login --only-show-errors`. The spool is a temporary folder outside `--out`, removed at exit. The script may load the C18 script's helpers, as `infra/scripts/rejudge/smoke.py` lines 23 to 28 do. It must then print this contract's failure names.

### 5.3 The two public files (Q1)

Both are written with `json.dumps(value, indent=1, ensure_ascii=True)` and a final newline.

`c05-throttle-rows.json` holds `schema_version` 1, `kind` `c05_throttle_rows`, `run_id` `k03-51026268123-1` and `members`, in the order of the table in 5.2. This is every field:

| Level | Fields |
|---|---|
| member | `phase`, `repeat`, `role`, `reports` |
| report | `report_ordinal`, `time` (clock time in seconds), `age` (microseconds since the client was created), `rxmsgs`, `rxmsg_bytes`, `brokers` |
| broker | `handle`, `source`, `nodeid`, `req_fetch`, `rx`, `rxbytes`, `rxerrs`, `req_timeouts`, `rxcorriderrs`, `throttle_cnt`, `throttle_min`, `throttle_max`, `throttle_sum` |

`handle` is a number from 1, in order of first appearance in that member's reports. It replaces the broker's name, which contains the namespace host name. `req_fetch` is `req.Fetch`, and the four `throttle_` fields are `throttle.cnt`, `min`, `max` and `sum`. Every other value keeps its librdkafka name. No host name, client ID, topic, partition, group, offset or message content is copied.

`extract-receipt.json` holds `schema_version` 1, `kind` `c05_throttle_extract_receipt`, `github_run_id` (text), `github_run_attempt`, `source_commit`, `source_run_id`, `manifests` (each `phase`, `artifact_id`, `sha256`) and `objects` (each `phase`, `repeat`, `role`, `destination_name`, `bytes`, `sha256`, `reports_read`).

### 5.4 How the values are judged

The rules are fixed by `scenarios/C05/expected.yaml` before the extract runs. For each member:

- `positive_recorded`: some broker entry has `throttle_cnt` of at least 1 and `throttle_max` of at least 1.
- `zero_recorded`: not the above, and some broker entry has `throttle_cnt` of at least 1.
- `none_recorded`: every broker entry has `throttle_cnt` 0.

A member is covered when the first report's `age` and every step in `age` between reports are at most 22500000 microseconds, its Fetch request count is at least 1, its last `rxmsg_bytes` is at least 1, and each handle with a `req_fetch` of at least 1 in one report is in every later report of that member, with a `req_fetch` that does not fall. The 22.5 s limit is a policy value: 1.5 times the 15 s interval, so that a missing report, which leaves a step of about 30 s, is seen.

The outcome is the first of these that applies:

| Outcome | When | Next step |
|---|---|---|
| `recorded` | any member is `positive_recorded` | Stop. A finding for Hari. No verdict is proposed |
| `zero_recorded` | any member is `zero_recorded` | Stop. It contradicts the client source, so it goes to Hari |
| `inconclusive` | any of the 15 members is not covered | Stop. It goes to Hari |
| `none_recorded` | otherwise | Proposed verdict `untestable` |

### 5.5 `scenarios/C05/expected.yaml` (Q2)

Exactly this text:

```yaml
schema_version: 1
id: C05
subject: >-
  Microsoft says that when a fetch request's delay exceeds the request
  timeout, Event Hubs answers with an empty set of records and no error code.
  C05 asks whether that happens. Nothing runs for C05. It reads the client
  statistics that the consumers of K03 run 51026268123 left in the evidence
  archive, and asks only whether they recorded a throttle time.

assessment_rules:
  evidence: >-
    The reports of the 15 members that left statistics: the subject and the
    witness of C0 repeats 1 to 5, and the witness of C1 repeats 1 to 5. The
    five C1 subjects were killed for memory and left none.
  recorded_value: >-
    librdkafka 2.16.0 adds a throttle time to a report only when it is above
    zero. A count of 0 therefore means that no throttle time above zero was
    recorded. It is not a measured zero.
  attribution: >-
    The throttle window of a broker handle also takes values from responses
    other than Fetch, so a value is not proof that a fetch was throttled.
  covered_member: >-
    The first report's age and each step in age between reports are at most
    22500000 microseconds, and the member sent at least one Fetch request and
    received message bytes. Each broker handle that shows a Fetch request in
    one report is in every later report of the member, and its count of Fetch
    requests does not fall. 22500000 is a policy value, 1.5 times the
    statistics interval.
  load: >-
    The run was built to test a memory limit, not to stress fetching. It
    supports no statement about where throttling starts.

hypotheses:
  H1_throttle_time_recorded:
    question: Did any of the 15 members record a throttle time above zero?
    recorded_when: some broker entry has a throttle count and maximum of at least 1
    zero_recorded_when: no value above zero, and some broker entry has a throttle count of at least 1
    inconclusive_when: neither of the above, and at least one of the 15 members is not covered
    none_recorded_when: all 15 members are covered and every throttle count is 0

not_tested:
  H2_throttled_fetch_response:
    question: Does a throttled fetch return an empty record set and no error code?
    reason: >-
      Client statistics do not hold the record set or the error code of a
      single fetch response, so no value of H1 can answer this.

verdict:
  untestable_when: H1 is none_recorded
  no_verdict_when: H1 is recorded, zero_recorded or inconclusive; the evidence goes to Hari first
  confirmed_when: never from this evidence
  contradicted_when: never from this evidence

sources:
  microsoft_throttling: https://github.com/MicrosoftDocs/azure-docs/blob/1c70df976690543481b719cf55038106e6eb177b/articles/event-hubs/apache-kafka-troubleshooting-guide.md
  native_throttle: https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_op.c
  native_fetch: https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_fetcher.c
  native_statistics: https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md
```

### 5.6 The published result

**README row**, for outcome `none_recorded`:

```
| C05 | Fetch throttling | Not reached. In K03's consumer run, 15 of 20 consumers left client statistics, and none recorded a throttle time above zero. The client records only values above zero, so this is not a measured zero. The run was not built to stress fetching and shows no throttling limit. Whether a throttled fetch returns no records and no error was not tested. | untestable | [Report](results/C05/<date>.md) |
```

**Report opening**, after the heading `# C05: no throttle time was recorded in the consumer statistics of one finished run, so fetch throttling was not reached`:

> The 15 consumers of K03 run 51026268123 that left client statistics recorded no throttle time above zero, so the proposed verdict is `untestable`. The client records a throttle time only when it is above zero, so this means "none recorded", not "zero measured". The run was not built to stress fetching, so it shows no throttling limit, and it does not show what a throttled fetch returns.

Then `Proposed verdict: untestable.` with the verdict word in backticks, and these sections in order:

1. `## In plain words`: what was read and what it means, without field names.
2. `## What Microsoft and librdkafka say`: the two quotes and facts 1 to 7 of section 3, with links.
3. `## What was read`: the run, why it was chosen, the 15 covered members and the 5 without statistics.
4. `## Results by member`: one row per member with the state, report count, largest step in `age`, uncovered time at the end, Fetch requests, message bytes received, largest receive rate in one report window, request timeouts and unmatched responses.
5. `## Hypotheses`: H1 with its rule and outcome. H2 as not tested, with its reason.
6. `## Not tested`: what a throttled fetch returns; where throttling starts; the five killed members; the time after each last report; a broker handle that the client removed before any report showed a Fetch request on it; and that the statistics do not name the Fetch version, while at version 0 no throttle time is read.
7. `## Evidence`: the table of section 5.8.

If any member has a request timeout, sections 1 and 4 say so, and add that a delay longer than the client's timeout would not have been recorded. Section 4 also says that `req_timeouts` counts every request type, and that 0 unmatched responses is weak evidence.

**Results JSON**, top-level keys in this order: `publication` (`item`, `workload` `synthetic`, `source_run`, `extract_run`, `expected_outcome` with path and SHA-256, `proposed_verdict`, `rule`, `hypotheses`), `members`, `not_covered`, `evidence_pack`, `inputs`. Each of the 15 `members` has `phase`, `repeat`, `role`, `state`, `covered`, `reports`, `largest_age_step_us`, `last_age_us`, `container_lifetime_seconds`, `uncovered_tail_seconds`, `fetch_requests`, `rxmsg_bytes`, `peak_window_bytes_per_second`, `req_timeouts`, `rxcorriderrs`, `rxerrs`, `throttle_cnt` and `throttle_max_ms`, and `windows`: for each report, `report_ordinal`, `age`, `rxmsg_bytes`, `fetch_requests` and `throttle_cnt`. So the published file stays checkable after the extract artifact expires.

Definitions. A handle's counters are cumulative, so a member's total is the sum over handles of the last value seen for each. `throttle_cnt` is summed and `throttle_max_ms` is the largest, over all reports. `throttle_max_ms` is null, never 0, when `throttle_cnt` is 0. `uncovered_tail_seconds` is the container's `finishedAt` less the last report's `time`. The rate for a window is the increase in `rxmsg_bytes` times 1000000, divided by the increase in `age` and rounded down; the first window counts from 0.

### 5.7 The runbook and the review map

`docs/operations/c05-throttle-extract.md` opens with two or three plain sentences. It then states what runs, what is checked (the table of reasons), what is published (5.3), the cap, and the deadline: the archive deletes run evidence 90 days after creation (`infra/persistent/archive.tf` lines 52 to 56), and the manifests' artifacts expire at 2027-03-22T09:48:22Z. The dispatch must succeed before 2027-03-22.

`docs/adr/review-map.md` gains this row after line 197:

```
| `docs/operations/c05-throttle-extract.md` | 002 004 013 014 015 016 017 020 022 023 | How the consumer items run |
```

### 5.8 The evidence pack (Q4)

docs/agents/factory-scenarios.md "Evidence pack" is written for an item with its own run, and exempts only items typed D. C05 is typed T and has no run. The pack fills each entry this way:

| Entry | C05 |
|---|---|
| Scenario definition | Not applicable: nothing ran for C05. The report links K03's, unchanged |
| Expected outcome | `scenarios/C05/expected.yaml` |
| Results per repeat | The 15 members of 5.6 |
| Validity, completion, pod logs | Linked from `results/K03/2026-12-22.json`, unchanged |
| Verifier counts | Not applicable to C05, left absent, never zero. K03's are linked |
| Broker connection counts | Not recomputed. K03's are linked, and say `not captured` for consumer members |
| Versions, PU count, node size, region, times | Copied from K03's published JSON, with its SHA-256 `7884f4a24c1e43dcafa91255862e4792bfb0ed627942dd53537a6405014fffae` |
| Verdict and summary | 5.6 |

No verifier output decides C05, and neither pull request changes a mutation input. The receipt records the newest completed `verifier-c5-mutation.yml` run on `main`. On 2026-12-28 that was 52079986856, `success`, on `78819d6ba450e1d67b5fc7804b46aa412be8091f`. If the newest one has failed when pull request 2 is ready, publication waits.

## 6. Requirements

Pull request 1:

- R1. WHEN the workflow file is read, THEN it differs from the C18 extract workflow only as section 5.1 lists.
- R2. WHEN an input fails one of the seven enforced checks, THEN the script prints that check's reason, exits 1 and writes nothing under `--out`.
- R3. WHEN every check passes, THEN `--out` holds exactly the two files of section 5.3, with exactly the listed fields.
- R4. WHEN a broker name, client ID or any other field outside section 5.3 is in a report, THEN it is in neither file nor in the script's output.
- R5. WHEN a report holds a throttle value above zero, THEN the script exits 0 and copies it.
- R6. WHEN the script calls `az`, THEN the arguments are exactly those of section 5.2.
- R7. WHEN pull request 1 merges, THEN `scenarios/C05/expected.yaml` holds the text of section 5.5, before any extract run exists.

Pull request 2:

- R8. WHEN an input's SHA-256 differs from its pinned value, or the extract receipt's 15 objects or 2 manifests differ from section 5.2, THEN the generator exits 1 and writes nothing.
- R9. WHEN no throttle value was recorded for a member, THEN the JSON has `throttle_cnt` 0 and `throttle_max_ms` null, and the report says "none recorded" and never states that a throttle time of zero was measured.
- R10. WHEN the outcome is not `none_recorded`, THEN the generator prints `c05_verdict_stopped outcome=<outcome>`, exits 3 and writes nothing.
- R11. WHEN the outcome is `none_recorded`, THEN the generator writes both results files and the README row, and `--check` reproduces them byte for byte.
- R12. WHEN the results are published, THEN `git diff origin/main -- results/K03 scenarios/K03` is empty.

## 7. Invariants and safety rules

- The workflow has only `workflow_dispatch` and runs only on `main` (AGENTS.md hard safety rules 8 and 9).
- The job reads the archive and writes nothing to Azure. The identity's role would allow writes (`infra/persistent/archive.tf` line 24), so R6 is what enforces this.
- No agent session holds Azure credentials (rule 3). Tests replace `az` and the GitHub download with fakes.
- No account name, host name, tenant ID or subscription ID enters the repository or an artifact (rule 7). The account name is read from the pinned manifest at run time.
- The decision rules are merged before the values are seen, and are not changed to fit them ("Verdict integrity").
- If an existing test's fixture is rejected by a new check, the implementer does exactly one of two things. (a) It changes the fixture so that it passes, keeping every assertion and the boundary the test exercises. (b) Where invalid input is the test's purpose, it keeps the input and changes the expected values to exactly what the plan's checks produce. It never removes a case, loosens an assertion or changes a check, and it lists each change in the implementation notes. None is expected, because no existing check changes.

## 8. Test map

Pull request 1: `infra/scripts/tests/test_c05_throttle_extract.py`. The fixture is one member with two reports. Report 1: `age` 15000000, `time` 1000, `rxmsgs` 2, `rxmsg_bytes` 600000. Report 2: `age` 30000000, `time` 1015, `rxmsgs` 5, `rxmsg_bytes` 1500000. Each has the brokers `ns.example/0` (`learned`, `nodeid` 0, `req.Fetch` 3 then 9) and `GroupCoordinator` (`logical`, `nodeid` 0, `req.Fetch` 0), every `throttle` value 0, and one extra field, `nodename`.

| Req | Test | Input | Expected |
|---|---|---|---|
| R1 | `test_workflow_matches_c18_extract` | both workflow files as YAML, with the values section 5.1 names replaced | equal |
| R2 | `test_manifest_hash_mismatch` | one byte of the manifest changed | `manifest_hash_mismatch`, no output |
| R2 | `test_manifest_destination` | container `other`; then a host name part of 24 characters; then of 25 | fails; passes; fails, with `manifest_destination_invalid` |
| R2 | `test_manifest_object` | object absent; bytes plus 1; `gap_code` `x` | `manifest_object_mismatch` each |
| R2 | `test_download` | `az` exits 1; one byte changed; one byte added | `object_download_failed`; `object_hash_mismatch` twice |
| R2 | `test_row_shape` | line `{`; extra key; `client_ordinal` 2; ordinals 1, 3; ordinals from 2; `raw` a number; `raw` `[]`; duplicate broker key; empty file | `object_parse_failed` each |
| R2 | `test_statistics_shape` | `type` `producer`; equal `age` twice; `brokers` `{}`; `source` `other`; `req.Fetch` absent; `rx` `true`; `rx` -1; `nodeid` -2; `cnt` 0 with `max` 5 | `statistics_shape_invalid` each |
| R2 | `test_nodeid_minus_one` | `nodeid` -1 | passes |
| R3 | `test_projection` | the fixture | handles 1 and 2; `req_fetch` 3 then 9 on handle 1; the exact field lists of 5.3; `reports_read` 2; exactly two files |
| R4 | `test_no_names` | the fixture | `ns.example`, `GroupCoordinator` and `nodename` in neither file, nor in standard output or error |
| R5 | `test_positive_value` | `cnt` 1 and `min`, `max`, `sum` 40 on handle 1, report 2 | exit 0; `throttle_cnt` 1 and `throttle_max` 40 in that place only |
| R6 | `test_az_arguments` | the fixture | the argument list of 5.2 |
| R3 | `test_pinned_table` | the module constants | 15 objects, 44629522 bytes, 10 in C0, 5 in C1, every C1 role `witness` |
| R7 | `test_expected_outcome` | `scenarios/C05/expected.yaml` | the SHA-256 of the text of 5.5 with one final newline, computed by the implementer from this plan file |

Pull request 2: `make_results.py --self-test`, on the real inputs with one change per case.

| Req | Case | Expected |
|---|---|---|
| R8 | one byte of the rows file changed; one object hash changed in the receipt | exit 1 |
| R9, R11 | real inputs | outcome `none_recorded`; every `throttle_max_ms` null; files written |
| R10 | `throttle_cnt` 1 and `throttle_max` 1 in one entry | `recorded`, exit 3 |
| R10 | `throttle_cnt` 1 and `throttle_max` 0 in one entry | `zero_recorded`, exit 3 |
| R10 | one `age` step of 22500000, then of 22500001 | covered; then `inconclusive`, exit 3 |
| R10 | one member's first `age` 22500000, then 22500001, with its later ages moved by the same amount | covered; then `inconclusive`, exit 3 |
| R10 | one handle's `req_fetch` 9 in one report, and the handle absent from the next | `inconclusive`, exit 3 |
| R10 | one handle's `req_fetch` 9 in one report and 3 in the next | `inconclusive`, exit 3 |
| R10 | a handle whose `req_fetch` is 0 in every report, absent from a later report | covered |
| R10 | one member's last `rxmsg_bytes` 0 | `inconclusive`, exit 3 |
| R10 | one member removed; one member's `req_fetch` all 0 | `inconclusive`, exit 3 |
| R10 | a positive value and a removed member together | `recorded`, exit 3 |

If the real inputs give another outcome, the implementer stops (section 13), and the "real inputs" case does not apply.

## 9. Deployment assumptions

No offline test covers these. Both wait for Hari (Q3). Neither can make a result wrong, because a failure ends the job before the upload.

- **D1. The workflow can still read the archive.** Reads: the C18 extract, [run 46281980490](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/46281980490), succeeded on 2026-11-29 with the same steps, environment and runner label `gh-linux` (`GET actions/runs/46281980490/jobs`). K03's own archive steps wrote and read back these objects on 2026-12-22, on the same label. The newest completed read is [run 52096352609](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52096352609) of `scenario.yml`: both jobs requested `gh-linux`, and their `Archive phase evidence` steps, which upload to `run-evidence` and read each object back, succeeded on 2026-12-27 (`GET actions/runs/52096352609/jobs`). Each `az` call was a new process and so a fresh connection. The extract job had no other load; the archive steps ran under their own transfers. Later changes to the role or network are not shown by these reads.
- **D2. The 15 objects still exist.** The deletion rule is 90 days. The manifests record each object as `verified` on 2026-12-22. No session can read the account, so nothing newer shows it.

## 10. Acceptance

Pull request 1:

1. `python3 -m unittest discover -s infra/scripts/tests -p 'test_c05_throttle_extract.py' -v`: every test of section 8 passes.
2. `python3 scripts/azure-trigger-gate.py` and `bash infra/scripts/lifecycle/check-offline.sh`: exit 0.
3. `npm run check:docs`: no warning on a changed file, or each explained.
4. `LC_ALL=C grep -nP '[^\x00-\x7F]'` on the changed files: no output.
5. `git diff --name-only origin/main...HEAD`: exactly the six paths of section 4.
6. The required checks pass, and Hari merges.

**The dispatch**, after that merge. The control session of #1061 dispatches `c05-throttle-extract.yml` on `main` and records it in a `## Control action` comment.

- Cap: two dispatches. The second is allowed only when the first ended before the `extract` step or with `object_download_failed`. Any other failure goes to Hari.
- Exhaustion action: record the gap and continue with other work. Pull request 2 stays blocked, and Hari decides.
- Completion evidence: a `success` run whose artifact holds the two files.
- Time: the C18 job took 40 s once a runner started, and 21 min from dispatch to end. This job should be similar (estimate, 2026-12-28; basis: that run). It uses no ephemeral layer.
- It needs no rehearsal: it runs no scenario.

Pull request 2, with the inputs in a folder outside the repository:

1. Each ZIP's SHA-256 equals the `digest` GitHub lists. The pods artifacts are 17538962499 (`dcbbc75968df77d3ec0305ba8731bec55e75e7fe879c1e9441240f29ff919bdd`) and 17546443054 (`e403d750c221aefd7a1d70773e8ccb9ed442ba68393a21a6420f9dcb43496276`).
2. `make_results.py --inputs <folder>`, then with `--check`, then with `--self-test`: exit 0 each.
3. R12's command: no output.
4. Items 3 and 4 of pull request 1, on this pull request's files, and exactly the five paths of section 4.
5. The required checks pass. Hari approves the verdict and merges.

## 11. Deferred work

None. The dispatch is an authorized later step (section 10), not deferred work. Testing what a throttled fetch returns stays parked under #155.

## 12. Plan-check answers

(a) Nothing scales with an unknown number: 2 manifests, 15 objects, 44629522 bytes, at most two dispatches.

(b) The plan is stricter than the issue in three ways: it pins the rules before the extract, it publishes the timeout counters, and it has a coverage rule. Each protects the claim "none recorded". It is not broader: one run, no new load.

(c) Not on `main` or in the pull requests: the two manifests and two pods artifacts, pinned by hash; the 15 objects, pinned by hash, with D2; the raw report format, checked against its writer (`KafkaNativeMonitoringCapture.cs`, `RawRow`), the archive's row check (`infra/scripts/phase/archive_native_monitoring.py`, `chunk`) and librdkafka's source; and the extract artifact, pinned by the implementer of pull request 2.

(d) Routes:

| Route | Evidence at the base commit |
|---|---|
| `Lifecycle verification`, script tests | `.github/workflows/dotnet-verification.yml` line 443 runs every `infra/scripts/tests/test_*.py` |
| `Lifecycle verification`, workflow lint | `infra/scripts/lifecycle/check-offline.sh` lines 166 to 175 lint every other workflow with `actionlint`. Its concurrency list (line 58) does not name the C18 extract, and need not name this one |
| `.NET verification`, trigger gate | `scripts/azure-trigger-gate.py` accepts the C18 workflow, which has the same trigger, environment and permissions |
| `.NET verification`, review map | `scripts/tests/test_review_reading.py`, `RealTableTests`, needs a valid table. The new row copies the form and record numbers of line 197 |
| `Codex review gate` | A review outcome, not a route |
| Archive access | `infra/persistent/archive.tf` lines 19 to 28; D1 |
| Reading `expected.yaml` | `tests/Parchwell.Scenarios.Tests/ProducerSubjectDefinitionTests.cs` line 50 lists only `scenario.yaml` files, `scenarios/F01` and `scenarios/F02` already have none, and the scenario loader never opens `expected.yaml` (`src/Parchwell.Scenarios/Loading/ScenarioLoader.cs` line 9), so a folder without `scenario.yaml` breaks nothing |
| README and `results/` | Hari's merge. No script checks the row |

(e) Checks and their inputs. Checks 1, 3 and 5 compare with constants in the script. Checks 2, 6 and 7 compare with fixed patterns, key lists and value lists in the script. The account name used for the download comes from the manifest, after check 1 has matched the manifest to its constant. In pull request 2, the pinned hashes are constants in the generator, and the member list and the 22500000 limit are constants equal to `expected.yaml`. No check takes its rule from the data it judges.

(f) none. The plan deletes no rule text.

## 13. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when:

- a contract, a requirement or the scope needs to change;
- #1061 does not have `ready-for-agent`, or a question in section 14 is open;
- a pinned hash differs from a fresh download;
- the outcome is `recorded`, `zero_recorded` or `inconclusive`. The handoff gives the member, report, handle and value, and pull request 2 is not opened;
- pull request 2 would start before pull request 1 has merged and an extract run has succeeded.

## 14. Open questions for Hari

- **Q1. Do you approve the public fields of section 5.3?** They go into a public GitHub artifact as soon as the job succeeds, whatever the values are. So a value above zero would be visible there before you have reviewed it, although no result would be published. Recommended: yes. The rows are synthetic counters without names, and every scenario run already uploads its artifacts this way.
- **Q2. Do you approve the text of `scenarios/C05/expected.yaml` in section 5.5?** It allows only `untestable` or a stop. Recommended: yes.
- **Q3. Do you approve the dispatch, capped at two, and accept risks D1 and D2 by name?** Recommended: yes. This part needs your thumbs-up on the approval comment.
- **Q4. Do you accept the evidence pack of section 5.8?** The rule has no case for a tested item without its own run. Recommended: yes, for C05 only.

## 15. Sources

- Issue comments, runs and artifacts linked above, read through GitHub REST on 2026-12-28. The object table was read by script from the two manifests.
- librdkafka v2.16.0, fetched with `curl` on 2026-12-28. SHA-256: `src/rdkafka_op.c` `6fdcbcc4e76adb7260de0572e48ed53986414ece262009d1b7e2a04dc202c554`; `src/rdkafka_fetcher.c` `f9a8301b7437eaafac1268f20902af727e3653e5f49ffefaafd97e9365b48427`; `src/rdkafka.c` `57ea67830c2d41089258c400b46f902e2d55b45a3ffe125d3010e5c0be0b8a67`; `src/rdavg.h` `4ae8900f63cf85aa9ea3b311854a2ec5d7ed6b220d56e49277259c151204c27e`; `src/rdkafka_broker.c` `f2e2bed44d741ba3821a1429942133ab263665b55e6f6b471316e7af95c1603d`; `src/rdkafka_metadata.c` `26b1250f16fa1a92a738935cd7b9cd3126e496ba41c152b9de3748e951f61fe4`; `src/rdkafka_buf.h` `bcc81548e9a105d5106673cbde7d47800c4053ef50d3b4865dcbf3f4cbc1fec4`; `STATISTICS.md` `a59fa89d915006a205f26e4894ae5962157112776863b8e88782395dc5f516d5`.
- The Microsoft guide of section 3, fetched with `curl` on 2026-12-28, SHA-256 `591a8a80f6790aa88785daad5be7a5fbb7589849ac9b212e3e4225b068a6f54a`.

## Reading list

The two `results/C05/<date>` files have no entry, because their date is the day of the extract run.

```reading-list
base 03018d5b32483dd1dfa92b47d0f33dddd1443693
change scenarios/C05/expected.yaml
change .github/workflows/c05-throttle-extract.yml
change infra/scripts/phase/c05_throttle_extract.py
change infra/scripts/tests/test_c05_throttle_extract.py
change docs/operations/c05-throttle-extract.md
change docs/adr/review-map.md
change README.md
change docs/operations/evidence/issue-1064-c05-verdict/make_results.py
change docs/operations/evidence/issue-1064-c05-verdict/receipt.md
section docs/adr/review-map.md lines 190-200
section README.md line 34
section docs/blueprint.md line 648
section .github/workflows/c18-attribution-extract.yml lines 1-67
section infra/scripts/phase/c18_attribution_extract.py lines 1-284
section infra/scripts/tests/test_c18_attribution_extract.py lines 1-251
section docs/operations/c18-attribution-extract.md lines 1-40
section infra/scripts/rejudge/smoke.py lines 20-45
section infra/scripts/phase/archive.py lines 2399-2450
section infra/scripts/phase/archive_native_monitoring.py symbol chunk
section infra/persistent/archive.tf lines 1-60
section infra/scripts/lifecycle/check-offline.sh lines 55-80
section infra/scripts/lifecycle/check-offline.sh lines 160-180
section .github/workflows/dotnet-verification.yml lines 295-315
section .github/workflows/dotnet-verification.yml lines 438-452
section scripts/azure-trigger-gate.py lines 1-80
section src/Parchwell.Kafka/Statistics/KafkaNativeMonitoringCapture.cs lines 190-420
section src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs lines 75-76
section src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs lines 139-162
section tests/Parchwell.Scenarios.Tests/ProducerSubjectDefinitionTests.cs lines 45-55
section scripts/tests/test_review_reading.py symbol RealTableTests
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs lines 100-112
section src/Parchwell.Scenarios/Loading/ScenarioLoader.cs lines 1-20
section scenarios/profiles/k03-consumer.yaml lines 1-21
section scenarios/profiles/c01-consumer.yaml lines 1-22
section scenarios/profiles/c03-consumer.yaml lines 1-22
section scenarios/profiles/c04-consumer.yaml lines 1-22
section scenarios/profiles/c07-consumer.yaml lines 1-21
section results/K03/2026-12-22.md lines 1-60
section results/K03/2026-12-22.json lines 1-40
section docs/agents/factory-scenarios.md heading Evidence pack
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory-control.md heading Scenario workflow dispatch
section docs/agents/factory.md heading Item lifecycle
section AGENTS.md heading Hard safety rules
section AGENTS.md heading Verdict integrity
```
