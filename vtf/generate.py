"""Build the synthetic visual-task dataset.

    python3 -m vtf.generate --out vtf/out --seed 7

Writes `images/*.png`, `dataset.jsonl` (one task per line) and `manifest.json`
(counts, seed, checksums). Every task is reproducible: the same seed and the
same variant always produce the same bytes, which `vtf/selftest.py` proves.
"""

from __future__ import annotations

import os
import sys

if __package__ in (None, ""):                      # allow `python3 vtf/<file>.py`
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    __package__ = "vtf"

import argparse
import hashlib
import json
import os
import sys

from . import families

VERSION = "vtf-1.0"


def _sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(65536), b""):
            h.update(block)
    return h.hexdigest()


def build_dataset(out_dir: str, seed: int = 7, per_variant: int = 1, only=None):
    """Render every family × variant × seed and return the task records."""
    os.makedirs(os.path.join(out_dir, "images"), exist_ok=True)
    records = []
    index = 0
    for family, variants in families.FAMILIES.items():
        if only and family not in only:
            continue
        for variant in variants:
            for rep in range(per_variant):
                task_seed = seed * 1000 + rep * 37 + index
                task = families.build(family, variant, task_seed)
                tid = "%s-%s-%04d" % (family, variant, task_seed)
                rel = os.path.join("images", tid + ".png")
                path = os.path.join(out_dir, rel)
                task["canvas"].save(path)
                record = {
                    "id": tid,
                    "image": rel,
                    "sha256": _sha256(path),
                    "family": family,
                    "variant": variant,
                    "difficulty": task["difficulty"],
                    "traps": task["traps"],
                    "prompt": task["prompt"],
                    "choices": task["choices"],
                    "answer_index": task["answer_index"],
                    "answer": task["answer"],
                    "facts": task["facts"],
                    "seed": task_seed,
                    "generator": VERSION,
                }
                records.append(record)
                index += 1
    return records


def write_dataset(out_dir: str, records, seed: int, per_variant: int) -> dict:
    jsonl = os.path.join(out_dir, "dataset.jsonl")
    with open(jsonl, "w", encoding="utf-8") as fh:
        for rec in records:
            fh.write(json.dumps(rec, sort_keys=True) + "\n")

    by_family, by_trap, by_difficulty = {}, {}, {}
    for rec in records:
        by_family[rec["family"]] = by_family.get(rec["family"], 0) + 1
        by_difficulty[rec["difficulty"]] = by_difficulty.get(rec["difficulty"], 0) + 1
        for trap in rec["traps"] or ["none"]:
            by_trap[trap] = by_trap.get(trap, 0) + 1

    manifest = {
        "generator": VERSION,
        "seed": seed,
        "per_variant": per_variant,
        "count": len(records),
        "by_family": by_family,
        "by_trap": by_trap,
        "by_difficulty": by_difficulty,
        "dataset_sha256": _sha256(jsonl),
        "tasks": [{"id": r["id"], "sha256": r["sha256"]} for r in records],
    }
    with open(os.path.join(out_dir, "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2, sort_keys=True)
    return manifest


def validate(records) -> list:
    """Cheap structural checks; returns a list of problems (empty is good)."""
    problems = []
    seen = set()
    for rec in records:
        if rec["id"] in seen:
            problems.append("duplicate id " + rec["id"])
        seen.add(rec["id"])
        n = len(rec["choices"])
        if not 2 <= n <= 6:
            problems.append("%s: %d choices" % (rec["id"], n))
        if not 0 <= rec["answer_index"] < n:
            problems.append("%s: answer_index out of range" % rec["id"])
        if rec["choices"][rec["answer_index"]] != rec["answer"]:
            problems.append("%s: answer does not match answer_index" % rec["id"])
        if len(set(rec["choices"])) != n:
            problems.append("%s: duplicate choices" % rec["id"])
        if not rec["facts"]:
            problems.append("%s: no facts to verify against" % rec["id"])
        if not rec["prompt"].strip().endswith("?"):
            problems.append("%s: prompt is not a question" % rec["id"])
    return problems


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Generate the synthetic visual task set.")
    ap.add_argument("--out", default="vtf/out")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--per-variant", type=int, default=1)
    ap.add_argument("--family", action="append", help="restrict to a family (repeatable)")
    args = ap.parse_args(argv)

    records = build_dataset(args.out, args.seed, args.per_variant, args.family)
    problems = validate(records)
    manifest = write_dataset(args.out, records, args.seed, args.per_variant)

    print("wrote %d tasks to %s" % (len(records), args.out))
    for family, count in sorted(manifest["by_family"].items()):
        print("  %-14s %d" % (family, count))
    print("  difficulty:", ", ".join("%s %d" % kv for kv in sorted(manifest["by_difficulty"].items())))
    print("  traps:", ", ".join("%s %d" % kv for kv in sorted(manifest["by_trap"].items())))
    if problems:
        print("\n%d structural problem(s):" % len(problems))
        for p in problems[:10]:
            print("  ✗", p)
        return 1
    print("  structure: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
