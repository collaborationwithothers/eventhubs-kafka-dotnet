#!/usr/bin/env python3
"""Read back one streamed local Claude Code session from Braintrust and report aggregates only."""

import argparse
from collections import deque
from datetime import datetime, timedelta, timezone
from fractions import Fraction
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import time
from types import SimpleNamespace
import urllib.error
import urllib.request


SETTINGS = runpy.run_path(str(Path(__file__).resolve().with_name("repository-settings.py")))["load"]()
CLOUD = SimpleNamespace(**runpy.run_path(str(Path(__file__).with_name("analyze-claude-cloud-usage.py"))))
PUBLISHER = CLOUD.PUBLISHER

SCHEMA = "factory-claude-local-usage-v2"
REPOSITORY_URL = f"https://github.com/{SETTINGS['repository']}"
SELECT = "id,created,span_attributes,input,output,error,context,metadata,metrics"
PAGE_ROWS = 50
MAX_PAGES = 200
# Braintrust refuses an organization's 21st SQL query in a minute; stay below that so other clients fit too.
# https://docs.braintrust.dev/kb/btql-rate-limits
PACE_QUERIES = 15
PACE_SECONDS = 60
MAX_PAGE_REFUSALS = 3
MAX_RUN_REFUSALS = 10
REFUSAL_WAIT = 60
RETRY_AFTER = re.compile(r"[0-9]+(?:\.[0-9]+)?")
MAX_RESPONSE_BYTES = 8 * 1024 * 1024
MAX_WINDOW = timedelta(hours=24)
MAX_RAW_FILES = 4000
MAX_RAW_BYTES = 2 * 1024 * 1024 * 1024
MAX_TOKENS = 10**12
MARGIN = Fraction(3)

SESSION_ID = re.compile(r"[A-Za-z0-9-]{1,128}")
UTC_TIME = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?Z")
VERSION = re.compile(r"[0-9A-Za-z.+-]{1,32}")
AGENT_LABEL = re.compile(r"[A-Za-z0-9._: -]{1,64}")

PARTS = ("startup", "file_reads", "tool_output", "assistant", "user")
# The terminal reports the main thread as `repl_main_thread`; the desktop Code tab reports it as `sdk`.
MAIN_SOURCES = ("repl_main_thread", "sdk")
EXPECTED_FIELDS = {
    "api_request": ("model", "input_tokens", "output_tokens", "cache_read_tokens",
                    "cache_creation_tokens", "request_id", "query_source"),
    "user_prompt": ("prompt_length", "prompt.id"),
    "tool_result": ("tool_name", "tool_use_id", "success"),
    "assistant_response": ("response_length", "model"),
}
REQUIRED_EVENTS = ("api_request", "user_prompt", "tool_result")
# Claude Code sets the resource `service.name` by surface; Braintrust keeps resource attributes under
# `context.otel.resource.attributes`, with dotted keys stored flat (read from live rows on 2026-12-13).
# https://code.claude.com/docs/en/monitoring-usage ("Service information")
SURFACES = {"claude-code": "terminal", "claude-code-desktop": "desktop"}
TOKEN_FIELDS = (("input", "input_tokens"), ("output", "output_tokens"),
                ("cache_read", "cache_read_tokens"), ("cache_creation", "cache_creation_tokens"))

MISSING = object()
EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


class Failure(Exception):
    """A fixed-vocabulary reason; it never carries input, paths or row content."""


class RawCap(Exception):
    pass


class Refused(Exception):
    """Braintrust answered a query with HTTP 429; `wait` is the pause before the same query is sent again."""

    def __init__(self, wait):
        super().__init__()
        self.wait = wait


class PrivateParser(argparse.ArgumentParser):
    def error(self, _message):
        raise Failure("invalid_arguments")


def lookup(mapping, key):
    """Read a dotted key stored flat first, then as a nested path."""
    if not isinstance(mapping, dict):
        return MISSING
    if key in mapping:
        return mapping[key]
    node = mapping
    for part in key.split("."):
        if not isinstance(node, dict) or part not in node:
            return MISSING
        node = node[part]
    return node


def field(row, key):
    for source in ("metadata", "input", "output"):
        value = lookup(row.get(source), key)
        if value is not MISSING and value is not None:
            return value
    return MISSING


def meta(row, key):
    value = lookup(row["metadata"], key)
    return MISSING if value is None else value


def count(value):
    if isinstance(value, str) and value.isascii() and value.isdecimal() and len(value) <= 13:
        value = int(value)
    if type(value) is int and 0 <= value <= MAX_TOKENS:
        return value
    raise Failure("token_form")


def lenient_number(value):
    try:
        return count(value)
    except Failure:
        return 0


def refusal_wait(retry_after):
    # HTTP does not count surrounding spaces or tabs as part of a header value; Python keeps the trailing ones.
    value = (retry_after or "").strip(" \t")
    if RETRY_AFTER.fullmatch(value) and 0 < float(value) <= REFUSAL_WAIT:
        return float(value)
    return REFUSAL_WAIT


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
                raise Failure(failure)
            body = response.read(MAX_RESPONSE_BYTES + 1)
            if len(body) > MAX_RESPONSE_BYTES:
                raise Failure("response_too_large")
            return PUBLISHER.decode(body), response.headers.get_all("x-bt-cursor", [])
    except urllib.error.HTTPError as error:
        error.close()
        if error.code == 429:
            raise Refused(refusal_wait(error.headers.get("Retry-After"))) from None
        raise Failure(failure) from None
    except (http.client.HTTPException, OSError, ValueError, RecursionError):
        raise Failure(failure) from None


def cloud_call(function, *args):
    try:
        return function(*args)
    except CLOUD.AnalysisError as error:
        raise Failure(error.args[0] if error.args else "query_failed") from None


def parse_time(value):
    if not UTC_TIME.fullmatch(value):
        raise Failure("invalid_window")
    try:
        return datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError:
        raise Failure("invalid_window") from None


def check_window(since, until):
    start, end = parse_time(since), parse_time(until)
    if not start < end or end - start > MAX_WINDOW:
        raise Failure("invalid_window")


def event_key(row, index):
    stamp = meta(row, "event.timestamp")
    moment = None
    if isinstance(stamp, str):
        try:
            moment = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
            if moment.tzinfo is None:
                moment = moment.replace(tzinfo=timezone.utc)
        except ValueError:
            moment = None
    sequence = meta(row, "event.sequence")
    try:
        sequence = count(sequence)
    except Failure:
        sequence = 0
    return (0 if moment is not None else 1, moment or EPOCH, sequence, index)


class QueryPacer:
    """Send one run's queries no faster than the limit, resending a refused one within both refusal caps."""

    def __init__(self, api_key):
        self.api_key = api_key
        self.starts = deque()
        self.refusals = 0

    def wait_for_slot(self):
        while len(self.starts) >= PACE_QUERIES:
            delay = self.starts[0] + PACE_SECONDS - time.monotonic()
            if delay > 0:
                time.sleep(delay)
            else:
                self.starts.popleft()
        self.starts.append(time.monotonic())

    def query(self, text):
        refused_in_a_row = 0
        while True:
            self.wait_for_slot()
            try:
                return request_json("POST", "/btql", self.api_key, "query_failed", {"query": text, "fmt": "json"})
            except Refused as refused:
                refused_in_a_row += 1
                self.refusals += 1
                if refused_in_a_row > MAX_PAGE_REFUSALS or self.refusals > MAX_RUN_REFUSALS:
                    raise Failure("rate_limited") from None
                time.sleep(refused.wait)


def read_rows(settings, session_id, since, until):
    query = (f"SELECT {SELECT} FROM project_logs('{settings['project_id']}') "
             f"WHERE created >= '{since}' AND created < '{until}' "
             f"AND metadata.\"session.id\" = '{session_id}' "
             f"ORDER BY _pagination_key DESC LIMIT {PAGE_ROWS}")
    counted = []
    cursor, seen = None, set()
    pacer = QueryPacer(settings["api_key"])
    for _ in range(MAX_PAGES):
        text = query if cursor is None else query + " OFFSET '" + cursor.replace("'", "''") + "'"
        body, headers = pacer.query(text)
        if not isinstance(body, dict) or not isinstance(body.get("data"), list):
            raise Failure("invalid_rows")
        page = body["data"]
        if len(page) > PAGE_ROWS:
            raise Failure("pagination_unverified")
        for row in page:
            if not isinstance(row, dict) or not isinstance(row.get("metadata"), dict):
                raise Failure("invalid_rows")
            if (meta(row, "session.id") == session_id
                    and meta(row, "vcs.repository.url.full") == REPOSITORY_URL):
                counted.append(row)
        cursor = cloud_call(CLOUD.next_cursor, body.get("cursor"), headers)
        if cursor is None:
            return counted
        if cursor in seen:
            raise Failure("pagination_unverified")
        seen.add(cursor)
    raise Failure("page_cap")


def agent_of(row):
    value = meta(row, "agent_id")
    return value if isinstance(value, str) and value else None


def event_of(row):
    value = meta(row, "event.name")
    return value if isinstance(value, str) else None


def label_of(rows):
    for row in rows:
        name = meta(row, "agent.name")
        if isinstance(name, str) and name:
            return name if AGENT_LABEL.fullmatch(name) else "unnamed"
    return "unnamed"


def sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def summarize_agents(ordered):
    groups = {}
    for row in ordered:
        if event_of(row) == "api_request":
            groups.setdefault(agent_of(row), []).append(row)
        else:
            groups.setdefault(agent_of(row), [])
    groups.setdefault(None, [])
    agents = []
    totals = {name: 0 for name, _ in TOKEN_FIELDS}
    calls = 0
    for agent_id, rows in groups.items():
        tokens = {name: 0 for name, _ in TOKEN_FIELDS}
        for row in rows:
            for name, key in TOKEN_FIELDS:
                value = meta(row, key)
                if value is not MISSING:
                    tokens[name] += count(value)
        calls += len(rows)
        for name in tokens:
            totals[name] += tokens[name]
        agents.append({
            "label": "main" if agent_id is None else label_of(rows),
            "agent_sha256": None if agent_id is None else sha256(agent_id),
            "calls": len(rows), "tokens": tokens,
        })
    agents.sort(key=lambda item: (item["agent_sha256"] is not None, item["label"], item["agent_sha256"] or ""))
    return calls, totals, agents


def surface_of(row):
    """The row's surface, `terminal` or `desktop`, or None when the resource `service.name` is absent or unknown."""
    node = row.get("context")
    for part in ("otel", "resource", "attributes"):
        node = node.get(part) if isinstance(node, dict) else None
    value = node.get("service.name") if isinstance(node, dict) else None
    return SURFACES.get(value) if isinstance(value, str) else None


def session_surface(ordered):
    surfaces = {surface_of(row) for row in ordered}
    return surfaces.pop() if len(surfaces) == 1 and None not in surfaces else None


def field_check(ordered):
    missing = set()
    seen = set()
    for row in ordered:
        name = event_of(row)
        seen.add(name)
        for key in EXPECTED_FIELDS.get(name, ()):
            if field(row, key) is MISSING:
                missing.add(f"{name}:{key}")
        # Claude Code leaves the size out when a tool call fails, so only a successful result must carry it.
        succeeded = field(row, "success")
        if name == "tool_result" and (succeeded is True or succeeded == "true") \
                and field(row, "tool_result_size_bytes") is MISSING:
            missing.add("tool_result:tool_result_size_bytes")
    missing.update(f"{name}:*" for name in REQUIRED_EVENTS if name not in seen)
    surfaces = {surface_of(row) for row in ordered}
    if None in surfaces:
        missing.add("resource:service.name")
    if len(surfaces - {None}) > 1:
        missing.add("resource:service.name:mixed")
    return {"status": "failed" if missing else "passed", "missing": sorted(missing)}


def split_counted(row):
    return meta(row, "query_source") in MAIN_SOURCES or agent_of(row) is not None


def event_split(ordered):
    groups = {}
    for row in ordered:
        groups.setdefault(agent_of(row), []).append(row)
    totals = {part: Fraction(0) for part in PARTS}
    for rows in groups.values():
        first = None
        read = other = earlier = prompts = Fraction(0)
        for row in rows:
            name = event_of(row)
            if name == "api_request" and split_counted(row):
                request_input = sum(count(meta(row, key)) if meta(row, key) is not MISSING else 0
                                    for key in ("input_tokens", "cache_read_tokens", "cache_creation_tokens"))
                if first is None:
                    first = request_input
                totals["startup"] += first
                totals["file_reads"] += read
                totals["tool_output"] += other
                totals["assistant"] += earlier
                totals["user"] += prompts
                value = meta(row, "output_tokens")
                earlier += count(value) if value is not MISSING else 0
            elif first is not None and name == "tool_result":
                size = Fraction(lenient_number(meta(row, "tool_result_size_bytes")), 4)
                if meta(row, "tool_name") == "Read":
                    read += size
                else:
                    other += size
            elif first is not None and name == "user_prompt":
                prompts += Fraction(lenient_number(meta(row, "prompt_length")), 4)
    return totals


def shares(totals):
    total = sum(totals.values())
    if total == 0:
        return None
    return {part: Fraction(totals[part] * 100) / total for part in PARTS}


def percent(value):
    return round(float(value), 1)


def percentages(share_map):
    return None if share_map is None else {part: percent(share_map[part]) for part in PARTS}


def ranking(share_map):
    return sorted(PARTS, key=lambda part: (-share_map[part], PARTS.index(part)))


def compare(event_shares, raw_shares):
    events, raw = ranking(event_shares), ranking(raw_shares)
    working, settled = list(raw), []
    for index in range(3):
        higher, lower = raw[index], raw[index + 1]
        if raw_shares[higher] - raw_shares[lower] < MARGIN and events.index(lower) < events.index(higher):
            position = working.index(higher)
            if working.index(lower) == position + 1:
                working[position], working[position + 1] = lower, higher
                settled.append([higher, lower])
    return events[:3] == working[:3], settled, events[:3], raw[:3]


def serialized(value):
    return len(json.dumps(value, ensure_ascii=False, separators=(",", ":")))


def string_chars(text):
    return len(json.dumps(text, ensure_ascii=False)) - 2


def text_pieces(message):
    content = message.get("content") if isinstance(message, dict) else None
    if isinstance(content, str):
        return [content]
    if isinstance(content, list):
        return [block["text"] for block in content
                if isinstance(block, dict) and block.get("type") == "text" and isinstance(block.get("text"), str)]
    return []


DOCUMENT_START = re.compile(r"^Contents of ", re.MULTILINE)
DOCUMENT_HEADER = re.compile(r"Contents of (.+?) \(")


def repository_document_chars(message, roots):
    total = 0
    for text in text_pieces(message):
        starts = [match.start() for match in DOCUMENT_START.finditer(text)]
        for index, start in enumerate(starts):
            end = starts[index + 1] if index + 1 < len(starts) else len(text)
            line_end = text.find("\n", start)
            header = DOCUMENT_HEADER.match(text[start:end if line_end < 0 else line_end])
            if header and any(header.group(1) == root or header.group(1).startswith(root + "/")
                              for root in roots):
                total += string_chars(text[start:end])
    return total


def measure(body, roots):
    messages = [message for message in body.get("messages", []) if isinstance(message, dict)] \
        if isinstance(body.get("messages"), list) else []
    names, repl = {}, False
    for message in messages:
        content = message.get("content")
        if message.get("role") == "assistant" and isinstance(content, list):
            for block in content:
                if isinstance(block, dict) and block.get("type") == "tool_use":
                    if isinstance(block.get("id"), str):
                        names[block["id"]] = block.get("name")
                    repl = repl or block.get("name") == "REPL"
    system_tools = sum(serialized(body[key]) for key in ("system", "tools") if key in body)
    parts = {part: 0 for part in PARTS}
    parts["startup"] = system_tools + (serialized(messages[0]) if messages else 0)
    for message in messages[1:]:
        content = message.get("content")
        if message.get("role") == "assistant":
            parts["assistant"] += serialized(content)
        elif message.get("role") == "user":
            for block in content if isinstance(content, list) else [content]:
                if isinstance(block, dict) and block.get("type") == "tool_result":
                    used = block.get("tool_use_id")
                    is_read = isinstance(used, str) and names.get(used) == "Read"
                    parts["file_reads" if is_read else "tool_output"] += serialized(block)
                else:
                    parts["user"] += serialized(block)
    documents = repository_document_chars(messages[0], roots) if messages else 0
    return parts, system_tools, documents, repl


def read_index(raw_root):
    path = raw_root / "index.jsonl"
    try:
        info = path.lstat()
        if not path.is_file() or path.is_symlink():
            raise Failure("raw_invalid")
        if info.st_size > MAX_RAW_BYTES:
            raise RawCap
        rows = []
        with open(path, "rb") as source:
            for line in source:
                if line.strip():
                    row = PUBLISHER.decode(line)
                    if not isinstance(row, dict):
                        raise Failure("raw_invalid")
                    rows.append(row)
        return rows, info.st_size
    except (OSError, ValueError, RecursionError):
        raise Failure("raw_invalid") from None


def raw_file(raw_root, name):
    """Resolve an index path inside the raw directory, or fail without naming it."""
    try:
        path = Path(name)
        path = (path if path.is_absolute() else raw_root / path).resolve(strict=True)
    except (OSError, ValueError, RuntimeError):
        raise Failure("raw_invalid") from None
    if not path.is_relative_to(raw_root) or not path.is_file():
        raise Failure("raw_invalid")
    return path


class RawReader:
    """Reads each raw file once, and only after charging it against the file and byte caps.

    Every counted index row is charged once, as before message threads. A file read only to rebuild a
    thread is charged once. A counted request's file that a thread reaches before its own row is charged
    then, and that row uses the charge instead of paying again. The file cap is checked before a name's
    type or path, so a run past the cap ends as raw_cap whatever the remaining rows name.
    """

    def __init__(self, raw_root, used, counted_names):
        self.raw_root, self.used, self.files = raw_root, used, 0
        self.counted_names = counted_names
        self.row_charged, self.prepaid, self.chain_charged = set(), {}, set()
        self.sizes, self.bodies = {}, {}

    def gate(self):
        if self.files >= MAX_RAW_FILES:
            raise RawCap

    def size(self, path):
        if path not in self.sizes:
            try:
                self.sizes[path] = path.stat().st_size
            except OSError:
                raise Failure("raw_invalid") from None
        return self.sizes[path]

    def charge(self, name):
        self.gate()
        if not isinstance(name, str):
            raise Failure("raw_invalid")
        path = raw_file(self.raw_root, name)
        if self.size(path) > MAX_RAW_BYTES - self.used:
            raise RawCap
        self.files += 1
        self.used += self.size(path)
        return path

    def body(self, path):
        if path not in self.bodies:
            try:
                body = json.loads(path.read_bytes())
            except (OSError, ValueError, RecursionError):
                raise Failure("raw_invalid") from None
            if not isinstance(body, dict):
                raise Failure("raw_invalid")
            self.bodies[path] = body
        return self.bodies[path]

    def counted(self, name):
        if isinstance(name, str) and self.prepaid.get(name):
            self.prepaid[name] -= 1
            path = raw_file(self.raw_root, name)
        else:
            path = self.charge(name)
        self.row_charged.add(name)
        return self.body(path)

    def chained(self, name):
        if not isinstance(name, str):
            self.gate()
            raise Failure("raw_invalid")
        if name in self.counted_names:
            paid = name in self.row_charged or name in self.prepaid
            if not paid:
                self.prepaid[name] = 1
        else:
            paid = name in self.chain_charged
            self.chain_charged.add(name)
        path = raw_file(self.raw_root, name) if paid else self.charge(name)
        return self.body(path)


def link_of(body):
    """The response a request file continues, from Claude Code's top-level field or the API's `thread` form."""
    top = body.get("previous_message_id")
    if top is not None and not isinstance(top, str):
        raise Failure("raw_invalid")
    thread = body.get("thread")
    if isinstance(thread, dict) and thread.get("type") == "continue":
        nested = thread.get("previous_message_id")
        if not isinstance(nested, str) or (top is not None and top != nested):
            raise Failure("raw_invalid")
        return nested
    return top


def messages_of(body):
    return list(body["messages"]) if isinstance(body.get("messages"), list) else []


class Threads:
    """Rebuilds the full request of a message-thread continue file.

    https://platform.claude.com/docs/en/build-with-claude/message-threads: a continue request sends only
    the messages since the previous response, and the thread keeps the create request's `system` and `tools`.
    The walk is a loop, not recursion, because a thread can be longer than Python's recursion limit.
    """

    def __init__(self, reader, rows):
        self.reader, self.rows = reader, rows
        # message_id -> (root request, previous message_id or None, its request's messages, its response content)
        self.nodes = {}

    def step(self, message_id):
        row = self.rows[message_id]
        request = self.reader.chained(row.get("request_file"))
        response = self.reader.chained(row.get("response_file"))
        if not isinstance(response.get("content"), list):
            raise Failure("raw_invalid")
        return request, response

    def full(self, body):
        link = link_of(body)
        if link is None:
            return body
        current, pending, chain = link, [], set()
        while current is not None and current not in self.nodes:
            if current not in self.rows or current in chain:
                raise Failure("raw_invalid")
            chain.add(current)
            request, response = self.step(current)
            pending.append((current, request, response))
            current = link_of(request)
        root = pending[-1][1] if current is None else self.nodes[current][0]
        for message_id, request, response in reversed(pending):
            self.nodes[message_id] = (root, link_of(request), messages_of(request), response["content"])
        segments, current = [messages_of(body)], link
        while current is not None:
            _, previous, messages, content = self.nodes[current]
            segments.append([{"role": "assistant", "content": content}])
            segments.append(messages)
            current = previous
        rebuilt = {key: root[key] for key in ("system", "tools") if key in root}
        rebuilt["messages"] = [message for segment in reversed(segments) for message in segment]
        return rebuilt


def raw_split(raw_root, session_id, split_ids, all_ids, roots):
    index, used = read_index(raw_root)
    rows = [row for row in index if row.get("session_id") == session_id]
    by_message = {}
    for row in rows:
        message_id = row.get("message_id")
        if isinstance(message_id, str):
            if message_id in by_message:
                raise Failure("raw_invalid")
            by_message[message_id] = row
    counted_names = {row["request_file"] for row in rows
                     if isinstance(row.get("request_id"), str) and row["request_id"] in split_ids
                     and isinstance(row.get("request_file"), str)}
    reader = RawReader(raw_root, used, counted_names)
    threads = Threads(reader, by_message)
    totals = {part: 0 for part in PARTS}
    sections = {"system_and_tools": 0, "repository_documents": 0}
    unmatched = main = 0
    repl = False
    seen = set()
    for row in rows:
        request_id = row.get("request_id")
        if not isinstance(request_id, str):
            raise Failure("raw_invalid")
        if request_id in split_ids:
            if request_id in seen:
                raise Failure("raw_invalid")
            seen.add(request_id)
            body = threads.full(reader.counted(row.get("request_file")))
            parts, system_tools, documents, has_repl = measure(body, roots)
            for part in PARTS:
                totals[part] += parts[part]
            sections["system_and_tools"] += system_tools
            sections["repository_documents"] += documents
            repl = repl or has_repl
            main += split_ids[request_id] is None
        elif request_id not in all_ids:
            unmatched += 1
    startup = totals["startup"]
    startup_split = None
    if startup:
        other = startup - sections["system_and_tools"] - sections["repository_documents"]
        startup_split = {"system_and_tools": percent(Fraction(sections["system_and_tools"] * 100, startup)),
                         "repository_documents": percent(Fraction(sections["repository_documents"] * 100, startup)),
                         "other": percent(Fraction(other * 100, startup))}
    return totals, startup_split, unmatched, main, repl, len(seen) == len(split_ids)


def analyze(rows, args, raw_root, roots):
    ordered = [row for _, row in sorted(((event_key(row, index), row) for index, row in enumerate(rows)),
                                        key=lambda item: item[0])]
    calls, totals, agents = summarize_agents(ordered)
    if not ordered:
        raise Failure("no_counted_rows")
    versions = (meta(row, "app.version") for row in ordered)
    version = next((value for value in versions if isinstance(value, str) and VERSION.fullmatch(value)), None)
    checks = field_check(ordered)
    event_totals = shares(event_split(ordered))
    report = {
        "claude_code_version": version, "surface": session_surface(ordered), "calls": calls, "tokens": totals, "agents": agents,
        "split_events": percentages(event_totals), "split_raw": None, "startup_split_raw": None,
        "field_check": checks, "reason": None,
        "rank_check": {"status": "not_run", "events_top3": None if event_totals is None else ranking(event_totals)[:3],
                       "raw_top3": None, "settled_by_raw": [], "raw_unmatched": None, "main_raw_requests": None},
    }
    if raw_root is None:
        return report
    split_ids = {meta(row, "request_id"): agent_of(row) for row in ordered
                 if event_of(row) == "api_request" and split_counted(row)
                 and isinstance(meta(row, "request_id"), str)}
    all_ids = {meta(row, "request_id") for row in ordered
               if event_of(row) == "api_request" and isinstance(meta(row, "request_id"), str)}
    rank = report["rank_check"]
    try:
        raw_totals, startup_split, unmatched, main, repl, covered = raw_split(
            raw_root, args.session_id, split_ids, all_ids, roots)
    except RawCap:
        report["reason"] = "raw_cap"
        return report
    raw_shares = shares(raw_totals)
    report.update(split_raw=percentages(raw_shares), startup_split_raw=startup_split)
    rank.update(raw_unmatched=unmatched, main_raw_requests=main,
                raw_top3=None if raw_shares is None else ranking(raw_shares)[:3])
    if repl:
        report["reason"] = "code_mode"
    elif raw_shares is None or event_totals is None or not covered:
        rank["status"] = "failed"
    else:
        passed, settled, _, _ = compare(event_totals, raw_shares)
        rank.update(status="passed" if passed else "failed", settled_by_raw=settled)
    return report


def blank_packet(session_id):
    return {
        "schema": SCHEMA, "status": "observed", "reason": None,
        "recorded_on": datetime.now(timezone.utc).date().isoformat(), "claude_code_version": None, "surface": None,
        "session_sha256": sha256(session_id) if isinstance(session_id, str) and SESSION_ID.fullmatch(session_id) else None,
        "calls": None, "tokens": None, "agents": [], "split_events": None, "split_raw": None,
        "startup_split_raw": None, "rank_check": None, "field_check": None,
    }


def validate(args):
    if not SESSION_ID.fullmatch(args.session_id):
        raise Failure("invalid_session_id")
    check_window(args.since, args.until)
    if (args.raw_dir is None) != (args.workdir is None):
        raise Failure("invalid_pairing")
    if args.workdir is not None and (not os.path.isabs(args.workdir) or not os.path.isdir(args.workdir)):
        raise Failure("invalid_workdir")
    if not os.path.isabs(args.connection_file) or (args.raw_dir is not None and not os.path.isabs(args.raw_dir)):
        raise Failure("invalid_path")
    try:
        roots = PUBLISHER.worktrees()
        settings = PUBLISHER.connection(args.connection_file, roots)
        raw_root = None
        if args.raw_dir is not None:
            raw_root = PUBLISHER.private_path(args.raw_dir, roots, directory=True)
    except (PUBLISHER.InvalidSource, OSError, ValueError, RecursionError, subprocess.SubprocessError):
        raise Failure("invalid_path") from None
    return settings, raw_root


def main(argv=None):
    parser = PrivateParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--session-id", required=True, help="Claude Code session ID.")
    parser.add_argument("--since", required=True, metavar="UTC", help="RFC 3339 UTC start, ending Z.")
    parser.add_argument("--until", required=True, metavar="UTC", help="RFC 3339 UTC end, ending Z; at most 24 hours later.")
    parser.add_argument("--connection-file", required=True, metavar="ABSOLUTE_JSON",
                        help="Owner-only Braintrust connection file outside every worktree.")
    parser.add_argument("--raw-dir", metavar="ABSOLUTE_DIR",
                        help="Owner-only raw API body directory outside every worktree.")
    parser.add_argument("--workdir", metavar="ABSOLUTE_DIR",
                        help="Working directory of the measured session; required with --raw-dir.")
    packet = blank_packet(None)
    try:
        args = parser.parse_args(argv)
        packet = blank_packet(args.session_id)
        settings, raw_root = validate(args)
        cloud_call(CLOUD.check_project, settings)
        rows = read_rows(settings, args.session_id, args.since, args.until)
        roots = ()
        if args.workdir is not None:
            roots = tuple({os.path.normpath(args.workdir).rstrip("/") or "/",
                           os.path.realpath(args.workdir).rstrip("/") or "/"})
        report = analyze(rows, args, raw_root, roots)
        packet.update(report)
        failed = report["field_check"]["status"] == "failed" or report["rank_check"]["status"] == "failed"
        rendered, code = json.dumps(packet, allow_nan=False), 5 if failed else 0
    except Failure as error:
        reason = error.args[0]
        if reason in {"invalid_arguments", "invalid_session_id", "invalid_window", "invalid_pairing",
                      "invalid_workdir", "invalid_path"}:
            status, code = "invalid_input", 2
        elif reason in {"no_counted_rows", "pagination_unverified", "page_cap"}:
            status, code = "insufficient_evidence", 3
        else:
            status, code = "source_error", 4
        packet.update(status=status, reason=reason)
        rendered = json.dumps(packet, allow_nan=False)
    print(rendered)
    return code


if __name__ == "__main__":
    sys.exit(main())
