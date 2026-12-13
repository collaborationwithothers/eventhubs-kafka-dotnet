"""Exercise the local Claude Code read-back analyzer with synthetic rows and an offline Braintrust stub."""

from contextlib import redirect_stderr, redirect_stdout
from email.message import Message
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest
import urllib.error
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "analyze-claude-local-usage.py"
REPO_ROOT = SCRIPT.parents[1]
HOST = "https://api-eu.braintrust.dev"
PROJECT_ID = "00000000-0000-4000-8000-000000000001"
PROJECT = {"id": PROJECT_ID, "name": "factory-telemetry-pilot", "deleted_at": None}
KEY = "synthetic-private-key"
SESSION = "11111111-2222-3333-4444-555555555555"
REPO = "https://github.com/collaborationwithothers/eventhubs-kafka-dotnet"
SINCE = "2026-12-11T10:00:00Z"
UNTIL = "2026-12-11T11:00:00Z"
PACKET_KEYS = {"schema", "status", "reason", "recorded_on", "claude_code_version", "surface", "session_sha256", "calls",
               "tokens", "agents", "split_events", "split_raw", "startup_split_raw", "rank_check", "field_check"}
PARTS = ("startup", "file_reads", "tool_output", "assistant", "user")
MAIN = "repl_main_thread"


def query_text(offset=None, since=SINCE, until=UNTIL, session=SESSION):
    text = (f"SELECT id,created,span_attributes,input,output,error,context,metadata,metrics "
            f"FROM project_logs('{PROJECT_ID}') WHERE created >= '{since}' AND created < '{until}' "
            f"AND metadata.\"session.id\" = '{session}' ORDER BY _pagination_key DESC LIMIT 50")
    return text if offset is None else text + " OFFSET '" + offset.replace("'", "''") + "'"


class Response(io.BytesIO):
    def __init__(self, body, *, status=200, headers=()):
        super().__init__(body if isinstance(body, bytes) else json.dumps(body).encode("utf-8"))
        self.status = status
        self.headers = Message()
        for key, value in headers:
            self.headers[key] = value
        self.cursor = None


def page(rows, cursor=None):
    response = Response({"data": rows, "cursor": cursor})
    response.cursor = cursor
    return response


def http_error(code, retry_after=None):
    headers = Message()
    if retry_after is not None:
        headers["Retry-After"] = retry_after
    return urllib.error.HTTPError(HOST + "/btql", code, "synthetic", headers, io.BytesIO())


class FakeClock:
    """Stands in for the analyzer's `time`: it starts at 0 and moves only when the analyzer sleeps."""

    def __init__(self):
        self.now = 0
        self.sleeps = []

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.now += seconds


_clock = [0]
DESKTOP = "claude-code-desktop"


def resource(service=DESKTOP, **attributes):
    """A Braintrust row context as stored for a Claude Code log event, with the resource `service.name`."""
    return {"otel": {"resource": {"attributes": {"service.name": service, **attributes}}}}


def row(event, *, session=SESSION, repo=REPO, nested=False, context=None, **fields):
    _clock[0] += 1
    stamp = f"2026-12-11T10:{_clock[0] // 60 % 60:02d}:{_clock[0] % 60:02d}Z"
    metadata = {"event.name": event, "event.timestamp": stamp, "event.sequence": _clock[0],
                "app.version": "2.1.341"}
    if session is not None:
        metadata["session.id"] = session
    if repo is not None:
        metadata["vcs.repository.url.full"] = repo
    metadata.update(fields)
    if nested:
        metadata = {key: value for key, value in metadata.items() if not key.startswith(("session.", "vcs."))}
        metadata["session"] = {"id": session}
        metadata["vcs"] = {"repository": {"url": {"full": repo}}}
    return {"id": f"row-{_clock[0]}", "created": stamp, "input": None, "output": None, "error": None,
            "context": resource() if context is None else context, "metadata": metadata, "metrics": None}


def api(request_id, *, source=MAIN, tokens=(250, 10, 500, 250), agent=None, name=None, session=SESSION,
        repo=REPO, nested=False, context=None, **fields):
    values = dict(model="claude-synthetic", input_tokens=tokens[0], output_tokens=tokens[1],
                  cache_read_tokens=tokens[2], cache_creation_tokens=tokens[3], request_id=request_id,
                  query_source=source)
    if agent is not None:
        values["agent_id"] = agent
    if name is not None:
        values["agent.name"] = name
    values.update(fields)
    return row("api_request", session=session, repo=repo, nested=nested, context=context, **values)


def prompt(length=40):
    return row("user_prompt", prompt_length=length, **{"prompt.id": "prompt-synthetic"})


def result(tool="Bash", size=400, agent=None):
    values = dict(tool_name=tool, tool_use_id="tool-synthetic", tool_result_size_bytes=size, success=True)
    if agent is not None:
        values["agent_id"] = agent
    return row("tool_result", **values)


def ser(value):
    return len(json.dumps(value, ensure_ascii=False, separators=(",", ":")))


def pad_to(make, target):
    base = ser(make(0))
    if target < base:
        raise AssertionError(f"target {target} below minimum {base}")
    value = make(target - base)
    assert ser(value) == target
    return value


def text_block(text):
    return {"type": "text", "text": text}


def first_message(text):
    return {"role": "user", "content": [text_block(text)]}


def make_body(startup, file_reads, tool_output, assistant, user, *, repl=False):
    tools, message = [], first_message("first prompt")
    system = pad_to(lambda n: "x" * n, startup - ser(tools) - ser(message))
    uses = [{"type": "tool_use", "id": "t1", "name": "Read", "input": {}},
            {"type": "tool_use", "id": "t2", "name": "Bash", "input": {}}]
    if repl:
        uses.append({"type": "tool_use", "id": "t3", "name": "REPL", "input": {}})
    blocks = [pad_to(lambda n: {"type": "tool_result", "tool_use_id": "t1", "content": "x" * n}, file_reads),
              pad_to(lambda n: {"type": "tool_result", "tool_use_id": "t2", "content": "x" * n}, tool_output)]
    if user:
        blocks.append(pad_to(lambda n: text_block("x" * n), user))
    return {"system": system, "tools": tools, "messages": [
        message,
        {"role": "assistant", "content": pad_to(lambda n: uses + [text_block("x" * n)], assistant)},
        {"role": "user", "content": blocks}]}


def thirds(total):
    return (total // 3, total // 3, total - 2 * (total // 3))


def json_chars(text):
    return len(json.dumps(text, ensure_ascii=False)) - 2


def sized_text(header, chars, *, trailing_newline):
    """Text that starts with `header`, ends with a newline when asked, and has `chars` JSON-string characters."""
    ending = "\n" if trailing_newline else ""
    return header + "\n" + "x" * (chars - json_chars(header + "\n" + ending)) + ending


class AnalyzerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("analyze_claude_local_usage", SCRIPT)
        cls.analyzer = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.analyzer)

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.connection = self.root / "synthetic-private-connection.json"
        self.connection.write_text(json.dumps({"api_url": HOST, "api_key": KEY, "project_id": PROJECT_ID}),
                                   encoding="utf-8")
        self.connection.chmod(0o600)
        self.raw = self.root / "raw"
        self.raw.mkdir()
        self.raw.chmod(0o700)
        self.work = self.root / "work"
        self.work.mkdir()
        self.index = []

    # -- helpers ---------------------------------------------------------------------------------

    def request_file(self, request_id, body):
        path = self.raw / f"{request_id}.request.json"
        path.write_text(json.dumps(body), encoding="utf-8")
        return str(path)

    def index_row(self, request_id, body=None, *, session=SESSION, file=None, message_id=None, response=None):
        path = file or self.request_file(request_id, body if body is not None else {})
        item = {"session_id": session, "request_id": request_id, "request_file": path}
        if message_id is not None:
            item["message_id"] = message_id
        if response is not None:
            item["response_file"] = self.response_file(request_id, response)
        self.index.append(item)

    def response_file(self, request_id, body):
        path = self.raw / f"{request_id}.response.json"
        path.write_text(json.dumps(body), encoding="utf-8")
        return str(path)

    def write_index(self):
        (self.raw / "index.jsonl").write_text("".join(json.dumps(item) + "\n" for item in self.index),
                                              encoding="utf-8")

    def invoke(self, expected_exit, pages=(), *, raw=False, extra=(), project=None, session=SESSION,
               since=SINCE, until=UNTIL, connection=None, private=()):
        expected_requests = 0 if expected_exit == 2 else 1 + len(pages)
        offsets, cursor = [], None
        for item in pages:
            offsets.append(cursor)
            if not isinstance(item, urllib.error.HTTPError):
                cursor = item.cursor
        responses = [project if project is not None else Response(PROJECT)] + list(pages)
        requests = []
        self.clock, self.starts, self.queries = FakeClock(), [], []

        def fetch(request, timeout):
            index = len(requests)
            requests.append(request)
            self.assertLess(index, expected_requests, "Unexpected request")
            self.assertEqual(30, timeout)
            self.assertEqual(f"Bearer {KEY}", request.get_header("Authorization"))
            if index == 0:
                self.assertEqual(("GET", f"{HOST}/v1/project/{PROJECT_ID}"), (request.get_method(), request.full_url))
            else:
                self.assertEqual(("POST", f"{HOST}/btql"), (request.get_method(), request.full_url))
                payload = json.loads(request.data)
                self.assertEqual({"query", "fmt"}, set(payload))
                self.assertEqual(query_text(offsets[index - 1], since, until, session),
                                 " ".join(payload["query"].split()))
                self.starts.append(self.clock.now)
                self.queries.append(payload["query"])
            if isinstance(responses[index], urllib.error.HTTPError):
                raise responses[index]
            return responses[index]

        argv = ["--session-id", session, "--since", since, "--until", until,
                "--connection-file", str(connection or self.connection)]
        if raw:
            self.write_index()
            argv += ["--raw-dir", str(self.raw), "--workdir", str(self.work)]
        argv += list(extra)
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch("urllib.request.build_opener") as opener, patch.object(self.analyzer, "time", self.clock), \
                redirect_stdout(stdout), redirect_stderr(stderr):
            opener.return_value.open.side_effect = fetch
            code = self.analyzer.main(argv)
        self.assertEqual(expected_requests, len(requests))
        self.assertEqual(expected_exit, code)
        combined = stdout.getvalue() + stderr.getvalue()
        for marker in (KEY, str(self.connection), PROJECT_ID, SESSION, str(self.raw), str(self.work), *private):
            self.assertNotIn(marker, combined)
        packet = json.loads(stdout.getvalue())
        self.assertEqual(PACKET_KEYS, set(packet))
        return packet

    def base_rows(self):
        return [prompt(), result()]

    # -- requirements ----------------------------------------------------------------------------

    def test_agents_partition(self):
        rows = self.base_rows() + [api(f"m{n}", tokens=(10, 20, 30, 40)) for n in range(3)]
        rows += [api("a1-1", source="agent.custom", agent="a1", tokens=(10, 20, 30, 40)),
                 api("a1-2", source="agent.custom", agent="a1", name="plan-checker", tokens=(10, 20, 30, 40)),
                 api("a2-1", source="agent.custom", agent="a2", tokens=(10, 20, 30, 40))]
        packet = self.invoke(0, [page(rows)])
        self.assertEqual("observed", packet["status"])
        self.assertEqual(6, packet["calls"])
        self.assertEqual({"input": 60, "output": 120, "cache_read": 180, "cache_creation": 240}, packet["tokens"])
        by_label = {item["label"]: item for item in packet["agents"]}
        self.assertEqual({"main": 3, "plan-checker": 2, "unnamed": 1}, {k: v["calls"] for k, v in by_label.items()})
        self.assertIsNone(by_label["main"]["agent_sha256"])
        self.assertEqual(hashlib.sha256(b"a1").hexdigest(), by_label["plan-checker"]["agent_sha256"])
        self.assertEqual(packet["calls"], sum(item["calls"] for item in packet["agents"]))
        for name in ("input", "output", "cache_read", "cache_creation"):
            self.assertEqual(packet["tokens"][name], sum(item["tokens"][name] for item in packet["agents"]))
        self.assertEqual(hashlib.sha256(SESSION.encode()).hexdigest(), packet["session_sha256"])
        self.assertEqual("2.1.341", packet["claude_code_version"])

        late = api("a1-1", source="agent.custom", agent="a1", name="first-name")
        late["metadata"]["event.timestamp"] = "2026-12-11T10:00:01Z"
        early = api("a1-2", source="agent.custom", agent="a1", name="plan-checker")
        early["metadata"]["event.timestamp"] = "2026-12-11T10:00:00Z"
        packet = self.invoke(0, [page(self.base_rows() + [api("m0"), late, early])])
        self.assertEqual({"main", "plan-checker"}, {item["label"] for item in packet["agents"]})

    def test_field_drift(self):
        rows = self.base_rows() + [api(f"m{n}", tokens=(10, 20, 30, 40)) for n in range(3)]
        rows += [api("a1-1", source="agent.custom", agent="a1", tokens=(10, 20, 30, 40)),
                 api("a1-2", source="agent.custom", agent="a1", name="plan-checker", tokens=(10, 20, 30, 40)),
                 api("a2-1", source="agent.custom", agent="a2", tokens=(10, 20, 30, 40))]
        del rows[2]["metadata"]["cache_read_tokens"]
        packet = self.invoke(5, [page(rows)])
        self.assertEqual("observed", packet["status"])
        self.assertEqual({"status": "failed", "missing": ["api_request:cache_read_tokens"]}, packet["field_check"])
        packet = self.invoke(5, [page([prompt(), api("m0")])])
        self.assertEqual({"status": "failed", "missing": ["tool_result:*"]}, packet["field_check"])
        packet = self.invoke(0, [page(self.base_rows() + [api("m0")])])
        self.assertEqual({"status": "passed", "missing": []}, packet["field_check"])

    def test_window_checks(self):
        for since, until in (("2026-12-11T10:00:00", UNTIL), (SINCE, SINCE),
                             ("2026-12-11T10:00:00Z", "2026-12-12T10:00:01Z"), (UNTIL, SINCE)):
            with self.subTest(since=since, until=until):
                packet = self.invoke(2, since=since, until=until)
                self.assertEqual("invalid_input", packet["status"])
        packet = self.invoke(3, [page([])], since=SINCE, until="2026-12-12T10:00:00Z")
        self.assertEqual("insufficient_evidence", packet["status"])

    def test_pagination_cap(self):
        pages = [page([], cursor=f"cursor-{number}") for number in range(200)]
        packet = self.invoke(3, pages)
        self.assertEqual("insufficient_evidence", packet["status"])

    def test_token_forms(self):
        rows = self.base_rows() + [api("m0", tokens=(12, 1, 1, 1)), api("m1", tokens=("12", 1, 1, 1))]
        packet = self.invoke(0, [page(rows)])
        self.assertEqual(24, packet["tokens"]["input"])
        packet = self.invoke(4, [page(self.base_rows() + [api("m0", tokens=(12.5, 1, 1, 1))])])
        self.assertEqual("source_error", packet["status"])

    def test_packet_privacy(self):
        secret = "synthetic-prompt-text /Users/synthetic-home/private-dir"
        rows = self.base_rows() + [api("request-synthetic-one"),
                                   api("request-synthetic-two", source="agent.custom", agent="agent-synthetic-one")]
        for item in rows:
            item["input"], item["output"] = secret, secret
            item["context"] = resource(**{"process.owner": "synthetic-owner", "host.arch": "synthetic-arch"})
        self.index_row("request-synthetic-one", make_body(3000, 600, 300, 300, 100))
        self.index_row("request-synthetic-two", make_body(3000, 600, 300, 300, 100))
        packet = self.invoke(0, [page(rows)], raw=True,
                             private=(secret, "synthetic-owner", "synthetic-arch", "synthetic-home",
                                      "request-synthetic", "agent-synthetic",
                                      "prompt-synthetic", "tool-synthetic", rows[0]["id"]))
        self.assertEqual(PACKET_KEYS, set(packet))

    def test_session_id_format(self):
        for value in ("abc'--", "a" * 129, ""):
            with self.subTest(session=value[:10]):
                self.assertEqual("invalid_input", self.invoke(2, session=value)["status"])

    def test_private_paths(self):
        packet = self.invoke(2, connection="relative-connection.json")
        self.assertEqual("invalid_input", packet["status"])
        inside = Path(tempfile.mkdtemp(dir=REPO_ROOT)).resolve()
        self.addCleanup(shutil.rmtree, inside, True)
        inside.chmod(0o700)
        (inside / "index.jsonl").write_text("", encoding="utf-8")
        self.assertEqual("invalid_input", self.invoke(2, extra=["--raw-dir", str(inside), "--workdir", str(self.work)])["status"])
        self.assertEqual("invalid_input", self.invoke(2, extra=["--raw-dir", "relative-dir", "--workdir", str(self.work)])["status"])

    def test_response_cap(self):
        oversized = Response(b" " * (8 * 1024 * 1024 + 1))
        self.assertEqual("source_error", self.invoke(4, [oversized])["status"])

    def test_dotted_key_lookup(self):
        for nested, expected in ((False, 0), (True, 0)):
            with self.subTest(nested=nested):
                rows = self.base_rows() + [api("m0", nested=nested)]
                self.assertEqual(1, self.invoke(expected, [page(rows)])["calls"])
        absent = self.base_rows() + [api("m0", session=None)]
        packet = self.invoke(5, [page(absent)])
        self.assertEqual("observed", packet["status"])
        self.assertEqual(["api_request:*"], packet["field_check"]["missing"])
        packet = self.invoke(3, [page([api("m0", session=None)])])
        self.assertEqual("insufficient_evidence", packet["status"])

    def test_foreign_rows_skipped(self):
        rows = self.base_rows() + [api(f"m{n}", tokens=(10, 20, 30, 40)) for n in range(3)]
        rows += [api("a1-1", source="agent.custom", agent="a1", tokens=(10, 20, 30, 40)),
                 api("a1-2", source="agent.custom", agent="a1", name="plan-checker", tokens=(10, 20, 30, 40)),
                 api("a2-1", source="agent.custom", agent="a2", tokens=(10, 20, 30, 40))]
        expected = self.invoke(0, [page(rows)])
        foreign = [api("x1", session="other-session"),
                   api("x2", repo="https://github.com/example-org/other"), api("x3", repo=None)]
        self.assertEqual(expected, self.invoke(0, [page(rows + foreign)]))

    def test_desktop_session_without_route(self):
        rows = self.base_rows() + [api("m0"), api("m1")]
        for item in rows:
            self.assertNotIn("factory_route", item["metadata"])
        packet = self.invoke(0, [page(rows)])
        self.assertEqual("desktop", packet["surface"])
        self.assertEqual(2, packet["calls"])
        self.assertEqual("factory-claude-local-usage-v2", packet["schema"])

    def test_terminal_session(self):
        # Live terminal rows carry `service.name` under the context only, not in metadata.
        rows = [prompt(), result(), api("m0"), api("m1")]
        for item in rows:
            item["context"] = resource("claude-code")
            self.assertNotIn("service.name", item["metadata"])
        packet = self.invoke(0, [page(rows)])
        self.assertEqual("terminal", packet["surface"])
        self.assertEqual({"status": "passed", "missing": []}, packet["field_check"])

    def test_mixed_surface(self):
        rows = self.base_rows() + [api("m0"), api("m1", context=resource("claude-code"))]
        packet = self.invoke(5, [page(rows)])
        self.assertIsNone(packet["surface"])
        self.assertEqual({"status": "failed", "missing": ["resource:service.name:mixed"]}, packet["field_check"])

    def test_unknown_surface(self):
        def no_context_key():
            item = api("m1")
            del item["context"]
            return item

        cases = {"unknown value": lambda: api("m1", context=resource("other-service")),
                 "context null": lambda: {**api("m1"), "context": None},
                 "no context key": no_context_key,
                 "attributes not an object": lambda: api("m1", context={"otel": {"resource": {"attributes": []}}}),
                 "service name not a string": lambda: api("m1", context=resource(7)),
                 "no service name key": lambda: api("m1", context={"otel": {"resource": {"attributes": {}}}}),
                 "otel not an object": lambda: api("m1", context={"otel": "x"}),
                 "resource not an object": lambda: api("m1", context={"otel": {"resource": None}})}
        for label, make in cases.items():
            with self.subTest(label):
                packet = self.invoke(5, [page(self.base_rows() + [api("m0"), make()])])
                self.assertIsNone(packet["surface"])
                self.assertEqual({"status": "failed", "missing": ["resource:service.name"]}, packet["field_check"])

    def test_mixed_and_unknown_surface(self):
        rows = self.base_rows() + [api("m0"), api("m1", context=resource("claude-code")),
                                   api("m2", context=resource("other-service"))]
        packet = self.invoke(5, [page(rows)])
        self.assertIsNone(packet["surface"])
        self.assertEqual({"status": "failed", "missing": ["resource:service.name", "resource:service.name:mixed"]},
                         packet["field_check"])

    def test_route_value_ignored(self):
        rows = self.base_rows() + [api("m0", tokens=(10, 20, 30, 40)), api("m1", tokens=(10, 20, 30, 40))]
        expected = self.invoke(0, [page(rows)])
        for item in rows:
            item["metadata"]["factory_route"] = "other-route"
        self.assertEqual(expected, self.invoke(0, [page(rows)]))

    def test_workdir_pairing(self):
        self.assertEqual("invalid_input", self.invoke(2, extra=["--raw-dir", str(self.raw)])["status"])
        self.assertEqual("invalid_input", self.invoke(2, extra=["--workdir", str(self.work)])["status"])

    def test_workdir_checks(self):
        for value in ("relative-work", str(self.root / "missing")):
            with self.subTest(workdir=value):
                packet = self.invoke(2, extra=["--raw-dir", str(self.raw), "--workdir", value])
                self.assertEqual("invalid_input", packet["status"])

    # -- context split ---------------------------------------------------------------------------

    def main_events(self, startup, read_bytes, other_bytes, outputs, prompt_length, *, source=MAIN):
        total = startup
        tokens = (total // 4, 0, total // 2, total - total // 4 - total // 2)
        rows = [prompt()]
        rows.append(api("r1", source=source, tokens=tokens[:1] + (outputs[0],) + tokens[2:]))
        rows += [result("Read", read_bytes), result("Bash", other_bytes), prompt(prompt_length)]
        rows.append(api("r2", source=source, tokens=tokens[:1] + (outputs[1],) + tokens[2:]))
        rows.append(api("r3", source=source, tokens=tokens[:1] + (outputs[2],) + tokens[2:]))
        return rows

    def main_bodies(self, shares, total=100000):
        parts = {part: thirds(round(total * shares[part] / 100)) for part in PARTS}
        for number in range(3):
            self.index_row(f"r{number + 1}", make_body(*(parts[part][number] for part in PARTS)))

    def run_split(self, shares, events, expected_exit, **extra):
        self.index.clear()
        self.main_bodies(shares)
        rows = self.main_events(*events)
        return self.invoke(expected_exit, [page(rows + extra.get("more", []))], raw=True)

    def test_split_and_rank(self):
        ranked = dict(startup=50, file_reads=30, tool_output=15, assistant=4, user=1)
        events_same = (2000, 8000, 4000, (400, 0, 0), 400)
        events_swapped = (1000, 8000, 4000, (400, 0, 0), 400)
        packet = self.run_split(ranked, events_same, 0)
        self.assertEqual({"startup": 50.0, "file_reads": 30.0, "tool_output": 15.0, "assistant": 4.0, "user": 1.0},
                         packet["split_raw"])
        self.assertEqual({"startup": 46.2, "file_reads": 30.8, "tool_output": 15.4, "assistant": 6.2, "user": 1.5},
                         packet["split_events"])
        self.assertEqual("passed", packet["rank_check"]["status"])
        self.assertEqual([], packet["rank_check"]["settled_by_raw"])
        self.assertEqual(["startup", "file_reads", "tool_output"], packet["rank_check"]["raw_top3"])

        near = dict(startup=40, file_reads=38.5, tool_output=15, assistant=5, user=1.5)
        packet = self.run_split(near, events_swapped, 0)
        self.assertEqual("passed", packet["rank_check"]["status"])
        self.assertEqual([["startup", "file_reads"]], packet["rank_check"]["settled_by_raw"])

        other_first = (500, 1000, 40000, (400, 0, 0), 400)
        self.assertEqual("failed", self.run_split(ranked, other_first, 5)["rank_check"]["status"])

        fourth = dict(startup=40, file_reads=37, tool_output=12, assistant=11, user=0)
        events_fourth = (2000, 8000, 1000, (1500, 0, 0), 400)
        packet = self.run_split(fourth, events_fourth, 0)
        self.assertEqual([["tool_output", "assistant"]], packet["rank_check"]["settled_by_raw"])
        self.assertEqual(["startup", "file_reads", "assistant"], packet["rank_check"]["events_top3"])

        exact = dict(startup=40, file_reads=37, tool_output=12, assistant=11, user=0)
        self.assertEqual("failed", self.run_split(exact, events_swapped, 5)["rank_check"]["status"])
        under = dict(startup=40, file_reads=37.1, tool_output=12, assistant=10.9, user=0)
        packet = self.run_split(under, events_swapped, 0)
        self.assertEqual([["startup", "file_reads"]], packet["rank_check"]["settled_by_raw"])
        packet = self.run_split(under, events_same, 0)
        self.assertEqual([], packet["rank_check"]["settled_by_raw"])
        self.assertEqual("passed", packet["rank_check"]["status"])

        title = [api("t1", source="generate_session_title")]
        self.index.clear()
        self.main_bodies(ranked)
        self.index_row("t1", {"system": "x" * 5000})
        packet = self.invoke(0, [page(self.main_events(*events_same) + title)], raw=True)
        self.assertEqual({"startup": 50.0, "file_reads": 30.0, "tool_output": 15.0, "assistant": 4.0, "user": 1.0},
                         packet["split_raw"])
        self.assertEqual({"startup": 46.2, "file_reads": 30.8, "tool_output": 15.4, "assistant": 6.2, "user": 1.5},
                         packet["split_events"])
        self.assertEqual(0, packet["rank_check"]["raw_unmatched"])
        self.index_row("ghost", {"system": "x" * 5000})
        packet = self.invoke(0, [page(self.main_events(*events_same) + title)], raw=True)
        self.assertEqual(1, packet["rank_check"]["raw_unmatched"])
        self.assertEqual(50.0, packet["split_raw"]["startup"])

    def test_event_startup_is_counted_once_per_request(self):
        rows = [prompt(), api("r1", tokens=(10, 20, 30, 60)), result("Read", 400), result("Bash", 80),
                prompt(40), api("r2", tokens=(15, 5, 45, 90))]
        packet = self.invoke(0, [page(rows)])
        # startup is the first request's 100 tokens, added for both requests; the second also adds the
        # running Read (100), other tool (20), earlier output (20) and later prompt (10) tokens.
        self.assertEqual({"startup": 57.1, "file_reads": 28.6, "tool_output": 5.7, "assistant": 5.7, "user": 2.9},
                         packet["split_events"])

    def test_startup_split(self):
        header = f"Contents of {self.work}/CLAUDE.md (project instructions):"
        document = sized_text(header, 300, trailing_newline=True)
        elsewhere = sized_text("Contents of /elsewhere/CLAUDE.md (other):", 300, trailing_newline=True)

        def two_blocks(text):
            return pad_to(lambda n: {"role": "user", "content": [text_block(text), text_block("x" * n)]}, 400)

        second = sized_text("Contents of /elsewhere/CLAUDE.md (other):", 400 - ser(first_message("")) - 300,
                            trailing_newline=False)
        cases = {"inside": two_blocks(document), "outside": two_blocks(elsewhere),
                 "followed": first_message(document + second)}
        expected = {"inside": (60.0, 30.0, 10.0), "outside": (60.0, 0.0, 40.0), "followed": (60.0, 30.0, 10.0)}
        for name, message in cases.items():
            with self.subTest(case=name):
                self.index.clear()
                self.assertEqual(400, ser(message))
                body = {"system": "x" * (600 - 2 - 2), "tools": [], "messages": [message]}
                self.assertEqual(600, ser(body["system"]) + ser(body["tools"]))
                self.index_row("r1", body)
                packet = self.invoke(0, [page([prompt(), api("r1"), result()])], raw=True)
                values = packet["startup_split_raw"]
                self.assertEqual(expected[name],
                                 (values["system_and_tools"], values["repository_documents"], values["other"]))
        self.index.clear()
        packet = self.invoke(0, [page([prompt(), api("r1"), result()])])
        self.assertIsNone(packet["startup_split_raw"])
        self.assertIsNone(packet["split_raw"])
        self.assertEqual("not_run", packet["rank_check"]["status"])
        self.assertIsNone(packet["rank_check"]["main_raw_requests"])

    def paged(self, rows):
        chunks = [rows[start:start + 50] for start in range(0, len(rows), 50)]
        return [page(chunk, cursor=f"c{number}" if number + 1 < len(chunks) else None)
                for number, chunk in enumerate(chunks)]

    def test_raw_index_errors_without_links(self):
        """Inputs with no thread link keep the base commit's answers (R11)."""
        with self.subTest("unhashable_request_id"):
            self.index.clear()
            self.index_row("m1", make_body(3000, 600, 300, 300, 100))
            self.index[0]["request_id"] = ["m1"]
            packet = self.invoke(4, [page(self.base_rows() + [api("m1")])], raw=True, private=("Traceback",))
            self.assertEqual(("source_error", "raw_invalid"), (packet["status"], packet["reason"]))
        with self.subTest("cap_before_path"), patch.object(self.analyzer, "MAX_RAW_FILES", 0):
            self.index.clear()
            self.index.append({"session_id": SESSION, "request_id": "m1", "request_file": str(self.raw / "absent")})
            packet = self.invoke(0, [page(self.base_rows() + [api("m1")])], raw=True)
            self.assertEqual("raw_cap", packet["reason"])
            self.assertEqual("not_run", packet["rank_check"]["status"])

    def test_cap_before_request_file_type(self):
        with patch.object(self.analyzer, "MAX_RAW_FILES", 1):
            self.index.clear()
            self.index_row("m1", make_body(3000, 600, 300, 300, 100))
            self.index.append({"session_id": SESSION, "request_id": "m2", "request_file": 5})
            packet = self.invoke(0, [page(self.base_rows() + [api("m1"), api("m2")])], raw=True)
            self.assertEqual("raw_cap", packet["reason"])

    def test_chain_reads_counted_file_within_budget(self):
        """A chain that meets a counted request's file before its row still checks the byte budget."""
        self.index.clear()
        later = {"previous_message_id": "msg_0", "messages": [first_message("next")]}
        self.index_row("rA", later, message_id="msg_1")
        self.index_row("rB", None, file=str(self.raw / "big.request.json"), message_id="msg_0",
                       response={"id": "msg_0", "content": []})
        (self.raw / "big.request.json").write_text("{" + "x" * 5000, encoding="utf-8")
        self.write_index()
        budget = (self.raw / "index.jsonl").stat().st_size + (self.raw / "rA.request.json").stat().st_size + 1000
        with patch.object(self.analyzer, "MAX_RAW_BYTES", budget):
            packet = self.invoke(0, [page(self.base_rows() + [api("rA"), api("rB")])], raw=True)
        self.assertEqual("raw_cap", packet["reason"])

    def test_chain_charges_counted_files(self):
        """A counted file reached first through a thread takes a file slot and its bytes before it is read."""
        def linked(previous):
            return {"previous_message_id": previous, "messages": [first_message("next")]}

        with self.subTest("file_cap"), patch.object(self.analyzer, "MAX_RAW_FILES", 1):
            self.index.clear()
            self.index_row("rA", linked("msg_B"), message_id="msg_A")
            self.index_row("rB", None, file=str(self.raw / "bad.request.json"), message_id="msg_B",
                           response={"id": "msg_B", "content": []})
            (self.raw / "bad.request.json").write_text("{bad", encoding="utf-8")
            packet = self.invoke(0, [page(self.base_rows() + [api("rA"), api("rB")])], raw=True)
            self.assertEqual("raw_cap", packet["reason"])
        with self.subTest("byte_budget"):
            self.index.clear()
            self.index_row("rA", linked("msg_B"), message_id="msg_A")
            self.index_row("rB", linked("msg_C"), message_id="msg_B", response={"id": "msg_B", "content": []})
            self.index_row("rC", None, file=str(self.raw / "bad.request.json"), message_id="msg_C",
                           response={"id": "msg_C", "content": []})
            (self.raw / "bad.request.json").write_text("{" + "x" * 499, encoding="utf-8")
            self.write_index()
            paid = sum((self.raw / name).stat().st_size
                       for name in ("index.jsonl", "rA.request.json", "rB.request.json", "rB.response.json"))
            # One byte short of rC's 500: enough only if rB's file were read without taking its bytes.
            with patch.object(self.analyzer, "MAX_RAW_BYTES", paid + 499):
                packet = self.invoke(0, [page(self.base_rows() + [api("rA"), api("rB"), api("rC")])], raw=True)
            self.assertEqual("raw_cap", packet["reason"])
        with self.subTest("chain_name_after_cap"), patch.object(self.analyzer, "MAX_RAW_FILES", 1):
            self.index.clear()
            self.index_row("rA", linked("msg_B"), message_id="msg_A")
            self.index.append({"session_id": SESSION, "request_id": "rB", "request_file": 5, "message_id": "msg_B",
                               "response_file": 5})
            packet = self.invoke(0, [page(self.base_rows() + [api("rA")])], raw=True)
            self.assertEqual("raw_cap", packet["reason"])

    def test_raw_cap(self):
        file = self.request_file("r0", {})
        ids = [f"r{number}" for number in range(4001)]
        for request_id in ids:
            self.index_row(request_id, file=file)
        packet = self.invoke(0, self.paged(self.base_rows() + [api(request_id) for request_id in ids]), raw=True)
        self.assertEqual("not_run", packet["rank_check"]["status"])
        self.assertEqual("raw_cap", packet["reason"])
        self.assertIsNone(packet["rank_check"]["main_raw_requests"])
        self.assertIsNone(packet["split_raw"])
        self.index.clear()
        for request_id in ids[:4000]:
            self.index_row(request_id, file=file)
        packet = self.invoke(5, self.paged(self.base_rows() + [api(request_id) for request_id in ids[:4000]]),
                             raw=True)
        self.assertIsNone(packet["reason"])

    def test_raw_coverage(self):
        ranked = dict(startup=50, file_reads=30, tool_output=15, assistant=4, user=1)
        events = (2000, 8000, 4000, (400, 0, 0), 400)
        self.assertEqual("passed", self.run_split(ranked, events, 0)["rank_check"]["status"])
        self.index.clear()
        self.index_row("r1", make_body(100000, 200, 200, 200, 200))
        packet = self.invoke(5, [page(self.main_events(*events))], raw=True)
        self.assertEqual("failed", packet["rank_check"]["status"])
        self.assertIsNone(packet["reason"])
        self.assertEqual(1, packet["rank_check"]["main_raw_requests"])

    def test_duplicate_index_row(self):
        ranked = dict(startup=50, file_reads=30, tool_output=15, assistant=4, user=1)
        self.index.clear()
        self.main_bodies(ranked)
        self.index.append(dict(self.index[0]))
        packet = self.invoke(4, [page(self.main_events(2000, 8000, 4000, (400, 0, 0), 400))], raw=True)
        self.assertEqual("source_error", packet["status"])
        self.assertEqual("raw_invalid", packet["reason"])

    def test_main_thread_count(self):
        ranked = dict(startup=50, file_reads=30, tool_output=15, assistant=4, user=1)
        packet = self.run_split(ranked, (2000, 8000, 4000, (400, 0, 0), 400), 0)
        self.assertEqual(3, packet["rank_check"]["main_raw_requests"])

        events = self.main_events(2000, 8000, 4000, (400, 0, 0), 400, source="sdk_main_thread")
        events += [api("s1", source="agent.custom", agent="a1", tokens=(500, 700, 1000, 500)),
                   result("Read", 8000, agent="a1"), result("Bash", 2000, agent="a1"),
                   api("s2", source="agent.custom", agent="a1", tokens=(500, 0, 1000, 500))]
        shares = dict(startup=40000, file_reads=20000, assistant=7000, tool_output=5000, user=0)
        for request_id in ("s1", "s2"):
            self.index_row(request_id, make_body(*(shares[part] // 2 for part in PARTS)))
        packet = self.invoke(0, [page(events)], raw=True)
        self.assertEqual(0, packet["rank_check"]["main_raw_requests"])
        self.assertIsNotNone(packet["split_raw"])
        self.assertIsNotNone(packet["startup_split_raw"])
        self.assertEqual("passed", packet["rank_check"]["status"])
        self.assertEqual(["startup", "file_reads", "assistant"], packet["rank_check"]["raw_top3"])

        packet = self.invoke(0, [page(events)])
        self.assertIsNone(packet["rank_check"]["main_raw_requests"])

    def test_code_mode(self):
        ranked = dict(startup=50, file_reads=30, tool_output=15, assistant=4, user=1)
        events = (2000, 8000, 4000, (400, 0, 0), 400)
        self.index.clear()
        self.main_bodies(ranked)
        counted = make_body(*(round(100000 * ranked[part] / 100) // 3 for part in PARTS), repl=True)
        self.index.pop(0)
        self.index_row("r1", counted)
        packet = self.invoke(0, [page(self.main_events(*events))], raw=True)
        self.assertEqual("not_run", packet["rank_check"]["status"])
        self.assertEqual("code_mode", packet["reason"])
        self.assertIsNotNone(packet["split_raw"])

        self.index.clear()
        self.main_bodies(ranked)
        self.index_row("t1", make_body(3000, 600, 300, 300, 100, repl=True))
        rows = self.main_events(*events) + [api("t1", source="generate_session_title")]
        packet = self.invoke(0, [page(rows)], raw=True)
        self.assertEqual("passed", packet["rank_check"]["status"])
        self.assertIsNone(packet["reason"])

    def test_unhashable_identifiers(self):
        bad = api("m0", agent=["not", "a", "string"])
        bad["metadata"]["request_id"] = ["not", "a", "string"]
        self.index_row("m0", make_body(3000, 600, 300, 300, 100))
        body = make_body(3000, 600, 300, 300, 100)
        body["messages"][1]["content"][0]["id"] = ["list"]
        self.index_row("m1", body)
        packet = self.invoke(0, [page(self.base_rows() + [bad, api("m1")])], raw=True)
        self.assertEqual("observed", packet["status"])

    def test_query_text(self):
        rows = self.base_rows() + [api("m0")]
        packet = self.invoke(0, [page(rows, cursor="a'b"), page([])])
        self.assertEqual(1, packet["calls"])

    # -- pacing and refusals ---------------------------------------------------------------------

    def one_call_pages(self):
        return [page(self.base_rows() + [api("m0")], cursor="a'b"), page([])]

    def test_pacing(self):
        rows = self.base_rows() + [api("m0")] + [prompt() for _ in range(1500)]
        self.assertEqual(1, self.invoke(0, self.paged(rows))["calls"])
        self.assertEqual([0] * 15 + [60] * 15 + [120], self.starts)
        self.assertEqual(120, sum(self.clock.sleeps))

    def test_resend_is_paced(self):
        empty = [page([], cursor=f"c{number}") for number in range(14)]
        self.invoke(0, empty + [http_error(429, "2")] + self.one_call_pages())
        self.assertEqual([2, 58], self.clock.sleeps)
        self.assertEqual([0] * 15 + [60] * 2, self.starts)

    def test_refusal_retry_after(self):
        packet = self.invoke(0, [http_error(429, "2")] + self.one_call_pages())
        self.assertEqual([2], self.clock.sleeps)
        self.assertEqual(self.queries[0], self.queries[1])
        self.assertEqual(1, packet["calls"])

    def test_refusal_default_wait(self):
        for value in (None, "", "abc", "0", "-1", "61", "Wed, 21 Oct 2026 07:28:00 GMT"):
            with self.subTest(retry_after=value):
                packet = self.invoke(0, [http_error(429, value)] + self.one_call_pages())
                self.assertEqual([60], self.clock.sleeps)
                self.assertEqual(1, packet["calls"])

    def test_refusal_header_bounds(self):
        for value, wait in (("0.255", 0.255), ("0.255 ", 0.255), ("60", 60)):
            with self.subTest(retry_after=value):
                packet = self.invoke(0, [http_error(429, value)] + self.one_call_pages())
                self.assertEqual([wait], self.clock.sleeps)
                self.assertEqual(1, packet["calls"])

    def test_refusals_at_the_caps(self):
        pages = [http_error(429)] * 3 + self.one_call_pages()
        self.assertEqual(1, self.invoke(0, pages)["calls"])
        pages = []
        for number in range(10):
            pages += [http_error(429), page([], cursor=f"c{number}")]
        self.assertEqual(1, self.invoke(0, pages + self.one_call_pages())["calls"])
        self.assertEqual([60] * 10, self.clock.sleeps)

    def test_refusal_cap_per_page(self):
        packet = self.invoke(4, [http_error(429)] * 4)
        self.assertEqual(("source_error", "rate_limited"), (packet["status"], packet["reason"]))
        self.assertEqual([60] * 3, self.clock.sleeps)

    def test_refusal_cap_per_run(self):
        pages = []
        for number in range(10):
            pages += [http_error(429), page([], cursor=f"c{number}")]
        packet = self.invoke(4, pages + [http_error(429)])
        self.assertEqual(("source_error", "rate_limited"), (packet["status"], packet["reason"]))
        self.assertEqual([60] * 10, self.clock.sleeps)

    def test_server_error_no_retry(self):
        packet = self.invoke(4, [http_error(500)])
        self.assertEqual(("source_error", "query_failed"), (packet["status"], packet["reason"]))
        self.assertEqual([], self.clock.sleeps)

    def test_project_refusal(self):
        packet = self.invoke(4, [], project=http_error(429, "1"))
        self.assertEqual("project_mismatch", packet["reason"])
        self.assertEqual([], self.clock.sleeps)

    def test_project_mismatch(self):
        packet = self.invoke(4, [], project=Response({**PROJECT, "name": "different"}))
        self.assertEqual("project_mismatch", packet["reason"])

    # -- main thread, field check and message threads ----------------------------------------------

    def test_main_thread_sources(self):
        with self.subTest("mixed"):
            self.index.clear()
            for request_id in ("m1", "m2"):
                self.index_row(request_id, make_body(3000, 600, 300, 300, 100))
            rows = self.base_rows() + [api("m1", source="sdk", tokens=(250, 0, 500, 250)),
                                       api("m2", tokens=(250, 0, 500, 250))]
            packet = self.invoke(0, [page(rows)], raw=True)
            self.assertEqual("passed", packet["rank_check"]["status"])
            self.assertEqual(2, packet["rank_check"]["main_raw_requests"])
        with self.subTest("sdk_events"):
            self.index.clear()
            self.main_bodies(dict(startup=50, file_reads=30, tool_output=15, assistant=4, user=1))
            rows = self.main_events(2000, 8000, 4000, (400, 0, 0), 400, source="sdk")
            packet = self.invoke(0, [page(rows)], raw=True)
            self.assertEqual({"startup": 46.2, "file_reads": 30.8, "tool_output": 15.4, "assistant": 6.2,
                              "user": 1.5}, packet["split_events"])
            self.assertEqual({"startup": 50.0, "file_reads": 30.0, "tool_output": 15.0, "assistant": 4.0,
                              "user": 1.0}, packet["split_raw"])
            self.assertEqual("passed", packet["rank_check"]["status"])
            self.assertEqual(3, packet["rank_check"]["main_raw_requests"])

    def test_side_request_not_main(self):
        self.index.clear()
        for request_id in ("m1", "m2"):
            self.index_row(request_id, make_body(3000, 600, 300, 300, 100))
        self.index_row("p1", {})
        rows = self.base_rows() + [api("m1", source="sdk", tokens=(250, 0, 500, 250)),
                                   api("m2", tokens=(250, 0, 500, 250)), api("p1", source="prompt_suggestion")]
        packet = self.invoke(0, [page(rows)], raw=True)
        self.assertEqual(2, packet["rank_check"]["main_raw_requests"])
        self.assertEqual(3, packet["calls"])

    def tool_result_without_size(self, success):
        failed = row("tool_result", tool_name="Bash", tool_use_id="tool-synthetic", success=success)
        return [prompt(), failed, api("m1")]

    def test_failed_tool_result_size(self):
        for success in (False, "false"):
            with self.subTest(success=success):
                packet = self.invoke(0, [page(self.tool_result_without_size(success))])
                self.assertEqual({"status": "passed", "missing": []}, packet["field_check"])

    def test_successful_tool_result_size(self):
        for success in (True, "true"):
            with self.subTest(success=success):
                packet = self.invoke(5, [page(self.tool_result_without_size(success))])
                self.assertEqual({"status": "failed", "missing": ["tool_result:tool_result_size_bytes"]},
                                 packet["field_check"])

    def test_success_boundary(self):
        for success in (1, "True"):
            with self.subTest(success=success):
                packet = self.invoke(0, [page(self.tool_result_without_size(success))])
                self.assertEqual("passed", packet["field_check"]["status"])

    def chain(self, *, form="top", continue_extra=None, repl=False):
        """Three requests of one thread: c1 creates it, c2 answers c1's Read, c3 adds a user turn."""
        uses = [{"type": "tool_use", "id": "t1", "name": "Read", "input": {}}]
        if repl:
            uses.append({"type": "tool_use", "id": "t9", "name": "REPL", "input": {}})
        c1 = {"system": "s" * 3000, "tools": [{"name": "Read"}], "messages": [first_message("first prompt")]}
        r1 = {"id": "msg_1", "content": uses + [text_block("a" * 700)]}
        c2 = {"messages": [{"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": "t1", "content": "f" * 2000}]}]}
        r2 = {"id": "msg_2", "content": [text_block("b" * 500)]}
        c3 = {"messages": [{"role": "user", "content": [text_block("u" * 200)]}]}
        r3 = {"id": "msg_3", "content": [text_block("c" * 100)]}
        for body, previous in ((c2, "msg_1"), (c3, "msg_2")):
            if form == "top":
                body["previous_message_id"] = previous
            else:
                body["thread"] = {"type": "continue", "previous_message_id": previous}
            body.update(continue_extra or {})
        return [("c1", c1, "msg_1", r1), ("c2", c2, "msg_2", r2), ("c3", c3, "msg_3", r3)]

    def full_chain(self, repl=False):
        (_, c1, _, r1), (_, c2, _, r2), (_, c3, _, r3) = self.chain(repl=repl)
        def full(*parts):
            return {"system": c1["system"], "tools": c1["tools"], "messages": [m for part in parts for m in part]}
        assistant = lambda response: [{"role": "assistant", "content": response["content"]}]
        return [("c1", c1), ("c2", full(c1["messages"], assistant(r1), c2["messages"])),
                ("c3", full(c1["messages"], assistant(r1), c2["messages"], assistant(r2), c3["messages"]))]

    def chain_events(self, counted=("c1", "c2", "c3")):
        return self.base_rows() + [api(request_id, tokens=(250, 0, 500, 250)) for request_id in counted]

    def run_chain(self, expected_exit, requests, counted=("c1", "c2", "c3")):
        self.index.clear()
        for request_id, body, message_id, response in requests:
            self.index_row(request_id, body, message_id=message_id, response=response)
        return self.invoke(expected_exit, [page(self.chain_events(counted))], raw=True)

    def raw_view(self, packet):
        return packet["split_raw"], packet["startup_split_raw"], packet["rank_check"]

    def test_chain_equals_full_body(self):
        chained = self.run_chain(5, self.chain())
        self.index.clear()
        for request_id, body in self.full_chain():
            self.index_row(request_id, body)
        unlinked = self.invoke(5, [page(self.chain_events())], raw=True)
        self.assertEqual(self.raw_view(unlinked), self.raw_view(chained))
        self.assertGreater(chained["split_raw"]["file_reads"], 0)
        self.assertGreater(chained["split_raw"]["assistant"], 0)
        self.assertEqual(3, chained["rank_check"]["main_raw_requests"])

    def test_chain_thread_form(self):
        expected = self.raw_view(self.run_chain(5, self.chain()))
        self.assertEqual(expected, self.raw_view(self.run_chain(5, self.chain(form="thread"))))

    def test_chain_ignores_continue_system(self):
        expected = self.raw_view(self.run_chain(5, self.chain()))
        extra = {"system": "y" * 10000, "tools": [{"name": "Other"}]}
        self.assertEqual(expected, self.raw_view(self.run_chain(5, self.chain(continue_extra=extra))))

    def test_chain_failures(self):
        def absent(requests):
            requests[1][1]["previous_message_id"] = "msg_absent"

        def loop(requests):
            requests[0][1]["previous_message_id"] = "msg_3"

        def text_content(requests):
            requests[0][3]["content"] = "not a list"

        def duplicate(requests):
            requests[2] = (requests[2][0], requests[2][1], "msg_2", requests[2][3])

        for name, change in (("absent", absent), ("loop", loop), ("text_content", text_content),
                             ("duplicate", duplicate)):
            with self.subTest(name):
                requests = self.chain()
                change(requests)
                packet = self.run_chain(4, requests)
                self.assertEqual(("source_error", "raw_invalid"), (packet["status"], packet["reason"]))
        def top_not_string(requests):
            requests[1][1]["previous_message_id"] = ["msg_1"]

        def links_disagree(requests):
            requests[1][1]["thread"] = {"type": "continue", "previous_message_id": "msg_absent"}

        for name, change in (("top_not_string", top_not_string), ("links_disagree", links_disagree)):
            with self.subTest(name):
                requests = self.chain()
                change(requests)
                packet = self.run_chain(4, requests)
                self.assertEqual(("source_error", "raw_invalid"), (packet["status"], packet["reason"]))
        for name, value in (("response_missing", None), ("response_not_string", ["list"]),
                            ("response_outside", "outside")):
            with self.subTest(name):
                self.index.clear()
                for request_id, body, message_id, response in self.chain():
                    self.index_row(request_id, body, message_id=message_id, response=response)
                if value is None:
                    del self.index[0]["response_file"]
                elif value == "outside":
                    outside = self.root / "outside.response.json"
                    outside.write_text(json.dumps(self.chain()[0][3]), encoding="utf-8")
                    self.index[0]["response_file"] = str(outside)
                else:
                    self.index[0]["response_file"] = value
                packet = self.invoke(4, [page(self.chain_events())], raw=True, private=(str(self.root),))
                self.assertEqual(("source_error", "raw_invalid"), (packet["status"], packet["reason"]))
        with self.subTest("response_deleted"):
            self.index.clear()
            for request_id, body, message_id, response in self.chain():
                self.index_row(request_id, body, message_id=message_id, response=response)
            Path(self.index[0]["response_file"]).unlink()
            packet = self.invoke(4, [page(self.chain_events())], raw=True)
            self.assertEqual(("source_error", "raw_invalid"), (packet["status"], packet["reason"]))

    def test_chain_malformed_thread_link(self):
        requests = self.chain()
        del requests[1][1]["previous_message_id"]
        requests[1][1]["thread"] = {"type": "continue"}
        packet = self.run_chain(4, requests)
        self.assertEqual(("source_error", "raw_invalid"), (packet["status"], packet["reason"]))

    def test_diagnostics_link_not_followed(self):
        bodies = dict(self.full_chain())
        expected = self.raw_view(self.run_chain(5, [(k, bodies[k], None, None) for k in ("c1", "c2", "c3")]))
        bodies["c2"] = {**bodies["c2"], "diagnostics": {"previous_message_id": "msg_1"}}
        actual = self.raw_view(self.run_chain(5, [(k, bodies[k], None, None) for k in ("c1", "c2", "c3")]))
        self.assertEqual(expected, actual)

    def test_chain_repl(self):
        packet = self.run_chain(0, self.chain(repl=True))
        self.assertEqual("code_mode", packet["reason"])
        self.assertEqual("not_run", packet["rank_check"]["status"])
        self.assertIsNotNone(packet["split_raw"])

    def test_long_chain(self):
        """A thread longer than Python's recursion limit is rebuilt by a loop."""
        self.index.clear()
        links = 1200
        for number in range(links):
            body = {"messages": [{"role": "user", "content": [text_block("u")]}]}
            if number == 0:
                body.update(system="s" * 100, tools=[])
            else:
                body["previous_message_id"] = f"msg_{number - 1}"
            self.index_row(f"l{number}", body, message_id=f"msg_{number}",
                           response={"id": f"msg_{number}", "content": [text_block("a")]})
        packet = self.invoke(5, [page(self.base_rows() + [api(f"l{links - 1}")])], raw=True)
        self.assertIsNone(packet["reason"])
        self.assertEqual(1, packet["rank_check"]["main_raw_requests"])
        self.assertGreater(packet["split_raw"]["assistant"], packet["split_raw"]["startup"])

    def test_chain_raw_cap(self):
        for cap in (4, 5):
            with self.subTest(cap=cap), patch.object(self.analyzer, "MAX_RAW_FILES", cap):
                packet = self.run_chain(0 if cap == 4 else 5, self.chain(), counted=("c3",))
                if cap == 4:
                    self.assertEqual("not_run", packet["rank_check"]["status"])
                    self.assertEqual("raw_cap", packet["reason"])
                else:
                    self.assertIsNone(packet["reason"])
                    self.assertEqual(1, packet["rank_check"]["main_raw_requests"])


if __name__ == "__main__":
    unittest.main()
