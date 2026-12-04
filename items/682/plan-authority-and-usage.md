# Authority catch-up and session usage contract-grade plan

This plan proposes a mechanical issue-reading helper and a session usage collector. The helper reports evidence; the reading session still decides authority and selects a plan. Collector source access and the measurement interpretation remain decisions for Hari before implementation.

Revision: R1. Date: 2026-12-04.

Base `main`: `e59c6641598022e9530733a679f4a6cc8c275a91`.

Plan branch: `codex/682-plan`. Set name: `Authority catch-up and session usage`.

## Goal and authority

Reduce repeated mechanical issue reads without losing required evidence. Establish a bounded measurement before adopting the helper; claim no saving from its existence or from synthetic tests.

Authority, in creation order:

1. [Issue 682](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682), body read at `updated_at=2026-12-04T07:12:03Z`, proposes Parts A and B and leaves session access and credit interpretation open.
2. [Collector permission](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7404363108), created `2026-12-04T07:11:05Z`, records Hari's permission for this collector only. It requires the factory's measurement paragraph to change. It does not authorize the elapsed-time collector proposed elsewhere.
3. The [tool comment](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7404383285) names Codex. It is not a decision or plan approval. The label event was `2026-12-04T07:11:50Z`; the tool comment was created `2026-12-04T07:12:03Z`. Implementation must resolve that ordering under the existing assignment rule; this planning session claims no implementation assignment.

There is no existing contract-grade plan or approved split on this issue at this snapshot. The candidate is the whole issue. The user explicitly requested this planning session. No child issue is created here.

The [measurement-method issue](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/331), [ordering-gap issue](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/87), and [efficiency tracker](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687) are context, not automatically adopted decisions on this issue. Their unresolved interactions are listed below. This plan does not change the scenario inventory, any experiment or any verdict.

## Ordered scope and dependencies

Two components need separate implementation and review. This proposed split needs Hari's approval and resolution of Q3, because the tracker says each item lands in one pull request.

| Order | Pull request | Allowed files | Prerequisite |
|---|---|---|---|
| 1 | Session usage collector | New `scripts/session-usage.py`; new `scripts/tests/test_session_usage.py`; `docs/agents/factory.md`, only its closing Item lifecycle measurement paragraph | Q1 and Q2 answered; source evidence and tool assignment settled |
| 2 | Mechanical issue catch-up | New `scripts/issue-context.py`; new `scripts/tests/test_issue_context.py`; `docs/agents/factory.md`, only Authority reads and Decision log helper pointers | Collector merged and bounded pre-helper baseline preserved; Q3 settled |

Both pull requests leave `scripts/decision-log.py` and its tests intact. The new helper extends the capability without replacing the existing confirmation authority or changing its command. Internal reuse of its transport functions is permitted; its login-only classification must not substitute for the new helper's trust marking. Private code organization is the implementer's choice within the allowed files.

All other paths must remain unchanged, including AGENTS.md, skills, workflows, hooks, timeline scripts, package manifests, `src/`, `tests/`, `infra/`, `scenarios/`, `results/`, and historical item state files. The new Python tests live under `scripts/tests/`, not the .NET `tests/` directory. No dependency or service is added. Only the plan file is committed by this planning session.

Size estimates dated 2026-12-04, based on the existing decision log, its CLI tests and the contracts below: collector, 350-600 changed lines across 3 files; issue helper, 650-1,050 changed lines across 3 files. These are estimates, not limits or measured implementation sizes. The repeated factory path is intentionally changed in disjoint sections.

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

### Proposed source boundary, subject to Q1

Use explicit local Claude transcript files as the first supported source. This is the issue's fallback, not a claim that the proposed cloud API is accessible. The historical script in the [planning measurement record](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/268#issuecomment-6547449128) supplies a concrete source shape: assistant records contain `message.id`, `message.model` and `message.usage` with input, output, cache-read and cache-creation tokens. It keeps the last usage record for each message ID. This session read that script as text and did not run it.

That source does not establish a provider turn count, thinking-token count, duration, list-price cost, total expected subagent count, or subscription credits. Do not manufacture those fields from assistant message counts or timestamps. The proposed first version outputs null for those unavailable measurements and explicitly states the limits. Thus it can establish a token baseline but cannot establish catch-up turns or credit savings. Accepting this narrower first version is Q1 and Q2, not an implicit decision by the planner.

No cloud API adapter, hook, automatic transcript discovery, Codex transcript adapter or undocumented REST endpoint is included. If Hari requires native cloud result records now, revise this contract against an accessible, redacted source example and its field semantics before implementation. Do not reinterpret the shape below as a cloud API schema.

### External contracts

```text
python3 scripts/session-usage.py --manifest ABS
```

No abbreviated flags. A manifest is a JSON object with exactly `version:1` and `sessions`, an array of 1 to 3 objects. Each session object has exactly:

```json
{
  "session_id": "synthetic-session-a",
  "role": "planning",
  "source": "claude-transcript",
  "threads": [
    {"thread_id":"main","kind":"main","path":"/absolute/transcript.jsonl"},
    {"thread_id":"reader-a","kind":"subagent","path":"/absolute/subagent.jsonl"}
  ]
}
```

Session and thread IDs are caller-supplied opaque nonempty ASCII strings of at most 100 characters matching `[A-Za-z0-9._-]+`. They are aliases, not filenames. Session IDs are unique; thread IDs are unique within a session. Roles are exactly `planning`, `plan-check`, `implementation`, `control` or `review`. Each session has exactly one main thread and up to 7 explicitly listed subagent threads. Paths are absolute existing regular files outside all worktrees of this repository; resolve symlinks and reject duplicate resolved paths across the manifest. Never scan `~/.claude`, infer other sessions or open a URL. The caller must list all known threads and disclose missing ones in the measurement comment; the script cannot prove all subagents were supplied.

Transcript input is UTF-8 JSON Lines: one JSON object per nonempty line. Ignore non-assistant records after validating that the line is an object. For an assistant record, `message` must be an object. A message without `usage` is ignored as having no measurement. With `usage`, require a nonempty string `message.id`, nonempty string `message.model`, and an object with the four keys `input_tokens`, `output_tokens`, `cache_read_input_tokens`, `cache_creation_input_tokens`. Each value must have Python type `int`, not `bool`, and be nonnegative. Extra source fields are ignored. Do not use a UUID fallback or treat missing counts as zero. Identical IDs within a thread replace the earlier full usage object with the later one; IDs in different threads are independent. A model change for the same ID is invalid. Do not include source prompt/message content in output.

Stdout is one JSON object with exact keys `version:1`, `sessions:[...]`, `notice:"Recorded usage is not subscription cost or proof of savings."`, terminated by a newline. Each session report has exactly:

```json
{
  "session_id":"synthetic-session-a",
  "role":"planning",
  "source":"claude-transcript",
  "coverage":"listed-transcripts-only",
  "threads":[],
  "totals":{
    "api_messages":0,
    "input_tokens":0,
    "output_tokens":0,
    "cache_read_input_tokens":0,
    "cache_creation_input_tokens":0
  },
  "num_turns":null,
  "thinking_tokens":null,
  "duration_ms":null,
  "list_price_usd":null,
  "subscription_credits":null,
  "subagent_count":null,
  "listed_subagent_count":0
}
```

`threads` contains `{thread_id,kind,models,api_messages,input_tokens,output_tokens,cache_read_input_tokens,cache_creation_input_tokens}`. Models are sorted unique strings from measured messages. Threads retain manifest order; sessions retain manifest order. `totals` sums threads by field, with `api_messages` the count of unique `(thread_id,message.id)` values. Input and cache categories are separate; no combined token total or double-counted thinking total is emitted. No transcript paths, prompt text, dates inferred from unrelated records, prices or rate tables appear in output.

Exit `0` means the supplied bounded transcripts parsed completely, not that the session or source inventory is complete. Exit `2`, empty stdout and stderr `session-usage: invalid input` means bad arguments, manifest or paths. Exit `3`, empty stdout and stderr `session-usage: incomplete data` means unreadable/malformed transcript, invalid measurement, empty measured thread, resource-bound exhaustion or stdout write failure. Compute the whole report before emitting it; do not publish a partial total on failure. Shell redirection may create an empty destination even when the program fails, so the caller checks exit status before retaining or publishing output.

### Numbered requirements and enforced checks

1. WHEN a manifest is read, THEN validate the exact supported shape, identifiers, role, source, paths and thread inventory above. Explicit inputs only; no network calls or automatic retrieval. Reject unsupported schema versions rather than guessing.
2. WHEN parsing transcripts, THEN count the last complete usage record for each message ID per thread. Validate every measured record, including overwritten records. Reject invalid numeric fields, absent identity, invalid JSON and model conflicts; never silently skip damaged usage.
3. WHEN reporting totals, THEN sum only the listed unique message identities, retain role and model identity, and expose source coverage and unavailable measurements exactly as above. A valid zero token count is 0; an unavailable measurement is null. Message count is never relabelled turn count.
4. WHEN the source exceeds 100,000 nonempty lines or 100 MiB in any one transcript, THEN return incomplete data. Bounds are proposed workload policy, not measured runtime. No retries or unbounded directory traversal. Exhaustion action: `record the gap and continue` with independent work only; no baseline is declared complete and the adoption gate stays blocked.
5. WHEN the collector is used for the baseline or later comparison, THEN preserve its exit status and sanitized output in the issue or pull request discussion before an ephemeral workspace disappears. Do not commit output or raw transcripts. No automatic public posting is built into the script.

### Test map

All fixtures are synthetic. Acceptance uses temporary files and no private session data.

| Requirements | Named test | Inputs and literal expected result |
|---|---|---|
| 1 | `test_manifest_contract` | One session/main thread is accepted. No sessions, 4 sessions, duplicate ID/path, relative path, repository path, missing main, 9 threads, unsupported source, unknown role, unknown version or extra manifest key gives exit 2 and empty stdout. Cases at 3 sessions and 8 threads pass. |
| 2,3 | `test_last_usage_per_thread` | Main message m1 first `(1,2,3,4)`, then `(10,20,30,40)`; main m2 `(1,2,3,4)`; subagent m1 `(5,6,7,8)`, in input/output/cache-read/cache-creation order: main `(11,22,33,44)`, subagent `(5,6,7,8)`, totals `(16,28,40,52)`, `api_messages:3`, `listed_subagent_count:1`. |
| 2 | `test_invalid_usage` | Each of the four fields at -1, 0 and 1: -1 fails with exit 3; 0 and 1 pass. Missing field, null, boolean, float, string, missing ID/model, model conflict, non-object line and malformed JSON each give exit 3 with no report. An invalid overwritten usage still fails. |
| 2,3 | `test_streaming_and_empty` | Non-assistant records and assistant records without usage don't increment counts. Two identical m1 usage records count once. A thread with no measured message gives exit 3, not a zero-token session. One measured message with four zero values passes with `api_messages:1`. |
| 3 | `test_unavailable_is_not_zero` | Valid measured transcript: `num_turns`, `thinking_tokens`, `duration_ms`, `list_price_usd`, `subscription_credits` and `subagent_count` are null; coverage is `listed-transcripts-only`. Source paths and prompt sentinel `PRIVATE_PROMPT` are absent from stdout/stderr. |
| 4 | `test_source_bounds` | Line counts 99,999/100,000 pass; 100,001 fails. Byte counts immediately below/at 104,857,600 pass and above fail, using mocked size/read boundaries to avoid huge fixtures. Failures give exit 3 and empty stdout. |
| 1,5 | `test_no_implicit_io` | Fake network/process entry points fail if called; only manifest-listed transcript paths are opened. A transcript read failure produces no report. Valid output round-trips through JSON with exact declared keys. |

### Exact documentation change

Replace only the closing paragraph of factory Item lifecycle with this text after the collector choice is approved:

> When an item closes, Hari records his own time in one line on its issue, for example `Hari time: 1.5 h`. The per-session usage collector permitted by [issue 682's decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7404363108) is the exception to the original decision to add no measurement script now. Its supported inputs and unavailable fields are described by `scripts/session-usage.py --help`. This permission does not authorize an elapsed-time collector or routine allowance measurement. Comment history remains the record, and factory-outcome counts join the escape script planned with issue 17. Basis: [issue 85, decision 12](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/85#issuecomment-6284948629).

## Deployment assumptions and premerge readiness

No infrastructure, container image, Kafka behavior or Azure capability changes. Fresh versus already-open connections and idle versus load do not apply to these local scripts. GitHub reads use fresh CLI processes against the REST API; there is no load experiment.

The helper's required response fields and pagination are supported by the official GitHub references below and exercised through mocked CLI responses. Remote access can still fail; incomplete reads are a supported failure, never evidence of approval. The snapshot does not claim an atomic GitHub transaction. A later authority change still requires the existing refresh and session judgment.

Collector input availability and semantics are **unverified deployment assumptions**, not covered by synthetic tests. No accessible Claude cloud session API tool was found in this planning session. The historical transcript script establishes a past source shape, not current availability or completeness. Before the collector merges, its implementing session must validate one explicitly supplied, redacted current transcript against the contract, with the owner confirming that the known main/subagent inventory is supplied. Capture only numeric/source-shape evidence and limitations. Maximum one session and 8 listed threads for this readiness check; missing or incompatible data blocks merge and returns Q1 for decision. No schema adaptation without a plan revision.

The helper must not be adopted before the baseline below exists. Source access and a durable evidence location must be resolved before implementation starts, not left until the helper merges. A source that provides only tokens does not establish turns or credits; Q2 governs the limited use, and no risk is accepted by this document.

## Measurement procedure and deferred work

Proposed bounded measurement, subject to Q1-Q3: after collector merge and before helper merge, collect the most recent completed available repository session for each of planning, plan-check and implementation, at most one per role. Select by completion time from the supplied session inventory, with lexical session ID as tie-breaker. Preserve missing roles as unavailable; do not substitute a different role or scan unrelated projects. The source-owning session supplies the inventory and completion timestamps, which the transcript collector itself does not infer. Run the collector once over at most 3 sessions and 8 threads per session. No agent replay or newly paid model run is authorized.

The baseline record links the collector commit, source type, aliases, roles, inventory selection basis and sanitized output. It states collection coverage, missing roles, absence of a catch-up-specific phase measure, and unavailable turns/credits. It cannot substantiate improvement from three observational sessions. Whether that limited baseline permits helper adoption is Q2; without an answer, missing evidence blocks the helper merge. After helper adoption, apply the same bounded collection once to the next real item before starting the next tracker item. The responsible successor is that item's implementing session, with its control session coordinating the handoff if present. If no usable comparable measurement exists, record the gap and stop the next efficiency change for Hari's decision.

| Deferred item | Evidence and reason | Owner, stage, bound and completion gate |
|---|---|---|
| Baseline and after-change collection | Requires the chosen source and collector, so executable measurement follows collector availability. It is not a scenario-verdict prerequisite; it is a helper-adoption/next-efficiency-change prerequisite. Source-readiness work remains premerge. | Collector implementer records the baseline before helper merge; next real item's implementer records after-change evidence. Bounds above. Exhaustion action `record the gap and continue` only for independent work, with adoption/next-change gate retained. Completion is a linked sanitized discussion record, not a claim of saving. |
| Native cloud result import and durable automated retrieval | The issue describes an undocumented block but supplies no reproducible export schema or accessible retrieval interface here. Optional only if Q1 expressly adopts the transcript fallback; otherwise this is a blocker to resolve before implementation. | A later session explicitly authorized by Hari supplies source evidence and a revised contract. No execution or workload allowance is granted for this investigation by this plan. Missing support blocks any claim of automatic durable cloud collection or measured turn savings. |
| Credit-based comparison and catch-up phase turns | The historical measurement decisions distinguish Codex credits from unpriced Claude tokens. A transcript message count does not establish a turn or a catch-up phase. | Q2 must set the interpretation before adopting a limited baseline. No conversion rates, discount model, new replay or saving threshold is invented. Any later adapter/measurement needs its own approved contract and bounds. |
| Ordering-policy resolution | Issue 87 tracks policy gaps outside this helper's evidence contract. | Its assigned successor resolves them before automated approval action. No such action is authorized here; it is not a scenario-verdict or read-only-helper gate. No execution workload is included. |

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
2. **Stricter than the parent.** There is no approved parent split. The proposal adds explicit schemas, fail-closed I/O, path/identity validation and workload limits to the issue's trust-root testing requirement. They are proposed contract choices for approval, not existing policy claims. The transcript-only source is a narrower scope requiring Q1; it must not be silently treated as fulfillment of native cloud collection. No verdict or merge gate is relaxed.
3. **Dependencies outside main or this pull request.** Python/gh and current GitHub response contracts are the existing execution surface, with mocked offline transport tests. Collector inputs are external and not supplied by this change; the historical script is source evidence only. Source-readiness and baseline completion are explicit prerequisites. The second pull request depends on the first and its evidence. No test is allowed to assume future cloud API fields, hooks or a new workflow.

## Sources

Repository sources are at the full base SHA above unless stated otherwise. The checker reads only the cited sections and relevant members.

- [AGENTS.md](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/e59c6641598022e9530733a679f4a6cc8c275a91/AGENTS.md): GOVERNANCE, Implementer and reviewer, GitHub issues and pull requests, Before opening a pull request, and Writing standards.
- [factory.md](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/e59c6641598022e9530733a679f4a6cc8c275a91/docs/agents/factory.md#authority-reads): Outcome responsibility, Authority reads, Decision log, Item lifecycle, Control session Engineering choices. Lines 68-106 own the catch-up rules and line 134 owns the measurement paragraph.
- [pull-requests.md](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/e59c6641598022e9530733a679f4a6cc8c275a91/docs/agents/pull-requests.md): Rules and Verification gates.
- [blueprint.md](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/e59c6641598022e9530733a679f4a6cc8c275a91/docs/blueprint.md#adr-018-either-tool-implements-codex-reviews-every-pull-request-the-factory-runs-on-plans-not-metered-keys): ADR-018's approved decision and section 12 scope cuts. No external product capability from its historical discussion is assumed here.
- [decision-log.py](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/e59c6641598022e9530733a679f4a6cc8c275a91/scripts/decision-log.py): lines 30-66, 76-146, 149-233; its current transport, login classification, reaction evidence and exits. [Existing tests](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/e59c6641598022e9530733a679f4a6cc8c275a91/scripts/tests/test_decision_log.py) supply the subprocess fixture/testing precedent.
- [timeline/event.sh](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/e59c6641598022e9530733a679f4a6cc8c275a91/scripts/timeline/event.sh): header and vocabulary show milestone-only records and an external log path. It is unchanged.
- [Historical transcript script](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/268#issuecomment-6547449128): source read as text, not executed. It supports only the past transcript shape and deduplication method cited above.
- [Credit repricing and amendment](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/264#issuecomment-6544062669), Rules amendment and Not priced; [measurement order](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/264#issuecomment-6542232891), Order of changes after the results. Historical prices are not copied into the collector. These linked decisions are context pending explicit adoption/interpretation on this issue.
- [Tracker delivery decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7404348154): one change at a time, each tracker item in its own pull request. Its interaction with this proposed component split is Q3, not automatically resolved by this plan.
- Official GitHub REST documentation, read with `web.run` on 2026-12-04: [issue comments](https://docs.github.com/en/rest/issues/comments#list-issue-comments), [issue events](https://docs.github.com/en/rest/issues/events#list-issue-events), [issue-comment reactions](https://docs.github.com/en/rest/reactions/reactions#list-reactions-for-an-issue-comment). These support the named routes, pagination parameters and returned comment/event/reaction records. Synthetic fixtures pin the helper's handling of them; the docs do not establish atomic cross-page snapshots.

No Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behavior is relied upon by this plan.

## Open questions for Hari

1. **Collector source and missing turn measurements.** Approve the pinned local-transcript fallback as a first version, with unavailable turn/duration/thinking/cost fields explicitly null, or require cloud result exports now? Recommendation: the fallback only if its limitations are acceptable and a current redacted transcript plus known thread inventory can be supplied before merge. A cloud-first choice requires an accessible sample, field meanings and a revised source contract; this session cannot verify them. This is an unverified source-availability assumption, not an accepted risk.
2. **Meaning and timing of the baseline.** May the limited Claude token baseline permit adopting the helper while turn/credit savings remain unmeasured, and how should this apply the measurement-method decisions? Recommendation: keep tokens as diagnostic evidence only, never convert them to subscription credits or infer savings; retain a decision before the next efficiency change when comparable credit/turn evidence is absent. Approve the proposed bounded baseline/after procedure or supply the intended measurement source and method. This plan does not settle the subscription cache discount.
3. **Split and tracker alignment.** Approve collector then helper as two pull requests for this item, with baseline before helper adoption, and record the corresponding tracker adoption/amendment; or choose one tracker pull request and require the collector/baseline to be prepared and reviewed before that combined merge. Recommendation: the component split under factory Item lifecycle, without beginning the next tracker item in between. The tracker decision is not adopted on this issue and is not silently overridden here.
4. **Implementation tool ordering.** The label preceded the Codex comment. Before an implementation session claims the work, record the intended Codex assignment through the repository's existing approval/assignment process. The current request explicitly authorizes planning; it does not alter that historical event order.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope. An unresolved question affecting a pull request blocks that pull request under factory Item lifecycle step 3. Incomplete authority, source incompatibility, missing baseline evidence and cap exhaustion preserve their stated gates; no script output supplies permission to bypass them. This plan is a proposal for Hari's decision, not an approved implementation plan.
