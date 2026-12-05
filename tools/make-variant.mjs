#!/usr/bin/env node
/**
 * Builds the neutral variant from the single source of truth.
 *
 *   node tools/make-variant.mjs
 *
 * The app is one self-contained file, and the brand is a single attribute plus a
 * meta tag, so the "different build" is a two-line transformation rather than a
 * fork. index.html is always the InnoData entry; neutral.html is generated here
 * and should not be edited by hand. Re-run this after any change to index.html.
 */
import { readFile, writeFile } from 'node:fs/promises';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const SRC = join(ROOT, 'index.html');
const OUT = join(ROOT, 'neutral.html');

const html = await readFile(SRC, 'utf8');

const replacements = [
  ['<html lang="en" data-brand="innodata">', '<html lang="en" data-brand="neutral">'],
  ['<meta name="msb-brand" content="innodata" />', '<meta name="msb-brand" content="neutral" />']
];

let out = html;
for (const [from, to] of replacements) {
  if (!out.includes(from)) {
    console.error(`make-variant: could not find in index.html:\n  ${from}`);
    process.exit(1);
  }
  out = out.replace(from, to);
}

const banner = `<!-- GENERATED FILE — do not edit.
     Built from index.html by tools/make-variant.mjs (neutral brand variant).
     Edit index.html and re-run "npm run build". -->\n`;
out = out.replace('<!DOCTYPE html>', '<!DOCTYPE html>\n' + banner);

await writeFile(OUT, out);
console.log(`wrote neutral.html (${(out.length / 1024).toFixed(0)} kB) from index.html (${(html.length / 1024).toFixed(0)} kB)`);
