"""Key role, group A: returns.LEAD, returns.INFLATED, returns.WINDOW (the fill-in's later-weeks share factor).

    python3 scripts/dev/keyrole/a_returns.py rows     # the universe of (return event, teammate) rows; counts only
    python3 scripts/dev/keyrole/a_returns.py score [--record]

Rows come from returns_fit.season_rows itself, run with the two gates open and its helpers wrapped to keep the raw
game lists (nothing in returns.py or returns_fit.py is edited): one row per absent player's first game back x
same-position teammate who played during the absence and after the return. The gates and the window are then applied
here at each grid value with returns.py's own rules (is_first_choice, is_inflated, post_share) and lam is refitted by
returns_fit.fit_lam on the gated events of earlier seasons only.
Number: the fill-in's league points per game over the 4 team games after the return (the absent player's first 4
games back) = his points per game in his last 4 games during the absence, x min(1, share after / share during) when
gated (the card's share factor on the opportunity share: carries for RB, targets for WR/TE), unchanged when not.
"""
from __future__ import annotations

import gzip
import json
import os
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import a_common as A  # noqa: E402

os.environ.setdefault("RET_CACHE", str(A.OUT))
import numpy as np  # noqa: E402
import pairwise  # noqa: E402
import returns as R  # noqa: E402
import returns_fit as RF  # noqa: E402

PACK = A.OUT / "a_return_rows.json.gz"
POS3 = ("RB", "WR", "TE")
KEEP, OUTCOME = 8, 4
G = A.GRID


def rows():
    sc = RF.league()["scoring_settings"]
    pg0, pre0, split0 = RF.player_games, R.pre_role, R.split_shares
    FULL = {}

    def pg(d, gsis, name, team, before):
        out = pg0(d, gsis, name, team, before)
        for g in out:
            g["_g"] = gsis
        if before == 99:
            FULL[(d.season, gsis, team)] = out
        return out

    def pre(games_a, state):
        o = pre0(games_a, state)
        team = state["team"]
        bf = [g for g in games_a if g["week"] < state["spell_start"] and g["healthy"] and g["team"] == team][:KEEP]
        o["_before"] = [[g["share"], g["carry_share"]] for g in bf]
        o["_a"] = games_a[0]["_g"] if games_a else None
        return o

    def pts(g, pos):
        return RF.total_points(g["row"], sc, pos) if g.get("row") else 0.0

    def split(games_x, a_played, spell, spell_start, team=None):
        o = split0(games_x, a_played, spell, spell_start, team)
        gx = [g for g in games_x if team is None or g["team"] == team]
        pos = next((g["row"]["position"] for g in gx if g.get("row")), None)
        w = [g for g in gx if g["week"] < spell_start and g["week"] in a_played and g["played"]][:KEEP]
        du = [g for g in gx if g["week"] in spell and g["played"]][:KEEP]
        o["_with"] = [[g["share"], g["carry_share"]] for g in w]
        o["_during"] = [[g["share"], g["carry_share"], pts(g, pos)] for g in du]
        o["_x"] = games_x[0]["_g"] if games_x else None
        o["_a_played"] = sorted(a_played)
        return o

    RF.player_games, R.pre_role, R.split_shares = pg, pre, split
    fc0, inf0 = R.is_first_choice, R.is_inflated
    R.is_first_choice = lambda pos, pre, split: True
    R.is_inflated = lambda pos, split: True
    out = []
    try:
        L = RF.Loader()
        for s in range(RF.FIRST_SEASON, RF.CURRENT + 1):
            _, ev = RF.season_rows(L, s)
            for e in ev:
                sp, pr = e["split"], e["pre"]
                if e["pos"] not in POS3 or len(pr["_before"]) < 2 or not sp["_during"] or not sp["_x"]:
                    continue
                aw = [w for w in sp["_a_played"] if w >= e["week"]][:OUTCOME]
                full = {g["week"]: g for g in FULL.get((s, sp["_x"], e["team"]), [])}
                after = [full[w] for w in aw if w in full and R._on_team(full[w])]
                if not after:
                    continue
                out.append({"s": s, "w": e["week"], "team": e["team"], "pos": e["pos"], "first": e["first"], "fill": e["fill"],
                            "before": pr["_before"], "with": sp["_with"], "during": sp["_during"],
                            "after_share": e["after_share"], "after_carry_share": e["after_carry_share"],
                            "last_after_week": e["last_after_week"],
                            "after_pts": sum(pts(g, e["pos"]) for g in after) / len(after), "after_n": len(after)})
            print(s, len(out), flush=True)
    finally:
        RF.player_games, R.pre_role, R.split_shares, R.is_first_choice, R.is_inflated = pg0, pre0, split0, fc0, inf0
    PACK.write_bytes(gzip.compress(json.dumps(out).encode(), 6))
    counts()


def view(r, W):
    """pre and split as returns.py builds them at window W, from the kept game lists."""
    k = 1 if r["pos"] == "RB" else 0
    m = lambda xs, j: (sum(x[j] for x in xs) / len(xs)) if xs else None  # noqa: E731
    b, w, d = r["before"][:W], r["with"][:W], r["during"][:W]
    pre = {"share": m(b, 0) or 0.0, "carry_share": m(b, 1) or 0.0, "games": len(b)}
    split = {"with_games": len(w), "during_games": len(d), "with_share": m(w, 0), "with_carry_share": m(w, 1),
             "during_share": m(d, 0), "during_carry_share": m(d, 1)}
    return pre, split, k


def gated(r, lead, infl, W):
    pre, split, _ = view(r, W)
    saved = R.LEAD, R.INFLATED
    R.LEAD, R.INFLATED = {r["pos"]: lead}, {r["pos"]: infl}
    try:
        return bool(R.is_first_choice(r["pos"], pre, split) and R.is_inflated(r["pos"], split)), pre, split
    finally:
        R.LEAD, R.INFLATED = saved


def numbers(rs, lead, infl, W):
    """Per row: (number, gated) at these settings. lead / infl: {pos: value}. lam from earlier seasons' gated events."""
    gt = [gated(r, lead[r["pos"]], infl[r["pos"]], W) for r in rs]
    ev = [{"season": r["s"], "pos": r["pos"], "split": g[2], "after_share": r["after_share"],
           "after_carry_share": r["after_carry_share"], "last_after_week": r["last_after_week"]}
          for r, g in zip(rs, gt) if g[0]]
    lam = {Y: RF.fit_lam(ev, Y, None) for Y in sorted({r["s"] for r in rs})}
    num, flag = [], []
    for r, (ok, pre, split) in zip(rs, gt):
        d4 = r["during"][:OUTCOME]
        base = sum(x[2] for x in d4) / len(d4)
        f = 1.0
        if ok:
            dim = R.opp(r["pos"])
            post, dur = R.post_share({"lam": lam[r["s"]]}, r["pos"], dim, split), split[f"during_{dim}"]
            if post is not None and dur:
                f = min(1.0, post / dur)
        num.append(base * f)
        flag.append(ok)
    return np.array(num), np.array(flag)


def counts():
    rs = json.loads(gzip.decompress(PACK.read_bytes()))
    T = {p: (G["returns.LEAD"]["today"][p], G["returns.INFLATED"]["today"][p]) for p in POS3}
    c = defaultdict(lambda: defaultdict(int))
    for r in rs:
        c[f"{r['pos']} universe rows"][r["s"]] += 1
        c[f"{r['pos']} gated today"][r["s"]] += gated(r, T[r["pos"]][0], T[r["pos"]][1], 4)[0]
    (HERE.parent / "counts_A_returns.json").write_text(json.dumps(A.clean(c), indent=1, sort_keys=True))
    for k in sorted(c):
        print(k, dict(sorted(c[k].items())), "2021-26:", sum(v for s, v in c[k].items() if s >= 2021))


def pick_right(rs_idx, season, pos, ctl, path, act):
    d, cl, hc, hv = [], [], 0.0, 0.0
    per = {}
    for Y in sorted(set(season.tolist())):
        a = b = n = 0
        for p in set(pos.tolist()):
            idx = np.where((season == Y) & (pos == p))[0]
            for i in range(len(idx)):
                for j in range(i + 1, len(idx)):
                    x, y = idx[i], idx[j]
                    if abs(ctl[x] - ctl[y]) > pairwise.CLOSE or ctl[x] == ctl[y]:
                        continue
                    h0 = pairwise.hit(ctl[x], ctl[y], act[x], act[y])
                    h1 = pairwise.hit(path[x], path[y], act[x], act[y])
                    h1 = 0.5 if h1 is None else h1
                    d.append(h1 - h0)
                    cl.append(Y)
                    a, b, n = a + h0, b + h1, n + 1
        per[Y] = {"pairs": n, "control": round(a / n, 4) if n else None, "path": round(b / n, 4) if n else None,
                  "change": round((b - a) / n, 5) if n else None}
        hc, hv = hc + a, hv + b
    n = len(d)
    d = np.array(d)
    # pairs share rows, so the SE is taken across seasons (6 clusters): coarse, and said so in the report
    p = A.paired(np.zeros(n), -d, np.array(cl)) if n else {"n": 0}
    return {"pairs": n, "control": round(hc / n, 4) if n else None, "path": round(hv / n, 4) if n else None,
            "change": p.get("gain"), "se": p.get("se"), "z": p.get("z"), "seasons": per, "se_clusters": "season"}


def run_cell(rs, name, today, grid, make):
    """make(v) -> (lead, infl, W) settings at grid value v."""
    season = np.array([r["s"] for r in rs])
    pos = np.array([r["pos"] for r in rs])
    act = np.array([r["after_pts"] for r in rs])
    cl = np.array([f"{r['s']}{r['team']}{r['w']}" for r in rs])
    N = {v: numbers(rs, *make(v)) for v in grid}
    loss = {v: np.abs(N[v][0] - act) for v in grid}
    mv = {v: np.abs(N[v][0] - N[today][0]) >= 0.05 for v in grid}
    sc = season >= 2021

    def extra(picks, path):
        pr = N[today][0].copy()
        for Y, v in picks.items():
            pr[season == Y] = N[v][0][season == Y]
        return {"pick_right": pick_right(None, season[sc], pos[sc], N[today][0][sc], pr[sc], act[sc])}
    r = A.nested(loss, season, cl, today, grid=grid, moved=mv, extra=extra,
                 sound="the measured gate of a share change the card already prices")
    r["rows_2021_26"] = int(sc.sum())
    r["gated_by_value"] = {str(v): int(N[v][1][sc].sum()) for v in grid}
    r["moved_rows_by_value"] = {str(v): int(mv[v][sc].sum()) for v in grid}
    r["thin"] = r["rows_2021_26"] < 300 or r["gated_by_value"][str(today)] < 30
    r["pick_right_ok"] = r["pick_right"].get("z") is None or r["pick_right"]["z"] >= -1.0
    r["passes"] = bool(r["adopt"] and r["pick_right_ok"] and not r["thin"] and r["value_2027"] != today)
    return r


def score(record=False):
    rs = json.loads(gzip.decompress(PACK.read_bytes()))
    LT, IT = G["returns.LEAD"]["today"], G["returns.INFLATED"]["today"]
    res = {"LEAD": {}, "INFLATED": {}, "WINDOW": {}}
    for p in POS3:
        rp = [r for r in rs if r["pos"] == p]
        res["LEAD"][p] = run_cell(rp, "LEAD", LT[p], G["returns.LEAD"]["grid"][p], lambda v, p=p: ({p: v}, IT, 4))
        res["INFLATED"][p] = run_cell(rp, "INFLATED", IT[p], G["returns.INFLATED"]["grid"][p], lambda v, p=p: (LT, {p: v}, 4))
    res["WINDOW"]["ALL"] = run_cell(rs, "WINDOW", 4, G["returns.WINDOW"]["grid"], lambda v: (LT, IT, v))
    A.save("a_returns_result.json", res)
    slim = lambda d: {c: {k: v for k, v in x.items() if k != "curve_seasons"} for c, x in d.items()}  # noqa: E731
    if record:
        for k in res:
            A.record(f"key_role.returns.{k}", "nested_pick", slim(res[k]))
    for k, d in res.items():
        for c, x in d.items():
            pr = x["pick_right"]
            print(f"{k} {c}: rows {x['rows_2021_26']} today {x['today']} picks {x['picks']} 2027 {x['value_2027']} | MAE pooled pct {x['pooled'].get('pct')} z {x['pooled'].get('z')} "
                  f"| targeted n {x['targeted'].get('n')} z {x['targeted'].get('z')} | pick-right {pr.get('control')}->{pr.get('path')} z {pr.get('z')} pairs {pr.get('pairs')} "
                  f"| {x['verdict']} ({x['path']}) thin {x['thin']} | opt {x['pooled_optimum']} {x['optimum_interval_90']} plateau {x['plateau_centre']}")
            print("   gated:", x["gated_by_value"], "curve pct:", {v: cc["pct"] for v, cc in x["curve"].items()})
            print("   seasons:", {Y: (d2.get("n"), d2.get("pct"), d2.get("z")) for Y, d2 in x["per_season"].items()})


def joint(record=False):
    """key_role.joint_A, the returns block: LEAD and INFLATED (every position passed) at each season's own nested
    picks together, WINDOW at today's 4 (it did not pass); same rows, number and rule as the per-constant score."""
    rs = json.loads(gzip.decompress(PACK.read_bytes()))
    res = json.loads((A.OUT / "a_returns_result.json").read_text())
    LT, IT = G["returns.LEAD"]["today"], G["returns.INFLATED"]["today"]
    season = np.array([r["s"] for r in rs])
    pos = np.array([r["pos"] for r in rs])
    act = np.array([r["after_pts"] for r in rs])
    cl = np.array([f"{r['s']}{r['team']}{r['w']}" for r in rs])
    ctl = numbers(rs, LT, IT, 4)[0]
    path = ctl.copy()
    picks = {}
    for Y in A.SEASONS:
        lead = {p: res["LEAD"][p]["picks"][str(Y)] for p in POS3}
        infl = {p: res["INFLATED"][p]["picks"][str(Y)] for p in POS3}
        picks[Y] = {"LEAD": lead, "INFLATED": infl}
        path[season == Y] = numbers(rs, lead, infl, 4)[0][season == Y]
    out = {"block": "returns (later-weeks share factor)", "picks": picks, "cells": {}}
    for c in POS3 + ("ALL",):
        m = (season >= 2021) & ((pos == c) if c != "ALL" else True)
        la, lb = np.abs(ctl - act), np.abs(path - act)
        per = {Y: A.paired(la[m & (season == Y)], lb[m & (season == Y)], cl[m & (season == Y)]) for Y in A.SEASONS}
        t = m & (np.abs(path - ctl) >= 0.05)
        sub = A.paired(la[t], lb[t], cl[t])
        v = A.P.verdict(per, subset=sub, sound="measured gates of a share change the card already prices")
        pr = pick_right(None, season[m], pos[m], ctl[m], path[m], act[m])
        ok = bool(v["adopt"] and (pr.get("z") is None or pr["z"] >= -1.0))
        out["cells"][c] = {"per_season": per, "pooled": v.get("pooled"), "targeted": sub, "verdict": v.get("verdict"),
                           "path": v.get("path"), "guard": v.get("guard"), "pick_right": pr, "passes": ok}
        print(f"joint returns {c}: pooled pct {v['pooled'].get('pct')} z {v['pooled'].get('z')} | targeted n {sub.get('n')} z {sub.get('z')} "
              f"| pick-right {pr['control']}->{pr['path']} z {pr['z']} | {v['verdict']} ({v['path']}) passes {ok}")
        print("   seasons:", {Y: (d.get("pct"), d.get("z")) for Y, d in per.items()}, "pick-right seasons:", {Y: d["change"] for Y, d in pr["seasons"].items()})
    A.save("a_joint_returns.json", out)
    return out


if __name__ == "__main__":
    {"rows": rows, "counts": counts, "joint": joint}.get(sys.argv[1], lambda: score("--record" in sys.argv))()
