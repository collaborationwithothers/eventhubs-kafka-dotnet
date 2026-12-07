# Claude Cloud forwarder failure diagnostics contract-grade plan

The last approved Claude Cloud factory capture stopped with three pending batches. Its local status recorded `failed: true` but not why forwarding stopped. This pull request records a bounded, privacy-safe failure category so the next separately approved qualification can identify the failing stage without reading telemetry payloads or credentials.

Revision: R2. Base `main`: `731011d5d1e6072cc1386d8a3fcdcad8397b02c3`. Pull request name: **Claude Cloud forwarder failure diagnostics**. Plan branch: `codex/682-plan`. Estimate dated 2026-12-07: three files and 100 to 170 changed lines, based on the current forwarder, tests and runbook. This is an estimate, not a cap. R2 adds literal malformed-response tests, completes deferred-work ownership, and removes an unsupported historical sent-batch count in response to the [R1 check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7475454320).

## Goal and authority

The [factory backend and learning-loop decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7456815510) requires routine Braintrust evidence and a reviewed lesson comparison before closure. The [last Claude Cloud qualification](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7466074886) ended `forwarding_failed`, with three pending batches, no remote readback and unknown cause. Its [approval](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7464976099) allowed one run, now consumed, and no retry. Current `main` forwards in `.claude/hooks/factory-telemetry.py` but its catch records only `failed: true`. This plan changes the diagnostic contract; it does not reclassify that run or assert a Braintrust saving.

## Scope

One pull request may change only `.claude/hooks/factory-telemetry.py`, `.claude/hooks/tests/test_factory_telemetry.py`, and `docs/operations/factory-braintrust.md`. The hook and its tests are under a Hari-only path. It must not change environment configuration, exporter flags, credential handling, project identity, telemetry projection, batch order, accepted acknowledgements, retry policy, session completeness, token parsing, receiver behavior, agent definition, workflows, `results/`, expected outcomes or governance files. The runbook change documents the new local diagnostic and its evidence limit.

## External contracts

On a forwarding failure for which `forward-status.json` can be written, keep the existing keys and values, set `failed: true`, and add exactly one `failure` object with exactly these keys: `stage`, `kind`, `http_status`, `batch_index`, `signal`. `stage` is one of `project_lookup`, `project_validation`, `batch_load`, `batch_post`, `batch_ack`, `deadline`. `kind` is one of `http_status`, `network_error`, `invalid_response`, `invalid_project`, `invalid_batch`, `local_io`, `deadline`. `http_status` is an integer HTTP status from 100 through 599 when an HTTP response or HTTP error exposes one, otherwise `null`. `batch_index` is the zero-based index of the batch being processed for `batch_load`, `batch_post` or `batch_ack`, otherwise `null`. `signal` is `traces` or `logs` only after a batch passes signal validation, otherwise `null`. The `failure` object is absent on successful forwarding. No exception string, response body, request body, header, URL, project token, prompt or raw source identifier may enter it or the forwarder log.

The fixed mappings are:

| Condition | stage | kind | http_status |
| --- | --- | --- | --- |
| Project lookup raises HTTP error | `project_lookup` | `http_status` | response code |
| Project lookup raises transport error | `project_lookup` | `network_error` | `null` |
| Project lookup returns non-200 status or malformed JSON | `project_lookup` | `invalid_response` | returned status if present |
| Project ID or name does not match | `project_validation` | `invalid_project` | `null` |
| Batch file cannot be read | `batch_load` | `local_io` | `null` |
| Batch JSON or signal is invalid | `batch_load` | `invalid_batch` | `null` |
| Batch POST raises HTTP error | `batch_post` | `http_status` | response code |
| Batch POST raises transport error | `batch_post` | `network_error` | `null` |
| Batch response fails the existing exact acknowledgement check | `batch_ack` | `invalid_response` | returned status if present |
| Forwarding deadline expires | `deadline` | `deadline` | `null` |

An unclassified local failure before a stage can be recorded remains an incomplete capture; do not invent a category or mark it delivered. The existing receipt's `forwarding_failed`, `complete_local=false` and null token-total behavior remain authoritative. `failure` is private local diagnostic data, not a public issue comment field or a Braintrust telemetry payload. Successful batch counts advance only after the existing acknowledgement check. No batch is retried or discarded by this change.

## Numbered requirements

1. WHEN the project check or batch forwarding fails in a mapped way, THEN persist the exact `failure` fields and values above while preserving the existing incomplete receipt and pending batches.
2. WHEN a batch is acknowledged and the receiver closes, THEN the forwarder still drains all batches, writes `forwarder-closed`, and leaves `failure` absent.
3. WHEN a failure includes sensitive content in an exception, HTTP body, header, URL or batch payload, THEN the diagnostic and log contain none of that content.
4. WHEN an operator reads a failed local capture, THEN the runbook explains the fixed categories, private location, and that a category does not establish remote storage or repair the historical failed run.

## Invariants and safety rules

No live network request or replay is authorized by this plan. The old Claude Cloud qualification cap remains consumed. Do not read its batch payloads, response bodies, credentials or personal data. Keep the existing `0o077` file mode, EU Braintrust project guard, no-redirect opener, exact acknowledgement check, one-pass batch forwarding and failure-closed receipt. A missing diagnostic because local status writing itself failed cannot be interpreted as delivery. Public reporting may name only the fixed category, numeric HTTP status when present, aggregate sent/pending counts and completeness; it omits private paths and identifiers.

Existing test fixtures rejected by a new check follow one rule: change a fixture to pass while retaining its assertions and boundary, or, when invalid input is its purpose, retain the input and change expected values to exactly what the new check produces. Do not remove a case, loosen an assertion or change a check. The pull request implementation notes list each fixture change and the check that forced it; cold and Codex reviews check that list.

## Test map

| Requirement | Named check | Input and literal expected result |
| --- | --- | --- |
| 1 | `forward_project_failure_diagnostics` | Mock HTTP 403 on project lookup: `failed=true`, `sent_batches=0`, `failure={stage:project_lookup,kind:http_status,http_status:403,batch_index:null,signal:null}`. Mock project transport error: same structure with `kind=network_error`, `http_status=null`. Mock returned status 201: `failure={stage:project_lookup,kind:invalid_response,http_status:201,batch_index:null,signal:null}`. Mock status 200 with malformed bytes `b"{"`: the same object with `http_status:200`. Mock wrong project: `stage=project_validation`, `kind=invalid_project`, all optional fields null. Every failure leaves pending batches intact and `forwarder-closed` absent. |
| 1 | `forward_batch_failure_diagnostics` | With one valid `traces` batch at index 0 and a passing project check, mock POST HTTP 429: `stage=batch_post`, `kind=http_status`, `http_status=429`, `batch_index=0`, `signal=traces`. Mock POST transport failure: `kind=network_error`, `http_status=null`. Mock 200 with `partialSuccess`: `stage=batch_ack`, `kind=invalid_response`, `http_status=200`. Each has `failed=true`, `sent_batches=0`, pending batch file intact and no `forwarder-closed`. An invalid signal at index 0 gives `failure={stage:batch_load,kind:invalid_batch,http_status:null,batch_index:0,signal:null}`. Malformed batch JSON at index 0 gives that same object. Both keep `failed=true`, `sent_batches=0`, the pending batch and no `forwarder-closed`. |
| 1 | `forward_local_and_deadline_diagnostics` | Mock an unreadable batch file at index 0: `stage=batch_load`, `kind=local_io`, optional status and signal null. Mock deadline expiry with no receiver close: `stage=deadline`, `kind=deadline`, all optional fields null. Neither can report complete delivery. |
| 2 | `forward_success_unchanged` | A 204 empty acknowledgement and a 200 `{}` acknowledgement each advance `sent_batches` exactly once, end with `forwarder-closed`, `failed=false`, and no `failure`. A 204 body or malformed 200 body fails under the existing exact acknowledgement rule. |
| 3 | `forward_diagnostic_privacy` | Inject literal `PRIVATE-PROMPT-SENTINEL`, `PRIVATE-TOKEN-SENTINEL`, and `PRIVATE-URL-SENTINEL` into simulated exception messages, response bodies, headers and batch payload. Assert none occur in the serialized `forward-status.json` or forwarder log. The failure object has exactly the five allowed keys. |
| 4 | `forward_runbook_review` | Runbook states the six stage names, seven kind names, private status location, no response-body inspection and that `failed=true` remains incomplete without Braintrust readback. |

The tests use mocked `REMOTE.open` and local temporary segments only. They make zero Braintrust or model requests. The tests retain existing project, redirect, partial-acknowledgement, drain and receipt assertions; they do not weaken or delete them.

## Deployment assumptions

None for the source change. The failed hosted run was on a fresh single-repository Claude Cloud connection, initially idle, with the dedicated environment; its retained receipt and public control action show a ready listener and later forwarding failure, but not the error class. No future hosted result is assumed. Any post-merge hosted qualification needs a new, separately checked plan or recognized decision with a fixed run cap and the named privacy risk before launch.

## Acceptance commands and evidence

1. `python3 -m unittest discover -s .claude/hooks/tests -p 'test_factory_telemetry.py'`: all affected forwarder and receipt tests pass without external services; test output and reviewed commit identify the result.
2. `npm run check:docs`: documentation checks pass, or warnings unrelated to the change are explained in the pull request under docs/agents/pull-requests.md rule 8.
3. `git diff --check`: no whitespace errors. Cold review, hosted Codex review, security review and the required pull request checks complete on the final head under the repository merge rule. Hari approves and merges the protected hook path.

The plan authorizes no replay, new agent task run, extra API spend, or claim of remote storage. The next hosted qualification is a separate gate after this pull request merges.

## Plan-check answers

1. Runtime-scaled effort: the offline test matrix has the fixed cases above; no live session or variable-sized investigation is authorized. Its cap exhaustion action is `record the gap and continue` for each named test family. The implementation's cold-review budget remains docs/agents/pull-requests.md rule 8.
2. Stricter than parent: the plan narrows the broad backend goal to diagnostic classification only. It preserves all prior privacy, completeness, no-retry and no-cost-collection constraints.
3. Tests depend only on the current hook, test fixtures and runbook on `main`; their HTTP responses and errors are supplied by mocks. No deployed behavior is needed to pass them. The actual cloud failure class remains unknown and is not an acceptance condition.
4. Routes: the source test command runs the existing test module on `main`; its forwarder fixtures and fake responses are in `.claude/hooks/tests/test_factory_telemetry.py`. `npm run check:docs` is defined in `package.json` and is an advisory pre-PR check. The hosted `.NET verification` and Codex review gates are in `.github/workflows/dotnet-verification.yml`; the protected-path review route is in `docs/agents/factory-implementation.md` "Ruleset". Their runtime results remain mandatory gates, not presumed passes. A later hosted qualification is not a route of this source change and has no authorization here.

## Sources

- [Latest failed Claude Cloud qualification](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7466074886) and its [one-run decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7464976099).
- [Factory backend and learning-loop decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/682#issuecomment-7456815510).
- Current `main` `.claude/hooks/factory-telemetry.py`, `accepted_otlp_response` and `forward`; `.claude/hooks/tests/test_factory_telemetry.py`, forwarder tests; `docs/operations/factory-braintrust.md`, capture and qualification procedure; `package.json`, documentation script; `.github/workflows/dotnet-verification.yml`, required checks; `docs/agents/factory-implementation.md`, protected-path rule.

## Deferred work

- Hosted qualification remains on the verdict path because the last qualification failed forwarding and had no terminal remote readback (control action 7466074886). Its runtime execution is deferred until this protected source change merges on main. The issue's control session owns obtaining a separately checked plan or recognized Hari decision before launch, including the named risk, fixed workload bound and exhaustion action. This plan authorizes no execution of it. Completion evidence is the exact local receipt and Braintrust readback under the runbook's existing completeness requirements. A failure retains the incomplete result and blocks qualification of routine Claude Cloud capture; a later success cannot validate the historical failed run.
- A real reviewed factory task and fresh matched control/lesson comparison remain on the verdict path under decision 7456815510. Their planning successor must produce separately checked bounded authority after capture completeness is established, including full-loop token and turn accounting for lesson production and grading. No execution workload is authorized here; the later approved plan must set its bound and exhaustion action before execution. Deferral permits this coherent diagnostic source change to merge without claiming routine capture or a saving. Accepted-quality comparison evidence remains required before routine lesson activation or issue closure.

## Open questions for Hari

None for this offline source change. The next live run's cap and named risk are left to a later plan or decision and are not requested here.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" if it needs to change any contract, numbered requirement, test-map expected value or allowed-file scope. A new live run or a changed retry policy also requires new authority; this plan does not supply it.
