# Visual Task Factory

A synthetic-image benchmark that tests whether a multimodal model can **read an Earth-science
figure correctly** — and a harness that scores it, with the noise floor and the label integrity
checked by the same command.

It reuses the app's domain and its arithmetic: the same Kepler orbit formula, the same EPA
breakpoints, the same subsolar geometry that section 14 prints on screen. The difference is the
direction of travel. The app works out a number and shows it to a person; this pipeline *draws*
the figure from a known number and asks a model to read it back.

```
python3 -m vtf.generate --out vtf/out --seed 7     # 28 synthetic figures + ground truth
python3 -m vtf.harness  --dataset vtf/out --model oracle
python3 vtf/selftest.py                            # 55 checks, no network, no keys
```

Python 3 standard library only. No Pillow, no numpy, no API key for the parts that matter.

## The three pieces a track like this asks for

| Requirement | Where it lives |
| --- | --- |
| Synthetic image generation with controlled variation and visual traps | `vtf/render.py` (dependency-free raster + PNG writer), `vtf/families.py` (six families × variants) |
| Question and programmatically verifiable answer pairs | each task's `facts`, plus `vtf/selftest.py::verify_facts`, which recomputes every answer from the facts with code that never saw the builder |
| Model evaluation harness | `vtf/harness.py` — oracle, random, lazy-first baselines and an OpenAI-compatible client; accuracy with Wilson intervals, broken down by family, difficulty and trap |

## The eight families

Each family has a plain variant and deliberately harder ones. A trap may make a task hard; it may
never make it unanswerable — where a legend is inverted, the image is drawn with that same legend.

| Family | Question | Traps |
| --- | --- | --- |
| `chart_monthly` | which month has the highest PM2.5? | inverted y-axis, log scale, truncated axis (asks a difference instead) |
| `map_hotspot` | which marker is closest to the strongest anomaly? | inverted colour bar, decoy halo sized inversely to intensity |
| `grid_value` | what value does the marked cell hold? | sparse ticks, inverted colour bar |
| `cloud_count` | how many cloud clusters sit over land? | a dimmed "night" half, an object clipped by the frame |
| `terminator` | is marker X in daylight? | marker within a few degrees of the terminator, a wide twilight band |
| `orbit_panel` | which altitude has a period closest to 12 h? | swapped axes, log axis, a decoy highlight on the wrong point |
| `iss_pass` | which cardinal direction is the pass's peak nearest? (or: what is its elevation?) | a rotated chart, mirrored bearings, a peak within 6° of a sector boundary, ring interpolation |
| `sat_compare` | which mission gives the sharpest ground detail? | a decoy highlight on the widest bar, one sensor reported in centimetres, an axis label in ES/DE/TR |

Ground truth never comes from the pixels: it comes from the numbers the picture was drawn with.
`terminator` facts carry the marker's latitude, longitude and angular distance to the subsolar
point; `orbit_panel` facts carry the five periods computed from `T = 2π√(a³/μ)`; `cloud_count`
facts carry every cluster centre and every land circle, so the count can be redone by hand;
`iss_pass` facts carry the bearing measured clockwise from north, which is the truth even when the
chart is rotated or mirrored underneath it.

### Languages, and the limit of the font

`sat_compare` renders its axis label in English, Spanish, German or Turkish, and the report breaks
accuracy out under `non_english_label` so "does it read a label it was not trained on" is a number,
not an anecdote. The renderer has its own 5×7 bitmap font with accents (Á É Í Ó Ú Ä Ö Ü Ñ Ç Ş Ğ İ),
because shipping a real font file is a licensing and binary-asset decision this repository does not
make for you.

**Non-Latin scripts are therefore not supported, and the pipeline refuses rather than faking them.**
`Canvas.text()` records every character the font cannot draw in `canvas.missing`, and
`vtf/selftest.py` fails if that set is ever non-empty — so a Tamil or Devanagari label becomes a
failing test, never a row of tofu boxes that silently ruins a task. (Writing that check immediately
caught a stray `;` in two subtitles.) If you want Tamil/Hindi tasks, add a font to `vtf/render.py`
and a shaper — until then, this pipeline sticks to what it can actually draw.

## Dataset format

`vtf/out/dataset.jsonl`, one task per line:

```json
{"id": "chart_monthly-reversed-7001", "image": "images/chart_monthly-reversed-7001.png",
 "sha256": "…", "family": "chart_monthly", "variant": "reversed", "difficulty": "medium",
 "traps": ["inverted_y_axis"], "prompt": "Note the direction of the vertical axis. Which month has the highest PM2.5 concentration?",
 "choices": ["MAR", "DEC", "FEB", "JUN", "JAN"], "answer_index": 3, "answer": "JUN",
 "facts": {"months": ["MAR", "DEC", "FEB", "JUN", "JAN"], "values_ug_m3": [63, 62, 54, 118, 58],
           "axis_base": 0, "axis_top": 125, "peak_month": "JUN"},
 "seed": 7001, "generator": "vtf-1.0"}
```

`manifest.json` adds counts by family, difficulty and trap, plus the dataset checksum.

## Models

```
--model oracle     reads the label; must be 100 % or the run is void
--model random     uniform guesses; the noise floor
--model first      always "A"; the laziest baseline worth measuring
--model openai     any OpenAI-compatible chat-completions endpoint that accepts images
```

The OpenAI-compatible client is configured by environment variables only — no key lives in this
repository:

```
export VTF_BASE_URL=https://api.openai.com/v1
export VTF_MODEL=gpt-4o-mini
export VTF_API_KEY=...
python3 -m vtf.harness --dataset vtf/out --model openai --out results/gpt-4o-mini.json --report results/gpt-4o-mini.md
```

Without those variables the harness exits with an explanation and **prints no score**, rather than
inventing one. `--dry-run` builds every request and sends nothing — no key needed — which is the
cheapest way to check the wiring before spending on calls. Provider recipes, cost and
troubleshooting: [`RUNNING.md`](RUNNING.md). Replies it cannot parse are counted as `unparsed`, never folded silently into
accuracy, and the report always shows the chance level next to the result.

## What the self-test proves

`python3 vtf/selftest.py` runs offline (55 checks):

- every answer is recomputable from `facts` alone (independent code, not the builder);
- the same seed gives byte-identical PNGs and identical facts; a different seed does not;
- every file is a valid PNG with real contrast, and the day/night task really contains lit and
  unlit pixels;
- the oracle scores 100 % and the random model sits at chance;
- `vtf/science.py` still agrees with `index.html` on the Earth radius, μ, the synodic month and the
  six EPA PM2.5 breakpoints — so the benchmark cannot drift away from the page it came from.

## Honest limits

- **Synthetic, not satellite.** These are figures with the same grammar as the app's canvases, not
  NASA imagery. No proprietary or redistributed scenes, and no claim that a model which reads them
  can read a real MODIS scene.
- **Twenty-eight tasks is a smoke test, not a leaderboard.** `--per-variant 5` gives 140; the
  Wilson interval in the report says how little a few dozen tasks can prove.
- **Answers are exact by construction.** No LLM is used as a judge anywhere — the truth comes from
  the generator, which is the only reason the scores mean anything.
- **One correct option.** Every question is multiple-choice with exactly one right answer, so a
  model's calibration and its free-text reasoning are not measured here.

## Adding a family

Write `def my_family(rng, variant)` returning a task via `_task(canvas, family, variant, prompt,
choices, answer_index, facts, traps, difficulty)`, add it to `FAMILIES` and `BUILDERS`, then add a
recomputation branch to `verify_facts`. If the answer cannot be recomputed from `facts`, the family
does not belong in the benchmark.
