"""Job 12 of reports/research_stakes_edges.md: should a team that is out sell current points for keepers?

Research only (numpy; never imported at runtime). Reads Stage 4's point-in-time cases
(scripts/dev/stage4/odds.py prep -> cases.pkl: this league 2023-26, as-of weeks 1-14) and its numpy
simulator, and measures on the owner's goals (config.json):

    G = playoffs x P(playoffs) + title x P(title) + avoid_last x (1 - P(last))

- now:  what a team loses in G when its lineup is X points a week weaker from the as-of week on
        (Weeks 6-12, the weeks before the trade deadline), per chart point sold
        (chart point = a point a week, Weeks 15-17 at 1.5x: trades.py's currency);
- next: what a season point above replacement is worth in G at the start of a season (the as-of
        Week 1 cases), i.e. what a keeper point buys;
- the break-even exchange rate now/next by playoff-odds band, with a bootstrap over team-seasons.

    python scripts/dev/sellout/measure.py sims <stage4 scratch> <out dir>
    python scripts/dev/sellout/measure.py score <out dir>
"""
from __future__ import annotations

import importlib.util
import json
import pickle
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
spec = importlib.util.spec_from_file_location("odds", ROOT / "scripts" / "dev" / "stage4" / "odds.py")
OD = importlib.util.module_from_spec(spec)
spec.loader.exec_module(OD)
LS = OD.LS

TAU, BLEND = OD.TODAY
N = 20000
SELL = (3.0, 6.0)            # points a week sold (a flex starter over his replacement; a star)
NEXT_B = 3.0                 # points a week added all next season (51 season points)
WEEKS = list(range(6, 13))   # as-of weeks: mid-season to the trade deadline (Week 12)
PO_W = 1.5                   # chart weight of Weeks 15-17
GOALS = json.loads((ROOT / "config.json").read_text())["goals"]


def blended(case):
    """The case with the form blend already applied (as trades.contention does), so a shift is a roster change."""
    d = LS.blend_form(case["teams"], case["results"], case["dists"], BLEND)
    return {**case, "dists": d}


def shifted(case, t, x):
    d = {w: {k: ((mu + x, sd) if k == t else (mu, sd)) for k, (mu, sd) in dd.items()}
         for w, dd in case["dists"].items()}
    return {**case, "dists": d}


def sims(src: Path, out: Path):
    import numpy as np
    cases = pickle.load((src / "cases.pkl").open("rb"))
    rows = []
    for c in cases:
        if c["week"] not in WEEKS and c["week"] != 1 and c["week"] not in range(1, 15):
            continue
        b = blended(c)
        Z = OD.draws(np, b, N)
        base = OD.simulate_np(np, b, TAU, 0.0, "all", Z, N)["teams"]
        o = c["outcome"]
        for t in c["teams"]:
            r = {"season": c["season"], "week": c["week"], "team": t, "base": base[t],
                 "made": int(t in o["made"]), "last": None if o["last"] is None else int(t == o["last"]),
                 "champ": None if o["champ"] is None else int(t == o["champ"]), "sold": {}, "next": None}
            if c["week"] in WEEKS:
                for x in SELL:
                    r["sold"][str(x)] = OD.simulate_np(np, shifted(b, t, -x), TAU, 0.0, "all", Z, N)["teams"][t]
            if c["week"] == 1:
                r["next"] = OD.simulate_np(np, shifted(b, t, NEXT_B), TAU, 0.0, "all", Z, N)["teams"][t]
            rows.append(r)
        print(c["season"], c["week"], flush=True)
    (out / "rows.json").write_text(json.dumps(rows))


def G(o, goals=GOALS):
    return goals["playoffs"] * o["playoff"] + goals["title"] * o["title"] + goals["avoid_last"] * (1.0 - o["last"])


BANDS = [(0, .02), (.02, .05), (.05, .10), (.10, .25), (.25, .50), (.50, .75), (.75, 1.01)]


def score(out: Path):
    import numpy as np
    rows = json.loads((out / "rows.json").read_text())
    rng = np.random.default_rng(12)
    nxt = [r for r in rows if r["next"]]
    now = [r for r in rows if r["sold"]]
    res = {"goals": GOALS, "n_now": len(now), "n_next": len(nxt)}

    def next_per_point(rs, goals=GOALS):          # G per season point next season
        return float(np.mean([(G(r["next"], goals) - G(r["base"], goals)) / (NEXT_B * 17) for r in rs]))

    def cost(r, x, goals=GOALS):                  # G lost per chart point sold
        span = (15 - r["week"]) + PO_W * 3
        return (G(r["base"], goals) - G(r["sold"][x], goals)) / (float(x) * span)

    def part(r, x, k):
        span = (15 - r["week"]) + PO_W * 3
        d = r["base"][k] - r["sold"][x][k]
        return (-d if k == "last" else d) / (float(x) * span)

    clusters = sorted({(r["season"], r["team"]) for r in rows})
    by = {}
    for r in rows:
        by.setdefault((r["season"], r["team"]), []).append(r)

    def band_of(p):
        return next(i for i, (lo, hi) in enumerate(BANDS) if lo <= p < hi)

    def stats(rs_now, rs_next, x, goals=GOALS):
        g1 = next_per_point(rs_next, goals)
        o = []
        for i in range(len(BANDS)):
            b = [r for r in rs_now if band_of(r["base"]["playoff"]) == i]
            c = float(np.mean([cost(r, x, goals) for r in b])) if b else float("nan")
            o.append((c, c / g1 if g1 else float("nan")))
        avg = float(np.mean([cost(r, x, goals) for r in rs_now]))
        return g1, o, avg

    for x in [str(s) for s in SELL]:
        g1, o, avg = stats(now, nxt, x)
        boot = []
        for _ in range(1000):
            pick = [clusters[i] for i in rng.integers(0, len(clusters), len(clusters))]
            rs = [r for k in pick for r in by[k]]
            bg1, bo, bavg = stats([r for r in rs if r["sold"]], [r for r in rs if r["next"]], x)
            boot.append([bg1, bavg] + [v for c in bo for v in c])
        boot = np.array(boot)
        lo, hi = np.nanpercentile(boot, 2.5, axis=0), np.nanpercentile(boot, 97.5, axis=0)
        tab = []
        for i, (a, b) in enumerate(BANDS):
            rs = [r for r in now if band_of(r["base"]["playoff"]) == i]
            fin = [r for r in rs if r["last"] is not None]
            tab.append({
                "band": [a, min(b, 1.0)], "n": len(rs), "team_seasons": len({(r["season"], r["team"]) for r in rs}),
                "odds_playoff": float(np.mean([r["base"]["playoff"] for r in rs])) if rs else None,
                "odds_last": float(np.mean([r["base"]["last"] for r in rs])) if rs else None,
                "odds_title": float(np.mean([r["base"]["title"] for r in rs])) if rs else None,
                "made": float(np.mean([r["made"] for r in rs])) if rs else None,
                "made_n": int(sum(r["made"] for r in rs)),
                "last_rate": float(np.mean([r["last"] for r in fin])) if fin else None, "n_fin": len(fin),
                "last_n": int(sum(r["last"] for r in fin)),
                "cost": o[i][0], "cost_ci": [lo[2 + 2 * i], hi[2 + 2 * i]],
                "rate": o[i][1], "rate_ci": [lo[3 + 2 * i], hi[3 + 2 * i]],
                "parts": {k: float(np.mean([part(r, x, k) for r in rs])) if rs else None
                          for k in ("playoff", "title", "last")},
                "rate_no_last": stats(now, nxt, x, {**GOALS, "avoid_last": 0.0})[1][i][1],
                "rate_title_only": stats(now, nxt, x, {"playoffs": 0.0, "title": 1.0, "avoid_last": 0.0})[1][i][1],
            })
        res[x] = {"next_per_point": g1, "next_ci": [lo[0], hi[0]], "avg_cost": avg, "avg_ci": [lo[1], hi[1]],
                  "avg_rate": avg / g1, "bands": tab,
                  "next_title_only": next_per_point(nxt, {"playoffs": 0.0, "title": 1.0, "avoid_last": 0.0}),
                  "avg_title_only": stats(now, nxt, x, {"playoffs": 0.0, "title": 1.0, "avoid_last": 0.0})[2]}
    # the engine's c (title sensitivity over the league average of the same case, clipped 0.3-3) against
    # the same ratio on the owner's goals, by band
    x = str(SELL[0])
    T1 = {"playoffs": 0.0, "title": 1.0, "avoid_last": 0.0}
    cs = {}
    for r in now:
        cs.setdefault((r["season"], r["week"]), []).append(r)
    comp = [[] for _ in BANDS]
    for rs in cs.values():
        at, ag = np.mean([cost(r, x, T1) for r in rs]), np.mean([cost(r, x) for r in rs])
        for r in rs:
            comp[band_of(r["base"]["playoff"])].append(
                (min(3.0, max(0.3, cost(r, x, T1) / at)), max(cost(r, x, T1), 0) / at, cost(r, x) / ag))
    res["c"] = [{"band": list(BANDS[i][:1]) + [min(BANDS[i][1], 1.0)], "engine_c": float(np.mean([v[0] for v in c])),
                 "title_raw": float(np.mean([v[1] for v in c])), "goal_c": float(np.mean([v[2] for v in c]))}
                if c else None for i, c in enumerate(comp)]
    (out / "score.json").write_text(json.dumps(res, indent=1))
    for x in [str(s) for s in SELL]:
        s = res[x]
        print(f"\nsell {x}/wk  next/pt {s['next_per_point']:.5f} [{s['next_ci'][0]:.5f},{s['next_ci'][1]:.5f}]"
              f"  avg cost/pt {s['avg_cost']:.5f}  avg rate {s['avg_rate']:.2f}  title-only delta "
              f"{s['next_title_only'] / s['avg_title_only']:.3f}")
        for b in s["bands"]:
            if not b["n"]:
                continue
            print(f"{b['band'][0]:.2f}-{b['band'][1]:.2f} n {b['n']:3d} ts {b['team_seasons']:2d} "
                  f"po {b['odds_playoff']:.3f} made {b['made_n']}/{b['n']} last odds {b['odds_last']:.3f} "
                  f"last {b['last_n']}/{b['n_fin']} cost {b['cost'] * 1e3:.3f}e-3 "
                  f"rate {b['rate']:.2f} [{b['rate_ci'][0]:.2f},{b['rate_ci'][1]:.2f}] "
                  f"noLast {b['rate_no_last']:.2f} titleOnly {b['rate_title_only']:.2f} "
                  f"parts po {b['parts']['playoff'] * 1e3:.3f} ti {b['parts']['title'] * 1e3:.3f} "
                  f"la {b['parts']['last'] * 1e3:.3f}")
    for c in res["c"]:
        if c:
            print(c)


if __name__ == "__main__":
    if sys.argv[1] == "sims":
        sims(Path(sys.argv[2]), Path(sys.argv[3]))
    else:
        score(Path(sys.argv[2]))
