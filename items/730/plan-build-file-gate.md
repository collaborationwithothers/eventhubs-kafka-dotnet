# Build-file gate contract-grade plan

Revision: 1. Base commit: `main` at `27e8dc70825ed79bee03b54bbc0663f92d7070a0`.

This plan covers one pull request, `build-file-gate`. It adds G4 of docs/agents/factory-implementation.md "Merge autonomy": a script that runs inside the required ".NET verification" check and fails a pull request that changes a project file, solution file or NuGet lock file in any way other than adding or removing an allowlisted reference, plus the lock file change that reference change causes. No path becomes agent-mergeable here; admission of project files is a later pull request under that section.

## 1. What changed

Revision 1 is a new plan. No earlier plan exists on this issue.

## 2. Goal and authority

Goal: G4 meets bar conditions 1 to 3 of docs/agents/factory-implementation.md "Merge autonomy" (lines 65 to 69 on the base commit), so that class A1 (`*.csproj`, `*.sln*`) can later be admitted.

Authority, in creation order. `python3 scripts/decision-log.py --issue 730` lists one decision and exits 0.

1. [Issue body](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/730), author `haripraghash-bot` (`MEMBER`), `updated_at` 2026-12-05T13:54:58Z. Its acceptance text is the requirement source of this plan. Quoted where each requirement uses it.
2. [Decision 7439088545](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/730#issuecomment-7439088545), 2026-12-05T13:51:15Z, `Confirmation: thumbs-up required`; the decision log reports Hari's thumbs-up. It authorizes planning now. Implementation needs Hari's `## Approval` of a checked revision and his `ready-for-agent` label.

Other comments: [control action 7439137125](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/730#issuecomment-7439137125) carries no marker line, so it is evidence only. It records that `ready-for-agent` was applied at 2026-12-05T13:54:11Z, before any plan existed; this plan does not treat that label as approval of this plan.

Context, not authority, because no decision on this issue links and adopts it (docs/agents/factory.md "Item lifecycle" step 3):
- docs/agents/factory-implementation.md "Merge autonomy" on the base commit, lines 61 to 103: the bar (lines 65 to 69), the G4 row (line 76), the exception route (line 78), class H2 (line 85) and A1 (line 88). It is Hari-merged governance text on `main`.
- [#696 approval 7436654565](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/696#issuecomment-7436654565) point 2 (a) and (b), which the issue body carries into its acceptance.
- [#696 decision 7436870123](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/696#issuecomment-7436870123): lock files stay in class H2; whether they become agent-mergeable is decided again at A1 admission. The issue body says the same: "Lock files stay with Hari (class H2) until Hari moves them."

How the two texts on `VersionOverride` fit. The issue body says the gate "always fails on a `VersionOverride` attribute" and, separately, "passes a change that an exception file under `scripts/` names by the hash of the change's diff". The G4 row on `main` says every `VersionOverride` is rejected "whatever the allowlist says, unless an exception names the change". This plan reads both the same way: no allowlist entry can admit a `VersionOverride` (R6, R2), and an exception admits a whole diff, whatever it contains (R10). That is the reading of the text on `main`, not a choice.

## 3. Scope

Files allowed to change:
- `scripts/build-file-gate.py` (new)
- `scripts/build-file-allowlist.txt` (new)
- `scripts/build-file-exceptions.txt` (new)
- `scripts/tests/test_build_file_gate.py` (new)
- `.github/workflows/dotnet-verification.yml` (one block of steps, section 4 E5)

`.github/workflows/dotnet-verification.yml` has no committed copy under `docs/operations/workflows/` (listing of that folder on the base commit), so AGENTS.md hard safety rule 8's byte-copy clause does not apply.

Paths that must not change: every other path, in particular `Directory.Build.props`, `Directory.Packages.props`, every `*.csproj`, `*.sln*` and `packages.lock.json`, `scripts/verify-dotnet.sh`, `infra/`, `docs/`, AGENTS.md, CLAUDE.md, and the workflow's triggers, permissions and other steps. The pull request changes no ruleset setting and no required-reviewer pattern.

Every file above is a Hari-only path (`/scripts/`, `/.*/` in "Ruleset" line 48), so Hari merges, as the issue body says.

Size estimate (estimate, 2026-12-05; basis: about 30 tests at about 12 lines each, a script of about 350 lines, 25 workflow lines): 5 files, about 800 changed lines. Reported, not enforced.

## 4. External contracts

E1. Command line.
- `python3 scripts/build-file-gate.py check --base <commit> --head <commit> [--allowlist <file>] [--exceptions <file>] [--restore-command <command>]`
- `python3 scripts/build-file-gate.py hash --base <commit> --head <commit>`

Defaults: `--allowlist scripts/build-file-allowlist.txt`, `--exceptions scripts/build-file-exceptions.txt`, both relative to the working directory; `--restore-command 'dotnet restore Parchwell.slnx --force-evaluate'`. The restore command is split with `shlex.split` and run without a shell. `--base` is used as given; the script computes no merge base.

E2. Scope of the gate. A path is a build file when its last component, compared without regard to case, matches `*.csproj`, `*.sln*`, `packages.lock.json` or `packages.*.lock.json`. Kinds: a project file ends `.csproj`; a solution file ends `.slnx`; a lock file is one of the two lock names; any other `*.sln*` file is an other solution file. All comparisons are case-insensitive.

E3. Diff definitions. Every git call sets the environment `GIT_CONFIG_NOSYSTEM=1` and `GIT_CONFIG_GLOBAL=/dev/null`.
- Changed build files: `git diff --name-status --no-renames -z <base> <head>`, filtered by E2.
- Gate diff: the stdout bytes of `git -c core.quotePath=true diff --no-color --no-ext-diff --no-textconv --no-renames --full-index --binary --diff-algorithm=myers --indent-heuristic --unified=3 --src-prefix=a/ --dst-prefix=b/ <base> <head> -- <changed build file paths, sorted by byte value>`.
- Diff hash: lowercase hex SHA-256 of the gate diff bytes. `hash` prints exactly that hash and a newline, exit 0; with no changed build files it prints the hash of the empty byte string.
- Changed lines: the same command as the gate diff with `--unified=0`, read per file; an added line has its head line number, a removed line its base line number.

E4. Allowlist and exception file formats. UTF-8 text. Blank lines and lines whose first non-space character is `#` are ignored.
- Allowlist entry: the line with leading and trailing spaces and tabs removed. It must start with `<PackageReference Include="`, `<ProjectReference Include="` or `<Project Path="`, end with `/>`, and not contain `versionoverride` in any case. Any other line makes the file invalid.
- Exception entry: `^[0-9a-f]{64}( .*)?$`; the 64 characters are a diff hash, the rest is a free reason. Any other line makes the file invalid.

Initial content of `scripts/build-file-allowlist.txt`, exactly:
```text
# Allowlist for scripts/build-file-gate.py (G4, docs/agents/factory-implementation.md "Merge autonomy").
# One entry per line: the exact text of one PackageReference, ProjectReference or solution Project element.
# The gate passes adding or removing a line with exactly this text, leading and trailing spaces ignored.
# A change to this file is a change under scripts/, so Hari merges it.
```
Initial content of `scripts/build-file-exceptions.txt`, exactly:
```text
# Exceptions for scripts/build-file-gate.py (G4, docs/agents/factory-implementation.md "Merge autonomy").
# One entry per line: the 64-character diff hash that `python3 scripts/build-file-gate.py hash` prints, then a space and a reason.
# The gate passes a change whose diff hash is listed. A change to this file is a change under scripts/, so Hari merges it.
```
Both lists start empty (open question Q2).

E5. Workflow. In `.github/workflows/dotnet-verification.yml`, job `dotnet-verification`, insert between the step `Test the decision log` (lines 135 and 136 on the base commit) and the step `Install pinned offline tools` (line 137), at the same indentation as those steps:
```yaml
      - name: Test the build-file gate
        run: python3 -m unittest discover -s scripts/tests -p test_build_file_gate.py -v
      - name: Set up pinned .NET SDK
        uses: actions/setup-dotnet@a98b56852c35b8e3190ac28c8c2271da59106c68 # v6.0.0
        with:
          global-json-file: global.json
      - name: Check build files against the allowlist
        env:
          PARCHWELL_EVENT: ${{ github.event_name }}
          PARCHWELL_HEAD_SHA: ${{ github.event.pull_request.head.sha || github.sha }}
        shell: bash
        run: |
          set -euo pipefail
          case "$PARCHWELL_EVENT" in
            pull_request|merge_group)
              base=$(git merge-base "$PARCHWELL_HEAD_SHA" refs/remotes/origin/main)
              python3 scripts/build-file-gate.py check --base "$base" --head "$PARCHWELL_HEAD_SHA"
              ;;
            *)
              echo "build-file-gate: not applied to $PARCHWELL_EVENT events"
              ;;
          esac
```
The setup-dotnet pin is the one the same file already uses (lines 56, 115 and 178 hold the same `uses:` line on the base commit).

E6. Output. Every line starts `build-file-gate: `. Finding lines, one per finding, in path order then line order:
`build-file-gate: FAIL <name> <path>:<line>: <detail>`
with `<line>` `0` for a whole-file finding. At the same path and line, a removed line comes before an added line, then findings follow the order of the names below. Failure names: `file-added`, `file-deleted`, `file-type-changed`, `not-xml`, `unlisted-line`, `misplaced-element`, `version-override`, `lock-without-reference-change`, `lock-not-regenerated`, `lock-not-json`. For `unlisted-line` and `misplaced-element` the detail is `added '<text>'` or `removed '<text>'`, with `<text>` the stripped line. Other details, exactly: `file-added` `added`; `file-deleted` `deleted`; `file-type-changed` `mode <base mode> to <head mode>`; `not-xml` `not well-formed XML at base` or `at head` (base checked first); `version-override` `VersionOverride`; `lock-without-reference-change` `no allowlisted reference change in this diff`; `lock-not-regenerated` `differs from restore output`, `deleted by restore` or `untracked`; `lock-not-json` `not JSON`. Last line, exactly one of:
- `build-file-gate: no build files changed` (exit 0)
- `build-file-gate: passed by exception <hash>` (exit 0)
- `build-file-gate: passed: <n> build files checked` (exit 0)
- `build-file-gate: rejected: findings <k>, diff hash <hash>` (exit 1)
- `build-file-gate: error: <detail>` (exit 2): bad arguments, a commit that does not resolve, an invalid allowlist or exception file (`<file>:<line>: invalid entry`), a git failure, or a restore command that exits other than 0 (`restore command exited <code>`) or runs longer than 600 seconds (`restore command timed out after 600 seconds`).

## 5. Requirements

R1. WHEN no build file changed, THEN the gate prints `no build files changed` and exits 0, without reading the allowlist or running restore.

R2. WHEN the allowlist or exception file is invalid under E4, THEN the gate exits 2 with `error: <file>:<line>: invalid entry`, before any rule other than R1.

R3. WHEN the diff hash of a non-empty gate diff is an exception entry, THEN the gate prints `passed by exception <hash>` and exits 0, and applies no rule R4 to R9.

R4. WHEN a build file is added, deleted, or changes file mode or type (name-status `A`, `D`, `T`, or a mode change on `M`), THEN finding `file-added`, `file-deleted` or `file-type-changed` at line 0, and no line rule runs on that file.

R5. WHEN a modified project or solution file is not well-formed XML at base or at head, or is not UTF-8, THEN finding `not-xml` at line 0, and no line rule runs on that file.

R6. WHEN a modified project file's head text contains `versionoverride` in any case, THEN finding `version-override` at the first such head line, whatever the allowlist holds.

R7. WHEN a modified project, solution or other solution file has a changed line (E3) whose stripped text, after removing one trailing carriage return, is not an allowlist entry of the kind that file accepts, THEN finding `unlisted-line`. A project file accepts `<PackageReference Include="` and `<ProjectReference Include="` entries; a solution file accepts `<Project Path="` entries; an other solution file accepts none. A blank changed line is unlisted.

R8. WHEN a changed line matches an accepted entry but, in the file version that holds it (head for added, base for removed), that line is not the start line of exactly one element, or that element's name differs from the entry's tag, or its parent element is not `ItemGroup` (project file) or not `Folder` or `Solution` (solution file), THEN finding `misplaced-element`. A line inside a comment starts no element, so it fails here.

R9. Lock files. Only modified lock files reach this rule (R4 covers others).
- (a) WHEN no line of any modified project file in the diff passed R7 and R8 as a `PackageReference` or `ProjectReference` entry, THEN each modified lock file gets finding `lock-without-reference-change` at line 0, and restore does not run.
- (b) Otherwise the gate adds a detached git worktree of `<head>` in a new temporary directory, runs the restore command there with that directory as working directory, and removes the worktree afterwards whatever the outcome. THEN each lock file tracked at head whose regenerated content, parsed as JSON, differs from its head content parsed as JSON, or that restore deleted, gets finding `lock-not-regenerated` at line 0; each lock file restore created that head does not track gets the same finding with detail `untracked`; a lock file that does not parse as JSON gets `lock-not-json`.
This is the rule by which "the lock file change that the reference change causes" is defined: the change NuGet makes when it re-evaluates the head's project files (section 9, S1).

R10. WHEN any finding exists, THEN the gate prints every finding, then `rejected: findings <k>, diff hash <hash>`, and exits 1. Otherwise `passed: <n> build files checked`, exit 0, with `<n>` the number of changed build files.

R11. WHEN `hash` runs, THEN it prints the diff hash of E3 for the same base and head as `check` would use, exit 0.

R12. WHEN the workflow runs on `pull_request` or `merge_group`, THEN the gate step runs `check` with base the merge base of the head and `refs/remotes/origin/main`; on any other event it prints `build-file-gate: not applied to <event> events` and succeeds. A failing gate or test step fails the `dotnet-verification` job, which is the ".NET verification" required check ("Ruleset" line 51).

Standing fixture rule (plan rule 2). This plan adds a check that judges pull requests, not existing test fixtures, so no existing test is expected to be rejected. If an existing test's fixture is nonetheless rejected by a check this plan adds, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each such change with the check that forces it, for the cold review and Codex review to check.

## 6. Test map

All tests are in `scripts/tests/test_build_file_gate.py`, run the script as a subprocess, as `scripts/tests/test_check_dotnet_matrix.py` does, and build a temporary git repository per test. Each passes `--allowlist`, `--exceptions` and `--restore-command` explicitly, pointing at temporary files.

Base fixture, committed as the base commit:

`a/A.csproj`:
```xml
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <Nullable>enable</Nullable>
    <TreatWarningsAsErrors>true</TreatWarningsAsErrors>
    <RestorePackagesWithLockFile>true</RestorePackagesWithLockFile>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="xunit.v3.mtp-v2" />
    <ProjectReference Include="../b/B.csproj" />
    <Compile Include="../fixtures/Shared.cs" Link="Support/Shared.cs" />
  </ItemGroup>
</Project>
```
`b/B.csproj`:
```xml
<Project Sdk="Microsoft.NET.Sdk">
  <ItemGroup>
    <PackageReference Include="Confluent.Kafka" />
  </ItemGroup>
</Project>
```
`a/packages.lock.json` and `b/packages.lock.json`: `{"version": 2, "dependencies": {"net10.0": {}}}`.
`S.slnx`:
```xml
<Solution>
  <Folder Name="/src/">
    <Project Path="a/A.csproj" />
  </Folder>
</Solution>
```
`README.txt`: `x`.

Test allowlist:
```text
# test
<PackageReference Include="Confluent.Kafka" />
<ProjectReference Include="../b/B.csproj" />
<Project Path="b/B.csproj" />
```
The test exception file holds only a comment line unless a test says otherwise. The default fake restore command is `python3 -c pass`, which leaves the worktree unchanged.

`FAIL` lines below are the full expected line. "Rejected" means exit 1 and a last line starting `build-file-gate: rejected: findings <k>, diff hash ` followed by 64 lowercase hex characters, with `<k>` as given.

| ID | Req | Head change from base | Expected |
|---|---|---|---|
| T1 | R7 | `a/A.csproj` line 3 `<Nullable>enable</Nullable>` becomes `<Nullable>disable</Nullable>` | rejected, k 2: `FAIL unlisted-line a/A.csproj:3: removed '<Nullable>enable</Nullable>'` and `FAIL unlisted-line a/A.csproj:3: added '<Nullable>disable</Nullable>'` |
| T2 | R7 | `<TreatWarningsAsErrors>true</TreatWarningsAsErrors>` becomes `false` | rejected, k 2, both lines at `a/A.csproj:4` |
| T3 | R7 | `<RestorePackagesWithLockFile>true</RestorePackagesWithLockFile>` becomes `false` | rejected, k 2, both lines at `a/A.csproj:5` |
| T4 | R7 | add `    <NoWarn>CS1591</NoWarn>` after line 5 | rejected, k 1: `FAIL unlisted-line a/A.csproj:6: added '<NoWarn>CS1591</NoWarn>'` |
| T5 | R7 | delete line 10, the `Compile` item | rejected, k 1: `FAIL unlisted-line a/A.csproj:10: removed '<Compile Include="../fixtures/Shared.cs" Link="Support/Shared.cs" />'` |
| T6 | R7 | add `    <PackageReference Include="Newtonsoft.Json" />` after line 8 | rejected, k 1: `FAIL unlisted-line a/A.csproj:9: added '<PackageReference Include="Newtonsoft.Json" />'` |
| T7 | R6 | add `    <PackageReference Include="Confluent.Kafka" VersionOverride="2.15.0" />` after line 8 | rejected, k 2: `FAIL unlisted-line a/A.csproj:9: added '<PackageReference Include="Confluent.Kafka" VersionOverride="2.15.0" />'` and `FAIL version-override a/A.csproj:9: VersionOverride` |
| T7b | R6 | as T7 with `versionoverride="2.15.0"`, and the test allowlist also holds that exact line | exit 2, last line `build-file-gate: error: <allowlist path>:5: invalid entry` (the entry is the allowlist's fifth line) |
| T7c | R6 | add `    <VersionOverride>2.15.0</VersionOverride>` after line 3 of `a/A.csproj` | rejected, k 2: `FAIL unlisted-line a/A.csproj:4: added '<VersionOverride>2.15.0</VersionOverride>'` and `FAIL version-override a/A.csproj:4: VersionOverride` |
| T8 | R9a | `a/packages.lock.json` becomes `{"version": 2, "dependencies": {"net10.0": {"X": {"type": "Transitive", "resolved": "1.0.0", "contentHash": "h"}}}}`; no project change | rejected, k 1: `FAIL lock-without-reference-change a/packages.lock.json:0: no allowlisted reference change in this diff`; the fake restore command, a script that creates a marker file, is not run (marker absent) |
| T9 | R7, R8, R10 | add `    <PackageReference Include="Confluent.Kafka" />` after line 8 of `a/A.csproj` | exit 0, last line `build-file-gate: passed: 1 build files checked` |
| T10 | R7, R8 | delete line 9 of `a/A.csproj` (`ProjectReference`) | exit 0, `passed: 1 build files checked` |
| T11 | R7, R8 | add `    <Project Path="b/B.csproj" />` after line 3 of `S.slnx` | exit 0, `passed: 1 build files checked` |
| T12 | R9b | T9's change, `a/packages.lock.json` changed to T8's content, and a fake restore that writes exactly T8's content to `a/packages.lock.json` in the worktree | exit 0, `passed: 2 build files checked` |
| T13 | R9b | as T12, but the fake restore writes `{"version": 2, "dependencies": {"net10.0": {}}}` | rejected, k 1: `FAIL lock-not-regenerated a/packages.lock.json:0: differs from restore output` |
| T14 | R9b | as T12, and the fake restore also writes `{"version": 2, "dependencies": {"net10.0": {"Y": {"type": "Transitive"}}}}` to `b/packages.lock.json` | rejected, k 1: `FAIL lock-not-regenerated b/packages.lock.json:0: differs from restore output` |
| T14b | R9b | as T12, and the fake restore also creates `c/packages.lock.json` | rejected, k 1: `FAIL lock-not-regenerated c/packages.lock.json:0: untracked` |
| T14c | R9b | as T12, with head `a/packages.lock.json` set to `{` | rejected; findings include `FAIL lock-not-json a/packages.lock.json:0: not JSON` |
| T14d | R9b | as T12; after the run the test checks `git worktree list` in the fixture repository | exactly one worktree listed, and no temporary worktree directory remains |
| T15 | R3 | T1's change; the exception file holds the hash that `hash` prints for this base and head, then ` test` | exit 0, last line `build-file-gate: passed by exception <that hash>` |
| T16 | R3, R10 | T1's change; the exception file holds the T15 hash with its last hex digit changed | rejected, k 2, and the printed diff hash equals the T15 hash |
| T17 | R4 | add `c/C.csproj` with the base content of `b/B.csproj`; delete `b/B.csproj`; rename `S.slnx` to `T.slnx` with `git mv` | rejected, k 4, in byte order of path: `FAIL file-deleted S.slnx:0: deleted`, `FAIL file-added T.slnx:0: added`, `FAIL file-deleted b/B.csproj:0: deleted`, `FAIL file-added c/C.csproj:0: added` |
| T17b | R4 | `chmod +x a/A.csproj`, committed | rejected, k 1: `FAIL file-type-changed a/A.csproj:0: mode 100644 to 100755` |
| T18 | R8 | add three lines after line 8: `    <!--`, `    <PackageReference Include="Confluent.Kafka" />`, `    -->` | rejected, k 3: `FAIL unlisted-line a/A.csproj:9: added '<!--'`, `FAIL misplaced-element a/A.csproj:10: added '<PackageReference Include="Confluent.Kafka" />'`, `FAIL unlisted-line a/A.csproj:11: added '-->'` |
| T19 | R8 | add `    <PackageReference Include="Confluent.Kafka" />` after line 3, inside `PropertyGroup` | rejected, k 1: `FAIL misplaced-element a/A.csproj:4: added '<PackageReference Include="Confluent.Kafka" />'` |
| T20 | R1 | change only `README.txt` | exit 0, last line `build-file-gate: no build files changed`; with `--allowlist` pointing at an invalid file the result is the same |
| T21 | E2 | base and head also hold `d/D.CSPROJ` with the base content of `b/B.csproj`; head changes its `Confluent.Kafka` line to `Newtonsoft.Json` | rejected, k 2, both `unlisted-line` at `d/D.CSPROJ:3` |
| T22 | R9b, E6 | T12 with restore command `python3 -c "import sys; sys.exit(3)"` | exit 2, last line `build-file-gate: error: restore command exited 3` |
| T23 | R5 | head `a/A.csproj` loses its last line `</Project>` | rejected, k 1: `FAIL not-xml a/A.csproj:0: not well-formed XML at head` |
| T24 | R11, E3 | T1's change | `hash` exit 0; stdout equals the SHA-256 the test computes itself from the E3 gate diff command run with the same environment |
| T25 | R7 | `S.slnx` changed only on line 3 to `    <Project Path="a/A.csproj" Type="x" />` | rejected, k 2, `unlisted-line` removed and added at `S.slnx:3` |
| T26 | R7 | base and head also hold `old.sln` with text `x`; head changes it to `y` | rejected, k 2, `unlisted-line` at `old.sln:1` |
| T27 | R2 | T9's change; exception file holds `abc` | exit 2, last line `build-file-gate: error: <exceptions path>:1: invalid entry` |
| T28 | R7 | add a blank line after line 8 of `a/A.csproj` | rejected, k 1: `FAIL unlisted-line a/A.csproj:9: added ''` |

The implementer may adjust a line number in section 6 only where the literal fixture text above forces a different number, and records each such adjustment with its reason in the PR implementation notes. Expected names, formats and exit codes are not adjustable.

Bar condition 3 ("Shown") is met by T1 to T8, T13, T14, T19 and T23 once they run in the ".NET verification" check on `main` after merge.

## 7. Invariants and safety rules

- The gate never changes the checkout it runs in: restore runs only in a temporary worktree, which is removed (T14d).
- The gate reads the allowlist, exception file and its own code from the checked-out head. A pull request that changes them changes `/scripts/`, a Hari-only path, so it cannot pass without Hari (bar condition 2; "Ruleset" line 48).
- No rule except R3 can admit a `VersionOverride` (R6, R2).
- Any doubt fails closed: an unreadable input, a git error, a restore failure or a timeout exits 2, which fails the step.
- No Azure identity, secret or new trigger. Network use is limited to the restore command reaching nuget.org, as the existing restore in `scripts/verify-dotnet.sh` line 579 already does.

## 8. Plan-check questions

(a) Effort that scales with a number unknown at planning time. The number of changed build files and lines in a judged pull request: bounded by the diff, no cap needed. Restore time: capped at 600 seconds per run; exhaustion action: exit 2, so the check fails and the pull request waits; no session is affected. Implementation work itself has no runtime-sized step.

(b) Where the plan is stricter than its parents (the issue body and the G4 row):
- Paths are matched without regard to case, and `packages.*.lock.json` is included, because NuGet supports that project-specific lock name (S1, "Lock file extensibility") and a case variant would otherwise escape the gate.
- Adding, deleting or renaming a build file fails (R4): a new project or solution file is not a reference change.
- Allowlist entries are restricted to `Include`/`Path` forms (E4), so an entry cannot use `Update` or `Remove` semantics.
- `VersionOverride` text anywhere in a changed project file fails (R6), not only as an attribute, because MSBuild item metadata can also be written as a child element.
- R9b checks every lock file at head against regeneration, not only changed ones; a reference change whose lock update was left out would otherwise pass this gate, though locked restore would still fail it.

(c) Dependencies on code, data or behaviour neither on `main` nor in the pull request: NuGet's regeneration with `--force-evaluate` on the GitHub runner reproducing committed lock files. Deployment assumption A1, section 10.

(d) Routes, on the base commit `27e8dc70825ed79bee03b54bbc0663f92d7070a0`:
- ".NET verification" required check: job `dotnet-verification` in `.github/workflows/dotnet-verification.yml`, lines 120 to 123 (`name: .NET verification`, `if: always()`), with `fetch-depth: 0` at line 132. E5 adds the gate to this job, so the check runs it. Required-check list: docs/agents/factory-implementation.md line 51.
- Merge queue event: the workflow triggers on `merge_group` (line 7), so the gate runs on each queued merge (S4).
- Base resolution: `refs/remotes/origin/main` exists because checkout with `fetch-depth: 0` fetches `+refs/heads/*:refs/remotes/origin/*` (S3).
- "Lifecycle verification" required check: `infra/scripts/lifecycle/check-offline.sh` lines 174 to 183 run `actionlint` on `dotnet-verification.yml`, and lines 72 to 120 require its triggers to stay `pull_request`, `push` to `main`, `merge_group` and `workflow_dispatch` (line 89) and forbid Azure identity in pull request workflows. E5 changes no trigger and adds no identity; its `run` block reads `${{ }}` values only through `env`. Whether actionlint accepts the exact block is shown by that check on the pull request (acceptance A3).
- `scripts/verify-dotnet.sh` line 579 (`dotnet restore Parchwell.slnx --locked-mode`) is unchanged and keeps running in the `dotnet-tests` matrix.
- The pull request itself changes no build file, so its own gate run must print `no build files changed` (acceptance A2).

## 9. Why regeneration defines the lock rule

S1 states that with a lock file present and no change in declared dependencies, NuGet "just restores the packages mentioned in the lock file. There is no re-evaluation of package dependencies", and that in locked mode "restore will either restore the exact packages as listed in the lock file or fail if you updated the defined package dependencies". Locked mode therefore checks the declared dependencies, and is not documented to check that every transitive entry is what NuGet would choose (inferred from S1's wording; not stated as a limit by any source read). Two probes on 2026-12-05 (fresh worktree of the base commit, SDK 10.0.402, idle) showed locked restore failing a changed `contentHash` (NU1403) and a removed transitive entry (NU1102). A transitive version swapped for another real version with its true hash was not probed. Regeneration with `--force-evaluate` ("Forces restore to recompute the dependencies and update the lock file", S2) closes that gap by rule, so the gate does not rely on the untested case.

## 10. Deployment assumptions

A1. `dotnet restore Parchwell.slnx --force-evaluate`, run on the `ubuntu-24.04` runner with the SDK `global.json` pins, rewrites no committed lock file when the project files are unchanged. Evidence: on 2026-12-05 this session ran that command in a fresh worktree of the base commit, with SDK 10.0.402 (the `global.json` pin), idle, with a NuGet package cache whose prior state was not recorded; it exited 0 in 11.9 seconds and `git status --porcelain` printed nothing. It was not run on a GitHub runner. If it fails there, every pull request with an allowlisted reference change and its lock update is rejected (`lock-not-regenerated`) until an exception names it: fail closed, no false pass. No offline test can cover NuGet's resolution, so A1 is listed under Q1 until Hari accepts the risk by name.

## 11. Consequences

- From merge, the gate judges every pull request, Hari's included. Hari's own version bump in `Directory.Packages.props` changes lock files with no reference change, so R9a rejects it unless an exception names its diff hash. The hash is computed against the merge base, so a pull request whose build files `main` changed after it branched needs the hash computed again; in the merge queue the merge base is the queue's base, so an exception written for an out-of-date branch fails closed.
- Any open pull request that changes a build file other than by an allowlisted reference fails ".NET verification" once this merges.
- G4's row in "Merge autonomy" still reads "No: no check exists" after this merge. Changing it is the A1 admission pull request's work (Deferred work D1).

## 12. Acceptance commands

| ID | Command | Evidence |
|---|---|---|
| A1 | `python3 -m unittest discover -s scripts/tests -p test_build_file_gate.py -v` | every test in section 6 listed and passing, exit 0, locally and in the pull request's ".NET verification" run |
| A2 | the pull request's ".NET verification" run, step `Check build files against the allowlist` | log line `build-file-gate: no build files changed` |
| A3 | the pull request's "Lifecycle verification" run | step `Verify shell, workflows and rendered Kubernetes schemas` passes |
| A4 | `git diff --name-only origin/main...HEAD` | exactly the five paths in section 3 |
| A5 | `python3 scripts/build-file-gate.py hash --base origin/main --head origin/main` | prints `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`, the SHA-256 of empty input |

## 13. Deferred work

- D1. Update G4's "Meets the bar now" cell and admit class A1. Later execution, permitted only after this gate and G1 meet the bar on `main` (docs/agents/factory-implementation.md line 103). Responsible: the A1 admission pull request, planned on #696 (its plan's D3). Not on the verdict path. Blocks no verdict gate.
- D2. Whether lock files leave class H2. Decided by Hari at A1 admission ([#696 decision 7436870123](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/696#issuecomment-7436870123) point 2). Not on the verdict path.

## 14. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract in section 4, a requirement in section 5, a literal expected value in section 6 other than the line-number adjustment section 6 allows, or the scope in section 3.

## 15. Sources

Documentation tools used: the Microsoft Learn documentation server (search) for S1, S2 and S5; a web-fetch subagent for S3 and S4, whose quotes this session checked against the reports it relied on. All read 2026-12-05.

- S1. NuGet, "PackageReference in project files", section "Locking dependencies", https://learn.microsoft.com/nuget/consume-packages/package-references-in-project-files#locking-dependencies: "If locked mode is `true`, restore will either restore the exact packages as listed in the lock file or fail if you updated the defined package dependencies for the project after lock file was created"; "if there were no changes, it just restores the packages mentioned in the lock file. There is no re-evaluation of package dependencies"; and, under "Lock file extensibility", the project-specific `packages.<project_name>.lock.json`.
- S2. NuGet, "NuGet pack and restore as MSBuild targets", "restore target", https://learn.microsoft.com/nuget/reference/msbuild-targets#restore-target: `RestoreForceEvaluate` "Forces restore to recompute the dependencies and update the lock file without any warning."
- S3. actions/checkout v7.0.1: README.md, "0 indicates all history for all branches and tags" (https://github.com/actions/checkout/blob/v7.0.1/README.md); `src/ref-helper.ts`, `getRefSpecForAllHistory` returns `'+refs/heads/*:refs/remotes/origin/*'` (https://raw.githubusercontent.com/actions/checkout/v7.0.1/src/ref-helper.ts). The workflow pins checkout to `3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1`; that the tag and the SHA name the same commit is not verified here.
- S4. GitHub Docs, "Events that trigger workflows", section `merge_group`, https://docs.github.com/en/actions/writing-workflows/choosing-when-your-workflow-runs/events-that-trigger-workflows: `GITHUB_SHA` is "SHA of the merge group". The merge group's base commit is not taken from the event payload, because the webhook reference describes `merge_group` only as an object (https://docs.github.com/en/webhooks/webhook-events-and-payloads, `merge_group`); the gate uses the merge base with `origin/main` instead.
- S5. NuGet, "Central Package Management", "Overriding Package Versions", https://learn.microsoft.com/nuget/consume-packages/central-package-management#overriding-package-versions: "You can override an individual package version by using the `VersionOverride` property on a `<PackageReference />` item. This will take precedence over any centrally defined `<PackageVersion />`."

## 16. Open questions for Hari

- Q1. Accept deployment assumption A1 by name: NuGet regeneration on the GitHub runner reproduces committed lock files. Recommendation: accept; a failure blocks, it never passes a bad change. Alternative: drop R9b and rely on locked restore alone, which leaves the unprobed transitive-version case (section 9) open.
- Q2. Initial allowlist content. The authorities require an allowlist but name no entries. This plan ships it empty, so every reference change needs Hari's merge of an entry first. Alternative: seed it with the 61 reference and solution lines (count by `git grep -c` on the base commit) on `main` today, which would let agents remove and re-add those references without Hari. Recommendation: empty.
- Q3. Exception file and hash per gate. G2 (#728) and G3 (#729) are planned separately and may define their own exception files and diff hashes. This plan uses `scripts/build-file-exceptions.txt` and the E3 hash for G4 only. Alternative: one shared file and hash definition for all three, which needs those plans to agree. Recommendation: per gate now.
