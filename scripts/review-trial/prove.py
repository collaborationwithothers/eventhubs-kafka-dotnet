"""Try each proposed proof on a throwaway copy and say what the repository's own tests did."""
import re
from pathlib import Path

import seal
from common import clone_folder


def apply_edits(folder, edits):
    """Return a problem, or None when every edit was made. An edit must match its file exactly once."""
    for edit in edits:
        path = (Path(folder) / edit["file"]).resolve()
        if not path.is_relative_to(Path(folder).resolve()) or not path.is_file():
            return "no such file: %s" % edit["file"]
        text = path.read_bytes().decode("utf-8")
        if text.count(edit["old"]) != 1:
            return "the old text occurs %d times, not once, in %s" % (text.count(edit["old"]), edit["file"])
        path.write_bytes(text.replace(edit["old"], edit["new"]).encode("utf-8"))
    return None


def add_files(folder, files):
    for item in files:
        path = (Path(folder) / item["file"]).resolve()
        if not path.is_relative_to(Path(folder).resolve()) or path.exists():
            return "not a new file inside the copy: %s" % item["file"]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(item["content"], encoding="utf-8")
    return None


def run_tests(folder, test, log, forbidden=()):
    """Build and run one named test command. Return its failures and test count, or why it did not run."""
    role, text = {**test.get("role", {}), "may_write": True}, ""
    for step in test.get("setup", []):
        code, output, errors, _ = seal.run(step, folder, role, forbidden=forbidden)
        text += output + errors
        if code:
            Path(log).write_text(text, encoding="utf-8")
            return dict(problem="the build or set-up step failed: " + (output + errors).strip()[-300:])
    code, output, errors, _ = seal.run(test["command"], folder, role, forbidden=forbidden)
    text += output + errors
    Path(log).write_text(text, encoding="utf-8")
    out = output + "\n" + errors
    counts = [int(found) for found in re.findall(test["count_pattern"], out, re.M)]
    failures = {re.sub(test.get("ignore_in_name", r"$^"), "", found) for found in re.findall(test["failure_pattern"], out, re.M)}
    if code == 124:
        return dict(problem="the tests ran out of time")
    if not counts or not sum(counts):
        return dict(problem="no test ran")
    if code and not failures:
        return dict(problem="the test command failed without naming a failed test")
    return dict(count=sum(counts), failures=failures, output=out, code=code)


def excerpt(output, around):
    """The part of a test run that shows why a test failed."""
    at = max(0, output.find(around))
    return output[max(0, at - 700):at + 500].strip()


def prove_change(source, proposal, tests, folder, forbidden=()):
    """Run one change's proposal. Return a result for each proof, in the proposal's order.

    A `break` is a small harmful edit: if no test fails, the behaviour is untested. A `run` adds a test that fails when the claimed fault is real.
    """
    folder = Path(folder)
    folder.mkdir(parents=True)
    used = sorted({proof["tests"] for proof in proposal["proofs"] if proof["type"] != "source"})
    base, controls = {}, {}
    for name in used:
        clone_folder(source, folder / ("base-" + name))
        base[name] = run_tests(folder / ("base-" + name), tests[name], folder / ("base-%s.log" % name), forbidden)
    for number, control in enumerate(proposal.get("controls", [])):
        name = control["tests"]
        if name in base and "problem" not in base[name]:
            copy = folder / ("control-%d" % number)
            clone_folder(source, copy)
            problem = apply_edits(copy, control["edits"])
            result = dict(problem=problem) if problem else run_tests(copy, tests[name], folder / ("control-%d.log" % number), forbidden)
            if "problem" in result:
                fault = "the control break gave no answer: " + result["problem"]
            elif result["count"] < base[name]["count"]:
                fault = "only %d of %d tests were counted with the control break in place. Either it stopped tests from loading, and a smaller one is needed, " \
                        "or the test command stops after a failed test, and its setting must be corrected" % (result["count"], base[name]["count"])
            elif not result["failures"] - base[name]["failures"]:
                fault = "these tests also missed a control break in behaviour they should cover"
            else:
                fault = None
            controls[name] = controls.get(name, fault) and fault  # one control that was noticed is enough
    results = []
    for number, proof in enumerate(proposal["proofs"]):
        done = dict(defect=proof["defect"], type=proof["type"], why=proof.get("why", ""), edits=proof.get("edits", []), files=proof.get("files", []))
        if proof["type"] != "source":
            done["tests"] = "%s, %s" % (proof["tests"], tests[proof["tests"]].get("covers", "the tests of that name"))
        results.append(done)
        if proof["type"] == "source":
            done.update(outcome="source", detail=proof.get("evidence", ""))
            continue
        name = proof["tests"]
        if "problem" in base[name]:
            done.update(outcome="not run", detail="on the untouched copy: " + base[name]["problem"])
            continue
        if proof["type"] == "run":
            # An error shows source lines, so a marker that stands in the file could be printed although the test never ran.
            if any(proof["marker"] in text for item in proof["files"] for text in (item["file"], item["content"])):
                done.update(outcome="failed to run", detail="the marker stands in the added file. Let the test put it together when it runs")
                continue
            if proof["marker"] in base[name]["output"]:
                done.update(outcome="failed to run", detail="the marker is printed without the added test too")
                continue
        copy = folder / ("proof-%d" % number)
        clone_folder(source, copy)
        problem = apply_edits(copy, proof.get("edits", [])) or add_files(copy, proof.get("files", []))
        result = dict(problem=problem) if problem else run_tests(copy, tests[name], folder / ("proof-%d.log" % number), forbidden)
        if "problem" in result:
            done.update(outcome="failed to run", detail=result["problem"])
            continue
        new = sorted(result["failures"] - base[name]["failures"])
        if proof["type"] == "run":
            if not new and result["count"] <= base[name]["count"]:
                done.update(outcome="failed to run", detail="the added test was not run at all")
            elif new and proof["marker"] not in result["output"]:
                done.update(outcome="failed to run", detail="the added test failed without the marker: " + excerpt(result["output"], new[0]))
            else:
                done.update(outcome="shown" if new else "not shown", detail="; ".join(new)[:400] if new else "the added test did not fail")
                if new:
                    done["output"] = excerpt(result["output"], proof["marker"])
        elif result["count"] < base[name]["count"] or not new and result["code"] and not base[name]["code"]:
            done.update(outcome="failed to run", detail="only %d of %d tests ran, or the run broke off" % (result["count"], base[name]["count"]))
        elif new:
            done.update(outcome="noticed", detail="failed: " + "; ".join(new)[:400])
        elif controls.get(name, "no control break was given for these tests"):
            done.update(outcome="proves nothing", detail=controls.get(name, "no control break was given for these tests"))
        else:
            done.update(outcome="unnoticed", detail="%d tests ran and none failed because of it" % result["count"])
    return results


SENTENCES = {
    "unnoticed": "The code was broken as shown and the tests were run. {}.",
    "noticed": "The code was broken as shown and the tests DID notice: {}.",
    "shown": "A test was added as shown and it failed as the claim predicts: {}.",
    "not shown": "A test was added as shown to demonstrate the fault, and it did not: {}.",
    "source": "Not run. From reading: {}",
}


def evidence(results):
    """What the judges are told about one claim's proofs."""
    if not results:
        return "Evidence: none was offered. Decide from the source.\n"
    text = ""
    for item in results:
        sentence = SENTENCES.get(item["outcome"], "The proof did not work ({}). Decide from the source.")
        text += "Evidence: " + sentence.format(item["detail"]) + "\n"
        if item.get("tests"):
            text += "Tests used: %s\n" % item["tests"]
        if item.get("output"):
            text += "\nFrom the test run:\n```\n%s\n```\n" % item["output"]
        if item["why"]:
            text += "Reason given for this proof: %s\n" % item["why"]
        for edit in item["edits"]:
            text += "\n%s\n```diff\n%s\n%s\n```\n" % (edit["file"], "\n".join("- " + x for x in edit["old"].split("\n")),
                                                      "\n".join("+ " + x for x in edit["new"].split("\n")))
        for extra in item["files"]:
            text += "\nAdded file %s\n```\n%s\n```\n" % (extra["file"], extra["content"])
    return text
