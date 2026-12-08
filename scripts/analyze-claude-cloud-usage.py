#!/usr/bin/env python3
"""Explain the model calls observed in one Claude Cloud run."""

import argparse
from fractions import Fraction
import http.client
import json
import math
from pathlib import Path
import re
import runpy
import subprocess
import sys
from types import SimpleNamespace
import urllib.error
import urllib.request


PUBLISHER = SimpleNamespace(**runpy.run_path(str(Path(__file__).with_name("publish-session-usage.py"))))
RUN_ID = re.compile(r"factory-claude-cloud-[0-9a-f]{32}")
ROW_KEYS = {"span_id", "span_parents", "span_attributes", "metadata", "metrics"}
SELECT = "span_id,span_parents,span_attributes,metadata,metrics"
SCHEMA = "factory-claude-cloud-analysis-v1"
PAGE_ROWS = 50
MAX_PAGES = 4
MAX_RESPONSE_BYTES = 1024 * 1024
MAX_CURSOR = 4096
CURSOR_CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f]")
MAX_TOKENS = 10**12

MODEL_SPAN = "claude_code.llm_request"
TOOL_EXECUTION = "claude_code.tool.execution"
PARENT_KINDS = {
    "claude_code.interaction": "interaction",
    "claude_code.tool": "tool",
    TOOL_EXECUTION: "tool_execution",
    "claude_code.tool.blocked_on_user": "tool_blocked_on_user",
    "claude_code.hook": "hook",
    MODEL_SPAN: "model_call",
}
# The same vocabulary as QUERY_SOURCES in .claude/hooks/factory-telemetry.py.
SOURCES = {
    "sdk", "generate_session_title", "repl_main_thread", "agent.builtin.general-purpose",
    "agent.custom", "prompt_suggestion", "auto_mode", "agent_classifier", "agent_summary",
}
SOURCE_ROLES = {
    "sdk": "task", "repl_main_thread": "task",
    "agent_classifier": "classifier", "prompt_suggestion": "suggestion",
}
CONTEXTS = {"interaction", "tool", "standalone", "subagent"}
TOKEN_FIELDS = {
    "input_tokens": "prompt_tokens",
    "output_tokens": "completion_tokens",
    "cached_input_tokens": "prompt_cached_tokens",
    "cache_write_input_tokens": "prompt_cache_creation_tokens",
}
INPUT_PARTS = ("cached_input_tokens", "cache_write_input_tokens", "uncached_input_tokens")


class AnalysisError(Exception):
    pass


class PrivateParser(argparse.ArgumentParser):
    def error(self, _message):
        raise AnalysisError("invalid_arguments")


def request_json(method, path, api_key, failure, payload=None):
    headers = {"Authorization": f"Bearer {api_key}"}
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode("utf-8")
    try:
        request = urllib.request.Request(PUBLISHER.HOST + path, data=data, headers=headers, method=method)
        opener = urllib.request.build_opener(PUBLISHER.NoRedirect())
        with opener.open(request, timeout=30) as response:
            if response.status != 200:
                raise AnalysisError(failure)
            data = response.read(MAX_RESPONSE_BYTES + 1)
            if len(data) > MAX_RESPONSE_BYTES:
                raise AnalysisError(failure)
            cursors = response.headers.get_all("x-bt-cursor", [])
            return PUBLISHER.decode(data), cursors
    except urllib.error.HTTPError as error:
        error.close()
        raise AnalysisError(failure) from None
    except (http.client.HTTPException, OSError, ValueError, RecursionError):
        raise AnalysisError(failure) from None


def check_project(settings):
    project_id = settings["project_id"]
    project, _ = request_json("GET", f"/v1/project/{project_id}", settings["api_key"], "project_mismatch")
    expected = {"id": project_id, "name": PUBLISHER.PROJECT_NAME, "deleted_at": None}
    if not isinstance(project, dict) or any(key not in project or project[key] != value
                                            for key, value in expected.items()):
        raise AnalysisError("project_mismatch")


def next_cursor(body_value, header_values):
    values = list(header_values)
    if body_value is not None:
        values.append(body_value)
    if any(not isinstance(value, str) or not value or len(value) > MAX_CURSOR
           or CURSOR_CONTROL.search(value) for value in values):
        raise AnalysisError("pagination_unverified")
    if any(value != values[0] for value in values):
        raise AnalysisError("pagination_unverified")
    return values[0] if values else None


def nonempty_string(value):
    return isinstance(value, str) and bool(value)


def validate_row(row, run_id):
    if not isinstance(row, dict) or row.keys() != ROW_KEYS or not nonempty_string(row["span_id"]):
        raise AnalysisError("invalid_rows")
    parents = row["span_parents"]
    if parents is not None and (not isinstance(parents, list)
                                or any(not nonempty_string(parent) for parent in parents)):
        raise AnalysisError("invalid_rows")
    attributes, metadata, metrics = (row[key] for key in ("span_attributes", "metadata", "metrics"))
    if (not isinstance(attributes, dict) or not isinstance(metadata, dict)
            or metadata.get("pilot_run_id") != run_id
            or (metrics is not None and not isinstance(metrics, dict))):
        raise AnalysisError("invalid_rows")
    kind, name = attributes.get("type"), attributes.get("name")
    if (not nonempty_string(kind)
            or (name is not None and not nonempty_string(name))
            or (kind != "log" and name is None)
            or (kind == "llm") != (name == MODEL_SPAN)):
        raise AnalysisError("invalid_rows")


def read_rows(settings, run_id):
    base_query = (f"SELECT {SELECT} FROM project_logs('{settings['project_id']}') "
                  f"WHERE metadata.pilot_run_id='{run_id}' "
                  f"ORDER BY _pagination_key DESC LIMIT {PAGE_ROWS}")
    rows = []
    cursor = None
    cursors_seen, model_requests = set(), set()
    span_types = {}
    for _ in range(MAX_PAGES):
        query = base_query if cursor is None else base_query + " OFFSET '" + cursor.replace("'", "''") + "'"
        body, headers = request_json("POST", "/btql", settings["api_key"], "query_failed",
                                     {"query": query, "fmt": "json"})
        if not isinstance(body, dict) or not isinstance(body.get("data"), list):
            raise AnalysisError("invalid_rows")
        page_rows = body["data"]
        if len(page_rows) > PAGE_ROWS:
            raise AnalysisError("pagination_unverified")
        for row in page_rows:
            validate_row(row, run_id)
            kind = row["span_attributes"]["type"]
            if kind == "log":
                continue
            span = row["span_id"]
            previous = span_types.get(span)
            if previous is not None and "llm" in (kind, previous):
                raise AnalysisError("invalid_rows")
            span_types[span] = kind
            request = row["metadata"].get("request_id")
            if kind == "llm" and nonempty_string(request):
                if request in model_requests:
                    raise AnalysisError("invalid_rows")
                model_requests.add(request)
        rows.extend(page_rows)
        cursor = next_cursor(body.get("cursor"), headers)
        if cursor is None:
            return rows
        if cursor in cursors_seen:
            raise AnalysisError("pagination_unverified")
        cursors_seen.add(cursor)
    raise AnalysisError("pagination_unverified")


def start_seconds(row):
    value = (row["metrics"] or {}).get("start")
    if type(value) is int and value >= 0:
        return Fraction(value)
    if type(value) is float and value >= 0 and math.isfinite(value):
        return Fraction(str(value))
    return None


def token_count(value, cap):
    if isinstance(value, str) and value.isascii() and value.isdecimal():
        digits = value.lstrip("0")
        value = int(digits or "0") if len(digits) <= len(str(cap)) else None
    return value if type(value) is int and 0 <= value <= cap else None


def call_tokens(row):
    metrics = row["metrics"] or {}
    tokens = {
        field: token_count(metrics.get(metric), MAX_TOKENS * (3 if field == "input_tokens" else 1))
        for field, metric in TOKEN_FIELDS.items()
    }
    tokens["uncached_input_tokens"] = token_count(row["metadata"].get("input_tokens"), MAX_TOKENS)
    parts = [tokens[field] for field in INPUT_PARTS]
    total = tokens["input_tokens"]
    if total is not None and None not in parts and total != sum(parts):
        for field in ("input_tokens", *INPUT_PARTS):
            tokens[field] = None
    return tokens


def allowed_label(value, vocabulary):
    return value if isinstance(value, str) and value in vocabulary else None


def tips_for(calls):
    tips = []
    suggestions = [call["ordinal"] for call in calls if call["role"] == "suggestion"]
    if suggestions:
        tips.append({
            "pattern": "suggestion_followup",
            "call_ordinals": suggestions,
            "change": "Repeat the same brief task with prompt suggestions enabled and disabled where supported.",
            "measure": "Check whether the suggestion call appears and compare observed input and output token buckets.",
            "quality_check": "Apply the same answer-quality checklist to both runs.",
        })
    cache_writes = [call["ordinal"] for call in calls if (call["tokens"]["cache_write_input_tokens"] or 0) > 0]
    if cache_writes:
        tips.append({
            "pattern": "context_cache_creation",
            "call_ordinals": cache_writes,
            "change": "Start an otherwise equivalent fresh task with only the files needed for that task.",
            "measure": "Compare observed cache-write input.",
            "quality_check": "Compare answer quality using the same checklist.",
        })
    return tips


def observed(rows):
    parents_by_id, models, tool_starts, usable_starts, api_requests = {}, [], [], [], set()
    for row in rows:
        attributes, metadata = row["span_attributes"], row["metadata"]
        if attributes["type"] == "log":
            request = metadata.get("request_id")
            if metadata.get("event.name") == "api_request" and nonempty_string(request):
                api_requests.add(request)
            continue
        name = attributes["name"]
        kind = PARENT_KINDS.get(name)
        if kind is None:
            continue
        parents_by_id.setdefault(row["span_id"], []).append(kind)
        start = start_seconds(row)
        if start is not None:
            usable_starts.append(start)
        if name == MODEL_SPAN:
            models.append((start, row))
        elif name == TOOL_EXECUTION:
            tool_starts.append(start)
    if not models:
        raise AnalysisError("no_model_spans")
    first_start = min(usable_starts, default=None)

    def elapsed(start):
        return int((start - first_start) * 1000) if start is not None else None

    models.sort(key=lambda entry: (entry[0] is None, entry[0], entry[1]["span_id"]))
    calls = []
    for ordinal, (start, row) in enumerate(models, 1):
        metadata = row["metadata"]
        source = allowed_label(metadata.get("query_source_safe"), SOURCES)
        parent_ids = row["span_parents"] or []
        parent_kinds = [kind for parent in parent_ids for kind in parents_by_id.get(parent, ())]
        parent_kind = "none" if not parent_ids else "unavailable"
        if len(parent_kinds) == 1:
            parent_kind = parent_kinds[0]
        model = metadata.get("native_model")
        request = metadata.get("request_id")
        success = metadata.get("success")
        calls.append({
            "ordinal": ordinal,
            "start_ms": elapsed(start),
            "model": model if isinstance(model, str) and PUBLISHER.MODEL.fullmatch(model) else None,
            "source": source,
            "role": SOURCE_ROLES.get(source, "unknown"),
            "context": allowed_label(metadata.get("llm_request.context"), CONTEXTS),
            "parent_kind": parent_kind,
            "success": success if type(success) is bool else None,
            "api_log_matched": request in api_requests if nonempty_string(request) else None,
            "tokens": call_tokens(row),
        })
    subtotals = {}
    for field in (*TOKEN_FIELDS, "uncached_input_tokens"):
        values = [call["tokens"][field] for call in calls]
        subtotals[field] = sum(values) if None not in values else None
    return {
        "calls": calls,
        "tool_execution_start_ms": [elapsed(start) for start in
                                    sorted(tool_starts, key=lambda start: (start is None, start))],
        "observed_tokens": subtotals,
        "tips": tips_for(calls),
    }


def main(argv=None):
    parser = PrivateParser(description=__doc__ + " Reports observed evidence only.", allow_abbrev=False)
    parser.add_argument("--run-id", required=True, help="Exact Claude Cloud pilot run identifier.")
    parser.add_argument("--connection-file", required=True, metavar="ABSOLUTE_JSON",
                        help="Owner-only Braintrust connection file outside every worktree.")
    output = {
        "schema": SCHEMA, "status": "observed", "reason": None, "coverage": None,
        "complete": False, "whole_session_totals": None, "calls": [],
        "tool_execution_start_ms": [], "observed_tokens": None, "tips": [],
    }
    try:
        args = parser.parse_args(argv)
        if not RUN_ID.fullmatch(args.run_id) or not Path(args.connection_file).is_absolute():
            raise AnalysisError("invalid_arguments")
        try:
            settings = PUBLISHER.connection(args.connection_file, PUBLISHER.worktrees())
        except (PUBLISHER.InvalidSource, OSError, ValueError, RecursionError, subprocess.SubprocessError):
            raise AnalysisError("invalid_arguments") from None
        check_project(settings)
        report = observed(read_rows(settings, args.run_id))
        rendered = json.dumps(dict(output, coverage="observed_window", **report), allow_nan=False)
    except (AnalysisError, ValueError) as error:
        reason = error.args[0] if isinstance(error, AnalysisError) else "invalid_rows"
        if reason == "invalid_arguments":
            status, code = "invalid_input", 2
        elif reason in {"no_model_spans", "pagination_unverified"}:
            status, code = "insufficient_evidence", 3
        else:
            status, code = "source_error", 4
        print(json.dumps(dict(output, status=status, reason=reason)))
        return code
    print(rendered)
    return 0


if __name__ == "__main__":
    sys.exit(main())
