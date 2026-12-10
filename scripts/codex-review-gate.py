#!/usr/bin/env python3
"""Fail a merge-group commit whose pull request head lacks a clean Codex review.

The `Codex review gate` job of .github/workflows/dotnet-verification.yml runs
this script. In enforce mode (event `merge_group`) it binds the merge-group
commit to the pull request head, then checks that Codex's code and security
reviews completed on that head and that no blocking Codex finding stands. A
review counts as completed on the head when Codex's state line says so, or,
when the line is stale, when Codex posted a receipt for the head after the
summary comment last changed (issue 761). A
P0 or P1 finding blocks only while Codex's own later review of the head has not
cleared it: the session answers it, requests a new review, and a receipt that
Codex posts afterwards clears it. A repeat of a finding after a pushback, a
fourth reviewed commit with a P0 or P1, and a Codex state line that still
reports unresolved findings fail the gate. Every Codex security finding blocks
until its thread is resolved on a later commit. In report mode (event
`pull_request`) it prints the same result and always exits 0.

It writes nothing to GitHub and uses only the Python standard library. Every
unreadable, missing, ambiguous or unexpected input is a failure, never a pass.

After the detail lines of a failure, or after a usage line, it names the rule
each failure name breaks and its fix: two lines per distinct name, "rule <name>:
<file> "<section>" <item>" and "fix <name>: <text>" (issue 826, plan section 3).
The step summary still gets only the first line.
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
RECEIPT_MARKER = "<!-- codex-review-receipt:v1 -->"
REVIEWED_COMMIT = re.compile(r"^\*\*Reviewed commit:\*\* `([0-9a-f]{7,40})`\s*$")
FIX_REPLY = re.compile(r"^Fixed in `([0-9a-f]{7,40})`")
REVIEW_REQUESTS = ("@codex review", "@codex security review")
TRUSTED_ASSOCIATIONS = ("OWNER", "MEMBER", "COLLABORATOR")
TIME = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", re.ASCII)
FIX_ROUND_LIMIT = 3
BADGE = re.compile(r"!\[P([0-3]) Badge\]")
SHA = re.compile(r"[0-9a-f]{40}")
PAGE_SIZE = 100
MAX_PAGES = 50

# Where each failure name's rule lives, and what fixes it. The rule pointer test in
# scripts/tests/test_gate_route.py checks that every named section exists.
OPS_FIX = ('not caused by the change; rerun the check, and if it fails again hand off to Hari '
           'under AGENTS.md GOVERNANCE "Handoffs" with this output')
_ESCALATION = ("docs/agents/factory-implementation.md", "Escalation", "item 2")
_RULE_10 = ("docs/agents/pull-requests.md", "Rules", "rule 10")
_HAND_OFF = "hand off to Hari as the last paragraph of rule 10 sets"
RULE_POINTERS = {
    "binding-parents": _ESCALATION + (OPS_FIX,),
    "binding-pull-request": _ESCALATION + ("make sure exactly one open pull request into main has this head commit, "
                                           "then rerun",),
    "api-error": _ESCALATION + (OPS_FIX,),
    "summary-missing": _ESCALATION + ("request a Codex review of the head with a comment that is exactly @codex "
                                      "review, and rerun after Codex posts its summary",),
    "summary-ambiguous": _ESCALATION + (OPS_FIX,),
    "summary-malformed": _ESCALATION + (OPS_FIX,),
    "comment-edited-by-other": _ESCALATION + (OPS_FIX,),
    "code-review-not-on-head": _ESCALATION + ("request a Codex review of the head with a comment that is exactly "
                                              "@codex review, and wait until it completes on this head",),
    "security-review-not-on-head": _ESCALATION + ("request a Codex security review of the head with a comment that "
                                                  "is exactly @codex security review, and wait until it completes "
                                                  "on this head",),
    "finding-missing": _ESCALATION + (OPS_FIX,),
    "finding-unclassified": _ESCALATION + (OPS_FIX,),
    "blocking-finding-raised": _RULE_10 + ("fix the finding, or answer it starting with Not valid: and the evidence; "
                                           "reply in its thread (a fix reply starts with Fixed in and the fixing "
                                           "commit), resolve the thread, and request @codex review of the head",),
    "blocking-finding-repeated": _RULE_10 + ("this pull request cannot clear Codex review while the pushback reply "
                                             "stands; " + _HAND_OFF,),
    "fix-rounds-exceeded": _RULE_10 + ("this pull request cannot clear Codex review; " + _HAND_OFF,),
    "codex-reports-unresolved": _RULE_10 + ("this pull request cannot clear Codex review; " + _HAND_OFF,),
    "unresolved-blocking-finding": _ESCALATION + ("fix the security finding, resolve its thread, and push a later "
                                                  "commit",),
    "usage": _ESCALATION + ("run the script only on pull_request or merge_group events with GITHUB_EVENT_PATH, "
                            "GITHUB_REPOSITORY, GITHUB_SHA and GH_TOKEN set",),
}


def pointer_lines(names):
    """Two lines per distinct name, in order of first appearance; none for an unknown name."""
    lines = []
    for name in dict.fromkeys(names):
        if name in RULE_POINTERS:
            path, heading, qualifier, fix = RULE_POINTERS[name]
            lines.append(f'{PREFIX}rule {name}: {path} "{heading}"' + (f" {qualifier}" if qualifier else ""))
            lines.append(f"{PREFIX}fix {name}: {fix}")
    return lines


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
    "blocking-finding-repeated",
    "fix-rounds-exceeded",
    "codex-reports-unresolved",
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
        self._edited = {}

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

    def edited_at_all(self, node_id):
        """Return True when a comment of a trusted account was edited, or its node is missing.

        A comment is edited when its GraphQL object has `lastEditedAt` set. A failed request or a
        GraphQL errors array raises ApiError instead.
        """
        if not isinstance(node_id, str):
            return True
        if node_id not in self._edited:
            node = self.graphql(EDITS_QUERY, {"id": node_id, "cursor": None}).get("node")
            self._edited[node_id] = not isinstance(node, dict) or "lastEditedAt" not in node or node["lastEditedAt"] is not None
        return self._edited[node_id]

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


def valid_time(value):
    return isinstance(value, str) and TIME.fullmatch(value) is not None


def first_line(item):
    lines = str(item.get("body") or "").splitlines()
    return lines[0] if lines else ""


def is_trusted(item):
    return not is_codex(item) and item.get("author_association") in TRUSTED_ASSOCIATIONS


def receipts(comments, reviews):
    """R18: Codex items that say a review of a commit completed.

    Each receipt is (item, kind, time, matches, review_id) where matches(sha) says whether the receipt names that
    commit and review_id is the id of the review a review receipt is, or None for a comment receipt.
    """
    found = []
    for review in reviews:
        body = str(review.get("body") or "")
        if is_codex(review) and RECEIPT_MARKER in body and valid_time(review.get("submitted_at")):
            kind = "security" if SECURITY_REVIEW_TEXT in body else "code"
            found.append((review, kind, review["submitted_at"], lambda sha, r=review: r.get("commit_id") == sha, review.get("id")))
    for comment in comments:
        body = str(comment.get("body") or "")
        if not (is_codex(comment) and RECEIPT_MARKER in body and valid_time(comment.get("created_at"))):
            continue
        named = [m.group(1) for m in (REVIEWED_COMMIT.match(line) for line in body.splitlines()) if m]
        if len(named) != 1:
            continue
        kind = "security" if SECURITY_REVIEW_TEXT in body else "code"
        found.append((comment, kind, comment["created_at"], lambda sha, n=named[0]: sha.startswith(n), None))
    return found


def completion_receipts(found, kind, updated, head, shas):
    """R21 (b): the receipts of `kind` that show a review of the head completed after the summary last changed.

    A receipt counts when the summary has a valid `updated_at`, the receipt is strictly later, and it names the
    head and no other commit in the commits list. A summary without a valid `updated_at` never counts one.
    """
    if not valid_time(updated):
        return []
    return [
        entry
        for entry in found
        if entry[1] == kind
        and entry[2] > updated
        and entry[3](head)
        and not any(entry[3](sha) for sha in shas if sha != head)
    ]


def review_requests(client, comments):
    """R20: trusted, unedited issue comments that ask Codex for a review. Returns their creation times."""
    times = []
    for comment in comments:
        if (
            is_trusted(comment)
            and valid_time(comment.get("created_at"))
            and first_line(comment).strip() in REVIEW_REQUESTS
            and not client.edited_at_all(comment.get("node_id"))
        ):
            times.append(comment["created_at"])
    return times


def trusted_replies(review_comments, blocking):
    """R19: map each P0 or P1 finding's id to the trusted replies it has."""
    wanted = {f.get("id") for f in blocking}
    replies = {}
    for comment in review_comments:
        target = comment.get("in_reply_to_id")
        if target in wanted and is_trusted(comment) and valid_time(comment.get("created_at")):
            replies.setdefault(target, []).append(comment)
    return replies


def is_fix_reply(client, reply, finding, shas):
    """R19: a reply that names a later commit of the pull request, unedited, counts as a fix; any other is a pushback."""
    match = FIX_REPLY.match(first_line(reply))
    if not match:
        return False
    named = [i for i, sha in enumerate(shas) if sha.startswith(match.group(1))]
    if len(named) != 1 or finding.get("original_commit_id") not in shas:
        return False
    if named[0] <= shas.index(finding.get("original_commit_id")):
        return False
    return not client.edited_at_all(reply.get("node_id"))


def find_repeats(client, blocking, replies, kind_of, shas):
    """R9d: map the id of each repeated finding to the earlier findings it repeats."""
    repeats = {}
    for later in blocking:
        for earlier in blocking:
            if earlier is later or earlier.get("id") == later.get("id"):
                continue
            if not (valid_time(earlier.get("created_at")) and valid_time(later.get("created_at"))):
                continue
            path = earlier.get("path")
            if not (
                earlier["created_at"] < later["created_at"]
                and isinstance(path, str)
                and path == later.get("path")
                and kind_of(earlier) == kind_of(later)
            ):
                continue
            if any(
                reply["created_at"] < later["created_at"] and not is_fix_reply(client, reply, earlier, shas)
                for reply in replies.get(earlier.get("id"), [])
            ):
                repeats.setdefault(later.get("id"), []).append(earlier)
    return repeats


def clearing_receipts(finding, kind, head, replies, requests, found):
    """R9a: the receipts that clear a finding raised on the head."""
    if not valid_time(finding.get("created_at")):
        return []
    answered = [r["created_at"] for r in replies.get(finding.get("id"), [])]
    asked = [q for q in requests if any(q > answered_at for answered_at in answered)]
    return [
        item
        for item, receipt_kind, time, matches, review_id in found
        if receipt_kind == kind
        and matches(head)
        and not (review_id is not None and review_id == finding.get("pull_request_review_id"))
        and any(time > q for q in asked)
    ]


def fix_rounds(blocking):
    """R9e: the P0 or P1 findings of every round after the third, in the order the rounds began."""
    rounds = {}
    for finding in blocking:
        rounds.setdefault(str(finding.get("original_commit_id")), []).append(finding)

    def began(commit):
        times = [f["created_at"] for f in rounds[commit] if valid_time(f.get("created_at"))]
        return (0, min(times), commit) if times else (1, "", commit)

    ordered = sorted(rounds, key=began)
    return [f for commit in ordered[FIX_ROUND_LIMIT:] for f in rounds[commit]]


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

    # R21 reads the reviews and the commits list before it records a not-on-head failure, so a failed read
    # is an api-error with no not-on-head failure beside it.
    reviews = client.rest_list(f"/repos/{repository}/pulls/{number}/reviews")
    shas = [str(c.get("sha")) for c in client.rest_list(f"/repos/{repository}/pulls/{number}/commits")]
    found = receipts(comments, reviews)
    completion = {}
    if state is not None:
        for key, name, label in (
            ("code_review", "code-review-not-on-head", "code"),
            ("security_review", "security-review-not-on-head", "security"),
        ):
            review = state[key]
            if review["commit_sha"] == head and review["status"] == "completed":
                continue
            later = completion_receipts(found, label, summaries[0].get("updated_at"), head, shas)
            if later:
                completion[label] = later
            else:
                result.fail(name, f"{label} review state is {review['status']} on {review['commit_sha']}")

    review_comments = client.rest_list(f"/repos/{repository}/pulls/{number}/comments")
    findings = [c for c in review_comments if is_codex(c) and c.get("in_reply_to_id") is None]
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
    kind_of = lambda f: "security" if is_security(f) else "code"
    blocking = [f for f in findings if priority(f) in (0, 1)]
    replies = trusted_replies(review_comments, blocking)
    requests = review_requests(client, comments)
    repeats = find_repeats(client, blocking, replies, kind_of, shas)
    clearing = []
    raised = []
    for f in blocking:
        if f.get("id") in repeats or f.get("original_commit_id") != head:
            continue
        cleared_by = clearing_receipts(f, kind_of(f), head, replies, requests, found)
        if cleared_by:
            clearing += cleared_by
        else:
            raised.append(f)
    if raised:
        result.fail("blocking-finding-raised", "P0 or P1 comment " + ids(raised))
    if repeats:
        for later in blocking:
            if later.get("id") in repeats:
                result.fail(
                    "blocking-finding-repeated",
                    "P0 or P1 comment %s repeats %s" % (later.get("id"), ids(repeats[later.get("id")])),
                )
    extra_rounds = fix_rounds(blocking)
    if extra_rounds:
        result.fail("fix-rounds-exceeded", "P0 or P1 comment " + ids(extra_rounds))
    if blocking and state is not None:
        unresolved_kinds = [
            label
            for key, label in (("code_review", "code"), ("security_review", "security"))
            if state[key]["commit_sha"] == head
            and state[key]["status"] == "completed"
            and state[key].get("has_unresolved_findings") is True
        ]
        if unresolved_kinds:
            result.fail("codex-reports-unresolved", "Codex reports unresolved findings: " + ",".join(unresolved_kinds))

    security_findings = [f for f in findings if is_security(f) and priority(f) in (0, 1, 2, 3)]
    if security_findings:
        threads = client.review_threads(number)
        unresolved = [
            f
            for f in security_findings
            if not (threads.get(f.get("node_id")) is True and f.get("original_commit_id") != head)
        ]
        if unresolved:
            result.fail("unresolved-blocking-finding", "unresolved security comment " + ids(unresolved))

    # R16: every Codex comment this gate reads must be untouched by anyone but Codex.
    to_check = list(summaries) + list(findings)
    seen_reviews = {f.get("pull_request_review_id") for f in findings}
    to_check += [codex_reviews[i] for i in sorted(seen_reviews, key=str) if i in codex_reviews]
    for item in clearing + [entry[0] for entries in completion.values() for entry in entries]:
        if not any(item is known for known in to_check):
            to_check.append(item)
    edited = [item for item in to_check if edited_by_other_item(client, item)]
    if edited:
        result.fail("comment-edited-by-other", "comment or review " + ids(edited))

    # R17: Codex says a review has findings, yet no finding of that kind exists.
    if state is not None:
        if state["code_review"].get("has_any_findings") is True and not [f for f in findings if not is_security(f)]:
            result.fail("finding-missing", "code review reports findings but none is present")
        if state["security_review"].get("has_any_findings") is True and not [f for f in findings if is_security(f)]:
            result.fail("finding-missing", "security review reports findings but none is present")

    # R22: a review counted only through a later receipt must have posted its findings under that receipt.
    for label in ("code", "security"):
        for entry in sorted((e for e in completion.get(label, []) if e[4] is not None), key=lambda e: e[4]):
            if not [f for f in findings if kind_of(f) == label and f.get("pull_request_review_id") == entry[4]]:
                result.fail("finding-missing", f"{label} review receipt {entry[4]} has no finding")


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
        for line in pointer_lines(["usage"]):
            out(line)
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
        lines += pointer_lines(result.names())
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
