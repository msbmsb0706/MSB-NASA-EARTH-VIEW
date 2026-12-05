# MSB Earth View — The Earth Information Jukebox

**Hear the Earth.** This app turns NASA satellite pictures into live music, shows a 3D Earth with satellites
in orbit, and adds public real-time data you can read, click and listen to. It also ships a science assistant
that explains what you are looking at — on-device by default, or with your own model key.

**▶ Open the app:** <https://msbmsb0706.github.io/MSB-NASA-EARTH-VIEW/>

Current version **5.8.0** · works in a normal browser · no account, no installation, no tracking.

One build, one identity: an **open-source Earth science project** by MSB Creative Studios. There is no event
badge, no second variant and no runtime brand switch to explain — `index.html` is the whole app.

> NASA, NOAA, JMA, USGS and Open-Meteo data are used **with credit**. This is an educational and artistic
> project, not an official NASA product, and NASA has not endorsed it.

---

## What is this, in one minute?

NASA publishes huge amounts of information about our planet: clouds, oceans, air quality, wildfires,
earthquakes, sea level, the Sun's effect on Earth's magnetic field. Most of it can only be understood by
looking at pictures, charts or numbers. That leaves out people who are blind or have low vision, and it makes
fast patterns hard to notice for everyone.

This app turns those pictures and numbers into **sound**. A scan line moves across a satellite image, and the
colour, brightness and movement under the line become notes, volume, stereo position and rhythm. Nothing is
recorded: every sound is generated live in your browser.

You can also explore public live data with your ears and eyes:

- air quality where you live,
- wildfires, storms and earthquakes happening now,
- Earth's climate and sea-level records,
- the solar wind and geomagnetic storms hitting Earth right now,
- how much sunlight each planet is getting at this moment,
- when the International Space Station passes over your own town,
- and ask an assistant what any of it means.

Everything runs in the browser. Nothing you load is uploaded, and there are no ads or trackers.

---

## How to open it

**Easiest:** go to <https://msbmsb0706.github.io/MSB-NASA-EARTH-VIEW/>.

**Offline copy:** download `index.html` and double-click it. The demo scenes, the science assistant, and your
own photos and videos work without internet. Live data needs a connection.

**With real-time push (recommended for demos and classrooms):**

```bash
npm start                 # node server/relay.mjs, no dependencies
# then open http://localhost:8787
```

The relay serves the folder and streams live changes over Server-Sent Events, so the page stops polling and
updates the moment a feed changes. See [Real-time transport](#real-time-transport) below.

**Static file server only** (no push, page falls back to polling):

```bash
python3 -m http.server 8000
# then open http://localhost:8000
```

Use a recent Chrome, Edge, Firefox or Safari. Headphones are nice, but not required.

---

## Your first two minutes

1. When the page opens, press **▶ Start sonification**. Browsers only allow sound after a click, so nothing
   plays before that.
2. The scan line sweeps across the Earth picture. Listen: brighter areas get louder, warmer colours climb in
   pitch, and the left/right position of the light moves the sound across your ears.
3. Press **Start near-real-time view + sound** to load the newest Himawari infrared image of Asia and the
   Pacific (choose GOES-East for the Americas). It updates about every 10 minutes.
4. Press **1**, **2**, **3** or **4** to try the four built-in scenes: ocean currents, aerosols, city lights and
   lightning.
5. Scroll down to **6 Live Earth**, **7 Scientific Lab**, **8 Space weather, planets & satellites**, then
   **9 Science & Technology** to ask the assistant a question.
6. Prefer listening? Press **Start the audio tour** in the footer, or the 🎧 guide near the top. The tour reads
   the page to you and highlights each stop as it goes.
7. Press **Locate me** in **10 My Place** for your exact coordinates and the local readings, each stamped with
   the time it arrived.

There are no wrong buttons. Everything can be stopped, reset or replayed.

---

## What is on the screen

| Section | What it is | What you can do |
| --- | --- | --- |
| **⚡ Real-Time Visual Events & Alerts Command Center** *(above the fold)* | Live radar, radial gauges, measured sparklines, 3D globe fly-to and alert toasts for every feed | Click a pulsing radar ring to fly the 3D globe and sonify it, filter the event stream, sync all feeds, or place a clearly-marked simulated event |
| **1 · EIC dataset jukebox** | NASA satellite imagery (Himawari, GOES, VIIRS, MODIS, GPM rain) plus four demo scenes and your own photo/video | Pick a layer and a date, load it, or drop in any image or video. Sound follows whatever is on screen |
| **2 · Frame scanner & acoustic engine** | The big stage with the 3D globe or the flat scan | Play/pause, change scan speed and volume, turn reverb and auto-orbit on/off, drag to spin the globe |
| **3 · Sound design** | Four instrument characters and six musical scales | Change the mood without changing the data |
| **4 · Live acoustic telemetry** | The current note, brightness, warmth, pan and motion | Watch what the scanner is "hearing" right now |
| **5 · Mapping monitor** | Bars showing how each visual quality is turned into sound | Learn the translation from picture to music |
| **6 · Live Earth** | Global warming, CO₂ and sea level, NASA's open disasters, the live satellite fleet | Check live disasters, hear the warming curve, track the ISS |
| **7 · Scientific Lab** | 7.1 air quality · 7.2 climate · 7.3 water & ice · 7.4 earthquakes · 7.5 satellite comparison | Use your location for air quality, click any chart to hear it, download tidy CSV data |
| **8 · Space weather, planets & satellites over you** | 8.1 solar wind and storms · 8.2 Earth's rotation · 8.3 sunlight on every planet · 8.4 ISS passes over you | Refresh space weather, hear the storm curve, click a planet, find the next pass over your town |
| **9 · Science & Technology** | 9.1 live science and technology signals · 9.2 the **Ask the Earth** assistant | Read the transport, Kp, quake, EONET, air and ISS values; ask questions; optionally add your own model key |
| **🎧 Audio guide & tour** | A spoken guide with 12 stops, a stop list on screen, rate and voice choice | Walk the whole page by ear; every spoken line is also written down |
| **10 · My Place** | Precise coordinates plus local readings, each with the time it arrived | Locate yourself, read air/weather/sun/dip/ISS pass, hear your place, copy the coordinates |
| **11 · Sectors** | One coordinate read seven ways — agriculture, water, energy, air & health, coasts, fire weather, cities & heat | Read all seven, hear any card, see the time every value is *for* |
| **12 · Learn** | Nine short lessons tied to real numbers | Read or listen; "Show me" highlights the panel a lesson refers to |
| **13 · Signal & Orbit** | A science and engineering game across four levels | Answer five questions a round, get every answer explained, keep your best score locally |

At the top of the page you also get a **☰ Sections** button, an **Auto tour**, a **Record** button (saves one video
of the stage and the sound), a **🌐 LANG** menu with 20 languages, light/dark theme, high contrast, help and
fullscreen. Inside the Command Center there is a second **🌐 LIVE 20-LANG** pill bar — both controls are synced
two-way.

**☰ Sections** (or the <kbd>N</kbd> key) opens a drawer listing all fourteen destinations — Command Center, audio
guide, stage, jukebox, Live Earth, Scientific Lab, space weather, Science & Technology, My Place, Sectors, Learn,
Signal & Orbit, How it works (the orbit and maths lab), and the privacy terms. It is plain anchors, so it works with JavaScript off, it highlights the
section you are currently reading, closes on <kbd>Esc</kbd> or a click, and returns focus to the button that opened
it. The page itself never has to be scrolled to find a panel again.

---

## The assistant (section 9.2)

Two modes, and the badge always says which one is active.

**On-device knowledge base — no key, no network.** Roughly two dozen topics (sonification, Kp, space weather,
the ISS and pass prediction, air quality, earthquakes, EONET, sea level, CO₂, NASA imagery, TLEs, planets,
rotation vs magnetism, privacy, languages, the transport itself, recording and export) answered from text that
ships inside the HTML file, and **grounded on the readings currently on screen**. If a feed is missing it says
so instead of guessing. Out-of-scope questions are refused with a list of what it can answer.

**Optional live model — your key, your browser.** Open *Use a live AI model*, pick OpenAI-compatible, Google
Gemini or Anthropic, paste a key, and the assistant becomes a free-form chat with token streaming. Each request
adds a small `CONTEXT` JSON block containing the current readings (Kp, solar wind, quake count and largest
magnitude, open EONET events, AQI, ISS position, which feeds are missing) so answers cite what is on screen.

**How the key is handled**

- Used only in this browser, sent directly to the provider you chose. Never to this project, never to a proxy.
- Held in memory by default; written to `localStorage` only if you tick **Remember**.
- The key field is cleared after saving and the key is never written into the page DOM.
- Anyone with access to this browser profile can read a remembered key. Do not paste a shared or production
  key into a public computer, and never commit one to this repository.
- **Forget** clears it immediately and returns to the knowledge base.

A model can still be wrong. Treat its prose as a helpful explanation, and the numbers on screen as the data.

---

## Real-time transport

Static pages can only poll, and polling every feed from every tab is slow and rate-limit hostile —
`api.wheretheiss.at` throttles and NOAA SWPC occasionally hangs. The repository ships a relay:

```
server/relay.mjs    polls each upstream once, caches it, pushes changes over SSE
      │
      ├── event: hello      server time, version, cadence
      ├── event: snapshot   everything cached, on connect
      └── event: update     one message per upstream change, with fetchedAt
```

- **Cadences:** ISS 5 s · USGS 60 s · NASA EONET 60 s · NOAA SWPC 60 s (all configurable by env var).
- **Fan-out:** one set of upstream requests serves every connected page, so ten open tabs cost one.
- **Honesty:** a failed fetch is sent as `ok: false` with `stale: true` and the time of the last good value.
  The page never turns a failure into a number.
- **Badge:** the pill next to the UTC clock reads **PUSH**, **POLL** or **STALE**. It never claims push while
  polling.
- **Fallback:** no relay (GitHub Pages, `file://`, blocked network) → the page polls the public APIs itself,
  exactly as before, and says so.
- **Using a hosted relay from a Pages copy:** add `?relay=https://your-relay-host` (remembered in
  `localStorage`), or set `<meta name="msb-relay" content="https://your-relay-host">`.

Endpoints: `/api/stream` (SSE, CORS-open), `/api/state` (JSON snapshot), `/api/health` (uptime, per-source
status, client count). `RELAY_OFFLINE=1` disables upstream polling, which is what the smoke test uses.

The relay is a single-process, in-memory cache. It is fine for a demo, a classroom or a workshop table; for
serious traffic put it behind a reverse proxy or a managed queue.

---

## Live data: what is real, and what is a demo

Version 5 removed every invented value. Nothing on this page is a plausible-looking placeholder.

| What you see | Where it comes from | How fresh |
| --- | --- | --- |
| Satellite imagery | NASA GIBS (NASA Earth data), with JMA for Himawari and NOAA for GOES | ~10 minutes for infrared, daily for true-colour mosaics |
| Open disasters | NASA EONET | Pushed every minute through the relay, else polled |
| Air quality and pollutants | Open-Meteo (CAMS) | Hourly model data, US EPA AQI computed from PM2.5 |
| Climate and CO₂ records | NASA GISS and the Mauna Loa Keeling record | Published records with an explicit "as of" year |
| Sea level and ice | NASA vital signs and GRACE | Published records |
| Earthquakes | USGS | Last 24 hours |
| Solar wind, Kp, Dst, storm level | NOAA Space Weather Prediction Center | ~1 minute upstream |
| Planet positions and sunlight | Calculated in your browser from published orbital elements | Recalculated every minute |
| ISS position and passes | Public TLE from api.wheretheiss.at, orbit calculated in your browser | Pushed every 5 s, or a 12 s poll |
| Four demo scenes | Generated by the app for demonstration | **Not observations, and labelled as demos** |
| Simulated alert bursts | Triggered by you, for demonstration | Marked **SIM** with a dashed card; excluded from gauges, counts and sparklines |

If a feed does not answer, the panel says **unavailable**, names the reason, and shows the time of the last good
value. The gauges start empty. The sparklines hold one point per real ingest. Throughput counts the events that
actually arrived in the last 60 seconds.

**Limits worth knowing:**

- Satellite images are pictures, not measurements. The sound follows the colours, not the temperature.
- The air-quality number is the US EPA index computed from modelled PM2.5 — an indicator, not a regulatory monitor.
- The magnetic-field strength uses a simple dipole model, not the official World Magnetic Model.
- ISS pass times are calculated locally and can be **a minute or two off**. Check
  [NASA Spot the Station](https://spotthestation.nasa.gov/) before travelling. This is not navigation data.
- In **8.1**, the aurora estimate is an estimate from Kp; clouds and local conditions decide what you see.
- If the live ISS feed fails, the position shown is labelled an estimate, not a live fix.

---

## Audio guide, voice chat and the tour

The guide exists so the page can be used with the screen off.

- **The tour** has twelve stops covering the page from the scanner to the game. Each stop is a sentence or two
  that also appears on screen, and the panel being described is highlighted while it speaks. Rate, voice, pause,
  resume and stop are all buttons; nothing is voice-only.
- **Voice chat** works in two stages: press the mic, speak, and the recognised words appear as they arrive;
  press again to send. The answer is spoken sentence by sentence as it is generated, so a long answer starts
  talking immediately. If the browser has no speech recognition the mic button is disabled with a reason and
  the text box works exactly the same way.
- **What is spoken is always written.** The transcript, the assistant's answer and every tour line are in the
  DOM, so a screen reader and a pair of headphones get the same content.
- Speech recognition is a browser feature, and in Chrome it is a cloud service; the privacy dialog says so
  before anything is enabled.

## Privacy, and what actually leaves your browser

There is no account, no cookie, no analytics script and no tracking pixel. There is also no hosted backend:
the relay is a file you run yourself.

- **Before you agree, nothing is fetched at all.** A small gate in the document head makes every `fetch` fail
  until the terms are accepted, and the relay is not contacted either. The cost is visible and honest: the live
  panels show "unavailable" instead of numbers.
- **Declining is a real option.** Sonification, the four demo scenes, your own image or video, the tour, the
  lessons and the game all keep working.
- **The dialog lists every outbound request** — NASA GIBS imagery, NASA EONET, USGS, NOAA SWPC, Open-Meteo,
  BigDataCloud reverse geocoding, your own relay, and (only if you add one) your AI provider.
- **Your coordinates** are sent to Open-Meteo and BigDataCloud only after you press Locate, and never to this
  project.
- **Your API key**, if you paste one, stays in this browser: it is held in memory or in `localStorage` if you
  tick Remember, it is never written into the page, and it goes only to the provider you picked.
- **Revoking** is one click: "Privacy & terms" in the footer reopens the dialog and records a new decision.

---

## Sectors — one coordinate, seven readings

Section 11 asks a simple question: what does this place look like if you are a farmer, a water manager, a grid
operator, a health worker, a coastal engineer, a forest ranger or a city heat officer? Every card reads the
**same coordinate from section 10** and prints the time each value is *for*.

| Sector | Values | Source |
| --- | --- | --- |
| 🌾 Agriculture | growing-degree days over 7 days (base 10 °C), soil moisture 0–7 cm, rain over 7 days | Open-Meteo forecast |
| 💧 Water | rain 7 d, reference evapotranspiration ET₀ 7 d, river discharge + 7-day peak | Open-Meteo forecast + flood |
| ⚡ Energy | solar energy today (kWh/m²), wind at 10 m now, cloud cover now | Open-Meteo forecast |
| 🫁 Air & health | US AQI, PM2.5, today's peak UV index | Open-Meteo air quality |
| 🌊 Coasts & oceans | wave height, sea-surface temperature, swell period — or "no marine grid" inland | Open-Meteo marine |
| 🔥 Forests & fire weather | days since ≥ 1 mm rain, relative humidity now, wind now | Open-Meteo forecast |
| 🏙️ Cities & heat | maximum today, minimum tonight, hours ≥ 35 °C in the next 24 h | Open-Meteo forecast |

What it deliberately does **not** do is turn those inputs into a yield, a generation figure or a risk score. A
crop model, a turbine curve and a fire-behaviour model are not in this page, so the panel says "these are the
inputs" and stops there. Where a service does not answer, the affected cards read **unavailable** with the
reason, never a plausible number. Inland coordinates get "no marine grid at this coordinate" instead of a zero.

## Section 14 — the arithmetic, in front of you

Section 14 exists for the question the other panels cannot answer on their own: *where did this number come from,
and how much should I trust it?* Everything there is computed in the page from published constants and the clock —
no fetch, no model, no lookup. Change a slider and the substitution changes with it.

| Live control | What it computes | Constants used |
| --- | --- | --- |
| Orbit altitude, 200–36 000 km | period, speed, laps per day, ground radius, and which real satellites fly at that height | Earth radius 6371.0 km, μ = 398 600.4418 km³/s² |
| Moon card | phase, % lit, age, next new and full moon | synodic month 29.530588853 d, known new moon 2000-01-06 18:14 UTC |
| Air temperature + humidity | NWS heat index, including the dry-air and very-humid corrections | Rothfusz regression |
| PM2.5 | US EPA air-quality index, showing which breakpoint was used | EPA breakpoints, 0–500.4 µg/m³ |

Every control prints its own working, not just its answer — `T = 2π √(a³/μ) = 2π √(…×10¹² / 398600.44) = 92.4 min`,
`AQI = (100 − 51)/(35.4 − 12.1) · (35 − 12.1) + 51 = 99` — and states its limits underneath: circular orbit, point
mass, no drag, no J2; mean synodic month, good to name a phase but not to plan an eclipse; heat index for shade and
light wind; the EPA scale rather than WHO or CPCB. The test suite pins the sanity values: 400 km → 92.4 min at
7.67 km/s (15.5 laps a day), 35 786 km → 23.93 h (one lap a day), PM2.5 35 → AQI 99, 32 °C at 70 % humidity → the
low forties, full moon on 2026-01-03.

Card 4 turns the section around: instead of arithmetic on numbers you type, it takes the **last real reading** this
page received (Open-Meteo's temperature, humidity and PM2.5 for the coordinate in section 10) and runs the same two
formulas over it, printing our heat index and our AQI next to the source's own index — plus how far apart they are and
why an index is only as comparable as its averaging window. **📡 Read the air here, now** fetches a fresh reading
without leaving the section; **⬅ Put these numbers in the sliders** copies the live
values into the sliders above so the arithmetic can be checked by hand. Until a real reading arrives the card stays
empty and says so; it never shows a sample. The reading also survives as `window.msbReading` (numbers, time,
coordinate) so nothing is fetched twice.

Three notes answer the *why*: **why this many satellites** (altitude trades detail against coverage against revisit
time — LEO sees fine detail but passes in ten minutes, geostationary holds a third of the planet in view at coarse
detail, polar and sun-synchronous orbits give the same local time and the same shadows, and constellations exist
because what people need is revisit time, not one perfect satellite); **what is genuinely hard** (calibration drift,
cloud versus radar roughness, atmospheric and geometric correction, uncertainty nobody quotes, models filling the
gaps between instruments, and hours of latency); and **what this app cannot tell you** (it is not an instrument — it
repeats what a source said at a stated time, and the sonification is a representation, not an analysis).

## One theme, everywhere

The app is one design language, not a stack of panels that happened to land in the same file. A final CSS layer
(`DESIGN SYSTEM v2`) re-states the surfaces, controls and rhythm that sections 1–12, the audio guide, the dialogs
and the footer share, and it is written entirely in custom properties — so every surface has a daylight, a
high-contrast and a forced-colours meaning without a second stylesheet.

- **Surfaces.** One elevation ramp (`--e1`/`--e2`/`--e3`), one card radius, one gradient hairline along the top of
  every panel, and a glass panel head. Sections 6–8 always spanned the full grid; sections 9–12 and the audio
  guide now do too, so the page reads as a column of peers instead of two half-width orphans.
- **Typography.** Panel headings, card headings and `.sci-sub` body text share one scale, and every numeric
  readout uses tabular figures, so values line up down a column.
- **Controls.** One button height, one input radius, one focus ring — on buttons, inputs, game options and the
  tour's highlighted panel. Ghost and primary variants keep their own emphasis.
- **Numbers that matter.** `.panel-title b` (the section number) is a gradient badge with a light-on-dark and
  dark-on-light variant; status pills, charts and the sparklines keep their own colour meaning.
- **Texture.** A faint dot grid fades out below the fold, and the aurora sits behind it. Both disappear under
  reduced motion, high contrast and forced colours.
- **Textures are decoration.** Every transform added by the theme is removed under `prefers-reduced-motion`, and
  the layout never depends on one.

`npm run css-audit` guards the layer: balanced braces, no unterminated comments, **every `var(--token)` defined**,
every class selector resolving to real markup (including the panels rendered by JavaScript), no `!important` in
the layer, and the light / high-contrast / reduced-motion / forced-colours variants all present.

---

## Languages and accessibility

- The **🌐 LANG** menu (header) and the **🌐 LIVE 20-LANG** pill bar switch the interface between **20 languages**:
  English, தமிழ், हिन्दी, ಕನ್ನಡ, తెలుగు, മലയാളം, বাংলা, मराठी, ગુજરાતી, اردو, ਪੰਜਾਬੀ, 한국어, Español, Français,
  Deutsch, 中文, 日本語, العربية, Português and Русский. Arabic and Urdu switch the page to right-to-left.
- **Choosing a language changes the voice, not just the labels.** The language you pick is spoken back to you as
  a confirmation sentence in that language, and the app resolves a matching `speechSynthesis` voice for it —
  switching to தமிழ் says *தமிழ் தேர்ந்தெடுக்கப்பட்டது* in Tamil. Pick a specific voice in the guide, or leave it
  on *Automatic — best match for `<tag>`*. English content is still tagged English so it is read with an
  English voice rather than being mangled by a Tamil one.
- **What is actually translated** (100 keys × 20 languages): the brand subtitle, Auto tour / Record, the whole
  Command Center, panel titles and their primary buttons for panels 1–9, the footer hint, the section drawer
  (title, hint and every numbered destination), and the reader's own words (*read this*, *stop*, *where am I*,
  and the "no voice installed" note).
  **What is not:** body copy, card descriptions, tooltips, status messages and error text — long-form
  scientific text exists in English only, and the app says so in your language before reading it. Numbers and
  units stay in English on purpose, so a value is never misread.
- **If your device has no voice for a language, the app tells you** — on screen and in the guide's status line —
  instead of silently reading your language with an English voice. Nothing is claimed that the device cannot do.
- **🩺 Speech check** (reader card) prints and speaks what the engine actually has: voices installed, the tag for
  the chosen language, the exact voice that will be used, which rule is in force (on Android the *language*
  chooses the voice; elsewhere the app pins a matching one), and the result of the last attempt.
- **🔉 Hear this language** speaks three translated interface sentences in the chosen language and prints the tag
  and voice used — the quickest way to tell "the language is wrong" from "the following content is English".
- **⬇ Save transcript** writes everything the reader has said — plus the version, language and a timestamp — to a
  dated `.txt` file, so what was heard can be kept or handed on.
- **↗ Share this section** hands the title, the transcript and a `#section` deep link to your phone's share sheet
  (or the clipboard), but only when you press it. Nothing is ever shared on its own.
- **The screen stays awake while it speaks** and is released the moment it stops — Android otherwise sleeps and
  cuts long readings short. If a browser
  accepts a sentence and never starts it (some embedded frames, muted outputs), the app retries once and then
  says so in the transcript rather than leaving you in silence.
- The document `lang` attribute follows the interface language, so a screen reader pronounces Tamil as Tamil.
- Everything works by keyboard. Press **H** for the full list. Every "click to hear" chart is a real button:
  focus it and press Enter or Space.
- Screen-reader announcements describe the scene, the sound and the first load of each live feed. The event
  stream itself is not a live region, so a refresh does not read fourteen cards aloud.
- There is a daylight theme, a high-contrast mode, three text sizes (the **A** button in the header, remembered
  per device), reduced-motion support and large touch targets. For anything larger than 125%, use your browser's
  own zoom — it scales the whole page, not just the text.
- **When the device goes offline a banner says so** and every value keeps the timestamp it was fetched with. The
  banner only claims what the device knows; whether the relay answered is the PUSH / STALE / POLL badge's job.

- **Read the screen — every section, spoken on demand (section 0, third card).** *Read this section aloud* reads
  the section you are on, straight from the live DOM, so a value that refreshed a second ago is the value you
  hear. *Where am I?* reports the position by the number the app shows (*11 / 14 — 11 · Sectors*). Every word
  spoken is also written into the card's transcript, so the accessibility contract holds both ways. The same
  works from the keyboard: <kbd>E</kbd> read, <kbd>W</kbd> where, <kbd>Esc</kbd> stop, <kbd>N</kbd> the list.
- **Spoken and typed commands reach every section.** Say or type *read this*, *where am I*, *next*, *back*,
  *stop*, *help*, or *open 11* — a bare number works too. Numbers match the number the drawer shows, so *11*
  means Sectors even though it is the tenth row. Anything that is not a command is answered by the assistant
  and read back, so one microphone button does both jobs.
- **For blind and low-vision use**, the audio guide, the assistant's spoken replies, the reader and the tour all
  work without looking at the page; the game accepts <kbd>1</kbd>–<kbd>4</kbd> and <kbd>Enter</kbd> once focus is
  inside it, and reads each question and each explanation aloud on request.

**Handy keys:** <kbd>Space</kbd> play/pause · <kbd>1</kbd>–<kbd>4</kbd> scenes · <kbd>V</kbd> globe/flat ·
<kbd>R</kbd> reset scan · <kbd>D</kbd> sound character · <kbd>S</kbd> scale · <kbd>T</kbd> auto tour ·
<kbd>O</kbd> auto-orbit · <kbd>L</kbd> theme · <kbd>F</kbd> fullscreen · <kbd>H</kbd> help ·
<kbd>N</kbd> section list · <kbd>E</kbd> read this section · <kbd>W</kbd> where am I ·
<kbd>Esc</kbd> close the list / stop the voice.

---

## "Does the magnetic field change how Earth rotates?"

**No.** This is a common belief, so the app addresses it directly.

- Earth rotates **west to east**, once every **23 h 56 min 4 s**, and that has not changed because of the
  magnetic field. The spin is left over from the way the planet formed.
- The magnetic field is **produced by** the churning iron in Earth's outer core. It is a result of the planet's
  interior and its rotation, not a motor that drives it.
- Geomagnetic storms from the Sun can disturb radio, GPS, satellites and power grids, and paint the aurora.
  They cannot flip or measurably speed up the whole planet.
- Very small day-length changes (milliseconds) come from tides, the atmosphere, the oceans and the core.
  Tides alone make the day about **1.7 ms longer per century**.

The same honesty applies to the planets. In **8.3** you can see the numbers: the Moon's tidal pull on Earth is
the strongest, the Sun's is about half of that, and every planet is a tiny fraction of a percent. **Planetary
alignments do not measurably change Earth's rotation, tides or earthquakes.**

---

## If something is not working

| Problem | Try this |
| --- | --- |
| No sound | Press **Start sonification**; check the volume and the **Master gain** slider; try headphones |
| A panel says "unavailable" | That is the honest state: the feed did not answer. Press the panel's Check/Refresh button, or use **Sync All Live Feeds**. Nothing is invented to fill the gap |
| NASA image does not load | Check the connection, try another date or layer, or open NASA Worldview. The previous image stays active |
| Badge says POLL, you expected PUSH | No relay answered. Run `npm start` and open `http://localhost:8787`, or pass `?relay=https://your-host` |
| Badge says STALE | The relay connection dropped; `EventSource` is reconnecting. Values shown are the last good ones |
| Assistant says it is "outside the knowledge base" | Ask one of the listed topics, or add your own model key in section 9.2 |
| Assistant says the key was rejected (401) | Check the key and that it matches the selected provider; **Forget** returns to the offline knowledge base |
| No ISS passes found | Use **📍 Use my location**, then **Find ISS passes**. Some days have no pass above 10°, and a stale TLE shifts times |
| The page feels slow | Close other tabs; the flat scan mode uses less power than the 3D globe |

---

## For developers

The app is one self-contained file, `index.html` (about 853 kB), with **no build step and no dependencies for
the app itself**. The tooling around it uses Node 20+ and nothing else except `jsdom` for the DOM test.

| File | What it is |
| --- | --- |
| `index.html` | The full app: WebGL globe, Web Audio engine, live-data panels, relay client, assistant |
| `MSB NASA EARTH VIEW – Earth Jukebox.html` | A smaller flat-scan version (lite build) |
| `server/relay.mjs` | Zero-dependency SSE relay + static server |
| `tools/check.mjs` | Static checks: script parsing, id references, i18n completeness, branding, version drift |
| `tools/css-audit.mjs` | Theme checks: brace balance, undefined tokens, dead class selectors, `!important`, missing modes |
| `tools/smoke.mjs` | End-to-end: starts the relay offline and asserts pages, health and SSE frames |
| `tools/dom-test.mjs` | Boots the real page in jsdom with the network disabled and exercises the assistant |

```bash
npm install          # jsdom, for the DOM test only
npm start            # relay + app at http://localhost:8787
npm test             # static checks → CSS audit → relay smoke test → DOM test
```

What `npm test` protects, specifically:

- every inline `<script>` parses, and every `$('id')` points at a real element (no duplicate ids);
- the theme layer is intact: every custom property it reads is defined, every class it styles exists, no
  `!important`, and light, high-contrast, reduced-motion and forced-colours variants are all present;
- all 20 languages carry the same 87 keys;
- no stale event branding ships in any HTML file;
- the footer version, the JS version constant and the README agree;
- the relay serves pages, refuses path traversal, and really emits `hello` + `snapshot` frames;
- the page boots with **no network at all**, gauges start empty, the assistant answers and admits what it does
  not know, a saved key is never written into the DOM, and the document language follows the selector;
- with **no consent record** the page opens no push stream, refuses `fetch` with an honest message, opens the
  terms dialog and raises no uncaught errors.

Rough internals:

- **Rendering:** hand-written WebGL 1 globe (no Three.js), plus a 2D canvas flat scanner and starfield.
- **Audio:** Web Audio API, all synthesised — pads, lead, sub, percussion, convolution reverb, compressor,
  analyser and a recording tap.
- **Data:** direct browser `fetch` to CORS-open public APIs, plus optional SSE from the relay. No proxy, no
  secrets.
- **Astronomy:** Keplerian planet positions, a tilted-dipole field, solar position, TLE parsing and a J2 orbit
  propagator for passes. All calculated in the page.
- **Assistant:** an intent-matched knowledge base grounded on a `context()` snapshot, plus streaming calls to
  OpenAI-compatible / Gemini / Anthropic endpoints using the reader's own key.
- **Publishing:** push to GitHub and enable **Settings → Pages → Deploy from a branch → `main` / root**.
  `.nojekyll` is included so the files with spaces and dashes are served as-is.

Browser support: current Chrome, Edge, Firefox and Safari. Older or headless browsers fall back to the flat
scanner while all sound features keep working.

---

## The other direction: a visual task factory (`vtf/`)

Section 14 computes a number and shows a person the working. `vtf/` turns that around: it *draws*
the figure from a known number, asks a multimodal model to read it back, and scores the answer
against facts the picture was generated from — no model ever grades another model.

```bash
python3 -m vtf.generate --out vtf/out --seed 7 --per-variant 2   # 56 synthetic figures + ground truth
python3 -m vtf.harness  --dataset vtf/out --model oracle         # must be 100 %, or the labels are broken
python3 -m vtf.harness  --dataset vtf/out --model random         # the noise floor
python3 vtf/selftest.py                                          # 55 checks, offline
```

Eight families, each with traps that make the figure harder without making it unanswerable: monthly
PM2.5 bars (inverted axis, log scale, truncated axis), thermal-anomaly maps (inverted colour bar,
decoy halo), colour-bar value grids (sparse ticks, inverted legend), cloud over land (dimmed night
side, clipped object), the day/night terminator (marker near the limb, wide twilight), the
altitude/period curve (swapped axes, log axis, decoy highlight), **ISS sky-pass polar charts**
(rotated, mirrored bearings, a peak near a sector boundary) and **the satellite comparison bars**
(a decoy highlight, a sensor reported in centimetres, axis labels in ES/DE/TR with the
`non_english_label` stratum scored separately). Ground truth comes from the same
constants this page prints: `vtf/selftest.py` re-reads `index.html` and fails if the Earth radius,
μ, the synodic month or the six EPA PM2.5 breakpoints ever drift apart.

Everything is standard-library Python — no Pillow, no numpy, and no API key unless you point the
harness at an OpenAI-compatible endpoint (`VTF_BASE_URL`, `VTF_MODEL`, `VTF_API_KEY`). Unparsed
replies are reported as `unparsed`, never folded into accuracy, and with no endpoint configured the
harness prints an explanation instead of a score; `--dry-run` builds every request and sends
nothing, so the wiring can be checked for free. Details: [`vtf/README.md`](vtf/README.md) and
[`vtf/RUNNING.md`](vtf/RUNNING.md).

## Credits, data and licence

Built by **MSB Creative Studios**. Released under the **MIT licence** — see [`LICENSE`](LICENSE).

With thanks to the public data providers: **NASA** (GIBS, EONET, GISS, Earth Information Center, SVS),
**NOAA** (GOES, Space Weather Prediction Center), **JMA** (Himawari), **USGS** (earthquakes),
**ESA Copernicus**, **Open-Meteo/CAMS** (air quality and weather), **BigDataCloud** (reverse geocoding),
**api.wheretheiss.at** (ISS) and the Mauna Loa CO₂ record.

The four built-in scenes are generated demo visuals inspired by NASA datasets, not raw observations. The app
requests imagery and live data directly from the providers; nothing is stored or resold. Only a public-domain
Natural Earth land mask is bundled inside the file.

Questions, ideas or classroom use: open an issue in this repository.
