"""Redo R5, post-hoc: the cheap form with the later weeks' slope on the simulator's own spread.

stakes.week_values prices every week's win slope on this week's matchup-card spread. k2 keeps that for the
decision week and widens later weeks by the simulator's strength offset: sd_later = sqrt(sd_card^2 + 2 TAU^2)
(league_sim.TAU, no new constant), so a later week's weight is k x sd_card / sd_later. Reads cheap.json.

    python scripts/dev/r5/k2.py <stage4 scratch> <out>
"""
from __future__ import annotations

import json
import math
import pickle
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import replay as R  # noqa: E402

s4, out = Path(sys.argv[1]), Path(sys.argv[2])
cases = {(c["season"], c["week"]): c for c in pickle.load((s4 / "cases.pkl").open("rb"))}
data = pickle.load((out / "data.pkl").open("rb"))
rows = {(r["season"], r["week"], r["team"]): r for r in json.loads((out / "rows.json").read_text())["rows"]}
cheap = json.loads((out / "cheap.json").read_text())
J = ("J2", "J2n", "J1", "J3", "J3n")
agree = {"n": 0, "c": 0, "a": 0, "k": 0}
unscored, ratios, ratios_k, sp, d = 0, [], [], [], {j: [] for j in J}
dk = {j: [] for j in J}
for c in cheap:
    key = (c["season"], c["week"], c["team"])
    r, case = rows[key], cases[key[:2]]
    t = c["team"]
    opp = next(b if a == t else a for a, b in case["remaining"][0]["pairs"] if t in (a, b))
    sd = math.hypot(case["dists"][c["week"]][t][1], case["dists"][c["week"]][opp][1])
    f = sd / math.sqrt(sd * sd + 2 * R.TAU ** 2)
    W = [c["Wk"][0]] + [x * f for x in c["Wk"][1:]]
    _, _, pairs, gains = R.moves(data[c["season"]], c["week"], t)
    G = np.array(gains) if gains else np.zeros((0, len(W)))
    j = R.best(np, G, W)
    pick = list(pairs[j]) if j >= 0 else None
    for k in "nca":
        agree[k] += pick == r["pick"][k]
    agree["k"] += pick == c["pick"]
    ev = next((r["ev"][k] for k in "ancbf" if r["pick"][k] == pick), c["ev"] if c["pick"] == pick else None)
    if ev is None:
        unscored += 1
        ev = r["ev"]["a"]            # an unscored pick counts as no change (stated in the report)
    for x in J:
        d[x].append((key, ev[x] - r["ev"]["a"][x]))
        dk[x].append((key, c["ev"][x] - r["ev"]["a"][x]))
    if W[0] > 1e-6 and r["Un"][0] > 1e-6:
        ratios.append((np.mean(W[-3:]) / W[0]) / max(np.mean(r["Un"][-3:]) / r["Un"][0], 1e-9))
        ratios_k.append((np.mean(c["Wk"][-3:]) / c["Wk"][0]) / max(np.mean(r["Un"][-3:]) / r["Un"][0], 1e-9))
        a_, b_ = np.argsort(np.argsort(W)), np.argsort(np.argsort(r["Un"]))
        sp.append(float(np.corrcoef(a_, b_)[0, 1]))
rng = np.random.default_rng(5)


def boot(v):
    cl = {}
    for (s, w, t), x in v:
        cl.setdefault((s, t), []).append(x)
    keys = sorted(cl)
    s_, n_ = np.array([sum(cl[k]) for k in keys]), np.array([len(cl[k]) for k in keys])
    idx = rng.integers(0, len(keys), (4000, len(keys)))
    b = s_[idx].sum(1) / n_[idx].sum(1)
    m, se = s_.sum() / n_.sum(), b.std()
    return f"{100 * m:+.3f} ± {100 * se:.3f} (z {m / se if se else 0:+.1f})"


print("team-decisions", len(cheap), "| k2 pick equals n / c / a / k:", agree, "| k2 picks not scored:", unscored)
print("playoff weight (mean W15-17 / this week) against exact n: k2 pcts 10/25/50/75/90",
      [round(float(x), 2) for x in np.percentile(ratios, [10, 25, 50, 75, 90])],
      "| k", [round(float(x), 2) for x in np.percentile(ratios_k, [10, 25, 50, 75, 90])])
print("rank corr of k2 with exact n across weeks, median", round(float(np.nanmedian(sp)), 2))
print("k2 vs a:", " | ".join(f"{x} {boot(d[x])}" for x in J))
print("k  vs a:", " | ".join(f"{x} {boot(dk[x])}" for x in J))
