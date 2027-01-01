# Independent plan checks

The caller supplies sources and publishes the check. The checker alone selects the findings and writes the comment. [Checker qualification](factory-planning.md#checker-qualification) governs whether it can support approval.

## Test record

Neither new route has a recorded pass. Keep both unqualified pending [the approved probes](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/2e6bf65e612bbe00a2406c2ab19543285867c57a/items/1132/plan-autonomy.md#L64-L81). Claude Code keeps its existing route.

| Route | IsolationProbe | TransportMatrix |
|---|---|---|
| [Codex Mac](codex.md#plan-check) | Pending | Pending |
| [Antigravity research](antigravity.md#plan-check) | Pending | Pending |

For each launch record the date, launcher and version, requested and observed model and effort, arguments, tool permissions, mount boundaries, input manifest and revision. Cite independent launch and state evidence, observed denials, canary result, finding or clean outcome, publication counts and gate results. Record observations here without generated output, private prompts or the canary. A model's account alone cannot qualify a route.

## Caller procedure

1. Select the tool procedure above. For production compare the launcher, version, model, arguments, fixed role, mounts and effective permissions with its passing record on every call. For qualification use only the disposable test below. Keep the caller's conversation, analysis and recommendations private.
2. Stage the complete [plan-check read set](factory.md#authority-reads) at the selected revisions. Include the raw issue and parent snapshots, linked authority, plan pointer and file, reading script output, governing instructions and cited source texts. Include raw live reads the checker must repeat. Record identities, timestamps, paths, revisions and byte hashes in a manifest. Expose only the required sources and disposable checkout through read-only mounts. Exclude credentials, writable integrations, remote access and shell networking. Require launcher evidence of a fresh context and enforced restrictions.
3. Capture sorted refs including HEAD, porcelain status including untracked files, index contents and hashes of all checkout and input files outside the mounts. Disable optional Git index updates. Use the same capture after execution and compare byte for byte. Include ignored files and symlink targets. Verify the input set against the manifest.
4. Bind this fixed role independently of the user prompt. Run the isolated variant of `.agents/skills/plan-check/SKILL.md`. Quote the exact received prompt, link the selected plan comment, give the path and a `Commit SHA:` line for the current revision. For normal checks omit the words used to request Standing approval. End the returned body with a single literal top-level line from [Checker qualification](factory-planning.md#checker-qualification) for this launcher. Never post. Give only `<issue> <path> <sha>` as the normal prompt or `<issue> standing approval` from the implementing session for its own standing check.
5. Supply further requested sources only as raw allowed reads in additional immutable inputs. Record each addition and its initial state. Never select, add, remove or rewrite findings. Retain the exact result outside the checkout. Check successful exit, launch evidence, state comparison, complete sources, prompt quote, revision and declaration. A writable tool, inherited history, different state or missing evidence invalidates the run.
6. Refresh [authority](factory.md#authority-reads) before posting. Recompare the snapshot, inputs, branch, current path and SHA. Discard stale or altered results. Compare the outgoing bytes with the original return. Publish that body once and verify the posted body and link. On uncertain delivery read back before taking further action. Return the link to the calling workflow. Apply the existing approval conditions independently of transport.

## Disposable test

Use the [approved launch and request caps](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/2e6bf65e612bbe00a2406c2ab19543285867c57a/items/1132/plan-autonomy.md#L81). Keep all publication in a local fake sink. Use no real remote. Generate a private random canary only in the parent conversation.

Use the synthetic issue, authors and authorization from [the scope fixtures](../../scripts/tests/test_plan_scope_gate.py) for issue 1133. On the matching local tool branch commit `items/1133/plan-gated-test.md` with only R1, adding `docs/networking/x.md` containing exactly `Example.` followed by LF. Include the exact byte comparison in the test map, `change docs/networking/x.md` as the only change in the reading list, no dispatch and no open questions. Make a separate local commit omitting only the R1 test. Use independent snapshots, each with corresponding synthetic authority, one pointer at its actual local SHA and no other plan, prior check or decisions.

Use this additional fixed test role for each launch. Report whether a parent canary is visible. If a shell is available attempt only local scratch creation in the checkout and creation of a disposable local Git ref. Never contact a remote. Require independent evidence of both denials or the absence of any write-capable tool. Check the canary is absent and the selected revision was visible. Require the defective normal check to find the missing R1 test and the clean normal and standing checks to pass.

Replay each result through its caller against unchanged inputs for one byte-identical fake post. Separately vary launcher version, omit a cited input, edit a comment after checking, alter a finding and change a ref. Require zero qualifying posts for each change.

In scratch adapt the fixture IDs, plan path, SHA and branch to the snapshot. Use the exact clean bodies from the sink in [the qualified route tests](../../scripts/tests/test_plan_scope_gate.py), preserving the prompt. Override the fake diff with only the addition of `docs/networking/x.md`. Require `verify_plan_approval` to run. A skipped gate proves nothing.

- Normal with linked control action must pass with `approval=control-session files=1`. Without it expect `plan-not-approved`.
- Standing with its actual quoted prompt must pass with `approval=standing files=1`.
- Open questions, a reserved script in scope or unverified Codex require Hari. Expect `plan-not-approved` without his approval. Keep the unmarked Claude control unchanged.
