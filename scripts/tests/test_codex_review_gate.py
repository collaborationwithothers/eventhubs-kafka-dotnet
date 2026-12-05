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
          security_findings=None):
    return {
        "code_review": {"commit_sha": code_sha, "has_any_findings": code_findings, "has_unresolved_findings": False,
                        "status": code_status},
        "security_review": {"commit_sha": security_sha, "has_any_findings": security_findings,
                            "has_unresolved_findings": None, "status": security_status},
    }


def summary(comment_id=1, user=CODEX, body=None):
    if body is None:
        body = "Codex Review\n<!-- codex-review-state:v1 " + json.dumps(state()) + " -->\n"
    return {"id": comment_id, "node_id": f"node-{comment_id}", "user": dict(user), "body": body}


def finding(comment_id, badge="P2", commit=H, security=False, review=None, user=CODEX, reply_to=None, body=None):
    if body is None:
        body = ("![%s Badge] finding" % badge) if badge else "a comment with no badge"
        if security:
            body = SECURITY + "\n" + body
    return {"id": comment_id, "node_id": f"node-{comment_id}", "user": dict(user), "body": body,
            "original_commit_id": commit, "in_reply_to_id": reply_to, "pull_request_review_id": review}


def review(review_id, body, user=CODEX):
    return {"id": review_id, "node_id": f"review-node-{review_id}", "user": dict(user), "body": body}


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
        actual_code, lines = self.run_gate(event, **changes)
        prefix = "REPORT " if event == "pull_request" else ""
        if failures:
            expected = f"codex-review-gate: {prefix}FAIL pr={pr} head={head} failures={failures}"
        else:
            expected = f"codex-review-gate: {prefix}PASS pr={pr} head={head}"
        self.assertEqual(expected, lines[0])
        self.assertEqual(code, actual_code)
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


    def test_p1_on_head_resolved(self):
        self.add(finding(101, "P1"))
        self.world.resolve(101)
        self.expect("blocking-finding-raised")

    def test_p0_on_older_unresolved(self):
        self.add(finding(102, "P0", commit=E))
        self.world.resolve(102, False)
        self.expect("blocking-finding-raised")

    def test_p1_on_older_resolved(self):
        self.add(finding(103, "P1", commit=E))
        self.world.resolve(103)
        lines = self.expect("blocking-finding-raised")
        self.assertIn("103", lines[1])

    def test_security_p1_on_older_resolved(self):
        self.add(finding(104, "P1", commit=E, security=True))
        self.world.resolve(104)
        self.expect("blocking-finding-raised")

    def test_security_p1_on_head_unresolved(self):
        self.add(finding(105, "P1", security=True))
        self.world.resolve(105, False)
        self.expect("blocking-finding-raised")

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

    def test_unsupported_event(self):
        code, lines = self.run_gate("push")
        self.assertEqual(2, code)
        self.assertEqual(1, len(lines))
        self.assertTrue(lines[0].startswith("codex-review-gate: usage "))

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
