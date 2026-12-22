"""Stage 10 (bid ladder): the data. research_rival_demand's bidder seats with what the ladder needs beside
them: the market's quantile grid, the value in dollars, the class, the need, and what the winner then got.

    python3 scripts/dev/stage10/build.py --cache <shared .cache> --out <scratch>/seats.json

Offline (cached Sleeper data), about two minutes. Reads only; writes the one --out file.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import bid_value as bv  # noqa: E402
import lineup as LU  # noqa: E402
import research_rival_demand as rr  # noqa: E402
from sources import nflverse_team  # noqa: E402

QS = (0.5, 0.6, 0.75, 0.9, 0.95)
STARTERS = {"RB": 24, "WR": 36, "TE": 12}     # go_for_it.starter_counts on this league (CLAUDE.md rule 8)
LAST = {}


def market_grid(rows, season, leg, pos, value, avg_left_now, neighbours=12):
    """bid_value.market_before with any quantile (the same pool, weights and neighbours)."""
    pool = [r for r in rows if r["pos"] == pos and (r["season"], r["leg"]) < (season, leg)]
    if not pool:
        return {str(q): 0.0 for q in QS}
    vals = [r["value"] for r in pool]
    mu = sum(vals) / len(vals)
    scale = max(1.0, math.sqrt(sum((v - mu) ** 2 for v in vals) / len(vals)))
    cur = bv.season_share(season, season)
    wtd = [(r, (1.0 / (1.0 + abs(r["value"] - value) / (0.25 * scale))) * bv.season_share(r["season"], season) / cur)
           for r in pool]
    wtd.sort(key=lambda x: -x[1])
    fr = [(r["frac"], w) for r, w in wtd[:neighbours]]
    return {str(q): round(bv.wquant(fr, q) * avg_left_now, 1) for q in QS}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    cd = Path(a.cache)
    c = rr.Cache(cd)
    cfg = json.loads((ROOT / "config.json").read_text())
    sps = json.loads((cd / "sleeper_players.json").read_text())
    games = defaultdict(set)
    with open(cd / "games.csv") as fh:
        for gm in csv.DictReader(fh):
            games[(int(gm["season"]), int(gm["week"]))].update(
                {nflverse_team(gm["home_team"]), nflverse_team(gm["away_team"])})
    H = rr.history(c, cfg["league_id"])

    o_mb, o_imp, o_seat = bv.market_before, bv.importance, rr._seat

    def mb(rows, season, leg, pos, value, avg_left_now, neighbours=12):
        LAST["grid"] = market_grid(rows, season, leg, pos, value, avg_left_now, neighbours)
        return o_mb(rows, season, leg, pos, value, avg_left_now, neighbours)

    def imp_(*x, **k):
        LAST["imp"] = o_imp(*x, **k)
        return LAST["imp"]

    def seat(row, rid, bid, won, t, *x, **k):
        s = o_seat(row, rid, bid, won, t, *x, **k)
        imp = LAST["imp"]
        season, w, pid = s["season"], s["week"], s["pid"]
        lg = H[season]["league"]
        slots = LU.starting_slots(lg["roster_positions"])
        later = [y for y in imp["weeks"] if y["week"] > w]
        s.update({"value": imp["value_dollars"], "dpp": imp["dollars_per_point"], "need": imp["need"],
                  "gain_now": imp["pts_over_lineup_week"], "pts_over": imp["pts_over_lineup"],
                  "starts_now": bool(imp["start_weeks"] and imp["start_weeks"][0] == w),
                  "later": [[y["week"], y["p_start"], y["gain"], y["starts"]] for y in later],
                  "mk": dict(LAST["grid"]), "avg_left": row["avg_left"], "run": row["run"],
                  "sug_reason": imp["verdict"]})
        if won:
            mus = H[season]["matchups"]
            real = []
            for xw in range(w, 18):
                mx = next((y for y in mus.get(xw, []) if y["roster_id"] == rid), None)
                if not mx or pid not in (mx.get("players") or []):
                    break
                st = pid in (mx.get("starters") or [])
                par = 0.0
                if st:
                    i = mx["starters"].index(pid)
                    el = LU.eligible(slots[i] if i < len(slots) else "FLEX")
                    bench = [mx["players_points"].get(q, 0) for q in mx["players"]
                             if q not in mx["starters"] and rr.pos_of(q, sps) in el]
                    par = mx["players_points"].get(pid, 0) - (max(bench) if bench else 0)
                real.append([xw, st, round(par, 2)])
            s["real"] = real
        return s

    bv.market_before, bv.importance, rr._seat = mb, imp_, seat
    B = rr.build(H, c, sps, games, with_bids=True)

    # Go for it stand-in: the first week of a season Sleeper's projection ranks him a starter at his position
    first = {}
    for season in sorted(H):
        scoring = H[season]["league"]["scoring_settings"]
        for w in range(1, 18):
            pj = rr.week_points(c, "proj", season, w, scoring)
            by = defaultdict(list)
            for q, (v, _) in pj.items():
                p = rr.pos_of(q, sps)
                if p in STARTERS and v > 0:
                    by[p].append((v, q))
            for p, xs in by.items():
                xs.sort(reverse=True)
                for _, q in xs[:STARTERS[p]]:
                    first.setdefault((season, q), w)
    for r in B["claims"]:
        r["class_first"] = first.get((r["season"], r["pid"])) == r["week"] and r["pos"] in STARTERS

    # keepers: who was kept in which season's draft (the league's draft picks)
    kept = defaultdict(list)
    for f in sorted(cd.glob("sim_drafts_*.json")):
        x = json.loads(f.read_text())
        x = x.get("data", x) if isinstance(x, dict) else x
        for d in (x if isinstance(x, list) else [x]):
            pf = cd / f"sim_draft_picks_{d.get('draft_id')}.json"
            if not pf.exists():
                continue
            pk = json.loads(pf.read_text())
            pk = pk.get("data", pk) if isinstance(pk, dict) else pk
            for p in pk:
                if p.get("is_keeper"):
                    kept[str(d.get("season"))].append(str(p.get("player_id")))
    left = {}
    for season in sorted(H):
        lg = H[season]["league"]
        budget = float(lg["settings"].get("waiver_budget") or 250)
        spent = defaultdict(float)
        for w in range(1, 19):
            for t in H[season]["tx"].get(w) or []:
                rr._spend(t, spent)
        left[str(season)] = {"budget": budget, "teams": int(lg["settings"].get("num_teams") or 12),
                             "spent": {str(k): v for k, v in spent.items() if k is not None}}
    rook = {q: (sp.get("years_exp"), sp.get("metadata", {}) and (sp.get("metadata") or {}).get("rookie_year"))
            for q, sp in sps.items() if q in {s["pid"] for s in B["seats"]}}
    Path(a.out).write_text(json.dumps({"seats": B["seats"], "claims": B["claims"], "kept": kept, "left": left,
                                       "rook": rook}))
    print(len(B["seats"]), "seats", len(B["claims"]), "claim rows",
          sum(1 for r in B["claims"] if r.get("class_first") and r.get("winner") is not None), "class claims",
          {k: len(v) for k, v in kept.items()})


if __name__ == "__main__":
    main()
