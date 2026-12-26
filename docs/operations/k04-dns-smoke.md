# K04 DNS smoke

The K04 DNS smoke counts the DNS queries each consumer member sends for the Event Hubs name, on first connection and after a reconnect, with `broker.address.ttl` at 1000 and at 0. It turns on CoreDNS query logging for the whole cluster while it runs, and turns it off afterwards. It is a diagnostic, not a scientific run: it decides no verdict and writes nothing under `results/`.

The smoke has no `expected.yaml` and produces no archive, judge or candidate. Its result lets a later K04 scenario plan choose the reconnect cause and write the expected outcome. Its run IDs start `k04s-`, and its telemetry carries `scenario_id` K04 and configuration C0.

The sequence, the bounds and the evidence file are set by plan k04-dns-smoke of [issue 1023](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1023), revision 3, `items/1023/plan-k04-dns-smoke.md` at commit `c4c0f70204392d9d1174a4ccc95be91067c15694` on branch `claude/1023-plan`, sections 3B.1 to 3B.7. The code is `infra/scripts/phase/k04_dns_smoke.py` and `infra/scripts/phase/coredns_logging.py`. The first extends the [K02 CPU smoke](k02-cpu-smoke.md) module and reuses its trial steps, readiness poll, range read and clock.

## Commands

`phase.py` has four commands, each without an argument: `prepare-k04-dns-smoke`, `run-k04-dns-smoke`, `collect-k04-dns-smoke` and `cleanup-k04-dns-smoke`. `prepare` records scenario K04, phase C0 and configuration C0 with purpose `k04_dns_smoke` and run kind `smoke`. `run` turns query logging on, runs the consumer storage access check, waits for the logs to show a query, then runs the four trials. It saves each trial in the phase state before the next starts. `collect` writes the evidence file from the saved state, also after a failed run. `cleanup` turns query logging off; it reads no phase file.

## Trials and bounds

The subject Job gets the trial's `consumer_reconnect` chart value; the witness keeps the baseline.

| Trial | `broker.address.ttl` (ms) | `connections.max.idle.ms` | Pauses | Pause length (ms) | What it shows |
|---|---:|---:|---:|---:|---|
| 1 | 1000 | 0 | 0 | 0 | Queries for the first connections, with no planned reconnect |
| 2 | 1000 | 10000 | 5 | 20000 | Reconnects after a client idle close, baseline TTL |
| 3 | 0 | 10000 | 5 | 20000 | The same with TTL 0 |
| 4 | 1000 | 0 | 1 | 300000 | Whether a long pause alone makes the connection close |

A trial is the K02 smoke's sequence with three additions: the CoreDNS logs are read just before the first Job is applied and again after the final read, each pod's address is read, and the queries between the two reads are counted. The caps are the K02 smoke's (readiness 300 s, member end 900 s, final read 300 s, run budget 16200 s), with 120 s for the start read, so a trial's worst case is 4530 s. Three trials at their worst case fit the budget after enabling; a fourth would be `run_budget_exhausted`. Enabling is capped at 600 s and the wait for a first query line at 60 s. As in [the K02 smoke](k02-cpu-smoke.md), these figures leave out the wait margins.

## Query logging

`run` needs these `kube-system` permissions, asked with `kubectl auth can-i`: `get`, `create`, `patch` and `delete` on ConfigMaps, `get` and `patch` on Deployments, `list` on pods and `get` on pod logs. It stops, and changes nothing, when one is refused, when the ConfigMap `container-azm-ms-agentconfig` exists (the logs might then be sent to Log Analytics), or when `coredns-custom` holds a key other than `parchwell-k04.override`. Otherwise it writes that key with the value `log`, restarts `coredns`, and waits until no CoreDNS pod is still ending.

While logging is on, CoreDNS logs the queries of every pod in the cluster. The raw logs are read into the job's private directory and are never printed, uploaded or archived.

A trial stops all members' counts, and its `run` exits 1, when `dns_outcome` is not `counted`:

| `dns_outcome` | Cause |
|---|---|
| `coredns_pods_changed` | the CoreDNS pods are not the ones recorded at enable time, or one is ending |
| `coredns_log_truncated` | a log has no `CoreDNS-` version line, or the end read does not begin with the start read |
| `coredns_log_unreadable` | listing the pods or reading a log failed |
| `pod_ip_missing` | the address of a member or of the load generator pod could not be read |
| `pod_ip_shared` | two of those three pods had the same address |

## Turning logging off

`cleanup-k04-dns-smoke` deletes `coredns-custom` when it carries the label `parchwell.io/created-by: k04`, and otherwise removes only the key `parchwell-k04.override`. It restarts `coredns` in every case and exits 0 only when the key is gone and the rollout completed.

If both workflow jobs are lost, or cleanup exits 1 in both, logging can stay on. The sweeper does not turn it off, but it stops the cluster 60 minutes after the dispatch ends. To turn it off by hand, with the cluster running and `kube-system` rights:

```
kubectl -n kube-system get configmap coredns-custom -o yaml
kubectl -n kube-system patch configmap coredns-custom --type=merge -p '{"data":{"parchwell-k04.override":null}}'
kubectl -n kube-system rollout restart deployment/coredns
kubectl -n kube-system rollout status deployment/coredns --timeout=180s
```

## Evidence file

`k04-dns-smoke/k04-dns-smoke.json` is strict JSON with sorted keys. It holds no DNS name and no IP address.

From pull request `k04-run-member` of plan k04-run, a member closes only after one statistics report that follows its window's end, or 20 s.

| Key | Meaning |
|---|---|
| `dialect`, `schema_version`, `run_id`, `source_commit`, `scenario`, `configuration` | `k04_dns_smoke`, 1, and the run's own values |
| `bounds`, `consumer_storage_access` | the caps and trial settings, and the storage check's result |
| `coredns` | the eight `permissions`, `agent_config_present`, `custom_state` (`absent`, `empty`, `ours` or `in_use`), `restart_completed`, `confirmed`, `pod_count`, `image_tags` and `log_bytes`, the largest total size one read of the CoreDNS logs returned |
| `trials[]` | `trial`, `settings`, `outcome`, `reason`, `dns_outcome`, the two Job names, `readiness`, `loadgen` and `members` |

A member holds the K02 smoke's member keys without the resource rows, with the registration keys `cgroup_v2`, `cpu_max`, `memory_max`, `resolv_ndots`, `resolv_search_count` and `resolv_nameserver_count`, and:

- `settings`: `broker_address_ttl` and `connections_max_idle`, as the member's effective settings show them.
- `pauses`: the number of `started` and `ended` pause rows.
- `connections`: `reports`, and `handles`, one per librdkafka broker handle (`source`, `node_id`), with `connects`, `disconnects`, `reconnects` and `last_state`.
- `dns`, null unless `dns_outcome` is `counted`: `event_hubs` and `other` (query totals), `unparsed`, `distinct_search_names`, and `rows` of `class`, `type`, `rcode` and `count`.

`reconnects` counts the `UP` reports whose `disconnects` is higher than in the `UP` report before. Several reconnects between two reports count once, so it is a lower bound. A rise of `disconnects` with no later `UP` report does not count. It is null when a counter is missing or falls, or when `connects` is below `reconnects` + 1.

A query is a member's when its client address is the member's pod address. Its `class` is `absolute` (the namespace host with a trailing dot), `search` (that host followed by a search domain) or `other`; `event_hubs` is `absolute` plus `search`.

Dividing trial 1's `event_hubs` by the sum of its `connects` estimates the queries per resolution. It can understate the cost, because a connection attempt on a handle with no address yet raises `connects` and sends no query.

## Exit status

`run` returns 1 when any trial is not `observed` or any `dns_outcome` is not `counted`. No reconnect, or equal counts in trials 2 and 3, is a finding, not a failure. `reason` of a trial that did not run is a K02 smoke reason or one of `coredns_not_permitted`, `log_agent_configured`, `coredns_custom_in_use`, `coredns_restart_failed`, `coredns_command_failed` (a `kubectl` read or write failed) and `query_logging_not_confirmed`.

## Rehearsal

`PARCHWELL_SCENARIO=K04 python3 infra/scripts/phase/phase.py rehearse` runs `run`, `collect` and `cleanup` against the local broker and an emulated `kube-system`. The pauses, idle closes, reconnects and connection rows are real; every DNS count is synthetic. It is never evidence about K04. See [rehearsal](rehearsal.md).

## Workflow

`.github/workflows/k04-dns-smoke.yml` runs the smoke. It triggers only on `workflow_dispatch`, with one input, `confirm_dns_smoke`, and only on `main`. Its `smoke` job uses the `parchwell-scenarios` environment. It first requires a successful `Rehearsal K04` run of the same commit ([the gate](rehearsal.md#the-gate)). It then runs `prepare`, creates the ephemeral environment, runs `run` and `collect`, uploads the `k04-dns-smoke` artifact, runs `cleanup` and destroys the environment. Its `stop` job runs `cleanup` a second time, on another runner, before it stops the cluster. The second run covers a lost first runner. A dispatch needs an approval or a decision that names it (AGENTS.md hard safety rule 8).

## Offline checks

`infra/scripts/phase/tests/test_coredns_logging.py` and `test_k04_dns_smoke.py` run the modules against stub commands and a fake clock, and `test_rehearsal.py` covers the rehearsal of K04. `infra/scripts/tests/test_k04_dns_smoke_workflow.py` checks that the workflow differs from the K03 producer smoke workflow only as plan section 3C.1 lists.
