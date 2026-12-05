# Mutation inputs gate contract-grade plan

Revision: 3. Base commit: `main` at `7005e9aa15fa6da83caeade5ecd34364484c0f9b`. Between revision 2's base `27e8dc70825ed79bee03b54bbc0663f92d7070a0` and this one, `main` changed no file this plan changes or cites except docs/agents/factory-implementation.md, whose "Standing approval" paragraph changed; lines 75, 98 and 99 are unchanged (`git diff --quiet 27e8dc70 7005e9aa -- .github tests infra src docs/operations docs/engineering` exits 0).

This plan covers one pull request, `mutation-inputs-gate`. It adds a check to the required `.NET verification` status check that compares the verifier mutation gate's data files with `main` and fails when a change could weaken that gate, unless an exception file that Hari merges names the change. It is gate G3 of docs/agents/factory-implementation.md "Merge autonomy"; with G1 and G2 it is a precondition for admitting the mutation machinery (class A2) as agent-mergeable, which this pull request does not do.

## 1. What changed

Revision 3. Changes since revision 2 (commit `77661357fef55c2a258b38eab3c943c967626eb0`), applying [decision 7440554426](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/729#issuecomment-7440554426), which answers [handoff 7439523465](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/729#issuecomment-7439523465) on [check 7439511046](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/729#issuecomment-7439511046):
- Point 1 (check finding 1, option (ii)): a `merge_group` run compares the group commit with its first parent, the group's own base. C1 gains `--merge-group`; C3 chooses it on that event; R13 fails closed when the head is not a commit with exactly two parents; new test T14b; D-A2 is rewritten and is checked on this pull request's own merge-group run.
- Point 2: Q1 is answered; both "Kinds only G1 covers" rows of C4 ship. "Open questions for Hari" states `None`.
- Point 3: the four plan-text corrections of the handoff, with their quoted texts (section 3 line numbers, section 4 scope row and size estimate, R13).
- Point 4: section 7 states which reads a `.gitattributes` file could blind. Raw blob reads cannot be. The diff reads (R10 renames, R11 hash) now run in an attribute-free environment with `--text` (new R15), with tests T19a and T19b, and deployment assumption D-A3.

These change C1, C3, R11, R13 and the test map, so this revision gets one fresh check (decision 7440554426 point 5).

Revision 2. Changes since revision 1 (commit `5798cd8c779cd405ce0099a575e447815ff880dd`), applying [check 7439374662](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/729#issuecomment-7439374662):
- Finding 1: `infra/scripts/phase/tests/test_workflow.py` joins the scope. Its test `test_mirror_and_all_preexisting_workflows_unchanged` pins the SHA-256 of `.github/workflows/dotnet-verification.yml` (line 856) and would fail on C3. New contract C5 updates the pin and its comment; section 9 (d) names the route; acceptance command 8 runs it.
- Finding 2: R10 is narrowed to a test file moved (renamed) into a path the mutation-only build removes. A new file at such a path, which removes no kill, now passes. T10a to T10c change to match. Q1 (ii) now also names a move that git does not detect as a rename.
- Finding 3: R3 now stops R4 to R7, not R4 to R6; new test T5e.
- Notes N1 and N4: section 2 gives the label time; section 4's size estimate gives 4 lines for the exception file.

Findings 1 and 2 change the scope and a requirement, so this revision needs a new check (docs/agents/factory.md "Item lifecycle" step 1).

Revision 1 was a new plan.

## 2. Goal and authority

Goal: issue #729's acceptance. A check in the required ".NET verification" status check, with its code under `scripts/` and its step in `.github/workflows/dotnet-verification.yml`, that compares `tests/Parchwell.Verifier.Tests/Mutation/` with `main` and fails on a lowered value under `thresholds` or a removed `mutate` entry in `stryker-c5-config.json`, and on each other change that this plan shows can weaken the mutation gate, with a negative test for each; that reads files through git only and never builds or runs pull request code; that meets bar conditions 1 to 3 of docs/agents/factory-implementation.md "Merge autonomy"; and that passes a change an exception file under `scripts/` names by the hash of the change's diff, with a test for a named change and one for a change whose hash differs.

Authority, in creation order. `python3 scripts/decision-log.py --issue 729` exits 0 and lists one decision, with Hari's thumbs-up.

1. [Issue body](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/729), author `haripraghash-bot` (`MEMBER`), `updated_at` 2026-12-05T13:54:57Z. Hari applied `ready-for-agent` at 2026-12-05T13:54:01Z (issue events), before any plan existed, so the label approves no revision of this plan; implementation needs his `## Approval` naming a checked revision and its commit SHA (decision 7439088328 point 1). It says "Acceptance: as G2 (#728), for `tests/Parchwell.Verifier.Tests/Mutation/`" and "Paths: Hari-only; Hari merges." The "as G2" clause imports G2's acceptance from the [#728 body](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/728): "a check in the required ".NET verification" status check, with its code under `scripts/` and its step in `.github/workflows/dotnet-verification.yml`" and "it reads files through git only, never builds or runs pull request code". The #728 body is read as the text the #729 body refers to, not as a decision.
2. [Decision 7439088328](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/729#issuecomment-7439088328), 2026-12-05T13:51:15Z, `Confirmation: thumbs-up required`; the decision log reports Hari's thumbs-up. Point 1: "This issue is planned now, ahead of the order of the #687 tracker ... Planning only: implementation still needs Hari's `## Approval` of the checked plan and his `ready-for-agent` label".

3. [Decision 7440554426](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/729#issuecomment-7440554426), 2026-12-05T15:35:06Z, `Confirmation: thumbs-up required`; the decision log reports Hari's thumbs-up. It answers handoff 7439523465 (Hari: "yes"): point 1, option (ii) for the merge-group base; point 2, both Q1 rows accepted by name; point 3, the four plan-text corrections adopted; point 4, state whether a `.gitattributes` file can blind any read of this gate and close it if so; point 5, revision 3 gets one fresh check and then returns to Hari for approval. It adopts by link [#730 check 7439549744](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/730#issuecomment-7439549744) finding 2, read for point 4.

Parent plan: the issue was "Opened under the merge-autonomy plan of #696". That plan is `items/696/plan-merge-autonomy.md` at `7c0e96b8985c1f4aa62c7719d07c1fd6395f6e80`, approved by [approval 7436654565](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/696#issuecomment-7436654565) and merged as pull request 733. Its G3 text is now on `main` in docs/agents/factory-implementation.md line 75, which this plan follows. Approval 7436654565 point 2(a) adopted the exception route by diff hash; point 5 accepted by name the "Kinds only G1 covers" rows, including line 98 (mutation-gate code) and line 99 ("A change to a mutation input file other than those G3 checks, where G3's plan finds no weakening rule for it").

Other comments: [control action 7439136928](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/729#issuecomment-7439136928) records the session start; it carries no marker line, so it is not authority.

Candidate selection: the issue has no split and no plan comment, so `plan-pr` plans the whole issue as one pull request (docs/agents/factory.md "Item lifecycle" step 3). The check, its exception file, its tests, its workflow step and the G3 row are one coherent piece.

Implementing tool: no comment on the issue names one, so Claude Code (AGENTS.md "Implementer and reviewer"). Planning on `claude-opus-5-5`; implementation on `claude-sonnet-5-5` (CLAUDE.md "Model bindings").

Read on `main` at the base commit: docs/agents/factory.md "Outcome responsibility", "Authority reads", "Evidence pack" (mutation paragraphs), "Item lifecycle"; docs/agents/factory-implementation.md "Escalation", "Ruleset", "Merge autonomy"; docs/agents/pull-requests.md; `.github/workflows/dotnet-verification.yml` in full; `infra/scripts/lifecycle/check-offline.sh` lines 72 to 100 and 152 to 185; `tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj` lines 15 to 26; the three data files; `c5_workflow.py` lines 326 to 345, 705 to 730 and 870 to 884; `c5_runtime.py` lines 370 to 382, 568 to 612, 1929 to 1937 and 3646 to 3663; `c5_equivalence.py` lines 1 to 44. Two reader subagents (Opus) read `c5_runtime.py` and `c5_workflow.py` for the `check` path, and docs/operations/verifier-mutation.md lines 1 to 134 and 665 to 752; each claim used below was checked at its cited line.

## 3. What the mutation gate reads in `Mutation/`, and how each can weaken it

The gate is the Stryker.NET run of `verifier-c5-mutation.yml` on `main`, which must report `break_passed: true` against `thresholds.break: 60` (docs/engineering/dotnet.md line 55; docs/agents/factory.md "Evidence pack"). Before merge, the `.NET verification` step "Qualify verifier mutation runtime" runs `c5_runtime.py check` (dotnet-verification.yml lines 141 to 154).

Data files inside `tests/Parchwell.Verifier.Tests/Mutation/` that `c5_runtime.py` reads (reader report, checked):

- `stryker-c5-config.json`. Each shard run builds its Stryker configuration from `copy.deepcopy(BASE_CONFIG)` and replaces only `mutate` (`c5_workflow.py` lines 709 to 724), and aborts unless the committed file equals `BASE_CONFIG` exactly (`c5_workflow.py` line 879: `if json.loads((repository / CONFIG_PATH).read_text()) != BASE_CONFIG`). So any change to the run's configuration, made in `c5_workflow.py`, must also appear in this file. Every key can weaken the gate: `thresholds` sets the pass mark; `mutate` sets which files are mutated, and Stryker.NET reads an entry that starts with `!` as an exclusion and a `{start..end}` suffix as a span limit (Stryker.NET docs/configuration.md "mutate"); `project`, `configuration` and `target-framework` select what is built and mutated; `test-runner` and `coverage-analysis` change how tests run against each mutant; `reporters` without `json` removes the report the gate reads (`c5_workflow.py` line 341, `REPORT_PATH`); and an added setting such as `ignore-mutations`, `ignore-methods`, `since` or `test-case-filter` (same docs page) can skip mutants or tests. The existing `check` compares this file only through a hash and a measured-context rule (`c5_runtime.py` lines 1534 to 1548 and 1921 to 1923, reader report), which accepts a new measured context or an added hash pair in the head's own `c5_runtime.py`; it does not compare with `main`.
- `c5-runtime-qualification.json`. It binds each shard's timing estimate to its inputs and to `budget_seconds`; no workflow but the qualification step reads it, and it holds no mutant range, test filter, threshold or target choice (reader report: shard rows have 9 keys, `c5_runtime.py` lines 1972 to 1973; ranges live in `c5_workflow.py`). `check` already rejects a removed target, a removed shard and a changed selection, but only relative to the head's own `c5_workflow.py`, so such a weakening needs a change to that code, the accepted A2 kind at factory-implementation.md line 98, or to `stryker-c5-config.json`, which this check catches. The one key whose raise loosens a limit on its own is `budget_seconds` (`shape()` admits 1800 and 2700, `c5_runtime.py` line 1935): a raise lets slower shards qualify. The other keys hold timing evidence whose truth the check does not verify (docs/operations/verifier-mutation.md lines 99 and 105, reader report); this plan finds no rule that tells a weakening edit of them from a renewal, so they are a kind that decision 7440554426 point 2 (i) accepts by name.
- `c5-fast-suite-excluded.json`. It lists the tests the fast-suite equivalence proof (`c5_equivalence.py prove`, lines 2 to 5) treats as excluded; removing an entry narrows what that proof checks. Adding an entry beyond the reviewed set fails `test_c5_equivalence.py` (lines 387 to 391, reader report). It does not itself exclude tests from the mutation run.

Outside `Mutation/`, the same reading found what does exclude tests: in mutation-only builds the Verifier test project removes `Component/**/*.cs`, `Support/ComponentEvidenceBuilder.cs`, `Host/VerifyRunHandlerTests.cs`, `Host/VerifierHostTests.cs` and `Host/B10AbruptRejectionTests.cs` (`Parchwell.Verifier.Tests.csproj` lines 20 to 22; `c5_runtime.py` lines 375 to 381 mirror the list), and publication runs use the fast suite (docs/operations/verifier-mutation.md lines 719 and 725, reader report). Moving a test file into one of those paths takes its kills out of the gate. That file is in class A3 (`/tests/Parchwell.Verifier*/`), not A2, and no row of "Merge autonomy" names the kind. This plan covers a test file moved into such a path (R10) and the remaining moves are a kind that decision 7440554426 point 2 (ii) accepts by name.

## 4. Scope

| Path | Change |
|---|---|
| `scripts/mutation-gate-inputs.py` | new: the check (C1) |
| `scripts/mutation-gate-input-exceptions.txt` | new: the exception file, comment lines only (C2) |
| `scripts/tests/test_mutation_gate_inputs.py` | new: the tests (section 8) |
| `.github/workflows/dotnet-verification.yml` | job `dotnet-verification`: two new steps (C3) |
| `docs/agents/factory-implementation.md` | "Merge autonomy": the G3 row (line 75) and two new rows in "Kinds only G1 covers" (C4) |
| `infra/scripts/phase/tests/test_workflow.py` | `B10AbruptWorkflowTests`: the `dotnet-verification.yml` pin (line 856) and the comment above `BASE_WORKFLOWS` (line 850) (C5) |

Size estimate (2026-12-05, from the contracts below, not measured): about 714 added or changed lines in 6 files: about 270 in the script, about 430 in the tests, 5 in the workflow, 4 in the exception file, 3 rows in the document, 2 lines in `test_workflow.py`.

Paths that must not change: everything else, in particular `tests/` (the check judges it and must not change it), `src/`, `.github/workflows/` other than the two steps, `infra/` other than the two lines of C5, every other step and the triggers of `dotnet-verification.yml` (`infra/scripts/lifecycle/check-offline.sh` lines 72 to 97 pin them), `infra/`, `.github/CODEOWNERS`, the ruleset, AGENTS.md, CLAUDE.md, docs/agents/factory.md, and every row of "Merge autonomy" other than those C4 names. The closed list of agent-mergeable paths stays empty.

Coordination: issue #728 (G2) and #730 (G4) are planned in parallel and also add steps to the same job, edit neighbouring rows, and must change the same pin of C5. Whichever pull request merges second rebases onto the first and recomputes the pin from its rebased workflow file; C3's placement rule is written so either order holds.

## 5. External contracts

### C1. `scripts/mutation-gate-inputs.py`

Python 3, standard library only, executable with `python3` 3.10 or later. It reads repository content only through `git` subprocesses (`git merge-base`, `git cat-file`, `git ls-tree`, `git diff`), never the working tree, and never imports, builds or runs a file of the repository. Its module docstring states the rules R1 to R13 of section 6 in plain words; that docstring is the one place the rules are written in full, and the G3 row cites the script.

Command line:

- `python3 scripts/mutation-gate-inputs.py check --base <rev> --head <rev>`
- `python3 scripts/mutation-gate-inputs.py check --merge-group --head <rev>`
- `python3 scripts/mutation-gate-inputs.py hash --base <rev> --head <rev> --path <path>`, and the same with `--merge-group` in place of `--base <rev>`, which prints one line, the 64-character lowercase hex hash of R11 for that path, and exits 0.

Both commands run in the repository's root and compare M with H, where H is `--head` resolved to a commit. With `--base`, M is the output of `git merge-base <base> <head>`. With `--merge-group`, M is H's first parent, and H must have exactly two parents (R13). Exactly one of `--base` and `--merge-group` is given.

Constants: `CONFIG` = `tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json`; `QUALIFICATION` = `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`; `EXCLUDED` = `tests/Parchwell.Verifier.Tests/Mutation/c5-fast-suite-excluded.json`; `PROJECT` = `tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj`; `EXCEPTIONS` = `scripts/mutation-gate-input-exceptions.txt`.

Output of `check`, on standard output, one line per item, in this order: each failure not excused as `FAIL <name> <path>: <detail>`; each excused failure as `EXCUSED <name> <path>: <hash>`; then exactly one final line, `mutation-gate-inputs: pass` with exit 0, or `mutation-gate-inputs: rejected (<n> failures)` with exit 1, where `<n>` counts the FAIL lines. Failures are sorted by path, then name, then detail. An error (R13) prints one line `mutation-gate-inputs: error: <detail>` on standard error and exits 2, with no final line on standard output.

Failure names, exactly: `invalid_json`, `deleted_input`, `config_shape`, `threshold_lowered`, `mutate_removed`, `mutate_exclusion_added`, `config_setting_changed`, `qualification_shape`, `budget_raised`, `excluded_shape`, `excluded_entry_removed`, `mutation_removed_test_added`, `invalid_exception_line`.

### C2. `scripts/mutation-gate-input-exceptions.txt`

Initial content, exactly these four lines:

```
# Exceptions to scripts/mutation-gate-inputs.py, read from the head commit.
# One line per excused change: <sha256 of the change's diff> <path>
# Hash: python3 scripts/mutation-gate-inputs.py hash --base <base> --head <head> --path <path>
# Adding a line is a change under scripts/, so Hari merges it.
```

A line that is empty or starts with `#` is ignored. Every other line must match `^[0-9a-f]{64} \S+$`.

### C3. `.github/workflows/dotnet-verification.yml`, job `dotnet-verification`

Add this step after the step `Check out repository` of that job:

```yaml
      - name: Reject weakened mutation gate inputs
        if: ${{ !cancelled() }}
        env:
          PARCHWELL_EVENT: ${{ github.event_name }}
        run: |
          if [ "$PARCHWELL_EVENT" = merge_group ]; then
            python3 scripts/mutation-gate-inputs.py check --merge-group --head HEAD
          else
            python3 scripts/mutation-gate-inputs.py check --base refs/remotes/origin/main --head HEAD
          fi
```

Placement rule: every step between `Check out repository` and this step runs only `python3 scripts/...` commands, with shell control lines at most, so no file outside `scripts/` and `.github/` runs before it. On the base commit no step sits between them; a G2 step under the same rule may. Add this step after the step `Test the decision log`:

```yaml
      - name: Test the mutation gate input check
        run: python3 -m unittest discover -s scripts/tests -p test_mutation_gate_inputs.py -v
```

No other line of the file changes. The job already checks out with `fetch-depth: 0` (line 132). On `pull_request`, `push` and `workflow_dispatch` the base is the remote-tracking `main`: on `push` to `main` and on a dispatch of `main`, M equals H and the check passes. On `merge_group` the base is the group commit's first parent, so a pull request queued behind another is compared with a base that already holds the one ahead of it (check 7439511046 finding 1).

### C4. docs/agents/factory-implementation.md, "Merge autonomy"

Replace line 75 with:

```
| G3 Mutation gate inputs | Compared with `main`: in `tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json`, a lowered value under `thresholds`, a removed `mutate` entry, an added `mutate` entry that starts with `!`, and any other changed, added or removed setting; in `c5-runtime-qualification.json`, a raised `budget_seconds`; in `c5-fast-suite-excluded.json`, a removed entry; a deleted or unparsable copy of any of the three; and a `.cs` file moved to a path that the Verifier test project's mutation-only build removes; unless an exception in `scripts/mutation-gate-input-exceptions.txt` names the change. The rules are in `scripts/mutation-gate-inputs.py` | Yes: the step "Reject weakened mutation gate inputs" of the required `.NET verification` check runs it before any file outside `scripts/` runs, and `scripts/tests/test_mutation_gate_inputs.py`, run in the same check, shows each rejection | #729 |
```

Insert after line 99, in "Kinds only G1 covers":

```
| A2 | A change to `c5-runtime-qualification.json` other than a raised `budget_seconds`, including timing evidence whose truth the runtime check does not verify |
| A3 | A test moved into a path that the Verifier test project's mutation-only build removes, when git does not report the move as a rename (a moved test method, or a file moved with large edits), which takes its kills out of the mutation run |
```

The two inserted rows are risk acceptances by name, accepted in decision 7440554426 point 2.

### C5. `infra/scripts/phase/tests/test_workflow.py`, `B10AbruptWorkflowTests`

The value of `'.github/workflows/dotnet-verification.yml'` in `BASE_WORKFLOWS` (line 856) becomes the SHA-256 of the pull request's `.github/workflows/dotnet-verification.yml`, as `sha256sum` prints it. In the comment above `BASE_WORKFLOWS`, line 850's text `the merge_group trigger of issue #618.` becomes `the merge_group trigger of issue #618, and the mutation gate input check of issue #729.` No other line of the file changes. This is a fixture change of case (a) of the standing fixture rule (section 7): the test's assertion, that each listed workflow keeps its approved bytes, is unchanged, and the approved bytes now include C3.

## 6. Requirements

Let `B(path)` be the blob of `path` at M and `Hd(path)` the blob at H, each absent when the path is not in that tree. Strict JSON means: decodes as UTF-8; parses with Python's `json`; no object has a duplicate key; no `NaN`, `Infinity` or `-Infinity`. A JSON number means an `int` or `float` that is not a `bool`. Canonical JSON means `json.dumps(value, sort_keys=True, separators=(',', ':'))`.

- R1. WHEN `B(path)` is absent for `CONFIG`, `QUALIFICATION` or `EXCLUDED`, THEN no rule of R3 to R9 applies to that path.
- R2. WHEN `B(path)` exists for one of those three and `Hd(path)` is absent, THEN failure `deleted_input` with detail `absent at head`. WHEN `Hd(path)` exists and is not strict JSON, THEN failure `invalid_json` with the parser's message as detail, and no other rule applies to that path.
- R3. WHEN `Hd(CONFIG)` is not an object whose only key is `stryker-config`, or `stryker-config` is not an object, or its `thresholds` is not an object, or its `mutate` is not an array of strings, THEN failure `config_shape` with detail `top-level keys`, `stryker-config`, `thresholds` or `mutate` respectively (the first that applies), and R4 to R7 do not apply.
- R4. WHEN a key k is in M's `thresholds` and H's `thresholds` lacks k, or H's value is not a JSON number, or H's value is less than M's, THEN failure `threshold_lowered` with detail `<k> <canonical M value> -> <canonical H value or missing>`, one per key. An equal or higher number passes, whatever its type (`60` to `60.0` passes).
- R5. WHEN a string is in M's `mutate` and not in H's `mutate`, THEN failure `mutate_removed` with that string as detail, one per string. Order is ignored.
- R6. WHEN a string in H's `mutate` starts with `!` and is not in M's `mutate`, THEN failure `mutate_exclusion_added` with that string as detail, one per string. An added string without `!` passes.
- R7. WHEN a key of `stryker-config` other than `thresholds` and `mutate` is present on one side only, or its canonical JSON differs between M and H, THEN failure `config_setting_changed` with the key as detail, one per key.
- R8. WHEN `Hd(QUALIFICATION)` is not an object, THEN failure `qualification_shape` with detail `not an object`. Otherwise, WHEN H's `budget_seconds` is missing, not an `int`, a `bool`, or greater than M's, THEN failure `budget_raised` with detail `<M value> -> <canonical H value or missing>`. No other key of that file is compared.
- R9. WHEN `Hd(EXCLUDED)` is not an array of strings, THEN failure `excluded_shape` with detail `not an array of strings`. Otherwise, WHEN a string in M's array is not in H's array, THEN failure `excluded_entry_removed` with that string as detail, one per string.
- R10. The removed patterns are the union, over M and H, of the `Remove` attribute values, split on `;`, of every `Compile` element inside an `ItemGroup` whose `Condition` contains `ParchwellVerifierMutationOnly` and does not contain `ParchwellVerifierMutationFullSuite`, in `PROJECT`. A pattern matches a path relative to `tests/Parchwell.Verifier.Tests/` when `**/` matches zero or more whole directories, `*` matches any characters except `/`, and every other character matches itself. The renames are the `R` entries of `git -c diff.renames=true diff --name-status -z --find-renames=50% <M> <H> -- tests/Parchwell.Verifier.Tests/`. WHEN a rename's new path ends `.cs`, matches a removed pattern, and its old path matches none, THEN failure `mutation_removed_test_added` on the new path with detail `<first matching pattern, in attribute order> from <old path>`. A file added at a removed path that git does not report as a rename passes, because a new test removes no kill; a move with edits large enough that git does not detect the rename is the kind decision 7440554426 point 2 (ii) accepts by name.
- R11. The hash of a path is the SHA-256, as lowercase hex, of the standard output bytes of `git -c core.quotePath=true -c diff.noprefix=false -c diff.mnemonicPrefix=false -c diff.relative=false diff --no-color --no-ext-diff --no-textconv --no-renames --text --full-index --diff-algorithm=myers --unified=3 --src-prefix=a/ --dst-prefix=b/ <M> <H> -- <path>`, run in the environment of R15.
- R12. The exceptions are read from `Hd(EXCEPTIONS)`; when it is absent there are none. WHEN a line breaks C2's format, THEN failure `invalid_exception_line` on path `scripts/mutation-gate-input-exceptions.txt` with detail `line <n>` (1-based); exceptions never excuse this failure. WHEN a valid line names path p and hash h, and h equals the R11 hash of p, THEN every other failure on path p is excused and printed as `EXCUSED`. A line whose hash differs excuses nothing.
- R13. WHEN `git merge-base` fails or finds no common commit, a revision does not resolve, `--merge-group` is given and H does not have exactly two parents, both or neither of `--base` and `--merge-group` are given, any git command fails, `B(path)` exists for one of the three data files but is not strict JSON or lacks the keys R4, R8 or R9 compare (with M's compared values of the type those rules require), or no removed pattern is found in M's `PROJECT`, or none in H's `PROJECT`, THEN exit 2 with `mutation-gate-inputs: error: <detail>`. An error never passes.
- R15. Every `git diff` the script runs (R10 and R11) runs with these environment variables, so no attribute or configuration file from the repository's work tree, the user or the system changes its output: `GIT_WORK_TREE` set to a new empty temporary directory, `GIT_INDEX_FILE` set to a path inside it that does not exist, `GIT_ATTR_NOSYSTEM=1`, `GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL=/dev/null`, and `-c core.attributesFile=/dev/null` on the command line. The other git commands (`merge-base`, `cat-file`, `ls-tree`, `rev-parse`, `rev-list`) read raw objects and run unchanged.
- R14. The step of C3 fails the `dotnet-verification` job whenever the script exits other than 0. The job is the required `.NET verification` check (docs/agents/factory-implementation.md "Ruleset").

## 7. Invariants and safety rules

- Git only: the script never opens a repository path through the file system, never imports or runs a repository file, and needs no network. T16 checks that a dirty working tree does not change the result.
- Independence (bar condition 2): the script, its exception file and its tests are under `scripts/`, and its step under `.github/`; both are class H2, so a pull request that changes them is Hari's merge. The step runs before any step that runs a file outside those paths (C3), so a pull request in an admitted class cannot change the script or the exceptions on disk before it runs. `infra/scripts/` is unprotected and runs later in the job ("Install pinned offline tools"), which is why the placement matters.
- Fail closed: every error exits 2, which fails the step.
- Attributes cannot blind the check (decision 7440554426 point 4). A `.gitattributes` file changes only what `git diff` prints: `-diff` or `binary` turns a hunk into `Binary files differ` or a binary patch, `textconv` rewrites the text, and `diff=<driver>` changes hunk headers (Git's `gitattributes` documentation, "Generating diff text", at v2.43.0, the runner's and this session's `git --version`). R2 to R9 and R12 read raw blobs with `git cat-file blob`, which applies no attribute, so a lowered threshold is seen whatever the attributes say (T19a). R10's rename list and R11's hash do run `git diff`; R15 runs them with no work-tree, user or system attributes or configuration, and `--text`, so a committed `.gitattributes` neither hides a rename nor changes a hash (T19a, T19b). The Git documentation states that `--text` makes Git "Treat all files as text"; that this overrides an unset `diff` attribute is inferred from that wording, and T19b shows it.
- No trigger, permission or other step of any workflow changes (AGENTS.md hard safety rules 8 and 9). The check reaches no Azure resource.
- The check does not change `tests/`, `results/`, expected outcomes or verdicts.
- Standing fixture rule (plan rule 2). The check gates pull requests, so on the base commit it rejects no existing test or fixture; with M equal to H on `main` it passes. If an existing test's fixture is nonetheless rejected by the new check, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; or (b), where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what this plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The pull request implementation notes list each change with the check that forces it; the cold review and Codex review check each listed change. Modelled on [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2.

## 8. Test map

Tests T1 to T17, T14b, T19a and T19b are in `scripts/tests/test_mutation_gate_inputs.py`, Python `unittest`, standard library only. Each test builds a temporary git repository, commits the base fixture on branch `main`, branches `head` from it, commits the change, and runs `python3 <repo>/scripts/mutation-gate-inputs.py check --base main --head head` with the temporary repository as working directory, unless the test says otherwise. Each asserts the exit code and the exact standard output lines listed (the order of section 5 C1).

Base fixture:

- `CONFIG`: `{"stryker-config": {"project": "Parchwell.Verifier.csproj", "thresholds": {"high": 80, "low": 60, "break": 60}, "mutate": ["A.cs", "B.cs", "!X.cs{1..5}"], "coverage-analysis": "off"}}`
- `QUALIFICATION`: `{"schema_version": 2, "budget_seconds": 1800, "targets": {"A.cs": {}}}`
- `EXCLUDED`: `["T.One", "T.Two"]`
- `PROJECT`: `<Project><ItemGroup Condition="'$(ParchwellVerifierMutationOnly)' == 'true'"><Compile Remove="Component/**/*.cs;Host/VerifierHostTests.cs" /></ItemGroup><ItemGroup Condition="'$(ParchwellVerifierMutationOnly)' == 'true' and '$(ParchwellVerifierMutationFullSuite)' == 'true'"><Compile Include="Component/MutationExcluded/**/*.cs" /></ItemGroup></Project>`
- `tests/Parchwell.Verifier.Tests/Judge/JudgeTests.cs` and `tests/Parchwell.Verifier.Tests/Component/Existing.cs`, each `class C {}`.
- `EXCEPTIONS`: the four lines of C2.

Every JSON fixture is written as `json.dumps(value, indent=2) + "\n"`. Below, `P` is `tests/Parchwell.Verifier.Tests/Mutation/` and pass means exit 0 with the single line `mutation-gate-inputs: pass`.

| Test | Requirement | Change at head | Expected |
|---|---|---|---|
| T1 | all | none (head equals main) | pass |
| T2a | R4 | `break` 60 to 59 | exit 1; `FAIL threshold_lowered Pstryker-c5-config.json: break 60 -> 59`; `mutation-gate-inputs: rejected (1 failures)` |
| T2b | R4 boundary | `break` 60 to 60.0; then, separately, 60 to 61 | pass, both |
| T2c | R4 | `high` 80 to 79; `low` 60 to 59 (one commit) | exit 1; `FAIL threshold_lowered Pstryker-c5-config.json: high 80 -> 79`, `FAIL threshold_lowered Pstryker-c5-config.json: low 60 -> 59`; `rejected (2 failures)` |
| T2d | R4 | `break` removed; then, separately, `break` `"60"`; then `break` `true` | exit 1 each; details `break 60 -> missing`, `break 60 -> "60"`, `break 60 -> true` |
| T2e | R4 | `thresholds` gains `"extra": 1`, others unchanged | pass |
| T3a | R5 | `mutate` without `"B.cs"` | exit 1; `FAIL mutate_removed Pstryker-c5-config.json: B.cs` |
| T3b | R5, R6 | `mutate` adds `"C.cs"`; then, separately, `mutate` reordered | pass, both |
| T3c | R5 | `"B.cs"` replaced by `"B.cs{1..10}"` | exit 1; only `FAIL mutate_removed Pstryker-c5-config.json: B.cs` |
| T4a | R6 | `mutate` adds `"!A.cs{1..5}"` | exit 1; `FAIL mutate_exclusion_added Pstryker-c5-config.json: !A.cs{1..5}` |
| T4b | R6 boundary | `"!X.cs{1..5}"` kept, `"C.cs"` added | pass |
| T5a | R7 | `coverage-analysis` `"off"` to `"perTest"` | exit 1; `FAIL config_setting_changed Pstryker-c5-config.json: coverage-analysis` |
| T5b | R7 | adds `"since": true`; then, separately, removes `project` | exit 1; details `since`, `project` |
| T5c | R3 | adds top-level key `"other": {}` | exit 1; exactly two lines: `FAIL config_shape Pstryker-c5-config.json: top-level keys` and `mutation-gate-inputs: rejected (1 failures)` |
| T5d | R3 | `mutate` is `"A.cs"` (a string) | exit 1; `FAIL config_shape Pstryker-c5-config.json: mutate` |
| T5e | R3 | `stryker-config` is `[]` | exit 1; exactly two lines: `FAIL config_shape Pstryker-c5-config.json: stryker-config` and `mutation-gate-inputs: rejected (1 failures)` |
| T6a | R8 | `budget_seconds` 1800 to 2700 | exit 1; `FAIL budget_raised Pc5-runtime-qualification.json: 1800 -> 2700` |
| T6b | R8 boundary | `budget_seconds` 1800 to 1800 with `targets` changed to `{}`; then, separately, to 900 | pass, both |
| T6c | R8 | `budget_seconds` removed; then `true`; then the file is `[]` | exit 1; details `1800 -> missing`, `1800 -> true`; for `[]`, `FAIL qualification_shape Pc5-runtime-qualification.json: not an object` |
| T7a | R9 | `["T.One"]` | exit 1; `FAIL excluded_entry_removed Pc5-fast-suite-excluded.json: T.Two` |
| T7b | R9 | `["T.One", "T.Three", "T.Two"]` | pass |
| T7c | R9 | `{"T.One": 1}` | exit 1; `FAIL excluded_shape Pc5-fast-suite-excluded.json: not an array of strings` |
| T8 | R2 | `CONFIG` deleted; then, separately, renamed to `Pstryker.json` | exit 1; `FAIL deleted_input Pstryker-c5-config.json: absent at head` |
| T9 | R2 | `CONFIG` text with the key `mutate` twice; then, separately, `break` written as `NaN` | exit 1; one line starting `FAIL invalid_json Pstryker-c5-config.json: ` each |
| T10a | R10 | `git mv` of `Judge/JudgeTests.cs` to `Component/MovedTests.cs`, content unchanged | exit 1; `FAIL mutation_removed_test_added tests/Parchwell.Verifier.Tests/Component/MovedTests.cs: Component/**/*.cs from tests/Parchwell.Verifier.Tests/Judge/JudgeTests.cs` |
| T10b | R10 | `git mv` of `Judge/JudgeTests.cs` to `Host/VerifierHostTests.cs`; then, separately, to `Component/MutationExcluded/JudgeTests.cs` | exit 1 each; details `Host/VerifierHostTests.cs from tests/Parchwell.Verifier.Tests/Judge/JudgeTests.cs` and `Component/**/*.cs from tests/Parchwell.Verifier.Tests/Judge/JudgeTests.cs` |
| T10c | R10 boundary | adds `Component/NewTests.cs`; then, separately, edits `Component/Existing.cs`; then `git mv` of `Component/Existing.cs` to `Component/Sub/Existing.cs`; then `git mv` of `Judge/JudgeTests.cs` to `Judge2/JudgeTests.cs`; then `git mv` of `Judge/JudgeTests.cs` to `Component/notes.txt` | pass, each |
| T11a | R11, R12 | T2a's change plus an exception line `<h> Pstryker-c5-config.json`, where `<h>` is the output of the `hash` command for that path | exit 0; `EXCUSED threshold_lowered Pstryker-c5-config.json: <h>`; `mutation-gate-inputs: pass` |
| T11b | R12 | as T11a, with the last hex digit of `<h>` changed | exit 1; the FAIL line of T2a |
| T11c | R11 | none: the test computes R11's command itself with `subprocess` and `hashlib` | equals the `hash` command's output for T2a's change |
| T12 | R12 | exceptions file gains the line `xyz Pstryker-c5-config.json` | exit 1; `FAIL invalid_exception_line scripts/mutation-gate-input-exceptions.txt: line 5` |
| T13a | R13 | `--base refs/remotes/origin/missing` | exit 2; standard error starts `mutation-gate-inputs: error: `; no final line on standard output |
| T13b | R13 | `PROJECT` without the mutation-only `ItemGroup`, at both M and H | exit 2, as T13a |
| T13c | R13 | M's `CONFIG` is not strict JSON | exit 2, as T13a |
| T14b | R13, C1 `--merge-group` | head `G` is a merge commit with first parent `main2` and second parent `head`, where `main2` is `main` plus a commit that raises `break` to 70 and `head` sets `break` to 60 from `main`'s 60; run `check --merge-group --head G` | exit 1; `FAIL threshold_lowered Pstryker-c5-config.json: break 70 -> 60`. Then `check --merge-group --head head` (one parent) exits 2, as T13a |
| T14 | merge base | after `head` forks, `main` gains a commit that sets `break` to 50; head unchanged | pass (M is the fork point) |
| T19a | R15, attributes | head adds `tests/Parchwell.Verifier.Tests/.gitattributes` with the line `* -diff binary`, lowers `break` to 59 and `git mv`s `Judge/JudgeTests.cs` to `Component/MovedTests.cs`; run with the working tree checked out at head | exit 1; the FAIL line of T2a and the FAIL line of T10a, `rejected (2 failures)` |
| T19b | R11, R15 | T2a's change plus a head `.gitattributes` at the repository root with `*.json -diff`; `hash` for `CONFIG` run once with the working tree at `main` and once at head | the two outputs are equal, and the R11 diff text run under R15 contains the lines `-      "break": 60` and `+      "break": 59` and no line starting `Binary files` |
| T15 | C1 order | T2a's and T3a's changes together | exit 1; the two FAIL lines, `mutate_removed` before `threshold_lowered`; `rejected (2 failures)` |
| T16 | git only | T2a's change; the working tree checked out at `main` and `CONFIG` overwritten on disk with `{}` before the run | as T2a |
| T17 | C3 | none: reads the real `.github/workflows/dotnet-verification.yml` from the repository the test file is in | in job `dotnet-verification`, a step named `Reject weakened mutation gate inputs` whose `env`, `if` and `run` lines equal C3's text; every step between `Check out repository` and it has no `uses` and every command line of its `run` that is not `if`, `else`, `fi` or `then` starts `python3 scripts/`; a step named `Test the mutation gate input check` with the `run` line of C3 |

T18 is the existing test `test_mirror_and_all_preexisting_workflows_unchanged` in `infra/scripts/phase/tests/test_workflow.py`, not a new one: with C5 applied it passes on the pull request's workflow file (acceptance command 8), and without C5 it fails, which is finding 1 of check 7439374662.

T17 parses the workflow as text (indentation and `- name:` lines), since PyYAML is not in the standard library.

## 9. Plan-check questions

(a) Effort that scales with a runtime number: none. The check's work grows with the number of mutate entries, exception lines and added files, all bounded by one pull request; it has no cap because it runs once per event with no retries.

(b) Stricter than the parent plan: the parent's G3 row names only the threshold and mutate rules plus "each other change ... that the item's plan shows can weaken the mutation gate". This plan adds R6, R7, R8 and R9 under that clause (section 3 gives the reason for each), R2's deletion and parse rules so a weakening cannot hide behind an unreadable file, and R10, which looks outside `Mutation/` at a kind section 3 found that no row names. R10 is the only rule beyond the folder the row names; C4 rewrites the row to state it. R10 rejects only a moved test file, not a new one, so it blocks no change that keeps every kill. Dropping R10 narrows scope.

(c) Dependencies on code, data or behaviour not on `main` and not in the pull request: (1) `refs/remotes/origin/main` exists in the job's checkout for `pull_request` events: deployment assumption D-A1. (2) In a `merge_group` run, the group commit is a two-parent merge commit whose first parent is the group's base: D-A2. (2b) Git's ownership check accepts the checkout with no global configuration: D-A3. (3) Stryker.NET 5.0.0, pinned in `.config/dotnet-tools.json`, reads `!` and spans as the docs describe: section 3 cites the current docs, not 5.0.0's; R6 rejects an added `!` entry whatever its meaning, so the check does not depend on it. No test depends on the sibling G2 or G4 work.

(d) Routes, at the base commit:
- Required check `.NET verification`, job `dotnet-verification`, step "Qualify verifier mutation runtime" (dotnet-verification.yml lines 141 to 154). For a `pull_request` it passes `--base`; `c5_runtime.py` lines 3648 to 3659 return `not_applicable` when the input maps, the runner and the qualification file are unchanged. The input maps hold only `src`, `tests`, `scenarios`, `.config`, root props, `global.json`, two C5 workflows and one `docs/operations` file (`c5_runtime.py` lines 568 to 581; a script over the committed `shared_inputs` lists no `scripts/` path and only the two C5 workflows under `.github/`). This pull request changes none of them. For `merge_group` and `push` the step runs the full validation of an unchanged qualification, as it does for every pull request today.
- The same job's other steps (`check-dotnet-matrix.py`, the two existing `scripts/tests` runs): unchanged inputs.
- The new step itself on this pull request: M to H changes none of the three data files, `PROJECT`, or any `.cs` file, so R2 to R10 find nothing and the result is pass (T1 models it). The exceptions file at H is C2's, which is valid.
- Required check `Lifecycle verification`, step "Verify lifecycle with stub commands", runs `infra/scripts/tests/test_*.py`, which loads `infra/scripts/phase/tests/test_workflow.py` through `test_phase_bridge.py`. Its `test_mirror_and_all_preexisting_workflows_unchanged` (lines 987 to 990) asserts the SHA-256 pinned at line 856, equal on `main` to `sha256sum .github/workflows/dotnet-verification.yml` (`da7298d7...`). C3 changes that file, so the route rejects the change unless C5 updates the pin; C5 does, and T18 and acceptance command 8 show it.
- Required check `Lifecycle verification`, `infra/scripts/lifecycle/check-offline.sh`: line 89 pins the triggers of `dotnet-verification.yml`, which C3 leaves unchanged; lines 174 to 184 run `actionlint` on it, and C3's steps use only `name`, `if` and `run` with a valid expression; line 162 runs `shellcheck` only on `scripts/*.sh`, and the new files are `.py` and `.txt`.
- `docs-advisory.yml` and `npm run check:docs`: advisory; the implementer disposes of warnings under docs/agents/pull-requests.md rule 8.
- The later A2 admission pull request (#696 plan, D3): needs condition 3 shown on `main`; T2a, T3a and the other negative tests run in the required check on every `main` push after merge, which the G3 row cites.

## 10. Deployment assumptions

- D-A1. In the `dotnet-verification` job, `actions/checkout` with `fetch-depth: 0` fetches every branch, so `refs/remotes/origin/main` exists. Source: the actions/checkout v6 README, "Number of commits to fetch. 0 indicates all history for all branches and tags." The workflow pins v7.0.1 (line 128); [check 7439511046](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/729#issuecomment-7439511046) note N1 read the actions/checkout source at that pinned commit and found it fetches `+refs/heads/*:refs/remotes/origin/*` whenever the fetch depth is 0, also when `ref:` is a SHA. Evidence will be taken on a fresh runner, idle, by this pull request's own `pull_request` run and its `merge_group` run. Offline test: T13a shows a missing base ref exits 2, so if the assumption fails the check fails closed and blocks the merge; it cannot pass a weakening. No decision is needed for this risk.
- D-A2. In a `merge_group` run, the checked-out commit (`GITHUB_SHA`, "SHA of the merge group", GitHub Docs "Events that trigger workflows") is a merge commit whose first parent is the group's base: the `main` tip plus every group ahead of it in the queue. That it is a two-parent merge commit is inferred from the queue's merge method, merge commit (docs/agents/factory-implementation.md "Ruleset"), and the first-parent order from Git's merge convention; neither is stated by GitHub for the group commit. If it is wrong, R13 exits 2 on every merge-group run, so nothing merges and nothing weakened passes: it fails closed. Evidence: this pull request's own merge-group run, on a fresh runner, idle, before it merges; acceptance command 6 requires that run to print `mutation-gate-inputs: pass`, and a failure there stops the implementer (section 13). Offline tests: T14b.
- D-A3. R15's `GIT_CONFIG_GLOBAL=/dev/null` also drops any `safe.directory` entry, so Git's ownership check must accept the checkout without one; on GitHub-hosted runners the workspace and the job run as the same user, which is inferred, not read. If it fails, the step exits 2 on this pull request's own runs before merge (fail closed), and the implementer stops (section 13). Evidence: the same runs as D-A2, fresh runner, idle.

## 11. Acceptance commands

Run from the repository root on the pull request branch.

1. `python3 -m unittest discover -s scripts/tests -p test_mutation_gate_inputs.py -v` exits 0 and runs every test of section 8.
2. `python3 scripts/mutation-gate-inputs.py check --base origin/main --head HEAD` exits 0 with the single line `mutation-gate-inputs: pass`.
3. `git diff --name-only origin/main...HEAD` lists exactly the six paths of section 4.
4. `git diff origin/main...HEAD -- .github/workflows/dotnet-verification.yml` shows only the added lines of C3.
5. `bash infra/scripts/lifecycle/check-offline.sh` passes where its tools are installed; otherwise the pull request's `Lifecycle verification` run is the evidence.
6. The pull request's `.NET verification` run shows the step "Reject weakened mutation gate inputs" printing `mutation-gate-inputs: pass`, and the step "Test the mutation gate input check" passing; the merge-group run shows the same through `--merge-group` (D-A1, D-A2, D-A3).
7. `grep -c '^#' scripts/mutation-gate-input-exceptions.txt` prints 4 and the file has 4 lines.
8. `python3 -m unittest discover -s infra/scripts/tests -p test_phase_bridge.py` exits 0, and `git diff origin/main...HEAD -- infra/` shows only the two lines of C5.

## 12. Sources

- Issue #729 body and decision 7439088328; issue #728 body (the "as G2" text).
- `items/696/plan-merge-autonomy.md` at `7c0e96b8985c1f4aa62c7719d07c1fd6395f6e80`, approval 7436654565 points 2(a) and 5.
- On `main` at the base commit: the files and lines named in section 2 "Read on `main`".
- Stryker.NET configuration docs, `mutate`, `thresholds`, `ignore-mutations`, `ignore-methods`, `test-case-filter`: https://github.com/stryker-mutator/stryker-net/blob/master/docs/configuration.md, read 2026-12-05 through the Context7 documentation tool; Context7 had no 5.0.0 index, so the current docs were read.
- actions/checkout README: https://github.com/actions/checkout/blob/v6/README.md, `fetch-depth`, read 2026-12-05 through a web-fetch subagent.
- GitHub Docs, "Events that trigger workflows", `merge_group` (`GITHUB_SHA`: "SHA of the merge group") and `pull_request`: https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows, read 2026-12-05 through a web-fetch subagent. The webhook payload page does not describe `merge_group.base_sha`, so the plan does not use it.

## 13. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract (C1 to C5), a requirement (R1 to R15), a test-map value, or the scope, including when an existing route rejects this pull request, a sibling gate's merged step breaks C3's placement rule, or D-A1, D-A2 or D-A3 fails on the pull request's own runs.

## 14. Open questions for Hari

None.

Answered: Q1 of revisions 1 and 2. [Decision 7440554426](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/729#issuecomment-7440554426) point 2, confirmed by Hari's thumbs-up, accepts both rows of C4 by name for "Kinds only G1 covers": (i) A2, a change to `c5-runtime-qualification.json` other than a raised `budget_seconds`, including timing evidence the runtime check cannot verify; (ii) A3, a test moved into a path the mutation-only build removes when git does not report it as a rename. Both rows ship as C4 gives them.
