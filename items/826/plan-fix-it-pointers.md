# Plan: fix-it pointers in the gate scripts, and prose retirement in the cold review

This plan covers two pull requests of issue #826. The first makes every failure message of seven deterministic gate scripts name the rule it enforces (file and section) and the fix, with tests that pin the new messages and a test that fails when a named section disappears. The second adds a rule to the `repo-review` rubric that flags a pull request which adds or widens a deterministic check but leaves a prose copy of that rule in place.

Revision: r2. Base commit: `09b5d7165bcbb5699136f8b710ab6f6bb29bc365` (`main`). Short name: `fix-it pointers`.

## 1. Goal and authority

Authority, in creation order:

1. The body of issue #826 (author `haripraghash-bot`, `MEMBER`, `updated_at` 2026-12-10T09:02:40Z). It is a proposal and authorizes nothing by itself.
2. [Decision 7580792334](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7580792334) (2026-12-10, `haripraghash-bot`, `MEMBER`, recording Hari's chat decision; no thumbs-up line, none required under docs/agents/factory.md "Item lifecycle" step 3 because it names no `parchwell-scenarios` run). This plan is scoped to its points 6 and 7, and to the part of point 9 that orders them.

No other comment exists on the issue (catch-up and refresh of 2026-12-10, one comment). Hari applied `ready-for-agent` on 2026-12-10T09:50:07Z (event 38869844457, actor `haripraghash`); the issue body text is unchanged since the first read. No comment names an implementing tool, so the implementer is Claude Code (AGENTS.md "Implementer and reviewer"). This contract-grade plan still needs its own approval under docs/agents/factory.md "Item lifecycle" step 3 before implementation.

What the decision asks:

- Point 7: "Proposed change 2 of this issue ships as one pull request under this issue, before any prose cut. Each failure message of the gate scripts names the violated rule (file and section) and the fix, and tests pin the new messages." Proposed change 2 of the issue body names the scripts: `scripts/azure-trigger-gate.py`, `scripts/build-file-gate.py`, `scripts/check-verifier-tests.py`, `scripts/mutation-gate-inputs.py`, `scripts/codex-review-gate.py`, `scripts/gate-route.py` and `scripts/check-docs.mjs`.
- Point 6: "Proposed change 1 of this issue is enforced in the `repo-review` rubric, not written into `AGENTS.md` or `docs/agents/pull-requests.md`. A pull request that adds or widens a deterministic check and leaves the prose copy of that rule in place is flagged."
- Point 9: the pointer pull request is built at the same time as the #821 measurement pull request, in a separate session; "the rubric change of point 6 may go alongside them or with the first cut. Prose cuts follow."

Goal, stated as outcome: when a gate fails, its output alone tells an agent which rule it broke and what to do, so later prose cuts (out of scope here) can remove reminder text from always-loaded files without losing the instruction at the moment it is needed. A test keeps each named section in existence, so a later cut that deletes or renames a section a gate points at fails CI instead of leaving a dead pointer.

### One pull request or two

Two pull requests, one plan, in this order (docs/agents/factory.md "Item lifecycle" step 3 "Split by scope"):

- **PR A, `fix-it pointers`**: the seven scripts, their tests, and one test class that checks every pointer resolves. Point 7 says this is one pull request.
- **PR B, `prose retirement review`**: the `repo-review` rubric change.

Reasons for two: they are separate coherent pieces with no shared file (scripts and tests against one skill file); PR B is a Hari-only governance change to the cold reviewer and should be reviewable alone; point 9 already lets the rubric ship apart from the pointer pull request. Reason for this order: PR B's rule finds a check's owning rule through the section the check's failure message names, which PR A creates. PR B does not stack on PR A: it is built against `main` after PR A merges. If PR A stalls, PR B can still be built, because its rule has a fallback for a check whose message names no section (R-B3); that choice is the implementing session's, recorded in PR B's description.

## 2. Scope

### PR A: files allowed to change

- `scripts/azure-trigger-gate.py`, `scripts/build-file-gate.py`, `scripts/check-verifier-tests.py`, `scripts/mutation-gate-inputs.py`, `scripts/codex-review-gate.py`, `scripts/gate-route.py`
- `scripts/check-docs.mjs`, `scripts/docs-rules.mjs`
- `scripts/tests/test_azure_trigger_gate.py`, `scripts/tests/test_build_file_gate.py`, `scripts/tests/test_check_verifier_tests.py`, `scripts/tests/test_mutation_gate_inputs.py`, `scripts/tests/test_codex_review_gate.py`, `scripts/tests/test_gate_route.py`, `scripts/tests/docs-check.test.mjs`

The docs test fixture copies only `scripts/check-docs.mjs` into its temporary checkout (`scripts/tests/docs-check.test.mjs:30`). If `check-docs.mjs` imports `./docs-rules.mjs`, the fixture also copies it, with this line directly after line 30: `copyFileSync(join(root, 'scripts/docs-rules.mjs'), join(cwd, 'scripts/docs-rules.mjs'));`.

### PR B: files allowed to change

- `.agents/skills/repo-review/SKILL.md` (`.claude/skills/repo-review` is a symlink to it and is not edited).

### Paths that must not change (both pull requests)

- Everything under `.github/workflows/`. No new workflow step is needed: the cross-script pointer test lives in `scripts/tests/test_gate_route.py`, whose step `Test the gate routing` already runs in the `dotnet-verification` job on every event with no `if:` (`.github/workflows/dotnet-verification.yml:306-307`), docs-only changes included. A new step would also break the pinned step order in `scripts/tests/test_docs_skip_gate.py:286-293`.
- `AGENTS.md`, `CLAUDE.md`, every file under `docs/` (point 6 forbids writing the rule into `AGENTS.md` or `docs/agents/pull-requests.md`; prose cuts are out of scope).
- `scripts/build-file-allowlist.txt`, every other script and test, `results/`, `scenarios/`, `items/` other than this plan.
- The decision, exit status, findings, sort order and existing output lines of every gate script (invariant I1).

### Out of scope

The #821 measurement and the tool loading probe (points 1 to 5 and 8); every prose cut; the deferred items of the decision (the lowered `AGENTS.md` ceiling, which files to cut first, extractor or split); gate scripts not named in proposed change 2 (`scripts/docs-skip-gate.py`, `scripts/check-dotnet-matrix.py`, `scripts/codex-mention-guard.py`, the hooks under `.claude/hooks/`), because the decision adopts proposed change 2, which names exactly the seven scripts this plan covers; the Codex hosted review, which does not apply `repo-review` (AGENTS.md "Skills").

## 3. External contracts

### 3.1 Pointer block (PR A)

For each distinct failure code in a failing run, in order of the code's first appearance in that run's failure lines (for `codex-review-gate.py`, the order of its `FAILURE_ORDER`, which is already the order of its `failures=` list), the script prints exactly two lines:

```
<P>rule <code>: <path> "<heading>"<qualifier>
<P>fix <code>: <fix>
```

- `<P>` is the script's prefix, exactly: `azure-trigger-gate: `, `build-file-gate: `, `check-verifier-tests: `, `mutation-gate-inputs: `, `codex-review-gate: `, `gate-route: `, `check-docs: `.
- `<code>` is the code from the tables in 3.3, spelled as the script already spells it.
- `<path>` is a repository-relative path; `<heading>` is the exact text of a `## ` or `### ` heading line in that file; `<qualifier>` is empty or a space followed by the qualifier in the tables; `<fix>` is the literal fix text in the tables. Every pointer line is ASCII.
- A code appears in at most one block per run. A passing run prints no pointer line.
- Each script's pointer table is a module-level mapping from code to `(path, heading, qualifier, fix)`, named `RULE_POINTERS` in each of the six Python scripts and exported as `rulePointers` from `scripts/docs-rules.mjs`. These two names are the test boundary of R-A9 and are pinned; everything else about the tables is the implementer's.

### 3.2 Placement and streams (PR A)

| Script and case | Stream | Pointer lines go |
|---|---|---|
| `check-verifier-tests.py`, findings | stdout | after the last finding line, before `check-verifier-tests: <n> findings`, which stays last; `<n>` still counts findings only |
| `check-verifier-tests.py`, error (exit 2) | stderr | after the error line |
| `build-file-gate.py`, findings | stdout | after the last `FAIL` line, before `build-file-gate: rejected: findings <n>`, which stays last; `<n>` counts findings only |
| `build-file-gate.py`, error (exit 2) | stdout | before the `build-file-gate: error: ...` line, which stays last (its docstring, `scripts/build-file-gate.py:15-16`: "The last line says which of the outcomes happened") |
| `mutation-gate-inputs.py`, findings | stdout | after the last `FAIL` line, before `mutation-gate-inputs: rejected (<n> failures)`, which stays last; `<n>` counts `FAIL` lines only |
| `mutation-gate-inputs.py`, error (exit 2) | stderr | after the error line; stdout stays empty |
| `codex-review-gate.py`, `FAIL` | stdout | after the last `detail` line |
| `codex-review-gate.py`, `usage` | stdout | after the usage line |
| `gate-route.py`, route `FAIL` or `ROUTED-TO-HARI` | stdout | before the route line, which stays last (`scripts/gate-route.py` docstring: "exactly one route line is printed, and it is the last line") |
| `gate-route.py`, `usage` | stdout | after the usage line |
| `azure-trigger-gate.py`, findings | stderr | after the last finding line |
| `azure-trigger-gate.py`, error (exit 2), argparse errors included | stderr | after the error line |
| `check-docs.mjs`, one or more findings | stdout | after the engine finishes, before `Documentation scan completed. ...` when that line is printed |

`$GITHUB_STEP_SUMMARY` content is unchanged: `codex-review-gate.py` still writes only its first line, `gate-route.py` only its route line. Exit statuses are unchanged everywhere. `check-docs.mjs` stays advisory (exit 0 on findings).

### 3.3 Pointer tables (PR A)

Shared fix text, called OPS below: `not caused by the change; rerun the check, and if it fails again hand off to Hari under AGENTS.md GOVERNANCE "Handoffs" with this output`.

**`scripts/check-verifier-tests.py`**: every code, path `docs/agents/factory-merge-autonomy.md`, heading `Merge autonomy`, qualifier `G2`.

| Code | Fix |
|---|---|
| `deleted-test-method` | `restore the deleted test method; a renamed method counts as deleted` |
| `deleted-test-case` | `restore the removed InlineData, MemberData or ClassData case` |
| `changed-test-body` | `restore the body of the existing test; add new behaviour as a new test method` |
| `changed-test-attribute` | `restore the attributes the test has on main` |
| `changed-test-dependency` | `restore the helpers, setup members and decorators the test uses as they are on main, and add no setup member` |
| `removed-assertion` | `restore the removed or loosened assertion` |
| `added-skip` | `remove the added skip` |
| `changed-test-discovery` | `restore the class headers, directives, assembly attributes or module-level code that decide which tests run` |
| `shadowed-assert` | `remove the name that shadows Assert or an assertion method` |
| `unsupported-entry` | `make the entry a regular file of mode 100644 or 100755 whose path has no control character or backslash` |
| `unchecked-file` | `under tests/Parchwell.Verifier*/ change only .cs, .py, .csproj and packages.lock.json files, tests/Parchwell.Verifier.Tests/stryker-config.json and files under tests/Parchwell.Verifier.Tests/Mutation/` |
| `unparsable-file` | `make the file parse as C# or Python` |
| `git-failed` | OPS |
| `missing-base` | `fetch origin/main, or pass --base and --head as commits that resolve` |
| `usage` | `run as check-verifier-tests.py [--base REV] [--head REV]` |

**`scripts/build-file-gate.py`**: every code, path `docs/agents/factory-merge-autonomy.md`, heading `Merge autonomy`, qualifier `G4`.

| Code | Fix |
|---|---|
| `file-added` | `a new build file cannot pass this gate; it merges only with Hari's approval of the head commit` |
| `file-deleted` | `a deleted or renamed build file cannot pass this gate; it merges only with Hari's approval of the head commit` |
| `file-type-changed` | `restore the file mode it has on main` |
| `not-text` | `make the file a text file` |
| `not-xml` | `make the project or solution file well-formed XML` |
| `unlisted-line` | `change only lines that add or remove an exact entry of scripts/build-file-allowlist.txt; any other line needs Hari's approval of the head commit` |
| `misplaced-element` | `put each allowlisted reference on its own line as one element inside an ItemGroup, or inside a Folder or Solution element in a .slnx file` |
| `version-override` | `remove every VersionOverride attribute from the project file` |
| `lock-without-reference-change` | `change a lock file only together with the allowlisted reference change that causes it` |
| `lock-not-json` | `regenerate the lock file with dotnet restore and commit it` |
| `lock-not-regenerated` | `run dotnet restore for the change and commit exactly the lock files it writes` |
| `error` | `fix the command line, the allowlist entry or the repository state the error names, then rerun` |

**`scripts/mutation-gate-inputs.py`**: every code, path `docs/agents/factory-merge-autonomy.md`, heading `Merge autonomy`, qualifier `G3`.

| Code | Fix |
|---|---|
| `deleted_input` | `restore the deleted mutation gate input file` |
| `invalid_json` | `make the file strict JSON` |
| `config_shape` | `restore the shape that stryker-c5-config.json has on main` |
| `threshold_lowered` | `set each threshold to at least its value on main` |
| `mutate_removed` | `restore the removed mutate entry` |
| `mutate_exclusion_added` | `remove the added mutate entry that starts with !` |
| `config_setting_changed` | `restore the setting to its value on main` |
| `qualification_shape` | `make c5-runtime-qualification.json a JSON object` |
| `budget_raised` | `set budget_seconds to an integer no higher than its value on main` |
| `excluded_shape` | `make c5-fast-suite-excluded.json a JSON array of strings` |
| `excluded_entry_removed` | `restore the removed entry of c5-fast-suite-excluded.json` |
| `mutation_removed_test_added` | `do not move an existing .cs file into a path the mutation-only build removes; add a new file there instead` |
| `error` | `fix the command line, fetch the comparison commit, or repair the input the error names, then rerun` |

**`scripts/codex-review-gate.py`**: path and heading per row.

| Code | Path, heading, qualifier | Fix |
|---|---|---|
| `binding-parents` | `docs/agents/factory-implementation.md`, `Escalation`, `item 2` | OPS |
| `binding-pull-request` | same | `make sure exactly one open pull request into main has this head commit, then rerun` |
| `api-error` | same | OPS |
| `summary-missing` | same | `request a Codex review of the head with a comment that is exactly @codex review, and rerun after Codex posts its summary` |
| `summary-ambiguous` | same | OPS |
| `summary-malformed` | same | OPS |
| `comment-edited-by-other` | same | OPS |
| `code-review-not-on-head` | same | `request a Codex review of the head with a comment that is exactly @codex review, and wait until it completes on this head` |
| `security-review-not-on-head` | same | `request a Codex security review of the head with a comment that is exactly @codex security review, and wait until it completes on this head` |
| `finding-missing` | same | OPS |
| `finding-unclassified` | same | OPS |
| `blocking-finding-raised` | `docs/agents/pull-requests.md`, `Rules`, `rule 10` | `fix the finding, or answer it starting with Not valid: and the evidence; reply in its thread (a fix reply starts with Fixed in and the fixing commit), resolve the thread, and request @codex review of the new head` |
| `blocking-finding-repeated` | same | `this pull request cannot clear Codex review while the pushback reply stands; hand off to Hari as the last paragraph of rule 10 sets` |
| `fix-rounds-exceeded` | same | `this pull request cannot clear Codex review; hand off to Hari as the last paragraph of rule 10 sets` |
| `codex-reports-unresolved` | same | `this pull request cannot clear Codex review; hand off to Hari as the last paragraph of rule 10 sets` |
| `unresolved-blocking-finding` | `docs/agents/factory-implementation.md`, `Escalation`, `item 2` | `fix the security finding, resolve its thread, and push a later commit` |
| `usage` | same | `run the script only on pull_request or merge_group events with GITHUB_EVENT_PATH, GITHUB_REPOSITORY, GITHUB_SHA and GH_TOKEN set` |

The words `@codex review` and `@codex security review` appear only in log output, never in a GitHub comment, and only in the forms AGENTS.md hard safety rule 10 allows.

**`scripts/gate-route.py`**: every code, path `docs/agents/factory-merge-autonomy.md`, heading `Merge autonomy`, qualifier `Gate routing`. The code is the `reason=` value of the route line, or `usage`.

| Code | Fix |
|---|---|
| `not-approved` | `fix each failure the gate printed above, or ask Hari to approve this head commit; a later push cancels his approval` |
| `gate-failed` | `fix each failure the gate printed above` |
| `binding-parents` | OPS |
| `binding-pull-request` | OPS |
| `api-error` | OPS |
| `usage` | `run as gate-route.py --gate <G2, G3 or G4> -- <gate command> on a merge_group, pull_request, push or workflow_dispatch event` |

**`scripts/azure-trigger-gate.py`**: every code, path `AGENTS.md`, heading `Hard safety rules`, qualifier `rule 9`.

| Code | Fix |
|---|---|
| `forbidden-trigger` | `undo this pull request's change to that workflow: remove the trigger or the Azure marker it added, which the markers after "with" name; an agent never changes an existing workflow's triggers (rule 8)` |
| `unreadable` | `make the workflow plain YAML the gate can read: no duplicate keys, no << merge keys, and on, jobs, steps, environment, permissions, uses and runs-on of the types it accepts` |
| `error` | `run from the repository root, or pass --root, with PyYAML installed as the workflow step installs it` |

**`scripts/check-docs.mjs`**: every code, path `docs/engineering/documentation-checks.md`, heading `Contract`, empty qualifier. The code is the message's `ruleId`. `missing-heading-in-file` is a third rule id of the pinned `remark-validate-links` 13.1.0 (`lib/constants.js`: `fileRuleId: 'missing-file'`, `headingInFileRuleId: 'missing-heading-in-file'`, `headingRuleId: 'missing-heading'`).

| Code | Fix |
|---|---|
| `agents-size` | `cut AGENTS.md to the byte limit that scripts/docs-rules.mjs sets` |
| `duplicate-id` | `remove or renumber the second definition of that identifier` |
| `punctuation` | `replace the non-ASCII punctuation in that prose with ASCII` |
| `undefined-id` | `define the identifier in the document's sources or the blueprint, or correct the reference` |
| `missing-file` | `correct the link to a file that exists` |
| `missing-heading` | `correct the link to a heading that exists in this file` |
| `missing-heading-in-file` | `correct the link to a heading that exists in the target file` |

A message whose `ruleId` is not in the table gets no pointer block (the checker is advisory and its plugin is pinned; R-A9 keeps the table equal to the known ids).

### 3.4 Prose retirement rule (PR B)

PR B adds this rubric row to `.agents/skills/repo-review/SKILL.md` "Rubric", after the `charts/`, `infra/scripts/`, `scripts/` row:

```
| a deterministic check: a `scripts/*.py` or `scripts/*.mjs` script that a workflow runs, a .NET analyzer setting or rule, or a test under `tests/Parchwell.ArchitectureTests/` | "Prose retirement" below |
```

and this section, after "Governance read set" and before "Report":

```
## Prose retirement

Apply this section when the review scope adds or widens a deterministic check: a new check, or a change after which a check rejects an input that it accepted at the comparison revision. A change that only edits a check's messages, or narrows what it rejects, does not widen it. Basis: [#826 decision 7580792334](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7580792334) point 6.

1. Owning rule. For each such check, the owning rule is the section that its failure output names in a `rule` line, at the reviewed revision. Where its output names none, it is the section that the diff, the check's docstring or the supplied plan cites as the rule the check enforces. Read that section.
2. Search. Run `git grep -n -F -e <key> <revision> -- AGENTS.md CLAUDE.md docs/agents .agents/skills .claude .codex` at the reviewed revision, using `--cached` when the reviewed revision is the staged index, once for each key: the check's script or test path from the repository root, and each failure code that the change adds or widens, except a generic code (`error`, `usage`) that names no rule. Read each matching paragraph, and the owning rule's section.
3. Copies. A prose copy is a passage outside the owning rule's own statement that tells an agent to do or avoid what the check now rejects. A passage that only names the check or cites the owning rule, without restating what it rejects, is not a copy.
4. Finding. Report each prose copy that the reviewed revision leaves in place as one finding. Locate it on the changed line of the check that adds or widens it, because the copy may sit in an unchanged file, and give the copy's `path:line` as evidence. Severity follows "Report" below.
5. Report. List each check this section applied to, each `git grep` command with the number of lines it matched, and each copy found.
```

The severity is not set by this text: "Report" already says "Anything else that breaks a binding rule is P1", so a finding under this section is P1 (Open question Q2 covers its cost).

## 4. Requirements

### PR A

- **R-A1.** WHEN any of the seven scripts fails (a finding, an error, a usage error, or a `gate-route.py` route of `FAIL` or `ROUTED-TO-HARI`), THEN its output carries one pointer block per distinct code of that run, in the format of 3.1, with the path, heading, qualifier and fix of 3.3, at the place and on the stream of 3.2.
- **R-A2.** WHEN a run passes, THEN its output is byte-identical to the output on `main` for the same input.
- **R-A3.** WHEN a run fails, THEN every line the script printed on `main` for the same input is printed unchanged and in the same relative order, the exit status is unchanged, and `$GITHUB_STEP_SUMMARY` receives exactly what it receives on `main`.
- **R-A4.** WHEN two or more failure lines of a run share a code, THEN that code's block is printed once.
- **R-A5.** WHEN `check-docs.mjs` reports findings, THEN it prints one block per distinct known `ruleId` (3.3), in order of first appearance across the scanned files in scan order and each file's messages in report order, its exit status stays 0 for findings only, and no pointer line contains the words `warning` or `error`, the text `Use ASCII punctuation in prose`, or the text `Undefined identifier:` (each is matched by an existing test, `scripts/tests/docs-check.test.mjs` lines 97, 161, 172, 228, 280).
- **R-A6.** WHEN a script fails with a code that its `RULE_POINTERS` (or `rulePointers`) does not hold, THEN it still prints its original output and exit status (a missing entry never turns a failure into a crash or a pass). R-A9 makes this unreachable for every code the script defines.
- **R-A7.** WHEN a pointer names a path and heading, THEN that file exists at the repository root of the checkout and contains a line that is exactly `## <heading>` or `### <heading>`.
- **R-A8.** WHEN PR A merges, THEN the four docstrings that cite `docs/agents/factory-implementation.md "Merge autonomy"` (`scripts/check-verifier-tests.py:2` and `:13-14`, `scripts/gate-route.py:4-5`, `scripts/build-file-gate.py:2`, and `scripts/mutation-gate-inputs.py:57-58`) cite `docs/agents/factory-merge-autonomy.md "Merge autonomy"` instead, where the section now lives (`docs/agents/factory-implementation.md:47-49` is a one-line pointer to it).
- **R-A9.** WHEN the test suite runs on any event, docs-only changes included, THEN it fails if a pointer of any of the six Python `RULE_POINTERS` tables names a file or heading that R-A7 does not find, or if the docs checker's one target pair, held as a literal in the test, does not resolve; and it fails if a key set differs from its expected codes. The expected codes come from the script's own constant where it defines one (`FAILURE_ORDER` in `codex-review-gate.py`, the finding names in `build-file-gate.py`) and from a literal copy of the 3.3 list otherwise, so for `check-verifier-tests.py`, `mutation-gate-inputs.py`, `gate-route.py` and `azure-trigger-gate.py` a new code added later without a pointer is caught by the exact-output tests of that code, not by this test.

### PR B

- **R-B1.** WHEN the cold review's scope adds or widens a deterministic check, THEN the reviewer applies "Prose retirement" (3.4) and reports each prose copy left in place as a finding located on the check's changed line.
- **R-B2.** WHEN the scope only edits a check's messages or narrows what it rejects, THEN "Prose retirement" does not apply.
- **R-B3.** WHEN the check's output names no owning section, THEN the reviewer uses the section the diff, the check's docstring or the supplied plan cites.
- **R-B4.** WHEN PR B merges, THEN no other rubric row, step or report rule of the skill has changed.

## 5. Invariants and safety rules

- **I1.** No gate's decision changes: the same inputs give the same findings, sort order, counts and exit status as on `main`. This pull request adds lines; it removes or rewords none.
- **I2.** Each Python gate stays self-contained, standard library only, and imports no repository module: the workflow runs each with `python3 -I` (`.github/workflows/dotnet-verification.yml:179, 210, 212, 258, 260, 265`), and in isolated mode "Python does not prepend the potentially unsafe path sys._path0 to sys.path" (Python documentation, "Command line and environment", `-I`), so a shared helper module beside the scripts would not import.
- **I3.** No workflow, trigger, permission or environment changes (AGENTS.md hard safety rules 8 and 9).
- **I4.** Every path touched is a Hari-only path (`/scripts/` and `/.agents/` under `.github/CODEOWNERS`; docs/agents/factory.md "Modes of work"), so both pull requests wait for Hari's merge under AGENTS.md GOVERNANCE "Merge rule".
- **I5.** No new project, assembly reference, NuGet or npm package, or tool.
- **I6.** AGENTS.md hard safety rule 10: no GitHub comment written by any session in this work contains `@codex` except in the allowed forms; the fix texts in 3.3 are log output.

## 6. Standing fixture rule (existing tests)

Most existing tests assert exact output (for example `scripts/tests/test_check_verifier_tests.py:165-170`, `scripts/tests/test_build_file_gate.py:171-178`, `scripts/tests/test_gate_route.py:95-96`, `scripts/tests/test_mutation_gate_inputs.py:134-137`, `scripts/tests/test_azure_trigger_gate.py:51-55`). When an existing test's expected output no longer matches because of R-A1, the implementer does exactly one of:

- (a) changes the expected value to exactly the output this plan's contract produces: the original lines unchanged, plus the pointer block at the place 3.2 sets, keeping every assertion, its equality or prefix form, and the boundary the test exercises;
- (b) where a test asserts a line count (for example `assertEqual(1, len(lines))` for usage output, `scripts/tests/test_codex_review_gate.py:967-976`, `scripts/tests/test_gate_route.py:203-229`, `scripts/tests/test_azure_trigger_gate.py:188, 292`), changes the count to exactly the count the contract produces.

The rule never permits removing a case, turning an equality into a substring or prefix check, loosening an assertion or changing a check. Changing a shared helper (such as `expect()` or `assert_rejected()`) so it appends the expected pointer block is allowed when the helper still compares the whole output exactly. The PR implementation notes list each changed test or helper with the requirement that forces it. The cold review and Codex review check each listed change. Modelled on [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2.

## 7. Test map

### PR A

New tests. Each asserts exact output (`assertEqual` on the full line list of the stream) and exit status.

| Test (file) | Input | Expected | Covers |
|---|---|---|---|
| `test_pointer_block_follows_findings` (`test_check_verifier_tests.py`) | a fixture that deletes one test method and adds one skip | stdout: the two finding lines; then `check-verifier-tests: rule added-skip: docs/agents/factory-merge-autonomy.md "Merge autonomy" G2`, `check-verifier-tests: fix added-skip: remove the added skip`, the `deleted-test-method` pair, in order of first appearance after sorting; then `check-verifier-tests: 2 findings`; exit 1; stderr empty | R-A1, R-A3 |
| `test_repeated_code_has_one_block` (`test_check_verifier_tests.py`) | two deleted test methods | two finding lines, one `deleted-test-method` block, `... 2 findings` | R-A4 |
| `test_error_has_pointer` (`test_check_verifier_tests.py`) | `--base` with no value | stderr exactly `check-verifier-tests: error: usage: --base needs a value`, then the `usage` pair; stdout empty; exit 2 | R-A1 |
| `test_pointer_block_before_rejected_line` (`test_build_file_gate.py`) | the T7 fixture (`unlisted-line` and `version-override`) | the existing finding lines; the two blocks in first-appearance order; `build-file-gate: rejected: findings <n>` last | R-A1, R-A3 |
| `test_error_pointer_before_error_line` (`test_build_file_gate.py`) | the T7b invalid allowlist fixture | `build-file-gate: rule error: ...`, `build-file-gate: fix error: ...`, then `build-file-gate: error: <allowlist>:5: invalid entry` last; exit 2 | R-A1 |
| `test_pointer_block_before_rejected_summary` (`test_mutation_gate_inputs.py`) | the T2c fixture (two `threshold_lowered`) | both `FAIL` lines, one `threshold_lowered` block, `mutation-gate-inputs: rejected (2 failures)` last | R-A1, R-A4 |
| `test_error_pointer_on_stderr` (`test_mutation_gate_inputs.py`) | both `--base` and `--merge-group` | stderr: the error line, then the `error` pair; stdout empty; exit 2 | R-A1 |
| `test_pointer_block_after_details` (`test_codex_review_gate.py`) | a head with a P0 finding (existing `blocking-finding-raised` fixture) | line 1 and detail lines unchanged; then the `blocking-finding-raised` pair; summary file holds only line 1 | R-A1, R-A3 |
| `test_report_mode_fail_has_pointer` (`test_codex_review_gate.py`) | `pull_request` event with the existing `blocking-finding-raised` fixture | line 1 `codex-review-gate: REPORT FAIL ...` and detail lines unchanged, then the `blocking-finding-raised` pair; exit 0 | R-A1, R-A3 |
| `test_usage_has_pointer` (`test_codex_review_gate.py`) | unsupported event | three lines: the usage line, the `usage` pair; exit 2 | R-A1 |
| `test_pointer_precedes_route_line` (`test_gate_route.py`) | enforce mode, failing child, Hari not approved | `gate-route: rule not-approved: docs/agents/factory-merge-autonomy.md "Merge autonomy" Gate routing`, the fix line, then `gate-route: G3 FAIL pr=7 head=<H> reason=not-approved` last; summary file ends with the route line only | R-A1, R-A3 |
| `test_report_route_has_pointer` (`test_gate_route.py`) | report mode, not approved | the `not-approved` pair, then `... G3 REPORT ROUTED-TO-HARI pr=7 head=<H> reason=not-approved`; exit 0 | R-A1 |
| `test_pointer_block_after_findings` (`test_azure_trigger_gate.py`) | the T22 fixture (two forbidden events in one file) | stderr: both finding lines, then one `forbidden-trigger` block; stdout empty; exit 1 | R-A1, R-A4 |
| `test_error_has_pointer` (`test_azure_trigger_gate.py`) | the T27 fixture (no workflow directory) | stderr exactly the error line then the `error` pair; exit 2 | R-A1 |
| `pointer blocks follow findings` (`docs-check.test.mjs`) | a fixture whose text has one punctuation finding before one undefined identifier | stdout holds `check-docs: rule punctuation: docs/engineering/documentation-checks.md "Contract"` and its fix line, then the `undefined-id` pair, each once, before `Documentation scan completed.`; status 0 | R-A1, R-A5 |
| `no pointer on a clean scan` (`docs-check.test.mjs`) | an existing clean fixture | no line starting `check-docs: rule ` | R-A2 |
| `rulePointers covers the known rule ids` (`docs-check.test.mjs`) | `rulePointers` export | its keys are exactly the seven ids of 3.3 | R-A9 |
| `RulePointerTests.test_every_pointer_names_an_existing_section` (`test_gate_route.py`) | `RULE_POINTERS` of the six Python scripts, loaded with `importlib.util.spec_from_file_location`, and the literal pair `("docs/engineering/documentation-checks.md", "Contract")` for the docs checker | for each entry, the file exists under the repository root and has a line exactly `## <heading>` or `### <heading>`; a subtest per entry | R-A7, R-A9 |
| `RulePointerTests.test_every_code_has_a_pointer` (`test_gate_route.py`) | each script's own code list where it defines one (`FAILURE_ORDER` plus `usage` for `codex-review-gate.py`; the finding names plus `error` for `build-file-gate.py`) and, for the others, the literal code lists of 3.3 | each code is a key of that script's `RULE_POINTERS`, and `RULE_POINTERS` has no other key | R-A9 |
| `RulePointerTests.test_missing_section_fails` (`test_gate_route.py`) | a temporary directory holding `docs/x.md` with `## Kept`, and the pairs `("docs/x.md", "Kept")` and `("docs/x.md", "Gone")` | the resolver accepts the first and rejects the second; a missing file is rejected | R-A7 boundary |
| `RulePointerTests.test_pointer_lines_are_ascii` (`test_gate_route.py`) | every entry | every field encodes as ASCII and contains no newline | 3.1 |

Changed tests: every existing test whose expected output changes under section 6, listed in the PR implementation notes. The R-A2 boundary is held by the existing pass-path tests, which stay unchanged: `expect(..., 0)` in `test_check_verifier_tests.py`, `assert_passed` and T20 in `test_build_file_gate.py`, `assertPass` in `test_mutation_gate_inputs.py`, `test_clean_head_passes` in `test_codex_review_gate.py`, the `PASS` and `APPROVED` cases of `assertRoute` in `test_gate_route.py`, `expect_pass` in `test_azure_trigger_gate.py`.

The R-A6 fallback: one test per Python script is not required, because R-A9 makes an unknown code unreachable; the implementer covers it where a code is built from data at run time (for example a `gate-route.py` reason), and records the choice in the PR notes.

### PR B

PR B changes a skill file. No test runs a skill. Its acceptance is the cold review of PR B itself and a dry run recorded in the PR description: the implementer applies the new section by hand to the merged PR A diff (which only edits messages, so R-B2 gives "does not apply") and to one synthetic example described in the PR description (a check that newly rejects a word, with a sentence in `docs/agents/` repeating the ban), showing the finding line it produces.

## 8. Deployment assumptions

None. Both pull requests change scripts, tests and a skill file that run in the hosted `.NET verification` check, in `docs-advisory`, or in the cold-review subagent; no deployed container, image, chart or runtime is involved. No live fact is stated.

## 9. Acceptance commands

PR A (run from the repository root; each must exit 0):

```
python3 -I -m unittest discover -s scripts/tests -p test_check_verifier_tests.py -v
python3 -I -m unittest discover -s scripts/tests -p test_build_file_gate.py -v
python3 -I -m unittest discover -s scripts/tests -p test_mutation_gate_inputs.py -v
python3 -m unittest discover -s scripts/tests -p test_codex_review_gate.py -v
python3 -I -m unittest discover -s scripts/tests -p test_gate_route.py -v
python3 -I -m unittest discover -s scripts/tests -p test_docs_skip_gate.py -v
npm run test:docs
npm run check:docs
```

`test_azure_trigger_gate.py` needs PyYAML; run it in the same kind of environment the workflow builds (`.github/workflows/dotnet-verification.yml:284-297`), or rely on the hosted check and say so in the PR. `test_docs_skip_gate.py` is in the list because it pins the workflow step order that this plan relies on staying unchanged. Evidence: the hosted `.NET verification` run on the final head (docs/agents/pull-requests.md "Verification gates" step 3) and the `docs-advisory` run.

Script check for coverage: `git grep -c -F -e 'rule ' scripts/tests/` printed in the PR notes per test file, and, by script, the list of codes of 3.3 each found in at least one expected `rule <code>:` line of a test (the implementer writes the one-off command in the PR notes; it is not committed).

PR B: `npm run check:docs`, and the dry run of section 7.

## 10. Sources

- Issue #826 body and decision 7580792334 (section 1).
- Script inventories read at `09b5d7165bcbb5699136f8b710ab6f6bb29bc365` by four reader subagents (Sonnet) and spot-checked by this session at the lines cited: `scripts/check-verifier-tests.py:1325-1341`, `scripts/build-file-gate.py:384-425`, `scripts/mutation-gate-inputs.py:405-445`, `scripts/codex-review-gate.py:40-66, 618-660`, `scripts/gate-route.py:1-30, 238-266`, `scripts/azure-trigger-gate.py:260-301`, `scripts/docs-rules.mjs:60-99`, `scripts/check-docs.mjs:1-30`.
- `.github/workflows/dotnet-verification.yml:147-186, 234-330, 411-429` and `.github/workflows/docs-advisory.yml:1-23` (where each script and test runs, and which steps run on docs-only changes).
- `scripts/tests/test_docs_skip_gate.py:280-293` (pinned step order).
- `docs/agents/factory-merge-autonomy.md:5-24` (G1 to G4 and "Gate routing"); `docs/agents/factory-implementation.md:9-23, 47-49` ("Escalation" item 2; the "Merge autonomy" pointer); `docs/agents/pull-requests.md` "Rules" rule 10; `AGENTS.md` "Hard safety rules" rule 9; `docs/engineering/documentation-checks.md` "Contract".
- `.agents/skills/repo-review/SKILL.md` at the base commit (rubric, "Governance read set", "Report").
- Python documentation, "Command line and environment", option `-I`: https://docs.python.org/3/using/cmdline.html#cmdoption-I (read 2026-12-10).
- `remark-validate-links` 13.1.0 source, `lib/constants.js` and `lib/index.js`, read as text from https://unpkg.com/remark-validate-links@13.1.0/lib/constants.js (read 2026-12-10). The package version is pinned in `package.json`.

No Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour is relied on (plan rule 1 does not apply).

## 11. Plan-check questions (docs/agents/factory-planning.md step 1)

- **(a) Effort that scales with a number unknown at planning time.** The number of existing tests whose expected output changes. Counted by `grep -c` at the base commit, 2026-12-10: 79 `self.expect(` calls in `test_check_verifier_tests.py`, 26 `self.assert_rejected(` in `test_build_file_gate.py`, 19 `self.assertRejected(` in `test_mutation_gate_inputs.py`, 19 `self.expect_findings(` in `test_azure_trigger_gate.py`, 16 `self.assertRoute(` in `test_gate_route.py`, and 174 lines containing `expect(` across 177 test methods in `test_codex_review_gate.py`. Not every one fails (pass-path calls are unaffected). Most change through their shared helper. Cap: no new cap is needed, because the work is bounded by those files; if the implementer finds an existing test that section 6 cannot update without loosening it, exhaustion action: `push -wip and hand off to the next session`, naming the test.
- **(b) Stricter than the parent plan.** No item plan exists; the authority is the decision. Stricter points: R-A7 and R-A9 add a test that fails when a named section disappears. The decision asks for pointers and tests that pin messages; the resolve test is added because a pointer to a deleted section would silently defeat point 7's purpose ("before any prose cut", so cut prose stays reachable). R-A8 corrects stale docstring citations in files the pull request already changes. PR B adds a search procedure and a report list so that a reviewer can apply point 6 the same way twice. PR B's rubric row matches proposed change 1's list of deterministic gates (`scripts/*.py`, `scripts/*.mjs`, .NET analyzers, architecture tests) and adds nothing to it.
- **(c) Tests or checks that depend on code, data or behaviour not on `main` or in the pull request.** The `docs-check.test.mjs` tests depend on the `remark-validate-links` 13.1.0 rule ids, read from its source (section 10) and already exercised by existing tests that assert `missing-file` and `missing-heading`. `test_azure_trigger_gate.py` depends on PyYAML 6.0.3, which the workflow installs from a pinned wheel. Nothing else.
- **(d) Routes.** At `09b5d7165bcbb5699136f8b710ab6f6bb29bc365`:
  - Required check `.NET verification` (`dotnet-verification` job, `.github/workflows/dotnet-verification.yml:234-330`): runs the unittest steps for check-verifier-tests, mutation inputs, gate routing and docs skip gate on every event (`:298-309`), and the Codex gate tests when not docs-only (`:315-317`); this plan updates those tests, so they accept the change by its own requirements. It also runs the three routed gates on this pull request's own diff: G2 (`:265`) sees no change under `tests/Parchwell.Verifier*/`, G3 (`:251-261`) sees no mutation input change, so both pass; the aggregate step (`:273-280`) is unaffected.
  - `mutation-qualification` job (`:187-233`): its step `Reject weakened mutation gate inputs` (`:203-213`) runs G3 through `gate-route.py` on this diff; no mutation input changes, so it passes, and the updated scripts change no decision (I1).
  - PR B: `.agents/skills/repo-review/SKILL.md` is not a docs-only path (`scripts/docs-skip-gate.py:136-138` counts only the root documents and `docs/**/*.md`), so PR B runs the full `.NET verification` check; it changes no file any job reads, so every job passes as on `main`.
  - `Build-file gate` job (`:147-186`): no build file changes, so the gate prints `no build files changed`; its test step runs the updated `test_build_file_gate.py`.
  - `Check Azure workflow triggers` (`:281-297`): no workflow changes; the updated script must still pass on the unchanged workflows (R-A2) and its updated tests run in the same environment.
  - `Codex review gate` job (`:411-429`): judges Codex's review, not the diff; its `test_workflow_job_contract` (`scripts/tests/test_codex_review_gate.py:1211-1235`) pins the job's text, which this plan does not change.
  - `docs-advisory` (`.github/workflows/docs-advisory.yml:21-23`): runs `npm run test:docs` and `npm run check:docs`; advisory.
  - Workflow-contract tests that read `dotnet-verification.yml` (`scripts/tests/test_docs_skip_gate.py:251-293`, `scripts/tests/test_gate_route.py:254-409`, `scripts/tests/test_check_verifier_tests.py:625-640`, `scripts/tests/test_azure_trigger_gate.py:443-457`): unaffected, because no workflow file changes.
  - Later step the goal depends on: the prose cuts. A cut that deletes or renames a pointed-at section is a docs-only change; on such a change `Test the gate routing` still runs (`:306-307`, no `if:`), so `RulePointerTests` fails it. That is why the cross-script test sits in `test_gate_route.py` and not in the Codex or build-file test files, whose steps skip docs-only changes (`:150`, `:316`).
  - PR B: the cold-review subagent `.claude/agents/repo-reviewer.md` loads the skill from the working tree; no script parses the skill. `npm run check:docs` checks its Markdown.

## 12. Size estimate

Estimate, 2026-12-10, basis: the counts in 11(a) and one table of 6 to 17 entries per script.

- PR A: 450 to 900 changed lines in 15 files (7 scripts or modules, 1 shared module `docs-rules.mjs`, 7 test files). Most lines are the pointer tables and updated expected output.
- PR B: 15 to 25 changed lines in 1 file.

## 13. Open questions for Hari

- **Q1. What "the prose copy of that rule" means.** The plan reads it as: every passage that restates what the check rejects, except the owning rule's own statement in the section the check's message names (3.4 step 3). The alternative reading counts the owning statement too, which would leave a pointer naming a section that no longer states the rule. Recommendation: the plan's reading, because point 7 has each message name the rule's file and section, which requires that the section still states it.
- **Q2. Severity and cost of a prose-retirement finding.** Under the existing "Report" text it is P1, so the implementer must remove the copy or answer `Not valid:`. When the copy sits in a file the approved plan does not let the pull request change, removing it is a scope change, and the stop rule then makes the implementer hand off. Options: (1) P1 as written, accepting those handoffs, and planners list prose copies in scope up front; (2) P2, so the implementer may give a one-line reason and the copy waits for a prose cut. Recommendation: option 1, because point 6 exists to stop prose copies from surviving, and a P2 can be waived in one line.

## 14. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract of section 3 (a format, placement, code, path, heading, qualifier or fix text), a requirement, or the scope of section 2, or when an existing test cannot be updated under section 6 without loosening it. A fix text that the implementer finds wrong against the script's code is a contract change: it hands off with the evidence rather than rewording it.
