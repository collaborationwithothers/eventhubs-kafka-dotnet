"""Verify the offline collector with synthetic native-shaped metadata."""
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock


SCRIPT = Path(__file__).resolve().parents[1] / "session-usage.py"
REPO = SCRIPT.parents[1]
VERSIONS = {
    "claude-local": "2.1.331",
    "claude-cloud": "braintrust-observed-v1",
    "codex-local": "0.171.0-alpha.13",
    "antigravity-local": "1.5.24",
}
METRICS = (
    "model_steps", "user_requests", "input_tokens", "output_tokens",
    "cached_input_tokens", "cache_write_input_tokens", "reasoning_output_tokens",
)
REASONS = {
    "source_incomplete", "missing_agent", "missing_model_steps", "missing_user_requests",
    "missing_tokens", "unverified_mapping", "overlapping_history",
}
DIAGNOSTICS = {2: "invalid input", 3: "incomplete data", 4: "source error"}


def claude(*records, session_id="synthetic-session"):
    return {
        "version": 1,
        "session_id": session_id,
        "capture_complete": False,
        "process_capture_failed": False,
        "ledger": {"version": 1, "records": list(records), "overflow": False},
    }


def claude_step(index, input_tokens, output_tokens, *, agent=None, turn="turn-001", **usage):
    return {
        "kind": "step",
        "turn_id": turn,
        "index": index,
        "agent_id": agent,
        "response_observed": True,
        "stream_observed": True,
        "model": "synthetic-model",
        "usage": {"input_tokens": input_tokens, "output_tokens": output_tokens, **usage},
    }


def codex_response(thread, response_id, input_tokens, output_tokens, **usage):
    tokens = {"input_tokens": input_tokens, "output_tokens": output_tokens, **usage}
    identity = {"thread_id": thread, "response_id": response_id}
    hook = {
        "hook_event_name": "PostModelRequest",
        "status": "completed",
        "kind": "sampling",
        **identity,
        "token_usage": dict(tokens),
    }
    rollout = {"type": "token_usage_record", "payload": {**identity, "usage": dict(tokens)}}
    return hook, rollout


def codex(*responses, edges=()):
    return {
        "PostModelRequest": [hook for hook, _ in responses],
        "rollout": [row for _, row in responses],
        "thread_spawn_edges": [
            {"parent_thread_id": parent, "child_thread_id": child}
            for parent, child in edges
        ],
    }


def cloud_row(span, name, kind, parent=None, metadata=None, metrics=None):
    return {
        "span_id": span,
        "span_parents": [] if parent is None else [parent],
        "root_span_id": "span-root",
        "span_attributes": {"name": f"claude_code.{name}", "type": kind},
        "metadata": metadata or {},
        "metrics": metrics or {},
    }


def cloud_pair(span, request, log_span, uncached, cached, written, output, *,
               parent=None, source="sdk", agent=None):
    metadata = {"request_id": request, "native_model": "synthetic-model"}
    if agent is not None:
        metadata["agent_id"] = agent
    model = cloud_row(span, "llm_request", "llm", parent, {
        **metadata, "query_source_safe": source,
    }, {
        "prompt_tokens": uncached + cached + written,
        "completion_tokens": output,
        "prompt_cached_tokens": cached,
    })
    log = cloud_row(log_span, "api_request", "log", metadata={
        **metadata,
        "event.name": "api_request",
        "input_tokens": uncached,
        "cache_read_tokens": cached,
        "cache_creation_tokens": written,
        "output_tokens": output,
    })
    return model, log


def cloud_child_path():
    return [
        cloud_row("span-002", "tool.execution", "task", "span-tool"),
        cloud_row("span-tool", "tool", "tool", "span-main"),
        cloud_row("span-main", "interaction", "task"),
    ]


def cloud_observed_pair(span, request, log_span, uncached, cached, written, output, **attribution):
    model, log = cloud_pair(span, request, log_span, uncached, cached, written, output, **attribution)
    model["metadata"].update({
        "gen_ai.response.id": request,
        "success": True,
        "native_request_attempt_count": 1,
        "native_request_event_ordinals": [1],
        "input_tokens": uncached,
        "cache_read_tokens": cached,
        "cache_creation_tokens": written,
        "output_tokens": output,
    })
    model["metrics"]["prompt_cache_creation_tokens"] = written
    return model, log


def cloud_observed(*rows):
    return {"producer_version": "2.1.337", "data": list(rows)}


def antigravity_step(index, raw_input, output, cached):
    return {
        "type": "PLANNER_RESPONSE",
        "source": "MODEL",
        "status": "DONE",
        "step_index": index,
        "model": "synthetic-model",
        "input_tokens": raw_input,
        "output_tokens": output,
        "cache_read_tokens": cached,
    }


def antigravity_status(conversation, uncached, cached, output):
    return {
        "conversation_id": conversation,
        "input_tokens": uncached,
        "cache_read_input_tokens": cached,
        "cache_creation_input_tokens": 0,
        "output_tokens": output,
    }


def antigravity_observed(conversation, steps, statuses):
    return {
        "conversations": [{"conversation_id": conversation, "transcript": steps}],
        "step_updates": [],
        "cache_status_updates": statuses,
    }


WHOLE_VERSIONS = {
    "claude-local": ("2.1.337-whole-v1", "2.1.337", "closed_stdin_sdk"),
    "claude-cloud": ("braintrust-whole-v1", "2.1.337", "hosted_exact_initial"),
    "codex-local": ("0.171.0-alpha.13-whole-v1", "0.171.0-alpha.13", "closed_stdin_exec"),
    "antigravity-local": ("1.5.25-whole-v1", "1.5.25", "closed_stdin_headless"),
}
ROOT, CHILD = "agent-root", "agent-child"
OLD, NEW = "session-01", "session-02"


def metadata_digest(values):
    return hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()


class WholeFixture:
    def __init__(self, adapter, models, *, child=True):
        self.adapter = adapter
        _, runtime, mechanism = WHOLE_VERSIONS[adapter]
        self.cloud = adapter == "claude-cloud"
        self.own_sessions = {ROOT: ROOT if adapter == "antigravity-local" else OLD}
        if child:
            self.own_sessions[CHILD] = {"codex-local": "session-child", "antigravity-local": CHILD}.get(adapter, OLD)
        sessions = sorted(set(self.own_sessions.values()) | ({NEW} if self.cloud else set()))
        self.receipts = []
        self.admissions = []
        self.generations = []
        self.agents = []
        self.readback = {"mechanism": mechanism, "open_receipt": "start", "closed_receipt": "stop",
                         "accepted_ids": [], "submitted_ids": []}
        self.artifacts = []
        self.system = {"receipts": self.receipts, "session_ids": sessions, "model_allowlist": models,
                       "custody": {"input_readback": self.readback, "source_readback": self.artifacts}}
        self.source = {
            "schema_version": 1, "producer_version": runtime, "capture_id": "capture-1", "root_id": ROOT,
            "window": {"scope": "hosted_native_clear" if self.cloud else "fresh_process",
                       "start": "start", "stop": "stop", "flush": "flush",
                       "process_exit_code": None if self.cloud else 0, "overflow": False,
                       "lost_records": False, "native_system": self.system},
            "agents": self.agents, "inputs": self.admissions, "generations": self.generations,
        }
        self.lifecycle("start", "start", "SessionStart", source="startup", timestamp=1 if self.cloud else None,
                       collector_live=True, forwarder_live=True)

    def receipt(self, kind, identity, event, fields, owner=ROOT, *, session=None, **details):
        session = self.own_sessions[owner] if session is None else session
        details = {**dict.fromkeys(("attempt", "ordinals", "exit_code", "active", "reason", "usage")),
                   "source_event": event, "related_ids": [],
                   "source_fields": {"native_session_id": session, **fields}, **details}
        self.receipts.append({"kind": kind, "id": identity, "session_id": session, "owner_id": owner,
                              "sequence": len(self.receipts), "details": details})

    def lifecycle(self, kind, identity, event, owner=ROOT, *, timestamp=None, session=None, source=None,
                  prior=None, details=None, **fields):
        nullable = ("collector_live", "forwarder_live", "active_background", "scheduled_work",
                    "transcript_sha256", "record_sha256", "records_received", "log_rows", "trace_rows",
                    "model_responses", "pending_batches", "delta", "exit_status")
        self.receipt(kind, identity, event, {
            **dict.fromkeys(nullable), "prior_native_session_id": prior, "capture_scope": "capture-1",
            "boot_scope": "boot-1", "source": event if source is None else source,
            "observed_unix_ns": timestamp, **fields,
        }, owner, session=session, **(details or {}))

    def artifact(self, owner, kind, *, ordinals=None, suffix=""):
        alias = f"{owner}-{kind}{suffix}"
        owned = ordinals if ordinals is not None else [
            receipt["sequence"] for receipt in self.receipts if receipt["owner_id"] == owner
            and receipt["session_id"] == self.own_sessions[owner]
        ]
        digest = metadata_digest([alias, owned])
        bounds = [min(owned), max(owned)]
        self.artifacts.append({"owner_id": owner, "native_session_id": self.own_sessions[owner],
                               "artifact_alias": alias, "kind": kind,
                               "initial_sha256": digest, "final_sha256": digest,
                               "first_sequence": bounds[0], "last_sequence": bounds[1]})
        self.lifecycle("ready", f"readback-{alias}", kind, owner, record_sha256=digest,
                       details={"related_ids": [alias], "ordinals": bounds})
        return alias, digest

    def topology(self):
        agent_type = "general-purpose" if self.adapter.startswith("claude") else "default"
        self.receipt("inventory", "inventory", {
            "claude-local": "native_transcript", "claude-cloud": "native_transcript",
            "codex-local": "thread_spawn_edges", "antigravity-local": "step_update",
        }[self.adapter], {"native_agent_id": ROOT, "native_parent_agent_id": None, "native_edge_id": None,
                          "native_agent_type": None, "native_turn_id": "turn-root",
                          "lifecycle_start_id": "start", "lifecycle_stop_id": "stop",
                          "terminal_status": "completed", "members": list(self.own_sessions), "ancestry": []})
        self.agents.append({"agent_id": ROOT, "parent_id": None, "start": "start", "stop": "stop",
                            "receipt_ids": ["start", "stop", "inventory"]})
        if CHILD in self.own_sessions:
            self.receipt("spawn", "spawn", {
                "claude-local": "spawn", "claude-cloud": "SubagentStart",
                "codex-local": "thread_spawn_edges", "antigravity-local": "step_update",
            }[self.adapter], {"native_agent_id": CHILD, "native_parent_agent_id": ROOT,
                              "native_edge_id": "edge-child", "native_agent_type": agent_type,
                              "native_turn_id": "turn-child", "lifecycle_start_id": "child-start",
                              "lifecycle_stop_id": "child-stop", "terminal_status": "completed",
                              "members": [], "ancestry": [ROOT]}, CHILD)
            receipt_ids = ["child-start", "child-stop", "spawn"]
            if self.adapter == "codex-local":
                receipt_ids.extend(("session-meta-child", "task_started", "task_complete"))
            self.agents.append({"agent_id": CHILD, "parent_id": ROOT, "start": "child-start",
                                "stop": "child-stop", "receipt_ids": receipt_ids})

    def admission(self, key, owner=ROOT, *, source_kind="programmatic", origin=None, timestamp=None,
                  custody=True, native_event=None):
        event, item, default_origin = {
            "claude-local": ("prompt.submit", "user_prompt", "sdk"),
            "claude-cloud": ("UserPromptSubmit", "user_prompt", "sdk"),
            "codex-local": ("UserPromptSubmit", "UserMessage", "programmatic"),
            "antigravity-local": ("USER_EXPLICIT", "USER_INPUT", "programmatic"),
        }[self.adapter]
        if native_event is not None:
            event = native_event
        if source_kind == "system":
            item = "task-notification"
        if event == "session.append":
            item = "user"
        accepted, ingress = f"accepted-{key}", f"ingress-{key}"
        fields = {"native_agent_id": owner, "accepted_id": accepted,
                  "native_turn_id": "turn-root" if owner == ROOT else "turn-child", "native_item_type": item,
                  "origin_label": origin or default_origin, "ingress_id": ingress,
                  "digest": metadata_digest(accepted), "source_event": event, "observed_unix_ns": timestamp}
        if custody:
            actor = {"human": "supervised_human", "delegate": "delegate", "system": "system"}.get(
                source_kind, fields["origin_label"],
            )
            actor_event = "hosted_exact_initial" if self.cloud and source_kind == "programmatic" else "ingress"
            self.receipt("ingress", ingress, actor_event, {**fields, "origin_label": actor,
                         "source_event": actor_event}, owner)
            if source_kind in ("programmatic", "human"):
                self.readback["submitted_ids"].append(ingress)
        accepted_event = {
            "claude-local": "user_prompt.message.uuid", "claude-cloud": "native_transcript",
            "codex-local": "item_completed", "antigravity-local": "USER_INPUT",
        }[self.adapter]
        if event == "session.append":
            accepted_event = "native_transcript"
        accepted_witness = f"durable-{key}"
        self.receipt("input", key, event, fields, owner, related_ids=[accepted_witness])
        self.receipt("ingress", accepted_witness, accepted_event, {
            **fields, "origin_label": None, "source_event": accepted_event, "observed_unix_ns": None,
        }, owner)
        self.readback["accepted_ids"].append(accepted)
        self.admissions.append({"agent_id": owner, "receipt_id": key, "accepted_id": accepted,
                                "source_kind": source_kind, "provenance_id": ingress if custody else None})

    def generation(self, owner, response, counters, model, source_class, *, parents=(), status="completed",
                   ordinal=1):
        event, witness, semantics = {
            "claude-local": ("claude_code.llm_request", "claude_code.api_request", "claude_raw"),
            "claude-cloud": ("claude_code.llm_request", "native_transcript", "claude_raw"),
            "codex-local": ("PostModelRequest", "token_usage_record", "inclusive"),
            "antigravity-local": ("PLANNER_RESPONSE", "step_update", "neon_partition"),
        }[self.adapter]
        if source_class == "agent_classifier":
            witness = "Braintrust"
        if self.adapter == "antigravity-local" and owner == CHILD:
            witness = "PostInvocation"
        is_step = isinstance(response, int)
        key = f"{owner}-{response}" if is_step else response
        native_id, witness_id = f"generation-{key}", f"witness-{key}"
        uncached, output, cached, write, reasoning = counters
        input_tokens = uncached
        if semantics != "inclusive":
            components = (uncached, cached, write) if semantics == "claude_raw" else (uncached, cached)
            input_tokens = None if None in components else sum(components)
        fields = {"native_agent_id": owner, "native_turn_id": "turn-root" if owner == ROOT else "turn-child",
                  "native_request_id": key, "native_response_id": None if is_step else response,
                  "native_message_id": (f"message-{key}" if semantics == "claude_raw"
                                        and source_class not in ("agent_classifier", "prompt_suggestion") else None),
                  "native_generation_index": response if is_step else None, "native_attempt_id": f"attempt-{key}",
                  "native_attempt_count": 1, "attempt_ordinals": [ordinal], "native_model": model,
                  "source_class": source_class, "terminal_status": status, "parent_span_ids": list(parents),
                  "token_semantics": semantics, "token_counters": list(counters),
                  "native_total_tokens": (input_tokens + output if semantics == "inclusive"
                                          and input_tokens is not None and output is not None else None)}
        usage = dict(zip(METRICS[2:], (input_tokens, output, cached, write, reasoning)))
        if self.adapter == "codex-local":
            self.receipt("corroboration", f"pre-{key}", "PreModelRequest", {
                **fields, "native_response_id": None, "token_semantics": "unavailable",
                "token_counters": [None] * 5, "native_total_tokens": None,
            }, owner, attempt=ordinal, ordinals=[ordinal], related_ids=[f"attempt-{key}"])
        related = [witness_id]
        if self.adapter == "antigravity-local":
            before = f"invocation-pre-{key}"
            after = f"invocation-post-{key}"
            self.lifecycle("ready", before, "PreInvocation", owner,
                           details={"related_ids": [fields["native_attempt_id"]]})
            related.extend((before, after))
        if self.adapter == "codex-local":
            related.append(f"pre-{key}")
        if self.adapter == "claude-local" and source_class != "prompt_suggestion":
            step_id = f"typed-step-{key}"
            self.receipt("corroboration", step_id, "turn.step", {**fields, "token_counters": list(counters)}, owner,
                         usage=dict(usage), attempt=ordinal, ordinals=[ordinal])
            related.append(step_id)
        self.receipt("generation", native_id, event, fields, owner, usage=usage,
                     attempt=ordinal, ordinals=[ordinal], related_ids=related)
        self.receipt("corroboration", witness_id, witness, {**fields, "token_counters": list(counters)}, owner,
                     usage=dict(usage), attempt=ordinal, ordinals=[ordinal], related_ids=[native_id])
        if self.adapter == "antigravity-local":
            self.lifecycle("ready", after, "PostInvocation", owner,
                           details={"related_ids": [fields["native_attempt_id"]]})
        identity = [self.own_sessions[owner], response] if is_step else response
        self.generations.append({"agent_id": owner, "response_id": identity, "model": model, "status": status,
                                 "native_receipt": native_id, "corroborating_receipt": witness_id})

    def receipt_by_id(self, identity):
        return next(row for row in self.receipts if row["id"] == identity)

    def fields(self, identity):
        return self.receipt_by_id(identity)["details"]["source_fields"]

    def move_receipts_before(self, identities, before):
        for identity in identities:
            receipt = self.receipt_by_id(identity)
            self.receipts.remove(receipt)
            self.receipts.insert(self.receipts.index(self.receipt_by_id(before)), receipt)
        for sequence, receipt in enumerate(self.receipts):
            receipt["sequence"] = sequence
        for artifact in self.artifacts:
            if artifact["kind"] == "scoped_rollout":
                self.bind_rollout(artifact)
            elif artifact["kind"] == "thread_spawn_edges":
                self.bind_tree(artifact)

    def bind_tree(self, artifact):
        alias = artifact["artifact_alias"]
        flush = self.receipt_by_id("flush")
        tree = [receipt for receipt in self.receipts if receipt["kind"] in {"inventory", "spawn"}]
        bounds = [flush["sequence"], max(row["sequence"] for row in tree)]
        artifact["first_sequence"], artifact["last_sequence"] = bounds
        for row in [flush, *tree]:
            if alias not in row["details"]["related_ids"]:
                row["details"]["related_ids"].append(alias)
        edges = []
        for row in tree:
            if row["kind"] == "spawn":
                fields = row["details"]["source_fields"]
                row["details"]["reason"] = "open"
                edges.append([fields["native_parent_agent_id"], fields["native_agent_id"], fields["native_edge_id"], "open"])
        graph = {"capture_scope": self.source["capture_id"], "session_id": flush["session_id"], "root_id": ROOT,
                 "members": sorted(self.own_sessions), "edges": sorted(edges)}
        digest = hashlib.sha256(json.dumps(graph, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        artifact.update(initial_sha256=digest, final_sha256=digest)
        flush["details"]["ordinals"] = bounds
        flush["details"]["source_fields"]["record_sha256"] = digest

    def bind_rollout(self, artifact):
        if artifact["owner_id"] == ROOT:
            identifiers = ("session-meta-root", "root-task-complete")
        else:
            identifiers = ("session-meta-child", "task_complete")
        linked = [row for row in self.receipts if row["id"] in identifiers]
        if len(linked) != len(identifiers):
            return
        bounds = [row["sequence"] for row in linked]
        artifact["first_sequence"], artifact["last_sequence"] = bounds
        for row in linked:
            details = row["details"]
            if artifact["artifact_alias"] not in details["related_ids"]:
                details["related_ids"].append(artifact["artifact_alias"])
            details["ordinals"] = bounds
            details["source_fields"]["transcript_sha256"] = artifact["final_sha256"]
        ready = self.receipt_by_id(f'readback-{artifact["artifact_alias"]}')["details"]
        ready["ordinals"] = bounds
        ready["related_ids"] = [artifact["artifact_alias"], *identifiers]

    def child_boundary(self, kind):
        if CHILD not in self.own_sessions:
            return
        events = {"start": "SubagentStart", "stop": "SubagentStop"}
        if self.adapter == "antigravity-local":
            events = {"start": "init", "stop": "Stop"}
        event = events[kind]
        self.lifecycle(kind, f"child-{kind}", event, CHILD, details={"active": False} if kind == "stop" else {})

    def local_close(self, *, stop="Stop", flush="process_exit", suffix=""):
        self.lifecycle("terminal" if stop == "SessionEnd" else "stop", f"stop{suffix}", stop,
                       active_background=0, scheduled_work=0,
                       details={"active": False, "reason": "other", "related_ids": ["turn-root"]})
        if flush == "otlp_flush":
            self.lifecycle("terminal", "process-exit", "process_exit", exit_status=0, details={"exit_code": 0})
        self.lifecycle("flush", f"flush{suffix}", flush, exit_status=0, pending_batches=0, delta=False,
                       details={"exit_code": 0}, collector_live=True)

    def structure(self, identity, event, parents, owner=ROOT):
        self.receipt("corroboration", identity, event, {
            "native_agent_id": owner, "native_turn_id": None, "native_request_id": None,
            "native_response_id": None, "native_message_id": None, "native_generation_index": None,
            "native_attempt_id": None, "native_attempt_count": None, "attempt_ordinals": [],
            "source_class": "structure", "native_model": None, "terminal_status": "completed",
            "parent_span_ids": list(parents), "token_semantics": "unavailable",
            "token_counters": [None] * 5, "native_total_tokens": None,
        }, owner)


def whole_claude_local(*, human=False, model="claude-haiku-5-5", coordinator_owner=CHILD,
                       coordinator_event=None):
    fixture = WholeFixture("claude-local", [model])
    fixture.lifecycle("start", "typed-start", "session.start")
    fixture.admission("submit", source_kind="human" if human else "programmatic",
                      origin="composer" if human else "sdk")
    if human:
        fixture.admission("notification", source_kind="system", origin="task-notification")
    fixture.generation(ROOT, "request-1", (2, 171, 3387, 2917, None), model, "sdk")
    fixture.child_boundary("start")
    fixture.admission("delegation", owner=coordinator_owner, source_kind="delegate", origin="coordinator",
                      native_event=coordinator_event)
    fixture.generation(ROOT, "request-2", (2, 3, 6304, 392, None), model, "sdk")
    fixture.generation(CHILD, "request-3", (2, 3, 0, 1927, None), model, "agent.custom")
    fixture.child_boundary("stop")
    fixture.generation(ROOT, "request-4", (506, 59, 6696, 3, None), model, "prompt_suggestion")
    fixture.lifecycle("terminal", "typed-end", "session.end", details={"reason": "other"})
    ledger_ordinals = list(range(16))
    projected_ids = {"typed-start", "typed-end", *(row["receipt_id"] for row in fixture.admissions)}
    typed_rows = [row for row in fixture.receipts if row["id"] in projected_ids
                  or row["details"]["source_event"] == "turn.step"]
    typed_ordinals = [*ledger_ordinals[:len(typed_rows) - 1], ledger_ordinals[-1]]
    for row, ordinal in zip(typed_rows, typed_ordinals):
        row["details"]["ordinals"] = [ordinal]
    fixture.lifecycle("flush", "typed-ledger", "typed_ledger_contiguous", records_received=len(ledger_ordinals),
                      details={"ordinals": ledger_ordinals})
    fixture.local_close(stop="SessionEnd", flush="otlp_flush")
    fixture.topology()
    alias, digest = fixture.artifact(ROOT, "typed_ledger", ordinals=ledger_ordinals)
    fixture.receipt_by_id("typed-ledger")["details"]["related_ids"] = [alias, *(row["id"] for row in typed_rows)]
    fixture.fields("typed-ledger")["record_sha256"] = digest
    artifact = fixture.receipt_by_id(f"readback-{alias}")["details"]
    artifact.update(related_ids=fixture.receipt_by_id("typed-ledger")["details"]["related_ids"].copy(),
                    ordinals=typed_ordinals.copy())
    artifact["source_fields"]["records_received"] = len(ledger_ordinals)
    for owner in fixture.own_sessions:
        _, transcript = fixture.artifact(owner, "native_transcript")
        fixture.fields("stop" if owner == ROOT else "child-stop")["transcript_sha256"] = transcript
    modeled = len(fixture.generations)
    fixture.fields("flush").update(trace_rows=modeled, log_rows=modeled)
    _, native_digest = fixture.artifact(ROOT, "native_otlp", ordinals=[0, 2 * modeled - 1])
    fixture.fields("flush")["record_sha256"] = native_digest
    return fixture


def whole_codex(*, child=True, human=False, failed_attempt=False):
    model = "gpt-6.2-sol"
    fixture = WholeFixture("codex-local", [model], child=child)
    fixture.lifecycle("start", "thread-start", "thread.started")
    fixture.lifecycle("start", "turn-start", "turn.started", details={"related_ids": ["turn-root"]})
    fixture.lifecycle("start", "session-meta-root", "session_meta", source="exec")
    fixture.lifecycle("start", "root-task-started", "task_started", details={"related_ids": ["turn-root"]})
    fixture.admission("submit", source_kind="human" if human else "programmatic")
    fixture.generation(ROOT, "response-1", (21913, 67, 5504, 0, 0), model, "sampling")
    if failed_attempt:
        attempt = {**fixture.fields("pre-response-1"), "native_request_id": "request-failed",
                   "native_attempt_id": "attempt-failed", "terminal_status": "failed"}
        fixture.receipt("corroboration", "pre-failed", "PreModelRequest", attempt, attempt=1, ordinals=[1])
        fixture.receipt("attempt_failed_before_response", "failed", "PostModelRequest", attempt,
                        attempt=1, ordinals=[1], related_ids=["pre-failed"])
    if human:
        fixture.admission("steer", source_kind="human")
    fixture.generation(ROOT, "response-2", (22001, 21, 21888, 0, 0), model, "sampling")
    if child:
        fixture.child_boundary("start")
        fixture.lifecycle("start", "session-meta-child", "session_meta", CHILD, source="subagent.thread_spawn",
                          details={"related_ids": [ROOT]})
        fixture.lifecycle("start", "task_started", "task_started", CHILD, details={"related_ids": ["turn-child"]})
        fixture.generation(CHILD, "response-3", (21498, 5, 0, 0, 0), model, "sampling")
        fixture.lifecycle("stop", "task_complete", "task_complete", CHILD, details={"related_ids": ["turn-child"]})
        fixture.child_boundary("stop")
    fixture.generation(ROOT, "response-4", (22083, 5, 21888, 0, 0), model, "sampling")
    fixture.lifecycle("stop", "root-task-complete", "task_complete", details={"related_ids": ["turn-root"]})
    fixture.lifecycle("terminal", "turn-complete", "turn.completed", details={"related_ids": ["turn-root"]})
    fixture.local_close()
    fixture.topology()
    fixture.artifact(ROOT, "thread_spawn_edges")
    fixture.bind_tree(fixture.artifacts[-1])
    for owner in fixture.own_sessions:
        fixture.artifact(owner, "scoped_rollout")
        fixture.bind_rollout(fixture.artifacts[-1])
    return fixture


def whole_antigravity():
    model = "gemini-4-neon-high"
    fixture = WholeFixture("antigravity-local", [model])
    fixture.source["window"]["scope"] = "fresh_and_explicit_resume"
    fixture.lifecycle("start", "init", "init")
    fixture.lifecycle("start", "pre-invocation", "PreInvocation", details={"related_ids": ["invocation-1"]})
    fixture.admission("submit")
    for index, uncached, output, read in ((1, 18190, 545, 0), (4, 2676, 2338, 16133)):
        fixture.generation(ROOT, index, (uncached, output, read, None, None), model, "MODEL")
    fixture.child_boundary("start")
    for index, uncached, output, read, write in ((1, 11527, 228, 0, None), (3, 2321, 146, 9470, None),
                                                  (5, 2235, 53, 9742, 0)):
        fixture.generation(CHILD, index, (uncached, output, read, write, None), model, "MODEL")
    fixture.child_boundary("stop")
    fixture.generation(ROOT, 7, (2643, 306, 18810, None, None), model, "MODEL")
    fixture.lifecycle("terminal", "result-initial", "result", exit_status=0)
    fixture.lifecycle("terminal", "post-invocation", "PostInvocation", details={"related_ids": ["invocation-1"]})
    fixture.local_close(suffix="-initial")
    repeated = [entry["native_receipt"] for entry in fixture.generations]
    prefix = metadata_digest(repeated)
    fixture.receipt("replay", "resume", "resume", {
        "previous_session_id": ROOT, "native_owner_id": ROOT, "prior_prefix_sha256": prefix,
        "replay_prefix_sha256": prefix, "prior_generation_count": len(repeated),
        "repeated_generation_ids": repeated, "resume_kind": "explicit_id",
    })
    fixture.lifecycle("start", "init-resumed", "init", prior=ROOT)
    for prior_id in repeated:
        prior = fixture.receipt_by_id(prior_id)
        fixture.receipt("corroboration", f"replay-{prior_id}", "PLANNER_RESPONSE",
                        deepcopy(prior["details"]["source_fields"]), prior["owner_id"],
                        related_ids=[prior_id], usage=deepcopy(prior["details"]["usage"]))
    fixture.lifecycle("start", "pre-invocation-resumed", "PreInvocation",
                      details={"related_ids": ["invocation-2"]})
    fixture.admission("resume-submit")
    fixture.generation(ROOT, 10, (2611, 298, 19404, None, None), model, "MODEL")
    fixture.generation(ROOT, 12, (2495, 227, 19966, 0, None), model, "MODEL")
    fixture.lifecycle("terminal", "result-resumed", "result", exit_status=0)
    fixture.lifecycle("terminal", "post-invocation-resumed", "PostInvocation",
                      details={"related_ids": ["invocation-2"]})
    fixture.local_close()
    fixture.topology()
    for kind, boundary, count, suffix in (("headless_stream", "flush-initial", 8, "-0"),
                                          ("headless_stream", "flush", 5, "-1"),
                                          ("native_invocations", "flush", 10, "")):
        alias, _ = fixture.artifact(ROOT, kind, ordinals=[0, count - 1], suffix=suffix)
        ready = fixture.receipt_by_id(f"readback-{alias}")
        ready["details"]["related_ids"].append(boundary)
        ready["details"]["source_fields"]["records_received"] = count
        field = "log_rows" if kind == "native_invocations" else "records_received"
        fixture.fields(boundary)[field] = count
    for owner in fixture.own_sessions:
        last = max(entry["response_id"][1] for entry in fixture.generations if entry["agent_id"] == owner)
        fixture.artifact(owner, "native_transcript", ordinals=[0, last])
    return fixture


def whole_claude_cloud():
    opus, haiku = "claude-opus-5-5", "claude-haiku-5-5"
    fixture = WholeFixture("claude-cloud", [opus, haiku])
    fixture.admission("submit", timestamp=2)
    graph = (
        ("main-interaction", "claude_code.interaction", ("outside-capture",), ROOT),
        ("task-interaction", "claude_code.interaction", ("outside-capture",), ROOT),
        ("main-tool", "claude_code.tool", ("main-interaction",), ROOT),
        ("child-execution", "claude_code.tool.execution", ("main-tool",), CHILD),
        ("task-tool", "claude_code.tool", ("task-interaction",), ROOT),
        ("task-execution", "claude_code.tool.execution", ("task-tool",), ROOT),
        ("main-blocked", "claude_code.tool.blocked_on_user", ("main-tool",), ROOT),
        ("task-blocked", "claude_code.tool.blocked_on_user", ("task-tool",), ROOT),
    )
    for identity, event, parents, owner in graph:
        fixture.structure(identity, event, parents, owner)
    fixture.generation(ROOT, "request-1", (2, 253, 67432, 11444, None), opus, "sdk",
                       parents=("main-interaction",))
    fixture.child_boundary("start")
    fixture.generation(CHILD, "request-2", (2, 61, 0, 65006, None), opus, "agent.builtin.general-purpose",
                       parents=("child-execution",))
    fixture.generation(CHILD, "request-3", (2, 6, 65006, 947, None), opus, "agent.builtin.general-purpose",
                       parents=("child-execution",))
    fixture.child_boundary("stop")
    fixture.generation(ROOT, "request-4", (2, 73, 78876, 1377, None), opus, "sdk",
                       parents=("main-interaction",))
    fixture.generation(ROOT, "request-5", (189, 227, 7010, 0, None), haiku, "agent_classifier",
                       parents=("main-interaction",))
    normalized = fixture.fields("witness-request-5")
    normalized.update(token_semantics="inclusive", token_counters=[7199, 227, 7010, 0, None])
    # Native transcript and request logs independently retain the four regular responses.
    for entry in fixture.generations[:-1]:
        native_id = entry["native_receipt"]
        native = fixture.receipt_by_id(native_id)
        log_fields = {key: value for key, value in fixture.fields(native_id).items() if key != "native_session_id"}
        fixture.receipt("corroboration", f"log-{entry['response_id']}", "claude_code.api_request",
                        log_fields, entry["agent_id"], usage=dict(native["details"]["usage"]))
    fixture.lifecycle("stop", "ordinary-stop", "Stop", timestamp=3, active_background=0, scheduled_work=0,
                       details={"active": False})
    fixture.lifecycle("ready", "ready", "ReadyToClear", timestamp=4)
    fixture.lifecycle("terminal", "stop", "SessionEnd", timestamp=5, details={"reason": "clear"})
    fixture.lifecycle("successor", "successor", "SessionStart", timestamp=6, session=NEW, source="clear",
                       prior=OLD, model_responses=0)
    fixture.lifecycle("flush", "flush", "DrainComplete", timestamp=7, collector_live=True, forwarder_live=True,
                       trace_rows=13, log_rows=4, model_responses=5, records_received=7, pending_batches=0, delta=False)
    fixture.topology()
    for owner in fixture.own_sessions:
        alias, transcript = fixture.artifact(owner, "native_transcript")
        terminal = fixture.receipt_by_id("stop" if owner == ROOT else "child-stop")["details"]
        terminal["source_fields"]["transcript_sha256"] = transcript
        terminal["related_ids"].append(alias)
        ready = fixture.receipt_by_id(f"readback-{alias}")["details"]
        terminal["ordinals"] = ready["ordinals"]
        if owner != ROOT:
            ready["related_ids"].extend(("child-stop", "flush"))
            ready["source_fields"]["transcript_sha256"] = transcript
    otlp_alias, otlp_digest = fixture.artifact(ROOT, "native_otlp", ordinals=[0, 6])
    fixture.fields(f"readback-{otlp_alias}").update(records_received=7, trace_rows=13, log_rows=4)
    stored_alias, stored_digest = fixture.artifact(ROOT, "braintrust_scoped_rows", ordinals=[0, 16])
    for alias in (otlp_alias, stored_alias):
        fixture.receipt_by_id(f"readback-{alias}")["details"]["related_ids"].append("flush")
        fixture.receipt_by_id("flush")["details"]["related_ids"].append(alias)
    binding = [fixture.source["capture_id"], OLD, otlp_digest, stored_digest]
    fixture.fields("flush")["record_sha256"] = hashlib.sha256(json.dumps(binding, separators=(",", ":")).encode()).hexdigest()
    transcript_digest = fixture.artifacts[0]["final_sha256"]
    fixture.fields("stop")["transcript_sha256"] = transcript_digest
    fixture.fields("ordinary-stop")["transcript_sha256"] = transcript_digest
    sources = [fixture.fields(entry["native_receipt"]) for entry in fixture.generations]
    model_edges = [(entry["native_receipt"], item["parent_span_ids"])
                   for entry, item in zip(fixture.generations, sources) if item["parent_span_ids"]]
    tool_edges = [(identity, list(parents)) for identity, _, parents, _ in graph if parents]
    parent_digest = metadata_digest(sorted(model_edges + tool_edges))
    token_digest = metadata_digest(sorted((item["native_response_id"], item["native_agent_id"],
                                           item["native_model"], item["token_counters"][:4]) for item in sources))
    fixture.system["cloud_close"] = {
        "old_session_id": OLD, "new_session_id": NEW, "capture_scope": "capture-1", "boot_scope": "boot-1",
        "startup_id": "start", "submit_id": "submit", "stop_id": "ordinary-stop", "ready_id": "ready",
        "close_id": "stop", "successor_id": "successor", "drain_id": "flush", "matched_trace_rows": 13,
        "matched_log_rows": 4, "matched_model_rows": 5, "scoped_parent_digest": parent_digest,
        "stored_parent_digest": parent_digest, "scoped_token_digest": token_digest, "stored_token_digest": token_digest,
        "pending_batches": 0, "drain_delta": {"batches": 0, "received_logs": 0, "received_spans": 0},
    }
    return fixture


def cloud_close_alias(value):
    return hashlib.sha256(value.encode()).hexdigest()


def whole_claude_cloud_after_drain(*, first_input=11):
    model = "claude-opus-5-5"
    fixture = WholeFixture("claude-cloud", [model], child=False)
    fixture.source["window"]["scope"] = "hosted_native_clear_after_drain"
    fixture.admission("submit", timestamp=2)
    interaction = cloud_close_alias("interaction")
    fixture.structure(interaction, "claude_code.interaction", ())
    hook = cloud_close_alias("stop-hook")
    fixture.structure(hook, "claude_code.hook", (interaction,))
    raw_responses = (
        ("first", "sdk", (first_input, 2, 3, 4, None)),
        ("second", "repl_main_thread", (13, 5, 7, 8, None)),
    )
    parents = [(hook, [interaction])]
    tokens = []
    responses = []
    for name, source, counters in raw_responses:
        request, span, message = (cloud_close_alias(f"{prefix}-{name}") for prefix in ("req", "span", "msg"))
        fixture.generation(ROOT, request, counters, model, source, parents=(interaction,))
        generation = fixture.generations[-1]
        witness_id = generation["corroborating_receipt"]
        native = fixture.receipt_by_id(generation["native_receipt"])
        generation["native_receipt"] = native["id"] = span
        fixture.receipt_by_id(witness_id)["details"]["related_ids"] = [span]
        fixture.fields(span)["native_message_id"] = None
        fixture.fields(witness_id)["native_message_id"] = message
        fixture.receipt("corroboration", f"log-{name}", "claude_code.api_request",
                        {**fixture.fields(span), "native_response_id": None,
                         "native_model": None if source == "sdk" else model},
                        usage=dict(native["details"]["usage"]))
        parents.append((span, [interaction]))
        tokens.append((request, "root", model, counters[:4]))
        responses.append({"request_sha256": request, "message_sha256": message, "model": model,
                          "input_tokens": counters[0], "output_tokens": counters[1],
                          "cache_read_input_tokens": counters[2], "cache_creation_input_tokens": counters[3]})

    transcript = {"accepted_input_sha256": fixture.fields("submit")["digest"],
                  "responses": sorted(responses, key=lambda row: row["request_sha256"])}
    transcript_digest = cloud_close_alias(json.dumps(transcript, sort_keys=True, separators=(",", ":")))
    fixture.lifecycle("stop", "ordinary-stop", "Stop", timestamp=3, active_background=0, scheduled_work=0)
    fixture.lifecycle("terminal", "stop", "SessionEnd", timestamp=4, details={"reason": "clear"})
    fixture.lifecycle("flush", "flush", "DrainComplete", timestamp=5, collector_live=False, forwarder_live=False,
                       trace_rows=4, log_rows=2, model_responses=2, records_received=1, pending_batches=0, delta=False)
    fixture.lifecycle("successor", "successor", "SessionStart", timestamp=6, session=NEW, source="clear",
                       prior=OLD, model_responses=0, collector_live=False, forwarder_live=False)
    fixture.topology()
    transcript_alias, _ = fixture.artifact(ROOT, "native_transcript", ordinals=[0, 2])
    transcript_artifact = fixture.artifacts[0]
    transcript_artifact.update(initial_sha256=transcript_digest, final_sha256=transcript_digest)
    for identity in ("ordinary-stop", "stop", f"readback-{transcript_alias}"):
        fixture.fields(identity)["transcript_sha256"] = transcript_digest
        receipt = fixture.receipt_by_id(identity)
        receipt["details"]["ordinals"] = [0, 2]
        receipt["details"]["related_ids"] = [transcript_alias]
    fixture.receipt_by_id(f"readback-{transcript_alias}")["details"]["related_ids"].extend(("stop", "flush"))
    otlp_alias, otlp_digest = fixture.artifact(ROOT, "native_otlp", ordinals=[0, 0])
    fixture.fields(f"readback-{otlp_alias}").update(records_received=1, trace_rows=4, log_rows=2)
    stores_alias, stores_digest = fixture.artifact(ROOT, "braintrust_scoped_rows", ordinals=[0, 5])
    for alias in (otlp_alias, stores_alias):
        fixture.receipt_by_id(f"readback-{alias}")["details"]["related_ids"].append("flush")
        fixture.receipt_by_id("flush")["details"]["related_ids"].append(alias)
    binding = [cloud_close_alias("capture-1"), cloud_close_alias(OLD), otlp_digest, stores_digest]
    fixture.fields("flush")["record_sha256"] = cloud_close_alias(json.dumps(binding, separators=(",", ":")))
    parent_digest, token_digest = metadata_digest(sorted(parents)), metadata_digest(sorted(tokens))
    fixture.system["cloud_close"] = {
        "old_session_id": OLD, "new_session_id": NEW, "capture_scope": "capture-1", "boot_scope": "boot-1",
        "startup_id": "start", "submit_id": "submit", "stop_id": "ordinary-stop", "ready_id": "ordinary-stop",
        "close_id": "stop", "successor_id": "successor", "drain_id": "flush", "matched_trace_rows": 4,
        "matched_log_rows": 2, "matched_model_rows": 2, "scoped_parent_digest": parent_digest,
        "stored_parent_digest": parent_digest, "scoped_token_digest": token_digest, "stored_token_digest": token_digest,
        "pending_batches": 0, "drain_delta": {"batches": 0, "received_logs": 0, "received_spans": 0},
    }

    aliases = {value: cloud_close_alias(value) for value in (ROOT, OLD, NEW, "capture-1", "boot-1", "accepted-submit")}

    def hash_aliases(value):
        if isinstance(value, dict):
            value.update({key: hash_aliases(item) for key, item in value.items()})
        if isinstance(value, list):
            value[:] = [hash_aliases(item) for item in value]
        return aliases.get(value, value) if isinstance(value, str) else value

    hash_aliases(fixture.source)
    fixture.own_sessions = {aliases[ROOT]: aliases[OLD]}
    return fixture


class SessionUsageTests(unittest.TestCase):
    def setUp(self):
        fixtures = tempfile.TemporaryDirectory()
        self.addCleanup(fixtures.cleanup)
        self.directory = Path(fixtures.name).resolve()

    def session(self, source=None, *, adapter="claude-local", session_id="synthetic-session",
                root="synthetic-root", agents=None, filename="native.json"):
        path = self.directory / filename
        if source is None:
            source = claude(session_id=session_id)
        path.write_text(json.dumps(source), encoding="utf-8")
        return {
            "session_id": session_id,
            "role": "planning",
            "adapter": adapter,
            "source_version": VERSIONS[adapter],
            "inventory": {
                "root_agent_id": root,
                "agent_ids": [root] if agents is None else agents,
                "complete": True,
            },
            "exports": [{"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}],
        }

    def run_cli(self, manifest=None, *extra, status=3):
        path = self.directory / "manifest.json"
        path.write_text(json.dumps(manifest), encoding="utf-8")
        result = subprocess.run(
            [sys.executable, SCRIPT, "--manifest", path, *extra],
            cwd=self.directory, capture_output=True, text=True, timeout=15,
        )
        self.assertEqual((status, f"session-usage: {DIAGNOSTICS[status]}\n"),
                         (result.returncode, result.stderr))
        if status != 3:
            self.assertEqual("", result.stdout)
        return result.stdout

    def report(self, *sessions):
        report = json.loads(self.run_cli({"version": 1, "sessions": sessions}))
        self.assertEqual({"version", "complete", "sessions", "notice"}, report.keys())
        self.assertEqual(1, report["version"])
        self.assertIs(False, report["complete"])
        self.assertEqual("Model steps and user requests are separate measurements.", report["notice"])
        self.assertEqual([entry["session_id"] for entry in sessions],
                         [entry["session_id"] for entry in report["sessions"]])
        for expected, session in zip(sessions, report["sessions"]):
            self.assertEqual(
                {"session_id", "role", "adapter", "source_version", "complete", "reasons",
                 "agents", "main", "subagents", "combined", "coverage"}, session.keys(),
            )
            for key in ("role", "adapter", "source_version"):
                self.assertEqual(expected[key], session[key])
            self.assertEqual("observed_window", session["coverage"])
            self.assert_incomplete(session)
            aliases = [agent["agent_id"] for agent in session["agents"]]
            self.assertEqual(sorted(set(aliases)), aliases)
            self.assertEqual(set(expected["inventory"]["agent_ids"]), set(aliases))
            aggregates = [session[key] for key in ("main", "subagents", "combined")]
            for agent in session["agents"]:
                self.assertEqual({"agent_id", "parent_agent_id", "models", "complete",
                                  "reasons", "metrics"}, agent.keys())
                self.assert_incomplete(agent)
                self.assertEqual(sorted(set(agent["models"])), agent["models"])
                aggregates.append(agent["metrics"])
            for metrics in aggregates:
                self.assertEqual(set(METRICS), metrics.keys())
                self.assertIsNone(metrics["user_requests"])
                for value in metrics.values():
                    self.assertTrue(value is None or (type(value) is int and value >= 0), metrics)
        return report["sessions"]

    def assert_incomplete(self, record):
        self.assertIs(False, record["complete"])
        self.assertIn("source_incomplete", record["reasons"])
        self.assertIn("missing_user_requests", record["reasons"])
        self.assertEqual(sorted(set(record["reasons"])), record["reasons"])
        self.assertLessEqual(set(record["reasons"]), REASONS)

    def reject(self, session, status=4):
        self.run_cli({"version": 1, "sessions": [session]}, status=status)

    def load_collector(self):
        spec = importlib.util.spec_from_file_location("session_usage_for_tests", SCRIPT)
        collector = importlib.util.module_from_spec(spec)
        with mock.patch.dict(sys.modules, {spec.name: collector}):
            spec.loader.exec_module(collector)
        return collector

    def assert_mocked_export_bounds(self):
        collector = self.load_collector()
        self.assertEqual(100_000, collector.MAX_RECORDS)
        self.assertEqual(104_857_600, collector.MAX_EXPORT_BYTES)
        manifest = self.directory / "manifest.json"
        # Keep the fixture below the byte bound with valid JSON whitespace.
        base_session = self.session(claude(*[claude_step(i, 10, 4) for i in range(3)]))
        export = base_session["exports"][0]
        path = Path(export["path"])
        byte_limit = 2 * path.stat().st_size
        for records, extra_bytes, status in ((2, 0, 3), (3, 0, 3), (4, 0, 4),
                                              (3, -1, 3), (3, 1, 4)):
            with self.subTest(records=records, bytes_from_bound=extra_bytes):
                path.write_text(json.dumps(claude(*[claude_step(i, 10, 4) for i in range(records)])),
                                encoding="utf-8")
                contents = path.read_bytes().ljust(byte_limit + extra_bytes)
                path.write_bytes(contents)
                export["sha256"] = hashlib.sha256(contents).hexdigest()
                manifest.write_text(json.dumps({"version": 1, "sessions": [base_session]}),
                                    encoding="utf-8")
                stdout, stderr = io.StringIO(), io.StringIO()
                with (mock.patch.object(collector, "MAX_RECORDS", 3),
                      mock.patch.object(collector, "MAX_EXPORT_BYTES", byte_limit),
                      redirect_stdout(stdout), redirect_stderr(stderr)):
                    returncode = collector.main(["--manifest", str(manifest)])
                self.assertEqual((status, f"session-usage: {DIAGNOSTICS[status]}\n"),
                                 (returncode, stderr.getvalue()))
                if status == 3:
                    report = json.loads(stdout.getvalue())["sessions"][0]
                    self.assertEqual(records, report["main"]["model_steps"])
                else:
                    self.assertEqual("", stdout.getvalue())

    def test_manifest_and_bounds(self):
        sessions = [
            self.session(session_id=f"session-{index}", filename=f"source-{index}.json")
            for index in range(5)
        ]
        for count in (0, 1, 4, 5):
            with self.subTest(sessions=count):
                self.run_cli({"version": 1, "sessions": sessions[:count]},
                             status=3 if count in (1, 4) else 2)
        for count in (0, 1, 8, 9):
            with self.subTest(agents=count):
                session = self.session(root="agent-0", agents=[f"agent-{i}" for i in range(count)])
                self.reject(session, 3 if count in (1, 8) else 2)
        for count in (0, 1, 2):
            with self.subTest(exports=count):
                session = self.session()
                extra = self.session(filename="extra.json")
                session["exports"] = (session["exports"] + extra["exports"])[:count]
                self.reject(session, 3 if count == 1 else 2)

        valid = self.session()
        export = valid["exports"][0]
        for label, session in (
            ("unknown key", {**valid, "extra": None}),
            ("bad alias", {**valid, "session_id": "synthetic/session"}),
            ("bad role", {**valid, "role": "reader"}),
            ("missing root", {**valid, "inventory": {**valid["inventory"], "agent_ids": ["child"]}}),
            ("duplicate agents", {**valid, "inventory": {
                **valid["inventory"], "agent_ids": ["synthetic-root"] * 2,
            }}),
            ("wrong hash", {**valid, "exports": [{**export, "sha256": "0" * 64}]}),
            ("relative path", {**valid, "exports": [{**export, "path": Path(export["path"]).name}]}),
            ("repo path", {**valid, "exports": [{
                "path": str(REPO / "AGENTS.md"),
                "sha256": hashlib.sha256((REPO / "AGENTS.md").read_bytes()).hexdigest(),
            }]}),
        ):
            with self.subTest(label=label):
                self.reject(session, 2)

        self.run_cli({"version": 1, "sessions": [valid], "extra": None}, status=2)
        self.run_cli({"version": 1, "sessions": [valid]}, "--unknown", status=2)
        self.run_cli({"version": 1, "sessions": [valid, {**sessions[1], "session_id": valid["session_id"]}]},
                     status=2)
        link = self.directory / "same-source.json"
        link.symlink_to(export["path"])
        self.run_cli({"version": 1, "sessions": [
            valid, {**sessions[1], "exports": [{**export, "path": str(link)}]},
        ]}, status=2)

        malformed = Path(export["path"])
        malformed.write_bytes(b"invalid JSON")
        session = {**valid, "exports": [{**export, "sha256": hashlib.sha256(malformed.read_bytes()).hexdigest()}]}
        for adapter in ("unknown", "codex-cloud", "antigravity-cloud"):
            with self.subTest(adapter=adapter):
                self.reject({**session, "adapter": adapter}, 2)
        self.reject({**session, "source_version": "unknown-version"})
        self.reject({**session, "source_version": ""}, 2)
        self.reject({**session, "source_version": 1}, 2)
        codex_session = self.session(codex(), adapter="codex-local", root="thread-001", filename="codex-build.json")
        self.reject({**codex_session, "source_version": "0.171.0-alpha.13+build.1"})
        self.reject(session)
        self.assert_mocked_export_bounds()

    def test_decode_resource_failure(self):
        collector = self.load_collector()
        manifest = self.directory / "manifest.json"
        manifest.write_text(json.dumps({"version": 1, "sessions": [self.session()]}), encoding="utf-8")
        stdout, stderr = io.StringIO(), io.StringIO()

        def decode_export_only_fails(data):
            if hashlib.sha256(data).hexdigest() == manifest_hash:
                return json.loads(data)
            raise MemoryError

        manifest_hash = hashlib.sha256(manifest.read_bytes()).hexdigest()
        with (mock.patch.object(collector, "decode", side_effect=decode_export_only_fails),
              redirect_stdout(stdout), redirect_stderr(stderr)):
            status = collector.main(["--manifest", str(manifest)])
        self.assertEqual((4, "", "session-usage: source error\n"),
                         (status, stdout.getvalue(), stderr.getvalue()))

    def test_stdout_write_failure(self):
        manifest = self.directory / "manifest.json"
        manifest.write_text(json.dumps({"version": 1, "sessions": [self.session()]}), encoding="utf-8")
        read_fd, write_fd = os.pipe()
        os.close(read_fd)
        with os.fdopen(write_fd, "wb") as output:
            result = subprocess.run(
                [sys.executable, SCRIPT, "--manifest", manifest], cwd=self.directory,
                stdout=output, stderr=subprocess.PIPE, text=True, timeout=15,
            )
        self.assertEqual((4, "session-usage: source error\n"), (result.returncode, result.stderr))

    def test_response_identity(self):
        first = claude_step(0, 20, 8)
        chunks = [{**first, "sequence": i, "chunk": i} for i in range(3)]
        tools = [{"kind": "tool", "turn_id": "turn-001", "index": i} for i in range(2)]
        final = claude_step(1, 10, 3)
        records = chunks + tools + [final]
        retry = claude_step(2, 10, 3)
        failure = {**claude_step(3, 0, 0), "response_observed": False, "stream_observed": False}
        for sample, expected, expected_output in (
            (records, 2, 11), (records * 2, 2, 11), (records + [retry], 3, 14),
            (records + [retry, failure], 3, 14),
        ):
            with self.subTest(expected=expected, records=len(sample)):
                (report,) = self.report(self.session(claude(*sample)))
                self.assertEqual(expected, report["main"]["model_steps"])
                self.assertEqual(expected_output, report["main"]["output_tokens"])

        interrupted = claude_step(0, 10, 3)
        interrupted["kind"] = "step_interrupted"
        del interrupted["response_observed"]
        del interrupted["usage"]
        (report,) = self.report(self.session(claude(interrupted)))
        self.assertEqual(1, report["main"]["model_steps"])
        self.assertIsNone(report["main"]["output_tokens"])

        root = "thread-001"
        completed = codex_response(root, "response-start", 10, 4)
        partial, _ = codex_response(root, "response-partial", 10, 2)
        partial["status"] = "failed"
        partial["token_usage"] = None
        failed_before_response = {**partial, "response_id": None}
        source = codex(completed)
        source["PostModelRequest"].extend((partial, deepcopy(partial), failed_before_response))
        (report,) = self.report(self.session(source, adapter="codex-local", root=root))
        self.assertEqual(2, report["main"]["model_steps"])
        self.assertIsNone(report["main"]["output_tokens"])
        self.assertIn("source_incomplete", report["reasons"])

        source = codex(completed)
        source["PostModelRequest"].append(failed_before_response)
        (report,) = self.report(self.session(source, adapter="codex-local", root=root))
        self.assertEqual(1, report["main"]["model_steps"])
        self.assertEqual(10, report["main"]["input_tokens"])
        self.assertEqual(4, report["main"]["output_tokens"])

        for status in ("completed", "failed"):
            with self.subTest(unidentified_generation=status):
                source = codex(completed)
                source["PostModelRequest"].append({
                    **failed_before_response, "status": status,
                    "token_usage": {"input_tokens": 10, "output_tokens": 2},
                })
                (report,) = self.report(self.session(source, adapter="codex-local", root=root))
                self.assertEqual(dict.fromkeys(METRICS), report["main"])
                self.assertIn("missing_model_steps", report["reasons"])
                self.assertIn("missing_tokens", report["reasons"])

    def test_human_origin(self):
        records = [
            {"kind": "prompt", "origin": "sdk", "accepted": True},
            {"kind": "prompt", "role": "user", "accepted": True},
            {"kind": "spawn", "agent_id": "child", "parent_agent_id": None, "resumed": False},
            claude_step(0, 10, 3),
            claude_step(0, 4, 2, agent="child"),
        ]
        (report,) = self.report(self.session(claude(*records), agents=["synthetic-root", "child"]))
        self.assertIsNone(report["main"]["user_requests"])
        self.assertIsNone(report["subagents"]["user_requests"])
        self.assertIsNone(report["combined"]["user_requests"])
        for agent in report["agents"]:
            self.assertIn("missing_user_requests", agent["reasons"])
            self.assertIsNone(agent["metrics"]["user_requests"])

    def test_usage_accounting(self):
        model, log = cloud_pair("span-001", "request-001", "span-log", 10, 20, 5, 8)
        for reported_input, expected_input in ((35, 35), (36, None)):
            with self.subTest(cloud_input=reported_input):
                model["metrics"]["prompt_tokens"] = reported_input
                (report,) = self.report(self.session({"data": [model, log]}, adapter="claude-cloud"))
                self.assertEqual(expected_input, report["main"]["input_tokens"])
                if expected_input is None:
                    self.assertIn("missing_tokens", report["reasons"])
                else:
                    self.assertEqual(20, report["main"]["cached_input_tokens"])
                    self.assertEqual(5, report["main"]["cache_write_input_tokens"])
                    self.assertEqual(8, report["main"]["output_tokens"])

        pair = codex_response("thread-001", "response-001", 12, 8, reasoning_output_tokens=3)
        source = codex(pair, deepcopy(pair))
        (report,) = self.report(self.session(source, adapter="codex-local", root="thread-001"))
        self.assertEqual(1, report["main"]["model_steps"])
        self.assertEqual(8, report["main"]["output_tokens"])
        self.assertEqual(3, report["main"]["reasoning_output_tokens"])
        for member in ("hook", "rollout"):
            with self.subTest(missing_usage=member):
                no_usage = codex(deepcopy(pair))
                if member == "hook":
                    del no_usage["PostModelRequest"][0]["token_usage"]
                else:
                    del no_usage["rollout"][0]["payload"]["usage"]
                (report,) = self.report(self.session(no_usage, adapter="codex-local", root="thread-001"))
                self.assertEqual(1, report["main"]["model_steps"])
                self.assertIsNone(report["main"]["input_tokens"])
                self.assertIsNone(report["main"]["output_tokens"])
                self.assertIn("missing_tokens", report["reasons"])
        source = codex(pair)
        source["rollout"][0]["payload"]["usage"]["output_tokens"] = 9
        self.reject(self.session(source, adapter="codex-local", root="thread-001"))

        source = codex(deepcopy(pair))
        conflicting_hook = deepcopy(source["PostModelRequest"][0])
        conflicting_hook["token_usage"]["output_tokens"] = 9
        source["PostModelRequest"].append(conflicting_hook)
        del source["rollout"][0]["payload"]["usage"]["output_tokens"]
        self.reject(self.session(source, adapter="codex-local", root="thread-001"))

    def test_usage_boundaries(self):
        for field in ("input_tokens", "output_tokens", "cached_input_tokens", "cache_write_input_tokens"):
            for value in (-1, 0, 1, False, 1.0, "1"):
                with self.subTest(field=field, value=value):
                    step = claude_step(0, 10, 4, cached_input_tokens=0, cache_write_input_tokens=0)
                    step["usage"][field] = value
                    session = self.session(claude(step))
                    if type(value) is int and value >= 0:
                        (report,) = self.report(session)
                        self.assertEqual(value, report["main"][field])
                    else:
                        self.reject(session)
        for value in (-1, 0, 1, True, 1.0, "1"):
            with self.subTest(reasoning_output_tokens=value):
                root = "thread-001"
                source = codex(codex_response(root, "response-001", 10, 4,
                                              reasoning_output_tokens=value))
                session = self.session(source, adapter="codex-local", root=root)
                if type(value) is int and value >= 0:
                    (report,) = self.report(session)
                    self.assertEqual(value, report["main"]["reasoning_output_tokens"])
                else:
                    self.reject(session)
        (report,) = self.report(self.session(claude(claude_step(0, 20, 8, reasoning_output_tokens=3))))
        self.assertIsNone(report["main"]["reasoning_output_tokens"])

        step = claude_step(0, 20, 8)
        del step["usage"]["output_tokens"]
        (report,) = self.report(self.session(claude(step)))
        self.assertIsNone(report["main"]["output_tokens"])
        self.assertIsNone(report["main"]["cached_input_tokens"])
        self.assertIn("missing_tokens", report["reasons"])

    def test_main_descendants_and_combined(self):
        records = [
            *[claude_step(index, 25, 5) for index in range(4)],
            {"kind": "spawn", "agent_id": "child", "parent_agent_id": None, "resumed": False},
            claude_step(0, 10, 3, agent="child"),
            claude_step(1, 15, 3, agent="child"),
            claude_step(2, 15, 4, agent="child"),
            {"kind": "spawn", "agent_id": "grandchild", "parent_agent_id": "child", "resumed": False},
            claude_step(0, 10, 2, agent="grandchild"),
            {"kind": "total", "input_tokens": 150, "output_tokens": 32},
        ]
        (report,) = self.report(self.session(claude(*records), agents=["synthetic-root", "grandchild", "child"]))
        for scope, expected in (("main", (4, None, 100, 20)), ("subagents", (4, None, 50, 12)),
                                ("combined", (8, None, 150, 32))):
            self.assertEqual(expected, tuple(report[scope][key] for key in METRICS[:4]))
        self.assertEqual(
            {"child": "synthetic-root", "grandchild": "child", "synthetic-root": None},
            {agent["agent_id"]: agent["parent_agent_id"] for agent in report["agents"]},
        )

    def test_missing_child_and_inherited_history(self):
        spawn = {"kind": "spawn", "agent_id": "child", "parent_agent_id": None, "resumed": False}
        agents = ["synthetic-root", "child"]
        (report,) = self.report(self.session(claude(claude_step(0, 20, 8), spawn), agents=agents))
        missing = report["agents"][0]
        self.assertEqual("child", missing["agent_id"])
        self.assertEqual("synthetic-root", missing["parent_agent_id"])
        self.assertEqual([], missing["models"])
        self.assertIn("missing_agent", missing["reasons"])
        self.assertEqual(dict.fromkeys(METRICS), missing["metrics"])
        self.assertEqual(dict.fromkeys(METRICS), report["combined"])

        missing_root, other = "conversation-001", "conversation-002"
        source = {
            "conversations": [{"conversation_id": other, "transcript": [antigravity_step(1, 20, 8, 5)]}],
            "step_updates": [],
        }
        def antigravity_report():
            (result,) = self.report(self.session(source, adapter="antigravity-local", root=missing_root,
                                                 agents=[missing_root, other]))
            return result

        report = antigravity_report()
        self.assertIn("missing_agent", report["agents"][0]["reasons"])
        self.assertEqual(dict.fromkeys(METRICS), report["main"])
        source["conversations"].append({"conversation_id": missing_root, "transcript": []})
        report = antigravity_report()
        self.assertNotIn("missing_agent", report["agents"][0]["reasons"])
        self.assertEqual(dict.fromkeys(METRICS), report["main"])

        root, child = "thread-001", "thread-002"
        prefix = [codex_response(root, f"response-{i}", 10, 2) for i in range(4)]
        tail = [codex_response(child, f"child-response-{i}", 5, 1) for i in range(2)]
        source = codex(*prefix, *deepcopy(prefix), *tail, edges=[(root, child)])
        (report,) = self.report(self.session(source, adapter="codex-local", root=root, agents=[root, child]))
        self.assertEqual(4, report["main"]["model_steps"])
        self.assertEqual(2, report["subagents"]["model_steps"])
        self.assertEqual(6, report["combined"]["model_steps"])

        copied_hook, copied_rollout = deepcopy(prefix[0])
        copied_hook["thread_id"] = child
        copied_rollout["payload"]["thread_id"] = child
        source["PostModelRequest"].append(copied_hook)
        source["rollout"].append(copied_rollout)
        (report,) = self.report(self.session(source, adapter="codex-local", root=root, agents=[root, child]))
        self.assertEqual(2, report["subagents"]["model_steps"])
        self.assertEqual(6, report["combined"]["model_steps"])
        self.assertEqual(50, report["combined"]["input_tokens"])

        copied_hook["token_usage"]["output_tokens"] += 1
        copied_rollout["payload"]["usage"]["output_tokens"] += 1
        (report,) = self.report(self.session(source, adapter="codex-local", root=root, agents=[root, child]))
        self.assertIn("overlapping_history", report["agents"][1]["reasons"])
        self.assertIsNone(report["subagents"]["model_steps"])
        self.assertIsNone(report["combined"]["output_tokens"])
        copied_hook["token_usage"]["output_tokens"] -= 1
        copied_rollout["payload"]["usage"]["output_tokens"] -= 1

        replay = deepcopy(prefix[1][1])
        replay["payload"]["thread_id"] = child
        source["rollout"].append(replay)
        (report,) = self.report(self.session(source, adapter="codex-local", root=root, agents=[root, child]))
        self.assertEqual(4, report["main"]["model_steps"])
        self.assertIn("overlapping_history", report["agents"][1]["reasons"])
        self.assertIn("overlapping_history", report["reasons"])
        self.assertIsNone(report["subagents"]["model_steps"])
        self.assertIsNone(report["combined"]["model_steps"])

        source = claude(
            {**spawn, "parent_agent_id": "grandchild"},
            {"kind": "spawn", "agent_id": "grandchild", "parent_agent_id": "child", "resumed": False},
        )
        self.reject(self.session(source, agents=[*agents, "grandchild"]))

    def test_resume_compaction_and_zero_work(self):
        empty = claude()
        empty["capture_complete"] = True
        (report,) = self.report(self.session(empty))
        self.assertEqual(dict.fromkeys(METRICS), report["combined"])
        self.assertEqual(dict.fromkeys(METRICS), report["subagents"])

        prefix = claude_step(0, 20, 8)
        tail = claude_step(1, 10, 2)
        restart = {"kind": "start", "interactive": False, "surface": None}
        (report,) = self.report(self.session(claude(prefix, restart, deepcopy(prefix), tail)))
        self.assertEqual(2, report["main"]["model_steps"])
        (report,) = self.report(self.session(claude(restart, tail)))
        self.assertEqual(1, report["main"]["model_steps"])
        self.assertIn("source_incomplete", report["reasons"])

        conversation = {"conversation_id": "conversation-001", "transcript": [antigravity_step(1, 20, 8, 5)]}
        replay = deepcopy(conversation)
        source = {"conversations": [conversation, replay], "step_updates": []}
        (report,) = self.report(self.session(source, adapter="antigravity-local", root="conversation-001"))
        self.assertEqual(1, report["main"]["model_steps"])
        self.assertEqual(8, report["main"]["output_tokens"])
        replay["transcript"][0]["output_tokens"] = 9
        self.reject(self.session(source, adapter="antigravity-local", root="conversation-001"))

    def test_no_costs_or_content(self):
        step = {
            **claude_step(0, 20, 8), "prompt": "PRIVATE_PROMPT", "path": "/synthetic/source",
            "cost": 12345, "credits": 12345,
        }
        session = self.session(claude(step))
        (report,) = self.report(session)
        raw = json.dumps(report)
        for value in ("PRIVATE_PROMPT", "/synthetic/source", session["exports"][0]["path"],
                      "cost", "credits", "12345"):
            self.assertNotIn(value, raw)

    def test_observed_native_fixtures_are_incomplete(self):
        local, cloud, codex_native, anti = self.native_examples()
        reports = self.report(local, cloud, codex_native, anti)
        self.assertEqual(5896, self.single_local_response()["main"]["input_tokens"])
        self.assertEqual(4, reports[0]["main"]["model_steps"])
        self.assertEqual("synthetic-root", reports[1]["agents"][0]["parent_agent_id"])
        self.assertIsNone(reports[1]["main"]["model_steps"])
        self.assertIn("missing_model_steps", reports[1]["reasons"])
        self.assertEqual(24495, self.single_codex_response()["main"]["input_tokens"])
        self.assertEqual(5, reports[2]["main"]["model_steps"])
        self.assertIsNone(reports[3]["main"]["input_tokens"])

    def single_local_response(self):
        source = claude(claude_step(0, 5896, 573, cached_input_tokens=649,
                                    cache_write_input_tokens=5245))
        (report,) = self.report(self.session(source))
        self.assertEqual(1, report["main"]["model_steps"])
        return report

    def single_codex_response(self):
        source = codex(codex_response("thread-001", "response-001", 24495, 7))
        (report,) = self.report(self.session(source, adapter="codex-local", root="thread-001"))
        self.assertEqual(1, report["main"]["model_steps"])
        self.assertEqual(7, report["main"]["output_tokens"])
        return report

    def test_cloud_log_identity_does_not_overwrite_tool_parent(self):
        first = cloud_pair("span-001", "request-001", "span-002", 2, 0, 65221, 141,
                           parent="span-002", source="agent.builtin.general-purpose", agent="agent-001")
        second = cloud_pair("span-010", "request-006", "span-002", 2, 65221, 28185, 1015,
                            parent="span-002", source="agent.builtin.general-purpose", agent="agent-001")
        source = {"data": [*first, *second, *cloud_child_path(), deepcopy(first[1])]}
        (report,) = self.report(self.session(source, adapter="claude-cloud",
                                             agents=["synthetic-root", "agent-001"]))
        child = report["agents"][0]
        self.assertEqual("synthetic-root", child["parent_agent_id"])
        self.assertEqual((158631, 1156), (child["metrics"]["input_tokens"], child["metrics"]["output_tokens"]))
        self.assertEqual(65221, child["metrics"]["cached_input_tokens"])

        conflicting_model = deepcopy(first[0])
        conflicting_model["span_attributes"]["type"] = "task"
        source["data"].append(conflicting_model)
        self.reject(self.session(source, adapter="claude-cloud", agents=["synthetic-root", "agent-001"]))

    def native_examples(self):
        # Use the plan's literal schema and aggregate expectations with synthetic metadata.
        local_source = claude(
            {"kind": "prompt", "origin": "sdk", "accepted": True},
            claude_step(0, 5896, 573, cached_input_tokens=649, cache_write_input_tokens=5245),
            claude_step(1, 11000, 190, cached_input_tokens=5000, cache_write_input_tokens=5999),
            claude_step(2, 11000, 180, cached_input_tokens=10000, cache_write_input_tokens=999),
            claude_step(3, 12669, 35, cached_input_tokens=11300, cache_write_input_tokens=1365),
            {"kind": "spawn", "agent_id": "agent-001", "parent_agent_id": None, "resumed": False},
            claude_step(0, 2000, 70, agent="agent-001"),
            claude_step(1, 2139, 68, agent="agent-001"),
            session_id="synthetic-claude-local",
        )
        cloud_rows = cloud_child_path()
        for index, amounts in enumerate(((2, 0, 65221, 141), (2, 65221, 28185, 1015))):
            cloud_rows.extend(cloud_pair(
                f"span-child-{index}", f"request-child-{index}", "span-002", *amounts,
                parent="span-002", source="agent.builtin.general-purpose", agent="agent-001",
            ))
        root_amounts = [(10, 100000, 5, 600)] * 6 + [(10, 156555, 10, 1045)]
        for index, amounts in enumerate(root_amounts):
            # The final root pair has no resolved structural parent.
            parent = "span-main" if index < 6 else None
            cloud_rows.extend(cloud_pair(
                f"span-model-{index}", f"request-root-{index}", f"span-log-{index}",
                *amounts, parent=parent,
            ))
        cloud_rows.extend(cloud_pair("span-classifier", "request-classifier", "span-log-classifier",
                                     990, 7010, 0, 527, parent="span-main", source="agent_classifier"))

        root, child = "thread-001", "thread-002"
        codex_source = codex(
            codex_response(root, "response-001", 24495, 7),
            *[codex_response(root, f"root-{index}", 24000, 100) for index in range(3)],
            codex_response(root, "root-final", 27145, 101),
            codex_response(child, "child-0", 30000, 60),
            codex_response(child, "child-1", 33886, 71),
            edges=[(root, child)],
        )

        conversation, other = "conversation-001", "conversation-002"
        anti_source = {
            "conversations": [
                {"conversation_id": conversation, "transcript": [
                    antigravity_step(1, 10000, 40, 0), antigravity_step(4, 2370, 476, 16031),
                    antigravity_step(8, 2500, 278, 16000), antigravity_step(10, 2400, 300, 17453),
                ]},
                {"conversation_id": other, "transcript": [
                    antigravity_step(1, 11000, 180, 0), antigravity_step(3, 2200, 150, 9000),
                    antigravity_step(5, 2200, 37, 10095),
                ]},
            ],
            "step_updates": [{"event": "step_update", "step_update": {
                "conversation_id": conversation, "state": "DONE", "step_index": 4,
                "step_type": "agent_response", "usage": {
                    "input_tokens": 2370, "output_tokens": 476, "thinking_tokens": 298,
                    "cache_read_tokens": 16031, "total_tokens": 2846,
                },
            }}],
        }

        return (
            self.session(local_source, session_id="synthetic-claude-local", filename="local.json",
                         agents=["synthetic-root", "agent-001"]),
            self.session({"data": cloud_rows}, adapter="claude-cloud", session_id="synthetic-claude-cloud",
                         filename="cloud.json", agents=["synthetic-root", "agent-001"]),
            self.session(codex_source, adapter="codex-local", session_id="synthetic-codex", filename="codex.json",
                         root=root, agents=[root, child]),
            self.session(anti_source, adapter="antigravity-local", session_id="synthetic-antigravity",
                         filename="antigravity.json", root=conversation, agents=[conversation, other]),
        )

    def test_native_adapter_contracts(self):
        sessions = self.native_examples()
        reports = self.report(*sessions)
        expected = (
            ((4, 40565, 978), (2, 4139, 138)),
            ((None, 756665, 4645), (None, 158631, 1156)),
            ((5, 123640, 408), (2, 63886, 131)),
            ((4, None, 1094), (3, None, 367)),
        )
        for native, report, (main, child) in zip(sessions, reports, expected):
            with self.subTest(adapter=native["adapter"]):
                root = native["inventory"]["root_agent_id"]
                descendant = next(agent for agent in report["agents"] if agent["agent_id"] != root)
                keys = ("model_steps", "input_tokens", "output_tokens")
                self.assertEqual(main, tuple(report["main"][key] for key in keys))
                self.assertEqual(child, tuple(descendant["metrics"][key] for key in keys))
                self.reject({**native, "source_version": "unknown-version"})

        local, cloud, _, anti = reports
        self.assertEqual(26949, local["main"]["cached_input_tokens"])
        self.assertEqual(13608, local["main"]["cache_write_input_tokens"])
        self.assertIn("unverified_mapping", cloud["reasons"])
        self.assertEqual(49484, anti["main"]["cached_input_tokens"])
        self.assertEqual(19095, anti["agents"][1]["metrics"]["cached_input_tokens"])
        self.assertIsNone(anti["agents"][1]["parent_agent_id"])
        self.assertIn("missing_agent", anti["agents"][1]["reasons"])
        for group in ("subagents", "combined"):
            self.assertEqual(dict.fromkeys(METRICS), anti[group])

    def observed_session(self, source, *, adapter, **session_options):
        versions = {
            "claude-cloud": "braintrust-observed-v2",
            "antigravity-local": "1.5.25",
        }
        return {
            **self.session(source, adapter=adapter, **session_options),
            "source_version": versions[adapter],
        }

    def assert_usage(self, actual, *, steps, input_tokens, output_tokens, cache_reads, cache_writes):
        self.assertEqual({
            **dict.fromkeys(METRICS),
            "model_steps": steps,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "cached_input_tokens": cache_reads,
            "cache_write_input_tokens": cache_writes,
        }, actual)

    def test_qualified_observed_version_dispatch(self):
        legacy = self.native_examples()
        previous, *_ = self.report(*legacy)
        upgraded = {**legacy[0], "source_version": "2.1.337"}
        (report,) = self.report(upgraded)
        self.assertEqual({**previous, "source_version": "2.1.337"}, report)
        self.reject({**upgraded, "source_version": "2.1.338"})

        cloud = cloud_observed()
        conversation = "conversation-001"
        anti = antigravity_observed(conversation, [], [])
        for adapter, root, source in (
            ("claude-cloud", "synthetic-root", cloud),
            ("antigravity-local", conversation, anti),
        ):
            (report,) = self.report(self.observed_session(source, adapter=adapter, root=root))
            self.assertEqual(dict.fromkeys(METRICS), report["main"])
            for key in source:
                with self.subTest(adapter=adapter, missing=key):
                    missing_key = {name: value for name, value in source.items() if name != key}
                    self.reject(self.observed_session(missing_key, adapter=adapter, root=root))
            with self.subTest(adapter=adapter, extra="unexpected"):
                self.reject(self.observed_session({**source, "unexpected": None}, adapter=adapter, root=root))
        expected = self.report(self.observed_session(cloud, adapter="claude-cloud"))
        for producer in ("2.1.336", "2.1.339"):
            with self.subTest(producer=producer):
                source = {**cloud, "producer_version": producer}
                self.assertEqual(expected, self.report(self.observed_session(source, adapter="claude-cloud")))

    def test_antigravity_observed_cache_accounting(self):
        root = "conversation-001"
        first = antigravity_status(root, 2056, 14981, 163)
        second = antigravity_status(root, 2248, 14988, 21)
        steps = [antigravity_step(1, 2056, 163, 14981), antigravity_step(3, 2248, 21, 14988)]

        def session(statuses, transcript=None):
            source = antigravity_observed(root, steps if transcript is None else transcript, statuses)
            return self.observed_session(source, adapter="antigravity-local", root=root)

        (report,) = self.report(session([first, second]))
        self.assert_usage(report["main"], steps=2, input_tokens=34273, output_tokens=184,
                          cache_reads=29969, cache_writes=0)
        (replayed,) = self.report(session([first, second, deepcopy(first)]))
        self.assertEqual(report, replayed)
        (with_unknown,) = self.report(session([first, second, {**first, "cache_creation_input_tokens": None}]))
        self.assertEqual(report, with_unknown)

        for label, statuses in (
            ("missing", [first]),
            ("unmatched", [first, {**second, "input_tokens": 2249}]),
            ("partial triple", [first, {**second, "input_tokens": None}]),
            ("positive cache creation", [first, {**second, "cache_creation_input_tokens": 1}]),
            ("unknown cache creation", [first, {**second, "cache_creation_input_tokens": None}]),
        ):
            with self.subTest(status=label):
                (report,) = self.report(session(statuses))
                self.assert_usage(report["main"], steps=2, input_tokens=None, output_tokens=184,
                                  cache_reads=29969, cache_writes=None)

        (report,) = self.report(session([first, deepcopy(first)], [steps[0], {**steps[0], "step_index": 3}]))
        self.assert_usage(report["main"], steps=2, input_tokens=None, output_tokens=326,
                          cache_reads=29962, cache_writes=None)
        self.reject(session([first, second, {**first, "cache_creation_input_tokens": 1}]))
        self.reject(session([first, second, {**first, "conversation_id": "undeclared-conversation"}]))
        for value in (False, -1, 0.0, "0"):
            with self.subTest(malformed_count=value):
                self.reject(session([first, {**second, "cache_creation_input_tokens": value}]))

    def test_cloud_observed_response_identity_and_native_usage(self):
        first, first_log = cloud_observed_pair("span-first", "request-first", "log-first", 2, 90267, 577, 178)
        second, second_log = cloud_observed_pair("span-second", "request-second", "log-second", 4, 90135, 132, 268)
        second["metadata"]["agent_id"] = None
        classifier, _ = cloud_observed_pair("span-classifier", "request-classifier", "log-classifier",
                                            232, 7010, 0, 237, source="agent_classifier", agent="")

        def session(*rows):
            return self.observed_session(cloud_observed(*rows), adapter="claude-cloud")

        sdk_rows = (first, first_log, second, second_log)
        (report,) = self.report(session(*sdk_rows, classifier))
        self.assert_usage(report["main"], steps=3, input_tokens=188359, output_tokens=683,
                          cache_reads=187412, cache_writes=709)
        replay = {**classifier, "span_id": "span-classifier-replay"}
        (replayed,) = self.report(session(*sdk_rows, classifier, replay))
        self.assertEqual(report, replayed)

        disagreeing = deepcopy(classifier)
        disagreeing["metadata"]["output_tokens"] = 236
        missing_bucket = deepcopy(classifier)
        del missing_bucket["metrics"]["prompt_cache_creation_tokens"]
        disagreeing_log = deepcopy(first_log)
        disagreeing_log["metadata"]["output_tokens"] = 179
        for label, rows in (
            ("mismatched span buckets", (*sdk_rows, disagreeing)),
            ("missing span bucket", (*sdk_rows, missing_bucket)),
            ("mismatched log bucket", (first, disagreeing_log, second, second_log, classifier)),
        ):
            with self.subTest(usage=label):
                (report,) = self.report(session(*rows))
                self.assert_usage(report["main"], steps=3, input_tokens=None, output_tokens=None,
                                  cache_reads=None, cache_writes=None)

        request_mismatch = deepcopy(classifier)
        request_mismatch["metadata"]["request_id"] = "request-other"
        self.reject(session(*sdk_rows, request_mismatch))
        self.reject(session(*sdk_rows, classifier, {**disagreeing, "span_id": replay["span_id"]}))
        self.reject(session(*sdk_rows, classifier, disagreeing_log))
        malformed = deepcopy(classifier)
        malformed["metadata"]["input_tokens"] = True
        self.reject(session(*sdk_rows, malformed))
        for missing in ({}, {"request_id": None}):
            unmatched_log = deepcopy(first_log)
            del unmatched_log["metadata"]["request_id"]
            unmatched_log["metadata"].update(missing)
            with self.subTest(unmatched_log=missing):
                (unmatched,) = self.report(session(*sdk_rows, classifier, unmatched_log))
                self.assert_usage(unmatched["main"], steps=3, input_tokens=188359, output_tokens=683,
                                  cache_reads=187412, cache_writes=709)
                unmatched_log["metadata"]["output_tokens"] = True
                self.reject(session(*sdk_rows, classifier, unmatched_log))

        unmapped = deepcopy(classifier)
        unmapped["metadata"]["query_source_safe"] = "unrecognized"
        (report,) = self.report(session(unmapped))
        self.assertEqual(dict.fromkeys(METRICS), report["main"])
        self.assertIn("unverified_mapping", report["reasons"])

    def test_cloud_observed_owned_child_response(self):
        root, child = "synthetic-root", "agent-001"
        main, main_log = cloud_observed_pair("span-model-root", "request-root", "log-root", 5, 2, 3, 4)
        child_model, child_log = cloud_observed_pair(
            "span-model-child", "request-child", "span-002", 5, 2, 3, 4,
            parent="span-002", source="agent.builtin.general-purpose", agent=child,
        )

        def session(*rows):
            return self.observed_session(cloud_observed(*rows), adapter="claude-cloud",
                                         root=root, agents=[root, child])

        graph = cloud_child_path()
        (report,) = self.report(session(main, main_log, child_model, child_log, *graph))
        agent = next(entry for entry in report["agents"] if entry["agent_id"] == child)
        self.assertEqual(root, agent["parent_agent_id"])
        self.assertEqual(report["subagents"], agent["metrics"])
        for group in ("main", "subagents"):
            self.assert_usage(report[group], steps=1, input_tokens=10, output_tokens=4,
                              cache_reads=2, cache_writes=3)
        self.assert_usage(report["combined"], steps=2, input_tokens=20, output_tokens=8,
                          cache_reads=4, cache_writes=6)

        unlinked = {**child_model, "span_parents": []}
        (unresolved,) = self.report(session(main, main_log, unlinked, child_log, *graph))
        agent = next(entry for entry in unresolved["agents"] if entry["agent_id"] == child)
        self.assertIsNone(agent["parent_agent_id"])
        self.assertEqual(report["main"], unresolved["main"])
        self.assertEqual(dict.fromkeys(METRICS), unresolved["combined"])
        self.assertIn("unverified_mapping", unresolved["reasons"])

        conflicting = deepcopy(child_model)
        conflicting["metadata"]["request_id"] = "request-root"
        conflicting["metadata"]["gen_ai.response.id"] = "request-root"
        self.reject(session(main, main_log, conflicting, *graph))
        conflicting["metadata"]["success"] = False
        self.reject(session(main, main_log, conflicting, *graph))

    def test_cloud_unqualified_completion_and_delivery(self):
        main, log = cloud_observed_pair("span-model-root", "request-root", "log-root", 5, 2, 3, 4)

        def session(row):
            return self.observed_session(cloud_observed(main, log, row), adapter="claude-cloud")

        replay = {**main, "span_id": "span-root-replay"}
        for key in ("request_id", "gen_ai.response.id"):
            with self.subTest(missing_identity=key):
                delivery = deepcopy(replay)
                del delivery["metadata"][key]
                (report,) = self.report(session(delivery))
                self.assertEqual(dict.fromkeys(METRICS), report["main"])

        second, _ = cloud_observed_pair("span-model-second", "request-second", "log-second", 5, 2, 3, 4)
        for missing in ("success", "native_request_attempt_count", "native_request_event_ordinals"):
            with self.subTest(missing_completion=missing):
                row = deepcopy(second)
                del row["metadata"][missing]
                (report,) = self.report(session(row))
                self.assertEqual(dict.fromkeys(METRICS), report["main"])

        for evidence in (
            {"success": False},
            {"native_request_attempt_count": 2, "native_request_event_ordinals": [1, 2]},
            {"native_request_event_ordinals": [2]},
        ):
            with self.subTest(unqualified=evidence):
                row = {**second, "metadata": {**second["metadata"], **evidence}}
                (report,) = self.report(session(row))
                self.assertEqual(dict.fromkeys(METRICS), report["main"])

        for evidence in (
            {"success": "true"},
            {"native_request_attempt_count": 0},
            {"native_request_attempt_count": True},
            {"native_request_event_ordinals": 1},
            {"native_request_event_ordinals": [True]},
        ):
            with self.subTest(malformed=evidence):
                self.reject(session({**second, "metadata": {**second["metadata"], **evidence}}))

    def whole_entry(self, fixture):
        version, _, _ = WHOLE_VERSIONS[fixture.adapter]
        return {**self.session(fixture.source, adapter=fixture.adapter, session_id=fixture.adapter,
                               root=fixture.source["root_id"], agents=list(fixture.own_sessions),
                               filename=f"{fixture.adapter}.json"),
                "source_version": version}

    def whole_reports(self, *entries, status=0):
        if status:
            output = self.run_cli({"version": 1, "sessions": entries}, status=status)
        else:
            path = self.directory / "manifest.json"
            path.write_text(json.dumps({"version": 1, "sessions": entries}), encoding="utf-8")
            result = subprocess.run([sys.executable, SCRIPT, "--manifest", path], cwd=self.directory,
                                    capture_output=True, text=True, timeout=15)
            self.assertEqual((0, ""), (result.returncode, result.stderr))
            output = result.stdout
        if status == 4:
            return ()
        report = json.loads(output)
        self.assertEqual({"version", "complete", "sessions", "notice"}, report.keys())
        self.assertEqual(1, report["version"])
        self.assertEqual("Model steps and user requests are separate measurements.", report["notice"])
        self.assertIs(status == 0, report["complete"])
        self.assertEqual([entry["session_id"] for entry in entries],
                         [row["session_id"] for row in report["sessions"]])
        return report["sessions"]

    def assert_whole_incomplete(self, fixture, *reasons):
        (report,) = self.whole_reports(self.whole_entry(fixture), status=3)
        self.assertEqual(("observed_window", False, sorted(["source_incomplete", *reasons])),
                         (report["coverage"], report["complete"], report["reasons"]))
        return report

    def test_whole_session_four_native_sources(self):
        cases = (
            (whole_claude_local(), (3, 0, 20209, 233, 16387, 3312, None), (1, 0, 1929, 3, 0, 1927, None),
             (4, 0, 22138, 236, 16387, 5239, None)),
            (whole_claude_cloud(), (3, 0, 166332, 553, 153318, 12821, None), (2, 0, 130963, 67, 65006, 65953, None),
             (5, 0, 297295, 620, 218324, 78774, None)),
            (whole_codex(), (3, 0, 65997, 93, 49280, 0, 0), (1, 0, 21498, 5, 0, 0, 0),
             (4, 0, 87495, 98, 49280, 0, 0)),
            (whole_antigravity(), (5, 0, 102928, 3714, 74313, None, None),
             (3, 0, 35295, 427, 19212, None, None), (8, 0, 138223, 4141, 93525, None, None)),
        )
        entries = [self.whole_entry(case[0]) for case in cases]
        reports = self.whole_reports(*entries)
        for entry, report, (fixture, main, child, combined) in zip(entries, reports, cases):
            with self.subTest(adapter=fixture.adapter):
                self.assertEqual([report], self.whole_reports(entry))
                self.assertEqual(("whole_session", True, []),
                                 (report["coverage"], report["complete"], report["reasons"]))
                self.assertEqual(entry["source_version"], report["source_version"])
                agents = {agent["agent_id"]: agent for agent in report["agents"]}
                self.assertEqual({ROOT, CHILD}, agents.keys())
                self.assertEqual((True, []), (agents[ROOT]["complete"], agents[ROOT]["reasons"]))
                self.assertEqual((True, []), (agents[CHILD]["complete"], agents[CHILD]["reasons"]))
                self.assertIsNone(agents[ROOT]["parent_agent_id"])
                self.assertEqual(ROOT, agents[CHILD]["parent_agent_id"])
                self.assertEqual(sorted(fixture.system["model_allowlist"]), agents[ROOT]["models"])
                self.assertEqual([fixture.system["model_allowlist"][0]], agents[CHILD]["models"])
                for group, expected in (("main", main), ("subagents", child), ("combined", combined)):
                    self.assertEqual(dict(zip(METRICS, expected)), report[group])
                self.assertEqual(report["main"], agents[ROOT]["metrics"])
                self.assertEqual(report["subagents"], agents[CHILD]["metrics"])
        legacy = self.native_examples()
        legacy_reports = self.report(*legacy)
        for entry, report in zip(legacy, legacy_reports):
            with self.subTest(legacy=entry["adapter"]):
                self.assertEqual([report], self.whole_reports(entry, status=3))
        self.assertEqual([reports[1], legacy_reports[0]], self.whole_reports(entries[1], legacy[0], status=3))

    def test_whole_session_producer_version_is_provenance(self):
        for build in (whole_claude_local, whole_claude_cloud, whole_codex, whole_antigravity):
            fixture = build()
            expected = self.whole_reports(self.whole_entry(fixture))
            (report,) = expected
            self.assertEqual("whole_session", report["coverage"])
            self.assertIs(True, report["complete"])
            for producer in ("v", "2.1.339", "v" * 128):
                with self.subTest(adapter=fixture.adapter, producer=producer):
                    fixture.source["producer_version"] = producer
                    self.assertEqual(expected, self.whole_reports(self.whole_entry(fixture)))

        cloud = self.whole_entry(whole_claude_cloud())
        self.reject({**cloud, "source_version": "braintrust-whole-v9"})

    def test_version_bearing_envelopes_reject_malformed_provenance(self):
        cloud = cloud_observed()
        for provenance in ({}, {"producer_version": None}, {"producer_version": 7},
                           {"producer_version": ""}, {"producer_version": "v" * 129}):
            with self.subTest(provenance=provenance):
                fixture = whole_claude_cloud()
                del fixture.source["producer_version"]
                fixture.source.update(provenance)
                self.reject(self.whole_entry(fixture))
                source = {"data": cloud["data"], **provenance}
                self.reject(self.observed_session(source, adapter="claude-cloud"))

    def test_whole_session_claude_local_model_and_coordinator_scope(self):
        (original,) = self.whole_reports(self.whole_entry(whole_claude_local()))
        model = "claude-opus-5-5"
        fixture = whole_claude_local(model=model, coordinator_event="session.append")
        (report,) = self.whole_reports(self.whole_entry(fixture))
        self.assertEqual(("whole_session", True, []),
                         (report["coverage"], report["complete"], report["reasons"]))
        for scope in ("main", "subagents", "combined"):
            self.assertEqual(original[scope], report[scope])
            self.assertEqual(0, report[scope]["user_requests"])
        self.assertEqual([[model], [model]], [agent["models"] for agent in report["agents"]])

        for owner, actor, scope in ((ROOT, "delegate", "main"), (CHILD, "unknown", "subagents")):
            with self.subTest(owner=owner, actor=actor):
                fixture = whole_claude_local(model=model, coordinator_owner=owner, coordinator_event="session.append")
                fixture.fields("ingress-delegation")["origin_label"] = actor
                incomplete = self.assert_whole_incomplete(fixture, "missing_user_requests")
                self.assertIsNone(incomplete[scope]["user_requests"])
                self.assertEqual({**report["combined"], "user_requests": None}, incomplete["combined"])

    def test_whole_session_cloud_clear_identity_and_final_drain(self):
        (clean,) = self.whole_reports(self.whole_entry(whole_claude_cloud()))
        fixture = whole_claude_cloud()
        fixture.move_receipts_before(("generation-request-5", "witness-request-5"), "stop")
        report = self.assert_whole_incomplete(fixture)
        self.assertEqual(clean["combined"]["input_tokens"], report["combined"]["input_tokens"])
        for moved, boundary in (
            (("ordinary-stop",), "child-start"),
            (("generation-request-5", "witness-request-5"), "ready"),
        ):
            with self.subTest(outside_idle_stop=moved):
                fixture = whole_claude_cloud()
                fixture.move_receipts_before(moved, boundary)
                incomplete = self.assert_whole_incomplete(fixture)
                self.assertEqual(clean["combined"], incomplete["combined"])

        fixture = whole_claude_cloud()
        for identity in ("start", "submit", "ordinary-stop", "ready", "stop", "successor", "flush"):
            fixture.fields(identity)["observed_unix_ns"] *= 10
        fixture.fields("child-start")["observed_unix_ns"] = 21
        fixture.fields("child-stop")["observed_unix_ns"] = 31
        self.assert_whole_incomplete(fixture)
        for value in (None, 0):
            with self.subTest(submit_timestamp=value):
                fixture = whole_claude_cloud()
                fixture.fields("submit")["observed_unix_ns"] = value
                incomplete = self.assert_whole_incomplete(fixture)
                self.assertEqual(clean["combined"], incomplete["combined"])
        fixture = whole_claude_cloud()
        fixture.fields("submit")["observed_unix_ns"] = "2"
        self.reject(self.whole_entry(fixture))

        for label, receipt, field, value in (
            ("misplaced drain", "flush", "observed_unix_ns", 5),
            ("capture restart", "successor", "boot_scope", "boot-other"),
            ("successor activity", "successor", "model_responses", 1),
            ("pending batches", "flush", "pending_batches", 1),
            ("forwarding delta", "flush", "delta", True),
        ):
            with self.subTest(closure=label):
                fixture = whole_claude_cloud()
                fixture.fields(receipt)[field] = value
                (incomplete,) = self.whole_reports(self.whole_entry(fixture), status=3)
                self.assertIn("source_incomplete", incomplete["reasons"])
                self.assertEqual("observed_window", incomplete["coverage"])
        fixture = whole_claude_cloud()
        fixture.system["cloud_close"]["new_session_id"] = OLD
        fixture.receipt_by_id("successor")["session_id"] = OLD
        fixture.fields("successor")["native_session_id"] = OLD
        self.assert_whole_incomplete(fixture)

        fixture = whole_claude_cloud()
        successors = ["successor-interaction", "generation-request-successor", "witness-request-successor"]
        fixture.structure("successor-interaction", "claude_code.interaction", ())
        fixture.generation(ROOT, "request-successor", (2, 3, 4, 5, None), "claude-opus-5-5", "sdk",
                           parents=("successor-interaction",))
        fixture.move_receipts_before(successors, "flush")
        for identity in successors:
            fixture.receipt_by_id(identity)["session_id"] = NEW
            fixture.fields(identity)["native_session_id"] = NEW
        incomplete = self.assert_whole_incomplete(fixture)
        self.assertEqual(clean["combined"], incomplete["combined"])

        fixture = whole_claude_cloud()
        fixture.receipts.remove(fixture.receipt_by_id("stop"))
        (incomplete,) = self.whole_reports(self.whole_entry(fixture), status=3)
        self.assertIn("source_incomplete", incomplete["reasons"])

        fixture = whole_claude_cloud()
        for marker, timestamp in (("stop", 6), ("successor", 7), ("flush", 8)):
            fixture.fields(marker)["observed_unix_ns"] = timestamp
        fixture.admission("late-submit", timestamp=5)
        fixture.move_receipts_before(("ingress-late-submit", "late-submit", "durable-late-submit"), "stop")
        report = self.assert_whole_incomplete(fixture)
        self.assertEqual(clean["combined"], report["combined"])

        fixture = whole_claude_cloud()
        fixture.receipts.remove(fixture.receipt_by_id("log-request-1"))
        incomplete = self.assert_whole_incomplete(fixture)
        self.assertEqual(clean["combined"], incomplete["combined"])
        for digest_kind in ("parent", "token"):
            with self.subTest(forged_digest=digest_kind):
                fixture = whole_claude_cloud()
                close = fixture.system["cloud_close"]
                for source in ("scoped", "stored"):
                    close[f"{source}_{digest_kind}_digest"] = metadata_digest("forged-equal-digest")
                incomplete = self.assert_whole_incomplete(fixture)
                self.assertEqual(clean["combined"], incomplete["combined"])

        fixture = whole_claude_cloud()
        fixture.fields("generation-request-1")["native_request_id"] = "request-incorrect"
        self.reject(self.whole_entry(fixture))
        fixture = whole_claude_cloud()
        fixture.generation(CHILD, "request-1", (2, 253, 67432, 11444, None), "claude-opus-5-5",
                           "agent.builtin.general-purpose", parents=("child-execution",))
        for suffix, pair in (("generation", "witness"), ("witness", "generation")):
            copies = [row for row in fixture.receipts if row["id"] == f"{suffix}-request-1"]
            copies[-1]["id"] += "-child"
            copies[-1]["details"]["related_ids"] = [f"{pair}-request-1-child"]
        fixture.generations[-1].update(native_receipt="generation-request-1-child",
                                       corroborating_receipt="witness-request-1-child")
        fixture.move_receipts_before(("generation-request-1-child", "witness-request-1-child"), "child-stop")
        self.reject(self.whole_entry(fixture))

    def test_cloud_after_drain_boundaries(self):
        (legacy,) = self.whole_reports(self.whole_entry(whole_claude_cloud()))
        self.assertEqual(("whole_session", True, []), (legacy["coverage"], legacy["complete"], legacy["reasons"]))
        self.assertEqual(dict(zip(METRICS, (5, 0, 297295, 620, 218324, 78774, None))), legacy["combined"])
        (result,) = self.whole_reports(self.whole_entry(whole_claude_cloud_after_drain()))
        self.assertEqual(("whole_session", True, []), (result["coverage"], result["complete"], result["reasons"]))
        self.assertEqual(dict(zip(METRICS, (2, 0, 46, 7, 10, 12, None))), result["combined"])

        for label in ("reversed times", "equal times", "reversed sequences", "equal sequences", "stored parent"):
            with self.subTest(closure=label):
                fixture = whole_claude_cloud_after_drain()
                if label == "reversed times":
                    fixture.fields("flush")["observed_unix_ns"] = 6
                    fixture.fields("successor")["observed_unix_ns"] = 5
                elif label == "equal times":
                    fixture.fields("successor")["observed_unix_ns"] = 5
                elif label == "reversed sequences":
                    fixture.move_receipts_before(("successor",), "flush")
                elif label == "equal sequences":
                    fixture.receipt_by_id("successor")["sequence"] = fixture.receipt_by_id("flush")["sequence"]
                else:
                    fixture.system["cloud_close"]["stored_parent_digest"] = metadata_digest("other stored parent")
                incomplete = self.assert_whole_incomplete(fixture)
                self.assertEqual(dict.fromkeys(METRICS), incomplete["combined"])

        for receipt in ("start", "flush", "successor"):
            for field in ("collector_live", "forwarder_live"):
                for value in (None, receipt != "start"):
                    with self.subTest(receipt=receipt, field=field, observed=value):
                        fixture = whole_claude_cloud_after_drain()
                        fixture.fields(receipt)[field] = value
                        incomplete = self.assert_whole_incomplete(fixture)
                        self.assertEqual(dict.fromkeys(METRICS), incomplete["combined"])

        fixture = whole_claude_cloud_after_drain()
        witness = fixture.receipt_by_id(fixture.generations[0]["corroborating_receipt"])
        witness["details"]["source_fields"]["token_counters"][0] = 12
        witness["details"]["usage"]["input_tokens"] = 19
        self.reject(self.whole_entry(fixture))

    def test_cloud_after_drain_verifies_readback_and_exact_attempt(self):
        for change in ("no transcript reopen", "no Stop alias", "no terminal ordinal", "attempt count",
                       "attempt ordinal", "extra API log", "extra corroboration", "unsupported source",
                       "transcript rebound"):
            with self.subTest(change=change):
                fixture = whole_claude_cloud_after_drain()
                generation = fixture.receipt_by_id(fixture.generations[0]["native_receipt"])
                fields = generation["details"]["source_fields"]
                transcript = fixture.artifacts[0]
                alias = transcript["artifact_alias"]
                reopen = f"readback-{alias}"
                if change == "no transcript reopen":
                    fixture.receipts.remove(fixture.receipt_by_id(reopen))
                elif change == "no Stop alias":
                    fixture.receipt_by_id("ordinary-stop")["details"]["related_ids"] = []
                elif change == "no terminal ordinal":
                    fixture.receipt_by_id("stop")["details"]["ordinals"] = None
                elif change == "attempt count":
                    generation["details"]["attempt"] = 2
                elif change == "attempt ordinal":
                    generation["details"]["ordinals"] = [2]
                elif change == "extra API log":
                    extra = deepcopy(fixture.receipt_by_id("log-first"))
                    extra["id"] = "duplicate-log"
                    fixture.receipts.append(extra)
                elif change == "extra corroboration":
                    extra = deepcopy(fixture.receipt_by_id(fixture.generations[0]["corroborating_receipt"]))
                    extra["id"] = "unsupported-corroboration"
                    extra["details"]["source_event"] = "unexpected_model"
                    fixture.receipts.append(extra)
                elif change == "unsupported source":
                    fields["source_class"] = "agent_classifier"
                    witness = fixture.generations[0]["corroborating_receipt"]
                    fixture.fields(witness)["source_class"] = fields["source_class"]
                    fixture.fields("log-first")["source_class"] = fields["source_class"]
                else:
                    digest = metadata_digest("different native transcript")
                    transcript.update(initial_sha256=digest, final_sha256=digest)
                    for identity in ("ordinary-stop", "stop", reopen):
                        fixture.fields(identity)["transcript_sha256"] = digest
                (report,) = self.whole_reports(self.whole_entry(fixture), status=3)
                self.assertIn("source_incomplete", report["reasons"])
                self.assertEqual(dict.fromkeys(METRICS), report["combined"])

    def test_cloud_after_drain_withholds_unreconciled_generations(self):
        for field, value, reason in (
            (None, None, "missing_model_steps"),
            ("native_receipt", None, "missing_model_steps"),
            ("corroborating_receipt", None, "missing_tokens"),
            ("status", "interrupted", None),
            ("status", "unknown", "unverified_mapping"),
        ):
            with self.subTest(field=field, value=value):
                fixture = whole_claude_cloud_after_drain()
                if field is None:
                    fixture.generations.pop(0)
                else:
                    fixture.generations[0][field] = value
                reasons = (reason,) if reason is not None else ()
                report = self.assert_whole_incomplete(fixture, *reasons)
                expected = {**dict.fromkeys(METRICS), "user_requests": 0}
                self.assertEqual(expected, report["main"])
                self.assertEqual(expected, report["combined"])

        fixture = whole_claude_cloud_after_drain()
        omitted = fixture.generations.pop(0)
        witness = fixture.receipt_by_id(omitted["corroborating_receipt"])
        witness["details"]["source_fields"]["token_counters"][0] = 12
        witness["details"]["usage"]["input_tokens"] = 19
        self.reject(self.whole_entry(fixture))

    def test_cloud_after_drain_scope_and_input_origin(self):
        fixture = whole_claude_cloud_after_drain()
        entry = self.whole_entry(fixture)
        self.reject({**entry, "adapter": "claude-local", "source_version": WHOLE_VERSIONS["claude-local"][0]})

        fixture.admissions[0]["provenance_id"] = None
        incomplete = self.assert_whole_incomplete(fixture, "missing_user_requests")
        self.assertEqual(dict(zip(METRICS, (2, None, 46, 7, 10, 12, None))), incomplete["combined"])

    def test_cloud_after_drain_raw_counter_bound(self):
        for uncached in (0, 1, 10**12 - 1, 10**12):
            with self.subTest(uncached=uncached):
                fixture = whole_claude_cloud_after_drain(first_input=uncached)
                (report,) = self.whole_reports(self.whole_entry(fixture))
                self.assertEqual(dict(zip(METRICS, (2, 0, uncached + 35, 7, 10, 12, None))), report["combined"])
        fixture = whole_claude_cloud_after_drain(first_input=10**12 + 1)
        report = self.assert_whole_incomplete(fixture)
        self.assertEqual(dict.fromkeys(METRICS), report["combined"])

    def test_whole_session_ingress_and_interruption(self):
        for fixture, count in ((whole_claude_local(human=True), 1), (whole_codex(human=True), 2)):
            with self.subTest(human=fixture.adapter):
                (report,) = self.whole_reports(self.whole_entry(fixture))
                self.assertEqual(count, report["combined"]["user_requests"])
                fixture.admissions[0]["provenance_id"] = None
                incomplete = self.assert_whole_incomplete(fixture, "missing_user_requests")
                self.assertIsNone(incomplete["combined"]["user_requests"])
                self.assertEqual(report["combined"]["model_steps"], incomplete["combined"]["model_steps"])

        for build in (whole_claude_local, whole_claude_cloud, whole_codex, whole_antigravity):
            fixture = build()
            with self.subTest(missing_admission_witness=fixture.adapter):
                fixture.receipts.remove(fixture.receipt_by_id("durable-submit"))
                report = self.assert_whole_incomplete(fixture, "missing_user_requests")
                self.assertIsNone(report["combined"]["user_requests"])
                self.assertEqual(len(fixture.generations), report["combined"]["model_steps"])

        fixture = whole_codex()
        (clean,) = self.whole_reports(self.whole_entry(fixture))
        native = fixture.receipt_by_id("generation-response-1")
        fixture.receipts.append(deepcopy(native))
        fixture.generations.append(deepcopy(fixture.generations[0]))
        self.assertEqual([clean], self.whole_reports(self.whole_entry(fixture)))
        fixture.receipts.pop()
        fixture.generations.pop()
        (failed,) = self.whole_reports(self.whole_entry(whole_codex(failed_attempt=True)))
        self.assertEqual(clean["combined"], failed["combined"])
        for failure in ("early pre", "missing request", "missing attempt", "missing count", "missing number",
                        "missing ordinals"):
            with self.subTest(failed_attempt=failure):
                fixture = whole_codex(failed_attempt=True)
                if failure == "early pre":
                    fixture.move_receipts_before(("pre-failed",), "turn-start")
                else:
                    for receipt_id in ("pre-failed", "failed"):
                        fields = fixture.fields(receipt_id)
                        details = fixture.receipt_by_id(receipt_id)["details"]
                        if failure == "missing request":
                            fields["native_request_id"] = None
                        elif failure == "missing attempt":
                            fields["native_attempt_id"] = None
                        elif failure == "missing count":
                            fields["native_attempt_count"] = None
                        elif failure == "missing number":
                            details["attempt"] = None
                        else:
                            fields["attempt_ordinals"] = []
                            details["ordinals"] = []
                report = self.assert_whole_incomplete(fixture)
                self.assertEqual(clean["combined"], report["combined"])
        fixture = whole_codex(failed_attempt=True)
        fixture.fields("pre-failed")["attempt_ordinals"] = [2]
        fixture.receipt_by_id("pre-failed")["details"].update(attempt=2, ordinals=[2])
        self.reject(self.whole_entry(fixture))
        fixture = whole_codex(failed_attempt=True)
        fixture.receipt_by_id("failed")["details"]["source_event"] = "unknown-failure"
        report = self.assert_whole_incomplete(fixture)
        self.assertEqual(clean["combined"], report["combined"])

        fixture = whole_claude_local()
        attempt = {**fixture.fields("generation-request-1"), "native_response_id": None,
                   "native_message_id": None, "terminal_status": "failed", "token_semantics": "unavailable",
                   "token_counters": [None] * 5}
        fixture.receipt("attempt_failed_before_response", "failed", "claude_code.api_request", attempt)
        fixture.move_receipts_before(("failed",), "generation-request-1")
        report = self.assert_whole_incomplete(fixture)
        self.assertEqual(4, report["combined"]["model_steps"])


        for response in (None, "response-interrupted"):
            with self.subTest(interrupted=response):
                fixture = whole_codex()
                key = response or "unidentified"
                fixture.generation(ROOT, key, (None, None, None, None, None),
                                   "gpt-6.2-sol", "sampling", status="interrupted")
                fixture.move_receipts_before((f"pre-{key}", f"generation-{key}", f"witness-{key}"), "root-task-complete")
                if response is None:
                    fixture.generations[-1]["response_id"] = None
                    for receipt in ("generation-unidentified", "witness-unidentified"):
                        fixture.fields(receipt)["native_response_id"] = None
                (report,) = self.whole_reports(self.whole_entry(fixture), status=3)
                self.assertIn("source_incomplete", report["reasons"])
                self.assertIn("missing_model_steps" if response is None else "missing_tokens", report["reasons"])
                self.assertEqual(None if response is None else 5, report["combined"]["model_steps"])
                self.assertEqual(98 if response is None else None, report["combined"]["output_tokens"])

    def test_whole_session_cloud_reconciles_request_logs_with_model_spans(self):
        (clean,) = self.whole_reports(self.whole_entry(whole_claude_cloud()))
        for outcome in ("completed", "interrupted"):
            with self.subTest(request_outcome=outcome):
                fixture = whole_claude_cloud()
                fixture.move_receipts_before(("log-request-4",), "ready")
                (late,) = self.whole_reports(self.whole_entry(fixture))
                self.assertEqual(clean["combined"], late["combined"])
                fixture.fields("log-request-4").update(
                    native_request_id="unmatched-request", native_response_id="unmatched-request",
                    native_message_id="unmatched-message", native_attempt_id="unmatched-attempt", terminal_status=outcome,
                )
                incomplete = self.assert_whole_incomplete(fixture)
                self.assertEqual(clean["combined"], incomplete["combined"])

    def test_whole_session_requires_exhaustive_durable_acceptances(self):
        variants = (
            (whole_codex, "durable-submit", "root-task-complete"),
            (whole_codex, "durable-submit", "stop"),
            (whole_claude_local, "durable-submit", "stop"),
            (lambda: whole_claude_local(human=True), "durable-notification", "stop"),
            (lambda: whole_claude_local(coordinator_event="session.append"), "durable-delegation", "child-stop"),
            (whole_claude_cloud, "durable-submit", "ready"),
            (whole_antigravity, "durable-submit", "resume-submit"),
        )
        for build, durable_id, before in variants:
            fixture = build()
            with self.subTest(adapter=fixture.adapter, durable=durable_id, before=before):
                (clean,) = self.whole_reports(self.whole_entry(fixture))
                original = fixture.receipt_by_id(durable_id)
                fields = {**fixture.fields(durable_id), "accepted_id": "unmatched-acceptance",
                          "digest": metadata_digest("unmatched-acceptance"), "ingress_id": None}
                fixture.receipt("ingress", "unmatched-durable", original["details"]["source_event"], fields,
                                original["owner_id"], session=original["session_id"])
                fixture.move_receipts_before(("unmatched-durable",), before)
                incomplete = self.assert_whole_incomplete(fixture, "missing_user_requests")
                self.assertEqual({**clean["combined"], "user_requests": None}, incomplete["combined"])

    def test_whole_session_binds_child_admission_to_its_native_lifetime(self):
        all_delegation = ("ingress-delegation", "delegation", "durable-delegation")
        cases = (
            (all_delegation, "generation-request-4"),
            (("delegation",), "child-start"),
            (("durable-delegation",), "child-start"),
            (("durable-delegation",), "generation-request-4"),
            (("ingress-delegation",), "generation-request-4"),
        )
        for admission in ("prompt.submit", "session.append"):
            (clean,) = self.whole_reports(self.whole_entry(whole_claude_local(coordinator_event=admission)))
            for shifted, before in cases:
                with self.subTest(admission=admission, shifted=shifted, before=before):
                    fixture = whole_claude_local(coordinator_event=admission)
                    fixture.move_receipts_before(shifted, before)
                    incomplete = self.assert_whole_incomplete(fixture, "missing_user_requests")
                    self.assertEqual({**clean["combined"], "user_requests": None}, incomplete["combined"])

    def test_whole_session_codex_requires_distinct_submit_acceptance_and_custody(self):
        (clean,) = self.whole_reports(self.whole_entry(whole_codex(human=True)))
        for invalid in ("missing submit hook", "durable receipt used for custody", "wrong durable event", "missing custody digest"):
            with self.subTest(invalid=invalid):
                fixture = whole_codex(human=True)
                if invalid == "missing submit hook":
                    fixture.receipt_by_id("submit")["details"]["source_event"] = "item_completed"
                    fixture.fields("submit")["source_event"] = "item_completed"
                elif invalid == "durable receipt used for custody":
                    fixture.admissions[0]["provenance_id"] = "durable-submit"
                    fixture.readback["submitted_ids"][0] = "durable-submit"
                    fixture.fields("submit")["ingress_id"] = "durable-submit"
                    fixture.fields("durable-submit").update(origin_label="supervised_human", ingress_id="durable-submit")
                elif invalid == "wrong durable event":
                    fixture.fields("durable-submit")["source_event"] = "ingress"
                else:
                    fixture.fields("ingress-submit")["digest"] = None
                incomplete = self.assert_whole_incomplete(fixture, "missing_user_requests")
                self.assertEqual({**clean["combined"], "user_requests": None}, incomplete["combined"])

        for before in ("root-task-complete", "flush"):
            with self.subTest(unaccounted_human_before=before):
                fixture = whole_codex(human=True)
                fields = {**fixture.fields("ingress-steer"), "ingress_id": "external-human",
                          "accepted_id": "unmatched-human", "digest": metadata_digest("unmatched-human")}
                fixture.receipt("ingress", "external-human", "ingress", fields)
                fixture.move_receipts_before(("external-human",), before)
                incomplete = self.assert_whole_incomplete(fixture, "missing_user_requests")
                self.assertEqual({**clean["combined"], "user_requests": None}, incomplete["combined"])

    def test_whole_session_codex_requires_acceptance_inside_the_owning_turn(self):
        for human, moved, before in (
            (True, ("ingress-steer", "steer", "durable-steer"), "stop"),
            (True, ("durable-steer",), "stop"),
            (True, ("steer",), "root-task-started"),
            (False, ("submit", "durable-submit"), "stop"),
        ):
            with self.subTest(human=human, moved=moved, before=before):
                fixture = whole_codex(human=human)
                (clean,) = self.whole_reports(self.whole_entry(fixture))
                fixture.move_receipts_before(moved, before)
                incomplete = self.assert_whole_incomplete(fixture, "missing_user_requests")
                self.assertEqual({**clean["combined"], "user_requests": None}, incomplete["combined"])

        fixture = whole_codex()
        (clean,) = self.whole_reports(self.whole_entry(fixture))
        fixture.move_receipts_before(("ingress-submit",), "turn-start")
        (report,) = self.whole_reports(self.whole_entry(fixture))
        self.assertEqual(clean["combined"], report["combined"])

    def test_whole_session_codex_rejects_conflicting_native_attempt_outcomes(self):
        for ordinal, linked in ((1, True), (1, False), (None, True), (None, False)):
            with self.subTest(failed_attempt_number=ordinal, linked=linked):
                fixture = whole_codex()
                pre = fixture.fields("pre-response-1")
                fields = {**pre, "terminal_status": "failed", "attempt_ordinals": [ordinal] if ordinal else []}
                fixture.receipt("attempt_failed_before_response", "conflicting-post", "PostModelRequest", fields,
                                attempt=ordinal, ordinals=fields["attempt_ordinals"],
                                related_ids=["pre-response-1"] if linked else [])
                fixture.move_receipts_before(("conflicting-post",), "generation-response-1")
                if ordinal:
                    self.reject(self.whole_entry(fixture))
                else:
                    incomplete = self.assert_whole_incomplete(fixture)
                    self.assertEqual(4, incomplete["combined"]["model_steps"])

        fixture = whole_codex()
        conflicting = deepcopy(fixture.receipt_by_id("generation-response-1"))
        conflicting["id"] = "other-response-receipt"
        conflicting["details"]["source_fields"]["native_response_id"] = "other-response"
        fixture.receipts.append(conflicting)
        fixture.move_receipts_before((conflicting["id"],), "generation-response-1")
        self.reject(self.whole_entry(fixture))

    def test_whole_session_codex_reconciles_terminal_outcomes_across_attempt_identities(self):
        for missing_on_completed, missing_on_failed in (
            ("native_attempt_id", "native_request_id"),
            ("native_request_id", "native_attempt_id"),
        ):
            with self.subTest(completed=missing_on_completed, failed=missing_on_failed):
                fixture = whole_codex()
                pre = fixture.fields("pre-response-1")
                failed = {**pre, "terminal_status": "failed", missing_on_failed: None}
                fixture.fields("generation-response-1")[missing_on_completed] = None
                fixture.receipt("attempt_failed_before_response", "conflicting-post", "PostModelRequest", failed,
                                attempt=1, ordinals=[1])
                fixture.move_receipts_before(("conflicting-post",), "generation-response-1")
                self.reject(self.whole_entry(fixture))

                details = fixture.receipt_by_id("conflicting-post")["details"]
                details.update(attempt=None, ordinals=[])
                details["source_fields"]["attempt_ordinals"] = []
                report = self.assert_whole_incomplete(fixture, "unverified_mapping")
                self.assertEqual(4, report["combined"]["model_steps"])

    def test_whole_session_codex_deduplicates_exact_pre_model_deliveries(self):
        fixture = whole_codex()
        (clean,) = self.whole_reports(self.whole_entry(fixture))
        repeat = deepcopy(fixture.receipt_by_id("pre-response-1"))
        repeat["id"] = "repeated-pre"
        fixture.receipts.append(repeat)
        self.assertEqual([clean], self.whole_reports(self.whole_entry(fixture)))

        post_links = fixture.receipt_by_id("generation-response-1")["details"]["related_ids"]
        post_links.append(repeat["id"])
        self.assertEqual([clean], self.whole_reports(self.whole_entry(fixture)))
        post_links.pop()

        for boundary in ("generation-response-4", "root-task-complete"):
            with self.subTest(boundary=boundary):
                repeat["sequence"] = fixture.receipt_by_id(boundary)["sequence"]
                report = self.assert_whole_incomplete(fixture)
                self.assertEqual(clean["combined"], report["combined"])

    def test_whole_session_codex_reconciles_partial_pre_model_metadata(self):
        fixture = whole_codex()
        (clean,) = self.whole_reports(self.whole_entry(fixture))
        repeat = deepcopy(fixture.receipt_by_id("pre-response-1"))
        repeat["id"] = "repeated-pre"
        fixture.receipts.append(repeat)
        fields = repeat["details"]["source_fields"]
        post_links = fixture.receipt_by_id("generation-response-1")["details"]["related_ids"]
        for linked in (False, True):
            with self.subTest(linked=linked):
                if linked:
                    post_links.append(repeat["id"])
                fields["native_model"] = None
                self.assertEqual([clean], self.whole_reports(self.whole_entry(fixture)))
                fields["native_model"] = "another-model"
                self.reject(self.whole_entry(fixture))
                if linked:
                    post_links.pop()

        fields.update(native_model=None, native_message_id="observed-pre-message")
        self.assertEqual([clean], self.whole_reports(self.whole_entry(fixture)))
        conflict = deepcopy(repeat)
        conflict["id"] = "conflicting-pre"
        conflict["details"]["source_fields"]["native_message_id"] = "other-pre-message"
        fixture.receipts.append(conflict)
        self.reject(self.whole_entry(fixture))
        fixture.receipts.remove(conflict)

        post_links.remove("pre-response-1")
        self.assert_whole_incomplete(fixture, "unverified_mapping")

    def test_whole_session_codex_compares_pre_attempt_numbers_before_qualifying_links(self):
        (clean,) = self.whole_reports(self.whole_entry(whole_codex()))
        cases = (
            ("different ordinal", {"attempt": 2, "ordinals": [2]}, {"attempt_ordinals": [2]}, True),
            ("different native ordinal", {"attempt": None, "ordinals": None}, {"attempt_ordinals": [2]}, True),
            ("different attempt count", {}, {"native_attempt_count": 2}, True),
            ("missing outer attempt", {"attempt": None}, {}, False),
            ("missing outer and native ordinals", {"ordinals": None}, {"attempt_ordinals": []}, False),
            ("missing attempt count", {}, {"native_attempt_count": None}, False),
            ("missing attempt alias", {}, {"native_attempt_id": None}, False),
            ("different alias with native ordinal", {"attempt": None}, {"native_attempt_id": "other-attempt"}, True),
        )
        for case, changes, native_changes, conflict in cases:
            for link in ("unlinked", "first", "last"):
                with self.subTest(case=case, link=link):
                    fixture = whole_codex()
                    repeat = deepcopy(fixture.receipt_by_id("pre-response-1"))
                    repeat["id"] = "repeated-pre"
                    repeat["details"].update(changes)
                    repeat["details"]["source_fields"].update(native_changes)
                    fixture.receipts.append(repeat)
                    links = fixture.receipt_by_id("generation-response-1")["details"]["related_ids"]
                    if link == "first":
                        links.insert(0, repeat["id"])
                    elif link == "last":
                        links.append(repeat["id"])
                    if conflict:
                        self.reject(self.whole_entry(fixture))
                    else:
                        self.assertEqual([clean], self.whole_reports(self.whole_entry(fixture)))

        for missing in ("number", "alias"):
            with self.subTest(only_partial_link=missing):
                fixture = whole_codex()
                repeat = deepcopy(fixture.receipt_by_id("pre-response-1"))
                repeat["id"] = "repeated-pre"
                if missing == "number":
                    repeat["details"]["attempt"] = None
                else:
                    repeat["details"]["source_fields"]["native_attempt_id"] = None
                fixture.receipts.append(repeat)
                links = fixture.receipt_by_id("generation-response-1")["details"]["related_ids"]
                links[links.index("pre-response-1")] = repeat["id"]
                self.assert_whole_incomplete(fixture, "unverified_mapping")

    def test_whole_session_codex_compares_known_ordinals_across_a_partial_pre_post_link(self):
        cases = (
            ("native ordinal", None, None, [2]),
            ("outer ordinal list", None, [2], []),
            ("outer attempt", 2, None, []),
            ("equal native ordinal", None, None, [1]),
            ("missing ordinal", None, None, []),
        )
        for evidence, attempt, outer_ordinals, native_ordinals in cases:
            for missing_alias in (None, "pre-response-1", "generation-response-1"):
                with self.subTest(evidence=evidence, missing_alias=missing_alias):
                    fixture = whole_codex()
                    details = fixture.receipt_by_id("pre-response-1")["details"]
                    details.update(attempt=attempt, ordinals=outer_ordinals)
                    details["source_fields"]["attempt_ordinals"] = native_ordinals
                    if missing_alias is not None:
                        fixture.fields(missing_alias)["native_attempt_id"] = None
                    if attempt == 2 or outer_ordinals == [2] or native_ordinals == [2]:
                        self.reject(self.whole_entry(fixture))
                    else:
                        self.assert_whole_incomplete(fixture, "unverified_mapping")

    def test_whole_session_codex_compares_linked_attempts_before_turn_qualification(self):
        for gap in ("missing pre turn", "missing post turn", "late pre"):
            for ordinal in (1, 2):
                with self.subTest(gap=gap, ordinal=ordinal):
                    fixture = whole_codex()
                    pre = fixture.receipt_by_id("pre-response-1")
                    pre["details"].update(attempt=None, ordinals=None)
                    pre["details"]["source_fields"]["attempt_ordinals"] = [ordinal]
                    if gap == "missing pre turn":
                        fixture.fields(pre["id"])["native_turn_id"] = None
                    elif gap == "missing post turn":
                        fixture.fields("generation-response-1")["native_turn_id"] = None
                    else:
                        fixture.move_receipts_before((pre["id"],), "witness-response-1")
                    if ordinal == 2:
                        self.reject(self.whole_entry(fixture))
                    else:
                        (report,) = self.whole_reports(self.whole_entry(fixture), status=3)
                        self.assertIn("source_incomplete", report["reasons"])

    def test_whole_session_codex_rejects_reused_native_attempt_aliases(self):
        cases = ((False, False), (True, False), (True, True))
        for reused, partial in cases:
            with self.subTest(reused=reused, partial=partial):
                fixture = whole_codex()
                (clean,) = self.whole_reports(self.whole_entry(fixture))
                for receipt_id in ("pre-response-2", "generation-response-2", "witness-response-2"):
                    details = fixture.receipt_by_id(receipt_id)["details"]
                    fields = details["source_fields"]
                    details.update(attempt=2, ordinals=[2])
                    fields.update(native_request_id=None if partial else "response-1", attempt_ordinals=[2])
                    if reused:
                        fields["native_attempt_id"] = "attempt-response-1"
                if reused:
                    self.reject(self.whole_entry(fixture))
                else:
                    self.assertEqual([clean], self.whole_reports(self.whole_entry(fixture)))

    def test_whole_session_codex_requires_terminal_outcome_for_every_native_pre_model_attempt(self):
        (clean,) = self.whole_reports(self.whole_entry(whole_codex()))
        clean_agents = {agent["agent_id"]: agent for agent in clean["agents"]}
        for disposition in ("missing", "unlinked"):
            with self.subTest(owner=ROOT, disposition=disposition):
                fixture = whole_codex(failed_attempt=True)
                failed = fixture.receipt_by_id("failed")
                if disposition == "missing":
                    fixture.receipts.remove(failed)
                else:
                    failed["details"]["related_ids"] = []
                report = self.assert_whole_incomplete(fixture)
                agents = {agent["agent_id"]: agent for agent in report["agents"]}
                self.assertEqual(clean["combined"], report["combined"])
                self.assertEqual(clean_agents[CHILD], agents[CHILD])
                self.assertFalse(agents[ROOT]["complete"])

        fixture = whole_codex()
        pending = deepcopy(fixture.receipt_by_id("pre-response-3"))
        pending["id"] = "pre-pending-child"
        fields = pending["details"]["source_fields"]
        fields.update(native_request_id="pending-request", native_attempt_id="pending-attempt")
        fixture.receipts.append(pending)
        fixture.move_receipts_before((pending["id"],), "task_complete")
        report = self.assert_whole_incomplete(fixture)
        agents = {agent["agent_id"]: agent for agent in report["agents"]}
        self.assertEqual(clean["combined"], report["combined"])
        self.assertEqual(clean_agents[ROOT], agents[ROOT])
        self.assertFalse(agents[CHILD]["complete"])

        fields["native_request_id"] = "response-3"
        self.reject(self.whole_entry(fixture))
        fields.update(native_request_id="pending-request", native_session_id="unrelated-session")
        self.reject(self.whole_entry(fixture))

    def test_whole_session_source_readback_and_owner_lifecycle(self):
        (clean,) = self.whole_reports(self.whole_entry(whole_codex()))
        for missing in ("alias", "digest", "ordinal match", "nonempty interval", "detached extent"):
            with self.subTest(readback=missing):
                fixture = whole_codex()
                anchors = [fixture.receipt_by_id(receipt)["details"] for receipt in ("session-meta-child", "task_complete")]
                artifact = next(row for row in fixture.artifacts if row["artifact_alias"] == "agent-child-scoped_rollout")
                if missing == "alias":
                    ready = fixture.receipt_by_id("readback-agent-child-scoped_rollout")["details"]
                    ready["related_ids"].remove(artifact["artifact_alias"])
                elif missing == "digest":
                    digest = metadata_digest("unmatched-reopen")
                    artifact.update(initial_sha256=digest, final_sha256=digest)
                elif missing == "ordinal match":
                    anchors[0]["ordinals"] = [artifact["first_sequence"], artifact["last_sequence"] + 1]
                else:
                    end = 0 if missing == "nonempty interval" else 1
                    artifact.update(first_sequence=0, last_sequence=end)
                    for anchor in anchors:
                        anchor["ordinals"] = [0, end]
                incomplete = self.assert_whole_incomplete(fixture)
                self.assertEqual(clean["combined"], incomplete["combined"])

        fixture = whole_codex()
        artifact = next(row for row in fixture.artifacts if row["artifact_alias"] == "agent-child-scoped_rollout")
        for receipt in ("session-meta-child", "task_complete"):
            fixture.receipt_by_id(receipt)["details"]["related_ids"][-1] = "unrelated-rollout"
        bounds = [len(fixture.receipts), len(fixture.receipts) + 1]
        artifact["first_sequence"], artifact["last_sequence"] = bounds
        for event in ("session_meta", "task_complete"):
            fixture.lifecycle("ready", f"substituted-{event}", event, CHILD,
                              record_sha256=artifact["final_sha256"],
                              details={"related_ids": [artifact["artifact_alias"]], "ordinals": bounds})
        self.assert_whole_incomplete(fixture)

        fixture = whole_codex()
        fixture.receipts.remove(fixture.receipt_by_id("readback-agent-child-scoped_rollout"))
        self.assert_whole_incomplete(fixture)

        fixture = whole_claude_cloud()
        fixture.receipts.remove(fixture.receipt_by_id("readback-agent-child-native_transcript"))
        self.assert_whole_incomplete(fixture)

        for kind in ("native_otlp", "braintrust_scoped_rows"):
            with self.subTest(substituted_source_hash=kind):
                fixture = whole_claude_cloud()
                artifact = next(row for row in fixture.artifacts if row["kind"] == kind)
                digest = metadata_digest("unrelated-scope")
                artifact.update(initial_sha256=digest, final_sha256=digest)
                fixture.fields(f'readback-{artifact["artifact_alias"]}')["record_sha256"] = digest
                self.assert_whole_incomplete(fixture)

        fixture = whole_claude_local()
        fixture.move_receipts_before(("readback-agent-root-typed_ledger",), "typed-start")
        self.assert_whole_incomplete(fixture)

        artifact_cases = ((whole_claude_cloud, "native_otlp"), (whole_codex, "thread_spawn_edges"),
                          (whole_antigravity, "headless_stream"), (whole_antigravity, "native_invocations"))
        for build, kind in artifact_cases:
            with self.subTest(detached_source_extent=kind):
                fixture = build()
                artifact = next(row for row in fixture.artifacts if row["kind"] == kind)
                alias, end = artifact["artifact_alias"], artifact["last_sequence"] + 1
                artifact["last_sequence"] = end
                for receipt in fixture.receipts:
                    details = receipt["details"]
                    if alias in details["related_ids"] and details["ordinals"] is not None:
                        details["ordinals"] = [artifact["first_sequence"], end]
                reasons = ("missing_agent",) if kind == "thread_spawn_edges" else ()
                self.assert_whole_incomplete(fixture, *reasons)

        for receipt in ("session-meta-child", "task_started", "task_complete"):
            with self.subTest(missing_child_evidence=receipt):
                fixture = whole_codex()
                fixture.receipts.remove(fixture.receipt_by_id(receipt))
                if receipt == "session-meta-child":
                    incomplete = self.assert_whole_incomplete(fixture, "missing_agent")
                    self.assertEqual(clean["main"], incomplete["main"])
                    self.assertEqual(dict.fromkeys(METRICS), incomplete["subagents"])
                    self.assertEqual(dict.fromkeys(METRICS), incomplete["combined"])
                else:
                    incomplete = self.assert_whole_incomplete(fixture, "missing_model_steps", "missing_tokens")
                    unknown_child_usage = {**dict.fromkeys(METRICS), "user_requests": 0}
                    self.assertEqual(clean["main"], incomplete["main"])
                    self.assertEqual(unknown_child_usage, incomplete["subagents"])
                    self.assertEqual(unknown_child_usage, incomplete["combined"])
        for field, value in (("source", "unknown"), ("related_ids", ["unrelated-parent"])):
            with self.subTest(child_session_meta=field):
                fixture = whole_codex()
                marker = fixture.receipt_by_id("session-meta-child")["details"]
                target = marker["source_fields"] if field == "source" else marker
                target[field] = value
                report = self.assert_whole_incomplete(fixture, "missing_agent")
                self.assertEqual(clean["main"], report["main"])
                self.assertEqual(dict.fromkeys(METRICS), report["combined"])

        fixture = whole_codex()
        fixture.receipt_by_id("session-meta-child")["details"]["related_ids"][0] = "conflicting-parent"
        self.reject(self.whole_entry(fixture))

        for receipt, field, value in (
            ("inventory", "source_event", "unrelated-evidence"),
            ("spawn", "native_edge_id", None),
            ("spawn", "ancestry", []),
            ("spawn", "lifecycle_stop_id", None),
        ):
            with self.subTest(ownership=(receipt, field)):
                fixture = whole_codex()
                target = fixture.receipt_by_id(receipt)["details"] if field == "source_event" else fixture.fields(receipt)
                target[field] = value
                incomplete = self.assert_whole_incomplete(fixture, "missing_agent")
                self.assertEqual(dict.fromkeys(METRICS), incomplete["combined"])

    def test_whole_session_codex_admits_only_the_declared_child_turn(self):
        (clean,) = self.whole_reports(self.whole_entry(whole_codex()))
        model = "gpt-6.2-sol"
        for with_response in (False, True):
            with self.subTest(with_response=with_response):
                fixture = whole_codex()
                fixture.lifecycle("start", "extra-child-start", "task_started", CHILD,
                                  details={"related_ids": ["extra-child-turn"]})
                extra = ["extra-child-start"]
                if with_response:
                    fixture.generation(CHILD, "extra-child-response", (100, 4, 0, 0, 0), model, "sampling")
                    for receipt_id in ("pre-extra-child-response", "generation-extra-child-response",
                                       "witness-extra-child-response"):
                        fixture.fields(receipt_id)["native_turn_id"] = "extra-child-turn"
                        extra.append(receipt_id)
                fixture.lifecycle("stop", "extra-child-end", "task_complete", CHILD,
                                  details={"related_ids": ["extra-child-turn", "extra-child-artifact"]})
                fixture.move_receipts_before((*extra, "extra-child-end"), "child-stop")
                report = self.assert_whole_incomplete(fixture)
                self.assertEqual(clean["main"], report["main"])
                self.assertEqual(clean["subagents"], report["subagents"])
                self.assertEqual(clean["combined"], report["combined"])

    def test_whole_session_native_lifecycle_correlates_exact_scope(self):
        for ordinals in (None, [*range(15), 16]):
            with self.subTest(typed_ledger_ordinals=ordinals):
                fixture = whole_claude_local()
                fixture.receipt_by_id("typed-ledger")["details"]["ordinals"] = ordinals
                self.assert_whole_incomplete(fixture)

        fixture = whole_claude_local()
        ledger = fixture.receipt_by_id("typed-ledger")["details"]
        ledger["ordinals"] = [0]
        ledger["source_fields"]["records_received"] = 1
        self.assert_whole_incomplete(fixture)

        fixture = whole_codex()
        fixture.receipt_by_id("stop")["details"]["related_ids"] = ["turn-unrelated"]
        self.assert_whole_incomplete(fixture)

        for marker in ("root-task-started", "root-task-complete"):
            fixture = whole_codex()
            fixture.receipts.remove(fixture.receipt_by_id(marker))
            self.assert_whole_incomplete(fixture, "missing_user_requests")

        fixture = whole_codex()
        for marker in ("turn-start", "turn-complete"):
            fixture.receipt_by_id(marker)["details"]["related_ids"].append("turn-foreign")
        for receipt in ("generation-response-1", "pre-response-1", "witness-response-1"):
            fixture.fields(receipt)["native_turn_id"] = "turn-foreign"
        self.assert_whole_incomplete(fixture, "missing_model_steps", "missing_tokens", "missing_user_requests")

        fixture = whole_codex()
        marker = fixture.receipt_by_id("session-meta-child")
        marker.update(kind="corroboration")
        marker["details"]["source_fields"] = fixture.fields("pre-response-3").copy()
        self.assert_whole_incomplete(fixture, "missing_agent")

        fixture = whole_claude_local()
        fixture.receipt_by_id("typed-step-request-1")["details"]["ordinals"] = [10]
        ledger = fixture.receipt_by_id("typed-ledger")["details"]
        ledger["related_ids"].remove("typed-step-request-1")
        ledger["related_ids"].insert(-1, "typed-step-request-1")
        self.assert_whole_incomplete(fixture)

        for invocation, reasons in (("post-invocation", ()),
                                    ("invocation-post-agent-child-1", ("unverified_mapping",))):
            with self.subTest(unmatched_invocation=invocation):
                fixture = whole_antigravity()
                fixture.receipt_by_id(invocation)["details"]["related_ids"] = ["invocation-unrelated"]
                self.assert_whole_incomplete(fixture, *reasons)
        fixture = whole_antigravity()
        fixture.move_receipts_before(["child-stop"], "flush-initial")
        self.assert_whole_incomplete(fixture)
        fixture = whole_antigravity()
        fixture.receipt_by_id("child-stop")["details"]["active"] = True
        self.assert_whole_incomplete(fixture)


    def test_whole_session_native_input_origin_requires_matching_independent_digest(self):
        for build in (whole_claude_local, whole_claude_cloud, whole_codex, whole_antigravity):
            fixture = build()
            with self.subTest(unqualified_actor_source=fixture.adapter):
                actor = fixture.receipt_by_id("ingress-submit")["details"]
                actor["source_event"] = "unqualified_actor_source"
                actor["source_fields"]["source_event"] = "unqualified_actor_source"
                report = self.assert_whole_incomplete(fixture, "missing_user_requests")
                self.assertIsNone(report["combined"]["user_requests"])

        fixture = whole_claude_local()
        fixture.fields("ingress-submit")["digest"] = None
        incomplete = self.assert_whole_incomplete(fixture, "missing_user_requests")
        self.assertIsNone(incomplete["combined"]["user_requests"])
        self.assertEqual(4, incomplete["combined"]["model_steps"])

        fixture = whole_claude_local()
        fixture.fields("submit")["origin_label"] = "composer"
        self.reject(self.whole_entry(fixture))

        fixture = whole_antigravity()
        for id_ in ("submit", "resume-submit"):
            for receipt in (id_, f"ingress-{id_}", f"durable-{id_}"):
                fixture.receipts.remove(fixture.receipt_by_id(receipt))
        fixture.admissions.clear()
        fixture.readback["accepted_ids"].clear()
        fixture.readback["submitted_ids"].clear()
        report = self.assert_whole_incomplete(fixture, "missing_user_requests")
        self.assertIsNone(report["combined"]["user_requests"])
        self.assertEqual(8, report["combined"]["model_steps"])

        fixture = whole_claude_local(human=True)
        fixture.fields("notification")["origin_label"] = "unverified-control"
        report = self.assert_whole_incomplete(fixture, "missing_user_requests")
        self.assertIsNone(report["combined"]["user_requests"])
        self.assertEqual(4, report["combined"]["model_steps"])

        fixture = whole_claude_local(human=True)
        fixture.fields("notification")["native_item_type"] = "user_prompt"
        self.reject(self.whole_entry(fixture))

        fixture = whole_claude_local(coordinator_owner=ROOT)
        self.assert_whole_incomplete(fixture, "missing_user_requests")


    def test_whole_session_response_receipts_validate_before_mapping(self):
        for build, receipt, semantics in ((whole_claude_local, "typed-step-request-1", "inclusive"),
                                          (whole_claude_cloud, "log-request-1", "inclusive"),
                                          (whole_claude_cloud, "log-request-1", "neon_partition")):
            with self.subTest(unqualified_semantics=(receipt, semantics)):
                fixture = build()
                details = fixture.receipt_by_id(receipt)["details"]
                details["source_fields"]["token_semantics"] = semantics
                details["source_fields"]["token_counters"] = [details["usage"]["input_tokens"],
                                                              *details["source_fields"]["token_counters"][1:]]
                report = self.assert_whole_incomplete(fixture, "missing_tokens", "unverified_mapping")
                self.assertIsNone(report["combined"]["input_tokens"])

        fixture = whole_claude_local()
        fixture.fields("typed-step-request-1")["source_class"] = "prompt_suggestion"
        self.reject(self.whole_entry(fixture))

        for build, receipt in ((whole_claude_local, "typed-step-request-1"), (whole_claude_cloud, "log-request-1")):
            with self.subTest(raw_disagreement=receipt):
                fixture = build()
                fixture.receipts.remove(fixture.receipt_by_id("witness-request-1"))
                details = fixture.receipt_by_id(receipt)["details"]
                uncached, output, read, _, reasoning = details["source_fields"]["token_counters"]
                details["source_fields"]["token_counters"] = [uncached + 1, output, read, None, reasoning]
                details["usage"].update(input_tokens=None, cache_write_input_tokens=None)
                self.reject(self.whole_entry(fixture))

        fixture = whole_claude_local()
        fixture.receipts.remove(fixture.receipt_by_id("witness-request-1"))
        witness = fixture.receipt_by_id("typed-step-request-1")["details"]
        witness["source_fields"]["token_counters"][1] += 1
        witness["usage"]["output_tokens"] += 1
        self.reject(self.whole_entry(fixture))

        fixture = whole_claude_cloud()
        fixture.fields("log-request-1")["native_model"] = "claude-haiku-5-5"
        self.reject(self.whole_entry(fixture))

        for field, value in (("native_turn_id", "turn-incorrect"), ("native_attempt_id", "attempt-incorrect"),
                             ("terminal_status", "interrupted")):
            with self.subTest(contradictory_witness=field):
                fixture = whole_codex()
                fixture.fields("witness-response-1")[field] = value
                self.reject(self.whole_entry(fixture))
        fixture = whole_codex()
        fixture.receipts.remove(fixture.receipt_by_id("witness-response-1"))
        fixture.fields("generation-response-1")["native_total_tokens"] = 21981
        self.reject(self.whole_entry(fixture))

        fixture = whole_codex()
        fixture.receipts.remove(fixture.receipt_by_id("pre-response-1"))
        witness = fixture.receipt_by_id("witness-response-1")["details"]
        witness["source_fields"]["token_counters"][1] += 1
        witness["source_fields"]["native_total_tokens"] += 1
        witness["usage"]["output_tokens"] += 1
        self.reject(self.whole_entry(fixture))

        fixture = whole_codex()
        for receipt in ("pre-response-1", "generation-response-1", "witness-response-1"):
            fixture.fields(receipt)["native_turn_id"] = "turn-foreign"
        self.assert_whole_incomplete(fixture)

        (clean,) = self.whole_reports(self.whole_entry(whole_codex()))
        fixture = whole_codex()
        fixture.generation(ROOT, "response-outside", (1, 2, 0, 0, 0), "gpt-6.2-sol", "sampling")
        incomplete = self.assert_whole_incomplete(fixture)
        self.assertEqual(clean["combined"], incomplete["combined"])

    def test_whole_session_receipt_token_semantics_follow_native_sources(self):
        fixture = whole_antigravity()
        for receipt in ("generation-agent-root-12", "witness-agent-root-12"):
            details = fixture.receipt_by_id(receipt)["details"]
            details["source_fields"]["token_semantics"] = "inclusive"
            details["usage"]["input_tokens"] = details["source_fields"]["token_counters"][0]
        (report,) = self.whole_reports(self.whole_entry(fixture), status=3)
        self.assertIn("source_incomplete", report["reasons"])
        self.assertIsNone(report["combined"]["input_tokens"])
        self.assertEqual(8, report["combined"]["model_steps"])

        for receipt in ("generation-request-1", "witness-request-5"):
            with self.subTest(missing_cloud_normalization=receipt):
                fixture = whole_claude_cloud()
                details = fixture.receipt_by_id(receipt)["details"]
                if receipt == "generation-request-1":
                    details["usage"] = None
                else:
                    details["source_fields"]["token_counters"][0] = None
                    details["usage"]["input_tokens"] = None
                (report,) = self.whole_reports(self.whole_entry(fixture), status=3)
                self.assertIn("source_incomplete", report["reasons"])
                self.assertIsNone(report["combined"]["input_tokens"])
                self.assertEqual(5, report["combined"]["model_steps"])

    def test_whole_session_known_native_conflicts_survive_projection_gaps(self):
        for projection in ("null identity", "omitted"):
            with self.subTest(projection=projection):
                fixture = whole_codex()
                fixture.fields("generation-response-3")["native_response_id"] = "response-1"
                fixture.fields("witness-response-3")["native_response_id"] = "response-1"
                child = next(row for row in fixture.generations if row["agent_id"] == CHILD)
                if projection == "null identity":
                    child["response_id"] = None
                else:
                    fixture.generations.remove(child)
                self.reject(self.whole_entry(fixture))

        for conflicting in (False, True):
            with self.subTest(usage_disagreement=conflicting):
                fixture = whole_codex()
                details = fixture.receipt_by_id("generation-response-1")["details"]
                details["source_fields"]["token_counters"][0] = None
                details["source_fields"]["native_total_tokens"] = None
                details["usage"]["input_tokens"] = None
                additional = deepcopy(fixture.receipt_by_id("witness-response-1"))
                additional.update(id="additional-response-1", sequence=len(fixture.receipts))
                if conflicting:
                    details = additional["details"]
                    details["usage"]["input_tokens"] += 1
                    details["source_fields"]["token_counters"][0] += 1
                    details["source_fields"]["native_total_tokens"] += 1
                fixture.receipts.append(additional)
                fixture.generations.append({**fixture.generations[0], "corroborating_receipt": additional["id"]})
                entry = self.whole_entry(fixture)
                if conflicting:
                    self.reject(entry)
                else:
                    (report,) = self.whole_reports(entry, status=3)
                    self.assertEqual(["missing_tokens", "source_incomplete"], report["reasons"])
                    self.assertEqual(4, report["combined"]["model_steps"])
                    self.assertIsNone(report["combined"]["input_tokens"])

    def test_whole_session_requires_a_generation_for_known_model_corroboration(self):
        cases = ((whole_claude_cloud, "witness-request-1", "ordinary-stop"),
                 (whole_claude_local, "witness-request-1", "stop"),
                 (whole_codex, "witness-response-1", "root-task-complete"),
                 (whole_antigravity, "witness-agent-root-12", "result-resumed"))
        for build, witness_id, before in cases:
            (clean,) = self.whole_reports(self.whole_entry(build()))
            for variant in ("unmatched", "exact repeat", "partial repeat"):
                fixture = build()
                with self.subTest(adapter=fixture.adapter, variant=variant):
                    witness = deepcopy(fixture.receipt_by_id(witness_id))
                    witness.update(id="additional-model-witness", sequence=len(fixture.receipts))
                    details = witness["details"]
                    details["related_ids"] = []
                    fields = details["source_fields"]
                    if variant == "unmatched":
                        for key in ("native_request_id", "native_response_id", "native_message_id", "native_attempt_id"):
                            if fields[key] is not None:
                                fields[key] = f"other-{fields[key]}"
                        if fields["native_generation_index"] is not None:
                            fields["native_generation_index"] += 100
                    elif variant == "partial repeat":
                        fields.update(native_model=None, native_message_id=None, native_attempt_id=None)
                        if fixture.adapter.startswith("claude-"):
                            fields["native_response_id"] = None
                    fixture.receipts.append(witness)
                    fixture.move_receipts_before((witness["id"],), before)
                    if variant == "unmatched":
                        report = self.assert_whole_incomplete(fixture)
                        for scope in ("main", "subagents", "combined"):
                            self.assertEqual(clean[scope], report[scope])
                    else:
                        self.assertEqual([clean], self.whole_reports(self.whole_entry(fixture)))

    def test_whole_session_requires_identity_for_model_corroboration(self):
        cases = ((whole_claude_cloud, "witness-request-1", "ordinary-stop"),
                 (whole_claude_cloud, "witness-request-5", "ordinary-stop"),
                 (whole_claude_cloud, "log-request-1", "ordinary-stop"),
                 (whole_claude_local, "witness-request-1", "stop"),
                 (whole_claude_local, "typed-step-request-1", "stop"),
                 (whole_codex, "witness-response-1", "root-task-complete"),
                 (whole_antigravity, "witness-agent-root-12", "result-resumed"),
                 (whole_antigravity, "witness-agent-child-5", "child-stop"))
        for build, witness_id, before in cases:
            (clean,) = self.whole_reports(self.whole_entry(build()))
            for outcome in ("completed", "interrupted", "unknown", "failed"):
                fixture = build()
                with self.subTest(adapter=fixture.adapter, receipt=witness_id, outcome=outcome):
                    witness = deepcopy(fixture.receipt_by_id(witness_id))
                    witness["id"] = "unidentified-model-witness"
                    fields = witness["details"]["source_fields"]
                    message = "additional-native-message" if fields["native_message_id"] is not None else None
                    fields.update(native_request_id=None, native_response_id=None, native_generation_index=None,
                                  native_message_id=message, terminal_status=outcome)
                    fixture.receipts.append(witness)
                    fixture.move_receipts_before((witness["id"],), before)
                    report = self.assert_whole_incomplete(fixture, "missing_model_steps")
                    affected_scope = "main" if witness["owner_id"] == ROOT else "subagents"
                    for scope in ("main", "subagents", "combined"):
                        expected = dict(clean[scope])
                        if scope in {affected_scope, "combined"}:
                            expected["model_steps"] = None
                        self.assertEqual(expected, report[scope])

    def test_whole_session_reconciles_a_partial_claude_repeat_by_native_message(self):
        cases = ((whole_claude_cloud, "request-1"), (whole_claude_cloud, "request-2"),
                 (whole_claude_local, "request-1"))
        for build, request in cases:
            fixture = build()
            with self.subTest(adapter=fixture.adapter, request=request):
                (clean,) = self.whole_reports(self.whole_entry(fixture))
                native_id = f"generation-{request}"
                witness = deepcopy(fixture.receipt_by_id(f"witness-{request}"))
                witness["id"] = "partial-model-witness"
                details = witness["details"]
                details["related_ids"] = []
                fields = details["source_fields"]
                fields.update(native_request_id=None, native_response_id=None)
                fixture.receipts.append(witness)
                fixture.move_receipts_before((witness["id"],), native_id)
                self.assertEqual([clean], self.whole_reports(self.whole_entry(fixture)))

                fields["token_counters"][1] += 1
                details["usage"]["output_tokens"] += 1
                self.reject(self.whole_entry(fixture))

    def test_whole_session_compares_repeated_claude_messages_without_a_native_generation(self):
        cases = ((whole_claude_cloud, "witness-request-1", "ordinary-stop"),
                 (whole_claude_cloud, "witness-request-2", "child-stop"),
                 (whole_claude_local, "witness-request-1", "stop"),
                 (whole_claude_local, "witness-request-3", "child-stop"))
        for build, witness_id, before in cases:
            (clean,) = self.whole_reports(self.whole_entry(build()))
            for known_request in (None, "orphan-request"):
                fixture = build()
                with self.subTest(adapter=fixture.adapter, witness=witness_id, request=known_request):
                    first = deepcopy(fixture.receipt_by_id(witness_id))
                    first["id"] = "orphan-message-first"
                    fields = first["details"]["source_fields"]
                    fields.update(native_message_id="orphan-message", native_request_id=known_request,
                                  native_response_id=known_request)
                    second = deepcopy(first)
                    second["id"] = "orphan-message-second"
                    second_fields = second["details"]["source_fields"]
                    second_fields.update(native_request_id=None, native_response_id=None)
                    fixture.receipts.extend((first, second))
                    fixture.move_receipts_before((first["id"], second["id"]), before)

                    report = self.assert_whole_incomplete(fixture, "missing_model_steps")
                    unaffected = "subagents" if first["owner_id"] == ROOT else "main"
                    self.assertEqual(clean[unaffected], report[unaffected])
                    self.assertIsNone(report["combined"]["model_steps"])

                    second_fields["token_counters"][1] += 1
                    second["details"]["usage"]["output_tokens"] += 1
                    self.reject(self.whole_entry(fixture))
                    second_fields["token_counters"][1] -= 1
                    second["details"]["usage"]["output_tokens"] -= 1

                    second_fields["terminal_status"] = "interrupted"
                    self.reject(self.whole_entry(fixture))
                    second_fields["terminal_status"] = fields["terminal_status"]
                    if known_request is not None:
                        second_fields.update(native_request_id="other-request", native_response_id="other-request")
                        self.reject(self.whole_entry(fixture))

    def test_whole_session_compares_partial_claude_provider_aliases(self):
        cases = ((whole_claude_local, "request-4", "stop"),
                 (whole_claude_cloud, "request-5", "ordinary-stop"))
        for build, auxiliary_request, before in cases:
            for identity in ("durable message", "provider alias"):
                fixture = build()
                with self.subTest(adapter=fixture.adapter, identity=identity):
                    request = "request-1" if identity == "durable message" else auxiliary_request
                    native = deepcopy(fixture.receipt_by_id(f"generation-{request}"))
                    native["id"] = "request-only-generation"
                    fields = native["details"]["source_fields"]
                    fields["native_response_id"] = None
                    if identity == "durable message":
                        fields.update(native_message_id="orphan-message", native_request_id="orphan-request")
                        witness = deepcopy(fixture.receipt_by_id(f"witness-{request}"))
                        witness["id"] = "response-only-witness"
                        witness["details"]["source_fields"].update(
                            native_message_id="orphan-message", native_request_id=None,
                            native_response_id="orphan-request",
                        )
                        fixture.receipts.append(witness)
                        fixture.move_receipts_before((witness["id"],), before)
                    else:
                        self.assertIsNone(fields["native_message_id"])
                    fixture.receipts.append(native)
                    fixture.move_receipts_before((native["id"],), before)
                    report = self.assert_whole_incomplete(fixture, "missing_model_steps")
                    self.assertIsNone(report["combined"]["model_steps"])
                    if identity == "durable message":
                        fields["native_request_id"] = "conflicting-request"
                    else:
                        fields["token_counters"][1] += 1
                        native["details"]["usage"]["output_tokens"] += 1
                    self.reject(self.whole_entry(fixture))

    def test_whole_session_antigravity_compares_raw_partition_without_a_total(self):
        for uncached_difference in (0, 1):
            with self.subTest(uncached_difference=uncached_difference):
                fixture = whole_antigravity()
                for receipt in ("generation-agent-root-12", "witness-agent-root-12"):
                    details = fixture.receipt_by_id(receipt)["details"]
                    details["source_fields"]["token_counters"][2] = None
                    details["usage"].update(input_tokens=None, cached_input_tokens=None)
                fixture.fields("witness-agent-root-12")["token_counters"][0] += uncached_difference
                if uncached_difference:
                    self.reject(self.whole_entry(fixture))
                else:
                    report = self.assert_whole_incomplete(fixture, "missing_tokens")
                    self.assertEqual(8, report["combined"]["model_steps"])
                    self.assertIsNone(report["combined"]["input_tokens"])

    def test_whole_session_keeps_known_response_steps_without_model_mapping(self):
        (clean,) = self.whole_reports(self.whole_entry(whole_codex()))
        for missing in ("projection", "native", "witness", "all"):
            with self.subTest(missing_model=missing):
                fixture = whole_codex()
                if missing in {"projection", "all"}:
                    fixture.generations[0]["model"] = None
                if missing in {"native", "all"}:
                    fixture.fields("generation-response-1")["native_model"] = None
                if missing in {"witness", "all"}:
                    fixture.fields("witness-response-1")["native_model"] = None
                report = self.assert_whole_incomplete(fixture, "unverified_mapping")
                self.assertEqual(clean["combined"]["model_steps"], report["combined"]["model_steps"])
                self.assertEqual(clean["subagents"], report["subagents"])
                self.assertIsNone(report["combined"]["input_tokens"])
                self.assertIsNone(report["combined"]["output_tokens"])

    def test_whole_session_claude_local_requires_complete_typed_and_attempt_joins(self):
        missing = (("generation-request-1", "native_model"), ("typed-step-request-1", "native_model"),
                   ("generation-request-1", "native_message_id"), ("typed-step-request-1", "native_request_id"),
                   ("generation-request-1", "native_attempt_id"), ("witness-request-1", "native_attempt_id"))
        (clean,) = self.whole_reports(self.whole_entry(whole_claude_local()))
        for receipt, key in missing:
            with self.subTest(receipt=receipt, missing=key):
                fixture = whole_claude_local()
                fixture.fields(receipt)[key] = None
                (report,) = self.whole_reports(self.whole_entry(fixture), status=3)
                self.assertIn("unverified_mapping", report["reasons"])
                self.assertNotIn("missing_model_steps", report["reasons"])
                self.assertEqual(clean["combined"]["model_steps"], report["combined"]["model_steps"])
                self.assertEqual(clean["subagents"], report["subagents"])
                self.assertIsNone(report["combined"]["input_tokens"])
                self.assertIsNone(report["combined"]["output_tokens"])

        for receipt, key in (("typed-step-request-1", "native_message_id"), ("witness-request-1", "native_attempt_id")):
            with self.subTest(receipt=receipt, conflict=key):
                fixture = whole_claude_local()
                fixture.fields(receipt)[key] = "conflicting-native-id"
                self.reject(self.whole_entry(fixture))

        fixture = whole_claude_local()
        fixture.fields("typed-step-request-1")["native_attempt_id"] = None
        (report,) = self.whole_reports(self.whole_entry(fixture))
        self.assertEqual(clean, report)

    def test_whole_session_lineage_withholds_the_affected_child(self):
        (clean,) = self.whole_reports(self.whole_entry(whole_codex()))
        for edge in (None, "substituted-edge"):
            with self.subTest(edge=edge):
                fixture = whole_codex()
                fixture.fields("spawn")["native_edge_id"] = edge
                report = self.assert_whole_incomplete(fixture, "missing_agent")
                child = next(row for row in report["agents"] if row["agent_id"] == CHILD)
                self.assertEqual(dict.fromkeys(METRICS), child["metrics"])
                self.assertEqual([], child["models"])
                self.assertEqual(dict.fromkeys(METRICS), report["subagents"])
                self.assertEqual(dict.fromkeys(METRICS), report["combined"])
                self.assertEqual(clean["main"], report["main"])

        for receipt, key, value in (("session-meta-child", "native_session_id", OLD),
                                    ("session-meta-child", "capture_scope", "foreign-capture"),
                                    ("inventory", "native_session_id", "session-child")):
            with self.subTest(scope=(receipt, key)):
                fixture = whole_codex()
                fixture.fields(receipt)[key] = value
                result = self.assert_whole_incomplete(fixture, "missing_agent")
                child = next(row for row in result["agents"] if row["agent_id"] == CHILD)
                self.assertEqual(dict.fromkeys(METRICS), child["metrics"])
                self.assertEqual(dict.fromkeys(METRICS), result["combined"])
                self.assertEqual(clean["main"], result["main"])

        fixture = whole_codex()
        fixture.receipt_by_id("spawn")["session_id"] = OLD
        fixture.fields("spawn")["native_session_id"] = OLD
        result = self.assert_whole_incomplete(fixture, "missing_agent")
        child = next(row for row in result["agents"] if row["agent_id"] == CHILD)
        self.assertEqual(dict.fromkeys(METRICS), child["metrics"])
        self.assertEqual(dict.fromkeys(METRICS), result["combined"])
        self.assertEqual(clean["main"], result["main"])

        fixture = whole_codex()
        child_rows = ("child-start", "session-meta-child", "task_started", "pre-response-3", "generation-response-3",
                      "witness-response-3", "task_complete", "child-stop")
        fixture.move_receipts_before(child_rows, "inventory")
        result = self.assert_whole_incomplete(fixture, "missing_agent")
        self.assertEqual(dict.fromkeys(METRICS), result["subagents"])
        self.assertEqual(dict.fromkeys(METRICS), result["combined"])
        self.assertEqual(clean["main"], result["main"])

        (root_only,) = self.whole_reports(self.whole_entry(whole_codex(child=False)))
        self.assertEqual(0, root_only["subagents"]["model_steps"])
        for proof in ("native inventory", "graph digest", "independent tree artifact"):
            with self.subTest(missing_empty_inventory_proof=proof):
                fixture = whole_codex(child=False)
                if proof == "native inventory":
                    fixture.receipts.remove(fixture.receipt_by_id("inventory"))
                elif proof == "graph digest":
                    fixture.fields("flush")["record_sha256"] = None
                else:
                    fixture.artifacts[:] = [row for row in fixture.artifacts if row["kind"] != "thread_spawn_edges"]
                report = self.assert_whole_incomplete(fixture, "missing_agent")
                self.assertEqual(root_only["main"], report["main"])
                self.assertEqual(dict.fromkeys(METRICS), report["subagents"])
                self.assertEqual(dict.fromkeys(METRICS), report["combined"])

    def test_whole_session_rejects_conflicting_spawn_session(self):
        for build in (whole_claude_local, whole_claude_cloud, whole_antigravity, whole_codex):
            fixture = build()
            with self.subTest(adapter=fixture.adapter):
                fixture.fields("spawn")["native_session_id"] = "unrelated-session"
                self.reject(self.whole_entry(fixture))

    def test_whole_session_binds_agent_graph_to_the_native_owner_scope(self):
        cases = ((whole_claude_cloud, "spawn", NEW), (whole_claude_cloud, "inventory", NEW),
                 (whole_antigravity, "spawn", ROOT), (whole_antigravity, "inventory", CHILD))
        for build, receipt_id, wrong_scope in cases:
            fixture = build()
            with self.subTest(adapter=fixture.adapter, receipt=receipt_id):
                fixture.receipt_by_id(receipt_id)["session_id"] = wrong_scope
                fixture.fields(receipt_id)["native_session_id"] = wrong_scope
                report = self.assert_whole_incomplete(fixture, "missing_agent")
                self.assertEqual(dict.fromkeys(METRICS), report["subagents"])
                self.assertEqual(dict.fromkeys(METRICS), report["combined"])

    def test_whole_session_validates_all_root_inventory_anchors(self):
        cases = (
            (whole_claude_cloud, "native_session_id", NEW),
            (whole_claude_cloud, "lifecycle_start_id", "successor"),
            (whole_claude_cloud, "lifecycle_stop_id", "ready"),
            (whole_antigravity, "native_session_id", CHILD),
            (whole_antigravity, "lifecycle_start_id", "child-start"),
            (whole_antigravity, "lifecycle_stop_id", "child-stop"),
        )
        for build, key, value in cases:
            fixture = build()
            with self.subTest(adapter=fixture.adapter, field=key):
                original = fixture.receipt_by_id("inventory")
                conflict = deepcopy(original)
                conflict["id"] = "contradictory-inventory"
                conflict["details"]["source_fields"][key] = value
                fixture.receipts.append(conflict)
                self.reject(self.whole_entry(fixture))

                fixture.receipts.remove(original)
                report = self.assert_whole_incomplete(fixture, "missing_agent")
                self.assertEqual(dict.fromkeys(METRICS), report["combined"])

    def test_whole_session_rejects_conflicting_copies_of_the_root_inventory(self):
        for build, foreign_scope, start in ((whole_claude_cloud, NEW, "successor"),
                                            (whole_antigravity, CHILD, "child-start")):
            fixture = build()
            with self.subTest(adapter=fixture.adapter):
                (clean,) = self.whole_reports(self.whole_entry(fixture))
                repeated = deepcopy(fixture.receipt_by_id("inventory"))
                repeated["id"] = "repeated-inventory"
                fixture.receipts.append(repeated)
                self.assertEqual([clean], self.whole_reports(self.whole_entry(fixture)))

                fields = repeated["details"]["source_fields"]
                repeated["session_id"] = foreign_scope
                self.reject(self.whole_entry(fixture))

                fields.update(native_session_id=foreign_scope, lifecycle_start_id=start)
                self.reject(self.whole_entry(fixture))

                fixture.receipts.remove(repeated)
                repeated = deepcopy(fixture.receipt_by_id("inventory"))
                repeated["id"] = "repeated-inventory"
                fixture.receipts.append(repeated)
                fields = repeated["details"]["source_fields"]
                fields["members"] = [ROOT]
                self.reject(self.whole_entry(fixture))
                fields["members"] = [ROOT, CHILD]
                fields["native_parent_agent_id"] = CHILD
                self.reject(self.whole_entry(fixture))
                fields["native_parent_agent_id"] = None
                fields["ancestry"] = [CHILD]
                self.reject(self.whole_entry(fixture))

    def test_whole_session_codex_accepts_equal_inventory_delivery(self):
        for child in (False, True):
            fixture = whole_codex(child=child)
            with self.subTest(child=child):
                (clean,) = self.whole_reports(self.whole_entry(fixture))
                repeat = deepcopy(fixture.receipt_by_id("inventory"))
                repeat["id"] = "repeated-inventory"
                fixture.receipts.append(repeat)
                self.assertEqual([clean], self.whole_reports(self.whole_entry(fixture)))

                repeat["details"]["related_ids"] = []
                self.assert_whole_incomplete(fixture, "missing_agent")

    def test_whole_session_replay_withholds_only_the_affected_owner(self):
        (clean,) = self.whole_reports(self.whole_entry(whole_antigravity()))
        for owner in (ROOT, CHILD):
            with self.subTest(owner=owner):
                fixture = whole_antigravity()
                prior_id = next(identity for identity in fixture.fields("resume")["repeated_generation_ids"]
                                if fixture.receipt_by_id(identity)["owner_id"] == owner)
                fixture.receipts.remove(fixture.receipt_by_id(f"replay-{prior_id}"))
                report = self.assert_whole_incomplete(fixture, "overlapping_history")
                agent = next(row for row in report["agents"] if row["agent_id"] == owner)
                self.assertFalse(agent["complete"])
                self.assertEqual(["overlapping_history", "source_incomplete"], agent["reasons"])
                for field in ("model_steps", *METRICS[2:]):
                    self.assertIsNone(agent["metrics"][field])
                    self.assertIsNone(report["combined"][field])
                unaffected = "main" if owner == CHILD else "subagents"
                self.assertEqual(clean[unaffected], report[unaffected])
                affected = "subagents" if owner == CHILD else "main"
                self.assertEqual(agent["metrics"], report[affected])

    def test_whole_session_replays_require_exact_links_for_known_native_steps(self):
        (clean,) = self.whole_reports(self.whole_entry(whole_antigravity()))
        for receipt_link, output_difference in (("generation-agent-root-1", 0), ("unmatched-link", 0), ("unmatched-link", 1)):
            with self.subTest(receipt_link=receipt_link, output_difference=output_difference):
                fixture = whole_antigravity()
                original = fixture.receipt_by_id("replay-generation-agent-root-1")
                repeat = deepcopy(original)
                repeat.update(id="another-root-step-1-replay", sequence=len(fixture.receipts))
                repeat["details"]["related_ids"] = [receipt_link]
                repeat["details"]["source_fields"]["token_counters"][1] += output_difference
                repeat["details"]["usage"]["output_tokens"] += output_difference
                fixture.receipts.append(repeat)
                fixture.move_receipts_before((repeat["id"],), "pre-invocation-resumed")
                if receipt_link == "generation-agent-root-1":
                    (report,) = self.whole_reports(self.whole_entry(fixture))
                    self.assertEqual(clean["combined"], report["combined"])
                else:
                    report = self.assert_whole_incomplete(fixture, "overlapping_history")
                    self.assertEqual(clean["subagents"], report["subagents"])
                    for scope in ("main", "combined"):
                        for field in ("model_steps", *METRICS[2:]):
                            self.assertIsNone(report[scope][field])

    def test_whole_session_rejects_conflicting_native_replay_ownership(self):
        for receipt_link, resume_kind in (("generation-agent-root-1", "explicit_id"),
                                          ("unmatched-link", "explicit_id"), ("unmatched-link", "implicit")):
            with self.subTest(receipt_link=receipt_link, resume_kind=resume_kind):
                fixture = whole_antigravity()
                replay = fixture.receipt_by_id("replay-generation-agent-root-1")
                replay["owner_id"] = CHILD
                replay["details"]["source_fields"]["native_agent_id"] = CHILD
                replay["details"]["related_ids"] = [receipt_link]
                fixture.fields("resume")["resume_kind"] = resume_kind
                self.reject(self.whole_entry(fixture))

        fixture = whole_antigravity()
        fixture.fields("replay-generation-agent-root-1")["native_agent_id"] = CHILD
        self.reject(self.whole_entry(fixture))

        fixture = whole_antigravity()
        suffix = deepcopy(fixture.receipt_by_id("generation-agent-root-12"))
        suffix.update(id="conflicting-suffix-replay", kind="corroboration", owner_id=CHILD, sequence=len(fixture.receipts))
        suffix["details"]["source_fields"]["native_agent_id"] = CHILD
        suffix["details"]["related_ids"] = ["unmatched-link"]
        fixture.receipts.append(suffix)
        self.reject(self.whole_entry(fixture))

    def test_whole_session_resume_proves_all_prior_responses(self):
        for mismatch in ("missing prefix ID", "missing replay witness", "different replay usage", "different normalization",
                         "different semantics", "late replay witness", "foreign replay witness", "unproved resumed init",
                         "unsupported resume kind", "different previous session"):
            with self.subTest(resume=mismatch):
                fixture = whole_antigravity()
                replay = fixture.fields("resume")
                prior_id = replay["repeated_generation_ids"][0]
                replay_id = f"replay-{prior_id}"
                if mismatch == "missing prefix ID":
                    replay["repeated_generation_ids"].pop(0)
                    replay["prior_generation_count"] = len(replay["repeated_generation_ids"])
                elif mismatch == "missing replay witness":
                    fixture.receipts.remove(fixture.receipt_by_id(replay_id))
                elif mismatch == "different replay usage":
                    fixture.fields(replay_id)["token_counters"][1] += 1
                    fixture.receipt_by_id(replay_id)["details"]["usage"]["output_tokens"] += 1
                elif mismatch == "different normalization":
                    fixture.receipt_by_id(replay_id)["details"]["usage"]["output_tokens"] += 1
                elif mismatch == "different semantics":
                    fixture.fields(replay_id)["token_semantics"] = "inclusive"
                elif mismatch == "unproved resumed init":
                    fixture.fields("init-resumed")["prior_native_session_id"] = None
                elif mismatch == "unsupported resume kind":
                    replay["resume_kind"] = "implicit"
                elif mismatch == "different previous session":
                    replay["previous_session_id"] = "independent-session"
                elif mismatch == "late replay witness":
                    fixture.move_receipts_before((replay_id,), "inventory")
                else:
                    fixture.receipt_by_id(replay_id).update(owner_id=CHILD, session_id=CHILD)
                    fixture.fields(replay_id).update(native_agent_id=CHILD, native_session_id=CHILD)
                report = self.assert_whole_incomplete(fixture, "overlapping_history")
                self.assertIsNone(report["combined"]["model_steps"])
                self.assertIsNone(report["combined"]["input_tokens"])
                self.assertIsNone(report["combined"]["output_tokens"])

    def test_whole_session_inventory_resume_and_unknown_usage(self):
        fixture = whole_codex(child=False)
        (empty,) = self.whole_reports(self.whole_entry(fixture))
        for key in ("model_steps", "user_requests", "input_tokens", "output_tokens"):
            self.assertEqual(0, empty["subagents"][key])
        fixture = whole_codex()
        entry = self.whole_entry(fixture)
        path = Path(entry["exports"][0]["path"])
        path.write_bytes(b"")
        entry["exports"][0]["sha256"] = hashlib.sha256(b"").hexdigest()
        self.reject(entry)

        for receipt in ("child-stop", "inventory"):
            with self.subTest(missing=receipt):
                fixture = whole_codex()
                fixture.receipts.remove(fixture.receipt_by_id(receipt))
                reasons = ("missing_agent",) if receipt == "inventory" else ()
                report = self.assert_whole_incomplete(fixture, *reasons)
                if receipt == "inventory":
                    self.assertEqual(dict.fromkeys(METRICS), report["combined"])
        for digest in (None, metadata_digest("different-prefix")):
            with self.subTest(resume_prefix=digest):
                fixture = whole_antigravity()
                fixture.fields("resume")["prior_prefix_sha256"] = digest
                report = self.assert_whole_incomplete(fixture, "overlapping_history")
                self.assertIsNone(report["combined"]["model_steps"])
                self.assertIsNone(report["combined"]["input_tokens"])

        fixture = whole_codex()
        (clean,) = self.whole_reports(self.whole_entry(fixture))
        for total in (None, 21980, 21979, 21981):
            with self.subTest(native_total_tokens=total):
                fixture = whole_codex()
                fixture.fields("witness-response-1")["native_total_tokens"] = total
                entry = self.whole_entry(fixture)
                if total in (None, 21980):
                    self.assertEqual([clean], self.whole_reports(entry))
                else:
                    self.reject(entry)

        fixture = whole_codex()
        for receipt in ("generation-response-1", "witness-response-1"):
            fixture.fields(receipt)["token_counters"][1] = None
            fixture.fields(receipt)["native_total_tokens"] = None
            fixture.receipt_by_id(receipt)["details"]["usage"]["output_tokens"] = None
        report = self.assert_whole_incomplete(fixture, "missing_tokens")
        self.assertEqual(4, report["combined"]["model_steps"])
        self.assertEqual(87495, report["combined"]["input_tokens"])
        self.assertIsNone(report["combined"]["output_tokens"])

        for field, value in (("source_class", "unknown-provider-source"), ("native_model", "unknown-model")):
            with self.subTest(unverified=field):
                fixture = whole_claude_local()
                for receipt in ("generation-request-4", "witness-request-4"):
                    fixture.fields(receipt)[field] = value
                if field == "native_model":
                    fixture.generations[-1]["model"] = value
                report = self.assert_whole_incomplete(fixture, "unverified_mapping")
                self.assertIsNone(report["combined"]["input_tokens"])

        for mutation in ("cycle", "negative counter", "conflicting duplicate", "unknown version"):
            with self.subTest(source_error=mutation):
                fixture = whole_codex()
                if mutation == "cycle":
                    fixture.source["agents"][0]["parent_id"] = CHILD
                elif mutation == "negative counter":
                    fixture.fields("generation-response-1")["token_counters"][0] = -1
                elif mutation == "conflicting duplicate":
                    duplicate = deepcopy(fixture.receipt_by_id("generation-response-1"))
                    duplicate["details"]["source_fields"]["token_counters"][0] = 0
                    fixture.receipts.append(duplicate)
                entry = self.whole_entry(fixture)
                if mutation == "unknown version":
                    entry["source_version"] = "unknown-whole-v1"
                self.reject(entry)


if __name__ == "__main__":
    unittest.main()
