# Plan: Kubernetes worker batch design documents (k-batch-docs)

Issue: [#912](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912), child of [#911](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911), split entry 1. Plan name: `k-batch-docs`. This is the contract-grade plan for an ordered set of three pull requests under docs/agents/factory.md "Item lifecycle" step 3 ("Split by scope"): `k01-trace-inventory`, `adr022-amendment-3` and `k03-producer-adr`.

Revision 2. Base: `main` at a808d5fdb06533b93767627b0f5cf7da6c8d7db6. Line numbers below are on that commit.

The three pull requests write the design documents the Kubernetes worker batch needs before any harness work: K01's retype to traced with its write-up and the section 12 notes for K01 to K04; ADR-022 amendment 3 for K02, K03-consumer and K04; and a new ADR-024 for K03's producer subject, which K03-producer, K03-heap and K03-gcmode run on, with the ADR-019 and ADR-020 references each needs. They change only prose, pinned literally in section 3. The issue body makes the ADR text and every protocol sequence, failure name, invalid-run condition and verdict rule Hari's to decide; the decisions settle only part of them, so the literal text carries a recommended answer for each open point, each point is listed in section 11, and the plan is not approvable until Hari answers.

## Changes since revision 1

Revision 1 is at commit f029ddfda37aeaa5a14f5420413949b66f662418. Its [plan check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7681229233) reported eight blocking findings. This revision answers each; findings 1 and 4 add open questions, and the fixes to findings 2, 3, 4, 6 and 7 change pinned text, so this revision needs a fresh check.
- Finding 1: question 2 now also names the "tested" sentences of the K02 and K04 notes.
- Finding 2: pull request 3 writes ADR-024's exceptions where the rules live: ADR-019 line 22, ADR-020 lines 24, 25 and 27, and ADR-013 line 19 (3.3.5 to 3.3.9). ADR-019's check 2 is kept: the producer journals its statistics reports, so the broker count can be published. Question 27.
- Finding 3: Amendment 3's K04 fidelity covers the subject's `broker.address.ttl` only; the witness keeps the baseline. Question 26.
- Finding 4: the producer also handles `OutOfMemoryException` from other threads through `AppDomain.UnhandledException`, and ADR-024 states the cases it cannot catch as a consequence (new source S71). Questions 25 and 28.
- Finding 5: section 5 and question 23 name the new Data Sender grant as a widening of the `loadgen` identity's scope.
- Finding 6: section 10 (e) names each rule's inputs. DNS attribution takes pod IPs from the workflow's pod JSON, not from the members, and compares no times across clocks; the `after_warmup` condition compares no journal time with a workflow time.
- Finding 7: ADR-024 cites `infra/cluster/aks.tf` line 30 for Cilium, describes the policy as an egress allow list that excepts the Event Hubs private endpoint and allows DNS by selector, and Amendment 3 cites the worker for the CPU-free wait.
- Finding 8: section 7 records the reads made for the three live facts.
- Non-blocking: the reading list adds the omitted files.

## 1. Goal and authority

Goal: record, before any K02, K03 or K04 harness work, the design that those children will cite: the K01 trace and the published "not tested" parts of K01 to K04 (pull request 1), the consumer oracle changes for K02, K03-consumer and K04 as ADR-022 amendment 3 in the format of amendments 1 and 2 (pull request 2), and the K03 producer subject as a new ADR (pull request 3).

Authorities, in creation order (factory.md "Item lifecycle" step 3, child issues), read in full in this session:

1. #912 body (created and `updated_at` 2026-12-13T21:27:13Z): `Parent items: #911`, `Split entry: 1`, `Predecessor PRs: none`. Lists the five subjects. "The ADR text, every protocol sequence, failure name, invalid-run condition and verdict rule in it are Hari's to decide. The plan lists each point the decisions leave open under "Open questions for Hari" and decides none. The plan may split this entry into more than one pull request." Protected path; Hari merges.
2. #911 body: a request for a proposal; authorizes no branch, code, label, dispatch, expected outcome or verdict.
3. #911 [decision 7680251244](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680251244): batch K02, K03, K04 (point 1); changed limits on the subject only, witness on the baseline (point 4); each plan picks its lower CPU or memory limit from a smoke (point 5); K04 captures DNS with CoreDNS query logging through `coredns-custom` in `kube-system`, for the K04 job only and removed after, and Hari states the workflow identity has cluster admin (point 6). Points 2 and 3 are replaced by authorities 4 and 5.
4. #911 [decision 7680346850](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680346850): K01 retyped T to D, published as a trace citing C03, C04 and C07 and the Kubernetes probe documentation, separating measured numbers from inference, with three parts not tested (K-11, K-12, K-13); the retype and trace go in split entry 1.
5. #911 [decision 7680363449](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680363449): K03's producer half (K-16) is tested in this batch; approves no ADR change, design, plan, spend or dispatch.
6. #911 [decision 7680390461](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680390461): K03 also tests GC mode and the GC heap hard limit.
7. #911 [decision 7680406943](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680406943): four K03 dispatches of two configurations each (point 1); the parts not tested are published as not tested, listed for K02 and K04 (point 2).
8. #911 [decision 7680537128](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680537128): K03-heap and K03-gcmode run on the K03 producer subject at the K03-producer lower limit, order consumer, producer, heap, GC mode (point 1); a dedicated topic in the ephemeral layer (point 2); K03's not-tested list as [proposal revision 2](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680483441)'s narrowing table gives it, with "GC settings on the witness or the load generator" read as GC settings on any member other than the K03 producer subject (point 3); a new ADR for the producer subject and an ADR-020 amendment, ADR-021 unchanged (point 4); the stall is a workflow-applied NetworkPolicy after a warm-up delivery, or a start-blocked run if the smoke shows established connections survive, with egress kept open to Entra, Blob storage and DNS (point 5); approves no ADR text.
9. #911 [decision 7680682399](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680682399): the proposal's split is approved with the changed predecessors; split entry 1 starts now; K03-heap and K03-gcmode design belongs in the new ADR; Hari's `ready-for-agent` label on #911 (event by `haripraghash` at 2026-12-13T21:26:06Z, read from the issue's events in this session) is the item approval for every child that adopts this decision; no standing decision; ADR and blueprint text and protected-path merges stay with Hari; Claude Code implements.
10. #912 [decision 7680688569](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7680688569): links and adopts authorities 3 to 9 for this child.
11. #911 [decision 7680779863](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680779863) (posted 2026-12-13T21:33:12Z, during this session's drafting, and read at the refresh before the first push): Hari's "Gaps to close before starting the first child". Points 1 to 3 and 8 are for this plan: K03-heap, K03-gcmode and K03-heap's managed out-of-memory ending belong in the producer-subject ADR (point 1); the plan states the producer subject's workload identity and the ADR-003 amendment that grants Data Sender on the dedicated topic, the publisher's Blob container and its readers, and the node pool, with the identity choice under "Open questions for Hari" (point 2); the ADR pins the `producer` container's CPU limit above one core and the run records `GCSettings.IsServerGC` at start (point 3); K03-heap records a managed out-of-memory exception without allocating in the handler, by a pre-allocated marker or a reserved exit code (point 8). Points 4 to 7 go to the item plans. Approves no plan, ADR text, identity change, spend or dispatch.
12. #912 [decision 7680782109](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7680782109): links and adopts authority 11 for this child, for points 1 to 3 and 8.

`python3 scripts/decision-log.py --issue 912 --issue 911` exited 0 in this session, before authorities 11 and 12 were posted; the refresh under factory.md "Authority reads" found them and they were read in full. No decision names a workflow run, so none needs a thumbs-up.

Evidence, not authority: [proposal revision 2](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680483441) and [revision 1](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7679997588); authority 8 point 3 adopts revision 2's K03 narrowing list, and authority 9 adopts its "Proposed split"; nothing else in them is adopted. Also read: #911 [decision request 7680487037](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680487037) and [control action 7680496943](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680496943) (no marker line; not authority). The format example is [#799's plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/527bf169f859b7f01b7abe1f7c1aeb7f42ec55d3/items/799/plan-adr022-amendment-2.md), which produced Amendment 2; the C15 trace (docs/traces/C15.md) is the format example for the K01 write-up.

There is no parent plan: #911 holds a proposal.

Approval route. No standing decision is adopted (authority 9 point 4), so the plan is approved only by Hari's `## Approval` naming this revision and its commit, or by the control session under docs/agents/factory-control.md "Plan approval". Section 11 is not `None`, so the plan needs Hari's answers first. Every pull request changes `/docs/` (`.github/CODEOWNERS` line 5), so Hari merges each.

Why three pull requests. Each is one coherent piece with its own files and requirements, reviewable and green on its own (factory.md "Split by scope"): pull request 1 records only what the decisions already settle (no ADR); pull request 2 changes ADR-022, the consumer oracle; pull request 3 adds a new ADR for a new subject. They are ordered because pull requests 2 and 3 each append sources to the blueprint's sources table and an approval record to its status header, and pull request 3's ADR-020 edit extends the text pull request 2 adds. Amendment 3 names no ADR-024, so pull request 2 needs no forward reference.

Downstream prerequisites (factory.md "Outcome responsibility"). None blocks these pull requests, which change prose and run nothing. Each later prerequisite is named in the text the pull requests add, or in section 12, with its responsible step.

## 2. Scope

Each pull request starts from `main` after its predecessor has merged. Its edits are pinned by anchor text, not line numbers, so they apply on that later `main`.

Pull request 1, `k01-trace-inventory`, predecessor none. Files it may change:
- `docs/blueprint.md`: the "Inventory frozen" line (line 4), the K01 row (line 725), and four notes inserted after the K05 note (after line 736).
- `docs/traces/K01.md`: new file.

Pull request 2, `adr022-amendment-3`, predecessor pull request 1 merged. Files it may change:
- `docs/adr/ADR-022.md`: the decision line (line 16) and the end of the file (after line 146).
- `docs/adr/ADR-019.md`: the three item lists (lines 22, 24 and 36).
- `docs/adr/ADR-020.md`: line 20.
- `docs/blueprint.md`: one approval record after the amendment 2 record (after line 18), and sources S59 to S65 after the last sources row (after line 907).

Pull request 3, `k03-producer-adr`, predecessor pull request 2 merged. Files it may change:
- `docs/adr/ADR-024.md`: new file.
- `docs/adr/ADR-003.md`: line 13 (the `loadgen` Data Sender grant).
- `docs/adr/ADR-013.md`: line 19.
- `docs/adr/ADR-019.md`: lines 22, 24 and 36.
- `docs/adr/ADR-020.md`: lines 19, 20, 24, 25 and 27.
- `docs/blueprint.md`: the ADR index in section 4 (after line 269), one approval record after pull request 2's, and sources S66 to S70 after the last sources row.

Must not change, in every pull request: any other line of those files; every other file under `docs/`, including `docs/adr/ADR-003.md` and `docs/adr/ADR-013.md` in pull requests 1 and 2, `docs/adr/ADR-012.md`, `docs/adr/ADR-017.md`, `docs/adr/ADR-021.md` and `docs/research/`; `README.md` (K01's row stays "Unpublished." until a verdict pull request publishes a result, as C15's did); `AGENTS.md`, `CLAUDE.md`; `src/`, `tests/`, `scenarios/`, `results/`, `infra/`, `charts/`, `scripts/`, `.github/`, `items/`. No inventory row other than K01's changes, and the totals lines stay as they are: a T to D retype keeps an item in "Tested or traced with effort".

Protected: `/docs/` is in `.github/CODEOWNERS` line 5, so Hari merges every pull request (AGENTS.md GOVERNANCE "Merge rule").

## 3. External contracts

The published text is pinned literally. "Replace" means replace the exact anchor text, which must occur the stated number of times in the file at the pull request's base. "Insert after the line starting X" means: X starts exactly one line; insert the block's lines directly after that line. "Append" means the file ends with one newline; add the block, preceded by one empty line for prose and by nothing for a table row, and end the file with one newline. "New file" means create it with the block's bytes and one final newline. Every block keeps its exact bytes; the fences are not part of it. A block whose first line is empty inserts that empty line.

### 3.1 Pull request 1, `k01-trace-inventory`

#### 3.1.1 Inventory frozen line (`docs/blueprint.md`)

Replace, once:

```
), and C17 to D, C15 to D, C13 to X and K05 to X ([#906](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/906)).
```

with:

```
), C17 to D, C15 to D, C13 to X and K05 to X ([#906](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/906)), and K01 to D ([#911 decision 7680346850](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680346850), adopted on [#912](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912)).
```

#### 3.1.2 K01 row (`docs/blueprint.md`)

Replace, once:

```
| K-11, K-12, K-13 | T | M |
```

with:

```
| K-11, K-12, K-13 | D: traced from the C03, C04 and C07 results and the Kubernetes probe documentation, because our members run as Jobs that are never restarted ([#911 decision 7680346850](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680346850); [write-up](traces/K01.md)) | M |
```

#### 3.1.3 K01 to K04 notes (`docs/blueprint.md`)

Insert after the line starting:

```
**K05 note** (
```

this block:

```

**K01 note** ([#911 decision 7680346850](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680346850), adopted on #912 by [decision 7680688569](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7680688569)). K01 is traced, not tested. Not tested: a self-sustaining restart cycle (K-11), because our member Jobs never restart (ADR-017) and the C04 run does not show that a low session timeout alone causes a self-sustaining loop; the startup-probe claim that the first token fetch and group join happen only once `Consume` runs (K-12); and the claim that readiness and `minReadySeconds` pace rollouts (K-13), because our members are Jobs, not Deployments. [The K01 write-up](traces/K01.md) sets the C03, C04 and C07 results against the probe defaults.

**K02 note** ([#911 decision 7680406943](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680406943), point 2, adopted on #912 by [decision 7680688569](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7680688569)). K02 tests CPU throttling, rebalances, consumer errors and heartbeat-related statistics at two CPU limits on the subject member, under a CPU-bound processing load, and records `Environment.ProcessorCount` and the thread pool sizes. Not tested: every other CPU limit, because a dispatch runs two configurations; and production-shaped CPU load, because the load is synthetic.

**K03 note** ([#911 decisions 7680363449](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680363449), [7680390461](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680390461), [7680406943](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680406943) and [7680537128](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680537128), adopted on #912 by [decision 7680688569](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7680688569)). K03 runs four dispatches of two configurations each: the consumer's memory limit; the producer's memory limit while its delivery to Event Hubs is stalled; and, on the producer at that dispatch's lower limit, the GC heap hard limit percent, and workstation against server GC. Not tested: memory limits other than the two in each dispatch; the absolute `DOTNET_GCHeapHardLimit` form, only the percent form; server GC with DATAS off; GC settings on any member other than the K03 producer subject; consumer prefetch settings other than the baseline; producer payload sizes and rates other than the one each plan sets; a stall caused by broker throttling instead of an egress block; and which thread's allocation caused an OOM kill.

**K04 note** ([#911 decision 7680406943](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680406943), point 2, adopted on #912 by [decision 7680688569](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7680688569)). K04 tests how many DNS queries one resolution of the Event Hubs name costs under `ndots:5`, and the queries per reconnect at `broker.address.ttl` 1000 and 0. Not tested: a reduced `ndots` or a trailing-dot name, because each would be a third configuration; and an address change behind the Event Hubs name during a run.
```

#### 3.1.4 K01 write-up (`docs/traces/K01.md`)

New file, with this content:

```
# K01: probe design for Kafka workers

Kubernetes probes can restart a container that stops making progress, hold other probes back until a startup probe passes, and keep a pod out of rotation until it is ready. This repository does not test probes on its Kafka workers, because its members run as Jobs that Kubernetes never restarts and the gaps in progress a probe would see are already measured. The main finding is that two of those measured gaps, a member waiting 33.336 to 47.791 s for partitions and a member blocked in processing for 60.55 to 62.99 s before losing its partitions, are longer than the 20 s in which a liveness probe at its default settings can fail three times in a row.

Sources were read on 2026-12-13. Line numbers refer to the linked commit. "Inference" marks a statement that no cited source makes.

## Claim

The [research catalogue](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/a808d5fdb06533b93767627b0f5cf7da6c8d7db6/docs/research/kubernetes-kafka-clients.md) states three claims that K01 covers (lines 36 to 38):

- K-11: "A liveness probe tied to processing progress or lag restarts consumers during long processing or rebalances".
- K-12: "A startup probe holds liveness back; first token fetch and group join happen only once `Consume` runs".
- K-13: "Readiness and `minReadySeconds` pace rollouts even without Service traffic; ready before assignment lets old pods go too fast".

The Kubernetes page [Liveness, Readiness, and Startup Probes](https://github.com/kubernetes/website/blob/9ae9a382993e4ff3809b32d7882189455fd7ec24/content/en/docs/concepts/workloads/pods/probes.md) says:

- "If a startup probe is configured, Kubernetes does not execute liveness or readiness probes until the startup probe succeeds" (lines 33 and 34).
- "If a container fails its liveness probe more times than the configured tolerance, the kubelet restarts that container" (lines 49 and 50).
- On a failed liveness or startup probe "the kubelet kills the container, and the container is subjected to its restart policy"; on a failed readiness probe "the kubelet marks the container as not ready, and the Pod stops receiving traffic from matching Services" (lines 195 to 199).
- "If you'd like your container to be killed and restarted if a probe fails, then specify a liveness probe, and specify a `restartPolicy` of `Always` or `OnFailure`" (lines 117 to 119).
- The defaults are `periodSeconds` 10 (line 252), `timeoutSeconds` 1 (line 255) and `failureThreshold` 3 (line 261).

## What our members are

- Each consumer member is a Kubernetes Job with `backoffLimit: 0` and a pod with `restartPolicy: Never`, and no liveness, readiness or startup probe ([_consumer.tpl](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/a808d5fdb06533b93767627b0f5cf7da6c8d7db6/charts/parchwell/templates/_consumer.tpl) lines 33 and 45; no probe field in the chart's templates). [ADR-017](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/a808d5fdb06533b93767627b0f5cf7da6c8d7db6/docs/adr/ADR-017.md) sets both values for every Job and rejects Deployments for runs that complete (lines 8 and 15).
- With `restartPolicy` `Never` Kubernetes "Does not automatically restart the terminated container" ([Pod Lifecycle](https://github.com/kubernetes/website/blob/9ae9a382993e4ff3809b32d7882189455fd7ec24/content/en/docs/concepts/workloads/pods/pod-lifecycle.md), line 410). A Job's `.spec.backoffLimit` is "the number of retries before considering a Job as failed" ([Jobs](https://github.com/kubernetes/website/blob/9ae9a382993e4ff3809b32d7882189455fd7ec24/content/en/docs/concepts/workloads/controllers/job.md), lines 509 and 510). Inference: a liveness kill of one of our members would end its Job once, with no restart.

## Measured gaps in progress

These are published results of this repository on Event Hubs Premium, with synthetic load:

- [C04](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/a808d5fdb06533b93767627b0f5cf7da6c8d7db6/results/C04/2026-12-06.md): each restarted subject instance was assigned partitions 33.336 to 47.791 s after it registered (line 11).
- [C03](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/a808d5fdb06533b93767627b0f5cf7da6c8d7db6/results/C03/2026-11-19.md): a consumer that processed one message for 90000 ms without calling `Consume` lost its partitions; the other member took the slow message's partition 60.55 to 62.99 s after the slow message started (line 3).
- [C07](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/a808d5fdb06533b93767627b0f5cf7da6c8d7db6/results/C07/2026-12-09.md): the member that stayed paused processing for at most 516 ms around a leave under `range,roundrobin` and at most 797 ms around a join under `cooperative-sticky` (line 11).

Set against the probe defaults (inference): the third failure in a row of a probe checked every 10 s comes at least 20 s after the first failure. A liveness probe that failed whenever a member had no partitions, or had not finished a message, would therefore reach its failure threshold during the C04 wait and the C03 block. It would not during the C07 pauses, which are shorter than one 10 s period. None of these runs had a probe; the comparison is arithmetic on the published numbers.

## Why it is traced, not tested

The reason in [docs/blueprint.md](../blueprint.md) section 12 follows [#911 decision 7680346850](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680346850), adopted on [#912](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912) by [decision 7680688569](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7680688569). That decision lists three parts as not tested:

- A self-sustaining restart cycle (K-11). C04 states that its run "does not show that a low session timeout alone causes a self-sustaining loop" (line 15), and our member Jobs never restart (ADR-017).
- The startup-probe claim (K-12) that the first token fetch and group join happen only once `Consume` runs.
- The readiness claim (K-13) that readiness and `minReadySeconds` pace rollouts, because our members are Jobs, not Deployments. `minReadySeconds` is a Deployment field: "the minimum number of seconds for which a newly created Pod should be ready without any of its containers crashing, for it to be considered available" ([Deployments](https://github.com/kubernetes/website/blob/9ae9a382993e4ff3809b32d7882189455fd7ec24/content/en/docs/concepts/workloads/controllers/deployment.md), lines 1336 and 1337).

## Trace

- Design: [ADR-017](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/a808d5fdb06533b93767627b0f5cf7da6c8d7db6/docs/adr/ADR-017.md) runs every worker as a Job that is not retried (lines 8 and 15). No design document defines a probe.
- .NET code: no worker exposes a health endpoint. `git grep -n -i -E "healthcheck|MapHealth|AddHealthChecks"` over `src/` at the linked commit finds nothing.
- Terraform: none. Probes are pod settings, not infrastructure.
- Security: none. The item changes no identity, network or credential setting.
- Symptom: inference from the claim and the measured gaps: a Deployment whose liveness probe fails while a consumer waits for partitions or processes one long message has its container restarted. Each restart makes the consumer leave and rejoin its group, which C04 showed causes a rebalance the other member sees (line 11). That this becomes a cycle is not shown.
- Detection: a container restart count that rises with group rebalances, and rebalances that follow container restarts. Inference: the consumer's own rebalance callbacks show the rejoin, as C04's partition events did.
- Runbook: inference from the measured gaps: a liveness probe on a Kafka consumer should not fail for a wait shorter than the longest expected wait for partitions or the longest processing time, which on Event Hubs Premium was over 33 s and 60 s in these runs. If a process can crash on its own when it becomes unhealthy, "you do not necessarily need a liveness probe" (probes page, lines 112 to 115).
```

### 3.2 Pull request 2, `adr022-amendment-3`

#### 3.2.1 ADR-022 decision line (`docs/adr/ADR-022.md`)

Replace, once:

```
; and for repeats of C02, C07 and C14 as "Amendment 2: C02, C07 and C14" below sets.
```

with:

```
; for repeats of C02, C07 and C14 as "Amendment 2: C02, C07 and C14" below sets; and for repeats of K02, K03-consumer and K04 as "Amendment 3: K02, K03-consumer and K04" below sets.
```

#### 3.2.2 ADR-022 amendment 3 (`docs/adr/ADR-022.md`)

Append, after one empty line:

```
**Amendment 3: K02, K03-consumer and K04.** Under [#911 decisions 7680251244](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680251244), [7680406943](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680406943) and [7680537128](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680537128), adopted on #912 by [decision 7680688569](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7680688569), and the #912 decisions that approve the k-batch-docs plan. For repeats of K02, of K03's consumer dispatch (K03-consumer) and of K04, the decision above and "Amendment 1: C18, C06 and C04" apply with the changes below; where they differ, these bullets win for those items. "Amendment 2: C02, C07 and C14" does not apply to them. C03, C10, C01, C18, C06, C04, C02, C07 and C14 are unchanged. K03's producer, heap and GC mode dispatches run on K03's producer subject, not under this ADR.

*Context.* K02 asks whether a consumer whose CPU demand exceeds its CPU limit misses heartbeats and loses its partitions with no error, and whether `Environment.ProcessorCount` follows the limit. K03-consumer asks whether a consumer with a backlog and slow processing is killed for memory before any client error, and how much of its memory is outside the GC heap. K04 asks how many DNS queries one resolution of the Event Hubs name costs under `ndots:5`, and whether a reconnect resolves the name again, with `broker.address.ttl` at 1000 and at 0. The decision, its amendments and the worker that implements them rule out four things these need: every member has the chart's fixed CPU and memory limits; processing is a wait that uses no CPU (`ConsumerProcessingWorker.cs`, `Task.Delay`); a member that ends without its completion receipt makes its repeat invalid, so a subject the kernel kills for memory has no valid repeat; and no evidence records DNS queries.

Kubernetes enforces a `cpu` limit by CPU throttling, and a `memory` limit with out of memory (OOM) kills that "only happen when the kernel detects memory pressure"; the `OOMKilled` reason "shows that the container tried to use more memory than its limit" (Fact: S59). On Linux, `Environment.ProcessorCount` returns the minimum of the logical processors, the affinity count and, with "a CPU utilization limit, the CPU utilization limit rounded up to the next whole number", fixed at runtime startup (Fact: S60); that a Kubernetes CPU limit is such a limit is inference. The cgroup v2 file `cpu.stat` reports `nr_periods`, `nr_throttled` and `throttled_usec`, `memory.current` reports the memory the cgroup uses, and `memory.events` counts `oom_kill` (Fact: S61). In a container with a memory limit and no setting, the GC heap hard limit is the larger of 20 MB and 75% of the container limit (Fact: S62). The consumer's `queued.max.messages.kbytes` defaults to 65536 and "applies to the single consumer queue, regardless of the number of partitions" (Fact: S6). Kubernetes gives a pod `options ndots:5` in its `resolv.conf` (Fact: S63), and AKS documents DNS query logging through a `coredns-custom` ConfigMap in `kube-system` with the `log` plugin, followed by a rolling restart of the `coredns` deployment (Fact: S64). The `log` plugin writes the client's IP address in each entry of its default format (Fact: S65). `broker.address.ttl`, range 0 to 86400000, default 1000, sets "How long to cache the broker address resolving results (milliseconds)" (Fact: S6). No source read states when librdkafka resolves a broker name again on reconnect, and no primary source links CPU throttling to librdkafka heartbeats ([research catalogue](../research/kubernetes-kafka-clients.md), "Not found in a primary source").

*Options considered.*
1. Each item plan adds its own checks under ADR-019's closed list, with no change here. An item plan can only add checks; it cannot change the members' resources, the processing or the end conditions above.
2. Apply the changed limit to every member. A lost partition could then not be attributed to the subject.
3. A per-configuration limit on the subject only, CPU-bound processing on the subject, an OOM ending recorded as evidence, and DNS evidence from CoreDNS query logs that the workflow collects.

*Decision.* Option 3.
- Subject resources. In K02 a configuration names the subject's CPU limit, and in K03-consumer its memory limit. The workflow renders the subject's pod with that limit; the witness keeps the chart's resources ([#911 decision 7680251244](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680251244), point 4). Each item plan chooses its lower limit from a smoke (same decision, point 5). Each member's registration marker records the CPU and memory limits it reads from its own cgroup at start.
- CPU-bound processing. In K02 the subject spends each message's processing time computing on the CPU, for the profile's processing delay, instead of waiting. The witness keeps the wait.
- Resource rows. In K02 and K03-consumer each member appends a resource row at the interval its item plan fixes, with its instance ID, row sequence number and time. In K02 the row holds `nr_periods`, `nr_throttled` and `throttled_usec` from its cgroup's `cpu.stat`. In K03-consumer it holds its cgroup's `memory.current` and the GC's heap size. In K02 the registration marker also records `Environment.ProcessorCount` and the thread pool's minimum and maximum worker threads. In K03-consumer it also records whether server GC is on and the GC's total available memory. Resource rows decide no validity on their own; each item plan's decision rules say how they are judged.
- Load. K03-consumer's item plan sets the load and processing delay that build a backlog on the subject's partitions.
- OOM ending. In K03-consumer, a subject whose container the workflow's pod evidence shows terminated with reason `OOMKilled` ends with an OOM ending. It has no completion receipt; its rows up to the kill are evidence, and the pod evidence stands where ADR-020 reads a completion receipt for worker success. The witness takes over its partitions as after C01's kill. The workflow confirms the subject's process has terminated before the verifier reads group offsets, as "Stop and observation boundary" sets.
- DNS evidence. In K04 the workflow turns on CoreDNS query logging before the first member of the job starts: it applies a `coredns-custom` ConfigMap in `kube-system` whose override holds `log`, restarts the `coredns` deployment and confirms the restart has completed. It collects every CoreDNS pod's log for the job, and once the job ends, whether it passed or failed, it deletes the ConfigMap and restarts the `coredns` deployment again ([#911 decision 7680251244](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680251244), point 6). The workflow collects each member's pod IP address from its pod JSON. The verifier counts a query for a member when the query's client address in the CoreDNS log is that member's pod IP; it compares no CoreDNS log time with a member's own times.
- Reconnects. K04 counts a reconnect when a member's librdkafka statistics show the `disconnects` counter of a broker rising. K04's item plan names what causes each reconnect. A cause that needs a signal, a process launch or another workflow action not in ADR-020 needs a further amendment.
- Configuration fidelity. In K02 and K03-consumer the subject's limits must match the configuration's and the chart's, and the witness's the chart's. In K04 the subject's effective settings include `broker.address.ttl`, which must match the configuration's; the witness keeps the baseline 1000. Otherwise Amendment 1's "Configuration fidelity" applies.
- Invalid run. These conditions add to Amendment 1's conditions for these items, except that in K03-consumer the OOM ending replaces "with neither configured, a subject instance ... ended without its completion receipt" for a subject that ended with it:
  - a member's limits recorded at start do not match "Configuration fidelity";
  - in K03-consumer, the subject ended without its completion receipt and its pod evidence does not show reason `OOMKilled`; or the witness's pod evidence shows `OOMKilled`;
  - any member's pod evidence shows the pod was evicted from its node;
  - in K04, the workflow did not confirm that query logging was on before the first member started, a CoreDNS pod's log for the job is missing, a member's pod JSON has no pod IP address, or two members of the job held the same pod IP address.

*Consequences.*
- K02's heartbeat hypothesis has no documented expectation: no primary source links CPU throttling to librdkafka heartbeats. The result reports what happened at two limits, under a synthetic CPU-bound load.
- That `Environment.ProcessorCount` reads the Kubernetes CPU limit is inference from S60; K02 records it.
- An OOM ending shows that the kernel killed the subject's container, not which allocation caused it. The memory outside the GC heap is the difference between `memory.current` and the GC's heap size, as the item plan defines it (inference about the method).
- While query logging is on, every pod's DNS queries are logged and CoreDNS restarts twice per K04 job. Only one ephemeral environment exists at a time (AGENTS.md hard safety rule 5), so no other scenario run shares the cluster then. The effect of logging on resolution time is not measured.
- The workflow identity's Kubernetes permission in `kube-system` rests on Hari's statement ([#911 decision 7680251244](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680251244), point 6); no grant is in this repository. The K04 plan reads it from a run record before it relies on it.
- Whether the rehearsal runner can apply CPU or memory limits, or has CoreDNS, is not checked. Each item plan states how its rehearsal covers these paths.
- The worker, verifier, chart, workflow and scenario changes land in the #911 children. This amendment records the design before them; it does not claim they work.
```

#### 3.2.3 ADR-019 item lists (`docs/adr/ADR-019.md`)

Replace, each of its three occurrences:

```
C03, C10, C01, C18, C06, C04, C02, C07 and C14
```

with:

```
C03, C10, C01, C18, C06, C04, C02, C07, C14, K02, K03-consumer and K04
```

#### 3.2.4 ADR-020 workflow steps (`docs/adr/ADR-020.md`)

Replace, once:

```
(ADR-022 Amendment 1, "Pause").
```

with:

```
(ADR-022 Amendment 1, "Pause"), and, for K04 only, the CoreDNS query logging of ADR-022 Amendment 3, "DNS evidence": applying and deleting the `coredns-custom` ConfigMap in `kube-system`, restarting the `coredns` deployment and collecting its pod logs.
```

#### 3.2.5 Approval record (`docs/blueprint.md`)

Insert after the line starting:

```
ADR-022's amendment 2 for C02, C07 and C14,
```

this block:

```

ADR-022's amendment 3 for K02, K03-consumer and K04, the ADR-019 and ADR-020 references to it, and sources S59 to S65 follow the #911 decisions [7680251244](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680251244), [7680406943](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680406943) and [7680537128](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680537128), adopted on #912 by [decision 7680688569](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7680688569), and the #912 decisions that approve the k-batch-docs plan. Hari's merge of its pull request records approval of them.
```

#### 3.2.6 Sources S59 to S65 (`docs/blueprint.md`)

Append these rows after the last row of the sources table, the last lines of the file:

```
| S59 | Kubernetes documentation: [Resource Management for Pods and Containers](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/), kubernetes/website at commit 9ae9a382993e4ff3809b32d7882189455fd7ec24, `content/en/docs/concepts/configuration/manage-resources-containers.md` lines 43 to 53 and 749 | read 2026-12-13 |
| S60 | .NET API documentation: [Environment.ProcessorCount](https://learn.microsoft.com/en-us/dotnet/api/system.environment.processorcount), "Remarks" | read 2026-12-13 |
| S61 | Linux kernel documentation: [Control Group v2](https://github.com/torvalds/linux/blob/e1a93c1918306748a44cba93fdb3acc0cbfc2c68/Documentation/admin-guide/cgroup-v2.rst), torvalds/linux at commit e1a93c1918306748a44cba93fdb3acc0cbfc2c68, `cpu.stat` (lines 1143 to 1160), `memory.current` (lines 1328 to 1332), `memory.oom.group` (lines 1481 to 1497) and `memory.events` `oom_kill` (lines 1537 and 1538) | read 2026-12-13 |
| S62 | .NET documentation: [Runtime configuration options for garbage collection](https://learn.microsoft.com/en-us/dotnet/core/runtime-config/garbage-collector), dotnet/docs at commit 34066a7c5304546732da4e3b9214a35d72cd0389, `docs/core/runtime-config/garbage-collector.md` lines 100, 106, 303, 343, 350 and 781 | read 2026-12-13 |
| S63 | Kubernetes documentation: [DNS for Services and Pods](https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/), kubernetes/website at commit 9ae9a382993e4ff3809b32d7882189455fd7ec24, `content/en/docs/concepts/services-networking/dns-pod-service.md` lines 48 to 52 | read 2026-12-13 |
| S64 | AKS documentation: [Troubleshoot DNS resolution failures](https://learn.microsoft.com/en-us/azure/aks/coredns-troubleshoot), "Enable DNS query logging", and [Customize CoreDNS](https://learn.microsoft.com/en-us/azure/aks/coredns-custom) | read 2026-12-13 |
| S65 | CoreDNS [log plugin README](https://github.com/coredns/coredns/blob/v1.12.1/plugin/log/README.md), lines 21, 66 and 88 | tag v1.12.1, read 2026-12-13; the CoreDNS version on our cluster is not checked |
```

### 3.3 Pull request 3, `k03-producer-adr`

#### 3.3.1 ADR-024 (`docs/adr/ADR-024.md`)

New file, with this content:

```
# ADR-024: K03's producer, heap and GC mode dispatches run a producer subject in its own container, beside a publisher container that keeps its journal

Source IDs, failure modes (`FM-` IDs), inventory IDs and section numbers in this file refer to [docs/blueprint.md](../blueprint.md).

**Context.** Three of K03's four dispatches ask about a producer. K03-producer asks whether a producer whose delivery to Event Hubs is stalled is killed for memory before `Produce` raises `Local_QueueFull` (catalogue row K-16). K03-heap and K03-gcmode ask, at K03-producer's lower memory limit, whether a lower GC heap hard limit percent, or server GC against workstation GC, changes that outcome (K-18, K-19). They run on the producer subject, in that order after K03-producer ([#911 decision 7680537128](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680537128), point 1). The load generator cannot be that producer: it keeps its ledger in a local file until the end of the run (ADR-012), so a load generator killed for memory loses its evidence. ADR-021's B10 parent and child keep evidence after the child's death, but only for B10, and both run in one container.

The kubelet's `singleProcessOOMKill`, "if true, will prevent the `memory.oom.group` flag from being set for container cgroups in cgroups v2", and on cgroup v2 Linux its default is false (Fact: S66); that the kubelet then sets the flag is inference. With the flag set, the kernel kills all tasks of the cgroup "together or not at all" (Fact: S61). AKS made cgroup v2 the default from Kubernetes 1.25 (Fact: S67). B10's parent reads the cgroup v2 file `memory.events.local` and fails eligibility without it (ADR-021 rule 9), and four repeats of B10's run 43689822806 on the `loadgen` pool, on 2026-11-15, were eligible ([B10 result](../../results/B10/2026-11-15.md)); that the `loadgen` pool runs cgroup v2 is inference from those two facts. The producer queue holds at most `queue.buffering.max.kbytes`, default 1048576, of messages, and `message.timeout.ms`, default 300000, "limits the time a produced message waits for successful delivery" (Fact: S6); librdkafka's statistics report the current number and total size of messages in the producer queues (`msg_cnt`, `msg_size`; Fact: S68). Whether a change of NetworkPolicy affects an existing connection is "implementation defined" (Fact: S69). On AKS with Azure CNI Powered by Cilium, Cilium enforces network policies, and a NetworkPolicy `ipBlock` cannot select pod or node IP addresses (Fact: S70). This repository's cluster uses Cilium for its data plane and network policy (`infra/cluster/aks.tf` line 30). `DOTNET_GCHeapHardLimitPercent` sets the heap hard limit as a percent, 75% by default in a container with a memory limit, and `DOTNET_gcServer` selects workstation (0) or server (1) GC (Fact: S62). DATAS is enabled by default from .NET 9 (Fact: S62).

**Options considered.**
1. Amend ADR-021 to widen B10's parent and child to K03. Parent and child share one container, so a group OOM kill takes the parent with the child (inference from S61 and S66).
2. Run the load generator with a lower memory limit. Its ledger is lost when it is killed.
3. Run a producer subject in its own container, with a publisher container in the same pod that publishes the producer's journal after the producer ends, and stall delivery with a workflow-applied NetworkPolicy.

**Decision.** Option 3, under [#911 decisions 7680363449](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680363449), [7680390461](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680390461), [7680406943](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680406943) and [7680537128](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680537128), adopted on #912 by [decision 7680688569](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7680688569), [#911 decision 7680779863](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680779863), adopted on #912 by [decision 7680782109](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7680782109), and the #912 decisions that approve the k-batch-docs plan. ADR-021 is unchanged.
- Scope. These bullets apply to repeats of K03-producer, K03-heap and K03-gcmode, the producer-subject dispatches, only. No load generator, start line or consumer member runs in them, so ADR-012's ledger and ADR-013's and ADR-022's classes do not apply. The verifier judges each repeat from the evidence below. Every other scenario keeps ADR-012, ADR-013, ADR-021 and ADR-022 unchanged.
- Pod. Each repeat runs one Job, with `backoffLimit: 0` and `restartPolicy: Never` (ADR-017), whose pod has two containers, `producer` and `publisher`, a shared `emptyDir` volume and `shareProcessNamespace: true`. The `producer` container has the configuration's memory limit and a CPU limit of 2 cores, above one core so that server GC is available (catalogue row K-19). The `publisher` container has fixed CPU and memory limits from the chart that every configuration shares. The pod runs on the `loadgen` node pool, under the `loadgen` workload identity, so both containers run as `loadgen`.
- Topic and roles. The producer sends only to a dedicated topic that the ephemeral layer creates for these dispatches, so no message of these dispatches reaches `document-events` (decision 7680537128, point 2). ADR-003 gives `loadgen` Azure Event Hubs Data Sender on that topic. The publisher writes to the `ledger` container under the repeat's prefix, with the Storage Blob Data Contributor role that `loadgen` holds there (ADR-012); the verifier's and the workflow's existing Storage Blob Data Reader roles on `ledger` let them read it. No other role changes.
- Producer. The producer subject is a .NET worker of this repository. It runs the baseline producer settings and those the configuration names, and the configuration's GC environment variables: in K03-heap `DOTNET_GCHeapHardLimitPercent`, in K03-gcmode `DOTNET_gcServer`. In K03-heap and K03-gcmode the memory limit is K03-producer's lower limit. It produces a synthetic payload of the size its item plan fixes, at the rate the plan fixes, to round-robin partitions, and keeps calling `Produce` on schedule whatever earlier calls returned, until the window ends.
- Journal. The producer journals on the shared volume under ADR-021 protocol rule 3's discipline: the producing thread appends `prepared` before each `Produce` call, `accepted` after it returns and `synchronous_rejection` with the error code when it throws; delivery callbacks only enqueue to a bounded in-memory queue, and one writer thread appends their `terminal` records with the error code; after each record the producer calls `FileStream.Flush()` before the next record or action. Its first record is a registration record: its pod name, instance ID, effective producer settings, the memory limit it reads from its own cgroup, whether server GC is on, the GC's total available memory and the GC environment variables it read. At the interval its item plan fixes, it appends a memory record: its cgroup's `memory.current`, the GC's heap size, and `msg_cnt` and `msg_size` from its latest statistics report. It also journals each statistics report, within the journal's size limits, as the captured evidence of ADR-019's check 2. At start it prepares the bytes of a `managed_out_of_memory` record and registers a handler for `AppDomain.UnhandledException`. When `OutOfMemoryException` reaches its producing loop, or reaches that handler from any other thread, it writes those prepared bytes through the journal stream it already holds, allocating nothing, and exits with exit code 70. At the end of the window it appends a `window_end` record, disposes its producer without flushing, appends a `producer_end` record and exits 0.
- Publisher. The publisher writes a registration marker to Blob storage, then reads its own cgroup's `memory.events` `oom_kill` count. It finds the producer's process through the pod's shared process namespace by the producer's fixed executable name, and waits for it to end. It then reads its `oom_kill` count again, reads the journal from the shared volume within fixed size limits, hashes it, publishes it and its manifest create-only to Blob storage, and writes its completion receipt as its last action. It starts no process, sends no signal, holds no channel to the producer, and uses no Kubernetes API (ADR-020).
- Stall. Each configuration's scenario names a stall mode. The policy is a NetworkPolicy that selects only this repeat's pod, with the `Egress` policy type and an allow list: DNS to the cluster's DNS pods by namespace and pod selector, and all other addresses by an `ipBlock` that excepts the Event Hubs private endpoint address. A NetworkPolicy can only allow traffic, and an `ipBlock` cannot select pod or node addresses on our cluster (S69, S70), so Entra and Blob storage stay reachable and Event Hubs does not. With `after_warmup`, the producer first produces one warm-up record and journals its delivery result; the workflow applies the policy a fixed delay after the `producer` container started and records that it did; the producer starts its window a fixed delay after the warm-up's successful delivery. With `from_start`, the workflow applies the policy before it creates the Job, and the producer sends no warm-up. In both modes the workflow deletes the policy once the pod has ended, whether the repeat passed or failed. The verifier compares no journal time with a workflow time, because they come from different clocks. The K03-producer plan chooses the mode from its smoke, and K03-heap and K03-gcmode use the same mode (decision 7680537128, point 5).
- Endings. Each valid repeat has one ending, from the journal and the workflow's pod evidence:
  - `queuefull_before_oom`: the journal holds at least one `synchronous_rejection` whose error code is `Local_QueueFull`;
  - `oom_before_queuefull`: the `producer` container terminated with reason `OOMKilled`, and the journal holds no such rejection;
  - `managed_oom`: the workflow's pod evidence shows the `producer` container exited with code 70, not with reason `OOMKilled`, and the journal holds no such rejection; the `managed_out_of_memory` record is recorded when present;
  - `neither`: the journal holds a `producer_end` record, and none of the above holds.
  The memory records, the queue sizes and the times of each ending's evidence are recorded with it. Each item plan's decision rules say how the endings are judged.
- Configuration fidelity. ADR-019's check 1 covers, for these dispatches, the producer's effective producer settings, its memory limit and its GC environment variables, as its registration record holds them, against the configuration and the baseline. Whether server GC is on must match the configuration in K03-gcmode. The GC's total available memory is recorded only.
- Invalid repeat. A repeat has no ending when any of these hold:
  - the publisher did not write its completion receipt, or the published journal or manifest is missing, torn, over its size limits, or its hash or length does not match;
  - the journal has a missing registration record, a gap, or a record after `producer_end`;
  - the publisher's own `oom_kill` count rose;
  - the `producer` container terminated with none of: reason `OOMKilled`, exit code 0 after `producer_end`, or exit code 70;
  - the pod was evicted from its node;
  - with `after_warmup`, the journal holds no successful warm-up delivery;
  - the workflow did not confirm that it applied the NetworkPolicy, or did not delete it;
  - the registration record fails configuration fidelity.

**Consequences.**
- The kill is identified by its container, not by the allocation that caused it. Which thread's allocation triggered an OOM kill is not decidable.
- That the kernel kills only the `producer` container's processes, and that the publisher survives, is inference from S61 and S66 and not observed on our nodes. K03-producer's smoke settles it before its plan is approved ([factory-planning.md](../agents/factory-planning.md), "A plan that changes live infrastructure").
- Whether Cilium ends a connection that is already open when the policy is applied is not known (S69). The smoke shows it, and the plan chooses the stall mode. With `from_start`, whether librdkafka counts messages for a topic whose metadata it has never received against `queue.buffering.max.kbytes` is not checked.
- With `message.timeout.ms` at the baseline 300000, a stalled message expires 300 s after it was queued (inference from S6). The item plan sets the rate and payload so that the queue can reach the memory limit within that time; otherwise the queue levels off and the ending is `neither`.
- The publisher's `oom_kill` count is group-level evidence for its own container, not victim identity, as ADR-021 rule 9 states for B10.
- The workflow identity's Kubernetes permission to apply a NetworkPolicy rests on Hari's statement ([#911 decision 7680251244](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680251244), point 6). The K03-producer plan reads it from a run record before it relies on it.
- These dispatches publish no claim about delivery to Event Hubs or duplicates; they publish endings, memory evidence and the broker count of ADR-019's check 2.
- The unhandled-exception handler runs before the default handler terminates the application, and may run once per thread (Fact: S71). Whether it writes the record and exits with code 70 before the runtime ends the process, after an `OutOfMemoryException` on a thread that runs librdkafka's callbacks, is not verified, and an allocation failure inside librdkafka's native code raises no managed exception (inference). Either case ends with another exit code, and the repeat is invalid. K03-heap's smoke shows how often.
- The worker, publisher, chart, workflow, topic, verifier and scenario changes land in the #911 children. This ADR records the design before them; it does not claim they work.
```

#### 3.3.2 ADR index entry (`docs/blueprint.md`)

Insert after the line starting:

```
[docs/adr/ADR-023.md](adr/ADR-023.md)
```

this block:

```

### ADR-024: K03's producer, heap and GC mode dispatches run a producer subject in its own container, beside a publisher container that keeps its journal

[docs/adr/ADR-024.md](adr/ADR-024.md)
```

#### 3.3.3 ADR-020 publisher (`docs/adr/ADR-020.md`)

Replace, once:

```
 Workflows retain infrastructure and replacement-Job ownership.
```

with:

```
 Under ADR-024, the publisher container of a K03 producer-subject pod finds the producer container's process through the pod's shared process namespace, waits for it to end and publishes its journal; it starts no process, sends no signal and uses no Kubernetes API. Workflows retain infrastructure and replacement-Job ownership.
```

#### 3.3.4 ADR-020 NetworkPolicy (`docs/adr/ADR-020.md`)

Replace, once:

```
 restarting the `coredns` deployment and collecting its pod logs.
```

with:

```
 restarting the `coredns` deployment and collecting its pod logs, and, for K03's producer-subject dispatches only, applying and deleting the egress NetworkPolicy of ADR-024, "Stall".
```

#### 3.3.5 ADR-019 invalid-run sources (`docs/adr/ADR-019.md`)

Replace, once:

```
ADR-022's invalid-run conditions; the closed list still has four source categories.
```

with:

```
ADR-022's invalid-run conditions; the closed list still has four source categories. For K03-producer, K03-heap and K03-gcmode, which run no load generator, that source category is ADR-024's invalid-repeat conditions instead of ADR-012's and ADR-013's, and ADR-024's published journal, its manifest and the publisher's completion receipt replace the manifest, ledger and producer completion receipt; a missing one cannot authorize a complete repeat.
```

#### 3.3.6 ADR-020 repeat Jobs (`docs/adr/ADR-020.md`)

Replace, once:

```
with bounded workflow waits and pod log/JSON collection.
```

with:

```
with bounded workflow waits and pod log/JSON collection. A K03 producer-subject repeat runs its producer-subject Job and then the verifier Job, with no start-line or load generator Job (ADR-024).
```

#### 3.3.7 ADR-020 registered instances (`docs/adr/ADR-020.md`)

Replace, once:

```
and one ordinary C0 instance.
```

with:

```
and one ordinary C0 instance. A K03 producer-subject repeat registers no load generator instance; ADR-024's registration record and the publisher's registration marker take its place.
```

#### 3.3.8 ADR-020 worker success (`docs/adr/ADR-020.md`)

Replace, once:

```
the parent completes transfers before its own receipt without asserting child cleanup.
```

with:

```
the parent completes transfers before its own receipt without asserting child cleanup. For K03's producer-subject dispatches, the publisher's completion receipt is the worker success, and the producer's ending comes from ADR-024.
```

#### 3.3.9 ADR-013 receipts (`docs/adr/ADR-013.md`)

Replace, once:

```
missing substitutes invalidate the repeat.
```

with:

```
missing substitutes invalidate the repeat. For K03's producer-subject dispatches, which run no load generator, ADR-024's published journal, its manifest and the publisher's completion receipt replace them; missing ones invalidate the repeat.
```

#### 3.3.10 ADR-003 Data Sender grant (`docs/adr/ADR-003.md`)

Replace, once:

```
`loadgen` gets Azure Event Hubs Data Sender on `document-events` only;
```

with:

```
`loadgen` gets Azure Event Hubs Data Sender on `document-events` and, for K03's producer-subject dispatches, on their dedicated topic (ADR-024), only;
```

#### 3.3.11 ADR-019 check 1 (`docs/adr/ADR-019.md`)

Replace, once:

```
it also covers the consumer members' effective settings (ADR-022).
```

with:

```
it also covers the consumer members' effective settings (ADR-022). For K03-producer, K03-heap and K03-gcmode it covers the producer subject's settings, memory limit and GC settings instead (ADR-024).
```

#### 3.3.12 ADR-019 fidelity consequence (`docs/adr/ADR-019.md`)

Replace, once:

```
also the consumer members' settings (ADR-022).
```

with:

```
also the consumer members' settings (ADR-022), and for K03-producer, K03-heap and K03-gcmode the producer subject's settings (ADR-024).
```

#### 3.3.13 Approval record (`docs/blueprint.md`)

Insert after the line starting:

```
ADR-022's amendment 3 for K02, K03-consumer and K04,
```

this block:

```

ADR-024, its entry in section 4, the ADR-003, ADR-013, ADR-019 and ADR-020 references to it, and sources S66 to S71 follow the #911 decisions [7680363449](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680363449), [7680390461](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680390461), [7680406943](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680406943) and [7680537128](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680537128), adopted on #912 by [decision 7680688569](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7680688569), [#911 decision 7680779863](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680779863), adopted on #912 by [decision 7680782109](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7680782109), and the #912 decisions that approve the k-batch-docs plan. Hari's merge of its pull request records approval of them.
```

#### 3.3.14 Sources S66 to S71 (`docs/blueprint.md`)

Append these rows after the last row of the sources table, the last lines of the file:

```
| S66 | Kubernetes documentation: [Kubelet Configuration (v1beta1)](https://kubernetes.io/docs/reference/config-api/kubelet-config.v1beta1/), kubernetes/website at commit 9ae9a382993e4ff3809b32d7882189455fd7ec24, `content/en/docs/reference/config-api/kubelet-config.v1beta1.md` lines 984 to 994, `singleProcessOOMKill` | read 2026-12-13 |
| S67 | Azure troubleshooting documentation: [Increased memory usage reported in Kubernetes 1.25 or later versions in AKS](https://learn.microsoft.com/en-us/troubleshoot/azure/azure-kubernetes/create-upgrade-delete/aks-increased-memory-usage-cgroup-v2), MicrosoftDocs/SupportArticles-docs at commit 023c03f599c73bfcf4c16da482d74b84c8e603fb, `support/azure/azure-kubernetes/create-upgrade-delete/aks-increased-memory-usage-cgroup-v2.md` line 30 | read 2026-12-13 |
| S68 | librdkafka v2.16.0 [STATISTICS.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md), top-level fields `msg_cnt` and `msg_size` (lines 59 and 60) | tag v2.16.0, read 2026-12-13 |
| S69 | Kubernetes documentation: [Network Policies](https://kubernetes.io/docs/concepts/services-networking/network-policies/), kubernetes/website at commit 9ae9a382993e4ff3809b32d7882189455fd7ec24, `content/en/docs/concepts/services-networking/network-policies.md` lines 470 to 477 | read 2026-12-13 |
| S70 | AKS documentation: [Azure CNI Powered by Cilium](https://learn.microsoft.com/en-us/azure/aks/azure-cni-powered-by-cilium), "Network policy enforcement with Cilium" and "Limitations" | read 2026-12-13 |
| S71 | .NET API documentation: [AppDomain.UnhandledException](https://learn.microsoft.com/en-us/dotnet/api/system.appdomain.unhandledexception), "Remarks" | read 2026-12-13 |
```

## 4. Requirements

Pull request 1:
1. WHEN pull request 1 merges THEN the K01 row's type cell is the 3.1.2 text, the "Inventory frozen" line names K01 to D (3.1.1), and the K01 to K04 notes follow the K05 note (3.1.3).
2. WHEN a reader follows the K01 row's or the K01 note's write-up link THEN `docs/traces/K01.md` exists with the 3.1.4 text, which cites C03, C04 and C07 and the Kubernetes probe documentation, labels every statement that no source makes as inference, and lists the three parts that authority 4 states as not tested.
3. WHEN section 12 is read THEN each of K01, K02, K03 and K04 has a note that states what is tested and what is published as not tested, as authorities 4, 7 and 8 set; K03's list is revision 2's with authority 8 point 3's reading.

Pull request 2:
4. WHEN pull request 2 merges THEN `docs/adr/ADR-022.md` ends with the 3.2.2 block, once, and its decision line names K02, K03-consumer and K04 with a pointer to Amendment 3 (3.2.1).
5. WHEN a later K02, K03-consumer or K04 child cites subject resources, CPU-bound processing, resource rows, the OOM ending, DNS evidence, reconnects, configuration fidelity or invalid-run conditions THEN Amendment 3 is the source.
6. WHEN ADR-019's closed list, check 1 or its fidelity consequence is read for K02, K03-consumer or K04 THEN each covers them as it covers the C items (3.2.3).
7. WHEN ADR-020 is read THEN the workflow owns the K04 CoreDNS logging steps (3.2.4).
8. WHEN the status header is read THEN it records what pull request 2 adds and that Hari's merge approves it (3.2.5), and S59 to S65 are rows of the sources table (3.2.6).

Pull request 3:
9. WHEN pull request 3 merges THEN `docs/adr/ADR-024.md` exists with the 3.3.1 text and section 4's ADR index has its entry after ADR-023's (3.3.2).
10. WHEN a later K03-producer, K03-heap or K03-gcmode child cites the pod, topic, producer, journal, publisher, stall, endings, configuration fidelity or invalid-repeat conditions THEN ADR-024 is the source.
11. WHEN ADR-020 is read THEN it names the publisher's role, the workflow's NetworkPolicy step, the producer-subject repeat's Jobs, its registration and its worker success (3.3.3, 3.3.4, 3.3.6 to 3.3.8); ADR-013 and ADR-019 name ADR-024's substitutes for the ledger, manifest and producer receipt and its invalid-repeat conditions (3.3.5, 3.3.9); ADR-003 grants `loadgen` Data Sender on the dedicated topic (3.3.10); and ADR-019 names the producer subject's fidelity (3.3.11, 3.3.12).
12. WHEN the status header is read THEN it records what pull request 3 adds (3.3.13), and S66 to S71 are rows of the sources table (3.3.14).

Every pull request:
13. WHEN any line outside section 2's list for that pull request differs from its base THEN the pull request is out of scope and check A2 fails.
14. WHEN a changed file cites an `S<n>` or `ADR-<NNN>` identifier THEN it is defined (`npm run check:docs`, `docs:undefined-id`).

## 5. Invariants and safety rules

- ADR-022's decision and amendments 1 and 2 are unchanged for C03, C10, C01, C18, C06, C04, C02, C07 and C14; Amendment 3 wins only for K02, K03-consumer and K04. ADR-012, ADR-013, ADR-017 and ADR-021 are unchanged; ADR-024 cites ADR-021 rule 3's journal discipline without changing B10's scope.
- No verdict, expected outcome or `results/` file changes (AGENTS.md "Verdict integrity").
- No new inventory item (AGENTS.md GOVERNANCE "Scope"). Only K01's row changes, by the retype authority 4 decides.
- No configuration, workflow change, dispatch, smoke or expected outcome is approved by this text (authorities 5, 7, 8 and 9).
- Identity scope widens in one place: pull request 3 (3.3.10) gives the `loadgen` identity Azure Event Hubs Data Sender on the dedicated K03 topic, beside `document-events`. AGENTS.md "Code Review Rules" flag a change that weakens identity scope as P0, so this needs Hari's acceptance by name (question 23). The text weakens no network exposure or private endpoint configuration: ADR-024's NetworkPolicy narrows one pod's egress for one repeat and is deleted after it.
- ASCII punctuation only, no em or en dashes (AGENTS.md "Writing standards").

## 6. Test map

The change is prose; there is no code, so docs/agents/pull-requests.md's predicate coverage does not apply. Each requirement maps to a scripted text check on the pull request's head, against its base (the `main` commit it branches from).

| Requirement | Check | Input | Literal expected value |
|---|---|---|---|
| 1 to 12 | A1 | the pull request's base files and head files | applying that pull request's section 3 edits to the base files by script, with each anchor's stated count asserted, gives the head files byte for byte |
| 13 | A2 | `git diff --name-only origin/main...HEAD` | pull request 1: exactly `docs/blueprint.md`, `docs/traces/K01.md`; pull request 2: exactly `docs/adr/ADR-019.md`, `docs/adr/ADR-020.md`, `docs/adr/ADR-022.md`, `docs/blueprint.md`; pull request 3: exactly `docs/adr/ADR-003.md`, `docs/adr/ADR-013.md`, `docs/adr/ADR-019.md`, `docs/adr/ADR-020.md`, `docs/adr/ADR-024.md`, `docs/blueprint.md` |
| 14 | A3 | `npm run check:docs` output | no warning in any changed file |
| style | A4 | the changed files | no byte outside printable ASCII, tab and newline in any line the pull request adds |
| 2 | A5 | `docs/traces/K01.md` | every quotation in it, with Markdown links reduced to their text and whitespace collapsed, occurs in the source it cites at the pinned commit |

Existing tests: no test asserts on the wording of these files. `scripts/docs-rules.mjs` reads the blueprint's ADR index and source definitions; A3 runs it. The plan adds no code check, so the plan-pr standing fixture rule (plan rule 2) has no case.

## 7. Deployment assumptions

None for these pull requests: the change is prose, and no deployed component is involved. The ADR text names deployment questions for later children, such as OOM scope on our nodes, Cilium's effect on open connections and the workflow identity's Kubernetes grant; each is stated there as not verified, with the step that settles it, and section 12 lists them. No check here relies on any of them, so plan rule 3 has no case.

Live facts the ADR text states, with the reads made under factory-planning.md "Live facts" on 2026-12-13:
- cgroup v2 on the `loadgen` pool. Read: run 43689822806 (Scenario, 2026-11-15, conclusion success), artifact `b10-C1-candidate-43689822806-1` (`GET /repos/{owner}/{repo}/actions/artifacts/14155072618/zip`): `restart_rule.eligible_repeats` 4, repeats 2 to 5 `eligible` with `intended_self_kill`; artifact `b10-C1-pods-43689822806-1` (14154817943): each `loadgen-restart` pod ran on node `aks-loadgen-12846443-vmss000019`. ADR-021 rule 9 and `src/Parchwell.LoadGen/Run/Abrupt/B10AbruptCgroup.cs` line 50 make a readable `memory.events.local`, a cgroup v2 file, a condition of eligibility. ADR-024 states cgroup v2 on the `loadgen` pool as inference from these, as of that run. No record read shows the `workload` pool's cgroup version.
- CoreDNS version on the cluster. Read: the newest completed scenario run, 49096081010 (2026-12-13, success), run logs (`GET .../actions/runs/49096081010/logs`): no line names CoreDNS. Its job log read for job 151050217482 (`GET .../actions/jobs/151050217482/logs`) failed with HTTP 404, `BlobNotFound`. The workflow collects pod JSON for the `parchwell` namespace only, so no record shows `kube-system` images. S65 therefore states that the version is not checked, and section 12 gives the step that reads it.
- The workflow identity's Kubernetes permission. Read: the same run's logs, job `full-C3`: `namespace/parchwell created` at 2026-12-13T12:03:05Z, so the identity could create a namespace, a cluster-scoped object. No record read shows an action in `kube-system` or on a NetworkPolicy. Amendment 3 and ADR-024 therefore rest the grant on Hari's statement (authority 3 point 6), and section 12 gives the reads the K04 and K03-producer plans make.

## 8. Acceptance commands

Run on each pull request's branch before its cold review.

1. A1: a script outside the repository that applies the pull request's section 3 edits to `git show origin/main:<file>` for each file it changes, asserting each anchor count, and compares the result with the head file. Evidence: `identical` for each file. In this planning session the same application was run for all three pull requests in sequence in a scratch worktree of the base; `git diff --shortstat` printed `2 files changed, 64 insertions(+), 2 deletions(-)`, `4 files changed, 49 insertions(+), 5 deletions(-)` and `6 files changed, 70 insertions(+), 10 deletions(-)`.
2. A2: `git fetch origin main && git diff --name-only origin/main...HEAD`. Evidence: the printed list.
3. A3: `npm run check:docs`. Evidence: the summary line and no warning in a changed file. On the base, and on each of the three scratch heads of step 1, it reported the same 5 warnings, none in a changed file.
4. A4: `git diff origin/main...HEAD | grep '^+' | LC_ALL=C grep -nP '[^\x09\x20-\x7E]'`. Evidence: no output.
5. A5 (pull request 1 only): a script that extracts each double-quoted span of 8 or more characters from `docs/traces/K01.md` and searches the cited sources, fetched at their pinned commits. Evidence: each quotation found. In this session the same check passed on the 3.1.4 text.
6. Verification gates (docs/agents/pull-requests.md "Verification gates"): step 1 does not apply, because no file under `src/`, `tests/` or the other paths of its last paragraph changes. Step 2, the cold review under rule 8, applies. Step 3, the hosted `.NET verification` check on the final head, runs as section 10 (d) describes.

## 9. Sources

External behaviour (plan rule 1). Tools: `curl` of raw GitHub files at the pinned commit or tag, and `curl` of learn.microsoft.com pages, in this session on 2026-12-13. docs.kernel.org and docs.cilium.io were refused by this session's network; the kernel documentation was read from its source file in torvalds/linux instead, and Cilium's documentation was not read.

1. Kubernetes, kubernetes/website at 9ae9a382993e4ff3809b32d7882189455fd7ec24: `content/en/docs/concepts/workloads/pods/probes.md` lines 33 and 34, 49 and 50, 112 to 119, 195 to 199, 252, 255 and 261 (probe semantics and defaults); `pod-lifecycle.md` line 410 (`Never`); `controllers/job.md` lines 509 and 510 (`backoffLimit`); `controllers/deployment.md` lines 1336 and 1337 (`minReadySeconds`); `configuration/manage-resources-containers.md` lines 43 to 53 and 749 (CPU throttling, OOM kills, `OOMKilled`; becomes S59); `services-networking/dns-pod-service.md` lines 48 to 52 (`options ndots:5`; S63); `reference/config-api/kubelet-config.v1beta1.md` lines 984 to 994 (`singleProcessOOMKill`; S66); `services-networking/network-policies.md` lines 470 to 477 (existing connections; S69).
2. Linux, torvalds/linux at e1a93c1918306748a44cba93fdb3acc0cbfc2c68, `Documentation/admin-guide/cgroup-v2.rst` lines 1143 to 1160 (`cpu.stat`), 1328 to 1332 (`memory.current`), 1481 to 1497 (`memory.oom.group`, "together or not at all"), 1537 and 1538 (`oom_kill`). S61.
3. .NET: dotnet/docs at 34066a7c5304546732da4e3b9214a35d72cd0389, `docs/core/runtime-config/garbage-collector.md` lines 100 (workstation default), 106 (`DOTNET_gcServer`), 303 and 343 (heap hard limit and its 75% default in a container), 350 (`DOTNET_GCHeapHardLimitPercent`), 781 (DATAS enabled by default from .NET 9); S62. [Environment.ProcessorCount](https://learn.microsoft.com/en-us/dotnet/api/system.environment.processorcount) "Remarks"; S60. [GCSettings.IsServerGC](https://learn.microsoft.com/en-us/dotnet/api/system.runtime.gcsettings.isservergc) and [GCMemoryInfo.TotalAvailableMemoryBytes](https://learn.microsoft.com/en-us/dotnet/api/system.gcmemoryinfo.totalavailablememorybytes) (the latter is "an implementation-defined fraction of the container's size" in a container, which is why ADR-024 records it only).
4. AKS: [Troubleshoot DNS resolution failures](https://learn.microsoft.com/en-us/azure/aks/coredns-troubleshoot), "Enable DNS query logging" (`coredns-custom`, `log.override`, rolling restart, "Kubernetes configures pod DNS settings with ndots: 5"), and [Customize CoreDNS](https://learn.microsoft.com/en-us/azure/aks/coredns-custom); S64. [Azure CNI Powered by Cilium](https://learn.microsoft.com/en-us/azure/aks/azure-cni-powered-by-cilium), "Cilium enforces network policies to allow or deny traffic between pods" and "Network policies can't use ipBlock to allow access to node or pod IPs"; S70. MicrosoftDocs/SupportArticles-docs at 023c03f599c73bfcf4c16da482d74b84c8e603fb, `support/azure/azure-kubernetes/create-upgrade-delete/aks-increased-memory-usage-cgroup-v2.md` line 30 (cgroup v2 default for Kubernetes 1.25 on AKS); S67.
5. CoreDNS v1.12.1 `plugin/log/README.md` lines 21, 66 and 88 (`{remote}` is the client's IP address, in the default format); S65. The CoreDNS version on our cluster is not checked; S65 states it.
6. .NET [AppDomain.UnhandledException](https://learn.microsoft.com/en-us/dotnet/api/system.appdomain.unhandledexception) "Remarks": the event lets the application log the exception "before the system default handler reports the exception to the user and terminates the application", and "Handlers might be invoked multiple times if exceptions are thrown from different threads"; S71.
7. librdkafka v2.16.0: `CONFIGURATION.md` lines 32 (`broker.address.ttl`), 142 (`queued.max.messages.kbytes`), 165 (`queue.buffering.max.kbytes`) and 192 (`message.timeout.ms`), already S6; `STATISTICS.md` lines 59 and 60 (`msg_cnt`, `msg_size`); S68.

Repository, at a808d5fdb06533b93767627b0f5cf7da6c8d7db6:

8. `docs/adr/ADR-022.md` lines 16, 49, 64 to 105 (Amendment 1) and 107 to 146 (Amendment 2); `docs/adr/ADR-019.md` lines 22, 24 and 36; `docs/adr/ADR-020.md` lines 19, 20 and 27; `docs/adr/ADR-021.md` protocol rules 3 and 9 (lines 51 and 57); `docs/adr/ADR-012.md` line 25; `docs/adr/ADR-017.md` lines 8 and 15; `docs/blueprint.md` lines 4, 16 to 20, 263 to 269, 725 to 738 and 905 to 907.
9. `charts/parchwell/templates/_consumer.tpl` lines 33, 45, 47 and 73 to 74: `backoffLimit: 0`, `restartPolicy: Never`, `shareProcessNamespace: true`, CPU limit `1500m`, memory limit `4Gi`; `git grep -i -E 'livenessProbe|readinessProbe|startupProbe' -- charts` finds nothing, and `git grep -i -E 'healthcheck|MapHealth|AddHealthChecks' -- src` finds nothing.
10. `docs/adr/ADR-003.md` line 13 (`loadgen` Data Sender on `document-events` only); `infra/ephemeral/identity.tf` lines 6, 7, 13 and 60 to 66 (`loadgen` Data Sender on `document-events`, `loadgen` Contributor and verifier Reader on `ledger`, workflow Reader on `ledger` among others); `infra/ephemeral/storage.tf` line 27 (`ledger`); `infra/cluster/aks.tf` lines 43 to 55 (`workload` and tainted `loadgen` pools, one `Standard_D4ds_v5` node each); `charts/parchwell/templates/jobs.yaml` lines 62 and 63 (the `loadgen` role's pods run on the `loadgen` pool); `docs/research/kubernetes-kafka-clients.md` line 44 (K-19: server GC is unavailable on one core). `src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` line 101 (`message.timeout.ms` 300000) and lines 121 to 124 (producer queue limits tagged K03).
11. `results/C03/2026-11-19.md` line 3; `results/C04/2026-12-06.md` lines 11 and 15; `results/C07/2026-12-09.md` line 11; `docs/research/kubernetes-kafka-clients.md` lines 36 to 44, 64 and 85 to 96.
12. `.github/CODEOWNERS` line 5; `scripts/docs-rules.mjs`; `scripts/docs-skip-gate.py` lines 136 to 138; `.github/workflows/dotnet-verification.yml` lines 15 to 38, 234 to 237 and 346 to 360, 421 and 422.
13. `docs/adr/ADR-013.md` line 19; `docs/adr/ADR-019.md` lines 22 and 25; `docs/adr/ADR-020.md` lines 24, 25 and 27; `infra/cluster/aks.tf` line 30 (`network_dataplane = "cilium"`, `network_policy = "cilium"`); `src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs` line 355 (`Task.Delay`); `src/Parchwell.LoadGen/Run/Abrupt/B10AbruptCgroup.cs` line 50 (`memory.events.local`); `results/B10/2026-11-15.md` lines 55 to 59 and 88 (4 eligible repeats).

The "20 s" in the K01 write-up is arithmetic on the cited defaults, (3 - 1) x 10 s, computed by script; it is labelled inference in the write-up.

## 10. Plan-check questions (factory-planning.md "Item lifecycle step 1")

(a) Steps whose effort scales with a number unknown at planning time: none. Each pull request changes pinned places in at most six files.

(b) Where the plan is stricter than, or goes beyond, its authority. There is no parent plan. The decisions settle the K01 retype and its three untested parts, the K02, K03 and K04 untested lists, subject-only limits, the CoreDNS capture route, the producer subject's two-container shape, dedicated topic, stall route and ADR route, but no ADR or blueprint text. So every design point in 3.1.2, 3.1.4, 3.2 and 3.3 that the decisions do not settle is a proposal, carried in the literal text as the recommended answer and asked in section 11.

(c) Tests or checks that depend on code, data or behaviour neither on `main` nor in these pull requests: none. Every check in section 6 reads only base and head text and the pinned sources, and A3 runs `scripts/docs-rules.mjs` on `main`. The ADR text describes behaviour that later children implement and test.

(d) Routes. The goal is reached when each pull request merges; no later step on `main` must accept the prose. The routes are each pull request's required status checks, `.NET verification`, `Lifecycle verification` and `Codex review gate` (docs/agents/factory-implementation.md line 36), all in `.github/workflows/dotnet-verification.yml` at a808d5fdb06533b93767627b0f5cf7da6c8d7db6, and the script of acceptance command 3:
- Docs skip gate: `scripts/docs-skip-gate.py` lines 136 to 138 classify a path under `docs/` ending `.md`, outside `docs/operations/workflows/`, as documentation, so every changed file makes the change docs-only.
- `.NET verification` (workflow lines 234 to 237 onward): its test, image and build-file jobs are skipped when `docs_only` is `true` (lines 38, 133 and 150), and the job runs with `if: always()`. Its always-run steps run script tests and `scripts/startup-bytes.py check`, which measures startup reads, not these files; on the scratch head of pull request 3 that check printed `startup-bytes: PASS 15 cells`.
- `Lifecycle verification` (lines 346 to 360): requires a passing scope gate and reports a docs-only skip.
- `Codex review gate` (lines 421 and 422): judges Codex's review, which is a judgement, not a route.
- `npm run check:docs`: `scripts/docs-rules.mjs` requires every `S<n>` and `ADR-<NNN>` in prose to be defined. Pull request 2 defines S59 to S65 before its text cites them; pull request 3 defines ADR-024 in the section 4 index and S66 to S70; Amendment 3 names no ADR-024, so pull request 2 needs no identifier from pull request 3. The scratch runs in section 8 showed no warning in a changed file.

(e) Inputs of checks the plan defines. These pull requests add no code. The ADR text does state rules that later verifiers implement; each later plan answers this question for its own checks. The inputs the text fixes, and their sources:
- Amendment 3, subject-limit fidelity: the limits each member reads from its cgroup (from the data) against the configuration's limit (the scenario file, fixed independently) and the chart's (the chart). The expected value never comes from the member's own record.
- Amendment 3, K04 TTL fidelity: the subject's effective settings (from the data) against the configuration and the baseline (independent).
- Amendment 3, OOM ending and its invalid-run bullet: the termination reason in the workflow's pod JSON (independent of the member's record) and the absence of a completion receipt (from the record).
- Amendment 3, DNS attribution: client addresses from the CoreDNS logs and pod IPs from the workflow's pod JSON, two sources independent of the members; no time is compared across clocks. A pod IP held by two members makes the run invalid, so one address cannot be counted for two members.
- Amendment 3, eviction: pod JSON (independent).
- ADR-024, endings: journal records (from the data) and the `producer` container's termination reason and exit code from pod JSON (independent). The exit code 70 is fixed by the ADR, not read from the data.
- ADR-024, fidelity: the registration record (from the data) against the configuration and baseline (independent).
- ADR-024, invalid repeat: the published hash and length against the manifest; the publisher's own `oom_kill` counts; pod JSON for termination and eviction; the workflow's own record that it applied and deleted the policy; and, for `after_warmup`, a successful warm-up terminal in the journal. No journal time is compared with a workflow time.
None of these selects its rule or its expected values from the data it judges.

## 11. Open questions for Hari

Each question names the recommended answer, which the literal text in section 3 already carries, and the main alternative. An answer other than the recommendation changes the named literal, and the revision gets a fresh check. "Yes to all" adopts every recommendation.

1. K01 row reason (3.1.2). Recommended: "traced from the C03, C04 and C07 results and the Kubernetes probe documentation, because our members run as Jobs that are never restarted". Authority 4 retypes K01 but gives no reason; the reason is proposal revision 1's. Alternative: no reason beyond the decision link.
2. K01 to K04 notes (3.1.3). Recommended: four notes after the K05 note, each linking its decisions. The K02 and K04 notes' "tested" sentences ("K02 tests CPU throttling, rebalances, consumer errors and heartbeat-related statistics ...", "K04 tests how many DNS queries ...") come from proposal revision 2's narrowing table, which authority 8 point 3 adopts for K03 only; the reasons for K02's and K04's untested parts come from proposal revision 1 ("because a dispatch runs two configurations", "because the load is synthetic", "because each would be a third configuration"). Authority 7 point 2 lists those parts without reasons or tested sentences. Alternative: the untested parts alone, without tested sentences or reasons.
3. K01 write-up (3.1.4). Recommended: the text as pinned, whose main finding is that the C04 wait (33.336 to 47.791 s) and the C03 block (60.55 to 62.99 s) exceed the 20 s in which a default liveness probe can fail three times in a row, labelled inference. Alternative: no main finding beyond the decision's three untested parts.
4. Amendment 3 scope (3.2.2 heading and first paragraph). Recommended: the decision and Amendment 1 apply to K02, K03-consumer and K04; Amendment 2 does not; the K03 consumer dispatch is named `K03-consumer`, and K03's other three dispatches are outside ADR-022. Alternative: the three K items each get their own amendment.
5. Subject resources and fidelity (3.2.2 "Subject resources", "Configuration fidelity"). Recommended: the configuration names the subject's CPU or memory limit; the witness keeps the chart's; each member records the limits it reads from its own cgroup at start, and fidelity compares them. Alternative: fidelity reads the limits from the workflow's pod JSON instead.
6. CPU-bound processing (3.2.2). Recommended: in K02 only the subject computes on the CPU for the profile's processing delay; the witness keeps the wait. Alternative: both members compute.
7. Resource rows (3.2.2). Recommended: each member appends resource rows at an interval its item plan fixes: in K02 `nr_periods`, `nr_throttled` and `throttled_usec`; in K03-consumer `memory.current` and the GC heap size; the K02 marker records `Environment.ProcessorCount` and the thread pool's minimum and maximum worker threads, and the K03-consumer marker records server GC and the GC's total available memory; the rows decide no validity on their own. Alternative: the subject only writes them.
8. OOM ending (3.2.2). Recommended: in K03-consumer, a subject whose pod evidence shows `OOMKilled` ends with an OOM ending, a valid ending with no completion receipt, and the pod evidence stands where ADR-020 reads a completion receipt; the witness takes over as after C01's kill. Alternative: an OOM-killed repeat is invalid and K03-consumer reports only how many repeats ended so.
9. DNS evidence (3.2.2). Recommended: the workflow applies `coredns-custom` with `log`, restarts CoreDNS and confirms the restart before the first member starts, collects every CoreDNS pod's log, and removes the ConfigMap and restarts CoreDNS again when the job ends, whether it passed or failed; queries are joined to members by client address against pod IPs from the workflow's pod JSON, with no time comparison, and a pod IP held by two members makes the run invalid. Alternative: logging stays on for the whole dispatch, not per job.
10. Reconnects (3.2.2). Recommended: a reconnect is counted when a broker's `disconnects` statistic rises; the K04 plan names the cause; a cause outside ADR-020's workflow actions needs a further amendment. Alternative: Amendment 3 names the cause now, for example Event Hubs' idle close.
11. Amendment 3 invalid-run conditions (3.2.2 "Invalid run"). Recommended: the four added conditions as pinned, with the OOM ending replacing Amendment 1's no-receipt condition for a subject that ended with it; no new named reason. Alternative: a named incomplete reason for missing CoreDNS logs.
12. ADR-019 and ADR-020 wording for pull request 2 (3.2.3, 3.2.4). Recommended: K02, K03-consumer and K04 join the three ADR-019 lists; ADR-020 line 20 gains the K04 CoreDNS steps. Alternative: ADR-019 lists unchanged, with each K plan's decision rules carrying fidelity.
13. ADR-024 number and title (3.3.1, 3.3.2). Recommended: ADR-024, "K03's producer, heap and GC mode dispatches run a producer subject in its own container, beside a publisher container that keeps its journal". Alternative: a shorter title.
14. Pod and topic (3.3.1 "Pod", "Topic and roles"). Recommended: one Job per repeat, one pod with `producer` and `publisher` containers, a shared `emptyDir`, `shareProcessNamespace: true`, the configuration's limit on `producer` and a fixed chart limit on `publisher`; a dedicated topic created by the ephemeral layer. Alternative: the publisher as a native sidecar container.
15. Producer and journal (3.3.1 "Producer", "Journal"). Recommended: synthetic payload at a plan-fixed size and rate to round-robin partitions, producing on schedule regardless of earlier results; ADR-021 rule 3's journal discipline with the record kinds `prepared`, `accepted`, `synchronous_rejection`, `terminal`, a registration record, memory records, `managed_out_of_memory`, `window_end` and `producer_end`; dispose without flush at the window's end. Alternative: flush at the end, which waits on the stalled queue.
16. Publisher (3.3.1 "Publisher"). Recommended: it finds the producer's process through the shared process namespace by its fixed executable name, waits for it to end, records its own `oom_kill` count before and after, and publishes the journal create-only with its completion receipt last. ADR-021 rule 2 forbids PID discovery for B10's parent; this permits it for this publisher only. Alternative: the producer writes its process ID to the shared volume and the publisher reads it.
17. Stall (3.3.1 "Stall"). Recommended: the policy is an egress allow list (DNS to the cluster's DNS pods by selector, everything else by an `ipBlock` that excepts the Event Hubs private endpoint address); two named modes, `after_warmup` (the workflow applies the policy a fixed delay after the `producer` container starts; the producer starts its window a fixed delay after the warm-up is delivered) and `from_start` (applied before the Job is created; no warm-up); the policy is deleted after the pod ends; the `after_warmup` validity check reads the journal's warm-up terminal and the workflow's own apply record, with no cross-clock time comparison; K03-producer's plan picks the mode from its smoke and K03-heap and K03-gcmode use the same one. Alternative: the producer signals warm-up completion through Blob storage and the workflow polls for it.
18. Endings (3.3.1 "Endings"). Recommended: `queuefull_before_oom`, `oom_before_queuefull`, `managed_oom` and `neither`, with a journaled `Local_QueueFull` rejection taking precedence. Alternative: other names, or `managed_oom` counted under `neither`.
19. ADR-024 fidelity and invalid-repeat conditions (3.3.1). Recommended: as pinned, with the GC's total available memory recorded only, because its documentation calls it "an implementation-defined fraction of the container's size" in a container. Alternative: fidelity also checks it against the configured percent.
20. ADR-003, ADR-013, ADR-019 and ADR-020 wording for pull request 3 (3.3.3 to 3.3.12). Recommended: as pinned. Alternative: name the publisher only in ADR-024.
21. New sources (3.2.6, 3.3.14). Recommended: S59 to S71 as pinned. Alternative: cite pages inline in the ADRs instead of the sources table.
22. K01's published result. A traced item gets a `results/K01/` report and a README row through a verdict pull request, as C15 and C17 did ([#906](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/906)). The approved split's verdict entries 8 to 13 cover the six dispatches only. Recommended: add one verdict pull request for K01 after pull request 1 merges, under a child issue Hari or the control session creates. Alternative: K01 stays unpublished until the batch ends.
23. Identity, storage and node pool (3.3.1 "Pod", "Topic and roles"; 3.3.10; authority 11 point 2). Recommended: the pod runs under the existing `loadgen` workload identity on the `loadgen` node pool; ADR-003 adds one grant, Azure Event Hubs Data Sender on the dedicated topic for `loadgen`; the publisher writes to the existing `ledger` container under the repeat's prefix with `loadgen`'s existing Contributor role, which the verifier and the workflow already read. No new identity, so no persistent-layer change. The new grant widens the `loadgen` identity's scope, which AGENTS.md "Code Review Rules" flag as P0; the recommendation asks Hari to accept that widening by name. Alternative: a new `k03-producer` identity in infra/persistent, which Hari applies, with its own federated credential, Data Sender grant and Blob container.
24. `producer` CPU limit (3.3.1 "Pod"; authority 11 point 3). Recommended: 2 cores. That `Environment.ProcessorCount` is then 2, so server GC is available, is inference from S60; the registration record's server GC flag shows it. Alternative: `1500m`, the consumer's limit.
25. Managed out-of-memory ending (3.3.1 "Journal", "Endings"; authority 11 point 8). Recommended: both mechanisms: the producer writes a `managed_out_of_memory` record from bytes prepared at start and exits with code 70, from its producing loop or from an `AppDomain.UnhandledException` handler for any other thread; the ending is decided by exit code 70 in the workflow's pod evidence, and the record is recorded when present. Alternative: the record alone, or another exit code.
26. K04 fidelity (3.2.2 "Configuration fidelity"; check finding 3). Recommended: only the subject runs the configuration's `broker.address.ttl`; the witness keeps the baseline 1000, as ADR-022's "Group" bullet sets, so each repeat has a baseline member to compare. Alternative: every K04 member runs the configuration's value, with a "Group settings" bullet like Amendment 2's.
27. ADR-024's exceptions in other ADRs (3.3.5 to 3.3.9; check finding 2). Recommended: ADR-019 line 22 names ADR-024's invalid-repeat conditions and substitutes; ADR-020 lines 24, 25 and 27 name the producer-subject repeat's Jobs, registration and worker success; ADR-013 line 19 names the substitutes for the receipts, manifest and ledger; ADR-019's check 2 stays, met by journaling the producer's statistics reports. Alternative: check 2 is excepted for these dispatches.
28. Out-of-memory failures the handler cannot catch (3.3.1 "Consequences"; check finding 4). Recommended: such a repeat is invalid, and ADR-024 states the risk and that K03-heap's smoke shows how often. Alternative: a named ending for a `producer` container that ended with an unknown non-zero exit code after its window started, counted beside the four endings.

## 12. Deferred work

Every item is outside these pull requests and needs no action before they merge.

| Item | On the verdict path? | Responsible step | Stage and prerequisites | Completion evidence | Gate it blocks |
|---|---|---|---|---|---|
| K01 verdict pull request (question 22) | Yes, for K01 | A child of #911 that Hari or the control session creates | After pull request 1 merges | A `verdict` pull request with `results/K01/` and the README row, merged by Hari | K01's publication |
| OOM scope on our nodes and publisher survival | Yes, for K03-producer, K03-heap and K03-gcmode | K03-producer's smoke, before its plan is approved (factory-planning.md step 1, live infrastructure) | After pull request 3 merges and K03-producer's harness exists | The smoke's pod evidence and the publisher's published journal | K03-producer plan approval |
| Whether Cilium ends open connections on policy change, which picks the stall mode | Yes, for the same | The same smoke | The same | Journal delivery terminals and `Local_QueueFull` timing | The same |
| The workflow identity's Kubernetes permission in `kube-system` and for NetworkPolicy | Yes, for K04 and K03-producer | The K04 and K03-producer plans read it from a run record (factory-planning.md "Live facts") | Before each plan relies on it | The run or job record cited in the plan | Those plans' approval |
| CoreDNS version and log format on our cluster | Yes, for K04 | The K04 plan or its smoke | Before the K04 verifier joins queries | A CoreDNS log line from the cluster | K04 plan approval |
| Rehearsal support for limits, two containers, NetworkPolicy and CoreDNS | Yes, for each dispatch | Each item plan | Before its first dispatch (#736) | The rehearsal runner's source and a passing rehearsal | Each dispatch |
| Lower limits, rate and payload | Yes | Each item's smoke | Before its plan fixes expected outcomes (authority 3 point 5) | The smoke's measurements | Each plan's approval |

## 13. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it would need to change any literal in section 3, any requirement or the file scope, when an anchor does not occur the stated number of times on its pull request's base, or when a check in section 6 cannot pass on the pinned text.

## 14. Size estimate

Estimate, 2026-12-13, from applying the section 3 literals of this revision to the base in sequence by script in a scratch worktree and reading `git diff --numstat`: pull request 1, 64 added and 2 removed lines in 2 files (`docs/blueprint.md` 10 and 2, `docs/traces/K01.md` 54 and 0); pull request 2, 49 added and 5 removed in 4 files (`docs/adr/ADR-022.md` 36 and 1, `docs/adr/ADR-019.md` 3 and 3, `docs/adr/ADR-020.md` 1 and 1, `docs/blueprint.md` 9 and 0); pull request 3, 70 added and 10 removed in 6 files (`docs/adr/ADR-024.md` 48 and 0, `docs/blueprint.md` 12 and 0, `docs/adr/ADR-003.md` 1 and 1, `docs/adr/ADR-013.md` 1 and 1, `docs/adr/ADR-019.md` 3 and 3, `docs/adr/ADR-020.md` 5 and 5). Size is reported, not enforced.

## Reading list

```reading-list
base a808d5fdb06533b93767627b0f5cf7da6c8d7db6
change docs/blueprint.md
change docs/traces/K01.md
change docs/adr/ADR-022.md
change docs/adr/ADR-019.md
change docs/adr/ADR-020.md
change docs/adr/ADR-024.md
section docs/blueprint.md lines 1-20
section docs/blueprint.md lines 255-270
section docs/blueprint.md lines 718-740
section docs/blueprint.md lines 900-907
section docs/adr/ADR-022.md lines 1-20
section docs/adr/ADR-022.md lines 43-53
section docs/adr/ADR-022.md lines 64-146
section docs/adr/ADR-019.md lines 20-40
section docs/adr/ADR-020.md lines 17-27
section docs/adr/ADR-003.md lines 13-15
section docs/adr/ADR-013.md lines 17-20
section docs/adr/ADR-023.md lines 1-3
section scripts/docs-rules.mjs lines 1-90
section scripts/startup-bytes.py lines 1-30
section docs/research/kubernetes-kafka-clients.md line 64
section .github/workflows/dotnet-verification.yml lines 130-150
section infra/cluster/aks.tf lines 25-35
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs lines 350-358
section src/Parchwell.LoadGen/Run/Abrupt/B10AbruptCgroup.cs lines 40-52
section results/B10/2026-11-15.md lines 1-90
change docs/adr/ADR-013.md
section infra/ephemeral/identity.tf lines 1-66
section infra/ephemeral/storage.tf lines 26-33
section infra/cluster/aks.tf lines 43-55
section charts/parchwell/templates/jobs.yaml lines 60-64
change docs/adr/ADR-003.md
section docs/adr/ADR-021.md lines 49-58
section docs/adr/ADR-012.md line 25
section docs/adr/ADR-017.md lines 8-15
section docs/traces/C15.md lines 1-37
section charts/parchwell/templates/_consumer.tpl lines 30-75
section src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs lines 99-125
section results/C03/2026-11-19.md line 3
section results/C04/2026-12-06.md lines 11-15
section results/C07/2026-12-09.md line 11
section docs/research/kubernetes-kafka-clients.md lines 36-44
section docs/research/kubernetes-kafka-clients.md lines 85-96
section .github/CODEOWNERS lines 1-6
section scripts/docs-skip-gate.py lines 136-138
section .github/workflows/dotnet-verification.yml lines 15-38
section .github/workflows/dotnet-verification.yml lines 234-262
section .github/workflows/dotnet-verification.yml lines 346-360
section .github/workflows/dotnet-verification.yml lines 421-422
section docs/agents/factory-implementation.md line 36
```
