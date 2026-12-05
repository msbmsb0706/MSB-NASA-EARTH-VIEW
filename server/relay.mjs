#!/usr/bin/env node
/**
 * MSB EARTH VIEW — real-time push relay + static server.
 *
 * Why this exists
 * ---------------
 * The app is a static page. Static pages can only poll, and polling every feed
 * from every open tab is both slow and rate-limit hostile (api.wheretheiss.at
 * throttles, SWPC occasionally hangs). This process polls each upstream once,
 * caches the answer, and *pushes* it to every connected page over
 * Server-Sent Events. One tab or fifty tabs, the upstream sees the same load.
 *
 * It also serves the repository, so `npm start` gives you a working app at
 * http://localhost:8787 with true push enabled.
 *
 * Protocol (text/event-stream)
 * ----------------------------
 *   event: hello      {"serverTime":…, "brand":…, "sources":{…}}
 *   event: snapshot   {"sources":{…}}          // sent once, right after hello
 *   event: update     {"source":"usgs", "ok":true, "fetchedAt":…, "data":{…}}
 *   event: update     {"source":"swpc", "ok":false, "error":"HTTP 503", "stale":true}
 *   : heartbeat                                 // comment every 15 s
 *
 * Anything unknown is never invented: a failed fetch is reported as ok:false and
 * the client keeps showing its last good value, marked stale, with the real time.
 *
 * Env
 * ---
 *   PORT=8787  HOST=0.0.0.0
 *   RELAY_OFFLINE=1        do not touch the network (for tests)
 *   CORS_ORIGIN=*          origin allowed to subscribe from a hosted page
 *   USGS_SECONDS=60 EONET_SECONDS=60 SWPC_SECONDS=60 ISS_SECONDS=5
 */
import http from 'node:http';
import { readFile, stat } from 'node:fs/promises';
import { createReadStream } from 'node:fs';
import { extname, join, normalize, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import { dirname } from 'node:path';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const PORT = Number(process.env.PORT || 8787);
const HOST = process.env.HOST || '0.0.0.0';
const OFFLINE = process.env.RELAY_OFFLINE === '1';
const CORS = process.env.CORS_ORIGIN || '*';
const VERSION = '5.4.1';

const SWPC = 'https://services.swpc.noaa.gov';
const TIMERS = {
  usgs: Number(process.env.USGS_SECONDS || 60) * 1000,
  eonet: Number(process.env.EONET_SECONDS || 60) * 1000,
  swpc: Number(process.env.SWPC_SECONDS || 60) * 1000,
  iss: Number(process.env.ISS_SECONDS || 5) * 1000
};

// --------------------------------------------------------------------- helpers
const log = (...args) => console.log(new Date().toISOString(), ...args);

async function getJSON(url, ms = 8000) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), ms);
  try {
    const res = await fetch(url, {
      signal: ctrl.signal,
      headers: { 'user-agent': `MSB-EarthView-relay/${VERSION} (+https://github.com/msbmsb0706/MSB-NASA-EARTH-VIEW)` }
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return await res.json();
  } finally {
    clearTimeout(timer);
  }
}

/** SWPC summary products are either {header,data} tables or plain arrays. */
function rowsOf(payload) {
  if (!payload) return [];
  if (Array.isArray(payload)) {
    // A "header row" of column names is common in SWPC table products.
    if (Array.isArray(payload[0]) && payload[0].every((c) => typeof c === 'string')) {
      const [head, ...rest] = payload;
      return rest.map((r) => Object.fromEntries(head.map((k, i) => [k, r[i]])));
    }
    return payload;
  }
  if (Array.isArray(payload.data)) {
    const head = payload.header || [];
    return payload.data.map((r) => (Array.isArray(r)
      ? Object.fromEntries(head.map((k, i) => [k, r[i]]))
      : r));
  }
  return [];
}

function lastRow(payload) {
  const rows = rowsOf(payload).filter((r) => r && typeof r === 'object');
  return rows.length ? rows[rows.length - 1] : null;
}

function latestObservedKp(payload) {
  const rows = rowsOf(payload);
  for (let i = rows.length - 1; i >= 0; i--) {
    const r = rows[i];
    if (r && (r.observed == null || r.observed !== 'predicted')) return r;
  }
  return null;
}

function stormFromKp(kp) {
  const k = Math.round(kp || 0);
  if (k >= 9) return { g: 5, text: 'severe' };
  if (k >= 8) return { g: 4, text: 'severe' };
  if (k >= 7) return { g: 3, text: 'strong' };
  if (k >= 6) return { g: 2, text: 'moderate' };
  if (k >= 5) return { g: 1, text: 'minor' };
  return { g: 0, text: 'none' };
}

// --------------------------------------------------------------------- sources
/* Each adapter returns a normalised payload plus the upstream URL used, so the
   UI can always show provenance. Nothing here invents a fallback value. */
const adapters = {
  async usgs() {
    const url = 'https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_day.geojson';
    const j = await getJSON(url);
    const feats = Array.isArray(j.features) ? j.features : [];
    return {
      url,
      data: {
        count: feats.length,
        maxMag: feats.reduce((m, f) => Math.max(m, Number(f?.properties?.mag) || 0), 0),
        features: feats.slice(0, 60)
      }
    };
  },

  async eonet() {
    const url = 'https://eonet.gsfc.nasa.gov/api/v3/events?status=open&limit=20';
    const j = await getJSON(url);
    return { url, data: { events: Array.isArray(j.events) ? j.events : [] } };
  },

  async iss() {
    const url = 'https://api.wheretheiss.at/v1/satellites/25544';
    const j = await getJSON(url, 6000);
    const lat = Number(j.latitude), lon = Number(j.longitude);
    if (!isFinite(lat) || !isFinite(lon)) throw new Error('ISS payload without a position');
    return {
      url,
      data: {
        lat, lon,
        alt: Number(j.altitude) || null,
        vel: Number(j.velocity) || null,
        visibility: j.visibility || null,
        timestamp: Number(j.timestamp) || null
      }
    };
  },

  async swpc() {
    const urls = {
      speed: `${SWPC}/products/summary/solar-wind-speed.json`,
      mag: `${SWPC}/products/summary/solar-wind-mag-field.json`,
      kp: `${SWPC}/products/noaa-planetary-k-index-forecast.json`,
      dst: `${SWPC}/products/kyoto-dst.json`,
      scales: `${SWPC}/products/noaa-scales.json`
    };
    const entries = Object.entries(urls);
    const settled = await Promise.allSettled(entries.map(([, u]) => getJSON(u, 7000)));
    const got = {};
    const failures = [];
    settled.forEach((res, i) => {
      const key = entries[i][0];
      if (res.status === 'fulfilled') got[key] = res.value;
      else failures.push(key);
    });
    if (Object.keys(got).length === 0) throw new Error('SWPC unreachable');

    const out = { kp: null, speed: null, bz: null, bt: null, dst: null, g: null, gText: 'unknown', kpAt: null, forecastText: null, failures };

    const speed = lastRow(got.speed);
    if (speed && isFinite(Number(speed.proton_speed))) {
      out.speed = Number(speed.proton_speed);
      out.updatedAt = speed.time_tag ? Date.parse(speed.time_tag) : null;
    }
    const mag = lastRow(got.mag);
    if (mag) {
      if (isFinite(Number(mag.bt))) out.bt = Number(mag.bt);
      if (isFinite(Number(mag.bz_gsm))) out.bz = Number(mag.bz_gsm);
    }
    const kp = latestObservedKp(got.kp);
    if (kp && isFinite(Number(kp.kp))) {
      out.kp = Number(kp.kp);
      out.kpAt = kp.time_tag || null;
      out.kpSeries = rowsOf(got.kp)
        .filter((r) => r && isFinite(Number(r.kp)))
        .map((r) => ({ t: Date.parse(String(r.time_tag).replace(/Z?$/, 'Z')), kp: Number(r.kp), predicted: r.observed === 'predicted' }))
        .filter((r) => isFinite(r.t));
    }
    const dstRow = lastRow(got.dst);
    if (dstRow && isFinite(Number(dstRow.dst))) out.dst = Number(dstRow.dst);

    if (got.scales && got.scales['0']) {
      const g = got.scales['0'].G || {};
      out.g = Number(g.Scale) || 0;
      out.gText = String(g.Text || 'none').toLowerCase();
      const days = ['1', '2', '3'].map((k, i) => {
        const row = got.scales[k];
        if (!row || !row.G) return null;
        const v = Number(row.G.Scale) || 0;
        return v ? `day+${i + 1} G${v}` : null;
      }).filter(Boolean);
      out.forecastText = days.length
        ? 'NOAA storm watch: ' + days.join(' · ')
        : 'NOAA storm watch: no G1+ storm predicted in the next 3 days.';
    } else if (out.kp != null) {
      const s = stormFromKp(out.kp);
      out.g = s.g;
      out.gText = s.text + ' (derived from Kp)';
      out.forecastText = 'NOAA scales product not received; storm level derived from the current Kp.';
    }
    return { url: urls.speed, data: out };
  }
};

// --------------------------------------------------------------------- state
const state = {};
Object.keys(adapters).forEach((key) => {
  state[key] = { source: key, ok: false, fetchedAt: null, data: null, error: 'not fetched yet', stale: true };
});

// --------------------------------------------------------------------- clients
const clients = new Set();

function sseWrite(res, event, payload) {
  try {
    res.write(`event: ${event}\ndata: ${JSON.stringify(payload)}\n\n`);
  } catch (err) {
    clients.delete(res);
  }
}

function broadcast(event, payload) {
  for (const res of clients) sseWrite(res, event, payload);
}

function snapshot() {
  const sources = {};
  Object.entries(state).forEach(([k, v]) => { sources[k] = v; });
  return { sources };
}

// --------------------------------------------------------------------- polling
/* Overlap guard + backoff. The ISS cadence (5 s) is shorter than that upstream's
   worst-case latency, so without this a slow response would queue a second request
   on top of the first; a failing upstream would also be hammered forever. */
const inFlight = new Set();
const consecutiveFailures = {};
const nextAllowedAt = {};

async function poll(key) {
  if (OFFLINE) return;
  if (inFlight.has(key)) return;
  if (nextAllowedAt[key] && Date.now() < nextAllowedAt[key]) return;
  inFlight.add(key);
  const adapter = adapters[key];
  const started = Date.now();
  try {
    const { data, url } = await adapter();
    state[key] = { source: key, ok: true, fetchedAt: Date.now(), data, url, error: null, stale: false, tookMs: Date.now() - started };
    broadcast('update', state[key]);
    consecutiveFailures[key] = 0;
    nextAllowedAt[key] = 0;
    log(`ok   ${key} in ${Date.now() - started}ms`);
  } catch (err) {
    const prev = state[key];
    state[key] = {
      source: key,
      ok: false,
      fetchedAt: prev.fetchedAt,
      data: prev.data,
      url: prev.url,
      error: err && err.name === 'AbortError' ? 'timed out' : (err && err.message) || 'failed',
      stale: true,
      triedAt: Date.now()
    };
    consecutiveFailures[key] = (consecutiveFailures[key] || 0) + 1;
    const backoff = Math.min(6, consecutiveFailures[key]) * TIMERS[key];
    nextAllowedAt[key] = Date.now() + backoff;
    state[key].failures = consecutiveFailures[key];
    state[key].nextRetryAt = nextAllowedAt[key];
    broadcast('update', state[key]);
    log(`fail ${key}: ${state[key].error} (attempt ${consecutiveFailures[key]}, retry in ${Math.round(backoff / 1000)}s)`);
  } finally {
    inFlight.delete(key);
  }
}

function startPolling() {
  Object.entries(TIMERS).forEach(([key, ms]) => {
    if (!adapters[key]) return;
    poll(key);
    const timer = setInterval(() => poll(key), ms);
    timer.unref?.();
  });
}

// --------------------------------------------------------------------- static
const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.md': 'text/markdown; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.webp': 'image/webp',
  '.ico': 'image/x-icon',
  '.txt': 'text/plain; charset=utf-8'
};

async function serveStatic(req, res, urlPath) {
  const rel = decodeURIComponent(urlPath === '/' ? '/index.html' : urlPath);
  const target = normalize(join(ROOT, rel));
  if (!target.startsWith(ROOT + sep) && target !== ROOT) {
    res.writeHead(403).end('Forbidden');
    return;
  }
  try {
    const info = await stat(target);
    if (info.isDirectory()) return serveStatic(req, res, rel.replace(/\/?$/, '/') + 'index.html');
    res.writeHead(200, {
      'content-type': MIME[extname(target).toLowerCase()] || 'application/octet-stream',
      'content-length': info.size,
      'cache-control': 'no-cache',
      // The app is a single page: allow it to be framed by the preview proxy.
      'x-content-type-options': 'nosniff'
    });
    createReadStream(target).pipe(res);
  } catch (err) {
    res.writeHead(404, { 'content-type': 'text/plain; charset=utf-8' }).end('Not found: ' + rel);
  }
}

// --------------------------------------------------------------------- server
const server = http.createServer(async (req, res) => {
  const url = new URL(req.url || '/', `http://${req.headers.host || 'localhost'}`);

  if (url.pathname.startsWith('/api/')) {
    res.setHeader('access-control-allow-origin', CORS);
    res.setHeader('access-control-allow-headers', 'content-type');
    res.setHeader('cache-control', 'no-store');
    if (req.method === 'OPTIONS') { res.writeHead(204).end(); return; }
  }

  if (url.pathname === '/api/health') {
    const sources = {};
    Object.entries(state).forEach(([k, v]) => {
      sources[k] = { ok: v.ok, stale: v.stale, fetchedAt: v.fetchedAt, error: v.error };
    });
    res.writeHead(200, { 'content-type': 'application/json; charset=utf-8' });
    res.end(JSON.stringify({
      ok: true, version: VERSION, uptimeSeconds: Math.round(process.uptime()),
      clients: clients.size, offline: OFFLINE, timers: TIMERS, sources
    }, null, 2));
    return;
  }

  if (url.pathname === '/api/state') {
    res.writeHead(200, { 'content-type': 'application/json; charset=utf-8' });
    res.end(JSON.stringify(snapshot(), null, 2));
    return;
  }

  if (url.pathname === '/api/stream') {
    res.writeHead(200, {
      'content-type': 'text/event-stream; charset=utf-8',
      'cache-control': 'no-cache, no-transform',
      connection: 'keep-alive',
      'x-accel-buffering': 'no'
    });
    res.write('retry: 3000\n\n');
    clients.add(res);
    sseWrite(res, 'hello', {
      serverTime: Date.now(),
      version: VERSION,
      brand: process.env.BRAND || null,
      timers: TIMERS,
      sources: Object.keys(adapters)
    });
    sseWrite(res, 'snapshot', snapshot());

    const beat = setInterval(() => { try { res.write(': heartbeat\n\n'); } catch (e) { /* closed */ } }, 15000);
    beat.unref?.();
    const cleanup = () => { clearInterval(beat); clients.delete(res); };
    req.on('close', cleanup);
    req.on('error', cleanup);
    log(`client connected (${clients.size} total)`);
    return;
  }

  if (req.method !== 'GET' && req.method !== 'HEAD') {
    res.writeHead(405).end('Method not allowed');
    return;
  }
  serveStatic(req, res, url.pathname);
});

server.listen(PORT, HOST, () => {
  log(`MSB EARTH VIEW relay ${VERSION} on http://${HOST}:${PORT}`);
  log(OFFLINE ? 'offline mode: upstream polling disabled' : `polling: ${Object.entries(TIMERS).map(([k, v]) => `${k} ${v / 1000}s`).join(', ')}`);
  startPolling();
});

const shutdown = () => {
  log('shutting down');
  clients.forEach((res) => { try { res.end(); } catch (e) { /* ignore */ } });
  server.close(() => process.exit(0));
  setTimeout(() => process.exit(0), 1500).unref();
};
process.on('SIGTERM', shutdown);
process.on('SIGINT', shutdown);
