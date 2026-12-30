#!/usr/bin/env python3
"""Do records kept outside the census back the residents added near FPM thresholds?

  python3 scripts/fpm-independent-records.py --power      power check, far from thresholds only
  python3 scripts/fpm-independent-records.py              recompute the results offline
  python3 scripts/fpm-independent-records.py --check      same, and fail if they differ from the saved file
  python3 scripts/fpm-independent-records.py --synthetic  rerun the tests on counts with no threshold effect
  python3 scripts/fpm-independent-records.py --fetch DIR  rebuild data/fpm-records.json (cache in DIR)

Standard library only. Populations and thresholds come from scripts/fpm-thresholds.py.
Method, tests and limits: research/fpm-independent-records.md
"""

import argparse
import csv
import importlib.util
import io
import json
import math
import random
import re
import sys
import unicodedata
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RECORDS = ROOT / "data" / "fpm-records.json"
RESULTS = ROOT / "data" / "fpm-independent-records.json"
CHART = ROOT / "docs" / "experiments" / "fpm-independent-records" / "gap-by-distance.svg"
spec = importlib.util.spec_from_file_location("fpm", ROOT / "scripts" / "fpm-thresholds.py")
fpm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fpm)

NOW = ("voters2022", "school2022", "births2019_2022", "deaths2018_2022", "vehicles2022")
THEN = ("voters2010", "school2010", "births2008_2010", "deaths2008_2010", "vehicles2010")
FAR = 0.06  # calibration towns are at least this far (log distance) from every threshold
SETTLED = 0.005  # preview and final count agree within 0.5%
SYNTHETIC_RUNS = 40
# Net undercount by town size, IBGE Post-Enumeration Survey 2022, table 12 (imputation excluded).
UNDERCOUNT = ((14000, 0.039), (25000, 0.042), (45000, 0.060), (84000, 0.062))
CAP = 0.06  # revisions above 6% are left out of the comparison
WINDOW = 0.03
LOW, HIGH = 6792, 50940 * math.exp(WINDOW)
FOLDS = 10
DRAWS = 2000
SEED = 198


def solve(matrix, vector):
    """Gaussian elimination with partial pivoting."""
    n = len(vector)
    rows = [list(matrix[i]) + [vector[i]] for i in range(n)]
    for i in range(n):
        pivot = max(range(i, n), key=lambda r: abs(rows[r][i]))
        rows[i], rows[pivot] = rows[pivot], rows[i]
        for r in range(i + 1, n):
            factor = rows[r][i] / rows[i][i]
            if factor:
                rows[r] = [a - factor * b for a, b in zip(rows[r], rows[i])]
    out = [0.0] * n
    for i in reversed(range(n)):
        out[i] = (rows[i][n] - sum(rows[i][j] * out[j] for j in range(i + 1, n))) / rows[i][i]
    return out


def ols(x, y):
    k = len(x[0])
    xx, xy = [[0.0] * k for _ in range(k)], [0.0] * k
    for i, row in enumerate(x):
        for a in range(k):
            if row[a]:
                xy[a] += row[a] * y[i]
                for b in range(a, k):
                    xx[a][b] += row[a] * row[b]
    for a in range(k):
        for b in range(a):
            xx[a][b] = xx[b][a]
    return solve(xx, xy)


def spread(values):
    mean = sum(values) / len(values)
    return math.sqrt(sum((v - mean) ** 2 for v in values) / (len(values) - 1))


def distance(population):
    return min(abs(math.log(population / t)) for t in fpm.THRESHOLDS)


def build(data, records, names, before, after):
    """One row per usable town: predictors (logs, then state), sizes, revision and region."""
    states = sorted({c // 100000 for c in data["code"]})
    towns = []
    for i, code in enumerate(data["code"]):
        old, new = data["population"][before][i], data["population"][after][i]
        values = [records[n][i] for n in names]
        if not old or not new or not all(values):
            continue
        if not LOW * math.exp(-WINDOW) < old <= HIGH * 1.1:
            continue
        towns.append({
            "row": i, "region": data["region"][i], "before": old, "after": new,
            "change": math.log(new / old), "logs": len(names),
            "x": [math.log(v) for v in values] + [float(code // 100000 == s) for s in states],
        })
    return towns


def calibration(towns):
    return [t for t in towns if abs(t["change"]) <= SETTLED
            and distance(t["before"]) > FAR and distance(t["after"]) > FAR]


def rule(towns, outcome):
    """Out-of-fold prediction from calibration towns. Folds are whole regions."""
    regions = sorted({t["region"] for t in towns})
    random.Random(SEED).shuffle(regions)
    fold = {r: i % FOLDS for i, r in enumerate(regions)}
    train = calibration(towns)
    count = towns[0]["logs"]
    present = [j for j in range(len(towns[0]["x"])) if any(t["x"][j] for t in train)]
    predicted = {}
    for f in range(FOLDS):
        use = [t for t in train if fold[t["region"]] != f]
        mean = [sum(t["x"][j] for t in use) / len(use) if j < count else 0.0 for j in present]

        def row(t):
            return [1.0] + [t["x"][j] - m for j, m in zip(present, mean)]

        x, y = [row(t) for t in use], [outcome(t) for t in use]
        # State effects shrink toward the national mean, as if each had one average town more.
        # This also covers a state whose towns all sit in the held-out fold.
        for a, j in enumerate(present):
            if j >= count:
                x.append([0.0] + [float(b == a) for b in range(len(present))])
                y.append(0.0)
        beta = ols(x, y)
        for t in towns:
            if fold[t["region"]] == f:
                predicted[t["row"]] = sum(b * v for b, v in zip(beta, row(t)))
    return predicted


def gaps_of(towns):
    """Log final count minus the log count that the records predict."""
    predicted = rule(towns, lambda t: math.log(t["after"]))
    return {t["row"]: math.log(t["after"]) - predicted[t["row"]] for t in towns}


def pieces(rows):
    """Cross products by region, so a bootstrap draw is a sum over regions."""
    out = {}
    for region, x, y in rows:
        k = len(x)
        xx, xy = out.setdefault(region, ([[0.0] * k for _ in range(k)], [0.0] * k))
        for a in range(k):
            xy[a] += x[a] * y
            for b in range(k):
                xx[a][b] += x[a] * x[b]
    return out


def fit(parts, weights=None):
    k = len(next(iter(parts.values()))[1])
    xx, xy = [[0.0] * k for _ in range(k)], [0.0] * k
    for region, (px, py) in parts.items():
        w = 1 if weights is None else weights.get(region, 0)
        if w:
            for a in range(k):
                xy[a] += w * py[a]
                for b in range(k):
                    xx[a][b] += w * px[a][b]
    return solve(xx, xy)


def draws(regions):
    regions = sorted(regions)
    rng = random.Random(SEED)
    for _ in range(DRAWS):
        weights = {}
        for _ in regions:
            r = regions[int(rng.random() * len(regions))]
            weights[r] = weights.get(r, 0) + 1
        yield weights


def estimate(parts, position):
    """Point, 95% interval and standard error, resampling whole regions."""
    point = fit(parts)[position]
    values = sorted(fit(parts, w)[position] for w in draws(parts))
    return {"estimate": round(point, 4),
            "interval": [round(values[int(DRAWS * q)], 4) for q in (0.025, 0.975)],
            "standard_error": round(spread(values), 4)}


def revised(towns, points):
    """Towns revised up by 0.5% to 6%: just below a point in the preview, or away from all."""
    real, other = [], []
    for t in towns:
        if not (SETTLED < t["change"] <= CAP and LOW < t["before"] <= HIGH):
            continue
        if points is not fpm.MAIN and fpm.side(t["before"], fpm.MAIN, WINDOW):
            continue  # a placebo comparison never uses towns near a real threshold
        s = fpm.side(t["before"], points, WINDOW)
        if s < 0:
            real.append(t)
        elif s == 0:
            other.append(t)
    return real, other


def main_rows(real, other, gaps):
    """gap = a + theta * near + b * revision + c * log size"""
    return [(t["region"], [1.0, near, t["change"], math.log(t["before"] / 20000)], gaps[t["row"]])
            for group, near in ((real, 1.0), (other, 0.0)) for t in group]


def level_rows(towns, points, gaps, shape="quadratic"):
    """gap = a + A * just above + B * just below + smooth size terms

    The cubic and zone shapes were added after the protocol. "zone" gives each threshold its
    own level, so towns near it are compared with towns farther from the same threshold."""
    middles = [math.sqrt(a * b) for a, b in zip(fpm.MAIN, fpm.MAIN[1:])]
    rows = []
    for t in towns:
        if not LOW < t["after"] <= HIGH:
            continue
        if points is not fpm.MAIN and fpm.side(t["after"], fpm.MAIN, WINDOW):
            continue
        s, size = fpm.side(t["after"], points, WINDOW), math.log(t["after"] / 20000)
        if shape == "zone":
            zone = sum(t["after"] > m for m in middles)
            terms = [size] + [float(zone == j) for j in range(1, len(fpm.MAIN))]
        else:
            terms = [size ** k for k in range(1, 4 if shape == "cubic" else 3)]
        rows.append((t["region"], [1.0, float(s > 0), float(s < 0)] + terms, gaps[t["row"]]))
    return rows


def simulated_error(rows, position, noise):
    rng = random.Random(SEED)
    return spread([fit(pieces([(r, x, rng.gauss(0, noise)) for r, x, _ in rows]))[position]
                   for _ in range(300)])


def chance(effect, error):
    """Power of a two-sided 5% test."""
    tail = lambda z: 0.5 * math.erfc(z / math.sqrt(2))
    return tail(1.96 - effect / error) + tail(1.96 + effect / error)


def expected(data):
    """The gap to expect if the extra residents near thresholds have no records behind them.

    Uses populations only: how much more often towns just below a threshold were revised up
    than towns just below placebo points, times the size of those revisions."""
    before, after = data["population"]["preview2022"], data["population"]["census2022"]

    def share(points):
        near = [math.log(a / b) for a, b in zip(after, before)
                if a and b and fpm.side(b, points, WINDOW) < 0]
        up = [v for v in near if SETTLED < v <= CAP]
        return len(up) / len(near), sum(up) / len(up)

    here, size = share(fpm.MAIN)
    there = sum(share(fpm.placebo_points(fpm.MAIN, f))[0] for f in fpm.FRACTIONS) / 3
    return {"revised_up_near": round(here, 4), "revised_up_placebo": round(there, 4),
            "extra_share": round(1 - there / here, 4), "mean_revision": round(size, 4),
            "expected_gap": round((1 - there / here) * size, 4)}


def power(data, records):
    """Noise comes only from towns far from every threshold; near ones give sizes, not records."""
    bar = expected(data)
    out = {"expected": bar}
    towns = build(data, records, NOW + THEN, "preview2022", "census2022")
    gaps = gaps_of(towns)
    far = [t for t in towns if distance(t["before"]) > FAR and distance(t["after"]) > FAR]
    moved = [gaps[t["row"]] for t in far if SETTLED < t["change"] <= CAP]
    still = [gaps[t["row"]] for t in calibration(towns)]
    real, other = revised(towns, fpm.MAIN)
    zero = {t["row"]: 0.0 for t in towns}
    noise = max(spread(moved), spread(still))
    error = simulated_error(main_rows(real, other, zero), 1, noise)
    out["main"] = {"towns_near": len(real), "towns_elsewhere": len(other), "noise": round(noise, 4),
                   "standard_error": round(error, 4), "detectable_80_percent": round(2.8 * error, 4),
                   "power_at_expected": round(chance(bar["expected_gap"], error), 2),
                   "power_if_every_added_resident": round(chance(bar["mean_revision"], error), 2)}
    for year, before, after, names in LEVELS:
        towns = build(data, records, names, before, after)
        gaps = gaps_of(towns)
        noise = spread([gaps[t["row"]] for t in towns
                        if distance(t["before"]) > FAR and distance(t["after"]) > FAR])
        rows = level_rows(towns, fpm.MAIN, {t["row"]: 0.0 for t in towns})
        error = simulated_error(rows, 1, noise)
        out[f"level {year}"] = {"towns_above": sum(r[1][1] > 0 for r in rows),
                                "noise": round(noise, 4), "standard_error": round(error, 4),
                                "detectable_80_percent": round(2.8 * error, 4)}
    return out


def level_test(data, records, year, before, after, names):
    towns = build(data, records, names, before, after)
    gaps = gaps_of(towns)
    parts = pieces(level_rows(towns, fpm.MAIN, gaps))
    out = {"just_above": estimate(parts, 1), "just_below": estimate(parts, 2), "placebo_above": []}
    for f in fpm.FRACTIONS:
        points = fpm.placebo_points(fpm.MAIN, f)
        out["placebo_above"].append(estimate(pieces(level_rows(towns, points, gaps)), 1))
    return out


def pooled_level(data, records):
    """Average of the 2010 and 2022 'just above' gaps, using the same region draws for both."""
    parts = []
    for _, before, after, names in LEVELS:
        towns = build(data, records, names, before, after)
        parts.append(pieces(level_rows(towns, fpm.MAIN, gaps_of(towns))))
    values = sorted(sum(fit(p, w)[1] for p in parts) / 2 for w in draws(set(parts[0]) | set(parts[1])))
    return {"estimate": round(sum(fit(p)[1] for p in parts) / 2, 4),
            "interval": [round(values[int(DRAWS * q)], 4) for q in (0.025, 0.975)],
            "standard_error": round(spread(values), 4)}


def homes_test(data, records):
    """Within the census: are the residents just above thresholds in more homes, or fuller ones?"""
    towns = []
    for i, new in enumerate(data["population"]["census2022"]):
        r = {n: records[n][i] for n in records if n.startswith("homes")}
        if new and LOW < new <= HIGH and None not in r.values() and r["homes_occupied"]:
            stock = r["homes_occupied"] + r["homes_vacant"] + r["homes_seasonal"]
            towns.append({"row": i, "region": data["region"][i], "after": new, "state": data["code"][i] // 100000,
                          "per_home": math.log(r["homes_residents"] / r["homes_occupied"]),
                          "occupied_share": r["homes_occupied"] / stock,
                          "vacant_share": r["homes_vacant"] / stock,
                          "no_interview_share": r["homes_no_interview"] / r["homes_occupied"]})
    out = {}
    for name in ("per_home", "occupied_share", "vacant_share", "no_interview_share"):
        by_state = {}
        for t in towns:
            by_state.setdefault(t["state"], []).append(t[name])
        gaps = {t["row"]: t[name] - sum(by_state[t["state"]]) / len(by_state[t["state"]]) for t in towns}
        out[name] = {"just_above": estimate(pieces(level_rows(towns, fpm.MAIN, gaps)), 1),
                     "placebo_above": [estimate(pieces(level_rows(towns, fpm.placebo_points(fpm.MAIN, f), gaps)), 1)
                                       for f in fpm.FRACTIONS]}
    return out


LEVELS = (("2022", "census2022", "census2022", NOW + THEN), ("2010", "census2010", "census2010", THEN))


def verdict(theta, bar, placebo):
    """The protocol's rules. A placebo gap as large as the threshold gap stops any conclusion."""
    low, high = theta["interval"]
    if max(p["gap"]["estimate"] for p in placebo) >= theta["estimate"] > 0:
        return "no conclusion: a placebo point shows a gap as large"
    if low > 0:
        return "records fall short of the final counts"
    if high < bar:
        return "records keep up with the final counts"
    return "inconclusive"


def after_protocol(data, records):
    """Checks added after seeing the results above."""
    out = {}
    for year, before, after, names in LEVELS:
        towns = build(data, records, names, before, after)
        gaps = gaps_of(towns)
        parts = pieces(level_rows(towns, fpm.MAIN, gaps))
        contrast = sorted(b[1] - b[2] for b in (fit(parts, w) for w in draws(parts)))
        point = fit(parts)
        found = {
            "above_minus_below": {"estimate": round(point[1] - point[2], 4), "interval": [
                round(contrast[int(DRAWS * q)], 4) for q in (0.025, 0.975)]},
            "size_shape": {k: estimate(pieces(level_rows(towns, fpm.MAIN, gaps, k)), 1)
                           for k in ("cubic", "zone")},
            "without_one_record": {}, "profile": [],
        }
        for name in ("voters", "school", "births", "deaths", "vehicles"):
            some = build(data, records, [n for n in names if not n.startswith(name)], before, after)
            rows = level_rows(some, fpm.MAIN, gaps_of(some))
            found["without_one_record"][name] = estimate(pieces(rows), 1)
        bins = {}
        for t in towns:
            if LOW < t["after"] <= HIGH:
                away = min((math.log(t["after"] / q) for q in fpm.MAIN), key=abs)
                step = math.ceil(away / 0.03) - 1
                if -4 <= step < 4:
                    bins.setdefault(step, []).append((t["region"], [1.0], gaps[t["row"]]))
        for step, rows in sorted(bins.items()):
            found["profile"].append({"from": round(step * 0.03, 2), "towns": len(rows),
                                     "gap": estimate(pieces(rows), 0)})
        out[year] = found
    sizes = [p for p in data["population"]["census2022"]
             if p and fpm.side(p, fpm.MAIN, WINDOW) > 0]
    out["mean_net_undercount_for_these_sizes"] = round(
        sum(next(u for top, u in UNDERCOUNT if p <= top) for p in sizes) / len(sizes), 4)
    return out


def synthetic(data, records):
    """Replace every count with one drawn from the records plus noise, with no threshold effect,
    then run the same tests. Any average gap would come from the method itself."""
    found = {}
    for year, before, after, names in LEVELS:
        states = sorted({c // 100000 for c in data["code"]})
        rows = []
        for i, count in enumerate(data["population"][after]):
            values = [records[n][i] for n in names]
            if count and 3000 < count < 90000 and all(values):
                rows.append((i, [1.0] + [math.log(v) for v in values]
                             + [float(data["code"][i] // 100000 == s) for s in states[1:]],
                             math.log(count)))
        beta = ols([r[1] for r in rows], [r[2] for r in rows])
        mean = {r[0]: sum(a * b for a, b in zip(beta, r[1])) for r in rows}
        noise = [r[2] - mean[r[0]] for r in rows]
        for run in range(SYNTHETIC_RUNS):
            rng = random.Random(run)
            fake = [None] * len(data["code"])
            for i, m in mean.items():
                fake[i] = round(math.exp(m + rng.choice(noise)))
            world = {**data, "population": {"after": fake}}
            towns = build(world, records, names, "after", "after")
            rows = level_rows(towns, fpm.MAIN, gaps_of(towns))
            found.setdefault(f"just_above_{year}", []).append(fit(pieces(rows))[1])
            if year == "2022":
                # Each synthetic count keeps the town's real preview-to-final revision.
                world["population"]["before"] = [
                    round(f * b / a) if f and a and b else None for f, a, b in
                    zip(fake, data["population"]["census2022"], data["population"]["preview2022"])]
                towns = build(world, records, names, "before", "after")
                rows = main_rows(*revised(towns, fpm.MAIN), gaps_of(towns))
                found.setdefault("main", []).append(fit(pieces(rows))[1])
    return {"runs": SYNTHETIC_RUNS} | {
        k: {"mean": round(sum(v) / len(v), 4), "standard_deviation": round(spread(v), 4)}
        for k, v in found.items()}


def figure(results):
    """SVG: gap between the count and the records, by distance from the nearest threshold."""
    x = lambda v: 70 + (v + 0.12) / 0.24 * 660
    y = lambda v: 300 - (v + 0.02) / 0.08 * 220
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 390" '
           'font-family="Arial, sans-serif" role="img" aria-label="Residents counted beyond what '
           'other records suggest, by distance from an FPM threshold, in 2010 and 2022">',
           '<rect width="760" height="390" fill="#fff"/>',
           '<text x="20" y="26" font-size="17" font-weight="bold" fill="#111">'
           "Census counts run ahead of other records near FPM thresholds</text>",
           '<text x="20" y="46" font-size="12" fill="#444">Residents counted beyond what voters, '
           "pupils, births, deaths and vehicles suggest. 95% intervals.</text>"]
    for level in (-0.02, 0, 0.02, 0.04, 0.06):
        out.append(f'<line x1="70" x2="730" y1="{y(level):.1f}" y2="{y(level):.1f}" '
                   f'stroke="{"#888" if level == 0 else "#ddd"}"/><text x="62" y="{y(level) + 4:.1f}" '
                   f'font-size="12" text-anchor="end" fill="#555">{level * 100:+.0f}%</text>'
                   .replace("+0%", "0"))
    out.append(f'<line x1="{x(0)}" x2="{x(0)}" y1="70" y2="300" stroke="#111" '
               'stroke-dasharray="4 4"/>')
    for year, color, shift, place in (("2010", "#5b7083", -7, 80), ("2022", "#c2560c", 7, 150)):
        out.append(f'<circle cx="{place}" cy="66" r="5" fill="{color}"/>'
                   f'<text x="{place + 10}" y="70" font-size="13" fill="#111">{year}</text>')
        for bin_ in results["after_protocol"][year]["profile"]:
            at, gap = x(bin_["from"] + 0.015) + shift, bin_["gap"]
            low, high = gap["interval"]
            out.append(f'<line x1="{at:.1f}" x2="{at:.1f}" y1="{y(low):.1f}" y2="{y(high):.1f}" '
                       f'stroke="{color}" stroke-width="2"/><circle cx="{at:.1f}" '
                       f'cy="{y(gap["estimate"]):.1f}" r="5" fill="{color}"/>')
    for v in (-0.12, -0.06, 0, 0.06, 0.12):
        label = "threshold" if v == 0 else f"{v * 100:+.0f}%"
        out.append(f'<text x="{x(v):.1f}" y="320" font-size="12" text-anchor="middle" '
                   f'fill="#555">{label}</text>')
    out.append('<text x="400" y="342" font-size="12" text-anchor="middle" fill="#444">Distance of '
               "the census count from the nearest threshold</text>"
               '<text x="20" y="376" font-size="11" fill="#555">Sources: IBGE, TSE, INEP, Senatran. '
               "Calculation: scripts/fpm-independent-records.py</text></svg>")
    return "\n".join(out) + "\n"


def analyze(data, records):
    bar = expected(data)
    out = {"power": power(data, records)}
    towns = build(data, records, NOW + THEN, "preview2022", "census2022")
    gaps = gaps_of(towns)
    real, other = revised(towns, fpm.MAIN)
    parts = pieces(main_rows(real, other, gaps))
    theta = estimate(parts, 1)
    out["main"] = {"towns_near": len(real), "towns_elsewhere": len(other), "gap": theta}
    away = pieces([(r, [x[0], x[2], x[3]], y) for r, x, y in main_rows([], other, gaps)])
    out["ruler_check"] = {"share_of_revision_missing_from_records_elsewhere": estimate(away, 1)}
    out["placebo"] = []
    for f in fpm.FRACTIONS:
        near, rest = revised(towns, fpm.placebo_points(fpm.MAIN, f))
        out["placebo"].append({"towns": len(near), "gap": estimate(pieces(main_rows(near, rest, gaps)), 1)})
    out["main"]["verdict"] = verdict(theta, bar["expected_gap"], out["placebo"])
    cross = lambda t: fpm.coefficient(t["after"]) > fpm.coefficient(t["before"])
    out["crossers_only"] = {"towns": sum(map(cross, real)), "gap": estimate(
        pieces(main_rows([t for t in real if cross(t)], other, gaps)), 1)}
    out["without_one_record"] = {}
    for name in ("voters", "school", "births", "deaths", "vehicles"):
        names = [n for n in NOW + THEN if not n.startswith(name)]
        some = build(data, records, names, "preview2022", "census2022")
        g = gaps_of(some)
        out["without_one_record"][name] = estimate(pieces(main_rows(*revised(some, fpm.MAIN), g)), 1)
    out["one_record"] = {}
    for name in ("voters", "school", "births", "deaths", "vehicles"):
        names = [n for n in NOW if n.startswith(name)]
        some = build(data, records, names, "preview2022", "census2022")
        g = gaps_of(some)
        out["one_record"][name] = estimate(pieces(main_rows(*revised(some, fpm.MAIN), g)), 1)
    out["levels"] = {year: level_test(data, records, year, *rest) for year, *rest in LEVELS}
    out["levels_pooled"] = pooled_level(data, records)
    out["homes"] = homes_test(data, records)
    out["after_protocol"] = after_protocol(data, records)
    return out


def fetch(folder):
    survey = f"{fpm.API}/v1/pesquisas"
    codes = json.loads(fpm.POPULATIONS.read_text())["code"]

    def panel(name, number, periods, indicators):
        url = (f"{survey}/{number}/periodos/{'%7C'.join(map(str, periods))}"
               f"/indicadores/{'%7C'.join(map(str, indicators))}/resultados/N6")
        rows = json.loads(fpm.download(url, folder / name).read_text())
        return {r["id"]: {int(x["localidade"]): x["res"] for x in r["res"]} for r in rows}

    def add(table, years):
        out = []
        for code in codes:
            values = [table.get(code // 10, {}).get(str(y)) for y in years]
            ok = all(v and v.isdigit() for v in values)
            out.append(sum(map(int, values)) if ok else None)
        return out

    columns = {}
    school = panel("school.json", 13, (2010, 2022), (5908,))[5908]
    civil = panel("civil.json", 20, (2008, 2009, 2010, 2018, 2019, 2020, 2021, 2022), (29778, 29786))
    cars = panel("vehicles.json", 22, (2010, 2022), (28120,))[28120]
    columns["school2010"], columns["school2022"] = add(school, [2010]), add(school, [2022])
    columns["births2008_2010"] = add(civil[29778], range(2008, 2011))
    columns["births2019_2022"] = add(civil[29778], range(2019, 2023))
    columns["deaths2008_2010"] = add(civil[29786], range(2008, 2011))
    columns["deaths2018_2022"] = add(civil[29786], range(2018, 2023))
    columns["vehicles2010"], columns["vehicles2022"] = add(cars, [2010]), add(cars, [2022])

    def plain(text):
        text = unicodedata.normalize("NFKD", text.upper()).encode("ascii", "ignore").decode()
        return re.sub("[^A-Z]", "", text)

    places = json.loads(fpm.download(f"{fpm.API}/v1/localidades/municipios?view=nivelado",
                                     folder / "mun.json").read_text())
    known = {(p["UF-sigla"], plain(p["municipio-nome"])): p["municipio-id"] for p in places}
    # Electoral court spellings that differ from IBGE's.
    known.update({(uf, plain(name)): code for uf, name, code in ALIASES})
    for year in (2010, 2022):
        url = ("https://cdn.tse.jus.br/estatistica/sead/odsele/detalhe_votacao_munzona/"
               f"detalhe_votacao_munzona_{year}.zip")
        archive = zipfile.ZipFile(fpm.download(url, folder / url.split("/")[-1]))
        name = next(n for n in archive.namelist() if n.endswith(("_BRASIL.csv", "_BR.csv")))
        voters, lost = {}, set()
        with archive.open(name) as raw:
            for r in csv.DictReader(io.TextIOWrapper(raw, encoding="latin1"), delimiter=";"):
                if r["NR_TURNO"] != "1" or r["DS_CARGO"].upper() != "PRESIDENTE":
                    continue
                if r["SG_UF"] in ("ZZ", "VT") or r["ST_VOTO_EM_TRANSITO"] != "N":
                    continue
                code = known.get((r["SG_UF"], plain(r["NM_MUNICIPIO"])))
                if code is None:
                    lost.add((r["SG_UF"], r["NM_MUNICIPIO"]))
                else:
                    voters[code] = voters.get(code, 0) + int(r["QT_APTOS"])
        if lost:
            print(f"TSE {year}: no IBGE match for {len(lost)}")
        columns[f"voters{year}"] = [voters.get(c) for c in codes]

    sidra = "https://apisidra.ibge.gov.br/values/t"
    homes = json.loads(fpm.download(f"{sidra}/4712/n6/all/v/381,382/p/2022/h/n/f/c",
                                    folder / "homes.json").read_text())
    kinds = json.loads(fpm.download(
        f"{sidra}/4711/n6/all/v/617/p/2022/c3/59998,59999,60000,60002,60003/h/n/f/c",
        folder / "kinds.json").read_text())
    found = {}
    for r in homes:
        found[(int(r["D1C"]), r["D2C"])] = r["V"]
    for r in kinds:
        found[(int(r["D1C"]), r["D4C"])] = r["V"]
    for name, key in (("homes_occupied", "381"), ("homes_residents", "382"),
                      ("homes_no_interview", "60000"), ("homes_vacant", "60002"),
                      ("homes_seasonal", "60003")):
        values = [found.get((c, key)) for c in codes]
        columns[name] = [int(v) if v and v.isdigit() else 0 if v == "-" else None for v in values]
    return {
        "source": "TSE (registered voters, first round of 2010 and 2022), INEP via IBGE (primary "
        "enrolment), IBGE civil registry (births and deaths by residence), Senatran via IBGE "
        "(vehicles) and IBGE tables 4711 and 4712 (homes). Same town order as fpm-populations.json.",
        "retrieved": "2026-12-30",
        "records": columns,
    }


ALIASES = [
    ("RR", "São Luiz", 1400605), ("MA", "Governador Edison Lobão", 2104552),
    ("RN", "Boa Saúde", 2405306), ("PA", "Eldorado dos Carajás", 1502954),
    ("SP", "São Luís do Paraitinga", 3550001), ("MT", "Santo Antônio do Leverger", 5107800),
    ("RO", "Espigão do Oeste", 1100098), ("MG", "Barão de Monte Alto", 3105509),
    ("PA", "Santa Isabel do Pará", 1506500), ("BA", "Camacã", 2905602),
    ("MG", "São Thomé das Letras", 3165206), ("RO", "Alvorada do Oeste", 1100346),
    ("MG", "Dona Eusébia", 3122900), ("SE", "Amparo de São Francisco", 2800100),
    ("SP", "Embu", 3515004), ("SC", "Luís Alves", 4210001),
    ("TO", "Couto de Magalhães", 1706001), ("TO", "Fortaleza do Tabocão", 1708254),
    ("PB", "São Domingos de Pombal", 2513968), ("SC", "Presidente Castelo Branco", 4213906),
    ("TO", "São Valério da Natividade", 1720499), ("RO", "Santa Luzia do Oeste", 1100296),
    ("RO", "Machadinho do Oeste", 1100130), ("BA", "Quinjingue", 2925907),
    ("PE", "Iguaraci", 2606903), ("PE", "Belém de São Francisco", 2601607),
    ("PB", "Campo de Santana", 2516409), ("PB", "Santarém", 2513653),
    ("RO", "Alta Floresta do Oeste", 1100015), ("CE", "Itapagé", 2306306),
    ("RO", "São Felipe do Oeste", 1101484), ("AP", "Água Branca do Amapari", 1600154),
    ("RO", "Nova Brasilândia do Oeste", 1100148), ("RN", "Arês", 2401206),
    ("RJ", "Trajano de Morais", 3305901),
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--power", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--synthetic", action="store_true")
    parser.add_argument("--fetch", type=Path)
    args = parser.parse_args()
    if args.fetch:
        args.fetch.mkdir(parents=True, exist_ok=True)
        text = json.dumps(fetch(args.fetch), ensure_ascii=False, separators=(",", ":"))
        RECORDS.write_text(text.replace('],"', '],\n"') + "\n")
    data = json.loads(fpm.POPULATIONS.read_text())
    records = json.loads(RECORDS.read_text())["records"]
    if args.power:
        print(json.dumps(power(data, records), indent=1))
        return
    saved = json.loads(RESULTS.read_text()) if RESULTS.exists() else {}
    if args.synthetic:
        saved["synthetic"] = synthetic(data, records)
        RESULTS.write_text(json.dumps(saved, indent=2) + "\n")
        print(json.dumps(saved["synthetic"], indent=1))
        return
    results = analyze(data, records)
    results["synthetic"] = saved.get("synthetic")  # slow, so only --synthetic recomputes it
    if args.check:
        if results != saved or figure(results) != CHART.read_text():
            sys.exit("Results differ from data/fpm-independent-records.json or its chart")
        print("Results match (the synthetic runs are not repeated here)")
        return
    RESULTS.write_text(json.dumps(results, indent=2) + "\n")
    CHART.write_text(figure(results))


if __name__ == "__main__":
    main()
