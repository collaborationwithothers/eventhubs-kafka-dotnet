"""Check the case set, from its folder or its .tar.xz. Run it from the repository root.

Usage: python3 -I evals/repo-reviewer/check-cases.py <set folder or archive> [<evidence folder of issue 1053>]
Without the evidence folder, the 49 mistakes are not compared with the copies that were reviewed.
The review skill, 01.txt, is newer than in those copies. It is compared with git instead.
"""
import collections, hashlib, json, os, re, statistics, subprocess, sys, tarfile, tempfile
SKILL = '47cb5a4868b7482a0bcb8870aaf41a20b564f574'  # the commit whose review skill version 2 holds
SET, OLD = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else None)
if SET.endswith('.tar.xz'):
    tmp = tempfile.TemporaryDirectory()
    with tarfile.open(SET) as tar: tar.extractall(tmp.name, filter='data')
    SET = os.path.join(tmp.name, os.listdir(tmp.name)[0])
key = json.load(open(SET + '/answers.json'))
bad = []
def need(ok, *why):
    if not ok: bad.append(why)
def git(*a): return subprocess.run(['git', *a], capture_output=True, check=True).stdout.decode()
def tok(t): return (len(t) + sum(len(str(k)) + 1 for k in range(1, t.count('\n') + 2))) / 2.6
groups = collections.Counter(k['group'] for k in key.values())
need(groups == {'mistake': 49, 'clean': 20}, 'counts', groups)
need(sorted(os.listdir(SET + '/cases')) == sorted(key), 'folders differ from key')
need(len({k.get('finding') for k in key.values() if k['group'] == 'mistake'}) == 49, 'duplicate finding')
mist = {k['pr'] for k in key.values() if k['group'] == 'mistake'}; cl = {k['pr'] for k in key.values() if k['group'] == 'clean'}
need(not mist & cl and len(cl) == 20, 'a pull request is in both groups or twice')
sums = dict(reversed(l.rstrip('\n').split('  ', 1)) for l in open(SET + '/SHA256SUMS'))
need(sums.get('answers.json') == hashlib.sha256(open(SET + '/answers.json', 'rb').read()).hexdigest(), 'answers.json', 'hash')
if OLD:
    found = {c['id']: c for c in json.load(open(OLD + '/attention-test-candidates.json'))}
skills, rules, sizes = set(), set(), collections.defaultdict(list)
for n, k in key.items():
    d = f'{SET}/cases/{n}'; files = sorted(os.listdir(d)); task = open(d + '/00-task.txt').read()
    listed = re.findall(r'^- (\d\d\.txt): (.*)$', task, re.M)
    need([f for f, _ in listed] == files[1:] and files[0] == '00-task.txt', n, 'reading list differs from files')
    need(task.count('{FOLDER}') == 1 and '/Users/' not in task, n, 'folder placeholder')
    rules.add(task[task.index('Rules for this review'):])
    body = {f: open(f'{d}/{f}').read() for f in files[1:]}
    for f in files: need(sums.get(f'cases/{n}/{f}') == hashlib.sha256(open(f'{d}/{f}', 'rb').read()).hexdigest(), n, f, 'hash')
    need(all(body.values()), n, 'empty file'); skills.add(hashlib.sha1(body['01.txt'].encode()).hexdigest())
    text = ''.join(body.values()); sizes[k['group']].append(tok(text))
    diff = ''.join(body.get(f, '') for f, t in listed if t.startswith('The change: full diff'))
    need(diff.startswith('diff --git'), n, 'no diff')
    for f in body: need(len(body[f]) < 60000, n, f, 'too long for one read')
    if k['group'] == 'mistake':
        src = f"{OLD}/rc-small/{k['finding']:03d}"
        need(not OLD or {f: open(f'{src}/{f}').read() for f in os.listdir(src) if re.fullmatch(r'\d\d\.txt', f) and f != '01.txt'} == {f: x for f, x in body.items() if f != '01.txt'}, n, 'differs from the reviewed copy')
        need(not OLD or all(k[x] == found[k['finding']].get(x) for x in ('pr', 'url', 'path', 'line', 'text')), n, 'answer differs from the original finding')
        ident = re.findall(r'\d{9,}', k['url'])
        need(ident and not any(i in text + task for i in ident), n, 'comment id of the answer in the packet')
        sent = [s.strip() for s in re.split(r'[\n.]', re.sub(r'<[^>]+>|!\[.*?\]\(.*?\)|\*\*', '', k['text'])) if len(s.strip()) > 60]
        need(not any(s in text for s in sent), n, 'sentence of the answer in the packet')
        need(k['path'] in diff, n, 'faulty file not in the diff')
    else:
        need(diff == git('diff', '--no-ext-diff', k['base'], k['reviewed']), n, 'diff differs from git')
need(len(rules) == 1, 'the closing rules of the task differ between cases')
need(skills == {hashlib.sha1(git('show', SKILL + ':.agents/skills/repo-review/SKILL.md').encode()).hexdigest()}, 'skill differs from', SKILL)
for g, s in sizes.items(): print(g, 'estimated tokens: min %d median %d max %d' % (min(s), statistics.median(s), max(s)))
print('pull requests behind the mistakes:', len(mist)); print('FAIL' if bad else 'PASS', len(key), 'cases', '' if OLD else '(mistakes not compared with the reviewed copies)')
for why in bad: print('  ', *why)
sys.exit(bool(bad))
