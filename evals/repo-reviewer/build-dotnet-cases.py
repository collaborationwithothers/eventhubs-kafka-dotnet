"""Build the .NET cases of the reviewer's exam: 20 past mistakes under src/ that running code proved. No model is run.

Usage: python3 -I evals/repo-reviewer/build-dotnet-cases.py <reviewer-cases-v1 folder> <leads.json> <pair test dataset folder> <output folder>
It writes the folder, and beside it <output folder>.tar.xz with the same files. How the cases were chosen is in dotnet-cases.md.
Most of these pull requests are too large for one case, so each case holds a part of its change, chosen by hand below.
"""
import hashlib, json, os, random, re, subprocess, sys, tarfile

V1, LEADS, PAIR, OUT = sys.argv[1:]
SEED, CPT, CHUNK = 1056, 2.6, 45000
REPO = 'https://github.com/collaborationwithothers/eventhubs-kafka-dotnet'
RESULT = REPO + '/issues/1052#issuecomment-8156192191'  # where the pair test published its findings
LG, KS, VF, RN = 'src/Parchwell.LoadGen/', 'src/Parchwell.Kafka/Statistics/', 'src/Parchwell.Verifier/', 'src/Parchwell.Runner/'
EN, SC = 'src/Parchwell.Enrichment/', 'src/Parchwell.Scenarios/'
TL, TK, TV, TR = 'tests/Parchwell.LoadGen.Tests/', 'tests/Parchwell.Kafka.Tests/', 'tests/Parchwell.Verifier.Tests/', 'tests/Parchwell.Runner.Tests/'
TE, TS, TA = 'tests/Parchwell.Enrichment.Tests/ConsumerProcessing/', 'tests/Parchwell.Scenarios.Tests/', 'tests/Parchwell.ArchitectureTests/DeploymentContracts/'
NET, LEDGER = 'docs/engineering/dotnet.md', ['docs/operations/loadgen-contract.md', LG + 'Run/Contracts/', LG + 'Run/Ledger/', LG + 'Run/Workload/', TL + 'Ledger/', TL + 'Workload/', TL + 'Contracts/']
C14 = dict(diff=[VF + 'VerifyRun/Consumer/Judgement/', VF + 'Common/Consumer/ConsumerArtifacts.cs', TV + 'Consumer/ConsumerFencedJudgementTests.cs'], full=[NET, 'docs/adr/ADR-022.md'])
READER, PLANSOURCE, CONTRACT = SC + 'Loading/ConsumerProcessingDefinitionReader.cs', EN + 'ConsumerProcessing/ScenarioConsumerProcessingPlanSource.cs', 'docs/operations/scenario-contract.md'
S815, S622, S1027 = ['### 3A.', '### 4A.', '### 6.1'], ['### 3.1', '### 3.2', '### 3.3', '## 4.', '### 7.1', '### 7.2', '### 7.3'], ['### 3A.', '## 4.', '## 6.']
# finding -> diff: paths of the change shown; full: whole files, reviewed version; part: (file, headings); spec: headings of the specification
CASES = {
    2: dict(diff=['docs/operations/statistics-bridge.md'] + [KS + f + '.cs' for f in ('KafkaStatisticsSession', 'KafkaStatisticsBridgeFactory', 'KafkaStatisticsCompletion', 'KafkaStatisticsDiagnostic', 'KafkaStatisticsMetrics', 'KafkaStatisticsOptions', 'KafkaStatisticsSnapshot')]
            + [TK + 'Statistics/KafkaStatistics%sTests.cs' % f for f in ('Session', 'Lifetime')] + [TK + 'Statistics/StatisticsTestSupport.cs'], full=[NET]),
    4: dict(diff=LEDGER, full=[NET], part=[('docs/blueprint.md', ['### ADR-012'])]),
    5: dict(diff=LEDGER, full=[NET], part=[('docs/blueprint.md', ['### ADR-012'])]),
    6: dict(diff=['docs/operations/loadgen-contract.md', LG + 'Run/Execution/', LG + 'Run/Publication/', LG + 'Run/Ledger/AttemptInventory.cs', TL + 'Execution/', TL + 'Host/LoadGenWorkerHostTests.cs'], full=[NET]),
    8: dict(diff=['docs/operations/loadgen-contract.md', LG, TL + 'Publication/'], full=[LG + 'Run/Ledger/LedgerValidator.cs', NET], part=[('docs/blueprint.md', ['### ADR-012'])]),
    9: dict(diff=['docs/operations/loadgen-contract.md', LG, TL + 'Publication/RunArtifactIndexReaderTests.cs'], full=[LG + 'Run/Ledger/LedgerValidator.cs', NET], part=[('docs/blueprint.md', ['### ADR-013'])]),
    14: dict(diff=[RN + 'Run/Execution/SweepExecutor.cs', RN + 'Run/Execution/PhaseExecutor.cs', RN + 'Run/Execution/GenerationGuard.cs', RN + 'Run/Cost/RunLedger.cs', RN + 'Run/Cost/LedgerModels.cs', RN + 'Run/Contracts/ITerraformEnvironment.cs', RN + 'Run/Evidence/EvidenceExporter.cs', TR + 'Execution/RecoveryEvidenceTests.cs'],
             full=[NET], part=[('docs/operations/a01-runner.md', ['## Bounds and lifecycle', '## Durable ledger and private export'])]),
    19: dict(diff=[VF + 'Judge/JudgeHandler.cs', VF + 'Judge/PhaseJudge.cs', VF + 'Judge/PhaseCandidate.cs', VF + 'Common/Phase/PhaseWireCodec.cs', TV + 'Judge/JudgeHandlerTests.cs', TV + 'Judge/PhaseJudgeTests.cs'],
             full=[NET], part=[('docs/operations/verifier-contract.md', ['## C5 phase, blob and receipt contract'])]),
    20: dict(diff=[LG + 'Run/Abrupt/B10AbruptProducer.cs', TL + 'Abrupt/B10AbruptProducerTests.cs'], full=[LG + 'Run/Evidence/RunEvidenceSession.cs', NET],
             part=[('docs/operations/b10-abrupt-contract.md', ['## Policy'])]),
    29: dict(diff=['docs/operations/b10-abrupt-contract.md', VF + 'VerifyRun/B10Final/', VF + 'VerifyRun/Abrupt/AbruptClassification.cs', VF + 'Common/Results/DuplicateBreakdown.cs', TV + 'Judgement/B10FinalClassificationDuplicateTests.cs'],
             full=[VF + 'VerifyRun/B10Final/B10FinalClassification.cs', VF + 'VerifyRun/Abrupt/B10AbruptVerifyHandler.cs', NET]),
    30: C14, 31: C14,
    '815-02': dict(diff=['src/Parchwell.Kafka/Configuration/KafkaScenarioOverrideSetting.cs', SC, 'scenarios/C07/', TK + 'Configuration/ScenarioOverrideMetadataTests.cs'],
                   full=['src/Parchwell.Kafka/Configuration/KafkaScenarioOverrideSetting.cs', SC + 'Loading/DefinitionReader.cs', SC + 'Loading/SingleActionDefinitionReader.cs', NET],
                   part=[(CONTRACT, ['## Single-action declarations'])], spec=S815),
    '1006-04': dict(diff=[CONTRACT, SC, 'scenarios/K03-producer/scenario.yaml', TS], full=[SC + 'Loading/DefinitionReader.cs', NET], spec=['### 3A.', '## 4.', '## 6.']),
    '815-01': dict(diff=[EN, 'scenarios/C07/', 'scenarios/profiles/', TA, TE], full=[EN + 'Parchwell.Enrichment.csproj', TA + 'EnrichmentScenarioPackagingTests.cs', PLANSOURCE, NET], spec=S815),
    '815-04': dict(diff=[SC, 'scenarios/C07/', TS], full=[READER, NET], part=[(CONTRACT, ['## Consumer processing declarations'])], spec=S815),
    '622-07': dict(diff=[SC, 'scenarios/C18/scenario.yaml', TS], full=[READER, NET], part=[(CONTRACT, ['## Consumer processing declarations'])], spec=S622),
    '622-10': dict(diff=[EN, TE], full=[PLANSOURCE, TE + 'ScenarioPlanSourceTests.cs', TE + 'ScenarioKillPlanSourceTests.cs', NET], spec=S622),
    '1027-01': dict(diff=[SC, 'scenarios/K04/', TS], full=[READER, NET], part=[(CONTRACT, ['## Consumer processing declarations'])], spec=S1027),
    '1027-06': dict(diff=[EN, TE], full=[EN + 'ConsumerProcessing/ConsumerProcessingWorker.cs', NET], spec=S1027),
}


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


def sections(text, starts):
    """The parts of a document under the headings that start with the given texts, each up to the next heading of its level."""
    out = []
    for start in starts:
        level = start.split(' ')[0]
        m = re.search(r'(?m)^' + re.escape(start) + r'.*\n', text)
        assert m, start
        end = re.search(r'(?m)^#{1,%d} ' % len(level), text[m.end():])
        out.append(text[m.start():m.end() + end.start() if end else len(text)].rstrip('\n') + '\n')
    return '\n'.join(out)


leads = {o['n']: o for o in json.load(open(LEADS))}
found = {x['id']: x for x in map(json.loads, open(PAIR + '/findings.jsonl'))}
changes = {str(x['id']): x for x in map(json.loads, open(PAIR + '/changes.jsonl'))}
v1 = json.load(open(V1 + '/answers.json'))
first = sorted(v1)[0]
skill, task = open(f'{V1}/cases/{first}/01.txt').read(), open(f'{V1}/cases/{first}/00-task.txt').read()
rules = task[task.index('Rules for this review'):]

names = [f'd{n:02d}' for n in range(1, len(CASES) + 1)]
random.Random(SEED).shuffle(names)  # a name must not show where a case comes from
os.makedirs(OUT + '/cases')
key = {}
for number, (name, (i, c)) in enumerate(zip(names, CASES.items()), 101):
    if isinstance(i, int):
        o = leads[i]
        base, sha, spec = o['base'], o['commit'], ''
        answer = dict(finding=number, pr=o['pr'], url=f"{REPO}/pull/{o['pr']}#discussion_r{o['id']}", path=o['path'], line=o['line'], text=o['body'], kind='wrong code')
    else:
        o = found[i]; x = changes[i.split('-')[0]]
        base, sha, spec = x['base'], x['reviewed'], x['specification']
        path, line = o['place'].rsplit(':', 1)
        answer = dict(finding=number, pr=int(x['id']), url=RESULT, path=path, line=int(line), text=o['claim'], kind=o['kind'], id=i)
    changed = git('diff', '--name-only', base, sha).splitlines()
    shown = [p for p in changed if any(p == d or d.endswith('/') and p.startswith(d) for d in c['diff']) and 'packages.' not in p]
    for d in c['diff']: assert any(p == d or p.startswith(d) for p in shown), (i, d)
    docs = [('Review skill', skill), ('AGENTS.md at the comparison commit', git('show', base + ':AGENTS.md'))]
    if spec: docs.append(('The specification: the sections of the approved plan that govern this part', sections(spec, c['spec'])))
    docs.append(('The change: diff from the comparison commit to the reviewed version, limited to %d of its %d files' % (len(shown), len(changed)), git('diff', '--no-ext-diff', base, sha, '--', *shown)))
    docs += [(p + ', reviewed version', git('show', f'{sha}:{p}')) for p in c['full']]
    docs += [(p + ', reviewed version, only: ' + '; '.join(h.lstrip('# ') for h in hs), sections(git('show', f'{sha}:{p}'), hs)) for p, hs in c.get('part', [])]
    d = f'{OUT}/cases/{name}'; os.makedirs(d)
    lines, n = [], 0
    for title, x in docs:
        parts = split(x)
        for j, y in enumerate(parts):
            n += 1; open(f'{d}/{n:02d}.txt', 'w').write(y)
            lines.append(f'- {n:02d}.txt: {title}' + (f' (part {j+1} of {len(parts)})' if len(parts) > 1 else ''))
    open(d + '/00-task.txt', 'w').write(task[:task.index('in this sealed folder:')] + 'in this sealed folder:\n{FOLDER}\n\n'
        'This is a self-contained copy of part of a past change. The change also touched files that are not here, so do not report them as missing. '
        'The listed files are the whole reading list:\n\n' + '\n'.join(lines) + '\n\n' + rules)
    key[name] = dict(group='mistake', **answer, base=base, reviewed=sha, shown=shown, est_tokens=round(sum(tok(x) for _, x in docs)))
json.dump(dict(sorted(key.items())), open(OUT + '/answers.json', 'w'), indent=1)
with open(OUT + '/SHA256SUMS', 'w') as f:
    for r, _, fs in sorted(os.walk(OUT + '/cases')):
        for x in sorted(fs): f.write(hashlib.sha256(open(f'{r}/{x}', 'rb').read()).hexdigest() + f'  {os.path.relpath(r + "/" + x, OUT)}\n')
    f.write(hashlib.sha256(open(OUT + '/answers.json', 'rb').read()).hexdigest() + '  answers.json\n')


def plain(t):  # the same input always gives the same archive
    t.mtime = t.uid = t.gid = 0; t.uname = t.gname = ''; t.mode = 0o755 if t.isdir() else 0o644
    return t


with tarfile.open(OUT.rstrip('/') + '.tar.xz', 'w:xz', preset=9) as tar:
    tar.add(OUT, arcname=os.path.basename(OUT.rstrip('/')), filter=plain)
for name, k in sorted(key.items(), key=lambda x: x[1]['finding']): print(k['finding'], name, k['pr'], k.get('id', ''), k['kind'], k['est_tokens'], 'tokens,', len(k['shown']), 'files shown')
