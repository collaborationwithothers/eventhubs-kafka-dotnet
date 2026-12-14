# Plan: Kubernetes worker batch design documents (k-batch-docs)

Issue: [#912](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912), child of [#911](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911), split entry 1. Plan name: `k-batch-docs`. This is the contract-grade plan for an ordered set of three pull requests under docs/agents/factory.md "Item lifecycle" step 3 ("Split by scope"): `k01-trace-inventory`, `adr022-amendment-3` and `k03-producer-adr`.

Revision 4. Base: `main` at a808d5fdb06533b93767627b0f5cf7da6c8d7db6. Line numbers below are on that commit. When this revision was written, `main` was at 60689bda8939c80efc0bfa20fc8b081399dd8333; `git diff --stat a808d5fdb06533b93767627b0f5cf7da6c8d7db6 60689bda8939c80efc0bfa20fc8b081399dd8333` lists only `.github/workflows/verifier-c5-coverage-trial.yml`, `docs/operations/verifier-mutation.md` and two files under `tests/Parchwell.Verifier.Tests/Mutation/`, none of which this plan changes or reads.

The three pull requests write the design documents the Kubernetes worker batch needs before any harness work: K01's retype to traced with its write-up and the section 12 notes for K01 to K04; ADR-022 amendment 3 for K02, K03-consumer and K04; and a new ADR-024 for K03's producer subject, which K03-producer, K03-heap and K03-gcmode run on, with the ADR-003, ADR-012, ADR-013, ADR-019 and ADR-020 references each needs. They change only prose, pinned literally in section 3. The issue body makes the ADR text and every protocol sequence, failure name, invalid-run condition and verdict rule Hari's to decide. Hari answered every open point of revision 2 (authority 13) and decided revision 4's four changes (authority 15). Section 11 holds one question that revision 4 found while making those changes.

## Changes since revision 3

Revision 3 is at commit 777cb8a08b39fe5b4412d4ffab0bd99b6fc44ad6. Its [plan check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7689091232) reported one blocking finding, one P2 and two non-blocking findings, and [handoff 7689108804](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7689108804) took them to Hari. Hari's [decision 7713576059](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7713576059) (authority 15) makes "these four changes and nothing else", then one fresh check. They change ADR text, so this revision needs a fresh check.
1. ADR-012 exception (check finding 1; authority 15 point 1). New 3.3.22 adds the decided sentence to ADR-012's decision line (line 17). Section 2 adds `docs/adr/ADR-012.md` to pull request 3's files and drops it from "Must not change"; section 5 states the one ADR-012 sentence; section 6's A2 list and section 14's size add the file. Requirement 11 names 3.3.22, so that A1's mapping covers it. The 3.3.13 approval record, whose literal lists the ADRs that reference ADR-024, now names ADR-012 too, because otherwise that published sentence would be false after 3.3.22.
2. K01 wording (check P2 1; authority 15 point 2). In 3.1.4 the opening paragraph's phrase is replaced with the decided text.
3. Reading list (check non-blocking findings; authority 15 point 3). `docs/agents/pull-requests.md lines 41-84` is replaced by the places the plan cites (lines 7-12 and 51-63; the file has 63 lines), and `docs/agents/factory-planning.md` and `.agents/skills/plan-pr/SKILL.md` are added. The list also adds `docs/adr/ADR-012.md` as a changed file, with the places 3.3.22 and section 11 rest on.
4. Journal writes (authority 15 point 4). ADR-024 "Journal" (3.3.1) now states that every journal write, the `managed_out_of_memory` record included, is serialised through one journal lock, and how the lock allocates nothing. Section 5, "Journal lock", states the design and its basis; section 9 item 6 adds its sources.

Also changed, as bookkeeping of those four: this header, the authority list (authority 15), section 7's refreshed run listing, section 8's A1 and A3 evidence, section 10 (b), and the base note above (`main` moved; no file of this plan changed). Section 11 now holds one new question, which making change 1 exposed: whether ADR-012 line 67 also needs a clause. This revision does not make that change, because authority 15 says "nothing else". Revision 3's changes from revision 2 are listed in revision 3's file at commit 777cb8a08b39fe5b4412d4ffab0bd99b6fc44ad6.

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
11. #911 [decision 7680779863](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680779863) (posted 2026-12-13T21:33:12Z, during this session's drafting, and read at the refresh before the first push): Hari's "Gaps to close before starting the first child". Points 1 to 3 and 8 are for this plan: K03-heap, K03-gcmode and K03-heap's managed out-of-memory ending belong in the producer-subject ADR (point 1); the plan states the producer subject's workload identity and the ADR-003 amendment that grants Data Sender on the dedicated topic, the publisher's Blob container and its readers, and the node pool, with the identity choice under "Open questions for Hari" (point 2); the ADR pins the `producer` container's CPU limit above one core and the run records `GCSettings.IsServerGC` at start (point 3); K03-heap records a managed out-of-memory exception without allocating in the handler, by a pre-allocated marker or a reserved exit code (point 8; authority 13 point 4 replaces this point's wording). Points 4 to 7 go to the item plans. Approves no plan, ADR text, identity change, spend or dispatch.
12. #912 [decision 7680782109](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7680782109): links and adopts authority 11 for this child, for points 1 to 3 and 8.
13. #911 [decision 7688749440](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7688749440) (2026-12-14, Hari's "Yes to all"), answering [handoff 7681488206](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7681488206) on revision 2: the 28 open questions of revision 2's section 11 are answered as recommended (point 1); Hari accepts by name the widening of the `loadgen` identity's scope, with Data Sender on the dedicated K03 topic, the publisher writing to `ledger` with `loadgen`'s existing role, and the pod on the `loadgen` pool (point 2); one K01 verdict pull request is added to #911's split, after pull request 1 merges, under a child issue the control session creates (point 3); the managed out-of-memory ending is decided by exit code 70 in the workflow's pod evidence, not by the `publisher`, replacing the wording of authority 11 point 8 (point 4); check findings 2 to 5 are fixed as the handoff recommends (point 5); findings 6 and 7 are adopted with the check's literal text (point 6). It asks for revision 3 with section 11 `None` and one fresh check, and does not approve the plan, which is reserved to Hari.
14. #912 [decision 7688751460](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7688751460): links and adopts authority 13 for this child.
15. #912 [decision 7713576059](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7713576059) (2026-12-14, Hari's "revision 4 with all four", given in the control session's chat on revision 3's handoff and check): revision 4 makes four changes and nothing else, then gets one fresh plan check: the ADR-012 sentence in pull request 3, with sections 2, 5 and 6 and the size estimate (point 1); the K01 wording (point 2); the reading-list corrections (point 3); and ADR-024 serialising every journal write through one lock or one writer, the handler path allocating nothing, with the plan stating how the lock meets that (point 4). It does not approve the plan, which stays reserved to Hari.

`python3 scripts/decision-log.py --issue 912 --issue 911` exited 0 in this revision's session on 2026-12-14, listing authorities 3 to 15. No decision names a workflow run, so none needs a thumbs-up.

Evidence, not authority: [proposal revision 2](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680483441) and [revision 1](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7679997588); authority 8 point 3 adopts revision 2's K03 narrowing list, and authority 9 adopts its "Proposed split"; nothing else in them is adopted. Also read: #911 [decision request 7680487037](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680487037) and [control action 7680496943](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680496943) (no marker line; not authority). The format example is [#799's plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/527bf169f859b7f01b7abe1f7c1aeb7f42ec55d3/items/799/plan-adr022-amendment-2.md), which produced Amendment 2; the C15 trace (docs/traces/C15.md) is the format example for the K01 write-up.

There is no parent plan: #911 holds a proposal.

Approval route. No standing decision is adopted (authority 9 point 4), and authority 13 reserves the plan to Hari (docs/agents/factory-control.md "Plan approval", reserved item 2), so the plan is approved only by Hari's `## Approval` naming this revision and its commit. Every pull request changes `/docs/` (`.github/CODEOWNERS` line 5), so Hari merges each.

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
- `docs/adr/ADR-012.md`: line 17 (the decision line).
- `docs/adr/ADR-013.md`: lines 17, 18, 19, 20, 25, 26 and 27.
- `docs/adr/ADR-019.md`: lines 22, 24 and 36.
- `docs/adr/ADR-020.md`: lines 19, 20, 24, 25, 26 and 27.
- `docs/blueprint.md`: the ADR index in section 4 (after line 269), one approval record after pull request 2's, and sources S66 to S71 after the last sources row.

Must not change, in every pull request: any other line of those files; every other file under `docs/`, including `docs/adr/ADR-003.md`, `docs/adr/ADR-012.md` and `docs/adr/ADR-013.md` in pull requests 1 and 2, `docs/adr/ADR-017.md`, `docs/adr/ADR-021.md` and `docs/research/`; `README.md` (K01's row stays "Unpublished." until a verdict pull request publishes a result, as C15's did); `AGENTS.md`, `CLAUDE.md`; `src/`, `tests/`, `scenarios/`, `results/`, `infra/`, `charts/`, `scripts/`, `.github/`, `items/`. No inventory row other than K01's changes, and the totals lines stay as they are: a T to D retype keeps an item in "Tested or traced with effort".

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

Kubernetes probes can restart a container that stops making progress, hold other probes back until a startup probe passes, and keep a pod out of rotation until it is ready. This repository does not test probes on its Kafka workers, because its members run as Jobs that Kubernetes never restarts and the gaps in progress a probe would see are already measured. The main finding is that two of those measured gaps, a member waiting 33.336 to 47.791 s for partitions and a member blocked in processing whose partition the other member took over 60.55 to 62.99 s after the block began, are longer than the 20 s in which a liveness probe at its default settings can fail three times in a row.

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
**Amendment 3: K02, K03-consumer and K04.** Under [#911 decisions 7680251244](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680251244), [7680406943](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680406943) and [7680537128](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680537128), adopted on #912 by [decision 7680688569](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7680688569), and [#911 decision 7688749440](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7688749440), adopted on #912 by [decision 7688751460](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7688751460). For repeats of K02, of K03's consumer dispatch (K03-consumer) and of K04, the decision above and "Amendment 1: C18, C06 and C04" apply with the changes below; where they differ, these bullets win for those items. "Amendment 2: C02, C07 and C14" does not apply to them. C03, C10, C01, C18, C06, C04, C02, C07 and C14 are unchanged. K03's producer, heap and GC mode dispatches run on K03's producer subject, not under this ADR.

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
- DNS evidence. In K04 the workflow turns on CoreDNS query logging before the first member of the job starts: it applies a `coredns-custom` ConfigMap in `kube-system` whose override holds `log`, restarts the `coredns` deployment and confirms the restart has completed. It collects every CoreDNS pod's log for the job, and once the job ends, whether it passed or failed, it deletes the ConfigMap and restarts the `coredns` deployment again ([#911 decision 7680251244](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680251244), point 6). The workflow collects the pod IP address of every pod in the K04 job from its pod JSON. The verifier counts a query for a member when the query's client address in the CoreDNS log is that member's pod IP; it compares no CoreDNS log time with a member's own times.
- Reconnects. K04 counts a reconnect when a member's librdkafka statistics show the `disconnects` counter of a broker rising (Fact: S7). K04's item plan names what causes each reconnect. A cause that needs a signal, a process launch or another workflow action not in ADR-020 needs a further amendment.
- Configuration fidelity. In K02 and K03-consumer the subject's limits must match the configuration's and the chart's, and the witness's the chart's. In K04 the subject's effective settings include `broker.address.ttl`, which must match the configuration's; the witness keeps the baseline 1000. Otherwise Amendment 1's "Configuration fidelity" applies.
- Invalid run. These conditions add to Amendment 1's conditions for these items, except that in K03-consumer the OOM ending replaces "with neither configured, a subject instance ... ended without its completion receipt" for a subject that ended with it:
  - a member's limits recorded at start do not match "Configuration fidelity";
  - in K03-consumer, the subject ended without its completion receipt and its pod evidence does not show reason `OOMKilled`; or the witness's pod evidence shows `OOMKilled`;
  - any member's pod evidence shows the pod was evicted from its node;
  - in K04, the workflow did not confirm that query logging was on before the first member started, a CoreDNS pod's log for the job is missing, a member's pod JSON has no pod IP address, or a member's pod IP address was held by any other pod of the job.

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

ADR-022's amendment 3 for K02, K03-consumer and K04, the ADR-019 and ADR-020 references to it, and sources S59 to S65 follow the #911 decisions [7680251244](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680251244), [7680406943](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680406943) and [7680537128](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680537128), adopted on #912 by [decision 7680688569](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7680688569), and [#911 decision 7688749440](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7688749440), adopted on #912 by [decision 7688751460](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7688751460). Hari's merge of its pull request records approval of them.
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

**Decision.** Option 3, under [#911 decisions 7680363449](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680363449), [7680390461](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680390461), [7680406943](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680406943) and [7680537128](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680537128), adopted on #912 by [decision 7680688569](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7680688569), [#911 decision 7680779863](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680779863), adopted on #912 by [decision 7680782109](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7680782109), and [#911 decision 7688749440](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7688749440), adopted on #912 by [decision 7688751460](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7688751460). ADR-021 is unchanged.
- Scope. These bullets apply to repeats of K03-producer, K03-heap and K03-gcmode, the producer-subject dispatches, only. No load generator, start line or consumer member runs in them, so ADR-012's ledger and ADR-013's and ADR-022's classes do not apply. The verifier judges each repeat from the evidence below. Every other scenario keeps ADR-012, ADR-013, ADR-021 and ADR-022 unchanged.
- Pod. Each repeat runs one Job, with `backoffLimit: 0` and `restartPolicy: Never` (ADR-017), whose pod has two containers, `producer` and `publisher`, a shared `emptyDir` volume and `shareProcessNamespace: true`. The `producer` container has the configuration's memory limit and a CPU limit of 2 cores, above one core so that server GC is available (catalogue row K-19). The `publisher` container has fixed CPU and memory limits from the chart that every configuration shares. The pod runs on the `loadgen` node pool, under the `loadgen` workload identity, so both containers run as `loadgen`.
- Topic and roles. The producer sends only to a dedicated topic that the ephemeral layer creates for these dispatches, so no message of these dispatches reaches `document-events` (decision 7680537128, point 2). ADR-003 gives `loadgen` Azure Event Hubs Data Sender on that topic. The publisher writes to the `ledger` container under the repeat's prefix, with the Storage Blob Data Contributor role that `loadgen` holds there (ADR-012); the verifier's and the workflow's existing Storage Blob Data Reader roles on `ledger` let them read it. No other role changes.
- Producer. The producer subject is a .NET worker of this repository. It runs the baseline producer settings and those the configuration names, and the configuration's GC environment variables: in K03-heap `DOTNET_GCHeapHardLimitPercent`, in K03-gcmode `DOTNET_gcServer`. In K03-heap and K03-gcmode the memory limit is K03-producer's lower limit. It produces a synthetic payload of the size its item plan fixes, at the rate the plan fixes, to round-robin partitions, and keeps calling `Produce` on schedule whatever earlier calls returned, until the window ends. It journals a `window_start` record when its window starts.
- Journal. The producer journals on the shared volume under ADR-021 protocol rule 3's discipline: the producing thread appends `prepared` before each `Produce` call, `accepted` after it returns and `synchronous_rejection` with the error code when it throws; delivery callbacks only enqueue to a bounded in-memory queue, and one writer thread appends their `terminal` records with the error code; after each record the producer calls `FileStream.Flush()` before the next record or action. Each record holds the time the producer wrote it. Every journal write, the `managed_out_of_memory` record included, is serialised through one journal lock, so no two records interleave: a writer forms a record's complete bytes before it takes the lock, and holds the lock only while it writes those bytes and calls `FileStream.Flush()`. The lock is a 32-bit integer field that the producer creates at start. A writer takes it by an atomic compare-and-exchange that replaces zero with the writer's managed thread ID, waits by yielding its thread while another thread holds it, and releases it by setting it back to zero, so taking, waiting for and releasing the lock allocate no object (inference). When the `producer` container terminated with reason `OOMKilled`, a torn final record is dropped and the repeat keeps its ending; this replaces, for these dispatches only, ADR-021 protocol rule 3's rule that a torn final record fails eligibility. The journal's first record is a registration record: its pod name, instance ID, effective producer settings, the memory limit it reads from its own cgroup, whether server GC is on, the GC's total available memory and the GC environment variables it read. At the interval its item plan fixes, it appends a memory record: its cgroup's `memory.current`, the GC's heap size, and `msg_cnt` and `msg_size` from its latest statistics report. It also journals each statistics report, within the journal's size limits, as the captured evidence of ADR-019's check 2. At start it prepares the bytes of a `managed_out_of_memory` record and registers a handler for `AppDomain.UnhandledException`. When `OutOfMemoryException` reaches its producing loop, or reaches that handler from any other thread, it takes the journal lock and writes those prepared bytes through the journal stream it already holds, allocating nothing, and exits with exit code 70. If that thread already holds the lock, it writes nothing and exits with exit code 70, because a `finally` block that would have released the lock may not have run before the handler (inference); the journal may then end in a torn record, which makes the repeat invalid. At the end of the window it appends a `window_end` record, disposes its producer without flushing, appends a `producer_end` record and exits 0.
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
  - the publisher did not write its completion receipt, or the published journal or manifest is missing or over its size limits, or its hash or length does not match;
  - the journal has a torn record other than the final record that "Journal" drops, a missing registration record, no `window_start` record, a gap, or a record after `producer_end`;
  - the journal holds a successful `terminal` record for a message whose `prepared` record was written more than a fixed time after the `window_start` record; the K03-producer plan sets that time from its smoke;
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
missing substitutes invalidate the repeat. For K03's producer-subject dispatches, which run no load generator, ADR-024's published journal, its manifest and the publisher's completion receipt take the place of the required receipts, sealed manifest and ledger; a missing one invalidates the repeat.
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

ADR-024, its entry in section 4, the ADR-003, ADR-012, ADR-013, ADR-019 and ADR-020 references to it, and sources S66 to S71 follow the #911 decisions [7680363449](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680363449), [7680390461](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680390461), [7680406943](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680406943) and [7680537128](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680537128), adopted on #912 by [decision 7680688569](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7680688569), [#911 decision 7680779863](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680779863), adopted on #912 by [decision 7680782109](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7680782109), and [#911 decision 7688749440](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7688749440), adopted on #912 by [decision 7688751460](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7688751460). Hari's merge of its pull request records approval of them.
```

#### 3.3.14 Sources S66 to S71 (`docs/blueprint.md`)

Append these rows after the last row of the sources table, the last lines of the file:

```
| S66 | Kubernetes documentation: [Kubelet Configuration (v1beta1)](https://kubernetes.io/docs/reference/config-api/kubelet-config.v1beta1/), kubernetes/website at commit 9ae9a382993e4ff3809b32d7882189455fd7ec24, `content/en/docs/reference/config-api/kubelet-config.v1beta1.md` lines 984 to 994, `singleProcessOOMKill` | read 2026-12-13 |
| S67 | Azure troubleshooting documentation: [Increased memory usage reported in Kubernetes 1.25 or later versions in AKS](https://learn.microsoft.com/en-us/troubleshoot/azure/azure-kubernetes/create-upgrade-delete/aks-increased-memory-usage-cgroup-v2), MicrosoftDocs/SupportArticles-docs at commit 023c03f599c73bfcf4c16da482d74b84c8e603fb, `support/azure/azure-kubernetes/create-upgrade-delete/aks-increased-memory-usage-cgroup-v2.md` line 30 | read 2026-12-13 |
| S68 | librdkafka v2.16.0 [STATISTICS.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md), top-level fields `msg_cnt` and `msg_size` (lines 59 and 60) | tag v2.16.0, read 2026-12-13 |
| S69 | Kubernetes documentation: [Network Policies](https://kubernetes.io/docs/concepts/services-networking/network-policies/), kubernetes/website at commit 9ae9a382993e4ff3809b32d7882189455fd7ec24, `content/en/docs/concepts/services-networking/network-policies.md` lines 59 to 65, 75 to 77 and 470 to 477 | read 2026-12-13 |
| S70 | AKS documentation: [Azure CNI Powered by Cilium](https://learn.microsoft.com/en-us/azure/aks/azure-cni-powered-by-cilium), "Network policy enforcement with Cilium" and "Limitations" | read 2026-12-13 |
| S71 | .NET API documentation: [AppDomain.UnhandledException](https://learn.microsoft.com/en-us/dotnet/api/system.appdomain.unhandledexception), "Remarks" | read 2026-12-13 |
```

#### 3.3.15 ADR-013 start line (`docs/adr/ADR-013.md`)

Replace, once:

```
The step runs the verifier's image with the verifier's identity.
```

with:

```
The step runs the verifier's image with the verifier's identity. K03's producer-subject dispatches run no load generator and record no start line (ADR-024).
```

#### 3.3.16 ADR-013 drain (`docs/adr/ADR-013.md`)

Replace, once:

```
retain normal drain requirements.
```

with:

```
retain normal drain requirements. The producer subject of K03's producer-subject dispatches does not call `Flush`; it disposes its producer without flushing at the end of its window (ADR-024).
```

#### 3.3.17 ADR-013 end line (`docs/adr/ADR-013.md`)

Replace, once:

```
This is the run's end line.
```

with:

```
This is the run's end line. In K03's producer-subject dispatches the verifier records no end line and consumes no partition, so this bullet and the next four do not apply to those dispatches (ADR-024).
```

#### 3.3.18 ADR-013 late-write guard (`docs/adr/ADR-013.md`)

Replace, once:

```
ADR-021 amends this guard and the next two bullets for B10 repeats only.
```

with:

```
ADR-021 amends this guard and the next two bullets for B10 repeats only. This guard does not apply to K03's producer-subject dispatches, whose egress stall makes delivery failures and request timeouts expected; ADR-024 sets their evidence and invalid-repeat conditions.
```

#### 3.3.19 ADR-013 guard capture (`docs/adr/ADR-013.md`)

Replace, once:

```
an accepted journaled probe attempt without a terminal record has no callback status to invent.
```

with:

```
an accepted journaled probe attempt without a terminal record has no callback status to invent. This bullet does not apply to K03's producer-subject dispatches; ADR-024 sets their evidence.
```

#### 3.3.20 ADR-013 broker counters (`docs/adr/ADR-013.md`)

Replace, once:

```
retain the stable-set, expected-broker and post-drain checks above.
```

with:

```
retain the stable-set, expected-broker and post-drain checks above. This bullet's invalidation rules do not apply to K03's producer-subject dispatches, whose producer journals its statistics reports under ADR-024.
```

#### 3.3.21 ADR-020 broker inventory (`docs/adr/ADR-020.md`)

Replace, once:

```
Start-line retains its independent broker inventory.
```

with:

```
Start-line retains its independent broker inventory. K03's producer-subject dispatches run no start line, so no broker inventory is compared for those dispatches (ADR-024).
```

#### 3.3.22 ADR-012 decision line (`docs/adr/ADR-012.md`)

Replace, once:

```
For B10 only, option 5 also applies, through the B10-only exceptions below and ADR-021.
```

with:

```
For B10 only, option 5 also applies, through the B10-only exceptions below and ADR-021. K03's producer-subject dispatches run no load generator and keep no ledger or run manifest; ADR-024 sets their evidence and invalid-repeat conditions, and this ADR's invalid-run conditions do not apply to them.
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
11. WHEN ADR-020 is read THEN it names the publisher's role, the workflow's NetworkPolicy step, the producer-subject repeat's Jobs, its registration, its worker success and the absent broker inventory comparison (3.3.3, 3.3.4, 3.3.6 to 3.3.8, 3.3.21); ADR-013 and ADR-019 name ADR-024's substitutes for the ledger, manifest and producer receipt and its invalid-repeat conditions (3.3.5, 3.3.9); ADR-013's start line, drain, end line, late-write guard, guard capture and broker counter bullets each state that they do not apply to the producer-subject dispatches (3.3.15 to 3.3.20); ADR-003 grants `loadgen` Data Sender on the dedicated topic (3.3.10); ADR-012's decision line states that its invalid-run conditions do not apply to the producer-subject dispatches (3.3.22); and ADR-019 names the producer subject's fidelity (3.3.11, 3.3.12).
12. WHEN the status header is read THEN it records what pull request 3 adds (3.3.13), and S66 to S71 are rows of the sources table (3.3.14).

Every pull request:
13. WHEN any line outside section 2's list for that pull request differs from its base THEN the pull request is out of scope and check A2 fails.
14. WHEN a changed file cites an `S<n>` or `ADR-<NNN>` identifier THEN it is defined (`npm run check:docs`, `docs:undefined-id`).

## 5. Invariants and safety rules

- ADR-022's decision and amendments 1 and 2 are unchanged for C03, C10, C01, C18, C06, C04, C02, C07 and C14; Amendment 3 wins only for K02, K03-consumer and K04. ADR-017 and ADR-021 are unchanged. ADR-012 gains only one sentence, on its decision line, that excepts K03's producer-subject dispatches from its invalid-run conditions (3.3.22), so its rules are unchanged for every other scenario. ADR-013 gains only sentences that except K03's producer-subject dispatches (3.3.9, 3.3.15 to 3.3.20), so its rules are unchanged for every other scenario. ADR-024 cites ADR-021 rule 3's journal discipline without changing B10's scope.
- No verdict, expected outcome or `results/` file changes (AGENTS.md "Verdict integrity").
- No new inventory item (AGENTS.md GOVERNANCE "Scope"). Only K01's row changes, by the retype authority 4 decides.
- No configuration, workflow change, dispatch, smoke or expected outcome is approved by this text (authorities 5, 7, 8 and 9).
- Identity scope widens in one place: pull request 3 (3.3.10) gives the `loadgen` identity Azure Event Hubs Data Sender on the dedicated K03 topic, beside `document-events`. AGENTS.md "Code Review Rules" flag a change that weakens identity scope as P0; Hari accepted this widening by name, for this grant only (authority 13 point 2). The pull request description cites that decision for the P0 finding the cold review and Codex review will raise, and Hari merges it. The text weakens no network exposure or private endpoint configuration: ADR-024's NetworkPolicy narrows one pod's egress for one repeat and is deleted after it.
- ASCII punctuation only, no em or en dashes (AGENTS.md "Writing standards").
- Journal lock (authority 15 point 4; ADR-024 "Journal", 3.3.1). Three writers share the one journal stream: the producing thread, the writer thread for `terminal` records, and the `managed_out_of_memory` path, which runs on the producing thread or, through the `AppDomain.UnhandledException` handler, on any other thread (S71). ADR-024 serialises them through one lock, not one writer thread, because handing the `managed_out_of_memory` record to a writer thread would need that thread to be alive and scheduled after an `OutOfMemoryException`, which nothing guarantees. How the lock meets "allocating nothing":
  - The lock is one 32-bit integer field, created with the journal at start. Taking it is `Interlocked.CompareExchange(ref int, int, int)`, which "Compares two 32-bit signed integers for equality and, if they are equal, replaces the first value, as an atomic operation", with the writer's `Environment.CurrentManagedThreadId`, an `int` ("Gets a unique identifier for the current managed thread"), as the new value and zero as the comparand. Waiting is a loop that calls `Thread.Yield()`, a static method that returns a `bool`. Releasing stores zero. Each of these reads or writes only value types, so no object is allocated; that is inference from the signatures, because the pages do not state allocation (section 9 item 6). ADR-024 labels it inference.
  - A writer forms a record's complete bytes before it takes the lock and holds the lock only for one write of those bytes and one `FileStream.Flush()`, so no record is formed under the lock. The `managed_out_of_memory` bytes are prepared at start, so that path forms nothing.
  - `lock` (`Monitor`) and `System.Threading.Lock` are not used, because no page read states that they allocate nothing when contended, and `Monitor` is re-entrant, so a handler on the thread that holds it would write into the middle of that thread's record.
  - The same-thread case. If an `OutOfMemoryException` escapes a writer while it holds the lock and no code catches it, the `finally` block that releases the lock may not run before the handler: "Whether the `finally` block executes depends on whether the operating system chooses to trigger an exception unwind operation" (section 9 item 6). A handler that waited for its own thread's lock would wait forever, so ADR-024 makes a writer that finds the lock held by its own thread write nothing and exit with code 70. That repeat's journal may end in a torn record; the `producer` container did not end `OOMKilled`, so ADR-024's "Invalid repeat" bullets make it invalid, not misjudged. K03-heap's smoke shows how often it happens, as ADR-024's consequence on the handler already states.
  - A writer on another thread holds the lock only for one write and flush, or exits the process through the same handler, so the waiting path ends.

## 6. Test map

The change is prose; there is no code, so docs/agents/pull-requests.md's predicate coverage does not apply. Each requirement maps to a scripted text check on the pull request's head, against its base (the `main` commit it branches from).

| Requirement | Check | Input | Literal expected value |
|---|---|---|---|
| 1 to 12 | A1 | the pull request's base files and head files | applying that pull request's section 3 edits to the base files by script, with each anchor's stated count asserted, gives the head files byte for byte |
| 13 | A2 | `git diff --name-only origin/main...HEAD` | pull request 1: exactly `docs/blueprint.md`, `docs/traces/K01.md`; pull request 2: exactly `docs/adr/ADR-019.md`, `docs/adr/ADR-020.md`, `docs/adr/ADR-022.md`, `docs/blueprint.md`; pull request 3: exactly `docs/adr/ADR-003.md`, `docs/adr/ADR-012.md`, `docs/adr/ADR-013.md`, `docs/adr/ADR-019.md`, `docs/adr/ADR-020.md`, `docs/adr/ADR-024.md`, `docs/blueprint.md` |
| 14 | A3 | `npm run check:docs` output | no warning in any changed file |
| style | A4 | the changed files | no byte outside printable ASCII, tab and newline in any line the pull request adds |
| 2 | A5 | `docs/traces/K01.md` | every quotation in it, with Markdown links reduced to their text and whitespace collapsed, occurs in the source it cites at the pinned commit |

Existing tests: no test asserts on the wording of these files. `scripts/docs-rules.mjs` reads the blueprint's ADR index and source definitions; A3 runs it. The plan adds no code check, so the plan-pr standing fixture rule (plan rule 2) has no case.

## 7. Deployment assumptions

None for these pull requests: the change is prose, and no deployed component is involved. The ADR text names deployment questions for later children, such as OOM scope on our nodes, Cilium's effect on open connections and the workflow identity's Kubernetes grant; each is stated there as not verified, with the step that settles it, and section 12 lists them. No check here relies on any of them, so plan rule 3 has no case.

Live facts the ADR text states, with the reads made under factory-planning.md "Live facts" on 2026-12-13. On 2026-12-14 revision 3's session, and again revision 4's session, listed the repository's workflow runs (`GET .../actions/runs?per_page=10&event=workflow_dispatch` in revision 4): the newest completed Scenario run is still 49096081010 (the only newer run is 49230523336, "C5 coverage analysis trial", 2026-12-14, which deploys no cluster workload), so no newer record can show these facts and the reads below stand:
- cgroup v2 on the `loadgen` pool. Read: run 43689822806 (Scenario, 2026-11-15, conclusion success), artifact `b10-C1-candidate-43689822806-1` (`GET /repos/{owner}/{repo}/actions/artifacts/14155072618/zip`): `restart_rule.eligible_repeats` 4, repeats 2 to 5 `eligible` with `intended_self_kill`; artifact `b10-C1-pods-43689822806-1` (14154817943): each `loadgen-restart` pod ran on node `aks-loadgen-12846443-vmss000019`. ADR-021 rule 9 and `src/Parchwell.LoadGen/Run/Abrupt/B10AbruptCgroup.cs` line 50 make a readable `memory.events.local`, a cgroup v2 file, a condition of eligibility. ADR-024 states cgroup v2 on the `loadgen` pool as inference from these, as of that run. No record read shows the `workload` pool's cgroup version.
- CoreDNS version on the cluster. Read: the newest completed scenario run, 49096081010 (2026-12-13, success), run logs (`GET .../actions/runs/49096081010/logs`): no line names CoreDNS. Its job log read for job 151050217482 (`GET .../actions/jobs/151050217482/logs`) failed with HTTP 404, `BlobNotFound`. The workflow collects pod JSON for the `parchwell` namespace only, so no record shows `kube-system` images. S65 therefore states that the version is not checked, and section 12 gives the step that reads it.
- The workflow identity's Kubernetes permission. Read: the same run's logs, job `full-C3`: `namespace/parchwell created` at 2026-12-13T12:03:05Z, so the identity could create a namespace, a cluster-scoped object. No record read shows an action in `kube-system` or on a NetworkPolicy. Amendment 3 and ADR-024 therefore rest the grant on Hari's statement (authority 3 point 6), and section 12 gives the reads the K04 and K03-producer plans make.

## 8. Acceptance commands

Run on each pull request's branch before its cold review.

1. A1: a script outside the repository that applies the pull request's section 3 edits to `git show origin/main:<file>` for each file it changes, asserting each anchor count, and compares the result with the head file. Evidence: `identical` for each file. In this revision's session, on 2026-12-14, for revision 4, the same application was run for all three pull requests in sequence in a scratch worktree of the base, with every anchor count asserted; `git diff --cached --shortstat` printed `2 files changed, 64 insertions(+), 2 deletions(-)`, `4 files changed, 49 insertions(+), 5 deletions(-)` and `7 files changed, 79 insertions(+), 18 deletions(-)`, and A4's pattern found no byte outside printable ASCII in any added line.
2. A2: `git fetch origin main && git diff --name-only origin/main...HEAD`. Evidence: the printed list.
3. A3: `npm run check:docs`. Evidence: the summary line and no warning in a changed file. On 2026-12-14, on the base and on each of the three scratch heads of step 1, it reported the same 4 warnings, all in `docs/engineering/documentation-checks.md`, which no pull request changes; for revision 4 it was run again on pull request 3's scratch head, with the same result.
4. A4: `git diff origin/main...HEAD | grep '^+' | LC_ALL=C grep -nP '[^\x09\x20-\x7E]'`. Evidence: no output.
5. A5 (pull request 1 only): a script that extracts each double-quoted span of 8 or more characters from `docs/traces/K01.md` and searches the cited sources, fetched at their pinned commits. Evidence: each quotation found. In this session the same check passed on the 3.1.4 text.
6. Verification gates (docs/agents/pull-requests.md "Verification gates"): step 1 does not apply, because no file under `src/`, `tests/` or the other paths of its last paragraph changes. Step 2, the cold review under rule 8, applies. Step 3, the hosted `.NET verification` check on the final head, runs as section 10 (d) describes.

## 9. Sources

External behaviour (plan rule 1). Tools: `curl` of raw GitHub files at the pinned commit or tag, and `curl` of learn.microsoft.com pages, in this session on 2026-12-13. docs.kernel.org and docs.cilium.io were refused by this session's network; the kernel documentation was read from its source file in torvalds/linux instead, and Cilium's documentation was not read.

1. Kubernetes, kubernetes/website at 9ae9a382993e4ff3809b32d7882189455fd7ec24: `content/en/docs/concepts/workloads/pods/probes.md` lines 33 and 34, 49 and 50, 112 to 119, 195 to 199, 252, 255 and 261 (probe semantics and defaults); `pod-lifecycle.md` line 410 (`Never`); `controllers/job.md` lines 509 and 510 (`backoffLimit`); `controllers/deployment.md` lines 1336 and 1337 (`minReadySeconds`); `configuration/manage-resources-containers.md` lines 43 to 53 and 749 (CPU throttling, OOM kills, `OOMKilled`; becomes S59); `services-networking/dns-pod-service.md` lines 48 to 52 (`options ndots:5`; S63); `reference/config-api/kubelet-config.v1beta1.md` lines 984 to 994 (`singleProcessOOMKill`; S66); `services-networking/network-policies.md` lines 59 to 65 and 75 to 77 (egress isolation, additive allow lists) and 470 to 477 (existing connections; S69). These three ranges were read again on 2026-12-14.
2. Linux, torvalds/linux at e1a93c1918306748a44cba93fdb3acc0cbfc2c68, `Documentation/admin-guide/cgroup-v2.rst` lines 1143 to 1160 (`cpu.stat`), 1328 to 1332 (`memory.current`), 1481 to 1497 (`memory.oom.group`, "together or not at all"), 1537 and 1538 (`oom_kill`). S61.
3. .NET: dotnet/docs at 34066a7c5304546732da4e3b9214a35d72cd0389, `docs/core/runtime-config/garbage-collector.md` lines 100 (workstation default), 106 (`DOTNET_gcServer`), 303 and 343 (heap hard limit and its 75% default in a container), 350 (`DOTNET_GCHeapHardLimitPercent`), 781 (DATAS enabled by default from .NET 9); S62. [Environment.ProcessorCount](https://learn.microsoft.com/en-us/dotnet/api/system.environment.processorcount) "Remarks"; S60. [GCSettings.IsServerGC](https://learn.microsoft.com/en-us/dotnet/api/system.runtime.gcsettings.isservergc) and [GCMemoryInfo.TotalAvailableMemoryBytes](https://learn.microsoft.com/en-us/dotnet/api/system.gcmemoryinfo.totalavailablememorybytes) (the latter is "an implementation-defined fraction of the container's size" in a container, which is why ADR-024 records it only).
4. AKS: [Troubleshoot DNS resolution failures](https://learn.microsoft.com/en-us/azure/aks/coredns-troubleshoot), "Enable DNS query logging" (`coredns-custom`, `log.override`, rolling restart, "Kubernetes configures pod DNS settings with ndots: 5"), and [Customize CoreDNS](https://learn.microsoft.com/en-us/azure/aks/coredns-custom); S64. [Azure CNI Powered by Cilium](https://learn.microsoft.com/en-us/azure/aks/azure-cni-powered-by-cilium), "Cilium enforces network policies to allow or deny traffic between pods" and "Network policies can't use ipBlock to allow access to node or pod IPs"; S70. MicrosoftDocs/SupportArticles-docs at 023c03f599c73bfcf4c16da482d74b84c8e603fb, `support/azure/azure-kubernetes/create-upgrade-delete/aks-increased-memory-usage-cgroup-v2.md` line 30 (cgroup v2 default for Kubernetes 1.25 on AKS); S67.
5. CoreDNS v1.12.1 `plugin/log/README.md` lines 21, 66 and 88 (`{remote}` is the client's IP address, in the default format); S65. The CoreDNS version on our cluster is not checked; S65 states it.
6. .NET [AppDomain.UnhandledException](https://learn.microsoft.com/en-us/dotnet/api/system.appdomain.unhandledexception) "Remarks": the event lets the application log the exception "before the system default handler reports the exception to the user and terminates the application", and "Handlers might be invoked multiple times if exceptions are thrown from different threads"; S71. For the journal lock (section 5), read with `curl` on 2026-12-14: [Interlocked.CompareExchange](https://learn.microsoft.com/en-us/dotnet/api/system.threading.interlocked.compareexchange?view=net-10.0), overload `CompareExchange(Int32, Int32, Int32)`; [Environment.CurrentManagedThreadId](https://learn.microsoft.com/en-us/dotnet/api/system.environment.currentmanagedthreadid?view=net-10.0); [Thread.Yield](https://learn.microsoft.com/en-us/dotnet/api/system.threading.thread.yield?view=net-10.0) ("Causes the calling thread to yield execution to another thread that is ready to run on the current processor"); and dotnet/docs at 6ff12e49ff2e6d47251d415bcd904f9f7ed3962f, `docs/csharp/language-reference/statements/exception-handling-statements.md` line 162 (whether a `finally` block runs). None of these pages states whether the call allocates. These sources back the plan's reasoning, not ADR text: ADR-024 labels the two statements that rest on them as inference, so no blueprint source row is added.
7. librdkafka v2.16.0: `CONFIGURATION.md` lines 32 (`broker.address.ttl`), 142 (`queued.max.messages.kbytes`), 165 (`queue.buffering.max.kbytes`) and 192 (`message.timeout.ms`), already S6; `STATISTICS.md` lines 59 and 60 (`msg_cnt`, `msg_size`); S68. `STATISTICS.md` line 111, `disconnects`, "Number of disconnects (triggered by broker, network, load-balancer, etc.)", read 2026-12-14; the blueprint's S7 is librdkafka STATISTICS.md (`docs/blueprint.md` line 852), which Amendment 3 cites for it.

Repository, at a808d5fdb06533b93767627b0f5cf7da6c8d7db6:

8. `docs/adr/ADR-022.md` lines 16, 49, 64 to 105 (Amendment 1) and 107 to 146 (Amendment 2); `docs/adr/ADR-019.md` lines 22, 24 and 36; `docs/adr/ADR-020.md` lines 19, 20 and 27; `docs/adr/ADR-021.md` protocol rules 3 and 9 (lines 51 and 57); `docs/adr/ADR-012.md` line 25; `docs/adr/ADR-017.md` lines 8 and 15; `docs/blueprint.md` lines 4, 16 to 20, 263 to 269, 725 to 738 and 905 to 907.
9. `charts/parchwell/templates/_consumer.tpl` lines 33, 45, 47 and 73 to 74: `backoffLimit: 0`, `restartPolicy: Never`, `shareProcessNamespace: true`, CPU limit `1500m`, memory limit `4Gi`; `git grep -i -E 'livenessProbe|readinessProbe|startupProbe' -- charts` finds nothing, and `git grep -i -E 'healthcheck|MapHealth|AddHealthChecks' -- src` finds nothing.
10. `docs/adr/ADR-003.md` line 13 (`loadgen` Data Sender on `document-events` only); `infra/ephemeral/identity.tf` lines 6, 7, 13 and 60 to 66 (`loadgen` Data Sender on `document-events`, `loadgen` Contributor and verifier Reader on `ledger`, workflow Reader on `ledger` among others); `infra/ephemeral/storage.tf` line 27 (`ledger`); `infra/cluster/aks.tf` lines 43 to 55 (`workload` and tainted `loadgen` pools, one `Standard_D4ds_v5` node each); `charts/parchwell/templates/jobs.yaml` lines 62 and 63 (the `loadgen` role's pods run on the `loadgen` pool); `docs/research/kubernetes-kafka-clients.md` line 44 (K-19: server GC is unavailable on one core). `src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` line 101 (`message.timeout.ms` 300000) and lines 121 to 124 (producer queue limits tagged K03).
11. `results/C03/2026-11-19.md` line 3; `results/C04/2026-12-06.md` lines 11 and 15; `results/C07/2026-12-09.md` line 11; `docs/research/kubernetes-kafka-clients.md` lines 36 to 44, 64 and 85 to 96.
12. `.github/CODEOWNERS` line 5; `scripts/docs-rules.mjs`; `scripts/docs-skip-gate.py` lines 136 to 138; `.github/workflows/dotnet-verification.yml` lines 15 to 38, 234 to 237 and 346 to 360, 421 and 422.
13. `docs/adr/ADR-013.md` lines 17 to 27 (start line, drain, receipts, end line, late-write guard, guard capture, broker counters); `docs/adr/ADR-019.md` lines 22 and 25; `docs/adr/ADR-020.md` lines 24 to 27; `infra/cluster/aks.tf` line 30 (`network_dataplane = "cilium"`, `network_policy = "cilium"`); `src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs` line 355 (`Task.Delay`); `src/Parchwell.LoadGen/Run/Abrupt/B10AbruptCgroup.cs` line 50 (`memory.events.local`); `results/B10/2026-11-15.md` lines 55 to 59 and 88 (4 eligible repeats).

The "20 s" in the K01 write-up is arithmetic on the cited defaults, (3 - 1) x 10 s, computed by script; it is labelled inference in the write-up.

## 10. Plan-check questions (factory-planning.md "Item lifecycle step 1")

(a) Steps whose effort scales with a number unknown at planning time: none. Each pull request changes pinned places in at most six files.

(b) Where the plan is stricter than, or goes beyond, its authority. There is no parent plan. The decisions settle the K01 retype and its three untested parts, the K02, K03 and K04 untested lists, subject-only limits, the CoreDNS capture route, the producer subject's two-container shape, dedicated topic, stall route and ADR route, but no ADR or blueprint text. So every design point in 3.1.2, 3.1.4, 3.2 and 3.3 that the decisions do not settle was carried in the literal text as the recommended answer, asked in revision 2's section 11, and answered as recommended by authority 13. The sentences revision 3 added carry out authority 13 points 5 and 6. Revision 4's literals are authority 15's: the ADR-012 sentence and the K01 phrase are its text; the journal-lock sentences carry out its point 4, and the plan states the mechanism (section 5) because that point asks it to. The one point the lock design adds beyond point 4's words, that a writer which finds the lock held by its own thread writes nothing and exits with code 70, follows from the requirement that the handler allocate nothing and finish; it makes such a repeat invalid, never a different ending. The 3.3.13 approval record names ADR-012 so that it stays true. Section 11 asks the one point these changes leave open.

(c) Tests or checks that depend on code, data or behaviour neither on `main` nor in these pull requests: none. Every check in section 6 reads only base and head text and the pinned sources, and A3 runs `scripts/docs-rules.mjs` on `main`. The ADR text describes behaviour that later children implement and test.

(d) Routes. The goal is reached when each pull request merges; no later step on `main` must accept the prose. The routes are each pull request's required status checks, `.NET verification`, `Lifecycle verification` and `Codex review gate` (docs/agents/factory-implementation.md line 36), all in `.github/workflows/dotnet-verification.yml` at a808d5fdb06533b93767627b0f5cf7da6c8d7db6, and the script of acceptance command 3:
- Docs skip gate: `scripts/docs-skip-gate.py` lines 136 to 138 classify a path under `docs/` ending `.md`, outside `docs/operations/workflows/`, as documentation, so every changed file makes the change docs-only.
- `.NET verification` (workflow lines 234 to 237 onward): its test, image and build-file jobs are skipped when `docs_only` is `true` (lines 38, 133 and 150), and the job runs with `if: always()`. Its always-run steps run script tests and `scripts/startup-bytes.py check`, which measures startup reads, not these files; on the scratch head of pull request 3 that check printed `startup-bytes: PASS 15 cells`.
- `Lifecycle verification` (lines 346 to 360): requires a passing scope gate and reports a docs-only skip.
- `Codex review gate` (lines 421 and 422): judges Codex's review, which is a judgement, not a route.
- `npm run check:docs`: `scripts/docs-rules.mjs` requires every `S<n>` and `ADR-<NNN>` in prose to be defined. Pull request 2 defines S59 to S65 before its text cites them; pull request 3 defines ADR-024 in the section 4 index and S66 to S71; Amendment 3 names no ADR-024, so pull request 2 needs no identifier from pull request 3. The scratch runs in section 8 showed no warning in a changed file.

(e) Inputs of checks the plan defines. These pull requests add no code. The ADR text does state rules that later verifiers implement; each later plan answers this question for its own checks. The inputs the text fixes, and their sources:
- Amendment 3, subject-limit fidelity: the limits each member reads from its cgroup (from the data) against the configuration's limit (the scenario file, fixed independently) and the chart's (the chart). The expected value never comes from the member's own record.
- Amendment 3, K04 TTL fidelity: the subject's effective settings (from the data) against the configuration and the baseline (independent).
- Amendment 3, OOM ending and its invalid-run bullet: the termination reason in the workflow's pod JSON (independent of the member's record) and the absence of a completion receipt (from the record).
- Amendment 3, DNS attribution: client addresses from the CoreDNS logs and pod IPs from the workflow's pod JSON of every pod in the job, two sources independent of the members; no time is compared across clocks. A member's pod IP held by any other pod of the job, member or not, makes the run invalid, so a start-line or verifier pod's queries cannot be counted for a member (check finding 4 of revision 2).
- Amendment 3, eviction: pod JSON (independent).
- ADR-024, endings: journal records (from the data) and the `producer` container's termination reason and exit code from pod JSON (independent). The exit code 70 is fixed by the ADR, not read from the data.
- ADR-024, fidelity: the registration record (from the data) against the configuration and baseline (independent).
- ADR-024, invalid repeat: the published hash and length against the manifest; the publisher's own `oom_kill` counts; pod JSON for termination and eviction; the workflow's own record that it applied and deleted the policy; and, for `after_warmup`, a successful warm-up terminal in the journal. No journal time is compared with a workflow time.
- ADR-024, torn final record: whether a torn final record is dropped is selected by the `producer` container's termination reason in the workflow's pod JSON, not by the journal; a journal cannot excuse its own torn record.
- ADR-024, stall held: the `window_start`, `prepared` and successful `terminal` records and their times (from the data, all on the producer's one clock) against a fixed time that the K03-producer plan sets from its smoke (independent). A journal with no `window_start` record is invalid, so a journal cannot escape the rule by omitting the record it is measured from.
None of these selects its rule or its expected values from the data it judges.

## 11. Open questions for Hari

1. ADR-012's closing consequences after 3.3.22. ADR-012 line 66 ends "no other scenario gains an exception", and line 67 starts "Ordinary terminal classes and all non-B10 rules remain unchanged." Authority 15 point 1 adds, on line 17, that ADR-012's invalid-run conditions do not apply to K03's producer-subject dispatches, and says revision 4 makes "nothing else", so this revision leaves lines 66 and 67 as they are. Line 66's sentence is about the multi-producer restart exception that ADR-021 gives B10, so the new sentence does not contradict it. Line 67's first sentence is general: read alone, it says every non-B10 rule of ADR-012 is unchanged, while 3.3.22 removes ADR-012's invalid-run conditions for one non-B10 case. This is the same class as revision 3's check finding 1, two ADR sentences that disagree on their face; the verifier's route is not affected, because 3.3.5 already makes ADR-024's conditions its source for these dispatches.
   - Recommended: pull request 3 also replaces, once, in `docs/adr/ADR-012.md`, `Ordinary terminal classes and all non-B10 rules remain unchanged.` with `Ordinary terminal classes and all non-B10 rules remain unchanged, except that this ADR's invalid-run conditions do not apply to K03's producer-subject dispatches (ADR-024).` The anchor occurs once at a808d5fdb06533b93767627b0f5cf7da6c8d7db6. This changes ADR text, so it needs a revision 5 and a fresh check (`plan-pr` skill step 5). Pull request 3's ADR-012 count becomes 2 added and 2 removed lines (estimate, from the two sentences, 2026-12-14).
   - Alternative: no change. The line 17 sentence comes first, is explicit and names ADR-024. Hari's `## Approval` of this revision, saying so, answers this question without a revision.

Revision 2's 28 questions are answered as recommended (authority 13 point 1), and the literal text in section 3 carries each answer. The questions, with the recommendation and alternative for each, are in [revision 2's file](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/f7a2fe82cfce1de9cd035b4a661fca3b075442ce/items/912/plan-k-batch-docs.md), section 11. Authority 15 settles revision 3's check finding 1, its P2 1 and its non-blocking findings; question 1 above is new in this revision.

## 12. Deferred work

Every item is outside these pull requests and needs no action before they merge.

| Item | On the verdict path? | Responsible step | Stage and prerequisites | Completion evidence | Gate it blocks |
|---|---|---|---|---|---|
| K01 verdict pull request (added to #911's split by authority 13 point 3) | Yes, for K01 | A child of #911 that the #911 control session creates | After pull request 1 merges | A `verdict` pull request with `results/K01/` and the README row, merged by Hari | K01's publication |
| OOM scope on our nodes and publisher survival | Yes, for K03-producer, K03-heap and K03-gcmode | K03-producer's smoke, before its plan is approved (factory-planning.md step 1, live infrastructure) | After pull request 3 merges and K03-producer's harness exists | The smoke's pod evidence and the publisher's published journal | K03-producer plan approval |
| Whether Cilium ends open connections on policy change, which picks the stall mode | Yes, for the same | The same smoke | The same | Journal delivery terminals and `Local_QueueFull` timing | The same |
| The workflow identity's Kubernetes permission in `kube-system` and for NetworkPolicy | Yes, for K04 and K03-producer | The K04 and K03-producer plans read it from a run record (factory-planning.md "Live facts") | Before each plan relies on it | The run or job record cited in the plan | Those plans' approval |
| CoreDNS version and log format on our cluster | Yes, for K04 | The K04 plan or its smoke | Before the K04 verifier joins queries | A CoreDNS log line from the cluster | K04 plan approval |
| Rehearsal support for limits, two containers, NetworkPolicy and CoreDNS | Yes, for each dispatch | Each item plan | Before its first dispatch (#736) | The rehearsal runner's source and a passing rehearsal | Each dispatch |
| Lower limits, rate and payload | Yes | Each item's smoke | Before its plan fixes expected outcomes (authority 3 point 5) | The smoke's measurements | Each plan's approval |
| The fixed time of ADR-024's stall-held condition | Yes, for K03-producer, K03-heap and K03-gcmode | K03-producer's smoke and plan (authority 13 point 5) | After pull request 3 merges and K03-producer's harness exists | The smoke's journal: the time from `window_start` to the last successful `terminal` | K03-producer plan approval |

## 13. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it would need to change any literal in section 3, any requirement or the file scope, when an anchor does not occur the stated number of times on its pull request's base, or when a check in section 6 cannot pass on the pinned text.

## 14. Size estimate

Estimate, 2026-12-14, from applying the section 3 literals of revision 4 to the base in sequence by script in a scratch worktree and reading `git diff --numstat`: pull request 1, 64 added and 2 removed lines in 2 files (`docs/blueprint.md` 10 and 2, `docs/traces/K01.md` 54 and 0); pull request 2, 49 added and 5 removed in 4 files (`docs/adr/ADR-022.md` 36 and 1, `docs/adr/ADR-019.md` 3 and 3, `docs/adr/ADR-020.md` 1 and 1, `docs/blueprint.md` 9 and 0); pull request 3, 79 added and 18 removed in 7 files (`docs/adr/ADR-024.md` 49 and 0, `docs/blueprint.md` 12 and 0, `docs/adr/ADR-003.md` 1 and 1, `docs/adr/ADR-012.md` 1 and 1, `docs/adr/ADR-013.md` 7 and 7, `docs/adr/ADR-019.md` 3 and 3, `docs/adr/ADR-020.md` 6 and 6). Size is reported, not enforced.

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
section docs/adr/ADR-013.md lines 21-28
section docs/adr/ADR-020.md lines 24-27
section docs/blueprint.md line 852
section README.md lines 75-80
section docs/agents/factory.md lines 115-130
section docs/agents/factory-control.md lines 13-25
section docs/agents/pull-requests.md lines 7-12
section docs/agents/pull-requests.md lines 51-63
section docs/agents/factory-planning.md lines 7-9
section .agents/skills/plan-pr/SKILL.md lines 29-44
change docs/adr/ADR-012.md
section docs/adr/ADR-012.md lines 15-19
section docs/adr/ADR-012.md lines 43-56
section docs/adr/ADR-012.md lines 66-67
section scripts/decision-log.py lines 1-40
```
