"""The 53 hand-worked cases for judge_recount_counter.py, used by test_judge_recount.py.

Each case builds one repeat's input folder and states its expected answer as a literal worked out by hand.
Nothing here counts anything. The base repeat is partition 0 with offsets 10 and 11 (read by the subject) and
partition 1 with offsets 20 to 22 (read by the witness). The rules tested are in docs/adr/ADR-022.md and
scenarios/C03/expected.yaml.
"""
import datetime
import json
import pathlib

# The counter accepts any outcome word that does not mean failure, and does not read "observed".
OFFSET_READ_OK = "returned"
def observed_value(start, end):
    return end - start

UNSET = -1001
BASE = datetime.datetime(2026, 1, 5, 10, 0, 0)
TOPIC = "document-events"


def t(seconds):
    """Seconds after BASE, given as a string with up to 7 decimals -> the writer's time format."""
    whole, _, frac = str(seconds).partition(".")
    stamp = BASE + datetime.timedelta(seconds=int(whole))
    return stamp.strftime("%Y-%m-%dT%H:%M:%S.") + frac.ljust(7, "0") + "Z"


# ---- ledger ------------------------------------------------------------
def ledger_row(n, delivered=True):
    """Message n: attempt a<n>, key tenant-1/doc-<n>, sequence n."""
    identity = dict(scenario_id="S", configuration_id="C", run_id="run-1", instance_id="loadgen-0",
                    expected_instance_id="loadgen-0", client_id="loadgen-0")
    attempt = dict(instance_id="loadgen-0", attempt_id=f"a{n}", ordinal=n, tenant_id="tenant-1",
                   document_id=f"doc-{n}", key=f"tenant-1/doc-{n}", sequence=n, event_type="uploaded",
                   planned_microseconds=n * 1000, invoked_microseconds=n * 1000 + 5)
    return dict(schema_version=1, identity=identity, attempt=attempt, completion_source="callback",
                delivered=delivered, error_code=0 if delivered else -192,
                error_name="NoError" if delivered else "Local_MsgTimedOut",
                persistence_status=2 if delivered else 0, persistence_provenance="native_callback",
                completed_microseconds=n * 1000 + 900, delivery_latency_ms=0.9,
                synchronous_call_duration_ms=None)


# ---- record rows (row_sequence is filled in by Case.write) --------------
def assigned(at, *parts):
    return dict(kind="partition_event", event="assigned", partitions=list(parts), event_utc=t(at))


def revoked(at, *parts):
    return dict(kind="partition_event", event="revoked", partitions=list(parts), event_utc=t(at))


def lost(at, *parts):
    return dict(kind="partition_event", event="lost", partitions=list(parts), event_utc=t(at))


def processed(p, o, start, end=None, slow=False, n=None):
    """Message number n defaults to the offset: offset 10 is attempt a10."""
    n = o if n is None else n
    if end is None:
        whole = int(str(start).split(".")[0])
        end = str(whole) + ".5"
    return dict(kind="processed", topic=TOPIC, partition=p, offset=o, producer_instance_id="loadgen-0",
                attempt_id=f"a{n}", key=f"tenant-1/doc-{n}", sequence=n, slow=slow,
                processing_started_utc=t(start), processing_ended_utc=t(end))


def commit(at, *entries, error=0):
    """entries: (partition, offset) or (partition, offset, partition_error)."""
    offsets = [dict(topic=TOPIC, partition=e[0], offset=e[1], error_code=e[2] if len(e) > 2 else 0)
               for e in entries]
    return dict(kind="commit", source="callback", outcome="callback", error_code=error,
                error_reason=None if error == 0 else "Broker: request failed", submitted=None,
                offsets=offsets, event_utc=t(at))


def kill_intent(at, p, o):
    return dict(kind="kill_intent", partition=p, offset=o, event_utc=t(at))


ORDER = ["schema_version", "kind", "instance_id", "row_sequence"]


def finish(row, instance, sequence):
    row = dict(row)
    row.update(schema_version=1, instance_id=instance, row_sequence=sequence)
    return {**{k: row[k] for k in ORDER}, **{k: v for k, v in row.items() if k not in ORDER}}


class Member:
    def __init__(self, role, scenario, configuration, rows, registered):
        self.role = role
        self.instance = f"{role}-pod"
        self.node = "node-a"
        self.rows = rows
        self.registered = registered
        self.completion = True
        self.registration = True
        self.record = True
        self.first_read = 0
        self.sequences = None  # override of row_sequence values
        self.split = None      # row index at which a second record file starts
        settings = {
            "allow.auto.create.topics": "false", "auto.commit.interval.ms": "5000",
            "auto.offset.reset": "latest", "client.id": self.instance, "enable.auto.commit": "true",
            "enable.auto.offset.store": "false", "group.id": "group-run-1-r1", "group.protocol": "classic",
            "heartbeat.interval.ms": "3000", "isolation.level": "read_committed",
            "max.poll.interval.ms": "300000", "partition.assignment.strategy": "range,roundrobin",
            "session.timeout.ms": "30000"}
        if role == "subject" and scenario == "C03":
            settings["max.poll.interval.ms"] = "60000"
        if role == "subject" and scenario == "C01" and configuration == "C1":
            settings["session.timeout.ms"] = "45000"
        self.settings = settings


class Case:
    """Base repeat: p0 = offsets 10,11 (subject); p1 = offsets 20,21,22 (witness); 5 delivered messages."""

    def __init__(self, scenario="C03", configuration="C1", slow_mode="pause"):
        self.case = dict(scenario=scenario, configuration=configuration, window_ms=360000,
                         kill_count=1 if scenario == "C01" else None, slow_mode=slow_mode)
        self.ledger = [ledger_row(n) for n in (10, 11, 20, 21, 22)]
        self.partitions = {0: (10, 12), 1: (20, 23)}
        self.offsets = [dict(partition=0, offset=12, error_code=0), dict(partition=1, offset=23, error_code=0)]
        self.subject = Member("subject", scenario, configuration, [], "0")
        self.witness = Member("witness", scenario, configuration, [], "2")

    def set_offset(self, p, value):
        for entry in self.offsets:
            if entry["partition"] == p:
                entry["offset"] = value

    def write(self, directory):
        """Writes <directory>/input/."""
        inp = directory / "input"
        inp.mkdir(parents=True)

        def dump(path, value):
            path.write_text(json.dumps(value, separators=(",", ":")) + "\n", encoding="ascii")

        def lines(path, values):
            path.write_text("".join(json.dumps(v, separators=(",", ":")) + "\n" for v in values),
                            encoding="ascii")

        dump(inp / "case.json", self.case)
        lines(inp / "ledger.jsonl", self.ledger)
        members = []
        for m in (self.subject, self.witness):
            members.append(dict(instance_id=m.instance, first_read_last_row_sequence=m.first_read,
                                second_read_last_row_sequence=m.first_read))
        dump(inp / "consumer-start.json", dict(members=members))
        dump(inp / "broker.json", dict(
            partitions=[dict(partition=p, start=s, end=e, observed=observed_value(s, e))
                        for p, (s, e) in sorted(self.partitions.items())],
            offset_read=dict(outcome=OFFSET_READ_OK, error_code=0,
                             requested_partitions=sorted(self.partitions), offsets=self.offsets)))
        for m in (self.subject, self.witness):
            folder = inp / m.role
            folder.mkdir()
            common = dict(run_id="run-1", scenario_id=self.case["scenario"],
                          configuration_id=self.case["configuration"], phase=self.case["configuration"],
                          repeat_number=1, role=m.role, instance_id=m.instance, job_name=f"{m.role}-job")
            if m.registration:
                dump(folder / "registration.json", dict(
                    schema_version=1, kind="consumer_registration", **common, pod_name=m.instance,
                    pod_uid=f"{m.role}-uid", node_name=m.node, source_commit="0" * 40,
                    group_id="group-run-1-r1", effective_settings=m.settings, registered_utc=t(m.registered)))
            sequences = m.sequences or list(range(len(m.rows)))
            assert len(sequences) == len(m.rows), directory.name
            rows = [finish(r, m.instance, s) for r, s in zip(m.rows, sequences)]
            if m.record:
                (folder / "record").mkdir()
                if m.split:
                    lines(folder / "record" / "000000.jsonl", rows[:m.split])
                    lines(folder / "record" / "000001.jsonl", rows[m.split:])
                else:
                    lines(folder / "record" / "000000.jsonl", rows)
            if m.completion:
                dump(folder / "completion.json", dict(
                    schema_version=1, kind="consumer_completion", **common, pod_uid=f"{m.role}-uid",
                    source_commit="0" * 40, rows=len(rows), record_blobs=2 if m.split else 1,
                    messages_processed=sum(r["kind"] == "processed" for r in rows), closed_utc=t("370")))


# ---- expected answers ---------------------------------------------------
def counts(once, again, extra, never):
    return dict(processed_once=once, processed_again=again, processed_again_extra_rows=extra,
                committed_never_processed=never)


def membership(partition=0, offset=10, slow_rows=1, lost_rows=0, revoked_rows=0, witness_rows=0,
               during=False, takeover=None, commits_after=0):
    return dict(slow_partition=partition, slow_offset=offset, slow_processed_rows=slow_rows,
                subject_lost_rows=lost_rows, subject_revoked_rows=revoked_rows,
                witness_assigned_rows=witness_rows, witness_assigned_slow_partition_during_slow=during,
                witness_takeover_microseconds=takeover, subject_commit_entries_after_lost=commits_after)


def valid(c, by_attempt=None, m=None, reassignment=None):
    return dict(status="complete_valid", counts=c, counts_by_attempt=by_attempt or c, membership=m,
                reassignment_microseconds=reassignment)


def refused(status):
    return dict(status=status, counts=None, counts_by_attempt=None, membership=None,
                reassignment_microseconds=None)


ALL_ONCE = counts(5, 0, 0, 0)
QUIET = membership()


def base():
    """C03 C1 pause run. Nothing moves. Close-time revokes sit at B (360) and later."""
    c = Case()
    c.subject.rows = [assigned("5", 0), processed(0, 10, "20", "110", slow=True), processed(0, 11, "111"),
                      commit("115", (0, 12), (1, UNSET)), revoked("360", 0)]
    c.witness.rows = [assigned("6", 1), processed(1, 20, "30"), processed(1, 21, "31"), processed(1, 22, "32"),
                      commit("35", (0, UNSET), (1, 23)), revoked("362", 1)]
    return c


CASES = {}


def case(name, expected):
    def add(build):
        CASES[name] = (build, expected)
        return build
    return add


def variant(name, expected, change):
    def build():
        c = base()
        change(c)
        return c
    CASES[name] = (build, expected)


def w(c):
    return c.witness.rows


# ---- counting -------------------------------------------------------------
variant("01_all_once", valid(ALL_ONCE, m=QUIET), lambda c: None)
variant("02_both_members_process_one", valid(counts(4, 1, 1, 0), m=QUIET),
        lambda c: c.subject.rows.insert(3, processed(1, 21, "112")))


def three_times(c):
    c.subject.rows.insert(3, processed(1, 21, "112"))
    w(c).insert(4, processed(1, 21, "33"))


variant("03_one_message_three_times", valid(counts(4, 1, 2, 0), m=QUIET), three_times)
variant("04_committed_never_processed", valid(counts(4, 0, 0, 1), m=QUIET), lambda c: w(c).pop(2))


def short(c, keep_row):
    if not keep_row:
        w(c).pop(3)
    w(c)[-2] = commit("35", (1, 22))
    c.set_offset(1, 22)


variant("05_not_reached_no_row", refused("incomplete"), lambda c: short(c, False))
variant("06_not_reached_with_row", refused("incomplete"), lambda c: short(c, True))


def no_match(c):
    w(c)[-2] = commit("35", (1, 22))


variant("07_offset_without_matching_commit", refused("invalid"), no_match)


def larger_in_records(c):
    w(c)[-2] = commit("35", (1, 22))
    w(c).insert(-1, commit("40", (1, 23)))
    c.set_offset(1, 22)


variant("08_larger_record_value_does_not_overrule", refused("incomplete"), larger_in_records)
variant("09_extra_larger_value_is_not_disagreement", valid(ALL_ONCE, m=QUIET),
        lambda c: w(c).insert(-1, commit("40", (1, 25))))


def failed_partition(c):
    w(c)[-2] = commit("35", (1, 23, 27))


def failed_overall(c):
    w(c)[-2] = commit("35", (1, 23), error=-195)


variant("10_only_match_has_partition_error", refused("invalid"), failed_partition)
variant("11_only_match_has_overall_error", refused("invalid"), failed_overall)


def failed_then_ok(c):
    w(c).insert(4, commit("33", (1, 23), error=-195))


variant("12_failed_entry_beside_successful_one", valid(ALL_ONCE, m=QUIET), failed_then_ok)
variant("13_no_stored_offset_but_successful_entry", refused("invalid"), lambda c: c.set_offset(1, UNSET))


def unset_no_entry(c):
    w(c)[-2] = commit("35", (1, UNSET))
    c.set_offset(1, UNSET)


variant("14_no_stored_offset_no_entry", refused("incomplete"), unset_no_entry)
variant("15_other_negative_offset", refused("invalid"), lambda c: c.set_offset(1, -1))


def empty(c, stored, entry):
    c.partitions[2] = (5, 5)
    c.offsets.append(dict(partition=2, offset=stored, error_code=0))
    w(c)[0] = assigned("6", 1, 2)
    if entry:
        w(c).insert(-1, commit("40", (2, stored)))


variant("16_empty_partition_unset", valid(ALL_ONCE, m=QUIET), lambda c: empty(c, UNSET, False))
variant("17_empty_partition_stored_with_entry", valid(ALL_ONCE, m=QUIET), lambda c: empty(c, 5, True))
variant("18_empty_partition_stored_without_entry", refused("invalid"), lambda c: empty(c, 5, False))

# ---- record shape, assignment, join ----------------------------------------
variant("19_row_sequence_gap", refused("invalid"),
        lambda c: setattr(c.witness, "sequences", [0, 1, 2, 4, 5, 6]))
variant("20_row_sequence_repeated", refused("invalid"),
        lambda c: setattr(c.witness, "sequences", [0, 1, 2, 2, 3, 4]))
variant("21_partition_unowned_at_start", refused("invalid"), lambda c: w(c).__setitem__(0, assigned("6")))
variant("22_partition_owned_by_both_at_start", refused("invalid"),
        lambda c: w(c).__setitem__(0, assigned("6", 0, 1)))
variant("23_row_at_end_offset", refused("invalid"), lambda c: w(c).insert(4, processed(1, 23, "33", n=22)))
variant("24_row_below_start_offset", refused("invalid"), lambda c: w(c).insert(4, processed(1, 19, "33", n=20)))
variant("25_row_without_ledger_row", refused("invalid"), lambda c: c.ledger.pop(3))
variant("26_key_disagrees", refused("invalid"), lambda c: w(c)[2].update(key="tenant-1/doc-99"))
variant("27_sequence_disagrees", refused("invalid"), lambda c: w(c)[2].update(sequence=99))
variant("28_undelivered_attempt_ignored", valid(ALL_ONCE, m=QUIET),
        lambda c: c.ledger.append(ledger_row(30, delivered=False)))

# ---- endings, members, offset read -----------------------------------------
variant("29_witness_no_completion", refused("invalid"), lambda c: setattr(c.witness, "completion", False))
variant("30_subject_no_completion_no_kill_configured", refused("invalid"),
        lambda c: setattr(c.subject, "completion", False))
variant("31_kill_intent_without_kill_count", refused("invalid"),
        lambda c: c.subject.rows.insert(-1, kill_intent("200", 0, 11)))
variant("32_one_member_registered", refused("invalid"), lambda c: setattr(c.witness, "registration", False))
variant("33_member_record_missing", refused("invalid"), lambda c: setattr(c.witness, "record", False))
variant("34_offset_read_lacks_a_partition", refused("incomplete"), lambda c: c.offsets.pop(1))
variant("35_offset_read_partition_error", refused("incomplete"),
        lambda c: c.offsets[1].update(offset=UNSET, error_code=7))
variant("36_offset_read_duplicate_partition", refused("incomplete"),
        lambda c: c.offsets.append(dict(partition=1, offset=23, error_code=0)))


def invalid_and_short(c):
    short(c, True)
    c.witness.sequences = [0, 1, 2, 4, 5, 6]


variant("37_invalid_beats_incomplete", refused("invalid"), invalid_and_short)


# ---- C03 membership ----------------------------------------------------------
def inline(subject_rows, witness_rows, subject_registered="0", witness_registered="1"):
    c = Case(configuration="C0", slow_mode="inline")
    c.subject.rows, c.witness.rows = subject_rows, witness_rows
    c.subject.registered, c.witness.registered = subject_registered, witness_registered
    return c


def witness_takes_over(at):
    """Witness handles p1, then is assigned 0 and 1 at `at`, reprocesses p0 and commits both."""
    return [assigned("6", 1), processed(1, 20, "7"), processed(1, 21, "8"), processed(1, 22, "9"),
            assigned(at, 0, 1), processed(0, 10, "200"), processed(0, 11, "201"),
            commit("205", (0, 12), (1, 23))]


def subject_slow_then_lost(start="20", end="110"):
    return [assigned("5", 0), processed(0, 10, start, end, slow=True), lost("112", 0)]


def m1():
    c = inline([assigned("5", 0),
                processed(0, 10, "20.0000009", "110.0000009", slow=True),
                lost("110.1", 0),
                commit("110.2", (0, UNSET)),
                commit("110.3", (0, 11), (1, 22)),
                commit("110.35", (0, 11, 27)),
                commit("110.4", (0, 11), error=-195),
                assigned("115", 0),
                commit("116", (0, 11))],
               [assigned("6", 1), processed(1, 20, "7"), processed(1, 21, "8"), processed(1, 22, "9"),
                revoked("64.9", 1), assigned("65", 0, 1), processed(0, 10, "66"), processed(0, 11, "67"),
                commit("70", (0, 12), (1, 23)), revoked("114.8", 0, 1), assigned("115", 1)])
    c.subject.split = 3
    return c


M1_COUNTS = counts(4, 1, 1, 0)
CASES["40_inline_takeover_floor_and_commits_after_lost"] = (m1, valid(M1_COUNTS, m=membership(
    slow_rows=2, lost_rows=1, witness_rows=2, during=True, takeover=44999999, commits_after=1)))

CASES["41_no_assigned_after_lost_counts_to_last_row_before_B"] = (lambda: inline(
    [assigned("5", 0), commit("15", (0, 10)), processed(0, 10, "20", "110", slow=True), lost("112", 0),
     commit("200", (0, 11)), commit("359.9999999", (0, 11), (1, 22)), commit("360", (0, 11)),
     lost("360.5", 0), commit("361", (0, 11))],
    witness_takes_over("65")),
    valid(M1_COUNTS, m=membership(slow_rows=2, lost_rows=1, witness_rows=1, during=True,
                                  takeover=45000000, commits_after=2)))

CASES["42_two_lost_rows_first_one_governs"] = (lambda: inline(
    [assigned("5", 0), processed(0, 10, "20", "110", slow=True), lost("112", 0), assigned("120", 0),
     commit("121", (0, 11)), lost("130", 0), commit("131", (0, 11)), assigned("140", 0)],
    witness_takes_over("65")),
    valid(M1_COUNTS, m=membership(slow_rows=2, lost_rows=2, witness_rows=1, during=True,
                                  takeover=45000000, commits_after=0)))

# B = 0 + 360, from the witness, which registered first here.
CASES["43_boundary_B_from_earlier_registration_and_takeover_at_start"] = (lambda: inline(
    [assigned("5", 0), processed(0, 10, "20", "110", slow=True), lost("359.9999999", 0),
     revoked("360", 0), lost("360", 0), lost("361", 0)],
    witness_takes_over("20") + [assigned("359.9999999", 1), assigned("360", 0), assigned("361", 1)],
    subject_registered="3", witness_registered="0"),
    valid(M1_COUNTS, m=membership(slow_rows=2, lost_rows=1, witness_rows=2, during=True, takeover=0)))

CASES["44_assigned_exactly_at_processing_end"] = (lambda: inline(
    subject_slow_then_lost(), witness_takes_over("110")),
    valid(M1_COUNTS, m=membership(slow_rows=2, lost_rows=1, witness_rows=1, during=True, takeover=90000000)))

CASES["45_assigned_one_tick_after_processing_end"] = (lambda: inline(
    subject_slow_then_lost(), witness_takes_over("110.0000001")),
    valid(M1_COUNTS, m=membership(slow_rows=2, lost_rows=1, witness_rows=1, during=False, takeover=90000000)))


def m46():
    # p0 goes to the witness only at B (close of the subject); the witness never processes it before B.
    return inline([assigned("5", 0), processed(0, 10, "20", "110", slow=True), processed(0, 11, "111"),
                   commit("115", (0, 12))],
                  [assigned("6", 1), processed(1, 20, "7"), processed(1, 21, "8"), processed(1, 22, "9"),
                   commit("12", (1, 23)), assigned("360", 0, 1)])


CASES["46_assigned_exactly_at_B_not_counted"] = (m46, valid(ALL_ONCE, m=membership()))


def m47():
    return inline([assigned("5", 0), processed(0, 10, "20", "110", slow=True), processed(0, 11, "111"),
                   commit("115", (0, 12))],
                  [assigned("6", 1), processed(1, 20, "7"), processed(1, 21, "8"), processed(1, 22, "9"),
                   commit("12", (1, 23)), assigned("65", 1)])


CASES["47_witness_assigned_without_slow_partition"] = (m47, valid(ALL_ONCE, m=membership(witness_rows=1)))


def m48():
    c = inline([assigned("2", 0, 1), revoked("4", 0, 1), assigned("5", 0),
                processed(0, 10, "20", "110", slow=True), revoked("112", 0), commit("113", (0, 11)),
                assigned("115", 0), commit("120", (0, 12))],
               witness_takes_over("80"))
    c.subject.first_read = 2
    return c


CASES["48_revoked_after_start_counted_pre_start_revoke_not"] = (m48, valid(M1_COUNTS, m=membership(
    slow_rows=2, revoked_rows=1, witness_rows=1, during=True, takeover=60000000)))


# ---- C01 -----------------------------------------------------------------------
def killed(configuration="C0", at="20.1234567", taken="50.123456"):
    c = Case("C01", configuration, None)
    c.subject.rows = [assigned("5", 0), kill_intent(at, 0, 10)]
    c.subject.completion = False
    c.witness.rows = [assigned("6", 1), processed(1, 20, "7"), processed(1, 21, "8"), processed(1, 22, "9"),
                      revoked("49", 1), assigned(taken, 0, 1), processed(0, 10, "51"), processed(0, 11, "52"),
                      commit("55", (0, 12), (1, 23)), revoked("362", 0, 1)]
    return c


CASES["50_c01_same_node_reassignment_floor"] = (killed, valid(ALL_ONCE, reassignment=29999999))


def different_nodes():
    c = killed()
    c.witness.node = "node-b"
    return c


CASES["51_c01_different_nodes"] = (different_nodes, valid(ALL_ONCE, reassignment=None))


def skipped():
    c = killed("C1", at="20", taken="65.0000019")
    del c.witness.rows[6:8]  # p0 is never processed by the witness
    return c


CASES["52_c01_committed_never_processed"] = (skipped, valid(counts(3, 0, 0, 2), reassignment=45000001))


def no_intent():
    c = killed()
    c.subject.rows.pop()
    c.witness.rows = [assigned("6", 1), processed(1, 20, "7"), processed(1, 21, "8"), processed(1, 22, "9"),
                      commit("55", (1, 23))]
    c.set_offset(0, UNSET)  # nothing committed for p0: a judge that misses the tested rule says "incomplete"
    return c


CASES["53_c01_killed_without_kill_intent"] = (no_intent, refused("invalid"))


def row_after_intent():
    c = no_intent()
    c.subject.rows = [assigned("5", 0), kill_intent("20", 0, 10), processed(0, 10, "21")]
    return c


CASES["54_c01_row_after_kill_intent"] = (row_after_intent, refused("invalid"))


def completed_without_intent():
    c = base()
    c.case = dict(scenario="C01", configuration="C0", window_ms=360000, kill_count=1, slow_mode=None)
    c.subject = Member("subject", "C01", "C0", [assigned("5", 0), processed(0, 10, "20"), processed(0, 11, "21"),
                                                commit("25", (0, 12)), revoked("360", 0)], "0")
    c.witness = Member("witness", "C01", "C0", c.witness.rows, "2")
    return c


CASES["55_c01_kill_configured_subject_completed_normally"] = (completed_without_intent, refused("invalid"))


def c01_witness_dead():
    c = no_intent()
    c.subject.rows = [assigned("5", 0), kill_intent("20", 0, 10)]
    c.witness.completion = False
    return c


CASES["56_c01_witness_no_completion"] = (c01_witness_dead, refused("invalid"))

def write_case(name, directory):
    """Builds one case under directory. Returns (input folder, expected answer)."""
    build, expected = CASES[name]
    target = directory / name
    build().write(target)
    return target / "input", expected
