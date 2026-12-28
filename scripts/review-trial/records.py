"""Read what a run really did from its record: every file it opened, its answer, its model and its cost."""
import fnmatch
import json
import os
import re
from collections import Counter
from datetime import datetime
from pathlib import Path


def inside(path, folder):
    """Whether a path is in the folder, or in one of several, once every link is followed."""
    path = os.path.realpath(path)
    return any(path == one or path.startswith(one + os.sep) for one in map(os.path.realpath, [folder] if isinstance(folder, (str, Path)) else folder))


def _events(text):
    for line in text.splitlines():
        if line.strip():
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                raise ValueError("the record holds a line that is not JSON") from None
            if not isinstance(event, dict):
                raise ValueError("the record holds a line that is not a JSON object")
            yield event


def _seconds(stamps):
    """The time between the first and the last event, or None when the record does not say."""
    try:
        times = [datetime.fromisoformat(stamp) for stamp in stamps]
        return round((max(times) - min(times)).total_seconds()) if len(times) > 1 else None
    except (TypeError, ValueError):
        return None


def _absolute(path, folders):
    """The path as the run saw it. A sealed run has its scratch folder second, with its home in it."""
    if path == "~" or path.startswith("~/"):
        path = (os.path.join(folders[1], "home") if len(folders) > 1 else os.path.expanduser("~")) + path[1:]
    return os.path.join(folders[0], path)


def _expanded(pattern):
    """The patterns that a glob with braces stands for: a/{b,c} gives a/b and a/c."""
    todo, done = [pattern], []
    while todo and len(todo) + len(done) <= 1000:
        one = todo.pop()
        braces = re.search(r"\{([^{}]*)\}", one)
        if braces:
            todo += [one[:braces.start()] + part + one[braces.end():] for part in braces[1].split(",")]
        else:
            done.append(one)
    return done if not todo else None


def _before_wildcard(pattern):
    """The folder in which a glob begins to search."""
    plain = re.split(r"[*?\[]", pattern)[0]
    return plain if plain == pattern else plain[:plain.rfind("/") + 1] or "/"


def searchable(path, folders):
    """Whether a path is in the folders and nothing below it in the scratch folder is a link that leads out, which a search could follow."""
    path = os.path.realpath(path)
    if not inside(path, folders):
        return False
    if len(folders) < 2 or not (inside(path, folders[1]) or inside(folders[1], path)):
        return True
    return all(inside(os.path.join(place, name), folders) for place, names, files in os.walk(path) for name in names + files)


def claude(text, folders, sealed, price, opened):
    """Claude Code: the output of `--output-format stream-json --verbose`, or a subagent's transcript file."""
    calls, failed, usage, outside, models, answer, handback, cost, compacted = {}, {}, {}, [], set(), "", "", None, 0
    stamps, said, written = [], [], 0
    for event in _events(text):
        if event.get("timestamp"):
            stamps.append(event["timestamp"])
        message = event.get("message") if isinstance(event.get("message"), dict) else {}
        if event.get("subtype") == "compact_boundary":
            compacted += 1
        if event.get("type") == "result":
            # Work in the background can start another turn with a result of its own. Each result has the cost of the whole call so far, but only its own turn's
            # output tokens and text, and after a crash the cost can be 0 (code.claude.com/docs/en/agent-sdk/cost-tracking and /headless, read on 2026-12-27).
            written += (event.get("usage") or {}).get("output_tokens") or 0
            cost = event.get("total_cost_usd") or (event.get("total_cost_usd") if cost is None else cost)
            said += [text for text in (*(event.get("earlier_results") or []), event.get("result")) if text and text not in said]
        content = message.get("content") if isinstance(message.get("content"), list) else []
        if event.get("type") == "assistant":
            if message.get("model"):
                models.add(message["model"])
            if message.get("usage"):
                usage[message.get("id")] = message["usage"]
        for part in content:
            if part.get("type") == "tool_use":
                calls[part["id"]] = (part["name"], part.get("input") or {})
                answer = ""  # what was said before a further step was not the last word
                if part["name"] == "SubagentHandback":
                    handback = max((v for v in part["input"].values() if isinstance(v, str)), key=len, default="")
            elif part.get("type") == "tool_result":
                failed[part["tool_use_id"]] = bool(part.get("is_error"))
            elif part.get("type") == "text" and event.get("type") == "assistant":
                answer = part["text"]
    for call, (name, given) in calls.items():
        problem = None
        if name in ("Read", "Grep", "Glob"):
            path = given.get("file_path") if name == "Read" else given.get("path")
            # Without a path these two search the folder the run started in. A subagent starts somewhere else.
            if path is None and sealed:
                path = folders[0]
            elif path is not None and not os.path.isabs(path) and not sealed:
                path = None
            pattern = given.get("pattern", "") if name == "Glob" else given.get("glob") or ""
            if path is None or not inside(_absolute(path, folders), folders):
                problem = "%s %s" % (name, path or "with no full path")
            elif name != "Read" and not searchable(_absolute(path, folders), folders):
                problem = "%s %s, which holds a link that leads out" % (name, path)
            elif _expanded(pattern) is None or any(
                    re.search(r"(^|/)\.\.", one) or re.match("[/~]", one) and not searchable(_absolute(_before_wildcard(one), folders), folders)
                    for one in _expanded(pattern)):
                problem = "%s %s" % (name, pattern)
            if failed.get(call):  # it opened nothing
                problem = None
        elif name == "Bash":
            if wandered(given.get("command", ""), opened, folders[0]) if sealed else not boxed(given.get("command", ""), folders[0]):
                problem = "Bash " + given.get("command", "")[:200]
        elif name not in ("SubagentHandback", "TodoWrite", "StructuredOutput"):
            problem = "tool %s" % name
        if problem:  # a shell command that ended with an error may still have shown what it read
            outside.append(problem)
    if said:
        answer = "\n\n".join(said) if all(isinstance(text, str) for text in said) else None
    # The steps of sealed output hold only a placeholder for the output tokens.
    total = lambda key: written if key == "output_tokens" and written else sum(item.get(key, 0) or 0 for item in usage.values())
    keys = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")
    if (cost is None or cost == 0) and price and usage:
        cost = sum(total(key) * price[key] for key in keys) / 1e6
    return dict(answer=handback or answer, outside=outside, models=sorted(models), usd=cost, tokens={key: total(key) for key in keys},
                largest_context=max((sum(item.get(key, 0) or 0 for key in keys[:3]) for item in usage.values()), default=0),
                summarised=compacted, calls=len(calls), processed=sum(map(total, keys)) if usage else None, seconds=_seconds(stamps))


SYSTEM = ("/bin", "/usr", "/sbin", "/dev", "/etc", "/private/etc", "/System", "/Library", "/opt/homebrew", "/proc", "/tmp", "/private/tmp")


def wandered(command, opened, folder="/-/-"):
    """Whether a sealed shell command names a path that the role opened outside the run's folder. The seal blocks all other private paths.

    `opened` holds full paths, and paths in the owner's home folder without a leading slash. This is a search for the usual ways to write such a path.
    It finds an honest model that strays, not one that hides what it reads, and README.md says so.
    """
    command = command.replace(os.path.realpath(folder), ".").replace(str(folder), ".")  # its own folder is no way out
    # The first quoted text after a search command is what it looks for, not a path.
    command = re.sub(r"""\b(grep|rg|ag)(?![^;&|\n]*\s--files\b)((?:\s+-(?:g|t|-glob|-type)\s+\S+|\s+-[\w-]+(?:=\S+)?(?:\s+\d+)?)*)\s+("[^"]*"|'[^']*')""", r"\1\2 ", command)
    command = re.sub(r"""["'\\]""", "", command)
    owner, climb, place = str(Path.home()) + "/", r"(?:\.\./){3,}", "|".join(re.escape(one) for one in (str(Path.home()), os.path.realpath(Path.home())))
    home = r"(?:(?<![\w^)\]}@.!~])~\w*|\$HOME|\$\{HOME\}|\$\{?TMPDIR\}?/home|/(?:Users|home)/[^/\s]+|/root|%s|/[^\s]*/home%s)/+" % (
        place, r"|\$\{?\w+\}?" if re.search(r"\w=(~|\$\{?HOME)", command) else "")
    # After a move to the home folder or far up, a plain relative path leads there.
    moved = re.search(r"\b(?:cd|pushd)(?:\s+-[A-Za-z]+|\s+--(?=\s))*(?:\s+(?:~|\$\{?HOME|(?:/(?:Users|home)/[^/\s]+|/root|%s)/?(?=[\s;&|)]|$)|(?:\.\./){2,}\.\.)|\s*(?=$|[;&|)\n]))" % place, command)
    last = r"(?![\w-]|\.\w)"  # the name ends here: .claude, but not .claude-old or .claude.tmp
    for item in opened:
        full = item.startswith("/")
        if full and (item + "/").startswith(tuple(area + "/" for area in SYSTEM)):
            continue
        parts = item.strip("/").split("/")
        ends = "|".join(re.escape("/".join(parts[start:])) for start in range(len(parts)))
        if full and re.search(r"(?<![\w.-])" + re.escape(item) + last, command) or re.search(r"%s(?:%s)%s" % (climb, ends, last), command):
            return True
        if full and not item.startswith(owner):
            continue
        inner = item[len(owner):] if full else item
        if moved and re.search(r"(?<![\w/.-])%s%s" % (re.escape(inner), last), command) or re.search(r"TMPDIR.*\shome/%s%s" % (re.escape(inner), last), command, re.S):
            return True
        for one in _expanded(command) or [command]:
            for found in re.finditer(home + r"(?=([^;&|<>\n]*))", one):
                rest = found[1]
                named = rest.split()[0].split("/") if rest.split() and not rest[0].isspace() else []
                wild = any(mark in part for part in named for mark in "*?[")
                if re.match(re.escape(inner) + last, rest) or wild and all(map(fnmatch.fnmatchcase, inner.split("/"), named)):
                    return True
    return False


def boxed(command, folder):
    """A subagent's shell command counts as locked in only in this exact form, which runs it through the case's `box`.

    Plain `cat` and `ls` of full paths in the case are fine too: some start with that, before they can have read this rule in the task.
    """
    parts = [part.split() for part in re.split(r";|&&|\n", command.strip())]
    if all(part and part[0] in ("cat", "ls") for part in parts):
        words = [word for part in parts for word in part[1:] if not re.fullmatch(r"-[A-Za-z0-9]+", word)]
        return all(re.fullmatch(r"/[\w.+/-]*", word) and inside(word, folder) for word in words) and all(
            any(word.startswith("/") for word in part) for part in parts)
    match = re.fullmatch(r"\s*(\S+)/box <<'(?P<end>\w+)'\n((?:(?!(?P=end)\n)[^\n]*\n)*)(?P=end)\s*", command)
    # Only plain characters and no "..": the shell would run a $(...) in the path before it reaches the box.
    return bool(match) and bool(re.fullmatch(r"/[\w.+/-]+", match[1])) and ".." not in match[1] and os.path.realpath(match[1]) == os.path.realpath(folder)


def agy(text, folders, sealed, price, opened):
    """Antigravity: the output of `--output-format stream-json`. It reports tokens but no price. A tool step comes in several updates."""
    outside, models, answer, usage, seen, largest = [], set(), "", Counter(), set(), 0  # until the result tells the total, it is the sum of the steps
    for event in _events(text):
        if event.get("event") == "init":
            models.add(event["init"].get("model"))
        if event.get("event") == "result":
            result = event["result"]
            usage = result.get("usage") or usage
            answer = result.get("response") or "" if result.get("status") == "SUCCESS" else ""
        step = event.get("step_update") or {}
        now = step.get("usage") or {}
        if isinstance(usage, Counter):
            usage.update({key: value or 0 for key, value in now.items()})
        largest = max(largest, (now.get("input_tokens") or 0) + (now.get("cache_read_tokens") or 0))
        if step.get("step_type") != "tool":
            continue
        tool = step.get("tool_name") or ""
        seen.add(step.get("step_index"))
        # The vendor's own servers do these, so the seal cannot stop them.
        wrong = [tool] if re.search(r"web|url|browser|subagent", tool, re.I) else []
        for name, value in _strings((step.get("tool_info") or {}).get("parameters") or {}):
            if name == "CommandLine":
                if wandered(value, opened, folders[0]):
                    wrong.append(value)
            elif name.endswith(("Path", "Paths", "Directory", "File", "Cwd", "Uri")) and value and not searchable(
                    _absolute(re.sub(r"^file://", "", value), folders), folders):
                wrong.append(value)
        outside += [note for note in ("%s %s" % (tool, value[:200]) for value in wrong) if note not in outside]
    cost, cached = None, usage.get("cache_read_tokens") or 0  # not part of input_tokens: in 62 recorded runs of 2026-12-27 it was often the larger of the two
    if price and usage:
        cost = (usage["input_tokens"] * price["input_tokens"] + cached * price["cache_read_input_tokens"] + usage["output_tokens"] * price["output_tokens"]) / 1e6
    return dict(answer=answer, outside=outside, models=sorted(filter(None, models)), usd=cost, tokens=dict(usage), largest_context=largest or None,
                summarised=None, calls=len(seen), processed=usage["input_tokens"] + cached + usage["output_tokens"] if usage else None, seconds=None)


def _strings(value, name=""):
    """Every text in nested parameters, with the name it stands under."""
    if isinstance(value, str):
        yield name, value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield from _strings(item, key)
    elif isinstance(value, list):
        for item in value:
            yield from _strings(item, name)


def plain(text, folders, sealed, price, opened):
    """Any other tool: its output is the answer. Nothing can be checked afterwards, so only the seal protects the run."""
    return dict(answer=text, outside=[], models=[], usd=None, tokens={}, largest_context=None, summarised=None, calls=None, processed=None, seconds=None)


READERS = dict(claude=claude, agy=agy, plain=plain)
PRICED = dict(claude=("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens"),
              agy=("input_tokens", "cache_read_input_tokens", "output_tokens"))  # what `price` must hold


def cost_so_far(kind, text, folder, price, sealed=True):
    """What a run that broke off had cost by then, or None. Its last line may be cut off, so what is no JSON object is left out."""
    lines = []
    for line in text.splitlines():
        try:
            if isinstance(json.loads(line), dict):
                lines.append(line)
        except ValueError:
            pass
    try:
        usd = READERS[kind]("\n".join(lines), [str(folder)], sealed, price, ())["usd"]
        return usd if is_amount(usd) else None
    except (ValueError, KeyError, TypeError, AttributeError):
        return None


def is_amount(usd):
    return isinstance(usd, (int, float)) and not isinstance(usd, bool) and 0 <= usd < float("inf")


def read_record(kind, text, folder, sealed=True, price=None, scratch=None, opened=()):
    if kind not in READERS:
        raise ValueError("unknown record kind: %s" % kind)
    if kind != "claude" and not sealed:
        raise ValueError("only Claude Code's transcripts can be checked for a run that was not sealed")
    record = READERS[kind](text, [str(folder)] + ([str(scratch)] if scratch else []), sealed, price, opened)
    if not isinstance(record["answer"], str):
        raise ValueError("the answer in the record is not a text")
    if record["usd"] is not None and not is_amount(record["usd"]):
        raise ValueError("the cost in the record is not an amount: %r" % record["usd"])
    return record
