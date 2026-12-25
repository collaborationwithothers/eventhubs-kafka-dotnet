# offline-schemas contract-grade plan

Revision 2. Base commit: `5380f4807ee812489288b753706f4fd773bd42ed`.

Chart checks compare our rendered Kubernetes manifests with published JSON schemas using `kubeconform`. Today each check downloads the schemas while CI runs. This plan commits the schemas and makes every check read only that copy.

## 1. Goal and authority

Authority: [issue 1020](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1020) and its `## Decision` comment of 2026-12-25, which chooses the committed copy.

Changes since Revision 1, from [plan check 8063669799](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1020#issuecomment-8063669799): the call-site check compares exact line text instead of a count (R7, section 5 item 3, section 7); section 6 gains the fixture rule; the file count in section 2 is corrected; section 13 names one document that stays stale.

The issue's `Outcome`:

> Chart validation in continuous integration gives the same answer whether or not the schema host is reachable. The schemas it uses change only through a commit in this repository. Validation is as strict as before.

The issue's `Acceptance criteria`:

> - With the pinned tools installed and no network, every chart check and the strict-schema unit test passes.
> - Every check that validated a manifest before still validates it, in strict mode, against Kubernetes 1.35.0.
> - A manifest with an unknown field fails validation.
> - A manifest of a kind whose schema is not in the repository fails validation, with no network access attempted.
> - The repository records where each schema came from, the upstream commit and its SHA-256, and a check fails when a schema file does not match its recorded SHA-256.
> - A check fails when repository code runs `kubeconform` in a way that can download a schema.
> - No chart check or test assertion is removed, skipped or loosened.
> - No workflow trigger changes.

## 2. Scope

One pull request, on branch `claude/1020-offline-schemas`. Size estimate (2026-12-25, basis: the call sites counted on the base commit): 16 files besides the schemas, about 150 changed lines, plus the three schema files of 747,525 bytes.

Files that may change or be created:

- New, under `infra/scripts/lifecycle/kubernetes-schemas/`: `v1.35.0-standalone-strict/job-batch-v1.json`, `v1.35.0-standalone-strict/serviceaccount-v1.json`, `v1.35.0-standalone-strict/configmap-v1.json`, `SHA256SUMS`, `README.md`, `LICENSE`, `.gitattributes`.
- New: `infra/scripts/lifecycle/kubeconform.sh`, `infra/scripts/tests/test_kubeconform_offline.py`.
- Changed: `infra/scripts/lifecycle/check-offline.sh`, `infra/scripts/tests/test_tools_offline.py`, the seven test files `charts/parchwell/tests/test_*.py`, `docs/operations/lifecycle.md`.

Must not change: `.github/`, `infra/scripts/lifecycle/install-tools.sh`, `charts/parchwell/tests/check.sh`, chart templates and values, and every path in `.github/CODEOWNERS`.

## 3. External contracts

- C1. Command: `bash infra/scripts/lifecycle/kubeconform.sh FILE...`. It runs the `kubeconform` on `PATH` with exactly `-strict -summary -kubernetes-version 1.35.0 -schema-location <schemas directory>` and then the files. Output and exit status are those of `kubeconform`.
- C2. The command refuses a call with no file, or with an argument that starts with `-`. It prints `usage: kubeconform.sh FILE...` to stderr and exits 2. This keeps a caller from adding a second schema location or a skip option.
- C3. Schema files are byte-equal to upstream `yannh/kubernetes-json-schema` at commit `d1c4696e4196b30341bd6831f1eaead0585ce936`, with these SHA-256 values:

| File | SHA-256 |
|---|---|
| `configmap-v1.json` | `e0eaddebd677c08aa092b2da2264d86ac4fc34eed112b9fac2945b3f00c1e9b1` |
| `job-batch-v1.json` | `514d04ed5540a4d6354bff1ace0bd5155c98c58bcd33a030d1500427387fa97f` |
| `serviceaccount-v1.json` | `8193d6c3561475c6d3d5c44e1faedb1df53905373d904bc17015694326d659cf` |

## 4. Requirements

- R1. WHEN a chart test, `check-offline.sh` or the strict-schema unit test validates a manifest, THEN it does so through C1. All 19 existing calls change; the assertions after them do not.
- R2. WHEN a manifest is valid and every web request would fail, THEN C1 exits 0.
- R3. WHEN a manifest has an unknown field, THEN C1 exits non-zero and the output names the field.
- R4. WHEN a manifest's kind has no committed schema, THEN C1 exits non-zero with `could not find schema for <kind>` and attempts no download.
- R5. WHEN C1 is called with no file or with an option, THEN C2 applies.
- R6. WHEN a committed schema's SHA-256 differs from `SHA256SUMS`, a listed file is missing, or an unlisted `.json` file is present, THEN a unit test fails.
- R7. WHEN a tracked file other than Markdown names the `kubeconform` executable on a line the unit test does not allow, THEN that test fails.
- R8. The schema directory's `README.md` states the upstream repository, the commit, the licence and how to add a schema. `docs/operations/lifecycle.md` links to it.

## 5. Enforced checks

1. C2's argument check, in `kubeconform.sh`. Input: its arguments. The rule is fixed in the script.
2. The schema digest check (R6). It judges the schema files. Its expected values come from `SHA256SUMS`, and the test also holds the three digests of C3 as literals, so changing a schema and `SHA256SUMS` together still fails until the test is changed too.
3. The call-site check (R7). It judges every tracked file except Markdown files, the committed `.json` schemas and the test file itself. It collects each line that names the executable, meaning the word `kubeconform` not followed by `.sh`. Its expected value is a literal map in the test from path to the exact text of the allowed lines, in order, without leading and trailing spaces. A path outside the map, or any difference in a path's lines, fails. The allowed lines are: the `exec` line of `kubeconform.sh` and any comment there that names the tool; the two version pins in `install-tools.sh`; the version check in `charts/parchwell/tests/check.sh`; the tool-presence loop in `check-offline.sh`; and the tool-name list in `test_tools_offline.py`. The test file is left out because it holds these lines as literals. It runs the tool only through C1, which the cold review confirms.

## 6. Invariants and safety

- `-ignore-missing-schemas`, `-skip` and `-insecure-skip-tls-verify` are used nowhere.
- No test case or assertion is removed or loosened. Only the command under each existing assertion changes.
- Fixture rule: when a check this plan adds rejects an existing test's fixture, the implementer does exactly one of: (a) change the fixture so it passes the new check, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keep the input and change the expected values to exactly what this plan's checks produce. This never permits removing a case, loosening an assertion or changing a check. The pull request's implementation notes list each such change with the check that forces it.
- The new test file does not contain the text `not supported on macOS`, because `test_python_guards` in `infra/scripts/tests/test_mac_checks.py` compares a fixed list with every test file that does.
- No Azure access, no workflow change.

## 7. Test map

All in `infra/scripts/tests/test_kubeconform_offline.py` unless named. Tests of R2 and R4 set `HTTPS_PROXY`, `https_proxy`, `HTTP_PROXY` and `http_proxy` to `http://127.0.0.1:9` and clear `NO_PROXY` and `no_proxy`, so a download attempt would fail and show `failed downloading schema`.

| Requirement | Test and inputs | Expected |
|---|---|---|
| R1 | The seven chart test files and `check-offline.sh`, unchanged assertions; R7's test proves no other call remains | pass |
| R2 | one valid manifest each of ConfigMap `v1`, ServiceAccount `v1` and Job `batch/v1` | exit 0, `Valid: 3` |
| R3 | `test_tools_offline.py` `test_strict_kubernetes_schema_rejects_unknown_field`, unchanged assertions | non-zero, `unknownSyntheticField`, `not allowed` |
| R4 | Secret `v1` | non-zero, `could not find schema for Secret`, no `failed downloading` |
| R5 | no argument; `-skip`, `Job`, file; `-schema-location`, `default`, file; file, `-ignore-missing-schemas` | exit 2, the usage line, for each |
| R6 | the committed directory; a copy with one byte changed; a copy with one schema deleted; a copy with an extra `.json` | the first passes; each other is reported |
| R7 | the tracked files; the allowed `check.sh` line replaced by `kubeconform -strict "$file"`, so the count stays 1; the `check-offline.sh` loop line with `; kubeconform x.yaml` appended; a path outside the map with a bare call; a path outside the map that names only `kubeconform.sh` | the first and last pass; each other is reported |

## 8. Deployment assumptions

None. Nothing here is deployed. The `kubeconform` 0.8.0 behaviour was read in its source and observed with no network, as section 10 records.

## 9. Acceptance commands

- A1. In the pinned Linux tools image with `--network none`: the seven chart test files, both smoke renders through C1, `test_kubeconform_offline.py` and `test_tools_offline.py`. Evidence: every command exits 0. `test_tools_offline.py` cases that need other network access, if any, run with network and are named.
- A2. `./scripts/mac-checks.sh --group chart` or hosted CI: `check-offline.sh` exits 0, which includes ShellCheck of the new script.
- A3. The hosted `Lifecycle verification` and `.NET verification` checks pass on the final head.

## 10. Sources

- kubeconform v0.8.0: [options](https://github.com/yannh/kubeconform/blob/v0.8.0/Readme.md); [schema path and location handling](https://github.com/yannh/kubeconform/blob/v0.8.0/pkg/registry/registry.go); [missing local file is "not found"](https://github.com/yannh/kubeconform/blob/v0.8.0/pkg/loader/file.go); [proxy from the environment and three attempts](https://github.com/yannh/kubeconform/blob/v0.8.0/pkg/loader/http.go); [a kind with no schema is an error](https://github.com/yannh/kubeconform/blob/v0.8.0/pkg/validator/validator.go). Read with Context7 and the GitHub API on 2026-12-25.
- Trial on 2026-12-25 with the pinned 0.8.0 arm64 binary and `--network none`, on `c76c1bca`: the seven chart test files, both smoke renders and the strict-schema test passed with this local copy.
- Schemas: [upstream commit](https://github.com/yannh/kubernetes-json-schema/tree/d1c4696e4196b30341bd6831f1eaead0585ce936/v1.35.0-standalone-strict), [Apache 2.0 licence](https://github.com/yannh/kubernetes-json-schema/blob/d1c4696e4196b30341bd6831f1eaead0585ce936/LICENSE).

## 11. Plan-check questions

- (a) Unbounded effort: none. The call sites (19) and the schemas (3) are counted.
- (b) Stricter or broader than the authority: C2's refusal of options implements the criterion that a check fails when code can download a schema. The licence file and `.gitattributes` accompany the copied files. Nothing drops a qualifier.
- (c) Dependencies outside `main` and the pull request: the `kubeconform` 0.8.0 binary, pinned by SHA-256 in `install-tools.sh` and read in section 10.
- (d) Routes: `.github/workflows/dotnet-verification.yml` job `Lifecycle verification` runs `infra/scripts/tests` by the pattern `test_*.py` and then `check-offline.sh`, so it runs the new test file and the new command with no workflow change. `scripts/docs-skip-gate.py` classifies the change as not documentation-only, because it changes scripts. `check-offline.sh` runs ShellCheck on every `infra/scripts/**/*.sh`, which includes the new script. `scripts/mac-checks.sh` runs the same two commands in its `python` and `chart` groups, in a git clone, so tracked files can be listed there. The test gates of `.NET verification` cover only `tests/` (`scripts/check-tests.py` `path_class`, `scripts/check-verifier-tests.py` `in_scope`), and this plan changes nothing there.
- (e) Check inputs: section 5 names each.
- (f) none.

## 12. Reading list

```reading-list
base 5380f4807ee812489288b753706f4fd773bd42ed
change infra/scripts/lifecycle/kubernetes-schemas/v1.35.0-standalone-strict/job-batch-v1.json
change infra/scripts/lifecycle/kubernetes-schemas/v1.35.0-standalone-strict/serviceaccount-v1.json
change infra/scripts/lifecycle/kubernetes-schemas/v1.35.0-standalone-strict/configmap-v1.json
change infra/scripts/lifecycle/kubernetes-schemas/SHA256SUMS
change infra/scripts/lifecycle/kubernetes-schemas/README.md
change infra/scripts/lifecycle/kubernetes-schemas/LICENSE
change infra/scripts/lifecycle/kubernetes-schemas/.gitattributes
change infra/scripts/lifecycle/kubeconform.sh
change infra/scripts/tests/test_kubeconform_offline.py
change infra/scripts/lifecycle/check-offline.sh
change infra/scripts/tests/test_tools_offline.py
change charts/parchwell/tests/test_chart.py
change charts/parchwell/tests/test_single_action_chart.py
change charts/parchwell/tests/test_idle_observation_chart.py
change charts/parchwell/tests/test_b10_abrupt_chart.py
change charts/parchwell/tests/test_probe_v2_chart.py
change charts/parchwell/tests/test_producer_subject_chart.py
change charts/parchwell/tests/test_consumer_chart.py
change docs/operations/lifecycle.md
section infra/scripts/lifecycle/check-offline.sh lines 148-184
section infra/scripts/tests/test_tools_offline.py symbol ToolsOfflineTests.test_strict_kubernetes_schema_rejects_unknown_field
section charts/parchwell/tests/test_chart.py symbol run
section docs/operations/lifecycle.md heading Tools and private inputs
section charts/parchwell/tests/check.sh lines 1-21
section infra/scripts/lifecycle/install-tools.sh lines 20-45
section .github/workflows/dotnet-verification.yml lines 350-430
section .github/CODEOWNERS lines 1-19
section scripts/docs-skip-gate.py lines 130-166
section scripts/mac-checks.sh lines 340-387
section docs/engineering/mac-checks.md lines 1-15
section infra/scripts/tests/test_mac_checks.py lines 485-520
```

## 13. Known stale text

`docs/engineering/mac-checks.md` line 10 lists "the Kubernetes schema host" among the network needs of a Mac run. That becomes untrue after this merges. The file is on a Hari-only path, so this pull request leaves it and names it in its description. The stale words overstate a need and affect no check.

## 14. Open questions for Hari

None

## 15. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope.
