"""The decision rule and the report. Nothing here runs a model or reads a repository."""
import random
from collections import Counter

SETUPS = dict(two=("O1", "O2"), pair_1=("O1", "S"), pair_2=("O2", "S"))


def verdict(defect, serious_levels, owner):
    """serious, not serious, older (serious but there before the change), rejected or open (the owner must decide)."""
    if defect["id"] in owner:
        return owner[defect["id"]]

    def one(answer):
        if answer["valid"] != "yes":
            return "rejected"
        if answer["severity"] not in serious_levels:
            return "not serious"
        return "serious" if answer["origin"] == "change" else "older"
    answers = [one(answer) for answer in defect["judgements"]]
    if len(answers) == 2 and len(set(answers)) == 1:
        return answers[0]
    # Only a disagreement that could move a score needs the owner.
    if len(answers) == 2 and not {"serious", "older"} & set(answers):
        return "not serious"
    return "open"


def lead(change, defects):
    count = lambda runs: sum(1 for d in defects if d["change"] == change and set(d["raised_by"]) & set(runs))
    return (count(SETUPS["pair_1"]) + count(SETUPS["pair_2"])) / 2 - count(SETUPS["two"])


def sign_flip(values, scale=2):
    """Exact two-sided p: how often a total this far from 0 comes up when each change's sign is a coin toss."""
    whole = [round(abs(value) * scale) for value in values if round(value * scale)]
    observed = abs(sum(round(value * scale) for value in values))
    ways = Counter({0: 1})
    for size in whole:
        after = Counter()
        for total, number in ways.items():
            after[total + size] += number
            after[total - size] += number
        ways = after
    return sum(number for total, number in ways.items() if abs(total) >= observed) / 2 ** len(whole)


def lead_range(values, level=0.05):
    """The mean leads that the same test would not reject at `level`. None when there are too few changes to reject anything."""
    if not values or 2 / 2 ** len(values) >= level:
        return None
    step, low, high = 0.05, min(values), max(values)
    grid = [low + step * k for k in range(int(round((high - low) / step)) + 1)]
    kept = [m for m in grid if sign_flip([value - m for value in values], scale=20 * 1) > level]
    return (round(min(kept), 2), round(max(kept), 2)) if kept else (round(sum(values) / len(values), 2),) * 2


def power(count, early, planned_lead, spread, level=0.05, trials=2000, seed=1):
    """The simulated chance that the rule recommends the pair, early stop included. Leads vary by `spread` around `planned_lead`."""
    chance, wins = random.Random(seed), 0
    for _ in range(trials):
        values = [round(chance.gauss(planned_lead, spread) * 2) / 2 for _ in range(count)]
        wins += (not early or sum(values[:early]) > 0) and sum(values) > 0 and sign_flip(values) <= level
    return wins / trials


def spread_of(values):
    mean = sum(values) / len(values)
    return (sum((value - mean) ** 2 for value in values) / max(1, len(values) - 1)) ** 0.5


def summarise(changes, defects, planned, stopped=None, level=0.05):
    """`defects` hold their final verdict. `stopped` is None, "early", "weak", "cap" or "no reserve"."""
    serious = [d for d in defects if d["verdict"] == "serious"]
    values = [lead(change["id"], serious) for change in changes]
    p, total = sign_flip(values), sum(values)
    if stopped in ("early", "weak", "cap") or p > level or not total:
        result = "not shown"
    else:
        result = "the pair" if total > 0 else "two reviews"
    return dict(result=result, stopped=stopped, planned=planned, complete=len(changes), leads=dict(zip([c["id"] for c in changes], values)), total=total,
                p=p, range=lead_range(values) if values else None, serious=len(serious))


def _table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(str(x) for x in row) + " |" for row in rows]) + "\n"


def report(changes, defects, runs, planned, stopped, practice, sealed_note, caught_later=None, discarded=None):
    """`discarded` holds, for each role, the cost of its reviews that did not count, in every change that was begun."""
    main = summarise(changes, defects, planned, stopped)
    older = summarise(changes, [{**d, "verdict": "serious" if d["verdict"] == "older" else d["verdict"]} for d in defects], planned, stopped)
    serious = [d for d in defects if d["verdict"] == "serious"]
    found = lambda group, setup: sum(1 for d in group if set(d["raised_by"]) & set(setup))
    number = lambda value: "%g" % round(value, 2)
    say = {"the pair": "One ordinary review plus the specialist beat two ordinary reviews. The rule recommends the specialist; the owner decides.",
           "two reviews": "Two ordinary reviews beat the pair. The rule says not to add the specialist.",
           "not shown": "Not shown. The rule does not recommend the specialist."}[main["result"]]
    why = {None: "", "early": " The trial stopped early, because the pair did not lead after the first part.",
           "weak": " The trial stopped early, because it was too weak to find the planned lead.", "cap": " The trial stopped at its spending cap.",
           "no reserve": " Some changes were dropped and no reserve was left."}[stopped]
    text = "# Result of the reviewer trial\n\n"
    if practice:
        text += "**This was a practice trial. It shows only that the parts work together, and nothing about the reviewers.**\n\n"
    text += "%s%s\n\n" % (say, why)
    text += "- Lead of the pair: %s serious defects over %d of %d planned changes, p = %.4g.\n" % (number(main["total"]), len(changes), planned, main["p"])
    text += "- Mean lead per change, 95%% range: %s.\n" % ("%s to %s" % main["range"] if main["range"] else "not available with fewer than 6 changes")
    signs = [value for value in main["leads"].values() if value]
    text += "- Counting only which setup led: the pair on %d changes, two reviews on %d, level on %d (p = %.4g).\n" % (
        sum(v > 0 for v in signs), sum(v < 0 for v in signs), len(changes) - len(signs), sign_flip([1 if v > 0 else -1 for v in signs]))
    text += "- With serious defects older than the change included: lead %s, p = %.4g.\n\n" % (number(older["total"]), older["p"])
    text += "## Lead by change\n\n" + _table(["Change", "Kind", "Lead"], [[c["id"], c["kind"], number(main["leads"][c["id"]])] for c in changes]) + "\n"
    kinds = sorted({c["kind"] for c in changes})
    text += "## Lead by kind of change\n\n" + _table(["Kind", "Changes", "Lead"], [
        [k, sum(c["kind"] == k for c in changes), number(sum(main["leads"][c["id"]] for c in changes if c["kind"] == k))] for k in kinds]) + "\n"
    rows = []
    for kind in [*sorted({d["kind"] for d in serious}), "all"]:
        group = [d for d in serious if kind in ("all", d["kind"])]
        rows.append([kind, len(group), number((found(group, ["O1"]) + found(group, ["O2"])) / 2), found(group, SETUPS["two"]),
                     number((found(group, SETUPS["pair_1"]) + found(group, SETUPS["pair_2"])) / 2), found(group, ["S"])])
    text += "## Serious defects by kind\n\n" + _table(["Kind", "Total", "One ordinary (average)", "Two ordinary", "The pair (average)", "Specialist alone"], rows) + "\n"
    paid = {role: [run["usd"] for run in runs if run["role"] == role] for role in ("O1", "O2", "S")}
    cost = {role: None if None in found_costs or not found_costs else sum(found_costs) for role, found_costs in paid.items()}
    lost = {role: (discarded or {}).get(role, 0) for role in paid}
    cost = {role: None if usd is None else usd + lost[role] for role, usd in cost.items()}
    second = None if None in (cost["O1"], cost["O2"]) else (cost["O1"] + cost["O2"]) / 2
    one, two, pair = rows[-1][2:5]
    added = [["Second ordinary review", float(two) - float(one), second, (lost["O1"] + lost["O2"]) / 2], ["Specialist", float(pair) - float(one), cost["S"], lost["S"]]]
    text += "## What an extra review adds\n\n" + _table(["Extra review", "Serious defects added", "Cost (USD)", "Of it for discarded reviews (USD)", "Cost per added defect (USD)"], [
        [name, number(more), "unknown" if spent is None else "%.2f" % spent, "%.2f" % wasted, "-" if spent is None or more <= 0 else "%.2f" % (spent / more)] for name, more, spent, wasted in added]) + (
        "\nA review that leaked or broke off was discarded and run again. Its cost is part of what this kind of review costs, also in a change that was dropped. "
        "Reviews that finished well in a change that was dropped or is not complete are left out.\n\n")
    known = lambda value: "unknown" if value is None else value
    minutes = lambda seconds: "unknown" if seconds is None else "%.1f" % (seconds / 60)

    def used(key, *setups):
        """What a setup used in all changes. With several setups, their average."""
        totals = [[run[key] for run in runs if run["role"] in setup] for setup in setups]
        return None if not runs or any(None in values for values in totals) else sum(map(sum, totals)) / len(setups)

    wide = {"One ordinary (average)": (("O1",), ("O2",)), "Two ordinary": (SETUPS["two"],), "The pair (average)": (SETUPS["pair_1"], SETUPS["pair_2"]), "Specialist alone": (("S",),)}
    of = lambda verdict, setups: number(sum(found([d for d in defects if d["verdict"] == verdict], setup) for setup in setups) / len(setups))
    tokens = lambda value: "unknown" if value is None else "%d" % round(value)
    text += "## What each setup reported and used\n\n" + _table(["Setup", "Serious", "Not serious", "Serious but older", "Rejected", "Tokens", "Minutes"], [
        [name, *(of(verdict, setups) for verdict in ("serious", "not serious", "older", "rejected")), tokens(used("processed", *setups)), minutes(used("seconds", *setups))]
        for name, setups in wide.items()]) + "\nA finding that one judge rejected and the other called not serious counts as not serious. It cannot move the score, so the owner is not asked. Tokens and minutes are those of the reviews that counted.\n\n"
    text += "## Runs\n\n" + _table(["Change", "Run", "Cost (USD)", "Tokens", "Minutes", "Largest context (tokens)", "Times summarised", "Locked in by"], [
        [r["change"], r["role"], "unknown" if r["usd"] is None else "%.2f" % r["usd"], known(r["processed"]), minutes(r["seconds"]), known(r["largest_context"]), known(r["summarised"]), r["protection"]] for r in runs]) + "\n"
    text += "%s\n\n" % sealed_note
    text += "Verdicts: " + ", ".join("%s %d" % item for item in sorted(Counter(d["verdict"] for d in defects).items())) + ".\n"
    if caught_later is not None:
        only = [d["id"] for d in serious if d["raised_by"] == ["S"]]
        text += "Found only by the specialist and caught later anyway: %d of %d.\n" % (len(set(only) & set(caught_later)), len(only))
    text += "\n## Every defect\n\n" + _table(["Defect", "Verdict", "Raised by", "Kind", "Place", "Claim"], [
        [d["id"], d["verdict"], ", ".join(d["raised_by"]), d["kind"], "`%s`" % d.get("place", ""), d.get("claim", "").replace("|", "\\|").replace("\n", " ")] for d in defects])
    return main, text
