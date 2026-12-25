#!/usr/bin/env python3
"""Read bounded GitHub issue evidence and refresh an external snapshot."""

import argparse
from dataclasses import dataclass
from datetime import datetime
import fcntl
from functools import cached_property
import json
import os
from pathlib import Path
import re
import runpy
import stat
import subprocess
import sys
import tempfile
from uuid import uuid4


SETTINGS = runpy.run_path(str(Path(__file__).resolve().with_name("repository-settings.py")))["load"]()
REPOSITORY = SETTINGS["repository"]
OWNER_LOGIN = SETTINGS["owner_login"]
API = f"repos/{REPOSITORY}/issues"
API_URL = f"https://api.github.com/repos/{REPOSITORY}"
WEB_URL = f"https://github.com/{REPOSITORY}"
ROLES = ("planning", "plan-check", "implementation", "control")
MAX_PAGES = 100
PAGE_SIZE = 100
MAX_PARENTS = 20
MAX_LINKS = 100
TRUSTED_ASSOCIATIONS = {"OWNER", "MEMBER", "COLLABORATOR"}
TRUST_VALUES = {"trusted", "untrusted", "review-input"}
CONFIRM_MARKER = "Confirmation: thumbs-up required"
CONTROL_MARKERS = {
    "Engineering choice: decided by the control session": "control-decision",
    "Check cap extension: decided by the control session": "check-cap-extension",
    "Plan approval: decided by the control session": "control-plan-approval",
}
APPROVAL_KINDS = {"approval", "control-plan-approval"}
REPLAY_KINDS = {"decision", *APPROVAL_KINDS}
AUTHORITY_KINDS = {*REPLAY_KINDS, *CONTROL_MARKERS.values()}
CONTINUATION_EXCLUSIONS = {*REPLAY_KINDS, "plan", "plan-check"}
NOTICE = "Evidence only. The session decides authority, adoption, approval and candidate selection."
COMMENT_LINK = re.compile(fr"(?<![\w/=?&%#]){re.escape(WEB_URL)}/issues/([1-9][0-9]*)#issuecomment-([1-9][0-9]*)(?![\w/#?&=%-])")
ISSUE_URL = re.compile(fr"{re.escape(API_URL)}/issues/([1-9][0-9]*)")
MARKDOWN_LINK = re.compile(r"\[([^\]\n]+)\]\(([^\s)]+)\)")
REVISIONS = re.compile(r"\bR[0-9]+\b")
COMMIT_SHAS = re.compile(r"\b[0-9a-fA-F]{40}\b")
TOOL = re.compile(r"\b(?:Codex|Claude Code)\b", re.IGNORECASE)
TIMESTAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z")


class InvalidInput(Exception):
    """A caller argument, declaration, or existing snapshot is invalid."""


class IncompleteRead(Exception):
    """The required source data or snapshot write was incomplete."""


class MissingLink(IncompleteRead):
    """A direct linked-comment lookup returned HTTP 404."""


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise InvalidInput


def require(condition):
    if not condition:
        raise ValueError


def identifier(value):
    require(type(value) is int and value > 0)
    return value


def cli_id(value):
    require(re.fullmatch(r"[0-9]+", value) is not None)
    return identifier(int(value))


def timestamp(value):
    require(isinstance(value, str) and TIMESTAMP.fullmatch(value) is not None)
    return datetime.fromisoformat(value[:-1] + "+00:00")


def object_fields(value, keys=None):
    require(isinstance(value, dict) and (keys is None or value.keys() == keys))
    return value


def array(value):
    require(isinstance(value, list))
    return value


def optional_string(value):
    require(value is None or isinstance(value, str))
    return value


def json_object(pairs):
    value = dict(pairs)
    require(len(value) == len(pairs))
    return value


def invalid_constant(_):
    raise ValueError


def deserialize(data):
    return json.loads(data, object_pairs_hook=json_object, parse_constant=invalid_constant)


def unique(values):
    return list(dict.fromkeys(values))


def author(value):
    value = {} if value is None else object_fields(value)
    user_id = value.get("id")
    return {
        "login": optional_string(value.get("login")),
        "id": None if user_id is None else identifier(user_id),
        "type": optional_string(value.get("type")),
    }


def author_metadata(row):
    user = author(row.get("user"))
    association = optional_string(row.get("author_association"))
    if user["id"] == 199175422 and user["type"] == "Bot":
        trust = "review-input"
    elif association in TRUSTED_ASSOCIATIONS and all(user.values()):
        trust = "trusted"
    else:
        trust = "untrusted"
    return {"user": user, "author_association": association, "trust": trust}


def issue_record(number, value):
    row = object_fields(value)
    require(identifier(row["number"]) == number)
    identity = {
        "url": f"{API_URL}/issues/{number}",
        "repository_url": API_URL,
        "html_url": f"{WEB_URL}/issues/{number}",
    }
    supplied = [key for key in identity if row.get(key) is not None]
    require(supplied and all(row[key] == identity[key] for key in supplied))
    timestamp(row["updated_at"])
    return {
        "number": number, "updated_at": row["updated_at"], **author_metadata(row),
        "body": optional_string(row["body"]), "html_url": optional_string(row.get("html_url")),
    }


@dataclass(frozen=True)
class Comment:
    metadata: dict
    body: str | None

    @property
    def id(self):
        return self.metadata["id"]

    @property
    def issue(self):
        return self.metadata["issue"]

    @property
    def trusted(self):
        return self.metadata["trust"] == "trusted"

    @cached_property
    def lines(self):
        return (self.body or "").splitlines()

    @cached_property
    def heading(self):
        return next((line.strip() for line in self.lines if line.strip()), "")

    @cached_property
    def kinds(self):
        if not self.trusted:
            return frozenset()
        heading = self.heading
        matched = set()
        for marker, kind in (("## Decision", "decision"), ("## Approval", "approval"), ("## Plan check", "plan-check")):
            if heading.startswith(marker):
                matched.add(kind)
        if heading.endswith("contract-grade plan") or "implementation-grade plan" in heading:
            matched.add("plan")
        if heading.startswith("## Control action"):
            matched.update(kind for marker, kind in CONTROL_MARKERS.items() if marker in self.lines)
        if any(TOOL.search(line) for line in self.lines):
            matched.add("tool")
        return frozenset(matched)

    @cached_property
    def links(self):
        return tuple(unique(match.group() for match in COMMENT_LINK.finditer(self.body or "")))

    def candidate(self, kind):
        plan_links = [
            target for label, target in MARKDOWN_LINK.findall(self.body or "")
            if (COMMENT_LINK.fullmatch(target) or target.startswith(f"{WEB_URL}/blob/"))
            and re.search(r"\bplan\b", label, re.IGNORECASE)
            and not re.search(r"\bcheck\b", label, re.IGNORECASE)
        ]
        return {
            "issue": self.issue, "id": self.id, "kind": kind, "heading": self.heading,
            "html_url": self.metadata["html_url"], "plan_links": unique(plan_links),
            "revisions": unique(REVISIONS.findall(self.body or "")),
            "commit_shas": unique(COMMIT_SHAS.findall(self.body or "")),
            "tool_lines": [line for line in self.lines if TOOL.search(line)],
            "comment_links": list(self.links),
        }

    def read(self, reason):
        return {"issue": self.issue, "id": self.id, "reason": reason, "body": self.body,
                "html_url": self.metadata["html_url"]}


def comment_record(issue, value, comment_id=None):
    row = object_fields(value)
    row_id = identifier(row["id"])
    require(comment_id is None or row_id == comment_id)
    issue_url = row.get("issue_url")
    html_url = optional_string(row.get("html_url"))
    api_comment_url = row.get("url")
    require(issue_url is not None or html_url is not None or (comment_id is None and api_comment_url is not None))
    if issue_url is not None:
        match = ISSUE_URL.fullmatch(issue_url) if isinstance(issue_url, str) else None
        require(match is not None and int(match[1]) == issue)
    if html_url is not None:
        require(html_url == f"{WEB_URL}/issues/{issue}#issuecomment-{row_id}")
    if api_comment_url is not None:
        require(api_comment_url == f"{API_URL}/issues/comments/{row_id}")
    for key in ("created_at", "updated_at"):
        timestamp(row[key])
    return Comment({
        "issue": issue, "id": row_id, "created_at": row["created_at"], "updated_at": row["updated_at"],
        **author_metadata(row), "html_url": html_url,
    }, optional_string(row["body"]))


def event_record(issue, value):
    row = object_fields(value)
    event_id = identifier(row["id"])
    timestamp(row["created_at"])
    kind = row["event"]
    require(isinstance(kind, str) and kind)
    if kind not in ("labeled", "unlabeled"):
        return event_id, None
    label = object_fields(row["label"])["name"]
    require(isinstance(label, str) and label)
    return event_id, {
        "issue": issue, "id": event_id, "event": kind, "created_at": row["created_at"],
        "actor": None if row.get("actor") is None else author(row["actor"]), "label": label,
    }


def gh_json(route, linked=False):
    result = subprocess.run(["gh", "api", route], capture_output=True, timeout=60)
    if result.returncode != 0:
        if linked and re.search(rb"(?m)^gh: [^\r\n]* \(HTTP 404\)\r?$", result.stderr):
            raise MissingLink
        raise IncompleteRead
    return deserialize(result.stdout.decode("utf-8"))


def pages(route):
    for page in range(1, MAX_PAGES + 1):
        rows = array(gh_json(f"{route}?per_page={PAGE_SIZE}&page={page}"))
        require(len(rows) <= PAGE_SIZE)
        yield from rows
        if len(rows) < PAGE_SIZE:
            return
    raise IncompleteRead


def ordered(row):
    return timestamp(row["created_at"]), row["id"]


def confirmation(comment):
    needed = CONFIRM_MARKER in (line.strip() for line in comment.lines)
    earliest = None
    if needed:
        edited = timestamp(comment.metadata["updated_at"])
        for raw in pages(f"{API}/comments/{comment.id}/reactions"):
            row = object_fields(raw)
            reaction_id = identifier(row["id"])
            user = author(row.get("user"))
            created = row.get("created_at")
            time = None if created is None else timestamp(created)
            if (row.get("content") == "+1" and (user["login"] or "").lower() == OWNER_LOGIN
                    and time is not None and time >= edited):
                choice = (time, reaction_id, created)
                if earliest is None or choice < earliest:
                    earliest = choice
    status = "not-requested"
    if needed:
        status = "confirmed" if earliest else "unconfirmed"
    return {
        "id": comment.id, "required": needed, "status": status,
        "reaction_id": earliest[1] if earliest else None,
        "reaction_created_at": earliest[2] if earliest else None,
    }


class Evidence:
    def __init__(self, numbers):
        self.issue_numbers = set(numbers)
        self.issues = [issue_record(number, gh_json(f"{API}/{number}")) for number in numbers]
        self.comments = {}
        self.events = []
        self.links = {}
        self.linked = set()
        self.deleted_links = {}
        for number in numbers:
            for value in pages(f"{API}/{number}/comments"):
                comment = comment_record(number, value)
                require(comment.id not in self.comments)
                self.comments[comment.id] = comment
            event_ids = set()
            for value in pages(f"{API}/{number}/events"):
                event_id, event = event_record(number, value)
                require(event_id not in event_ids)
                event_ids.add(event_id)
                if event is not None:
                    self.events.append(event)

    def add_link(self, comment_id, issue):
        if comment_id in self.links:
            require(self.links[comment_id] == issue)
        self.links[comment_id] = issue
        if len(self.links) > MAX_LINKS:
            raise IncompleteRead

    def add_links(self, comment):
        for url in comment.links:
            match = COMMENT_LINK.fullmatch(url)
            self.add_link(int(match[2]), int(match[1]))

    def read_links(self, old, retained, adopted):
        old_meta = by_id(old["report"]["comments"]) if old else {}
        old_links = previous_links(old)
        for comment_id in retained:
            previous = old_meta.get(comment_id)
            if previous is not None and comment_id in old_links:
                self.add_link(comment_id, previous["issue"])

        examined = set()
        expanded = set()
        while True:
            for comment_id in adopted - expanded:
                comment = self.comments.get(comment_id)
                if comment is not None and comment.kinds & AUTHORITY_KINDS:
                    self.add_links(comment)
                    expanded.add(comment_id)
            pending = self.links.keys() - examined
            if not pending:
                return
            for comment_id in sorted(pending):
                issue = self.links[comment_id]
                examined.add(comment_id)
                if comment_id in self.comments:
                    require(self.comments[comment_id].issue == issue)
                    continue
                try:
                    value = gh_json(f"{API}/comments/{comment_id}", linked=True)
                except MissingLink:
                    previous = old_meta.get(comment_id)
                    previous_issue = previous["issue"] if previous else old_links.get(comment_id)
                    if previous_issue is None:
                        raise
                    require(previous_issue == issue)
                    if previous is not None:
                        self.deleted_links[comment_id] = issue
                    continue
                # A linked lookup cannot supply a missing member of a complete issue page set.
                require(issue not in self.issue_numbers)
                self.comments[comment_id] = comment_record(issue, value, comment_id)
                self.linked.add(comment_id)


def by_id(items):
    return {row["id"]: row for row in items}


def previous_links(snapshot):
    if snapshot is None:
        return {}
    in_scope = {snapshot["issue"], *snapshot["parents"]}
    adopted = set(snapshot["linked_decision_ids"])
    report = snapshot["report"]
    links = {row["id"]: row["issue"] for row in report["comments"] if row["issue"] not in in_scope}
    # A complete snapshot accounts for these links even after their targets are deleted.
    for candidate in report["candidates"]:
        if candidate["issue"] in in_scope or candidate["id"] in adopted:
            for url in candidate["comment_links"]:
                match = COMMENT_LINK.fullmatch(url)
                if match is not None:
                    comment_id, issue = int(match[2]), int(match[1])
                    require(links.setdefault(comment_id, issue) == issue)
    return links

def continuation(comments, role):
    if role not in ("planning", "implementation"):
        return None
    return max(
        (comment for comment in comments if comment.trusted and not comment.kinds & CONTINUATION_EXCLUSIONS),
        key=lambda comment: ordered(comment.metadata),
        default=None,
    )


DECLARATIONS = ("read_comment_ids", "authority_comment_ids", "linked_decision_ids")


def declarations(requested, old, evidence):
    stored = {}
    for key in DECLARATIONS:
        previous = set(old[key]) if old else set()
        allowed = set()
        for comment_id in previous | requested[key]:
            comment = evidence.comments.get(comment_id)
            if (comment is not None and comment.trusted
                    and (key == "read_comment_ids" or comment.kinds & AUTHORITY_KINDS)):
                allowed.add(comment_id)
            elif comment_id not in previous:
                if comment_id in evidence.deleted_links:
                    raise IncompleteRead
                raise InvalidInput
        stored[key] = sorted(allowed)
    return stored


def current_edits(old, evidence, old_reads):
    if not old:
        return set()
    result = set()
    for previous in old["report"]["comments"]:
        current = evidence.comments.get(previous["id"])
        if current is None or not current.trusted:
            continue
        body_was_read = current.id in old_reads
        if (previous["updated_at"] != current.metadata["updated_at"]
                or (body_was_read and old_reads[current.id] != current.body)):
            result.add(current.id)
    return result


def collect_reads(evidence, stored, old, role, newest, edited_comments):
    reads = []
    for issue in evidence.issues:
        reads.append({"issue": issue["number"], "id": None, "reason": "issue", "body": issue["body"],
                      "html_url": issue["html_url"]})
    prior_authority = set()
    if old:
        prior_authority = set(old["authority_comment_ids"]) | set(old["linked_decision_ids"])
    authority = set(stored["authority_comment_ids"]) | set(stored["linked_decision_ids"])
    selected = set(stored["read_comment_ids"]) | authority
    reread = bool(prior_authority - authority)
    edited = edited_comments & prior_authority
    for comment in sorted(evidence.comments.values(), key=lambda item: ordered(item.metadata)):
        if not comment.trusted:
            continue
        kinds = comment.kinds
        linked = comment.id in evidence.linked
        tool_read = (role == "implementation" and not linked and "tool" in kinds
                     and not kinds & {"plan", "plan-check"})
        if comment.id in edited:
            reason = "edited-authority"
        elif reread and (kinds & REPLAY_KINDS or comment.id in stored["linked_decision_ids"]):
            reason = "authority-replay"
        elif not linked and kinds & AUTHORITY_KINDS:
            reason = "authority-candidate"
        elif comment.id in selected or tool_read:
            reason = "selected"
        elif comment is newest:
            reason = "continuation"
        elif linked and kinds & AUTHORITY_KINDS:
            reason = "linked-candidate"
        else:
            continue
        reads.append(comment.read(reason))
    return reads, reread


def compare(old, report, deleted_links, edited_comments):
    if old is None:
        return []
    before = old["report"]
    found = set()

    def changed(kind, issue, record_id=None):
        found.add((issue, record_id or 0, kind))

    old_issues = {row["number"]: row for row in before["issues"]}
    new_issues = {row["number"]: row for row in report["issues"]}
    for issue in new_issues.keys() - old_issues.keys():
        changed("parent-added", issue)
    for issue in old_issues.keys() - new_issues.keys():
        changed("parent-removed", issue)
    common_issues = new_issues.keys() & old_issues.keys()
    for issue in common_issues:
        if old_issues[issue] != new_issues[issue]:
            changed("issue-edited", issue)
        if old_issues[issue]["trust"] != new_issues[issue]["trust"]:
            changed("trust-changed", issue)

    old_comments = by_id(before["comments"])
    new_comments = by_id(report["comments"])
    for record_id, issue in deleted_links.items():
        changed("linked-deleted", issue, record_id)
    for record_id in old_comments.keys() - new_comments.keys():
        issue = old_comments[record_id]["issue"]
        if issue in common_issues:
            changed("comment-deleted", issue, record_id)
    for record_id in new_comments.keys() - old_comments.keys():
        changed("comment-added", new_comments[record_id]["issue"], record_id)
    for record_id in new_comments.keys() & old_comments.keys():
        current = new_comments[record_id]
        previous = old_comments[record_id]
        require(current["issue"] == previous["issue"])
        issue = current["issue"]
        if current["trust"] != previous["trust"]:
            changed("trust-changed", issue, record_id)
        if current["updated_at"] != previous["updated_at"] or record_id in edited_comments:
            changed("comment-edited" if issue in common_issues else "linked-edited", issue, record_id)

    old_events = {(row["issue"], row["id"]): row for row in before["events"]}
    new_events = {(row["issue"], row["id"]): row for row in report["events"]}
    for key in old_events.keys() | new_events.keys():
        if old_events.get(key) != new_events.get(key):
            if key in old_events and key[0] in common_issues:
                changed("event-deleted", *key)
            if key in new_events:
                changed("event-added", *key)
    previous_reactions = by_id(before["confirmations"])
    for current in report["confirmations"]:
        record_id = current["id"]
        if record_id in previous_reactions and previous_reactions[record_id] != current:
            changed("reaction-changed", new_comments[record_id]["issue"], record_id)

    return [{"kind": kind, "issue": issue, "id": record_id or None}
            for issue, record_id, kind in sorted(found)]


def collect(issue, role, parents, requested, old, path):
    evidence = Evidence([issue, *parents])
    newest = continuation((comment for comment in evidence.comments.values() if comment.issue == issue), role)
    for comment in evidence.comments.values():
        if comment.kinds or comment is newest:
            evidence.add_links(comment)
    retained = set()
    adopted = set()
    old_reads = {}
    if old:
        old_reads = {row["id"]: row["body"] for row in old["report"]["reads"] if row["id"] is not None}
        retained.update(*(old[key] for key in DECLARATIONS))
        adopted.update(old["linked_decision_ids"])
        old_scope = {old["issue"], *old["parents"]}
        # Refresh linked authority that entered the read set, even if its referring text changed.
        retained.update(
            row["id"] for row in old["report"]["candidates"]
            if row["issue"] not in old_scope and row["id"] in old_reads and row["kind"] in AUTHORITY_KINDS
        )
    evidence.read_links(old, retained, adopted | requested["linked_decision_ids"])
    stored = declarations(requested, old, evidence)
    edited_comments = current_edits(old, evidence, old_reads)
    reads, reread = collect_reads(evidence, stored, old, role, newest, edited_comments)
    candidates = []
    confirmations = []
    comments = sorted(evidence.comments.values(), key=lambda item: ordered(item.metadata))
    for comment in comments:
        kinds = comment.kinds | {"continuation"} if comment is newest else comment.kinds
        candidates.extend(comment.candidate(kind) for kind in sorted(kinds))
        if kinds:
            confirmations.append(confirmation(comment))
    report = {
        "version": 1, "complete": True, "repository": REPOSITORY, "issue": issue, "role": role,
        "snapshot": str(path), "issues": evidence.issues, "comments": [item.metadata for item in comments],
        "events": sorted(evidence.events, key=ordered), "candidates": candidates, "reads": reads,
        "confirmations": confirmations, "changes": [], "reread_authority": reread, "notice": NOTICE,
    }
    report["changes"] = compare(old, report, evidence.deleted_links, edited_comments)
    return {
        "version": 1, "repository": REPOSITORY, "issue": issue, "role": role,
        "parents": parents, **stored, "report": report,
    }


REPORT_KEYS = {
    "version", "complete", "repository", "issue", "role", "snapshot", "issues", "comments", "events",
    "candidates", "reads", "confirmations", "changes", "reread_authority", "notice",
}
ISSUE_FIELDS = {"number", "updated_at", "user", "author_association", "trust", "body", "html_url"}
COMMENT_FIELDS = {"issue", "id", "created_at", "updated_at", "user", "author_association", "trust", "html_url"}
EVENT_FIELDS = {"issue", "id", "event", "created_at", "actor", "label"}
CANDIDATE_FIELDS = {
    "issue", "id", "kind", "heading", "html_url", "plan_links", "revisions", "commit_shas",
    "tool_lines", "comment_links",
}
READ_FIELDS = {"issue", "id", "reason", "body", "html_url"}
CONFIRMATION_FIELDS = {"id", "required", "status", "reaction_id", "reaction_created_at"}
CHANGE_FIELDS = {"kind", "issue", "id"}
CANDIDATE_KINDS = {*AUTHORITY_KINDS, "plan", "plan-check", "tool", "continuation"}
READ_REASONS = {
    "issue", "authority-candidate", "selected", "continuation",
    "edited-authority", "authority-replay", "linked-candidate",
}
CHANGE_KINDS = {
    "issue-edited", "comment-added", "comment-edited", "comment-deleted", "trust-changed",
    "event-added", "event-deleted", "reaction-changed", "parent-added", "parent-removed",
    "linked-edited", "linked-deleted",
}


def id_array(values):
    values = [identifier(value) for value in array(values)]
    require(len(values) == len(set(values)))
    return values


def validate_metadata(row):
    object_fields(row["user"], {"login", "id", "type"})
    require(all(row[key] == value for key, value in author_metadata(row).items()))
    optional_string(row["html_url"])


def validate_report(report, snapshot, path):
    object_fields(report, REPORT_KEYS)
    require(type(report["version"]) is int and report["version"] == 1 and report["complete"] is True)
    require(report["repository"] == REPOSITORY and report["snapshot"] == str(path))
    require(type(report["issue"]) is int and report["issue"] == snapshot["issue"] and report["role"] == snapshot["role"])
    require(report["notice"] == NOTICE and type(report["reread_authority"]) is bool)

    numbers = [snapshot["issue"], *snapshot["parents"]]
    issue_rows = {}
    for row in array(report["issues"]):
        object_fields(row, ISSUE_FIELDS)
        number = identifier(row["number"])
        require(number not in issue_rows)
        issue_rows[number] = row
        timestamp(row["updated_at"])
        optional_string(row["body"])
        validate_metadata(row)
    require(list(issue_rows) == numbers)

    comment_rows = {}
    for row in array(report["comments"]):
        object_fields(row, COMMENT_FIELDS)
        comment_id = identifier(row["id"])
        require(comment_id not in comment_rows)
        comment_rows[comment_id] = row
        identifier(row["issue"])
        timestamp(row["created_at"])
        timestamp(row["updated_at"])
        validate_metadata(row)

    seen_events = set()
    for row in array(report["events"]):
        object_fields(row, EVENT_FIELDS)
        key = (identifier(row["issue"]), identifier(row["id"]))
        require(key[0] in issue_rows and key not in seen_events)
        seen_events.add(key)
        require(row["event"] in ("labeled", "unlabeled") and isinstance(row["label"], str) and row["label"])
        timestamp(row["created_at"])
        if row["actor"] is not None:
            require(author(object_fields(row["actor"], {"login", "id", "type"})) == row["actor"])

    kinds = {}
    for row in array(report["candidates"]):
        object_fields(row, CANDIDATE_FIELDS)
        comment_id = identifier(row["id"])
        metadata = comment_rows[comment_id]
        require(metadata["trust"] == "trusted" and identifier(row["issue"]) == metadata["issue"])
        require(row["kind"] in CANDIDATE_KINDS and isinstance(row["heading"], str))
        present = kinds.setdefault(comment_id, set())
        require(row["kind"] not in present and row["html_url"] == metadata["html_url"])
        present.add(row["kind"])
        for key in ("plan_links", "revisions", "commit_shas", "tool_lines", "comment_links"):
            require(all(isinstance(value, str) for value in array(row[key])))

    read_ids = set()
    read_issues = set()
    for row in array(report["reads"]):
        object_fields(row, READ_FIELDS)
        issue = identifier(row["issue"])
        optional_string(row["body"])
        if row["id"] is None:
            metadata = issue_rows[issue]
            require(row["reason"] == "issue" and issue not in read_issues and row["body"] == metadata["body"])
            read_issues.add(issue)
        else:
            comment_id = identifier(row["id"])
            metadata = comment_rows[comment_id]
            require(comment_id not in read_ids and metadata["trust"] == "trusted" and metadata["issue"] == issue)
            require(row["reason"] in READ_REASONS - {"issue"})
            read_ids.add(comment_id)
        require(row["html_url"] == metadata["html_url"])
    require(read_issues == set(numbers))
    for key in DECLARATIONS:
        for comment_id in snapshot[key]:
            require(comment_id in read_ids)
            if key != "read_comment_ids":
                require(kinds.get(comment_id, set()) & AUTHORITY_KINDS)

    for row in array(report["confirmations"]):
        object_fields(row, CONFIRMATION_FIELDS)
        require(identifier(row["id"]) in kinds and type(row["required"]) is bool)
        require(row["status"] in ("not-requested", "confirmed", "unconfirmed", "unavailable"))
        if row["status"] == "confirmed":
            require(row["required"])
            identifier(row["reaction_id"])
            timestamp(row["reaction_created_at"])
        else:
            require(row["reaction_id"] is None and row["reaction_created_at"] is None)
            require(row["required"] == (row["status"] != "not-requested"))
    for row in array(report["changes"]):
        object_fields(row, CHANGE_FIELDS)
        require(row["kind"] in CHANGE_KINDS)
        identifier(row["issue"])
        if row["id"] is not None:
            identifier(row["id"])


def worktrees():
    repo = Path(__file__).resolve().parent.parent
    result = subprocess.run(
        ["git", "-C", str(repo), "worktree", "list", "--porcelain", "-z"],
        capture_output=True, check=True, timeout=10,
    )
    roots = [Path(os.fsdecode(line[9:])).resolve() for line in result.stdout.split(b"\0")
             if line.startswith(b"worktree ")]
    if repo not in roots:
        raise IncompleteRead
    return roots


def snapshot_path(value, refresh):
    try:
        if value is None:
            path = Path(tempfile.gettempdir()) / f"issue-context-{uuid4().hex}.json"
        else:
            path = Path(value)
        require(path.is_absolute() and not path.is_symlink())
        path = path.resolve(strict=refresh)
        require(path.parent.is_dir() and not any(path.is_relative_to(root) for root in worktrees()))
        require(path.is_file() if refresh else not path.exists())
    except (OSError, RuntimeError, ValueError) as error:
        raise InvalidInput from error
    return path


def open_snapshot(path):
    return os.fdopen(os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW), "rb")


def file_identity(info):
    return info.st_dev, info.st_ino, info.st_mtime_ns, info.st_ctime_ns, info.st_size


def read_snapshot(path):
    try:
        with open_snapshot(path) as stream:
            info = os.fstat(stream.fileno())
            require(stat.S_ISREG(info.st_mode))
            snapshot = deserialize(stream.read().decode("utf-8"))
        object_fields(snapshot, {"version", "repository", "issue", "role", "parents", *DECLARATIONS, "report"})
        require(type(snapshot["version"]) is int and snapshot["version"] == 1)
        require(snapshot["repository"] == REPOSITORY and snapshot["role"] in ROLES)
        issue = identifier(snapshot["issue"])
        parents = id_array(snapshot["parents"])
        require(issue not in parents and len(parents) <= MAX_PARENTS)
        for key in DECLARATIONS:
            id_array(snapshot[key])
        validate_report(snapshot["report"], snapshot, path)
    except (KeyError, TypeError, ValueError, OSError, RecursionError) as error:
        raise InvalidInput from error
    return snapshot, file_identity(info)


def publish(path, data, previous_identity):
    fd, temporary = tempfile.mkstemp(prefix=".issue-context-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if previous_identity is None:
            try:
                os.link(temporary, path)
            except FileExistsError as error:
                raise InvalidInput from error
        else:
            # Serialize writers of the same snapshot version and reject stale refreshes.
            with open_snapshot(path) as stream:
                fcntl.flock(stream, fcntl.LOCK_EX)
                if file_identity(path.lstat()) != previous_identity:
                    raise IncompleteRead
                os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def shown(value):
    return "none" if value is None else str(value)


def author_text(account):
    account = account or {}
    return f"{shown(account.get('login'))} ({shown(account.get('id'))} {shown(account.get('type'))})"


def listed(values):
    return ",".join(values) or "none"


def render_compact(report):
    """Render the report as a plain-text brief, so a caller reads less than the JSON form."""
    flag = {True: "true", False: "false"}
    lines = [
        "issue-context compact v1",
        f"issue: {report['issue']}",
        f"role: {report['role']}",
        f"complete: {flag[report['complete']]}",
        f"snapshot: {report['snapshot']}",
        f"reread_authority: {flag[report['reread_authority']]}",
        f"notice: {report['notice']}",
    ]

    def section(name, rows):
        lines.append(f"{name}:")
        lines.extend(rows or ["  none"])

    section("issues", [
        f"  #{row['number']} updated {row['updated_at']} by {author_text(row['user'])} "
        f"{shown(row['author_association'])} {row['trust']}"
        for row in report["issues"]
    ])
    section("comments", [
        f"  {row['id']} #{row['issue']} created {row['created_at']} updated {row['updated_at']} "
        f"by {author_text(row['user'])} {shown(row['author_association'])} {row['trust']}"
        for row in report["comments"]
    ])
    section("events", [
        f"  #{row['issue']} {row['id']} {row['event']} {row['label']} {row['created_at']} "
        f"by {shown((row['actor'] or {}).get('login'))}"
        for row in report["events"]
    ])
    candidates = []
    for row in report["candidates"]:
        candidates.append(f"  {row['id']} #{row['issue']} {row['kind']} heading={row['heading']}")
        candidates.append("      " + " ".join(
            f"{key}={listed(row[key])}"
            for key in ("plan_links", "revisions", "commit_shas", "comment_links")
        ))
        candidates.extend(f"      tool_line: {line}" for line in row["tool_lines"] or ["none"])
    section("candidates", candidates)
    section("confirmations", [
        f"  {row['id']} required={flag[row['required']]} status={row['status']} "
        f"reaction={shown(row['reaction_id'])} at={shown(row['reaction_created_at'])}"
        for row in report["confirmations"]
    ])
    section("changes", [f"  {row['kind']} #{row['issue']} {shown(row['id'])}" for row in report["changes"]])

    lines.append("reads:")
    if not report["reads"]:
        lines.append("  none")
    for row in report["reads"]:
        name = f"#{row['issue']} {'issue' if row['id'] is None else row['id']}"
        body = row["body"]
        # The byte length lets a reader find the true end when a body contains the end line.
        size = "null" if body is None else len(body.encode("utf-8"))
        lines.append(f"=== read {name} {row['reason']} bytes={size} ===")
        if body is not None:
            lines.append(body)
        lines.append(f"=== end read {name} ===")
    return "\n".join(lines) + "\n"


def arguments(argv):
    parser = Parser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    bounds = (
        f"Read named REST routes in {REPOSITORY}. "
        "Emit an evidence report on standard output (JSON unless --format compact) and save a matching "
        "external JSON snapshot. "
        "Exit 0 means a complete read and snapshot write. Evidence still needs session judgment. "
        "Exit 2 means invalid input. Exit 3 means an incomplete read or write. "
        "Read at most 20 parents, 100 unique links and 100 pages of 100 rows per collection."
    )
    catchup = commands.add_parser("catchup", description="Read an issue and create a snapshot.",
                                  allow_abbrev=False, epilog=bounds)
    catchup.add_argument("--issue", type=cli_id, required=True, metavar="N")
    catchup.add_argument("--role", choices=ROLES, required=True)
    refresh = commands.add_parser("refresh", description="Read current evidence and update a snapshot.",
                                  allow_abbrev=False, epilog=bounds)
    for command in (catchup, refresh):
        command.add_argument("--snapshot", required=command is refresh, metavar="ABS",
                             help="Snapshot path outside all worktrees. Catchup defaults to a temporary file.")
        command.add_argument("--format", choices=("json", "compact"), default="json",
                             help="Standard output form. compact is a plain-text brief of the same report. "
                                  "Default: json.")
        command.add_argument("--read-comment", action="extend", nargs="+", type=cli_id, metavar="ID",
                             help="Read selected trusted comments.")
        command.add_argument("--authority-comment", action="extend", nargs="+", type=cli_id, metavar="ID",
                             help="Record authority used by the session and read those comments.")
        command.add_argument("--parent", action="extend", nargs="*", type=cli_id, metavar="N",
                             help="Replace the declared parents. Supply no IDs to clear the set.")
        command.add_argument("--linked-decision", action="extend", nargs="+", type=cli_id, metavar="ID",
                             help="Record linked decisions explicitly adopted by the session.")
    return parser.parse_args(argv)


def main(argv=None):
    try:
        args = arguments(argv)
        refreshing = args.command == "refresh"
        path = snapshot_path(args.snapshot, refreshing)
        old, identity = read_snapshot(path) if refreshing else (None, None)
        issue = old["issue"] if refreshing else args.issue
        role = old["role"] if refreshing else args.role
        parents = sorted(set(args.parent if args.parent is not None else old["parents"] if old else []))
        if issue in parents:
            raise InvalidInput
        if len(parents) > MAX_PARENTS:
            raise IncompleteRead
        requested = {
            "read_comment_ids": set(args.read_comment or []),
            "authority_comment_ids": set(args.authority_comment or []),
            "linked_decision_ids": set(args.linked_decision or []),
        }
        snapshot = collect(issue, role, parents, requested, old, path)
        report = (render_compact(snapshot["report"]) if args.format == "compact"
                  else json.dumps(snapshot["report"], ensure_ascii=False) + "\n")
        publish(path, (json.dumps(snapshot, ensure_ascii=False) + "\n").encode("utf-8"), identity)
    except InvalidInput:
        print("issue-context: invalid input", file=sys.stderr)
        return 2
    except (IncompleteRead, KeyError, TypeError, ValueError, OSError, RecursionError, MemoryError,
            subprocess.SubprocessError):
        print("issue-context: incomplete read", file=sys.stderr)
        return 3
    sys.stdout.buffer.write(report.encode("utf-8"))
    sys.stdout.buffer.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
