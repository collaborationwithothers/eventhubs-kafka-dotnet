"""Loopback and mocked-project checks for the Claude Cloud metadata capture."""

import importlib.util
import hashlib
import http.client
from contextlib import redirect_stderr, redirect_stdout
import io
import itertools
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest import mock
import urllib.error
import urllib.request


SCRIPT = Path(__file__).resolve().parents[1] / "factory-telemetry.py"
SPEC = importlib.util.spec_from_file_location("factory_telemetry", SCRIPT)
telemetry = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(telemetry)
PROJECT = "11111111-1111-4111-8111-111111111111"
SOURCE = "a" * 40
TRACE = "a" * 32
SPAN = "b" * 16
PARENT = "c" * 16


class Response:
    def __init__(self, status, payload=None):
        self.status = status
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def read(self, size=-1):
        data = b"" if self.payload is None else json.dumps(self.payload).encode()
        return data if size < 0 else data[:size]


def native_span(name="claude_code.llm_request", input_tokens=101):
    return {
        "name": name, "traceId": TRACE, "spanId": SPAN, "parentSpanId": PARENT,
        "startTimeUnixNano": "100", "endTimeUnixNano": "200",
        "attributes": [
            {"key": "input_tokens", "value": {"intValue": str(input_tokens)}},
            {"key": "output_tokens", "value": {"intValue": "17"}},
            {"key": "model", "value": {"stringValue": "claude-test"}},
            {"key": "llm_request.context", "value": {"stringValue": "standalone"}},
            {"key": "gen_ai.prompt", "value": {"stringValue": "private-prompt-marker"}},
            {"key": "gen_ai.completion", "value": {"stringValue": "private-output-marker"}},
            {"key": "file.path", "value": {"stringValue": "private-path-marker"}},
            {"key": "cost", "value": {"doubleValue": 9.99}},
        ],
        "events": [{"name": "private-event-marker"}],
    }


def trace_payload(*spans):
    return {"resourceSpans": [{"resource": {"attributes": [
        {"key": "personal", "value": {"stringValue": "private-resource-marker"}}
    ]}, "scopeSpans": [{"scope": {"name": "native"}, "spans": list(spans)}]}]}


def log_payload(name="api_request"):
    return {"resourceLogs": [{"scopeLogs": [{"logRecords": [{
        "traceId": TRACE, "spanId": SPAN, "timeUnixNano": "201",
        "body": {"stringValue": "private-log-marker"},
        "attributes": [{"key": "event.name", "value": {"stringValue": name}}],
    }]}]}]}


def metric_payload(count=2, start=50, end=200, source="main", kind="input",
                   session="native-one", extra=None):
    attrs = [
        {"key": "type", "value": {"stringValue": kind}},
        {"key": "query_source", "value": {"stringValue": source}},
        {"key": "session.id", "value": {"stringValue": session}},
        {"key": "model", "value": {"stringValue": "private-project-name"}},
    ]
    attrs.extend(extra or [])
    return {"resourceMetrics": [{"resource": {"attributes": [
        {"key": "account.id", "value": {"stringValue": "private-account"}},
    ]}, "scopeMetrics": [{"scope": {"name": "native"}, "metrics": [{
        "name": "claude_code.token.usage", "sum": {
            "aggregationTemporality": 2, "isMonotonic": True,
            "dataPoints": [{"attributes": attrs, "asInt": str(count),
                            "startTimeUnixNano": str(start), "timeUnixNano": str(end)}],
        },
    }, {"name": "claude_code.cost.usage", "sum": {"dataPoints": [
        {"asDouble": 123, "attributes": [{"key": "secret", "value": {
            "stringValue": "private-cost"}}]},
    ]}}]}]}]}


def token_point(payload):
    return payload["resourceMetrics"][0]["scopeMetrics"][0]["metrics"][0]["sum"]["dataPoints"][0]


class CaptureTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.environment = mock.patch.dict(os.environ, {
            "HOME": self.temporary.name,
            "CLAUDE_CODE_REMOTE": "true",
            "CLAUDE_CODE_REMOTE_SESSION_ID": "cse_example123",
            "FACTORY_TELEMETRY_CAPTURE": "1",
            "CLAUDE_PROJECT_DIR": self.temporary.name,
            "BRAINTRUST_API_URL": telemetry.API_ORIGIN,
            "BRAINTRUST_PROJECT_ID": PROJECT,
        }, clear=True)
        self.environment.start()
        self.addCleanup(self.environment.stop)

    def _input(self, source="startup", session_id="native-one"):
        return mock.patch.object(telemetry.sys, "stdin", io.StringIO(json.dumps({
            "source": source, "session_id": session_id,
        })))

    def _command(self, command, event=None):
        output, errors = io.StringIO(), io.StringIO()
        stream = io.StringIO("" if event is None else
                             event if isinstance(event, str) else json.dumps(event))
        with mock.patch.object(telemetry.sys, "stdin", stream), \
                redirect_stdout(output), redirect_stderr(errors):
            code = telemetry.main(["factory-telemetry.py", command])
        return code, output.getvalue(), errors.getvalue()

    def _session(self):
        path = telemetry.state_dir()
        telemetry.secure_dir(telemetry.state_base())
        telemetry.secure_dir(path)
        manifest = {
            "session_sha256": telemetry.digest("native-one"),
            "hosted_session_sha256": path.name, "source_commit": SOURCE,
            "segment": 1, "boot_digest": "boot-one",
        }
        telemetry.write_json(path / "session.json", manifest)
        segment = telemetry.segment_path(path, 1)
        telemetry.secure_dir(segment)
        telemetry.secure_dir(segment / "batches")
        receipt = {
            **manifest, "run_id": telemetry.TASK + "-" + "d" * 32,
            "nonce": "f" * 32, "receiver_pid": 200, "forwarder_pid": 201,
            "started_unix": time.time(),
        }
        telemetry.write_json(segment / "segment.json", receipt)
        telemetry.write_json(segment / "counts.json", {"trace_rows": 0, "log_rows": 0,
                                                        "token_metric_rows": 0,
                                                        "batches": 0, "bytes": 0,
                                                        "incomplete": False})
        return path, segment, manifest, receipt

    def _receiver(self):
        _, segment, _, receipt = self._session()
        counts = {"trace_rows": 0, "log_rows": 0, "token_metric_rows": 0,
                  "model_span_end": 0, "batches": 0,
                  "bytes": 0, "incomplete": False}
        telemetry.write_json(segment / "counts.json", counts)
        server = telemetry.http.server.HTTPServer(("127.0.0.1", 0), telemetry.Receiver)
        server.path = segment
        server.counts = counts
        server.receipt = receipt
        server.metrics = {"requests": 0, "series": [], "finalized": False}
        server.last_change = time.monotonic()
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        self.addCleanup(worker.join, 2)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return segment, receipt, server.server_address[1]

    def _post(self, port, route, value):
        request = urllib.request.Request(
            f"http://127.0.0.1:{port}{route}",
            data=json.dumps(value).encode(),
            headers={"Content-Type": "application/json"},
        )
        return telemetry.NO_PROXY.open(request, timeout=2)

    def _routine_close(self, change=None, *, byte_count=None, row_count=None, response_count=2):
        with tempfile.TemporaryDirectory(dir=self.temporary.name) as directory:
            home = Path(directory).resolve()
            with mock.patch.dict(os.environ, {"HOME": str(home)}):
                return self._complete_routine_close(home, change, byte_count, row_count, response_count)

    def _complete_routine_close(self, home, change, byte_count, row_count, response_count):
        transcript = home / "native-one.jsonl"
        successor = home / "native-next.jsonl"
        common = {"session_id": "native-one", "transcript_path": str(transcript)}
        prompt = "private-routine-task"
        run_id = telemetry.TASK + "-" + "d" * 32
        source = "b" * 64
        tokens = [(11, 2, 3, 4), (13, 5, 7, 8)]
        tuples = [tokens[index % 2] for index in range(response_count)]
        start_rows = [{"type": "user", "uuid": "native-user-id", "sessionId": "native-one",
                       "message": {"content": [{"type": "text", "text": " " + prompt + " "}]}}]
        start_rows.append({"type": "user", "message": {"content": [
            {"type": "tool_result", "content": "private-tool-output"},
        ]}})
        if row_count is not None:
            start_rows.extend({"type": "mode", "sessionId": "native-one"}
                              for _ in range(row_count - len(start_rows) - response_count))
        responses, spans, logs = [], [], []

        def attribute(key, value):
            representation = {str: "stringValue", int: "intValue", bool: "boolValue"}[type(value)]
            return {"key": key, "value": {representation: value}}

        for index, usage in enumerate(tuples):
            request = f"private-request-{index}"
            responses.append({
                "type": "assistant", "sessionId": "native-one", "requestId": request,
                "message": {"id": f"msg_private_message_{index}", "model": "claude-test",
                            "content": [{"type": "text", "text": "private-routine-answer"}],
                            "usage": dict(zip(telemetry.TRANSCRIPT_TOKENS, usage))},
            })
            shared = [attribute("session.id", "native-one"), attribute("request_id", request)]
            shared.extend(attribute(key, value) for key, value in zip(telemetry.RELAY_TOKENS, usage))
            span = native_span()
            span["spanId"] = f"{index + 1:016x}"
            span["attributes"] = shared + [attribute("gen_ai.response.id", request),
                                           attribute("query_source_safe", "sdk" if index % 2 else "repl_main_thread"),
                                           attribute("model", "claude-test"), attribute("success", True),
                                           attribute("attempt", 1)]
            span["events"] = [{"name": "gen_ai.request.attempt", "attributes": [
                {"key": "attempt", "value": {"intValue": "1"}},
                attribute("private-marker", "private-event-content"),
            ]}]
            spans.append(span)
            logs.append({"attributes": shared + [attribute("event.name", "api_request")]})

        def write_transcript():
            raw = b"".join(json.dumps(row).encode() + b"\n" for row in start_rows + responses)
            if change == "duplicate_request_key":
                raw = raw.replace(b'"requestId": "private-request-1"',
                                  b'"requestId": "private-conflicting-request", "requestId": "private-request-1"')
            if change == "duplicate_usage_key":
                raw = raw.replace(b'"output_tokens": 5', b'"output_tokens": 99, "output_tokens": 5')
            if change == "invalid_json_constant":
                raw = raw.replace(b'"requestId": "private-request-1"',
                                  b'"unsupported": NaN, "requestId": "private-request-1"')
            if byte_count is not None:
                raw = raw[:-1].ljust(byte_count - 1) + b"\n"
            if change == "empty":
                raw = b""
            if change == "truncated":
                raw = raw[:-1]
            transcript.write_bytes(raw)

        if change == "child":
            responses[-1]["isSidechain"] = True
        if change == "missing_counter":
            del responses[-1]["message"]["usage"]["output_tokens"]
        if change == "conflicting_message":
            original = responses[-1]
            changed = json.loads(json.dumps(original))
            changed["message"]["usage"]["output_tokens"] += 1
            responses.append(changed)
        if change == "duplicate_message":
            responses.append(responses[-1])
        if change == "unbound_request":
            responses[-1]["requestId"] = "unbound-request"
        if change == "missing_attempt":
            del spans[-1]["events"]
        if change == "repeated_attempt":
            spans[-1]["events"].append(spans[-1]["events"][0])
        if change == "invalid_attempt":
            spans[-1]["events"][0]["attributes"][0] = attribute("attempt", True)
        if change == "other_source":
            spans[-1]["attributes"][-4] = attribute("query_source_safe", "agent_classifier")
        write_transcript()
        if change == "symlink":
            other = transcript.rename(home / "other.jsonl")
            transcript.symlink_to(other)
        if change != "missing_successor":
            successor.write_bytes(b"")
        if change == "successor_model":
            successor.write_text(json.dumps({"type": "assistant", "sessionId": "native-next"}) + "\n")

        def write_segment(path, manifest, number):
            segment = telemetry.segment_path(path, number)
            telemetry.secure_dir(segment / "batches")
            segment_receipt = {**manifest, "run_id": run_id, "nonce": "e" * 32,
                               "receiver_pid": 500, "forwarder_pid": 501}
            telemetry.write_json(segment / "segment.json", segment_receipt)
            interaction = {"name": "claude_code.interaction", "traceId": TRACE, "spanId": PARENT}
            traces, trace_rows = telemetry.sanitize(trace_payload(interaction, *spans), "traces", run_id)
            raw_logs = {"resourceLogs": [{"scopeLogs": [{"logRecords": logs}]}]}
            api, api_rows = telemetry.sanitize(raw_logs, "logs", run_id)
            groups = {("main", "input"): {"tokens": 24, "end": 200}}
            metric = telemetry._metric_log_batch(groups, run_id)
            for index, (signal, payload) in enumerate((("traces", traces), ("logs", api), ("logs", metric))):
                telemetry.write_json(segment / "batches" / f"{index:08d}.json", {"signal": signal, "payload": payload})
            if change == "duplicate_batch_key":
                batch = segment / "batches" / "00000000.json"
                batch.write_bytes(batch.read_bytes().replace(b'"signal":"traces"',
                                                            b'"signal":"logs","signal":"traces"'))
            telemetry.write_json(segment / "counts.json", {
                "trace_rows": trace_rows, "log_rows": api_rows + 1,
                "token_metric_rows": 1, "batches": 3, "incomplete": False,
            })
            telemetry.write_json(segment / "forward-status.json", {
                "run_id": run_id, "project_id": PROJECT, "failed": False, "sent_batches": 3,
                "project_verified": change != "unverified_startup",
            })
            telemetry.write_json(segment / "metrics.json", {"finalized": True})

        closed = False
        exit_checks = []
        terminal_before_close = None

        def close_segment(path, receipt):
            nonlocal closed, terminal_before_close
            state = path.parent / telemetry.CLOSE_STATE
            if state.exists():
                terminal_before_close = telemetry.read_json(state)["evidence"]
            for process in ("receiver", "forwarder"):
                if change not in {"missing_" + process, "missing_sentinels"}:
                    telemetry._write_closed(path / (process + "-closed"))
            closed = True

        def check_process(pid, signal):
            self.assertEqual(signal, 0)
            if not closed:
                return
            exit_checks.append(pid)
            if change == "live_receiver" and pid == 500 or change == "live_forwarder" and pid == 501:
                return
            if change == "unverified_pid":
                raise PermissionError
            raise ProcessLookupError

        def callback(event, kind, key, conflicting):
            if change == "ambiguous_" + kind:
                return json.dumps({key: conflicting})[:-1] + ", " + json.dumps(event)[1:]
            return event

        times = itertools.count(100, 100)
        with mock.patch.object(telemetry, "health", side_effect=lambda nonce=None: (
            {"run_id": run_id, "pid": 500} if nonce and not closed else None
        )) as health, mock.patch.object(telemetry, "boot_digest", return_value=source) as boot, \
                mock.patch.object(telemetry, "start_server", side_effect=write_segment) as start_server, \
                mock.patch.object(telemetry, "_close_segment", side_effect=close_segment) as close, \
                mock.patch.object(telemetry.os, "kill", side_effect=check_process), \
                mock.patch.object(telemetry.subprocess, "check_output", return_value=SOURCE + "\n"), \
                mock.patch.object(telemetry.time, "time_ns", side_effect=times), \
                mock.patch.object(telemetry.time, "monotonic", side_effect=itertools.count(0, 3)):
            startup = {**common, "source": "startup"}
            if change == "wrong_startup_identity":
                startup["session_id"] = "wrong-native"
            self.assertEqual(self._command("startup", callback(startup, "startup", "source", "resume")), (0, "", ""))
            ready = self._command("status")
            for _ in range({"no_submit": 0, "two_submits": 2}.get(change, 1)):
                submit = {**common, "prompt": " " + prompt + "\n"}
                submitted = self._command("submit", callback(submit, "submit", "prompt", "private-conflicting-prompt"))
                if change == "ambiguous_submit":
                    self.assertEqual(submitted, (0, "", ""))
            if change == "resume":
                self.assertEqual(self._command("startup", {**common, "source": "resume"}), (0, "", ""))
            stop = {**common, "background_tasks": [], "session_crons": []}
            if change in {"background_tasks", "session_crons"}:
                del stop[change]
            if change == "busy":
                stop["background_tasks"] = ["private-background"]
            stopped = self._command("stop", callback(stop, "stop", "background_tasks", ["private-background"]))
            if change == "ambiguous_stop":
                self.assertEqual(stopped, (0, "", ""))
            if change == "changed_input":
                start_rows[0]["message"]["content"] = "different-private-prompt"
                write_transcript()
            if change == "changed_output":
                responses[-1]["message"]["usage"]["output_tokens"] += 1
                write_transcript()
            end = {**common, "reason": "clear"}
            if change == "wrong_terminal_identity":
                end["session_id"] = "wrong-native"
            terminal = self._command("end", callback(end, "end", "reason", "resume"))
            if change == "ambiguous_end":
                self.assertEqual(terminal, (0, "", ""))
            before_successor = self._command("close-witness")
            receipt = self._command("receipt")
            segment = telemetry.state_dir() / "segment-1"
            if change == "changed_spool":
                batch = segment / "batches" / "00000000.json"
                batch.write_bytes(batch.read_bytes() + b" ")
            if change == "wrong_boot":
                boot.return_value = "c" * 64
            clear = {"source": "clear", "session_id": "native-next", "transcript_path": str(successor)}
            if change == "same_successor_identity":
                clear.update(common)
            if change == "wrong_successor_identity":
                clear["session_id"] = "wrong-native"
            calls = health.call_count
            closed_callbacks = close.call_count
            hosted = os.environ["CLAUDE_CODE_REMOTE_SESSION_ID"] if change != "wrong_hosted" else "cse_other"
            with mock.patch.dict(os.environ, {"CLAUDE_CODE_REMOTE_SESSION_ID": hosted}):
                self.assertEqual(self._command("startup", callback(clear, "clear", "session_id", "native-one")), (0, "", ""))
                result = self._command("close-witness")
            start_server.assert_called_once()
            self.assertEqual(health.call_count, calls)
            self.assertEqual(close.call_count, closed_callbacks)
            files = sorted((segment / "batches").glob("*.json"))
            hashes = [hashlib.sha256(file.read_bytes()).hexdigest() for file in files]
            witness_file = telemetry.state_dir() / telemetry.CLOSE_WITNESS
            if witness_file.exists():
                self.assertEqual(witness_file.stat().st_mode & 0o777, 0o600)
            for command in (ready, terminal, before_successor, receipt, result):
                for value in (prompt, "private-routine-answer", "private-tool-output", str(home),
                              "private-request-", "msg_private_message_", "private-event-content",
                              "private-conflicting-request", "private-conflicting-prompt", "private-background"):
                    self.assertNotIn(value, command[1] + command[2])
            return result, ready, receipt, before_successor, terminal_before_close, exit_checks, hashes

    def test_routine_cloud_close_witness(self):
        result, ready, receipt, early, terminal, exits, hashes = self._routine_close()
        self.assertEqual((result[0], result[2]), (0, ""))
        self.assertEqual((ready[0], ready[2], receipt[0], receipt[2]), (0, "", 0, ""))
        self.assertEqual(early[0], 1)
        self.assertEqual(json.loads(early[1]), {
            "status": "incomplete", "reason": "close_witness_unavailable", "receipt": None, "evidence": None,
        })

        def sha(value):
            return hashlib.sha256(value.encode()).hexdigest()

        def compact(value):
            return sha(json.dumps(value, sort_keys=True, separators=(",", ":")))

        run_id = telemetry.TASK + "-" + "d" * 32
        hosted = sha("session_example123")
        native = sha("native-one")
        self.assertEqual(json.loads(ready[1]), {
            "status": "ready", "task_id": telemetry.TASK, "run_id": run_id,
            "session_sha256": native, "hosted_session_sha256": hosted, "source_commit": SOURCE,
            "segment": 1, "listener_ready": True, "project_verified": True,
        })
        expected_receipt = {
            "status": "drained", "reason": None, "session_sha256": native,
            "hosted_session_sha256": hosted, "source_commit": SOURCE, "segment_run_ids": [run_id],
            "submission_hook_events": 1, "stop_hook_events": 1, "terminal_reason": "clear",
            "trace_rows": 3, "log_rows": 3, "token_metric_rows": 1, "pending_batches": 0,
            "complete_local": True,
        }
        self.assertEqual(json.loads(receipt[1]), expected_receipt)
        parent_rows, token_rows, proofs, responses = [], [], [], []
        for index, values in enumerate(((11, 2, 3, 4), (13, 5, 7, 8))):
            request = sha(f"private-request-{index}")
            span = sha(f"{index + 1:016x}")
            parent_rows.append([span, [sha(PARENT)]])
            token_rows.append([request, "root", "claude-test", list(values)])
            proofs.append({
                "request_sha256": request, "response_sha256": request, "span_sha256": span,
                "source_class": "sdk" if index else "repl_main_thread",
                "success": True, "attempt_count": 1, "attempt_ordinals": [1],
            })
            responses.append({
                "request_sha256": request, "message_sha256": sha(f"msg_private_message_{index}"),
                "model": "claude-test", **dict(zip(telemetry.TRANSCRIPT_TOKENS, values)),
            })
        responses.sort(key=lambda row: row["request_sha256"])
        proofs.sort(key=lambda row: row["request_sha256"])
        snapshot = {
            "batch_count": 3, "batch_sha256": compact(hashes),
            "parent_sha256": sha(json.dumps(sorted(parent_rows), sort_keys=True)),
            "token_sha256": sha(json.dumps(sorted(token_rows), sort_keys=True)),
            "trace_count": 3, "api_log_count": 2, "model_count": 2, "model_proofs": proofs,
        }
        prompt = sha("private-routine-task")
        transcript = compact({"accepted_input_sha256": prompt, "responses": responses})
        before_drain = {
            "startup_unix_ns": 100, "submit_unix_ns": 200, "stop_unix_ns": 300, "terminal_unix_ns": 400,
            "boot_sha256": "b" * 64, "accepted_input_sha256": prompt,
            "accepted_native_uuid_sha256": sha("native-user-id"), "transcript_ordinals": [0, 3],
            "stop_transcript_sha256": transcript, "terminal_transcript_sha256": transcript,
            "stop_background_count": 0, "stop_scheduled_count": 0, "responses": responses,
        }
        self.assertEqual(terminal, before_drain)
        self.assertEqual(exits, [500, 501, 500, 501])
        self.assertEqual(json.loads(result[1]), {
            "status": "observed", "reason": None, "receipt": expected_receipt,
            "evidence": {**before_drain, "drain_unix_ns": 500, "successor_unix_ns": 600,
                         "successor_session_sha256": sha("native-next"), "receiver_closed": True,
                         "forwarder_closed": True, "spool_at_drain": snapshot,
                         "spool_at_successor": snapshot, "successor_model_responses": 0},
        })

    def test_routine_cloud_close_witness_failures(self):
        expected = {"status": "incomplete", "reason": "close_witness_unavailable",
                    "receipt": None, "evidence": None}
        cases = (
            "no_submit", "two_submits", "child", "resume", "wrong_startup_identity", "wrong_hosted",
            "wrong_terminal_identity", "same_successor_identity", "wrong_successor_identity", "wrong_boot",
            "changed_input", "changed_output", "background_tasks", "session_crons", "busy",
            "missing_receiver", "missing_forwarder", "missing_sentinels", "live_receiver", "live_forwarder",
            "unverified_pid", "missing_counter", "conflicting_message", "empty", "truncated", "symlink",
            "duplicate_request_key", "duplicate_usage_key", "invalid_json_constant", "duplicate_batch_key",
            "ambiguous_startup", "ambiguous_submit", "ambiguous_stop", "ambiguous_end", "ambiguous_clear",
            "unbound_request", "unverified_startup", "missing_successor", "successor_model", "changed_spool",
            "missing_attempt", "repeated_attempt", "invalid_attempt", "other_source",
        )
        for change in cases:
            with self.subTest(change=change):
                result, _, receipt, *_ = self._routine_close(change)
                self.assertEqual((result[0], json.loads(result[1]), result[2]), (1, expected, ""))
                if change not in {"wrong_startup_identity", "wrong_terminal_identity", "unverified_startup"}:
                    self.assertEqual(receipt[0], 0)
                if change.startswith("ambiguous_"):
                    ordinary = {
                        "status": "drained", "reason": None, "terminal_reason": "clear",
                        "submission_hook_events": 1, "stop_hook_events": 1, "complete_local": True,
                    }
                    actual = json.loads(receipt[1])
                    self.assertEqual({key: actual[key] for key in ordinary}, ordinary)
                    self.assertEqual(receipt[2], "")

        duplicate, *_ = self._routine_close("duplicate_message")
        self.assertEqual(duplicate[0], 0)
        self.assertEqual(len(json.loads(duplicate[1])["evidence"]["responses"]), 2)
        for name, limit in (("byte_count", telemetry.MAX_TRANSCRIPT_BYTES),
                            ("row_count", telemetry.MAX_TRANSCRIPT_ROWS),
                            ("response_count", telemetry.MAX_CLOSE_RESPONSES)):
            for delta in (-1, 0, 1):
                with self.subTest(cap=name, delta=delta):
                    result, _, receipt, *_ = self._routine_close(**{name: limit + delta})
                    self.assertEqual(receipt[0], 0)
                    self.assertEqual((result[0], result[2]), (1 if delta == 1 else 0, ""))
                    if delta == 1:
                        self.assertEqual(json.loads(result[1]), expected)
                    else:
                        self.assertEqual(json.loads(result[1])["status"], "observed")

    def test_token_metric_allowlist_and_privacy(self):
        segment, receipt, port = self._receiver()
        payload = metric_payload(extra=[{"key": "prompt", "value": {
            "stringValue": "private-prompt-sentinel"}}])
        point = token_point(payload)
        del point["asInt"]
        point["asDouble"] = 2.0
        with self._post(port, "/v1/metrics", payload) as response:
            self.assertEqual(response.status, 200)
            self.assertEqual(response.read(), b"{}")
        state = telemetry.read_json(segment / "metrics.json")
        self.assertEqual(state["requests"], 1)
        self.assertEqual(len(state["series"]), 1)
        self.assertEqual(state["series"][0]["count"], 2)
        self.assertIs(type(state["series"][0]["count"]), int)
        self.assertRegex(state["series"][0]["key"], r"^[0-9a-f]{64}$")
        self.assertEqual((segment / "metrics.json").stat().st_mode & 0o777, 0o600)
        persisted = "".join(file.read_text() for file in segment.rglob("*.json"))
        for private in ("private-project-name", "private-account", "private-cost",
                        "private-prompt-sentinel", "native-one"):
            self.assertNotIn(private, persisted)
        self.assertEqual(receipt["session_sha256"], telemetry.digest("native-one"))
        counts = telemetry.read_json(segment / "counts.json")
        telemetry._spool_final_metrics(segment, receipt, counts, state,
                                       telemetry._metric_contributions(state, None))
        batch = telemetry.read_json(segment / "batches" / "00000000.json")
        records = batch["payload"]["resourceLogs"][0]["scopeLogs"][0]["logRecords"]
        self.assertEqual(len(records), 1)
        attrs = {attr["key"]: attr["value"] for attr in records[0]["attributes"]}
        self.assertEqual(attrs["factory.metric.tokens"], {"intValue": "2"})
        for private in ("private-project-name", "private-account", "private-cost",
                        "private-prompt-sentinel", "native-one"):
            self.assertNotIn(private, json.dumps(batch))

    def test_cumulative_series_and_caps(self):
        native_hash = telemetry.digest("native-one")
        first = metric_payload()
        del token_point(first)["asInt"]
        token_point(first)["asDouble"] = 2.0
        mixed = {"requests": 0, "series": [], "finalized": False}
        mixed = telemetry._update_metric_state(
            mixed, telemetry._parse_token_metrics(first, native_hash))
        mixed = telemetry._update_metric_state(
            mixed, telemetry._parse_token_metrics(metric_payload(count=4), native_hash))
        self.assertEqual(len(mixed["series"]), 1)
        self.assertEqual(mixed["series"][0]["count"], 4)
        self.assertIs(type(mixed["series"][0]["count"]), int)
        self.assertEqual(telemetry._metric_contributions(mixed, None)[("main", "input")]["tokens"], 4)
        for value in (0.0, 10**12 * 1.0):
            with self.subTest(value=value):
                boundary = metric_payload()
                del token_point(boundary)["asInt"]
                token_point(boundary)["asDouble"] = value
                self.assertEqual(telemetry._parse_token_metrics(boundary, native_hash)[0]["count"],
                                 int(value))
        state = {"requests": 0, "series": [], "finalized": False}
        for end, count in ((100, 2), (200, 4), (200, 4)):
            points = telemetry._parse_token_metrics(metric_payload(count=count, end=end), native_hash)
            state = telemetry._update_metric_state(state, points)
        self.assertEqual(telemetry._metric_contributions(state, None)[("main", "input")]["tokens"], 4)
        other = metric_payload(count=3)
        other["resourceMetrics"][0]["scopeMetrics"][0]["metrics"][0]["sum"]["dataPoints"][0][
            "attributes"].append({"key": "stream", "value": {"stringValue": "second"}})
        state = telemetry._update_metric_state(state, telemetry._parse_token_metrics(other, native_hash))
        self.assertEqual(telemetry._metric_contributions(state, None)[("main", "input")]["tokens"], 7)
        reset = telemetry._parse_token_metrics(metric_payload(count=3, start=250, end=300), native_hash)
        reset_state = telemetry._update_metric_state(state, reset)
        self.assertEqual(telemetry._metric_contributions(
            reset_state, None)[("main", "input")]["tokens"], 10)
        with self.assertRaises(ValueError):
            telemetry._update_metric_state(reset_state, telemetry._parse_token_metrics(
                metric_payload(count=7, start=50, end=270), native_hash))
        with self.assertRaises(ValueError):
            telemetry._update_metric_state(state, telemetry._parse_token_metrics(
                metric_payload(count=3, start=150, end=300), native_hash))
        for end, count in ((199, 4), (200, 3)):
            with self.subTest(end=end, count=count), self.assertRaises(ValueError):
                telemetry._update_metric_state(state, telemetry._parse_token_metrics(
                    metric_payload(count=count, end=end), native_hash))
        for changed in ("delta", "monotonic", "double", "negative", "boolean", "oversize"):
            with self.subTest(changed=changed):
                payload = metric_payload()
                metric_sum = payload["resourceMetrics"][0]["scopeMetrics"][0]["metrics"][0]["sum"]
                point = metric_sum["dataPoints"][0]
                if changed == "delta":
                    metric_sum["aggregationTemporality"] = 1
                elif changed == "monotonic":
                    metric_sum["isMonotonic"] = False
                elif changed == "double":
                    point["asDouble"] = 2.0
                elif changed == "negative":
                    point["asInt"] = -1
                elif changed == "boolean":
                    point["asInt"] = True
                else:
                    point["asInt"] = 10**12 + 1
                with self.assertRaises(ValueError):
                    telemetry._parse_token_metrics(payload, native_hash)
        with mock.patch.object(telemetry, "MAX_METRIC_REQUESTS", 3):
            with self.assertRaises(ValueError):
                telemetry._update_metric_state(state, [])
        state = {"requests": 399, "series": [], "finalized": False}
        self.assertEqual(telemetry._update_metric_state(state, [])["requests"], 400)
        with self.assertRaises(ValueError):
            telemetry._update_metric_state({**state, "requests": 400}, [])
        series = [{"key": str(number), "start": 0, "end": 0,
                   "count": 0, "source": "main", "type": "input"}
                  for number in range(128)]
        self.assertEqual(len(telemetry._update_metric_state(
            {"requests": 0, "series": series}, [])["series"]), 128)
        with self.assertRaises(ValueError):
            telemetry._update_metric_state({"requests": 0, "series": series},
                                           [{"key": "new", "start": 0, "end": 0,
                                             "count": 0, "source": "main", "type": "input"}])

    def test_metric_shape_boundaries(self):
        segment, _, port = self._receiver()
        native_hash = telemetry.digest("native-one")
        zero = metric_payload(count=0)
        self.assertEqual(telemetry._parse_token_metrics(zero, native_hash)[0]["count"], 0)
        self.assertEqual(telemetry._parse_token_metrics({"resourceMetrics": []}, native_hash), [])
        invalid_values = {
            "both": 2.0, "neither": None, "fraction": 2.5,
            "negative": -1.0, "oversize": 1000000000001.0,
            "boolean": True, "string": "2", "nan": float("nan"),
            "infinity": float("inf"), "null": None,
        }
        for changed, value in invalid_values.items():
            with self.subTest(changed=changed):
                invalid = metric_payload()
                point = token_point(invalid)
                if changed != "both":
                    del point["asInt"]
                if changed != "neither":
                    point["asDouble"] = value
                with self.assertRaises(ValueError):
                    telemetry._parse_token_metrics(invalid, native_hash)
        rounded = metric_payload()
        del token_point(rounded)["asInt"]
        token_point(rounded)["asDouble"] = 2.0
        raw = json.dumps(rounded).replace('"asDouble": 2.0',
                                          '"asDouble": 2.0000000000000001')
        self.assertIn('"asDouble": 2.0000000000000001', raw)
        rounded_request = urllib.request.Request(
            f"http://127.0.0.1:{port}/v1/metrics", data=raw.encode(),
            headers={"Content-Type": "application/json"})
        with telemetry.NO_PROXY.open(rounded_request, timeout=2) as response:
            self.assertEqual(response.status, 200)
        self.assertEqual(telemetry.read_json(segment / "metrics.json")["series"][0]["count"], 2)
        rejected = metric_payload()
        del token_point(rejected)["asInt"]
        token_point(rejected)["asDouble"] = 2.5
        with self.assertRaises(urllib.error.HTTPError) as error:
            self._post(port, "/v1/metrics", rejected)
        self.assertEqual(error.exception.code, 400)
        error.exception.close()
        self.assertTrue(telemetry.read_json(segment / "counts.json")["incomplete"])
        for changed in ("missing-type", "duplicate-type", "missing-source", "duplicate-source",
                        "missing-session", "duplicate-session", "wrong-session", "duplicate-extra",
                        "duplicate-resource", "duplicate-scope", "unknown-type", "unknown-source",
                        "start-after-end", "large-time",
                        "malformed-sum", "malformed-root"):
            with self.subTest(changed=changed):
                payload = metric_payload()
                if changed == "malformed-root":
                    payload = {"resourceMetrics": {}}
                else:
                    metric_sum = payload["resourceMetrics"][0]["scopeMetrics"][0]["metrics"][0]["sum"]
                    point = metric_sum["dataPoints"][0]
                    attrs = point["attributes"]
                    if changed.startswith("missing-"):
                        attrs[:] = [a for a in attrs if a["key"] != changed[8:].replace("source", "query_source").replace("session", "session.id")]
                    elif changed == "duplicate-resource":
                        resource_attrs = payload["resourceMetrics"][0]["resource"]["attributes"]
                        resource_attrs.append(resource_attrs[0].copy())
                    elif changed == "duplicate-scope":
                        payload["resourceMetrics"][0]["scopeMetrics"][0]["scope"]["attributes"] = [
                            {"key": "private", "value": {"stringValue": "x"}},
                            {"key": "private", "value": {"stringValue": "y"}},
                        ]
                    elif changed.startswith("duplicate-"):
                        key = changed[10:].replace("source", "query_source").replace("session", "session.id")
                        if key == "extra":
                            attrs.extend([{"key": "extra", "value": {"stringValue": "x"}}] * 2)
                        else:
                            attrs.append(next(a.copy() for a in attrs if a["key"] == key))
                    elif changed == "wrong-session":
                        attrs[2]["value"]["stringValue"] = "wrong"
                    elif changed == "unknown-type":
                        attrs[0]["value"]["stringValue"] = "other"
                    elif changed == "unknown-source":
                        attrs[1]["value"]["stringValue"] = "other"
                    elif changed == "start-after-end":
                        point["startTimeUnixNano"] = "201"
                    elif changed == "large-time":
                        point["timeUnixNano"] = str(10**21 + 1)
                    elif changed == "malformed-sum":
                        metric_sum["dataPoints"] = {}
                with self.assertRaises(ValueError):
                    telemetry._parse_token_metrics(payload, native_hash)
        boundary = metric_payload(count=0, start=0, end=0)
        boundary["resourceMetrics"][0]["scopeMetrics"][0]["metrics"][0]["sum"][
            "aggregationTemporality"] = "AGGREGATION_TEMPORALITY_CUMULATIVE"
        self.assertEqual(telemetry._parse_token_metrics(boundary, native_hash)[0]["end"], 0)
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
        connection.request("POST", "/v1/metrics", body=b"",
                           headers={"Content-Length": str(telemetry.MAX_REQUEST_BYTES + 1)})
        self.assertEqual(connection.getresponse().status, 400)
        connection.close()
        self.assertTrue(telemetry.read_json(segment / "counts.json")["incomplete"])

    def test_cross_segment_cumulative_baselines(self):
        native_hash = telemetry.digest("native-one")
        first = {"requests": 1, "series": telemetry._parse_token_metrics(
            metric_payload(count=4, end=200), native_hash), "finalized": True}
        second = {"requests": 1, "series": telemetry._parse_token_metrics(
            metric_payload(count=7, end=300), native_hash), "finalized": False}
        self.assertEqual(telemetry._metric_contributions(second, first)[("main", "input")]["tokens"], 3)
        reset = {**second, "series": telemetry._parse_token_metrics(
            metric_payload(count=3, start=250, end=300), native_hash)}
        self.assertEqual(telemetry._metric_contributions(reset, first)[("main", "input")]["tokens"], 3)
        overlap = {**second, "series": telemetry._parse_token_metrics(
            metric_payload(count=3, start=150, end=300), native_hash)}
        with self.assertRaises(ValueError):
            telemetry._metric_contributions(overlap, first)
        backwards = {**second, "series": telemetry._parse_token_metrics(
            metric_payload(count=3, end=300), native_hash)}
        with self.assertRaises(ValueError):
            telemetry._metric_contributions(backwards, first)
        with self.assertRaises(ValueError):
            telemetry._metric_contributions(second, {**first, "finalized": False})

    def test_grouped_minimum_timestamp(self):
        native_hash = telemetry.digest("native-one")
        first = telemetry._parse_token_metrics(metric_payload(count=4, end=100), native_hash)[0]
        second = telemetry._parse_token_metrics(metric_payload(count=3, end=200), native_hash)[0]
        second["key"] = "different"
        groups = telemetry._metric_contributions({"series": [first, second]}, None)
        self.assertEqual(groups[("main", "input")], {"tokens": 7, "end": 100})
        self.assertFalse(all(group["end"] >= 150 for group in groups.values()))
        first["end"] = 160
        self.assertEqual(telemetry._metric_contributions(
            {"series": [first, second]}, None)[("main", "input")]["end"], 160)

    def test_final_metric_drain_bound(self):
        _, segment, _, receipt = self._session()
        counts = {"trace_rows": 1, "log_rows": 0, "token_metric_rows": 0,
                  "model_span_end": 100, "batches": 0, "bytes": 0, "incomplete": False}
        clock = [0.0]
        server = SimpleNamespace(metrics={"requests": 0, "series": [], "finalized": False},
                                 last_change=0.0)

        def receive_late_metric():
            clock[0] += 0.25
            if clock[0] >= 4 and not server.metrics["series"]:
                server.metrics["series"] = telemetry._parse_token_metrics(
                    metric_payload(count=4, end=110), receipt["session_sha256"])
                server.last_change = clock[0]

        server.handle_request = receive_late_metric
        with mock.patch.object(telemetry.time, "monotonic", side_effect=lambda: clock[0]):
            self.assertTrue(telemetry._await_final_metrics(
                server, segment, receipt, counts, None, 15))
        self.assertGreaterEqual(clock[0], 6)
        self.assertLess(clock[0], 15)
        self.assertEqual(counts["token_metric_rows"], 1)
        self.assertTrue((segment / "batches" / "00000000.json").exists())

        no_metric = SimpleNamespace(metrics={"requests": 0, "series": [], "finalized": False},
                                    last_change=0.0)
        missing_counts = {"trace_rows": 1, "log_rows": 0, "token_metric_rows": 0,
                          "model_span_end": 100, "batches": 0, "bytes": 0,
                          "incomplete": False}
        clock[0] = 0

        def advance_without_fresh_metric():
            clock[0] += 0.25
            if clock[0] >= 5:
                missing_counts["model_span_end"] = 120
            if clock[0] >= 14 and not no_metric.metrics["series"]:
                no_metric.metrics["series"] = telemetry._parse_token_metrics(
                    metric_payload(count=4, end=130), receipt["session_sha256"])
                no_metric.last_change = clock[0]

        no_metric.handle_request = advance_without_fresh_metric
        with mock.patch.object(telemetry.time, "monotonic", side_effect=lambda: clock[0]):
            self.assertFalse(telemetry._await_final_metrics(
                no_metric, segment, receipt, missing_counts, None, 15))
        self.assertEqual(clock[0], 15)
        missing_counts["incomplete"] = True
        self.assertEqual(missing_counts["token_metric_rows"], 0)
        self.assertTrue(missing_counts["incomplete"])

        clock[0] = 14.9
        expired = SimpleNamespace(metrics={"requests": 0, "series": [], "finalized": False},
                                  last_change=14.9)

        def receive_after_deadline():
            clock[0] = 15.1
            expired.metrics["series"] = telemetry._parse_token_metrics(
                metric_payload(count=4, end=130), receipt["session_sha256"])

        expired.handle_request = receive_after_deadline
        with mock.patch.object(telemetry.time, "monotonic", side_effect=lambda: clock[0]):
            self.assertFalse(telemetry._await_final_metrics(
                expired, segment, receipt, missing_counts, None, 15))
        self.assertEqual(missing_counts["token_metric_rows"], 0)

    def test_first_finish_fixes_close_deadline(self):
        _, segment, _, receipt = self._session()
        telemetry.write_json(segment / "forward-status.json", {
            "run_id": receipt["run_id"], "project_id": PROJECT,
            "project_verified": True, "sent_batches": 0, "failed": False,
        })
        (segment / "receiver-closed").write_text("closed", encoding="ascii")
        (segment / "forwarder-closed").write_text("closed", encoding="ascii")
        with mock.patch.object(telemetry.time, "monotonic", return_value=10):
            self.assertEqual(telemetry.finish()["status"], "drained")
        with mock.patch.object(telemetry.time, "monotonic", return_value=20):
            self.assertEqual(telemetry.finish()["status"], "drained")
        self.assertEqual((segment / "stop-request").read_text(encoding="ascii"), "10")
        self.assertFalse(list(segment.glob("stop-request.tmp-*")))

    def test_metric_close_spool_and_receipt(self):
        session, segment, manifest, receipt = self._session()
        with socket.socket() as reserved:
            reserved.bind(("127.0.0.1", 0))
            port = reserved.getsockname()[1]
        posted = []

        def deliver(request, timeout):
            if request.full_url.endswith("/v1/project/" + PROJECT):
                return Response(200, {"id": PROJECT, "name": telemetry.PROJECT_NAME})
            posted.append((request.full_url, json.loads(request.data)))
            return Response(200, {})

        with mock.patch.object(telemetry, "QUIET_SECONDS", 0.25), \
                mock.patch.object(telemetry, "QUIET_LIMIT_SECONDS", 2), \
                mock.patch.object(telemetry.REMOTE, "open", side_effect=deliver):
            receiver = threading.Thread(target=telemetry.serve, args=(segment, port), daemon=True)
            receiver.start()
            for _ in range(100):
                try:
                    with socket.create_connection(("127.0.0.1", port), timeout=0.1):
                        break
                except OSError:
                    time.sleep(0.01)
            else:
                self.fail("receiver did not start")
            forwarder = threading.Thread(target=telemetry.forward, args=(segment,), daemon=True)
            forwarder.start()
            with self._post(port, "/v1/traces", trace_payload(native_span())) as response:
                self.assertEqual(response.status, 200)
            for source, kind, count in (("main", "input", 4), ("subagent", "output", 8)):
                with self._post(port, "/v1/metrics", metric_payload(
                        count=count, source=source, kind=kind, end=210)) as response:
                    self.assertEqual(response.status, 200)
            # The receiver reads this file as soon as it exists, so publish it atomically.
            telemetry._request_stop(segment)
            receiver.join(timeout=4)
            forwarder.join(timeout=4)
        self.assertFalse(receiver.is_alive())
        self.assertFalse(forwarder.is_alive())
        self.assertTrue((segment / "receiver-closed").exists())
        self.assertTrue((segment / "forwarder-closed").exists())
        batches = sorted((segment / "batches").glob("*.json"))
        self.assertEqual([telemetry.read_json(file)["signal"] for file in batches],
                         ["traces", "logs"])
        self.assertLessEqual(batches[1].stat().st_mtime_ns,
                             (segment / "receiver-closed").stat().st_mtime_ns)
        self.assertEqual([url.rsplit("/", 1)[-1] for url, _ in posted], ["traces", "logs"])
        records = posted[1][1]["resourceLogs"][0]["scopeLogs"][0]["logRecords"]
        self.assertEqual(len(records), 2)
        self.assertEqual({record["body"]["stringValue"] for record in records},
                         {"factory.token.usage"})
        counts = telemetry.read_json(segment / "counts.json")
        self.assertEqual((counts["trace_rows"], counts["log_rows"],
                          counts["token_metric_rows"], counts["batches"]), (1, 2, 2, 2))
        local = telemetry._receipt_data(manifest, session, "clear")
        self.assertEqual((local["status"], local["token_metric_rows"],
                          local["pending_batches"], local["complete_local"]),
                         ("drained", 2, 0, True))
        self.assertNotIn("complete_session", local)

        with tempfile.TemporaryDirectory() as failed_home, mock.patch.dict(os.environ, {
                "HOME": failed_home}):
            failed_session, failed_segment, failed_manifest, failed_receipt = self._session()
            failed_counts = telemetry.read_json(failed_segment / "counts.json")
            failed_counts["token_metric_rows"] = 0
            telemetry._spool_final_metrics(failed_segment, failed_receipt, failed_counts,
                                           {"requests": 1, "series": [], "finalized": False},
                                           {("main", "input"): {"tokens": 4, "end": 210}})
            (failed_segment / "receiver-closed").write_text("closed", encoding="ascii")

            def reject(request, timeout):
                if request.full_url.endswith("/v1/project/" + PROJECT):
                    return Response(200, {"id": PROJECT, "name": telemetry.PROJECT_NAME})
                return Response(500, {})

            with mock.patch.object(telemetry.REMOTE, "open", side_effect=reject):
                telemetry.forward(failed_segment)
            incomplete = telemetry._receipt_data(failed_manifest, failed_session, "clear")
            self.assertEqual((incomplete["reason"], incomplete["complete_local"]),
                             ("forwarding_failed", False))
            self.assertNotIn("complete_session", incomplete)

    def test_metric_log_batch_shape(self):
        segment, receipt, _ = self._receiver()
        counts = telemetry.read_json(segment / "counts.json")
        state = {"requests": 1, "series": [
            *telemetry._parse_token_metrics(metric_payload(count=4), receipt["session_sha256"]),
            *telemetry._parse_token_metrics(metric_payload(count=8, source="subagent", kind="output"),
                                           receipt["session_sha256"]),
        ], "finalized": False}
        groups = telemetry._metric_contributions(state, None)
        telemetry._spool_final_metrics(segment, receipt, counts, state, groups)
        self.assertEqual((counts["token_metric_rows"], counts["log_rows"], counts["batches"]), (2, 2, 1))
        batch = telemetry.read_json(segment / "batches" / "00000000.json")
        records = batch["payload"]["resourceLogs"][0]["scopeLogs"][0]["logRecords"]
        self.assertEqual(len(records), 2)
        for record in records:
            self.assertEqual(record["body"], {"stringValue": "factory.token.usage"})
            self.assertNotIn("traceId", record)
            self.assertNotIn("spanId", record)
            self.assertEqual(len(record["attributes"]), 7)
        self.assertNotIn("private-project-name", json.dumps(batch))
        self.assertTrue(telemetry.read_json(segment / "metrics.json")["finalized"])

    def test_opt_in_and_startup_scope(self):
        for marker, remote, source in (
            ("", "true", "startup"), ("0", "true", "startup"),
            ("2", "true", "startup"), ("1", "false", "startup"),
            ("1", "true", "clear"),
        ):
            with self.subTest(marker=marker, remote=remote, source=source):
                with mock.patch.dict(os.environ, {
                    "FACTORY_TELEMETRY_CAPTURE": marker,
                    "CLAUDE_CODE_REMOTE": remote,
                }), self._input(source), mock.patch.object(telemetry, "health") as probe:
                    self.assertEqual(telemetry.start(), 0)
                    probe.assert_not_called()
                self.assertFalse(telemetry.state_base().exists())

        def start_segment(path, manifest, segment):
            self.assertEqual(segment, 1)
            self.assertEqual(manifest["session_sha256"], telemetry.digest("native-one"))

        with self._input(), mock.patch.object(telemetry, "health", return_value=None), \
                mock.patch.object(telemetry, "boot_digest", return_value="boot-one"), \
                mock.patch.object(telemetry.subprocess, "check_output", return_value=SOURCE), \
                mock.patch.object(telemetry, "start_server", side_effect=start_segment) as launch:
            self.assertEqual(telemetry.start(), 0)
            launch.assert_called_once()
        self.assertEqual(telemetry.read_json(telemetry.state_dir() / "session.json")["segment"], 1)

    def test_detached_loopback_start(self):
        session, _, manifest, _ = self._session()
        with socket.socket() as candidate:
            candidate.bind(("127.0.0.1", 0))
            free_port = candidate.getsockname()[1]
        original_popen = subprocess.Popen
        receiver = []
        forwarded = []

        def launch(argv, **kwargs):
            if argv[2] == "serve":
                process = original_popen(argv, **kwargs)
                receiver.append(process)
                return process
            forwarded.append(argv)
            return SimpleNamespace(pid=44444)

        with mock.patch.object(telemetry, "PORT", free_port), \
                mock.patch.object(telemetry.subprocess, "Popen", side_effect=launch):
            try:
                receipt = telemetry.start_server(session, manifest, 2)
                self.assertEqual(receipt["segment"], 2)
                self.assertEqual(receipt["receiver_pid"], receiver[0].pid)
                self.assertEqual(len(forwarded), 1)
                self.assertEqual(forwarded[0][2], "forward")
                self.assertEqual(telemetry.health(receipt["nonce"]), {
                    "run_id": receipt["run_id"], "pid": receiver[0].pid,
                })
            finally:
                for process in receiver:
                    (telemetry.segment_path(session, 2) / "stop-request").write_text("stop")
                    try:
                        process.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        process.terminate()
                        process.wait(timeout=3)
        self.assertTrue((telemetry.segment_path(session, 2) / "receiver-closed").exists())

    def test_resume_requires_same_session_and_limits_restart(self):
        _, segment, _, receipt = self._session()
        telemetry.write_json(segment / "counts.json", {"batches": 1, "incomplete": False})
        telemetry.write_json(segment / "forward-status.json", {
            "run_id": receipt["run_id"], "project_id": PROJECT,
            "project_verified": True, "sent_batches": 1, "failed": False,
        })
        (segment / "batches" / "00000000.json").write_text("retained sanitized fixture")
        with self._input(source="resume"), mock.patch.object(telemetry, "health", return_value={
            "run_id": receipt["run_id"], "pid": 200,
        }), mock.patch.object(telemetry, "boot_digest", return_value="boot-one"), \
                mock.patch.object(telemetry, "start_server") as launch:
            self.assertEqual(telemetry.start(), 0)
            launch.assert_not_called()
        def start_second(path, manifest, number):
            self.assertEqual(number, 2)
            second = telemetry.segment_path(path, number)
            telemetry.secure_dir(second)
            telemetry.secure_dir(second / "batches")
            next_receipt = dict(receipt, run_id=telemetry.TASK + "-" + "e" * 32,
                                segment=number, boot_digest="boot-two")
            telemetry.write_json(second / "segment.json", next_receipt)
            telemetry.write_json(second / "counts.json", {
                "trace_rows": 0, "log_rows": 0, "batches": 0,
                "bytes": 0, "incomplete": False,
            })
        with self._input(source="resume"), mock.patch.object(telemetry, "health", return_value=None), \
                mock.patch.object(telemetry, "boot_digest", return_value="boot-two"), \
                mock.patch.object(telemetry, "start_server", side_effect=start_second) as launch:
            self.assertEqual(telemetry.start(), 0)
            self.assertEqual(launch.call_args.args[2], 2)
        self.assertEqual((segment / "batches" / "00000000.json").read_text(), "retained sanitized fixture")
        self.assertEqual(telemetry.read_json(telemetry.state_dir() / "session.json")["segment"], 2)
        with self._input(source="resume"), mock.patch.object(telemetry, "health", return_value=None), \
                mock.patch.object(telemetry, "boot_digest", return_value="boot-three"), \
                mock.patch.object(telemetry, "start_server") as launch:
            with self.assertRaisesRegex(telemetry.CaptureError, "listener_unavailable"):
                telemetry.start()
            launch.assert_not_called()
        with self._input(source="resume", session_id="native-other"), \
                mock.patch.object(telemetry, "boot_digest", return_value="boot-two"):
            with self.assertRaisesRegex(telemetry.CaptureError, "scope_mismatch"):
                telemetry.start()
        with self.assertRaisesRegex(telemetry.CaptureError, "scope_mismatch"):
            telemetry.status()

        for incomplete_source in ("missing_counts", "missing_forward", "failed_forward"):
            with self.subTest(source=incomplete_source), tempfile.TemporaryDirectory() as other_home, \
                    mock.patch.dict(os.environ, {"HOME": other_home}):
                _, old_segment, _, old_receipt = self._session()
                if incomplete_source == "missing_counts":
                    (old_segment / "counts.json").unlink()
                if incomplete_source != "missing_forward":
                    telemetry.write_json(old_segment / "forward-status.json", {
                        "run_id": old_receipt["run_id"], "project_id": PROJECT,
                        "project_verified": True, "sent_batches": 0,
                        "failed": incomplete_source == "failed_forward",
                    })
                def second_segment(path, manifest, number):
                    second = telemetry.segment_path(path, number)
                    telemetry.secure_dir(second)
                    telemetry.secure_dir(second / "batches")
                    telemetry.write_json(second / "segment.json", dict(
                        old_receipt, run_id=telemetry.TASK + "-" + "e" * 32,
                        segment=number, boot_digest="boot-two"))
                with self._input(source="resume"), mock.patch.object(telemetry, "health", return_value=None), \
                        mock.patch.object(telemetry, "boot_digest", return_value="boot-two"), \
                        mock.patch.object(telemetry, "start_server", side_effect=second_segment):
                    self.assertEqual(telemetry.start(), 0)
                self.assertTrue(telemetry.read_json(telemetry.state_dir() / "session.json")
                                ["previous_incomplete"])
                with self.assertRaisesRegex(telemetry.CaptureError, "forwarding_failed"):
                    telemetry.status()

    def test_existing_trace_log_contract_preserved(self):
        segment, receipt, port = self._receiver()
        with self._post(port, "/v1/traces", trace_payload(native_span(), native_span("unknown"))) as response:
            self.assertEqual(response.status, 200)
        with self._post(port, "/v1/logs", log_payload()) as response:
            self.assertEqual(response.status, 200)
        with self._post(port, "/v1/logs", log_payload("other")) as response:
            self.assertEqual(response.status, 200)
        with self.assertRaises(urllib.error.HTTPError) as bad_route:
            self._post(port, "/v1/metrics", {})
        self.assertEqual(bad_route.exception.code, 400)
        bad_route.exception.close()
        with self.assertRaises(urllib.error.HTTPError) as unknown_route:
            self._post(port, "/v1/unknown", {})
        self.assertEqual(unknown_route.exception.code, 404)
        unknown_route.exception.close()
        request = urllib.request.Request(f"http://127.0.0.1:{port}/v1/traces", data=b"{bad")
        with self.assertRaises(urllib.error.HTTPError) as bad_json:
            telemetry.NO_PROXY.open(request, timeout=2)
        self.assertEqual(bad_json.exception.code, 400)
        bad_json.exception.close()
        batches = sorted((segment / "batches").glob("*.json"))
        self.assertEqual(len(batches), 2)
        wire = "".join(path.read_text() for path in batches)
        for secret in ("private-prompt-marker", "private-output-marker", "private-path-marker",
                       "private-resource-marker", "private-log-marker", "private-event-marker", "cost"):
            self.assertNotIn(secret, wire)
        self.assertIn('"intValue":"101"', wire)
        self.assertIn('"intValue":"17"', wire)
        self.assertIn(PARENT, wire)
        self.assertIn('"stringValue":"claude_code.api_request"', wire)
        self.assertIn(receipt["run_id"], wire)
        self.assertIn("com.anthropic.claude_code.events", wire)
        self.assertEqual((segment / "counts.json").stat().st_mode & 0o777, 0o600)
        for context, parent_name, safe_source in (
                ("interaction", "claude_code.interaction", "repl_main_thread"),
                ("tool", "claude_code.tool", "agent.builtin.general-purpose"),
                ("standalone", "claude_code.interaction", "agent.custom")):
            with self.subTest(context=context, source=safe_source):
                parent = native_span(parent_name)
                parent["spanId"] = "d" * 16
                child = native_span()
                child["parentSpanId"] = parent["spanId"]
                for attr in child["attributes"]:
                    if attr["key"] == "llm_request.context":
                        attr["value"]["stringValue"] = context
                child["attributes"].append({"key": "query_source_safe", "value": {
                    "stringValue": safe_source}})
                projection, _ = telemetry.sanitize(
                    trace_payload(parent, child), "traces", receipt["run_id"])
                spans = projection["resourceSpans"][0]["scopeSpans"][0]["spans"]
                self.assertEqual(spans[1]["parentSpanId"], parent["spanId"])
                attrs = {a["key"]: a["value"] for a in spans[1]["attributes"]}
                self.assertEqual(attrs["llm_request.context"]["stringValue"], context)
                self.assertEqual(attrs["query_source_safe"]["stringValue"], safe_source)
                child["attributes"][-1]["value"]["stringValue"] = "agent.custom.user-named-secret"
                redacted, _ = telemetry.sanitize(trace_payload(parent, child), "traces", receipt["run_id"])
                self.assertNotIn("user-named-secret", json.dumps(redacted))

    def test_bounded_query_source_projection(self):
        sources = (
            "sdk", "generate_session_title", "repl_main_thread",
            "agent.builtin.general-purpose", "agent.custom", "prompt_suggestion",
            "auto_mode", "agent_classifier", "agent_summary",
        )
        for source in sources:
            with self.subTest(source=source):
                parent = native_span("claude_code.interaction")
                parent["spanId"] = "d" * 16
                child = native_span()
                child["parentSpanId"] = parent["spanId"]
                child["attributes"].append({"key": "query_source_safe", "value": {
                    "stringValue": source}})
                projected, kept = telemetry.sanitize(
                    trace_payload(parent, child), "traces", "factory-test-run")
                spans = projected["resourceSpans"][0]["scopeSpans"][0]["spans"]
                self.assertEqual(kept, 2)
                self.assertEqual(spans[1]["traceId"], child["traceId"])
                self.assertEqual(spans[1]["spanId"], child["spanId"])
                self.assertEqual(spans[1]["parentSpanId"], parent["spanId"])
                attributes = {a["key"]: a["value"] for a in spans[1]["attributes"]}
                self.assertEqual(attributes["query_source_safe"], {"stringValue": source})
                self.assertEqual(attributes["factory.query_source_state"], {
                    "stringValue": "preserved"})
                self.assertEqual(attributes["input_tokens"], {"intValue": "101"})
                self.assertEqual(attributes["output_tokens"], {"intValue": "17"})
                self.assertNotIn("factory.query_source_state", {
                    a["key"] for a in spans[0]["attributes"]})

    def test_query_source_projection_states(self):
        cases = (
            ("absent", (), "absent"),
            ("unlisted", ("future.safe-label",), "rejected"),
            ("named_agent", ("agent.custom.user-named-secret",), "rejected"),
            ("empty", ("",), "rejected"),
            ("too_long", ("x" * 257,), "rejected"),
            ("space", ("agent custom",), "rejected"),
            ("slash", ("agent/custom",), "rejected"),
            ("non_ascii", ("agent.cust" + chr(243) + "m",), "rejected"),
            ("non_string", (17,), "rejected"),
            ("duplicate", ("sdk", "auto_mode"), "rejected"),
            ("duplicate_identical", ("sdk", "sdk"), "rejected"),
        )
        for label, values, expected_state in cases:
            with self.subTest(case=label):
                span = native_span()
                span["attributes"].extend({"key": "query_source_safe", "value": {
                    "stringValue": value} if isinstance(value, str) else {"intValue": value}}
                    for value in values)
                projected, kept = telemetry.sanitize(
                    trace_payload(span), "traces", "factory-test-run")
                self.assertEqual(kept, 1)
                forwarded = projected["resourceSpans"][0]["scopeSpans"][0]["spans"][0]
                attributes = {a["key"]: a["value"] for a in forwarded["attributes"]}
                self.assertEqual(attributes["factory.query_source_state"], {
                    "stringValue": expected_state})
                self.assertNotIn("query_source_safe", attributes)
                if expected_state == "rejected":
                    wire = json.dumps(projected)
                    for value in values:
                        if isinstance(value, str) and value:
                            self.assertNotIn(value, wire)

        tool = native_span("claude_code.tool")
        tool["attributes"].append({"key": "query_source_safe", "value": {
            "stringValue": "sdk"}})
        projected_tool, _ = telemetry.sanitize(
            trace_payload(tool), "traces", "factory-test-run")
        tool_attrs = projected_tool["resourceSpans"][0]["scopeSpans"][0]["spans"][0]["attributes"]
        tool_values = {a["key"]: a["value"] for a in tool_attrs}
        self.assertNotIn("factory.query_source_state", tool_values)
        self.assertEqual(tool_values["query_source_safe"], {"stringValue": "sdk"})
        projected_log, _ = telemetry.sanitize(log_payload(), "logs", "factory-test-run")
        log_attrs = projected_log["resourceLogs"][0]["scopeLogs"][0]["logRecords"][0]["attributes"]
        log_values = {a["key"]: a["value"] for a in log_attrs}
        self.assertNotIn("factory.query_source_state", log_values)
        self.assertEqual(log_values["event.name"], {"stringValue": "api_request"})

    def test_projection_does_not_change_usage_or_log_admission(self):
        for label, values, state in (
                ("absent", (), "absent"),
                ("preserved", ("auto_mode",), "preserved"),
                ("rejected", ("agent.custom.user-named-secret",), "rejected")):
            with self.subTest(case=label):
                span = native_span(input_tokens=101)
                span["attributes"].extend({"key": "query_source_safe", "value": {
                    "stringValue": value}} for value in values)
                projected_spans, span_count = telemetry.sanitize(
                    trace_payload(span), "traces", "factory-test-run")
                projected_api_log, api_count = telemetry.sanitize(
                    log_payload(), "logs", "factory-test-run")
                projected_other_log, other_count = telemetry.sanitize(
                    log_payload("other"), "logs", "factory-test-run")
                self.assertEqual((span_count, api_count, other_count), (1, 1, 0))
                forwarded = projected_spans["resourceSpans"][0]["scopeSpans"][0]["spans"][0]
                attributes = {a["key"]: a["value"] for a in forwarded["attributes"]}
                self.assertEqual(attributes["factory.query_source_state"], {
                    "stringValue": state})
                self.assertEqual(attributes["input_tokens"], {"intValue": "101"})
                self.assertEqual(attributes["output_tokens"], {"intValue": "17"})
                self.assertEqual(len(projected_api_log["resourceLogs"][0]
                                     ["scopeLogs"][0]["logRecords"]), 1)
                self.assertEqual(projected_other_log["resourceLogs"][0]["scopeLogs"], [])

    def test_startup_binds_forwarding_to_project_and_run(self):
        segment, receipt, port = self._receiver()
        with self._post(port, "/v1/traces", trace_payload(native_span())) as response:
            self.assertEqual(response.status, 200)
        (segment / "receiver-closed").write_text("closed")
        sent = []

        def open_request(request, timeout):
            if request.full_url.endswith("/v1/project/" + PROJECT):
                return Response(200, {"id": PROJECT, "name": telemetry.PROJECT_NAME})
            sent.append(request)
            return Response(204)

        with mock.patch.object(telemetry.REMOTE, "open", side_effect=open_request):
            telemetry.forward(segment)
        self.assertEqual(len(sent), 1)
        self.assertEqual(sent[0].full_url, telemetry.API_ORIGIN + "/otel/v1/traces")
        self.assertEqual(sent[0].get_header("X-bt-parent"), "project_id:" + PROJECT)
        self.assertNotIn(b"private-prompt-marker", sent[0].data)
        self.assertEqual(telemetry.read_json(segment / "forward-status.json")["sent_batches"], 1)
        with mock.patch.object(telemetry, "health", return_value={
            "run_id": receipt["run_id"], "pid": 200,
        }), mock.patch.object(telemetry, "alive", return_value=True):
            ready = telemetry.status()
        self.assertEqual(set(ready), {"status", "task_id", "run_id", "session_sha256",
                                      "hosted_session_sha256", "source_commit", "segment",
                                      "listener_ready", "project_verified"})
        self.assertEqual(ready["run_id"], receipt["run_id"])
        self.assertTrue(ready["project_verified"])
        with mock.patch.object(telemetry, "health", return_value=None), \
                mock.patch.object(telemetry.subprocess, "Popen") as launch:
            with self.assertRaisesRegex(telemetry.CaptureError, "listener_unavailable"):
                telemetry.status()
            launch.assert_not_called()
        self.assertIsNone(telemetry.NoRedirect().redirect_request(None, None, 302, "", {}, "https://other"))
        for result in ({"id": PROJECT, "name": "wrong"}, {"id": "wrong", "name": telemetry.PROJECT_NAME}):
            (segment / "forwarder-closed").unlink(missing_ok=True)
            with mock.patch.object(telemetry.REMOTE, "open", return_value=Response(200, result)):
                telemetry.forward(segment)
            with mock.patch.object(telemetry, "health", return_value={
                "run_id": receipt["run_id"], "pid": 200,
            }), mock.patch.object(telemetry, "alive", return_value=True):
                with self.assertRaisesRegex(telemetry.CaptureError, "project_unverified"):
                    telemetry.status()
        redirect = urllib.error.HTTPError(telemetry.API_ORIGIN, 302, "redirect", {}, None)
        with mock.patch.object(telemetry.REMOTE, "open", side_effect=redirect):
            telemetry.forward(segment)
        redirect.close()
        with mock.patch.object(telemetry, "health", return_value={
            "run_id": receipt["run_id"], "pid": 200,
        }), mock.patch.object(telemetry, "alive", return_value=True):
            with self.assertRaisesRegex(telemetry.CaptureError, "project_unverified"):
                telemetry.status()
        def failed_delivery(request, timeout):
            if request.full_url.endswith("/v1/project/" + PROJECT):
                return Response(200, {"id": PROJECT, "name": telemetry.PROJECT_NAME})
            raise urllib.error.URLError("test failure")
        with mock.patch.object(telemetry.REMOTE, "open", side_effect=failed_delivery):
            telemetry.forward(segment)
        self.assertTrue(telemetry.read_json(segment / "forward-status.json")["failed"])
        with mock.patch.object(telemetry, "health", return_value={
            "run_id": receipt["run_id"], "pid": 200,
        }), mock.patch.object(telemetry, "alive", return_value=True):
            with self.assertRaisesRegex(telemetry.CaptureError, "forwarding_failed"):
                telemetry.status()
        (segment / "forwarder-closed").write_text("closed")
        for partial in ({"partialSuccess": {"rejectedSpans": "1"}},
                        {"partial_success": {"rejected_spans": "0", "error_message": "warning"}},
                        {"error": "rejected"},
                        "x" * (telemetry.MAX_RESPONSE_BYTES + 1)):
            with self.subTest(response_kind="oversized" if isinstance(partial, str) else next(iter(partial))):
                post_requests = []
                def partial_delivery(request, timeout):
                    if request.full_url.endswith("/v1/project/" + PROJECT):
                        return Response(200, {"id": PROJECT, "name": telemetry.PROJECT_NAME})
                    post_requests.append(request)
                    return Response(200, partial)
                with mock.patch.object(telemetry.REMOTE, "open", side_effect=partial_delivery):
                    telemetry.forward(segment)
                result = telemetry.read_json(segment / "forward-status.json")
                self.assertTrue(result["failed"])
                self.assertEqual(result["sent_batches"], 0)
                self.assertEqual(len(post_requests), 1)
                self.assertTrue((segment / "batches" / "00000000.json").exists())
                with self.assertRaisesRegex(telemetry.CaptureError, "drain_incomplete"):
                    telemetry.finish()
        def full_delivery(request, timeout):
            if request.full_url.endswith("/v1/project/" + PROJECT):
                return Response(200, {"id": PROJECT, "name": telemetry.PROJECT_NAME})
            return Response(200, {})
        with mock.patch.object(telemetry.REMOTE, "open", side_effect=full_delivery):
            telemetry.forward(segment)
        self.assertEqual(telemetry.read_json(segment / "forward-status.json")["sent_batches"], 1)

    def test_forwarder_drains_batch_written_during_previous_post(self):
        _, segment, _, receipt = self._session()
        batch = {"signal": "traces", "payload": {"resourceSpans": []}}
        telemetry.write_json(segment / "batches" / "00000000.json", batch)
        sent = []

        def deliver(request, timeout):
            if request.full_url.endswith("/v1/project/" + PROJECT):
                return Response(200, {"id": PROJECT, "name": telemetry.PROJECT_NAME})
            sent.append(request.full_url)
            if len(sent) == 1:
                telemetry.write_json(segment / "batches" / "00000001.json", batch)
                telemetry.write_json(segment / "counts.json", {
                    "trace_rows": 0, "log_rows": 0, "batches": 2,
                    "bytes": 0, "incomplete": False,
                })
                (segment / "receiver-closed").write_text("closed")
            return Response(200, {})

        with mock.patch.object(telemetry.REMOTE, "open", side_effect=deliver), \
                mock.patch.object(telemetry.time, "sleep"):
            telemetry.forward(segment)
        self.assertEqual(len(sent), 2)
        self.assertEqual(telemetry.read_json(segment / "forward-status.json")["sent_batches"], 2)
        self.assertTrue((segment / "forwarder-closed").exists())

    def test_capture_bounds_and_drain(self):
        segment, receipt, port = self._receiver()
        with mock.patch.object(telemetry, "MAX_RECORDS", 2):
            with self._post(port, "/v1/traces", trace_payload(native_span())) as response:
                self.assertEqual(response.status, 200)
            with self._post(port, "/v1/logs", log_payload()) as response:
                self.assertEqual(response.status, 200)
            with self.assertRaises(urllib.error.HTTPError) as over:
                self._post(port, "/v1/traces", trace_payload(native_span()))
            self.assertEqual(over.exception.code, 400)
            over.exception.close()
        self.assertEqual(len(list((segment / "batches").glob("*.json"))), 2)
        self.assertTrue(telemetry.read_json(segment / "counts.json")["incomplete"])
        with self.assertRaisesRegex(telemetry.CaptureError, "forwarding_failed"):
            telemetry.status()
        telemetry.write_json(segment / "counts.json", {
            "trace_rows": 1, "log_rows": 1, "token_metric_rows": 0,
            "batches": 2, "bytes": 200,
            "incomplete": False,
        })
        telemetry.write_json(segment / "forward-status.json", {
            "run_id": receipt["run_id"], "project_id": PROJECT,
            "project_verified": True, "sent_batches": 1, "failed": False,
        })
        (segment / "receiver-closed").write_text("closed")
        (segment / "forwarder-closed").write_text("closed")
        with self.assertRaisesRegex(telemetry.CaptureError, "drain_incomplete"):
            telemetry.finish()
        forward = telemetry.read_json(segment / "forward-status.json")
        forward["sent_batches"] = 2
        telemetry.write_json(segment / "forward-status.json", forward)
        drained = telemetry.finish()
        self.assertEqual(set(drained), {"status", "task_id", "run_id", "session_sha256",
                                        "segment", "trace_rows", "log_rows",
                                        "token_metric_rows", "pending_batches"})
        self.assertEqual((drained["trace_rows"], drained["log_rows"], drained["pending_batches"]),
                         (1, 1, 0))
        for field, wrong in (("run_id", telemetry.TASK + "-" + "e" * 32),
                             ("project_id", "22222222-2222-4222-8222-222222222222")):
            with self.subTest(field=field):
                forward = telemetry.read_json(segment / "forward-status.json")
                correct = forward[field]
                forward[field] = wrong
                telemetry.write_json(segment / "forward-status.json", forward)
                with self.assertRaisesRegex(telemetry.CaptureError, "drain_incomplete"):
                    telemetry.finish()
                forward[field] = correct
                telemetry.write_json(segment / "forward-status.json", forward)
        counts = telemetry.read_json(segment / "counts.json")
        counts["batches"] = 1
        telemetry.write_json(segment / "counts.json", counts)
        with self.assertRaisesRegex(telemetry.CaptureError, "drain_incomplete"):
            telemetry.finish()

        with tempfile.TemporaryDirectory() as second_home, mock.patch.dict(os.environ, {
                "HOME": second_home}):
            second_segment, second_receipt, second_port = self._receiver()
            projected, _ = telemetry.sanitize(
                trace_payload(native_span()), "traces", second_receipt["run_id"])
            exact_size = len(json.dumps({"signal": "traces", "payload": projected},
                                        separators=(",", ":"), sort_keys=True).encode())
            with mock.patch.object(telemetry, "MAX_BYTES", exact_size):
                with self._post(second_port, "/v1/traces", trace_payload(native_span())) as response:
                    self.assertEqual(response.status, 200)
                with self.assertRaises(urllib.error.HTTPError) as over_bytes:
                    self._post(second_port, "/v1/traces", trace_payload(native_span()))
                self.assertEqual(over_bytes.exception.code, 400)
                over_bytes.exception.close()
            self.assertEqual(len(list((second_segment / "batches").glob("*.json"))), 1)

    def test_readback_acceptance_examples(self):
        guide = (SCRIPT.parents[2] / "docs" / "operations" / "factory-braintrust.md")
        text = guide.read_text(encoding="utf-8")
        examples = re.findall(r"factory-claude-cloud-[0-9a-f]{32}", text)
        self.assertEqual(len(examples), 2)
        self.assertNotEqual(examples[0], examples[1])
        self.assertIn("synthetic examples", text)
        for private_value in ("private-prompt-marker", "private-output-marker",
                              "Authorization:", "BRAINTRUST_API_KEY="):
            self.assertNotIn(private_value, text)
        self.assertNotRegex(text, r"(?<![A-Za-z0-9-])sk-[A-Za-z0-9]{10,}")
        self.assertEqual(telemetry.hosted_digest("session_example123"),
                         telemetry.hosted_digest("cse_example123"))
        self.assertNotEqual(telemetry.hosted_digest("session_example123"),
                            telemetry.hosted_digest("session_example124"))
        with self.assertRaisesRegex(telemetry.CaptureError, "invalid_config"):
            telemetry.hosted_digest("session_bad/path")
        _, segment, manifest, receipt = self._session()
        self.assertEqual(manifest["source_commit"], SOURCE)
        self.assertNotEqual(manifest["source_commit"], "b" * 40)
        self.assertNotEqual(receipt["run_id"], telemetry.TASK + "-" + "e" * 32)
        safe, _ = telemetry.sanitize(trace_payload(native_span()), "traces", receipt["run_id"])
        attrs = safe["resourceSpans"][0]["scopeSpans"][0]["spans"][0]["attributes"]
        self.assertEqual(next(a["value"]["stringValue"] for a in attrs
                              if a["key"] == "braintrust.metadata"),
                         json.dumps({"factory_task_id": telemetry.TASK, "native_model": "claude-test",
                                     "pilot_run_id": receipt["run_id"]}, separators=(",", ":"), sort_keys=True))
        unsafe = native_span()
        unsafe["attributes"].append({"key": "llm_request.context", "value": {
            "stringValue": "private-prompt-marker"}})
        projected, _ = telemetry.sanitize(trace_payload(unsafe), "traces", receipt["run_id"])
        self.assertNotIn("private-prompt-marker", json.dumps(projected))

    def test_lifecycle_opt_in_scope(self):
        event = {"session_id": "native-one", "reason": "clear"}
        for marker, remote in (("", "true"), ("0", "true"),
                               ("1", "false"), ("1", "")):
            for command in ("submit", "stop", "end"):
                with self.subTest(marker=marker, remote=remote, command=command), \
                        mock.patch.dict(os.environ, {
                            "FACTORY_TELEMETRY_CAPTURE": marker,
                            "CLAUDE_CODE_REMOTE": remote,
                        }), mock.patch.object(telemetry.REMOTE, "open") as network:
                    code, output, errors = self._command(command, event)
                    self.assertEqual((code, output, errors), (0, "", ""))
                    network.assert_not_called()
                    self.assertFalse(telemetry.state_base().exists())

    def test_lifecycle_markers_are_metadata_only(self):
        session, segment, _, receipt = self._session()
        private = {
            "prompt": "private-prompt-marker",
            "last_assistant_message": "private-output-marker",
            "transcript_path": "private-path-marker",
            "user_id": "private-user-marker",
            "tool_input": "private-tool-marker",
        }
        for command in ("submit", "submit", "stop"):
            code, output, errors = self._command(command, {
                "session_id": "native-one", **private,
            })
            self.assertEqual((code, output, errors), (0, "", ""))
        events = telemetry.read_json(session / "lifecycle.json")["events"]
        self.assertEqual([event["kind"] for event in events], ["submit", "submit", "stop"])
        self.assertEqual([event["sequence"] for event in events], [1, 2, 3])
        self.assertTrue(all(event["at_utc"] for event in events))

        code, output, errors = self._command("submit", {
            "session_id": "native-other", **private,
        })
        self.assertEqual(code, 1)
        self.assertIn("scope_mismatch", output + errors)
        self.assertEqual(telemetry.read_json(session / "lifecycle.json")["events"], events)

        projected, _ = telemetry.sanitize(
            trace_payload(native_span()), "traces", receipt["run_id"])
        telemetry.write_json(segment / "batches" / "00000000.json", {
            "signal": "traces", "payload": projected,
        })
        (segment / "receiver-closed").write_text("closed")
        posted = []

        def deliver(request, timeout):
            if request.data is not None:
                posted.append(request.data)
            if request.full_url.endswith("/v1/project/" + PROJECT):
                return Response(200, {"id": PROJECT, "name": telemetry.PROJECT_NAME})
            return Response(200, {})

        with mock.patch.object(telemetry.REMOTE, "open", side_effect=deliver):
            telemetry.forward(segment)
        self.assertEqual(len(posted), 1)
        persisted = b"".join(path.read_bytes() for path in session.rglob("*") if path.is_file())
        for value in private.values():
            with self.subTest(value=value):
                self.assertNotIn(value.encode(), persisted)
                self.assertNotIn(value.encode(), posted[0])
        telemetry.write_json(segment / "counts.json", {
            "trace_rows": 1, "log_rows": 0, "batches": 1,
            "bytes": len(posted[0]), "incomplete": False,
        })
        with mock.patch.object(telemetry, "_close_segment"):
            code, _, _ = self._command("end", {
                "session_id": "native-one", "reason": "clear", **private,
            })
        self.assertEqual(code, 0)
        local_receipt = telemetry.read_json(session / "receipt.json")
        self.assertEqual((local_receipt["submission_hook_events"],
                          local_receipt["stop_hook_events"]), (2, 1))
        self.assertNotIn("human_requests", local_receipt)
        for value in private.values():
            self.assertNotIn(value.encode(), (session / "receipt.json").read_bytes())

    def test_session_end_receipt_and_failures(self):
        segment, capture, port = self._receiver()
        session = segment.parent
        with self._post(port, "/v1/traces", trace_payload(native_span())) as response:
            self.assertEqual(response.status, 200)

        delivered = []
        posted = []

        def deliver(request, timeout):
            if request.full_url.endswith("/v1/project/" + PROJECT):
                return Response(200, {"id": PROJECT, "name": telemetry.PROJECT_NAME})
            posted.append(request.data)
            return Response(200, {})

        def delayed_batch_and_drain():
            time.sleep(1)
            with self._post(port, "/v1/logs", log_payload()) as response:
                delivered.append(response.status)
            deadline = time.monotonic() + 8
            while not (segment / "stop-request").exists() and time.monotonic() < deadline:
                time.sleep(0.02)
            if (segment / "stop-request").exists():
                (segment / "receiver-closed").write_text("closed")

        worker = threading.Thread(target=delayed_batch_and_drain, daemon=True)
        worker.start()
        forwarder = threading.Thread(target=telemetry.forward, args=(segment,), daemon=True)
        with mock.patch.object(telemetry.REMOTE, "open", side_effect=deliver), \
                mock.patch.object(telemetry, "health", return_value={
            "run_id": capture["run_id"], "pid": capture["receiver_pid"],
        }):
            forwarder.start()
            code, output, errors = self._command("end", {
                "session_id": "native-one", "reason": "clear",
            })
        worker.join(timeout=2)
        forwarder.join(timeout=2)
        self.assertFalse(worker.is_alive())
        self.assertFalse(forwarder.is_alive())
        self.assertEqual(delivered, [200])
        self.assertEqual(len(posted), 2)
        self.assertEqual((code, output, errors), (0, "", ""))
        self.assertEqual(len(list((segment / "batches").glob("*.json"))), 2)
        finished = telemetry.read_json(session / "receipt.json")
        self.assertEqual(set(finished), {
            "status", "reason", "session_sha256", "hosted_session_sha256",
            "source_commit", "segment_run_ids", "submission_hook_events",
            "stop_hook_events", "terminal_reason", "trace_rows", "log_rows",
            "token_metric_rows",
            "pending_batches", "complete_local",
        })
        self.assertEqual((finished["status"], finished["reason"],
                          finished["complete_local"], finished["terminal_reason"]),
                         ("drained", None, True, "clear"))
        self.assertEqual((finished["trace_rows"], finished["log_rows"],
                          finished["pending_batches"]), (1, 1, 0))
        self.assertEqual(finished["segment_run_ids"], [capture["run_id"]])
        code, output, errors = self._command("receipt")
        self.assertEqual((code, json.loads(output), errors), (0, finished, ""))

        for malformed in ("{", json.dumps({"reason": "clear"}),
                          json.dumps({"session_id": "native-one", "reason": "unknown"})):
            with self.subTest(malformed=malformed):
                code, output, errors = self._command("end", malformed)
                self.assertEqual(code, 1)
                self.assertIn("invalid_config", output + errors)
                self.assertEqual(telemetry.read_json(session / "receipt.json"), finished)

        with tempfile.TemporaryDirectory() as other_home, \
                mock.patch.dict(os.environ, {"HOME": other_home}):
            _, pending_segment, _, pending_capture = self._session()
            telemetry.write_json(pending_segment / "counts.json", {
                "trace_rows": 1, "log_rows": 0, "batches": 1,
                "bytes": 20, "incomplete": False,
            })
            telemetry.write_json(pending_segment / "forward-status.json", {
                "run_id": pending_capture["run_id"], "project_id": PROJECT,
                "project_verified": True, "sent_batches": 0, "failed": False,
            })
            with mock.patch.object(telemetry, "_close_segment"):
                code, output, errors = self._command("end", {
                    "session_id": "native-one", "reason": "clear",
                })
            self.assertEqual((code, output, errors), (0, "", ""))
            incomplete = telemetry.read_json(telemetry.state_dir() / "receipt.json")
            self.assertEqual((incomplete["status"], incomplete["reason"],
                              incomplete["complete_local"], incomplete["pending_batches"]),
                             ("incomplete", "drain_incomplete", False, 1))
            code, output, _ = self._command("receipt")
            self.assertEqual((code, json.loads(output)), (1, incomplete))
            (pending_segment / "counts.json").unlink()
            with mock.patch.object(telemetry, "_close_segment"):
                self._command("end", {"session_id": "native-one", "reason": "clear"})
            missing = telemetry.read_json(telemetry.state_dir() / "receipt.json")
            self.assertIsNone(missing["trace_rows"])
            self.assertIsNone(missing["log_rows"])
            self.assertIsNone(missing["pending_batches"])

        with tempfile.TemporaryDirectory() as other_home, \
                mock.patch.dict(os.environ, {"HOME": other_home}):
            _, manual_segment, _, manual_capture = self._session()
            telemetry.write_json(manual_segment / "forward-status.json", {
                "run_id": manual_capture["run_id"], "project_id": PROJECT,
                "project_verified": True, "sent_batches": 0, "failed": False,
            })
            (manual_segment / "receiver-closed").write_text("closed")
            (manual_segment / "forwarder-closed").write_text("closed")
            self.assertEqual(telemetry.finish()["status"], "drained")
            code, output, _ = self._command("receipt")
            self.assertEqual(code, 1)
            self.assertFalse(json.loads(output).get("complete_local", False))

        for failed, verified, expected_reason in (
            (True, True, "forwarding_failed"),
            (False, False, "project_unverified"),
        ):
            with self.subTest(expected_reason=expected_reason), \
                    tempfile.TemporaryDirectory() as other_home, \
                    mock.patch.dict(os.environ, {"HOME": other_home}):
                _, stalled_segment, _, stalled_capture = self._session()
                telemetry.write_json(stalled_segment / "forward-status.json", {
                    "run_id": stalled_capture["run_id"], "project_id": PROJECT,
                    "project_verified": verified, "sent_batches": 0,
                    "failed": failed,
                })
                with mock.patch.object(telemetry, "health", return_value={
                    "run_id": stalled_capture["run_id"],
                    "pid": stalled_capture["receiver_pid"],
                }), mock.patch.object(telemetry.time, "sleep"):
                    code, _, _ = self._command("end", {
                        "session_id": "native-one", "reason": "clear",
                    })
                self.assertEqual(code, 0)
                self.assertFalse((stalled_segment / "forwarder-closed").exists())
                stalled = telemetry.read_json(telemetry.state_dir() / "receipt.json")
                self.assertEqual((stalled["status"], stalled["reason"],
                                  stalled["complete_local"]),
                                 ("incomplete", expected_reason, False))

        for partial_segment in (1, 2):
            with self.subTest(partial_segment=partial_segment), \
                    tempfile.TemporaryDirectory() as other_home, \
                    mock.patch.dict(os.environ, {"HOME": other_home}):
                partial_session, first_path, manifest, first_capture = self._session()
                if partial_segment == 2:
                    telemetry.write_json(first_path / "forward-status.json", {
                        "run_id": first_capture["run_id"], "project_id": PROJECT,
                        "project_verified": True, "sent_batches": 0, "failed": False,
                    })
                    (first_path / "receiver-closed").write_text("closed")
                    (first_path / "forwarder-closed").write_text("closed")
                    manifest["segment"] = 2
                    telemetry.write_json(partial_session / "session.json", manifest)
                    telemetry.secure_dir(telemetry.segment_path(partial_session, 2))
                else:
                    (first_path / "segment.json").unlink()

                original_receipt = {"sentinel": "preserve-on-mismatch"}
                telemetry.write_json(partial_session / "receipt.json", original_receipt)
                code, output, errors = self._command("end", {
                    "session_id": "native-other", "reason": "clear",
                })
                self.assertEqual(code, 1)
                self.assertIn("scope_mismatch", output + errors)
                self.assertEqual(telemetry.read_json(partial_session / "receipt.json"),
                                 original_receipt)

                code, _, _ = self._command("end", {
                    "session_id": "native-one", "reason": "clear",
                })
                self.assertEqual(code, 0)
                partial = telemetry.read_json(partial_session / "receipt.json")
                self.assertEqual(set(partial), set(finished))
                self.assertEqual((partial["status"], partial["reason"],
                                  partial["complete_local"], partial["terminal_reason"]),
                                 ("incomplete", "listener_unavailable", False, "clear"))
                self.assertEqual(partial["session_sha256"], telemetry.digest("native-one"))
                self.assertEqual(partial["hosted_session_sha256"], partial_session.name)
                self.assertEqual(partial["source_commit"], SOURCE)
                self.assertIsNone(partial["pending_batches"])
                self.assertEqual(partial["segment_run_ids"],
                                 [] if partial_segment == 1 else [first_capture["run_id"]])

    def test_lifecycle_restart_preserves_segments(self):
        def drained_segment(path, run_id, *, failed=False):
            telemetry.write_json(path / "counts.json", {
                "trace_rows": 0, "log_rows": 0, "batches": 0,
                "bytes": 0, "incomplete": False,
            })
            telemetry.write_json(path / "forward-status.json", {
                "run_id": run_id, "project_id": PROJECT,
                "project_verified": True, "sent_batches": 0, "failed": failed,
            })
            (path / "receiver-closed").write_text("closed")
            (path / "forwarder-closed").write_text("closed")

        def second_segment(path, manifest, number):
            self.assertEqual(number, 2)
            next_path = telemetry.segment_path(path, number)
            telemetry.secure_dir(next_path)
            telemetry.secure_dir(next_path / "batches")
            next_run_id = telemetry.TASK + "-" + "e" * 32
            telemetry.write_json(next_path / "segment.json", {
                "run_id": next_run_id, "session_sha256": manifest["session_sha256"],
                "hosted_session_sha256": manifest["hosted_session_sha256"],
                "source_commit": manifest["source_commit"], "segment": number,
                "boot_digest": manifest["boot_digest"], "nonce": "1" * 32,
                "receiver_pid": 300, "forwarder_pid": 301,
                "started_unix": time.time(),
            })
            drained_segment(next_path, next_run_id)

        session, first, _, first_receipt = self._session()
        drained_segment(first, first_receipt["run_id"])
        with mock.patch.object(telemetry, "_close_segment"):
            code, _, _ = self._command("end", {
                "session_id": "native-one", "reason": "resume",
            })
        self.assertEqual(code, 0)
        boundary = telemetry.read_json(session / "receipt.json")
        self.assertEqual((boundary["status"], boundary["reason"], boundary["complete_local"]),
                         ("incomplete", "native_terminal_missing", False))
        with mock.patch.object(telemetry, "health", return_value=None), \
                mock.patch.object(telemetry, "boot_digest", return_value="boot-one"), \
                mock.patch.object(telemetry, "start_server", side_effect=second_segment) as launch:
            code, _, _ = self._command("startup", {"source": "resume", "session_id": "native-one"})
        self.assertEqual(code, 0)
        launch.assert_called_once()
        second = telemetry.segment_path(session, 2)
        self.assertEqual(telemetry.read_json(session / "session.json")["segment"], 2)
        with mock.patch.object(telemetry, "_close_segment"):
            code, _, _ = self._command("end", {
                "session_id": "native-one", "reason": "clear",
            })
        self.assertEqual(code, 0)
        final = telemetry.read_json(session / "receipt.json")
        self.assertEqual(final["segment_run_ids"], [
            first_receipt["run_id"], telemetry.read_json(second / "segment.json")["run_id"],
        ])
        self.assertEqual((final["status"], final["reason"], final["complete_local"]),
                         ("drained", None, True))
        with mock.patch.object(telemetry, "health", return_value=None), \
                mock.patch.object(telemetry, "boot_digest", return_value="boot-three"), \
                mock.patch.object(telemetry, "start_server") as launch:
            code, output, errors = self._command("startup", {
                "source": "resume", "session_id": "native-one",
            })
        self.assertEqual(code, 1)
        self.assertIn("listener_unavailable", output + errors)
        launch.assert_not_called()
        code, _, _ = self._command("startup", {
            "source": "clear", "session_id": "native-other",
        })
        self.assertEqual(code, 0)
        self.assertEqual(telemetry.read_json(session / "receipt.json"), final)
        self.assertEqual(telemetry.read_json(session / "session.json")["session_sha256"],
                         telemetry.digest("native-one"))

        with tempfile.TemporaryDirectory() as other_home, \
                mock.patch.dict(os.environ, {"HOME": other_home}):
            incomplete_session, incomplete_segment, _, incomplete_receipt = self._session()
            drained_segment(incomplete_segment, incomplete_receipt["run_id"], failed=True)
            with mock.patch.object(telemetry, "_close_segment"):
                code, _, _ = self._command("end", {
                    "session_id": "native-one", "reason": "resume",
                })
            self.assertEqual(code, 0)
            with mock.patch.object(telemetry, "health", return_value=None), \
                    mock.patch.object(telemetry, "boot_digest", return_value="boot-one"), \
                    mock.patch.object(telemetry, "start_server") as launch:
                code, output, errors = self._command("startup", {
                    "source": "resume", "session_id": "native-one",
                })
            self.assertEqual(code, 1)
            self.assertIn("listener_unavailable", output + errors)
            launch.assert_not_called()
            self.assertEqual(telemetry.read_json(incomplete_session / "session.json")["segment"], 1)

        for failed in (False, True):
            with self.subTest(changed_boot_failed=failed), \
                    tempfile.TemporaryDirectory() as other_home, \
                    mock.patch.dict(os.environ, {"HOME": other_home}):
                another_session, prior, _, prior_receipt = self._session()
                drained_segment(prior, prior_receipt["run_id"], failed=failed)
                with mock.patch.object(telemetry, "health", return_value=None), \
                        mock.patch.object(telemetry, "boot_digest", return_value="boot-two"), \
                        mock.patch.object(telemetry, "start_server", side_effect=second_segment):
                    code, _, _ = self._command("startup", {
                        "source": "resume", "session_id": "native-one",
                    })
                self.assertEqual(code, 0)
                self.assertEqual(telemetry.read_json(another_session / "session.json")
                                 ["previous_incomplete"], failed)
                with mock.patch.object(telemetry, "_close_segment"):
                    code, _, _ = self._command("end", {
                        "session_id": "native-one", "reason": "clear",
                    })
                self.assertEqual(code, 0)
                outcome = telemetry.read_json(another_session / "receipt.json")
                self.assertEqual(len(outcome["segment_run_ids"]), 2)
                self.assertEqual(outcome["complete_local"], not failed)
                if failed:
                    self.assertEqual(outcome["status"], "incomplete")
                    self.assertIsNotNone(outcome["reason"])

        with tempfile.TemporaryDirectory() as other_home, \
                mock.patch.dict(os.environ, {"HOME": other_home}):
            code, _, _ = self._command("end", {
                "session_id": "native-one", "reason": "resume",
            })
            self.assertEqual(code, 0)
            missing_start = telemetry.read_json(telemetry.state_dir() / "receipt.json")
            self.assertEqual((missing_start["status"], missing_start["reason"],
                              missing_start["complete_local"]),
                             ("incomplete", "listener_unavailable", False))

            def start_after_missing(path, manifest, number):
                self.assertEqual(number, 1)
                first_path = telemetry.segment_path(path, number)
                telemetry.secure_dir(first_path)
                telemetry.secure_dir(first_path / "batches")
                run_id = telemetry.TASK + "-" + "d" * 32
                telemetry.write_json(first_path / "segment.json", {
                    "run_id": run_id, "session_sha256": manifest["session_sha256"],
                    "hosted_session_sha256": manifest["hosted_session_sha256"],
                    "source_commit": manifest["source_commit"], "segment": number,
                    "boot_digest": manifest["boot_digest"], "nonce": "2" * 32,
                    "receiver_pid": 400, "forwarder_pid": 401,
                    "started_unix": time.time(),
                })
                drained_segment(first_path, run_id)

            with mock.patch.object(telemetry, "health", return_value=None), \
                    mock.patch.object(telemetry, "boot_digest", return_value="boot-one"), \
                    mock.patch.object(telemetry.subprocess, "check_output", return_value=SOURCE), \
                    mock.patch.object(telemetry, "start_server", side_effect=start_after_missing):
                code, _, _ = self._command("startup", {
                    "source": "resume", "session_id": "native-one",
                })
            self.assertEqual(code, 0)
            with mock.patch.object(telemetry, "_close_segment"):
                code, _, _ = self._command("end", {
                    "session_id": "native-one", "reason": "clear",
                })
            self.assertEqual(code, 0)
            later = telemetry.read_json(telemetry.state_dir() / "receipt.json")
            self.assertEqual((later["status"], later["reason"], later["complete_local"]),
                             ("incomplete", "listener_unavailable", False))

        for resume_on_new_boot in (False, True):
            with self.subTest(resume_on_new_boot=resume_on_new_boot), \
                    tempfile.TemporaryDirectory() as other_home, \
                    mock.patch.dict(os.environ, {"HOME": other_home}):
                failed_session, failed_path, _, failed_capture = self._session()
                drained_segment(failed_path, failed_capture["run_id"])
                (failed_path / "receiver-closed").unlink()
                (failed_path / "forwarder-closed").unlink()
                with mock.patch.object(telemetry, "health", return_value={
                    "run_id": failed_capture["run_id"],
                    "pid": failed_capture["receiver_pid"],
                }), mock.patch.object(telemetry, "_close_segment",
                               side_effect=telemetry.CaptureError("drain_incomplete")):
                    code, _, _ = self._command("end", {
                        "session_id": "native-one", "reason": "resume",
                    })
                self.assertEqual(code, 0)
                self.assertFalse((failed_path / "stop-request").exists())
                failed_boundary = telemetry.read_json(failed_session / "receipt.json")
                self.assertEqual((failed_boundary["status"], failed_boundary["reason"],
                                  failed_boundary["complete_local"]),
                                 ("incomplete", "drain_incomplete", False))

                drained_segment(failed_path, failed_capture["run_id"])
                if resume_on_new_boot:
                    with mock.patch.object(telemetry, "health", return_value=None), \
                            mock.patch.object(telemetry, "boot_digest", return_value="boot-two"), \
                            mock.patch.object(telemetry, "start_server", side_effect=second_segment):
                        code, _, _ = self._command("startup", {
                            "source": "resume", "session_id": "native-one",
                        })
                    self.assertEqual(code, 0)
                    self.assertEqual(telemetry.read_json(failed_session / "session.json")
                                     ["segment"], 2)
                with mock.patch.object(telemetry, "_close_segment"):
                    code, _, _ = self._command("end", {
                        "session_id": "native-one", "reason": "clear",
                    })
                self.assertEqual(code, 0)
                final_after_gap = telemetry.read_json(failed_session / "receipt.json")
                self.assertEqual((final_after_gap["status"], final_after_gap["reason"],
                                  final_after_gap["complete_local"]),
                                 ("incomplete", "drain_incomplete", False))
                self.assertEqual(len(final_after_gap["segment_run_ids"]),
                                 2 if resume_on_new_boot else 1)

    def test_receipt_examples_and_readback_rule(self):
        guide = (SCRIPT.parents[2] / "docs" / "operations" / "factory-braintrust.md")
        runbook = guide.read_text(encoding="utf-8")
        self.assertIn('"complete_session": false', runbook)
        self.assertIn('"human_requests": null', runbook)
        for required in (
            "Outcome responsibility", "docs/agents/factory.md",
            "one child", "final answer", "`/clear`", "old native session identity",
            "root and child response IDs and parent links", "input, output and cache token",
            "exact", "Braintrust", "final root response", "remote readback",
        ):
            with self.subTest(required=required):
                self.assertIn(required, runbook)
        self.assertIn("A locally drained segment without remote readback remains incomplete", runbook)


if __name__ == "__main__":
    unittest.main()
