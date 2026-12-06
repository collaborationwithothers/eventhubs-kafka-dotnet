"""Loopback and mocked-project checks for the Claude Cloud metadata capture."""

import importlib.util
from contextlib import redirect_stderr, redirect_stdout
import io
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
                                                        "batches": 0, "bytes": 0,
                                                        "incomplete": False})
        return path, segment, manifest, receipt

    def _receiver(self):
        _, segment, _, receipt = self._session()
        counts = {"trace_rows": 0, "log_rows": 0, "batches": 0,
                  "bytes": 0, "incomplete": False}
        telemetry.write_json(segment / "counts.json", counts)
        server = telemetry.http.server.HTTPServer(("127.0.0.1", 0), telemetry.Receiver)
        server.path = segment
        server.counts = counts
        server.receipt = receipt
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

    def test_metadata_allowlist_and_routes(self):
        segment, receipt, port = self._receiver()
        with self._post(port, "/v1/traces", trace_payload(native_span(), native_span("unknown"))) as response:
            self.assertEqual(response.status, 200)
        with self._post(port, "/v1/logs", log_payload()) as response:
            self.assertEqual(response.status, 200)
        with self._post(port, "/v1/logs", log_payload("other")) as response:
            self.assertEqual(response.status, 200)
        with self.assertRaises(urllib.error.HTTPError) as bad_route:
            self._post(port, "/v1/metrics", {})
        self.assertEqual(bad_route.exception.code, 404)
        bad_route.exception.close()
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
            "trace_rows": 1, "log_rows": 1, "batches": 2, "bytes": 200,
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
                                        "segment", "trace_rows", "log_rows", "pending_batches"})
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
                              "Authorization:", "BRAINTRUST_API_KEY=", "sk-"):
            self.assertNotIn(private_value, text)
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
                }), mock.patch.object(telemetry, "_quiet_interval"), \
                        mock.patch.object(telemetry.time, "sleep"):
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
                }), mock.patch.object(telemetry, "_quiet_interval",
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
