"""Derivation job 8, task 2, idea trade_bars (research only; standard library).

    python3 scripts/dev/smallbars/trade_bars.py <pad> [--record]

Step 1, the count gate: league trades 2023-26 (<pad>/cache/sleeper_league_*_transactions_*, type 'trade', complete)
and the team-seasons that made one. Step 2, MIN_CAL_TRADES as registered: reports/trades.json's valued trades
(trades_fit.py: each side's rest-of-season and next-season points), in time order; the league's implied rate is
refitted on the trades before each one (trades_fit's own weighted fit) and scores that trade's imbalance
|ros + d x next| / gross against DEFAULT_DELTA 0.25. For each n: implied used from n earlier trades, else the
default. Today's n = 10 is the control (exactly 0). Nothing live is read or changed. Seed count 0.
"""
from __future__ import annotations

import glob
import json
import math
import random
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import protocol  # noqa: E402
import trades as TR  # noqa: E402

REG = ROOT / "reports" / "registry" / "derive_small_bars_20261229.jsonl"
SEASONS = [2023, 2024, 2025, 2026]
GRID = list(range(0, 31)) + [10 ** 6]          # 10**6 = never (the fallback always); 0 = always the implied rate


def counts(cache: Path) -> dict:
    out = {}
    for lf in sorted(glob.glob(str(cache / "sleeper_league_*.json"))):
        name = Path(lf).name
        if name.count("_") != 2:
            continue
        lg = json.loads(Path(lf).read_text())
        lg = lg.get("data", lg) if isinstance(lg, dict) else lg
        yr, lid = int(lg["season"]), lg["league_id"]
        seen, teams, by_week = set(), set(), defaultdict(int)
        for tf in glob.glob(str(cache / f"sleeper_league_{lid}_transactions_*.json")):
            tx = json.loads(Path(tf).read_text())
            tx = tx.get("data", tx) if isinstance(tx, dict) else tx
            for t in tx or []:
                if t.get("type") == "trade" and t.get("status") == "complete" and t["transaction_id"] not in seen:
                    seen.add(t["transaction_id"])
                    teams.update(t.get("roster_ids") or [])
                    by_week[t.get("leg")] += 1
        out[yr] = {"trades": len(seen), "team_seasons_with_a_trade": len(teams), "teams": sorted(teams)}
    return out


def implied(rows):
    num = den = 0.0
    for s in rows:
        w = 1.0 / (s["gross"] ** 2)
        num += w * s["ros"] * s["next"]
        den += w * s["next"] ** 2
    return max(0.0, min(2.0, -num / den)) if den else None


def imb(s, d):
    return abs(s["ros"] + d * s["next"]) / max(s["gross"], 1e-9)


def main():
    pad = Path(sys.argv[1])
    cnt = counts(pad / "cache")
    tot = sum(c["trades"] for c in cnt.values())
    ts = sum(c["team_seasons_with_a_trade"] for c in cnt.values())
    print("trades by season:", {y: (c["trades"], c["team_seasons_with_a_trade"]) for y, c in sorted(cnt.items())})
    print(f"total {tot} trades; {ts} of 48 team-seasons made one")

    rep = json.loads((ROOT / "reports" / "trades.json").read_text())
    rows = sorted(rep["rows"], key=lambda r: (r["season"], r["week"], r["transaction_id"]))
    use = []
    for r in rows:
        a = sorted(r["sides"])[0]
        s = r["sides"][a]
        if s["gross"] > 0:
            use.append({**s, "season": r["season"], "week": r["week"], "has_next": abs(s["next"]) > 1e-9})
    print(f"valued trades (reports/trades.json, built {rep['built']}): {len(rows)}, usable {len(use)}, "
          f"with a next-season side {sum(u['has_next'] for u in use)}")
    # each trade i: the rate the i earlier trades imply
    fr = []
    for i, s in enumerate(use):
        d = implied(use[:i])
        fr.append({"i": i, "season": s["season"], "d": d, "imb_def": imb(s, TR.DEFAULT_DELTA),
                   "imb_imp": imb(s, d) if d is not None else imb(s, TR.DEFAULT_DELTA), "has_next": s["has_next"]})
    print(" i season implied  imb(default) imb(implied)")
    for f in fr:
        print(f"{f['i']:>2} {f['season']}  {('%.3f' % f['d']) if f['d'] is not None else '  -  '}   {f['imb_def']:.3f}       {f['imb_imp']:.3f}")

    def loss(f, n):
        return f["imb_imp"] if (f["d"] is not None and f["i"] >= n) else f["imb_def"]

    def gain_rows(n, sel=None):           # gain against today's 10 per trade (positive = n is better)
        return [(f["season"], loss(f, TR.MIN_CAL_TRADES) - loss(f, n)) for f in fr if sel is None or f["season"] in sel]

    def stat(xs):
        if len(xs) < 2:
            return {"gain": sum(xs) / max(len(xs), 1), "se": None, "z": None, "n": len(xs)}
        m, sd = statistics.mean(xs), statistics.stdev(xs)
        se = sd / math.sqrt(len(xs))
        return {"gain": m, "se": se, "z": (m / se if se > 0 else 0.0), "n": len(xs)}

    table = {}
    for n in GRID:
        g = [x for _, x in gain_rows(n)]
        table[n] = stat(g) | {"changed": sum(1 for x in g if abs(x) > 1e-12)}
    assert all(abs(x) < 1e-15 for _, x in gain_rows(TR.MIN_CAL_TRADES)), "control must score exactly 0"
    print("control (n = 10) scores exactly 0: True")
    print("  n   mean imbalance gain vs 10   se      z   trades that change")
    for n in GRID:
        t = table[n]
        print(f"{'never' if n > 100 else n:>5}  {t['gain']:+.4f}  {t['se'] or 0:.4f}  {t['z'] or 0:+.2f}  {t['changed']}")
    best = max(GRID, key=lambda n: (table[n]["gain"], n))
    best_se = table[best]["se"] or 0.0
    plateau = [n for n in GRID if table[n]["gain"] >= table[best]["gain"] - best_se]
    # nested: each season at the n the seasons before it chose (2023: the other three)
    nested, nested_gain = {}, []
    for s in SEASONS:
        tr = [t for t in SEASONS if t < s] or [t for t in SEASONS if t != s]
        pick = max(GRID, key=lambda n: (sum(x for _, x in gain_rows(n, tr)), n))
        nested[s] = pick
        nested_gain += [x for _, x in gain_rows(pick, [s])]
    random.seed(29)
    boots = []
    for _ in range(2000):
        idx = [random.randrange(len(fr)) for _ in fr]
        boots.append(max(GRID, key=lambda n: (sum(loss(fr[i], 10) - loss(fr[i], n) for i in idx), n)))
    boots.sort()
    lo, hi = boots[int(0.025 * len(boots))], boots[int(0.975 * len(boots)) - 1]
    never_share = sum(1 for b in boots if b > 100) / len(boots)
    per_season = {}
    for s in SEASONS:
        st = stat([x for _, x in gain_rows(best, [s])])
        per_season[s] = st
    name = lambda n: "never" if n > 100 else n
    print(f"pooled optimum n = {name(best)} (bootstrap 95% over trades {name(lo)} to {name(hi)}; 'never' in {never_share:.0%} of resamples)")
    print(f"plateau (within 1 SE of best): {[name(n) for n in plateau]}; centre {name(sorted(plateau)[len(plateau) // 2])}")
    print(f"nested picks {({s: name(n) for s, n in nested.items()})}; walk-forward gain {stat(nested_gain)}")
    print("optimum vs today by season:", {s: (round(v["gain"], 4), None if v["z"] is None else round(v["z"], 2), v["n"]) for s, v in per_season.items()})
    # the implied rate's path and the plain comparison: implied (any history) against the default
    d_all = [f["imb_def"] - f["imb_imp"] for f in fr if f["d"] is not None]
    print("implied (from the 1st earlier trade) against the default, all trades:", stat(d_all))
    d_next = [f["imb_def"] - f["imb_imp"] for f in fr if f["d"] is not None and f["has_next"]]
    print("  ... trades with a next-season side only:", stat(d_next))
    res = {"counts": {str(y): {k: v for k, v in c.items() if k != "teams"} for y, c in cnt.items()}, "trades": tot,
           "team_seasons_with_a_trade": ts, "team_seasons": 48, "valued": len(rows), "usable": len(use),
           "with_next_side": sum(u["has_next"] for u in use),
           "min_cal_trades": {"today": TR.MIN_CAL_TRADES, "control_zero": True,
                              "table": {str(name(n)): {k: (round(v, 5) if isinstance(v, float) else v) for k, v in table[n].items()} for n in GRID},
                              "pooled_optimum": name(best), "boot95": [name(lo), name(hi)], "never_share": round(never_share, 3),
                              "plateau": [name(n) for n in plateau], "plateau_centre": name(sorted(plateau)[len(plateau) // 2]),
                              "nested_picks": {str(s): name(n) for s, n in nested.items()},
                              "nested_gain": stat(nested_gain),
                              "per_season_optimum_vs_today": {str(s): v for s, v in per_season.items()},
                              "implied_vs_default_all": stat(d_all), "implied_vs_default_next_side": stat(d_next)},
           "seeds": 0}
    (pad / "out").mkdir(exist_ok=True)
    (pad / "out" / "trade_bars.json").write_text(json.dumps(res, indent=1))
    if "--record" in sys.argv:
        verdict = sys.argv[sys.argv.index("--record") + 1] if len(sys.argv) > sys.argv.index("--record") + 1 else ""
        protocol.Registry(REG).record("trade_bars", "trade_count_gate", res | {"verdict": verdict})
        print("recorded")


if __name__ == "__main__":
    main()
