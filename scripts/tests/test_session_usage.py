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
        self.reject(self.observed_session({**cloud, "producer_version": "2.1.336"}, adapter="claude-cloud"))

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


if __name__ == "__main__":
    unittest.main()
