"""Redo R5: every table in reports/redo_r5_team_weight.md from <out>/rows.json (and cheap.json when there).

    python scripts/dev/r5/tables.py <out>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

out = Path(sys.argv[1])
blob = json.loads((out / "rows.json").read_text())
rows = blob["rows"]
cheap = {}
if (out / "cheap.json").exists():
    for r in json.loads((out / "cheap.json").read_text()):
        cheap[(r["season"], r["week"], r["team"])] = r
rng = np.random.default_rng(5)
PO = (15, 16, 17)


def stand(r):
    if r["week"] >= 15:
        return "playoff weeks"
    p = r["p"][0]
    return "contender" if p >= 0.8 else "out" if p < 0.2 else "bubble"


def band(r):
    w = r["week"]
    return "6-9" if w <= 9 else "10-12" if w <= 12 else "13-14" if w <= 14 else "15-17"


def state(r):
    d = r["week"]
    k = d - 15
    t, l = r["play"][0], r["play"][1]
    if d == 15:
        return ("title: plays W15" if t[0] > 0.99 else "title: W15 bye" if t[1] > 0.99 else
                "toilet: plays W15" if l[0] > 0.99 else "toilet: W15 bye")
    if t[k] > 0.99:
        return f"title game W{d}"
    if l[k] > 0.99:
        return f"last-place path W{d}"
    return f"no goal game W{d}"


def boot(rs, f):
    cl = {}
    for r in rs:
        cl.setdefault((r["season"], r["team"]), []).append(f(r))
    keys = sorted(cl)
    s = np.array([sum(cl[k]) for k in keys])
    c = np.array([len(cl[k]) for k in keys])
    if not len(keys):
        return None
    idx = rng.integers(0, len(keys), (4000, len(keys)))
    b = s[idx].sum(1) / c[idx].sum(1)
    m, se = s.sum() / c.sum(), b.std()
    return m, se, (m / se if se > 0 else 0.0), len(rs), len(keys)


def fmt(x):
    if x is None:
        return "–"
    m, se, z, n, k = x
    return f"{100 * m:+.3f} ± {100 * se:.3f} (z {z:+.1f}; {n}/{k})"


print("## rows", len(rows), "with a pick under a:", sum(r["pick"]["a"] is not None for r in rows))
print("\n## T1 weight shape, regular-season decisions: sum U(w) / sum U(d); next = mean regular week after d")
for key in ("U", "Un"):
    print(f"-- {key} ({'offset every week' if key == 'U' else 'decision week as the card'})")
    print("band | standing | n | next reg | W15 | W16 | W17 | po mean | U(d)x100")
    for b in ("6-9", "10-12", "13-14"):
        for s in ("contender", "bubble", "out", "all"):
            rs = [r for r in rows if band(r) == b and (s == "all" or stand(r) == s)]
            if not rs:
                continue
            ud = sum(r[key][0] for r in rs)
            nx = [np.mean(r[key][1:len(r["weeks"]) - 3]) for r in rs if len(r["weeks"]) > 4]
            po = [sum(r[key][len(r["weeks"]) - 3 + j] for r in rs) for j in range(3)]
            nxs = (sum(nx) / sum(r[key][0] for r in rs if len(r["weeks"]) > 4)) if nx else float("nan")
            print(f"{b} | {s} | {len(rs)} | {nxs:.2f} | " + " | ".join(f"{x / ud:.2f}" for x in po)
                  + f" | {sum(po) / 3 / ud:.2f} | {100 * ud / len(rs):.3f}")
print("\n## T1b per-team spread of the playoff weight (mean U(15..17) / U(d)), weeks 6-14")
for key in ("U", "Un"):
    v = [np.mean(r[key][-3:]) / r[key][0] for r in rows if r["week"] <= 14 and r[key][0] > 1e-5]
    print(key, "n", len(v), "pcts 10/25/50/75/90", [round(float(x), 2) for x in np.percentile(v, [10, 25, 50, 75, 90])],
          "today's bid form 1.5 x P: ", [round(float(x), 2) for x in np.percentile(
              [1.5 * r["p"][0] for r in rows if r["week"] <= 14], [10, 25, 50, 75, 90])])

print("\n## T2 playoff-week decisions by bracket state: goal change x100 per point, each week from d")
for d in PO:
    groups = {}
    for r in rows:
        if r["week"] == d:
            groups.setdefault(state(r), []).append(r)
    for s, rs in sorted(groups.items()):
        nw = len(rs[0]["weeks"])
        for key in ("U", "Un"):
            u = [np.mean([r[key][j] for r in rs]) for j in range(nw)]
            top = u[0] if u[0] > 1e-6 else max(u) if max(u) > 1e-6 else 1.0
            print(f"W{d} | {s} | n {len(rs)} | {key} x100 " + " ".join(f"{100 * x:.3f}" for x in u)
                  + " | normalised " + " ".join(f"{x / top:.2f}" for x in u)
                  + " | today's share " + " ".join(f"{np.mean([r['W']['a'][j] for r in rs]) / 1.5:.2f}" for j in range(nw)))
print("title and last parts of U (x100/pt) at W15 for the toilet group:")
for r in rows:
    if r["week"] == 15 and state(r).startswith("toilet: plays") and r["season"] == 2025:
        print(" ", r["team"], [[round(100 * x, 3) for x in p] for p in r["parts"]])

print("\n## T3 changed picks (team-decisions where the top add+drop differs; add; drop)")
ks = ["f", "b", "c", "n"]
for b in ("6-9", "10-12", "13-14", "15-17", "all"):
    rs = [r for r in rows if b == "all" or band(r) == b]
    line = [f"{b} n {len(rs)}"]
    for k in ks + ["c~n"]:
        x, y = ("c", "n") if k == "c~n" else ("a", k)
        pa = sum(r["pick"][x] != r["pick"][y] for r in rs)
        ad = sum((r["pick"][x] or [None, None])[0] != (r["pick"][y] or [None, None])[0] for r in rs)
        dr = sum((r["pick"][x] or [None, None])[1] != (r["pick"][y] or [None, None])[1] for r in rs)
        line.append(f"{k}: {pa}/{ad}/{dr}")
    print(" | ".join(line))
for s in ("contender", "bubble", "out"):
    rs = [r for r in rows if stand(r) == s]
    print(s, len(rs), " | ".join(f"{k}: {sum(r['pick']['a'] != r['pick'][k] for r in rs)}" for k in ks))

print("\n## T4 judges: mean goal change x100 per team-decision against a (today's waiver form)")
J = ["J2", "J2n", "J1", "J3", "J3n"]
cells = [("pooled", lambda r: True), ("2023", lambda r: r["season"] == 2023), ("2024", lambda r: r["season"] == 2024),
         ("2025", lambda r: r["season"] == 2025), ("2026", lambda r: r["season"] == 2026),
         ("weeks 6-9", lambda r: band(r) == "6-9"), ("weeks 10-12", lambda r: band(r) == "10-12"),
         ("weeks 13-14", lambda r: band(r) == "13-14"), ("weeks 15-17", lambda r: band(r) == "15-17"),
         ("contender", lambda r: stand(r) == "contender"), ("bubble", lambda r: stand(r) == "bubble"),
         ("out", lambda r: stand(r) == "out"),
         ("targeted (out, contender, playoff weeks)", lambda r: stand(r) != "bubble")]
for k in ks:
    print(f"-- {k} vs a")
    for name, f in cells:
        rs = [r for r in rows if f(r)]
        print(f"  {name}: " + " | ".join(f"{j} {fmt(boot(rs, lambda r, j=j: r['ev'][k][j] - r['ev']['a'][j]))}" for j in J))
print("-- c vs b, n vs b, n vs c (pooled)")
for x, y in (("c", "b"), ("n", "b"), ("n", "c"), ("b", "f")):
    print(f"  {x} vs {y}: " + " | ".join(f"{j} {fmt(boot(rows, lambda r, j=j: r['ev'][x][j] - r['ev'][y][j]))}" for j in J))
print("-- value of a's own pick (level), x100: " + " | ".join(
    f"{j} {fmt(boot(rows, lambda r, j=j: r['ev']['a'][j]))}" for j in J))

print("\n## T5 implied bid: weighted points a week of a's pick under each weight / under a")
for s in ("contender", "bubble", "out", "playoff weeks", "all"):
    rs = [r for r in rows if r["bid"] and r["bid"][1] > 1e-9 and (s == "all" or stand(r) == s)]
    for name, j in (("c", 0), ("n", 2), ("b", 3)):
        v = [r["bid"][j] / r["bid"][1] for r in rs]
        print(f"{s} | {name}/a | n {len(v)} | pcts 10/25/50/75/90 "
              + " ".join(f"{x:.2f}" for x in np.percentile(v, [10, 25, 50, 75, 90]))
              + f" | moved 25%+ {sum(abs(x - 1) >= 0.25 for x in v)}")

if cheap:
    print("\n## T6 cheap form k (stakes.week_values on league_sim's swing), weeks 6-14")
    rs = [r for r in rows if (r["season"], r["week"], r["team"]) in cheap]

    def spear(a, b):
        ra, rb = np.argsort(np.argsort(a)), np.argsort(np.argsort(b))
        return float(np.corrcoef(ra, rb)[0, 1]) if len(a) > 2 and np.std(ra) > 0 and np.std(rb) > 0 else float("nan")
    for key in ("U", "Un"):
        sp = [spear(cheap[(r["season"], r["week"], r["team"])]["Wk"], r[key]) for r in rs]
        ratio = []
        for r in rs:
            wk = cheap[(r["season"], r["week"], r["team"])]["Wk"]
            if wk[0] > 1e-6 and r[key][0] > 1e-6:
                ratio.append((np.mean(wk[-3:]) / wk[0]) / max(np.mean(r[key][-3:]) / r[key][0], 1e-9))
        print(key, "rank corr of k with it across weeks, median", round(float(np.nanmedian(sp)), 2),
              "| k's playoff weight / its playoff weight, pcts 25/50/75",
              [round(float(x), 2) for x in np.percentile(ratio, [25, 50, 75])])
    for other in ("a", "c", "n"):
        print(f"k pick == {other} pick:", sum(cheap[(r['season'], r['week'], r['team'])]["pick"] == r["pick"][other] for r in rs), "of", len(rs))
    for other in ("a", "n", "c"):
        print(f"  k vs {other}: " + " | ".join(
            f"{j} {fmt(boot(rs, lambda r, j=j: cheap[(r['season'], r['week'], r['team'])]['ev'][j] - r['ev'][other][j]))}" for j in J))
    for other in ("c", "n"):
        print(f"  (same rows) {other} vs a: " + " | ".join(
            f"{j} {fmt(boot(rs, lambda r, j=j: r['ev'][other][j] - r['ev']['a'][j]))}" for j in J))
    ts = [c["t_sim"] for c in cheap.values()]
    tw = [c["t_wv"] for c in cheap.values()]
    print("league_sim.simulate(n=10000, views=12 teams) seconds, median", round(float(np.median(ts)), 1),
          "| stakes.week_values per board, ms, median", round(1000 * float(np.median(tw)), 3))
