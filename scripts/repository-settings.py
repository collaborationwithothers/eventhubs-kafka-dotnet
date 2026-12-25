#!/usr/bin/env python3
"""Read and check the settings that name this repository and its two accounts.

The factory scripts load this file by path and call `load`. The settings are in
`repository.json` beside it. A missing or malformed file ends the process with
exit 2, so no script falls back to another repository's name or accounts. Run
directly, this script only checks the file.
"""

import json
from pathlib import Path
import re
import sys


SETTINGS_FILE = Path(__file__).resolve().with_name("repository.json")
KEYS = ("agent_login", "owner_login", "repository")
REPOSITORY = re.compile(r"[A-Za-z0-9._-]+/[A-Za-z0-9._-]+")
# Lowercase only: the scripts compare a login with a lowercased comment author.
LOGIN = re.compile(r"[a-z0-9_-]+(\[bot\])?")


def matches(pattern, value):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def read_settings():
    """Return the settings, or raise ValueError with the reason to report."""
    try:
        text = SETTINGS_FILE.read_bytes().decode("utf-8")
    except FileNotFoundError:
        raise ValueError("file is missing") from None
    except (OSError, UnicodeDecodeError):
        raise ValueError("file cannot be read") from None
    try:
        settings = json.loads(text)
    except (ValueError, RecursionError):
        raise ValueError("file is not valid JSON") from None
    if not isinstance(settings, dict) or set(settings) != set(KEYS):
        raise ValueError("expected exactly the keys " + ", ".join(KEYS))
    repository = settings["repository"]
    if not matches(REPOSITORY, repository) or {".", ".."} & set(repository.split("/")):
        raise ValueError("repository must be OWNER/NAME")
    for key in ("owner_login", "agent_login"):
        if not matches(LOGIN, settings[key]):
            raise ValueError(f"{key} must be a lowercase GitHub login")
    return settings


def load():
    """Return the checked settings, or print one error line and exit 2."""
    try:
        return read_settings()
    except ValueError as reason:
        print(f"repository-settings: error: scripts/repository.json: {reason}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    load()
