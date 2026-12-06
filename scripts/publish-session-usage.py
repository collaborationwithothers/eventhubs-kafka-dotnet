#!/usr/bin/env python3
"""Publish a closed local session's verified usage summary to Braintrust."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid


HOST = "https://api-eu.braintrust.dev"
PROJECT_NAME = "factory-telemetry-pilot"
ADAPTERS = {"claude-local", "codex-local", "antigravity-local"}
TASK = re.compile(r"[a-z0-9][a-z0-9-]{0,63}\Z")
MODEL = re.compile(r"[A-Za-z0-9._:-]{1,128}\Z")
SAFE_ID = re.compile(r"[A-Za-z0-9._:-]{1,128}\Z")
UUID = re.compile(r"[a-fA-F0-9]{8}-[a-fA-F0-9]{4}-[1-8][a-fA-F0-9]{3}-[89aAbB][a-fA-F0-9]{3}-[a-fA-F0-9]{12}\Z")
USAGE = (
    "model_steps", "user_requests", "input_tokens", "output_tokens",
    "cached_input_tokens", "cache_write_input_tokens", "reasoning_output_tokens",
)
REASONS = {
    "source_incomplete", "missing_agent", "missing_model_steps",
    "missing_user_requests", "missing_tokens", "unverified_mapping",
    "overlapping_history",
}
CONTENT = ("input", "output", "expected", "error", "tags")
SELECT = "id,span_id,root_span_id,span_parents,span_attributes,metadata,metrics,input,output,expected,error,tags"
PROJECTION_BYTES = 131072
DIAGNOSTIC_BYTES = 262144
MISSING = object()


class InvalidSource(Exception):
    pass


class PublishUnconfirmed(Exception):
    pass


class ReadbackMismatch(Exception):
    pass


class DiagnosticError(Exception):
    pass


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def reject_constant(_value):
    raise ValueError("invalid JSON constant")


def decode(data):
    return json.loads(data, object_pairs_hook=unique_object, parse_constant=reject_constant)


def exact_object(value, keys):
    if not isinstance(value, dict) or set(value) != set(keys):
        raise InvalidSource
    return value


def safe_reasons(value):
    if not isinstance(value, list) or len(value) != len(set(map(str, value))):
        raise InvalidSource
    if any(not isinstance(reason, str) or reason not in REASONS for reason in value):
        raise InvalidSource
    return value


def safe_usage(value):
    exact_object(value, USAGE)
    if any(item is not None and (type(item) is not int or item < 0)
           for item in value.values()):
        raise InvalidSource
    return {key: value[key] for key in USAGE}


def worktrees():
    script_root = Path(__file__).resolve().parents[1]
    output = subprocess.run(
        ["git", "-C", str(script_root), "worktree", "list", "--porcelain", "-z"],
        capture_output=True, check=True, timeout=10,
    ).stdout
    roots = [Path(os.fsdecode(row[len(b"worktree "):])).resolve()
             for row in output.split(b"\0") if row.startswith(b"worktree ")]
    if script_root not in roots:
        raise InvalidSource
    return roots


def private_path(value, roots, *, directory=False):
    path = Path(value)
    if not path.is_absolute():
        raise InvalidSource
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode) or info.st_uid != os.getuid():
        raise InvalidSource
    if directory:
        if not stat.S_ISDIR(info.st_mode) or info.st_mode & 0o077:
            raise InvalidSource
    elif not stat.S_ISREG(info.st_mode) or info.st_mode & 0o077:
        raise InvalidSource
    path = path.resolve(strict=True)
    if any(path == root or path.is_relative_to(root) for root in roots):
        raise InvalidSource
    return path


def read_file(path, limit):
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as source:
        if not stat.S_ISREG(os.fstat(source.fileno()).st_mode):
            raise InvalidSource
        data = source.read(limit + 1)
    if len(data) > limit:
        raise InvalidSource
    return decode(data)


def run_collector(manifest):
    env = {key: value for key, value in os.environ.items()
           if not key.startswith("BRAINTRUST_")}
    completed = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("session-usage.py")),
         "--manifest", str(manifest)],
        capture_output=True, text=True, env=env, timeout=120,
    )
    return completed.returncode, completed.stdout


def validate_report(manifest, exit_code, stdout):
    if exit_code not in (0, 3):
        raise InvalidSource
    try:
        report = decode(stdout)
        manifest_data = read_file(manifest, 1024 * 1024)
        exact_object(manifest_data, ("version", "sessions"))
        if type(manifest_data["version"]) is not int or manifest_data["version"] != 1:
            raise InvalidSource
        entries = manifest_data["sessions"]
        if not isinstance(entries, list) or len(entries) != 1:
            raise InvalidSource
        entry = exact_object(entries[0],
                             ("session_id", "role", "adapter", "source_version", "inventory", "exports"))
        inventory = exact_object(entry["inventory"],
                                 ("root_agent_id", "agent_ids", "complete"))
        root_id = inventory["root_agent_id"]
        agent_ids = inventory["agent_ids"]
        if not isinstance(root_id, str) or not isinstance(agent_ids, list) or not 1 <= len(agent_ids) <= 8:
            raise InvalidSource
        if any(not isinstance(item, str) for item in agent_ids) or len(set(agent_ids)) != len(agent_ids) or root_id not in agent_ids:
            raise InvalidSource
        exact_object(report, ("version", "complete", "notice", "sessions"))
        if type(report["version"]) is not int or report["version"] != 1 or not isinstance(report["notice"], str):
            raise InvalidSource
        if not isinstance(report["sessions"], list) or len(report["sessions"]) != 1:
            raise InvalidSource
        session = exact_object(report["sessions"][0],
                               ("session_id", "adapter", "source_version", "role", "agents",
                                "main", "subagents", "combined", "coverage", "complete", "reasons"))
        if session["adapter"] not in ADAPTERS:
            raise InvalidSource
        for key in ("session_id", "adapter", "source_version", "role"):
            if session[key] != entry[key]:
                raise InvalidSource
        if type(report["complete"]) is not bool or type(session["complete"]) is not bool:
            raise InvalidSource
        if report["complete"] != session["complete"] or exit_code != (0 if session["complete"] else 3):
            raise InvalidSource
        reasons = safe_reasons(session["reasons"])
        if session["complete"]:
            if session["coverage"] != "whole_session" or reasons:
                raise InvalidSource
        elif session["coverage"] != "observed_window" or not reasons:
            raise InvalidSource
        aggregates = {key: safe_usage(session[key]) for key in ("main", "subagents", "combined")}
        agents = session["agents"]
        if not isinstance(agents, list) or len(agents) != len(agent_ids):
            raise InvalidSource
        by_id = {}
        for raw in agents:
            agent = exact_object(raw, ("agent_id", "parent_agent_id", "models", "complete", "reasons", "metrics"))
            aid = agent["agent_id"]
            if not isinstance(aid, str) or aid in by_id:
                raise InvalidSource
            parent = agent["parent_agent_id"]
            if parent is not None and (not isinstance(parent, str) or parent not in agent_ids or parent == aid):
                raise InvalidSource
            if type(agent["complete"]) is not bool:
                raise InvalidSource
            agent_reasons = safe_reasons(agent["reasons"])
            if agent["complete"] == bool(agent_reasons):
                raise InvalidSource
            if not isinstance(agent["models"], list) or any(
                    not isinstance(model, str) or not MODEL.fullmatch(model)
                    for model in agent["models"]):
                raise InvalidSource
            safe_usage(agent["metrics"])
            if aid == root_id:
                if parent is not None:
                    raise InvalidSource
            elif parent is None and (session["complete"] or "missing_agent" not in agent_reasons):
                raise InvalidSource
            by_id[aid] = agent
        if set(by_id) != set(agent_ids) or by_id[root_id]["metrics"] != aggregates["main"]:
            raise InvalidSource
        for aid in by_id:
            seen = set()
            cursor = aid
            while cursor is not None:
                if cursor in seen:
                    raise InvalidSource
                seen.add(cursor)
                cursor = by_id[cursor]["parent_agent_id"]
        return session, root_id, aggregates
    except (ValueError, TypeError, KeyError, UnicodeError) as error:
        raise InvalidSource from error


def project_events(session, root_id, aggregates, task_id, run_id):
    wrapper_span = uuid.uuid4().hex
    agent_spans = {agent["agent_id"]: uuid.uuid4().hex for agent in session["agents"]}
    base = {
        "pilot_run_id": run_id,
        "task_id": task_id,
        "adapter": session["adapter"],
        "source_version": session["source_version"],
    }
    wrapper = {
        "id": uuid.uuid4().hex,
        "span_id": wrapper_span,
        "root_span_id": wrapper_span,
        "span_parents": [],
        "span_attributes": {"name": "factory session"},
        "metadata": {
            **base, "kind": "session", "coverage": session["coverage"],
            "complete": session["complete"], "reasons": session["reasons"],
            "usage": aggregates,
        },
        "metrics": {},
    }
    events = [wrapper]
    for agent in session["agents"]:
        aid = agent["agent_id"]
        parent = agent["parent_agent_id"]
        if aid == root_id:
            parents = [wrapper_span]
            link_status = "wrapper"
        elif parent is None:
            parents = []
            link_status = "unknown"
        else:
            parents = [agent_spans[parent]]
            link_status = "native"
        usage = safe_usage(agent["metrics"])
        events.append({
            "id": uuid.uuid4().hex,
            "span_id": agent_spans[aid],
            "root_span_id": wrapper_span,
            "span_parents": parents,
            "span_attributes": {"name": "factory agent"},
            "metadata": {
                **base, "kind": "agent", "role": "main" if aid == root_id else "subagent",
                "parent_link_status": link_status,
                "complete": agent["complete"], "reasons": agent["reasons"],
                "models": agent["models"], "usage": usage,
            },
            "metrics": {f"factory_{key}": value for key, value in usage.items()
                        if value is not None},
        })
    return events


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, message, headers, new_url):
        return None


def request_json(method, url, payload, api_key):
    headers = {"Authorization": f"Bearer {api_key}"}
    body = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(payload, separators=(",", ":"), allow_nan=False).encode("utf-8")
    request = urllib.request.Request(url, data=body, headers=headers, method=method)
    opener = urllib.request.build_opener(NoRedirect())
    try:
        response = opener.open(request, timeout=30)
    except urllib.error.HTTPError as error:
        return error.code, {}, {key.lower(): value for key, value in error.headers.items()}
    with response:
        data = response.read(1024 * 1024 + 1)
        if len(data) > 1024 * 1024:
            raise ValueError("oversized response")
        result = decode(data)
        return response.status, result, {key.lower(): value for key, value in response.headers.items()}


def connection(path, roots):
    value = read_file(private_path(path, roots), 64 * 1024)
    exact_object(value, ("api_url", "project_id", "api_key"))
    if value["api_url"] != HOST or not isinstance(value["project_id"], str) or not UUID.fullmatch(value["project_id"]):
        raise InvalidSource
    if not isinstance(value["api_key"], str) or not value["api_key"]:
        raise InvalidSource
    return value


def canonical_json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def observed(value=MISSING, *, no_response=False, cursor=False, count=False):
    if no_response:
        return {"present": None, "type": None, "numeric_count": None, "sha256": None}
    if value is MISSING:
        return {"present": False, "type": "missing", "numeric_count": None, "sha256": None}
    if value is None:
        kind = "null"
    elif type(value) is bool:
        kind = "boolean"
    elif type(value) in (int, float):
        kind = "number"
    elif isinstance(value, str):
        kind = "string"
    elif isinstance(value, list):
        kind = "array"
    elif isinstance(value, dict):
        kind = "object"
    else:
        kind = "string"
    digest = None
    if not cursor:
        try:
            digest = hashlib.sha256(canonical_json(value)).hexdigest()
        except (TypeError, ValueError, OverflowError, UnicodeError):
            pass
    numeric = value if count and type(value) is int and value >= 0 else None
    return {"present": True, "type": kind, "numeric_count": numeric, "sha256": digest}


def finding(category, field, event_index=None, value=MISSING, *,
            no_response=False, cursor=False, count=False):
    return {
        "category": category, "field": field, "event_index": event_index,
        "observed": observed(value, no_response=no_response, cursor=cursor, count=count),
    }


def write_diagnostic(directory, name, document, *, initial=False):
    data = canonical_json(document)
    if len(data) > DIAGNOSTIC_BYTES:
        raise DiagnosticError
    path = directory / name
    if initial:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        try:
            with os.fdopen(fd, "wb") as target:
                target.write(data)
                target.flush()
                os.fsync(target.fileno())
        except BaseException:
            path.unlink(missing_ok=True)
            raise
        return path
    temporary = directory / f".{name}.{uuid.uuid4().hex}.tmp"
    try:
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "wb") as target:
            target.write(data)
            target.flush()
            os.fsync(target.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
    return path


class Diagnostic:
    def __init__(self, directory, run_id, events):
        self.directory = directory
        self.name = f"{run_id}.diagnostic.json"
        self.created = False
        self.document = {
            "version": 1, "run_id": run_id, "publication_status": "pending",
            "projected_events": events, "acknowledged_row_ids": None,
            "expected_rows": len(events), "observed_rows": None,
            "read_queries": 0, "mismatch": None,
            "backend_added_field_names": [], "backend_added_omitted_count": 0,
        }
        self.persist()

    def persist(self):
        try:
            write_diagnostic(self.directory, self.name, self.document,
                             initial=not self.created)
        except (OSError, ValueError, TypeError, DiagnosticError) as error:
            raise DiagnosticError from error
        self.created = True

    def fail(self, status, mismatch):
        self.document["publication_status"] = status
        self.document["mismatch"] = mismatch
        self.persist()

    def record_backend_names(self, rows):
        names = self.document["backend_added_field_names"]
        for row in rows:
            attributes = row.get("span_attributes") if isinstance(row, dict) else None
            if not isinstance(attributes, dict):
                continue
            for key in attributes:
                if key == "name" or key in names:
                    continue
                if (not isinstance(key, str) or not SAFE_ID.fullmatch(key)
                        or len(names) >= 16):
                    self.document["backend_added_omitted_count"] += 1
                else:
                    names.append(key)
        names.sort()


def acknowledged_ids(body, count):
    if not isinstance(body, dict) or "row_ids" not in body:
        raise PublishUnconfirmed
    ids = body["row_ids"]
    if not isinstance(ids, list) or len(ids) != count or any(
            not isinstance(value, str) or not SAFE_ID.fullmatch(value) for value in ids):
        raise PublishUnconfirmed
    if len(set(ids)) != count:
        raise PublishUnconfirmed
    return ids


def compare_exact(expected, actual, field, index):
    if isinstance(expected, dict):
        if not isinstance(actual, dict):
            return finding("field_mismatch", field, index, actual)
        for key in expected:
            if key not in actual:
                return finding("field_mismatch", f"{field}.{key}", index)
        if set(actual) != set(expected):
            enclosure = "metadata" if field.startswith("metadata") else "metrics"
            return finding("field_mismatch", enclosure, index, actual)
        for key, value in expected.items():
            mismatch = compare_exact(value, actual[key], f"{field}.{key}", index)
            if mismatch:
                return mismatch
        return None
    if type(actual) is not type(expected) or actual != expected:
        metric = field.startswith("metrics.") or (
            field.startswith("metadata.usage.") and field.rsplit(".", 1)[-1] in USAGE)
        return finding("field_mismatch", field, index, actual, count=metric)
    return None


def compare_page(rows, events, acknowledged, seen_ids):
    by_id = {row_id: index for index, row_id in enumerate(acknowledged)}
    indexed = []
    for row in rows:
        if not isinstance(row, dict):
            return finding("query_shape", "query.data", value=row)
        row_id = row.get("id", MISSING)
        if not isinstance(row_id, str) or row_id not in by_id or row_id in seen_ids:
            return finding("row_id", "row.id", value=row_id)
        seen_ids.add(row_id)
        indexed.append((by_id[row_id], row))
    for index, row in sorted(indexed):
        event = events[index]
        for key in ("span_id", "root_span_id", "span_parents"):
            actual = row.get(key, MISSING)
            expected = event[key]
            if key == "span_parents" and expected == [] and (
                    index == 0 or event["metadata"].get("parent_link_status") == "unknown"):
                if actual is None or actual == []:
                    continue
            if type(actual) is not type(expected) or actual != expected:
                return finding("field_mismatch", key, index, actual)
        attributes = row.get("span_attributes", MISSING)
        name = attributes.get("name", MISSING) if isinstance(attributes, dict) else attributes
        if name != event["span_attributes"]["name"]:
            return finding("field_mismatch", "span_attributes.name", index, name)
        for key in ("metadata", "metrics"):
            mismatch = compare_exact(event[key], row.get(key, MISSING), key, index)
            if mismatch:
                return mismatch
        for key in CONTENT:
            actual = row.get(key, MISSING)
            if actual is not MISSING and actual is not None:
                return finding("forbidden_content", key, index, actual)
    return None


def readback_failure(diagnostic, mismatch):
    diagnostic.fail("readback_mismatch", mismatch)
    raise ReadbackMismatch


def exact_readback(settings, run_id, events, acknowledged, diagnostic):
    base = (f"SELECT {SELECT} FROM project_logs('{settings['project_id']}') "
            f"WHERE metadata.pilot_run_id='{run_id}' "
            f"ORDER BY _pagination_key DESC LIMIT {len(events) + 1}")
    for traversal in range(5):
        if traversal:
            time.sleep(2)
        rows_seen = set()
        cursors_seen = set()
        row_count = 0
        cursor = None
        for page in range(10):
            if diagnostic.document["read_queries"] >= 15:
                readback_failure(diagnostic, finding(
                    "row_count", "query.row_count", value=row_count, count=True))
            query = base
            if cursor is not None:
                query += " OFFSET '" + cursor.replace("'", "''") + "'"
            diagnostic.document["read_queries"] += 1
            try:
                status, body, headers = request_json(
                    "POST", f"{HOST}/btql", {"query": query, "fmt": "json"},
                    settings["api_key"])
            except (OSError, ValueError, TypeError, urllib.error.URLError):
                readback_failure(diagnostic, finding(
                    "query_transport", "query.response", no_response=True))
            if status != 200:
                readback_failure(diagnostic, finding(
                    "query_transport", "query.response", value=status))
            if not isinstance(body, dict):
                readback_failure(diagnostic, finding(
                    "query_shape", "query.response", value=body))
            page_rows = body.get("data", MISSING)
            if not isinstance(page_rows, list):
                readback_failure(diagnostic, finding(
                    "query_shape", "query.data", value=page_rows))
            row_count += len(page_rows)
            diagnostic.document["observed_rows"] = row_count
            if row_count > len(events):
                readback_failure(diagnostic, finding(
                    "row_count", "query.row_count", value=row_count, count=True))
            diagnostic.record_backend_names(page_rows)
            mismatch = compare_page(page_rows, events, acknowledged, rows_seen)
            if mismatch is not None:
                readback_failure(diagnostic, mismatch)
            header_found = "x-bt-cursor" in headers
            body_found = "cursor" in body
            header_cursor = headers.get("x-bt-cursor")
            body_cursor = body.get("cursor")
            for present, value in ((header_found, header_cursor), (body_found, body_cursor)):
                if present and (not isinstance(value, str) or not value
                                or len(value) > 4096):
                    readback_failure(diagnostic, finding(
                        "cursor", "query.cursor", value=value, cursor=True))
            if header_found and body_found and header_cursor != body_cursor:
                readback_failure(diagnostic, finding(
                    "cursor", "query.cursor", value=body_cursor, cursor=True))
            next_cursor = header_cursor if header_found else body_cursor if body_found else None
            if next_cursor is not None:
                if next_cursor in cursors_seen or page == 9:
                    readback_failure(diagnostic, finding(
                        "cursor", "query.cursor", value=next_cursor, cursor=True))
                cursors_seen.add(next_cursor)
                if diagnostic.document["read_queries"] >= 15:
                    readback_failure(diagnostic, finding(
                        "row_count", "query.row_count", value=row_count, count=True))
                diagnostic.persist()
                cursor = next_cursor
                continue
            if row_count == len(events):
                if rows_seen != set(acknowledged):
                    readback_failure(diagnostic, finding(
                        "row_id", "row.id", value=MISSING))
                diagnostic.document["publication_status"] = "verified"
                diagnostic.document["mismatch"] = None
                diagnostic.persist()
                return diagnostic.document["read_queries"]
            if traversal == 4 or diagnostic.document["read_queries"] >= 15:
                readback_failure(diagnostic, finding(
                    "row_count", "query.row_count", value=row_count, count=True))
            diagnostic.persist()
            break
    readback_failure(diagnostic, finding(
        "row_count", "query.row_count",
        value=diagnostic.document["observed_rows"], count=True))


def receipt_document(status, *, run_id=None, adapter=None, source_version=None,
                     coverage=None, complete=None, row_count=None,
                     projected_events=None, read_queries=None,
                     diagnostic_file=None):
    return {
        "version": 1, "status": status, "run_id": run_id,
        "adapter": adapter, "source_version": source_version,
        "coverage": coverage, "complete": complete, "row_count": row_count,
        "readback_verified": status == "verified",
        "read_queries": read_queries,
        "failure": status if status not in ("preview", "verified") else None,
        "projected_events": projected_events if status == "preview" else None,
        "diagnostic_file": diagnostic_file,
    }


def write_receipt(directory, document):
    name = f"factory-local-{uuid.uuid4().hex}.json"
    path = directory / name
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as target:
        json.dump(document, target, separators=(",", ":"), allow_nan=False)
        target.write("\n")
    return path


def perform_publish(settings, run_id, events, diagnostic):
    try:
        project_status, project_body, _headers = request_json(
            "GET", f"{HOST}/v1/project/{settings['project_id']}",
            None, settings["api_key"])
    except (OSError, ValueError, TypeError, urllib.error.URLError):
        diagnostic.fail("project_mismatch", finding(
            "project_guard", "project.http_status", no_response=True))
        return "project_mismatch"
    if project_status != 200:
        diagnostic.fail("project_mismatch", finding(
            "project_guard", "project.http_status", value=project_status))
        return "project_mismatch"
    if not isinstance(project_body, dict):
        diagnostic.fail("project_mismatch", finding(
            "project_guard", "project.id", value=project_body))
        return "project_mismatch"
    for key, expected in (("id", settings["project_id"]),
                          ("name", PROJECT_NAME), ("deleted_at", None)):
        actual = project_body.get(key, MISSING)
        if actual != expected:
            diagnostic.fail("project_mismatch", finding(
                "project_guard", f"project.{key}", value=actual))
            return "project_mismatch"
    diagnostic.persist()
    try:
        insert_status, inserted, _headers = request_json(
            "POST", f"{HOST}/v1/project_logs/{settings['project_id']}/insert",
            {"events": events}, settings["api_key"])
    except (OSError, ValueError, TypeError, urllib.error.URLError):
        diagnostic.fail("publish_unconfirmed", finding(
            "insert_transport", "insert.response", no_response=True))
        return "publish_unconfirmed"
    if insert_status != 200:
        diagnostic.fail("publish_unconfirmed", finding(
            "insert_transport", "insert.response", value=insert_status))
        return "publish_unconfirmed"
    try:
        acknowledged = acknowledged_ids(inserted, len(events))
    except PublishUnconfirmed:
        raw_ids = inserted.get("row_ids", MISSING) if isinstance(inserted, dict) else inserted
        diagnostic.fail("publish_unconfirmed", finding(
            "insert_acknowledgement", "insert.row_ids", value=raw_ids))
        return "publish_unconfirmed"
    diagnostic.document["acknowledged_row_ids"] = acknowledged
    diagnostic.persist()
    try:
        exact_readback(settings, run_id, events, acknowledged, diagnostic)
    except ReadbackMismatch:
        return "readback_mismatch"
    return "verified"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--manifest", required=True, help="Absolute path to one collector manifest.")
    parser.add_argument("--connection-file", required=True, help="Absolute path to a private Braintrust JSON file.")
    parser.add_argument("--receipt-dir", required=True, help="Absolute private directory outside all repository worktrees.")
    parser.add_argument("--task-id", required=True, help="Public task slug, without a prompt.")
    parser.add_argument("--publish", action="store_true", help="Publish after project verification and require exact readback.")
    args = parser.parse_args(argv)
    status = "invalid_source"
    details = {}
    receipt_dir = None
    diagnostic = None
    try:
        roots = worktrees()
        receipt_dir = private_path(args.receipt_dir, roots, directory=True)
        if not Path(args.manifest).is_absolute() or not Path(args.connection_file).is_absolute():
            raise InvalidSource
        if not TASK.fullmatch(args.task_id):
            raise InvalidSource
        code, stdout = run_collector(args.manifest)
        session, root_id, aggregates = validate_report(args.manifest, code, stdout)
        run_id = f"factory-local-{uuid.uuid4().hex}"
        events = project_events(session, root_id, aggregates, args.task_id, run_id)
        details = {
            "run_id": run_id, "adapter": session["adapter"],
            "source_version": session["source_version"],
            "coverage": session["coverage"], "complete": session["complete"],
            "row_count": len(events),
        }
        if not args.publish:
            status = "preview"
            details["projected_events"] = events
            details["read_queries"] = 0
        else:
            settings = connection(args.connection_file, roots)
            if len(canonical_json(events)) > PROJECTION_BYTES:
                raise DiagnosticError
            diagnostic = Diagnostic(receipt_dir, run_id, events)
            details["diagnostic_file"] = diagnostic.name
            status = perform_publish(settings, run_id, events, diagnostic)
            if status in ("verified", "readback_mismatch"):
                details["read_queries"] = diagnostic.document["read_queries"]
    except DiagnosticError:
        status = "diagnostic_error"
        if diagnostic is not None and diagnostic.created:
            details["diagnostic_file"] = diagnostic.name
            if diagnostic.document["read_queries"] > 0:
                details["read_queries"] = diagnostic.document["read_queries"]
    except (InvalidSource, OSError, ValueError, TypeError, subprocess.SubprocessError):
        status = "invalid_source"
        details = {}
    if receipt_dir is None:
        print("publish-session-usage: invalid_source", file=sys.stderr)
        return 1
    try:
        path = write_receipt(receipt_dir, receipt_document(status, **details))
    except (OSError, ValueError, TypeError):
        print("publish-session-usage: receipt_error", file=sys.stderr)
        return 1
    print(f"{path} {status}")
    return 0 if status in ("preview", "verified") else 1


if __name__ == "__main__":
    sys.exit(main())
