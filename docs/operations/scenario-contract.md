# Scenario declaration contract

Parchwell.Scenarios loads scenario declarations and profiles and composes Kafka settings. Under [ADR-020](../adr/ADR-020.md), workers use these packaged inputs in-process; the chart receives identifiers and infrastructure data. A valid declaration is not evidence that deployment or measurement collection has run.

## Input and ownership

The caller registers an IScenarioSource, required positive ScenarioLoadOptions budgets and the Kafka roles used by the scenario. AddParchwellScenarios registers startup validation and the concrete loader and resolver. Sources return fresh TextReaders; the loader owns and disposes each reader, including on failure or cancellation. Workers supply the image's scenario/profile source under [ADR-020](../adr/ADR-020.md).

LoadAsync(id) requests only scenarios/<id>/scenario.yaml and its validated profile under scenarios/profiles/. It never requests expected.yaml. IDs must match the requested frozen inventory item. The two exceptions are `K03-producer` and `K03-heap-limit`, harness names for K03 ([Producer subject declaration](#producer-subject-declaration)). Executable scenario phases are owned by ScenarioPhases: A01 runs probe, C0 and C3; B04, B06, B07 and B10 each run C0 and C1. B10 has no committed scenario file yet. Profile references are profiles/<slug>.yaml, with no absolute paths, URLs, backslashes or parent traversal.

Each document is bounded by MaxDocumentCharacters (UTF-16 reader characters), MaxNestingDepth (mapping/sequence nesting), MaxScalarCharacters and MaxParserEvents (all YAML parsing events). There are no default budgets. A reader is bounded before event parsing, and limit excess is rejected rather than truncated. Cancellation applies to opening, reading and parsing. Ordinary block and flow YAML is accepted. Duplicate/unknown/case-mismatched fields, multiple documents, anchors, aliases, merge keys and explicit tags are rejected. Diagnostics include logical source, field path, stable code and YAML location when available. Code comparisons must follow the [documented migration](#diagnostic-code-migration-issue-61) when upgrading.

## Diagnostic code migration (issue 61)

[Issue 61](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/61) requires one diagnostic code convention across the declaration reader and resolver. This implementation uses snake_case, matching the declaration reader. Consumers upgrading from [PR 60](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/60) must update comparisons and stored-code translations using the mapping below. The resolver no longer emits the old hyphenated spellings; it does not emit compatibility aliases.

| Previous resolver code | Replacement code |
|---|---|
| `baseline-metadata-coverage` | `baseline_metadata_coverage` |
| `baseline-metadata-value-mismatch` | `baseline_metadata_value_mismatch` |
| `cannot-activate-omitted-setting` | `cannot_activate_omitted_setting` |
| `invalid-baseline-metadata` | `invalid_baseline_metadata` |
| `invalid-baseline-omission` | `invalid_baseline_omission` |
| `invalid-baseline-snapshot` | `invalid_baseline_snapshot` |
| `invalid-baseline-value` | `invalid_baseline_value` |
| `no-op-override` | `no_op_override` |
| `setting-not-in-baseline` | `setting_not_in_baseline` |
| `setting-out-of-range` | `setting_out_of_range` |
| `unsupported-setting` | `unsupported_setting` |
| `wrong-role-setting` | `wrong_role_setting` |

This table covers each retained resolver code renamed by issue 61. The source comparison is the [previous resolver](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/d8b6efcab004f9c41e80a005591df61c522ab612/src/Parchwell.Scenarios/Resolution/ScenarioResolver.cs) against the [updated resolver](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/47bf0401830d9d51c57ebfbed82ee1d06fe9ba57/src/Parchwell.Scenarios/Resolution/ScenarioResolver.cs). Declaration-reader and YAML parser code spellings are unchanged. Structural declaration errors remain the loader's responsibility; the resolver no longer repeats that validation.

This is an explicit diagnostic API migration. The [YAML schema](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/47bf0401830d9d51c57ebfbed82ee1d06fe9ba57/src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs) remains unchanged by this redesign; the historical generated Helm values interface is removed by C7 under [ADR-020](../adr/ADR-020.md). Callers should treat diagnostic codes as stable outside documented migrations.

## Scenario schema

The initial schema_version is the contract literal 1. All named mappings are case-sensitive. Required root fields are schema_version, id, baseline, roles, profile, configurations, fault, repeats, gate and measures. No opaque extension maps are accepted.

- baseline is exactly Parchwell.Kafka.
- roles is a nonempty unique list of exact KafkaClientRole names.
- configurations is a nonempty map of identifier to role map to Kafka-key/replacement. Numeric and boolean replacements use plain scalars; the admitted string and omission forms are defined under [Single-action declarations](#single-action-declarations) and [Idle observation declarations](#idle-observation-declarations). An empty role map, including an empty configuration, is a valid baseline. Config/tenant/stage identifiers are ASCII slugs starting with a letter and containing letters, digits, underscore or hyphen.
- repeats is a plain decimal integer obeying the factory minimum. The policy literal is at least five; it is a repository rule, not a measurement ([factory plan template](../agents/factory-planning.md#plan-template)).
- measures is a nonempty unique list of maps with exactly id and role. The role must be declared and applicable to the closed logical catalogue. Native availability does not imply implemented collection.
- fault has exactly live and component. Either can be {kind: none}. A live declaration otherwise has kind: throttling and a nonempty unique configurations list. A component declaration otherwise has kind: toxiproxy_latency, configurations, direction: downstream and positive plain integer latency_ms. All configuration references must exist.
- gate is {kind: none}, or has kind: probe, configuration, repeats, predicate and configurations. The predicate has id: stats.broker.throttle.max, a declared applicable role, operator: greater_than and positive plain integer threshold_ms. The gate repeats obeys the factory minimum independently of full-run repeats. configurations is the nonempty unique list of gated full configurations, and the predicate measurement must also be requested in measures.

### A01 probe policy

A probe is a separate phase preceding full runs. Its C0 reference does not replace the later full C0 repeats. A01 attempts all five probe slots before phase judgement, with zero replacements. All five must supply usable evidence before any qualifying observation can pass the phase. With all five usable, any attributed throttle sample strictly greater than 20000 ms passes; five usable repeats without such a sample yield `untestable_at_build_scale`. Missing or unusable required evidence yields `inconclusive`. Only pass permits the gated full C0/C3 phases; controlled component execution remains independent.

Under [decision 6384660536](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/138#issuecomment-6384660536), complete, attributed statistics coverage with no positive throttle sample is usable and nonqualifying. This means no positive sample observed, not a measured zero. Absent optional sample values and references remain absent. An actually observed zero value remains observed zero. Missing or incomplete coverage remains inconclusive.

Preserve the existing usability prerequisites: evaluated/pass checks 3, 27 and 17-26, independent expected-broker coverage and post-drain completion, as identified by the [approved J8 contract](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/138#issuecomment-6383206899). Only the requirement for a positive sample is removed. Message validity and authoritative counts remain independently governed by [ADR-012](../adr/ADR-012.md)/[013](../adr/ADR-013.md) and the all-five-complete-valid phase rule; usable throttle evidence never manufactures counts.

This is the approved target policy. [C5/#162](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/162) owns its executable judge/verifier implementation and the matching verifier-contract text; C0 does not claim current code already implements it. The library itself is not a probe executor. expected.yaml assesses outcomes and never drives deployment.

## Profile schema

Required fields are schema_version, id, seed, tenants, documents_per_burst, payloads and stages. Version is the contract literal 1. The profile id is the filename slug. Seed is a plain signed decimal Int32; other numeric inputs below are positive plain decimal Int32 values. Quoted numbers, booleans, nulls, fractions and overflow are rejected. An optional `consumer` mapping holds exactly `processing_delay_ms`, a plain decimal integer from 0 to 60000; a scenario with `consumer_processing` requires it. An optional `target_partitions` is a list of 1 to 32 different plain decimal integers from 0 to 31 (`profile_target_partitions`); when present, the load generator sends each key to `target_partitions[CRC-32 of the UTF-8 key mod n]`, and otherwise the client's partitioner chooses.

- tenants is a nonempty list of {id, weight}, with unique identifiers.
- documents_per_burst is positive.
- payloads contains exactly uploaded, ocr-started, ocr-finished, classified and indexed. Each value is a nonempty list of {size_bytes, weight}, with unique sizes.
- stages is a nonempty ordered list of {id, offered_attempts_per_second, duration_seconds}, with unique identifiers. Weight sums and aggregate planned attempt arithmetic must not overflow Int64.

The seed, traffic weights, burst size and discrete payload distributions describe synthetic input. Stage schedules are finite and predetermined. Runtime observations cannot change rates, durations or worker count. A01 parameters remain separately approved planning inputs, never measured saturation claims. See the [blueprint workload](../blueprint.md#workload) and [ADR-008](../adr/ADR-008.md).

## Composition and output

ScenarioResolver receives KafkaConfigurationFactory in its constructor. Resolve(LoadedScenario) invokes only declared roles' existing factory methods. It returns immutable string settings, baseline metadata and omissions. It does not mutate or expose the mutable native baseline configuration. Each replacement additionally records scenario/configuration identity and source location; baseline metadata continues to describe initial emission.

Legacy LoadGenProducer replacements support request.timeout.ms and socket.timeout.ms (A01), and max.in.flight and the boolean enable.idempotence (B04). Ledger-run LoadGenProducer replacements support acks from -1 to 1000 (B06) and linger.ms from 0 to 900000 (B07). librdkafka types linger.ms as a float; admitting whole milliseconds only is repository policy. A numeric baseline may carry a leading sign, as the acks baseline -1 does, and must still be a 32-bit integer. [Single-action declarations](#single-action-declarations) and [Idle observation declarations](#idle-observation-declarations) define the additional keys, activation and omission cases. Integers must be plain decimals within the pinned native ranges; booleans must be the plain literals true or false. Every replacement must differ from the baseline. Reject other keys, aliases and wrong roles. Empty configurations remain valid. Do not impose timeout-ordering constraints. Sources: [request timeout](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_conf.c#L1797-L1802), [socket timeout](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_conf.c#L576-L585), [merged baseline contract](kafka-baseline.md), [acks and linger.ms](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md). EnrichmentConsumer replacements also support `max.poll.interval.ms` from 1 to 86400000 (C03). EnrichmentConsumer replacements also support `session.timeout.ms` from 1 to 3600000 (C01; C08 may still omit it) and the boolean `enable.auto.offset.store` (C10). EnrichmentConsumer replacements also support the boolean `enable.auto.commit` (C09).

Workers consume the resolved scenario/profile and effective Kafka configuration in-process under [ADR-014](../adr/ADR-014.md) and [ADR-020](../adr/ADR-020.md). There is no values-generator program or generated comparison contract in the target design. The chart's interface is the identifier, infrastructure, image and bounds interface fixed by the [#138 item plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/138#issuecomment-6383206899). C7 removes the obsolete generator implementation. expected.yaml is never a resolver input.

## Single-action declarations

The [approved S2 plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/213#issuecomment-6425997798) admits B01, B03, B05, C08, C12 and F04 as single-action items. The ten existing root fields remain required; single_action is an additional field required only for the six single-action items. Each item retains a validated profile, but single-action execution uses its declared action rather than generating the profile workload. `expected.yaml` remains assessment-only.

`single_action` contains only `configurations`. Each configuration requires `action`, `role`, `topic`, `partition`, `payload_bytes`, `window_ms`, `token_scope` and `match`. Optional field `terminal_rule` is required on C08 C1, F04 C2 and F04 C3 with the values in the [parent plan, Revision 7](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/210#issuecomment-6415356278), 'Terminal rules', and is rejected on every other configuration, including explicit `standard`; absent rows resolve to `standard`. The approved plan's experiment table fixes their literals, configuration membership, deltas and ordering. Kubernetes identities are separate from Kafka roles. The loader's additional checks are a closed list:

1. Closed mappings and required fields: `mapping_required`, `unknown_field`, `required_field`.
2. Admitted item, exact configuration set and declared action role: `single_action_item`, `single_action_configurations`, `single_action_role`.
3. Exact table inputs: `single_action_action`, `single_action_topic`, `single_action_partition`, `single_action_payload`, `single_action_window`, `single_action_token_scope`, `single_action_match`. Numbers require plain decimal Int32 (`int32_required`); strings require non-null scalars (`scalar_required`).
4. Exactly five repeats, no live/component fault, no gate, and the two declared single-action measures per action role: `single_action_repeats`, `single_action_fault`, `single_action_gate`, `single_action_measures`.
5. Exactly the approved deltas, including C08's omissions: `single_action_deltas`.
6. No single_action field on the ledger-run items A01, B04, B06 and B07, and a required declaration on the six new items: `single_action_unexpected`, `single_action_required`.
7. Exactly the terminal-rule literals and presence requirements: `single_action_terminal_rule`.

Producer additions are integer `message.max.bytes` and `message.timeout.ms`, string `compression.type` and activating string `transactional.id`. B05 also uses the existing idempotence and in-flight overrides. EnrichmentConsumer additions are `group.protocol` and `group.id`; only C08 may omit `session.timeout.ms`, `heartbeat.interval.ms` and `partition.assignment.strategy`. `heartbeat.interval.ms` is otherwise an integer override from 1 to 3600000, which only C02 uses. `partition.assignment.strategy` is otherwise a string override whose only allowed value is `cooperative-sticky`, which only C07 uses ([librdkafka v2.16.0 configuration](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md), line 130, lists `range`, `roundrobin` and `cooperative-sticky`); the baseline `range,roundrobin` is not an allowed value, so it is rejected as `setting_out_of_range`. The shared consumer baseline omits `debug` with pinned native provenance. The scenario activates `debug=cgrp` only for C08 C1 EnrichmentConsumer and `debug=topic,fetch,metadata` only for F04 C2 VerifierConsumer; other C08/F04 rows retain the omission. The [parent plan, Revision 7](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/210#issuecomment-6415356278), 'Terminal rules', owns this selection. The omission literal is plain `omit`, never YAML null or quoted `omit`. Strings are admitted by key policy; quoted numeric and boolean replacements remain invalid. Native ranges and enums come from [librdkafka v2.16.0 configuration](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md) and [construction checks](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_conf.c). No 256-character loader limit is imposed on group.id, because C12 must send both declared lengths to the client.

Resolution preserves baseline provenance and records explicit scenario omissions separately. Workers construct from the complete resolved dictionary so omitted keys cannot reappear through a second baseline overlay. Only F04 C3 selects the storage token audience; other configurations retain the namespace audience. The evidence wire format is owned by the [single-action contract](single-action-contract.md).

`items` selects whole inventory items under the [parent plan, Revision 7](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/210#issuecomment-6415356278), 'Item filter'; `expected.yaml` remains assessment-only.

## Measurements and review boundaries

The declaration catalogue includes ledger.delivery_error_code, ledger.delivery_latency_ms, client.fatal_error, verifier.ok/loss/phantom/reported_failure/duplicate/reorder, stats.broker.throttle.max/req_timeouts/disconnects/rtt.p99, stats.broker.req.produce, stats.topic.batchcnt and producer.request_timeout. Ledger entries and client.fatal_error target LoadGenProducer, verifier counts target VerifierConsumer, broker statistics apply to declared Kafka roles except stats.broker.req.produce and stats.topic.batchcnt, which target LoadGenProducer only, and request evidence applies to producer roles. Source/type/unit/scope are recorded in the catalogue. Throttle windows use milliseconds, RTT windows microseconds, broker counters are cumulative, the topic batch message-count window resets at each statistics report, and verifier totals require complete valid runs. [Pinned statistics reference](https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md#brokers).

`single_action.outcome` and `single_action.client_errors` declare repeat-scoped outcome classes and recorded error codes for the action roles. They do not create a telemetry metric or authorize ledger counts. The [factory evidence exception](../agents/factory-scenarios.md#evidence-pack) governs these items.

producer.request_timeout is a declaration of required request-level evidence, not an existing managed callback. [Native request timeout logging](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_broker.c#L1043-L1049) is distinct from [message delivery timeout translation](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_request.c#L4766-L4770). Each approved item plan names the collection channel and ordering evidence. Bridge/export/result support is separately planned in [#59](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/59).

ADR-013 remains binding: timeout/retry ambiguity or incomplete guard evidence prevents authoritative outcome totals. Missing counts never become zero or falsify A01 H3. Unit fixtures are synthetic and in-memory.

## Live probe batch 2 definitions

This section also covers A05 and A06, which belong to probe batch 3 and share the declaration.

B08, E01 and F06 use the closed `probe_v2.configurations` declaration, mutually exclusive with `single_action`. Its rows contain exactly action, role, service_account, topic, partition_mode, partition, value_kind, window_ms, key_rule and read_rule. The fixed [V2 matrix and evidence rules](single-action-contract.md#schema-two-live-probes) own their allowed combinations; arbitrary accounts, topics, keys, modes or terminal rules are rejected.

All use five repeats, no replacement, no fault/gate, and one single_action.outcome/client_errors measure for each declared role. B08 C0 has no delta; C1 changes only partitioner from consistent_random to murmur2_random. E01/F06 have no Kafka deltas. Both worker images package these definitions and their existing workload profile. [Smoke-only admission](probe-v2-smoke-contract.md) does not add expected-outcome files or scientific verdicts.

A05 (a blocked path to port 9093, and port 9092) and A06 (the namespace name resolving to its public address) use the same declaration. Their rows contain the ten fields above and then `bootstrap_port` and `network_path`. A row of B08, E01 or F06 that has either new field is rejected. The loader reads B08, E01 and F06 as port 9093 on the `private` path.

| Item | Configuration | `bootstrap_port` | `network_path` | Role in the item |
|---|---|---|---|---|
| A05 | C0 | 9093 | `private` | control |
| A05 | C1 | 9093 | `blocked` | fault |
| A05 | C2 | 9092 | `private` | question on port 9092 |
| A06 | C0 | 9093 | `private` | control |
| A06 | C1 | 9093 | `public_address` | fault |

Every other field is the same in all five rows: `produce_one`, `LoadGenProducer`, `loadgen`, `document-events`, partition mode `explicit`, partition 0, value kind `marker`, window 330000 ms, key rule `item_unique` and read rule `delivery_location`. The rest of each file follows F06.

The two A06 rows also carry `reconnect_backoff_ms: 2000`, after `network_path`, and the A06 action stage sets `reconnect.backoff.ms` to it. In [run 53027935513](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/53027935513), at the [librdkafka default](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md) of 100, the first repeat of C1 was refused thousands of times and the later repeats were refused rarely or not at all ([issue 1103](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103)). The inferred cause is that the number of connections wore out the public path. Where on the path is not known. The loader rejects the field on every other item's rows, and rejects an A06 row without that plain integer. It is not an override, because the baseline neither emits the setting nor lists it as omitted.

A05 and A06 declare their fault in `network_path`, because `fault.live` knows only `none` and `throttling`. Both worker images package their definitions. Their expected outcomes are in `scenarios/A05/expected.yaml` and `scenarios/A06/expected.yaml`. The declaration alone admits no run.

## D01 definition

D01 uses the same `probe_v2.configurations` declaration with six rows. C0 to C2 are `create_topics` on `d01-create`, `create_partitions` on `d01-partitions` and `describe_configs` on `document-events`, under account loadgen. C3 to C5 are the same three rows in the same order under account probe. Each row has role LoadGenProducer, partition_mode none, partition null, value_kind none, window_ms 120000, key_rule none and read_rule azure_listing. It declares one role, LoadGenProducer, and one single_action.outcome/client_errors measure for it, because it has no consumer. It uses five repeats, no fault, no gate and no Kafka delta. Only the LoadGen image packages it. The loader reads it as port 9093 on the `private` path. The [admin call rules](single-action-contract.md#d01-admin-calls) own what each row does.

Its expected outcome is `scenarios/D01/expected.yaml`. D03 has no Kafka client and therefore no `scenario.yaml`. Its directory holds `scenarios/D03/expected.yaml` alone, and the scenario registry accepts that for D03 only. The [runner](single-action-contract.md#d01-and-d03-runner-records) judges both items.

## Idle observation declarations

A02, A03 and A04 use the closed `idle_observation` declaration, under the [five proposal decisions](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/301#issuecomment-6562996229) and the [split decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/301#issuecomment-6563452228). The experiment is one producer that produces, stays idle with nothing to send, and produces again. The [idle-observation contract](idle-observation-contract.md) owns the worker that runs it, its wire format and its bounds.

`idle_observation` contains exactly `action: produce`, `role: LoadGenProducer`, and the plain scalars `idle_seconds: 420`, `statistics_interval_ms: 15000` and `max_statistics_reports: 80`. The three numbers are configuration literals from the [#317 plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/317), not measurements. The statistics interval equals the baseline `statistics.interval.ms`; the worker refuses a configuration whose resolved value differs. Each item uses five repeats, the `LoadGenProducer` role only, no live or component fault, no gate, and exactly the `single_action.outcome` and `single_action.client_errors` measures for `LoadGenProducer`. Each item still names a validated profile, as the root schema requires; the idle experiment does not generate its workload.

| Item | Configuration | `LoadGenProducer` delta |
|---|---|---|
| A02 | C0 | `socket.keepalive.enable: false`, the librdkafka default; `metadata.max.age.ms: 900000`; `topic.metadata.refresh.interval.ms: 900000` |
| A02 | C1 | `metadata.max.age.ms: 900000`; `topic.metadata.refresh.interval.ms: 900000`; the baseline's `socket.keepalive.enable: true` is Microsoft's recommendation |
| A03 | C0 | `metadata.max.age.ms: 900000`, the librdkafka default |
| A03 | C1 | none; the baseline's `180000` is Microsoft's recommendation |
| A03 | C2 | `topic.metadata.refresh.interval.ms: 180000`; `metadata.max.age.ms` stays at the baseline's `180000` |
| A04 | C0 | `connections.max.idle.ms: omit`, so the client leaves the key unmodified; `metadata.max.age.ms: 900000`; `topic.metadata.refresh.interval.ms: 900000` |
| A04 | C1 | `connections.max.idle.ms: 180000`; `metadata.max.age.ms: 900000`; `topic.metadata.refresh.interval.ms: 900000` |

A02 and A04 set `metadata.max.age.ms` and `topic.metadata.refresh.interval.ms` to `900000` in every configuration, under the [#301 rerun decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/301#issuecomment-6588207250), so that no metadata timer is due inside the 420-second idle period. In the batch run that decision cites, across A02, A03 and A04, every quiet period on a connection that stayed up ended in a statistics interval in which that broker's Metadata request counter rose (66 of 66, two of them the reply half of a round trip that straddled a report boundary), and six quiet periods ended by a disconnect instead ([#320 observation](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/320#issuecomment-6588048948)). librdkafka v2.16.0 starts the periodic refresh timer at `topic.metadata.refresh.interval.ms` ([rdkafka.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka.c#L2458-L2462)) and expires a cached topic `metadata.max.age.ms` after it is written ([rdkafka_metadata_cache.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_metadata_cache.c#L651-L652)); its one-second scan then queries that topic ([rdkafka_topic.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_topic.c#L1915-L1927)). That neither timer is due before 900000 ms after construction starts, and that the idle period ends by 750000 ms when construction and the first produce finish within the 330000 ms action window, are inferred from that source and the [idle-observation contract](idle-observation-contract.md), not measured. Other Metadata requests, such as one after a reconnect, are not excluded. As a result, A02 C1 differs from Microsoft's recommended `metadata.max.age.ms` of `180000`.

Values in this table are configuration literals, not measurements. The loader's additional checks are a closed list:

1. Admission: only A02, A03 and A04 may declare `idle_observation` (`idle_observation_unexpected`), and each of them must (`idle_observation_required`).
2. Exclusivity: `idle_observation` cannot appear with `single_action` or `probe_v2` (`idle_observation_combined`).
3. Shape: a mapping with exactly those five fields (`idle_observation_shape`).
4. Literals: the five values above (`idle_observation_literal`).
5. Fixed experiment: the repeats, faults, gate, roles and measures above (`idle_observation_experiment`).
6. Configuration set: exactly the item's configurations in the table (`idle_observation_configurations`).
7. Deltas: exactly the table's delta for each configuration (`idle_observation_deltas`).

The override policy admits, for `LoadGenProducer` only, boolean `socket.keepalive.enable`, integer `metadata.max.age.ms` (1 to 86400000), integer `topic.metadata.refresh.interval.ms` (-1 to 3600000) and integer `connections.max.idle.ms` (0 to 2147483647), the [pinned native ranges](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md). Only A04 may also omit `connections.max.idle.ms` with the plain `omit`; the same value from any other item is `setting_out_of_range`. The split decision approves this omission as an exception to ADR-015's explicit-setting rule, for A04 C0 only. librdkafka applies its Azure idle heuristic only when the key is not modified ([rdkafka_conf.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_conf.c#L4682-L4687)); the namespace naming rule keeps "azure" out of the bootstrap address, so the heuristic is eligible but does not match. The override policy also admits `connections.max.idle.ms` (0 to 2147483647) and `broker.address.ttl` (0 to 86400000) for `EnrichmentConsumer`, with the pinned native ranges; only K04's fixed experiment uses them. It admits integer `queue.buffering.max.kbytes` (1 to 2147483647, the pinned native range) for `LoadGenProducer`, inventory K03; only `K03-heap-limit` uses it.

The baseline sets `topic.metadata.refresh.interval.ms` explicitly to the librdkafka default `300000` for every role, tagged A03. Microsoft's librdkafka configuration table does not list it, so ADR-015 selects the pinned native default, and the resolver can replace only an emitted or omitted baseline key ([Composition and output](#composition-and-output)).

The action is a produce because librdkafka v2.16.0 builds a Produce request only when a partition's transmit queue holds messages ([rdkafka_broker.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_broker.c#L4446-L4448)), and polling serves callbacks only ([rdkafka.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka.c#L6147-L6154)). The client still sends its own requests while idle, such as the periodic Metadata refresh ([rdkafka.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka.c#L2458-L2461)). `expected.yaml` remains assessment-only and is not added here.

## Consumer processing declarations

C03, C10, C01, C18, C02, C07, C06, C04, C14, K02, K03, K04, C09 and H02 use the closed `consumer_processing` declaration, under the [#499 decisions](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/499#issuecomment-6894564479), the [#508 plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/508#issuecomment-6943430187) and the [#510 plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/510#issuecomment-7000962800). The experiment is two consumer members in one group, a subject and a witness. In C03 the subject has one slow message, and the declaration says how long it takes and whether the subject keeps calling `Consume` while it processes it. In C10 and C01 the subject kills itself when `Consume` returns its Nth message, and the declaration gives N. In C18 and C02 the workflow deletes the subject's pod T after the start line; the declaration gives T and the shutdown mode. C07 has the same kind of stop, with its own time, and also declares an overlap: the workflow starts a second subject instance as a new Job J after the start line, while the first instance runs, and the declaration gives J and the number of subject instances ([ADR-022 Amendment 2](../adr/ADR-022.md), "Overlap"). C06 has the same stop, and also declares the number of subject instances and, in C1, a static `group.instance.id` for every subject instance and a different one for the witness ([ADR-022 Amendment 1](../adr/ADR-022.md), "Static membership"). The `group.instance.id` is not a configuration replacement, because replacements apply to the subject only (except in C02, see below); it reaches the member only through this declaration. C06 also declares, in both configurations, the librdkafka debug contexts `cgrp` for every member, so each member's log shows its group role after each join ([#650 decision 7260728144](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7260728144)). Like `group.instance.id`, it is not a replacement, because it applies to the witness too. In C04 the C0 subject kills itself when `Consume` returns its Nth message, as in C10 and C01, and the declaration also gives the number of subject instances, which the workflow starts one after another; in C1 the declaration gives one subject instance and no kill, the subject runs a replaced `session.timeout.ms`, and the declaration gives the two times after the start line at which the workflow stops the subject's process and how long each stop lasts ([ADR-022 Amendment 1](../adr/ADR-022.md), "Subject instances", "Crash in sequence" and "Pause"). The workflow acts on the pause; no worker or verifier reads it. C04 declares the debug contexts `cgrp` in both configurations, as C06 does. C14 declares a zombie in C0: a third member that joins the group, consumes and records each message and processes none ([ADR-022 Amendment 2](../adr/ADR-022.md), "Zombie"). In C1 it declares an overlap like C07's, with no stop, two subject instances and a static `group.instance.id` for the subject and a different one for the witness, as C06 does; a subject instance that receives a fatal error, from `Consume` or from the error handler, which for a duplicate `group.instance.id` is Event Hubs fencing it, ends with a fenced receipt (ADR-022 Amendment 2, "Fenced ending"). C14 declares no debug contexts. K02 declares, in both configurations, that the subject's processing computes on the CPU for the profile's processing delay instead of waiting, and the interval at which every member appends a resource row of its cgroup's `cpu.stat` counters ([ADR-022 Amendment 3](../adr/ADR-022.md), "CPU-bound processing" and "Resource rows"; plan k02-cpu-smoke, issue 922). The witness keeps the wait, and K02 declares no replacement, stop, overlap, subject instances or debug contexts. Each configuration also names the subject's CPU limit in millicores; the witness keeps the chart's resources, and plan k02-run (pull request 3) makes the workflow render the subject's pod with the configuration's limit ([ADR-022 Amendment 3](../adr/ADR-022.md), "Subject resources"; plan k02-run, issue 922). Each K02 member also appends a `statistics` row for each librdkafka statistics callback it receives, holding the consumer group fields of the callback's `cgrp` object, each null when the callback has no usable `cgrp` object or the field is absent or has another type, and the rebalance reason cut to its first 256 UTF-16 units (ADR-022 Amendment 3, "Resource rows"). K03 declares, in both configurations, the interval at which every member appends a resource row and the subject's memory limit in MiB; the witness keeps the chart's limit ([ADR-022 Amendment 3](../adr/ADR-022.md), "Subject resources"; plan k03-run, issue 946); in K03 every member writes memory resource rows, holding the cgroup's `memory.current`, `memory.peak` and `memory.events` counts and three figures of the .NET garbage collector, and its registration marker holds the cgroup limits and the garbage collector's mode and total available memory; both subject and witness process by waiting, and K03 declares no replacement, stop, overlap, subject instances, debug contexts or `statistics` rows ([ADR-022 Amendment 3](../adr/ADR-022.md), "Resource rows"; plan k03-memory-smoke, issue 946). K04 declares, in both configurations, that every member records its broker connections: one `connections` row for each librdkafka statistics callback, holding per broker handle the source, node ID, state, connection and disconnection counts and idle times, and never the broker name. Its registration marker holds the cgroup limits and three counts from the pod's resolver configuration. Both members record consumer errors and process by waiting. Each configuration also declares the idle pauses of the subject: how many there are, how far apart their starts are from the window start, and how long each lasts; the witness never pauses. Both configurations replace `connections.max.idle.ms` for the subject, and C1 also replaces `broker.address.ttl`, so the two differ only in `broker.address.ttl` (plan k04-run, issue 1023). C09 declares, for every member, how it commits offsets (`auto` in C0, `explicit` in C1), that it records commit statistics, and the librdkafka debug contexts `feature`, whose log lines name the API versions the broker supports. In C1 every member, the witness included, also runs `enable.auto.commit` `false` ([ADR-022 Amendment 4](../adr/ADR-022.md); plan c09-commit-smoke, issue 1066). C09 also declares, in both configurations, the same kind of stop as C18, with shutdown mode `close` (plan c09-run, issue 1066). H02 has the configuration C0 alone and declares nothing about its members: both run the baseline with the profile's processing delay, and fall behind because the load is faster than they process ([ADR-022 Amendment 5](../adr/ADR-022.md); plan h02-run, issue 1078).

`consumer_processing` contains exactly `window_ms`, `completion_deadline_ms` and `configurations`. `configurations` has one entry per configuration of the scenario. For C03 each entry is a mapping with exactly `slow_message`, a mapping with exactly `ordinal`, `duration_ms` and `mode`. For C10 and C01 each entry is a mapping with exactly `kill_count`. For C18 and C02 each entry is a mapping with exactly `stop`, a mapping with exactly `after_start_line_ms` and `shutdown_mode`. For C07 each entry is a mapping with exactly `stop` (as for C18), `overlap`, a mapping with exactly `after_start_line_ms`, and `subject_instances`. For C06 the C0 entry is a mapping with exactly `stop` (as for C18), `subject_instances` and `debug`, and the C1 entry also has `static_membership`, a mapping with exactly `subject` and `witness`. For C04 the C0 entry is a mapping with exactly `kill_count`, `subject_instances` and `debug`, and the C1 entry a mapping with exactly `subject_instances`, `debug` and `pause`, a mapping with exactly `after_start_line_ms` and `duration_ms`. For C14 the C0 entry is a mapping with exactly `zombie`, and the C1 entry a mapping with exactly `overlap` (a mapping with exactly `after_start_line_ms`), `subject_instances` and `static_membership` (a mapping with exactly `subject` and `witness`). For C09 each entry is a mapping with exactly `commit_mode`, `record_commit_statistics`, `debug` and `stop` (as for C18). For H02 the one entry, `C0`, is an empty mapping. The values are configuration literals, not measurements:

| Field | Value |
|---|---|
| `window_ms`, C03, C10, C01, C18, C02, C06 and C14 | `360000` |
| `window_ms`, K02, K03 and K04 | `480000` |
| `window_ms`, C04 | `420000` |
| `window_ms`, C07, C09 and H02 | `900000` |
| `completion_deadline_ms`, C03, C10, C01, C18, C02, C07, C06, C04, C14, K02, K03, K04, C09 and H02 | `30000` |
| `slow_message.ordinal`, both configurations | `100` |
| `slow_message.duration_ms`, both configurations | `90000` |
| `slow_message.mode`, C0 | `inline`: no `Consume` call during the slow message |
| `slow_message.mode`, C1 | `pause`: all partitions paused, `Consume` still called |
| `kill_count`, C10, both configurations | `110` |
| `kill_count`, C01, both configurations | `1` |
| `stop.after_start_line_ms`, C18, both configurations | `60000` |
| `stop.after_start_line_ms`, C02, both configurations | `60000` |
| `stop.shutdown_mode`, C18 | `close` for C0 and `dispose` for C1 |
| `stop.shutdown_mode`, C02 | `close` for C0 and C1 |
| `stop.after_start_line_ms`, C07, both configurations | `180000` |
| `stop.shutdown_mode`, C07 | `close` for C0 and C1 |
| `overlap.after_start_line_ms`, C07, both configurations | `60000` |
| `subject_instances`, C07, both configurations | `2` |
| `stop.after_start_line_ms`, C06, both configurations | `60000` |
| `stop.shutdown_mode`, C06, both configurations | `close` |
| `subject_instances`, C06, both configurations | `2` |
| `debug`, C06, both configurations | `cgrp` |
| `kill_count`, C04, C0 | `20` |
| `subject_instances`, C04, C0 | `3` |
| `subject_instances`, C04, C1 | `1` |
| `debug`, C04, C0 and C1 | `cgrp` |
| `pause.after_start_line_ms`, C04, C1 | `[60000, 150000]` |
| `pause.duration_ms`, C04, C1 | `15000` |
| `static_membership.subject`, C06, C1 | `c06-subject` |
| `static_membership.witness`, C06, C1 | `c06-witness` |
| `zombie`, C14, C0 | `true` |
| `overlap.after_start_line_ms`, C14, C1 | `60000` |
| `subject_instances`, C14, C1 | `2` |
| `static_membership.subject`, C14, C1 | `c14-subject` |
| `static_membership.witness`, C14, C1 | `c14-witness` |
| `processing`, K02, C0 and C1 | `cpu_bound` |
| `resource_interval_ms`, K02, C0 and C1 | `1000` |
| `resource_interval_ms`, K03, C0 and C1 | `1000` |
| `subject_memory_limit_mib`, K03, C0 | `4096` |
| `subject_memory_limit_mib`, K03, C1 | `192` |
| `subject_cpu_limit_millicores`, K02, C0 | `1500` |
| `subject_cpu_limit_millicores`, K02, C1 | `200` |
| `record_connections`, K04, C0 and C1 | `true` |
| `idle_pauses.count`, K04, C0 and C1 | `5` |
| `idle_pauses.every_ms`, K04, C0 and C1 | `60000` |
| `idle_pauses.duration_ms`, K04, C0 and C1 | `20000` |
| `commit_mode`, C09 | `auto` for C0 and `explicit` for C1 |
| `record_commit_statistics`, C09, both configurations | `true` |
| `debug`, C09, both configurations | `feature` |
| `stop.after_start_line_ms`, C09, both configurations | `60000` |
| `stop.shutdown_mode`, C09, both configurations | `close` |

In a consumer scenario, the `EnrichmentConsumer` replacements of a configuration apply to the subject member only. The witness runs the `EnrichmentConsumer` baseline. C14 replaces `session.timeout.ms` with `120000` in C1, for the subject only, and nothing in C0; the value copies the C14 fencing smoke's scenario and is a policy value, not a measurement. In C02, C07 and C09 every member, the witness included, runs the configuration's `EnrichmentConsumer` replacements (for C02 and C07, ADR-022 Amendment 2, "Group settings"; for C09, Amendment 4, "Group settings"). C02 replaces `heartbeat.interval.ms` with `10000` in C1. C07 replaces `partition.assignment.strategy` with `cooperative-sticky` in C1 and keeps the baseline `range,roundrobin` in C0. C09 replaces `enable.auto.commit` with `false` in C1. C03 replaces `max.poll.interval.ms` with `60000` in both configurations. C10 replaces `enable.auto.offset.store` with `true` in C1. C01 replaces `session.timeout.ms` with `45000` in C1. K04 replaces `connections.max.idle.ms` with `10000` in both configurations and `broker.address.ttl` with `0` in C1; both are policy values, not measurements (plan k04-run). C06 replaces `session.timeout.ms` with `120000` in both configurations; this is a policy value sized from the C06 smokes (runs 46363532853 and 46386950289), not a measurement ([#650 decision 7277628363](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7277628363), point 3). C04 replaces `session.timeout.ms` with `6000` in C1, the lower end of the 6000 to 300000 constraint that Microsoft states for it ([Apache Kafka client configurations for Azure Event Hubs](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-configurations), librdkafka consumer table, read 2026-12-04); the choice of the lower end is a policy value, not a measurement. A repeat's `group.id` is its own, so the same instance IDs name a different member in each repeat's group; that reading is inferred, not stated by a source.

The loader's checks are a closed list. Each failure is a diagnostic with the code and field path given:

1. Admission: only C03, C10, C01, C18, C02, C07, C06, C04, C14, K02, K03, K04, C09 and H02 may declare `consumer_processing` (`consumer_processing_unexpected`), and it must (`consumer_processing_required`). Both are at path `consumer_processing`.
2. Exclusivity: `consumer_processing` cannot appear with `single_action`, `probe_v2` or `idle_observation` (`consumer_processing_combined`).
3. Shape: a mapping with exactly the three fields above (`consumer_processing_shape`).
4. Window and deadline: the plain scalar `360000` for C03, C10, C01, C18, C02, C06 and C14, `480000` for K02, K03 and K04, `420000` for C04 and `900000` for C07, C09 and H02, and the plain scalar `30000` (`consumer_processing_literal`, paths `consumer_processing.window_ms` and `consumer_processing.completion_deadline_ms`; the window message names the item's value).
5. Configuration set: exactly the scenario's configuration keys, and for H02 exactly `C0` (`consumer_processing_configurations`, path `consumer_processing.configurations`).
6. Entry shape: for C03, each entry has exactly `slow_message` with exactly `ordinal`, `duration_ms` and `mode`; for C10 and C01, each entry has exactly `kill_count`; for C18 and C02, each entry has exactly `stop`, a mapping with exactly `after_start_line_ms` and `shutdown_mode`; for C07, each entry has exactly `stop` (as for C18), `overlap`, a mapping with exactly `after_start_line_ms`, and `subject_instances`; for C06, the C0 entry has exactly `stop`, `subject_instances` and `debug`, and the C1 entry also has `static_membership` with exactly `subject` and `witness`; for C04, the C0 entry has exactly `kill_count`, `subject_instances` and `debug`, and the C1 entry exactly `subject_instances`, `debug` and `pause`, a mapping with exactly `after_start_line_ms` and `duration_ms`; for C14, the C0 entry has exactly `zombie`, and the C1 entry exactly `overlap` with exactly `after_start_line_ms`, `subject_instances` and `static_membership` with exactly `subject` and `witness`, and no `stop` or `debug`; for K02, each entry has exactly `processing`, a string, and `resource_interval_ms` and `subject_cpu_limit_millicores`, integers; for K03, each entry has exactly `resource_interval_ms` and `subject_memory_limit_mib`, integers; for K04, each entry has exactly `record_connections`, a plain boolean, and `idle_pauses`, a mapping with exactly the plain integers `count`, `every_ms` and `duration_ms`; for C09, each entry has exactly `commit_mode` and `debug`, strings, `record_commit_statistics`, a plain boolean, and `stop`, a mapping with exactly `after_start_line_ms`, a plain integer, and `shutdown_mode`, a string; for H02, the entry is an empty mapping (`consumer_processing_shape`, paths `consumer_processing.configurations.<id>` and, for a wrong `pause` mapping, `consumer_processing.configurations.C1.pause`).
7. Literals: for C03, ordinal `100`, duration `90000`, and mode `inline` for C0 and `pause` for C1 (`consumer_processing_literal`, path `consumer_processing.configurations.<id>.slow_message.<field>`); for C10, `kill_count` the plain scalar `110`, and for C01 the plain scalar `1` (`consumer_processing_literal`, path `consumer_processing.configurations.<id>.kill_count`); for C18 and C02, `after_start_line_ms` the plain scalar `60000` in both configurations, and `shutdown_mode` the plain scalar `close` for C0 and `dispose` for C1 in C18 and `close` for both in C02 (`consumer_processing_literal`, path `consumer_processing.configurations.<id>.stop.<field>`); for C07, `stop.after_start_line_ms` the plain scalar `180000`, `stop.shutdown_mode` the plain scalar `close`, `overlap.after_start_line_ms` the plain scalar `60000` and `subject_instances` the plain scalar `2`, in both configurations (`consumer_processing_literal`, paths `consumer_processing.configurations.<id>.stop.<field>`, `.overlap.after_start_line_ms` and `.subject_instances`); for C06, `after_start_line_ms` the plain scalar `60000`, `shutdown_mode` the plain scalar `close`, `subject_instances` the plain scalar `2`, and `debug` the plain scalar `cgrp` in both configurations, and in C1 `static_membership.subject` the plain scalar `c06-subject` and `static_membership.witness` the plain scalar `c06-witness` (`consumer_processing_literal`, paths `consumer_processing.configurations.<id>.stop.<field>`, `.subject_instances`, `.debug` and `.C1.static_membership.<field>`); for C04, `kill_count` the plain scalar `20` and `subject_instances` the plain scalar `3` in C0, `subject_instances` the plain scalar `1` in C1, and `debug` the plain scalar `cgrp` in both, and in C1 `pause.after_start_line_ms` the sequence `[60000, 150000]` of plain scalars and `pause.duration_ms` the plain scalar `15000` (`consumer_processing_literal`, paths `consumer_processing.configurations.<id>.kill_count`, `.subject_instances` and `.debug`, and `consumer_processing.configurations.C1.pause.<field>`); for C14, `zombie` the plain scalar `true` in C0, and in C1 `overlap.after_start_line_ms` the plain scalar `60000`, `subject_instances` the plain scalar `2`, `static_membership.subject` the plain scalar `c14-subject` and `static_membership.witness` the plain scalar `c14-witness` (`consumer_processing_literal`, paths `consumer_processing.configurations.C0.zombie` and `consumer_processing.configurations.C1.<field>`); for K02, `processing` the string `cpu_bound`, `resource_interval_ms` the plain scalar `1000` and `subject_cpu_limit_millicores` the plain scalar `1500` in C0 and `200` in C1, each fixed by the reader and not read from the entry it judges (`consumer_processing_literal`, paths `consumer_processing.configurations.<id>.processing`, `.resource_interval_ms` and `.subject_cpu_limit_millicores`); for K03, `resource_interval_ms` the plain scalar `1000` and `subject_memory_limit_mib` the plain scalar `4096` in C0 and `192` in C1, each fixed by the reader and not read from the entry it judges (`consumer_processing_literal`, paths `consumer_processing.configurations.<id>.resource_interval_ms` and `.subject_memory_limit_mib`); for K04, `record_connections` the plain scalar `true` and `idle_pauses.count` the plain scalar `5`, `.every_ms` `60000` and `.duration_ms` `20000`, each fixed by the reader and not read from the entry it judges (`consumer_processing_literal`, paths `consumer_processing.configurations.<id>.record_connections` and `.idle_pauses.<field>`); for C09, `commit_mode` the string `auto` in C0 and `explicit` in C1, `record_commit_statistics` the plain scalar `true`, `debug` the string `feature`, `stop.after_start_line_ms` the plain scalar `60000` and `stop.shutdown_mode` the plain scalar `close` (`consumer_processing_literal`, paths `consumer_processing.configurations.<id>.commit_mode`, `.record_commit_statistics`, `.debug` and `.stop.<field>`).
8. Fixed experiment: five repeats; no fault; no gate; roles `LoadGenProducer`, `EnrichmentConsumer`, `VerifierConsumer` in that order; the eight measures of `scenarios/C03/scenario.yaml`; and each configuration's replacements exactly as this table gives (`consumer_processing_experiment`):

| Item | C0 replacements | C1 replacements |
|---|---|---|
| C03 | `EnrichmentConsumer` `max.poll.interval.ms: 60000` | `EnrichmentConsumer` `max.poll.interval.ms: 60000` |
| C10 | none | `EnrichmentConsumer` `enable.auto.offset.store: true` |
| C01 | none | `EnrichmentConsumer` `session.timeout.ms: 45000` |
| C02 | none | `EnrichmentConsumer` `heartbeat.interval.ms: 10000` |
| C07 | none | `EnrichmentConsumer` `partition.assignment.strategy: cooperative-sticky` |
| C18 | none | none |
| C06 | `EnrichmentConsumer` `session.timeout.ms: 120000` | `EnrichmentConsumer` `session.timeout.ms: 120000` |
| C04 | none | `EnrichmentConsumer` `session.timeout.ms: 6000` |
| C14 | none | `EnrichmentConsumer` `session.timeout.ms: 120000` |
| K02 | none | none |
| K03 | none | none |
| K04 | `EnrichmentConsumer` `connections.max.idle.ms: 10000` | `EnrichmentConsumer` `broker.address.ttl: 0` and `connections.max.idle.ms: 10000` |
| C09 | none | `EnrichmentConsumer` `enable.auto.commit: false` |
| H02 | none | no C1 |

A profile used by a scenario with `consumer_processing` must have a `consumer` mapping, otherwise loading fails with `consumer_profile_required` at the profile. A bad `consumer` mapping fails with `profile_consumer_shape` or `profile_consumer_range`.

## Producer subject declaration

`K03-producer` and `K03-heap-limit` are harness names for K03, not new inventory items. `K03-producer` names the producer half of K03. `K03-heap-limit` names the test of the .NET garbage collector (GC) heap hard limit on the same producer subject. The loader admits each by that exact name only. The frozen inventory contains neither.

Both scenarios use the closed `producer_subject` declaration. `K03-producer` uses it under the [k03-producer-run plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/982#issuecomment-8009784372) and [its approval](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/982#issuecomment-8022289826). Its experiment is one producer whose delivery to Event Hubs is stalled by a network policy, at two memory limits of its container ([ADR-024](../adr/ADR-024.md)). The [producer subject contract](k03-producer-subject.md) owns the worker.

`K03-heap-limit` uses it under the [k03-heap-limit-run plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8090058972) and [its approval](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8090357179). Its two configurations have the same memory limit and queue limit, and differ only in the GC heap hard limit.

The fields of `K03-producer`:

| Field | Value | Meaning |
|---|---|---|
| `topic` | `k03-producer` | The scenario's own topic |
| `stall_mode` | `after_warmup` | The block starts after one warm-up message is delivered |
| `late_delivery_ms` | `0` | How long after the load starts a message may be prepared and still be delivered without making the repeat invalid (ADR-024, "Invalid repeat"); at 0, any delivered message of the load makes it invalid |
| `configurations.C0.memory_limit_mib` | `4096` | The producer container's memory limit in C0 |
| `configurations.C1.memory_limit_mib` | `512` | The producer container's memory limit in C1 |

`K03-heap-limit` has the same `topic`, `stall_mode` and `late_delivery_ms`, and these fields:

| Field | Value | Meaning |
|---|---|---|
| `payload_mode` | `new_per_message` | The producer creates a new payload array for each message |
| `configurations.C0.memory_limit_mib` | `512` | The producer container's memory limit in C0 |
| `configurations.C1.memory_limit_mib` | `512` | The producer container's memory limit in C1 |
| `configurations.C1.heap_limit_percent` | `47` | The GC heap hard limit in C1, as a percent of the container's limit. C0 has no such field and runs the runtime's default |

In `K03-heap-limit` each configuration also replaces one Kafka setting, `queue.buffering.max.kbytes` with `217088`, for `LoadGenProducer`. `K03-producer` replaces none.

These values are configuration literals, not measurements. The numbers are plain scalars. The reader holds each value as a constant, by configuration ID, and does not take it from the file it checks. The loader's additional checks are a closed list. Each code is raised at the path of the wrong node:

1. Admission: only `K03-producer` and `K03-heap-limit` may declare `producer_subject` (`producer_subject_unexpected`), and it must (`producer_subject_required`).
2. Exclusivity: `producer_subject` cannot appear with `single_action`, `probe_v2`, `idle_observation` or `consumer_processing` (`producer_subject_combined`).
3. Shape: exactly the fields of the table, each a string or a plain integer as the table shows (`producer_subject_shape`). An unquoted value that YAML reads as null, a boolean or a number is not a string.
4. Literals: exactly the values of the table (`producer_subject_literal`).
5. Fixed experiment: the role `LoadGenProducer` only, five repeats, no fault, no gate, the one measure `client.fatal_error` for `LoadGenProducer`, and in every configuration exactly the Kafka replacements stated above for that scenario (`producer_subject_experiment`). The stall is not a `fault`, because the fault kinds are throttling and Toxiproxy latency.
