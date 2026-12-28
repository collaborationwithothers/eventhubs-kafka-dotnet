"""Build the copy of one past change that a reviewer sees: the code, the diff and the specification, and no history."""
import re
import shutil
from pathlib import Path

from common import TrialError, clone_folder, git, write_json


def lines(output):
    return [item for item in output.split("\0") if item]


def merge_base(source, base, reviewed):
    return git(source, "merge-base", base, reviewed).strip()


def changed_files(source, base, reviewed):
    return lines(git(source, "diff", "--no-renames", "--name-only", "-z", base, reviewed))


def rule_files(source, rules):
    if not rules:
        return []
    return lines(git(source, "ls-tree", "-r", "-z", "--name-only", rules["commit"], "--", *rules["paths"]))


def check_rules_name_no_change(source, rules, ids, patterns):
    """A rule that mentions a drawn change could give its answer away."""
    for name in rule_files(source, rules):
        text = git(source, "show", "%s:%s" % (rules["commit"], name))
        for change in ids:
            for pattern in patterns:
                if re.search(pattern.replace("{id}", re.escape(str(change))), text):
                    raise TrialError("the rule file %s names the drawn change %s" % (name, change))


def _tree(source, revision, target, rules, touched):
    """Write one revision's files, with today's rules in place of that revision's, except rule files that the change itself edits."""
    target.mkdir(parents=True)
    index = {"GIT_INDEX_FILE": str(target.parent / (target.name + ".index"))}
    git(source, "read-tree", revision, env=index)
    if rules:
        old = [n for n in lines(git(source, "ls-files", "-z", "--", *rules["paths"], env=index)) if n not in touched]
        for start in range(0, len(old), 200):
            git(source, "--literal-pathspecs", "update-index", "--force-remove", "--", *old[start:start + 200], env=index)
        for name in rule_files(source, rules):
            if name not in touched:
                mode, _, blob = git(source, "ls-tree", rules["commit"], "--", name).split("\t")[0].split(" ")
                git(source, "update-index", "--add", "--cacheinfo", "%s,%s,%s" % (mode, blob, name), env=index)
    git(source, "checkout-index", "-a", "-f", "--prefix=%s/" % target, env=index)


def build_source(source, change, rules, folder):
    """Make the one copy that every run of this change is cloned from. The source repository is only read."""
    folder = Path(folder)
    if folder.exists():
        raise TrialError("already exists: %s" % folder)
    reviewed = git(source, "rev-parse", "--verify", change["reviewed"] + "^{commit}").strip()
    base = merge_base(source, change["base"], reviewed)
    touched = changed_files(source, base, reviewed)
    if not touched:
        raise TrialError("change %s has no difference from its base" % change["id"])
    _tree(source, base, folder / "before", rules, set(touched))
    _tree(source, reviewed, folder / "after", rules, set(touched))
    repo = folder / "case" / "repo"
    repo.mkdir(parents=True)
    git(repo, "init", "-q", "-b", "change")
    commits = []
    for side, message in (("before", "before the change"), ("after", "the change")):
        git(repo, "--work-tree=%s" % (folder / side), "add", "-A", "-f", ".")
        git(repo, "commit", "-q", "--allow-empty", "-m", message)
        commits.append(git(repo, "rev-parse", "HEAD").strip())
    git(repo, "checkout-index", "-a", "-f")
    git(repo, "update-ref", "refs/remotes/origin/main", commits[0])
    options = ("diff", "--no-renames", "--no-color", "--no-ext-diff", "--binary", "--full-index")
    mine = git(repo, *options, *commits, text=False)
    if mine != git(source, *options, base, reviewed, text=False):
        raise TrialError("the copied diff of change %s differs from the original" % change["id"])
    (folder / "case" / "full.diff").write_bytes(git(repo, "diff", "--no-color", *commits, text=False))
    (folder / "case" / "spec.md").write_text("\n\n---\n\n".join(change["specification"]), encoding="utf-8")
    for side in ("before", "after"):
        shutil.rmtree(folder / side)
        (folder / (side + ".index")).unlink()
    facts = dict(files=len(touched), base=commits[0], head=commits[1])
    write_json(folder / "facts.json", facts)
    return facts


def make_case(change_folder, case, task):
    """One run's own copy, under a name that says nothing."""
    clone_folder(Path(change_folder) / "case", case)
    (Path(case) / "task.md").write_text(task, encoding="utf-8")
