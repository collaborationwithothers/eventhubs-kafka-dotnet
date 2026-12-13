# Contract-grade plan: factory-881 (issue #881)

Revision 2. Base commit: `5976ae97117c9cb94ef704eed4f1097ad83ba864` (`main` on 2026-12-13).

This plan turns the three factory changes that issue #881 proposes into three small, independent rule-text pull requests. Hari adopts or drops each one separately; nothing here changes code under `src/` or `tests/`. Seven points the issue and its comments leave open are listed under "Open questions for Hari", each with a recommendation.

## Goal and authority

- Authority: the issue #881 body (author `haripraghash-bot`, `MEMBER`, `updated_at` 2026-12-12T20:12:06Z). It proposes three changes and requires Hari's decision on each ("Done when"). Issue #881 holds no `## Decision` or `## Approval` comment as of this revision.
- Evidence, not authority: comment 7649310032 ("Evidence from #846, 2026-12-12") and comment 7659016388 (control session evidence, decision point lost between revisions) on #881. Each proposes further changes. Neither is adopted by a decision, so neither is in scope here; each proposal is an open question below (factory.md "Item lifecycle" step 3, authority bullet).
- No item plan approved under factory.md "Item lifecycle" steps 1 and 2 exists for #881. The issue body is a governance proposal; this contract-grade plan is the plan its authority notice asks Hari to approve.
- Goal: each change Hari adopts reaches `main` as rule text in the file that owns the rule, through a pull request Hari merges. Every file changed is on a Hari-only path: `docs/` outside `docs/operations/`, and the dot folders that hold skills (factory.md "Modes of work"; `.github/CODEOWNERS` lines `/.*/` and `/docs/` at the base commit).

## Scope

Split by scope (factory.md "Item lifecycle" step 3 "Split by scope"): three pull requests. Each is one rule change with its budget update, reviewable and green on its own. They share no file except `docs/engineering/startup-budgets.md`, which pull requests A and B both change; whichever opens second rebases on `main` and measures again (R-A4, R-B3).

| PR | Short name | Files allowed to change |
|---|---|---|
| A | `plan-check-input-trace` | `docs/agents/factory-planning.md`, `.agents/skills/plan-check/SKILL.md`, `docs/engineering/startup-budgets.md` |
| B | `arch-tests-focused` | `docs/agents/pull-requests.md`, `docs/engineering/startup-budgets.md` |
| C | `layout-scripts` | `docs/agents/factory-scenarios.md` |

Must not change, in any of the three: `AGENTS.md`, `CLAUDE.md`, `.github/`, `scripts/`, `src/`, `tests/`, `scenarios/`, `results/`, `docs/operations/verifier-mutation.md`, every other skill. The order A, B, C is the planning order only; no pull request depends on another's content.

Branches: `claude/881-plan-check-input-trace`, `claude/881-arch-tests-focused`, `claude/881-layout-scripts`.

## External contracts

Contract wording is pinned below. "Replace X with Y" means the literal text X, which occurs exactly once in the named file at the base commit, becomes Y.

### PR A: plan-check question (e)

A1. `docs/agents/factory-planning.md`, "Item lifecycle step 1: Plan and plan check", item 1. Replace `answers four questions in its comment: (a)` with `answers the plan-check questions (a) to (e) in its comment: (a)`.

A2. Same paragraph. Immediately after the sentence that ends `[#651 plan check 7406833029](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7406833029), finding 1.` and before `A plan check reads every file the plan changes, on `main``, insert this text, preceded by one space:

> Question (e) is: where does each input of each check the plan defines come from? A check here is a validator, verifier predicate, shape or schema check, or gate that the plan adds or changes in code, configuration or rule text and that judges data when it runs; the plan's own acceptance commands and test map are not checks under this question. For each such check, the answer names every input the check reads and its source: a file, constant, configuration or parameter fixed independently of the data the check judges, or a value read from that data. A check that takes its expected values, its selected rule or shape, or its setup from the data it judges is a blocking finding, because wrongly formed data can then select the rule that accepts it. The plan clears the finding by giving the check an independent source for that input, or by stating why the derivation cannot accept wrongly formed data and naming the test in its test map that shows it. For example, a shape check that picks the expected key set from a field of the block it checks passes a whole block of the wrong shape; the run's configuration, read outside the block, is an independent source. A plan that defines no check answers `none`. A check posted before this question was added keeps counting under the rules above. Basis: [#881](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/881) change 1, from [#846 handoff 7620189355](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7620189355) point 1.

A3. Same file, "Contract-grade plans and plan-check subagents". Replace `It answers the four plan-check questions in step 1.` with `It answers the plan-check questions in step 1.`

A4. `.agents/skills/plan-check/SKILL.md`, step 4. Replace `4. Answer the four plan-check questions in` with `4. Answer the plan-check questions in`.

A5. Same file, step 6. Replace `Post the findings and the four answers as one comment` with `Post the findings and the answers to the plan-check questions as one comment`.

A5b. Same file, step 7. Replace `in light of the findings and the four answers.` with `in light of the findings and the answers.`

A6. `docs/engineering/startup-budgets.md`: the six cells `planning` and `plan-check`, each under `claude-code`, `codex` and `antigravity`, take the values `python3 -I scripts/startup-bytes.py measure --rev HEAD` prints at the pull request's head. No other cell changes (no other cell counts the two changed files; read of the manifest at the base commit).

### PR B: architecture tests in focused tests

B1. `docs/agents/pull-requests.md`, "Verification gates", step 1. Replace `are partial runs for this step, and are cited as partial runs.` with:

> are partial runs for this step, and are cited as partial runs. When the pull request changes any `.cs` file under `src/`, or any `*.csproj` or `Directory.*.props` file, the focused tests include the architecture tests: a run with no `--project` option includes them, and a run with `--project` includes them only when one `--project` names `Parchwell.ArchitectureTests`. The architecture tests check the compiled dependencies between projects and feature slices, and any line of code can add such a dependency, not only a `using` directive or a project reference. Basis: [#881](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/881) change 2.

B2. `docs/engineering/startup-budgets.md`: all 15 cells take the values `python3 -I scripts/startup-bytes.py measure --rev HEAD` prints at the head (every cell counts `docs/agents/pull-requests.md`; read of the manifest at the base commit).

B3. The trigger in B1 is open question 5's recommended option. If Hari picks the other option, the revision that applies his answer replaces B1 before implementation.

### PR C: layout scripts are committed

C1. `docs/agents/factory-scenarios.md`: append, after the last paragraph of "Cohort source pins", a new level-three section:

> ### Layout scripts
>
> A pull request that sets or changes a mutation target's timing layout, meaning its cuts in `tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py`, the estimates that size them, a cohort's `source_sha256` pin or `tests/Parchwell.Verifier.Tests/Mutation/c5-sizing-rows.json`, and computes any of those values with a script, commits that script in the same pull request under `tests/Parchwell.Verifier.Tests/Mutation/layout/`, named `<issue number>_<short name>.py`. The script uses only the Python standard library and prints the values the pull request commits. It reads repository inputs from git objects at commits it names. It reads workflow run artifacts, such as sizing-run receipts, from a directory outside the repository given as an argument; it names each artifact by run ID and artifact name, and checks each file's SHA-256 against the digest GitHub lists for that artifact before using it, as the `make_results.py` scripts under `docs/operations/evidence/` do with their inputs. The pull request's implementation notes give the command that reproduces them. A later change to the same values edits and re-runs that script instead of recomputing them by hand. A script is code, not program output, so docs/agents/pull-requests.md rule 8 does not bar it. A script in that folder is not a mutation input: `input_maps` in `c5_runtime.py` selects from the test project only `.cs`, `.csproj`, `.props`, `.targets` and `.resx` files and the runner files it names. Basis: [#881](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/881) change 3.

C2. The folder and file name in C1 are open question 4's recommended option, and C1 leaves out the records of `c5-runtime-qualification.json` under open question 7's option (a). If Hari picks another option on either, the revision that applies his answer replaces C1 before implementation.

C3. `docs/agents/factory-scenarios.md` is not counted by any startup budget cell (read of the manifest at the base commit), so PR C changes no budget.

## Requirements

- R-A1. WHEN PR A merges THEN `docs/agents/factory-planning.md` holds the text of A1, A2 and A3 exactly once each, and no longer holds `answers four questions` or `the four plan-check questions`.
- R-A2. WHEN PR A merges THEN `.agents/skills/plan-check/SKILL.md` holds A4, A5 and A5b and no longer holds the word `four`.
- R-A3. WHEN PR A's text is added THEN no sentence of A2 names a file that a role's startup cells do not count as a new read (`startup-bytes.py check` fails such a read sentence in a skill; A2 is not in a skill, A4 and A5 name only `factory-planning.md`, already counted).
- R-A4. WHEN PR A's head is checked THEN `python3 -I scripts/startup-bytes.py check --rev HEAD` prints `startup-bytes: PASS 15 cells`. IF `main` gains a change to a counted file before merge THEN the session rebases and repeats A6.
- R-B1. WHEN PR B merges THEN step 1 of "Verification gates" holds the B1 text exactly once, and the rest of that section is unchanged.
- R-B2. WHEN PR B's head is checked THEN the startup-bytes check passes as in R-A4, after B2.
- R-B3. IF PR A merges first THEN PR B rebases on `main` and repeats B2 at its new head, and the reverse.
- R-C1. WHEN PR C merges THEN `docs/agents/factory-scenarios.md` holds the C1 section exactly once, after "Cohort source pins", and every earlier line is unchanged.
- R-C2. WHEN PR C's head is checked THEN no counted startup cell changes: `startup-bytes.py check --rev HEAD` passes with the budgets of its base.
- R-ALL1. Every added line is ASCII (no em or en dashes).
- R-ALL2. IF `npm run check:docs` reports a warning in a changed file THEN the implementer fixes it or explains it in the pull request (pull-requests.md rule 8).

## Invariants and safety rules

- No pull request changes a gate's code, a workflow, a test or a mutation input. The relevance test of `c5_runtime.py check` (lines 5062 to 5064 at the base commit) is unaffected: PR C adds rule text only.
- C1's claim that a layout script is not a mutation input rests on `input_maps` (lines 662 to 689 at the base commit), whose only `.py` inputs are `RUNNER`, `c5_projection.py` and, when the companion workflow exists, `CAMPAIGN_VALIDATOR` (`c5_campaign.py`, lines 671 to 672 and line 338), and whose per-project inputs are the five extensions on line 687, and on `project_closure` (lines 598 to 636), whose only extra input is `tests/fixtures/ProbeV2MockCluster.cs`.
- Each pull request touches Hari-only paths and waits for Hari's merge (AGENTS.md GOVERNANCE "Merge rule").
- No `@codex` text in any issue comment (hard safety rule 10).
- The rule each pull request adds is stated once, in the file that owns it; other files cite it (factory-planning.md "Contract-grade plans"). A4 and A5 cite factory-planning.md and restate nothing.

## Test map

Rule-text pull requests have no unit tests. Each requirement maps to a deterministic command with a literal expected result, run at the pull request's head.

| Req | Test | Expected |
|---|---|---|
| R-A1 | `git show HEAD:docs/agents/factory-planning.md`, piped to `grep -o -F` with each of `answers the plan-check questions (a) to (e) in its comment`, `Question (e) is: where does each input`, `It answers the plan-check questions in step 1.`, then `wc -l` | `1` for each |
| R-A1 | the same, with `answers four questions` and with `the four plan-check questions` | `0` for each |
| R-A3, R-A4, R-B2, R-C2 | `python3 -I scripts/startup-bytes.py check --rev HEAD` | `startup-bytes: PASS 15 cells`, exit 0 |
| R-B1 | `git show HEAD:docs/agents/pull-requests.md`, piped to `grep -o -F 'the focused tests include the architecture tests'`, then `wc -l` | `1` |
| R-C1 | `python3 -I scripts/doc-section.py --rev HEAD --heading 'Layout scripts' docs/agents/factory-scenarios.md` | prints the C1 section, exit 0 |
| R-A2 | `git show HEAD:.agents/skills/plan-check/SKILL.md`, piped to `grep -c -w four` | `0` (3 at the base commit: steps 4, 6 and 7) |
| R-C1 | `git diff --stat <base> HEAD -- docs/agents/factory-scenarios.md` | insertions only, no deletions |
| R-ALL1 | for each changed file, `git show HEAD:<file>`, piped to `LC_ALL=C grep -c -P '[^\x00-\x7F]'` (each changed file has 0 such lines at the base commit) | `0` |

Standing fixture rule (plan-pr "Plan rules" rule 2): no pull request adds or tightens a code check, so no test fixture is expected to change. If a fixture of `scripts/tests/test_startup_bytes.py` or any other test is rejected anyway, the implementer does exactly one of: (a) changes the fixture so it passes, keeping every assertion and the boundary it exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the checks produce. Never remove a case, loosen an assertion or change a check. The implementation notes list each change with the check that forces it; the cold review and Codex review check each one. Model: [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2.

## Deployment assumptions

None. The plan relies on no deployed container, image, chart or runtime. One live fact is used, read under factory-planning.md step 1 "Live facts":

- How long the architecture tests take. Read: GitHub REST `GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/jobs/150763654051`, job `.NET tests (Parchwell.ArchitectureTests)` of `.NET verification` run 49015209057 on `main` at `16928698de56faf60d6375a8356a1b98e3dfe732`, 2026-12-12, conclusion `success`. Step 4, `Verify .NET test project` (restore, build and test of that one project on `ubuntu-24.04`), ran from 19:18:11Z to 19:19:13Z: 62 seconds, computed by script. Second read: job 150977363766 of run 49081493503 on `main` at the base commit, 2026-12-13, conclusion `success`; the same step ran from 07:23:31Z to 07:25:27Z: 116 seconds, computed by script. These are two hosted runs, each on a fresh runner, not local measurements. A local run on the planning machine (`./scripts/verify-dotnet.sh --project Parchwell.ArchitectureTests` at the base commit, 2026-12-13) failed at restore with `NU1900` because a private package feed in that machine's NuGet configuration was unreachable, so no local duration was measured. Planning, not a deployment, depends on this number: it informs open question 5 only.

## Plan-check questions

- (a) Effort that scales with a number unknown at planning time: none. Each pull request edits a fixed set of 1 to 3 files; `startup-bytes.py measure` runs once per head, plus once per rebase under R-A4 and R-B3.
- (b) Stricter than a parent plan: no parent plan exists. PR B is stricter than the issue body's wording ("adds or changes a reference") because it triggers on any `.cs` change under `src/`; why is open question 5.
- (c) Tests or checks depending on code or data neither on `main` nor in the pull request: none. Every test in the test map runs repository scripts on `main` against the pull request's own files.
- (d) Routes:
  - `.NET verification`, step `Check startup read budgets` (`.github/workflows/dotnet-verification.yml` line 331 at the base commit runs `python3 -I scripts/startup-bytes.py check --rev HEAD`). It rejects a changed counted file without matching budgets; A6 and B2 change the budgets so it accepts. It runs whatever `scope-gate` decides (line 330 to 331 carry no `if:`).
  - `.NET verification`, `scope-gate` via `scripts/docs-skip-gate.py`: docs-only or not, the check passes for a rule-text change (pull-requests.md "Verification gates" step 3 at the base commit).
  - `Docs advisory` (`.github/workflows/docs-advisory.yml` line 23, `npm run check:docs`): advisory, not blocking (pull-requests.md rule 5).
  - G3 `mutation-gate-inputs.py` (`dotnet-verification.yml` lines 203 to 212): looks only under `tests/Parchwell.Verifier.Tests/` (`scripts/mutation-gate-inputs.py` line 117 and 268); no pull request here changes that folder.
  - Codex review gate and merge queue: unchanged; the merge is Hari's.
  - `scope-gate` result per pull request: PR A changes a file under `.agents/`, so `docs_only=false` and the full .NET suite runs; it changes no code, so the suite's result does not depend on it.
  - `test_c5_*.py` discovery (`dotnet-verification.yml` line 228 at the base commit) and G3: a future layout script named `<issue>_<short name>.py` in `layout/` matches neither the `test_c5_*.py` pattern nor a `.cs` rule of G3.
  - Later steps the goal depends on: plan-check sessions read `factory-planning.md` and the plan-check skill at the revision they run, so question (e) applies from the first check after PR A merges; implementing sessions read pull-requests.md "Verification gates" (factory.md "Authority reads", implementation row); PR C's rule binds a mutation-layout pull request through factory-scenarios.md, which AGENTS.md's documentation map loads for mutation work.
- (e) This plan defines no validator, predicate or gate; its acceptance commands compare repository text with literal values fixed in this plan, not derived from the text they check. Answer: `none` (asked here ahead of PR A for completeness; not required by the rules in force).

## Comparison with #880 (issue body change 1, "Overlap")

- What #880 evaluates: Google's Elephant-Goldfish Model, whose comprehension step has a fresh reviewer explain the design back before judging it ([#880](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/880) body, "Multi-angle review comparison"). It is an experiment, gated on #873's Claude Code local route, and measures blocking findings and tokens.
- What question (e) does: one targeted question, asked only of plans that define a check, about where each check input comes from. It needs no new reviewer, no new skill and no install.
- Overlap: both aim at a reviewer understanding the plan before judging it. Question (e) would have caught the #846 J3 case directly (handoff 7620189355 point 1). Whether a generic explain-back step catches it is not known; #880 measures that.
- Not adopted twice: if PR A merges first, #880's comparison runs against the plan check with question (e), so its baseline includes this change. If #880 later adopts the comprehension step, question (e) stays a separate, narrower duty; neither replaces the other unless Hari decides so on #880.
- Cost [inference, not measured]: question (e) adds reading only for plans that define a check. The issue body cites 154,178 to 214,141 newly cached tokens per plan check on #873; the added cost of question (e) is not measured.

## Acceptance commands

Run at each pull request's head, after `git fetch origin main`:

1. Every command in the test map rows for that pull request; each must produce its expected result.
2. `python3 -I scripts/startup-bytes.py check --rev HEAD`: `startup-bytes: PASS 15 cells`.
3. `npm run check:docs`: no warning in a changed file, or each explained in the pull request.
4. The cold review under pull-requests.md rule 8, with this plan, revision and commit as its specification.

## Size estimate

Estimates of 2026-12-13, by reading the pinned text above, not measured: PR A 3 files, about 10 changed lines (A2 is one long line); PR B 2 files, about 17 changed lines (15 budget values); PR C 1 file, about 4 added lines.

## Reading list

```reading-list
base 5976ae97117c9cb94ef704eed4f1097ad83ba864
change docs/agents/factory-planning.md
change .agents/skills/plan-check/SKILL.md
change docs/engineering/startup-budgets.md
change docs/agents/pull-requests.md
change docs/agents/factory-scenarios.md
section docs/agents/factory-planning.md heading Item lifecycle step 1: Plan and plan check
section docs/agents/factory-planning.md heading Contract-grade plans and plan-check subagents
section .agents/skills/plan-check/SKILL.md heading Steps
section docs/engineering/startup-budgets.md lines 1-40
section docs/agents/pull-requests.md heading Verification gates
section docs/agents/factory-scenarios.md heading Cohort source pins
section scripts/verify-dotnet.sh lines 526-532
section scripts/verify-dotnet.sh lines 605-612
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol input_maps
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol project_closure
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 5056-5066
section scripts/startup-bytes.py lines 1-28
section scripts/docs-skip-gate.py lines 180-196
section scripts/mutation-gate-inputs.py lines 113-118
section scripts/mutation-gate-inputs.py lines 260-272
section .github/workflows/dotnet-verification.yml lines 40-50
section .github/workflows/dotnet-verification.yml lines 195-215
section .github/workflows/dotnet-verification.yml lines 325-335
section .github/workflows/docs-advisory.yml lines 1-23
section .github/CODEOWNERS lines 1-19
section tests/Parchwell.ArchitectureTests/CompiledArchitectureTests.cs lines 50-85
section docs/operations/verifier-mutation.md lines 8-12
section docs/agents/factory.md heading Authority reads
section docs/agents/factory.md heading Item lifecycle
section tests/fixtures/ProbeV2MockCluster.cs lines 1-5
section scripts/tests/test_startup_bytes.py lines 1-30
section docs/operations/evidence/issue-810-c07-verdict/make_results.py lines 1-20
section docs/operations/verifier-c5-sizing.md lines 27-31
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 325-340
section docs/operations/verifier-mutation.md heading C14 measurement of the consumer targets
```

## Sources

- Issue #881 body and comments 7649310032, 7659016388 (read 2026-12-13 through the GitHub REST API).
- Issue #880 body (read 2026-12-13).
- #846 handoffs 7620189355 (point 1, J3 shape), 7628721654 (dependency cycle, reproduced with `Given_ServiceFeatureNamespaces_When_CompiledDependenciesAreChecked_Then_FeatureSlicesAreIsolated`), 7649254803 (layout and pins redone by script) (read 2026-12-13).
- `docs/operations/verifier-mutation.md` "C14 measurement of the consumer targets" at the base commit: qualification records "derived from the receipts ... by a script that the pull request does not commit".
- Run 49015209057, job 150763654051 (Live facts read above).
- `scripts/verify-dotnet.sh` lines 608 to 610 at the base commit: the architecture tests run whenever `is_selected Parchwell.ArchitectureTests` is true, and `is_selected` (lines 526 to 532) is true for every project when no `--project` is given; `tests/Parchwell.ArchitectureTests` has no `Trait` attribute at the base commit (`git grep -n Trait`, no output), so `--tier fast` does not filter them out.
- No Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour is relied on (plan-pr "Plan rules" rule 1 does not apply).

## Open questions for Hari

1. **Which of the three changes do you adopt?** The issue's "Done when" needs your decision on each. Your approval names the pull requests it adopts (A, B, C); an unnamed one is dropped. Recommendation: adopt all three. Each is a few lines and targets a cause that the #846 handoffs name (a session's reading, not a measurement, as the issue body says).
2. **Design-record completeness check (comment 7649310032).** It proposes that a plan check of a plan with verdict or validity rules checks each rule against the ADR, its amendments, the blueprint and the expected outcome, naming the covering rule and test for each requirement an actor can meet or break. Options: (a) add it to PR A as part of the plan-check questions; that changes PR A's scope and needs a new plan check; (b) a separate issue. Recommendation: (b). It is a different duty from input tracing (completeness, not provenance), it needs its own definition of "the design record" and of a requirement an actor "can meet or break", and comment 7649310032 reads three of the five #846 findings as gaps of this kind (the control session's reading, not a measurement), so it deserves its own plan and check rather than a rider.
3. **Control-session lesson and decision-carry check (comments 7649310032 and 7659016388).** One proposes that a control session recommends a whole-rule audit after a second plan-level gap in code review; the other, that a control session check every point of every decision against the head or revision before reporting ready or approving. Both change the `control-session` skill or factory-control.md, outside the issue body's three changes. Options: (a) add a PR D to this plan; (b) a separate issue. Recommendation: (b), one issue for both, because neither was in the scope you chose on 2026-12-11. Note: the decision-carry proposal has two halves. The half "before a control session reports a pull request ready" is a control-session duty. The half "before a plan revision is approved" could instead be a plan-check duty, which PR A's file owns; the new issue should decide where it goes.
4. **Where layout scripts live (issue change 3, "Open").** Options: (a) `tests/Parchwell.Verifier.Tests/Mutation/layout/<issue>_<short name>.py`, beside the runner whose cut tables they build; (b) `items/<issue>/`, beside the plan; (c) one reusable layout tool, built under its own issue, with C1 requiring its use; (d) `docs/operations/evidence/issue-<number>-<name>/`, beside the existing `make_results.py` scripts that read run artifacts the same way. Recommendation: (a). The C02, C04, C06, C07 and C14 sections of `docs/operations/verifier-mutation.md` describe re-cutting the same consumer targets each time, so a script kept beside the runner is the one a later item finds; (c) may follow once two committed scripts show what is common. Trade-off of (a): the folder is under `Parchwell.Verifier*/`, a Hari-only path, as mutation-layout pull requests already are. Trade-off of (d): it keeps the scripts with other evidence code, under `docs/operations/`, which is not Hari-only, but away from the runner a later layout change edits.
5. **How a session decides that a change "adds or changes a reference" (issue change 2, "Open").** Options: (a) any `.cs` change under `src/`, or any `*.csproj` or `Directory.*.props` change (B1 as pinned); (b) the session's judgement that the change adds or changes a reference between projects, namespaces or slices. Recommendation: (a). It needs no judgement and costs one project run. In the #846 cycle (handoff 7628721654), one direction was a `using Parchwell.Verifier.Judge;` directive in `C14Judgement.cs`, which a careful reader could have spotted, and the other was a fully qualified call in `ConsumerPhaseEvidence.cs` line 180, which a reader scanning for `using` directives or project references would miss. Under (b) the session's judgement decides, and #846 shows that judgement can be skipped. Cost: the two hosted runs above took 62 and 116 seconds for restore, build and test of that project; a local run's duration is not measured.
6. **Duration of the architecture tests locally (issue change 2, "Open").** Not measured on this machine (restore failed, Live facts read above). The two hosted figures are 62 and 116 seconds. Option: accept the rule without a local figure, or ask the implementer of PR B to time one local run and record it in the pull request. Recommendation: accept without; the rule's cost is bounded by one project run per pull request that changes `src/`.

7. **Do qualification records count as layout?** The issue names "estimates, pins, sizing rows". The C14 pull request also derived the records of `c5-runtime-qualification.json` from sizing-run receipts with a script it did not commit (`docs/operations/verifier-mutation.md` line 418 at the base commit). Options: (a) C1 as pinned, without those records; (b) add them to C1's list. Recommendation: (b). They are rebuilt from receipts after each re-cut, which is the same rework the issue targets, and C1 already covers scripts that read artifacts. This widens the issue's wording, so it is your call.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract (any pinned text above), a requirement or the scope, including a file outside its pull request's row in "Scope".
