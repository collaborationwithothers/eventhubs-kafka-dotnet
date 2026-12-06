"""Loopback and mocked-project checks for the Claude Cloud metadata capture."""

import importlib.util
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


if __name__ == "__main__":
    unittest.main()
