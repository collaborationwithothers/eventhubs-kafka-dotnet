# Issue 1135: workflow-admission contract-grade plan

This plan defines the remaining work of issue #1135 as an ordered two-pull-request set (`PR 3a: workflow-scope-gate` and `PR 3b: workflow-admission`) under `docs/agents/factory.md` ("Item lifecycle" step 3, "Split by scope"). `PR 3a` aligns Gate G6 (`scripts/plan-scope-gate.py`) and Gate G7 (`scripts/workflow-gate.py`) on `main` to recognize class `A5` non-gate `.github/workflows/*.yml` files and the `verifier-c5-*.yml`/`*.yaml` reserved glob while holding `A5` in `scripts/factory-queue.py`. Once `PR 3a` lands on `main`, `PR 3b` admits class `A5` to the closed list of agent-mergeable paths under `docs/agents/factory-merge-autonomy.md`, updates `.github/CODEOWNERS`, `scripts/factory-queue.py` (`REVIEWERS` and `A5` admission), governance docs, overview diagrams, and startup read budgets, and prepares Hari's post-merge `main-protection` ruleset update.

Base commit on `main`: `4f9043704189f38f8c5a62424e4b5c1442755370`
Revision: r4

### Changes since r3

- Applied Hari's Decision `8308898567` (`2027-01-02T14:19:43Z`, answering handoff `8305103684` and Plan Check #2 `8305088056`):
  1. Extended `PR 3a` (`E2`, `Enforced checks`, `R4b`, `R4c`, `T4b`, `T4c`, `Question (d)`, `Question (e)`) to enforce least-privilege `permissions:` (`disallowed-permissions`) and forbid job-level `container:` and `services:` on every job (`disallowed-container`) in `scripts/workflow-gate.py`, with matching `RULE_POINTERS` entries and unit tests in `scripts/tests/test_workflow_gate.py`.
  2. Added Azure job `environment:` name selection (`parchwell-scenarios` vs `parchwell-sweeper`) as the fifth `A5` row under "Kinds only G1 covers" in `E6` item 1 (accepted by name in Decision `8308898567` point 4) and updated Gate G7's "What it rejects" description in `E6` item 1 to include the new `permissions:` and `container:`/`services:` checks.
  3. Folded `P2-1` (updating `docs/agents/factory-merge-autonomy.md` lines 53 and 63) into `E6` item 1 and `P2-2` (adding the `outside class A1` qualifier) into `R1`.
  4. Moved Deployment Assumption `D1` to accepted by name (linking Decision `8308898567` point 2), recorded `#1132` go-ahead and ordered-split approval (Decision `8308898567` points 3 and 4), and set `Open questions for Hari` to `None`.
  5. Addressed Plan Check #2's non-blocking plan findings by removing internal helper name pins (`A5_WORKFLOW_BASENAME_RE`, `is_reserved_workflow`) and invented new test method names in `T2` to `T7`.

## 1. Goal and authority

### Authorities in creation order

1. Issue #1135 body (`https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1135`, updated `2027-01-01T10:12:09Z`, author `haripraghash-bot`, `id: 303996504`, `User`, `MEMBER`, trusted).
2. `ready-for-agent` label event `41296506569` (`2026-12-30T21:22:21Z`, actor `haripraghash`).
3. Tool assignment comment `8235067382` (`https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1135#issuecomment-8235067382`, `2026-12-30T21:22:30Z`, author `haripraghash`, body `Tool: Antigravity`).
4. Approval `8235877267` (`2026-12-30T21:56:24Z`, author `haripraghash-bot`): approved PR 1 (`scenario-registry`, later merged as PR #1140 on `2026-12-31T08:20:00Z`) and confirmed the three-PR split (`PR 1: scenario-registry`, `PR 2: workflow-gate`, `PR 3: workflow-admission`).
5. Decisions `8236487608`, `8245684988`, `8245889615`, `8246526721`, `8246936368`, `8246944583`, `8248052668` (`2026-12-30` to `2026-12-31`): PR 1 scope and cold-review authorizations (completed and merged in PR #1140).
6. Decisions `8251229448`, `8253556508`, Approval `8254940414`, Decisions `8259136046`, `8259368867`, `8263023294`, Approval `8276846838` (`2026-12-31` to `2027-01-01`): PR 2 (`workflow-gate`) plan revisions, cold-review authorizations, and approval of `r6` (`60a0eb30fb7f568976eccc1e9a24633767ecbdaa`).
7. Decision `8277306188` (`2027-01-01T08:48:20Z`, author `haripraghash-bot`) and Decision `8277315861` (`2027-01-01T08:48:57Z`, author `haripraghash-bot`): amended issue #1135 Acceptance criteria 3 and 4 so Gate G7 relies on the scheduled `sweeper.yml` workflow as the teardown backstop instead of statically proving every job's cleanup steps and stop-job `if:` expressions (`E10` / `missing-teardown-guard`), keeping the human-reserved workflow blocklist, manual-dispatch-only trigger check, SHA-pinned action allowlist, step-0 `refs/heads/main` check, and pre-Azure dispatch-budget check.
8. Decision `8278670251` (`2027-01-01T10:12:09Z`, author `haripraghash-bot`): authorized adding the `actions/checkout` binding check (`with.ref == "${{ github.sha }}"`, `with.persist-credentials == false`, and no `with.repository`) in Azure-reaching jobs under `missing-main-ref-guard`. PR 2 (`workflow-gate`, PR #1170) merged to `main` at `9d2a150fb08dd8e465bb08fe92474e7de7cfab6e` on `2027-01-01T12:31:46Z`.
9. Decision `8308898567` (`https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1135#issuecomment-8308898567`, `2027-01-02T14:19:43Z`, author `haripraghash-bot`, recording Hari's chat decision): authorized Option 1A (gating least-privilege `permissions:` and forbidding job-level `container:` and `services:` in `PR 3a`, adding `environment:` name selection to `A5` "Kinds only G1 covers", folding `P2-1` and `P2-2` into `r4`, and running independent Plan Check #3), Option 2A (named acceptance of Deployment Assumption `D1`), Option 3A (proceeding while `#1132` remains open), and Option 4A (named acceptance of all five `A5` "Kinds only G1 covers" rows and approval of the ordered `PR 3a` -> `PR 3b` split).

### Binding Outcome (quoted verbatim from issue #1135)

> Scenario identifiers, execution phases, rehearsal membership, and infrastructure feature flags are defined in one single source of truth so onboarding or updating a standard scenario, rehearsal, or smoke run requires zero workflow file edits and zero synchronized list edits across tests and schemas. When a scenario genuinely needs a new or modified non-gate manual-dispatch workflow, agents can merge that workflow autonomously once an enforced, independent merge-queue workflow gate deterministically verifies its trigger, pinned actions, pre-Azure dispatch-budget guard, and unconditional teardown structure, while all CI gate workflows and scheduled cleanup workflows remain strictly human-approved.

### Binding Acceptance criteria (quoted verbatim from issue #1135)

> - [ ] Adding or updating a standard scenario's harness, smoke run, or rehearsal reads from one declarative scenario registry validated offline in CI, requiring no edits to workflow definitions or duplicated scenario-identifier lists across chart tests.
> - [ ] Branch protection keeps all CI verification gate workflows, mutation and offline-image gate workflows, merge-enqueue workflows, and scheduled cleanup workflows protected by human-only reviewer teams excluding agent bot accounts, while permitting agent merges on non-gate manual-dispatch workflows that pass the automated workflow gate.
> - [ ] An enforced, independent merge-group workflow gate rejects (and routes to Hari's head-commit approval) any change to a non-gate workflow unless its only trigger is manual dispatch, every external action reference is SHA-pinned to an approved allowlist, and every Azure-reaching job enforces `main`-only ref checking, depends on the pre-login dispatch-budget check, and preserves unconditional ephemeral teardown.
> - [ ] Recorded tests demonstrate the workflow gate rejecting `push`, `schedule`, `pull_request`, `pull_request_target`, and `merge_group` triggers, unpinned actions, missing dispatch-budget dependencies, and removed teardown guards on non-gate workflows.
> - [ ] No pull request can modify any workflow or script that judges its own merge eligibility without Hari's approval.

Note on amendments: Decisions `8277306188` and `8277315861` amended Acceptance criteria 3 and 4 to rely on scheduled `.github/workflows/sweeper.yml` as the teardown backstop instead of static teardown proof in Gate G7. Decision `8278670251` added `actions/checkout` ref/credential/repository binding in Azure-reaching jobs. PR 1 (#1140) delivered Acceptance criterion 1. PR 2 (#1170) delivered Gate G7 for Acceptance criteria 3 and 4. This plan (`PR 3a` and `PR 3b`) completes Acceptance criteria 2 and 5 and aligns Gate G6, Gate G7, `scripts/factory-queue.py`, `.github/CODEOWNERS`, and governance docs for class `A5` admission.

### Why PR 3 splits into ordered PR 3a and PR 3b

`docs/agents/factory-merge-autonomy.md` ("Merge autonomy", line 87) requires that a class joins the closed list of agent-mergeable paths "by one pull request, opened only after every gate it needs meets the bar on `main`. That pull request names, for each gate, the commit on `main` and the test or run that shows condition 3." On `main` at `4f9043704189f38f8c5a62424e4b5c1442755370`:
1. `scripts/plan-scope-gate.py` (Gate G6) still classifies every path under `.github/workflows/` as `H2` (line 227) and lists only `A1` to `A4` in `ADMITTED_CLASSES` (line 137), so G6 skips non-gate workflow pull requests instead of enforcing plan scope, `ready-for-agent`, approval, cross-vendor trailers, and Codex reviews on them.
2. `scripts/workflow-gate.py` (Gate G7) checks exact names in `RESERVED_WORKFLOWS` (line 1241) without matching the `verifier-c5-*.yml` glob required for `repo-owners-gates` to stay within GitHub's 15-pattern team limit (14 patterns).

Splitting into `PR 3a` (`workflow-scope-gate`) and `PR 3b` (`workflow-admission`) guarantees that G1, G6 (for `A1` to `A5`), and G7 (including `verifier-c5-*.yml`/`*.yaml` parity) all meet all three bars on `main` before `PR 3b` opens, with zero unsafe window between merges.

## 2. Scope

### Pull request 3a: `workflow-scope-gate` (must merge to `main` before PR 3b opens)

Protected paths (`H2`, closed set):
1. `scripts/plan-scope-gate.py`
2. `scripts/workflow-gate.py`
3. `scripts/factory-queue.py`
4. `scripts/tests/test_plan_scope_gate.py`
5. `scripts/tests/test_workflow_gate.py`
6. `scripts/tests/test_factory_queue.py`

Planned non-protected paths: none.

### Pull request 3b: `workflow-admission` (opened only after PR 3a merges to `main` and `.NET verification` passes on PR 3a's merge commit)

Protected paths (`H2`, closed set):
1. `.github/CODEOWNERS`
2. `AGENTS.md`
3. `.agents/skills/control-session/SKILL.md`
4. `.agents/skills/implement-plan/SKILL.md`
5. `docs/adr/ADR-018.md`
6. `docs/agents/factory.md`
7. `docs/agents/factory-control.md`
8. `docs/agents/factory-implementation.md`
9. `docs/agents/factory-merge-autonomy.md`
10. `docs/agents/factory-planning.md`
11. `docs/agents/merge-procedure.md`
12. `docs/engineering/startup-budgets.md`
13. `scripts/factory-queue.py`
14. `scripts/tests/test_factory_queue.py`

Planned non-protected paths:
15. `docs/operations/factory-overview/generate-diagrams.py`
16. `docs/operations/factory-overview/03-guardrails.svg`
17. `docs/operations/factory-overview/receipt.md`

### Paths that must not change

- `.github/workflows/` (no workflow file is edited or added by PR 3a or PR 3b; `.github/workflows/dotnet-verification.yml` already runs G6, G7, `test_plan_scope_gate.py`, `test_workflow_gate.py`, `test_factory_queue.py`, and `startup-bytes.py`).
- `scripts/gate-route.py`, `scripts/workflow-action-allowlist.txt`, `scripts/azure-trigger-gate.py`, `scripts/codex-review-gate.py`, `scripts/docs-skip-gate.py`, `scripts/docs-rules.mjs`, `scripts/startup-bytes.py`.
- `src/`, `tests/`, `charts/`, `infra/`, `scenarios/`, `results/`, `docs/blueprint.md`, `docs/agents/history.md`, `docs/operations/factory-overview/01-system-today.svg`, `docs/operations/factory-overview/02-lifecycle-today.svg`, `docs/operations/factory-overview/04-state-and-context.svg`, `docs/operations/factory-overview/05-azure-run.svg`, `docs/operations/factory-overview/06-target-state.svg`.
- `scripts/factory-baseline.py` (historical measurement tool; not part of merge enforcement).

### Size estimate (labelled estimate under AGENTS.md hard safety rule 11)

- **PR 3a (`workflow-scope-gate`):** Estimate (basis: diff scope against `4f9043704189f38f8c5a62424e4b5c1442755370`, 2027-01-02): 6 files, approximately +260 / -25 lines (about 95 production lines across 3 scripts and 165 test lines across 3 test files).
- **PR 3b (`workflow-admission`):** Estimate (basis: comparison with PR #1149 `admit-gated-classes` + `factory-queue.py` `REVIEWERS` update, startup docs sync, and diagram regeneration, 2027-01-02): 17 files, approximately +165 / -90 lines (plus regenerated `03-guardrails.svg` text lines).

## 3. External contracts

### E1. Gate G6 class `A5` path classification (`scripts/plan-scope-gate.py`, PR 3a)

1. `ADMITTED_CLASSES = frozenset(("A1", "A2", "A3", "A4", "A5"))`.
2. `H2_RESERVED_WORKFLOWS` is a `frozenset` equal to `RESERVED_WORKFLOWS` in `scripts/workflow-gate.py`:
   - `"b10-offline-image.yml"`
   - `"cleanup-wip-branches.yml"`
   - `"docs-advisory.yml"`
   - `"dotnet-verification.yml"`
   - `"factory-queue.yml"`
   - `"sweeper.yml"`
   - `"verifier-c5-mutation-scoped.yml"`
   - `"verifier-c5-mutation.yml"`
   - `"verifier-c5-sizing.yml"`
   - `"wait-timer-test.yml"`
3. `H2_RESERVED_WORKFLOW_GLOBS = ("verifier-c5-*.yml", "verifier-c5-*.yaml")`.
4. Top-level non-gate workflow basename contract: exact case-sensitive match against `^[A-Za-z0-9][A-Za-z0-9._-]*\.yml$` (matching all 30 workflows on `main` and matching the case-sensitive `!/.github/workflows/*.yml` negation in `repo-owners`).
5. Reserved workflow predicate: a basename is reserved when its lowercase form is in `H2_RESERVED_WORKFLOWS` or matches any glob in `H2_RESERVED_WORKFLOW_GLOBS` (`fnmatch.fnmatchcase`).
6. First-match precedence in `classify_path(path)`:
   - `H1`: unchanged (`results/`, `docs/traces/`, `docs/research/`, basename `expected.yaml`, `README.md`).
   - Top-level non-gate workflow match: `len(parts) == 3`, `parts[0] == ".github"`, `parts[1] == "workflows"`, basename matches `^[A-Za-z0-9][A-Za-z0-9._-]*\.yml$`, and basename does not satisfy the reserved workflow predicate above.
   - `H2`: unchanged exact paths (`H2_EXACT`), prefixes (`H2_PREFIXES`), build-prop basenames (`H2_BUILD_PROP_BASENAMES`), AND root dot-directories (`len(parts) >= 2 and parts[0].startswith(".") and parts[0] not in (".", "..")`) except paths matching the top-level non-gate workflow rule above.
     - Therefore: every reserved workflow (including case variants such as `SWEEPER.yml`), every `verifier-c5-*.yml` or `verifier-c5-*.yaml` (case-insensitive), every `.yaml` or uppercase `.YML` file under `.github/workflows/`, every invalid basename (such as `.yml`, `-bad.yml`, `$FOO.yml`), every nested path (such as `.github/workflows/sub/a.yml`), every non-workflow file under `.github/` (such as `.github/CODEOWNERS`, `.github/packages.lock.json`), and every other root dot-directory (`.agents/`, `.claude/`, `.codex/`, `.config/`) stays `H2`.
   - `H3`, `H4`, `H-unmatched`, `A1`, `A2`, `A3`, `A4`: unchanged.
   - `A5`: if the path matches the top-level non-gate workflow rule above (and did not match `A1`), return `"A5"`.
   - Otherwise return `"unprotected"`.
7. `FAILURE_NAMES` and `RULE_POINTERS` in `scripts/plan-scope-gate.py` do not change (no new failure codes; existing `test_gate_route.py` `RulePointerTests` remains valid).
8. `non_reserved` in `scripts/plan-scope-gate.py` (line 857) automatically treats `A5` as non-reserved because `"A5"` is not in `RESERVED_CLASSES` and does not start with `"scenarios/"`.

### E2. Gate G7 reserved workflow globs, least-privilege permissions, and container/services bans (`scripts/workflow-gate.py`, PR 3a)

1. `RESERVED_WORKFLOWS` keeps all 10 exact lowercase names unchanged.
2. Add `RESERVED_WORKFLOW_GLOBS = ("verifier-c5-*.yml", "verifier-c5-*.yaml")`. Top-level workflow reservation checks whether `basename.lower()` is in `RESERVED_WORKFLOWS` or matches any glob in `RESERVED_WORKFLOW_GLOBS` (`fnmatch.fnmatchcase`), emitting `reserved-workflow` and exiting `1` on add, modify, or delete.
3. Add two failure codes to `FAILURE_NAMES` and `RULE_POINTERS` (both pointing to `docs/agents/factory-merge-autonomy.md`, `"Merge autonomy"`, `"G7"` with actionable fix guidance):
   - `"disallowed-permissions"`:
     - Workflow-level `permissions:` MUST be explicitly present and MUST be a YAML mapping (never omitted, never a string such as `write-all` or `read-all`). Every value in the workflow-level `permissions:` mapping MUST be a string whose stripped lowercase value is `"read"` or `"none"` (an empty mapping `{}` is valid because it grants zero scopes; `id-token: write` is forbidden at workflow level).
     - On every job that defines `permissions:`, the value MUST be a YAML mapping (never a string such as `write-all` or `read-all`). Every value in a job-level `permissions:` mapping MUST be a string whose stripped lowercase value is `"read"` or `"none"`, EXCEPT that key `"id-token"` (case-insensitive) with stripped lowercase value `"write"` is allowed on Azure-reaching jobs (which are already required to pass `authorize` and `refs/heads/main`). Any non-string permission value (boolean, integer, null, list, mapping) emits `disallowed-permissions`.
     - Runs alongside existing trigger, action, dispatch-budget, and main-ref-guard checks without short-circuiting them, so existing negative tests asserting `missing-dispatch-budget` or `missing-main-ref-guard` continue emitting those codes.
   - `"disallowed-container"`:
     - Any job (Azure-reaching, `authorize`, `qualify`, or non-Azure) that defines key `"container"` or key `"services"` (regardless of value, including `null` or empty mapping) emits `disallowed-container` and exits `1`.
     - Runs alongside existing `authorize` and Azure-reaching checks without removing their existing `missing-dispatch-budget` or `missing-main-ref-guard` diagnostics.
4. All 20 existing non-gate workflows on `main` (`4f9043704189f38f8c5a62424e4b5c1442755370`) pass `E2` unchanged (verified: all 20 define explicit workflow-level `permissions: {contents: read}`, only `id-token: write` on Azure-reaching jobs, and zero `container:` or `services:` keys).

### E3. Temporary fail-closed `A5` hold in `scripts/factory-queue.py` (PR 3a only)

1. In `paths_allowed()`, treat class `"A5"` as held alongside `"H*"` classes so `paths_allowed()` continues returning `(False, False)` for any PR touching `A5` until PR 3b updates `REVIEWERS` and Hari updates live `main-protection`.
2. `REVIEWERS` does NOT change in PR 3a; it stays equal to the live `11 + 6` ruleset on `main`.

### E4. Two-team required-reviewer patterns and `.github/CODEOWNERS` (PR 3b)

1. **`repo-owners` (`id: 20044389`, 12 patterns in exact order, <= 15 GitHub cap, human-only team containing only `haripraghash`):**
   ```text
   /docs/
   !/docs/operations/
   !/docs/networking/
   /.*/
   !/.github/workflows/*.yml
   /*.md
   !/CONTEXT.md
   /skills-lock.json
   /scripts/
   Directory.Build.props
   Directory.Build.targets
   Directory.Packages.props
   ```
2. **`repo-owners-gates` (`id: 21369301`, 14 patterns in exact order, <= 15 GitHub cap, human-only team containing only `haripraghash`):**
   ```text
   /results/
   expected.yaml
   /infra/persistent/
   /infra/ephemeral/identity*.tf
   /infra/ephemeral/network*.tf
   /src/Parchwell.Verifier*/
   /.github/workflows/b10-offline-image.yml
   /.github/workflows/cleanup-wip-branches.yml
   /.github/workflows/docs-advisory.yml
   /.github/workflows/dotnet-verification.yml
   /.github/workflows/factory-queue.yml
   /.github/workflows/sweeper.yml
   /.github/workflows/verifier-c5-*.yml
   /.github/workflows/wait-timer-test.yml
   ```
3. **`.github/CODEOWNERS` (exact union of both teams, with un-owned `/.github/workflows/*.yml` after `/.*/ @haripraghash` and the 8 reserved workflow patterns after `/.github/workflows/*.yml` so last-match wins in CODEOWNERS):**
   ```text
   # Review requests only. The merge gate is the required reviewers rule in the
   # main-protection ruleset (docs/agents/factory-implementation.md, "Ruleset"),
   # split across repo-owners and repo-owners-gates. Keep this file equal to the
   # union of both teams' patterns. A path listed with no owner has no owner.

   /docs/                                          @haripraghash
   /docs/operations/
   /docs/networking/
   /.*/                                            @haripraghash
   /.github/workflows/*.yml
   /*.md                                           @haripraghash
   /CONTEXT.md
   /skills-lock.json                               @haripraghash
   /scripts/                                       @haripraghash
   Directory.Build.props                           @haripraghash
   Directory.Build.targets                         @haripraghash
   Directory.Packages.props                        @haripraghash
   /results/                                       @haripraghash
   expected.yaml                                   @haripraghash
   /infra/persistent/                              @haripraghash
   /infra/ephemeral/identity*.tf                   @haripraghash
   /infra/ephemeral/network*.tf                    @haripraghash
   /src/Parchwell.Verifier*/                       @haripraghash
   /.github/workflows/b10-offline-image.yml        @haripraghash
   /.github/workflows/cleanup-wip-branches.yml     @haripraghash
   /.github/workflows/docs-advisory.yml            @haripraghash
   /.github/workflows/dotnet-verification.yml      @haripraghash
   /.github/workflows/factory-queue.yml            @haripraghash
   /.github/workflows/sweeper.yml                  @haripraghash
   /.github/workflows/verifier-c5-*.yml            @haripraghash
   /.github/workflows/wait-timer-test.yml          @haripraghash
   ```

### E5. `scripts/factory-queue.py` admission activation (PR 3b)

1. In `paths_allowed()`, lift the temporary `A5` hold from `E3` so only `"H*"` classes return `(False, False)` and `A5` becomes an admitted class (`admitted = True`), requiring cross-vendor Claude or Antigravity commit trailers, `FACTORY_QUEUE_ADMITTED == "true"`, and `G7 REPORT PASS` (already checked by `REPORTS` and `reports_clear()`).
2. Update `REVIEWERS` to the exact 12-pattern list for `20044389` and 14-pattern list for `21369301` in `E4` above. Until Hari updates the live `main-protection` ruleset to match, `rules_match(api)` returns `False` and fails closed.

### E6. Class `A5` governance, "Kinds only G1 covers", control-session check-ignore, and overview updates (PR 3b)

1. **`docs/agents/factory-merge-autonomy.md`:**
   - Gate `G1`, `G4`, and `G6` rows (condition-2 wording): replace stale `/.*/` citations for `.github/workflows/dotnet-verification.yml` with `/.github/workflows/dotnet-verification.yml` (protected by `repo-owners-gates`, class `H2`) alongside `/scripts/` (protected by `repo-owners`, class `H2`).
   - Gate `G6` row: update `A1 to A4` to `A1 to A5` and cite both `921a852bcabc43a3ccff4009a57412e11592bfa3` (issue #1133) and PR 3a's merged `main` commit SHA.
   - Gate `G7` row: add `verifier-c5-*.yml` and `verifier-c5-*.yaml` (case-insensitive) to "What it rejects" alongside the 10 named human-reserved workflows, plus omitted or non-mapping `permissions:`, any permission value other than `read` or `none` (except job-level `id-token: write` on an Azure-reaching job), and any job-level `container:` or `services:` block; change "Meets the bar now" from `Implemented in ...` to `Yes.`, citing PR #1170 (`9d2a150fb08dd8e465bb08fe92474e7de7cfab6e`, `.NET verification` push run `53138834826`) and PR 3a's merged `main` commit SHA, noting `.github/workflows/dotnet-verification.yml` stays protected by `repo-owners-gates` and `/scripts/` by `repo-owners` (condition 2).
   - "What G5 does not catch" penultimate bullet (line 53): replace `scripts/ and .github/ need Hari's review through the ruleset.` with `scripts/ and human-reserved workflows under .github/workflows/ (including dotnet-verification.yml) need Hari's review through the ruleset.`
   - Class `H2` row (line 63): replace bare `/.*/` with `/.*/`, `!/.github/workflows/*.yml`, `/.github/workflows/b10-offline-image.yml`, `/.github/workflows/cleanup-wip-branches.yml`, `/.github/workflows/docs-advisory.yml`, `/.github/workflows/dotnet-verification.yml`, `/.github/workflows/factory-queue.yml`, `/.github/workflows/sweeper.yml`, `/.github/workflows/verifier-c5-*.yml`, `/.github/workflows/wait-timer-test.yml`, and replace `hard safety rule 8 keeps workflows with Hari;` with `hard safety rule 8 keeps human-reserved workflows, non-.yml files, and nested paths under .github/workflows/ with Hari (non-gate .github/workflows/*.yml workflows moved to class A5 under issue #1135);` so `H2` pattern matching in `docs/agents/factory-control.md` item 5 excludes non-gate `*.yml` workflows while keeping all 10 human-reserved workflows, `verifier-c5-*.yml`, non-`.yml` files, nested paths, and all other root dot-folders in `H2`.
   - New class row `A5`: `| A5 Non-gate workflows | /.github/workflows/*.yml | Admitted under issue #1135 (agent-mergeable once the live ruleset matches docs/agents/factory-implementation.md "Ruleset"; H2 first-match precedence keeps human-reserved workflows, verifier-c5-*.yml, non-.yml files, and nested paths under .github/workflows/ with Hari). Gated by G1, G6, and G7 |` (with backticks around patterns matching rows A1 to A4).
   - "Kinds only G1 covers" table: add five `A5` rows accepted by name in Decision `8308898567` point 4:
     1. `A5` | Teardown or cleanup steps inside an Azure-reaching non-gate workflow (including missing or weakened `if: always()` cleanup or `stop-cluster` ordering); Gate G7 relies on the scheduled `sweeper.yml` workflow as the teardown backstop ([decision 8277306188](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1135#issuecomment-8277306188))
     2. `A5` | Shell script logic after the step-0 `refs/heads/main` guard, non-Azure job steps, `workflow_dispatch` input definitions, concurrency group names, timeout values, and repository script arguments inside a non-gate workflow
     3. `A5` | Inputs (`with:`) to allowlisted actions other than `actions/checkout` in Azure-reaching jobs and other than the strict `authorize` step bindings
     4. `A5` | Deletion of a non-gate workflow file under `.github/workflows/*.yml`
     5. `A5` | Target GitHub `environment:` name selection on an Azure-reaching job (such as selecting `parchwell-sweeper` instead of `parchwell-scenarios`, since `stop-cluster` jobs legitimately use `parchwell-sweeper`)
   - Admission paragraph (line 87): record class `A5` admission under issue #1135 with `G1` (`a01793ee6d0b6e70fd9d4ce65631a4dd4fb98490`), `G6` (`921a852bcabc43a3ccff4009a57412e11592bfa3` and PR 3a's `main` commit SHA), and `G7` (`9d2a150fb08dd8e465bb08fe92474e7de7cfab6e` and PR 3a's `main` commit SHA), using `repo-owners` (12 patterns) and `repo-owners-gates` (14 patterns), active once a live read of `main-protection` and both teams confirms the new settings; update Control-session plan approval and Standing Approval sentence from `A1 to A4` to `A1 to A5` (noting plans that authorize a new Azure workflow run remain reserved under `docs/agents/factory-control.md` item 4).
2. **`AGENTS.md` (GOVERNANCE Hard safety rule 8, line 50):**
   - Update the opening two sentences concisely (avoiding repeating the 8 reserved workflow filenames in `AGENTS.md`) to state: human-reserved workflows, non-`.yml` files, and nested paths under `.github/workflows/` stay Hari-only (`docs/agents/factory-implementation.md` "Ruleset"); non-gate `workflow_dispatch`-only `.github/workflows/*.yml` workflows (class `A5`) are agent-mergeable under gates G1, G6, and G7 once the live ruleset matches (`docs/agents/factory-merge-autonomy.md` "Merge autonomy").
   - Preserve verbatim every trigger, `factory-queue.yml`, `dotnet-verification.yml`, `docs-advisory.yml`, `main`-only dispatch, and `parchwell-scenarios` rule in rule 8. Do not move any rule text out of `AGENTS.md`.
3. **`docs/agents/factory-implementation.md`:**
   - Line 15 ("Deterministic rules"): update `A1 to A4` to `A1 to A5` and add `, and rejects unsafe or reserved workflow changes under .github/workflows/ (G7 there)`.
   - Line 33 ("Ruleset" row "Required reviewers"): update `repo-owners` to the exact 12 patterns of `E4`, `repo-owners-gates` to the exact 14 patterns of `E4`, update `17 Hari-only patterns` to `26 patterns (12 and 14, each within the 15-pattern limit)`, replace stale `effective once follow-up issue #1145 lands on main` with `active since issues #1133 and #1145` for `A1` to `A4`, add `A5` (`/.github/workflows/*.yml` outside human-reserved workflows, issue #1135, gated by `G1`, `G6`, and `G7`, effective once a live read of `main-protection` and both teams confirms the new settings) to the closed list, and update the `/.*/` sentence to state that `/.*/` covers every root dot-folder (`.github`, `.agents`, `.claude`, `.codex`, `.config`) except top-level `.github/workflows/*.yml`, while `repo-owners-gates` keeps the human-reserved workflows protected.
4. **`docs/agents/factory.md`:**
   - Lines 44 to 47 ("Modes of work"): update the admitted row to `classes A1 to A5`, adding non-gate `/.github/workflows/*.yml` gated by `G1`, `G6`, and `G7` (issues #1133 and #1135); clarify the Hari-only row dot-folders entry as `dot folders (human-reserved workflows, CODEOWNERS, tool pins, skills, agent definitions)`; update line 47 to `classes A1 to A5` (`A1 to A4` active since #1133/#1145; `A5` active once a live read of `main-protection` and both teams matches).
   - Line 70 (`Hari's reserved boundary` clause `(e)`): update `A1` to `A4` to `A1` to `A5`.
   - Line 129 (`Item lifecycle` step 3, `Approval and execution`): update Gate G6 Route A's bot-authored `## Approval` `+1` reaction rule from `admitted classes A1 to A4` to `admitted classes A1 to A5`.
5. **`docs/agents/factory-control.md` ("Plan approval", lines 20 and 35) and `.agents/skills/control-session/SKILL.md` (line 24):**
   - Update `rows A1 to A4` / `classes A1 to A4` to `rows A1 to A5` / `classes A1 to A5`.
   - In `docs/agents/factory-control.md` line 35, update the `git check-ignore` note to require `git -c core.ignorecase=false check-ignore --no-index -v`, expand `/docs/` -> `/docs/*`, and expand `/.*/` followed by `!/.github/workflows/*.yml` to `/.*/`, `!/.github/`, `/.github/*`, `!/.github/workflows/`, `/.github/workflows/**`, `!/.github/workflows/*.yml` (in both `H1 to H4` and `repo-owners`, using `/**` rather than `/*` so nested paths such as `.github/workflows/sub.yml/a.yml` remain matched), and explicitly state that a `!`-prefixed pattern line from `-v` (matching exit `1` from `git -c core.ignorecase=false check-ignore --no-index -q`) means the path is unmatched rather than reserved.
6. **`docs/agents/merge-procedure.md` ("Merge rule", lines 10 to 11):**
   - Update `classes A1 to A4` to `classes A1 to A5` (`A1 to A4` active since #1133 and #1145; `A5` active once a live read of `main-protection` and both human-only teams matches that row) and add `and passes gate G7 for class A5` alongside `passes gate G6`.
7. **`docs/adr/ADR-018.md` ("Consequences", line 24):**
   - Update `classes A1 to A4, admitted under issue #1133` to `classes A1 to A5, admitted under issues #1133 and #1135` and cite `gates G6 and G7`.
8. **`docs/operations/factory-overview/generate-diagrams.py`, `03-guardrails.svg`, and `receipt.md`:**
   - In `generate-diagrams.py` `d03()`: line 208 `"Hari-only paths; runs from outside"` -> `"Gate workflows Hari-only; runs from outside"`, line 222 `"governance, skills, workflows, builds"` -> `"governance, skills, gate workflows, builds"`. Run `python3 docs/operations/factory-overview/generate-diagrams.py` twice and confirm only `03-guardrails.svg` changes and the second run is a no-op.
   - In `receipt.md`: update row 90 to `classes A1 to A5` (citing issues #1133 and #1135) and append an `#1135, workflow-admission` bullet to `## Amendments` noting the two updated labels in `generate-diagrams.py` and regenerated `03-guardrails.svg`.
9. **`docs/agents/factory-planning.md` (line 23) and `.agents/skills/implement-plan/SKILL.md` (line 19):**
   - Update `A1` to `A4` -> `A1` to `A5` in `docs/agents/factory-planning.md` ("Contract-grade plans and plan-check subagents", `Scope` definition and Gate G6 changed-file notice) and `.agents/skills/implement-plan/SKILL.md` (step 2 stop-rule Gate G6 notice).
10. **`docs/engineering/startup-budgets.md`:**
    - Update every affected cell budget (covering all 7 modified startup files: `AGENTS.md`, `docs/agents/factory.md`, `docs/agents/factory-planning.md`, `docs/agents/factory-implementation.md`, `docs/agents/factory-control.md`, `.agents/skills/control-session/SKILL.md`, and `.agents/skills/implement-plan/SKILL.md`) to the exact byte count reported by `python3 -I scripts/startup-bytes.py measure --rev HEAD` so `python3 -I scripts/startup-bytes.py check --rev HEAD` prints `startup-bytes: PASS 15 cells` and exits `0`.

## 4. Enforced checks

### `scripts/plan-scope-gate.py` (Gate G6, PR 3a)

1. `A5` admission check: every top-level `.github/workflows/<basename>` outside class `A1` matching `^[A-Za-z0-9][A-Za-z0-9._-]*\.yml$` and not matching the reserved workflow predicate classifies as `"A5"`, triggering all existing Gate G6 checks (path hygiene, merge-group binding, plan link, `ready-for-agent` authorization, current plan + `reading-list`, recognized approval, in-plan file scope, cross-vendor Claude/Antigravity trailers with no Codex trailer, and Codex code + security reviews on `merge_group`).
2. `H2` workflow reservation check: every workflow in `H2_RESERVED_WORKFLOWS` (case-insensitive), every `verifier-c5-*.yml` or `verifier-c5-*.yaml` (case-insensitive), every `.yaml` or uppercase `.YML` file under `.github/workflows/`, every basename failing `^[A-Za-z0-9][A-Za-z0-9._-]*\.yml$`, and every nested path under `.github/workflows/` classifies as `"H2"` (blocking Route B/C non-reserved plan approval when present in a plan's `reading-list` and blocking `factory-queue.py` auto-queueing).

### `scripts/workflow-gate.py` (Gate G7, PR 3a)

1. Reserved workflow glob check: every changed or deleted `.github/workflows/<basename>` whose lowercase basename is in `RESERVED_WORKFLOWS` or matches `verifier-c5-*.yml` or `verifier-c5-*.yaml` emits `reserved-workflow` and exits `1`.
2. Least-privilege `permissions:` check (`disallowed-permissions`): every changed non-gate workflow must declare an explicit workflow-level `permissions:` mapping with only `read` or `none` string values (empty `{}` allowed; no `write`, no `write-all`/`read-all`, no omission), and every job-level `permissions:` must be a mapping with only `read` or `none` string values except `id-token: write` on Azure-reaching jobs.
3. Container and services ban (`disallowed-container`): no job in a changed non-gate workflow may define `container:` or `services:`.

### `scripts/factory-queue.py` (PR 3a and PR 3b)

1. PR 3a temporary hold: any PR touching a path classified as `"A5"` returns `(False, False)` from `paths_allowed()` until PR 3b admits `A5`.
2. PR 3b live ruleset verification: `rules_match(api)` rejects any live `rules/branches/main` payload whose required-reviewer team `file_patterns` do not equal the exact 12-pattern `20044389` list and 14-pattern `21369301` list in `E4`.
3. PR 3b `A5` queue eligibility: a PR touching only `A5` (or `A1` to `A5` + unprotected) paths requires `FACTORY_QUEUE_ADMITTED == "true"`, cross-vendor Claude or Antigravity trailers on all non-merge commits not authored by Hari, and `G7 REPORT PASS` (plus `G2`, `G3`, `G5`, `G6` `REPORT PASS`); any `H*` path, Codex trailer, `FACTORY_QUEUE_ADMITTED != "true"`, or `G7 REPORT ROUTED-TO-HARI` holds the PR.

## 5. Requirements

### Pull request 3a (`workflow-scope-gate`)

- **R1:** WHEN `scripts/plan-scope-gate.py` `classify_path(path)` receives a top-level `.github/workflows/<basename>` outside class `A1` whose basename matches `^[A-Za-z0-9][A-Za-z0-9._-]*\.yml$` and is not reserved by `H2_RESERVED_WORKFLOWS` or `H2_RESERVED_WORKFLOW_GLOBS`, THEN it returns `"A5"`, and `plan-scope-gate.py check` enforces all Gate G6 checks on that pull request instead of skipping with `no admitted gated paths changed`.
- **R2:** WHEN `scripts/plan-scope-gate.py` `classify_path(path)` receives any of the 10 reserved workflows in `H2_RESERVED_WORKFLOWS` (case-insensitive), any `verifier-c5-*.yml` or `verifier-c5-*.yaml` (case-insensitive), any `.yaml` or uppercase `.YML` file under `.github/workflows/`, any invalid basename (`.yml`, `-bad.yml`, `$FOO.yml`), any nested path under `.github/workflows/` (such as `.github/workflows/sub/a.yml`), or any non-workflow dot-folder path (`.github/CODEOWNERS`, `.agents/skills/x/SKILL.md`), THEN it returns `"H2"` (or `"H1"` for `.github/workflows/expected.yaml`, matching first-match precedence).
- **R3:** WHEN a plan's `reading-list` contains only `A5` (and/or `A1` to `A4` and unprotected) paths and `Open questions for Hari` is `None`, THEN Gate G6 Route B (control-session approval) and Route C (Standing Approval) treat `non_reserved` as `True`; WHEN the plan's `reading-list` contains any reserved workflow (`H2`), THEN Route B and Route C reject it with `plan-not-approved`.
- **R4:** WHEN `scripts/workflow-gate.py check` receives an added, modified, or deleted `.github/workflows/verifier-c5-*.yml` or `.github/workflows/verifier-c5-*.yaml` (case-insensitive), THEN it emits `workflow-gate: reserved-workflow: <path>: ` and exits `1`.
- **R4b:** WHEN `scripts/workflow-gate.py check` receives a changed non-gate workflow that omits workflow-level `permissions:`, uses a string `permissions:` (`write-all` or `read-all`) at workflow or job level, grants any workflow-level `write` scope (including workflow-level `id-token: write`), grants any job-level permission other than `read` or `none` (except `id-token: write` on an Azure-reaching job), or uses a non-string permission value, THEN it emits `workflow-gate: disallowed-permissions: <path>: ` (plus `rule disallowed-permissions` and `fix disallowed-permissions`) and exits `1`; WHEN a non-gate workflow declares explicit `read`/`none` (or `{}`) workflow-level `permissions:` and only `read`/`none` (plus `id-token: write` on Azure-reaching jobs) at job level, THEN the permissions check passes.
- **R4c:** WHEN `scripts/workflow-gate.py check` receives a changed non-gate workflow where any job (Azure-reaching, `authorize`, `qualify`, or non-Azure) defines `container:` or `services:`, THEN it emits `workflow-gate: disallowed-container: <path>: ` (plus `rule disallowed-container` and `fix disallowed-container`) and exits `1`.
- **R5:** WHEN `scripts/factory-queue.py` runs after PR 3a merges and before PR 3b merges on a PR touching `.github/workflows/scenario.yml` (`A5`), THEN `paths_allowed()` returns `(False, False)` and `Scan.run()` holds the PR even when `FACTORY_QUEUE_ADMITTED=true`, while `rules_match()` continues accepting the current live `11 + 6` ruleset.

### Pull request 3b (`workflow-admission`)

- **R6:** WHEN `PR 3b` is opened, THEN `PR 3a` is already merged on `main` with a passing `.NET verification` run on its `main` merge commit, and `docs/agents/factory-merge-autonomy.md` records the exact `main` commit SHAs of `G1` (`a01793ee6d0b6e70fd9d4ce65631a4dd4fb98490`), `G6` (`921a852bcabc43a3ccff4009a57412e11592bfa3` and `PR 3a`'s merge commit SHA), and `G7` (`9d2a150fb08dd8e465bb08fe92474e7de7cfab6e` and `PR 3a`'s merge commit SHA).
- **R7:** WHEN `scripts/factory-queue.py` runs after PR 3b, THEN `REVIEWERS` equals the exact 12-pattern `20044389` list and 14-pattern `21369301` list in `E4`, `rules_match()` returns `False` on the old `11 + 6` ruleset (failing closed until Hari updates live `main-protection`) and `True` on the new `12 + 14` ruleset, and `paths_allowed()` returns `(True, True)` for cross-vendor Claude/Antigravity PRs touching `A5` when `FACTORY_QUEUE_ADMITTED=true` and `(False, True)` or `(False, False)` for Codex trailers, `FACTORY_QUEUE_ADMITTED!=true`, reserved workflows, or non-`.yml` workflows.
- **R8:** WHEN `.github/CODEOWNERS`, `AGENTS.md`, `.agents/skills/control-session/SKILL.md`, `.agents/skills/implement-plan/SKILL.md`, `docs/adr/ADR-018.md`, `docs/agents/factory.md`, `docs/agents/factory-control.md`, `docs/agents/factory-implementation.md`, `docs/agents/factory-merge-autonomy.md`, `docs/agents/factory-planning.md`, `docs/agents/merge-procedure.md`, `docs/operations/factory-overview/generate-diagrams.py`, `docs/operations/factory-overview/03-guardrails.svg`, `docs/operations/factory-overview/receipt.md`, and `docs/engineering/startup-budgets.md` are updated per `E4` and `E6`, THEN:
  - `git -c core.ignorecase=false check-ignore --no-index` parity (using the `/.github/workflows/**` expansion of `E6` item 5) across all tracked paths plus synthetic edge cases (including `.github/workflows/sub.yml/a.yml`) shows zero under-protected mismatches between (`repo-owners` expanded union `repo-owners-gates`), `.github/CODEOWNERS`, and `scripts/plan-scope-gate.py` `classify_path`, with only reserved-workflow case-variants (such as `.github/workflows/SWEEPER.yml`) and top-level invalid `.yml` basenames (such as `.github/workflows/-bad.yml`, `.github/workflows/.yml`, `.github/workflows/$FOO.yml`) strictly more conservative in `classify_path` (`H2`) and rejected by Gate G7;
  - `python3 -I scripts/startup-bytes.py check --rev HEAD` prints `startup-bytes: PASS 15 cells` and exits `0`;
  - `python3 docs/operations/factory-overview/generate-diagrams.py` is idempotent and changes only `03-guardrails.svg`;
  - `npm run test:docs` passes and `npm run check:docs` produces zero warnings in changed files other than the pre-existing `docs:agents-size` warning on `AGENTS.md` (`14378` bytes on `main` vs `agentsMaxBytes = 14085` in `scripts/docs-rules.mjs`);
  - every changed Markdown file contains zero non-ASCII bytes.

### Standing fixture rule (Plan rule 2)

When updating existing tests in `scripts/tests/test_plan_scope_gate.py`, `scripts/tests/test_workflow_gate.py`, and `scripts/tests/test_factory_queue.py` (specifically `ChecksAPI.rules` `file_patterns` in PR 3b and updating PR 3a's temporary `A5` hold test in PR 3b): the implementer does exactly one of:
- (a) changes a fixture so it matches the new `12 + 14` `REVIEWERS` contract in `E4`, keeping every existing assertion and boundary intact; or
- (b) where invalid/held input is the test's purpose, keeps the input and updates expected values only to what `E1` to `E5` specify.

Removing any existing test case, loosening any assertion, or changing any gate check is forbidden. The PR implementation notes must list every test-fixture change with the requirement forcing it.

## 6. Invariants and safety rules

- **Hard safety rules 8 and 9:** Neither PR 3a nor PR 3b changes any workflow file under `.github/workflows/`. All existing workflow triggers (`dotnet-verification.yml`, `docs-advisory.yml`, `factory-queue.yml`, `sweeper.yml`, Azure workflows) remain unchanged.
- **AC2 and AC5 independence:** Every CI verification gate workflow (`dotnet-verification.yml`, `docs-advisory.yml`), mutation and offline-image workflow (`verifier-c5-*.yml`, `b10-offline-image.yml`), merge-enqueue workflow (`factory-queue.yml`), scheduled cleanup workflow (`sweeper.yml`), and utility workflow (`cleanup-wip-branches.yml`, `wait-timer-test.yml`) remains protected by human-only team `repo-owners-gates` (`id: 21369301`, containing only `haripraghash`), and every gate script (`scripts/`) remains protected by human-only team `repo-owners` (`id: 20044389`, containing only `haripraghash`). No pull request can modify any workflow or script judging its own merge eligibility without Hari's approval.
- **Fail-closed sequencing:** Between PR 3a and PR 3b, `factory-queue.py` holds `A5` explicitly (`E3`) while live `main-protection` still holds `/.*/`. Between PR 3b and Hari's live ruleset edit, `factory-queue.py` `rules_match()` returns `False` (`E5`) and holds all queue writes until live `main-protection` matches `12 + 14` patterns.
- **No moved startup rules (Question (f)):** PR 3b updates existing rule text in place in `AGENTS.md`, `docs/agents/factory.md`, `docs/agents/factory-planning.md`, `docs/agents/factory-implementation.md`, `docs/agents/factory-control.md`, `.agents/skills/control-session/SKILL.md`, and `.agents/skills/implement-plan/SKILL.md`. No rule text is deleted from a startup file and relocated to a non-startup file.

## 7. Test map

### Pull request 3a (`workflow-scope-gate`)

| ID | Covers | Target test file & behavior | Inputs & boundaries | Literal expected result | Wrong implementation rejected |
|---|---|---|---|---|---|
| T1 | R1, E1 | `scripts/tests/test_plan_scope_gate.py`: `A5` positive classification and scope enforcement (extending `test_admitted_classes_and_invalid_path`) | `.github/workflows/scenario.yml`, `.github/workflows/scenario-smoke.yml`, `.github/workflows/new-smoke.yml` | `classify_path(path) == "A5"`; `run_gate` exits `0` with `plan-scope-gate: PASS ...` when in approved plan; exits `1` with `out-of-plan-scope` when omitted from plan | Leaving `classify_path` returning `"H2"` for `.github/workflows/*.yml` (would skip G6 instead of running plan-scope enforcement) |
| T2 | R2, E1 | `scripts/tests/test_plan_scope_gate.py`: `A5`/`H2` boundary cases and G6/G7 reserved-list parity | All 10 `RESERVED_WORKFLOWS`, `SWEEPER.yml`, `verifier-c5-new.yml`, `VERIFIER-C5-EXTRA.yml`, `verifier-c5-new.yaml`, `foo.yaml`, `FOO.YML`, `sub/a.yml`, `.yml`, `-bad.yml`, `$FOO.yml`, `.github/workflows/README.md`, `.github/CODEOWNERS`, `.github/workflows/expected.yaml`; parity with `workflow_gate.RESERVED_WORKFLOWS` and `workflow_gate.RESERVED_WORKFLOW_GLOBS` | `"H2"` for all reserved/invalid/non-`.yml`/nested/dot-folder paths, `"H1"` for `.github/workflows/expected.yaml`; `psg.H2_RESERVED_WORKFLOWS == workflow_gate.RESERVED_WORKFLOWS` and `psg.H2_RESERVED_WORKFLOW_GLOBS == workflow_gate.RESERVED_WORKFLOW_GLOBS` | Using `basename.lower().endswith((".yml", ".yaml"))` or omitting `verifier-c5-*.yml` glob (would misclassify `.yaml`, `FOO.YML`, or `verifier-c5-new.yml` as `A5`) |
| T3 | R3, E1 | `scripts/tests/test_plan_scope_gate.py`: Route B and Route C non-reserved eligibility for `A5` vs reserved `H2` workflows | Route B (`## Control action`) and Route C (Standing Approval) with `change .github/workflows/scenario.yml` vs `change .github/workflows/dotnet-verification.yml` or `change .github/workflows/verifier-c5-new.yml` | Exit `0` (`plan-scope-gate: PASS ...`) for `scenario.yml`; exit `1` (`plan-not-approved`) when reserved workflow is in `reading-list` | Treating all `.github/workflows/` as `A5` without checking reserved workflows, or keeping `A5` in `RESERVED_CLASSES` |
| T4 | R4, E2 | `scripts/tests/test_workflow_gate.py`: reserved workflow glob rejection | Add, modify, and delete `.github/workflows/verifier-c5-new.yml`, `.github/workflows/VERIFIER-C5-EXTRA.yml`, `.github/workflows/verifier-c5-new.yaml` | Exit `1` with `workflow-gate: reserved-workflow: <path>: ` and `workflow-gate: rule reserved-workflow: docs/agents/factory-merge-autonomy.md "Merge autonomy" G7` | Checking only exact membership in `RESERVED_WORKFLOWS` without `RESERVED_WORKFLOW_GLOBS` |
| T4b | R4b, E2 | `scripts/tests/test_workflow_gate.py`: least-privilege `permissions:` enforcement and `id-token: write` boundary | Omitted workflow `permissions:`; workflow `permissions: write-all` / `read-all`; workflow `permissions: {contents: write}` / `{id-token: write}`; job `permissions: write-all` / `read-all`; job `permissions: {issues: write}` / `{pull-requests: write}` / `{contents: write}` / `{actions: write}` / `{checks: write}` / `{statuses: write}` / `{packages: write}`; non-string permission value (`contents: true`); positive: workflow `permissions: {}` and `{contents: read}`, non-Azure job `{contents: read, issues: none}`, Azure job `{contents: read, id-token: write}` with valid `authorize` + `refs/heads/main`, and all 20 committed non-gate workflows | Negative cases exit `1` with `workflow-gate: disallowed-permissions: <path>: ` and `workflow-gate: rule disallowed-permissions: docs/agents/factory-merge-autonomy.md "Merge autonomy" G7`; positive cases and all 20 committed non-gate workflows exit `0`; a job adding `id-token: write` without `authorize` still fails `missing-dispatch-budget` + `missing-main-ref-guard` | Allowing omitted `permissions:`, `read-all`, workflow-level `id-token: write`, or non-`id-token` write scopes |
| T4c | R4c, E2 | `scripts/tests/test_workflow_gate.py`: job-level `container:` and `services:` ban across all jobs | Non-Azure job with `container: alpine` or `services: {redis: {image: redis}}`; `authorize` job with `services:`; Azure-reaching job with `services:` or `container:` (including empty mapping or `null`) | Exit `1` with `workflow-gate: disallowed-container: <path>: ` and `workflow-gate: rule disallowed-container: docs/agents/factory-merge-autonomy.md "Merge autonomy" G7` (and existing `authorize`/`Azure` container tests keep their existing diagnostics) | Rejecting `container:` only on `authorize`/Azure jobs or omitting `services:` checks |
| T5 | R5, E3 | `scripts/tests/test_factory_queue.py`: temporary `A5` hold before PR 3b admission | `Synthetic()` with `FACTORY_QUEUE_ADMITTED="true"`, Claude trailer, `G7 REPORT PASS`, file `.github/workflows/scenario.yml`, and current `11 + 6` `REVIEWERS` | `paths_allowed()` returns `(False, False)`; `api.scan()` returns `"hold"` and `api.writes == []` | Removing the temporary `A5` hold in PR 3a before `REVIEWERS` and live `main-protection` update |

### Pull request 3b (`workflow-admission`)

| ID | Covers | Target test file / check & behavior | Inputs & boundaries | Literal expected result | Wrong implementation rejected |
|---|---|---|---|---|---|
| T6 | R7, E4, E5 | `scripts/tests/test_factory_queue.py`: updated `12 + 14` `REVIEWERS` fixture and `A5` queue eligibility boundaries | `ChecksAPI.rules` with `12 + 14` patterns; old `11 + 6` ruleset; `A5` PR (`.github/workflows/scenario.yml`) with Claude/Antigravity/Codex trailers, `FACTORY_QUEUE_ADMITTED` true/false, `G7 REPORT PASS` vs `G7 REPORT ROUTED-TO-HARI`; reserved workflow (`dotnet-verification.yml`, `verifier-c5-new.yml`) and non-`.yml` (`foo.yaml`); assert `len(REVIEWERS[20044389]) == 12 <= 15` and `len(REVIEWERS[21369301]) == 14 <= 15` | Old `11 + 6` ruleset -> `rules_match` `False` (`"hold"`); new `12 + 14` ruleset + Claude/Antigravity + `FACTORY_QUEUE_ADMITTED=true` + `G7 REPORT PASS` -> `"eligible"`/`"pending"`; Codex or `FACTORY_QUEUE_ADMITTED=false` or `G7 REPORT ROUTED-TO-HARI` or reserved/non-`.yml` -> `"hold"` | Leaving `REVIEWERS` at `11 + 6`, exceeding 15 patterns per team, allowing Codex on `A5`, or allowing `G7 REPORT ROUTED-TO-HARI` on `A5` |
| T7 | R8, E4 | `scripts/tests/test_factory_queue.py`: `.github/CODEOWNERS` parity with `REVIEWERS` union | Parse `.github/CODEOWNERS` and compare owned/un-owned patterns against `q.REVIEWERS[20044389]` and `q.REVIEWERS[21369301]` | Exact parity: every owned pattern in `CODEOWNERS` equals the non-negated patterns of both teams, every un-owned pattern equals the negated patterns of `repo-owners`, and all 8 reserved workflow patterns appear after `/.github/workflows/*.yml` | Forgetting a reserved workflow in `.github/CODEOWNERS` or placing `/.github/workflows/*.yml` after the reserved workflows (which would un-own them in CODEOWNERS) |
| T8 | R8, E6 | Offline parity + startup-bytes + diagrams + docs checks (Acceptance commands below) | All tracked paths on `HEAD` + synthetic workflow paths (including `.github/workflows/sub.yml/a.yml`, `SWEEPER.yml`, `-bad.yml`, `.yml`, `$FOO.yml`); `scripts/startup-bytes.py check --rev HEAD`; `generate-diagrams.py` run twice; `npm run test:docs` & `npm run check:docs`; ASCII byte check | 0 under-protected mismatches (only case-variants and invalid `.yml` basenames strictly more conservative as `H2` and rejected by G7); `startup-bytes: PASS 15 cells`; second diagram run leaves `git diff` empty and only `03-guardrails.svg` changed; 0 doc test failures and 0 warnings in changed files other than the pre-existing `docs:agents-size` warning on `AGENTS.md`; 0 non-ASCII bytes | Stale `startup-budgets.md` byte counts, stale `03-guardrails.svg` label, `/.github/workflows/*` leaking `.github/workflows/sub.yml/a.yml`, broken Markdown links, or non-ASCII punctuation |

## 8. Acceptance commands

### Pull request 3a (`workflow-scope-gate`)

1. `python3 -I -m unittest discover -s scripts/tests -p test_plan_scope_gate.py -v` -> all tests pass (exit `0`), including `T1`, `T2`, `T3`.
2. `python3 -I -m unittest discover -s scripts/tests -p test_workflow_gate.py -v` (in a Python environment with PyYAML 6.0.3, or via CI step `Test the workflow gate`) -> all tests pass (exit `0`), including `T4`, `T4b`, and `T4c`.
3. `python3 -I -m unittest discover -s scripts/tests -p test_factory_queue.py -v` -> all tests pass (exit `0`), including `T5`.
4. `python3 -I -m unittest discover -s scripts/tests -p test_gate_route.py -v` -> all tests pass (exit `0`), confirming `RULE_POINTERS` (including new `disallowed-permissions` and `disallowed-container` entries) and workflow contract wiring are intact.

### Pull request 3b (`workflow-admission`)

1. `python3 -I -m unittest discover -s scripts/tests -p test_factory_queue.py -v` -> all tests pass (exit `0`), including `T6` and `T7`.
2. `python3 -I -m unittest discover -s scripts/tests -p test_plan_scope_gate.py -v && python3 -I -m unittest discover -s scripts/tests -p test_gate_route.py -v && python3 -I -m unittest discover -s scripts/tests -p test_startup_bytes.py -v` -> all tests pass (exit `0`).
3. `python3 -I scripts/startup-bytes.py check --rev HEAD` -> prints `startup-bytes: PASS 15 cells` and exits `0`.
4. `python3 docs/operations/factory-overview/generate-diagrams.py && git status --short docs/operations/factory-overview/` -> after running twice, only `generate-diagrams.py`, `03-guardrails.svg`, and `receipt.md` are modified, and the second run introduces zero diff.
5. `npm run test:docs && npm run check:docs` -> `test:docs` exits `0` with zero failures; `check:docs` reports zero warnings in any file changed by PR 3b other than the pre-existing `docs:agents-size` warning on `AGENTS.md` (`14378` bytes on `main` vs `agentsMaxBytes = 14085` in `scripts/docs-rules.mjs`).
6. Offline `git -c core.ignorecase=false check-ignore --no-index` parity script (using the `/.github/workflows/**` expansion of `E6` item 5) over all tracked files + synthetic edge cases including `.github/workflows/sub.yml/a.yml` (comparing `repo-owners` expanded union `repo-owners-gates` against `scripts/plan-scope-gate.py` `classify_path`) -> 0 under-protected mismatches (only reserved-workflow case-variants such as `.github/workflows/SWEEPER.yml` and top-level invalid `.yml` basenames such as `.github/workflows/-bad.yml`, `.github/workflows/.yml`, and `.github/workflows/$FOO.yml` are strictly more conservative in `classify_path` as `H2` and also rejected by Gate G7 with `reserved-workflow` or `unreadable-workflow`).
7. ASCII byte check over all changed files (`python3 -I -c ...`) -> 0 non-ASCII bytes in every changed file.

## 9. Deferred work

1. **Post-merge live `main-protection` ruleset update and confirmation (after PR 3b merges):**
   - **Evidence:** Agents (`haripraghash-bot`) have `admin: false` and cannot edit repository rulesets (`docs/agents/antigravity.md` "Identity"). `docs/agents/factory-merge-autonomy.md` line 87 requires Hari to merge the admission PR and edit live `main-protection` to match, after which class `A5` becomes agent-mergeable once a live read confirms the updated settings.
   - **Verdict path and why deferral is permitted:** Not on any scenario verdict path; required by repository permission boundaries and `docs/agents/factory-merge-autonomy.md`.
   - **Responsible session / successor action:** Hari edits `main-protection` (`id: 24907776`) in one atomic ruleset save so `repo-owners-gates` receives all 8 reserved workflow patterns in the same save that adds `!/.github/workflows/*.yml` to `repo-owners` (leaving zero window where reserved workflows are unprotected), then any subsequent session confirms via `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/rules/branches/main` and team member endpoints and closes issue #1135.
   - **Execution stage and prerequisites:** Immediately after Hari merges PR 3b to `main`.
   - **Workload bound and exhaustion action:** 3 fixed GitHub REST reads (`rules/branches/main`, `teams/repo-owners/members`, `teams/repo-owners-gates/members`). If any read disagrees with `E4`, keep issue #1135 open and report the exact diff to Hari.
   - **Completion evidence:** Live REST reads matching `E4` (`12 + 14` patterns) and both teams containing only `haripraghash` (`id: 32069184`).
   - **Gate blocked:** Blocks autonomous agent merges of class `A5` workflows and blocks closing issue #1135.
2. **Issue #1132 live queue activation and three-tool plan-check isolation:**
   - **Evidence:** Live issue read on `2027-01-02` (`gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/issues/1132`) shows `#1132` is `open` while its sole new workflow `.github/workflows/factory-queue.yml` already merged in PR #1171 (`e4f4a8109`) and `Queue authority v2` merged in PR #1198 (`4f9043704`).
   - **Verdict path and why deferral is permitted:** Out of scope for issue #1135; tracked on issue #1132.
   - **Responsible session / successor action:** Issue #1132 sessions complete live queue trial activation (`FACTORY_QUEUE_ENABLED`, `FACTORY_QUEUE_ADMITTED`) and plan-check isolation.
   - **Gate blocked:** None for issue #1135 PR 3a/PR 3b (manual merge-queue REST procedure and `factory-queue.py` fail-closed `rules_match` both stay safe).

## 10. Deployment assumptions

### Live facts read on 2027-01-02 (fresh REST reads, idle)

1. **`GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/rules/branches/main`** (`2027-01-02`): ruleset `24907776` enforces `deletion`, `non_fast_forward`, `merge_queue` (`MERGE`, `max_entries_to_merge: 1`, `ALLGREEN`), `required_status_checks` (`.NET verification`, `Lifecycle verification`, `Codex review gate`, `integration_id: 15368`, `strict_required_status_checks_policy: false`), and `pull_request` (`required_approving_review_count: 0`, `dismiss_stale_reviews_on_push: true`, `require_code_owner_review: true`, `required_review_thread_resolution: true`) with `required_reviewers`: Team `21369301` (`minimum_approvals: 1`, 6 patterns) and Team `20044389` (`minimum_approvals: 1`, 11 patterns).
2. **`GET /orgs/collaborationwithothers/teams/repo-owners/members`** and **`GET /orgs/collaborationwithothers/teams/repo-owners-gates/members`** (`2027-01-02`): both return exclusively `{"id": 32069184, "login": "haripraghash", "type": "User"}` (excluding `haripraghash-bot`, `id: 303996504`).
3. **`GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/pulls/1170`** (`2027-01-02`): PR #1170 (`workflow-gate`) merged `2027-01-01T12:31:46Z`, `merge_commit_sha: 9d2a150fb08dd8e465bb08fe92474e7de7cfab6e`.
4. **`GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/workflows/dotnet-verification.yml/runs?head_sha=9d2a150fb08dd8e465bb08fe92474e7de7cfab6e`** (`2027-01-02`): `push` run `53138834826` (`2027-01-01T12:31:48Z`) and `merge_group` run `53137244976` (`2027-01-01T12:17:16Z`) both `status: completed`, `conclusion: success`.
5. **Issue status reads (`GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/issues/{1132,1133,1134,1145,1154}`, `2027-01-02`):** `#1133` closed (`2026-12-31T09:31:16Z`), `#1134` closed (`2026-12-31T08:48:59Z`), `#1145` closed (`2026-12-31T09:09:34Z`), `#1154` closed (`2027-01-01T08:34:32Z`), `#1132` open (sole workflow `.github/workflows/factory-queue.yml` already merged in PR #1171 and verified in `items/1132/plan-autonomy.md` at `2e6bf65e612bbe00a2406c2ab19543285867c57a`).
6. **`git ls-tree --name-only origin/main .github/workflows/`** (`4f9043704189f38f8c5a62424e4b5c1442755370`, `2027-01-02`): exactly 30 files, all matching `^[A-Za-z0-9][A-Za-z0-9._-]*\.yml$` (10 human-reserved, 20 non-gate).

### Deployment assumptions

- **D1 (Accepted by name in [Decision 8308898567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1135#issuecomment-8308898567) point 2):** After Hari merges PR 3b and updates live `main-protection` (`id: 24907776`) to `repo-owners` (12 patterns including `/.*/` followed by `!/.github/workflows/*.yml`) and `repo-owners-gates` (14 patterns including `/.github/workflows/verifier-c5-*.yml`), GitHub's server-side ruleset `required_reviewers` matcher:
  1. accepts 12 and 14 patterns (both <= 15),
  2. unmatches top-level lowercase `.github/workflows/*.yml` files under `repo-owners` via `!/.github/workflows/*.yml` after `/.*/` (while keeping `.github/CODEOWNERS`, `.github/workflows/*.yaml`, `.github/workflows/sub/*.yml`, and all other root dot-folders matched), and
  3. independently requires `repo-owners-gates` approval for all 10 reserved workflows (including `verifier-c5-*.yml`).
  - **Evidence basis (Plan rule 3):** Verified against official GitHub Rulesets documentation (`search_web` on `docs.github.com`, `2027-01-02`: `file_patterns` uses sequential `fnmatch` with `!` negation) and live `main-protection` / team REST reads on `2027-01-02` (fresh REST connection, idle). Server-side evaluation of a two-level negation (`!/.github/workflows/*.yml` after `/.*/`) cannot be proved offline; if GitHub ever did not unmatch it, `main-protection` fails closed (requiring Hari's approval, never under-protecting). Hari accepted `D1` by name in Decision `8308898567` point 2, verified post-merge via live REST reads without a throwaway PR.

## 11. Plan-check questions

- **(a) Effort scaling with an unknown number:** None. PR 3a modifies 6 fixed files; PR 3b modifies 17 fixed files; post-merge confirmation makes 3 fixed GitHub REST reads.
- **(b) Stricter or broader than approved authority:**
  - Issue #1135 `Outcome` and `Acceptance criteria` (amended by decisions `8277306188`, `8277315861`, `8278670251`) ask for branch protection keeping all CI/mutation/offline-image/merge-enqueue/scheduled workflows on human-only teams while permitting agent merges on non-gate manual-dispatch workflows passing Gate G7.
  - Five deliberate alignments go slightly beyond bare workflow YAML admission and serve the outcome directly:
    1. Splitting PR 3 into `PR 3a` (`workflow-scope-gate`) and `PR 3b` (`workflow-admission`): mandated by `docs/agents/factory-merge-autonomy.md` line 87 so G6 (`A5`) and G7 (`verifier-c5-*.yml`) both meet all three bars on `main` before the admission PR opens.
    2. Restricting `A5` to lowercase top-level `^[A-Za-z0-9][A-Za-z0-9._-]*\.yml$` (keeping `.yaml`, uppercase `.YML`, and invalid basenames in `H2`): all 30 workflows on `main` use lowercase `.yml`, keeping `repo-owners` at 12 patterns (one negation) and preventing `.yaml` spoofing.
    3. Adding `verifier-c5-*.yml`/`*.yaml` glob reservation, least-privilege `permissions:` enforcement (`disallowed-permissions`), and job-level `container:`/`services:` bans (`disallowed-container`) to `scripts/workflow-gate.py` (and `verifier-c5-*` parity to `scripts/plan-scope-gate.py`): authorized by Hari's Decision `8308898567` point 1 so `repo-owners-gates` fits in 14 <= 15 patterns and non-gate workflows cannot grant elevated `GITHUB_TOKEN` write scopes or inject untrusted job/service containers.
    4. Updating `scripts/factory-queue.py` (`E3` in PR 3a; `REVIEWERS` + `A5` admission in PR 3b): required because `factory-queue.py` `rules_match()` pins exact `REVIEWERS` lists on `main` and calls `plan-scope-gate.classify_path()`.
    5. Updating two drawn labels in `docs/operations/factory-overview/generate-diagrams.py` and regenerating `03-guardrails.svg`: required so the guardrails diagram does not contradict `receipt.md` line 90.
- **(c) External dependencies neither on `main` nor in the PR:**
  - PR 3b depends on PR 3a merging to `main` first (PR 3a is part of this ordered 2-PR plan).
  - Live `main-protection` server-side pattern evaluation depends on GitHub's ruleset runtime after Hari applies the ruleset edit post-merge -> listed as Deployment Assumption `D1` (accepted by name in Decision `8308898567` point 2).
  - All unit tests use in-memory/scratch fixtures with zero network dependencies.
- **(d) Routes the plan depends on (on `main` at `4f9043704189f38f8c5a62424e4b5c1442755370`):**
  1. `main-protection` ruleset (`id: 24907776`, live read `2027-01-02`): requires `.NET verification`, `Lifecycle verification`, `Codex review gate`, merge queue (`max_entries_to_merge: 1`), and Team `20044389` (`repo-owners`) approval for `/scripts/`, `/docs/`, `/.*/`, `/*.md`. Both PR 3a and PR 3b touch H2 paths and merge via Hari's approval. Post-merge live update is `D1` (accepted by Decision `8308898567` point 2).
  2. `.github/workflows/dotnet-verification.yml` (`4f9043704189f38f8c5a62424e4b5c1442755370`):
     - `scope-gate` (lines 15 to 46) running `scripts/docs-skip-gate.py`: both PR 3a and PR 3b touch `scripts/`, so `docs_only=false` and full verification runs. Accepted.
     - `dotnet-verification` Gate G6 (`scripts/gate-route.py --gate G6 -- python3 -I scripts/plan-scope-gate.py check`, lines 282 to 285) and `Test the plan scope gate` (lines 336 to 337): neither PR 3a nor PR 3b modifies any `A1`-`A5` path, so G6 returns PASS on both PRs; PR 3a extends `test_plan_scope_gate.py` (`T1`-`T3`) so the test step passes. Accepted.
     - `dotnet-verification` Gate G7 (`scripts/gate-route.py --gate G7 ... scripts/workflow-gate.py check`, lines 286 to 299) and `Test the workflow gate` (lines 338 to 341): neither PR 3a nor PR 3b touches `.github/workflows/`, so G7 returns `PASS no workflow files changed`; PR 3a extends `test_workflow_gate.py` (`T4`, `T4b`, `T4c`) so the test step passes. Accepted.
     - `Test the gate routing` (`scripts/tests/test_gate_route.py`, line 351): `RulePointerTests` (`scripts/tests/test_gate_route.py` lines 360 to 415) derives `expected["workflow-gate"]` from `workflow-gate.FAILURE_NAMES | {"usage", "error"}` and verifies every code has a valid `_G7` entry in `RULE_POINTERS`; PR 3a adds `"disallowed-permissions"` and `"disallowed-container"` to both `FAILURE_NAMES` and `RULE_POINTERS` (`E2` item 3). Accepted.
     - `Test the repository settings` (`scripts/tests/test_repository_settings.py`, line 347): checks the 7 settings-reading scripts; neither PR edits any of those 7 scripts or `scripts/repository.json`. Accepted.
     - `Check startup read budgets` (`scripts/startup-bytes.py check --rev HEAD`, lines 384 to 385) and `Test the startup read budget script` (lines 386 to 387): PR 3a touches no file in `docs/engineering/startup-budgets.md`; PR 3b updates all affected cell budgets in `docs/engineering/startup-budgets.md` across all 7 modified startup files (`R8`, `T8`). Accepted.
     - `Test factory queue` (`scripts/tests/test_factory_queue.py`, lines 400 to 401): PR 3a adds `T5` (passing against `11 + 6` `REVIEWERS`); PR 3b updates `ChecksAPI.rules` and adds `T6` and `T7` (passing against `12 + 14` `REVIEWERS`). Accepted.
  3. `Lifecycle verification` (`.github/workflows/dotnet-verification.yml` lines 411 to 497): neither PR touches `infra/`, `charts/`, or `scenarios/`. Accepted.
  4. `Codex review gate` (`.github/workflows/dotnet-verification.yml` lines 498 to 516): unchanged; both PRs request Codex code and security review. Accepted.
  5. `.github/workflows/docs-advisory.yml` (lines 1 to 23, `npm run test:docs` and `npm run check:docs`) + `scripts/docs-rules.mjs` (lines 6 to 7, 82 to 89): advisory; `AGENTS.md` on `main` (`4f9043704189f38f8c5a62424e4b5c1442755370`) is already `14378` bytes (`> agentsMaxBytes = 14085`), so `check:docs` emits the pre-existing `docs:agents-size` warning on `AGENTS.md` and zero other warnings on changed files (`R8`, `T8`, Acceptance command 5). Accepted.
  6. `scripts/tests/test_docs_skip_gate.py` (lines 251 to 312): neither PR changes `.github/workflows/dotnet-verification.yml`. Accepted.
- **(e) Input sources for every check added or changed:**
  - `scripts/plan-scope-gate.py` (`classify_path`, `ADMITTED_CLASSES`, `H2_RESERVED_WORKFLOWS`, `H2_RESERVED_WORKFLOW_GLOBS`):
    - Independent sources: fixed constants in `scripts/plan-scope-gate.py` (class H2 Hari-only path on `main`).
    - Data judged: changed file paths from `git diff --raw --no-renames --no-ext-diff -z` and plan `change` paths from the pinned plan blob. No class definition or reserved pattern is derived from judged data.
  - `scripts/workflow-gate.py` (reserved workflow globs, least-privilege `permissions:`, and `container:`/`services:` ban):
    - Independent sources: fixed `RESERVED_WORKFLOWS`, `RESERVED_WORKFLOW_GLOBS`, allowed permission values (`"read"`, `"none"`, plus job-level `"id-token": "write"` on Azure-reaching jobs), and forbidden job keys (`"container"`, `"services"`) in `scripts/workflow-gate.py` (class H2 Hari-only path).
    - Data judged: changed file paths under `.github/workflows/` and parsed workflow YAML (`permissions`, `container`, `services`). Granting `id-token: write` on a job classifies that job as Azure-reaching (`grants_id_token`), which strictly tightens enforcement by requiring `authorize` and step-0 `refs/heads/main`, so judged data cannot select a weaker rule (`T4b` proves a job adding `id-token: write` without `authorize` still fails `missing-dispatch-budget` and `missing-main-ref-guard`). No reserved pattern, allowed permission, or container rule is read from the judged workflow file.
  - `scripts/factory-queue.py` (`paths_allowed`, `REVIEWERS`):
    - Independent sources: fixed `REVIEWERS` dict in `scripts/factory-queue.py` and `scope.classify_path` in `scripts/plan-scope-gate.py` (both class H2 Hari-only paths checked out at `github.workflow_sha` on `main`).
    - Data judged: GitHub REST `rules/branches/main` response and `pulls/{number}/files` list. No expected ruleset pattern or class rule is read from the judged PR.
  - `docs/agents/factory-control.md` (`Plan approval` condition 5 `git check-ignore` check):
    - Independent sources: `H1` to `H4`, `repo-owners` (expanded with `/.github/workflows/**`), `repo-owners-gates`, and `A1` to `A5` patterns read from `docs/agents/factory-merge-autonomy.md` and `docs/agents/factory-implementation.md` on `main`.
    - Data judged: the plan's allowed file paths. No pattern is read from the judged plan.
- **(f) Rule text moved out of startup files (`docs/agents/plan-check-moved-rules.md`):** `none`. Every edited startup file (`AGENTS.md`, `docs/agents/factory.md`, `docs/agents/factory-planning.md`, `docs/agents/factory-implementation.md`, `docs/agents/factory-control.md`, `.agents/skills/control-session/SKILL.md`, `.agents/skills/implement-plan/SKILL.md`) updates its existing rule text in place and deletes no rule for relocation outside startup files.

## 12. Sources

1. Repository governance and design files on `main` at `4f9043704189f38f8c5a62424e4b5c1442755370`: `AGENTS.md`, `docs/agents/factory.md`, `docs/agents/factory-merge-autonomy.md`, `docs/agents/factory-implementation.md`, `docs/agents/factory-planning.md`, `docs/agents/factory-control.md`, `docs/agents/merge-procedure.md`, `docs/agents/plan-check-moved-rules.md`, `docs/adr/ADR-018.md`, `docs/engineering/startup-budgets.md`, `.agents/skills/control-session/SKILL.md`, `.agents/skills/implement-plan/SKILL.md`, `.github/CODEOWNERS`, `.github/workflows/dotnet-verification.yml`, `.github/workflows/docs-advisory.yml`, `.github/workflows/factory-queue.yml`, `docs/operations/factory-overview/receipt.md`, `docs/operations/factory-overview/generate-diagrams.py`, `scripts/plan-scope-gate.py`, `scripts/workflow-gate.py`, `scripts/factory-queue.py`, `scripts/startup-bytes.py`, `scripts/docs-rules.mjs`, `scripts/repository.json`, `scripts/tests/test_plan_scope_gate.py`, `scripts/tests/test_workflow_gate.py`, `scripts/tests/test_factory_queue.py`, `scripts/tests/test_gate_route.py`, `scripts/tests/test_docs_skip_gate.py`, `scripts/tests/test_repository_settings.py`.
2. GitHub Repository Rulesets `required_reviewers` `file_patterns` (`fnmatch` sequential evaluation with `!` negation) and `CODEOWNERS` syntax (no `!` negation; un-owned later lines override earlier lines): verified via `search_web` (`domain: docs.github.com`, `2027-01-02`).
3. Precedent admission PR and decision: issue #1133 `items/1133/plan-gated-class-admission.md` (`44d893cbe1a123fda8e90426a4f04f06ed52938c`), decision `8235953693`, and PR #1149.
4. Issue #1135 authorities (`8235067382`, `8235877267`, `8276846838`, `8277306188`, `8277315861`, `8278670251`, `8308898567`) and PR #1170 (`9d2a150fb08dd8e465bb08fe92474e7de7cfab6e`, run `53138834826`).
5. Applicable ADRs verified via `scripts/adr-reading.py --paths-stdin --main-rev 4f9043704189f38f8c5a62424e4b5c1442755370`: `ADR-014` (`expected.yaml` remains protected in `repo-owners-gates` and `.github/CODEOWNERS`), `ADR-018` (updated in PR 3b for classes `A1` to `A5` under gates `G6` and `G7`), `ADR-020` (workflow-owned infrastructure lifecycle preserved), `ADR-023` (pre-environment `authorize` dispatch-budget gate preserved and enforced by Gate `G7`), and untouched scenario, harness, and infrastructure records `ADR-001`, `ADR-003`, `ADR-004`, `ADR-005`, `ADR-006`, `ADR-007`, `ADR-010`, `ADR-011`, `ADR-012`, `ADR-015`, `ADR-016`, `ADR-017`, `ADR-019`, `ADR-021`, `ADR-022`, and `ADR-024`.

## Reading list

```reading-list
base 4f9043704189f38f8c5a62424e4b5c1442755370
change scripts/plan-scope-gate.py
change scripts/workflow-gate.py
change scripts/factory-queue.py
change scripts/tests/test_plan_scope_gate.py
change scripts/tests/test_workflow_gate.py
change scripts/tests/test_factory_queue.py
change .github/CODEOWNERS
change AGENTS.md
change .agents/skills/control-session/SKILL.md
change .agents/skills/implement-plan/SKILL.md
change docs/adr/ADR-018.md
change docs/agents/factory.md
change docs/agents/factory-control.md
change docs/agents/factory-implementation.md
change docs/agents/factory-merge-autonomy.md
change docs/agents/factory-planning.md
change docs/agents/merge-procedure.md
change docs/engineering/startup-budgets.md
change docs/operations/factory-overview/generate-diagrams.py
change docs/operations/factory-overview/03-guardrails.svg
change docs/operations/factory-overview/receipt.md
section scripts/plan-scope-gate.py lines 1-25
section scripts/plan-scope-gate.py lines 136-148
section scripts/plan-scope-gate.py symbol classify_path
section scripts/plan-scope-gate.py lines 854-862
section scripts/plan-scope-gate.py lines 1118-1122
section scripts/workflow-gate.py lines 1-55
section scripts/workflow-gate.py lines 155-205
section scripts/workflow-gate.py lines 352-475
section scripts/workflow-gate.py lines 1234-1246
section scripts/factory-queue.py symbol paths_allowed
section scripts/factory-queue.py lines 815-850
section scripts/factory-queue.py symbol reports_clear
section scripts/tests/test_plan_scope_gate.py lines 496-550
section scripts/tests/test_workflow_gate.py lines 47-145
section scripts/tests/test_workflow_gate.py lines 355-396
section scripts/tests/test_workflow_gate.py lines 885-965
section scripts/tests/test_factory_queue.py lines 195-270
section scripts/tests/test_factory_queue.py lines 1412-1477
section .github/CODEOWNERS lines 1-22
section AGENTS.md heading Hard safety rules
section .agents/skills/control-session/SKILL.md heading Act or ask
section .agents/skills/implement-plan/SKILL.md lines 16-25
section docs/adr/ADR-018.md lines 21-28
section docs/agents/factory.md heading Modes of work
section docs/agents/factory.md heading Act or ask
section docs/agents/factory.md heading Item lifecycle
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory-implementation.md heading Escalation
section docs/agents/factory-implementation.md heading Ruleset
section docs/agents/factory-merge-autonomy.md heading Merge autonomy
section docs/agents/factory-planning.md lines 20-27
section docs/agents/merge-procedure.md heading Merge rule
section docs/engineering/startup-budgets.md lines 1-30
section docs/operations/factory-overview/generate-diagrams.py symbol d03
section docs/operations/factory-overview/03-guardrails.svg lines 1-70
section docs/operations/factory-overview/receipt.md lines 85-95
section docs/operations/factory-overview/receipt.md heading Amendments
section .github/workflows/dotnet-verification.yml lines 15-46
section .github/workflows/dotnet-verification.yml lines 282-300
section .github/workflows/dotnet-verification.yml lines 336-352
section .github/workflows/dotnet-verification.yml lines 384-402
section .github/workflows/dotnet-verification.yml lines 411-516
section .github/workflows/docs-advisory.yml lines 1-23
section .github/workflows/factory-queue.yml lines 1-36
section .github/workflows/sweeper.yml lines 1-25
section .github/workflows/scenario.yml lines 1-25
section .github/workflows/scenario-smoke.yml lines 1-25
section docs/agents/antigravity.md heading Identity
section docs/agents/plan-check-moved-rules.md heading Question (f)
section docs/agents/history.md lines 1-10
section docs/blueprint.md lines 1-25
section scripts/adr-reading.py lines 1-25
section scripts/azure-trigger-gate.py lines 1-25
section scripts/codex-review-gate.py lines 1-25
section scripts/docs-rules.mjs lines 1-15
section scripts/docs-rules.mjs lines 75-95
section scripts/docs-skip-gate.py lines 1-25
section scripts/factory-baseline.py lines 1-25
section scripts/gate-route.py lines 1-25
section scripts/plan-preflight.py lines 1-25
section scripts/repository.json lines 1-5
section scripts/startup-bytes.py lines 1-25
section Directory.Build.props lines 1-5
section Directory.Packages.props lines 1-5
section README.md lines 1-5
section scripts/workflow-action-allowlist.txt lines 1-8
section scripts/tests/test_docs_skip_gate.py lines 251-312
section scripts/tests/test_gate_route.py lines 360-415
section scripts/tests/test_repository_settings.py lines 30-42
section scripts/tests/test_startup_bytes.py lines 1-25
section docs/operations/factory-overview/01-system-today.svg lines 1-5
section docs/operations/factory-overview/02-lifecycle-today.svg lines 1-5
section docs/operations/factory-overview/04-state-and-context.svg lines 1-5
section docs/operations/factory-overview/05-azure-run.svg lines 1-5
section docs/operations/factory-overview/06-target-state.svg lines 1-5
```

## Open questions for Hari

None

## Stop rule

The implementer stops and hands off under `AGENTS.md` GOVERNANCE "Handoffs" when it needs to change any external contract (`E1` to `E6`), any requirement (`R1` to `R8`), or the allowed file scope of `PR 3a` or `PR 3b`, when `PR 3a` has not yet merged with passing `.NET verification` before starting `PR 3b`, or when any open question for Hari remains unanswered.
