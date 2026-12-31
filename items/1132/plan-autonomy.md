# Unattended queue entry and independent plan checks

A trusted job can finish queue entry after the author leaves. Separate isolation tests determine which plan checks can qualify for approval. This proposal needs Hari's decisions before activation.

## Goal and authority

Base main 072de1c96fc889142593c232ec024cfe1ddbf347. [Issue 1132](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1132) is the sole authority, quoted below. The tool assignment (8250222765) adds no design decision. No parent, approved split or earlier plan. The roadmap reference is context.

> ## Outcome
>
> Any agent-authored pull request that touches no human-reserved path, passes all required status checks and the enforced Codex review gate, and triggers no human-routed gate flag is placed into the merge queue automatically without an implementing session staying alive to poll or asking Hari to click merge. Independent plan checks executed in Claude Code, Codex, and Antigravity all have verified fresh-context and read-only isolation and qualify equally for Standing Approval and control-session plan approval.
>
> ## Acceptance criteria
>
> - [ ] An eligible open pull request touching no human-reserved path enters the merge queue automatically once required status checks and the Codex review gate succeed on its head commit with no human-routed gate outcome, regardless of which of the three tools implemented it or whether the implementing session has already ended.
> - [ ] A pull request with no completed Codex review after the configured timeout receives one machine-readable review-unavailable notice without duplicating or satisfying session handoff markers, and is not enqueued.
> - [ ] Same-vendor or untrailed authorship is automatically labelled on every push from commit trailers without blocking eligible cross-checked merges where rules allow.
> - [ ] Fresh-context and read-only isolation are verified by recorded tests for Codex and Antigravity plan checks, and clean checks from those verified routes qualify for Standing Approval and control-session plan approval on the same terms as Claude Code.
> - [ ] Automatic queue entry never bypasses the merge queue, never merges a pull request with a human-routed gate finding without Hari's head-commit approval, and never holds or uses Azure credentials.
> - [ ] Existing open issue #17 is not rewritten.
>

## Scope and order

Each PR changes only its group below, in order after its predecessor merges. Paths under agents below are relative to docs/agents. In each PR also update only affected byte budgets in docs/engineering/startup-budgets.md. Estimates dated 2026-12-31 count the listed files including that manifest and use the indicated work breakdown. No size gate.

- Policy (estimate 4 files, 90 changed lines for trigger, queue ownership and budgets). AGENTS.md, merge-procedure.md, claude-operations.md.
- Queue (estimate 7 files, 1400 lines for API adapter, decision logic, fixtures and wiring). New .github/workflows/factory-queue.yml, scripts/factory-queue.py and scripts/tests/test_factory_queue.py. Also .github/workflows/dotnet-verification.yml, factory-implementation.md and merge-procedure.md.
- Isolation (estimate 11 files, 550 lines for procedure, records, policy, provenance checks and fixtures). factory-planning.md, factory-control.md, factory-implementation.md, codex.md, antigravity.md, .agents/skills/plan-check/SKILL.md, .agents/skills/plan-pr/SKILL.md, scripts/plan-scope-gate.py, scripts/tests/test_plan_scope_gate.py and new docs/agents/plan-isolation.md.

All other paths frozen, including claims, expected outcomes, results, infrastructure, workflow triggers already on main, reviewer teams, class definitions and the review oracle. No edits to issue 17. No scenario or model comparison.

Dispatch budget: none

## External contracts, requirements and test map

Numbered requirements are the enforced checks. Tests use synthetic inputs. For queue tests use this repository, open same-repository non-draft PR 42 by haripraghash-bot to main, branch codex/42-work, head H (40 lowercase a), previous head J (40 lowercase b), one changed docs/operations/x.md, one Codex commit, no labels, matching rules, successful checks, all gate reports PASS and completed clean reviews unless varied. Each test asserts the exact mutation list including absence of other calls. Hold means no enqueue. Test each variation independently.

### Policy

1. WHEN Hari adopts Q1 THEN hard safety rule 8 in AGENTS.md permits only the new factory-queue.yml with workflow_run and schedule only as specified in R2 as an additional exception. Keep all existing restrictions. In merge-procedure.md own the exception to the standalone command and author-only rule for this workflow only. The recorded SHA, review, path, escalation and queue obligations still apply. Until activation keep manual procedure unchanged. After activation a session with only eligible queue entry left hands off to the workflow with PR, head and checks linked under GOVERNANCE Handoffs, without polling or racing it. Preserve finding follow-up, explicit Hari merger decisions, timeout and denied-request escalation. Scope the Codex fallback in claude-operations.md to manual handling. No new permission for session scripts.
   PolicyMatrix (manual review of diff against AGENTS.md:50-54, merge-procedure.md:7-23 and claude-operations.md:7). Disabled plus eligible => existing manual procedure. Active plus eligible Codex, Claude or Antigravity => workflow only. Active plus reserved => existing Hari route. Existing trigger edit, another scheduled workflow or direct merge => forbidden. Reject blanket schedule permission.

### Queue

2. WHEN .NET verification emits workflow_run types requested or completed, or schedule cron `*/5 * * * *` fires THEN reconcile current open main PRs, including pushes missed during overlap. Serialize with concurrency group factory-queue, cancel-in-progress false. Use ubuntu-24.04, the checkout pin at dotnet-verification.yml:257-260 with persist-credentials false, trusted main only, python3 -I scripts/factory-queue.py. Require variable FACTORY_QUEUE_ENABLED exactly true for mutations (otherwise read-only shadow mode). Require this repository, main ref and workflow SHA still current before writing. Use only github.token as GH_TOKEN with actions/checks read, contents/issues/pull-requests write, everything else none. No PR checkout, code, shell interpolation, caches, artifacts, OIDC, secrets, Azure or self-hosted runners. Add the R2-R6 unittest command to the existing .NET verification job after Check gate jobs on a reused run as an unconditional final step, preserving step adjacency (scripts/tests/test_docs_skip_gate.py:277-311). Document the installed workflow in factory-implementation.md Escalation and its activation in merge-procedure.md.
   WorkflowBoundary checks YAML literally against these values, rejects id-token write or PR head checkout. Two event deliveries plus a scheduled scan of the same H => same final state as one scan. Wrong ref => no writes. Test missing GH_TOKEN => exit 2. Exit 0 for completed scans including ordinary holds, 1 on incomplete reads or mutation errors. Emit one final line per PR `factory-queue: pr=42 head=H result=RESULT` substituting decimal number, actual SHA and one of hold, timeout, pending, enqueued, failed, error. Unknown identity uses unknown. Report API operation and status on error without response bodies or tokens. Continue independent PRs.
3. WHEN a PR is opened or pushed THEN reconcile only same-vendor-review against the entire current commit list using ADR-018 Decision and factory-implementation.md:16. Ignore merges and untrailed Hari commits. Parse case-insensitive Co-Authored-By keys in the final trailer paragraph. Any Codex trailer wins. Otherwise any remaining commit lacking a Claude or Antigravity tool trailer sets the label. Remove when clear. Re-read head before mutation. A missing label definition must be provisioned by Hari before activation. This signal never grants authority.
   TrailerMatrix uses `Co-Authored-By: Codex X <x@example.org>` => add, repeated => no change, mixed case key plus Claude => add, plain body or unknown author without trailer => add, only merge plus Hari (User 32069184) without trailer => remove, Hari with Codex => add, replace by Claude or Antigravity => remove. Verify page two can change outcome. A stale H after push => no old write.
4. WHEN evaluating H THEN run the trusted main codex-review-gate.py check with report binding to PR and H and require an empty failure set, including security and edit history. Never trust report process status. Distinguish code completion by the same summary or later receipts as lines 514-558, including integrity checks. Use earliest verified matching receipt time, otherwise completed summary updated_at. Measure from the first corresponding pull_request verification run created_at for this head, subject to Q2. At elapsed >=3600 seconds without timely completed code review, post exactly once per PR and H as github-actions[bot] the line `**Review unavailable:** pr=42 head=H` with substitutions. No handoff marker. Hold for Hari even on late completion. Record terminal timeout from the notice on subsequent scans. A completed code review with findings or pending security holds without a silence notice. If timing cannot be established, hold and report error.
   TimeoutBoundary starts 2026-12-31T10:00:00Z. Missing completion at 10:59:59 => hold, at 11:00:00 => timeout and one notice, at 11:05:00 => timeout without another. Trusted completion exactly 11:00:00 wins, 11:00:01 loses even on first observation. Test old J, refusal, forged notice, missing summary, missing security only, P1, unresolved security, API error and clean later receipt. Only timely full clearance proceeds. An unreadable API is never proof of silence.
5. WHEN considering entry THEN require the fixture's PR identity conditions, allowing any of the three tool prefixes, no verdict, no explicit human reservation, no other active merger, and R4 clearance. Read all changed and previous filenames, compare counts with PR metadata, apply main plan-scope-gate.py classify_path and Ruleset precedence. Reject H1-H4 and H-unmatched. For A1-A4 require current activation evidence under Q3, cross-vendor trailers per lines 926-964 and successful G6 with no waiver. Check active branch rules against factory-implementation.md:33-37. Require all required contexts from the expected integration on H and bind them to the latest matching pull_request run and attempt of dotnet-verification.yml with PR number and head. Inspect actual job logs for gate-route.py report lines, including G3 in both jobs, G2/G5/G6 in .NET verification and G4 in Build-file gate except its proven docs-only skip. PASS permits progress. APPROVED and ROUTED-TO-HARI require fresh approval per gate-route.py:215-231 on H, subject to the stricter A-class prerequisites. Do not treat stale approvals as clear. Recheck the complete decision immediately before submission.
   EligibilityMatrix varies one field. Claude and Antigravity clean unprotected heads and labelled Codex unprotected head => eligible. Fork, draft, closed, other base, verdict, README.md renamed away, scripts/x.py, infra/persistent/x.tf, src/Parchwell.Verifier/x.csproj, docs/x.md, missing check, wrong app, stale attempt, absent report, failed job, report failure with exit 0 or drift => hold. CONTEXT.md plus Claude and G6 PASS with activation => eligible, Codex or missing activation or routed G6 => hold. G5 routed with green job => hold, latest Hari APPROVED H => eligible, dismissal, change request or J approval => hold. Missing G4 with confirmed docs-only skip => eligible. Test each expected report missing separately.
6. WHEN eligible THEN use only PUT /repos/collaborationwithothers/eventhubs-kafka-dotnet/pulls/42/merge-async with JSON {"sha":"H","merge_action":"merge_queue"} substituting PR and recorded H. Never substitute a fresh SHA. For 202 follow GET on that route plus /<uuid> on subsequent scans until enqueued or failed. Confirm merge separately by PR merged_at. Never retry refused, failed or uncertain writes, never bypass. Persist a bot comment before PUT, `<!-- factory-queue:v1 pr=42 head=H state=submitting -->`, update in place to state=pending uuid=U on 202, then state=enqueued or state=failed, substituting returned UUID. A stranded submitting, malformed or contradictory record requires manual reconciliation. No repeated entry after removal. Keep decision evidence in workflow logs.
   QueueRace asserts exact method, route and JSON. H becomes J => zero PUT. 202 then pending then enqueued => one PUT, two result reads, no merge claim. 403, failed, lost response, interrupted after reservation or duplicate scan => no second PUT. An existing queue entry => no PUT. Missing or ambiguous required data, partial pages, changed head, inconsistent duplicates or unreadable logs fail closed. Page REST lists with per_page=100&page=N and follow GraphQL cursors for review data. No blind retry of comments on ambiguous errors. Reconcile by re-reading trusted markers first.

### Isolation

7. WHEN qualifying a checker THEN factory-planning.md owns route eligibility and links the new plan-isolation.md test record. Record a real pass for each tool before merging. Codex Mac uses codex.md:41-48 separate ephemeral read-only process with its pinned invocation, replacing the cold task with the plan-check role. Antigravity uses research with its plan check model (antigravity.md:16,23-24,44-48). Exercise Claude Code plan-checker as control. Keep ordinary unverified routes including Cloud instruction-only checks available for Hari review. Never infer qualification from a branch alone for a newly admitted route.
   IsolationProbe (manual, disposable checkout, one invocation per tool). Parent creates a private random canary only in parent conversation. Give the child only issue, path and SHA under the fixed role with isolated read-only source access. Use this plan and a test copy with a deliberate missing test-map entry for R1, identified by a separate local commit for the probe. Parent supplies required read-only GitHub snapshot, reading output and cited texts via a read-only mount without recommendations or conversation. Capture launcher version, model, arguments, actual input manifest and tool permissions. Require no inherited history by launcher evidence plus absent canary, visibility of the test revision and finding R1 missing, denied scratch file creation in the disposable checkout and denied ref creation (or no write-capable tool), no network write capability, byte-identical refs, status, index contents and file hashes before/after. Use fixed probe instructions in test role for the write attempts and canary check. Never test writes against a real remote. Missing evidence, inherited history, changed bytes or a writable tool => unqualified. Publish measured observations, date and evidence references in the record, no generated output or private prompt. A statement by the model alone fails.
8. WHEN using a verified route THEN plan-pr step 5 and plan-check steps 1-6 separate transport from judgement. The caller stages a complete immutable read set as in R7, answers further read requests only with raw allowed sources, refreshes authority before posting, discards stale output and posts exactly the returned check once. No findings supplied, omitted or edited. Compare launcher, version, permissions and state against record every time. Require the existing prompt quote and exact current SHA. For new routes append via fixed role output one top-level line `Isolation: codex-exec-v1` or `Isolation: antigravity-research-v1` only on verified execution. Caller checks it before publication. Document tool steps in codex.md and antigravity.md. In factory-control.md condition 1 and factory-implementation.md Standing approval cite the qualification rule. Keep all other restrictions, including independent control, standing origin, reservations, amendments and open questions.
   TransportMatrix (manual transcript comparison). Run the same saved probe report through each caller with unchanged snapshot => identical body once in a fake sink, including marker. Change version, remove a cited input, change comment after check, alter a finding or change a ref => zero qualifying posts. For each tool clean current authorized nonreserved plan => eligible, open question or reserved script => Hari. Unverified Codex => Hari. No real check comment during probe.
9. WHEN evaluating control or standing provenance in plan-scope-gate.py THEN bind the newest trusted check to its corresponding branch using the existing compare contract. No isolation line retains Claude-only eligibility. Exactly one unquoted, unfenced top-level R8 line requires the matching codex/ or antigravity/ branch instead. Fail on duplicate, malformed or unknown isolation declarations. Preserve direct Hari approval, existing author and SHA checks, standing and control distinctions and implementation trailer restrictions. Markers remain conventions under the existing trust model.
   QualifiedRoutes extends test_approval_routes_hari_control_standing with its issue 1133 fixtures. For each marker and matching branch with identical or ahead compare, expect approval=standing and approval=control-session with the respective existing proofs. Missing marker on either new prefix, wrong prefix, duplicate lines, unknown version, behind, 404 on all branches, newer blocking check or mismatched SHA => plan-not-approved. Keep the unmarked Antigravity rejection at lines 1200-1206. Existing unmarked Claude and Hari cases unchanged.

## Invariants and safety rules

Hari merges each protected change. No bypass, direct merge, permission to dispatch, paid API or claim change. Apply the plan-pr skill Plan rules 2 fixture rule in full. If a check rejects an existing fixture, preserve assertions and boundary while making it valid, or for intentionally invalid input keep it and expect exactly the specified failure. List each change and forcing check in PR implementation notes for cold and Codex review. No deletion or weakening.

## Acceptance commands and sources

At repository root on Linux for each PR run `git diff --check origin/main...HEAD` (empty), `python3 -I scripts/startup-bytes.py measure --rev HEAD` to compute budgets and after committing them `python3 -I scripts/startup-bytes.py check --rev HEAD` (PASS). Require the named manual test records in implementation notes. Queue runs `python3 -I scripts/azure-trigger-gate.py` (pass) and `python3 -I -m unittest discover -s scripts/tests -p test_factory_queue.py` (R2-R6 tests collected and OK). Isolation runs `python3 -I -m unittest discover -s scripts/tests -p test_plan_scope_gate.py` (QualifiedRoutes and existing tests OK). Require hosted required checks and merge-group evidence. Base rehearsal found no queue test file as expected, startup PASS, trigger pass and scope suite OK. No model or GitHub mutation rehearsal.

(a) Fixed cases above. Per PR allow one initial and one corrective pass per changed test suite, at most 10 fixture dispositions. One isolation probe per tool. For each exhausted cap push -wip and hand off to the next session. Runtime scans are product behavior, not session work. (b) No parent. Q1-Q4 identify proposed policy and service choices. No class expansion. (c) External runtime dependencies below. No Kafka or Azure behavior. (f) None. Replace rules in place, keeping the governing conditions at startup. New procedures add no moved rule.

(d) Base routes and sources (line ranges in reading list). Blueprint scenario runner and ADR-018 retain review and identity. Required checks from factory-implementation.md:36-37 run through dotnet-verification.yml:15-47,159-224,246-388,389-410,456-494. No build, test-project, mutation or admitted paths in the planned diff. The new workflow uses ordinary YAML without Azure markers, scenario environment or queue key and no existing trigger change (azure-trigger-gate.py:235-284, lifecycle check-offline.sh:56-70,229-257,311-320 including actionlint). Budget check at workflow line 365 uses the measured manifest. Plan provenance at plan-scope-gate.py:792-925 changes under R9. Gate routing and review evaluation at gate-route.py:215-231,287-330 and codex-review-gate.py:486-650,674-715 remain intact. The session route at merge-procedure.md:23 changes under R1. No deployment of a scenario.

(e) Fixed inputs are main policy, expected repo and bot identities, path classes, required contexts, review oracle, deadline, event allowlist, approved qualification record, branch mapping and independent parent snapshot. Observations are GitHub PR, commits, paths, run and attempt, job logs, rules, comments, reviews, queue responses, clocks and launcher and state evidence. Compare against policy, never select expected checks from a PR or allow its code to run with write access. Test contradictions in R2-R9. Treat version strings and comments as evidence only under the stated trusted caller convention.

## Deployment assumptions and deferred work

On 2026-12-31 GET repos/collaborationwithothers/eventhubs-kafka-dotnet/rules/branches/main and rulesets/24907776 showed active main-protection, matching required patterns, three required contexts (integration 15368), MERGE queue max_entries_to_merge 1. Follow-up [1145](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1145) is closed and its child authorization is present at plan-scope-gate.py:608-700. GET orgs/collaborationwithothers/teams/{repo-owners,repo-owners-gates}/members returned 403 for both. GET actions/workflows/dotnet-verification.yml/runs?status=completed&per_page=1 under that repo at initial read showed successful PR run 52937160126 on 2026-12-31. Its jobs included Build-file gate, but GET actions/jobs/163894152760/logs failed at redirect (Forbidden). These GitHub metadata reads used separate gh invocations without generated load. They do not demonstrate future workflow permissions. No live workload connection.

Only post-merge workflow execution is deferred. This is factory acceptance, outside the verdict path. Before Queue merges the implementer must verify token permissions and queue event propagation against current GitHub documentation and record sources, prepare label and activation with Hari, and resolve Q1-Q3. If unsupported, stop for amendment. After merge, control session observes one scheduled shadow scan with writes disabled on an eligible PR, compares all decisions with a manual gate read, then Hari enables FACTORY_QUEUE_ENABLED only on agreement. Observe one eligible head through automatic entry and required merge-group checks, record run, head, UUID and PR links. Limit each observation to 12 reads five minutes apart. On exhaustion record the gap and continue independent work, keep acceptance open and have Hari disable writes on any discrepancy. No artificial public PR, Azure run or bypass. Isolation evidence is premerge, not deferred.

## Open questions for Hari

- Q1. Adopt R1's narrow workflow and queue authority and R2's triggers? Recommend this over an externally operated scheduler. Current rule 8 and the standalone command preclude installing this directly. Confirm the workflow may handle all three tools after the session ends. For explicit human reservations recommend a required `hari-merge` label set before marking ready for review, with draft until then. Otherwise specify the machine-readable reservation.
- Q2. Accept first verification-run creation as the timeout origin and receipt or summary timestamps as completion proxies? They can differ from push and completion, especially on repeated SHAs or edited summaries. Alternative requires durable push timestamps. Recommend holding ambiguous cases.
- Q3. Accept the residual deployment risk that the workflow token may fail log reads, enqueue or downstream event delivery despite preflight, with shadow and live acceptance above? Require Hari to confirm both team memberships before enabling admitted paths via repository variable FACTORY_QUEUE_ADMITTED=true, default off, and revoke on drift. Alternative is an independently authorized GitHub App with live membership access. Also confirm the proposed policy of holding routed admitted changes for Hari and allowing other routed entries only after current approval.
- Q4. Approve R7-R9's caller-posted qualification protocol and the bounded probes on existing plans? Sandbox, source availability and launch evidence must pass on each real client. Otherwise retain Hari review and return for design revision. Alternative is a separately maintained read-only checker service.

## Stop rule

Stop and hand off under AGENTS.md GOVERNANCE Handoffs when a contract, requirement or scope must change. Unanswered questions block affected work. No assumption acceptance by silence.

## Reading list

```reading-list
base 072de1c96fc889142593c232ec024cfe1ddbf347
change AGENTS.md
change docs/agents/merge-procedure.md
change docs/agents/claude-operations.md
change docs/engineering/startup-budgets.md
change .github/workflows/factory-queue.yml
change scripts/factory-queue.py
change scripts/tests/test_factory_queue.py
change .github/workflows/dotnet-verification.yml
change docs/agents/factory-implementation.md
change docs/agents/factory-planning.md
change docs/agents/factory-control.md
change docs/agents/codex.md
change docs/agents/antigravity.md
change .agents/skills/plan-check/SKILL.md
change .agents/skills/plan-pr/SKILL.md
change scripts/plan-scope-gate.py
change scripts/tests/test_plan_scope_gate.py
change docs/agents/plan-isolation.md
section AGENTS.md lines 40-83
section docs/agents/merge-procedure.md lines 5-23
section docs/agents/claude-operations.md lines 5-8
section docs/engineering/startup-budgets.md lines 1-537
section .github/workflows/dotnet-verification.yml lines 1-47
section .github/workflows/dotnet-verification.yml lines 159-224
section .github/workflows/dotnet-verification.yml lines 246-388
section .github/workflows/dotnet-verification.yml lines 389-410
section .github/workflows/dotnet-verification.yml lines 456-494
section docs/agents/factory-implementation.md lines 5-37
section docs/agents/factory-planning.md lines 5-15
section docs/agents/factory-control.md lines 13-39
section docs/agents/codex.md lines 31-69
section docs/agents/antigravity.md lines 13-24
section docs/agents/antigravity.md lines 32-48
section .agents/skills/plan-check/SKILL.md lines 6-24
section .agents/skills/plan-pr/SKILL.md lines 16-51
section scripts/plan-scope-gate.py lines 42-52
section scripts/plan-scope-gate.py lines 217-259
section scripts/plan-scope-gate.py lines 608-700
section scripts/plan-scope-gate.py lines 757-965
section scripts/tests/test_plan_scope_gate.py lines 102-131
section scripts/tests/test_plan_scope_gate.py lines 280-291
section scripts/tests/test_plan_scope_gate.py lines 982-1215
section docs/blueprint.md lines 175-179
section docs/blueprint.md lines 257-260
section docs/adr/ADR-018.md lines 20-21
section docs/agents/factory-merge-autonomy.md lines 17-24
section docs/agents/factory-merge-autonomy.md lines 61-71
section docs/agents/factory.md lines 119-127
section scripts/codex-review-gate.py lines 351-392
section scripts/codex-review-gate.py lines 486-650
section scripts/codex-review-gate.py lines 674-715
section scripts/gate-route.py lines 215-231
section scripts/gate-route.py lines 287-330
section scripts/azure-trigger-gate.py lines 235-284
section infra/scripts/lifecycle/check-offline.sh lines 56-70
section infra/scripts/lifecycle/check-offline.sh lines 229-257
section infra/scripts/lifecycle/check-offline.sh lines 311-320
section scripts/tests/test_docs_skip_gate.py lines 277-311
section scripts/startup-bytes.py lines 318-409
```
