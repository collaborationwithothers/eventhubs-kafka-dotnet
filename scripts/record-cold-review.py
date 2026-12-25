#!/usr/bin/env python3
"""Post one cold-review round as a machine-readable pull request comment.

The cold review (docs/agents/pull-requests.md rule 8) runs in the authoring
session, so its report never reaches GitHub. This script reads a saved report,
checks its fixed parts (the single result line and the finding rows above it),
and posts one comment that starts with a fixed marker and carries the parsed
data as JSON. A later measurement script counts what each round caught from
those comments (issue #854). It posts nothing when the same round is already
recorded, and it uses `gh api` REST routes only, without `--paginate`.
"""

import argparse
import json
import re
import runpy
import subprocess
import sys
from pathlib import Path


SETTINGS = runpy.run_path(str(Path(__file__).resolve().with_name("repository-settings.py")))["load"]()
DEFAULT_REPO = SETTINGS["repository"]
DEFAULT_MAX_PAGES = 20
MAX_PAGES_BOUND = 100
PAGE_SIZE = 100
MAX_ROUND = 20
MAX_REPORT_BYTES = 1_000_000
MAX_FINDING_TEXT = 500

MARKER = "<!-- cold-review-record:v1 -->"
SCHEMA = "cold-review-record-v1"
DISPOSITION_MARKER = "<!-- cold-review-disposition:v1 -->"
DISPOSITION_SCHEMA = "cold-review-disposition-v1"
DISPOSITIONS = ("fixed", "not_valid")
CODEX_ID = 199175422
CODEX_TYPE = "Bot"
MODES = ("comprehensive", "focused")
TRUSTED_ASSOCIATIONS = frozenset({"OWNER", "MEMBER", "COLLABORATOR"})

REPO_RE = re.compile(r"^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$")
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
# The repo-review skill's single result line, allowing Markdown emphasis or code
# marks around it.
RESULT_RE = re.compile(r"^[\s>*_`-]*Findings: (none|\d+) at P0 or P1[\s*_`.]*$")
# The repo-review skill's completeness line, allowing a Markdown list bullet or
# blockquote prefix and emphasis/code marks, matching ROW_RE and RESULT_RE.
COMPLETE_RE = re.compile(r"^\s*(?:[-*+>]\s+)?[*_`]*Report:\s*complete[*_`.\s]*$")
# A finding row in the repo-review "Report" format, `P0|P1|P2  path:line  ...`,
# allowing a list bullet and Markdown emphasis or code marks around the parts.
# A removed line is written `path:-N`, numbered on the comparison revision.
ROW_RE = re.compile(
    r"^\s*(?:[-*+]\s+)?[*_`]*(P[012])[*_`]*[\s:]+`?([^\s`:]+):(-?)(\d+)[^\s`]*`?\s+(.+?)\s*$"
)
# Matches the mention that AGENTS.md hard safety rule 10 restricts:
# any at-sign directly before "codex", in any case, with no word boundary.
MENTION_RE = re.compile(r"@(?=codex)", re.IGNORECASE)
RECORD_JSON_RE = re.compile(r"```json\r?\n(.*?)\r?\n```", re.DOTALL)


def is_codex_user(comment):
    user = comment.get("user")
    return isinstance(user, dict) and user.get("id") == CODEX_ID and user.get("type") == CODEX_TYPE


class UsageError(Exception):
    """A bad argument or report; exit 2."""


class RuntimeFailure(Exception):
    """A GitHub or payload failure; exit 3."""


class RecordArgumentParser(argparse.ArgumentParser):
    """Print argparse errors in this script's prefixed format and exit 2."""

    def error(self, message):
        raise UsageError(message)


def parse_args(argv):
    parser = RecordArgumentParser(
        prog="record-cold-review.py",
        description="Post one cold-review round or finding disposition as a machine-readable pull request comment.",
    )
    parser.add_argument("--pr", type=int, required=True, help="pull request number")
    parser.add_argument("--report", default=None, help="path of the saved cold-review report")
    parser.add_argument(
        "--round",
        type=int,
        required=True,
        help="round number from 1, counted across all cold-review rounds of the pull request, both modes together",
    )
    parser.add_argument("--mode", default=None, choices=MODES, help="review mode")
    parser.add_argument(
        "--reviewed",
        default=None,
        help="full SHA of HEAD when the round ran; with --staged, the staged index on top of it was reviewed",
    )
    parser.add_argument("--staged", action="store_true", help="the round reviewed the staged index on top of --reviewed")
    parser.add_argument(
        "--comparison",
        default=None,
        help="comparison revision: the merge base with main, or the last reviewed commit for a focused round",
    )
    parser.add_argument(
        "--disposition",
        default=None,
        choices=DISPOSITIONS,
        help="disposition of one P0 or P1 finding from the round",
    )
    parser.add_argument(
        "--finding",
        type=int,
        default=None,
        help="1-based index into the round's P0 and P1 findings (excluding P2)",
    )
    parser.add_argument(
        "--fix-commit",
        default=None,
        help="full 40-character SHA of the fixing commit (required for fixed, forbidden for not_valid)",
    )
    parser.add_argument("--reason", default=None, help="optional disposition reason text")
    parser.add_argument("--repo", default=DEFAULT_REPO, help="OWNER/NAME")
    parser.add_argument("--max-pages", type=int, default=DEFAULT_MAX_PAGES, help="comment pages to read, 1 to 100")
    parser.add_argument("--dry-run", action="store_true", help="print the comment and post nothing")
    args = parser.parse_args(argv)
    if args.pr < 1:
        raise UsageError("--pr must be a positive pull request number")
    if not 1 <= args.round <= MAX_ROUND:
        raise UsageError(f"--round must be from 1 to {MAX_ROUND}")
    if not REPO_RE.match(args.repo):
        raise UsageError("--repo must be OWNER/NAME")
    if not 1 <= args.max_pages <= MAX_PAGES_BOUND:
        raise UsageError(f"--max-pages must be from 1 to {MAX_PAGES_BOUND}")
    if args.disposition is not None:
        if any(
            (
                args.report is not None,
                args.mode is not None,
                args.reviewed is not None,
                args.staged,
                args.comparison is not None,
            )
        ):
            raise UsageError("round-recording flags cannot be combined with --disposition")
        if args.finding is None or args.finding < 1:
            raise UsageError("--finding must be a positive finding index")
        if args.disposition == "fixed":
            if args.fix_commit is None:
                raise UsageError("--disposition fixed requires --fix-commit")
            value = args.fix_commit.lower()
            if not SHA_RE.fullmatch(value):
                raise UsageError("--fix-commit must be a full 40-character commit SHA, for example from git rev-parse")
            args.fix_commit = value
        elif args.fix_commit is not None:
            raise UsageError("--disposition not_valid cannot be combined with --fix-commit")
        if args.reason is not None:
            args.reason = clean_text(args.reason)
        return args

    if any((args.finding is not None, args.fix_commit is not None, args.reason is not None)):
        raise UsageError("--finding, --fix-commit, and --reason require --disposition")
    for name in ("report", "mode", "reviewed", "comparison"):
        if getattr(args, name) is None:
            raise UsageError(f"--{name} is required when --disposition is omitted")
    for name in ("reviewed", "comparison"):
        value = getattr(args, name).lower()
        if not SHA_RE.fullmatch(value):
            raise UsageError(f"--{name} must be a full 40-character commit SHA, for example from git rev-parse")
        setattr(args, name, value)
    return args


def read_report(path_text):
    path = Path(path_text)
    try:
        data = path.read_bytes()
    except OSError as error:
        raise UsageError(f"cannot read --report {path_text}: {error.strerror}") from error
    if len(data) > MAX_REPORT_BYTES:
        raise UsageError(f"--report is larger than {MAX_REPORT_BYTES} bytes")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise UsageError("--report is not UTF-8 text") from error


def clean_text(text):
    """Drop the restricted mention's at-sign and cap the length."""
    text = MENTION_RE.sub("", text.replace("`", "'"))
    if len(text) > MAX_FINDING_TEXT:
        text = text[: MAX_FINDING_TEXT - 3] + "..."
    return text


def parse_report(text):
    """Return the result count, completeness and finding rows of a report.

    Only rows above the result line count: the repo-review skill lists
    pre-existing problems below it, and those are not findings of the round.
    """
    lines = text.splitlines()
    results = [(index, match) for index, line in enumerate(lines) if (match := RESULT_RE.match(line))]
    if len(results) != 1:
        raise UsageError(
            f"the report must contain exactly one result line `Findings: none at P0 or P1` "
            f"or `Findings: <n> at P0 or P1`; found {len(results)}"
        )
    result_index, match = results[0]
    count = 0 if match.group(1) == "none" else int(match.group(1))
    findings = []
    for line in lines[:result_index]:
        row = ROW_RE.match(line)
        if row:
            findings.append({
                "severity": row.group(1),
                "path": row.group(2),
                "line": int(row.group(4)),
                "removed_line": row.group(3) == "-",
                "text": clean_text(row.group(5)),
            })
    listed = sum(1 for finding in findings if finding["severity"] in ("P0", "P1"))
    if listed != count:
        raise UsageError(
            f"the result line reports {count} at P0 or P1, but {listed} P0 or P1 rows in the form "
            f"`P0  path:line  rule  what is wrong  evidence` appear above it; correct the layout of the rows, never their findings"
        )
    complete = any(COMPLETE_RE.match(line) for line in lines)
    if not complete:
        raise UsageError(
            "the report does not state `Report: complete`; finish the review scope or correct only "
            "the report's layout (docs/agents/pull-requests.md rule 8; .agents/skills/repo-review/SKILL.md \"Report\")"
        )
    return count, complete, findings


def gh_json(args, *, stdin=None):
    result = subprocess.run(["gh", *args], input=stdin, capture_output=True, timeout=60)
    if result.returncode != 0:
        detail = result.stderr.decode("utf-8", "replace").strip().splitlines()
        raise RuntimeFailure(f"gh {' '.join(args[:3])} failed: {detail[-1] if detail else 'no output'}")
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as error:
        raise RuntimeFailure(f"gh {' '.join(args[:3])} returned invalid JSON") from error


def existing_record(args):
    """Return the URL of a trusted record of the same round, or None.

    A record of the same round with a different mode or revision means the
    rounds were numbered inconsistently; that stops the script instead of
    posting a second record for the round.
    """
    repo, pr, max_pages = args.repo, args.pr, args.max_pages
    for page in range(1, max_pages + 1):
        comments = gh_json(["api", f"repos/{repo}/issues/{pr}/comments?per_page={PAGE_SIZE}&page={page}"])
        if not isinstance(comments, list):
            raise RuntimeFailure("the comments route returned a non-list payload")
        for comment in comments:
            if is_codex_user(comment):
                continue
            body = comment.get("body") or ""
            if not body.startswith(MARKER):
                continue
            if comment.get("author_association") not in TRUSTED_ASSOCIATIONS:
                continue
            found = RECORD_JSON_RE.search(body)
            if not found:
                continue
            try:
                record = json.loads(found.group(1))
            except json.JSONDecodeError:
                continue
            if record.get("round") != args.round:
                continue
            url = comment.get("html_url") or "an existing comment"
            if (
                record.get("mode") == args.mode
                and record.get("reviewed_revision") == args.reviewed
                and record.get("staged") is args.staged
            ):
                return url
            raise UsageError(
                f"round {args.round} is already recorded with a different mode or revision ({url}); "
                f"rounds are numbered across both modes of the pull request"
            )
        if len(comments) < PAGE_SIZE:
            return None
    raise RuntimeFailure(f"more than {max_pages} pages of comments; raise --max-pages")


def parse_trusted_json_comment(body, expected_schema, label):
    found = RECORD_JSON_RE.search(body)
    if not found:
        raise RuntimeFailure(f"existing trusted {label} is missing a fenced JSON block")
    try:
        record = json.loads(found.group(1))
    except json.JSONDecodeError as error:
        raise RuntimeFailure(f"existing trusted {label} contains invalid JSON") from error
    if not isinstance(record, dict):
        raise RuntimeFailure(f"existing trusted {label} JSON payload must be an object")
    if record.get("schema") != expected_schema:
        raise RuntimeFailure(f"existing trusted {label} has unexpected schema {record.get('schema')!r}")
    return record


def existing_disposition(args):
    """Validate target round/finding against trusted records and return existing matching URL or None."""
    repo, pr, max_pages = args.repo, args.pr, args.max_pages
    round_p0_p1_count = None
    existing_url = None
    for page in range(1, max_pages + 1):
        comments = gh_json(["api", f"repos/{repo}/issues/{pr}/comments?per_page={PAGE_SIZE}&page={page}"])
        if not isinstance(comments, list):
            raise RuntimeFailure("the comments route returned a non-list payload")
        for comment in comments:
            if comment.get("author_association") not in TRUSTED_ASSOCIATIONS:
                continue
            if is_codex_user(comment):
                continue
            body = comment.get("body") or ""
            if body.startswith(MARKER):
                record = parse_trusted_json_comment(body, SCHEMA, "cold-review record")
                if type(record.get("round")) is int and record["round"] == args.round:
                    count = record.get("p0_p1_count")
                    if type(count) is not int or count < 0:
                        raise RuntimeFailure(
                            f"existing trusted cold-review record for round {args.round} has invalid p0_p1_count"
                        )
                    round_p0_p1_count = count
            elif body.startswith(DISPOSITION_MARKER):
                record = parse_trusted_json_comment(body, DISPOSITION_SCHEMA, "cold-review disposition")
                rec_round = record.get("round")
                if type(rec_round) is not int or rec_round < 1:
                    raise RuntimeFailure(
                        f"existing trusted cold-review disposition has invalid round {rec_round!r}"
                    )
                rec_finding = record.get("finding_index")
                if type(rec_finding) is not int or rec_finding < 1:
                    raise RuntimeFailure(
                        f"existing trusted cold-review disposition has invalid finding_index {rec_finding!r}"
                    )
                if rec_round == args.round and rec_finding == args.finding:
                    url = comment.get("html_url") or "an existing comment"
                    if (
                        record.get("disposition") == args.disposition
                        and record.get("fix_commit") == args.fix_commit
                        and record.get("reason") == args.reason
                    ):
                        existing_url = url
                    else:
                        raise UsageError(
                            f"round {args.round} finding {args.finding} disposition is already recorded with different values ({url})"
                        )
        if len(comments) < PAGE_SIZE:
            if round_p0_p1_count is None:
                raise UsageError(f"round {args.round} has no trusted cold-review record on pull request {pr}")
            if args.finding > round_p0_p1_count:
                raise UsageError(
                    f"--finding {args.finding} is out of range for round {args.round} (p0_p1_count={round_p0_p1_count})"
                )
            return existing_url
    raise RuntimeFailure(f"more than {max_pages} pages of comments; raise --max-pages")


def build_body(args, count, complete, findings):
    record = {
        "schema": SCHEMA,
        "pull_request": args.pr,
        "round": args.round,
        "mode": args.mode,
        "reviewed_revision": args.reviewed,
        "staged": args.staged,
        "comparison_revision": args.comparison,
        "report_complete": complete,
        "p0_p1_count": count,
        "findings": findings,
    }
    result = "none" if count == 0 else str(count)
    body = (
        f"{MARKER}\n"
        f"Cold review round {args.round} ({args.mode}) of {'the index staged on ' if args.staged else ''}`{args.reviewed[:12]}`: "
        f"Findings: {result} at P0 or P1.\n\n"
        "<details><summary>Machine-readable record</summary>\n\n"
        f"```json\n{json.dumps(record, indent=2, ensure_ascii=True)}\n```\n\n"
        "</details>\n"
    )
    if MENTION_RE.search(body):
        raise UsageError("the record would contain a restricted mention; edit the report")
    return body


def build_disposition_body(args):
    record = {
        "schema": DISPOSITION_SCHEMA,
        "pull_request": args.pr,
        "round": args.round,
        "finding_index": args.finding,
        "disposition": args.disposition,
        "fix_commit": args.fix_commit,
        "reason": args.reason,
    }
    if args.disposition == "fixed":
        summary = f"Cold review round {args.round} finding {args.finding} disposition: fixed in `{args.fix_commit[:12]}`."
    else:
        summary = f"Cold review round {args.round} finding {args.finding} disposition: not_valid."
    body = (
        f"{DISPOSITION_MARKER}\n"
        f"{summary}\n\n"
        "<details><summary>Machine-readable record</summary>\n\n"
        f"```json\n{json.dumps(record, indent=2, ensure_ascii=True)}\n```\n\n"
        "</details>\n"
    )
    if MENTION_RE.search(body):
        raise UsageError("the record would contain a restricted mention; edit the reason")
    return body


def run(argv):
    args = parse_args(argv)
    if args.disposition is not None:
        body = build_disposition_body(args)
        if args.dry_run:
            sys.stdout.write(body)
            return 0
        pull = gh_json(["api", f"repos/{args.repo}/pulls/{args.pr}"])
        if not isinstance(pull, dict) or pull.get("number") != args.pr:
            raise RuntimeFailure(f"pull request {args.pr} was not found")
        url = existing_disposition(args)
        if url:
            print(f"record-cold-review: already recorded: {url}")
            return 0
        created = gh_json(
            ["api", "--method", "POST", f"repos/{args.repo}/issues/{args.pr}/comments", "--input", "-"],
            stdin=json.dumps({"body": body}).encode("utf-8"),
        )
        print(f"record-cold-review: recorded: {created.get('html_url', 'comment created')}")
        return 0

    count, complete, findings = parse_report(read_report(args.report))
    body = build_body(args, count, complete, findings)
    if args.dry_run:
        sys.stdout.write(body)
        return 0
    pull = gh_json(["api", f"repos/{args.repo}/pulls/{args.pr}"])
    if not isinstance(pull, dict) or pull.get("number") != args.pr:
        raise RuntimeFailure(f"pull request {args.pr} was not found")
    url = existing_record(args)
    if url:
        print(f"record-cold-review: already recorded: {url}")
        return 0
    created = gh_json(
        ["api", "--method", "POST", f"repos/{args.repo}/issues/{args.pr}/comments", "--input", "-"],
        stdin=json.dumps({"body": body}).encode("utf-8"),
    )
    print(f"record-cold-review: recorded: {created.get('html_url', 'comment created')}")
    return 0


def main(argv=None):
    try:
        return run(sys.argv[1:] if argv is None else argv)
    except UsageError as error:
        print(f"record-cold-review: error: {error}", file=sys.stderr)
        return 2
    except RuntimeFailure as error:
        print(f"record-cold-review: error: {error}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
