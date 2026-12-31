#!/usr/bin/env python3
"""Verify authorization, rehearsal, and remaining run budget before Azure access.

A pre-environment `authorize` job in each `parchwell-scenarios` workflow runs
this script before any job acquires Azure OIDC credentials or environment
secrets. Every unreadable, missing, malformed, ambiguous, or out-of-budget
input fails closed with exit 1 and writes nothing to `--github-output`.

This script writes nothing to GitHub and uses only the Python standard library,
loading repository identity and account settings from `scripts/repository.json`
through `scripts/repository-settings.py` and rehearsal-gated scenarios and smoke keys from
`charts/parchwell/scenario-registry.json`.
"""

import argparse
from dataclasses import dataclass
from datetime import datetime
from functools import cache
import http.client
import importlib.util
import json
from pathlib import Path
import re
import runpy
import sys
import time
from typing import NamedTuple
import urllib.error
import urllib.parse
import urllib.request


SETTINGS = runpy.run_path(str(Path(__file__).resolve().with_name("repository-settings.py")))["load"]()
REPOSITORY = SETTINGS["repository"]
OWNER_LOGIN = SETTINGS["owner_login"]
AGENT_LOGIN = SETTINGS["agent_login"]
ALLOWED_AUTHORS = frozenset((OWNER_LOGIN, AGENT_LOGIN))

BATCH_SCENARIOS = frozenset((
    "probe-batch",
    "probe-batch-2",
    "probe-batch-3",
    "idle-observation",
    "ledger-batch",
))
REGISTRY_RELATIVE_PATH = "charts/parchwell/scenario-registry.json"
REGISTRY_FILE = Path(__file__).resolve().parents[1] / REGISTRY_RELATIVE_PATH


def read_registry(registry_path=REGISTRY_FILE):
    """Return rehearsal-gated scenarios and registered smoke keys, or raise ValueError."""
    try:
        text = Path(registry_path).read_bytes().decode("utf-8")
    except FileNotFoundError:
        raise ValueError("file is missing") from None
    except (OSError, UnicodeDecodeError):
        raise ValueError("file cannot be read") from None
    try:
        data = json.loads(text)
    except (ValueError, RecursionError):
        raise ValueError("file is not valid JSON") from None
    if not isinstance(data, dict):
        raise ValueError("expected a JSON object")
    schema_version = data.get("schema_version")
    if type(schema_version) is not int or schema_version != 1:
        raise ValueError("expected schema_version 1")
    scenarios = data.get("scenarios")
    if not isinstance(scenarios, dict) or not scenarios:
        raise ValueError("expected a non-empty scenarios object")
    gated = []
    for name, entry in scenarios.items():
        if not isinstance(name, str) or not name:
            raise ValueError("scenario name must be a non-empty string")
        if not isinstance(entry, dict):
            raise ValueError(f"scenario {name} must be an object")
        if "rehearsal" not in entry or not isinstance(entry["rehearsal"], bool):
            raise ValueError(f"scenario {name} must define boolean rehearsal")
        if entry["rehearsal"]:
            gated.append(name)
    smokes = data.get("smokes")
    return tuple(gated), frozenset(smokes) if isinstance(smokes, dict) else frozenset()


def load_registry(registry_path=REGISTRY_FILE):
    """Return registry keys, or print one error line and exit 2."""
    try:
        return read_registry(registry_path)
    except ValueError as reason:
        label = REGISTRY_RELATIVE_PATH if Path(registry_path) == REGISTRY_FILE else str(registry_path)
        print(f"dispatch-budget-gate: error: {label}: {reason}", file=sys.stderr)
        sys.exit(2)


def load_rehearsal_gated(registry_path=REGISTRY_FILE):
    return load_registry(registry_path)[0]


REHEARSAL_GATED, SMOKE_TARGETS = load_registry()
SMOKE_WORKFLOW = "scenario-smoke.yml"
SMOKE_KEY_RE = re.compile(r"[a-z0-9][a-z0-9-]*")
SMOKE_TITLE_RE = re.compile(rf"Scenario smoke \(({SMOKE_KEY_RE.pattern})\) issue #[1-9][0-9]*")
REHEARSAL_WORKFLOW_PATH = ".github/workflows/scenario-rehearsal.yml"
AUTHORIZE_JOB_NAME = "Authorize dispatch"
CONFIRMATION_MARKER = "Confirmation: thumbs-up required"
TRUSTED_ASSOCIATIONS = frozenset(("OWNER", "MEMBER", "COLLABORATOR"))

EXCLUDED_PLAN_HEADINGS = (
    "## Decision",
    "## Approval",
    "## Plan check",
    "## Control action",
)
EXTRA_HEADINGS = ("## Decision", "## Approval")
STANDARD_PREFIX = "Dispatch budget:"
EXTRA_PREFIX = "Dispatch extra budget:"
READY_LABEL = "ready-for-agent"

PAGE_SIZE = 100
MAX_ISSUE_PAGES = 20
MAX_RUN_PAGES = 10
MAX_JOB_CHECKS = 50
MAX_REHEARSAL_PAGES = 5
MAX_PARENTS = 20
MAX_RESPONSE_BYTES = 4 * 1024 * 1024
REQUEST_TIMEOUT_SECONDS = 30
TOTAL_DEADLINE_SECONDS = 120
API_BASE = f"https://api.github.com/repos/{REPOSITORY}"

WORKFLOW_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*\.yml$", re.ASCII)
SCENARIO_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]*$", re.ASCII)
POSITIVE_INT_RE = re.compile(r"^[1-9][0-9]*$", re.ASCII)
SHA_RE = re.compile(r"^[0-9a-f]{40}$", re.ASCII)
TIME_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$", re.ASCII)
FENCE_OPEN_RE = re.compile(r"^(`{3,}|~{3,})(.*)$")
PARENT_LINE_RE = re.compile(r"^Parent items:\s*(.+)$")
PARENT_ID_RE = re.compile(r"^#([1-9][0-9]*)$", re.ASCII)
SCENARIO_TITLE_RE = re.compile(r"^Scenario ([A-Za-z0-9-]+) \((smoke|batch)\) issue #([1-9][0-9]*)$", re.ASCII)
SAFE_LABEL_RE = re.compile(r"[^A-Za-z0-9._-]")
VALID_RUN_KINDS = frozenset(("smoke", "batch"))


class GateError(Exception):
    """Fail-closed gate error carrying a fixed failure code and safe numeric extras."""

    def __init__(self, code, *, allowed=None, used=None):
        super().__init__(code)
        self.code = code
        self.allowed = allowed
        self.used = used


@dataclass(frozen=True)
class Target:
    workflow: str
    scenario: str | None = None
    run_kind: str | None = None
    smoke: str | None = None

    def key_text(self):
        parts = [self.workflow]
        if self.scenario is not None:
            parts.append(self.scenario)
        if self.run_kind is not None:
            parts.append(self.run_kind)
        if self.smoke is not None:
            parts.append(self.smoke)
        return ":".join(parts)


@dataclass(frozen=True)
class RuntimeEnv:
    repository: str
    ref: str
    event_name: str
    sha: str
    run_id: int
    run_attempt: int
    workflow_ref: str
    token: str
    run_number: int | None = None


@cache
def combined():
    # Load the checkout's verifier even under python -I, without extending sys.path.
    path = Path(__file__).resolve().parents[1] / "infra/scripts/phase/combined.py"
    spec = importlib.util.spec_from_file_location("parchwell_combined", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def pinned_registry():
    try:
        return combined().registry()
    except ValueError:
        raise GateError("invalid_registry") from None


def is_exact_int(value):
    return type(value) is int


def is_utc_timestamp(value):
    if not isinstance(value, str) or not TIME_RE.fullmatch(value):
        return False
    try:
        datetime.fromisoformat(value[:-1])
    except ValueError:
        return False
    return True


def sanitize_label(value):
    if not isinstance(value, str) or not value:
        return "invalid"
    cleaned = SAFE_LABEL_RE.sub("?", value)
    return cleaned[:128]


def is_allowed_login(value):
    return isinstance(value, str) and value.isascii() and value.lower() in ALLOWED_AUTHORS


def is_owner_login(value):
    return isinstance(value, str) and value.isascii() and value.lower() == OWNER_LOGIN


def is_trusted_comment(comment):
    if not isinstance(comment, dict):
        raise GateError("invalid_api_response")
    association = comment.get("author_association")
    if not isinstance(association, str):
        raise GateError("invalid_api_response")
    if association not in TRUSTED_ASSOCIATIONS:
        return False
    user = comment.get("user")
    login = user.get("login") if isinstance(user, dict) else None
    return is_allowed_login(login)


def first_heading(body):
    return next((line.lstrip(" ") for line in body.splitlines() if line.strip()), "")


def non_fenced_lines(text):
    """Yield lines outside Markdown backtick or tilde fenced code blocks."""
    fence_char = None
    fence_len = 0
    for raw_line in text.splitlines():
        stripped = raw_line.strip(" \t\r")
        if fence_char is not None:
            if stripped.startswith(fence_char * fence_len) and stripped.strip(fence_char) == "":
                fence_char = None
                fence_len = 0
            continue
        match = FENCE_OPEN_RE.match(stripped)
        if match:
            marker, rest = match.group(1), match.group(2)
            # In CommonMark, backtick fence info strings cannot contain backticks.
            if marker[0] == "~" or "`" not in rest:
                fence_char = marker[0]
                fence_len = len(marker)
                continue
        yield stripped


def validate_cli(workflow, issue_number_str, scenario, run_kind, smoke=None, *, stage=None):
    if not WORKFLOW_RE.fullmatch(workflow):
        raise GateError("invalid_target")
    if not POSITIVE_INT_RE.fullmatch(issue_number_str):
        raise GateError("invalid_issue_number")
    issue_number = int(issue_number_str)
    if workflow == SMOKE_WORKFLOW:
        if (scenario is not None or run_kind is not None or smoke is None
                or not SMOKE_KEY_RE.fullmatch(smoke)):
            raise GateError("invalid_target")
        # Staged routing checks membership after validating the full registry.
        if stage is None and smoke not in SMOKE_TARGETS:
            raise GateError("invalid_target")
        return Target(workflow=workflow, smoke=smoke), issue_number
    if smoke is not None:
        raise GateError("invalid_target")
    if workflow == "scenario.yml":
        if scenario is None or not SCENARIO_RE.fullmatch(scenario):
            raise GateError("invalid_target")
        if scenario in BATCH_SCENARIOS:
            if run_kind not in VALID_RUN_KINDS:
                raise GateError("invalid_target")
            target = Target(workflow=workflow, scenario=scenario, run_kind=run_kind)
        else:
            if run_kind is not None and run_kind not in VALID_RUN_KINDS:
                raise GateError("invalid_target")
            target = Target(workflow=workflow, scenario=scenario, run_kind=None)
    else:
        if scenario is not None or run_kind is not None:
            raise GateError("invalid_target")
        target = Target(workflow=workflow)
    return target, issue_number


def validate_runtime_env(env, workflow, offline, stage=None):
    repository = env.get("GITHUB_REPOSITORY", "")
    if repository != REPOSITORY:
        raise GateError("invalid_environment")
    ref = env.get("GITHUB_REF", "")
    if ref != "refs/heads/main":
        raise GateError("non_main_ref")
    event_name = env.get("GITHUB_EVENT_NAME", "")
    if event_name != "workflow_dispatch":
        raise GateError("invalid_event")
    sha = env.get("GITHUB_SHA", "")
    if not SHA_RE.fullmatch(sha):
        raise GateError("invalid_environment")
    run_id_str = env.get("GITHUB_RUN_ID", "")
    if not POSITIVE_INT_RE.fullmatch(run_id_str):
        raise GateError("invalid_environment")
    run_attempt_str = env.get("GITHUB_RUN_ATTEMPT", "")
    if not POSITIVE_INT_RE.fullmatch(run_attempt_str):
        raise GateError("invalid_environment")
    run_number = env.get("GITHUB_RUN_NUMBER", "")
    if stage and not POSITIVE_INT_RE.fullmatch(run_number):
        raise GateError("invalid_environment")
    expected_workflow_ref = f"{REPOSITORY}/.github/workflows/{workflow}@refs/heads/main"
    workflow_ref = env.get("GITHUB_WORKFLOW_REF", "")
    if workflow_ref != expected_workflow_ref:
        raise GateError("workflow_ref_mismatch")
    token = env.get("GITHUB_TOKEN", "")
    if offline is None and not token:
        raise GateError("invalid_environment")
    return RuntimeEnv(
        repository=repository,
        ref=ref,
        event_name=event_name,
        sha=sha,
        run_id=int(run_id_str),
        run_attempt=int(run_attempt_str),
        workflow_ref=workflow_ref,
        token=token,
        run_number=int(run_number) if stage else None,
    )


def parse_budget_value(raw_value, *, allow_none):
    """Parse the value after `Dispatch budget:` or `Dispatch extra budget:`."""
    if not raw_value.startswith(" "):
        raise GateError("malformed_budget_line")
    payload = raw_value[1:]
    if payload == "none":
        if allow_none:
            return "none", None
        raise GateError("malformed_budget_line")
    tokens = payload.split(" ")
    if any(not token for token in tokens):
        raise GateError("malformed_budget_line")
    if len(tokens) < 2 or not tokens[0].startswith("workflow="):
        raise GateError("malformed_budget_line")
    workflow = tokens[0][len("workflow="):]
    if not WORKFLOW_RE.fullmatch(workflow):
        raise GateError("malformed_budget_line")
    idx = 1
    scenario = None
    run_kind = None
    smoke = None
    # Legacy workflow-only entries remain distinct from every dispatchable key.
    if workflow == SMOKE_WORKFLOW and tokens[idx].startswith("target="):
        smoke = tokens[idx][len("target="):]
        if not SMOKE_KEY_RE.fullmatch(smoke):
            raise GateError("malformed_budget_line")
        idx += 1
    elif workflow == "scenario.yml":
        if idx >= len(tokens) or not tokens[idx].startswith("scenario="):
            raise GateError("malformed_budget_line")
        scenario = tokens[idx][len("scenario="):]
        if not SCENARIO_RE.fullmatch(scenario):
            raise GateError("malformed_budget_line")
        idx += 1
        if scenario in BATCH_SCENARIOS:
            if idx >= len(tokens) or not tokens[idx].startswith("run_kind="):
                raise GateError("malformed_budget_line")
            run_kind = tokens[idx][len("run_kind="):]
            if run_kind not in VALID_RUN_KINDS:
                raise GateError("malformed_budget_line")
            idx += 1
    if idx != len(tokens) - 1 or not tokens[idx].startswith("runs="):
        raise GateError("malformed_budget_line")
    runs_str = tokens[idx][len("runs="):]
    if not POSITIVE_INT_RE.fullmatch(runs_str):
        raise GateError("malformed_budget_line")
    return Target(workflow=workflow, scenario=scenario, run_kind=run_kind, smoke=smoke), int(runs_str)


def parse_budget_lines(body, prefix, *, allow_none, smoke_keys=None):
    """Return `(saw_any, has_none, entries)` for a comment body."""
    line_count = 0
    has_none = False
    entries = []
    for line in non_fenced_lines(body):
        if not line.startswith(prefix):
            continue
        line_count += 1
        parsed_target, runs = parse_budget_value(line[len(prefix):], allow_none=allow_none)
        if parsed_target == "none":
            has_none = True
        else:
            # Staged grants must refer to the pinned registry. The live parser
            # still accepts retired keys alongside unrelated active budgets.
            if smoke_keys is not None and parsed_target.smoke is not None and parsed_target.smoke not in smoke_keys:
                raise GateError("malformed_budget_line")
            entries.append((parsed_target, runs))
    if has_none and line_count > 1:
        raise GateError("malformed_budget_line")
    return line_count > 0, has_none, entries


def collapse_entries(entries):
    """Convert `(Target, runs)` pairs into a dict, failing on duplicate targets."""
    result = {}
    for target, runs in entries:
        if target in result:
            raise GateError("duplicate_budget_entry")
        result[target] = runs
    return result


def has_parent_items_line(body):
    """True when body carries any non-fenced `Parent items:` line."""
    if not isinstance(body, str):
        return False
    return any(PARENT_LINE_RE.match(line) for line in non_fenced_lines(body))


def parse_parent_items(body, issue_number):
    """Return parent issue numbers declared in non-fenced `Parent items:` lines."""
    if not isinstance(body, str):
        body = ""
    matches = []
    for line in non_fenced_lines(body):
        match = PARENT_LINE_RE.match(line)
        if match:
            matches.append(match.group(1))
    if not matches:
        return []
    if len(matches) > 1:
        raise GateError("invalid_parent_items")
    tokens = [tok for tok in re.split(r"[,\s]+", matches[0].strip()) if tok]
    if not tokens or len(tokens) > MAX_PARENTS:
        raise GateError("invalid_parent_items")
    parents = []
    seen = set()
    for token in tokens:
        match = PARENT_ID_RE.fullmatch(token)
        if not match:
            raise GateError("invalid_parent_items")
        parent_id = int(match.group(1))
        if parent_id == issue_number or parent_id in seen:
            raise GateError("invalid_parent_items")
        seen.add(parent_id)
        parents.append(parent_id)
    return parents


def parse_issue_object(data, expected_number, *, is_parent=False):
    if not isinstance(data, dict):
        raise GateError("invalid_api_response")
    if not is_exact_int(data.get("number")) or data["number"] != expected_number:
        raise GateError("invalid_api_response")
    if "pull_request" in data:
        raise GateError("parent_not_open" if is_parent else "issue_not_open")
    state = data.get("state")
    if not isinstance(state, str):
        raise GateError("invalid_api_response")
    if state != "open":
        raise GateError("parent_not_open" if is_parent else "issue_not_open")
    labels = data.get("labels")
    if not isinstance(labels, list):
        raise GateError("invalid_api_response")
    body = data.get("body")
    if body is not None and not isinstance(body, str):
        raise GateError("invalid_api_response")
    return data


def validate_comment_metadata(comment):
    if not isinstance(comment, dict):
        raise GateError("invalid_api_response")
    comment_id = comment.get("id")
    created_at = comment.get("created_at")
    updated_at = comment.get("updated_at")
    body = comment.get("body")
    if not is_exact_int(comment_id) or comment_id <= 0:
        raise GateError("invalid_api_response")
    if not is_utc_timestamp(created_at) or not is_utc_timestamp(updated_at):
        raise GateError("invalid_api_response")
    if body is not None and not isinstance(body, str):
        raise GateError("invalid_api_response")
    return comment_id, created_at, updated_at, body or ""


class NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Fail closed on HTTP redirects so Authorization tokens never follow redirects."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise GateError("api_unavailable")


class GitHubClient:
    """Bounded read-only GitHub REST client with optional `--offline` directory backing."""

    def __init__(self, token, offline_dir=None):
        self.token = token
        self.offline_dir = offline_dir
        self.started_at = time.monotonic()
        self.job_checks = 0
        self.opener = urllib.request.build_opener(NoRedirectHandler())

    def _check_deadline(self):
        remaining = TOTAL_DEADLINE_SECONDS - (time.monotonic() - self.started_at)
        if remaining <= 0:
            raise GateError("api_unavailable")
        return min(REQUEST_TIMEOUT_SECONDS, remaining)

    def _decode_json_bytes(self, raw):
        if len(raw) > MAX_RESPONSE_BYTES:
            raise GateError("api_unavailable")
        try:
            return combined().loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, ValueError, RecursionError):
            raise GateError("invalid_api_response") from None

    def _offline_path(self, route_path, page=None):
        base = self.offline_dir / route_path
        if page is None:
            return base.with_suffix(".json")
        paged = base / f"page-{page}.json"
        if paged.is_file():
            return paged
        if page == 1:
            return base.with_suffix(".json")
        raise GateError("api_unavailable")

    def get_json(self, route_path, *, query=None, page=None):
        if self.offline_dir is not None:
            path = self._offline_path(route_path, page=page)
            try:
                with path.open("rb") as stream:
                    raw = stream.read(MAX_RESPONSE_BYTES + 1)
            except OSError:
                raise GateError("api_unavailable") from None
            return self._decode_json_bytes(raw)

        timeout = self._check_deadline()
        url = f"{API_BASE}/{route_path}"
        if query:
            url = f"{url}?{urllib.parse.urlencode(query)}"
        request = urllib.request.Request(
            url,
            headers={
                "Authorization": f"Bearer {self.token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "parchwell-dispatch-budget-gate",
            },
        )
        try:
            with self.opener.open(request, timeout=timeout) as response:
                if getattr(response, "status", 200) != 200:
                    raise GateError("api_unavailable")
                raw = response.read(MAX_RESPONSE_BYTES + 1)
        except GateError:
            raise
        except urllib.error.HTTPError as error:
            error.close()
            raise GateError("api_unavailable") from None
        except (urllib.error.URLError, TimeoutError, OSError, http.client.HTTPException):
            raise GateError("api_unavailable") from None
        self._check_deadline()
        return self._decode_json_bytes(raw)

    def get_paginated(self, route_path, *, max_pages, items_key=None, extra_query=None, strict=False):
        items = []
        expected = None
        for page in range(1, max_pages + 1):
            query = dict(extra_query or {})
            query["per_page"] = PAGE_SIZE
            query["page"] = page
            data = self.get_json(route_path, query=query, page=page)
            if items_key is None:
                if not isinstance(data, list):
                    raise GateError("invalid_api_response")
                page_items = data
            else:
                if not isinstance(data, dict):
                    raise GateError("invalid_api_response")
                page_items = data.get(items_key)
                if not isinstance(page_items, list):
                    raise GateError("invalid_api_response")
                total_count = data.get("total_count")
                if total_count is not None and (not is_exact_int(total_count) or total_count < 0):
                    raise GateError("invalid_api_response")
                if strict:
                    if total_count is None:
                        raise GateError("invalid_api_response")
                    if expected is not None and total_count != expected:
                        raise GateError("history_unknown")
                    expected = total_count
            items.extend(page_items)
            if strict and (len(page_items) > PAGE_SIZE or len(items) > expected
                           or (len(page_items) < PAGE_SIZE and len(items) != expected)):
                raise GateError("history_unknown")
            if len(page_items) < PAGE_SIZE:
                return items
            if page == max_pages:
                raise GateError("pagination_limit_exceeded")
        raise GateError("pagination_limit_exceeded")

    def get_issue(self, issue_number, *, is_parent=False):
        data = self.get_json(f"issues/{issue_number}")
        return parse_issue_object(data, issue_number, is_parent=is_parent)

    def get_issue_events(self, issue_number):
        return self.get_paginated(f"issues/{issue_number}/events", max_pages=MAX_ISSUE_PAGES)

    def get_issue_comments(self, issue_number):
        return self.get_paginated(f"issues/{issue_number}/comments", max_pages=MAX_ISSUE_PAGES)

    def get_comment_reactions(self, comment_id):
        return self.get_paginated(f"issues/comments/{comment_id}/reactions", max_pages=MAX_ISSUE_PAGES)

    def get_workflow_runs(self, workflow, *, max_pages, extra_query=None):
        query = dict(extra_query or {})
        return self.get_paginated(
            f"actions/workflows/{workflow}/runs",
            max_pages=max_pages,
            items_key="workflow_runs",
            extra_query=query,
        )

    def get_attempt_jobs(self, run_id, attempt):
        self.job_checks += 1
        if self.job_checks > MAX_JOB_CHECKS:
            raise GateError("run_inspection_cap_exceeded")
        return self.get_paginated(
            f"actions/runs/{run_id}/attempts/{attempt}/jobs",
            max_pages=MAX_RUN_PAGES,
            items_key="jobs",
        )


def active_approval_time(issue_data, events):
    """Return `T_approved` for active owner `ready-for-agent` approval, or None."""
    current_labels = set()
    for label in issue_data["labels"]:
        if not isinstance(label, dict) or not isinstance(label.get("name"), str):
            raise GateError("invalid_api_response")
        current_labels.add(label["name"])

    sortable = []
    for event in events:
        if not isinstance(event, dict):
            raise GateError("invalid_api_response")
        kind = event.get("event")
        if kind not in ("labeled", "unlabeled"):
            continue
        label = event.get("label")
        if not isinstance(label, dict) or not isinstance(label.get("name"), str):
            raise GateError("invalid_api_response")
        if label["name"] != READY_LABEL:
            continue
        created_at = event.get("created_at")
        event_id = event.get("id")
        if not is_utc_timestamp(created_at) or not is_exact_int(event_id) or event_id <= 0:
            raise GateError("invalid_api_response")
        actor = event.get("actor")
        login = actor.get("login") if isinstance(actor, dict) else None
        sortable.append((created_at, event_id, kind, login))

    sortable.sort(key=lambda item: (item[0], item[1]))
    approved_at = None
    for created_at, _event_id, kind, login in sortable:
        if kind == "labeled":
            if is_owner_login(login):
                approved_at = created_at
        else:
            approved_at = None

    if approved_at is None or READY_LABEL not in current_labels:
        return None
    return approved_at


class Grant(NamedTuple):
    # Field order is the canonical wire order for grant_sha256.
    issue: int
    comment: int
    updated_at: str
    runs: int
    window_start: str
    effective_at: str


def extract_standard_budget(issue, comments, approved_at, target, smoke_keys):
    if approved_at is None:
        return None

    candidates = []
    for comment in comments:
        if not is_trusted_comment(comment):
            continue
        comment_id, created_at, updated_at, body = validate_comment_metadata(comment)
        heading = first_heading(body)
        if heading.startswith(EXCLUDED_PLAN_HEADINGS):
            continue
        saw_any, has_none, entries = parse_budget_lines(body, STANDARD_PREFIX, allow_none=True, smoke_keys=smoke_keys)
        if saw_any:
            candidates.append((created_at, comment_id, updated_at, has_none, entries))

    if not candidates:
        return None

    candidates.sort(key=lambda item: (item[0], item[1]))
    _created_at, comment_id, updated_at, has_none, entries = candidates[-1]
    if updated_at > approved_at:
        raise GateError("item_plan_edited_after_approval")
    if has_none:
        return None
    mapping = collapse_entries(entries)
    if target not in mapping:
        return None
    return Grant(issue, comment_id, updated_at, mapping[target], approved_at, approved_at)


def first_confirmation(client, comment_id, updated_at, body):
    if not any(line.strip(" \t\r") == CONFIRMATION_MARKER for line in body.splitlines()):
        return None
    earliest = None
    reactions = client.get_comment_reactions(comment_id)
    for reaction in reactions:
        if not isinstance(reaction, dict):
            raise GateError("invalid_api_response")
        if reaction.get("content") != "+1":
            continue
        user = reaction.get("user")
        login = user.get("login") if isinstance(user, dict) else None
        if not is_owner_login(login):
            continue
        created_at = reaction.get("created_at")
        if not is_utc_timestamp(created_at):
            raise GateError("invalid_api_response")
        if created_at >= updated_at and (earliest is None or created_at < earliest):
            earliest = created_at
    return earliest


def extract_extra_budget(client, issue, comments, target, smoke_keys):
    for comment in comments:
        if not is_trusted_comment(comment):
            continue
        comment_id, created_at, updated_at, body = validate_comment_metadata(comment)
        if not first_heading(body).startswith(EXTRA_HEADINGS):
            continue
        saw_any, _has_none, entries = parse_budget_lines(body, EXTRA_PREFIX, allow_none=False, smoke_keys=smoke_keys)
        if not saw_any:
            continue
        mapping = collapse_entries(entries)
        if target not in mapping:
            continue
        confirmed = first_confirmation(client, comment_id, updated_at, body)
        if confirmed:
            yield Grant(issue, comment_id, updated_at, mapping[target], created_at, confirmed)


def resolve_rehearsal(client, target, sha):
    """Verify passing `scenario-rehearsal.yml` run when the target is rehearsal-gated."""
    if target.workflow == "scenario.yml" and target.scenario in REHEARSAL_GATED:
        rehearsal_target = target.scenario
    elif target.workflow in combined().DEDICATED:
        rehearsal_target = pinned_registry()["smokes"][Path(target.workflow).stem]["rehearsal_scenario"]
    else:
        return "not_applicable"

    runs = client.get_workflow_runs(
        "scenario-rehearsal.yml",
        max_pages=MAX_REHEARSAL_PAGES,
        extra_query={"head_sha": sha},
    )
    expected_title = f"Rehearsal {rehearsal_target}"
    for run in runs:
        if not isinstance(run, dict):
            raise GateError("invalid_api_response")
        run_id = run.get("id")
        if not is_exact_int(run_id) or run_id <= 0:
            raise GateError("invalid_api_response")
        if (
            run.get("head_sha") == sha
            and run.get("head_branch") == "main"
            and run.get("path") == REHEARSAL_WORKFLOW_PATH
            and run.get("conclusion") == "success"
            and run.get("display_title") == expected_title
        ):
            return f"pass:{run_id}"
    raise GateError("rehearsal_missing")


def is_gate_rejected_attempt(jobs):
    """True only when `Authorize dispatch` failed/cancelled and every other job skipped."""
    if not jobs:
        return False
    authorize_count = 0
    for job in jobs:
        if not isinstance(job, dict):
            raise GateError("invalid_api_response")
        name = job.get("name")
        status = job.get("status")
        conclusion = job.get("conclusion")
        if not isinstance(name, str) or not isinstance(status, str):
            raise GateError("invalid_api_response")
        if name == AUTHORIZE_JOB_NAME:
            authorize_count += 1
            if status != "completed" or conclusion not in ("failure", "cancelled"):
                return False
        else:
            if status != "completed" or conclusion != "skipped":
                return False
    return authorize_count == 1


def should_count_scenario_run(display_title, target):
    """Skip a `scenario.yml` run only when its title provably targets a different key."""
    if not isinstance(display_title, str):
        return True
    match = SCENARIO_TITLE_RE.fullmatch(display_title)
    if not match:
        return True
    title_scenario, title_run_kind, _issue = match.groups()
    if title_scenario != target.scenario:
        return False
    if target.scenario in BATCH_SCENARIOS and title_run_kind != target.run_kind:
        return False
    return True


def count_consumed_runs(client, target, env, t_window):
    """Count non-gate-rejected `main` attempts at or after `t_window` before this attempt."""
    runs = client.get_workflow_runs(
        target.workflow,
        max_pages=MAX_RUN_PAGES,
        extra_query={"branch": "main"},
    )
    expected_path = f".github/workflows/{target.workflow}"
    used = 0
    for run in runs:
        if not isinstance(run, dict):
            raise GateError("invalid_api_response")
        run_id = run.get("id")
        head_branch = run.get("head_branch")
        path = run.get("path")
        created_at = run.get("created_at")
        run_attempt = run.get("run_attempt")
        if not is_exact_int(run_id) or run_id <= 0:
            raise GateError("invalid_api_response")
        if not isinstance(head_branch, str) or not isinstance(path, str):
            raise GateError("invalid_api_response")
        if not is_utc_timestamp(created_at) or not is_exact_int(run_attempt) or run_attempt < 1:
            raise GateError("invalid_api_response")
        if head_branch != "main" or path != expected_path:
            continue
        if created_at < t_window or run_id >= env.run_id:
            continue
        if target.workflow == "scenario.yml" and not should_count_scenario_run(run.get("display_title"), target):
            continue
        if target.workflow == SMOKE_WORKFLOW:
            title = run.get("display_title")
            match = SMOKE_TITLE_RE.fullmatch(title) if isinstance(title, str) else None
            if match and match.group(1) != target.smoke:
                continue
        for attempt in range(1, run_attempt + 1):
            jobs = client.get_attempt_jobs(run_id, attempt)
            if not is_gate_rejected_attempt(jobs):
                used += 1

    for attempt in range(1, env.run_attempt):
        jobs = client.get_attempt_jobs(env.run_id, attempt)
        if not is_gate_rejected_attempt(jobs):
            used += 1
    return used


def read_grants(client, target, issue_number, *, smoke_keys=None):
    issue_data = client.get_issue(issue_number, is_parent=False)
    parent_ids = parse_parent_items(issue_data.get("body"), issue_number)
    issue_comments = client.get_issue_comments(issue_number)

    if parent_ids:
        matched_parents = []
        for parent_id in parent_ids:
            parent_data = client.get_issue(parent_id, is_parent=True)
            if has_parent_items_line(parent_data.get("body")):
                raise GateError("nested_parent_not_supported")
            parent_events = client.get_issue_events(parent_id)
            parent_approved_at = active_approval_time(parent_data, parent_events)
            if parent_approved_at is None:
                raise GateError("parent_not_authorized")
            parent_comments = client.get_issue_comments(parent_id)
            grant = extract_standard_budget(parent_id, parent_comments, parent_approved_at, target, smoke_keys)
            if grant:
                matched_parents.append(grant)
        if len(matched_parents) > 1:
            raise GateError("ambiguous_parent_budget")
        standard = next(iter(matched_parents), None)
    else:
        events = client.get_issue_events(issue_number)
        approved_at = active_approval_time(issue_data, events)
        standard = extract_standard_budget(issue_number, issue_comments, approved_at, target, smoke_keys)

    extras = list(extract_extra_budget(client, issue_number, issue_comments, target, smoke_keys))
    grants = ([standard] if standard else []) + extras
    if not grants:
        raise GateError("no_approved_budget")
    if len({g.comment for g in grants}) != len(grants):
        raise GateError("invalid_api_response")
    return sorted(grants), {
        "standard": standard.runs if standard else 0,
        "extra": sum(g.runs for g in extras),
        "total": sum(g.runs for g in grants),
        "window": min(g.window_start for g in grants),
    }


def evaluate_gate(client, target, issue_number, env):
    _, result = read_grants(client, target, issue_number)
    t_window = result["window"]
    total_budget = result["total"]
    rehearsal = resolve_rehearsal(client, target, env.sha)
    used = count_consumed_runs(client, target, env, t_window)
    if used + 1 > total_budget:
        raise GateError("budget_exhausted", allowed=total_budget, used=used)

    return dict(result, used=used, rehearsal=rehearsal)


DEDICATED_TITLES = {
    "c14-fencing-smoke.yml": "C14 fencing smoke",
    "k02-cpu-smoke.yml": "K02 CPU smoke",
    "k03-memory-smoke.yml": "K03 memory smoke",
    "k03-producer-smoke.yml": "K03 producer smoke",
    "k03-heap-cluster-trial.yml": "K03 heap-limit cluster trial",
}
QUALIFY_JOB_NAME = "Qualify dispatch"
RUN_IDENTITY = ("id", "run_number", "run_attempt", "path", "head_branch", "head_sha",
                "event", "status", "created_at", "display_title")


def check_record(record, numbers, strings, times=()):
    if (not isinstance(record, dict)
            or any(not is_exact_int(record.get(k)) or record[k] <= 0 for k in numbers)
            or any(not isinstance(record.get(k), str) for k in strings)
            or any(not is_utc_timestamp(record.get(k)) for k in times)):
        raise GateError("invalid_api_response")


def check_run(run, expected):
    check_record(run, ("id", "run_number", "run_attempt"),
                 ("path", "head_branch", "head_sha", "event", "status", "display_title"),
                 ("created_at",))
    if not SHA_RE.fullmatch(run["head_sha"]) or not run["head_branch"]:
        raise GateError("invalid_api_response")
    if any(run[k] != value for k, value in expected.items()):
        raise GateError("history_unknown")


def current_run(client, target, env, route):
    inputs = route["inputs"]
    if target.workflow == "scenario.yml":
        title = f"Scenario {inputs['scenario']} ({inputs['run_kind']})"
    elif target.workflow == SMOKE_WORKFLOW:
        title = f"Scenario smoke ({inputs['target']})"
    else:
        title = DEDICATED_TITLES[target.workflow]
    run = client.get_json(f"actions/runs/{env.run_id}")
    check_run(run, {
        "id": env.run_id, "run_attempt": env.run_attempt, "run_number": env.run_number,
        "path": f".github/workflows/{target.workflow}", "event": "workflow_dispatch",
        "head_branch": "main", "head_sha": env.sha, "status": "in_progress",
        "display_title": f"V2 {title} issue #{route['issue']}",
    })
    return run


def check_attempt(client, run, attempt):
    # An attempt's creation time cannot substitute for the original dispatch time.
    expected = {k: run[k] for k in RUN_IDENTITY if k != "created_at"}
    expected["run_attempt"] = attempt
    check_run(client.get_json(f"actions/runs/{run['id']}/attempts/{attempt}"), expected)


def relevant_title(title, target, registry):
    text = title.removeprefix("V2 ")
    if target.workflow == "scenario.yml":
        match = SCENARIO_TITLE_RE.fullmatch(text)
        if text != title and match:
            key, kind, _ = match.groups()
            if key in registry["batches"]:
                if kind not in registry["batches"][key]["allowed_run_kinds"]:
                    return True
            elif registry["scenarios"].get(key, {}).get("dispatch_mode") != "standard":
                return True
        return should_count_scenario_run(text, target)
    if target.workflow == SMOKE_WORKFLOW:
        match = SMOKE_TITLE_RE.fullmatch(text)
        return not match or match[1] not in registry["smokes"] or match[1] == target.smoke
    return True


def history_window(client, current, workflow, t_window):
    # Numbering spans branches. Establish continuity before filtering to main.
    runs = client.get_paginated(f"actions/workflows/{workflow}/runs", max_pages=MAX_RUN_PAGES,
                                items_key="workflow_runs", strict=True)
    ids = set()
    numbers = set()
    for run in runs:
        check_run(run, {"path": current["path"], "event": current["event"]})
        if run["id"] in ids or run["run_number"] in numbers:
            raise GateError("history_unknown")
        ids.add(run["id"])
        numbers.add(run["run_number"])
        if run["id"] == current["id"]:
            check_run(run, {k: current[k] for k in RUN_IDENTITY})
    if current["id"] not in ids:
        raise GateError("history_unknown")

    runs.sort(key=lambda r: r["run_number"])
    for lower, upper in zip(runs, runs[1:]):
        if lower["created_at"] > upper["created_at"]:
            raise GateError("history_unknown")
        if upper["created_at"] >= t_window and upper["run_number"] != lower["run_number"] + 1:
            raise GateError("history_unknown")
    if runs[0]["run_number"] != 1 and runs[0]["created_at"] >= t_window:
        raise GateError("history_unknown")

    historical = []
    for run in runs:
        if run["head_branch"] != "main" or run["created_at"] < t_window or run["id"] == current["id"]:
            continue
        if run["status"] == "completed":
            historical.append(run)
        elif (run["run_number"] > current["run_number"] and run["status"] == "queued"
              and run["run_attempt"] == 1):
            check_run(client.get_json(f"actions/runs/{run['id']}"), {k: run[k] for k in RUN_IDENTITY})
            check_attempt(client, run, 1)
        else:
            raise GateError("history_unknown")
    return historical


def attempt_debit(jobs, workflow, run, attempt, seen):
    v2 = run["display_title"].startswith("V2 ")
    results = {}
    for job in jobs:
        check_record(job, ("id", "run_id", "run_attempt"), ("name", "status", "conclusion"),
                     ("started_at", "completed_at") if v2 else ())
        if (job["id"] in seen or job["run_id"] != run["id"] or job["run_attempt"] != attempt
                or job["status"] != "completed"
                or job["conclusion"] not in ("success", "failure", "cancelled", "timed_out", "skipped")):
            raise GateError("history_unknown")
        seen.add(job["id"])
        # GitHub can report an inverted interval for a skipped job.
        if v2 and job["conclusion"] != "skipped" and job["completed_at"] < job["started_at"]:
            raise GateError("history_unknown")
        results[job["name"]] = job["conclusion"]

    if not v2:
        if QUALIFY_JOB_NAME in results:
            raise GateError("history_unknown")
        return int(not is_gate_rejected_attempt(jobs))

    if workflow == "scenario.yml":
        downstream = {"resolve", "probe", "full-C0", "full-C3", "batch", "batch-stop"}
    elif workflow == "scenario-smoke.yml":
        downstream = {"resolve", "smoke", "stop"}
    else:
        downstream = {"smoke", "stop"}
    if len(results) != len(jobs) or results.keys() != downstream | {QUALIFY_JOB_NAME, AUTHORIZE_JOB_NAME}:
        raise GateError("history_unknown")
    admission = results[AUTHORIZE_JOB_NAME]
    if admission != "skipped" and results[QUALIFY_JOB_NAME] != "success":
        raise GateError("history_unknown")
    if admission == "success":
        return 1
    if (admission not in ("failure", "cancelled", "skipped")
            or any(results[name] != "skipped" for name in downstream)):
        raise GateError("history_unknown")
    return 0


def staged_consumption(client, target, env, current, t_window):
    check_attempt(client, current, env.run_attempt)
    runs = history_window(client, current, target.workflow, t_window)
    registry = pinned_registry()
    seen = set()
    used = 0
    for run in runs:
        if not relevant_title(run["display_title"], target, registry):
            continue
        path = f"actions/runs/{run['id']}"
        for attempt in range(1, run["run_attempt"] + 1):
            if client.job_checks >= MAX_JOB_CHECKS:
                raise GateError("run_inspection_cap_exceeded")
            client.job_checks += 1
            if attempt == 1:
                check_run(client.get_json(path), {k: run[k] for k in RUN_IDENTITY})
            check_attempt(client, run, attempt)
            jobs = client.get_paginated(f"{path}/attempts/{attempt}/jobs", max_pages=MAX_RUN_PAGES,
                                        items_key="jobs", strict=True)
            used += attempt_debit(jobs, target.workflow, run, attempt, seen)
    return used


def staged_gate(args, target, issue, env, env_map, audit):
    verifier = combined()
    try:
        route = verifier.route(env_map, target.workflow, issue, args.scenario, args.run_kind, target.smoke)
    except ValueError as error:
        raise GateError("invalid_registry" if str(error) == "invalid_registry" else "invalid_target") from None

    route_hash = verifier.digest(route)
    rehearsal = route["rehearsal_scenario"]
    audit.update(key=target.key_text(), route_sha256=route_hash, rehearsal_scenario=rehearsal)
    if env.run_attempt != 1:
        raise GateError("rerun_forbidden")

    authorize = args.stage == "authorize"
    if authorize:
        try:
            proof, outputs = verifier.verify(route, env_map, audit)
        except ValueError as error:
            code = "rehearsal_missing" if str(error) == "rehearsal_missing" else "rehearsal_invalid"
            raise GateError(code) from None

    client = GitHubClient(env.token, offline_dir=args.offline)
    grants, result = read_grants(client, target, issue, smoke_keys=SMOKE_TARGETS)
    grant_hash = verifier.digest(grants)
    audit.update(result, grant_sha256=grant_hash, comments=[g.comment for g in grants])
    current = current_run(client, target, env, route)
    # Eligibility uses the latest effective grant. Consumption starts at the
    # earliest window, so a subsequent top-up cannot erase an earlier debit.
    if current["created_at"] < max(result["window"], max(g.effective_at for g in grants)):
        raise GateError("grant_after_dispatch")
    if authorize and outputs.get("grant_sha256") != grant_hash:
        raise GateError("grant_changed")
    used = staged_consumption(client, target, env, current, result["window"])
    audit.update(used=used, remaining=max(0, result["total"] - used))
    if used >= result["total"]:
        raise GateError("budget_exhausted", allowed=result["total"], used=used)

    if authorize:
        result.update(proof=proof, route_sha256=route_hash)
    else:
        result["preflight"] = {
            "checked_attempt": env.run_attempt,
            "required": "true" if rehearsal else "false",
            "rehearsal_scenario": rehearsal or "",
            "route_sha256": route_hash,
            "grant_sha256": grant_hash,
        }
    result.update(used=used, rehearsal="not_applicable")
    if rehearsal:
        result["rehearsal"] = "pass" if authorize else "required"
    return result


def append_line(path, text):
    with path.open("a", encoding="utf-8") as stream:
        stream.write(text)


def write_pass_outputs(line, target, issue_number, env, result, github_output, step_summary):
    if github_output is not None:
        if "preflight" in result:
            outputs = result["preflight"]
        else:
            outputs = {
                "authorized": "true", "authorized_attempt": env.run_attempt,
                "budget_allowed": result["total"], "budget_used": result["used"] + 1,
                "issue_number": issue_number,
            }
            if "proof" in result:
                outputs.update(proof=result["proof"], route_sha256=result["route_sha256"])
            if target.smoke is not None:
                outputs["authorized_target"] = target.smoke
        append_line(github_output, "".join(f"{key}={value}\n" for key, value in outputs.items()))
    if step_summary is not None:
        append_line(step_summary, line + "\n")


def write_fail_outputs(line, step_summary):
    if step_summary is not None:
        append_line(step_summary, line + "\n")


def run_cli(argv=None, environ=None):
    import os

    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--workflow", required=True, metavar="FILE")
    parser.add_argument("--issue-number", required=True, metavar="N")
    parser.add_argument("--stage", choices=("preflight", "authorize"))
    parser.add_argument("--target", action="append", metavar="T")
    parser.add_argument("--scenario", metavar="S")
    parser.add_argument("--run-kind", metavar="KIND")
    parser.add_argument("--github-output", type=Path, metavar="PATH")
    parser.add_argument("--step-summary", type=Path, metavar="PATH")
    parser.add_argument("--offline", type=Path, metavar="DIR")
    args = parser.parse_args(argv)
    if args.target and len(args.target) > 1:
        parser.error("--target may be supplied only once")
    env_map = os.environ if environ is None else environ

    safe_workflow = sanitize_label(args.workflow)
    safe_issue = sanitize_label(args.issue_number)
    audit = {"stage": args.stage, "workflow": safe_workflow, "issue": safe_issue}
    try:
        target, issue_number = validate_cli(
            args.workflow, args.issue_number, args.scenario, args.run_kind,
            args.target[0] if args.target else None, stage=args.stage,
        )
        env = validate_runtime_env(env_map, target.workflow, args.offline, args.stage)
        # The historical lookup remains available to diagnostic fixtures only.
        if (not args.stage and env_map.get("GITHUB_ACTIONS") == "true"
                and (target.workflow in ("scenario.yml", SMOKE_WORKFLOW) or target.workflow in combined().DEDICATED)):
            raise GateError("invalid_environment")
        if args.stage:
            audit.update(run=env.run_id, attempt=env.run_attempt, commit=env.sha)
            result = staged_gate(args, target, issue_number, env, env_map, audit)
        else:
            client = GitHubClient(env.token, offline_dir=args.offline)
            result = evaluate_gate(client, target, issue_number, env)
    except GateError as error:
        if args.stage:
            print(json.dumps(dict(audit, outcome="fail", reason=error.code)), file=sys.stderr)
        parts = [
            f"dispatch_budget_gate=fail reason={error.code}",
            f"workflow={safe_workflow}",
            f"issue={safe_issue}",
        ]
        if error.allowed is not None:
            parts.append(f"allowed={error.allowed}")
        if error.used is not None:
            parts.append(f"used={error.used}")
        line = " ".join(parts)
        print(line)
        write_fail_outputs(line, args.step_summary)
        return 1

    if args.stage:
        print(json.dumps(dict(audit, outcome="pass")), file=sys.stderr)
    line = (
        f"dispatch_budget_gate=pass workflow={target.workflow} issue={issue_number} "
        f"target={target.key_text()} standard={result['standard']} extra={result['extra']} "
        f"used={result['used']} attempt={env.run_attempt} rehearsal={result['rehearsal']}"
    )
    print(line)
    write_pass_outputs(line, target, issue_number, env, result, args.github_output, args.step_summary)
    return 0


if __name__ == "__main__":
    sys.exit(run_cli())
