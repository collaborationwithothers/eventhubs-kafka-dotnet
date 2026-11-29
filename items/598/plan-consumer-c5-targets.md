# Plan: consumer verifier files as C5 mutation targets (#598)

Issue: [#598](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/598). Plan name: `consumer-c5-targets`, an ordered set of three pull requests under docs/agents/factory.md "Item lifecycle" step 3 "Split by scope", plus one conditional pull request (section 2). This is the contract-grade plan for that set.

Revision 5. Base: `main` at `874261c787e427ea010f5e30fbb40691284c15e7`. File paths and line numbers are on the base unless a line says otherwise. Paths under `src/Parchwell.Verifier/` are written relative to that folder where the C5 tables write them that way.

The consumer verifier code behind the published C03, C10 and C01 verdicts is not mutation-tested today. This plan adds three consumer verifier files as C5 mutation targets, measures their new shards on hosted runners before merge, and records their survivors after a passing paired run on `main`. Since revision 4, `main` has added a fast mutation suite (issue 602): publication runs use it, but a full-suite campaign must also complete before each publication, and the full suite takes about 2.7 times as long per shard. So this revision measures the new shards in full-suite mode, which needs Hari's answer to one open question (section 11).

## 1. Goal and authority

Goal: a passing paired C5 mutation run, with `suite: fast`, on one `main` commit whose population includes the consumer judgement, consumer phase evidence and consumer repeat extension files, within the 4,200-second paired limit, with every survivor in those files recorded as a finding; and new shards sized so that a `suite: full` campaign on the same layout can also complete.

Authorities on #598, in creation order (factory.md "Item lifecycle" step 3):

1. Issue body (updated 2026-11-29T15:54:58Z). Scope: decide which consumer verifier files become C5 targets, "At least the two above" (`VerifyRun/Consumer/Judgement/ConsumerJudgement.cs`, `Judge/ConsumerPhaseEvidence.cs`), checking "the other files under `VerifyRun/Consumer/` and `Judge/` that the consumer verdicts depend on"; size and qualify the shards before merge as #494 did; keep the paired acceptance within 4,200 s and state the added time as an estimate; "Any new jobs need a capacity decision from Hari." Constraints: `tests/Parchwell.Verifier.Tests/**`, `.github/workflows/` and `docs/` are protected; "Surviving mutants in the new targets are findings to record, not a reason to loosen a threshold or a test."
2. [Decision 7184606967](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/598#issuecomment-7184606967): a Claude planning session writes this plan under `plan-pr` and gets a fresh check; open questions, "including any job-capacity or time-limit change, go to Hari"; no standing approval; protected-path merges stay with Hari.
3. [Decision 7184653835](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/598#issuecomment-7184653835), which supersedes point 2's approval route: point 1, the `ready-for-agent` label approves the plan revision whose newest fresh check states "Blocking findings: none" and whose open questions read None, and the control session records that approval with the revision and commit; point 2, every open question goes to Hari before approval, including "any added mutation jobs beyond the 178 coordinator and 146 companion capacities, any change to the 4,200-second limit, and any threshold or test-set change"; point 3, implementing tool Claude Code; protected-path merges stay with Hari.
4. [Decision 7185528103](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/598#issuecomment-7185528103), Hari's answer "All recommended" to [handoff 7185304016](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/598#issuecomment-7185304016) on revision 2: point 1, the three targets of 3.1, `Judge/JudgeHandler.cs` not added, the Common consumer codec and reader to a separate issue; point 2, up to 40 added companion jobs, companion capacity 146 + N with N fixed by hosted sizing, coordinator 178, the 4,200-second limit unchanged; point 3, deployment assumption D1 accepted by name; point 4, F4 option (a) with the handoff's acceptance line verbatim; point 5, the handoff's section 6 text verbatim.
5. [Decision 7185831322](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/598#issuecomment-7185831322), Hari's "yes, with 15 minutes" on [handoff 7185803183](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/598#issuecomment-7185803183): point 1, condition 8 replaced by the handoff's literal text, R12's citation to the runbook's version 2 rules, the `unaccounted_inputs` test row, and the third check's P2 marked `apply in implementation`; point 2 amends decision 7185528103 point 4 with a CI fallback: PR B may raise the `.NET verification` job's `timeout-minutes` from 10 to 15, and stops above 15 minutes; point 3, a hosted sizing measurement of a new shard above its ceiling, such as the `ReasonNames` declaration, stops and hands off, and nothing else is pre-approved.
6. [Decision 7185890964](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/598#issuecomment-7185890964): #598 paused pending #599; decision 7184653835's approval route suspended.
7. [Decision 7258469144](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/598#issuecomment-7258469144), 2026-11-29: point 1, the pause ends, #599 is closed, and the approval route of decision 7184653835 applies again; point 2, revision 4 is not approved, because `main` moved the plan's files, including all three targets, both C5 mutation workflows, the runbook, `c5_runtime.py`, `c5_campaign.py`, `c5_workflow.py`, the qualification JSON and their tests, and #602 added the fast suite; point 3, a Claude planning session writes revision 5 of this file on `claude/598-plan`, rebased on current `main`, keeping the scope of decision 7185528103 and the CI limit of decision 7185831322, carrying the revision 4 check's P2 marked `apply in implementation`, with one fresh check, and every open question to Hari; point 4, implementing tool Claude Code, protected-path merges with Hari.

No parent item, no split approved earlier. The only plan comment on the issue is this plan's. Candidate: the whole issue.

Sources on #494, not adopted as authority on #598: [decision 7060787313](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/494#issuecomment-7060787313) (at most 178 coordinator and 146 companion mutation jobs; diagnostic deadlines 2,650 s inner, 2,700 s outer, 50 minutes per job); [decision 7145295306](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/494#issuecomment-7145295306) (paired limit 4,200 s, measured "from the earlier run's creation ... through the last completion, including aggregation"; 2,700-second per-shard command ceiling and 50-minute hosted job limit unchanged); the [#494 completion](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/494#issuecomment-7155038729); [#474 control action 6925864409](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/474#issuecomment-6925864409), the follow-up this issue replaces.

Sources on #602, not adopted as authority on #598:
- [Decision 7224014847](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/602#issuecomment-7224014847) point 5: publication acceptance runs use the fast suite.
- [Decision 7256902057](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/602#issuecomment-7256902057), confirmed by thumbs-up, now in the runbook as "Full-suite check before publication" (docs/operations/verifier-mutation.md lines 402 to 414): before each publication whose evidence includes a verifier mutation result, a `suite: full` paired campaign runs on the acceptance commit, and `prove` must report `equivalent` on a complete campaign; an incomplete campaign holds the publication and goes to Hari (item 4).
- [Decision 7243369776](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/602#issuecomment-7243369776) point 2: the sizing workflow on `main` is a fixed diagnostic that a new layout must re-pin, and the #602 re-layout (its plan's deferred item D3) is not yet planned.
- The approved #602 plan, deferred item D4 ([plan r6](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/836becf757324fdd83e409a5e74bb5ddcbabcb36/items/602/plan-fast-suite.md), line 386), said #598's sizing "needs the D3 layout". Decision 7258469144 point 3 directs this revision on the current layout. This plan does not wait for D3; section 11 states the consequence for D3.

## 2. Scope and pull requests

PR A and PR B touch protected paths (`.github/CODEOWNERS` line 7 `/.*/`, and `Parchwell.Verifier*/`). PR C touches only `docs/operations/`, which the ruleset excludes; the issue body's constraint still sends it to Hari. No agent merges any of them.

**PR A, `consumer-c5-sizing-pin`** (branch `claude/598-consumer-c5-sizing-pin`). Files:
- `.github/workflows/verifier-c5-sizing.yml`: the `source_sha` default (line 10), the pinned source check (line 164), the `matrix.include` rows (lines 24 to 137) and, under Q1 option (a), the `local-shard` command (lines 193 to 196) gains `--suite full`. Nothing else.
- `docs/operations/workflows/verifier-c5-sizing.yml.txt`: byte-identical to the workflow (AGENTS.md hard safety rule 8).
- `docs/operations/verifier-c5-sizing.md`: the opening section names the new pin, the new selection count, the suite measured and this issue; the previous pin moves to an "Earlier" section, as for the earlier repairs in that file.

**PR A2, `consumer-c5-sizing-pin-2`** (branch `claude/598-consumer-c5-sizing-pin-2`). Conditional: only when requirement R6 needs a second sizing pass. Same three files and rules as PR A.

**PR B, `consumer-c5-qualification`** (branch `claude/598-consumer-c5-qualification`). Files:
- `tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py`: `TARGETS` (line 27) and `PRIMARY_CUTS` (line 59) only.
- `tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json`: the `mutate` list only.
- `.github/workflows/verifier-c5-mutation-companion.yml`: new `matrix.include` rows only.
- `.github/workflows/dotnet-verification.yml`: line 125 `timeout-minutes: 10` to `15`, only under section 8 command 6's fallback (decision 7185831322 point 2), and any committed copy of it.
- `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py`: `CAMPAIGN_LIMITS` (line 327), the additive-target bridge of section 3.4 and, under Q1 option (a), the `local-shard` suite option of section 3.7.
- `tests/Parchwell.Verifier.Tests/Mutation/test_c5_workflow.py`, `test_c5_runtime.py`: the pins and tests of section 6.
- `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`.
- `docs/operations/verifier-mutation.md`: a new section "Issue 598 consumer targets" after "Issue 359 batching target" (line 7859), and the capacity sentence at line 63.

**PR C, `consumer-c5-survivor-record`** (branch `claude/598-consumer-c5-survivor-record`). File: `docs/operations/verifier-mutation.md`, the "Issue 598 consumer targets" section only.

Paths that must not change in any of these pull requests: every file under `src/`; every C# test file under `tests/`, including `tests/Parchwell.Verifier.Tests/Component/MutationExcluded/`; `tests/Parchwell.Verifier.Tests/Mutation/c5-fast-suite-excluded.json`; `.github/workflows/verifier-c5-mutation.yml` (the coordinator); `tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py` (its raw hash is pinned as `CAMPAIGN_VALIDATOR_PIN`, `c5_runtime.py` line 362); `c5_equivalence.py`; `scenarios/`, `results/`, every `expected.yaml`; `tests/Parchwell.Verifier.Tests/stryker-config.json`; every workflow trigger.

Order: PR A, its dispatch, PR A2 and its dispatch only if needed, then PR B, the acceptance pair, then PR C. Each pull request is reviewable and passes its required checks on its own: PR A and PR A2 change no file that `c5_runtime.py check` treats as a mutation input (`input_maps`, `c5_runtime.py` lines 523 onward, selects no sizing workflow; the four selected files under `Mutation/` are `c5_campaign.py`, `c5_projection.py`, `c5_workflow.py` and `stryker-c5-config.json`, by script over the qualification JSON's `shared_inputs`), and PR C changes documentation only.

## 3. External contracts

### 3.1 Target set

The new C5 targets, in this order, appended after `verify-run-handler` in `TARGETS` and after `VerifyRun/VerifyRunHandler.cs` in the `mutate` list:

| Key | Path |
|---|---|
| `consumer-judgement` | `VerifyRun/Consumer/Judgement/ConsumerJudgement.cs` |
| `consumer-phase-evidence` | `Judge/ConsumerPhaseEvidence.cs` |
| `consumer-repeat-extension` | `VerifyRun/Consumer/ConsumerRepeatExtension.cs` |

The set is Hari's decision ([decision 7185528103](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/598#issuecomment-7185528103) point 1). The basis for each file, from a reader report checked against the cited lines at the base:
- `ConsumerJudgement.cs` (257 lines) produces every consumer field the three verdicts read: the repeat status (line 87), `counts` (lines 99 to 110), `membership` for C03 (`Membership`, lines 148 to 179), `reassignment` for C01 (`Reassignment`, lines 227 to 234) and `subject_commit_coverage` for C10 (`SubjectCommitCoverage`, lines 239 to 249). Since revision 4 it also judges the C18 stop ending (lines 50 to 55, 84, 92, 113, and the members `StopEndingValid` to `StopReassignment`, lines 180 to 226).
- `ConsumerPhaseEvidence.cs` (314 lines) decides which consumer block the judge accepts (`ConsumerEvidenceRules.Read`, lines 81 to 123) and builds the phase consumer status (`ConsumerPhaseJudge.Evaluate`, lines 286 to 313).
- `ConsumerRepeatExtension.cs` (62 lines) maps snapshot read errors to `consumer_start_assignment_invalid` (line 44) and `consumer_record_unavailable` (line 49), and gates the offset read on the deadline (lines 56 to 59).

Checked and not proposed (unchanged since revision 4; the diffs of these files from `46a58ddd` to the base are empty):
- `Judge/JudgeHandler.cs`: about 15 of its 494 lines are consumer logic (lines 47 to 48, 258 to 268, 400 to 405, 426 to 427); the rest is producer and B10 judging.
- `VerifyRun/Consumer/Offsets/ConsumerCommittedOffsetReader.cs`: I/O around librdkafka; its public constructor (lines 25 to 33) is reached only through dependency injection (`Program.cs` line 198).
- `VerifyRun/Consumer/IRepeatResultExtension.cs`, `VerifyRun/Consumer/Offsets/ConsumerOffsetRead.cs`, `Judge/PhaseCandidate.cs`: declarations only.
- `Common/Consumer/ConsumerArtifactCodec.cs` and `ConsumerArtifactReader.cs`: section 10a.

### 3.2 Shards, cuts and placement

- Each new target with count above 1 has explicit `PRIMARY_CUTS`, so it gets a `-crossing` shard (`c5_workflow.py` `build_parts`, line 268). A count-1 target has one shard named after its key.
- Cuts are UTF-16 offsets that never fall inside a `static readonly` declaration (`c5_workflow.py` `STATIC_FIELD`, line 311, and the member-level region function at line 659). `ConsumerPhaseEvidence.cs` has such declarations at lines 29 to 36 (`ReasonNames`), 38 (`ProjectedNames`) and 40 to 44 (`MembershipNames`), and `ConsumerJudgement.cs` at line 19 (`JsonOptions`). `ConsumerRepeatExtension.cs` has none. Each mutant inside them runs as its own isolated Stryker invocation, an estimated 127 s each (docs/operations/verifier-mutation.md, "Issue 340 static-field isolation", line 300, estimate dated 2026-11-03). The implementer places cuts so that these declarations sit in primaries whose isolated time fits requirement R4, using static-only primaries where needed, as `single-action-configuration-p2` and `-p15` already are (qualification JSON, `main_mutants` 0).
- `ConsumerPhaseEvidence.cs` uses `[GeneratedRegex]` (line 55), which no current target does. The hosted sizing (R5 to R7) shows how Stryker treats it; a sizing job that fails on it is handled under R6.
- `COHORTS` (line 284) and every other runner byte outside `TARGETS` and `PRIMARY_CUTS` stay unchanged. Only those two literals are masked from the runner's execution hash (`execution_runner`, `c5_runtime.py` lines 397 to 406), so the runner's recorded hash, and with it `SUITE_RUNNER_PAIR`, stays as it is. `execution_workflow` (line 411) drops the `matrix.include` rows, so the companion's recorded hash and `SUITE_COMPANION_PAIR` stay too.
- All new shards go to the companion workflow, appended after `b10-final-registrations-crossing` (line 317), in `workflow.SHARDS` order. The coordinator matrix stays at exactly its 178 rows.
- `CAMPAIGN_LIMITS` becomes `{WORKFLOW: 178, COMPANION_WORKFLOW: 146 + N}`, where N is the number of new shards, with N at most 40 ([decision 7185528103](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/598#issuecomment-7185528103) point 2). The companion therefore has at most 186 jobs, under GitHub's limit of "a maximum of 256 jobs per workflow run" (https://docs.github.com/en/actions/reference/limits, read 2026-11-26).

### 3.3 Sizing workflow (PR A and PR A2)

- Triggers stay `workflow_dispatch` only, and both main-only guards stay (lines 17 and 163). Timeouts stay: job 50 minutes, outer `2690s` with `--kill-after=10s`, inner `--timeout 2650`.
- `source_sha` default and the line-164 literal both become S, the full SHA of the measurement source commit of requirement R2.
- The matrix rows are exactly the new shards, each `shard`, `target` and `target_sha256`, where `target_sha256` is the SHA-256 of the target's bytes at S. In PR A2 the rows are exactly the selections that R6 names.
- Under Q1 option (a), the `local-shard` command line passes `--suite full` as its last argument, after `--timeout 2650`. Under option (b) the command line is unchanged.

### 3.4 Additive-target bridge (`c5_runtime.py check`)

A new pinned route in `c5_runtime.py`. Two constants pin it: `CONSUMER_TARGETS_PRIOR`, the full SHA of the `main` commit M that S is built on, and the three keys of 3.1. The bridge is active only when the head's `TARGETS` contains all three keys. A head with some but not all of them gets today's routes unchanged. For each shard whose target is not one of the new targets, the bridge accepts the shard's existing proof only when all of these hold. A failure of conditions 1 to 7 adds `missing_measurement`. A failure of condition 8 adds `unaccounted_inputs`, through the existing assessment check (`provenance_errors`, `c5_runtime.py` line 1814 onward):

1. The shard's proof is valid under the routes `validate` applies with M as the head and the qualification JSON committed at M as the ledger. At the base, `check --head 874261c787e427ea010f5e30fbb40691284c15e7` returns `qualified` (measured, 3.4 evidence below).
2. The shard's record under `targets`, and its `timing_evidence` entry, equal those at M after canonical JSON encoding, and so does the record's `source_sha256` and `evidence`.
3. The head's `TARGETS` equals M's `TARGETS` followed by exactly the 3.1 keys, in that order. The head's `PRIMARY_CUTS` equals M's plus entries for new keys only.
4. The head's `stryker-c5-config.json` equals M's with exactly the 3.1 paths appended to `mutate`.
5. The coordinator matrix equals M's. The companion matrix equals M's rows followed by exactly the new shards in `workflow.SHARDS` order.
6. `CAMPAIGN_LIMITS` is 178 for the coordinator and 146 plus the number of new shards for the companion.
7. Every byte of the runner (`c5_workflow.py`) outside `TARGETS` and `PRIMARY_CUTS`, of the campaign validator (`c5_campaign.py`), of the coordinator workflow, and of the companion workflow outside its `matrix.include` rows equals M's. The shard's generated `shard_config` equals M's.
8. Each retained timing context's assessments differ from M's only by: (i) for each 3.1 path, `shared_inputs['src/Parchwell.Verifier/<path>'] = {basis, current_sha256: null}` where the context's measured `shared_inputs` holds the path, and removal of that path's existing `shared_inputs` assessment where it does not; (ii) `target_sources['<path>'] = {basis, current_sha256: <head hash>}` for each 3.1 path; (iii) `shared_inputs['tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json'] = {basis, current_sha256: <head hash>}`, which the bridge accepts for this nonrenewable path only when condition 4 holds; (iv) ordinary version 2 assessments of renewable inputs that changed after M. Each `basis` is a nonempty list of strings citing this plan and decision 7185528103.

The new shards qualify through the existing measured route, with timing contexts whose `source_commit` is S (docs/operations/verifier-mutation.md, "Committed-tree configuration equivalence", line 109). The bridge adds no reason name and changes no existing route. It computes the proofs at M once per checker process and reuses them for every retained shard (decision 7185528103 point 4).

Condition 8 against the base ledger, by script on 2026-11-29. The qualification JSON has 7 timing contexts. In each of them `assessments.shared_inputs` already holds an assessment of all three 3.1 paths, because `main` changed the three sources after the contexts were measured. Five contexts (`0f2fecad`, `18bf0e22`, `294be65b`, `ca93c502`, `e8a7302b`) measured all three paths and the config at `9b67e2df...`, which is the base hash; (i) therefore replaces each of their three existing assessments with a `null` one. Two contexts (`d700bd78`, `e15cd682`) measured none of the three paths and the config at `08dc4239...`, and assess the config at `9b67e2df...`; (i) removes their three path assessments, and (iii) replaces their config assessment.

Evidence that the bridge is needed. Measured in the revision 1 planning session on 2026-11-26 at the earlier base `46a58ddd`, and not repeated at this base: on a local scratch commit that added two of the 3.1 targets, the unchanged `validate` rejected 137 existing shards with `missing_measurement`, 7 with `invalid_estimate` and 1 with `layout_mismatch`, while every existing shard's generated `shard_config` was unchanged. The cause is that the pinned routes compare the head with pinned trees through `same_timing_layout`, which requires equal targets (`old_targets == new_targets`, `c5_runtime.py` lines 1106 to 1118 at this base). That comparison is unchanged at this base: issue 602 added only the `SUITE_PAIRS` exceptions for the runner and both workflows. So the inference that an additive target still breaks the pinned routes holds at this base; it is an inference from the code, not a new measurement. Baseline measured at this base on 2026-11-29: `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --head 874261c787e427ea010f5e30fbb40691284c15e7 --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` on a full-history clone returned `"status": "qualified"`, 0 reasons and 170 assessed inputs, in 31.6 s on a 4-core container.

### 3.5 Unchanged values

The per-shard `budget_seconds` stays 2700. `BUDGET = 4200` (`c5_campaign.py` line 18) stays. Break 60, coverage analysis `off`, the mutation-only C# test population (`ParchwellVerifierMutationOnly=true`, `c5_workflow.py` line 330), the fast-suite list (`c5-fast-suite-excluded.json`, 12 methods), the `suite` modes, and every existing shard and target stay. The plan changes no threshold and no test set (decision 7184653835 point 2).

### 3.6 Runbook text (PR B)

The "Issue 598 consumer targets" section states: the 3.1 targets and their shard names; N; S and the sizing run IDs; the suite the sizing measured; the bridge's conditions in one paragraph that cites this plan; and the capacity decision 7185528103 point 2. Line 63's capacity sentence changes to the new companion limit, citing that decision. PR C appends the survivor table of R11.

### 3.7 `local-shard` suite option (PR B, under Q1 option (a) only)

`c5_runtime.py local-shard` gains `--suite`, with choices `fast` and `full` and default `fast`. With `full`, every Stryker process the command starts, including isolated cohort invocations, runs with the environment of `workflow.suite_overrides('full')`, and the receipt's `environment_overrides` equals that dictionary. With `fast` or no flag, the command line, child environment and receipt are as on the base (`environment_overrides` equal to `workflow.OVERRIDES`). An unknown value is rejected by the argument parser (exit status 2). No other option, check or receipt field changes. The runner (`c5_workflow.py`) is not changed for this: its existing `suite_overrides` and suite state serve the option. `c5_runtime.py` is not a mutation timing input (it is not in the qualification JSON's `shared_inputs`, by script), so this change touches no timing proof.

## 4. Requirements

R1. WHEN the implementer prepares cuts, THEN it may run, in its own Linux workspace on S-candidate commits, at most 6 `c5_runtime.py local-shard` invocations of new shards, each with `--timeout` at most 2700, in the suite of Q1's answer (`full` under option (a)). Exhaustion action: push -wip and hand off to the next session. The local receipts are diagnostic only and are not qualification evidence.

R2. WHEN the cuts are chosen, THEN the implementer commits S on M: `TARGETS`, `PRIMARY_CUTS`, `mutate`, the companion rows and `CAMPAIGN_LIMITS` exactly as in 3.1 and 3.2, with N at most 40, and under Q1 option (a) the `local-shard` option of 3.7 with its tests. It pushes S to `claude/598-consumer-c5-qualification-wip` and verifies S through the commit API. WHEN N would exceed 40, THEN it stops and hands off to Hari with the measured mutant counts.

R3. WHEN S exists, THEN a script confirms that each existing shard's `shard_config` at S equals its config at M. WHEN any differs, THEN the implementer stops and hands off.

R4. WHEN PR A is prepared, THEN each new shard's projected estimate is at most 2,150 s. The projection uses the shard's mutant count from R1 or from source structure, 34.92 s of wall time per main mutant (the median of `(estimated_seconds - setup_seconds - isolated_seconds) / main_mutants` over the 301 qualified shards with `main_mutants > 0`, by script on the base ledger), 183 s setup (their median `setup_seconds`) and 127 s per isolated mutant. Those shards' timings were measured before issue 602, with the test set that full-suite mode now builds, so this is a full-suite projection. PR A's description records each projection, labelled an estimate.

R5. WHEN Hari merges PR A, THEN the implementer dispatches `verifier-c5-sizing.yml` once on `main` with `source_sha` S, and downloads every artifact before its one-day expiry. Cap: one dispatch.

R6. WHEN a new shard's sizing job times out, has no receipt, or yields an estimate above 2,150 s, THEN the implementer moves cuts for that target. It re-measures every selection whose generated configuration changed, including that target's crossing selection, through PR A2 and one further dispatch on the new source S2. S2 replaces S everywhere below. A lost receipt with an unchanged configuration is re-measured in PR A2 unchanged. Cap: one PR A2 and one dispatch. Exhaustion action: push -wip and hand off to the next session, with every receipt and failure preserved. WHEN the shard above the ceiling is one whose time comes from a `static readonly` declaration that no cut can split, such as `ReasonNames` (`ConsumerPhaseEvidence.cs` lines 29 to 36), THEN moving cuts cannot help, and the implementer stops and hands off to Hari (decision 7185831322 point 3).

R7. WHEN every new shard has a complete hosted receipt, THEN the implementer records each receipt under the rules of the #494 timing-margin repair: artifact ZIP size and SHA-256, commit, tree, target, selector, complete native identity set and workers. It requires 0 < observed_seconds <= 2650, workers 1 or 2, `estimated_seconds` >= observed_seconds, and `estimated_seconds` <= 2150. `estimated_seconds` = `ceil(setup_seconds + main_work_seconds / parallelism + isolated_seconds)` (`c5_runtime.py` line 2474), and each basis states `observed_workers=N` and, under Q1 option (a), `suite=full`.

R8. WHEN PR B is opened, THEN its branch has S as an ancestor, and its description asks Hari to approve it for the merge queue, which merges with a merge commit (AGENTS.md "GitHub issues and pull requests"), so S stays an ancestor of `main` (the checker reads target bytes at each context's `source_commit`), and `c5_runtime.py check --base <PR base> --head <PR head>` returns `qualified` in the required `.NET verification` check, on the pull request and on its merge-group commit. The new targets' records use hosted evidence of kind `hosted_complete` bound to S, and each new shard has a `measured` `timing_evidence` entry.

R9. WHEN `check` validates a retained shard on a head whose `TARGETS` holds all three 3.1 keys, THEN the bridge of 3.4 applies. A failed condition 1 to 7 adds `missing_measurement`, and a failed condition 8 adds `unaccounted_inputs`. WHEN the head's `TARGETS` lacks any of the 3.1 keys, THEN the bridge does not apply, and the result equals today's result for that head.

R10. WHEN Hari merges PR B, THEN the implementer runs one acceptance pair on the merge commit, both runs dispatched with `suite: fast` (runbook line 412, item 5), under docs/operations/verifier-mutation.md "Runtime qualification diagnostics" steps 1 to 4, including its bounded recovery (at most four re-runs per run, line 41). It runs `c5_campaign.py terminal` on a full-history checkout. Acceptance: both runs succeed with every job; `measurement_complete` true and `incomplete_reasons` empty; `suite` `fast` in `summary.json`; `break_passed` true; terminal `status` `met` within 4,200 s; `campaign.json` lists 324 + N physical shards. WHEN the terminal check reports `missed`, or recovery is exhausted, THEN the implementer hands off to Hari with the evidence. It changes no limit and no threshold.

R11. WHEN the acceptance pair passes, THEN PR C records, by script from that run's reports, each new target's killed, survived, no-coverage, timeout and compile-error counts and its score, and one row per mutant whose status is not Killed, giving id, line and column span, mutator and status. The section states that the counts are from a `suite: fast` campaign. A non-Killed mutant on a line that this requirement names as a verdict-field line is listed in PR C's description as a finding for Hari. The rows cover every status in `c5_workflow.py` `STATUSES` (line 321) except `Killed` and `Ignored`; `Ignored` is counted, not listed. The verdict-field lines, at the base: `ConsumerJudgement.cs` lines 24 to 114 and 118 to 249; `ConsumerPhaseEvidence.cs` lines 47 to 56, 81 to 242 and 280 to 313; `ConsumerRepeatExtension.cs` lines 15 to 17 and 40 to 59. Line numbers are those at the acceptance commit; if a target's source changed after the base, PR C maps the ranges by member name. No test, threshold or verdict changes.

R12. WHEN `main` changes a shared input after M and before PR B merges, THEN PR B assesses each change under the version 2 rules (docs/operations/verifier-mutation.md "Per-estimate timing provenance" and "Committed-tree configuration equivalence", lines 91 to 132). Cap: 20 changed paths. Exhaustion action: push -wip and hand off to the next session. WHEN such a change touches a 3.1 target's source, or a nonrenewable input outside the changes 3.4 condition 8 allows, THEN that target's receipts or the bridge's proofs are stale. The implementer stops and hands off.

R13. WHEN the sizing artifacts of R5 (and R6) are downloaded, and Q1's answer is option (a), THEN the implementer runs `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_equivalence.py prove --reports-dir <dir> --excluded tests/Parchwell.Verifier.Tests/Mutation/c5-fast-suite-excluded.json --output <file>` on the new shards' `mutation-report.json` files and records the command, exit status and output in PR B's description, labelled a diagnostic on the sizing commit, not the publication check of the runbook's "Full-suite check before publication". A `not_equivalent` result, or `unmatched_excluded` (expected, because the new targets' reports may not name every excluded test), is recorded, not acted on: each lost entry is listed in PR B's description as a finding for Hari and the control session, and no test moves in this plan.

## 5. Invariants and safety rules

- No `src/` file changes, so no published verdict's code changes.
- Every existing shard keeps its record, estimate, timing evidence and selection byte for byte (3.4 item 2, R3).
- Mutation workflow triggers are unchanged. Every dispatch is on `main` (AGENTS.md hard safety rule 8). No workflow reaches Azure, and none gains a pull request trigger (rule 9).
- The coordinator matrix is unchanged. The companion grows by exactly N rows.
- The fast-suite list and the files under `Component/MutationExcluded/` are unchanged, so the runbook's post-merge full-suite trigger for those paths (line 406, item 1, second sentence) does not fire because of this plan.
- PR B merges with a merge commit, so S and S2 stay ancestors of `main` (R8).
- Survivors are recorded, not fixed by loosening (issue body; GOVERNANCE "Verdict integrity").
- Numbers in pull requests and the runbook are measured or labelled estimates (AGENTS.md hard safety rule 11).

## 6. Test map

All tests are Python unit tests under `tests/Parchwell.Verifier.Tests/Mutation/`, run by `.NET verification` (`dotnet-verification.yml` lines 141 to 152).

| Req | Test (file) | Input | Expected |
|---|---|---|---|
| 3.1, 3.2 | `test_literal_targets_parts_and_shards_match_code_config_and_workflow` (test_c5_workflow.py) | committed tree | literal `targets` dict has 34 entries, the last three as in 3.1; matrix lengths `[178, 146 + N]` (line 1128) |
| 3.2 | same file, `EXPECTED_JOB_NAMES` and counts (lines 3561 and 3563) | committed tree | `324 + N` job names; `34` mutate paths; `EXPECTED_PRIMARY_CUTS` gains exactly the new keys |
| 3.2 | same file, `EXPECTED_COMPANION_TARGETS` | committed tree | 17 paths: the 14 of the base plus the three of 3.1 |
| 3.2 | existing `test_fast_shard_command_matches_base` (test_c5_workflow.py line 2759) | the issue 602 base runner, as `load_base_runner` (line 2702) loads it | see the paragraph after this table |
| 3.2 | existing `test_full_shard_plan_matches_fast` | every shard of the committed runner, new shards included | unchanged expectations: each new shard's full-suite command plan equals its fast one |
| 3.2 | existing `test_pinned_full_suite_pairs_are_accepted` (test_c5_runtime.py line 2355) and `test_pinned_pair_keeps_margin_layout` (line 2397) | head `CONSUMER_TARGETS_PRIOR` instead of `HEAD`, under the runner committed at that commit (paragraph after this table) | unchanged expectations |
| 3.2 | existing `test_committed_primary_spans_match_layout` (test_c5_workflow.py line 1192), `test_exact_unmocked_layout_selectors_and_static_owners` (line 3556), `test_zero_tested_complements_keep_positive_target_population` (line 3790) | committed tree, `EXPECTED_PRIMARY_CUTS` (lines 64 to 272) with the new keys | unchanged assertions over the new layout |
| 3.7 | new `test_local_shard_full_suite_environment` (test_c5_runtime.py), under Q1 option (a) | `local-shard` with `--suite full`, Stryker replaced by a stub that records its environment | every recorded child environment contains `ParchwellVerifierMutationFullSuite=true` and `ParchwellVerifierMutationOnly=true`; receipt `environment_overrides` equals `workflow.suite_overrides('full')` |
| 3.7 | new `test_local_shard_default_suite_unchanged`, under Q1 option (a) | `local-shard` without `--suite`, and with `--suite fast`, same stub | receipt `environment_overrides` equals `workflow.OVERRIDES` in both; no `ParchwellVerifierMutationFullSuite` in any child environment |
| 3.7 | new `test_local_shard_rejects_unknown_suite`, under Q1 option (a) | argv `local-shard --shard <any new shard> --output-dir <d> --timeout 10 --suite Full` | `SystemExit` with code 2 |
| R9 | new `test_consumer_targets_bridge_accepts_committed_layout` (test_c5_runtime.py) | the PR head | `check` returns `qualified` |
| R9, 3.4 item 1 | new `test_consumer_bridge_rejects_invalid_prior_proof` | `CONSUMER_TARGETS_PRIOR` patched to a synthetic commit equal to M except that one retained shard's basis reads `observed_workers=1` while its `parallelism` is 2, with the head ledger edited the same way | `rejected`, reasons contain `missing_measurement` |
| R9, 3.4 item 2 | new `test_consumer_bridge_rejects_changed_retained_record` | head JSON with one retained shard's `basis` text extended by ` Edited.`, keeping `observed_workers=` and every number | `rejected`, reasons contain `missing_measurement` |
| R9, 3.4 item 3 | new `test_consumer_bridge_rejects_reordered_targets` | head `TARGETS`, `mutate` and companion rows with the 3.1 keys in reverse order, all consistent with each other | `rejected`, reasons contain `missing_measurement` |
| R9, 3.4 item 4 | new `test_consumer_bridge_rejects_changed_config` | head `stryker-c5-config.json` with `coverage-analysis` `perTest`, `mutate` as 3.1 requires | `rejected`, reasons contain `missing_measurement` |
| R9, 3.4 item 5 | new `test_consumer_bridge_rejects_moved_coordinator_row` | one existing coordinator row exchanged with one existing companion row, both of retained shards, limits 178 and 146 + N, so both matrices keep their sizes | `rejected`, reasons contain `missing_measurement` |
| R9, 3.4 item 5 | new `test_consumer_bridge_rejects_reordered_companion_rows` | the committed PR head with two existing companion `matrix.include` rows of retained shards exchanged in place; the coordinator workflow, `TARGETS`, `PRIMARY_CUTS`, `mutate`, limits 178 and 146 + N and every other input as committed | `rejected`, reasons contain `missing_measurement` |
| R9, 3.4 item 6 | new `test_consumer_bridge_rejects_wrong_companion_limit` | companion limit 147 + N, matrix unchanged | `rejected`, reasons contain `missing_measurement` |
| R9, 3.4 item 7 | new `test_consumer_bridge_rejects_changed_validator` | one comment line appended to `c5_campaign.py` | `rejected`, reasons contain `missing_measurement` |
| R9, 3.4 item 8 | new `test_consumer_bridge_rejects_missing_move_assessment` | one context without the `null` assessment for `ConsumerJudgement.cs` | `rejected`, reasons contain `unaccounted_inputs` |
| R9, 3.4 item 8 (iii) | new `test_consumer_bridge_rejects_missing_config_assessment` | one context without the `stryker-c5-config.json` assessment at the head hash | `rejected`, reasons contain `unaccounted_inputs` |
| R9 second clause | new `test_consumer_bridge_inactive_without_all_keys` | head with only `consumer-judgement` added, its record and shards measured | `rejected`, reasons contain `missing_measurement` |
| R9 second clause | new `test_consumer_bridge_inactive_at_prior` | head M | `qualified` |
| R9 | existing `test_new_target_has_no_default_pass` and `test_additive_target_preserves_committed_invocation` (test_c5_runtime.py) | unchanged | unchanged expectations |
| R7 | new `test_consumer_new_shards_within_ceiling` | committed JSON | each new shard has `estimated_seconds` <= 2150 and a `measured` timing entry whose `source_commit` is S |

`test_fast_shard_command_matches_base` (test_c5_workflow.py lines 2759 to 2786) checks that default-mode execution is byte-identical to the issue 602 base runner (`SUITE_BASE_COMMIT`, `15b09147`, line 2660) for every shard. The new shards and the new `mutate` paths do not exist in that runner, so lines 2764 (`base.SHARDS == workflow.SHARDS`) and 2765 (`base.BASE_CONFIG == workflow.BASE_CONFIG`) fail once they are added. PR B changes exactly these lines, and nothing else in the test:
- Line 2764 becomes two assertions: (1) `self.assertEqual(list(base.SHARDS.items()), [(s, t) for s, t in workflow.SHARDS.items() if s in base.SHARDS])`, so every base shard keeps its name, target and order; (2) `self.assertEqual(NEW_CONSUMER_SHARDS, [s for s in workflow.SHARDS if s not in base.SHARDS])`, where `NEW_CONSUMER_SHARDS` is the literal list of the N new shard names in `workflow.SHARDS` order.
- Line 2765 becomes `self.assertEqual(base.BASE_CONFIG, {**workflow.BASE_CONFIG, 'mutate': [p for p in workflow.BASE_CONFIG['mutate'] if p not in NEW_CONSUMER_MUTATE]})`, where `NEW_CONSUMER_MUTATE` is the literal list of the three `mutate` entries 3.1 appends, so every other key and every existing path still match exactly.
- The two `for shard in workflow.SHARDS:` loops (lines 2766 and 2781) become `for shard in base.SHARDS:`.

This keeps the test's boundary for every shard and path that has a base, and adds exact pins of those that have none. The new shards' fast and full command plans stay covered by `test_full_shard_plan_matches_fast`.

`test_pinned_full_suite_pairs_are_accepted` and `test_pinned_pair_keeps_margin_layout` check the issue 602 pinned pairs on `HEAD` against their pinned `BASE` (`e4009260`, line 2309). On PR B's head they fail for reasons the pairs do not cause: `renew` raises `target sources changed` (`c5_runtime.py` line 2564) because the qualification at `BASE` has 31 targets, and `timing_margin_changes` returns an empty set because `same_timing_layout` sees different targets (reader report, checked at lines 1106 to 1118). PR B runs both with `CONSUMER_TARGETS_PRIOR` as the head, under a helper that loads the runner committed at that commit, as `historical_layout` does for its commit, and keeps every assertion. On PR B's head the pairs are covered by the bridge: condition 1 evaluates M's proofs, and condition 7 requires the runner and both workflows to equal M's outside the masked parts. The PR implementation notes list both tests.

Boundaries: R7's ceiling is tested at the committed values. Each bridge condition has one rejection test that changes only that condition's input, plus the accepting committed head. Two cases cannot be fully isolated, and the tests assert only the bridge's own reason. Condition 1 is the existing proof routes evaluated at M, so any input that makes M's proof invalid also breaks the same shard under today's routes; those routes keep their own tests. Condition 4's changed config is also a nonrenewable input, so other reasons may be added as well. The inactive cases are a head without the keys (the prior) and a head with some of them. Condition 5 has two rejection tests: an exchange across the matrices, which condition 7 would also reject, and an exchange inside the companion, which only condition 5 rejects.

Standing fixture rule. When an existing test's fixture is rejected by a new check, the implementer does exactly one of:
- (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises;
- (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce.

The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it. The cold review and Codex review check each listed change. Basis: [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2. The literal layout pins in the first three rows, and the literal `shards` dict in the same test (`test_c5_workflow.py`, near line 1128), are layout data, not assertions loosened: they change to the new committed layout. The `test_fast_shard_command_matches_base` change above is pinned by this plan and is not an application of this rule.

When an existing test in `test_c5_runtime.py` validates a historical head against the current runner tables, the implementer runs it under the existing `historical_layout` helper (lines 311 to 322), or an equivalent that loads the runner committed at that test's pinned head, and keeps every assertion and input. Cap: 15 tests. Exhaustion action: push -wip and hand off to the next session. The PR implementation notes list each such test. Known cases at the base, 7 tests, from a reader report on how each builds its maps (decision 7185528103 point 5): in `ObservedTailLedgerTests` (lines 4252 to 4369, head `64075129`), `test_foreign_receipt_swap_inside_one_target_is_rejected` (4280), `test_receipt_for_a_different_selector_or_archive_is_rejected` (4287), `test_retained_item_timing_and_measured_inputs_keep_their_original_values` (4301) and `test_complete_ledger_enforces_timing_boundaries_after_receipt_authentication` (4326); in `RebalanceTimingProvenanceTests` (3819 to 3922), `test_only_unchanged_selections_transfer_and_fresh_sources_link` (3851) and `test_fresh_pinned_timing_requires_measurement_on_the_new_tail_selection` (3907); and `CampaignValidatorRecoveryTests.test_check_outcomes_for_the_reviewed_validator` (2500, head built on `4ea8fae3`). With the two pinned-pair tests above, 9 tests are known, under the cap.

## 7. Deployment assumptions

D1. GitHub runs 324 + N standard hosted jobs of the pair at once, without material queueing. Evidence: the jobs API records of the clean pair of 2026-11-25 (companion run 45555978345 and coordinator run 45555996117, attempt 1), read after completion, not a live probe, under full campaign load: all 324 mutation jobs were running at the same time, and the largest job queue time was 6 s (median 4 s), computed by script on 2026-11-26. No evidence exists above 324 concurrent jobs. GitHub lists 500 concurrent standard jobs for Enterprise and 60 for Team (https://docs.github.com/en/actions/reference/limits, read 2026-11-26). No offline test covers this. Hari accepted this risk by name in [decision 7185528103](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/598#issuecomment-7185528103) point 3: if it fails, the post-merge terminal check reports the overrun, and the implementer hands off without changing the limit.

D2. Hosted runner speed. Covered pre-merge by the hosted sizing measurement (R5 to R7) and post-merge by R10. The 2,150-second ceiling keeps a margin for the 23.2% worker-time increase seen on slower hosts ([comment 7060563104](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/569#issuecomment-7060563104)).

D3. The new shards complete inside the shard deadlines in a `suite: full` campaign. Under Q1 option (a) the hosted sizing measures the new shards in full-suite mode, so this is covered pre-merge by R5 to R7 and needs no acceptance. Under option (b) only the full-suite projection of R4 supports it, and no test covers it before the first full-suite campaign after PR B merges; it is then listed for acceptance by name in Q1. Evidence of the gap between the suites: over the 225 shards with at least 20 main mutants that both campaigns ran to success, the fast campaign of 2026-11-28 (companion 46164708963, coordinator 46164731786, attempt 1, commit `6be908bf`) took a median 0.364 of the job time of the full-suite proof campaign the same day (companion 46149013922, coordinator 46149027300, attempt 1, commit `7639d408`, which differs from `6be908bf` only by the fast-suite pull request's files); range 0.207 to 0.992, 90th percentile 0.485. Read from the jobs API after completion, under full campaign load, by script on 2026-11-29. A shard sized at 2,150 s in fast mode would therefore take an estimated 4,400 to 5,900 s in full mode (2,150 / 0.485 and 2,150 / 0.364), above the 2,650-second inner deadline and the 50-minute job limit.

## 8. Acceptance commands

1. PR A and PR A2: `cmp .github/workflows/verifier-c5-sizing.yml docs/operations/workflows/verifier-c5-sizing.yml.txt` exits 0. `git diff --name-only origin/main...HEAD` lists exactly the three PR A files.
2. PR B, from the repository root on a full-history clone: `python3 -m unittest discover -s tests/Parchwell.Verifier.Tests/Mutation -p 'test_c5_*.py' -v` passes, and `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base <base> --head <head> --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` prints `"status": "qualified"`.
3. PR B: `dotnet build Parchwell.slnx -warnaserror` and `npm run check:docs` pass, under docs/agents/pull-requests.md "Verification gates".
4. PR B: the R3 script prints zero changed existing configurations. PR B's implementation notes record its output.
5. After PR B merges: the R10 pair and `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py terminal ...` with `status` `met`, recorded in a comment on #598.
6. PR B: the `.NET verification` job on PR B's final head completes within its 10-minute timeout; PR B's description records the job's duration and the qualification step's duration. If it does not, the implementer stops and hands off; it does not change the workflow.
   Amended by decision 7185831322 point 2: if the job exceeds its 10-minute timeout on PR B's final head, PR B raises that job's `timeout-minutes` from 10 to 15 in `.github/workflows/dotnet-verification.yml` (line 125), and nothing else in that file. No committed copy of that workflow exists under `docs/operations/workflows/` on the base (listed 2026-11-29); if one exists when PR B is built, it gets the same change, byte for byte (AGENTS.md hard safety rule 8). No trigger changes. PR B's description records both durations at 10 and at 15 minutes. If the job exceeds 15 minutes, the implementer stops and hands off. Hari merges the protected change.
7. PR C: `npm run check:docs` passes, and the R11 table is produced by a script whose command PR C's description records.
8. PR B, under Q1 option (a): the R13 command and its output in PR B's description.

## 9. Sources

- docs/operations/verifier-mutation.md at the base: "Runtime qualification diagnostics" (lines 4 to 90, recovery at line 41, capacity at line 63), "Per-estimate timing provenance" (91 to 108), "Committed-tree configuration equivalence" (109 to 132, line 119 on artifact contents), "Issue 340 static-field isolation" (300 to 329), "Issue 602 fast-suite equivalence check" (352 to 401), "Full-suite check before publication" (402 to 415), "Fast suite record" (416 on), "Issue 359 batching target" (7859 on).
- docs/operations/verifier-c5-sizing.md at the base.
- `c5_workflow.py`, `c5_runtime.py`, `c5_campaign.py`, `c5_equivalence.py`, `c5-fast-suite-excluded.json`, `test_c5_workflow.py`, `test_c5_runtime.py`, `stryker-c5-config.json`, the qualification JSON and the three C5 workflows at the base, at the lines cited above.
- Source files of section 3.1 at the base, at the lines cited.
- GitHub Actions limits, https://docs.github.com/en/actions/reference/limits, read 2026-11-26 through a web-fetch subagent: "A job matrix can generate a maximum of 256 jobs per workflow run"; standard hosted runner concurrency 20 (Free), 40 (Pro), 60 (Team), 500 (Enterprise). The page says "These limits are subject to change."
- Issue comments cited in section 1, and [comment 7060563104](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/569#issuecomment-7060563104).
- Jobs API of runs 45555978345 and 45555996117 (D1); 46149013922, 46149027300, 46164708963 and 46164731786 (D3); 46275343536, 46275346210, 46235873237 and 46235885927 (section 9 estimates), all attempt 1.

External behaviour (plan rule 1): the plan relies on no Kafka, librdkafka, Confluent.Kafka or Event Hubs behaviour. The Stryker behaviour it relies on (static field isolation, one mutant per isolated run; coverage off assigns all tests to each mutant, runbook line 207) is the repository's cited record, pinned to Stryker 5.0.0. The tools used were the GitHub REST API, git, a script over the jobs API, and a web-fetch subagent for the GitHub page.

Estimates (AGENTS.md hard safety rule 11, dated 2026-11-29 unless stated):
- Mutants: `ConsumerJudgement.cs` 650 to 910, `ConsumerPhaseEvidence.cs` 430 to 610, `ConsumerRepeatExtension.cs` 43 to 65. Basis: the revision 4 estimates (a reader's regex count of mutable sites; no Stryker run), scaled by a reader's count of mutable sites at the earlier base and at this base (ratios 1.30, 1.22 and 1.08).
- New shards N: 26 to 40, from those counts at 34.92 to 39.82 s per main mutant (median and 75th percentile over the 301 qualified shards, exclusive method; 39.81 s inclusive), 183 s setup, a 2,150-second projection ceiling, one crossing shard per split target and 3 static-only shards for `ConsumerPhaseEvidence.cs`. Computed by script. The top of the range equals the cap of 40, so R2's stop may apply.
- Added paired time for the fast acceptance pair: small. Basis: the two latest clean fast pairs took about 2,007 s (companion 46275343536 created 14:53:50Z, last job completed 15:27:17Z on 2026-11-29) and about 2,071 s (46235873237 and 46235885927), read from run creation and job completion times, not from the terminal check; their longest jobs took 1,686 s and 1,748 s. A new shard measured at most 2,150 s in full mode would take an estimated 1,043 s or less in fast mode (2,150 x 0.485), under that tail. Companion downloads took 93 to 240 s for 146 shards ([decision 7145295306](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/494#issuecomment-7145295306)), so 26 to 40 more shards add an estimated 17 to 66 s. The pair would take about 2,140 s, under 4,200 s, if D1 holds.
- Score: the first fast campaign scored 9,703 of 12,715 (comment [7243347746](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/602#issuecomment-7243347746)). Even with no new mutant killed and 1,000 to 1,585 new scored mutants, 9,703 of 13,715 to 14,300 is 67.9% to 70.7%, above break 60.
- Sizing runner time under Q1 option (a): N jobs of at most 50 minutes each, an estimated 26 x 2,150 s to 40 x 2,650 s, about 56,000 to 106,000 s. Option (b) costs a similar amount in fast mode at about 0.36 of the time, about 20,000 to 39,000 s.

## 10. Plan-check questions (factory.md "Item lifecycle" step 1)

(a) Work that scales with a runtime number: local cut-preparation runs (R1, cap 6 invocations, each at most 2,700 s); hosted sizing (R5 and R6, cap two dispatches and one PR A2); new shard count N (cap 40 by decision 7185528103 point 2, stop at R2); acceptance recovery (R10, the runbook's at most four re-runs per run); survivor rows (R11, produced by script, no per-survivor work); shared-input assessments after M (R12, cap 20 paths); historical-layout test fixtures (section 6, cap 15 tests); the CI job duration (section 8 command 6: raise to 15 minutes if 10 is exceeded, stop and hand off beyond 15); the R13 diagnostic (one script run over the downloaded reports; lost entries are recorded, not worked); PR B cold review (docs/agents/pull-requests.md rule 8 budget).

(b) Stricter than its sources: the 2,150-second estimate ceiling for new shards, against the 2,700-second budget and 2,650-second inner deadline. Why: #494's slow-host study projected 2,150.5 s for an arrangement with a 499.5 s margin (comment 7060563104), and 2,150 x 1.232 = 2,649 s; a new shard above the current tail would extend the paired time. Under Q1 option (a) the ceiling applies to full-suite measurements, which is stricter than measuring the suite the acceptance pair runs; why: the full-suite check before publication runs the same layout in full mode (D3). The bridge requires byte-identical retained records, stricter than the generic committed-tree route, because that route does not cover an added target (3.4 evidence).

(c) Dependencies outside `main` and the pull requests: the hosted sizing artifacts (R5 to R7, R13), which the checker binds by digest but does not download (docs/operations/verifier-mutation.md line 119), and which expire after one day (`verifier-c5-sizing.yml`, `retention-days: 1`); S, on a `-wip` branch until PR B's branch contains it (R2, R8); D1, accepted by name; D3 under option (b).

## 10a. Deferred work

- Common consumer codec and reader as targets (`Common/Consumer/ConsumerArtifactCodec.cs`, `ConsumerArtifactReader.cs`). Evidence: they decide record validity (revision 2 reader report). Not on the path of this issue's acceptance. Deferral is permitted because the issue names the `VerifyRun/Consumer/` and `Judge/` folders. Hari decided it becomes a separate issue (decision 7185528103 point 1). Responsible: the #499 control session or a session Hari directs; no pull request of this plan creates it. Gate: none in this plan.
- Survivor dispositions and test additions for the new targets. Optional; R11 records the survivors as findings. Responsible: a later issue if Hari opens one. Gate: none.
- Acceptance pair (R10). Authorized only after PR B merges. Responsible: the implementing session. Cap and exhaustion: R10. Completion evidence: the terminal report. Gate: PR C.
- Full-suite check before publication, with the new targets. On the verdict path: the next publication whose evidence includes a verifier mutation result. Execution is authorized only on the acceptance commit of that publication, by the runbook's existing procedure (lines 402 to 415, items 1 to 4); it cannot run before PR B merges, because it needs the new layout on `main`. Responsible: the control session that prepares that publication. Prerequisite prepared by this plan: shards sized to complete in full mode (Q1 option (a), D3) and the R13 diagnostic. Evidence that it may report `not_equivalent`: the excluded test `ConsumerRecordNameTests.Given_UnsafeRecordName_U4_When_ExtensionReads_Then_PreservesInvalidProjectionAndSingleOffsetRead` (`Component/MutationExcluded/ConsumerRecordNameTests.cs` line 44) constructs `ConsumerRepeatExtension` and so reaches `ConsumerJudgement.Evaluate`; whether it is the only killer of any new-target mutant is not known (six non-excluded test classes also construct that extension; reader report). If it is, the runbook's item 3 returns that method to the mutation suite before the publication, a protected change for Hari. Workload bound and exhaustion: the runbook's items. Completion evidence: `prove` reports `equivalent` on a complete campaign. Gate: that publication.

## 11. Open questions for Hari

Q1. How should the new shards be sized for the full-suite campaign that must complete before each publication?

Context. Since revision 4, publication acceptance runs use the fast suite, and a `suite: full` campaign on the same layout must also complete before each publication (runbook lines 402 to 415; an incomplete one holds the publication and goes to Hari, item 4). The sizing workflow measures through `c5_runtime.py local-shard`, which on the base always runs the fast suite (it uses `workflow.OVERRIDES`; the full-suite environment is `workflow.suite_overrides('full')`). The existing 324 shards were timed before issue 602 with the test set full-suite mode now builds, so their records bound both suites. A new shard measured only in fast mode would not: the measured ratio (D3) puts a 2,150-second fast shard at an estimated 4,400 to 5,900 s in full mode.

- (a) Recommended. Measure the new shards in full-suite mode: S adds the `local-shard --suite` option of 3.7, PR A's sizing command passes `--suite full` (3.3), R4 to R7 apply to those measurements, and R13 runs the fast-suite proof on the sizing reports as a diagnostic. The new records then bound both suites, like the existing ones. Cost: one more option and three tests in PR B, and about 56,000 to 106,000 s of sizing runner time (estimate, section 9), the same number of dispatches as revision 4. The fast acceptance pair is unaffected.
- (b) Measure in fast mode as revision 4 did, and place cuts by R4's full-suite projection only. Hari accepts D3 by name: no measurement shows that the new shards fit the full-suite deadlines until the first full-suite campaign after PR B merges. If one does not, that check is incomplete, the publication waits, and a re-cut needs a new sizing pass and a pull request. Cost now: about 20,000 to 39,000 s of sizing runner time (estimate); cost of a failure: an incomplete full-suite campaign, estimated at about 530,743 s of runner time (runbook item 7) plus the re-cut.
- (c) Measure in both modes: two dispatches. Most evidence, highest cost; the fast receipts add little, because the full receipts already bound the fast suite at a median 0.364 of their time.

Effect on the verdict route: (a) prepares the full-suite check before PR B merges; (b) leaves it to the first publication's check. Consequence for the #602 re-layout (its deferred D3): either answer adds three targets that a later re-layout must include; neither changes that re-layout's choice of one or two layouts.

## 11a. Answered questions

All answered by [decision 7185528103](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/598#issuecomment-7185528103) unless stated:
- Q1 of revision 2, target set: the three files of 3.1; `Judge/JudgeHandler.cs` not added; the Common consumer codec and reader become a separate issue (10a).
- Q2 of revision 2, capacity: up to 40 added companion jobs; companion limit 146 + N with N fixed by hosted sizing; coordinator 178; the 4,200-second limit unchanged (3.2, R2).
- Q3 of revision 2: deployment assumption D1 accepted by name (section 7).
- F4 (second check): option (a), prior proofs computed once per process (3.4) and acceptance command 6 (section 8).
- F5 (second check): the historical-layout fixture rule in section 6, cap 15.
- Third check's finding on condition 8: [decision 7185831322](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/598#issuecomment-7185831322) point 1, option (a), applied in 3.4.
- CI headroom: [decision 7185831322](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/598#issuecomment-7185831322) point 2, the 15-minute fallback in section 8 command 6.
- Whether to wait for #599: [decision 7258469144](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/598#issuecomment-7258469144), revision 5 on current `main`.

## 12. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope; when N would exceed 40; when an existing shard's configuration or record would change; when a cap in section 10 (a) is exhausted; or when R10 fails.

## 13. Size estimate

Estimates under AGENTS.md hard safety rule 11, dated 2026-11-29, from the base file sizes and the N estimate. Size is reported, not enforced.
- PR A: 3 files, about 450 to 600 changed lines (38 rows of 3 lines out and 26 to 40 rows in, in two byte-identical files, 384 to 468 lines, plus the pin and command lines and about 10 runbook lines).
- PR A2, if needed: 3 files, under 150 lines.
- PR B: 8 files, or 9 with the CI fallback, about 1,700 to 2,400 changed lines, most of them qualification JSON records.
- PR C: 1 file, about 50 to 350 lines, depending on the survivor count.

## 14. Changes since revision 4

Applies [decision 7258469144](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/598#issuecomment-7258469144). The plan branch merges `main` at the new base, so earlier revision commits stay reachable.
- Base `874261c787e427ea010f5e30fbb40691284c15e7`. Every line number, the target line citations, the R11 verdict-field ranges (now covering the C18 stop members, `CheckSettings`, the `Carries*` predicates and `SubjectProcessEnd`), the `[GeneratedRegex]` line, the CI timeout line (125) and the runbook lines are re-read at the base.
- Section 1 adds decisions 7185890964 and 7258469144 and the #602 sources.
- Fast suite: R10 pins `suite: fast`; R11 states the suite; D3, Q1, 3.7, R13 and the 10a full-suite item are new; 3.3 and R1, R2, R4, R7 refer to Q1.
- Tests that `main` added and that new targets would break: section 6 pins the change of `test_fast_shard_command_matches_base` and of the two pinned-pair tests, and lists the 7 known historical-layout cases. The `SUITE_*_PAIR` hashes are unaffected (3.2). The revision 4 check's P2 is the new row `test_consumer_bridge_rejects_reordered_companion_rows`.
- 3.4: condition 8 checked against the base ledger; the scratch evidence is labelled as measured at the earlier base, and the baseline `check` is re-measured.
- R8: merge through the merge queue with a merge commit.
- Estimates: mutants, N (26 to 40), paired time, score and sizing cost recomputed.

These change a gate and the scope of PR A and PR B, and add an open question, so this revision gets a new check.

## 14c. Changes since revision 3

Applies [decision 7185831322](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/598#issuecomment-7185831322) and the P2 of the [third plan check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/598#issuecomment-7185786266): condition 8's literal text, R12's citation, the missing-config-assessment test row, the condition 5 row at unchanged limits, the 15-minute CI fallback, and R6's stop for a static declaration no cut can split.

## 14b. Changes since revision 2

Applies [decision 7185528103](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/598#issuecomment-7185528103) and the non-blocking notes of the [second plan check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/598#issuecomment-7185285667): the decided target set and cap of 40, D1 accepted by name, prior proofs once per process, acceptance command 6, the historical-layout text, and the deferred Common codec and reader.

## 14a. Changes since revision 1

Applies the [first plan check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/598#issuecomment-7185072986): the reasons per condition, activation only with all three keys and the extra rejection tests, the merge-commit requirement, six P2 fixes, and R12's cap of 20 paths.
