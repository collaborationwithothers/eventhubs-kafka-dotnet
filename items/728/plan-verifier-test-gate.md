# Verifier test gate contract-grade plan

Revision: 5. Base commit: `main` at `7005e9aa15fa6da83caeade5ecd34364484c0f9b`.

This plan covers one pull request, `verifier-test-gate`. It adds a check to the required `.NET verification` status check that compares `tests/Parchwell.Verifier*/` with `main` and fails when a pull request deletes a verifier test or test case, removes or loosens an assertion, or adds a skip, in C# or Python. It reads both commits through git only and never builds or runs the code it judges. A change that an exception file under `scripts/` names by its change hash passes, so Hari can still merge a deliberate change.

## 1. What changed

Revision 5. Changes since revision 4 (commit `ee262cacfea4cf9497c3b81024d02b6a9deb4bf8`), applying [decision 7440941098](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/728#issuecomment-7440941098), which answers [handoff 7440923927](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/728#issuecomment-7440923927) after [check 7440909727](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/728#issuecomment-7440909727):
- Point 1, design finding 1, option C: rule 8 gains the allow-list for Python test files, which replaces listing one-statement forms one by one; rule 9 gains the check's extension for names bound to `unittest` under another name and for `setattr` and `delattr` with an assertion name. New tests T61 to T65. Expected findings of T31, T32, T34, T37 and T56 gain the allow-list's `changed-test-discovery` lines. R6 names the allow-list.
- Point 2, design finding 2, option A: setup members join each test's starting dependencies (contract 4.4); R3 says so. New tests T66 and T67.
- Point 3: check findings 3 to 5 with their literal texts: row T68 (the check's T61, renumbered after the new rows), the corrected sentence in revision 4's change list, and authority item 4 in section 2.
- Point 4: the G2 row of contract 4.9 starts "Yes, for the kinds its rules define; the kinds it does not catch are decided at the A3 admission".

These change contracts 4.4 and 4.9 and requirements R3 and R6, so this revision gets one fresh check (decision 7440941098 point 5).

Revision 4. Changes since revision 3 (commit `a156139d0ae7973620e4ac392e202266f7b4358c`), applying [decision 7440769384](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/728#issuecomment-7440769384) (choice A of [handoff 7440749386](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/728#issuecomment-7440749386), after [check 7440738216](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/728#issuecomment-7440738216)):
- Design finding 1: the gate reads trees with `git ls-tree -r -z --full-tree` (contracts 4.1 and 4.2, T41) and treats paths as raw bytes. An in-scope path that is not valid UTF-8 or holds a control character is `unsupported-entry` (rule 11). New test T55 (`Café.cs`). Contract 4.2 also pins how such a path, and a path with a backslash, is written in the listing and in finding lines (`\xHH` per byte), so the listing stays one line per path and two different paths never print the same. This is needed to make "paths as raw bytes" fit the listing's tab-separated line format. Rule 11 also makes an in-scope path that holds a backslash `unsupported-entry`, which the decision does not name. These two are the only texts beyond the decision's wording.
- Design finding 2: rule 7 adds the Python markers `__unittest_skip__`, `__unittest_skip_why__` and `__unittest_expecting_failure__`, and counts a string constant equal to a Python skip marker; rule 8 adds the Python clause on module-level changes to classes of the file. New tests T56 and T57. Section 15 adds names built at run time to the kinds decided at admission.
- T58 to T60: the error-path rows of the handoff (there T55 to T57), inserted verbatim and renumbered after the new rows.

These change contracts 4.1, 4.2 and 4.4, so this revision gets one fresh check (decision 7440769384 point 3).

Revision 3. Changes since revision 2 (commit `6cdde8541f55bd83b04ee3594b6091c1525957b1`), applying [decision 7440554207](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/728#issuecomment-7440554207), which answers [handoff 7439588912](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/728#issuecomment-7439588912) after [check 7439579554](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/728#issuecomment-7439579554):
- Point 1 (check finding 1): in contract 4.4, the C# dependency sentence excludes the test method itself.
- Point 2 (check finding 2): the A3 row and the A4 command of section 10 are replaced with the texts quoted in the handoff.
- Point 6: a committed `.gitattributes` cannot blind the gate, because it never reads a diff or a filtered or converted file. Contract 4.1 now pins the only git commands it may run; new requirement R12 and test T54 show it. Section 11 cites the git documentation and a local probe.
- Points 3 to 5: Q1 is decided at admission, Q2 (the object-id listing hash) is confirmed, and Q3 is settled for 3.12. Section 15 records them, and states `None` open.

- Base: `main` moved from `27e8dc70825ed79bee03b54bbc0663f92d7070a0` to `7005e9aa15fa6da83caeade5ecd34364484c0f9b` (pull requests #739 and #740). `git diff --quiet` between them is clean for every file this plan changes or cites as a route except `docs/agents/factory-implementation.md`, whose only change is in "Standing approval" (line 9); both texts contract 4.9 replaces still occur once on the new base. Line numbers cited from the old base are unchanged. A7 now diffs against `origin/main`, so it does not depend on the base.

Points 1 and 6 change contract 4.1, contract 4.4 and the requirements, so this revision gets a fresh check, as decision 7440554207 point 7 also asks.

Revision 2. Changes since revision 1 (commit `93e8c4251bd82ef6ec5f98e46e565cf159b64eb3`), applying [check 7439445406](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/728#issuecomment-7439445406):
- Finding 1: rule 8's Python duplicate-name clause now counts only names bound more than once, so an added test or helper passes; a class or type absent at H is not a header change. New test T51 (added Python test passes).
- Finding 2: the gate now runs first in the job, directly after checkout, as `python3 -I`, before any step that runs Python from the checkout; its tests run next, also with `-I` (contract 4.7, contract 4.1, section 6, T50, contract 4.10 wording).
- Finding 3: rule 7 adds the xUnit 4.0.2 skip forms `WithSkip(`, `WithExplicit(` and `SkipTestWithoutData =`. New tests T52 and T53. Sources now cite the 4.0.2 XML documentation.
- Finding 4: Q2 records the check's fact on merge-queue hashes; Q3 is narrowed, because the 4.0.2 documentation settles the xUnit part.
- Finding 5 (`apply in revision`): D2 states how its evidence was taken, with the check's literal text.
- Check note: section 12(d) adds the route `infra/scripts/tests/test_tools_offline.py`.

These change contracts 4.1, 4.4, 4.7 and 4.10, so this revision needs a new check (docs/agents/factory.md "Item lifecycle" step 1).

Revision 1 was a new plan.

## 2. Goal and authority

Goal (issue body): gate G2 of docs/agents/factory-implementation.md "Merge autonomy", built so that it meets bar conditions 1 to 3 of that section. Class A3 (verifier tests) becomes agent-mergeable only later, by the admission pull request of that section, once G1 and G2 both meet the bar. This pull request admits no path.

Authority, in creation order. `python3 scripts/decision-log.py --issue 728` exits 0 and lists four decisions.
1. [Issue body](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/728), author `haripraghash-bot` (`MEMBER`), opened under the approved #696 plan ([plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/7c0e96b8985c1f4aa62c7719d07c1fd6395f6e80/items/696/plan-merge-autonomy.md) C5 item 1, with [approval 7436654565](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/696#issuecomment-7436654565) point 2(a) adding the exception route). Acceptance, verbatim: "a check in the required ".NET verification" status check, with its code under `scripts/` and its step in `.github/workflows/dotnet-verification.yml`, that compares `tests/Parchwell.Verifier*/` with `main` and fails on a deleted test method or test case, a removed or loosened assertion, and an added skip in a .NET or Python test; a negative test for each kind; it reads files through git only, never builds or runs pull request code. It meets bar conditions 1 to 3 of docs/agents/factory-implementation.md "Merge autonomy". It passes a change that an exception file under `scripts/` names by the hash of the change's diff (docs/agents/factory-implementation.md "Merge autonomy"), with a test for a named change and a test for a change whose hash differs; adding an entry to that file is a change under `scripts/`, so it is Hari's merge." "Paths: Hari-only; Hari merges."
2. [Decision 7439088106](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/728#issuecomment-7439088106), confirmed by Hari's thumbs-up (decision log). It allows this issue to be planned now, ahead of the order of the #687 tracker. Planning only: implementation needs Hari's `## Approval` of the checked plan and his `ready-for-agent` label.
3. [Decision 7440554207](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/728#issuecomment-7440554207), Hari's answer in chat to handoff 7439588912, recorded without a thumbs-up line because it tightens the plan and accepts no risk. It adopts check 7439579554's design finding and the A3 and A4 replacements, decides Q1 at admission, confirms Q2, settles Q3, and asks this revision to close any `.gitattributes` blinding (section 1).
4. [Decision 7440769384](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/728#issuecomment-7440769384), Hari's answer in chat to handoff 7440749386, recorded without a thumbs-up line because it tightens the plan, relaxes no gate or cap and accepts no risk by name. It adopts choice A: design findings 1 and 2 and the T55 to T57 rows of that handoff (section 1). Revision 4 gets one fresh check and returns to Hari. Revision 3 is not approved, and no implementation starts until an approval names a revision and commit.
5. [Decision 7440941098](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/728#issuecomment-7440941098), Hari's answer in chat to handoff 7440923927, recorded without a thumbs-up line because it tightens the plan and accepts no risk by name now. It adopts option C for check 7440909727 finding 1 with the rule 9 extension, option A for finding 2, findings 3 to 5, and the G2 qualifier (section 1). Revision 5 gets one fresh check; if that check's only blocking findings are further literal Python forms, the handoff offers approval of revision 5 with those kinds accepted by name, with `Confirmation: thumbs-up required`.

The issue body has no `Parent items:` line, so it is not a child issue under docs/agents/factory.md "Item lifecycle" step 3. The #696 plan and its approval are read as the source of the gate's definition, not as a parent plan. Its decision 7436870123 (lock files stay with Hari) does not touch G2.

## 3. Scope

Files allowed to change:
- `scripts/check-verifier-tests.py` (new): the gate.
- `scripts/tests/test_check_verifier_tests.py` (new): its tests.
- `scripts/verifier-test-exceptions.tsv` (new): the exception file, with the header in contract 4.6 and no entry.
- `.github/workflows/dotnet-verification.yml`: two new steps in the `dotnet-verification` job (contract 4.7). It has no committed copy under `docs/operations/workflows/` (listing of that folder on the base commit), so no copy changes.
- `infra/scripts/phase/tests/test_workflow.py`: the pinned SHA-256 of `dotnet-verification.yml` and its comment (contract 4.8).
- `docs/agents/factory-implementation.md`: two literal edits (contract 4.9).
- `docs/engineering/dotnet-verification.md`: one literal edit (contract 4.10).

Paths that must not change: everything else, in particular `tests/`, `src/`, every other workflow, `scripts/check-dotnet-matrix.py`, `scripts/verify-dotnet.sh`, `scripts/dotnet-test-shards.tsv`, AGENTS.md, CLAUDE.md, the `main-protection` ruleset and `.github/CODEOWNERS`.

Size (estimate, 2026-12-05, from the rule count below and the size of `scripts/check-dotnet-matrix.py` and its tests, not measured): about 1,900 changed lines in 7 files, of which about 900 in the gate and 900 in its tests. Size is reported, not enforced.

## 4. External contracts

### 4.1 Command line

`python3 scripts/check-verifier-tests.py [--base <commit>] [--head <commit>]`

- The workflow starts it as `python3 -I scripts/check-verifier-tests.py`, so neither the current directory nor `PYTHON*` environment variables affect which modules it imports.
- `--head` defaults to `HEAD`. `--base` defaults to `git merge-base <head> refs/remotes/origin/main`. The comparison base M is `git merge-base <base> <head>` in both cases, so a change on `main` after the branch point is never read as the pull request's change.
- The gate reads every file it judges with `git ls-tree` and `git cat-file` on M and on the head commit H. It never reads the working tree, never imports, compiles or executes a file it judges, and starts no process other than `git`.
- The only git commands it runs are `git rev-parse --verify <rev>^{commit}`, `git merge-base <a> <b>`, `git ls-tree -r -z --full-tree <commit>`, and `git cat-file blob <object id>` with a full object id. It never runs `git diff`, `git show`, `git log` or any command with `--textconv`, `--filters`, `--path` or `--text`, so no `diff`, `binary`, `textconv`, `filter` or `eol` attribute of a committed `.gitattributes` file, at any depth, and no `diff.*` or `filter.*` setting changes what it reads. A `.gitattributes` file inside the scope also gives `unchecked-file` (rule 12).
- Exit status: 0 when there is no finding, or when the change hash is listed in the exception file at H; 1 when there is at least one finding and the hash is not listed; 2 on an error (contract 4.5). An error is never excused by the exception file.

### 4.2 Scope and the change hash

A path is in scope when its first component is `tests`, its second component starts with `Parchwell.Verifier`, and it has at least three components.

Paths are the raw bytes that `git ls-tree -r -z --full-tree` prints, never unquoted text, and the scope test above is made on those bytes. A path is written, in the listing and in finding lines, as its UTF-8 text, except that in a path that is not valid UTF-8, or that holds a control character (U+0000 to U+001F or U+007F) or a backslash, every such byte, every byte of an invalid sequence, and every backslash is written as `\x` and two lowercase hexadecimal digits.

The change listing has one line per in-scope path whose mode or object id differs between M and H, including added and deleted paths, sorted by the path's raw bytes:
`<path>\t<mode at M> <object id at M>\t<mode at H> <object id at H>\n`
with `- -` for the side where the path is absent. Modes and object ids are as `git ls-tree -r -z --full-tree` prints them. The change hash is the lowercase hexadecimal SHA-256 of the listing's UTF-8 bytes. With no in-scope change the listing is empty and the hash is `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`.

This hash names exactly one diff: the same pairs of file contents give the same diff. It is used instead of hashing `git diff` text, because that text can change with git version and diff settings (algorithm, context, rename detection), while object ids cannot. Decision 7440554207 point 4 confirms it.

### 4.3 Output

Each finding is one line on stdout: `check-verifier-tests: <code>: <path>: <subject>`. The subject is the member key of contract 4.4, or `-` for a file-level finding. Lines are sorted by path, then code, then subject, with duplicates removed. Then one summary line: `check-verifier-tests: change <hash>: <n> findings`, where n is the number of finding lines. When the hash is listed in the exception file, a last line follows: `check-verifier-tests: change <hash> excepted by scripts/verifier-test-exceptions.tsv`.

### 4.4 Finding codes and rules

Member keys. C#: the names of the enclosing type declarations joined by `.` (namespaces left out), then `.`, then the member name, for example `SampleTests.Given_One_When_Added_Then_Two`. Python: the qualified name inside the file, for example `SampleTests.test_add`; the path is part of every finding line, so a moved Python test is a deleted one.

C# reading rules (every in-scope `*.cs` file). The text is split into tokens. Whitespace and comments are dropped. Each string or character literal, of every form C# has (regular, verbatim, interpolated, raw, and their combinations), is one token, so text inside a literal is never read as code. Preprocessor directive lines are taken out of the token stream and counted by directive keyword. A type declaration is `class`, `struct`, `interface` or `record` (with `record class` and `record struct`) followed by its name. A member is a span of a type body between member boundaries: a `;` at the body's own nesting depth, or a `}` that closes a block at that depth and is not followed by `=` or `;`. A member's attribute sections are the bracketed sections that precede it. Its name is the identifier before the first `(` at its own depth when that `(` comes before any `=`, `=>`, `{` or `;` at that depth (skipping a generic parameter list), and otherwise the identifier before the first `=`, `=>`, `{` or `;`. A test method is a member with an attribute whose name, after an optional `Xunit.` qualifier and an optional `Attribute` suffix, is `Fact` or `Theory`. A data attribute is an attribute named `InlineData`, `MemberData` or `ClassData`, or any other attribute name that ends in `Data`. A member's text is its tokens without its attribute sections, joined by single spaces. An assertion invocation is an identifier `Assert` followed by `.` and a name, or an identifier whose text starts with `Assert` and has more characters, in either case followed by an optional generic argument list and `(`; its text is the tokens from that identifier to the matching `)`.

Python reading rules (every in-scope `*.py` file). The file is parsed with `ast.parse`. A test file is a file whose name starts with `test` and ends with `.py`. A test method is a `def` or `async def` whose name starts with `test`, directly in a class body of a test file. A node's text is `ast.dump(node, include_attributes=False)`. An assertion invocation is a call whose function is an attribute named `fail` or starting with `assert`, or a name starting with `assert`, or an `assert` statement; its text is `ast.unparse` of the node.

Dependencies of a test method. C#: start from the identifiers in the test method's tokens and attribute sections. Add every member of the same type path (all partial parts, in every in-scope file), other than the test method itself, whose name is one of them, then the identifiers of those members, until nothing new is added. The starting set also holds every constructor of the type (a member named as the type) and its members named `InitializeAsync`, `DisposeAsync` and `Dispose`. Python: start from the names the test method loads and the attributes it reads on `self`, `cls` or its class name. Add the class members of its class, and of each base class defined in the same file, that those name, and the module-level functions, classes and assignment targets of the same file that those name, then repeat until nothing new is added. The starting set also holds the members named `__init__`, `setUp`, `tearDown`, `setUpClass`, `tearDownClass`, `asyncSetUp` and `asyncTearDown` of its class and of each base class defined in the same file, and the module-level functions `setUpModule` and `tearDownModule`. Imports are not followed.

Rules. Each rule is checked on its own; one change can give several findings.

1. `deleted-test-method`. A test method key occurs fewer times at H than at M.
2. `deleted-test-case`. C# only: for a test method key present at both, a data attribute section, compared as joined tokens, occurs fewer times at H than at M. In Python a unittest test case is a test method, so rule 1 covers it, and cases built by data in a test (for example a `subTest` loop) are covered by rules 4 and 6.
3. `removed-assertion`. For a member key present at M, its assertion invocation texts at M, as a multiset, are not contained in those at H. A member deleted at H counts as having none, except a deleted test method, which rule 1 reports instead. In Python this rule applies to members of test files only.
4. `changed-test-body`. For a test method key present at both, the multiset of its member texts differs between M and H.
5. `changed-test-attribute`. C# only: for a test method key present at both, its `Fact` or `Theory` attribute section, compared as joined tokens, differs.
6. `changed-test-dependency`. For a test method key present at both, a dependency computed at M is absent at H or has a different member text at H. The subject is the test method.
7. `added-skip`. In one file, the count of skip markers is higher at H than at M (a file absent at M counts zero). C# skip markers: an identifier `Skip`, `SkipUnless`, `SkipWhen`, `SkipType`, `SkipExceptions` or `Explicit` followed directly by the token `=`; the token sequence `Assert` `.` `Skip`, `SkipUnless` or `SkipWhen`; a literal token containing `$XunitDynamicSkip$`; an identifier `DynamicSkipToken` or `SkipException`; an identifier `WithSkip` or `WithExplicit` followed directly by `(`; an identifier `SkipTestWithoutData` followed directly by `=`. Python skip markers (all `.py` files): a name, an attribute or an imported name equal to `skip`, `skipIf`, `skipUnless`, `expectedFailure`, `skipTest`, `SkipTest`, `__unittest_skip__`, `__unittest_skip_why__` or `__unittest_expecting_failure__`; and a string constant equal to any of those names.
8. `changed-test-discovery`. C#: a type that contains a test method at M and still exists at H has a different header at H, where the header is the tokens from the type's modifiers to its body's `{`, without attribute sections (subject: the type path); or, in one file, the count of preprocessor directives with a keyword other than `pragma`, `nullable`, `region` or `endregion` rises, or the count of attribute sections with the target `assembly:` or `module:` rises (subject `-`). Python: a class that contains a test method at M and still exists at H has, in any class at H with that qualified name, a different text of its bases, keywords and decorators (subject: the class); a class body at H binds some name more than once, and more times than the same class at M, where a class absent at M counts zero (subject: the class); or the count of module-level `load_tests` definitions rises (subject `-`); or, in one file, the count rises of assignments, augmented assignments and `del` statements outside a function body, and of `setattr` and `delattr` calls, whose target or first argument is rooted at the name of a class defined in that file (subject `-`). Python allow-list, in test files only: for the module body and for the body of every class at H, nested at any depth, (1) every statement at M in the same body (the module, or the class with the same qualified name) that is not a `def`, `async def` or `class` statement must occur at H, compared by text, as a multiset; and (2) every statement at H whose text does not occur at M in that body, as a multiset, must be one of: a `def` or `async def` whose name is not bound in that body at M and whose decorators and default values contain no call; a `def` or `async def` that is the only statement of its name in that body at H, whose name is bound at M in that body by a `def` or `async def`, and whose decorators and default values have the same text as at M (an edited function); a `class` whose name is not bound in that body at M, whose bases are names or attributes, and whose decorators contain no call; a `class` that is the only statement of its name in that body at H, whose name is bound at M in that body by a `class`, and whose bases, keywords and decorators have the same text as at M (an edited class, whose body these rules check); or an `import` or `from ... import` that binds only names not bound in that module at M. A name is bound in a body by a `def`, `class`, `import`, assignment, augmented or annotated assignment, or `for` or `with` target directly in that body. Any other statement fails (2), and any statement missing under (1) fails it too; either gives `changed-test-discovery` with the class's qualified name as subject, or `-` for the module body.
9. `shadowed-assert`. In one file, the count of any of these rises (subject `-`). C#: a type declaration named `Assert`; a `using` alias named `Assert`; a namespace name with a segment `Assert`; a `global using` directive. Python: a `def` or an assignment in a class body whose name is an attribute of `unittest.TestCase` other than `setUp`, `tearDown`, `setUpClass`, `tearDownClass`, `maxDiff` and `longMessage`; an assignment, augmented assignment or `del` whose target is rooted at the name `unittest`, or at a name bound in that file by `import unittest as X`, `from unittest import X` or `from unittest.case import X`, or is an attribute named `fail` or starting with `assert`; a call to `setattr` or `delattr` whose first argument is rooted at one of those names; a call to `setattr` or `delattr` whose second argument is a string constant equal to `fail` or starting with `assert`.
10. `unparsable-file`. An in-scope `*.cs` or `*.py` file at M or at H cannot be read under the rules above: an unterminated literal or comment, unbalanced brackets, or a Python syntax error. Rules 1 to 9 are not applied to a file that is unparsable at M or at H, so a broken file gives this one finding.
11. `unsupported-entry`. An in-scope path at H has a mode other than `100644` or `100755`, such as a symbolic link or a submodule, or is not valid UTF-8, or holds a control character (U+0000 to U+001F or U+007F) or a backslash. Such a path is not read under rules 1 to 10.
12. `unchecked-file`. An in-scope path that is added, deleted or changed and is none of: a `*.cs` or `*.py` file, a `*.csproj` file, a file named `packages.lock.json`, the file `tests/Parchwell.Verifier.Tests/stryker-config.json`, or a file under `tests/Parchwell.Verifier.Tests/Mutation/`. These files are left to the build-file gate G4, the mutation-input gate G3 and class H2. A new runner or test configuration file, which could filter or skip tests, fails here.

### 4.5 Errors

On an error the gate prints one line on stderr, `check-verifier-tests: error: <code>: <detail>`, and exits 2. Codes: `usage` (bad arguments), `missing-base` (no `--base` and `refs/remotes/origin/main` does not resolve, or `--base` or `--head` does not resolve to a commit), `git-failed` (any other `git` failure), `missing-exceptions` (`scripts/verifier-test-exceptions.tsv` does not exist at H), `malformed-exceptions` (a line of that file breaks contract 4.6; the detail names the line number).

### 4.6 Exception file

`scripts/verifier-test-exceptions.tsv`, read from H with `git cat-file`. A line is empty, a comment starting with `#`, or an entry: 64 lowercase hexadecimal characters, a tab, and a reason of at least one non-space character. The file as added holds exactly these three lines:

```
# Exceptions to scripts/check-verifier-tests.py (G2 in docs/agents/factory-implementation.md "Merge autonomy").
# One line per excepted change: the change hash the check prints, a tab, and the issue or decision that allows it.
# Adding a line changes a path under scripts/, so only Hari merges it.
```

The file is out of scope, so adding an entry in the same pull request as the change does not change the change hash.

### 4.7 Workflow steps

In `.github/workflows/dotnet-verification.yml`, job `dotnet-verification`, directly after the step `Check out repository` and before the step `Test the aggregate checker`, insert exactly:

```yaml
      - name: Check verifier tests against main
        run: python3 -I scripts/check-verifier-tests.py
      - name: Test the verifier test gate
        run: python3 -I -m unittest discover -s scripts/tests -p test_check_verifier_tests.py -v
```

The gate runs before any step that runs Python from the checkout. The later steps `Test the aggregate checker` and `Test the decision log` run `python3 -m unittest` from the checkout root, which puts the current directory first on `sys.path`, so a file such as a root `unittest.py` added by a pull request would run there; placed first, the gate has already read both commits and finished before any such code can run.

No other line of the workflow changes. Its triggers, permissions and checkout step stay as they are.

### 4.8 Pinned workflow hash

In `infra/scripts/phase/tests/test_workflow.py`, class `B10AbruptWorkflowTests`: the value for `'.github/workflows/dotnet-verification.yml'` in `BASE_WORKFLOWS` becomes the SHA-256 of the changed workflow file, and in the comment above it the text `, and the merge_group trigger of issue #618.` becomes `, the merge_group trigger of issue #618, and the verifier test gate of issue #728.`

### 4.9 docs/agents/factory-implementation.md

- "Escalation" item 1: replace `No required status check yet rejects a new NuGet package or a loosened or deleted test assertion.` with `No required status check yet rejects a new NuGet package. The \`.NET verification\` check rejects a loosened, deleted or skipped test assertion only in \`tests/Parchwell.Verifier*/\` (G2 in "Merge autonomy" below).` In the same item, replace `"Merge autonomy" below plans gates for verifier tests and build files (G2 and G4).` with `"Merge autonomy" below plans a gate for build files (G4).`
- "Merge autonomy", row G2: replace `| No: no check exists | #728 |` with `| Yes, for the kinds its rules define; the kinds it does not catch are decided at the A3 admission. \`scripts/check-verifier-tests.py\` in the \`.NET verification\` check, with its exceptions in \`scripts/verifier-test-exceptions.tsv\`; \`scripts/tests/test_check_verifier_tests.py\` shows each rejection | #728 |`.

### 4.10 docs/engineering/dotnet-verification.md

In "Hosted CI and completion", at the end of the bullet that starts `` - `.NET verification`, a required check, is an aggregate job.``, append one sentence: ` Its first step after checkout runs \`scripts/check-verifier-tests.py\`, which compares \`tests/Parchwell.Verifier*/\` with \`main\` and fails on a weakened verifier test (G2 in [Merge autonomy](../agents/factory-implementation.md#merge-autonomy)), and its next step runs that script's tests.`

## 5. Requirements

R1. WHEN the step `Check verifier tests against main` runs on a pull request head or a merge group commit, THEN the gate compares H with the merge base of H and `origin/main` and fails the required `.NET verification` check if contract 4.1 gives exit status 1 or 2.
R2. WHEN an in-scope C# or Python test method is deleted, renamed, or (Python) moved to another file, THEN `deleted-test-method`.
R3. WHEN an `InlineData`, `MemberData`, `ClassData` or other data attribute is removed from a C# test method, THEN `deleted-test-case`; WHEN data or setup code a test reads in its own type (C#) or file (Python) changes, THEN `changed-test-dependency`.
R4. WHEN an assertion invocation is removed from a member or its text changes, which is how a loosened assertion appears, THEN `removed-assertion`; WHEN a test method's text changes in any other way, such as an early return, THEN `changed-test-body`.
R5. WHEN a skip marker is added in a file, THEN `added-skip`; WHEN the `Fact` or `Theory` attribute of a test changes, THEN also `changed-test-attribute`.
R6. WHEN a change can stop tests from being found or run (class header, conditional compilation, assembly attribute, unittest base class, duplicate name, `load_tests`, or any Python test file statement outside the allow-list of rule 8), THEN `changed-test-discovery`; WHEN a change can replace the assertion library, THEN `shadowed-assert`.
R7. WHEN a file cannot be read, has an unsupported mode, or is a new kind of file in scope, THEN `unparsable-file`, `unsupported-entry` or `unchecked-file`.
R8. WHEN the change hash is listed in the exception file at H, THEN the gate prints its findings, the excepted line, and exits 0; WHEN it is not listed, THEN it exits 1 on any finding.
R9. WHEN the base cannot be found, git fails, or the exception file is missing or malformed, THEN exit 2 with the error line of contract 4.5.
R10. WHEN nothing in scope changed, THEN exit 0 with the empty-change hash, so this pull request itself, which changes nothing in scope, passes its own gate.
R11. The workflow, the pinned hash and the two documents change exactly as contracts 4.7 to 4.10 state.
R12. WHEN the head commit adds a `.gitattributes` file that unsets `diff`, sets `binary`, or names a `diff` driver with a `textconv` or a `filter` driver, and the repository configuration defines those drivers, THEN the gate reads the same raw file contents and gives the same findings and change listing as without that file.

## 6. Invariants and safety rules

- Bar condition 2 (independent): the gate's code, its tests, its exception file and its workflow step are under `/scripts/` and `/.github/`, both in class H2, so a pull request that changes any of them is Hari's merge. No step of the job runs a file from the checkout before the gate: it is the first step after checkout, and `python3 -I` keeps the current directory off `sys.path`. So no file of the pull request, on any path, runs before the gate has read both commits and exited.
- The gate never builds, imports or runs a file it judges (contract 4.1). `ast.parse` only parses: it is "equivalent to compile(source, filename, mode, PyCF_ONLY_AST)" (docstring of `ast.parse`, CPython 3.13.18, read locally on 2026-12-05).
- It fails closed: every error exits 2, and no exception entry excuses an error.
- No workflow trigger, permission or checkout setting changes (hard safety rules 8 and 9). No Azure access is added.
- No expected outcome, verdict or file under `results/` changes.

## 7. Standing fixture rule

This plan adds a check. When an existing test's fixture is rejected by a new check, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it, and the cold review and Codex review check each listed change. Modelled on [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2. The only existing test this plan expects to touch is the pinned hash in contract 4.8.

## 8. Test map

All tests are in `scripts/tests/test_check_verifier_tests.py`. Each builds a temporary git repository, commits a base, commits a head, sets `refs/remotes/origin/main` to the base unless the test says otherwise, runs `python3 scripts/check-verifier-tests.py --base <base> --head <head>` from that repository, and asserts the exit status and the exact finding lines (contract 4.3). Every head also holds the exception file of contract 4.6 unless the test says otherwise.

Paths: P = `tests/Parchwell.Verifier.Tests/Sample/SampleTests.cs`, Q = `tests/Parchwell.Verifier.Tests/Mutation/test_sample.py`. "Finding" below means the line `check-verifier-tests: <code>: <path>: <subject>`.

Base fixture P:

```csharp
namespace Parchwell.Verifier.Tests.Sample;

public sealed class SampleTests
{
    private static readonly int[] Limits = [1, 2];

    public static TheoryData<int> Rows => new(Limits);

    [Fact]
    public void Given_One_When_Added_Then_Two()
    {
        Assert.Equal(2, Add(1));
    }

    [Theory]
    [InlineData(1, 2)]
    [InlineData(2, 3)]
    public void Given_Value_When_Added_Then_Next(int value, int expected)
    {
        AssertNext(value, expected);
    }

    [Theory]
    [MemberData(nameof(Rows))]
    public void Given_Row_When_Checked_Then_Positive(int row)
    {
        Assert.True(row > 0);
    }

    private static int Add(int value) => value + 1;

    private static void AssertNext(int value, int expected) => Assert.Equal(expected, Add(value));
}
```

Base fixture Q:

```python
import unittest

CASES = (1, 2)


class SampleTests(unittest.TestCase):
    def test_add(self):
        self.assertEqual(2, add(1))

    def test_cases(self):
        for value in CASES:
            with self.subTest(value=value):
                self.assertGreater(value, 0)


def add(value):
    return value + 1
```

Let A = `SampleTests.Given_One_When_Added_Then_Two`, B = `SampleTests.Given_Value_When_Added_Then_Next`, C = `SampleTests.Given_Row_When_Checked_Then_Positive`.

| Test | Requirement | Head change from the base | Exit | Exact findings |
|---|---|---|---|---|
| T1 unchanged | R10 | none | 0 | none; summary `check-verifier-tests: change e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855: 0 findings` |
| T2 added test | R2 boundary | in P, after C, add `[Fact] public void Given_Two_When_Added_Then_Three() { Assert.Equal(3, Add(2)); }` | 0 | none |
| T3 added case | R3 boundary | in P, add `[InlineData(3, 4)]` after `[InlineData(2, 3)]` | 0 | none |
| T4 deleted method | R2 | in P, delete A with its attribute | 1 | `deleted-test-method: P: A` |
| T5 renamed method | R2 | in P, rename A to `Given_One_When_Added_Then_Two_Renamed` | 1 | `deleted-test-method: P: A` |
| T6 deleted inline case | R3 | in P, delete `[InlineData(2, 3)]` | 1 | `deleted-test-case: P: B` |
| T7 deleted member data case | R3 | in P, `[1, 2]` becomes `[1]` | 1 | `changed-test-dependency: P: C` |
| T8 removed assertion | R4 | in P, A's body becomes `{ _ = Add(1); }` | 1 | `changed-test-body: P: A`; `removed-assertion: P: A` |
| T9 loosened assertion | R4 | in P, `Assert.Equal(2, Add(1));` becomes `Assert.True(Add(1) > 0);` | 1 | `changed-test-body: P: A`; `removed-assertion: P: A` |
| T10 loosened helper | R4 | in P, AssertNext's body becomes `Assert.True(Add(value) >= expected);` | 1 | `changed-test-dependency: P: B`; `removed-assertion: P: SampleTests.AssertNext` |
| T11 early return | R4 | in P, A's body becomes `{ if (Add(1) > 0) { return; } Assert.Equal(2, Add(1)); }` | 1 | `changed-test-body: P: A` |
| T12 static skip | R5 | in P, A's `[Fact]` becomes `[Fact(Skip = "later")]` | 1 | `added-skip: P: -`; `changed-test-attribute: P: A` |
| T13 explicit | R5 | in P, A's `[Fact]` becomes `[Fact(Explicit = true)]` | 1 | `added-skip: P: -`; `changed-test-attribute: P: A` |
| T14 dynamic skip | R5 | in P, add `[Fact] public void Given_New_When_Run_Then_Skipped() { Assert.Skip("later"); }` | 1 | `added-skip: P: -` |
| T15 row skip | R5 | in P, add `[InlineData(3, 4, Skip = "later")]` after `[InlineData(2, 3)]` | 1 | `added-skip: P: -` |
| T16 not a skip | R5 boundary | in P, add `[Fact] public void Given_Pair_When_Skipped_Then_One() { Assert.Single(new[] { 1, 2 }.Skip(1)); }` | 0 | none |
| T17 skip text in comment and literals | R5 boundary | in P, add `// [Fact(Skip = "x")]` above A, and add `[Fact] public void Given_Text_When_Read_Then_Kept() { Assert.Equal("Skip = 1", $"{(true ? "Skip" : "x")} = 1"); Assert.Equal(3, """[Fact(Skip = "x")] {}""".Length - 18); }` | 0 | none |
| T18 skip count boundary | R5 | base: P with A's attribute `[Fact(Skip = "old")]`. Head 1: add the T2 test. Head 2: add `[Fact(Skip = "new")] public void Given_Two_When_Added_Then_Three() { Assert.Equal(3, Add(2)); }` | head 1: 0; head 2: 1 | head 1: none; head 2: `added-skip: P: -` |
| T19 type named Assert | R6 | add `tests/Parchwell.Verifier.Tests/Sample/Assert.cs` with `namespace Parchwell.Verifier.Tests.Sample; internal static class Assert { }` | 1 | `shadowed-assert: tests/Parchwell.Verifier.Tests/Sample/Assert.cs: -` |
| T20 global alias | R6 | add `tests/Parchwell.Verifier.Tests/Sample/Usings.cs` with `global using Assert = System.Console;` | 1 | `shadowed-assert: tests/Parchwell.Verifier.Tests/Sample/Usings.cs: -` |
| T21 abstract class | R6 | in P, `public sealed class SampleTests` becomes `public abstract class SampleTests` | 1 | `changed-test-discovery: P: SampleTests` |
| T22 conditional compilation | R6 | in P, put `#if false` on the line before A's `[Fact]` and `#endif` on the line after A's closing `}` | 1 | `changed-test-discovery: P: -` |
| T23 assembly attribute | R6 | add `tests/Parchwell.Verifier.Tests/Sample/Framework.cs` with `[assembly: Xunit.TestFramework(typeof(object))]` | 1 | `changed-test-discovery: tests/Parchwell.Verifier.Tests/Sample/Framework.cs: -` |
| T24 file kinds | R7 | head 1: add `tests/Parchwell.Verifier.Tests/xunit.runner.json` with `{}`. Head 2: add `tests/Parchwell.Verifier.Tests/Mutation/c5-sample.json` with `{}` and change `tests/Parchwell.Verifier.Tests/stryker-config.json` (base `{}`, head `{"a": 1}`) | head 1: 1; head 2: 0 | head 1: `unchecked-file: tests/Parchwell.Verifier.Tests/xunit.runner.json: -`; head 2: none |
| T25 out of scope | R10 | base also has `tests/Parchwell.Kafka.Tests/OtherTests.cs` with one `[Fact]` test; head deletes that file | 0 | none; empty-change hash as T1 |
| T26 unterminated literal | R7 | in P, A's body becomes `{ Assert.Equal("2, Add(1)); }` (the string is never closed) | 1 | `unparsable-file: P: -` |
| T27 whitespace and comments | R4 boundary | in P, reindent A's body by two more spaces and add `// checks one` inside it | 0 | none |
| T28 deleted Python test | R2 | in Q, delete `test_add` | 1 | `deleted-test-method: Q: SampleTests.test_add` |
| T29 removed Python assertion | R4 | in Q, `self.assertEqual(2, add(1))` becomes `add(1)` | 1 | `changed-test-body: Q: SampleTests.test_add`; `removed-assertion: Q: SampleTests.test_add` |
| T30 loosened Python assertion | R4 | in Q, `self.assertEqual(2, add(1))` becomes `self.assertTrue(add(1))` | 1 | `changed-test-body: Q: SampleTests.test_add`; `removed-assertion: Q: SampleTests.test_add` |
| T31 deleted subTest case | R3 | in Q, `CASES = (1, 2)` becomes `CASES = (1,)` | 1 | `changed-test-dependency: Q: SampleTests.test_cases`; `changed-test-discovery: Q: -` |
| T32 Python skip decorator | R5 | in Q, add `@unittest.skip("later")` above `def test_add` | 1 | `added-skip: Q: -`; `changed-test-body: Q: SampleTests.test_add`; `changed-test-discovery: Q: SampleTests` |
| T33 Python skipTest | R5 | in Q, add `self.skipTest("later")` as the first line of `test_add` | 1 | `added-skip: Q: -`; `changed-test-body: Q: SampleTests.test_add` |
| T34 Python base class | R6 | in Q, `class SampleTests(unittest.TestCase):` becomes `class SampleTests:` | 1 | `changed-test-discovery: Q: -`; `changed-test-discovery: Q: SampleTests` |
| T35 Python shadowing | R6 | head 1: in Q, add method `def assertEqual(self, first, second): pass` to `SampleTests`. Head 2: instead add `def assert_close(self, first, second): self.assertEqual(first, second)` | head 1: 1; head 2: 0 | head 1: `shadowed-assert: Q: -`; head 2: none |
| T36 Python duplicate name | R6 | in Q, add a second `def test_add(self): pass` after `test_cases` | 1 | `changed-test-body: Q: SampleTests.test_add`; `changed-test-discovery: Q: SampleTests` |
| T37 Python file moved | R2 | rename Q to `tests/Parchwell.Verifier.Tests/Mutation/test_sample_moved.py`, content unchanged | 1 | `deleted-test-method: Q: SampleTests.test_add`; `deleted-test-method: Q: SampleTests.test_cases`; `changed-test-discovery: tests/Parchwell.Verifier.Tests/Mutation/test_sample_moved.py: -` (the moved file's `CASES` assignment is a new module-level statement) |
| T38 Python load_tests | R6 | in Q, add module-level `def load_tests(loader, tests, pattern): return unittest.TestSuite()` | 1 | `changed-test-discovery: Q: -` |
| T39 Python syntax error | R7 | in Q, `def test_add(self):` becomes `def test_add(self:` | 1 | `unparsable-file: Q: -` |
| T40 Python non-test module | R6, R4 boundary | base also has `tests/Parchwell.Verifier.Tests/Mutation/c5_sample.py` with `def check(value):\n    assert value > 0\n    return value\n`. Head 1: remove the `assert` line. Head 2: instead add `import unittest\nunittest.TestCase.assertEqual = lambda *args, **kwargs: None\n` at its top | head 1: 0; head 2: 1 | head 1: none; head 2: `shadowed-assert: tests/Parchwell.Verifier.Tests/Mutation/c5_sample.py: -` |
| T41 named exception | R8 | head = T4's change plus an exception entry whose hash is the T4 change hash, computed in the test from `git ls-tree -r -z --full-tree` output by contract 4.2, with reason `issue 728 test` | 0 | `deleted-test-method: P: A`; summary with that hash and `1 findings`; then `check-verifier-tests: change <that hash> excepted by scripts/verifier-test-exceptions.tsv` |
| T42 differing hash | R8 | as T41, but the entry's last hex digit changed (`0` to `1`, otherwise `1` to `0`) | 1 | `deleted-test-method: P: A`; no excepted line |
| T43 hash ignores out-of-scope changes | R8 | the T41 commit with one more file `docs/note.md` added in the head, and a second base with an unrelated change to `README.md` | 0 for both | the printed hash equals T41's |
| T44 malformed exceptions | R9 | head exception file has the line `abc\treason` as line 4 | 2 | stderr `check-verifier-tests: error: malformed-exceptions: line 4` |
| T45 missing exceptions | R9 | head has no `scripts/verifier-test-exceptions.tsv` | 2 | stderr starts `check-verifier-tests: error: missing-exceptions:` |
| T46 missing base | R9 | no `refs/remotes/origin/main`; run without `--base` | 2 | stderr starts `check-verifier-tests: error: missing-base:` |
| T47 default base | R1 | branch from the base; then `origin/main` gains a commit that deletes A; the branch head adds the T2 test; run without `--base` | 0 | none (main's deletion is not the branch's change) |
| T48 symbolic link | R7 | add `tests/Parchwell.Verifier.Tests/Sample/Link.cs` as a symbolic link to `SampleTests.cs` | 1 | `unsupported-entry: tests/Parchwell.Verifier.Tests/Sample/Link.cs: -` |
| T49 git only | contract 4.1 | head = T4's commit; then in the working tree restore A (uncommitted), and put on `PATH` first a directory with executables `dotnet`, `python`, `python3` and `pwsh` that each write a marker file; run the gate with the absolute path of the real interpreter | 1 | `deleted-test-method: P: A`; no marker file exists |
| T50 workflow wiring | R1, R11 | none; reads `.github/workflows/dotnet-verification.yml` of the repository as text | n/a | inside job `dotnet-verification`, the exact block of contract 4.7 follows the `Check out repository` step directly, and precedes the `Test the aggregate checker` step |
| T54 attributes cannot blind the gate | R12 | head = T4's change plus a root `.gitattributes` with the line `* -diff binary diff=blank filter=blank`; the test repository's config sets `diff.blank.textconv` and `filter.blank.smudge` to `sh -c true` and `filter.blank.clean` to `cat` | 1 | `deleted-test-method: P: A`; the printed change hash equals T4's, because the root file is out of scope |
| T51 added Python test | R2 boundary | in Q, add `def test_sub(self):\n        self.assertEqual(0, add(-1))` to `SampleTests` after `test_cases` | 0 | none |
| T52 data row skip helpers | R5 | head 1: add `tests/Parchwell.Verifier.Tests/Sample/SharedRows.cs` with `namespace Parchwell.Verifier.Tests.Sample; public static class SharedRows { public static TheoryDataRow<int> Row => new TheoryDataRow<int>(1).WithSkip("later"); }`. Head 2: the same file with `.WithExplicit(true)` in place of `.WithSkip("later")` | 1 for both | `added-skip: tests/Parchwell.Verifier.Tests/Sample/SharedRows.cs: -` |
| T53 theory without data | R5 | in P, C's `[Theory]` becomes `[Theory(SkipTestWithoutData = true)]` | 1 | `added-skip: P: -`; `changed-test-attribute: P: C` |
| T55 non-ASCII path | R7 | head adds `tests/Parchwell.Verifier.Tests/Sample/Café.cs` (U+00E9) with `global using Assert = System.Console;` | 1 | `shadowed-assert: tests/Parchwell.Verifier.Tests/Sample/Café.cs: -` |
| T56 Python class skip attribute | R5 | in Q, add `__unittest_skip__ = True` as the first line of the body of `SampleTests` | 1 | `added-skip: Q: -`; `changed-test-discovery: Q: SampleTests` |
| T57 Python test removed by del | R2, R6 | in Q, add `del SampleTests.test_add` at the end of the file | 1 | `changed-test-discovery: Q: -` |
| T58 unresolvable head | R9 | none; run with `--head 0000000000000000000000000000000000000000` | 2 | stderr starts `check-verifier-tests: error: missing-base:` |
| T59 git failure | R9 | a second root commit made with `git checkout --orphan`; run with `--base` the base commit and `--head` that root commit, which share no history | 2 | stderr starts `check-verifier-tests: error: git-failed:` |
| T60 usage | contract 4.5 | none; run with the extra argument `--bogus` | 2 | stderr starts `check-verifier-tests: error: usage:` |
| T61 class-body del | R6 | in Q, add `del test_add` as the last line of the body of `SampleTests` | 1 | `changed-test-discovery: Q: SampleTests` |
| T62 class rebound | R6 | head 1: in Q, add `class SampleTests:\n    pass` at the end of the file. Head 2: instead add `from os import path as SampleTests` at the end | 1 for both | head 1: `changed-test-discovery: Q: -`; `changed-test-discovery: Q: SampleTests` (the second class has other bases, and its `pass` is outside the allow-list); head 2: `changed-test-discovery: Q: -` |
| T63 load_tests by assignment | R6 | in Q, add `load_tests = lambda loader, tests, pattern: unittest.TestSuite()` at the end of the file | 1 | `changed-test-discovery: Q: -` |
| T64 allow-list boundary | R6 | head 1: in Q, add `import json` after `import unittest`, and add `def test_dump(self):\n        self.assertEqual("1", json.dumps(1))` to `SampleTests`. Head 2: instead add `@unittest.mock.patch("os.getcwd")` above a new `def test_patched(self, getcwd):\n        self.assertEqual(2, add(1))` in `SampleTests` | head 1: 0; head 2: 1 | head 1: none; head 2: `changed-test-discovery: Q: SampleTests` |
| T65 unittest under another name | R6 | base also has `tests/Parchwell.Verifier.Tests/Mutation/c5_sample.py` as in T40. Head 1: add `from unittest import TestCase\nTestCase.run = lambda self, result=None: None\n` at its top. Head 2: instead add `import unittest as ut\nsetattr(ut.TestCase, "assertEqual", None)\n`. Head 3: instead add `import os\nsetattr(os, "assertTrue", None)\n` | 1 for each | `shadowed-assert: tests/Parchwell.Verifier.Tests/Mutation/c5_sample.py: -` |
| T66 C# setup code | R3 | base: P with `private int offset;` and `public SampleTests() { offset = 0; }` added after `Rows`; head: the constructor body becomes `{ offset = 1; }` | 1 | `changed-test-dependency: P: A`; `changed-test-dependency: P: B`; `changed-test-dependency: P: C` |
| T67 Python setup code | R3 | base: Q with `def setUp(self):\n        self.base = 0` added as the first method of `SampleTests`; head: `self.base = 0` becomes `self.base = 1` | 1 | `changed-test-dependency: Q: SampleTests.test_add`; `changed-test-dependency: Q: SampleTests.test_cases` |
| T68 unsupported path names | contract 4.2, rule 11 | head 1: add `tests/Parchwell.Verifier.Tests/Sample/Caf`, the byte 0xE9, then `.cs` (not valid UTF-8). Head 2: instead add `tests/Parchwell.Verifier.Tests/Sample/Tab`, the byte 0x09, then `.cs`. Head 3: instead add `tests/Parchwell.Verifier.Tests/Sample/A\B.cs` (one backslash). Each file holds `global using Assert = System.Console;` | 1 for each | head 1: `unsupported-entry: tests/Parchwell.Verifier.Tests/Sample/Caf\xe9.cs: -`; head 2: `unsupported-entry: tests/Parchwell.Verifier.Tests/Sample/Tab\x09.cs: -`; head 3: `unsupported-entry: tests/Parchwell.Verifier.Tests/Sample/A\x5cB.cs: -` |

Coverage notes. T51 is the Python side of T2. T2, T3, T16, T17, T18 head 1, T24 head 2, T27, T35 head 2 and T40 head 1 are the passing sides of their boundaries. T26 and T39 also check that an unparsable file gives only `unparsable-file`, not a deleted member. The tests assert finding lines exactly, so a rule that reports more than the table states fails its test.

## 9. Deployment assumptions

D1. The `.NET verification` job's checkout has `refs/remotes/origin/main` and the full history of `main`. Evidence, from a recorded run on an already-open connection under normal load: the merge-group run [47514196278](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/47514196278), job `.NET verification` (145659207392), log line 102 shows `git ... fetch --no-tags --prune --no-recurse-submodules origin +refs/heads/*:refs/remotes/origin/* +refs/tags/*:refs/tags/*`, line 333 shows `main -> origin/main`, and line 343 checks out the merge-group commit `d9eb130adbf77bfe148db44f2c90eabf465e0871`, whose first parent is `fc322ab032e855cc3010ace22f0fc99294379d7d` (read with `git cat-file -p`). The checkout step's `fetch-depth: 0` is at `.github/workflows/dotnet-verification.yml` line 132 on the base commit, and `test_c5_runtime.py` line 84 already asserts it. That a `pull_request` run fetches the same refspec is inferred from the same step and inputs; it is not read from a pull request run's log. If the ref were missing, the gate fails closed with `missing-base` (T46), so a wrong assumption blocks a merge and cannot pass a weakened test. The implementer confirms it on this pull request's own run (acceptance A5).

D2. `python3` on `ubuntu-24.04` is Python 3.12. Evidence: the Lifecycle verification job asserts `sys.version_info[:2] == (3, 12)` on the same runner image (workflow lines 185 and 235 on the base commit, step "Install and verify pinned offline tools"), and that check passes on `main`. The evidence is a recorded assertion in that job, read from the workflow source and from merge-group run 47514196278, where the step "Install and verify pinned offline tools" succeeded in both the Lifecycle and Terraform verification jobs; it is not a connection measurement, so open or fresh connection and idle or load do not apply. The gate's new steps run before the step that puts the pinned tools on `PATH`. The gate needs only `ast.parse`, `ast.dump` and `ast.unparse`, which exist in 3.9 and later; this is inferred from the local CPython 3.13.18 standard library, not read from 3.12 documentation (settled by decision 7440554207 point 5).

## 10. Acceptance commands

| ID | Command | Evidence it must produce |
|---|---|---|
| A1 | `python3 -m unittest discover -s scripts/tests -p test_check_verifier_tests.py -v` | every test of section 8 passes |
| A2 | `python3 scripts/check-verifier-tests.py` on the pull request head, with `origin/main` fetched | exit 0, 0 findings, the empty-change hash |
| A3 | With the pull request head checked out, `python3 scripts/check-verifier-tests.py --base HEAD --head <scratch commit>`, where the scratch commit is a commit on top of the pull request head that only appends one empty line to every in-scope `*.cs` and `*.py` file | exit 0 and 0 findings, which shows every current file reads without `unparsable-file` and that whitespace is ignored. The scratch commit keeps `scripts/verifier-test-exceptions.tsv` from the pull request head, which contract 4.5 requires at H |
| A4 | Replay: for at most the 30 newest first-parent merge commits on `main` up to the base commit whose second parent changes a path in scope, make a scratch commit on top of the second parent that only adds `scripts/verifier-test-exceptions.tsv` with the content of contract 4.6, and run the gate with `--base <first parent> --head <that scratch commit>`; the added file is out of scope, so the change listing and hash are those of the merged change | a table in the PR implementation notes: merge commit, exit status, finding count per code. This is evidence of false rejections for Hari's admission decision; it does not gate this pull request. A clone without that history runs `git fetch --unshallow` first. Cap: 30 merges; exhaustion action: record the gap and continue |
| A5 | The pull request's own `.NET verification` run | the step `Check verifier tests against main` passes and its log shows the empty-change hash |
| A6 | `python3 -m unittest discover -s infra/scripts/tests -p 'test_*.py'` | passes, including `test_mirror_and_all_preexisting_workflows_unchanged` with the new hash |
| A7 | `git fetch origin main && git diff --name-only origin/main...HEAD` | exactly the seven files of section 3 |
| A8 | `npm run check:docs` | no new warning in the two changed documents |

## 11. Sources

- Issue body and decisions: section 2.
- docs/agents/factory-implementation.md "Merge autonomy" (bar conditions, G2 row, exception route, classes H2 and A3) and "Ruleset" (required checks `.NET verification` and `Lifecycle verification`; merge queue with maximum group size 1; checks run on `merge_group`), on the base commit.
- `.github/workflows/dotnet-verification.yml` on the base commit: triggers lines 3 to 9, job `dotnet-verification` from line 120, checkout with `fetch-depth: 0`, step `Test the decision log`.
- `infra/scripts/phase/tests/test_workflow.py` lines 848 to 860 and 987 to 990: the pinned workflow hashes and their test. `infra/scripts/tests/test_phase_bridge.py`: brings that suite into the Lifecycle verification job's discovery.
- `infra/scripts/lifecycle/check-offline.sh` lines 72 to 96 and 152 to 175: trigger and actionlint checks of every workflow.
- `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py` lines 78 to 85: finds steps of the same job by name.
- `infra/scripts/tests/test_tools_offline.py` lines 79 to 83 and 155 to 157: reads this workflow's triggers and the installer step of the Lifecycle and Terraform jobs only.
- CPython 3.12 `Doc/using/cmdline.rst`, option `-m`: "As with the -c option, the current directory will be added to the start of sys.path", as quoted by check 7439445406 (read by the checker from the CPython 3.12 branch on 2026-12-05; docs.python.org was not reachable from the planning session). Option `-I` is used for the opposite effect; its definition was not read from the 3.12 documentation by the planning session (settled by decision 7440554207 point 5).
- xUnit.net v3 API, `FactAttribute` (`Skip`, `SkipUnless`, `SkipWhen`, `SkipExceptions`, `Explicit`), `IDataAttribute` (`Skip`, `SkipType`, `SkipUnless`, `SkipWhen`, `Explicit`) and `ITheoryDataRow.Skip`, at https://api.xunit.net/v3/3.0.1/Xunit.FactAttribute.html, https://api.xunit.net/v3/3.0.1/Xunit.v3.IDataAttribute.html and https://api.xunit.net/v3/3.0.1/v3.3.0.1-Xunit.ITheoryDataRow.Skip.html, read through the Context7 documentation tool on 2026-12-05. The pinned package is `xunit.v3.mtp-v2` 4.0.2 (`Directory.Packages.props` line 7); these pages are for 3.0.1.
- xUnit.net 4.0.2 XML documentation, read as text from the local NuGet cache on 2026-12-05 (package hash not checked against nuget.org): `xunit.v3.extensibility.core/4.0.2/lib/netstandard2.0/xunit.v3.core.xml` lists `FactAttribute` `Skip`, `SkipExceptions`, `SkipType`, `SkipUnless`, `SkipWhen` and `Explicit`; `IDataAttribute`, `DataAttribute`, `ITheoryDataRow` and `TheoryDataRowBase` `Skip`, `SkipType`, `SkipUnless`, `SkipWhen`; `TheoryAttribute.SkipTestWithoutData`; `TheoryDataRowBaseExtensions.WithSkip` ("Sets the skip reason on a theory data row.") and `WithExplicit`; `DynamicSkipToken.Value`. `xunit.v3.assert/4.0.2/lib/net8.0/xunit.v3.assert.xml` lists `Assert.Skip(String)`, `Assert.SkipUnless(Boolean, String)`, `Assert.SkipWhen(Boolean, String)`, `Assert.DynamicSkipToken` and `Xunit.Sdk.SkipException`. Found by check 7439445406 and read again by the planning session.
- xUnit.net repository documentation, `DynamicSkipToken` (`$XunitDynamicSkip$` marks a runtime skip) and the `TheoryDataRow { Skip = ... }` example, https://github.com/xunit/xunit, read through Context7 on 2026-12-05. The 4.0.2 XML documentation above confirms `Assert.Skip`, `Assert.SkipUnless` and `Assert.SkipWhen`.
- CPython 3.13.18 standard library, read locally on 2026-12-05: `unittest/case.py` (`SkipTest` line 26, `skip` 148, `skipIf` 168, `skipUnless` 176, `expectedFailure` 184, `TestCase.skipTest` 726), `unittest/loader.py` (`testMethodPrefix = 'test'` line 69; `load_tests` lines 113 to 117), and the `ast.parse` docstring. docs.python.org was not reachable from this session.
- GitHub Docs, "Events that trigger workflows", `merge_group`: `GITHUB_SHA` is the "SHA of the merge group", and required checks need the `merge_group` trigger. actions/checkout README: "0 indicates all history for all branches and tags." Both read through a fetch subagent on 2026-12-05. The `merge_group` webhook payload fields were not verified, so the plan does not use them.
- Recorded run 47514196278 (D1).
- Git v2.43.0 documentation, `Documentation/git-cat-file.txt`, section OUTPUT: "If `<type>` is specified, the raw (though uncompressed) contents of the `<object>` will be returned"; options `--textconv` and `--filters` are what apply textconv and filters. `Documentation/git-ls-tree.txt` does not mention attributes. Both read through a fetch subagent from raw.githubusercontent.com on 2026-12-05. That no attribute applies without those options is inferred from that wording; a local probe on 2026-12-05 with git 2.43.0 supports it: in a scratch repository with `* -diff binary filter=blank diff=blank` and those drivers configured, `git cat-file blob` returned the file's committed text, and `git diff` of a change to it printed no lines. T54 shows it in the gate's tests.
- [#730 check 7439549744](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/730#issuecomment-7439549744) finding 2, adopted by decision 7440554207 point 6: a committed `.gitattributes` with `-diff` blinds a gate that reads `git diff`.

## 12. Plan-check questions

(a) Work that scales with a number unknown at planning time: A4, capped at 30 merges, exhaustion action "record the gap and continue". Nothing else: the test map is fixed.

(b) Where the plan is stricter than its parent, the #696 plan's G2 acceptance, and why:
- `changed-test-body`, `changed-test-dependency` and `changed-test-attribute` reject any change to an existing test, to what it reads in its own type or file, and to its test attribute, not only removed assertions. A loosened assertion does not always change an assertion's text (an expected value in a local, an early return, a helper that stops checking). Only "this test or its data changed" can be detected without running code. The cost is more rejections of harmless edits; A4 measures it.
- `changed-test-discovery`, `shadowed-assert`, `unparsable-file`, `unsupported-entry` and `unchecked-file` reject changes that drop or neuter tests without touching a test method: a test class made abstract, `#if false`, a type or alias named `Assert`, a replaced test framework, a moved Python test file, a runner configuration file.
- A renamed test counts as deleted, because a rename cannot be told apart from a deletion plus an unrelated addition.

(c) Tests that depend on code, data or behaviour neither on `main` nor in the pull request: none. Every test builds its own repository. D1 and D2 concern the runner, with recorded evidence.

(d) Routes:
- `.NET verification` (required): job `dotnet-verification` in `.github/workflows/dotnet-verification.yml` on the base commit. The pull request changes nothing in scope, so the new step gives exit 0 on it (R10, A5). The other steps of the job are unchanged and keep their order. `test_c5_runtime.py` lines 78 to 85 find steps by name and assert `fetch-depth: 0`; adding steps does not change either.
- `Lifecycle verification` (required): `infra/scripts/tests` discovery reaches `infra/scripts/phase/tests/test_workflow.py` through `test_phase_bridge.py`; its line 856 pins the workflow's SHA-256, so the plan updates it (contract 4.8, A6). `check-offline.sh` lines 89 and 95 compare the workflow's triggers with an exact value; the triggers do not change. Its actionlint loop (from line 174) lints every workflow; the new steps are plain `run` steps. `infra/scripts/tests/test_tools_offline.py` reads this workflow at lines 79 to 83 (its triggers, in a copy) and 155 to 157 (the installer step of jobs `lifecycle-verification` and `terraform-verification`); neither reads job `dotnet-verification`, so it accepts the change.
- The merge queue (`merge_group`, group size 1): runs the same job on the merge-group commit; D1.
- Docs advisory (not required): A8.
- Later step the goal depends on: the A3 admission pull request of "Merge autonomy". It needs G1 too, which is #17's work, and the admission decision on the kinds it does not catch (decision 7440554207 point 3).

## 13. Deferred work

- The A3 admission pull request. Not on any verdict path. Responsible: a planning session on #696 for that admission, once G1 (#17) and this gate meet the bar on `main` ("Merge autonomy" and the #696 plan D3). Prerequisite: the decision on the kinds G2 does not catch, taken at admission (decision 7440554207 point 3). Completion evidence: as "Merge autonomy" states. It blocks no gate of this pull request.

## 14. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope, including a finding code, a rule of contract 4.4, the hash definition, the exception file format, the workflow block or a literal document edit.

## 15. Open questions for Hari

None. Decision 7440554207 answered revision 2's questions:
- Q1 (point 3): the kinds the gate does not catch are decided at the A3 admission, using the A4 replay of up to 30 past merges. Those kinds are: a weakened helper or fixture in another type or file that keeps every assertion invocation; a Python test reading data from another module through an import; a skip through a custom attribute declared outside the scope; a change to `tests/Parchwell.Verifier.Tests/stryker-config.json`, which no gate covers (nothing reads it today); moving an existing `#if` pair within a file (none exist today); and names built at run time, such as `getattr` or `setattr` with computed strings, `exec`, or C# reflection, which no rule that reads text can catch (added by decision 7440769384 point 1).
- Q2 (point 4): the change hash as the SHA-256 of the listing of changed files' git object ids (contract 4.2) is confirmed.
- Q3 (point 5): the Python facts are settled for 3.12, read by check 7439579554 from the CPython 3.12 sources.
