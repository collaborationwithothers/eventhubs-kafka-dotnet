"""Exercise scripts/codex-review-gate.py against an in-memory fake of GitHub.

No test makes a network call. The fake serves the REST routes and the two
GraphQL queries the script uses, and every case starts from a clean pull request
and changes one thing.
"""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("codex_review_gate", REPO_ROOT / "scripts" / "codex-review-gate.py")
gate = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gate)

REPOSITORY = "collaborationwithothers/eventhubs-kafka-dotnet"
H = "1" * 40
E = "2" * 40
B = "3" * 40
M = "4" * 40
N = 7
CODEX = {"id": 199175422, "type": "Bot"}
OTHER_USER = {"id": 2, "type": "User"}
SECURITY = "<!-- codex-security-review-finding:v1 -->"
EDITOR_CODEX = {"__typename": "Bot", "login": "chatgpt-codex-connector", "databaseId": 199175422}
EDITOR_PERSON = {"__typename": "User", "login": "someone"}
EDITOR_OTHER_BOT = {"__typename": "Bot", "login": "other[bot]", "databaseId": 5}


def state(code_sha=H, code_status="completed", code_findings=False, security_sha=H, security_status="completed",
          security_findings=None, code_unresolved=False, security_unresolved=None):
    return {
        "code_review": {"commit_sha": code_sha, "has_any_findings": code_findings,
                        "has_unresolved_findings": code_unresolved, "status": code_status},
        "security_review": {"commit_sha": security_sha, "has_any_findings": security_findings,
                            "has_unresolved_findings": security_unresolved, "status": security_status},
    }


def summary(comment_id=1, user=CODEX, body=None, updated=None):
    if body is None:
        body = "Codex Review\n<!-- codex-review-state:v1 " + json.dumps(state()) + " -->\n"
    item = {"id": comment_id, "node_id": f"node-{comment_id}", "user": dict(user), "body": body}
    if updated is not None:
        item["updated_at"] = updated
    return item


def finding(comment_id, badge="P2", commit=H, security=False, review=None, user=CODEX, reply_to=None, body=None,
            created=None, path="scripts/a.py"):
    if body is None:
        body = ("![%s Badge] finding" % badge) if badge else "a comment with no badge"
        if security:
            body = SECURITY + "\n" + body
    item = {"id": comment_id, "node_id": f"node-{comment_id}", "user": dict(user), "body": body,
            "original_commit_id": commit, "in_reply_to_id": reply_to, "pull_request_review_id": review,
            "path": path}
    if created is not None:
        item["created_at"] = created
    return item


def review(review_id, body, user=CODEX, commit=None, submitted=None):
    item = {"id": review_id, "node_id": f"review-node-{review_id}", "user": dict(user), "body": body}
    if commit is not None:
        item["commit_id"] = commit
    if submitted is not None:
        item["submitted_at"] = submitted
    return item


def at(clock):
    """A valid time on the day of the cases, from `hh:mm` or `hh:mm:ss`."""
    return f"2026-12-05T{clock}:00Z" if len(clock) == 5 else f"2026-12-05T{clock}Z"


def reply(comment_id, to, body="Not valid: the approved plan sets this.", clock="10:15", association="MEMBER",
          user=OTHER_USER):
    return {"id": comment_id, "node_id": f"node-{comment_id}", "user": dict(user), "body": body,
            "author_association": association, "in_reply_to_id": to, "created_at": at(clock),
            "updated_at": at(clock), "original_commit_id": H}


def request(comment_id=960, body="@codex review\n\n---\nfooter", clock="10:20", association="MEMBER", user=OTHER_USER):
    return {"id": comment_id, "node_id": f"node-{comment_id}", "user": dict(user), "body": body,
            "author_association": association, "created_at": at(clock), "updated_at": at(clock)}


def codex_comment(comment_id, body, clock):
    return {"id": comment_id, "node_id": f"node-{comment_id}", "user": dict(CODEX), "body": body,
            "author_association": "NONE", "created_at": at(clock), "updated_at": at(clock)}


MARKER = "<!-- codex-review-receipt:v1 -->"
RC = MARKER + "\n\nCodex Review: Didn't find any major issues.\n\n**Reviewed commit:** `1111111111`\n"
RS = (MARKER + "\n\n### Codex Security Review\n\nSecurity review completed. No security issues were found in this "
      "pull request.\n\n**Reviewed commit:** `1111111111`\n")
RV = MARKER + "\n\n### Codex Review\n\n**Reviewed commit:** `1111111111`\n"
PB = "Not valid: the approved plan sets this."
F5, F6, F7 = "5" * 40, "6" * 40, "7" * 40
C1, C2, C3, C4 = "a" * 40, "b" * 40, "c" * 40, "d" * 40


class World:
    """The GitHub state one run sees."""

    def __init__(self):
        self.parents = [{"sha": B}, {"sha": H}]
        self.pulls = [{"number": N, "state": "open", "head": {"sha": H}, "base": {"ref": "main"}}]
        self.issue_comments = [summary()]
        self.review_comments = []
        self.reviews = []
        self.resolved = {}
        self.edits = {}
        self.missing_nodes = set()
        self.thread_filler = 0
        self.overrides = {}
        self.paged = {}
        self.calls = []
        self.thread_pages = 0
        self.commits = [H]
        self.graphql_errors = set()

    def resolve(self, comment_id, resolved=True):
        self.resolved[f"node-{comment_id}"] = resolved

    def edited(self, node_id, editors, last_edited="2026-12-05T00:00:00Z"):
        self.edits[node_id] = (last_edited, editors)

    def get(self, path):
        self.calls.append(path)
        route, _, query = path.partition("?")
        if route in self.overrides:
            return self.overrides[route]
        page = int(dict(part.split("=") for part in query.split("&")).get("page", "1")) if query else 1
        prefix = f"/repos/{REPOSITORY}"
        if route == f"{prefix}/commits/{M}":
            return 200, {"sha": M, "parents": self.parents}
        tables = {
            f"{prefix}/commits/{H}/pulls": self.pulls,
            f"{prefix}/issues/{N}/comments": self.issue_comments,
            f"{prefix}/pulls/{N}/comments": self.review_comments,
            f"{prefix}/pulls/{N}/reviews": self.reviews,
            f"{prefix}/pulls/{N}/commits": [{"sha": sha} for sha in self.commits],
        }
        if route in self.paged:
            return 200, self.paged[route](page)
        if route in tables:
            items = tables[route]
            return 200, items[(page - 1) * 100:page * 100]
        return 404, None

    def post(self, query, variables):
        if "reviewThreads" in query:
            self.thread_pages += 1
            threads = [{"isResolved": False, "comments": {"nodes": [{"id": f"filler-{i}"}]}}
                       for i in range(self.thread_filler)]
            threads += [{"isResolved": resolved, "comments": {"nodes": [{"id": node}]}}
                        for node, resolved in self.resolved.items()]
            cursor = variables.get("cursor")
            start = int(cursor) if cursor else 0
            chunk = threads[start:start + 100]
            more = start + 100 < len(threads)
            return 200, {"data": {"repository": {"pullRequest": {"reviewThreads": {
                "nodes": chunk, "pageInfo": {"hasNextPage": more, "endCursor": str(start + 100)}}}}}}
        node_id = variables["id"]
        if node_id in self.graphql_errors:
            return 200, {"errors": [{"message": "x"}], "data": {}}
        if node_id in self.missing_nodes:
            return 200, {"data": {"node": None}}
        last_edited, editors = self.edits.get(node_id, (None, []))
        cursor = variables.get("cursor")
        start = int(cursor) if cursor else 0
        chunk = editors[start:start + 100]
        more = start + 100 < len(editors)
        return 200, {"data": {"node": {"lastEditedAt": last_edited, "userContentEdits": {
            "nodes": [{"editor": editor} for editor in chunk],
            "pageInfo": {"hasNextPage": more, "endCursor": str(start + 100)}}}}}


# The rule pointer of each failure name, as the approved plan for issue 826 (section 3.3, with
# approval 7583856337 point 4) pins it.
ESCALATION = 'docs/agents/factory-implementation.md "Escalation" item 2'
RULE_10 = 'docs/agents/pull-requests.md "Rules" rule 10'
OPS_FIX = ('not caused by the change; rerun the check, and if it fails again hand off to Hari '
           'under AGENTS.md GOVERNANCE "Handoffs" with this output')
CANNOT_CLEAR = "this pull request cannot clear Codex review; hand off to Hari as the last paragraph of rule 10 sets"
POINTERS = {
    "binding-parents": (ESCALATION, OPS_FIX),
    "binding-pull-request": (ESCALATION, "make sure exactly one open pull request into main has this head commit, "
                                         "then rerun"),
    "api-error": (ESCALATION, OPS_FIX),
    "summary-missing": (ESCALATION, "request a Codex review of the head with a comment that is exactly @codex "
                                    "review, and rerun after Codex posts its summary"),
    "summary-ambiguous": (ESCALATION, OPS_FIX),
    "summary-malformed": (ESCALATION, OPS_FIX),
    "comment-edited-by-other": (ESCALATION, OPS_FIX),
    "code-review-not-on-head": (ESCALATION, "request a Codex review of the head with a comment that is exactly "
                                            "@codex review, and wait until it completes on this head"),
    "security-review-not-on-head": (ESCALATION, "request a Codex security review of the head with a comment that is "
                                                "exactly @codex security review, and wait until it completes on this "
                                                "head"),
    "finding-missing": (ESCALATION, OPS_FIX),
    "finding-unclassified": (ESCALATION, OPS_FIX),
    "blocking-finding-raised": (RULE_10, "fix the finding, or answer it starting with Not valid: and the evidence; "
                                         "reply in its thread (a fix reply starts with Fixed in and the fixing "
                                         "commit), resolve the thread, and request @codex review of the head"),
    "blocking-finding-repeated": (RULE_10, "this pull request cannot clear Codex review while the pushback reply "
                                           "stands; hand off to Hari as the last paragraph of rule 10 sets"),
    "fix-rounds-exceeded": (RULE_10, CANNOT_CLEAR),
    "codex-reports-unresolved": (RULE_10, CANNOT_CLEAR),
    "unresolved-blocking-finding": (ESCALATION, "fix the security finding, resolve its thread, and push a later "
                                                "commit"),
    "usage": (ESCALATION, "run the script only on pull_request or merge_group events with GITHUB_EVENT_PATH, "
                          "GITHUB_REPOSITORY, GITHUB_SHA and GH_TOKEN set"),
}


def pointers(names):
    """The two pointer lines of each distinct name, in order of first appearance."""
    lines = []
    for name in dict.fromkeys(names):
        rule, fix = POINTERS[name]
        lines += [f"codex-review-gate: rule {name}: {rule}", f"codex-review-gate: fix {name}: {fix}"]
    return lines


class GateTestCase(unittest.TestCase):
    def setUp(self):
        self.world = World()
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.scratch = Path(scratch.name)

    def environment(self, event="merge_group", **changes):
        event_file = self.scratch / "event.json"
        event_file.write_text(json.dumps({"pull_request": {"number": N, "head": {"sha": H}}}), encoding="utf-8")
        env = {"GITHUB_EVENT_NAME": event, "GITHUB_EVENT_PATH": str(event_file), "GITHUB_REPOSITORY": REPOSITORY,
               "GITHUB_SHA": M, "GH_TOKEN": "token"}
        env.update(changes)
        return {key: value for key, value in env.items() if value is not None}

    def run_gate(self, event="merge_group", **changes):
        lines = []
        code = gate.run(self.environment(event, **changes), self.world.get, self.world.post, lines.append)
        return code, lines

    def expect(self, failures, code=1, pr=str(N), head=H, event="merge_group", **changes):
        """Check the result line, and that the rule pointers of every failure name follow the detail lines."""
        actual_code, lines = self.run_gate(event, **changes)
        prefix = "REPORT " if event == "pull_request" else ""
        if failures:
            expected = f"codex-review-gate: {prefix}FAIL pr={pr} head={head} failures={failures}"
        else:
            expected = f"codex-review-gate: {prefix}PASS pr={pr} head={head}"
        self.assertEqual(expected, lines[0])
        self.assertEqual(code, actual_code)
        names = failures.split(",") if failures else []
        self.assertEqual(pointers(names), lines[1 + len(names):])
        return lines


class BindingTests(GateTestCase):
    def test_clean_head_passes(self):
        lines = self.expect("", code=0)
        self.assertEqual(1, len(lines))

    def test_parents_one(self):
        self.world.parents = [{"sha": B}]
        self.expect("binding-parents", pr="unknown", head="unknown")

    def test_parents_three(self):
        self.world.parents = [{"sha": B}, {"sha": H}, {"sha": E}]
        self.expect("binding-parents", pr="unknown", head="unknown")

    def test_no_pull_request(self):
        self.world.pulls = []
        self.expect("binding-pull-request", pr="unknown")

    def test_two_pull_requests(self):
        self.world.pulls = self.world.pulls + [{"number": 8, "state": "open", "head": {"sha": H}, "base": {"ref": "main"}}]
        self.expect("binding-pull-request", pr="unknown")

    def test_closed_pull_request(self):
        self.world.pulls[0]["state"] = "closed"
        self.expect("binding-pull-request", pr="unknown")

    def test_pull_request_head_differs(self):
        self.world.pulls[0]["head"]["sha"] = E
        self.expect("binding-pull-request", pr="unknown")

    def test_pull_request_other_base(self):
        self.world.pulls[0]["base"]["ref"] = "release"
        self.expect("binding-pull-request", pr="unknown")


class SummaryTests(GateTestCase):
    def state_comment(self, new_state, comment_id=1):
        return summary(comment_id, body="x\n<!-- codex-review-state:v1 " + json.dumps(new_state) + " -->\n")

    def test_summary_missing(self):
        self.world.issue_comments = []
        self.expect("summary-missing")

    def test_summary_impersonated(self):
        self.world.issue_comments = [summary(user={"id": 1, "type": "User"})]
        self.expect("summary-missing")

    def test_summary_wrong_type(self):
        self.world.issue_comments = [summary(user={"id": 199175422, "type": "User"})]
        self.expect("summary-missing")

    def test_summary_ambiguous(self):
        self.world.issue_comments = [summary(1), summary(2)]
        self.expect("summary-ambiguous")

    def test_summary_malformed_json(self):
        self.world.issue_comments = [summary(body='<!-- codex-review-state:v1 {"code_review": -->')]
        self.expect("summary-malformed")

    def test_summary_missing_key(self):
        broken = state()
        del broken["security_review"]
        self.world.issue_comments = [self.state_comment(broken)]
        self.expect("summary-malformed")

    def test_code_review_older_commit(self):
        self.world.issue_comments = [self.state_comment(state(code_sha=E))]
        self.expect("code-review-not-on-head")

    def test_code_review_short_sha(self):
        self.world.issue_comments = [self.state_comment(state(code_sha="1111111"))]
        self.expect("code-review-not-on-head")

    def test_code_review_in_progress(self):
        self.world.issue_comments = [self.state_comment(state(code_status="in_progress"))]
        self.expect("code-review-not-on-head")

    def test_security_review_older_commit(self):
        self.world.issue_comments = [self.state_comment(state(security_sha=E))]
        self.expect("security-review-not-on-head")

    def test_security_review_pending(self):
        self.world.issue_comments = [self.state_comment(state(security_status="pending"))]
        self.expect("security-review-not-on-head")

    def test_both_reviews_off_head(self):
        self.world.issue_comments = [self.state_comment(state(code_sha=E, security_sha=E))]
        self.expect("code-review-not-on-head,security-review-not-on-head")


class FindingTests(GateTestCase):
    def add(self, *items):
        self.world.review_comments.extend(items)

    def test_p1_on_head_unresolved(self):
        self.add(finding(101, "P1"))
        self.world.resolve(101, False)
        lines = self.expect("blocking-finding-raised")
        self.assertIn("101", lines[1])


    def test_pointer_block_after_details(self):
        self.add(finding(101, "P0"))
        self.world.resolve(101, False)
        target = self.scratch / "summary.md"
        code, lines = self.run_gate(GITHUB_STEP_SUMMARY=str(target))
        self.assertEqual(1, code)
        self.assertEqual(4, len(lines))
        self.assertEqual(lines[0] + "\n", target.read_text(encoding="utf-8"))
        self.assertIn("101", lines[1])
        self.assertEqual(pointers(["blocking-finding-raised"]), lines[2:])
        self.assertTrue(lines[2].endswith('docs/agents/pull-requests.md "Rules" rule 10'))

    def test_p1_on_head_resolved(self):
        self.add(finding(101, "P1"))
        self.world.resolve(101)
        self.expect("blocking-finding-raised")

    def test_p0_on_older_unresolved(self):
        self.add(finding(102, "P0", commit=E))
        self.world.resolve(102, False)
        self.expect("", code=0)

    def test_p1_on_older_resolved(self):
        self.add(finding(103, "P1", commit=E))
        self.world.resolve(103)
        self.expect("", code=0)

    def test_security_p1_on_older_resolved(self):
        self.add(finding(104, "P1", commit=E, security=True))
        self.world.resolve(104)
        self.expect("", code=0)

    def test_security_p1_on_head_unresolved(self):
        self.add(finding(105, "P1", security=True))
        self.world.resolve(105, False)
        self.expect("blocking-finding-raised,unresolved-blocking-finding")

    def test_security_p2_on_older_resolved(self):
        self.add(finding(115, "P2", commit=E, security=True))
        self.world.resolve(115)
        self.expect("", code=0)

    def test_security_p2_on_older_unresolved(self):
        self.add(finding(116, "P2", commit=E, security=True))
        self.world.resolve(116, False)
        lines = self.expect("unresolved-blocking-finding")
        self.assertIn("116", lines[1])

    def test_security_p2_on_head_resolved(self):
        self.add(finding(117, "P2", commit=H, security=True))
        self.world.resolve(117)
        self.expect("unresolved-blocking-finding")

    def test_security_by_review_body(self):
        self.world.reviews = [review(900, "### Codex Security Review")]
        self.add(finding(119, "P2", commit=E, review=900))
        self.world.resolve(119, False)
        lines = self.expect("unresolved-blocking-finding")
        self.assertIn("119", lines[1])

    def test_code_review_body_not_security(self):
        self.world.reviews = [review(901, "### Codex Review")]
        self.add(finding(120, "P2", commit=H, review=901))
        self.world.resolve(120, False)
        self.expect("", code=0)

    def test_security_review_body_other_author(self):
        self.world.reviews = [review(900, "### Codex Security Review", user=OTHER_USER)]
        self.add(finding(119, "P2", commit=E, review=900))
        self.world.resolve(119, False)
        self.expect("", code=0)

    def test_security_p3_on_older_unresolved(self):
        self.add(finding(118, "P3", commit=E, security=True))
        self.world.resolve(118, False)
        self.expect("unresolved-blocking-finding")

    def test_raised_and_unresolved_both(self):
        self.add(finding(101, "P1"), finding(116, "P2", commit=E, security=True))
        self.world.resolve(101, False)
        self.world.resolve(116, False)
        self.expect("blocking-finding-raised,unresolved-blocking-finding")

    def test_thread_not_found(self):
        self.add(finding(106, "P2", commit=E, security=True))
        self.expect("unresolved-blocking-finding")

    def test_p2_on_head_unresolved(self):
        self.add(finding(107, "P2"))
        self.world.resolve(107, False)
        self.expect("", code=0)

    def test_p3_on_head_unresolved(self):
        self.add(finding(108, "P3"))
        self.world.resolve(108, False)
        self.expect("", code=0)

    def test_first_badge_wins(self):
        self.add(finding(109, body="![P2 Badge] text ![P1 Badge]"))
        self.world.resolve(109, False)
        self.expect("", code=0)

    def test_unclassified_finding(self):
        self.add(finding(110, badge=None))
        lines = self.expect("finding-unclassified")
        self.assertIn("110", lines[1])

    def test_codex_reply_ignored(self):
        self.add(finding(101, "P2"), finding(111, badge=None, reply_to=101))
        self.expect("", code=0)

    def test_other_author_p1_ignored(self):
        self.add(finding(112, "P1", user=OTHER_USER))
        self.world.resolve(112, False)
        self.expect("", code=0)

    def test_findings_with_summary_missing(self):
        self.world.issue_comments = []
        self.add(finding(101, "P1"))
        self.expect("summary-missing,blocking-finding-raised")

    def test_comment_pagination(self):
        self.add(*[finding(1000 + i, "P2") for i in range(100)])
        self.add(finding(113, "P1"))
        self.world.resolve(113, False)
        lines = self.expect("blocking-finding-raised")
        self.assertIn("113", lines[1])
        self.assertNotIn("1000", lines[1])

    def test_thread_pagination(self):
        self.add(finding(115, "P2", commit=E, security=True))
        self.world.thread_filler = 100
        self.world.resolve(115)
        self.expect("", code=0)
        self.assertEqual(2, self.world.thread_pages)


class ClearingTests(GateTestCase):
    """R9a, R18, R19 and R20: a Codex receipt after the session's reply and request clears a finding."""

    def first_case(self):
        self.world.review_comments = [finding(101, "P1", review=900, created=at("10:00")), reply(201, 101)]
        self.world.reviews = [review(900, RV, commit=H, submitted=at("10:00"))]
        self.world.issue_comments = [summary(), request(), codex_comment(950, RC, "10:30")]

    def drop_comment(self, comment_id):
        self.world.issue_comments = [c for c in self.world.issue_comments if c["id"] != comment_id]

    def test_p1_on_head_cleared_by_comment_receipt(self):
        self.first_case()
        self.expect("", code=0)

    def test_receipt_without_reply(self):
        self.first_case()
        self.world.review_comments = [self.world.review_comments[0]]
        lines = self.expect("blocking-finding-raised")
        self.assertIn("101", lines[1])

    def test_receipt_without_request(self):
        self.first_case()
        self.drop_comment(960)
        self.expect("blocking-finding-raised")

    def test_request_before_reply(self):
        self.first_case()
        self.world.issue_comments[1] = request(clock="10:10")
        self.expect("blocking-finding-raised")

    def test_request_same_second_as_reply(self):
        self.first_case()
        self.world.issue_comments[1] = request(clock="10:15")
        self.expect("blocking-finding-raised")

    def test_receipt_same_second_as_request(self):
        self.first_case()
        self.world.issue_comments[2] = codex_comment(950, RC, "10:20")
        self.expect("blocking-finding-raised")

    def test_receipt_before_request(self):
        self.first_case()
        self.world.issue_comments[1] = request(clock="10:35")
        self.expect("blocking-finding-raised")

    def test_request_security_form(self):
        self.first_case()
        self.world.issue_comments[1] = request(body="@codex security review")
        self.expect("", code=0)

    def test_request_other_text(self):
        self.first_case()
        self.world.issue_comments[1] = request(body="please @codex review")
        self.expect("blocking-finding-raised")

    def test_request_untrusted(self):
        self.first_case()
        self.world.issue_comments[1] = request(association="NONE")
        self.expect("blocking-finding-raised")

    def test_request_edited(self):
        self.first_case()
        self.world.edited("node-960", [], last_edited=at("10:25"))
        self.expect("blocking-finding-raised")

    def test_request_updated_at_only(self):
        self.first_case()
        self.world.issue_comments[1]["updated_at"] = at("10:20:32")
        self.expect("", code=0)

    def test_request_node_missing(self):
        self.first_case()
        self.world.missing_nodes.add("node-960")
        self.expect("blocking-finding-raised")

    def test_request_edit_read_error(self):
        self.first_case()
        self.world.graphql_errors.add("node-960")
        self.expect("api-error")

    def test_reply_untrusted(self):
        self.first_case()
        self.world.review_comments[1] = reply(201, 101, association="NONE")
        self.expect("blocking-finding-raised")

    def test_reply_by_codex(self):
        self.first_case()
        self.world.review_comments[1] = reply(201, 101, user=CODEX)
        self.expect("blocking-finding-raised")

    def test_reply_owner(self):
        self.first_case()
        self.world.review_comments[1] = reply(201, 101, association="OWNER")
        self.expect("", code=0)

    def test_reply_collaborator(self):
        self.first_case()
        self.world.review_comments[1] = reply(201, 101, association="COLLABORATOR")
        self.expect("", code=0)

    def test_reply_bad_time(self):
        self.first_case()
        self.world.review_comments[1]["created_at"] = "2026-12-05 10:15:00"
        self.expect("blocking-finding-raised")

    def test_own_review_not_clearing(self):
        self.first_case()
        self.drop_comment(950)
        self.world.reviews = [review(900, RV, commit=H, submitted=at("10:40"))]
        self.expect("blocking-finding-raised")

    def test_receipt_other_commit(self):
        self.first_case()
        self.world.issue_comments[2] = codex_comment(950, RC.replace("1111111111", "2222222222"), "10:30")
        self.expect("blocking-finding-raised")

    def test_receipt_prefix_seven(self):
        self.first_case()
        self.world.issue_comments[2] = codex_comment(950, RC.replace("1111111111", "1111111"), "10:30")
        self.expect("", code=0)

    def test_receipt_prefix_six(self):
        self.first_case()
        self.world.issue_comments[2] = codex_comment(950, RC.replace("1111111111", "111111"), "10:30")
        self.expect("blocking-finding-raised")

    def test_receipt_other_kind(self):
        self.first_case()
        self.world.issue_comments[2] = codex_comment(950, RS, "10:30")
        self.expect("blocking-finding-raised")

    def test_receipt_other_author(self):
        self.first_case()
        self.world.issue_comments[2]["user"] = dict(OTHER_USER)
        self.expect("blocking-finding-raised")

    def test_receipt_without_marker(self):
        self.first_case()
        self.world.issue_comments[2] = codex_comment(950, RC.split("\n", 1)[1], "10:30")
        self.expect("blocking-finding-raised")

    def test_receipt_bad_time(self):
        self.first_case()
        self.world.issue_comments[2]["created_at"] = "2026-12-05 10:30:00"
        self.expect("blocking-finding-raised")

    def test_finding_without_created_at(self):
        self.first_case()
        del self.world.review_comments[0]["created_at"]
        self.expect("blocking-finding-raised")

    def review_receipt_case(self, **changes):
        self.first_case()
        self.drop_comment(950)
        self.world.reviews.append(review(902, changes.pop("body", RV), commit=changes.pop("commit", H),
                                         submitted=changes.pop("submitted", at("10:30")), **changes))
        self.world.review_comments.append(finding(130, "P2", review=902, created=at("10:30")))

    def test_cleared_by_later_review_receipt(self):
        self.review_receipt_case()
        self.expect("", code=0)

    def test_review_receipt_older_commit(self):
        self.review_receipt_case(commit=E)
        self.expect("blocking-finding-raised")

    def test_review_receipt_no_submitted_at(self):
        self.review_receipt_case(submitted=None)
        self.expect("blocking-finding-raised")

    def test_review_receipt_bad_submitted_at(self):
        self.review_receipt_case(submitted="2026-12-05 10:30:00")
        self.expect("blocking-finding-raised")

    def test_review_receipt_other_author(self):
        self.review_receipt_case(user=OTHER_USER)
        self.expect("blocking-finding-raised")

    def test_review_receipt_other_kind(self):
        self.review_receipt_case(body=RV.replace("### Codex Review", "### Codex Security Review"))
        self.expect("blocking-finding-raised,unresolved-blocking-finding")

    def test_security_p1_cleared_on_head_still_unresolved(self):
        self.world.review_comments = [finding(105, "P1", security=True, created=at("10:00")), reply(202, 105)]
        self.world.resolve(105)
        self.world.issue_comments = [summary(), request(), codex_comment(951, RS, "10:30")]
        self.expect("unresolved-blocking-finding")

    def test_security_p1_older_unresolved(self):
        self.world.review_comments = [finding(106, "P1", commit=E, security=True)]
        self.world.resolve(106, False)
        self.expect("unresolved-blocking-finding")

    def test_edited_receipt(self):
        self.first_case()
        self.world.edited("node-950", [EDITOR_PERSON])
        self.expect("comment-edited-by-other")


class RepeatTests(GateTestCase):
    """R9d and R19: a finding raised again after a pushback goes to Hari."""

    def repeat_case(self, commits=None):
        self.world.review_comments = [
            finding(101, "P1", commit=E, review=901, created=at("09:00")), reply(201, 101, clock="09:30"),
            finding(131, "P1", review=902, created=at("10:00")),
        ]
        self.world.commits = commits or [E, H]

    def clear_131(self):
        self.world.review_comments.append(reply(203, 131))
        self.world.issue_comments += [request(), codex_comment(950, RC, "10:30")]

    def test_repeat_same_path(self):
        self.repeat_case()
        lines = self.expect("blocking-finding-repeated")
        self.assertIn("131", lines[1])
        self.assertIn("101", lines[1])

    def test_repeat_cleared_still_fails(self):
        self.repeat_case()
        self.clear_131()
        self.expect("blocking-finding-repeated")

    def test_repeat_on_older_commit(self):
        self.repeat_case()
        self.world.review_comments[2]["original_commit_id"] = E
        self.expect("blocking-finding-repeated")

    def test_repeat_needs_reply(self):
        self.repeat_case()
        del self.world.review_comments[1]
        self.expect("blocking-finding-raised")

    def test_repeat_reply_after_finding(self):
        self.repeat_case()
        self.world.review_comments[1] = reply(201, 101, clock="10:05")
        self.expect("blocking-finding-raised")

    def test_repeat_reply_same_second(self):
        self.repeat_case()
        self.world.review_comments[1] = reply(201, 101, clock="10:00")
        self.expect("blocking-finding-raised")

    def test_repeat_reply_bad_time(self):
        self.repeat_case()
        self.world.review_comments[1]["created_at"] = "2026-12-05 09:30:00"
        self.expect("blocking-finding-raised")

    def test_repeat_earlier_finding_bad_time(self):
        self.repeat_case()
        self.world.review_comments[0]["created_at"] = "2026-12-05 09:00:00"
        self.expect("blocking-finding-raised")

    def test_repeat_untrusted_reply(self):
        self.repeat_case()
        self.world.review_comments[1] = reply(201, 101, clock="09:30", association="NONE")
        self.expect("blocking-finding-raised")

    def test_repeat_owner_reply(self):
        self.repeat_case()
        self.world.review_comments[1] = reply(201, 101, clock="09:30", association="OWNER")
        self.expect("blocking-finding-repeated")

    def test_repeat_collaborator_reply(self):
        self.repeat_case()
        self.world.review_comments[1] = reply(201, 101, clock="09:30", association="COLLABORATOR")
        self.expect("blocking-finding-repeated")

    def test_repeat_same_second_findings(self):
        self.repeat_case()
        self.world.review_comments[0]["created_at"] = at("10:00")
        self.world.review_comments[1] = reply(201, 101, clock="09:30")
        self.expect("blocking-finding-raised")

    def test_repeat_other_path(self):
        self.repeat_case()
        self.world.review_comments[2]["path"] = "scripts/b.py"
        self.expect("blocking-finding-raised")

    def test_repeat_other_kind(self):
        self.repeat_case()
        self.world.review_comments[0]["body"] = SECURITY + "\n" + self.world.review_comments[0]["body"]
        self.world.resolve(101)
        self.expect("blocking-finding-raised")

    def test_repeat_and_new(self):
        self.repeat_case()
        self.world.review_comments.append(finding(132, "P1", review=902, created=at("10:00"), path="scripts/c.py"))
        self.expect("blocking-finding-raised,blocking-finding-repeated")

    def fix_case(self, body="Fixed in `5555555`.", commits=None):
        self.repeat_case(commits or [E, F5, H])
        self.world.review_comments[1] = reply(201, 101, body=body, clock="09:30")

    def test_after_fix_is_round(self):
        self.fix_case()
        self.expect("blocking-finding-raised")

    def test_after_fix_cleared(self):
        self.fix_case()
        self.world.review_comments.append(reply(203, 131))
        self.world.issue_comments += [request(), codex_comment(950, RC, "10:30")]
        self.expect("", code=0)

    def test_fix_reply_unknown_commit(self):
        self.fix_case(commits=[E, H])
        self.expect("blocking-finding-repeated")

    def test_fix_reply_names_finding_commit(self):
        self.fix_case(body="Fixed in `2222222`.", commits=[E, H])
        self.expect("blocking-finding-repeated")

    def test_fix_reply_ambiguous_prefix(self):
        self.fix_case(commits=[E, "5555555a" + "0" * 32, "5555555b" + "0" * 32, H])
        self.expect("blocking-finding-repeated")

    def test_fix_reply_not_first_line(self):
        self.fix_case(body="Thanks.\nFixed in `5555555`.")
        self.expect("blocking-finding-repeated")

    def test_fix_reply_commit_before_finding(self):
        self.fix_case(commits=[F5, E, H])
        self.expect("blocking-finding-repeated")

    def test_fix_reply_finding_commit_not_listed(self):
        self.fix_case(commits=[F5, H])
        self.expect("blocking-finding-repeated")

    def test_fix_reply_edited(self):
        self.fix_case()
        self.world.edited("node-201", [], last_edited=at("09:45"))
        self.expect("blocking-finding-repeated")

    def test_fix_reply_updated_at_only(self):
        self.fix_case()
        self.world.review_comments[1]["updated_at"] = at("09:30:01")
        self.expect("blocking-finding-raised")

    def test_fix_reply_node_missing(self):
        self.fix_case()
        self.world.missing_nodes.add("node-201")
        self.expect("blocking-finding-repeated")

    def test_fix_reply_edit_read_error(self):
        self.fix_case()
        self.world.graphql_errors.add("node-201")
        self.expect("api-error")

    def test_fix_and_pushback_replies(self):
        self.fix_case()
        self.world.review_comments.append(reply(204, 101, clock="09:40"))
        self.expect("blocking-finding-repeated")

    def test_commits_list_http_500(self):
        self.fix_case()
        self.world.overrides[f"/repos/{REPOSITORY}/pulls/{N}/commits"] = (500, None)
        self.expect("api-error")


class FixRoundTests(GateTestCase):
    """R9e: more than three reviewed commits with a P0 or P1 go to Hari."""

    FXH = "Fixed in `1111111`."

    def rounds(self, *specs):
        """Each spec is (finding id, commit, review id, clock or None, path, fix reply body)."""
        self.world.commits = [C1, F5, C2, F6, C3, F7, C4, H]
        for finding_id, commit, review_id, clock, path, body in specs:
            self.world.review_comments.append(
                finding(finding_id, "P1", commit=commit, review=review_id, created=at(clock) if clock else None,
                        path=path))
            self.world.review_comments.append(reply(finding_id + 1000, finding_id, body=body, clock="09:05"))

    def three(self):
        return [(141, C1, 911, "09:00", "scripts/a.py", "Fixed in `5555555`."),
                (142, C2, 912, "09:10", "scripts/b.py", "Fixed in `6666666`."),
                (143, C3, 913, "09:20", "scripts/c.py", "Fixed in `7777777`.")]

    def test_three_rounds_pass(self):
        self.rounds(*self.three())
        self.expect("", code=0)

    def test_fourth_round_fails(self):
        self.rounds(*self.three(), (144, C4, 914, "09:30", "scripts/d.py", self.FXH))
        lines = self.expect("fix-rounds-exceeded")
        self.assertIn("144", lines[1])

    def test_fourth_round_on_head_cleared_still_fails(self):
        self.rounds(*self.three(), (144, H, 914, "09:30", "scripts/d.py", PB))
        self.world.review_comments.append(reply(205, 144, clock="09:35"))
        self.world.issue_comments += [request(clock="09:40"), codex_comment(950, RC, "09:50")]
        self.expect("fix-rounds-exceeded")

    def test_one_commit_many_reviews_is_one_round(self):
        self.rounds(*[(141 + i, C1, 911 + i, None, f"scripts/{name}.py", "Fixed in `5555555`.")
                      for i, name in enumerate("abcd")])
        self.expect("", code=0)

    def test_code_and_security_same_commit_one_round(self):
        self.rounds(*self.three())
        self.world.review_comments.append(finding(146, "P1", commit=C3, security=True, review=916, path="scripts/e.py"))
        self.world.resolve(146)
        self.expect("", code=0)

    def test_p2_commits_not_rounds(self):
        self.rounds(*self.three())
        self.world.review_comments.append(finding(145, "P2", commit=C4, review=915))
        self.expect("", code=0)

    def test_rounds_one_review_four_commits(self):
        self.rounds((141, C1, 911, None, "scripts/a.py", "Fixed in `5555555`."),
                    (142, C2, 911, None, "scripts/b.py", "Fixed in `6666666`."),
                    (143, C3, 911, None, "scripts/c.py", "Fixed in `7777777`."),
                    (144, C4, 911, None, "scripts/d.py", self.FXH))
        self.expect("fix-rounds-exceeded")

    def test_round_without_time_ordered_last(self):
        self.rounds((140, C4, 910, None, "scripts/e.py", self.FXH), *self.three())
        lines = self.expect("fix-rounds-exceeded")
        self.assertIn("140", lines[1])
        for other in ("141", "142", "143"):
            self.assertNotIn(other, lines[1])


class UnresolvedReportTests(GateTestCase):
    """R9c: Codex's own state line still reports unresolved findings."""

    def setUp(self):
        super().setUp()
        self.world.review_comments = [finding(103, "P1", commit=E)]
        self.world.resolve(103)

    def set_state(self, **changes):
        self.world.issue_comments = [summary(body="x\n<!-- codex-review-state:v1 " + json.dumps(state(**changes))
                                             + " -->\n")]

    def set_raw(self, new_state):
        self.world.issue_comments = [summary(body="x\n<!-- codex-review-state:v1 " + json.dumps(new_state) + " -->\n")]

    def test_codex_reports_unresolved_code(self):
        self.set_state(code_unresolved=True)
        lines = self.expect("codex-reports-unresolved")
        self.assertIn("code", lines[1])

    def test_codex_reports_unresolved_security(self):
        self.set_state(security_unresolved=True)
        lines = self.expect("codex-reports-unresolved")
        self.assertIn("security", lines[1])

    def test_unresolved_without_p0_p1(self):
        self.world.review_comments = [finding(107, "P2")]
        self.set_state(code_unresolved=True)
        self.expect("", code=0)

    def test_unresolved_off_head_no_claim(self):
        self.set_state(code_sha=E, code_unresolved=True)
        self.expect("code-review-not-on-head")

    def test_unresolved_false_no_claim(self):
        self.set_state(code_unresolved=False, security_unresolved=False)
        self.expect("", code=0)

    def test_unresolved_null_no_claim(self):
        self.set_state(code_unresolved=None, security_unresolved=None)
        self.expect("", code=0)

    def test_unresolved_absent_no_claim(self):
        absent = state()
        del absent["code_review"]["has_unresolved_findings"]
        del absent["security_review"]["has_unresolved_findings"]
        self.set_raw(absent)
        self.expect("", code=0)

    def test_unresolved_string_no_claim(self):
        self.set_state(code_unresolved="true")
        self.expect("", code=0)


class ApiTests(GateTestCase):
    def test_page_limit(self):
        self.world.paged[f"/repos/{REPOSITORY}/issues/{N}/comments"] = lambda page: [
            summary(1000 + page * 200 + i, user=OTHER_USER, body="x") for i in range(100)]
        self.expect("api-error")

    def test_page_limit_boundary(self):
        def page(number):
            if number < 50:
                return [summary(1000 + number * 200 + i, user=OTHER_USER, body="x") for i in range(100)]
            return [summary(1000 + number * 200 + i, user=OTHER_USER, body="x") for i in range(98)] + [summary(1)]
        self.world.paged[f"/repos/{REPOSITORY}/issues/{N}/comments"] = page
        self.expect("", code=0)

    def test_http_500(self):
        self.world.overrides[f"/repos/{REPOSITORY}/commits/{M}"] = (500, None)
        self.expect("api-error", pr="unknown", head="unknown")

    def test_http_500_after_binding(self):
        self.world.overrides[f"/repos/{REPOSITORY}/issues/{N}/comments"] = (500, None)
        self.expect("api-error")

    def test_unexpected_json_shape(self):
        self.world.overrides[f"/repos/{REPOSITORY}/commits/{M}"] = (200, [])
        self.expect("api-error", pr="unknown", head="unknown")

    def test_graphql_errors_array_is_api_error(self):
        self.world.review_comments = [finding(115, "P2", commit=E, security=True)]
        self.world.post = lambda query, variables: (200, {"errors": [{"message": "x"}], "data": {}})
        self.expect("api-error")


class ReportModeTests(GateTestCase):
    def test_report_mode_fail_exit_zero(self):
        self.world.issue_comments = []
        self.expect("summary-missing", code=0, event="pull_request")

    def test_report_mode_pass(self):
        self.expect("", code=0, event="pull_request")
        self.assertFalse([call for call in self.world.calls if f"/commits/{M}" in call])

    def test_report_mode_api_error(self):
        self.world.overrides[f"/repos/{REPOSITORY}/issues/{N}/comments"] = (500, None)
        self.expect("api-error", code=0, event="pull_request")

    def test_report_mode_fail_has_pointer(self):
        self.world.review_comments.append(finding(101, "P0"))
        self.world.resolve(101, False)
        code, lines = self.run_gate("pull_request")
        self.assertEqual(0, code)
        self.assertEqual(f"codex-review-gate: REPORT FAIL pr={N} head={H} failures=blocking-finding-raised", lines[0])
        self.assertIn("101", lines[1])
        self.assertEqual(pointers(["blocking-finding-raised"]), lines[2:])

    def test_usage_has_pointer(self):
        code, lines = self.run_gate(GH_TOKEN=None)
        self.assertEqual(2, code)
        self.assertEqual(pointers(["usage"]), lines[1:])

    def test_unsupported_event(self):
        code, lines = self.run_gate("push")
        self.assertEqual(2, code)
        self.assertEqual(3, len(lines))
        self.assertTrue(lines[0].startswith("codex-review-gate: usage "))
        self.assertEqual(pointers(["usage"]), lines[1:])

    def test_missing_token(self):
        code, lines = self.run_gate(GH_TOKEN=None)
        self.assertEqual(2, code)
        self.assertTrue(lines[0].startswith("codex-review-gate: usage "))

    def test_step_summary_written(self):
        target = self.scratch / "summary.md"
        _, lines = self.run_gate(GITHUB_STEP_SUMMARY=str(target))
        self.assertTrue(target.read_text(encoding="utf-8").endswith(lines[0] + "\n"))


class EditHistoryTests(GateTestCase):
    def test_edited_by_other_summary(self):
        self.world.edited("node-1", [EDITOR_PERSON])
        self.expect("comment-edited-by-other")

    def test_edited_by_codex_summary(self):
        self.world.edited("node-1", [EDITOR_CODEX, EDITOR_CODEX])
        self.expect("", code=0)

    def test_edited_by_other_bot(self):
        self.world.edited("node-1", [EDITOR_OTHER_BOT])
        self.expect("comment-edited-by-other")

    def test_edited_editor_null(self):
        self.world.edited("node-1", [None])
        self.expect("comment-edited-by-other")

    def test_never_edited(self):
        self.world.review_comments = [finding(107, "P2")]
        self.expect("", code=0)

    def test_other_edit_before_codex_edit(self):
        self.world.edited("node-1", [EDITOR_CODEX, EDITOR_PERSON])
        self.expect("comment-edited-by-other")

    def test_edited_without_history(self):
        self.world.edited("node-1", [])
        self.expect("comment-edited-by-other")

    def test_edit_history_pagination(self):
        self.world.edited("node-1", [EDITOR_CODEX] * 100 + [EDITOR_PERSON])
        self.expect("comment-edited-by-other")

    def test_edited_finding(self):
        self.world.review_comments = [finding(107, "P2")]
        self.world.edited("node-107", [EDITOR_PERSON])
        lines = self.expect("comment-edited-by-other")
        self.assertIn("107", lines[1])

    def test_edited_security_review_body(self):
        self.world.reviews = [review(900, "### Codex Security Review")]
        self.world.review_comments = [finding(119, "P2", commit=E, review=900)]
        self.world.resolve(119, False)
        self.world.edited("review-node-900", [EDITOR_PERSON])
        self.expect("comment-edited-by-other,unresolved-blocking-finding")

    def test_edit_object_not_found(self):
        self.world.missing_nodes.add("node-1")
        self.expect("comment-edited-by-other")


class MissingFindingTests(GateTestCase):
    def state_comment(self, **kwargs):
        return summary(1, body="x\n<!-- codex-review-state:v1 " + json.dumps(state(**kwargs)) + " -->\n")

    def test_code_finding_missing(self):
        self.world.issue_comments = [self.state_comment(code_findings=True)]
        self.expect("finding-missing")

    def test_security_finding_missing(self):
        self.world.issue_comments = [self.state_comment(security_findings=True)]
        self.world.review_comments = [finding(107, "P2")]
        self.expect("finding-missing")

    def test_code_finding_present(self):
        self.world.issue_comments = [self.state_comment(code_findings=True)]
        self.world.review_comments = [finding(107, "P2")]
        self.expect("", code=0)

    def test_security_finding_present(self):
        self.world.issue_comments = [self.state_comment(security_findings=True)]
        self.world.review_comments = [finding(115, "P2", commit=E, security=True)]
        self.world.resolve(115)
        self.expect("", code=0)

    def test_has_any_findings_null(self):
        self.expect("", code=0)


class StaleStateTests(GateTestCase):
    """R21 (b) and R22: a later Codex receipt for the head completes a review the state line still shows as running."""

    def stale(self, updated=None, **kwargs):
        body = "x\n<!-- codex-review-state:v1 " + json.dumps(state(**kwargs)) + " -->\n"
        self.world.issue_comments = [summary(1, body=body, updated=updated)]

    def stale_security(self, updated=at("19:32:23"), **kwargs):
        self.stale(updated, **dict({"security_status": "running"}, **kwargs))

    def security_receipt(self, clock="19:33:37", body=RS, comment_id=970):
        self.world.issue_comments.append(codex_comment(comment_id, body, clock))

    def test_stale_security_state_later_comment_receipt_passes(self):
        self.stale_security()
        self.security_receipt()
        self.expect("", code=0)

    def test_stale_security_state_receipt_same_second_fails(self):
        self.stale_security()
        self.security_receipt("19:32:23")
        self.expect("security-review-not-on-head")

    def test_stale_security_state_receipt_one_second_later_passes(self):
        self.stale_security()
        self.security_receipt("19:32:24")
        self.expect("", code=0)

    def test_stale_security_state_earlier_receipt_fails(self):
        self.stale_security()
        self.security_receipt("19:32:22")
        self.expect("security-review-not-on-head")

    def test_stale_security_state_no_update_time_fails(self):
        self.stale_security(updated=None)
        self.security_receipt()
        self.expect("security-review-not-on-head")

    def test_stale_security_state_invalid_update_time_fails(self):
        self.stale_security(updated="2026-12-05T19:32:23.000Z")
        self.security_receipt()
        self.expect("security-review-not-on-head")

    def test_stale_security_state_receipt_other_commit_fails(self):
        self.stale_security()
        self.security_receipt(body=RS.replace("1111111111", "2222222222"))
        self.expect("security-review-not-on-head")

    def test_stale_security_state_receipt_prefix_ambiguous_fails(self):
        self.stale_security()
        self.security_receipt()
        self.world.commits = ["1111111111" + "0" * 30, H]
        self.expect("security-review-not-on-head")

    def test_stale_security_state_code_receipt_fails(self):
        self.stale_security()
        self.security_receipt(body=RC)
        self.expect("security-review-not-on-head")

    def test_stale_security_state_receipt_other_account_fails(self):
        self.stale_security()
        self.security_receipt()
        self.world.issue_comments[-1]["user"] = dict(OTHER_USER)
        self.expect("security-review-not-on-head")

    def test_security_state_on_earlier_commit_later_receipt_passes(self):
        self.stale(updated=at("19:32:23"), security_sha="2" * 40)
        self.security_receipt()
        self.expect("", code=0)

    def code_review_receipt(self, with_finding, commit=H):
        self.stale(updated=at("10:29:59"), code_status="running")
        self.world.reviews = [review(980, RV, commit=commit, submitted=at("10:30"))]
        if with_finding:
            self.world.review_comments = [finding(981, badge="P2", review=980)]

    def test_stale_code_state_later_review_receipt_with_finding_passes(self):
        self.code_review_receipt(True)
        self.expect("", code=0)

    def test_stale_code_state_review_receipt_without_finding_fails(self):
        self.code_review_receipt(False)
        lines = self.expect("finding-missing")
        self.assertEqual("codex-review-gate: detail finding-missing: code review receipt 980 has no finding", lines[1])

    def test_stale_security_state_review_receipt_without_finding_fails(self):
        self.stale_security()
        body = MARKER + "\n\n### Codex Security Review\n\n**Reviewed commit:** `1111111111`\n"
        self.world.reviews = [review(982, body, commit=H, submitted=at("19:33:37"))]
        lines = self.expect("finding-missing")
        self.assertEqual("codex-review-gate: detail finding-missing: security review receipt 982 has no finding", lines[1])

    def test_stale_code_state_receipt_with_only_security_finding_fails(self):
        self.code_review_receipt(False)
        self.world.review_comments = [finding(981, badge="P2", commit=E, review=980, security=True)]
        self.world.resolve(981)
        lines = self.expect("finding-missing")
        self.assertEqual("codex-review-gate: detail finding-missing: code review receipt 980 has no finding", lines[1])

    def test_receipts_without_findings_list_code_first_and_ids_ascending(self):
        self.stale(updated=at("10:30"), code_status="running", security_status="running")
        security = MARKER + "\n\n### Codex Security Review\n\n**Reviewed commit:** `1111111111`\n"
        self.world.reviews = [
            review(982, security, commit=H, submitted=at("10:33")),
            review(990, RV, commit=H, submitted=at("10:32")),
            review(980, RV, commit=H, submitted=at("10:31")),
            review(981, security, commit=H, submitted=at("10:34")),
        ]
        lines = self.expect("finding-missing")
        self.assertEqual(
            "codex-review-gate: detail finding-missing: code review receipt 980 has no finding; "
            "code review receipt 990 has no finding; security review receipt 981 has no finding; "
            "security review receipt 982 has no finding", lines[1])

    def test_stale_code_state_review_receipt_other_commit_fails(self):
        self.code_review_receipt(True, commit="2" * 40)
        self.expect("code-review-not-on-head")

    def test_both_states_stale_both_receipts_pass(self):
        self.stale(updated=at("10:30"), code_status="running", security_status="running")
        self.world.issue_comments.append(codex_comment(970, RC, "10:31"))
        self.world.issue_comments.append(codex_comment(971, RS, "10:32"))
        self.expect("", code=0)

    def test_completed_state_ignores_receipts(self):
        self.world.issue_comments = [summary(1, updated=at("10:30"))]
        self.world.reviews = [review(980, RV, commit=H, submitted=at("10:31"))]
        self.expect("", code=0)

    def test_completion_receipt_edited_by_other_fails(self):
        self.stale_security()
        self.security_receipt()
        self.world.edited("node-970", [EDITOR_PERSON])
        self.expect("comment-edited-by-other")

    def test_stale_state_commits_list_error_fails(self):
        self.stale_security()
        self.security_receipt()
        self.world.overrides[f"/repos/{REPOSITORY}/pulls/{N}/commits"] = (500, None)
        self.expect("api-error")

    def test_report_mode_stale_security_state_later_receipt(self):
        self.stale_security()
        self.security_receipt()
        self.expect("", code=0, event="pull_request")


class WorkflowContractTests(unittest.TestCase):
    def test_workflow_job_contract(self):
        workflow = yaml.safe_load((REPO_ROOT / ".github/workflows/dotnet-verification.yml").read_text(encoding="utf-8"))
        # PyYAML's resolver reads the bare key `on` as the boolean true.
        self.assertEqual({"pull_request", "push", "merge_group", "workflow_dispatch"}, set(workflow[True]))
        self.assertEqual({
            "name": "Codex review gate",
            "if": "github.event_name == 'pull_request' || github.event_name == 'merge_group'",
            "runs-on": "ubuntu-24.04",
            "timeout-minutes": 10,
            "permissions": {"contents": "read", "issues": "read", "pull-requests": "read"},
            "steps": [
                {
                    "name": "Check out repository",
                    "uses": "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1",
                    "with": {"ref": "${{ github.event.pull_request.head.sha || github.sha }}",
                             "persist-credentials": False},
                },
                {
                    "name": "Check Codex review of the pull request head",
                    "env": {"GH_TOKEN": "${{ github.token }}"},
                    "run": "python3 scripts/codex-review-gate.py",
                },
            ],
        }, workflow["jobs"]["codex-review-gate"])


if __name__ == "__main__":
    unittest.main()
