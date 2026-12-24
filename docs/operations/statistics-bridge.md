# Kafka statistics bridge

The statistics bridge captures librdkafka reports and produces broker evidence and .NET monitoring metrics. The harness reads the evidence directly for scenario results and the throttle probe. A complete statistics capture does not establish the full late-write guard or individual request-timeout ordering.

The [agreed design][design] and [implementation plan][implementation] define this library delivery. It is reference-slice step 5a of issue 9. [CT telemetry and statistics inputs][ct-plan] adds capture-only completion and shared [telemetry registration](telemetry.md). Worker integration, durable evidence storage and independent probe evaluation remain follow-on work.

## Register and attach

Register an `IKafkaStatisticsEvidenceSink` implemented by the consuming harness, then call `AddParchwellKafkaStatistics`. Its required options have no defaults: `MaxSnapshotCharacters` bounds UTF-16 characters per JSON string, `QueueCapacity` bounds waiting reports, `MaxBrokerSeries` bounds distinct tracked broker keys per session, and `CompletionTimeout` bounds completion. Invalid or missing budgets fail startup validation.

The following values are synthetic configuration examples, not measured sizing recommendations or production defaults:

```csharp
services.AddSingleton<IKafkaStatisticsEvidenceSink>(evidenceSink);
services.AddParchwellKafkaStatistics(options =>
{
    options.MaxSnapshotCharacters = 256_000;
    options.QueueCapacity = 32;
    options.MaxBrokerSeries = 16;
    options.CompletionTimeout = TimeSpan.FromSeconds(45);
});

var factory = provider.GetRequiredService<KafkaStatisticsBridgeFactory>();
await using var session = factory.Create(new KafkaStatisticsIdentity(
    scenarioId, runId, KafkaClientRole.LoadGenProducer, podName));

using var producer = new ProducerBuilder<string, string>(configuration)
    .SetStatisticsHandler((_, json) => session.Capture(json))
    .Build();
```

Create a fresh session before each client is built. The baseline factory still supplies native configuration; the composition root attaches the callback. No client wrapper is introduced. The native report's client ID and producer/consumer role must agree with the supplied identity, and a session cannot change native client lifetimes.

The existing baseline interval is `15000` ms under [ADR-007 and the baseline contract][baseline]. Setting that interval alone does not collect evidence. The pinned [producer][producer] and [consumer][consumer] builders allow one statistics handler; it feeds both outputs through this bridge.

## Capture and evidence

`Capture` first registers an in-flight callback, then timestamps receipt through `TimeProvider` and attempts a bounded enqueue without waiting. A separate worker parses each accepted report once, copies supported fields into immutable records and delivers the original JSON with parsed samples and diagnostics to the sink. The callback does no sink I/O or metric export work.

The parser requires native client `name`, `client_id`, `type`, `ts`, `time`, `age` and `brokers`. Each broker supplies its identity/state, `req_timeouts`, `disconnects`, `txretries`, `txerrs`, `rxerrs`, throttle `cnt/max` and RTT `cnt/p99`. Selected-field type, range and presence errors reject the typed snapshot. Ordinary additional native fields are allowed. Duplicate JSON properties and disagreement between a broker dictionary key and its name are rejected. Native JSON definitions, units and asynchronous consistency limitations are in [librdkafka v2.16.0][statistics].

Original reports within the snapshot budget remain available even when parsing fails. Oversized reports are rejected without retaining their excessive contents. A callback that cannot immediately acquire the session's state gate records `capture_contention` rather than waiting. Contention, queue/series overflow, parse failures, counter resets and sink failures leave persistent evidence-quality diagnostics. Later good reports do not erase a gap. The completion result carries failures even if a failed sink could not save a diagnostic report. Raw JSON belongs in evidence storage rather than ordinary operator logs.

The sink must honor cancellation. Completion remains bounded if a sink does not cooperate, but cannot claim that blocked evidence was saved. The host owns storage and the Kafka client; the session owns capture processing.

## Catalogue and metrics

The [closed scenario catalogue][catalogue] remains in `Parchwell.Scenarios`. A later harness adapter maps its validated IDs and roles to these typed fields. `Parchwell.Kafka` takes no dependency on the scenarios library.

Inventory traceability follows the [frozen inventory and amendment][inventory]: A01 uses the broker timeout observations, H01 uses throttle and disconnect observations, H02 requires pod-derived client identity for correlation, and B10 shares producer guard inputs. H02 consumer-lag collection remains later work.

| Scenario ID | Typed broker field | Instrument | Unit |
|---|---|---|---|
| `stats.broker.throttle.max` | `Throttle.Value`, when `Throttle.Count > 0` | `kafka.broker.throttle.max_ms`, histogram | ms |
| `stats.broker.req_timeouts` | `RequestTimeouts` | `kafka.broker.req_timeouts`, counter | count |
| `stats.broker.disconnects` | `Disconnects` | `kafka.broker.disconnects`, counter | count |
| `stats.broker.rtt.p99` | `RoundTripTime.Value`, when `RoundTripTime.Count > 0` | `kafka.broker.rtt.p99_us`, histogram | us |

`stats.broker.req.produce` and `stats.topic.batchcnt` have no typed field. They name the `Produce` key of each broker's `req` counters and each topic's `batchcnt` window in the original report ([librdkafka v2.16.0][statistics]). STATISTICS.md says only that a `req` key is the request name; the name `Produce` comes from [rdkafka_proto.h](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_proto.h#L102) and is emitted by [rdkafka.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka.c#L1851-L1863). The typed parser does not read them. For B06 and B07, `BatchingEvidenceRecorder` reads them from the original reports kept in evidence ([Verifier contract](verifier-contract.md)). `stats.broker.req.produce` counts Produce requests sent, not messages ([rdkafka_broker.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_broker.c#L2976-L2977)), and `stats.topic.batchcnt` adds one sample per Produce request built, equal to its message count ([rdkafka_request.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_request.c#L5100-L5103)). Inferred from the cited code, not stated in STATISTICS.md: both measures count a retried message again, because librdkafka moves retryable messages back to the partition queue and lets a new request be built ([rdkafka_request.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_request.c#L4666-L4675)).

The probe reads `stats.broker.throttle.max` from captured evidence, with the role and threshold in its declaration. Missing or unusable evidence makes it inconclusive and blocks gated execution under the [scenario contract][scenario]. KQL is not the probe's evidence source.

The meter is `Parchwell.Kafka.Statistics`. Tags are `scenario`, `run`, `role`, `client_id` and `broker`. Session IDs and native timestamps remain in evidence. Topic, partition, tenant and message dimensions are excluded from this initial bridge. These dimensions follow decision 9 of the agreed design. The broker-series limit applies within a session; it does not bound distinct run or client identities across executions. Later exporter integration must validate that cardinality and its ingestion cost.

Evidence preserves cumulative native counts. Metrics receive increments, including the first cumulative value from zero for the fresh client lifetime. A decreasing counter is permanently quarantined from delta export for that series. Guard fields `TransmissionRetries`, `TransmissionErrors` and `ReceiveErrors` retain `txretries`, `txerrs` and `rxerrs`; they introduce no selectable IDs or monitoring instruments.

Each nonempty native window contributes its summary once to a histogram. Empty windows (`cnt=0`) have a null typed summary value and emit no fabricated zero. A positive-count window with `max=0` is an observed zero and emits a zero measurement. Histogram counts count window observations. RTT window p99 values cannot reconstruct a run-wide request p99.

A successfully retained attributed report can complete capture even when all its throttle windows are empty. That is neither missing capture nor a measured zero. The [adopted probe decision][probe-decision] assigns independent coverage and the absence of a positive sample to the verifier; this library produces no probe classification. C5 has not yet integrated that decision.

The library uses the [.NET 10 metrics API][histogram]. Its [telemetry registration](telemetry.md) registers this meter with the pinned Microsoft OpenTelemetry distribution and explicitly retains histogram min/max. Registration and offline export tests do not establish backend delivery. The blueprint's queries, cardinality and ingestion cost still require integration validation.

## Drain, completion and clock proof

After the producer is drained, call `CompleteAsync(cancellationToken)` while keeping the client alive and its callbacks served. The producer's [Flush contract][flush] concerns outstanding requests and delivery callbacks; it promises no fresh statistics report. Capture-only completion waits for a validated snapshot with at least one broker, generated strictly after its post-drain boundary and successfully written to the evidence sink. It then stops capture and finishes all accepted work within its configured deadline.

`KafkaStatisticsCompletion.FirstPostDrainTimestampMicroseconds` retains that first successfully written qualifying report's native timestamp. It is null if no report qualified or the compatibility overload was used. `MissingBrokers` is empty in capture-only mode because the caller supplies no inventory. Neither empty missing brokers nor `IsComplete=true` proves independent broker coverage. A blocked or failed sink cannot establish capture-only coverage; a successful sink operation proves only the sink contract, not additional durability.

The compatibility `CompleteAsync(expectedBrokerNames, cancellationToken)` overload remains for existing workers. It validates the bounded expected broker names, requires fresh coverage of that set and reports missing names exactly as before. It shares capture, finite deadlines, accepted-work drain and atomic finalization with the new overload. Either overload may be called only once per session.

Callback receipt after drain is insufficient: a queued report may have been generated earlier. Native [report generation][generation] records `ts` from [rd_clock][native-clock] while formatting the JSON. On Linux, this is `CLOCK_MONOTONIC` in microseconds. The .NET 10 [system TimeProvider][time-provider] delegates to [Unix Stopwatch][stopwatch], through [System.Native][pal-time], to minipal's Linux `CLOCK_MONOTONIC` path [implementation][dotnet-clock]. Its timestamps are nanoseconds on this path.

The same-host comparison between these two implementations is an inference from that pinned source chain: on Linux with `TimeProvider.System`, they call `CLOCK_MONOTONIC` on the same host, with native `ts` reported in microseconds and .NET timestamps in nanoseconds. Production freshness comparison is enabled only on that platform/provider combination. The session rounds the captured boundary up to microseconds and retains it as `KafkaStatisticsCompletion.DrainBoundaryMicroseconds`, including on an incomplete receipt; it remains null when the clock is unverified. Completion behavior is unchanged: a qualifying report must have native `ts` strictly greater than the rounded boundary, and equality does not satisfy LoadGen's freshness rule. Other providers/platforms return an unverified-clock/incomplete result. Tests model the native clock through an internal seam, without exposing a caller-controlled assertion of clock compatibility in the public interface.

Missing expected broker keys in compatibility mode, an empty stream or only empty-broker reports in capture-only mode, stale reports, source-clock uncertainty, prior capture failures, cancellation and deadline expiry prevent complete statistics status. Disposing the session without successful completion does not establish final evidence. The harness must inspect the returned status before accepting evidence.

Completion freezes capture membership at an atomic boundary after diagnostics are collected. A callback is in flight from its registration until the session queues or refuses its report. When the report is queued, the registration ends before the session releases its state gate. A callback whose report is queued is therefore never in flight at the boundary, even if its thread has not returned yet. A callback still in flight at the boundary has a report that the session did not accept. It makes the result incomplete with `capture_loss`, even if a diagnostic arrives later, and so does capture loss recorded before the boundary. Cancellation and elapsed deadline are checked again after the boundary so a delayed cancellation callback cannot hide an earlier cancellation or expiry. A cancellation observed during those final checks may conservatively make the result incomplete. Calls after the boundary cannot join the captured evidence or revise the returned result. Completion closes capture before it drains accepted work: when its post-drain wait ends, or at once when the clock is unverified or the session was disposed. A callback that starts after capture closes is ignored and not part of the session's evidence. It is not queued, adds no diagnostic and does not make the result incomplete. A callback that started before capture closed and is refused because capture has closed records capture loss.

`expectedBrokerNames` in the compatibility overload remains the independently supplied expected set of native report keys for the bound client session; it is not a complete broker-lifecycle inventory. Under [ADR-013][adr-013] and the [approved verifier plan, revision 4](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/80#issuecomment-6235834239), expected-broker and first post-drain coverage checks remain, together with a stable set of `learned`, `configured` or `logical` broker names from the first persisted report through the first post-drain report. A broker handle created and destroyed entirely between reports may go unobserved; revision 4 accepts this sampled-coverage residual, so that interval alone is not a lifecycle-invalidity gate. Statistics completeness is only one input to the verifier's decision. Nonzero guard counters, missing required evidence and delivery/request ambiguity remain reasons for the harness/verifier to reject authoritative outcome totals under ADR-013.

C4 must adopt the capture-only API and preserve its drain boundary and first post-drain timestamp in its separately planned evidence contract. It must not populate an independent expected-broker list from the new empty `MissingBrokers` result. C5 independently checks that the start-line inventory is a subset of observed brokers, allowing extra observed brokers, and checks the stable learned/configured/logical broker set from the first persisted report through the first post-drain report. A producer-derived inventory cannot replace start-line evidence. Native source parsing, stable-set judgement and the complete ADR-013 oracle remain outside this library.

C5 must also preserve strict generation freshness when integrating this API: the current `StatisticsChecks` selection uses `ts >= boundary`, whereas the bridge requires `ts > boundary`. CT records this discrepancy without changing verifier code. C4/C5 must check the merged API and real output when implementing their integrations. Their host/providers remain alive through worker shutdown, using the finite shutdown budgets owned by those plans; export failure must not change sink evidence or verifier results.

`producer.request_timeout` remains a separate request-level evidence requirement. A broker timeout count has no individual request identity or event ordering. Revised issue 14 and load-generator step 6 must settle and implement that channel before A01 can claim which timeout fired first.

## Verification

Run `./scripts/verify-dotnet.sh` with the pinned SDK and the repository's documented Docker setup. The bridge tests use in-memory sinks, `MeterListener`, controlled time and independent expectations. Selected real producer reports originate in the [existing v2.16.0 phantom-spike evidence][fixtures]; synthetic fixtures explicitly cover throttle, consumer and failure cases.

The CT delivery adds no Azure run, result, verdict, scenario prediction or request collector. [Telemetry registration and its validation receipt](telemetry.md) cover the shared exporter setup; live RBAC, ingestion and exporter impact remain gate-2 validation. The [CT plan][ct-plan] identifies the worker and verifier integration obligations.

[design]: https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/59#issuecomment-6193879131
[implementation]: https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/59#issuecomment-6195827324
[baseline]: kafka-baseline.md
[scenario]: scenario-contract.md
[catalogue]: ../../src/Parchwell.Scenarios/Contracts/MeasurementCatalog.cs
[adr-013]: ../adr/ADR-013.md
[inventory]: ../blueprint.md#12-scope-cuts
[statistics]: https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md
[producer]: https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/ProducerBuilder.cs
[consumer]: https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/ConsumerBuilder.cs
[flush]: https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/IProducer.cs
[generation]: https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka.c#L1892-L1915
[native-clock]: https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdtime.h#L85-L111
[time-provider]: https://github.com/dotnet/runtime/blob/v10.0.13/src/libraries/Common/src/System/TimeProvider.cs#L83-L97
[stopwatch]: https://github.com/dotnet/runtime/blob/v10.0.13/src/libraries/System.Private.CoreLib/src/System/Diagnostics/Stopwatch.Unix.cs#L8-L14
[pal-time]: https://github.com/dotnet/runtime/blob/v10.0.13/src/native/libs/System.Native/pal_time.c#L82-L85
[dotnet-clock]: https://github.com/dotnet/runtime/blob/v10.0.13/src/native/minipal/time.c#L76-L90
[histogram]: https://github.com/dotnet/runtime/blob/v10.0.13/src/libraries/System.Diagnostics.DiagnosticSource/src/System/Diagnostics/Metrics/Histogram.cs
[fixtures]: phantom-spike/evidence/2026-10-14/experiment.json.gz

[ct-plan]: https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/159#issuecomment-6385942684
[probe-decision]: https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/138#issuecomment-6384660536
