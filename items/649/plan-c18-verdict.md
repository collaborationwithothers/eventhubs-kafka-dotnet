# C18 verdict contract-grade plan

Revision: 3. Base commit: `main` at `ff68862d3e89bde9b1dad6a5a08597180fbb59f3`.

This plan covers two pull requests, in order. The first adds a manual workflow that copies, from the private evidence archive, only the consumer-record rows needed to explain the messages marked done without being processed; Hari merges it and one dispatch follows. The second publishes the C18 evidence pack and proposed verdict from run 46239450604: recomputed from the phase candidates, all four hypotheses hold, so the expected outcome selects `confirmed`, and the `committed_never_processed` finding (6 messages under `Close`, 70 under `Dispose`) is attributed per message from the extracted rows.

Item: C18, graceful shutdown on SIGTERM, `Close` (C0) versus `Dispose` only (C1) [issue #649; parent #597, split entry 5]. Workload data is synthetic. Every number below is copied from a pinned run artifact or a cited source, or computed from them by script on 2026-11-29; no number is an estimate unless labelled.

## 1. What changed

Revision 3 applies [decision 7255780033](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/649#issuecomment-7255780033) (Hari's thumbs-up reported by `scripts/decision-log.py --issue 649 --issue 597`, exit 0), which adopts the findings of the [revision 2 check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/649#issuecomment-7255629257) as that check words them. Changes since revision 2 (commit `6b69814383a7f2b6d5a0c736a5139da6c1eff11b`):
- Decision point 1: Hari accepts by name the two live assumptions of the one extract dispatch. Section 8 records the acceptance with its link, and "Open questions for Hari" (section 15) is `None`.
- Decision point 2 (check finding 2, fix (i)): the extract job gains the step `azure_session`, the renewable Azure CLI session wrapper of `scenario.yml` lines 137 to 150, verbatim (section 4A.2). RA1 (section 5A), `test_workflow_trigger_and_steps` (section 7A) and deployment assumption 1 (section 8) are updated with the check's literal text.
- Decision point 3 (check finding 3): the term `C_wit(p)`, label `A`'s added condition, the field `witness_committed_before_handover`, the report column `Other member committed before handover` (sections 4.3 and 4.6), and the self-test case `attr_witness_commit` (section 7).
- Decision point 4 (check finding 4): the reset to latest is labelled an inference in the section 4.4 sentence for `A`, the all-`A` sentence of section 4.6 paragraph 3 and the all-`A` README case (section 4.7).
- Decision point 5 (check finding 5): the "that pattern" texts of section 4.6 paragraph 3 and section 4.7 now state the pattern, and the README case omits a zero-count clause.
- Decision point 6: the check's P2-1 (section 7A fixtures and `test_projection`), P2-2 (section 7 commit-row shape) and P2-3 (section 3 size basis, 271 lines) are written into this revision with the check's literal text, so the implementer applies them from the plan. P2-4 and P2-5 are notes only and change nothing.
- The base commit is unchanged: `origin/main` is still `ff68862d3e89bde9b1dad6a5a08597180fbb59f3`.

Findings 2 to 5 change a contract or pinned published wording, so this revision needs a new check (docs/agents/factory.md "Item lifecycle" step 1), as decision 7255780033 directs.

## 2. Goal and authority

Goal: publish C18's proposed verdict with the evidence pack that docs/agents/factory.md "Evidence pack" requires, from run 46239450604 only, with the two requirements the issue body carries, so Hari can approve or reject it.

Authority, in creation order. Files at `items/<issue>/state.md` are historical and not read (docs/agents/factory.md "Decision log", last paragraph).

1. [Issue body](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/649), author `haripraghash-bot` (`MEMBER`), created 2026-11-29T11:05:23Z. It names `Parent items: #597`, `Split entry: 5 (C18 verdict pull request)`, predecessor pull requests #612, #616, #617, #622, #626 and #631, and the predecessor run. Requirements: (1) attribute every `committed_never_processed` message to mechanism A, mechanism B or neither, from per-partition evidence; (2) state the guidance status of `enable.auto.offset.store` and `auto.offset.reset`; (3) change neither `scenarios/C18/expected.yaml`, the verdict rules nor anything under `results/` other than this verdict's new report. Claude Code plans and implements.
2. The requirement sources the body cites, applied through the body: [#613 control action 7254741536](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/613#issuecomment-7254741536) (attribution, mechanisms A and B, the per-partition fields) and [#613 decision 7254840798](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/613#issuecomment-7254840798) (guidance status, classification, context).
3. [Decision 7255375561](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/649#issuecomment-7255375561), 2026-11-29T11:49:31Z, `Confirmation: thumbs-up required`, thumbs-up reported. Hari: "yes to everything except" point 1, then "ok go with the workflow, option A".
   - Point 1: a prerequisite pull request adds a `workflow_dispatch`-only workflow that reads the archived objects of the repeats with `committed_never_processed` messages, checks each against its manifest SHA-256, and uploads as an artifact only the row kinds the attribution uses. Hari accepts by name that those synthetic consumer rows become public in a GitHub artifact. `bootstrap.servers` and other registration content are not uploaded. Hari merges the workflow. "The one dispatch of it on `main` is decided here." The read must finish before the run evidence is deleted (about 2027-02-27).
   - Point 2: classification option (a).
   - Point 3: the verdict pull request fixes `docs/operations/consumer-workflow.md` line 57 in one sentence.
   - Point 4: #649 adopts the standing decision ([#499 7234963031](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/499#issuecomment-7234963031), adopted for the batch by [#597 7235176688](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7235176688)) and the label decision ([#597 7237175612](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7237175612)): a revision whose fresh check has no blocking findings and no open questions is approved, and the control session records the `## Approval`.
   - It records the correction that mechanism B's premise on #613 was wrong (section 4.3).
4. [Decision 7255780033](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/649#issuecomment-7255780033), 2026-11-29T12:23:40Z, `Confirmation: thumbs-up required`, thumbs-up reported. Hari: "yes to all", for plan revision 2 at `6b69814383a7f2b6d5a0c736a5139da6c1eff11b`.
   - Point 1: Hari accepts by name the two live assumptions of the one extract dispatch (section 8).
   - Points 2 to 5: check 7255629257 findings 2 (fix (i)), 3, 4 and 5 are adopted as the check words them.
   - Point 6: the check's P2-1 to P2-3 are applied with the check's literal text; P2-4 and P2-5 are notes only.
   - A clean fresh check of the next revision is approved under decision 7255375561 point 4.

The parent [#597 decision 7254869823](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7254869823) (predecessor of this entry) is not adopted on #649; the issue body restates its predecessor, which this plan follows.

Predecessors: #612, #616, #617, #622, #626 and #631 all merged (last 2026-11-29T06:58:03Z). The run head `0f16553f64a0a636e0699c58c06b9f7f941dc2d4` is an ancestor of the base commit.

Run evidence handed over: [#613 7254680413](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/613#issuecomment-7254680413) reports per-repeat values. It is not a source; every number here was re-read from the artifacts by script, and they agree.

Design authority on `main` at the base commit, each equal to the run head (`git diff 0f16553f ff68862d -- scenarios/ src/ charts/ infra/` is empty): `scenarios/C18/expected.yaml`, `scenarios/C18/scenario.yaml`, `scenarios/profiles/c01-consumer.yaml`; docs/blueprint.md ADR-005 (line 244), ADR-022 (line 743) and "Amendment 1" (line 804), section 12 rows at lines 1239 and 1339; docs/operations/verifier-contract.md line 128; docs/agents/factory.md "Evidence pack"; AGENTS.md hard safety rules 3, 8 and 9.

Candidate selection: #649 is a child of the #597 split, entry 5. Its plan is this file. Under docs/agents/factory.md "Item lifecycle" step 3 "Split by scope", it is an ordered set of two pull requests: one new external capability (an archive read path) with its tests, and one evidence pack. Each has its own files and tests and merges green on its own.

Implementing tool: Claude Code (issue body). Planning on `claude-opus-5-5`; implementation on `claude-sonnet-5-5` (CLAUDE.md "Model bindings").

## 3. Scope

### Pull request 1, `c18-attribution-extract`

| Path | Change | Protected |
|---|---|---|
| `.github/workflows/c18-attribution-extract.yml` | new | yes, `/.*/` (hard safety rule 8; Hari merges) |
| `infra/scripts/phase/c18_attribution_extract.py` | new | no |
| `infra/scripts/tests/test_c18_attribution_extract.py` | new | no |
| `docs/operations/c18-attribution-extract.md` | new, the runbook | no |

Size estimate (estimate, 2026-11-29; basis: `.github/workflows/c18-stop-smoke.yml` at the base commit, 271 lines by `wc -l`, which has more steps, and `infra/scripts/phase/c18_stop_smoke.py`): about 90 lines of workflow, 250 of script, 300 of tests and 60 of runbook. Four files.

### Pull request 2, `C18 verdict`

| Path | Change | Protected |
|---|---|---|
| `results/C18/2026-11-29.json` | new | yes, `/results/` |
| `results/C18/2026-11-29.md` | new | yes, `/results/` |
| `README.md` | line 47, the C18 row, only | yes, `/*.md` |
| `docs/operations/consumer-workflow.md` | line 57, its second sentence only (section 4.9) | no |
| `docs/operations/evidence/issue-649-c18-verdict/make_results.py` | new | no |
| `docs/operations/evidence/issue-649-c18-verdict/receipt.md` | new | no |

The date is the run's UTC creation date, 2026-11-29 (run `created_at` 2026-11-29T07:45:33Z), as in `results/C01/2026-11-23.md`. The generator may start from a copy of `docs/operations/evidence/issue-513-c01-verdict/make_results.py` at commit `6be908bf1a46910d0ad80b574073364a1fae3e40`, where it exists (1144 lines); the directory is no longer on `main` (pull request #620 removed `docs/operations/evidence/`). This plan re-creates `docs/operations/evidence/` for this pull request's generator and receipt; #85 decision 6358395533 point 2 keeps one authored receipt per pull request.

Size estimate (estimate, 2026-11-29; basis: the C01 verdict commit 4cadadf, which added a 1272-line generator, a 78-line receipt and a 213-line report by `git show --stat`, plus this plan's attribution section): about 1100 lines for `make_results.py`, 80 for `receipt.md`, 230 for the report, 1 changed line each in `README.md` and `consumer-workflow.md`. The results JSON is generator output and is not estimated. Six files.

### Both

Paths that must not change: `scenarios/` (all, including `scenarios/C18/expected.yaml`), `src/`, `tests/`, `charts/`, `infra/` except the two new files of pull request 1, `scripts/`, `.github/` except the new workflow, `docs/blueprint.md`, `docs/agents/`, `docs/operations/` except the files named above, every other path under `results/` and `items/`, and every existing workflow's triggers (hard safety rule 8). No expected outcome, decision rule, verifier output or candidate is edited (AGENTS.md GOVERNANCE "Verdict integrity"). Neither implementer dispatches a workflow; the one dispatch of pull request 1's workflow is the control session's, under decision 7255375561 point 1 and hard safety rule 8.

The results files are generator output, kept because the verdict step requires them (docs/agents/pull-requests.md rule 8, paragraph beginning "Some Code Review Rules flag work that only Hari can approve"). The pull request description lists those findings and leaves the merge to Hari.

## 4A. Pull request 1: external contracts

### 4A.1 What the workflow reaches

Source facts at the base commit:
- The archive account accepts traffic only through its private endpoint: `public_network_access_enabled = false` (`infra/persistent/archive.tf` line 11), with a blob private endpoint (lines 46 to 53).
- The workflow identity holds `Storage Blob Data Contributor` on the `run-evidence` container (lines 19 to 28). The ephemeral `workflow_evidence_reader` assignments (`infra/ephemeral/identity.tf` lines 60 to 66) are for the ephemeral containers and are not used.
- Run evidence is deleted 90 days after creation (`archive.tf` lines 38 to 42; manifest `retention_days` 90).
- The scenario workflow's archive step runs on `runs-on: ${{ vars.PARCHWELL_RUNNER_LABEL }}` in environment `parchwell-scenarios` (`.github/workflows/scenario.yml` lines 61 to 62) and reads blobs with `az storage blob <action> --account-name <a> --container-name <c> --name <n> --auth-mode login` (`infra/scripts/phase/archive.py` lines 73 to 77).

### 4A.2 The workflow `.github/workflows/c18-attribution-extract.yml`

- `name: C18 attribution extract`. Trigger: `on: workflow_dispatch:` with no inputs, and no other trigger (hard safety rules 8 and 9).
- `permissions: {contents: read, id-token: write, actions: read}`. No `concurrency` group: the job creates and changes nothing in Azure.
- One job `extract`, `runs-on: ${{ vars.PARCHWELL_RUNNER_LABEL }}`, `environment: parchwell-scenarios`, `timeout-minutes: 30`, with `AZURE_CLIENT_ID`, `AZURE_TENANT_ID` and `AZURE_SUBSCRIPTION_ID` from secrets as in `scenario.yml`, and `GH_TOKEN: ${{ github.token }}`.
- Steps, in order, each with an `id`:
  1. `guard`: the same `main` and identifier-format check as `scenario.yml` lines 85 to 92, verbatim.
  2. `checkout`: `actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1` with `ref: ${{ github.sha }}` and `persist-credentials: false`.
  3. `login`: `azure/login@7184910d9eb2b1c5e48f7073824a90609bb9b6d6` with the three secrets.
  4. `azure_session`: the step `Enable renewable serialized Azure CLI session` of `scenario.yml` lines 137 to 150, verbatim.
  5. `extract`: `python3 infra/scripts/phase/c18_attribution_extract.py --out "$RUNNER_TEMP/c18-attribution"`.
  6. `upload`: `actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02`, `if: steps.extract.outcome == 'success'`, name `c18-attribution-46239450604-${{ github.run_id }}-${{ github.run_attempt }}`, path `$RUNNER_TEMP/c18-attribution` (written as `${{ runner.temp }}/c18-attribution`), `retention-days: 90`, `if-no-files-found: error`.
- The workflow has no committed copy under `docs/operations/workflows/`; hard safety rule 8 requires one only for a workflow that already has one.

### 4A.3 The script `infra/scripts/phase/c18_attribution_extract.py`

Constants: run ID `46239450604`; archive-manifest artifact IDs `15303504765` (C0) and `15306881303` (C1); their `archive-manifest.json` member SHA-256 values `5c1ed1f49c056fe5183a25e7813e37af51a9a66f1a5355f7400cc2d05734a274` (C0) and `112552bff324adbd1a26131c770fcce045b5164212167948620ead5724621f21` (C1); and the 18 objects below, by phase, repeat, role, `destination_name`, bytes and SHA-256, as each manifest records them (read by script on 2026-11-29). Repeats: C0 repeat 1 and C1 repeats 1 to 5, the repeats with `committed_never_processed >= 1`.

| Phase | Repeat | Role | `destination_name` | Bytes | SHA-256 |
|---|---|---|---|---|---|
| C0 | 1 | subject | `v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C0/objects/consumer-record/c18-46239450604-1/C0/r1/consumer/c18-46239450604-1-c0-r1-consumer-subject-cxsrq/record/000000.jsonl` | 64637 | `0db52608ba74066294c091add44c7cd5c351571b5190a991eb8c88f9abde71bb` |
| C0 | 1 | witness | `v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C0/objects/consumer-record/c18-46239450604-1/C0/r1/consumer/c18-46239450604-1-c0-r1-consumer-witness-jvsxv/record/000000.jsonl` | 291426 | `0cc468e0b766feeb5844e3f836846365258f57e68d2dccf2da6d50608cf16b5b` |
| C0 | 1 | result | `v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C0/objects/verifier/c18-46239450604-1/C0/r1/result.json` | 7781 | `32a8597233d00cce307ed0322b1c12e2b8a14ddcf98d90ff62ee5c9f5d921b9d` |
| C1 | 1 | subject | `v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C1/objects/consumer-record/c18-46239450604-1/C1/r1/consumer/c18-46239450604-1-c1-r1-consumer-subject-pbvg5/record/000000.jsonl` | 68041 | `e0a4b59d8e6cb5f201ea78cd12b98c5d51293c31b1ff5c7f8e8c42af5ab1d6ed` |
| C1 | 1 | witness | `v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C1/objects/consumer-record/c18-46239450604-1/C1/r1/consumer/c18-46239450604-1-c1-r1-consumer-witness-qgqqr/record/000000.jsonl` | 273894 | `8f159c1b068538579790d2838505cdcadca05729bbf6dbe3c1128ee56757d360` |
| C1 | 2 | subject | `v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C1/objects/consumer-record/c18-46239450604-1/C1/r2/consumer/c18-46239450604-1-c1-r2-consumer-subject-dknfg/record/000000.jsonl` | 69586 | `a25f0142104f4f570f983939e9cef4bf1929694989f52692e2b8f7b0bd8ac033` |
| C1 | 2 | witness | `v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C1/objects/consumer-record/c18-46239450604-1/C1/r2/consumer/c18-46239450604-1-c1-r2-consumer-witness-pbs6j/record/000000.jsonl` | 278659 | `a1623c2e80324f340356286a9a0e7ba28853f18b06f1aeeb8752f7801e5d399e` |
| C1 | 3 | subject | `v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C1/objects/consumer-record/c18-46239450604-1/C1/r3/consumer/c18-46239450604-1-c1-r3-consumer-subject-5mlbd/record/000000.jsonl` | 68164 | `6e576f61df4dfd0a7a6a3ad4bf92d03c3e8f1ea06cee2a8e289f09c094bf9e86` |
| C1 | 3 | witness | `v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C1/objects/consumer-record/c18-46239450604-1/C1/r3/consumer/c18-46239450604-1-c1-r3-consumer-witness-xxz4d/record/000000.jsonl` | 279670 | `a19f1ffac1f41a22c703bcd8285131b7e1cd552793f30c0ad0e1de8cb56726fe` |
| C1 | 4 | subject | `v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C1/objects/consumer-record/c18-46239450604-1/C1/r4/consumer/c18-46239450604-1-c1-r4-consumer-subject-7d2rb/record/000000.jsonl` | 69586 | `d40dab1366bd9f7a86e3e3bf3fb1834c7defccfe2a45b15046a9e52d36f10e8f` |
| C1 | 4 | witness | `v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C1/objects/consumer-record/c18-46239450604-1/C1/r4/consumer/c18-46239450604-1-c1-r4-consumer-witness-dbvxw/record/000000.jsonl` | 280098 | `d2880d045f2ff2bfecd2cc8772ce0cc5552c0f38f63f1be5c2dac558836b3af5` |
| C1 | 5 | subject | `v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C1/objects/consumer-record/c18-46239450604-1/C1/r5/consumer/c18-46239450604-1-c1-r5-consumer-subject-plcn5/record/000000.jsonl` | 67780 | `c4de28385179909d1d39d7c2b16ac48c0420ca8e3c696bb815bcb58a5f26195b` |
| C1 | 5 | witness | `v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C1/objects/consumer-record/c18-46239450604-1/C1/r5/consumer/c18-46239450604-1-c1-r5-consumer-witness-cbhxs/record/000000.jsonl` | 276719 | `5bc12f014b6d80303b6419bfd9218e17fba4700ba69c6902dcefc653762344cd` |
| C1 | 1 | result | `v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C1/objects/verifier/c18-46239450604-1/C1/r1/result.json` | 7781 | `c038cbff9309b710caa1d59b977ef6e8be4d1c29e8271d14ff052068b2b72b50` |
| C1 | 2 | result | `v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C1/objects/verifier/c18-46239450604-1/C1/r2/result.json` | 7845 | `4bb05902f65b990753c5ca33e380c4ffb1cf47ec667da0daf5664297d6122dc1` |
| C1 | 3 | result | `v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C1/objects/verifier/c18-46239450604-1/C1/r3/result.json` | 7846 | `d73027f632056680ff23d1d07d27275b88fff2a975fcad11e9691b17b3cbb348` |
| C1 | 4 | result | `v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C1/objects/verifier/c18-46239450604-1/C1/r4/result.json` | 7878 | `7fd8017a8558c8f47533868581899d8f901aade5d9de55484419d0628e5bffde` |
| C1 | 5 | result | `v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C1/objects/verifier/c18-46239450604-1/C1/r5/result.json` | 7933 | `4355ee8a895fcfe4a64f2c523b9f95ccf0733e90bb172252be59db3d156e1669` |

Behaviour, in order; the first failure prints `c18_attribution_extract_failed reason=<reason>` to standard error and exits 1, writing nothing under `--out`:
1. Downloads each manifest artifact ZIP through `https://api.github.com/repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/artifacts/<id>/zip` with `GH_TOKEN`, reads member `archive-manifest.json`, and requires its SHA-256 to equal the constant (`manifest_hash_mismatch`).
2. From each manifest requires `destination.container` `run-evidence` and `destination.account_host` matching `^[a-z0-9]{3,24}\.blob\.core\.windows\.net$`, and takes the account name as the part before the first dot (`manifest_destination_invalid`). Requires each of the 18 constant objects to appear in that manifest's `objects` with equal `destination_name`, `bytes`, `sha256` and `gap_code` null (`manifest_object_mismatch`).
3. Downloads each object with `az storage blob download --account-name <account> --container-name run-evidence --name <destination_name> --file <spool path> --auth-mode login --only-show-errors`, then requires its size and SHA-256 to equal the constants (`object_download_failed`, `object_hash_mismatch`). The spool is a temporary directory outside `--out`, removed on exit.
4. Parses each record object as JSON lines and each `result.json` as JSON (`object_parse_failed`).
5. Writes `--out/c18-attribution-rows.json` and `--out/extract-receipt.json` (section 4A.4) with `json.dumps(value, indent=2, ensure_ascii=True, sort_keys=False) + "\n"`.

### 4A.4 Artifact contents

`c18-attribution-rows.json`: `{"schema_version": 1, "kind": "c18_attribution_rows", "run_id": "c18-46239450604-1", "repeats": [...]}`, one entry per extracted repeat in the table's order, each exactly `{"phase", "repeat", "partitions", "subject", "witness"}`:
- `partitions`: the `result.json` `consumer.partitions` array, each entry projected to exactly `partition`, `start`, `end`, `observed`.
- `subject` and `witness`: the member's record rows in file order, keeping only these kinds and keys (key order as listed):
  - `processed`: `row_sequence`, `kind`, `partition`, `offset`, `processing_started_utc`, `processing_ended_utc`;
  - `commit`: `row_sequence`, `kind`, `error_code`, `offsets` (each entry exactly `topic`, `partition`, `offset`, `error_code`), `event_utc`;
  - `partition_event`: `row_sequence`, `kind`, `event`, `partitions`, `event_utc`;
  - `stop_observed`: `row_sequence`, `kind`, `event_utc`.

  Every other row kind (`consumer_error`, `kill_intent` and any other) and every other key (`instance_id`, `topic` of `processed`, `producer_instance_id`, `attempt_id`, `key`, `sequence`, `slow`, `source`, `outcome`, `error_reason`, `submitted`, `schema_version`) is dropped. No registration, completion, stop receipt or other object is read or uploaded.

`extract-receipt.json`: `{"schema_version": 1, "kind": "c18_attribution_extract_receipt", "github_run_id": <this run's ID as a string>, "github_run_attempt": <int>, "source_commit": <github.sha>, "source_run_id": "46239450604", "manifests": [{phase, artifact_id, sha256}], "objects": [{phase, repeat, role, destination_name, bytes, sha256, rows_read, rows_kept}]}`.

### 4A.5 Runbook `docs/operations/c18-attribution-extract.md`

Opens with two plain sentences: what the workflow copies and why. States the trigger, the identity and runner (section 4A.1 facts with their citations), the exact projection of section 4A.4, the failure reasons of section 4A.3, the deadline of section 4A.6, and that the dispatch is decided by decision 7255375561 point 1 and recorded by the control session.

### 4A.6 Deadline

The archive deletes these objects 90 days after creation, and the run's GitHub artifacts expire 2027-02-27T07:45:34Z, so the dispatch must succeed before 2027-02-27 (computed by script on 2026-11-29 from the run date plus 90 days). The extract artifact is retained 90 days from its own run, so pull request 2 must take its inputs before that artifact expires; its `expires_at` is recorded in pull request 2's receipt.

## 5A. Pull request 1: requirements

- RA1. WHEN the workflow file is read, THEN its only trigger is `workflow_dispatch` with no inputs, its permissions are exactly those of section 4A.2, it has one job with the runner, environment and timeout of section 4A.2, its steps are exactly the six of section 4A.2 in order, and every `uses:` is pinned to the full SHA given there.
- RA2. WHEN a manifest member's SHA-256 differs from its constant, THEN the script fails `manifest_hash_mismatch` and writes nothing.
- RA3. WHEN a manifest's container is not `run-evidence`, or its account host does not match the pattern, THEN `manifest_destination_invalid`.
- RA4. WHEN a constant object is absent from its manifest, or differs in `destination_name`, `bytes` or `sha256`, or has a non-null `gap_code`, THEN `manifest_object_mismatch`.
- RA5. WHEN `az` exits non-zero for an object, THEN `object_download_failed`; WHEN a downloaded object's size or SHA-256 differs, THEN `object_hash_mismatch`.
- RA6. WHEN an object does not parse, THEN `object_parse_failed`.
- RA7. WHEN every check passes, THEN the two files of section 4A.4 are written with exactly the kinds and keys listed, in the listed order, and nothing else is written under `--out`.
- RA8. WHEN `az` is called, THEN its argument list is exactly that of section 4A.3 step 3.

## 6A. Pull request 1: invariants

- The workflow triggers only on `workflow_dispatch` and is dispatched only on `main` (hard safety rules 8 and 9). No existing workflow changes.
- The job reads; it writes, deletes and changes nothing in Azure. The script calls only `az storage blob download`.
- No secret, tenant ID or subscription ID enters the repository (hard safety rule 7). The account name is read from the pinned manifest at run time, not written into the repository.
- Only the projection of section 4A.4 becomes public (decision 7255375561 point 1).
- No agent session holds Azure credentials (hard safety rule 3): tests replace `az` and the GitHub download with fakes.

## 7A. Pull request 1: test map

`infra/scripts/tests/test_c18_attribution_extract.py`, run by the required `Lifecycle verification` check (`.github/workflows/dotnet-verification.yml` line 211, `unittest discover -s infra/scripts/tests -p 'test_*.py'`). Fixtures are built in the test for one repeat, C0 repeat 1: a manifest ZIP and three fake objects, a subject record with one row of each of the kinds processed, commit, partition_event, stop_observed, consumer_error and kill_intent, a witness record with one processed row, and a result.json whose one consumer.partitions entry carries an extra key. The test patches the module's manifest hash constants and its object table to these three objects. A fake `az` writes given bytes or exits 1.

| Req | Test | Input | Expected |
|---|---|---|---|
| RA1 | `test_workflow_trigger_and_steps` | the committed workflow file, parsed as YAML | exactly `workflow_dispatch` with no inputs; permissions `{contents: read, id-token: write, actions: read}`; job `extract` with the section 4A.2 runner, environment and `timeout-minutes` 30; step ids `guard`, `checkout`, `login`, `azure_session`, `extract`, `upload` in order; each `uses:` equal to its pinned value |
| RA2 | `test_manifest_hash_mismatch` | manifest member with one byte changed | exit 1, `reason=manifest_hash_mismatch`, `--out` empty |
| RA3 | `test_container_not_run_evidence` | `destination.container` `other` | `reason=manifest_destination_invalid` |
| RA3 | `test_account_host_invalid` | `account_host` `evil.example.com` | `reason=manifest_destination_invalid` |
| RA3 | `test_account_host_boundary` | host part of 24 characters (passes) and of 25 characters (fails) | pass; `reason=manifest_destination_invalid` |
| RA4 | `test_object_missing` | one constant object removed from the manifest | `reason=manifest_object_mismatch` |
| RA4 | `test_object_gap_code` | that object's `gap_code` `"x"` | `reason=manifest_object_mismatch` |
| RA5 | `test_download_fails` | fake `az` exits 1 | `reason=object_download_failed` |
| RA5 | `test_object_hash_mismatch` | fake `az` writes one changed byte | `reason=object_hash_mismatch` |
| RA5 | `test_object_size_mismatch` | fake `az` writes one extra byte | `reason=object_hash_mismatch` |
| RA6 | `test_object_parse_failed` | a record line `{` | `reason=object_parse_failed` |
| RA7 | `test_projection` | the fixture objects | rows of kinds `processed`, `commit`, `partition_event`, `stop_observed` only, each with exactly the listed keys in order; `consumer_error` and `kill_intent` absent; the partition entry's extra key absent; receipt `rows_read` 6 and `rows_kept` 4 for the record, and `rows_read` 1 and `rows_kept` 1 for the witness record |
| RA7 | `test_out_contents` | the fixture objects | `--out` holds exactly `c18-attribution-rows.json` and `extract-receipt.json` |
| RA8 | `test_az_arguments` | the fixture objects | each fake `az` call's argument list equals section 4A.3 step 3 with the fixture account and names |

Standing fixture rule (plan rule 2), for both pull requests: when an existing test's fixture is rejected by a new check, the implementer does exactly one of (a) change the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises, or (b) where invalid input is the test's purpose, keep the input and change the expected values to exactly what the checks produce. It never removes a case, loosens an assertion or changes a check. The PR implementation notes list each change with the check that forces it; the cold review and Codex review check each listed change. No existing test is expected to change: both pull requests add files only, except the two one-line documentation edits of pull request 2.

## 4. Pull request 2: external contracts

### 4.1 Inputs

The generator reads only these inputs from one directory `$IN`, each pinned by SHA-256. Each ZIP was downloaded on 2026-11-29 through `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/artifacts/<id>/zip`, and each ZIP hash equals the artifact API `digest`. Logs came from `gh api .../actions/jobs/<id>/logs`.

| File in `$IN` | Source | SHA-256 |
|---|---|---|
| `c18-C0-candidate.zip` | artifact 15303795772, `c18-C0-candidate-46239450604-1` | `9775ae41bcb4bb7476db53999400ec6e1452f228b34b08c1095eef2f672ac31d` |
| its member `candidate.json` | | `abd69e3d603ec6f92e8b43977549661ab9705ba452fc0124b7db11ff4470c328` |
| `c18-C1-candidate.zip` | artifact 15305504614, `c18-C1-candidate-46239450604-1` | `6ba3be45016ebb2e0ac864d1f35edca11e0b880e40895180ea5657c5c83ea89f` |
| its member `candidate.json` | | `24ee54646c1b5651f6b417f4e057240bd6d621bf70a8a9dd1eae8a7a044250ba` |
| `c18-C0-archive.zip` | artifact 15303504765, `c18-C0-archive-46239450604-1` | `1de85e7c720a47275162d7f18cfb4e0a92ea307bcf8608b39cd75f63f71c5424` |
| its member `archive-receipt.json` | | `e30cefefc6ccd7ef817d7825c0069f1778567d6c70d7eb3dc40b70dac016ac10` |
| its member `archive-manifest.json` | | `5c1ed1f49c056fe5183a25e7813e37af51a9a66f1a5355f7400cc2d05734a274` |
| `c18-C1-archive.zip` | artifact 15306881303, `c18-C1-archive-46239450604-1` | `a606592e668f0905af4132a43c86742e7e5039c8fb3a907b71e3fbde3ab3ba45` |
| its member `archive-receipt.json` | | `c9a0054317a424a4bf0a1ef974ea8a0dec283a488cdb3d0c156227bd0cf05a70` |
| its member `archive-manifest.json` | | `112552bff324adbd1a26131c770fcce045b5164212167948620ead5724621f21` |
| `c18-C0-pods.zip` | artifact 15303641709, `c18-C0-pods-46239450604-1` | `bf823e3386b9134b5c67af353e6a1ed6c2b09e79d6a81adf52377e15a1e2fae8` |
| `c18-C1-pods.zip` | artifact 15305409764, `c18-C1-pods-46239450604-1` | `11e938fdf10df69037355c63a37982adb87feef67159ebba59227323882024fe` |
| `probe.log` | job 141272716754 (`probe`, ran C0) | `8da7fc71625e91d1e4d84d22b2b259289cdf7f2d2449351a4f004d21e3f38d72` |
| `full-C3.log` | job 141293866451 (`full-C3`, ran C1) | `383b6a308c7e5c55d3ace93d48ec19f43a0a75d043085cf93ae147e8c254ecca` |
| `c5-summary.zip` | artifact 15301210690, `c5-summary-46235885927-1`, of mutation run 46235885927 (section 4.8) | `746bc82280530d0c99b2baff7160d6f2b82b8b45dbb20a183418c5b802e5d5e4` |
| its member `summary.json` | | `ace69c3296789a1ad556cb1d4873262e6b0fdf5dc8c11b6a73cbca95cf657a19` |
| `c18-attribution.zip` | the artifact of pull request 1's one dispatch (section 4A.2) | pinned by the implementer at acceptance step 1, with the dispatch run ID, and recorded in the receipt |
| its members `c18-attribution-rows.json` and `extract-receipt.json` | | pinned likewise |
| `scenarios/C18/expected.yaml` | working tree, equal to the base commit and the run head | `dd5d9774e505b64fe2250ec0f7f42ee209ba6b639f7168d9572877047596acde` |
| `scenarios/C18/scenario.yaml` | working tree, equal to the base commit and the run head | `46a8156d23528db53064f69ac3a201ff4411f26a586a34c3f6003108ff427f72` |

The generator holds every pinned hash as a constant and takes no hash argument. Each archive receipt's `manifest.sha256` equals its manifest member hash. The generator reads, inside each pods ZIP and covered by its hash, for each repeat `r`: `c18-46239450604-1-c<n>-r<r>-consumer-subject/pod-stop.json` and `.../pods.stop.json`, and `c18-46239450604-1-c<n>-r<r>-consumer-witness/pods.json`. Run artifacts expire 2027-02-27T07:45:34Z. Phase mapping: `probe` ran C0 (08:05:38Z to 09:12:12Z) and `full-C3` ran C1 (09:32:17Z to 10:32:48Z) on 2026-11-29; jobs `batch`, `batch-stop` and `full-C0` were skipped.

The extract artifact is checked against the archive manifests (G6): its receipt's `source_run_id` is `46239450604`, its `manifests` hashes equal the two manifest member hashes above, and each of its `objects` entries equals, in `destination_name`, `bytes` and `sha256`, the object of that name in the pinned manifest, for exactly the 18 objects of section 4A.3.

If any pinned hash differs from a fresh download, the implementer stops under section 11.

### 4.2 Pinned outcomes

The generator recomputes each rule of `scenarios/C18/expected.yaml` from the candidates, exactly as written there, and requires these results (G3):

| Rule | Recomputed result |
|---|---|
| `configurations.C0.H1_close_hands_over_before_session_timeout` | `holds` |
| `configurations.C0.H3_close_commits_final_offsets` | `holds` |
| `configurations.C1.H2_dispose_waits_for_session_timeout` | `holds` |
| `configurations.C1.early_removal` (finding) | no finding |
| `configurations.C1.H4_dispose_skips_final_commit` | `holds` |
| `both.committed_never_processed` (finding) | finding: C0 `[6, 0, 0, 0, 0]`, C1 `[20, 10, 10, 10, 20]` |
| `both.reassignment` (recorded only) | C0 `[1340736, 883708, 1045788, 229922, 2985770]`, C1 `[37008312, 34790002, 40611114, 39646183, 40808314]` |
| `both.shutdown_margin` (recorded only) | receipt C0 `[193520, 91581, 101138, 114808, 198167]`, C1 `[74534, 55547, 19649, 273695, 78182]`; process end C0 `[190296, -33507, 415486, 377337, -101787]`, C1 `[344387, 193229, -248719, 150317, 389560]`; `shutdown_outcome` `ok` in all ten |
| `both.consumer_errors` (recorded only) | 0 for subject and witness in all ten repeats |
| `both.partition_events` (recorded only) | C0 each repeat: subject `{assigned 0, revoked 1, lost 0}`, witness `{assigned 1, revoked 2, lost 0}`; C1 each repeat: subject `{0, 0, 0}`, witness `{1, 2, 0}`; `subject_commit_entries_after_stop` C0 `[14, 15, 15, 15, 15]`, C1 `[0, 0, 0, 0, 0]` |
| `verdict` | `confirmed` |

Values are microseconds. `processed_again` per repeat: C0 `[0, 0, 0, 0, 0]`, C1 `[1, 1, 0, 1, 2]` (sum 5).

Evaluation. A repeat is `complete_valid` when its candidate repeat `status` and `consumer.status` are both `complete_valid`. Under `assessment_rules.counted_repeats`, a repeat counts for H1 and H2 when it is `complete_valid` and `consumer.reassignment.microseconds` is not null; for H3, H4 and the findings, when it is `complete_valid`. "All 5 repeats" means exactly repeats 1 to 5. For each hypothesis: `holds` when its `holds_when` is true; else `contradicted` when its `contradicted_when` is true; else `inconclusive`.
- H1 holds when all 5 are counted and each value is `< 27000000`; contradicted when all 5 are counted and at least one is `>= 27000000`.
- H3 holds when all 5 are `complete_valid` and each `counts.processed_again` is 0; contradicted when all 5 are and at least one is `>= 1`.
- H2 holds when all 5 are counted and each value is `>= 27000000` and `< 45000000`; contradicted when all 5 are counted and at least one is `>= 45000000`.
- `early_removal` is a finding when at least one counted C1 repeat is `< 27000000`. It can never be G3's first difference: a C1 value below 27000000 already changes H2's row, which G3 compares first; the receipt states this unreachable case.
- H4 holds when all 5 are `complete_valid` and the sum of `counts.processed_again` is `>= 1`; contradicted when all 5 are and each is 0.
- `committed_never_processed` is a finding when at least one counted repeat of either configuration has `counts.committed_never_processed >= 1`.
- The verdict is `confirmed` when H1, H2, H3 and H4 each hold, `contradicted` when any is contradicted, and otherwise `no_verdict`.

G3 also requires these preconditions, in this order:
1. In every repeat, `consumer.kill_count` is null, `consumer.reassignment.unavailable_reason` is null and `consumer.offset_read.outcome` is `success` with 32 `offsets` entries, each with `offset >= 0` and `error_code` 0.
2. In every repeat, `processed_once + processed_again + committed_never_processed` equals the repeat's producer `counts.ok`, which is 600, and `processed_again_extra_rows` equals `processed_again`.
3. In every repeat, `pod-stop.json` has `delete_exit_code` 0, `deletion_grace_period_seconds` 30 and `terminated.exit_code` 0; `pods.stop.json` and the witness's `pods.json` each list one pod whose `enrichment-consumer` container terminated with exit code 0; and the subject's `pod-stop.json` `node` equals the witness pod's `spec.nodeName`.
4. Each archive manifest has `archive_complete` true and no object with a non-null `gap_code`.

### 4.3 Attribution (issue requirement 1)

Inputs: the extract artifact's `c18-attribution-rows.json` (section 4A.4), for the six repeats with `committed_never_processed >= 1`. The rows are the worker's (`src/Parchwell.Enrichment/ConsumerProcessing/ConsumerRecordCodec.cs` lines 49 to 53 and 75 to 106 at the base commit) and the window is the verifier's (`ConsumerJudgement.cs` line 94). The generator reads `processed` rows as (`partition`, `offset`, `processing_started_utc`).

Definitions, per repeat:
- N, the never-processed set: every `(p, o)` with `start_p <= o < end_p` and no `processed` row at `(p, o)` in either member. The generator requires `|N|` to equal the candidate's `committed_never_processed` (G11). The verifier's own set covers only records it consumed in the window with delivered producer identities (`ConsumerJudgement.cs` lines 104 to 108), so the two agree only if each window holds exactly the 600 delivered records. Evidence, inferred and not yet read from a window: in both phases the final committed offsets over the 32 partitions sum to 600, 1200, 1800, 2400 and 3000 for repeats 1 to 5 (by script), with `counts.ok` 600, `loss` 0 and `phantom` 0. G11 stops the implementer on a mismatch.
- Handover time `H_p`: the `event_utc` of the witness's first `partition_event` row with `event` `assigned` after the subject's `stop_observed` row (by time) whose `partitions` include `p`; none when no such row exists.
- `S_last(p)`: the largest subject `processed` offset on `p`, or none.
- `C_sub(p)`: the largest `offset` among successful subject commit entries on `p` (row `error_code` 0, entry `error_code` 0, `offset >= 0`) with `event_utc` before `H_p` (or any, when `H_p` is none), or none. A committed offset is the next offset to read: the worker stores `result.Offset + 1` (Confluent.Kafka v2.16.0 `src/Confluent.Kafka/Consumer.cs` lines 470 to 478), and the offset store holds "the next offset to (auto-)commit" (librdkafka v2.16.0 `CONFIGURATION.md` line 140).
- `C_wit(p)`: the largest `offset` among successful witness commit entries on `p` (row `error_code` 0, entry `error_code` 0, `offset >= 0`) with `event_utc` before `H_p`, or none.
- `W_first(p)`: the smallest witness `processed` offset on `p` with `processing_started_utc` at or after `H_p`, or none.

Each `(p, o)` in N gets exactly one label, tested in this order:
1. `B`: `C_sub(p)` is not none and `C_sub(p) > o`. A subject commit passed a message the subject never processed.
2. `A`: `H_p` is not none, `C_sub(p)` is none, `C_wit(p)` is none, and `W_first(p)` is none or `W_first(p) > o`. The partition had no commit by either member when it changed hands, and the witness started after the message.
3. `neither`: every other case.

Per repeat and partition with at least one member of N, the JSON `attribution` object (section 4.5) and the report table (section 4.6) carry: `partition`, `never_processed_offsets` (`first`, `last`, `count`), `subject_last_processed`, `subject_committed_before_handover`, `witness_committed_before_handover`, `witness_first_after_handover`, `handover_utc` and `label` (one label per partition when all its members share it; otherwise one entry per label). A value that does not exist is `null`, never 0. Totals per configuration and label, and over both.

Configuration fact relied on, confirmed from source: mechanism B as #613 control action 7254741536 states it needs `enable.auto.offset.store` at its default `true`. Both C18 members ran it `false`. `BaselineSettingsCatalog.cs` line 183 sets it `false` explicitly for the `EnrichmentConsumer` role, whose entries `GetEntries` returns for every enrichment consumer (lines 207 to 214); the `["C10", "C03"]` on line 183 is the `inventoryIds` argument (`KafkaSettingDefinition.cs` line 38), not a list of scenarios. `scenarios/C18/scenario.yaml` declares no override (`configurations: C0: {}`, `C1: {}`), and the only `enable.auto.offset.store` override in `ConsumerProcessingDefinitionReader.cs` is C10's C1 (line 127). `scenarios/C18/expected.yaml` `assessment_rules.stop_point` states the same value. With it `false`, the worker stores an offset only after appending the message's `processed` row (`ConsumerProcessingWorker.cs` lines 282 to 289), and it checks for the stop before each poll (lines 81 to 86), so no polled message is dropped unprocessed. Inference from the verifier's source, not read from the run: a `complete_valid` repeat passed the effective-settings comparison in `ConsumerJudgement.cs` lines 118 to 126. Decision 7255375561 records this correction.

### 4.4 Guidance status and classification (issue requirement 2)

Read on 2026-11-29 with the Microsoft Learn MCP tools `microsoft_docs_fetch` and `microsoft_docs_search` (plan rule 1); the revision 1 check read the same pages with WebFetch and found each quotation as quoted. The report's section `## Messages marked done without being processed` states, exactly:

1. `**\`enable.auto.offset.store\`.** Microsoft's [Apache Kafka client configurations for Azure Event Hubs](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-configurations) (read 2026-11-29) does not mention it. The page says: "If a configuration isn't listed here, use the Kafka client default value." The librdkafka v2.16.0 default is \`true\` ("Automatically store offset of last message provided to application", \`CONFIGURATION.md\` line 140). C18 ran \`false\` on both members, set explicitly in this repository (\`src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs\` line 183, ADR-005), which differs from that default.`
2. `**\`auto.offset.reset\`.** The same page names it only in its troubleshooting table, row "Unexpected offset reset": "Ensure \`auto.offset.reset\` is configured appropriately; increase retention or process data before offsets expire." It recommends no value. [Migrate to Azure Event Hubs for Apache Kafka](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-migration-guide) (read 2026-11-29), step 4, says "Configure \`auto.offset.reset\` based on your needs" and lists \`earliest\` and \`latest\` without recommending either. The librdkafka v2.16.0 default is \`largest\`, for which \`latest\` is an alias (\`CONFIGURATION.md\` line 206). C18 ran \`latest\` on both members, set explicitly in this repository to the default's alias (\`BaselineSettingsCatalog.cs\` line 185).`
3. Classification (decision 7255375561 point 2, option (a)), by label:
   - for messages labelled `A`: `The messages labelled A are against a client default that Microsoft's page does not name, although its general rule is to keep unlisted settings at their defaults. Inferred, not measured: with no committed offset on the partition, \`auto.offset.reset\` \`latest\` started the other member at its end (librdkafka v2.16.0 \`CONFIGURATION.md\` line 206); the run records where the other member's first message was, not the reset.`
   - for messages labelled `B`: `The messages labelled B are not explained by either setting: \`enable.auto.offset.store\` ran \`false\`, so the worker stored an offset only after processing, and \`auto.offset.reset\` applies only to a partition with no committed offset. The run does not show their cause.`
   - for messages labelled `neither`: `The messages labelled neither fit neither mechanism. The run does not show their cause.`

   Each sentence appears only when its label has at least one message; the generator prints the label's count before it.

### 4.5 `results/C18/2026-11-29.json`

Written as `json.dumps(document, indent=2, ensure_ascii=True) + "\n"`. Top-level keys exactly `publication` and `candidates`, in that order; `candidates` has exactly `C0` and `C1`, each JSON-equal to its pinned `candidate.json` member. `publication` has exactly these keys, in this order; `<...>` marks a value copied from the named input.

```
item: "C18"
workload: "synthetic"
run: {workflow_run_id: 46239450604, attempt: 1, event: "workflow_dispatch", ref: "main",
      head_sha: "0f16553f64a0a636e0699c58c06b9f7f941dc2d4", created_at: "2026-11-29T07:45:33Z",
      conclusion: "success", run_id: "c18-46239450604-1"}
expected_outcome: {path: "scenarios/C18/expected.yaml", sha256: "dd5d9774e505b64fe2250ec0f7f42ee209ba6b639f7168d9572877047596acde"}
scenario_definition: {path: "scenarios/C18/scenario.yaml", sha256: "46a8156d23528db53064f69ac3a201ff4411f26a586a34c3f6003108ff427f72"}
requirement_sources: [{comment_id: 7254741536, url: "https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/613#issuecomment-7254741536"},
                      {comment_id: 7254840798, url: "https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/613#issuecomment-7254840798"},
                      {comment_id: 7255375561, url: "https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/649#issuecomment-7255375561"}]
proposed_verdict: "confirmed"
rule: "scenarios/C18/expected.yaml verdict.confirmed_when: H1, H2, H3 and H4 each hold."
stop_point: <expected.yaml assessment_rules.stop_point, verbatim, whitespace folded as YAML folds it>
window_policy: <expected.yaml assessment_rules.window_policy, folded likewise>
hypotheses:
  H1_close_hands_over_before_session_timeout: {configuration: "C0", result: "holds", below_microseconds: 27000000}
  H3_close_commits_final_offsets: {configuration: "C0", result: "holds"}
  H2_dispose_waits_for_session_timeout: {configuration: "C1", result: "holds", window_microseconds: [27000000, 45000000]}
  H4_dispose_skips_final_commit: {configuration: "C1", result: "holds", processed_again_sum: 5}
early_removal: {C1: {finding: false, repeats: []}, separate_line: true}
committed_never_processed: {finding: true, separate_line: true, C0: [6, 0, 0, 0, 0], C1: [20, 10, 10, 10, 20]}
attribution: {rule: "items/649/plan-c18-verdict.md section 4.3", extract_run_id: <dispatch run ID>, entries: <section 4.3, per phase, repeat and partition>, totals: <per phase and label, and over both>}
guidance_status: [{setting: "enable.auto.offset.store", guidance_quote: null, general_rule_quote: "If a configuration isn't listed here, use the Kafka client default value.", pages: [<url, read 2026-11-29>], client_default: "true", value_run: "false", value_source: "src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs line 183"},
                  {setting: "auto.offset.reset", guidance_quote: <the troubleshooting quote>, general_rule_quote: <same>, pages: [<both urls, read 2026-11-29>], client_default: "largest", value_run: "latest", value_source: "src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs line 185"}]
classification: <per label with at least one message: {label, count, sentence}, the sentences of section 4.4 item 3>
reassignment_microseconds: {mode: "recorded_only", separate_line: true, C0: [...], C1: [...]}
shutdown_margin: {mode: "recorded_only", separate_line: true, grace_seconds: 30, C0: <per repeat {repeat, shutdown_outcome, receipt_microseconds, process_end_microseconds}>, C1: <same>}
consumer_errors: <per configuration, per repeat {repeat, subject, witness}>
partition_events: <per configuration, per repeat, the candidate's partition_events and subject_commit_entries_after_stop>
archives: {C0: {archive_complete: true, gaps: [], manifest_sha256: "5c1ed1f49c056fe5183a25e7813e37af51a9a66f1a5355f7400cc2d05734a274"},
           C1: {archive_complete: true, gaps: [], manifest_sha256: "112552bff324adbd1a26131c770fcce045b5164212167948620ead5724621f21"}}
pod_stop: <per configuration, per repeat: issued_at, terminated.finished_at, terminated.exit_code, node, from pod-stop.json>
broker_connection_counts: <per configuration, per repeat: {repeat, role, maximum, first_post_drain, lower_bound} from broker_count>
environment: {namespace_sku: "Premium", processing_units: 1, region: "uksouth",
              node_size: "Standard_D4ds_v5", node_size_source: "inferred from infra/cluster/aks.tf lines 35, 44 and 51 at the base commit; not captured by the run"}
versions: <C0 candidate versions object; G2 requires the C1 object to be equal>
mutation_acceptance: {workflow_run_id: 46235885927, commit: "fa38b1caa7d9cd64ff6fdbb9d7f38d39e9ecd465", measurement_complete: true, break_passed: true,
                      summary_sha256: "ace69c3296789a1ad556cb1d4873262e6b0fdf5dc8c11b6a73cbca95cf657a19", relevance_check: {base: "fa38b1caa7d9cd64ff6fdbb9d7f38d39e9ecd465", head: "0f16553f64a0a636e0699c58c06b9f7f941dc2d4", status: "not_applicable"}}
inputs: <one object per pinned input: name, source, sha256>
```

Absent never becomes zero: no key holds 0 or an empty list for an unavailable measurement. `gaps: []` is the receipt's own list and `early_removal.repeats: []` the computed empty set.

### 4.6 `results/C18/2026-11-29.md`

ASCII only. A time is `microseconds / 1e6` with Python `'.3f'`, in seconds; a range is `<min> to <max>` over a configuration's five repeats. Here: takeover C0 `0.230 to 2.986`, C1 `34.790 to 40.808`; receipt margin C0 `0.092 to 0.198`, C1 `0.020 to 0.274`; process-end margin C0 `-0.102 to 0.415`, C1 `-0.249 to 0.390`.

Title line, exactly:

`# C18: with Close the other member took over 0.230 to 2.986 s after the stop and processed nothing twice; with Dispose only it took over 34.790 to 40.808 s after and processed 5 messages again; in both, some messages were marked done without being processed`

Then this three-sentence summary, exactly, with ranges rendered:

> In run 46239450604 on Event Hubs Premium, a consumer in a two-member group was stopped by deleting its pod 60 s after the start line, and the other member took over its partitions {C0 takeover} s after the stop when the stopped consumer called `Close`, and {C1 takeover} s after when it called only `Dispose`, in five repeats each. All four predictions held, so the proposed verdict is `confirmed`: `Close` handed over before the session timeout and committed its final offsets, and `Dispose` waited for the session timeout and left 5 processed messages to be processed again. Separately, 6 messages under `Close` and 70 under `Dispose` were marked done without being processed, which does not change the verdict; the workload is synthetic.

Then the line ``Proposed verdict: `confirmed`.``

Then `## In plain words`, before any section that uses a verifier term. Paragraphs, exactly:

1. `**What was tested.** Two consumers share a group. The subject's pod is deleted 60 s after the start line, which sends it SIGTERM with the chart's 30 s grace. It finishes the message in progress and shuts down. In the first setting (C0) it calls \`Close\`, which commits its offsets and tells the group it is leaving. In the second (C1) it calls only \`Dispose\`, which does neither, so the group waits for the session timeout of 30000 ms to remove it. "Marked done" means the group's committed offset for a partition has moved past a message, so no member will read it again.`
2. `**What was measured.** With \`Close\`, the other member held the subject's partitions {C0 takeover} s after the stop, and no message was processed twice. With \`Dispose\` only, it held them {C1 takeover} s after the stop, and 5 messages were processed again over the five repeats. In each repeat the subject wrote its shutdown receipt {receipt margin} s after the stop and its process ended {process-end margin} s after, against the 30 s grace. Each repeat sent 600 synthetic messages over 150 s.`
3. `**Messages marked done without being processed.** 6 such messages under \`Close\` and 70 under \`Dispose\` were traced message by message to the partition they were on, what the subject last processed and committed there, and where the other member started. {label sentence}` where `{label sentence}` is, by the case the data gives: every message `A`: `Every one fits the same pattern: the partition had no committed offset when it changed hands, and the other member's first message there came after them. That it started at the partition's end because of \`auto.offset.reset\` \`latest\` is inferred from the client's documented reset rule; the run does not record the reset.`; otherwise `{a} were on a partition with no committed offset when it changed hands, with the other member's first message there after them; {b} had a commit pass them although the subject never processed them; and {n} fit neither. See the table below.`, with each zero-count clause omitted. Then the classification sentences of section 4.4 item 3.
4. `**What the verdict means and does not mean.** The 27 s and 45 s bounds come from the session timeout, the heartbeat interval and a 15 s rebalance allowance; the allowance is a policy value chosen before the run, not a measurement. The result shows how \`Close\` and \`Dispose\` hand over partitions on Event Hubs in this setup. It does not test a grace period shorter than the shutdown, so it does not show what happens when SIGKILL arrives before \`Close\` returns.`

Then these sections, in order:
1. `## What was tested`: the stop point and the window policy, each verbatim from `assessment_rules` with YAML folding, preceded by `Stop point (from the expected outcome):` and `Window policy (from the expected outcome):`; and the sentence "The workload is synthetic and its load lasts 150 s, the same as C01's."
2. `## Results by repeat`: one table per configuration (`C0, Close` and `C1, Dispose only`) with columns `Repeat`, `Status`, `Takeover (s)`, `Processed again`, `Committed, never processed`, `Shutdown outcome`, `Receipt margin (s)`, `Process end margin (s)`, `Subject commits after stop`. Then: "Takeover is the verifier's `reassignment`, from the subject's `stop_observed` row to the witness's first assignment that holds the subject's partitions. The process-end margin compares two clocks at one-second precision, so a small negative value is expected."
3. `## Hypotheses`, one line each, exactly:
   - `- H1, Close hands over before the session timeout (C0): holds. All five takeovers, {C0 takeover} s, are below 27 s.`
   - `- H3, Close commits final offsets (C0): holds. No message was processed twice in any repeat.`
   - `- H2, Dispose waits for the session timeout (C1): holds. All five takeovers, {C1 takeover} s, are in the window from 27 s up to but not including 45 s.`
   - `- H4, Dispose skips the final commit (C1): holds. 5 messages were processed again over the five repeats.`
   - `- Early removal, a finding on its own line: none. No takeover under Dispose came before 27 s.`
   - `- Committed, never processed, a finding on its own line: present in both configurations ([6, 0, 0, 0, 0] under Close, [20, 10, 10, 10, 20] under Dispose). See "Messages marked done without being processed".`
4. `## Messages marked done without being processed`: the attribution table (columns `Configuration`, `Repeat`, `Partition`, `Offsets`, `Count`, `Subject last processed`, `Subject committed before handover`, `Other member committed before handover`, `Other member first after handover`, `Handover (UTC)`, `Label`), the label totals, the label rule of section 4.3 in one paragraph with its sources, the two guidance paragraphs and the classification sentences of section 4.4, and the sentence "Mechanism B's stated cause, `enable.auto.offset.store` at its default, did not apply: both members ran it `false` (`BaselineSettingsCatalog.cs` line 183)."
5. `## Shutdown and partition events`: per repeat, the two margins against the 30 s grace; the sentence "The C18 smoke measured an idle member only; the margins here are the first measurement with a message in flight."; the consumer-error counts (0 in every repeat); the partition-event counts and subject commits after the stop; and the K-28 text of `text_must_state`, verbatim.
6. `## Producer side and broker connections`: as in the C01 report, from each repeat's `counts` and `broker_count`.
7. `## Run validity and evidence`: both candidates `complete_valid` with no reasons; both archive receipts `archive_complete` true with no gaps, each with its manifest SHA-256; per configuration, links to the three artifacts and the member paths of each repeat's `pod-stop.json`, `pods.stop.json` and witness `pods.json`; the extract run and artifact with its hash and the sentence "The attribution rows were copied from the run's evidence archive by the C18 attribution extract workflow, each object checked against the archive manifest's SHA-256."; the sentence "Both consumers of every repeat ran on the same `workload` node; every subject and witness container exited with code 0."; `Artifacts expire 2027-02-27T07:45:34Z.`
8. `## Environment and versions`: Namespace SKU Premium, 1 processing unit and region uksouth, cited by log line number (`probe.log` lines 1605, 1590 and 1599; `full-C3.log` lines 1411, 1396 and 1405), no log text quoted; node size `Standard_D4ds_v5`, inferred from `infra/cluster/aks.tf` lines 35, 44 and 51 and not captured; the `versions` object; `source_commit`; each phase's `worker_started_utc` and `judge_completed_utc`.
9. `## Mutation acceptance`: run 46235885927, commit `fa38b1caa7d9cd64ff6fdbb9d7f38d39e9ecd465`, `measurement_complete` true, `break_passed` true, the summary SHA-256, and "The mutation relevance check from that commit to the run head `0f16553f64a0a636e0699c58c06b9f7f941dc2d4` reports `not_applicable`, so no mutation input changed in between (docs/agents/factory.md \"Evidence pack\")."
10. `## Not tested`, exactly:
    - `- A grace period shorter than the shutdown (K-03): not tested; only the margin is measured.`
    - `- A shell-form \`ENTRYPOINT\` image (K-02): not tested.`
    - `- Producer flush on shutdown (K-04): not tested.`
    - `- Shutdown commit with auto-commit off (K-56): not tested.`
    - `- The lost half of K-28: not tested; no configuration loses its partitions while still running.`
11. `## Sources`: the run and its artifacts; the extract run and its artifact; `scenarios/C18/scenario.yaml` and `expected.yaml` at the run head with their SHA-256; the three requirement sources; the Confluent.Kafka v2.16.0 and librdkafka v2.16.0 sources listed in `expected.yaml` `sources`, librdkafka `CONFIGURATION.md` lines 138, 139, 140 and 206, and Confluent.Kafka v2.16.0 `src/Confluent.Kafka/Consumer.cs` lines 470 to 478; the two Microsoft pages with their read date; this repository at the base commit: `BaselineSettingsCatalog.cs` lines 179, 181, 183, 185 and 207 to 214, `KafkaSettingDefinition.cs` line 38, `ConsumerProcessingWorker.cs` lines 79 to 96 and 282 to 289, `ConsumerRecordCodec.cs` lines 49 to 53 and 75 to 106, `ConsumerJudgement.cs` lines 94, 99 to 110 and 118 to 126, `infra/cluster/aks.tf` lines 35, 44 and 51; the mutation run; the generator and receipt.

The report names no earlier C18 run (AGENTS.md GOVERNANCE "Verdict integrity"). `text_must_state` maps as follows: stop point and window policy to "What was tested"; synthetic workload and 150 s to "What was tested" and paragraph 2; the four untested folds to "Not tested"; each repeat's two margins to "Results by repeat" and "Shutdown and partition events"; the smoke sentence and K-28 text to "Shutdown and partition events".

### 4.7 `README.md` line 47

Replace line 47 with the row the generator prints, exactly:

`| C18 | Graceful shutdown | With \`Close\` the other member took over 0.230 to 2.986 s after a SIGTERM stop and processed nothing twice; with \`Dispose\` only it took over 34.790 to 40.808 s after, once the session timeout had removed the stopped member, and 5 messages were processed again. Separately, 6 messages under \`Close\` and 70 under \`Dispose\` were marked done without being processed; {readme attribution}. Synthetic workload. | confirmed | [Report](results/C18/2026-11-29.md) |`

where `{readme attribution}` is, by case: every message `A`: `each was on a partition with no committed offset when it changed hands, and the other member started after it, inferred to be \`auto.offset.reset\` \`latest\`, the client default`; otherwise `{a} were on a partition with no committed offset when it changed hands, and {b + n} have no cause the run shows`, with a zero-count clause omitted. The generator prints the row; acceptance step 2 compares it with line 47 byte for byte.

### 4.8 Mutation acceptance (prerequisite)

Evidence, 2026-11-29: run [46235885927](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/46235885927) of `verifier-c5-mutation.yml`, `workflow_dispatch` on `main` at `fa38b1caa7d9cd64ff6fdbb9d7f38d39e9ecd465`, `success`, is the newest run in the workflow's runs list. Its summary artifact 15301210690 holds `summary.json` with `commit` `fa38b1caa7d9cd64ff6fdbb9d7f38d39e9ecd465`, `measurement_complete` true and `break_passed` true (read by the revision 1 check; hashes in section 4.1). `fa38b1ca` is an ancestor of the run head. `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base fa38b1caa7d9cd64ff6fdbb9d7f38d39e9ecd465 --head <sha> --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, run from the repository root, printed `{"reasons": [], "status": "not_applicable"}` for heads `0f16553f64a0a636e0699c58c06b9f7f941dc2d4`, `5827218da825efe2dc1489f9f3bf4d91f3dcf66d` and `ff68862d3e89bde9b1dad6a5a08597180fbb59f3`. The generator requires the summary values (G10); the implementer requires that no newer completed run on `main` failed.

### 4.9 `docs/operations/consumer-workflow.md` line 57

Replace the second sentence of line 57, "It and the verifier do not accept C18 yet: they do after pull request 5 of the C18 split, and C18 can run only after both pull requests merge.", with exactly: "The `judge` step and the verifier accept C01, C03, C10 and C18." The rest of the line is unchanged.

## 5. Pull request 2: requirements

- R1. WHEN the generator starts, THEN it checks every pinned hash, and fails `G1` on any difference.
- R2. WHEN both candidates are read, THEN each has `scenario_id` `C18`, `configuration_id` and `phase` equal to its configuration, `run_id` `c18-46239450604-1`, `source_commit` `0f16553f64a0a636e0699c58c06b9f7f941dc2d4`, `synthetic` true, root `status` and `consumer.status` `complete_valid` with empty `reasons`, and exactly repeats 1 to 5, each `complete_valid` with empty `reasons`; and the two `versions` objects are equal. Otherwise `G2`.
- R3. WHEN the rules of section 4.2 are recomputed, THEN each result, recorded value and precondition equals section 4.2. G3 compares rules in the table's row order, then preconditions in order, and reports the first difference as `FAIL G3: <rule> <computed>, expected <pinned>` or `FAIL G3: precondition <n>`. Otherwise the implementer stops (a finding, not a fix).
- R4. WHEN root counts are compared, THEN each root `counts` and `consumer.counts` key equals the sum over repeats. Otherwise `G4`.
- R5. WHEN the archive receipts are read, THEN each has `archive_complete` true, `gaps` `[]`, `kind` `run_evidence_archive_receipt`, `identity` with `github_run_id` `"46239450604"`, `github_run_attempt` 1, `phase` equal to its configuration, `run_id` `c18-46239450604-1` and `source_commit` `0f16553f64a0a636e0699c58c06b9f7f941dc2d4`, and `manifest.sha256` equal to the manifest member hash. Otherwise `G5`.
- R6. WHEN the extract artifact is read, THEN it satisfies the last paragraph of section 4.1, its rows file has `kind` `c18_attribution_rows` and `run_id` `c18-46239450604-1`, and it holds exactly the six repeats of section 4A.3. Otherwise `G6`.
- R7. WHEN run with `--check`, THEN the rendered JSON and report equal the committed files byte for byte, the printed README row equals line 47, and line 57 of `docs/operations/consumer-workflow.md` contains the section 4.9 sentence. Otherwise `G7`.
- R8. WHEN the report and README row are rendered, THEN they contain only ASCII. Otherwise `G8`.
- R9. WHEN the report is rendered, THEN it contains verbatim the title, summary, the fixed text of `## In plain words`, the quotations, the six hypothesis lines, the guidance paragraphs and the five "Not tested" lines; `## In plain words` precedes `## What was tested`; and no text before `## In plain words` contains `committed_never_processed`, `reassignment`, `complete_valid`, `H1` or `processed_again`. Otherwise `G9`.
- R10. WHEN the mutation summary is read, THEN `measurement_complete` and `break_passed` are true and `commit` is `fa38b1caa7d9cd64ff6fdbb9d7f38d39e9ecd465`. Otherwise `G10`.
- R11. WHEN N is computed for a repeat, THEN its size equals that repeat's `committed_never_processed`, and each member of N has exactly one label. Otherwise `G11`, and the implementer stops (a finding).
- R12. The checks run in the order G1, G2, G3, G4, G5, G6, G10, G11, then rendering, G8, G9, and G7 only with `--check`. The first failure prints `FAIL G<n>: <reason>` and exits 1.
- R13. `--self-test` runs the real inputs, printing `PASS real_inputs`, then each case of section 7 on an in-memory copy (hash cases before G1, others after), printing `PASS <case>` when it fails at its expected check with the expected reason prefix, or for an attribution case produces its expected label, and exits 0 only if every case matched.

## 6. Pull request 2: invariants and safety rules

- No edit to an expected outcome, verdict rule, verifier output or candidate; `scenarios/C18/expected.yaml` stays as on `main` (AGENTS.md GOVERNANCE "Verdict integrity"; issue requirement 3). A recomputation that disagrees with a candidate or section 4.2 is a finding: stop under section 11.
- No dispatch by the implementer, no Azure access, no secret, tenant ID or subscription ID (hard safety rules 2, 3 and 7). Log lines are cited by number; the generator copies no log text.
- No number that was not measured or computed by script (hard safety rule 11; docs/agents/pull-requests.md rule 4). Every causal step the run did not measure is labelled an inference with its source (docs/agents/pull-requests.md rule 2).
- The attribution labels describe what the rows show; the report states no cause beyond the label rule and the cited sources (decision 7254840798 point 3).
- The published results show run 46239450604 only. The pull request is labelled `verdict`, touches protected paths and is merged by Hari only.

## 7. Pull request 2: test map

The tests are the generator's `--self-test` cases; each changes one value in memory. No existing test changes; the standing fixture rule of section 7A applies.

| Req | Case | Change | Expected |
|---|---|---|---|
| R1 | `hash_c0_candidate` | one byte of the C0 `candidate.json` member | `FAIL G1` |
| R1 | `expected_yaml_edit` | one byte of `expected.yaml` | `FAIL G1` |
| R1 | `mutation_hash` | one byte of `summary.json` | `FAIL G1` |
| R1 | `extract_hash` | one byte of `c18-attribution-rows.json` | `FAIL G1` |
| R2 | `c1_repeat_status` | C1 repeat 3 `consumer.status` to `incomplete` | `FAIL G2` |
| R2 | `versions_differ` | C1 `versions.librdkafka` to `2.15.0` | `FAIL G2` |
| R3 | `h1_at_bound` | C0 repeat 5 `reassignment.microseconds` to 27000000 | `FAIL G3: configurations.C0.H1_close_hands_over_before_session_timeout contradicted, expected holds` |
| R3 | `h1_below_bound` | C0 repeat 5 to 26999999 | `FAIL G3: both.reassignment` (H1 still holds) |
| R3 | `h1_null` | C0 repeat 1 `microseconds` null, `unavailable_reason` `different_nodes` | `FAIL G3: configurations.C0.H1_close_hands_over_before_session_timeout inconclusive, expected holds` |
| R3 | `h3_one` | C0 repeat 2 `processed_again` and `processed_again_extra_rows` to 1, `processed_once` to 599 | `FAIL G3: configurations.C0.H3_close_commits_final_offsets contradicted, expected holds` |
| R3 | `h2_lower_bound` | C1 repeat 2 to 27000000 | `FAIL G3: both.reassignment` (H2 holds; no early removal) |
| R3 | `h2_early` | C1 repeat 2 to 26999999 | `FAIL G3: configurations.C1.H2_dispose_waits_for_session_timeout inconclusive, expected holds` |
| R3 | `h2_below_upper` | C1 repeat 5 to 44999999 | `FAIL G3: both.reassignment` (H2 holds) |
| R3 | `h2_at_upper` | C1 repeat 5 to 45000000 | `FAIL G3: configurations.C1.H2_dispose_waits_for_session_timeout contradicted, expected holds` |
| R3 | `h4_zero` | all C1 `processed_again` and extra rows to 0, `processed_once` raised by the same amount | `FAIL G3: configurations.C1.H4_dispose_skips_final_commit contradicted, expected holds` |
| R3 | `cnp_zero` | every repeat's `committed_never_processed` to 0, `processed_once` raised to keep the sum 600 | `FAIL G3: both.committed_never_processed` |
| R3 | `margin_changed` | C1 repeat 3 `process_end_microseconds` to -248718 | `FAIL G3: both.shutdown_margin` |
| R3 | `kill_count_set` | C1 repeat 4 `kill_count` to 1 | `FAIL G3: precondition 1` |
| R3 | `offsets_short` | remove the last entry of C0 repeat 1 `consumer.offset_read.offsets` | `FAIL G3: precondition 1` |
| R3 | `count_sum_short` | C0 repeat 3 `processed_once` 600 to 599 | `FAIL G3: precondition 2` |
| R3 | `delete_failed` | C0 repeat 2 `pod-stop.json` `delete_exit_code` to 1 | `FAIL G3: precondition 3` |
| R3 | `node_split` | C1 repeat 1 witness `spec.nodeName` to another name | `FAIL G3: precondition 3` |
| R3 | `manifest_gap` | the first `consumer_record` object's `gap_code` in the C1 manifest to `"x"` | `FAIL G3: precondition 4` |
| R4 | `root_sum` | C1 root `consumer.counts.committed_never_processed` 70 to 69 | `FAIL G4` |
| R5 | `archive_gap` | C0 receipt `gaps` to `["x"]` | `FAIL G5` |
| R5 | `receipt_phase` | C1 receipt `identity.phase` to `C0` | `FAIL G5` |
| R6 | `extract_object_hash` | one extract receipt `objects` entry's `sha256` changed | `FAIL G6` |
| R6 | `extract_repeat_missing` | the C1 repeat 4 entry removed from the rows file | `FAIL G6` |
| R10 | `mutation_incomplete` | summary `measurement_complete` to false | `FAIL G10` |
| R11 | `n_one_more` | one C1 repeat 2 subject `processed` row removed | `FAIL G11` |
| R8 | `non_ascii` | an en dash in the rendered report | `FAIL G8` |
| R9 | `verifier_term_early` | `reassignment` inserted in the summary | `FAIL G9` |
| R7 | `report_edit` | one table cell of the committed report, with `--check` | `FAIL G7` |

Attribution cases (R11), each on a synthetic one-repeat fixture held in the generator: partition 4 with window `[10, 16)`, the subject's `stop_observed` at `2026-01-01T00:01:00.0000000Z`, the witness's `assigned` row for `[4]` at `2026-01-01T00:01:01.0000000Z`, witness `processed` rows at offset 15 starting at `2026-01-01T00:01:02.0000000Z`, and the subject and commit rows below; candidate `committed_never_processed` set to the expected `|N|`. Each subject commit in these cases, unless the table gives a time, is one commit row with event_utc 2026-01-01T00:00:59.0000000Z, row error_code 0 and one entry {topic: "document-events", partition: 4, offset: <the table's offset>, error_code: 0}.

| Case | Subject `processed` on 4 | Subject successful commits on 4 before handover | Never processed | Expected labels |
|---|---|---|---|---|
| `attr_a` | none | none | 10 to 14 | `A` x5 |
| `attr_b` | 10, 11 | offset 14 | 12, 13, 14 | `B` x2 (12, 13), `neither` x1 (14: `C_sub` 14 is not above 14, and a commit exists, so not `A`) |
| `attr_b_boundary` | 10, 11 | offset 13 | 12, 13, 14 | `B` x1 (12), `neither` x2 (13, 14) |
| `attr_neither` | 10, 11 | offset 12 | 12, 13, 14 | `neither` x3 |
| `attr_no_handover` | none | none; no witness `assigned` row for 4 | 10 to 15 (witness row removed) | `neither` x6 |
| `attr_late_commit` | 10, 11 | offset 14 at `2026-01-01T00:01:01.5000000Z`, after handover | 12, 13, 14 | `A` x3 (the late commit is not counted) |
| `attr_witness_commit` | none | none; one successful witness commit on 4 at offset 10 at `2026-01-01T00:00:30.0000000Z` | 10 to 14 | `neither` x5 |

Boundaries: H1 reads 27000000 as contradicted and 26999999 as holding; H2 reads 27000000 as inside, 26999999 as early, 44999999 as inside and 45000000 as contradicted; H3 reads `processed_again` 0 and 1; H4 reads the sum 5 (pass) and 0; the finding reads the counts as run and all 0; the count precondition reads 600 and 599; label `B` reads `C_sub = o + 1` as passed and `C_sub = o` as not (`attr_b`, `attr_b_boundary`); a commit at or after `H_p` is not counted (`attr_late_commit`); no handover gives `neither` (`attr_no_handover`); a witness commit before `H_p` prevents `A` (`attr_witness_commit`).

## 8. Deployment assumptions

Pull request 2 has none: it deploys nothing, and all its evidence is recorded output pinned by hash.

Pull request 1's one dispatch relies on two live facts that no offline test covers:
1. The `parchwell-scenarios` OIDC identity on the runner `vars.PARCHWELL_RUNNER_LABEL` can read blobs in `run-evidence` with `az storage blob download --auth-mode login`. Evidence: the role assignment in `infra/persistent/archive.tf` lines 19 to 28; and run 46239450604's own archive steps, on that runner and identity, wrote these 18 objects and verified each by an independent length and SHA-256 readback (archive receipts `archive_complete` true, every manifest object `state` `verified`; docs/operations/archive-smoke.md line 101). That evidence was taken on a fresh connection per command (each `az` call is a new process, `archive.py` lines 73 to 77), under the archive's own load, at the end of each job on 2026-11-29. The extract uses the same renewable session wrapper as the scenario job's archive step.
2. The objects still exist when the dispatch runs: they are deleted 90 days after creation (section 4A.6). Evidence: the lifecycle rule; no read since the run, because no session can read the account.

Neither can make a published result wrong: a failure ends the job with a reason before any upload (section 4A.3), and the dispatch cap below returns it to Hari. Hari accepted both by name in [decision 7255780033](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/649#issuecomment-7255780033) point 1 (thumbs-up reported), so they sit here rather than under "Open questions for Hari" (docs/agents/factory.md "Item lifecycle" step 3).

## 9. Acceptance

### Pull request 1

1. `python3 -m unittest discover -s infra/scripts/tests -p 'test_c18_attribution_extract.py' -v`. Evidence: every test of section 7A passes.
2. The required `Lifecycle verification` and `.NET verification` checks pass on the final head.
3. `npm run check:docs`. Evidence: no warning on a changed file, or each explained.
4. `LC_ALL=C grep -rnP '[^\x00-\x7F]'` on the four new files. Evidence: no output.
5. `git diff --name-only origin/main...HEAD` lists exactly the four paths of section 3.
6. Cold review under AGENTS.md "Before opening a pull request" rule 8; Codex review and Codex security review requested as hard safety rule 10 allows. Hari merges (hard safety rule 8).

`scripts/verify-dotnet.sh` is not required: no file under `src/` or `tests/` changes (docs/agents/pull-requests.md "Verification gates", last paragraph).

Dispatch, after the merge: the control session dispatches `c18-attribution-extract.yml` once on `main` (decision 7255375561 point 1) and records it in a `## Control action` with the run link. Cap: one dispatch. Exhaustion action: a failed or incomplete run goes back to Hari with its failure reason; no second dispatch without his decision (hard safety rule 8). Completion evidence: a `success` run whose artifact holds the two files of section 4A.4. It blocks pull request 2's acceptance step 1. It must complete before 2027-02-27 (section 4A.6).

### Pull request 2

Run from the repository root, with the inputs of section 4.1 in a scratch directory `$IN` outside the repository.

1. `sha256sum` of each ZIP, member and log equals section 4.1, each ZIP hash equals its artifact API `digest`, and the extract artifact's hashes and run ID are pinned. Evidence: the output in the receipt.
2. `python3 -I docs/operations/evidence/issue-649-c18-verdict/make_results.py --inputs "$IN"` writes the two results files and prints the README row. Evidence: exit 0.
3. The same with `--check`. Evidence: exit 0 and `PASS check`.
4. The same with `--self-test`. Evidence: `PASS real_inputs` and one `PASS <case>` per case of section 7, exit 0.
5. `python3 -m json.tool results/C18/2026-11-29.json > /dev/null`. Evidence: exit 0.
6. The mutation relevance check of section 4.8 from `fa38b1caa7d9cd64ff6fdbb9d7f38d39e9ecd465` to the run head and to `origin/main` prints `not_applicable`, and the runs list shows 46235885927 as the newest completed `verifier-c5-mutation.yml` run on `main`. Evidence: outputs in the receipt.
7. `npm run check:docs`. Evidence: no warning on a changed file, or each explained.
8. `LC_ALL=C grep -rnP '[^\x00-\x7F]' results/C18/ docs/operations/evidence/issue-649-c18-verdict/` and the same on line 47 of `README.md` and line 57 of `docs/operations/consumer-workflow.md`. Evidence: no output.
9. `git diff --name-only origin/main...HEAD` lists exactly the six paths of section 3, and `git diff origin/main...HEAD` changes only line 47 of `README.md` and line 57 of `docs/operations/consumer-workflow.md` in those files.
10. Cold review under AGENTS.md "Before opening a pull request" rule 8; Codex review and Codex security review requested as hard safety rule 10 allows; the pull request labelled `verdict`.

## 10. Sources

- Run [46239450604](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/46239450604), its artifacts and job logs, read 2026-11-29 through the GitHub REST API; the 18 object rows of section 4A.3 read by script from its two `archive-manifest.json` members.
- Mutation run [46235885927](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/46235885927) and the runs list of `verifier-c5-mutation.yml`, read 2026-11-29.
- librdkafka v2.16.0 [`CONFIGURATION.md`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md) (SHA-256 `b68b3e195018f0b77f32ddf9f2dde9c71642631e963571e5e382255a5d326f89`, fetched with `curl` from `raw.githubusercontent.com` on 2026-11-29), lines 138, 139, 140 and 206.
- Confluent.Kafka v2.16.0 [`src/Confluent.Kafka/Consumer.cs`](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/Consumer.cs) lines 470 to 478, fetched with `curl` on 2026-11-29.
- Microsoft, [Apache Kafka client configurations for Azure Event Hubs](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-configurations) and [Migrate to Azure Event Hubs for Apache Kafka](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-migration-guide), read 2026-11-29 with the Microsoft Learn MCP tools.
- This repository at the base commit: the files and lines cited in sections 4A.1 to 4A.3, 4.3, 4.4, 4.6, 4.9 and 8.
- `scenarios/C18/expected.yaml`, `scenarios/C18/scenario.yaml`, docs/blueprint.md lines 244, 743, 804, 1239 and 1339, and docs/operations/verifier-contract.md line 128.

## 11. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope; when a pinned hash differs from a fresh download; when G2 to G6, G10 or G11 fails on the real inputs (a finding under "Verdict integrity", not a fix); when a predecessor pull request is not merged; when pull request 2 starts before pull request 1 has merged and its one dispatch has succeeded; when a `verifier-c5-mutation.yml` run on `main` newer than 46235885927 has completed without success; or when an open question below is unanswered.

## 12. Choices made under "Act or ask"

Ordinary reversible choices within authority (docs/agents/factory.md "Act or ask"); Hari may change any when he reviews either pull request.

1. Shape: the C01 verdict shape for pull request 2, date 2026-11-29.
2. Times are rendered to milliseconds (`'.3f'`), because the C0 takeovers are near 1 s and one decimal would hide their spread.
3. "Marked done" is defined once in paragraph 1, as in the C01 report; verifier names appear only after the plain words.
4. The attribution rule of section 4.3 makes the issue's mechanism definitions testable. Label `B` tests the effect mechanism B describes (a commit past an unprocessed message) whatever its cause.
5. The extract workflow takes no inputs and pins its run, artifacts and objects as constants, so its one dispatch cannot read anything else; the account name comes from the pinned manifest at run time.
6. The extract workflow uses no concurrency group: it changes nothing in Azure and needs no ephemeral environment.

## 13. Deferred work

None. Revision 1's one deferred item, the stale sentence, joins pull request 2 under decision 7255375561 point 3.

## 14. Plan-check answers

(a) Effort that scales with a number unknown at planning time: none. Pull request 1 reads exactly 2 manifests and 18 objects (section 4A.3). Pull request 2's never-processed set has 76 members (6 + 70, the candidates' counts), so the attribution work is bounded by that number. The one runtime element, the extract dispatch, is capped at one run with the exhaustion action of section 9.

(b) The parent split row names one verdict pull request for C18. This plan is stricter: it adds the recomputation of every `expected.yaml` rule, archive and mutation checks, the plain-words order check and the self-test, as docs/agents/pull-requests.md rules 2 and 4 and AGENTS.md "Verdict integrity" require; the attribution and guidance sections, which the issue body requires; and the extract pull request, which decision 7255375561 point 1 requires.

(c) Dependencies neither on `main` nor in the pull requests: the run's artifacts and logs, recorded output pinned by hash and retained until 2027-02-27T07:45:34Z; the mutation summary of run 46235885927, pinned by hash; the 18 archived objects, pinned by the manifests' SHA-256 and checked by pull request 1's script against them, whose availability is deployment assumption 2; the archive access path, deployment assumption 1, both accepted by name in decision 7255780033 point 1; the extract artifact, produced by the one dispatch and pinned by pull request 2's implementer; the librdkafka and Confluent.Kafka files, pinned by tag; the Microsoft pages, not versioned, read 2026-11-29.

## 15. Open questions for Hari

None. Revision 2's one question, the two live assumptions of the extract dispatch, is answered by [decision 7255780033](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/649#issuecomment-7255780033) point 1 (section 8).
