#!/usr/bin/env python3
"""Compare two versions of scripts/codex-mention-guard.py on seeded random commands.

Usage: python3 -I count-differential.py OLD NEW [--cases N] [--seed N]

Prints how many cases OLD blocks and NEW allows (must be 0), and how many OLD
allows and NEW blocks. Exit 0 when the first number is 0, else 1. The issue or
pull request lookup is replaced by a constant "pr", so nothing reaches GitHub.
Plan: items/658/plan-mention-count.md, invariant I1.
"""
import argparse
import importlib.util
import os
import random
import tempfile

MENTION = "@" + "codex"
ESCAPED = "\\u0040codex"
INPUT_FILE = "gh api repos/o/r/issues/5/comments --input in.json"


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.run_lookup = lambda *args: "pr"
    return module


def decide(module, command, cwd):
    try:
        module.decide({"tool_name": "Bash", "tool_input": {"command": command}, "cwd": cwd})
    except module.Block as stop:
        return stop.code
    return "allow"


def body(rnd):
    return rnd.choice([
        MENTION, "'@co''dex'", '"@co"dex', "@co\\dex", "hi", MENTION + "\\ review", "'%s review'" % MENTION,
        '"@co"\'dex review\'', "$(echo %s)" % MENTION, "`echo @co\\\\dex`",
    ])


def simple(rnd, depth=0):
    kind = rnd.randrange(8)
    if kind < 3:
        return "gh %s comment 7 --body %s" % (rnd.choice(["pr", "issue"]), body(rnd))
    if kind == 3:
        return "echo " + body(rnd)
    if kind == 4:
        return INPUT_FILE
    if kind == 5:
        return "gh pr comment 7 --body-file - <<'EOF'\n%s\nEOF\n" % body(rnd)
    if depth >= 3:
        return "true"
    inner = simple(rnd, depth + 1)
    if kind == 7:
        inner += " ; " + simple(rnd, depth + 1)
    word = "'" + inner.replace("'", "'\"'\"'") + "'"
    if "@co" in word and rnd.random() < 0.6:
        # Let the quotes of this level split a mention: '...@co'""'dex...'
        cut = word.index("@co") + 3
        word = word[:cut] + "'\"\"'" + word[cut:]
    return "bash -c " + word


def json_text(rnd):
    def text():
        return rnd.choice([MENTION, ESCAPED, "hi", ESCAPED + " review", MENTION + " review"])

    def value():
        return rnd.choice(['"%s"' % text(), '["%s","%s"]' % (text(), text()), '{"%s":"%s"}' % (text(), text())])

    names = ["body", "a", MENTION, ESCAPED]
    return "{" + ", ".join('"%s": %s' % (rnd.choice(names), value()) for _ in range(rnd.randrange(1, 4))) + "}"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("old")
    parser.add_argument("new")
    parser.add_argument("--cases", type=int, default=10000)
    parser.add_argument("--seed", type=int, default=658)
    args = parser.parse_args()
    old, new = load(args.old, "guard_old"), load(args.new, "guard_new")
    rnd = random.Random(args.seed)
    looser = stricter = 0
    with tempfile.TemporaryDirectory() as cwd:
        for _ in range(args.cases):
            with open(os.path.join(cwd, "in.json"), "w", encoding="utf-8") as handle:
                handle.write(json_text(rnd))
            command = "\n".join(simple(rnd) for _ in range(rnd.choice([1, 2])))
            before, after = decide(old, command, cwd), decide(new, command, cwd)
            if before != "allow" and after == "allow":
                looser += 1
                if looser <= 3:
                    print("OLD %s, NEW allow: %r" % (before, command))
            elif before == "allow" and after != "allow":
                stricter += 1
    print("cases %d seed %d" % (args.cases, args.seed))
    print("old blocks, new allows: %d" % looser)
    print("old allows, new blocks: %d" % stricter)
    return 1 if looser else 0


if __name__ == "__main__":
    raise SystemExit(main())
