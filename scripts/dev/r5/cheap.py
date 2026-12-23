"""Redo R5, diagnostic `cheap`: the weight the board can already compute, against the exact one.

k = stakes.week_values on league_sim.simulate's own swing blocks (one simulation, views = every team: what a
build already runs), this week's slopes from the matchup card. Regular-season decision weeks only (6-14): in
playoff weeks the build reads bracket_odds, not replayed here. Scores k's pick on the replay's judges.

    python scripts/dev/r5/cheap.py <stage4 scratch> <out> [seasons...]     -> <out>/cheap.json
"""
from __future__ import annotations

import json
import math
import pickle
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import replay as R  # noqa: E402
from replay import LS, stakes  # noqa: E402

Z90 = stakes.Z90


def board_for(case, sim_out, t, g):
    d = case["week"]
    opp = next(b if a == t else a for a, b in case["remaining"][0]["pairs"] if t in (a, b))
    (ma, sa), (mb, sb) = case["dists"][d][t], case["dists"][d][opp]
    wp = 0.5 * (1 + math.erf((ma - mb) / math.sqrt(sa * sa + sb * sb) / math.sqrt(2)))
    v = sim_out["views"][t]
    return {"week": d, "goals": g,
            "matchup": {"win_prob": wp, "my_p10": ma - Z90 * sa, "my_p90": ma + Z90 * sa,
                        "their_p10": mb - Z90 * sb, "their_p90": mb + Z90 * sb},
            "league_odds": {"teams": [{"me": True, **sim_out["teams"][t]}], "swing": v["swing"],
                            "playoff_swing": v["playoff_swing"], "median_game": True, "playoff_week_start": 15}}


def one(args):
    import numpy as np
    case, sd, g, rows = args
    t0 = time.time()
    out = LS.simulate(case["teams"], case["remaining"], case["results"], case["dists"], case["settings"],
                      n=10000, seed=7, views=case["teams"])
    t_sim = time.time() - t0
    po_actual = {w: {t: m["points"] for t, m in sd["mw"][w].items()} for w in R.PO if w in sd["mw"]}
    st = sc_ = rs = None
    res = []
    for t in case["teams"]:
        row = rows[t]
        t1 = time.time()
        wv = stakes.week_values(board_for(case, out, t, g))
        t_wv = time.time() - t1
        weeks = row["weeks"]
        Wk = [max(0.0, (wv.get(w) or {}).get("utility", 0.0)) for w in weeks]
        roster, _, pairs, gains = R.moves(sd, case["week"], t)
        G = np.array(gains) if gains else np.zeros((0, len(weeks)))
        j = R.best(np, G, Wk)
        pick = list(pairs[j]) if j >= 0 else None
        ev = next((row["ev"][k] for k in "acnbf" if row["pick"][k] == pick), None)
        if ev is None:
            if st is None:
                st, sc_ = R.State(np, case, po_actual), R.State(np, case, po_actual, card=True)
                base, cbase = st.run()[0], sc_.run()[0]
                full = R._full(sd)
                rs = R.State(np, {**case, "results": [x for x in full if x["week"] < case["week"]],
                                  "remaining": [{"week": w, "pairs": next(x["pairs"] for x in full if x["week"] == w)}
                                                for w in range(case["week"], 15)]}, po_actual,
                             real={w: {tt: m["points"] for tt, m in ms.items()} for w, ms in sd["mw"].items()})
                rbase = rs.run()[0]
            i = st.ix[t]
            a, b = pairs[j]
            new = [p for p in roster if p != b] + [a]
            rd = {w: R.realised(sd, new, w) - R.realised(sd, roster, w) for w in weeks if w in sd["actual"]}
            pj = dict(zip(weeks, gains[j]))
            gl = lambda s_, dl, b_: R.goal(g, s_.run(i, dl)[0], i) - R.goal(g, b_, i)   # noqa: E731
            ev = {"J1": gl(rs, rd, rbase), "J2": gl(st, rd, base), "J3": gl(st, pj, base),
                  "J2n": gl(sc_, rd, cbase), "J3n": gl(sc_, pj, cbase)}
        res.append({"season": case["season"], "week": case["week"], "team": t, "Wk": Wk, "pick": pick,
                    "ev": {x: ev[x] for x in ("J1", "J2", "J3", "J2n", "J3n")}, "t_sim": t_sim, "t_wv": t_wv})
    print(case["season"], case["week"], f"sim {t_sim:.1f}s total {time.time() - t0:.1f}s", flush=True)
    return res


def main(s4: Path, out: Path, seasons):
    import multiprocessing as mp
    cases = [c for c in pickle.load((s4 / "cases.pkl").open("rb")) if c["week"] in range(6, 15)
             and c["season"] in seasons]
    data = pickle.load((out / "data.pkl").open("rb"))
    blob = json.loads((out / "rows.json").read_text())
    by = {}
    for r in blob["rows"]:
        by.setdefault((r["season"], r["week"]), {})[r["team"]] = r
    with mp.Pool(4) as pool:
        res = pool.map(one, [(c, data[c["season"]], blob["goals"], by[(c["season"], c["week"])]) for c in cases],
                       chunksize=1)
    (out / "cheap.json").write_text(json.dumps([r for rs in res for r in rs]))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), [int(x) for x in sys.argv[3:]] or R.SEASONS)
