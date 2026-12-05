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
VERSIONS = {
    "claude-local": ("2.1.331", "2.1.337"),
    "claude-cloud": ("braintrust-observed-v1", "braintrust-observed-v2"),
    "codex-local": ("0.171.0-alpha.13",),
    "antigravity-local": ("1.5.24", "1.5.25"),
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
    if observed_v2 and object_of(data, {"producer_version", "data"})["producer_version"] != "2.1.337":
        raise SourceError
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
    reasons = {"source_incomplete", "missing_user_requests"} | window.uncertain.get(agent, set())
    if agent not in window.native_agents or (agent != session.root and parent is None):
        reasons.add("missing_agent")
    models = sorted({row.model for row in observations if row.model is not None})
    steps = verified_sum(row.steps for row in observations) if observations else None
    tokens = tuple(
        verified_sum(row.tokens[index] for row in observations) if observations else None
        for index in range(len(TOKEN_FIELDS))
    )
    if "overlapping_history" in reasons:
        steps = None
        tokens = token_values(None)
    if steps is None or "missing_model_steps" in reasons:
        steps = None
        reasons.add("missing_model_steps")
    if None in tokens[:2]:
        reasons.add("missing_tokens")
    metrics = dict(zip(METRIC_FIELDS, (steps, None, *tokens)))
    return {
        "agent_id": agent,
        "parent_agent_id": parent,
        "models": models,
        "complete": False,
        "reasons": sorted(reasons),
        "metrics": metrics,
    }


def totals(agents):
    return {key: verified_sum(agent["metrics"][key] for agent in agents) for key in METRIC_FIELDS}


def session_report(session):
    window = ADAPTERS[session.adapter](session, load_export(session))
    check_cycles({agent: (parent,) for agent, parent in window.parents.items()})
    if session.root in window.parents:
        raise SourceError
    agents = [agent_report(agent, session, window) for agent in sorted(session.agent_ids)]
    root = next(agent for agent in agents if agent["agent_id"] == session.root)
    descendants = [agent for agent in agents if agent is not root]

    def reaches_root(agent):
        return session.root in ancestors(agent["agent_id"], window.parents)

    if descendants and all(reaches_root(agent) for agent in descendants):
        child_totals = totals(descendants)
        combined = totals(agents)
    else:
        child_totals = dict.fromkeys(METRIC_FIELDS)
        combined = dict.fromkeys(METRIC_FIELDS)
    reasons = window.reasons | {reason for agent in agents for reason in agent["reasons"]}
    return {
        "session_id": session.id,
        "role": session.role,
        "adapter": session.adapter,
        "source_version": session.version,
        "coverage": "observed_window",
        "complete": False,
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
            f"Supported adapter/source versions: {sources}. Reports cover observed windows. "
            "Unknown fields are null. Exit 3 emits an incomplete report; "
            "exit 2 means invalid input and exit 4 means a source error. "
            "Exit 0 for a measurement is reserved for complete data."
        ),
    )
    parser.add_argument("--manifest", required=True, help="Absolute path to the version-1 JSON manifest.")
    try:
        args = parser.parse_args(argv)
        sessions = parse_manifest(args.manifest, read_worktrees())
        report = {
            "version": 1,
            "complete": False,
            "sessions": [session_report(session) for session in sessions],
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
    print("session-usage: incomplete data", file=sys.stderr)
    return 3


if __name__ == "__main__":
    sys.exit(main())
