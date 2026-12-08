"""Exercise the observed Cloud analyzer with synthetic rows and offline transport."""

from contextlib import redirect_stderr, redirect_stdout
from email.message import Message
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError


SCRIPT = Path(__file__).resolve().parents[1] / "analyze-claude-cloud-usage.py"
HOST = "https://api-eu.braintrust.dev"
PROJECT_ID = "00000000-0000-4000-8000-000000000001"
PROJECT = {"id": PROJECT_ID, "name": "factory-telemetry-pilot", "deleted_at": None}
KEY = "synthetic-private-key"
RUN_ID = "factory-claude-cloud-" + "a" * 32
QUERY = (
    "SELECT span_id,span_parents,span_attributes,metadata,metrics "
    f"FROM project_logs('{PROJECT_ID}') WHERE metadata.pilot_run_id='{RUN_ID}' "
    "ORDER BY _pagination_key DESC LIMIT 50"
)
TOKEN_FIELDS = ("input_tokens", "cached_input_tokens", "cache_write_input_tokens",
                "uncached_input_tokens", "output_tokens")
TIP_FIELDS = {"pattern", "call_ordinals", "change", "measure", "quality_check"}
MODEL = "claude-synthetic"


def stored_row(span_id, name, kind, start, parents=None):
    return {"span_id": span_id, "span_parents": parents,
            "span_attributes": {"name": name, "type": kind},
            "metadata": {"pilot_run_id": RUN_ID}, "metrics": {"start": start}}


def model(span_id="a" * 16, source="sdk", start=100, counts=(10, 5, 3, 2, 1), parents=None):
    row = stored_row(span_id, "claude_code.llm_request", "llm", start, parents)
    inclusive, cached, written, uncached, output = counts
    row["metadata"].update(native_model=MODEL, query_source_safe=source, success=True,
                           request_id=f"req-synthetic-{span_id}", input_tokens=uncached)
    row["metadata"]["llm_request.context"] = "interaction"
    row["metrics"].update(prompt_tokens=inclusive, prompt_cached_tokens=cached,
                          prompt_cache_creation_tokens=written, completion_tokens=output)
    return row


class Response(io.BytesIO):
    def __init__(self, body, *, status=200, headers=()):
        super().__init__(body if isinstance(body, bytes) else json.dumps(body).encode("utf-8"))
        self.status = status
        self.headers = Message()
        for key, value in headers:
            self.headers[key] = value


def page(rows, *, cursor=None, headers=()):
    return Response({"data": rows, "cursor": cursor}, headers=headers)


class AnalysisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("analyze_claude_cloud_usage", SCRIPT)
        cls.analyzer = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.analyzer)

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.connection = Path(directory.name).resolve() / "synthetic-private-connection.json"
        self.connection.write_text(json.dumps({"api_url": HOST, "api_key": KEY, "project_id": PROJECT_ID}),
                                   encoding="utf-8")
        self.connection.chmod(0o600)

    def invoke(self, expected_exit, status, reason, *, pages=(), offsets=(), project=None,
               run_id=RUN_ID, connection=None, private=()):
        expected_requests = []
        responses = []
        if expected_exit != 2:
            expected_requests.append(("GET", f"{HOST}/v1/project/{PROJECT_ID}", None))
            responses.append(project if project is not None else Response(PROJECT))
        self.assertEqual(len(pages), len(offsets))
        for response, offset in zip(pages, offsets):
            expected_requests.append(("POST", f"{HOST}/btql", offset))
            responses.append(response)
        requests = []

        def fetch(request, timeout):
            index = len(requests)
            requests.append(request)
            self.assertLess(index, len(expected_requests), "Unexpected request or retry")
            method, url, offset = expected_requests[index]
            self.assertEqual(30, timeout)
            self.assertEqual(method, request.get_method())
            self.assertEqual(url, request.full_url)
            self.assertEqual(f"Bearer {KEY}", request.get_header("Authorization"))
            if method == "GET":
                self.assertIsNone(request.data)
            else:
                payload = json.loads(request.data)
                query = QUERY if offset is None else QUERY + " OFFSET '" + offset.replace("'", "''") + "'"
                self.assertEqual({"query", "fmt"}, set(payload))
                self.assertEqual("json", payload["fmt"])
                self.assertEqual(query, " ".join(payload["query"].split()))
            response = responses[index]
            if isinstance(response, Exception):
                raise response
            return response

        stdout, stderr = io.StringIO(), io.StringIO()
        with patch("urllib.request.build_opener") as opener, redirect_stdout(stdout), redirect_stderr(stderr):
            opener.return_value.open.side_effect = fetch
            code = self.analyzer.main(["--run-id", run_id, "--connection-file", str(connection or self.connection)])
        self.assertEqual(len(expected_requests), len(requests))
        self.assertEqual(expected_exit, code)
        if requests:
            handlers = [handler for call in opener.call_args_list for handler in call.args]
            self.assertTrue(any(type(handler).__name__ == "NoRedirect" for handler in handlers))
        combined = stdout.getvalue() + stderr.getvalue()
        for marker in (KEY, str(self.connection), PROJECT_ID, RUN_ID, *private):
            self.assertNotIn(marker, combined)
        report = json.loads(stdout.getvalue())
        envelope = {"schema": "factory-claude-cloud-analysis-v1", "status": status, "reason": reason,
                    "coverage": "observed_window" if code == 0 else None, "complete": False,
                    "whole_session_totals": None}
        self.assertEqual(set(envelope) | {"calls", "tool_execution_start_ms", "observed_tokens", "tips"}, set(report))
        self.assertEqual(envelope, {key: report[key] for key in envelope})
        self.assertIs(report["complete"], False)
        if code:
            self.assertEqual([], report["calls"])
            self.assertEqual([], report["tool_execution_start_ms"])
            self.assertIsNone(report["observed_tokens"])
            self.assertEqual([], report["tips"])
        return report

    def test_exact_read_is_private_and_bounded(self):
        first, second = "opaque='synthetic/+?", "synthetic-next/cursor=="
        headers = (("X-Bt-Cursor", first), ("x-bt-cursor", first))
        report = self.invoke(0, "observed", None, offsets=(None, first, second), private=(first, second),
                             pages=(page([model()], headers=headers),
                                    page([model("b" * 16)], cursor=second, headers=(("x-bt-cursor", second),)),
                                    Response({"data": []})))
        self.assertEqual(2, len(report["calls"]))

        for count in (49, 50, 51):
            with self.subTest(rows_per_page=count):
                rows = [model(f"{index:016x}") for index in range(count)]
                if count <= 50:
                    packet = self.invoke(0, "observed", None, pages=(page(rows),), offsets=(None,))
                    self.assertEqual(count, len(packet["calls"]))
                else:
                    self.invoke(3, "insufficient_evidence", "pagination_unverified",
                                pages=(page(rows),), offsets=(None,))

        for terminal in (True, False):
            with self.subTest(terminal_fourth_page=terminal):
                offsets = (None, "synthetic-page-2", "synthetic-page-3", "synthetic-page-4")
                next_cursors = (*offsets[1:], None if terminal else "synthetic-page-5")
                pages = tuple(page([model(f"{index:016x}") for index in range(start, start + 50)], cursor=cursor)
                              for start, cursor in zip(range(0, 200, 50), next_cursors))
                if terminal:
                    packet = self.invoke(0, "observed", None, pages=pages, offsets=offsets)
                    self.assertEqual(200, len(packet["calls"]))
                else:
                    self.invoke(3, "insufficient_evidence", "pagination_unverified", pages=pages, offsets=offsets)

        cursor_at_limit = "x" * 4096
        self.invoke(0, "observed", None, pages=(page([model()], cursor=cursor_at_limit), page([])),
                    offsets=(None, cursor_at_limit), private=(cursor_at_limit,))
        invalid_cursors = (
            (None, (("X-Bt-Cursor", first), ("x-bt-cursor", second))),
            (first, (("x-bt-cursor", second),)), ("x" * 4097, ()), ("line\nbreak", ()),
            ("", ()), (None, (("X-Bt-Cursor", ""), ("x-bt-cursor", ""))),
        )
        for index, (cursor, headers) in enumerate(invalid_cursors):
            with self.subTest(invalid_cursor_case=index):
                self.invoke(3, "insufficient_evidence", "pagination_unverified",
                            pages=(page([model()], cursor=cursor, headers=headers),), offsets=(None,),
                            private=(first, second, "x" * 4097, "line\\nbreak"))
        self.invoke(3, "insufficient_evidence", "pagination_unverified", offsets=(None, first),
                    pages=(page([model()], cursor=first), page([], cursor=first)), private=(first,))
        self.invoke(3, "insufficient_evidence", "no_model_spans", pages=(page([]),), offsets=(None,))

    def test_rejected_source_and_invalid_inputs(self):
        for project in ({**PROJECT, "name": "different-pilot"}, {**PROJECT, "id": "wrong-id"},
                        {**PROJECT, "deleted_at": "synthetic-deletion"}):
            with self.subTest(project=project):
                self.invoke(4, "source_error", "project_mismatch", project=Response(project))
        self.invoke(4, "source_error", "project_mismatch", project=Response(PROJECT, status=403))
        denial = HTTPError(f"{HOST}/btql", 403, KEY, Message(), io.BytesIO(KEY.encode()))
        redirect = Response({"data": [model()]}, status=302, headers=(("Location", "https://example.invalid/"),))
        malformed = (b'{"data":["synthetic-prompt"],', b'{"data":[],"data":[]}', b'{"data":[],"cursor":NaN}')
        for response in (denial, redirect, *(Response(body) for body in malformed)):
            with self.subTest(response=type(response).__name__):
                self.invoke(4, "source_error", "query_failed", pages=(response,), offsets=(None,),
                            private=("synthetic-prompt",))

        body = json.dumps({"data": [model()]}).encode("utf-8")
        for size in (1024 * 1024 - 1, 1024 * 1024, 1024 * 1024 + 1):
            with self.subTest(response_bytes=size):
                response = Response(body.ljust(size, b" "))
                if size <= 1024 * 1024:
                    self.invoke(0, "observed", None, pages=(response,), offsets=(None,))
                else:
                    self.invoke(4, "source_error", "query_failed", pages=(response,), offsets=(None,))

        foreign = model()
        foreign["metadata"]["pilot_run_id"] = "factory-claude-cloud-" + "b" * 32
        self.invoke(4, "source_error", "invalid_rows", pages=(page([foreign]),), offsets=(None,))
        for key, value in (("span_id", ""), ("span_parents", "parent"), ("span_attributes", {}),
                           ("metadata", []), ("metrics", [])):
            with self.subTest(invalid_row_field=key):
                row = {**model(), key: value}
                self.invoke(4, "source_error", "invalid_rows", pages=(page([row]),), offsets=(None,))
        self.invoke(2, "invalid_input", "invalid_arguments", run_id=RUN_ID + "' synthetic")
        self.invoke(2, "invalid_input", "invalid_arguments", connection=Path(self.connection.name))
        symlink = self.connection.with_name("synthetic-symlink.json")
        symlink.symlink_to(self.connection)
        self.invoke(2, "invalid_input", "invalid_arguments", connection=symlink, private=(str(symlink),))
        self.connection.chmod(0o644)
        self.invoke(2, "invalid_input", "invalid_arguments")

    def test_observed_calls_and_tips(self):
        interaction = stored_row("1" * 16, "claude_code.interaction", "task", 100)
        tool = stored_row("2" * 16, "claude_code.tool.execution", "task", 101, [interaction["span_id"]])
        task = model("3" * 16, "sdk", 100, (10, 5, 3, 2, 1), [interaction["span_id"]])
        classifier = model("4" * 16, "agent_classifier", 102, (8, 7, 0, 1, 2), [tool["span_id"]])
        suggestion = model("5" * 16, "prompt_suggestion", 104, (20, 18, 1, 1, 1), [task["span_id"]])
        logs = [stored_row(call["span_id"], "claude_code.api_request", "log", 99) for call in (task, suggestion)]
        for log, call in zip(logs, (task, suggestion)):
            log["metadata"].update({"event.name": "api_request", "request_id": call["metadata"]["request_id"]})
        rows = [suggestion, tool, classifier, interaction, task, *logs]
        report = self.invoke(0, "observed", None, pages=(page(rows),), offsets=(None,))
        for ordinal, (call, source, role, parent_kind, matched, counts) in enumerate(zip(
                report["calls"], ("sdk", "agent_classifier", "prompt_suggestion"),
                ("task", "classifier", "suggestion"), ("interaction", "tool_execution", "model_call"),
                (True, False, True), ((10, 5, 3, 2, 1), (8, 7, 0, 1, 2), (20, 18, 1, 1, 1))), 1):
            self.assertEqual({"ordinal": ordinal, "start_ms": (ordinal - 1) * 2000,
                              "model": MODEL, "source": source, "role": role, "context": "interaction",
                              "parent_kind": parent_kind, "success": True, "api_log_matched": matched,
                              "tokens": dict(zip(TOKEN_FIELDS, counts))}, call)
        self.assertEqual(3, len(report["calls"]))
        self.assertEqual([1000], report["tool_execution_start_ms"])
        self.assertEqual(dict(zip(TOKEN_FIELDS, (38, 30, 4, 4, 4))), report["observed_tokens"])
        self.assertEqual([("suggestion_followup", [3]), ("context_cache_creation", [1, 3])],
                         [(tip["pattern"], tip["call_ordinals"]) for tip in report["tips"]])
        for tip in report["tips"]:
            self.assertEqual(TIP_FIELDS, set(tip))
            for field in ("change", "measure", "quality_check"):
                self.assertIsInstance(tip[field], str)
                self.assertTrue(tip[field].strip())

        base = 1_750_000_000
        earlier = stored_row("hook", "claude_code.hook", "task", base)
        late_tool = stored_row("tool", "claude_code.tool.execution", "task", base + 0.0029)
        untimed_tool = stored_row("untimed-tool", "claude_code.tool.execution", "task", None)
        timed_second = model("b" * 16, "agent_classifier", base + 0.001)
        timed_first = model("a" * 16, "sdk", base + 0.001)
        untimed = model("c" * 16, "prompt_suggestion", None)
        rows = [timed_second, untimed_tool, untimed, earlier, late_tool, timed_first]
        report = self.invoke(0, "observed", None, pages=(page(rows),), offsets=(None,))
        self.assertEqual([("task", 1), ("classifier", 1), ("suggestion", None)],
                         [(call["role"], call["start_ms"]) for call in report["calls"]])
        self.assertEqual([2, None], report["tool_execution_start_ms"])

    def test_unknowns_and_privacy(self):
        defaults = {"source": "sdk", "role": "task", "start_ms": 0, "parent_kind": "unavailable",
                    "api_log_matched": False, "model": MODEL, "context": "interaction", "success": True}
        cases = (
            ("metadata", "query_source_safe", {"source": None, "role": "unknown"}, {}),
            ("metrics", "start", {"start_ms": None}, {}),
            ("metrics", "completion_tokens", {}, {"output_tokens": None}),
            ("metadata", "input_tokens", {}, {"uncached_input_tokens": None}),
            (None, "span_parents", {"parent_kind": "none"}, {}),
            ("metadata", "request_id", {"api_log_matched": None}, {}),
        )
        baseline = dict(zip(TOKEN_FIELDS, (10, 5, 3, 2, 1)))
        for group, field, optional, unknown_tokens in cases:
            with self.subTest(missing=field):
                row = model(parents=["unavailable-parent"])
                if group is None:
                    row[field] = None
                else:
                    del row[group][field]
                report = self.invoke(0, "observed", None, pages=(page([row]),), offsets=(None,))
                call = report["calls"][0]
                self.assertEqual({**defaults, **optional}, {key: call[key] for key in defaults})
                self.assertEqual({**baseline, **unknown_tokens}, call["tokens"])
                self.assertEqual(call["tokens"], report["observed_tokens"])

        max_count = 10**12
        token_cases = (
            ((3 * max_count, max_count, str(max_count), max_count, max_count),
             (3 * max_count, max_count, max_count, max_count, max_count)),
            ((3 * max_count - 1, max_count - 1, max_count, max_count, max_count - 1),
             (3 * max_count - 1, max_count - 1, max_count, max_count, max_count - 1)),
            ((3 * max_count + 1, max_count, max_count, max_count, 1), (None, max_count, max_count, max_count, 1)),
            ((10, max_count + 1, 3, 2, 1), (10, None, 3, 2, 1)),
            ((10, 5, max_count + 1, 2, 1), (10, 5, None, 2, 1)),
            ((10, 5, 3, max_count + 1, 1), (10, 5, 3, None, 1)),
            ((10, 5, 3, 2, max_count + 1), (10, 5, 3, 2, None)),
            ((10, 5, 3, 2, True), (10, 5, 3, 2, None)),
            ((11, 5, 3, 2, "1"), (None, None, None, None, 1)),
        )
        for counts, expected in token_cases:
            with self.subTest(counts=counts):
                rows = [model(counts=counts), model("b" * 16, counts=(0, 0, 0, 0, 0))]
                report = self.invoke(0, "observed", None, pages=(page(rows),), offsets=(None,))
                self.assertIn(dict(zip(TOKEN_FIELDS, expected)), [call["tokens"] for call in report["calls"]])
                self.assertEqual(dict(zip(TOKEN_FIELDS, expected)), report["observed_tokens"])

        for identity in ("span_id", "request_id"):
            with self.subTest(duplicate_identity=identity):
                first, second = model(), model("b" * 16)
                if identity == "request_id":
                    second["metadata"][identity] = first["metadata"][identity]
                else:
                    second[identity] = first[identity]
                self.invoke(4, "source_error", "invalid_rows", pages=(page([first, second]),), offsets=(None,))

        call = model()
        structure = stored_row(call["span_id"], "claude_code.tool.execution", "task", 99)
        next_page = "synthetic-second-page"
        for first, second in ((call, structure), (structure, call)):
            with self.subTest(first_span_type=first["span_attributes"]["type"]):
                self.invoke(4, "source_error", "invalid_rows", offsets=(None, next_page),
                            pages=(page([first], cursor=next_page), page([second], cursor="unused-page")))

        row = model(counts=(7, 5, 0, 2, 1))
        private = ("synthetic private raw prompt", "synthetic private response", "synthetic account identifier",
                   "synthetic private path /tmp/fake", "synthetic monetary marker", row["span_id"],
                   row["metadata"]["request_id"])
        row["metadata"].update(dict(zip(("prompt", "response", "account", "path", "spend"), private)))
        row["metadata"].update(native_model=private[0], query_source_safe=private[1], success="true")
        row["metadata"]["llm_request.context"] = private[2]
        result = self.invoke(0, "observed", None, pages=(page([row]),), offsets=(None,), private=private)
        self.assertEqual({"model": None, "source": None, "role": "unknown", "context": None, "success": None},
                         {key: result["calls"][0][key] for key in ("model", "source", "role", "context", "success")})
        self.assertEqual([], result["tips"])
        self.invoke(4, "source_error", "invalid_rows", pages=(page([{**row, "input": private[0]}]),),
                    offsets=(None,), private=private)
