"""Offline checks using synthetic transcript rows and the actual hook sanitizer."""

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import runpy
import stat
import subprocess
import sys
import tempfile
import unittest

from test_session_usage import whole_claude_cloud


REPOSITORY = Path(__file__).resolve().parents[2]
SCRIPTS = REPOSITORY / "scripts"
PROJECTOR = SCRIPTS / "project-claude-cloud-close.py"
COLLECTOR = SCRIPTS / "session-usage.py"
HOOK = runpy.run_path(str(REPOSITORY / ".claude/hooks/factory-telemetry.py"))
PROJECT_ID = "01234567-89ab-cdef-0123-456789abcdef"
RUN_ID = "factory-claude-cloud-" + "1" * 32
OLD = "native-old"
NEW = "native-new"
PROMPT = "synthetic private task"
MODEL = "claude-synthetic"
MODEL_SPANS = ("2" * 16, "3" * 16)


def sha(value):
    return hashlib.sha256(value.encode()).hexdigest()


def compact_sha(value):
    return sha(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False))


def attribute(key, value):
    kinds = {str: "stringValue", int: "intValue", bool: "boolValue"}
    return {"key": key, "value": {kinds[type(value)]: value}}


def otlp(signal, items):
    keys = (("resourceSpans", "scopeSpans", "spans") if signal == "traces"
            else ("resourceLogs", "scopeLogs", "logRecords"))
    root, scope, name = keys
    return {root: [{scope: [{name: items}]}]}


def stored_row(item, span_id, kind, name, *, metrics=None):
    # Simulate the five fields selected from the relay by translating the sanitized
    # payload. The native proof still comes from independently reopening the spool.
    metadata = deepcopy(HOOK["_spool_attributes"](item))
    metadata.update(json.loads(metadata.pop("braintrust.metadata", "{}")))
    parents = [item["parentSpanId"]] if "parentSpanId" in item else []
    return {"span_id": span_id, "span_parents": parents, "span_attributes": {"name": name, "type": kind},
            "metadata": metadata, "metrics": metrics or {}}


def paginate(rows, count):
    return [
        {"request_cursor": f"c{index}" if index else None,
         "response_cursor": f"c{index + 1}" if index + 1 < count else None,
         "rows": rows[index * len(rows) // count:(index + 1) * len(rows) // count]}
        for index in range(count)
    ]


def synthetic_bundle(directory, *, structural_rows=0, raw_input=11):
    directory.mkdir()
    batches = directory / "batches"
    batches.mkdir()
    parent, hook_span = "1" * 16, "4" * 16
    trace_rows = [
        {"spanId": parent, "parentSpanId": "5" * 16, "name": "claude_code.interaction", "attributes": []},
        {"spanId": hook_span, "parentSpanId": parent, "name": "claude_code.hook", "attributes": []},
    ]
    trace_rows.extend({"spanId": f"a{index:015x}", "parentSpanId": parent, "name": "claude_code.tool",
                       "attributes": []} for index in range(structural_rows))
    log_rows = []
    usage_rows = {}
    transcript_rows = [{"type": "user", "sessionId": OLD, "uuid": "user-row", "message": {
        "role": "user", "content": "  " + PROMPT + "  ",
    }}]
    for index, (uncached, output, cached, written) in enumerate(((raw_input, 2, 3, 4), (13, 5, 7, 8))):
        request = f"req-synthetic-{index}"
        raw = (uncached, output, cached, written)
        transcript_rows.append({
            "type": "assistant", "sessionId": OLD, "requestId": request,
            "message": {"role": "assistant", "id": f"msg_synthetic_{index}", "model": MODEL,
                        "content": [{"type": "text", "text": "synthetic private response"}],
                        "usage": dict(zip(HOOK["TRANSCRIPT_TOKENS"], raw))},
        })
        usage = [{"key": key, "value": {"intValue": str(value)}}
                 for key, value in zip(HOOK["RELAY_TOKENS"], raw)]
        identity = [attribute("request_id", request), attribute("session.id", OLD), attribute("model", MODEL)]
        trace_rows.append({
            "spanId": MODEL_SPANS[index], "parentSpanId": parent, "name": "claude_code.llm_request",
            "attributes": [*identity, *usage, attribute("gen_ai.response.id", request),
                           attribute("query_source_safe", ("sdk", "repl_main_thread")[index]),
                           attribute("success", True), attribute("attempt", 1)],
            "events": [{"name": "gen_ai.request.attempt", "attributes": [attribute("attempt", 1)]}],
        })
        log_identity = identity[:2] if index == 1 else identity
        log_rows.append({"attributes": [*log_identity, *usage, attribute("event.name", "api_request")]})
        usage_rows[MODEL_SPANS[index]] = {
            "prompt_tokens": uncached + cached + written, "completion_tokens": output,
            "prompt_cached_tokens": cached, "prompt_cache_creation_tokens": written,
            "start": (23 - index) / 10**9,
        }
    transcript_path = directory / f"{OLD}.jsonl"
    transcript_path.write_text("".join(json.dumps(row) + "\n" for row in transcript_rows))
    event = {"session_id": OLD, "transcript_path": str(transcript_path)}
    stop_view = HOOK["_transcript_projection"](event, sha(PROMPT))
    end_view = HOOK["_transcript_projection"](event, sha(PROMPT))
    traces, trace_count = HOOK["sanitize"](otlp("traces", trace_rows), "traces", RUN_ID)
    logs, log_count = HOOK["sanitize"](otlp("logs", log_rows), "logs", RUN_ID)
    metric_groups = {("main", key): {"tokens": value, "end": 30}
                     for key, value in (("input", raw_input + 13), ("output", 7), ("cacheRead", 10), ("cacheCreation", 12))}
    metrics = HOOK["_metric_log_batch"](metric_groups, RUN_ID)
    for index, (signal, payload) in enumerate((("traces", traces), ("logs", logs), ("logs", metrics))):
        HOOK["write_json"](batches / f"{index:08d}.json", {"signal": signal, "payload": payload})
    counts = {"batches": 3, "trace_rows": trace_count, "log_rows": log_count + len(metric_groups),
              "token_metric_rows": len(metric_groups)}
    receipt = {
        "status": "drained", "reason": None, "session_sha256": sha(OLD),
        "hosted_session_sha256": sha("session_synthetic"), "source_commit": "a" * 40,
        "segment_run_ids": [RUN_ID], "submission_hook_events": 1, "stop_hook_events": 1,
        "terminal_reason": "clear", "trace_rows": counts["trace_rows"], "log_rows": counts["log_rows"],
        "token_metric_rows": counts["token_metric_rows"], "pending_batches": 0, "complete_local": True,
    }
    segment = {"session_sha256": receipt["session_sha256"], "run_id": RUN_ID}
    drain = HOOK["_spool_snapshot"](directory, segment, counts, stop_view["responses"])
    successor = HOOK["_spool_snapshot"](directory, segment, counts, end_view["responses"])
    transcript_hashes = [compact_sha({"accepted_input_sha256": sha(PROMPT), "responses": view["responses"]})
                         for view in (stop_view, end_view)]
    evidence = {
        **stop_view, "startup_unix_ns": 10, "submit_unix_ns": 20, "stop_unix_ns": 30,
        "terminal_unix_ns": 40, "drain_unix_ns": 50, "successor_unix_ns": 60,
        "boot_sha256": sha("local-boot"), "successor_session_sha256": sha(NEW),
        "accepted_input_sha256": sha(PROMPT), "spool_at_drain": drain, "spool_at_successor": successor,
        "stop_transcript_sha256": transcript_hashes[0], "terminal_transcript_sha256": transcript_hashes[1],
        "receiver_closed": True, "forwarder_closed": True,
        "stop_background_count": 0, "stop_scheduled_count": 0, "successor_model_responses": 0,
    }
    stored = []
    for row in traces["resourceSpans"][0]["scopeSpans"][0]["spans"]:
        metrics_for_span = usage_rows.get(row["spanId"])
        stored.append(stored_row(row, row["spanId"], "llm" if metrics_for_span else "task",
                                 row["name"], metrics=metrics_for_span))
    for index, row in enumerate(logs["resourceLogs"][0]["scopeLogs"][0]["logRecords"]):
        stored.append(stored_row(row, f"stored-api-{index}", "log", "claude_code.api_request"))
    for index, row in enumerate(metrics["resourceLogs"][0]["scopeLogs"][0]["logRecords"]):
        stored.append(stored_row(row, f"stored-metric-{index}", "log", "factory.token.usage"))
    readback = {
        "project_id": PROJECT_ID, "run_id": RUN_ID, "pages": [
            {"request_cursor": None, "response_cursor": "c1", "rows": stored[:2]},
            {"request_cursor": "c1", "response_cursor": None, "rows": stored[2:]},
        ],
    }
    return {
        "version": 1, "project_id": PROJECT_ID, "launch": {
            "repository": "collaborationwithothers/eventhubs-kafka-dotnet", "ref": "main",
            "source_commit": receipt["source_commit"], "environment": "telemetry-682-probe",
            "hosted_session_sha256": receipt["hosted_session_sha256"], "run_id": RUN_ID,
            "task_prompt_sha256": sha(PROMPT),
        }, "close_witness": {"status": "observed", "reason": None, "receipt": receipt, "evidence": evidence},
        "readbacks": [readback, deepcopy(readback)],
    }


class ProjectionTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name).resolve()
        self.bundle = synthetic_bundle(self.path / "private-spool")
        self.source = self.path / "bundle.json"
        self.export = self.path / "export.json"
        self.manifest = self.path / "manifest.json"

    def invoke(self, expected, *, write=True, export=None, manifest=None, source=None):
        if write:
            self.source.write_text(json.dumps(self.bundle), encoding="utf-8")
            self.source.chmod(0o600)
        result = subprocess.run([
            sys.executable, "-B", str(PROJECTOR), "--bundle", str(source or self.source),
            "--export", str(export or self.export), "--manifest", str(manifest or self.manifest),
        ], cwd=self.path, capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, expected, result.stderr)
        self.assertEqual("", result.stdout)
        expected_error = {0: "", 2: "invalid input", 3: "incomplete evidence"}[expected]
        self.assertEqual(f"project-claude-cloud-close: {expected_error}\n" if expected_error else "", result.stderr)
        if expected and export is None and manifest is None:
            self.assertFalse(self.export.exists())
            self.assertFalse(self.manifest.exists())

    def collect(self):
        result = subprocess.run([
            sys.executable, "-B", str(COLLECTOR), "--manifest", str(self.manifest),
        ], cwd=self.path, capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)["sessions"][0]

    def all_rows(self):
        return [row for traversal in self.bundle["readbacks"] for page in traversal["pages"] for row in page["rows"]]

    def test_cloud_after_drain_remote_readback(self):
        # Pagination can delimit the same canonical readback differently.
        pages = self.bundle["readbacks"][1]["pages"]
        pages[1]["rows"].reverse()
        pages[0]["response_cursor"] = pages[1]["request_cursor"] = "different-cursor"
        self.invoke(0)
        for output in (self.export, self.manifest):
            self.assertEqual(0o600, stat.S_IMODE(output.stat().st_mode))
        export = json.loads(self.export.read_bytes())
        system = export["window"]["native_system"]
        self.assertEqual("hosted_native_clear_after_drain", export["window"]["scope"])
        self.assertEqual(sha(OLD), export["root_id"])
        self.assertEqual(sha(RUN_ID), export["capture_id"])
        self.assertEqual([sha(span) for span in reversed(MODEL_SPANS)], [
            generation["native_receipt"] for generation in export["generations"]
        ])
        self.assertNotIn(PROMPT, self.export.read_text())
        self.assertNotIn("synthetic private response", self.export.read_text())
        self.assertEqual({"model_steps": 2, "user_requests": 0, "input_tokens": 46, "output_tokens": 7,
                          "cached_input_tokens": 10, "cache_write_input_tokens": 12,
                          "reasoning_output_tokens": None}, self.collect()["combined"])
        evidence = self.bundle["close_witness"]["evidence"]
        receipts = {row["id"]: row for row in system["receipts"]}
        for proof in evidence["spool_at_drain"]["model_proofs"]:
            projected = receipts[proof["span_sha256"]]["details"]
            fields = projected["source_fields"]
            self.assertEqual(proof["request_sha256"], fields["native_request_id"])
            self.assertEqual(proof["response_sha256"], fields["native_response_id"])
            self.assertEqual(proof["source_class"], fields["source_class"])
            self.assertEqual("completed", fields["terminal_status"])
            self.assertEqual(proof["attempt_count"], projected["attempt"])
            self.assertEqual(proof["attempt_ordinals"], projected["ordinals"])
        artifacts = {item["kind"]: item for item in system["custody"]["source_readback"]}
        otlp = artifacts["native_otlp"]
        self.assertEqual((0, 2), (otlp["first_sequence"], otlp["last_sequence"]))
        self.assertEqual(compact_sha({key: evidence["spool_at_drain"][key] for key in (
            "batch_sha256", "model_proofs",
        )}), otlp["initial_sha256"])
        self.assertEqual(5, artifacts["braintrust_scoped_rows"]["last_sequence"])

    def test_cloud_after_drain_remote_failures(self):
        baseline = deepcopy(self.bundle)
        cases = {
            "missing next page": lambda head, tail: tail.update(response_cursor="unread"),
            "wrong request cursor": lambda head, tail: tail.update(request_cursor="wrong"),
            "omitted last span": lambda head, tail: tail.update(rows=[
                row for row in tail["rows"] if row["span_id"] != MODEL_SPANS[-1]
            ]),
            "duplicate span": lambda head, tail: tail["rows"].append(deepcopy(head["rows"][0])),
            "malformed page": lambda head, tail: tail.update(unexpected=True),
        }
        for label, change in cases.items():
            with self.subTest(label=label):
                self.bundle = deepcopy(baseline)
                change(*self.bundle["readbacks"][1]["pages"])
                self.invoke(2 if label == "malformed page" else 3)
        for key in ("project_id", "run_id"):
            with self.subTest(key=key):
                self.bundle = deepcopy(baseline)
                self.bundle["readbacks"][1][key] = "wrong-scope"
                self.invoke(3)

    def test_repeated_cursor_with_valid_continuations_and_terminal_page(self):
        traversal = self.bundle["readbacks"][1]
        rows = [row for page in traversal["pages"] for row in page["rows"]]
        traversal["pages"] = paginate(rows, 3)
        self.invoke(0)
        self.export.unlink()
        self.manifest.unlink()
        head, middle, tail = traversal["pages"]
        middle["response_cursor"] = tail["request_cursor"] = head["response_cursor"]
        self.invoke(3)

    def test_two_identical_readbacks_cannot_omit_last_model_span(self):
        for traversal in self.bundle["readbacks"]:
            page = traversal["pages"][-1]
            page["rows"] = [row for row in page["rows"] if row["span_id"] != MODEL_SPANS[-1]]
        self.invoke(3)

    def test_two_agreeing_readbacks_cannot_replace_local_model_proofs(self):
        baseline = deepcopy(self.bundle)
        for key, value in (("native_request_attempt_count", 2), ("native_request_event_ordinals", [2]),
                           ("query_source_safe", "repl_main_thread"), ("success", False)):
            with self.subTest(key=key):
                self.bundle = deepcopy(baseline)
                for row in self.all_rows():
                    if row["span_id"] == MODEL_SPANS[0]:
                        row["metadata"][key] = value
                self.invoke(3)
        for action in ("omit", "duplicate", "move"):
            with self.subTest(action=action):
                self.bundle = deepcopy(baseline)
                evidence = self.bundle["close_witness"]["evidence"]
                for name in ("spool_at_drain", "spool_at_successor"):
                    proofs = evidence[name]["model_proofs"]
                    if action == "omit":
                        proofs.pop()
                    elif action == "duplicate":
                        proofs.append(deepcopy(proofs[-1]))
                    else:
                        proofs[0]["span_sha256"] = sha("unwitnessed-span")
                self.invoke(3)

    def test_extra_unowned_model_and_unmatched_log_are_incomplete(self):
        baseline = deepcopy(self.bundle)
        for action in ("add model", "change owner", "edit api session", "edit parent", "omit stored run", "omit metric"):
            with self.subTest(action=action):
                self.bundle = deepcopy(baseline)
                for traversal in self.bundle["readbacks"]:
                    rows = traversal["pages"][1]["rows"]
                    model = next(row for row in rows if row["span_id"] == MODEL_SPANS[0])
                    log = next(row for row in rows if row["span_id"] == "stored-api-0")
                    if action == "add model":
                        outsider = deepcopy(model)
                        outsider["span_id"] = "unowned"
                        outsider["metadata"]["agent_id"] = "different-agent"
                        rows.append(outsider)
                    elif action == "change owner":
                        model["metadata"]["agent_id"] = "different-agent"
                    elif action == "edit api session":
                        log["metadata"]["session.id"] = NEW
                    elif action == "edit parent":
                        model["span_parents"] = ["outside-capture"]
                    elif action == "omit stored run":
                        log["metadata"].pop("pilot_run_id")
                    else:
                        rows.pop()
                self.invoke(3)

    def test_stored_model_start_must_be_within_original_task(self):
        baseline = deepcopy(self.bundle)
        for nanoseconds in (None, 19, 20, 21, 29, 30, 31):
            with self.subTest(nanoseconds=nanoseconds):
                self.bundle = deepcopy(baseline)
                for row in self.all_rows():
                    if row["span_id"] == MODEL_SPANS[0]:
                        if nanoseconds is None:
                            del row["metrics"]["start"]
                        else:
                            row["metrics"]["start"] = nanoseconds / 10**9
                self.invoke(0 if nanoseconds in (21, 29) else 3)
                self.export.unlink(missing_ok=True)
                self.manifest.unlink(missing_ok=True)

    def test_total_page_bound_requires_two_terminal_traversals(self):
        baseline = deepcopy(self.bundle)
        for first, second in ((0, 10), (9, 10), (10, 10), (10, 11)):
            with self.subTest(first=first, second=second):
                self.bundle = deepcopy(baseline)
                for traversal, count in zip(self.bundle["readbacks"], (first, second)):
                    rows = [row for page in traversal["pages"] for row in page["rows"]]
                    traversal["pages"] = paginate(rows, count)
                self.invoke(0 if first in (9, 10) and second == 10 else 3)
                self.export.unlink(missing_ok=True)
                self.manifest.unlink(missing_ok=True)

    def test_per_page_row_bound_on_two_complete_traversals(self):
        original_rows = len(self.all_rows()) // 2
        for total, page_count, expected in ((49, 1, 0), (50, 1, 0), (51, 1, 3), (499, 10, 0), (500, 10, 0)):
            with self.subTest(total=total, page_count=page_count):
                self.bundle = synthetic_bundle(self.path / f"spool-{total}", structural_rows=total - original_rows)
                for traversal in self.bundle["readbacks"]:
                    rows = [row for page in traversal["pages"] for row in page["rows"]]
                    traversal["pages"] = paginate(rows, page_count)
                self.invoke(expected)
                self.export.unlink(missing_ok=True)
                self.manifest.unlink(missing_ok=True)

    def test_malformed_values_are_invalid_input(self):
        baseline = deepcopy(self.bundle)
        witness = ("close_witness",)
        evidence = (*witness, "evidence")
        receipt = (*witness, "receipt")
        snapshot = (*evidence, "spool_at_drain")
        readback = ("readbacks", 1)
        page = (*readback, "pages", 1)
        model = (*page, "rows", 0)
        cases = {
            ("launch", "repository"): {},
            (*witness, "status"): 0,
            (*receipt, "complete_local"): "true",
            (*receipt, "pending_batches"): "0",
            (*receipt, "segment_run_ids", 0): 0,
            (*evidence, "startup_unix_ns"): "10",
            (*evidence, "receiver_closed"): "true",
            (*evidence, "forwarder_closed"): 1,
            (*evidence, "stop_scheduled_count"): True,
            (*evidence, "transcript_ordinals", 1): "2",
            (*evidence, "responses", 0, "input_tokens"): "11",
            (*snapshot, "batch_count"): "3",
            (*snapshot, "model_proofs", 0, "success"): 1,
            (*snapshot, "model_proofs", 0, "attempt_ordinals", 0): True,
            (*readback, "project_id"): False,
            (*page, "response_cursor"): 0,
            (*model, "span_id"): 2,
            (*model, "span_parents", 0): False,
            (*model, "span_attributes", "type"): [],
            (*model, "metadata", "session.id"): [OLD],
            (*model, "metadata", "success"): "true",
            (*model, "metadata", "input_tokens"): False,
            (*model, "metrics", "start"): "0.000000022",
        }
        for location, value in cases.items():
            with self.subTest(location=location):
                self.bundle = deepcopy(baseline)
                node = self.bundle
                for key in location[:-1]:
                    node = node[key]
                node[location[-1]] = value
                self.invoke(2)

    def test_well_typed_incomplete_witnesses(self):
        baseline = deepcopy(self.bundle)
        for field, value in (("receiver_closed", False), ("stop_scheduled_count", 1), ("startup_unix_ns", 25)):
            with self.subTest(field=field):
                self.bundle = deepcopy(baseline)
                self.bundle["close_witness"]["evidence"][field] = value
                self.invoke(3)
        self.bundle = baseline
        del self.bundle["close_witness"]["evidence"]["spool_at_drain"]["model_proofs"]
        self.invoke(3)

    def test_private_bundle_byte_bound(self):
        payload = json.dumps(self.bundle).encode()
        bound = 20 * 1024 * 1024
        for length in (bound - 1, bound, bound + 1):
            with self.subTest(length=length):
                self.source.write_bytes(payload + b" " * (length - len(payload)))
                self.source.chmod(0o600)
                self.invoke(0 if length <= bound else 2, write=False)
                self.export.unlink(missing_ok=True)
                self.manifest.unlink(missing_ok=True)

    def test_private_paths_and_existing_outputs(self):
        self.source.write_text(json.dumps(self.bundle))
        self.source.chmod(0o644)
        self.invoke(2, write=False)
        self.source.chmod(0o600)
        symlink = self.path / "redirect.json"
        symlink.symlink_to(self.source)
        self.invoke(2, source=symlink, write=False)
        self.invoke(2, source="relative.json", write=False)
        self.invoke(2, export=REPOSITORY / "projection-test-output.json", write=False)
        self.invoke(2, export=self.manifest, write=False)
        self.manifest.write_text("prior record")
        self.invoke(2, manifest=self.manifest, write=False)
        self.assertEqual("prior record", self.manifest.read_text())
        self.assertFalse(self.export.exists())

    def test_legacy_cloud_calibration_keeps_its_scope(self):
        export = whole_claude_cloud().source
        payload = json.dumps(export).encode()
        self.export.write_bytes(payload)
        self.manifest.write_text(json.dumps({"version": 1, "sessions": [{
            "session_id": "legacy", "role": "planning", "adapter": "claude-cloud",
            "source_version": "braintrust-whole-v1", "inventory": {
                "root_agent_id": "agent-root", "agent_ids": ["agent-root", "agent-child"], "complete": True,
            },
            "exports": [{"path": str(self.export), "sha256": hashlib.sha256(payload).hexdigest()}],
        }]}))
        self.assertEqual("hosted_native_clear", export["window"]["scope"])
        self.assertEqual("whole_session", self.collect()["coverage"])


if __name__ == "__main__":
    unittest.main()
