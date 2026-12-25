# Data Model: Protect all tests from weakening

The gate stores nothing. These are the things it works with in one run.

| Entity | Fields | Rules |
|---|---|---|
| Changed file | path, state at the merge base, state at the head | `Changed file.path` belongs to exactly one path class below |
| Path class | kind: verifier, shared data, Terraform test, test project or loose file | Decides which rules apply |
| Test member | file, type path, name, modifiers, assertions, case attributes, is a test | Compared by file and full name, so a move or rename counts as deleted |
| Checking helper | name, returns a value or not | A non-test member of the same test project that holds an assertion, or that calls another checking helper unqualified or on `this`, `base` or a type of that project, at the merge base. Also a local function that holds an assertion, for calls inside the same member |
| Case source | member name, entries | A member that a `MemberData` attribute names, or a class that `ClassData` names, at the merge base. Looked up in the whole test project, see the contract |
| Finding | code, path, subject | One line of output. Any finding fails the gate |

## Path classes

An entry that is not a regular file, or whose path has a control character or a backslash, is `unsupported-entry` in every class except Verifier. That comes before "Passes".

| Class | Paths | Changed or deleted | Added |
|---|---|---|---|
| Verifier | `tests/Parchwell.Verifier*/` | Ignored, G2 judges it | Ignored |
| Shared data | `tests/fixtures/`, `tests/verification-fixtures/` | `changed-test-data` | Passes |
| Terraform test | `tests/terraform/` | `changed-terraform-test` | Passes |
| Test project | every other folder under `tests/` | by file kind | by file kind |
| Loose file | a file directly in `tests/` | `unchecked-file` | `unchecked-file` |

File kinds in a test project: `.cs` and `.py` get the test rules; `*.csproj`, `packages.lock.json` and `packages.*.lock.json` are ignored because G4 judges them (`scripts/build-file-gate.py` rejects every line that is not an allowlisted reference, and `test_T5_removed_compile_item_is_rejected` shows it for a compile item); any other kind is `unchecked-file`.
