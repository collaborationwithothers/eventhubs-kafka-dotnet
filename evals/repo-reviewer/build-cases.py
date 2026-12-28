"""Build version 1 of the reviewer's test cases: 49 past mistakes and 20 clean changes. No model is run.

Usage: python3 -I evals/repo-reviewer/build-cases.py <evidence folder of issue 1053> <output folder>
It writes the folder, and beside it <output folder>.tar.xz with the same files.
"""
import hashlib, json, os, random, re, shutil, subprocess, sys, tarfile

OLD, OUT = sys.argv[1], sys.argv[2]
SEED = 1056
# Pull request -> (kind of change, merge commit). Why each one counts as clean is in cases.md.
CLEAN = {
    366: ('src', 'f122d30669b92b80f6c0fef31a3dd01ce9a38258'),
    369: ('src', '7fbd82fad1459dba5ba7074f7ce4ef8b99a4fee9'),
    446: ('src', '2077964baaa918ccf7c671b5c2370511a10cc66f'),
    489: ('src', '5f63e004ebb018521608327a32b865fb8bebf9bf'),
    544: ('src', '51d143bb18231e8a542b5f932f47dc73da68f244'),
    557: ('src', '46295ce81471bb20de3c9975bbe6e342efebc46e'),
    642: ('src', 'e722a3fe258e9e87cc4782c0119b623a7b26d79e'),
    645: ('src', '706395127918265d3ecb530746ce8e0785dd0a36'),
    888: ('src', 'f718a37cabce14323b9c4500ce3f93f85ddf4296'),
    892: ('src', '7a146e02cedbbac75a07c205849398120785bf01'),
    197: ('infra', 'bb6a86ed393ef61cfa706e7d700a7079a67cc6a5'),
    530: ('infra', 'acff979377de0390d94d1c33fbc44e4fadd0597a'),
    623: ('infra', '3a69de5db66e914a45767a73a8a2fb3b3c24dad2'),
    656: ('infra', 'fbc789b0af265686dca57506392c5dcfdeaa8cae'),
    986: ('infra', '20d95b1c73ea3e6da97ff98d56eac06bab968666'),
    53: ('script', '622e707aa3ccfc0502bdc124d3a49014434c5949'),
    916: ('script', 'b078fa9b25c156d56bfb84b8504163c2cb690efe'),
    284: ('doc', '6ebaed0755b09becb75a47500ecff4196ded3302'),
    314: ('doc', '4bc7ae3560d4b292afb0556ce658a6596bf3abdb'),
    460: ('doc', '1c2ed5e618a0a108e69ca73f4591059e68619fe2'),
}
# Same size rules as the 49 cases (make_cases.py of issue 1053): estimated tokens at 2.6 characters each.
TARGET, CPT, CHUNK = 55000, 2.6, 45000
TEXT = ('.md', '.cs', '.csproj', '.props', '.tf', '.yml', '.yaml', '.py', '.sh', '.json', '.mjs', '.js', '.toml', '.kql')


def git(*a):
    return subprocess.run(['git', *a], capture_output=True, check=True).stdout.decode()


def tok(t):
    return (len(t) + sum(len(str(k)) + 1 for k in range(1, t.count('\n') + 2))) / CPT


def split(t):
    out, cur, n = [], '', 0
    for line in t.splitlines(True):
        if cur and (len(cur) + len(line) > CHUNK or n >= 1200):
            out.append(cur); cur, n = '', 0
        cur += line; n += 1
    return out + ([cur] if cur else [])


def kind(p):
    if p.startswith('docs/adr/') or p == 'docs/blueprint.md': return 'decisions'
    if p.startswith(('docs/', '.agents/', '.claude/', '.codex/')) or p in ('AGENTS.md', 'CLAUDE.md', 'README.md'): return 'rules'
    if p.startswith('items/'): return 'plans'
    if 'test' in p.lower(): return 'tests'
    if p.startswith('results/'): return 'results'
    return 'code'


def clean_docs(pr, sha):
    base = git('rev-parse', sha + '^1').strip()
    ls = {}
    for l in git('ls-tree', '-r', '-l', sha).splitlines():
        meta, p = l.split('\t', 1); m = meta.split(); ls[p] = (m[2], m[3])
    docs = [('Review skill', 'skill', skill), ('AGENTS.md at the comparison commit', 'rules', git('show', base + ':AGENTS.md')),
            ('The change: full diff from the comparison commit to the reviewed version', 'change', git('diff', '--no-ext-diff', base, sha))]
    changed = set(git('diff', '--name-only', base, sha).splitlines())
    added = set(git('diff', '--name-only', '--diff-filter=A', base, sha).splitlines())
    seen = {'AGENTS.md'} if 'AGENTS.md' not in changed else set()
    for p in sorted(changed):
        if p in ls and p not in added:  # an added file is already whole in the diff
            docs.append((f'{p}, reviewed version', 'needed', git('show', f'{sha}:{p}')))
        seen.add(p)
    total = sum(tok(d[2]) for d in docs)
    order = [p for p in ('docs/agents/pull-requests.md', 'docs/agents/session-rules.md', 'CLAUDE.md', 'docs/engineering/dotnet.md') if p in ls]
    pool = {}
    for p in sorted(ls):
        s = ls[p][1]
        if p in seen or p in order or not p.endswith(TEXT) or s == '-' or not 1500 < int(s) < 120000: continue
        if 'packages.lock' in p or '.terraform.lock' in p: continue
        pool.setdefault(kind(p), []).append(p)
    for k in pool: pool[k].sort(key=lambda p: hashlib.sha256(p.encode()).hexdigest())
    pattern = ['decisions', 'rules', 'code', 'decisions', 'tests', 'plans', 'decisions', 'results', 'code', 'rules']
    for g in range(4000):
        if pool.get(pattern[g % 10]): order.append(pool[pattern[g % 10]].pop(0))
    for p in order:
        if p in seen: continue
        if total >= TARGET - 1500: break
        if total + int(ls[p][1]) / CPT * 1.08 > TARGET + 1500: continue
        x = git('show', f'{sha}:{p}')
        assert hashlib.sha1(b'blob %d\0' % len(x.encode()) + x.encode()).hexdigest() == ls[p][0], p
        docs.append((p, 'background:' + kind(p), x)); total += tok(x); seen.add(p)
    return base, docs, round(total)


ids = [int(x) for x in open(OLD + '/ids49.txt').read().split()]
cand = {c['id']: c for c in json.load(open(OLD + '/attention-test-candidates.json'))}
bases = json.load(open(OLD + '/attention-case-bases.json'))
skill = open(f'{OLD}/rc-small/{ids[0]:03d}/01.txt').read()
# Every case gets the same rules, those that 48 of the 49 mistakes ran with (finding 17 ran on an older text).
task = open(f'{OLD}/rc/{ids[1]:03d}/00-task.txt').read()
rules = task[task.index('Rules for this review'):].rstrip('\n') + '\n'

names = [f'c{n:02d}' for n in range(1, len(ids) + len(CLEAN) + 1)]
random.Random(SEED).shuffle(names)  # the name must not show which group a case is in
os.makedirs(OUT + '/cases')
key = {}
for name, i in zip(names, ids):
    src, d = f'{OLD}/rc-small/{i:03d}', f'{OUT}/cases/{name}'
    os.makedirs(d)
    for f in sorted(os.listdir(src)):
        if re.fullmatch(r'\d\d\.txt', f): shutil.copyfile(f'{src}/{f}', f'{d}/{f}')
    t = open(f'{src}/00-task.txt' if os.path.exists(f'{src}/00-task.txt') else f'{OLD}/rc/{i:03d}/00-task.txt').read()
    t = re.sub(r'(in this sealed folder:\n).*', r'\1{FOLDER}', t, count=1)
    open(d + '/00-task.txt', 'w').write(t[:t.index('Rules for this review')] + rules)
    c = cand[i]
    key[name] = dict(group='mistake', finding=i, pr=c['pr'], url=c['url'], path=c['path'], line=c.get('line'), text=c['text'], base=bases[str(i)]['base'])
for name, (pr, (k, sha)) in zip(names[len(ids):], CLEAN.items()):
    d = f'{OUT}/cases/{name}'; os.makedirs(d)
    base, docs, total = clean_docs(pr, sha)
    lines, n = [], 0
    for title, _, x in docs:
        parts = split(x) or ['']
        for j, y in enumerate(parts):
            n += 1; open(f'{d}/{n:02d}.txt', 'w').write(y)
            lines.append(f'- {n:02d}.txt: {title}' + (f' (part {j+1} of {len(parts)})' if len(parts) > 1 else ''))
    open(d + '/00-task.txt', 'w').write(task[:task.index('in this sealed folder:')] + 'in this sealed folder:\n{FOLDER}\n\n'
        'This is a self-contained copy of a past change. The listed files are the whole reading list:\n\n' + '\n'.join(lines) + '\n\n' + rules)
    key[name] = dict(group='clean', kind=k, pr=pr, url=f'https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/{pr}', base=base, reviewed=sha, est_tokens=total)
json.dump(dict(sorted(key.items())), open(OUT + '/answers.json', 'w'), indent=1)
with open(OUT + '/SHA256SUMS', 'w') as f:
    for r, _, fs in sorted(os.walk(OUT + '/cases')):
        for x in sorted(fs): f.write(hashlib.sha256(open(f'{r}/{x}', 'rb').read()).hexdigest() + f'  {os.path.relpath(r + "/" + x, OUT)}\n')
    f.write(hashlib.sha256(open(OUT + '/answers.json', 'rb').read()).hexdigest() + '  answers.json\n')


def plain(t):  # the same input always gives the same archive
    t.mtime = t.uid = t.gid = 0; t.uname = t.gname = ''; t.mode = 0o755 if t.isdir() else 0o644
    return t


with tarfile.open(OUT.rstrip('/') + '.tar.xz', 'w:xz', preset=9) as tar:
    tar.add(OUT, arcname=os.path.basename(OUT.rstrip('/')), filter=plain)  # tarfile adds folder entries in sorted order
print(len(key), 'cases')
