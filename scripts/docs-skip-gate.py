#!/usr/bin/env python3
"""Classify a workflow event as documentation-only from its committed diff."""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys


PREFIX = "docs-skip-gate: "
SHA = re.compile(r"[0-9a-f]{40}\Z")
RAW = re.compile(rb":([0-7]{6}) ([0-7]{6}) ([0-9a-f]{4,40}) ([0-9a-f]{4,40}) ([A-Z])\Z")
REGULAR_MODES = {"000000", "100644", "100755"}
ROOT_DOCS = {"AGENTS.md", "CLAUDE.md", "CONTEXT.md", "README.md"}


class EventError(Exception):
    """The event payload or its binding to the checkout is invalid."""


class GitError(Exception):
    """A required git operation could not be resolved."""


class GateParser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, f"{PREFIX}error: {message}\n")


def git(repo, *args, check=True):
    command = ["git", *args]
    result = subprocess.run(command, cwd=repo, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if check and result.returncode:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise GitError(f"git {' '.join(args)} failed: {detail or result.returncode}")
    return result


def commit(repo, name, check=True):
    result = git(repo, "rev-parse", "--verify", f"{name}^{{commit}}", check=check)
    if result.returncode:
        return None
    value = result.stdout.decode("ascii", errors="replace").strip()
    if not SHA.fullmatch(value):
        raise GitError(f"git rev-parse returned an invalid commit for {name}")
    return value


def sha_field(value, name):
    if not isinstance(value, str) or not SHA.fullmatch(value):
        raise EventError(f"{name} must be a lowercase 40-hex SHA")
    return value


def object_field(value, name):
    if not isinstance(value, dict):
        raise EventError(f"{name} must be an object")
    return value


def payload():
    path = os.environ.get("GITHUB_EVENT_PATH")
    if not path:
        raise EventError("GITHUB_EVENT_PATH is required")
    try:
        value = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as error:
        raise EventError(f"cannot read GITHUB_EVENT_PATH: {error}") from error
    return object_field(value, "event payload")


def head_commit(repo, expected):
    actual = commit(repo, "HEAD")
    if actual != expected:
        raise EventError("event head SHA does not match HEAD")
    return actual


def diff_range(repo, event):
    if event == "pull_request":
        pr = object_field(payload().get("pull_request"), "pull_request")
        head = sha_field(object_field(pr.get("head"), "pull_request.head").get("sha"), "pull_request.head.sha")
        base = object_field(pr.get("base"), "pull_request.base")
        base_sha = sha_field(base.get("sha"), "pull_request.base.sha")
        base_ref = base.get("ref")
        if not isinstance(base_ref, str) or not base_ref:
            raise EventError("pull_request.base.ref must be a non-empty string")
        head_commit(repo, head)
        base_commit = commit(repo, "refs/remotes/origin/main", check=False) if base_ref == "main" else None
        if base_commit is None:
            base_commit = commit(repo, base_sha)
        merge_base = git(repo, "merge-base", base_commit, head).stdout.decode("ascii").strip()
        if not SHA.fullmatch(merge_base):
            raise GitError("git merge-base returned an invalid commit")
        return merge_base, head

    data = payload()
    head = sha_field(os.environ.get("GITHUB_SHA"), "GITHUB_SHA")
    head_commit(repo, head)
    if event == "merge_group":
        group = data.get("merge_group")
        if group is not None:
            group = object_field(group, "merge_group")
            if "head_sha" in group and sha_field(group["head_sha"], "merge_group.head_sha") != head:
                raise EventError("merge_group.head_sha does not match GITHUB_SHA")
        parents = git(repo, "rev-list", "--parents", "-n", "1", head).stdout.decode("ascii").split()
        if len(parents) != 3 or parents[0] != head or not all(SHA.fullmatch(part) for part in parents):
            raise GitError("merge group head must have exactly two parents")
        return parents[1], head

    if event == "push":
        before = data.get("before")
        after = data.get("after")
        if (data.get("ref") != "refs/heads/main" or data.get("created") or data.get("deleted")
                or data.get("forced") or not isinstance(after, str) or not SHA.fullmatch(after)
                or after != head or not isinstance(before, str) or not SHA.fullmatch(before)
                or before == "0" * 40 or before == head):
            return None
        if commit(repo, before, check=False) is None:
            return None
        if git(repo, "merge-base", "--is-ancestor", before, head, check=False).returncode:
            return None
        return before, head
    raise EventError(f"unsupported event: {event}")


def valid_path(path):
    return bool(path and not path.startswith("/") and not path.endswith("/")
                and "\\" not in path and "//" not in path
                and all(part not in (".", "..") for part in path.split("/")))


def is_allowlisted_doc(path):
    return path in ROOT_DOCS or (path.startswith("docs/") and path.endswith(".md")
                                 and not path.startswith("docs/operations/workflows/"))


def classify_diff(repo, start, end):
    raw = git(repo, "-c", "core.quotePath=false", "diff", "--raw", "--no-renames",
              "--no-ext-diff", "-z", start, end).stdout
    if not raw:
        return False, "empty_diff", 0
    fields = raw.split(b"\0")
    if fields[-1] != b"" or len(fields) % 2 != 1:
        raise GitError("malformed raw diff")
    count = 0
    for index in range(0, len(fields) - 1, 2):
        match = RAW.fullmatch(fields[index])
        if match is None:
            raise GitError("malformed raw diff entry")
        count += 1
        old_mode, new_mode, _, _, status = match.groups()
        if old_mode.decode("ascii") not in REGULAR_MODES or new_mode.decode("ascii") not in REGULAR_MODES:
            return False, "non_regular_file_mode", count
        if status not in (b"A", b"M", b"D", b"T"):
            return False, "non_doc_path", count
        try:
            path = fields[index + 1].decode("utf-8")
        except UnicodeDecodeError:
            return False, "non_doc_path", count
        if not valid_path(path) or not is_allowlisted_doc(path):
            return False, "non_doc_path", count
    return True, "", count


def append(path, line):
    if path is not None:
        with open(path, "a", encoding="utf-8") as stream:
            stream.write(line + "\n")


def main():
    parser = GateParser(description=__doc__)
    parser.add_argument("--repo", default=".")
    parser.add_argument("--github-output")
    parser.add_argument("--step-summary")
    args = parser.parse_args()
    event = os.environ.get("GITHUB_EVENT_NAME")
    try:
        if event not in ("pull_request", "merge_group", "push", "workflow_dispatch"):
            raise EventError(f"unsupported event: {event or '<unset>'}")
        if event == "workflow_dispatch":
            skip, reason, count = False, "workflow_dispatch", 0
        else:
            commits = diff_range(args.repo, event)
            skip, reason, count = (False, "ambiguous_push", 0) if commits is None else classify_diff(args.repo, *commits)
        append(args.github_output, f"docs_only={str(skip).lower()}")
        if skip:
            print(f"{PREFIX}SKIP docs_only=true event={event} files={count}")
            append(args.step_summary, f"Docs skip gate: skipped heavy verification for {event} ({count} files).")
        else:
            print(f"{PREFIX}RUN docs_only=false event={event} reason={reason}")
            append(args.step_summary, f"Docs skip gate: running heavy verification for {event} ({reason}).")
        return 0
    except EventError as error:
        print(f"{PREFIX}error: {error}", file=sys.stderr)
        return 2
    except (GitError, OSError) as error:
        print(f"{PREFIX}error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
