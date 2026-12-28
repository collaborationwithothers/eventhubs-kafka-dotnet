"""A scripted stand-in for a model. It answers from a file in its own folder's repo or by simple rules, and never thinks."""
import json
import re
import sys
from pathlib import Path

role, folder, prompt = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
block = lambda value: print("Some words first.\n\n```json\n%s\n```" % json.dumps(value))

if role == "reviewer":
    # The planted defects are listed in the repository, with the runs that shall raise each one.
    plan = json.loads((folder / "repo" / "plan.json").read_text())
    special = "SPECIALIST" in prompt
    print("Report\n")
    for item in plan["defects"]:
        if item["by"] == "all" or (item["by"] == "special") == special:
            print("P1 app.py:1 %s. It goes wrong when called.\n" % item["text"])
elif role == "leaky":
    print(json.dumps(dict(event="init", init=dict(model="leaky"))))
    print(json.dumps(dict(event="step_update", step_update=dict(step_index=1, step_type="tool", tool_name="read_file",
                                                              tool_info=dict(parameters=dict(Path="/etc/hosts"))))))
    print(json.dumps(dict(event="result", result=dict(status="SUCCESS", response="P1 app.py:1 something copied from elsewhere"))))
elif role in ("writer", "forgetful"):
    findings, keys = [], {}
    for letter in "ABC":
        for line in (folder / (letter + ".md")).read_text().splitlines():
            if line.startswith("P1"):
                findings.append(dict(report=letter, quote=line, defects=[keys.setdefault(line, str(len(keys) + 1))]))
    if role == "forgetful":
        findings = findings[1:]
    used = {key for finding in findings for key in finding["defects"]}
    block(dict(findings=findings, defects=[dict(key=key, place="app.py:1", claim=line[3:], kind="missing test" if "test" in line else "wrong code")
                                           for line, key in keys.items() if key in used]))
elif role in ("prover", "clumsy", "listed", "silent", "careless", "stubborn"):
    claims, plan = json.loads((folder / "claims.json").read_text()), json.loads((folder / "repo" / "plan.json").read_text())
    proofs = []
    for claim in claims:
        item = next(d for d in plan["defects"] if d["text"] in claim["claim"])
        proofs.append(dict(defect=claim["id"], tests="unit", type="break", edits=[item["edit"] if role in ("prover", "careless", "stubborn") or "did not work" in prompt else {**item["edit"], "new": "min(x, 10"}]) if "edit" in item else
                      dict(defect=claim["id"], type="source", evidence="app.py:1"))
    if role == "listed":  # a marker that is not a text
        proofs = [dict(defect=claim["id"], tests="unit", type="run", files=[dict(file="t.py", content="x")], marker=["m"]) for claim in claims]
    if role == "silent":
        proofs = [dict(defect=claim["id"], type="source", evidence=None) for claim in claims]
    control = dict(file="app.py", old="return a + b", new="return a - b")
    if role == "stubborn" or role == "careless" and "did not work" not in prompt:  # no test covers this
        control = dict(file="app.py", old="min(x, 10)", new="min(x, 98)")
    block(dict(proofs=proofs, controls=[dict(tests="unit", edits=[control])]))
elif role in ("judge", "strict", "broken", "mute"):
    answers = []
    for name, body in re.findall(r"^## (\S+)\n(.*?)(?=^## |\Z)", (folder / "claims.md").read_text(), re.S | re.M):
        level = "minor" if "trivial" in body or role == "strict" and "arguable" in body else "major"
        answers.append(dict(id=name, valid="yes", origin="older" if "older" in body else "change", severity=level, rule="r", evidence="app.py:1"))
    if role == "mute":
        answers = [{key: value for key, value in answer.items() if key != "evidence"} for answer in answers]
    block(answers[1:] if role == "broken" else answers)
