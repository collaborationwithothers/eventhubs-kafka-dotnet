"""Capture a bounded, metadata-only Claude Cloud segment for the factory pilot."""

import fcntl
import gzip
import hashlib
import http.server
import io
import json
import math
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time
from datetime import datetime, timezone
import urllib.error
import urllib.request
import uuid


TASK = "factory-claude-cloud"
API_ORIGIN = "https://api-eu.braintrust.dev"
PROJECT_NAME = "factory-telemetry-pilot"
PORT = 4318
CAP_SECONDS = 1800
MAX_RECORDS = 1000
MAX_BYTES = 20 * 1024 * 1024
MAX_REQUEST_BYTES = 2 * 1024 * 1024
MAX_RESPONSE_BYTES = 1024 * 1024
QUIET_SECONDS = 2
QUIET_LIMIT_SECONDS = 15
MAX_METRIC_SERIES = 128
MAX_METRIC_REQUESTS = 400
MAX_TRANSCRIPT_BYTES = 4 * 1024 * 1024
MAX_TRANSCRIPT_ROWS = 800
MAX_CLOSE_RESPONSES = 40
CLOSE_STATE = "close-state.json"
CLOSE_WITNESS = "close-witness.json"
TRANSCRIPT_TOKENS = (
    "input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens",
)
RELAY_TOKENS = ("input_tokens", "output_tokens", "cache_read_tokens", "cache_creation_tokens")
ROOT_CLOSE_SOURCES = frozenset({"sdk", "repl_main_thread"})
TRANSCRIPT_AUXILIARY_ROWS = frozenset({
    "api-request", "api-request-blob", "api-request-shape", "attachment", "atis-latch",
    "cost-state", "file-history-snapshot", "last-prompt", "mode", "progress",
    "queue-operation", "system", "tools-used",
})
TOKEN_TYPES = frozenset({"input", "output", "cacheRead", "cacheCreation"})
TOKEN_SOURCES = frozenset({
    "main", "subagent", "auxiliary", "plugin_model_complete", "plugin_model_classify",
})
END_REASONS = frozenset({"clear", "resume", "logout", "prompt_input_exit", "other"})
SPAN_NAMES = frozenset({
    "claude_code.interaction", "claude_code.llm_request", "claude_code.tool",
    "claude_code.tool.execution", "claude_code.tool.blocked_on_user",
    "claude_code.hook",
})
STRING_ATTRS = frozenset({
    "event.name", "request_id", "client_request_id", "session.id", "agent_id",
    "parent_agent_id", "gen_ai.system", "gen_ai.response.id",
    "gen_ai.operation.name", "gen_ai.conversation.id", "span.type",
    "query_source_safe", "llm_request.context", "tool_use_id",
    "gen_ai.tool.call.id", "parent.source",
})
COUNT_ATTRS = frozenset({
    "input_tokens", "output_tokens", "cache_read_tokens", "cache_creation_tokens",
    "cache_creation_1h_tokens", "cache_creation_5m_tokens",
    "gen_ai.usage.input_tokens", "gen_ai.usage.output_tokens",
    "gen_ai.usage.cache_read.input_tokens", "gen_ai.usage.cache_write.input_tokens",
    "gen_ai.usage.cache_creation.input_tokens",
})
MODEL_ATTRS = ("model", "gen_ai.request.model", "gen_ai.response.model")
MODEL_RE = re.compile(r"[A-Za-z0-9._:-]{1,128}\Z")
STRING_RE = re.compile(r"[A-Za-z0-9._:-]{1,256}\Z")
QUERY_SOURCES = frozenset({
    "sdk", "generate_session_title", "repl_main_thread",
    "agent.builtin.general-purpose", "agent.custom", "prompt_suggestion",
    "auto_mode", "agent_classifier", "agent_summary",
})
ID_RE = re.compile(r"[A-Za-z0-9_-]{1,256}\Z")
HOSTED_RE = re.compile(r"(?:session|cse)_[A-Za-z0-9]+\Z")
PROJECT_RE = re.compile(r"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}\Z")
HEX_RE = re.compile(r"[0-9a-fA-F]+\Z")
NO_PROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, message, headers, newurl):
        return None


REMOTE = urllib.request.build_opener(NoRedirect)


class CaptureError(Exception):
    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def hosted_digest(value):
    if not isinstance(value, str) or not HOSTED_RE.fullmatch(value):
        raise CaptureError("invalid_config")
    return digest("session_" + value.split("_", 1)[1])


def state_base():
    return Path.home() / ".cache" / "factory-claude-cloud-capture"


def state_dir():
    return state_base() / hosted_digest(os.environ.get("CLAUDE_CODE_REMOTE_SESSION_ID"))


def secure_dir(path):
    if path.is_symlink():
        raise CaptureError("scope_mismatch")
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    if path.stat().st_mode & 0o077:
        raise CaptureError("scope_mismatch")


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise CaptureError("scope_mismatch") from error


def write_json(path, value):
    temporary = path.with_name(path.name + ".tmp-" + uuid.uuid4().hex)
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
        json.dump(value, stream, separators=(",", ":"), sort_keys=True)
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)


def boot_digest():
    try:
        return hashlib.sha256(Path("/proc/sys/kernel/random/boot_id").read_bytes().strip()).hexdigest()
    except OSError as error:
        raise CaptureError("invalid_config") from error


def project_config():
    api = os.environ.get("BRAINTRUST_API_URL")
    project = os.environ.get("BRAINTRUST_PROJECT_ID", "")
    if api != API_ORIGIN or not PROJECT_RE.fullmatch(project):
        raise CaptureError("invalid_config")
    try:
        if str(uuid.UUID(project)) != project:
            raise CaptureError("invalid_config")
    except ValueError as error:
        raise CaptureError("invalid_config") from error
    return project


def alive(pid):
    if not isinstance(pid, int) or pid < 2:
        return False
    try:
        os.kill(pid, 0)
        return True
    except (OSError, ValueError):
        return False


def health(nonce=None):
    request = urllib.request.Request(
        f"http://127.0.0.1:{PORT}/health",
        headers={"X-Factory-Capture": nonce or ""},
    )
    try:
        with NO_PROXY.open(request, timeout=0.5) as response:
            if response.status != 200:
                return "foreign"
            return json.load(response)
    except urllib.error.HTTPError:
        return "foreign"
    except urllib.error.URLError as error:
        if isinstance(error.reason, (ConnectionRefusedError, TimeoutError)):
            return None
        raise CaptureError("listener_unavailable") from error
    except (ValueError, OSError):
        return "foreign"


def _attr_string(attribute):
    value = attribute.get("value", {})
    if not isinstance(value, dict):
        return None
    text = value.get("stringValue")
    return text if isinstance(text, str) else None


def _safe_attribute(attribute):
    if not isinstance(attribute, dict) or not isinstance(attribute.get("key"), str):
        return None
    key = attribute["key"]
    value = attribute.get("value")
    if not isinstance(value, dict):
        return None
    if key in STRING_ATTRS:
        text = _attr_string(attribute)
        fixed_values = {
            "event.name": {"api_request"},
            "llm_request.context": {"interaction", "tool", "standalone", "subagent"},
            "query_source_safe": {
                "sdk", "generate_session_title", "repl_main_thread",
                "agent.builtin.general-purpose", "agent.custom",
            },
        }
        if (text is not None and STRING_RE.fullmatch(text)
                and (key not in fixed_values or text in fixed_values[key])):
            return {"key": key, "value": {"stringValue": text}}
    if key in COUNT_ATTRS or key == "duration_ms":
        raw = value.get("intValue")
        if isinstance(raw, str) and raw.isascii() and raw.isdecimal():
            number = int(raw)
        elif isinstance(raw, int) and not isinstance(raw, bool):
            number = raw
        else:
            return None
        if 0 <= number <= 10**12:
            return {"key": key, "value": {"intValue": str(number)}}
    if key == "success" and isinstance(value.get("boolValue"), bool):
        return {"key": key, "value": {"boolValue": value["boolValue"]}}
    return None


def _model_query_source(attributes):
    candidates = [attribute for attribute in attributes
                  if isinstance(attribute, dict)
                  and attribute.get("key") == "query_source_safe"]
    if not candidates:
        return "absent", None
    if len(candidates) != 1:
        return "rejected", None
    value = _attr_string(candidates[0])
    if value is None or not STRING_RE.fullmatch(value) or value not in QUERY_SOURCES:
        return "rejected", None
    return "preserved", {"key": "query_source_safe", "value": {"stringValue": value}}


def _single_attempt(attributes):
    if not isinstance(attributes, list):
        return False
    values = [a.get("value") for a in attributes if isinstance(a, dict) and a.get("key") == "attempt"]
    if len(values) != 1 or not isinstance(values[0], dict):
        return False
    try:
        return _metric_integer(values[0].get("intValue"), 1) == 1
    except ValueError:
        return False


def _single_request_attempt(span, attributes):
    events = span.get("events")
    if not isinstance(events, list) or not _single_attempt(attributes):
        return False
    attempts = [event for event in events if isinstance(event, dict)
                and event.get("name") == "gen_ai.request.attempt"]
    return len(attempts) == 1 and _single_attempt(attempts[0].get("attributes"))


def _envelope(record, signal):
    fields = (
        ("traceId", "spanId", "parentSpanId", "kind", "startTimeUnixNano", "endTimeUnixNano")
        if signal == "traces" else
        ("traceId", "spanId", "timeUnixNano", "observedTimeUnixNano", "severityNumber")
    )
    result = {}
    for key in fields:
        value = record.get(key)
        if key in {"traceId", "spanId", "parentSpanId"}:
            if isinstance(value, str) and len(value) in {16, 32} and HEX_RE.fullmatch(value):
                result[key] = value
        elif isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= 10**21:
            result[key] = value
        elif isinstance(value, str) and value.isascii() and value.isdecimal() and len(value) <= 21:
            result[key] = value
    if signal == "traces":
        status = record.get("status", {})
        if isinstance(status, dict) and status.get("code") in {0, 1, 2}:
            result["status"] = {"code": status["code"]}
    return result


def sanitize(payload, signal, run_id):
    if not isinstance(payload, dict):
        raise ValueError("invalid OTLP object")
    root_key, scope_key, item_key = (
        ("resourceSpans", "scopeSpans", "spans") if signal == "traces"
        else ("resourceLogs", "scopeLogs", "logRecords")
    )
    roots = payload.get(root_key)
    if not isinstance(roots, list):
        raise ValueError("invalid OTLP roots")
    output_scopes = []
    kept = 0
    for root in roots:
        if not isinstance(root, dict) or not isinstance(root.get(scope_key), list):
            raise ValueError("invalid OTLP scope")
        for scope in root[scope_key]:
            if not isinstance(scope, dict) or not isinstance(scope.get(item_key), list):
                raise ValueError("invalid OTLP items")
            items = []
            for item in scope[item_key]:
                if not isinstance(item, dict) or not isinstance(item.get("attributes", []), list):
                    raise ValueError("invalid OTLP record")
                attrs = item.get("attributes", [])
                name = item.get("name")
                if signal == "traces":
                    if name not in SPAN_NAMES:
                        continue
                elif not any(
                    isinstance(a, dict) and a.get("key") == "event.name"
                    and _attr_string(a) == "api_request" for a in attrs
                ):
                    continue
                model_span = signal == "traces" and name == "claude_code.llm_request"
                filtered_attrs = (
                    [a for a in attrs if not (isinstance(a, dict)
                                              and a.get("key") == "query_source_safe")]
                    if model_span else attrs
                )
                safe_attrs = [a for a in (_safe_attribute(a) for a in filtered_attrs)
                              if a is not None]
                if model_span:
                    query_state, query_source = _model_query_source(attrs)
                    safe_attrs.append({"key": "factory.query_source_state", "value": {
                        "stringValue": query_state
                    }})
                    if query_source is not None:
                        safe_attrs.append(query_source)
                safe = _envelope(item, signal)
                native_model = next((
                    _attr_string(a) for key in MODEL_ATTRS for a in attrs
                    if isinstance(a, dict) and a.get("key") == key
                    and _attr_string(a) is not None and MODEL_RE.fullmatch(_attr_string(a))
                ), None)
                metadata = {"pilot_run_id": run_id, "factory_task_id": TASK}
                if native_model:
                    metadata["native_model"] = native_model
                if model_span and _single_request_attempt(item, attrs):
                    metadata["native_request_attempt_count"] = 1
                    metadata["native_request_event_ordinals"] = [1]
                if signal == "traces":
                    safe["name"] = name
                    safe_attrs.append({"key": "braintrust.metadata", "value": {
                        "stringValue": json.dumps(metadata, separators=(",", ":"), sort_keys=True)
                    }})
                else:
                    safe["body"] = {"stringValue": "claude_code.api_request"}
                    safe_attrs.extend({"key": k, "value": {"stringValue": v}}
                                      for k, v in metadata.items())
                safe["attributes"] = safe_attrs
                items.append(safe)
                kept += 1
            if items:
                scope_name = (
                    "factory-metadata-relay" if signal == "traces"
                    else "com.anthropic.claude_code.events"
                )
                output_scopes.append({"scope": {"name": scope_name}, item_key: items})
    return {
        root_key: [{
            "resource": {"attributes": [{"key": "service.name", "value": {
                "stringValue": "claude-code"
            }}]},
            scope_key: output_scopes,
        }]
    }, kept


def _metric_integer(value, maximum):
    if isinstance(value, bool):
        raise ValueError("invalid metric integer")
    if isinstance(value, int):
        number = value
    elif isinstance(value, str) and value.isascii() and value.isdecimal() and len(value) <= 22:
        number = int(value)
    else:
        raise ValueError("invalid metric integer")
    if not 0 <= number <= maximum:
        raise ValueError("metric integer out of range")
    return number


def _metric_attributes(value):
    if not isinstance(value, list):
        raise ValueError("invalid metric attributes")
    result = {}
    for attribute in value:
        if not isinstance(attribute, dict) or not isinstance(attribute.get("key"), str):
            raise ValueError("invalid metric attribute")
        key = attribute["key"]
        if key in result or not isinstance(attribute.get("value"), dict):
            raise ValueError("duplicate or invalid metric attribute")
        result[key] = attribute["value"]
    return result


def _metric_dimension(attributes, key, allowed=None):
    value = attributes.get(key)
    if not isinstance(value, dict) or not isinstance(value.get("stringValue"), str):
        raise ValueError("missing metric dimension")
    text = value["stringValue"]
    if allowed is not None and text not in allowed:
        raise ValueError("unknown metric dimension")
    return text


def _metric_scope_identity(root, scope, attributes):
    resource = root.get("resource", {})
    scope_value = scope.get("scope", {})
    if not isinstance(resource, dict) or not isinstance(scope_value, dict):
        raise ValueError("invalid metric scope")
    resource_attrs = _metric_attributes(resource.get("attributes", []))
    scope_attrs = _metric_attributes(scope_value.get("attributes", []))
    canonical = {
        "resource": {"schemaUrl": root.get("schemaUrl"),
                     "attributes": sorted(resource_attrs.items())},
        "scope": {"schemaUrl": scope.get("schemaUrl"),
                  "name": scope_value.get("name"), "version": scope_value.get("version"),
                  "attributes": sorted(scope_attrs.items())},
        "point": sorted(attributes.items()),
    }
    return hashlib.sha256(json.dumps(canonical, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _parse_token_metrics(payload, native_hash):
    if not isinstance(payload, dict) or not isinstance(payload.get("resourceMetrics"), list):
        raise ValueError("invalid metric root")
    points = []
    for root in payload["resourceMetrics"]:
        if not isinstance(root, dict) or not isinstance(root.get("scopeMetrics"), list):
            raise ValueError("invalid metric scopes")
        for scope in root["scopeMetrics"]:
            if not isinstance(scope, dict) or not isinstance(scope.get("metrics"), list):
                raise ValueError("invalid metric list")
            for metric in scope["metrics"]:
                if not isinstance(metric, dict):
                    raise ValueError("invalid metric")
                if metric.get("name") != "claude_code.token.usage":
                    continue
                metric_sum = metric.get("sum")
                if (not isinstance(metric_sum, dict)
                        or metric_sum.get("aggregationTemporality") not in
                        {2, "AGGREGATION_TEMPORALITY_CUMULATIVE"}
                        or metric_sum.get("isMonotonic") is not True
                        or not isinstance(metric_sum.get("dataPoints"), list)):
                    raise ValueError("invalid cumulative metric")
                for point in metric_sum["dataPoints"]:
                    if not isinstance(point, dict):
                        raise ValueError("invalid metric point")
                    attrs = _metric_attributes(point.get("attributes"))
                    kind = _metric_dimension(attrs, "type", TOKEN_TYPES)
                    source = _metric_dimension(attrs, "query_source", TOKEN_SOURCES)
                    if digest(_metric_dimension(attrs, "session.id")) != native_hash:
                        raise ValueError("metric session mismatch")
                    if ("asDouble" in point) == ("asInt" in point):
                        raise ValueError("invalid metric value")
                    if "asInt" in point:
                        count = _metric_integer(point["asInt"], 10**12)
                    else:
                        value = point["asDouble"]
                        if (type(value) not in {int, float}
                                or (type(value) is float and not math.isfinite(value))
                                or not 0 <= value <= 10**12 or value != int(value)):
                            raise ValueError("invalid metric value")
                        count = int(value)
                    start = _metric_integer(point.get("startTimeUnixNano"), 10**21)
                    end = _metric_integer(point.get("timeUnixNano"), 10**21)
                    if start > end:
                        raise ValueError("invalid metric time")
                    points.append({"key": _metric_scope_identity(root, scope, attrs),
                                   "source": source, "type": kind, "start": start,
                                   "end": end, "count": count})
    return points


def _update_metric_state(state, points):
    updated = {**state, "requests": state["requests"] + 1,
               "series": [item.copy() for item in state["series"]]}
    if updated["requests"] > MAX_METRIC_REQUESTS:
        raise ValueError("metric request cap")
    by_identity = {(item["key"], item["start"]): item for item in updated["series"]}
    for point in points:
        identity = point["key"], point["start"]
        previous = by_identity.get(identity)
        if previous is None:
            if len(updated["series"]) >= MAX_METRIC_SERIES:
                raise ValueError("metric series cap")
            same_key = [item for item in updated["series"] if item["key"] == point["key"]]
            if same_key and point["start"] < max(item["end"] for item in same_key):
                raise ValueError("overlapping metric reset")
            updated["series"].append(point)
            by_identity[identity] = point
        elif (point["count"] < previous["count"] or point["end"] < previous["end"]
              or point["source"] != previous["source"] or point["type"] != previous["type"]):
            raise ValueError("metric counter moved backwards")
        else:
            if any(item["key"] == point["key"] and item["start"] > point["start"]
                   and point["end"] > item["start"] for item in updated["series"]):
                raise ValueError("overlapping metric reset")
            previous["count"] = point["count"]
            previous["end"] = point["end"]
    return updated


def _metric_contributions(state, prior):
    if prior is not None and prior.get("finalized") is not True:
        raise ValueError("unverified metric baseline")
    baseline = {} if prior is None else {
        (item["key"], item["start"]): item for item in prior["series"]
    }
    by_key = {}
    if prior is not None:
        for item in prior["series"]:
            if item["key"] not in by_key or item["end"] > by_key[item["key"]]["end"]:
                by_key[item["key"]] = item
    groups = {}
    for item in state["series"]:
        old = baseline.get((item["key"], item["start"]))
        if old is not None:
            if item["count"] < old["count"] or item["end"] < old["end"]:
                raise ValueError("metric baseline moved backwards")
            attributable = item["count"] - old["count"]
        elif item["key"] in by_key:
            if item["start"] < by_key[item["key"]]["end"]:
                raise ValueError("overlapping metric reset")
            attributable = item["count"]
        else:
            attributable = item["count"]
        group = groups.setdefault((item["source"], item["type"]),
                                  {"tokens": 0, "end": item["end"]})
        group["tokens"] += attributable
        group["end"] = min(group["end"], item["end"])
    return groups


def _metric_log_batch(groups, run_id):
    records = []
    for (source, kind), group in sorted(groups.items()):
        attributes = {
            "pilot_run_id": {"stringValue": run_id},
            "factory_task_id": {"stringValue": TASK},
            "factory.metric.name": {"stringValue": "claude_code.token.usage"},
            "factory.metric.query_source": {"stringValue": source},
            "factory.metric.type": {"stringValue": kind},
            "factory.metric.tokens": {"intValue": str(group["tokens"])},
            "factory.metric.time_unix_nano": {"intValue": str(group["end"])},
        }
        records.append({"timeUnixNano": str(group["end"]),
                        "body": {"stringValue": "factory.token.usage"},
                        "attributes": [{"key": key, "value": value}
                                       for key, value in attributes.items()]})
    return {"resourceLogs": [{"resource": {"attributes": [{"key": "service.name",
            "value": {"stringValue": "claude-code"}}]},
            "scopeLogs": [{"scope": {"name": "factory-metadata-relay"},
                           "logRecords": records}]}]}


def _spool_final_metrics(path, receipt, counts, state, groups):
    if len(groups) > len(TOKEN_SOURCES) * len(TOKEN_TYPES):
        raise ValueError("metric row cap")
    batch = {"signal": "logs", "payload": _metric_log_batch(groups, receipt["run_id"])}
    batch_bytes = len(json.dumps(batch, separators=(",", ":"), sort_keys=True).encode())
    rows = len(groups)
    if (counts["trace_rows"] + counts["log_rows"] + rows > MAX_RECORDS
            or counts["bytes"] + batch_bytes > MAX_BYTES):
        raise ValueError("capture cap")
    target = path / "batches" / f"{counts['batches']:08d}.json"
    write_json(target, batch)
    counts["bytes"] += batch_bytes
    counts["batches"] += 1
    counts["log_rows"] += rows
    counts["token_metric_rows"] += rows
    write_json(path / "counts.json", counts)
    write_json(path / "metrics.json", {**state, "finalized": True})


def _await_final_metrics(server, path, receipt, counts, prior, close_deadline):
    while time.monotonic() < close_deadline:
        if hasattr(server, "timeout"):
            server.timeout = min(0.25, close_deadline - time.monotonic())
        server.handle_request()
        if time.monotonic() >= close_deadline:
            return False
        groups = _metric_contributions(server.metrics, prior)
        fresh = bool(groups) and all(
            group["end"] >= counts["model_span_end"] for group in groups.values()
        )
        if fresh and time.monotonic() - server.last_change >= QUIET_SECONDS:
            if not counts["incomplete"]:
                _spool_final_metrics(path, receipt, counts, server.metrics, groups)
            return True
    return False


def segment_path(session_path, segment):
    return session_path / f"segment-{segment}"


def start_server(session_path, manifest, segment):
    path = segment_path(session_path, segment)
    secure_dir(path)
    secure_dir(path / "batches")
    run_id = TASK + "-" + uuid.uuid4().hex
    receipt = {
        "run_id": run_id, "session_sha256": manifest["session_sha256"],
        "hosted_session_sha256": manifest["hosted_session_sha256"],
        "source_commit": manifest["source_commit"], "segment": segment,
        "boot_digest": manifest["boot_digest"], "nonce": uuid.uuid4().hex,
        "started_unix": time.time(),
    }
    write_json(path / "segment.json", receipt)
    with (path / "receiver.log").open("x") as log:
        child = subprocess.Popen(
            [sys.executable, str(Path(__file__).resolve()), "serve", str(path), str(PORT)],
            stdin=subprocess.DEVNULL, stdout=log, stderr=log,
            start_new_session=True, close_fds=True,
        )
    ready = False
    for _ in range(32):
        if child.poll() is not None:
            break
        live = health(receipt["nonce"])
        if isinstance(live, dict) and live.get("run_id") == run_id and live.get("pid") == child.pid:
            receipt["receiver_pid"] = child.pid
            write_json(path / "segment.json", receipt)
            ready = True
            break
        if live == "foreign":
            break
        time.sleep(0.125)
    if not ready:
        if child.poll() is None:
            child.terminate()
        raise CaptureError("listener_unavailable")
    with (path / "forwarder.log").open("x") as log:
        forwarder = subprocess.Popen(
            [sys.executable, str(Path(__file__).resolve()), "forward", str(path)],
            stdin=subprocess.DEVNULL, stdout=log, stderr=log,
            start_new_session=True, close_fds=True,
        )
    receipt["forwarder_pid"] = forwarder.pid
    write_json(path / "segment.json", receipt)
    return receipt


def start():
    if os.environ.get("CLAUDE_CODE_REMOTE") != "true" or os.environ.get("FACTORY_TELEMETRY_CAPTURE") != "1":
        return 0
    event, unambiguous = _read_callback()
    observed_at = time.time_ns()
    if not isinstance(event, dict) or event.get("source") not in {"startup", "resume", "clear"}:
        return 0
    native_id = event.get("session_id")
    if not isinstance(native_id, str) or not ID_RE.fullmatch(native_id):
        raise CaptureError("invalid_config")
    native_digest = digest(native_id)
    os.umask(0o077)
    if event["source"] == "clear":
        if unambiguous:
            _clear_successor(event, observed_at)
        return 0
    project_config()
    session_path = state_dir()
    secure_dir(state_base())
    secure_dir(session_path)
    lock = session_path / "start.lock"
    with lock.open("a") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        manifest_file = session_path / "session.json"
        old = read_json(manifest_file) if manifest_file.exists() else None
        current_boot = boot_digest()
        if event["source"] == "resume" or not unambiguous:
            _discard_close_state(session_path)
        if old:
            if (session_path / "scope-mismatch").exists():
                raise CaptureError("scope_mismatch")
            if old.get("session_sha256") != native_digest or old.get("hosted_session_sha256") != session_path.name:
                (session_path / "scope-mismatch").write_text("mismatch", encoding="ascii")
                raise CaptureError("scope_mismatch")
            segment = old.get("segment")
            if segment not in {1, 2}:
                raise CaptureError("scope_mismatch")
            previous = read_json(segment_path(session_path, segment) / "segment.json")
            live = health(previous["nonce"])
            if isinstance(live, dict):
                if live.get("run_id") == previous["run_id"] and live.get("pid") == previous.get("receiver_pid"):
                    return 0
                raise CaptureError("scope_mismatch")
            if live == "foreign":
                raise CaptureError("scope_mismatch")
            if event["source"] != "resume" or segment == 2:
                raise CaptureError("listener_unavailable")
            prior = segment_path(session_path, segment)
            prior_counts = read_json(prior / "counts.json") if (prior / "counts.json").exists() else None
            prior_forward = read_json(prior / "forward-status.json") if (prior / "forward-status.json").exists() else None
            prior_incomplete = (
                bool(old.get("terminal_gap_reason"))
                or prior_counts is None or prior_forward is None
                or bool(prior_counts.get("incomplete"))
                or bool(prior_forward.get("failed"))
                or not prior_forward.get("project_verified")
                or prior_forward.get("run_id") != previous.get("run_id")
                or prior_forward.get("project_id") != project_config()
                or prior_forward.get("sent_batches") != prior_counts.get("batches")
                or prior_counts.get("batches") != len(list((prior / "batches").glob("*.json")))
                or not (prior / "receiver-closed").exists()
                or not (prior / "forwarder-closed").exists()
            )
            lifecycle_file = session_path / "lifecycle.json"
            lifecycle = read_json(lifecycle_file) if lifecycle_file.exists() else {}
            events = lifecycle.get("events", [])
            if not isinstance(events, list) or any(not isinstance(item, dict) for item in events):
                raise CaptureError("scope_mismatch")
            if any(item.get("kind") == "end" and item.get("reason") != "resume"
                   for item in events if isinstance(item, dict)):
                raise CaptureError("scope_mismatch")
            if old.get("boot_digest") == current_boot:
                if (prior_incomplete
                        or not any(item.get("kind") == "end" and item.get("reason") == "resume"
                                   and item.get("segment") == segment for item in events
                                   if isinstance(item, dict))):
                    raise CaptureError("listener_unavailable")
            old["previous_incomplete"] = bool(old.get("previous_incomplete")) or prior_incomplete
            old["segment"] = 2
            old["boot_digest"] = current_boot
            write_json(manifest_file, old)
            start_server(session_path, old, 2)
            write_json(session_path / "receipt.json", _receipt_data(
                old, session_path, None, "native_terminal_missing",
            ))
            return 0
        if health() is not None:
            raise CaptureError("scope_mismatch")
        earlier_receipt_file = session_path / "receipt.json"
        earlier_gap = None
        if earlier_receipt_file.exists():
            earlier_receipt = read_json(earlier_receipt_file)
            if (earlier_receipt.get("session_sha256") != native_digest
                    or earlier_receipt.get("hosted_session_sha256") != session_path.name
                    or earlier_receipt.get("terminal_reason") != "resume"
                    or earlier_receipt.get("reason") != "listener_unavailable"
                    or event["source"] != "resume"):
                raise CaptureError("scope_mismatch")
            earlier_gap = earlier_receipt["reason"]
        try:
            source_commit = subprocess.check_output(
                ["git", "-C", os.environ["CLAUDE_PROJECT_DIR"], "rev-parse", "HEAD"],
                stderr=subprocess.DEVNULL, timeout=3, text=True,
            ).strip()
        except (KeyError, OSError, subprocess.SubprocessError) as error:
            raise CaptureError("invalid_config") from error
        if not re.fullmatch(r"[0-9a-f]{40}", source_commit):
            raise CaptureError("invalid_config")
        manifest = {
            "session_sha256": native_digest, "hosted_session_sha256": session_path.name,
            "source_commit": source_commit, "segment": 1, "boot_digest": current_boot,
        }
        if earlier_gap:
            manifest["previous_incomplete"] = True
            manifest["previous_failure"] = earlier_gap
        write_json(manifest_file, manifest)
        start_server(session_path, manifest, 1)
        write_json(session_path / "receipt.json", _receipt_data(
            manifest, session_path, None, "native_terminal_missing",
        ))
        if unambiguous and event["source"] == "startup" and not earlier_gap:
            _record_close_start(event, observed_at, session_path, manifest)
    return 0


def _current():
    if os.environ.get("CLAUDE_CODE_REMOTE") != "true" or os.environ.get("FACTORY_TELEMETRY_CAPTURE") != "1":
        raise CaptureError("not_opted_in")
    project_config()
    session_path = state_dir()
    manifest = read_json(session_path / "session.json")
    if (session_path / "scope-mismatch").exists():
        raise CaptureError("scope_mismatch")
    if manifest.get("hosted_session_sha256") != session_path.name:
        raise CaptureError("scope_mismatch")
    segment = manifest.get("segment")
    if segment not in {1, 2}:
        raise CaptureError("scope_mismatch")
    path = segment_path(session_path, segment)
    receipt = read_json(path / "segment.json")
    if (receipt.get("session_sha256") != manifest.get("session_sha256")
            or not re.fullmatch(r"factory-claude-cloud-[0-9a-f]{32}", receipt.get("run_id", ""))):
        raise CaptureError("scope_mismatch")
    return manifest, path, receipt


def _request_stop(path):
    target = path / "stop-request"
    temporary = path / ("stop-request.tmp-" + uuid.uuid4().hex)
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(descriptor, "w", encoding="ascii") as stream:
            stream.write(str(time.monotonic()))
            stream.flush()
            os.fsync(stream.fileno())
        try:
            os.link(temporary, target)
        except FileExistsError:
            pass
    finally:
        temporary.unlink(missing_ok=True)


def status():
    manifest, path, receipt = _current()
    if manifest.get("previous_incomplete"):
        raise CaptureError("forwarding_failed")
    counts = read_json(path / "counts.json")
    if counts.get("incomplete"):
        raise CaptureError("forwarding_failed")
    live = health(receipt["nonce"])
    if not isinstance(live, dict):
        raise CaptureError("listener_unavailable" if live is None else "scope_mismatch")
    if live.get("run_id") != receipt["run_id"] or live.get("pid") != receipt.get("receiver_pid"):
        raise CaptureError("scope_mismatch")
    if not alive(receipt.get("forwarder_pid")):
        raise CaptureError("forwarding_failed")
    forward = read_json(path / "forward-status.json") if (path / "forward-status.json").exists() else {}
    if forward.get("run_id") != receipt["run_id"] or forward.get("project_id") != project_config() or not forward.get("project_verified"):
        raise CaptureError("project_unverified")
    if forward.get("failed"):
        raise CaptureError("forwarding_failed")
    return {
        "status": "ready", "task_id": TASK, "run_id": receipt["run_id"],
        "session_sha256": manifest["session_sha256"],
        "hosted_session_sha256": manifest["hosted_session_sha256"],
        "source_commit": manifest["source_commit"], "segment": manifest["segment"],
        "listener_ready": True, "project_verified": True,
    }


def finish():
    os.umask(0o077)
    manifest, path, receipt = _current()
    if manifest.get("previous_incomplete"):
        raise CaptureError("drain_incomplete")
    _request_stop(path)
    for _ in range(200):
        if (path / "receiver-closed").exists() and (path / "forwarder-closed").exists():
            break
        time.sleep(0.2)
    if not (path / "receiver-closed").exists() or not (path / "forwarder-closed").exists():
        raise CaptureError("drain_incomplete")
    counts = read_json(path / "counts.json")
    forward = read_json(path / "forward-status.json")
    files = list((path / "batches").glob("*.json"))
    if (counts.get("incomplete") or forward.get("failed") or not forward.get("project_verified")
            or forward.get("run_id") != receipt["run_id"]
            or forward.get("project_id") != project_config()
            or forward.get("sent_batches") != len(files) or counts.get("batches") != len(files)):
        raise CaptureError("drain_incomplete")
    return {
        "status": "drained", "task_id": TASK, "run_id": receipt["run_id"],
        "session_sha256": manifest["session_sha256"], "segment": manifest["segment"],
        "trace_rows": counts["trace_rows"], "log_rows": counts["log_rows"],
        "token_metric_rows": counts["token_metric_rows"],
        "pending_batches": 0,
    }


def _require_close(condition):
    if not condition:
        raise CaptureError("close_witness_unavailable")


def _compact_digest(value):
    return digest(json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True))


def _identity_digest(value):
    _require_close(isinstance(value, str) and ID_RE.fullmatch(value))
    return digest(value)


def _owned_bytes(path, limit, *, private=False):
    _require_close(path.is_absolute() and path.resolve(strict=True) == path)
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as source:
        before = os.fstat(source.fileno())
        _require_close(stat.S_ISREG(before.st_mode) and before.st_uid == os.getuid()
                       and (not private or not before.st_mode & 0o077)
                       and before.st_size <= limit)
        raw = source.read(limit + 1)
        after = os.fstat(source.fileno())
        _require_close(len(raw) == before.st_size == after.st_size
                       and before.st_mtime_ns == after.st_mtime_ns)
    return raw


def _decode_close_json(data):
    def unique_object(pairs):
        values = {}
        for key, value in pairs:
            _require_close(key not in values)
            values[key] = value
        return values

    def invalid_constant(_value):
        raise CaptureError("close_witness_unavailable")

    value = data.decode("utf-8") if isinstance(data, bytes) else data
    return json.loads(value, object_pairs_hook=unique_object, parse_constant=invalid_constant)


def _read_close_json(path):
    return _decode_close_json(_owned_bytes(path, MAX_REQUEST_BYTES, private=True))


def _read_callback():
    try:
        raw = sys.stdin.read()
        try:
            return _decode_close_json(raw), True
        except CaptureError:
            _invalidate_ambiguous_callback()
            return json.loads(raw), False
    except (OSError, ValueError) as error:
        raise CaptureError("invalid_config") from error


def _transcript_path(event):
    session = event["session_id"]
    path = Path(event["transcript_path"])
    _require_close(path.is_absolute() and path.name == f"{session}.jsonl")
    return path


def _transcript_rows(event):
    raw = _owned_bytes(_transcript_path(event), MAX_TRANSCRIPT_BYTES)
    _require_close(not raw or raw.endswith(b"\n"))
    lines = raw.split(b"\n")[:-1]
    _require_close(len(lines) <= MAX_TRANSCRIPT_ROWS)
    for ordinal, line in enumerate(lines):
        row = _decode_close_json(line)
        _require_close(isinstance(row, dict) and row.get("sessionId", event["session_id"]) == event["session_id"]
                       and not any(row.get(key) for key in ("isSidechain", "agentId", "agent_id")))
        yield ordinal, row


def _prompt_text(value):
    if isinstance(value, str):
        return value.strip()
    _require_close(isinstance(value, list) and value and all(
        isinstance(block, dict) and block.get("type") == "text" and isinstance(block.get("text"), str)
        for block in value
    ))
    return "\n".join(block["text"] for block in value).strip()


def _transcript_projection(event, accepted_input):
    selected = []
    prompts = []
    messages = {}
    for ordinal, row in _transcript_rows(event):
        kind = row["type"]
        if kind in TRANSCRIPT_AUXILIARY_ROWS:
            continue
        message = row["message"]
        _require_close(kind in {"user", "assistant"} and isinstance(message, dict)
                       and message.get("role", kind) == kind)
        content = message["content"]
        if kind == "user":
            tool_results = isinstance(content, list) and content and all(
                isinstance(block, dict) and block.get("type") == "tool_result" for block in content
            )
            if tool_results or row.get("isMeta") or row.get("isVirtual"):
                continue
            prompt = _prompt_text(content)
            _require_close(prompt and digest(prompt) == accepted_input)
            prompts.append(_identity_digest(row["uuid"]))
            _require_close(len(prompts) == 1)
        else:
            _require_close(prompts and not row.get("isMeta") and not row.get("isVirtual")
                           and not row.get("isAbortedMidStream") and isinstance(content, list)
                           and all(isinstance(block, dict) and (
                               block.get("type") != "tool_use" or block.get("name") not in {"Agent", "Task"}
                           ) for block in content))
            model = message["model"]
            _require_close(isinstance(model, str) and MODEL_RE.fullmatch(model))
            _require_close(isinstance(message["id"], str) and message["id"].startswith("msg_"))
            message_id = _identity_digest(message["id"])
            response = {
                "request_sha256": _identity_digest(row["requestId"]),
                "message_sha256": message_id, "model": model,
                **{key: _metric_integer(message["usage"][key], 10**12) for key in TRANSCRIPT_TOKENS},
            }
            _require_close(messages.setdefault(message_id, response) == response
                           and len(messages) <= MAX_CLOSE_RESPONSES)
        selected.append(ordinal)
    responses = sorted(messages.values(), key=lambda item: item["request_sha256"])
    _require_close(len(prompts) == 1 and responses
                   and len({item["request_sha256"] for item in responses}) == len(responses))
    return {
        "accepted_native_uuid_sha256": prompts[0],
        "transcript_ordinals": [selected[0], selected[-1]], "responses": responses,
    }


def _spool_attributes(record):
    attributes = {}
    for item in record["attributes"]:
        _require_close(item["key"] not in attributes)
        attributes[item["key"]] = next(iter(item["value"].values()))
    return attributes


def _spool_snapshot(path, receipt, counts, responses):
    files = sorted((path / "batches").glob("*.json"))
    _require_close(0 < len(files) <= MAX_RECORDS and len(files) == counts["batches"])
    remaining = MAX_BYTES
    batches, parents, tokens, proofs = [], [], [], []
    spans, logs = {}, {}
    metrics = 0
    native = receipt["session_sha256"]
    for index, file in enumerate(files):
        _require_close(file.name == f"{index:08d}.json")
        raw = _owned_bytes(file, remaining, private=True)
        remaining -= len(raw)
        batches.append(hashlib.sha256(raw).hexdigest())
        batch = _decode_close_json(raw)
        signal = batch["signal"]
        _require_close(signal in {"logs", "traces"})
        root_key, scope_key, item_key = (("resourceSpans", "scopeSpans", "spans") if signal == "traces"
                                        else ("resourceLogs", "scopeLogs", "logRecords"))
        for root in batch["payload"][root_key]:
            for scope in root[scope_key]:
                for item in scope[item_key]:
                    attrs = _spool_attributes(item)
                    _require_close(not attrs.get("agent_id") and not attrs.get("parent_agent_id"))
                    if signal == "logs":
                        if attrs.get("factory.metric.name") == "claude_code.token.usage":
                            metrics += 1
                        else:
                            request = _identity_digest(attrs["request_id"])
                            _require_close(attrs["event.name"] == "api_request" and request not in logs
                                           and attrs["pilot_run_id"] == receipt["run_id"]
                                           and _identity_digest(attrs["session.id"]) == native)
                            logs[request] = [_metric_integer(attrs[key], 10**12) for key in RELAY_TOKENS]
                        continue
                    span = _identity_digest(item["spanId"])
                    _require_close(span not in spans)
                    spans[span] = item["name"]
                    parent = _identity_digest(item["parentSpanId"]) if "parentSpanId" in item else None
                    if parent:
                        parents.append([span, [parent]])
                    if item["name"] != "claude_code.llm_request":
                        continue
                    metadata = _decode_close_json(attrs["braintrust.metadata"])
                    request = _identity_digest(attrs["request_id"])
                    response = _identity_digest(attrs["gen_ai.response.id"])
                    source = attrs["query_source_safe"]
                    attempt = metadata["native_request_attempt_count"]
                    ordinals = metadata["native_request_event_ordinals"]
                    _require_close(parent and request == response and source in ROOT_CLOSE_SOURCES
                                   and attrs["success"] is True and type(attempt) is int and attempt == 1
                                   and isinstance(ordinals, list) and len(ordinals) == 1
                                   and type(ordinals[0]) is int and ordinals[0] == 1
                                   and _identity_digest(attrs["session.id"]) == native
                                   and metadata["pilot_run_id"] == receipt["run_id"])
                    proofs.append({
                        "request_sha256": request, "response_sha256": response, "span_sha256": span,
                        "source_class": source, "success": attrs["success"],
                        "attempt_count": attempt, "attempt_ordinals": ordinals,
                    })
                    model = metadata["native_model"]
                    values = [_metric_integer(attrs[key], 10**12) for key in RELAY_TOKENS]
                    tokens.append([response, "root", model, values])
                    _require_close(len(proofs) <= MAX_CLOSE_RESPONSES)
    source_tokens = [[row["request_sha256"], "root", row["model"],
                      [row[key] for key in TRANSCRIPT_TOKENS]] for row in responses]
    _require_close(sorted(tokens) == source_tokens and sorted(logs) == [row[0] for row in source_tokens]
                   and all(row[3] == logs[row[0]] for row in source_tokens)
                   and len(spans) == counts["trace_rows"] and metrics == counts["token_metric_rows"]
                   and len(logs) + metrics == counts["log_rows"])
    model_spans = {proof["span_sha256"] for proof in proofs}
    _require_close(all(spans.get(link[0]) == "claude_code.interaction"
                       for span, link in parents if span in model_spans))
    return {
        "batch_count": len(batches), "batch_sha256": _compact_digest(batches),
        "parent_sha256": digest(json.dumps(sorted(parents), sort_keys=True)),
        "token_sha256": digest(json.dumps(sorted(tokens), sort_keys=True)),
        "trace_count": len(spans), "api_log_count": len(logs), "model_count": len(proofs),
        "model_proofs": sorted(proofs, key=lambda proof: proof["request_sha256"]),
    }


def _discard_close_state(session_path):
    try:
        (session_path / CLOSE_STATE).unlink(missing_ok=True)
    except OSError:
        pass


def _invalidate_ambiguous_callback():
    try:
        session_path = state_dir()
        if not (session_path / CLOSE_STATE).exists():
            return
        secure_dir(state_base())
        secure_dir(session_path)
        with (session_path / "start.lock").open("r+") as stream:
            fcntl.flock(stream, fcntl.LOCK_EX)
            _discard_close_state(session_path)
    except (CaptureError, OSError):
        pass


def _record_close_start(event, observed_at, session_path, manifest):
    try:
        transcript = _transcript_path(event)
        _, path, segment = _current()
        # The receiver is already serving. Allow the original forwarder a bounded
        # interval to publish its verified-project status before recording readiness.
        deadline = time.monotonic() + 2
        while not (path / "forward-status.json").exists() and time.monotonic() < deadline:
            time.sleep(0.05)
        ready = status()
        _require_close(ready["run_id"] == segment["run_id"] and ready["segment"] == 1
                       and segment["boot_digest"] == manifest["boot_digest"]
                       and not event.get("agent_id") and alive(segment.get("receiver_pid")))
        write_json(session_path / CLOSE_STATE, {
            "scope": {
                "session_sha256": manifest["session_sha256"], "hosted_session_sha256": session_path.name,
                "run_sha256": digest(segment["run_id"]), "transcript_path_sha256": digest(str(transcript)),
                "source_commit": manifest["source_commit"],
                "receiver_pid": segment["receiver_pid"], "forwarder_pid": segment["forwarder_pid"],
            },
            "evidence": {"startup_unix_ns": observed_at, "boot_sha256": manifest["boot_digest"]},
        })
    except (CaptureError, OSError, ValueError, TypeError, KeyError):
        _discard_close_state(session_path)


def _close_context(manifest, path, segment):
    state = _read_close_json(path.parent / CLOSE_STATE)
    scope, evidence = state["scope"], state["evidence"]
    _require_close(manifest["segment"] == segment["segment"] == 1
                   and not manifest.get("previous_incomplete") and not manifest.get("terminal_gap_reason")
                   and scope["session_sha256"] == manifest["session_sha256"] == segment["session_sha256"]
                   and scope["hosted_session_sha256"] == path.parent.name == segment["hosted_session_sha256"]
                   and scope["source_commit"] == manifest["source_commit"] == segment["source_commit"]
                   and scope["run_sha256"] == digest(segment["run_id"])
                   and evidence["boot_sha256"] == manifest["boot_digest"] == segment["boot_digest"] == boot_digest()
                   and all(scope[key] == segment[key] for key in ("receiver_pid", "forwarder_pid")))
    return state


def _record_close_boundary(kind, event, observed_at, manifest, path, segment, unambiguous):
    if not unambiguous:
        _discard_close_state(path.parent)
        return
    try:
        state = _close_context(manifest, path, segment)
        scope, evidence = state["scope"], state["evidence"]
        _require_close(digest(str(_transcript_path(event))) == scope["transcript_path_sha256"]
                       and _identity_digest(event["session_id"]) == scope["session_sha256"]
                       and not event.get("agent_id"))
        if kind == "submit":
            prompt = event["prompt"].strip()
            _require_close("submit_unix_ns" not in evidence and isinstance(event["prompt"], str) and prompt
                           and observed_at > evidence["startup_unix_ns"])
            evidence.update(submit_unix_ns=observed_at, accepted_input_sha256=digest(prompt))
        else:
            candidate = _transcript_projection(event, evidence["accepted_input_sha256"])
            projection = _compact_digest({"accepted_input_sha256": evidence["accepted_input_sha256"],
                                          "responses": candidate["responses"]})
            if kind == "stop":
                background, crons = event["background_tasks"], event["session_crons"]
                _require_close(type(background) is list and not background and type(crons) is list and not crons
                               and "stop_unix_ns" not in evidence and observed_at > evidence["submit_unix_ns"])
                evidence.update(candidate, stop_unix_ns=observed_at, stop_transcript_sha256=projection,
                                stop_background_count=len(background), stop_scheduled_count=len(crons))
            else:
                _require_close(event["reason"] == "clear" and "terminal_unix_ns" not in evidence
                               and observed_at > evidence["stop_unix_ns"]
                               and projection == evidence["stop_transcript_sha256"]
                               and all(evidence[key] == value for key, value in candidate.items()))
                evidence.update(terminal_unix_ns=observed_at, terminal_transcript_sha256=projection)
        write_json(path.parent / CLOSE_STATE, state)
    except (CaptureError, OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError):
        _discard_close_state(path.parent)


def _process_exited(pid):
    _require_close(type(pid) is int and pid >= 2)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return True
    return False


def _closed_snapshot(path, segment, receipt, responses, *, wait_for_exit=False):
    _require_close(receipt["complete_local"] is True and receipt["terminal_reason"] == "clear"
                   and receipt["segment_run_ids"] == [segment["run_id"]]
                   and receipt["pending_batches"] == 0 and receipt["submission_hook_events"] == 1
                   and receipt["stop_hook_events"] == 1)
    receiver = segment["receiver_pid"]
    forwarder = segment["forwarder_pid"]
    _require_close(receiver != forwarder)
    deadline = time.monotonic() + (2 if wait_for_exit else 0)
    while not (_process_exited(receiver) and _process_exited(forwarder)):
        _require_close(time.monotonic() < deadline)
        time.sleep(0.05)
    for process in ("receiver", "forwarder"):
        _require_close(_owned_bytes(path / (process + "-closed"), 6, private=True) == b"closed")
    counts = _read_close_json(path / "counts.json")
    metrics = _read_close_json(path / "metrics.json")
    _require_close(metrics["finalized"] is True and counts["incomplete"] is False
                   and all(counts[key] == receipt[key] for key in ("trace_rows", "log_rows", "token_metric_rows")))
    return _spool_snapshot(path, segment, counts, responses)


def _record_close_drain(manifest, path, segment, receipt):
    try:
        state = _close_context(manifest, path, segment)
        evidence = state["evidence"]
        terminal_at = evidence["terminal_unix_ns"]
        snapshot = _closed_snapshot(path, segment, receipt, evidence["responses"], wait_for_exit=True)
        now = time.time_ns()
        _require_close(now > terminal_at)
        evidence.update(drain_unix_ns=now, spool_at_drain=snapshot, receiver_closed=True,
                        forwarder_closed=True)
        write_json(path.parent / CLOSE_STATE, state)
    except (CaptureError, OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError, StopIteration):
        _discard_close_state(path.parent)


def _clear_successor(event, observed_at):
    try:
        session_path = state_dir()
        if not (session_path / CLOSE_STATE).exists():
            return
        secure_dir(state_base())
        secure_dir(session_path)
        with (session_path / "start.lock").open("a") as stream:
            fcntl.flock(stream, fcntl.LOCK_EX)
            try:
                manifest, path, segment = _current()
                state = _close_context(manifest, path, segment)
                evidence = state["evidence"]
                successor = _identity_digest(event["session_id"])
                _require_close(successor != manifest["session_sha256"] and observed_at > evidence["drain_unix_ns"]
                               and not event.get("agent_id"))
                # An owned successor transcript is direct evidence. A missing file
                # or model count presented by a later operator readout cannot supply it.
                for _, row in _transcript_rows(event):
                    _require_close(row["type"] in {"mode", "system", "queue-operation", "atis-latch"})
                receipt = _read_close_json(session_path / "receipt.json")
                snapshot = _closed_snapshot(path, segment, receipt, evidence["responses"])
                _require_close(snapshot == evidence["spool_at_drain"])
                evidence.update(successor_unix_ns=observed_at, successor_session_sha256=successor,
                                spool_at_successor=snapshot, successor_model_responses=0)
                write_json(session_path / CLOSE_WITNESS, {"status": "observed", "reason": None,
                                                         "receipt": receipt, "evidence": evidence})
            finally:
                _discard_close_state(session_path)
    except (CaptureError, OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError, StopIteration):
        pass


def stored_close_witness():
    manifest, path, _ = _current()
    result = _read_close_json(path.parent / CLOSE_WITNESS)
    _require_close(result["status"] == "observed" and result["receipt"] == _read_close_json(path.parent / "receipt.json")
                   and result["evidence"]["boot_sha256"] == manifest["boot_digest"] == boot_digest())
    return result


def _lifecycle_input(kind):
    event, unambiguous = _read_callback()
    if not isinstance(event, dict):
        raise CaptureError("invalid_config")
    native_id = event.get("session_id")
    if not isinstance(native_id, str) or not ID_RE.fullmatch(native_id):
        raise CaptureError("invalid_config")
    if kind == "end" and event.get("reason") not in END_REASONS:
        raise CaptureError("invalid_config")
    return event, unambiguous


def _lifecycle_scope(native_id):
    manifest, path, receipt = _current()
    if manifest.get("session_sha256") != digest(native_id):
        raise CaptureError("scope_mismatch")
    return manifest, path, receipt


def _append_lifecycle(session_path, segment, kind, reason=None):
    target = session_path / "lifecycle.json"
    lifecycle = read_json(target) if target.exists() else {"events": []}
    events = lifecycle.get("events")
    if not isinstance(events, list) or any(not isinstance(item, dict) for item in events):
        raise CaptureError("scope_mismatch")
    marker = {
        "kind": kind, "sequence": len(events) + 1,
        "at_utc": datetime.now(timezone.utc).isoformat(), "segment": segment,
    }
    if reason is not None:
        marker["reason"] = reason
    events.append(marker)
    write_json(target, {"events": events})


def lifecycle(kind):
    if os.environ.get("CLAUDE_CODE_REMOTE") != "true" or os.environ.get("FACTORY_TELEMETRY_CAPTURE") != "1":
        return 0
    event, unambiguous = _lifecycle_input(kind)
    observed_at = time.time_ns()
    native_id = event["session_id"]
    reason = event.get("reason") if kind == "end" else None
    os.umask(0o077)
    if kind == "end":
        session_path = state_dir()
        secure_dir(state_base())
        secure_dir(session_path)
        with (session_path / "start.lock").open("a") as stream:
            fcntl.flock(stream, fcntl.LOCK_EX)
            manifest_file = session_path / "session.json"
            if not manifest_file.exists():
                earlier_file = session_path / "receipt.json"
                if earlier_file.exists():
                    earlier = read_json(earlier_file)
                    if (earlier.get("session_sha256") != digest(native_id)
                            or earlier.get("hosted_session_sha256") != session_path.name
                            or earlier.get("complete_local")):
                        raise CaptureError("scope_mismatch")
                write_json(session_path / "receipt.json", _blank_receipt(
                    "listener_unavailable", digest(native_id), session_path.name, reason,
                ))
                return 0
            manifest = read_json(manifest_file)
            if (manifest.get("session_sha256") != digest(native_id)
                    or manifest.get("hosted_session_sha256") != session_path.name
                    or (session_path / "scope-mismatch").exists()
                    or manifest.get("segment") not in {1, 2}):
                _discard_close_state(session_path)
                raise CaptureError("scope_mismatch")
            path = segment_path(session_path, manifest["segment"])
            if not (path / "segment.json").exists():
                _append_lifecycle(session_path, manifest["segment"], kind, reason)
                try:
                    result = _receipt_data(manifest, session_path, reason, "listener_unavailable")
                except (CaptureError, OSError, ValueError, KeyError, TypeError):
                    result = _blank_receipt(
                        "listener_unavailable", digest(native_id), session_path.name,
                        reason, manifest.get("source_commit"),
                    )
                manifest["terminal_gap_reason"] = manifest.get("terminal_gap_reason") or "listener_unavailable"
                write_json(manifest_file, manifest)
                write_json(session_path / "receipt.json", result)
                return 0
            manifest, path, receipt = _lifecycle_scope(native_id)
            _append_lifecycle(session_path, manifest["segment"], kind, reason)
            _record_close_boundary(kind, event, observed_at, manifest, path, receipt, unambiguous)
            result = _end_receipt(manifest, path, receipt, reason)
            if unambiguous:
                _record_close_drain(manifest, path, receipt, result)
        return 0
    manifest, path, receipt = _current()
    session_path = path.parent
    with (session_path / "start.lock").open("a") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        try:
            manifest, path, receipt = _lifecycle_scope(native_id)
        except CaptureError:
            _discard_close_state(session_path)
            raise
        _append_lifecycle(session_path, manifest["segment"], kind, reason)
        _record_close_boundary(kind, event, observed_at, manifest, path, receipt, unambiguous)
    return 0


def _close_segment(path, receipt):
    live = health(receipt["nonce"])
    if live == "foreign":
        raise CaptureError("scope_mismatch")
    if isinstance(live, dict) and (live.get("run_id") != receipt["run_id"]
                                   or live.get("pid") != receipt.get("receiver_pid")):
        raise CaptureError("scope_mismatch")
    if live is None and not (path / "receiver-closed").exists():
        raise CaptureError("listener_unavailable")
    _request_stop(path)
    for _ in range(200):
        if (path / "receiver-closed").exists() and (path / "forwarder-closed").exists():
            break
        time.sleep(0.2)
    if not (path / "receiver-closed").exists() or not (path / "forwarder-closed").exists():
        raise CaptureError("drain_incomplete")


def _receipt_data(manifest, session_path, terminal_reason, failure=None):
    segment = manifest.get("segment")
    events_file = session_path / "lifecycle.json"
    events = read_json(events_file).get("events", []) if events_file.exists() else []
    if not isinstance(events, list):
        raise CaptureError("scope_mismatch")
    run_ids = []
    counts_values = []
    forward_values = []
    for number in range(1, segment + 1):
        path = segment_path(session_path, number)
        segment_receipt = read_json(path / "segment.json") if (path / "segment.json").exists() else {}
        if segment_receipt.get("run_id"):
            run_ids.append(segment_receipt["run_id"])
        counts_values.append(read_json(path / "counts.json") if (path / "counts.json").exists() else None)
        forward_values.append(read_json(path / "forward-status.json") if (path / "forward-status.json").exists() else None)
    def total(key):
        values = [value.get(key) if isinstance(value, dict) else None for value in counts_values]
        return sum(values) if all(isinstance(value, int) and not isinstance(value, bool)
                                  and value >= 0 for value in values) else None
    trace_rows, log_rows, batches = total("trace_rows"), total("log_rows"), total("batches")
    token_metric_rows = total("token_metric_rows")
    sent = [value.get("sent_batches") if isinstance(value, dict) else None for value in forward_values]
    pending = (batches - sum(sent) if batches is not None and all(
        isinstance(value, int) and not isinstance(value, bool) and value >= 0 for value in sent
    ) and batches >= sum(sent) else None)
    reason = manifest.get("terminal_gap_reason") or failure
    if reason in {None, "drain_incomplete"}:
        if any(value is not None and value.get("failed") for value in forward_values):
            reason = "forwarding_failed"
        elif any(value is not None and (value.get("project_id") != project_config()
                                        or not value.get("project_verified"))
                 for value in forward_values):
            reason = "project_unverified"
        elif any(value is not None and value.get("run_id") != run_id
                 for value, run_id in zip(forward_values, run_ids)):
            reason = "scope_mismatch"
        elif any(value is None for value in forward_values):
            reason = "forwarding_failed"
        elif manifest.get("previous_failure"):
            reason = manifest["previous_failure"]
        elif (manifest.get("previous_incomplete")
              or any(value is None or value.get("incomplete") for value in counts_values)):
            reason = "drain_incomplete"
    if reason is None and (pending != 0 or len(run_ids) != segment
                           or len(set(run_ids)) != len(run_ids)
                           or any(not isinstance(run_id, str) or not re.fullmatch(
                               r"factory-claude-cloud-[0-9a-f]{32}", run_id,
                           ) for run_id in run_ids)):
        reason = "drain_incomplete"
    if reason is None and terminal_reason == "resume":
        reason = "native_terminal_missing"
    return {
        "status": "drained" if reason is None else "incomplete", "reason": reason,
        "session_sha256": manifest.get("session_sha256"),
        "hosted_session_sha256": manifest.get("hosted_session_sha256"),
        "source_commit": manifest.get("source_commit"), "segment_run_ids": run_ids,
        "submission_hook_events": sum(item.get("kind") == "submit" for item in events),
        "stop_hook_events": sum(item.get("kind") == "stop" for item in events),
        "terminal_reason": terminal_reason, "trace_rows": trace_rows,
        "log_rows": log_rows, "token_metric_rows": token_metric_rows,
        "pending_batches": pending,
        "complete_local": reason is None,
    }


def _end_receipt(manifest, path, receipt, terminal_reason):
    failure = None
    try:
        _close_segment(path, receipt)
    except (CaptureError, OSError, ValueError, KeyError, TypeError) as error:
        failure = error.reason if isinstance(error, CaptureError) else "drain_incomplete"
    session_path = path.parent
    try:
        result = _receipt_data(manifest, session_path, terminal_reason, failure)
    except (CaptureError, OSError, ValueError, KeyError, TypeError) as error:
        reason = error.reason if isinstance(error, CaptureError) else "scope_mismatch"
        result = _blank_receipt(
            reason, manifest.get("session_sha256"), manifest.get("hosted_session_sha256"),
            terminal_reason, manifest.get("source_commit"),
        )
    if result["reason"] not in {None, "native_terminal_missing"}:
        manifest["terminal_gap_reason"] = manifest.get("terminal_gap_reason") or result["reason"]
        write_json(session_path / "session.json", manifest)
    write_json(session_path / "receipt.json", result)
    return result


def _blank_receipt(reason, native_digest=None, hosted_hash=None, terminal_reason=None,
                   source_commit=None):
    return {
        "status": "incomplete", "reason": reason,
        "session_sha256": native_digest, "hosted_session_sha256": hosted_hash,
        "source_commit": source_commit, "segment_run_ids": [],
        "submission_hook_events": None, "stop_hook_events": None,
        "terminal_reason": terminal_reason, "trace_rows": None, "log_rows": None,
        "token_metric_rows": None,
        "pending_batches": None, "complete_local": False,
    }


def stored_receipt():
    if os.environ.get("CLAUDE_CODE_REMOTE") != "true" or os.environ.get("FACTORY_TELEMETRY_CAPTURE") != "1":
        raise CaptureError("not_opted_in")
    return read_json(state_dir() / "receipt.json")


def _write_closed(path):
    with path.open("w", encoding="ascii") as sentinel:
        sentinel.write("closed")
        sentinel.flush()
        os.fsync(sentinel.fileno())
    directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


class Receiver(http.server.BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return

    def setup(self):
        super().setup()
        deadline = getattr(self.server, "close_deadline", None)
        remaining = 5 if deadline is None else min(5, max(0.001, deadline - time.monotonic()))
        self.connection.settimeout(remaining)

    def do_GET(self):
        if self.path != "/health" or self.headers.get("X-Factory-Capture") != self.server.receipt["nonce"]:
            self.send_error(404)
            return
        data = json.dumps({"run_id": self.server.receipt["run_id"], "pid": os.getpid()}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if self.path not in {"/v1/traces", "/v1/logs", "/v1/metrics"}:
            self.send_error(404)
            return
        counts = self.server.counts
        try:
            length = int(self.headers.get("Content-Length", ""))
            if not 0 <= length <= MAX_REQUEST_BYTES:
                raise ValueError("request size")
            raw = self.rfile.read(length)
            if len(raw) != length:
                raise ValueError("short body")
            if self.headers.get("Content-Encoding") == "gzip":
                with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
                    raw = stream.read(MAX_REQUEST_BYTES + 1)
            elif self.headers.get("Content-Encoding") not in {None, "identity"}:
                raise ValueError("unsupported encoding")
            if len(raw) > MAX_REQUEST_BYTES:
                raise ValueError("expanded request size")
            signal = self.path.rsplit("/", 1)[1]
            if signal == "metrics":
                points = _parse_token_metrics(json.loads(raw), self.server.receipt["session_sha256"])
                state = _update_metric_state(self.server.metrics, points)
                write_json(self.server.path / "metrics.json", state)
                self.server.metrics = state
                self.server.last_change = time.monotonic()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", "2")
                self.end_headers()
                self.wfile.write(b"{}")
                return
            clean, rows = sanitize(json.loads(raw), signal, self.server.receipt["run_id"])
            batch = {"signal": signal, "payload": clean}
            batch_bytes = len(json.dumps(batch, separators=(",", ":"), sort_keys=True).encode())
            if counts["trace_rows"] + counts["log_rows"] + rows > MAX_RECORDS or counts["bytes"] + batch_bytes > MAX_BYTES:
                raise ValueError("capture cap")
            if rows:
                batches = self.server.path / "batches"
                target = batches / f"{counts['batches']:08d}.json"
                write_json(target, batch)
                counts["bytes"] += batch_bytes
                counts["batches"] += 1
                counts["trace_rows" if signal == "traces" else "log_rows"] += rows
                if signal == "traces":
                    for root in clean["resourceSpans"]:
                        for scope in root["scopeSpans"]:
                            for span in scope["spans"]:
                                if span.get("name") == "claude_code.llm_request":
                                    counts["model_span_end"] = max(
                                        counts["model_span_end"], int(span.get("endTimeUnixNano", 0)),
                                    )
                write_json(self.server.path / "counts.json", counts)
                self.server.last_change = time.monotonic()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", "2")
            self.end_headers()
            self.wfile.write(b"{}")
        except (OSError, ValueError, TypeError, KeyError, OverflowError):
            counts["incomplete"] = True
            write_json(self.server.path / "counts.json", counts)
            self.send_error(400)


def serve(path, port):
    os.umask(0o077)
    receipt = read_json(path / "segment.json")
    counts = {"trace_rows": 0, "log_rows": 0, "token_metric_rows": 0,
              "model_span_end": 0, "batches": 0, "bytes": 0, "incomplete": False}
    write_json(path / "counts.json", counts)
    metrics = {"requests": 0, "series": [], "finalized": False}
    write_json(path / "metrics.json", metrics)
    prior = None
    if read_json(path / "segment.json").get("segment") == 2:
        previous = path.parent / "segment-1" / "metrics.json"
        prior = read_json(previous) if previous.exists() else None
        if prior is None or not prior.get("finalized"):
            counts["incomplete"] = True
            write_json(path / "counts.json", counts)
    with http.server.HTTPServer(("127.0.0.1", port), Receiver) as server:
        server.timeout = 0.25
        server.receipt = receipt
        server.counts = counts
        server.metrics = metrics
        server.last_change = time.monotonic()
        server.path = path
        deadline = time.monotonic() + CAP_SECONDS
        try:
            while time.monotonic() < deadline and not (path / "stop-request").exists():
                server.handle_request()
            if (path / "stop-request").exists():
                try:
                    requested_at = float((path / "stop-request").read_text(encoding="ascii"))
                    close_deadline = requested_at + QUIET_LIMIT_SECONDS
                    server.close_deadline = close_deadline
                    if not _await_final_metrics(server, path, receipt, counts, prior,
                                                close_deadline):
                        counts["incomplete"] = True
                except (OSError, ValueError, TypeError, KeyError):
                    counts["incomplete"] = True
        finally:
            if time.monotonic() >= deadline and not (path / "stop-request").exists():
                counts["incomplete"] = True
            write_json(path / "counts.json", counts)
            _write_closed(path / "receiver-closed")


def accepted_otlp_response(response):
    if response.status == 204:
        if response.read(1):
            raise ValueError("unexpected response body")
        return
    if response.status != 200:
        raise ValueError("forward rejected")
    raw = response.read(MAX_RESPONSE_BYTES + 1)
    if not raw or len(raw) > MAX_RESPONSE_BYTES:
        raise ValueError("invalid response size")
    parsed = json.loads(raw)
    if parsed != {}:
        raise ValueError("partial or invalid acknowledgement")


def forward(path):
    os.umask(0o077)
    receipt = read_json(path / "segment.json")
    project = project_config()
    status_value = {"run_id": receipt["run_id"], "project_id": project,
                    "project_verified": False, "sent_batches": 0, "failed": False}
    try:
        request = urllib.request.Request(f"{API_ORIGIN}/v1/project/{project}")
        with REMOTE.open(request, timeout=15) as response:
            if response.status != 200:
                raise ValueError("project response")
            project_value = json.load(response)
        if project_value.get("id") != project or project_value.get("name") != PROJECT_NAME:
            raise ValueError("wrong project")
        status_value["project_verified"] = True
        write_json(path / "forward-status.json", status_value)
        deadline = receipt["started_unix"] + CAP_SECONDS + 60
        while time.time() < deadline:
            files = sorted((path / "batches").glob("*.json"))
            for file in files[status_value["sent_batches"]:]:
                batch = read_json(file)
                signal = batch["signal"]
                if signal not in {"traces", "logs"}:
                    raise ValueError("invalid spool signal")
                body = json.dumps(batch["payload"], separators=(",", ":")).encode()
                request = urllib.request.Request(
                    f"{API_ORIGIN}/otel/v1/{signal}", data=body,
                    headers={"Content-Type": "application/json", "x-bt-parent": f"project_id:{project}"},
                )
                with REMOTE.open(request, timeout=15) as response:
                    accepted_otlp_response(response)
                status_value["sent_batches"] += 1
                write_json(path / "forward-status.json", status_value)
            if (path / "receiver-closed").exists():
                final_files = sorted((path / "batches").glob("*.json"))
                if status_value["sent_batches"] == len(final_files):
                    _write_closed(path / "forwarder-closed")
                    return
            time.sleep(0.5)
        raise ValueError("forward deadline")
    except (OSError, ValueError, KeyError, urllib.error.URLError):
        status_value["failed"] = True
        write_json(path / "forward-status.json", status_value)


def main(argv):
    if len(argv) == 2 and argv[1] == "startup":
        try:
            return start()
        except (CaptureError, OSError, ValueError, KeyError, TypeError) as error:
            reason = error.reason if isinstance(error, CaptureError) else "invalid_config"
            print("Factory capture startup: " + reason, file=sys.stderr)
            return 1
    if len(argv) == 2 and argv[1] in {"status", "finish"}:
        try:
            result = status() if argv[1] == "status" else finish()
            print(json.dumps(result, separators=(",", ":"), sort_keys=True))
            return 0
        except (CaptureError, OSError, ValueError, KeyError, TypeError) as error:
            reason = error.reason if isinstance(error, CaptureError) else "scope_mismatch"
            print(json.dumps({"status": "incomplete", "reason": reason}, separators=(",", ":")))
            return 1
    if len(argv) == 2 and argv[1] in {"submit", "stop", "end"}:
        try:
            return lifecycle(argv[1])
        except (CaptureError, OSError, ValueError, KeyError, TypeError) as error:
            reason = error.reason if isinstance(error, CaptureError) else "invalid_config"
            print("Factory capture " + argv[1] + ": " + reason, file=sys.stderr)
            return 1
    if len(argv) == 2 and argv[1] == "receipt":
        try:
            result = stored_receipt()
            print(json.dumps(result, separators=(",", ":"), sort_keys=True))
            return 0 if result.get("complete_local") is True else 1
        except (CaptureError, OSError, ValueError, KeyError, TypeError) as error:
            reason = error.reason if isinstance(error, CaptureError) else "scope_mismatch"
            print(json.dumps({"status": "incomplete", "reason": reason}, separators=(",", ":")))
            return 1
    if len(argv) == 2 and argv[1] == "close-witness":
        try:
            result = stored_close_witness()
            code = 0
        except (CaptureError, OSError, ValueError, KeyError, TypeError, RecursionError):
            result = {"status": "incomplete", "reason": "close_witness_unavailable",
                      "receipt": None, "evidence": None}
            code = 1
        print(json.dumps(result, separators=(",", ":"), sort_keys=True))
        return code
    if len(argv) == 4 and argv[1] == "serve":
        try:
            serve(Path(argv[2]), int(argv[3]))
            return 0
        except (CaptureError, OSError, ValueError):
            return 1
    if len(argv) == 3 and argv[1] == "forward":
        try:
            forward(Path(argv[2]))
            return 0
        except (CaptureError, OSError, ValueError):
            return 1
    print("Usage: factory-telemetry.py startup|status|finish|submit|stop|end|receipt|close-witness",
          file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
