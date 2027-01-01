import assert from 'node:assert/strict';
import {execFileSync, spawnSync} from 'node:child_process';
import {copyFileSync, mkdirSync, mkdtempSync, readFileSync, rmSync, symlinkSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {dirname, join, resolve} from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';
import {test} from 'node:test';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const blueprint = `# Blueprint

### ADR-001: Example

Source S1.

| ID | Source |
|---|---|
| S1 | [Source](https://example.invalid) |
`;

function fixture(t, files = {}) {
  const cwd = mkdtempSync(join(tmpdir(), 'docs-check-'));
  t.after(() => rmSync(cwd, {recursive: true, force: true}));
  const contents = {'docs/blueprint.md': blueprint, 'skills-lock.json': '{"skills":{"vendor":{}}}', ...files};
  for (const [path, content] of Object.entries(contents)) {
    mkdirSync(dirname(join(cwd, path)), {recursive: true});
    writeFileSync(join(cwd, path), content);
  }
  mkdirSync(join(cwd, 'scripts'), {recursive: true});
  copyFileSync(join(root, 'scripts/check-docs.mjs'), join(cwd, 'scripts/check-docs.mjs'));
  copyFileSync(join(root, 'scripts/docs-rules.mjs'), join(cwd, 'scripts/docs-rules.mjs'));
  writeFileSync(join(cwd, '.remarkrc.mjs'), `export {default} from ${JSON.stringify(pathToFileURL(join(root, '.remarkrc.mjs')).href)};\n`);
  symlinkSync(join(root, 'node_modules'), join(cwd, 'node_modules'), 'dir');
  execFileSync('git', ['init', '--quiet'], {cwd});
  execFileSync('git', ['add', '--', ...Object.keys(contents)], {cwd});
  return {
    cwd,
    run(...args) {
      const result = spawnSync(process.execPath, [join(cwd, 'scripts/check-docs.mjs'), ...args], {
        cwd, encoding: 'utf8', env: {...process.env, NO_COLOR: '1'},
      });
      assert.ifError(result.error);
      return {status: result.status, output: result.stdout + result.stderr, stdout: result.stdout, stderr: result.stderr};
    },
  };
}

test('pointer blocks follow findings', t => {
  const {run} = fixture(t, {'README.md': '# Readme\n\nUse \u201cquotes\u201d.\n\nS999.\n'});
  const result = run();
  assert.equal(result.status, 0, result.output);
  const contract = 'docs/engineering/documentation-checks.md "Contract"';
  assert.deepEqual(result.stdout.split('\n').filter(Boolean), [
    `check-docs: rule punctuation: ${contract}`,
    'check-docs: fix punctuation: replace the non-ASCII punctuation in that prose with ASCII',
    `check-docs: rule undefined-id: ${contract}`,
    'check-docs: fix undefined-id: define the identifier in the document\'s sources or the blueprint, or correct the reference',
    'Documentation scan completed. Warnings are advisory; external URLs were not checked.',
  ], result.output);
});

test('pointer blocks follow the report order, not the order rules add findings', t => {
  const {run} = fixture(t, {'README.md': '# Readme\n\nS999.\n\n[x](#nope)\n\nUse \u201cquotes\u201d.\n'});
  const result = run();
  assert.equal(result.status, 0, result.output);
  const rules = result.stdout.split('\n').filter(line => line.startsWith('check-docs: rule '))
    .map(line => line.split(':')[1].replace(' rule ', ''));
  assert.deepEqual(rules, ['undefined-id', 'missing-heading', 'punctuation'], result.output);
});

test('pointer blocks follow the report order of files', t => {
  const {run} = fixture(t, {'README.md': '# Readme\n\nUse \u201cquotes\u201d.\n', 'docs/a.md': '# A\n\nS999.\n'});
  const result = run();
  assert.equal(result.status, 0, result.output);
  assert.ok(result.output.indexOf('docs/a.md') < result.output.indexOf('README.md'), result.output);
  const rules = result.stdout.split('\n').filter(line => line.startsWith('check-docs: rule '))
    .map(line => line.split(':')[1].replace(' rule ', ''));
  assert.deepEqual(rules, ['undefined-id', 'punctuation'], result.output);
});

test('no pointer on a clean scan', t => {
  const {run} = fixture(t, {'README.md': '# Readme\n\n[S1](https://does-not-exist.invalid)\n'});
  const result = run();
  assert.equal(result.status, 0, result.output);
  assert.doesNotMatch(result.output, /^check-docs: rule /m);
});

test('rulePointers covers the known rule ids', async () => {
  const {rulePointers} = await import(pathToFileURL(join(root, 'scripts/docs-rules.mjs')).href);
  assert.deepEqual(Object.keys(rulePointers).sort(), ['agents-size', 'duplicate-id', 'missing-file', 'missing-heading',
    'missing-heading-in-file', 'ordered-list-numbering', 'punctuation', 'undefined-id']);
});

test('recorded mistake classes are reported in an advisory scan', t => {
  const {run} = fixture(t, {
    'docs/blueprint.md': blueprint + '\n### ADR-001: Duplicate\n\n| ID | Source |\n|---|---|\n| S1 | duplicate |\n',
    'README.md': '# Readme\n\nUse “quotes”. S999 and ADR-999.\n\n[missing](missing.md)\n\n[wrong heading](docs/blueprint.md#absent)\n',
  });
  const result = run();
  assert.equal(result.status, 0, result.output);
  for (const expected of ['punctuation', 'Undefined identifier: S999', 'Undefined identifier: ADR-999',
    'Duplicate definition: S1', 'Duplicate definition: ADR-001', 'missing-file', 'missing-heading']) {
    assert.ok(result.output.includes(expected), result.output);
  }
  assert.match(result.output, /Documentation scan completed/);
});

test('valid prose and Markdown examples do not produce false identifier findings', t => {
  const {run} = fixture(t, {
    'README.md': `# Readme

José uses 20 °C and 5 µs. **S1** and *ADR-001*.

[guide](docs/guide.md#underlined) and [repeat](docs/guide.md#repeat-1).

[S1](https://example.invalid/S999 "ADR-999")

https://example.invalid/S999

www.example.com/S999

<person@S999.example>

\`S999 ADR-999 “example”\`

<!-- S999 ADR-999 “comment” -->

> ~~~markdown
> ### ADR-999: Example
> S999 “example”
> ~~~

    S999 ADR-999 “indented example”

~~~markdown
[not a real link](missing.md)
S999 ADR-999
~~~
`,
    'docs/guide.md': '# Guide\n\nUnderlined\n----------\n\n## Repeat\n\n## Repeat\n',
  });
  const result = run();
  assert.equal(result.status, 0, result.output);
  assert.doesNotMatch(result.output, /\bwarning\b|\berror\b/i);
});

test('document source namespaces are local and exact', t => {
  const {run} = fixture(t, {
    'local.md': '# Sources\n\nS01 is valid, S1 is missing here.\n\n- S01: https://example.invalid\n- S01: duplicate\n',
    'README.md': '# Readme\n\nS1 resolves from the blueprint.\n',
  });
  const result = run();
  assert.equal(result.status, 0, result.output);
  assert.match(result.output, /Undefined identifier: S1\b/);
  assert.match(result.output, /Duplicate definition: S01/);
  assert.doesNotMatch(result.output, /Undefined identifier: S01/);
});

test('discovery excludes pinned skills and untracked documents, but includes owned and uppercase Markdown', t => {
  const f = fixture(t, {
    '.agents/skills/vendor/SKILL.md': 'S888',
    '.claude/skills/vendor/SKILL.md': 'S887',
    '.agents/skills/repo-review/SKILL.md': 'S886',
    'SECURITY.MD': 'S885',
    'docs/[draft].md': 'S883',
  });
  writeFileSync(join(f.cwd, 'untracked.md'), 'S884');
  const result = f.run();
  assert.equal(result.status, 0, result.output);
  assert.match(result.output, /Undefined identifier: S886/);
  assert.match(result.output, /Undefined identifier: S885/);
  assert.match(result.output, /Undefined identifier: S883/);
  assert.doesNotMatch(result.output, /S888|S887|S884/);
});

test('discovery excludes raw evidence but scans adjacent authored Markdown', t => {
  const {run} = fixture(t, {
    'docs/operations/evidence/raw/root.md': 'S870',
    'docs/operations/evidence/issue-184/raw/capture.MD': 'S871',
    'docs/operations/evidence/issue-184/raw/nested/capture.md': 'S872',
    'docs/operations/evidence/issue-184/authored.md': 'S873',
    'docs/operations/evidence/issue-184/raw-notes.md': 'S874',
    'docs/operations/raw/guide.md': 'S875',
  });
  const result = run();
  assert.equal(result.status, 0, result.output);
  assert.doesNotMatch(result.output, /S870|S871|S872/);
  for (const id of ['S873', 'S874', 'S875']) {
    assert.ok(result.output.includes(`Undefined identifier: ${id}`), result.output);
  }
  assert.match(result.output, /Documentation scan completed/);
});

test('broken configuration fails the scan rather than appearing successful', t => {
  const f = fixture(t);
  writeFileSync(join(f.cwd, '.remarkrc.mjs'), 'throw new Error("fixture configuration failure");');
  const result = f.run();
  assert.notEqual(result.status, 0);
  assert.match(result.output, /fixture configuration failure/);
  assert.doesNotMatch(result.output, /Documentation scan completed/);
});

test('scan is read-only and external links require no successful response', t => {
  const input = '# Readme\n\n[S1](https://does-not-exist.invalid)\n';
  const f = fixture(t, {'README.md': input});
  const result = f.run();
  assert.equal(result.status, 0, result.output);
  assert.doesNotMatch(result.output, /\bwarning\b|\berror\b/i);
  assert.equal(readFileSync(join(f.cwd, 'README.md'), 'utf8'), input);
});

test('image descriptions are checked for punctuation in direct and reference images', t => {
  const {run} = fixture(t, {
    'image.png': '',
    'README.md': '# Readme\n\n![Use “quoted” text](image.png)\n\n![Use ‘quoted’ text][picture]\n\n![José uses 20 °C](image.png)\n\n[picture]: image.png\n',
  });
  const result = run();
  assert.equal(result.status, 0, result.output);
  assert.equal((result.output.match(/Use ASCII punctuation in prose/g) ?? []).length, 2, result.output);
});

test('only autolinks and exactly matching link labels are excluded from prose scans', t => {
  const {run} = fixture(t, {
    'README.md': '# Readme\n\n[www.example.com/S999](https://www.example.com/S999)\n\n[https://example.com/S998](https://example.com/S998)\n\nwww.example.com/S997\n',
  });
  const result = run();
  assert.equal(result.status, 0, result.output);
  assert.match(result.output, /Undefined identifier: S999/);
  assert.doesNotMatch(result.output, /Undefined identifier: S998|Undefined identifier: S997/);
});

test('source descriptions are declarations in both tables and lists but still check punctuation', t => {
  const {run} = fixture(t, {
    'README.md': '# Readme\n\nS1, S2 and S997.\n\n| ID | Source |\n|---|---|\n| S1 | Supersedes S999; “quote” |\n\n- S2: Supersedes S998.\n',
  });
  const result = run();
  assert.equal(result.status, 0, result.output);
  assert.match(result.output, /Undefined identifier: S997/);
  assert.match(result.output, /Use ASCII punctuation in prose/);
  assert.doesNotMatch(result.output, /Undefined identifier: S999|Undefined identifier: S998/);
});

test('split definition identifiers do not resolve references, while whole formatted identifiers do', t => {
  const {run} = fixture(t, {
    'docs/blueprint.md': blueprint + '\n### **ADR-**888: Split\n\n### **ADR-889**: Whole\n',
    'README.md': '# Readme\n\nS880, S881, S882, S883, ADR-888 and ADR-889.\n\n| ID | Source |\n|---|---|\n| **S**880 | Split |\n| **S882** | Whole |\n\n- **S**881: Split.\n- **S883**: Whole.\n',
  });
  const result = run();
  assert.equal(result.status, 0, result.output);
  for (const id of ['S880', 'S881', 'ADR-888']) assert.ok(result.output.includes(`Undefined identifier: ${id}`), result.output);
  for (const id of ['S882', 'S883', 'ADR-889']) assert.ok(!result.output.includes(`Undefined identifier: ${id}`), result.output);
});

for (const cell of ['S999 ![icon](icon.png)', 'S999 ![icon][picture]', 'S999 `extra`',
  '`S999`', '**S999 ![icon](icon.png)**', 'S999 extra']) {
  test(`source ID cell ${cell} does not define a source`, t => {
    const {run} = fixture(t, {
      'icon.png': '',
      'README.md': `# Reproduction\n\nS999.\n\n| ID | Source |\n|---|---|\n| ${cell} | source |\n\n[picture]: icon.png\n`,
    });
    const result = run();
    assert.equal(result.status, 0, result.output);
    assert.match(result.output, /3:1[^\n]*Undefined identifier: S999/, result.output);
  });
}

for (const cell of ['S999', '**S999**', '*S999*', '~~S999~~', '***S999***',
  '[S999](https://example.invalid)']) {
  test(`whole source ID cell ${cell} resolves its reference`, t => {
    const {run} = fixture(t, {
      'README.md': `# Sources\n\nS999.\n\n| ID | Source |\n|---|---|\n| ${cell} | source |\n`,
    });
    const result = run();
    assert.equal(result.status, 0, result.output);
    assert.doesNotMatch(result.output, /\bwarning\b|\berror\b/i);
  });
}

test('ordinary undefined source references are reported without a definition', t => {
  const {run} = fixture(t, {'README.md': '# Readme\n\nS999.\n'});
  const result = run();
  assert.equal(result.status, 0, result.output);
  assert.match(result.output, /3:1[^\n]*Undefined identifier: S999/, result.output);
});

test('non-text content in link labels cannot make them equal their destinations', t => {
  const {run} = fixture(t, {
    'icon.png': '',
    'README.md': '# Readme\n\n[https://example.invalid/S999![icon](icon.png)](https://example.invalid/S999)\n\n[https://example.invalid/S998`extra`](https://example.invalid/S998)\n',
  });
  const result = run();
  assert.equal(result.status, 0, result.output);
  assert.match(result.output, /Undefined identifier: S999/);
  assert.match(result.output, /Undefined identifier: S998/);
});

test('non-text content separates ADR heading text without hiding a valid prefix', t => {
  const {run} = fixture(t, {
    'icon.png': '',
    'docs/blueprint.md': blueprint + '\n### ADR-888`title`9\n\n### **ADR-889**![icon](../icon.png)alpha\n\n### ![icon](../icon.png)ADR-887: Not a declaration\n',
    'README.md': '# Readme\n\nADR-888, ADR-889 and ADR-887.\n',
  });
  const result = run();
  assert.equal(result.status, 0, result.output);
  assert.match(result.output, /Undefined identifier: ADR-887/);
  assert.doesNotMatch(result.output, /Undefined identifier: ADR-888|Undefined identifier: ADR-889/);
});

test('non-text content cannot create a source list declaration prefix', t => {
  const {run} = fixture(t, {
    'icon.png': '',
    'README.md': '# Sources\n\nS999 and S998.\n\n- S999`extra`: source.\n- S998![icon](icon.png): source.\n',
  });
  const result = run();
  assert.equal(result.status, 0, result.output);
  assert.match(result.output, /3:1[^\n]*Undefined identifier: S999/, result.output);
  assert.match(result.output, /3:1[^\n]*Undefined identifier: S998/, result.output);
});

test('Unicode word characters do not delimit identifier references or ADR declarations', t => {
  const {run} = fixture(t, {
    'docs/blueprint.md': blueprint + '\n### ADR-001α: Not a duplicate\n\n### ADR-881α: Not a declaration\n',
    'README.md': '# Readme\n\nS999é éS999 ADR-999α αADR-999 S999\u0301 \u0301S999 ADR-999\u0301 \u0301ADR-999 S999２ ２S999 ADR-999２ ２ADR-999 x_S999 S999_x x_ADR-999 ADR-999_x XS999 S999X ADR-999X XADR-999 ADR-9999\n\n(S882), [ADR-882], S883/ADR-883 and ADR-881.\n',
  });
  const result = run();
  assert.equal(result.status, 0, result.output);
  const undefinedIds = [...result.output.matchAll(/Undefined identifier: ([\w-]+)/g)].map(match => match[1]).sort();
  assert.deepEqual(undefinedIds, ['ADR-881', 'ADR-882', 'ADR-883', 'S882', 'S883'], result.output);
  assert.doesNotMatch(result.output, /Duplicate definition/);
});

test('ADR files under docs/adr resolve through the blueprint index and define nothing', t => {
  const {run} = fixture(t, {
    'docs/blueprint.md': blueprint + '\n[docs/adr/ADR-001.md](adr/ADR-001.md)\n',
    'docs/adr/ADR-001.md': '# ADR-001: Example\n\nSee ADR-001 and ADR-002. Source S1.\n',
    'docs/adr/ADR-002.md': '# ADR-002: Not indexed\n',
  });
  const result = run();
  assert.equal(result.status, 0, result.output);
  assert.match(result.output, /docs\/adr\/ADR-001\.md\n[^\n]*Undefined identifier: ADR-002[\s\S]*docs\/adr\/ADR-002\.md\n/, result.output);
  assert.match(result.output, /docs\/adr\/ADR-002\.md[\s\S]*Undefined identifier: ADR-002/, result.output);
  assert.doesNotMatch(result.output, /Undefined identifier: ADR-001|Undefined identifier: S1\b/);
  assert.doesNotMatch(result.output, /Duplicate definition|missing-file|missing-heading/);
});

test('AGENTS.md size check stays quiet at 14085 bytes and warns at 14086 bytes', t => {
  const prefix = '# AGENTS.md\n\n';
  const atLimit = prefix + 'a'.repeat(14085 - Buffer.byteLength(prefix, 'utf8'));
  const overLimit = atLimit + 'b';
  assert.equal(Buffer.byteLength(atLimit, 'utf8'), 14085);
  assert.equal(Buffer.byteLength(overLimit, 'utf8'), 14086);

  const ok = fixture(t, {'AGENTS.md': atLimit}).run();
  assert.equal(ok.status, 0, ok.output);
  assert.doesNotMatch(ok.output, /agents-size|exceeding the 14085-byte limit/);

  const warn = fixture(t, {'AGENTS.md': overLimit}).run();
  assert.equal(warn.status, 0, warn.output);
  assert.match(warn.output, /AGENTS\.md is 14086 bytes, exceeding the 14085-byte limit/);
  assert.match(warn.output, /Documentation scan completed/);
});

test('ordered-list-numbering stays quiet for contiguous lists and comment-separated runs', t => {
  const {run} = fixture(t, {
    'README.md': `# Readme

## Contiguous

1. First
2. Second
3. Third

## Separated

1. One
2. Two

<!-- -->

4. Four

<!-- -->

11. Eleven
12. Twelve
13. Thirteen
`,
  });
  const result = run();
  assert.equal(result.status, 0, result.output);
  assert.doesNotMatch(result.output, /ordered-list-numbering|Ordered list item is numbered/);
});

test('ordered-list-numbering reports skipped numbers with rule and fix pointers', t => {
  const {run} = fixture(t, {'README.md': '# Readme\n\n1. First\n2. Second\n4. Fourth\n'});
  const result = run();
  assert.equal(result.status, 0, result.output);
  assert.match(result.output, /Ordered list item is numbered 4 in source but renders as 3/, result.output);
  assert.match(result.output, /check-docs: rule ordered-list-numbering: docs\/engineering\/documentation-checks\.md "Contract"/, result.output);
  assert.match(result.output, /check-docs: fix ordered-list-numbering: start a new list with an HTML comment \(<!-- -->\) before a skipped item number, or renumber items sequentially/, result.output);
});

test('ordered-list-numbering checks ) delimiters and ignores unordered lists', t => {
  const {run} = fixture(t, {'README.md': '# Readme\n\n1) First\n3) Third\n\n- Alpha\n* Beta\n'});
  const result = run();
  assert.equal(result.status, 0, result.output);
  assert.match(result.output, /Ordered list item is numbered 3 in source but renders as 2/, result.output);
  assert.equal((result.output.match(/Ordered list item is numbered/g) ?? []).length, 1, result.output);
});

const gitCommitEnv = {
  GIT_AUTHOR_NAME: 'Fixture',
  GIT_AUTHOR_EMAIL: 'fixture@example.invalid',
  GIT_COMMITTER_NAME: 'Fixture',
  GIT_COMMITTER_EMAIL: 'fixture@example.invalid',
  GIT_AUTHOR_DATE: '2026-01-01T00:00:00Z',
  GIT_COMMITTER_DATE: '2026-01-01T00:00:00Z',
  GIT_CONFIG_GLOBAL: '/dev/null',
  GIT_CONFIG_NOSYSTEM: '1',
};

function commitFiles(cwd, files) {
  const names = Object.keys(files);
  for (const [path, content] of Object.entries(files)) {
    mkdirSync(dirname(join(cwd, path)), {recursive: true});
    writeFileSync(join(cwd, path), content);
  }
  const env = {...process.env, ...gitCommitEnv};
  if (names.length > 0) execFileSync('git', ['add', '--', ...names], {cwd, env});
  execFileSync('git', ['commit', '--quiet', '--no-verify', '--allow-empty', '-m', 'fixture'], {cwd, env});
  return execFileSync('git', ['rev-parse', 'HEAD'], {cwd, env, encoding: 'utf8'}).trim();
}

test('plan mode passes on clean committed blob even when linked AGENTS.md exceeds limit', t => {
  const prefix = '# AGENTS.md\n\n';
  const oversizedAgents = prefix + 'a'.repeat(14086 - Buffer.byteLength(prefix, 'utf8'));
  assert.equal(Buffer.byteLength(oversizedAgents, 'utf8'), 14086);
  const f = fixture(t, {
    'AGENTS.md': oversizedAgents,
    'docs/guide.md': '# Guide\n\n## Target\n\nTarget text.\n',
  });
  const baseSha = commitFiles(f.cwd, {});
  const env = {...process.env, ...gitCommitEnv};
  execFileSync('git', ['checkout', '--quiet', '-b', 'plan-branch'], {cwd: f.cwd, env});
  const planSha = commitFiles(f.cwd, {
    'items/1/plan-test.md': '# Plan\n\nSee [guide](../../docs/guide.md#target), [agents](../../AGENTS.md), and ADR-001.\n',
  });
  execFileSync('git', ['checkout', '--quiet', baseSha], {cwd: f.cwd, env});

  const result = f.run('--frail', '--plan', 'items/1/plan-test.md', '--plan-rev', planSha);
  assert.equal(result.status, 0, result.output);
  assert.equal(result.stderr, '');
  assert.ok(
    result.stdout.includes(`Documentation scan completed for items/1/plan-test.md at ${planSha}.`),
    result.output,
  );
  assert.doesNotMatch(result.output, /agents-size|exceeding the 14085-byte limit/);
});

test('plan mode --frail fails on punctuation, broken local/heading links, undefined ids, and bad ordered list', t => {
  const f = fixture(t, {
    'docs/guide.md': '# Guide\n\n## Target\n\nTarget text.\n',
  });
  const baseSha = commitFiles(f.cwd, {});
  const env = {...process.env, ...gitCommitEnv};
  const cases = [
    {
      name: 'punctuation',
      content: '# Plan\n\nUse \u201cx\u201d.\n',
      ruleId: 'punctuation',
      detail: 'Use ASCII punctuation in prose',
    },
    {
      name: 'missing-file',
      content: '# Plan\n\nSee [bad](../../missing.md).\n',
      ruleId: 'missing-file',
      detail: '(missing-file)',
    },
    {
      name: 'missing-heading-in-file',
      content: '# Plan\n\nSee [bad](../../docs/guide.md#absent).\n',
      ruleId: 'missing-heading-in-file',
      detail: '(missing-heading-in-file)',
    },
    {
      name: 'undefined-id',
      content: '# Plan\n\nSee ADR-999 and S999.\n',
      ruleId: 'undefined-id',
      detail: 'Undefined identifier: ADR-999',
    },
    {
      name: 'ordered-list-numbering',
      content: '# Plan\n\n1. a\n3. b\n',
      ruleId: 'ordered-list-numbering',
      detail: 'Ordered list item is numbered 3 in source but renders as 2',
    },
  ];
  for (const tc of cases) {
    execFileSync('git', ['checkout', '--quiet', '--detach', baseSha], {cwd: f.cwd, env});
    const sha = commitFiles(f.cwd, {'items/1/plan-bad.md': tc.content});
    const result = f.run('--frail', '--plan', 'items/1/plan-bad.md', '--plan-rev', sha);
    assert.equal(result.status, 1, `${tc.name}: ${result.output}`);
    assert.ok(result.stdout.includes('items/1/plan-bad.md:'), `${tc.name}: ${result.stdout}`);
    assert.ok(result.stdout.includes(tc.detail), `${tc.name}: ${result.stdout}`);
    assert.ok(result.stdout.includes(`check-docs: rule ${tc.ruleId}:`), `${tc.name}: ${result.stdout}`);
    assert.ok(result.stdout.includes(`check-docs: fix ${tc.ruleId}:`), `${tc.name}: ${result.stdout}`);
  }

  // Without --frail, warning-only plan mode still exits 0.
  execFileSync('git', ['checkout', '--quiet', '--detach', baseSha], {cwd: f.cwd, env});
  const warnSha = commitFiles(f.cwd, {'items/1/plan-warn.md': '# Plan\n\nUse \u201cx\u201d.\n'});
  const nonFrail = f.run('--plan', 'items/1/plan-warn.md', '--plan-rev', warnSha);
  assert.equal(nonFrail.status, 0, nonFrail.output);
  assert.ok(nonFrail.stdout.includes(`Documentation scan completed for items/1/plan-warn.md at ${warnSha}.`));
});

test('plan mode validates CLI flags, commit, blob, and UTF-8; default mode unchanged', t => {
  const f = fixture(t, {
    'README.md': '# Readme\n\nUse \u201cquotes\u201d.\n',
    'items/1/good.md': '# Good\n',
  });
  const sha = commitFiles(f.cwd, {'items/1/bad.md': Buffer.from([0xff, 0xfe, 0x80])});

  const invalidCalls = [
    ['--plan', 'items/1/good.md'],
    ['--plan-rev', sha],
    ['--frail'],
    ['--unknown'],
    ['--plan', 'items/1/good.md', '--plan', 'items/1/good.md', '--plan-rev', sha],
    ['--plan', 'items/1/good.md', '--plan-rev', sha, '--plan-rev', sha],
    ['--frail', '--frail', '--plan', 'items/1/good.md', '--plan-rev', sha],
    ['--plan'],
    ['--plan', 'items/1/good.md', '--plan-rev'],
    ['--plan', '../escape.md', '--plan-rev', sha],
    ['--plan', '/abs.md', '--plan-rev', sha],
    ['--plan', 'items/1/not-md.txt', '--plan-rev', sha],
    ['--plan', 'items/1/missing.md', '--plan-rev', sha],
    ['--plan', 'items/1/good.md', '--plan-rev', 'no-such-commit'],
    ['--plan', 'items/1/bad.md', '--plan-rev', sha],
  ];
  for (const args of invalidCalls) {
    const result = f.run(...args);
    assert.equal(result.status, 2, `${args.join(' ')}: ${result.output}`);
    assert.ok(result.stderr.startsWith('check-docs: error: '), `${args.join(' ')}: ${result.stderr}`);
    assert.equal(result.stderr.trim().split('\n').length, 1, `${args.join(' ')}: ${result.stderr}`);
  }

  // Default zero-arg mode still exits 0 on warnings.
  const defaultResult = f.run();
  assert.equal(defaultResult.status, 0, defaultResult.output);
  assert.match(defaultResult.output, /Documentation scan completed\. Warnings are advisory/);
});
