"""Exercise the local publisher with synthetic reports and an offline transport."""

from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock


SCRIPT = Path(__file__).resolve().parents[1] / "publish-session-usage.py"
PROJECT_ID = "12345678-1234-4234-8234-123456789abc"
HOST = "https://api-eu.braintrust.dev"
KEY = "synthetic-private-key"
FIELDS = (
    "model_steps", "user_requests", "input_tokens", "output_tokens",
    "cached_input_tokens", "cache_write_input_tokens", "reasoning_output_tokens",
)
EVENT_FIELDS = {
    "id", "span_id", "root_span_id", "span_parents", "span_attributes", "metadata", "metrics",
}
RECEIPT_FIELDS = {
    "version", "status", "run_id", "adapter", "source_version", "coverage", "complete",
    "row_count", "readback_verified", "failure", "projected_events",
}
VERSIONS = {
    "claude-local": "2.1.337-whole-v1",
    "codex-local": "0.171.0-alpha.13-whole-v1",
    "antigravity-local": "1.5.25-whole-v1",
}
ROOT_USAGE = dict(zip(FIELDS, (2, 1, 101, 17, 40, None, 0)))
CHILD_USAGE = dict(zip(FIELDS, (1, 0, 20, 5, 0, None, None)))
COMBINED_USAGE = dict(zip(FIELDS, (3, 1, 121, 22, 40, None, None)))
ROOT_NUMERIC = {
    "factory_model_steps": 2, "factory_user_requests": 1, "factory_input_tokens": 101,
    "factory_output_tokens": 17, "factory_cached_input_tokens": 40,
    "factory_reasoning_output_tokens": 0,
}
CHILD_NUMERIC = {
    "factory_model_steps": 1, "factory_user_requests": 0, "factory_input_tokens": 20,
    "factory_output_tokens": 5, "factory_cached_input_tokens": 0,
}


def load_publisher():
    spec = importlib.util.spec_from_file_location("publish_session_usage", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def report(adapter="claude-local"):
    root = {
        "agent_id": "root", "parent_agent_id": None, "models": ["fixture.model"],
        "complete": True, "reasons": [], "metrics": deepcopy(ROOT_USAGE),
    }
    child = {
        "agent_id": "child", "parent_agent_id": "root", "models": ["fixture.model"],
        "complete": True, "reasons": [], "metrics": deepcopy(CHILD_USAGE),
    }
    return {
        "version": 1, "complete": True,
        "notice": "Model steps and user requests are separate measurements.",
        "sessions": [{
            "session_id": "private-session", "adapter": adapter,
            "source_version": VERSIONS[adapter], "role": "implementation",
            "agents": [root, child], "main": deepcopy(ROOT_USAGE),
            "subagents": deepcopy(CHILD_USAGE), "combined": deepcopy(COMBINED_USAGE),
            "coverage": "whole_session", "complete": True, "reasons": [],
        }],
    }


def incomplete_report():
    value = report()
    session = value["sessions"][0]
    child = session["agents"][1]
    child.update(parent_agent_id=None, models=[], complete=False,
                 reasons=["missing_agent", "source_incomplete"],
                 metrics=dict.fromkeys(FIELDS))
    session.update(complete=False, coverage="observed_window",
                   reasons=["missing_agent", "source_incomplete"],
                   subagents=dict.fromkeys(FIELDS), combined=dict.fromkeys(FIELDS))
    value["complete"] = False
    return value


def maximum_report():
    value = report()
    session = value["sessions"][0]
    zero = dict.fromkeys(FIELDS, 0)
    session["agents"] = [{
        "agent_id": "root", "parent_agent_id": None, "models": ["fixture.model"],
        "complete": True, "reasons": [], "metrics": deepcopy(zero),
    }] + [{
        "agent_id": f"child-{index}", "parent_agent_id": "root",
        "models": ["fixture.model"], "complete": True, "reasons": [],
        "metrics": deepcopy(zero),
    } for index in range(7)]
    session.update(main=deepcopy(zero), subagents=deepcopy(zero), combined=deepcopy(zero))
    return value


class OfflineService:
    def __init__(self):
        self.calls = []
        self.rows = []
        self.row_ids = []
        self.project_name = "factory-telemetry-pilot"
        self.project_override = None
        self.query_override = None
        self.insert_override = None

    def __call__(self, method, url, payload, api_key):
        self.calls.append((method, url, deepcopy(payload), api_key))
        assert api_key == KEY
        assert url.startswith(HOST + "/")
        if method == "GET":
            if self.project_override is not None:
                return 200, self.project_override(self), {}
            return 200, {"id": PROJECT_ID, "name": self.project_name, "deleted_at": None}, {}
        if url.endswith("/insert"):
            events = payload["events"]
            self.row_ids = [f"row-{index}" for index in range(len(events))]
            self.rows = [dict(deepcopy(event), id=row_id)
                         for event, row_id in zip(events, self.row_ids)]
            if self.insert_override is not None:
                return 200, self.insert_override(self), {}
            return 200, {"row_ids": self.row_ids}, {}
        assert url.endswith("/btql")
        if self.query_override is not None:
            return 200, self.query_override(self), {}
        return 200, {"data": deepcopy(self.rows)}, {}

    @property
    def inserts(self):
        return [call for call in self.calls if call[1].endswith("/insert")]

    @property
    def queries(self):
        return [call for call in self.calls if call[1].endswith("/btql")]


class PublisherTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.publisher = load_publisher()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="factory-publisher-test-")
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.receipts = self.base / "receipts"
        self.receipts.mkdir(mode=0o700)
        self.export = self.base / "export.json"
        self.export.write_text("{}", encoding="utf-8")
        self.manifest = self.base / "manifest.json"
        self.connection = self.base / "connection.json"
        self.connection.write_text(json.dumps({
            "api_url": HOST, "project_id": PROJECT_ID, "api_key": KEY,
        }), encoding="utf-8")
        self.connection.chmod(0o600)
        self.write_manifest("claude-local")

    def write_manifest(self, adapter, agent_ids=("root", "child")):
        manifest = {"version": 1, "sessions": [{
            "session_id": "private-session", "role": "implementation",
            "adapter": adapter, "source_version": VERSIONS[adapter],
            "inventory": {"root_agent_id": "root", "agent_ids": list(agent_ids),
                          "complete": True},
            "exports": [{"path": str(self.export),
                         "sha256": hashlib.sha256(self.export.read_bytes()).hexdigest()}],
        }]}
        self.manifest.write_text(json.dumps(manifest), encoding="utf-8")

    def invoke(self, source=None, collector_exit=0, publish=False, service=None,
               task_id="factory-check", connection=None):
        source = report() if source is None else source
        service = service or OfflineService()
        stdout = io.StringIO()
        stderr = io.StringIO()
        args = ["--manifest", str(self.manifest), "--connection-file",
                str(connection or self.connection), "--receipt-dir", str(self.receipts),
                "--task-id", task_id]
        if publish:
            args.append("--publish")
        existing = set(self.receipts.glob("*.json"))
        collector_output = source if isinstance(source, str) else json.dumps(source)
        with mock.patch.object(self.publisher, "run_collector",
                               return_value=(collector_exit, collector_output)) as collector, \
             mock.patch.object(self.publisher, "request_json", side_effect=service), \
             mock.patch.object(self.publisher.time, "sleep"), \
             redirect_stdout(stdout), redirect_stderr(stderr):
            status = self.publisher.main(args)
        receipts = set(self.receipts.glob("*.json")) - existing
        self.assertLessEqual(len(receipts), 1)
        receipt = json.loads(next(iter(receipts)).read_text(encoding="utf-8")) if receipts else None
        return status, receipt, stdout.getvalue(), stderr.getvalue(), service, collector

    def assert_private_receipt(self, receipt, stdout, stderr):
        self.assertEqual(set(receipt), RECEIPT_FIELDS)
        self.assertEqual(receipt["version"], 1)
        self.assertNotIn(KEY, json.dumps(receipt) + stdout + stderr)
        self.assertEqual(self.receipts.stat().st_mode & 0o777, 0o700)
        for path in self.receipts.iterdir():
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    def assert_literal_projection(self, receipt, adapter):
        events = receipt["projected_events"]
        self.assertEqual(len(events), 3)
        self.assertTrue(all(set(event) == EVENT_FIELDS for event in events))
        wrapper, main, child = events
        run_id = receipt["run_id"]
        self.assertTrue(run_id.startswith("factory-local-"))
        self.assertEqual(len({event["id"] for event in events}), 3)
        self.assertEqual(len({event["span_id"] for event in events}), 3)
        self.assertTrue(all(event["root_span_id"] == wrapper["span_id"] for event in events))
        self.assertEqual(wrapper["span_parents"], [])
        self.assertEqual(main["span_parents"], [wrapper["span_id"]])
        self.assertEqual(child["span_parents"], [main["span_id"]])
        self.assertEqual(wrapper["span_attributes"], {"name": "factory session"})
        self.assertEqual(main["span_attributes"], {"name": "factory agent"})
        self.assertEqual(child["span_attributes"], {"name": "factory agent"})
        self.assertEqual(wrapper["metrics"], {})
        self.assertEqual(main["metrics"], ROOT_NUMERIC)
        self.assertEqual(child["metrics"], CHILD_NUMERIC)
        self.assertEqual(wrapper["metadata"], {
            "pilot_run_id": run_id, "task_id": "factory-check", "adapter": adapter,
            "source_version": VERSIONS[adapter], "kind": "session",
            "coverage": "whole_session", "complete": True, "reasons": [],
            "usage": {"main": ROOT_USAGE, "subagents": CHILD_USAGE,
                      "combined": COMBINED_USAGE},
        })
        common = {"pilot_run_id": run_id, "task_id": "factory-check", "adapter": adapter,
                  "source_version": VERSIONS[adapter]}
        self.assertEqual(main["metadata"], {
            **common, "kind": "agent", "role": "main", "parent_link_status": "wrapper",
            "complete": True, "reasons": [], "models": ["fixture.model"],
            "usage": ROOT_USAGE,
        })
        self.assertEqual(child["metadata"], {
            **common, "kind": "agent", "role": "subagent", "parent_link_status": "native",
            "complete": True, "reasons": [], "models": ["fixture.model"],
            "usage": CHILD_USAGE,
        })
        self.assertNotIn("private-session", json.dumps(events))
        self.assertNotIn('"root"', json.dumps(events))
        self.assertNotIn('"child"', json.dumps(events))

    def test_preview_three_adapters_and_parent_links(self):
        for adapter in VERSIONS:
            with self.subTest(adapter=adapter):
                self.write_manifest(adapter)
                status, receipt, out, err, service, collector = self.invoke(report(adapter))
                self.assertEqual(status, 0)
                self.assertEqual(receipt["status"], "preview")
                self.assertFalse(receipt["readback_verified"])
                self.assertEqual(service.calls, [])
                collector.assert_called_once()
                self.assert_literal_projection(receipt, adapter)
                self.assert_private_receipt(receipt, out, err)
                for path in self.receipts.iterdir():
                    path.unlink()
        for size in (0, 2, 4):
            with self.subTest(session_count=size):
                source = report()
                source["sessions"] *= size
                status, receipt, _, _, service, _ = self.invoke(source)
                self.assertEqual(status, 1)
                self.assertEqual(receipt["status"], "invalid_source")
                self.assertEqual(service.calls, [])
                for path in self.receipts.iterdir():
                    path.unlink()

    def test_incomplete_and_invalid_collector_status(self):
        status, receipt, out, err, service, _ = self.invoke(incomplete_report(), collector_exit=3)
        self.assertEqual(status, 0)
        self.assertEqual(receipt["status"], "preview")
        wrapper, main, child = receipt["projected_events"]
        self.assertFalse(wrapper["metadata"]["complete"])
        self.assertEqual(wrapper["metadata"]["coverage"], "observed_window")
        self.assertEqual(wrapper["metadata"]["reasons"], ["missing_agent", "source_incomplete"])
        self.assertEqual(main["span_parents"], [wrapper["span_id"]])
        self.assertEqual(child["span_parents"], [])
        self.assertEqual(child["root_span_id"], wrapper["span_id"])
        self.assertEqual(child["metadata"]["role"], "subagent")
        self.assertEqual(child["metadata"]["parent_link_status"], "unknown")
        self.assertEqual(child["metadata"]["usage"], dict.fromkeys(FIELDS))
        self.assertEqual(child["metrics"], {})
        self.assertEqual(service.calls, [])
        self.assert_private_receipt(receipt, out, err)
        for path in self.receipts.iterdir():
            path.unlink()

        invalid = []
        for exit_code in (2, 4):
            invalid.append((f"exit-{exit_code}", report(), exit_code, ("root", "child")))
        invalid.append(("malformed-json", "{", 0, ("root", "child")))
        missing = report()
        missing["sessions"][0]["agents"].pop()
        invalid.append(("missing-agent", missing, 0, ("root", "child")))
        mismatch = report()
        mismatch["sessions"][0]["source_version"] = "other"
        invalid.append(("source-mismatch", mismatch, 0, ("root", "child")))
        duplicate = report()
        duplicate["sessions"][0]["agents"][1]["agent_id"] = "root"
        invalid.append(("duplicate-agent", duplicate, 0, ("root", "child")))
        bad_parent = report()
        bad_parent["sessions"][0]["agents"][1]["parent_agent_id"] = "other"
        invalid.append(("bad-parent", bad_parent, 0, ("root", "child")))
        second_root = report()
        second_root["sessions"][0]["agents"][1]["parent_agent_id"] = None
        invalid.append(("second-root", second_root, 0, ("root", "child")))
        unexpected = report()
        unexpected["sessions"][0]["unused"] = None
        invalid.append(("unexpected-session-field", unexpected, 0, ("root", "child")))
        for label, value in (("negative", -1), ("boolean", True), ("float", 1.5)):
            source = report()
            source["sessions"][0]["agents"][0]["metrics"]["input_tokens"] = value
            invalid.append((label, source, 0, ("root", "child")))
        extra = report()
        extra["sessions"][0]["agents"][0]["metrics"]["unexpected"] = 1
        invalid.append(("extra-usage", extra, 0, ("root", "child")))
        invalid.append(("zero-agent", report(), 0, ()))
        invalid.append(("nine-agent", report(), 0,
                        ("root",) + tuple(f"child-{i}" for i in range(8))))
        for label, source, exit_code, inventory in invalid:
            with self.subTest(label=label):
                self.write_manifest("claude-local", inventory)
                status, receipt, _, _, service, _ = self.invoke(source, exit_code)
                self.assertEqual(status, 1)
                self.assertEqual(receipt["status"], "invalid_source")
                self.assertEqual(service.calls, [])
                for path in self.receipts.iterdir():
                    path.unlink()

        eight = maximum_report()
        self.write_manifest("claude-local", ("root",) + tuple(f"child-{i}" for i in range(7)))
        status, receipt, _, _, service, _ = self.invoke(eight)
        self.assertEqual(status, 0)
        self.assertEqual(len(receipt["projected_events"]), 9)
        root_span = receipt["projected_events"][1]["span_id"]
        self.assertEqual(sum(e["span_parents"] == [root_span]
                             for e in receipt["projected_events"][2:]), 7)
        self.assertTrue(all(len(e["metrics"]) == 7 for e in receipt["projected_events"][1:]))
        self.assertEqual(service.calls, [])

    def test_project_insert_and_exact_readback(self):
        service = OfflineService()
        status, receipt, out, err, service, _ = self.invoke(publish=True, service=service)
        self.assertEqual(status, 0)
        self.assertEqual(receipt["status"], "verified")
        self.assertTrue(receipt["readback_verified"])
        self.assertIsNone(receipt["projected_events"])
        self.assertEqual(receipt["row_count"], 3)
        self.assertEqual(len(service.inserts), 1)
        self.assertEqual(len(service.queries), 1)
        inserted = service.inserts[0][2]["events"]
        self.assertTrue(all(set(event) == EVENT_FIELDS for event in inserted))
        self.assertEqual(inserted[0]["metadata"]["usage"], {
            "main": ROOT_USAGE, "subagents": CHILD_USAGE, "combined": COMBINED_USAGE,
        })
        self.assertEqual(inserted[1]["metrics"], ROOT_NUMERIC)
        self.assertEqual(inserted[2]["metrics"], CHILD_NUMERIC)
        self.assertTrue(set(service.row_ids).isdisjoint({event["id"] for event in inserted}))
        query = service.queries[0][2]
        self.assertEqual(set(query), {"query", "fmt"})
        self.assertEqual(query["fmt"], "json")
        self.assertIn(f"project_logs('{PROJECT_ID}')", query["query"])
        self.assertIn("LIMIT 4", query["query"])
        self.assertIn(f"metadata.pilot_run_id='{receipt['run_id']}'", query["query"])
        self.assertNotIn("private-session", json.dumps(service.calls))
        self.assert_private_receipt(receipt, out, err)
        for path in self.receipts.iterdir():
            path.unlink()

        attributed = OfflineService()
        attributed.query_override = lambda s: {"data": [
            dict(deepcopy(row), span_attributes={
                **row["span_attributes"], "created_by_api_key_id": "backend-attribution"})
            for row in s.rows]}
        status, receipt, _, _, attributed, _ = self.invoke(
            publish=True, service=attributed)
        self.assertEqual(status, 0)
        self.assertEqual(receipt["status"], "verified")
        self.assertEqual(len(attributed.queries), 1)
        for path in self.receipts.iterdir():
            path.unlink()

        cases = [
            ("wrong-project", lambda svc: setattr(svc, "project_name", "other"), "project_mismatch"),
            ("missing-deleted-at", lambda svc: setattr(svc, "project_override",
              lambda _: {"id": PROJECT_ID, "name": "factory-telemetry-pilot"}),
             "project_mismatch"),
            ("missing-ack", lambda svc: setattr(svc, "insert_override", lambda _: {}),
             "publish_unconfirmed"),
            ("duplicate-ack", lambda svc: setattr(svc, "insert_override",
              lambda s: {"row_ids": ["same"] * len(s.rows)}), "publish_unconfirmed"),
            ("extra-row", lambda svc: setattr(svc, "query_override",
              lambda s: {"data": deepcopy(s.rows) + [dict(s.rows[0], id="extra")]}),
             "readback_mismatch"),
            ("duplicate-row", lambda svc: setattr(svc, "query_override",
              lambda s: {"data": deepcopy(s.rows[:-1]) + [deepcopy(s.rows[0])]}),
             "readback_mismatch"),
            ("changed-token", lambda svc: setattr(svc, "query_override",
              lambda s: {"data": [*deepcopy(s.rows[:1]),
                                  dict(deepcopy(s.rows[1]), metrics={"factory_input_tokens": 999}),
                                  *deepcopy(s.rows[2:])]}), "readback_mismatch"),
            ("changed-name", lambda svc: setattr(svc, "query_override",
              lambda s: {"data": [dict(deepcopy(s.rows[0]),
                                  span_attributes={"name": "other"}),
                                  *deepcopy(s.rows[1:])]}), "readback_mismatch"),
            ("changed-null", lambda svc: setattr(svc, "query_override",
              lambda s: {"data": [*deepcopy(s.rows[:2]), dict(deepcopy(s.rows[2]),
                                  metadata={**s.rows[2]["metadata"],
                                            "usage": {**s.rows[2]["metadata"]["usage"],
                                                      "reasoning_output_tokens": 0}})]}),
             "readback_mismatch"),
            ("content", lambda svc: setattr(svc, "query_override",
              lambda s: {"data": [dict(row, input="leak") if i == 1 else deepcopy(row)
                                  for i, row in enumerate(s.rows)]}), "readback_mismatch"),
            ("cursor", lambda svc: setattr(svc, "query_override",
              lambda s: {"data": deepcopy(s.rows), "cursor": "next"}),
             "readback_mismatch"),
            ("empty-cursor", lambda svc: setattr(svc, "query_override",
              lambda s: {"data": deepcopy(s.rows), "cursor": ""}),
             "readback_mismatch"),
            ("fifth-short", lambda svc: setattr(svc, "query_override",
              lambda s: {"data": deepcopy(s.rows[:1])}), "readback_mismatch"),
            ("altered-short", lambda svc: setattr(svc, "query_override",
              lambda s: {"data": [dict(deepcopy(s.rows[0]), metrics={"unexpected": 1})]}),
             "readback_mismatch"),
        ]
        for label, configure, expected in cases:
            with self.subTest(label=label):
                svc = OfflineService()
                configure(svc)
                status, receipt, _, _, svc, _ = self.invoke(publish=True, service=svc)
                self.assertEqual(status, 1)
                self.assertEqual(receipt["status"], expected)
                self.assertFalse(receipt["readback_verified"])
                self.assertLessEqual(len(svc.inserts), 1)
                self.assertLessEqual(len(svc.queries), 5)
                if label == "fifth-short":
                    self.assertEqual(len(svc.queries), 5)
                if label == "altered-short":
                    self.assertEqual(len(svc.queries), 1)
                for path in self.receipts.iterdir():
                    path.unlink()

        unknown = OfflineService()
        unknown.query_override = lambda s: {"data": [
            *deepcopy(s.rows[:2]),
            dict(deepcopy(s.rows[2]), span_parents=[s.rows[1]["span_id"]]),
        ]}
        status, receipt, _, _, unknown, _ = self.invoke(
            incomplete_report(), collector_exit=3, publish=True, service=unknown)
        self.assertEqual(status, 1)
        self.assertEqual(receipt["status"], "readback_mismatch")
        self.assertEqual(len(unknown.inserts), 1)
        self.assertEqual(len(unknown.queries), 1)
        for path in self.receipts.iterdir():
            path.unlink()

        self.write_manifest("claude-local", ("root",) + tuple(f"child-{i}" for i in range(7)))
        svc = OfflineService()
        status, receipt, _, _, svc, _ = self.invoke(maximum_report(), publish=True, service=svc)
        self.assertEqual(status, 0)
        self.assertEqual(receipt["row_count"], 9)
        self.assertIn("LIMIT 10", svc.queries[0][2]["query"])

    def test_projection_blocks_content_and_cost(self):
        for field, value in (("prompt", "private"), ("response", "private"),
                             ("path", "/private/data"), ("cost", 9), ("currency", "USD")):
            with self.subTest(field=field):
                source = report()
                source["sessions"][0][field] = value
                status, receipt, _, _, service, _ = self.invoke(source, publish=True)
                self.assertEqual(status, 1)
                self.assertEqual(receipt["status"], "invalid_source")
                self.assertEqual(service.calls, [])
                for path in self.receipts.iterdir():
                    path.unlink()
        for label in ("", "a" * 129, "unsafe name"):
            with self.subTest(model=label):
                source = report()
                source["sessions"][0]["agents"][0]["models"] = [label]
                status, receipt, _, _, service, _ = self.invoke(source)
                self.assertEqual(status, 1)
                self.assertEqual(receipt["status"], "invalid_source")
                self.assertEqual(service.calls, [])
                for path in self.receipts.iterdir():
                    path.unlink()
        for label in ("x", "a" * 128):
            source = report()
            source["sessions"][0]["agents"][0]["models"] = [label]
            status, receipt, _, _, service, _ = self.invoke(source)
            self.assertEqual(status, 0)
            self.assertEqual(receipt["status"], "preview")
            for path in self.receipts.iterdir():
                path.unlink()
        for slug, valid in (("", False), ("x", True), ("a" * 64, True),
                            ("a" * 65, False)):
            with self.subTest(slug_length=len(slug)):
                status, receipt, _, _, service, _ = self.invoke(task_id=slug)
                self.assertEqual(status, 0 if valid else 1)
                self.assertEqual(service.calls, [])
                for path in self.receipts.iterdir():
                    path.unlink()

    def test_private_connection_guard(self):
        bad = []
        link = self.base / "connection-link.json"
        link.symlink_to(self.connection)
        bad.append(("symlink", link))
        readable = self.base / "connection-readable.json"
        readable.write_bytes(self.connection.read_bytes())
        readable.chmod(0o640)
        bad.append(("readable", readable))
        wrong_host = self.base / "connection-wrong-host.json"
        wrong_host.write_text(json.dumps({"api_url": "https://example.invalid",
                                          "project_id": PROJECT_ID, "api_key": KEY}), encoding="utf-8")
        wrong_host.chmod(0o600)
        bad.append(("wrong-host", wrong_host))
        for label, connection in bad:
            with self.subTest(label=label):
                status, receipt, out, err, service, _ = self.invoke(
                    publish=True, connection=connection)
                self.assertEqual(status, 1)
                self.assertEqual(service.calls, [])
                if receipt is not None:
                    self.assert_private_receipt(receipt, out, err)
                self.assertNotIn(KEY, out + err)
                for path in self.receipts.iterdir():
                    path.unlink()

        original_read = self.publisher.read_file

        def valid_if_repository_file(path, limit):
            if Path(path) == SCRIPT:
                return {"api_url": HOST, "project_id": PROJECT_ID, "api_key": KEY}
            return original_read(path, limit)

        with mock.patch.object(self.publisher, "read_file", side_effect=valid_if_repository_file):
            status, receipt, out, err, service, _ = self.invoke(
                publish=True, connection=SCRIPT)
        self.assertEqual(status, 1)
        self.assertEqual(receipt["status"], "project_mismatch")
        self.assertEqual(service.calls, [])
        self.assert_private_receipt(receipt, out, err)


if __name__ == "__main__":
    unittest.main()
