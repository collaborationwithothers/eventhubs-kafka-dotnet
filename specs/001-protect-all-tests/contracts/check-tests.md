# Contract: scripts/check-tests.py

```text
python3 -I scripts/check-tests.py [--base REV] [--head REV]
```

Without arguments it compares `HEAD` with its merge base with `refs/remotes/origin/main`, as `scripts/check-verifier-tests.py` does. It reads commits through git only. It never reads the working tree and never imports, compiles or runs a file it judges.

| Exit status | Meaning |
|---|---|
| 0 | No finding |
| 1 | One or more findings |
| 2 | Error: wrong usage, a commit that does not resolve, or a git failure |

`scripts/gate-route.py` treats 1 and 2 alike as a failed gate, so Hari's approval of the head commit clears either.

## Output

One line per finding, then two lines per distinct code, then the count:

```text
check-tests: <code>: <path>: <subject>
check-tests: rule <code>: docs/agents/factory-merge-autonomy.md "Merge autonomy" G5
check-tests: fix <code>: <what to do>
check-tests: <n> findings
```

The subject is the full name of the test or helper. For a finding about a class it is the class name. For a changed case source it is the name of the source member or class. For a finding about a whole file it is `-`. The file-level skip count is reported only when no test or helper in the file explains it. Equal findings are printed once, sorted by path, code and subject.

On exit status 2 the output goes to standard error: one line `check-tests: error: <code>: <message>`, then the rule and fix lines of that code, and no count. `scripts/check-verifier-tests.py` does the same.

The fix texts of reused codes are those of `scripts/check-verifier-tests.py`, reworded where they name the verifier's folder. The new codes have these:

- `changed-test-data`: restore the shared test data file and add new data as a new file, or hand off to Hari for approval of the head commit
- `changed-terraform-test`: restore the Terraform test file and add new checks as a new file, or hand off to Hari for approval of the head commit
- `unchecked-file`: restore a changed or deleted file, move an added one out of `tests/`, or hand off to Hari for approval of the head commit

## Codes

| Code | Reported when | Source |
|---|---|---|
| `deleted-test-method` | A test is gone from its file, also when renamed or moved | existing rule |
| `deleted-test-case` | A case attribute is gone, or an entry of a case source is removed or changed | existing rule, extended |
| `removed-assertion` | An assertion is removed or its text changed, in a test or a helper; or a call to a checking helper is removed; or one of these loses the `await` directly before it, or is no longer the task that a member or local function returns | existing rule, extended |
| `added-skip` | A file holds more skips than before, or a test or helper holds more skips than before in its attributes or body. One that is new had none before | existing rule, extended |
| `changed-test-discovery` | A test class header changes (also when it gains `abstract` or loses `public`), a conditional compiler directive (`#if`, `#elif`, `#else`, `#endif`) or an assembly attribute is added, or a test method gains `abstract` | existing rule, extended |
| `shadowed-assert` | A name hides the assertion library | existing rule |
| `changed-test-data` | An existing shared data file is changed or deleted | new |
| `changed-terraform-test` | An existing Terraform test file is changed or deleted | new |
| `unchecked-file` | A kind of file without a rule is added, changed or deleted | new for these projects |
| `unparsable-file` | A C# or Python test file cannot be read | existing rule |
| `unsupported-entry` | A path is not a regular file or has a control character or backslash | existing rule |
| `usage`, `missing-base`, `git-failed` | The gate cannot reach a result (exit status 2) | existing |
| `internal-error` | The gate itself fails with an unexpected error (exit status 2) | new |

## Checking helpers

- A helper that returns nothing (`void`, `Task` or `ValueTask`) counts by the full text of the call, so `CheckTotal(5)` changed to `CheckTotal(4)` is a finding.
- A helper that returns a value counts by the number of calls, so a changed argument passes.

- A member is a checking helper when it holds an assertion, or when it calls another checking helper unqualified or on `this`, `base` or a type of the same project. A call on another object does not make its caller a helper: matched by name alone, ordinary calls such as `list.Add(x)` did, and in the load generator tests 232 names counted instead of 61.
- A local function that holds an assertion is a checking helper for the calls inside the same member.
- Once a name is a checking helper, a call of that name on any object counts.
- The lookup is by name in the test's own project, at the merge base. Members with the same name count as one: if any of them holds an assertion, all calls of that name count, and if any of them returns nothing, the full text counts. The error is then on the side of asking Hari.

## Case sources

- The lookup is by name in the whole test project, at the merge base: every member with a name that a `MemberData` attribute gives, as `nameof(X)` or as text, in any class, and every class that a `ClassData` attribute names. So an inherited source and one in another class are found, and a pull request that changes only the source's file is judged too.
- The entries are the top-level elements of the member's collection initialiser. Every old entry must still be there, and the text around the initialiser must be unchanged.
- A member without a collection initialiser is compared as a whole. Any change is a finding.
- A `ClassData` class is compared as a whole.

## Added files and added tests

A new file is compared with an empty one. A new test passes, unless it brings a skip, a conditional compiler directive, an assembly attribute, an added `global using`, a name that hides the assertion library, or a new Python test class that holds more than methods.

## Python test files

`deleted-test-method`, `removed-assertion`, `added-skip` and `changed-test-discovery` apply as in the reused Python rules, with skips compared function by function too. A changed class line, changed module-level code or a lost `test` name are the discovery triggers.

## Not caught

This list holds the known cases. It is not complete, because the gate reads text and does not run the tests.

- A test that keeps its assertions but no longer reaches them, or whose setup no longer exercises anything real.
- A changed argument to a helper that returns a value, even when that argument is the expected value.
- A removed call to a checking helper that lives in another folder under `tests/`. On 2026-12-24 no test project references another one, and the one shared C# file holds no assertion.
- In Python: a changed list of cases inside a function or in a helper module, and a removed call to a checking helper. No Python test exists in these projects on 2026-12-24.
- A weaker check inside production code that a test calls.
- A case source outside the test's own project.
- An existing conditional compiler directive that is moved or whose condition changes, or a test that is moved into or added inside an existing pair.
- A changed expected value that is held outside the assertion's own text, such as `var expected = 5;` changed to `var expected = 4;`.
- A skip in a form that the reused `count_skips` functions do not recognise.
- A case source built from another member, when only that other member changes.
- A helper that reaches an assertion only through a call on another object, such as `other.Verify()`.
- A changed object that a helper is called on.
- A helper with assertions that is passed by name, such as `ForEach(Check)`, when that use is removed.
- A removed call to a function with assertions that is held in a variable, such as `act()` after `Action act = () => Assert.Equal(...)`. A change to the assertions inside it is caught.
- A removed `await` that does not stand directly before the assertion or helper call, such as one on a stored task or on `Task.WhenAll(...)`.
- A new member that hides an inherited checking helper or an inherited case source.
- A new local function, lambda variable or overload that takes over calls to a checking helper.
- A removed `.Wait()` or `.GetAwaiter().GetResult()` on a check.
- A check that a lambda or anonymous method returns and then no longer returns, such as `Run(() => { return CheckAsync(); })`.
- A check that is returned inside a larger expression, such as `=> ready ? CheckAsync() : Task.CompletedTask`, and then no longer returned.
- A removed use of a property that holds assertions, or of a constructor that does when it is written `new(...)`.
- A case source named through a constant, or one that a custom data attribute supplies.
- A class that inherits its tests and holds none of its own, when it is deleted or stops being found, and an outer class that loses `public` or gains `abstract` around a nested test class.
- A removed row in the base class of a class that `ClassData` names.
- A removed `SkipUnless` or `SkipWhen` that makes a conditional skip unconditional, or a changed condition that one of them names.
- A new type or alias that hides an xunit attribute, such as `class FactAttribute`.
- A new member, parameter or local named `Assert`, when another use of `Assert` as a name is removed from the same file. The gate compares how many there are.
- A changed `Trait("Tier", ...)`. It passes on purpose, because the required check runs every tier.
- A change outside `tests/` that leaves tests out. A solution file is left to G4. `Directory.*.props`, `scripts/` and `.github/` need Hari's review through the ruleset. No gate and no ruleset pattern covers a `*.targets` file outside those folders, such as a new `Directory.Build.targets`.
- Tests outside `tests/`.
