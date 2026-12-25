#!/usr/bin/env python3
"""Project a private routine Claude Cloud close bundle without network access."""

import hashlib
import json
import math
import os
from pathlib import Path
import re
import runpy
import stat
import sys
import tempfile
from types import SimpleNamespace


SETTINGS = runpy.run_path(str(Path(__file__).resolve().with_name("repository-settings.py")))["load"]()
COLLECTOR = SimpleNamespace(**runpy.run_path(str(Path(__file__).with_name("session-usage.py"))))
MAX_BYTES = 20 * 1024 * 1024
MAX_PAGES = 20
PAGE_ROWS = 50
MAX_ROWS = 1000
MAX_RESPONSES = 40
MAX_COUNTER = 10**12
SCOPE = "hosted_native_clear_after_drain"
VERSION = "braintrust-whole-v1"
REPOSITORY = SETTINGS["repository"]
ENVIRONMENT = "telemetry-682-probe"
PROJECT = re.compile(r"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}")
COMMIT = re.compile(r"[0-9a-f]{40}")
RUN = re.compile(r"factory-claude-cloud-[0-9a-f]{32}")
SOURCE_CLASSES = ("sdk", "repl_main_thread")
STRUCTURE = {
    "claude_code.interaction", "claude_code.tool",
    "claude_code.tool.execution", "claude_code.tool.blocked_on_user", "claude_code.hook",
}
TIMES = (
    "startup_unix_ns", "submit_unix_ns", "stop_unix_ns", "terminal_unix_ns",
    "drain_unix_ns", "successor_unix_ns",
)
RAW_FIELDS = (
    "input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens",
)
RESPONSE_FIELDS = ("request_sha256", "message_sha256", "model", *RAW_FIELDS)
PROOF_FIELDS = (
    "request_sha256", "response_sha256", "span_sha256", "source_class", "success",
    "attempt_count", "attempt_ordinals",
)
LAUNCH_FIELDS = (
    "repository", "ref", "source_commit", "environment", "hosted_session_sha256", "run_id",
    "task_prompt_sha256",
)
RECEIPT_FIELDS = (
    "status", "reason", "session_sha256", "hosted_session_sha256", "source_commit",
    "segment_run_ids", "submission_hook_events", "stop_hook_events", "terminal_reason",
    "trace_rows", "log_rows", "token_metric_rows", "pending_batches", "complete_local",
)
SPOOL_FIELDS = (
    "batch_count", "batch_sha256", "parent_sha256", "token_sha256", "trace_count",
    "api_log_count", "model_count", "model_proofs",
)
EVIDENCE_FIELDS = (
    *TIMES, "boot_sha256", "successor_session_sha256", "accepted_input_sha256",
    "accepted_native_uuid_sha256", "transcript_ordinals", "spool_at_drain", "spool_at_successor",
    "stop_transcript_sha256", "terminal_transcript_sha256", "receiver_closed",
    "forwarder_closed", "stop_background_count", "stop_scheduled_count",
    "successor_model_responses", "responses",
)


class Incomplete(Exception):
    """The available evidence does not prove a whole session."""


def require(condition):
    if not condition:
        raise Incomplete


def record(value, fields):
    return COLLECTOR.object_of(value, set(fields))


def typed(value, *types, nullable=False):
    if not (nullable and value is None) and type(value) not in types:
        raise COLLECTOR.SourceError
    return value


def digest(data):
    return hashlib.sha256(data).hexdigest()


def alias(value):
    require(bool(typed(value, str, nullable=True)))
    return digest(value.encode("utf-8"))


def json_bytes(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def raw_counter(value, *, maximum=MAX_COUNTER):
    typed(value, int, str, nullable=True)
    if type(value) is str and value.isascii() and value.isdecimal():
        significant = value.lstrip("0") or "0"
        require(len(significant) <= len(str(maximum)))
        value = int(significant)
    require(type(value) is int and 0 <= value <= maximum)
    return value


def ordered_ints(values):
    return all(value >= 0 for value in values) and all(
        left < right for left, right in zip(values, values[1:])
    )


def validate_responses(evidence):
    responses = COLLECTOR.list_of(evidence["responses"])
    require(0 < len(responses) <= MAX_RESPONSES)
    by_request = {}
    messages = set()
    for value in responses:
        row = record(value, RESPONSE_FIELDS)
        request, message = (COLLECTOR.match(row[key], COLLECTOR.SHA256)
                            for key in ("request_sha256", "message_sha256"))
        COLLECTOR.match(row["model"], COLLECTOR.MODEL)
        require(request not in by_request and message not in messages)
        for key in RAW_FIELDS:
            raw_counter(typed(row[key], int))
        by_request[request] = row
        messages.add(message)
    require(list(by_request) == sorted(by_request))
    projection = digest(json_bytes({
        "accepted_input_sha256": evidence["accepted_input_sha256"], "responses": responses,
    }))
    require(projection == evidence["stop_transcript_sha256"] == evidence["terminal_transcript_sha256"])
    return by_request


def integer_array(value):
    return [typed(item, int) for item in COLLECTOR.list_of(value)]


def attempt_shape(count, ordinals):
    typed(count, int, nullable=True)
    if ordinals is not None:
        integer_array(ordinals)


def spool_proofs(snapshot):
    COLLECTOR.object_of(snapshot)
    require("model_proofs" in snapshot)
    record(snapshot, SPOOL_FIELDS)
    for key in ("batch_count", "trace_count", "api_log_count", "model_count"):
        typed(snapshot[key], int)
    for key in ("batch_sha256", "parent_sha256", "token_sha256"):
        COLLECTOR.match(snapshot[key], COLLECTOR.SHA256)
    proofs = COLLECTOR.list_of(snapshot["model_proofs"])
    require(0 < len(proofs) <= MAX_RESPONSES)
    by_request = {}
    spans = set()
    for value in proofs:
        COLLECTOR.object_of(value)
        require(set(PROOF_FIELDS) <= value.keys())
        record(value, PROOF_FIELDS)
        request, response, span = (COLLECTOR.match(value[key], COLLECTOR.SHA256) for key in PROOF_FIELDS[:3])
        source, success = typed(value["source_class"], str), typed(value["success"], bool)
        attempt_shape(value["attempt_count"], value["attempt_ordinals"])
        require(request == response and request not in by_request and span not in spans
                and source in SOURCE_CLASSES and success
                and value["attempt_count"] == 1 and value["attempt_ordinals"] == [1])
        by_request[request] = value
        spans.add(span)
    require(list(by_request) == sorted(by_request))
    return by_request


def validate_witness(launch, witness):
    record(witness, ("status", "reason", "receipt", "evidence"))
    status = typed(witness["status"], str)
    reason = typed(witness["reason"], str, nullable=True)
    receipt = typed(witness["receipt"], dict, nullable=True)
    evidence = typed(witness["evidence"], dict, nullable=True)
    require(status == "observed" and reason is None and receipt is not None and evidence is not None)
    record(receipt, RECEIPT_FIELDS)
    record(evidence, EVIDENCE_FIELDS)
    for key, pattern in (("session_sha256", COLLECTOR.SHA256), ("hosted_session_sha256", COLLECTOR.SHA256),
                         ("source_commit", COMMIT)):
        if typed(receipt[key], str, nullable=True) is not None:
            COLLECTOR.match(receipt[key], pattern)
    for key in ("status", "reason", "terminal_reason"):
        typed(receipt[key], str, nullable=key != "status")
    for key in ("pending_batches", "submission_hook_events", "stop_hook_events",
                "token_metric_rows", "log_rows", "trace_rows"):
        typed(receipt[key], int, nullable=True)
    for run_id in COLLECTOR.list_of(receipt["segment_run_ids"]):
        COLLECTOR.match(run_id, RUN)
    typed(receipt["complete_local"], bool)
    times = [typed(evidence[key], int) for key in TIMES]
    activity = [typed(evidence[key], int) for key in (
        "stop_background_count", "stop_scheduled_count", "successor_model_responses",
    )]
    receiver_closed = typed(evidence["receiver_closed"], bool)
    forwarder_closed = typed(evidence["forwarder_closed"], bool)
    extent = integer_array(evidence["transcript_ordinals"])
    extent_ordered = ordered_ints(extent)
    for key in ("boot_sha256", "successor_session_sha256", "accepted_input_sha256",
                "accepted_native_uuid_sha256", "stop_transcript_sha256", "terminal_transcript_sha256"):
        COLLECTOR.match(evidence[key], COLLECTOR.SHA256)
    require((launch["repository"], launch["ref"], launch["environment"]) == (REPOSITORY, "main", ENVIRONMENT)
            and launch["source_commit"] == receipt["source_commit"]
            and launch["hosted_session_sha256"] == receipt["hosted_session_sha256"]
            and launch["task_prompt_sha256"] == evidence["accepted_input_sha256"]
            and receipt["segment_run_ids"] == [launch["run_id"]]
            and evidence["successor_session_sha256"] != receipt["session_sha256"])
    require(receipt["status"] == "drained" and receipt["reason"] is None and receipt["complete_local"] is True
            and receipt["terminal_reason"] == "clear" and receipt["pending_batches"] == 0
            and receipt["submission_hook_events"] == receipt["stop_hook_events"] == 1)
    require(ordered_ints(times) and receiver_closed and forwarder_closed and activity == [0, 0, 0])
    require(len(extent) == 2 and extent_ordered)
    responses = validate_responses(evidence)
    drain, successor = (evidence[key] for key in ("spool_at_drain", "spool_at_successor"))
    proofs = spool_proofs(drain)
    final_proofs = spool_proofs(successor)
    require(drain == successor and proofs == final_proofs and proofs.keys() == responses.keys())
    metrics, log_rows, traces = (receipt[key] for key in ("token_metric_rows", "log_rows", "trace_rows"))
    require(None not in (metrics, log_rows, traces))
    logs = log_rows - metrics
    require(drain["batch_count"] > 0 and metrics > 0 and drain["trace_count"] == traces
            and drain["api_log_count"] == logs == drain["model_count"] == len(responses))
    return receipt, evidence, responses, proofs


def cursor(value):
    if value is not None and (not isinstance(value, str) or not value):
        raise COLLECTOR.SourceError
    return value


def traversal_rows(traversal, project, run):
    actual_project, actual_run = (typed(traversal[key], str) for key in ("project_id", "run_id"))
    require(actual_project == project and actual_run == run)
    pages = traversal["pages"]
    require(bool(pages))
    rows = {}
    seen = set()
    expected = None
    for index, value in enumerate(pages):
        page = record(value, ("request_cursor", "response_cursor", "rows"))
        requested, continuation = (cursor(page[key]) for key in ("request_cursor", "response_cursor"))
        require(requested == expected and (continuation is None) == (index == len(pages) - 1)
                and continuation not in seen)
        seen.add(continuation)
        expected = continuation
        page_rows = COLLECTOR.list_of(page["rows"])
        # Keep the traversal ceiling from the bundle contract. With two equal
        # readbacks, the combined page budget limits each to 500 rows.
        require(len(page_rows) <= PAGE_ROWS and len(rows) + len(page_rows) <= MAX_ROWS)
        for value in page_rows:
            row = stored_row_shape(value)
            span = row["span_id"]
            require(span and span not in rows and row["metadata"].get("pilot_run_id") == run)
            rows[span] = row
    return [rows[key] for key in sorted(rows)]


def stored_row_shape(value):
    row = record(value, ("span_id", "span_parents", "span_attributes", "metadata", "metrics"))
    typed(row["span_id"], str)
    if row["span_parents"] is not None:
        for item in COLLECTOR.list_of(row["span_parents"]):
            typed(item, str)
    attributes = COLLECTOR.object_of(row["span_attributes"])
    kind = typed(attributes.get("type"), str)
    typed(attributes.get("name"), str, nullable=True)
    metrics = typed(row["metrics"], dict, nullable=True)
    metadata = COLLECTOR.object_of(row["metadata"])
    for key in ("agent_id", "parent_agent_id", "session.id", "event.name", "factory.metric.name",
                "pilot_run_id", "request_id", "gen_ai.response.id", "query_source_safe", "native_model"):
        typed(metadata.get(key), str, nullable=True)
    if kind == "llm":
        typed(metadata.get("success"), bool, nullable=True)
        attempt_shape(metadata.get("native_request_attempt_count"), metadata.get("native_request_event_ordinals"))
        if metrics is not None:
            typed(metrics.get("start"), int, float, nullable=True)
            for key in COLLECTOR.SPAN_TOKEN_FIELDS_V2:
                typed(metrics.get(key), int, str, nullable=True)
    for key in COLLECTOR.LOG_TOKEN_FIELDS:
        typed(metadata.get(key), int, str, nullable=True)
    return row


def owner_matches(metadata, old, *, session_required=False):
    session = metadata.get("session.id")
    require(metadata.get("agent_id") in (None, "") and metadata.get("parent_agent_id") in (None, "")
            and ((session is None and not session_required) or (session is not None and alias(session) == old)))


def stored_model(row, old, request, proof, raw):
    metadata = row["metadata"]
    owner_matches(metadata, old, session_required=True)
    actual = {
        "request_sha256": request,
        "response_sha256": alias(metadata.get("gen_ai.response.id")),
        "span_sha256": alias(row["span_id"]),
        "source_class": metadata.get("query_source_safe"),
        "success": metadata.get("success"),
        "attempt_count": metadata.get("native_request_attempt_count"),
        "attempt_ordinals": metadata.get("native_request_event_ordinals"),
    }
    require(actual == proof)
    stored_raw = tuple(raw_counter(metadata.get(key)) for key in COLLECTOR.LOG_TOKEN_FIELDS)
    require(stored_raw == raw)
    return stored_raw


def model_start(metrics, evidence):
    seconds = metrics.get("start") if metrics is not None else None
    require(seconds is not None)
    scaled = seconds * 10**9
    require(type(scaled) is int or math.isfinite(scaled))
    nanos = round(scaled)
    require(evidence["submit_unix_ns"] < nanos < evidence["stop_unix_ns"])
    return nanos


def reconcile(rows, receipt, evidence, snapshot, responses, proofs):
    old = receipt["session_sha256"]
    graph, models, logs = {}, {}, {}
    token_rows = []
    metrics = 0
    for row in rows:
        name, kind = (row["span_attributes"].get(key) for key in ("name", "type"))
        metadata = row["metadata"]
        if kind == "log":
            if metadata.get("factory.metric.name") == "claude_code.token.usage":
                require(metadata.get("event.name") != "api_request")
                metrics += 1
                continue
            require(metadata.get("event.name") == "api_request")
            owner_matches(metadata, old, session_required=True)
            request = alias(metadata.get("request_id"))
            require(request not in logs)
            logs[request] = row
            continue
        owner_matches(metadata, old)
        span, parents = alias(row["span_id"]), [alias(item) for item in row["span_parents"] or []]
        require(len(parents) == len(set(parents)))
        graph[span] = (name, parents)
        if kind == "llm":
            require(name == "claude_code.llm_request")
            request = alias(metadata.get("request_id"))
            require(request in responses and request not in models)
            response = responses[request]
            raw = tuple(response[key] for key in RAW_FIELDS)
            stored_raw = stored_model(row, old, request, proofs[request], raw)
            require(metadata.get("native_model") == response["model"])
            models[request] = (model_start(row["metrics"], evidence), row)
            token_rows.append((alias(metadata["gen_ai.response.id"]), "root", metadata["native_model"], stored_raw))
        else:
            require(name in STRUCTURE)
    require(metrics == receipt["token_metric_rows"] and len(graph) == snapshot["trace_count"]
            and len(logs) == snapshot["api_log_count"] and len(models) == snapshot["model_count"]
            and logs.keys() == models.keys() == responses.keys())
    try:
        COLLECTOR.check_cycles({span: parents for span, (_, parents) in graph.items()})
    except COLLECTOR.SourceError as error:
        raise Incomplete from error
    for name, parents in graph.values():
        if name != "claude_code.interaction":
            require(all(parent in graph for parent in parents))
    for request, proof in proofs.items():
        _, parents = graph[proof["span_sha256"]]
        require(len(parents) == 1 and graph[parents[0]][0] == "claude_code.interaction")
        metadata = logs[request]["metadata"]
        response = responses[request]
        require(metadata.get("native_model") in (None, response["model"])
                and (metadata.get("gen_ai.response.id") is None or alias(metadata["gen_ai.response.id"]) == request)
                and tuple(raw_counter(metadata.get(key)) for key in COLLECTOR.LOG_TOKEN_FIELDS)
                == tuple(response[key] for key in RAW_FIELDS))
    parent_rows = sorted((span, parents) for span, (_, parents) in graph.items() if parents)
    parent_digest = digest(json.dumps(parent_rows, sort_keys=True).encode())
    token_digest = digest(json.dumps(sorted(token_rows), sort_keys=True).encode())
    require(parent_digest == snapshot["parent_sha256"] and token_digest == snapshot["token_sha256"])
    return graph, models, logs, parent_digest, token_digest


class Export:
    def __init__(self, receipt, evidence, run):
        self.old = receipt["session_sha256"]
        self.new = evidence["successor_session_sha256"]
        self.boot = evidence["boot_sha256"]
        self.capture = alias(run)
        self.receipts = []
        self.generations = []
        self.artifacts = []
        self.session = COLLECTOR.Session(self.old, "planning", "claude-cloud", VERSION,
                                         self.old, (self.old,), None, "")

    def add(self, kind, identity, event, fields, *, session=None, **details):
        if session is None:
            session = self.old
        result = {
            "kind": kind, "id": identity, "session_id": session, "owner_id": self.old,
            "sequence": len(self.receipts),
            "details": {
                **dict.fromkeys(("attempt", "ordinals", "exit_code", "active", "reason", "usage")),
                "source_event": event, "related_ids": [],
                "source_fields": {"native_session_id": session, **fields}, **details,
            },
        }
        self.receipts.append(result)
        return result

    def lifecycle(self, kind, identity, event, observed, *, session=None, source=None, prior=None,
                  details=None, **fields):
        nullable = (
            "collector_live", "forwarder_live", "active_background", "scheduled_work",
            "transcript_sha256", "record_sha256", "records_received", "log_rows", "trace_rows",
            "model_responses", "pending_batches", "delta", "exit_status",
        )
        return self.add(kind, identity, event, {
            **dict.fromkeys(nullable), "prior_native_session_id": prior, "capture_scope": self.capture,
            "boot_scope": self.boot, "source": source or event, "observed_unix_ns": observed, **fields,
        }, session=session, **(details or {}))

    def input(self, evidence):
        accepted = evidence["accepted_native_uuid_sha256"]
        fields = {
            "native_agent_id": self.old, "accepted_id": accepted, "native_turn_id": None,
            "native_item_type": "user_prompt", "origin_label": "automation_initial", "ingress_id": "launch",
            "digest": evidence["accepted_input_sha256"], "observed_unix_ns": evidence["submit_unix_ns"],
        }
        self.add("ingress", "launch", "hosted_exact_initial", {**fields, "source_event": "hosted_exact_initial",
                                                            "observed_unix_ns": None})
        self.add("input", "submit", "UserPromptSubmit", {**fields, "source_event": "UserPromptSubmit"},
                 related_ids=["accepted"])
        self.add("ingress", "accepted", "native_transcript", {**fields, "source_event": "native_transcript",
                                                              "origin_label": None, "observed_unix_ns": None})
        return {"agent_id": self.old, "receipt_id": "submit", "accepted_id": accepted,
                "source_kind": "programmatic", "provenance_id": "launch"}

    def generation_fields(self, **fields):
        return {
            "native_agent_id": self.old,
            **dict.fromkeys((
                "native_turn_id", "native_request_id", "native_response_id", "native_message_id",
                "native_attempt_id", "native_generation_index", "native_attempt_count", "native_total_tokens",
                "native_model",
            )),
            "attempt_ordinals": [], "parent_span_ids": [], "source_class": "unavailable",
            "terminal_status": "unavailable", "token_semantics": "unavailable", "token_counters": [None] * 5,
            **fields,
        }

    def usage(self, receipt):
        values = COLLECTOR.whole_tokens(receipt, self.session)
        receipt["details"]["usage"] = dict(zip(COLLECTOR.TOKEN_FIELDS, values))
        return values

    def generation(self, proof, native, graph, model_row, log_row):
        response, span = proof["response_sha256"], proof["span_sha256"]
        witness = f"transcript-{response}"
        model = model_row["metadata"]["native_model"]
        fields = {
            "native_request_id": proof["request_sha256"], "native_response_id": response,
            "native_model": model, "source_class": proof["source_class"], "terminal_status": "completed",
            "token_semantics": "claude_raw",
        }
        raw = [raw_counter(model_row["metadata"][key]) for key in COLLECTOR.LOG_TOKEN_FIELDS]
        generation = self.add("generation", span, "claude_code.llm_request", self.generation_fields(
            **fields, token_counters=[*raw, None], native_attempt_count=proof["attempt_count"],
            attempt_ordinals=proof["attempt_ordinals"], parent_span_ids=graph[span][1],
        ), attempt=proof["attempt_count"], ordinals=proof["attempt_ordinals"], related_ids=[witness])
        normalized = self.usage(generation)
        metrics = model_row["metrics"] or {}
        require(tuple(raw_counter(metrics.get(key), maximum=3 * MAX_COUNTER if index == 0 else MAX_COUNTER)
                      for index, key in enumerate(COLLECTOR.SPAN_TOKEN_FIELDS_V2)) == normalized[:4])
        transcript = self.add("corroboration", witness, "native_transcript", self.generation_fields(
            **{**fields, "native_model": native["model"]}, native_message_id=native["message_sha256"],
            token_counters=[*(native[key] for key in RAW_FIELDS), None],
        ), related_ids=[span])
        self.usage(transcript)
        log = log_row["metadata"]
        api = self.add("corroboration", alias(log_row["span_id"]), "claude_code.api_request",
                       self.generation_fields(
                           **{**fields, "native_model": log.get("native_model")},
                           token_counters=[*(raw_counter(log[key]) for key in COLLECTOR.LOG_TOKEN_FIELDS), None],
                       ))
        self.usage(api)
        self.generations.append({
            "agent_id": self.old, "response_id": response, "model": model, "status": "completed",
            "native_receipt": span, "corroborating_receipt": witness,
        })

    def readback(self, kind, initial, final, extent, observed, links, **fields):
        self.artifacts.append({
            "owner_id": self.old, "native_session_id": self.old, "artifact_alias": kind, "kind": kind,
            "initial_sha256": initial, "final_sha256": final,
            "first_sequence": extent[0], "last_sequence": extent[1],
        })
        digest_key = "transcript_sha256" if kind == "native_transcript" else "record_sha256"
        self.lifecycle("ready", f"reopen-{kind}", kind, observed,
                       details={"related_ids": [kind, *links], "ordinals": extent},
                       **{digest_key: final}, **fields)

    def envelope(self, evidence, responses, proofs, first, final, row_digests):
        graph, models, logs, _, _ = first
        self.lifecycle("start", "startup", "SessionStart", evidence["startup_unix_ns"],
                       source="startup", collector_live=True, forwarder_live=True)
        accepted = self.input(evidence)
        for span, (event, parents) in sorted(graph.items()):
            if event in STRUCTURE:
                self.add("corroboration", span, event, self.generation_fields(parent_span_ids=parents))
        for request, (_, row) in sorted(models.items(), key=lambda item: (
                item[1][0], proofs[item[0]]["span_sha256"])):
            self.generation(proofs[request], responses[request], graph, row, logs[request])
        return self.close(evidence, accepted, final[-2:], row_digests)

    def close(self, evidence, accepted, stored_digests, row_digests):
        transcript_extent = evidence["transcript_ordinals"]
        transcript_details = {"related_ids": ["native_transcript"], "ordinals": transcript_extent}
        stop_digest, terminal_digest = (evidence[key] for key in ("stop_transcript_sha256", "terminal_transcript_sha256"))
        self.lifecycle("stop", "stop", "Stop", evidence["stop_unix_ns"], active_background=evidence["stop_background_count"],
                       scheduled_work=evidence["stop_scheduled_count"], transcript_sha256=stop_digest,
                       details={**transcript_details, "active": False})
        self.lifecycle("terminal", "terminal", "SessionEnd", evidence["terminal_unix_ns"],
                       transcript_sha256=terminal_digest, details={**transcript_details, "reason": "clear"})
        snapshots = [evidence[key] for key in ("spool_at_drain", "spool_at_successor")]
        spool_digests = [digest(json_bytes({key: snapshot[key] for key in ("batch_sha256", "model_proofs")}))
                         for snapshot in snapshots]
        batch_count, traces, logs, models = (
            snapshots[0][key] for key in ("batch_count", "trace_count", "api_log_count", "model_count")
        )
        counts = {"records_received": batch_count, "trace_rows": traces, "log_rows": logs}
        closed = {"collector_live": not evidence["receiver_closed"],
                  "forwarder_live": not evidence["forwarder_closed"]}
        self.lifecycle("flush", "drain", "DrainComplete", evidence["drain_unix_ns"],
                       **closed, **counts, model_responses=models, pending_batches=0, delta=False,
                       record_sha256=COLLECTOR.whole_receipt_digest([
                           self.capture, self.old, spool_digests[1], row_digests[1],
                       ]), details={"related_ids": ["native_otlp", "braintrust_scoped_rows"]})
        self.lifecycle("successor", "successor", "SessionStart", evidence["successor_unix_ns"],
                       session=self.new, prior=self.old, source="clear", **closed,
                       model_responses=evidence["successor_model_responses"])
        self.add("inventory", "inventory", "native_transcript", {
            "native_agent_id": self.old, "native_parent_agent_id": None, "native_edge_id": None,
            "native_agent_type": None, "native_turn_id": None, "lifecycle_start_id": "startup",
            "lifecycle_stop_id": "terminal", "terminal_status": "completed", "members": [self.old],
            "ancestry": [],
        })
        self.readback("native_transcript", stop_digest, terminal_digest, transcript_extent,
                      evidence["terminal_unix_ns"], ["terminal", "drain"])
        self.readback("native_otlp", *spool_digests, [0, batch_count - 1],
                      evidence["successor_unix_ns"], ["drain"], **counts)
        self.readback("braintrust_scoped_rows", *row_digests, [0, traces + logs - 1], None, ["drain"])
        parent_final, token_final = stored_digests
        return {
            "schema_version": 1, "producer_version": "claude-cloud-close-projector-v1",
            "capture_id": self.capture, "root_id": self.old,
            "agents": [{"agent_id": self.old, "parent_id": None, "start": "startup", "stop": "terminal",
                        "receipt_ids": ["startup", "terminal", "inventory"]}],
            "inputs": [accepted], "generations": self.generations,
            "window": {
                "scope": SCOPE, "start": "startup", "stop": "terminal", "flush": "drain",
                "process_exit_code": None, "overflow": False, "lost_records": False,
                "native_system": {
                    "receipts": self.receipts, "session_ids": [self.old, self.new],
                    "model_allowlist": sorted({row["model"] for row in self.generations}),
                    "custody": {
                        "input_readback": {
                            "mechanism": "hosted_exact_initial", "open_receipt": "startup",
                            "closed_receipt": "terminal", "accepted_ids": [accepted["accepted_id"]],
                            "submitted_ids": ["launch"],
                        },
                        "source_readback": self.artifacts,
                    },
                    "cloud_close": {
                        "old_session_id": self.old, "new_session_id": self.new,
                        "capture_scope": self.capture, "boot_scope": self.boot, "startup_id": "startup",
                        "submit_id": "submit", "stop_id": "stop", "ready_id": "stop", "close_id": "terminal",
                        "successor_id": "successor", "drain_id": "drain", "pending_batches": 0,
                        "matched_trace_rows": traces, "matched_log_rows": logs, "matched_model_rows": models,
                        "scoped_parent_digest": snapshots[0]["parent_sha256"],
                        "stored_parent_digest": parent_final, "scoped_token_digest": snapshots[0]["token_sha256"],
                        "stored_token_digest": token_final,
                        "drain_delta": {"batches": 0, "received_logs": 0, "received_spans": 0},
                    },
                },
            },
        }


def project(bundle, export_path):
    record(bundle, ("version", "project_id", "launch", "close_witness", "readbacks"))
    if type(bundle["version"]) is not int or bundle["version"] != 1:
        raise COLLECTOR.SourceError
    project_id = COLLECTOR.match(bundle["project_id"], PROJECT)
    require(bundle["launch"] is not None)
    launch = record(bundle["launch"], LAUNCH_FIELDS)
    for key in ("repository", "ref", "environment"):
        typed(launch[key], str)
    for key, pattern in (("source_commit", COMMIT), ("hosted_session_sha256", COLLECTOR.SHA256),
                         ("run_id", RUN), ("task_prompt_sha256", COLLECTOR.SHA256)):
        COLLECTOR.match(launch[key], pattern)
    receipt, evidence, responses, proofs = validate_witness(launch, bundle["close_witness"])
    traversals = COLLECTOR.list_of(bundle["readbacks"])
    require(len(traversals) == 2)
    for item in traversals:
        record(item, ("project_id", "run_id", "pages"))
        COLLECTOR.list_of(item["pages"])
    require(sum(len(item["pages"]) for item in traversals) <= MAX_PAGES)
    sources = [traversal_rows(item, project_id, launch["run_id"]) for item in traversals]
    row_digests = [digest(json_bytes(rows)) for rows in sources]
    require(row_digests[0] == row_digests[1])
    projections = [reconcile(rows, receipt, evidence, evidence[key], responses, proofs) for rows, key in
                   zip(sources, ("spool_at_drain", "spool_at_successor"))]
    export = Export(receipt, evidence, launch["run_id"])
    data = export.envelope(evidence, responses, proofs, *projections, row_digests)
    try:
        window = COLLECTOR.whole_session(export.session, data)
        require(COLLECTOR.agent_report(export.old, export.session, window)["complete"])
    except COLLECTOR.SourceError as error:
        raise Incomplete from error
    payload = json_bytes(data)
    manifest = json_bytes({"version": 1, "sessions": [{
        "session_id": export.old, "role": export.session.role, "adapter": "claude-cloud",
        "source_version": VERSION,
        "inventory": {"root_agent_id": export.old, "agent_ids": [export.old], "complete": True},
        "exports": [{"path": str(export_path), "sha256": digest(payload)}],
    }]})
    return payload, manifest


def external_path(value, worktrees):
    path = Path(value)
    if not path.is_absolute() or path.name in ("", ".."):
        raise COLLECTOR.InvalidInput
    path = path.parent.resolve(strict=True) / path.name
    if any(path.is_relative_to(tree) for tree in worktrees):
        raise COLLECTOR.InvalidInput
    return path


def read_bundle(path):
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as source:
        info = os.fstat(source.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise COLLECTOR.InvalidInput
        if info.st_size > MAX_BYTES:
            raise COLLECTOR.InvalidInput
        contents = source.read(MAX_BYTES)
        after = os.fstat(source.fileno())
        if len(contents) != info.st_size or (after.st_size, after.st_mtime_ns) != (info.st_size, info.st_mtime_ns):
            raise COLLECTOR.InvalidInput
    return COLLECTOR.decode(contents)


def publish(outputs):
    temporary = []
    installed = []
    try:
        for path, contents in outputs:
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
                temporary.append((Path(stream.name), path))
                os.fchmod(stream.fileno(), 0o600)
                stream.write(contents)
                stream.flush()
                os.fsync(stream.fileno())
        for stage, path in temporary:
            os.link(stage, path)
            installed.append((stage, path))
    except BaseException:
        for stage, path in installed:
            if path.exists() and path.samefile(stage):
                path.unlink()
        raise
    finally:
        for stage, _ in temporary:
            stage.unlink()


def main():
    parser = COLLECTOR.Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--bundle", required=True)
    parser.add_argument("--export", required=True)
    parser.add_argument("--manifest", required=True)
    try:
        args = parser.parse_args()
        worktrees = COLLECTOR.read_worktrees()
        bundle_path, export, manifest = (
            external_path(path, worktrees) for path in (args.bundle, args.export, args.manifest)
        )
        if export == manifest or any(os.path.lexists(output) for output in (export, manifest)):
            raise COLLECTOR.InvalidInput
        payload, manifest_data = project(read_bundle(bundle_path), export)
        publish(((export, payload), (manifest, manifest_data)))
    except Incomplete:
        print("project-claude-cloud-close: incomplete evidence", file=sys.stderr)
        return 3
    except (COLLECTOR.InvalidInput, COLLECTOR.SourceError, OSError, ValueError, TypeError, RecursionError):
        print("project-claude-cloud-close: invalid input", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
