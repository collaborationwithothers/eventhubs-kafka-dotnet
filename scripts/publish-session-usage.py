#!/usr/bin/env python3
"""Publish a closed local session's verified usage summary to Braintrust."""

import argparse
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


class InvalidSource(Exception):
    pass


class ProjectMismatch(Exception):
    pass


class PublishUnconfirmed(Exception):
    pass


class ReadbackMismatch(Exception):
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
        raise ProjectMismatch
    if not isinstance(value["api_key"], str) or not value["api_key"]:
        raise ProjectMismatch
    return value


def verify_project(settings):
    status, body, _headers = request_json(
        "GET", f"{HOST}/v1/project/{settings['project_id']}", None, settings["api_key"])
    if status != 200 or not isinstance(body, dict):
        raise ProjectMismatch
    if (body.get("id") != settings["project_id"] or body.get("name") != PROJECT_NAME
            or "deleted_at" not in body or body["deleted_at"] is not None):
        raise ProjectMismatch


def acknowledged_ids(body, count):
    if not isinstance(body, dict) or "row_ids" not in body:
        raise PublishUnconfirmed
    ids = body["row_ids"]
    if not isinstance(ids, list) or len(ids) != count or any(
            not isinstance(value, str) or not value for value in ids):
        raise PublishUnconfirmed
    if len(set(ids)) != count:
        raise PublishUnconfirmed
    return ids


def matching_rows(rows, events, acknowledged):
    if not isinstance(rows, list) or len(rows) > len(events):
        return False
    if any(not isinstance(row, dict) or not isinstance(row.get("id"), str) for row in rows):
        return False
    by_id = {row["id"]: row for row in rows}
    if len(by_id) != len(rows) or not set(by_id).issubset(acknowledged):
        return False
    for event, row_id in zip(events, acknowledged):
        row = by_id.get(row_id)
        if row is None:
            continue
        if any(row.get(key) != event[key] for key in (
                "span_id", "root_span_id", "span_parents", "metadata", "metrics")):
            return False
        attributes = row.get("span_attributes")
        if not isinstance(attributes, dict) or attributes.get("name") != event["span_attributes"]["name"]:
            return False
        if any(row.get(key) is not None for key in CONTENT):
            return False
    return True


def exact_readback(settings, run_id, events, acknowledged):
    query = (f"SELECT {SELECT} FROM project_logs('{settings['project_id']}') "
             f"WHERE metadata.pilot_run_id='{run_id}' LIMIT {len(events) + 1}")
    for attempt in range(5):
        if attempt:
            time.sleep(2)
        status, body, headers = request_json(
            "POST", f"{HOST}/btql", {"query": query, "fmt": "json"}, settings["api_key"])
        if status != 200 or not isinstance(body, dict) or "data" not in body:
            raise ReadbackMismatch
        if ({"x-bt-cursor", "x-amz-meta-bt_cursor"} & set(headers)
                or {"cursor", "next_cursor"} & set(body)):
            raise ReadbackMismatch
        rows = body["data"]
        if not isinstance(rows, list) or len(rows) > len(events):
            raise ReadbackMismatch
        if not matching_rows(rows, events, acknowledged):
            raise ReadbackMismatch
        if len(rows) < len(events):
            continue
        return
    raise ReadbackMismatch


def receipt_document(status, *, run_id=None, adapter=None, source_version=None,
                     coverage=None, complete=None, row_count=None,
                     projected_events=None):
    return {
        "version": 1, "status": status, "run_id": run_id,
        "adapter": adapter, "source_version": source_version,
        "coverage": coverage, "complete": complete, "row_count": row_count,
        "readback_verified": status == "verified",
        "failure": status if status not in ("preview", "verified") else None,
        "projected_events": projected_events if status == "preview" else None,
    }


def write_receipt(directory, document):
    name = f"factory-local-{uuid.uuid4().hex}.json"
    path = directory / name
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as target:
        json.dump(document, target, separators=(",", ":"), allow_nan=False)
        target.write("\n")
    return path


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
        else:
            try:
                settings = connection(args.connection_file, roots)
                verify_project(settings)
            except (InvalidSource, ProjectMismatch, OSError, ValueError, urllib.error.URLError):
                status = "project_mismatch"
            else:
                try:
                    insert_status, inserted, _headers = request_json(
                        "POST", f"{HOST}/v1/project_logs/{settings['project_id']}/insert",
                        {"events": events}, settings["api_key"])
                    if insert_status != 200:
                        raise PublishUnconfirmed
                    acknowledged = acknowledged_ids(inserted, len(events))
                except (PublishUnconfirmed, OSError, ValueError, urllib.error.URLError):
                    status = "publish_unconfirmed"
                else:
                    try:
                        exact_readback(settings, run_id, events, acknowledged)
                    except (ReadbackMismatch, OSError, ValueError, urllib.error.URLError):
                        status = "readback_mismatch"
                    else:
                        status = "verified"
    except (InvalidSource, OSError, ValueError, TypeError, subprocess.SubprocessError):
        status = "invalid_source"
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
