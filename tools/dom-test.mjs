#!/usr/bin/env node
/**
 * Boots the real page in a DOM (jsdom) and exercises it. This catches the class
 * of bug that syntax checks cannot: a missing function, a null element lookup in
 * a code path that only runs at startup, an exception in a panel's init, a chat
 * reply that throws.
 *
 *   npm run dom-test        (requires: npm install --no-save jsdom)
 *
 * Network is disabled on purpose: every panel must degrade to its
 * "unavailable" state without throwing, which is exactly the offline behaviour
 * the README promises.
 */
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
let JSDOM;
try {
  ({ JSDOM } = await import('jsdom'));
} catch (err) {
  console.error('jsdom is not installed. Run: npm install --no-save jsdom');
  process.exit(2);
}

const problems = [];
const check = (ok, msg) => { console.log(`  ${ok ? 'ok  ' : '✗   '}${msg}`); if (!ok) problems.push(msg); };

const html = readFileSync(join(ROOT, 'index.html'), 'utf8');

/* Shared environment shims: no network, no real canvas, a scriptable EventSource. */
function shims(window) {
  {
    // No network in tests: every fetch fails fast, like a blocked/offline client.
    window.fetch = () => Promise.reject(new Error('offline in test'));
    window.matchMedia = window.matchMedia || (() => ({ matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} }));
    /* jsdom has no canvas. Provide a permissive 2D stub so the drawing code runs
       (its geometry does not matter here, only that nothing throws), and let
       WebGL fail so the documented flat-canvas fallback is exercised. */
    const gradient = { addColorStop() {} };
    const make2d = () => new Proxy({ canvas: null }, {
      get(target, prop) {
        if (prop in target) return target[prop];
        if (prop === 'getImageData') return (x, y, w, h) => ({ data: new Uint8ClampedArray(Math.max(1, w * h * 4)), width: w, height: h });
        if (prop === 'createImageData') return (w, h) => ({ data: new Uint8ClampedArray(Math.max(1, w * h * 4)), width: w, height: h });
        if (prop === 'createRadialGradient' || prop === 'createLinearGradient') return () => gradient;
        if (prop === 'createPattern') return () => null;
        if (prop === 'measureText') return () => ({ width: 12 });
        if (prop === 'isPointInPath') return () => false;
        if (prop === 'getLineDash') return () => [];
        if (typeof prop === 'string') return () => {};
        return undefined;
      },
      set(target, prop, value) { target[prop] = value; return true; }
    });
    window.HTMLCanvasElement.prototype.getContext = (kind) => (kind === '2d' ? make2d() : null);
    /* A stand-in for EventSource: records the URL and lets the test push frames,
       so the real-time path is exercised end to end without a socket. */
    window.__es = { instances: [] };
    window.EventSource = class FakeEventSource {
      constructor(url) {
        this.url = url;
        this.closed = false;
        this.listeners = {};
        window.__es.instances.push(this);
        window.__es.last = this;
      }
      addEventListener(type, fn) { (this.listeners[type] = this.listeners[type] || []).push(fn); }
      close() { this.closed = true; }
      emit(type, payload) { (this.listeners[type] || []).forEach((fn) => fn({ data: JSON.stringify(payload) })); }
    };
    window.HTMLCanvasElement.prototype.captureStream = () => null;
    /* Consent is a precondition for any network use, so the main run stores an
       acceptance exactly as a visitor would. A separate run below checks the
       blocked state when no decision has been made. */
    try {
      window.localStorage.setItem('msb.consent.v1', JSON.stringify({ decision: 'accept', at: new Date().toISOString(), version: 1 }));
    } catch (err) { /* storage disabled */ }
    /* jsdom has no speech engine. A recording stand-in lets the test assert the
       language and voice the app *requests* — which is exactly the bug being
       fixed (labels translated, voice stayed English). */
    window.__spoken = [];
    window.SpeechSynthesisUtterance = class FakeUtterance {
      constructor(text) { this.text = text; this.lang = ''; this.voice = null; this.rate = 1; this.pitch = 1; }
    };
    /* The list is mutable so the test can reproduce the real Chrome sequence:
       getVoices() is empty until `voiceschanged` fires. */
    window.__voices = [
      { name: 'Alex', lang: 'en-US', default: true, localService: true },
      { name: 'Google தமிழ்', lang: 'ta-IN', default: false, localService: false },
      { name: 'Lekha', lang: 'hi-IN', default: false, localService: true }
    ];
    window.__voiceHandlers = [];
    window.__deliverVoices = () => {
      window.__voices = [
        { name: 'Alex', lang: 'en-US', default: true, localService: true },
        { name: 'Google தமிழ்', lang: 'ta-IN', default: false, localService: false },
        { name: 'Lekha', lang: 'hi-IN', default: false, localService: true }
      ];
      window.__voiceHandlers.forEach((fn) => fn({ type: 'voiceschanged' }));
    };
    window.speechSynthesis = {
      getVoices: () => window.__voices.slice(),
      speak(u) {
        window.__spoken.push(u);
        if (window.__silentEngine) return;   // accepts the text, never speaks
        if (u.onstart) u.onstart();
        Promise.resolve().then(() => { if (u.onend) u.onend(); });
      },
      cancel() {}, pause() {}, resume() {},
      addEventListener(type, fn) { if (type === 'voiceschanged') window.__voiceHandlers.push(fn); },
      removeEventListener() {}
    };
    /* Wake Lock and the share sheet, both recorded. */
    window.__wake = { requests: 0, releases: 0, on: false };
    window.navigator.wakeLock = {
      request() {
        window.__wake.requests += 1;
        window.__wake.on = true;
        return Promise.resolve({ release() { window.__wake.releases += 1; window.__wake.on = false; return Promise.resolve(); }, addEventListener() {} });
      }
    };
    window.__shared = [];
    window.navigator.share = (data) => { window.__shared.push(data); return Promise.resolve(); };

    /* Downloads: an <a download> click is recorded instead of navigating. */
    window.__downloads = [];
    const origAnchorClick = window.HTMLAnchorElement.prototype.click;
    window.HTMLAnchorElement.prototype.click = function click() {
      if (this.hasAttribute && this.hasAttribute('download')) {
        window.__downloads.push(this.getAttribute('download'));
        return undefined;
      }
      return origAnchorClick.apply(this, arguments);
    };
    window.URL.createObjectURL = () => 'blob:msb-test';
    window.URL.revokeObjectURL = () => {};
    window.scrollTo = () => {};
    window.HTMLElement.prototype.scrollIntoView = () => {};
  }
}

const dom = new JSDOM(html, {
  url: 'https://example.test/',
  runScripts: 'dangerously',
  pretendToBeVisual: true,
  beforeParse: shims
});

const errors = [];
dom.window.addEventListener('error', (e) => errors.push(String(e.error || e.message)));
dom.window.addEventListener('unhandledrejection', (e) => errors.push('unhandled rejection: ' + String(e.reason)));
const origError = dom.window.console.error;
dom.window.console.error = (...args) => { errors.push(args.map(String).join(' ')); origError(...args); };

const wait = (ms) => new Promise((r) => setTimeout(r, ms));

await wait(600);

const win = dom.window;
const doc = win.document;

check(!!win.MSB_EARTH_VIEW, 'diagnostics hook exists');
if (win.MSB_EARTH_VIEW) {
  check(win.MSB_EARTH_VIEW.version === '5.8.0', 'version reported as 5.7.0');
  check(win.MSB_EARTH_VIEW.isBooted() === true, 'app boots (isBooted)');
  check(win.MSB_EARTH_VIEW.brand === 'neutral', 'brand is the open-source identity: ' + win.MSB_EARTH_VIEW.brand);
}

// --- new panel wiring
check(!!doc.getElementById('sciTechPanel'), 'section 9 panel is present');
check(!!doc.getElementById('chatLog'), 'chat log exists');
check(!!win.SciTech, 'assistant module is exposed');

// --- no invented data in the initial DOM
const gaugeText = ['rtValQuake', 'rtValEonet', 'rtValSpace', 'rtValAir'].map((id) => (doc.getElementById(id) || {}).textContent || '');
check(gaugeText.every((t) => t.trim() === '—'), 'gauges start empty, not with plausible numbers (' + JSON.stringify(gaugeText) + ')');
check(!/Live · EONET/.test(doc.getElementById('rtEventStream').textContent), 'no seeded "Live · EONET" events');
check(/—|idle/.test(doc.getElementById('rtStatRate').textContent), 'throughput is not a random number at boot');
check(doc.getElementById('footerVersion').textContent === 'v5.8.0', 'footer version matches the constant');

// --- offline assistant answers, with real reads and no network
const ask = async (q) => {
  win.SciTech.ask(q);
  const started = Date.now();
  let last = '';
  while (Date.now() - started < 6000) {
    await wait(60);
    const bubbles = [...doc.querySelectorAll('#chatLog .msg.bot .body')];
    const text = bubbles.length ? (bubbles[bubbles.length - 1].dataset.raw || bubbles[bubbles.length - 1].textContent || '') : '';
    if (text && text === last && text.length > 40 && !bubbles[bubbles.length - 1].classList.contains('typing')) return text;
    last = text;
  }
  return last;
};

const kpAnswer = await ask('What is Kp right now?');
check(/Kp is a 0–9 index/.test(kpAnswer), 'knowledge base answers the Kp question');
check(/unavailable|will not quote/.test(kpAnswer), 'the answer admits the reading is missing instead of inventing one');

const unknown = await ask('Who won the 1998 world cup?');
check(/outside the knowledge base/.test(unknown), 'out-of-scope questions are refused honestly');

const honesty = await ask('Why is a value unavailable?');
check(/invented|placeholder|never a guess/i.test(honesty), 'honesty topic is answered');

// --- settings UI does not leak a key into the DOM
const keyInput = doc.getElementById('chatKey');
keyInput.value = 'sk-test-should-not-appear';
doc.getElementById('chatSaveKey').click();
check(doc.getElementById('chatKey').value === '', 'key field is cleared after saving');
check(!doc.body.innerHTML.includes('sk-test-should-not-appear'), 'key is never written into the page');
check(/Key loaded in memory/.test(doc.getElementById('chatKeyStatus').textContent), 'key status says memory-only when Remember is unticked');
doc.getElementById('chatClearKey').click();
check(/No key loaded/.test(doc.getElementById('chatKeyStatus').textContent), 'Forget clears the key');

// --- transport badge is honest when no relay exists
check(/POLL|STALE|PUSH/.test(doc.getElementById('rtTransport').textContent), 'transport badge has a real value: ' + doc.getElementById('rtTransport').textContent);
const push = win.MSB_EARTH_VIEW.push ? win.MSB_EARTH_VIEW.push() : null;
check(!push || ['POLL', 'STALE', 'PUSH'].includes(push.transport), 'push status reports a known transport');

// --- context object for grounding
const ctx = win.MSB_EARTH_VIEW.context();
check(!!ctx && ctx.app && 'spaceWeather' in ctx, 'context object exists for grounding');
check(ctx.transport !== 'PUSH' || push.transport === 'PUSH', 'context transport mirrors the badge');

// --- real-time push: a frame from the relay must land in the UI
const es = win.__es && win.__es.last;
check(!!es, 'page opens the push stream on load (' + (es ? es.url : 'none') + ')');
if (es) {
  check(/\/api\/stream$/.test(es.url), 'stream URL points at the relay endpoint');
  es.emit('hello', { serverTime: Date.now(), version: '5.4.0', sources: ['usgs', 'eonet', 'iss', 'swpc'] });
  es.emit('snapshot', { sources: {
    usgs: { source: 'usgs', ok: true, fetchedAt: Date.now(), stale: false, data: { features: [
      { id: 'q1', properties: { mag: 6.4, place: 'Test Trench', time: Date.now(), url: 'https://earthquake.usgs.gov/' }, geometry: { coordinates: [100, -10, 30] } },
      { id: 'q2', properties: { mag: 4.1, place: 'Test Ridge', time: Date.now() }, geometry: { coordinates: [50, 20, 12] } }
    ] } }
  } });
  await wait(120);
  check(doc.getElementById('rtTransport').textContent === 'PUSH', 'badge switches to PUSH on a pushed frame');
  check(/M6\.4/.test(doc.getElementById('rtValQuake').textContent), 'pushed USGS data reaches the gauge (' + doc.getElementById('rtValQuake').textContent + ')');
  check(win.MSB_EARTH_VIEW.state.pushSources.usgs === true, 'pushed source stops being polled');
  es.emit('update', { source: 'eonet', ok: false, stale: true, error: 'timeout', fetchedAt: Date.now() - 5000 });
  await wait(60);
  check(/STALE|PUSH/.test(doc.getElementById('rtTransport').textContent), 'a failed upstream degrades the badge instead of inventing data');
}

// --- privacy gate: terms accepted shows a live, stored decision
check(!!win.msbConsent, 'consent module is exposed');
check(win.msbConsent.live() === true, 'stored agreement is honoured');
check(win.msbConsent.read().decision === 'accept', 'consent record is stored with a decision');

// --- language switch must also set the document language
const select = doc.getElementById('langSelect');
select.value = 'ta';
select.dispatchEvent(new win.Event('change', { bubbles: true }));
await wait(120);
check(doc.documentElement.lang === 'ta', 'document lang follows the interface language (got "' + doc.documentElement.lang + '")');

// --- wave 2: sections 10-12 exist and degrade honestly
check(!!doc.getElementById('myPlacePanel') && !!doc.getElementById('learnPanel') && !!doc.getElementById('gamePanel'),
  'sections 10, 11 and 12 are present');
check(doc.querySelectorAll('#learnGrid .learn-card').length === 9, 'nine lessons rendered (' + doc.querySelectorAll('#learnGrid .learn-card').length + ')');

// My Place: a typed fix must print six decimals and admit that the lookups failed
win.MyPlace.setPosition(13.08268, 80.270718, { at: Date.now(), source: 'typed coordinates' });
await wait(200);
check(/13\.082680/.test(doc.getElementById('placeLatOut').textContent), 'typed latitude is shown to six decimals');
check(/80\.270718/.test(doc.getElementById('placeLonOut').textContent), 'typed longitude is shown to six decimals');
check(/unavailable/.test(doc.getElementById('placeAqi').textContent), 'a failed air-quality lookup says unavailable, not a number');
check(/2026-/.test(doc.getElementById('placeSunSub').textContent) || /computed/.test(doc.getElementById('placeSunSub').textContent),
  'the computed sun value carries its own timestamp');
check(/km/.test(doc.getElementById('placeEquator').textContent), 'equator distance is computed from the fix');

// The assistant must answer location questions with the exact fix and the time of each value
const placeAnswer = await ask('What is the air quality near me?');
check(/13\.082680/.test(placeAnswer) && /80\.270718/.test(placeAnswer), 'location answer quotes the fix to six decimals (' + placeAnswer.slice(0, 160) + ')');
check(/taken at|retrieved at|observed at/.test(placeAnswer), 'location answer timestamps its values');
check(/unavailable/i.test(placeAnswer), 'a blocked lookup is reported as unavailable, not filled in');
check(JSON.stringify(win.MSB_EARTH_VIEW.context().place || {}).includes('13.08'), 'the JSON context carries the place for grounding');

// Game: a round has five questions with four options, and answering scores
win.msbGame.start(1);
await wait(50);
check(doc.querySelectorAll('#gameOpts .game-opt').length === 4, 'each question offers four options');
check(/Question 1 of 5/.test(doc.getElementById('gameQ').textContent), 'round starts at question 1 of 5');
doc.querySelector('#gameOpts .game-opt').click();
await wait(50);
check(/correct|not quite/i.test(doc.getElementById('gameFeedback').textContent), 'answering gives an explained verdict');
check(doc.querySelectorAll('#gameOpts .game-opt.correct').length === 1, 'the right option is marked after answering');
check(!doc.getElementById('gameNext').hidden, 'next button appears after answering');

// Speech: jsdom has no engine, so the test installs a recording one (above).
// What matters here is that the module reports what it actually has.
check(!!win.msbVoice && win.msbVoice.supported === true, 'the voice module detects the engine it is given');
check(win.msbVoice.hasVoiceFor('en-US') === true, 'voice availability is answered per language');
const micBtn = doc.getElementById('micBtn');
check(!micBtn || micBtn.disabled === true, 'microphone button is disabled when there is no recogniser');
let tourThrew = false;
let tourErr = '';
try {
  if (win.msbTour) { win.msbTour.start(); win.msbTour.end(); }
} catch (err) { tourThrew = true; tourErr = String(err && err.message || err); }
check(!tourThrew, 'the tour starts and stops without a speech engine' + (tourErr ? ': ' + tourErr : ''));
let speakThrew = false;
try {
  if (win.msbSpeech) { win.msbSpeech.say('A test sentence that must not throw.'); win.msbVoice.stop(); }
} catch (err) { speakThrew = true; }
check(!speakThrew, 'asking to speak without a speech engine does not throw');
check(doc.getElementById('learnGrid').textContent.length > 500, 'lesson text is really in the DOM, not speech-only');

// --- section nav: every link resolves, and it opens and closes
check(!!doc.getElementById('navToggle') && !!doc.getElementById('sectionNav'), 'section nav exists');
check(win.getComputedStyle(doc.getElementById('sectionNav')).display === 'none',
  'the drawer is closed at boot, not merely marked hidden');
const navLinks = [...doc.querySelectorAll('#navList .nav-link')];
check(navLinks.length === 14, 'the nav lists all 14 destinations (' + navLinks.length + ')');
check(navLinks.every((a) => !!doc.getElementById(a.getAttribute('data-target'))),
  'every nav link points at a real element');
doc.getElementById('navToggle').click();
check(doc.getElementById('sectionNav').hidden === false, 'the section list opens');
check(win.getComputedStyle(doc.getElementById('sectionNav')).display !== 'none', 'the open drawer is actually displayed');
check(doc.getElementById('navToggle').getAttribute('aria-expanded') === 'true', 'the toggle reports its state');
doc.dispatchEvent(new win.KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
check(doc.getElementById('sectionNav').hidden === true, 'Escape closes the section list');
check(win.getComputedStyle(doc.getElementById('sectionNav')).display === 'none', 'the closed drawer is not displayed');
check(doc.getElementById('navToggle').getAttribute('aria-expanded') === 'false', 'the toggle resets its state');

// --- sectors: seven cards, and honest "unavailable" without a network
check(doc.querySelectorAll('#sectorGrid .sector-card').length === 7, 'seven sector cards');
check(doc.querySelectorAll('#sectorGrid .sector-row .v').length === 21, '21 timestamped sector values');
win.msbSectors.refresh();
await wait(400);
check(/unavailable/.test(doc.getElementById('sec_agriGdd').textContent),
  'sector values read unavailable when the service cannot be reached (' + doc.getElementById('sec_agriGdd').textContent + ')');
check(/unavailable/.test(doc.getElementById('sec_waterEt0').textContent), 'a failed weather call marks every dependent card');
check(/Open-Meteo did not answer/.test(doc.getElementById('sec_agriGddAt').textContent), 'the card says why it is empty');
check(/None of the four|did not answer/i.test(doc.getElementById('sectorStatus').textContent), 'the panel explains the failure');

// --- v5.5.0: comfortable text, an honest offline banner, a transcript you can keep
{
  const btn = doc.getElementById('textBtn');
  check(!!btn, 'the header offers a text-size control');
  const steps = [];
  for (let i = 0; i < 3; i += 1) {
    btn.click();
    steps.push(doc.documentElement.getAttribute('data-text') || 'normal');
  }
  check(steps.join(',') === 'large,xlarge,normal', 'it cycles three steps and returns to normal (' + steps.join(' → ') + ')');
  btn.click();
  check(doc.documentElement.getAttribute('data-text') === 'large', 'the chosen step is applied to the page');
  check(btn.getAttribute('aria-pressed') === 'true', 'the button reports its pressed state');
  check(/large/.test(btn.getAttribute('aria-label')), 'and says which step it is on (' + btn.getAttribute('aria-label') + ')');
  check(win.localStorage.getItem('msb-text-size') === 'large', 'the choice is remembered on the device');
  btn.click(); btn.click();
  check(doc.documentElement.getAttribute('data-text') === null, 'and it can be put back');

  const banner = doc.getElementById('netBanner');
  check(!!banner, 'there is a connection banner');
  check(banner.hidden === true, 'it stays hidden while the device is online');
  Object.defineProperty(win.navigator, 'onLine', { value: false, configurable: true });
  win.dispatchEvent(new win.Event('offline'));
  check(banner.hidden === false, 'it appears when the device goes offline');
  check(/keeps the time|Offline/i.test(banner.textContent), 'and says that values keep their timestamps');
  Object.defineProperty(win.navigator, 'onLine', { value: true, configurable: true });
  win.dispatchEvent(new win.Event('online'));
  check(banner.hidden === true, 'and it goes away when the connection returns');

  const saveBtn = doc.getElementById('readSaveBtn');
  check(!!saveBtn, 'the reader offers a saved copy of its transcript');
  win.msbReader.read();
  await wait(120);
  const before = (win.__downloads || []).length;
  const text = win.msbReader.save();
  check((win.__downloads || []).length === before + 1, 'pressing save downloads one file');
  check(/msb-transcript-\d{4}-\d{2}-\d{2}\.txt/.test(win.__downloads[win.__downloads.length - 1] || ''),
    'the file is dated (' + win.__downloads[win.__downloads.length - 1] + ')');
  check(/MSB Earth View/.test(text) && /Language:/.test(text), 'the file names the version and the language');
  check(/nothing here was invented/i.test(text), 'and states that everything in it was on screen');
  check(text.length > 100, 'the file actually contains the transcript (' + text.length + ' chars)');

  /* The screen is held awake exactly as long as something is being spoken. */
  const wakeBefore = win.__wake.requests;
  win.__spoken.length = 0;
  win.msbVoice.speak('A sentence that keeps the screen awake while it plays.', { interrupt: true });
  await wait(200);
  check(win.__wake.requests > wakeBefore, 'the screen is held awake while it speaks (' + (win.__wake.requests - wakeBefore) + ' request)');
  check(win.__wake.on === false, 'and released as soon as the last sentence ends');
  win.__silentEngine = true;     // a silent engine never ends on its own
  win.msbVoice.speak('Hold the lock while this never starts.', { interrupt: true });
  await wait(120);
  win.msbVoice.stop();
  await wait(40);
  check(win.__wake.on === false && win.__wake.releases >= 1, 'and released the moment it stops');
  const afterStop = win.__spoken.length;
  await wait(1700);
  check(win.__spoken.length === afterStop, 'stop() also cancels the swallowed-utterance retry, so it cannot speak later');
  win.__silentEngine = false;

  /* Sharing is an explicit action and carries a deep link to this section. */
  {
    const shareBtn = doc.getElementById('readShareBtn');
    check(!!shareBtn, 'the reader can hand a section to another app');
    const before = win.__shared.length;
    const result = win.msbReader.share();
    check(win.__shared.length === before + 1, 'pressing share opens the share sheet once');
    const payload = win.__shared[win.__shared.length - 1] || {};
    check(/MSB Earth View/.test(payload.title || ''), 'the payload names the app');
    check(/#[A-Za-z]+$/.test(payload.url || ''), 'and deep-links to the section (' + payload.url + ')');
    check(result.via === 'share', 'the report says which route was used');
  }

  const help = doc.getElementById('helpDialog').textContent;
  check(/Read the section you are on aloud/.test(help), 'the keyboard help lists the reader shortcut');
  check(/three-step\s+text size/.test(help), 'and the new display controls');
}

// --- the chosen language is the spoken language (the reported bug)
{
  const select = doc.getElementById('langSelect');
  const change = (code) => { select.value = code; select.dispatchEvent(new win.Event('change', { bubbles: true })); };
  const lastUtterance = () => win.__spoken[win.__spoken.length - 1];

  /* Chrome reports no voices until `voiceschanged`; a miss must never be cached. */
  win.__voices.length = 0;
  win.msbVoice.setLang();
  win.__spoken.length = 0;
  win.msbVoice.speak('Nothing installed yet.', { lang: 'ta-IN', interrupt: true });
  await wait(200);
  check(!(lastUtterance() || {}).voice, 'no voice is invented before the browser lists them');
  win.__deliverVoices();
  await wait(30);
  win.__spoken.length = 0;
  win.msbVoice.speak('The list arrived late.', { lang: 'ta-IN', interrupt: true });
  await wait(200);
  const lateU = lastUtterance();
  check(!!lateU && lateU.voice && lateU.voice.lang === 'ta-IN',
    'a late voice list is picked up instead of the empty result being cached (' + ((lateU || {}).voice || {}).name + ')');

  /* cancel() + speak() in one task is dropped by Chrome; the app waits a tick. */
  win.__spoken.length = 0;
  win.msbVoice.speak('Deferred start.', { interrupt: true });
  check(win.__spoken.length === 0, 'an interrupted sentence is not spoken in the same tick as cancel()');
  await wait(200);
  check(win.__spoken.length === 1, 'and it is spoken a tick later');

  change('en');
  win.__spoken.length = 0;
  win.msbVoice.speak('English sentence.');
  await wait(160);
  check(!!lastUtterance() && lastUtterance().lang === 'en', 'English speech is tagged en (' + (lastUtterance() || {}).lang + ')');

  win.__spoken.length = 0;
  change('ta');
  await wait(220);
  const confirmU = win.__spoken.find((u) => u.lang === 'ta-IN');
  check(!!confirmU, 'changing language confirms it aloud in that language');
  check(!!confirmU && /தேர்ந்தெடுக்கப்பட்டது/.test(confirmU.text), 'the confirmation sentence is the translated one');
  check(doc.getElementById('navTitleText').textContent === 'பிரிவுகள்', 'the drawer title is translated (' + doc.getElementById('navTitleText').textContent + ')');
  check(/துறைகள்/.test(doc.querySelector('[data-i18n="secSectors"]').textContent), 'the Sectors link is translated and keeps its number');
  check(win.msbVoice.lang() === 'ta-IN', 'the module reports the selected language tag (' + win.msbVoice.lang() + ')');
  win.__spoken.length = 0;
  win.msbVoice.speak('வணக்கம்.', { lang: win.msbVoice.tag() });
  await wait(160);
  const taU = lastUtterance();
  check(!!taU && taU.lang === 'ta-IN', 'a Tamil interface speaks with the Tamil tag (' + (taU || {}).lang + ')');
  check(!!taU && taU.voice && taU.voice.lang === 'ta-IN', 'and picks the Tamil voice, not the English default (' + ((taU || {}).voice || {}).name + ')');
  // The old bug: the first resolved voice stuck forever, so this stayed English.
  win.__spoken.length = 0;
  win.msbVoice.speak('Plain content stays English.');
  await wait(160);
  const contentU = lastUtterance();
  check(!!contentU && contentU.lang === 'en' && contentU.voice && contentU.voice.lang === 'en-US',
    'English content is read by the English voice even while the interface is Tamil');

  // English body text read while the interface is Tamil: preamble in Tamil, body in English.
  win.__spoken.length = 0;
  win.msbReader.read();
  await wait(260);
  const first = win.__spoken[0];
  const second = win.__spoken[1];
  check(!!first && first.lang === 'ta-IN' && !!second && second.lang === 'en',
    'a translated preamble introduces English content (' + (first || {}).lang + ' → ' + (second || {}).lang + ')');
  check(!!first && /ஆங்கிலத்தில்/.test(first.text), 'the preamble is in the chosen language');
  check(win.msbVoice.hasVoiceFor('ta-IN') === true && win.msbVoice.hasVoiceFor('de-DE') === false,
    'missing voices are reported honestly instead of pretending');

  change('en');
}

// --- reach every section and hear it, by keyboard, by command, by voice
{
  const out = () => doc.getElementById('readerOut').textContent;
  check(win.msbCommands.count() === 14, 'the command layer knows all 14 sections (' + win.msbCommands.count() + ')');
  check(win.msbCommands.run('11') === true, 'a bare number opens its section');
  check(/Opened/.test(out()) && /Sectors/.test(out()), 'the jump is confirmed on screen as well as aloud');
  check(win.msbCommands.run('where am i') === true, '"where am i" is a command');
  check(/11 \/ 14/.test(out()), 'it reports the position by the number the app shows (' + out().split('\n')[0] + ')');
  win.__spoken.length = 0;
  check(win.msbCommands.run('read this') === true, '"read this" is a command');
  await wait(260);
  check(out().length > 200, 'it reads a real transcript (' + out().length + ' chars)');
  check(/Sectors|Agriculture|Irrigation/.test(out()), 'the transcript is the section you are on, not a neighbour');
  check(win.__spoken.length > 0 && win.__spoken.some((u) => u.lang === 'en'), 'the transcript is actually spoken');
  check(win.msbCommands.run('open 99') === false, 'an impossible section is not a command (it becomes a question)');
  check(win.msbCommands.run('what is Kp right now') === false, 'a science question is not swallowed by the command layer');
  check(win.msbCommands.run('stop') === true && /stopped/.test(out()), '"stop" halts and is confirmed in text');

  const typed = doc.getElementById('cmdInput');
  typed.value = '12';
  typed.dispatchEvent(new win.KeyboardEvent('keydown', { key: 'Enter', bubbles: true }));
  check(/Opened/.test(out()) && /Learn/.test(out()), 'a typed command works like a spoken one');

  const before = out();
  doc.dispatchEvent(new win.KeyboardEvent('keydown', { key: 'w', bubbles: true }));
  check(out() !== before && /12 \/ 14/.test(out()), 'the W key says where you are (' + out().split('\n')[0] + ')');
  doc.dispatchEvent(new win.KeyboardEvent('keydown', { key: 'e', bubbles: true }));
  check(out().length > 60, 'the E key reads the screen');
  doc.getElementById('readSectionBtn').click();
  check(out().length > 60, 'the read button does the same thing');
  check(doc.getElementById('readSectionBtn').getAttribute('aria-keyshortcuts') === 'E', 'the read button advertises its shortcut');
  check(!/\bundefined\b/.test(out()), 'the reader never prints undefined');
  /* An engine that accepts text and never starts must be reported, not hidden. */
  win.__silentEngine = true;
  win.msbVoice.speak('A sentence a blocked engine will swallow.', { interrupt: true });
  await wait(3400);
  win.__silentEngine = false;
  const stalled = (win.msbSpeechLog || []).some((row) => row.kind === 'stalled');
  check(stalled, 'an engine that never starts is reported as stalled, after one retry');
  check(/never started speaking/.test(out()), 'and the reader says so where the text is');
  win.msbVoice.stop();

  /* Chrome on Android mis-applies an explicit voice object: pinning one is how
     "Tamil selected, English spoken" happened there. Language must lead. */
  {
    const realUA = win.navigator.userAgent;
    Object.defineProperty(win.navigator, 'userAgent', { value: 'Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36', configurable: true });
    win.__spoken.length = 0;
    win.msbVoice.speak('வணக்கம்.', { lang: 'ta-IN', interrupt: true });
    await wait(200);
    const androidU = win.__spoken[win.__spoken.length - 1];
    check(!!androidU && androidU.lang === 'ta-IN' && !androidU.voice,
      'on Android the language leads and no voice object is pinned');
    check(/android/.test(win.msbVoice.diagnose('ta-IN').engine), 'the speech check says which engine rule is in force');
    Object.defineProperty(win.navigator, 'userAgent', { value: realUA, configurable: true });
  }

  /* Hearing the chosen language, on demand, in that language. */
  {
    const sel = doc.getElementById('langSelect');
    sel.value = 'ta';
    sel.dispatchEvent(new win.Event('change', { bubbles: true }));
    await wait(120);
    win.__spoken.length = 0;
    const sample = win.msbReader.sample();
    await wait(220);
    const sampleU = win.__spoken[win.__spoken.length - 1];
    check(!!sampleU && sampleU.lang === 'ta-IN', 'the sample speaks in the chosen language tag (' + ((sampleU || {}).lang) + ')');
    check(/தேர்ந்தெடுக்கப்பட்டது/.test(sample), 'the sample is translated text, not English');
    sel.value = 'en';
    sel.dispatchEvent(new win.Event('change', { bubbles: true }));
    await wait(120);
  }

  const report = win.msbReader.check();
  check(/Voices installed: 3/.test(report.join('\n')), 'the speech check reports the engine state honestly');
  check(/Voice for this language: /.test(report.join('\n')), 'and names the voice it will actually use');
  check(win.msbVoice.diagnose().supported === true, 'diagnose() is available to the page');
}

await wait(300);
const fatal = errors.filter((e) => !/not implemented|Could not parse CSS|getContext|WebGL|AudioContext|Not implemented/i.test(e));
check(fatal.length === 0, 'no uncaught errors during boot and interaction' + (fatal.length ? ': ' + fatal.slice(0, 3).join(' | ') : ''));

dom.window.close();

// --- without a decision nothing may reach the network, and the dialog must open
{
  const { JSDOM: JSDOM2 } = await import('jsdom');
  const blocked = new JSDOM2(html, {
    url: 'https://example.test/', runScripts: 'dangerously', pretendToBeVisual: true,
    beforeParse(w) { shims(w); w.localStorage.removeItem('msb.consent.v1'); }
  });
  await wait(1200);
  const w2 = blocked.window;
  const d2 = w2.document;
  check(w2.__msbConsent && w2.__msbConsent.allowed === false, 'no stored decision means network is blocked');
  check((w2.__es.instances || []).length === 0, 'no push stream is opened before agreement');
  let rejected = false;
  try { await w2.fetch('https://example.test/anything'); } catch (err) { rejected = /privacy terms/i.test(String(err && err.message)); }
  check(rejected, 'fetch is refused with an honest reason before agreement');
  const dlg = d2.getElementById('consentDialog');
  check(dlg && (dlg.hasAttribute('open') || dlg.open === true), 'terms dialog opens on first run');
  const consentErrors = [];
  w2.addEventListener('error', (e) => consentErrors.push(String(e.error || e.message)));
  w2.addEventListener('unhandledrejection', (e) => consentErrors.push('unhandled rejection: ' + String(e.reason)));
  await wait(200);
  const fatalConsent = consentErrors.filter((e) => !/not implemented|Could not parse CSS|getContext|WebGL|AudioContext|Not implemented|offline in test|privacy terms/i.test(e));
  check(fatalConsent.length === 0, 'blocked boot raises no uncaught errors' + (fatalConsent.length ? ': ' + fatalConsent.slice(0, 2).join(' | ') : ''));
  blocked.window.close();
}

// --- section 14 does the arithmetic in front of the reader
{
  const how = win.msbHow;
  check(!!how, 'the how-it-works module is exposed for inspection');

  const iss = how.orbit(400);
  check(Math.abs(iss.period / 60 - 92.4) < 0.5, 'a 400 km orbit takes about 92.4 minutes (' + (iss.period / 60).toFixed(1) + ')');
  check(Math.abs(iss.speed - 7.67) < 0.05, 'it moves at about 7.67 km/s (' + iss.speed.toFixed(2) + ')');
  check(Math.abs(iss.revs - 15.5) < 0.3, 'that is about 15.5 laps a day (' + iss.revs.toFixed(2) + ')');

  const geo = how.orbit(35786);
  check(Math.abs(geo.period / 3600 - 23.93) < 0.05, 'geostationary altitude gives a 23.93-hour orbit (' + (geo.period / 3600).toFixed(2) + ' h)');
  check(geo.revs > 0.99 && geo.revs < 1.01, 'so it laps exactly once per day (' + geo.revs.toFixed(3) + ')');
  check(/geostationary/.test(geo.band), 'and it is named as the geostationary belt');
  check(geo.horizon > 8000, 'it sees a huge ground radius (' + Math.round(geo.horizon) + ' km)');

  const aqi = how.aqi(35);
  check(aqi.aqi === 99, 'PM2.5 35 gives AQI 99 on the EPA scale (' + aqi.aqi + ')');
  check(/moderate/.test(aqi.band), 'and that is the moderate band (' + aqi.band + ')');
  check(how.aqi(0).aqi === 0 && how.aqi(500).aqi === 500, 'the ends of the scale hold');

  const hi = how.heatIndex(32, 70);
  check(hi.c > 38 && hi.c < 46, '32 °C at 70 % humidity feels like the low 40s (' + hi.c.toFixed(1) + ' °C)');
  check(hi.c > 32, 'humidity makes it feel hotter than the air');
  check(how.heatIndex(25, 40).usedSimple === true, 'below 80 °F the simple NWS form is used');

  const moon = how.moon(new win.Date(Date.UTC(2026, 0, 3, 10, 0, 0)));
  check(/full/.test(moon.name), 'the Moon is full around 2026-01-03 (' + moon.name + ')');
  check(moon.illum > 0.97, 'and almost entirely lit (' + (moon.illum * 100).toFixed(0) + ' %)');
  const m2 = how.moon(new win.Date(Date.UTC(2026, 0, 18, 20, 0, 0)));
  check(m2.illum < 0.05, 'and new around 2026-01-18 (' + (m2.illum * 100).toFixed(1) + ' %)');
  check(moon.nextNew > 0 && moon.nextNew < 29.6, 'the next new moon is always inside one synodic month');

  // the sliders drive the readouts
  const alt = doc.getElementById('orbitAlt');
  alt.value = '400';
  alt.dispatchEvent(new win.Event('input', { bubbles: true }));
  check(/92/.test(doc.getElementById('orbitPeriod').textContent), 'moving the altitude slider changes the period (' + doc.getElementById('orbitPeriod').textContent + ')');
  check(/ISS/.test(doc.getElementById('orbitKnown').textContent), 'and names what flies there (' + doc.getElementById('orbitKnown').textContent + ')');

  const pm = doc.getElementById('mathPm');
  pm.value = '35';
  pm.dispatchEvent(new win.Event('input', { bubbles: true }));
  check(doc.getElementById('mathAqi').textContent === '99', 'the PM2.5 slider produces AQI 99 in the readout');
  const work = doc.getElementById('mathAqiWork').textContent;
  check(/35\.4 — 12\.1|35\.4\s*−\s*12\.1/.test(work) && /99/.test(work), 'and shows the substitution, not just the answer');
  check(/PM2\.5 35/.test(work), 'the derivation starts from the input');

  check(win.msbReading && win.msbReading.at === null, 'no live reading exists before any feed answers');
  check(/No reading yet/.test(doc.getElementById('howLiveNote').textContent), 'and the live card says so instead of inventing one');
  check(!!doc.getElementById('howLiveFetch'), 'the card offers a button that reads the air on demand');
  check(doc.getElementById('howLiveHi').textContent === '—', 'the live heat index stays empty');

  // it is reachable by the same reader as everything else
  doc.getElementById('howRead').focus();
  doc.getElementById('howRead').click();
  check(/Why so many satellites|Orbit lab|satellites/.test(doc.getElementById('readerOut').textContent), 'Read this section reads section 14');
  const readBack = doc.getElementById('readerOut').textContent;
  check(/One orbit takes: 92\.4 min/.test(readBack), 'the reader speaks label and value as a sentence (' + (readBack.match(/One orbit takes[^.]*/) || ['missing'])[0] + ')');
  check(/Speed: 7\.67 km\/s/.test(readBack), 'and does the same for every readout');
  check(!/Bandlow|takes92/.test(readBack), 'no words are glued together');
  win.msbReader.stop();
}

// --- a real reading reaches section 14, and one bad card can no longer freeze section 11
{
  const canned = (url) => {
    if (/air-quality/.test(url)) {
      return { current: { pm2_5: 35, us_aqi: 78, uv_index: 6.2, time: '2026-12-05T10:00' } };
    }
    if (/marine/.test(url)) return { current: {} };
    if (/flood/.test(url)) return { daily: { time: ['2026-12-05'], river_discharge: [12.5] } };
    return {
      current: { temperature_2m: 34.2, relative_humidity_2m: 65, wind_speed_10m: 12, cloud_cover: 20, time: '2026-12-05T10:00' },
      daily: {
        time: ['2026-12-05', '2026-12-06'],
        temperature_2m_max: [34.2, 33], temperature_2m_min: [24.1, 24.8],
        precipitation_sum: [0, 2], et0_fao_evapotranspiration: [4, 4],
        shortwave_radiation_sum: [20, 18], apparent_temperature_max: [38.4, 37]
      },
      hourly: {
        time: ['2026-12-05T10:00'], soil_moisture_0_to_7cm: [0.2], wind_speed_10m: [12],
        relative_humidity_2m: [65], cloud_cover: [20], temperature_2m: [30]
      },
      timezone_abbreviation: 'IST'
    };
  };
  const realFetch = win.fetch;
  win.fetch = (url) => Promise.resolve({ ok: true, json: () => Promise.resolve(canned(String(url))) });
  win.MyPlace.setPosition(13.08, 80.27, { accuracy: 10, source: 'test fix' });
  await wait(80);
  await win.msbSectors.refresh();
  await wait(60);

  check(/34\.2/.test(doc.getElementById('sec_cityMax').textContent),
    'the cities-and-heat card draws when the source answers (it used to throw a ReferenceError)');
  check(/feels like 38/.test(doc.getElementById('sec_cityMax').parentNode.textContent)
    || /feels like 38/.test(doc.getElementById('sec_cityMax').closest('.sector-card').textContent),
    'and it quotes the apparent temperature the API sent');
  check(win.msbReading.temp === 34.2 && win.msbReading.rh === 65, 'the reading is kept as numbers (' + win.msbReading.temp + ', ' + win.msbReading.rh + ')');
  check(win.msbReading.pm === 35 && win.msbReading.aqi === 78, 'including the PM2.5 and the source\'s own AQI');

  check(/34\.2 °C/.test(doc.getElementById('howLiveTemp').textContent), 'section 14 shows the source temperature (' + doc.getElementById('howLiveTemp').textContent + ')');
  check(/65 %/.test(doc.getElementById('howLiveRh').textContent), 'and its humidity');
  const expectHi = win.msbHow.heatIndex(34.2, 65).c;
  check(new RegExp(expectHi.toFixed(1).replace('.', '\\.')).test(doc.getElementById('howLiveHi').textContent),
    'and computes a heat index from them (' + doc.getElementById('howLiveHi').textContent + ' vs ' + expectHi.toFixed(1) + ')');
  check(doc.getElementById('howLiveAqiOurs').textContent === '99', 'our AQI from the real PM2.5 is 99');
  check(doc.getElementById('howLiveAqiSrc').textContent === '78', 'next to the source\'s own 78');
  check(/points apart/.test(doc.getElementById('howLiveNote').textContent), 'and the disagreement is stated, not smoothed over');
  check(/not fetched/.test(doc.getElementById('howLiveNote').textContent), 'the note makes clear the index was computed, not downloaded');

  doc.getElementById('howLiveFetch').click();
  await wait(80);
  check(/34\.2 °C/.test(doc.getElementById('howLiveTemp').textContent), 'the fetch button in section 14 re-reads the air for the same place');
  doc.getElementById('howLiveUse').click();
  check(doc.getElementById('mathTemp').value === '34' && doc.getElementById('mathRh').value === '65' && doc.getElementById('mathPm').value === '35',
    'the copy button moves the live numbers into the sliders');
  check(/99/.test(doc.getElementById('mathAqi').textContent), 'and the arithmetic card follows them');

  win.fetch = realFetch;
}

// --- the single identity is the open-source one, everywhere it is shown
{
  const chip = doc.querySelector('.brand-chip');
  check(!!chip && /Open-source Earth science/.test(chip.textContent), 'header chip shows the open-source identity');
  check(doc.documentElement.getAttribute('data-brand') === 'neutral', 'the page declares the neutral brand');
  check(!/event|challenge/i.test(doc.getElementById('brandFooter').textContent), 'the footer names no event');
}

if (problems.length) {
  console.error(`\n${problems.length} DOM problem(s)`);
  process.exit(1);
}
console.log('\nDOM test passed.');
