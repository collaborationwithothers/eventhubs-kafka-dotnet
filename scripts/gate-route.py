#!/usr/bin/env python3
"""Route a failing merge-autonomy gate to Hari instead of blocking every change.

A merge-autonomy gate (G2, G3, G4, G5, G6 or G7 of docs/agents/factory-merge-autonomy.md
"Merge autonomy") decides who merges a change, not whether it can merge. This
script runs one gate command and turns its exit status into a route.

  python3 scripts/gate-route.py --gate <G2|G3|G4|G5|G6|G7> -- <gate command> [<argument> ...]

The gate command runs once, as a child process with no shell, and inherits the
step's standard output, standard error and environment. Exit status 0 is a
pass. Any other status, including 2 (error), is a fail. The script uses only
the Python standard library and writes nothing to GitHub.

Mode, from GITHUB_EVENT_NAME:

  merge_group                enforce
  pull_request               report
  push, workflow_dispatch    pass-through
  anything else, or unset    usage error

Environment needed before the gate command runs. Enforce: GITHUB_REPOSITORY,
GITHUB_SHA, GH_TOKEN. Report: GITHUB_EVENT_PATH, GITHUB_REPOSITORY, GH_TOKEN.
Pass-through: nothing more. GITHUB_API_URL and GITHUB_STEP_SUMMARY are optional.

Every line this script prints starts with "gate-route: ". After the gate
command ends, exactly one route line is printed, and it is the last line. When
the gate passes, the script makes no API request.

  enforce       pass                        <g> PASS                                       exit 0
                fail, Hari approved head    <g> APPROVED pr=<n> head=<h> review=<id>       exit 0
                fail, not approved          <g> FAIL pr=<n> head=<h> reason=not-approved   exit 1
                fail, binding fails         <g> FAIL pr=.. head=.. reason=binding-parents or binding-pull-request   exit 1
                fail, a read fails          <g> FAIL pr=.. head=.. reason=api-error        exit 1
  report        pass                        <g> REPORT PASS                                exit 0
                fail, Hari approved head    <g> REPORT APPROVED pr=<n> head=<h> review=<id>   exit 0
                fail, otherwise             <g> REPORT ROUTED-TO-HARI pr=<n> head=<h> reason=not-approved or api-error   exit 0
  pass-through  pass                        <g> PASS                                       exit 0
                fail                        <g> FAIL reason=gate-failed                    exit 1
  any           usage error                 usage <text>                                   exit 2

A usage error is detected before the gate command runs: an unsupported or unset
event, a missing environment variable, a missing or unknown --gate, no gate
command after "--", and, in report mode, an event file without an integer
pull_request.number and a 40-hex pull_request.head.sha. A gate command that
cannot be started is also a usage error.

Binding, enforce mode. Read the commit GITHUB_SHA. It must have exactly 2
parents (else binding-parents). The head <h> is the second parent. Read the
pull requests of <h>, one page of 100. Exactly one must be open, have head
sha <h> and base ref main (else binding-pull-request). This is the binding of
scripts/codex-review-gate.py and relies on the merge queue's maximum group
size of 1. Binding, report mode: <n> and <h> come from the event file.

Approval. Read every review of <n>, 100 per page, up to 50 pages; a 50th page
that is still full is api-error. Hari is the user with id 32069184 and type
User, whatever the login. Ignore his reviews whose state is COMMENTED or
PENDING. Of the rest, take the last in the order the API returns them. Hari
approved the head when that review's state is APPROVED and its commit_id is
<h>. Every other outcome is not-approved, so a later change request, a
dismissal, an unknown state or a push after the approval cancels the approval.
No agent can produce the approval. An HTTP status other than 200, a body of the
wrong type or a network error is api-error, and a read that fails never becomes
a pass.

Rule pointers. Before the route line of a FAIL or ROUTED-TO-HARI route, and
after a usage line, the script prints two lines for the reason: "rule <code>:"
names the file, the section and the part of it that the route applies, and
"fix <code>:" says what to do next. RULE_POINTERS holds them. The step summary
still holds only the route line.
"""
import http.client
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request

PREFIX = "gate-route: "
GATES = ("G2", "G3", "G4", "G5", "G6", "G7")
HARI_ID = 32069184
HARI_TYPE = "User"
IGNORED_STATES = ("COMMENTED", "PENDING")
SHA = re.compile(r"[0-9a-f]{40}")
PAGE_SIZE = 100
MAX_PAGES = 50
MODES = {
    "merge_group": "enforce",
    "pull_request": "report",
    "push": "pass-through",
    "workflow_dispatch": "pass-through",
}
REQUIRED_ENV = {
    "enforce": ("GITHUB_REPOSITORY", "GITHUB_SHA", "GH_TOKEN"),
    "report": ("GITHUB_EVENT_PATH", "GITHUB_REPOSITORY", "GH_TOKEN"),
    "pass-through": (),
}


OPS_FIX = ("not caused by the change; rerun the check, and if it fails again hand off to Hari under "
           'AGENTS.md GOVERNANCE "Handoffs" with this output')
_ROUTING = ("docs/agents/factory-merge-autonomy.md", "Merge autonomy", "Gate routing")
# code -> (path, heading, qualifier, fix); the code is the reason= value of the route line, or usage.
RULE_POINTERS = {
    "not-approved": _ROUTING + ("fix each failure the gate printed above, or ask Hari to approve this head commit; "
                                "a later push cancels his approval",),
    "gate-failed": _ROUTING + ("fix each failure the gate printed above",),
    "binding-parents": _ROUTING + (OPS_FIX,),
    "binding-pull-request": _ROUTING + (OPS_FIX,),
    "api-error": _ROUTING + (OPS_FIX,),
    "usage": _ROUTING + ("run as gate-route.py --gate <G2, G3, G4, G5, G6 or G7> -- <gate command> on a merge_group, "
                         "pull_request, push or workflow_dispatch event",),
}


def pointer_lines(code):
    """Return the rule and fix lines for one code; a code without an entry gets none."""
    entry = RULE_POINTERS.get(code)
    if entry is None:
        return []
    path, heading, qualifier, fix = entry
    where = f'{path} "{heading}"' + (f" {qualifier}" if qualifier else "")
    return [f"{PREFIX}rule {code}: {where}", f"{PREFIX}fix {code}: {fix}"]


class ApiError(Exception):
    """A read failed. It never becomes a pass."""


class UsageError(Exception):
    """The script was called wrongly or the environment is incomplete."""


class BindingError(Exception):
    def __init__(self, reason, head=None):
        super().__init__(reason)
        self.reason = reason
        self.head = head


def make_get(env):
    """Return get(path) -> (status, parsed JSON or None), talking to GitHub with the workflow token."""
    base = env.get("GITHUB_API_URL", "https://api.github.com").rstrip("/")
    headers = {
        "Authorization": "Bearer " + env["GH_TOKEN"],
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "parchwell-gate-route",
    }

    def get(path):
        request = urllib.request.Request(base + path, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                status, raw = response.status, response.read()
        except urllib.error.HTTPError as error:
            return error.code, None
        except (urllib.error.URLError, http.client.HTTPException, OSError, TimeoutError):
            return 0, None
        try:
            return status, json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return status, None

    return get


def read(get, path, kind):
    status, body = get(path)
    if status != 200 or not isinstance(body, kind):
        raise ApiError(path.split("?")[0])
    return body


def read_list(get, path):
    """Read every page of a list route; a 50th page that is still full is an error."""
    items = []
    for page in range(1, MAX_PAGES + 1):
        body = read(get, f"{path}?per_page={PAGE_SIZE}&page={page}", list)
        if not all(isinstance(item, dict) for item in body):
            raise ApiError(path)
        items.extend(body)
        if len(body) < PAGE_SIZE:
            return items
    raise ApiError(path)


def bind(get, repository, commit_sha):
    """Return (number, head) of the pull request that the merge-group commit tests."""
    commit = read(get, f"/repos/{repository}/commits/{commit_sha}", dict)
    parents = commit.get("parents")
    if not isinstance(parents, list) or len(parents) != 2:
        raise BindingError("binding-parents")
    head = parents[1].get("sha") if isinstance(parents[1], dict) else None
    if not isinstance(head, str) or not SHA.fullmatch(head):
        raise ApiError(f"/repos/{repository}/commits/{commit_sha}")
    pulls = read(get, f"/repos/{repository}/commits/{head}/pulls?per_page={PAGE_SIZE}", list)
    matches = [
        pull
        for pull in pulls
        if isinstance(pull, dict)
        and pull.get("state") == "open"
        and isinstance(pull.get("head"), dict)
        and pull["head"].get("sha") == head
        and isinstance(pull.get("base"), dict)
        and pull["base"].get("ref") == "main"
    ]
    if len(matches) != 1 or not isinstance(matches[0].get("number"), int):
        raise BindingError("binding-pull-request", head)
    return matches[0]["number"], head


def approval(get, repository, number, head):
    """Return the ID of Hari's approving review of head, or None."""
    reviews = read_list(get, f"/repos/{repository}/pulls/{number}/reviews")
    hari = [
        review
        for review in reviews
        if isinstance(review.get("user"), dict)
        and review["user"].get("id") == HARI_ID
        and review["user"].get("type") == HARI_TYPE
        and review.get("state") not in IGNORED_STATES
    ]
    if not hari:
        return None
    last = hari[-1]
    if last.get("state") == "APPROVED" and last.get("commit_id") == head and isinstance(last.get("id"), int):
        return last["id"]
    return None


def parse_arguments(argv):
    if "--" not in argv:
        raise UsageError("no gate command after --")
    split = argv.index("--")
    options, command = argv[:split], argv[split + 1:]
    if len(options) != 2 or options[0] != "--gate":
        raise UsageError("--gate <G2|G3|G4|G5|G6|G7> is required before --")
    if options[1] not in GATES:
        raise UsageError(f"--gate must be one of {', '.join(GATES)}")
    if not command:
        raise UsageError("no gate command after --")
    return options[1], command


def read_event(env):
    try:
        with open(env["GITHUB_EVENT_PATH"], encoding="utf-8") as handle:
            pull = json.load(handle)["pull_request"]
        number, head = pull["number"], pull["head"]["sha"]
    except (OSError, ValueError, KeyError, TypeError):
        raise UsageError("the pull_request event file has no number and head sha")
    if isinstance(number, bool) or not isinstance(number, int) or not isinstance(head, str) or not SHA.fullmatch(head):
        raise UsageError("the pull_request event file has no number and head sha")
    return number, head


def run(env, argv, get, out):
    """Return the exit status; print every line through `out`."""
    try:
        mode = MODES.get(env.get("GITHUB_EVENT_NAME"))
        if mode is None:
            raise UsageError(f"unsupported event {env.get('GITHUB_EVENT_NAME')!r}")
        for key in REQUIRED_ENV[mode]:
            if not env.get(key):
                raise UsageError(f"{key} is not set")
        gate, command = parse_arguments(argv)
        known = {"number": None, "head": None}
        if mode == "report":
            known["number"], known["head"] = read_event(env)
    except UsageError as error:
        out(f"{PREFIX}usage {error}")
        for pointer in pointer_lines("usage"):
            out(pointer)
        return 2

    try:
        passed = subprocess.run(command).returncode == 0
    except OSError as error:
        out(f"{PREFIX}usage the gate command cannot be started: {error}")
        for pointer in pointer_lines("usage"):
            out(pointer)
        return 2

    if passed:
        line, status = f"{gate} {'REPORT ' if mode == 'report' else ''}PASS", 0
    elif mode == "pass-through":
        line, status = f"{gate} FAIL reason=gate-failed", 1
    else:
        line, status = route_failed_gate(env, get, mode, gate, known)
    if " FAIL " in line or " ROUTED-TO-HARI " in line:
        for pointer in pointer_lines(line.rsplit("reason=", 1)[1]):
            out(pointer)
    line = PREFIX + line
    out(line)
    summary = env.get("GITHUB_STEP_SUMMARY")
    if summary:
        try:
            with open(summary, "a", encoding="utf-8") as handle:
                handle.write(line + "\n")
        except OSError:
            pass
    return status


def route_failed_gate(env, get, mode, gate, known):
    repository = env["GITHUB_REPOSITORY"]
    reason = None
    review = None
    try:
        if mode == "enforce":
            known["number"], known["head"] = bind(get or make_get(env), repository, env["GITHUB_SHA"])
        review = approval(get or make_get(env), repository, known["number"], known["head"])
        if review is None:
            reason = "not-approved"
    except BindingError as error:
        reason = error.reason
        known["head"] = error.head
    except ApiError:
        reason = "api-error"
    number = "unknown" if known["number"] is None else str(known["number"])
    head = "unknown" if known["head"] is None else known["head"]
    where = f"pr={number} head={head}"
    if reason is None:
        return f"{gate} {'REPORT ' if mode == 'report' else ''}APPROVED {where} review={review}", 0
    if mode == "report":
        return f"{gate} REPORT ROUTED-TO-HARI {where} reason={reason}", 0
    return f"{gate} FAIL {where} reason={reason}", 1


def main():
    return run(dict(os.environ), sys.argv[1:], None, print)


if __name__ == "__main__":
    sys.exit(main())
