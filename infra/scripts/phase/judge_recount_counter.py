#!/usr/bin/env python3
"""Recount one repeat of the two-consumer Kafka experiment from its input folder.

This is a second, independent count. It does not use the judge program's code, so that the two can be compared.
infra/scripts/phase/judge_recount.py builds the input folder and compares the answers;
docs/operations/judge-recount.md says what the comparison can and cannot show. "complete_valid" here means that the
rules this file checks passed. It does not check every validity rule of ADR-022; that page lists the ones left out.

Words used here:
- member: one of the two consumers, "subject" (carries the fault) or "witness".
- record: the rows a member wrote about itself (processed, commit, partition_event, ...).
- ledger: the producer's list of send attempts. It has no partition or offset.
- B[p]: the group's stored offset for partition p, read after both members stopped.
  It is the NEXT offset to read, so an offset is committed when B[p] is greater than it.

The input folder:
- case.json: scenario, configuration, window_ms, kill_count (null or 1), slow_mode (null, "inline" or "pause").
- ledger.jsonl: one row per send attempt.
- consumer-start.json: "members", each with instance_id and the last row sequence seen at two reads of the start line.
- broker.json: "partitions" (partition, start, end) and "offset_read". Offsets from start up to but not including end
  are the run window.
- subject/ and witness/: registration.json, completion.json (absent for a killed member) and record/*.jsonl,
  the rows in file-name order.

Comments quote the counting contract (docs/adr/ADR-022.md) or the C03 membership rules
(scenarios/C03/expected.yaml, docs/operations/verifier-contract.md).
Usage: judge_recount_counter.py <folder>
"""
import calendar
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROLES = ("subject", "witness")
TOPIC = "document-events"
OFFSET_UNSET = -1001  # "Offset.Unset means no stored offset, not zero"

# outcome words that mean the offset read did not work
FAILED_READ_WORDS = ("timeout", "timed_out", "error", "exception", "fail", "failed", "failure",
                     "missing", "unavailable", "incomplete")


# ---------- time ----------

def ticks(text):
    """UTC text to an integer count of 100 ns units. Integers keep all 7 fraction digits."""
    match = re.fullmatch(r"(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d):(\d\d)(?:\.(\d{1,7}))?(?:Z|\+00:00)", text)
    if not match:
        raise ValueError(f"not a UTC time: {text!r}")
    seconds = calendar.timegm(tuple(int(part) for part in match.groups()[:6]))
    return seconds * 10_000_000 + int((match.group(7) or "").ljust(7, "0"))


def row_time(row):
    """A processed row has no event_utc; it is appended when processing has ended."""
    text = row.get("event_utc") or row.get("processing_ended_utc")
    return ticks(text) if text else None


# ---------- loading ----------

def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        return None


def read_lines(path):
    text = path.read_text(encoding="utf-8-sig")
    return [json.loads(line) for line in text.split("\n") if line.strip()]


def load_member(folder, role, invalid):
    """Reads one member's registration, receipt and rows ("rows in file-name order")."""
    base = folder / role
    member = {"role": role, "registration": None, "completion": None, "rows": []}
    try:
        member["registration"] = read_json(base / "registration.json")
        member["completion"] = read_json(base / "completion.json")
        files = sorted((base / "record").glob("*.jsonl"), key=lambda path: path.name)
        member["rows"] = [row for path in files for row in read_lines(path)]
    except (ValueError, OSError):
        invalid.append(f"{role}_record_unreadable")
    return member


# ---------- validity rules ----------

def check_registration(members, invalid):
    """"other than two consumer members registered"."""
    ids = []
    for role in ROLES:
        registration = members[role]["registration"]
        if registration is None or registration.get("role") != role:
            invalid.append("not_two_members_registered")
            return
        ids.append(registration.get("instance_id"))
    if None in ids or ids[0] == ids[1]:
        invalid.append("not_two_members_registered")


def check_record(member, invalid):
    """"a member's record is missing, or has a gap or a repeated row sequence number"."""
    role, rows = member["role"], member["rows"]
    if not rows:
        invalid.append(f"{role}_record_missing")
        return
    # "a row sequence number that starts at 0 and increases by 1"
    if [row.get("row_sequence") for row in rows] != list(range(len(rows))):
        invalid.append(f"{role}_row_sequence_gap_or_repeat")
    # "Each member writes these row kinds, each with its instance ID"
    registration = member["registration"]
    if registration and any(row.get("instance_id") != registration.get("instance_id") for row in rows):
        invalid.append(f"{role}_row_instance_id_mismatch")
    # The receipt states how many rows were appended, so a lost tail counts as a missing record.
    receipt = member["completion"]
    if receipt is not None and receipt.get("rows") is not None and receipt["rows"] != len(rows):
        invalid.append(f"{role}_record_row_count_differs_from_receipt")


def check_endings(members, kill_count, invalid):
    """"with a kill count configured, the subject ended other than at its kill-intent row; with
    none configured, the subject wrote a kill-intent row or ended without its completion receipt;
    or the witness ended without its completion receipt"."""
    subject = members["subject"]
    kills = [row for row in subject["rows"] if row.get("kind") == "kill_intent"]
    if kill_count is None:
        if kills:
            invalid.append("subject_unexpected_kill_intent")
        if subject["completion"] is None:
            invalid.append("subject_completion_missing")
    elif len(kills) != 1 or subject["rows"][-1] is not kills[0] or subject["completion"] is not None:
        invalid.append("subject_did_not_end_at_kill_intent")
    if members["witness"]["completion"] is None:
        invalid.append("witness_completion_missing")


def expected_settings(case, role):
    """Values from scenarios/C01/expected.yaml, scenarios/C03/expected.yaml and the baseline settings catalog.
    Returns (keys that must be present, keys checked only when present)."""
    subject = role == "subject"
    session = 45000 if subject and case["scenario"] == "C01" and case["configuration"] == "C1" else 30000
    poll = 60000 if subject and case["scenario"] == "C03" else 300000
    required = {"session.timeout.ms": str(session), "heartbeat.interval.ms": "3000",
                "max.poll.interval.ms": str(poll)}
    optional = {"auto.offset.reset": "latest", "enable.auto.commit": "true",
                "enable.auto.offset.store": "false"}
    return required, optional


def check_settings(case, members, invalid):
    """"a consumer member's effective settings do not match the configuration"."""
    for role in ROLES:
        registration = members[role]["registration"]
        if registration is None:
            continue  # already reported by check_registration
        actual = registration.get("effective_settings") or {}
        required, optional = expected_settings(case, role)
        wrong = any(str(actual.get(key)).lower() != value for key, value in required.items())
        wrong |= any(key in actual and str(actual[key]).lower() != value for key, value in optional.items())
        if wrong:
            invalid.append(f"{role}_effective_settings_mismatch")


def held_partitions(member, up_to_sequence):
    """Replays partition events to find what a member holds after the given row."""
    settings = (member["registration"] or {}).get("effective_settings") or {}
    cooperative = settings.get("partition.assignment.strategy") == "cooperative-sticky"
    held = set()
    for row in member["rows"]:
        if row.get("kind") != "partition_event" or row["row_sequence"] > up_to_sequence:
            continue
        if row["event"] == "assigned":
            # an eager assignment replaces the holding; a cooperative one adds to it
            held = (held if cooperative else set()) | set(row["partitions"])
        else:  # revoked or lost
            held -= set(row["partitions"])
    return held


def snapshot_by_role(start, members):
    """Matches consumer-start.json entries to subject and witness by instance ID, or None."""
    if not start or len(start.get("members", [])) != 2:
        return None
    by_id = {entry.get("instance_id"): entry for entry in start["members"]}
    found = {}
    for role in ROLES:
        entry = by_id.get((members[role]["registration"] or {}).get("instance_id"))
        if entry is None:
            return None
        found[role] = entry
    return found


def check_start_line(snapshot, members, partitions, invalid):
    """"at the start line, a partition was assigned to no member or to both".
    Checked at both reads of the start snapshot."""
    if snapshot is None:
        invalid.append("start_snapshot_missing_or_wrong_members")
        return
    for read in ("first_read_last_row_sequence", "second_read_last_row_sequence"):
        for role in ROLES:
            last = members[role]["rows"][-1]["row_sequence"] if members[role]["rows"] else -1
            if snapshot[role][read] > last:  # the snapshot saw rows the record no longer has
                invalid.append(f"{role}_record_shorter_than_start_snapshot")
        holdings = [held_partitions(members[role], snapshot[role][read]) for role in ROLES]
        if any(sum(p in held for held in holdings) != 1 for p in partitions):
            invalid.append("start_line_ownership")


def load_ledger(path, invalid):
    """Returns {(producer instance ID, attempt ID): ledger row}."""
    ledger = {}
    try:
        for row in read_lines(path):
            key = (row["attempt"]["instance_id"], row["attempt"]["attempt_id"])
            if key in ledger:  # producer-side fault: the join would be ambiguous
                invalid.append("ledger_repeated_attempt")
            ledger[key] = row
    except (ValueError, OSError, KeyError, TypeError):
        invalid.append("ledger_unreadable")
    return ledger


def attempt_key(row):
    return (row.get("producer_instance_id"), row.get("attempt_id"))


def check_processed(processed, ledger, window, invalid):
    """"a processed row names an offset outside the run window, or a message with no ledger row,
    or a key or sequence number that disagrees with its ledger row"."""
    for row in processed:
        start, end = window.get(row.get("partition"), (0, 0))
        if not start <= row.get("offset", -1) < end:
            invalid.append("processed_offset_outside_window")
        # "joins each processed row to the produce ledger on producer instance ID and attempt ID"
        entry = ledger.get(attempt_key(row))
        if entry is None:
            invalid.append("processed_row_without_ledger_row")
        elif (row.get("key"), row.get("sequence")) != (entry["attempt"]["key"], entry["attempt"]["sequence"]):
            invalid.append("processed_key_or_sequence_disagrees")


# ---------- commit evidence ----------

def read_offsets(offset_read, partitions):
    """Returns {partition: B[p]}, or None. "A missing, timed-out, erroneous, duplicate-partition
    or incomplete response cannot authorize counts"."""
    if not offset_read:
        return None
    outcome = str(offset_read.get("outcome") or "").lower()
    if outcome in ("", *FAILED_READ_WORDS) or offset_read.get("error_code") not in (0, None):
        return None
    requested = offset_read.get("requested_partitions")
    if isinstance(requested, list) and sorted(requested) != sorted(partitions):
        return None
    entries = offset_read.get("offsets") or []
    if sorted(e.get("partition", -1) for e in entries) != sorted(partitions):
        return None
    if any(e.get("error_code") not in (0, None) or not isinstance(e.get("offset"), int) for e in entries):
        return None
    return {e["partition"]: e["offset"] for e in entries}


def successful_entries(commit_row):
    """"An entry is successful only when its offset is nonnegative and both the overall result and
    its partition result report no error"."""
    if commit_row.get("error_code") != 0:
        return []
    return [e for e in commit_row.get("offsets") or []
            if e["offset"] >= 0 and e["error_code"] == 0 and e.get("topic", TOPIC) == TOPIC]


def commit_disagrees(stored, rows):
    """"A concrete B[p] must equal an element of R[p] ... If B[p] is Offset.Unset, R[p] must be
    empty ... Any other negative value ... invalidates the repeat"."""
    recorded = {}
    for row in rows:
        if row.get("kind") == "commit":
            for entry in successful_entries(row):
                recorded.setdefault(entry["partition"], set()).add(entry["offset"])
    for partition, offset in stored.items():
        values = recorded.get(partition, set())
        if offset == OFFSET_UNSET:
            if values:
                return True
        elif offset < 0 or offset not in values:
            return True
    return False


def frontier_short(stored, window):
    """"For S[p] less than E[p], completion requires a concrete B[p] at or beyond E[p]".
    A partition with S[p] equal to E[p] is complete. (OFFSET_UNSET is below any E[p].)"""
    return any(start < end and stored[p] < end for p, (start, end) in window.items())


# ---------- classes ----------

def classify(row_counts):
    """row_counts: the number of processed rows of each committed message.
    "exactly 1: processed once; more than 1: processed again, each extra row is counted;
    0: committed but never processed"."""
    return {
        "processed_once": sum(n == 1 for n in row_counts),
        "processed_again": sum(n > 1 for n in row_counts),
        "processed_again_extra_rows": sum(n - 1 for n in row_counts if n > 1),
        "committed_never_processed": sum(n == 0 for n in row_counts),
    }


def count_by_offset(processed, window):
    """One message per offset of the run window. In a complete run B[p] >= E[p], so every one of
    them is below B[p] and none is "not reached"."""
    rows = Counter((r["partition"], r["offset"]) for r in processed)
    return classify([rows[(p, o)] for p, (start, end) in window.items() for o in range(start, end)])


def count_by_attempt(processed, ledger):
    """The second count: one message per delivered ledger attempt, no offsets."""
    rows = Counter(attempt_key(r) for r in processed)
    return classify([rows[key] for key, entry in ledger.items() if entry.get("delivered") is True])


# ---------- C03 membership ----------

def boundary(members, window_ms):
    """"B is the earlier of the two members' registered_utc, plus the plan's window_ms"."""
    first = min(ticks(members[r]["registration"]["registered_utc"]) for r in ROLES)
    return first + window_ms * 10_000


def partition_rows(member, event):
    return [r for r in member["rows"] if r.get("kind") == "partition_event" and r["event"] == event]


def commit_entries_after_lost(subject, lost, end):
    """"subject_commit_entries_after_lost" (C03 membership rules)."""
    if not lost:
        return 0  # "With no counted lost row, the value is 0"
    first = lost[0]
    reassigned = [r["row_sequence"] for r in partition_rows(subject, "assigned")
                  if r["row_sequence"] > first["row_sequence"]]
    if reassigned:
        stop = reassigned[0]  # exclusive
    else:  # "count up to the subject's last row with event time before B"
        early = [r["row_sequence"] for r in subject["rows"]
                 if row_time(r) is not None and row_time(r) < end]
        stop = max(early, default=-1) + 1
    return sum(entry["partition"] in first["partitions"]
               for r in subject["rows"]
               if r.get("kind") == "commit" and first["row_sequence"] < r["row_sequence"] < stop
               for entry in successful_entries(r))


def membership(members, snapshot, processed, window_ms):
    """Returns None unless the subject has exactly one slow processed row."""
    subject, witness = members["subject"], members["witness"]
    slow = [r for r in subject["rows"] if r.get("kind") == "processed" and r.get("slow") is True]
    if len(slow) != 1:
        return None
    partition, offset = slow[0]["partition"], slow[0]["offset"]
    started = ticks(slow[0]["processing_started_utc"])
    ended = ticks(slow[0]["processing_ended_utc"])
    end = boundary(members, window_ms)

    def after_start(role, event):
        """Rows above the start snapshot's FirstReadLastRowSequence and before B."""
        first_read = snapshot[role]["first_read_last_row_sequence"]
        return [r for r in partition_rows(members[role], event)
                if r["row_sequence"] > first_read and ticks(r["event_utc"]) < end]

    lost = after_start("subject", "lost")
    # "a witness assigned row whose partitions include slow_partition"
    takeovers = [ticks(r["event_utc"]) for r in partition_rows(witness, "assigned")
                 if partition in r["partitions"]]
    in_time = [t for t in takeovers if started <= t < end]
    return {
        "slow_partition": partition,
        "slow_offset": offset,
        "slow_processed_rows": sum((r["partition"], r["offset"]) == (partition, offset) for r in processed),
        "subject_lost_rows": len(lost),
        "subject_revoked_rows": len(after_start("subject", "revoked")),
        "witness_assigned_rows": len(after_start("witness", "assigned")),
        "witness_assigned_slow_partition_during_slow": any(started <= t <= ended for t in takeovers),
        "witness_takeover_microseconds": (min(in_time) - started) // 10 if in_time else None,
        "subject_commit_entries_after_lost": commit_entries_after_lost(subject, lost, end),
    }


# ---------- C01 reassignment time ----------

def reassignment(members):
    """"from the subject's last row before it ends to the witness's assigned row for the subject's
    partitions". In a valid C01 repeat that last row is the kill-intent row."""
    subject, witness = members["subject"], members["witness"]
    # "When the two members ran on different nodes, that repeat's timing is unavailable."
    nodes = {members[r]["registration"].get("node_name") for r in ROLES}
    if len(nodes) != 1 or None in nodes:
        return None
    last = subject["rows"][-1]
    held = held_partitions(subject, last["row_sequence"])
    killed = row_time(last)
    times = [ticks(r["event_utc"]) for r in partition_rows(witness, "assigned")
             if held and held <= set(r["partitions"])]
    later = [t for t in times if t >= killed]
    return (min(later) - killed) // 10 if later else None


# ---------- the repeat ----------

def result(status, reasons, **values):
    output = {"status": status, "reasons": list(dict.fromkeys(reasons)), "counts": None,
              "counts_by_attempt": None, "membership": None, "reassignment_microseconds": None}
    output.update(values)
    return output


def count_repeat(folder):
    """Reads one repeat's folder and returns status, reasons, both counts, membership and reassignment time."""
    folder = Path(folder)
    case = read_json(folder / "case.json")
    broker = read_json(folder / "broker.json")
    invalid = []
    window = {p["partition"]: (p["start"], p["end"]) for p in broker["partitions"]}
    members = {role: load_member(folder, role, invalid) for role in ROLES}
    ledger = load_ledger(folder / "ledger.jsonl", invalid)
    try:
        start = read_json(folder / "consumer-start.json")
    except ValueError:
        start = None

    check_registration(members, invalid)
    for role in ROLES:
        check_record(members[role], invalid)
    # Later rules read the rows, so stop here if the rows cannot be trusted.
    if invalid:
        return result("invalid", invalid)

    all_rows = members["subject"]["rows"] + members["witness"]["rows"]
    processed = [r for r in all_rows if r.get("kind") == "processed"]
    snapshot = snapshot_by_role(start, members)
    check_endings(members, case.get("kill_count"), invalid)
    check_settings(case, members, invalid)
    check_start_line(snapshot, members, window, invalid)
    check_processed(processed, ledger, window, invalid)

    # "an unavailable read does not become a disagreement against fabricated values"
    stored = read_offsets(broker.get("offset_read"), list(window))
    if stored is not None and commit_disagrees(stored, all_rows):
        invalid.append("consumer_commit_record_disagreement")

    # "Existing invalid-run conditions take precedence over incompleteness"
    if invalid:
        return result("invalid", invalid)
    if stored is None:
        return result("incomplete", ["consumer_commit_evidence_unavailable"])
    if frontier_short(stored, window):
        return result("incomplete", ["consumer_commit_frontier_short"])

    values = {"counts": count_by_offset(processed, window),
              "counts_by_attempt": count_by_attempt(processed, ledger)}
    if case["scenario"] == "C03" and case.get("slow_mode"):
        values["membership"] = membership(members, snapshot, processed, case["window_ms"])
    if case["scenario"] == "C01":
        values["reassignment_microseconds"] = reassignment(members)
    return result("complete_valid", [], **values)


def main(arguments):
    if len(arguments) != 1:
        print("usage: judge_recount_counter.py <folder>", file=sys.stderr)
        return 2
    print(json.dumps(count_repeat(arguments[0]), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
