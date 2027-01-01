import {execFileSync, spawnSync} from 'node:child_process';
import {readFileSync} from 'node:fs';
import {dirname, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {remark} from 'remark';
import {engine} from 'unified-engine';
import {VFile} from 'vfile';
import {rulePointers} from './docs-rules.mjs';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const reportFileOrder = (a, b) => String(a.path || '').localeCompare(String(b.path || ''));
const fatalScore = value => value ? 0 : value === false ? 1 : 2;
const reportOrder = (a, b) => (a.line || 0) - (b.line || 0) || (a.column || 0) - (b.column || 0)
  || fatalScore(a.fatal) - fatalScore(b.fatal)
  || ['source', 'ruleId', 'reason'].reduce((order, field) =>
    order || String(a[field] || '').localeCompare(String(b[field] || '')), 0);

function failError(message) {
  const clean = String(message).replace(/[\r\n]+/g, ' ').trim();
  console.error(`check-docs: error: ${clean}`);
  process.exitCode = 2;
}

function emitPointers(ids) {
  for (const id of ids) {
    if (!Object.hasOwn(rulePointers, id)) continue;
    const [path, heading, qualifier, fix] = rulePointers[id];
    console.log(`check-docs: rule ${id}: ${path} "${heading}"${qualifier ? ` ${qualifier}` : ''}`);
    console.log(`check-docs: fix ${id}: ${fix}`);
  }
}

function isValidPlanPath(planPath) {
  if (!planPath || planPath.includes('\0')) return false;
  if (planPath.startsWith('/') || planPath.endsWith('/')) return false;
  if (planPath.includes('//') || planPath.includes('\\')) return false;
  if (!/\.md$/i.test(planPath)) return false;
  const segments = planPath.split('/');
  if (segments.some(segment => segment === '.' || segment === '..')) return false;
  return true;
}

function parseArgs(argv) {
  if (argv.length === 0) return {mode: 'repo'};
  let planPath = null;
  let planRev = null;
  let frail = false;
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === '--plan') {
      if (planPath !== null) throw new Error('duplicate flag: --plan');
      if (i + 1 >= argv.length) throw new Error('missing value for --plan');
      planPath = argv[++i];
    } else if (arg === '--plan-rev') {
      if (planRev !== null) throw new Error('duplicate flag: --plan-rev');
      if (i + 1 >= argv.length) throw new Error('missing value for --plan-rev');
      planRev = argv[++i];
    } else if (arg === '--frail') {
      if (frail) throw new Error('duplicate flag: --frail');
      frail = true;
    } else {
      throw new Error(`unknown argument: ${arg}`);
    }
  }
  if (planPath === null) {
    if (planRev !== null) throw new Error('--plan-rev requires --plan');
    if (frail) throw new Error('--frail requires --plan');
    throw new Error('missing required flag: --plan');
  }
  if (planRev === null) throw new Error('--plan requires --plan-rev');
  if (!planRev || planRev.includes('\0')) throw new Error('invalid --plan-rev value');
  if (!isValidPlanPath(planPath)) throw new Error(`invalid plan path: ${planPath}`);
  return {mode: 'plan', planPath, planRev, frail};
}

function runGit(args) {
  const result = spawnSync('git', args, {cwd: root, maxBuffer: 64 * 1024 * 1024});
  if (result.error) throw new Error(`git ${args[0]} failed: ${result.error.message}`);
  return result;
}

function readPlanBlob(planPath, planRev) {
  const revResult = runGit(['rev-parse', '--verify', '--quiet', '--end-of-options', `${planRev}^{commit}`]);
  if (revResult.status !== 0) throw new Error(`--plan-rev does not name a commit: ${planRev}`);
  const commit = revResult.stdout.toString('ascii').trim();
  const spec = `${commit}:${planPath}`;
  const typeResult = runGit(['cat-file', '-t', spec]);
  if (typeResult.status !== 0 || typeResult.stdout.toString('ascii').trim() !== 'blob') {
    throw new Error(`${planPath} is not a blob at ${commit}`);
  }
  const showResult = runGit(['show', spec]);
  if (showResult.status !== 0) throw new Error(`cannot read ${planPath} at ${commit}`);
  let planText;
  try {
    planText = new TextDecoder('utf-8', {fatal: true}).decode(showResult.stdout);
  } catch {
    throw new Error(`${planPath} at ${commit} is not valid UTF-8`);
  }
  return {commit, planText};
}

function runRepoScan() {
  const lock = JSON.parse(readFileSync(resolve(root, 'skills-lock.json'), 'utf8'));
  const excluded = Object.keys(lock.skills).flatMap(name =>
    [`.agents/skills/${name}/`, `.claude/skills/${name}/`]);
  const rawEvidence = /^docs\/operations\/evidence\/(?:[^/]+\/)*raw\//;
  const files = execFileSync('git', ['ls-files', '-z'], {cwd: root, encoding: 'utf8'})
    .split('\0').filter(path => /\.md$/i.test(path)
      && !excluded.some(prefix => path.startsWith(prefix))
      && !rawEvidence.test(path));
  if (files.length === 0) throw new Error('No tracked Markdown files found');

  engine({
    processor: remark, cwd: root,
    files: files.map(path => new VFile({cwd: root, path: resolve(root, path)})),
    rcPath: resolve(root, '.remarkrc.mjs'),
    detectConfig: false, detectIgnore: false,
    out: false, output: false, frail: false,
  }, (error, code, context) => {
    if (error) throw error;
    process.exitCode = code;
    // One rule and fix pair per distinct rule id, in the order the report shows the
    // findings. The reporter re-sorts the engine's files by path (vfile-sort 4.0.0
    // compareFile) and each file's messages (compareMessage), so both are sorted
    // the same way here rather than taken in engine or rule order.
    const ids = new Set([...context.files].sort(reportFileOrder).flatMap(file =>
      [...file.messages].sort(reportOrder).map(message => message.ruleId)));
    emitPointers(ids);
    if (code === 0) console.log('Documentation scan completed. Warnings are advisory; external URLs were not checked.');
  });
}

function runPlanScan({planPath, planRev, frail}) {
  let commit;
  let planText;
  try {
    ({commit, planText} = readPlanBlob(planPath, planRev));
  } catch (error) {
    failError(error.message);
    return;
  }

  const targetFullPath = resolve(root, planPath);
  engine({
    processor: remark, cwd: root,
    files: [new VFile({cwd: root, path: targetFullPath, value: planText})],
    rcPath: resolve(root, '.remarkrc.mjs'),
    detectConfig: false, detectIgnore: false,
    out: false, output: false, frail: false, silent: true,
  }, (error, _code, context) => {
    if (error) {
      failError(error.message || String(error));
      return;
    }
    const target = context.files.find(file => resolve(root, file.path) === targetFullPath);
    if (!target) {
      failError(`target file missing from scan results: ${planPath}`);
      return;
    }
    const messages = [...target.messages].sort(reportOrder);
    for (const msg of messages) {
      const line = msg.line || 0;
      const column = msg.column || 0;
      const severity = msg.fatal ? 'error' : 'warning';
      const rule = msg.ruleId || msg.source || 'remark';
      console.log(`${planPath}:${line}:${column} ${severity} ${msg.reason} (${rule})`);
    }
    const ids = new Set(messages.map(message => message.ruleId));
    emitPointers(ids);
    const hasFatal = messages.some(message => Boolean(message.fatal));
    if (hasFatal || (frail && messages.length > 0)) {
      process.exitCode = 1;
      return;
    }
    process.exitCode = 0;
    console.log(`Documentation scan completed for ${planPath} at ${commit}.`);
  });
}

let parsed;
try {
  parsed = parseArgs(process.argv.slice(2));
} catch (error) {
  failError(error.message);
  process.exit(2);
}

if (parsed.mode === 'repo') {
  runRepoScan();
} else {
  runPlanScan(parsed);
}
