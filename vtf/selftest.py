"""Self-test for the visual task factory.

    python3 vtf/selftest.py

Proves the properties the benchmark claims, rather than asserting them in prose:

1. every answer is recomputable from `facts` alone, by independent code;
2. the same seed produces byte-identical images and dataset;
3. images are not blank, and the day/night family really has lit and dark pixels;
4. the oracle scores 100 % and a random model sits at chance;
5. the constants in `vtf/science.py` still match the ones in `index.html`.
"""

from __future__ import annotations

import os
import sys

if __package__ in (None, ""):                      # allow `python3 vtf/<file>.py`
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    __package__ = "vtf"

import hashlib
import json
import math
import os
import re
import sys
import tempfile

from . import families, harness, science

problems = []
checks = 0


def check(condition, label):
    global checks
    checks += 1
    if condition:
        print("  ok  " + label)
    else:
        print("  ✗   " + label)
        problems.append(label)


def _sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


# ---------------------------------------------------------------- 1. answers


def verify_facts(rec):
    """Recompute the answer from the facts, with code that never saw the builder."""
    fam, facts, answer = rec["family"], rec["facts"], rec["answer"]
    if fam == "chart_monthly":
        if "peak_month" in facts:
            i = max(range(len(facts["values_ug_m3"])), key=lambda k: facts["values_ug_m3"][k])
            return facts["months"][i] == answer
        diff = max(facts["values_ug_m3"]) - min(facts["values_ug_m3"])
        return facts["difference"] == diff and str(diff) in answer
    if fam == "grid_value":
        return int(round(facts["true_value"] / 10.0) * 10) == int(answer)
    if fam == "cloud_count":
        recount = 0
        for cl in facts["clusters"]:
            if any(math.hypot(cl["x"] - L["cx"], cl["y"] - L["cy"]) <= L["r"] for L in facts["land_circles"]):
                recount += 1
        return recount == facts["clusters_over_land"] == int(answer)
    if fam == "terminator":
        sub = science.subsolar_point(facts["day_of_year"], facts["utc_hour"])
        p1, p2 = math.radians(facts["marker_lat"]), math.radians(sub["declination_deg"])
        dl = math.radians(facts["marker_lon"] - sub["longitude_deg"])
        cosang = math.sin(p1) * math.sin(p2) + math.cos(p1) * math.cos(p2) * math.cos(dl)
        ang = math.degrees(math.acos(max(-1.0, min(1.0, cosang))))
        return abs(ang - facts["angular_distance_deg"]) < 1.0 and (ang < 90) == (answer == "day side")
    if fam == "orbit_panel":
        periods = [science.orbit(h)["period_h"] for h in facts["altitudes_km"]]
        i = min(range(len(periods)), key=lambda k: abs(periods[k] - 12.0))
        return facts["altitudes_km"][i] == facts["closest_to_12h"] and answer.startswith(str(facts["closest_to_12h"]))
    if fam == "iss_pass":
        if facts.get("question_type") == "elevation":
            return int(answer.rstrip("°")) == facts["peak_elevation_deg"]
        return families._cardinal(facts["peak_azimuth_deg"]) == facts["nearest_cardinal"] == answer
    if fam == "sat_compare":
        i = min(range(len(facts["values_metres"])), key=lambda k: facts["values_metres"][k])
        conv = [v / 100.0 if u == "CM" else float(v)
                for v, u in zip(facts["values_shown"], facts["units"])]
        return (facts["missions"][i] == facts["best_mission"] == answer
                and conv == [float(v) for v in facts["values_metres"]])
    if fam == "map_hotspot":
        best = min(facts["markers"],
                   key=lambda m: (m["x"] - facts["target_pixel"]["x"]) ** 2 + (m["y"] - facts["target_pixel"]["y"]) ** 2)
        return best["label"] == facts["nearest_marker"] == answer
    return False


# ---------------------------------------------------------------- 2. app parity


def verify_app_parity():
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "index.html")
    if not os.path.exists(path):
        check(False, "index.html is present for the parity check")
        return
    with open(path, encoding="utf-8") as fh:
        html = fh.read()
    check("const R_EARTH = 6371.0" in html, "app and vtf agree on Earth radius")
    check("const MU = 398600.4418" in html, "app and vtf agree on the gravitational parameter")
    check("const SYNODIC = 29.530588853" in html, "app and vtf agree on the synodic month")
    start = html.find("const PM_BREAKS = [")
    block = html[start:html.find("];", start)] if start >= 0 else ""
    rows = re.findall(r"\[([\d.]+),\s*([\d.]+),\s*(\d+),\s*(\d+),\s*'", block)
    parsed = [(float(a), float(b), int(c), int(d)) for a, b, c, d in rows]
    check(parsed == list(science.PM_BREAKS), "app and vtf agree on the EPA PM2.5 breakpoints (%d rows)" % len(parsed))
    check(science.aqi_from_pm25(35)["aqi"] == 99, "the app's AQI example still holds: PM2.5 35 -> 99")
    check(abs(science.orbit(400)["period_min"] - 92.4) < 0.1, "the app's orbit example still holds: 400 km -> 92.4 min")
    check(abs(science.orbit(35786)["period_h"] - 23.93) < 0.02, "geostationary altitude is one sidereal day")


# ---------------------------------------------------------------- 3. main


def main() -> int:
    print("vtf selftest")

    print("\n-- facts are the answer key")
    with tempfile.TemporaryDirectory() as tmp:
        records = _generate(tmp, seed=11)
        for rec in records:
            check(verify_facts(rec), "%s: answer recomputed from facts" % rec["id"])

    print("\n-- determinism")
    with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b, tempfile.TemporaryDirectory() as c:
        ra = _generate(a, seed=11)
        rb = _generate(b, seed=11)
        rc = _generate(c, seed=12)
        check([r["sha256"] for r in ra] == [r["sha256"] for r in rb], "same seed -> identical images")
        check([r["facts"] for r in ra] == [r["facts"] for r in rb], "same seed -> identical facts")
        check([r["sha256"] for r in ra] != [r["sha256"] for r in rc], "a different seed changes the images")

        print("\n-- images are real")
        blank = [r["id"] for r in ra if _variance(os.path.join(a, r["image"])) < 4.0]
        check(not blank, "every image has contrast (%d blank)" % len(blank))
        sig = [r["id"] for r in ra if open(os.path.join(a, r["image"]), "rb").read(8) != b"\x89PNG\r\n\x1a\n"]
        check(not sig, "every file is a PNG")
        check(all(_sha(os.path.join(a, r["image"])) == r["sha256"] for r in ra), "manifest checksums match the files")
        print("\n-- every character can be drawn")
        tofu = {}
        for rec in ra:
            built = families.build(rec["family"], rec["variant"], rec["seed"])
            if built["canvas"].missing:
                tofu[rec["id"]] = sorted(built["canvas"].missing)
        check(not tofu, "no task asks the font for a glyph it lacks (%s)" % (tofu or "none"))

        langs = sorted({r["facts"]["language"] for r in ra if r["family"] == "sat_compare"})
        check(len(langs) >= 1, "the satellite card carries a language label (%s)" % ", ".join(langs))
        sat = [r for r in ra if r["family"] == "sat_compare"]
        check(all(r["facts"]["axis_label"] for r in sat), "each of them has a readable axis label")

        term = [r for r in ra if r["family"] == "terminator"]
        check(bool(term) and _has_day_and_night(os.path.join(a, term[0]["image"])),
              "the terminator task really contains lit and unlit pixels")

        print("\n-- harness")
        tasks = harness.load_dataset(a)
        oracle_rows = harness.run(tasks, harness.Oracle())
        oracle = harness.summarise(oracle_rows)
        check(oracle["accuracy"] == 1.0, "oracle scores 100 %% (%.3f)" % oracle["accuracy"])
        rnd = harness.summarise(harness.run(tasks, harness.RandomModel(3)))
        check(abs(rnd["accuracy"] - rnd["chance"]) < 0.30,
              "random sits near chance (%.2f vs %.2f)" % (rnd["accuracy"], rnd["chance"]))
        first = harness.summarise(harness.run(tasks, harness.FirstChoice()))
        check(first["accuracy"] is not None, "the lazy baseline reports a number")
        check(all(r["unparsed"] == 0 for r in oracle_rows), "no oracle reply is unparsed")

        print("\n-- request building without a network or a key")
        dry = harness.OpenAICompat(dry_run=True)
        payload = dry._payload(tasks[0])
        url = payload["messages"][0]["content"][1]["image_url"]["url"]
        check(url.startswith("data:image/png;base64,"), "the image travels as a PNG data URL")
        check(len(url) > 2000, "and it carries real bytes (%d chars)" % len(url))
        check(tasks[0]["prompt"] in payload["messages"][0]["content"][0]["text"],
              "the prompt reaches the model unchanged")
        check(all(("%s. %s" % (harness.LETTERS[i], c)) in payload["messages"][0]["content"][0]["text"]
                  for i, c in enumerate(tasks[0]["choices"])), "every option is offered with a letter")
        dry_rows = harness.run(tasks[:2], dry)
        check(all(r["unparsed"] for r in dry_rows), "a dry run answers nothing, so it cannot be scored")
        check(harness.summarise(dry_rows)["accuracy"] is None, "and its accuracy is None, not zero")

    print("\n-- the benchmark and the app agree")
    verify_app_parity()

    print()
    if problems:
        print("%d problem(s)" % len(problems))
        return 1
    print("all %d checks passed" % checks)
    return 0


def _generate(out_dir, seed):
    from . import generate
    records = generate.build_dataset(out_dir, seed, 1)
    generate.write_dataset(out_dir, records, seed, 1)
    return records


def _variance(path):
    """Crude contrast measure straight from the compressed PNG's raw bytes."""
    import zlib
    data = open(path, "rb").read()
    start = data.find(b"IDAT")
    if start < 0:
        return 0.0
    raw = zlib.decompress(data[start + 4:start + 4 + int.from_bytes(data[start - 4:start], "big")])
    # filter byte per row, then RGB triples
    width = int.from_bytes(data[16:20], "big")
    stride = width * 3 + 1
    vals = bytearray()
    for y in range(0, len(raw), stride):
        vals += raw[y + 1:y + stride]
    if not vals:
        return 0.0
    mean = sum(vals) / len(vals)
    return sum(abs(v - mean) for v in vals) / len(vals)


def _has_day_and_night(path):
    import zlib
    data = open(path, "rb").read()
    start = data.find(b"IDAT")
    raw = zlib.decompress(data[start + 4:start + 4 + int.from_bytes(data[start - 4:start], "big")])
    green = [raw[i + 1] for i in range(0, len(raw) - 3, 3)]
    return max(green) > 120 and min(green) < 40


if __name__ == "__main__":
    sys.exit(main())
