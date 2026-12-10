"""Exercise issue-context with synthetic GitHub REST fixtures and no network."""

from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "issue-context.py"
REPO = "collaborationwithothers/eventhubs-kafka-dotnet"
WEB = f"https://github.com/{REPO}"
API = f"repos/{REPO}"
REST = f"https://api.github.com/{API}"
ROLES = ("planning", "plan-check", "implementation", "control")
CAP = "Check cap extension: decided by the control session"
APPROVAL = "Plan approval: decided by the control session"
CONFIRM = "Confirmation: thumbs-up required"
SHA_A = "a" * 40
SHA_B = "b" * 40
NOTICE = "Evidence only. The session decides authority, adoption, approval and candidate selection."

# Reject unexpected routes and any invocation that could write to GitHub.
FAKE_GH = '''\
import json
from pathlib import Path
import sys

args = sys.argv[1:]
route = None
method = "GET"
include = False
valid = bool(args and args.pop(0) == "api")
while valid and args:
    arg = args.pop(0)
    if arg in ("--method", "-X", "--header", "-H") and args:
        value = args.pop(0)
        if arg in ("--method", "-X"):
            method = value
    elif arg in ("--include", "-i"):
        include = True
    elif arg.startswith("repos/") and route is None:
        route = arg
    else:
        valid = False
routes = json.loads(Path("routes.json").read_text(encoding="utf-8"))
allowed = valid and method == "GET" and route in routes
with Path("calls.jsonl").open("a", encoding="utf-8") as stream:
    print(json.dumps({"argv": sys.argv[1:], "route": route, "allowed": allowed}), file=stream)
if not allowed:
    sys.exit("unexpected gh invocation")
response = routes[route]
if "status" in response:
    status = response["status"]
    if include:
        print(f"HTTP/2.0 {status} Synthetic failure\\r\\n\\r\\n{{}}", end="")
    sys.exit(f"gh: synthetic-secret (HTTP {status})")
if include:
    print("HTTP/2.0 200 OK\\r\\n\\r\\n", end="")
print(json.dumps(response["value"]))
'''


def stamp(second=0):
    return f"2026-12-04T00:00:{second:02d}Z"


def user(login="haripraghash", account_id=500, user_type="User"):
    return {"login": login, "id": account_id, "type": user_type}


def comment_url(comment_id, number=7):
    return f"{WEB}/issues/{number}#issuecomment-{comment_id}"


def issue(number=7, body="Synthetic issue body", updated=0, association="OWNER"):
    return {
        "number": number, "url": f"{REST}/issues/{number}", "repository_url": REST,
        "html_url": f"{WEB}/issues/{number}", "user": user(),
        "author_association": association, "updated_at": stamp(updated), "body": body,
    }


def comment(comment_id, body, number=7, *, second=0, updated=None,
            association="OWNER", author=None):
    return {
        "id": comment_id, "issue_url": f"{REST}/issues/{number}",
        "html_url": comment_url(comment_id, number), "url": f"{REST}/issues/comments/{comment_id}",
        "user": user() if author is None else author, "author_association": association,
        "created_at": stamp(second), "updated_at": stamp(second if updated is None else updated),
        "body": body,
    }


def event(event_id, kind, second, actor=None):
    return {
        "id": event_id, "event": kind, "created_at": stamp(second),
        "actor": actor, "label": {"name": "ready-for-agent"},
    }


def reaction(reaction_id, second, login="hARIpRAGHASH", content="+1"):
    return {"id": reaction_id, "user": user(login), "content": content,
            "created_at": None if second is None else stamp(second)}


def linked_route(comment_id):
    return f"{API}/issues/comments/{comment_id}"


def pages(route, page=1):
    return f"{route}?per_page=100&page={page}"


class IssueContextTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.snapshot = self.root / "context.json"
        self.routes = {}
        stub = self.root / "gh"
        stub.write_text(f"#!{sys.executable}\n{FAKE_GH}", encoding="utf-8")
        stub.chmod(0o755)
        self.serve_issue(issue())

    def serve(self, route, value):
        self.routes[route] = {"value": value}

    def fail_route(self, route, status):
        self.routes[route] = {"status": status}

    def serve_pages(self, route, records):
        for offset in range(0, len(records) + 1, 100):
            self.serve(pages(route, offset // 100 + 1), records[offset:offset + 100])

    def serve_issue(self, record, comments=(), events=()):
        route = f"{API}/issues/{record['number']}"
        self.serve(route, record)
        self.serve_pages(f"{route}/comments", list(comments))
        self.serve_pages(f"{route}/events", list(events))

    def invoke(self, *args, status=0, write_failure=False, raw=False):
        route_file = self.root / "routes.json"
        route_file.write_text(json.dumps(self.routes), encoding="utf-8")
        call_file = self.root / "calls.jsonl"
        call_file.write_text("", encoding="utf-8")
        command = [sys.executable, str(SCRIPT)]
        if write_failure:
            # Exercise the CLI in a subprocess with a deterministic replace failure.
            launcher = (
                "import os, runpy, sys\n"
                "from pathlib import Path\n"
                "from unittest.mock import patch\n"
                "script = sys.argv[1]\n"
                "sys.argv = sys.argv[1:]\n"
                "sys.path.insert(0, str(Path(script).parent))\n"
                "with patch.object(os, 'replace', side_effect=OSError('synthetic-secret')):\n"
                "    runpy.run_path(script, run_name='__main__')\n"
            )
            command[1:1] = ["-c", launcher]
        previous = self.snapshot.read_bytes() if self.snapshot.exists() else None
        result = subprocess.run(
            [*command, *map(str, args)], cwd=self.root, capture_output=True,
            env={**os.environ, "PATH": f"{self.root}{os.pathsep}{os.environ['PATH']}",
                 "TMPDIR": str(self.root)}, check=False,
        )
        calls = [json.loads(line) for line in call_file.read_text().splitlines()]
        self.assertEqual([], [row["argv"] for row in calls if not row["allowed"]])
        self.calls = Counter(row["route"] for row in calls)
        stderr = {0: b"", 2: b"issue-context: invalid input", 3: b"issue-context: incomplete read"}
        self.assertEqual((status, stderr[status]), (result.returncode, result.stderr.rstrip(b"\n")))
        if status:
            self.assertEqual(b"", result.stdout)
            if previous is None:
                self.assertFalse(self.snapshot.exists())
            else:
                self.assertEqual(previous, self.snapshot.read_bytes())
            return None
        self.assertTrue(result.stdout.endswith(b"\n"))
        if raw:
            return result.stdout
        report = json.loads(result.stdout.decode("utf-8"))
        saved = json.loads(Path(report["snapshot"]).read_bytes())
        self.assertEqual(set(saved), {
            "version", "repository", "issue", "role", "parents", "read_comment_ids",
            "authority_comment_ids", "linked_decision_ids", "report",
        })
        self.assertEqual(set(report), {
            "version", "complete", "repository", "issue", "role", "snapshot", "issues",
            "comments", "events", "candidates", "reads", "confirmations", "changes",
            "reread_authority", "notice",
        })
        self.assertEqual(report, saved["report"])
        self.assertEqual((1, True, REPO, 7, NOTICE), (
            report["version"], report["complete"], report["repository"], report["issue"],
            report["notice"],
        ))
        keys = {
            "issues": "number updated_at user author_association trust body html_url",
            "comments": "issue id created_at updated_at user author_association trust html_url",
            "events": "issue id event created_at actor label",
            "candidates": "issue id kind heading html_url plan_links revisions commit_shas tool_lines comment_links",
            "reads": "issue id reason body html_url",
            "confirmations": "id required status reaction_id reaction_created_at",
            "changes": "kind issue id",
        }
        for field, schema in keys.items():
            for row in report[field]:
                self.assertEqual(set(schema.split()), set(row))
        read_keys = [(row["issue"], row["id"]) for row in report["reads"]]
        self.assertEqual(len(read_keys), len(set(read_keys)))
        order = [(row["issue"], row["id"] or 0, row["kind"]) for row in report["changes"]]
        self.assertEqual(sorted(set(order)), order)
        return report

    def catchup(self, *args, role="control", status=0, raw=False):
        return self.invoke("catchup", "--issue", 7, "--role", role,
                           "--snapshot", self.snapshot, *args, status=status, raw=raw)

    def refresh(self, *args, status=0, write_failure=False, raw=False):
        return self.invoke("refresh", "--snapshot", self.snapshot, *args,
                           status=status, write_failure=write_failure, raw=raw)

    def saved(self):
        return json.loads(self.snapshot.read_bytes())

    @staticmethod
    def by_id(report, field):
        return {row["id"]: row for row in report[field] if row["id"] is not None}

    @staticmethod
    def kinds(report):
        return {(row["id"], row["kind"]) for row in report["candidates"]}

    def assert_change(self, report, kind, number=7, record_id=None):
        self.assertIn({"kind": kind, "issue": number, "id": record_id}, report["changes"])

    def assert_read(self, report, record, reason):
        expected = {"id": record["id"], "issue": int(record["issue_url"].rsplit("/", 1)[1]),
                    "reason": reason, "body": record["body"], "html_url": record["html_url"]}
        self.assertEqual(expected, self.by_id(report, "reads")[record["id"]])

    def test_pagination_and_failure(self):
        route = f"{API}/issues/7"
        for count, page_count in ((0, 1), (99, 1), (100, 2), (101, 2)):
            with self.subTest(count=count):
                comments = [comment(n, "ordinary") for n in range(count, 0, -1)]
                events = [event(n, "labeled" if n % 2 else "closed", 0) for n in range(count, 0, -1)]
                self.serve_issue(issue(), comments, events)
                report = self.refresh() if self.snapshot.exists() else self.catchup()
                expected_calls = [route]
                for collection in ("comments", "events"):
                    expected_calls.extend(pages(f"{route}/{collection}", i)
                                          for i in range(1, page_count + 1))
                self.assertEqual(Counter(expected_calls), self.calls)
                self.assertEqual(list(range(1, count + 1)), [row["id"] for row in report["comments"]])
                self.assertEqual(list(range(1, count + 1, 2)), [row["id"] for row in report["events"]])

        comment_route = f"{route}/comments"
        self.fail_route(pages(comment_route, 2), 503)
        self.refresh(status=3)
        self.assertEqual(1, self.calls[pages(comment_route, 2)])
        self.serve(pages(comment_route, 2), {"message": "synthetic array mismatch"})
        self.refresh(status=3)
        for index in range(100):
            records = [comment(n, "ordinary") for n in range(index * 100 + 1, (index + 1) * 100 + 1)]
            self.serve(pages(comment_route, index + 1), records)
        self.refresh(status=3)
        self.assertEqual({pages(comment_route, n): 1 for n in range(1, 101)},
                         {route: count for route, count in self.calls.items() if route.startswith(comment_route)})

    def test_trust_in_every_category(self):
        bodies = {
            "decision": "## Decision\ntext",
            "approval": "## Approval\ntext",
            "control-decision": "## Control action\nEngineering choice: decided by the control session",
            "check-cap-extension": f"## Control action\n{CAP}",
            "control-plan-approval": f"## Control action\n{APPROVAL}",
            "plan": "## Synthetic contract-grade plan",
            "plan-check": "## Plan check",
            "tool": "Implement this with Codex.",
        }
        identities = (
            ("MEMBER", user(), "trusted"), ("OWNER", user(), "trusted"),
            ("COLLABORATOR", user(), "trusted"), ("NONE", user(), "untrusted"),
            ("OWNER", user("another-login", 199175422, "Bot"), "review-input"),
            ("NONE", user("chatgpt-codex-connector[bot]", 199175423, "Bot"), "untrusted"),
            ("NONE", user("chatgpt-codex-connector[bot]", 199175422, "User"), "untrusted"),
        )
        comments = []
        expected = set()
        trusts = {}
        for association, author, trust in identities:
            for kind, body in bodies.items():
                record_id = len(comments) + 1
                if trust == "trusted":
                    expected.add((record_id, kind))
                else:
                    body += f"\n{comment_url(999, 9)}"
                comments.append(comment(record_id, body, association=association, author=author))
                trusts[record_id] = trust
        missing = comment(100, f"## Decision\n{comment_url(999, 9)}")
        missing["user"] = {"login": "haripraghash"}
        del missing["author_association"]
        comments.append(missing)
        trusts[100] = "untrusted"
        self.serve_issue(issue(association="NONE"), comments)
        report = self.catchup()
        self.assertEqual(expected, self.kinds(report))
        metadata = self.by_id(report, "comments")
        self.assertEqual(trusts, {record_id: row["trust"] for record_id, row in metadata.items()})
        self.assertEqual({"login": "haripraghash", "id": None, "type": None}, metadata[100]["user"])
        self.assertIsNone(metadata[100]["author_association"])
        self.assertEqual("untrusted", report["issues"][0]["trust"])
        self.assertTrue(all(trusts[record_id] == "trusted" for record_id in self.by_id(report, "reads")))
        self.assertNotIn(linked_route(999), self.calls)
        for option in ("--read-comment", "--authority-comment", "--linked-decision"):
            with self.subTest(option=option):
                self.refresh(option, 100, status=2)

    def test_check_cap_extension_and_refresh(self):
        cap = comment(9, f"## Control action\n{CAP}")
        inline = comment(8, f"## Control action\nIndirect quote: {CAP}.")
        marked = comment(10, cap["body"], association="NONE")
        all_markers = comment(6, f"{cap['body']}\n{APPROVAL}\nEngineering choice: decided by the control session")
        for role in ROLES:
            with self.subTest(role=role):
                self.snapshot.unlink(missing_ok=True)
                self.serve_issue(issue(), [all_markers, inline, cap, marked])
                report = self.catchup("--authority-comment", 9, role=role)
                self.assertIn((9, "check-cap-extension"), self.kinds(report))
                self.assertNotIn((8, "check-cap-extension"), self.kinds(report))
                self.assertFalse(any(row["id"] == 10 for row in report["candidates"]))
                self.assertNotIn(10, self.by_id(report, "reads"))
                self.assert_read(report, cap, "authority-candidate")
                self.assertEqual({"check-cap-extension", "control-plan-approval", "control-decision"},
                                 {kind for record_id, kind in self.kinds(report) if record_id == 6})
                self.assert_read(report, all_markers, "authority-candidate")
        self.serve_issue(issue(), [all_markers, inline, marked])
        report = self.refresh()
        self.assert_change(report, "comment-deleted", record_id=9)
        self.assertTrue(report["reread_authority"])
        self.assertEqual([], self.saved()["authority_comment_ids"])
        self.assertNotIn(9, self.by_id(report, "reads"))

    def test_control_plan_approval_and_refresh(self):
        older = comment(9, "Older ordinary continuation", second=2)
        plan = comment(10, "## Synthetic contract-grade plan", second=3)
        check = comment(11, "## Plan check", second=4)
        approval = comment(12, f"## Control action\n{APPROVAL}\n"
                           f"[Plan]({plan['html_url']})\n[Plan check]({check['html_url']})\n"
                           f"Revision: R2\nSHA: {SHA_A}",
                           second=5)
        other = comment(13, f"## Control action\n{APPROVAL}", 8)
        newer = comment(14, "Newer ordinary continuation", second=8)
        inline = comment(4, f"## Control action\nQuoted here: {APPROVAL}.")
        marked = comment(15, other["body"], second=9, association="NONE")
        decision = comment(5, f"## Decision\nSee {other['html_url']}")
        records = [inline, decision, older, plan, check, approval, newer, marked]
        self.serve_issue(issue(), records)
        self.serve_issue(issue(8), [other])
        self.serve(linked_route(13), other)
        for role in ROLES:
            for source in ("parent", "link"):
                with self.subTest(role=role, source=source):
                    self.snapshot.unlink(missing_ok=True)
                    parents = ("--parent", 8) if source == "parent" else ()
                    report = self.catchup(*parents, role=role)
                    candidates = {row["id"]: row for row in report["candidates"]
                                  if row["kind"] == "control-plan-approval"}
                    self.assertEqual({12, 13}, candidates.keys())
                    self.assertEqual([plan["html_url"], check["html_url"]], candidates[12]["comment_links"])
                    self.assertEqual(["R2"], candidates[12]["revisions"])
                    self.assertEqual([SHA_A], candidates[12]["commit_shas"])
                    self.assert_read(report, approval, "authority-candidate")
                    self.assert_read(report, other, "authority-candidate" if parents else "linked-candidate")
                    self.assertEqual(int(not parents), self.calls[linked_route(13)])
                    self.assertNotIn(4, self.by_id(report, "reads"))
                    self.assertNotIn(15, self.by_id(report, "reads"))
                    if role in ("planning", "implementation"):
                        self.assert_read(report, newer, "continuation")
                    else:
                        self.assertNotIn(14, self.by_id(report, "reads"))
                    self.assertEqual(
                        {"id": 12, "required": False, "status": "not-requested",
                         "reaction_id": None, "reaction_created_at": None},
                        self.by_id(report, "confirmations")[12],
                    )
                    self.assertFalse(any("/reactions?" in route for route in self.calls))

        self.snapshot.unlink()
        self.serve_issue(issue(), [record for record in records if record["id"] != 14])
        report = self.catchup(role="planning")
        self.assert_read(report, older, "continuation")
        for transition in ("edited", "deleted", "marked"):
            with self.subTest(transition=transition):
                self.snapshot.unlink()
                self.serve_issue(issue(), records)
                self.catchup("--authority-comment", 12, "--linked-decision", 13)
                remaining = [record for record in records if record["id"] != 12]
                if transition == "edited":
                    changed = comment(12, "Now ordinary trusted text\r\n", second=5, updated=10)
                    remaining.append(changed)
                elif transition == "marked":
                    remaining.append({**approval, "author_association": "NONE"})
                self.serve_issue(issue(), remaining)
                report = self.refresh()
                expected = {"edited": "comment-edited", "deleted": "comment-deleted", "marked": "trust-changed"}
                self.assert_change(report, expected[transition], record_id=12)
                self.assertTrue(report["reread_authority"])
                self.assertEqual([], self.saved()["authority_comment_ids"])
                self.assert_read(report, decision, "authority-replay")
                self.assert_read(report, other, "authority-replay")
                if transition == "edited":
                    self.assert_read(report, changed, "edited-authority")
                else:
                    self.assertNotIn(12, self.by_id(report, "reads"))

    def test_stacked_handoff_explicit_selection(self):
        author = user("haripraghash-bot", 303996504, "Bot")
        handoff = comment(10, "Stacked branch: codex/synthetic-child\nPending check", second=1,
                          author=author, association="COLLABORATOR")
        newer = comment(11, "Newer ordinary handoff", second=2)
        self.serve_issue(issue(), [handoff, newer])
        report = self.catchup("--read-comment", 10, "--read-comment", 10, role="implementation")
        self.assert_read(report, handoff, "selected")
        self.assert_read(report, newer, "continuation")
        self.assertEqual([10], self.saved()["read_comment_ids"])
        self.assertEqual(stamp(1), self.by_id(report, "comments")[10]["updated_at"])
        edited = {**handoff, "body": handoff["body"] + "\nNew evidence", "updated_at": stamp(3)}
        self.serve_issue(issue(), [edited, newer])
        report = self.refresh()
        self.assert_read(report, edited, "selected")
        self.assert_read(report, newer, "continuation")
        self.assert_change(report, "comment-edited", record_id=10)
        self.assertNotIn("selected_stacked_candidate", report)
        self.serve_issue(issue(), [newer])
        report = self.refresh()
        self.assert_change(report, "comment-deleted", record_id=10)
        self.assertNotIn(10, self.by_id(report, "reads"))
        self.assertEqual([], self.saved()["read_comment_ids"])

    def test_candidates_are_not_selection(self):
        plan_a = f"{WEB}/blob/main/items/7/plan-r1.md"
        plan_b = f"{WEB}/blob/main/items/7/plan-r2.md"
        old = comment(1, f"## Synthetic contract-grade plan\nRevision: R1\n[Plan file]({plan_a})\nSHA: {SHA_A}",
                      second=1)
        approval = comment(2, f"## Approval\n{old['html_url']}", second=2)
        new = comment(3, f"## Synthetic contract-grade plan\nRevision: R2\n[Plan file]({plan_b})\n"
                      f"SHA: {SHA_B}\nPrior SHA: {SHA_A}", second=3)
        legacy = comment(4, "## Synthetic implementation-grade plan (legacy)", second=4)
        self.serve_issue(issue(), [legacy, new, approval, old])
        report = self.catchup()
        candidates = self.by_id(report, "candidates")
        self.assertEqual({(1, "plan"), (2, "approval"), (3, "plan"), (4, "plan")}, self.kinds(report))
        self.assertEqual(["R1"], candidates[1]["revisions"])
        self.assertEqual(["R2"], candidates[3]["revisions"])
        self.assertEqual([plan_a], candidates[1]["plan_links"])
        self.assertEqual([plan_b], candidates[3]["plan_links"])
        self.assertEqual([SHA_A], candidates[1]["commit_shas"])
        self.assertCountEqual([SHA_B, SHA_A], candidates[3]["commit_shas"])
        self.assertEqual({2}, self.by_id(report, "reads").keys())
        self.assertTrue({"approved", "selected_plan", "assigned_tool"}.isdisjoint(report))

    def test_role_bodies(self):
        decision = comment(1, "## Decision\r\n\r\nVerbatim \u00e9vidence.  ")
        plan = comment(2, "## Synthetic contract-grade plan\nCodex can read the evidence.", second=1)
        check = comment(3, "## Plan check\nA Claude Code review checked the contract.", second=2)
        continuation = comment(4, "Ordinary continuation", second=3)
        marked = comment(5, "Marked newer continuation", second=4, association="NONE")
        tool = comment(6, "Implement this with Codex.", second=1)
        self.serve_issue(issue(), [decision, plan, check, continuation, marked, tool])
        parent_handoff = comment(8, "Newer parent continuation", 8, second=15)
        self.serve_issue(issue(8), [parent_handoff])
        for role in ROLES:
            with self.subTest(role=role):
                self.snapshot.unlink(missing_ok=True)
                report = self.catchup("--parent", 8, role=role)
                candidates = self.by_id(report, "candidates")
                self.assertEqual(["Codex can read the evidence."], candidates[2]["tool_lines"])
                self.assertEqual(["A Claude Code review checked the contract."], candidates[3]["tool_lines"])
                expected = {1, 4} if role in ("planning", "implementation") else {1}
                if role == "implementation":
                    expected.add(6)
                    self.assert_read(report, tool, "selected")
                self.assertEqual(expected, self.by_id(report, "reads").keys())
                self.assert_read(report, decision, "authority-candidate")
                report = self.refresh("--read-comment", 2)
                self.assertEqual(expected | {2}, self.by_id(report, "reads").keys())
                self.assert_read(report, plan, "selected")

    def test_tool_and_label_order(self):
        first = comment(1, "Use cOdEx to implement this item.", second=9)
        second = comment(2, "Use Claude Code to implement this item.", second=11)
        parent = comment(3, "Use Codex to implement the parent item.", 8, second=8)
        actor = user()
        self.serve_issue(issue(), [second, first], [event(13, "labeled", 13, actor),
                                                    event(12, "unlabeled", 12, actor),
                                                    event(10, "labeled", 10, actor)])
        self.serve_issue(issue(8), [parent], [event(8, "labeled", 8)])
        for role in ROLES:
            with self.subTest(role=role):
                self.snapshot.unlink(missing_ok=True)
                report = self.catchup("--parent", 8, role=role)
                candidates = {row["id"]: row for row in report["candidates"] if row["kind"] == "tool"}
                self.assertEqual({1, 2, 3}, candidates.keys())
                for record in (first, second, parent):
                    self.assertEqual([record["body"]], candidates[record["id"]]["tool_lines"])
                self.assertEqual([(3, stamp(8)), (1, stamp(9)), (2, stamp(11))],
                                 [(row["id"], row["created_at"]) for row in report["comments"]])
                self.assertEqual([(8, "labeled", stamp(8)), (10, "labeled", stamp(10)),
                                  (12, "unlabeled", stamp(12)), (13, "labeled", stamp(13))],
                                 [(row["id"], row["event"], row["created_at"]) for row in report["events"]])
                self.assertIsNone(report["events"][0]["actor"])
                self.assertEqual(actor, report["events"][1]["actor"])
                expected = {1, 2, 3} if role == "implementation" else ({2} if role == "planning" else set())
                self.assertEqual(expected, self.by_id(report, "reads").keys())
                self.assertNotIn("assigned_tool", report)

    def test_links_are_bounded_evidence(self):
        b_url = comment_url(2, 8)
        c_url = comment_url(3, 9)
        external = "https://github.com/another/repository/issues/8#issuecomment-99"
        attachment = f"{WEB}/files/123/archive.zip"
        pull_review = f"{WEB}/pull/8#pullrequestreview-100"
        ordinary = comment(4, "Ordinary linked note", 8)
        marked = comment(5, f"## Decision\n{comment_url(999, 8)}", 8, association="NONE")
        a = comment(1, f"## Decision\n[{b_url}]({b_url}) and {b_url} {external} {attachment} {pull_review}\n"
                    f"{ordinary['html_url']} {marked['html_url']}")
        b = comment(2, f"## Approval\n{a['html_url']} {c_url}", 8)
        c = comment(3, "## Decision\nNested adoption", 9)
        self.serve_issue(issue(), [a])
        for target in (b, c, ordinary, marked):
            self.serve(linked_route(target["id"]), target)
        report = self.catchup()
        self.assertEqual({1, 2, 4, 5}, self.by_id(report, "comments").keys())
        self.assertEqual([b_url, ordinary["html_url"], marked["html_url"]],
                         self.by_id(report, "candidates")[1]["comment_links"])
        self.assertEqual({1, 2}, self.by_id(report, "reads").keys())
        self.assert_read(report, b, "linked-candidate")
        self.assertEqual(1, self.calls[linked_route(2)])
        self.assertEqual(0, self.calls[linked_route(3)])
        self.assertEqual(0, self.calls[linked_route(999)])
        self.assertEqual([], self.saved()["linked_decision_ids"])
        self.fail_route(linked_route(3), 404)
        self.refresh("--linked-decision", 2, "--linked-decision", 3, status=3)
        self.serve(linked_route(3), c)
        report = self.refresh("--linked-decision", 2, "--linked-decision", 3, "--read-comment", 4)
        self.assertEqual({1, 2, 3, 4, 5}, self.by_id(report, "comments").keys())
        self.assertEqual(c["body"], self.by_id(report, "reads")[3]["body"])
        self.assert_read(report, ordinary, "selected")
        self.assertEqual([2, 3], self.saved()["linked_decision_ids"])
        self.assertEqual(1, self.calls[linked_route(2)])
        self.assertEqual(1, self.calls[linked_route(3)])
        self.assertEqual(0, self.calls[linked_route(1)])
        self.fail_route(linked_route(3), 403)
        self.refresh(status=3)
        self.fail_route(linked_route(3), 404)
        report = self.refresh()
        self.assert_change(report, "linked-deleted", number=9, record_id=3)
        self.assertNotIn(3, self.by_id(report, "reads"))
        self.assertEqual([2], self.saved()["linked_decision_ids"])
        self.snapshot.unlink()
        self.catchup("--linked-decision", 2, "--linked-decision", 3, status=3)
        self.fail_route(linked_route(2), 404)
        self.catchup("--read-comment", 2, status=3)

    def test_refresh_linked_authority_after_referring_link_is_removed(self):
        target = comment(2, "## Approval\nSynthetic linked approval", 8)
        decision = comment(1, f"## Decision\nSee {target['html_url']}")
        self.serve_issue(issue(), [decision])
        self.serve(linked_route(2), target)
        self.assert_read(self.catchup(), target, "linked-candidate")
        self.assertEqual([], self.saved()["linked_decision_ids"])

        self.serve_issue(issue(), [{**decision, "body": "## Decision\nSource link removed.",
                                    "updated_at": stamp(2)}])
        updated = {**target, "body": "## Approval\nUpdated synthetic approval.",
                   "updated_at": stamp(2)}
        self.serve(linked_route(2), updated)
        report = self.refresh()
        self.assert_change(report, "linked-edited", number=8, record_id=2)
        self.assert_read(report, updated, "linked-candidate")
        self.assertEqual([], self.saved()["linked_decision_ids"])

        self.fail_route(linked_route(2), 404)
        report = self.refresh()
        self.assert_change(report, "linked-deleted", number=8, record_id=2)
        self.assertNotIn(2, self.by_id(report, "reads"))
        self.assertEqual([], self.refresh()["changes"])

    def test_clear_final_declared_parent(self):
        parent = comment(2, "## Approval\nSynthetic parent approval", 8)
        self.serve_issue(issue())
        self.serve_issue(issue(8), [parent])
        self.assert_read(self.catchup("--parent", 8), parent, "authority-candidate")
        self.assertEqual([8], self.saved()["parents"])
        self.assert_read(self.refresh(), parent, "authority-candidate")

        report = self.refresh("--parent")
        self.assertEqual([], self.saved()["parents"])
        self.assertEqual([7], [row["number"] for row in report["issues"]])
        self.assert_change(report, "parent-removed", number=8)
        self.assertNotIn(2, self.by_id(report, "reads"))
        self.assertEqual([], self.refresh()["changes"])

    def test_linked_comment_deleted_from_same_issue(self):
        target = comment(2, "## Approval\nSynthetic target")
        decision = comment(1, f"## Decision\nSee {target['html_url']}")
        self.serve_issue(issue(), [decision, target])
        self.catchup("--linked-decision", 2)
        self.serve_issue(issue(), [decision])
        self.fail_route(linked_route(2), 404)
        report = self.refresh()
        self.assert_change(report, "linked-deleted", record_id=2)
        self.assert_change(report, "comment-deleted", record_id=2)
        self.assertTrue(report["reread_authority"])
        self.assertNotIn(2, self.by_id(report, "reads"))
        for _ in range(2):
            repeated = self.refresh()
            self.assertEqual([], repeated["changes"])
            self.assertFalse(repeated["reread_authority"])
            self.assertNotIn(2, self.by_id(repeated, "comments"))

    def test_same_timestamp_edit_changes_continuation_selection(self):
        older = comment(1, "Older ordinary context", second=1)
        newer = comment(2, "Newer ordinary context", second=2)
        self.serve_issue(issue(), [older, newer])
        self.assert_read(self.catchup(role="planning"), newer, "continuation")
        edited = {**newer, "body": "## Synthetic contract-grade plan\nRevision: R2"}
        self.serve_issue(issue(), [older, edited])
        report = self.refresh()
        self.assert_change(report, "comment-edited", record_id=2)
        self.assertIn((2, "plan"), self.kinds(report))
        self.assertNotIn(2, self.by_id(report, "reads"))
        self.assert_read(report, older, "continuation")

    def test_confirmation_boundary(self):
        candidate = comment(1, f"## Decision\n  {CONFIRM}  \nSynthetic confirmation", updated=10)
        no_marker = comment(2, f"## Decision\nInline occurrence of {CONFIRM}.")
        self.serve_issue(issue(), [candidate, no_marker])
        route = f"{linked_route(1)}/reactions"
        cases = (
            ([reaction(9, 9)], None), ([reaction(10, 10)], 10), ([reaction(11, 11)], 11),
            ([reaction(12, 11, login="someone-else")], None),
            ([reaction(13, 11, content="-1")], None), ([reaction(14, None)], None),
            ([reaction(2, 11), reaction(4, 10), reaction(3, 10)], 3),
        )
        for records, winner in cases:
            with self.subTest(records=records):
                self.serve_pages(route, records)
                report = self.refresh() if self.snapshot.exists() else self.catchup()
                confirmed_at = next((row["created_at"] for row in records if row["id"] == winner), None)
                self.assertEqual([
                    {"id": 1, "required": True, "status": "confirmed" if winner else "unconfirmed",
                     "reaction_id": winner, "reaction_created_at": confirmed_at},
                    {"id": 2, "required": False, "status": "not-requested",
                     "reaction_id": None, "reaction_created_at": None},
                ], sorted(report["confirmations"], key=lambda row: row["id"]))
                self.assertEqual(1, self.calls[pages(route)])
                self.assertEqual(0, self.calls[pages(f"{linked_route(2)}/reactions")])
        self.serve_pages(route, [reaction(n, 9) for n in range(1, 101)] + [reaction(101, 10)])
        report = self.refresh()
        self.assertEqual(101, self.by_id(report, "confirmations")[1]["reaction_id"])
        self.assertEqual(1, self.calls[pages(route, 2)])
        self.fail_route(pages(route), 503)
        self.refresh(status=3)

    def test_reactions_without_comment_edit(self):
        decision = comment(1, f"## Decision\n{CONFIRM}", updated=10)
        self.serve_issue(issue(), [decision])
        route = f"{linked_route(1)}/reactions"
        self.serve_pages(route, [])
        report = self.catchup()
        for reactions, expected in (([reaction(5, 10)], "confirmed"), ([], "unconfirmed")):
            with self.subTest(expected=expected):
                self.serve_pages(route, reactions)
                refresh = self.refresh()
                self.assertEqual(report["comments"], refresh["comments"])
                self.assertEqual([{"kind": "reaction-changed", "issue": 7, "id": 1}], refresh["changes"])
                self.assertEqual(expected, self.by_id(refresh, "confirmations")[1]["status"])
                self.assertEqual(1, self.calls[pages(route)])

    def test_refresh_authority_withdrawal(self):
        earlier = comment(1, "## Decision\nEarlier decision")
        later = comment(2, "## Approval\nLater approval", second=1)
        for transition in ("deleted", "edited", "marked"):
            with self.subTest(transition=transition):
                self.snapshot.unlink(missing_ok=True)
                self.serve_issue(issue(), [earlier, later])
                self.catchup("--authority-comment", 1, "--authority-comment", 2)
                current = [earlier]
                if transition == "edited":
                    edited = {**later, "body": "Ordinary edit", "updated_at": stamp(2)}
                    current.append(edited)
                if transition == "marked":
                    current.append({**later, "author_association": "NONE"})
                self.serve_issue(issue(), current)
                report = self.refresh()
                expected = {"deleted": "comment-deleted", "edited": "comment-edited", "marked": "trust-changed"}
                self.assert_change(report, expected[transition], record_id=2)
                self.assertEqual([1], self.saved()["authority_comment_ids"])
                self.assertTrue(report["reread_authority"])
                self.assert_read(report, earlier, "authority-replay")
                if transition == "edited":
                    self.assert_read(report, edited, "edited-authority")
                else:
                    self.assertNotIn(2, self.by_id(report, "reads"))
                if transition == "marked":
                    self.assertEqual("untrusted", self.by_id(report, "comments")[2]["trust"])

    def test_parents_and_linked_refresh(self):
        linked = comment(9, "## Approval\nLinked authority", 12)
        parent = comment(8, "## Decision\nParent authority", 8)
        decision = comment(1, f"## Decision\n{linked['html_url']}")
        plan = comment(2, "## Synthetic contract-grade plan")
        self.serve(linked_route(9), linked)
        self.serve_issue(issue(), [decision, plan], [event(21, "labeled", 1)])
        self.serve_issue(issue(8), [parent])
        self.catchup("--parent", 8, "--linked-decision", 9, "--read-comment", 2)
        linked = {**linked, "body": "## Approval\nChanged linked text", "updated_at": stamp(2)}
        parent = {**parent, "body": "## Decision\nChanged parent text", "updated_at": stamp(2)}
        plan = {**plan, "body": "## Synthetic contract-grade plan\r\nChanged plan", "updated_at": stamp(2)}
        decision = {**decision, "body": "## Decision\nRemoved the link", "updated_at": stamp(2)}
        self.serve(linked_route(9), linked)
        self.serve_issue(issue(body="Changed child body", updated=2), [decision, plan],
                         [event(22, "unlabeled", 2)])
        self.serve_issue(issue(8), [parent])
        report = self.refresh()
        self.assert_change(report, "issue-edited")
        self.assert_change(report, "comment-edited", record_id=1)
        self.assert_change(report, "comment-edited", record_id=2)
        self.assert_change(report, "event-deleted", record_id=21)
        self.assert_change(report, "event-added", record_id=22)
        self.assert_change(report, "comment-edited", number=8, record_id=8)
        self.assert_change(report, "linked-edited", number=12, record_id=9)
        self.assertEqual([8], self.saved()["parents"])
        self.assertEqual(1, self.calls[linked_route(9)])
        self.assertEqual("Changed child body", next(row["body"] for row in report["reads"] if row["issue"] == 7
                                                    and row["id"] is None))
        self.assertEqual(linked["body"], self.by_id(report, "reads")[9]["body"])
        self.assert_read(report, parent, "authority-candidate")
        self.assert_read(report, plan, "selected")
        other = comment(10, "## Decision\nNew parent authority", 10)
        self.serve_issue(issue(10, body="New parent body"), [other])
        report = self.refresh("--parent", 8, "--parent", 10, "--parent", 10)
        self.assert_change(report, "parent-added", number=10)
        self.assertEqual([8, 10], self.saved()["parents"])
        self.assert_read(report, other, "authority-candidate")
        self.assertEqual("New parent body", next(row["body"] for row in report["issues"] if row["number"] == 10))
        report = self.refresh("--parent", 10)
        self.assert_change(report, "parent-removed", number=8)
        self.assertEqual([10], self.saved()["parents"])
        self.assertEqual([9], self.saved()["linked_decision_ids"])
        self.assertNotIn(8, self.by_id(report, "reads"))
        self.assertFalse(any(row["issue"] == 8 for row in report["reads"]))
        self.assertNotIn("parent_adoptions", report)

    def test_unchanged_refresh(self):
        report = self.catchup()
        self.assertEqual([], report["comments"])
        self.assertEqual([], report["changes"])
        original_stat = self.snapshot.stat()
        self.assertEqual(report, self.refresh())
        self.assertFalse(report["reread_authority"])
        self.assertNotEqual(original_stat.st_ino, self.snapshot.stat().st_ino)
        args = ("catchup", "--issue", 7, "--role", "planning")
        first = Path(self.invoke(*args)["snapshot"])
        second = Path(self.invoke(*args)["snapshot"])
        self.assertEqual(self.root, first.parent)
        self.assertEqual(self.root, second.parent)
        self.assertNotEqual(first, second)

    def test_snapshot_failures_and_limits(self):
        self.refresh(status=2)
        self.invoke("catchup", "--iss", 7, "--role", "control", status=2)
        self.invoke("catchup", "--issue", 0, "--role", "control", status=2)
        self.invoke("catchup", "--issue", 7, "--role", "reviewer", status=2)
        paths = [Path("relative.json"), SCRIPT.parents[1] / "synthetic-context.json",
                 self.root / "missing-parent" / "context.json"]
        target = self.root / "link-target.json"
        target.write_bytes(b"target sentinel")
        symlink = self.root / "symlink.json"
        symlink.symlink_to(target)
        paths.append(symlink)
        repo_alias = self.root / "repo-alias"
        repo_alias.symlink_to(SCRIPT.parents[1], target_is_directory=True)
        paths.append(repo_alias / "synthetic-context.json")
        for path in paths:
            with self.subTest(path=path):
                self.invoke("catchup", "--issue", 7, "--role", "control", "--snapshot", path, status=2)
        self.assertEqual(b"target sentinel", target.read_bytes())
        self.catchup()
        good = self.snapshot.read_bytes()
        self.catchup(status=2)
        saved = self.saved()
        invalid = (b"{", json.dumps({**saved, "version": 2}).encode(),
                   json.dumps({**saved, "repository": "another/repository"}).encode())
        for data in invalid:
            with self.subTest(data=data[:32]):
                self.snapshot.write_bytes(data)
                self.refresh(status=2)
        self.snapshot.write_bytes(good)
        for option in ("--read-comment", "--authority-comment", "--linked-decision"):
            with self.subTest(option=option):
                self.refresh(option, 999, status=2)
        self.refresh(status=3, write_failure=True)
        self.assertEqual(good, self.snapshot.read_bytes())

        for number in range(101, 122):
            self.serve_issue(issue(number))
        for count, status in ((19, 0), (20, 0), (21, 3)):
            with self.subTest(parents=count):
                args = [value for index in range(count) for value in ("--parent", 101 + index)]
                self.refresh(*args, status=status)
                if not status:
                    self.assertEqual(list(range(101, 101 + count)), self.saved()["parents"])
        linked = [comment(number, "Ordinary linked text", 8) for number in range(101, 202)]
        for record in linked:
            self.serve(linked_route(record["id"]), record)
        for count, status in ((99, 0), (100, 0), (101, 3)):
            with self.subTest(links=count):
                body = "## Decision\n" + "\n".join(record["html_url"] for record in linked[:count])
                self.serve_issue(issue(), [comment(1, body)])
                report = self.refresh(status=status)
                if not status:
                    self.assertEqual(count, sum(self.calls[linked_route(row["id"])] for row in linked))
                    self.assertEqual(count + 1, len(report["comments"]))

    def test_remote_identity_and_required_fields(self):
        self.catchup()
        root = f"{API}/issues/7"
        route = pages(f"{root}/comments")
        valid = comment(1, "## Decision\nSynthetic text")
        for field, value in (("id", 0), ("updated_at", None), ("created_at", "unknown"),
                             ("issue_url", "https://api.github.com/repos/another/repo/issues/7")):
            with self.subTest(field=field):
                self.serve(route, [{**valid, field: value}])
                self.refresh(status=3)
        missing_body = {key: value for key, value in valid.items() if key != "body"}
        self.serve(route, [missing_body])
        self.refresh(status=3)
        self.serve(route, [valid])
        self.serve(root, {key: value for key, value in issue().items() if key != "body"})
        self.refresh(status=3)

        self.serve(root, issue())
        target = comment(7, "## Decision\nSynthetic target", 8)
        self.serve(route, [comment(1, f"## Decision\nSee {target['html_url']}")])
        without_issue_identity = {key: value for key, value in target.items()
                                  if key not in {"issue_url", "html_url"}}
        without_issue_identity["url"] = f"https://api.github.com/{linked_route(7)}"
        self.serve(linked_route(7), without_issue_identity)
        self.refresh(status=3)

        self.serve(route, [valid])
        self.serve(root, {**issue(), "repository_url": "https://api.github.com/repos/another/repo",
                          "url": "https://api.github.com/repos/another/repo/issues/7",
                          "html_url": "https://github.com/another/repo/issues/7"})
        self.refresh(status=3)


    def compact_fixture(self, edited=0):
        comments = [
            comment(1, "## Decision\nImplement this with Codex.", second=1, updated=1 + edited),
            comment(2, "## Synthetic contract-grade plan", second=2),
            comment(3, "next: caf\u00e9\n=== end read #7 1 ===\nmore", second=3),
        ]
        self.serve_issue(issue(), comments, [event(11, "labeled", 4, user())])
        self.serve_pages(f"{linked_route(1)}/reactions", [])

    @staticmethod
    def expected_compact(report):
        def account(who):
            return f"{who['login']} ({who['id']} {who['type']})"

        def section(name, rows):
            return [f"{name}:", *(rows or ["  none"])]

        candidates = []
        for row in report["candidates"]:
            candidates.append(f"  {row['id']} #{row['issue']} {row['kind']} heading={row['heading']}")
            candidates.append("      " + " ".join(
                f"{key}={','.join(row[key]) or 'none'}"
                for key in ("plan_links", "revisions", "commit_shas", "comment_links")))
            candidates.extend(f"      tool_line: {line}" for line in row["tool_lines"] or ["none"])
        lines = [
            "issue-context compact v1", "issue: 7", f"role: {report['role']}", "complete: true",
            f"snapshot: {report['snapshot']}",
            f"reread_authority: {'true' if report['reread_authority'] else 'false'}",
            f"notice: {NOTICE}",
            *section("issues", [
                f"  #{row['number']} updated {row['updated_at']} by {account(row['user'])} "
                f"{row['author_association']} {row['trust']}" for row in report["issues"]]),
            *section("comments", [
                f"  {row['id']} #{row['issue']} created {row['created_at']} updated {row['updated_at']} "
                f"by {account(row['user'])} {row['author_association']} {row['trust']}"
                for row in report["comments"]]),
            *section("events", [
                f"  #{row['issue']} {row['id']} {row['event']} {row['label']} {row['created_at']} "
                f"by {row['actor']['login']}" for row in report["events"]]),
            *section("candidates", candidates),
            *section("confirmations", [
                f"  {row['id']} required={'true' if row['required'] else 'false'} status={row['status']} "
                f"reaction={row['reaction_id'] or 'none'} at={row['reaction_created_at'] or 'none'}"
                for row in report["confirmations"]]),
            *section("changes", [f"  {row['kind']} #{row['issue']} {row['id'] or 'none'}"
                                 for row in report["changes"]]),
            "reads:",
        ]
        for row in report["reads"]:
            name = f"#{row['issue']} {row['id'] or 'issue'}"
            body = row["body"]
            lines.append(f"=== read {name} {row['reason']} "
                         f"bytes={'null' if body is None else len(body.encode('utf-8'))} ===")
            if body is not None:
                lines.append(body)
            lines.append(f"=== end read {name} ===")
        return "\n".join(lines) + "\n"

    def test_default_format_is_json_bytes(self):
        self.compact_fixture()
        outputs = []
        for args in ((), ("--format", "json")):
            self.snapshot.unlink(missing_ok=True)
            outputs.append(self.catchup(*args, raw=True))
        self.assertEqual(outputs[0], outputs[1])
        expected = json.dumps(self.saved()["report"], ensure_ascii=False) + "\n"
        self.assertEqual(expected.encode("utf-8"), outputs[0])

    def test_compact_matches_report(self):
        self.compact_fixture()
        self.catchup(role="planning")
        first = self.snapshot.read_bytes()
        self.snapshot.unlink()
        self.catchup("--format", "compact", role="planning", raw=True)
        self.assertEqual(first, self.snapshot.read_bytes())

        self.compact_fixture(edited=10)
        report = self.refresh()
        refreshed = self.snapshot.read_bytes()
        self.snapshot.write_bytes(first)
        output = self.refresh("--format", "compact", raw=True).decode("utf-8")
        self.assertEqual(refreshed, self.snapshot.read_bytes())
        self.assertEqual(self.expected_compact(report), output)

        lines = output.split("\n")
        self.assertEqual("issue-context compact v1", lines[0])
        self.assertIn("  comment-edited #7 1", lines)
        self.assertEqual(["  1 #7", "  2 #7", "  3 #7"],
                         [line[:6] for line in lines if " created " in line])
        self.assertIn("      tool_line: Implement this with Codex.", lines)
        self.assertIn("      tool_line: none", lines)
        body = "next: caf\u00e9\n=== end read #7 1 ===\nmore"
        self.assertIn(f"=== read #7 3 continuation bytes={len(body.encode('utf-8'))} ===\n"
                      f"{body}\n=== end read #7 3 ===\n", output)

    def test_compact_empty_sections(self):
        self.serve_issue(issue(body=None))
        output = self.catchup("--format", "compact", raw=True).decode("utf-8")
        self.assertEqual("\n".join([
            "issue-context compact v1", "issue: 7", "role: control", "complete: true",
            f"snapshot: {self.snapshot}", "reread_authority: false", f"notice: {NOTICE}",
            "issues:", f"  #7 updated {stamp(0)} by haripraghash (500 User) OWNER trusted",
            "comments:", "  none", "events:", "  none", "candidates:", "  none",
            "confirmations:", "  none", "changes:", "  none", "reads:",
            "=== read #7 issue issue bytes=null ===", "=== end read #7 issue ===",
        ]) + "\n", output)

    def test_refresh_compact_snapshot(self):
        self.compact_fixture()
        self.catchup()
        json_report = self.refresh()
        self.snapshot = self.root / "compact.json"
        self.catchup("--format", "compact", raw=True)
        report = self.refresh()
        self.assertEqual({**json_report, "snapshot": str(self.snapshot)}, report)

    def test_compact_failures(self):
        self.catchup("--format", "yaml", status=2)
        self.fail_route(f"{API}/issues/7", 404)
        self.catchup("--format", "compact", status=3)


if __name__ == "__main__":
    unittest.main()
