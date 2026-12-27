"""Shared helpers: errors, files, Git and the JSON answers that models give."""
import json
import os
import re
import subprocess
from pathlib import Path


class TrialError(Exception):
    """The trial must not go on. The message says what to put right."""


def read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise TrialError("missing file: %s" % path) from None
    except json.JSONDecodeError as error:
        raise TrialError("%s is not valid JSON: %s" % (path, error)) from None


def write_json(path, value):
    """Write whole or not at all, so that an interrupted run leaves the last good state."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    part.write_text(json.dumps(value, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(part, path)


CLEAN_GIT = dict(GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_SYSTEM="/dev/null", GIT_AUTHOR_NAME="author", GIT_AUTHOR_EMAIL="author@example.invalid",
                 GIT_COMMITTER_NAME="author", GIT_COMMITTER_EMAIL="author@example.invalid", GIT_AUTHOR_DATE="2000-01-01T00:00:00Z",
                 GIT_COMMITTER_DATE="2000-01-01T00:00:00Z", GIT_TERMINAL_PROMPT="0")


def git(folder, *arguments, env=None, text=True):
    result = subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "-c", "core.autocrlf=false", "-c", "gc.auto=0", *arguments], cwd=folder,
                            env={**os.environ, **CLEAN_GIT, **(env or {})}, capture_output=True)
    if result.returncode:
        raise TrialError("git %s failed in %s: %s" % (" ".join(arguments[:3]), folder, result.stderr.decode(errors="replace").strip()[:400]))
    return result.stdout.decode("utf-8", "replace") if text else result.stdout


def last_json(text):
    """The last fenced JSON block of a model's answer, or the whole answer when it is bare JSON."""
    blocks = re.findall(r"^```json[ \t]*\n(.*?)^```[ \t]*$", text, re.S | re.M)
    try:
        return json.loads(blocks[-1] if blocks else text)
    except json.JSONDecodeError as error:
        raise ValueError("the answer holds no valid JSON block: %s" % error) from None


def clone_folder(source, target):
    """Copy a folder. On macOS the copy shares disk blocks until one side changes, so it is quick and small."""
    if Path(target).exists():
        raise TrialError("already exists: %s" % target)
    Path(target).parent.mkdir(parents=True, exist_ok=True)
    if subprocess.run(["cp", "-cR", str(source), str(target)], capture_output=True).returncode:
        subprocess.run(["rm", "-rf", str(target)], check=True)  # a half-made copy of ours: the check above saw no such folder
        subprocess.run(["cp", "-R", str(source), str(target)], check=True)
