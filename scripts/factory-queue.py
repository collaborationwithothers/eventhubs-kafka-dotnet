#!/usr/bin/env python3
"""Reconcile main pull requests from trusted workflow code. Never load a PR tree."""
import hashlib
import importlib.util
import json
import os
import re
import sys
import urllib.error
import urllib.request
from contextlib import redirect_stderr
from datetime import datetime, timedelta, timezone
from io import StringIO
from pathlib import Path

REPO = "collaborationwithothers/eventhubs-kafka-dotnet"
LABEL = "same-vendor-review"
SHA = r"[0-9a-f]{40}"
UUID = r"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}"


def load_gate(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


scope = load_gate("plan-scope-gate")
route = load_gate("gate-route")
oracle = load_gate("codex-review-gate")


class Error(Exception):
    """Missing or contradictory evidence."""


class AuthorityRejected(Error):
    """A completed authority check explicitly rejected the evidence."""


def stamp(value):
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


class API:
    def __init__(self, token):
        self.token = token
        self.last_status = "unknown"

    def request(self, method, path, body=None, *, log=False):
        target = "graphql" if path == "graphql" else f"repos/{REPO}/{path}"
        request = urllib.request.Request(
            "https://api.github.com/" + target,
            data=None if body is None else json.dumps(body).encode(), method=method,
            headers={"Accept": "application/vnd.github+json", "Content-Type": "application/json",
                     "X-GitHub-Api-Version": "2026-03-10"})
        # Job logs redirect to signed storage. Never forward authorization.
        request.add_unredirected_header("Authorization", "Bearer " + self.token)
        status = "unknown"
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                status = response.status
                if log:
                    return response.status, response.read().decode("utf-8-sig")
                payload = None if response.status == 204 else json.load(response)
                if method == "GET" and 'rel="next"' in response.headers.get("Link", ""):
                    rows = payload if isinstance(payload, list) else next(
                        (payload[k] for k in ("jobs", "check_runs", "workflow_runs") if k in payload), [])
                    if len(rows) != 100:
                        raise Error("partial response")
                return response.status, payload
        except (OSError, ValueError, Error) as exc:
            if path.startswith("compare/") and getattr(exc, "code", None) == 404:
                return 404, None
            print(f"factory-queue: {method} {path.split('?')[0]} status={getattr(exc, 'code', status)}",
                  file=sys.stderr)
            raise Error("API request failed") from exc

    def get(self, path):
        self.last_status, payload = self.request("GET", path)
        return payload

    def pages(self, path, key=None):
        def invalid_page(reason):
            print(f"factory-queue: GET {path.split('?')[0]} status={self.last_status}", file=sys.stderr)
            return Error(reason)

        results, seen = [], set()
        sep = "&" if "?" in path else "?"
        for page in range(1, 1001):
            data = self.get(f"{path}{sep}per_page=100&page={page}")
            try:
                rows = data if key is None else data[key]
            except (KeyError, TypeError) as exc:
                raise invalid_page("missing collection") from exc
            if not isinstance(rows, list) or len(rows) > 100:
                raise invalid_page("invalid page")
            for row in rows:
                try:
                    identity = row.get("id", row.get("filename", row.get("sha")))
                except AttributeError as exc:
                    raise invalid_page("malformed row") from exc
                if identity is not None:
                    if identity in seen:
                        raise invalid_page("overlapping pages")
                    seen.add(identity)
            results.extend(rows)
            if len(rows) < 100:
                if key and data.get("total_count", len(results)) != len(results):
                    raise invalid_page("incomplete list")
                return results
        raise invalid_page("incomplete pagination")

    def graphql(self, query, variables):
        status, response = self.request("POST", "graphql", {"query": query, "variables": variables})
        if response.get("errors") or not response.get("data"):
            print(f"factory-queue: POST graphql status={status}", file=sys.stderr)
            raise Error("incomplete GraphQL response")
        return response["data"]

    def log(self, job_id):
        return self.request("GET", f"actions/jobs/{job_id}/logs", log=True)[1]


def same_vendor(commit):
    if len(commit["parents"]) >= 2:
        return False
    lines = commit["commit"]["message"].rstrip().splitlines()
    authors = []
    for line in reversed(lines):
        if not line.strip():
            break
        match = scope.CO_AUTHOR_RE.match(line)
        if match:
            authors.append(match[1].lower())
    if any(name.startswith("codex") for name in authors):
        return True
    user = commit["author"] or {}
    if user.get("type") == "User" and user.get("id") == scope.HARI_ID:
        return False
    return not any(re.match(r"(claude|antigravity)\b", name) for name in authors)


def paths_allowed(api, pr, commits, env):
    files = api.pages(f"pulls/{pr['number']}/files")
    if not files or len(files) != pr["changed_files"]:
        raise Error("incomplete file list")
    classes = set()
    for item in files:
        paths = [item["filename"]]
        if "previous_filename" in item or item["status"] == "renamed":
            paths.append(item["previous_filename"])
        for path in paths:
            if not path or any(part in ("", ".", "..") for part in path.split("/")):
                raise Error("invalid filename")
            classes.add(scope.classify_path(path))
    if any(kind.startswith("H") for kind in classes):
        return False, False
    admitted = bool(classes - {"unprotected"})
    if admitted:
        findings = []
        def page(path):
            offset = (int(path.rsplit("=", 1)[1]) - 1) * scope.PAGE_SIZE
            return 200, commits[offset:offset + scope.PAGE_SIZE]
        scope.check_commit_trailers(page, REPO, pr["number"], findings)
        if findings or env.get("FACTORY_QUEUE_ADMITTED") != "true":
            return False, True
    return True, admitted


def identity(pr, head):
    return (pr["state"] == "open" and pr["draft"] is False and pr["base"]["ref"] == "main"
            and pr["head"]["sha"] == head and pr["head"]["repo"]["full_name"] == REPO
            and pr["base"]["repo"]["full_name"] == REPO
            and pr["user"]["login"] == "haripraghash-bot"
            and pr["head"]["ref"].startswith(("codex/", "claude/", "antigravity/")))


def actions_comment(comment):
    return comment["user"]["login"] == "github-actions[bot]" and comment["user"]["type"] == "Bot"


def reservation(comments, number, head):
    records = []
    for comment in comments:
        if not actions_comment(comment) or "<!-- factory-queue:" not in comment["body"]:
            continue
        match = re.fullmatch(
            rf"<!-- factory-queue:v1 pr={number} head=({SHA}) state=(submitting|pending|failed|enqueued)"
            rf"(?: uuid=({UUID}))? -->", comment["body"])
        if not match:
            raise Error("malformed reservation")
        sha, state, uuid = match.groups()
        if (state == "pending" and not uuid) or (state == "submitting" and uuid):
            raise Error("contradictory reservation")
        if sha == head:
            records.append((comment["id"], state, uuid))
        elif state in ("pending", "submitting"):
            raise Error("outstanding previous submission")
    if len(records) > 1:
        raise Error("duplicate reservation")
    return records[0] if records else None


class Scan:
    def __init__(self, api, env, number, head, clock):
        self.api, self.env, self.number, self.head, self.clock = api, env, number, head, clock
        self.pull = f"pulls/{number}"
        self.issue = f"issues/{number}"
        self.merge = self.pull + "/merge-async"
        self.notice = f"**Review unavailable:** pr={number} head={head}"
        trial = env.get("FACTORY_QUEUE_TRIAL_PR", "")
        self.active = (env.get("FACTORY_QUEUE_ENABLED") == "true" and trial in ("", str(number))
                       and env.get("GITHUB_REPOSITORY") == REPO and env.get("GITHUB_REF") == "refs/heads/main")

    def write(self, method, path, body=None):
        sha = self.env.get("GITHUB_WORKFLOW_SHA", "")
        if not self.active or not re.fullmatch(SHA, sha) or self.api.get("branches/main")["commit"]["sha"] != sha:
            raise Error("stale workflow")
        current = self.api.get(self.pull)
        if current["head"]["sha"] != self.head or current["state"] != "open":
            raise Error("stale head")
        if method == "PUT" or body == self.marker("submitting"):
            if not identity(current, self.head) or {"verdict", "hari-merge"} & self.labels(current):
                raise Error("eligibility changed")
            if (any(current[k] != self.candidate[k] for k in ("body", "comments", "review_comments"))
                    or any(current[k]["sha"] != self.candidate[k]["sha"] for k in ("base", "head"))):
                raise Error("candidate changed")
        return self.api.request(method, path, body)

    @staticmethod
    def labels(pr):
        return {label["name"].lower() for label in pr["labels"]}

    def marker(self, state):
        return {"body": f"<!-- factory-queue:v1 pr={self.number} head={self.head} state={state} -->"}

    def result(self, cid, status, response, request_uuid=None):
        state = response["status"]
        details = response["details"]
        if status == 202 and state == "pending":
            uuid = details["uuid"]
            if (not re.fullmatch(UUID, uuid) or details.get("merge_action") != "merge_queue"
                    or details.get("expected_head_sha") != self.head):
                raise Error("invalid async response")
            marker = f"pending uuid={uuid}"
        elif status == 200 and state in ("failed", "enqueued"):
            # Terminal responses can omit the UUID. Keep the one used for the poll.
            marker = f"{state} uuid={request_uuid}" if request_uuid else state
            if state == "failed":
                message = details.get("message") if isinstance(details, dict) else None
                reasons = {
                    "Merge conflict: the pull request could not be merged.": "merge-conflict",
                    "Resource not accessible by integration": "integration-access",
                    "Pull request is not mergeable": "not-mergeable",
                    "Head branch was modified. Review and try the merge again.": "head-changed",
                }
                reason = reasons.get(message, "unknown") if isinstance(message, str) else "unknown"
                print(f"factory-queue: pr={self.number} request={request_uuid or 'none'} failure_reason={reason}")
        else:
            raise Error("unknown submission result")
        self.write("PATCH", f"issues/comments/{cid}", self.marker(marker))
        return state

    def hold(self, reason):
        log_hold(self.number, reason)
        return "hold"

    def decide(self, pr, reserved=None):
        if (pr["state"] != "open" or pr["base"]["ref"] != "main" or pr["number"] != self.number
                or pr["head"]["sha"] != self.head):
            return self.hold("pr-state-or-head")
        commits = self.api.pages(self.pull + "/commits")
        if not commits or len(commits) != pr["commits"] or commits[-1]["sha"] != self.head:
            raise Error("incomplete commits")
        labels = self.labels(pr)
        signal = any(map(same_vendor, commits))
        if self.active and signal != (LABEL in labels):
            if reserved:
                raise Error("label drift")
            if signal:
                self.write("POST", self.issue + "/labels", {"labels": [LABEL]})
            else:
                self.write("DELETE", self.issue + "/labels/" + LABEL)
        # Silence can only be established by a read that began at or after the deadline.
        read_started = self.clock()
        comments = self.api.pages(self.issue + "/comments")
        if len(comments) != pr["comments"]:
            raise Error("incomplete comments")
        record = reservation(comments, self.number, self.head)
        if record and any(actions_comment(c) and c["body"] == self.notice for c in comments):
            raise Error("conflicting queue markers")
        if record != reserved:
            if reserved or not record:
                raise Error("reservation changed")
            cid, state, uuid = record
            if state == "submitting":
                raise Error("manual reconciliation required")
            if state == "pending" and self.active:
                response = self.api.get(self.merge + "/" + uuid)
                if response["status"] == "pending":
                    return "pending"
                return self.result(cid, 200, response, uuid)
            return state
        if any(actions_comment(c) and c["body"] == self.notice for c in comments):
            return "timeout"
        if not identity(pr, self.head):
            return self.hold("pr-identity")
        allowed, admitted = paths_allowed(self.api, pr, commits, self.env)
        completed, clear = review_status(self.api, pr, comments)
        origin, passed = verification(self.api, pr, admitted)
        now = self.clock()
        if origin > now or completed and not origin <= completed <= now:
            raise Error("contradictory timestamps")
        deadline = origin + timedelta(hours=1)
        if (completed is None and read_started >= deadline) or (completed and completed > deadline):
            if self.active and not reserved:
                self.write("POST", self.issue + "/comments", {"body": self.notice})
            return "timeout"
        print(f"factory-queue: pr={self.number} paths={allowed} reviews={clear} checks={passed}")
        if not completed:
            return self.hold("review-time-missing")
        if not clear:
            return self.hold("review-not-clear")
        if not passed:
            return self.hold("checks-not-clear")
        if not allowed:
            return self.hold("paths-excluded")
        if "verdict" in labels:
            return self.hold("verdict")
        if "hari-merge" in labels:
            return self.hold("hari-merge")
        handoff = queue_handoff(pr, comments)
        if reserved and handoff != self.handoff:
            raise Error("handoff changed after reservation")
        self.candidate = pr
        self.handoff = handoff
        observed = {}
        if not authority(self.api, pr, comments, shadow=self.env.get("FACTORY_QUEUE_ENABLED") != "true",
                         observed=observed):
            return "hold"
        if reserved and observed != self.observed:
            raise Error("authority changed after reservation")
        self.observed = observed
        return "eligible"

    def run(self, pr):
        decision = self.decide(pr)
        if decision != "eligible" or not self.active:
            return decision
        _, comment = self.write("POST", self.issue + "/comments", self.marker("submitting"))
        cid = comment["id"]
        if self.decide(self.api.get(self.pull), (cid, "submitting", None)) != "eligible":
            raise Error("decision changed after reservation")
        status, response = self.write("PUT", self.merge, {"sha": self.head, "merge_action": "merge_queue"})
        return self.result(cid, status, response)


def run(api, env, clock=lambda: datetime.now(timezone.utc)):
    failed = False
    try:
        pulls = api.pages("pulls?state=open&base=main")
    except Exception:
        print("factory-queue: cannot list pull requests", file=sys.stderr)
        return 1
    for item in pulls:
        number = head = "unknown"
        try:
            if type(item["number"]) is not int or item["number"] < 1:
                raise Error("invalid PR")
            number = item["number"]
            pr = api.get(f"pulls/{number}")
            if pr["number"] != number or not re.fullmatch(SHA, pr["head"]["sha"]):
                raise Error("invalid head")
            head = pr["head"]["sha"]
            result = Scan(api, env, number, head, clock).run(pr)
        except Exception as exc:
            # Never echo response bodies, PR data or exception arguments.
            print(f"factory-queue: pr={number} scan failed ({type(exc).__name__})", file=sys.stderr)
            result = "error"
        failed |= result in ("failed", "error")
        print(f"factory-queue: pr={number} head={head} result={result}")
    return int(failed)


def main():
    token = os.getenv("GH_TOKEN")
    if not token:
        return 2
    return run(API(token), os.environ)


QUEUE_PREFIX = "Queue authority v1 "
QUEUE_V2_PREFIX = "Queue authority v2 "
ISSUES_URL = f"https://github.com/{REPO}/issues/"


def latest_handoff(comments):
    """Select before validating the payload. An obsolete record cannot rescue a bad replacement."""
    handoffs = [
        c for c in comments
        if scope.is_bot_author(c) and c["user"]["login"] == "haripraghash-bot"
        and scope.is_trusted_non_codex(c)
        and any(line.strip().startswith("Queue authority") for line in c["body"].splitlines())
    ]
    return max(handoffs, key=scope.comment_sort_key, default=None)


def queue_handoff(pr, comments):
    latest = latest_handoff(comments)
    if latest is None:
        return None
    lines = [line for line in latest["body"].splitlines() if line.strip().startswith("Queue authority")]
    if (latest["updated_at"] != latest["created_at"] or not scope.parse_timestamp(latest["created_at"])
            or len(lines) != 1 or not lines[0].startswith((QUEUE_PREFIX, QUEUE_V2_PREFIX))):
        return None
    v2 = lines[0].startswith(QUEUE_V2_PREFIX)
    try:
        raw = lines[0].removeprefix(QUEUE_V2_PREFIX if v2 else QUEUE_PREFIX)
        item = json.loads(raw)
    except ValueError:
        return None
    # A round trip also detects duplicate keys, which json.loads would silently replace.
    if not isinstance(item, dict) or raw != json.dumps(item, separators=(",", ":")):
        return None
    keys = {"pr", "head", "issue", "parents", "linked", "plan", "pointer", "approval", "snapshot"}
    if v2:
        keys.add("identity_snapshot")
        if latest["id"] <= 0:
            return None
        for key in ("snapshot", "identity_snapshot"):
            if not isinstance(item.get(key), str) or not re.fullmatch("[0-9a-f]{64}", item[key]):
                return None
    if set(item) != keys:
        return None
    if any(not isinstance(item[k], list) for k in ("parents", "linked")):
        return None
    ids = [item[k] for k in ("pr", "issue", "pointer", "approval")] + item["parents"] + item["linked"]
    if any(type(n) is not int or n < 1 for n in ids):
        return None
    if any(item[k] != sorted(set(item[k])) for k in ("parents", "linked")):
        return None
    if any(not isinstance(item[k], str) or not scope.SHA_RE.fullmatch(item[k]) for k in ("head", "plan")):
        return None
    urls = re.findall(rf"(?<![\w./-]){re.escape(ISSUES_URL)}([1-9][0-9]*)(?![\w/#-])", latest["body"])
    if (set(urls) != {str(item["issue"])} or item["pr"] != pr["number"]
            or item["head"] != pr["head"]["sha"] or item["issue"] in item["parents"]):
        return None
    return item


def authority_comment(api, comment, selected_approval, authors=None):
    row = {key: comment[key] for key in ("id", "created_at", "updated_at", "body", "author_association")}
    row.update(login=comment["user"]["login"], reactions=[])
    if authors is not None:
        # Key by the live row so a linked copy cannot overwrite an issue comment's author.
        authors[id(row)] = comment
    body = comment["body"]
    if (scope.is_trusted_non_codex(comment) and scope.is_recognized_author(comment)
            and scope.first_non_empty_line(body).startswith(("## Decision", "## Approval")) and (
                scope.THUMBS_UP_LINE in map(str.strip, body.splitlines())
                or (comment["id"] == selected_approval and scope.is_bot_author(comment)
                    and scope.first_non_empty_line(body).startswith("## Approval")))):
        reactions = api.pages(f"issues/comments/{comment['id']}/reactions")
        approvals = [r for r in reactions if r["content"] == "+1" and r["user"]["login"] == "haripraghash"
                     and scope.is_hari_author(r)]
        row["reactions"] = sorted(r["id"] for r in approvals)
        if not any(scope.parse_timestamp(r["created_at"]) >= scope.parse_timestamp(row["updated_at"])
                   for r in approvals):
            return None
    return row


def issue_snapshot(api, number, selected_approval, authors=None):
    path = f"issues/{number}"
    issue = api.get(path)
    comments = sorted(api.pages(path + "/comments"), key=lambda c: c["id"])
    if issue["comments"] != len(comments) or len({c["id"] for c in comments}) != len(comments):
        raise Error("incomplete issue comments")
    if issue["number"] != number or "pull_request" in issue or not scope.is_trusted_non_codex(issue):
        raise Error("invalid authority issue")
    actors = {}
    events = []
    for event in api.pages(path + "/events"):
        if event["event"] in ("labeled", "unlabeled") and event["label"]["name"] == "ready-for-agent":
            actors[event["id"]] = event["actor"]
            events.append(dict(id=event["id"], event=event["event"], created_at=event["created_at"],
                               actor=event["actor"]["login"]))
    row = {key: issue[key] for key in ("number", "updated_at", "body")}
    row.update(labels=sorted(label["name"] for label in issue["labels"]),
               events=sorted(events, key=lambda e: e["id"]),
               comments=[authority_comment(api, c, selected_approval, authors) for c in comments])
    ready = ("ready-for-agent" in row["labels"] and bool(events)
             and row["events"][-1]["event"] == "labeled" and row["events"][-1]["actor"] == "haripraghash"
             and scope.is_hari_author({"user": actors[row["events"][-1]["id"]]}))
    return row, sorted(filter(scope.is_trusted_non_codex, comments), key=scope.comment_sort_key), ready


def current_approval(api, item, plan_link, trusted, pr):
    sha, path, number, ids = plan_link
    pointer = item["pointer"]
    if sha != item["plan"] or pointer not in ids:
        return False
    plans = [c for c in trusted if scope.first_non_empty_line(c["body"]).endswith(" contract-grade plan")]
    linked = [c["id"] for c in plans if c["id"] in ids]
    current = [c for c in plans if scope.has_path_ref(c["body"], path)]
    if linked != [pointer] or not current or current[-1]["id"] != pointer:
        return False
    pointer_body = current[-1]["body"]
    if (f"https://github.com/{REPO}/blob/{sha}/{path}" not in pointer_body
            or scope.extract_plan_check_shas(pointer_body, path) != {sha}):
        return False
    selected = next((c for c in trusted if c["id"] == item["approval"]), None)
    if not selected or not scope.is_recognized_author(selected):
        return False
    body = selected["body"]
    heading = scope.first_non_empty_line(body)

    # Every approval route must resolve the pinned commit and file in this repository.
    def get(url):
        endpoint = url.removeprefix(f"/repos/{REPO}/")
        if endpoint.startswith("compare/"):
            return api.request("GET", endpoint)
        data = api.get(endpoint)
        if endpoint.startswith("commits/") and data.get("sha") != sha:
            raise AuthorityRejected("plan commit mismatch")
        if endpoint.startswith("contents/") and data.get("path") != path:
            raise AuthorityRejected("plan path mismatch")
        return 200, data

    # The plan skill also publishes plain titles. Adapt just the verified pointer
    # for the gate's Markdown parser, leaving the signed-off snapshot untouched.
    gate_comments = trusted.copy()
    gate_comments[trusted.index(current[-1])] = dict(current[-1], body="## " + pointer_body.lstrip())
    plan, error, _ = scope.verify_plan_comment_and_file(get, REPO, number, path, sha, ids, gate_comments)
    if error:
        return False
    paths, error = scope.parse_reading_list(plan)
    if error:
        return False
    if heading.startswith("## Approval"):
        return (f"{ISSUES_URL}{number}#issuecomment-{pointer}" in body
                and scope.has_comment_ref(body, pointer) and scope.has_sha_ref(body, sha))

    labels = [label["name"] for label in pr["labels"]]
    candidates = [c for c in trusted if c == selected or
                  not scope.first_non_empty_line(c["body"]).startswith("## Control action")
                  or not scope.has_sha_ref(c["body"], sha)]
    route, _ = scope.verify_plan_approval(get, REPO, number, pointer, path, sha, plan, paths, labels, candidates)
    if route == "control-session":
        return heading.startswith("## Control action")
    checks = [c for c in trusted if scope.first_non_empty_line(c["body"]).startswith("## Plan check")
              and (scope.has_comment_ref(c["body"], pointer) or scope.has_path_ref(c["body"], path))]
    return route == "standing" and bool(checks) and checks[-1] == selected


def log_hold(number, reason):
    # Only fixed reason codes. Gate errors can include arbitrary GitHub content.
    print(f"factory-queue: pr={number} hold_reason={reason}")


COMPARISON_PREFIX = "Queue comparison v1 "
DETAILED_PREFIX = "Queue comparison v2 "


def snapshot_components(snapshot, *, detailed=False):
    """Keep issue and linked comment groups in the same order as the full snapshot."""
    issues = snapshot["issues"]
    groups = [i["comments"] for i in issues] + [snapshot["linked"]]
    parts = {
        "issue-fields": [[i["number"], i["updated_at"]] for i in issues],
        "labels": [i["labels"] for i in issues],
        "events": [i["events"] for i in issues],
        "comment-metadata": [[{k: v for k, v in c.items() if k not in ("body", "reactions")}
                              for c in group] for group in groups],
        "bodies": [[i["body"] for i in issues], [[c["body"] for c in group] for group in groups]],
        "reactions": [[c["reactions"] for c in group] for group in groups],
    }
    if detailed:
        # Preserve group boundaries and comment order, including linked decisions.
        del parts["comment-metadata"]
        for key in ("id", "created_at", "updated_at", "login", "author_association"):
            parts["comment-" + key.replace("_", "-")] = [[c[key] for c in group] for group in groups]
    return {name: hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                                           separators=(",", ":")).encode()).hexdigest()
            for name, value in parts.items()}


def comparison_line(snapshot, *, detailed=False):
    """Build the optional diagnostic line from the same object as the authority digest."""
    prefix = DETAILED_PREFIX if detailed else COMPARISON_PREFIX
    parts = snapshot_components(snapshot, detailed=detailed)
    return prefix + " ".join(f"{k}={v}" for k, v in parts.items())


def report_snapshot_difference(number, comments, snapshot):
    # Use only the handoff already selected and validated by queue_handoff.
    lines = [line for line in latest_handoff(comments)["body"].splitlines()
             if line.strip().startswith("Queue comparison")]
    if len(lines) != 1 or not lines[0].startswith((COMPARISON_PREFIX, DETAILED_PREFIX)):
        return
    detailed = lines[0].startswith(DETAILED_PREFIX)
    actual = snapshot_components(snapshot, detailed=detailed)
    prefix = DETAILED_PREFIX if detailed else COMPARISON_PREFIX
    fields = lines[0].removeprefix(prefix).split(" ")
    if len(fields) != len(actual):
        return
    changed = []
    for name, field in zip(actual, fields):
        key, _, digest = field.partition("=")
        if key != name or not re.fullmatch("[0-9a-f]{64}", digest):
            return
        if digest != actual[name]:
            changed.append(name)
    if changed:
        print(f"factory-queue: pr={number} snapshot_differences={','.join(changed)}")
    return changed


def decision_line(item, by_number):
    """Generate only after manual authority passes, from the same trusted comment lists."""
    groups = [[n, sorted(c["id"] for c in by_number[n])] for n in sorted(by_number)]
    # All linked comments must already have passed the trust check on both sides.
    encoded = json.dumps(groups, separators=(",", ":")).encode()
    return (f"Queue decisions v1 snapshot={item['snapshot']} "
            f"trust={hashlib.sha256(encoded).hexdigest()} approval=pass")


def report_decisions(api, pr, comments, item, plan_link, by_number):
    lines = [line for line in latest_handoff(comments)["body"].splitlines()
             if line.strip().startswith("Queue decisions")]
    if len(lines) != 1 or plan_link[2] not in by_number:
        return
    match = re.fullmatch(r"Queue decisions v1 snapshot=([0-9a-f]{64}) trust=[0-9a-f]{64} approval=pass", lines[0])
    if not match or match[1] != item["snapshot"]:
        return
    trust = "agree" if lines[0] == decision_line(item, by_number) else "disagree"
    try:
        # Supplemental plan reads must not expose API diagnostics or change the hold on failure.
        with redirect_stderr(StringIO()):
            approved = current_approval(api, item, plan_link, by_number[plan_link[2]], pr)
    except Exception:
        return
    approval = "agree" if approved else "disagree"
    print(f"factory-queue: pr={pr['number']} trust={trust} approval={approval}")
    return trust == "agree" and approved


def read_snapshot(api, item, authors=None):
    selected_approval = item["approval"]
    child = item["issue"]
    issue, trusted, ready = issue_snapshot(api, child, selected_approval, authors)
    parent_lines = [line.strip() for line in issue["body"].splitlines()
                    if line.strip().startswith(scope.PARENT_ITEMS_PREFIX)]
    parents = sorted({int(n) for line in parent_lines for n in scope.POSITIVE_INT_RE.findall(line)})
    if parents != item["parents"] or (parent_lines and not parents):
        return "parents-mismatch"
    rows = [issue]
    by_number = {child: trusted}
    for parent in parents:
        row, parent_comments, active = issue_snapshot(api, parent, selected_approval, authors)
        if not active:
            return "parent-not-ready"
        rows.append(row)
        by_number[parent] = parent_comments
        ready |= any(scope.comment_links_child_issue(c, REPO, child) for c in parent_comments)
    if not ready:
        return "issue-not-ready"
    if any(None in row["comments"] for row in rows):
        return "confirmation-missing"
    linked = []
    for cid in item["linked"]:
        comment = api.get(f"issues/comments/{cid}")
        if (comment["id"] != cid or not scope.is_trusted_non_codex(comment)
                or not scope.is_recognized_author(comment)
                or not scope.first_non_empty_line(comment["body"]).startswith(("## Decision", "## Approval", "## Control action"))):
            return "linked-comment-invalid"
        row = authority_comment(api, comment, selected_approval, authors)
        if row is None:
            return "linked-confirmation-missing"
        linked.append(row)
    snapshot = dict(issues=sorted(rows, key=lambda r: r["number"]), linked=linked)
    return snapshot, by_number


def digest(value):
    encoded = json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def stable_digest(item, snapshot, authors):
    """Bind the complete handoff and all snapshot fields except the reader-specific label."""
    def project(row):
        comment = authors[id(row)]
        user = comment["user"]
        if (type(user["id"]) is not int or user["id"] <= 0
                or user["type"] not in ("User", "Bot", "Organization", "Mannequin")
                or not isinstance(user["login"], str) or not user["login"].strip()
                or row["author_association"] not in ("OWNER", "MEMBER", "COLLABORATOR", "CONTRIBUTOR",
                                                      "FIRST_TIMER", "FIRST_TIME_CONTRIBUTOR", "NONE", "MANNEQUIN")):
            raise AuthorityRejected("invalid comment identity")
        copy = row.copy()
        del copy["author_association"]
        copy.update(user_id=user["id"], account_type=user["type"], trusted=scope.is_trusted_non_codex(comment))
        return copy

    projected = snapshot.copy()
    projected["issues"] = [dict(issue, comments=[project(c) for c in issue["comments"]])
                           for issue in snapshot["issues"]]
    projected["linked"] = [project(c) for c in snapshot["linked"]]
    return digest(dict(item=item, snapshot=projected))


def checked_sample(api, pr, item, plan_link):
    authors = {}
    result = read_snapshot(api, item, authors)
    if isinstance(result, str):
        raise AuthorityRejected("incomplete sample")
    snapshot, trusted = result
    if not current_approval(api, item, plan_link, trusted[plan_link[2]], pr):
        raise AuthorityRejected("approval missing")
    return digest(snapshot), stable_digest(item, snapshot, authors)


def stable_line(api, pr, comments):
    """Build a manual baseline only from repeated, independently approved raw reads."""
    item = queue_handoff(pr, comments)
    plan_link, error = scope.extract_plan_link(pr["body"], REPO)
    if not item or error:
        raise Error("invalid handoff")
    raw, stable = checked_sample(api, pr, item, plan_link)
    if raw != item["snapshot"] or (raw, stable) != checked_sample(api, pr, item, plan_link):
        raise Error("manual snapshot changed")
    return f"Queue stable v1 snapshot={raw} comparison={stable}"


def report_stable(api, pr, comments, item, plan_link, snapshot, authors):
    lines = [line for line in latest_handoff(comments)["body"].splitlines()
             if line.strip().startswith("Queue stable")]
    if len(lines) != 1:
        return
    match = re.fullmatch(r"Queue stable v1 snapshot=([0-9a-f]{64}) comparison=([0-9a-f]{64})", lines[0])
    if not match or match[1] != item["snapshot"]:
        return
    try:
        with redirect_stderr(StringIO()):
            first = digest(snapshot), stable_digest(item, snapshot, authors)
            if first != checked_sample(api, pr, item, plan_link):
                return
    except Exception:
        # Missing evidence, including failed supplemental reads, cannot establish agreement.
        return
    result = "agree" if first[1] == match[2] else "disagree"
    print(f"factory-queue: pr={pr['number']} stable={result}")


def v2_sample(api, pr, item, plan_link):
    # The version tag keeps shadow comparison digests out of queue authority.
    bound = dict(item, authority_version=2)
    first = checked_sample(api, pr, bound, plan_link)
    if first != checked_sample(api, pr, bound, plan_link):
        raise AuthorityRejected("inconsistent authority reads")
    return first


def authority_v2_line(api, pr, comments):
    """Generate from a fresh manual v1 candidate, never from a diagnostic line."""
    item = queue_handoff(pr, comments)
    plan_link, error = scope.extract_plan_link(pr["body"], REPO)
    if not item or "identity_snapshot" in item or error:
        raise Error("invalid manual authority")
    raw, stable = v2_sample(api, pr, item, plan_link)
    if raw != item["snapshot"]:
        raise Error("manual snapshot changed")
    return QUEUE_V2_PREFIX + json.dumps(dict(item, identity_snapshot=stable), separators=(",", ":"))


def authority(api, pr, comments, *, shadow=False, observed=None):
    def reject(reason):
        log_hold(pr["number"], reason)
        return False

    item = queue_handoff(pr, comments)
    plan_link, error = scope.extract_plan_link(pr["body"], REPO)
    if not item:
        return reject("handoff-invalid")
    if error:
        return reject("plan-link-invalid")
    if "identity_snapshot" in item:
        base = item.copy()
        expected = base.pop("identity_snapshot")
        try:
            raw, stable = v2_sample(api, pr, base, plan_link)
        except AuthorityRejected:
            return reject("authority-read-invalid")
        if stable != expected:
            return reject("identity-snapshot-mismatch")
        if observed is not None:
            latest = latest_handoff(comments)
            observed.update(raw=raw, comment=latest["id"], created=latest["created_at"],
                            association=latest["author_association"], body=digest(latest["body"]))
        return True

    authors = {} if shadow else None
    result = read_snapshot(api, item, authors)
    if isinstance(result, str):
        return reject(result)
    snapshot, by_number = result
    plan_issue = plan_link[2]
    if digest(snapshot) != item["snapshot"]:
        if shadow:
            changed = report_snapshot_difference(pr["number"], comments, snapshot)
            if changed == ["comment-author-association"]:
                if report_decisions(api, pr, comments, item, plan_link, by_number):
                    report_stable(api, pr, comments, item, plan_link, snapshot, authors)
        return reject("snapshot-mismatch")
    if plan_issue not in by_number:
        return reject("plan-issue-mismatch")
    if not current_approval(api, item, plan_link, by_number[plan_issue], pr):
        return reject("plan-or-approval-invalid")
    return True



# Expected active protections, from GET rules/branches/main for this repository.
REVIEWERS = {
    20044389: ["/docs/", "!/docs/operations/", "!/docs/networking/", "/.*/", "/*.md",
               "!/CONTEXT.md", "/skills-lock.json", "/scripts/", "Directory.Build.props",
               "Directory.Build.targets", "Directory.Packages.props"],
    21369301: ["/results/", "expected.yaml", "/infra/persistent/", "/infra/ephemeral/identity*.tf",
               "/infra/ephemeral/network*.tf", "/src/Parchwell.Verifier*/"],
}
AGGREGATE = ".NET verification"
BUILD = "Build-file gate"
REQUIRED = {AGGREGATE, "Lifecycle verification", "Codex review gate"}
REPORTS = {AGGREGATE: {"G2", "G3", "G5", "G6", "G7"}, "Mutation runtime qualification": {"G3"}, BUILD: {"G4"}}


def rules_match(api):
    rules = api.pages("rules/branches/main")
    by_type = {rule["type"]: rule.get("parameters") for rule in rules}
    if (len(by_type) != len(rules)
            or set(by_type) != {"merge_queue", "required_status_checks", "pull_request",
                               "deletion", "non_fast_forward"}):
        return False
    queue = by_type["merge_queue"]
    checks = by_type["required_status_checks"]
    pull = by_type["pull_request"]
    teams = pull["required_reviewers"]
    contexts = checks["required_status_checks"]
    return (queue["merge_method"] == "MERGE" and queue["max_entries_to_merge"] == 1
            and checks["strict_required_status_checks_policy"] is False
            and len(contexts) == len(REQUIRED)
            and {(c["context"], c["integration_id"]) for c in contexts} == {(n, 15368) for n in REQUIRED}
            and pull["required_approving_review_count"] == 0 and pull["dismiss_stale_reviews_on_push"] is True
            and pull["require_code_owner_review"] is True and pull["required_review_thread_resolution"] is True
            and len(teams) == len(REVIEWERS)
            and all(t["reviewer"]["type"] == "Team" and t["minimum_approvals"] == 1 for t in teams)
            and {t["reviewer"]["id"]: t["file_patterns"] for t in teams} == REVIEWERS)


def verification_run(api, pr):
    head = pr["head"]["sha"]
    runs = api.pages(f"actions/workflows/dotnet-verification.yml/runs?event=pull_request&head_sha={head}",
                     "workflow_runs")
    matches = []
    for run in runs:
        if (run["event"] != "pull_request" or run["head_sha"] != head
                or run["path"] != ".github/workflows/dotnet-verification.yml"
                or run["repository"]["full_name"] != REPO):
            raise Error("unexpected verification run")
        if run["head_branch"] != pr["head"]["ref"]:
            continue
        links = run["pull_requests"]
        if (len(links) != 1 or links[0]["number"] != pr["number"]
                or links[0]["head"]["sha"] != head or links[0]["base"]["ref"] != "main"):
            raise Error("ambiguous verification pull request")
        matches.append(run)
    # A rerun keeps its run ID and creation time. Distinct runs could represent
    # a second push of the same SHA, for which timing cannot be inferred.
    if len(matches) != 1:
        raise Error("missing or ambiguous verification clock")
    return matches[0]


def reports_clear(api, pr, jobs, admitted, docs_only):
    number, head = pr["number"], pr["head"]["sha"]
    routed = False
    for name, expected in REPORTS.items():
        if name == BUILD and docs_only:
            continue
        seen = set()
        for line in api.log(jobs[name]["id"]).splitlines():
            line = re.sub(r"^\d{4}-\d\d-\d\dT[\d:.]+Z +", "", line)
            if not line.startswith("gate-route: G"):
                continue
            match = re.fullmatch(r"gate-route: (G[2-7]) REPORT (.+)", line)
            if not match or match[1] in seen:
                return False
            seen.add(match[1])
            if match[2] == "PASS":
                continue
            binding = f"pr={number} head={head}"
            if admitted or not re.fullmatch(
                    rf"(APPROVED {binding} review=[1-9][0-9]*|ROUTED-TO-HARI {binding} reason=[a-z-]+)", match[2]):
                return False
            routed = True
        if seen != expected:
            return False
    if not routed:
        return True

    def get(path):
        return 200, api.get(path.removeprefix(f"/repos/{REPO}/"))

    try:
        return route.approval(get, REPO, number, head) is not None
    except route.ApiError as exc:
        raise Error("incomplete review list") from exc


def verification(api, pr, admitted):
    run = verification_run(api, pr)
    origin = stamp(run["created_at"])
    if run["status"] != "completed" or run["conclusion"] != "success" or not rules_match(api):
        return origin, False
    head = pr["head"]["sha"]
    run_id, attempt = run["id"], run["run_attempt"]
    rows = api.pages(f"actions/runs/{run_id}/attempts/{attempt}/jobs", "jobs")
    jobs = {j["name"]: j for j in rows}
    if len(jobs) != len(rows) or not (REQUIRED | REPORTS.keys()) <= jobs.keys():
        return origin, False
    skip = [s for s in jobs[AGGREGATE]["steps"] if s["name"] == "Report docs-only verification skip"]
    docs_only = jobs[BUILD]["conclusion"] == "skipped"
    if (len(skip) != 1 or skip[0]["status"] != "completed"
            or skip[0]["conclusion"] != ("success" if docs_only else "skipped")):
        return origin, False
    for name in REQUIRED | REPORTS.keys():
        job = jobs[name]
        if (job["run_id"] != run_id or job["run_attempt"] != attempt or job["head_sha"] != head
                or job["status"] != "completed"
                or job["conclusion"] != ("skipped" if name == BUILD and docs_only else "success")):
            return origin, False
    checks = api.pages(f"commits/{head}/check-runs?filter=latest", "check_runs")
    for name in REQUIRED:
        matches = [c for c in checks if c["name"] == name]
        if len(matches) != 1:
            return origin, False
        check = matches[0]
        if (check["id"] != jobs[name]["id"] or check["check_suite"]["id"] != run["check_suite_id"]
                or check["head_sha"] != head or check["app"]["id"] != 15368
                or check["status"] != "completed" or check["conclusion"] != "success"):
            return origin, False
    return origin, reports_clear(api, pr, jobs, admitted, docs_only)


THREAD_QUERY = """
query($owner: String!, $name: String!, $number: Int!, $cursor: String) {
  repository(owner: $owner, name: $name) {
    pullRequest(number: $number) {
      headRefOid isInMergeQueue autoMergeRequest { enabledAt }
      reviewThreads(first: 100, after: $cursor) {
        totalCount
        nodes { isResolved comments(first: 1) { nodes { id } } }
        pageInfo { hasNextPage endCursor }
      }
    }
  }
}
"""


class ReviewSnapshot(oracle.Client):
    """Share one complete set of observations between the gate and the silence clock."""

    def __init__(self, api, pr, comments):
        super().__init__(None, None, REPO)
        self.api = api
        self.prefix = f"pulls/{pr['number']}"
        self.lists = {f"issues/{pr['number']}/comments": comments}
        self.threads = {}
        self.competing = False
        self.read_threads(pr)

    def rest_list(self, path):
        key = path.removeprefix(f"/repos/{REPO}/")
        if key not in self.lists:
            self.lists[key] = self.api.pages(key)
        return self.lists[key]

    def graphql(self, query, variables):
        data = self.api.graphql(query, variables)
        edits = data["node"]["userContentEdits"]
        if not isinstance(edits["nodes"], list):
            raise Error("invalid review edits")
        self.next_cursor(edits, variables["cursor"])
        return data

    @staticmethod
    def next_cursor(connection, current):
        page = connection["pageInfo"]
        if page["hasNextPage"] is False:
            return None
        cursor = page["endCursor"]
        if page["hasNextPage"] is not True or not cursor or cursor == current:
            raise Error("incomplete review pagination")
        return cursor

    def read_threads(self, pr):
        owner, name = REPO.split("/")
        variables = dict(owner=owner, name=name, number=pr["number"], cursor=None)
        count = None
        for _ in range(oracle.MAX_PAGES):
            pull = self.api.graphql(THREAD_QUERY, variables)["repository"]["pullRequest"]
            if pull["headRefOid"] != pr["head"]["sha"]:
                raise Error("review head changed")
            if pull["isInMergeQueue"] is not False or pull["autoMergeRequest"] is not None:
                self.competing = True
            threads = pull["reviewThreads"]
            if count is None:
                count = threads["totalCount"]
            if count != threads["totalCount"]:
                raise Error("review thread count changed")
            for thread in threads["nodes"]:
                root, = thread["comments"]["nodes"]
                key = root["id"]
                if not key or key in self.threads:
                    raise Error("ambiguous review thread")
                self.threads[key] = thread["isResolved"] is True
            variables["cursor"] = self.next_cursor(threads, variables["cursor"])
            if variables["cursor"] is None:
                if len(self.threads) != count:
                    raise Error("incomplete review threads")
                return
        raise Error("too many review thread pages")

    def review_threads(self, number):
        return self.threads


def review_status(api, pr, comments):
    client = ReviewSnapshot(api, pr, comments)
    event = {"number": pr["number"], "head": pr["head"]["sha"]}
    result, known = oracle.Result(), {}
    try:
        oracle.check(client, "report", {}, event, result, known)
    except oracle.ApiError as exc:
        raise Error("review API failed") from exc
    if known != event or result.failures.keys() & {
        "summary-ambiguous", "summary-malformed", "comment-edited-by-other", "api-error"
    }:
        raise Error("review integrity")
    head = event["head"]
    shas = {c["sha"] for c in client.lists[client.prefix + "/commits"]}
    inline = client.lists[client.prefix + "/comments"]
    if head not in shas or len(shas) != pr["commits"] or len(inline) != pr["review_comments"]:
        raise Error("incomplete review data")

    # An earlier receipt can establish timeliness even after a summary edit.
    # Only the gate can clear the current review, including a later pending state.
    times = []
    for comment in comments:
        state = oracle.parse_state(comment.get("body")) if oracle.is_codex(comment) else None
        if state is not None:
            code = json.loads(state)["code_review"]
            if code["commit_sha"] == head and code["status"] == "completed":
                times.append(stamp(comment["updated_at"]))
    reviews = client.lists[client.prefix + "/reviews"]
    for item, kind, when, matches, _ in oracle.receipts(comments, reviews):
        if kind == "code" and matches(head) and not any(matches(s) for s in shas - {head}):
            if oracle.edited_by_other_item(client, item):
                raise Error("review receipt integrity")
            times.append(stamp(when))

    answered = {c["in_reply_to_id"] for c in inline if c.get("in_reply_to_id") is not None
                and oracle.is_trusted(c) and c["user"]["login"] in ("haripraghash", "haripraghash-bot")
                and (c["body"] or "").strip()}
    roots = [c for c in inline if oracle.is_codex(c) and c.get("in_reply_to_id") is None]
    clear = (not result.failures and not client.competing and all(client.threads.values())
             and all(c["id"] in answered and c["node_id"] in client.threads for c in roots))
    return min(times, default=None), clear


if __name__ == "__main__":
    sys.exit(main())
