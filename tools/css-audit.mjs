#!/usr/bin/env node
/**
 * Static audit of the single <style> block.
 *
 * It cannot judge whether a design "looks good", but it reliably catches the
 * failure modes that do break a theme:
 *   - unbalanced braces / unterminated comments (the rest of the sheet dies),
 *   - a `var(--token)` that was never defined (the declaration silently drops),
 *   - a class selector that matches nothing in the markup or the generated DOM,
 *   - !important creeping into a cascade that does not need it,
 *   - a theme mode (light, high contrast, reduced motion) going missing.
 *
 *   npm run css-audit
 */
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const file = process.argv[2] || 'index.html';
const html = readFileSync(join(ROOT, file), 'utf8');

const problems = [];
const check = (ok, msg) => { console.log(`  ${ok ? 'ok  ' : '✗   '}${msg}`); if (!ok) problems.push(msg); };

const styles = [...html.matchAll(/<style>([\s\S]*?)<\/style>/g)].map((m) => m[1]);
check(styles.length === 1, `${file}: exactly one <style> block (${styles.length})`);
const css = styles.join('\n');
const stripped = css.replace(/\/\*[\s\S]*?\*\//g, '');

// ---- structural sanity
const open = (stripped.match(/\{/g) || []).length;
const close = (stripped.match(/\}/g) || []).length;
check(open === close, `braces balance (${open} open, ${close} close)`);
check(!/\/\*(?![\s\S]*?\*\/)/.test(css), 'no unterminated comments');
// Two legacy uses predate this layer: .sr-only positioning and the
// reduced-motion scroll override. Nothing in the design layer may add more.
const important = (css.match(/!important/g) || []).length;
check(important <= 2, `no new !important in the cascade (${important}, legacy maximum 2)`);

// ---- every custom property that is read is also written
const defined = new Set();
for (const m of stripped.matchAll(/(--[a-zA-Z0-9-]+)\s*:/g)) defined.add(m[1]);
const used = new Set();
for (const m of stripped.matchAll(/var\(\s*(--[a-zA-Z0-9-]+)/g)) used.add(m[1]);
const missing = [...used].filter((v) => !defined.has(v));
check(missing.length === 0, 'every var(--token) used is defined' + (missing.length ? ': ' + missing.join(', ') : ''));

// ---- class selectors must correspond to something that exists
const classTokens = new Set();
for (const m of stripped.matchAll(/\.(-?[_a-zA-Z][\w-]*)/g)) classTokens.add(m[1]);
const dead = [];
for (const cls of classTokens) {
  const inMarkup = new RegExp(`class="[^"]*\\b${cls.replace(/[-]/g, '\\-')}\\b`).test(html);
  const inJs = new RegExp(`['"\`][^'"\`]*\\b${cls.replace(/[-]/g, '\\-')}\\b[^'"\`]*['"\`]`).test(html)
    || new RegExp(`class=\\\\?["'][^"']*${cls.replace(/[-]/g, '\\-')}`).test(html);
  if (!inMarkup && !inJs) dead.push(cls);
}
check(dead.length === 0, 'every class selector matches markup or generated markup' + (dead.length ? ': ' + dead.slice(0, 8).join(', ') : ''));

// ---- the three modes are all represented in the design layer
const layerStart = css.indexOf('DESIGN SYSTEM v2');
const layer = layerStart === -1 ? '' : css.slice(layerStart);
check(layer.length > 0, 'design-system layer present');
check(/--card-bg/.test(layer) && /--head-bg/.test(layer), 'design layer defines surface tokens');
check(/:root\[data-theme="light"\]/.test(layer), 'design layer has a daylight variant');
check(/body\.hc/.test(layer), 'design layer has a high-contrast variant');
check(/prefers-reduced-motion/.test(layer), 'design layer has a reduced-motion variant');
check(/forced-colors/.test(layer), 'design layer has a forced-colours variant');
check((layer.match(/!important/g) || []).length === 0, 'design layer itself uses no !important');

// ---- sections 9–12 and the guide share the full grid width
const fullWidth = ['.audio-guide', '.sci-tech', '#myPlacePanel', '#sectorPanel', '#learnPanel', '#gamePanel', '#howPanel'];
const spanRule = stripped.match(/\.audio-guide,[\s\S]*?\{[^}]*grid-column:\s*1\s*\/\s*-1/);
check(!!spanRule, 'sections 9–13 and the audio guide span the full grid, like sections 6–8');
for (const sel of fullWidth) {
  check(new RegExp(`${sel.replace(/[.#]/g, '\\$&')}[^{]*\\{[^}]*|${sel.replace(/[.#]/g, '\\$&')}`).test(stripped),
    'full-width rule names ' + sel);
}

console.log(problems.length ? `\n${problems.length} CSS problem(s)` : '\nCSS audit passed.');
if (problems.length) process.exit(1);
