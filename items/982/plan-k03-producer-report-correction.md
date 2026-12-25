Revision: 1

# k03-producer-report-correction: correct two wording points in the published K03-producer report

This plan covers one pull request, `k03-producer-report-correction`, labelled `verdict`. It changes two paragraphs of `results/K03/2026-12-25.md`: one source citation gains the run's commit, and the two `oom_kill` values gain their owner. The verdict, every number, the results JSON and README.md stay as they are.

Base commit: `main` at `af0cfcc3d1deae8ef8083b88212dc87a80698888`. Every repository citation is read at that commit unless another ref is named. Plan branch `claude/982-plan`. "The run's commit" is `01ca65234c1ca382a90d2cb6847747c227fd71ec`. "The generator" is `docs/operations/evidence/issue-982-k03-producer-verdict/make_results.py`, and "the receipt" is `receipt.md` in the same folder.

## 1. Goal and authority

Goal. After the merge, a reader of the published report can open the cited source lines at the commit the run used, and cannot take the two `oom_kill` zeros to mean that no container was killed. The generator still reproduces the published files byte for byte.

Authority: [decision 8067918065](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/982#issuecomment-8067918065), which answers [request 8067878205](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/982#issuecomment-8067878205). Its recorded points:

> 1. One small later pull request, labelled `verdict`, corrects both points in the K03-producer report, after [pull request 1029](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/1029) has merged.
> 2. The citation of `src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectRun.cs` lines 98 and 168 names the run's commit, `01ca65234c1ca382a90d2cb6847747c227fd71ec`.
> 3. The report says that `oom_kill_before` and `oom_kill_after` count the publisher container's own cgroup.
> 4. As the request states, the verdict, the numbers and the README row stay as they are.

The decision leaves the exact wording to Hari's judgement at the merge. Section 3 proposes it. Pull request 1029 merged as the base commit.

The issue's `Outcome`:

> A published result says whether, with delivery to Event Hubs stalled, a producer at a lower pod memory limit is killed for memory before `Produce` reports `Local_QueueFull`, compared with the same producer at the baseline memory limit. The result rests on evidence that survives the kill, and it fixes the lower limit that K03-heap and K03-gcmode reuse.

The issue's `Acceptance criteria`:

> - A smoke on our cluster has recorded each open live fact under "Why" that needs the cluster, before the scenario's memory limits, rate, payload, stall mode and expected outcome are approved.
> - The lower memory limit was chosen from a smoke that used the same rate, payload and stall mode as the scenario run.
> - The scenario run has two configurations that differ only in the producer's memory limit, with five repeats each.
> - Every counted repeat has exactly one of ADR-024's four endings, and the published result gives each repeat's ending and memory evidence.
> - The published result states the parts of K03's producer question that were not tested.
> - Each Azure dispatch, smokes included, followed a passing rehearsal of the same `main` commit, and the plan states what that rehearsal cannot show.
> - No message of these dispatches reaches `document-events`.
> - No network policy created by a run remains after that run ends, whether it passed or failed.
> - The verifier change passed mutation acceptance, and a full-suite campaign reported `equivalent`, before publication.
> - The published consumer half of K03 is not changed.

Pull request 1029 published the result under the approved `k03-producer-verdict` plan. This plan reopens none of those criteria. It names no workflow run and reaches no Azure resource. The last criterion still binds, and section 2 keeps the consumer files unchanged.

## 2. Scope

Files allowed to change:

1. The generator. It renders the report, so the two texts change there.
2. `results/K03/2026-12-25.md`, written by the generator, never by hand.
3. The receipt.

Paths that must not change: everything else, and by name `results/K03/2026-12-25.json`, README.md, `results/K03/2026-12-22.md`, `results/K03/2026-12-22.json`, `scenarios/`, `src/`, `tests/`, `docs/adr/` and `docs/operations/k03-producer-subject.md`.

Not in scope. The self-review record of [pull request 1029](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/1029) lists four more P2 findings it left open: the receipt's list of typed values, the missing self-test of `check_statements`, the missing read date of the Kubernetes quote in the report, and one docstring. The decision covers two wording points only, so this plan leaves those four with the answers recorded there.

## 3. External contracts

Published wording, pinned exactly. Each replacement applies to `results/K03/2026-12-25.md`.

### 3.1 The citation (section "Garbage collection (recorded only)")

Old text, which occurs once:

```text
(`src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectRun.cs` lines 98 and 168)
```

New text:

```text
(`src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectRun.cs` lines 98 and 168 at `01ca65234c1ca382a90d2cb6847747c227fd71ec`)
```

The rest of the paragraph stays. The form follows the consumer report, which cites source lines "at" a full commit SHA (`results/K03/2026-12-22.md` line 73).

### 3.2 The two counters (section "Run validity and evidence")

The paragraph that starts "Each repeat's `manifest.json` is only in the private archive." gains this text at its end, after "to be read before a verdict." and one space:

```text
Both `oom_kill` values count kills in the publisher container's own cgroup ([publisher contract](../../docs/operations/k03-producer-subject.md#publisher)). They do not count the producer container, which was `OOMKilled` in all five C1 repeats.
```

### 3.3 Hashes

SHA-256 of the whole files:

| File | Before | After |
|---|---|---|
| `results/K03/2026-12-25.md` | `00b1758849f879f40b6dfabcc5716d8b581be1168b5f32fca198dc51f142aabf` | `bc2ce956101abe43400fedb11012f6c2d5d60981af36a9ec9984c42ecf3cbd1e` |
| `results/K03/2026-12-25.json` | `90824d49604117806189243570ce105ed276aad0f1c641b375ac71b3523d8f02` | the same |

The "after" hash comes from the planner's dry run of 3.1 and 3.2 (section 9). README.md has no pinned hash, because another pull request may change its other lines; R3 pins it by the diff.

## 4. Requirements

- R1. WHEN the generator renders the report, THEN the citation reads as 3.1 states, and its commit is the generator's run-head constant (`HEAD`), not a second typed copy.
- R2. WHEN the generator renders the report, THEN the manifest paragraph ends as 3.2 states.
- R3. WHEN the generator writes its outputs, THEN `results/K03/2026-12-25.json` and README.md are byte-identical to the base of the pull request, and the report differs from its old text only by 3.1 and 3.2.
- R4. WHEN the receipt is read after the change, THEN one new section states: that the report was corrected after publication; the date; decision 8067918065; the two changed paragraphs; that no measured value, verdict, JSON or README text changed; and the results of A1 to A3. The receipt's existing text stays, because it records the first publication.
- R5. WHEN an input is missing or its SHA-256 differs from its pin, THEN the generator prints `FAIL R1: ...`, exits 1 and writes nothing. This is existing behaviour. The implementer does not edit the report by hand to get past it.

## 5. Invariants and safety rules

- The verdict stays `confirmed`. No expected outcome, rule or number changes (AGENTS.md "Verdict integrity").
- The pull request carries the label `verdict` from the moment it opens, because an edit of `results/` outside such a pull request is a P0 (AGENTS.md "Code Review Rules").
- The merge is Hari's.
- No check of the generator is added, removed or changed.

## 6. Test map

| Requirement | Test | Input | Expected |
|---|---|---|---|
| R1 | count of the 3.1 new text in the report; count of the old text with its closing bracket | the committed report | 1; 0 |
| R2 | count of the 3.2 text in the report | the committed report | 1 |
| R1, R2, R3 | A3, SHA-256 of the report and the JSON | the committed files | the "After" column of 3.3 |
| R3 | A4, changed files and lines | the pull request diff | the three files of section 2; the report has 2 lines added and 2 deleted |
| R3 | A2, `--check` | the ten pinned inputs | `PASS check`, exit 0 |
| R4 | reading by the cold review | the receipt | each item of R4 is present |
| R5 | A1, `--self-test`, whose existing R1 cases cover a changed and a missing input | built-in fixture | `PASS self-test: 52 predicate checks`, exit 0 |

The plan adds and tightens no check, so it needs no fixture rule.

## 7. Deployment assumptions

None. The change deploys nothing.

## 8. Acceptance commands

`$G` is the generator's path. `$IN` is a directory outside the repository that holds the ten inputs, under the names in the generator's `INPUTS` list. The receipt's "Inputs" section gives the download commands. The run's six artifacts expire on 2027-03-25 (the report, "Run validity and evidence").

- A1. `python3 -I $G --self-test` prints `PASS self-test: 52 predicate checks` and exits 0.
- A2. `python3 -I $G --inputs "$IN"` exits 0; then `python3 -I $G --inputs "$IN" --check` prints `PASS check` and exits 0.
- A3. `sha256sum results/K03/2026-12-25.md results/K03/2026-12-25.json` prints the "After" values of 3.3.
- A4. `git diff --numstat "$(git merge-base origin/main HEAD)" HEAD` lists the three files of section 2 only, with `2 2 results/K03/2026-12-25.md`.
- A5. `npm run check:docs` reports no issue in the report or the receipt.

## 9. Sources

Repository sources, read with git:

- `src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectRun.cs` at the run's commit: line 98 creates the payload array, and line 168 passes it to `Produce`. At the base commit line 98 names a different variable and line 168 is `json.WriteNumber("partition", state.partition);`. Pull request 1028 made that change.
- `src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectPublisher.cs` at the run's commit, lines 23, 25, 35 and 36: the publisher reads both values from its own `ProducerSubjectCgroup` and writes them as `oom_kill_before` and `oom_kill_after`.
- `src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectCgroup.cs` at the run's commit, lines 6 to 8 and 39: the class reads "the container's own cgroup", and the value is the `oom_kill` key of `memory.events`.
- `docs/operations/k03-producer-subject.md`, "Publisher" step 2 and "Manifest"; the same statements stand at the run's commit, lines 130 and 154.
- docs/adr/ADR-024.md line 45: the count "is group-level evidence for its own container, not victim identity".
- `results/K03/2026-12-25.md`, table "C1, 512 MiB": `OOMKilled`, exit code 137, in all five repeats.

The change states no new Kafka, librdkafka, Azure or kernel behaviour, so no external page is cited.

Dry run by the planner on 2026-12-25, in a scratch worktree at the base commit, with nothing pushed. All ten inputs were downloaded and equal their pins. Unchanged, the generator printed `PASS self-test: 52 predicate checks` and `PASS check`. With 3.1 and 3.2 applied it printed both again, the report and JSON had the "After" hashes of 3.3, and README.md did not change. `npm run check:docs` reported no issues in the report. The receipt was not changed in that dry run.

## 10. Open questions for Hari

None.

## 11. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope. In particular it stops when an input cannot be downloaded or fails its pin, when A3 gives another hash, or when `results/K03/2026-12-25.md` or the generator has changed on `main` since the base commit.

## 12. Plan-check answers

(a) None. The inputs are ten fixed files and the change is two fixed texts.

(b) Not stricter in outcome. R1's use of the existing constant and R4's receipt section are the means to keep the committed evidence true. 3.2's second sentence goes one step past point 3 of the decision: it says what the values do not count. It serves the reason the request gives, that a reader can take the zeros as "nothing was killed". Hari judges the wording at the merge (decision, last paragraph).

(c) The run artifacts, job logs and mutation summaries, which are on neither `main` nor the pull request. The dry run checked each against its pin.

(d) Routes, at the base commit:

- `.NET verification` (`.github/workflows/dotnet-verification.yml` line 235). `scripts/docs-skip-gate.py` `is_allowlisted_doc` does not admit `results/` or a `.py` file, so every test runs. The planner ran its `classify_diff` on the dry-run commit: not docs-only, `non_doc_path`. `git grep` finds no file under `.github`, `scripts`, `tests`, `infra`, `charts` or `src` that names `results/K03` or the evidence folder.
- Gates G2, G3, G4 and G5 (docs/agents/factory-merge-autonomy.md lines 18 to 21) judge tests, mutation gate files and build files. The pull request changes none.
- Mutation runtime qualification (the same workflow, lines 225 to 233). `c5_runtime.py check` on the dry-run commit against the base returned `{"reasons": [], "status": "not_applicable"}`.
- `Lifecycle verification` (the same workflow, line 357) runs tests under `infra/scripts/tests`. The pull request changes nothing they read.
- `--check` of the generator: passed in the dry run.
- `Codex review gate` follows a review, which is a judgement and not a route.

(e) None. The plan adds or changes no check.

(f) `none`.

## 13. Size estimate

Estimate, dated 2026-12-25: 3 files and about 25 changed lines. The basis is the dry run, which changed 8 lines of the generator (5 added, 3 deleted) and 4 of the report (2 added, 2 deleted), plus the new receipt section.

## Reading list

```reading-list
base af0cfcc3d1deae8ef8083b88212dc87a80698888
change docs/operations/evidence/issue-982-k03-producer-verdict/make_results.py
change docs/operations/evidence/issue-982-k03-producer-verdict/receipt.md
change results/K03/2026-12-25.md
section docs/operations/evidence/issue-982-k03-producer-verdict/make_results.py symbol render_md
section docs/operations/evidence/issue-982-k03-producer-verdict/make_results.py symbol run
section docs/operations/evidence/issue-982-k03-producer-verdict/make_results.py lines 34-81
section docs/operations/evidence/issue-982-k03-producer-verdict/receipt.md lines 1-68
section results/K03/2026-12-25.md heading Garbage collection (recorded only)
section results/K03/2026-12-25.md heading Run validity and evidence
section results/K03/2026-12-25.md heading C1, 512 MiB
section results/K03/2026-12-22.md line 73
section docs/operations/k03-producer-subject.md heading Publisher
section docs/operations/k03-producer-subject.md heading Manifest
section docs/adr/ADR-024.md lines 45-45
section src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectRun.cs lines 95-175
section src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectPublisher.cs lines 18-43
section src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectCgroup.cs lines 1-40
section scripts/docs-skip-gate.py symbol is_allowlisted_doc
section scripts/docs-skip-gate.py symbol classify_diff
section .github/workflows/dotnet-verification.yml lines 225-240
section .github/workflows/dotnet-verification.yml lines 355-362
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol check
section docs/agents/factory-merge-autonomy.md lines 16-23
section package.json lines 6-9
section AGENTS.md heading Code Review Rules
section README.md lines 81-81
section results/K03/2026-12-25.json lines 578-600
```
