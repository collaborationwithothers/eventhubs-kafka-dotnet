# Implementation Plan: Protect all tests from weakening

**Branch**: `claude/841-spec-kit-trial` (trial files only); the change itself is built on its own branch | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md), approved at `ab03f8c189b4d9ab6815ee46467cfa0e93be2f6e` and amended since; this plan was approved at `b68652dfa893fe1ac733fd954d66acce0fd4a7d5`

## Summary

This repository's merge gates are numbered: G1 is the Codex review, G2 protects verifier tests, G3 the mutation test settings, and G4 the build files. A new gate, G5, stops a pull request that clearly weakens a test outside the verifier until Hari approves that exact version. It is a new script that reuses the reader of the verifier gate without editing it. It adds rules for shared test data, Terraform tests and four kinds of weakening that the reused rules would miss. It runs in the required check directly after the verifier gate, and it blocks from the day it is merged.

## Technical Context

**Language/Version**: Python 3.12 or later, standard library only, run as `python3 -I`

**Primary Dependencies**: `scripts/check-verifier-tests.py`, loaded as a library and not edited; `scripts/gate-route.py`; git

**Storage**: N/A

**Testing**: `unittest` under `scripts/tests/`, against temporary git repositories

**Target Platform**: GitHub-hosted `ubuntu-24.04`; the tests also run on macOS

**Project Type**: Command-line check in CI

**Performance Goals**: Under 30 seconds in CI (a target, not a measurement). The prototype read all 270 files once in 10.9 seconds of processor time on a Mac

**Constraints**: Reads commits through git only; never runs a file it judges; no new package

**Scale/Scope**: Five test projects, 270 C# files, 1,676 tests on 2026-12-24

## Constitution Check

| Principle | Result |
|---|---|
| I. Safety First | Pass. No Azure access. No trigger changes: one gate step and one test step are added to an existing workflow, which only Hari merges |
| II. Verdict Integrity | Pass. No `results/` or `expected.yaml` file is touched |
| III. Tests Are Not Weakened | Pass, with one point to review. Two existing tests hold literal copies that must change: the gate lists, literal messages and rule pointers in `scripts/tests/test_gate_route.py` and the workflow hash in `infra/scripts/phase/tests/test_workflow.py`. Both are updated to the new value. No assertion is removed |
| IV. Gates Judge Independently | Pass. The gate, its tests and its wiring are on paths that only Hari merges. An error fails the gate. A test shows each rejection |
| V. Verified Claims Only | Pass. Prototype counts are labelled. SC-004 is measured with the finished gate |

Checked again after the design: no change.

## Design

1. **Reuse without editing.** `scripts/check-tests.py` loads `scripts/check-verifier-tests.py` from its own folder and calls its git access, readers and per-file rules. It drops the three findings that flag any edit ([research 1 and 2](./research.md)).
2. **Four rules of its own.** Calls to checking helpers, entries of case sources, the modifiers of a test method, and skips compared test by test ([contract](./contracts/check-tests.md)).
3. **Path rules.** Every folder under `tests/` falls in one path class ([data model](./data-model.md)). A new test project is covered with no list to update (FR-001).
4. **Routing.** `scripts/gate-route.py` accepts `G5`. Nothing else in it changes, so one approval of the head commit clears G2 and G5 together (FR-005, FR-009).
5. **Wiring.** One step after "Check verifier tests against main", with the same `GH_TOKEN` setting, and one step that runs the gate's tests after "Test the verifier test gate".

## Requirement coverage

| Requirement | Where |
|---|---|
| FR-001, FR-004, FR-012, FR-014 | Path classes |
| FR-002, FR-003 | Reused findings plus the four new rules |
| FR-005, FR-009 | `gate-route.py` with `G5` |
| FR-006 | `unparsable-file`, `unsupported-entry`, exit status 2 |
| FR-007 | Output contract |
| FR-008 | `check-verifier-tests.py` and its tests stay unedited |
| FR-010 | The gate, its router, its tests, its workflow and its rules are under `/scripts/`, `/.github/` and `/docs/`. The `main-protection` ruleset requires Hari's review there (patterns `/scripts/`, `/.*/` and `/docs/`, read on 2026-12-24). The hash in `infra/scripts/phase/tests/test_workflow.py` is outside those paths, but it does not decide the gate's result |
| FR-011 | Gate row, "Not caught" list and corrected statements in the documents below |
| FR-013 | The step is in the required check from the first merge |
| SC-001, SC-002, SC-005 | One test per code, trigger and path class, SC-001's examples in each of the five projects, and add-only cases, in `test_check_tests.py` |
| SC-003 | The verifier gate's existing tests |
| SC-004 | Replay in [quickstart](./quickstart.md) step 5, reported in the pull request |

## Points for Hari

1. **A renamed variable inside an assertion goes to Hari.** Accepted on 2026-12-24 ([research 4](./research.md)).
2. **An assertion that is changed for a good reason also goes to Hari**, such as a new expected value after an intended change.
3. **A shared reader.** A later mistake in `check-verifier-tests.py` can affect both gates. Each gate's own tests run in the required check.

## Project Structure

### Documentation (this feature)

```text
specs/001-protect-all-tests/
|-- spec.md
|-- plan.md
|-- research.md
|-- data-model.md
|-- quickstart.md
|-- contracts/check-tests.md
`-- tasks.md             # written by /speckit-tasks after Hari approves this plan
```

### Source Code (repository root)

```text
scripts/check-tests.py                            new: the gate
scripts/gate-route.py                             accept G5 in the gate list, usage text and messages
scripts/tests/test_check_tests.py                 new: the gate's tests
scripts/tests/test_gate_route.py                  G5 in the gate lists, literal messages and rule pointers; a mutant without the G5 step
.github/workflows/dotnet-verification.yml         one gate step, one test step
infra/scripts/phase/tests/test_workflow.py        the pinned hash of that workflow
docs/agents/factory-merge-autonomy.md             G5 row, G5 in "Gate routing", what it does not catch
docs/agents/factory-implementation.md             correct "only in tests/Parchwell.Verifier*/" (line 15)
docs/agents/merge-procedure.md                    a session does not enter the queue while a gate waits for Hari
docs/engineering/dotnet-verification.md           describe the G5 step; docs-only runs also run it
docs/engineering/dotnet.md                        point from the assertion rule to G5
docs/engineering/startup-budgets.md               new byte budget, because factory-implementation.md is a startup read
```

**Structure Decision**: One pull request. No product code, test project or package changes. Hari merges it, because its scripts, documents and workflow are on Hari-only paths.

## Complexity Tracking

No violation to justify.
