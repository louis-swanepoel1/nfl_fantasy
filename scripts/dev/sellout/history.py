"""Job 12: the league's past trades against the sellers' playoff odds, a snapshot of the keeper market,
finer odds bands and the week split. Research only.

    python scripts/dev/sellout/history.py <out dir with rows.json> <board.json>
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
out, board = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text())
rows = json.loads((out / "rows.json").read_text())
GOALS = json.loads((ROOT / "config.json").read_text())["goals"]
odds = {(r["season"], r["week"], r["team"]): r for r in rows}


def G(o, g=GOALS):
    return g["playoffs"] * o["playoff"] + g["title"] * o["title"] + g["avoid_last"] * (1 - o["last"])


now = [r for r in rows if r["sold"]]
nxt = [r for r in rows if r["next"]]
g1 = np.mean([(G(r["next"]) - G(r["base"])) / 51 for r in nxt])


def cost(r, x="3.0", g=GOALS):
    return (G(r["base"], g) - G(r["sold"][x], g)) / (float(x) * ((15 - r["week"]) + 4.5))


print("next per point", g1)
print("\nfiner bands (rate = keeper points per chart point at break-even, next season in full)")
cl = sorted({(r["season"], r["team"]) for r in rows})
by = {}
for r in rows:
    by.setdefault((r["season"], r["team"]), []).append(r)
rng = np.random.default_rng(3)
edges = [0, .02, .05, .10, .15, .20, .25, .30, .40, .50, 1.01]
boots = []
for _ in range(1000):
    rs = [r for i in rng.integers(0, len(cl), len(cl)) for r in by[cl[i]]]
    bg = np.mean([(G(r["next"]) - G(r["base"])) / 51 for r in rs if r["next"]])
    boots.append([np.mean([cost(r) for r in rs if r["sold"] and a <= r["base"]["playoff"] < b] or [np.nan]) / bg
                  for a, b in zip(edges, edges[1:])])
boots = np.array(boots)
for i, (a, b) in enumerate(zip(edges, edges[1:])):
    rs = [r for r in now if a <= r["base"]["playoff"] < b]
    print(f"{a:.2f}-{min(b, 1):.2f} n {len(rs):3d} ts {len({(r['season'], r['team']) for r in rs}):2d} made "
          f"{sum(r['made'] for r in rs)}/{len(rs)} rate {np.mean([cost(r) for r in rs]) / g1:.2f} "
          f"[{np.nanpercentile(boots[:, i], 2.5):.2f},{np.nanpercentile(boots[:, i], 97.5):.2f}]")

print("\nby week: league-average cost per chart point over next (all teams), out teams (<10%), title-only delta")
T1 = {"playoffs": 0, "title": 1, "avoid_last": 0}
gt = np.mean([(G(r["next"], T1) - G(r["base"], T1)) / 51 for r in nxt])
for w in range(6, 13):
    rs = [r for r in now if r["week"] == w]
    lo = [r for r in rs if r["base"]["playoff"] < .10]
    print(w, f"avg rate {np.mean([cost(r) for r in rs]) / g1:.2f}",
          f"out n {len(lo)} rate {np.mean([cost(r) for r in lo]) / g1:.2f}" if lo else "out n 0",
          f"title-only delta {gt / np.mean([cost(r, g=T1) for r in rs]):.2f}")

print("\nG in points of odds: an out team (<10%) selling 3 a week at Week 9 = 31.5 chart points")
lo = [r for r in now if r["base"]["playoff"] < .10]
c = np.mean([cost(r) for r in lo])
print(f"cost {100 * c * 31.5:.2f} pts of G; last-place odds +{100 * 31.5 * np.mean([(r['sold']['3.0']['last'] - r['base']['last']) / (3 * ((15 - r['week']) + 4.5)) for r in lo]):.2f} pts;"
      f" a 20 / 40-point keeper gain = {100 * 20 * g1:.2f} / {100 * 40 * g1:.2f} pts of G")

print("\nrealised, team-seasons under 10% / 25% at any week 6-12")
for cut in (.10, .25):
    ts = {}
    for r in now:
        if r["base"]["playoff"] < cut:
            ts.setdefault((r["season"], r["team"]), r)
    print(cut, len(ts), "made", sum(r["made"] for r in ts.values()), "last", sum(r["last"] or 0 for r in ts.values()),
          "of decided", sum(r["last"] is not None for r in ts.values()))

print("\npast trades: each side's odds at the trade week, chart points (ros) and keeper points (next) received")
rep = json.loads((ROOT / "reports" / "trades.json").read_text())
n = sell = 0
for t in rep["rows"]:
    o = {rid: odds.get((t["season"], min(max(t["week"], 1), 14), int(rid))) for rid in t["sides"]}
    if any(v is None for v in o.values()):
        continue
    n += 1
    line = []
    for rid, s in t["sides"].items():
        b = o[rid]["base"]
        line.append(f"{t['names'][rid][:14]:14s} po {b['playoff']:.2f} last {b['last']:.2f} ros {s['ros']:+6.1f} next {s['next']:+6.1f}")
    lowest = min(t["sides"], key=lambda rid: o[rid]["base"]["playoff"])
    s = t["sides"][lowest]
    tag = "SELL" if (s["ros"] < -3 and s["next"] > 3) else ("buy" if (s["ros"] > 3 and s["next"] < -3) else "")
    sell += tag == "SELL"
    print(t["season"], f"W{t['week']:2d}", " | ".join(line), tag)
print("trades", n, "where the lower-odds side sold points for keeper value", sell)

print("\nkeeper market snapshot (board week", board.get("week"), ")")
ch = board["trades"]["chart"]
delta = board["trades"]["engine"]["delta"]
po = {t["roster_id"]: t for t in board["league_odds"]["teams"]}
c = board["trades"]["engine"]["c"]
for rid in sorted(po, key=lambda r: po[r]["playoff_prob"]):
    mine = sorted([x for x in ch if x.get("owner_roster") == rid and x.get("keepable") and x["keeper_value"] > 0],
                  key=lambda x: -x["keeper_value"])
    kv = [round(x["keeper_value"] / delta, 1) for x in mine]
    print(f"{po[rid]['team'][:22]:22s} po {po[rid]['playoff_prob']:.2f} last {po[rid]['last_prob']:.2f} c {c.get(str(rid), c.get(rid))} "
          f"keepers {kv[:2]} spare {kv[2:]} ros of top5 {[round(x['ros_value']) for x in sorted([x for x in ch if x.get('owner_roster') == rid], key=lambda x: -x['ros_value'])[:5]]}")
