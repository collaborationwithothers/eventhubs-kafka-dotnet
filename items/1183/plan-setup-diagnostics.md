# First-worker setup diagnostics

Report the synthetic first worker's progress when its exit code breaks setup in the unusable-predecessor theory. Keep that failure distinct from the expected second-worker exit. This work makes no claim about why an earlier run failed.

## Goal and authority

[Issue 1183](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1183) is the whole candidate. [Tool assignment](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1183#issuecomment-8282574595) precedes item approval. No split or superseding decision.

> ## Outcome
>
> When the first worker fails during setup, the engineer reading the failed test can identify the last observed stage and distinguish setup failure from the expected rejection of an unusable predecessor.
>
> ## Acceptance criteria
>
> - A controlled synthetic first-worker failure reports the phase, predecessor case, worker, actual exit code and observed milestones, including an explicit indication when none occurred.
> - The same failure still fails the test before the second worker starts.
> - All existing predecessor cases retain their assertions and pass under normal synthetic execution.
> - Diagnostics expose no raw payloads, environment dumps or credentials.
> - No retries, timeout changes, production changes, scenario changes or Azure execution are introduced.

## Scope

Change only tests/Parchwell.LoadGen.Tests/Host/B10SecondWorkerTests.cs. All other paths stay fixed. Estimate on 2027-01-01 from that fixture and the cases below: one file, about 65 changed lines for first-exit handling, event projection and regression tests.

## External contracts

Only the setup assertion message changes. Use this exact diagnostic line with substitutions below, independent of runner framing.

`setup phase=C0 case=missing worker=pod-first exit=1 milestones=none`

Use the theory's phase and predecessor case exactly as declared, and the signed invariant decimal exit. Project only exact first-worker events from the existing fixture's Events list, in observed order, retaining repetitions. Map `register:pod-first`, `producer:pod-first`, `publish:pod-first`, `complete:pod-first` to `register`, `producer`, `publish`, `complete` respectively. Join with commas without spaces. The final token identifies the last observed milestone. Ignore everything else and use `none` for an empty projection.

## Requirements

1. WHEN the unusable-predecessor theory awaits its first worker and receives a nonzero status, THEN fail the test with the diagnostic before modifying predecessor data or starting the second worker. Take the snapshot at exit. Do not infer any unobserved intermediate stages.
2. WHEN setup returns zero, THEN retain every setup and second-worker assertion and the original predecessor manipulations. WHEN the second worker returns its expected 1, THEN no setup diagnostic applies. Leave unrelated fixture consumers unchanged.
3. WHEN rendering any failure, THEN emit only the fields and fixed vocabulary above. WHEN execution throws before returning an exit, THEN propagate the existing exception unchanged. Never manufacture an exit or dump exception data into a new message.

## Invariants and safety

Keep each existing assertion in its original member with the same arguments and waits. In particular keep both awaited equality checks verbatim. A fixture scoped to the unusable theory can check its actual result before returning to that first equality. Keep the default fixture path unchanged. Use fixture-local state. No changes to timing, retries, worker execution, scenarios, dependencies or Azure. No extra collection of inputs, payloads or secrets.

Enforced checks: none. This enriches the existing zero-exit assertion only. If any existing fixture is rejected by a tightened check, preserve each case, assertion and boundary while making the fixture valid, or for deliberately invalid input retain it and change expected values only to the specified results. Never loosen assertions or change checks. List any such changes and forcing checks in PR implementation notes for cold and Codex review. No such change is anticipated.

## Test map

Add synthetic xUnit coverage in the same class. Names below identify cases, leaving method names to the implementer.

- R1/R3, Empty setup. Exercise the same awaited first-exit handling used by the fixture, substituting a synthetic first result of 1 with no events, C0 missing. Expect an assertion failure with the exact contract line. Place a second-start sentinel immediately after that await and assert it remains false. A log-only failure or successful return fails this test.
- R1/R3, Partial setup. Same failure path with C1 incomplete, exit 7 and events `register:pod-first`, `producer:pod-first`, `read:synthetic-private`, `complete:pod-second`. Expect exactly `setup phase=C1 case=incomplete worker=pod-first exit=7 milestones=register,producer` and no second start. Rejects a hardcoded status or a dump of events.
- R1/R3, Ordered setup. C0 failed, exit -1, events `publish:pod-first`, `complete:pod-first`, `publish:pod-first`. Expect exactly `setup phase=C0 case=failed worker=pod-first exit=-1 milestones=publish,complete,publish` and no second start. Rejects inferred order or deduplication.
- R2, Normal synthetic execution. Run the original class including both phases C0 and C1 crossed with missing, ambiguous, failed and incomplete. Require first exit 0, second exit 1 and all existing assertions at lines 103-134 passing, including no registration or producer for pod-second. The complete-predecessor cases at 30-101 still expect both exits 0. Rejects treating every exit 1 as setup failure.
- R1-R3, Wiring inspection. Check the diff against lines 103-134 and 165-221. Verify every unusable row passes its actual case, phase, first result and event list into the tested path before any predecessor mutation or second call, with no catch or alternate route swallowing a failure. Verify the closed output vocabulary and unchanged exception propagation. Rejects a disconnected helper or a second call moved before the assertion.

## Acceptance

From repository root on Linux with the pinned SDK, run these focused checks. Require successful locked restore, clean Release build and all mapped executable cases passing in diagnostics.xml with no skips. Inspect the report for the specified rows and perform the wiring inspection. After committing the implementation, require zero findings from the final command.

```sh
dotnet restore Parchwell.slnx --locked-mode
dotnet build Parchwell.slnx -c Release --no-restore
dotnet test --project tests/Parchwell.LoadGen.Tests/Parchwell.LoadGen.Tests.csproj -c Release --no-build --minimum-expected-tests 1 -- --filter-class Parchwell.LoadGen.Tests.Host.B10SecondWorkerTests --report-xunit-xml --report-xunit-xml-filename diagnostics.xml
python3 -I scripts/check-tests.py --base origin/main --head HEAD
```

Require normal hosted checks on the PR. No dispatch or later science depends on this change. A setup failure remains a failure and its diagnostic is evidence, never grounds to retry or waive it.

## Sources and route assessment

Base main 06558ef42cfd1c1b9e189495db31e7f16d4ddfcd. Line references below and in the reading list use this commit.

(a) Fixed checks on a fixed class and diff. No variable investigation or retry loop.
(b) Scope is limited to the setup failure from the issue. Extra synthetic inputs check the same message boundaries.
(c) Deployment assumptions: none. The fixture supplies its own dependencies and records the events at lines 165-221 and 280-330. The other fixture user in B10TimeoutEvidenceExportTests.cs:11-15 keeps the default path. No external service behaviour is assumed.
(d) Routes below use the matching files and ranges in the reading list.

- global.json:1-10 pins the SDK and test platform. Parchwell.slnx:1-16 includes both worker builds needed by the packaging test at 136-148 and the LoadGen test project, whose project file lines 1-12 select the test runner and LoadGen reference.
- The verification workflow at 33-50,65-70,96-100 runs the non-doc matrix. docs-skip-gate.py:136-165 excludes this path from docs-only. merge-group-reuse.py:298-314 can reuse prior evidence or fall back to the suite. dotnet-test-shards.tsv:9 assigns a different class. verify-dotnet.sh:196-205,443-458,470-474,584-585,608-622 runs this class in rest, with build, test and report checks. dotnet-verification.proj:40-60,93-104 accepts nonempty passing reports and selects compiled tests. check-dotnet-matrix.py:302-358 accepts methods covered once across shards, aggregated at workflow lines 307-314.
- Workflow lines 180-198,215-225,263-299 run the diff gates. check-tests.py:67-80,479-509,664-685,708-720,849-865 compares assertions and helper calls per member against the merge base. Add cases without changing prior calls, discovery, waits or skips. check-verifier-tests.py:148-150, mutation-gate-inputs.py:113-117, build-file-gate.py:144-153 and workflow-gate.py:1216-1228 target other paths. plan-scope-gate.py:245-258,1118-1121 leaves this ordinary test source unprotected. gate-route.py:279-290 passes successful checks.
- Workflow lines 409-488 and 515-581 exercise unchanged lifecycle, chart, worker and Terraform inputs. The review gate at 497-514 reports on PRs and enforces at queue time per codex-review-gate.py:674-714. Require a passing review record for the actual head. No review outcome is assumed.

(e) None. No new validator or data gate.
(f) None. No startup rules move.

## Reading list

```reading-list
base 06558ef42cfd1c1b9e189495db31e7f16d4ddfcd
change tests/Parchwell.LoadGen.Tests/Host/B10SecondWorkerTests.cs
section AGENTS.md heading Handoffs
section tests/Parchwell.LoadGen.Tests/Host/B10SecondWorkerTests.cs lines 30-148
section tests/Parchwell.LoadGen.Tests/Host/B10SecondWorkerTests.cs lines 165-221
section tests/Parchwell.LoadGen.Tests/Host/B10SecondWorkerTests.cs lines 280-330
section tests/Parchwell.LoadGen.Tests/Host/B10TimeoutEvidenceExportTests.cs lines 11-15
section tests/Parchwell.LoadGen.Tests/Parchwell.LoadGen.Tests.csproj lines 1-12
section global.json lines 1-10
section Parchwell.slnx lines 1-16
section .github/workflows/dotnet-verification.yml lines 33-50
section .github/workflows/dotnet-verification.yml lines 65-70
section .github/workflows/dotnet-verification.yml lines 96-100
section .github/workflows/dotnet-verification.yml lines 180-198
section .github/workflows/dotnet-verification.yml lines 215-225
section .github/workflows/dotnet-verification.yml lines 263-299
section .github/workflows/dotnet-verification.yml lines 307-314
section .github/workflows/dotnet-verification.yml lines 409-488
section .github/workflows/dotnet-verification.yml lines 497-514
section .github/workflows/dotnet-verification.yml lines 515-581
section scripts/docs-skip-gate.py lines 136-165
section scripts/merge-group-reuse.py lines 298-314
section scripts/dotnet-test-shards.tsv lines 9-9
section scripts/verify-dotnet.sh lines 196-205
section scripts/verify-dotnet.sh lines 443-458
section scripts/verify-dotnet.sh lines 470-474
section scripts/verify-dotnet.sh lines 584-585
section scripts/verify-dotnet.sh lines 608-622
section scripts/dotnet-verification.proj lines 40-60
section scripts/dotnet-verification.proj lines 93-104
section scripts/check-dotnet-matrix.py lines 302-358
section scripts/check-tests.py lines 67-80
section scripts/check-tests.py lines 479-509
section scripts/check-tests.py lines 664-685
section scripts/check-tests.py lines 708-720
section scripts/check-tests.py lines 849-865
section scripts/check-verifier-tests.py lines 148-150
section scripts/mutation-gate-inputs.py lines 113-117
section scripts/build-file-gate.py lines 144-153
section scripts/workflow-gate.py lines 1216-1228
section scripts/plan-scope-gate.py lines 245-258
section scripts/plan-scope-gate.py lines 1118-1121
section scripts/gate-route.py lines 279-290
section scripts/codex-review-gate.py lines 674-714
```

## Open questions for Hari

None

## Stop rule

Stop and hand off under AGENTS.md GOVERNANCE "Handoffs" if a contract, requirement or scope change is needed.
