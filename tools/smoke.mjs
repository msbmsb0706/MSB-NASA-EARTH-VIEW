#!/usr/bin/env node
/**
 * End-to-end smoke test for the relay + static server. No dependencies.
 *
 *   node tools/smoke.mjs
 *
 * Starts server/relay.mjs in offline mode (no upstream network), then checks
 * that the page is served, that the health endpoint answers, and that the
 * Server-Sent Events stream really emits hello + snapshot. This is the part of
 * "real time" that is easiest to break and hardest to notice.
 */
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const PORT = 8791;
const BASE = `http://127.0.0.1:${PORT}`;
const problems = [];
const check = (ok, msg) => { console.log(`  ${ok ? 'ok  ' : '✗   '}${msg}`); if (!ok) problems.push(msg); };

const child = spawn(process.execPath, [join(ROOT, 'server', 'relay.mjs')], {
  env: { ...process.env, PORT: String(PORT), HOST: '127.0.0.1', RELAY_OFFLINE: '1' },
  stdio: ['ignore', 'pipe', 'pipe']
});
let serverLog = '';
child.stdout.on('data', (d) => { serverLog += d; });
child.stderr.on('data', (d) => { serverLog += d; });

const waitFor = async (fn, ms = 5000) => {
  const started = Date.now();
  while (Date.now() - started < ms) {
    try { if (await fn()) return true; } catch (e) { /* retry */ }
    await new Promise((r) => setTimeout(r, 100));
  }
  return false;
};

function finish(code) {
  child.kill('SIGTERM');
  if (problems.length) {
    console.error(`\n${problems.length} smoke failure(s)`);
    console.error(serverLog.trim().split('\n').slice(-15).join('\n'));
    process.exit(code || 1);
  }
  console.log('\nSmoke test passed.');
  process.exit(0);
}

try {
  const up = await waitFor(async () => (await fetch(`${BASE}/api/health`)).ok);
  check(up, 'relay starts and answers /api/health');
  if (!up) finish();

  const health = await (await fetch(`${BASE}/api/health`)).json();
  check(health.ok === true, 'health reports ok');
  check(health.offline === true, 'offline mode is honoured (no upstream calls in tests)');
  check(typeof health.clients === 'number', 'health reports client count');

  const page = await fetch(`${BASE}/`);
  const html = await page.text();
  check(page.status === 200, 'index.html is served at /');
  check(/text\/html/.test(page.headers.get('content-type') || ''), 'index.html has an HTML content type');
  check(html.includes('MSB NASA EARTH VIEW') || html.includes('MSB Earth View'), 'served page is the app');

  const traversal = await fetch(`${BASE}/../../etc/passwd`);
  check(traversal.status === 403 || traversal.status === 404, 'path traversal is refused');

  const missing = await fetch(`${BASE}/does-not-exist.html`);
  check(missing.status === 404, 'missing files return 404');

  // ---- SSE
  const ctrl = new AbortController();
  const res = await fetch(`${BASE}/api/stream`, { signal: ctrl.signal, headers: { accept: 'text/event-stream' } });
  check(res.status === 200, 'SSE endpoint answers 200');
  check(/text\/event-stream/.test(res.headers.get('content-type') || ''), 'SSE endpoint uses text/event-stream');

  let body = '';
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  const deadline = Date.now() + 4000;
  while (Date.now() < deadline) {
    const { value, done } = await reader.read();
    if (done) break;
    body += decoder.decode(value, { stream: true });
    if (body.includes('event: hello') && body.includes('event: snapshot')) break;
  }
  ctrl.abort();
  check(body.includes('event: hello'), 'SSE sends a hello frame');
  check(body.includes('event: snapshot'), 'SSE sends a snapshot frame');
  check(body.includes('retry:'), 'SSE sets a reconnect delay');
  // Parse frames properly: event name line followed by its data line.
  const frames = body.split('\n\n').map((chunk) => {
    const event = (chunk.match(/^event: (.+)$/m) || [])[1];
    const data = (chunk.match(/^data: (.+)$/m) || [])[1];
    let parsed = null;
    try { parsed = data ? JSON.parse(data) : null; } catch (e) { /* ignore */ }
    return { event, data, parsed };
  });
  const snap = frames.find((f) => f.event === 'snapshot' && f.parsed);
  let snapOk = false;
  try {
    snapOk = ['usgs', 'eonet', 'swpc', 'iss'].every((k) => snap && snap.parsed.sources[k]);
  } catch (err) { /* reported below */ }
  check(snapOk, 'snapshot lists every data source');
  const hello = frames.find((f) => f.event === 'hello' && f.parsed);
  check(!!hello && Array.isArray(hello.parsed.sources), 'hello advertises the source list');

  // ---- api/state mirrors the snapshot
  const st = await (await fetch(`${BASE}/api/state`)).json();
  check(!!st.sources && !!st.sources.usgs, 'api/state returns the cached sources');

  finish(problems.length ? 1 : 0);
} catch (err) {
  problems.push('unexpected error: ' + (err && err.message));
  finish(1);
}
