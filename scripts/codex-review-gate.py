#!/usr/bin/env python3
"""Fail a merge-group commit whose pull request head lacks a clean Codex review.

The `Codex review gate` job of .github/workflows/dotnet-verification.yml runs
this script. In enforce mode (event `merge_group`) it binds the merge-group
commit to the pull request head, then checks that Codex's code and security
reviews completed on that head and that no blocking Codex finding exists. In
report mode (event `pull_request`) it prints the same result and always exits 0.

It writes nothing to GitHub and uses only the Python standard library. Every
unreadable, missing, ambiguous or unexpected input is a failure, never a pass.
"""
import json
import os
import re
import sys
import urllib.error
import urllib.request

PREFIX = "codex-review-gate: "
CODEX_ID = 199175422
CODEX_TYPE = "Bot"
STATE_START = "<!-- codex-review-state:v1 "
STATE_END = " -->"
SECURITY_MARKER = "<!-- codex-security-review-finding:v1 -->"
SECURITY_REVIEW_TEXT = "Codex Security Review"
BADGE = re.compile(r"!\[P([0-3]) Badge\]")
SHA = re.compile(r"[0-9a-f]{40}")
PAGE_SIZE = 100
MAX_PAGES = 50

# The order in which failure names appear in the result line.
FAILURE_ORDER = (
    "binding-parents",
    "binding-pull-request",
    "api-error",
    "summary-missing",
    "summary-ambiguous",
    "summary-malformed",
    "comment-edited-by-other",
    "code-review-not-on-head",
    "security-review-not-on-head",
    "finding-missing",
    "finding-unclassified",
    "blocking-finding-raised",
    "unresolved-blocking-finding",
)

THREADS_QUERY = """
query($owner: String!, $name: String!, $number: Int!, $cursor: String) {
  repository(owner: $owner, name: $name) {
    pullRequest(number: $number) {
      reviewThreads(first: 100, after: $cursor) {
        nodes { isResolved comments(first: 1) { nodes { id } } }
        pageInfo { hasNextPage endCursor }
      }
    }
  }
}
"""

EDITS_QUERY = """
query($id: ID!, $cursor: String) {
  node(id: $id) {
    ... on Comment {
      lastEditedAt
      userContentEdits(first: 100, after: $cursor) {
        nodes { editor { __typename login ... on Bot { databaseId } } }
        pageInfo { hasNextPage endCursor }
      }
    }
  }
}
"""


class ApiError(Exception):
    """A request failed or returned something other than the expected shape."""


class UsageError(Exception):
    """The environment does not say what to check."""


class Result:
    def __init__(self):
        self.failures = {}

    def fail(self, name, text):
        self.failures.setdefault(name, []).append(text)

    def names(self):
        return [name for name in FAILURE_ORDER if name in self.failures]


def make_transport(env):
    """Return (get, post) functions that talk to GitHub with the workflow token."""
    rest_url = env.get("GITHUB_API_URL", "https://api.github.com").rstrip("/")
    graphql_url = env.get("GITHUB_GRAPHQL_URL", "https://api.github.com/graphql")
    headers = {
        "Authorization": "Bearer " + env["GH_TOKEN"],
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "parchwell-codex-review-gate",
    }

    def send(request):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                status, raw = response.status, response.read()
        except urllib.error.HTTPError as error:
            return error.code, None
        except (urllib.error.URLError, OSError, TimeoutError):
            return 0, None
        try:
            return status, json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return status, None

    def get(path):
        return send(urllib.request.Request(rest_url + path, headers=headers))

    def post(query, variables):
        payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
        request = urllib.request.Request(
            graphql_url, data=payload, headers=dict(headers, **{"Content-Type": "application/json"}), method="POST"
        )
        return send(request)

    return get, post


class Client:
    def __init__(self, get, post, repository):
        self._get = get
        self._post = post
        self.repository = repository

    def rest(self, path):
        status, body = self._get(path)
        if status != 200 or body is None:
            raise ApiError(path.split("?")[0])
        return body

    def rest_object(self, path):
        body = self.rest(path)
        if not isinstance(body, dict):
            raise ApiError(path.split("?")[0])
        return body

    def rest_list(self, path):
        """Read every page of a list route; a 50th page that is still full is an error."""
        items = []
        for page in range(1, MAX_PAGES + 1):
            body = self.rest(f"{path}?per_page={PAGE_SIZE}&page={page}")
            if not isinstance(body, list) or not all(isinstance(item, dict) for item in body):
                raise ApiError(path)
            items.extend(body)
            if len(body) < PAGE_SIZE:
                return items
        raise ApiError(path)

    def graphql(self, query, variables):
        status, body = self._post(query, variables)
        if status != 200 or not isinstance(body, dict) or body.get("errors") or not isinstance(body.get("data"), dict):
            raise ApiError("graphql")
        return body["data"]

    def review_threads(self, number):
        """Map the node ID of each thread's first comment to the thread's isResolved."""
        owner, name = self.repository.split("/", 1)
        resolved = {}
        cursor = None
        for _ in range(MAX_PAGES):
            data = self.graphql(THREADS_QUERY, {"owner": owner, "name": name, "number": number, "cursor": cursor})
            try:
                threads = data["repository"]["pullRequest"]["reviewThreads"]
                for thread in threads["nodes"]:
                    comments = thread["comments"]["nodes"]
                    if comments:
                        resolved[comments[0]["id"]] = thread["isResolved"] is True
                page = threads["pageInfo"]
                if page["hasNextPage"] is not True:
                    return resolved
                cursor = page["endCursor"]
            except (KeyError, TypeError):
                raise ApiError("graphql")
        raise ApiError("graphql")

    def edited_by_other(self, node_id):
        """Return True when the comment was edited by anyone but the Codex app, or its node or edit history is missing.

        A failed request or a GraphQL errors array raises ApiError instead.
        """
        cursor = None
        edit_count = 0
        last_edited = None
        for _ in range(MAX_PAGES):
            data = self.graphql(EDITS_QUERY, {"id": node_id, "cursor": cursor})
            node = data.get("node")
            if not isinstance(node, dict) or "userContentEdits" not in node:
                return True
            try:
                last_edited = node["lastEditedAt"]
                edits = node["userContentEdits"]
                if edits is None:
                    return True
                for edit in edits["nodes"]:
                    edit_count += 1
                    editor = edit["editor"]
                    if (
                        not isinstance(editor, dict)
                        or editor.get("__typename") != CODEX_TYPE
                        or editor.get("databaseId") != CODEX_ID
                    ):
                        return True
                page = edits["pageInfo"]
                if page["hasNextPage"] is not True:
                    return last_edited is not None and edit_count == 0
                cursor = page["endCursor"]
            except (KeyError, TypeError):
                return True
        raise ApiError("graphql")


def is_codex(item):
    user = item.get("user")
    return isinstance(user, dict) and user.get("id") == CODEX_ID and user.get("type") == CODEX_TYPE


def parse_state(body):
    """Return the state marker's text, or None when the body has no marker line."""
    for line in str(body or "").splitlines():
        if line.startswith(STATE_START) and line.endswith(STATE_END) and len(line) >= len(STATE_START) + len(STATE_END):
            return line[len(STATE_START):-len(STATE_END)]
    return None


def well_formed(state):
    if not isinstance(state, dict):
        return False
    for key in ("code_review", "security_review"):
        review = state.get(key)
        if not isinstance(review, dict):
            return False
        if not isinstance(review.get("commit_sha"), str) or not isinstance(review.get("status"), str):
            return False
    return True


def bind(client, mode, env, event, result):
    """Return (number, head) as far as they are known; None means unknown."""
    if mode == "report":
        return event["number"], event["head"]
    commit = client.rest_object(f"/repos/{client.repository}/commits/{env['GITHUB_SHA']}")
    parents = commit.get("parents")
    if not isinstance(parents, list) or len(parents) != 2:
        result.fail("binding-parents", "the merge-group commit does not have exactly 2 parents")
        return None, None
    head = parents[1].get("sha") if isinstance(parents[1], dict) else None
    if not isinstance(head, str) or not SHA.fullmatch(head):
        raise ApiError(f"/repos/{client.repository}/commits/{env['GITHUB_SHA']}")
    pulls = client.rest_list(f"/repos/{client.repository}/commits/{head}/pulls")
    matches = [
        pull
        for pull in pulls
        if pull.get("state") == "open"
        and isinstance(pull.get("head"), dict)
        and pull["head"].get("sha") == head
        and isinstance(pull.get("base"), dict)
        and pull["base"].get("ref") == "main"
    ]
    if len(matches) != 1 or not isinstance(matches[0].get("number"), int):
        result.fail("binding-pull-request", "the head is not the head of exactly one open pull request on main")
        return None, head
    return matches[0]["number"], head


def check(client, mode, env, event, result, known):
    """Run R1 to R17. `known` receives the number and head as soon as they are known."""
    number, head = bind(client, mode, env, event, result)
    known["head"] = head
    known["number"] = number
    if number is None or head is None:
        return
    repository = client.repository

    comments = client.rest_list(f"/repos/{repository}/issues/{number}/comments")
    summaries = [c for c in comments if is_codex(c) and parse_state(c.get("body")) is not None]
    state = None
    if not summaries:
        result.fail("summary-missing", "no Codex summary comment with a review state line")
    elif len(summaries) > 1:
        result.fail("summary-ambiguous", "more than one Codex summary comment: " + ids(summaries))
    else:
        try:
            parsed = json.loads(parse_state(summaries[0].get("body")))
        except ValueError:
            parsed = None
        if well_formed(parsed):
            state = parsed
        else:
            result.fail("summary-malformed", "the state line of comment %s is not the expected JSON" % summaries[0].get("id"))

    if state is not None:
        for key, name, label in (
            ("code_review", "code-review-not-on-head", "code"),
            ("security_review", "security-review-not-on-head", "security"),
        ):
            review = state[key]
            if not (review["commit_sha"] == head and review["status"] == "completed"):
                result.fail(name, f"{label} review state is {review['status']} on {review['commit_sha']}")

    review_comments = client.rest_list(f"/repos/{repository}/pulls/{number}/comments")
    findings = [c for c in review_comments if is_codex(c) and c.get("in_reply_to_id") is None]
    reviews = client.rest_list(f"/repos/{repository}/pulls/{number}/reviews")
    security_reviews = {
        r.get("id") for r in reviews if is_codex(r) and SECURITY_REVIEW_TEXT in str(r.get("body") or "")
    }
    codex_reviews = {r.get("id"): r for r in reviews if is_codex(r)}

    def is_security(finding):
        return SECURITY_MARKER in str(finding.get("body") or "") or finding.get("pull_request_review_id") in security_reviews

    def priority(finding):
        match = BADGE.search(str(finding.get("body") or ""))
        return int(match.group(1)) if match else None

    unclassified = [f for f in findings if priority(f) is None]
    if unclassified:
        result.fail("finding-unclassified", "no badge on comment " + ids(unclassified))
    raised = [f for f in findings if priority(f) in (0, 1)]
    if raised:
        result.fail("blocking-finding-raised", "P0 or P1 comment " + ids(raised))

    security_low = [f for f in findings if is_security(f) and priority(f) in (2, 3)]
    if security_low:
        threads = client.review_threads(number)
        unresolved = [
            f
            for f in security_low
            if not (threads.get(f.get("node_id")) is True and f.get("original_commit_id") != head)
        ]
        if unresolved:
            result.fail("unresolved-blocking-finding", "unresolved security comment " + ids(unresolved))

    # R16: every Codex comment this gate reads must be untouched by anyone but Codex.
    to_check = list(summaries) + list(findings)
    seen_reviews = {f.get("pull_request_review_id") for f in findings}
    to_check += [codex_reviews[i] for i in sorted(seen_reviews, key=str) if i in codex_reviews]
    edited = [item for item in to_check if edited_by_other_item(client, item)]
    if edited:
        result.fail("comment-edited-by-other", "comment or review " + ids(edited))

    # R17: Codex says a review has findings, yet no finding of that kind exists.
    if state is not None:
        if state["code_review"].get("has_any_findings") is True and not [f for f in findings if not is_security(f)]:
            result.fail("finding-missing", "code review reports findings but none is present")
        if state["security_review"].get("has_any_findings") is True and not [f for f in findings if is_security(f)]:
            result.fail("finding-missing", "security review reports findings but none is present")


def edited_by_other_item(client, item):
    node_id = item.get("node_id")
    return not isinstance(node_id, str) or client.edited_by_other(node_id)


def ids(items):
    return ",".join(str(item.get("id")) for item in items)


def read_event(env, mode):
    if mode != "report":
        return None
    try:
        with open(env["GITHUB_EVENT_PATH"], encoding="utf-8") as handle:
            pull = json.load(handle)["pull_request"]
        number, head = pull["number"], pull["head"]["sha"]
    except (OSError, ValueError, KeyError, TypeError):
        raise UsageError("the pull_request event file has no number and head sha")
    if not isinstance(number, int) or not isinstance(head, str) or not SHA.fullmatch(head):
        raise UsageError("the pull_request event file has no number and head sha")
    return {"number": number, "head": head}


def run(env, get, post, out):
    """Return the exit status; print every line through `out`."""
    name = env.get("GITHUB_EVENT_NAME")
    mode = {"merge_group": "enforce", "pull_request": "report"}.get(name)
    try:
        if mode is None:
            raise UsageError(f"unsupported event {name!r}")
        for key in ("GITHUB_EVENT_PATH", "GITHUB_REPOSITORY", "GITHUB_SHA", "GH_TOKEN"):
            if not env.get(key):
                raise UsageError(f"{key} is not set")
        event = read_event(env, mode)
    except UsageError as error:
        out(f"{PREFIX}usage {error}")
        return 2

    result = Result()
    known = {"number": None, "head": None}
    client = Client(get, post, env["GITHUB_REPOSITORY"])
    try:
        check(client, mode, env, event, result, known)
    except ApiError as error:
        result.fail("api-error", str(error))

    label = "REPORT " if mode == "report" else ""
    number = "unknown" if known["number"] is None else str(known["number"])
    head = "unknown" if known["head"] is None else known["head"]
    if result.failures:
        lines = [f"{PREFIX}{label}FAIL pr={number} head={head} failures={','.join(result.names())}"]
        lines += [f"{PREFIX}detail {n}: {'; '.join(result.failures[n])}" for n in result.names()]
    else:
        lines = [f"{PREFIX}{label}PASS pr={number} head={head}"]
    for line in lines:
        out(line)
    summary_path = env.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as handle:
            handle.write(lines[0] + "\n")
    return 1 if result.failures and mode == "enforce" else 0


def main():
    env = dict(os.environ)
    get = post = None
    if env.get("GH_TOKEN"):
        get, post = make_transport(env)
    return run(env, get, post, print)


if __name__ == "__main__":
    sys.exit(main())
