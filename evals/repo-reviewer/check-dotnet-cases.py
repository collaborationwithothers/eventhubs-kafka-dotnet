"""Check the .NET case set, from its folder or its .tar.xz. Run it from the repository root. It names the old commits to fetch, if any are absent.

Usage: python3 -I evals/repo-reviewer/check-dotnet-cases.py <set folder or archive>
"""
import collections, hashlib, json, os, re, statistics, subprocess, sys, tarfile, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
SET = sys.argv[1]
def unpack(path):
    tmp = tempfile.TemporaryDirectory()
    with tarfile.open(path) as tar: tar.extractall(tmp.name, filter='data')
    return tmp, os.path.join(tmp.name, os.listdir(tmp.name)[0])
if SET.endswith('.tar.xz'): keep, SET = unpack(SET)
keep1, FIRST = unpack(HERE + '/reviewer-cases-v2.tar.xz')
key, others = json.load(open(SET + '/answers.json')), json.load(open(FIRST + '/answers.json'))
# The approved plan behind each specification, as <commit>:<path>.
PLANS = {
    622: '7ae55dc7a7039c4c375cd3c04c3727199ea72c51:items/613/plan-c18-scenario.md',
    815: 'e2c116fecb65766ab4e60638f3c672a436c0397b:items/810/plan-c07-run.md',
    1006: 'ad5b12c0e5b5a9e0e41905d59ac8232b1a2d6df0:items/982/plan-k03-producer-run.md',
    1027: 'c4c0f70204392d9d1174a4ccc95be91067c15694:items/1023/plan-k04-dns-smoke.md',
}
commits = {k[x] for k in key.values() for x in ('base', 'reviewed')} | {plan.split(':')[0] for plan in PLANS.values()}
absent = sorted(c for c in commits if subprocess.run(['git', 'cat-file', '-e', c + '^{commit}'], capture_output=True).returncode)
if absent: sys.exit('NOT CHECKED: this clone lacks old commits. Run: git fetch origin ' + ' '.join(absent))
bad = []
def need(ok, *why):
    if not ok: bad.append(why)
def git(*a): return subprocess.run(['git', *a], capture_output=True, check=True).stdout.decode()
def parts_in(text, source): return all(p.strip() in source for p in re.split(r'\n(?=#)', text))
def tok(t): return (len(t) + sum(len(str(k)) + 1 for k in range(1, t.count('\n') + 2))) / 2.6
def rules(d): t = open(d + '/00-task.txt').read(); return t[t.index('Rules for this review'):]
need(collections.Counter(k['kind'] for k in key.values()) == {'wrong code': 14, 'missing test': 6}, 'counts')
need(sorted(os.listdir(SET + '/cases')) == sorted(key), 'folders differ from key')
need(not set(key) & set(others) and not {k['finding'] for k in key.values()} & {k.get('finding') for k in others.values()}, 'a name or number is also in the first set')
need(len({k['finding'] for k in key.values()}) == 20, 'duplicate finding')
sums = dict(reversed(l.rstrip('\n').split('  ', 1)) for l in open(SET + '/SHA256SUMS'))
need(sums.pop('answers.json', 0) == hashlib.sha256(open(SET + '/answers.json', 'rb').read()).hexdigest(), 'answers.json', 'hash')
need(len(sums) == sum(len(os.listdir(f'{SET}/cases/{n}')) for n in key), 'files without a hash')
first, sizes, whole = FIRST + '/cases/' + sorted(others)[0], [], {}
for n, k in key.items():
    d = f'{SET}/cases/{n}'; files = sorted(os.listdir(d)); task = open(d + '/00-task.txt').read()
    listed = re.findall(r'^- (\d\d\.txt): (.*)$', task, re.M)
    need([f for f, _ in listed] == files[1:] and files[0] == '00-task.txt', n, 'reading list differs from files')
    need(task.count('{FOLDER}') == 1 and '/Users/' not in task, n, 'folder placeholder')
    need(rules(d) == rules(first), n, 'closing rules differ from the first set')
    for f in files: need(sums.get(f'cases/{n}/{f}') == hashlib.sha256(open(f'{d}/{f}', 'rb').read()).hexdigest(), n, f, 'hash')
    body = {f: open(f'{d}/{f}').read() for f in files[1:]}
    need(all(body.values()), n, 'empty file'); need(all(len(x) < 60000 for x in body.values()), n, 'too long for one read')
    need(body['01.txt'] == open(first + '/01.txt').read(), n, 'review skill differs from the first set')
    joined = collections.OrderedDict()
    for f, t in listed: joined[re.sub(r' \(part \d+ of \d+\)$', '', t)] = joined.get(re.sub(r' \(part \d+ of \d+\)$', '', t), '') + body[f]
    for t, x in joined.items():
        if t.startswith('The change: diff'): diff = x
        if t.endswith(', reviewed version'): need(x == git('show', k['reviewed'] + ':' + t[:-18]), n, t, 'differs from git')
        if ', reviewed version, only: ' in t:
            source = git('show', k['reviewed'] + ':' + t.split(',')[0])
            need(parts_in(x, source), n, t, 'differs from git')
        if t.startswith('The specification:'): need(parts_in(x, git('show', PLANS[k['pr']])), n, 'specification differs from its plan')
    need(joined['AGENTS.md at the comparison commit'] == git('show', k['base'] + ':AGENTS.md'), n, 'AGENTS.md')
    need(diff == git('diff', '--no-ext-diff', k['base'], k['reviewed'], '--', *k['shown']), n, 'diff differs from git')
    need((k['pr'] in PLANS) == any(t.startswith('The specification:') for t in joined), n, 'a specification is missing or unknown')
    need(any(k['path'] == p for p in k['shown']), n, 'faulty file not in the diff')
    text = ''.join(body.values()) + task; sizes.append(tok(text)); whole[n] = hashlib.sha1(''.join(body.values()).encode()).hexdigest()
    need(not any(i in text for i in re.findall(r'\d{9,}', k['url'])), n, 'comment id of the answer in the packet')
    words = lambda s: re.sub(r'[^a-z0-9]+', ' ', s.lower()).split()
    hay = ' ' + ' '.join(words(text)) + ' '; w = words(re.sub(r'<[^>]+>|\(https?:[^)]*\)|^AGENTS\.md reference.*', '', k['text'], flags=re.M))
    hits = sorted({' '.join(w[i:i + 12]) for i in range(len(w) - 11) if f" {' '.join(w[i:i + 12])} " in hay})
    need(not hits, n, 'twelve words of the answer in the packet:', hits[:1])
need(len(set(whole.values())) == len(key), 'two cases hold the same text', whole)
print('estimated tokens: min %d median %d max %d' % (min(sizes), statistics.median(sizes), max(sizes)))
print('FAIL' if bad else 'PASS', len(key), 'cases from', len({k['pr'] for k in key.values()}), 'pull requests')
for why in bad: print('  ', *why)
sys.exit(bool(bad))
