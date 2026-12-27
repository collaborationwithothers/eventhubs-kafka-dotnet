"""Check the writer's list of defects, and hide who raised each one."""
import itertools
import random
import re

from common import TrialError

KINDS = ("missing test", "wrong code", "document", "other")


def squash(text):
    return re.sub(r"\s+", " ", text).strip()


def plain_lines(text):
    """Each line, and whether it stands outside a fenced code block."""
    fence = None
    for line in text.splitlines():
        mark = re.match(r"\s*(`{3,}|~{3,})", line)
        if mark and fence is None:
            fence = mark[1]
            yield line, False
        elif fence is not None:
            if mark and mark[1].startswith(fence):
                fence = None
            yield line, False
        else:
            yield line, True


def look_alikes(text, starts, severities):
    """Lines that begin with a severity, whatever marks or number stand before it, and yet do not count as the start of a finding."""
    alike = re.compile(r"(\W|\d+[.)]\s)*(%s)\b" % "|".join(map(re.escape, severities)))
    return [line for line, plain in plain_lines(text) if plain and alike.match(line) and not re.search(starts, line)]


def reported(text, settings):
    """Cut a report into its findings. A finding runs from a line that matches finding_pattern to the next such line or heading.

    Returns the report with its white space evened out, and the (begin, end) of each finding in it.
    """
    flat, spans, begin = "", [], None
    for line, plain in plain_lines(text):
        found, words = plain and re.search(settings["finding_pattern"], line), squash(line)
        if (found or plain and line.startswith("#")) and begin is not None:
            spans.append((begin, len(flat)))
            begin = None
        if found:
            begin = len(flat)
        flat += words + " " if words else ""
    if begin is not None:
        spans.append((begin, len(flat)))
    if not spans and not re.search(settings["clean_pattern"], text, re.M):
        raise TrialError("a report matches neither finding_pattern nor clean_pattern, so its findings cannot be counted: " + squash(text)[:200])
    return flat, spans


def clean_words(text, settings):
    """Where the evened-out report says that it has no findings."""
    out, begin = [], 0
    for words in filter(None, map(squash, text.splitlines())):
        found = re.search(settings["clean_pattern"], words)
        if found:
            out.append((begin + found.start(), begin + found.end()))
        begin += len(words) + 1
    return out


def check_written(answer, reports, settings):
    """Return the problems in a writer's answer. An empty list means that nothing was lost, invented or split against the rule.

    `reports` maps a letter to the report's text.
    """
    problems, sources = [], {}
    if not isinstance(answer, dict) or not all(isinstance(answer.get(key), list) for key in ("findings", "defects")):
        return ['the answer must be an object with the lists "findings" and "defects"']
    keys = []
    for defect in answer["defects"]:
        if not isinstance(defect, dict) or not all(isinstance(defect.get(k), str) and defect[k].strip() for k in ("key", "place", "claim", "kind")):
            problems.append("a defect lacks key, place, claim or kind: %s" % str(defect)[:120])
            continue
        keys.append(defect["key"])
        if defect["kind"] not in KINDS:
            problems.append("defect %s: kind must be one of %s" % (defect["key"], ", ".join(KINDS)))
        told = re.search(r"\b((?i:%s|reviewer|specialist|ordinary review)|[Rr]eport [A-C])\b" % "|".join(map(re.escape, settings["severities"])), defect["claim"])
        if told:
            problems.append('defect %s: the claim says "%s", which hints at who raised it or how severe it was' % (defect["key"], told[0]))
    problems += ["defect key used twice: %s" % key for key in sorted({k for k in keys if keys.count(k) > 1})]
    clean = {letter: clean_words(text, settings) for letter, text in reports.items()}
    cut = {letter: reported(text, settings) for letter, text in reports.items()}
    entries, loose, passing = {}, {letter: [] for letter in reports}, set()
    for number, finding in enumerate(answer["findings"]):
        if not isinstance(finding, dict) or finding.get("report") not in reports or not isinstance(finding.get("quote"), str) \
                or not isinstance(finding.get("defects"), list) or not finding["defects"]:
            problems.append("finding %d needs report, quote and at least one defect" % number)
            continue
        letter, quote = finding["report"], squash(finding["quote"])
        flat, spans = cut[letter]
        places = [found.start() for found in re.finditer(re.escape(quote), flat)]
        whole = [place for place in places if any(place == first and place + len(quote) >= last - 1 for first, last in spans)]
        if not (places if len(quote) >= 20 else whole):
            problems.append("finding %d: the quote is not in report %s, or is under 20 characters: %s" % (number, letter, quote[:80]))
            continue
        # Two findings can begin with the same words, so prefer one that has no entry yet.
        free = [place for place in places for span, (first, last) in enumerate(spans) if first <= place < last and (letter, span) not in entries]
        begin = (free or places)[0]
        end = begin + len(quote)
        touched = [span for span, (first, last) in enumerate(spans) if begin < last and first < end]
        if len(touched) > 1 or touched and not (spans[touched[0]][0] <= begin and end <= spans[touched[0]][1]):
            problems.append("finding %d: its quote runs past one reported finding of report %s: %s" % (number, letter, quote[:80]))
        elif touched:
            entries.setdefault((letter, touched[0]), []).append(number)
        elif any(begin < last and first < end for first, last in loose[letter]):
            problems.append("finding %d: its quote overlaps another entry of report %s" % (number, letter))
        elif not spans and any(begin < last and first < end for first, last in clean[letter]):
            problems.append("finding %d: with these words report %s says that it has no findings" % (number, letter))
        else:  # a finding told in passing, outside the listed ones
            passing.add(number)
            loose[letter].append((begin, end))
        for key in finding["defects"]:
            if key not in keys:
                problems.append("finding %d names the unknown defect %s" % (number, key))
            sources.setdefault(key, set()).add(number)
    for letter, (flat, spans) in cut.items():
        for span, (begin, end) in enumerate(spans):
            count = len(entries.get((letter, span), []))
            if count != 1:
                problems.append("report %s: this reported finding is in %d entries, not 1: %s" % (letter, count, flat[begin:end][:100]))
    report_of = lambda number: answer["findings"][number]["report"]
    for key in keys:
        if key not in sources:
            problems.append("defect %s comes from no finding" % key)
    for key, numbers in sources.items():
        for number in numbers & passing:
            if any(other != number and report_of(other) == report_of(number) for other in numbers):
                problems.append("finding %d only repeats, in passing, a finding that report %s lists: leave the entry out" % (number, report_of(number)))
    for one, other in itertools.combinations(sorted(sources), 2):
        shared, apart = sources[one] & sources[other], sources[one] ^ sources[other]
        if sources[one] == sources[other]:
            problems.append("defects %s, %s come from exactly the same findings, so they are one defect" % (one, other))
        elif shared and all(all(report_of(back) == report_of(number) for back in apart) for number in shared):
            problems.append("defects %s, %s split one finding, but no finding of another report covers just one of them" % (one, other))
    return problems


def hide(answer, change, letters, seed):
    """Give each defect a number in shuffled order. Return the public list and, apart from it, who raised each defect.

    `letters` maps a report's letter to the run it came from.
    """
    defects = sorted(answer["defects"], key=lambda defect: defect["key"])
    random.Random("%s-%s-defects" % (seed, change)).shuffle(defects)
    public, private = [], {}
    for number, defect in enumerate(defects, 1):
        name = "%s-%02d" % (change, number)
        entries = [finding for finding in answer["findings"] if defect["key"] in finding["defects"]]
        public.append(dict(id=name, change=change, place=defect["place"], claim=defect["claim"], kind=defect["kind"]))
        private[name] = dict(raised_by=sorted({letters[finding["report"]] for finding in entries}), quotes=[finding["quote"] for finding in entries])
    return public, private
