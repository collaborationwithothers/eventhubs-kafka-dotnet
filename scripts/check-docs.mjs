import {execFileSync} from 'node:child_process';
import {readFileSync} from 'node:fs';
import {dirname, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {remark} from 'remark';
import {engine} from 'unified-engine';
import {VFile} from 'vfile';
import {rulePointers} from './docs-rules.mjs';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const lock = JSON.parse(readFileSync(resolve(root, 'skills-lock.json'), 'utf8'));
const excluded = Object.keys(lock.skills).flatMap(name =>
  [`.agents/skills/${name}/`, `.claude/skills/${name}/`]);
const rawEvidence = /^docs\/operations\/evidence\/(?:[^/]+\/)*raw\//;
const files = execFileSync('git', ['ls-files', '-z'], {cwd: root, encoding: 'utf8'})
  .split('\0').filter(path => /\.md$/i.test(path)
    && !excluded.some(prefix => path.startsWith(prefix))
    && !rawEvidence.test(path));
if (files.length === 0) throw new Error('No tracked Markdown files found');

const reportFileOrder = (a, b) => String(a.path || '').localeCompare(String(b.path || ''));
const fatalScore = value => value ? 0 : value === false ? 1 : 2;
const reportOrder = (a, b) => (a.line || 0) - (b.line || 0) || (a.column || 0) - (b.column || 0)
  || fatalScore(a.fatal) - fatalScore(b.fatal)
  || ['source', 'ruleId', 'reason'].reduce((order, field) =>
    order || String(a[field] || '').localeCompare(String(b[field] || '')), 0);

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
  for (const id of ids) {
    if (!Object.hasOwn(rulePointers, id)) continue;
    const [path, heading, qualifier, fix] = rulePointers[id];
    console.log(`check-docs: rule ${id}: ${path} "${heading}"${qualifier ? ` ${qualifier}` : ''}`);
    console.log(`check-docs: fix ${id}: ${fix}`);
  }
  if (code === 0) console.log('Documentation scan completed. Warnings are advisory; external URLs were not checked.');
});
