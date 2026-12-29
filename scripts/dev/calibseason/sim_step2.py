"""Calib-season switch-on, step 2: sim.fit's season weights w = 0.9^b on, scored as registered
(reports/registry/calib_season_on_20261227.jsonl, idea sim_season_on, primary card_range_pinball_refit).

  python scripts/dev/calibseason/sim_step2.py derive --work W     spread per position from sim_tune players (W/tune_on, W/tune_off)
  python scripts/dev/calibseason/sim_step2.py rows   --work W     p10..p90 of round 1 Part B's rows for every arm
  python scripts/dev/calibseason/sim_step2.py league --work W     matchup and median-game odds, today's vs on (sim_tune.league)
  python scripts/dev/calibseason/sim_step2.py ranges --work W --own DIR   the card's range walk-forward on research_ranges' own rows
  python scripts/dev/calibseason/sim_step2.py score  --work W [--record]  tables, verdict, ship rule -> W/step2.json

The spread grid run is scripts/sim_tune.py players (--pair rows), once with the part off and once on (W/players_arm.py
is a three-line driver that sets derived_calib.ON before it). The derivation is sim_tune_analyse.plateau: the plateau
centre on 2021-25 for the file, on the seasons before each scored season for the nested arm (2021: today's spread,
nothing before it). The primary reads round 1 Part B's harness (side_fits.sim_rows / sim_scored): ON = the on table under
the nested spread, OFF = today's table under today's served spread (data/sim_params_tuned.json). Arms switch the part
by setting derived_calib.ON in this process; no served file is edited here. Not read by any build."""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (str(ROOT / "scripts"), str(HERE)):
    if p not in sys.path:
        sys.path.insert(0, p)

import derived_calib as DC  # noqa: E402
import protocol as P  # noqa: E402

REG = ROOT / "reports" / "registry" / "calib_season_on_20261227.jsonl"
IDEA, PRIMARY = "sim_season_on", "card_range_pinball_refit"
TAUS = (0.10, 0.25, 0.50, 0.75, 0.90)
SEASONS = tuple(range(2021, 2027))
POS = ("QB", "RB", "WR", "TE", "K", "DEF")
SOUND = ("season weights read from the range's own loss (round 1 Part B): flatter past seasons in sim.fit, "
         "with the spread re-derived on the new fit, nested walk-forward")
EDGE = (0.60, 1.40)


def arm(on: bool):
    DC.ON = {**DC.ON, "sim.RANGE_SEASON_SHARE": bool(on)}


def served_spread() -> dict:
    return dict(json.loads((ROOT / "data" / "sim_params_tuned.json").read_text())["spread"])


# ---------------------------------------------------------------------------
def derive(work: Path):
    import numpy as np
    import sim_tune as T
    import sim_tune_analyse as TA
    grid = T.SPREAD_GRID
    out = {"grid": grid, "served": served_spread()}
    for a in ("off", "on"):
        rows = json.loads((work / f"tune_{a}" / "tune_players.json").read_text())
        s = np.array([r["s"] for r in rows])
        pos = np.array([r["pos"] for r in rows])
        y = np.array([r["y"] for r in rows], float)[:, None]
        cl = np.unique(np.array([f"{r['s']}|{r['w']}|{r['team']}" for r in rows]), return_inverse=True)[1]
        p10 = np.array([r["p10"] for r in rows], float)
        p90 = np.array([r["p90"] for r in rows], float)
        L = (y - p10) * (0.1 - (y < p10)) + (y - p90) * (0.9 - (y < p90))
        res = {"n": len(rows), "file": {}, "nested": {}, "plateau": {}, "edge": []}
        for p in POS:
            m = pos == p
            tr = m & (s <= 2025)
            pl = TA.plateau(L[tr], cl[tr], grid)
            res["file"][p] = pl["pick"]
            res["plateau"][p] = {k: pl[k] for k in ("best", "plateau", "centre", "pick")}
            if pl["best"] in EDGE:
                res["edge"].append(p)
            for S in SEASONS[1:]:
                trs = m & (s < S)
                res["nested"].setdefault(str(S), {})[p] = TA.plateau(L[trs], cl[trs], grid)["pick"]
        out[a] = res
        print(a, "file", res["file"], "edge", res["edge"], flush=True)
        for S, d in res["nested"].items():
            print("   nested", S, d, flush=True)
    (work / "spread.json").write_text(json.dumps(out, indent=1))


def nested_spread(sp: dict, season: int) -> dict:
    return dict(sp["on"]["nested"].get(str(season)) or sp["served"])


# ---------------------------------------------------------------------------
def rows_cmd(work: Path):
    import sim
    import side_fits as SB
    sp = json.loads((work / "spread.json").read_text())
    served = sp["served"]
    rows = SB.sim_rows()
    idx, top = SB.sim_scored(rows)
    weeks = defaultdict(list)
    for i in idx:
        weeks[(rows[i]["season"], rows[i]["week"])].append(i)
    arms = {"off": (False, lambda s: served),                       # today's table, today's served spread
            "on": (True, lambda s: nested_spread(sp, s)),           # the primary: on table, nested spread
            "on_file": (True, lambda s: sp["on"]["file"]),          # diagnostic: the file's spread every season
            "on_served": (True, lambda s: served)}                  # diagnostic: the table alone
    out = {"meta": {"season": [rows[i]["season"] for i in idx], "pos": [rows[i]["pos"] for i in idx],
                    "y": [rows[i]["actual"] for i in idx], "pp": [rows[i]["p_play"] for i in idx],
                    "top": [int(i in top) for i in idx],
                    "cluster": [f"{rows[i]['season']}-{rows[i]['week']}-{rows[i]['team']}" for i in idx]},
           "q": {a: [] for a in arms}}
    pos_of = {i: k for k, i in enumerate(idx)}
    for a in arms:
        out["q"][a] = [None] * len(idx)
    orig = sim._marginal
    try:
        for (s, w), ix in sorted(weeks.items()):
            base = {}
            for on in (False, True):
                arm(on)
                base[on] = sim.fit(rows, s, w)
            for a, (on, spf) in arms.items():
                params = {**base[on], "spread": spf(s)}
                memo = {}
                sim._marginal = lambda pos, p, memo=memo: memo.setdefault(pos, orig(pos, p))
                for i in ix:
                    r = rows[i]
                    q = sim.player_quantiles(r["pos"], r["proj"], r["p_play"], params, TAUS)
                    out["q"][a][pos_of[i]] = [round(x, 4) for x in q["q"]]
                sim._marginal = orig
            print("rows", s, w, len(ix), flush=True)
    finally:
        sim._marginal = orig
        arm(False)
    (work / "rows_q.json").write_text(json.dumps(out))


# ---------------------------------------------------------------------------
def league_cmd(work: Path):
    import sim_tune as T
    sp = json.loads((work / "spread.json").read_text())
    tuned = json.loads((ROOT / "data" / "sim_params_tuned.json").read_text())
    T.WORK, T.PAIR = work / "tune_off", True
    T.patch()
    seasons = list(T.LEAGUE_SEASONS)
    res = {}
    for a in ("off", "on", "on_served"):                 # on_served: the table alone (diagnostic)
        arm(a != "off")
        rows = T.load()                                  # the pair rows (recalibrated chance), as the spread was tuned
        games = []
        for s in seasons:
            T.LEAGUE_SEASONS = [s]
            spread = nested_spread(sp, s) if a == "on" else sp["served"]
            cfg = {a: {"spread": spread, "corr": float(tuned["corr_scale"]), "dnp": float(tuned["lineup_dnp_factor"])}}
            T.league(rows, cfg, f"step2_{a}_{s}", procs=1)
            games += json.loads((T.WORK / f"tune_league_step2_{a}_{s}.json").read_text())["games"][a]
        res[a] = games
        T.LEAGUE_SEASONS = seasons
    arm(False)
    (work / "league.json").write_text(json.dumps(res))


# ---------------------------------------------------------------------------
def ranges_cmd(work: Path, own: Path):
    """The card's range walk-forward: sim.fit on research_ranges' own rows before each week (as data/range_params.json is
    built), the card's spread (data/range_spread.json, its switch on) applied; today's table against the on table."""
    import gzip
    import sim
    ownrows = json.loads(gzip.decompress((own / "ownrows.json.gz").read_bytes()))
    cand = json.loads(sim.RANGE_SPREAD_PATH.read_text())
    keep = [r for r in ownrows if r["season"] in SEASONS and r.get("proj") is not None and r["season"] >= 2022
            and r.get("p_play", 0) > 0 and not r.get("reserve") and r.get("actual") is not None and r["pos"] in POS]
    weeks = defaultdict(list)
    for k, r in enumerate(keep):
        weeks[(r["season"], r["week"])].append(k)
    q = {"off": [None] * len(keep), "on": [None] * len(keep)}
    try:
        for (s, w), ix in sorted(weeks.items()):
            for a in ("off", "on"):
                arm(a == "on")
                params = sim.apply_range_spread(sim.fit(ownrows, s, w), cand)
                for k in ix:
                    r = keep[k]
                    got = sim.player_quantiles(r["pos"], r["proj"], r["p_play"], params, TAUS)
                    q[a][k] = None if got is None else [round(x, 4) for x in got["q"]]
    finally:
        arm(False)
    ok = [k for k in range(len(keep)) if q["off"][k] and q["on"][k]]
    out = {"meta": {"season": [keep[k]["season"] for k in ok], "pos": [keep[k]["pos"] for k in ok],
                    "y": [keep[k]["actual"] for k in ok], "pp": [keep[k]["p_play"] for k in ok],
                    "cluster": [f"{keep[k]['season']}-{keep[k]['week']}-{keep[k].get('team')}" for k in ok]},
           "q": {a: [q[a][k] for k in ok] for a in q}}
    (work / "ranges_q.json").write_text(json.dumps(out))
    print("ranges rows", len(ok), flush=True)


# ---------------------------------------------------------------------------
def pin(y, x, t):
    return t * (y - x) if y >= x else (t - 1) * (y - x)


def loss_p1090(y, q):
    return (pin(y, q[0], 0.10) + pin(y, q[4], 0.90)) / 2


def loss_5(y, q):
    return sum(pin(y, x, t) for x, t in zip(q, TAUS)) / len(TAUS)


def desc(meta, qa, mask):
    """coverage, hit rates, pinball p10/p90 and over five quantiles (the CRPS proxy) on the rows in mask."""
    ix = [i for i, m in enumerate(mask) if m]
    if not ix:
        return {"n": 0}
    y = meta["y"]
    n = len(ix)
    return {"n": n,
            "cover": sum(qa[i][0] - 1e-9 <= y[i] <= qa[i][4] + 1e-9 for i in ix) / n,
            "below": sum(y[i] < qa[i][0] - 1e-9 for i in ix) / n,
            "above": sum(y[i] > qa[i][4] + 1e-9 for i in ix) / n,
            "pin1090": sum(loss_p1090(y[i], qa[i]) for i in ix) / n,
            "crps5": sum(loss_5(y[i], qa[i]) for i in ix) / n}


def compare(meta, qa, qb, fn, mask=None, seasons=SEASONS):
    import side_fits as SB
    la = [fn(y, q) for y, q in zip(meta["y"], qa)]
    lb = [fn(y, q) for y, q in zip(meta["y"], qb)]
    per = SB.per_season(la, lb, meta["season"], meta["cluster"], mask)
    per = {s: d for s, d in per.items() if s in seasons}
    return per, P.pooled(per)


def brier_tables(games_a, games_b):
    """Per league-week paired: matchup Brier, median-game Brier, both summed, and the matchup log loss; + = b better."""
    import side_fits as SB
    assert len(games_a) == len(games_b)
    out = {}
    for name in ("matchup", "median", "both", "logloss"):
        la, lb, ss, cl = [], [], [], []
        for ga, gb in zip(games_a, games_b):
            assert (ga["s"], ga["w"], ga["a"], ga["b"]) == (gb["s"], gb["w"], gb["a"], gb["b"])
            vals = []
            for g in (ga, gb):
                m = (g["p"] - g["y"]) ** 2
                md = sum((pm - ym) ** 2 for pm, ym in zip(g["pm"], g["ym"])) / 2
                pc = min(max(g["p"], 1e-6), 1 - 1e-6)
                ll = -(g["y"] * math.log(pc) + (1 - g["y"]) * math.log(1 - pc))
                vals.append({"matchup": m, "median": md, "both": m + md, "logloss": ll}[name])
            la.append(vals[0])
            lb.append(vals[1])
            ss.append(ga["s"])
            cl.append(f"{ga['s']}-{ga['w']}")
        per = SB.per_season(la, lb, ss, cl)
        out[name] = {"per": per, "pooled": P.pooled(per), "a": sum(la) / len(la), "b": sum(lb) / len(lb), "n": len(la)}
    return out


def score(work: Path, record: bool):
    sp = json.loads((work / "spread.json").read_text())
    R = json.loads((work / "rows_q.json").read_text())
    meta, Q = R["meta"], R["q"]
    n = len(meta["y"])
    res = {"spread": {"served": sp["served"], "file": sp["on"]["file"], "nested": sp["on"]["nested"],
                      "off_table_file": sp["off"]["file"], "plateau_on": sp["on"]["plateau"], "edge": sp["on"]["edge"]}}
    # the off arm against itself scores exactly 0
    zper, zpool = compare(meta, Q["off"], Q["off"], loss_p1090)
    assert zpool["gain"] == 0 and all(d["gain"] == 0 for d in zper.values()), zpool
    top = [bool(t) for t in meta["top"]]
    prim = {}
    for a in ("on", "on_file", "on_served"):
        per, pool = compare(meta, Q["off"], Q[a], loss_p1090)
        tper, tpool = compare(meta, Q["off"], Q[a], loss_p1090, top)
        bypos = {p: compare(meta, Q["off"], Q[a], loss_p1090, [x == p for x in meta["pos"]])[1] for p in POS}
        prim[a] = {"per": per, "pooled": pool, "targeted": tpool, "targeted_per": tper, "by_pos": bypos}
    res["primary"] = prim
    # coverage, hit rates, pinball and CRPS proxy, before and after, per position and season
    cov = {}
    for a in ("off", "on", "on_file", "on_served"):
        c = {"pooled": desc(meta, Q[a], [True] * n)}
        for p in POS:
            c[p] = desc(meta, Q[a], [x == p for x in meta["pos"]])
        for s in SEASONS:
            c[str(s)] = desc(meta, Q[a], [x == s for x in meta["season"]])
        cov[a] = c
    crps_per, crps_pool = compare(meta, Q["off"], Q["on"], loss_5)
    res["coverage_crps"] = {"desc": cov, "crps5_on_vs_off": {"per": crps_per, "pooled": crps_pool}}
    # win odds
    if (work / "league.json").exists():
        L = json.loads((work / "league.json").read_text())
        res["win_odds_brier"] = brier_tables(L["off"], L["on"])
        if "on_served" in L:      # diagnostic: the table alone under today's spread
            res["win_odds_brier"]["table_alone"] = {k: {"pooled": v["pooled"], "per": v["per"]}
                                                    for k, v in brier_tables(L["off"], L["on_served"]).items()}
    if (work / "ranges_q.json").exists():
        G = json.loads((work / "ranges_q.json").read_text())
        gm, gq = G["meta"], G["q"]
        pr = {}
        for label, f in (("all", lambda pp: True), ("expected_to_play", lambda pp: pp >= 0.9),
                         ("in_doubt", lambda pp: pp < 0.9)):
            mask = [f(pp) for pp in gm["pp"]]
            per, pool = compare(gm, gq["off"], gq["on"], loss_p1090, mask, seasons=tuple(range(2022, 2027)))
            pr[label] = {"per": per, "pooled": pool, "off": desc(gm, gq["off"], mask), "on": desc(gm, gq["on"], mask)}
        res["published_range_score"] = pr
    # verdict and the registered ship rule
    reg = P.Registry(REG)
    ent = reg.entry(IDEA, PRIMARY)
    per = {int(s): d for s, d in prim["on"]["per"].items()}
    v = P.verdict(per, subset=prim["on"]["targeted"], sound=SOUND, seasons=SEASONS, registry_entry=ent)
    blocks = P.season_check(per)
    wz = (res.get("win_odds_brier", {}).get("both", {}).get("pooled") or {}).get("z")
    ship = "on" if v["adopt"] and not blocks else "on with guard" if v["adopt"] and len(blocks) == 1 else "off"
    if wz is None or wz < -1:
        ship = "off"
    res["verdict"] = {"verdict": v["verdict"], "path": v["path"], "adopt": v["adopt"], "reasons": v.get("reasons"),
                      "two_se": v.get("two_se"), "small_win": v.get("small_win"), "season_block": blocks,
                      "guard": v.get("guard"), "wins_or_ties": v.get("wins_or_ties"),
                      "expected_realised": v.get("expected_realised"), "win_odds_z": wz, "ship": ship,
                      "no_mae_or_pick_right": "a range has no MAE and no pick-right: the median and every projection are untouched"}
    (work / "step2.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res["verdict"], default=str))
    print("primary pooled", prim["on"]["pooled"], "targeted", prim["on"]["targeted"])
    if record:
        assert ent and ent["primary"] and ent.get("result") is None, "primary already scored or not registered"
        reg.record(IDEA, PRIMARY, {"summary": res["verdict"], "spread": res["spread"], "primary": prim["on"],
                                   "diagnostic_arms": {a: prim[a] for a in ("on_file", "on_served")}})
        reg.record(IDEA, "coverage_crps", res["coverage_crps"])
        if "win_odds_brier" in res:
            reg.record(IDEA, "win_odds_brier", res["win_odds_brier"])
        if "published_range_score" in res:
            reg.record(IDEA, "published_range_score", res["published_range_score"])
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["derive", "rows", "league", "ranges", "score"])
    ap.add_argument("--work", required=True)
    ap.add_argument("--own", help="research_ranges prep/ownrows folder (ownrows.json.gz)")
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args()
    work = Path(a.work)
    {"derive": lambda: derive(work), "rows": lambda: rows_cmd(work), "league": lambda: league_cmd(work),
     "ranges": lambda: ranges_cmd(work, Path(a.own)), "score": lambda: score(work, a.record)}[a.cmd]()


if __name__ == "__main__":
    main()
