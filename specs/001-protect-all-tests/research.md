# Research: Protect all tests from weakening

Read on 2026-12-24 at `origin/main` `f109fa5d`. The counts come from a throwaway prototype that ran the existing reader over the repository. They are not a measurement of the finished gate.

## 1. How to read C# tests

- **Decision**: Load `scripts/check-verifier-tests.py` as a library and reuse its git access, C# and Python readers and its per-file rules. Do not edit that file.
- **Rationale**: Its `CsFile` reader parsed all 270 C# files of the five other test projects with no failure: 1,676 tests and 8,618 assertions. An untouched file keeps the verifier gate exactly as strict as today (FR-008).
- **How**: Every gate step runs `python3 -I`, which leaves the script's own folder off the import path, and the file name has hyphens. So the new script loads it with `importlib.util.spec_from_file_location` from its own resolved path, as `scripts/tests/test_gate_route.py` already does.
- **Alternatives considered**: A `--scope` option on the existing script. Rejected: every later change to the lighter rules would edit the verifier's gate (FR-009). A copy of the reader. Rejected: two copies drift apart.

## 2. Which existing rules fit "clear weakening only"

- **Decision**: Keep the findings `deleted-test-method`, `deleted-test-case`, `removed-assertion`, `added-skip`, `changed-test-discovery`, `shadowed-assert`, `unparsable-file` and `unsupported-entry`. Drop `changed-test-body`, `changed-test-attribute` and `changed-test-dependency`, which flag any edit.
- **Rationale**: The dropped three are the strict rules that FR-003 excludes.
- **Effect of dropping them**: Four kinds of clear weakening were caught only by the dropped rules, so the new gate needs its own rules for them. See 3.

## 3. Weakening that the kept rules miss

- **Removed call to a checking helper**: A test can lose `VerifyIndexDescriptors(...)`, a helper that holds assertions. The reader counts only `Assert.X(...)` and calls whose name starts with `Assert`. The prototype found 134 helpers that hold assertions. **Decision**: count calls to such helpers as assertions.
- **Shrunk list of cases**: 26 `MemberData` attributes name a member that supplies cases. The reader sees the attribute, not the list. **Decision**: a removed or changed entry in such a member is a `deleted-test-case`. Added entries pass where the source lists its entries.
- **Test method made undiscoverable**: `abstract` added on an existing test method. A test method that loses `public` still runs: xunit.v3.mtp-v2 4.0.2 ran private and internal test methods in a probe project on 2026-12-25. **Decision**: report `changed-test-discovery`.
- **Swapped skip**: The reused rule counts skips per file. Removing one skip and adding another in the same file leaves the count as it was; a run of the reader on 2026-12-24 confirmed that only the dropped `changed-test-attribute` sees it. **Decision**: also compare the skips of each test and helper, where a new one had none before.
- **Alternatives considered**: Accept these as known gaps. Rejected: FR-002 names all four kinds.

## 4. A renamed variable that an assertion uses

- **Decision**: `Assert.Equal(2, total)` changed to `Assert.Equal(2, sum)` is reported as a changed assertion.
- **Rationale**: From the text alone the gate cannot tell a renamed variable from a swapped one. Swapping what is checked is a real weakening.
- **Effect**: A renamed variable passes only when no assertion uses it. Hari accepted this with the plan (issue 841, comment 8046667176), and FR-003 now says so.

## 5. Files that are not test code

- **Decision**: Judge by path.
  - `tests/fixtures/`, `tests/verification-fixtures/` and `tests/terraform/`: a changed or deleted existing file is a finding, an added file passes.
  - `*.csproj`, `packages.lock.json` and `packages.*.lock.json` in a test project: left to gate G4, which rejects every change except an allowlisted reference (`docs/agents/factory-merge-autonomy.md` "Merge autonomy").
  - Anything else: a finding when added, changed or deleted.
- **Rationale**: FR-004, FR-012 and FR-014.

## 6. Name, routing and place in the workflow

- **Decision**: The gate is G5, in `scripts/check-tests.py`. It runs through `scripts/gate-route.py` in the required `.NET verification` job, directly after the G2 step.
- **Rationale**: `gate-route.py` already gives FR-005: a failing gate passes only when Hari approved the head commit, and one approval clears every gate. It accepts only G2, G3 and G4 today, so G5 must be added.
- **Constraint**: `scripts/tests/test_gate_route.py` requires that only gate steps stand between the first and last gate step, and that "Download verification reports" follows the last one. Directly after G2 satisfies both.

## 7. Expected effect on Hari

- **Prototype replay**: of 38 merges since 2026-11-24 that changed these test projects, the kept rules flag 17. 14 of those already touched a Hari-only path. 3 would have needed a new approval. The new rules of section 3 and the path rules of section 5 are not in this count, so the final number can be higher.

## 8. Test tiers do not hide a test in CI

- **Decision**: A changed `Trait("Tier", ...)` is not a finding.
- **Rationale**: The trait leaves a test out only of the fast and sandbox runs (`scripts/verify-dotnet.sh:75-79`). The required check passes no `--tier` (`.github/workflows/dotnet-verification.yml:88`), so it runs every tier.
