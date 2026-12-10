#!/usr/bin/env python3
"""Reject weakened verifier tests before merge (gate G2 of docs/agents/factory-merge-autonomy.md "Merge autonomy").

The gate compares tests/Parchwell.Verifier*/ at the pull request head (H) with
the merge base (M) and fails on a deleted test or test case, a removed or
loosened assertion, an added skip, and changes that stop tests from being found
or that replace the assertion library, in C# and Python.

It reads both commits through git only: `git rev-parse`, `git merge-base`,
`git ls-tree -r -z --full-tree` and `git cat-file blob <object id>`. It never
reads the working tree and never imports, compiles or executes a file it
judges. It has no exception file: scripts/gate-route.py decides, from Hari's
review of the pull request head, whether a failing run can still merge
(docs/agents/factory-merge-autonomy.md "Merge autonomy", "Gate routing").

Exit status: 0 no finding, 1 findings, 2 error.

After the findings, or after an error line, the script names the rule each
failure code breaks and its fix: two lines per distinct code, "rule <code>:
<file> "<section>" G2" and "fix <code>: <text>" (issue 826, plan section 3).
The findings count line stays last.
"""

import ast
import re
import subprocess
import sys
import unittest
import warnings
from collections import Counter

PREFIX = "check-verifier-tests"
ORIGIN_MAIN = "refs/remotes/origin/main"
OK_MODES = ("100644", "100755")

# Where each failure code's rule lives, and what fixes it. The rule pointer test
# in scripts/tests/test_gate_route.py checks that every named section exists, so a
# later edit of the governance text cannot leave a pointer to nothing.
OPS_FIX = ('not caused by the change; rerun the check, and if it fails again hand off to Hari '
           'under AGENTS.md GOVERNANCE "Handoffs" with this output')
_G2 = ("docs/agents/factory-merge-autonomy.md", "Merge autonomy", "G2")
RULE_POINTERS = {
    "deleted-test-method": _G2 + ("restore the deleted test method; a renamed method counts as deleted",),
    "deleted-test-case": _G2 + ("restore the removed InlineData, MemberData or ClassData case",),
    "changed-test-body": _G2 + ("restore the body of the existing test; add new behaviour as a new test method",),
    "changed-test-attribute": _G2 + ("restore the attributes the test has on main",),
    "changed-test-dependency": _G2 + ("restore the helpers, setup members and decorators the test uses as they "
                                      "are on main, and add no setup member",),
    "removed-assertion": _G2 + ("restore the removed or loosened assertion",),
    "added-skip": _G2 + ("remove the added skip",),
    "changed-test-discovery": _G2 + ("restore the class headers, directives, assembly attributes or module-level "
                                     "code that decide which tests run",),
    "shadowed-assert": _G2 + ("remove the name that shadows Assert or an assertion method",),
    "unsupported-entry": _G2 + ("make the entry a regular file of mode 100644 or 100755 whose path has no "
                                "control character or backslash",),
    "unchecked-file": _G2 + ("under tests/Parchwell.Verifier*/ change only .cs, .py, .csproj and "
                             "packages.lock.json files, tests/Parchwell.Verifier.Tests/stryker-config.json and "
                             "files under tests/Parchwell.Verifier.Tests/Mutation/",),
    "unparsable-file": _G2 + ("make the file parse as C# or Python",),
    "git-failed": _G2 + (OPS_FIX,),
    "missing-base": _G2 + ("fetch origin/main, or pass --base and --head as commits that resolve",),
    "usage": _G2 + ("run as check-verifier-tests.py [--base REV] [--head REV]",),
}

CS_TYPE_KEYWORDS = ("class", "struct", "interface", "record", "enum")
CS_DATA_ATTRIBUTES = ("InlineData", "MemberData", "ClassData")
CS_SKIP_ASSIGNED = ("Skip", "SkipUnless", "SkipWhen", "SkipType", "SkipExceptions", "Explicit")
CS_SKIP_CALLED = ("WithSkip", "WithExplicit")
CS_IGNORED_DIRECTIVES = ("pragma", "nullable", "region", "endregion")
PY_SKIP_NAMES = frozenset((
    "skip", "skipIf", "skipUnless", "expectedFailure", "skipTest", "SkipTest",
    "__unittest_skip__", "__unittest_skip_why__", "__unittest_expecting_failure__",
))
PY_SETUP_CLASS = ("__init__", "setUp", "tearDown", "setUpClass", "tearDownClass", "asyncSetUp", "asyncTearDown")
PY_SETUP_MODULE = ("setUpModule", "tearDownModule")
PY_TESTCASE_ATTRIBUTES = frozenset(dir(unittest.TestCase)) - frozenset(
    ("setUp", "tearDown", "setUpClass", "tearDownClass", "maxDiff", "longMessage"))


class GateError(Exception):
    def __init__(self, code, detail):
        super().__init__(detail)
        self.code = code
        self.detail = detail


class Unparsable(Exception):
    pass


# ----------------------------------------------------------------------------
# Git access (contract 4.1): the only commands this script runs.

def run_git(*args):
    try:
        done = subprocess.run(("git",) + args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    except OSError as error:
        raise GateError("git-failed", "cannot run git: %s" % error.__class__.__name__)
    return done


def resolve(rev):
    if rev.startswith("-") or not rev:
        raise GateError("missing-base", "%r does not resolve to a commit" % rev)
    done = run_git("rev-parse", "--verify", "%s^{commit}" % rev)
    out = done.stdout.decode("ascii", "replace").strip()
    if done.returncode != 0 or not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", out):
        raise GateError("missing-base", "%r does not resolve to a commit" % rev)
    return out


def merge_base(first, second):
    done = run_git("merge-base", first, second)
    out = done.stdout.decode("ascii", "replace").strip()
    if done.returncode != 0 or not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", out):
        raise GateError("git-failed", "no merge base of %s and %s" % (first[:12], second[:12]))
    return out


def list_tree(commit):
    done = run_git("ls-tree", "-r", "-z", "--full-tree", commit)
    if done.returncode != 0:
        raise GateError("git-failed", "ls-tree of %s failed" % commit[:12])
    entries = {}
    for record in done.stdout.split(b"\0"):
        if not record:
            continue
        head, _, path = record.partition(b"\t")
        fields = head.split(b" ")
        if len(fields) != 3 or not path:
            raise GateError("git-failed", "unreadable ls-tree record")
        entries[path] = (fields[0].decode("ascii"), fields[1].decode("ascii"), fields[2].decode("ascii"))
    return entries


def read_blob(oid):
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", oid):
        raise GateError("git-failed", "bad object id")
    done = run_git("cat-file", "blob", oid)
    if done.returncode != 0:
        raise GateError("git-failed", "cat-file of %s failed" % oid[:12])
    return done.stdout


# ----------------------------------------------------------------------------
# Scope and the changed paths (contract 4.2).

def in_scope(path):
    parts = path.split(b"/")
    return len(parts) >= 3 and parts[0] == b"tests" and parts[1].startswith(b"Parchwell.Verifier")


def display(path):
    text = path.decode("utf-8", "surrogateescape")
    out = []
    for char in text:
        code = ord(char)
        if 0xDC80 <= code <= 0xDCFF:
            out.append("\\x%02x" % (code - 0xDC00))
        elif code < 0x20 or code == 0x7F or char == "\\":
            out.append("\\x%02x" % code)
        else:
            out.append(char)
    return "".join(out)


def supported_path(path):
    try:
        text = path.decode("utf-8")
    except UnicodeDecodeError:
        return False
    return not any(ord(char) < 0x20 or ord(char) == 0x7F or char == "\\" for char in text)


def changed_paths(scope_m, scope_h):
    """In-scope paths whose mode or object id differs between M and H, sorted by raw bytes."""
    changed = []
    for path in sorted(set(scope_m) | set(scope_h)):
        before, after = scope_m.get(path), scope_h.get(path)
        if (before and before[0], before and before[2]) != (after and after[0], after and after[2]):
            changed.append(path)
    return changed


# ----------------------------------------------------------------------------
# C# reading (contract 4.4).

STRING_PREFIX = re.compile(r'(\$*)(@?)(\$*)"')
IDENTIFIER = re.compile(r"@?[^\W\d]\w*")
NUMBER = re.compile(r"\d\w*(?:\.\d\w*)?")
OPERATOR = re.compile(r"=>|==|!=|<=|>=|&&|\|\||\?\?=?|\+\+|--|::|->|[-+*/%&|^]=|<<=|>>=|.", re.S)
DIRECTIVE = re.compile(r"#[ \t]*(\w*)")


def scan_char(text, start):
    index = start + 1
    size = len(text)
    while index < size:
        char = text[index]
        if char == "\\":
            index += 2
        elif char == "'":
            return index + 1
        elif char == "\n":
            break
        else:
            index += 1
    raise Unparsable("unterminated character literal")


def scan_hole(text, index, depth):
    size = len(text)
    while index < size:
        char = text[index]
        if char == "{":
            depth += 1
            index += 1
        elif char == "}":
            depth -= 1
            index += 1
            if depth == 0:
                return index
        elif char in "\"$@'":
            end = scan_literal(text, index)
            index = index + 1 if end is None else end
        elif text.startswith("//", index):
            newline = text.find("\n", index)
            index = size if newline < 0 else newline
        else:
            index += 1
    raise Unparsable("unterminated interpolation")


def scan_regular(text, index, dollars):
    size = len(text)
    while index < size:
        char = text[index]
        if char == "\\":
            index += 2
        elif char == '"':
            return index + 1
        elif char == "\n":
            break
        elif dollars and char == "{":
            if text.startswith("{{", index):
                index += 2
            else:
                index = scan_hole(text, index + 1, 1)
        else:
            index += 1
    raise Unparsable("unterminated string literal")


def scan_verbatim(text, index, dollars):
    size = len(text)
    while index < size:
        char = text[index]
        if char == '"':
            if text.startswith('""', index):
                index += 2
            else:
                return index + 1
        elif dollars and char == "{":
            if text.startswith("{{", index):
                index += 2
            else:
                index = scan_hole(text, index + 1, 1)
        else:
            index += 1
    raise Unparsable("unterminated verbatim string literal")


def scan_raw(text, start, quotes, dollars):
    size = len(text)
    index = start + quotes
    while index < size:
        char = text[index]
        if char == '"':
            run = 1
            while index + run < size and text[index + run] == '"':
                run += 1
            if run >= quotes:
                return index + run
            index += run
        elif dollars and char == "{":
            run = 1
            while index + run < size and text[index + run] == "{":
                run += 1
            if run >= dollars:
                index = scan_hole(text, index + run, dollars)
            else:
                index += run
        else:
            index += 1
    raise Unparsable("unterminated raw string literal")


def scan_literal(text, index):
    """Return the end of the string or character literal at index, or None when none starts there."""
    if text[index] == "'":
        return scan_char(text, index)
    found = STRING_PREFIX.match(text, index)
    if not found:
        return None
    dollars = len(found.group(1)) + len(found.group(3))
    verbatim = found.group(2) == "@"
    start = found.end() - 1
    quotes = 0
    while start + quotes < len(text) and text[start + quotes] == '"':
        quotes += 1
    if verbatim:
        return scan_verbatim(text, start + 1, dollars)
    if quotes >= 3:
        return scan_raw(text, start, quotes, dollars)
    if quotes == 2:
        return start + 2
    return scan_regular(text, start + 1, dollars)


def lex_csharp(text):
    if text.startswith("\ufeff"):
        text = text[1:]
    kinds, texts = [], []
    directives = Counter()
    size = len(text)
    index = 0
    line_start = True
    while index < size:
        char = text[index]
        if char == "\n":
            line_start = True
            index += 1
            continue
        if char.isspace():
            index += 1
            continue
        if char == "#" and line_start:
            newline = text.find("\n", index)
            end = size if newline < 0 else newline
            found = DIRECTIVE.match(text, index)
            directives[found.group(1) if found else ""] += 1
            index = end
            continue
        line_start = False
        if text.startswith("//", index):
            newline = text.find("\n", index)
            index = size if newline < 0 else newline
            continue
        if text.startswith("/*", index):
            end = text.find("*/", index + 2)
            if end < 0:
                raise Unparsable("unterminated comment")
            index = end + 2
            continue
        if char in "\"$@'":
            end = scan_literal(text, index)
            if end is not None:
                kinds.append("lit")
                texts.append(text[index:end])
                index = end
                continue
        found = IDENTIFIER.match(text, index)
        if found:
            kinds.append("id")
            texts.append(found.group())
            index = found.end()
            continue
        if char.isdigit():
            found = NUMBER.match(text, index)
            kinds.append("num")
            texts.append(found.group())
            index = found.end()
            continue
        found = OPERATOR.match(text, index)
        kinds.append("op")
        texts.append(found.group())
        index = found.end()
    return kinds, texts, directives


class CsFile:
    """What the gate reads from one C# file: members, type headers and per-file counts."""

    def __init__(self, data):
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            raise Unparsable("not valid UTF-8")
        self.kinds, self.texts, directives = lex_csharp(text)
        self.match = {}
        stack = []
        for index, (kind, token) in enumerate(zip(self.kinds, self.texts)):
            if kind != "op":
                continue
            if token in "([{":
                stack.append(index)
            elif token in ")]}":
                if not stack or "([{".index(self.texts[stack[-1]]) != ")]}".index(token):
                    raise Unparsable("unbalanced brackets")
                self.match[stack.pop()] = index
        if stack:
            raise Unparsable("unbalanced brackets")
        self.members = []
        self.types = []
        self.parse_body(0, len(self.texts), ())
        self.directive_count = sum(count for name, count in directives.items() if name not in CS_IGNORED_DIRECTIVES)
        self.assembly_count = sum(
            1 for index in range(len(self.texts) - 2)
            if self.texts[index] == "[" and self.kinds[index] == "op"
            and self.texts[index + 1] in ("assembly", "module") and self.texts[index + 2] == ":")
        self.skip_count = self.count_skips()
        self.shadow_count = self.count_shadows()

    def is_op(self, index, token):
        return self.kinds[index] == "op" and self.texts[index] == token

    def split_members(self, low, high):
        spans = []
        start = index = low
        while index < high:
            if self.kinds[index] == "op" and self.texts[index] in ("(", "["):
                index = self.match[index] + 1
                continue
            if self.is_op(index, "{"):
                close = self.match[index]
                following = self.texts[close + 1] if close + 1 < high and self.kinds[close + 1] == "op" else None
                if following in ("=", ";"):
                    index = close + 1
                    continue
                spans.append((start, close + 1))
                start = index = close + 1
                continue
            if self.is_op(index, ";"):
                spans.append((start, index + 1))
                start = index + 1
            index += 1
        if start < high:
            spans.append((start, high))
        return spans

    def parse_body(self, low, high, type_path):
        for start, end in self.split_members(low, high):
            self.parse_span(start, end, type_path)

    def parse_span(self, start, end, type_path):
        index = start
        sections = []
        while index < end and self.is_op(index, "["):
            close = self.match[index]
            sections.append((index + 1, close))
            index = close + 1
        if index >= end:
            return
        texts, kinds = self.texts, self.kinds
        if kinds[index] == "id" and texts[index] == "namespace":
            scan = index + 1
            while scan < end and not (kinds[scan] == "op" and texts[scan] in ("{", ";")):
                scan += 1
            if scan < end and texts[scan] == "{":
                self.parse_body(scan + 1, self.match[scan], type_path)
            return
        keyword = None
        scan = index
        while scan < end:
            if kinds[scan] == "op" and texts[scan] in ("(", "=", "=>", "{", ";", ":"):
                break
            if kinds[scan] == "id" and texts[scan] in CS_TYPE_KEYWORDS and not (scan > index and texts[scan - 1] == "."):
                keyword = scan
                break
            scan += 1
        if keyword is not None:
            name_at = keyword + 1
            if texts[keyword] == "record" and name_at < end and texts[name_at] in ("class", "struct"):
                name_at += 1
            if name_at < end and kinds[name_at] == "id":
                body = name_at + 1
                while body < end and not self.is_op(body, "{"):
                    body = self.match[body] + 1 if kinds[body] == "op" and texts[body] in ("(", "[") else body + 1
                if texts[keyword] == "enum":
                    return
                path = type_path + (texts[name_at],)
                self.types.append((path, " ".join(texts[index:body])))
                if body < end:
                    self.parse_body(body + 1, self.match[body], path)
                return
        self.members.append(self.build_member(index, end, sections, type_path))

    def member_name(self, start, end):
        texts, kinds = self.texts, self.kinds
        index = start
        stop = None
        while index < end:
            if kinds[index] == "op":
                token = texts[index]
                if token in ("(", "{", "=", "=>", ";"):
                    stop = index
                    break
                if token == "[":
                    index = self.match[index] + 1
                    continue
                if token == "<" and index > start and kinds[index - 1] == "id":
                    depth = 1
                    index += 1
                    while index < end and depth:
                        if kinds[index] == "op" and texts[index] in ("(", "[", "{"):
                            index = self.match[index]
                        elif kinds[index] == "op" and texts[index] == "<":
                            depth += 1
                        elif kinds[index] == "op" and texts[index] == ">":
                            depth -= 1
                        index += 1
                    continue
            index += 1
        if stop is None:
            stop = end
        back = stop - 1
        if back >= start and self.is_op(back, ">"):
            depth = 0
            while back >= start:
                if self.is_op(back, ">"):
                    depth += 1
                elif self.is_op(back, "<"):
                    depth -= 1
                    if depth == 0:
                        break
                back -= 1
            back -= 1
        while back >= start and self.kinds[back] != "id":
            back -= 1
        return texts[back] if back >= start else "?"

    def attribute_chains(self, low, high):
        texts, kinds = self.texts, self.kinds
        chains = []
        index = low
        if high - low >= 2 and kinds[low] == "id" and kinds[low + 1] == "op" and texts[low + 1] == ":":
            index = low + 2
        while index < high:
            chain = []
            while index < high and kinds[index] == "id":
                chain.append(texts[index])
                index += 1
                if index < high and kinds[index] == "op" and texts[index] == ".":
                    index += 1
                else:
                    break
            chains.append(chain)
            while index < high and not (kinds[index] == "op" and texts[index] == ","):
                index = self.match[index] + 1 if kinds[index] == "op" and texts[index] in ("(", "[", "{") else index + 1
            index += 1
        return chains

    def build_member(self, start, end, sections, type_path):
        texts, kinds = self.texts, self.kinds
        member = {
            "type_path": type_path,
            "name": self.member_name(start, end),
            "text": " ".join(texts[start:end]),
            "ids": frozenset(texts[i] for i in range(start, end) if kinds[i] == "id"),
            "fact_sections": [],
            "data_sections": [],
            "section_ids": set(),
            "assertions": [],
        }
        member["key"] = ".".join(type_path + (member["name"],))
        for low, high in sections:
            joined = " ".join(texts[low:high])
            member["section_ids"].update(texts[i] for i in range(low, high) if kinds[i] == "id")
            for chain in self.attribute_chains(low, high):
                if not chain:
                    continue
                last = chain[-1][:-9] if chain[-1].endswith("Attribute") and len(chain[-1]) > 9 else chain[-1]
                plain = len(chain) == 1 or (len(chain) == 2 and chain[0] == "Xunit")
                if plain and last in ("Fact", "Theory"):
                    member["fact_sections"].append(joined)
                if last in CS_DATA_ATTRIBUTES or last.endswith("Data"):
                    member["data_sections"].append(joined)
        for at in range(start, end):
            if kinds[at] != "id":
                continue
            word = texts[at]
            after = None
            if word == "Assert" and at + 2 < end and self.is_op(at + 1, ".") and kinds[at + 2] == "id":
                after = at + 3
            elif word.startswith("Assert") and len(word) > 6:
                after = at + 1
            if after is None:
                continue
            if after < end and self.is_op(after, "<"):
                depth = 0
                while after < end:
                    if self.is_op(after, "<"):
                        depth += 1
                    elif self.is_op(after, ">"):
                        depth -= 1
                        if depth == 0:
                            after += 1
                            break
                    after += 1
            if after < end and self.is_op(after, "("):
                member["assertions"].append(" ".join(texts[at:self.match[after] + 1]))
        member["is_test"] = bool(member["fact_sections"])
        return member

    def count_skips(self):
        texts, kinds = self.texts, self.kinds
        count = 0
        for index, token in enumerate(texts):
            following = texts[index + 1] if index + 1 < len(texts) else None
            if kinds[index] == "lit":
                if "$XunitDynamicSkip$" in token:
                    count += 1
            elif kinds[index] == "id":
                if token in CS_SKIP_ASSIGNED and following == "=":
                    count += 1
                elif token in CS_SKIP_CALLED and following == "(":
                    count += 1
                elif token == "SkipTestWithoutData" and following == "=":
                    count += 1
                elif token in ("DynamicSkipToken", "SkipException"):
                    count += 1
                elif (token == "Assert" and following == "." and index + 2 < len(texts)
                      and texts[index + 2] in ("Skip", "SkipUnless", "SkipWhen")):
                    count += 1
        return count

    def count_shadows(self):
        texts, kinds = self.texts, self.kinds
        count = 0
        for index, token in enumerate(texts):
            if kinds[index] != "id":
                continue
            following = texts[index + 1] if index + 1 < len(texts) else None
            if token in CS_TYPE_KEYWORDS and following == "Assert":
                count += 1
            elif token == "using" and following == "Assert" and index + 2 < len(texts) and texts[index + 2] == "=":
                count += 1
            elif token == "global" and following == "using":
                count += 1
            elif token == "namespace":
                scan = index + 1
                segments = []
                while scan < len(texts) and texts[scan] not in ("{", ";"):
                    if kinds[scan] == "id":
                        segments.append(texts[scan])
                    scan += 1
                if "Assert" in segments:
                    count += 1
        return count


# ----------------------------------------------------------------------------
# Python reading (contract 4.4).

def is_test_file(path):
    name = path.rsplit(b"/", 1)[-1]
    return name.startswith(b"test") and name.endswith(b".py")


def root_name(node):
    while isinstance(node, (ast.Attribute, ast.Subscript, ast.Starred)):
        node = node.value
    return node.id if isinstance(node, ast.Name) else None


def flatten_targets(targets):
    for target in targets:
        if isinstance(target, (ast.Tuple, ast.List)):
            yield from flatten_targets(target.elts)
        elif isinstance(target, ast.Starred):
            yield from flatten_targets([target.value])
        else:
            yield target


def statement_targets(node):
    if isinstance(node, ast.Assign):
        return list(flatten_targets(node.targets))
    if isinstance(node, (ast.AugAssign, ast.AnnAssign)):
        return list(flatten_targets([node.target]))
    if isinstance(node, ast.Delete):
        return list(flatten_targets(node.targets))
    return None


def names_bound(statements):
    """Names bound directly in a body, counted once per binding statement."""
    bound = Counter()
    for node in statements:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            bound[node.name] += 1
        elif isinstance(node, ast.Import):
            for alias in node.names:
                bound[(alias.asname or alias.name).split(".")[0]] += 1
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                bound[alias.asname or alias.name] += 1
        elif isinstance(node, (ast.For, ast.AsyncFor)):
            for target in flatten_targets([node.target]):
                if isinstance(target, ast.Name):
                    bound[target.id] += 1
        elif isinstance(node, (ast.With, ast.AsyncWith)):
            for item in node.items:
                if item.optional_vars is not None:
                    for target in flatten_targets([item.optional_vars]):
                        if isinstance(target, ast.Name):
                            bound[target.id] += 1
        else:
            targets = statement_targets(node)
            if targets and not isinstance(node, ast.Delete):
                for target in targets:
                    if isinstance(target, ast.Name):
                        bound[target.id] += 1
    return bound


def definition_names(node):
    """Names a def, class or assignment statement binds, for dependency lookups."""
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return [node.name]
    targets = statement_targets(node)
    if targets and not isinstance(node, ast.Delete):
        return [target.id for target in targets if isinstance(target, ast.Name)]
    return []


def sub_bodies(node):
    for field in ("body", "orelse", "finalbody"):
        value = getattr(node, field, None)
        if isinstance(value, list):
            yield value
    for handler in getattr(node, "handlers", []) or []:
        yield handler.body
    for case in getattr(node, "cases", []) or []:
        yield case.body


class PyFile:
    """What the gate reads from one Python file."""

    def __init__(self, data, path):
        try:
            self.tree = ast.parse(data)
        except (SyntaxError, ValueError, RecursionError, MemoryError):
            raise Unparsable("Python syntax error")
        self.is_test = is_test_file(path)
        self.classes = []
        self.functions = []
        self.walk_defs(self.tree.body, "", None, False)
        self.class_names = {node.name for node in ast.walk(self.tree) if isinstance(node, ast.ClassDef)}
        self.skip_count = self.count_skips()
        self.load_tests_count = sum(
            1 for node in self.tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == "load_tests")
        self.rooted_count = self.count_rooted()
        self.shadow_count = self.count_shadows()
        self.scope_bodies = {}
        self.body_index = {}
        self.index_scopes()

    def walk_defs(self, statements, prefix, owner, direct):
        for node in statements:
            if isinstance(node, ast.ClassDef):
                qualified = prefix + node.name
                self.classes.append((qualified, node))
                self.walk_defs(node.body, qualified + ".", qualified, True)
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                self.functions.append({
                    "key": prefix + node.name, "node": node, "owner": owner,
                    "is_test": bool(direct and owner and self.is_test and node.name.startswith("test")),
                })
            else:
                for body in sub_bodies(node):
                    self.walk_defs(body, prefix, owner, False)

    def count_skips(self):
        count = 0
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Name) and node.id in PY_SKIP_NAMES:
                count += 1
            elif isinstance(node, ast.Attribute) and node.attr in PY_SKIP_NAMES:
                count += 1
            elif isinstance(node, ast.alias) and node.name in PY_SKIP_NAMES:
                count += 1
            elif isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value in PY_SKIP_NAMES:
                count += 1
        return count

    def unittest_names(self):
        names = {"unittest"}
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name == "unittest" and alias.asname:
                        names.add(alias.asname)
            elif isinstance(node, ast.ImportFrom) and node.module in ("unittest", "unittest.case"):
                for alias in node.names:
                    names.add(alias.asname or alias.name)
        return names

    def count_shadows(self):
        count = 0
        unittest_names = self.unittest_names()
        for _, cls in self.classes:
            for node in cls.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    count += node.name in PY_TESTCASE_ATTRIBUTES
                else:
                    targets = statement_targets(node)
                    if targets and not isinstance(node, ast.Delete):
                        count += sum(1 for target in targets
                                     if isinstance(target, ast.Name) and target.id in PY_TESTCASE_ATTRIBUTES)
        for node in ast.walk(self.tree):
            targets = statement_targets(node)
            if targets:
                for target in targets:
                    if root_name(target) in unittest_names:
                        count += 1
                    elif isinstance(target, ast.Attribute) and (target.attr == "fail" or target.attr.startswith("assert")):
                        count += 1
            elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("setattr", "delattr"):
                first = node.args[0] if node.args else None
                second = node.args[1] if len(node.args) > 1 else None
                if first is not None and root_name(first) in unittest_names:
                    count += 1
                elif (isinstance(second, ast.Constant) and isinstance(second.value, str)
                      and (second.value == "fail" or second.value.startswith("assert"))):
                    count += 1
        return count

    def count_rooted(self):
        """Rebinding of a class of this file: assignments outside function bodies and setattr or delattr calls."""
        count = 0

        def outside(statements):
            nonlocal count
            for node in statements:
                targets = statement_targets(node)
                if targets:
                    count += sum(1 for target in targets if root_name(target) in self.class_names)
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue
                if isinstance(node, ast.ClassDef):
                    outside(node.body)
                else:
                    for body in sub_bodies(node):
                        outside(body)

        outside(self.tree.body)
        for node in ast.walk(self.tree):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                    and node.func.id in ("setattr", "delattr") and node.args
                    and root_name(node.args[0]) in self.class_names):
                count += 1
        return count

    def index_scopes(self):
        self.scope_bodies[""] = list(self.tree.body)
        for qualified, node in self.classes:
            self.scope_bodies.setdefault(qualified, []).extend(node.body)
        self.body_index = {}
        for scope, statements in self.scope_bodies.items():
            for node in statements:
                for name in definition_names(node):
                    self.body_index.setdefault((scope, name), []).append(node)

    def class_chain(self, qualified):
        chain = [qualified]
        pending = [qualified]
        module_classes = {name: node for name, node in self.classes if "." not in name}
        while pending:
            current = pending.pop()
            for name, node in self.classes:
                if name != current:
                    continue
                for base in node.bases:
                    if isinstance(base, ast.Name) and base.id in module_classes and base.id not in chain:
                        chain.append(base.id)
                        pending.append(base.id)
        return chain


def py_assertions(node):
    texts = []
    for child in ast.walk(node):
        if isinstance(child, ast.Assert):
            texts.append(ast.unparse(child))
        elif isinstance(child, ast.Call):
            func = child.func
            if isinstance(func, ast.Attribute) and (func.attr == "fail" or func.attr.startswith("assert")):
                texts.append(ast.unparse(child))
            elif isinstance(func, ast.Name) and func.id.startswith("assert"):
                texts.append(ast.unparse(child))
    return texts


def py_loaded_names(node, class_simple):
    names = set()
    for child in ast.walk(node):
        if isinstance(child, ast.Name) and isinstance(child.ctx, ast.Load):
            names.add(child.id)
        elif (isinstance(child, ast.Attribute) and isinstance(child.value, ast.Name)
              and child.value.id in ("self", "cls", class_simple)):
            names.add(child.attr)
    return names


def py_dependencies(info, owner, node):
    """Dependencies of a test method, as (scope, name) pairs (contract 4.4)."""
    chain = info.class_chain(owner)
    scopes = chain + [""]
    simple = owner.rsplit(".", 1)[-1]
    names = py_loaded_names(node, simple)
    found = set()
    for scope in chain:
        for setup in PY_SETUP_CLASS:
            if (scope, setup) in info.body_index:
                found.add((scope, setup))
    for setup in PY_SETUP_MODULE:
        if ("", setup) in info.body_index:
            found.add(("", setup))
    for pair in found:
        for statement in info.body_index[pair]:
            names |= py_loaded_names(statement, simple)
    changed = True
    while changed:
        changed = False
        for scope in scopes:
            for (indexed_scope, name), statements in info.body_index.items():
                if indexed_scope != scope or name not in names or (scope, name) in found:
                    continue
                if scope == owner and name == node.name:
                    continue
                found.add((scope, name))
                for statement in statements:
                    names |= py_loaded_names(statement, simple)
                changed = True
    found.discard((owner, node.name))
    return found


def py_binding_texts(info, pair):
    return Counter(ast.dump(statement) for statement in info.body_index.get(pair, []))


def has_call(nodes):
    return any(isinstance(child, ast.Call) for node in nodes if node is not None for child in ast.walk(node))


def def_header(node):
    return (ast.dump(ast.Tuple(elts=list(node.decorator_list), ctx=ast.Load())),
            ast.dump(ast.Tuple(elts=list(node.args.defaults) + [d for d in node.args.kw_defaults if d is not None],
                               ctx=ast.Load())))


def class_header(node):
    return ast.dump(ast.Tuple(
        elts=list(node.bases) + list(node.decorator_list) + [keyword.value for keyword in node.keywords],
        ctx=ast.Load())) + "|" + ",".join(keyword.arg or "**" for keyword in node.keywords)


def py_body_fails(before, after):
    """The allow-list of rule 8 for one body. before and after are statement lists."""
    old_bound = names_bound(before)
    new_bound = names_bound(after)
    old_texts = Counter(ast.dump(node) for node in before)
    new_texts = Counter(ast.dump(node) for node in after)
    for node in before:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        text = ast.dump(node)
        if old_texts[text] > new_texts[text]:
            return True
    old_defs = {}
    old_classes = {}
    for node in before:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            old_defs.setdefault(node.name, []).append(def_header(node))
        elif isinstance(node, ast.ClassDef):
            old_classes.setdefault(node.name, []).append(class_header(node))
    remaining = Counter(old_texts)
    for node in after:
        text = ast.dump(node)
        if remaining[text] > 0:
            remaining[text] -= 1
            continue
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.name not in old_bound and not has_call(list(node.decorator_list) + list(node.args.defaults)
                                                            + list(node.args.kw_defaults)):
                continue
            if new_bound[node.name] == 1 and node.name in old_defs and def_header(node) in old_defs[node.name]:
                continue
            return True
        if isinstance(node, ast.ClassDef):
            if (node.name not in old_bound
                    and all(isinstance(base, (ast.Name, ast.Attribute)) for base in node.bases)
                    and not has_call(node.decorator_list)):
                continue
            if new_bound[node.name] == 1 and node.name in old_classes and class_header(node) in old_classes[node.name]:
                continue
            return True
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            bound = names_bound([node])
            if all(name not in old_bound for name in bound):
                continue
            return True
        return True
    return False


# ----------------------------------------------------------------------------
# Rules.

class Findings:
    def __init__(self):
        self.items = set()

    def add(self, path, code, subject):
        self.items.add((path, code, subject))


def multiset_missing(before, after):
    return any(after[key] < count for key, count in before.items())


def check_cs_file(findings, shown, old, new, old_global, new_global):
    old_members = old.members if old else []
    new_members = new.members if new else []

    def group(members):
        keyed = {}
        for member in members:
            keyed.setdefault(member["key"], []).append(member)
        return keyed

    old_keyed, new_keyed = group(old_members), group(new_members)
    old_tests = {key: [m for m in members if m["is_test"]] for key, members in old_keyed.items()}
    old_tests = {key: members for key, members in old_tests.items() if members}
    new_tests = {key: [m for m in members if m["is_test"]] for key, members in new_keyed.items()}
    new_tests = {key: members for key, members in new_tests.items() if members}
    # Rule 1.
    for key, members in old_tests.items():
        if len(new_tests.get(key, [])) < len(members):
            findings.add(shown, "deleted-test-method", key)
    # Rule 2, rule 4, rule 5, rule 6.
    for key, members in old_tests.items():
        if key not in new_tests:
            continue
        olds, news = members, new_tests[key]
        if multiset_missing(Counter(s for m in olds for s in m["data_sections"]),
                            Counter(s for m in news for s in m["data_sections"])):
            findings.add(shown, "deleted-test-case", key)
        if Counter(m["text"] for m in olds) != Counter(m["text"] for m in news):
            findings.add(shown, "changed-test-body", key)
        if Counter(s for m in olds for s in m["fact_sections"]) != Counter(s for m in news for s in m["fact_sections"]):
            findings.add(shown, "changed-test-attribute", key)
        type_path = olds[0]["type_path"]
        if cs_dependency_changed(olds[0], type_path, old_global, new_global):
            findings.add(shown, "changed-test-dependency", key)
    # Rule 3.
    for key, members in old_keyed.items():
        old_asserts = Counter(a for m in members for a in m["assertions"])
        if not old_asserts:
            continue
        if key not in new_keyed and key in old_tests:
            continue
        new_asserts = Counter(a for m in new_keyed.get(key, []) for a in m["assertions"])
        if multiset_missing(old_asserts, new_asserts):
            findings.add(shown, "removed-assertion", key)
    # Rule 7.
    if (new.skip_count if new else 0) > (old.skip_count if old else 0):
        findings.add(shown, "added-skip", "-")
    # Rule 8.
    if old and new:
        tested = {".".join(m["type_path"]) for m in old_members if m["is_test"]}
        old_headers, new_headers = {}, {}
        for path, header in old.types:
            old_headers.setdefault(".".join(path), Counter())[header] += 1
        for path, header in new.types:
            new_headers.setdefault(".".join(path), Counter())[header] += 1
        for name in tested:
            if name in new_headers and name in old_headers and old_headers[name] != new_headers[name]:
                findings.add(shown, "changed-test-discovery", name)
    if (new.directive_count if new else 0) > (old.directive_count if old else 0):
        findings.add(shown, "changed-test-discovery", "-")
    if (new.assembly_count if new else 0) > (old.assembly_count if old else 0):
        findings.add(shown, "changed-test-discovery", "-")
    # Rule 9.
    if (new.shadow_count if new else 0) > (old.shadow_count if old else 0):
        findings.add(shown, "shadowed-assert", "-")


def cs_setup_keys(type_path):
    own = type_path[-1]
    return [".".join(type_path + (name,)) for name in (own, "InitializeAsync", "DisposeAsync", "Dispose")]


def cs_dependency_changed(test, type_path, old_global, new_global):
    """Rule 6 for one C# test method: dependencies at M, and setup members that exist only at H."""
    own_key = test["key"]
    pool = old_global.get(type_path, {})
    known = set(test["ids"]) | test["section_ids"]
    found = set(key for key in cs_setup_keys(type_path) if key in pool and key != own_key)
    for key in found:
        for member in pool[key]:
            known |= member["ids"]
    grew = True
    while grew:
        grew = False
        for key, members in pool.items():
            if key == own_key or key in found or members[0]["name"] not in known:
                continue
            found.add(key)
            for member in members:
                known |= member["ids"]
            grew = True
    new_pool = new_global.get(type_path, {})
    for key in found:
        before = Counter(m["text"] for m in pool.get(key, []))
        after = Counter(m["text"] for m in new_pool.get(key, []))
        if before != after:
            return True
    return any(key in new_pool and key not in pool for key in cs_setup_keys(type_path) if key != own_key)


def check_py_file(findings, shown, old, new, test_file):
    old_functions = old.functions if old else []
    new_functions = new.functions if new else []
    old_tests = Counter(f["key"] for f in old_functions if f["is_test"])
    new_tests = Counter(f["key"] for f in new_functions if f["is_test"])
    # Rule 1.
    for key, count in old_tests.items():
        if new_tests[key] < count:
            findings.add(shown, "deleted-test-method", key)
    old_texts, new_texts = {}, {}
    for function in old_functions:
        old_texts.setdefault(function["key"], []).append(function)
    for function in new_functions:
        new_texts.setdefault(function["key"], []).append(function)
    # Rules 4 and 6.
    for key in old_tests:
        if key not in new_tests:
            continue
        olds = [f for f in old_texts[key] if f["is_test"]]
        news = [f for f in new_texts[key] if f["is_test"]]
        if Counter(ast.dump(f["node"]) for f in olds) != Counter(ast.dump(f["node"]) for f in news):
            findings.add(shown, "changed-test-body", key)
        if py_dependency_changed(old, new, olds[0], news[0]):
            findings.add(shown, "changed-test-dependency", key)
    # Rule 3, in test files only.
    if test_file:
        for key, functions in old_texts.items():
            old_asserts = Counter(a for f in functions for a in py_assertions(f["node"]))
            if not old_asserts:
                continue
            if key not in new_texts and key in old_tests:
                continue
            new_asserts = Counter(a for f in new_texts.get(key, []) for a in py_assertions(f["node"]))
            if multiset_missing(old_asserts, new_asserts):
                findings.add(shown, "removed-assertion", key)
    # Rule 7.
    if (new.skip_count if new else 0) > (old.skip_count if old else 0):
        findings.add(shown, "added-skip", "-")
    # Rule 8.
    if new is not None:
        for subject in py_discovery(old, new, test_file):
            findings.add(shown, "changed-test-discovery", subject)
    # Rule 9.
    if (new.shadow_count if new else 0) > (old.shadow_count if old else 0):
        findings.add(shown, "shadowed-assert", "-")


def py_dependency_changed(old, new, old_test, new_test):
    owner = old_test["owner"]
    for pair in py_dependencies(old, owner, old_test["node"]):
        if py_binding_texts(old, pair) != py_binding_texts(new, pair):
            return True
    for scope in new.class_chain(new_test["owner"]):
        for setup in PY_SETUP_CLASS:
            if (scope, setup) in new.body_index and (scope, setup) not in old.body_index:
                return True
    for setup in PY_SETUP_MODULE:
        if ("", setup) in new.body_index and ("", setup) not in old.body_index:
            return True
    return False


def py_discovery(old, new, test_file):
    subjects = set()
    if old is not None:
        tested = {f["owner"] for f in old.functions if f["is_test"]}
        old_headers = {}
        for name, node in old.classes:
            old_headers.setdefault(name, set()).add(class_header(node))
        for name, node in new.classes:
            if name in tested and name in old_headers and class_header(node) not in old_headers[name]:
                subjects.add(name)
    # A class body that binds a name more than once, and more often than before.
    old_counts = {}
    if old is not None:
        for name, node in old.classes:
            old_counts.setdefault(name, Counter()).update(names_bound(node.body))
    for name, node in new.classes:
        for bound, count in names_bound(node.body).items():
            if count > 1 and count > old_counts.get(name, Counter())[bound]:
                subjects.add(name)
    if new.load_tests_count > (old.load_tests_count if old else 0):
        subjects.add("-")
    if new.rooted_count > (old.rooted_count if old else 0):
        subjects.add("-")
    if test_file:
        old_bodies = old.scope_bodies if old else {}
        for scope, _ in [("", None)] + [(name, None) for name, _node in new.classes]:
            new_body_lists = [new.scope_bodies[""]] if scope == "" else [
                node.body for name, node in new.classes if name == scope]
            before = old_bodies.get(scope, [])
            for after in new_body_lists:
                if py_body_fails(before, after):
                    subjects.add("-" if scope == "" else scope)
    return subjects


# ----------------------------------------------------------------------------
# The run.

def parse_arguments(argv):
    base = head = None
    index = 0
    while index < len(argv):
        argument = argv[index]
        for name in ("--base", "--head"):
            if argument == name:
                if index + 1 >= len(argv):
                    raise GateError("usage", "%s needs a value" % name)
                value = argv[index + 1]
                index += 1
            elif argument.startswith(name + "="):
                value = argument[len(name) + 1:]
            else:
                continue
            if name == "--base":
                base = value
            else:
                head = value
            break
        else:
            raise GateError("usage", "unexpected argument %r" % argument)
        index += 1
    return base, head


def analyse(commit_old, commit_new, tree_old, tree_new, scope_old, scope_new, changed):
    findings = Findings()
    cache = {}

    def load(path, entry, kind):
        if entry is None or entry[1] != "blob" or entry[0] not in OK_MODES or not supported_path(path):
            return None
        key = (entry[2], kind, is_test_file(path))
        if key not in cache:
            data = read_blob(entry[2])
            try:
                cache[key] = CsFile(data) if kind == "cs" else PyFile(data, path)
            except Unparsable:
                cache[key] = "unparsable"
            except Exception:
                cache[key] = "unparsable"
        return cache[key]

    def kind_of(path):
        if path.endswith(b".cs"):
            return "cs"
        if path.endswith(b".py"):
            return "py"
        return None

    # Rules 11 and 12.
    for path, after in scope_new.items():
        if after[0] not in OK_MODES or after[1] != "blob" or not supported_path(path):
            findings.add(display(path), "unsupported-entry", "-")
    for path in changed:
        shown = display(path)
        name = path.rsplit(b"/", 1)[-1]
        allowed = (path.endswith(b".cs") or path.endswith(b".py") or path.endswith(b".csproj")
                   or name == b"packages.lock.json"
                   or path == b"tests/Parchwell.Verifier.Tests/stryker-config.json"
                   or path.startswith(b"tests/Parchwell.Verifier.Tests/Mutation/"))
        if not allowed:
            findings.add(shown, "unchecked-file", "-")

    # Parse every C# file (type-wide dependencies cross files) and the changed Python files.
    cs_old, cs_new = {}, {}
    for path, entry in scope_old.items():
        if path.endswith(b".cs"):
            cs_old[path] = load(path, entry, "cs")
    for path, entry in scope_new.items():
        if path.endswith(b".cs"):
            cs_new[path] = load(path, entry, "cs")

    def global_map(files):
        pool = {}
        for info in files.values():
            if isinstance(info, CsFile):
                for member in info.members:
                    pool.setdefault(member["type_path"], {}).setdefault(member["key"], []).append(member)
        return pool

    pool_old, pool_new = global_map(cs_old), global_map(cs_new)
    changed_types = set()
    for path in changed:
        for files in (cs_old, cs_new):
            info = files.get(path)
            if isinstance(info, CsFile):
                changed_types.update(".".join(t) for t, _ in info.types)
    for path in sorted(set(cs_old) | set(cs_new)):
        old, new = cs_old.get(path), cs_new.get(path)
        shown = display(path)
        relevant = path in changed
        if not relevant:
            declared = {".".join(t) for t, _ in getattr(new, "types", [])}
            relevant = bool(declared & changed_types)
        if not relevant:
            continue
        if old == "unparsable" or new == "unparsable":
            findings.add(shown, "unparsable-file", "-")
            continue
        if old is None and new is None:
            continue
        check_cs_file(findings, shown, old, new, pool_old, pool_new)

    for path in changed:
        if kind_of(path) != "py":
            continue
        shown = display(path)
        old = load(path, scope_old.get(path), "py")
        new = load(path, scope_new.get(path), "py")
        if old == "unparsable" or new == "unparsable":
            findings.add(shown, "unparsable-file", "-")
            continue
        if old is None and new is None:
            continue
        check_py_file(findings, shown, old, new, is_test_file(path))
    return findings


def run(argv):
    base_argument, head_argument = parse_arguments(argv)
    head = resolve(head_argument or "HEAD")
    if base_argument is None:
        origin = resolve(ORIGIN_MAIN)
        base = merge_base(head, origin)
    else:
        base = resolve(base_argument)
    old_commit = merge_base(base, head)
    tree_old = list_tree(old_commit)
    tree_new = list_tree(head)
    scope_old = {path: value for path, value in tree_old.items() if in_scope(path)}
    scope_new = {path: value for path, value in tree_new.items() if in_scope(path)}
    changed = changed_paths(scope_old, scope_new)
    findings = analyse(old_commit, head, tree_old, tree_new, scope_old, scope_new, changed)
    lines = sorted(findings.items)
    for path, code, subject in lines:
        print("%s: %s: %s: %s" % (PREFIX, code, path, subject))
    for line in pointer_lines(code for _, code, _ in lines):
        print(line)
    print("%s: %d findings" % (PREFIX, len(lines)))
    return 1 if lines else 0


def pointer_lines(codes):
    """Two lines per distinct code, in order of first appearance; none for an unknown code."""
    lines = []
    for code in dict.fromkeys(codes):
        if code not in RULE_POINTERS:
            continue
        path, heading, qualifier, fix = RULE_POINTERS[code]
        lines.append('%s: rule %s: %s "%s"%s' % (PREFIX, code, path, heading, " " + qualifier if qualifier else ""))
        lines.append("%s: fix %s: %s" % (PREFIX, code, fix))
    return lines


def main(argv):
    warnings.simplefilter("ignore")
    try:
        return run(argv)
    except GateError as error:
        print("%s: error: %s: %s" % (PREFIX, error.code, error.detail), file=sys.stderr)
        for line in pointer_lines([error.code]):
            print(line, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
