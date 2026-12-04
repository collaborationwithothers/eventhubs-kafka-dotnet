# Authority catch-up and session usage contract-grade plan

This plan proposes a mechanical issue-reading helper and a session usage collector. The helper reports evidence; the reading session still decides authority and selects a plan. The collector must measure model steps, user requests and tokens for Claude, Codex and Antigravity in local and cloud environments, with main-agent, subagent and combined totals. Native source mappings remain unqualified; this revision records the agreed requirements without claiming that all environments can already supply them.

Revision: R11. Date: 2026-12-04.

Base `main`: `e59c6641598022e9530733a679f4a6cc8c275a91`.

Current-main compatibility note: R10 read `76ed8fb280771ce95ebf54aebd2e6995df430860`; R11 refreshed to `7b92bd38d2cbf1ec66336bcaa5fcec9ebe9bbfef`. The role-file split leaves the planned helper insertion points and measurement paragraph in `factory.md`. Current Authority reads additionally selects the control-session check-cap-extension marker; the base-pinned helper contract below does not yet handle that marker. The later stacked-branch continuation also selects a specifically matched handoff. These are compatibility items for the future checked helper design revision, not amendments silently introduced by this evidence-only revision. [Authority selection](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/7b92bd38d2cbf1ec66336bcaa5fcec9ebe9bbfef/docs/agents/factory.md#authority-reads), [stacked continuation and authority meaning](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/7b92bd38d2cbf1ec66336bcaa5fcec9ebe9bbfef/docs/agents/factory.md#item-lifecycle).

Plan branch: `codex/682-plan`. Set name: `Authority catch-up and session usage`.

## Goal and authority

Reduce repeated mechanical issue reads without losing required evidence. Establish a bounded measurement before adopting the helper; claim no saving from its existence or from synthetic tests.

Authority, in creation order:

1. [Issue 682](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682), body read at `updated_at=2026-12-04T07:12:03Z`, proposes Parts A and B and leaves session access and credit interpretation open.
2. [Collector permission](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7404363108), created `2026-12-04T07:11:05Z`, records Hari's permission for this collector only. It requires the factory's measurement paragraph to change. It does not authorize the elapsed-time collector proposed elsewhere.
3. The [tool comment](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7404383285) names Codex. It is not a decision or plan approval. The label event was `2026-12-04T07:11:50Z`; the tool comment was created `2026-12-04T07:12:03Z`. Implementation must resolve that ordering under the existing assignment rule; this planning session claims no implementation assignment.

4. [Remove costs; require turns](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7404813746) removes cost fields and cost-based acceptance from this item and rejects the token-only fallback.
5. [Required environments](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7404828340) requires Claude, Codex and Antigravity, each local and cloud. No environment is optional.
6. [Accepted metric definitions](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7404898685) defines a turn as one model response, counts user requests separately, retains tokens and requires main-agent, subagent and combined totals.

7. [Delivery split decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7405355952) accepts the proposed collector-first, helper-second delivery for this tracker item. Baseline and next-item sequencing remain intact; this is not implementation approval.

R3 recorded that decision against the unapproved R2 plan and its [check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7405114913). The candidate remains the whole issue and its two-component set. R3 changes only decision status and references: the proposed sequence, scope, contracts, gates, policy values, safety properties, tests and acceptance are unchanged. It therefore retains the R2 check under factory Item lifecycle step 1. Q3 is resolved by the decision; Q1, Q2 and Q4 remain open. The user explicitly requested this planning session. No child issue is created here.

R4 adds source inspection, a bounded native Codex sample and an offline Claude capture probe. It corrects the earlier implication that finding an existing export is the only investigation route. The adapter contracts, implementation gate, allowed implementation files and runtime permissions remain unchanged. The prospective mechanisms below are evidence-backed candidates, not newly authorized acquisition or qualified adapters. R4 retains the R2 check under Item lifecycle step 1; it resolves none of Q1, Q2 or Q4 and adds no new question.

R5 adds a completed native Claude qualification probe, version-pinned Codex hook findings and an authorized read-only exchange with an existing Antigravity cloud session. These are evidence/status updates only. No adapter is declared fully qualified, no question is resolved, and no implementation contract, scope, gate, policy or permission is changed. The R2 check remains applicable under Item lifecycle step 1. The Antigravity evidence adds a concrete interface gap in the inspected hosted runtime to Q1; asking Hari to locate an unspecified export is no longer a useful continuation.

R6 records native Codex and Antigravity local probes, and the authorized read-only checks of the existing Claude and Codex cloud chats. All three local probes now have measured main/child response and token comparisons. Claude cloud exposes a useful main-loop source, with unresolved auxiliary usage and input provenance. The inspected Codex and Antigravity cloud chats expose no verified source for the required generation/token records. These are evidence updates, not new adapter contracts or acquisition permissions. The R2 check remains applicable; the same implementation scope, requirements and gates remain. No new question or implementation approval is inferred from permission to inspect the cloud chats.

R7 adds the subsequent Antigravity remote-client inspection and Hari's requested independent comparison of existing observability platforms. It corrects the earlier implication that the agent-side interfaces exhaust the available client surfaces. The native CLI opened the existing hosted conversation using the hosted identifier from the app's cross-device link. It displayed rounded token labels, but its documented status interface did not supply exact request usage or an existing transcript. The platform comparison records reusable candidates, without adopting a backend, adding a service or changing the native adapter contracts or implementation scope. The R2 check remains applicable.

R8 replaces the narrow platform shortlist with a broader primary-source comparison. It establishes documented prospective Claude/Codex cloud OTel routes separately from the earlier retrospective inspection limits, and distinguishes Antigravity SDK support from native hosted export. Existing Grafana, Braintrust and Trajectory integrations now lead the conditional shortlist. This revises research evidence and recommendations only; no backend is adopted, no implementation contract or permission changes, and Q1 remains unqualified. The R2 check remains applicable.

R9 records Hari's actual-product testing instruction and the executed comparison below. It supersedes the documentation-only Grafana-first ranking with measured gaps and no full-six-environment winner. These are evidence and recommendation corrections only: no backend is adopted, no native input contract is qualified, and the implementation scope, gates, permissions and open questions remain unchanged. The R2 check remains applicable.

R10 records the [hosted-export investigation and factory learning goal](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7414469718), subsequent access findings, and Hari's account clarification. It updates evidence and identifies an unmet design requirement. It does not add a feedback implementation contract or claim the proposed collector satisfies that goal. The unchanged collector/helper contracts retain the R2 check; a future design revision covering source mappings, current-main compatibility and the feedback loop needs a fresh check. Implementation remains blocked.

R11 records actual personal-Claude hosted export, a supported Codex hosted activity export and its local Grafana readback test, and further native Antigravity remote-client inspection. It supersedes the earlier untested status for Claude's VM-local receiver. No backend is adopted, no source is declared fully qualified, and no collector/helper contract, implementation scope or gate changes. The R2 check remains applicable to those unchanged proposals; it does not qualify the new acquisition evidence or a feedback implementation.

The [measurement-method issue](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/331), [ordering-gap issue](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/87), and [efficiency tracker](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687) are context, not automatically adopted decisions on this issue. Their unresolved interactions are listed below. This plan does not change the scenario inventory, any experiment or any verdict.

## Ordered scope and dependencies

Two components need separate implementation and review. Hari accepted the proposed split in the delivery split decision above. Both pull requests belong to the same tracker item, with no next tracker item between them; required before/after measurement remains in place.

| Order | Pull request | Allowed files | Prerequisite |
|---|---|---|---|
| 1 | Session usage collector | New `scripts/session-usage.py`; new `scripts/tests/test_session_usage.py`; `docs/agents/factory.md`, only its closing Item lifecycle measurement paragraph | Q1 native mappings qualified; Q2 baseline selection settled; tool assignment settled |
| 2 | Mechanical issue catch-up | New `scripts/issue-context.py`; new `scripts/tests/test_issue_context.py`; `docs/agents/factory.md`, only Authority reads and Decision log helper pointers | Collector merged and bounded pre-helper baseline preserved; delivery split accepted by the recorded decision |

Both pull requests leave `scripts/decision-log.py` and its tests intact. The new helper extends the capability without replacing the existing confirmation authority or changing its command. Internal reuse of its transport functions is permitted; its login-only classification must not substitute for the new helper's trust marking. Private code organization is the implementer's choice within the allowed files.

All other paths must remain unchanged, including AGENTS.md, skills, workflows, hooks, timeline scripts, package manifests, `src/`, `tests/`, `infra/`, `scenarios/`, `results/`, and historical item state files. The new Python tests live under `scripts/tests/`, not the .NET `tests/` directory. No dependency or service is added. Supporting collection from Antigravity does not assign it implementation or review authority in this repository. Only the plan file is committed by this planning session.

Size estimates dated 2026-12-04, based on the existing decision log, its CLI tests and the proposed normalization and six source adapters below: collector, 900-1,600 changed lines across 3 files; issue helper, 650-1,050 changed lines across 3 files. These are estimates, not limits or measured implementation sizes. The repeated factory path is intentionally changed in disjoint sections.

## Common invariants and safety

- Apply AGENTS.md GOVERNANCE and docs/agents/factory.md Authority reads and Item lifecycle. No new authority, approval, workflow dispatch, merge permission or accepted risk arises from script output or exit status.
- Use Python's standard library and `gh api` argument vectors. No shell interpolation of issue content. No GraphQL, `--paginate`, credentials, network access for the collector, or downloaded executable content.
- Fixture data is synthetic and labelled synthetic in tests. Runtime output, snapshots, raw transcripts and baseline reports stay outside the repository. Do not put prompt bodies, credentials or local transcript paths into public evidence.
- When an existing fixture is rejected by a new check, either change the fixture while retaining every assertion and its boundary, or retain deliberately invalid input and change expected values to exactly the new check's result. Never remove a case, loosen an assertion or alter a check. List each change and the forcing check in the implementation notes for cold and hosted review.
- Required checks and Hari-only merges remain those in AGENTS.md and docs/agents/pull-requests.md. Generated helper output never substitutes for a cited GitHub comment or current repository source.

## Pull request 2: mechanical issue catch-up

### External contracts

CLI, with option abbreviation disabled:

```text
python3 scripts/issue-context.py catchup --issue N --role ROLE [--snapshot ABS] [--read-comment ID ...] [--authority-comment ID ...] [--parent N ...] [--linked-decision ID ...]
python3 scripts/issue-context.py refresh --snapshot ABS [--read-comment ID ...] [--authority-comment ID ...] [--parent N ...] [--linked-decision ID ...]
```

`ROLE` is exactly `planning`, `plan-check`, `implementation` or `control`. Issue/comment numbers are positive decimal integers. Repeated IDs are deduplicated. The repository is fixed to `collaborationwithothers/eventhubs-kafka-dotnet`. `catchup` without `--snapshot` creates a uniquely named file in the system temporary directory and prints the absolute path. Explicit paths and generated paths must resolve outside every worktree of this repository. Refuse a symlink target, an existing catchup target, or a missing parent directory. Refresh updates only its validated existing snapshot, by atomic replacement after all reads succeed.

`--read-comment` supplies the session's selected plan/check/item-plan or continuation bodies. `--authority-comment` records which already-read candidates the session actually treated as authority; it implies reading that comment. `--linked-decision` supplies adopted linked decision IDs, including nested adoptions found during reading. These are explicit session declarations, never automated adoption. IDs must belong to already fetched root/parent comments or same-repository linked comment candidates. Unknown or marked IDs are refused. In refresh, declarations are added to retained declarations; deleted or now-marked records are removed and reported. `--parent` supplies an explicit complete parent set when present, replacing the old set on refresh. Without it, retain previously declared parents and report any body change for the session to reconsider. Initial child-parent discovery is a visible session obligation; no success output claims that a session-supplied parent set is semantically complete.

Output is one JSON object on stdout, UTF-8, terminated by a newline. Object key order and whitespace are not contractual. Its exact top-level keys are:

```json
{
  "version": 1,
  "complete": true,
  "repository": "collaborationwithothers/eventhubs-kafka-dotnet",
  "issue": 682,
  "role": "planning",
  "snapshot": "/absolute/path.json",
  "issues": [],
  "comments": [],
  "events": [],
  "candidates": [],
  "reads": [],
  "confirmations": [],
  "changes": [],
  "reread_authority": false,
  "notice": "Evidence only. The session decides authority, adoption, approval and candidate selection."
}
```

Array contracts:

- `issues`: `{number, updated_at, user, author_association, trust, body, html_url}`. `user` has `{login,id,type}`. `trust` is `trusted`, `untrusted` or `review-input`. Issue bodies are provided as data with this marking, never silently promoted to authority.
- `comments`: full metadata inventory of root, parent and explicitly fetched linked comments, `{issue,id,created_at,updated_at,user,author_association,trust,html_url}`. Omit bodies here. Mark missing author metadata `untrusted`; retain available metadata with missing values as null. IDs and timestamps required for comparison must be valid or the read is incomplete.
- `events`: `{issue,id,event,created_at,actor,label}` for `labeled` and `unlabeled`, in `(created_at,id)` order. `actor` has `{login,id,type}` or null; `label` is its name. Read every event page, even though other event types are omitted from this array. This is historical evidence, not proof of who was authorized to label.
- `candidates`: `{issue,id,kind,heading,html_url,plan_links,revisions,commit_shas,tool_lines,comment_links}`. `kind` is `decision`, `approval`, `control-decision`, `plan`, `plan-check`, `tool` or `continuation`. A comment can have multiple entries. Extracted fields are arrays of literal matches; zero or multiple values remain visible. Never choose one silently. `plan_links` and `comment_links` contain same-repository URLs; revisions and SHAs are strings; tool lines preserve literal lines mentioning `Codex` or `Claude Code`, case-insensitively.
- `reads`: `{issue,id,reason,body,html_url}`. For issue bodies, use `id:null` and `reason:"issue"`. Other reasons are `authority-candidate`, `selected`, `continuation`, `edited-authority`, `authority-replay` or `linked-candidate`. Bodies preserve exact text. One entry per `(issue,id)` with the first applicable reason in this listed order; all required text remains present.
- `confirmations`: `{id,required,status,reaction_id,reaction_created_at}`. Status is `not-requested`, `confirmed`, `unconfirmed` or `unavailable`; nonapplicable reaction fields are null. `required` means the literal marker is present, not that the helper judged whether a decision requires it. The session still detects a missing marker on a gate-relaxing decision.
- `changes`: `{kind,issue,id}`. Kinds are `issue-edited`, `comment-added`, `comment-edited`, `comment-deleted`, `trust-changed`, `event-added`, `event-deleted`, `reaction-changed`, `parent-added`, `parent-removed`, `linked-edited`, `linked-deleted`. For issue/parent changes `id` is null. An initial read has `changes:[]`; an unchanged refresh also has `changes:[]`, distinguished by the command and existing snapshot.

The version-1 snapshot is `{version,repository,issue,role,parents,read_comment_ids,authority_comment_ids,linked_decision_ids,report}`. `report` is the last complete output object, including metadata and selected bodies. The ID arrays are integer arrays. It is a session-local reading aid, not authority and not portable across repository identities. An absent, corrupt or unknown-version snapshot is an error requiring fresh catchup. Retain authority text read, remove deleted text, and never silently carry forward stale selected bodies.

Exit codes: `0` means all requested reads and the snapshot write completed; it does not mean approved or confirmed. `2` means invalid CLI/snapshot/path/declaration; stdout empty and stderr `issue-context: invalid input`. `3` means incomplete remote read, malformed required response, workload bound or failed snapshot write; stdout empty and stderr `issue-context: incomplete read`. Prior snapshot bytes remain unchanged on either failure. Print no fetched content or credential-bearing subprocess stderr in diagnostics.

### Numbered requirements and enforced checks

1. WHEN catchup or refresh runs, THEN fetch the issue body, full comments, and full events for the root and each declared parent using named-repository REST routes and `per_page=100&page=N`. Continue through a short page, including an empty next page after an exact multiple. Validate collection types, IDs, timestamps and repository identity. Sort evidence by `(created_at,id)`. Do not use `since` as a substitute for full-set comparison.
2. WHEN classifying any body, THEN trust only `OWNER`, `MEMBER` or `COLLABORATOR` association, except the exact ID `199175422` with type `Bot`, which is always marked `review-input`, even if its association would otherwise be trusted. Every other author is `untrusted`. Marked records stay in metadata and cannot supply candidates, selected bodies, adopted links, tool assignments or continuations. A matching login alone never establishes trust.
3. WHEN a trusted first non-empty line starts `## Decision` or `## Approval`, THEN list it as a candidate and print its full body. WHEN it starts `## Control action` and carries the standalone line `Engineering choice: decided by the control session`, THEN do the same as `control-decision`. Recognition is not a judgment that it records Hari's decision. List all revisions of plan headings ending `contract-grade plan`, legacy headings containing `implementation-grade plan`, and `## Plan check` headings. Do not filter a newer plan because it lacks approval. Do not claim legacy eligibility from its wording alone.
4. WHEN role is planning or implementation, THEN print the newest unmarked comment outside decision/approval/plan/plan-check categories as continuation; a control action may therefore be printed with its existing candidate classification. WHEN role is plan-check or control, THEN do not automatically print an ordinary continuation. Print bodies supplied by `--read-comment` only after trust and membership validation. Extract tool candidates for every role, but include their bodies automatically only for implementation. The session must finish its role's reading list; the helper does not fetch plan files or decide which plan/check applies.
5. WHEN a candidate contains same-repository issue-comment links, THEN fetch each unique direct target as metadata. Print a trusted target's full body only if it is a decision/approval/control candidate or explicitly selected. Links in marked bodies are not followed. Do not fetch attachments, archives, code, external URLs or pull-request review URLs. Explicit `--linked-decision` declarations extend the adopted set, including nested adoptions; keep all declared linked metadata refreshed. Cycles are deduplicated. Missing previously present linked targets are deletion evidence only for a confirmed HTTP 404; other failures are incomplete reads.
6. WHEN a trusted candidate carries `Confirmation: thumbs-up required` on its own stripped line, THEN read all reactions each invocation, even if its comment timestamp did not change. A `+1` by case-insensitive `haripraghash` at or after the last edit is confirmed. Earlier, absent or wrong-user reactions are unconfirmed. Missing reaction timestamp cannot confirm. If multiple qualifying reactions exist choose earliest `(created_at,id)` for display. With no marker report `not-requested`. Preserve the existing `decision-log.py` invocation required by factory Item lifecycle before acting on a decision; this new report is a reading aid.
7. WHEN refreshing, THEN compare the issue metadata, complete comment ID/timestamp/body selections, trust, label-event set and confirmation evidence, including parents and declared links. Emit each applicable change once, ordered by `(issue,id-or-0,kind)`. Reactions can change with unchanged comment timestamps. Refresh selected bodies and preserve verbatim text. A parent-set change is visible and does not adopt parent decisions.
8. WHEN a session-declared authority comment is edited, THEN include its current full body as `edited-authority` even if its heading changed. WHEN it disappears, becomes marked, or ceases its decision/approval/control candidacy, THEN set `reread_authority:true`, remove its authority declaration/text, and print all current unmarked decision and approval candidates and declared adopted decisions as `authority-replay`. A newly marked body is suppressed under the trust rule; report its metadata change. The session recomputes authority and selection. No flag reinstates an earlier decision automatically.
9. WHEN a read cannot be completed, THEN exit nonzero without changing the snapshot or emitting a success-shaped partial brief. Limits are proposed operational bounds: 100 pages per collection, 20 declared parents, 100 unique linked comments and no retries. A full last permitted page is incomplete. Exhaustion action: `push -wip and hand off to the next session` for implementation work; an operating session records the missing authority and uses the existing handoff rule. Limits never authorize skipping evidence.
10. WHEN emitting a complete result, THEN write the external snapshot atomically and emit the matching report. Snapshot output never contains bodies outside the `reads` list. Additional future fields or changed meanings require a new version. No invocation posts comments, changes labels, pushes branches or selects an implementation tool.

### Test map

Every fixture below is synthetic. Tests stub `gh` at the subprocess boundary and assert the requested named routes; no live issue mutation or Azure run is needed.

| Requirements | Named test | Inputs and literal expected result |
|---|---|---|
| 1,9 | `test_pagination_and_failure` | Collections of 0, 99, 100 and 101 entries require respectively 1, 1, 2 and 2 page reads. Empty terminating page gives exit 0. Failed second page, non-array response or full page 100 gives exit 3, empty stdout and unchanged snapshot. |
| 2,3,5 | `test_trust_in_every_category` | Each candidate category with MEMBER, OWNER, COLLABORATOR yields candidates; association NONE with Hari's login yields none. Exact bot ID/type yields `review-input`; same login with another ID and NONE yields `untrusted`; exact ID with type User and NONE yields `untrusted`. Marked bodies/links never enter reads or fetches. |
| 3,4 | `test_candidates_are_not_selection` | Older approved R1/SHA A and newer unapproved R2/SHA B both appear. Two distinct SHA matches remain an array of length 2. No `approved`, `selected_plan` or `assigned_tool` field exists. Legacy heading is retained as candidate only. |
| 3,4 | `test_role_bodies` | Trusted decision 1, plan 2, check 3 and ordinary continuation 4: planning/implementation read decision 1 and continuation 4; plan-check/control read decision 1, not 4. Adding `--read-comment 2` adds exactly plan 2. A newer untrusted continuation 5 never replaces 4. |
| 4 | `test_tool_and_label_order` | Tool comments at `00:00:09Z` and `00:00:11Z`, label applied at `00:00:10Z`, removed then reapplied: output retains both comments and all three events, with literal timestamps; it assigns no tool. Parent tool evidence follows the same rule. |
| 5 | `test_links_are_bounded_evidence` | A links B twice; B links A and C. Initial fetch gets B once; explicit adoption of B and declaration of C gets C once. External URL and attachment cause no request. Target 404 becomes `linked-deleted` only when present in old snapshot; an initially missing selected target or HTTP 403 gives exit 3. |
| 6 | `test_confirmation_boundary` | Edit at `2026-12-04T00:00:10Z`; Hari +1 at seconds 09,10,11 produces `unconfirmed,confirmed,confirmed`. Wrong user, wrong reaction or null timestamp is unconfirmed. Reaction fetch failure gives exit 3. No marker gives `not-requested`. |
| 6,7 | `test_reactions_without_comment_edit` | Add then remove Hari's qualifying reaction with constant comment `updated_at`: each refresh emits `reaction-changed`; status becomes confirmed then unconfirmed. |
| 7,8 | `test_refresh_authority_withdrawal` | Initial authority IDs 1,2; delete 2: `comment-deleted`, `reread_authority:true`, authority declaration `[1]`, full current decision 1 replayed and body 2 absent. Edit 2's heading to ordinary text instead: `comment-edited`, its body printed, replay of decision 1. Change 2 to untrusted: metadata present, body absent, replay true. |
| 7,8 | `test_parents_and_linked_refresh` | Parent 8 decision changes, linked decision 9 changes, root body changes: all changes reported; adding parent 10 includes its body/evidence; removing 8 deletes its saved bodies. No parent adoption field is invented. Previously selected plan body edits are refreshed too. |
| 7,10 | `test_unchanged_refresh` | Two identical complete reads yield `changes:[]`, `reread_authority:false`, equal evidence, refreshed snapshot and exit 0. Empty comments are a valid complete read. |
| 9,10 | `test_snapshot_failures_and_limits` | Corrupt/wrong-version/wrong-repository snapshot, relative or repository path, symlink, existing catchup target and unknown declaration give exit 2. Write failure gives exit 3. Parent counts 19/20 pass and 21 fails; linked counts 99/100 pass and 101 fails. All failures preserve prior bytes. |

### Exact documentation changes

Append this paragraph to factory Authority reads immediately before Reader subagents:

> `scripts/issue-context.py` is an optional mechanical reader for this section. Run `python3 scripts/issue-context.py catchup --issue N --role planning` (or `plan-check`, `implementation`, `control`) and refresh the returned external snapshot with `python3 scripts/issue-context.py refresh --snapshot ABS`. Its `--read-comment`, `--authority-comment`, `--parent` and `--linked-decision` options record the session's reading choices. The helper does not decide authority, adoption, tool assignment or plan selection, and does not replace the role's remaining reads. A complete report means the requested inputs were read, not that an approval exists. Nonzero exit means the helper supplied no complete refresh; use this section's existing missing-read and handoff rules. Read the script's `--help` for its bounded input and output contract. Generated snapshots and reports are not committed.

Append this sentence to the Decision log paragraph, leaving its existing wording and Item lifecycle confirmation requirement unchanged:

> The optional `scripts/issue-context.py` helper in "Authority reads" adds issue metadata, candidates and refresh differences; `scripts/decision-log.py` remains the confirmation report required by "Item lifecycle" step 3 before acting.

### Relationship to the ordering-gap issue

This helper inherits policy from current factory.md. It provides the label-event evidence missing in the tool-assignment finding and exposes all revisions for the session to apply current selection rules. It does not settle approval-after-amendment ordering, standing-approval eligibility or stale-main policy, and must not close issue 87. That issue does not block a read-only evidence helper; it continues to block automation that would act on unresolved approval ordering. This plan binds its own base SHA and requires the implementer to check current-main drift under implement-plan.

## Pull request 1: session usage collector

### Agreed measures

- `model_steps`: one distinct model response generation, including a response requesting tools. A batch of tool calls is one step; stream chunks, reasoning/text blocks and tool outputs within that response are not additional steps. A request that fails before generating any response is not a step. An interrupted generation with identifiable response evidence counts once and retains an incomplete session status with `source_incomplete`. Retries with distinct generated responses count separately; duplicate delivery of one response does not.
- `user_requests`: distinct human-origin instructions or steering messages accepted into the session. Tool outputs, system prompts, automatic resumes and parent-agent delegation are not human requests. A human steering message within a running vendor turn is a new user request even when the vendor does not create another native turn. Approval clicks without a new instruction are not requests.
- Tokens: retain input and output counts and any available cached-input, cache-write and reasoning-output breakdowns. Do not infer missing measurements, sum overlapping categories or convert tokens to currency. Tokenization can differ across models; preserving model identity is necessary for interpretation.
- Main agent and every descendant subagent are reported separately. Aggregate only each agent's own work, never add a parent total that already includes its children to the children's totals. Inherited transcript history is not new work by a child. A session record covers the declared whole session, including resumes; missing pre-compaction or pre-resume history makes it incomplete.

The definitions are settled. A provider's field called `turn`, `num_turns`, `step`, `message` or `invocation` is usable only after its mapping to these definitions is verified. Model step boundaries must come from recorded generation identities/boundaries, not tool counts, final-answer count, token thresholds or an agent's self-reported estimate.

### Required source coverage and qualification gate

The collector has six required adapter identifiers: `claude-local`, `claude-cloud`, `codex-local`, `codex-cloud`, `antigravity-local`, `antigravity-cloud`. Local/cloud identifies where the agent executes, not where its model service runs or where its user interface is displayed. A browser remote-controlling a local agent does not prove cloud execution support. Native app/CLI sessions must be covered; a new custom SDK harness alone is not proof of coverage for the user's existing sessions.

This revision pins the common CLI/report contract below. It does **not** invent missing native input schemas. Q1 is a blocking source-qualification task for the planning continuation, before implementation approval. For each adapter, that continuation must add a literal native-input contract, a current source version, the exact retrieval procedure and a native fixture/test map to this plan. It must explain response identity, human-request origin, token scope, parent links, replay/compaction and completeness. A common-format test by itself cannot satisfy this gate. Implementation of the collector cannot begin while any adapter contract remains unresolved.

Current evidence as of 2026-12-04 is summarized below. The investigation that follows gives the measured samples and their limits; partial native delivery is not full qualification.

| Required adapter | Current evidence | Remaining proof |
|---|---|---|
| `claude-local` | Native version 2.1.331 scratch capture matched 4 root and 2 child responses with final token sums. Automated SDK prompts were excluded. | Genuine human steering, auxiliary/retry generations, concurrency/crash recovery and complete retained inventory. |
| `claude-cloud` | Native version 2.1.336 exposes response IDs and tokens. One 5-response main-loop sample reconciled. A fresh personal-account hosted session delivered native usage logs, request spans and one child's token buckets to a VM-local receiver. | Complete response reconciliation, parent linkage, accepted-human provenance, durable retrieval and external backend readback remain unqualified. |
| `codex-local` | Native version 0.171.0-alpha.13 PostModelRequest capture matched 5 root and 2 child response IDs and token records. | Interrupted/retried generations, missing-usage delivery, genuine human steering and complete lifecycle coverage. The scratch binary's file tools failed for a missing companion executable. |
| `codex-cloud` | The supported chat reader exported native turn/activity records and existing descendant links. A derived OTLP conversion works, but has no model-response IDs or token usage. | A supported capture/export route for the hosted model loop. Activity traces do not supply missing model accounting. A separately installed CLI does not instrument that loop. |
| `antigravity-local` | Native CLI 1.5.24 hooks/transcripts matched 4 root and 3 child responses and native token fields; cumulative root output excluded child usage. | Input/cache inclusion, human provenance, interruption/rewind and complete retention. Invocation numbers reset on resume. |
| `antigravity-cloud` | Existing hosted chat reports no required generation/token tool, absent named transcript files and no declared observational hook interface. | A supported hosted export/event route. Local headless output and remote plugin availability alone do not establish one. |

No row is qualified by this planning session. This is absence of established evidence here, not a claim that collection is impossible. Hari's scope requires all six; unavailable environments stay blockers and cannot be silently deferred or labelled supported.

### Source investigation completed on 2026-12-04

This investigation separates existing history from capture in future native sessions. Empty or incomplete retained history does not prove that future capture is impossible. R4 performed no model run. R5 loaded the scratch Claude plugin for bounded native CLI invocations. R6 exercised scratch Codex and Antigravity CLI captures, with two automated instructions and one child in each local probe. Official binaries were downloaded into the scratch directory and verified against their release digests; no global CLI upgrade or plugin installation occurred. Codex's normal hook-review UI recorded trust for the exact session-only capture hook. Antigravity's first-use CLI flow selected its default terminal colours, but the remote attempt was cancelled at its terms screen without accepting it. No credentials, persistent capture definition, production adapter or telemetry endpoint was created. Hari explicitly authorized read-only requests to the named existing cloud chats. These completed investigations do not grant future installation or acquisition permissions through this proposed plan.

**Codex local: a real root and its descendants.** The desktop's supported thread inventory selected one completed repository session. Its native rollout identifies Codex Desktop and CLI `0.171.0-alpha.13`. A read-only query of the local state database followed `thread_spawn_edges` from that root. The measured inventory contains the root and 5 children, with no further descendant edges. All 6 rollout files were present and inside the source bounds. This proves the inventory observed in that database, not universal retention completeness.

The root has 6 human-provenance messages and 6 matching completed `UserMessage` items, but only 4 native `task_started` events. Each child has 0 human-provenance messages. Thus native turn starts undercount the observed human requests. The private schema report distinguishes `user` provenance from `agents_md` and `harness`, rather than treating every user-role record as human.

Own-thread `token_usage_record.payload.response_id` supplies 125 distinct recorded response identities for the root and 56 across its children, 181 combined. Summed `usage` fields give the following measured counters. Input includes cached input; cached input is a subset and must not be added again.

| Scope | Recorded responses with usage | Input tokens | Cached input tokens | Output tokens | Reasoning output tokens |
|---|---:|---:|---:|---:|---:|
| Main | 125 | 14,521,865 | 14,225,664 | 28,518 | 2,299 |
| Descendants | 56 | 3,105,233 | 2,862,720 | 17,380 | 2,454 |
| Combined | 181 | 17,627,098 | 17,088,384 | 45,898 | 4,753 |

These are source-qualification observations, not an efficiency baseline or a complete model-step count. Public Codex source at `586e656b493527bfa27338307f6fc96b1ff8af85` provides a counterexample: its [rollout test](https://github.com/openai/codex/blob/586e656b493527bfa27338307f6fc96b1ff8af85/codex-rs/core/tests/suite/token_usage_rollout.rs#L32) generates 4 responses but expects only 3 usage records. [Recording code](https://github.com/openai/codex/blob/586e656b493527bfa27338307f6fc96b1ff8af85/codex-rs/core/src/session/mod.rs#L6155) emits a response completion independently, then skips the durable usage record when usage is absent. A parser of usage records alone therefore cannot certify complete generation counts. That public source revision is separate from the installed sample version.

The candidate mapping is own `thread_id`, stable `response_id`, per-response `usage`, separately observed human provenance, and the original spawn-edge inventory. Qualification still needs independent response coverage, interruption/replay semantics and source-version tests. [Telemetry source](https://github.com/openai/codex/blob/586e656b493527bfa27338307f6fc96b1ff8af85/codex-rs/otel/src/events/session_telemetry.rs#L1135) also has a generic event and a usage-bearing completion path under the same event name. Counting every event named `response.completed` without correlation is not a validated alternative.

The installed shell CLI reports `0.166.0`, distinct from the sampled Desktop runtime. Version-pinned source confirms that the [0.166.0 hook payload](https://github.com/openai/codex/blob/6ff1e1ca3b30fc8b914720681fcf5fe62e95f856/codex-rs/hooks/src/events/model_request.rs) has status/error/usage but lacks response and request identities. The [0.171.0-alpha.13 payload](https://github.com/openai/codex/blob/581161ab41e643d942e1e1b5f561034060bf18e3/codex-rs/hooks/src/events/model_request.rs#L23-L146) supplies `response_id` independently of optional usage, `request_id`, `attempt_number`, `thread_id`, and a `kind` distinguishing ordinary sampling from foreground/background compaction. Its cancellation constructor sets response identity and usage to null. Therefore this is a concrete capture candidate, including responses without usage; it is not proof of complete interrupted-generation coverage or cloud delivery.

R6 ran the official `0.171.0-alpha.13` macOS binary in a scratch workspace. A session-flag `PostModelRequest` hook wrote only whitelisted identities and numeric usage. The exact hook was reviewed and trusted through the normal `/hooks` UI; no hook-trust bypass was used. For both root and child, every captured completed `response_id` matched an own-thread durable `token_usage_record`, and each token field matched exactly. The native spawn-edge database contained one child of this root.

| Scope | Distinct completed responses | Inclusive input tokens | Cached input tokens | Output tokens | Reasoning output tokens |
|---|---:|---:|---:|---:|---:|
| Main | 5 | 123,640 | 98,176 | 408 | 29 |
| Child | 2 | 63,886 | 56,192 | 131 | 19 |
| Combined | 7 | 187,526 | 154,368 | 539 | 48 |

These are measured probe counters, not an efficiency baseline. Cache-write input was 0 for both agents. Both input prompts were automated. The standalone release binary lacked its companion tool-host executable, so the requested scratch-file reads failed; the model reported that failure. Response capture still matched the saved records, but this is not a successful file-tool fixture. Genuine human steering, interruptions, retries and cloud hook delivery were not tested. The probe reports `complete:false`.

**Codex cloud: the existing hosted chat was checked.** The installed CLI's supported `codex cloud list --limit 1 --json` returned an empty task list, but the desktop connector subsequently found an existing repository cloud chat. Thus the empty CLI list was not an account-wide absence of cloud chats. With Hari's explicit permission, the planning session sent a read-only metadata request to that chat and read its completed reply. It inspected itself and its first existing child, without creating agents or installing capture software.

The cloud agent reported a ready Cloud environment, `CODEX_ENVIRONMENT_ID` and `CODEX_CAAS_SESSION_ID` presence, thread schema version 1 and an installed `codex-cli 0.159.2`. Its runtime bundle reported `26.1007.11041`; the hosted inference-service version was not exposed. These version fields are not interchangeable. The supported thread reader exposes `thread.id`, `turn.id` and item IDs. One complete sampled parent turn had 9 items: 1 user message, 2 agent messages and 6 command executions. None exposed a provider response ID or a grouping of items into model generations. Message or tool-item counts cannot substitute for model steps.

The reported own-source checks found no sessions/archive directory, session index, history JSONL, checked state/log database or hooks file in the configured Codex home. No raw-response/token export tool or top-level hook/export setting was exposed. The parent and child thread records had no per-response input/output/cache/reasoning usage. User items supplied type, ID and content without a durable origin/acceptance field. One `subAgentActivity` start item supplied `agentThreadId` and `agentPath`, and the referenced child's `thread.id` matched. This establishes one parent-child link, not complete descendant retention or usage. The planning session independently read the connector's completed reply and thread schema; the filesystem inventory is the cloud agent's report.

Official [security documentation](https://learn.chatgpt.com/docs/agent-approvals-security#monitor-and-audit-activity) describes cloud telemetry export with collector reachability. [Hooks documentation](https://learn.chatgpt.com/docs/hooks#cloud-orchestration), read again for R6, limits managed cloud hooks to particular enterprise surfaces and marks model-request hooks unsupported under cloud orchestration. It does not establish a usable capture route in this inspected chat. Installing a newer CLI inside its workspace would instrument that separate CLI, not the hosted chat's own model loop. No such substitution was attempted.

**Claude: a typed capture path, offline checks and a native probe.** Installed Claude Code is `2.1.331`. Its [version-pinned declarations](https://github.com/anthropics/claude-code/blob/bd07f2a121a9d16f2b00b209bbdf50c1bc46fb91/mods/types/claude-code.d.ts) expose `prompt.submit` origin and acceptance, `turn.step` input/result, and `agent.spawn` parent/result identities. A mod is a plugin running inside native Claude Code; official [surface coverage](https://code.claude.com/docs/en/plugins/mods/overview#where-mods-run) includes hosted cloud when the plugin reaches that session. This is a stronger candidate than a replacement SDK harness.

A scratch mod was written outside the repository and exercised by `claude plugin test`, which [runs without a model or session](https://code.claude.com/docs/en/plugins/mods/test). The final measured result is 7 tests passed, 0 failed; native static validation passed under its default profile. Directory-submission checks still report missing README and license metadata; this scratch plugin is not prepared for publication. The tests cover prompt-origin/acceptance classification, streamed chunks and tools within one response, missing usage, original spawn versus resume, retained sequence numbering, storage failure without changing the native result, bounded-ledger overflow and interrupted-stream pass-through. These are synthetic handler tests, not provider delivery evidence.

The probe then ran in one native local CLI session using `--plugin-dir` only for its invocations. Two synthetic automated prompts exercised an ordinary response, scratch-file reads and one child. A native command exported whitelisted metadata from the plugin store. A separate network-denied export invocation confirmed retained records across process restart without needing a model call. Independent read-only inspection of the root and child native transcripts deduplicated `message.id` and excluded synthetic notices. Each agent's response count and normalized token sums matched the captured step records:

| Scope | Distinct native responses | Inclusive input tokens | Output tokens | Cached input tokens | Cache-write input tokens |
|---|---:|---:|---:|---:|---:|
| Main | 4 | 40,565 | 978 | 26,949 | 13,608 |
| Child | 2 | 4,139 | 138 | 2,017 | 2,118 |
| Combined | 6 | 44,704 | 1,116 | 28,966 | 15,726 |

These are measured qualification results, not an efficiency baseline. The native model identifier was `claude-opus-5-5`. Both accepted prompts had origin `sdk`; both were automated, so this fixture has zero human requests. No genuine human steering gesture was tested. The export had no recorded storage failure or overflow. It deliberately reports `capture_complete:false`: process-local write serialization does not prove concurrent-process safety, complete retry/auxiliary-generation coverage or crash recovery. The typed probe does not record a reasoning-token breakdown. Original metadata, transcript comparisons and the scratch plugin remain outside git; no prompt bodies or private paths are published.

The candidate native mapping uses accepted `composer` or `bridge` origins for attested human input; `sdk` proves ingress from a host, not human authorship. A step exposes `turnId`, `index`, optional `agentId` and final usage; token categories are explicitly disjoint for input normalization. First successful spawn supplies the original parent edge. Stream/result evidence and token presence are separate. The offline tests prove handler behavior against stubbed native events. The native sample proves local delivery for the observed root and child, not hosted delivery, all descendant lifecycle cases, retries or crash recovery.

[Claude monitoring](https://code.claude.com/docs/en/monitoring-usage) provides a companion source for request/response and agent correlation, including hosted export. Remaining proof includes hosted human-origin classification, generation identity across retries, auxiliary model work, and complete descendant capture. A real cloud version must be pinned independently. The earlier default project-directory inventory had no match for this repository. The new scratch session is separately identified qualification work, not a recovered historical repository session.

**Claude cloud: main-loop accounting is observable, but completeness is not established.** With Hari's explicit permission, the planning session sent a read-only metadata request to the existing repository chat "Agentic workflow optimization", then one bounded accounting clarification. The cloud agent used `get_session`, two pages of `list_events` result records and its one local transcript. It reported transcript/runtime version `2.1.336`, `entrypoint:remote_desktop`, `environment_kind:anthropic_cloud`, `origin:desktop_app` and model `claude-opus-5-5`. The planning session separately inspected the saved `get_session` output in the UI and the numeric-comparison command/output trace. No plugin was installed in the cloud session.

Assistant rows expose `uuid`, `parentUuid`, `requestId` and `message.id`; several content blocks share a response ID. Result records expose `uuid`, `result_index`, `process_turn_index`, `user_message_uuid`, `user_message_uuids` and `internal_anthropic_catchall.begun_message_ids`. The agent reported 80 assistant rows but 40 distinct message IDs and 40 request IDs at the sampled point. Native `num_turns` and begun-response counts differed, including pairs `(15,12)`, `(4,3)` and `(6,5)`. A fixed subtraction cannot repair that native turn counter.

For one closed result, 5 begun-message IDs matched 5 distinct transcript response IDs. Selecting the last usage per ID gave the following exact comparison. Repeated rows of the same ID had unchanged output usage in this bounded sample.

| Source | Uncached input | Cache-write input | Cache-read input | Output | Thinking subset |
|---|---:|---:|---:|---:|---:|
| Final per-response usage sum | 12 | 2,136 | 838,124 | 2,354 | 392 |
| Result `usage` | 12 | 2,136 | 838,124 | 2,354 | 392 |
| `model_usage_since_last_result` | 518 | 2,530 | 1,004,557 | 2,367 | 392 |

The first two sources reconcile for the main loop. The broader model counter does not: it adds usage that the checked response-ID list does not identify. No inspected field attributes that difference to a particular auxiliary request or compaction. Counting it as one extra model generation would be an estimate. The sample also reported `iterations` containing only the last request, so that array is not a complete generation inventory. The richer result fields are explicitly internal, not a documented stable external API. This evidence therefore does not qualify all-model generation/token completeness.

Input provenance has a demonstrated false positive. The cloud transcript marked the planning session's automated metadata request `origin.kind:human`, `turnOrigin:human`, `promptSource:sdk`, the same values reported for Hari's messages. The cloud agent initially called these human requests, then corrected that conclusion after the planning session identified its own automated submission. These native labels alone cannot satisfy the accepted-human metric. An external accepted-input provenance record would need a specified, tested acquisition route; none is approved or fabricated here.

The child-session query and native subagent counters were empty, and transcript rows had `isSidechain:false`. This sample cannot verify child links or own-only versus descendant-inclusive accounting for nonempty trees. The cloud agent reported existing repository hook activity, including a blocked tool call and stop-hook summaries. That is evidence about those hooks, not proof of observational model hooks, complete export on shutdown or persistence after container reclamation. The records are accessible inside the session; a documented external REST export route was not established.

**Antigravity: existing stores and a new local capture.** Installed app metadata reports `2.37.0`. The initial read-only inventory found 0 rows in each checked native `conversation_summaries`, `conversation_parents` and conversation-search table. The checked app, IDE and migration-backup conversation stores were empty; the CLI store was then absent. One project metadata record identifies this repository but supplies no conversation records. This was an inventory before the subsequent scratch CLI probe, not a claim that no local capture can be made.

[Native hooks](https://antigravity.google/docs/hooks/) expose conversation/invocation identifiers and a transcript path, but their documented payload does not supply exact human-message identity or token totals. [Headless output](https://antigravity.google/docs/cli/headless/) supplies cumulative usage and child conversation links, but `num_turns` is user turns and a trajectory step is not a model generation. [Remote Agents](https://antigravity.google/docs/remote-agents/) exclude print mode while supporting separately installed remote plugins. Therefore local print output is not a cloud export, and a ban on local plugins is not proof that remote plugins cannot work.

R6 downloaded CLI `1.5.24` from the official installer manifest and verified the archive's SHA-512. The binary stayed in the scratch directory. A scratch workspace `.agents/hooks.json` captured whitelisted metadata from `SessionStart`, `PreInvocation`, `PostInvocation` and `Stop`. Two automated CLI prompts ran in the same resumed conversation, with one child. A read-only comparison of hook events, native transcripts and stream JSON found:

| Scope | Distinct observed responses | Native `input_tokens` | Native `cache_read_tokens` | `output_tokens` |
|---|---:|---:|---:|---:|
| Main | 4 | 25,739 | 49,484 | 1,094 |
| Child | 3 | 16,029 | 19,095 | 367 |
| Combined | 7 | 41,768 | 68,579 | 1,461 |

The model was `gemini-4-neon-high`. Each agent's `PostInvocation` count matched its native records with `type:PLANNER_RESPONSE` and `source:MODEL`. Root response step indices were `[1,4,8,10]`; child indices were `[1,3,5]`. Other tool-result records also had `source:MODEL`, so that field alone overcounts. Root `agent_response` stream updates, deduplicated at state `DONE` by conversation and step index, matched all four native root response records. The final cumulative result usage matched the root's own sum and excluded the child in this sample. Child links came from the root's emitted `subagent_info.subagents[].conversation_id`.

Two observed traps prevent naive identity/provenance mapping. Root `invocationNum` restarted at 0 on resume. Both automated top-level prompts were stored with source `USER_EXPLICIT`. Thus neither conversation plus invocation number nor that user-source label alone supplies the required unique response/human-input contract. Transcript files were absent at the child's start and first pre-invocation, and present by its first post-invocation; start-time absence alone does not prove a missing completed transcript.

The table deliberately preserves native token categories. Their precise inclusion relationship remains unqualified; it must not be silently converted to the common inclusive input metric. Genuine human steering, interrupted responses, compaction/rewind and full retention were not tested. The probe reports `complete:false`. Its local success does not establish hosted capture. A supported remote CLI resume attempt was cancelled at the first-use terms screen without accepting terms or sending a model request; no result from that route is claimed.

A remote-installed lifecycle plugin was a candidate from the [plugin contract](https://antigravity.google/docs/build-plugins/), but the actual hosted surface needs independent evidence. With Hari's explicit permission, the session sent a read-only qualification request and a same-scope hook clarification to his existing repository cloud conversation, "Improving Agentic Workflow Efficiency". The request prohibited installations, file/settings changes, other-conversation access, new agents, private endpoints and publication of prompt content or monetary fields. The subsequent report is evidence about that inspected session only.

The cloud agent reported no response identity, human-origin, token-usage or hook-registration interface in its available tool declarations. It described `manage_subagents` as an active-direct-child inventory with optional transcript URI and no usage fields; its measured result was empty. The planning session inspected the actual filesystem-check tool trace in the native UI: the runtime-declared logs directory and both `transcript.jsonl` and `transcript_full.jsonl` returned `exists:false`. Thus the documented transcript path did not provide data in this inspected cloud session. The hook follow-up reported that its declared plugins expose skills/CLIs, with no declared invocation lifecycle callback or corresponding authoring documentation. This last statement is the remote agent's report, not an independently inspected implementation of the hosted plugin loader.

The desktop UI inspection found no transcript export in the inspected conversation menu; its Copy submenu offered conversation name, conversation ID and project name. The cloud runtime version was not established. The desktop app version must not be used as a substitute. No remote plugin was created or installed. These observations concern the agent and the inspected UI controls, not every client surface.

R7 continued through the native remote CLI after Hari authorized completing its first-use flow with optional interaction-data sharing disabled. The app's local conversation identifier returned `Conversation Not Found`. Its `Open on phone` action exposed a different hosted identifier; the supported `--remote-agent --conversation` invocation then loaded the same existing cloud conversation. Neither private identifier is published here.

A temporary, session-only [status-line command](https://antigravity.google/docs/cli/statusline/) captured whitelisted metadata. Of 35 observed status records, 17 identified the selected conversation. All selected records had `current_usage:null`; none of their reported transcript paths existed locally. The low-verbosity native history displayed rounded input/output/thinking labels. The read-only `/context` panel explicitly labelled its token figures `Estimated usage (awaiting generation)`. Those values describe retained context and cannot be substituted for exact cumulative model usage. The client version is `1.5.24`; it does not establish the server runtime version.

One attempt to open `/context` was misread by the terminal as the plain message `context` and started generation. The planning session interrupted it, then opened the actual command separately. This unintended submission is recorded rather than described as a purely read-only inspection. No tool execution was observed from it. The CLI was closed, and the temporary status command was not installed persistently. This client route establishes accessible cloud history and displayed usage, but not the required exact generation/token export or human-origin contract.

**Consequence for continuation.** All three local probes produced matching observed root/child generation and token records. Claude cloud produced a reconciled main-loop sample, plus concrete evidence gaps for broader model usage and accepted-human provenance. The inspected Codex and Antigravity cloud sessions expose no verified required generation/token source. A newer CLI launched inside a hosted workspace would measure a different loop and does not close that gap.

The next technical prerequisite is a supported hosted export or event interface, for these actual cloud products, with provider response identities, final own-only token usage, retained parent links and distinguishable accepted input origins. An interface must expose its version and retention/completeness boundary. The precise vendor inquiry is: which supported interface exposes those fields for an existing native hosted chat, including its original descendants and auxiliary model generations, and can the account use it without replacing the hosted agent? A generic usage dashboard, local CLI documentation or an agent's self-reported turn count is insufficient. No such route was found in the inspected Codex or Antigravity cloud surfaces. This is not a task for Hari to locate unspecified logs. It also cannot be resolved by approving guessed schemas. No external support message has been sent.

The current implementation gate remains unchanged: all six literal source contracts and native test maps must be qualified before collector implementation approval. No adapter is silently deferred. The current acquisition-only gaps are recorded so a continuation can evaluate a concrete new supported interface without repeating the completed local probes or the same empty cloud queries.

### Reuse investigation requested by Hari

This broadened research supersedes the earlier Langfuse-first recommendation. Existing platforms and agent integrations can replace substantial custom collection, storage and dashboard work, but no option is established here as providing complete coverage of Claude, Codex and Antigravity across both local clients and vendor-hosted cloud chats.

The preferred sequence is configuration first, an existing integration second, and custom code only for a demonstrated remaining gap. No backend was selected, installed or connected during this research. Adopting a backend changes the design and requires a design amendment; that requirement does not block this comparison.

OpenTelemetry (OTel) is a standard ecosystem for collecting telemetry. Its transport, OpenTelemetry Protocol (OTLP), carries separate traces, logs and metrics signals. Traces describe operations and their parent-child relationships; logs record events; metrics record numerical measurements. Accepting OTLP does not establish that a backend accepts every signal or understands every agent's fields. [OTLP signal definitions](https://opentelemetry.io/docs/specs/otlp/)

A token value stored on a log record is not automatically a token metric on a model span. Braintrust explicitly distinguishes these mappings, including special handling for Claude Code logs. Langfuse explicitly accepts traces but discards metrics and has no logs endpoint. These are concrete reasons to check the producer signal and backend mapping before adding an adapter. [Braintrust mapping](https://docs.braintrust.dev/integrations/sdk-integrations/opentelemetry/attributes#log-records), [Langfuse signal support](https://langfuse.com/faq/all/opentelemetry-logs-metrics-span-links)

#### AI observability backends

The matrix records documented capabilities, not a live integration test. "Not established" means the reviewed sources did not establish the capability; it is not a claim that the capability cannot exist.

| Backend | Existing route with least custom work | Storage and existing views | Material limitations and content handling |
| --- | --- | --- | --- |
| Braintrust | Native Claude Code OTel configuration sends traces and optional logs without a plugin. Existing `bt` integrations cover Claude, Codex and Antigravity. | Managed remote storage or a customer-hosted data plane; session, turn, model, tool and subagent spans. | Native Claude content capture is optional and off by default. The separate transcript plugin captures content and does not redact it locally. Other agents' log usage fields do not automatically receive Claude's special mapping. Generic OTLP metrics ingestion was not established. [Native Claude route](https://docs.braintrust.dev/integrations/developer-tools/claude-code#trace-with-opentelemetry), [three-agent setup](https://docs.braintrust.dev/reference/cli/quickstart#trace-coding-agent-sessions), [endpoints](https://docs.braintrust.dev/integrations/sdk-integrations/opentelemetry/send-traces-and-logs), [plugin handling](https://github.com/braintrustdata/braintrust-claude-plugin#data-handling) |
| Phoenix / Arize | Official `coding-harness-tracing` integrations cover Claude, Codex and Antigravity local clients and export traces to Phoenix or Arize AX. | Phoenix can run on remote self-hosted infrastructure; Arize AX is the managed destination. The Claude integration produces turn, model and tool trees with session IDs and per-model usage. | The Antigravity integration explicitly omits token counts. Claude currently reconstructs only one foreground subagent, not complete nested, background or concurrent trees. Content categories have opt-outs. General OTLP logs and metrics ingestion was not established. [Integration suite](https://github.com/Arize-ai/coding-harness-tracing), [Antigravity limitation](https://github.com/Arize-ai/coding-harness-tracing/blob/main/tracing/antigravity/README.md#limitations), [Claude limitations](https://github.com/Arize-ai/coding-harness-tracing/blob/main/tracing/claude_code/README.md#current-limitations), [self-hosting](https://arize.com/docs/phoenix/self-hosting) |
| LangSmith | Direct OTLP trace ingestion and official tracing plugins for Claude Code and Codex CLI. | Managed, customer-cloud and self-hosted endpoints; conversation threads, nested runs and token attributes. | No official Antigravity coding-client integration was found in the reviewed sources. General logs and metrics ingestion was not established. Plugin secret redaction still leaves prompts and file contents. Claude Platform metadata-only export is documented for Messages API and Managed Agents, not established for Claude Code web chats. [OTLP](https://docs.langchain.com/langsmith/trace-with-opentelemetry), [Claude plugin](https://docs.langchain.com/langsmith/trace-claude-code), [Codex plugin](https://docs.langchain.com/langsmith/trace-with-codex), [Claude Platform scope](https://docs.langchain.com/langsmith/trace-anthropic) |
| Langfuse | Direct OTLP/HTTP trace ingestion and existing Claude/Codex integrations that read transcripts or rollout files. | Managed or self-hosted persistent backend; sessions, traces, model generations and token mappings. | No logs ingestion; metrics are discarded; span links are ignored. Normal parent-child spans are distinct from span links. No official Antigravity integration was found. Standard coding-agent integrations capture conversation content; metadata-only export needs a verified source or integration setting. [Signal support](https://langfuse.com/faq/all/opentelemetry-logs-metrics-span-links), [Claude](https://langfuse.com/integrations/developer-tools/claude-code), [Codex](https://langfuse.com/integrations/developer-tools/codex), [hosting](https://langfuse.com/self-hosting) |
| Opik | Configuration-only Claude Code native trace export using its enhanced-telemetry beta; native Codex trace configuration. | Managed or self-hosted backend; threads, model spans, tools and usage when supplied on supported fields. | General endpoint ingests traces only. Its Codex guide states that prompt text and tokens are on the logs signal, so that route lacks them. A separate Claude AI Spend logs route uploads full raw requests/replies and discards text server-side by default. That is not equivalent to preventing content upload. [Coding-agent routes](https://www.comet.com/docs/opik/integrations/coding-agents), [Claude beta limits](https://www.comet.com/docs/opik/integrations/claude-code#opentelemetry-tracing), [separate logs route](https://www.comet.com/docs/opik/cost-intelligence/install/claude-code-telemetry), [hosting](https://www.comet.com/docs/opik/self-host/overview) |
| W&B Weave | Direct OTLP protobuf trace ingestion; its newer Agents endpoint needs no Weave SDK when the producer already emits suitable spans. | Remote managed storage; legacy endpoints also document dedicated/self-managed deployments. Existing conversation, turn, model-call, tool and usage views. | Agents rendering requires appropriate operation and conversation attributes. Tokens are optional attributes, not recovered from absent data. General logs/metrics ingestion and native capture plugins for all three clients were not established. SDK integrations do not establish native app support. [Agents endpoint and configuration-only setup](https://docs.coreweave.com/products/wandb/weave/guides/tracking/trace-agents-otel), [deployment endpoints and thread mapping](https://docs.coreweave.com/products/wandb/weave/guides/tracking/otel) |

#### General observability options

| Option | Reusable route and remote storage | Important limit |
| --- | --- | --- |
| Grafana Agent Observability | Existing Claude, Codex and Antigravity CLI integrations; remote Grafana Cloud session, generation, token and tool views. Metadata-only forwarding is the default. | Codex and Antigravity integrations are experimental. Codex interrupted turns are omitted and some parent links are missing. Local mode stores full content. Cloud guards send content even in metadata-only mode, so leave them disabled. [Catalogue](https://github.com/grafana/agento11y/blob/main/plugins/README.md), [Antigravity mapping](https://github.com/grafana/agento11y/blob/main/plugins/agy/README.md), [Codex limits](https://github.com/grafana/agento11y/blob/main/plugins/codex/README.md), [content controls](https://grafana.com/docs/grafana-cloud/observe-and-act/agent-observability/get-started/instrument-coding-agents/) |
| Datadog with Trajectory | Existing collector for all three local CLIs and Codex Desktop. Local timeline, remote Datadog, or another OTLP destination. Minimal export retains structural fields and tokens without conversation content. | Antigravity descendants have no parent linkage. Historical synchronization is optional and imported rows are distinct from live metrics. Full local capture remains. [Coverage](https://github.com/datadog-labs/trajectory/blob/main/docs/SUPPORTED-CLIENTS.md), [privacy](https://github.com/datadog-labs/trajectory/blob/main/docs/PRIVACY.md), [publishing](https://github.com/datadog-labs/trajectory/blob/main/docs/PUBLISH.md) |
| SigNoz | Native Claude/Codex configuration recipes, logs/metrics/traces storage and existing dashboards; supplied Antigravity hook exporter. | Its Antigravity recipe has empty token panels, zero-duration events and counts hook events as model calls. Its broad token-absence claim must not override newer native evidence. [Claude](https://signoz.io/docs/claude-code-monitoring/), [Codex](https://signoz.io/docs/codex-monitoring/), [Antigravity](https://signoz.io/docs/antigravity-cli-monitoring/) |
| Elastic | Native Claude OTLP ingestion, remote Elasticsearch and dashboards. | Specialized analysis in the reviewed recipe adds field mappings and pipelines. No ready-made all-three integration established. [Official recipe](https://www.elastic.co/security-labs/blog/claude-code-cowork-monitoring-otel-elastic) |
| Honeycomb | Native Claude logs/metrics recipe and hosted querying. | No ready-made all-three coding-agent tree established. [Official recipe](https://www.honeycomb.io/blog/measuring-claude-code-roi-adoption-honeycomb) |
| New Relic | Native Claude telemetry recipe and hosted AI monitoring. | The richer analysis also uses an internal gateway; native configuration alone does not provide all of it. No all-three integration established. [Official recipe](https://newrelic.com/blog/observability/how-we-cut-claude-code-costs-by-71-with-opentelemetry-and-newrelic) |
| Aspire Dashboard | Generic telemetry inspection with SQLite persistence. | Intended for development and short-term diagnostics; not the durable backend recommendation. [Persistence scope](https://aspire.dev/dashboard/data-persistence/), [deployment guidance](https://aspire.dev/dashboard/telemetry-after-deployment/) |
| CloudWatch Coding Agent Insights | Native Claude/Codex metrics configuration and automatic hosted dashboards. | No Antigravity coverage established; aggregate dashboards do not establish complete traces or agent trees. [Official guide](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/coding-agents-insights.html) |

#### Native local and hosted coverage

These are current documentation findings, not delivery tests against Hari's accounts. Earlier retrospective inspection failures do not disprove prospective export.

| Native environment | Configuration-only OTel status | Evidence and remaining qualification |
| --- | --- | --- |
| Claude Code local | Documented metrics, logs and beta traces. | Enable native telemetry and the relevant exporter. Enhanced telemetry enables nested request, tool and subagent traces. [Monitoring](https://code.claude.com/docs/en/monitoring-usage) |
| Claude Code Anthropic-hosted | Explicitly documented; native delivery to a VM-local receiver was executed in R11. | Fresh personal-account cloud environment and setup script. External authenticated backend delivery and durable retrieval remain untested. [Hosted telemetry](https://code.claude.com/docs/en/monitoring-usage#telemetry-from-cloud-sessions-and-claude-tag) |
| Codex local | Independent logs, traces and metrics exporters documented. | User or managed configuration; project configuration cannot set telemetry routing. [Managed settings](https://learn.chatgpt.com/docs/enterprise/managed-configuration#enforce-opentelemetry-settings) |
| Codex vendor-hosted | Export explicitly documented with collector domain approval. | Configuration access and fields emitted by the actual hosted runtime remain untested here. [Security reference](https://learn.chatgpt.com/docs/agent-approvals-security#monitor-and-audit-activity) |
| Antigravity local App/IDE/CLI | Native user-configurable OTLP endpoint not established. Existing integrations above cover local clients. | Official SDK OTel hooks instrument a custom SDK agent, not automatically an existing native session. [SDK example](https://github.com/google-antigravity/antigravity-sdk-python/blob/main/examples/deep_dives/observability_otel.py) |
| Antigravity Google-managed Remote Agents | Native user-configurable OTLP endpoint not established. | Local plugins do not transfer automatically and remote CLI print mode is unavailable. Existing local integration coverage does not prove remote hook execution. [Remote Agents](https://antigravity.google/docs/remote-agents/#features-not-available-in-remote-agent-sessions) |

Claude exports input separately from cache read and creation. Its native trace attributes do not directly supply `gen_ai.usage.*`; the official documentation supplies a mapping. This can be a collector transform or backend mapping, rather than a new parser. Its request ID is not the provider message ID, and prompt events can be autonomous. [Field semantics](https://code.claude.com/docs/en/monitoring-usage#map-input-tokens-to-opentelemetry-genai-semantic-conventions)

Codex completion logs carry token categories, but the inspected emission function and shared event fields do not establish complete response identity and original-parent attribution. Enclosing trace context needs inspection before declaring that gap resolved. [Pinned emission source](https://github.com/openai/codex/blob/586e656b493527bfa27338307f6fc96b1ff8af85/codex-rs/otel/src/events/session_telemetry.rs#L1212), [shared fields](https://github.com/openai/codex/blob/586e656b493527bfa27338307f6fc96b1ff8af85/codex-rs/otel/src/events/shared.rs)

OpenAI Work Cloud/dots orchestration is a separate product boundary: its cloud events do not reach existing OTel collectors, while local execution events can. The same documentation preserves separate Codex behavior. Do not generalize either statement to the other product. [Product boundaries](https://learn.chatgpt.com/docs/enterprise/cloud-local-access)

#### Specialized coding-agent options

| Option | What already exists | Why it does not independently satisfy this task |
| --- | --- | --- |
| Token Monitor | All-three local token dashboard, desktop/headless collectors and Node, Cloudflare or iCloud synchronization. | Antigravity per-prompt details are absent; conversation detail remains local. Dots local-executor data is explicitly observed-only, not complete hosted coverage. [README](https://github.com/Javis603/token-monitor), [API coverage flags](https://github.com/Javis603/token-monitor/blob/main/docs/API.md) |
| Swarmy | All-three live local agent/subagent viewer, request/tool history and context growth. | Deliberately no remote server or network transport. [Maintainer documentation](https://github.com/koorchik/swarmy) |
| ccusage | Existing local parsers and JSON reports for all three, including Antigravity cache/reasoning/retry categories and identity-based deduplication. | A reporting CLI, not a remote trace store; parser behavior still needs comparison with retained native evidence. [Antigravity parser](https://ccusage.com/guide/antigravity/), [scope](https://ccusage.com/guide/) |
| Tokscale | Broad local usage collection, session/subagent roll-up, Antigravity app RPC and CLI/IDE SQLite readers. | Public submissions are a leaderboard with pricing-dependent eligibility, not an authoritative private token-only trace store. [Maintainer documentation](https://github.com/junhoyeo/tokscale) |
| LangWatch | Native Claude OTel setup and documented support claims for several coding tools including Codex. | Antigravity is not listed; all-six coverage remains unestablished. [Coding-agent page](https://langwatch.ai/claude-code-usage) |

#### Conditional shortlist and acceptance evidence

R8's documentation-only Grafana-first recommendation is superseded by the executed comparison below. The earlier table remains a catalogue of documented candidates, not a record of measured support. In particular, Trajectory's generic OTLP live publishing must not be read as historical-publish support, and Grafana's Antigravity path was absent from the tested release.

Use native Claude/Codex exporters for supported local and hosted surfaces, with existing collector transforms where needed. Use a maintained Antigravity integration before writing capture code. Neither this mixed route nor any single product above is established as complete across all required environments. Grafana's interruption/parent gaps, Trajectory's Antigravity ancestry gap and the unverified Antigravity hosted exporter remain visible qualification items. No custom dashboard or universal adapter is justified merely by the desired token/turn views.

An agent's "turn" label must be checked against this plan's counting contract. For example, Weave renders an `invoke_agent` span as a user-agent exchange and a `chat` span as a model API call. Counting the former does not measure every model response. Human steering and automated inputs also require explicit provenance; a `user` role alone does not establish that a human supplied the message. The required checks are distinct model responses, token values, original parent-child relationships, separate main/descendant/combined totals, and coverage labels for missing data. [Weave operation semantics](https://docs.coreweave.com/products/wandb/weave/guides/tracking/trace-agents-otel)

The evaluation described in R8 has now been executed to the extent recorded below. Configuration and existing integrations are still preferred where they preserve the required data. Missing fields or ancestry are measured gaps, not a reason to count another unit. No monetary-cost field is required.

Remote storage and remote agent execution are separate capabilities. Hosting an instrumented CLI on our own machine in a cloud provider gives us control over its process, configuration and files. It does not establish instrumentation access inside a vendor-hosted chat. Likewise, an MCP connector that lets an agent query a dashboard does not itself trace that agent. Braintrust's documentation explicitly separates MCP access from session tracing. [Braintrust integration architecture](https://github.com/braintrustdata/braintrust-coding-agent-plugins)

Products can include monetary attributes even in metadata-only mode. Metadata-only describes conversation content, not currency fields. Keep monetary fields out of the required report through documented filtering or dashboard configuration, verified during selection. This research makes no claim that remote hosting is free.

### Executed product comparison, 2026-12-04

None of the tested integrations satisfies the complete six-environment contract. Trajectory recovered the broadest local token coverage without parser changes, but it did not preserve the required Codex model-response count or Antigravity ancestry. This runtime evidence supersedes R8's Grafana-first recommendation; no overall least-work winner is established.

Hari [requested actual tests](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7414006221). The benchmark ran released executables against the retained native main/child family for each local tool, plus bounded duplicate replay and separately labelled synthetic content/interruption fixtures. Grafana's unreleased Antigravity path was tested using unmodified pinned source. Fresh native Claude and Codex processes also exported to loopback with session-only configuration. Read-only inspections covered the existing hosted chat in each product. No retained conversation was uploaded to an external backend.

A span is a timed activity record. A product's count of spans or user exchanges is not automatically the count of distinct model responses required here. Saved-history parsing, live native export, vendor-hosted export and actual backend storage are separate tests.

#### Artifacts and test procedure

| Candidate | Executed artifact | Procedure and evidence boundary |
| --- | --- | --- |
| Grafana Agent Observability | Official `agento11y` v0.58.0, source `54ecda932a93c6f553d25c890fff4fb77e5f7fe2`; unmodified main `ef60a0014b928e816a56776ebcec65f6e8313034` for the Antigravity path | Actual Claude history import; actual Codex/Antigravity hook executables with reconstructed envelopes pointing to unchanged native records. Outgoing generation/OTLP bodies captured. Actual local receiver, query API, browser viewer, duplicate replay and restart tested. Grafana Cloud untested. |
| Braintrust | Official `bt` v0.35.0; daemon source `bac4830fe47f559de36720cf5b647ab15da5e1ce` | Actual `bt trace import`, daemon and hook pipeline to a loopback HTTP receiver. Explicit child imports and supported parent flags tested. Hosted storage and UI untested. |
| Trajectory | Official v0.6.4, commit `e4c4f17fadbc69ba6c5c6d18ec622ad133ae23fc` | Actual `session import claude`, `session import codex --limit 2`, `session import antigravity`, repeated imports and `--force`. Native normalized files compared. Synthetic hooks exercised the shipped OTLP exporter. Actual generic-OTLP history publish attempted. Datadog storage/UI untested. |

Release checksums were verified. No product parser was patched. Temporary collectors used scratch state and loopback destinations; no global agent hooks were installed. Grafana's first help invocation preceded anonymous-statistics opt-out and may have sent command metadata, with no fixture supplied. An initial Go inspection populated its standard toolchain cache before caches were redirected to scratch. All product test services were stopped after verification.

#### Measured local results

The expected completed response counts in the retained families are Claude main 4/child 2, Codex main 5/child 2, and Antigravity main 4/child 3. The prompts were automated, so these samples do not qualify human-input classification. Token claims below refer to the independently compared input/output/cache categories, plus Codex reasoning; additional product-derived fields are not silently treated as qualified.

| Candidate | Claude local | Codex local | Antigravity local |
| --- | --- | --- | --- |
| Grafana | All 6 responses and measured token categories match; parent-generation links retained. | Main token categories match, but 5 responses become 2 task aggregates. Child becomes 1 aggregate with no usage, although native child usage exists. | Released binary rejects `agy`, exit 2. Pinned main exports all 4 root responses and their usage, but none of the 3 child responses. |
| Braintrust | All 6 token-bearing responses and measured token categories match. Child discovery is automatic. An additional synthetic error span must not be counted as a provider response. | Main 5 and child 2 token-bearing responses have matching usage. Separate child import also emits 2 unavailable-usage spans. Explicit parent flags restore the child edge; root import alone does not discover it. | Main 4 and child 3 response spans match the completed sample, but every token metric is absent. Explicit parent flags restore the child edge. |
| Trajectory | Measured token categories match for main and child. Existing role-specific usage fields recover 4/2 responses, but the displayed turn counter means something different. Parent edge retained. | Measured token categories match for main and child. Normalized records collapse 5/2 responses into 2/1 prompt turns and omit provider response identity. Parent edge retained. | Main 4 and child 3 generation events and measured token categories match. Parent edge is absent. |

The matched own-only totals are:

| Native family | Input | Cache read | Cache write | Output | Reasoning |
| --- | ---: | ---: | ---: | ---: | ---: |
| Claude main plus child | 44704 inclusive | 28966 | 15726 | 1116 | Not independently qualified |
| Codex main plus child | 187526 inclusive | 154368 | 0 | 539 | 48, already included in output |
| Antigravity main plus child | 41768 native input | 68579 | Unavailable | 1461 | Not independently qualified |

Antigravity's native input/cache inclusion contract remains unqualified. Keep those categories separate. Grafana's mapper adds its root native input to cache read, producing 75223 input; that arithmetic does not independently establish the provider's semantics. Do not compare or sum differently defined input buckets across tools.

Grafana's actual receiver deduplicated replays and preserved records across restart. Its session list/API showed missing Codex child usage as zero, while the detail page correctly showed unavailable usage. Its Claude `subagents` field counted 2 child generations for a fixture containing 1 child agent. These labels cannot be used as the required measurements without qualification.

Braintrust repeated imports emitted identical row IDs. That establishes replay identity, not hosted upsert behavior. Trajectory's normal duplicate imports left all six local session files unchanged; forced imports preserved their event counts. Its actual `session publish --last 30d --destination benchmark-loopback --yes` failed with exit 2 because historical publishing requires a configured Datadog destination. A generic OTLP live-export route is not evidence of generic OTLP historical publishing.

#### Content controls and measured custom work

| Candidate | What worked without parser changes | Remaining work demonstrated by the tests |
| --- | --- | --- |
| Grafana | Metadata-only wire exports excluded the synthetic content sentinel for all three tested derivatives. Local storage/viewer needed configuration only. | Testing the Antigravity integration required an unreleased source build. Codex response granularity/child usage and Antigravity child capture need an integration change or another source. Local mode retains full content. |
| Braintrust | Supported parent flags attached Codex/Antigravity children to their actual exported spawn spans. A 10-line supported JavaScript transform removed outgoing content sentinels and monetary metric keys while preserving available usage. | Discover children and select parent span IDs; classify response versus error/interruption spans; repair the absent Antigravity token mapping. Baseline export includes content. The transform does not remove raw local daemon state. |
| Trajectory | Released native imports required source-path configuration and Antigravity history synchronization enabled. Minimal synthetic Codex OTLP export excluded prompt/reply/tool/path sentinels. | Query mapping for Claude responses; an additional source or integration change for Codex response identity and Antigravity ancestry. Historical generic-OTLP publishing was rejected. Full local capture remains. |

The synthetic Trajectory Claude export remained pending usage, and its Antigravity fixture did not export a completed session. Observing the same persisted runtime beyond the default settlement interval and graceful shutdown produced no further request. This is an unqualified synthetic route, not proof that native live export can never work. Synthetic interruption fixtures in all products also exposed different treatment of partial responses. No candidate established complete interrupted-token accounting or accepted-human-request provenance.

The measured work favors Trajectory for local token retrieval only. Braintrust requires little content-filter code but still needs descendant orchestration and an Antigravity usage correction. Grafana's tested integrations have more missing data in these fixtures. No implementation-time estimate or universal ranking follows from this small sample.

#### Native OpenTelemetry and hosted observations

OpenTelemetry is the standard telemetry format and export mechanism used by these tests. Fresh local Claude 2.1.331 and Codex 0.171.0-alpha.13.2 exported with native configuration alone. Claude's 5 completed request-usage events and Codex's 6 completed work-usage events matched their fresh native records, including child and resumed work. Codex's 3 own-turn spans matched root, child and resumed usage and exported spawn/result links. This demonstrates that custom transcript parsers are not necessary for those local token paths.

Limits remain. Claude's quick resumed request produced usage logs but no trace span before exit; the cause is unknown. Codex emitted 4 additional two-input-token completions coincident with startup prewarming, so counting all completions overcounts the observed work. Its usage logs lacked generation response IDs and trace/span correlation. Interrupted requests had no qualified final usage. The receiver filtered content before persistence without recording original sentinel presence, so this native probe does not prove source-side content suppression.

| Hosted surface actually inspected | Observed result | What remains untested |
| --- | --- | --- |
| Claude existing hosted chat and environment editor | R9 left settings unchanged. R11 launched a separate personal-account hosted environment and received native logs, traces and child usage on loopback. | Complete source reconciliation, durable retrieval and external backend readback. Editing a child shell's environment does not configure the existing parent. |
| Codex existing hosted chat | Accessible `exec-server` ancestry/configuration exposed no exporter setting or retained native usage records for this chat. Connector readback did not supply the required usage fields. | A supported control for the actual hosted model process and an end-to-end export. A separate CLI process would be a different test. |
| Antigravity existing remote chat and app settings | Python/bash environments were readable, launcher ancestors denied inspection, and expected transcripts were absent. No exporter endpoint appeared in inspected controls. | A supported exporter/configuration surface for the native hosted agent and an end-to-end export. The product-improvement telemetry toggle is not a user destination. |

These are observations from the inspected accounts and surfaces, not universal claims that cloud export is impossible. None of Grafana Cloud, Braintrust hosted storage or Datadog was tested. Hari subsequently confirmed that he has none of those accounts and uses personal Claude. A loopback receiver accepting bytes does not prove SaaS ingestion, storage, dashboards or duplicate handling.

The remaining prerequisite is concrete: qualify exporter access for the actual hosted model processes, then test backend ingestion and query readback with synthetic metadata. Before adoption, repair or bypass the measured local semantic gaps and run the same assertions. No full-six-environment recommendation is justified yet. This evidence closes the doc-only comparison, not Q1 source qualification or the implementation gate.

#### Evidence retained outside git

Private native records, wire captures and source manifests stay outside the repository. The authored reports are `grafana/REPORT.md`, `braintrust/RESULTS.md`, `trajectory/RESULTS.md`, `native-export/README.md` and `hosted-runtime-observations.md` under the local benchmark directory. Machine comparisons are the corresponding `results.json`, `evidence.json` and `reconciliation.json`. They record commands, exits, native-source hashes, observed counts and limitations. None of their raw output or conversation records is committed.

Pinned product sources: [Grafana release](https://github.com/grafana/agento11y/releases/tag/v0.58.0), [Grafana tested main](https://github.com/grafana/agento11y/tree/ef60a0014b928e816a56776ebcec65f6e8313034), [Braintrust release](https://github.com/braintrustdata/bt/releases/tag/v0.35.0), [Braintrust tested daemon](https://github.com/braintrustdata/braintrust-coding-agent-plugins/tree/bac4830fe47f559de36720cf5b647ab15da5e1ce), [Trajectory release](https://github.com/datadog-labs/trajectory/releases/tag/v0.6.4). Runtime observations above are measurements of those artifacts, not claims inferred from their documentation.

### Hosted export access and agent feedback investigation

The R10 follow-up inspected official cloud configuration, telemetry, permission and query documentation. At that stage it made no account, exporter or plugin changes and executed no additional model probes. The executed R11 continuation below supersedes that status for Claude and adds an actual Codex activity export. Backend account creation alone does not resolve the remaining source-side gaps.

| Actual hosted agent | Established route and remaining limit | Access needed now |
| --- | --- | --- |
| Claude | Native hosted export delivered to a receiver inside the hosted VM in R11. The documented credentialed managed-settings route is separate; network secrets do not authenticate native telemetry. | Personal-account environment creation and launch were sufficient for the measured loopback test. No Team/Enterprise upgrade or backend credential was needed. Durable remote storage and automatic authenticated retrieval remain untested. |
| Codex Cloud | General cloud export is documented, but the examined managed OTel settings explicitly cover CLI/macOS. No verified customer setting for the current hosted model process was found. | No role or credential is yet proven to unlock it. Enterprise/Edu Compliance is a candidate, but its required response/token/descendant schema remains unverified. A broad Compliance key is not a justified request. |
| Antigravity Remote Agents | Remote CLI, plugin/hook, enterprise telemetry and session-interface investigations established no qualifying exporter. Enterprise business telemetry is not a documented bridge to the existing personal Remote Agents session. | Existing remote-session access is sufficient for the inspection performed. No additional Google Cloud administrator role is justified by these findings. |

Claude deliberately withholds cloud-environment `OTEL_*` variables from shell commands. Their absence in the earlier readable process output does not establish that export is disabled. Settings apply at agent launch; telemetry allowlist changes require a new session. R11 exercised a receiver inside the hosted VM and read sanitized output through the authenticated session UI. Automatic file transfer and retention after the VM ends remain unqualified. No public unauthenticated receiver was deployed. [Claude hosted telemetry](https://code.claude.com/docs/en/monitoring-usage#telemetry-from-cloud-sessions-and-claude-tag), [environment behavior](https://code.claude.com/docs/en/cloud-environments#set-environment-variables), [managed access](https://code.claude.com/docs/en/server-managed-settings#access-control), [Codex cloud telemetry claim](https://learn.chatgpt.com/docs/agent-approvals-security#monitoring-and-telemetry), [managed OTel scope](https://learn.chatgpt.com/docs/enterprise/managed-configuration#enforce-opentelemetry-settings), [Antigravity Remote Agents](https://antigravity.google/docs/remote-agents/).

The backend identities below would enable ingestion/readback tests after a usable source path exists. They are not credentials Hari currently has or a request to create every account.

| Backend | Ingestion | Agent retrieval |
| --- | --- | --- |
| Grafana | Stack-restricted `sigil:write` token for Agent Observability; separate native OTLP endpoint and only the signal write scopes used. | Separate service account with Agent Observability Reader, including conversation/data read and plugin access. Ordinary Viewer is insufficient. JSON conversation queries exist through `gcx`. |
| Braintrust | Test-project Logs Update plus project Read. Create alone is insufficient. | Read-only project identity through SQL API or hosted Model Context Protocol (MCP), the interface agents use to call external tools. Official pages disagree about plan availability of project-scoped permissions; verify in the actual tenant. |
| Trajectory to Datadog | Datadog API key for the supported agentless publishing path. | API/application credentials for span search. `llm_observability_read` is the narrow documented product permission to test; authorization for that endpoint has not been exercised. |

Sources: [Grafana ingestion](https://grafana.com/docs/grafana-cloud/observe-and-act/agent-observability/get-started/grafana-cloud/), [Grafana reader permissions](https://grafana.com/docs/grafana-cloud/observe-and-act/agent-observability/data-privacy-and-security/security/), [Braintrust ingest permissions](https://docs.braintrust.dev/kb/service-token-permissions-for-log-ingestion), [Braintrust MCP](https://docs.braintrust.dev/integrations/developer-tools/mcp), [Datadog span export](https://docs.datadoghq.com/llm_observability/investigate/export_api/).

The Antigravity marketplace UI showed Grafana Cloud 0.3.1 and Datadog 1.0.0 query plugins; Braintrust search returned no match. No plugin was installed or connected. Query integration availability does not prove export from the agent running that plugin. [Grafana plugin source](https://github.com/grafana/ai-marketplace/tree/main/plugins/grafana-cloud-mcp), [Datadog plugin source](https://github.com/datadog-labs/antigravity-plugin).

Hari's factory learning goal requires machine-readable trace retrieval linked to task/revision and verified outcomes. The next design must specify how an agent diagnoses a failed run, makes an authorized correction, reruns the affected check and compares the result with its baseline. Lower token use with worse correctness is not improvement. Traces alone neither change model weights nor establish a successful repair. This is an unmet design requirement, not an executed self-healing demonstration or new permission for autonomous policy changes.

The unresolved vendor questions are concrete. For current Codex Cloud: which supported setting configures the actual hosted model process, which entitlement permits it, and which delivered fields identify responses, own-agent tokens and descendants? For personal Antigravity Remote Agents: which supported export/API or hosted instrumentation plugin supplies those records, and what installation entitlement enables it? No external vendor inquiry was sent. Additional evidence notes remain outside git under the benchmark directory: `claude-cloud-access.md`, `codex-cloud-access.md`, `antigravity-cloud-access.md`, `backend-access.md` and `cloud-access-and-feedback.md`.

### Executed hosted continuation, 2026-12-04

**Personal Claude: native hosted export works.** Hari authorized the test and completed the recent-sign-in step. A separate cloud environment with no repository used a setup script to start a Python standard-library HTTP receiver on `127.0.0.1:4318` before the native agent launched. The cloud environment enabled native telemetry, the enhanced-telemetry beta, OTLP logs and traces, and HTTP JSON transport to that receiver. Metrics were disabled. Prompt, assistant-response, tool-content and raw-body capture flags were disabled. No existing environment, global hook, paid backend account or exporter credential was changed or created.

The actual Anthropic-hosted runtime reported version `2.1.336`. The final pre-shutdown snapshot contained 82 sanitized log records, 15 `api_request` records and 3 `claude_code.llm_request` spans. After transport diagnostics were added, the receiver recorded 17 successful log uploads and 3 successful trace uploads. These are measured receiver snapshots, not the complete session's final model accounting; the cleanup response occurred after the receiver stopped.

One native child returned the requested synthetic marker. Its usage record carried an `agent_id`, input 2, output 116, cache read 0 and cache creation 65504. These are native separate buckets, not an inclusive input total. The child snapshot retained no `parent_agent_id`, and neither of its 2 retained request spans had a parent span ID. The receiver's allowlist can omit fields, so this does not establish that the original wire data lacked every possible parent link. The test proves child usage delivery, not complete ancestry or response reconciliation.

The receiver discarded content before persistence. Its bounded lifetime and loopback bind avoided a public endpoint. The final shell output confirmed the owned receiver process had stopped and no IPv4 listener remained on port 4318. The IPv6 check reported that `/proc/net/tcp6` did not exist. Evidence files were preserved, and the Claude window was released to Hari. The sanitized result is retained outside git at `claude-personal-live/hosted-observations.json`, beside the setup, environment configuration and synthetic receiver check. There was no source-side content-leak test, external backend readback or automatic durable transfer. Those remain separate qualification work.

**Codex cloud: a supported activity export works, with no model usage.** The supported chat reader supplied the existing hosted root and its discovered descendants. Exhausting their turn/item pages produced 7 chats, 12 completed native turns, 6 descendant turn links, 352 activity items and 196 tool durations. A metadata allowlist excluded prompts, commands, arguments, outputs and monetary fields. A local deterministic conversion represented the turns as 12 spans in 6 traces and the activities as correlated OTLP logs. It preserves native IDs, marks transport IDs as derived and sets `source.native_otel=false`. Tool durations with no absolute execution timestamps remain logs; no tool span times are invented.

The source exposed no model-response IDs or input/output/cache usage. A full-output reader check on the latest metadata turn did not reveal an additional usage object. This is an actual partial route for examining coordination and tool failures, not native runtime OTLP emission or a substitute for model-token measurements. The converter validated unique span IDs, parent resolution, time boundaries and log correlation. The authoritative files are under `codex-cloud-runtime/`, including `native-timeline-complete.json`, `export.py`, `export-summary.json` and the OTLP files. No new cloud child was launched for this export.

**Grafana local readback: HTTP acceptance did not mean storage.** The existing pinned `agento11y` main binary received the unchanged Codex-derived trace file and returned HTTP 200. Its conversation, tool and token APIs remained empty, and no generation/tool records were persisted. The full logs upload reset its connection; a separate empty route probe returned HTTP 404. Source inspection found a product-specific generation/tool projection rather than a generic trace store. The isolated receiver had cloud forwarding disabled and was stopped afterwards. This result applies to that local receiver, not Grafana Cloud. Evidence and commands are in `grafana/cloud-otlp-readback/REPORT.md` and `results.json` outside git.

**Grafana Tempo: actual trace storage and machine-readable retrieval work.** A separate bounded test used the official Tempo `3.1.1` executable in scratch storage with loopback listeners and usage reporting disabled. The unchanged Codex-derived trace file uploaded successfully. Exact-ID API queries returned all 12 spans in 6 traces immediately, after disk flush and after restarting the process. The validation compared every source span's attributes, name, parent ID and timestamps, with all comparisons passing in each phase. The derived-source marker remained false for native OTel, and model usage remained unavailable. The owned processes were stopped and all configured ports verified closed. Machine results are in `grafana/tempo-cloud-readback/results.json` outside git. This proves local persistent trace storage and API retrieval for the actual hosted-derived data; it does not prove Grafana Cloud, log storage, a token dashboard, continuous collection or a self-healing outcome.

**Antigravity cloud: native history is accessible, exact export remains unqualified.** The official remote CLI version `1.5.24` replayed the existing hosted conversation. Inspection of its 56 help commands found no export/dump/trace command. A minimized render capture retained 17 display records, with possible redraw duplicates; rounded labels are not exact usage. Diagnostic logs exposed no required token fields. The remote hook manager showed invocation/tool lifecycle options, but its new-hook editor exposed no execution-scope selector before confirmation. No hook was saved. The native app's inspected conversation menus offered identity copying, not a transcript export. These probes sent no model prompt and left no remote attachment running.

The documented `/hooks` destination is the global hook file; a `hooks` key in session settings is not loaded. Thus session-only settings do not establish a temporary lifecycle observer. The actual remote Cloud Plugins panel contained the GitHub plugin, and the Remote Agent settings panel exposed mode, permissions and plan review rather than a telemetry endpoint. No plugin was installed or setting changed. Remote hook execution scope and exact-token access remain unqualified. [Official settings, Other configuration files](https://antigravity.google/docs/settings?tab=cli). Runtime evidence is in `antigravity-cloud-hook-scope.json` and its report outside git.

Jules is not a verified Antigravity export path. A runtime variable name was an investigation lead only; no supported bridge was established. No Jules key, API request or task was created, and that lead was abandoned. The remaining Antigravity work must use an interface supported for the actual Remote Agents product. Evidence is in `antigravity-cloud-runtime-evidence.json` and `antigravity-cloud-partial-render-trace.json` outside git.

These tests narrow the remaining work without changing the implementation gate. Claude now has measured native cloud delivery. Codex has a measured activity-only extraction route. Antigravity still lacks a qualified exact cloud usage source. None of these results alone establishes durable cross-tool storage or a validated self-healing loop.

### External contracts

```text
python3 scripts/session-usage.py --manifest ABS
```

No abbreviated flags. Read a UTF-8 JSON manifest with exactly `version:1` and `sessions`, an array of 1 to 6 session objects. Each session object has exactly `session_id`, `role`, `adapter`, `source_version`, `inventory`, and `exports`:

```json
{
  "session_id":"synthetic-session-a",
  "role":"planning",
  "adapter":"claude-local",
  "source_version":"qualified-version",
  "inventory":{
    "root_agent_id":"main",
    "agent_ids":["main","reader"],
    "complete":true
  },
  "exports":[{"path":"/absolute/export.jsonl","sha256":"64-lowercase-hex-digits"}]
}
```

The example uses placeholders for path, version and hash; tests use real temporary paths and computed SHA-256 values. Session/agent aliases match `[A-Za-z0-9._-]{1,100}`. Session IDs are unique within the manifest. Roles are exactly `planning`, `plan-check`, `implementation`, `control` or `review`. Adapter IDs are exactly the six above. Each inventory lists 1 to 8 distinct agent IDs including one root. Each session has 1 to 8 exports. Export paths are absolute regular files outside all repository worktrees; resolve symlinks and reject duplicate resolved paths across the manifest. Export SHA-256 must match the bytes read. Do not scan personal directories or open URLs from a manifest.

The inventory is the caller's declaration, checked against native parent/spawn/completion evidence; `complete:true` alone does not prove completeness. All descendants named by a source must be supplied. A version is supported only when its literal native contract and tests have been qualified under Q1. Unknown versions, corrupt exports and uncovered agent relationships fail explicitly. The collector reads pre-existing native exports; acquisition happens through the qualified source procedure outside this command. Installing hooks, enabling remote telemetry or adding a hosted collector is not implicitly authorized by this plan's unchanged allowed paths.

Output is one UTF-8 JSON object with exact top-level keys `version:1`, `complete`, `sessions`, and `notice:"Model steps and user requests are separate measurements."`, followed by a newline. `complete` is true only if all supplied sessions are complete. Each session output has exactly `session_id`, `role`, `adapter`, `source_version`, `complete`, `reasons`, `agents`, `main`, `subagents`, `combined`. Agents are ordered by alias; sessions retain manifest order. Each `agents` entry has `{agent_id,parent_agent_id,models,complete,reasons,metrics}`. The root has null parent; all other parent IDs resolve within the session and form an acyclic tree. `models` is a sorted unique array of recorded model identifiers; no guess from a provider name.

Every `metrics` object, and the `main`, `subagents` and `combined` objects, has exactly:

```json
{
  "model_steps":4,
  "user_requests":1,
  "input_tokens":100,
  "output_tokens":20,
  "cached_input_tokens":30,
  "cache_write_input_tokens":null,
  "reasoning_output_tokens":null
}
```

These are synthetic values, not an observed session. Input includes cached/cache-write input; output includes reasoning output when the provider includes it. The three breakdowns are subsets, never added again to input/output. Normalize a provider that reports disjoint input categories by summing only those documented disjoint categories. Native usage may be attached to response or query totals; the qualified adapter must choose exactly one non-overlapping accounting basis for each agent's declared interval. No proportional splitting of a tree-wide total into agents is permitted. Missing breakdowns remain null and alone do not make an otherwise complete measurement incomplete; missing required input/output totals or model-step/user-request evidence does.

`main` copies the root's metrics. `subagents` sums all descendants' own metrics, including nested descendants. `combined` sums root and descendants. For each metric, any missing constituent makes that aggregate null. When there are no descendants, subagents' count/required-token values are 0 and optional breakdowns are 0 (empty sum). A known zero is 0. Complete sessions have nonnegative integers for model steps, user requests, input and output tokens. Unknown required metrics are null, never zeros. There are no price, currency, credit, cost-estimate or cost-saving fields.

Reasons are unique sorted strings from `source_incomplete`, `missing_agent`, `missing_model_steps`, `missing_user_requests`, `missing_tokens`, `unverified_mapping`, `overlapping_history`. An agent reason propagates to the session reason set. The collector does not repair or estimate a source. Output contains aliases and metrics, not raw prompts, response text, credentials or local export paths.

Exit `0`: all supplied sessions are complete. Exit `2`: invalid arguments/manifest/path/hash; stdout empty and stderr `session-usage: invalid input`. Exit `3`: bounded readable exports with incomplete evidence; emit the explicit `complete:false` diagnostic report and stderr `session-usage: incomplete data`. Exit `4`: unsupported source version, malformed native records, transport/storage failure or resource-bound exhaustion prevents a reliable report; stdout empty and stderr `session-usage: source error`. A stdout write error is exit 4; output may have been partially written, so callers discard any output unless exit is 0 or a fully parsed diagnostic object accompanies exit 3. Do not publish partial numeric output as a measurement.

### Numbered requirements and enforced checks

1. WHEN reading a manifest, THEN validate the exact supported keys, IDs, role, adapter, qualified version, inventory, paths and SHA-256. Use explicit files only, Python's standard library and no network. Unknown native versions cannot pass by resembling a known schema.
2. WHEN normalizing responses, THEN count one distinct generated response as one model step. Deduplicate transport replays using qualified native identity; join blocks and chunks for the same response. Retain distinct generations on retry. Never count individual tools, completion summaries or user turns as model steps. Missing boundaries yield null and `missing_model_steps`, not an estimate.
3. WHEN counting user requests, THEN count each distinct accepted human instruction once, including steering. Exclude system-generated user-role messages, tool outputs and parent delegation. Unknown origin yields null and `missing_user_requests`. Do not use role labels alone when a native source places nonhuman messages in that role.
4. WHEN reading tokens, THEN use final self-only usage over the same interval as the step/request count. Replace repeated cumulative snapshots with the final snapshot; never sum cumulative snapshots. Deduplicate repeated response usage. Reject negative, boolean, floating-point or string counts as malformed; missing required usage produces null and `missing_tokens`. Record optional breakdowns only where their inclusion relationship is established.
5. WHEN grouping agents, THEN validate the parent tree and native spawn inventory, include every descendant, exclude inherited pre-fork history, and emit separate main/subagents/combined metrics. An incomplete inventory or missing child prevents complete totals. Emit a placeholder row for each known missing agent, with its known parent, empty models, null metrics, complete=false and `missing_agent`; if parent identity itself is missing, the source is incomplete rather than a fabricated tree. A proven cyclic tree is malformed. Native totals already including children may be used only if independently recorded self-only figures establish the required partition; do not subtract unknowns or use guessed proportions.
6. WHEN session history is truncated, compacted without retained source records, or missing on resume, THEN retain measured observed counts only where their interval is explicit, mark `source_incomplete`, and report complete false. Historical copies in several exports are deduplicated; unresolved overlap marks `overlapping_history`. Zero-work sessions require explicit complete boundaries, not merely an empty export.
7. WHEN reporting, THEN use only the declared output keys, sorted reason sets and non-overlapping aggregation. Any incomplete required metric propagates null to the corresponding total. Emit no costs or content. An incomplete adapter cannot satisfy the six-environment coverage requirement.
8. WHEN an export exceeds 100,000 records or 100 MiB, THEN stop with exit 4. No retries or automatic discovery. Manifest limits above are proposed operational bounds, not measurements. Exhaustion action: `record the gap and continue` with independent work only; acceptance and baseline gates remain unsatisfied.
9. WHEN completing qualification, THEN require one source-backed native fixture and expected normalized report for each required adapter at its pinned version. Every fixture covers model responses with multiple tools, streaming duplicates, one human steering instruction, one descendant and replay/resume boundaries. Where a source cannot expose these, Q1 remains blocking. Synthetic common-format tests do not qualify an adapter.

### Test map

Fixtures are synthetic except numeric/schema-only redacted readiness evidence retained outside the repository. Tests in the repository use synthetic native shapes derived from the qualified sources; no raw user transcript is committed.

| Requirements | Named test | Inputs and literal expected values |
|---|---|---|
| 1,8 | `test_manifest_and_bounds` | Sessions 0/1/6/7: invalid/valid/valid/invalid. Agents and exports 0/1/8/9: invalid/valid/valid/invalid. Invalid shape, duplicate aliases/paths, wrong hash, relative/repository path gives exit 2 and empty stdout. Unknown adapter gives 2; unknown source version gives 4. Record counts 99,999/100,000 pass and 100,001 gives 4; bytes below/at 104,857,600 pass, above gives 4, using mocked boundaries. |
| 2 | `test_response_identity` | One response delivered in 3 chunks with 2 tool requests, then a final response: model_steps=2. Replay the same IDs: still 2. Add a distinct generated retry: 3. Failed attempt with no generated response: unchanged. Identifiable interrupted response counts 1 and session complete=false. |
| 3 | `test_human_origin` | Initial human instruction, one human steering message, one tool result, one synthetic system message and parent delegation: main user_requests=2, delegated child's user_requests=0. Unidentifiable origin yields null, reason `missing_user_requests`, exit 3. |
| 4 | `test_usage_accounting` | Same agent cumulative input snapshots 10 then 30: input_tokens=30, not 40. Disjoint input uncached=10, cached=20, cache-write=5 gives input_tokens=35 and breakdowns 20,5. Native inclusive input=35 with those breakdowns also gives 35. Reasoning=3 within output=8 stays output_tokens=8. |
| 4 | `test_usage_boundaries` | Each count -1/0/1: -1 exit 4; 0 and 1 accepted. Boolean/float/string exit 4. Missing required output count: output_tokens=null, complete=false, reason `missing_tokens`, exit 3. Missing optional cache breakdown: null with complete unchanged. |
| 5,7 | `test_main_descendants_and_combined` | Root metrics `(steps,requests,input,output)=(4,2,100,20)`; child `(3,0,40,10)`; grandchild `(1,0,10,2)`: main `(4,2,100,20)`, subagents `(4,0,50,12)`, combined `(8,2,150,32)`. A parent total that includes children is not added again. |
| 5,6 | `test_missing_child_and_inherited_history` | Native spawn names child but child data absent: `missing_agent`, complete=false and combined required metrics null. Child copies 4 parent responses then generates 2: child steps=2. An unresolved inherited interval gives `overlapping_history`, exit 3. Cyclic parent references are malformed and give exit 4. |
| 6 | `test_resume_compaction_and_zero_work` | Known complete session with no generation/request and explicit boundaries yields zeros, exit 0. Empty export without boundaries yields complete=false, exit 3. Resume with retained prefix counts each response once. Compacted prefix missing yields `source_incomplete`, exit 3. |
| 7 | `test_no_costs_or_content` | Source contains prompt sentinel `PRIVATE_PROMPT`, paths and native monetary fields: none appears in output or stderr. Report has only declared keys. No currency/credit conversion or price lookup is performed. |
| 9 | `test_native_adapter_contracts` | Parameterize over all six adapter IDs, using each qualified literal native input and expected common report added under Q1. Missing one adapter's mapping/test prevents acceptance. Do not substitute a provider-neutral event fixture for a native input. |

The last row cannot yet name native literal fields because they have not been qualified. That is an explicit blocking contract gap under Q1, not implementer discretion. The planning continuation must close it in a new checked revision before implementation approval.

### Exact documentation change

Replace only factory Item lifecycle's closing measurement paragraph with this text after the plan is approved:

> When an item closes, Hari records his own time in one line on its issue, for example `Hari time: 1.5 h`. The session collector permitted by [issue 682's decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7404363108) records model steps, user requests and tokens under that issue's approved contract. It excludes cost measurement. Its supported source versions and completeness limits are described by `scripts/session-usage.py --help`. This permission does not authorize an elapsed-time collector or routine allowance measurement. Comment history remains the record, and factory-outcome counts join the escape script planned with issue 17. Basis: [issue 85, decision 12](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/85#issuecomment-6284948629).

## Deployment assumptions and premerge readiness

No infrastructure, Kafka behavior or Azure capability changes. Fresh/established broker connections and idle/load evidence do not apply. Documentation reads are not live collection tests. Existing CLI help is evidence of flags only, not a qualified session export.

The helper's existing REST and snapshot assumptions remain as in R1: successful pagination is not an atomic GitHub transaction, and current authority still requires session judgment and refresh. No helper contract changed in R2 through R6.

All six collector source mappings remain unverified deployment assumptions. The planning continuation owns closing Q1 before implementation approval. For each environment, inspect at most one existing completed session, at most 8 agents and 8 exports, within the collector's per-export bounds. Use authorized read-only access; no new model run, paid service, hook installation, credential extraction or reverse-engineered private API is authorized by this proposed plan alone. Required documentation/source reads retain their existing exemption. If existing data cannot be accessed or does not prove the mapping, record that specific gap and hand off; do not invent a fixture or replace the agreed metric.

Qualification must record the product surface/version, retrieval procedure, source identities, interval, main/descendant inventory, native-to-common field mapping and numeric expected output. A current native source sample must establish the literal contract before a revised plan names it; routine implementation testing then uses synthetic examples. Original records stay private outside git. Preserve only numeric/schema evidence and source references in the issue discussion; do not attach raw personal transcripts. No accepting-risk decision can turn an absent turn count into supported measurement.

## Measurement procedure and deferred work

The old cost-baseline question is closed by Hari's measurement decision. No prices, credits, conversion rates, discount assumptions or monetary saving gate remain in this item. The tracker sequencing and requirement to measure before further efficiency changes remain. Q2 concerns the concrete baseline item/sample, not costs or the turn definition.

Proposed workload bound for the baseline: at most one completed repository session per required environment, at most 6 sessions total, using the same export/agent bounds. Candidate selection uses a supplied repository-session inventory ordered by completion time descending, then session alias ascending. Do not scan unrelated projects. Missing required environments are recorded as gaps; they do not become zero measurements or disappear from coverage. Preserve source/version/model/role and separate main/subagent/combined metrics. There is no cross-provider grand total for comparing effectiveness, since different tasks and models are not matched experiments.

The collector's source-readiness evidence must precede its merge. Its baseline measurement must precede helper merge. After helper adoption, measure the next agreed real item with the same definitions before the next tracker change; Q2 selects the item and comparable population. Compare model steps, user requests and token counts separately, and check that required authority findings were not lost. No improvement percentage is claimed from unmatched samples or from the script merely existing. Missing comparable evidence stops the next efficiency change for the existing decision route.

| Deferred item | Evidence and reason | Owner, stage, bound, exhaustion and completion gate |
|---|---|---|
| Native source qualification and literal adapter inputs | Native probes of all three local tools and read-only inspections of all three hosted products establish concrete candidates and gaps, but no complete six-environment input set. Codex and Antigravity hosted generation/token interfaces remain the first missing prerequisite. This is necessary preparation, not optional scope. | Planning continuation, before implementation approval. One existing session per environment, at most 8 agents/exports per session. Exhaustion: `record the gap and continue` independent planning only. Completion is a new checked plan revision with literal mappings/tests and linked source evidence. Blocks collector implementation, not merely merge. |
| Baseline and after-change measurement | Executing the collector requires its implementation; source preparation remains earlier. | Collector implementer records baseline before helper merge; agreed next item's implementer records after-change evidence before the following tracker change. At most 6 sessions per collection, one invocation per collection. Exhaustion: `record the gap and continue` independent work only. Missing evidence retains the relevant adoption/next-change gate. |
| Approval-order policy resolution | Issue 87 tracks policy gaps outside this read-only helper. | Its assigned successor resolves policy before automated approval action. No execution workload granted here. Does not block a read-only helper but no automatic approval/merge action is authorized. |

## Acceptance and evidence

For each implementation pull request, apply docs/agents/pull-requests.md Rules and Verification gates. These changes do not trigger its .NET local gate because they touch none of that gate's listed paths. Keep required hosted status checks and both hosted review gates under the existing merge rule. Follow its cold-review budget, documentation warning dispositions and earliest permitted publication checkpoint.

Collector commands:

```text
python3 -m unittest discover -s scripts/tests -p test_session_usage.py
python3 scripts/session-usage.py --help
```

Helper commands:

```text
python3 -m unittest discover -s scripts/tests -p test_issue_context.py
python3 -m unittest discover -s scripts/tests -p test_decision_log.py
python3 scripts/issue-context.py catchup --help
python3 scripts/issue-context.py refresh --help
```

Both pull requests:

```text
npm run check:docs
git diff --check
```

Tests must exit 0 and cover every mapped literal result and failure boundary. Help output must expose all supported flags, output meanings, source/workload bounds and the distinction between read completeness and authority/session completeness. Documentation checks supply warning dispositions under the existing rules. `git diff --check` must exit 0. Record exact commit, commands and results in the implementation notes; no generated output is committed. A failure does not authorize test weakening.

Maximum two consolidated implementation correction passes for failing mapped tests or documentation warnings in changed files, covering at most 10 distinct root causes total per pull request. Proposed bounds, not measured effort. Exhaustion action: `push -wip and hand off to the next session`. Existing cold-review and hosted-review caps remain independently binding. Unchanged-file documentation warnings use the existing blanket disposition. Required authority reads retain their existing exemption.

## Answers to the three plan-check questions

1. **Runtime-sized work.** Authority reads remain exempt under AGENTS.md. Implemented helper reads are bounded by pages/parents/links above, and fail incomplete at the bound. Collector source sizes and baseline sessions/threads have explicit bounds. Fix dispositions are bounded above; review work keeps the repository's cumulative budget. No live runs, mutation campaign, replay, whole-repository audit or unbounded recent-session scan is planned. Every bound retains the missing gate and its stated exhaustion action.
2. **Stricter than the parent.** The delivery split is accepted, but the implementation plan is not approved. The proposal adds explicit schemas, fail-closed I/O, path/identity validation and workload limits to the issue's trust-root testing requirement. They are proposed contract choices for approval, not existing policy claims. The six-environment scope and common metric definitions follow the recorded decisions. Native adapter input contracts remain explicitly blocked under Q1 rather than delegated to implementer judgment. No verdict or merge gate is relaxed.
3. **Dependencies outside main or this pull request.** Python/gh and current GitHub response contracts are the existing execution surface, with mocked offline transport tests. Collector inputs are external and not supplied by this change; the provider documentation is candidate-source evidence only. Source-readiness and baseline completion are explicit prerequisites. The second pull request depends on the first and its evidence. No test is allowed to assume future cloud API fields, hooks or a new workflow.

## Sources

Repository sources are at the full base SHA above unless stated otherwise. The checker reads only the cited sections and relevant members.

- [AGENTS.md](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/e59c6641598022e9530733a679f4a6cc8c275a91/AGENTS.md): GOVERNANCE, Implementer and reviewer, GitHub issues and pull requests, Before opening a pull request, and Writing standards.
- [factory.md](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/e59c6641598022e9530733a679f4a6cc8c275a91/docs/agents/factory.md#authority-reads): Outcome responsibility, Authority reads, Decision log, Item lifecycle, Control session Engineering choices. Lines 68-106 own the catch-up rules and line 134 owns the measurement paragraph.
- [pull-requests.md](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/e59c6641598022e9530733a679f4a6cc8c275a91/docs/agents/pull-requests.md): Rules and Verification gates.
- [blueprint.md](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/e59c6641598022e9530733a679f4a6cc8c275a91/docs/blueprint.md#adr-018-either-tool-implements-codex-reviews-every-pull-request-the-factory-runs-on-plans-not-metered-keys): ADR-018's approved decision and section 12 scope cuts. No external product capability from its historical discussion is assumed here.
- [decision-log.py](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/e59c6641598022e9530733a679f4a6cc8c275a91/scripts/decision-log.py): lines 30-66, 76-146, 149-233; its current transport, login classification, reaction evidence and exits. [Existing tests](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/e59c6641598022e9530733a679f4a6cc8c275a91/scripts/tests/test_decision_log.py) supply the subprocess fixture/testing precedent.
- [timeline/event.sh](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/e59c6641598022e9530733a679f4a6cc8c275a91/scripts/timeline/event.sh): header and vocabulary show milestone-only records and an external log path. It is unchanged.
- [Historical transcript script](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/268#issuecomment-6547449128): source read as text, not executed. It supports only the past transcript shape and deduplication method cited above.
- [Measurement order](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/264#issuecomment-6542232891), Order of changes after the results, is historical context. The later issue-specific no-cost decision owns the metrics for this plan; broader repository policy is not amended.
- [Tracker delivery decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7404348154): one change at a time, each tracker item in its own pull request. The later item-specific delivery split decision accepts two pull requests for this item while preserving tracker sequencing and measurement gates.
- Official GitHub REST documentation, read with `web.run` on 2026-12-04: [issue comments](https://docs.github.com/en/rest/issues/comments#list-issue-comments), [issue events](https://docs.github.com/en/rest/issues/events#list-issue-events), [issue-comment reactions](https://docs.github.com/en/rest/reactions/reactions#list-reactions-for-an-issue-comment). These support the named routes, pagination parameters and returned comment/event/reaction records. Synthetic fixtures pin the helper's handling of them; the docs do not establish atomic cross-page snapshots.

Provider documentation read on 2026-12-04 with Context7 and `web.run`, as evidence for candidates and limitations, not proof of working adapters:

- Claude [native monitoring](https://code.claude.com/docs/en/monitoring-usage), especially cloud telemetry and API-event correlation; [session data](https://code.claude.com/docs/en/sessions#export-and-locate-session-data), for the raw-format warning; [agent loop](https://code.claude.com/docs/en/agent-sdk/agent-loop), for model-response boundaries; [usage accounting](https://code.claude.com/docs/en/agent-sdk/cost-tracking#track-per-step-usage), for shared response IDs and placeholder per-step output values. The last page is used only for token semantics, not monetary measurement.
- Codex [non-interactive output](https://learn.chatgpt.com/docs/non-interactive-mode#make-output-machine-readable), [app-server](https://learn.chatgpt.com/docs/app-server#steer-an-active-turn), [telemetry](https://learn.chatgpt.com/docs/config-file/config-advanced#observability-and-telemetry), and [cloud](https://learn.chatgpt.com/docs/cloud). Native user-turn events, response telemetry and hosted execution are distinct surfaces; no account-level cloud-export entitlement is inferred.
- Antigravity [native hooks](https://antigravity.google/docs/hooks#postinvocation), [headless output](https://antigravity.google/docs/cli/headless/), and [Remote Agents limitations](https://antigravity.google/docs/remote-agents/#features-not-available-in-remote-agent-sessions). They establish different local and remote capabilities, not a universal export.

No Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behavior is relied upon by this plan.

## Resolved question

Q3, split and tracker alignment, is settled by the delivery split decision. The collector-first and helper-second sequence is unchanged from R2. This resolution does not approve implementation or supply missing native measurements.

## Open questions for Hari

1. **Native source access and unresolved input contracts.** The metrics and all six required environments are settled. Q1 now names an evidence blocker: the planning continuation needs accessible completed-session records and verified native mappings for every environment. No reduced-scope or token-only fallback is proposed. The source investigation above records actual local probes and hosted inspections. The inspected Codex and Antigravity hosted sessions expose no verified route to required generation/token records; Claude hosted records also leave auxiliary response coverage and human origin unresolved. This is an engineering evidence gap, not a request for Hari to locate logs or choose an adapter design. The exact next interface inquiry appears under "Consequence for continuation". A continuation needs a concrete supported acquisition route before repeating native probes or asking for installation authority. All six mappings and literal native tests must be included in a new checked revision before collector implementation can be approved. Approval by itself cannot supply absent source data.
2. **Baseline selection.** Name the real repository item and available local/cloud session population for the bounded before/after measurement, or approve the proposed most-recent-per-environment inventory selection. Cost measurement and turn definitions are no longer questions. A sample missing an environment cannot establish full coverage.
4. **Implementation tool ordering.** The existing label preceded the Codex tool comment. Before implementation claims the issue, settle the intended assignment through the repository's existing process. Approval of metric definitions does not change that event history.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope. An unresolved question affecting a pull request blocks that pull request under factory Item lifecycle step 3. Incomplete authority, source incompatibility, missing baseline evidence and cap exhaustion preserve their stated gates; no script output supplies permission to bypass them. This plan is a proposal for Hari's decision, not an approved implementation plan.
