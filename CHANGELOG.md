# Changelog

All notable changes to MSB Earth View (formerly MSB NASA Earth View).

## [5.8.0] — 2026-12-05

### Added
- **Section 14, card 4: real data, same arithmetic.** The three cards above run on numbers you choose; this one runs
  the same formulas over the last real reading — Open-Meteo's temperature, humidity and PM2.5 for the coordinate in
  section 10 — and prints our heat index and our AQI next to the source's own AQI, including how far apart they are
  and why an index is only as comparable as its averaging window. Until a real reading arrives the card stays empty
  and says so; it never shows a sample value.
- **📡 Read the air here, now** in the same card: fetches today's temperature, humidity and PM2.5 for the coordinate
  in section 10 without leaving the section, and says why it cannot when there is no fix or no answer.
- **⬅ Put these numbers in the sliders** copies the live temperature, humidity and PM2.5 into the sliders above
  (clamped to their ranges), so the same arithmetic can be carried out by hand on today's air.
- The last reading is kept as numbers in `window.msbReading` (with its time and coordinate) so any panel can reuse it
  instead of re-fetching, and section 14 redraws whenever section 11 refreshes.

### Fixed
- **The cities-and-heat card could throw and freeze the whole Sectors panel.** `appMax` was used before its `const`
  declaration, so whenever Open-Meteo returned a daily maximum — that is, almost always — `paintWeather` raised a
  `ReferenceError`, `refresh()` rejected, `busy` stayed `true`, and every later refresh returned immediately. The
  panel looked permanently "unavailable". The declaration is hoisted, the paint calls are wrapped, and `busy` is
  cleared in a `finally` so one bad card can no longer wedge the other six.
- **The reader no longer glues label and value together.** A row is `<span class="k">` next to `<span class="v">`
  with no whitespace, so `textContent` read "Soil moisture 0-7 cm0.21". Label/value rows are now spoken as sentences
  ("Soil moisture 0–7 cm (m³/m³): 0.21 (hourly value for 10:00 IST)"), and section 14's readouts are included.

### Tests
- A canned Open-Meteo response is run through the real Sectors refresh: the city card draws (the regression above),
  the reading is stored as numbers, section 14 shows the source values, computes the heat index from them, prints
  our AQI beside the source's, states the gap, and the copy button moves the values into the sliders.
- The reader is asserted to say "One orbit takes: 92.4 min" rather than gluing the words together.

## [5.7.0] — 2026-12-05

### Added
- **Section 14 · Why so many satellites — orbits, sunlight and the arithmetic.** A new destination in the drawer
  (`14 · How it works`) that answers "what is this, how does it work, where does the number come from" with live
  controls rather than prose alone.
  - **Orbit lab:** an altitude slider (200–36 000 km) computes the period from Kepler's third law, the orbital speed,
    laps per day, the ground radius the satellite can see, the band it is in, and what actually flies at that height.
    The formula and everything it ignores (circular orbit, point mass, no drag, no J2) sit under the result.
  - **Moon card:** phase, illumination, age and the next new and full moons from the mean synodic month, with the
    honest half-day drift stated. The Sun's position is already computed in section 8, so it is not duplicated here.
  - **Shown arithmetic:** temperature and humidity drive the NWS heat index (Rothfusz plus both official corrections),
    PM2.5 drives the US EPA index — each printing the substitution line with its own numbers, its breakpoints and its
    limits (shade and light wind; EPA rather than WHO or CPCB).
  - **Three notes:** why there are thousands of satellites, what is genuinely hard about Earth observation, and what
    this app cannot tell you.

### Tests
- The orbit lab is pinned to the published sanity values (400 km → 92.4 min, 7.67 km/s, 15.5 laps a day; 35 786 km →
  23.93 h, one lap a day, a ground radius over 8 000 km), the AQI to its breakpoints (PM2.5 35 → 99, 0 → 0, 500 → 500),
  the heat index to its band and its below-80 °F simple form, and the Moon to a real full moon (2026-01-03) and a real
  new moon (2026-01-18). The sliders are moved and the readouts and shown substitutions are asserted, and section 14 is
  read through the same reader as every other panel. The nav, the command layer and *Where am I?* are now counted at 14.

## [5.6.0] — 2026-12-05

### Added
- **The screen stays awake while it speaks.** `navigator.wakeLock` is held from the first spoken word to the last,
  then released — nothing keeps the screen on when the app is silent. Re-acquired if the tab becomes visible again
  mid-sentence. Android stops speech when the screen sleeps, which made long readings stop halfway.
- **↗ Share this section** in the reader card: title, the transcript, and a deep link to the section the reader is
  on, to `navigator.share` where it exists, otherwise the clipboard, otherwise a visible line to copy. Only ever on
  an explicit press — nothing leaves the device on its own.

### Fixed
- **Stop really stops.** A swallowed-utterance retry could fire 1.5 s after the visitor pressed Stop and start
  speaking again. `stop()` now cancels the pending retry as well as the queue.

### Tests
- Wake Lock is asserted at the speech boundary (requested while speaking, released when the last sentence ends),
  the share sheet payload (app name, text, `#section` deep link) is asserted, and a silent-engine run proves that
  Stop cannot be followed by a late retry.

### Still not adding
- A service worker / PWA shell: extra files and a cache that would have to stay truthful, for a benefit the single
  file already gives.
- Machine-translated content: 20 interface languages are honest; 40 machine-translated science blocks would not be.

## [5.5.0] — 2026-12-05

### Added
- **Three-step text size** (header **A**): normal → large (110%) → extra large (125%), remembered per device,
  announced through the live region and reflected in the button's `aria-label`. The scale lives on `<html>`, so
  every rem in the design follows it; canvas geometry is unaffected because the stage measures its own box.
- **An offline banner.** When the device drops its connection a bar appears above the header saying live feeds are
  paused and every value keeps the time it was fetched. `navigator.onLine` is the only claim it makes —
  whether the *relay* answered stays with the PUSH / STALE / POLL badges.
- **⬇ Save transcript** in the reader card: the spoken text, the version, the language and a timestamp written to a
  dated `.txt` file, with an explicit line that everything in it was on screen when it was read.
- Keyboard help now documents <kbd>E</kbd> / <kbd>W</kbd>, the reader, the text sizes and the offline banner.

### Fixed
- The assistant's "what's new" answer was still describing 5.3.0 while the app shipped 5.4.x. It now matches the
  change log — the panel should never be the last place to know the version.

### Tests
- `tools/dom-test.mjs` covers the three-step cycle and its persistence, the offline/online banner, a real
  `<a download>` transcript save (asserting the dated filename and that the file states its provenance), and the
  help text mentioning the new keys.

## [5.4.2] — 2026-12-05

### Fixed — Chrome on Android spoke English with Tamil selected
- **Android chooses the voice from `utterance.lang`, and an explicit `voice` object can override it.** The app was
  pinning a matched voice everywhere, so on Android a mismatch (or a fallback English voice) won over the tag.
  Android now gets the language only; a voice is pinned there only when the visitor picked one in the list.
- `msbVoice.diagnose()` reports which rule is in force (`android (language chooses the voice)` or
  `platform voice list`) so this is visible rather than inferred.

### Added
- **🔉 Hear this language** — speaks the confirmation, the "read this section" label and the drawer title in the
  chosen language, and prints the tag and the voice it used. If that is Tamil, the language works; what follows
  in English is the English *content*, by design.

## [5.4.1] — 2026-12-05

### Fixed — the v5.4.0 speech work could be silent in a real browser
- **An empty voice list was cached.** Chrome hands out `getVoices()` empty until `voiceschanged` fires; `pickVoice`
  cached that miss for the session, so every later sentence used the fallback voice — "it still speaks English".
  Misses are no longer cached, `voiceschanged` clears the cache and retries anything waiting, and `setLang()`
  says *"the browser has not listed its voices yet"* instead of claiming no voice is installed.
- **`cancel()` and `speak()` in the same task is dropped** by Chrome and Safari, which is exactly what the reader
  and the language confirmation did. Interrupted speech now starts on the next tick (`kick()`).
- **A swallowed first utterance is retried once** (1.5 s watchdog, `retry` in the log), and `synth.resume()` is
  called before every sentence for engines that start paused.
- **If it still never starts, the app says so** — `stalled` in the log, an error line in the guide's status and
  a plain sentence in the transcript, instead of silence.

### Added
- **🩺 Speech check** in the reader card: engine present, voices installed, the interface language tag, the voice
  that will actually be used, the selection mode, what is speaking/queued, and the result of the last attempt.
  Spoken as well as written, so a blind visitor can hear the diagnosis.
- `msbVoice.diagnose()` and `window.msbSpeechLog` (last 20 attempts: start / end / error / retry / stalled).

### Tests
- Three regressions in `tools/dom-test.mjs`: no voice is invented before the list arrives; a late voice list is
  used (the cached-miss bug); an interrupted sentence is not spoken in the same tick as `cancel()` but is a tick
  later. Plus a silent-engine stub that proves the `stalled` report appears in the transcript.

## [5.4.0] — 2026-12-05

### Fixed
- **Choosing a language now changes the spoken language.** `applyLang()` only rewrote text; the first resolved
  `SpeechSynthesisVoice` was cached forever, so a Tamil interface still spoke English. Voices are now resolved
  per language tag (`pickVoice(tag)`), an explicit pick in the voice list still wins, and the utterance carries
  the language of the text it is reading. `msbVoice.setLang()` re-resolves on every language change.
- **Honest about missing voices.** If the device has no voice for the chosen language, the guide says so on
  screen (and in the status line) rather than reading Tamil with an English voice. `msbVoice.hasVoiceFor(tag)`.
- **English content read in a translated interface.** A translated sentence says the detailed content is in
  English, then the content is read with an English voice (two utterances, correct tag on each). UI text is
  spoken in the chosen language where a translation exists.
- A stalled speech queue (a browser that never fires `onend`) no longer blocks every later sentence.

### Added
- **Read the screen (section 0, third card).** *Read this section aloud*, *Where am I?*, *Stop* and *Every
  section*, plus a typed command box and a transcript `#readerOut` (`aria-live`) of everything spoken. The text
  is extracted from the live DOM when you ask, so refreshes are heard as they land; the reader follows the same
  thirteen destinations as the drawer.
- **Spoken and typed commands** (`window.msbCommands`): *read this*, *where am I*, *next*, *back*, *stop*,
  *help*, *open 11*, or a bare number. Numbers match the number the drawer displays, so *11* is Sectors even
  though it is the tenth row; an unrecognised sentence falls through to the assistant unchanged.
- **Keyboard route to the reader**: <kbd>E</kbd> read, <kbd>W</kbd> where, <kbd>Esc</kbd> stop — chosen to
  avoid the keys the sonification stage already owns.
- **13 new interface strings × 20 languages** (drawer title and hint, the five numbered destinations, reader
  labels, the "content is in English" and "no voice installed" notes) — 100 keys total, parity-checked.
- `window.msbReader` (`read`, `where`, `stop`, `note`, `pin`, `last`) and `window.msbI18n`.

### Changed
- Speech and the new strings are covered by `tools/dom-test.mjs`: a recording `speechSynthesis` stub asserts the
  *requested* language and voice, the Tamil preamble → English body pair, position reporting, transcript
  content and that a science question is not swallowed by the command layer.

## [5.3.0] — 2026-12-05

### Added
- **☰ Sections — a real index of the page.** A drawer in the header (or the <kbd>N</kbd> key) lists all thirteen
  destinations as plain anchors, highlights the section currently being read via `IntersectionObserver`, closes on
  <kbd>Esc</kbd>, a scrim click or a link click, and returns focus to the button that opened it. Links carry a
  short-lived highlight ring on the target so it is obvious where you landed.
- **Section 11 · Sectors.** One coordinate from section 10, read seven ways: agriculture (growing-degree days, soil
  moisture, 7-day rain), water (rain, ET₀, river discharge), energy (solar energy today, wind, cloud), air & health
  (AQI, PM2.5, UV), coasts (wave height, sea-surface temperature, swell), forests & fire weather (days since rain,
  humidity, wind) and cities & heat (max, min, hours above 35 °C). Every value prints the time it is *for*, every
  card reads aloud, and the panel follows a new fix automatically via a `msb:place` event.
- `window.msbSectors` (`refresh`, `summary`, `speak`) and `window.msbNav`.

### Changed
- **The event identity is gone everywhere.** `data-brand` is `neutral`, the BRANDS table holds one entry, the
  runtime `?brand=` switch is removed, `neutral.html` and `tools/make-variant.mjs` are deleted and `npm run build`
  is no longer part of the toolchain. `tools/check.mjs` now fails the build if the removed event words appear in
  any page, doc or tool — the scan builds its pattern from parts so it does not flag itself.
- Sections renumbered: Sectors is **11**, Learn is **12**, Signal & Orbit is **13**.

### Tests
- `npm test` drops the build step and adds nav + sector assertions: thirteen nav destinations that all resolve,
  open/close with `aria-expanded` bookkeeping, seven sector cards with 21 timestamped values, and the whole panel
  degrading to "unavailable" with a stated reason when Open-Meteo cannot be reached.

## [5.2.0] — 2026-12-05

One theme for the whole app. No feature changed behaviour; everything here is presentation, and the markup and
class names that the tests rely on are untouched.

### Changed
- **A design-system layer (`DESIGN SYSTEM v2`) now sits last in the single `<style>` block.** It re-states the
  surfaces, controls and rhythm shared by sections 1–12, the audio guide, the dialogs and the footer, so the page
  reads as one product rather than nine panels assembled at different times.
- **Surfaces.** One elevation ramp (`--e1`/`--e2`/`--e3`), one card radius, a gradient hairline across the top of
  every panel, and a glass panel head. `.tech-card`, `.guide-card`, `.learn-card` and `.game-panel` share a fill;
  `.metric`, `.rt-ev-card` and `.track` keep their own accents and only take the shared radius and elevation.
- **Layout.** Sections 9–12 and the audio guide are now full grid width, matching sections 6–8, instead of
  falling into half-width columns.
- **Typography.** Shared heading scale inside panels, and tabular figures on every numeric readout so values
  align down a column.
- **Controls.** Unified button height, input radius and focus ring, including game options and the tour's
  highlighted panel. Ghost buttons stay flat, primary buttons keep their gradient and gain a soft sheen.
- **Theme modes.** Section-number badges are now a gradient chip with a daylight-safe label colour. Daylight,
  high-contrast, reduced-motion and forced-colours variants are all defined inside the layer, so no mode is an
  afterthought.
- **Texture.** A very low-opacity dot grid fades out below the fold; it is removed under reduced motion, high
  contrast and forced colours.

### Added
- **`tools/css-audit.mjs`** (`npm run css-audit`, part of `npm test`): brace balance, unterminated comments,
  every `var(--token)` defined, every class selector resolving to real markup or generated markup, no
  `!important` in the layer, and the presence of the light, high-contrast, reduced-motion and forced-colours
  variants. It also asserts that sections 9–12 and the guide span the full grid.
- `README.md` gains a "One theme, everywhere" section describing the tokens and the audit.

### Tests
- `npm test` is now build → check → **css-audit** → smoke → dom-test, all green.

## [5.1.0] — 2026-12-05

Everything in this release is self-hosted: no third-party accounts, no hosted backend, no analytics. The only
outbound requests are the public data APIs the live panels already needed, and they are now gated by consent.

### Added
- **Audio guide and 12-stop tour (section: audio guide).** A spoken walkthrough of the whole page with a stop
  list that is also on screen, per-stop highlighting, adjustable rate and voice, pause/resume/stop, and a
  keyboard shortcut. Every spoken sentence also exists as text.
- **Real-time voice chat.** Push-to-talk with live interim transcript, spoken replies sentence by sentence as
  they are generated, and a typed fallback whenever the browser has no speech engine — the mic button says why
  it is disabled rather than failing silently. Auto-speak and voice choice are remembered locally.
- **Section 10 · My Place.** High-accuracy geolocation (or typed coordinates), six-decimal latitude/longitude,
  accuracy and altitude, reverse-geocoded place name, local AQI, temperature, wind, sun elevation and azimuth,
  day length, magnetic dip and field strength, equatorial distance and the next ISS pass — with **the arrival
  time of every single value** printed beside it. Watch mode updates while the page is open; a copy button and a
  "speak my place" summary are included.
- **Section 11 · Learn.** Nine short lessons, each anchored to a number: Rayleigh scattering, Kepler's third law
  for the ISS, the CO₂ forcing formula, Earth's energy budget, seismic shadow zones, sonification as an
  instrument, ice–albedo feedback, aurora and Kp, and why satellites carry many spectral bands. Each lesson reads
  aloud and can spotlight the panel it refers to.
- **Section 12 · Signal & Orbit.** A game with four levels — Explorer, Technician, Engineer, Scientist — 48
  questions in total, five per round, every answer explained, keyboard play (1–4, Enter), spoken questions and
  feedback, per-level best scores kept locally, and a "teacher mode" that unlocks all levels.
- **Privacy & terms with an explicit agreement.** A first-run dialog lists exactly what leaves the browser, what
  stays on the device, what the microphone and speech engines do, and what the project never does. A single
  fetch gate in `<head>` blocks **all** network access until the visitor ticks the box and agrees; declining
  keeps the sonification, demo scenes, own media, tour, lessons and game working, with live panels honestly
  saying "unavailable". The decision, its timestamp and the terms version are stored locally and can be revoked
  from the footer.

### Changed
- The assistant now speaks its answers as they stream in, sentences buffered so long replies start talking
  immediately, and remembers the last answer for "repeat".
- `neutral.html` regenerated; version 5.1.0 across the footer, diagnostics hook, package and relay.

### Tests
- `tools/dom-test.mjs` seeds a consent record for the push run and adds a separate run with **no** decision that
  asserts no EventSource is opened, `fetch` rejects with an honest reason, the dialog opens, and boot raises no
  uncaught errors.

## [5.0.0] — 2026-12-05

### Added
- **Section 9 — Science & Technology.** 9.1 shows the live signals the assistant is grounded on (transport, Kp,
  largest quake, open EONET events, AQI, ISS) with the real arrival time of each and a "copy JSON context" button.
- **9.2 "Ask the Earth" assistant.** An intent-matched knowledge base of ~25 topics ships inside the file and is
  grounded on the on-screen readings, so it works offline with no key. An optional live model (OpenAI-compatible,
  Google Gemini or Anthropic) streams answers using the reader's own key, with the current readings as context.
  The key is memory-only unless "Remember" is ticked, is cleared after saving, and is never written into the DOM.
- **Real-time push.** `server/relay.mjs` polls each upstream once and fans changes out over Server-Sent Events
  (`/api/stream`), with `/api/state` and `/api/health` for debugging. The page stops polling whatever is being
  pushed, and the transport badge reads PUSH, POLL or STALE — never PUSH while polling.
- **Two published variants from one engine.** `index.html` (the event build) and the generated
  `neutral.html` (no event framing), selected by `data-brand`, overridable with `?brand=`.
- **Tooling and tests (zero runtime dependencies).** `tools/check.mjs` (script parsing, id references, i18n key
  parity, branding, version drift), `tools/smoke.mjs` (relay + SSE end-to-end), `tools/dom-test.mjs` (boots the
  page in jsdom with the network disabled and exercises the assistant), `tools/make-variant.mjs`.
  `npm test` runs all of it.
- `.nojekyll`, `404.html`, `.gitignore` and `package.json` scripts for local development.

### Changed
- **Event branding removed** from the app, metadata, README and the lite build. Data-provider credit (NASA, NOAA,
  JMA, USGS, ESA, Open-Meteo) is unchanged and still required. Historical entries below keep their original
  wording.
- **Record now captures video as well as sound** — the stage canvas and the audio graph are recorded into one
  `.webm`, so the help text and the feature finally match. Audio-only fallback is announced when a browser will
  not capture the canvas.
- **Version 5.0.0** in the footer, the diagnostics hook and the README, with a check that keeps them in sync.

### Fixed
- **Invented data removed everywhere.** The seeded "Live · EONET" wildfires and "14m ago · USGS" earthquakes,
  the random-walk sparklines, the random throughput figure, the fabricated solar-wind/Kp/dst "visual baseline",
  the made-up 24-point Kp curve, the placeholder air-quality numbers and the crude ISS fallback labelled "live".
  Missing feeds now read `unavailable` with the reason and the last good time; gauges and sparklines start empty.
- **Air quality maths.** US EPA PM2.5 breakpoints replace `pm25 × 4` (which overstated everything above
  ~12 µg/m³ and put readings in the wrong colour band), and the hourly sample is selected by the *location's*
  local time instead of the visitor's clock.
- **CSV export.** The climate CSV no longer writes CO2 rows under an anomaly header; both datasets share a tidy
  `dataset,year,value,unit,source` shape.
- **Simulated alerts are marked.** Demo bursts carry a SIM pill, a dashed card and a "SIMULATED" title, are
  excluded from counts, gauges and sparklines, and no longer raise a toast.
- **EONET geometry.** Events without a point (polygons) are no longer pinned at 0°,0°; they appear in the list
  without a fictional map marker.
- **Render loop resilience.** The next frame is scheduled before drawing, so one exception costs one frame
  instead of freezing the visualiser until reload, and the failure is reported.
- **Keyboard access to every chart.** The CO₂, sea-level, Kp, sky-plot, satellite-comparison and sparkline
  canvases are now buttons: focusable, labelled, Enter/Space to sonify.
- **Screen-reader flood.** The event stream is no longer an `aria-live` region; each feed announces its first
  load once, through a separate status node.
- **Storage safety.** The saved language is read inside a `try`/`catch`, so blocked `localStorage` can no longer
  stop the app from booting.
- Footer version drift (hardcoded `v3.8.0` against a `4.0.0` constant), a duplicate favicon link, a blocking
  `alert()` on the geolocation path, and the lost `html{}` rule in the lite build's CSS.

### Notes
- `isFinite(null)` is `true` and `Number(null)` is `0`; a shared `isNum()` guard now stops "no reading" from
  becoming "zero" in the gauges, the assistant context and the ingest paths.

## [4.0.0] — 2026-11-15

### Added
- **Real-Time Visual Events & Alerts Command Center** (above the fold, `#rtVisualPanel`): live tactical world radar with pulsing event rings, four radial gauges (USGS seismic, EONET disasters, NOAA magnetosphere, air & ISS) with rolling 60-second sparklines, a visual event-card stream with filters (All / Alerts / EONET / Quakes / Space & ISS), a 60 FPS 3D-globe HUD callout overlay (`#stageHudCanvas`), alert toasts with chime, and one-click **Sync All Live Feeds** (NASA EONET, USGS, NOAA SWPC, ISS, Open-Meteo).
- **Full-app real-time 20-language switching.** The header **LANG** select and a new visual **LIVE 20-LANG** pill bar (`#rtLangBar`, two-way synced) now translate *every* label instantly in all 20 languages (English, Tamil, Hindi, Kannada, Telugu, Malayalam, Bengali, Marathi, Gujarati, Urdu, Punjabi, Korean, Spanish, French, German, Chinese, Japanese, Arabic, Portuguese, Russian): brand subtitle, Auto tour / Record, the whole Command Center (title, meta, stream state, Simulate / Auto-Stream / Chime / Sync, gauge titles, radar + stream headings, filter buttons), Panels 1-5, Panel 6 Live Earth (title, meta, 4 climate cards, Check / EONET / Climate / Worldview), Panel 7 Scientific Lab 7.1-7.5, Panel 8 Space Weather Lab 8.1-8.4, and the footer hint. Toggle buttons (Auto-Stream, Chime, Play/Pause) re-translate on press; the choice persists in `localStorage` (`msb-lang`); Arabic and Urdu keep RTL layout.
- **Lite build parity:** `MSB NASA EARTH VIEW – Earth Jukebox.html` gains the same real-time 20-language bar (select + pills) covering its lead, controls, meters, How-it-works, disclosures and scene names.

### Changed
- **Version 4.0.0** in the diagnostics hook (`window.MSB_EARTH_VIEW.version`) and the footer (read from that single constant).
- **Documentation:** README documents the Command Center, the two-way language controls and the full translation coverage; the lite-build notes point at v4.0.0.

## [3.8.0] — 2026-11-15

### Added
- **Section 8 — Space weather, planets & satellites over you.** A fourth public-data panel, stacked under the Scientific Lab, all computed or fetched in the browser with no key and no backend.
  - **8.1 Live magnetosphere.** NOAA SWPC public JSON: solar-wind speed, IMF **Bz** and **Bt**, planetary **Kp**, Kyoto **Dst** and the NOAA **R/S/G** scales, refreshed every 5 minutes. Colour-coded warnings, NOAA's 3-day storm watch, a clickable **Kp chart** (last two days observed + next day forecast), **🔊 Hear conditions**, and an aurora estimate that converts Kp into the oval's magnetic latitude and compares it with the user's.
  - **8.2 Earth's rotation.** Live sidereal clock, rotation period, spin speed at the user's latitude, orbital speed, magnetic latitude, dipole field strength and dip angle, plus local solar elevation, azimuth, direct beam and flat-ground irradiance (W/m²), sunrise, sunset and day length. Includes a clear, sourced explanation that the geomagnetic field is generated by the core and does **not** steer Earth's rotation; tides lengthen the day by ~1.7 ms/century.
  - **8.3 Planets.** Sunlight reaching all eight planets in W/m² and as a percentage of Earth's, computed from JPL/Standish Keplerian elements for the current minute, and each planet's **gravitational and tidal pull on Earth** compared with the Moon's. Every row is clickable and sonified; bars are log-scaled so 13,700 W/m² at Mercury and 1.5 W/m² at Neptune are readable together.
  - **8.4 Passes over you.** Live ISS TLE from `api.wheretheiss.at`, parsed and propagated locally (Kozai–Brouwer conversion + J2 secular rates). **📍 Use my location** and **🔭 Find ISS passes** produce every pass above 10° in the next three days with maximum elevation, compass direction, duration and a **VISIBLE** flag (dark sky and sunlit satellite). Click a pass to draw its **polar sky chart**, **⬇ Add selected pass to calendar** (.ics), or **🔊 Hear this pass**. A paste-a-TLE field tracks any other public satellite, and the live position/azimuth is recomputed every second.

### Changed
- **Version 3.8.0** in the footer and the diagnostics hook.
- **Documentation:** in-app help gains a *Space weather, planets & satellites* section; the *Data & disclosures* panel now names NOAA SWPC and wheretheiss.at and states which numbers are computed approximations; meta/OG/Twitter descriptions mention the new panel.
- **README rewritten as a user guide.** It now explains the app in plain language: what it is, how to open it, a two-minute first run, a section-by-section walkthrough, five things to try, what is live versus demo, honest answers (including why the magnetic field does not change Earth's rotation), classroom ideas, troubleshooting, credits and a short developer appendix. It no longer reads as a log of internal repository work.

### Notes
- Deliberately honest framing: space weather does not measurably change Earth's rotation or axis, planetary tides are dominated by the Sun and Moon, and local pass predictions can be a minute or two off and are not navigation data.
- The magnetic-field readout is a tilted-dipole estimate, not the World Magnetic Model.

## [3.7.1] — 2026-11-15

### Added
- **In-app help covers the new features:** a *Live Earth & Scientific Lab* section (EONET, GIBS, live ISS, plus merged blocks 7.1–7.5 and the satellite comparison) and a *Languages* section listing all 20, noting that Arabic and Urdu switch layout direction.
- **Right-to-left support:** `applyLang()` now sets `dir="rtl"` for العربية and اردو; a saved RTL language is applied before the deferred label pass, so the page never renders LTR first.
- **Footer version:** `v3.7.1` in the footer, read from the single `MSB_EARTH_VIEW.version` constant.
- **In-app disclosures:** the *Data & disclosures* panel now names every Scientific Lab source (Open-Meteo/CAMS, USGS, NASA GISS, Mauna Loa Keeling, curated satellite catalogue) and labels the AQI as an indicator, not a regulatory index.

### Docs
- **README** rewritten around the current app: version line, six-step quick start, a *What's new* history (3.0 → 3.7.1), a full **Scientific Lab** table for 7.1–7.5, a **Languages** section, extra Controls rows, updated architecture tree (sci-lab + i18n modules), refreshed disclosures and roadmap.
- **Lite-build docs** (`MSB NASA EARTH VIEW – Earth Jukebox.md`) now point at Live Earth, the Scientific Lab and the 20-language pill.
- GitHub repository description and topics refreshed to match.

## [3.7.0] — 2026-11-15

### Added
- **Scientific Lab 7.5 — Satellite comparison: most public data, still running.** A new visual block in the merged lab with:
  - An interactive **bar-chart comparison** of 10 operational free/public missions (Sentinel-2, Sentinel-1, Landsat 8/9, MODIS, VIIRS, Himawari-9, GOES-18, GPM IMERG, SMAP, GRACE-FO), toggleable between **🔍 Spatial detail**, **⏱️ Update speed** and **🌍 Openness**. Bars are log-scaled so the best mission is longest, values are printed in a right-hand column, and the chart is clickable — click any bar to hear that mission.
  - A **"Running now — operational & free"** list with a status dot, resolution, refresh time, a PUBLIC tag and a link per mission, plus a headline count (`10 of 10 running · 96 % open`).
  - 🔊 Sonify the ranking, ⬇ CSV export of the whole catalogue, and a GIBS link. Data is a curated open-data catalogue, not live telemetry (stated in the panel), and the chart re-draws automatically on theme / high-contrast switch.

### Changed
- **中文 is labelled `中文 (Mandarin)`** in the `🌐 LANG` pill so Mandarin is easy to find. All existing languages are kept — the pill still has 20.

## [3.6.0] — 2026-11-15

### Changed
- **Scientific Lab is now one merged view:** the four tab buttons (Air Quality / Climate Lab / Water & Ice / Hazards Live) are gone. Every dataset — AQI + pollutant badges, the Keeling CO₂ curve, the sea-level curve and the USGS quake list — is stacked in a single panel, so all visuals are visible together on one scroll. Each block keeps its own numbered heading (7.1–7.4), buttons and sonification, and air/quakes still auto-load on page load.
- **Urdu flag:** `اردو (Urdu)` in the `🌐 LANG` pill now shows 🇮🇳 instead of the Pakistan flag (Urdu is an Indian language too). The language itself is unchanged — still 20 languages.

## [3.5.0] — 2026-11-15

### Added
- **Scientific Lab — 4 tabs:** 🌫️ Air Quality (Open-Meteo PM2.5/PM10/O₃/NO₂/CO, AQI badge, Use-my-location, sonify), 🌡️ Climate Lab (year compare 1880→2024, Keeling CO₂ curve canvas, CSV download, sonify), 🌊 Water & Ice (sea-level 1993→2024 chart, GRACE link, IMERG tip), ⚠️ Hazards (USGS earthquakes 24h, M4.5+ count, sonify by magnitude). All public, CORS, no key — school/public/research useful.

## [3.4.0] — 2026-11-15

### Added
- **More Indian + Korean:** added বাংলা (Bengali), मराठी (Marathi), ગુજરાતી (Gujarati), اردو (Urdu), ਪੰਜਾਬੀ (Punjabi), 한국어 (Korean) — now **20 languages** in NASA pill.

## [3.3.0] — 2026-11-15

### Added
- **South Indian languages:** added ಕನ್ನಡ (Kannada), తెలుగు (Telugu), മലയാളം (Malayalam) to NASA LANG pill — now **14 languages** total (EN, தமிழ், हिन्दी, ಕನ್ನಡ, తెలుగు, മലയാളം, Español, Français, Deutsch, 中文, 日本語, العربية, Português, Русский).

## [3.2.0] — 2026-11-15

### Added
- **International NASA language — 11 languages:** NASA-style pill selector `🌐 LANG` in header (EN, தமிழ், हिन्दी, Español, Français, Deutsch, 中文, 日本語, العربية, Português, Русский). All Live Earth labels, header buttons and announcements translate instantly, saved to `localStorage`, with `html[lang]` update.
- NASA look: language pill in NASA blue `#0B3D91`, rounded, globe icon, light/dark adaptive.

## [3.1.0] — 2026-11-15

### Added
- **ISS live position:** fetches `api.wheretheiss.at` (fallback `open-notify`) every 12s, shows lat/lon/alt/velocity in Live Earth panel and overrides ISS dot to true orbital position with lag trail.
- **Global warming chart:** NASA GISS warming curve 1880–2024 canvas (1880 −0.16°C → 2024 +1.47°C) in Live Earth card — click to sonify rising pitch.
- **Tamil / English toggle:** header button `EN · தமிழ்` persists in `localStorage`, switches Live Earth labels and announces selection.

## [3.0.0] — 2026-11-15

### Added
- **Live satellite fleet** orbiting the 3D globe in real time: ISS (LEO 51.6°), Himawari-9 GEO 140.7°E, GOES-18 GEO 75.2°W, NOAA-20 polar, Terra, Aqua, GPM-Core — each with colored trails and pulse; geostationary satellites fixed over equator with drift.
- **Enhanced starfield:** 1800 twinkling stars (was 1100) with warm/blue giants and brighter parallax.
- **Live Earth — climate · disasters · satellites** panel: global warming +1.2 °C, CO₂/sea-level vital signs, active disaster count from **NASA EONET public API** (`eonet.gsfc.nasa.gov/api/v3/events`) with auto-check on load and every 10 min, plus 8-item event list with dates/coordinates/source links; footer shows `Live: EONET n events · GIBS timestamp`.

### Changed
- **Louder audio:** master gain 1.15× (was 0.9×), compressor −16 dB / 3.5 ratio for dark-image audibility.
- Footer and disclosures are now location-agnostic (removed Mysore-specific line); README and lite docs updated with public real-time check instructions.

## [2.5.0] — 2026-11-15

### Added
- A one-click near-real-time view and sonification, with Himawari Asia-Pacific and GOES-East Americas infrared layers at a nominal 10-minute cadence.
- Available frame timestamp, approximate age and five-minute checks for newer imagery. Satellite coverage and publication delays are disclosed.

## [2.4.0] — 2026-11-15

### Added
- NASA VIIRS NOAA-20 imagery and daily / 30-minute GPM IMERG precipitation visualizations with explanations, limitations, and links to NASA science sources.
- GIBS availability lookup chooses an advertised frame time and reports missing frames or connection errors instead of assuming a recent date is available.
- Clear pixel-analysis labels distinguish image color from physical temperature and precipitation measurements.

## [2.3.0] — 2026-11-15

### Added
- NASA GIBS daily MODIS Terra and Aqua true-color imagery with a UTC date selector, recent-date following, periodic refresh, and accessible loading/error status.
- The satellite image feeds the existing scanner, globe and real-time audio synthesis. Failed requests retain the previous source.
- Clear disclosures distinguish requested dates and daily satellite mosaics from live video and simulated demos.

## [2.2.0] — 2026-11-15

### Added
- **Daylight theme**, merged from the lite build's design (paper `#f4f7fb`, ink `#0b1730`, accent
  `#1d5fd1`). Every surface is covered: header, panels, dataset cards, metrics, sound-design selects,
  upload zone, transport, mapping bars, footer, dialogs and keycaps. The visualisation stage keeps its
  deep-space look in both themes on purpose.
- **Theme control** in the header (☀ / ☾) with the <kbd>L</kbd> shortcut. The app follows
  `prefers-color-scheme` until you choose, then remembers the choice in `localStorage`.
- Theme is resolved by a tiny inline bootstrap **before first paint**, so there is no flash of the
  wrong theme, and the `theme-color` meta tag follows the active theme.
- High-contrast mode now composes with the daylight theme (dark-on-white variant).
- Mobile polish carried over from the lite build: 44 px touch targets and `env(safe-area-inset-top)`
  on the sticky header.
- Light-theme variants for range sliders, selects, switches and keycaps.

### Changed
- `Audio.init` configures delay/reverb from the active sound-design record (see 2.1.0).

## [2.1.0] — 2026-11-15

### Added
- **Sound design panel** with four selectable synth voices:
  - *Holographic* (default) — the 2.0 engine.
  - *Jukebox lite (original)* — faithful port of the lite build's voice: detuned sawtooth pad,
    triangle lead, 0.34 s delay with 0.38 feedback and 0.3 wet, 1800 Hz noise-crack drum with a
    140 → 48 Hz sine body, reduced reverb, no bells.
  - *Cinematic drone* — slower glides, longer delay, deeper reverb, soft kick only.
  - *Kinetic storm* — square lead, short delay/reverb, dense punch percussion.
- **Scale sets**: scene default, minor pentatonic (the lite build's `[0,3,5,7,10]`), Lydian, Dorian,
  natural minor and whole tone, transposed over the active scene root.
- **Percussion** and **Bells** mute switches.
- Harmonic pad follower: the drone and sub now glide to the scale degree under the melody
  (lite-build behaviour) instead of sitting on a fixed root.
- Keyboard: <kbd>D</kbd> cycles voice, <kbd>S</kbd> cycles scale; both documented in the help dialog.

### Changed
- Still-image and scene sweeps now take 14 seconds at 1× scan speed (as documented in the lite build).
- Lead gain, pad level, delay feedback, delay wet and reverb mix are driven by the selected voice.
- Percussion gating uses the lite build's interval curve: `max(0.14, 0.9 − motion × 1.3)` seconds.

### Fixed
- `Audio.init` no longer hits a temporal-dead-zone error when the delay/reverb stages are configured
  from the sound-design record.

## [2.0.0] — 2026-11-15

Full rebuild of the application on top of the original jukebox prototype. The standalone
*Earth Jukebox* page and the jukebox dashboard have been merged into a single `index.html`.

### Added
- **Holographic 3D Earth** rendered with hand-written WebGL 1 (no libraries, no CDN):
  - 5 200-point Fibonacci sphere sampled against an embedded 512 × 256 Natural Earth land mask
    (1 591 visible land dots), 96 × 64 textured globe mesh.
  - Three runtime-compiled shader programs: globe (ocean hex grid, continent data texture,
    day/night shading, fresnel limb, scanning meridian glow), particles/lines, and an
    atmospheric screen-space halo.
  - 1 100-star parallax starfield, 15° graticule, great-circle data arcs between eight world
    hubs with travelling pulses, and an animated scan meridian.
  - Drag-to-orbit, pinch / ⌘-Ctrl-scroll zoom, auto-orbit, and a graceful 2D fallback when
    WebGL is unavailable.
- **Video input**: MP4/WebM files loop and drive the sonification frame by frame.
- **Flat scan mode** (canvas 2D) retained alongside the globe, with beam, graticule and
  analysis-window overlays.
- **Sound design layer**: convolution reverb from a generated impulse, feedback delay, stereo
  panner, sub-bass, vibrato lead, transient pulses, FM bells, noise hats and kick, all through
  a dynamics compressor.
- **Per-scene acoustic signatures**: Lydian / Dorian / pentatonic / minor scales, individual
  oscillator mixes, filter settings and effect depths.
- **Auto tour** (12 s per scene), **audio session recording** to `.webm` via MediaRecorder.
- **Keyboard control** for every action, plus a help dialog.
- **Accessibility layer**: ARIA live narration, skip link, labelled controls, focus styling,
  high-contrast mode, `prefers-reduced-motion` support, screen-reader stage description.
- **Telemetry HUD**: dominant frequency, note name, warmth, luminance, transient delta, stereo
  position, live spectrum, FPS and engine status pills.
- **Land mask pipeline**: Natural Earth 1:50m TopoJSON rasterised to a packed bitmap at build
  time (documented in the README architecture section).
- `LICENSE` (MIT) and `CHANGELOG.md`.

### Changed
- Unified data pipeline: one 512 × 256 field canvas drives audio analysis, the flat scanner and
  the WebGL texture, so audio and visuals can never disagree.
- Analysis now runs on a 64 × 32 downsample with smoothed features and a gamma-corrected
  luminance curve, giving a much wider musical dynamic range on dark scenes.
- Pitch mapping combines thermal warmth with the vertical light centroid.
- Layout rebuilt as a responsive two-column stage/rail dashboard with a full-width info section.
- Reduced-motion users start with auto-orbit off.

### Fixed
- Still images now produce audible rhythm (scan-line delta) instead of a static drone.
- Globe longitude mapping corrected so east appears to the right when viewed from outside.
- Model matrix corrected to a true orthonormal rotation (`rotX · rotY`).
- Reverb/delay switches are respected on first audio initialisation.
- Wheel zoom no longer traps page scrolling (requires ⌘/Ctrl or a pinch gesture).
- Uploaded media is revoked and released when clearing or switching scenes.

### Removed
- Pixel-by-pixel 960 × 540 drawing loop in favour of a 512 × 256 field plus GPU texture.

## [1.0.0] — 2026-11-14

- Initial sonification prototype: four procedural NASA-inspired scenes, real-time column scan,
  Web Audio synthesis, telemetry HUD and custom image loading.
- Lite single-file accessible build (*Earth Jukebox*) with pentatonic mapping and ARIA narration.
