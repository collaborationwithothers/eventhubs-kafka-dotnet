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
PROJECT_ID = "00000000-0000-4000-8000-000000000001"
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
    "row_count", "readback_verified", "read_queries", "failure", "projected_events",
    "diagnostic_file",
}
DIAGNOSTIC_FIELDS = {
    "version", "run_id", "publication_status", "projected_events",
    "acknowledged_row_ids", "expected_rows", "observed_rows", "read_queries",
    "mismatch", "backend_added_field_names", "backend_added_omitted_count",
}
MISMATCH_FIELDS = {"category", "field", "event_index", "observed"}
OBSERVED_FIELDS = {"present", "type", "numeric_count", "sha256"}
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
        self.project_status = 200
        self.project_override = None
        self.query_override = None
        self.insert_override = None
        self.query_pages = None

    def __call__(self, method, url, payload, api_key):
        self.calls.append((method, url, deepcopy(payload), api_key))
        assert api_key == KEY
        assert url.startswith(HOST + "/")
        if method == "GET":
            if self.project_override is not None:
                return self.project_status, self.project_override(self), {}
            return self.project_status, {
                "id": PROJECT_ID, "name": self.project_name, "deleted_at": None,
            }, {}
        if url.endswith("/insert"):
            events = payload["events"]
            self.row_ids = [f"row-{index}" for index in range(len(events))]
            self.rows = [dict(deepcopy(event), id=row_id)
                         for event, row_id in zip(events, self.row_ids)]
            if self.insert_override is not None:
                return 200, self.insert_override(self), {}
            return 200, {"row_ids": self.row_ids}, {}
        assert url.endswith("/btql")
        if self.query_pages is not None:
            index = len(self.queries) - 1
            page = self.query_pages[min(index, len(self.query_pages) - 1)]
            if callable(page):
                page = page(self)
            if len(page) == 2:
                body, headers = page
                return 200, deepcopy(body), deepcopy(headers)
            status, body, headers = page
            return status, deepcopy(body), deepcopy(headers)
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
        created = set(self.receipts.glob("*.json")) - existing
        receipts = {path for path in created if not path.name.endswith(".diagnostic.json")}
        diagnostics = created - receipts
        self.assertLessEqual(len(receipts), 1)
        self.assertLessEqual(len(diagnostics), 1)
        receipt = json.loads(next(iter(receipts)).read_text(encoding="utf-8")) if receipts else None
        if receipt is not None:
            named = receipt["diagnostic_file"]
            self.assertEqual(bool(diagnostics), named is not None)
            if named is not None:
                self.assertEqual(next(iter(diagnostics)).name, named)
        return status, receipt, stdout.getvalue(), stderr.getvalue(), service, collector

    def diagnostic(self, receipt):
        name = receipt["diagnostic_file"]
        self.assertIsNotNone(name)
        path = self.receipts / name
        self.assertEqual(path.parent, self.receipts)
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        value = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(set(value), DIAGNOSTIC_FIELDS)
        mismatch = value["mismatch"]
        if mismatch is not None:
            self.assertEqual(set(mismatch), MISMATCH_FIELDS)
            self.assertEqual(set(mismatch["observed"]), OBSERVED_FIELDS)
        return value

    def sized_model_labels(self, target_bytes, measure):
        first = measure(["m" * 128])
        count = 1 + (target_bytes - first) // 131
        self.assertGreater(count, 0)
        for full_count in (count, count - 1):
            if full_count < 1:
                continue
            base = ["m" * 128] * full_count
            remaining = target_bytes - measure(base)
            if remaining == 0:
                return base
            if 4 <= remaining <= 131:
                result = base + ["x" * (remaining - 3)]
                if measure(result) == target_bytes:
                    return result
            if 8 <= remaining <= 262:
                left = min(128, remaining - 7)
                right = remaining - 6 - left
                if 1 <= left <= 128 and 1 <= right <= 128:
                    result = base + ["x" * left, "y" * right]
                    if measure(result) == target_bytes:
                        return result
        self.fail(f"Cannot construct synthetic {target_bytes}-byte fixture")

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
                self.assertEqual(receipt["read_queries"], 0)
                self.assertIsNone(receipt["diagnostic_file"])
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
        self.assertEqual(receipt["read_queries"], 1)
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
        diagnostic = self.diagnostic(receipt)
        self.assertEqual(diagnostic["publication_status"], "verified")
        self.assertIsNone(diagnostic["mismatch"])
        self.assertEqual(diagnostic["acknowledged_row_ids"], service.row_ids)
        self.assertEqual(diagnostic["expected_rows"], 3)
        self.assertEqual(diagnostic["observed_rows"], 3)
        self.assertEqual(diagnostic["read_queries"], 1)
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
                self.assertIsNotNone(receipt["diagnostic_file"])
                self.assertIsNotNone(self.diagnostic(receipt)["mismatch"])
                self.assertLessEqual(len(svc.inserts), 1)
                self.assertLessEqual(len(svc.queries), 15)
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

    def test_project_guard_and_receipt_counts(self):
        preview_status, preview, _, _, preview_service, _ = self.invoke()
        self.assertEqual(preview_status, 0)
        self.assertEqual(preview["read_queries"], 0)
        self.assertIsNone(preview["diagnostic_file"])
        self.assertEqual(preview_service.calls, [])
        for path in self.receipts.iterdir():
            path.unlink()

        dedicated = OfflineService()
        status, receipt, _, _, dedicated, _ = self.invoke(publish=True, service=dedicated)
        self.assertEqual(status, 0)
        self.assertEqual(receipt["status"], "verified")
        self.assertEqual(receipt["read_queries"], 1)
        self.assertEqual(dedicated.calls[0][1], f"{HOST}/v1/project/{PROJECT_ID}")
        self.assertEqual(len(dedicated.inserts), 1)
        for path in self.receipts.iterdir():
            path.unlink()

        for label, configure, field in (
            ("wrong-id", lambda s: setattr(s, "project_override", lambda _:
             {"id": "other", "name": "factory-telemetry-pilot", "deleted_at": None}),
             "project.id"),
            ("wrong-name", lambda s: setattr(s, "project_name", "other"),
             "project.name"),
            ("deleted", lambda s: setattr(s, "project_override", lambda _:
             {"id": PROJECT_ID, "name": "factory-telemetry-pilot",
              "deleted_at": "2026-12-06T00:00:00Z"}), "project.deleted_at"),
            ("forbidden", lambda s: setattr(s, "project_status", 403),
             "project.http_status"),
        ):
            with self.subTest(project=label):
                service = OfflineService()
                configure(service)
                status, receipt, _, _, service, _ = self.invoke(publish=True, service=service)
                self.assertEqual(status, 1)
                self.assertEqual(receipt["status"], "project_mismatch")
                self.assertIsNone(receipt["read_queries"])
                self.assertEqual(len(service.inserts), 0)
                self.assertEqual(len(service.queries), 0)
                self.assertEqual(self.diagnostic(receipt)["mismatch"]["field"], field)
                for path in self.receipts.iterdir():
                    path.unlink()

        no_ack = OfflineService()
        no_ack.insert_override = lambda _: {}
        status, receipt, _, _, no_ack, _ = self.invoke(publish=True, service=no_ack)
        self.assertEqual(status, 1)
        self.assertEqual(receipt["status"], "publish_unconfirmed")
        self.assertIsNone(receipt["read_queries"])
        self.assertEqual(len(no_ack.inserts), 1)
        self.assertEqual(len(no_ack.queries), 0)
        for path in self.receipts.iterdir():
            path.unlink()

        two_pages = OfflineService()
        two_pages.query_pages = [
            lambda s: ({"data": deepcopy(s.rows[:2]), "cursor": "second"}, {}),
            lambda s: ({"data": [deepcopy(s.rows[2])]}, {}),
        ]
        status, receipt, _, _, two_pages, _ = self.invoke(publish=True, service=two_pages)
        self.assertEqual(status, 0)
        self.assertEqual(receipt["read_queries"], 2)
        for path in self.receipts.iterdir():
            path.unlink()

        two_page_mismatch = OfflineService()

        def changed_final_page(service):
            row = deepcopy(service.rows[2])
            row["metrics"]["factory_output_tokens"] = 6
            return {"data": [row]}, {}

        two_page_mismatch.query_pages = [
            lambda s: ({"data": deepcopy(s.rows[:2]), "cursor": "second"}, {}),
            changed_final_page,
        ]
        status, receipt, _, _, two_page_mismatch, _ = self.invoke(
            publish=True, service=two_page_mismatch)
        self.assertEqual(status, 1)
        self.assertEqual(receipt["status"], "readback_mismatch")
        self.assertEqual(receipt["read_queries"], 2)
        self.assertEqual(len(two_page_mismatch.queries), 2)

    def test_cursor_and_empty_parent_readback(self):
        def rows_with_backend_fields(service):
            rows = deepcopy(service.rows)
            rows[0]["span_parents"] = None
            rows[0]["span_attributes"].update({
                "created_by_api_key_id": "SECRET_USER_682",
                "created_by_user_id": "SECRET_USER_682",
            })
            return rows

        for cursor_location in ("header", "body", "both"):
            with self.subTest(cursor_location=cursor_location):
                first_headers = {"x-bt-cursor": "opaque-next"} if cursor_location != "body" else {}
                first_body = {"cursor": "opaque-next"} if cursor_location != "header" else {}
                service = OfflineService()
                service.query_pages = [
                    lambda s, body=first_body, headers=first_headers:
                        ({"data": rows_with_backend_fields(s), **body}, headers),
                    ({"data": []}, {}),
                ]
                status, receipt, out, err, service, _ = self.invoke(publish=True, service=service)
                self.assertEqual(status, 0)
                self.assertEqual(receipt["status"], "verified")
                self.assertEqual(receipt["read_queries"], 2)
                self.assertEqual(len(service.queries), 2)
                self.assertIn("ORDER BY _pagination_key DESC LIMIT 4",
                              service.queries[0][2]["query"])
                self.assertIn("OFFSET 'opaque-next'", service.queries[1][2]["query"])
                diagnostic = self.diagnostic(receipt)
                self.assertEqual(diagnostic["backend_added_field_names"],
                                 ["created_by_api_key_id", "created_by_user_id"])
                self.assertEqual(diagnostic["backend_added_omitted_count"], 0)
                self.assertNotIn("SECRET_USER_682", json.dumps(diagnostic) + out + err)
                for path in self.receipts.iterdir():
                    path.unlink()

        incomplete = OfflineService()
        incomplete.query_pages = [
            lambda s: ({"data": [*deepcopy(s.rows[:2]),
                                  dict(deepcopy(s.rows[2]), span_parents=None)]}, {}),
        ]
        status, receipt, _, _, incomplete, _ = self.invoke(
            incomplete_report(), collector_exit=3, publish=True, service=incomplete)
        self.assertEqual(status, 0)
        self.assertEqual(receipt["status"], "verified")
        self.assertEqual(receipt["read_queries"], 1)
        for path in self.receipts.iterdir():
            path.unlink()

        linked = OfflineService()
        linked.query_override = lambda s: {"data": [
            deepcopy(s.rows[0]),
            dict(deepcopy(s.rows[1]), span_parents=None),
            deepcopy(s.rows[2]),
        ]}
        status, receipt, _, _, linked, _ = self.invoke(publish=True, service=linked)
        self.assertEqual(status, 1)
        self.assertEqual(receipt["status"], "readback_mismatch")
        self.assertEqual(receipt["read_queries"], 1)
        self.assertEqual(self.diagnostic(receipt)["mismatch"]["field"], "span_parents")
        for path in self.receipts.iterdir():
            path.unlink()

        for label, header, body in (
            ("unequal", "a", "b"),
            ("too-long", "x" * 4097, None),
            ("empty", "", None),
        ):
            with self.subTest(cursor=label):
                service = OfflineService()
                service.query_pages = [lambda s, h=header, b=body:
                                       ({"data": deepcopy(s.rows),
                                         **({"cursor": b} if b is not None else {})},
                                        {"x-bt-cursor": h})]
                status, receipt, _, _, service, _ = self.invoke(publish=True, service=service)
                self.assertEqual(status, 1)
                self.assertEqual(receipt["status"], "readback_mismatch")
                self.assertEqual(receipt["read_queries"], 1)
                self.assertEqual(self.diagnostic(receipt)["mismatch"]["field"], "query.cursor")
                self.assertEqual(len(service.queries), 1)
                for path in self.receipts.iterdir():
                    path.unlink()

        for cursor in ("x" * 4096, "has'apostrophe"):
            service = OfflineService()
            service.query_pages = [
                lambda s, c=cursor: ({"data": deepcopy(s.rows), "cursor": c}, {}),
                ({"data": []}, {}),
            ]
            status, receipt, _, _, service, _ = self.invoke(publish=True, service=service)
            self.assertEqual(status, 0)
            self.assertEqual(receipt["read_queries"], 2)
            self.assertIn("OFFSET '" + cursor.replace("'", "''") + "'",
                          service.queries[1][2]["query"])
            for path in self.receipts.iterdir():
                path.unlink()

        repeated = OfflineService()
        repeated.query_pages = [
            lambda s: ({"data": deepcopy(s.rows), "cursor": "repeat"}, {}),
            lambda s: ({"data": [], "cursor": "repeat"}, {}),
        ]
        status, receipt, _, _, repeated, _ = self.invoke(publish=True, service=repeated)
        self.assertEqual(status, 1)
        self.assertEqual(receipt["read_queries"], 2)
        self.assertEqual(self.diagnostic(receipt)["mismatch"]["field"], "query.cursor")
        for path in self.receipts.iterdir():
            path.unlink()

        self.write_manifest("claude-local", ("root",) + tuple(f"child-{i}" for i in range(7)))
        maximum = OfflineService()
        maximum.query_pages = [
            (lambda s, i=index: ({"data": [deepcopy(s.rows[i])],
                                  "cursor": f"page-{i}"}, {}))
            for index in range(9)
        ] + [({"data": []}, {})]
        status, receipt, _, _, maximum, _ = self.invoke(
            maximum_report(), publish=True, service=maximum)
        self.assertEqual(status, 0)
        self.assertEqual(receipt["read_queries"], 10)
        self.assertEqual(self.diagnostic(receipt)["observed_rows"], 9)
        for path in self.receipts.iterdir():
            path.unlink()

        tenth_cursor = OfflineService()
        tenth_cursor.query_pages = maximum.query_pages[:-1] + [
            ({"data": [], "cursor": "page-nine"}, {}),
        ]
        status, receipt, _, _, tenth_cursor, _ = self.invoke(
            maximum_report(), publish=True, service=tenth_cursor)
        self.assertEqual(status, 1)
        self.assertEqual(receipt["read_queries"], 10)
        self.assertEqual(self.diagnostic(receipt)["mismatch"]["field"], "query.cursor")

    def test_private_diagnostic_failure_evidence(self):
        changed = OfflineService()

        def changed_count(service):
            rows = deepcopy(service.rows)
            rows[1]["metrics"]["factory_input_tokens"] = 102
            return {"data": rows}

        changed.query_override = changed_count
        status, receipt, out, err, changed, _ = self.invoke(publish=True, service=changed)
        self.assertEqual(status, 1)
        self.assertEqual(receipt["status"], "readback_mismatch")
        self.assertFalse(receipt["readback_verified"])
        self.assertEqual(receipt["read_queries"], 1)
        self.assertIsNone(receipt["projected_events"])
        self.assertEqual(len(changed.queries), 1)
        diagnostic = self.diagnostic(receipt)
        self.assertEqual(diagnostic["version"], 1)
        self.assertEqual(diagnostic["run_id"], receipt["run_id"])
        self.assertEqual(diagnostic["publication_status"], "readback_mismatch")
        self.assertEqual(diagnostic["projected_events"], changed.inserts[0][2]["events"])
        self.assertEqual(diagnostic["acknowledged_row_ids"], changed.row_ids)
        self.assertEqual(diagnostic["expected_rows"], 3)
        self.assertEqual(diagnostic["observed_rows"], 3)
        self.assertEqual(diagnostic["read_queries"], 1)
        self.assertEqual(diagnostic["mismatch"], {
            "category": "field_mismatch", "field": "metrics.factory_input_tokens",
            "event_index": 1, "observed": {
                "present": True, "type": "number", "numeric_count": 102,
                "sha256": "37834f2f25762f23e1f74a531cbe445db73d6765ebe60878a7dfbecd7d4af6e1",
            },
        })
        self.assert_private_receipt(receipt, out, err)
        for path in self.receipts.iterdir():
            path.unlink()

        cases = [
            ("project-name", lambda s: setattr(s, "project_name", "other"),
             "project_mismatch", "project_guard", "project.name", 0, None),
            ("insert-ack", lambda s: setattr(s, "insert_override", lambda _: {}),
             "publish_unconfirmed", "insert_acknowledgement", "insert.row_ids", 0, None),
            ("short-traversals", lambda s: setattr(s, "query_pages", [({"data": []}, {})]),
             "readback_mismatch", "row_count", "query.row_count", 5, 0),
            ("cursor-unequal", lambda s: setattr(s, "query_pages", [
                lambda svc: ({"data": deepcopy(svc.rows), "cursor": "different"},
                             {"x-bt-cursor": "first"})]),
             "readback_mismatch", "cursor", "query.cursor", 1, 3),
        ]
        for label, configure, expected_status, category, field, queries, observed_rows in cases:
            with self.subTest(label=label):
                service = OfflineService()
                configure(service)
                status, receipt, _, _, service, _ = self.invoke(publish=True, service=service)
                self.assertEqual(status, 1)
                self.assertEqual(receipt["status"], expected_status)
                diagnostic = self.diagnostic(receipt)
                self.assertEqual(diagnostic["mismatch"]["category"], category)
                self.assertEqual(diagnostic["mismatch"]["field"], field)
                self.assertEqual(diagnostic["read_queries"], queries)
                self.assertEqual(diagnostic["observed_rows"], observed_rows)
                self.assertEqual(len(service.queries), queries)
                for path in self.receipts.iterdir():
                    path.unlink()

        too_many = OfflineService()
        too_many.query_override = lambda s: {"data": [
            *deepcopy(s.rows),
            *(dict(deepcopy(s.rows[0]), id=f"extra-{index}") for index in range(8)),
        ]}
        status, receipt, _, _, too_many, _ = self.invoke(publish=True, service=too_many)
        self.assertEqual(status, 1)
        self.assertEqual(receipt["status"], "readback_mismatch")
        diagnostic = self.diagnostic(receipt)
        self.assertEqual(diagnostic["observed_rows"], 11)
        self.assertEqual(diagnostic["mismatch"]["category"], "row_count")
        self.assertEqual(diagnostic["mismatch"]["field"], "query.row_count")
        self.assertEqual(len(too_many.queries), 1)

    def _check_private_diagnostic_privacy(self):
        cases = [
            ("cursor", lambda s: setattr(s, "query_pages", [
                lambda svc: ({"data": deepcopy(svc.rows), "cursor": "SECRET_CURSOR_682"},
                             {"x-bt-cursor": "other"})]),
             "readback_mismatch", "cursor", "query.cursor"),
            ("forbidden-input", lambda s: setattr(s, "query_override",
              lambda svc: {"data": [dict(deepcopy(svc.rows[0]), input="SECRET_PROMPT_682"),
                                    *deepcopy(svc.rows[1:])]}),
             "readback_mismatch", "forbidden_content", "input"),
            ("invalid-ack", lambda s: setattr(s, "insert_override",
              lambda svc: {"row_ids": ["SECRET_ACK_682!", *svc.row_ids[1:]]}),
             "publish_unconfirmed", "insert_acknowledgement", "insert.row_ids"),
        ]
        for label, configure, expected_status, category, field in cases:
            with self.subTest(label=label):
                service = OfflineService()
                configure(service)
                status, receipt, out, err, service, _ = self.invoke(publish=True, service=service)
                self.assertEqual(status, 1)
                self.assertEqual(receipt["status"], expected_status)
                diagnostic = self.diagnostic(receipt)
                self.assertEqual(diagnostic["mismatch"]["category"], category)
                self.assertEqual(diagnostic["mismatch"]["field"], field)
                if label == "invalid-ack":
                    self.assertIsNone(diagnostic["acknowledged_row_ids"])
                    self.assertEqual(diagnostic["read_queries"], 0)
                    self.assertEqual(len(service.queries), 0)
                if label == "cursor":
                    self.assertIsNone(diagnostic["mismatch"]["observed"]["sha256"])
                joined = json.dumps(diagnostic) + json.dumps(receipt) + out + err
                for sentinel in ("SECRET_CURSOR_682", "SECRET_PROMPT_682", "SECRET_ACK_682"):
                    self.assertNotIn(sentinel, joined)
                for path in self.receipts.iterdir():
                    path.unlink()

        attributes = OfflineService()

        def backend_attributes(service):
            rows = deepcopy(service.rows)
            rows[0]["span_attributes"].update({
                "created_by_api_key_id": "SECRET_USER_682",
                "created_by_user_id": "SECRET_USER_682",
                **{f"safe-{i:02d}": "SECRET_USER_682" for i in range(20)},
                "unsafe key": "SECRET_USER_682",
            })
            return {"data": rows}

        attributes.query_override = backend_attributes
        status, receipt, out, err, attributes, _ = self.invoke(publish=True, service=attributes)
        self.assertEqual(status, 0)
        diagnostic = self.diagnostic(receipt)
        self.assertEqual(len(diagnostic["backend_added_field_names"]), 16)
        self.assertEqual(diagnostic["backend_added_field_names"],
                         sorted(diagnostic["backend_added_field_names"]))
        self.assertEqual(diagnostic["backend_added_omitted_count"], 7)
        self.assertNotIn("SECRET_USER_682", json.dumps(diagnostic) + out + err)

    def test_bounded_readback_and_acknowledgement(self):
        service = OfflineService()
        service.query_pages = [
            (lambda s: ({"data": deepcopy(s.rows[:1])}, {})) for _ in range(4)
        ] + [lambda s: ({"data": deepcopy(s.rows)}, {})]
        status, receipt, _, _, service, _ = self.invoke(publish=True, service=service)
        self.assertEqual(status, 0)
        self.assertEqual(receipt["status"], "verified")
        self.assertEqual(receipt["read_queries"], 5)
        self.assertEqual(len(service.queries), 5)
        for path in self.receipts.iterdir():
            path.unlink()

        for label, page, category, field in (
            ("http-error", (503, {}, {}), "query_transport", "query.response"),
            ("missing-data", (200, {}, {}), "query_shape", "query.data"),
            ("invalid-data", (200, {"data": {}}, {}), "query_shape", "query.data"),
        ):
            with self.subTest(label=label):
                service = OfflineService()
                service.query_pages = [page]
                status, receipt, _, _, service, _ = self.invoke(publish=True, service=service)
                self.assertEqual(status, 1)
                self.assertEqual(receipt["status"], "readback_mismatch")
                self.assertEqual(receipt["read_queries"], 1)
                diagnostic = self.diagnostic(receipt)
                self.assertEqual(diagnostic["mismatch"]["category"], category)
                self.assertEqual(diagnostic["mismatch"]["field"], field)
                self.assertEqual(len(service.queries), 1)
                for path in self.receipts.iterdir():
                    path.unlink()

        for label, returned in (
            ("empty", ""), ("too-long", "r" * 129), ("unsafe", "has space"),
        ):
            with self.subTest(ack=label):
                service = OfflineService()
                service.insert_override = lambda s, r=returned: {
                    "row_ids": [r, *s.row_ids[1:]],
                }
                status, receipt, _, _, service, _ = self.invoke(publish=True, service=service)
                self.assertEqual(status, 1)
                self.assertEqual(receipt["status"], "publish_unconfirmed")
                self.assertEqual(len(service.inserts), 1)
                self.assertEqual(len(service.queries), 0)
                self.assertIsNone(self.diagnostic(receipt)["acknowledged_row_ids"])
                for path in self.receipts.iterdir():
                    path.unlink()

        for returned in ("r", "r" * 128):
            service = OfflineService()

            def accepted_ack(s, row_id=returned):
                s.row_ids[0] = row_id
                s.rows[0]["id"] = row_id
                return {"row_ids": s.row_ids}

            service.insert_override = accepted_ack
            status, receipt, _, _, service, _ = self.invoke(publish=True, service=service)
            self.assertEqual(status, 0)
            self.assertEqual(receipt["status"], "verified")
            self.assertEqual(self.diagnostic(receipt)["acknowledged_row_ids"], service.row_ids)
            for path in self.receipts.iterdir():
                path.unlink()

        capped = OfflineService()
        pages = []
        for index in range(15):
            position = index % 3
            if position == 0:
                pages.append(lambda s, i=index: ({"data": [deepcopy(s.rows[0])],
                                                  "cursor": f"cursor-{i}"}, {}))
            elif position == 1:
                pages.append(lambda s, i=index: ({"data": [deepcopy(s.rows[1])],
                                                  "cursor": f"cursor-{i}"}, {}))
            else:
                pages.append(({"data": []}, {}))
        capped.query_pages = pages
        status, receipt, _, _, capped, _ = self.invoke(publish=True, service=capped)
        self.assertEqual(status, 1)
        self.assertEqual(receipt["status"], "readback_mismatch")
        self.assertEqual(receipt["read_queries"], 15)
        self.assertEqual(len(capped.queries), 15)
        self.assertEqual(self.diagnostic(receipt)["observed_rows"], 2)

    def test_diagnostic_storage_failure(self):
        original = self.publisher.write_diagnostic
        for failed_call, expected_inserts, expected_queries in (
            (1, 0, 0), (2, 0, 0), (3, 1, 0), (4, 1, 1),
        ):
            with self.subTest(failed_call=failed_call):
                count = 0

                def fail_selected(directory, name, document, *, initial=False):
                    nonlocal count
                    count += 1
                    if count == failed_call:
                        raise OSError("SECRET_EXCEPTION_682")
                    return original(directory, name, document, initial=initial)

                service = OfflineService()
                with mock.patch.object(self.publisher, "write_diagnostic",
                                       side_effect=fail_selected):
                    status, receipt, out, err, service, _ = self.invoke(
                        publish=True, service=service)
                self.assertEqual(status, 1)
                self.assertEqual(receipt["status"], "diagnostic_error")
                self.assertFalse(receipt["readback_verified"])
                self.assertEqual(len(service.inserts), expected_inserts)
                self.assertEqual(len(service.queries), expected_queries)
                if failed_call == 1:
                    self.assertIsNone(receipt["diagnostic_file"])
                else:
                    self.assertIsNotNone(self.diagnostic(receipt))
                if expected_queries:
                    self.assertEqual(receipt["read_queries"], expected_queries)
                self.assertNotIn("SECRET_EXCEPTION_682", json.dumps(receipt) + out + err)
                self.assertEqual(list(self.receipts.glob("*.tmp")), [])
                for path in self.receipts.iterdir():
                    path.unlink()

    def test_private_diagnostic_privacy_and_bounds(self):
        self._check_private_diagnostic_privacy()
        for target, expected_status in ((131072, "verified"),
                                        (131073, "diagnostic_error")):
            with self.subTest(projection_bytes=target):
                source = report()
                models = source["sessions"][0]["agents"][0]["models"]

                def projection_size(labels):
                    models[:] = labels
                    session = source["sessions"][0]
                    events = self.publisher.project_events(
                        session, "root",
                        {key: session[key] for key in ("main", "subagents", "combined")},
                        "factory-check", "factory-local-" + "x" * 32)
                    return len(self.publisher.canonical_json(events))

                models[:] = self.sized_model_labels(target, projection_size)
                self.assertEqual(projection_size(models), target)
                service = OfflineService()
                status, receipt, _, _, service, _ = self.invoke(
                    source, publish=True, service=service)
                self.assertEqual(status, 0 if target == 131072 else 1)
                self.assertEqual(receipt["status"], expected_status)
                if target == 131072:
                    self.assertEqual(len(self.publisher.canonical_json(
                        service.inserts[0][2]["events"])), target)
                    self.assertIsNotNone(self.diagnostic(receipt))
                else:
                    self.assertEqual(service.calls, [])
                    self.assertIsNone(receipt["diagnostic_file"])
                    self.assertFalse(receipt["readback_verified"])
                for path in self.receipts.iterdir():
                    path.unlink()

        preview_status, preview, _, _, _, _ = self.invoke()
        self.assertEqual(preview_status, 0)
        for path in self.receipts.iterdir():
            path.unlink()
        baseline = {
            "version": 1, "run_id": preview["run_id"],
            "publication_status": "pending",
            "projected_events": deepcopy(preview["projected_events"]),
            "acknowledged_row_ids": None, "expected_rows": 3,
            "observed_rows": None, "read_queries": 0, "mismatch": None,
            "backend_added_field_names": [], "backend_added_omitted_count": 0,
        }
        labels = baseline["projected_events"][1]["metadata"]["models"]

        def diagnostic_size(values):
            labels[:] = values
            return len(self.publisher.canonical_json(baseline))

        for target in (262144, 262145):
            with self.subTest(diagnostic_bytes=target):
                labels[:] = self.sized_model_labels(target, diagnostic_size)
                self.assertEqual(diagnostic_size(labels), target)
                name = f"synthetic-bound-{target}.diagnostic.json"
                if target == 262144:
                    path = self.publisher.write_diagnostic(
                        self.receipts, name, baseline, initial=True)
                    self.assertEqual(path.stat().st_size, target)
                    self.assertEqual(path.stat().st_mode & 0o777, 0o600)
                    path.unlink()
                else:
                    with self.assertRaises(self.publisher.DiagnosticError):
                        self.publisher.write_diagnostic(
                            self.receipts, name, baseline, initial=True)
                    self.assertFalse((self.receipts / name).exists())

        labels[:] = ["fixture.model"]
        update_name = "synthetic-update-bound.diagnostic.json"
        update_path = self.publisher.write_diagnostic(
            self.receipts, update_name, baseline, initial=True)
        for target in (262144, 262145):
            with self.subTest(atomic_update_bytes=target):
                labels[:] = self.sized_model_labels(target, diagnostic_size)
                before = update_path.read_bytes()
                if target == 262144:
                    self.publisher.write_diagnostic(
                        self.receipts, update_name, baseline, initial=False)
                    self.assertEqual(update_path.stat().st_size, target)
                    self.assertEqual(update_path.stat().st_mode & 0o777, 0o600)
                else:
                    with self.assertRaises(self.publisher.DiagnosticError):
                        self.publisher.write_diagnostic(
                            self.receipts, update_name, baseline, initial=False)
                    self.assertEqual(update_path.read_bytes(), before)
                    self.assertEqual(update_path.stat().st_size, 262144)
                self.assertEqual(list(self.receipts.glob("*.tmp")), [])
        update_path.unlink()

        original_writer = self.publisher.write_diagnostic
        for failed_update, expected_inserts in ((2, 0), (3, 1)):
            with self.subTest(oversized_update=failed_update):
                write_count = 0
                initial_bytes = None

                def oversized_update(directory, name, document, *, initial=False):
                    nonlocal write_count, initial_bytes
                    write_count += 1
                    if write_count == failed_update:
                        expanded = deepcopy(document)
                        expanded_labels = expanded["projected_events"][1]["metadata"]["models"]

                        def expanded_size(values):
                            expanded_labels[:] = values
                            return len(self.publisher.canonical_json(expanded))

                        expanded_labels[:] = self.sized_model_labels(262145, expanded_size)
                        self.assertEqual(expanded_size(expanded_labels), 262145)
                        return original_writer(directory, name, expanded, initial=initial)
                    path = original_writer(directory, name, document, initial=initial)
                    if initial:
                        initial_bytes = path.read_bytes()
                    return path

                service = OfflineService()
                with mock.patch.object(self.publisher, "write_diagnostic",
                                       side_effect=oversized_update):
                    status, receipt, _, _, service, _ = self.invoke(
                        publish=True, service=service)
                self.assertEqual(status, 1)
                self.assertEqual(receipt["status"], "diagnostic_error")
                self.assertFalse(receipt["readback_verified"])
                self.assertEqual(len(service.inserts), expected_inserts)
                self.assertEqual(len(service.queries), 0)
                self.assertEqual((self.receipts / receipt["diagnostic_file"]).read_bytes(),
                                 initial_bytes)
                self.assertEqual(list(self.receipts.glob("*.tmp")), [])
                for path in self.receipts.iterdir():
                    path.unlink()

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
        self.assertEqual(self.connection.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.receipts.stat().st_mode & 0o777, 0o700)
        service = OfflineService()
        status, receipt, out, err, service, _ = self.invoke(publish=True, service=service)
        self.assertEqual(status, 0)
        self.assertEqual(receipt["status"], "verified")
        self.assertEqual(len(service.inserts), 1)
        self.assert_private_receipt(receipt, out, err)
        for path in self.receipts.iterdir():
            path.unlink()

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
        extra_key = self.base / "connection-extra-key.json"
        extra_key.write_text(json.dumps({"api_url": HOST, "project_id": PROJECT_ID,
                                         "api_key": KEY, "unused": None}), encoding="utf-8")
        extra_key.chmod(0o600)
        bad.append(("extra-key", extra_key))
        wrong_uuid = self.base / "connection-wrong-uuid.json"
        wrong_uuid.write_text(json.dumps({"api_url": HOST, "project_id": "not-a-uuid",
                                          "api_key": KEY}), encoding="utf-8")
        wrong_uuid.chmod(0o600)
        bad.append(("malformed-uuid", wrong_uuid))
        bad.append(("repository-contained", SCRIPT))
        for label, connection in bad:
            with self.subTest(label=label):
                status, receipt, out, err, service, _ = self.invoke(
                    publish=True, connection=connection)
                self.assertEqual(status, 1)
                self.assertEqual(receipt["status"], "invalid_source")
                self.assertIsNone(receipt["diagnostic_file"])
                self.assertIsNone(receipt["run_id"])
                self.assertEqual(service.calls, [])
                self.assert_private_receipt(receipt, out, err)
                self.assertNotIn(KEY, out + err)
                for path in self.receipts.iterdir():
                    path.unlink()

        link_dir = self.base / "receipts-link"
        link_dir.symlink_to(self.receipts, target_is_directory=True)
        readable_dir = self.base / "receipts-readable"
        readable_dir.mkdir(mode=0o700)
        readable_dir.chmod(0o755)
        original_receipts = self.receipts
        try:
            for label, directory in (("symlink-dir", link_dir),
                                     ("readable-dir", readable_dir)):
                with self.subTest(label=label):
                    self.receipts = directory
                    status, receipt, out, err, service, _ = self.invoke(publish=True)
                    self.assertEqual(status, 1)
                    self.assertIsNone(receipt)
                    self.assertEqual(out, "")
                    self.assertEqual(err.strip(), "publish-session-usage: invalid_source")
                    self.assertEqual(service.calls, [])
                    self.assertEqual(list(directory.glob("*.json")), [])
        finally:
            self.receipts = original_receipts


if __name__ == "__main__":
    unittest.main()
