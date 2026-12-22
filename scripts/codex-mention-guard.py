#!/usr/bin/env python3
"""Block a GitHub write that would break AGENTS.md hard safety rule 10.

Claude Code (.claude/settings.json) and Codex CLI (.codex/hooks.json) call this
script as a PreToolUse hook. It reads the hook JSON on stdin.

Exit 0 allows the call. Exit 2 blocks it, with the reason on stderr.
The script never posts or edits anything. Its only network call is one
read-only `gh api` lookup that tells an issue from a pull request.

Issue 646 holds the plan: failure names, forms covered and known gaps.
Issue 658 holds the plan for how mentions in a Bash command are counted.
"""
import json
import os
import re
import signal
import stat
import subprocess
import sys

MENTION = re.compile("@" + "codex", re.IGNORECASE)
ALLOWED_BODIES = ("@" + "codex review", "@" + "codex security review")
BODY_STRIP = " \t\r\n"
SHELLS = ("bash", "sh", "zsh")
SHELL_FLAGS = ("-c", "-lc")
LOOKUP_SECONDS = 10
MAX_FILE_BYTES = 1048576
HOSTNAME = re.compile(r"^[A-Za-z0-9.-]+(:[0-9]+)?$")
DIRECTORY_COMMANDS = ("cd", "pushd", "popd")

REASONS = {
    "codex-mention-issue": "an issue write must not contain the Codex mention in any form.",
    "codex-mention-edit": "an edit must not contain the Codex mention.",
    "codex-mention-form": "on a pull request the mention is allowed only as the whole body of a review command, once.",
    "codex-mention-unreadable": "the body of this GitHub write cannot be read before it runs.",
    "codex-mention-lookup": "the check could not tell whether this number is an issue or a pull request on the host the write uses.",
    "codex-mention-error": "the hook input could not be checked and it contains the Codex mention.",
}

ISSUE_COMMENTS = re.compile(r"^repos/([^/]+)/([^/]+)/issues/(\d+)/comments$")
ISSUES = re.compile(r"^repos/[^/]+/[^/]+/issues$")
PR_ROUTES = (
    re.compile(r"^repos/[^/]+/[^/]+/pulls$"),
    re.compile(r"^repos/[^/]+/[^/]+/pulls/\d+/reviews$"),
    re.compile(r"^repos/[^/]+/[^/]+/pulls/\d+/comments$"),
    re.compile(r"^repos/[^/]+/[^/]+/pulls/\d+/comments/\d+/replies$"),
)
ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
GH_WORD = re.compile(r"(?<![\w-])gh(?![\w-])")
SAFE_NAME = re.compile(r"^[A-Za-z0-9._{}-]+$")
JSON_STRING = re.compile(r'"[^"\\]*(?:\\.[^"\\]*)*"')  # one string literal of a valid JSON text

API_VALUED_FLAGS = ("-H", "--header", "-q", "--jq", "-t", "--template", "--hostname", "--cache", "-p", "--preview")

# Rows of R1: tool -> function(tool_input) -> (kind, target) or None.
MCP_ROWS = {
    "add_issue_comment": lambda i: ("create", "lookup") if i.get("body") is not None else None,
    "update_issue_comment": lambda i: ("edit", None),
    "issue_write": lambda i: {"create": ("create", "issue"), "update": ("edit", None)}.get(i.get("method")),
    "pull_request_review_write": lambda i: ("create", "pr") if i.get("method") in ("create", "submit_pending") else None,
    "add_comment_to_pending_review": lambda i: ("create", "pr"),
    "add_reply_to_pull_request_comment": lambda i: ("create", "pr") if i.get("body") is not None else None,
    "create_pull_request": lambda i: ("create", "pr"),
    "update_pull_request": lambda i: ("edit", None),
}


class Unsplittable(Exception):
    """The command text cannot be split into words."""


class Block(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


def mentions(text):
    return len(MENTION.findall(text))


# ---------------------------------------------------------------- shell words


class Word:
    def __init__(self, value, expands, quoted, subs=(), joined=0):
        self.value = value
        self.expands = expands
        self.quoted = quoted
        self.subs = list(subs)  # texts of $(...) and backtick substitutions, run as commands
        self.joined = joined  # mentions that show only after quote removal, such as '@co''dex'


class Heredoc:
    def __init__(self, delimiter, quoted, strip_tabs):
        self.delimiter = delimiter
        self.quoted = quoted
        self.strip_tabs = strip_tabs
        self.content = ""


class Simple:
    def __init__(self):
        self.words = []
        self.heredocs = []
        self.subs = []  # substitutions in dropped redirection targets


def skip_balanced(text, i):
    """text[i] is "("; return the index after its matching ")".

    Quotes, comments and here-documents inside are skipped, so an apostrophe
    in a comment or a here-document does not pair with a later quote.
    """
    depth = 0
    n = len(text)
    pending = []  # (delimiter, strip_tabs) of here-documents waiting for their lines
    while i < n:
        c = text[i]
        if c == "\\":
            i += 2
            continue
        if c == "'":
            j = text.find("'", i + 1)
            if j < 0:
                raise Unsplittable()
            i = j + 1
            continue
        if c == '"':
            i += 1
            while i < n and text[i] != '"':
                i += 2 if text[i] == "\\" else 1
            if i >= n:
                raise Unsplittable()
            i += 1
            continue
        if c == "#" and (i == 0 or text[i - 1] in " \t\n;&|("):
            j = text.find("\n", i)
            i = n if j < 0 else j
            continue
        if text.startswith("<<", i) and not text.startswith("<<<", i):
            j = i + 2
            strip = text.startswith("-", j)
            j += 1 if strip else 0
            while j < n and text[j] in " \t":
                j += 1
            word, j = read_word(text, j)
            pending.append((word.value, strip))
            i = j
            continue
        if c == "\n":
            i += 1
            for delimiter, strip in pending:
                heredoc = Heredoc(delimiter, True, strip)
                i = read_heredoc(text, i, heredoc)
            pending = []
            continue
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    raise Unsplittable()


def substitution_end(text, i):
    """If text[i] opens `$(...)` or a backtick pair, return the index after it; else 0."""
    if text[i] == "`":
        j = text.find("`", i + 1)
        if j < 0:
            raise Unsplittable()
        return j + 1
    if text.startswith("$(", i):
        return skip_balanced(text, i + 1)
    return 0


def substitution_text(text, i, j):
    if text[i] != "`":
        return text[i + 2:j - 1]
    # The shell removes the backslash from \$, \` and \\ inside backticks before it runs the text.
    return re.sub(r"\\([$`\\])", r"\1", text[i + 1:j - 1])


def read_word(text, i):
    n = len(text)
    start = i
    buf = []
    subs = []
    expands = False
    quoted = False
    while i < n:
        c = text[i]
        if c in " \t\r\n;&|()<>":
            break
        if c == "\\":
            quoted = True
            if i + 1 < n:
                if text[i + 1] != "\n":
                    buf.append(text[i + 1])
                i += 2
            else:
                i += 1
            continue
        if c == "'":
            quoted = True
            j = text.find("'", i + 1)
            if j < 0:
                raise Unsplittable()
            buf.append(text[i + 1:j])
            i = j + 1
            continue
        if c == '"':
            quoted = True
            i += 1
            while True:
                if i >= n:
                    raise Unsplittable()
                d = text[i]
                if d == '"':
                    i += 1
                    break
                if d == "\\" and i + 1 < n and text[i + 1] in '\\"$`\n':
                    if text[i + 1] != "\n":
                        buf.append(text[i + 1])
                    i += 2
                    continue
                if d in "$`":
                    expands = True
                    j = substitution_end(text, i)
                    if j:
                        subs.append(substitution_text(text, i, j))
                        buf.append(text[i:j])
                        i = j
                        continue
                buf.append(d)
                i += 1
            continue
        if c in "$`":
            expands = True
            j = substitution_end(text, i)
            if j:
                subs.append(substitution_text(text, i, j))
                buf.append(text[i:j])
                i = j
                continue
        buf.append(c)
        i += 1
    value = "".join(buf)
    # Compare with the text this word was read from. Inside `bash -c` that is the inner string,
    # so a mention that the outer quotes joined is already written in full here and adds nothing.
    joined = mentions(value) - mentions(text[start:i])
    return Word(value, expands, quoted, subs, joined), i


def read_heredoc(text, i, heredoc):
    """Read the here-document lines that start at index i; return the index after them."""
    lines = []
    n = len(text)
    while i < n:
        j = text.find("\n", i)
        line = text[i:] if j < 0 else text[i:j]
        i = n if j < 0 else j + 1
        compare = line.lstrip("\t") if heredoc.strip_tabs else line
        if compare.rstrip("\r") == heredoc.delimiter:
            break
        lines.append(line)
    heredoc.content = "\n".join(lines)
    return i


def split_commands(text):
    """Split a command text into simple commands. Raise Unsplittable on a bad quote."""
    commands = []
    cur = Simple()
    pending = []
    redirect = None
    last_end = -1
    i = 0
    n = len(text)

    def flush():
        nonlocal cur
        if cur.words or cur.heredocs:
            commands.append(cur)
        cur = Simple()

    while i < n:
        c = text[i]
        if c in " \t\r":
            i += 1
            continue
        if c == "\\" and text[i + 1:i + 2] == "\n":
            i += 2
            continue
        if c == "#":
            j = text.find("\n", i)
            i = n if j < 0 else j
            continue
        if c == "\n":
            i += 1
            for h in pending:
                i = read_heredoc(text, i, h)
            pending = []
            redirect = None
            flush()
            continue
        if c in ";&|()":
            redirect = None
            flush()
            i += 1
            continue
        if c in "<>":
            if text.startswith("<<<", i):
                op, j = "<<<", i + 3
            elif text.startswith("<<-", i):
                op, j = "<<-", i + 3
            elif text.startswith("<<", i):
                op, j = "<<", i + 2
            elif c == ">":
                j = i + 1
                if j < n and text[j] in ">&|":
                    j += 1
                op = ">"
            else:
                j = i + 1
                if j < n and text[j] in "&>":
                    j += 1
                op = "<"
            if last_end == i and cur.words and cur.words[-1].value.isdigit() and not cur.words[-1].quoted:
                cur.words.pop()
            redirect = op
            i = j
            continue
        word, i = read_word(text, i)
        last_end = i
        if redirect is not None:
            cur.subs.extend(word.subs)
            if redirect in ("<<", "<<-"):
                heredoc = Heredoc(word.value, word.quoted, redirect == "<<-")
                cur.heredocs.append(heredoc)
                pending.append(heredoc)
            redirect = None
            continue
        cur.words.append(word)
    flush()
    return commands


# ------------------------------------------------------------- GitHub writes


class Write:
    """One GitHub write found in a Bash command."""

    def __init__(self, kind, target, simple, outer_expands, moved=False):
        self.kind = kind
        self.target = target
        self.simple = simple
        self.outer_expands = outer_expands
        self.moved = moved  # a cd, pushd or popd came before this write in the command text
        self.hostname = None
        self.hostname_unknown = False
        self.lookup = None
        self.sources = []  # (type, text, word_expands); type is lit, file, inputfile or stdin*


def base_name(value):
    return os.path.basename(value)


def command_words(simple):
    words = simple.words
    k = 0
    while k < len(words) and ASSIGNMENT.match(words[k].value):
        k += 1
    return words[k:]


def normalize(words):
    """Split `--flag=value` into two words, so both spellings read the same."""
    out = []
    for w in words:
        if w.value.startswith("--") and "=" in w.value:
            flag, value = w.value.split("=", 1)
            out.append(Word(flag, w.expands, w.quoted))
            out.append(Word(value, w.expands, w.quoted))
        else:
            out.append(w)
    return out


def parse_api(simple, args, outer, moved):
    method = None
    hostname = None
    hostname_unknown = False
    has_param = False
    endpoint = None
    sources = []
    i = 0
    while i < len(args):
        a = args[i].value
        nxt = args[i + 1] if i + 1 < len(args) else Word("", False, False)
        if a in ("-X", "--method"):
            method = nxt.value
            i += 2
        elif a.startswith("-X") and not a.startswith("--") and len(a) > 2:
            method = a[2:]
            i += 1
        elif a in ("-f", "--raw-field", "-F", "--field"):
            has_param = True
            key, _, val = nxt.value.partition("=")
            if key == "body":
                if a in ("-F", "--field") and val.startswith("@"):
                    path = val[1:]
                    sources.append(("stdin", path, nxt.expands) if path == "-" else ("file", path, nxt.expands))
                else:
                    sources.append(("lit", val, nxt.expands))
            i += 2
        elif a == "--input":
            has_param = True
            sources.append(("stdinjson", "-", nxt.expands) if nxt.value == "-" else ("inputfile", nxt.value, nxt.expands))
            i += 2
        elif a == "--hostname":
            hostname = nxt.value
            hostname_unknown = hostname_unknown or nxt.expands
            i += 2
        elif a in API_VALUED_FLAGS:
            i += 2
        elif a.startswith("-") and a != "-":
            i += 1
        else:
            if endpoint is None:
                endpoint = a
            i += 1
    if method is not None:
        if method.upper() == "GET":
            return None
        verb = method.upper()
    elif has_param:
        verb = "POST"
    else:
        return None
    ep = (endpoint or "").split("?", 1)[0].lstrip("/")
    if verb in ("PATCH", "PUT"):
        write = Write("edit", None, simple, outer, moved)
    elif verb == "POST":
        m = ISSUE_COMMENTS.match(ep)
        if m:
            write = Write("create", "lookup", simple, outer, moved)
            write.lookup = (m.group(1), m.group(2), m.group(3))
        elif ISSUES.match(ep):
            write = Write("create", "issue", simple, outer, moved)
        elif any(r.match(ep) for r in PR_ROUTES):
            write = Write("create", "pr", simple, outer, moved)
        else:
            write = Write("create", "unknown", simple, outer, moved)
    else:
        write = Write("create", "unknown", simple, outer, moved)
    write.sources = sources
    write.hostname = hostname
    write.hostname_unknown = hostname_unknown
    return write


def assigned_host(simple):
    """Return (host, unknown) from a GH_HOST=value assignment before the command, if any."""
    host, unknown = None, False
    for word in simple.words:
        if not ASSIGNMENT.match(word.value):
            break
        name, _, value = word.value.partition("=")
        if name == "GH_HOST":
            host, unknown = value, word.expands
    return host, unknown


def parse_group(simple, words, outer, moved):
    group = words[1].value
    rest = normalize(words[2:])
    j = 0
    while j < len(rest) and rest[j].value in ("-R", "--repo"):
        j += 2
    if j >= len(rest):
        return None
    sub = rest[j].value
    args = rest[j + 1:]
    if sub == "new":
        sub = "create"
    if group == "issue":
        table = {"comment": ("create", "issue"), "create": ("create", "issue"), "edit": ("edit", None)}
    else:
        table = {
            "comment": ("create", "pr"),
            "create": ("create", "pr"),
            "edit": ("edit", None),
            "review": ("create", "pr"),
        }
    if sub not in table:
        return None
    kind, target = table[sub]
    sources = []
    i = 0
    while i < len(args):
        a = args[i].value
        nxt = args[i + 1] if i + 1 < len(args) else Word("", False, False)
        if a == "--edit-last":
            if group == "pr" and sub == "comment":
                kind, target = "edit", None
            i += 1
        elif a in ("-b", "--body"):
            sources.append(("lit", nxt.value, nxt.expands))
            i += 2
        elif a in ("-F", "--body-file"):
            sources.append(("stdin", "-", nxt.expands) if nxt.value == "-" else ("file", nxt.value, nxt.expands))
            i += 2
        else:
            i += 1
    write = Write(kind, target, simple, outer, moved)
    write.sources = sources
    return write


class Scan:
    def __init__(self):
        self.writes = []
        self.prefixed_gh = False
        self.moved = False
        self.joined = 0  # Word.joined, summed over the words of writes and of `bash -c` strings that hold one


def heredoc_substitutions(content):
    """Texts of the $(...) and backtick substitutions in an unquoted here-document."""
    found = []
    i = 0
    while i < len(content):
        c = content[i]
        if c == "\\":
            i += 2
            continue
        if c in "$`":
            j = substitution_end(content, i)
            if j:
                found.append(substitution_text(content, i, j))
                i = j
                continue
        i += 1
    return found


def scan_command(text, outer, scan):
    for simple in split_commands(text):
        subs = list(simple.subs)
        for word in simple.words:
            subs.extend(word.subs)
        for heredoc in simple.heredocs:
            if not heredoc.quoted:
                subs.extend(heredoc_substitutions(heredoc.content))
        for sub in subs:
            scan_command(sub, outer, scan)
        words = command_words(simple)
        if not words:
            continue
        first = base_name(words[0].value)
        if first in DIRECTORY_COMMANDS:
            scan.moved = True
            continue
        if first in SHELLS and len(words) >= 3 and words[1].value in SHELL_FLAGS:
            writes_before = len(scan.writes)
            scan_command(words[2].value, outer or words[2].expands, scan)
            if len(scan.writes) > writes_before:
                scan.joined += words[2].joined
            continue
        if first == "gh":
            write = None
            tail = normalize(words[1:])
            j = 0
            while j + 1 < len(tail) and tail[j].value in ("-R", "--repo"):
                j += 2
            words = [words[0]] + tail[j:]
            if len(words) > 1 and words[1].value == "api":
                write = parse_api(simple, normalize(words[2:]), outer, scan.moved)
                if write is not None and write.hostname is None:
                    write.hostname, write.hostname_unknown = assigned_host(simple)
            elif len(words) > 1 and words[1].value in ("issue", "pr"):
                write = parse_group(simple, words, outer, scan.moved)
            if write is not None:
                scan.writes.append(write)
                scan.joined += sum(word.joined for word in simple.words)
            continue
        for idx in range(1, len(words) - 1):
            if base_name(words[idx].value) == "gh" and words[idx + 1].value in ("api", "issue", "pr"):
                scan.prefixed_gh = True


def read_file(path, cwd):
    """Read a regular file of at most MAX_FILE_BYTES. Never block on a pipe or device."""
    full = path if os.path.isabs(path) else os.path.join(cwd, path)
    fd = os.open(full, os.O_RDONLY | os.O_NONBLOCK)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise OSError("not a regular file")
        data = os.read(fd, MAX_FILE_BYTES + 1)
        if len(data) > MAX_FILE_BYTES:
            raise OSError("file too large")
    finally:
        os.close(fd)
    return data.decode("utf-8", "replace")


def json_body(content):
    try:
        data = json.loads(content)
    except ValueError:
        return content
    if isinstance(data, dict) and isinstance(data.get("body"), str):
        return data["body"]
    return content


def escaped_mentions(content):
    """Mentions of a JSON text that show only after its escapes are decoded. 0 if not JSON.

    Each string literal is compared with its own decoded value. Reading the literals, not the
    parsed object, keeps property names and every value of a repeated name.
    """
    try:
        json.loads(content)
    except ValueError:
        return 0
    return sum(mentions(json.loads(literal)) - mentions(literal) for literal in JSON_STRING.findall(content))


def resolve_write(write, cwd):
    """Return (body or None, texts of files read, mentions only visible after decoding).

    Raise Block for an unreadable body.
    """
    body = None
    files = []
    extra = 0
    for kind, value, word_expands in write.sources:
        if word_expands or write.outer_expands:
            raise Block("codex-mention-unreadable")
        if kind == "lit":
            body = value
        elif kind in ("file", "inputfile"):
            if write.moved and not os.path.isabs(value):
                raise Block("codex-mention-unreadable")
            try:
                content = read_file(value, cwd)
            except (OSError, ValueError):
                raise Block("codex-mention-unreadable")
            files.append(content)
            if kind == "inputfile":
                extra += escaped_mentions(content)
            body = content if kind == "file" else json_body(content)
        else:
            heredocs = write.simple.heredocs
            if not heredocs:
                raise Block("codex-mention-unreadable")
            heredoc = heredocs[-1]
            if not heredoc.quoted and ("$" in heredoc.content or "`" in heredoc.content):
                raise Block("codex-mention-unreadable")
            if kind == "stdinjson":
                extra += escaped_mentions(heredoc.content)
            body = heredoc.content if kind == "stdin" else json_body(heredoc.content)
    return body, files, extra


# ------------------------------------------------------------------ decisions


def run_lookup(owner, repo, number, hostname, cwd):
    """Return "pr", "issue" or None (lookup failure). The lookup asks the host the write uses."""
    if not all(isinstance(v, str) and SAFE_NAME.match(v) for v in (owner, repo)) or not re.match(r"^\d+$", str(number)):
        return None
    if hostname is not None and not HOSTNAME.match(hostname):
        return None
    command = ["gh", "api", "repos/%s/%s/issues/%s" % (owner, repo, number), "--jq", ".pull_request != null"]
    if hostname is not None:
        command[3:3] = ["--hostname", hostname]
    work = cwd if isinstance(cwd, str) and os.path.isdir(cwd) else None
    try:
        proc = subprocess.Popen(
            command,
            cwd=work,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            universal_newlines=True,
            start_new_session=True,
        )
    except OSError:
        return None
    try:
        out, _ = proc.communicate(timeout=LOOKUP_SECONDS)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except OSError:
            pass
        try:
            proc.communicate(timeout=2)
        except Exception:
            pass
        return None
    if proc.returncode != 0:
        return None
    out = out.strip()
    if out == "true":
        return "pr"
    if out == "false":
        return "issue"
    return None


def decide_write(kind, target, body, count, lookup_ids, cwd):
    """R2 to R6. Raise Block to block; return normally to allow."""
    if count == 0:
        return
    if kind == "edit":
        raise Block("codex-mention-edit")
    if target == "issue":
        raise Block("codex-mention-issue")
    allowed = body is not None and body.strip(BODY_STRIP) in ALLOWED_BODIES
    if not (allowed and count == 1):
        raise Block("codex-mention-form")
    if target == "pr":
        return
    if target == "unknown":
        raise Block("codex-mention-form")
    answer = run_lookup(*lookup_ids, cwd)
    if answer == "pr":
        return
    if answer == "issue":
        raise Block("codex-mention-issue")
    raise Block("codex-mention-lookup")


def strings_in(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from strings_in(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings_in(item)


def decide_mcp(tool_name, tool_input, cwd):
    match = re.match(r"^mcp__(.+?)__(.+)$", tool_name)
    if not match or "github" not in match.group(1).lower():
        return
    row = MCP_ROWS.get(match.group(2))
    if row is None:
        return
    if not isinstance(tool_input, dict):
        raise ValueError("tool_input is not an object")
    classified = row(tool_input)
    if classified is None:
        return
    kind, target = classified
    count = sum(mentions(text) for text in strings_in(tool_input))
    body = tool_input.get("body")
    body = body if isinstance(body, str) else None
    ids = (tool_input.get("owner"), tool_input.get("repo"), str(tool_input.get("issue_number")), None)
    decide_write(kind, target, body, count, ids, cwd)


def command_text(tool_input):
    if not isinstance(tool_input, dict):
        raise ValueError("tool_input is not an object")
    command = tool_input.get("command")
    if isinstance(command, str):
        return command
    if isinstance(command, list) and all(isinstance(part, str) for part in command):
        if len(command) == 3 and base_name(command[0]) in SHELLS and command[1] in SHELL_FLAGS:
            return command[2]
        return " ".join(command)
    raise ValueError("command is neither a string nor a list of strings")


def decide_bash(tool_input, cwd):
    text = command_text(tool_input)
    scan = Scan()
    try:
        scan_command(text, False, scan)
    except Unsplittable:
        if mentions(text) and GH_WORD.search(text):
            raise Block("codex-mention-unreadable")
        return
    resolved = [resolve_write(write, cwd) for write in scan.writes]
    if scan.prefixed_gh and mentions(text):
        raise Block("codex-mention-unreadable")
    # Count every mention as written, then add only those that quote removal or JSON decoding
    # newly reveals. No occurrence is in two parts, so separate ones never merge into one.
    count = (
        mentions(text)
        + scan.joined
        + sum(mentions(content) for _, files, _ in resolved for content in files)
        + sum(extra for _, _, extra in resolved)
    )
    if len(scan.writes) > 1 and count:
        raise Block("codex-mention-form")
    if len(scan.writes) == 1:
        write = scan.writes[0]
        body, _, _ = resolved[0]
        ids = write.lookup + (write.hostname,) if write.lookup else None
        if count and write.target == "lookup" and write.hostname_unknown:
            raise Block("codex-mention-lookup")
        decide_write(write.kind, write.target, body, count, ids, cwd)


def decide(data):
    if not isinstance(data, dict):
        raise ValueError("input is not an object")
    tool_name = data.get("tool_name")
    tool_input = data.get("tool_input")
    cwd = data.get("cwd")
    if not isinstance(cwd, str) or not cwd:
        cwd = os.getcwd()
    if tool_name == "Bash":
        decide_bash(tool_input, cwd)
    elif isinstance(tool_name, str) and tool_name.startswith("mcp__"):
        decide_mcp(tool_name, tool_input, cwd)


def block(code):
    sys.stderr.write(
        "Blocked by AGENTS.md hard safety rule 10 (%s): %s\n"
        "Write the command names without the at-sign. On a pull request, post only the whole-body "
        "review command; never name it in an issue comment or in other text.\n" % (code, REASONS[code])
    )
    sys.stderr.flush()
    return 2


def main():
    raw = sys.stdin.buffer.read().decode("utf-8", "replace")
    try:
        decide(json.loads(raw))
    except Block as stop:
        return block(stop.code)
    except Exception:
        if mentions(raw):
            return block("codex-mention-error")
        sys.stderr.write("codex-mention-guard: input could not be checked; allowing the call.\n")
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
