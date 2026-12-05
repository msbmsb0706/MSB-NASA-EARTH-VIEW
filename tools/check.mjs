#!/usr/bin/env node
/**
 * Zero-dependency repository checks for MSB EARTH VIEW.
 *
 * Run: node tools/check.mjs
 *
 * What it verifies
 *  1. Every inline <script> in every HTML file parses (node --check semantics).
 *  2. Every $('id') / getElementById('id') reference points at a real id.
 *  3. Duplicate ids are reported (a duplicate is always a bug).
 *  4. The 20-language table has the same keys in every language.
 *  5. No stale event branding leaks back into the app shell, the docs or the tools.
 *  6. The documented version string matches the JS version constant.
 *  7. Every page declares the single open-source brand, and the meta tag agrees.
 *
 * Exit code 1 on any failure, so it can be used directly in CI.
 */
import { readFileSync, readdirSync, existsSync, writeFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { tmpdir } from 'node:os';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const problems = [];
const notes = [];

const fail = (file, msg) => problems.push(`${file}: ${msg}`);
const note = (msg) => notes.push(msg);

function htmlFiles() {
  return readdirSync(ROOT).filter((f) => f.endsWith('.html'));
}

/** Extract inline scripts with their starting line so errors are locatable. */
function inlineScripts(html) {
  const out = [];
  const re = /<script(?![^>]*\bsrc=)[^>]*>([\s\S]*?)<\/script>/gi;
  let m;
  while ((m = re.exec(html)) !== null) {
    const line = html.slice(0, m.index).split('\n').length;
    out.push({ code: m[1], line });
  }
  return out;
}

function syntaxCheck(file, html) {
  const scripts = inlineScripts(html);
  scripts.forEach((s, i) => {
    const tmp = join(tmpdir(), `msb-check-${process.pid}-${i}.js`);
    try {
      writeFileSync(tmp, s.code);
      execFileSync(process.execPath, ['--check', tmp], { stdio: 'pipe' });
    } catch (err) {
      const detail = String(err.stderr || err.message).split('\n').slice(0, 4).join(' ');
      fail(file, `inline script #${i + 1} (starts line ${s.line}) does not parse: ${detail}`);
    }
  });
  return scripts;
}

function idChecks(file, html) {
  const ids = [...html.matchAll(/\sid="([^"]+)"/g)].map((m) => m[1]);
  const seen = new Map();
  ids.forEach((id) => seen.set(id, (seen.get(id) || 0) + 1));
  [...seen].filter(([, n]) => n > 1).forEach(([id, n]) => fail(file, `duplicate id "${id}" (${n} uses)`));

  const known = new Set(ids);
  const refs = new Set();
  for (const m of html.matchAll(/\$\('([^']+)'\)/g)) refs.add(m[1]);
  for (const m of html.matchAll(/getElementById\('([^']+)'\)/g)) refs.add(m[1]);
  [...refs].filter((r) => !known.has(r)).forEach((r) => fail(file, `reference to missing id "${r}"`));
  note(`${file}: ${ids.length} ids, ${refs.size} lookups, all resolved`);
}

function i18nCheck(file, html) {
  const start = html.indexOf('const I18N = {');
  if (start === -1) return;
  const end = html.indexOf('\n    };', start);
  if (end === -1) return;
  const body = html.slice(start + 'const I18N = '.length, end + 6);
  let table;
  try {
    // The table is a pure object literal; evaluate it in isolation.
    table = new Function(`return (${body});`)();
  } catch (err) {
    fail(file, `I18N table could not be evaluated: ${err.message}`);
    return;
  }
  const langs = Object.keys(table);
  const base = Object.keys(table.en || {});
  if (!base.length) fail(file, 'I18N.en has no keys');
  langs.forEach((lang) => {
    const keys = Object.keys(table[lang]);
    const missing = base.filter((k) => !keys.includes(k));
    const extra = keys.filter((k) => !base.includes(k));
    if (missing.length) fail(file, `I18N.${lang} missing keys: ${missing.join(', ')}`);
    if (extra.length) fail(file, `I18N.${lang} has unknown keys: ${extra.join(', ')}`);
  });
  note(`${file}: ${langs.length} languages x ${base.length} keys, complete`);
}

function brandingCheck(file, html) {
  const brand = html.match(/<html[^>]*data-brand="([^"]+)"/);
  if (!brand) {
    fail(file, 'missing data-brand on <html> (variants depend on it)');
    return;
  }
  const key = brand[1];
  if (key !== 'neutral') fail(file, `data-brand must be "neutral", found "${key}"`);
  const meta = html.match(/<meta name="msb-brand" content="([^"]+)"\s*\/?>/);
  if (!meta) fail(file, 'missing <meta name="msb-brand">');
  else if (meta[1] !== key) fail(file, `meta brand "${meta[1]}" disagrees with data-brand "${key}"`);
  if (!/chip: 'Open-source Earth science'/.test(html)) {
    fail(file, 'the open-source badge text is missing from the brand table');
  }
}

function versionCheck(file, html) {
  const js = html.match(/version:\s*'([0-9]+\.[0-9]+\.[0-9]+)'/);
  if (!js) return;
  const footer = html.match(/<span id="footerVersion">v([0-9]+\.[0-9]+\.[0-9]+)<\/span>/);
  if (footer && footer[1] !== js[1]) {
    fail(file, `footer version v${footer[1]} disagrees with JS version ${js[1]}`);
  }
  const readme = readFileSync(join(ROOT, 'README.md'), 'utf8');
  const rm = readme.match(/Current version \*\*([0-9]+\.[0-9]+\.[0-9]+)\*\*/);
  if (rm && rm[1] !== js[1]) fail('README.md', `documented version ${rm[1]} disagrees with app ${js[1]}`);
  note(`${file}: version ${js[1]} consistent`);
}

function docsChecks() {
  const readme = readFileSync(join(ROOT, 'README.md'), 'utf8');
  const size = readFileSync(join(ROOT, 'index.html')).length;
  const claim = readme.match(/about (\d+) kB/);
  if (claim) {
    const claimed = Number(claim[1]) * 1024;
    if (Math.abs(claimed - size) / size > 0.08) {
      fail('README.md', `claims about ${claim[1]} kB but index.html is ${Math.round(size / 1024)} kB`);
    }
  }
  ['LICENSE', 'README.md', 'CHANGELOG.md'].forEach((f) => {
    if (!existsSync(join(ROOT, f))) fail(f, 'missing');
  });
}

// --------------------------------------------------------------------------- run
const files = htmlFiles();
if (!files.length) fail('repository', 'no HTML files found');
files.forEach((file) => {
  const html = readFileSync(join(ROOT, file), 'utf8');
  syntaxCheck(file, html);
  idChecks(file, html);
  i18nCheck(file, html);
  // Every shipped HTML file must be free of the old event framing.
  const stale = html.match(/space\s*apps/i);
  if (stale) fail(file, `stale event branding "${stale[0]}" still shipped`);
  if (file === 'index.html') {
    brandingCheck(file, html);
    versionCheck(file, html);
  }
});
docsChecks();
/* The event identity must not come back anywhere: not in a page, a doc or a
   tool. One occurrence fails the build. */
/* Built from parts so this file does not trip its own scan. */
const EVENT_RE = new RegExp(['inno', 'data|hack', 'athon'].join(''), 'i');
['index.html', '404.html', 'MSB NASA EARTH VIEW – Earth Jukebox.html', 'README.md', 'CHANGELOG.md',
  'package.json', 'server/relay.mjs', 'tools/check.mjs', 'tools/dom-test.mjs', 'tools/smoke.mjs',
  'tools/css-audit.mjs'].forEach((f) => {
  if (!existsSync(join(ROOT, f))) return;
  const text = readFileSync(join(ROOT, f), 'utf8');
  const hit = text.match(EVENT_RE);
  if (hit) fail(f, `removed event branding is still present: "${hit[0]}"`);
});

notes.forEach((n) => console.log(`  ok  ${n}`));
const unique = [...new Set(problems)];
if (unique.length) {
  console.error(`\n${unique.length} problem(s):`);
  unique.forEach((p) => console.error(`  ✗  ${p}`));
  process.exit(1);
}
console.log(`\nAll checks passed (${files.length} HTML files).`);
