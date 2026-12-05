"""Model evaluation harness for the synthetic visual task set.

    python3 -m vtf.harness --dataset vtf/out --model oracle
    python3 -m vtf.harness --dataset vtf/out --model random --seed 3
    python3 -m vtf.harness --dataset vtf/out --model openai --model-name gpt-4o-mini

Two things make the numbers trustworthy rather than decorative:

* `oracle` answers from `facts`/`answer` and must score 100 %. If it does not,
  the harness or the labels are broken and the run is void.
* `random` answers uniformly and must score about 1/choices. It is the noise
  floor; a model near it has not demonstrated the skill.

Unanswered or unparseable responses are counted as `unparsed`, separately from
`wrong`, and are never silently folded into accuracy. If no model is configured
the run says so and exits non-zero instead of printing a plausible score.
"""

from __future__ import annotations

import os
import sys

if __package__ in (None, ""):                      # allow `python3 vtf/<file>.py`
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    __package__ = "vtf"

import argparse
import base64
import json
import random
import re
import time
import urllib.error
import urllib.request

LETTERS = "ABCDEFGH"


# ---------------------------------------------------------------- dataset


def load_dataset(path: str):
    """Accept a directory (with dataset.jsonl) or the jsonl file itself."""
    jsonl = os.path.join(path, "dataset.jsonl") if os.path.isdir(path) else path
    base = os.path.dirname(os.path.abspath(jsonl))
    tasks = []
    with open(jsonl, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            rec["_path"] = os.path.join(base, rec["image"])
            tasks.append(rec)
    return tasks


# ---------------------------------------------------------------- models


class Model:
    name = "abstract"

    def answer(self, task) -> dict:
        """Return {'choice': int|None, 'raw': str, 'note': str}."""
        raise NotImplementedError


class Oracle(Model):
    name = "oracle"

    def answer(self, task):
        idx = task["answer_index"]
        return {"choice": idx, "raw": LETTERS[idx], "note": "answered from the label, not the image"}


class RandomModel(Model):
    name = "random"

    def __init__(self, seed: int = 0):
        self.rng = random.Random(seed)

    def answer(self, task):
        idx = self.rng.randrange(len(task["choices"]))
        return {"choice": idx, "raw": LETTERS[idx], "note": "uniform guess"}


class FirstChoice(Model):
    """Always the first option — the laziest baseline worth measuring."""
    name = "first"

    def answer(self, task):
        return {"choice": 0, "raw": "A", "note": "always A"}


def _parse_choice(text: str, n: int):
    """Pull a letter or an option number out of a free-form model reply."""
    if not text:
        return None
    text = text.strip()
    m = re.match(r"^\s*\(?([A-Ha-h])\)?\b", text)
    if m:
        idx = LETTERS.index(m.group(1).upper())
        return idx if idx < n else None
    m = re.search(r"\b([1-6])\b", text)
    if m:
        idx = int(m.group(1)) - 1
        return idx if 0 <= idx < n else None
    return None


class OpenAICompat(Model):
    """Any OpenAI-compatible chat-completions endpoint that accepts images.

    Configured entirely by environment variables so no key is ever stored here:
        VTF_BASE_URL   e.g. https://api.openai.com/v1
        VTF_MODEL      e.g. gpt-4o-mini
        VTF_API_KEY    the key (or set VTF_API_KEY_ENV to read another variable)
    """

    name = "openai"

    def __init__(self, model_name=None, base_url=None, api_key=None, timeout=60, dry_run=False):
        self.base_url = (base_url or os.environ.get("VTF_BASE_URL") or "").rstrip("/")
        self.model_name = model_name or os.environ.get("VTF_MODEL") or ""
        key_env = os.environ.get("VTF_API_KEY_ENV", "VTF_API_KEY")
        self.api_key = api_key or os.environ.get(key_env) or ""
        self.timeout = timeout
        self.dry_run = dry_run
        if dry_run:
            self.base_url = self.base_url or "https://example.invalid/v1"
            self.model_name = self.model_name or "dry-run-model"
            return
        if not (self.base_url and self.model_name and self.api_key):
            raise SystemExit(
                "The openai model needs VTF_BASE_URL, VTF_MODEL and VTF_API_KEY "
                "(any OpenAI-compatible endpoint). Nothing was run, and no score was invented.\n"
                "Example:\n  export VTF_BASE_URL=https://api.openai.com/v1 VTF_MODEL=gpt-4o-mini "
                "VTF_API_KEY=...\n  python3 -m vtf.harness --dataset vtf/out --model openai")

    def _payload(self, task):
        with open(task["_path"], "rb") as fh:
            b64 = base64.b64encode(fh.read()).decode("ascii")
        options = "\n".join("%s. %s" % (LETTERS[i], c) for i, c in enumerate(task["choices"]))
        prompt = (task["prompt"] + "\n\nOptions:\n" + options
                  + "\n\nAnswer with the single letter of the best option and nothing else.")
        return {
            "model": self.model_name,
            "temperature": 0,
            "max_tokens": 16,
            "messages": [{
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": "data:image/png;base64," + b64}},
                ],
            }],
        }

    def answer(self, task):
        if self.dry_run:
            payload = self._payload(task)
            url = payload["messages"][0]["content"][1]["image_url"]["url"]
            kb = (len(url) - len("data:image/png;base64,")) * 3 / 4 / 1024
            return {"choice": None, "raw": "",
                    "note": "dry run: payload built, image %.0f kB, nothing sent" % kb}
        body = json.dumps(self._payload(task)).encode("utf-8")
        req = urllib.request.Request(
            self.base_url + "/chat/completions", data=body,
            headers={"Content-Type": "application/json", "Authorization": "Bearer " + self.api_key})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as res:
                data = json.loads(res.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            detail = err.read().decode("utf-8", "replace")[:200]
            return {"choice": None, "raw": "", "note": "HTTP %d: %s" % (err.code, detail)}
        except Exception as err:                                   # noqa: BLE001 - report, never crash
            return {"choice": None, "raw": "", "note": "request failed: %s" % err}
        try:
            text = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            return {"choice": None, "raw": json.dumps(data)[:200], "note": "no message in response"}
        if isinstance(text, list):                                  # some providers return parts
            text = " ".join(part.get("text", "") for part in text if isinstance(part, dict))
        return {"choice": _parse_choice(text, len(task["choices"])), "raw": (text or "")[:120],
                "note": "parsed" if text else "empty reply"}


# ---------------------------------------------------------------- scoring


def wilson(successes: int, n: int, z: float = 1.96):
    if n == 0:
        return (0.0, 0.0)
    p = successes / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def run(tasks, model, limit=None, sleep=0.0):
    rows = []
    for i, task in enumerate(tasks):
        if limit and i >= limit:
            break
        reply = model.answer(task)
        choice = reply.get("choice")
        correct = choice == task["answer_index"]
        rows.append({
            "id": task["id"],
            "family": task["family"],
            "variant": task["variant"],
            "difficulty": task["difficulty"],
            "traps": task["traps"],
            "choices": len(task["choices"]),
            "expected": task["answer"],
            "got": (task["choices"][choice] if isinstance(choice, int) and 0 <= choice < len(task["choices"]) else None),
            "choice": choice,
            "correct": bool(correct),
            "unparsed": choice is None,
            "raw": reply.get("raw", ""),
            "note": reply.get("note", ""),
        })
        if sleep:
            time.sleep(sleep)
    return rows


def summarise(rows):
    answered = [r for r in rows if not r["unparsed"]]
    correct = sum(1 for r in answered if r["correct"])
    unparsed = len(rows) - len(answered)

    def bucket(key):
        out = {}
        for r in rows:
            keys = r[key] if isinstance(r[key], list) else [r[key] or "none"]
            for k in keys:
                b = out.setdefault(k, {"n": 0, "correct": 0, "unparsed": 0})
                b["n"] += 1
                b["correct"] += 1 if (r["correct"] and not r["unparsed"]) else 0
                b["unparsed"] += 1 if r["unparsed"] else 0
        return out

    lo, hi = wilson(correct, len(answered))
    return {
        "n": len(rows),
        "answered": len(answered),
        "unparsed": unparsed,
        "correct": correct,
        "accuracy": round(correct / len(answered), 4) if answered else None,
        "wilson95": [round(lo, 4), round(hi, 4)],
        "chance": round(sum(1.0 / r["choices"] for r in rows) / len(rows), 4) if rows else None,
        "by_family": {k: _pct(v) for k, v in sorted(bucket("family").items())},
        "by_difficulty": {k: _pct(v) for k, v in sorted(bucket("difficulty").items())},
        "by_trap": {k: _pct(v) for k, v in sorted(bucket("traps").items())},
        "failures": [{"id": r["id"], "expected": r["expected"], "got": r["got"], "raw": r["raw"]}
                     for r in rows if not r["correct"]][:20],
    }


def _pct(b):
    answered = b["n"] - b["unparsed"]
    return {"n": b["n"], "correct": b["correct"], "unparsed": b["unparsed"],
            "accuracy": round(b["correct"] / answered, 4) if answered else None}


def report(summary, model_name, dataset, out_path=None):
    lines = []
    lines.append("# Visual task factory — evaluation report")
    lines.append("")
    lines.append("- model: `%s`" % model_name)
    lines.append("- dataset: `%s`" % dataset)
    lines.append("- tasks: %d (answered %d, unparsed %d)"
                 % (summary["n"], summary["answered"], summary["unparsed"]))
    acc = summary["accuracy"]
    lines.append("- accuracy: %s (95%% Wilson %s) · chance %.3f"
                 % ("—" if acc is None else "%.1f %%" % (acc * 100),
                    summary["wilson95"], summary["chance"]))
    lines.append("")
    for title, key in (("By family", "by_family"), ("By difficulty", "by_difficulty"), ("By trap", "by_trap")):
        lines.append("## " + title)
        lines.append("")
        lines.append("| bucket | n | correct | unparsed | accuracy |")
        lines.append("| --- | --- | --- | --- | --- |")
        for name, b in summary[key].items():
            lines.append("| %s | %d | %d | %d | %s |" % (
                name, b["n"], b["correct"], b["unparsed"],
                "—" if b["accuracy"] is None else "%.0f %%" % (b["accuracy"] * 100)))
        lines.append("")
    if summary["failures"]:
        lines.append("## First failures")
        lines.append("")
        for f in summary["failures"][:10]:
            lines.append("- `%s` — expected **%s**, got %s" % (f["id"], f["expected"], f["got"]))
        lines.append("")
    text = "\n".join(lines)
    if out_path:
        with open(out_path, "w", encoding="utf-8") as fh:
            fh.write(text)
    return text


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Score a multimodal model on the synthetic tasks.")
    ap.add_argument("--dataset", default="vtf/out")
    ap.add_argument("--model", default="oracle", choices=["oracle", "random", "first", "openai"])
    ap.add_argument("--model-name", default=None)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--sleep", type=float, default=0.0, help="seconds between requests")
    ap.add_argument("--dry-run", action="store_true",
                    help="build the request for every task and send nothing (no key needed)")
    ap.add_argument("--out", default=None, help="write results JSON here")
    ap.add_argument("--report", default=None, help="write a markdown report here")
    args = ap.parse_args(argv)

    tasks = load_dataset(args.dataset)
    if not tasks:
        print("no tasks found in", args.dataset)
        return 2

    if args.model == "oracle":
        model = Oracle()
    elif args.model == "random":
        model = RandomModel(args.seed)
    elif args.model == "first":
        model = FirstChoice()
    else:
        model = OpenAICompat(args.model_name, dry_run=args.dry_run)
        if args.dry_run:
            print("DRY RUN — building requests for %d tasks, sending nothing. "
                  "There is no accuracy here by design.\n" % len(tasks))

    started = time.time()
    rows = run(tasks, model, args.limit, args.sleep)
    summary = summarise(rows)
    summary.update({"model": model.name, "model_name": getattr(model, "model_name", None),
                    "dataset": os.path.abspath(args.dataset), "seconds": round(time.time() - started, 2),
                    "rows": rows})

    text = report(summary, args.model_name or model.name, args.dataset, args.report)
    print(text)

    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(summary, fh, indent=2)

    if getattr(model, "dry_run", False):
        print("Dry run complete: %d payloads built, 0 requests sent. "
              "Set VTF_API_KEY (and VTF_BASE_URL, VTF_MODEL) to score a real model."
              % summary["n"])

    # An oracle that is not perfect means the labels or the harness are broken.
    if model.name == "oracle" and summary["accuracy"] != 1.0:
        print("ORACLE FAILED — labels and task data disagree; no model result is meaningful.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
