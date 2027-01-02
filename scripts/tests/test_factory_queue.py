"""Synthetic pull requests, review evidence and workflow responses. No network writes."""
from contextlib import redirect_stdout, redirect_stderr
from io import BytesIO, StringIO
import base64
import hashlib
import importlib.util
import json
import sys
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("queue_job", ROOT / "scripts/factory-queue.py")
q = importlib.util.module_from_spec(spec)
spec.loader.exec_module(q)

def authorized_pr(pr, routes, *, explicit=True, reaction=77, edited=None):
    """Synthetic authority. Build the expected wire digest independently of the queue code."""
    root = "https://github.com/collaborationwithothers/eventhubs-kafka-dotnet"
    sha = "b" * 40
    plan = f"{root}/blob/{sha}/items/43/plan-work.md"
    pointer = f"{root}/issues/43#issuecomment-51"
    pr["body"] = f"**Approved plan/specification:** [work]({plan}) [pointer]({pointer})"
    bot = dict(id=303996504, type="User", login="haripraghash-bot")
    hari = dict(id=32069184, type="User", login="haripraghash")
    now = "2026-12-31T10:00:00Z"

    def comment(cid, body):
        return dict(id=cid, created_at=now, updated_at=now, author_association="MEMBER",
                    body=body, user=bot)

    def wire(c, reactions):
        return dict(id=c["id"], body=c["body"], login="haripraghash-bot", author_association="MEMBER",
                    created_at=now, updated_at=c["updated_at"], reactions=reactions)

    comments = [
        comment(51, f"## work contract-grade plan\n{plan}"),
        comment(52, f"## Approval\n{pointer} at {sha}\nConfirmation: thumbs-up required\n"
                    f"Adopt {root}/issues/45#issuecomment-61"),
    ]
    if not explicit:
        comments[1]["body"] = comments[1]["body"].replace("Confirmation: thumbs-up required\n", "")
    comments[1]["updated_at"] = edited or now
    text = f"```reading-list\nbase {'a' * 40}\nchange docs/operations/x.md\n```\n"
    routes["commits/" + sha] = {"sha": sha}
    routes[f"contents/items/43/plan-work.md?ref={sha}"] = dict(
        path="items/43/plan-work.md", type="file", encoding="base64",
        content=base64.b64encode(text.encode()).decode())
    linked = comment(61, "## Decision\nUse synthetic data.")
    routes["issues/comments/61"] = linked
    routes["issues/comments/52/reactions"] = (
        [dict(id=reaction, user=hari, created_at=now, content="+1")] if reaction else [])
    issues = []
    for num, body in ((43, "Parent items: #44"), (44, "Synthetic parent")):
        path = f"issues/{num}"
        label = {"name": "ready-for-agent"}
        routes[path] = dict(number=num, user=hari, author_association="MEMBER", updated_at=now, body=body,
                            labels=[label], comments=len(comments) if num == 43 else 0)
        routes[path + "/comments"] = comments if num == 43 else []
        routes[path + "/events"] = [dict(id=num, event="labeled", label=label, created_at=now, actor=hari)]
        issues.append(dict(number=num, updated_at=now, body=body, labels=["ready-for-agent"],
                           comments=[wire(comments[0], []), wire(comments[1], [reaction] if reaction else [])] if num == 43 else [],
                           events=[dict(id=num, event="labeled", created_at=now, actor="haripraghash")]))
    snapshot = json.dumps(dict(issues=issues, linked=[wire(linked, [])]), sort_keys=True, separators=(",", ":"))
    item = dict(pr=42, head="a" * 40, issue=43, parents=[44], linked=[61], plan=sha, pointer=51,
                approval=52, snapshot=hashlib.sha256(snapshot.encode()).hexdigest())
    return comment(71, f"{root}/issues/43\nQueue authority v1 " + json.dumps(item, separators=(",", ":")))


class AuthorityRefresh(unittest.TestCase):
    def setUp(self):
        self.pr = {"number": 42, "head": {"sha": "a" * 40}}
        self.routes = {}
        self.handoff = authorized_pr(self.pr, self.routes)

    def get(self, path):
        if path not in self.routes:
            raise q.Error("missing API response")
        return self.routes[path]

    pages = get

    def check(self, *comments):
        return q.authority(self, self.pr, list(comments))

    def test_delegated_plain_pointer(self):
        link, error = q.scope.extract_plan_link(self.pr["body"], q.REPO)
        self.assertIsNone(error)
        sha, path, _, _ = link
        self.pr["labels"] = []
        root = f"https://github.com/{q.REPO}/issues/43#issuecomment-"
        text = "## Open questions for Hari\nNone\n\n## Reading list\n```reading-list\nbase " + H
        text += "\nchange docs/operations/x.md\n```\n"
        self.routes["commits/" + sha] = {"sha": sha}
        self.routes[f"contents/{path}?ref={sha}"] = dict(path=path, type="file", encoding="base64",
                                                        content=base64.b64encode(text.encode()).decode())
        for title in ("work", "another work item", "## work"):
            for standing in (True, False):
                with self.subTest(title=title, standing=standing):
                    original = self.routes["issues/43/comments"][0]
                    pointer = dict(original, body=original["body"].replace("## work", title))
                    body = f"## Plan check\n{root}51 {path} {sha}\nBlocking findings: none"
                    check = dict(original, id=52, body=body + ("\nstanding approval" if standing else ""))
                    comments = [pointer, check]
                    if not standing:
                        comments.append(dict(original, id=53, body="## Control action\n"
                            f"Plan approval: decided by the control session\n{root}51 {root}52 {sha}"))
                    item = dict(pointer=51, approval=comments[-1]["id"], plan=sha)
                    with patch.object(self, "request", create=True, return_value=(200, {"status": "identical"})):
                        self.assertTrue(q.current_approval(self, item, link, comments, self.pr))
                        check["body"] = body.replace("none", "blocking")
                        self.assertFalse(q.current_approval(self, item, link, comments, self.pr))

    def test_reaction_applies_to_selected_approval(self):
        comment = dict(self.routes["issues/43/comments"][1], body="## Approval\nApproved")
        self.routes["issues/comments/52/reactions"] = []
        self.assertIsNone(q.authority_comment(self, comment, 52))
        self.assertEqual([], q.authority_comment(self, comment, 53)["reactions"])
        self.assertEqual([], q.authority_comment(self, comment, None)["reactions"])
        self.assertEqual([], q.authority_comment(self, dict(comment, body="## Decision"), 52)["reactions"])
        hari = self.routes["issues/43"]["user"]
        self.assertEqual([], q.authority_comment(self, dict(comment, user=hari), 52)["reactions"])

    def test_changes_on_same_head(self):
        self.assertTrue(self.check(self.handoff))
        self.assertFalse(self.check())
        for field, value in (("updated_at", "2026-12-31T10:00:01Z"), ("author_association", "NONE"),
                             ("user", dict(login="other", id=1, type="User"))):
            with self.subTest(field=field):
                self.assertFalse(self.check(dict(self.handoff, **{field: value})))
        self.routes["issues/44"]["body"] += " edited"
        self.assertFalse(self.check(self.handoff))
        self.routes["issues/44"]["body"] = "Synthetic parent"
        self.routes["issues/43"]["labels"].clear()
        self.assertFalse(self.check(self.handoff))
        self.routes["issues/43"]["labels"] = [{"name": "ready-for-agent"}]
        self.assertTrue(self.check(self.handoff))
        self.routes["issues/comments/52/reactions"].clear()
        self.assertFalse(self.check(self.handoff))

    def test_approval_superseded_deleted_or_truncated(self):
        comments = self.routes["issues/43/comments"]
        comments.append(dict(comments[-1], id=53, body="## Decision\nWithdraw approval."))
        self.routes["issues/43"]["comments"] = len(comments)
        self.assertFalse(self.check(self.handoff))
        comments.pop()
        with self.assertRaises(q.Error):
            self.check(self.handoff)
        comments.pop()
        self.routes["issues/43"]["comments"] = len(comments)
        self.assertFalse(self.check(self.handoff))

    def test_linked_decision_missing(self):
        del self.routes["issues/comments/61"]
        with self.assertRaises(q.Error):
            self.check(self.handoff)

    def test_newest_handoff_only(self):
        body = self.handoff["body"]
        for stale in (body.replace("a" * 40, "c" * 40), body.replace('"pr":42', '"pr":41,"pr":42'),
                      body.replace('"parents":[44]', '"parents":[]'), body + "\nQueue authority v1 {}",
                      body.replace("issues/43", "issues/44"), body.replace('"linked":[61]', '"linked":[]')):
            with self.subTest(stale=stale):
                bad = dict(self.handoff, id=72, body=stale)
                self.assertFalse(self.check(bad, self.handoff))
                self.assertTrue(self.check(dict(self.handoff, id=73), bad))
        self.pr["head"]["sha"] = "c" * 40
        self.assertFalse(self.check(self.handoff))



class ChecksAPI:
    """Synthetic attempt 2, with no write operations available."""

    def __init__(self):
        head = "a" * 40
        branch = "codex/43-work"
        self.pr = {"number": 42, "head": {"sha": head, "ref": branch}}
        self.runs = [dict(id=15, head_branch=branch, event="pull_request", head_sha=head, run_attempt=2,
                          repository={"full_name": q.REPO}, path=".github/workflows/dotnet-verification.yml",
                          pull_requests=[dict(number=42, head=dict(sha=head), base=dict(ref="main"))],
                          status="completed", conclusion="success", check_suite_id=7,
                          created_at="2026-12-31T10:00:00Z")]
        self.jobs, self.checks, self.logs, self.reviews = {}, [], {}, []
        required = [".NET verification", "Lifecycle verification", "Codex review gate"]
        for i, name in enumerate(required + ["Mutation runtime qualification", "Build-file gate"], 1):
            self.jobs[name] = dict(name=name, id=i, run_id=15, run_attempt=2, head_sha=head,
                                   status="completed", conclusion="success")
            if name in required:
                self.checks.append(dict(id=i, name=name, check_suite=dict(id=7), head_sha=head,
                                        app=dict(id=15368), status="completed", conclusion="success"))
        self.skip = dict(name="Report docs-only verification skip", status="completed", conclusion="skipped")
        self.jobs[".NET verification"]["steps"] = [self.skip]
        self.gates = {1: ["G3", "G2", "G5", "G6", "G7"], 4: ["G3"], 5: ["G4"]}
        for i, gates in self.gates.items():
            self.logs[i] = "".join(f"2026-12-31T10:01:00.0000000Z gate-route: {g} REPORT PASS\n" for g in gates)
        self.rules = [
            dict(type="deletion"), dict(type="non_fast_forward"),
            dict(type="merge_queue", parameters=dict(merge_method="MERGE", max_entries_to_merge=1)),
            dict(type="pull_request", parameters=dict(
                required_approving_review_count=0, dismiss_stale_reviews_on_push=True,
                require_code_owner_review=True, required_review_thread_resolution=True,
                required_reviewers=[dict(reviewer=dict(type="Team", id=i), minimum_approvals=1,
                                         file_patterns=paths) for i, paths in (
                    (20044389, ["/docs/", "!/docs/operations/", "!/docs/networking/", "/.*/", "/*.md",
                                "!/CONTEXT.md", "/skills-lock.json", "/scripts/", "Directory.Build.props",
                                "Directory.Build.targets", "Directory.Packages.props"]),
                    (21369301, ["/results/", "expected.yaml", "/infra/persistent/", "/infra/ephemeral/identity*.tf",
                                "/infra/ephemeral/network*.tf", "/src/Parchwell.Verifier*/"]),
                )])),
            dict(type="required_status_checks", parameters=dict(strict_required_status_checks_policy=False,
                 required_status_checks=[dict(context=n, integration_id=15368) for n in required])),
        ]

    def pages(self, path, key=None):
        return {
            ("actions/workflows/dotnet-verification.yml/runs?event=pull_request&head_sha=" + "a" * 40,
             "workflow_runs"): self.runs,
            ("actions/runs/15/attempts/2/jobs", "jobs"): list(self.jobs.values()),
            ("commits/" + "a" * 40 + "/check-runs?filter=latest", "check_runs"): self.checks,
            ("rules/branches/main", None): self.rules,
        }[path, key]

    def get(self, path):
        return {"pulls/42/reviews?per_page=100&page=1": self.reviews}[path]

    def log(self, job):
        return self.logs[job]

    def clear(self, admitted=False):
        return q.verification(self, self.pr, admitted)[1]


class VerificationEvidence(unittest.TestCase):
    def assert_scan(self, api, eligible=False, admitted=False):
        # Each observation gets an independent live-mode scan of the same synthetic evidence.
        candidate = deepcopy(api)
        if admitted:
            candidate.env["FACTORY_QUEUE_ADMITTED"] = "true"
            candidate.pr["labels"] = []
            candidate.files[0]["filename"] = "CONTEXT.md"
            candidate.commits = [commit("Claude")]
            candidate.runs[0]["head_branch"] = candidate.pr["head"]["ref"] = "claude/43-work"
        self.assertEqual("pending" if eligible else "hold", candidate.scan())
        self.assertEqual([RESERVE, PUT, PENDING] if eligible else [], candidate.writes)

    def test_clock_and_current_checks(self):
        api = Synthetic()
        self.assertEqual(q.verification(api, api.pr, False), (q.stamp("2026-12-31T10:00:00Z"), True))
        api.runs.append(dict(api.runs[0], id=16))
        with self.assertRaises(q.Error):
            api.clear()
        for change in (lambda a: a.checks.pop(),
                       lambda a: a.checks[0]["app"].update(id=1),
                       lambda a: a.checks[1].update(id=100),
                       lambda a: a.checks[0].update(conclusion="failure"),
                       lambda a: a.checks[1].update(head_sha="b" * 40),
                       lambda a: a.jobs["Mutation runtime qualification"].update(run_attempt=1),
                       lambda a: a.jobs["Build-file gate"].update(conclusion="failure"),
                       lambda a: a.rules[2]["parameters"].update(max_entries_to_merge=2),
                       lambda a: a.rules[3]["parameters"]["required_reviewers"][0]["file_patterns"].pop(),
                       lambda a: a.rules[4]["parameters"]["required_status_checks"].pop()):
            with self.subTest(line=change.__code__.co_firstlineno):
                api = Synthetic()
                change(api)
                self.assertFalse(api.clear())
                self.assert_scan(api, eligible=False, admitted=False)

    def test_each_report_required_and_only_proven_skip_accepted(self):
        for job, gates in ChecksAPI().gates.items():
            for gate in gates:
                with self.subTest(job=job, gate=gate):
                    api = Synthetic()
                    api.logs[job] = "\n".join(s for s in api.logs[job].splitlines() if gate not in s)
                    self.assertFalse(api.clear())
                    self.assert_scan(api, eligible=False, admitted=False)
        api = Synthetic()
        api.logs[1] += "gate-route: G5 REPORT PASS\n"
        self.assertFalse(api.clear())
        self.assert_scan(api, eligible=False, admitted=False)
        api = Synthetic()
        del api.logs[5]
        api.jobs["Build-file gate"]["conclusion"] = "skipped"
        self.assertFalse(api.clear())
        self.assert_scan(api, eligible=False, admitted=False)
        api.skip["conclusion"] = "success"
        self.assertTrue(api.clear())
        self.assert_scan(api, eligible=True, admitted=False)

    def test_only_current_approval_clears_routing_outside_admitted_paths(self):
        for status in ("ROUTED-TO-HARI pr=42 head=" + "a" * 40 + " reason=not-approved",
                       "APPROVED pr=42 head=" + "a" * 40 + " review=82"):
            for gate in ("G5", "G6", "G7"):
                with self.subTest(gate=gate, status=status):
                    api = Synthetic()
                    self.assertTrue(api.clear(admitted=True))
                    self.assert_scan(api, eligible=True, admitted=True)
                    api.logs[1] = api.logs[1].replace(gate + " REPORT PASS", gate + " REPORT " + status)
                    self.assertFalse(api.clear())
                    self.assert_scan(api, eligible=False, admitted=False)
                    approval = dict(user=dict(id=32069184, type="User"), id=82, state="APPROVED", commit_id="a" * 40)
                    api.reviews = [approval]
                    self.assertTrue(api.clear())
                    self.assert_scan(api, eligible=True, admitted=False)
                    self.assertFalse(api.clear(admitted=True))
                    self.assert_scan(api, eligible=False, admitted=True)
                    for change in (dict(state="DISMISSED"), dict(state="CHANGES_REQUESTED"), dict(commit_id="b" * 40)):
                        api.reviews = [approval, dict(approval, id=83, **change)]
                        self.assertFalse(api.clear())
                        self.assert_scan(api, eligible=False, admitted=False)


class ReviewEvidence(unittest.TestCase):
    """Synthetic Codex comments distinguish proof of timeliness from current gate clearance."""

    head = "a" * 40
    old = "b" * 40
    early = "2026-12-31T10:59:00Z"
    late = "2026-12-31T11:04:00Z"
    codex = {"type": "Bot", "id": 199175422, "login": "chatgpt-codex-connector[bot]"}

    def setUp(self):
        self.pr = {"number": 42, "head": {"sha": self.head}, "commits": 1}
        self.inline, self.reviews, self.threads = [], [], []
        self.commits = [{"sha": self.head}]
        self.edited = None
        self.pull = dict(headRefOid=self.head, isInMergeQueue=False, autoMergeRequest=None)
        self.comments = [self.summary()]

    def summary(self, code="completed", security="completed", head=None, updated=None):
        state = {"code_review": dict(status=code, commit_sha=head or self.head),
                 "security_review": dict(status=security, commit_sha=self.head)}
        return dict(id=1, node_id="summary", user=self.codex, updated_at=updated or self.early,
                    body="<!-- codex-review-state:v1 " + q.json.dumps(state) + " -->")

    def receipt(self, when, head=None):
        return dict(id=2, node_id="receipt", user=self.codex, created_at=when,
                    body="<!-- codex-review-receipt:v1 -->\n**Reviewed commit:** `" + (head or self.head) + "`")

    def pages(self, path):
        return {"pulls/42/reviews": self.reviews, "pulls/42/comments": self.inline,
                "pulls/42/commits": self.commits}[path]

    def graphql(self, query, variables):
        end = dict(hasNextPage=False, endCursor=None)
        if "userContentEdits" in query:
            nodes = [{"editor": {"__typename": "User"}}] if self.edited == variables["id"] else []
            return {"node": dict(lastEditedAt=None, userContentEdits=dict(nodes=nodes, pageInfo=end))}
        self.assertIn("isInMergeQueue", query)
        self.assertIn("autoMergeRequest", query)
        self.assertEqual(42, variables["number"])
        index = int(variables["cursor"] or 0)
        page = dict(hasNextPage=True, endCursor=str(index + 1)) if len(self.threads) > index + 1 else end
        threads = dict(totalCount=len(self.threads), pageInfo=page, nodes=self.threads[index:index + 1])
        return {"repository": {"pullRequest": dict(self.pull, reviewThreads=threads)}}

    def status(self):
        self.pr.update(commits=len(self.commits), review_comments=len(self.inline))
        return q.review_status(self, self.pr, self.comments)

    def test_summary_and_receipt_clocks(self):
        early = q.stamp(self.early)
        self.assertEqual((early, True), self.status())
        self.comments = [self.summary(security="pending")]
        self.assertEqual((early, False), self.status())
        for comments in ([], [self.summary(head=self.old)], [self.summary("pending", "pending")],
                         [dict(user=self.codex, body="Review unavailable")]):
            self.comments = comments
            self.assertEqual((None, False), self.status())
        self.comments = [self.receipt(self.early)]
        self.assertEqual((early, False), self.status())
        self.comments.append(self.summary(updated=self.late))
        self.assertEqual((early, True), self.status())
        self.comments[1] = self.summary(code="pending", updated=self.late)
        self.assertEqual((early, False), self.status())
        self.comments[1] = self.summary(code="pending")
        self.assertEqual((early, False), self.status())
        self.comments.append(dict(self.receipt(self.late), id=3, node_id="later"))
        self.assertEqual((early, True), self.status())
        self.edited = "receipt"
        with self.assertRaises(q.Error):
            self.status()

    def test_untrusted_edit_and_ambiguous_prefix(self):
        self.edited = "summary"
        with self.assertRaises(q.Error):
            self.status()
        self.edited = None
        self.comments = [self.summary(code="pending"), self.receipt(self.late, self.head[:7])]
        self.commits.insert(0, {"sha": self.head[:7] + "b" * 33})
        self.assertEqual((None, False), self.status())

    def test_competing_merger_and_unresolved_second_page(self):
        self.threads = [dict(isResolved=True, comments=dict(nodes=[dict(id=i)])) for i in ("one", "two")]
        self.threads[1]["isResolved"] = False
        self.assertFalse(self.status()[1])
        self.threads[1]["isResolved"] = True
        self.assertTrue(self.status()[1])
        self.pull["autoMergeRequest"] = {"enabledAt": self.early}
        self.assertFalse(self.status()[1])
        self.pull.update(autoMergeRequest=None, isInMergeQueue=True)
        self.assertFalse(self.status()[1])

    def test_reply_and_resolution_required_even_for_nonblocking_priority(self):
        self.inline = [dict(id=4, node_id="root", user=self.codex, original_commit_id=self.head,
                            body="![P2 Badge] question", created_at=self.early)]
        self.threads = [dict(isResolved=True, comments=dict(nodes=[dict(id="root")]))]
        self.assertFalse(self.status()[1])
        reply = dict(id=5, in_reply_to_id=4, user={"login": "haripraghash-bot"}, body="Done",
                     author_association="MEMBER", created_at=self.late)
        for change in (dict(body=" "), dict(in_reply_to_id=3), dict(user={"login": "someone"}),
                       dict(author_association="NONE")):
            self.inline[1:] = [dict(reply, **change)]
            self.assertFalse(self.status()[1])
        self.inline[1:] = [reply]
        self.assertTrue(self.status()[1])
        self.inline[0]["body"] = "![P1 Badge] question"
        self.assertEqual((q.stamp(self.early), False), self.status())
        self.inline[0]["body"] = "![P2 Badge] <!-- codex-security-review-finding:v1 -->"
        self.assertFalse(self.status()[1])
        self.inline[0]["original_commit_id"] = self.old
        self.threads[0]["isResolved"] = False
        self.assertFalse(self.status()[1])
        self.threads[0]["isResolved"] = True
        self.assertTrue(self.status()[1])


H, J = "a" * 40, "b" * 40
U = "630b9d5e-3f2a-4f7e-8b0c-2d5f9a8c1e42"
PUT = ("PUT", "pulls/42/merge-async", {"sha": H, "merge_action": "merge_queue"})
NOTICE = ("POST", "issues/42/comments", {"body": f"**Review unavailable:** pr=42 head={H}"})
ADD = ("POST", "issues/42/labels", {"labels": ["same-vendor-review"]})
REMOVE = ("DELETE", "issues/42/labels/same-vendor-review", None)


def marker(state):
    method, path = ("POST", "issues/42/comments") if state == "submitting" else ("PATCH", "issues/comments/88")
    return method, path, {"body": f"<!-- factory-queue:v1 pr=42 head={H} state={state} -->"}


RESERVE = marker("submitting")
PENDING = marker("pending uuid=" + U)
DONE = marker("enqueued")


def commit(tool="Codex", sha=H):
    return dict(sha=sha, author=None, parents=[{}],
                commit=dict(message=f"Subject\n\nCo-Authored-By: {tool} X <x@example.org>"))


class Synthetic(ChecksAPI):
    def __init__(self):
        super().__init__()
        self.env = dict(GITHUB_REF="refs/heads/main", GITHUB_REPOSITORY=q.REPO, GITHUB_WORKFLOW_SHA=J,
                        FACTORY_QUEUE_ENABLED="true", FACTORY_QUEUE_TRIAL_PR="42")
        self.now = q.stamp("2026-12-31T11:05:00Z")
        self.review = ReviewEvidence()
        self.review.setUp()
        self.graphql = self.review.graphql
        self.pr.update(state="open", draft=False, base=dict(ref="main", sha=J, repo=dict(full_name=q.REPO)),
                       user=dict(login="haripraghash-bot"), labels=[dict(name="same-vendor-review")])
        self.pr["head"]["repo"] = dict(full_name=q.REPO)
        self.files = [dict(filename="docs/operations/x.md", status="added")]
        self.commits = [commit()]
        self.routes = {}
        self.comments = [authorized_pr(self.pr, self.routes)]
        self.writes, self.reads = [], []
        self.response = (202, dict(status="pending", details=dict(uuid=U, merge_action="merge_queue",
                                                                expected_head_sha=H)))
        self.poll = dict(status="pending")
        self.after_reservation = lambda: None

    def get(self, path):
        if path == "pulls/42":
            self.pr.update(comments=len(self.comments + self.review.comments), commits=len(self.commits),
                           changed_files=len(self.files), review_comments=len(self.review.inline))
            return deepcopy(self.pr)
        if path == "branches/main":
            return dict(commit=dict(sha=J))
        if path == "pulls/42/merge-async/" + U:
            self.reads.append(path)
            return self.poll
        return self.routes[path] if path in self.routes else super().get(path)

    def pages(self, path, key=None):
        if path == "issues/42/comments":
            return self.comments + self.review.comments
        if path == "pulls/42/commits":
            return self.commits
        if path == "pulls/42/files":
            return self.files
        if path in ("pulls/42/reviews", "pulls/42/comments"):
            return self.review.pages(path)
        return self.routes[path] if path in self.routes else super().pages(path, key)

    def request(self, method, path, body):
        self.writes.append((method, path, body))
        if method == "PUT":
            if isinstance(self.response, Exception):
                raise self.response
            return self.response
        if path == "issues/42/comments":
            comment = dict(id=88, user=dict(login="github-actions[bot]", type="Bot"), **body)
            self.comments.append(comment)
            self.after_reservation()
            return 201, comment
        if path == "issues/comments/88":
            self.comments[-1].update(body)
        elif path == "issues/42/labels":
            self.pr["labels"].append(dict(name="same-vendor-review"))
        elif method == "DELETE":
            self.pr["labels"].clear()
        else:
            raise AssertionError(path)
        return 200, {}

    def scan(self):
        return q.Scan(self, self.env, 42, self.pr["head"]["sha"], lambda: self.now).run(self.get("pulls/42"))


class VersionedAuthority(unittest.TestCase):
    def prepare(self):
        a = Synthetic()
        original = a.comments[0]
        line = q.authority_v2_line(a, a.pr, a.comments)
        self.assertTrue(line.startswith("Queue authority v2 "))
        a.comments.append(dict(original, id=72, body=q.ISSUES_URL + "43\n" + line))
        return a

    def test_independent_wire_record(self):
        a = Synthetic()
        v1 = a.comments[0]["body"].split("Queue authority v1 ")[1]
        item = json.loads(v1)

        def project(c):
            return dict(id=c["id"], created_at=c["created_at"], updated_at=c["updated_at"],
                        login="haripraghash-bot", body=c["body"], reactions=[77] if c["id"] == 52 else [],
                        trusted=True, user_id=303996504, account_type="User")

        issues = []
        for n in (43, 44):
            path = f"issues/{n}"
            issue = a.routes[path]
            event = dict(id=n, event="labeled", created_at=issue["updated_at"], actor="haripraghash")
            issues.append(dict(number=n, updated_at=issue["updated_at"], body=issue["body"],
                               labels=["ready-for-agent"], events=[event],
                               comments=[project(c) for c in a.routes[path + "/comments"]]))
        snapshot = dict(issues=issues, linked=[project(a.routes["issues/comments/61"])])
        bound = dict(item=dict(item, authority_version=2), snapshot=snapshot)
        encoded = json.dumps(bound, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode()
        expected = dict(item, identity_snapshot=hashlib.sha256(encoded).hexdigest())
        line = "Queue authority v2 " + json.dumps(expected, separators=(",", ":"))
        self.assertEqual(line, q.authority_v2_line(a, a.pr, a.comments))
        a.comments.append(dict(a.comments[0], id=72, body=q.ISSUES_URL + "43\n" + line))
        a.env["FACTORY_QUEUE_ENABLED"] = "false"
        self.assertEqual("eligible", a.scan())
        self.assertEqual([], a.writes)

    def test_v2_hold_reasons_are_bounded(self):
        for reason in ("identity-snapshot-mismatch", "authority-read-invalid"):
            a = self.prepare()
            a.routes["issues/44"]["body"] = "private-marker"
            if reason == "authority-read-invalid":
                a.routes["issues/comments/52/reactions"].clear()
            output = StringIO()
            with redirect_stdout(output), redirect_stderr(output):
                self.assertEqual("hold", a.scan())
            self.assertEqual(["factory-queue: pr=42 paths=True reviews=True checks=True",
                              "factory-queue: pr=42 hold_reason=" + reason], output.getvalue().splitlines())
            self.assertEqual([], a.writes)

    def test_v2_incomplete_reads_fail_and_continue(self):
        for failure in ("get", "page", "count"):
            a = self.prepare()
            get, pages = a.get, a.pages

            def fetch(path):
                if path == "pulls/43":
                    return dict(get("pulls/42"), number=43, state="closed")
                if failure == "get" and path == "issues/43":
                    raise q.Error("private-marker")
                return get(path)

            def listing(path, key=None):
                if path == "pulls?state=open&base=main":
                    return [dict(number=42), dict(number=43)]
                if path == "issues/43/comments":
                    if failure == "page":
                        raise q.Error("private-marker")
                    if failure == "count":
                        return []
                return pages(path, key)

            output = StringIO()
            with patch.object(a, "get", fetch), patch.object(a, "pages", listing), \
                    redirect_stdout(output), redirect_stderr(output):
                self.assertEqual(1, q.run(a, a.env, lambda: a.now))
            self.assertEqual([f"factory-queue: pr=42 head={H} result=error",
                              f"factory-queue: pr=43 head={H} result=hold"],
                             [line for line in output.getvalue().splitlines() if " result=" in line])
            self.assertNotIn("private-marker", output.getvalue())
            self.assertEqual([], a.writes)

    def test_same_trust_different_association_requires_new_handoff(self):
        a = self.prepare()
        a.env["FACTORY_QUEUE_ENABLED"] = "false"
        a.routes["issues/43/comments"][0]["author_association"] = "OWNER"
        a.routes["issues/comments/61"]["author_association"] = "COLLABORATOR"
        self.assertFalse(q.authority(a, a.pr, a.comments[:1]))
        with patch.object(q, "report_stable", side_effect=AssertionError):
            self.assertEqual("eligible", a.scan())
        self.assertEqual([], a.writes)
        a.env["FACTORY_QUEUE_ENABLED"] = "true"
        with patch.object(q, "current_approval", wraps=q.current_approval) as check:
            self.assertEqual("pending", a.scan())
            self.assertEqual(4, check.call_count)
        self.assertEqual([RESERVE, PUT, PENDING], a.writes)

    def test_record_shape_and_no_fallback(self):
        a = self.prepare()
        latest = a.comments[-1]
        body = latest["body"]
        v1 = a.comments[0]["body"]
        item = q.queue_handoff(a.pr, a.comments)
        for invalid in (body.replace("v2 ", "v1 "), v1.replace("v1 ", "v2 "),
                        body.replace("v2 ", "v3 "), body + "\n" + v1,
                        body.replace('"pr":42', '"pr":42,"pr":42'), body.replace("issues/43", "issues/44"),
                        body.replace('"approval":52', '"approval":52,"extra":0')):
            latest["body"] = invalid
            self.assertIsNone(q.queue_handoff(a.pr, a.comments))
            self.assertEqual("hold", a.scan())
        for key in ("snapshot", "identity_snapshot"):
            for bad in (None, 0, "A" * 64, "a" * 63, "z" * 64):
                latest["body"] = q.ISSUES_URL + "43\nQueue authority v2 " + json.dumps(
                    {**item, key: bad}, separators=(",", ":"))
                self.assertIsNone(q.queue_handoff(a.pr, a.comments))
        latest["body"] = body
        self.assertIsNone(q.queue_handoff(a.pr, [dict(latest, id=0)]))
        with self.assertRaises(q.scope.ApiError):
            q.queue_handoff(a.pr, [dict(latest, id=True)])
        latest["updated_at"] = "2026-12-31T10:00:01Z"
        self.assertEqual("hold", a.scan())
        self.assertEqual([], a.writes)

    def test_v2_requires_trusted_author_and_bound_digest(self):
        a = self.prepare()
        original, record = a.comments
        item = q.queue_handoff(a.pr, a.comments)
        diagnostic = q.stable_line(a, a.pr, [original])
        self.assertFalse(q.authority(a, a.pr, [dict(record, author_association="NONE")]))
        self.assertFalse(q.authority(a, a.pr, [dict(record, user=dict(record["user"], id=123))]))
        for old, new in ((item["snapshot"], "0" * 64),
                         (item["identity_snapshot"], diagnostic.split("comparison=")[1]),
                         (item["identity_snapshot"], "a" * 64)):
            forged = record["body"].replace(old, new) + "\n" + diagnostic
            self.assertFalse(q.authority(a, a.pr, [dict(record, body=forged)], shadow=True))
        self.assertEqual([], a.writes)

    def test_generation_requires_fresh_v1_and_two_matching_approved_reads(self):
        a = self.prepare()
        for pr, comments in ((a.pr, a.comments), (a.pr, []), (dict(a.pr, body=""), a.comments[:1])):
            with self.assertRaises(q.Error):
                q.authority_v2_line(a, pr, comments)
        a.comments.pop()
        with patch.object(q, "current_approval", side_effect=[True, False]), self.assertRaises(q.Error):
            q.authority_v2_line(a, a.pr, a.comments)
        a.routes["issues/43/comments"][0]["author_association"] = "OWNER"
        with self.assertRaises(q.Error):
            q.authority_v2_line(a, a.pr, a.comments)
        self.assertEqual([], a.writes)

    def test_second_read_drift_and_approval_loss(self):
        a = self.prepare()
        for field in (0, 1):
            first = q.checked_sample(a, a.pr, dict(q.queue_handoff(a.pr, a.comments[:1]), authority_version=2),
                                     q.scope.extract_plan_link(a.pr["body"], q.REPO)[0])
            second = list(first)
            second[field] = "0" * 64
            with patch.object(q, "checked_sample", side_effect=[first, tuple(second)]):
                self.assertEqual("hold", a.scan())
        with patch.object(q, "current_approval", side_effect=[True, False]):
            self.assertEqual("hold", a.scan())
        self.assertEqual([], a.writes)

    def test_evidence_changes_block_both_checkpoints(self):
        def change_user(a, **fields):
            c = a.routes["issues/43/comments"][0]
            c["user"] = dict(c["user"], **fields)

        for change in (lambda a: change_user(a, id=123),
                       lambda a: change_user(a, type="Bot"),
                       lambda a: change_user(a, login="other"),
                       lambda a: change_user(a, id=None),
                       lambda a: a.routes["issues/43/comments"][0].update(author_association="NONE"),
                       lambda a: a.routes["issues/43/comments"][1].update(body="withdrawn"),
                       lambda a: a.routes["issues/44"].update(body="changed"),
                       lambda a: a.routes["issues/comments/61"].update(body="## Decision\nchanged"),
                       lambda a: a.routes["issues/comments/52/reactions"].clear(),
                       lambda a: a.routes["contents/items/43/plan-work.md?ref=" + J].update(path="wrong"),
                       lambda a: a.routes["commits/" + J].update(sha=H)):
            a = self.prepare()
            change(a)
            self.assertEqual("hold", a.scan())
            self.assertEqual([], a.writes)
            a = self.prepare()
            a.after_reservation = lambda: change(a)
            with self.assertRaises(q.Error):
                a.scan()
            self.assertEqual([RESERVE], a.writes)

    def test_raw_drift_and_replacement_after_reservation_require_reconciliation(self):
        for change in (lambda a: a.routes["issues/43/comments"][0].update(author_association="OWNER"),
                       lambda a: a.comments[1].update(id=73),
                       lambda a: a.comments[1].update(author_association="OWNER"),
                       lambda a: a.comments[1].update(body=a.comments[1]["body"] + "\nreplacement"),
                       lambda a: a.comments.pop(1)):
            a = self.prepare()
            a.after_reservation = lambda: change(a)
            with self.assertRaises(q.Error):
                a.scan()
            with self.assertRaises(q.Error):
                a.scan()
            self.assertEqual([RESERVE], a.writes)


class ShadowDecisions(unittest.TestCase):
    def setUp(self):
        self.api = Synthetic()
        self.api.env["FACTORY_QUEUE_ENABLED"] = "false"
        self.record = self.api.comments[0]
        self.item = q.queue_handoff(self.api.pr, self.api.comments)
        self.plan = self.api.routes["issues/43/comments"][0]
        self.other = dict(self.plan, id=74, body="private-marker", author_association="NONE")
        self.api.routes["issues/43/comments"].append(self.other)
        self.api.routes["issues/43"]["comments"] += 1
        self.parent = dict(self.plan, id=73, body="private-marker")
        self.api.routes["issues/44/comments"].append(self.parent)
        self.api.routes["issues/44"]["comments"] = 1
        self.prepare_handoff()

    def prepare_handoff(self):
        rows, trusted = [], {}
        for n in (43, 44):
            row, trusted[n], _ = q.issue_snapshot(self.api, n, 52)
            rows.append(row)
        linked = q.authority_comment(self.api, self.api.routes["issues/comments/61"], 52)
        snapshot = dict(issues=rows, linked=[linked])
        encoded = json.dumps(snapshot, sort_keys=True, separators=(",", ":")).encode()
        digest = hashlib.sha256(encoded).hexdigest()
        self.item["snapshot"] = digest
        issue = self.item["issue"]
        self.original = f"{q.ISSUES_URL}{issue}\nQueue authority v1 " + json.dumps(self.item, separators=(",", ":"))
        self.original += "\n" + q.comparison_line(snapshot, detailed=True)
        self.line = q.decision_line(self.item, trusted)
        self.record["body"] = self.original + "\n" + self.line
        self.assertTrue(q.authority(self.api, self.api.pr, self.api.comments))

    def check_hold(self, decisions=None, differences="comment-author-association", *, stable=None):
        output = StringIO()
        with redirect_stdout(output), redirect_stderr(output):
            self.assertEqual("hold", self.api.scan())
        self.assertEqual([], self.api.writes)
        expected = ["factory-queue: pr=42 paths=True reviews=True checks=True"]
        if differences:
            expected.append("factory-queue: pr=42 snapshot_differences=" + differences)
        if decisions:
            expected.append("factory-queue: pr=42 " + decisions)
        if stable:
            expected.append("factory-queue: pr=42 stable=" + stable)
        expected.append("factory-queue: pr=42 hold_reason=snapshot-mismatch")
        self.assertEqual(expected, output.getvalue().splitlines())

    def stable(self):
        return q.stable_line(self.api, self.api.pr, self.api.comments)

    def add_stable(self):
        line = self.stable()
        self.assertRegex(line, r"^Queue stable v1 snapshot=[0-9a-f]{64} comparison=[0-9a-f]{64}$")
        self.record["body"] += "\n" + line
        return line

    def test_stable_comparison_binds_each_author_and_still_holds(self):
        self.add_stable()
        self.assertEqual("eligible", self.api.scan())
        self.assertEqual([], self.api.writes)
        self.plan["author_association"] = "OWNER"
        self.parent["author_association"] = "COLLABORATOR"
        self.api.routes["issues/comments/61"]["author_association"] = "OWNER"
        agreed = "trust=agree approval=agree"
        self.check_hold(agreed, stable="agree")
        for comment in (self.parent, self.other):
            user = comment["user"]
            for field, value in (("id", 123), ("type", "Bot")):
                with self.subTest(comment=comment["id"], field=field):
                    comment["user"] = dict(user, **{field: value})
                    self.check_hold(agreed, stable="disagree")
            comment["user"] = user
        self.parent["author_association"] = "NONE"
        self.check_hold("trust=disagree approval=agree")

    def test_parent_plan_and_untrusted_or_stale_stable_line(self):
        self.item.update(issue=44, parents=[43])
        self.api.routes["issues/44"]["body"] = "Parent items: #43"
        self.api.routes["issues/43"]["body"] = "Synthetic parent"
        self.prepare_handoff()
        body = self.record["body"]
        self.add_stable()
        self.plan["author_association"] = "OWNER"
        self.check_hold("trust=agree approval=agree", stable="agree")
        self.api.comments.append(dict(self.record, id=79, body=body))
        self.api.comments.append(dict(self.record, id=80, author_association="NONE"))
        with patch.object(q, "checked_sample") as read:
            self.check_hold("trust=agree approval=agree")
            read.assert_not_called()

    def test_identity_validation_without_raw_comparison(self):
        for change in (dict(login=" "), dict(login=None), dict(type="Unknown"),
                       dict(id=True), dict(id=0), dict(association=""), dict(association=None)):
            with self.subTest(change=change):
                self.parent["user"] = dict(self.plan["user"], **change)
                self.parent["author_association"] = change.get("association", "MEMBER")
                authors = {}
                snapshot, _ = q.read_snapshot(self.api, self.item, authors)
                with self.assertRaises(q.Error):
                    q.stable_digest(self.item, snapshot, authors)

    def test_second_scheduled_read_changes_only_user_id(self):
        self.add_stable()
        self.plan["author_association"] = "OWNER"
        read = q.checked_sample

        def drift(*args):
            self.other["user"] = dict(self.other["user"], id=123)
            return read(*args)

        with patch.object(q, "checked_sample", side_effect=drift) as second:
            self.check_hold("trust=agree approval=agree")
            second.assert_called_once()

    def test_invalid_manual_identity(self):
        for user in (dict(login=" "), dict(login=None), dict(type="Unknown"), dict(id=-1)):
            self.parent["user"] = dict(self.plan["user"], **user)
            with self.assertRaises(q.Error):
                self.stable()
        self.parent["user"] = self.plan["user"]
        self.parent["author_association"] = ""
        with self.assertRaises(q.Error):
            self.stable()

    def test_stable_projection_preserves_fields_and_trust(self):
        def sample():
            authors = {}
            snapshot, _ = q.read_snapshot(self.api, self.item, authors)
            raw = q.digest(snapshot)
            projected = q.stable_digest(self.item, snapshot, authors)
            self.assertEqual(raw, q.digest(snapshot))
            return projected

        original = sample()
        self.parent["author_association"] = "OWNER"
        self.assertEqual(original, sample())
        self.parent["author_association"] = "NONE"
        self.assertNotEqual(original, sample())
        self.parent["author_association"] = "MEMBER"
        self.parent["user"] = dict(self.parent["user"], login="private-marker")
        self.assertNotEqual(original, sample())
        self.parent["user"] = self.plan["user"]
        self.assertEqual(original, sample())
        authors = {}
        snapshot, _ = q.read_snapshot(self.api, self.item, authors)
        self.assertNotEqual(original, q.stable_digest(dict(self.item, pr=84), snapshot, authors))
        for row in [snapshot["linked"][0], snapshot["issues"][0]["comments"][0]]:
            comment = authors[id(row)]
            for field, value in (("id", 123), ("type", "Bot")):
                alternate = dict(comment, user=dict(comment["user"], **{field: value}))
                self.assertNotEqual(original, q.stable_digest(self.item, snapshot, {**authors, id(row): alternate}))
        for row in [*snapshot["issues"], *snapshot["linked"], *snapshot["issues"][0]["comments"]]:
            for key in row.keys() - {"author_association"}:
                value = row[key]
                row[key] = [] if key == "comments" else "changed"
                with self.subTest(key=key):
                    self.assertNotEqual(original, q.stable_digest(self.item, snapshot, authors))
                row[key] = value

    def test_stable_missing_identity_and_invalid_baselines(self):
        body = self.record["body"]
        line = self.add_stable()
        self.plan["author_association"] = "OWNER"
        for user in (dict(id=True), dict(id=0), dict(type="")):
            old = self.parent["user"]
            self.parent["user"] = dict(old, **user)
            self.check_hold("trust=agree approval=agree")
            self.parent["user"] = old
        for invalid in (line + "\n" + line, line + " private-marker", line[:-1],
                        line.replace(self.item["snapshot"], "0" * 64)):
            self.record["body"] = body + "\n" + invalid
            with patch.object(q, "checked_sample") as read:
                self.check_hold("trust=agree approval=agree")
                read.assert_not_called()

    def test_same_reader_drift_or_failed_recheck_never_agrees(self):
        self.add_stable()
        self.plan["author_association"] = "OWNER"
        read = q.checked_sample

        def drift(*args):
            self.plan["author_association"] = "COLLABORATOR"
            return read(*args)

        with patch.object(q, "checked_sample", side_effect=drift):
            self.check_hold("trust=agree approval=agree")
        with patch.object(q, "current_approval", side_effect=[True, False]):
            self.check_hold("trust=agree approval=agree")
        with patch.object(q, "current_approval", return_value=False), patch.object(q, "checked_sample") as second:
            self.check_hold("trust=agree approval=disagree")
            second.assert_not_called()
        with patch.object(q, "checked_sample", side_effect=q.Error("private-marker")):
            self.check_hold("trust=agree approval=agree")
        self.api.env["FACTORY_QUEUE_ENABLED"] = "true"
        with patch.object(q, "checked_sample") as read:
            self.check_hold(differences=None)
            read.assert_not_called()

    def test_manual_baseline_requires_two_complete_matching_approved_reads(self):
        with self.assertRaises(q.Error):
            q.stable_line(self.api, self.api.pr, [])
        with self.assertRaises(q.Error):
            q.stable_line(self.api, dict(self.api.pr, body=""), self.api.comments)
        sample = q.checked_sample(self.api, self.api.pr, self.item, q.scope.extract_plan_link(
            self.api.pr["body"], q.REPO)[0])
        for second in (("a" * 64, sample[1]), (sample[0], "b" * 64)):
            with patch.object(q, "checked_sample", side_effect=[sample, second]), self.assertRaises(q.Error):
                self.stable()
        with patch.object(q, "current_approval", side_effect=[True, False]), self.assertRaises(q.Error):
            self.stable()
        self.parent["author_association"] = "OWNER"
        with self.assertRaises(q.Error):
            self.stable()
        self.api.routes["issues/44"]["labels"] = []
        with self.assertRaises(q.Error):
            self.stable()

    def test_association_change_and_loss_of_trust(self):
        self.plan["author_association"] = "OWNER"
        self.check_hold("trust=agree approval=agree")
        self.parent["author_association"] = "NONE"
        self.check_hold("trust=disagree approval=agree")
        self.plan["author_association"] = "NONE"
        self.check_hold("trust=disagree approval=disagree")

    def test_approval_on_parent_issue(self):
        self.item.update(issue=44, parents=[43])
        self.api.routes["issues/44"]["body"] = "Parent items: #43"
        self.api.routes["issues/43"]["body"] = "Synthetic parent"
        self.prepare_handoff()
        self.plan["author_association"] = "OWNER"
        self.check_hold("trust=agree approval=agree")

    def test_same_count_different_trusted_ids(self):
        self.plan["author_association"] = "NONE"
        self.other["author_association"] = "MEMBER"
        self.check_hold("trust=disagree approval=disagree")

    def test_approval_rechecked_and_failed_read_silent(self):
        def failed_read(*args):
            print("private-marker", file=sys.stderr)
            raise q.Error("private-marker")

        self.plan["author_association"] = "OWNER"
        with patch.object(q, "current_approval", return_value=False):
            self.check_hold("trust=agree approval=disagree")
        with patch.object(q, "current_approval", side_effect=failed_read):
            self.check_hold()

    def test_no_supplemental_reads_outside_scoped_shadow_mismatch(self):
        self.plan["author_association"] = "OWNER"
        with patch.object(q, "current_approval") as approval:
            for line in ("", self.line + "\n" + self.line, self.line + " private-marker",
                         self.line.replace(self.item["snapshot"], "0" * 64),
                         self.line.replace("pass", "fail")):
                self.record["body"] = self.original + "\n" + line
                self.check_hold()
            self.record["body"] = self.original.replace(self.item["snapshot"], "[") + "\n" + self.line
            self.check_hold()
            self.record["body"] = self.original + "\n" + self.line
            body = self.api.pr["body"]
            self.api.pr["body"] = body.replace("items/43/", "items/45/").replace("issues/43#", "issues/45#")
            with patch.object(q, "decision_line", wraps=q.decision_line) as compare:
                self.check_hold()
                compare.assert_not_called()
            self.api.pr["body"] = body
            self.parent["body"] += " changed"
            self.check_hold(differences="bodies,comment-author-association")
            self.parent["body"] = "private-marker"
            self.api.env["FACTORY_QUEUE_ENABLED"] = "true"
            self.check_hold(differences=None)
            approval.assert_not_called()


class ShadowComparison(unittest.TestCase):
    def setUp(self):
        self.api = Synthetic()
        self.api.env["FACTORY_QUEUE_ENABLED"] = "false"
        self.record = self.api.comments[0]
        self.original = self.record["body"]
        self.line = q.comparison_line(self.snapshot())
        self.record["body"] += "\n" + self.line

    def snapshot(self):
        return dict(issues=[q.issue_snapshot(self.api, n, 52)[0] for n in (43, 44)],
                    linked=[q.authority_comment(self.api, self.api.routes["issues/comments/61"], 52)])

    def check(self, differences=None, result="hold"):
        output = StringIO()
        with redirect_stdout(output), redirect_stderr(output):
            self.assertEqual(result, self.api.scan())
        self.assertEqual([], self.api.writes)
        expected = ["factory-queue: pr=42 paths=True reviews=True checks=True"]
        if differences:
            expected.append("factory-queue: pr=42 snapshot_differences=" + differences)
        if result == "hold":
            expected.append("factory-queue: pr=42 hold_reason=snapshot-mismatch")
        self.assertEqual(expected, output.getvalue().splitlines())

    def test_each_component_and_combined_changes(self):
        routes = self.api.routes
        changes = [
            ("issue-fields", lambda: routes["issues/44"].update(updated_at="2026-12-31T10:01:00Z")),
            ("labels", lambda: routes["issues/43"]["labels"].append(dict(name="private-marker"))),
            ("events", lambda: routes["issues/44/events"][0].update(id=800)),
            ("comment-metadata", lambda: routes["issues/43/comments"][0].update(author_association="OWNER")),
            ("bodies", lambda: routes["issues/43/comments"][0].update(body="private-marker")),
            ("reactions", lambda: routes["issues/comments/52/reactions"][0].update(id=81)),
        ]
        original = deepcopy(routes)
        for name, change in changes:
            with self.subTest(name=name):
                change()
                self.check(name)
                routes.update(deepcopy(original))
        for _, change in changes:
            change()
        self.check("issue-fields,labels,events,comment-metadata,bodies,reactions")

    def test_linked_comments_and_parent_bodies(self):
        linked = self.api.routes["issues/comments/61"]
        linked["body"] += " private-marker"
        self.check("bodies")
        linked["author_association"] = "COLLABORATOR"
        self.check("comment-metadata,bodies")
        linked["body"] += "\n" + q.scope.THUMBS_UP_LINE
        self.api.routes["issues/comments/61/reactions"] = self.api.routes["issues/comments/52/reactions"]
        self.check("comment-metadata,bodies,reactions")

    def test_detailed_metadata_fields(self):
        line = q.comparison_line(self.snapshot(), detailed=True)
        self.assertTrue(line.startswith("Queue comparison v2 "))
        self.record["body"] = self.original + "\n" + line
        self.check(result="eligible")
        comment = self.api.routes["issues/43/comments"][0]
        original = deepcopy(comment)
        changes = [
            ("comment-id", dict(id=50)),
            ("comment-created-at", dict(created_at="2026-12-31T09:59:59Z")),
            ("comment-updated-at", dict(updated_at="2026-12-31T10:00:01Z")),
            ("comment-login", dict(user=dict(comment["user"], login="private-marker"))),
            ("comment-author-association", dict(author_association="OWNER")),
        ]
        for name, change in changes:
            with self.subTest(name=name):
                comment.update(change)
                self.check(name)
                comment.update(original)
        comment.update(changes[1][1])
        self.api.routes["issues/comments/61"].update(author_association="COLLABORATOR")
        self.api.routes["issues/44"]["body"] = "private-marker"
        self.check("bodies,comment-created-at,comment-author-association")
        self.api.env["FACTORY_QUEUE_ENABLED"] = "true"
        self.check()

    def test_detailed_comparison_requires_one_complete_line(self):
        line = q.comparison_line(self.snapshot(), detailed=True)
        self.api.routes["issues/43/comments"][0].update(author_association="OWNER")
        for invalid in (line + "\n" + self.line, line.replace("comment-login=", "private-marker="),
                        line[:-1], line + " private-marker", line.replace("v2 ", "v1 ")):
            with self.subTest(invalid=invalid):
                self.record["body"] = self.original + "\n" + invalid
                self.check()

    def test_stale_component_digest_is_silent_when_full_snapshot_matches(self):
        replacement = "0" if self.line[-1] != "0" else "1"
        self.record["body"] = self.original + "\n" + self.line[:-1] + replacement
        self.check(result="eligible")

    def test_comparison_never_authorizes_or_blocks(self):
        self.record["body"] = self.original + "\n" + self.line.replace("labels=", "private-marker=")
        self.check(result="eligible")
        self.api.routes["issues/44"]["body"] = "private-marker"
        self.record["body"] = self.original + "\n" + q.comparison_line(self.snapshot())
        self.check()
        self.record["body"] = self.original + "\n" + self.line
        self.check("bodies")
        self.api.env["FACTORY_QUEUE_ENABLED"] = "true"
        self.check()
        self.api.env["FACTORY_QUEUE_TRIAL_PR"] = "99"
        self.check()

    def test_only_comparison_on_current_trusted_handoff(self):
        self.api.routes["issues/44"]["body"] = "private-marker"
        self.api.comments.append(dict(self.record, id=72, body=self.original))
        self.api.comments.append(dict(self.record, id=73, author_association="NONE"))
        self.check()
        self.api.comments[1]["body"] += "\n" + self.line
        self.check("bodies")

    def test_malformed_comparison_is_silent(self):
        self.api.routes["issues/44"]["body"] = "private-marker"
        for line in (self.line + "\n" + self.line, self.line.replace("v1 ", "v2 "),
                     self.line + " private-marker", self.line.replace("labels=", "events="),
                     self.line[:-1] + "X", self.line[:-1]):
            with self.subTest(line=line):
                self.record["body"] = self.original + "\n" + line
                self.check()


class HoldDiagnostics(unittest.TestCase):
    def assert_hold(self, api, reason):
        output = StringIO()
        with redirect_stdout(output), redirect_stderr(output):
            self.assertEqual("hold", api.scan())
        self.assertEqual([], api.writes)
        self.assertNotIn("private-marker", output.getvalue())
        self.assertEqual([f"factory-queue: pr=42 hold_reason={reason}"],
                         [line for line in output.getvalue().splitlines() if "hold_reason=" in line])

    def test_first_failed_gate_in_shadow_and_active_scans(self):
        def linked_confirmation(api):
            api.routes["issues/comments/61"]["body"] += "\n" + q.scope.THUMBS_UP_LINE
            api.routes["issues/comments/61/reactions"] = []

        cases = {
            "pr-state-or-head": lambda a: a.pr.update(state="closed"),
            "pr-identity": lambda a: a.pr.update(draft=True),
            "review-not-clear": lambda a: a.review.pull.update(isInMergeQueue=True),
            "checks-not-clear": lambda a: a.checks.pop(),
            "paths-excluded": lambda a: a.files[0].update(filename="scripts/private-marker"),
            "verdict": lambda a: a.pr["labels"].append(dict(name="verdict")),
            "hari-merge": lambda a: a.pr["labels"].append(dict(name="hari-merge")),
            "handoff-invalid": lambda a: a.comments[0].update(body="Queue authority v1 private-marker"),
            "plan-link-invalid": lambda a: a.pr.update(body="private-marker"),
            "parents-mismatch": lambda a: a.routes["issues/43"].update(body="private-marker"),
            "parent-not-ready": lambda a: a.routes["issues/44"]["labels"].clear(),
            "issue-not-ready": lambda a: a.routes["issues/43"]["labels"].clear(),
            "confirmation-missing": lambda a: a.routes["issues/comments/52/reactions"].clear(),
            "linked-comment-invalid": lambda a: a.routes["issues/comments/61"].update(body="private-marker"),
            "linked-confirmation-missing": linked_confirmation,
            "snapshot-mismatch": lambda a: a.routes["issues/44"].update(body="private-marker"),
            "plan-issue-mismatch": lambda a: a.pr.update(body=a.pr["body"].replace("items/43/", "items/45/").replace("issues/43#", "issues/45#")),
            "plan-or-approval-invalid": lambda a: a.routes["contents/items/43/plan-work.md?ref=" + J].update(content=""),
        }
        for enabled in ("true", "false"):
            for reason, change in cases.items():
                with self.subTest(reason=reason, enabled=enabled):
                    api = Synthetic()
                    api.env["FACTORY_QUEUE_ENABLED"] = enabled
                    change(api)
                    self.assert_hold(api, reason)

    def test_missing_clock_with_all_three_flags_true(self):
        api = Synthetic()
        api.now = q.stamp("2026-12-31T10:59:59Z")
        with patch.object(q, "review_status", return_value=(None, True)):
            self.assert_hold(api, "review-time-missing")

    def test_eligible_shadow_is_quiet_and_reservation_rechecks_report_drift(self):
        api = Synthetic()
        api.env["FACTORY_QUEUE_ENABLED"] = "false"
        output = StringIO()
        with redirect_stdout(output):
            self.assertEqual("eligible", api.scan())
        self.assertNotIn("hold_reason=", output.getvalue())
        self.assertEqual([], api.writes)

        api.env["FACTORY_QUEUE_ENABLED"] = "true"
        api.after_reservation = lambda: api.routes["issues/44"].update(body="private-marker")
        with redirect_stdout(output), self.assertRaises(q.Error):
            api.scan()
        self.assertEqual([RESERVE], api.writes)
        self.assertIn("hold_reason=snapshot-mismatch", output.getvalue())
        self.assertNotIn("private-marker", output.getvalue())


class QueueRace(unittest.TestCase):
    def test_malformed_and_conflicting_markers(self):
        for bodies in (["<!-- factory-queue:v1 invalid -->"], [DONE[2]["body"], RESERVE[2]["body"]],
                       [DONE[2]["body"], NOTICE[2]["body"]]):
            a = Synthetic()
            for i, body in enumerate(bodies):
                a.comments.append(dict(id=i+90, user=dict(login="github-actions[bot]", type="Bot"), body=body))
            with self.assertRaises(q.Error):
                a.scan()
            self.assertEqual([], a.writes)

    def test_legacy_terminal_and_invalid_uuid_records(self):
        for state in ("failed", "enqueued", "pending", "submitting uuid=" + U, "failed uuid=bad"):
            with self.subTest(state=state):
                a = Synthetic()
                a.comments.append(dict(id=88, user=dict(login="github-actions[bot]", type="Bot"),
                                       body=marker(state)[2]["body"]))
                if state in ("failed", "enqueued"):
                    self.assertEqual(state, a.scan())
                else:
                    with self.assertRaises(q.Error):
                        a.scan()
                self.assertEqual([], a.writes)
                self.assertEqual([], a.reads)

    def test_failure_log_is_bounded_and_emitted_once(self):
        conflict = "Merge conflict: the pull request could not be merged."
        for message, reason in ((conflict, "merge-conflict"),
                                ("Resource not accessible by integration", "integration-access"),
                                ("Pull request is not mergeable", "not-mergeable"),
                                ("Head branch was modified. Review and try the merge again.", "head-changed"),
                                (conflict + "\n::warning::private", "unknown"), (["private"], "unknown")):
            with self.subTest(reason=reason):
                a = Synthetic()
                output = StringIO()
                self.assertEqual("pending", a.scan())
                with redirect_stdout(output), redirect_stderr(output):
                    a.poll = dict(status="failed", details=dict(message=message, extra="private"))
                    self.assertEqual("failed", a.scan())
                    self.assertEqual("failed", a.scan())
                self.assertEqual(f"factory-queue: pr=42 request={U} failure_reason={reason}\n", output.getvalue())
                self.assertEqual([RESERVE, PUT, PENDING, marker("failed uuid=" + U)], a.writes)
                self.assertEqual(["pulls/42/merge-async/" + U], a.reads)

    def test_repeated_deliveries(self):
        a = Synthetic()
        self.assertEqual("pending", a.scan())
        self.assertEqual("pending", a.scan())
        a.poll = dict(status="enqueued", details={})
        self.assertEqual("enqueued", a.scan())
        self.assertEqual("enqueued", a.scan())
        self.assertEqual([RESERVE, PUT, PENDING, marker("enqueued uuid=" + U)], a.writes)
        self.assertEqual(["pulls/42/merge-async/" + U] * 2, a.reads)

    def test_already_queued_without_uuid(self):
        a = Synthetic()
        a.response = 200, {"status": "enqueued", "details": {"message": "Pull request is already in the merge queue."}}
        self.assertEqual("enqueued", a.scan())
        a.review.pull["isInMergeQueue"] = True
        self.assertEqual("enqueued", a.scan())
        self.assertEqual([RESERVE, PUT, DONE], a.writes)
        self.assertEqual([], a.reads)

    def test_failed_or_uncertain_never_retries(self):
        for error in ("403", "lost response"):
            a = Synthetic()
            a.response = q.Error(error)
            for _ in range(2):
                with self.assertRaises(q.Error):
                    a.scan()
            self.assertEqual([RESERVE, PUT], a.writes)
        a = Synthetic()
        a.scan()
        a.poll = dict(status="failed", details={})
        self.assertEqual("failed", a.scan())
        self.assertEqual("failed", a.scan())
        self.assertEqual([RESERVE, PUT, PENDING, marker("failed uuid=" + U)], a.writes)

    def test_recheck(self):
        for change in (lambda a: a.pr["head"].update(sha=J),
                       lambda a: a.routes["issues/43/comments"][1].update(body="withdrawn"),
                       lambda a: a.review.pull.update(isInMergeQueue=True),
                       lambda a: a.pr["labels"].append(dict(name="hari-merge"))):
            a = Synthetic()
            a.after_reservation = lambda: change(a)
            with self.assertRaises(q.Error):
                a.scan()
            self.assertEqual([RESERVE], a.writes)

    def test_authority_changes_prevent_writes(self):
        for change in (lambda a: a.routes["issues/44"].update(body="changed"),
                       lambda a: a.routes["issues/43"]["labels"].clear(),
                       lambda a: a.routes["issues/comments/52/reactions"].clear(),
                       lambda a: a.comments[0].update(author_association="NONE"),
                       lambda a: a.routes["issues/43/comments"][1].update(body="withdrawn")):
            a = Synthetic()
            change(a)
            self.assertEqual("hold", a.scan())
            self.assertEqual([], a.writes)

    def test_confirmation_identity_and_timestamp(self):
        for change in (dict(user=dict(login="haripraghash", type="User", id=1)),
                       dict(content="-1"), dict(created_at="2026-12-31T09:59:59Z")):
            a = Synthetic()
            a.comments = [authorized_pr(a.pr, a.routes, explicit=False)]
            a.routes["issues/comments/52/reactions"][0].update(change)
            self.assertEqual("hold", a.scan())
            self.assertEqual([], a.writes)

    def test_confirmation_after_edit_and_replacement_handoff(self):
        a = Synthetic()
        edited = "2026-12-31T10:00:01Z"
        a.comments = [authorized_pr(a.pr, a.routes, explicit=False, edited=edited)]
        reactions = a.routes["issues/comments/52/reactions"]
        self.assertEqual("hold", a.scan())  # Approval was edited after the reaction.
        reactions.clear()
        self.assertEqual("hold", a.scan())
        replacement = authorized_pr(a.pr, a.routes, explicit=False, edited=edited, reaction=78)
        a.routes["issues/comments/52/reactions"][0]["created_at"] = edited
        self.assertEqual("hold", a.scan())  # Old digest names the withdrawn reaction.
        unconfirmed = authorized_pr(a.pr, {}, explicit=False, edited=edited, reaction=None)
        a.comments.append(dict(unconfirmed, id=72))
        a.routes["issues/comments/52/reactions"].clear()
        self.assertEqual("hold", a.scan())
        self.assertEqual([], a.writes)
        a.comments.append(dict(replacement, id=73))
        a.routes["issues/comments/52/reactions"] = [
            dict(id=78, user=a.routes["issues/43"]["user"], created_at=edited, content="+1")]
        self.assertEqual("pending", a.scan())
        self.assertEqual([RESERVE, PUT, PENDING], a.writes)

    def test_direct_approval_requires_pinned_plan(self):
        commit_path = "commits/" + J
        file_path = "contents/items/43/plan-work.md?ref=" + J
        for path, change in ((commit_path, dict(sha=H)), (file_path, dict(path="items/43/other.md")),
                             (file_path, dict(type="dir")), (file_path, dict(content="/w==")),
                             (file_path, dict(content="YWJj"))):
            with self.subTest(path=path, change=change):
                a = Synthetic()
                a.routes[path].update(change)
                if "sha" in change or "path" in change:
                    with self.assertRaises(q.Error):
                        a.scan()
                else:
                    self.assertEqual("hold", a.scan())
                self.assertEqual([], a.writes)
        for missing in (commit_path, file_path):
            a = Synthetic()
            get = a.get

            def unavailable(path):
                if path == missing:
                    raise q.Error("unavailable")
                return get(path)

            with patch.object(a, "get", unavailable), self.assertRaises(q.Error):
                a.scan()
            self.assertEqual([], a.writes)

    def test_queue_rechecks_confirmation_and_plan_after_reservation(self):
        for change in (lambda a: a.routes["issues/comments/52/reactions"].clear(),
                       lambda a: a.routes["commits/" + J].update(sha=H),
                       lambda a: a.routes["contents/items/43/plan-work.md?ref=" + J].update(content="")):
            a = Synthetic()
            a.comments = [authorized_pr(a.pr, a.routes, explicit=False)]
            a.after_reservation = lambda: change(a)
            with self.assertRaises(q.Error):
                a.scan()
            self.assertEqual([RESERVE], a.writes)

    def test_no_reservation_for_missing_authority(self):
        a = Synthetic()
        handoff = a.comments.pop()
        self.assertEqual("hold", a.scan())
        self.assertEqual([], a.writes)
        a.comments.append(handoff)
        a.scan()
        self.assertEqual([RESERVE, PUT, PENDING], a.writes)


class TimeoutBoundary(unittest.TestCase):
    def test_scan_crossing_deadline(self):
        for lead in (1, 2, 10, 30, 60, 120):
            with self.subTest(seconds_before_deadline=lead):
                a = Synthetic()
                deadline = q.stamp("2026-12-31T11:00:00Z")
                a.now = deadline - q.timedelta(seconds=lead)
                a.review.comments = []
                original = a.log

                def read_log(job):
                    a.now = deadline + q.timedelta(seconds=1)
                    a.review.comments = [a.review.summary(updated="2026-12-31T11:00:00Z")]
                    return original(job)

                with patch.object(a, "log", read_log):
                    self.assertEqual("hold", a.scan())
                self.assertEqual([], a.writes)
                self.assertEqual("pending", a.scan())
                self.assertEqual([RESERVE, PUT, PENDING], a.writes)

    def test_silence_and_late_review(self):
        a = Synthetic()
        a.review.comments = []
        a.now = q.stamp("2026-12-31T10:59:59Z")
        self.assertEqual("hold", a.scan())
        self.assertEqual([], a.writes)
        a.now = q.stamp("2026-12-31T11:00:00Z")
        self.assertEqual("timeout", a.scan())
        a.now = q.stamp("2026-12-31T11:05:00Z")
        a.review.comments = [a.review.summary(updated=a.review.late)]
        self.assertEqual("timeout", a.scan())
        self.assertEqual([NOTICE], a.writes)
        for second, expected in (("00", [RESERVE, PUT, PENDING]), ("01", [NOTICE])):
            a = Synthetic()
            a.review.comments = [a.review.summary(updated="2026-12-31T11:00:" + second + "Z")]
            a.scan()
            self.assertEqual(expected, a.writes)

    def test_code_and_security_are_distinct(self):
        for code, security, receipt, expected in (
            ("completed", "pending", True, []), ("pending", "pending", False, [NOTICE]),
            ("pending", "completed", True, []), ("completed", "completed", True, [RESERVE, PUT, PENDING]),
        ):
            a = Synthetic()
            a.review.comments = [a.review.summary(code, security, updated=a.review.late)]
            if receipt:
                a.review.comments.append(a.review.receipt(a.review.early))
            a.comments.append(dict(id=89, user=dict(login="other", type="User"), **NOTICE[2]))
            a.scan()
            self.assertEqual(expected, a.writes)
        a = Synthetic()
        a.review.comments = []
        with patch.object(a, "graphql", side_effect=q.Error("unavailable")), self.assertRaises(q.Error):
            a.scan()
        self.assertEqual([], a.writes)


class EligibilityMatrix(unittest.TestCase):
    def test_holds(self):
        for change in (lambda a: a.pr.update(draft=True), lambda a: a.pr.update(state="closed"),
                       lambda a: a.pr["head"]["repo"].update(full_name="fork"),
                       lambda a: a.pr["base"].update(ref="other"),
                       lambda a: a.pr["labels"].append(dict(name="verdict")),
                       lambda a: a.pr["labels"].append(dict(name="hari-merge")),
                       lambda a: a.review.pull.update(isInMergeQueue=True),
                       lambda a: a.review.pull.update(autoMergeRequest={}),
                       lambda a: a.files[0].update(status="renamed", previous_filename="README.md")):
            a = Synthetic()
            change(a)
            self.assertEqual("hold", a.scan())
            self.assertEqual([], a.writes)
        for path in ("scripts/x.py", "infra/persistent/x.tf", "src/Parchwell.Verifier/x.csproj",
                     "docs/x.md", "CONTEXT.md"):
            a = Synthetic()
            a.files[0]["filename"] = path
            self.assertEqual("hold", a.scan())
            self.assertEqual([], a.writes)

    def test_reply_then_resolution_on_unchanged_head(self):
        a = Synthetic()
        a.review.inline = [dict(id=4, node_id="root", user=a.review.codex, original_commit_id=H,
                                body="![P2 Badge] question", created_at=a.review.early)]
        a.review.threads = [dict(isResolved=False, comments=dict(nodes=[dict(id="root")]))]
        self.assertEqual("hold", a.scan())
        a.review.inline.append(dict(id=5, in_reply_to_id=4, user={"login": "haripraghash-bot"},
                                    body="Done", author_association="MEMBER", created_at=a.review.late))
        self.assertEqual("hold", a.scan())
        self.assertEqual([], a.writes)
        a.review.threads[0]["isResolved"] = True
        self.assertEqual("pending", a.scan())
        self.assertEqual([RESERVE, PUT, PENDING], a.writes)

    def test_admitted_bot_approval_without_confirmation_line(self):
        for admitted in (True, False):
            a = Synthetic()
            if admitted:
                a.env["FACTORY_QUEUE_ADMITTED"] = "true"
                a.pr["labels"] = []
                a.files[0]["filename"] = "CONTEXT.md"
                a.commits = [commit("Claude")]
                a.runs[0]["head_branch"] = a.pr["head"]["ref"] = "claude/43-work"
            a.comments = [authorized_pr(a.pr, a.routes, explicit=False, reaction=None)]
            with patch.object(q, "authority_comment", wraps=q.authority_comment) as observed:
                self.assertFalse(q.authority(a, a.pr, a.comments))
                self.assertEqual(52, observed.call_args_list[1].args[2])
            self.assertEqual("hold", a.scan())
            self.assertEqual([], a.writes)
            a.comments = [authorized_pr(a.pr, a.routes, explicit=False)]
            self.assertEqual("pending", a.scan())
            self.assertEqual([RESERVE, PUT, PENDING], a.writes)

    def test_admission_requires_switch(self):
        a = Synthetic()
        a.pr["labels"] = []
        a.files[0]["filename"] = "CONTEXT.md"
        a.commits = [commit("Claude")]
        a.runs[0]["head_branch"] = a.pr["head"]["ref"] = "claude/43-work"
        self.assertEqual("hold", a.scan())
        self.assertEqual([], a.writes)
        a.env["FACTORY_QUEUE_ADMITTED"] = "true"
        self.assertEqual("pending", a.scan())
        self.assertEqual([RESERVE, PUT, PENDING], a.writes)

    def test_admission(self):
        for tool in ("Claude", "Antigravity", "Codex"):
            for path in ("docs/operations/x.md", "CONTEXT.md"):
                a = Synthetic()
                a.env.update(FACTORY_QUEUE_ADMITTED="true", FACTORY_QUEUE_ENABLED="false")
                a.files[0]["filename"] = path
                a.commits = [commit(tool)]
                a.runs[0]["head_branch"] = a.pr["head"]["ref"] = tool.lower() + "/43-work"
                expected = "hold" if tool == "Codex" and path == "CONTEXT.md" else "eligible"
                self.assertEqual(expected, a.scan())
                self.assertEqual([], a.writes)


class TrailerMatrix(unittest.TestCase):
    def test_remove_signal(self):
        hari = dict(id=32069184, type="User")
        merge = dict(commit(sha=J), parents=[{}, {}])
        untrailed = dict(commit(), author=hari, commit=dict(message="plain"))
        for commits in ([commit("Antigravity")], [merge, untrailed]):
            a = Synthetic()
            a.commits = commits
            a.review.pull["isInMergeQueue"] = True
            self.assertEqual("hold", a.scan())
            self.assertEqual("hold", a.scan())
            self.assertEqual([REMOVE], a.writes)

    def test_signal_and_replacement(self):
        hari = dict(id=32069184, type="User")
        self.assertFalse(q.same_vendor(dict(commit(), parents=[{}, {}])))
        self.assertFalse(q.same_vendor(dict(commit(), author=hari, commit=dict(message="plain"))))
        self.assertTrue(q.same_vendor(dict(commit(), author=hari)))
        self.assertTrue(q.same_vendor(dict(commit(), commit=dict(message="plain"))))
        a = Synthetic()
        a.pr["labels"] = []
        a.pr["labels"].append(dict(name="hari-merge"))
        a.commits = [commit("Claude", f"{i:040x}") for i in range(100)] + [commit()]
        a.commits[-1]["commit"]["message"] = "Title\n\ncO-AuThorED-bY: Codex X\nCo-Authored-By: Claude X"
        a.scan()
        a.scan()
        self.assertEqual([ADD], a.writes)
        for present in (True, False):
            a = Synthetic()
            if not present:
                a.pr["labels"] = []
            a.review.pull["isInMergeQueue"] = True
            initial = a.get("pulls/42")
            a.pr["head"]["sha"] = J
            if not present:
                with self.assertRaises(q.Error):
                    q.Scan(a, a.env, 42, H, lambda: a.now).run(initial)
            a.commits = [commit("Claude", J)]
            a.review.pull["headRefOid"] = J
            # The replacement just started verification. H's review cannot satisfy J.
            with patch.object(q, "verification", return_value=(q.stamp("2026-12-31T11:04:00Z"), False)):
                a.scan()
                a.scan()
            self.assertEqual([REMOVE] if present else [], a.writes)


class WorkflowBoundary(unittest.TestCase):
    def test_adapter_diagnostics(self):
        api = q.API("synthetic-secret")
        for size in (0, 1, 20, 99):
            for graphql in (True, False):
                with self.subTest(graphql=graphql, size=size):
                    body = {"errors": ["private"] * (size + 1), "data": {"ok": True}} if graphql else ["private"] * size
                    response = BytesIO(json.dumps(body).encode())
                    response.status = 200
                    response.headers = {"Link": '<next>; rel="next"'}
                    output = StringIO()
                    with patch.object(q.urllib.request, "urlopen", return_value=response), redirect_stderr(output):
                        with self.assertRaises(q.Error):
                            if graphql:
                                api.graphql("private", {})
                            else:
                                api.pages("pulls")
                    op = "POST graphql" if graphql else "GET pulls"
                    self.assertEqual(f"factory-queue: {op} status=200\n", output.getvalue())

    def test_graphql_data_required(self):
        api = q.API("synthetic")
        with patch.object(api, "request", return_value=(200, {})), redirect_stderr(StringIO()) as output:
            with self.assertRaises(q.Error):
                api.graphql("query", {})
            self.assertEqual("factory-queue: POST graphql status=200\n", output.getvalue())
        with patch.object(api, "request", return_value=(200, {"data": {"ok": True}})):
            self.assertEqual({"ok": True}, api.graphql("query", {}))

    def test_scan_exit_codes(self):
        for fail in (False, True):
            a = Synthetic()
            pages = a.pages

            def list_or_page(path, key=None):
                if path == "pulls?state=open&base=main":
                    return [{"number": 42}]
                return pages(path, key)

            if fail:
                a.response = q.Error("refused")
            output = StringIO()
            with patch.object(a, "pages", list_or_page), redirect_stdout(output), redirect_stderr(StringIO()):
                self.assertEqual(int(fail), q.run(a, a.env, lambda: a.now))
            result = "error" if fail else "pending"
            self.assertEqual(f"factory-queue: pr=42 head={H} result={result}", output.getvalue().splitlines()[-1])
            self.assertEqual([RESERVE, PUT] if fail else [RESERVE, PUT, PENDING], a.writes)

    def test_incomplete_final_page_diagnostic(self):
        api = q.API("synthetic-secret")
        for count in (0, 1, 2, 50, 99):
            jobs = [dict(id=i, name="private") for i in range(count)]
            for payload in (dict(total_count=count + 1, jobs=jobs), {}, {"jobs": [None]},
                            {"jobs": "private"}, {"jobs": [{"id": 1}, {"id": 1}]}):
                with self.subTest(count=count, keys=list(payload)):
                    response = BytesIO(json.dumps(payload).encode())
                    response.status, response.headers = 200, {}
                    output = StringIO()
                    with patch.object(q.urllib.request, "urlopen", return_value=response), redirect_stderr(output):
                        with self.assertRaises(q.Error):
                            api.pages("actions/runs/15/jobs?filter=private", "jobs")
                    self.assertEqual("factory-queue: GET actions/runs/15/jobs status=200\n", output.getvalue())

    def test_partial_and_repeated_pages(self):
        api = q.API("synthetic")
        page = [commit("Claude", f"{i:040x}") for i in range(100)]
        with patch.object(api, "get", side_effect=[page, [commit()]]) as get:
            self.assertTrue(any(map(q.same_vendor, api.pages("pulls/42/commits"))))
            get.assert_called_with("pulls/42/commits?per_page=100&page=2")
        with patch.object(api, "get", side_effect=[page, page]), self.assertRaises(q.Error):
            api.pages("pulls/42/commits")
        with patch.object(api, "get", return_value=dict(total_count=2, jobs=[dict(id=1)])), self.assertRaises(q.Error):
            api.pages("jobs", "jobs")

    def test_stale_workflow_and_incomplete_reads(self):
        for change in (lambda a: a.env.update(GITHUB_WORKFLOW_SHA=H),
                       lambda a: a.logs.update({1: None}),
                       lambda a: a.review.pull.update(headRefOid=J)):
            a = Synthetic()
            change(a)
            with self.assertRaises((q.Error, AttributeError)):
                a.scan()
            self.assertEqual([], a.writes)

    def test_scan_continues_after_an_incomplete_read(self):
        a = Synthetic()
        a.env["FACTORY_QUEUE_ENABLED"] = "false"
        pages = a.pages

        def list_or_page(path, key=None):
            if path == "pulls?state=open&base=main":
                return [{"number": 41}, {"number": 42}]
            return pages(path, key)

        output = StringIO()
        with patch.object(a, "pages", list_or_page), redirect_stdout(output), redirect_stderr(StringIO()):
            self.assertEqual(1, q.run(a, a.env, lambda: a.now))
        self.assertEqual(["factory-queue: pr=41 head=unknown result=error",
                          f"factory-queue: pr=42 head={H} result=eligible"],
                         [line for line in output.getvalue().splitlines() if " result=" in line])
        self.assertEqual([], a.writes)

    def test_shadow_and_trial(self):
        with patch.dict(q.os.environ, {}, clear=True):
            self.assertEqual(2, q.main())
        for env in (dict(FACTORY_QUEUE_ENABLED="false"), dict(FACTORY_QUEUE_TRIAL_PR="x"),
                    dict(FACTORY_QUEUE_TRIAL_PR="43"), dict(GITHUB_REF="refs/heads/other")):
            a = Synthetic()
            a.env.update(env)
            self.assertEqual("eligible", a.scan())
            a.pr["labels"].append(dict(name="hari-merge"))
            self.assertEqual("hold", a.scan())
            self.assertEqual([], a.writes)

    def test_trusted_workflow(self):
        text = (ROOT / ".github/workflows/factory-queue.yml").read_text()
        self.assertEqual(text, EXPECTED_WORKFLOW)
        self.assertNotIn("id-token", text)
        self.assertNotIn("pull_request.head", text)
        verification = (ROOT / ".github/workflows/dotnet-verification.yml").read_text()
        self.assertIn("      - name: Test factory queue\n"
                      "        run: python3 -I -m unittest discover -s scripts/tests -p test_factory_queue.py\n"
                      "      - name: Check gate jobs on a reused run", verification)


EXPECTED_WORKFLOW = """\
name: Factory queue

on:
  workflow_run:
    workflows: [.NET verification]
    types: [requested, completed]
  schedule:
    - cron: '*/5 * * * *'

concurrency:
  group: factory-queue
  cancel-in-progress: false

permissions:
  actions: read
  checks: read
  contents: write
  issues: write
  pull-requests: write

jobs:
  reconcile:
    if: github.repository == 'collaborationwithothers/eventhubs-kafka-dotnet' && github.ref == 'refs/heads/main'
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          ref: ${{ github.workflow_sha }}
          persist-credentials: false
      - name: Reconcile open pull requests
        env:
          GH_TOKEN: ${{ github.token }}
          FACTORY_QUEUE_ENABLED: ${{ vars.FACTORY_QUEUE_ENABLED }}
          FACTORY_QUEUE_TRIAL_PR: ${{ vars.FACTORY_QUEUE_TRIAL_PR }}
          FACTORY_QUEUE_ADMITTED: ${{ vars.FACTORY_QUEUE_ADMITTED }}
        run: python3 -I scripts/factory-queue.py
"""
