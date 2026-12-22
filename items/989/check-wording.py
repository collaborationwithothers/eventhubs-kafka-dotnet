"""Checks the reworded C04 and K03 reports of issue 989 against the text blocks of the plan.

  python3 -I check-wording.py --plan FILE --variant A|B --link URL --base SHA [--head REV]

--link  the second reading's comment (variant A) or the plan file at its approved commit (variant B).
--head  the revision to check. Without it the script only checks the blocks and prints the new lines.

It builds each expected report from the base report and the blocks, and requires byte equality at --head. It also
requires ASCII, every number of the old text in the new text, and an unchanged JSON file and README.md.
Exit 0 and `RESULT PASS`, or exit 1.
"""
import argparse
import re
import subprocess
import sys
from collections import Counter

C04, K03 = "results/C04/2026-12-06.md", "results/K03/2026-12-22.md"
SAME = ("results/C04/2026-12-06.json", "results/K03/2026-12-22.json", "README.md")
EVIDENCE = "docs/operations/evidence/issue-{}/{}"
CHANGED = {C04, K03} | {EVIDENCE.format(d, f) for d in ("782-c04-verdict", "946-k03-verdict") for f in ("make_results.py", "receipt.md")}
NUMBER = re.compile(r"\d+(?:\.\d+)*")


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, check=True).stdout.decode("utf-8")


def swap(text, old, new):
    if text.count(old) != 1:
        raise SystemExit(f"the base text holds {text.count(old)} copies of: {old[:70]}\nRESULT FAIL")
    lost = Counter(NUMBER.findall(old)) - Counter(NUMBER.findall(new))
    if lost or not new.isascii():
        raise SystemExit(f"numbers lost {dict(lost)}, ascii {new.isascii()}: {new[:70]}\nRESULT FAIL")
    return text.replace(old, new)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan", required=True)
    parser.add_argument("--variant", choices="AB", required=True)
    parser.add_argument("--link", required=True)
    parser.add_argument("--base", required=True)
    parser.add_argument("--head")
    args = parser.parse_args()
    plan = open(args.plan, encoding="utf-8").read()
    blocks = dict(re.findall(r"^```text ([\w-]+)\n(.*?)\n```$", plan, re.M | re.S))
    link = {"A": "SECOND-READING-URL", "B": "PLAN-FILE-URL"}[args.variant]
    use = lambda name: blocks[name].replace(link, args.link)
    pick = lambda name: use(f"{name}-{args.variant}")

    reports = {C04: git("show", f"{args.base}:{C04}"), K03: git("show", f"{args.base}:{K03}")}
    text = swap(reports[C04], use("c04-plain-old"), pick("c04-plain"))
    text = swap(text, use("c04-cause-old"), "\n\n".join((use("c04-cause-1"), pick("c04-cause-2"), use("c04-cause-3"))))
    wanted = {C04: text + pick("c04-source") + "\n", K03: swap(reports[K03], use("k03-cause-old"), use("k03-cause")) + use("k03-source") + "\n"}
    for path, new in wanted.items():
        if "-URL" in new:
            raise SystemExit(f"{path} still holds a placeholder\nRESULT FAIL")
        added = [line for line in new.split("\n") if line not in reports[path].split("\n")]
        print(f"{path}: {len(added)} new or changed lines")
        if not args.head:
            print("\n".join(added) + "\n")
    if args.head:
        bad = [path for path, new in wanted.items() if git("show", f"{args.head}:{path}") != new]
        bad += [path for path in SAME if git("show", f"{args.head}:{path}") != git("show", f"{args.base}:{path}")]
        names = set(git("diff", "--name-only", f"{args.base}...{args.head}").split())
        bad += sorted(names ^ CHANGED)
        if bad:
            print("differs: " + ", ".join(bad) + "\nRESULT FAIL")
            return 1
    print("RESULT PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
