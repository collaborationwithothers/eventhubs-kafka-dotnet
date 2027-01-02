# eventhubs-kafka-dotnet: blueprint

Status: approved by Hari on 2026-10-11.
Inventory frozen: 2026-10-11. Amended by Hari on 2026-10-12 (amendment 1, section 12) and 2026-11-03 (amendment 2, section 12). Item types changed since, by Hari's decisions: C11 to D ([PR #218](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/218)), H01 to D with K09's reason corrected ([#224](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/224)), C17 to D, C15 to D, C13 to X and K05 to X ([#906](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/906)), K01 to D ([#911 decision 7680346850](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680346850), adopted on [#912](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912)), F05 to X ([#1099 decision 8189109726](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1099#issuecomment-8189109726)), and H08 to X ([#1099 decision 8188989593](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1099#issuecomment-8188989593)). The same #224 change adds the D01 and G01 notes and corrects the C11 citation in section 12, removes H01 from the run items in ADR-013 and FM-01, and adds the note after query Q1 ([decision record](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/224#issuecomment-6450522624), item 2). The F01 row of "Folded into existing items" is narrowed to the #245 handler-test decision, the K-44 file re-read is added to the F03 row, and the K-47 producer half with background poll false is added to "Explicitly deferred" ([#304 decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/304#issuecomment-6560271529)). The A02 row of "Folded into existing items" is narrowed to two configurations with no pod sysctl and states that K-37 is not tested, an A03 row adds the configuration `topic.metadata.refresh.interval.ms=180000`, and the A04 row records that A04's default configuration omits `connections.max.idle.ms` ([#301 proposal decisions](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/301#issuecomment-6562996229), decisions 3 and 4; [#301 split decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/301#issuecomment-6563452228), points 2 and 3). Anything else found later goes to v1.1.

The B10 restart redesign adds a scope pointer after the B04/B10 K-53 row in section 12; it preserves that frozen row and adds no inventory item. The pointer follows [the exact-text decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6707314831).

The ADR-003, ADR-012 and ADR-013 amendments follow [Hari-approved #80 revision 4](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/80#issuecomment-6235834239); Hari's merge of this pull request records approval of these amendments.

ADR-021, and the references to it in ADR-012, ADR-013 and ADR-020, follow [Hari's approval of the B10 oracle amendment](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/351#issuecomment-6624892579).

The B10 restart redesign amends ADR-012, ADR-013, ADR-019, ADR-020 and ADR-021 under [design and order](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6705801800), [protocol and publication](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6706730103), [retry, C0 and loss](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6707290153), [control, trial and runtime](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6707306269), [exact text and policy](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6707314831), and [ordinary-rule preservation, loss scope and smoke/publication](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6707814559). The B10 restart simplification amends the B10 exceptions of ADR-012, ADR-013, ADR-019 and ADR-020 and replaces ADR-021's restart protocol under the [simplification decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6762516530) and, for the no-kill end, the [no-kill decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6768228960); Hari's merge of its pull request records the amendment that ADR-021 protocol rule 15 requires. The B10 warm-leader change amends ADR-021 protocol rules 1, 3, 5 to 8 and 15 and its classification bullet under [decision 6797472633](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6797472633), [decision 6797974611](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6797974611), [decision 6797990874](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6797990874) and [decision 6800669100](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6800669100); Hari's merge of its pull request records the amendment.

ADR-022, the ADR-019 and ADR-020 amendments it makes, the narrowed C03 row and the C10/C15 note in section 12's "Folded into existing items", and sources S49 to S51 follow the #499 decisions [6894534441](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/499#issuecomment-6894534441), [6895299617](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/499#issuecomment-6895299617), [6895328446](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/499#issuecomment-6895328446) and [6895343227](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/499#issuecomment-6895343227), and #504 decisions [6895560872](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/504#issuecomment-6895560872) and [6895700580](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/504#issuecomment-6895700580), [approval 6897525876](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/504#issuecomment-6897525876) and [consequence correction 6897936768](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/504#issuecomment-6897936768); the commit-evidence and empty-partition amendment is proposed in [the consumer-adr plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/504#issuecomment-6895443887). Hari's merge of this pull request records approval of them.

ADR-022's amendment 1 for C18, C06 and C04, the ADR-019 and ADR-020 references to those items, the narrowed C04, C06 and C18 rows in section 12's "Folded into existing items", and sources S52 to S55 follow the #597 decisions [7235176688](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7235176688), [7235586661](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7235586661) and [7235680921](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7235680921), adopted on #605 by [decision 7235685248](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/605#issuecomment-7235685248), #605 [decision 7236060793](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/605#issuecomment-7236060793), and the #605 decisions that approve the adr022-amendment plan. Hari's merge of this pull request records approval of them.

ADR-022's amendment 2 for C02, C07 and C14, the ADR-019 references to those items, the C02 and K05 notes and the narrowed C07 and C14 rows in section 12, and sources S56 to S58 follow #794 [decision 7461393530](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461393530), adopted on #799 by [decision 7461414159](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/799#issuecomment-7461414159), and the #799 decisions that approve the adr022-amendment-2 plan. Hari's merge of this pull request records approval of them.

ADR-022's amendment 3 for K02, K03-consumer and K04, the ADR-019 and ADR-020 references to it, and sources S59 to S65 follow the #911 decisions [7680251244](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680251244), [7680406943](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680406943) and [7680537128](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680537128), adopted on #912 by [decision 7680688569](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7680688569), and [#911 decision 7688749440](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7688749440), adopted on #912 by [decision 7688751460](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7688751460). Hari's merge of its pull request records approval of them.

ADR-024, its entry in section 4, the ADR-003, ADR-012, ADR-013, ADR-019 and ADR-020 references to it, and sources S66 to S71 follow the #911 decisions [7680363449](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680363449), [7680390461](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680390461), [7680406943](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680406943) and [7680537128](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680537128), adopted on #912 by [decision 7680688569](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7680688569), [#911 decision 7680779863](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680779863), adopted on #912 by [decision 7680782109](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7680782109), and [#911 decision 7688749440](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7688749440), adopted on #912 by [decision 7688751460](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7688751460). Hari's merge of its pull request records approval of them.

The K03 note in section 12 and the ADR-024 and ADR-019 text on K03-heap-limit follow [#911 decision 8064350959](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-8064350959), adopted on #1024 by [decision 8064419682](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8064419682), [#1024 approval 8065016157](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8065016157), point 2, and [#1024 decision 8071877889](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8071877889). Hari's merge of its pull request records approval of them.

ADR-022's amendment 4 for C09, the ADR-019 references to it, the narrowed C09 row in section 12's "Folded into existing items", and sources S72 and S73 follow the #1061 decisions [8143867528](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8143867528) and [8147126914](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8147126914), adopted on #1065 by [decision 8147203607](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1065#issuecomment-8147203607), [decision 8148360020](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1065#issuecomment-8148360020) on its rules, and the #1065 approval of the adr022-amendment-4 plan. Hari's merge of its pull request records approval of them.

The ADR-003 exception for D01 follows [#1099 decision 8188989593](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1099#issuecomment-8188989593) and [#1099 decision 8189109726](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1099#issuecomment-8189109726), adopted on #1102 by [approval 8199536733](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1102#issuecomment-8199536733). Hari's merge of its pull request records approval of the text.

The ADR-023 addition follows issue #618 [decision 7240549272](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/618#issuecomment-7240549272); Hari's merge of its pull request records approval.

The ADR-018 amendment follows issue #618 [decision 7240549272](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/618#issuecomment-7240549272), as corrected by [decision 7254198157](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/618#issuecomment-7254198157); Hari's merge of its pull request records approval.

Conventions used in this document:
- **Fact** means stated by a cited source, with the source's last-updated date.
- **Inference** means reasoning from facts, not yet tested.
- **Estimate** means a planning number, not a measurement. No number in this document is a measurement. Measured results only appear after the harness has run, with method.

---

## 1. Thesis

This repo is for me to validate vendor guidance empirically: for .NET services using the Kafka protocol on Azure Event Hubs, what the documentation says, what actually happens, what breaks when the guidance is ignored, how each failure surfaces in a .NET service, and how operations detects it.

---

## 2. Business case

**Parchwell** is a fictional UK legal SaaS company. It runs a multi-tenant document-processing platform for UK law firms. Each law firm is a tenant. All figures below are fictional design inputs chosen so that the inventory scenarios arise naturally; none are measurements.

### Workload

A matter is one legal case or transaction. Firms load documents into matters, sometimes thousands at once (disclosure in litigation, data rooms in corporate deals). Each document produces five lifecycle events: `uploaded`, `ocr-started`, `ocr-finished`, `classified`, `indexed`. A compacted topic holds each document's current state. A document deletion produces a tombstone on that topic.

### Production-scale profile (design input)

| Input | Value |
|---|---|
| Tenants | 250 law firms; skewed, the top 10 firms produce about half the volume |
| Documents per business day | 400,000 across all tenants |
| Events per document | 5 |
| Events per day | about 2,000,000, mostly 08:00 to 19:00 UK time |
| Peak burst | one firm loads 20,000 documents into one matter over about 10 minutes |
| Concurrent bursts | up to 3 firms at once |
| Status event size | 1 to 4 KB |
| OCR-result event size (text inline) | median 150 KB, p99 900 KB, about 1% over 1 MB |
| Consumer processing time | status 5 ms; enrichment 200 ms to 5 s; rare outliers of 6 minutes |
| Quiet periods | 22:00 to 06:00 near zero; individual tenants idle well past 240 s during the day |

Why some values exist:
- The 6-minute outliers exceed the 300,000 ms default `max.poll.interval.ms`.
- The over-1 MB tail triggers the Event Hubs request size limit and justifies claim-check (ADR-006).
- Tenant idle periods over 240 s trigger the Azure idle-connection cutoff.
- The burst shape makes processing unit (PU) saturation a natural business event, not an artificial load test.

### Build-scale profile (what the harness runs)

Same shape, scaled down: 10 tenants, bursts of 2,000 documents. A separate saturation profile ramps load until Event Hubs pushes back, because the saturation point of 1 PU for this shape is unknown until measured (inventory item H07).

### Ordering requirement

Events must be ordered per document. Order across documents in a matter has no business meaning. The one matter-wide action, legal hold, is protected by a state check, not by stream order (ADR-001, failure mode FM-10).

---

## 3. Architecture

```mermaid
flowchart LR
  subgraph GH[GitHub]
    WF[Scenario runner workflow]
    RES[results/ in repo]
  end
  subgraph RVN[Existing runner VNet - not managed by this repo]
    RUN[GitHub runner with Azure private networking]
  end
  subgraph PERSIST[Persistent layer - rg-parchwell-persist]
    VNET[Spoke VNet + subnets]
    DNS[Private DNS zones]
    LAW[Log Analytics workspace]
    AI[Application Insights]
    UAMI[User-assigned identities]
    ACR[ACR Standard - public Entra-only]
  end
  TFS[Existing external Terraform state storage]
  subgraph CLUSTER[Reusable cluster layer]
    subgraph AKS[AKS cluster]
      LG[loadgen pods - tainted pool]
      EC[enrichment-consumer pods]
      VER[verifier pods]
    end
  end
  subgraph EPH[Ephemeral layer - rg-parchwell-eph]
    EHN[Event Hubs Premium namespace, 1 PU]
    PE1[Private endpoint - Event Hubs]
    BLOB[Storage account - run data and claim-check]
    PE2[Private endpoint - Blob]
  end
  WF --> RUN
  RVN <-->|VNet peering, no firewall| VNET
  RUN -->|over peering| AKS
  LG -->|Kafka 9093 via PE1| EHN
  EC -->|consume events, produce state| EHN
  VER -->|consume document-events| EHN
  LG -->|upload ledger and manifest| BLOB
  VER -->|read ledger and manifest| BLOB
  EC -->|large payloads| BLOB
  AKS -->|OpenTelemetry| AI
  AI --> LAW
  EHN -->|diagnostic settings| LAW
  WF --> RES
```

### Persistent layer

Holds everything that costs little or nothing while idle, or that must survive teardown. A spoke VNet with subnets for AKS nodes and private endpoints, peered directly to Hari's existing runner VNet, which hosts the GitHub runner with Azure private networking. There is no hub and no firewall in the path. The runner VNet is not managed by this repo. Private DNS for `privatelink.servicebus.windows.net` and `privatelink.blob.core.windows.net` must resolve from both the spoke and the runner VNet. Both zones are platform prerequisites created outside this repo by `scripts/prerequisites.ps1` (ADR-010); this repo links them to the spoke and writes records into them. Teams that run behind a hub firewall: see [docs/networking/hub-firewall.md](networking/hub-firewall.md). The Log Analytics workspace, so run history survives teardown. User-assigned managed identities for each workload. Terraform state uses Hari's existing external storage account, with Entra authentication, shared keys disabled and private access. This repo consumes supplied backend configuration and does not own that account or its networking ([decision on #112](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/112#issuecomment-6318488448)). The persistent layer also holds an ACR Standard registry with public access and Entra-only pulls and pushes ([registry decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/109#issuecomment-6313841552)). The spoke VNet is persistent because recreating it would mean recreating both sides of the peering every session, and the runner side lives outside this repo. Spoke address space must not overlap the runner VNet or anything else peered to it. Workspace-based Application Insights is persistent; lifecycle and retention follow ADR-020.

### Event Hubs Premium namespace

Premium tier, 1 PU, UK South, availability zones (Fact: Premium has zone support from the first PU; source S4). `disableLocalAuth = true`, public network access disabled, minimum TLS 1.2 (Fact: Premium supports TLS 1.2 or greater; S4). Three event hubs (Kafka topics), all provisioned by Terraform through ARM, not by the Kafka AdminClient (ADR-002):

| Event hub | Purpose | Cleanup policy | Partitions (design input) |
|---|---|---|---|
| `document-events` | lifecycle events | delete, 7 days retention | 32 |
| `document-state` | latest state per document | compact | 32 |
| `document-events-dlq` | poison messages | delete, 7 days retention | 4 |

Limits that shape this (Fact, S3, updated 2026-02-06): 1 MB maximum publication on Premium, applied whether a single event or a batch; 100 partitions per event hub with 200 per PU at namespace level; 100 consumer groups per event hub; 1,000 Kafka consumer groups per namespace; 10,000 brokered connections per PU; 90 days maximum retention; compacted event hub size 250 GB per partition.

### Private endpoints

One private endpoint for the Event Hubs namespace and one for Blob, both in the private-endpoint subnet, with DNS zone groups writing A records into the persistent zones. Kafka traffic uses port 9093 over SASL_SSL (Fact: the bootstrap server is `<namespace>.servicebus.windows.net:9093` in S1, and S2 lists port 9093 as the port that must not be blocked). TLS is required for all Kafka traffic to Event Hubs (Fact: S15). No source documents a listener on 9092, the Apache Kafka plaintext default. Measured in A05: nothing accepted a connection on 9092 at the namespace's private endpoint address, tried from one pod ([report](../results/A05/2026-12-31.md)); the public address was not tried.

### AKS cluster

Free tier control plane at build scale (no SLA; acceptable for a test harness). OIDC issuer and workload identity enabled. Azure CNI overlay. Entra integration with local accounts disabled and Azure RBAC for Kubernetes authorisation. AKS belongs to infra/cluster and is reused under ADR-020. C1's plan pins the supported Kubernetes version; the adopted minimum is 1.34. Three node pools on normal (not spot) capacity, all `Standard_D4ds_v5`:

| Pool | Nodes | Purpose |
|---|---|---|
| `system` | 1 | system pods only (`CriticalAddonsOnly` taint) |
| `workload` | 1 | enrichment-consumer (a client under test) and the verifier (harness, ADR-015). The verifier starts only after the load generator finishes (ADR-013); an item that measures enrichment-consumer while the verifier runs must state the shared node in its plan |
| `loadgen` | 1, scale to N for saturation runs | load generation only, tainted so it never shares a node with clients under test |

Normal pools, not spot: a spot eviction mid-run looks like a client failure and contaminates results (ADR-008).

### Workloads (.NET 10, Confluent.Kafka 2.16.0 pinned)

Fact: Confluent.Kafka 2.16.0 was released 2026-10-07, targets net8.0 and net10.0, and depends on librdkafka.redist 2.16.0 or later (S12). Every result records the exact Confluent.Kafka and librdkafka versions.

- **`Parchwell.Kafka` (shared library).** The guidance as code: an Event Hubs configuration builder with every setting traceable to an inventory item; the Entra OAUTHBEARER token refresh handler (ADR-003); the librdkafka statistics to OpenTelemetry bridge (ADR-007); graceful shutdown (flush on stop, close on stop, commit on partition revoke). Each setting's XML doc comment links to its inventory item and result.
- **`loadgen`.** Deterministic, seeded producer. Reads a workload profile file and emits lifecycle events with tenant, document id, a per-key sequence number, its own instance ID and a unique application attempt ID in headers. Records every produce attempt's outcome in a ledger (ADR-012). Same seed, same schedule, every run.
- **`enrichment-consumer`.** The consumer under test. Simulates processing time per event type from the profile, can be told to fail a set percentage of messages, writes the document's latest state to `document-state`, writes large payloads to Blob and references them (ADR-006).
- **`verifier`.** The oracle: the component that classifies produce attempts only after their run is complete and valid. A separate consumer reading `document-events`; oracles for the other topics are decided when an item needs them. Validates the independent attempt inventory, then joins the consumed messages with the ledger into four outcome classes: ok, loss, phantom (consumed although the ledger says delivery failed) and reported failure. It also counts duplicates and reorders (ADR-012). Reads `document-events` between high watermarks (the current end offset of each partition) recorded before and after the load generator runs, and rejects ambiguous late-write runs (ADR-013). Invalid or incomplete runs retain diagnostic records without authoritative outcome totals.

### Scenario runner

Follow [ADR-023](adr/ADR-023.md#rehearsal-gate) for required rehearsals. The dispatch pins both phases to its commit, so merges can continue.

The scenario workflow owns infrastructure commands and runs the worker and judge Jobs described in ADR-020. It uses the existing private-network runner and GitHub OIDC identity. AGENTS.md hard safety rules 8 and 9 own trigger and dispatch restrictions. The approved candidate is proposed for publication through a verdict pull request; the workflow does not directly authorize a result.

### Observability

Single Azure Monitor backbone (ADR-007). Workspace-based Application Insights receives OpenTelemetry from every workload through the Azure Monitor exporter. Event Hubs diagnostic settings send resource logs to resource-specific tables (Fact: tables include `AZMSKafkaCoordinatorLogs`, `AZMSKafkaUserErrorLogs`, `AZMSApplicationMetricLogs`, `AZMSRunTimeAuditLogs`, `AZMSDiagnosticErrorLogs`; runtime audit logs are Premium-only; S10) and platform metrics to `AzureMetrics`. Application Insights, Container Insights, exporter participation and retention follow ADR-020. Automated KQL collection is removed, except for H02 as ADR-020 sets; section 10 queries remain unvalidated operator examples.

---

## 4. Key decisions

Each architecture decision record (ADR) is in its own file under `docs/adr/`. This section is their index. Each heading keeps the ADR's number and title, so existing links to it still resolve, and is followed by a link to the ADR's file. AGENTS.md "Skills" sets where a new ADR goes and how it is numbered.

### ADR-001: Partition key is `tenantId-documentId`

[docs/adr/ADR-001.md](adr/ADR-001.md)

### ADR-002: Terraform owns topics; partition counts are fixed for compacted hubs

[docs/adr/ADR-002.md](adr/ADR-002.md)

### ADR-003: Entra-only authentication with AKS workload identity and a custom OAUTHBEARER refresh handler

[docs/adr/ADR-003.md](adr/ADR-003.md)

### ADR-004: Premium with private endpoint only; persistent network layer

[docs/adr/ADR-004.md](adr/ADR-004.md)

### ADR-005: At-least-once delivery with store-after-process offsets and idempotent consumers

[docs/adr/ADR-005.md](adr/ADR-005.md)

### ADR-006: Claim-check for large payloads

[docs/adr/ADR-006.md](adr/ADR-006.md)

### ADR-007: Single Azure Monitor backbone

[docs/adr/ADR-007.md](adr/ADR-007.md)

### ADR-008: AKS-only harness on normal node pools, tainted load pool, seeded workload

[docs/adr/ADR-008.md](adr/ADR-008.md)

### ADR-009 (option, deferred): Bulk and interactive lanes

[docs/adr/ADR-009.md](adr/ADR-009.md)

### ADR-010: Platform prerequisites live outside this repo's Terraform

[docs/adr/ADR-010.md](adr/ADR-010.md)

### ADR-011: Terraform with Azure Verified Modules where they cover the need

[docs/adr/ADR-011.md](adr/ADR-011.md)

### ADR-012: The oracle is a per-message ledger, joined into four outcome classes

[docs/adr/ADR-012.md](adr/ADR-012.md)

### ADR-013: A run is the window between high watermarks recorded before and after the load generator

[docs/adr/ADR-013.md](adr/ADR-013.md)

### ADR-014: Scenarios are a definition file and an expected-outcome file per item; workers resolve deployment settings in-process

[docs/adr/ADR-014.md](adr/ADR-014.md)

### ADR-015: The baseline is Microsoft's guidance, every setting the harness depends on explicit and tagged; preview features never enter it

[docs/adr/ADR-015.md](adr/ADR-015.md)

### ADR-016: Component tests cause outcomes for real with Testcontainers Kafka and Toxiproxy; loss is simulated, and says so

[docs/adr/ADR-016.md](adr/ADR-016.md)

### ADR-017: Workers are Generic Host apps run as Kubernetes Jobs, and set a non-zero exit code on failure

[docs/adr/ADR-017.md](adr/ADR-017.md)

### ADR-018: Either tool implements; Codex reviews every pull request; the factory runs on plans, not metered keys

[docs/adr/ADR-018.md](adr/ADR-018.md)

### ADR-019: The verifier is the only authoritative judge of a live run's captured evidence; its checks come from the item's decision rules; only checked evidence is published

[docs/adr/ADR-019.md](adr/ADR-019.md)

### ADR-020: The workflow owns the infrastructure lifecycle; no .NET code orchestrates

[docs/adr/ADR-020.md](adr/ADR-020.md)

### ADR-021: B10 accepts timed-out sends, application retries and one producer restart in a second Job, and classifies late appends up to a sweep line

[docs/adr/ADR-021.md](adr/ADR-021.md)

### ADR-022: C03, C10 and C01 judge a two-member consumer group by a durable per-member processing record joined to the produce ledger

[docs/adr/ADR-022.md](adr/ADR-022.md)

### ADR-023: An approved plan or Hari's decision is the gate for a scenario run

[docs/adr/ADR-023.md](adr/ADR-023.md)

### ADR-024: K03's producer and heap-limit dispatches run a producer subject in its own container, beside a publisher container that keeps its journal

[docs/adr/ADR-024.md](adr/ADR-024.md)

---

## 5. Failure modes

Each entry links to the inventory items that test it. Detection queries are in section 10.

**FM-01: Throttling invisible on the dashboard.**
- Trigger: load beyond what the PUs can absorb.
- Blast radius: all producers and consumers on the namespace.
- Detection: client-side `kafka.broker.throttle.max_ms` rising while platform `ThrottledRequests` stays flat (Fact basis: S2). Query Q1.
- Mitigation: alert on client throttle, not platform metric; scale PUs; producer backpressure.
- Not protected against: sustained overload beyond 16 PUs (Fact: Premium maximum; S3).
- Inventory: B09, C05, H07. H01 traces this failure mode from documentation ([write-up](traces/H01.md)).

**FM-02: Idle connection dropped by Azure.**
- Trigger: a tenant idle for more than 240 s, then a produce (Fact: Azure closes idle connections after 240 s; S1).
- Blast radius: that client's first sends after the idle period.
- Detection: delivery failures or latency spikes after idle; broker `disconnects` and `connects` counters.
- Mitigation: `socket.keepalive.enable = true`, `metadata.max.age.ms = 180000`, and whatever A04 shows about `connections.max.idle.ms`.
- Not protected against: network paths that drop keepalives.
- Inventory: A02, A03, A04.

**FM-03: Oversized request closes the connection.**
- Trigger: a single event, or a batch of individually valid events, over the request limit.
- Blast radius: every message in the in-flight request.
- Detection: delivery errors and disconnects correlated with large messages.
- Mitigation: claim-check (ADR-006); explicit `message.max.bytes` and `batch.size` below the limit.
- Not protected against: a producer outside `Parchwell.Kafka` that bypasses the configuration builder.
- Inventory: B01, B02.

**FM-04: Rebalance storm.**
- Trigger: processing longer than `max.poll.interval.ms`, timeouts set too low, or rolling deploys.
- Blast radius: the whole consumer group stops consuming during each rebalance.
- Detection: `kafka.cgrp.rebalance_cnt` rising, lag rising, no errors (Fact basis: "no exception or error" when stuck rebalancing; S2). Query Q3.
- Mitigation: store-after-process with bounded processing time; slow work handed off rather than done in the poll loop; static membership if C06 shows it works.
- Not protected against: a consumer bug that blocks the poll loop indefinitely.
- Inventory: C01, C02, C03, C04, C06, C07.

**FM-05: Poison message.**
- Trigger: an event the consumer cannot process.
- Blast radius: the partition it sits on stalls.
- Detection: repeated processing failures for one offset; lag on one partition only.
- Mitigation: bounded retries, then DLQ with original headers.
- Not protected against: a poison event that crashes the process before the DLQ write.
- Inventory: none. C17 traces this failure mode from design ([write-up](traces/C17.md)).

**FM-06: Token acquisition or refresh fails.**
- Trigger: Entra outage, deleted federated credential, missing role.
- Blast radius: every client using that identity, once its current token expires.
- Detection: refresh-handler error metric; `AZMSRunTimeAuditLogs` authentication failures (columns to confirm at first run).
- Mitigation: refresh well before expiry; alert on refresh failure, not on eventual disconnect.
- Not protected against: a prolonged Entra outage.
- Inventory: F01, F03, F04.

**FM-07: Private DNS resolves the public address.**
- Trigger: missing VNet link, zone group, or a custom DNS forwarder misconfiguration, with public access disabled.
- Blast radius: every client in the affected network.
- Detection: authentication failures at bootstrap, not connection failures; `AZMSVnetConnectionEvents`. Measured in A06 with five fresh producers in one pod: a TCP connection to the public address succeeded, and each producer reported `SASL authentication error: The request was rejected by firewall checks.` after 18 to 526 ms ([report](../results/A06/2027-01-01.md)). Each also reported `1/1 brokers are down`, the text that a blocked path gives too (A05). The producers' reconnect setting was slower than the default. The run did not read `AZMSVnetConnectionEvents`.
- Mitigation: DNS zone groups and spoke links managed by Terraform; runner-VNet links created by `scripts/prerequisites.ps1` and protected by the SOA lock (ADR-010); a startup probe in every workload and a first step in the scenario workflow that resolve the namespace and fail fast on a public address.
- Not protected against: DNS changes outside Terraform.
- Inventory: A06.

**FM-08: Partition added, keys remapped.**
- Trigger: partition count increase on a keyed topic.
- Blast radius: ordering for every key that moves; for compacted topics, possibly the correctness of state.
- Detection: verifier reorder counts after the change; state comparison for compacted topics.
- Mitigation: no partition scale-up on keyed topics without draining (Fact basis: S5); fixed counts on compacted topics (ADR-002).
- Not protected against: someone changing partition count outside Terraform.
- Inventory: D02, E04.

**FM-09: Missed tombstone.**
- Trigger: a consumer offline for longer than the tombstone retention time.
- Blast radius: deleted documents survive in that consumer's local state.
- Detection: periodic reconciliation against the authoritative store.
- Mitigation: rebuild local state from the start of the compacted topic after long downtime.
- Not protected against: a reconciliation job that is itself not running.
- Inventory: E03.

**FM-10: Delete processed before legal hold.**
- Trigger: hold and delete events for documents in the same matter land on different partitions (ADR-001).
- Blast radius: a document under hold is deleted. Legal consequence, not just a data defect.
- Detection: audit of deletes against hold history.
- Mitigation: the delete handler checks current hold state in the authoritative store before acting.
- Not protected against: the authoritative store itself being stale.
- Inventory: E06.

**FM-11: Claim-check reference broken.**
- Trigger: event consumed before the blob write is visible, or blob deleted before the event is consumed.
- Blast radius: the affected documents' enrichment.
- Detection: blob-not-found counter.
- Mitigation: write blob before producing the event; blob retention at least event retention plus replay window.
- Not protected against: manual deletion of blobs.
- Inventory: B11.

**FM-12: Regional outage.**
- Trigger: UK South unavailable.
- Blast radius: the whole platform.
- Detection: client connection failures; replication lag metric if geo-replication is enabled.
- Mitigation: geo-replication with customer-initiated promotion, if UK West supports it (open item).
- Not protected against: in v1, the application tier itself; the harness runs in one region.
- Inventory: G01, G02, G03, G04.

Deliberately not protected in v1, across the design: egress data exfiltration from AKS (no egress firewall at build scale); customer-managed keys; a compromised workload identity acting within its granted roles.

---

## 6. Trade-offs

| Traded | For | The opposite wins when |
|---|---|---|
| Matter-level ordering | Burst throughput (ADR-001) | Cross-document order carries business meaning, or bursts are rare and small |
| Noisy-neighbour isolation | Simpler topology, no lanes in v1 | C19 shows interactive latency breaching target during bursts |
| Kafka-native topic management | Reviewed, drift-detected IaC (ADR-002) | Teams self-serve topics at a rate that makes pull requests a bottleneck |
| Exactly-once | Simplicity, and availability on Event Hubs (ADR-005) | The platform supports transactions, and duplicates are costly to absorb |
| Inline payloads | Request-size safety (ADR-006) | Payloads are uniformly small, or a second store is operationally unacceptable |
| Prometheus storage economics | One query language, one place to correlate (ADR-007) | The organisation already standardises on Prometheus and Grafana across many clusters |
| Cheap spot capacity | Clean, reproducible measurements (ADR-008) | The workload is batch, interruption-tolerant, and not being measured |
| Public endpoint simplicity | Data-plane isolation (ADR-004) | Clients outside Azure cannot reach the VNet and private connectivity is not available |
| Standard tier cost | Premium isolation, partition scale-up, compaction size, runtime audit logs | Throughput fits Standard, and these features are not needed |

---

## 7. Performance

Targets only. No results exist yet. Each result will state method: profile file, seed, repeat count, Confluent.Kafka and librdkafka versions, PU count, node size, date.

| Target | Value |
|---|---|
| Message loss | zero, per verifier, on every non-failure scenario |
| Per-document reordering | zero, per verifier, outside scenarios that deliberately change partitions |
| Duplicates | allowed; counted and reported, never silently absorbed |
| Burst drain at build scale | 2,000-document burst (10,000 events) drained to zero lag within 5 minutes on 1 PU (target, unverified) |
| Interactive event latency during a burst | p99 produce-to-consume under 2 s, excluding simulated processing time (target) |
| Repeat count | at least 5 runs per scenario configuration; results reported as distributions, not single values |

Open measurement: H07, the PU saturation point for this workload shape. Production capacity planning depends on it.

---

## 8. Cost

The unit prices and planning envelopes below are historical estimates dated 2026-10-11, not current limits or actuals. Prices are UK South retail list prices in GBP from the Azure Retail Prices API on that date (S8, S9).

### Unit prices

| Item | Price |
|---|---|
| Event Hubs Premium, per PU | GBP 0.9691 per hour (about GBP 707 per 730-hour month) |
| `Standard_D4ds_v5` Linux, pay-as-you-go | GBP 0.197743 per hour |
| Log Analytics, Analytics Logs ingestion | GBP 2.173667 per GB after the first 5 units |
| Log Analytics, Analytics Logs retention | GBP 0.098117 per GB per month |
| Event Hubs geo-replication data transfer, Zone 1 | GBP 0.0679 per GB |
| AKS Free tier control plane | no charge (not re-verified in this pass; confirm) |
| Private endpoints | not yet priced; small, confirm |

### Build scale

Harness running cost (1 PU, 3 nodes): about GBP 1.56 per hour, plus Log Analytics ingestion and private endpoints.

- Always-on would be about GBP 1,140 per month. Lifecycle cleanup follows AGENTS.md hard safety rule 6.
- Estimate for the v1 build: about 330 harness hours (about 175 scenario-run hours plus about 150 hours of development and debugging), about GBP 520 compute, plus saturation runs on more PUs and nodes, geo-replication runs at double PUs, and Log Analytics. Planning envelope: GBP 800 to 1,200 across the whole v1 build. Low confidence.

### Re-validation (decided 2026-10-11)

- Full inventory re-run quarterly. Estimate: about 175 harness hours, roughly GBP 270 or more per run.
- Canary subset on each Confluent.Kafka release. The subset is chosen at v1 from items whose result depends on client behaviour (candidates: A01, A04, B02, B04, B08, C05, C08, F01). Estimate: well under 10 percent of a full run.
- A workflow that uses `parchwell-scenarios` triggers only on `workflow_dispatch` (AGENTS.md hard safety rule 8), so a schedule never spends money unattended; a re-validation run is dispatched under an approved plan or a decision (ADR-023).
- A changed result opens an issue automatically and marks the affected README row as re-validating.

### Production scale

Not estimable honestly until H07 measures the PU saturation point. Structure: PUs times GBP 707 per month; doubled for geo-replication (Fact: the secondary gets the same number of PUs and both are billed; S13) plus replicated GB; plus AKS on Standard tier; plus Log Analytics.

### Actuals

ADR-020 removes cost from results and removes reservation/reconciliation; the historical estimates above are not spending caps.

---

## 9. Security and identity

- **Data plane: Entra only.** Local (SAS) authentication disabled on the namespace. OAUTHBEARER through a custom refresh handler using `WorkloadIdentityCredential` (ADR-003).
- **Least privilege.** Role assignments follow ADR-003, including its explicitly selected test-only probe exceptions. No identity can create or delete topics, except `probe` in a D01 run that uses the D01 exception. Assignments live in Terraform. The two ledger roles are scoped to the `ledger` container, not the storage account (ADR-012).
- **Workload identity.** One user-assigned identity per workload, federated to a single Kubernetes service account in a single namespace. Federated credentials recreated per cluster.
- **Control plane.** AKS local accounts disabled; Entra integration with Azure RBAC for Kubernetes. Terraform apply runs through the main-only scenario environment, gated by an approved plan or Hari's decision (ADR-023). Destroy-only recovery also trusts the main-only `parchwell-sweeper` environment without required reviewers, using a second federated credential on the same app. Hari creates both external prerequisites; no new identity or role assignment is introduced ([decision #114/6332413257](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/114#issuecomment-6332413257)). The scenario workflow's stop-only `batch-stop` job also uses `parchwell-sweeper`, so the dispatch-end AKS stop that AGENTS.md hard safety rule 6 requires does not wait for a second approval. GitHub applies required reviewers to each job that references the environment ([required reviewers](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments#required-reviewers), read 2026-11-01). Hari decided this on 2026-11-01 ([decision #240/6556930056](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/240#issuecomment-6556930056)).
- **Network.** Public network access disabled on Event Hubs and Storage. Private endpoints only. AKS API server access through authorised IP ranges covering Hari's address and the runner VNet's egress address (private cluster deferred; it adds friction for local kubectl without changing the data-plane posture). Workflow access and dispatch restrictions are owned by AGENTS.md hard safety rules 8 and 9.
- **Audit.** Premium runtime audit logs (`AZMSRunTimeAuditLogs`) record data-plane access per identity.
- **Storage.** The ephemeral account is configured with shared keys disabled and Entra-only access. The existing external state backend must meet the same authentication and private-access prerequisites before deployment; its settings are not managed or established by these Terraform mocks ([backend rule](engineering/terraform.md#checks-ci-required)).
- **Deploying identity.** Terraform runs as an app registration created and permissioned by Hari, federated to GitHub OIDC as above. Its role assignments, including those on `rg-platform-privatedns` and the runner VNet, are outside this repo.
- **Not covered in v1.** Customer-managed keys; egress firewall; Azure Policy enforcement of the above. Deferred, listed in section 12.

---

## 10. Operations

### Deploy

Deployment follows ADR-020's three roots and workflow-owned lifecycle. Hari applies infra/persistent; workflows apply infra/cluster and apply/destroy infra/ephemeral. Worker settings are resolved in-process under ADR-014. The #138 lifecycle and phase children provide the executable workflow and macOS instructions.

### Observe

Every query below is unvalidated until the first run. Collection is not part of workflow evidence under ADR-020. Metric names are the ones `Parchwell.Kafka` will emit. Application Insights OpenTelemetry metrics land in `AppMetrics`, with dimensions in `Properties`.

**Q1: Client-observed throttling versus platform throttling metric (FM-01).**
```kusto
let window = 1h;
let client = AppMetrics
    | where TimeGenerated > ago(window)
    | where Name == "kafka.broker.throttle.max_ms"
    | summarize clientThrottleMaxMs = max(Max) by bin(TimeGenerated, 1m);
let platform = AzureMetrics
    | where TimeGenerated > ago(window)
    | where ResourceProvider == "MICROSOFT.EVENTHUB" and MetricName == "ThrottledRequests"
    | summarize platformThrottled = sum(Total) by bin(TimeGenerated, 1m);
client
| join kind=fullouter platform on TimeGenerated
| project TimeGenerated = coalesce(TimeGenerated, TimeGenerated1), clientThrottleMaxMs, platformThrottled
| order by TimeGenerated asc
```

The Event Hubs metrics reference marks `ThrottledRequests` as not exportable through diagnostic settings ("DS Export" `No`, [line 73](https://github.com/MicrosoftDocs/azure-monitor-docs/blob/6b3769e284c0234a021a3ff9c86c821414ad3eb0/articles/azure-monitor/reference/supported-metrics/microsoft-eventhub-namespaces-metrics.md)). Inference: the metric does not reach `AzureMetrics`, so `platformThrottled` stays empty even when the namespace throttles; read it from Azure Monitor metrics instead. #155 reported another such metric in `AzureMetrics`, so this is not confirmed ([H01 write-up](traces/H01.md)).

**Q2: Consumer lag per partition.**
```kusto
AppMetrics
| where TimeGenerated > ago(30m)
| where Name == "kafka.partition.consumer_lag"
| extend topic = tostring(Properties["topic"]),
         partition = toint(Properties["partition"]),
         consumerGroup = tostring(Properties["group"])
| summarize lag = max(Max) by bin(TimeGenerated, 1m), topic, partition, consumerGroup
| order by TimeGenerated asc
```

**Q3: Rebalance storm (FM-04).**
```kusto
AppMetrics
| where TimeGenerated > ago(1h)
| where Name == "kafka.cgrp.rebalance_cnt"
| extend clientId = tostring(Properties["client_id"])
| summarize rebalances = max(Max) - min(Min) by bin(TimeGenerated, 5m), clientId
| where rebalances > 2
```

**Q4: Verifier integrity per scenario.**
```kusto
AppMetrics
| where TimeGenerated > ago(2h)
| where Name in ("parchwell.verifier.ok", "parchwell.verifier.loss", "parchwell.verifier.phantom", "parchwell.verifier.reported_failure", "parchwell.verifier.duplicate", "parchwell.verifier.reorder")
| extend scenario = tostring(Properties["scenario"])
| summarize total = sum(Sum) by scenario, Name
| order by scenario asc, Name asc
```

**Q5: Kafka errors reported by the service.**
```kusto
AZMSKafkaUserErrorLogs
| where TimeGenerated > ago(1h)
| summarize occurrences = count() by EventhubName, Message
| order by occurrences desc
```

**Q6: Data-plane access audit (FM-06).** Columns to confirm at first run.
```kusto
AZMSRunTimeAuditLogs
| where TimeGenerated > ago(1h)
| take 50
```

**Q7: Geo-replication lag (FM-12).** Microsoft documents this for the `AzureDiagnostics` destination (S13); the resource-specific equivalent in `AZMSApplicationMetricLogs` is to be confirmed.
```kusto
AzureDiagnostics
| where TimeGenerated > ago(1h)
| where Category == "ApplicationMetricsLogs"
| where ActivityName_s == "ReplicationLag"
```

Missed scheduled runs are detected by GitHub Actions workflow failure notifications, not Azure Monitor, because the ephemeral layer does not exist between runs.

### Tear down

Cleanup ownership and timing follow AGENTS.md hard safety rules 2 and 6. The workflow destroys the ephemeral layer and stops the reused cluster; infra/cluster is not destroyed by the workflow.

### Recover

- Failed ephemeral apply: recover through the authorized workflow cleanup path; no agent-session apply or destroy. Cluster recovery follows the lifecycle implementation.
- Stuck consumer group: delete pods, confirm rebalance in Q3, confirm lag recovering in Q2.
- Lost state in `document-state` consumers: rebuild from the beginning of the compacted topic.
- Promotion (if geo-replication is enabled): customer-initiated; procedure written from G01 results.

---

## 11. Demo path

Under 5 minutes, no Azure subscription needed:

1. README top: the results table, one row per inventory item: guidance, observed behaviour, verdict (confirmed, contradicted, undocumented, untestable), link.
2. Open one contradicted item, for example A01 (`request.timeout.ms` default). Read: claim, method, observed result, the Confluent.Kafka symptom, the KQL that detects it.
3. Open its `results/` JSON to see raw numbers, versions, and date.
4. Watch the recorded run for that scenario (GIF in the scenario folder).

Optional, longer: reproduce any scenario in your own subscription with `make scenario S=<id>`, after applying the persistent layer.

---

## 12. Scope cuts

### v1 scope

- Frozen inventory below, every item traced across design, .NET code, Terraform, security, symptom, detection, and runbook, or marked out of scope or untestable with a reason.
- Event Hubs Premium only, UK South, private endpoints, Entra only.
- Confluent.Kafka on .NET 10 only.

### Explicitly deferred (v1.1 or later)

Standard and Dedicated tiers. SAS authentication. AMQP interoperability. Kafka Connect and Debezium. Schema registry (Azure Schema Registry or Confluent). KEDA autoscaling of consumers on lag. Event Hubs Capture. Customer-managed keys. Egress firewall. Managed Prometheus and Grafana. Hub-and-spoke with a hub Azure Firewall: the required rules and the Kafka-specific risks are documented in [docs/networking/hub-firewall.md](networking/hub-firewall.md) but not tested. Bulk and interactive lanes (ADR-009). Multi-region application deployment. A Java client comparison. Producer OAUTHBEARER refresh with `dotnet.producer.enable.background.poll` false and no explicit `Poll` (K-47, producer half; moved out of F01 for #302).

### Documentation conflicts found while blueprinting

These are the highest-value items in the inventory, because they are where a reader following the docs today can go wrong:

1. **A01.** Microsoft states the librdkafka default `request.timeout.ms` is 5000 (S1). librdkafka's own configuration reference lists the default as 30000 (S6). Amendment 1 adds: librdkafka documents `request.timeout.ms` as broker-enforced, while the client's own wait is `socket.timeout.ms` (catalogue finding 6).
2. **D01.** Microsoft's configuration page says the AdminClient cannot manage topics (S1). Microsoft's partitions page says to use AlterTopics to add partitions (S5).
3. **B04.** Microsoft's Java table says to keep idempotence enabled "for exactly-once producer semantics" and states a default of `true` (S1); the same page lists exactly-once semantics as not supported (S1); librdkafka's default is `false` (S6).
4. **A04.** Microsoft's librdkafka table omits `connections.max.idle.ms` (S1); librdkafka applies an Azure-specific heuristic when it is left at default (S6). Amendment 1 adds: the heuristic only fires when the bootstrap address contains "azure", which `servicebus.windows.net` does not (K-36).
5. **F01, F02.** Microsoft's required connection settings are SAS-based (S1); its OAuth samples are Java and Go (S11); librdkafka's built-in Azure option uses IMDS (S6), which AKS workload identity does not use (inference).
6. **B05.** Microsoft's configuration page lists Kafka transactions as "Not currently supported" (S1); its transactions guide says they are "in Public preview in Premium, and Dedicated tier" (S18). Found during amendment 1 review, 2026-10-13.

### Frozen inventory

Legend. Type: T = tested, D = traced from documentation and design (cheap or impossible to test at build scale, reason stated), X = out of scope (reason stated). Size: S, M, L (see section 14).

**A. Connection, timeouts, network**

| ID | Item | Source | Type | Size |
|---|---|---|---|---|
| A01 | `request.timeout.ms`: documented default 5000 versus librdkafka 30000; behaviour at each and at the recommended 60000 under throttling | S1, S6 | T | M |
| A02 | `socket.keepalive.enable` default `false` versus required `true` | S1, S6 | T | M |
| A03 | `metadata.max.age.ms` default 900000 versus required under 240000 | S1, S6 | T | S |
| A04 | `connections.max.idle.ms` absent from Microsoft's librdkafka table; librdkafka Azure heuristic at default | S1, S6 | T | M |
| A05 | Port 9093 blocked by an NSG; confirm no listener on 9092 | S2, S15 | T | S |
| A06 | Private DNS resolves the public address with public access disabled | S13 (inference for Kafka) | T | M |

**B. Producer**

| ID | Item | Source | Type | Size |
|---|---|---|---|---|
| B01 | Single event over the request limit | S1, S3 | T | S |
| B02 | Batch of individually valid events over the limit; librdkafka may exceed `message.max.bytes` by one message | S3, S6 | T | M |
| B03 | Compression other than gzip: message format version error | S1, S2 | T | S |
| B04 | Idempotent producer on Event Hubs; documentation conflict | S1, S6 | T | M |
| B05 | `transactional.id` set: failure surface | S1, S6 | T | S |
| B06 | `acks = 1` versus `all`: durability and throughput | S1 | T | M |
| B07 | `linger.ms` (librdkafka default 5 ms) latency versus throughput | S1, S6 | T | S |
| B08 | `consistent_random` (CRC32) versus `murmur2_random` (Java-compatible): same key, different partition | S6 | T | M |
| B09 | Produce throttling at PU saturation; Policy Violation when delay exceeds `request.timeout.ms` | S2 | T | L |
| B10 | `message.timeout.ms` expiry plus application retry: duplicates | S6 | T | M |
| B11 | Claim-check ordering and retention (FM-11) | design | T | M |

**C. Consumer and consumer groups**

| ID | Item | Source | Type | Size |
|---|---|---|---|---|
| C01 | `session.timeout.ms` 30000 recommended versus 45000 default | S1, S6 | T | S |
| C02 | `heartbeat.interval.ms` changed from default | S1 | T | S |
| C03 | Processing exceeds `max.poll.interval.ms` (6-minute outlier) | S1, S6 | T | M |
| C04 | No records and constant rebalancing, no error | S2 | T | M |
| C05 | Fetch throttling: empty record set, no error code | S2 | T | L |
| C06 | Static membership (`group.instance.id`) during rolling deploys | S1, S6 | T | M |
| C07 | Eager versus `cooperative-sticky` assignment under bursts | S6 | T | M |
| C08 | `group.protocol = consumer` (KIP-848) support on Event Hubs | S6 | T | S |
| C09 | Offset commits throttled at 2 per second per partition; commit-per-message | S2 | T | M |
| C10 | Store-after-process versus default auto offset store: loss and duplicates on crash | S6 | T | M |
| C11 | Offset metadata over 1,024 bytes | S2 | D: the pinned client exposes no commit metadata ([managed API](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/TopicPartitionOffset.cs), [native conversion](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/Impl/SafeKafkaHandle.cs#L1342-L1373)) | S |
| C12 | `group.id` over 256 characters | S2 | T | S |
| C13 | 1,000 Kafka consumer groups per namespace | S3 | X: adds no value ([#905 decision 7675451877](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/905#issuecomment-7675451877)) | - |
| C14 | Zombie consumer sharing a `group.id` | S1 | T | M |
| C15 | Offsets expire beyond retention; librdkafka `auto.offset.reset` default `largest` skips silently | S1, S6 | D: not tested because of cost ([#905 decision 7675775668](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/905#issuecomment-7675775668)) | M |
| C16 | 5,000 concurrent receive requests per event hub | S3 | D: needs client counts beyond build scale | S |
| C17 | Poison message and DLQ (FM-05) | design | D: common sense that the design must include; a test adds no value ([#905 decision 7675509689](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/905#issuecomment-7675509689)) | M |
| C18 | Graceful shutdown on SIGTERM: flush, close, commit on revoke | design | T | M |
| C19 | Noisy tenant: interactive latency during another firm's burst | design | T | M |

**C02 note** ([#794 decision 7461393530](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461393530), points 3 and 7). C02 compares `heartbeat.interval.ms` 3000 with 10000, each with `session.timeout.ms` 30000 on every member, by the time the member that stays takes to hold a stopped member's partitions after a `Close` stop, and by rebalances and consumer errors in a steady run. Every other heartbeat value is not tested, because C02 runs two configurations. A heartbeat against a `session.timeout.ms` near its 6000 floor is not tested in C02, because C04 already ran a 6000 session timeout.

**D. Topic management and capacity**

| ID | Item | Source | Type | Size |
|---|---|---|---|---|
| D01 | AdminClient CreateTopics, CreatePartitions, DescribeConfigs; documentation conflict | S1, S5 | T | M |
| D02 | Partition added to `document-events`: key remap, reorder, rebalance after metadata refresh | S5 | T | L |
| D03 | 200 partitions per PU at namespace level | S3 | T | S |
| D04 | 10,000 brokered connections per PU | S3 | D: needs connection counts beyond build scale | S |
| D05 | 100 event hubs per PU | S3 | D: documentation trace only | S |

**D01 note** ([#224 decision 2](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/224#issuecomment-6438353573)). If D01 shows that Kafka `CreateTopics` creates event hubs on the namespace, D01 adds one check to its live run: it keeps creating one-partition topics until the client returns an error, and records that error. On the 1 PU namespace the 98th create would be the 101st event hub; [the D05 write-up](traces/D05.md) gives the arithmetic. If `CreateTopics` fails, the check does not run.

**E. Log compaction**

| ID | Item | Source | Type | Size |
|---|---|---|---|---|
| E01 | Tombstone (null value) produce and consume in Confluent.Kafka | S14 | T | S |
| E02 | Several values per key visible between compaction runs | S14 | T | M |
| E03 | Consumer offline beyond tombstone retention misses a delete (FM-09) | S14 | T | M |
| E04 | Partition added to a compacted event hub: allowed? does state split? | S5, S14 (inference) | T | L |
| E05 | 250 GB per partition on compacted hubs | S3, S14 | D: beyond build scale | S |
| E06 | Legal hold race (FM-10) | design | T | M |

**F. Identity and access**

| ID | Item | Source | Type | Size |
|---|---|---|---|---|
| F01 | OAUTHBEARER with AKS workload identity through a Confluent.Kafka refresh handler | S11, S6 | T | L |
| F02 | librdkafka `azure_imds` under workload identity | S6 | T | S |
| F03 | Token refresh failure: Entra unreachable, federated credential deleted | design | T | M |
| F04 | Missing data-plane role: error surface | S2 | T | S |
| F05 | SAS PLAIN attempt with local auth disabled | S1 | X: no point in testing it ([#1099 decision 8189109726](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1099#issuecomment-8189109726)) | - |
| F06 | Role scope: event hub versus namespace | design | T | S |

**G. Disaster recovery**

| ID | Item | Source | Type | Size |
|---|---|---|---|---|
| G01 | Planned promotion: client errors, producer rejection, consumer pause, librdkafka rebootstrap | S13, S6 | T if UK West supports geo-replication, else D | L |
| G02 | Forced promotion with asynchronous replication: loss and duplicates within maximum lag | S13 | as G01 | L |
| G03 | Replication lag reaches maximum: primary throttles ingress | S13 | as G01 | M |
| G04 | One private DNS zone per region | S13 | D: single-region harness | S |
| G05 | Geo-disaster recovery (metadata-only alias) | S2 | X: geo-replication supersedes it on Premium | - |

**G01 note** ([#224 decision 3](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/224#issuecomment-6438353573)). G01's evidence will record each node pool's LocalDNS mode. S13 states that after promotion "the private endpoint keeps working without any change" and that "Each region resolves the namespace name to its local endpoint, regardless of which region is primary" (geo-replication.md lines 259 and 267, azure-docs commit `6da87e3`). Inference: promotion does not change the DNS answer a pod receives through the private endpoint, so G01 does not expect a LocalDNS cache to serve a stale address; [the K09 write-up](traces/K09.md) gives the reasoning.

**H. Operations and observability**

| ID | Item | Source | Type | Size |
|---|---|---|---|---|
| H01 | Throttling absent from ThrottledRequests; detect from client statistics | S2, S7 | D: without a throttle event there is nothing to detect ([#155 decision 2](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/155#issuecomment-6442094735)) | S |
| H02 | Client `consumer_lag` versus `AZMSApplicationMetricLogs` ConsumerLag | S7, S10 | T | M |
| H03 | UnknownServerException | S2 | D: cannot be triggered deliberately | S |
| H04 | Kafka client older than 1.0 | S2 | X: Confluent.Kafka 2.16 only | - |
| H05 | AMQP-encoded headers unreadable by Kafka consumers | S2 | X: no AMQP producer in v1 | - |
| H06 | Basic tier TopicAuthorizationException | S2 | X: Premium only | - |
| H07 | PU saturation point for the Parchwell workload shape | design | T | L |
| H08 | Scheduled re-validation run fails to start | design | X: scenario runs start only by dispatch ([#1099 decision 8188989593](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1099#issuecomment-8188989593), point 6) | - |

Totals: 66 items. Tested or traced with effort: 62 (S 26, M 28, L 8). Out of scope: 4.

### Inventory amendment 1 (approved by Hari, 2026-10-12)

Reason: the frozen list covered Kubernetes behaviour only through C04, C06, C07 and C18. A sourced review of 58 practices and failure modes at the Kafka client, Kubernetes and Event Hubs boundary ([docs/research/kubernetes-kafka-clients.md](research/kubernetes-kafka-clients.md)) found gaps. Each of the 58 was sorted by one rule: covered by an existing item, folded into it; specific to Kafka or Event Hubs, reproducible at build scale and not covered, a new tested item; generic Kubernetes or .NET behaviour, an engineering rule for this harness and a guide section (the rules are written into docs/engineering/ with the code half, where they are designed against the real manifests and identities); not reproducible at build scale, a traced item.

**K. Kubernetes runtime (new)**

| ID | Item | Source | Type | Size |
|---|---|---|---|---|
| K01 | Probe design for Kafka workers: liveness, startup and readiness; restart storms during long processing or rebalances | K-11, K-12, K-13 | D: traced from the C03, C04 and C07 results and the Kubernetes probe documentation, because our members run as Jobs that are never restarted ([#911 decision 7680346850](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680346850); [write-up](traces/K01.md)) | M |
| K02 | CPU limits: CFS throttling of librdkafka threads, missed heartbeats, error-free rebalances; `ProcessorCount` under a CPU limit | K-14, K-15 | T | M |
| K03 | Native memory against pod memory limits: librdkafka queues outside the GC heap, OOMKill before QueueFull; GC heap hard limit and GC mode | K-16 to K-19 | T | M |
| K04 | DNS `ndots:5` lookups for the Event Hubs name; re-resolution on reconnect once the `broker.address.ttl` cache expires, with one configuration at TTL 0 | K-39 | T | S |
| K05 | Scaling events: replicas above the partition count, CPU-based HPA flapping, rebalance per scale event | K-20, K-21 | X: a rebalance per scale event repeats the rebalances that C04 and C06 observed, and scaling needs a scalable workload resource such as a Deployment with an autoscaler, while ADR-017 runs the workers as Jobs ([#905 decision 7675581648](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/905#issuecomment-7675581648)) | - |
| K06 | Spot eviction notice against the termination grace period (Microsoft pages disagree) | K-31 | D: harness uses normal pools (ADR-008) | S |
| K07 | Zone spread of consumer group members | K-32 | D: a zone outage cannot be induced | S |
| K08 | VM freeze pauses: Microsoft describes them as lasting a few seconds; a rebalance follows only if a pause exceeds `session.timeout.ms` | K-33 | D: a platform freeze cannot be triggered | S |
| K09 | LocalDNS prerequisites and effects | K-40 | D: LocalDNS changes the DNS path for every item; Hari's [2026-10-28 ARM reading](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/225#issuecomment-6461761513), taken with the cluster stopped, reports control plane and pools `system`, `workload` and `loadgen` at `1.36.5`, with no pool `localDNSProfile`; LocalDNS off is an inference ([trace and version-specific source](traces/K09.md)); moving to 1.37 defaults eligible AKS Standard pools without an explicit profile to `Preferred`, enabling LocalDNS when compatibility checks pass; a separate pool would avoid reimaging existing pools (inference) but adds a node and changes ADR-008 | S |
| K10 | SNAT port use for Entra egress | K-41 | D: exhaustion needs scale | S |

**K05 note** ([#794 decision 7461393530](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461393530), point 2). K05 is not part of the batch of C02, C07 and C14. Its form was decided after that batch: out of scope, with the reason in its row above ([#905 decision 7675581648](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/905#issuecomment-7675581648)).

**K01 note** ([#911 decision 7680346850](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680346850), adopted on #912 by [decision 7680688569](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7680688569)). K01 is traced, not tested. Not tested: a self-sustaining restart cycle (K-11), because our member Jobs never restart (ADR-017) and the C04 run does not show that a low session timeout alone causes a self-sustaining loop; the startup-probe claim that the first token fetch and group join happen only once `Consume` runs (K-12); and the claim that readiness and `minReadySeconds` pace rollouts (K-13), because our members are Jobs, not Deployments. [The K01 write-up](traces/K01.md) sets the C03, C04 and C07 results against the probe defaults.

**K02 note** ([#911 decision 7680406943](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680406943), point 2, adopted on #912 by [decision 7680688569](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7680688569)). K02's tested scope is the wording of [proposal revision 2](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680483441)'s narrowing table, which [#911 decision 7688749440](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7688749440), point 1, adopted on #912 by [decision 7688751460](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7688751460), answers as recommended, with the limits on the subject member only ([#911 decision 7680251244](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680251244), point 4): CPU throttling, rebalances, consumer errors and heartbeat-related statistics at two CPU limits, under a CPU-bound processing load, with `Environment.ProcessorCount` and the thread pool sizes recorded. Not tested: every other CPU limit, because a dispatch runs two configurations; and production-shaped CPU load, because the load is synthetic.

**K03 note** ([#911 decisions 7680363449](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680363449), [7680390461](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680390461), [7680406943](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680406943) and [7680537128](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680537128), adopted on #912 by [decision 7680688569](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7680688569)). K03 runs three dispatches of two configurations each: the consumer's memory limit; the producer's memory limit while its delivery to Event Hubs is stalled; and, on a producer whose queue limit is sized to fit its pod, the default GC heap hard limit percent against a lower one ([#911 decision 8064350959](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-8064350959), adopted on #1024 by [decision 8064419682](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8064419682)). The third dispatch runs only if a trial on the cluster finds a queue limit at which the default setting is killed and the lowered setting survives in every repeat; otherwise the heap hard limit is published as not tested ([#1024 decision 8071877889](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8071877889)). Not tested: workstation against server GC; memory limits other than the two in each dispatch; the absolute `DOTNET_GCHeapHardLimit` form, only the percent form; GC settings on any member other than the K03 producer subject; consumer prefetch settings other than the baseline; producer payload sizes and rates other than the one each plan sets; a stall caused by broker throttling instead of an egress block; and which thread's allocation caused an OOM kill.

**K04 note** ([#911 decision 7680406943](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680406943), point 2, adopted on #912 by [decision 7680688569](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7680688569)). K04's tested scope is the wording of [proposal revision 2](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680483441)'s narrowing table, which [#911 decision 7688749440](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7688749440), point 1, adopted on #912 by [decision 7688751460](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7688751460), answers as recommended: how many DNS queries one resolution of the Event Hubs name costs under `ndots:5`, and the queries per reconnect at `broker.address.ttl` 1000 and 0. Not tested: a reduced `ndots` or a trailing-dot name, because each would be a third configuration; and an address change behind the Event Hubs name during a run.

**Folded into existing items** (configurations or hypotheses added; the catalogue row is the source)

| Item | Added |
|---|---|
| A02 | Narrowed for #301 ([#301 proposal decisions](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/301#issuecomment-6562996229), decision 3). Effective keepalive timers: `socket.keepalive.enable` sets SO_KEEPALIVE only and AKS defaults to 7200 s (K-35). Two configurations: the librdkafka default `false`, and `true` with the node's keepalive timers unchanged; no pod sysctl. Whether Event Hubs counts keepalive probes as activity (K-37) is not tested |
| A01 | Reframed: librdkafka's `request.timeout.ms` is broker-enforced; the client's per-request wait is the lesser of `socket.timeout.ms` and the remaining `message.timeout.ms` (catalogue finding 6). Configurations add `socket.timeout.ms`; hypothesis: the client's per-request wait is governed by `socket.timeout.ms` and a timed-out request is resent natively, decided in the component experiment; whether Event Hubs honours the broker-side `request.timeout.ms` is not decidable with the pinned client's available evidence (#75) |
| A03 | Configuration added for #301 ([#301 proposal decisions](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/301#issuecomment-6562996229), decision 4; [#301 split decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/301#issuecomment-6563452228), point 3): `topic.metadata.refresh.interval.ms=180000`, with `metadata.max.age.ms` kept at the baseline 180000, so it differs from Microsoft's configuration only in the refresh interval |
| A04 | Reframed: the librdkafka Azure heuristic matches "azure" anywhere in `bootstrap.servers`; it does not fire for `servicebus.windows.net` unless the namespace name contains the string (K-36). This repo's namespace names must not contain it, enforced by Terraform validation, and the write-up states the condition. Detection through the statistics `disconnects` counter (K-38). A04's default configuration omits `connections.max.idle.ms`, so the client leaves the key unmodified; this is an approved exception to ADR-015's explicit-setting rule for that configuration only ([#301 split decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/301#issuecomment-6563452228), point 2) |
| B04, B10 | Idempotence does not survive a pod restart (K-53) |
| B05 | Transactions: Microsoft's pages conflict (unsupported versus public preview on Premium); B05 tests whether a `transactional.id` producer works on the Premium namespace, not only its failure surface (K-53, conflict 6) |
| C03 | Pause and resume while processing; keep calling `Consume` (K-55); no commit on partitions lost (K-28). Narrowed for #499 ([decision 6894534441](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/499#issuecomment-6894534441), point 3): consumer token refresh runs only inside `Consume` (K-47) is not tested |
| C04 | Crash-looping consumer: restart back-off and a rebalance per restart (K-09). Narrowed for #597 ([decision 7235680921](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7235680921), points 2 and 4): a rebalance per restart is tested with sequential subject Jobs started by the workflow; the Kubernetes restart back-off itself is not tested |
| C06 | Deployment versus StatefulSet for `group.instance.id` (K-23, K-25); duplicate ID fencing (K-24); rolling update surge (K-22); node drain and AKS upgrade with a PDB (K-29, K-30); static members do not send LeaveGroup (K-05). Narrowed for #597 ([decision 7235680921](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7235680921), point 2): dynamic versus static membership across one stop and one rejoin of Job members within `session.timeout.ms` (K-25), and no LeaveGroup from a static member (K-05), are tested; the result covers one stop and one rejoin, not a rolling deploy. Deployment versus StatefulSet (K-23), rolling update surge (K-22), node drain and AKS upgrade with a PDB (K-29, K-30) and duplicate ID fencing (K-24) are not tested |
| C07 | Rolling update surge with cooperative assignment (K-22); eager to cooperative migration: Confluent documents two rolling restarts with both assignors listed, which librdkafka v2.16.0 rejects, so the test question is which migration librdkafka permits and what it costs (K-26); Confluent.Kafka handler limits under cooperative rebalancing (K-27). Narrowed for #794 ([decision 7461393530](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461393530), points 4 and 7): the broker-side half of a rolling update surge, a new member joining before the old one leaves, is tested with overlapping subject Jobs started by the workflow (K-22). The Deployment controller's half of K-22 (surge percentages, readiness) is not tested, because it needs a Deployment, which ADR-017 rejects for test workloads. Eager to cooperative migration (K-26) is not tested, because a mixed group would be a third configuration and librdkafka says cooperative and eager strategies must not be mixed (S6). Confluent.Kafka handler limits under cooperative rebalancing (K-27) are not tested, because the worker sets the `Action` handler variants, not the `Func` revoked and lost handler variants, which Confluent.Kafka says may not be specified when incremental rebalancing is in use (S56), so a run cannot exercise them |
| C09 | Shutdown commits under the 2 per second per partition throttle, with auto-commit on (`Close` commits) and off (explicit commit) as separate configurations (K-56). Narrowed for #1061 ([decision 8143867528](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8143867528), point 2, for the two configurations; [#1065 decision 8148360020](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1065#issuecomment-8148360020), point 1, for the parts not tested): only the explicit-commit configuration is driven over the limit; the shutdown with auto-commit on is tested, but not while over the limit; the 1 MB internal log size and asynchronous commits are not tested (ADR-022 Amendment 4) |
| C10, C15 | Killed before the first auto-commit, with `auto.offset.reset` `largest` (K-57); tested under C01 only for #499, with the subject killed at its first message ([decision 6894534441](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/499#issuecomment-6894534441), point 3, as changed by [#510 decision 7031523104](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/510#issuecomment-7031523104), point 1) |
| C14 | Job double start as a source of concurrent members (K-08, K-24). Narrowed for #794 ([decision 7461393530](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461393530), point 7): the consequence of a double start, two subject instances with the same `group.instance.id` running at once, is tested with overlapping subject Jobs started by the workflow (K-24). The cause, a Kubernetes Job started twice (K-08), is not tested, because it cannot be caused on cue. Fencing under the KIP-848 consumer protocol is not tested, because our namespace did not offer that protocol ([C08 result](../results/C08/2026-10-28.md)) |
| C18 | Grace period shorter than flush plus close (K-03, K-04); shell-form `ENTRYPOINT` image (K-02); `Close` versus `Dispose` (K-05); commit on revoke versus lost (K-28); shutdown commit with auto-commit on and off (K-56). Narrowed for #597 ([decision 7235680921](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7235680921), points 2, 3 and 5): with the subject's pod deleted by the workflow, `Close` versus `Dispose` (K-05) and commit on revoke (the revoked half of K-28) are tested; losing partitions while running (the lost half of K-28) is not tested, because neither configuration loses its partitions while running. Each repeat records the time from the observed SIGTERM to process exit against the 30 s grace (K-03, recorded only). A grace period shorter than the close as its own configuration (K-03), producer flush on shutdown (K-04), the shell-form `ENTRYPOINT` image (K-02) and shutdown commit with auto-commit off (K-56) are not tested |
| D04 | Broker connections per client; record the broker count in every evidence pack (K-42) |
| F01 | Narrowed for #302 to the [handler-test decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/245#issuecomment-6532364305): with the Identity SDK as a black box and an explicit, default-off, test-only cap on the token expiry passed to Kafka, the test checks four things on the same native producer and consumer clients: native scheduling calls our refresh handler again, the handler calls the Identity SDK again, the returned token installs, and producer delivery and consumer reads continue. A cached SDK token passes. It does not test natural expiry, new token issuance, assertion rotation or broker re-authentication. Moved out: projected token TTL and re-read of the token file to F03 (K-44); token resource to F04 (K-45); consumer refresh only inside `Consume` to C03 (K-47); producer refresh with `dotnet.producer.enable.background.poll` false and no explicit `Poll` to "Explicitly deferred" (K-47) |
| F02 | IMDS reachable from every pod, so `azure_imds` uses the node identity (K-49); hypothesis: librdkafka jwt-bearer grant with Entra federation (K-50) |
| F03 | Egress to `login.microsoftonline.com` (K-43); projected token TTL, kubelet refresh and re-read of the token file on each exchange (K-44); refresh timing and retry on failure (K-46); hypothesis: Event Hubs re-authentication at token expiry (K-48) |
| F04 | Token resource mismatch (K-45) |
| H01 | The statistics `disconnects` counter as the reliable disconnect signal, since librdkafka hides idle-classified disconnect logs (K-38) |
| H02 | `client.id` from the pod name to join client statistics to Event Hubs logs (K-51) |

B10 tests the scoped operational recovery subject in ADR-021. Its restart verdict does not establish survival or loss of internal retry state.

Totals after amendment 1: 76 items. Tested or traced with effort: 72 (S 32, M 32, L 8). Out of scope: 4. Guidance for operators is collected in docs/kubernetes.md, written as results arrive. A recommendation backed by a tested or traced item links to that item and its result; a generic Kubernetes or .NET recommendation (catalogue disposition "rule" or "guide") links to its primary source and, for rules, to docs/engineering/dotnet.md. No recommendation links to a result that does not exist.

### Inventory amendment 2 (approved by Hari, 2026-11-03)

Hari approved [the idle-connection investigation](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/334) as an addition to v1 in [the scope decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/334#issuecomment-6596595315), point 2. This amendment registers the question as an observation item. It changes no existing inventory item, verdict or expected outcome.

| ID | Observation question | Authority |
|---|---|---|
| A07 | What closes an idle Kafka connection between our producers and Event Hubs, and why the client is sometimes told and sometimes not? | [Issue #334](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/334), [scope decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/334#issuecomment-6596595315), point 2 |

The investigation's scope, evidence boundaries and authorization follow [the standing-approval decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/334#issuecomment-6596595315). Registration does not choose a capture design, decision rule or verdict. It assigns no size estimate or tested/traced classification to the observation item.

Inventory after amendment 2: 77 items, including one observation item. The earlier totals describe their original inventory and amendment.

---

## 13. Learning ledger

Rule 6 components, genuinely outside current mastery. "Learned" is filled in as built.

| Component | What must be understood | Learned |
|---|---|---|
| Kafka consumer group protocol on Event Hubs | Join, sync, heartbeat, rebalance; eager versus cooperative; static membership; KIP-848 | |
| librdkafka internals | Producer queues and batching, idempotent producer state, partitioners, statistics model | |
| Offset semantics | Store versus commit, auto-commit timing, reset behaviour, commit throttling | |
| Log compaction semantics | Dirty and clean segments, tombstone retention, interaction with partition changes | |
| OAUTHBEARER in librdkafka | Token refresh callback lifecycle, failure propagation, interaction with workload identity | |
| Experiment design | Seeded workloads, repeat counts, distributions, avoiding self-inflicted noise | |

---

## 14. Estimate

All figures are estimates with low confidence.

### Hours to v1

| Work | Hours |
|---|---|
| Inventory items: 26 S at 3 h, 28 M at 8 h, 8 L at 16 h, 4 X at 0.5 h | 432 |
| Inventory amendment 1: 6 S at 3 h, 4 M at 8 h; folded configurations about 24 h; docs/kubernetes.md about 8 h (basis below) | 82 |
| Terraform, persistent and ephemeral layers | 30 |
| `Parchwell.Kafka`, loadgen, enrichment-consumer, verifier | 50 |
| Statistics bridge, KQL queries, workbook | 20 |
| Scenario runner workflow and results pipeline | 25 |
| README, ADRs, diagrams, per-scenario write-ups | 30 |
| Subtotal | 669 |
| Contingency, 15 percent | 100 |
| **Total** | **about 770; range 580 to 830** |

Basis for amendment 1's two unsized lines (estimate, Claude with Hari, 2026-10-12, low confidence): the folded findings add roughly one configuration or hypothesis to each of the 22 existing items in the fold table; 21 of them at about 1 h each to define, run and write up, and A01 at about 3 h for its reframing, giving about 24 h; docs/kubernetes.md has about 12 sections linking existing results, at about 40 minutes each, giving about 8 h.

This is larger than the earlier estimate of 250 to 500 hours. The cause is the inventory: the earlier figure assumed 30 to 40 items; the frozen list has 66, and amendment 1 (2026-10-12) adds 10.

### Azure spend to v1

Planning envelope GBP 800 to 1,200, as in section 8. Recorded actuals replace this as the build proceeds.

ADR-020 removes per-item cost caps; these historical estimates are not limits.

---

### Open items to verify before or during build

1. Whether UK West supports Event Hubs geo-replication (decides whether G01 to G03 are tested or traced).
2. Whether partitions can be added to a compacted event hub (E04).
3. Not supported on our Event Hubs Premium namespace on 2026-10-28: the namespace did not advertise a KIP-848 ConsumerGroupHeartbeat API version usable by librdkafka 2.16.0, so the consumer-protocol subscriber did not join and this unsupported-API path raised no application error; this source-supported inference from pod logs answers [C08](../results/C08/2026-10-28.md).
4. Resource-specific table and column for replication lag; columns of `AZMSRunTimeAuditLogs`.
5. AKS Free tier control plane charge and private endpoint hourly price in UK South.
6. Runner VNet integration: the runner VNet's egress address for AKS authorised IP ranges; spoke address space that does not overlap the runner VNet.
7. Canary subset membership, fixed at v1.

---

### Sources

Captured 2026-10-11. "Updated" is the page's own last-updated date.

| ID | Source | Updated |
|---|---|---|
| S1 | [Apache Kafka client configurations for Azure Event Hubs](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-configurations) | 2026-01-28 |
| S2 | [Apache Kafka troubleshooting guide for Event Hubs](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-troubleshooting-guide) | 2025-06-06 |
| S3 | [Azure Event Hubs quotas and limits](https://learn.microsoft.com/en-us/azure/event-hubs/event-hubs-quotas) | 2026-02-06 |
| S4 | [Azure Event Hubs Premium overview](https://learn.microsoft.com/en-us/azure/event-hubs/event-hubs-premium-overview) | 2025-07-28 |
| S5 | [Dynamically add partitions to an event hub](https://learn.microsoft.com/en-us/azure/event-hubs/dynamically-add-partitions) | 2023-10-16 |
| S6 | [librdkafka v2.16.0 CONFIGURATION.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md), the same document as S25 | tag v2.16.0 (commit c6c9973cf1b25394c58e0cade13a36f386856f77); re-pinned from master on 2026-11-01; the settings, defaults and option values cited to S6 were rechecked against it, as the issue 244 S6 re-pin receipt lists |
| S7 | [librdkafka STATISTICS.md](https://github.com/confluentinc/librdkafka/blob/master/STATISTICS.md) | master, read 2026-10-11 |
| S8 | Azure Retail Prices API, Event Hubs and Virtual Machines, UK South, GBP | read 2026-10-11 |
| S9 | Azure Retail Prices API, Log Analytics, UK South, GBP | read 2026-10-11 |
| S10 | [Azure Event Hubs monitoring data reference](https://learn.microsoft.com/en-us/azure/event-hubs/monitor-event-hubs-reference) | read 2026-10-11 |
| S11 | [Apache Kafka developer guide for Azure Event Hubs](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-developer-guide) | read 2026-10-11 |
| S12 | [Confluent.Kafka on NuGet](https://www.nuget.org/packages/Confluent.Kafka) | 2.16.0 released 2026-10-07 |
| S13 | [Geo-replication in Azure Event Hubs](https://learn.microsoft.com/en-us/azure/event-hubs/geo-replication) | 2026-07-11 |
| S14 | [Log compaction in Azure Event Hubs](https://learn.microsoft.com/en-us/azure/event-hubs/log-compaction) | 2025-05-19 |
| S15 | [What is Azure Event Hubs for Apache Kafka?](https://learn.microsoft.com/en-us/azure/event-hubs/azure-event-hubs-apache-kafka-overview) | read 2026-10-11 |
| S16 | [How to protect private DNS zones and records](https://learn.microsoft.com/en-us/azure/dns/dns-protect-private-zones-recordsets) | read 2026-10-11 |
| S17 | Terraform Registry module API and module READMEs: [virtual network](https://registry.terraform.io/modules/Azure/avm-res-network-virtualnetwork/azurerm), [private DNS zone](https://registry.terraform.io/modules/Azure/avm-res-network-privatednszone/azurerm), [Event Hubs namespace](https://registry.terraform.io/modules/Azure/avm-res-eventhub-namespace/azurerm); [AVM Terraform resource module index](https://azure.github.io/Azure-Verified-Modules/indexes/terraform/tf-resource-modules/) | read 2026-10-11 |
| S18 | [Kafka transactions in Azure Event Hubs](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-transactions) | read 2026-10-13 |
| S19 | Confluent.Kafka v2.16.0 source: `IProducer.Produce` synchronous exceptions, the enqueue-failure callback-handle cleanup in `Producer`, `IProducer.Flush`, `WatermarkOffsets.High`, `IConsumer.Assign` and `IConsumer.Seek` XML documentation, the `ProduceAsync` delivery shim, and the `group.id` check in `Consumer` ([IProducer.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/IProducer.cs), [WatermarkOffsets.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/WatermarkOffsets.cs), [Producer.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/Producer.cs), [IConsumer.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/IConsumer.cs), [Consumer.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/Consumer.cs)) | tag v2.16.0, read 2026-10-14 |
| S20 | Confluent.Kafka v2.16.0 source: `IAdminClient.DeleteRecordsAsync` XML documentation ([IAdminClient.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/IAdminClient.cs)) | tag v2.16.0, read 2026-10-14 |
| S21 | [Toxiproxy README at commit 94adfebb88bb6db251dea8aea4b23513e6aad084](https://github.com/Shopify/toxiproxy/blob/94adfebb88bb6db251dea8aea4b23513e6aad084/README.md) | commit pinned, read 2026-10-14; package version is chosen in the phantom spike |
| S22 | [.NET 6 breaking change: unhandled exceptions from a BackgroundService](https://learn.microsoft.com/en-us/dotnet/core/compatibility/core-libraries/6.0/hosting-exception-handling) | read 2026-10-14 |
| S23 | [.NET 11 breaking change: IHost.RunAsync and IHost.StopAsync throw when a BackgroundService fails](https://learn.microsoft.com/en-us/dotnet/core/compatibility/extensions/11/ihost-runasync-stopasync-throw-backgroundservice-failure) | read 2026-10-14 |
| S24 | [Kubernetes documentation: Jobs](https://kubernetes.io/docs/concepts/workloads/controllers/job/) | read 2026-10-14 |
| S25 | [librdkafka v2.16.0 CONFIGURATION.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md) | tag v2.16.0, read 2026-10-14 |
| S26 | [Azure built-in roles for Storage](https://learn.microsoft.com/en-us/azure/role-based-access-control/built-in-roles/storage) | read 2026-10-14 |
| S27 | [Azure built-in roles for Analytics: Azure Event Hubs Data Receiver](https://learn.microsoft.com/en-us/azure/role-based-access-control/built-in-roles/analytics) | read 2026-10-14 |
| S28 | [librdkafka v2.16.0 request source](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_request.c): `rd_kafka_err_action` and `rd_kafka_handle_Produce_error` timeout actions | tag v2.16.0, read 2026-10-14 |
| S29 | Confluent.Kafka v2.16.0 [PersistenceStatus.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/PersistenceStatus.cs), [DeliveryResult.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/DeliveryResult.cs) and [Producer.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/Producer.cs); librdkafka v2.16.0 [STATISTICS.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md): persistence status, status-field handling and broker request/error counters | tags v2.16.0, read 2026-10-14 |


| ID | Source | Updated |
|---|---|---|
| S30 | [Codex GitHub Action](https://learn.chatgpt.com/docs/github-action) | read 2026-10-13 |
| S31 | [openai/codex-action README at commit a8d8be6](https://github.com/openai/codex-action/blob/a8d8be6ee028bea4525bc722d16f36687b408c81/README.md) | read 2026-10-13 |
| S32 | [Review GitHub pull requests with Codex](https://learn.chatgpt.com/docs/third-party/github) | read 2026-10-13 |
| S33 | [Codex cloud environments](https://learn.chatgpt.com/docs/environments/cloud-environments) and [Codex Cloud (Legacy)](https://learn.chatgpt.com/docs/environments/cloud-environment) | read 2026-10-13 |
| S34 | [Codex pricing](https://chatgpt.com/codex/pricing/) | read 2026-10-13 |
| S35 | [openai/codex#52549, code review refused despite remaining quota](https://github.com/openai/codex/issues/52549) | opened 2026-10-09, read 2026-10-13 |
| S36 | [Claude Code GitHub Actions](https://code.claude.com/docs/en/github-actions) | read 2026-10-13 |
| S37 | [Codex with Azure OpenAI in Microsoft Foundry Models](https://learn.microsoft.com/azure/foundry/openai/how-to/codex) | read 2026-10-13 |
| S38 | [GitHub changelog 2026-06-18: Copilot code review AGENTS.md support](https://github.blog/changelog/2026-06-18-copilot-code-review-agents-md-support-and-ui-improvements/) | 2026-06-18 |
| S39 | [GitHub changelog 2026-07-17: Copilot code review customization](https://github.blog/changelog/2026-07-17-copilot-code-review-customization-and-configurability-improvements/) | 2026-07-17 |
| S40 | [GitHub changelog 2026-08-27: Copilot code review on bot-authored pull requests](https://github.blog/changelog/2026-08-27-copilot-code-review-resolution-reasons-and-expanded-capabilities) | 2026-08-27 |
| S41 | [GitHub changelog 2026-09-01: Copilot code review can approve pull requests](https://github.blog/changelog/2026-09-01-copilot-code-review-can-now-approve-pull-requests/) | 2026-09-01 |
| S42 | [GitHub community discussion #156147, quoting Copilot code review documentation on models](https://github.com/orgs/community/discussions/156147) | reply dated 2025-12-02, read 2026-10-13 |
| S43 | [Requests in GitHub Copilot (legacy premium-request billing)](https://docs.github.com/en/copilot/concepts/billing/copilot-requests) | read 2026-10-13 |
| S44 | [Configure automatic Copilot code review](https://docs.github.com/en/copilot/how-tos/use-copilot-agents/request-a-code-review/configure-automatic-review) | read 2026-10-13 |
| S45 | [Same Vendor Wrote and Reviewed 208,145 PRs. Split Them.](https://www.beri.net/article/ai-to-ai-code-review-same-vendor-reviewer-independence-gap) | read 2026-10-13 |
| S46 | The organization's Copilot settings page (github.com/organizations/collaborationwithothers/settings/copilot): Copilot Business, 1 seat, USD 19 per seat per month. Not public; screenshot shared by Hari | read 2026-10-13 |
| S47 | [Codex Security Review](https://learn.chatgpt.com/docs/security/security-review) | read 2026-10-14 |
| S48 | librdkafka v2.16.0 [INTRODUCTION.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/INTRODUCTION.md), section "Idempotent Producer", subsections "Message timeout considerations" and "Message persistence status", and [src/rdkafka.h](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka.h) (`RD_KAFKA_RESP_ERR__MSG_TIMED_OUT = -192`) | tag v2.16.0, read 2026-11-04 |
| S49 | Azure Storage REST API: [Append Block](https://learn.microsoft.com/rest/api/storageservices/append-block#remarks), remarks: "A maximum of 50,000 appends are permitted for each append blob"; more returns 409 (Conflict) | read 2026-11-15 |
| S50 | Confluent.Kafka v2.16.0, commit 56ef87df3402861f0dc72ef921fcfac702ae1f16: [CommittedOffsets.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/56ef87df3402861f0dc72ef921fcfac702ae1f16/src/Confluent.Kafka/CommittedOffsets.cs), [ConsumerBuilder.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/56ef87df3402861f0dc72ef921fcfac702ae1f16/src/Confluent.Kafka/ConsumerBuilder.cs), [Consumer.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/56ef87df3402861f0dc72ef921fcfac702ae1f16/src/Confluent.Kafka/Consumer.cs), [SafeKafkaHandle.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/56ef87df3402861f0dc72ef921fcfac702ae1f16/src/Confluent.Kafka/Impl/SafeKafkaHandle.cs), [TopicPartitionOffsetError.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/56ef87df3402861f0dc72ef921fcfac702ae1f16/src/Confluent.Kafka/TopicPartitionOffsetError.cs) and [ConsumerGroupMetadata.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/56ef87df3402861f0dc72ef921fcfac702ae1f16/src/Confluent.Kafka/ConsumerGroupMetadata.cs) | tag v2.16.0, read 2026-11-15 |
| S51 | librdkafka v2.16.0, commit c6c9973cf1b25394c58e0cade13a36f386856f77: [rdkafka.h](https://github.com/confluentinc/librdkafka/blob/c6c9973cf1b25394c58e0cade13a36f386856f77/src/rdkafka.h), `rd_kafka_committed`; [rdkafka.c](https://github.com/confluentinc/librdkafka/blob/c6c9973cf1b25394c58e0cade13a36f386856f77/src/rdkafka.c), `rd_kafka_committed`; [rdkafka_cgrp.c](https://github.com/confluentinc/librdkafka/blob/c6c9973cf1b25394c58e0cade13a36f386856f77/src/rdkafka_cgrp.c), offset fetch and commit result paths | tag v2.16.0, read 2026-11-15 |
| S52 | Confluent.Kafka v2.16.0: [IConsumer.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/IConsumer.cs#L669-L689), `Close` XML documentation; [ConsumerBuilder.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/ConsumerBuilder.cs#L195-L208), `SetErrorHandler` XML documentation; [Consumer.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/Consumer.cs#L615-L618), `Dispose` XML documentation; [SafeKafkaHandle.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/Impl/SafeKafkaHandle.cs#L189-L191), consumer handles destroyed with `RD_KAFKA_DESTROY_F_NO_CONSUMER_CLOSE` | tag v2.16.0, read 2026-11-28 |
| S53 | librdkafka v2.16.0 [INTRODUCTION.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/INTRODUCTION.md), sections "Termination" (subsection "High-level KafkaConsumer", effects of not closing) and "Static consumer groups" | tag v2.16.0, read 2026-11-28 |
| S54 | Kubernetes documentation: [Termination of Pods](https://kubernetes.io/docs/concepts/workloads/pods/pod-termination/), kubernetes/website at commit 38552b318453cbf9e282f36262a6f163bb7a8017, `content/en/docs/concepts/workloads/pods/pod-termination.md` lines 22 to 30, 84 and 94 | read 2026-11-28 |
| S55 | [.NET Generic Host](https://learn.microsoft.com/en-us/dotnet/core/extensions/generic-host#host-shutdown), "Host shutdown" | read 2026-11-28 |
| S56 | Confluent.Kafka v2.16.0 [ConsumerBuilder.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/ConsumerBuilder.cs#L440-L462), `SetPartitionsAssignedHandler` XML documentation (eager and cooperative assignment), and [lines 534 to 546](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/ConsumerBuilder.cs#L534-L546), `SetPartitionsRevokedHandler` XML documentation (the `Func` variant under cooperative rebalancing), and [lines 625 to 643](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/ConsumerBuilder.cs#L625-L643), `SetPartitionsLostHandler` XML documentation (the `Func` variant under cooperative rebalancing) | tag v2.16.0, read 2026-12-06 |
| S57 | librdkafka v2.16.0 [INTRODUCTION.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/INTRODUCTION.md), section "Fatal consumer errors" | tag v2.16.0, read 2026-12-06 |
| S58 | Apache Kafka [CommonClientConfigs.java](https://github.com/apache/kafka/blob/57babd98dbd6c80b55d98790ec29f25ff88bc09e/clients/src/main/java/org/apache/kafka/clients/CommonClientConfigs.java#L216-L224), `HEARTBEAT_INTERVAL_MS_DOC` | commit 57babd98dbd6c80b55d98790ec29f25ff88bc09e, read 2026-12-06 |
| S59 | Kubernetes documentation: [Resource Management for Pods and Containers](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/), kubernetes/website at commit 9ae9a382993e4ff3809b32d7882189455fd7ec24, `content/en/docs/concepts/configuration/manage-resources-containers.md` lines 43 to 53 and 749 | read 2026-12-13 |
| S60 | .NET API documentation: [Environment.ProcessorCount](https://learn.microsoft.com/en-us/dotnet/api/system.environment.processorcount), "Remarks" | read 2026-12-13 |
| S61 | Linux kernel documentation: [Control Group v2](https://github.com/torvalds/linux/blob/e1a93c1918306748a44cba93fdb3acc0cbfc2c68/Documentation/admin-guide/cgroup-v2.rst), torvalds/linux at commit e1a93c1918306748a44cba93fdb3acc0cbfc2c68, `cpu.stat` (lines 1143 to 1160), `memory.current` (lines 1328 to 1332), `memory.oom.group` (lines 1481 to 1497) and `memory.events` `oom_kill` (lines 1537 and 1538) | read 2026-12-13 |
| S62 | .NET documentation: [Runtime configuration options for garbage collection](https://learn.microsoft.com/en-us/dotnet/core/runtime-config/garbage-collector), dotnet/docs at commit 34066a7c5304546732da4e3b9214a35d72cd0389, `docs/core/runtime-config/garbage-collector.md` lines 100, 106, 303, 343, 350 and 781 | read 2026-12-13 |
| S63 | Kubernetes documentation: [DNS for Services and Pods](https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/), kubernetes/website at commit 9ae9a382993e4ff3809b32d7882189455fd7ec24, `content/en/docs/concepts/services-networking/dns-pod-service.md` lines 48 to 52 | read 2026-12-13 |
| S64 | AKS documentation: [Troubleshoot DNS resolution failures](https://learn.microsoft.com/en-us/azure/aks/coredns-troubleshoot), "Enable DNS query logging", and [Customize CoreDNS](https://learn.microsoft.com/en-us/azure/aks/coredns-custom) | read 2026-12-13 |
| S65 | CoreDNS [log plugin README](https://github.com/coredns/coredns/blob/v1.12.1/plugin/log/README.md), lines 21, 66 and 88 | tag v1.12.1, read 2026-12-13; the CoreDNS version on our cluster is not checked |
| S66 | Kubernetes documentation: [Kubelet Configuration (v1beta1)](https://kubernetes.io/docs/reference/config-api/kubelet-config.v1beta1/), kubernetes/website at commit 9ae9a382993e4ff3809b32d7882189455fd7ec24, `content/en/docs/reference/config-api/kubelet-config.v1beta1.md` lines 984 to 994, `singleProcessOOMKill` | read 2026-12-13 |
| S67 | Azure troubleshooting documentation: [Increased memory usage reported in Kubernetes 1.25 or later versions in AKS](https://learn.microsoft.com/en-us/troubleshoot/azure/azure-kubernetes/create-upgrade-delete/aks-increased-memory-usage-cgroup-v2), MicrosoftDocs/SupportArticles-docs at commit 023c03f599c73bfcf4c16da482d74b84c8e603fb, `support/azure/azure-kubernetes/create-upgrade-delete/aks-increased-memory-usage-cgroup-v2.md` line 30 | read 2026-12-13 |
| S68 | librdkafka v2.16.0 [STATISTICS.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md), top-level fields `msg_cnt` and `msg_size` (lines 59 and 60) and the `cgrp` fields (lines 203 to 213) | tag v2.16.0, read 2026-12-13 |
| S69 | Kubernetes documentation: [Network Policies](https://kubernetes.io/docs/concepts/services-networking/network-policies/), kubernetes/website at commit 9ae9a382993e4ff3809b32d7882189455fd7ec24, `content/en/docs/concepts/services-networking/network-policies.md` lines 59 to 65, 75 to 77 and 470 to 477 | read 2026-12-13 |
| S70 | AKS documentation: [Azure CNI Powered by Cilium](https://learn.microsoft.com/en-us/azure/aks/azure-cni-powered-by-cilium), "Network policy enforcement with Cilium" and "Limitations" | read 2026-12-13 |
| S71 | .NET API documentation: [AppDomain.UnhandledException](https://learn.microsoft.com/en-us/dotnet/api/system.appdomain.unhandledexception), "Remarks" | read 2026-12-13 |
| S72 | librdkafka v2.16.0: [rdkafka_request.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_request.c), `rd_kafka_handle_OffsetCommit` (throttle time read at lines 1713 and 1714; retry actions), `rd_kafka_OffsetCommitRequest` (versions 0 to 9, line 1819) and `rd_kafka_handle_OffsetFetch` (lines 1212 and 1213); [rdkafka_op.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_op.c#L1022-L1031), `rd_kafka_op_throttle_time`; [rdkafka_cgrp.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_cgrp.c), the `GroupCoordinator` handle (line 550), the commit and the offset fetch sent on it (lines 4705 and 7502) and the heartbeat, join, sync and leave-group responses (lines 3843, 2322, 2045 and 995); [rdkafka_offset.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_offset.c), `rd_kafka_commit_queue`; [STATISTICS.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md), top-level `time` (line 56), broker fields `req` (line 106) and `throttle` (line 115) and "Window stats" | tag v2.16.0, read 2026-12-28 |
| S73 | Confluent.Kafka v2.16.0: [IConsumer.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/IConsumer.cs), XML documentation of `Commit(ConsumeResult)` | version 2.16.0, read 2026-12-28 in the NuGet package's documentation file |
