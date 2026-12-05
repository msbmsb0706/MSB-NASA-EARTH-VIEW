# Running the harness against a real model

The offline parts need nothing but Python 3. Scoring a model needs one thing: an
**OpenAI-compatible** `/chat/completions` endpoint that accepts images. You set it in your own
shell; no key is stored in this repository and none is printed by the harness.

## 0. Check the wiring first (no key, no network)

```bash
python3 -m vtf.generate --out vtf/out --seed 7 --per-variant 2    # 40 tasks
python3 -m vtf.harness --dataset vtf/out --model openai --dry-run --limit 3
```

You should see `DRY RUN — building requests for 40 tasks, sending nothing` and a table where every
task is `unparsed`. That proves the images are being found, base64-encoded and placed in a valid
payload. It deliberately prints no accuracy.

## 1. Point it at an endpoint

Any of these work, because they all speak the same shape. Use whichever you already have.

```bash
# OpenAI
export VTF_BASE_URL=https://api.openai.com/v1
export VTF_MODEL=gpt-4o-mini
export VTF_API_KEY=sk-...

# OpenRouter (one key, many models)
export VTF_BASE_URL=https://openrouter.ai/api/v1
export VTF_MODEL=anthropic/claude-3.5-sonnet

# Groq / Together / Fireworks — same pattern, their base URL and a vision model id
export VTF_BASE_URL=https://api.groq.com/openai/v1
export VTF_MODEL=meta-llama/llama-4-scout-17b-16e-instruct

# A local server — no account at all
#   ollama serve && ollama pull llava
export VTF_BASE_URL=http://localhost:11434/v1
export VTF_MODEL=llava
export VTF_API_KEY=ollama            # the client requires some value; local servers ignore it
```

Prefer not to export the key? Put it in another variable and point at it:

```bash
export VTF_API_KEY_ENV=MY_KEY_VAR
```

## 2. Run it

```bash
python3 -m vtf.harness --dataset vtf/out --model openai \
  --out results/model.json --report results/model.md
```

Useful flags:

| flag | why |
| --- | --- |
| `--limit 5` | cheap smoke test before spending on 40 calls |
| `--sleep 1.5` | pause between requests when a free tier rate-limits |
| `--model-name <id>` | when the endpoint stores the model separately |

Cost: 40 images at 640×440 plus a short prompt is a few thousand tokens per call — well under a
dollar on most paid endpoints, and free on a local one.

## 3. Read the result honestly

```
tasks: 40 (answered 40, unparsed 0)
accuracy: 62.5 % (95 % Wilson [0.4708, 0.7580]) · chance 0.280
```

- **Compare with chance**, which is printed next to it. 62 % against 28 % is a signal; 34 % against
  28 % is noise.
- **Look at the Wilson interval.** With 40 tasks it is roughly ±13 points; a two-model gap inside
  that is not a result.
- **Look at `by_trap`.** A model that aces the plain variants and collapses on `inverted_colourbar`
  or `swapped_axes` has told you something specific and useful, which an overall score does not.
- **`unparsed` is not wrong.** It means the reply could not be read as a choice (refusal, prose,
  empty). If it is high, the model is not following the format — fix that before comparing it with
  anything.
- **Never quote a dry run, a partial run, or a run where the oracle is not 100 %.** If the oracle is
  imperfect the labels are broken and the whole comparison is void; the harness exits non-zero.

## 4. Sanity-check the whole thing before you submit

```bash
python3 vtf/selftest.py                 # 38 offline checks
python3 -m vtf.harness --dataset vtf/out --model oracle    # must be 100 %
python3 -m vtf.harness --dataset vtf/out --model random    # must sit near chance
```

If those three pass and a model scores meaningfully above chance, the numbers you report are
defensible.

## Troubleshooting

| symptom | cause |
| --- | --- |
| `The openai model needs VTF_BASE_URL, VTF_MODEL and VTF_API_KEY` | one of the three is unset; the message lists what is missing and nothing was run |
| `HTTP 401` / `403` | wrong key, or the key is for a different base URL |
| `HTTP 404` | base URL usually needs `/v1`; a bare host will 404 on `/chat/completions` |
| `HTTP 429` | rate limit — rerun with `--sleep 2`, or use `--limit` |
| every task `unparsed`, notes say `no message in response` | the endpoint is not chat-completions shaped, or the model is text-only |
| `request failed: <urlopen error ...>` | no route to that host from this machine (corporate proxy, offline sandbox) |
| model answers sensibly but scores 25 % | it is ignoring the options and describing the picture; tighten the prompt in `OpenAICompat._payload` |

## Why a sandboxed agent cannot do this for you

An agent sandbox that can only reach package registries cannot talk to a model API, and a key pasted
into chat is a leaked key. Run steps 1–3 on your own machine; the repository, the images, the
ground truth and the scoring all travel with the code.
