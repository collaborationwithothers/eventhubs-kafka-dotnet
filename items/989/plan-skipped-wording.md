Revision: 2

# skipped-wording: say what was measured about the skipped messages in C04 and K03

This plan covers one pull request, labelled `verdict`, that rewords four sentences in two published reports. No verdict, expected outcome or published number changes. Before the C04 log replies are called measured, the implementing session reads the logs with a new script, because the issue 977 script cannot show that a reply came after the takeover.

Base commit: `main` at `7be9c2f5975624f772088596d357728051d1249b`. Repository citations are read there unless another ref is named.

Terms. "Skipped" is a message marked done without being processed. The "next member" is the one that takes a partition over. A "takeover" is the assignment event that gives it the partition. A "commit row" is a member's own record of a commit. "Reply" is the broker's answer to a member's request for the group's committed offset, as librdkafka logs it.

## 1. Goal and authority

The issue's `Outcome` and `Acceptance criteria`, quoted:

> ## Outcome
>
> A reader of the published C04 and K03 results learns which parts of the skipped-message explanation were measured and which are inferred, and that messages already waiting when a partition's owner ends can be skipped as well as messages written afterwards. The verdicts, expected outcomes and measured numbers are the same as before.
>
> ## Acceptance criteria
>
> - The C04 result says that the absence of a committed offset was recorded for the partitions that lost messages, and that the start at the end of the partition is inferred.
> - The C04 result says that messages already waiting when the owner ended can be skipped too. It labels this as inferred, names K03 as its evidence, and gives no count of waiting messages for C04.
> - The C04 result does not claim that every partition a killed member held had no committed offset.
> - The K03 result no longer says that the commit rows are unanalysed. It states what they show, and that neither the committed-offset reply nor the reset is recorded.
> - Neither result presents the start at the end of the partition as measured.
> - Every added statement is labelled measured, cited or inferred, and links its evidence.
> - Before the C04 log replies are published as measured, a session other than the planning session of issue 977 has reproduced the 1941 `INVALID` replies from the hash-checked logs, and its evidence is linked. If that is not done, the published text says that only one session read the logs.
> - No verdict, expected outcome, quoted expected-outcome text or previously published number changes.
> - No other published result and no inventory row changes.
> - No new scenario run is made.
> - The change reaches `main` only through a pull request labelled `verdict` that Hari merges.

Authority, in creation order:
- The issue body (created 2026-12-22T21:41:01Z). Hari named Claude Code in [comment 7969206774](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/989#issuecomment-7969206774) and applied `ready-for-agent` on 2026-12-22T21:57:18Z.
- No decision or approval exists on issue 989. [Decision 7968570310](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7968570310) on issue 977 is context: it keeps the cause and leaves the wording open.

## 2. What planning found

The issue 977 script (`items/977/skip-analysis.py` at `c697ff5d9f861d3d134159da4491fccd1ba61378`) takes a member's newest reply before the next processed message. It does not check that the reply came after the takeover.

- For 540 of the 1941 messages (535 in C0, 5 in C1), the next member had held the same partition before (measured from the 78 hash-checked consumer objects, by `handover-replies.py` without logs). An older `INVALID` reply could stand in for a missing one.
- A reply can be missing: 9 of the 10 witness logs are cut at 1048576 bytes (`results/C04/2026-12-06.md` "Run validity and evidence"; `infra/scripts/lifecycle/lifecycle.sh` lines 18 and 354).
- Shown on made-up logs that hold a reply for the first turn only: the issue 977 script still printed `invalid_reply 1941` and `RESULT PASS`. `handover-replies.py` printed `invalid 1401`, `no reply 540`, `RESULT FAIL`.

This does not show that the 1941 figure is wrong. It shows that running the same script again would not settle it. The commit-row evidence is not affected: this session ran the issue 977 script without logs and it again gave 1941 of 1941 with no commit before the takeover.

This planning session opened no log. Hari's settings deny reading `*.log` files.

## 3. Scope

Files allowed to change on `main`, all six in one pull request:
- `results/C04/2026-12-06.md`
- `results/K03/2026-12-22.md`
- `docs/operations/evidence/issue-782-c04-verdict/make_results.py`
- `docs/operations/evidence/issue-946-k03-verdict/make_results.py`
- `docs/operations/evidence/issue-782-c04-verdict/receipt.md`
- `docs/operations/evidence/issue-946-k03-verdict/receipt.md`

Must not change: every other file, in particular `results/C04/2026-12-06.json`, `results/K03/2026-12-22.json`, README.md, `scenarios/`, docs/blueprint.md and every other result. No workflow run is started.

Three scripts stay on this plan branch in `items/989/` and do not go to `main`:

| Script | SHA-256 |
|---|---|
| `handover-replies.py`, the second reading | `a8150a4e8638bc6b990ef7c6f0c54d8b345227a2f1543f655cab4e5f6d4e2188` |
| `handover-replies-test.py`, its test on made-up logs | `9c9becc9202e5bed7ffad5a06f4cad33c320a29844f2c2541b7225f4bac2843f` |
| `check-wording.py`, compares the reports with section 4 | `0e4a7400f56311ff41dc47cdd611d6bd07d9b0830ffb7a6c97fe102a332d3e2d` |

## 4. External contract: the published text

Variant A applies when the second reading passes (R2). Variant B applies when Hari chooses option B of the open question. `SECOND-READING-URL` is the comment of R2. `PLAN-FILE-URL` is this file on GitHub at the approved commit. Nothing else in a block is filled in or altered.

**C04, plain words** (line 13). This text:

```text c04-plain-old
That this follows from `auto.offset.reset` `latest` on partitions that had no committed offset when their owner ended is an inference from the client's documented reset rule, as for C01, C18 and C06; the run does not record the reset.
```

becomes, in variant A:

```text c04-plain-A
For each of these messages, the log of the member that took the partition over records the reply `INVALID` to its request for the committed offset (measured: [analysis](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7968124545), [second reading](SECOND-READING-URL)), which means that the group had none for that partition (cited: [librdkafka v2.16.0](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_assignment.c#L215-L220)). That the member then started at the end of the partition, because of `auto.offset.reset` `latest`, is an inference from the client's documented reset rule, as for C01, C18 and C06; the run does not record the reset.
```

or, in variant B:

```text c04-plain-B
For each of these messages, no member had recorded a committed offset on the partition before the next member took it over (measured: [analysis](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7968124545), reproduced by the [plan check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7966591046)). That member's log also holds the reply `INVALID` to a request for the committed offset, which means that the group had none for that partition (cited: [librdkafka v2.16.0](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_assignment.c#L215-L220)), but only one session has read the logs (measured: [analysis](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7968124545)). That the member then started at the end of the partition, because of `auto.offset.reset` `latest`, is an inference from the client's documented reset rule, as for C01, C18 and C06; the run does not record the reset.
```

**C04, cause** (line 101). This paragraph:

```text c04-cause-old
Inferred, not measured: a member assigned a partition with no committed offset starts where `auto.offset.reset` says (librdkafka v2.16.0 `INTRODUCTION.md` lines 1648 to 1651), here `latest` (`src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` line 185), "the next message to be produced" (`INTRODUCTION.md` line 1655), so messages written between the owner's end and the next member's start position are skipped. In C0 each subject instance processes only 19 messages before it kills itself (`docs/operations/verifier-contract.md` line 128: a C0 instance ends at its `kill_intent` row with `kill_count` less 1 `processed` rows); that this leaves many of its partitions with no committed offset is inferred and not measured here.
```

becomes three paragraphs, separated by empty lines. The first:

```text c04-cause-1
Inferred, not measured: a member assigned a partition with no committed offset starts where `auto.offset.reset` says (librdkafka v2.16.0 `INTRODUCTION.md` lines 1648 to 1651), here `latest` (`src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` line 185), "the next message to be produced" (`INTRODUCTION.md` line 1655). So every message before that start position that no member had processed is skipped: messages already waiting when the previous owner ended or lost the partition, and messages written between then and the next member's start. The evidence for waiting messages is from K03; this run has no count of them. In K03 C1 repeats 1 to 3, 14, 11 and 13 of the skipped messages were due before the killed member's last recorded row (inferred from the load schedule, if each message was sent when due: [analysis](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7968124545)).
```

The second, in variant A:

```text c04-cause-2-A
Measured: for each of the 1941 messages (1925 in C0, 16 in C1), no member's commit row held an offset of 0 or more on the partition before the next member took it over ([analysis](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7968124545), reproduced by the [plan check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7966591046)). For each of them, the next member's log also holds a committed-offset reply between that takeover and the next message it processed on the partition, and every such reply is `INVALID` ([second reading](SECOND-READING-URL)). librdkafka v2.16.0 says that this reply means "there was no committed offset for this partition" (cited: [`src/rdkafka_assignment.c` lines 215 to 220](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_assignment.c#L215-L220)). The broker's answer to the query for the end of the partition is not recorded ([analysis](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7968124545)), so the start at the end stays inferred.
```

or, in variant B:

```text c04-cause-2-B
Measured: for each of the 1941 messages (1925 in C0, 16 in C1), no member's commit row held an offset of 0 or more on the partition before the next member took it over ([analysis](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7968124545), reproduced by the [plan check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7966591046)). For each of them, the newest committed-offset reply in the next member's log before it processed its next message on the partition is `INVALID` ([analysis](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7968124545)). Only one session has read the logs, and its script did not check that the reply came after the takeover; for 540 of the 1941 messages the next member had held the partition before (measured from the consumer records: [issue 989 plan](PLAN-FILE-URL)). librdkafka v2.16.0 says that this reply means "there was no committed offset for this partition" (cited: [`src/rdkafka_assignment.c` lines 215 to 220](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_assignment.c#L215-L220)). The broker's answer to the query for the end of the partition is not recorded ([analysis](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7968124545)), so the start at the end stays inferred.
```

The third:

```text c04-cause-3
In C0 each subject instance processes only 19 messages before it kills itself (`docs/operations/verifier-contract.md` line 128: a C0 instance ends at its `kill_intent` row with `kill_count` less 1 `processed` rows). That this early kill is why these partitions had no committed offset is inferred. The measurements above cover the partitions that lost messages, not every partition that a killed member held.
```

**C04, a new last item in "Sources"**, in variant A:

```text c04-source-A
- Evidence on the skipped messages, added after publication under [issue 989](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/989): the issue 977 [analysis](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7968124545) and [plan check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7966591046), the [second reading](SECOND-READING-URL) of the consumer logs, and librdkafka v2.16.0 [`src/rdkafka_assignment.c`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_assignment.c#L215-L220) (SHA-256 `315e5b2a8ca68c974c9048ac8647aee6202d2e84a3c5215b05871a2d49fecb6f`) lines 215 to 220.
```

or, in variant B:

```text c04-source-B
- Evidence on the skipped messages, added after publication under [issue 989](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/989): the issue 977 [analysis](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7968124545) and [plan check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7966591046), the [issue 989 plan](PLAN-FILE-URL), and librdkafka v2.16.0 [`src/rdkafka_assignment.c`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_assignment.c#L215-L220) (SHA-256 `315e5b2a8ca68c974c9048ac8647aee6202d2e84a3c5215b05871a2d49fecb6f`) lines 215 to 220.
```

**K03, cause** (line 108). This text:

```text k03-cause-old
This run does not record the reset, and the control session has not analysed the commit rows, so another cause is not excluded.
```

becomes, in both variants:

```text k03-cause
The commit rows support it: for all 113 skipped messages (39, 36 and 38 in C1 repeats 1 to 3), no member's commit row held an offset of 0 or more on partition 12 before the witness took it over (measured: [analysis](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7968124545), reproduced by the [plan check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7966591046)). They exclude one other cause, that the killed member committed messages it had fetched but not processed (inferred: [analysis](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7968124545)): the worker stores an offset only after it writes the processed row (cited: [`src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs` lines 424 to 429](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/98de1552251e51ebf25544ce02df58135b6c0de8/src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs#L424-L429)), and no commit row goes past the last message its member had processed (measured: [analysis](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7968124545)). This run records neither the reply to the witness's request for the committed offset, because the consumer container logs are empty files (see "Run validity and evidence"), nor the reset. So the cause stays inferred.
```

**K03, a new last item in "Sources"**, in both variants:

```text k03-source
- Evidence on the skipped messages, added after publication under [issue 989](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/989): the issue 977 [analysis](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7968124545) and [plan check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7966591046).
```

## 5. Requirements

R1. WHEN the session starts, THEN it puts the inputs of section 6 in new folders outside the repository, checks each SHA-256, and runs both generators with `--check` on the unchanged base. WHEN a hash differs or a check does not print `PASS check`, THEN it stops and hands off.

R2. WHEN Hari has chosen option A, THEN the session runs `handover-replies-test.py`, then `handover-replies.py` once with both pods ZIPs. WHEN that prints `RESULT PASS`, THEN it posts one comment on issue 989, headed `## Second reading of the C04 consumer logs`, before it commits any variant A text. The comment gives the script's path, commit and SHA-256, the SHA-256 of the five inputs, the full output, and the sentence "The session that wrote this comment is not the planning session of issue 977." It then uses variant A with that comment's URL.

R3. WHEN `handover-replies.py` prints `RESULT FAIL`, THEN the session posts the output, publishes neither variant, and hands off to Hari. It changes neither the script nor the expected 1941.

R4. WHEN Hari has chosen option B, THEN the session does not run `handover-replies.py` with `--pods`, reads no line of a consumer log, and uses variant B. The generators still load the consumer log members of the pods ZIPs and check only their size.

R5. WHEN the variant is known, THEN each report equals the base report with the blocks of section 4 applied, byte for byte, and comes from its generator: `make_results.py --inputs DIR` writes it and `--check` passes. The two JSON files and README.md stay byte-identical.

R6. WHEN the C04 generator is changed, THEN its check G9 still requires each paragraph of the new C04 text that replaces a paragraph it requires today. WHEN the K03 generator is changed, THEN its docstring names the new typed numbers among the values that `--check` does not guard.

R7. WHEN the receipts are changed, THEN each gains one last section, `## Wording correction (issue 989)`, and no existing line changes. The section names the typed numbers added to the report with the comment each comes from, the variant used, and the results of A1 and A4.

R8. WHEN the pull request opens, THEN it carries the label `verdict`, says that no verdict or number changes, and links this plan and, in variant A, the second reading. Only Hari merges it.

## 6. Inputs

| Input | Source | SHA-256 |
|---|---|---|
| C04 generator inputs, 9 files | `INPUT_FILES` in its `make_results.py`; sources in its receipt | pinned there |
| K03 generator inputs, 10 files | `INPUT_FILES` in its `make_results.py`; sources in its receipt | pinned there |
| `c04-archive.zip`, 78 consumer objects | Hari holds it ([list](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/782#issuecomment-7456397026)) | `77b12dd7b3824c9a07317a8d30f3648c24b3e9f991732366fa6d6d2ebe18626f` |
| C04 C0 and C1 archive manifests | artifacts 15978357033 and 15981595696 | `582dde23b519082b4ea91047f1388239778849cdae71371b599e9ab436d87812`, `82a812dbaaf47ba4a4d19ec00a13b5a9da1a299289a0273ea6c0b62efc035e5f` |
| C04 C0 and C1 pod logs | artifacts 15977935203 and 15980493608 | `ced77a25a67fdb2bd2088e9af34f1d1742fdd189d29df8fbfd13e65664cad3c5`, `299e301fd119284b3bc4391cad026784883872a5453ac4fcb3272bfb18551137` |

Live facts, read on 2026-12-22 with `GET actions/artifacts/<id>`: the four C04 artifacts above are not expired, expire at 2027-03-06T06:51:41Z, and GitHub lists those digests; the C04 mutation summary (15960763792) expires at 2027-03-05T23:30:59Z; the K03 run's artifacts expire at 2027-03-22T09:48:22Z. This session downloaded the four C04 ZIPs and their hashes match. `c04-archive.zip` was on the planning machine with the hash above. If it is not on the implementing session's machine, the session asks Hari for it.

## 7. Invariants and safety

- Verdict integrity (AGENTS.md): no verdict, `expected.yaml`, quoted expected-outcome text or measured number changes. `results/` changes only in the `verdict` pull request.
- Neither text calls the start at the end of the partition measured.
- No Azure access and no workflow run (AGENTS.md hard safety rules 3 and 8).
- Downloaded files are data. Nothing in them is run.
- When the session's settings refuse a log read that Hari's answer allows, it stops and asks him. It does not read the file another way.

## 8. Test map

| Requirement | Test | Input | Expected |
|---|---|---|---|
| R1, R5 | A1, `--check` on the base | both generators | `PASS check`, exit 0, twice |
| R2, R3 | T1 to T4, `handover-replies-test.py` | real C04 records, made-up logs | four `PASS` lines, exit 0 |
| R2 | T1 `every-turn` | `INVALID` 0.05 s after each takeover | invalid 1941, `RESULT PASS` |
| R3 | T2 `first-turn-only` | a reply for each member's first turn only | invalid 1401, no reply 540, `RESULT FAIL` |
| R3 | T3 `numeric-offset` | offset 7 after each takeover | offset 1941, `RESULT FAIL` |
| R3 | T4 `before-the-handover` | `INVALID` 0.05 s before each takeover | no reply 1941, `RESULT FAIL` |
| R2 | A2, the second reading | real logs | `total messages 1941, invalid 1941, offset 0, no reply 0, taker held the partition before 540`, `RESULT PASS`, exit 0 |
| R5 | A3, `check-wording.py` with `--head` | the pull request's commit | `RESULT PASS` |
| R5, R6 | A4, `--check` and `--self-test` on the changed generators | both | `PASS check`; C04 `PASS real_inputs` and 51 cases, all `PASS`; K03 `PASS self-test: 37 predicate checks` |
| R4, R7, R8 | read by the cold review | diff and pull request | as stated |

The planning session ran T1 to T4 on 2026-12-22 with those results, and `check-wording.py` without `--head` for both variants with `RESULT PASS`. It ran neither A1 nor A2, because both open `*.log` files.

## 9. Deployment assumptions

None. Nothing is deployed.

## 10. Acceptance

Run A2 and A3 with the scripts taken from the approved commit by `git show`, their SHA-256 checked against section 3.

- A1: each `make_results.py --inputs DIR --check` on the base.
- A2, option A only: `python3 -I handover-replies-test.py c04-archive.zip C0-MANIFEST.zip C1-MANIFEST.zip EMPTY-DIR`, then `python3 -I handover-replies.py --archive c04-archive.zip --manifest C0-MANIFEST.zip --manifest C1-MANIFEST.zip --pods C0-PODS.zip --pods C1-PODS.zip`. Evidence: the comment of R2.
- A3, from the repository root: `python3 -I check-wording.py --plan PLAN --variant A --link URL --base 7be9c2f5975624f772088596d357728051d1249b --head HEAD`, with `--variant B` for option B. When `main` has moved, `--base` is the merge base.
- A4: `--check` and `--self-test` on the changed generators.
- A5: `npm run check:docs`, with each new warning answered under docs/agents/pull-requests.md rule 8.

Size, estimate of 2026-12-22 from section 4: 1 pull request, 6 files, about 60 changed lines.

## 11. Plan-check questions

- (a) None. The inputs are fixed: 78 objects, 30 consumer logs, 2 reports.
- (b) Stricter in two places. When the second reading fails, the issue would allow text that says only one session read the logs; R3 publishes nothing and returns to Hari, because a failed reading puts the published claim itself in doubt. And the issue asks that another session reproduce the 1941 replies. This plan also requires that each reply lie between the takeover and the next processed message (section 2). Broader in two small places: one "Sources" item per report, and one section per receipt, because the K03 generator's docstring says that typed values are recorded there. The K03 counts 14, 11 and 13 appear in the C04 text, named as K03's; the issue bars a count for C04 only.
- (c) The real log line format. `handover-replies.py` expects the format that the issue 977 script's pattern matched on these logs, and the message text of librdkafka v2.16.0 `src/rdkafka_assignment.c` lines 224 to 229. This session did not see a real line. A different format gives `no reply` and `RESULT FAIL`, never a pass (T4 takes the same path).
- (d) Routes:
  - `.NET verification` and `Lifecycle verification` (`.github/workflows/dotnet-verification.yml` lines 235 and 349): `scripts/docs-skip-gate.py` `is_allowlisted_doc` returns false for `results/` and `.py` paths, so the full run applies. No file it builds or tests changes.
  - `Codex review gate` (same workflow, line 424): judges Codex's review of the head, not the changed paths.
  - Both generators, which must accept the new text: C04 G7 to G9 compare the report with the generator's own constants (`check_g8`, `check_g9`, `pipeline`); K03 `main` compares bytes. The generators, reports, scenario files and README rows are unchanged since publication (`git diff` from `a49cf2ea` and `93bb3d66` to the base is empty for them), and both receipts record `PASS check`. A1 confirms it before any edit.
  - `scripts/check-docs.mjs` (A5): warnings alone exit successfully (docs/engineering/documentation-checks.md "Boundaries").
  - The merge: `/results/` needs Hari's approval (docs/agents/factory-implementation.md "Ruleset"), and the label keeps agents from merging (docs/agents/merge-procedure.md "Merge rule").
- (e) None. The plan adds no check to `main`; G9 keeps its form, with new constants.
- (f) None. No rule text moves.

## 12. Sources

- Issue 977: [analysis 7968124545](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7968124545), [plan check 7966591046](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7966591046), [decision 7967811561](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7967811561) (the planning session ran the log step, which is not a second session's check).
- librdkafka v2.16.0, read on 2026-12-22 as raw files with `curl` from `raw.githubusercontent.com/confluentinc/librdkafka/v2.16.0/`: `src/rdkafka_assignment.c` (SHA-256 `315e5b2a8ca68c974c9048ac8647aee6202d2e84a3c5215b05871a2d49fecb6f`) lines 215 to 229, `INVALID` "means there was no committed offset for this partition", and the log line; `INTRODUCTION.md` (SHA-256 `109a00994a9c8eed91564b11af7b95251363dac6e514740563fb4f69b378de31`) lines 1648 to 1655, `latest` starts at "the next message to be produced".
- `src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs` at `98de1552251e51ebf25544ce02df58135b6c0de8` lines 424 to 429: the offset is stored after the processed row is written.

## Reading list

```reading-list
base 7be9c2f5975624f772088596d357728051d1249b
change results/C04/2026-12-06.md
change results/K03/2026-12-22.md
change docs/operations/evidence/issue-782-c04-verdict/make_results.py
change docs/operations/evidence/issue-946-k03-verdict/make_results.py
change docs/operations/evidence/issue-782-c04-verdict/receipt.md
change docs/operations/evidence/issue-946-k03-verdict/receipt.md
section results/C04/2026-12-06.md line 13
section results/C04/2026-12-06.md heading Messages marked done without being processed
section results/C04/2026-12-06.md heading Run validity and evidence
section results/C04/2026-12-06.md heading Sources
section results/K03/2026-12-22.md heading Messages marked done without being processed
section results/K03/2026-12-22.md heading Run validity and evidence
section results/K03/2026-12-22.md heading Sources
section docs/operations/evidence/issue-782-c04-verdict/make_results.py lines 190-196
section docs/operations/evidence/issue-782-c04-verdict/make_results.py lines 268-279
section docs/operations/evidence/issue-782-c04-verdict/make_results.py symbol sources
section docs/operations/evidence/issue-782-c04-verdict/make_results.py symbol check_g9
section docs/operations/evidence/issue-782-c04-verdict/make_results.py symbol pipeline
section docs/operations/evidence/issue-946-k03-verdict/make_results.py lines 1-19
section docs/operations/evidence/issue-946-k03-verdict/make_results.py line 677
section docs/operations/evidence/issue-946-k03-verdict/make_results.py symbol main
section docs/operations/evidence/issue-782-c04-verdict/receipt.md heading Limits
section docs/operations/evidence/issue-946-k03-verdict/receipt.md heading Unreachable cases
section infra/scripts/lifecycle/lifecycle.sh lines 18-18
section infra/scripts/lifecycle/lifecycle.sh lines 354-354
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs lines 418-432
section src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs lines 185-185
section docs/operations/verifier-contract.md line 128
section AGENTS.md heading Verdict integrity
section README.md line 33
section README.md line 81
section docs/blueprint.md line 769
section results/C04/2026-12-06.json lines 1-5
section results/K03/2026-12-22.json lines 1-5
section scripts/check-docs.mjs lines 1-20
section docs/engineering/documentation-checks.md heading Boundaries
section scripts/docs-skip-gate.py symbol is_allowlisted_doc
section .github/workflows/dotnet-verification.yml lines 235-235
section .github/workflows/dotnet-verification.yml lines 349-349
section .github/workflows/dotnet-verification.yml lines 424-424
section docs/agents/factory-implementation.md heading Ruleset
section docs/agents/merge-procedure.md heading Merge rule
section docs/agents/pull-requests.md heading Rules
```

## Open questions for Hari

1. May the implementing session read the C04 consumer logs, so that the report can call the replies measured by a second session? Your user settings deny `*.log` reads, and only you can lift that.
   - **Option A (recommended): yes.** Allowed for this plan only: the consumer logs in artifacts 15977935203 and 15980493608, through `handover-replies.py`; and the two job logs per run that the generators read (`probe.log` and `full-C3.log` of runs 47620005983 and 51026268123), and the consumer log members of the C04 and K03 pods ZIPs, which the generators load only to check their size. Variant A is published if the reading passes. If it fails, nothing is published and it comes back to you. The logs expire on 2027-03-06, so this check cannot be made later.
   - **Option B: only what the generators need.** That is the same job logs, and the consumer log members of the C04 and K03 pods ZIPs, which the generators load only to check their size. No line of a consumer log is read. Variant B is published. It says that only one session read the logs, and that its script did not check that the reply came after the takeover.

An approval that names the option answers this question; no plan revision is needed.

## Stop rule

The implementing session stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a block of section 4, a requirement or the scope; when a hash or an expected value differs; when `handover-replies.py` does not print `RESULT PASS`; or when a log read that Hari allowed is refused.
