Revision: 2

# Plan: correct the token audience of the H02 log read, and name the failing command (h02-lag-log-audience)

The first read of the Azure lag log failed, and its log does not say why. One small pull request asks for the token audience that Microsoft's REST API index names, and makes a failed read name the command, its exit status and a known error code. Two of the three approved reads are left, and this plan sets how they are used.

**Read this first.** Microsoft's pages disagree about the token audience. S1 names the new value, and S2 names the old one for this kind of login. That the old value caused the failure is an inference. A second risk stays: one Microsoft page warns that this API can refuse a service principal (section 7, N2). If that happens, the next read says so by name, and Hari then chooses another route.

Base commit: `main` at `2454e7cda54031827f96bc190cbad57d1d8bea95`. Every repository citation is read at that commit. Plan branch `claude/1078-plan`. "Log plan" means `items/1078/plan-h02-lag-log.md` at `dfba1bf6826103ffb20a33b2f01b15e1003fe24e`, as [approval 8166251036](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8166251036) changes it.

## 1. Goal and authority

The issue's `Outcome`, quoted:

> A published result says whether the client's `consumer_lag` agrees with the lag that Azure logs for the same partition and consumer group, while a consumer falls behind and catches up, and what each of the two reports after the consumer group stops.

The issue's `Acceptance criteria`, quoted and numbered by this plan:

> 1. Each compared pair of values is for the same consumer group and partition, and the result states how the two times were matched.
> 2. The result states each side's definition of lag, and separates a difference that the definitions explain from one that they do not.
> 3. The result states what the client and the Azure log each report after the group has stopped.
> 4. The result names the log format and table it used, and says that the format the project normally uses does not name the partition or the consumer group.
> 5. The older log format applies only to the H02 runs that an approved plan names, and every other run keeps the current setting.
> 6. No agent session holds Azure credentials to read the log, and what is published from it holds no subscription or tenant ID.
> 7. Every Azure run is named, with its cap, in an approved plan or in a decision by Hari, and followed a passing local rehearsal of the same `main` commit.
> 8. Hari has approved the expected outcome before the dispatch, and the verdict after it.

This plan serves the outcome by making the log readable, and it keeps criterion 6. The H02 run waits for this read (h02-run plan, `items/1078/plan-h02-run.md` at `aebce808389a73a52a3f8f33cf8351ed16b94a43`, section 9, run 4).

Authority, in creation order (`python3 scripts/decision-log.py --issue 1078 --issue 1061`, 2026-12-29, exit 0):
- The issue body, split entry 5 of #1061, with `Predecessor PRs: none`. `ready-for-agent` is on #1061 (`haripraghash`, 2026-12-28T11:23:09Z).
- [Decision 8165634851](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8165634851), which adopts [8143867528](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8143867528) point 3: a read-only, dispatch-only workflow queries the workspace with the scenario identity.
- [Approval 8166251036](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8166251036) of the log plan: at most 3 reads of the smoke, risks D1 to D3 accepted for them, and no rehearsal for these reads.
- [Approval 8174774309](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8174774309) of the h02-run plan. This plan changes nothing in it.

Context, not authority: [control action 8175966117](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8175966117) reports the failure and suggests this scope. [Handoff 8175972629](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8175972629) asks Hari for two token checks. No answer was recorded when this plan was written.

What this plan amends in the log plan: the `--resource` value in 3.3, the failure line in 3.4, and the rules for the reads that are left in 3.6. Everything else in it stands.

Approval route. The plan names runs of a workflow that reaches Azure, so it is reserved to Hari (docs/agents/factory-control.md "Plan approval", reserved item 4). His `## Approval` needs the line `Confirmation: thumbs-up required` and his thumbs-up (docs/agents/factory.md "Item lifecycle" step 3).

## 1a. Plan template

```
Item: H02 client consumer_lag against the Azure lag log: repair of the log reader
Hypothesis: none.
Decision rules: none.
Configurations: none changed.
Fault injected: none.
Measures: unchanged.
Repeats: none. Nothing new runs on Event Hubs.
Repeat timeline: not applicable; no configuration, stop, load or window changes.
Harness changes needed: one value and the failure line of an existing script.
Enforced checks: none added or changed. Which input fails, and with which reason, stays the same.
Expected outcome file: none.
```

## 1b. What the failed read shows

[Run 52456869755](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52456869755), read 1 of 3, on `main` at the base commit, 2026-12-29 (`GET actions/runs/52456869755`, its `/jobs`, and the log of job 162276137159):

- The step `Read the consumer lag rows` started its script at 05:50:25.72Z and printed `h02_lag_log_failed reason=query_failed` at 05:50:29.43Z. No time limit was reached.
- The script reads the workspace ID before it calls `az`, and stops with `workspace_id_invalid` when the ID is absent or malformed (`extract`, `workspace_resource_id`). It got past that. So the secret holds a workspace ID of the right form, and risk D3 of the log plan is settled.
- It does not show which `az` command failed, or why. `query_failed` covers both commands (`az`). It also covers a failed login renewal in the `az` wrapper, which exits 1 and prints a fixed label that the script hides (`scripts/azure-cli-session/az`, `main`).

Likely cause (inference): the token request for `https://api.loganalytics.azure.com`. Microsoft's REST API index, S1, says of both query hosts: "The token audience stays `https://api.loganalytics.io` for both." The page the log plan used, S2, says under "Client credentials flow", the flow this workflow uses, to use the `.azure.com` value, but its request examples use the `.io` value. Both pages were updated on 2026-11-19.

## 2. Scope

One pull request, `h02-lag-log-audience`. Files allowed to change:

1. `infra/scripts/phase/h02_lag_log.py`
2. `infra/scripts/tests/test_h02_lag_log.py`
3. `docs/operations/h02-lag-log.md`: only the sections "The query", "Failures" and "Runs and the five questions".

No other path changes. In particular, these stay as they are: `.github/`, `scripts/`, `infra/persistent/`, `infra/ephemeral/`, `infra/cluster/`, `infra/scripts/phase/c18_attribution_extract.py`, `docs/adr/`, `docs/blueprint.md`, `scenarios/`, `results/`, `src/` and `tests/`.

**Alongside `h02-run-compare`.** That pull request is in progress. It adds a new section to file 3 and may not change file 1 (h02-run plan, 2.1 and 2.3). This pull request adds no section to file 3 and leaves its title, opening paragraphs, "What it publishes" and "Deadline" unchanged. Whichever pull request merges second first brings `main` into its branch, keeps both texts, and runs its checks again. Neither waits for the other.

## 3. External contracts

### 3.1 The token audience

The second command of the log plan's 3.3 becomes the following. Only the value of `--resource` differs. The query host stays `https://api.loganalytics.azure.com`.

```
az rest --method post --url https://api.loganalytics.azure.com/v1/workspaces/<customerId>/query --resource https://api.loganalytics.io --headers Content-Type=application/json --body @<file> --output json --only-show-errors
```

The first command, the query text and the output files do not change.

### 3.2 The failure line

A failure of an `az` command prints this one line to standard error:

```
h02_lag_log_failed reason=<reason> command=<command> exit=<exit> code=<code>
```

It applies to `query_forbidden` and to `query_failed`, and to nothing else. Every other reason keeps today's line, `h02_lag_log_failed reason=<reason>`. The reasons themselves, and when each applies, stay as they are.

| Field | Value |
|---|---|
| `command` | `workspace` for `az monitor log-analytics workspace show`, `query` for `az rest` |
| `exit` | the command's exit status as a whole number; `time_limit` when the script's own 90 s limit ends it; `not_started` when it cannot be started |
| `code` | every code of 3.3 that the command's standard error holds, each once, in the order of 3.3, joined by a comma without a space; `none` when it holds none, or when `exit` is `time_limit` or `not_started` |

When the query command succeeds and its answer is not JSON, the line is `h02_lag_log_failed reason=query_failed command=query exit=0 code=none`.

A code counts only as a whole word: the character before it and the character after it are not a letter, a digit or an underscore. Case matters. The script prints the text of its own list and never a piece of the command's output, so no ID or resource name can leave.

### 3.3 The closed list of codes, in this order

| Group | Codes | Source |
|---|---|---|
| Login wrapper | `azure_cli_session_timeout`, `azure_cli_session_authentication_failed`, `azure_cli_session_assertion_expired`, `azure_cli_session_configuration_invalid`, `azure_cli_session_control_rejected` | `scripts/azure-cli-session/az` |
| Token request | `AADSTS500011`, `AADSTS500014`, `AADSTS50001`, `AADSTS50105`, `AADSTS65001`, `AADSTS700016`, `AADSTS7000112` | S5 |
| Query service | `InsufficientAccessError`, `UnauthorizedClient`, `AuthorizationFailedError`, `InvalidAuthenticationTokenAudience`, `InvalidAuthenticationToken`, `AuthenticationFailed`, `BadArgumentError`, `SyntaxError`, `PathNotFoundError` | S3, S4 |
| Azure Resource Manager | `AuthorizationFailed`, `ResourceNotFound`, `ResourceGroupNotFound`, `SubscriptionNotFound` | S6 |
| Network | `NameResolutionError`, `NewConnectionError`, `ConnectTimeoutError`, `ReadTimeoutError`, `ProxyError`, `SSLError` | S7 |

### 3.4 The two reads that are left

These rules replace the log plan's 3.6 for the reads of `c09s-52369573744-1` after run 52456869755. The cap stays 3 in total, so 2 are left. The control session of #1061 dispatches each on `main` and records it in a `## Control action` comment. Reads of the later H02 run keep the rules that the h02-run plan gives them.

| Read | Workflow and input | Allowed when |
|---|---|---|
| 2 | `h02-lag-log.yml`, `source_run_id` `c09s-52369573744-1` | this pull request has merged, and no comment by Hari or decision says that the token check for `https://api.loganalytics.io` failed |
| 3 | the same | read 2 ended without success, under the rules below |

- Read 3 may follow at once when read 2 failed before the `extract` step, or with `source_run_unreadable`, or with `exit=124` or `exit=time_limit`. These can pass by themselves.
- After any other failure, read 3 waits for a decision by Hari. The control session brings him the failure line and what it means.
- Exhaustion action: record the gap and continue. The gap goes to Hari with the failure lines, because the H02 run waits for it.

`query_forbidden` no longer leads straight to a new role. With `UnauthorizedClient` in `code`, the service refused the kind of login (S3), which a role may not cure (inference).

After the first successful read, the control session posts the five answers of the log plan's 3.5, unchanged.

### 3.5 The document

`docs/operations/h02-lag-log.md` states: in "The query", the token audience next to the query host, and that the two differ on purpose, with a link to S1; in "Failures", the line of 3.2, its fields and the list of 3.3; in "Runs and the five questions", read 1 with its link and result, and the rules of 3.4 with a link to the approval of this plan.

## 4. Requirements

- R1. WHEN every input is valid THEN the script runs the same two commands as today, except that the second has `--resource https://api.loganalytics.io`.
- R2. WHEN an `az` command exits with a status other than 0, reaches the 90 s limit or cannot start THEN the script prints the one line of 3.2, with the command, the exit value and the codes, and exits 1.
- R3. WHEN the query's answer is not JSON THEN the line ends with `command=query exit=0 code=none`.
- R4. WHEN standard error holds a listed code as a whole word THEN `code` holds it, once and in list order; WHEN it holds only other text, or a listed code inside a longer word, THEN `code` is `none`.
- R5. WHEN a failure has another reason THEN its line is unchanged.
- R6. WHEN the script fails THEN its output holds no ID, no resource name and no other text of a command's standard error, and no output file exists.

## 5. Invariants and safety rules

- The reasons, the two forbidden markers and every check of a row stay as they are. No failure becomes a success.
- The workflow file does not change. It keeps `workflow_dispatch` only and the `main` check (AGENTS.md hard safety rules 8 and 9).
- No agent session holds Azure credentials (rule 3). Tests replace `az` with a fake. No ID enters the repository, a log or an artifact (rule 7).
- The script still only reads.
- Standing fixture rule. When an existing test's fixture is rejected by a check this plan adds or tightens, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The implementation notes list each change with the check that forces it. Model: [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2. Expected under (b): `test_commands` and `test_command_failures` only.

## 6. Test map

All in `infra/scripts/tests/test_h02_lag_log.py`, with its existing synthetic fixture. "Line" is the whole of standard error after `h02_lag_log_failed `.

| Req | Test | Input | Expected |
|---|---|---|---|
| R1 | `test_commands` | the fixture | the literal argument list, with URL host `https://api.loganalytics.azure.com` and `--resource` `https://api.loganalytics.io` |
| R2 | `test_command_failures`, for command 0 (`workspace`) and 1 (`query`), written `C` | exit 1, `InsufficientAccessError` | `reason=query_forbidden command=C exit=1 code=InsufficientAccessError` |
| R2 | the same | exit 1, `AuthorizationFailed` | `reason=query_forbidden command=C exit=1 code=AuthorizationFailed` |
| R2 | the same | exit 1, `other` | `reason=query_failed command=C exit=1 code=none` |
| R2 | the same | exit 3, `ResourceNotFound` | `reason=query_failed command=C exit=3 code=ResourceNotFound` |
| R2 | the same | exit 124, `azure_cli_session_timeout` | `reason=query_failed command=C exit=124 code=azure_cli_session_timeout` |
| R2 | the same | `subprocess.TimeoutExpired('az', 90)` | `reason=query_failed command=C exit=time_limit code=none` |
| R2 | the same | `FileNotFoundError('az')` | `reason=query_failed command=C exit=not_started code=none` |
| R3 | `test_command_failures` | query output `{` | `reason=query_failed command=query exit=0 code=none` |
| R4 | `test_failure_codes`, query command, exit 1 | each of the 31 codes of 3.3 alone, from a literal list in the test that also equals the script's list | `code=` that code |
| R4 | the same | `AuthorizationFailedError` | `reason=query_forbidden`, `code=AuthorizationFailedError` |
| R4 | the same | `Forbidden({"error":{"code":"InsufficientAccessError","innererror":{"code":"UnauthorizedClient"}}})` | `reason=query_forbidden`, `code=InsufficientAccessError,UnauthorizedClient` |
| R4 | the same | `SyntaxError BadArgumentError SyntaxError` | `reason=query_failed`, `code=BadArgumentError,SyntaxError` |
| R4 | the same | bytes `ff 20` then `SSLError` | `code=SSLError` |
| R4 | the same | `AADSTS5000111`; `AADSTS999999`; `xSSLError`; `SSLError_x`; `sslerror`; empty | `reason=query_failed`, `code=none` each |
| R5 | the existing tests of every other reason | unchanged | unchanged lines |
| R6 | `test_no_names` | also: each command failing with exit 1 and `AADSTS500011: The resource principal was not found in the tenant named 11111111-2222-3333-4444-555555555555. Trace ID: 66666666-7777-8888-9999-000000000000 law-synthetic` | `code=AADSTS500011`; neither GUID nor `law-synthetic` in any output; no output folder |

## 7. Deployment assumptions

No offline test covers these. Each one that fails ends the job with a named failure and publishes nothing, so none can make a result wrong. Each read is on a fresh connection, with no load.

- **N1. The project's tenant issues a token for `https://api.loganalytics.io` to the scenario identity.** S1 documents the audience. No record of this repository shows a token for it. Reads of 2026-12-29: `git grep -i loganalytics` on the base commit finds this script, its test and its document as the only callers of the query API; the only run of that script is 52456869755, which used the other value and hid the error. Hari's second token check shows most of it: whether the tenant knows the audience. It runs as Hari, not as the scenario identity.
- **N2. The query API accepts a service principal's token from this identity.** Microsoft's pages disagree. S2 says that the API supports the client credentials flow, for "daemons and background services". S3 lists `InsufficientAccessError` with `UnauthorizedClient` for client credentials on this endpoint, and says to use the Azure Resource Manager endpoint instead. The same reads show no record of it. Hari's token checks do not test it. Read 2 does.

Already accepted in approval 8166251036 for the reads of the smoke, and unchanged: D1 (the identity may read the workspace) and D2 (the runner reaches `api.loganalytics.azure.com`). D3 is settled (1b).

**Why not the Azure Resource Manager endpoint now.** It would use a token that this identity already gets in every run. But Microsoft tells users of that route to migrate to the `v1` request format, which means the endpoint this script uses (inference), and the pages read show the route only with the version `2017-01-01-preview` (S8). It stays the fallback if N2 fails, by a new decision.

## 8. Acceptance commands

- A1: `python3 infra/scripts/lifecycle/command.py 600 -- python3 -m unittest discover -s infra/scripts/tests -p 'test_*.py'`. Evidence: exit 0 and the test count.
- A2: `npm run check:docs`. Evidence: exit 0.
- A3: `git diff --name-only origin/main...HEAD` lists exactly the three files of section 2.
- A4: the required checks of the pull request on its final head.
- A5, after the merge, by the control session: read 2 under 3.4, and its result. This is not a condition of the merge.

## 8a. Plan-check answers

- (a) Effort that scales with an unknown number: the reads, at most 2 more (3.4), with an exhaustion action. The rows of one read keep the cap of 50000. Nothing else.
- (b) Stricter or broader than the authority. Stricter: after read 2, a third read needs Hari unless the failure can pass by itself; the log plan let a role alone unlock it. Different: the log plan allowed one immediate read after `query_failed`, "one time in total". This plan spends that on read 2, after the fix, and allows read 3 at once only for passing faults. The cap does not rise. The added failure fields are diagnostics that no authority asked for; they serve the outcome, because a second silent failure would use up a read. No criterion is dropped.
- (c) Tests that depend on something neither on `main` nor in the pull request: none. The form of a real error text is documented in S3 to S7, and a form that differs gives `code=none`, not a wrong code. The rest is N1 and N2.
- (d) Routes, read at the base commit:
  1. `.NET verification`, `.github/workflows/dotnet-verification.yml` line 443: runs every `test_*.py` in `infra/scripts/tests`, so it runs the changed tests.
  2. `test_workflow_matches_c05_extract` and `infra/scripts/lifecycle/check-offline.sh`: judge the workflow file, which does not change.
  3. `npm run check:docs`: judges the document's links and text.
  4. `.github/CODEOWNERS`: covers none of the three files. `/docs/operations/` has no owner, and no line names `infra/scripts/`. The merge follows docs/agents/merge-procedure.md "Merge rule".
  5. `scripts/azure-cli-session/az`, on the runner: rejects only `login`, `logout`, `account set` and `cloud set`, so both commands pass.
  6. The `parchwell-scenarios` environment: read 1 passed it from `main`.
  7. The H02 run and its comparison script: read the rows file, whose format does not change (`extract`). The script is not on `main`; the h02-run plan, 2.1, adds it.
- (e) none. The plan defines no check. The failure line reports a result and decides nothing in code. Its code list is a constant.
- (f) none.

## 9. Sources

Read with `curl` on 2026-12-29.

- S1: Microsoft, [Azure Monitor REST API index](https://learn.microsoft.com/en-us/azure/azure-monitor/fundamentals/azure-monitor-rest-api-index), "Authentication and token audiences" and "Logs query" (page updated 2026-11-19): "The token audience stays `https://api.loganalytics.io` for both", and "a token issued for one audience is rejected by the others".
- S2: Microsoft, [API access and authentication](https://learn.microsoft.com/en-us/azure/azure-monitor/logs/api/access-api) (page updated 2026-11-19): the endpoint, both audience values, and the client credentials flow.
- S3: Microsoft, [query timeouts and errors](https://learn.microsoft.com/en-us/azure/azure-monitor/logs/api/errors), "Common API errors": the error codes, and "Client credentials to direct API".
- S4: Microsoft, [Azure resource queries](https://learn.microsoft.com/en-us/azure/azure-monitor/logs/api/azure-resource-queries): `AuthorizationFailedError`.
- S5: Microsoft, [Entra error codes](https://learn.microsoft.com/en-us/entra/identity-platform/reference-error-codes): the seven `AADSTS` codes. `AADSTS500011` means that the resource principal was not found in the tenant.
- S6: Microsoft, [common deployment errors](https://learn.microsoft.com/en-us/azure/azure-resource-manager/troubleshooting/common-deployment-errors): the four Azure Resource Manager codes.
- S7: urllib3, [exceptions.py](https://github.com/urllib3/urllib3/blob/main/src/urllib3/exceptions.py), branch `main`: the six network error names. Azure CLI, [util.py](https://github.com/Azure/azure-cli/blob/dev/src/azure-cli-core/azure/cli/core/util.py), branch `dev`: `send_raw_request` passes `--resource` to the token request and puts the body of an HTTP error in its message. [cloud.py](https://github.com/Azure/azure-cli/blob/dev/src/azure-cli-core/azure/cli/core/cloud.py) line 379: the CLI's own value for the public cloud is `https://api.loganalytics.io`. The runner's CLI version is not recorded in the run's log, so these branches may differ from it.
- S8: Microsoft, [migrate from batch and beta](https://learn.microsoft.com/en-us/azure/azure-monitor/logs/api/migrate-batch-and-beta), footnote 1: "Log Analytics queries via ARM should migrate to the Logs Query API `v1` request format." That this means the direct endpoint is an inference from the page it links.

## 10. Open questions for Hari

1. **Risks.** Do you accept N1 and N2 of section 7 by name, for the two reads of 3.4? Recommended: yes. Each failure is named and publishes nothing. The two token checks of handoff 8175972629 are still worth a minute before read 2: if the second one fails, read 2 is held and not wasted. If the first one works, the audience was probably not the cause, and read 2 then mainly serves to name the failing command.
2. **The reads that are left.** Do you approve the rules of 3.4? Recommended: yes. The cap stays 3. Read 2 follows the merge. Read 3 follows at once only after a fault that can pass by itself, and otherwise waits for you.

## 11. Deferred work

| Item | On the verdict path? | Responsible step | Prerequisites and why deferred | Bound and exhaustion | Completion evidence | Gate it blocks |
|---|---|---|---|---|---|---|
| Reads 2 and 3, and the five answers | Yes | The control session of #1061 | Possible only after the merge. The smoke's rows start to expire on 2027-01-27 | 2 reads; record the gap and continue | The run link and the comment on #1078 | The H02 run (h02-run plan, section 9, run 4) |
| Another query route, only if read 2 shows `UnauthorizedClient` | Only in that case | Hari decides; then a `plan-pr` session | Whether it is needed is known only from read 2 | None set here | A decision on #1078 | Read 3 |

## 12. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract of section 3, a requirement or the scope. It dispatches nothing.

## 13. Size estimate

Estimate, 2026-12-29, from the size of the three files' affected parts; not measured: 3 files, 90 to 160 changed lines.

## Reading list

```reading-list
base 2454e7cda54031827f96bc190cbad57d1d8bea95
change infra/scripts/phase/h02_lag_log.py
change infra/scripts/tests/test_h02_lag_log.py
change docs/operations/h02-lag-log.md
section infra/scripts/phase/h02_lag_log.py symbol az
section infra/scripts/phase/h02_lag_log.py symbol run_query
section infra/scripts/phase/h02_lag_log.py symbol workspace_resource_id
section infra/scripts/phase/h02_lag_log.py symbol extract
section infra/scripts/phase/h02_lag_log.py symbol main
section infra/scripts/tests/test_h02_lag_log.py symbol Fixture
section infra/scripts/tests/test_h02_lag_log.py symbol LagLogTest
section docs/operations/h02-lag-log.md heading The query
section docs/operations/h02-lag-log.md heading Failures
section docs/operations/h02-lag-log.md heading Runs and the five questions
section infra/scripts/phase/c18_attribution_extract.py symbol Failure
section .github/workflows/h02-lag-log.yml lines 1-76
section .github/workflows/dotnet-verification.yml lines 443-443
section .github/CODEOWNERS lines 1-19
section scripts/azure-cli-session/az lines 1-40
section scripts/azure-cli-session/az lines 330-440
section infra/scripts/lifecycle/check-offline.sh lines 80-110
section infra/scripts/lifecycle/command.py lines 1-20
section scripts/decision-log.py lines 1-20
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory-control.md heading Scenario workflow dispatch
section docs/agents/factory.md heading Item lifecycle
section docs/agents/merge-procedure.md heading Merge rule
section AGENTS.md heading Hard safety rules
```
