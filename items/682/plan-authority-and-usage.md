# Authority catch-up and session usage contract-grade plan

This plan delivers a session usage collector for verified fields, then a mechanical issue-reading helper. The collector covers Claude Code local and cloud, Codex local, and Antigravity local. The helper returns evidence for the session to judge. The two other hosted investigations have separate follow-up issues and acceptance.

Revision: R17. Date: 2026-12-05.

Base `main`: `d9eb130adbf77bfe148db44f2c90eabf465e0871`.

The [R13 file](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/8442d408ce7b026a0be8e27c4488a55438303535/items/682/plan-authority-and-usage.md) preserves earlier scope, provider comparisons and prior checks. R14 applies the recorded scope change, refreshes the helper against current Authority reads, and updates the retained Claude Cloud evidence. The [R14 check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7437857252) covers those changes. R15 corrects historical source attribution and records the already-checked mutation route. R16 records the [matched baseline and Codex decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7437938895) and four source-backed regression fixtures. The [R16 check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7438047412) confirmed the baseline selection. The [replay evidence](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7438058758) records the pinned producer and its route, pagination, reaction and rejection tests. The first collector release reports verified observations and explicit unknowns. A complete matched baseline remains required before merging the issue-context helper.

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
8. [Braintrust shared pilot decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7436729801) selects the existing shared pilot destination, starts with verified telemetry paths, and continues the two native hosted-source investigations in parallel. It preserves the collector and helper requirements and all six environments.

9. [Scope decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7437715356), created 2026-12-05, supersedes the six-environment scope of entries 5 and 8 for this item. Retain Claude Code local and cloud, Codex local and Antigravity local. Move hosted Codex and Antigravity to [Codex Cloud source qualification](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/734) and [Antigravity Remote Agents source qualification](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/735). Preserve the agreed metric definitions, two-PR order and before/after measurement.

10. [Fixture, baseline and tool decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7437938895) selects the paired authority-read baseline on the next tracker item and names Codex for implementation. The existing label predates Hari's tool comment and still needs the factory ordering step.

11. [Verified-fields decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7438114387) moves whole-session qualification from the collector implementation gate to the complete-baseline gate. It requires `null` for unverified fields. The factory decision log verified Hari's confirming reaction at 12:42:15 UTC after the decision was posted.

The candidate remains the unapproved two-PR set. The implementing-tool comment followed the existing ready label. Approval and tool assignment follow the existing Item lifecycle procedure. The [live pilot continuation](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7437697518) supplies evidence. The scope decision supplies authority.

## Ordered scope and dependencies

Two components need separate implementation and review. Hari accepted the proposed split in the delivery split decision above. Both pull requests belong to the same tracker item, with no next tracker item between them; required before/after measurement remains in place.

| Order | Pull request | Allowed files | Prerequisite |
|---|---|---|---|
| 1 | Session usage collector | New `scripts/session-usage.py`; new `scripts/tests/test_session_usage.py`; `docs/agents/factory.md`, only its closing Item lifecycle measurement paragraph | Initial versioned field contracts and tests pinned below; exact plan approved; ready label applied by Hari after the Codex designation |
| 2 | Mechanical issue catch-up | New `scripts/issue-context.py`; new `scripts/tests/test_issue_context.py`; `docs/agents/factory.md`, only Authority reads and Decision log helper pointers | Build under the approved order after the collector. Merge requires a preserved complete matched baseline |

Both pull requests leave `scripts/decision-log.py` and its tests intact. The follow-up hosted investigations do not affect either pull request. The new helper extends the capability without replacing the existing confirmation authority or changing its command. Internal reuse of its transport functions is permitted; its login-only classification must not substitute for the new helper's trust marking. Private code organization is the implementer's choice within the allowed files.

All other paths must remain unchanged, including AGENTS.md, skills, workflows, hooks, timeline scripts, package manifests, `src/`, `tests/`, `infra/`, `scenarios/`, `results/`, and historical item state files. The new Python tests live under `scripts/tests/`, not the .NET `tests/` directory. No dependency or service is added. Supporting collection from Antigravity does not assign it implementation or review authority in this repository. Only the plan file is committed by this planning session.

Size estimates dated 2026-12-05, based on the existing decision log, its CLI tests and the proposed normalization and four source adapters below: collector, 900-1,600 changed lines across 3 files; issue helper, 650-1,050 changed lines across 3 files. These are estimates, not limits or measured implementation sizes. The repeated factory path is intentionally changed in disjoint sections.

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

`--read-comment` supplies the session's selected plan/check/item-plan or continuation bodies. For implementation it also accepts a matched stacked handoff. The session locates the newest comment by script using the exact `Stacked branch:` line and machine identity (login `haripraghash-bot`, numeric ID `303996504`). The helper retains the selected handoff and its timestamp, refreshes it by ID, and exposes edits or deletion. Eligibility, patch comparison and the stacked branch decisions stay with the implementing session. `--authority-comment` records which already-read candidates the session actually treated as authority; it implies reading that comment. `--linked-decision` supplies adopted linked decision IDs, including nested adoptions found during reading. These are explicit session declarations, never automated adoption. IDs must belong to already fetched root/parent comments or same-repository linked comment candidates. Unknown or marked IDs are refused. In refresh, declarations are added to retained declarations; deleted or now-marked records are removed and reported. `--parent` supplies an explicit complete parent set when present, replacing the old set on refresh. Without it, retain previously declared parents and report any body change for the session to reconsider. Initial child-parent discovery is a visible session obligation; no success output claims that a session-supplied parent set is semantically complete.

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
- `candidates`: `{issue,id,kind,heading,html_url,plan_links,revisions,commit_shas,tool_lines,comment_links}`. `kind` is `decision`, `approval`, `control-decision`, `check-cap-extension`, `plan`, `plan-check`, `tool` or `continuation`. A comment can have multiple entries. Extracted fields are arrays of literal matches; zero or multiple values remain visible. Never choose one silently. `plan_links` and `comment_links` contain same-repository URLs; revisions and SHAs are strings; tool lines preserve literal lines mentioning `Codex` or `Claude Code`, case-insensitively.
- `reads`: `{issue,id,reason,body,html_url}`. For issue bodies, use `id:null` and `reason:"issue"`. Other reasons are `authority-candidate`, `selected`, `continuation`, `edited-authority`, `authority-replay` or `linked-candidate`. Bodies preserve exact text. One entry per `(issue,id)` with the first applicable reason in this listed order; all required text remains present.
- `confirmations`: `{id,required,status,reaction_id,reaction_created_at}`. Status is `not-requested`, `confirmed`, `unconfirmed` or `unavailable`; nonapplicable reaction fields are null. `required` means the literal marker is present, not that the helper judged whether a decision requires it. The session still detects a missing marker on a gate-relaxing decision.
- `changes`: `{kind,issue,id}`. Kinds are `issue-edited`, `comment-added`, `comment-edited`, `comment-deleted`, `trust-changed`, `event-added`, `event-deleted`, `reaction-changed`, `parent-added`, `parent-removed`, `linked-edited`, `linked-deleted`. For issue/parent changes `id` is null. An initial read has `changes:[]`; an unchanged refresh also has `changes:[]`, distinguished by the command and existing snapshot.

The version-1 snapshot is `{version,repository,issue,role,parents,read_comment_ids,authority_comment_ids,linked_decision_ids,report}`. `report` is the last complete output object, including metadata and selected bodies. The ID arrays are integer arrays. It is a session-local reading aid, not authority and not portable across repository identities. An absent, corrupt or unknown-version snapshot is an error requiring fresh catchup. Retain authority text read, remove deleted text, and never silently carry forward stale selected bodies.

Exit codes: `0` means all requested reads and the snapshot write completed; it does not mean approved or confirmed. `2` means invalid CLI/snapshot/path/declaration; stdout empty and stderr `issue-context: invalid input`. `3` means incomplete remote read, malformed required response, workload bound or failed snapshot write; stdout empty and stderr `issue-context: incomplete read`. Prior snapshot bytes remain unchanged on either failure. Print no fetched content or credential-bearing subprocess stderr in diagnostics.

### Numbered requirements and enforced checks

1. WHEN catchup or refresh runs, THEN fetch the issue body, full comments, and full events for the root and each declared parent using named-repository REST routes and `per_page=100&page=N`. Continue through a short page, including an empty next page after an exact multiple. Validate collection types, IDs, timestamps and repository identity. Sort evidence by `(created_at,id)`. Do not use `since` as a substitute for full-set comparison.
2. WHEN classifying any body, THEN trust only `OWNER`, `MEMBER` or `COLLABORATOR` association, except the exact ID `199175422` with type `Bot`, which is always marked `review-input`, even if its association would otherwise be trusted. Every other author is `untrusted`. Marked records stay in metadata and cannot supply candidates, selected bodies, adopted links, tool assignments or continuations. A matching login alone never establishes trust.
3. WHEN a trusted first non-empty line starts `## Decision` or `## Approval`, THEN list it as a candidate and print its full body. WHEN it starts `## Control action` and carries the standalone line `Engineering choice: decided by the control session`, THEN do the same as `control-decision`. WHEN a trusted `## Control action` carries the standalone line `Check cap extension: decided by the control session`, THEN list it as `check-cap-extension` and print its full body in every role. Classify each exact marker independently and emit each body once. Recognition is not a judgment that it records Hari's decision. List all revisions of plan headings ending `contract-grade plan`, legacy headings containing `implementation-grade plan`, and `## Plan check` headings. Do not filter a newer plan because it lacks approval. Do not claim legacy eligibility from its wording alone.
4. WHEN role is planning or implementation, THEN print the newest unmarked comment outside decision/approval/plan/plan-check categories as continuation; a control action may therefore be printed with its existing candidate classification. WHEN role is plan-check or control, THEN do not automatically print an ordinary continuation. Print bodies supplied by `--read-comment` only after trust and membership validation. Extract tool candidates for every role, but include their bodies automatically only for implementation. The session must finish its role's reading list; the helper does not fetch plan files or decide which plan/check applies.
5. WHEN a candidate contains same-repository issue-comment links, THEN fetch each unique direct target as metadata. Print a trusted target's full body only if it is a decision, approval, control decision or check-cap extension candidate, or explicitly selected. Links in marked bodies are not followed. Do not fetch attachments, archives, code, external URLs or pull-request review URLs. Explicit `--linked-decision` declarations extend the adopted set, including nested adoptions; keep all declared linked metadata refreshed. Cycles are deduplicated. Missing previously present linked targets are deletion evidence only for a confirmed HTTP 404; other failures are incomplete reads.
6. WHEN a trusted candidate carries `Confirmation: thumbs-up required` on its own stripped line, THEN read all reactions each invocation, even if its comment timestamp did not change. A `+1` by case-insensitive `haripraghash` at or after the last edit is confirmed. Earlier, absent or wrong-user reactions are unconfirmed. Missing reaction timestamp cannot confirm. If multiple qualifying reactions exist choose earliest `(created_at,id)` for display. With no marker report `not-requested`. Preserve the existing `decision-log.py` invocation required by factory Item lifecycle before acting on a decision; this new report is a reading aid.
7. WHEN refreshing, THEN compare the issue metadata, complete comment ID/timestamp/body selections, trust, label-event set and confirmation evidence, including parents and declared links. Emit each applicable change once, ordered by `(issue,id-or-0,kind)`. Reactions can change with unchanged comment timestamps. Refresh selected bodies and preserve verbatim text. A parent-set change is visible and does not adopt parent decisions.
8. WHEN a session-declared authority comment is edited, THEN include its current full body as `edited-authority` even if its heading changed. WHEN it disappears, becomes marked, or ceases its decision, approval, control-decision or check-cap-extension candidacy, THEN set `reread_authority:true`, remove its authority declaration/text, and print all current unmarked decision and approval candidates and declared adopted decisions as `authority-replay`. A newly marked body is suppressed under the trust rule; report its metadata change. The session recomputes authority and selection. No flag reinstates an earlier decision automatically.
9. WHEN a read cannot be completed, THEN exit nonzero without changing the snapshot or emitting a success-shaped partial brief. Limits are proposed operational bounds: 100 pages per collection, 20 declared parents, 100 unique linked comments and no retries. A full last permitted page is incomplete. Exhaustion action: `push -wip and hand off to the next session` for implementation work; an operating session records the missing authority and uses the existing handoff rule. Limits never authorize skipping evidence.
10. WHEN emitting a complete result, THEN write the external snapshot atomically and emit the matching report. Snapshot output never contains bodies outside the `reads` list. Additional future fields or changed meanings require a new version. No invocation posts comments, changes labels, pushes branches or selects an implementation tool.

### Test map

Every fixture below is synthetic. Tests stub `gh` at the subprocess boundary and assert the requested named routes; no live issue mutation or Azure run is needed.

| Requirements | Named test | Inputs and literal expected result |
|---|---|---|
| 1,9 | `test_pagination_and_failure` | Collections of 0, 99, 100 and 101 entries require respectively 1, 1, 2 and 2 page reads. Empty terminating page gives exit 0. Failed second page, non-array response or full page 100 gives exit 3, empty stdout and unchanged snapshot. |
| 2,3,5 | `test_trust_in_every_category` | Each candidate category with MEMBER, OWNER, COLLABORATOR yields candidates; association NONE with Hari's login yields none. Exact bot ID/type yields `review-input`; same login with another ID and NONE yields `untrusted`; exact ID with type User and NONE yields `untrusted`. Marked bodies/links never enter reads or fetches. |
| 2,3,8 | `test_check_cap_extension_and_refresh` | Trusted control action 9 with the exact check-cap marker appears as `check-cap-extension` in every role and its body appears once. A marked author is omitted from candidates and reads. Deleting declared 9 yields `comment-deleted` and `reread_authority:true`. An inline occurrence of the phrase yields no such candidate. |
| 4,7 | `test_stacked_handoff_explicit_selection` | A branch-matched handoff 10 explicitly selected by the implementation session is included as `selected` with newer ordinary handoff 11 present. Refresh prints the edited 10 and reports `comment-edited`. No selected stacked-candidate field is emitted. |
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

The required adapter identifiers are `claude-local`, `claude-cloud`, `codex-local` and `antigravity-local`. Local/cloud identifies where the agent executes. A browser attached to a local process and a replacement SDK harness do not qualify a hosted agent.

The initial release supports the exact metadata projections specified below. Whole-session qualification remains required for the complete matched baseline before the helper merges. The evidence below is bounded to the stated observations. A count of spans or logs alone cannot establish distinct model responses or human-request provenance.

| Adapter | Verified evidence | Remaining qualification |
|---|---|---|
| `claude-local` | Version 2.1.331. The typed native plugin records accepted prompt origin, model steps, interruption and spawn metadata. The retained transcript deduplicated by `message.id` and reconciled 4 root and 2 child responses with own-agent token totals. The export opened after process restart. | Prove genuine human steering, auxiliary and retry coverage, descendant inventory and crash/replay completeness. |
| `claude-cloud` | The same hosted session resumed on a new VM. Braintrust reconciled 36 spans and 9 logs, including both child model spans through the native tool parents to the main interaction. A fresh reviewed-lesson task reconciled 76 spans and 18 logs. | Pin the native version and literal relay contract. Reconcile response identities, human-origin requests, auxiliary coverage, interruption and whole-session boundaries. |
| `codex-local` | Version 0.171.0-alpha.13. PostModelRequest and native rollout expose response ID and owning thread. Native `thread_spawn_edges` supplies descendants. The probe reconciled 5 root and 2 child responses and their token buckets. | Prove genuine human steering, cancellation, missing usage, inherited history and complete retry/replay. Usage records alone can omit a response. |
| `antigravity-local` | Version 1.5.24. Own-conversation `PLANNER_RESPONSE` from `MODEL` at `step_index` matches streaming model steps. The sample matched 4 root and 3 child responses and raw input, output and cache-read buckets. | Establish inclusive input arithmetic, human provenance, and interrupted/rewound and resumed coverage. Do not report a complete inventory from the explicit root/child sample. |

[Hosted capture and lesson evidence](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7437697518). The earlier probe observations below are retained as history.

### Retained-source preparation

These are source-backed starting points for Q1. Existing tests exercise the named fields and known failure modes. They do not authorize a complete report from a partial export.

- Claude local: use an explicitly selected native session and its typed hook ledger. Reconcile accepted `prompt.submit` origin, own `turn.step` with `turn_id`, `index`, `agent_id`, `response_observed` and normalized usage, and `agent.spawn` parent and resume markers against assistant `message.id` in the authorized saved transcript. A replayed response does not create a step. An SDK prompt must not count as human. An interrupted response with identity counts once and marks the interval incomplete.
- Claude cloud: use the exact hosted run receipt and sanitized native OpenTelemetry trace/log records. Test same-session restart, per-request agent scope, and the transferred `spanId` and `parentSpanId` pairs. The four native API-request token buckets retain their meanings, but one auxiliary model span may have no corresponding request log. Require a separate verified response identity and accepted-origin source before counting whole-session responses or human requests. Trace time or receipt alone supplies neither.
- Codex local: use the named root and bounded descendants from native `thread_spawn_edges`. Cross-check `PostModelRequest` `response_id` and owning `thread_id` against the native rollout `token_usage_record.payload`. A distinct response with missing usage still counts when response evidence exists, while its required token counts remain unknown. A `task_started` record is insufficient evidence of an accepted human request.
- Antigravity local: use named native transcripts and match `PLANNER_RESPONSE` with `source:MODEL` and the own conversation/step identity to completed streaming records and `PostInvocation`. Test invocation numbering resetting across resume. A `USER_EXPLICIT` marker without independent origin evidence cannot exclude automation. Keep the common inclusive input null until arithmetic against native cache fields is proven.

### Historical source investigations

The [R15 evidence archive](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/f559b5f53ca2836ea3ede92497250d8db4a23f68/items/682/plan-authority-and-usage.md#source-investigation-completed-on-2026-12-04) retains the vendor probes, product comparisons, and known missing-field cases. Current retained-source findings above and the literal partial fixtures below control the active proposal. Archived vendor comparisons are not deployment prerequisites.

### Native regression inputs verified in R16

The four authorized captures were projected to metadata-only fixtures with pseudonymous identities. The following are literal source-shaped slices and measured values from those fixtures. In tests, use these field shapes and synthetic aliases. Preserve the corresponding incomplete evidence. The tests exercise known fields and incomplete reports. The complete baseline still requires positive completeness cases.

| Source | Literal input slice | Required check and limit |
|---|---|---|
| Claude local 2.1.331 | `{"kind":"step","turn_id":"turn-001","index":0,"agent_id":null,"response_observed":true,"stream_observed":true,"usage":{"input_tokens":5896,"cached_input_tokens":649,"cache_write_input_tokens":5245,"output_tokens":573}}` | The root owns the response and its input is 5896 inclusive. Stream chunks do not multiply the response. The observed sample has 4 root and 2 child responses. Its accepted prompt events have origin `sdk`, so the observed controlled prompts contain 0 human requests. The ledger explicitly marks the session incomplete. |
| Claude Cloud exact resumed window | `{"span_id":"span-001","span_parents":["span-002"],"span_attributes":{"name":"claude_code.llm_request","type":"llm"},"metadata":{"agent_id":"agent-001","request_id":"request-001"},"metrics":{"prompt_tokens":65223,"completion_tokens":141}}` | The child span's parent resolves through the tool span to the main interaction. The sample contains 10 model spans and 2 child model spans. It preserves model token values for the window. Its export omitted the producer runtime version and does not prove human origin or whole-session model steps. Leave those unknown. |
| Codex local 0.171.0-alpha.13 | `{"hook_event_name":"PostModelRequest","status":"completed","response_id":"response-001","thread_id":"thread-001","kind":"sampling","token_usage":{"input_tokens":24495,"output_tokens":7}}` joined to `{"type":"token_usage_record","payload":{"thread_id":"thread-001","response_id":"response-001","usage":{"input_tokens":24495,"output_tokens":7}}}` | Joining by owning thread and response ID records the input and output once. Native `thread_spawn_edges` links `thread-001` to `thread-002`. The observed sample contains 5 root and 2 child completed responses. The fixture supplies no established human-request count or complete cancellation/retry evidence. |
| Antigravity local 1.5.24 | `{"event":"step_update","step_update":{"conversation_id":"conversation-001","state":"DONE","step_index":4,"step_type":"agent_response","usage":{"input_tokens":2370,"output_tokens":476,"thinking_tokens":298,"cache_read_tokens":16031,"total_tokens":2846}}}` | Match to the native model record by conversation and step index. The exported total for this record equals 2370 + 476. It is not a verified inclusive token total. Keep the common inclusive input unknown until the provider relationship is established. The native model records have 4 root observations and 3 observations in a second conversation without a proven parent edge. In a separate automation observation, the `USER_EXPLICIT` label could not establish human provenance. |

[Prior local numeric evidence](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7408612018) and [hosted VM restart evidence](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7437697518). Raw session records stay outside the repository. These four fixtures support source-specific regression tests and fail-incomplete expectations. They supply the initial positive field tests and negative completeness tests. They cannot qualify the complete baseline.

### Braintrust operational pilot, separate from the two pull requests

The existing dedicated Braintrust project stores scoped metadata and reviewed lessons. The Claude Cloud audit reconciled native parent links and token totals after a VM restart. A fresh factory task retrieved the reviewed lesson by exact hash and returned the matching receipt. The collector remains offline and adds no Braintrust dependency. [Measured pilot evidence](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7437697518).

Codex Cloud and Antigravity Remote Agents follow [the Codex Cloud investigation](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/734) and [the Antigravity hosted investigation](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/735). Neither enters this item's manifest, baseline or closure gates.

### External contracts

```text
python3 scripts/session-usage.py --manifest ABS
```

Use the existing version-1 UTF-8 manifest shape: exactly `version` and `sessions` at the top, and `session_id`, `role`, `adapter`, `source_version`, `inventory` and `exports` per session. The array contains 1 to 4 distinct sessions. Roles are `planning`, `plan-check`, `implementation`, `control` or `review`. Session and agent aliases match `[A-Za-z0-9._-]{1,100}`. Inventory has exactly `root_agent_id`, `agent_ids` and `complete`, listing 1 to 8 distinct IDs including the root. The initial inputs have one explicit bounded JSON export per session, with exactly `path` and `sha256`. The path and hash checks below apply. The admitted adapter and version pairs are:

| Adapter and `source_version` | Input envelope and identity |
|---|---|
| `claude-local` / `2.1.331` | JSON metadata ledger with `version:1`, `session_id`, `capture_complete`, `process_capture_failed` and `ledger:{version,records,overflow}`. Count observed completed `step` records with `response_observed:true` by owning agent and `(turn_id,index)`. A null agent maps to the declared root. Use `spawn` records for links, with a null parent on a spawn referring to that root. |
| `codex-local` / `0.171.0-alpha.13` | JSON object with `PostModelRequest`, `rollout` and `thread_spawn_edges` arrays. Count distinct completed hooks with a nonempty `response_id` by `(thread_id,response_id)`. Join the same pair in `token_usage_record.payload`. Attribute each thread only to its native edge. |
| `claude-cloud` / `braintrust-observed-v1` | JSON object with `data` array from the scoped Braintrust projection. This version names the capture projection. The provider runtime remains unknown. Match each model row (`span_attributes.type=llm`) to an API request log (`span_attributes.type=log` and `metadata["event.name"]="api_request"`) by nonempty `metadata.request_id`. Index non-log graph rows by `span_id`. Index API request logs separately by `request_id`. A log span ID may be reused, including as the ID of a tool execution graph row. Conflicting duplicates are checked within their own identity domain. Read `metadata.query_source_safe` from the model row. Classify `sdk` without `agent_id` as root work, including a root model row with a verified log and no resolved structural parent. Use nonempty `agent_id` for descendant work only when the native tool execution, tool and main interaction parents resolve. Classifier and unclassified records do not enter attributable totals. A request ID or span ID alone does not establish a generated response. |
| `antigravity-local` / `1.5.24` | JSON object with `conversations` and `step_updates` arrays. Each conversation supplies `conversation_id` and `transcript`. Count unique `(conversation_id,step_index)` in native records with `type:PLANNER_RESPONSE`, `source:MODEL` and `status:DONE`. An overlapping final stream record uses `event:step_update` and `step_update.step_type:agent_response` with `step_update.state:DONE`. Reconcile that update against the same native record. The paired export lacks native parent assertions. Retain supplied observations by conversation. |

Root aliases for native sources must agree with the explicit export identity or declared root convention above. Require native IDs to match the inventory or return incomplete when an expected native agent is absent. For an observed nonroot with no provable parent, report `parent_agent_id:null` and `missing_agent` and leave descendant and combined metrics null. A proved cycle, malformed ID, or conflicting duplicate is a source error. Duplicate delivery of the same identity and same relevant fields counts once. Ignore unrecognized metadata fields and raw content. Missing known usage may lead to a null field. Incomplete or unknown ancestry is distinct from a proven empty tree.

Resolve paths to absolute regular files outside all repository worktrees, reject duplicate resolved paths across the manifest, and verify the SHA-256 before parsing. Read only the explicit local export. The native mappings use the four scoped projection procedures described above. There is no network, hook installation or credential acquisition in the command.

Output has exact keys `version:1`, `complete`, `sessions` and `notice:"Model steps and user requests are separate measurements."`. Session records retain `session_id`, `role`, `adapter`, `source_version`, `complete`, `reasons`, `agents`, `main`, `subagents` and `combined`, and add `coverage:"observed_window"`. Each agent has `agent_id,parent_agent_id,models,complete,reasons,metrics`. Agents sort by alias, models are sorted unique recorded identifiers, and sessions retain input order.

Every metrics object has exactly the keys below, with nonnegative integer values or null.

```json
{
  "model_steps": 4,
  "user_requests": null,
  "input_tokens": 40565,
  "output_tokens": 978,
  "cached_input_tokens": 26949,
  "cache_write_input_tokens": 13608,
  "reasoning_output_tokens": null
}
```

This example is the attributable root observation in the Claude local fixture. Every initial session and agent is incomplete and has `source_incomplete`. The declared inventory flag alone cannot establish completeness. No initial adapter can supply a verified whole-session human-request count. Report `user_requests:null` and `missing_user_requests`. Use `missing_model_steps` for unavailable response identity and `missing_tokens` for unverified required input or output. Propagate unknown constituents in corresponding aggregates. Use the existing reason names `source_incomplete,missing_agent,missing_model_steps,missing_user_requests,missing_tokens,unverified_mapping,overlapping_history`, unique and sorted. Empty descendant aggregates may be zero only with explicit empty native inventory evidence.

For Claude local use the recorded inclusive input, output, cache read and cache write. For Codex local use the matching inclusive native usage and the recorded cache and reasoning subsets. If either member of a hook/rollout pair lacks usage, keep the step and leave unavailable usage null. When both contain usage, require equal comparable fields. A conflict in the joined numeric fields is a source error. Count an equal token record once. For Claude Cloud emit `model_steps:null`. Use one matched span/log pair's verified inclusive input and output. Require that the log's disjoint input plus cache read and creation equals the span's input, and that output agrees. Report that pair's cache subsets once. A mismatched token pair is unverified and leaves the agent's affected aggregate null. For Antigravity retain modeled steps, native output and cache-read amounts, and leave inclusive input, cache-write and reasoning null. Do not derive inclusive input by adding its raw input and cache bucket. Native model and ID captures do not establish human origin.

The sums represent verified attributable observations in the named window. They cannot satisfy a complete baseline. These projections do not create whole-session or monetary claims.

Exit `0` remains reserved for a complete report. Exit `2` for invalid manifest, path/hash or arguments, with empty stdout and stderr `session-usage: invalid input`. Exit `3` for a readable incomplete projection, with the JSON diagnostic report and stderr `session-usage: incomplete data`. Exit `4` for unsupported versions, malformed native shapes or resource/storage failures, with empty stdout and stderr `session-usage: source error`. A stdout write failure gives exit 4 and callers discard any partial output.

### Numbered requirements and enforced checks

1. WHEN reading a manifest, THEN validate the exact supported keys, IDs, role, adapter, qualified version, inventory, paths and SHA-256. Use explicit files only, Python's standard library and no network. Unknown native versions cannot pass by resembling a known schema.
2. WHEN normalizing responses, THEN count one distinct generated response as one model step. Deduplicate transport replays using qualified native identity; join blocks and chunks for the same response. Retain distinct generations on retry. Never count individual tools, completion summaries or user turns as model steps. Missing boundaries yield null and `missing_model_steps`, not an estimate.
3. WHEN an initial projection is read, THEN report `user_requests:null` and `missing_user_requests`. The complete-baseline adapter must count distinct accepted human-origin instructions, including genuine steering, and exclude system input, tools and parent delegation.
4. WHEN reading tokens, THEN use final self-only usage over the same interval as the step/request count. Replace repeated cumulative snapshots with the final snapshot; never sum cumulative snapshots. Deduplicate repeated response usage. Reject negative, boolean, floating-point or string counts as malformed; missing required usage produces null and `missing_tokens`. Record optional breakdowns only where their inclusion relationship is established.
5. WHEN grouping agents, THEN validate the parent tree and native spawn inventory, include every descendant, exclude inherited pre-fork history, and emit separate main/subagents/combined metrics. An incomplete inventory or missing child prevents complete totals. Emit a placeholder row for each known missing agent, with its known parent, empty models, null metrics, complete=false and `missing_agent`; if parent identity itself is missing, the source is incomplete rather than a fabricated tree. A proven cyclic tree is malformed. Native totals already including children may be used only if independently recorded self-only figures establish the required partition; do not subtract unknowns or use guessed proportions.
6. WHEN session history is truncated, compacted without retained source records, or missing on resume, THEN retain measured observed counts only where their interval is explicit, mark `source_incomplete`, and report complete false. Deduplicate identical native identities within the one initial projection. Unresolved overlap marks `overlapping_history` and affected fields are null. Zero-work sessions require explicit complete boundaries, not merely an empty export.
7. WHEN reporting, THEN use only the declared output keys, sorted reason sets and non-overlapping aggregation. Any incomplete required metric propagates null to the corresponding total. Emit no costs or content. An incomplete projection supports only its stated observed fields and cannot satisfy the complete matched baseline.
8. WHEN an export exceeds 100,000 records or 100 MiB, THEN stop with exit 4. No retries or automatic discovery. Manifest limits above are proposed operational bounds, not measurements. Exhaustion action: `record the gap and continue` with independent work only; acceptance and baseline gates remain unsatisfied.
9. WHEN assessing the initial release, THEN exercise the four exact versioned partial projections and reject unknown versions. Every report from these projections is incomplete. WHEN qualifying inputs for the matched baseline, THEN prove positive completeness, provider response identity, human steering, descendant coverage, interruption/replay and token semantics in a separately checked revision before the baseline runs. The initial release tests do not pass that gate.

### Test map

Fixtures are synthetic except numeric/schema-only redacted readiness evidence retained outside the repository. Tests in the repository use synthetic native shapes derived from the qualified sources; no raw user transcript is committed.

| Requirements | Named test | Inputs and literal expected values |
|---|---|---|
| 1,8 | `test_manifest_and_bounds` | Sessions 0/1/4/5: invalid/valid/valid/invalid. Agents 0/1/8/9: invalid/valid/valid/invalid. Exports 0/1/2: invalid/valid/invalid. Invalid shape, duplicate aliases/paths, wrong hash, relative/repository path gives exit 2 and empty stdout. Unknown adapter, `codex-cloud`, or `antigravity-cloud` gives 2 without export reads; unknown version of a retained adapter gives 4. Record counts 99,999/100,000 pass and 100,001 gives 4; bytes below/at 104,857,600 pass, above gives 4, using mocked boundaries. |
| 2 | `test_response_identity` | One response delivered in 3 chunks with 2 tool requests, then a final response: model_steps=2. Replay the same IDs: still 2. Add a distinct generated retry: 3. Failed attempt with no generated response: unchanged. Identifiable interrupted response counts 1 and session complete=false. |
| 3 | `test_human_origin` | Use an automated origin marker, a user-role record without proven origin, and a child delegation in the supported shapes. Root, child and combined user_requests are null with `missing_user_requests` and exit 3. |
| 4 | `test_usage_accounting` | A matching Cloud log with uncached=10, cached=20 and cache-write=5 joins native span input=35 and reports 35 with breakdowns 20 and 5. If the span reports 36 instead, the affected input aggregate is null. A matching Codex hook and rollout with reasoning=3 within output=8 reports output=8 once. Reject conflicting comparable usage in the joined Codex pair. |
| 4 | `test_usage_boundaries` | Each count -1/0/1: -1 exit 4; 0 and 1 accepted. Boolean/float/string exit 4. Missing required output count: output_tokens=null, complete=false, reason `missing_tokens`, exit 3. Missing optional cache breakdown: corresponding field remains null. An initial projection stays incomplete for the documented source reason. |
| 5,7 | `test_main_descendants_and_combined` | Root metrics `(steps,requests,input,output)=(4,null,100,20)`, child `(3,null,40,10)` and grandchild `(1,null,10,2)` with verified native links: main `(4,null,100,20)`, subagents `(4,null,50,12)`, combined `(8,null,150,32)`. A parent total that includes children is not added again. |
| 5,6 | `test_missing_child_and_inherited_history` | Native spawn names child but child data absent: `missing_agent`, complete=false and combined required metrics null. Child copies 4 parent responses then generates 2: child steps=2. An unresolved inherited interval gives `overlapping_history`, exit 3. Cyclic parent references are malformed and give exit 4. |
| 6 | `test_resume_compaction_and_zero_work` | An empty valid initial projection yields complete=false, exit 3, with unknown session coverage. Absence of records alone supplies no true-zero claim. Resume with retained prefix counts each response once. Compacted prefix missing yields `source_incomplete`, exit 3. |
| 7 | `test_no_costs_or_content` | Source contains prompt sentinel `PRIVATE_PROMPT`, paths and native monetary fields: none appears in output or stderr. Report has only declared keys. No currency/credit conversion or price lookup is performed. |
| 1,2,4,5,6 | `test_observed_native_fixtures_are_incomplete` | Use the four literal source-shaped inputs above. Preserve the two child trace links, own-thread Codex usage join and Claude streamed step identity. Report unknown whole-session human requests when the source has no proven origin. Keep Antigravity inclusive input null. No partial fixture can exit 0 as a complete measurement. |
| 2,4,5 | `test_cloud_log_identity_does_not_overwrite_tool_parent` | Graph `span-002` is a tool execution. Two logs reuse `span-002`, one with `request-001` and one with `request-006`. Child `span-001` links to the tool execution and uses the `request-001` log once. Reusing the graph ID in a log preserves both the child edge and both distinct log request entries. |
| 9 | `test_native_adapter_contracts` | Exact admitted projections: Claude local root(steps,input,output)=(4,40565,978), child=(2,4139,138). Codex local root=(5,123640,408), child=(2,63886,131). Cloud root=(null,756665,4645), child=(null,158631,1156); classifier rows leave `unverified_mapping` and never add to root. Antigravity root=(4,null,1094), second conversation=(3,null,367), root cache-read=49484, second cache-read=19095, descendant and combined metrics null for unproved ancestry. In all 4 cases `user_requests:null`, `coverage:observed_window`, `complete:false` and exit 3. An unknown version exits 4. |

Use the four source-shaped slices above to build the partial projection examples. Keep the full baseline gate in effect until the positive source qualification is checked.

### Exact documentation change

Replace only factory Item lifecycle's closing measurement paragraph with this text after the plan is approved:

> When an item closes, Hari records his own time in one line on its issue, for example `Hari time: 1.5 h`. The session collector permitted by [issue 682's decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7404363108) records verified model-step and token observations under that issue's approved contract. Unverified metrics, including human-request counts without proven origin, are null. Incomplete observations do not satisfy the complete matched baseline. It excludes cost measurement. Its supported source versions and completeness limits are described by `scripts/session-usage.py --help`. This permission does not authorize an elapsed-time collector or routine allowance measurement. Comment history remains the record, and factory-outcome counts join the escape script planned with issue 17. Basis: [issue 85, decision 12](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/85#issuecomment-6284948629).

## Deployment assumptions and premerge readiness

No infrastructure, Kafka behavior or Azure capability changes. Fresh/established broker connections and idle/load evidence do not apply. Documentation reads are not live collection tests. Existing CLI help is evidence of flags only, not a qualified session export.

The helper's existing REST and snapshot assumptions remain as in R1: successful pagination is not an atomic GitHub transaction, and current authority still requires session judgment and refresh. No helper contract changed in R2 through R6.

The four retained source mappings still have incomplete whole-session qualification. The planning continuation owns that work before the matched baseline and helper merge. The collector can implement the initial exact projections above. For each environment, inspect at most one existing completed session, at most 8 agents and 8 exports, within the collector's per-export bounds. Use authorized read-only access; no new model run, paid service, hook installation, credential extraction or reverse-engineered private API is authorized by this proposed plan alone. Required documentation/source reads retain their existing exemption. If existing data cannot be accessed or does not prove the mapping, record that specific gap and hand off; do not invent a fixture or replace the agreed metric.

Qualification must record the product surface/version, retrieval procedure, source identities, interval, main/descendant inventory, native-to-common field mapping and numeric expected output. A current native source sample must establish the literal contract before a revised plan names it; routine implementation testing then uses synthetic examples. Original records stay private outside git. Preserve only numeric/schema evidence and source references in the issue discussion; do not attach raw personal transcripts. No accepting-risk decision can turn an absent turn count into supported measurement.

## Measurement procedure

The [baseline selection decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7437938895) settles Q2. Monetary measurement is outside this item. Retain the tracker order and evidence checks below.

Use the planning-role authority catch-up on [the fast review-check proposal](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/683), the next item in [the factory efficiency tracker](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687). Use the same task, same model within each retained environment, and same frozen public issue/tracker source packet on both sides. The SHA-256 of the issue bodies, total comment and event sets, and captured marked-reaction data is `998c344b4ebb3fb692e63a0ff3cefa4f3f26c557286310e880a38a079a189c02`. Pin repository source to `d9eb130adbf77bfe148db44f2c90eabf465e0871` for the reading exercise. Keep the packet and raw results outside git.

Start with the existing named-REST catch-up procedure. After helper adoption, repeat using `issue-context.py catchup --issue 683 --role planning` and the same authorized reads of tracker evidence. Place the paired comparison local read-only gh replay command first on PATH in both runs. The replay command verifies the packet hash, serves the named GET routes for the two issue bodies, comment and event pages, and recorded marked reactions, and refuses writes and unrelated routes. Local checks of both issue routes, page boundaries and write/scope rejection passed. Feed equivalent frozen REST inputs to both readers without changing their selection rules. Keep the subsequent live refresh for the actual fast review-check item, whose authorization still depends on current records.

Use at most one completed run per retained environment in each collection, four runs total per side, and one collector invocation per collection. Hold the role, environment, model and authority questions fixed for each pair. Compare model steps, human requests, and tokens separately. The comparison requires equivalent authority findings and complete declared-window measurements. Missing requirements remain unknown and block a claim of improvement. Preserve the pre-helper measure before helper merge. Record the comparable after-change measure before the next tracker change.

## Deferred work

| Deferred item | Evidence and reason | Owner, stage, bound, exhaustion and completion gate |
|---|---|---|
| Retained native mappings and literal fixtures | The source table describes verified partial evidence. Human provenance and whole-session evidence still affect the agreed baseline. | Planning continuation before the matched baseline runs. Use at most one existing authorized completed session per retained path, at most 8 agents and 8 exports per session, within the per-export limits. Exhaustion: `record the gap and continue` with independent work only. Finish with literal versioned contracts and tests in a checked revision. This retains the baseline and helper merge gates. |
| Hosted Codex and Antigravity qualification | The scoped probes did not supply the required usage. Hari moved these paths outside this item. | [Codex Cloud](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/734) and [Antigravity Remote Agents](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/735) own their supported-source retests, limits and acceptance. Neither blocks this plan, either PR, the baseline or closure. |
| Baseline and after-change measurement | Executing the collector requires its implementation; source preparation remains earlier. | Collector implementer records baseline before helper merge; agreed next item's implementer records after-change evidence before the following tracker change. At most 4 sessions per collection, one invocation per collection. Exhaustion: `record the gap and continue` independent work only. Missing evidence retains the relevant adoption/next-change gate. |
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

The unittest commands must exit 0 and assert the literal collector and helper exit codes and failure boundaries. Help output must expose all supported flags, output meanings, source/workload bounds and the distinction between read completeness and authority/session completeness. Documentation checks supply warning dispositions under the existing rules. `git diff --check` must exit 0. Record exact commit, commands and results in the implementation notes; no generated output is committed. A failure does not authorize test weakening.

Maximum two consolidated implementation correction passes for failing mapped tests or documentation warnings in changed files, covering at most 10 distinct root causes total per pull request. Proposed bounds, not measured effort. Exhaustion action: `push -wip and hand off to the next session`. Existing cold-review and hosted-review caps remain independently binding. Unchanged-file documentation warnings use the existing blanket disposition. Required authority reads retain their existing exemption.

## Answers to the four plan-check questions

1. **Runtime-sized work.** Authority reads remain exempt under AGENTS.md. Implemented helper reads are bounded by pages/parents/links above, and fail incomplete at the bound. Collector source sizes and baseline sessions/threads have explicit bounds. Fix dispositions are bounded above; review work keeps the repository's cumulative budget. No live runs, mutation campaign, replay, whole-repository audit or unbounded recent-session scan is planned. Every bound retains the missing gate and its stated exhaustion action.
2. **Stricter than the parent.** The delivery split is accepted, but the implementation plan is not approved. The proposal adds explicit schemas, fail-closed I/O, path/identity validation and workload limits to the issue's trust-root testing requirement. They are proposed contract choices for approval, not existing policy claims. The four retained paths and common metric definitions follow the recorded decisions. The initial source projections are pinned above. Whole-session source qualification still gates the full baseline and helper merge.
3. **Dependencies outside main or this pull request.** Python/gh and current GitHub response contracts are the existing execution surface, with mocked offline transport tests. Collector inputs are external and not supplied by this change; the provider documentation is candidate-source evidence only. Initial field validation is required to release the collector. Whole-session source readiness and a completed baseline are explicit helper merge prerequisites. The second pull request depends on the first and its evidence. No test is allowed to assume future cloud API fields, hooks or a new workflow.

4. **Routes on current main.** The [ruleset](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/d9eb130adbf77bfe148db44f2c90eabf465e0871/docs/agents/factory-implementation.md#L48-L52) requires .NET verification and Lifecycle verification through the merge queue. The [workflow triggers](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/d9eb130adbf77bfe148db44f2c90eabf465e0871/.github/workflows/dotnet-verification.yml#L1-L16) run on pull requests and merge groups without a path filter. The [.NET gate](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/d9eb130adbf77bfe148db44f2c90eabf465e0871/.github/workflows/dotnet-verification.yml#L120-L166) uses existing matrix and image reports. Its [mutation qualification input selector](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/d9eb130adbf77bfe148db44f2c90eabf465e0871/tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py#L568-L613) excludes the proposed paths, which avoids a changed mutation qualification input under the [scope comparison](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/d9eb130adbf77bfe148db44f2c90eabf465e0871/tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py#L3645-L3660). The [lifecycle gate](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/d9eb130adbf77bfe148db44f2c90eabf465e0871/.github/workflows/dotnet-verification.yml#L167-L220) runs named test suites and the [offline workflow checks](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/d9eb130adbf77bfe148db44f2c90eabf465e0871/infra/scripts/lifecycle/check-offline.sh#L72-L126). The planned paths leave the existing test inputs, triggers and mirrors unchanged. [Docs advisory](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/d9eb130adbf77bfe148db44f2c90eabf465e0871/.github/workflows/docs-advisory.yml#L14-L23) invokes the existing [docs command](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/d9eb130adbf77bfe148db44f2c90eabf465e0871/package.json#L5-L9), whose [checker](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/d9eb130adbf77bfe148db44f2c90eabf465e0871/scripts/check-docs.mjs#L14-L28) takes tracked Markdown. Both PRs must dispose of documentation warnings. The exact unittest discovery commands above cover the new scripts. The baseline and comparison invoke the collector built by the first PR using the qualified exports; whole-session source qualification gates those exports. The helper uses the existing documented issue, comment, event and reaction REST routes and leaves `decision-log.py` in place for confirmation.

## Sources

Repository sources are at the full base SHA above unless stated otherwise. The checker reads only the cited sections and relevant members.

- [AGENTS.md](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/d9eb130adbf77bfe148db44f2c90eabf465e0871/AGENTS.md): GOVERNANCE, Implementer and reviewer, GitHub issues and pull requests, Before opening a pull request, and Writing standards.
- [factory.md](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/d9eb130adbf77bfe148db44f2c90eabf465e0871/docs/agents/factory.md#authority-reads): Outcome responsibility, Authority reads, Decision log, Item lifecycle, Control session Engineering choices. Lines 70-112 own the catch-up rules and line 145 owns the measurement paragraph.
- [pull-requests.md](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/d9eb130adbf77bfe148db44f2c90eabf465e0871/docs/agents/pull-requests.md): Rules and Verification gates.
- [blueprint.md](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/d9eb130adbf77bfe148db44f2c90eabf465e0871/docs/blueprint.md#adr-018-either-tool-implements-codex-reviews-every-pull-request-the-factory-runs-on-plans-not-metered-keys): ADR-018's approved decision and section 12 scope cuts. No external product capability from its historical discussion is assumed here.
- [decision-log.py](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/d9eb130adbf77bfe148db44f2c90eabf465e0871/scripts/decision-log.py): lines 30-66, 76-146, 149-233; its current transport, login classification, reaction evidence and exits. [Existing tests](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/d9eb130adbf77bfe148db44f2c90eabf465e0871/scripts/tests/test_decision_log.py) supply the subprocess fixture/testing precedent.
- [timeline/event.sh](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/d9eb130adbf77bfe148db44f2c90eabf465e0871/scripts/timeline/event.sh): header and vocabulary show milestone-only records and an external log path. It is unchanged.
- [Historical transcript script](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/268#issuecomment-6547449128): source read as text, not executed. It supports only the past transcript shape and deduplication method cited above.
- [Measurement order](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/264#issuecomment-6542232891), Order of changes after the results, is historical context. The later issue-specific no-cost decision owns the metrics for this plan; broader repository policy is not amended.
- [Tracker delivery decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7404348154): one change at a time, each tracker item in its own pull request. The later item-specific delivery split decision accepts two pull requests for this item while preserving tracker sequencing and measurement gates.
- Official GitHub REST documentation, read with `web.run` on 2026-12-04: [issue comments](https://docs.github.com/en/rest/issues/comments#list-issue-comments), [issue events](https://docs.github.com/en/rest/issues/events#list-issue-events), [issue-comment reactions](https://docs.github.com/en/rest/reactions/reactions#list-reactions-for-an-issue-comment). These support the named routes, pagination parameters and returned comment/event/reaction records. Synthetic fixtures pin the helper's handling of them; the docs do not establish atomic cross-page snapshots.

Provider documentation read on 2026-12-04 with Context7 and `web.run`, as evidence for candidates and limitations, not proof of working adapters:

- Claude [native monitoring](https://code.claude.com/docs/en/monitoring-usage), especially cloud telemetry and API-event correlation; [session data](https://code.claude.com/docs/en/sessions#export-and-locate-session-data), for the raw-format warning; [agent loop](https://code.claude.com/docs/en/agent-sdk/agent-loop), for model-response boundaries; [usage accounting](https://code.claude.com/docs/en/agent-sdk/cost-tracking#track-per-step-usage), for shared response IDs and placeholder per-step output values. The last page is used only for token semantics, not monetary measurement.
- Codex [non-interactive output](https://learn.chatgpt.com/docs/non-interactive-mode#make-output-machine-readable), [app-server](https://learn.chatgpt.com/docs/app-server#steer-an-active-turn), [telemetry](https://learn.chatgpt.com/docs/config-file/config-advanced#observability-and-telemetry), and [cloud](https://learn.chatgpt.com/docs/cloud). Native user-turn events, response telemetry and hosted execution are distinct surfaces; no account-level cloud-export entitlement is inferred.
- Antigravity [native hooks](https://antigravity.google/docs/hooks#postinvocation), [headless output](https://antigravity.google/docs/cli/headless/), and [Remote Agents limitations](https://antigravity.google/docs/remote-agents/#features-not-available-in-remote-agent-sessions). They establish different local and remote capabilities, not a universal export.

No Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behavior is relied upon by this plan.

## Resolved questions

Q3, split and tracker alignment, is settled by the delivery split decision. The [R16 decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7437938895) also settles Q2 and names Codex as the intended implementer. The ready label must follow Hari's tool designation before implementation claims the issue. The collector-first and helper-second sequence is unchanged from R2. This resolution does not approve implementation or supply missing native measurements.

## Gates after the initial collector release

1. **Q1, retained source readiness.** Complete the bounded native-contract work above for the four retained paths. Pin response identity, accepted human-request origin, non-overlapping token semantics, parent links, and completeness. The measured pilot windows alone do not qualify the complete baseline. This evidence does not block the initial collector projection release. Neither hosted follow-up requires an answer here.
2. **Implementing-tool ordering and plan approval.** Codex is the selected tool. The current label predates Hari's tool comment. Before implementation, Hari applies the label after his designation and approves the exact checked implementation plan. The Codex designation is on the issue. The current ready label predates that designation.

## Open questions for Hari

None. Exact-plan approval and the ready-label ordering are implementation gates. Whole-session source work and the complete matched baseline remain prerequisites for the helper merge.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope. An unresolved question affecting a pull request blocks that pull request under factory Item lifecycle step 3. Incomplete authority, source incompatibility, missing baseline evidence and cap exhaustion preserve their stated gates; no script output supplies permission to bypass them. This plan is a proposal for Hari's decision, not an approved implementation plan.
