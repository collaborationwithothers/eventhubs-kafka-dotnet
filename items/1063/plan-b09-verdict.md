Revision: 2

Changes since revision 1 (`24676a1bb72630accab5b241176208e4f6d3d50e`), for [plan check 8147393236](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1063#issuecomment-8147393236):

- Finding 1: the report no longer says that only two values are unavailable in A01's evidence. It names the two that an evidence pack must hold, and points to A01's list of other outputs that were not retained. Q1 says which two it asks about.
- Finding 2: the report no longer says that the producer count and `request.timeout.ms` are in A01's two files.
- Finding 3: Q1 still waits for Hari.
- Section 13 (d) names `npm run check:docs`.

Findings 1 and 2 change published wording, so this revision gets a new check.

# b09-verdict: B09 report and proposed verdict from A01's final run

This plan covers one pull request, `b09-verdict`, labelled `verdict`. It publishes a report for B09 that rests on A01's committed result, and it proposes the verdict `untestable`. Nothing runs, and the verdict, the wording and the merge are Hari's (AGENTS.md "Verdict integrity").

Base commit: `main` at `03018d5b32483dd1dfa92b47d0f33dddd1443693`. Every repository citation is read at that commit unless another is named. Plan branch: `claude/1063-plan`.

## 1. Goal and authority

Goal. After the merge, `results/B09/<UTC-DATE>.md` and the B09 row of README.md publish what this project can and cannot state about B09.

The issue's `Outcome`:

> A published result for B09 says what this project can and cannot state about a producer whose throttle delay exceeds `request.timeout.ms`, based on A01's final run.

The issue's `Acceptance criteria`. The issue lists them as bullets; the numbers are this plan's.

> 1. The result cites A01's final run and #155's family decision, and names no new Azure run.
> 2. Every number in the result traces to that run's evidence or to a cited source.
> 3. The result says plainly that no throttled produce request was observed, and that the Policy Violation case was therefore not reached.
> 4. The result does not present the missing throttle sample as a measured zero, and claims no throttling limit.
> 5. The result does not depend on a reader opening an artifact that expires on 2027-01-23.
> 6. A01's published result and expected outcome are unchanged.
> 7. Hari has approved the verdict.

Criteria 1 to 6 are met by R1 to R5. Criterion 7 is met by Hari's approval of the pull request.

Authority, in creation order:

1. The `Outcome` and `Acceptance criteria` of issue #1063.
2. [Decision 8147202810](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1063#issuecomment-8147202810) on #1063. It adopts, as far as they concern B09:
   - [#155 decision 6442094735](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/155#issuecomment-6442094735), point 1 (the throttling family is parked) and point 2 (one family decision that each plan cites; "B09 may cite A01's final run (40227770436) as its evidence, with no new run");
   - [#1061 decision 8143867528](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8143867528), point 1 (B09 is in the batch);
   - [#1061 decision 8147126914](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8147126914), point 1 (B09 is first, with its own child issue).

The [proposal](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/155#issuecomment-6441522179) that decision 6442094735 answers offered, under its decision 2, (a) "Each item's own plan and expected.yaml" or (b) "One family decision on this issue that each plan cites". Hari chose (b). This plan therefore adds no `scenarios/B09/expected.yaml`.

Implementation may not start until Hari has applied `ready-for-agent` to #1061 (decision 8147202810). On 2026-12-28 `GET issues/1061/events` listed no such label event.

## 2. Scope

Files allowed to change:

- `results/B09/<UTC-DATE>.md` (new)
- `README.md`, the B09 row only

`<UTC-DATE>` is the UTC day the report is written, as `YYYY-MM-DD`.

Paths that must not change: `results/A01/`, `scenarios/`, `docs/`, `src/`, `tests/`, `infra/`, `scripts/`, `.github/`, every other row of README.md, and every other path.

## 3. External contracts

### 3.1 The report

The report is exactly this text, with two substitutions:

- `<DECISION>` becomes the comment ID of Hari's answer to Q1 on #1063.
- `<COMMENT-KIND>` becomes `decision` or `approval`, matching that comment's heading.

````markdown
# B09: produce throttling was not reached

B09 asks what a producer sees when Event Hubs delays a produce request for longer than `request.timeout.ms`. This project did not reach that case: A01's final run observed no throttled produce request, so the documented Policy Violation response was not reached either. The proposed verdict is `untestable`; this report claims neither a throttling limit nor a measured zero delay.

Proposed verdict: `untestable`.

## What Microsoft documents

The [Kafka troubleshooting guide](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-troubleshooting-guide), section "Server Busy exception" (page dated 2025-03-06, read 2026-12-28), says that Event Hubs delays Kafka requests when it throttles, and returns the delay as `throttle_time_ms` in the produce or fetch response. It adds that if a produce request's delay exceeds `request.timeout.ms`, "Event Hubs returns Policy Violation error code".

## Basis

- Inventory: [docs/blueprint.md](../../docs/blueprint.md) section 12 "Frozen inventory", row B09, type T.
- Evidence: [A01's report](../A01/2026-10-25.md) and its [committed result data](../A01/2026-10-25.json), from [final run 40227770436](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/40227770436). Every measured value below is in those two files; the producer count and `request.timeout.ms` have their own links. No workflow artifact is needed to check this report.
- Authority: [#155 decision 6442094735](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/155#issuecomment-6442094735) parks the throttling items and lets B09 cite A01's final run with no new run. [#1063 decision 8147202810](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1063#issuecomment-8147202810) adopts it for B09.

No run was made for B09.

## What A01's final run shows

The workload is synthetic. Each repeat had one producer ([#138 decision 6384660536](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/138#issuecomment-6384660536), point 2). It used the baseline configuration, in which `request.timeout.ms` is 60000 ([baseline at the run's source commit](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/fa417d783e833ad222ab5173978433448e4aefbe/docs/operations/kafka-baseline.md)). The namespace was Premium with 1 processing unit in UK South.

- All 5 repeats were complete and valid. The highest load stage offered 1800 messages per second for 60 seconds in each repeat, and all 108000 messages of that stage were delivered.
- No repeat has a positive throttle sample. The recorded maximum throttle delay is null, which is absent evidence and not a measured zero.
- The run recorded no error code and no request timeout, so it holds no Policy Violation error.

## What this project can and cannot state

It can state that this load, from one producer on one processing unit, produced no positive throttle sample in five valid repeats.

It cannot state:

- at what load Event Hubs starts to throttle a producer, or whether this load was near that point;
- that the throttle delay was zero;
- whether Event Hubs returns Policy Violation when a delay exceeds `request.timeout.ms`, or what a Confluent.Kafka producer reports then;
- that Microsoft's description is right or wrong.

A throttled run might still not settle the third point. A01's [expected outcome](../../scenarios/A01/expected.yaml) records that the pinned client cannot attribute a Policy Violation to its own throttle delay.

## Evidence pack

B09 has no scenario definition, expected outcome or result data of its own. A01's files hold the scenario, the expected outcome, the results and validity of each repeat, the message counts, the versions and the environment. The message counts belong to A01 and are not B09 findings.

Two values that an evidence pack must hold are unavailable in A01's evidence, and unavailable is not zero:

- The broker connection count of each client. Publishing without it is a deviation from [ADR-019](../../docs/adr/ADR-019.md) check 2.
- The Confluent.Kafka runtime version. The recorded librdkafka version is 2.16.0.

A01's report lists further verifier outputs that were not retained, under "Retained verifier-output limits". One is the literal configuration comparison, so the pass of the producer configuration check is inferred there from the usable probe observations.

Hari accepted this form of evidence pack, without the broker connection count and the Confluent.Kafka runtime version, for B09 in [<COMMENT-KIND> <DECISION>](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1063#issuecomment-<DECISION>). The checks on the verifier behind A01's result, and their limits, are in A01's report under "Mutation publication gate" and "Correction note, 2026-11-03".
````

### 3.2 README.md, the B09 row

The row at line 27 is now:

```text
| B09 | Produce throttling | Unpublished. | - | [Inventory](docs/blueprint.md#frozen-inventory) |
```

It becomes exactly this, with `<UTC-DATE>` substituted:

```text
| B09 | Produce throttling | Not reached: A01's final run observed no throttled produce request, so the Policy Violation response to a delay beyond `request.timeout.ms` was not reached. The missing throttle sample is not a measured zero, and no throttling limit is claimed. | untestable | [Report](results/B09/<UTC-DATE>.md) |
```

### 3.3 The pull request

It carries the label `verdict`. Its description links this plan, Hari's approval, the answer to Q1 and the report.

## 4. Requirements

- R1. WHEN the pull request is opened, THEN the report equals 3.1 byte for byte after the substitutions, with one trailing newline.
- R2. WHEN the pull request is opened, THEN README.md differs from its merge base only in the B09 row, and that row equals 3.2 after the substitution.
- R3. WHEN a run value stated in the report is compared with `results/A01/2026-10-25.json`, THEN they agree: the values are those section 6 lists.
- R4. WHEN the diff is listed, THEN it holds exactly the two files of section 2, so A01's result and expected outcome are unchanged.
- R5. WHEN the report is searched, THEN it holds no link to a workflow artifact and no placeholder.
- R6. WHEN Q1 has no recorded answer, or an answer that differs from the recommended one, THEN the implementer stops and hands off, because the last section of the report would be false.
- R7. WHEN `results/A01/` or `scenarios/A01/` on `main` differs from the base commit, THEN the implementer reads the change and stops if it contradicts the report.

## 5. Invariants and safety rules

- No workflow is dispatched, no Azure resource is used, and no new run is named.
- No expected outcome, verdict or existing result file is edited.
- The report is never published with a null or missing value written as zero.
- Only Hari approves the verdict and merges: both files are on Hari-only paths (docs/agents/factory-implementation.md "Ruleset", patterns `/results/` and `/*.md`).

## 6. Test map

The pull request changes no code, so it adds no test. Each requirement is shown by the script in section 8.

| Requirement | Check in section 8 | Literal expected values |
|---|---|---|
| R1 | `R1` compares the report with 3.1 | equal |
| R2 | `R2` compares README.md with its merge-base copy | one line changed, the B09 row |
| R3 | `R3` reads A01's JSON | run `40227770436`; source `fa417d783e833ad222ab5173978433448e4aefbe`; 5 repeats, each `complete_valid`, usable and not qualifying; stage `ramp1800` with 1800 per second, 60 seconds, 108000 delivered and 0 failed in each; `max_throttle_ms` null; `error_codes` empty; `request_timeout_increment` 0; librdkafka `2.16.0`; Confluent.Kafka null; region `uksouth`; SKU `Premium`; 1 PU; broker count `unavailable` |
| R4 | `R4` lists the changed paths | the two paths of section 2 |
| R5 | `R5` searches the report | no `/artifacts/`, `<DECISION>`, `<COMMENT-KIND>` or `<UTC-DATE>` |
| R6 | Read of the comments on #1063 before implementation | a recognized answer to Q1 |
| R7 | `git diff --quiet 03018d5b32483dd1dfa92b47d0f33dddd1443693 origin/main -- results/A01 scenarios/A01` | exit 0, or the diff is read |

## 7. Deployment assumptions

None. The plan deploys nothing and relies on no behaviour of a running service.

Live facts, each read on 2026-12-28 through the GitHub REST API:

- `GET actions/artifacts/12613440446`: `expired` false, `expires_at` 2027-01-23T19:48:27Z.
- `GET actions/artifacts/12613440446/zip`: the ZIP's SHA-256 equals the listed digest, and `candidate.json` has the SHA-256 that A01's report states. A script compared it with `candidate_projection` in `results/A01/2026-10-25.json` and found no difference. The committed file therefore holds the whole candidate, and the report stays checkable after the artifact expires.

## 8. Acceptance commands

Run from the repository root with the report and the README change committed. Fetch the plan branch first. `PLAN` is the approved plan commit, `DATE` the report's date, `KIND` and `ID` the substitutions of 3.1.

```bash
git fetch origin main claude/1063-plan
PLAN=<approved commit> DATE=<UTC-DATE> KIND=<decision or approval> ID=<comment ID> python3 -I - <<'PY'
import json, os, subprocess
def git(*a): return subprocess.run(("git",) + a, check=True, capture_output=True, text=True).stdout
plan, date, kind, cid = (os.environ[k] for k in ("PLAN", "DATE", "KIND", "ID"))
path = f"results/B09/{date}.md"
base = git("merge-base", "origin/main", "HEAD").strip()
text = git("show", f"{plan}:items/1063/plan-b09-verdict.md")
want = text.split("````markdown\n", 1)[1].split("````\n", 1)[0].replace("<COMMENT-KIND>", kind).replace("<DECISION>", cid)
report = git("show", f"HEAD:{path}")
assert kind in ("decision", "approval") and cid.isdigit() and report == want, "R1"
row = next(l for l in text.split("\n") if l.startswith("| B09 |") and "| untestable |" in l).replace("<UTC-DATE>", date)
old, new = (git("show", f"{r}:README.md").split("\n") for r in (base, "HEAD"))
diff = [(a, b) for a, b in zip(old, new) if a != b]
assert len(old) == len(new) and len(diff) == 1 and diff[0][0].startswith("| B09 |") and diff[0][1] == row, "R2"
d = json.loads(git("show", "HEAD:results/A01/2026-10-25.json"))
c, p = d["candidate_projection"], d["publication"]
assert (p["sources"]["workflow_run_id"], c["source_commit"]) == (40227770436, "fa417d783e833ad222ab5173978433448e4aefbe"), "R3 run"
assert len(c["repeats"]) == 5, "R3 repeats"
for r in c["repeats"]:
    o, s = r["probe_observation"], {x["id"]: x for x in r["workload_observation"]["stages"]}["ramp1800"]
    assert r["status"] == "complete_valid" and o["usable"] is True and o["qualifying"] is False, "R3 repeat"
    assert (s["offered_attempts_per_second"], s["duration_seconds"], s["delivered_observations"], s["failed_observations"]) == (1800, 60, 108000, 0), "R3 stage"
g, v, e = c["diagnostics"], c["versions"], p["environment"]
assert g["max_throttle_ms"] is None and g["error_codes"] == [] and g["request_timeout_increment"] == 0, "R3 diagnostics"
assert v["librdkafka"] == "2.16.0" and v["confluent_kafka"] is None, "R3 versions"
assert (e["region"], e["event_hubs_sku"], e["pu_count"]) == ("uksouth", "Premium", 1), "R3 environment"
assert d["broker_count_supplement"]["status"] == "unavailable", "R3 broker count"
assert sorted(git("diff", "--name-only", base, "HEAD").split()) == ["README.md", path], "R4"
assert not any(t in report for t in ("/artifacts/", "<DECISION>", "<COMMENT-KIND>", "<UTC-DATE>")), "R5"
assert report.isascii() and row.isascii(), "ASCII"
print("b09-verdict: all checks passed")
PY
git diff --quiet 03018d5b32483dd1dfa92b47d0f33dddd1443693 origin/main -- results/A01 scenarios/A01; echo "A01 changed: $?"
npm ci --ignore-scripts && npm run check:docs
```

Evidence each must produce:

- The script prints `b09-verdict: all checks passed` and exits 0.
- `A01 changed: 0`. Otherwise R7 applies.
- `check:docs` completes, with no warning for `results/B09/` or for the B09 row.
- The required checks `.NET verification`, `Lifecycle verification` and `Codex review gate` pass on the final head.

A cold review or Codex review may flag the new file under `results/`. The verdict step requires it, so docs/agents/pull-requests.md rule 8, third paragraph, applies: list the finding in the description and leave the merge to Hari.

## 9. Sources

- Microsoft, [Kafka troubleshooting guide](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-troubleshooting-guide), "Server Busy exception": page metadata `ms.date` 2025-03-06, fetched from learn.microsoft.com with `curl` on 2026-12-28. It states: "In Kafka, incoming messages are delay before being acknowledged while outgoing message will see delayed delivery. The delay length is returned in milliseconds as throttle_time_ms in the produce/fetch response." and "If produce request's delay exceeds request time-out( request.timeout.ms ), Event Hubs returns Policy Violation error code." The page names no tier and no load at which throttling starts.
- `results/A01/2026-10-25.md` and `results/A01/2026-10-25.json`.
- `scenarios/A01/scenario.yaml`: the probe ran configuration `C0`, which has no override. `scenarios/A01/expected.yaml`: `not_tested.H1`, and `absent_throttle_sample: not_a_measured_zero`.
- `docs/operations/kafka-baseline.md` line 39 at `fa417d783e833ad222ab5173978433448e4aefbe`, read through the contents API: producer `request.timeout.ms` is `60000`.
- [Decision 6384660536](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/138#issuecomment-6384660536) point 2: A01 keeps one producer per repeat.
- [Decision 6408210957](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/196#issuecomment-6408210957): the broker-count deviation "applies to this first A01 publication only". [Decision 6403319185](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/196#issuecomment-6403319185): "The A01 publication" may report the runtime version as unavailable.

## 10. Open questions for Hari

**Q1. May B09's evidence pack be this report plus links to A01's committed files, without the broker connection count and the Confluent.Kafka runtime version?**

Q1 asks about these two values because the evidence pack rules require them. A01's report lists other outputs that were not retained, but no pack rule asks for those.

Why it is open:

- docs/agents/factory-scenarios.md "Evidence pack" says every verdict pull request contains a scenario definition, an expected outcome and result data under `results/<ID>/`. Its exception for items where nothing runs covers type D items. B09 is type T (docs/blueprint.md line 636). Decision 6442094735 lets B09 cite A01's run, but does not mention the pack's files.
- ADR-019 check 2 requires the broker connection count in every evidence pack. A01's count is unavailable and cannot be recovered. Decision 6408210957 accepted that for A01's first publication only. Decision 6403319185 on the missing Confluent.Kafka runtime version also names only the A01 publication.

Options:

- (a) Yes to both, for B09 only. Recommended. The verdict rests on the absence of a positive throttle sample, and neither missing value touches that. A copy of A01's data under `results/B09/` would add a second source for the same run.
- (b) Require a B09 JSON file that copies A01's values. This needs a plan revision, and the two missing values would still need acceptance.
- (c) Reclassify B09 to type D through an inventory amendment. This needs a docs/blueprint.md change and a write-up under `docs/traces/`.

The verdict word and the published wording in section 3 are proposals. Hari decides them on the pull request, not here.

## 11. Deferred work

None.

## 12. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope, and in the cases of R6 and R7.

## 13. Plan-check answers

- (a) Work sized at runtime: none.
- (b) Stricter or broader than the authority: the README row is not named by the issue. It is included because README.md lists every item's published state, and the row would otherwise still say "Unpublished". Nothing else is broader. The report does not say that Policy Violation is untestable in general, only that this project did not reach it.
- (c) Tests that depend on data outside `main` and the pull request: the acceptance script reads the approved plan commit from the plan branch. Everything else it reads is on `main`.
- (d) Routes, read at the base commit:
  - `Docs skip gate`: `scripts/docs-skip-gate.py` lines 136 to 138 do not list `results/`, so the pull request takes the full path. It is not rejected.
  - `.NET verification`: G2 reads only `tests/Parchwell.Verifier*` (`scripts/check-verifier-tests.py` lines 148 to 150). G5 reads only `tests/` (`path_class` in `scripts/check-tests.py`). G4 returns 0 when no build file changed (`check` in `scripts/build-file-gate.py`). G3 compares three mutation data files and the Verifier test project (rules R1 to R10 in `scripts/mutation-gate-inputs.py`). The remaining jobs build and test code that this pull request does not change.
  - Mutation acceptance: `input_maps` in `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` selects neither `results/` nor README.md, and docs/agents/factory-scenarios.md "Evidence pack" names `results/` as not a mutation input. No mutation run is needed.
  - `Lifecycle verification`: a job of `.github/workflows/dotnet-verification.yml` that tests infrastructure code this pull request does not change.
  - `npm run check:docs`, run in section 8: `scripts/check-docs.mjs` sets `frail: false`, so warnings alone exit 0. It is not a required check.
  - Precedent for all required checks: [pull request 910](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/910) changed only README.md and two reports under `results/`. Its required checks succeeded on head `e10622f0342ec0bfd2efd67a34d5c932485589a2`, and Hari merged it (`GET pulls/910` and `GET commits/<head>/check-runs`, read 2026-12-28).
  - `Codex review gate` depends on a review outcome, so it is not a route.
- (e) Inputs of checks the plan defines: `none`. The script in section 8 is an acceptance command.
- (f) Rule text moved out of a startup file: `none`.

## 14. Size estimate

Estimate, 2026-12-28: 2 files and about 60 changed lines. Basis: the text in section 3.

## Reading list

```reading-list
base 03018d5b32483dd1dfa92b47d0f33dddd1443693
change results/B09/<UTC-DATE>.md
change README.md
section README.md line 27
section results/A01/2026-10-25.md heading Repeat outcomes
section results/A01/2026-10-25.md heading Diagnostics, versions and environment
section results/A01/2026-10-25.md heading Evidence limits and retention
section results/A01/2026-10-25.md heading Retained verifier-output limits
section results/A01/2026-10-25.md heading Correction note, 2026-11-03
section results/A01/2026-10-25.json lines 1-574
section scenarios/A01/scenario.yaml lines 1-37
section scenarios/A01/expected.yaml lines 1-37
section docs/blueprint.md lines 636-636
section docs/operations/kafka-baseline.md lines 39-39
section AGENTS.md heading Verdict integrity
section docs/agents/factory-scenarios.md heading Evidence pack
section docs/agents/factory-implementation.md heading Ruleset
section docs/agents/pull-requests.md heading Rules
section docs/adr/ADR-019.md lines 25-25
section scripts/docs-skip-gate.py symbol is_allowlisted_doc
section scripts/check-docs.mjs lines 30-39
section scripts/check-verifier-tests.py symbol in_scope
section scripts/check-tests.py symbol path_class
section scripts/build-file-gate.py symbol check
section scripts/mutation-gate-inputs.py lines 20-60
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol input_maps
section .github/workflows/dotnet-verification.yml lines 10-45
```
