#!/usr/bin/env python3
"""Run a trial: is one ordinary review plus a specialist better than two ordinary reviews? README.md explains every command."""
import argparse
import hashlib
import fcntl
import json
import os
import random
import re
import shlex
import shutil
import signal
import sys
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import copies
import findings
import prove
import records
import score
import seal
from common import TrialError, clone_folder, git, last_json, read_json, write_json

HERE = Path(__file__).resolve().parent
ROLES = ("O1", "O2", "S")
UNREADABLE = (ValueError, KeyError, TypeError, AttributeError)  # what a reader raises on a record of an unknown shape
LETTERS = ("A", "B", "C")
NEEDED = ("repository", "changes", "early_changes", "seed", "spending_cap_usd", "severities", "serious", "serious_means", "finding_pattern", "clean_pattern",
          "ordinary_scope", "specialist_scope", "report_format", "reviewer", "writer", "judges")


def fill(template, **values):
    """Replace only the named placeholders, because the prompts also hold JSON braces."""
    for name, value in values.items():
        template = template.replace("{%s}" % name, str(value))
    return template

# The step from which a repair makes things again, by script or setting. What is not listed can change every step after the reviews.
MADE_BY = {"prove.py": "proofs", "prompts/prove.md": "proofs", "tests": "proofs", "prover": "proofs", "judges": "judgements", "score.py": None, "reviewer": None, "parallel": None}
STEPS = ("defects", "proofs", "judgements")

UNUSED = "If it was launched, import it. If not, run `import-review <folder> <copy> --unused`"


class RunFailed(TrialError):
    """A model run that gave nothing to use. `usd` is the cost that its record tells, or None."""
    def __init__(self, text, usd=None):
        super().__init__(text)
        self.usd = usd


class Trial:
    def __init__(self, folder):
        self.folder = Path(folder).resolve()
        self.settings = read_json(self.folder / "settings.json")
        missing = [name for name in NEEDED if name not in self.settings]
        if missing:
            raise TrialError("settings.json lacks: " + ", ".join(missing))
        self.source = (self.folder / self.settings["repository"]).resolve()
        self.private = self.folder / "private"
        self.lock, self.reserved = threading.RLock(), 0  # runs whose expected cost is set aside
        self.settled_runs, self.going = threading.Condition(self.lock), 0  # changes under review that are not waiting for money
        self.waiting = []  # how many runs each waiting change still needs
        self.queued = {}  # the same for the changes that no thread has taken up yet
        self.state = read_json(self.private / "state.json") if (self.private / "state.json").exists() else None

    # --- state

    def save(self):
        with self.lock:
            write_json(self.private / "state.json", self.state)

    def frozen_files(self):
        own = [path for pattern in ("*.py", "prompts/*.md") for path in sorted(HERE.glob(pattern))]
        mine = [self.folder / "settings.json", self.folder / "draw.json"]
        if "review_prompt" in self.settings:
            mine.append(self.folder / self.settings["review_prompt"])
        name = lambda path: str(path.relative_to(HERE)) if path in own else "trial/" + os.path.relpath(path, self.folder)
        return {name(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in own + mine}

    def trial_rules(self):
        """What may not change once a review exists, or early and late changes would be measured differently."""
        s, files = self.settings, self.frozen_files()
        model = lambda role: [role.get("vendor"), role.get("model"), role.get("run_as")]
        out = {name: s.get(name) for name in ("repository", "changes", "early_changes", "planned_lead", "planned_from_earlier_runs", "practice", "seed",
                                              "spending_cap_usd", "severities", "serious", "serious_means", "ordinary_scope", "specialist_scope", "report_format")}
        out.update(reviewer=model(s["reviewer"]), writer=model(s["writer"]), judges=[model(role) for role in s["judges"]])
        out["tests are used"] = bool(s.get("tests"))
        for name in ("trial/draw.json", "prompts/judge.md", "trial/" + s["review_prompt"] if "review_prompt" in s else "prompts/review.md"):
            out[name] = files[name]
        return json.loads(json.dumps(out))

    def forbidden(self):
        """What no run may open or even list, whatever paths its role names."""
        return [self.source, git(self.source, "rev-parse", "--path-format=absolute", "--git-common-dir").strip(), self.private]

    def need_frozen(self):
        if not self.state:
            raise TrialError("run `draw` and `freeze` first")
        now, then = self.frozen_files(), self.state["freezes"][-1]["files"]
        changed = sorted(name for name in now.keys() | then.keys() if now.get(name) != then.get(name))
        if changed:
            raise TrialError("changed since the freeze: %s. Put it back, or run `freeze --reason ...`, which the report will print" % ", ".join(changed))

    def change(self, name):
        return self.state["changes"][name]

    def complete(self, name):
        return all(self.change(name)["runs"].get(role, {}).get("accepted") for role in ROLES)

    # --- draw and freeze

    def check_plan(self):
        s = self.settings
        if not records.is_amount(s["spending_cap_usd"]) or not s["spending_cap_usd"]:
            raise TrialError("the trial does not start without a spending cap")
        if s["changes"] < 6 and not s.get("practice"):
            raise TrialError("fewer than 6 changes can never pass the test; set \"practice\": true for a trial run of the tool")
        if not 0 <= s["early_changes"] < s["changes"]:
            raise TrialError("early_changes must be from 0 to one less than changes")

    def draw(self):
        if self.state or (self.folder / "draw.json").exists():
            raise TrialError("already drawn: drawing again until it looks right would spoil the trial")
        s, pool = self.settings, []
        self.check_plan()
        for item in read_json(self.folder / "candidates.json"):
            name = str(item.get("id"))
            if item.get("used_to_choose_specialist"):
                continue
            if item.get("confirmed") is not True:
                raise TrialError("candidate %s is not confirmed: check that its reviewed commit is from before any review fix" % name)
            if not name.replace("-", "").replace("_", "").isalnum() or not item.get("kind"):
                raise TrialError("candidate %s needs a kind, and an id of letters, digits, - and _" % name)
            texts = []
            for part in item.get("specification", []):
                if "path" in part:
                    texts.append((self.folder / part["path"]).read_text(encoding="utf-8"))
                elif "file" in part:
                    words = git(self.source, "show", "%s:%s" % (part["at"], part["file"]))
                    texts.append(words and "# %s\n\n%s" % (part["file"], words))
                else:
                    texts.append(part.get("text", ""))
            if not texts or not all(text.strip() for text in texts):
                raise TrialError("candidate %s has no specification" % name)
            reviewed = git(self.source, "rev-parse", "--verify", item["reviewed"] + "^{commit}").strip()
            base = copies.merge_base(self.source, item["base"], reviewed)
            if not copies.changed_files(self.source, base, reviewed):
                raise TrialError("candidate %s changes nothing" % name)
            pool.append(dict(id=name, kind=item["kind"], reviewed=reviewed, base=base, specification=texts))
        if len({c["id"] for c in pool}) != len(pool):
            raise TrialError("two candidates have the same id")
        if len(pool) < s["changes"]:
            raise TrialError("%d usable candidates, but %d changes are planned" % (len(pool), s["changes"]))
        # A branch name could move while the trial runs, so only commits are kept.
        rules = s.get("rules") and {**s["rules"], "commit": git(self.source, "rev-parse", "--verify", s["rules"]["commit"] + "^{commit}").strip()}
        copies.check_rules_name_no_change(self.source, rules, [c["id"] for c in pool], s.get("mention_patterns", [r"#{id}\b", r"pull/{id}\b"]))
        chance, kinds = random.Random(s["seed"]), {}
        for item in sorted(pool, key=lambda c: c["id"]):
            kinds.setdefault(item["kind"], []).append(item)
        share = {kind: s["changes"] * len(items) / len(pool) for kind, items in kinds.items()}
        take = {kind: int(part) for kind, part in share.items()}
        for kind in sorted(share, key=lambda k: (take[k] - share[k], k))[:s["changes"] - sum(take.values())]:
            take[kind] += 1
        order, reserve = [], {}
        for kind in sorted(kinds):
            chance.shuffle(kinds[kind])
            order += [((place + 0.5) / take[kind], kind, item) for place, item in enumerate(kinds[kind][:take[kind]])]
            reserve[kind] = [item["id"] for item in kinds[kind][take[kind]:]]
        drawn = [item["id"] for _, _, item in sorted(order, key=lambda entry: entry[:2])]
        write_json(self.folder / "draw.json", dict(seed=s["seed"], rules=rules, plan=self.plan(), drawn=drawn, reserve=reserve, candidates=pool))
        return "drawn, in running order: %s\nreserve: %s" % (", ".join(drawn), json.dumps(reserve))

    def plan(self):
        """The settings that the draw was made with."""
        return {name: self.settings.get(name) for name in ("repository", "changes", "seed", "rules", "mention_patterns")}

    def model_roles(self):
        s = self.settings
        return [("reviewer", s["reviewer"]), ("writer", s["writer"])] + ([("prover", s["prover"])] if s.get("tests") else []) + \
               [("judge %d" % number, role) for number, role in enumerate(s["judges"], 1)]

    def freeze(self, reason=None):
        s = self.settings
        if self.state and not reason:
            raise TrialError("already frozen; to change something, give a reason, which the report will print")
        rules = self.trial_rules()
        if self.state and self.state["changes"]:
            moved = sorted(name for name in rules if rules[name] != self.state["rules"].get(name))
            if moved:
                raise TrialError("reviews have begun, so these can no longer change: %s. Start a new trial for that" % ", ".join(moved))
        drawn = read_json(self.folder / "draw.json")
        self.check_plan()
        if drawn["plan"] != self.plan():
            raise TrialError("settings.json no longer fits the draw: " + ", ".join(sorted(k for k, v in self.plan().items() if v != drawn["plan"].get(k))))
        test_roles = [("tests " + name, test.get("role", {})) for name, test in (s.get("tests") or {}).items()]
        for name, role in self.model_roles() + test_roles:
            if role.get("run_as") not in ((None, "subagent") if name == "reviewer" else (None,)):
                raise TrialError('%s cannot have run_as %s. Only the reviewer can have it, and only as "subagent"' % (name, json.dumps(role["run_as"])))
        if s["reviewer"].get("run_as") == "subagent" and s["reviewer"].get("record") != "claude":
            raise TrialError("a subagent's review can be checked only from a Claude Code transcript: set reviewer.record to claude")
        if s["reviewer"].get("run_as") == "subagent" and s["reviewer"].get("authors_trusted") is not True:
            raise TrialError("a subagent is not sealed, so hostile text in a change could make it act with your session's permissions. Set reviewer.authors_trusted to true "
                             "only if you trust everyone who wrote the candidates, their specifications and the rest of the repository at those commits. Otherwise use a sealed reviewer")
        for name, role in self.model_roles():
            if not role.get("vendor") or not role.get("model"):
                raise TrialError("%s needs a vendor and a model" % name)
            if role.get("record", "plain") not in records.READERS:
                raise TrialError("%s has an unknown record: %s. Known are %s" % (name, role["record"], ", ".join(records.READERS)))
        if len(s["judges"]) not in (0, 2):
            raise TrialError("name two judges, or none to send every claim to the owner")
        for name, role in self.model_roles():
            if name != "reviewer" and name != "prover" and role["vendor"] == s["reviewer"]["vendor"]:
                raise TrialError("%s comes from the reviewer's vendor" % name)
        if len({(role["vendor"], role["model"]) for role in s["judges"]}) != len(s["judges"]):
            raise TrialError("the two judges are the same model")
        if not records.is_amount(s["reviewer"].get("expected_usd")) or not s["reviewer"]["expected_usd"]:
            raise TrialError("reviewer.expected_usd is needed: it is reserved before each run, and charged when a run reports no cost")
        price, wanted = s["reviewer"].get("price"), records.PRICED.get(s["reviewer"].get("record", "plain"), ())
        if price is not None and not (isinstance(price, dict) and all(records.is_amount(price.get(name)) for name in wanted)):
            raise TrialError("reviewer.price needs an amount for each of: " + ", ".join(wanted))
        self.private.mkdir(exist_ok=True)  # or the self-test could not show that it is closed
        for name, role in self.model_roles() + test_roles:
            if role.get("run_as") == "subagent":  # only its shell is locked, by `box`
                role = dict(wrapper=role.get("wrapper"))
            try:
                seal.self_test(role, self.folder, self.forbidden())
            except seal.SealError as error:
                raise TrialError("%s: %s" % (name, error)) from None
        now = json.loads(json.dumps(s))
        entry = dict(at=datetime.now(timezone.utc).isoformat(timespec="seconds"), reason=reason, files=self.frozen_files())
        if self.state:
            entry["changed"] = self.what_changed(self.state["settings"], now, self.state["freezes"][-1]["files"], entry["files"])
            entry["changed"] += self.redo(self.repaired(self.state["settings"], now, self.state["freezes"][-1]["files"], entry["files"]))
            self.state["freezes"].append(entry)
            self.state.update(rules=rules, settings=now)
        else:
            self.state = dict(freezes=[entry], rules=rules, settings=now, order=drawn["drawn"], reserve=drawn["reserve"], changes={}, spent=0.0, stopped=None,
                              checkpoint=None, dropped=[], cases=0)
        self.save()
        text = "# Trial record\n\nPublish this before the first review.\n\n- Frozen: %s\n- Changes: %d, early stop after %d, spending cap $%s, seed %s\n" % (
            entry["at"], s["changes"], s["early_changes"], s["spending_cap_usd"], s["seed"])
        if reason:
            text += "- Frozen again, because: %s\n" % reason + "".join("  - %s\n" % line for line in entry.get("changed", []))
        text += "- Running order: %s\n- Reserve: %s\n" % (", ".join(drawn["drawn"]), json.dumps(drawn["reserve"]))
        text += "".join("- %s: %s %s\n" % (name, role["vendor"], role["model"]) for name, role in self.model_roles())
        text += "- Specialist's scope: %s\n\n" % s["specialist_scope"] + "".join("- `%s` %s\n" % (n, h) for n, h in sorted(entry["files"].items()))
        (self.folder / ("record-%d.md" % len(self.state["freezes"]))).write_text(text, encoding="utf-8")
        return text

    @staticmethod
    def what_changed(old, new, old_files, new_files):
        """Every setting and script that differs, with both values of a setting. Nested settings are told one by one, as in `judges.1.model`."""
        def flat(value, name=""):
            inner = value.items() if isinstance(value, dict) else enumerate(value, 1) if isinstance(value, list) and any(isinstance(x, dict) for x in value) else ()
            return {key: leaf for part, item in inner for key, leaf in flat(item, "%s.%s" % (name, part) if name else str(part)).items()} or {name: json.dumps(value)}

        def show(values, name):
            if name not in values:
                return "not set"
            if "set_environment" in name.split("."):
                return "a value that is not shown"  # it may be a key, and the record is published
            fence = "`" * (1 + max(map(len, re.findall("`+", values[name])), default=0))
            return fence + values[name] + fence if len(fence) == 1 else "%s %s %s" % (fence, values[name], fence)
        old, new = flat(old), flat(new)
        group = lambda name: any(other.startswith(name + ".") for other in (*old, *new))  # empty on one side; what is in it is told below
        lines = ["setting `%s`: from %s to %s" % (name, show(old, name), show(new, name)) for name in sorted({*old, *new}) if old.get(name) != new.get(name) and not group(name)]
        return lines + ["file `%s`" % name for name in sorted({*old_files, *new_files} - {"trial/settings.json"}) if old_files.get(name) != new_files.get(name)]

    @staticmethod
    def repaired(old, new, old_files, new_files):
        """The steps whose results the changed settings and scripts could alter: the earliest one and all after it."""
        def told(settings, name):
            value = settings.get(name)
            if name not in ("writer", "prover", "judges"):
                return value
            # A longer time limit does not change an answer that was given in time.
            return [{key: item for key, item in role.items() if key != "timeout_seconds"} for role in (value if isinstance(value, list) else [value or {}])]
        changed = [name for name in {*old, *new} if told(old, name) != told(new, name)]
        changed += [name for name in {*old_files, *new_files} if not name.startswith("trial/") and old_files.get(name) != new_files.get(name)]
        first = [STEPS.index(step) for step in (MADE_BY.get(name, STEPS[0]) for name in changed) if step]
        return STEPS[min(first):] if first else ()

    def redo(self, steps):
        """Set aside what these steps made before a repair, so that `write`, `prove` and `judge` make it again. The checkpoint's changes stay.

        Returns what the report has to say about it.
        """
        kept = self.state["order"][:self.settings["early_changes"]] if self.state["checkpoint"] else []
        names = [name for name in self.state["changes"] if name not in kept and any((self.private / step / (name + ".json")).exists() for step in steps)]
        path = self.folder / "owner.json"
        owner = read_json(path) if path.exists() else {}
        given = [key for key in {*owner.get("verdicts", {}), *owner.get("caught_later", [])} if key.rsplit("-", 1)[0] in names]
        if given:
            raise TrialError("these claims will be made again, so take their answers out of owner.json first: " + ", ".join(sorted(given)))
        for name in names:
            for step in steps:
                old = self.private / step / (name + ".json")
                if old.exists():
                    old.rename(old.with_name("%s.before-freeze-%d" % (name, len(self.state["freezes"]) + 1)))
        reviews = sum(bool(run.get("accepted")) for name in self.state["order"] if name in self.state["changes"] for run in self.change(name)["runs"].values())
        lines = ["kept from before: %d reviews" % reviews] if reviews else []
        if steps and kept:
            lines.append("kept from before, because the checkpoint fixed them: the %s of %s" % (", ".join(steps), ", ".join(kept)))
        return lines + (["made again: the %s of %s" % (", ".join(steps), ", ".join(names))] if names else [])

    # --- models

    def ask(self, role, folder, prompt):
        """Run one sealed model and read its record. Anything opened outside the folder raises, because the answer cannot be trusted."""
        values = dict(prompt=prompt, folder=str(folder), model=role["model"])
        found, unreadable = [], []
        named = [os.path.expanduser(path) for key in ("readable", "writable") for path in role.get(key, [])]
        opened = [*map(os.path.normpath, role.get("home", [])), *map(os.path.abspath, named)]
        opened = sorted({*opened, *map(os.path.realpath, named), *(os.path.realpath(Path.home() / item) for item in role.get("home", []))})

        def inspect(output, scratch):
            try:
                found.append(records.read_record(role.get("record", "plain"), output, folder, True, role.get("price"), scratch, opened))
            except UNREADABLE as error:
                unreadable.append(error)
        begun = time.monotonic()
        code, output, errors, refused = seal.run([fill(part, **values) for part in role["command"]], folder, role, forbidden=self.forbidden(), inspect=inspect)
        cost = lambda: records.cost_so_far(role.get("record", "plain"), output, folder, role.get("price"))
        if code:
            raise RunFailed("%s ended with exit code %d (hosts refused: %s): %s" % (
                role["model"], code, ", ".join(refused) or "none", (errors or output).strip()[-400:]), cost())
        if unreadable:
            raise RunFailed("the record of %s cannot be read: %r" % (role["model"], unreadable[0]), cost())
        record = {**found[0], "seconds": round(time.monotonic() - begun)}
        if not record["answer"].strip():
            raise RunFailed("%s gave no answer" % role["model"], record["usd"])
        return record, output

    def ask_json(self, role, folder, template, check, **values):
        """Ask for JSON, and once more with the problems listed when the answer breaks a rule."""
        problems = ""
        for attempt in (1, 2):
            record, output = self.ask(role, folder, fill(template, folder=str(folder), problems=problems, **values))
            (Path(str(folder) + "-record-%d.txt" % attempt)).write_text(output, encoding="utf-8")
            if record["outside"]:
                raise TrialError("%s opened something outside its folder: %s" % (role["model"], "; ".join(record["outside"][:3])))
            try:
                answer = last_json(record["answer"])
                wrong = check(answer)
            except ValueError as error:
                wrong = [str(error)]
            except (KeyError, TypeError, AttributeError) as error:
                wrong = ["the answer has the wrong shape: %r" % error]
            if not wrong:
                return answer
            problems = "\nYour last answer was refused. Put these right and answer again in full:\n" + "\n".join("- " + item for item in wrong[:30]) + \
                       "\n\nYour last answer:\n" + record["answer"][-60000:]
        raise TrialError("%s was refused twice in %s: %s" % (role["model"], folder, "; ".join(wrong[:8])))

    # --- reviews

    def limit(self):
        """How many changes may be reviewed now."""
        early = self.settings["early_changes"]
        return self.state["order"][:early] if early and self.state["checkpoint"] != "continue" else self.state["order"]

    def still_missing(self, name):
        """How many reviews of this change are neither finished nor waiting as an open copy."""
        return sum(not self.change_has(name, role) and [name, role] not in self.state.get("open", {}).values() for role in ROLES)

    def nearest_first(self):
        """The changes that may be reviewed now. The one that needs least comes first, so that the last money completes a change."""
        return sorted(self.limit(), key=self.still_missing)

    def source_of(self, name):
        folder = self.private / "changes" / name
        with self.lock:
            if name not in self.state["changes"]:
                draw = read_json(self.folder / "draw.json")
                item = next(c for c in draw["candidates"] if c["id"] == name)
                letters = list(ROLES)
                random.Random("%s-%s-letters" % (self.settings["seed"], name)).shuffle(letters)
                if folder.exists():  # left half-made by an interrupted run of this script
                    shutil.rmtree(folder)
                facts = copies.build_source(self.source, item, draw["rules"], folder)
                self.state["changes"][name] = dict(kind=item["kind"], facts=facts, letters=dict(zip(LETTERS, letters)), runs={})
                self.save()
        return folder

    def new_case(self, name, role):
        source, s = self.source_of(name), self.settings
        with self.lock:
            self.state["cases"] += 1
            case = self.folder / "cases" / ("c%s" % hashlib.sha256(("%s-%d" % (s["seed"], self.state["cases"])).encode()).hexdigest()[:6])
            self.state.setdefault("copies", {})[case.name] = [name, role]  # so that its cost is known as this role's, whatever becomes of it
            self.save()  # a run that is interrupted now leaves its folder, and the next one needs another name
        subagent = s["reviewer"].get("run_as") == "subagent"
        shell = "- Your shell is locked to this folder and has no network."
        if subagent:
            shell = ("- Read, Grep and Glob need full paths under `%s`.\n- Run every shell command in exactly this form, which locks it to this folder:\n\n"
                     "  %s/box <<'END'\n  <commands>\n  END\n\n- Write your complete report to `%s/work/report.md` through that shell. Then answer only: DONE") % ((case,) * 3)
        path = self.folder / s["review_prompt"] if "review_prompt" in s else HERE / "prompts" / "review.md"
        scope = s["specialist_scope"] if role == "S" else s["ordinary_scope"]
        copies.make_case(source, case, fill(path.read_text(encoding="utf-8"), shell=shell, scope=scope, format=s["report_format"], folder=case,
                                            **self.change(name)["facts"]))
        (case / "work").mkdir()
        if subagent:
            box = case / "box"
            box.write_text("#!/bin/sh\nexec %s %s box %s\n" % tuple(shlex.quote(str(x)) for x in (sys.executable, HERE / "trial.py", case)))
            box.chmod(0o755)
        return case

    def begin(self, case):
        """Note a sealed review before it starts, so that it is charged even when this program is killed before the review ends."""
        with self.lock:
            self.state.setdefault("started", []).append(case.name)
            self.save()

    def charge_stopped(self):
        """Charge the reviews that were running when an earlier command was killed. The lock on the folder means that none of them is ours."""
        for name in list(self.state.get("started", [])):
            self.pay_broken(None, name)
            self.save()

    def pay(self, record, case_name=None, counts=False):
        """Count a run against the cap, whatever became of it, and settle its copy. One `save` after this keeps all of it, or none.

        Without `counts` it leaked or broke off, and its cost is told as this role's discarded reviews."""
        usd = record["usd"] if record["usd"] is not None else self.settings["reviewer"]["expected_usd"]
        self.state["spent"] = round(self.state["spent"] + usd, 4)
        if case_name in self.state.get("started", []):
            self.state["started"].remove(case_name)
        self.state.get("open", {}).pop(case_name, None)
        if not counts and case_name in self.state.get("copies", {}):
            name, role = self.state["copies"][case_name]
            run = self.change(name)["runs"].setdefault(role, dict(leaks=0))
            run["discarded_usd"] = round(run.get("discarded_usd", 0) + usd, 4)
        if self.state["spent"] > self.settings["spending_cap_usd"]:
            self.state["stopped"] = "cap"

    def pay_broken(self, usd, case_name=None):
        """Charge a run that broke off. What its record tells may leave out the last step, so it counts for no less than the expected cost."""
        self.pay(dict(usd=max(usd or 0, self.settings["reviewer"]["expected_usd"])), case_name)

    def accept(self, name, role, case, record, protection):
        """Record one finished run. Returns True when it counts. A second leak drops the change and calls in a reserve."""
        with self.lock:
            self.pay(record, Path(case).name, counts=not record["outside"])
            run = self.change(name)["runs"].setdefault(role, dict(leaks=0))
            if record["outside"]:
                run["leaks"] += 1
                run.setdefault("outside", []).extend(record["outside"][:5])
                if run["leaks"] == 2 and name in self.state["order"]:
                    self.drop(name)
                self.save()
                return False
            report = self.private / "reports" / name / (role + ".md")
            report.parent.mkdir(parents=True, exist_ok=True)
            report.write_text(record["answer"], encoding="utf-8")
            run.update(accepted=True, case=Path(case).name, protection=protection,
                       **{key: record[key] for key in ("usd", "largest_context", "summarised", "models", "tokens", "calls", "processed", "seconds")})
            self.save()
            return True

    def drop(self, name):
        """Take the change out of every setup. The next reserve of its kind takes its place in the running order."""
        spare, order = self.state["reserve"].get(self.change(name)["kind"], []), self.state["order"]
        new = [spare.pop(0)] if spare else []
        place = order.index(name)
        order[place:place + 1] = new
        self.state["dropped"].append(dict(change=name, replaced_by=new[0] if new else None))

    def reserve_money(self, runs, held=0):
        """Set the expected cost of these runs aside. `held` runs are set aside already, and with 0 more this looks whether they still fit.

        Changes run side by side only while the money set aside for all of them fits. When it does not, they wait, and the one that needs
        least goes on alone, so that they cannot block each other. The trial ends at its cap when not even that one fits.
        `review` hands the changes out from the least needed runs to the most, so one that is still queued with fewer runs is about to start.
        """
        expected, cap, need = self.settings["reviewer"]["expected_usd"], self.settings["spending_cap_usd"] + 1e-9, held + runs
        fits = lambda count: self.state["spent"] + count * expected <= cap
        least = lambda: min([*self.waiting, *self.queued.values()])
        with self.lock:
            if not fits(self.reserved + runs):
                self.going -= 1
                self.waiting.append(need)
                self.settled_runs.notify_all()
                while not self.state["stopped"] and not fits(self.reserved + runs) and (self.going or need > least() or not fits(need)):
                    if not self.going and not fits(least()):
                        self.state["stopped"] = "cap"
                        self.save()
                        self.settled_runs.notify_all()
                    else:
                        self.settled_runs.wait()
                self.waiting.remove(need)
                self.going += 1
            if self.state["stopped"]:
                return False
            self.reserved += runs
            return True

    def release(self, runs):
        with self.lock:
            self.reserved -= runs
            self.settled_runs.notify_all()

    def review_change(self, name):
        """Run what is missing of one change. A change starts only when there is money for all of it, and every run looks again."""
        with self.lock:
            self.going += 1
            self.queued.pop(name, None)
        try:
            self._review_change(name)
        finally:
            with self.lock:
                self.going -= 1
                self.settled_runs.notify_all()

    def _review_change(self, name):
        missing = [role for role in random.Random("%s-%s-order" % (self.settings["seed"], name)).sample(ROLES, 3) if not self.change_has(name, role)]
        if not self.reserve_money(len(missing)):
            return
        held = len(missing)
        try:
            for role in missing:
                failures = 0
                while name in self.state["order"] and not self.change_has(name, role):
                    if not self.reserve_money(0, held):
                        return
                    case = self.new_case(name, role)
                    prompt = (case / "task.md").read_text(encoding="utf-8")
                    self.begin(case)
                    try:
                        record, output = self.ask(self.settings["reviewer"], case, prompt)
                    except seal.SealError:  # raised before the review starts
                        with self.lock:
                            self.state["started"].remove(case.name)
                            self.save()
                        raise
                    except BaseException as error:  # charged now, or a change that runs beside this one could spend the same money
                        with self.lock:
                            self.pay_broken(getattr(error, "usd", None), case.name)  # what was set aside stays so for the repeat
                            self.save()
                        failures += 1
                        if failures == 2 or not isinstance(error, TrialError):
                            raise
                        continue
                    (self.private / "records").mkdir(exist_ok=True)
                    (self.private / "records" / (case.name + ".txt")).write_text(output, encoding="utf-8")
                    with self.lock:
                        if self.accept(name, role, case, record, "seal"):
                            self.release(1)
                            held -= 1
        finally:
            self.release(held)

    def change_has(self, name, role):
        return name in self.state["changes"] and bool(self.change(name)["runs"].get(role, {}).get("accepted"))

    def review(self):
        self.need_frozen()
        if self.settings["reviewer"].get("run_as") == "subagent":
            raise TrialError("this reviewer runs as a subagent: use `next` and `import-review`")
        self.charge_stopped()
        seal.self_test(self.settings["reviewer"], self.folder, self.forbidden())
        while not self.state["stopped"]:
            waiting = [name for name in self.nearest_first() if name not in self.state["changes"] or not self.complete(name)]
            if not waiting:
                break
            self.queued = {name: self.still_missing(name) for name in waiting}
            with ThreadPoolExecutor(self.settings.get("parallel", 3)) as pool:
                list(pool.map(self.review_change, waiting))
        return self.progress()

    def next(self):
        """Make the copies for the reviews that are still to run as subagents. Every launch prompt is the same but for its folder."""
        self.need_frozen()
        self.need_subagents()
        self.need_neutral_folder()
        expected, running = self.settings["reviewer"]["expected_usd"], self.state.setdefault("open", {})
        note = None
        for name in self.nearest_first():
            missing = [role for role in ROLES if not self.change_has(name, role) and [name, role] not in running.values()]
            if missing and not self.state["stopped"]:
                if self.state["spent"] + expected * (len(running) + len(missing)) > self.settings["spending_cap_usd"] + 1e-9:
                    note = "The cap leaves no room for more until these are imported."
                    if not running:
                        self.state["stopped"] = "cap"
                    break
                for role in missing:
                    running[self.new_case(name, role).name] = [name, role]
                    self.save()
        self.save()
        # Sorted by their random names, so that the order does not show which three belong together.
        lines = ["%s: Open %s/task.md with the Read tool, then follow it exactly." % (case, self.folder / "cases" / case) for case in sorted(c for c in running if running[c][0] in self.state["order"])]
        lines += ["%s: do not launch it, its change was dropped. %s" % (case, UNUSED) for case in sorted(c for c in running if running[c][0] not in self.state["order"])]
        return "\n".join(lines + ([self.progress()] if self.state["stopped"] or not lines else [note] if note else []))

    def need_neutral_folder(self):
        """A subagent is given the rules, memory, file list and recent commits of the folder its session started in."""
        here, roots = Path.cwd().resolve(), None
        try:
            roots = git(here, "rev-list", "--max-parents=0", "HEAD").split()
        except TrialError:
            pass  # not a repository, as it should be
        near = any(records.inside(one, other) for place in (self.folder, self.source) for one, other in ((here, place), (place, here)))
        if near or roots and set(roots) & set(git(self.source, "rev-list", "--max-parents=0", "--all").split()):
            raise TrialError("run this session from an empty folder outside the repository and outside the trial's folder: "
                             "a subagent gets the rules, memory and recent commits of the folder it starts in")

    def need_subagents(self):
        """Without this, a trial frozen for a sealed reviewer could be run with subagents, and nobody would have said that its authors are trusted."""
        if self.settings["reviewer"].get("run_as") != "subagent":
            raise TrialError("this reviewer does not run as a subagent: use `review`")

    def import_review(self, case_name, transcript, ended=False, unused=False):
        self.need_frozen()
        self.need_subagents()
        if case_name not in self.state.get("open", {}):
            raise TrialError("%s is not a copy that waits for its review. If it was imported before, it is settled" % case_name)
        name, role = self.state["open"][case_name]
        if unused:
            if transcript or any((self.folder / "cases" / case_name / "work").iterdir()):
                raise TrialError("%s was launched, so import its transcript" % case_name)
            del self.state["open"][case_name]
            self.save()
            return "%s was never launched and costs nothing" % case_name
        if ended and not transcript:  # it broke off before there was one
            return self.no_report(case_name, None)
        if not transcript or not Path(transcript).is_file():
            raise TrialError("no transcript at %s" % transcript)
        case, text = self.folder / "cases" / case_name, Path(transcript).read_text(encoding="utf-8")
        if str(case / "task.md") not in text:
            raise TrialError("this transcript never names %s, so it belongs to another review. If this one broke off before that, leave the transcript out and add --ended" % (case / "task.md"))
        try:
            record = records.read_record(self.settings["reviewer"].get("record", "plain"), text, case, False, self.settings["reviewer"].get("price"))
        except UNREADABLE as error:
            if not ended:
                raise TrialError("this transcript cannot be read: %r. If the review broke off for good, add --ended, and `next` gives a new copy" % error) from None
            return self.no_report(case_name, records.cost_so_far("claude", text, case, self.settings["reviewer"].get("price"), False))
        if not ended and "DONE" not in record["answer"]:
            raise TrialError("%s has not answered DONE yet. If it broke off for good, add --ended, and `next` gives a new copy" % case_name)
        report = case / "work" / "report.md"
        if ended or not report.is_file() or not report.read_text(encoding="utf-8").strip():
            return self.no_report(case_name, record["usd"])
        record["answer"] = report.read_text(encoding="utf-8")
        if name in self.state["order"]:
            counted = self.accept(name, role, case, record, "check afterwards")
        else:
            counted = False  # its change was dropped while it ran
            self.pay(record, case_name, counts=not record["outside"])  # one that finished well is not this role's failure
            self.save()
        return "%s %s" % (case_name, "counts" if counted else "does not count: it opened something outside its copy, or its change was dropped")

    def no_report(self, case_name, usd):
        self.pay_broken(usd, case_name)
        self.state["no_report"] = self.state.get("no_report", 0) + 1
        self.save()
        return "%s ended without a report in work/report.md. Its cost is counted, and `next` gives a new copy" % case_name

    # --- settling

    def settle_each(self, step, done):
        self.need_frozen()
        names = [n for n in self.state["order"] if n in self.state["changes"] and self.complete(n) and not done(n).exists()]
        with ThreadPoolExecutor(self.settings.get("parallel", 3)) as pool:
            list(pool.map(step, names))
        return "%d done now" % len(names)

    def bundle(self, step, name, label=""):
        """A fresh folder with the code, the diff and the specification for one model. A failed attempt's folder is kept beside it."""
        self.lock.acquire()
        number = 1
        while (self.folder / step / ("%s%s-%d" % (name, label, number))).exists():
            number += 1
        folder = self.folder / step / ("%s%s-%d" % (name, label, number))
        try:
            clone_folder(self.private / "changes" / name / "case", folder)
        finally:
            self.lock.release()
        return folder

    def defects_file(self, name):
        return self.private / "defects" / (name + ".json")

    def write(self):
        known = self.folder / "not-findings.json"
        known = read_json(known) if known.exists() else []

        def one(name):
            folder, change = self.bundle("write", name), self.change(name)
            doubtful = []
            reports = {letter: (self.private / "reports" / name / (role + ".md")).read_text(encoding="utf-8") for letter, role in change["letters"].items()}
            for letter, text in reports.items():
                (folder / (letter + ".md")).write_text(text, encoding="utf-8")
                doubtful += [line for line in findings.look_alikes(text, self.settings["finding_pattern"], self.settings["severities"]) if line not in known]
            if doubtful:
                raise TrialError("in change %s, lines begin with a severity but do not match finding_pattern. If one is a finding, correct the pattern and freeze "
                                 "again. If not, add its exact text to the list in not-findings.json. Lines:\n%s" % (name, "\n".join(json.dumps(x) for x in doubtful)))
            check = lambda answer: findings.check_written(answer, reports, self.settings)
            answer = self.ask_json(self.settings["writer"], folder, (HERE / "prompts/write.md").read_text(encoding="utf-8"), check)
            public, hidden = findings.hide(answer, name, change["letters"], self.settings["seed"])
            write_json(self.defects_file(name), dict(defects=public, sources=hidden))
        return self.settle_each(one, self.defects_file)

    def defects(self, name):
        return read_json(self.defects_file(name))["defects"]

    def proofs_file(self, name):
        return self.private / "proofs" / (name + ".json")

    def prove(self):
        tests = self.settings.get("tests")
        if not tests:
            return "skipped: the settings name no tests"

        def one(name):
            folder, claims = self.bundle("prove", name), self.defects(name)
            write_json(folder / "claims.json", claims)
            wanted = {claim["id"] for claim in claims}

            def check(answer):
                wrong = []
                for edit in [edit for part in (*answer["proofs"], *answer["controls"]) for edit in part.get("edits", [])]:
                    if not all(isinstance(edit[key], str) for key in ("file", "old", "new")):
                        wrong.append("an edit needs the texts file, old and new")
                for extra in [extra for proof in answer["proofs"] for extra in proof.get("files", [])]:
                    if not all(isinstance(extra[key], str) for key in ("file", "content")):
                        wrong.append("a file needs the texts file and content")
                wrong += ["a control needs edits" for control in answer["controls"] if not control["edits"]]
                for proof in answer["proofs"]:
                    needs = dict(source=["evidence"], run=["marker"]).get(proof["type"], [])
                    if not isinstance(proof.get("why", ""), str) or not all(isinstance(proof.get(key), str) and proof[key].strip() for key in needs):
                        wrong.append("%s: why must be a text, and so must the evidence of a source proof and the marker of a run" % proof["defect"])
                    if proof["type"] == "source" and (proof.get("edits") or proof.get("files")):
                        wrong.append("%s: a source proof has no edits or files" % proof["defect"])
                    if proof["defect"] not in wanted or proof["type"] not in ("break", "run", "source"):
                        wrong.append("unknown claim or type: %s %s" % (proof["defect"], proof["type"]))
                    elif proof["type"] != "source" and proof["tests"] not in tests:
                        wrong.append("%s: unknown tests %s" % (proof["defect"], proof["tests"]))
                    elif proof["type"] == "break" and not proof["edits"] or proof["type"] == "run" and not (proof["files"] and proof["marker"]):
                        wrong.append("%s: a break needs edits, and a run needs files and a marker" % proof["defect"])
                    if proof["type"] == "run" and proof.get("edits") or proof["type"] == "break" and proof.get("files"):
                        wrong.append("%s: a run only adds files, and a break only edits them" % proof["defect"])
                    for edit in proof.get("edits", []):
                        text = folder / "repo" / edit["file"]
                        times = text.read_text(encoding="utf-8").count(edit["old"]) if text.is_file() else 0
                        if times != 1:
                            wrong.append("%s: the old text occurs %d times in %s, not once" % (proof["defect"], times, edit["file"]))
                wrong += ["no proof for %s" % item for item in sorted(wanted - {proof["defect"] for proof in answer["proofs"]})]
                used = {proof["tests"] for proof in answer["proofs"] if proof["type"] == "break"}
                return wrong + ["no control for the tests %s" % item for item in sorted(used - {control["tests"] for control in answer["controls"]})]
            listed = "; ".join('"%s" (%s)' % (key, value.get("covers", " ".join(value["command"]))) for key, value in tests.items())
            template = (HERE / "prompts/prove.md").read_text(encoding="utf-8")
            if not claims:
                write_json(self.proofs_file(name), [])
                return
            proposal = self.ask_json(self.settings["prover"], folder, template, check, tests=listed)
            runs = Path(str(folder) + "-runs")
            results = prove.prove_change(folder / "repo", proposal, tests, runs, self.forbidden())
            bad = [r for r in results if r["outcome"] in ("failed to run", "proves nothing")]
            if bad:  # one repeat, with what went wrong
                again = "\nThese proofs or controls did not work. Propose all claims again, with these put right:\n" + "\n".join(
                    "- %s: %s" % (r["defect"], r["detail"]) for r in bad)
                proposal = self.ask_json(self.settings["prover"], folder, template + again, check, tests=listed)
                results = prove.prove_change(folder / "repo", proposal, tests, Path(str(folder) + "-runs-2"), self.forbidden())
            write_json(self.proofs_file(name), results)
        done = self.settle_each(one, self.proofs_file)
        return "%s\n%s" % (done, self.proof_counts([n for n in self.finished() if self.proofs_file(n).exists()]))

    def proof_counts(self, names):
        """What the proofs came to. Many that did not run point to a wrong test command in the settings."""
        proofs = [proof for name in names if self.proofs_file(name).exists() for proof in read_json(self.proofs_file(name))]
        count = Counter(proof["outcome"] for proof in proofs)
        why = sorted({"%s (%s)" % (proof["defect"], proof["detail"]) for proof in proofs if proof["outcome"] in ("not run", "failed to run", "proves nothing")})
        return "Proofs: %s." % (", ".join("%s %d" % item for item in sorted(count.items())) or "none") + (" Without a result: %s." % "; ".join(why) if why else "")

    def judged_file(self, name):
        return self.private / "judgements" / (name + ".json")

    def judge(self):
        s = self.settings

        def one(name):
            claims = self.defects(name)
            proofs = read_json(self.proofs_file(name)) if s.get("tests") else []
            text = "# Claims\n\n" + "\n".join("## %s\n\nPlace: %s\n\nClaim: %s\n\n%s" % (c["id"], c["place"], c["claim"], prove.evidence(
                [r for r in proofs if r["defect"] == c["id"]])) for c in claims)

            def check(answer):
                if [item["id"] for item in answer] != [claim["id"] for claim in claims]:
                    return ["give exactly one object per claim, in the order of claims.md"]
                return ["%s: rule and evidence must be texts, valid must be yes or no, origin change or older, severity one of %s, or none only when not valid" % (a["id"], ", ".join(s["severities"]))
                        for a in answer if not (isinstance(a["evidence"], str) and isinstance(a["rule"], str)) or a["valid"] not in ("yes", "no") or a["origin"] not in ("change", "older")
                        or (a["severity"] not in s["severities"] if a["valid"] == "yes" else a["severity"] != "none")]

            def by(number):
                role, folder = s["judges"][number], self.bundle("judge", name, "-judge%d" % (number + 1))
                (folder / "claims.md").write_text(text, encoding="utf-8")
                return self.ask_json(role, folder, (HERE / "prompts/judge.md").read_text(encoding="utf-8"), check, serious=s["serious_means"],
                                     levels=", ".join('"%s"' % level for level in s["severities"]))
            with ThreadPoolExecutor(2) as pool:
                answers = list(pool.map(by, range(len(s["judges"])))) if claims else [[] for _ in s["judges"]]
            write_json(self.judged_file(name), {claim["id"]: [answer[place] for answer in answers] for place, claim in enumerate(claims)})
        if s.get("tests"):
            missing = [n for n in self.state["order"] if self.defects_file(n).exists() and not self.proofs_file(n).exists()]
            if missing:
                raise TrialError("run `prove` first for: " + ", ".join(missing))
        return self.settle_each(one, self.judged_file)

    def settled(self, names):
        """The defects of these changes with their final verdicts, joined with who raised them."""
        path = self.folder / "owner.json"
        owner = read_json(path) if path.exists() else {}
        answers = owner.get("verdicts", {})
        allowed = ("serious", "not serious", "older", "rejected")
        wrong = ["%s: %s" % item for item in answers.items() if item[1] not in allowed]
        if wrong:
            raise TrialError("owner.json: use %s, not %s" % (", ".join(allowed), "; ".join(wrong)))
        out, locked = [], self.state.get("checkpoint_verdicts", {})
        for name in names:
            if not self.judged_file(name).exists():
                raise TrialError("change %s is not judged yet" % name)
            judged, stored = read_json(self.judged_file(name)), read_json(self.defects_file(name))
            for defect in stored["defects"]:
                item = {**defect, "judgements": judged[defect["id"]], "raised_by": stored["sources"][defect["id"]]["raised_by"]}
                item["disagreed"] = score.verdict(item, self.settings["serious"], {}) == "open"
                if defect["id"] in answers and not item["disagreed"]:
                    raise TrialError("owner.json answers %s, which the judges settled" % defect["id"])
                item["verdict"] = score.verdict(item, self.settings["serious"], answers)
                if locked.get(item["id"], item["verdict"]) != item["verdict"]:
                    raise TrialError("the verdict on %s was %s at the checkpoint and can no longer change" % (item["id"], locked[item["id"]]))
                out.append(item)
        return out, owner

    def finished(self):
        return [name for name in self.state["order"] if name in self.state["changes"] and self.complete(name)]

    def owner_list(self):
        self.need_frozen()
        items, _ = self.settled([n for n in self.finished() if self.judged_file(n).exists()])
        text = "# For the owner\n\nAnswer in `owner.json`: {\"verdicts\": {\"<id>\": \"serious\" | \"not serious\" | \"older\" | \"rejected\"}}\n\n"
        text += "\"older\" means serious, but there before the change.\n\n## Open\n\n"
        for item in (d for d in items if d["verdict"] == "open"):
            text += "### %s\n\n%s\n\nPlace: `%s`\n\n" % (item["id"], item["claim"], item["place"])
            text += "".join("- One judge: valid %s, origin %s, severity %s. %s\n" % (a["valid"], a["origin"], a["severity"], a["evidence"]) for a in item["judgements"]) + "\n"
        still_open = {d["id"] for d in items if d["verdict"] == "open"}  # their quotes would show the owner how severe the reviewers found them
        merged = [(name, key, entry["quotes"]) for name in self.finished() if self.defects_file(name).exists()
                  for key, entry in read_json(self.defects_file(name))["sources"].items() if len(entry["quotes"]) > 1 and key not in still_open]
        sample = random.Random("%s-sample" % self.settings["seed"]).sample(merged, min(5, len(merged)))
        text += "## Sample of merges: is each group really one defect?\n\n" + "\n".join(
            "### %s\n\n%s\n" % (key, "\n".join("- " + quote.strip().replace("\n", " ") for quote in quotes)) for _, key, quotes in sample)
        (self.folder / "owner-list.md").write_text(text, encoding="utf-8")
        return "%d open, %d merges sampled: see owner-list.md" % (sum(d["verdict"] == "open" for d in items), len(sample))

    def closed(self, names):
        items, owner = self.settled(names)
        still = [d["id"] for d in items if d["verdict"] == "open"]
        if still:
            raise TrialError("the judges disagree on %s: answer them in owner.json (see `owner-list`)" % ", ".join(still))
        return items, owner

    def checkpoint(self):
        """Look once, at the first third, and say only whether to go on. There is no early stop for success."""
        self.need_frozen()
        early = self.settings["early_changes"]
        if not early or self.state["checkpoint"]:
            raise TrialError("no early stop is planned" if not early else "the checkpoint was already passed: " + self.state["checkpoint"])
        first = self.state["order"][:early]
        if not first or self.finished() != first:
            raise TrialError("the checkpoint needs exactly the first %d changes, complete" % early)
        items, _ = self.closed(first)
        serious = [d for d in items if d["verdict"] == "serious"]
        leads = [score.lead(name, serious) for name in first]
        if self.state["stopped"]:
            pass  # at the cap already, and the report has to say that
        elif sum(leads) <= 0:
            self.state["stopped"] = "early"
        elif self.settings.get("planned_lead") and not self.settings.get("planned_from_earlier_runs"):
            if score.power(len(self.state["order"]), len(first), self.settings["planned_lead"], score.spread_of(leads)) < 0.5:
                self.state["stopped"] = "weak"
        self.state["checkpoint_verdicts"] = {d["id"]: d["verdict"] for d in items}
        self.state["checkpoint"] = "stop" if self.state["stopped"] else "continue"
        self.save()
        return self.state["checkpoint"]

    def score(self):
        self.need_frozen()
        self.charge_stopped()
        names, stopped = self.finished(), self.state["stopped"]
        if self.state.get("open"):
            raise TrialError("the cost of these copies is still open: %s. %s" % (", ".join(sorted(self.state["open"])), UNUSED))
        if not stopped and names != self.state["order"]:
            raise TrialError("%d of %d changes are complete; the score comes only at the end" % (len(names), len(self.state["order"])))
        if not stopped and self.settings["early_changes"] and names and self.state["checkpoint"] != "continue":
            raise TrialError("run `checkpoint` first")
        if not stopped and len(names) < self.settings["changes"]:
            stopped = "no reserve"
        items, owner = self.closed(names)
        runs = [dict(change=name, role=role, **{key: self.change(name)["runs"][role].get(key) for key in (
                    "usd", "largest_context", "summarised", "protection", "processed", "seconds")})
                for name in names for role in ROLES]
        discarded = {role: sum(change["runs"].get(role, {}).get("discarded_usd", 0) for change in self.state["changes"].values()) for role in ROLES}
        after = sum(run["protection"] != "seal" for run in runs)
        note = "%d reviews ran sealed by the operating system. %d ran as subagents: they were told to lock their shell commands, and these commands and their file reads were only checked afterwards. " \
               "What a subagent is given at its start, such as personal rules or memory, is not in its transcript and was not checked." % (
            len(runs) - after, after)
        if self.settings["reviewer"].get("record", "plain") == "plain":
            note += " This reviewer leaves no record that can be checked."
        leaks = sum(run.get("leaks", 0) for change in self.state["changes"].values() for run in change["runs"].values())
        note += " Reviews thrown away for a leak: %d. Changes dropped: %s." % (leaks, ", ".join(d["change"] for d in self.state["dropped"]) or "none")
        note += " Reviews that ended without a report and ran again: %d." % self.state.get("no_report", 0)
        note += " Counted against the cap: $%.2f, with the expected cost for each run that reported none, and at least the expected cost for each that broke off." % self.state["spent"]
        note += "\n\n" + (self.proof_counts(names) + " " if self.settings.get("tests") else "")
        note += "The owner settled %d disagreements." % sum(d["disagreed"] for d in items)
        for entry in self.state["freezes"][1:]:
            note += "\n\n**Frozen again on %s, because:** %s\n\n%s" % (entry["at"], entry["reason"], "\n".join("- " + line for line in entry["changed"]))
        changes = [dict(id=name, kind=self.change(name)["kind"]) for name in names]
        main, text = score.report(changes, items, runs, self.settings["changes"], stopped, bool(self.settings.get("practice")), note, owner.get("caught_later"), discarded)
        write_json(self.folder / "result.json", main)
        (self.folder / "report.md").write_text(text, encoding="utf-8")
        return text.split("\n## Lead by change")[0]

    def progress(self):
        done = len(self.finished())
        return "%d of %d changes reviewed, $%.2f of $%s spent%s" % (done, len(self.state["order"]), self.state["spent"], self.settings["spending_cap_usd"],
                                                                 ", stopped: " + self.state["stopped"] if self.state["stopped"] else "")


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("draw", "review", "next", "write", "prove", "judge", "owner-list", "checkpoint", "score"):
        commands.add_parser(name).add_argument("folder")
    freeze = commands.add_parser("freeze")
    freeze.add_argument("folder")
    freeze.add_argument("--reason")
    take = commands.add_parser("import-review")
    for name in ("folder", "case"):
        take.add_argument(name)
    take.add_argument("transcript", nargs="?")
    take.add_argument("--unused", action="store_true")
    take.add_argument("--ended", action="store_true")
    commands.add_parser("box").add_argument("folder")
    power = commands.add_parser("power")
    for name, kind in (("changes", int), ("early", int), ("lead", float), ("spread", float)):
        power.add_argument(name, type=kind)
    given = parser.parse_args(arguments)
    for name in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        if signal.getsignal(name) != signal.SIG_IGN:  # a background job of a shell ignores Ctrl-C on purpose
            signal.signal(name, seal.end_at_once)
    try:
        if given.command == "power":
            print("%.0f%% chance to recommend the pair (simulated)" % (100 * score.power(given.changes, given.early, given.lead, given.spread)))
        elif given.command == "box":
            folder = Path(given.folder).resolve()
            trial = Trial(folder.parent.parent)
            role = dict(writable=[str(folder / "work")], wrapper=trial.settings["reviewer"].get("wrapper"))
            code, output, errors, _ = seal.run(["/bin/bash", "-c", "cd repo && . /dev/stdin"], folder, role, input_text=sys.stdin.read(), forbidden=trial.forbidden())
            sys.stdout.write(output)
            sys.stderr.write(errors)
            return code
        else:
            with open(Path(given.folder) / ".lock", "w") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)  # a second command waits, because both would write the same state
                return command(given)
    except (TrialError, seal.SealError) as error:
        print("trial: " + str(error), file=sys.stderr)
        return 1
    return 0


def command(given):
    trial = Trial(given.folder)
    if given.command == "freeze":
        print(trial.freeze(given.reason))
    elif given.command == "import-review":
        print(trial.import_review(given.case, given.transcript, given.ended, given.unused))
    else:
        print(getattr(trial, given.command.replace("-", "_"))())
    return 0


if __name__ == "__main__":
    sys.exit(main())
