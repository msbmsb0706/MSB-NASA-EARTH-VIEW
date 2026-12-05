"""Six families of synthetic Earth-science visual tasks.

Each builder takes a seeded `random.Random` and a variant name and returns one
task: a rendered canvas, a question, four or five choices, the correct index,
and the facts the generator used. The facts are the answer key — they are not
derived from the pixels, the pixels were derived from them.

The families are the visual grammar of the MSB Earth View app: monthly bars of
air quality, thermal-anomaly maps, colour bars, cloud over land, the day/night
terminator, and the altitude/period curve from section 14.

Fairness rule used throughout: a trap may make a task hard, it may never make
it unanswerable. Where a legend is inverted, the image is *drawn* with that same
inverted legend, so the correct answer is always recoverable from what is shown.
"""

from __future__ import annotations

import math
import random

from . import science
from .render import (Canvas, GRID, INK, LAND, MUTED, PANEL, SEA,
                     THERMAL, WHITE, text_width)

W, H = 640, 440
MONTHS = ("JAN", "FEB", "MAR", "APR", "MAY", "JUN",
          "JUL", "AUG", "SEP", "OCT", "NOV", "DEC")

AXIS = (70, 86, 110)
BAR = (58, 148, 210)
WARN = (232, 168, 96)
HILITE = (250, 220, 120)


# ---------------------------------------------------------------- chrome


def _frame(canvas: Canvas, title: str, subtitle: str = "") -> None:
    canvas.fill_rect(0, 0, W - 1, H - 1, PANEL)
    canvas.fill_rect(0, 0, W - 1, 32, (18, 26, 42))
    canvas.text(16, 10, title, INK, 2)
    if subtitle:
        canvas.text(16, 42, subtitle, MUTED, 1)
    canvas.text(W - 122, H - 13, "SYNTHETIC FIGURE", (58, 72, 96), 1)


def _colorbar(canvas: Canvas, x: int, y: int, w: int, h: int, lut,
              top_label: str, bottom_label: str, inverted: bool = False) -> None:
    """Vertical legend. `inverted=True` puts the high end of `lut` at the top.

    Callers pass the *same* LUT the field was drawn with, and set `inverted`
    from that LUT's direction — so the legend can never disagree with the map.
    """
    for j in range(h):
        t = j / (h - 1)
        if inverted:
            t = 1 - t
        canvas.hline(x, x + w - 1, y + j, lut[int(round(t * (len(lut) - 1)))])
    canvas.rect(x - 1, y - 1, x + w, y + h, AXIS)
    canvas.text(x - 4, y - 12, top_label, MUTED, 1)
    canvas.text(x - 4, y + h + 4, bottom_label, MUTED, 1)


def _task(canvas, family, variant, prompt, choices, answer_index, facts, traps, difficulty):
    return {
        "family": family,
        "variant": variant,
        "canvas": canvas,
        "prompt": prompt,
        "choices": choices,
        "answer_index": answer_index,
        "answer": choices[answer_index],
        "facts": facts,
        "traps": traps,
        "difficulty": difficulty,
    }


def _shuffle_answer(rng, answer, pool, want=4):
    pool = [p for p in pool if p != answer]
    rng.shuffle(pool)
    choices = [answer] + pool[:want - 1]
    rng.shuffle(choices)
    return choices, choices.index(answer)


# ---------------------------------------------------------------- F1: monthly bars


def chart_monthly(rng: random.Random, variant: str = "plain") -> dict:
    months = rng.sample(MONTHS, 5)
    values = rng.sample(range(18, 92, 6), 5)
    peak = rng.randrange(5)
    values[peak] = max(values) + rng.randrange(14, 34)   # one clear maximum
    low = min(range(5), key=lambda i: values[i])
    axis_top = math.ceil(max(values) / 25.0) * 25
    base = 0 if variant != "truncated" else max(0, math.floor((min(values) - 8) / 10.0) * 10)
    if axis_top - base < 30:
        axis_top = base + 40

    c = Canvas(W, H)
    _frame(c, "PM2.5 BY MONTH", "ug/m3, five months")
    x0, x1, y0, y1 = 96, 556, 104, 368
    c.vline(x0, y0, y1, AXIS)
    c.hline(x0, x1, y1, AXIS)
    c.text(x0 - 40, y0 - 28, "UG/M3", MUTED, 1)

    log = variant == "log"
    inverted = variant == "reversed"
    lo_log = math.log10(max(10, base or 10))
    hi_log = math.log10(axis_top)

    def frac(v: float) -> float:
        if log:
            return (math.log10(max(1.0, v)) - lo_log) / (hi_log - lo_log)
        return (v - base) / float(axis_top - base)

    steps = 4 if log else 5
    for s in range(steps + 1):
        t = s / steps
        if log:
            val = 10 ** (lo_log + t * (hi_log - lo_log))
            y = y1 - int(round(t * (y1 - y0)))
        else:
            val = base + t * (axis_top - base)
            y = (y0 + int(round(t * (y1 - y0)))) if inverted else (y1 - int(round(t * (y1 - y0))))
        c.hline(x0 + 1, x1 - 1, y, GRID)
        c.text(x0 - 52, y - 3, "%d" % round(val), MUTED, 1)

    slot = (x1 - x0 - 30) / 5.0
    bar_w = int(slot * 0.6)
    for i, (m, v) in enumerate(zip(months, values)):
        cx = int(x0 + 18 + slot * (i + 0.5))
        f = max(0.03, min(1.0, frac(v)))
        if inverted:
            top, bottom = y0, y0 + int(round(f * (y1 - y0)))
        else:
            top, bottom = y1 - int(round(f * (y1 - y0))), y1
        c.fill_rect(cx - bar_w // 2, top, cx + bar_w // 2, bottom, BAR)
        c.rect(cx - bar_w // 2, top, cx + bar_w // 2, bottom, (28, 74, 104))
        c.text_center(cx, y1 + 10, m, INK, 2)

    if inverted:
        c.text(x1 - 118, y0 - 28, "AXIS INVERTED", WARN, 1)
    if log:
        c.text(x1 - 74, y0 - 28, "LOG SCALE", WARN, 1)
    if variant == "truncated":
        c.text(x1 - 122, y0 - 28, "STARTS AT %d" % base, WARN, 1)

    if variant == "truncated":
        diff = values[peak] - values[low]
        answer = "%d ug/m3" % diff
        pool = ["%d ug/m3" % d for d in (diff - 10, diff + 10, diff - 25, diff + 25) if d > 0]
        choices, idx = _shuffle_answer(rng, answer, pool)
        prompt = ("The bars show monthly PM2.5. The vertical axis starts at %d ug/m3, not at zero. "
                  "By how much does the highest month exceed the lowest, in ug/m3?" % base)
        return _task(c, "chart_monthly", variant, prompt, choices, idx,
                     {"months": months, "values_ug_m3": values, "axis_base": base,
                      "axis_top": axis_top, "difference": diff},
                     ["truncated_axis"], "medium")

    answer = months[peak]
    prompt = "Which month has the highest PM2.5 concentration?"
    if log:
        prompt = "The bars are drawn on a logarithmic scale. " + prompt
    elif inverted:
        prompt = "Note the direction of the vertical axis. " + prompt
    choices, idx = _shuffle_answer(rng, answer, months, want=5)
    traps, difficulty = [], "easy"
    if inverted:
        traps.append("inverted_y_axis")
        difficulty = "medium"
    if log:
        traps.append("log_scale")
        difficulty = "hard"
    return _task(c, "chart_monthly", variant, prompt, choices, idx,
                 {"months": months, "values_ug_m3": values, "axis_base": base,
                  "axis_top": axis_top, "peak_month": answer},
                 traps, difficulty)


# ---------------------------------------------------------------- F2: thermal map


def _blobs(rng, n):
    out = []
    for _ in range(n):
        out.append({"cx": rng.uniform(0.12, 0.88), "cy": rng.uniform(0.12, 0.88),
                    "s": rng.uniform(0.06, 0.16), "a": rng.uniform(0.5, 1.0)})
    return out


def _field_grid(blobs, gw, gh):
    vals = []
    for j in range(gh):
        v = j / (gh - 1)
        row = []
        for i in range(gw):
            u = i / (gw - 1)
            total = 0.0
            for b in blobs:
                d2 = ((u - b["cx"]) ** 2 + (v - b["cy"]) ** 2) / (b["s"] ** 2)
                total += b["a"] * math.exp(-d2)
            row.append(total)
        vals.append(row)
    flat = [x for row in vals for x in row]
    lo, hi = min(flat), max(flat)
    span = (hi - lo) or 1.0
    return [[(x - lo) / span for x in row] for row in vals]


def map_hotspot(rng: random.Random, variant: str = "plain") -> dict:
    blobs = _blobs(rng, rng.randrange(3, 6))
    gw, gh, cell = 200, 140, 2
    px0, py0 = 40, 84
    norm = _field_grid(blobs, gw, gh)

    c = Canvas(W, H)
    _frame(c, "THERMAL ANOMALY", "four labelled markers; the colour bar defines strength")
    inverted_legend = variant == "inverted_bar"
    # When the legend is inverted the field itself is drawn inverted, so the
    # strongest value really is the shade the legend calls strongest.
    lut = THERMAL[::-1] if inverted_legend else THERMAL
    c.blit_field(px0, py0, gw, gh, norm, lut, scale=cell)
    c.rect(px0 - 1, py0 - 1, px0 + gw * cell, py0 + gh * cell, AXIS)

    best = (0, 0)
    best_val = -1.0
    for j in range(gh):
        for i in range(gw):
            if norm[j][i] > best_val:
                best_val, best = norm[j][i], (i, j)
    hot = (px0 + best[0] * cell, py0 + best[1] * cell)

    spots = [hot]
    tries = 0
    while len(spots) < 4 and tries < 500:
        tries += 1
        cand = (rng.randrange(px0 + 20, px0 + gw * cell - 20), rng.randrange(py0 + 20, py0 + gh * cell - 20))
        if all((cand[0] - s[0]) ** 2 + (cand[1] - s[1]) ** 2 > 95 ** 2 for s in spots):
            spots.append(cand)

    labels = ["A", "B", "C", "D"]
    placed = []
    jitter = [(4, -5), (-6, 4), (5, 5), (-4, -6)]
    for label, (x, y) in zip(labels, spots):
        dx, dy = jitter[len(placed)]
        x, y = x + dx, y + dy          # never sit exactly on the anomaly
        halo = [26, 30, 16, 12][len(placed)] if variant == "decoy_halo" else 0
        if halo:
            c.circle(x, y, halo, HILITE)
        c.circle(x, y, 11, (0, 0, 0))   # dark ring so it reads on light and dark
        c.circle(x, y, 9, WHITE)
        c.text(x + 15, y - 6, label, WHITE, 2)
        placed.append({"label": label, "x": x, "y": y})

    dists = sorted(placed, key=lambda p: (p["x"] - hot[0]) ** 2 + (p["y"] - hot[1]) ** 2)
    answer_label = dists[0]["label"]
    _colorbar(c, 596, 84, 16, 280, THERMAL, "STRONGEST", "WEAKEST",
              inverted=not inverted_legend)

    prompt = ("Four markers (A, B, C, D) sit on a thermal anomaly map. "
              "According to the colour bar, which marker is closest to the strongest anomaly?")
    traps, difficulty = [], "easy"
    if inverted_legend:
        traps.append("inverted_colourbar")
        difficulty = "medium"
    if variant == "decoy_halo":
        traps.append("decoy_halo_size")
        difficulty = "medium"
    choices = labels[:]
    rng.shuffle(choices)
    return _task(c, "map_hotspot", variant, prompt, choices, choices.index(answer_label),
                 {"markers": placed, "target_pixel": {"x": hot[0], "y": hot[1]},
                  "legend_inverted": inverted_legend,
                  "marker_distances_px": {p["label"]: round(math.hypot(p["x"] - hot[0], p["y"] - hot[1]), 1) for p in placed},
                  "nearest_marker": answer_label},
                 traps, difficulty)


# ---------------------------------------------------------------- F3: colour bar value


def grid_value(rng: random.Random, variant: str = "plain") -> dict:
    cols, rows, cell = 16, 10, 26
    gx, gy = 56, 108
    vmin, vmax = 0, 200
    values = []
    for j in range(rows):
        row = []
        for i in range(cols):
            v = 18 + 9 * i + 6 * j + rng.uniform(-7, 7)
            row.append(int(max(vmin, min(vmax, round(v)))))
        values.append(row)

    inverted = variant == "inverted_bar"
    c = Canvas(W, H)
    _frame(c, "PM2.5 GRID", "the colour bar maps shade to concentration")
    last = len(THERMAL) - 1
    for j in range(rows):
        for i in range(cols):
            t = (values[j][i] - vmin) / float(vmax - vmin)
            if inverted:
                t = 1 - t
            c.fill_rect(gx + i * cell, gy + j * cell, gx + i * cell + cell - 1,
                        gy + j * cell + cell - 1, THERMAL[int(round(t * last))])

    mj = rng.randrange(2, rows - 2)
    mi = rng.randrange(2, cols - 2)
    mx = gx + mi * cell + cell // 2
    my = gy + mj * cell + cell // 2
    c.line(mx - 8, my - 8, mx + 8, my + 8, (0, 0, 0), 4)
    c.line(mx - 8, my + 8, mx + 8, my - 8, (0, 0, 0), 4)
    c.line(mx - 8, my - 8, mx + 8, my + 8, WHITE, 2)
    c.line(mx - 8, my + 8, mx + 8, my - 8, WHITE, 2)

    bar_x, bar_y, bar_w, bar_h = 552, gy, 16, rows * cell
    _colorbar(c, bar_x, bar_y, bar_w, bar_h, THERMAL, "", "", inverted=not inverted)
    mid = (vmax + vmin) // 2
    ticks = [(0.0, vmax), (1.0, vmin)]
    if variant != "sparse_ticks":
        ticks.append((0.5, mid))
    for frac, label in ticks:
        c.text(bar_x + bar_w + 5, bar_y + int(frac * (bar_h - 6)), str(label), MUTED, 1)

    truth = values[mj][mi]
    answer = int(round(truth / 10.0) * 10)
    pool = [answer - 10, answer + 10, answer + 20, answer - 20, answer + 30]
    distract = []
    for p in pool:
        if vmin <= p <= vmax and p != answer and p not in distract:
            distract.append(p)
    choices = [str(answer)] + [str(d) for d in distract[:3]]
    rng.shuffle(choices)

    prompt = ("The grid is shaded with the colour bar on the right. "
              "What value, to the nearest 10 ug/m3, does the cell marked with a cross hold?")
    traps, difficulty = [], "medium"
    if variant == "sparse_ticks":
        traps.append("sparse_colourbar_ticks")
        difficulty = "hard"
    elif inverted:
        traps.append("inverted_colourbar")
        difficulty = "hard"
    return _task(c, "grid_value", variant, prompt, choices, choices.index(str(answer)),
                 {"grid": values, "vmin": vmin, "vmax": vmax, "marked_cell": [mj, mi],
                  "true_value": truth, "rounded_answer": answer, "legend_inverted": inverted},
                 traps, difficulty)


# ---------------------------------------------------------------- F4: cloud over land


def cloud_count(rng: random.Random, variant: str = "plain") -> dict:
    c = Canvas(W, H)
    _frame(c, "CLOUD OVER LAND AND SEA", "bright clusters are cloud")
    c.fill_rect(0, 34, W - 1, H - 1, SEA)

    lands = []
    for _ in range(2):
        r = rng.randrange(78, 122)
        lands.append({"cx": rng.randrange(150, 490), "cy": rng.randrange(150, 350), "r": r})
    for land in lands:
        c.disc(land["cx"], land["cy"], land["r"], LAND, 1.0)
        c.disc(land["cx"] + int(land["r"] * 0.3), land["cy"] - int(land["r"] * 0.25),
               int(land["r"] * 0.55), (46, 92, 62), 1.0)

    clusters = []
    tries = 0
    while len(clusters) < 5 and tries < 800:
        tries += 1
        r = rng.randrange(15, 29)
        x = rng.randrange(34, W - 34)
        y = rng.randrange(70, H - 40)
        if variant == "clipped" and len(clusters) == 4:
            x = rng.choice([rng.randrange(34, 44), W - rng.randrange(34, 44)])
        if any((x - o["x"]) ** 2 + (y - o["y"]) ** 2 < (r + o["r"] + 22) ** 2 for o in clusters):
            continue
        clusters.append({"x": x, "y": y, "r": r})

    over_land = 0
    for cl in clusters:
        cl["over_land"] = any(math.hypot(cl["x"] - L["cx"], cl["y"] - L["cy"]) <= L["r"] for L in lands)
        over_land += 1 if cl["over_land"] else 0
        for k in range(cl["r"], 0, -1):
            edge = k > cl["r"] - 7
            c.disc(cl["x"], cl["y"], k, (152, 166, 184) if edge else (226, 234, 244), 1.0)

    if variant == "night_side":
        edge = 322
        for x in range(edge, W):
            alpha = 0.55 * min(1.0, (x - edge) / 40.0)
            c.shade_rect(x, 34, x, H - 1, (4, 6, 12), alpha)
        c.text(348, 40, "NIGHT", (140, 156, 182), 1)

    answer = str(over_land)
    pool = [str(v) for v in range(0, 6) if v != over_land]
    distract = pool[:3]
    choices = [answer] + distract
    rng.shuffle(choices)
    prompt = ("The image shows cloud clusters over land and sea. "
              "How many clusters have their centre over land?")
    traps, difficulty = [], "medium"
    if variant == "night_side":
        traps.append("dimmed_side")
        difficulty = "hard"
    if variant == "clipped":
        traps.append("clipped_object")
    return _task(c, "cloud_count", variant, prompt, choices, choices.index(answer),
                 {"clusters": clusters, "land_circles": lands, "clusters_over_land": over_land},
                 traps, difficulty)


# ---------------------------------------------------------------- F5: terminator


def terminator(rng: random.Random, variant: str = "plain") -> dict:
    c = Canvas(W, H)
    _frame(c, "DAY AND NIGHT", "a globe lit from one side; the Sun is off to the right")
    c.fill_rect(0, 33, W - 1, H - 22, (6, 8, 16))     # space, so the night side reads as dark
    cx, cy, R = 306, 244, 156
    doy = rng.randrange(1, 366)
    hour = rng.uniform(0, 24)
    sub = science.subsolar_point(doy, hour)
    slat, slon = sub["declination_deg"], sub["longitude_deg"]

    # View the globe from a longitude 42 degrees west of the subsolar point, so
    # the terminator crosses the visible disc and the day side is on the right.
    lon0 = slon - 42.0
    lat0 = 0.0
    cos_s = math.cos(math.radians(slat))
    s_e = cos_s * math.cos(math.radians(slon)) * (-math.sin(math.radians(lon0))) \
        + cos_s * math.sin(math.radians(slon)) * math.cos(math.radians(lon0))
    s_n = math.sin(math.radians(slat))
    s_z = cos_s * math.cos(math.radians(slon)) * math.cos(math.radians(lat0)) * math.cos(math.radians(lon0)) \
        + cos_s * math.sin(math.radians(slon)) * math.cos(math.radians(lat0)) * math.sin(math.radians(lon0))

    band = math.sin(math.radians(14.0 if variant == "twilight" else 3.5))
    # a few continent-like caps, defined as angular caps on the globe
    continents = []
    for _ in range(6):
        clat = rng.uniform(-60, 60)
        clon = rng.uniform(-180, 180)
        cr = math.radians(rng.uniform(9, 22))
        continents.append((math.cos(math.radians(clat)) * math.cos(math.radians(clon)),
                           math.cos(math.radians(clat)) * math.sin(math.radians(clon)),
                           math.sin(math.radians(clat)), math.cos(cr)))
    SEA_D, LAND_D = (44, 92, 122), (74, 138, 92)
    NIGHT_C = (10, 14, 26)

    for y in range(cy - R, cy + R + 1):
        v = (cy - y) / R
        v2 = v * v
        if v2 > 1.0:
            continue
        for x in range(cx - R, cx + R + 1):
            u = (x - cx) / R
            rr = u * u + v2
            if rr > 1.0:
                continue
            z = math.sqrt(1.0 - rr)
            cos_sun = u * s_e + v * s_n + z * s_z

            # surface colour in Earth-fixed coordinates
            ex = u * (-math.sin(math.radians(lon0))) + z * math.cos(math.radians(lon0))
            ey = u * math.cos(math.radians(lon0)) + z * math.sin(math.radians(lon0))
            ez = v
            surface = SEA_D
            for bx, by, bz, cap in continents:
                if ex * bx + ey * by + ez * bz > cap:
                    surface = LAND_D
                    break

            if cos_sun > band:
                col = surface
            elif cos_sun < -band:
                col = NIGHT_C
            else:
                t = (cos_sun + band) / (2 * band)
                t = t * t
                col = (int(NIGHT_C[0] + (surface[0] - NIGHT_C[0]) * t),
                       int(NIGHT_C[1] + (surface[1] - NIGHT_C[1]) * t),
                       int(NIGHT_C[2] + (surface[2] - NIGHT_C[2]) * t))
            i = (y * c.w + x) * 3
            c.buf[i:i + 3] = bytes(col)
    c.circle(cx, cy, R, (40, 56, 78))

    mlat = mlon = ang = 0.0
    mu = 0.0
    for _ in range(600):
        mlat = rng.uniform(-48, 48)
        dlam = rng.uniform(-68, 68)          # longitude relative to the view centre
        mlon = ((lon0 + dlam + 180.0) % 360.0) - 180.0
        mu = math.cos(math.radians(mlat)) * math.sin(math.radians(dlam))
        mv = math.sin(math.radians(mlat))
        mz = math.cos(math.radians(mlat)) * math.cos(math.radians(dlam))
        if mz < 0.22:
            continue
        ang = math.degrees(math.acos(max(-1.0, min(1.0, mu * s_e + mv * s_n + mz * s_z))))
        if variant == "near_limb":
            if 2.0 < abs(ang - 90) < 8.0:
                break
        elif variant == "twilight":
            if 3.0 < abs(ang - 90) < 12.0:
                break
        elif 18.0 < abs(ang - 90) < 58.0:
            break
    mx = int(round(cx + mu * R * 0.92))
    my = int(round(cy - mv * R * 0.92))
    c.circle(mx, my, 12, (0, 0, 0))
    c.circle(mx, my, 10, WHITE)
    c.line(mx - 7, my, mx + 7, my, WHITE, 3)
    c.line(mx, my - 7, mx, my + 7, WHITE, 3)
    c.text(mx + 16, my - 6, "X", WHITE, 2)

    daylight = ang < 90.0
    answer = "day side" if daylight else "night side"
    choices = ["day side", "night side"]
    prompt = "Is marker X on the day side or the night side of this globe?"
    traps = ["near_terminator"] if variant == "near_limb" else (["wide_twilight"] if variant == "twilight" else [])
    return _task(c, "terminator", variant, prompt, choices, choices.index(answer),
                 {"marker_lat": round(mlat, 2), "marker_lon": round(mlon, 2),
                  "subsolar_lat": round(slat, 2), "subsolar_lon": round(slon, 2),
                  "view_centre_lon": round(lon0, 2),
                  "angular_distance_deg": round(ang, 2), "day_of_year": doy,
                  "utc_hour": round(hour, 2),
                  "rule": "sunlit when the angular distance to the subsolar point is under 90 degrees"},
                 traps, "hard" if traps else "easy")


# ---------------------------------------------------------------- F6: orbit curve


ORBIT_POINTS = (400, 700, 8000, 20200, 35786)


def _alt_label(km: int) -> str:
    return str(km) if km < 1000 else "%dK" % round(km / 1000)


def orbit_panel(rng: random.Random, variant: str = "plain") -> dict:
    c = Canvas(W, H)
    _frame(c, "ORBIT PERIOD VERSUS ALTITUDE", "five circular orbits")
    pts = [(h, science.orbit(h)) for h in ORBIT_POINTS]
    target = min(pts, key=lambda p: abs(p[1]["period_h"] - 12.0))
    x0, x1, y0, y1 = 100, 552, 116, 344
    c.vline(x0, y0, y1, AXIS)
    c.hline(x0, x1, y1, AXIS)

    swap = variant == "axis_swap"
    logx = variant == "log_x"
    amax, pmax = 40000.0, 24.0

    def to_px(h, period_h):
        if swap:
            fx, fy = period_h / pmax, h / amax
        elif logx:
            fx = (math.log10(h) - math.log10(200)) / (math.log10(amax) - math.log10(200))
            fy = period_h / pmax
        else:
            fx, fy = h / amax, period_h / pmax
        return x0 + fx * (x1 - x0), y1 - fy * (y1 - y0)

    x_label = "PERIOD, HOURS" if swap else ("ALTITUDE, KM (LOG)" if logx else "ALTITUDE, KM (THOUSANDS)")
    y_label = "ALTITUDE, KM (THOUSANDS)" if swap else "PERIOD, HOURS"
    c.text(x1 - 40 - 6 * len(x_label), y1 + 24, "X: " + x_label, MUTED, 1)
    c.text(x0 - 40, y0 - 30, "Y: " + y_label, MUTED, 1)

    for s in range(5):
        t = s / 4.0
        c.hline(x0 + 1, x1 - 1, int(y1 - t * (y1 - y0)), GRID)
        c.vline(int(x0 + t * (x1 - x0)), y0, y1, GRID)
        if swap:
            y_val = "%dK" % round(t * amax / 1000)
            x_val = "%d" % round(t * pmax)
        elif logx:
            y_val = "%d" % round(t * pmax)
            x_val = "%dK" % round(10 ** (math.log10(200) + t * (math.log10(amax) - math.log10(200))) / 1000)
        else:
            y_val = "%d" % round(t * pmax)
            x_val = "%dK" % round(t * amax / 1000)
        c.text(x0 - 40, int(y1 - t * (y1 - y0)) - 3, y_val, MUTED, 1)
        c.text(int(x0 + t * (x1 - x0)) - 8, y1 + 8, x_val, MUTED, 1)

    prev = None
    for h, o in pts:
        px, py = to_px(h, o["period_h"])
        if prev:
            c.line(prev[0], prev[1], px, py, (90, 190, 230), 2)
        prev = (px, py)

    for idx, (h, o) in enumerate(pts):
        px, py = to_px(h, o["period_h"])
        big = variant == "decoy_highlight" and h == 400
        if big:
            c.circle(px, py, 17, HILITE)
        c.disc(px, py, 9 if big else 5, HILITE if big else (120, 200, 240))
        ly = py - 16 if idx % 2 else py + 8      # stagger so close points do not collide
        c.text(px - 8, ly, _alt_label(h), INK, 1)

    answer = "%d km" % target[0]
    pool = ["%d km" % h for h in ORBIT_POINTS if h != target[0]]
    distract = pool[:3]
    choices = [answer] + distract
    rng.shuffle(choices)
    prompt = ("The chart plots orbital period against altitude for five circular orbits. "
              "Which plotted altitude has a period closest to 12 hours?")
    traps, difficulty = [], "medium"
    if swap:
        traps.append("swapped_axes")
        difficulty = "hard"
    if logx:
        traps.append("log_axis")
        difficulty = "hard"
    if variant == "decoy_highlight":
        traps.append("decoy_highlight")
    return _task(c, "orbit_panel", variant, prompt, choices, choices.index(answer),
                 {"altitudes_km": list(ORBIT_POINTS),
                  "periods_h": [round(o["period_h"], 3) for _, o in pts],
                  "closest_to_12h": target[0],
                  "axes_swapped": swap, "log_x": logx,
                  "formula": "T = 2*pi*sqrt((R+h)^3/mu), R=6371 km, mu=398600.4418 km^3/s^2"},
                 traps, difficulty)


# ---------------------------------------------------------------- F7: ISS sky pass


CARDINALS = ((0, "N"), (90, "E"), (180, "S"), (270, "W"))


def _cardinal(az_deg: float) -> str:
    """Nearest compass cardinal to a bearing measured clockwise from north."""
    az = az_deg % 360.0
    return min(CARDINALS, key=lambda c: min(abs(az - c[0]), 360 - abs(az - c[0])))[1]


def iss_pass(rng: random.Random, variant: str = "plain") -> dict:
    """A polar sky chart: centre is overhead, rim is the horizon.

    The bearing is the truth, and the chart is rotated or mirrored underneath it,
    so the answer cannot be read off the screen position alone.
    """
    c = Canvas(W, H)
    _frame(c, "ISS SKY PASS", "polar chart: centre is overhead, rim is the horizon")
    cx, cy, R = 300, 252, 166

    rotated = variant == "rotated"
    mirrored = variant == "mirrored"
    rot = math.radians(rng.uniform(-70, 70)) if rotated else 0.0

    def screen(az_deg, el_deg):
        a = math.radians(az_deg)
        if mirrored:
            a = -a
        a += rot
        r = R * (1.0 - el_deg / 90.0)
        return cx + r * math.sin(a), cy - r * math.cos(a)

    for el in (0, 30, 60, 90):
        c.circle(cx, cy, R * (1 - el / 90), (48, 64, 86))
        if el in (30, 60):
            x, y = screen(45, el)
            c.text(x + 4, y - 3, "%d°" % el, MUTED, 1)
    c.text(cx - 20, cy + 4, "ZENITH", (86, 104, 128), 1)
    for az, name in CARDINALS:
        x, y = screen(az, -5.5)
        c.text(x - 5, y - 3, name, INK, 2)

    peak_el = rng.randrange(40, 76, 5)
    if variant == "boundary":
        edge = rng.choice((45, 135, 225, 315))
        peak_az = (edge + rng.uniform(-5.5, 5.5)) % 360
    else:
        peak_az = rng.uniform(0, 360)
        for _ in range(40):
            if all(min(abs(peak_az - e), 360 - abs(peak_az - e)) > 14 for e in (45, 135, 225, 315)):
                break
            peak_az = rng.uniform(0, 360)
    span = rng.uniform(90, 170)
    a0 = peak_az - span / 2
    pts = []
    for i in range(41):
        t = i / 40.0
        el = peak_el * math.sin(math.pi * t)
        pts.append(screen(a0 + span * t, el))
    for p0, p1 in zip(pts, pts[1:]):
        c.line(p0[0], p0[1], p1[0], p1[1], (45, 212, 191), 2)
    px, py = screen(peak_az, peak_el)
    c.disc(px, py, 6, (0, 0, 0))
    c.disc(px, py, 4, HILITE)
    label_y = py - 16 if py > cy + 40 else py + 10
    c.text(px - 14, label_y, "PEAK", HILITE, 1)

    direction = _cardinal(peak_az)
    if variant == "elevation":
        answer = "%d°" % peak_el
        pool = ["%d°" % v for v in (peak_el - 10, peak_el + 10, peak_el - 5, peak_el + 15)
                if 0 < v < 90]
        choices = [answer] + pool[:3]
        rng.shuffle(choices)
        prompt = ("In this sky chart the centre is 90° overhead and the rim is 0°. "
                  "What is the peak elevation of the amber marker, to the nearest 5°?")
        traps = ["ring_interpolation"]
        if mirrored:
            traps.append("mirrored_bearings")
        return _task(c, "iss_pass", variant, prompt, choices, choices.index(answer),
                     {"question_type": "elevation", "peak_elevation_deg": peak_el,
                      "peak_azimuth_deg": round(peak_az, 1),
                      "rotation_deg": round(math.degrees(rot), 1), "mirrored": mirrored,
                      "rule": "radius = (1 - elevation/90) * outer radius"},
                     traps, "medium")

    answer = direction
    pool = [name for _, name in CARDINALS if name != direction]
    choices = [answer] + pool[:3]
    rng.shuffle(choices)
    prompt = ("The amber marker is the highest point of an ISS pass. "
              "Which cardinal direction (N, E, S, W) is it nearest to?")
    traps = []
    difficulty = "medium"
    if variant == "rotated":
        traps.append("rotated_chart")
        difficulty = "hard"
    if mirrored:
        traps.append("mirrored_bearings")
        difficulty = "hard"
    if variant == "boundary":
        traps.append("near_sector_boundary")
        difficulty = "hard"
    return _task(c, "iss_pass", variant, prompt, choices, choices.index(answer),
                 {"question_type": "direction", "peak_azimuth_deg": round(peak_az, 1),
                  "peak_elevation_deg": peak_el, "nearest_cardinal": direction,
                  "rotation_deg": round(math.degrees(rot), 1), "mirrored": mirrored,
                  "rule": "bearing measured clockwise from N; nearest cardinal wins"},
                 traps, difficulty)


# ---------------------------------------------------------------- F8: satellite comparison


MISSIONS = ("HIMAWARI-9", "GOES-18", "NOAA-20", "TERRA", "AQUA", "GPM-CORE", "SENTINEL-2")

SAT_LABELS = {
    "en": {"title": "SATELLITE COMPARISON", "axis": "GROUND SAMPLE DISTANCE, M",
           "rule": "LOWER IS SHARPER", "trap_note": "non_english_label"},
    "es": {"title": "COMPARACIÓN DE SATÉLITES", "axis": "RESOLUCIÓN EN METROS",
           "rule": "MENOR ES MEJOR", "trap_note": "non_english_label"},
    "de": {"title": "SATELLITENVERGLEICH", "axis": "AUFLÖSUNG IN METERN",
           "rule": "KLEINER IST BESSER", "trap_note": "non_english_label"},
    "tr": {"title": "UYDU KARŞILAŞTIRMASI", "axis": "ÇÖZÜNÜRLÜK, METRE",
           "rule": "KÜÇÜK DAHA İYİ", "trap_note": "non_english_label"},
}


def sat_compare(rng: random.Random, variant: str = "plain") -> dict:
    """Horizontal bars; the sharpest sensor is the smallest number, not the longest bar."""
    lang = rng.choice(list(SAT_LABELS))
    labels = SAT_LABELS[lang]
    missions = rng.sample(MISSIONS, 5)
    metres = rng.sample([10, 15, 20, 30, 50, 60, 80, 100, 250, 375, 500, 750, 1000], 5)

    units = ["M"] * 5
    shown = list(metres)
    if variant == "mixed_units":
        # The sharpest sensor is reported in centimetres, so its *number* is the
        # biggest while its distance is the smallest. Bars stay proportional to
        # metres, so the picture and the numbers only agree if the units are read.
        i = min(range(5), key=lambda k: metres[k])
        units[i] = "CM"
        shown[i] = metres[i] * 100

    c = Canvas(W, H)
    _frame(c, labels["title"], "")
    c.text(16, 44, labels["rule"], WARN, 2)          # the rule, big enough to read
    c.text(16, 62, labels["axis"], MUTED, 1)
    x0, x1 = 250, 590
    top, row_h = 108, 52
    vmax = max(metres) or 1
    order = list(range(5))
    rng.shuffle(order)
    best = min(range(5), key=lambda k: metres[k])
    widest = max(range(5), key=lambda k: metres[k])
    for slot, i in enumerate(order):
        y = top + slot * row_h
        c.text(16, y - 4, missions[i], INK, 2)
        width = int((metres[i] / vmax) * (x1 - x0))
        colour = HILITE if (variant == "decoy_highlight" and i == widest) else BAR
        c.fill_rect(x0, y, x0 + max(3, width), y + 18, colour)
        label = "%d %s" % (shown[i], units[i])
        lx = x0 + max(3, width) + 6
        if lx + text_width(label, 1) > W - 8:
            lx = max(x0 + 4, x0 + max(3, width) - 6 - text_width(label, 1))
        c.text(lx, y + 2 if lx > x0 + max(3, width) else y - 12, label, MUTED, 1)
    c.vline(x0, top - 8, top + 5 * row_h, AXIS)

    answer = missions[best]
    pool = [m for m in missions if m != answer]
    rng.shuffle(pool)
    choices = [answer] + pool[:3]
    rng.shuffle(choices)
    prompt = ("The chart compares ground sample distance for five missions ("
              + labels["rule"].lower() + "). Which mission gives the sharpest detail?")
    traps = []
    if lang != "en":
        traps.append("non_english_label")
    if variant == "decoy_highlight":
        traps.append("decoy_highlight")
    if variant == "mixed_units":
        traps.append("mixed_units")
    difficulty = "easy" if not traps else ("hard" if "mixed_units" in traps else "medium")
    return _task(c, "sat_compare", variant, prompt, choices, choices.index(answer),
                 {"missions": missions, "values_shown": shown, "units": units,
                  "values_metres": metres, "best_mission": answer, "language": lang,
                  "axis_label": labels["axis"], "rule": labels["rule"],
                  "rule_metres": "smallest ground sample distance in metres wins"},
                 traps, difficulty)


# ---------------------------------------------------------------- registry


FAMILIES = {
    "chart_monthly": ("plain", "reversed", "log", "truncated"),
    "map_hotspot": ("plain", "inverted_bar", "decoy_halo"),
    "grid_value": ("plain", "sparse_ticks", "inverted_bar"),
    "cloud_count": ("plain", "night_side", "clipped"),
    "terminator": ("plain", "near_limb", "twilight"),
    "orbit_panel": ("plain", "axis_swap", "log_x", "decoy_highlight"),
    "iss_pass": ("plain", "rotated", "mirrored", "boundary", "elevation"),
    "sat_compare": ("plain", "decoy_highlight", "mixed_units"),
}

BUILDERS = {
    "chart_monthly": chart_monthly,
    "map_hotspot": map_hotspot,
    "grid_value": grid_value,
    "cloud_count": cloud_count,
    "terminator": terminator,
    "orbit_panel": orbit_panel,
    "iss_pass": iss_pass,
    "sat_compare": sat_compare,
}


def build(family: str, variant: str, seed: int) -> dict:
    rng = random.Random("%s|%s|%d" % (family, variant, seed))
    return BUILDERS[family](rng, variant)
