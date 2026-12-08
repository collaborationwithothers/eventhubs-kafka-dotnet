#!/usr/bin/env python3
"""Summarize verified observations in explicit, versioned session exports."""

import argparse
from collections import Counter, defaultdict, deque
from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys


MAX_EXPORT_BYTES = 100 * 1024 * 1024
MAX_RECORDS = 100_000
WHOLE_VERSIONS = {
    "claude-local": "2.1.337-whole-v1",
    "claude-cloud": "braintrust-whole-v1",
    "codex-local": "0.171.0-alpha.13-whole-v1",
    "antigravity-local": "1.5.25-whole-v1",
}
VERSIONS = {
    "claude-local": ("2.1.331", "2.1.337", WHOLE_VERSIONS["claude-local"]),
    "claude-cloud": ("braintrust-observed-v1", "braintrust-observed-v2", WHOLE_VERSIONS["claude-cloud"]),
    "codex-local": ("0.171.0-alpha.13", WHOLE_VERSIONS["codex-local"]),
    "antigravity-local": ("1.5.24", "1.5.25", WHOLE_VERSIONS["antigravity-local"]),
}
ROLES = {"planning", "plan-check", "implementation", "control", "review"}
ALIAS = re.compile(r"[A-Za-z0-9._-]{1,100}")
MODEL = re.compile(r"[A-Za-z0-9._:-]{1,128}")
SHA256 = re.compile(r"[a-f0-9]{64}")
TOKEN_FIELDS = (
    "input_tokens",
    "output_tokens",
    "cached_input_tokens",
    "cache_write_input_tokens",
    "reasoning_output_tokens",
)
CLAUDE_LOCAL_TOKEN_FIELDS = ("input_tokens", "output_tokens", "cached_input_tokens", "cache_write_input_tokens")
METRIC_FIELDS = ("model_steps", "user_requests", *TOKEN_FIELDS)
LOG_TOKEN_FIELDS = ("input_tokens", "output_tokens", "cache_read_tokens", "cache_creation_tokens")
SPAN_TOKEN_FIELDS = ("prompt_tokens", "completion_tokens", "prompt_cached_tokens")
SPAN_TOKEN_FIELDS_V2 = (*SPAN_TOKEN_FIELDS, "prompt_cache_creation_tokens")
ANTIGRAVITY_STATUS_FIELDS = (
    "input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens",
)
UNKNOWN_TOKENS = (None,) * len(TOKEN_FIELDS)
CLOUD_AFTER_DRAIN = "hosted_native_clear_after_drain"
CLOUD_SCOPES = {"hosted_native_clear", CLOUD_AFTER_DRAIN}
CLOUD_ROOT_SOURCES = {"sdk", "repl_main_thread"}
CLOUD_STRUCTURAL_EVENTS = {"claude_code.interaction", "claude_code.tool", "claude_code.tool.execution",
                           "claude_code.tool.blocked_on_user"}
CLOUD_AFTER_DRAIN_STRUCTURAL_EVENTS = CLOUD_STRUCTURAL_EVENTS | {"claude_code.hook"}
CLOUD_RAW_TOKEN_FIELDS = ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")


class InvalidInput(Exception):
    """The caller supplied an invalid manifest, path, hash, or argument."""


class SourceError(Exception):
    """The source cannot be interpreted within the supported contract."""


@dataclass(frozen=True)
class Session:
    id: str
    role: str
    adapter: str
    version: str
    root: str
    agent_ids: tuple[str, ...]
    path: Path
    sha256: str


@dataclass(frozen=True)
class Observation:
    steps: int | None
    model: str | None
    tokens: tuple[int | None, ...]


@dataclass(frozen=True)
class CloudModel:
    agent: str | None
    request: str | None
    source: str | None
    model: str | None
    usage: tuple[int | None, ...]
    response: str | None = None
    raw_usage: tuple[int | None, ...] = ()
    completion: tuple[bool | None, int | None, tuple[int, ...] | None] | None = None


@dataclass
class Window:
    observations: dict[str, list[Observation]] = field(default_factory=lambda: defaultdict(list))
    parents: dict[str, str] = field(default_factory=dict)
    native_agents: set[str] = field(default_factory=set)
    uncertain: dict[str, set[str]] = field(default_factory=lambda: defaultdict(set))
    reasons: set[str] = field(default_factory=set)
    human_requests: dict[str, int] = field(default_factory=dict)
    whole_source: bool = False
    withheld_metrics: tuple[str, ...] = ()


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise InvalidInput


def unique_object(pairs):
    data = {}
    for key, value in pairs:
        if key in data:
            raise SourceError
        data[key] = value
    return data


def invalid_constant(value):
    raise SourceError


def decode(data):
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique_object,
                      parse_constant=invalid_constant)


def object_of(value, fields=None):
    if not isinstance(value, dict) or (fields is not None and value.keys() != fields):
        raise SourceError
    return value


def list_of(value):
    if not isinstance(value, list):
        raise SourceError
    return value


def required(record, field):
    if field not in record:
        raise SourceError
    return record[field]


def match(value, pattern):
    if not isinstance(value, str) or not pattern.fullmatch(value):
        raise SourceError
    return value


def identifier(value):
    return match(value, ALIAS)


def recorded_model(value):
    return None if value is None else match(value, MODEL)


def flag(value):
    if type(value) is not bool:
        raise SourceError
    return value


def count(value):
    if type(value) is not int or value < 0:
        raise SourceError
    return value


def optional_count(value):
    return None if value is None else count(value)


def token_values(value, fields=TOKEN_FIELDS):
    record = {} if value is None else object_of(value)
    return tuple(optional_count(record.get(name)) for name in fields)


def guard_length(*collections):
    if sum(map(len, collections)) > MAX_RECORDS:
        raise SourceError


def indexed(index, key, value):
    if key in index and index[key] != value:
        raise SourceError
    index[key] = value


def verify_membership(agent, session):
    if agent not in session.agent_ids:
        raise SourceError
    return agent


def observe_index(window, values):
    for (agent, *_), observation in values.items():
        window.observations[agent].append(observation)


def check_cycles(graph):
    """Process known graph nodes without a recursion limit tied to input length."""
    inbound = {node: 0 for node in graph}
    for parents in graph.values():
        for parent in parents:
            if parent in inbound:
                inbound[parent] += 1
    queue = deque(node for node, count_ in inbound.items() if count_ == 0)
    visited = 0
    while queue:
        node = queue.popleft()
        visited += 1
        for parent in graph[node]:
            if parent in inbound:
                inbound[parent] -= 1
                if inbound[parent] == 0:
                    queue.append(parent)
    if visited != len(graph):
        raise SourceError


def read_worktrees():
    repository = Path(__file__).resolve().parent.parent
    try:
        result = subprocess.run(
            ["git", "-C", str(repository), "worktree", "list", "--porcelain", "-z"],
            capture_output=True, check=True, timeout=10,
        )
    except (OSError, subprocess.SubprocessError) as error:
        raise SourceError from error
    trees = [
        Path(os.fsdecode(record[len(b"worktree "):])).resolve()
        for record in result.stdout.split(b"\0") if record.startswith(b"worktree ")
    ]
    if repository not in trees:
        raise SourceError
    return trees


def external_file(value, worktrees):
    if not isinstance(value, str) or not Path(value).is_absolute():
        raise InvalidInput
    try:
        path = Path(value).resolve(strict=True)
        mode = path.stat().st_mode
    except (OSError, RuntimeError, ValueError) as error:
        raise InvalidInput from error
    if not stat.S_ISREG(mode) or any(path.is_relative_to(tree) for tree in worktrees):
        raise InvalidInput
    return path


def read_bytes(path, limit=None):
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise SourceError
        if limit is None:
            return stream.read()
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise SourceError
    return data


def parse_manifest(path, worktrees):
    data = read_bytes(external_file(path, worktrees))
    try:
        return build_sessions(decode(data), worktrees)
    except (SourceError, ValueError, UnicodeError, RecursionError) as error:
        raise InvalidInput from error


def build_sessions(manifest, worktrees):
    spec = object_of(manifest, {"version", "sessions"})
    if count(spec["version"]) != 1:
        raise InvalidInput
    entries = list_of(spec["sessions"])
    if not 1 <= len(entries) <= 4:
        raise InvalidInput

    sessions = []
    paths = set()
    ids = set()
    for raw in entries:
        row = object_of(raw, {"session_id", "role", "adapter", "source_version", "inventory", "exports"})
        session_id = identifier(row["session_id"])
        role = identifier(row["role"])
        adapter = identifier(row["adapter"])
        version = row["source_version"]
        if not isinstance(version, str) or not version:
            raise InvalidInput
        if role not in ROLES or adapter not in VERSIONS or session_id in ids:
            raise InvalidInput
        inventory = object_of(row["inventory"], {"root_agent_id", "agent_ids", "complete"})
        root = identifier(inventory["root_agent_id"])
        agents = tuple(map(identifier, list_of(inventory["agent_ids"])))
        if not 1 <= len(agents) <= 8 or len(set(agents)) != len(agents) or root not in agents:
            raise InvalidInput
        flag(inventory["complete"])
        exports = list_of(row["exports"])
        if len(exports) != 1:
            raise InvalidInput
        export = object_of(exports[0], {"path", "sha256"})
        resolved = external_file(export["path"], worktrees)
        if resolved in paths:
            raise InvalidInput
        digest = match(export["sha256"], SHA256)
        ids.add(session_id)
        paths.add(resolved)
        sessions.append(Session(session_id, role, adapter, version, root, agents,
                                resolved, digest))
    return sessions


def load_export(session):
    if session.version not in VERSIONS[session.adapter]:
        raise SourceError
    data = read_bytes(session.path, MAX_EXPORT_BYTES)
    if hashlib.sha256(data).hexdigest() != session.sha256:
        raise InvalidInput
    return object_of(decode(data))


def claude_local(session, data):
    window = Window()
    if count(required(data, "version")) != 1:
        raise SourceError
    identifier(required(data, "session_id"))
    flag(required(data, "capture_complete"))
    flag(required(data, "process_capture_failed"))
    window.native_agents.add(session.root)
    ledger = object_of(required(data, "ledger"))
    if count(required(ledger, "version")) != 1:
        raise SourceError
    flag(required(ledger, "overflow"))
    records = list_of(required(ledger, "records"))
    guard_length(records)
    steps = {}
    for raw in records:
        row = object_of(raw)
        kind = required(row, "kind")
        if not isinstance(kind, str):
            raise SourceError
        if kind == "spawn":
            agent = verify_membership(identifier(required(row, "agent_id")), session)
            parent_id = required(row, "parent_agent_id")
            parent = session.root if parent_id is None else verify_membership(identifier(parent_id), session)
            flag(required(row, "resumed"))
            indexed(window.parents, agent, parent)
        elif kind in ("step", "step_interrupted"):
            agent_id = required(row, "agent_id")
            agent = session.root if agent_id is None else verify_membership(identifier(agent_id), session)
            window.native_agents.add(agent)
            identity = (agent, identifier(required(row, "turn_id")), count(required(row, "index")))
            model = recorded_model(row.get("model"))
            streamed = flag(required(row, "stream_observed"))
            observed = streamed if kind == "step_interrupted" else flag(required(row, "response_observed"))
            usage = token_values(row.get("usage"), CLAUDE_LOCAL_TOKEN_FIELDS)
            if observed:
                indexed(steps, identity, Observation(1, model, (*usage, None)))
            elif streamed:
                window.uncertain[agent].add("missing_model_steps")
    observe_index(window, steps)
    return window


def read_thread_edges(session, entries):
    parents = {}
    for edge in entries:
        item = object_of(edge)
        child = verify_membership(identifier(required(item, "child_thread_id")), session)
        parent = verify_membership(identifier(required(item, "parent_thread_id")), session)
        indexed(parents, child, parent)
    return parents


def codex_key(row, session):
    agent = verify_membership(identifier(required(row, "thread_id")), session)
    response = required(row, "response_id")
    return agent, None if response is None else identifier(response)


def ancestors(agent, parents):
    while agent in parents:
        agent = parents[agent]
        yield agent


def codex_local(session, data):
    window = Window()
    hooks = list_of(required(data, "PostModelRequest"))
    rollout = list_of(required(data, "rollout"))
    edges = list_of(required(data, "thread_spawn_edges"))
    guard_length(hooks, rollout, edges)
    window.parents = read_thread_edges(session, edges)
    check_cycles({agent: (parent,) for agent, parent in window.parents.items()})

    native = {}
    for raw in rollout:
        row = object_of(raw)
        if required(row, "type") != "token_usage_record":
            continue
        payload = object_of(required(row, "payload"))
        identity = codex_key(payload, session)
        window.native_agents.add(identity[0])
        if identity[1] is None:
            raise SourceError
        indexed(native, identity, token_values(payload.get("usage")))

    generated = {}
    for raw in hooks:
        row = object_of(raw)
        if required(row, "hook_event_name") != "PostModelRequest":
            raise SourceError
        status = identifier(required(row, "status"))
        agent, response = codex_key(row, session)
        window.native_agents.add(agent)
        if response is None:
            usage = row.get("token_usage")
            if status == "completed" or (status == "failed" and usage is not None):
                # A generation without identity cannot be deduplicated or joined.
                token_values(usage)
                model = recorded_model(row.get("model"))
                window.observations[agent].append(Observation(None, model, token_values(None)))
            continue
        # In this pinned hook version, a failed event carries an ID only for
        # a provider-reported incomplete response. Cancellation has no ID.
        if status not in ("completed", "failed"):
            window.uncertain[agent].add("missing_model_steps")
            continue
        indexed(generated, (agent, response), (
            status, recorded_model(row.get("model")), token_values(row.get("token_usage")),
        ))

    observed = {}
    for identity, (_, model, usage) in generated.items():
        saved = native.get(identity, token_values(None))
        joined = []
        for first, second in zip(usage, saved):
            if first is not None and second is not None and first != second:
                raise SourceError
            joined.append(first if first == second else None)
        observed[identity] = Observation(1, model, tuple(joined))

    known = native.keys() | generated.keys()
    for identity in known:
        agent, response = identity
        ancestor_responses = [
            (parent, response) for parent in ancestors(agent, window.parents)
            if (parent, response) in known
        ]
        if ancestor_responses:
            # Both channels must repeat the same own-response evidence to prove a copy.
            matching = (
                identity in generated and identity in native
                and all(generated.get(parent) == generated[identity] and native.get(parent) == native[identity]
                        for parent in ancestor_responses)
            )
            if matching:
                del observed[identity]
            else:
                window.uncertain[agent].add("overlapping_history")
        elif identity not in generated:
            window.uncertain[agent].add("missing_model_steps")
    observe_index(window, observed)
    return window


def positive_count(value):
    number = count(value)
    if number == 0:
        raise SourceError
    return number


def cloud_model(row, metadata, session):
    observed_v2 = session.version == "braintrust-observed-v2"
    agent = metadata.get("agent_id")
    if agent is not None and not (observed_v2 and agent == ""):
        agent = verify_membership(identifier(agent), session)
    else:
        agent = None
    request = metadata.get("request_id")
    request = None if request is None else identifier(request)
    source = metadata.get("query_source_safe")
    source = None if source is None else identifier(source)
    model = recorded_model(metadata.get("native_model"))
    if not observed_v2:
        return CloudModel(agent, request, source, model, token_values(row.get("metrics"), SPAN_TOKEN_FIELDS))

    response = metadata.get("gen_ai.response.id")
    response = None if response is None else identifier(response)
    if response is not None and request is not None and response != request:
        raise SourceError
    success = metadata.get("success")
    attempts = metadata.get("native_request_attempt_count")
    ordinals = metadata.get("native_request_event_ordinals")
    completion = (
        None if success is None else flag(success),
        None if attempts is None else positive_count(attempts),
        None if ordinals is None else tuple(map(positive_count, list_of(ordinals))),
    )
    return CloudModel(
        agent, request, source, model, token_values(row.get("metrics"), SPAN_TOKEN_FIELDS_V2),
        response, token_values(metadata, LOG_TOKEN_FIELDS), completion,
    )


def cloud_graph(rows, session):
    graph = {}
    models = {}
    logs = {}
    for raw in rows:
        row = object_of(raw)
        attributes = object_of(required(row, "span_attributes"))
        kind = identifier(required(attributes, "type"))
        metadata = object_of(required(row, "metadata"))
        if kind == "log":
            request = metadata.get("request_id")
            if metadata.get("event.name") == "api_request" and (
                request is not None or session.version == "braintrust-observed-v2"
            ):
                usage = token_values(metadata, LOG_TOKEN_FIELDS)
                if request is not None:
                    indexed(logs, identifier(request), usage)
            continue

        span = identifier(required(row, "span_id"))
        name = identifier(required(attributes, "name"))
        parent_ids = row.get("span_parents")
        parents = () if parent_ids is None else tuple(map(identifier, list_of(parent_ids)))
        indexed(graph, span, (kind, name, parents))
        if kind == "llm":
            indexed(models, span, cloud_model(row, metadata, session))

    check_cycles({span: parents for span, (_, _, parents) in graph.items()})
    return graph, models, logs


def cloud_child_resolves(graph, span):
    for name in ("claude_code.tool.execution", "claude_code.tool", "claude_code.interaction"):
        _, _, parents = graph[span]
        if len(parents) != 1:
            return False
        span = parents[0]
        if span not in graph or graph[span][1] != name:
            return False
    return True


def cloud_usage(span, log):
    inclusive, output, cached = span
    uncached, log_output, log_cached, cache_write = log
    buckets = (uncached, log_cached, cache_write)
    if (None in buckets or inclusive != sum(buckets)
            or (cached is not None and cached != log_cached)):
        inclusive = log_cached = cache_write = None
    if output != log_output:
        output = None
    return inclusive, output, log_cached, cache_write, None


def claude_cloud(session, data):
    window = Window()
    observed_v2 = session.version == "braintrust-observed-v2"
    if observed_v2:
        whole_string(object_of(data, {"producer_version", "data"})["producer_version"])
    rows = list_of(required(data, "data"))
    guard_length(rows)
    graph, models, logs = cloud_graph(rows, session)
    if any(name == "claude_code.interaction" for _, name, _ in graph.values()):
        window.native_agents.add(session.root)
    if observed_v2:
        return cloud_observed_responses(window, session, graph, models, logs)
    requests = {}
    for span, response in models.items():
        agent = response.agent
        if response.source == "agent_classifier":
            window.reasons.add("unverified_mapping")
            continue
        if agent is None and response.source == "sdk":
            agent = session.root
        elif agent is not None and cloud_child_resolves(graph, span):
            indexed(window.parents, agent, session.root)
        else:
            window.reasons.add("unverified_mapping")
            continue

        window.native_agents.add(agent)
        log = logs.get(response.request, token_values(None, LOG_TOKEN_FIELDS))
        observation = Observation(None, response.model, cloud_usage(response.usage, log))
        if response.request is None:
            window.observations[agent].append(observation)
        else:
            indexed(requests, response.request, (agent, observation))
    for agent, observation in requests.values():
        window.observations[agent].append(observation)
    return window


def cloud_span_usage(model, log):
    raw = model.raw_usage
    if None in raw or (log is not None and raw != log):
        return UNKNOWN_TOKENS
    uncached, output, cached, written = raw
    normalized = (uncached + cached + written, output, cached, written)
    return (*normalized, None) if normalized == model.usage else UNKNOWN_TOKENS


def cloud_observed_responses(window, session, graph, models, logs):
    responses = {}
    for span, model in models.items():
        agent = model.agent
        if agent is None and model.source in {"sdk", "agent_classifier"}:
            agent = session.root
        elif agent is not None and cloud_child_resolves(graph, span):
            indexed(window.parents, agent, session.root)
        else:
            window.reasons.add("unverified_mapping")
            continue

        window.native_agents.add(agent)
        if model.request is None or model.response is None:
            window.observations[agent].append(Observation(None, model.model, UNKNOWN_TOKENS))
        else:
            indexed(responses, model.response, (agent, model))

    for identity, (agent, model) in responses.items():
        if model.completion == (True, 1, (1,)):
            observation = Observation(1, model.model, cloud_span_usage(model, logs.get(identity)))
        else:
            observation = Observation(None, model.model, UNKNOWN_TOKENS)
        window.observations[agent].append(observation)
    return window


def antigravity_usage(value):
    return token_values(value, ("input_tokens", "output_tokens", "cache_read_tokens"))


def antigravity_cache_status(session, events, snapshots):
    triples = Counter((agent, usage) for (agent, _), (_, usage) in events.items())
    verified_writes = {}
    for raw in snapshots:
        row = object_of(raw, {"conversation_id", *ANTIGRAVITY_STATUS_FIELDS})
        agent = verify_membership(identifier(row["conversation_id"]), session)
        uncached, output, cached, written = token_values(row, ANTIGRAVITY_STATUS_FIELDS)
        usage = (uncached, output, cached)
        key = (agent, usage)
        if None not in usage and written is not None and triples[key] == 1:
            indexed(verified_writes, key, written)
    return verified_writes


def antigravity_local(session, data):
    window = Window()
    snapshots = []
    if session.version == "1.5.25":
        object_of(data, {"conversations", "step_updates", "cache_status_updates"})
        snapshots = list_of(data["cache_status_updates"])
    conversations = list_of(required(data, "conversations"))
    updates = list_of(required(data, "step_updates"))
    transcripts = []
    for raw in conversations:
        item = object_of(raw)
        agent = verify_membership(identifier(required(item, "conversation_id")), session)
        window.native_agents.add(agent)
        transcripts.append((agent, list_of(required(item, "transcript"))))
    guard_length(conversations, updates, snapshots, *(rows for _, rows in transcripts))
    events = {}
    for agent, rows in transcripts:
        for raw in rows:
            row = object_of(raw)
            if (row.get("type"), row.get("source"), row.get("status")) != ("PLANNER_RESPONSE", "MODEL", "DONE"):
                continue
            identity = (agent, count(required(row, "step_index")))
            indexed(events, identity, (recorded_model(row.get("model")), antigravity_usage(row)))

    updates_by_step = {}
    for raw in updates:
        row = object_of(raw)
        if row.get("event") != "step_update":
            continue
        step = object_of(required(row, "step_update"))
        if (step.get("step_type"), step.get("state")) != ("agent_response", "DONE"):
            continue
        agent = verify_membership(identifier(required(step, "conversation_id")), session)
        identity = (agent, count(required(step, "step_index")))
        indexed(updates_by_step, identity, antigravity_usage(step.get("usage")))
    for identity, usage in updates_by_step.items():
        if identity not in events:
            window.uncertain[identity[0]].add("missing_model_steps")
            continue
        native = events[identity][1]
        if any(a is not None and b is not None and a != b for a, b in zip(usage, native)):
            raise SourceError

    verified_writes = antigravity_cache_status(session, events, snapshots) if snapshots else {}
    for (agent, _), (model, usage) in events.items():
        uncached, output, cached = usage
        zero_write = verified_writes.get((agent, usage)) == 0
        inclusive = uncached + cached if zero_write else None
        tokens = (inclusive, output, cached, 0 if zero_write else None, None)
        window.observations[agent].append(Observation(1, model, tokens))
    return window


def whole_record(value, *groups):
    """Validate a closed object whose fields are grouped by primitive type."""
    fields = {name: validate for names, validate in groups for name in names.split()}
    row = object_of(value, fields.keys())
    for name, validate in fields.items():
        validate(row[name])
    return row


def whole_array(validate):
    def validate_array(value):
        rows = list_of(value)
        guard_length(rows)
        for row in rows:
            validate(row)
    return validate_array


def whole_enum(values):
    def validate(value):
        if not isinstance(value, str) or value not in values:
            raise SourceError
    return validate


def whole_nullable(validate):
    def validate_or_null(value):
        if value is not None:
            validate(value)
    return validate_or_null


def whole_digest(value):
    return match(value, SHA256)


def whole_string(value):
    if not isinstance(value, str) or not 1 <= len(value) <= 128:
        raise SourceError


def whole_integer(value):
    if type(value) is not int:
        raise SourceError


def whole_usage(value):
    whole_record(value, (" ".join(TOKEN_FIELDS), optional_count))


def whole_counters(value):
    whole_array(optional_count)(value)
    if len(value) != len(TOKEN_FIELDS):
        raise SourceError


WHOLE_BOUNDARY_KINDS = frozenset({"start", "ready", "stop", "terminal", "successor", "flush"})
WHOLE_INVENTORY_KINDS = frozenset({"spawn", "inventory"})
WHOLE_INPUT_KINDS = frozenset({"input", "ingress"})
WHOLE_GENERATION_KINDS = frozenset({"generation", "corroboration", "attempt_failed_before_response"})
WHOLE_RECEIPT_KINDS = (WHOLE_BOUNDARY_KINDS | WHOLE_INVENTORY_KINDS | WHOLE_INPUT_KINDS |
                       WHOLE_GENERATION_KINDS | {"replay"})


def whole_source_fields(kind, details):
    fields = details["source_fields"]
    if kind in WHOLE_BOUNDARY_KINDS:
        whole_record(fields, ("native_session_id capture_scope", identifier),
                     ("prior_native_session_id boot_scope", whole_nullable(identifier)), ("source", whole_string),
                     ("observed_unix_ns active_background scheduled_work records_received log_rows trace_rows "
                      "model_responses pending_batches exit_status", optional_count),
                     ("collector_live forwarder_live delta", whole_nullable(flag)),
                     ("transcript_sha256 record_sha256", whole_nullable(whole_digest)))
    elif kind in WHOLE_INVENTORY_KINDS:
        whole_record(fields, ("native_session_id native_agent_id", identifier),
                     ("native_parent_agent_id native_edge_id native_turn_id lifecycle_start_id lifecycle_stop_id",
                      whole_nullable(identifier)), ("native_agent_type terminal_status", whole_nullable(whole_string)),
                     ("members ancestry", whole_array(identifier)))
    elif kind in WHOLE_INPUT_KINDS:
        whole_record(fields, ("native_session_id native_agent_id accepted_id", identifier),
                     ("native_turn_id ingress_id", whole_nullable(identifier)),
                     ("native_item_type source_event", whole_string), ("origin_label", whole_nullable(whole_string)),
                     ("digest", whole_nullable(whole_digest)), ("observed_unix_ns", optional_count))
    elif kind in WHOLE_GENERATION_KINDS:
        whole_record(fields, ("native_session_id native_agent_id", identifier),
                     ("native_turn_id native_request_id native_response_id native_message_id native_attempt_id",
                      whole_nullable(identifier)),
                     ("native_generation_index native_attempt_count native_total_tokens", optional_count),
                     ("attempt_ordinals", whole_array(count)), ("parent_span_ids", whole_array(identifier)),
                     ("source_class terminal_status", whole_string), ("native_model", whole_nullable(whole_string)),
                     ("token_semantics", whole_enum({"claude_raw", "inclusive", "neon_partition", "unavailable"})),
                     ("token_counters", whole_counters))
        if fields["token_semantics"] == "unavailable" and any(
                counter is not None for counter in fields["token_counters"]):
            raise SourceError
        if kind == "attempt_failed_before_response" and (
                fields["native_response_id"] is not None or any(
                    counter is not None for counter in fields["token_counters"]) or
                fields["native_total_tokens"] is not None or (
                    details["usage"] is not None and any(value is not None for value in details["usage"].values()))):
            raise SourceError
    else:
        whole_record(fields, ("native_session_id previous_session_id native_owner_id", identifier),
                     ("prior_prefix_sha256 replay_prefix_sha256", whole_nullable(whole_digest)),
                     ("prior_generation_count", count), ("repeated_generation_ids", whole_array(identifier)),
                     ("resume_kind", whole_string))


def whole_custody(value):
    custody = object_of(value, {"input_readback", "source_readback"})
    whole_record(custody["input_readback"], ("mechanism", whole_enum({
        "closed_stdin_sdk", "closed_stdin_exec", "closed_stdin_headless", "hosted_exact_initial",
    })), ("open_receipt closed_receipt", identifier), ("accepted_ids submitted_ids", whole_array(identifier)))
    readbacks = list_of(custody["source_readback"])
    guard_length(readbacks)
    artifacts = {}
    for value in readbacks:
        row = whole_record(value, ("owner_id native_session_id artifact_alias", identifier), ("kind", whole_enum({
            "typed_ledger", "native_transcript", "scoped_rollout", "thread_spawn_edges",
            "headless_stream", "native_invocations", "native_otlp", "braintrust_scoped_rows",
        })), ("initial_sha256 final_sha256", whole_nullable(whole_digest)), ("first_sequence last_sequence", count))
        indexed(artifacts, row["artifact_alias"], row)


def whole_cloud_close(value):
    close = whole_record(value,
                         ("old_session_id new_session_id capture_scope boot_scope startup_id submit_id stop_id "
                          "ready_id close_id successor_id drain_id", identifier),
                         ("matched_trace_rows matched_log_rows matched_model_rows pending_batches", count),
                         ("scoped_parent_digest stored_parent_digest scoped_token_digest stored_token_digest",
                          whole_digest), ("drain_delta", object_of))
    whole_record(close["drain_delta"], ("batches received_logs received_spans", count))


def whole_response(value, adapter):
    if value is None:
        return
    if adapter == "antigravity-local":
        if len(list_of(value)) != 2:
            raise SourceError
        identifier(value[0])
        count(value[1])
    else:
        identifier(value)


def whole_schema(session, data):
    """Validate the exact envelope before attempting evidence reconciliation."""
    row = whole_record(data, ("schema_version", count), ("producer_version", whole_string),
                       ("capture_id root_id", identifier), ("window", object_of), ("agents inputs generations", list_of))
    if (row["schema_version"] != 1 or session.version != WHOLE_VERSIONS[session.adapter]
            or row["root_id"] != session.root):
        raise SourceError
    window = whole_record(row["window"], ("scope", whole_enum({
        "fresh_process", "fresh_and_explicit_resume", *CLOUD_SCOPES,
    })), ("start stop flush", identifier), ("process_exit_code", whole_nullable(whole_integer)),
        ("overflow lost_records", flag), ("native_system", object_of))
    hosted = window["scope"] in CLOUD_SCOPES
    if (hosted != (window["process_exit_code"] is None)
            or (window["scope"] == CLOUD_AFTER_DRAIN and session.adapter != "claude-cloud")):
        raise SourceError
    fields = {"receipts", "session_ids", "model_allowlist", "custody"}
    if hosted:
        fields.add("cloud_close")
    native = object_of(window["native_system"], fields)
    receipts = list_of(native["receipts"])
    guard_length(receipts, row["agents"], row["inputs"], row["generations"])
    whole_array(identifier)(native["session_ids"])
    whole_array(whole_string)(native["model_allowlist"])
    whole_custody(native["custody"])
    if hosted:
        whole_cloud_close(native["cloud_close"])

    receipt_index = {}
    for value in receipts:
        receipt = whole_record(value, ("kind", whole_enum(WHOLE_RECEIPT_KINDS)),
                               ("id session_id owner_id", identifier), ("sequence", count), ("details", object_of))
        details = whole_record(receipt["details"], ("source_event", whole_string),
                               ("related_ids", whole_array(identifier)), ("attempt exit_code", whole_nullable(whole_integer)),
                               ("ordinals", whole_nullable(whole_array(whole_integer))), ("active", whole_nullable(flag)),
                               ("reason", whole_nullable(whole_string)), ("usage", whole_nullable(whole_usage)),
                               ("source_fields", object_of))
        whole_source_fields(receipt["kind"], details)
        indexed(receipt_index, receipt["id"], receipt)

    agent_index = {}
    for value in row["agents"]:
        agent = whole_record(value, ("agent_id start stop", identifier), ("parent_id", whole_nullable(identifier)),
                             ("receipt_ids", whole_array(identifier)))
        indexed(agent_index, agent["agent_id"], agent)
    if len(agent_index) > 8:
        raise SourceError
    for value in row["inputs"]:
        whole_record(value, ("agent_id receipt_id accepted_id", identifier),
                     ("provenance_id", whole_nullable(identifier)), ("source_kind", whole_enum({
                         "programmatic", "human", "delegate", "system", "tool", "resume", "approval", "unknown",
                     })))
    for value in row["generations"]:
        whole_record(value, ("agent_id", identifier), ("response_id", lambda value: whole_response(value, session.adapter)),
                     ("model", recorded_model), ("status", whole_enum({"completed", "interrupted", "unknown"})),
                     ("native_receipt corroborating_receipt", whole_nullable(identifier)))
    return window, receipt_index


WHOLE_SOURCE_CUSTODY = {
    "claude-local": ("closed_stdin_sdk", {"native_transcript"}, {"typed_ledger", "native_otlp"}),
    "codex-local": ("closed_stdin_exec", {"scoped_rollout"}, {"thread_spawn_edges"}),
    "antigravity-local": ("closed_stdin_headless", {"native_transcript"}, {"headless_stream", "native_invocations"}),
    "claude-cloud": ("hosted_exact_initial", {"native_transcript"}, {"native_otlp", "braintrust_scoped_rows"}),
}


def whole_boundary_is(row, kind, event, owner, native_session, capture=None, boot=None):
    kinds = {kind} if isinstance(kind, str) else kind
    if (row is None or row["kind"] not in kinds
            or (whole_event(row), row["owner_id"], row["session_id"]) != (event, owner, native_session)):
        return False
    fields = whole_fields(row)
    return (fields["native_session_id"] == native_session
            and (capture is None or fields.get("capture_scope") == capture)
            and (boot is None or fields.get("boot_scope") == boot))


def whole_boundary_order(rows, ordinal):
    values = [ordinal(row) for row in rows]
    return all(left is not None and right is not None and left < right
               for left, right in zip(values, values[1:]))


def whole_codex_readback_anchors(session, data, receipts):
    rollouts = {}
    root_events = {whole_event(row): row for row in receipts.values()
                   if row["owner_id"] == session.root and row["kind"] in {"start", "stop", "terminal"}}
    for agent in data["agents"]:
        owner = agent["agent_id"]
        if owner == session.root:
            markers = root_events
        else:
            start = receipts.get(agent["start"])
            if start is None:
                continue
            markers = whole_codex_child_markers(agent, receipts, start)
        header, terminal = (markers.get(event) for event in ("session_meta", "task_complete"))
        if header is not None and terminal is not None:
            rollouts[owner] = (header["id"], terminal["id"])
    tree = [row for row in receipts.values() if row["kind"] in {"inventory", "spawn"}
            and whole_event(row) == "thread_spawn_edges"]
    return rollouts, tree


def whole_receipt_digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def whole_codex_tree_digest(session, close, tree, receipts):
    inventories = [row for row in tree if row["kind"] == "inventory"]
    if not inventories:
        return None
    inventory = inventories[0]
    recorded = ("owner_id", "session_id", "sequence", "details")
    if any(any(copy[key] != inventory[key] for key in recorded) for copy in inventories[1:]):
        return None
    fields = whole_fields(inventory)
    members = fields["members"]
    if (inventory["owner_id"] != session.root or fields["native_agent_id"] != session.root
            or fields["native_session_id"] != inventory["session_id"] or inventory["session_id"] != close["session_id"]
            or sorted(members) != sorted(session.agent_ids)):
        return None
    edges = {}
    capture = whole_fields(close)["capture_scope"]
    for row in tree:
        if row["kind"] != "spawn":
            continue
        fields = whole_fields(row)
        owner = fields["native_agent_id"]
        parent, edge, state = fields["native_parent_agent_id"], fields["native_edge_id"], row["details"]["reason"]
        start = receipts.get(fields["lifecycle_start_id"])
        stop = receipts.get(fields["lifecycle_stop_id"])
        if (owner != row["owner_id"] or row["session_id"] != fields["native_session_id"] or owner == session.root
                or owner not in members or parent not in members or edge is None or state is None
                or not whole_boundary_is(start, "start", "SubagentStart", owner, row["session_id"], capture)
                or start["sequence"] >= close["sequence"]):
            return None
        if stop is not None and (not whole_boundary_is(stop, "stop", "SubagentStop", owner, row["session_id"], capture)
                                 or not whole_boundary_order((start, stop, close), lambda marker: marker["sequence"])):
            return None
        indexed(edges, owner, [parent, owner, edge, state])
    if edges.keys() != set(members) - {session.root} or len({row[2] for row in edges.values()}) != len(edges):
        return None
    return whole_receipt_digest({"capture_scope": capture, "session_id": close["session_id"],
                                 "root_id": session.root, "members": sorted(members), "edges": sorted(edges.values())})


def whole_codex_tree_readback(session, close, capture, tree, artifact, receipts):
    if close is None or not tree or not whole_boundary_is(close, {"terminal", "flush"}, "process_exit",
                                                            session.root, close["session_id"], capture):
        return False
    digest = whole_codex_tree_digest(session, close, tree, receipts)
    alias = artifact["artifact_alias"]
    bounds = [close["sequence"], max(marker["sequence"] for marker in tree)]
    return (digest is not None and digest == artifact["initial_sha256"] == artifact["final_sha256"]
            == whole_fields(close)["record_sha256"]
            and artifact["owner_id"] == session.root and artifact["native_session_id"] == close["session_id"]
            and [artifact["first_sequence"], artifact["last_sequence"]] == bounds
            and close["details"]["ordinals"] == bounds and alias in close["details"]["related_ids"]
            and all(marker["sequence"] > close["sequence"] and alias in marker["details"]["related_ids"]
                    for marker in tree))


def whole_cloud_artifacts_match_close(artifacts, close):
    remote = {"native_otlp", "braintrust_scoped_rows"}
    sources = [row for row in artifacts.values() if row["kind"] in remote]
    if len(sources) != len(remote) or {row["kind"] for row in sources} != remote:
        return False
    if any(row["owner_id"] != close["owner_id"] or row["native_session_id"] != close["session_id"]
           or row["artifact_alias"] not in close["details"]["related_ids"] for row in sources):
        return False
    fields = whole_fields(close)
    digests = {row["kind"]: row["final_sha256"] for row in sources}
    return fields["record_sha256"] == whole_receipt_digest([
        fields["capture_scope"], close["session_id"], digests["native_otlp"], digests["braintrust_scoped_rows"],
    ])


def whole_source_readback(session, data, receipts, native_sessions):
    _, per_owner, per_root = WHOLE_SOURCE_CUSTODY[session.adapter]
    window = data["window"]
    after_drain = window["scope"] == CLOUD_AFTER_DRAIN
    expected = {(owner, scope, kind) for owner, scope in native_sessions.items() for kind in per_owner}
    expected.update((session.root, native_sessions[session.root], kind) for kind in per_root)
    observed = set()
    artifacts = {row["artifact_alias"]: row for row in window["native_system"]["custody"]["source_readback"]}
    terminals = {row["agent_id"]: receipts.get(row["stop"]) for row in data["agents"]}
    close = receipts[window["flush"]]
    flush = whole_fields(close)
    codex_rollouts, codex_tree = whole_codex_readback_anchors(session, data, receipts) if session.adapter == "codex-local" else ({}, [])
    if session.adapter == "claude-cloud" and not whole_cloud_artifacts_match_close(artifacts, close):
        return False
    antigravity_steps = defaultdict(list)
    if session.adapter == "antigravity-local":
        for receipt in receipts.values():
            if receipt["kind"] == "generation" and whole_event(receipt) == "PLANNER_RESPONSE":
                step = whole_fields(receipt)["native_generation_index"]
                if step is not None:
                    antigravity_steps[receipt["owner_id"]].append(step)
    for row in artifacts.values():
        owner, scope, kind = row["owner_id"], row["native_session_id"], row["kind"]
        if native_sessions.get(owner) != scope:
            return False
        digest = row["final_sha256"]
        first, last = row["first_sequence"], row["last_sequence"]
        singleton_batch = after_drain and kind == "native_otlp" and first == last == 0
        if digest is None or row["initial_sha256"] != digest or (first >= last and not singleton_batch):
            return False
        if kind == "native_transcript" and session.adapter.startswith("claude-"):
            terminal = terminals.get(owner)
            if (terminal is None or terminal["kind"] not in WHOLE_BOUNDARY_KINDS
                    or digest != whole_fields(terminal)["transcript_sha256"]):
                return False
        if kind == "native_transcript" and session.adapter == "antigravity-local":
            if any(not row["first_sequence"] <= step <= row["last_sequence"] for step in antigravity_steps[owner]):
                return False
        if kind in {"braintrust_scoped_rows", "native_otlp"}:
            if kind == "native_otlp" and session.adapter == "claude-cloud":
                count = flush["records_received"]
            else:
                count = verified_sum((flush["trace_rows"], flush["log_rows"]))
            if count is None or (row["first_sequence"], row["last_sequence"]) != (0, count - 1):
                return False
            if session.adapter == "claude-local" and digest != flush["record_sha256"]:
                return False
        if kind == "thread_spawn_edges":
            if session.adapter != "codex-local" or not whole_codex_tree_readback(
                    session, close, data["capture_id"], codex_tree, row, receipts):
                return False
        observed.add((owner, scope, kind))
    if not expected <= observed or (after_drain and len(artifacts) != len(expected)):
        return False
    witnessed = defaultdict(dict)
    stream_exits = set()
    for receipt in receipts.values():
        if receipt["kind"] not in WHOLE_BOUNDARY_KINDS:
            continue
        fields = whole_fields(receipt)
        if fields["capture_scope"] != data["capture_id"] or fields["native_session_id"] != receipt["session_id"]:
            continue
        for artifact_alias in receipt["details"]["related_ids"]:
            row = artifacts.get(artifact_alias)
            ordinals = receipt["details"]["ordinals"]
            if (row is not None and receipt["owner_id"] == row["owner_id"]
                    and receipt["session_id"] == row["native_session_id"]
                    and row["final_sha256"] in (fields["record_sha256"], fields["transcript_sha256"])
                    and ordinals and (ordinals[0], ordinals[-1]) == (row["first_sequence"], row["last_sequence"])):
                kind = row["kind"]
                if kind == "scoped_rollout":
                    anchors = codex_rollouts.get(row["owner_id"], ())
                    if receipt["id"] in anchors:
                        indexed(witnessed[artifact_alias], whole_event(receipt), receipt["sequence"])
                    elif (anchors and receipt["kind"] == "ready" and whole_event(receipt) == kind
                          and receipt["sequence"] > close["sequence"]
                          and receipt["details"]["related_ids"] == [artifact_alias, *anchors]
                          and fields["record_sha256"] == row["final_sha256"]):
                        indexed(witnessed[artifact_alias], "readback", True)
                elif kind == "thread_spawn_edges" and receipt == close:
                    witnessed[artifact_alias]["readback"] = True
                elif kind in {"headless_stream", "native_invocations"} and whole_stream_readback(
                        receipt, row, receipts, close, session.root):
                    if kind == "headless_stream":
                        stream_exits.add(receipt["details"]["related_ids"][1])
                    witnessed[artifact_alias]["readback"] = True
                elif kind == "native_transcript" and session.adapter == "claude-cloud":
                    terminal = terminals.get(row["owner_id"])
                    if after_drain:
                        ordinary_stop = receipts[window["native_system"]["cloud_close"]["stop_id"]]
                        if receipt in (ordinary_stop, terminal) and fields["transcript_sha256"] == row["final_sha256"]:
                            witnessed[artifact_alias][whole_event(receipt)] = True
                        elif whole_cloud_reopen(receipt, row, close, terminal["id"]):
                            witnessed[artifact_alias]["readback"] = True
                    elif terminal is not None and (receipt == terminal if row["owner_id"] == session.root else
                            whole_cloud_reopen(receipt, row, close, terminal["id"])):
                        witnessed[artifact_alias]["readback"] = True
                elif session.adapter == "claude-cloud" and kind in {"native_otlp", "braintrust_scoped_rows"}:
                    if (whole_cloud_reopen(receipt, row, close) and (kind != "native_otlp" or
                            (fields["records_received"], fields["trace_rows"], fields["log_rows"]) ==
                            (flush["records_received"], flush["trace_rows"], flush["log_rows"]))):
                        witnessed[artifact_alias]["readback"] = True
                elif (kind not in {"scoped_rollout", "thread_spawn_edges", "headless_stream", "native_invocations"}
                        and receipt["kind"] == "ready" and whole_event(receipt) == kind
                        and receipt["sequence"] > close["sequence"]):
                    witnessed[artifact_alias]["readback"] = True
    if witnessed.keys() != artifacts.keys():
        return False
    for alias, row in artifacts.items():
        if after_drain and row["kind"] == "native_transcript" and witnessed[alias].keys() != {
                "Stop", "SessionEnd", "readback",
        }:
            return False
        if row["kind"] == "scoped_rollout" and witnessed[alias] != {
                "session_meta": row["first_sequence"], "task_complete": row["last_sequence"], "readback": True,
        }:
            return False
    if session.adapter == "antigravity-local":
        return stream_exits == {row["id"] for row in receipts.values() if row["owner_id"] == session.root
                                and row["kind"] in {"terminal", "flush"} and whole_event(row) == "process_exit"}
    return True


def whole_cloud_reopen(receipt, artifact, close, terminal=None):
    links = [artifact["artifact_alias"]]
    if terminal is not None:
        links.append(terminal)
    links.append(close["id"])
    fields = whole_fields(receipt)
    digest_field = "transcript_sha256" if terminal is not None else "record_sha256"
    return (receipt["kind"] == "ready" and whole_event(receipt) == artifact["kind"]
            and receipt["sequence"] > close["sequence"] and receipt["details"]["related_ids"] == links
            and fields[digest_field] == artifact["final_sha256"])


def whole_stream_readback(receipt, artifact, receipts, close, root):
    kind = artifact["kind"]
    aliases = receipt["details"]["related_ids"]
    if (receipt["kind"] != "ready" or whole_event(receipt) != kind or receipt["owner_id"] != root
            or len(aliases) != 2 or aliases[0] != artifact["artifact_alias"] or receipt["sequence"] <= close["sequence"]):
        return False
    exited = receipts.get(aliases[1])
    if (exited is None or exited["kind"] not in {"terminal", "flush"} or whole_event(exited) != "process_exit"
            or (exited["owner_id"], exited["session_id"]) != (root, receipt["session_id"])
            or kind == "native_invocations" and exited != close):
        return False
    field = "records_received" if kind == "headless_stream" else "log_rows"
    count = whole_fields(exited)[field]
    return (count is not None and count == whole_fields(receipt)["records_received"]
            and (artifact["first_sequence"], artifact["last_sequence"]) == (0, count - 1))


def whole_input_bounds(session, data, receipts, native_sessions, start, stop):
    bounds = {session.root: (start["sequence"], stop["sequence"])}
    start_events, stop_events = WHOLE_AGENT_EVENTS[session.adapter]
    capture = data["capture_id"]
    for agent in data["agents"]:
        owner = agent["agent_id"]
        if owner == session.root or owner not in native_sessions:
            continue
        lower, upper = (receipts.get(agent[key]) for key in ("start", "stop"))
        if lower is None or upper is None:
            continue
        start_event, stop_event = whole_event(lower), whole_event(upper)
        scope = native_sessions[owner]
        if (start_event in start_events and stop_event in stop_events
                and whole_boundary_is(lower, "start", start_event, owner, scope, capture)
                and whole_boundary_is(upper, {"stop", "terminal"}, stop_event, owner, scope, capture)):
            bounds[owner] = (max(start["sequence"], lower["sequence"]), min(stop["sequence"], upper["sequence"]))
    return bounds


def whole_input_in_bounds(receipt, bounds):
    interval = bounds.get(receipt["owner_id"])
    return interval is not None and interval[0] < receipt["sequence"] < interval[1]


def whole_input_custody(session, data, receipts, native_sessions, start, stop):
    custody = data["window"]["native_system"]["custody"]["input_readback"]
    mechanism, _, _ = WHOLE_SOURCE_CUSTODY[session.adapter]
    if (custody["mechanism"], custody["open_receipt"], custody["closed_receipt"]) != (
        mechanism, start["id"], stop["id"],
    ):
        return False
    codex_turns = None
    if session.adapter == "codex-local":
        markers = defaultdict(list)
        for receipt in receipts.values():
            if (receipt["kind"] in WHOLE_BOUNDARY_KINDS and receipt["owner_id"] == session.root
                    and receipt["session_id"] == start["session_id"]
                    and whole_fields(receipt)["capture_scope"] == data["capture_id"]
                    and whole_fields(receipt)["native_session_id"] == start["session_id"]):
                markers[whole_event(receipt)].append(receipt)
        turn = whole_codex_root_turn(markers, start, stop)
        if turn is None:
            return False
        identity, bounds = turn
        codex_turns = {identity: bounds}
    owner_bounds = whole_input_bounds(session, data, receipts, native_sessions, start, stop)
    admissions = {}
    for receipt in receipts.values():
        if receipt["kind"] != "input":
            continue
        fields = whole_fields(receipt)
        owner = receipt["owner_id"]
        if (not whole_input_in_bounds(receipt, owner_bounds)
                or native_sessions.get(owner) != receipt["session_id"]
                or fields["native_session_id"] != receipt["session_id"]
                or fields["native_agent_id"] != owner):
            return False
        if codex_turns is not None and (not whole_codex_in_turn(receipt, codex_turns)
                or not whole_durable_input(session, receipt, receipts, turns=codex_turns)):
            return False
        accepted = fields["accepted_id"]
        previous = admissions.get(accepted)
        if session.adapter == "claude-local" and previous is not None:
            if whole_unclassified_input(receipt, previous):
                continue
            if whole_unclassified_input(previous, receipt):
                admissions[accepted] = receipt
                continue
        indexed(admissions, accepted, receipt)
    if len(custody["accepted_ids"]) != len(admissions) or set(custody["accepted_ids"]) != admissions.keys():
        return False
    if not whole_durable_admissions_match(session, admissions, receipts, owner_bounds, codex_turns):
        return False

    claimed_actors = {row["provenance_id"] for row in data["inputs"]}
    for receipt in receipts.values():
        if receipt["kind"] == "ingress" and (whole_event(receipt) in {"ingress", "hosted_exact_initial"}
                                             or whole_fields(receipt)["origin_label"] == "supervised_human"):
            interval = owner_bounds.get(receipt["owner_id"])
            if receipt["id"] not in claimed_actors or interval is None or receipt["sequence"] >= interval[1]:
                return False

    submitted = set(custody["submitted_ids"])
    if len(submitted) != len(custody["submitted_ids"]):
        return False
    joined = set()
    for submission_id in submitted:
        launch = receipts.get(submission_id)
        if launch is None or launch["kind"] != "ingress":
            return False
        fields = whole_fields(launch)
        accepted_id = fields["accepted_id"]
        admission = admissions.get(accepted_id)
        if admission is None or accepted_id in joined:
            return False
        native = whole_fields(admission)
        if ((launch["owner_id"], launch["session_id"]) != (admission["owner_id"], admission["session_id"])
                or fields["native_agent_id"] != native["native_agent_id"]
                or fields["native_session_id"] != native["native_session_id"]
                or fields["ingress_id"] is None or fields["ingress_id"] != native["ingress_id"]
                or launch["sequence"] >= stop["sequence"]):
            return False
        joined.add(accepted_id)
    root_instruction = False
    for row in data["inputs"]:
        if row["source_kind"] not in {"programmatic", "human"}:
            continue
        if row["accepted_id"] not in joined:
            return False
        if row["agent_id"] != session.root or root_instruction:
            continue
        native = admissions[row["accepted_id"]]
        provenance = receipts.get(row["provenance_id"])
        if (native["id"] == row["receipt_id"] and provenance is not None and provenance["id"] in submitted
                and whole_input_kind(session, row, native, provenance, receipts) == row["source_kind"]):
            root_instruction = True
    return root_instruction or not (data["generations"] or any(row["kind"] == "generation" for row in receipts.values()))


def whole_cloud_projection(session, receipts, native_session, close, start, stop, successor, drain, *, after_drain=False):
    structural_events = CLOUD_AFTER_DRAIN_STRUCTURAL_EVENTS if after_drain else CLOUD_STRUCTURAL_EVENTS
    parent_links = {}
    root_interactions = set()
    model_tokens = {}
    logged_requests = set()
    logs = 0
    for row in receipts.values():
        kind = row["kind"]
        fields = whole_fields(row)
        if kind in WHOLE_BOUNDARY_KINDS and (fields["capture_scope"] != close["capture_scope"]
                                            or fields["boot_scope"] != close["boot_scope"]):
            return False
        if row["owner_id"] == session.root and kind in {"start", "successor"} and row not in (start, successor):
            return False
        if kind not in WHOLE_INPUT_KINDS | WHOLE_GENERATION_KINDS:
            continue
        if (row["session_id"] != native_session or fields["native_session_id"] != native_session
                or row["sequence"] >= drain["sequence"]):
            return False
        event = whole_event(row)
        if kind == "generation" and event == "claude_code.llm_request":
            response = fields["native_response_id"]
            if (response is None or not whole_model_semantics(session, row)
                    or not start["sequence"] < row["sequence"] < stop["sequence"]):
                return False
            owner = "root" if after_drain else fields["native_agent_id"]
            indexed(model_tokens, response, (response, owner, fields["native_model"], fields["token_counters"][:4]))
            parent_links[row["id"]] = fields["parent_span_ids"]
        elif kind == "corroboration" and event in structural_events:
            parent_links[row["id"]] = fields["parent_span_ids"]
            if event == "claude_code.interaction" and row["owner_id"] == session.root:
                root_interactions.add(row["id"])
        elif kind == "corroboration" and event == "claude_code.api_request":
            logs += 1
            logged_requests.add(fields["native_request_id"])

    if not logged_requests <= model_tokens.keys():
        return False
    check_cycles(parent_links)
    if any(parent not in parent_links for span, parents in parent_links.items()
           if span not in root_interactions for parent in parents):
        return False
    parent_rows = sorted((span, parents) for span, parents in parent_links.items() if parents)
    token_rows = sorted(model_tokens.values())
    parent_digest = hashlib.sha256(json.dumps(parent_rows, sort_keys=True).encode()).hexdigest()
    token_digest = hashlib.sha256(json.dumps(token_rows, sort_keys=True).encode()).hexdigest()
    source_counts = len(parent_links), logs, len(model_tokens)
    drain_fields = whole_fields(drain)
    return (source_counts == (drain_fields["trace_rows"], drain_fields["log_rows"], drain_fields["model_responses"])
            == (close["matched_trace_rows"], close["matched_log_rows"], close["matched_model_rows"])
            and parent_digest == close["scoped_parent_digest"] == close["stored_parent_digest"]
            and token_digest == close["scoped_token_digest"] == close["stored_token_digest"])


def whole_cloud_boundaries(session, data, receipts, native_session, start, terminal, drain):
    window = data["window"]
    system = window["native_system"]
    close = system["cloud_close"]
    successor_session = close["new_session_id"]
    if (close["old_session_id"] != native_session or successor_session == native_session
            or set(system["session_ids"]) != {native_session, successor_session}
            or close["capture_scope"] != data["capture_id"] or window["process_exit_code"] is not None
            or (close["startup_id"], close["close_id"], close["drain_id"])
               != (start["id"], terminal["id"], drain["id"])):
        return False
    if window["scope"] == CLOUD_AFTER_DRAIN:
        return whole_cloud_after_drain_boundaries(session, data, receipts, close, start, terminal, drain)

    native_markers = (
        ("startup_id", "start", "SessionStart", "startup", native_session),
        ("stop_id", "stop", "Stop", "Stop", native_session),
        ("ready_id", "ready", "ReadyToClear", "ReadyToClear", native_session),
        ("close_id", "terminal", "SessionEnd", "SessionEnd", native_session),
        ("successor_id", "successor", "SessionStart", "clear", successor_session),
        ("drain_id", "flush", "DrainComplete", "DrainComplete", native_session),
    )
    for key, kind, event, source, scope in native_markers:
        row = receipts.get(close[key])
        if not whole_boundary_is(row, kind, event, session.root, scope, close["capture_scope"], close["boot_scope"]):
            return False
        fields = whole_fields(row)
        if fields["source"] != source or False in (fields["collector_live"], fields["forwarder_live"]):
            return False
        if fields["prior_native_session_id"] != (native_session if key == "successor_id" else None):
            return False
    stop, ready, successor = (receipts[close[key]] for key in ("stop_id", "ready_id", "successor_id"))
    submit = receipts.get(close["submit_id"])
    if not whole_boundary_is(submit, "input", "UserPromptSubmit", session.root, native_session):
        return False
    regular_inputs = {row["receipt_id"] for row in data["inputs"] if row["source_kind"] in {"programmatic", "human"}}
    if regular_inputs != {submit["id"]}:
        return False
    for row in receipts.values():
        if row["kind"] == "input" and (row["sequence"] >= ready["sequence"]
                or (row["id"] != submit["id"] and row["owner_id"] == session.root
                    and whole_event(row) == "UserPromptSubmit" and whole_fields(row)["native_item_type"] == "user_prompt")):
            return False
    anchors = (start, submit, stop, ready, terminal, successor, drain)
    if (not whole_boundary_order(anchors, lambda row: row["sequence"])
            or not whole_boundary_order(anchors, lambda row: whole_fields(row)["observed_unix_ns"])):
        return False
    if not whole_cloud_children_before_stop(session, data, receipts, submit, stop, close):
        return False
    startup_fields, stop_fields, terminal_fields, new_fields, drain_fields = map(
        whole_fields, (start, stop, terminal, successor, drain),
    )
    if (stop_fields["active_background"] != 0 or stop_fields["scheduled_work"] != 0
            or not all(fields["collector_live"] is True and fields["forwarder_live"] is True
                       for fields in (startup_fields, drain_fields))
            or terminal_fields["transcript_sha256"] is None
            or stop_fields["transcript_sha256"] != terminal_fields["transcript_sha256"]
            or new_fields["model_responses"] != 0
            or drain_fields["pending_batches"] != 0 or drain_fields["delta"] is not False
            or close["pending_batches"] != 0 or any(close["drain_delta"].values())):
        return False
    return whole_cloud_projection(session, receipts, native_session, close, start, stop, successor, drain)


def whole_cloud_after_drain_boundaries(session, data, receipts, close, start, terminal, drain):
    native_session = close["old_session_id"]
    successor_session = close["new_session_id"]
    capture, boot = close["capture_scope"], close["boot_scope"]
    if (session.agent_ids != (session.root,) or len(data["agents"]) != 1
            or len(data["window"]["native_system"]["session_ids"]) != 2
            or close["ready_id"] != close["stop_id"]
            or not all(SHA256.fullmatch(alias) for alias in (session.root, native_session, successor_session, capture, boot))):
        return False

    submit, stop, successor = (receipts.get(close[key]) for key in ("submit_id", "stop_id", "successor_id"))
    if (not whole_boundary_is(submit, "input", "UserPromptSubmit", session.root, native_session)
            or not whole_boundary_is(stop, "stop", "Stop", session.root, native_session, capture, boot)
            or not whole_boundary_is(successor, "successor", "SessionStart", session.root, successor_session, capture, boot)):
        return False
    lifecycle = (start, stop, terminal, drain, successor)
    lifecycle_ids = {row["id"] for row in lifecycle}
    for row in receipts.values():
        kind = row["kind"]
        if (kind in {"replay", "spawn", "attempt_failed_before_response"}
                or (kind == "input" and row != submit)
                or (kind == "ready" and whole_event(row) not in {
                    "native_transcript", "native_otlp", "braintrust_scoped_rows",
                })
                or (kind in WHOLE_BOUNDARY_KINDS - {"ready"} and row["id"] not in lifecycle_ids)):
            return False

    if (len(data["inputs"]) != 1 or data["inputs"][0]["receipt_id"] != submit["id"]
            or data["inputs"][0]["source_kind"] != "programmatic"):
        return False
    anchors = (start, submit, stop, terminal, drain, successor)
    if (not whole_boundary_order(anchors, lambda row: row["sequence"])
            or not whole_boundary_order(anchors, lambda row: whole_fields(row)["observed_unix_ns"])):
        return False
    startup, stopped, ended, flushed, reopened = map(whole_fields, lifecycle)
    if (tuple(fields["source"] for fields in (startup, stopped, ended, flushed, reopened)) !=
            ("startup", "Stop", "SessionEnd", "DrainComplete", "clear")
            or any(fields["prior_native_session_id"] is not None for fields in (startup, stopped, ended, flushed))
            or reopened["prior_native_session_id"] != native_session
            or startup["collector_live"] is not True or startup["forwarder_live"] is not True
            or any(fields["collector_live"] is not False or fields["forwarder_live"] is not False
                   for fields in (flushed, reopened))
            or stopped["active_background"] != 0 or stopped["scheduled_work"] != 0
            or reopened["model_responses"] != 0 or flushed["pending_batches"] != 0 or flushed["delta"] is not False
            or close["pending_batches"] != 0 or any(close["drain_delta"].values())):
        return False
    transcript_digest = whole_cloud_after_drain_transcript(session, receipts, submit, stop)
    return (transcript_digest is not None and transcript_digest == stopped["transcript_sha256"] == ended["transcript_sha256"]
            and whole_cloud_projection(session, receipts, native_session, close, start, stop, successor, drain,
                                       after_drain=True))


def whole_cloud_after_drain_transcript(session, receipts, submit, stop):
    admitted = whole_fields(submit)
    accepted, digest = admitted["accepted_id"], admitted["digest"]
    if digest is None or not SHA256.fullmatch(accepted):
        return None
    input_witnesses = [row for row in receipts.values()
                       if row["kind"] == "ingress" and whole_event(row) == "native_transcript"]
    if len(input_witnesses) != 1:
        return None
    witness = input_witnesses[0]
    if (witness["id"] not in submit["details"]["related_ids"] or whole_fields(witness)["digest"] != digest
            or not submit["sequence"] < witness["sequence"] < stop["sequence"]
            or not whole_durable_acceptance_matches(session, submit, witness, "user_prompt")):
        return None

    # The same request must appear in the original transcript, the scoped LLM
    # span and exactly one API log with all four raw counters.
    generations, transcript, logs = {}, {}, {}
    sources = {"claude_code.llm_request": ("generation", generations),
               "native_transcript": ("corroboration", transcript),
               "claude_code.api_request": ("corroboration", logs)}
    for row in receipts.values():
        if row["kind"] not in {"generation", "corroboration"}:
            continue
        event = whole_event(row)
        if event not in sources:
            if row["kind"] != "corroboration" or event not in CLOUD_AFTER_DRAIN_STRUCTURAL_EVENTS:
                return None
            continue
        kind, records = sources[event]
        fields = whole_fields(row)
        request = fields["native_request_id"]
        raw = whole_partition_raw(session, row)
        if (row["kind"] != kind or not submit["sequence"] < row["sequence"] < stop["sequence"]
                or request is None or not SHA256.fullmatch(request) or request in records
                or (event != "claude_code.api_request" and fields["native_model"] is None)
                or len(raw) != 4 or any(counter is None or counter > 10**12 for counter in raw)):
            return None
        if kind == "generation" and (fields["source_class"] not in CLOUD_ROOT_SOURCES
                or WHOLE_RESPONSE_OUTCOMES.get(fields["terminal_status"]) != "completed"
                or not fields["native_attempt_count"] == row["details"]["attempt"] == 1
                or not fields["attempt_ordinals"] == row["details"]["ordinals"] == [1]
                or not whole_cloud_parent(row, receipts, session)):
            return None
        response = fields["native_response_id"]
        if response != request and (event != "claude_code.api_request" or response is not None):
            return None
        records[request] = (fields["native_model"], raw, fields["native_message_id"])

    if not generations or generations.keys() != transcript.keys() or generations.keys() != logs.keys():
        return None
    responses = []
    for request, (model, raw, message) in sorted(transcript.items()):
        log_model, log_raw, _ = logs[request]
        if (message is None or not SHA256.fullmatch(message)
                or (model, raw) != generations[request][:2] or log_raw != raw or log_model not in (None, model)):
            return None
        responses.append({"request_sha256": request, "message_sha256": message, "model": model,
                          **dict(zip(CLOUD_RAW_TOKEN_FIELDS, raw))})
    return whole_receipt_digest({"accepted_input_sha256": digest, "responses": responses})


def whole_cloud_children_before_stop(session, data, receipts, submit, stop, close):
    scope = close["old_session_id"], close["capture_scope"], close["boot_scope"]
    linked = set()
    for agent in data["agents"]:
        owner = agent["agent_id"]
        if owner == session.root:
            continue
        child_start, child_stop = (receipts.get(agent[key]) for key in ("start", "stop"))
        if (not whole_boundary_is(child_start, "start", "SubagentStart", owner, *scope)
                or not whole_boundary_is(child_stop, "stop", "SubagentStop", owner, *scope)):
            return False
        ordered = (submit, child_start, child_stop, stop)
        if not whole_boundary_order(ordered, lambda row: row["sequence"]):
            return False
        timed = [row for row in ordered if whole_fields(row)["observed_unix_ns"] is not None]
        if not whole_boundary_order(timed, lambda row: whole_fields(row)["observed_unix_ns"]):
            return False
        linked.update((child_start["id"], child_stop["id"]))
    return linked == {row["id"] for row in receipts.values() if row["kind"] in WHOLE_BOUNDARY_KINDS
                      and whole_event(row) in {"SubagentStart", "SubagentStop"}}


def whole_antigravity_segments(session, data, receipts, markers, start, stop, flush):
    resumed = data["window"]["scope"] == "fresh_and_explicit_resume"
    segment_tags = ("init", "result", "process_exit")
    for tag in segment_tags + ("Stop",):
        markers[tag].sort(key=lambda row: row["sequence"])
    if any(len(markers[tag]) != 1 + resumed for tag in segment_tags) or markers["process_exit"][-1] != flush:
        return False

    child_intervals = []
    for agent in data["agents"]:
        if agent["agent_id"] == session.root:
            continue
        opened, ended = (receipts.get(agent[key]) for key in ("start", "stop"))
        if (opened is None or ended is None or opened["owner_id"] != ended["owner_id"]
                or opened["owner_id"] != agent["agent_id"] or opened["session_id"] != ended["session_id"]
                or ended["details"]["active"] is not False):
            return False
        child_intervals.append((opened["sequence"], ended["sequence"]))

    covered_children = 0
    covered_hooks = 0
    hook_tags = ("PreInvocation", "PostInvocation")
    last_exit = start["sequence"]
    for init, result, exited in zip(*(markers[tag] for tag in segment_tags)):
        low, high = init["sequence"], exited["sequence"]
        if not last_exit < low < result["sequence"] < high or whole_fields(result)["exit_status"] != 0:
            return False
        last_exit = high
        stops = [row for row in markers["Stop"] if low < row["sequence"] < high]
        if not stops or stops[-1]["details"]["active"] is not False:
            return False
        idle = stops[-1]
        for opened, ended in child_intervals:
            if low < opened < high:
                if not opened < ended < idle["sequence"]:
                    return False
                covered_children += 1

        hooks = {tag: {} for tag in hook_tags}
        for tag in hook_tags:
            for row in markers[tag]:
                if not low < row["sequence"] < high:
                    continue
                aliases = row["details"]["related_ids"]
                if len(aliases) != 1 or aliases[0] in hooks[tag]:
                    return False
                hooks[tag][aliases[0]] = row["sequence"]
                covered_hooks += 1
        pre, post = (hooks[tag] for tag in hook_tags)
        if not pre or pre.keys() != post.keys() or any(seq >= post[alias] for alias, seq in pre.items()):
            return False
    return (idle == stop and covered_children == len(child_intervals)
            and covered_hooks == sum(len(markers[tag]) for tag in hook_tags))


def whole_claude_ledger(session, data, receipts, ledger, typed_start, typed_end):
    details = ledger["details"]
    ordinals = details["ordinals"]
    received = whole_fields(ledger)["records_received"]
    if (not ordinals or ordinals[0] != 0 or len(ordinals) != received
            or any(left + 1 != right for left, right in zip(ordinals, ordinals[1:]))):
        return False
    readbacks = data["window"]["native_system"]["custody"]["source_readback"]
    artifact_aliases = {row["artifact_alias"] for row in readbacks
                        if row["owner_id"] == session.root and row["native_session_id"] == ledger["session_id"]
                        and row["kind"] == "typed_ledger" and row["final_sha256"] is not None
                        and row["final_sha256"] == whole_fields(ledger)["record_sha256"]
                        and (row["first_sequence"], row["last_sequence"]) == (ordinals[0], ordinals[-1])}
    related = details["related_ids"]
    if not related or related[0] not in artifact_aliases:
        return False
    witnesses = [receipts.get(alias) for alias in related[1:]]
    if (not witnesses or witnesses[0] != typed_start or witnesses[-1] != typed_end
            or any(row is None or row["session_id"] != ledger["session_id"]
                   or not typed_start["sequence"] <= row["sequence"] <= typed_end["sequence"] for row in witnesses)):
        return False
    source_ordinals = []
    for row in witnesses:
        source = row["details"]["ordinals"]
        if not source or len(source) != 1:
            return False
        source_ordinals.append(source[0])
    if (source_ordinals[0] != ordinals[0] or source_ordinals[-1] != ordinals[-1]
            or any(left >= right for left, right in zip(source_ordinals, source_ordinals[1:]))):
        return False
    required = {row["receipt_id"] for row in data["inputs"]}
    required.update(row["id"] for row in receipts.values() if whole_event(row) == "turn.step")
    required.update(row["id"] for row in receipts.values() if row["kind"] == "input"
                    and whole_event(row) in {"prompt.submit", "session.append"})
    return (required <= {row["id"] for row in witnesses}
            and any(row["kind"] == "ready" and whole_event(row) == "typed_ledger"
                    and row["owner_id"] == session.root and row["session_id"] == ledger["session_id"]
                    and row["sequence"] > ledger["sequence"]
                    and whole_fields(row)["record_sha256"] == whole_fields(ledger)["record_sha256"]
                    and whole_fields(row)["records_received"] == received
                    and row["details"]["related_ids"] == related
                    and row["details"]["ordinals"] == source_ordinals for row in receipts.values()))


def whole_codex_root_turn(markers, start, stop):
    tags = ("thread.started", "turn.started", "turn.completed", "session_meta", "task_started", "task_complete")
    if any(len(markers[tag]) != 1 for tag in tags):
        return None
    thread, opened, ended, meta, began, completed = (markers[tag][0] for tag in tags)
    turn_ids = opened["details"]["related_ids"]
    if (thread["kind"] != "start" or opened["kind"] != "start" or ended["kind"] not in {"stop", "terminal"}
            or len(turn_ids) != 1 or ended["details"]["related_ids"] != turn_ids
            or not whole_boundary_order((start, thread, opened, ended, stop), lambda row: row["sequence"])
            or not whole_codex_durable(meta, began, completed, None, turn_ids[0], start, stop)):
        return None
    lower = max(opened["sequence"], began["sequence"])
    upper = min(ended["sequence"], completed["sequence"])
    if lower >= upper:
        return None
    return (start["owner_id"], start["session_id"], turn_ids[0]), {True: lower, False: upper}


def whole_local_boundaries(session, data, receipts, native_session, start, stop, flush):
    window = data["window"]
    adapter = session.adapter
    capture = data["capture_id"]
    markers = defaultdict(list)
    for row in receipts.values():
        if row["kind"] not in WHOLE_BOUNDARY_KINDS:
            continue
        fields = whole_fields(row)
        if fields["capture_scope"] != capture or row["session_id"] != fields["native_session_id"]:
            return False
        if row["owner_id"] == session.root:
            if row["session_id"] != native_session:
                return False
            markers[row["details"]["source_event"]].append(row)
    exits = markers["process_exit"]
    if (window["process_exit_code"] != 0 or not exits or markers["SessionStart"] != [start]
            or not whole_boundary_order((start, stop, flush), lambda row: row["sequence"])):
        return False
    for row in exits:
        codes = (row["details"]["exit_code"], whole_fields(row)["exit_status"])
        if 0 not in codes or any(code != 0 for code in codes if code is not None):
            return False

    if adapter == "claude-local":
        if (stop["details"]["reason"] != "other" or whole_fields(start)["collector_live"] is not True
                or len(exits) != 1 or not stop["sequence"] < exits[0]["sequence"] < flush["sequence"]):
            return False
        typed_tags = ("session.start", "session.end", "typed_ledger_contiguous")
        if any(len(markers[tag]) != 1 for tag in typed_tags):
            return False
        typed_start, typed_end, ledger = (markers[tag][0] for tag in typed_tags)
        return (whole_boundary_order((typed_start, typed_end, exits[0]), lambda row: row["sequence"])
                and typed_end["sequence"] <= ledger["sequence"] <= flush["sequence"]
                and whole_claude_ledger(session, data, receipts, ledger, typed_start, typed_end)
                and whole_fields(flush)["pending_batches"] in (None, 0)
                and whole_fields(flush)["delta"] in (None, False))
    if adapter == "codex-local":
        turn = whole_codex_root_turn(markers, start, stop)
        admitted_turns = {whole_fields(row)["native_turn_id"] for row in receipts.values()
                          if row["owner_id"] == session.root and row["kind"] == "input"
                          and whole_fields(row)["native_item_type"] == "UserMessage"}
        return (len(exits) == 1 and turn is not None and markers["Stop"] == [stop]
                and stop["details"]["related_ids"] == [turn[0][2]] and admitted_turns == {turn[0][2]})

    resumed = window["scope"] == "fresh_and_explicit_resume"
    replays = [row for row in receipts.values() if row["kind"] == "replay"]
    if len(replays) != resumed or not whole_antigravity_segments(session, data, receipts, markers, start, stop, flush):
        return False
    return not resumed or whole_ag_resume_scope(session, data, receipts, replays[0]) is not None


def whole_boundaries(session, data, receipts):
    """Verify native closure and exact accepted-input custody independently."""
    window = data["window"]
    system = window["native_system"]
    hosted = session.adapter == "claude-cloud"
    if (window["overflow"] or window["lost_records"]
            or hosted != (window["scope"] in CLOUD_SCOPES)
            or (window["scope"] == "fresh_and_explicit_resume" and session.adapter != "antigravity-local")):
        return False, False
    start, stop, flush = (receipts.get(window[key]) for key in ("start", "stop", "flush"))
    if start is None:
        return False, False
    scope = start["session_id"]
    capture = data["capture_id"]
    terminal = hosted or session.adapter == "claude-local"
    stop_kind = "terminal" if terminal else {"stop", "terminal"}
    stop_event = "SessionEnd" if terminal else "Stop"
    if (not whole_boundary_is(start, "start", "SessionStart", session.root, scope, capture)
            or whole_fields(start)["source"] != "startup"
            or not whole_boundary_is(stop, stop_kind, stop_event, session.root, scope, capture)
            or not whole_boundary_order((start, stop), lambda row: row["sequence"])
            or (hosted and (stop["details"]["reason"] != "clear"
                           or whole_fields(start)["boot_scope"] != system["cloud_close"]["boot_scope"]
                           or whole_fields(stop)["boot_scope"] != system["cloud_close"]["boot_scope"]))):
        return False, False
    native_sessions = {session.root: scope}
    for agent in data["agents"]:
        boundary = receipts.get(agent["start"])
        if boundary is not None and boundary["owner_id"] == agent["agent_id"] and agent["agent_id"] != session.root:
            native_sessions[agent["agent_id"]] = boundary["session_id"]
    input_complete = whole_input_custody(session, data, receipts, native_sessions, start, stop)
    if native_sessions.keys() != set(session.agent_ids):
        return False, input_complete
    if not hosted and set(system["session_ids"]) != set(native_sessions.values()):
        return False, input_complete
    flush_kind, flush_event = ("flush", "DrainComplete") if hosted else (
        ("flush", "otlp_flush") if session.adapter == "claude-local" else ({"flush", "terminal"}, "process_exit")
    )
    if not whole_boundary_is(flush, flush_kind, flush_event, session.root, scope, capture):
        return False, input_complete
    closed = (whole_cloud_boundaries if hosted else whole_local_boundaries)(session, data, receipts, scope, start, stop, flush)
    return closed and whole_source_readback(session, data, receipts, native_sessions), input_complete


WHOLE_AGENT_EVENTS = {
    "claude-local": ({"SessionStart", "SubagentStart"}, {"SessionEnd", "SubagentStop"}),
    "claude-cloud": ({"SessionStart", "SubagentStart"}, {"SessionEnd", "SubagentStop"}),
    "codex-local": ({"SessionStart", "SubagentStart", "task_started"}, {"Stop", "SubagentStop", "task_complete"}),
    "antigravity-local": ({"SessionStart", "init"}, {"Stop", "result"}),
}
WHOLE_INVENTORY_EVENTS = {
    "claude-local": ("native_transcript", "spawn"),
    "claude-cloud": ("native_transcript", "SubagentStart"),
    "codex-local": ("thread_spawn_edges", "thread_spawn_edges"),
    "antigravity-local": ("step_update", "step_update"),
}
WHOLE_INPUT_EVENTS = {
    "claude-local": {"prompt.submit"},
    "claude-cloud": {"UserPromptSubmit"},
    "codex-local": {"UserPromptSubmit"},
    "antigravity-local": {"USER_INPUT", "USER_EXPLICIT"},
}
WHOLE_DURABLE_INPUT = {
    "claude-local": ("user_prompt.message.uuid", "user_prompt"),
    "claude-cloud": ("native_transcript", "user_prompt"),
    "codex-local": ("item_completed", "UserMessage"),
    "antigravity-local": ("USER_INPUT", "USER_INPUT"),
}
WHOLE_GENERATION_EVENTS = {
    "claude-local": ("claude_code.llm_request", {"claude_code.api_request"}),
    "claude-cloud": ("claude_code.llm_request", {"native_transcript", "Braintrust"}),
    "codex-local": ("PostModelRequest", {"token_usage_record"}),
    "antigravity-local": ("PLANNER_RESPONSE", {"step_update", "PostInvocation"}),
}


def whole_event(receipt):
    return receipt["details"]["source_event"]


def whole_fields(receipt):
    return receipt["details"]["source_fields"]


def whole_owned_receipt(receipts, identity, agent, kinds):
    if identity is None or identity not in receipts:
        return None
    receipt = receipts[identity]
    if receipt["owner_id"] != agent or receipt["kind"] not in kinds:
        raise SourceError
    return receipt


def whole_inventory(session, data, receipts, window):
    declared = set(session.agent_ids)
    known = {}
    inventory_event, spawn_event = WHOLE_INVENTORY_EVENTS[session.adapter]
    window_start, window_stop = (data["window"][key] for key in ("start", "stop"))
    capture = data["capture_id"]
    root_opening = receipts.get(window_start)
    root_scope = root_opening["session_id"] if root_opening is not None else None
    if not whole_boundary_is(root_opening, "start", "SessionStart", session.root, root_scope, capture):
        root_scope = None
    inventory_scopes = set()
    inventory_anchors = defaultdict(dict)
    spawns = {}
    tree = []
    for receipt in receipts.values():
        kind = receipt["kind"]
        fields = whole_fields(receipt)
        if kind in WHOLE_INVENTORY_KINDS and whole_event(receipt) == inventory_event:
            tree.append(receipt)
        if kind == "inventory":
            if (receipt["owner_id"] != session.root or fields["native_agent_id"] != session.root
                    or fields["native_parent_agent_id"] is not None or fields["ancestry"]):
                raise SourceError
            members = set(fields["members"])
            if not members <= declared:
                raise SourceError
            if whole_event(receipt) != inventory_event:
                continue
            envelope_scope = receipt["session_id"]
            same_window = (root_scope in {envelope_scope, fields["native_session_id"]}
                           or fields["lifecycle_start_id"] == window_start or fields["lifecycle_stop_id"] == window_stop)
            anchors = inventory_anchors[root_scope if same_window else envelope_scope]
            indexed(anchors, "envelope_scope", envelope_scope)
            indexed(anchors, "members", members)
            for key in ("native_session_id", "lifecycle_start_id", "lifecycle_stop_id"):
                if fields[key] is not None:
                    indexed(anchors, key, fields[key])
            if (members == declared and len(fields["members"]) == len(members)
                    and fields["native_session_id"] == envelope_scope
                    and (fields["lifecycle_start_id"], fields["lifecycle_stop_id"]) == (window_start, window_stop)):
                inventory_scopes.add(envelope_scope)
        elif kind == "spawn":
            owner = verify_membership(fields["native_agent_id"], session)
            parent = fields["native_parent_agent_id"]
            if (owner == session.root or parent is None or parent not in declared
                    or fields["native_session_id"] != receipt["session_id"]):
                raise SourceError
            indexed(spawns, owner, receipt)
    for row in data["agents"]:
        agent = verify_membership(row["agent_id"], session)
        indexed(known, agent, row)
    start_events, stop_events = WHOLE_AGENT_EVENTS[session.adapter]
    opening_scopes = {session.root: root_scope} if root_scope is not None else {}
    for agent, row in known.items():
        if agent == session.root:
            continue
        opening = receipts.get(row["start"])
        if opening is None:
            continue
        event, scope = whole_event(opening), opening["session_id"]
        if event in start_events and whole_boundary_is(opening, "start", event, agent, scope, capture):
            opening_scopes[agent] = scope
    inventory_complete = root_scope is not None and inventory_scopes == {root_scope}
    parent_ids = {agent: row["parent_id"] for agent, row in known.items() if row["parent_id"] is not None}
    check_cycles({agent: (parent,) for agent, parent in parent_ids.items()})
    if session.adapter == "codex-local":
        close = receipts.get(data["window"]["flush"])
        artifacts = data["window"]["native_system"]["custody"]["source_readback"]
        inventory_complete = inventory_complete and any(
            row["kind"] == "thread_spawn_edges" and whole_codex_tree_readback(session, close, data["capture_id"], tree, row, receipts)
            for row in artifacts
        )
    for agent, row in known.items():
        parent = row["parent_id"]
        if (agent == session.root) != (parent is None) or (parent is not None and parent not in declared):
            raise SourceError
        spawn = spawns.get(agent)
        if spawn is not None and whole_fields(spawn)["native_parent_agent_id"] != parent:
            raise SourceError
        ancestry = tuple(ancestors(agent, parent_ids))
        if parent is not None and (not inventory_complete or not whole_spawn_witness(
                spawn, row, parent, spawn_event, ancestry, session.root, opening_scopes)):
            window.uncertain[agent].add("missing_agent")
            continue
        start = whole_owned_receipt(receipts, row["start"], agent, {"start"})
        stop = whole_owned_receipt(receipts, row["stop"], agent, {"stop", "terminal"})
        if parent is not None and not whole_child_in_parent_window(start, stop, known.get(parent), receipts, data["capture_id"]):
            window.uncertain[agent].add("missing_agent")
            continue
        codex_child = session.adapter == "codex-local" and parent is not None
        if codex_child:
            markers = whole_codex_child_markers(row, receipts, start)
            if not whole_codex_child_header(markers.get("session_meta"), parent, start, data["capture_id"]):
                window.uncertain[agent].add("missing_agent")
                continue
        window.native_agents.add(agent)
        if parent is not None:
            window.parents[agent] = parent
        if (start is None or stop is None or whole_event(start) not in start_events or
                whole_event(stop) not in stop_events or start["session_id"] != stop["session_id"] or
                start["sequence"] >= stop["sequence"] or any(item not in receipts for item in row["receipt_ids"])):
            window.uncertain[agent].add("source_incomplete")
        elif codex_child and not whole_codex_child_turn(row, receipts, whole_fields(spawn), start, stop, markers):
            window.uncertain[agent].add("source_incomplete")
    unresolved = {agent for agent in window.native_agents
                  if any(parent not in window.native_agents for parent in ancestors(agent, parent_ids))}
    for agent in unresolved:
        window.uncertain[agent].add("missing_agent")
    window.native_agents.difference_update(unresolved)
    if not inventory_complete or window.native_agents != declared:
        window.reasons.add("missing_agent")


def whole_child_in_parent_window(start, stop, parent, receipts, capture):
    if parent is None:
        return False
    lower = whole_owned_receipt(receipts, parent["start"], parent["agent_id"], {"start"})
    upper = whole_owned_receipt(receipts, parent["stop"], parent["agent_id"], {"stop", "terminal"})
    return all(whole_fields(row)["capture_scope"] == capture and whole_fields(row)["native_session_id"] == row["session_id"]
               and (lower is None or lower["sequence"] < row["sequence"])
               and (upper is None or row["sequence"] < upper["sequence"]) for row in (start, stop) if row is not None)


def whole_spawn_witness(receipt, row, parent, event, ancestry, root, opening_scopes):
    if receipt is None:
        return False
    fields = whole_fields(receipt)
    owner = receipt["owner_id"]
    return (whole_event(receipt) == event and owner in {row["agent_id"], parent} and
            receipt["session_id"] == opening_scopes.get(owner) and
            fields["native_edge_id"] is not None and fields["lifecycle_start_id"] == row["start"] and
            fields["lifecycle_stop_id"] == row["stop"] and tuple(fields["ancestry"]) == ancestry and
            bool(ancestry) and ancestry[-1] == root and receipt["id"] in row["receipt_ids"])


def whole_codex_child_markers(row, receipts, start):
    kinds = {"session_meta": {"start"}, "task_started": {"start"}, "task_complete": {"stop", "terminal"}}
    events = {}
    if start is None:
        return events
    for identity in row["receipt_ids"]:
        marker = receipts.get(identity)
        if marker is None:
            continue
        event = whole_event(marker)
        if event in kinds:
            if (marker["owner_id"], marker["session_id"]) != (row["agent_id"], start["session_id"]):
                raise SourceError
            if marker["kind"] in kinds[event]:
                indexed(events, event, marker)
    return events


def whole_codex_child_header(meta, parent, start, capture):
    if start is None or not whole_boundary_is(meta, "start", "session_meta", start["owner_id"], start["session_id"], capture):
        return False
    if whole_fields(meta)["source"] != "subagent.thread_spawn":
        return False
    links = meta["details"]["related_ids"]
    if len(links) != 2 or start["sequence"] >= meta["sequence"]:
        return False
    if links[0] != parent:
        raise SourceError
    return True


def whole_codex_child_turn(row, receipts, spawn, start, stop, events):
    if len(events) != 3 or spawn["native_turn_id"] is None:
        return False
    admitted = {marker["id"] for marker in events.values()}
    if any(marker["id"] not in admitted and whole_event(marker) in events
           and (marker["owner_id"], marker["session_id"]) == (row["agent_id"], start["session_id"])
           for marker in receipts.values()):
        return False
    meta, began, ended = (events[event] for event in ("session_meta", "task_started", "task_complete"))
    return whole_codex_durable(meta, began, ended, row["parent_id"], spawn["native_turn_id"], start, stop)


def whole_codex_durable(meta, began, ended, parent, turn, start, stop):
    if (meta["kind"], began["kind"], ended["kind"]) not in {("start", "start", "stop"), ("start", "start", "terminal")}:
        return False
    meta_ids = meta["details"]["related_ids"]
    expected_parent = [] if parent is None else [parent]
    return (whole_fields(meta)["source"] == ("exec" if parent is None else "subagent.thread_spawn")
            and len(meta_ids) == len(expected_parent) + 1 and meta_ids[:-1] == expected_parent
            and began["details"]["related_ids"] == [turn]
            and ended["details"]["related_ids"] == [turn, meta_ids[-1]]
            and whole_boundary_order((start, meta, began, ended, stop), lambda row: row["sequence"]))


def whole_input_kind(session, row, native, provenance, receipts):
    delegated_append = (session.adapter == "claude-local" and row["source_kind"] == "delegate" and
                        whole_event(native) == "session.append")
    if whole_event(native) not in WHOLE_INPUT_EVENTS[session.adapter] and not delegated_append:
        return None
    accepted_id = row["accepted_id"]
    fields = whole_fields(native)
    if fields["accepted_id"] != accepted_id or fields["native_agent_id"] != row["agent_id"]:
        raise SourceError
    if fields["native_session_id"] != native["session_id"]:
        raise SourceError
    kind = row["source_kind"]
    if provenance is None:
        return None
    ingress = whole_fields(provenance)
    if (ingress["accepted_id"] != accepted_id or ingress["native_agent_id"] != row["agent_id"] or
            provenance["session_id"] != native["session_id"] or ingress["native_session_id"] != native["session_id"]):
        raise SourceError
    if fields["ingress_id"] != provenance["id"]:
        return None
    actor_event = "hosted_exact_initial" if session.adapter == "claude-cloud" and kind == "programmatic" else "ingress"
    if (fields["source_event"] != whole_event(native) or whole_event(provenance) != actor_event
            or ingress["source_event"] != actor_event or ingress["ingress_id"] != provenance["id"]):
        return None
    if fields["digest"] is not None and ingress["digest"] is not None and fields["digest"] != ingress["digest"]:
        raise SourceError
    if session.adapter == "codex-local" and (
            kind not in {"programmatic", "human"} or ingress["native_item_type"] != "UserMessage"
            or None in (fields["native_turn_id"], ingress["native_turn_id"])
            or fields["digest"] != ingress["digest"]):
        return None
    if session.adapter == "codex-local" and ingress["native_turn_id"] != fields["native_turn_id"]:
        raise SourceError
    if session.adapter == "claude-local" and kind in {"delegate", "system"}:
        if kind == "delegate":
            item = "user" if delegated_append else "user_prompt"
            if (row["agent_id"] != session.root and fields["origin_label"] == "coordinator"
                    and ingress["origin_label"] in {"delegate", "coordinator"}
                    and fields["native_item_type"] == ingress["native_item_type"] == item
                    and whole_durable_input(session, native, receipts, ("native_transcript", item) if delegated_append else None)):
                return kind
        elif (whole_event(native) == "prompt.submit" and fields["origin_label"] == "task-notification"
              and ingress["origin_label"] == "system"
              and fields["native_item_type"] == ingress["native_item_type"] == "task-notification"
              and whole_durable_input(session, native, receipts, ("user_prompt.message.uuid", "task-notification"))):
            return kind
        return None
    if kind in {"programmatic", "human"} and not whole_durable_input(session, native, receipts):
        return None
    if kind == "human":
        if session.adapter == "claude-local" and fields["origin_label"] != "composer":
            if fields["origin_label"] == "sdk" and ingress["origin_label"] == "supervised_human":
                raise SourceError
            return None
        return kind if ingress["origin_label"] == "supervised_human" else None
    if kind == "programmatic":
        if ingress["origin_label"] not in {"sdk", "programmatic", "automation_initial"}:
            return None
        if session.adapter == "claude-local" and fields["origin_label"] == "composer":
            raise SourceError
        if session.adapter.startswith("claude-") and (fields["origin_label"] not in {"sdk", "automation_initial"} or
                                                      fields["digest"] is None or ingress["digest"] is None):
            return None
        return kind
    native_origins = {"delegate": {"delegate", "coordinator"}, "system": {"system", "task-notification"},
                      "tool": {"tool", "tool-result"}, "resume": {"resume"}, "approval": {"approval"}}
    return kind if (fields["origin_label"] in native_origins.get(kind, ()) and ingress["origin_label"] == kind) else None


def whole_durable_acceptance_matches(session, native, witness, item_type):
    fields = whole_fields(native)
    other = whole_fields(witness)
    if (witness["kind"] != "ingress" or witness["session_id"] != native["session_id"]
            or witness["owner_id"] != native["owner_id"]
            or any(other[key] != fields[key] for key in ("native_session_id", "native_agent_id", "accepted_id", "native_turn_id"))
            or other["native_item_type"] != item_type or fields["native_item_type"] != item_type):
        raise SourceError
    if fields["digest"] is not None and other["digest"] is not None and fields["digest"] != other["digest"]:
        raise SourceError
    return (other["source_event"] == whole_event(witness) and (session.adapter != "codex-local"
            or (other["origin_label"] is None and fields["digest"] == other["digest"])))


def whole_durable_admissions_match(session, admissions, receipts, owner_bounds, turns):
    sources = {WHOLE_DURABLE_INPUT[session.adapter]}
    if session.adapter == "claude-local":
        sources.add(("user_prompt.message.uuid", "task-notification"))
    for witness in receipts.values():
        if witness["kind"] != "ingress":
            continue
        fields = whole_fields(witness)
        item = fields["native_item_type"]
        source = whole_event(witness), item
        child_transcript = (session.adapter == "claude-local" and witness["owner_id"] != session.root
                            and source == ("native_transcript", "user"))
        if source not in sources and not child_transcript:
            continue
        native = admissions.get(fields["accepted_id"])
        if (native is None or not whole_durable_acceptance_matches(session, native, witness, item)
                or not whole_input_in_bounds(witness, owner_bounds)
                or turns is not None and not whole_codex_in_turn(witness, turns)):
            return False
    return True


def whole_durable_input(session, native, receipts, source=None, *, turns=None):
    event, item_type = source or WHOLE_DURABLE_INPUT[session.adapter]
    matched = False
    for related in native["details"]["related_ids"]:
        witness = receipts.get(related)
        if witness is None or whole_event(witness) != event:
            continue
        if (whole_durable_acceptance_matches(session, native, witness, item_type)
                and (turns is None or whole_codex_in_turn(witness, turns))):
            matched = True
    return matched


def whole_unclassified_input(candidate, known):
    fields, original = whole_fields(candidate), whole_fields(known)
    return (fields["origin_label"] in {None, "unclassified"} and
            original["origin_label"] not in {None, "unclassified"} and
            all(fields[name] == original[name] for name in ("accepted_id", "native_agent_id", "native_session_id")) and
            all(fields[name] is None or fields[name] == original[name] for name in ("digest", "native_turn_id")))


def whole_inputs(session, data, receipts, window, complete_input_window):
    admissions = data["window"]["native_system"]["custody"]["input_readback"]
    seen = {}
    used_receipts = set()
    accepted_receipts = {}
    counts = dict.fromkeys(session.agent_ids, 0)
    for row in data["inputs"]:
        agent = verify_membership(row["agent_id"], session)
        if row["accepted_id"] in seen:
            indexed(seen, row["accepted_id"], row)
            continue
        seen[row["accepted_id"]] = row
        native = whole_owned_receipt(receipts, row["receipt_id"], agent, {"input"})
        provenance = whole_owned_receipt(receipts, row["provenance_id"], agent, {"ingress"})
        kind = whole_input_kind(session, row, native, provenance, receipts) if native is not None else None
        if native is not None:
            used_receipts.add(native["id"])
            accepted_receipts[row["accepted_id"]] = native
        if kind in {"programmatic", "human"} and provenance["id"] not in admissions["submitted_ids"]:
            kind = None
        if kind is None:
            window.uncertain[agent].add("missing_user_requests")
        elif kind == "human":
            counts[agent] += 1
    native_inputs = {record["id"] for record in receipts.values() if record["kind"] == "input"}
    if session.adapter == "claude-local":
        for receipt_id in native_inputs - used_receipts:
            candidate = receipts[receipt_id]
            known = accepted_receipts.get(whole_fields(candidate)["accepted_id"])
            if known is not None and whole_unclassified_input(candidate, known):
                used_receipts.add(receipt_id)
    if not complete_input_window or set(seen) != set(admissions["accepted_ids"]) or native_inputs != used_receipts:
        window.reasons.add("missing_user_requests")
        return
    window.human_requests.update({agent: amount for agent, amount in counts.items()
                                  if "missing_user_requests" not in window.uncertain[agent]})


def whole_tokens(receipt, session):
    if not whole_model_semantics(session, receipt):
        return UNKNOWN_TOKENS
    fields = whole_fields(receipt)
    semantics = fields["token_semantics"]
    uncached, out, read, write, reasoning = fields["token_counters"]
    if semantics == "claude_raw":
        include = verified_sum((uncached, read, write))
        reasoning = None
    elif semantics == "neon_partition":
        if fields["native_model"] != "gemini-4-neon-high":
            return UNKNOWN_TOKENS
        include = verified_sum((uncached, read))
    else:
        include = uncached
    native_total = fields["native_total_tokens"]
    if native_total is not None:
        if session.adapter != "codex-local" or (include is not None and out is not None and native_total != include + out):
            raise SourceError
    counters = (include, out, read, write, reasoning)
    if any(left is not None and right is not None and left != right
           for left, right in zip(counters, token_values(receipt["details"]["usage"]))):
        raise SourceError
    return counters


def whole_partition_raw(session, receipt):
    fields = whole_fields(receipt)
    if not whole_model_semantics(session, receipt):
        return ()
    if fields["token_semantics"] == "claude_raw":
        return fields["token_counters"][:4]
    if fields["token_semantics"] == "neon_partition" and fields["native_model"] == "gemini-4-neon-high":
        return fields["token_counters"]
    return ()


def whole_require_counter_agreement(*sources):
    known = {}
    for counts in sources:
        for slot, count in enumerate(counts):
            if count is not None:
                indexed(known, slot, count)


def whole_pre_model(native, receipts, turns):
    match_keys = ("native_session_id", "native_agent_id", "native_turn_id", "native_request_id",
                  "native_attempt_id", "source_class")
    observed = whole_fields(native)
    if (observed["native_agent_id"], observed["native_session_id"]) != (native["owner_id"], native["session_id"]):
        raise SourceError
    after_number = whole_codex_attempt_number(native)
    known_after_number = whole_codex_known_attempt_number(native)
    after_in_turn = observed["source_class"] == "sampling" and whole_codex_in_turn(native, turns)
    matching = None
    for related_id in native["details"]["related_ids"]:
        before = receipts.get(related_id)
        if before is None or whole_event(before) != "PreModelRequest":
            continue
        fields = whole_fields(before)
        if (before["kind"] != "corroboration" or (before["owner_id"], before["session_id"])
                != (native["owner_id"], native["session_id"])
                or any(fields[key] is not None and observed[key] is not None and observed[key] != fields[key]
                       for key in match_keys)):
            raise SourceError
        known_before_number = whole_codex_known_attempt_number(before)
        same_attempt = any(fields[key] is not None and observed[key] is not None
                           for key in ("native_request_id", "native_attempt_id"))
        if (same_attempt and known_before_number is not None and known_after_number is not None
                and known_before_number != known_after_number):
            raise SourceError
        if (not after_in_turn or before["sequence"] >= native["sequence"] or not whole_codex_in_turn(before, turns)
                or any(fields[key] is None or observed[key] is None for key in match_keys)
                or whole_codex_attempt_number(before) is None or after_number is None
                or not whole_codex_pre_without_response(before)):
            continue
        if matching is not None and matching["sequence"] != before["sequence"]:
            raise SourceError
        matching = before
    return matching["id"] if matching is not None else None


def whole_codex_attempt_number(receipt):
    details = receipt["details"]
    number = details["attempt"]
    fields = whole_fields(receipt)
    if (number is not None and number > 0 and fields["native_attempt_count"] == 1
            and details["ordinals"] == fields["attempt_ordinals"] == [number]):
        return number
    return None


def whole_codex_known_attempt_number(receipt):
    details, fields = receipt["details"], whole_fields(receipt)
    known = {}
    if details["attempt"] is not None:
        indexed(known, "number", details["attempt"])
    for ordinals in (details["ordinals"], fields["attempt_ordinals"]):
        if ordinals and len(ordinals) == 1:
            indexed(known, "number", ordinals[0])
    return known.get("number")


def whole_codex_pre_without_response(receipt):
    fields = whole_fields(receipt)
    return fields["native_response_id"] is None and fields["token_semantics"] == "unavailable"


def whole_codex_record_pre_evidence(receipt, known):
    """Compare recorded native facts independently of the projection links."""
    details, fields = receipt["details"], whole_fields(receipt)
    for key, value in fields.items():
        if key != "token_counters" and value is not None and (key not in {"parent_span_ids", "attempt_ordinals"} or value):
            indexed(known, key, value)
    for key in ("exit_code", "active", "reason"):
        if details[key] is not None:
            indexed(known, key, details[key])
    if details["ordinals"]:
        indexed(known, "ordinals", details["ordinals"])
    number = whole_codex_known_attempt_number(receipt)
    if number is not None:
        indexed(known, "attempt_number", number)
    for key, values in (("raw", fields["token_counters"]), ("normalized", token_values(details["usage"]))):
        for slot, value in enumerate(values):
            if value is not None:
                indexed(known, (key, slot), value)


def whole_codex_pre_slot(receipt):
    return receipt["session_id"], receipt["owner_id"], receipt["sequence"]


def whole_codex_attempt_identity(receipt, number):
    fields = whole_fields(receipt)
    if (fields["native_agent_id"], fields["native_session_id"]) != (receipt["owner_id"], receipt["session_id"]):
        raise SourceError
    if fields["native_turn_id"] is None or fields["native_request_id"] is None or number is None or number <= 0:
        return None
    return (receipt["session_id"], receipt["owner_id"], fields["native_turn_id"], fields["native_request_id"],
            fields["source_class"], number)


def whole_codex_record_attempt_alias(receipt, number, aliases):
    fields = whole_fields(receipt)
    alias = fields["native_attempt_id"]
    if alias is None:
        return None
    known = aliases[receipt["session_id"], receipt["owner_id"], alias]
    for key in ("native_turn_id", "native_request_id", "source_class"):
        if fields[key] is not None:
            indexed(known, key, fields[key])
    if number is not None:
        indexed(known, "number", number)
    return known


def whole_codex_join_attempt_evidence(aliases, outcomes):
    for (scope, owner, alias), known in aliases.items():
        turn, request, source, number = (known.get(key) for key in (
            "native_turn_id", "native_request_id", "source_class", "number",
        ))
        if None in (turn, request, source, number) or number <= 0:
            continue
        attempt = outcomes[scope, owner, turn, request, source, number]
        indexed(attempt, "attempt", alias)
        for key in ("outcome", "response"):
            if key in known:
                indexed(attempt, key, known[key])


def whole_codex_unresolved_attempts(receipts, turns):
    outcomes = defaultdict(dict)
    aliases = defaultdict(dict)
    paired = {}
    for post in receipts.values():
        if post["kind"] not in {"generation", "attempt_failed_before_response"} or whole_event(post) != "PostModelRequest":
            continue
        fields = whole_fields(post)
        status = WHOLE_RESPONSE_OUTCOMES.get(fields["terminal_status"])
        if post["kind"] == "attempt_failed_before_response":
            outcome = "failed_before_response" if status == "failed" else None
        else:
            outcome = status if status in {"completed", "interrupted"} else None
        number = whole_codex_known_attempt_number(post)
        identity = whole_codex_attempt_identity(post, number)
        alias_evidence = whole_codex_record_attempt_alias(post, number, aliases)
        if identity is not None:
            known = outcomes[identity]
            if fields["native_attempt_id"] is not None:
                indexed(known, "attempt", fields["native_attempt_id"])
        for evidence in (outcomes[identity] if identity is not None else None, alias_evidence):
            if evidence is not None and number is not None and number > 0 and outcome is not None:
                indexed(evidence, "outcome", outcome)
                if fields["native_response_id"] is not None:
                    indexed(evidence, "response", fields["native_response_id"])
        pre_id = whole_pre_model(post, receipts, turns)
        if pre_id is not None and outcome is not None:
            indexed(paired, identity, whole_codex_pre_slot(receipts[pre_id]))
    closed_pre = set(paired.values())
    unresolved = set()
    pre_deliveries = defaultdict(list)
    for pre in receipts.values():
        if pre["kind"] != "corroboration" or whole_event(pre) != "PreModelRequest":
            continue
        fields = whole_fields(pre)
        number = whole_codex_known_attempt_number(pre)
        identity = whole_codex_attempt_identity(pre, number)
        whole_codex_record_attempt_alias(pre, number, aliases)
        if identity is not None and fields["native_attempt_id"] is not None:
            indexed(outcomes[identity], "attempt", fields["native_attempt_id"])
        pre_deliveries[whole_codex_pre_slot(pre)].append(pre)
    whole_codex_join_attempt_evidence(aliases, outcomes)
    for slot, copies in pre_deliveries.items():
        if any(whole_fields(pre)["source_class"] == "sampling" and whole_codex_in_turn(pre, turns) for pre in copies):
            known = {}
            for pre in copies:
                whole_codex_record_pre_evidence(pre, known)
        if slot not in closed_pre or not all(whole_codex_pre_without_response(pre) for pre in copies):
            unresolved.add(copies[0]["owner_id"])
    return unresolved


def whole_cloud_parent(native, receipts, session):
    expected = ("claude_code.interaction",) if native["owner_id"] == session.root else (
        "claude_code.tool.execution", "claude_code.tool", "claude_code.interaction",
    )
    for event in expected:
        parents = whole_fields(native)["parent_span_ids"]
        if len(parents) != 1:
            return False
        parent = receipts.get(parents[0])
        if parent is None or parent["kind"] != "corroboration" or whole_event(parent) != event:
            return False
        if parent["session_id"] != native["session_id"]:
            raise SourceError
        native = parent
    return native["owner_id"] == session.root


def whole_generation_shape(session, row, receipt):
    fields = whole_fields(receipt)
    if fields["native_agent_id"] != row["agent_id"] or fields["native_session_id"] != receipt["session_id"]:
        raise SourceError
    if fields["native_model"] is not None and row["model"] is not None and fields["native_model"] != row["model"]:
        raise SourceError
    if session.adapter == "antigravity-local":
        identity = [fields["native_session_id"], fields["native_generation_index"]]
        identity_known = identity[1] is not None
    else:
        identity = fields["native_response_id"]
        identity_known = identity is not None
    if identity_known and row["response_id"] is not None and row["response_id"] != identity:
        raise SourceError
    if session.adapter.startswith("claude-"):
        request = fields["native_request_id"]
        if identity_known and request is not None and request != identity:
            raise SourceError
    return identity_known


def whole_generation_supported(session, row, native, corroboration, receipts, codex_turns, scope):
    event, other_events = WHOLE_GENERATION_EVENTS[session.adapter]
    if whole_event(native) != event or whole_event(corroboration) not in other_events:
        return False
    fields = whole_fields(native)
    if (row["model"] is None or fields["native_model"] is None or whole_fields(corroboration)["native_model"] is None
            or not whole_model_semantics(session, native) or not whole_model_semantics(session, corroboration)):
        return False
    source = fields["source_class"]
    root = row["agent_id"] == session.root
    if session.adapter == "claude-cloud":
        if scope == CLOUD_AFTER_DRAIN:
            role_ok = root and source in CLOUD_ROOT_SOURCES
        else:
            role_ok = (source in {"sdk", "agent_classifier"} if root else source == "agent.builtin.general-purpose")
        return (role_ok and fields["native_request_id"] == fields["native_response_id"] and
                fields["native_attempt_count"] == 1 and fields["attempt_ordinals"] == [1] and
                None not in token_values(native["details"]["usage"])[:4] and
                whole_event(corroboration) == ("Braintrust" if source == "agent_classifier" else "native_transcript") and
                (source == "agent_classifier" or whole_fields(corroboration)["native_message_id"] is not None) and
                whole_cloud_parent(native, receipts, session))
    if session.adapter == "claude-local":
        role_ok = source in {"sdk", "prompt_suggestion"} if root else source == "agent.custom"
        return (role_ok and fields["native_request_id"] == fields["native_response_id"] and
                fields["native_attempt_id"] is not None and
                fields["native_attempt_id"] == whole_fields(corroboration)["native_attempt_id"] and
                fields["native_attempt_count"] == 1 and fields["attempt_ordinals"] == [1])
    if session.adapter == "codex-local":
        return (row["model"] == "gpt-6.2-sol" and source == "sampling"
                and whole_fields(corroboration)["native_turn_id"] == fields["native_turn_id"]
                and whole_pre_model(native, receipts, codex_turns) is not None)
    return (row["model"] == "gemini-4-neon-high" and source == "MODEL" and
            whole_ag_invocation(native, receipts))


def whole_model_semantics(session, receipt):
    native, witnesses = WHOLE_GENERATION_EVENTS[session.adapter]
    event = whole_event(receipt)
    if (event != native and event not in witnesses
            and (session.adapter, event) not in {("claude-local", "turn.step"), ("claude-cloud", "claude_code.api_request")}):
        return False
    expected = {"claude-local": "claude_raw", "claude-cloud": "claude_raw", "codex-local": "inclusive",
                "antigravity-local": "neon_partition"}[session.adapter]
    if session.adapter == "claude-cloud" and event == "Braintrust":
        expected = "inclusive"
    return whole_fields(receipt)["token_semantics"] == expected


def whole_ag_invocation(native, receipts):
    attempt = whole_fields(native)["native_attempt_id"]
    if attempt is None:
        return False
    matches = {}
    for related in native["details"]["related_ids"]:
        receipt = receipts.get(related)
        if receipt is None or whole_event(receipt) not in {"PreInvocation", "PostInvocation"}:
            continue
        if (receipt["owner_id"], receipt["session_id"]) != (native["owner_id"], native["session_id"]):
            raise SourceError
        if attempt in receipt["details"]["related_ids"]:
            indexed(matches, whole_event(receipt), receipt["sequence"])
    return len(matches) == 2 and matches["PreInvocation"] < native["sequence"] < matches["PostInvocation"]


def whole_claude_typed_step(native, receipts):
    fields = whole_fields(native)
    required = ("native_request_id", "native_response_id", "native_message_id", "native_model")
    optional = ("native_turn_id", "native_attempt_id", "native_attempt_count")
    candidates = {}
    for related in native["details"]["related_ids"]:
        witness = receipts.get(related)
        if witness is None or whole_event(witness) != "turn.step":
            continue
        other = whole_fields(witness)
        if (witness["kind"] != "corroboration" or witness["owner_id"] != native["owner_id"] or
                witness["session_id"] != native["session_id"] or
                any(other[key] != fields[key] for key in ("native_session_id", "native_agent_id", "source_class")) or
                any(fields[key] is not None and other[key] is not None and fields[key] != other[key]
                    for key in required + optional)):
            raise SourceError
        linked = all(fields[key] is not None and other[key] is not None for key in required)
        indexed(candidates, "turn.step", (witness, linked))
    return candidates.get("turn.step", (None, False))


def whole_cloud_logs(session, receipts):
    logs = {}
    if session.adapter == "claude-cloud":
        for receipt in receipts.values():
            if receipt["kind"] != "corroboration" or whole_event(receipt) != "claude_code.api_request":
                continue
            fields = whole_fields(receipt)
            request = fields["native_request_id"]
            if request is not None:
                if fields["native_response_id"] is not None and fields["native_response_id"] != request:
                    raise SourceError
                indexed(logs, request, (receipt["owner_id"], receipt["session_id"], fields["native_model"],
                                        whole_model_semantics(session, receipt), whole_tokens(receipt, session),
                                        whole_partition_raw(session, receipt)))
    return logs


def whole_ag_resume_scope(session, data, receipts, replay):
    window = data["window"]
    start, flush = (receipts.get(window[key]) for key in ("start", "flush"))
    if (session.adapter != "antigravity-local" or window["scope"] != "fresh_and_explicit_resume"
            or start is None or flush is None):
        return None
    native_session = start["session_id"]
    capture = data["capture_id"]
    fields = whole_fields(replay)
    if (replay["owner_id"] != session.root or fields["native_owner_id"] != session.root
            or {replay["session_id"], fields["native_session_id"], fields["previous_session_id"]} != {native_session}
            or whole_event(replay) != "resume" or fields["resume_kind"] != "explicit_id"
            or fields["prior_prefix_sha256"] is None or fields["prior_prefix_sha256"] != fields["replay_prefix_sha256"]
            or not whole_boundary_is(start, "start", "SessionStart", session.root, native_session, capture)
            or not whole_boundary_is(flush, {"flush", "terminal"}, "process_exit", session.root, native_session, capture)):
        return None
    inits = sorted((row for row in receipts.values()
                    if whole_boundary_is(row, "start", "init", session.root, native_session, capture)),
                   key=lambda row: row["sequence"])
    exits = sorted((row for row in receipts.values()
                    if whole_boundary_is(row, {"flush", "terminal"}, "process_exit", session.root, native_session, capture)),
                   key=lambda row: row["sequence"])
    if len(inits) != 2 or len(exits) != 2 or exits[-1] != flush:
        return None
    fresh, resumed = inits
    if (whole_fields(start)["source"] != "startup" or whole_fields(fresh)["prior_native_session_id"] is not None
            or whole_fields(resumed)["prior_native_session_id"] != native_session
            or not whole_boundary_order((start, fresh, exits[0], replay, resumed, flush), lambda row: row["sequence"])):
        return None
    for exited in exits:
        codes = (exited["details"]["exit_code"], whole_fields(exited)["exit_status"])
        if 0 not in codes or any(code not in (None, 0) for code in codes):
            return None
    return resumed, flush


def whole_ag_replay_affected(session, data, receipts, replays, native_rows, witnesses):
    if not replays and data["window"]["scope"] != "fresh_and_explicit_resume":
        return {row["owner_id"] for row in witnesses}
    receipt = replays[0] if len(replays) == 1 else None
    prior = sorted((row for row in native_rows.values() if receipt is None or row["sequence"] < receipt["sequence"]),
                   key=lambda row: row["sequence"])
    affected_prefix = {session.root, *(row["owner_id"] for row in prior), *(row["owner_id"] for row in witnesses)}
    scope = whole_ag_resume_scope(session, data, receipts, receipt) if receipt is not None else None
    if scope is None:
        return affected_prefix
    fields = whole_fields(receipt)
    if (fields["repeated_generation_ids"] != [row["id"] for row in prior] or
            fields["prior_generation_count"] != len(prior)):
        return affected_prefix
    resumed, flush = scope
    prior_by_id = {row["id"]: row for row in prior}
    prior_owners = {whole_ag_response_identity(row): row["owner_id"] for row in prior}
    unresolved = set()
    proved = set()
    for replay in witnesses:
        identity = whole_ag_response_identity(replay)
        links = replay["details"]["related_ids"]
        original = prior_by_id.get(links[0]) if len(links) == 1 else None
        if (original is None or identity != whole_ag_response_identity(original)
                or not receipt["sequence"] < resumed["sequence"] < replay["sequence"] < flush["sequence"]
                or (replay["owner_id"], replay["session_id"]) != (original["owner_id"], original["session_id"])
                or whole_fields(original) != whole_fields(replay)
                or not whole_model_semantics(session, original) or not whole_model_semantics(session, replay)
                or original["details"]["usage"] != replay["details"]["usage"]):
            if identity in prior_owners:
                unresolved.add(prior_owners[identity])
            elif original is None:
                unresolved.add(replay["owner_id"])
            if original is not None:
                unresolved.add(original["owner_id"])
        else:
            proved.add(original["id"])
    return unresolved | {row["owner_id"] for row in prior if row["id"] not in proved}


def whole_ag_response_identity(receipt):
    fields = whole_fields(receipt)
    step = fields["native_generation_index"]
    return (fields["native_session_id"], step) if step is not None else None


def whole_compare_models(session, native, corroboration):
    if native["session_id"] != corroboration["session_id"]:
        raise SourceError
    originals, witnesses = whole_fields(native), whole_fields(corroboration)
    keys = ("native_turn_id", "native_request_id", "native_message_id", "native_attempt_id", "native_attempt_count")
    if session.adapter in {"claude-local", "claude-cloud"}:
        keys += ("source_class",)
    if any(originals[key] is not None and witnesses[key] is not None and originals[key] != witnesses[key]
           for key in keys):
        raise SourceError
    successful = {"completed", "success", "successfully_completed", "DONE"}
    if (originals["terminal_status"] in successful) != (witnesses["terminal_status"] in successful):
        raise SourceError
    if (session.adapter == "codex-local" and originals["attempt_ordinals"] and witnesses["attempt_ordinals"]
            and witnesses["attempt_ordinals"] != originals["attempt_ordinals"]):
        raise SourceError


def whole_codex_turn_index(session, data, receipts):
    turns = {}
    durable_root_turns = {}
    spawned_turns = {}
    for receipt in receipts.values():
        event = whole_event(receipt)
        if receipt["kind"] == "spawn" and event == "thread_spawn_edges":
            fields = whole_fields(receipt)
            spawned_turns[fields["native_agent_id"]] = receipt["id"], fields["native_turn_id"]
        durable = event in {"task_started", "task_complete"}
        if receipt["owner_id"] != session.root or not (durable or event in {"turn.started", "turn.completed"}):
            continue
        opening = event in {"turn.started", "task_started"}
        aliases = receipt["details"]["related_ids"]
        expected_count = 2 if durable and not opening else 1
        expected_kind = {"start"} if opening else {"stop", "terminal"}
        if receipt["kind"] in expected_kind and len(aliases) == expected_count:
            index = durable_root_turns if durable else turns
            pairs = index.setdefault((receipt["owner_id"], receipt["session_id"], aliases[0]), {})
            indexed(pairs, opening, receipt["sequence"])
    for key, durables in durable_root_turns.items():
        pair = turns.get(key, {})
        if len(pair) == len(durables) == 2:
            pair[True] = max(pair[True], durables[True])
            pair[False] = min(pair[False], durables[False])
    for row in data["agents"]:
        owner = row["agent_id"]
        spawn_id, turn = spawned_turns.get(owner, (None, None))
        if owner == session.root or turn is None or spawn_id not in row["receipt_ids"]:
            continue
        start = receipts.get(row["start"])
        markers = whole_codex_child_markers(row, receipts, start)
        if not whole_codex_child_header(markers.get("session_meta"), row["parent_id"], start, data["capture_id"]):
            continue
        began, ended = (markers.get(event) for event in ("task_started", "task_complete"))
        if began is None or ended is None:
            continue
        turn_ids = began["details"]["related_ids"]
        end_ids = ended["details"]["related_ids"]
        if turn_ids == [turn] and len(end_ids) == 2 and turn == end_ids[0]:
            turns[(owner, start["session_id"], turn)] = {True: began["sequence"], False: ended["sequence"]}
    return turns


def whole_codex_in_turn(native, turns):
    turn = whole_fields(native)["native_turn_id"]
    pair = turns.get((native["owner_id"], native["session_id"], turn), {})
    return len(pair) == 2 and pair[True] < native["sequence"] < pair[False]


WHOLE_RESPONSE_OUTCOMES = {
    "completed": "completed", "success": "completed", "successfully_completed": "completed", "DONE": "completed",
    "interrupted": "interrupted", "cancelled": "interrupted", "canceled": "interrupted", "failed": "failed",
}


def whole_record_response_evidence(session, row, known, outcome):
    fields = whole_fields(row)
    metadata = ("native_model", "native_turn_id", "native_request_id", "native_message_id",
                "native_attempt_id", "native_attempt_count", "native_total_tokens")
    if session.adapter.startswith("claude-"):
        metadata += ("source_class",)
    for key in metadata:
        if fields[key] is not None:
            indexed(known, key, fields[key])
    if fields["attempt_ordinals"]:
        indexed(known, "attempt_ordinals", fields["attempt_ordinals"])
    if outcome is not None:
        indexed(known, "outcome", outcome)
    for semantics, values in (("normalized", whole_tokens(row, session)), ("raw", whole_partition_raw(session, row))):
        for index, value in enumerate(values):
            if value is not None:
                indexed(known, (semantics, index), value)


def whole_reconcile_native_responses(session, receipts):
    """Validate source response evidence before using generation projections."""
    native_event, witness_events = WHOLE_GENERATION_EVENTS[session.adapter]
    claude = session.adapter.startswith("claude-")
    if session.adapter == "claude-local":
        witness_events = witness_events | {"turn.step"}
    elif session.adapter == "claude-cloud":
        witness_events = witness_events | {"claude_code.api_request"}
    native_rows = {}
    native_responses = set()
    corroborated_responses = set()
    evidence = defaultdict(dict)
    unidentified = []
    unidentified_owners = set()
    for row in receipts.values():
        event = whole_event(row)
        native = row["kind"] == "generation" and event == native_event
        witness = row["kind"] == "corroboration" and event in witness_events
        replay_witness = session.adapter == "antigravity-local" and row["kind"] == "corroboration" and event == native_event
        if not native and not witness and not replay_witness:
            continue
        fields = whole_fields(row)
        if (row["owner_id"], row["session_id"]) != (fields["native_agent_id"], fields["native_session_id"]):
            raise SourceError
        outcome = WHOLE_RESPONSE_OUTCOMES.get(fields["terminal_status"])
        response = fields["native_response_id"]
        native_identified = native
        if session.adapter == "antigravity-local":
            response = whole_ag_response_identity(row)
        elif claude:
            request = fields["native_request_id"]
            if response is not None and request is not None and response != request:
                raise SourceError
            if native and response is None:
                native_identified = False
                unidentified_owners.add(row["owner_id"])
            response = response or request
        if response is None:
            if not replay_witness:
                unidentified.append((row, witness, outcome))
            continue
        if native_identified:
            native_rows[row["id"]] = row
            native_responses.add(response)
        elif witness:
            corroborated_responses.add(response)
        known = evidence[response]
        indexed(known, "owner", row["owner_id"])
        indexed(known, "scope", row["session_id"])
        if claude:
            indexed(known, "native_request_id", response)
        if replay_witness:
            # Exact owner conflicts are fatal even if the replay lineage later fails.
            continue
        whole_record_response_evidence(session, row, known, outcome)

    # A durable Claude message can identify conflicting evidence even when the
    # native request is missing. Only a proved native response can cover a step.
    message_responses = {}
    if claude:
        for response, known in evidence.items():
            message = known.get("native_message_id")
            if message is not None:
                indexed(message_responses, (known["owner"], known["scope"], message), response)
    message_evidence = defaultdict(dict)
    for row, witness, outcome in unidentified:
        owner = row["owner_id"]
        message = whole_fields(row)["native_message_id"]
        response = None
        if claude and message is not None:
            key = (owner, row["session_id"], message)
            response = message_responses.get(key)
            known = evidence[response] if response is not None else message_evidence[key]
            whole_record_response_evidence(session, row, known, outcome)
        else:
            whole_tokens(row, session)
        if not witness or response not in native_responses:
            unidentified_owners.add(owner)
    unmatched_owners = {evidence[response]["owner"] for response in corroborated_responses - native_responses}
    return native_rows, unmatched_owners, unidentified_owners


def whole_generations(session, data, receipts, window, codex_turns):
    scope = data["window"]["scope"]
    models = set(data["window"]["native_system"]["model_allowlist"])
    cloud_logs = whole_cloud_logs(session, receipts)
    by_response = {}
    used = set()
    native_rows, unmatched_owners, unidentified_owners = whole_reconcile_native_responses(session, receipts)
    for owner in unmatched_owners:
        window.uncertain[owner].add("source_incomplete")
    for owner in unidentified_owners:
        window.uncertain[owner].add("missing_model_steps")
    agent_bounds = {row["agent_id"]: (receipts.get(row["start"]), receipts.get(row["stop"]))
                    for row in data["agents"]}
    close = data["window"]["native_system"].get("cloud_close")
    for row in data["generations"]:
        agent = verify_membership(row["agent_id"], session)
        reasons = window.uncertain[agent]
        native = whole_owned_receipt(receipts, row["native_receipt"], agent, {"generation"})
        corroboration = whole_owned_receipt(receipts, row["corroborating_receipt"], agent, {"corroboration"})
        response_id = row["response_id"]
        if native is not None:
            used.add(native["id"])
            native_tokens = whole_tokens(native, session)
        if corroboration is not None:
            witness_tokens = whole_tokens(corroboration, session)
        if close is not None and native is not None and native["session_id"] != close["old_session_id"]:
            window.reasons.add("source_incomplete")
            continue
        if native is None or response_id is None or not whole_generation_shape(session, row, native):
            reasons.add("missing_model_steps")
            continue
        if whole_event(native) != WHOLE_GENERATION_EVENTS[session.adapter][0]:
            reasons.update({"unverified_mapping", "missing_model_steps"})
            continue
        matching_witness = (corroboration is not None and whole_event(corroboration) in WHOLE_GENERATION_EVENTS[session.adapter][1]
                            and whole_generation_shape(session, row, corroboration))
        native_raw = whole_partition_raw(session, native)
        witness_raw = ()
        if matching_witness:
            whole_compare_models(session, native, corroboration)
            witness_raw = whole_partition_raw(session, corroboration)
            whole_require_counter_agreement(native_tokens, witness_tokens)
            whole_require_counter_agreement(native_raw, witness_raw)
        start, stop = agent_bounds.get(agent, (None, None))
        if ((start is not None and (native["session_id"] != start["session_id"] or
                                   native["sequence"] <= start["sequence"])) or
                (stop is not None and native["sequence"] >= stop["sequence"])):
            reasons.add("source_incomplete")
            continue
        if session.adapter == "codex-local" and not whole_codex_in_turn(native, codex_turns):
            reasons.add("source_incomplete")
            continue
        typed_step = True
        if session.adapter == "claude-local" and whole_fields(native)["source_class"] != "prompt_suggestion":
            typed, linked = whole_claude_typed_step(native, receipts)
            typed_step = False
            if typed is not None:
                if not linked or not whole_model_semantics(session, typed):
                    reasons.add("unverified_mapping")
                typed_tokens = whole_tokens(typed, session)
                if linked:
                    whole_require_counter_agreement(native_raw, witness_raw, whole_partition_raw(session, typed))
                    whole_require_counter_agreement(native_tokens, witness_tokens if matching_witness else (), typed_tokens)
                    typed_step = None not in typed_tokens[:4]
        tokens = UNKNOWN_TOKENS
        if row["status"] == "interrupted":
            reasons.add("source_incomplete")
        elif row["status"] != "completed" or whole_fields(native)["terminal_status"] not in {
                "completed", "success", "successfully_completed", "DONE",
        }:
            reasons.add("unverified_mapping")
        if row["model"] not in models:
            reasons.add("unverified_mapping")
        elif matching_witness and whole_generation_supported(session, row, native, corroboration, receipts, codex_turns, scope):
            left, right = native_tokens, witness_tokens
            if typed_step:
                tokens = tuple(a if a == b else None for a, b in zip(left, right))
            if None in tokens[:2]:
                reasons.add("missing_tokens")
        elif corroboration is not None:
            reasons.add("unverified_mapping")
        else:
            reasons.add("missing_tokens")
        identity = tuple(response_id) if isinstance(response_id, list) else response_id
        native_model = whole_fields(native)["native_model"]
        model = row["model"] if native_model is not None else None
        if identity in cloud_logs:
            log_owner, log_session, log_model, log_semantics, log_usage, log_raw = cloud_logs[identity]
            if ((agent, native["session_id"]) != (log_owner, log_session)
                    or (log_model is not None and native_model is not None and log_model != native_model)):
                raise SourceError
            if log_semantics:
                whole_require_counter_agreement(native_tokens, witness_tokens if matching_witness else (), log_usage)
                whole_require_counter_agreement(native_raw, witness_raw, log_raw)
                tokens = tuple(a if b is not None or index >= 4 else None
                               for index, (a, b) in enumerate(zip(tokens, log_usage)))
            else:
                reasons.add("unverified_mapping")
                tokens = UNKNOWN_TOKENS
            if None in tokens[:2]:
                reasons.add("missing_tokens")
        status = row["status"]
        previous = by_response.get(identity)
        if previous is not None:
            prior_agent, prior_status, prior = previous
            if (agent != prior_agent or (model is not None and prior.model is not None and model != prior.model)
                    or status != prior_status and "unknown" not in (status, prior_status)):
                raise SourceError
            whole_require_counter_agreement(prior.tokens, tokens)
            tokens = tuple(new if new is not None else old for old, new in zip(prior.tokens, tokens))
            model = model if model is not None else prior.model
            if status == "unknown":
                status = prior_status
        by_response[identity] = agent, status, Observation(1, model, tokens)

    for agent, _, observation in by_response.values():
        window.observations[agent].append(observation)
    replays = [receipt for receipt in receipts.values() if receipt["kind"] == "replay"]
    replay_witnesses = []
    for receipt in receipts.values():
        if receipt["kind"] == "generation" and receipt["id"] not in used:
            window.uncertain[receipt["owner_id"]].add("missing_model_steps")
        if session.adapter == "antigravity-local" and receipt["kind"] == "corroboration" and whole_event(receipt) == "PLANNER_RESPONSE":
            replay_witnesses.append(receipt)
        if receipt["kind"] == "attempt_failed_before_response":
            start, stop = agent_bounds.get(receipt["owner_id"], (None, None))
            fields = whole_fields(receipt)
            if (session.adapter != "codex-local" or whole_event(receipt) != "PostModelRequest" or
                    fields["terminal_status"] != "failed" or fields["source_class"] != "sampling" or
                    start is None or stop is None or not start["sequence"] < receipt["sequence"] < stop["sequence"] or
                    receipt["session_id"] != start["session_id"] or not whole_codex_in_turn(receipt, codex_turns) or
                    whole_pre_model(receipt, receipts, codex_turns) is None):
                window.uncertain[receipt["owner_id"]].add("source_incomplete")
    if replays or replay_witnesses or data["window"]["scope"] == "fresh_and_explicit_resume":
        for agent in whole_ag_replay_affected(session, data, receipts, replays, native_rows, replay_witnesses):
            window.uncertain[agent].add("overlapping_history")


def whole_session(session, data):
    window_data, receipts = whole_schema(session, data)
    native_scope = set(window_data["native_system"]["session_ids"])
    agents = set(session.agent_ids)
    if any(row["owner_id"] not in agents or row["session_id"] not in native_scope
           for row in receipts.values()):
        raise SourceError
    window = Window(whole_source=True)
    complete, input_window = whole_boundaries(session, data, receipts)
    if not complete:
        window.reasons.add("source_incomplete")
    whole_inventory(session, data, receipts, window)
    whole_inputs(session, data, receipts, window, input_window)
    codex_turns = {}
    if session.adapter == "codex-local":
        codex_turns = whole_codex_turn_index(session, data, receipts)
        for owner in whole_codex_unresolved_attempts(receipts, codex_turns):
            window.uncertain[owner].add("source_incomplete")
    whole_generations(session, data, receipts, window, codex_turns)
    if window_data["scope"] == CLOUD_AFTER_DRAIN:
        if not complete:
            window.withheld_metrics = METRIC_FIELDS
        elif (window.uncertain[session.root] | window.reasons) - {"missing_user_requests"}:
            window.withheld_metrics = ("model_steps", *TOKEN_FIELDS)
    return window


ADAPTERS = {
    "claude-local": claude_local,
    "codex-local": codex_local,
    "claude-cloud": claude_cloud,
    "antigravity-local": antigravity_local,
}


def verified_sum(values):
    values = tuple(values)
    return None if None in values else sum(values)


def agent_report(agent, session, window):
    observations = window.observations.get(agent, [])
    parent = window.parents.get(agent)
    reasons = set(window.uncertain.get(agent, ()))
    human_requests = window.human_requests.get(agent)
    if human_requests is None:
        reasons.add("missing_user_requests")
    if not window.whole_source or window.reasons:
        reasons.add("source_incomplete")
    if agent not in window.native_agents or (agent != session.root and parent is None):
        reasons.add("missing_agent")
    models = sorted({row.model for row in observations if row.model is not None})
    empty_work_verified = window.whole_source and not reasons
    steps = verified_sum(row.steps for row in observations) if observations or empty_work_verified else None
    tokens = tuple(
        verified_sum(row.tokens[index] for row in observations) if observations
        else (0 if empty_work_verified and index < 2 else None)
        for index in range(len(TOKEN_FIELDS))
    )
    if "overlapping_history" in reasons:
        steps = None
        tokens = token_values(None)
    if steps is None or "missing_model_steps" in reasons:
        steps = None
        if not window.whole_source or not reasons.intersection({"overlapping_history", "missing_agent"}):
            reasons.add("missing_model_steps")
    withheld = window.whole_source and reasons.intersection({"overlapping_history", "unverified_mapping", "missing_agent"})
    if None in tokens[:2] and not withheld:
        reasons.add("missing_tokens")
    if reasons:
        reasons.add("source_incomplete")
    metrics = dict(zip(METRIC_FIELDS, (steps, human_requests, *tokens)))
    if window.whole_source and "missing_agent" in reasons:
        models = []
        metrics = dict.fromkeys(METRIC_FIELDS)
    metrics.update(dict.fromkeys(window.withheld_metrics))
    return {
        "agent_id": agent,
        "parent_agent_id": parent,
        "models": models,
        "complete": not reasons,
        "reasons": sorted(reasons),
        "metrics": metrics,
    }


def totals(agents):
    return {key: verified_sum(agent["metrics"][key] for agent in agents) for key in METRIC_FIELDS}


def session_report(session):
    data = load_export(session)
    reader = whole_session if session.version == WHOLE_VERSIONS[session.adapter] else ADAPTERS[session.adapter]
    window = reader(session, data)
    check_cycles({agent: (parent,) for agent, parent in window.parents.items()})
    if session.root in window.parents:
        raise SourceError
    agents = [agent_report(agent, session, window) for agent in sorted(session.agent_ids)]
    root = next(agent for agent in agents if agent["agent_id"] == session.root)
    descendants = [agent for agent in agents if agent is not root]

    def reaches_root(agent):
        return session.root in ancestors(agent["agent_id"], window.parents)

    linked_descendants = all(reaches_root(agent) for agent in descendants)
    if window.whole_source:
        linked_descendants = (linked_descendants and window.native_agents == set(session.agent_ids)
                              and "missing_agent" not in window.reasons)
    if linked_descendants and (descendants or window.whole_source):
        child_totals = totals(descendants)
        combined = totals(agents)
    else:
        child_totals = dict.fromkeys(METRIC_FIELDS)
        combined = dict.fromkeys(METRIC_FIELDS)
    reasons = window.reasons | {reason for agent in agents for reason in agent["reasons"]}
    complete = window.whole_source and linked_descendants and not reasons
    return {
        "session_id": session.id,
        "role": session.role,
        "adapter": session.adapter,
        "source_version": session.version,
        "coverage": "whole_session" if complete else "observed_window",
        "complete": complete,
        "reasons": sorted(reasons),
        "agents": agents,
        "main": root["metrics"],
        "subagents": child_totals,
        "combined": combined,
    }


def main(argv=None):
    sources = "; ".join(f"{adapter} {', '.join(versions)}" for adapter, versions in VERSIONS.items())
    parser = Parser(
        description=__doc__, allow_abbrev=False,
        epilog=(
            "Read 1 to 4 sessions with up to 8 agents and one export each. "
            "Each export is limited to 100,000 records and 100 MiB. "
            f"Supported adapter/source versions: {sources}. Only verified complete sources cover whole sessions. "
            "Unknown fields are null. Exit 3 emits an incomplete report; "
            "exit 2 means invalid input and exit 4 means a source error. "
            "Exit 0 for a measurement is reserved for complete data."
        ),
    )
    parser.add_argument("--manifest", required=True, help="Absolute path to the version-1 JSON manifest.")
    try:
        args = parser.parse_args(argv)
        sessions = parse_manifest(args.manifest, read_worktrees())
        reports = [session_report(session) for session in sessions]
        report = {
            "version": 1,
            "complete": all(row["complete"] for row in reports),
            "sessions": reports,
            "notice": "Model steps and user requests are separate measurements.",
        }
        payload = json.dumps(report) + "\n"
    except InvalidInput:
        print("session-usage: invalid input", file=sys.stderr)
        return 2
    except (SourceError, OSError, ValueError, RecursionError, MemoryError):
        print("session-usage: source error", file=sys.stderr)
        return 4
    try:
        sys.stdout.write(payload)
        sys.stdout.flush()
    except OSError:
        # Prevent a second failed flush at interpreter exit from replacing exit 4.
        try:
            with open(os.devnull, "wb") as discard:
                os.dup2(discard.fileno(), sys.stdout.fileno())
        except OSError:
            pass
        print("session-usage: source error", file=sys.stderr)
        return 4
    if report["complete"]:
        return 0
    print("session-usage: incomplete data", file=sys.stderr)
    return 3


if __name__ == "__main__":
    sys.exit(main())
