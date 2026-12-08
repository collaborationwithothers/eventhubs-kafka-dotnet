# Usage producer provenance

## Goal and authority

Keep tool software versions as provenance and qualify usage by the existing capture formats and evidence checks. This implements [Hari's producer-version decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7508589830) for [issue 682](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682). The [approved comparison](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/1dbfbe1ff7d9e15ab8377e71bff7703f0dd78abf/items/682/plan-authority-and-usage.md#L313-L329) and [after-helper result](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7507767901) still govern the task, quality criteria, frozen inputs and comparison metrics. Elapsed time is outside the comparison.

Base main: `ecf3a1bbbc94548f2064e9bf09e6c87dc330e76b`.

## Scope

One pull request changes `scripts/session-usage.py` and `scripts/tests/test_session_usage.py` only. Estimate on 2026-12-08: two files, 30 to 65 changed lines, based on the source-format dispatch, two producer checks and the existing table-driven fixtures. Keep collector output, publisher, learner, hooks, credentials, infrastructure, workflows, scenarios and results unchanged. No model task or Braintrust write is required to merge this pull request.

## External contracts

The manifest's `source_version` selects an existing capture format. Preserve every supported adapter and `source_version` literal, including historical format labels that happen to resemble a tool version, and preserve the current dispatch. The `producer_version` in a whole-session export or a `braintrust-observed-v2` envelope is a required JSON string of 1 to 128 characters. It records the tool's version without an equality, range or allowlist check. Leave that field in the private source, never relabel it to another version to pass the collector. Legacy envelopes without a separate `producer_version` gain no required field.

The whole-session schema remains version 1. A valid provenance value grants no exemption to supported-format, source identity, known model, coverage, close, custody, lineage, response, readback or token checks. Keep the version-1 output keys, `source_version` reporting, nullable fields, error text and exit codes. The [publisher report contract](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/ecf3a1bbbc94548f2064e9bf09e6c87dc330e76b/scripts/publish-session-usage.py#L176-L194) continues to consume exactly the current output.

## Numbered requirements and enforced checks

1. WHEN any supported whole-session input differs only by a valid producer string, THEN read the same format and produce the same report after the same evidence checks. Unsupported format or bad schema still exits 4 with stderr `session-usage: source error` and empty stdout.
2. WHEN a `braintrust-observed-v2` input differs only by a valid producer string, THEN produce the identical observed-window report. The envelope still has exactly `producer_version` and `data`. Do not extend observed-window coverage.
3. WHEN either version-bearing envelope omits `producer_version` or supplies an invalid value, THEN exit 4 with existing source-error text and empty stdout. Missing or conflicting evidence still fails its existing check, or produces its current incomplete report and nulls. Neither accepting a different producer nor leaving it unknown authorizes a new format.
4. WHEN the merged collector reads the exact retained Cloud export listed below, THEN it must preserve the producer as `2.1.339` in that private artifact and return the proved whole-session counts. Use the collection and exhaustion rules below. Never publish a private capture path, raw artifact, prompt, credential or cost.

## Invariants and safety

Keep manifest bounds and custody, hashes and receipt semantics, legacy format validation, root and descendant accounting, and exit status conventions. Keep all existing fixtures and assertions except the one assertion that expressly enforces the superseded producer equality. Replace that assertion with a check of the full identical observed report for the same fixture and add a malformed producer rejection. For any additional existing fixture rejected by a newly enforced check, change it only to satisfy the new check without removing an assertion or its boundary, or keep an intentionally invalid input and update only its literal expected result. Record any fixture change and its forcing check in the pull request.

## Test map

| Requirement | Named test or evidence | Literal acceptance |
| --- | --- | --- |
| 1 | `test_whole_session_producer_version_is_provenance` using each of `whole_claude_local`, `whole_claude_cloud`, `whole_codex`, and `whole_antigravity` | Preserve the existing fixture and its assertions. Change only the producer string to each of `"v"`, `"2.1.339"`, and `"v" * 128`. Exit 0 and an identical report for each adapter, including `whole_session` and `complete=true`. A previously unknown manifest selector such as `braintrust-whole-v9` remains exit 4 with empty stdout. |
| 2 | Existing `test_qualified_observed_version_dispatch` with the observed Cloud fixture | Replace the exact inequality rejection for `"2.1.336"` with full report equality under `"2.1.336"` and `"2.1.339"`. Expected `observed_window`, `complete=false`, exit 3. Keep existing missing and extra key checks. |
| 3 | `test_version_bearing_envelopes_reject_malformed_provenance`, existing whole-session closure and reconciliation tests | On the whole Cloud and observed-v2 Cloud fixtures, reject missing producer, `null`, `7`, `""` and `"v" * 129`. Exit 4 with empty stdout and exact source-error stderr. Existing incomplete, invalid format, token, custody and drain tests remain. |
| 4 | Retained Cloud offline compatibility proof and one post-merge collector invocation | SHA-256 `b9e69bc7beb3aaca1c5b6ab5e011f4d01e5bdb4b4f60ea94a99c29fa2aead93e`. Expect 18 model steps, 0 human requests, 1598890 input, 7167 output, 1553173 cached input, 44696 cache-write input and null reasoning-output tokens. The [scratch preflight](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7507767901) produced these results using all remaining collector checks on the retained closed capture. |

## Deployment assumptions

The pull request is offline. Synthetic tests cover the selectors and producer check. The retained Cloud source was read after a fresh hosted launch completed native close while idle, then tested on the local retained projection without a new model request or service write. The post-merge collection uses that projection, not the availability of the old hosted runtime. The Mac retry is independent of merge. A model-free test reproduced the Claude Code Bash failure with an unreadable synthetic Git config and passed when the helper command ignored ambient Git config. This does not prove either live failure had that cause. The Mac launch might fail even after preflight. Its one-attempt limit and failure path below apply.

## Acceptance commands and evidence

- `python3 -m unittest discover -s scripts/tests -p test_session_usage.py` with the test-map outcomes.
- `python3 scripts/session-usage.py --help` must list the same supported source format selectors and exit semantics.
- `npm run check:docs` and `git diff --check` before cold review, under [the pull request rules](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/ecf3a1bbbc94548f2064e9bf09e6c87dc330e76b/docs/agents/pull-requests.md#L21). Apply the hosted final-head verification and protected-path review.
- After merge, one `python3 scripts/session-usage.py --manifest ABS` with an owner-only version-1 manifest of up to four complete, selected exports. Use the dispositions below. Record its exit status, coverage, aggregate measurements, accepted quality and collector output digest on the issue. Keep raw evidence outside Git. A missing path or mismatch is a gap, not a trigger to rerun a model automatically.

## Deferred work

| Item | Bound, owner, stage, evidence and exhaustion |
| --- | --- |
| Finish the helper comparison | The assigned Codex successor works after this pull request merges. Reuse the two accepted local exports and retained Cloud export, within the existing approved task and model definitions. The [baseline](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7453332913) and [after results](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7507767901) identify the evidence. Use the frozen task, models, source `d9eb130adbf77bfe148db44f2c90eabf465e0871` and packet SHA-256 `998c344b4ebb3fb692e63a0ff3cefa4f3f26c557286310e880a38a079a189c02`. Allow one Claude Code local replacement at the original model configuration, after one loopback mock preflight on the exact scratch launcher. Require `GIT_CONFIG_NOSYSTEM=1` and `GIT_CONFIG_GLOBAL=/dev/null` on its `factory-issue-context` wrapper, private writable snapshot placement, replay-only GitHub routes, a complete helper result plus a verified snapshot in preflight, and capture writes scoped to the new run directory. The fresh local run uses the existing closed-stdin launch and a 600-second process bound. Do not fall back to manual issue reads if the helper fails. The output must still include the two controlling tracker decisions and marked reaction. Record failure, timeout, missing model, or mismatch as a gap and continue. Zero hosted launches and zero inserts. Use at most one post-merge combined collector invocation for the selected collection. Compare every accepted pair, disclose version differences, leave incomplete fields null, and avoid a four-environment conclusion if a pair is absent. |
| Routine Braintrust use and reviewed lesson trial | Keep the [merged routine-observation plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/c8f71977aad1434b34f4cde3978f5893cf2b3421/items/682/plan-routine-braintrust-operation.md#L73-L79) deferred gates. The next planning or control session selects naturally occurring supported work and prepares a checked bound for capture, exact readback, and lesson reuse at accepted quality, including all lesson production and grading effort. No additional model work or inserts are granted by this row. The factory telemetry issue remains open. |

## Plan-check answers

1. Runtime-sized work is capped by the current collector limits and the one local replacement and one collection above. The fixtures, retained inputs and preflight are bounded. Exhaustion means record the gap and continue.
2. The plan implements the producer-version decision without changing schemas or completeness tests. The one local replacement is a new bounded authorization after the previous repeat failed. No previous measurements are replaced silently.
3. The private retained inputs and observed post-close data exist and were exercised in the [compatibility preflight](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7507767901). Current local signed-in readiness and final native close are checked at their execution stage. Failure leaves the comparison incomplete.
4. Collector routes on base main: `scripts/session-usage.py:19-29,316-322` select known formats, `:565-574,745-747,855-864` contain the two producer decision points, and `:2798-2822,2882-2914,2923-2953` keep evidence and CLI rules. The publisher checks the same report shape at `scripts/publish-session-usage.py:176-194`; it receives no added output fields. The local helper and source checks stay the [approved paired procedure](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/1dbfbe1ff7d9e15ab8377e71bff7703f0dd78abf/items/682/plan-authority-and-usage.md#L313-L329). Python acceptance uses `scripts/tests/test_session_usage.py:738-780,1564-1634`. The non-docs path uses the existing verification classification in `scripts/docs-skip-gate.py:141-167`, aggregate status in `.github/workflows/dotnet-verification.yml:234-280`, Lifecycle and hosted review jobs in `:332-425`, and `.github/workflows/docs-advisory.yml:4-5,21-23`. Both changed files remain under the existing protected-path policy in `docs/agents/factory-implementation.md` "Ruleset".

## Sources

Pinned base sources in the route answers, the issue decisions and capture evidence above, and the [Claude Code sandbox documentation](https://code.claude.com/docs/en/sandboxing) for the probe's sandbox scope. The Git-config isolation result is measured in the recorded loopback preflight, not inferred from the documentation.

## Open questions for Hari

None.

## Stop rule

Stop and hand off if work needs a new capture schema, output field, scope boundary or live cap. A failed local attempt or retained readback leaves the corresponding comparison incomplete. No second comparison collection is authorized by this plan.
