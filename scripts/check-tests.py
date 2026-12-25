#!/usr/bin/env python3
"""Stop a clearly weakened test outside the verifier before merge (gate G5, issue 841).

The gate compares every folder under tests/, except the verifier's, at the pull
request head with the merge base. G2 (scripts/check-verifier-tests.py) judges the
verifier's folders and flags any edit to an existing test. This gate flags only
clear weakening, so ordinary test work can pass.

It loads check-verifier-tests.py from its own folder and reuses its git access,
its C# and Python readers and its per-file rules, without editing that file. It
loads build-file-gate.py too, to leave to G4 exactly the files that G4 judges. It
reads both commits through git only. It never reads the working tree and never
imports, compiles or executes a file it judges. What it does not catch is listed
in docs/agents/factory-merge-autonomy.md "Merge autonomy".

Exit status: 0 no finding, 1 findings, 2 error.
"""

import importlib.util
import sys
import warnings
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

PREFIX = "check-tests"


def load_gate(name):
    # "python3 -I" leaves this script's folder off the import path, and the
    # file name has hyphens, so an import statement cannot find it.
    path = Path(__file__).resolve().with_name(name + ".py")
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


V = load_gate("check-verifier-tests")
G4 = load_gate("build-file-gate")

# Where each failure code's rule lives, and what fixes it.
_G5 = ("docs/agents/factory-merge-autonomy.md", "Merge autonomy", "G5")
_HANDOFF = "or hand off to Hari for approval of the head commit"
_REUSED = ("deleted-test-method", "deleted-test-case", "removed-assertion", "added-skip",
           "changed-test-discovery", "shadowed-assert", "unsupported-entry", "unparsable-file", "git-failed",
           "missing-base")
RULE_POINTERS = {code: _G5 + (V.RULE_POINTERS[code][3],) for code in _REUSED}
RULE_POINTERS.update({
    "changed-test-data": _G5 + ("restore the shared test data file and add new data as a new file, " + _HANDOFF,),
    "changed-terraform-test": _G5 + ("restore the Terraform test file and add new checks as a new file, "
                                     + _HANDOFF,),
    "unchecked-file": _G5 + ("restore a changed or deleted file, move an added one out of tests/, " + _HANDOFF,),
    "usage": _G5 + ("run as check-tests.py [--base REV] [--head REV]",),
    "internal-error": _G5 + ("report the gate's failure on the pull request, " + _HANDOFF,),
})


# ----------------------------------------------------------------------------
# Path classes. They are decided by path alone, so a new test project is covered
# with no list to update.

VERIFIER, SHARED_DATA, TERRAFORM, PROJECT, LOOSE = "verifier", "shared-data", "terraform", "project", "loose"
SHARED_DATA_FOLDERS = (b"fixtures", b"verification-fixtures")


def path_class(path):
    """The class of one tree path (bytes), or None for a path outside tests/."""
    parts = path.split(b"/")
    if parts[0] != b"tests":
        return None
    if len(parts) < 3:
        return LOOSE
    if parts[1].startswith(b"Parchwell.Verifier"):
        return VERIFIER
    if parts[1] in SHARED_DATA_FOLDERS:
        return SHARED_DATA
    if parts[1] == b"terraform":
        return TERRAFORM
    return PROJECT


# ----------------------------------------------------------------------------
# Reading C#. The verifier gate's reader is used as it is. This subclass keeps
# where each member's tokens are, so attributes can be read too, names a member
# that returns a tuple correctly, and finds the local functions inside a member.

# The reused findings that flag any edit. This gate flags clear weakening only.
DROPPED = ("changed-test-body", "changed-test-attribute", "changed-test-dependency")
RETURNS_NOTHING = ("void", "Task", "ValueTask")
# The return types whose caller can wait for the value, with or without <...>.
TASKS = ("Task", "ValueTask")
MODIFIERS = ("public", "private", "protected", "internal", "static", "readonly", "sealed", "override", "virtual",
             "abstract", "async", "new", "unsafe", "extern", "volatile", "required", "partial", "const", "ref")
# Words that can stand before "name (... ) {" or "=>" without being a return type,
# as in "new Box(1) {" and "is Point(1) {", so no local function is declared there.
NOT_A_RETURN_TYPE = ("new", "case", "is", "not", "and", "or", "when")
# Words that can follow ")" or "?" and be followed by "(... ) {" without naming a
# function, as in "if (a) if (b) {" and "a ? static () =>".
NOT_A_FUNCTION_NAME = ("if", "for", "foreach", "while", "switch", "using", "lock", "fixed", "when", "async",
                       "static", "delegate")


class CsFile(V.CsFile):
    def build_member(self, start, end, sections, type_path):
        member = super().build_member(start, end, sections, type_path)
        member["span"] = (start, end)
        member["sections"] = sections
        return member

    def member_name(self, start, end):
        # The reader takes the name from before the first "(", which for a tuple
        # return type is a modifier. Read from after the tuple type instead.
        index = start
        while index < end and self.texts[index] not in ("{", "=", "=>", ";"):
            if self.texts[index] == "(":
                if index == start or self.texts[index - 1] in MODIFIERS:
                    return super().member_name(self.match[index] + 1, end)
                break
            index = self.match[index] + 1 if self.texts[index] == "[" else index + 1
        return super().member_name(start, end)

    def full_range(self, member):
        """Token indexes of a member's attributes and body."""
        for low, high in member["sections"]:
            yield from range(low - 1, high + 1)
        yield from range(*member["span"])

    def full_text(self, member):
        return " ".join(self.texts[index] for index in self.full_range(member))

    def skips(self, member):
        indexes = list(self.full_range(member))
        view = SimpleNamespace(texts=[self.texts[i] for i in indexes], kinds=[self.kinds[i] for i in indexes])
        return V.CsFile.count_skips(view)

    def skip_generic(self, index, end):
        """The index after the type argument list that opens at index, or None when "<" is something else."""
        depth = 0
        while index < end:
            token = self.texts[index]
            if token == "<":
                depth += 1
            elif token == ">":
                depth -= 1
                if depth == 0:
                    return index + 1
            elif token in ("(", "["):
                index = self.match[index]
            elif self.kinds[index] != "id" and token not in (".", ",", "?", "::"):
                return None
            index += 1
        return None

    def declaration(self, member):
        """The index of the member's own name in its declaration, or None."""
        index, end = member["span"]
        found = None
        while index < end:
            token = self.texts[index]
            if self.kinds[index] == "op":
                if token in ("{", "=", "=>", ";"):
                    break
                if token in ("(", "["):
                    index = self.match[index] + 1
                    continue
            elif token == member["name"]:
                found = index
            index += 1
        return found

    def parameters_at(self, index, end):
        """The index of the "(" after the name at index and any type arguments, or None."""
        after = index + 1
        if after < end and self.is_op(after, "<"):
            after = self.skip_generic(after, end)
        if after is None or after >= end or not self.is_op(after, "("):
            return None
        return after

    def call_at(self, index, end):
        """The text of the call that starts at the name at index, or None when it is not a call."""
        opened = self.parameters_at(index, end)
        return None if opened is None else " ".join(self.texts[index:self.match[opened] + 1])

    def local_functions(self, member):
        """(name index, body start, body end) of each local function declared inside a member."""
        texts, kinds = self.texts, self.kinds
        start, end = member["span"]
        declared = self.declaration(member)
        for index in range(start + 1, end):
            name, before = texts[index], texts[index - 1]
            # The identifier check keeps out the "(" of "Where((a, i) => i > 0)".
            if kinds[index] != "id" or index == declared or name in NOT_A_FUNCTION_NAME:
                continue
            # A declaration has its return type before the name.
            if not (before in (">", "]", "?", ")")
                    or (kinds[index - 1] == "id" and before not in NOT_A_RETURN_TYPE)):
                continue
            opened = self.parameters_at(index, end)
            if opened is None:
                continue
            # Every scan stops at the member's end, so no text can run past the file.
            body = self.match[opened] + 1
            # A type constraint, "where T : ...". A query's "where" has no ":" there.
            if body + 2 < end and texts[body] == "where" and texts[body + 2] == ":":
                while body < end and texts[body] not in ("{", "=>"):
                    body += 1
            if body >= end or texts[body] not in ("{", "=>"):
                continue
            if texts[body] == "{":
                close = self.match[body]
            else:
                close = body
                while close < end and texts[close] != ";":
                    close = self.match[close] + 1 if texts[close] == "{" else close + 1
            yield index, body, close

    def local_helpers(self, member, helpers, types):
        """{name: returns nothing} for the local functions of a member that hold assertions.

        A local function holds one directly, or through a checking helper or
        another local function of the same member.
        """
        texts = self.texts
        start = member["span"][0]
        functions = list(self.local_functions(member))
        found = set()

        def checks_something(index):
            name = texts[index]
            return ((name.startswith("Assert") and len(name) > 6)
                    or texts[index - 2:index] == ["Assert", "."]
                    or (name in helpers and self.names_a_helper(index, start, types))
                    or (name in found and texts[index - 1] != "."))

        grew = True
        while grew:
            grew = False
            for declared, low, high in functions:
                if texts[declared] not in found and any(
                        low < index < high and checks_something(index) for index, _ in self.calls(member)):
                    found.add(texts[declared])
                    grew = True
        return {name: any(self.returns_nothing_at(index, start)
                          for index, _, _ in functions if texts[index] == name)
                for name in found}

    def calls(self, member):
        """(name index, call text) for each call in a member.

        The declarations of the member and of its local functions are left out.
        """
        declarations = {self.declaration(member)} | {index for index, _, _ in self.local_functions(member)}
        start, end = member["span"]
        for index in range(start, end):
            if self.kinds[index] == "id" and index not in declarations:
                text = self.call_at(index, end)
                if text is not None:
                    yield index, text

    def opener(self, index):
        """The index of the bracket that the closing bracket at index closes, or None."""
        closing = self.texts[index]
        opening = {")": "(", "]": "[", ">": "<"}[closing]
        depth = 0
        while index >= 0:
            if self.texts[index] == closing:
                depth += 1
            elif self.texts[index] == opening:
                depth -= 1
                if depth == 0:
                    return index
            index -= 1
        return None

    def names_a_helper(self, index, start, types):
        """Whether the call at index can make its member a checking helper.

        A call is matched by name, so a call on an object, such as list.Add(x),
        could be any method of that name. Only an unqualified call, or one on
        this, base or a type of the same test project, counts here. A "new"
        expression does not count.
        """
        first = index
        while first - 2 >= start and self.texts[first - 1] == "." and self.kinds[first - 2] == "id":
            first -= 2
        if first > start and self.texts[first - 1] == "new":
            return False
        if index - 2 < start or self.texts[index - 1] != ".":
            return True
        receiver = index - 2
        if self.texts[receiver] == ">":
            opened = self.opener(receiver)
            receiver = opened - 1 if opened else receiver
        return self.texts[receiver] in ("this", "base") or self.texts[receiver] in types

    def before_call(self, index, start):
        """The index of the token before the call at index and its receiver chain, or None."""
        texts = self.texts
        at = index - 1
        if at >= start and texts[at] == "new":
            at -= 1
        while at >= start and texts[at] in (".", "::"):
            at -= 1
            while at >= start and texts[at] in ("?", "!"):
                at -= 1
            while at >= start and texts[at] in (")", "]", ">"):
                opened = self.opener(at)
                if opened is None:
                    return None
                at = opened - 1
            # A keyword before "(x).Name()" is not the name of a method that was called.
            if at >= start and self.kinds[at] == "id" and texts[at] not in ("await", "return", "throw"):
                at -= 1
            if at >= start and texts[at] == "new":
                at -= 1
        return at if at >= start else None

    def own_arrow(self, declared, end):
        """The index of the "=>" of the expression body of the declaration at declared, or None."""
        at = declared + 1
        while at < end:
            token = self.texts[at]
            if token in ("(", "["):
                at = self.match[at] + 1
                continue
            if token == "=>":
                return at
            if token in ("{", "=", ";"):
                break
            at += 1
        return None

    def lambda_blocks(self, member, own_arrows):
        """The index of each "{" that opens the block of a lambda or anonymous method in a member."""
        texts = self.texts
        start, end = member["span"]
        for index in range(start + 1, end):
            if texts[index] != "{":
                continue
            before = texts[index - 1]
            if ((before == "=>" and index - 1 not in own_arrows) or before == "delegate"
                    or (before == ")" and texts[self.opener(index - 1) - 1] == "delegate")):
                yield index

    def waited_for(self, index, member, functions):
        """Whether the call at index is waited for, where it stands.

        It is when "await" stands before it. It also is when its task is what a
        member or local function hands back: "return" stands before it, or it is
        that declaration's own expression body, not a lambda's. The innermost
        function that holds the call decides. A "return" in the block of a lambda
        or anonymous method is that block's own, so it does not count.
        """
        start, end = member["span"]
        at = self.before_call(index, start)
        if at is None:
            return False
        if self.texts[at] == "await":
            return True
        declared = self.declaration(member)
        arrow = None if declared is None else self.own_arrow(declared, end)
        # The innermost local function or lambda block that holds the call, else
        # the member. A local function's body starts at its "=>" or at its "{".
        own = {arrow} | {low for _, low, _ in functions}
        holding = [(low, name) for name, low, high in functions if low < index < high]
        holding += [(opened, None) for opened in self.lambda_blocks(member, own)
                    if opened < index < self.match[opened]]
        if holding:
            arrow, declared = max(holding)
        if declared is None:  # a lambda's block, or a member with no name
            return False
        handed_back = self.texts[at] == "return" or (at == arrow and self.texts[at] == "=>")
        return handed_back and self.returns_task(declared, start)

    def own_assertions(self, member):
        """The reader's assertions, without those it reads from the declarations of Assert... methods."""
        assertions = Counter(member["assertions"])
        declared = self.declaration(member)
        if declared is not None and member["name"].startswith("Assert"):
            assertions -= Counter([self.call_at(declared, member["span"][1])])
        for index, _, _ in self.local_functions(member):
            assertions -= Counter([self.call_at(index, member["span"][1])])
        return assertions

    def returns_nothing(self, member):
        declared = self.declaration(member)
        after = declared + 1 if declared is not None else None
        # A field or property that holds a delegate has no return type here; its
        # call text is compared in full, the side that asks Hari.
        start, end = member["span"]
        if after is None or after >= end or not (self.is_op(after, "(") or self.is_op(after, "<")):
            return True
        return self.returns_nothing_at(declared, start)

    def return_type_end(self, declared, start):
        """The index of the last token of the return type before the name at declared, or None."""
        at = declared - 1
        # An explicit interface implementation has the interface before the name.
        while at >= start and self.texts[at] in (".", "::"):
            at -= 1
            if at >= start and self.texts[at] == ">":  # IC<int>.Check
                at = (self.opener(at) or 0) - 1
            at -= 1
        return at if at >= start else None

    def returns_nothing_at(self, declared, start):
        """Whether the function whose name is at declared returns void, Task or ValueTask."""
        at = self.return_type_end(declared, start)
        return at is not None and self.texts[at] in RETURNS_NOTHING

    def returns_task(self, declared, start):
        """Whether the value that the function at declared returns is a task its caller waits for.

        It is not for an "async" function: there, what "return" or "=>" holds is
        the task's result, or a statement that nothing waits for.
        """
        at = self.return_type_end(declared, start)
        if at is not None and self.texts[at] == ">":
            at = (self.opener(at) or 0) - 1
        if at is None or at < start or self.texts[at] not in TASKS:
            return False
        # The modifiers reach back to the end of what stands before.
        while at >= start and self.texts[at] not in (";", "{", "}"):
            if self.texts[at] == "async":
                return False
            at -= 1
        return True

    def assert_names(self):
        """How many times Assert stands alone, as the name of a member, parameter or local would."""
        # Padded, so the first and last tokens have neighbours to compare.
        padded = ["", ""] + self.texts + [""]
        return sum(1 for two_before, before, token, after in zip(padded, padded[1:], padded[2:], padded[3:])
                   if token.lstrip("@") == "Assert" and after != "." and before != "."
                   and two_before not in ("nameof", "typeof"))


def project_types(files):
    return {name for info in files for path, _ in info.types for name in path}


def checking_helpers(files):
    """{name: returns nothing} for the helpers of one test project that hold assertions, at the merge base.

    A helper is a member that is not a test and that holds an assertion or calls
    another helper in a way that names_a_helper accepts. Once a name is in the
    set, every call of that name counts. Members with one name count as one.
    """
    members = [(info, member) for info in files for member in info.members]
    types = project_types(files)
    helpers = set()
    grew = True
    while grew:
        grew = False
        for info, member in members:
            name = member["name"]
            if member["is_test"] or name in helpers:
                continue
            if info.own_assertions(member) or any(
                    info.texts[index] in helpers and info.names_a_helper(index, member["span"][0], types)
                    for index, _ in info.calls(member)):
                helpers.add(name)
                grew = True
    return {name: any(info.returns_nothing(member) for info, member in members if member["name"] == name)
            for name in helpers}


def local_helpers_of(info, members, helpers, types):
    """The checking local functions of the members that share one key; one name counts as one."""
    found = {}
    for member in members:
        for name, nothing in info.local_helpers(member, helpers, types).items():
            found[name] = nothing or found.get(name, False)
    return found


def checks(info, members, helpers, local):
    """What one member key asserts: its assertions, and its calls to checking helpers.

    local holds the checking local functions of this key, which only an
    unqualified call, or one the reader takes for an assertion, can mean.

    Each one that is waited for (awaited, or returned as a task) is counted a
    second time as "await ...", so that losing the wait is a removal and gaining
    one is not.
    """
    found = Counter()
    for member in members:
        for text, count in info.own_assertions(member).items():
            head = text.split(" ", 1)[0]
            if head not in helpers and head not in local:
                found[text] += count
        start = member["span"][0]
        functions = list(info.local_functions(member))
        for index, text in info.calls(member):
            name = info.texts[index]
            items = []
            if name in helpers or (name in local and (info.texts[index - 1] != "." or name.startswith("Assert"))):
                items.append(text if helpers.get(name) or local.get(name) else name)
                found[items[0]] += 1
            if index - 2 >= start and info.texts[index - 1] == "." and info.texts[index - 2] == "Assert":
                items.append("Assert . " + text)
            elif not items and name.startswith("Assert") and len(name) > 6:
                items.append(text)
            if items and info.waited_for(index, member, functions):
                found.update("await " + item for item in items)
    return found


def by_key(members):
    keyed = {}
    for member in members:
        keyed.setdefault(member["key"], []).append(member)
    return keyed


# ----------------------------------------------------------------------------
# Case sources: the members and classes that supply a theory's cases.

def type_name(info, index, end):
    """The own name of the type written from index: the last identifier of its qualified name, outside any <...>."""
    name = None
    while index < end:
        if info.texts[index] == "<":
            index = info.skip_generic(index, end) or end
            continue
        if info.kinds[index] == "id":
            name = info.texts[index]
        elif info.texts[index] not in (".", "::"):
            break
        index += 1
    return name


def case_source_names(files):
    """(member names, class names) that MemberData and ClassData attributes name."""
    members, classes = set(), set()
    for info in files:
        texts, kinds = info.texts, info.kinds
        for member in info.members:
            for low, high in member["sections"]:
                for index in range(low, high):
                    attribute = texts[index][:-9] if texts[index].endswith("Attribute") else texts[index]
                    if kinds[index] != "id" or attribute not in ("MemberData", "ClassData"):
                        continue
                    after = index + 1
                    written = None  # (from, to) of the type a ClassData names
                    if after < high and texts[after] == "<":
                        end = info.skip_generic(after, high) or after
                        written = (after + 1, end - 1)
                        after = end
                    argument = []
                    if after < high and texts[after] == "(":
                        for i in range(after + 1, info.match[after]):
                            if texts[i] == ",":
                                break
                            argument.append(i)
                    if [texts[i] for i in argument[:2]] == ["memberName", ":"]:
                        argument = argument[2:]
                    ids = [texts[i] for i in argument if kinds[i] == "id"]
                    if attribute == "ClassData":
                        if written is None:
                            at = next((i for i in argument if texts[i] == "typeof"), None)
                            if at is not None and texts[at + 1:at + 2] == ["("]:
                                written = (at + 2, info.match[at + 1])
                        if written:
                            classes.add(type_name(info, *written))
                        else:
                            classes.update(ids[-1:])
                    elif len(argument) == 1 and kinds[argument[0]] == "lit":
                        members.add(texts[argument[0]].strip('@$"'))
                    else:
                        members.update(ids[-1:])
    return members, classes


def split_list(info, member):
    """(text around the list, its entries) for a member that lists its cases, else None.

    A list is a member whose whole value is a collection expression or a "new"
    expression with a collection initialiser.
    """
    texts = info.texts
    start, end = member["span"]
    index = start
    while index < end and texts[index] not in ("=", "=>"):
        index = info.match[index] + 1 if texts[index] in ("(", "[", "{") else index + 1
    index += 1
    if index >= end:
        return None
    if texts[index] == "new":
        index += 1
        while index < end and texts[index] != "{":
            if texts[index] in ("(", "["):
                index = info.match[index] + 1
            elif texts[index] == "<":
                index = info.skip_generic(index, end) or end
            elif info.kinds[index] == "id" or texts[index] in (".", "?"):
                index += 1
            else:
                return None
    if index >= end or texts[index] not in ("[", "{"):
        return None
    close = info.match[index]
    if texts[close + 1:end] not in ([], [";"]):
        return None
    entries = Counter()
    first = at = index + 1
    while at <= close:
        if at == close or texts[at] == ",":
            if at > first:
                entries[" ".join(texts[first:at])] += 1
            first = at = at + 1
            continue
        if texts[at] in ("(", "[", "{"):
            at = info.match[at]
        elif texts[at] == "<":
            at = (info.skip_generic(at, close) or at + 1) - 1
        at += 1
    return " ".join(texts[start:index + 1] + texts[close:end]), entries


def source_kept(old, old_member, new, new_member):
    before, after = split_list(old, old_member), split_list(new, new_member)
    if before is None or after is None:
        return old_member["text"] == new_member["text"]
    return before[0] == after[0] and not before[1] - after[1]


def class_text(info, name):
    """The headers and members of every class of this name in one file."""
    found = Counter(("header", header) for path, header in info.types if name in path)
    found.update(("member", info.full_text(member)) for member in info.members if name in member["type_path"])
    return found


def check_case_sources(findings, shown, old, new, names):
    members, classes = names
    new_keyed = by_key(new.members if new else [])
    for key, olds in by_key(old.members).items():
        name = olds[0]["name"]
        if name not in members:
            continue
        unused = list(new_keyed.get(key, []))
        for member in olds:
            if member["is_test"]:
                continue
            match = next((other for other in unused if source_kept(old, member, new, other)), None)
            if match is None:
                findings.add(shown, "deleted-test-case", name)
            else:
                unused.remove(match)
    for name in classes:
        before = class_text(old, name)
        if before and before != (class_text(new, name) if new else Counter()):
            findings.add(shown, "deleted-test-case", name)


# ----------------------------------------------------------------------------
# The rules for one C# file.

def check_members(findings, shown, old, new, helpers, types):
    """Removed assertions, added skips and hidden test methods, compared member by member."""
    old_keyed = by_key(old.members if old else [])
    new_keyed = by_key(new.members if new else [])
    for key, olds in old_keyed.items():
        was_test = any(member["is_test"] for member in olds)
        news = new_keyed.get(key, [])
        if not news and was_test:
            continue  # reported as a deleted test
        # Local functions are read at the merge base, as other helpers are.
        local = local_helpers_of(old, olds, helpers, types)
        if checks(old, olds, helpers, local) - checks(new, news, helpers, local):
            findings.add(shown, "removed-assertion", key)
        if not was_test or not any(member["is_test"] for member in news):
            continue
        # xUnit 4.0.2 runs a test method that is not public, but not an abstract one.
        before, after = [sum("abstract" in member["text"].split("(", 1)[0].split()
                             for member in members if member["is_test"]) for members in (olds, news)]
        if after > before:
            findings.add(shown, "changed-test-discovery", key)
    for key, news in new_keyed.items():
        if sum(new.skips(m) for m in news) > sum(old.skips(m) for m in old_keyed.get(key, [])):
            findings.add(shown, "added-skip", key)


def headers(info):
    found = {}
    for path, header in info.types if info else []:
        found.setdefault(".".join(path), Counter())[header] += 1
    return found


def check_test_classes(findings, shown, old, new, project_old):
    """A test class can be declared in parts, and a part may hold no test of its own."""
    tested = {".".join(m["type_path"]) for info in project_old for m in info.members if m["is_test"]}
    abstract = {name for info in project_old for name, found in headers(info).items()
                if any("abstract" in header.split() for header in found)}
    before, after = headers(old), headers(new)
    for name in tested & set(after):
        gained = name not in abstract and any("abstract" in header.split() for header in after[name])
        if gained or (name in before and before[name] != after[name]):
            findings.add(shown, "changed-test-discovery", name)


def check_cs(findings, shown, old, new, project_old, helpers, types, sources):
    reused = V.Findings()
    V.check_cs_file(reused, shown, old, new, {}, {})
    # removed-assertion is recomputed below so that a helper's calls count, and
    # a changed argument to a helper that returns a value does not.
    findings.items.update(item for item in reused.items if item[1] not in DROPPED + ("removed-assertion",))
    check_members(findings, shown, old, new, helpers, types)
    # The reused rule for names that hide Assert looks at types and aliases only.
    if new and new.assert_names() > (old.assert_names() if old else 0):
        findings.add(shown, "shadowed-assert", "-")
    check_test_classes(findings, shown, old, new, project_old)
    if old:
        check_case_sources(findings, shown, old, new, sources)


# ----------------------------------------------------------------------------
# The rules for one Python file.

def python_skips(functions):
    return sum(V.PyFile.count_skips(SimpleNamespace(tree=f["node"])) for f in functions)


def ignore_new_decorators(old, new):
    """Drop the decorators and defaults of new tests before the reused discovery rule.

    The reused rule flags a new definition whose decorator is a call, which would
    stop a pull request that only adds tests. Skips are counted before this runs.
    """
    known = {f["key"] for f in old.functions} if old else set()
    known_classes = {name for name, _ in old.classes} if old else set()
    for function in new.functions:
        if function["is_test"] and function["key"] not in known:
            node = function["node"]
            node.decorator_list, node.args.defaults, node.args.kw_defaults = [], [], []
    for name, node in new.classes:
        if name not in known_classes and any(f["is_test"] and f["owner"] == name for f in new.functions):
            node.decorator_list = []


def check_py(findings, shown, old, new, test_file):
    old_functions = by_key(old.functions if old else [])
    new_functions = by_key(new.functions if new else [])
    for key, news in new_functions.items():
        if python_skips(news) > python_skips(old_functions.get(key, [])):
            findings.add(shown, "added-skip", key)
    # The reused rules check assertions in test files only; a helper module's
    # assertions count too.
    if not test_file:
        for key, olds in old_functions.items():
            before = Counter(a for f in olds for a in V.py_assertions(f["node"]))
            after = Counter(a for f in new_functions.get(key, []) for a in V.py_assertions(f["node"]))
            if before - after:
                findings.add(shown, "removed-assertion", key)
    if old and new:
        ignore_new_decorators(old, new)
    reused = V.Findings()
    # A new file has no module-level code to change, so it is read with the rule
    # for that turned off. The other discovery rules still apply.
    V.check_py_file(reused, shown, old, new, test_file and old is not None)
    findings.items.update(item for item in reused.items if item[1] not in DROPPED)


# ----------------------------------------------------------------------------
# The run.

def project_of(path):
    return path.split(b"/")[1]


def analyse(scope_old, scope_new, changed):
    findings = V.Findings()
    cache = {}

    def load(path, entry):
        if entry is None or entry[1] != "blob" or entry[0] not in V.OK_MODES or not V.supported_path(path):
            return None
        python = path.endswith(b".py")
        # A Python file is read each time, because its reading depends on the
        # path and check_py changes the tree. A C# reading is kept by content.
        if not python and entry[2] in cache:
            return cache[entry[2]]
        data = V.read_blob(entry[2])
        try:
            info = V.PyFile(data, path) if python else CsFile(data)
        except Exception:
            info = "unparsable"
        if not python:
            cache[entry[2]] = info
        return info

    for path, entry in scope_new.items():
        if entry[0] not in V.OK_MODES or entry[1] != "blob" or not V.supported_path(path):
            findings.add(V.display(path), "unsupported-entry", "-")

    test_files = []
    for path in changed:
        kind = path_class(path)
        name = path.rsplit(b"/", 1)[-1]
        if kind in (SHARED_DATA, TERRAFORM):
            if path in scope_old:
                code = "changed-test-data" if kind == SHARED_DATA else "changed-terraform-test"
                findings.add(V.display(path), code, "-")
        elif kind == PROJECT and path.endswith((b".cs", b".py")):
            test_files.append(path)
        # Project files and lock files are judged by gate G4, which matches their names without regard to case.
        elif kind == LOOSE or G4.kind_of(name.decode("utf-8", "surrogateescape")) not in (G4.PROJECT, G4.LOCK):
            findings.add(V.display(path), "unchecked-file", "-")

    # Helpers and case sources are looked up in the whole project at the merge
    # base, so a file that the change leaves alone must be readable too.
    projects = {}
    for project in {project_of(path) for path in test_files if path.endswith(b".cs")}:
        files = []
        for path, entry in sorted(scope_old.items()):
            if path_class(path) == PROJECT and project_of(path) == project and path.endswith(b".cs"):
                info = load(path, entry)
                if info == "unparsable":
                    findings.add(V.display(path), "unparsable-file", "-")
                elif info is not None:
                    files.append(info)
        projects[project] = (files, checking_helpers(files), project_types(files), case_source_names(files))

    for path in test_files:
        shown = V.display(path)
        old, new = load(path, scope_old.get(path)), load(path, scope_new.get(path))
        if old == "unparsable" or new == "unparsable":
            findings.add(shown, "unparsable-file", "-")
        elif old is None and new is None:
            continue
        elif path.endswith(b".py"):
            check_py(findings, shown, old, new, V.is_test_file(path))
        else:
            project_old, helpers, types, sources = projects[project_of(path)]
            check_cs(findings, shown, old, new, project_old, helpers, types, sources)

    # The file-level skip count says something only when no member explains it.
    explained = {path for path, code, subject in findings.items if code == "added-skip" and subject != "-"}
    findings.items -= {(path, "added-skip", "-") for path in explained}
    return findings


def run(argv):
    base_argument, head_argument = V.parse_arguments(argv)
    head = V.resolve(head_argument or "HEAD")
    if base_argument is None:
        base = V.merge_base(head, V.resolve(V.ORIGIN_MAIN))
    else:
        base = V.resolve(base_argument)
    scope_old, scope_new = (
        {path: entry for path, entry in V.list_tree(commit).items() if path_class(path) not in (None, VERIFIER)}
        for commit in (V.merge_base(base, head), head))
    lines = sorted(analyse(scope_old, scope_new, V.changed_paths(scope_old, scope_new)).items)
    for path, code, subject in lines:
        print("%s: %s: %s: %s" % (PREFIX, code, path, subject))
    for line in pointer_lines(code for _, code, _ in lines):
        print(line)
    print("%s: %d findings" % (PREFIX, len(lines)))
    return 1 if lines else 0


def pointer_lines(codes):
    """Two lines per distinct code, in order of first appearance."""
    lines = []
    for code in dict.fromkeys(codes):
        path, heading, qualifier, fix = RULE_POINTERS[code]
        lines.append('%s: rule %s: %s "%s" %s' % (PREFIX, code, path, heading, qualifier))
        lines.append("%s: fix %s: %s" % (PREFIX, code, fix))
    return lines


def main(argv):
    warnings.simplefilter("ignore")
    try:
        return run(argv)
    except V.GateError as error:
        return fail(error.code, error.detail)
    except Exception as error:
        # A defect in the gate ends in the same form as any other error, not in
        # a traceback. Its message goes on one ASCII line.
        message = " ".join(str(error).split()).encode("ascii", "backslashreplace").decode()
        return fail("internal-error", "%s: %s" % (type(error).__name__, message))


def fail(code, message):
    print("%s: error: %s: %s" % (PREFIX, code, message), file=sys.stderr)
    for line in pointer_lines([code]):
        print(line, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
