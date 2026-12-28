"""Task 2 of the K/DEF priors job, the served DEF number: own_model.NQ_VET_STARTS (career starts of a veteran;
it decides def_nq_late, a served DEF input), derived by a nested walk on the served DEF number.

    python scripts/dev/kdefpriors/def_priors.py register     # idea + round-1 grid, before any score
    python scripts/dev/kdefpriors/def_priors.py refine       # round 2: the half steps round the round-1 optimum
    python scripts/dev/kdefpriors/def_priors.py score        # readings, cells, diagnostics, verdict; Registry.record

Research only (numpy; kd_walk.py's walk and scorer). Writes .cache/kdefpriors/, reports/registry/ and
reports/research_kdef_priors.json (key "def" > "served"). No build loads this.

HOW THE FIELD IS RE-MADE. def_nq_late = 1 when the opponent's expected starter is new (def_nq = 1) and his tier is
"late": under NQ_VET_STARTS career starts and picked 101+ or undrafted (own_model.qb_tier, def_fields). The rows
keep def_nq, def_nq_r1 and def_opp_starts = log1p(career starts), so only the pick is missing: it is read from the
same draft table (own_model.load_draft) for the opponent's expected starter (the QB row with qb_start = 1 on the
opponent's team that week, the best chance of playing first, as own_model.add_fields picks him; the opponent from
games.csv). Checked at today's 16: the re-made column equals the stored one on every DEF row (asserted). A new
starter whose pick cannot be found keeps today's reading below 16 starts and is "late" (undrafted, as def_fields
reads a missing pick) from 16 up; they are counted.
"""
from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import kd_walk as KD  # noqa: E402

P, OM, E = KD.P, KD.OM, KD.E
REG = KD.ROOT / "reports" / "registry" / "kdef_priors_20261228.jsonl"
REFINE = HERE.parent / "def_refine.json"
RES = KD.ROOT / "reports" / "research_kdef_priors.json"
IDEA = "kdef_priors.own_model.NQ_VET_STARTS"
TODAY = 16
BIG = 1000000          # nobody is a veteran: every new starter picked 101+ or undrafted is "late" (the bound)
GRID1 = [0, 1, 2, 4, 8, 12, 16, 20, 24, 32, 48, BIG]
FIELD = "def_nq_late"
RIDGE100 = {**OM.RIDGE, "DEF": 100.0}
DIAG = ("cells", "six_season_only", "pick_right_close1", "predict_only", "def_ridge_100", "field_flips")
CELLS = ("weeks 1-6", "weeks 7-12", "weeks 13+", "facing a new late starter", "the rest")


def grid() -> list:
    extra = json.loads(REFINE.read_text()) if REFINE.exists() else []
    return sorted(set(GRID1) | set(extra))


def lab_of(v) -> str:
    return "none-vet" if v == BIG else str(v)


SPEC = (f"own_model.NQ_VET_STARTS (career starts, any team, from which an opposing new starter is a veteran and so "
        f"never 'late'), today {TODAY}. Grid round 1: {GRID1} (0 = everyone is a veteran, so def_nq_late is 0 on "
        "every row: the input off, the lower bound; 1000000 = nobody is, the upper bound); round 2 (registered when "
        "added): the half steps either side of the round-1 optimum (integers). Only the starts cut is in scope: the "
        "pick 101+ part of 'late' and the 'first start in the opponent's last 6 games' part are not gridded here. "
        "PRIMARY nested_wf, scored exactly as the job's primary on DEF rows: served DEF number = own_model Base "
        "(OM.FEATURES['DEF'] = model, opp_implied, wind, def_nq_late; mean + shift; RIDGE 1 as on this branch), "
        "own_model_eval.walk_window on the wide window (kd_walk.py), fitted AND predicted with def_nq_late re-made "
        "under the value (def_priors.py; at 16 the re-made column equals the stored one on every DEF row). Season Y "
        "reads the grid value with the lowest DEF MAE, seasons at equal weight, over all scored seasons before Y; "
        "2013 reads today's; ties nearest today's, then the lower. Today's value is the control and scores exactly "
        "0. Measures, both led with: paired MAE against points scored, SE clustered by team-game, per season and "
        "pooled at equal season weight; close-pair pick-right (pairwise.hit_rate, group (season, week, DEF), close "
        "3.0), bootstrap SE over season-weeks (1,000, seed 20261228). Verdict: protocol.verdict, sound path with "
        "protocol.season_check, 2021-26 in the check, 2013-2020 pooled only; pooled z >= -1, targeted z >= -1 "
        "(rows whose served number moves 0.05+), pick-right z >= -1. A ridge refit has no seed (one run, not three). "
        "Three readings: the nested pick for 2027, the pooled optimum with a team-game bootstrap 95% interval, the "
        "plateau centre. DERIVED-OFF only if the primary passes and the 2027 pick is not today's; else "
        "MEASURED-STANDS. Diagnostics under this idea (never adoptable): every grid value held for all seasons; "
        "cells (week bands 1-6, 7-12, 13+; DEF rows facing a new late starter, def_nq_late = 1 today, against the "
        "rest; own value only with 300+ rows and an optimum more than 2 SE of the difference from the pooled one); "
        "six_season_only; pick_right_close1; predict_only; def_ridge_100 (the same nested walk with own_model.RIDGE "
        "DEF = 100 in both arms); field_flips (rows whose def_nq_late differs from today's under each value, and "
        "the paired MAE on just those rows). DISCLOSED: before this registration one harness timing probe walked "
        "the field zeroed (the grid's 0) and printed its pooled score (+0.04%, z +1.0); the grid, with 0 as its "
        "lower bound, and the rule above were fixed without reading any other value.")


def register():
    reg = P.Registry(REG)
    if reg.primary(IDEA) is None:
        reg.register(IDEA, "nested_wf", SPEC, primary=True)
        for d in DIAG:
            reg.register(IDEA, d, f"Diagnostic of {IDEA}: {d} (as the primary's spec defines it).", primary=False)
    for v in grid():
        n = f"fixed {lab_of(v)}"
        if reg.entry(IDEA, n) is None:
            reg.register(IDEA, n, f"Diagnostic (fixed_grid): NQ_VET_STARTS = {v} held for every season."
                         + (" Today's value: the control." if v == TODAY else ""), primary=False)
    return reg


# ---------------------------------------------------------------------- the re-made field
def _facts(lab):
    """Per DEF row with a new starter: (row index, career starts, pick or None, pick found?)."""
    if hasattr(lab, "_nq"):
        return lab._nq
    opp = {}
    with (E.CACHE / "games.csv").open(newline="") as fh:
        for g in csv.DictReader(fh):
            if g["game_type"] == "REG":
                s, w = int(g["season"]), int(g["week"])
                opp[(g["home_team"], s, w)], opp[(g["away_team"], s, w)] = g["away_team"], g["home_team"]
    ids, draft = E.sleeper_to_gsis(), OM.load_draft(E.CACHE / "db_playerids.csv")
    starter = {}
    for r in lab.rows:
        if r.get("pos") == "QB" and r.get("qb_start") == 1.0:
            g = r.get("gsis") or ids.get(r.get("sleeper_id") or "")
            k = (r.get("team"), r["season"], r["week"])
            if g and (k not in starter or OM._p_roles(r) > starter[k][1]):
                starter[k] = (g, OM._p_roles(r))
    out = []
    for i, r in enumerate(lab.rows):
        if r.get("pos") == "DEF" and OM._num(r.get("def_nq")) == 1.0:
            o = opp.get((r.get("team"), r["season"], r["week"]))
            st = starter.get((o, r["season"], r["week"]))
            d = draft.get(st[0]) if st else None
            out.append((i, int(round(math.expm1(OM._num(r.get("def_opp_starts"))))), d[1] if d and d[1] else None,
                        st is not None, OM._num(r.get("def_nq_r1")) == 1.0, OM._num(r.get(FIELD)) == 1.0))
    lab._nq = out
    return out


def nq_col(lab, v) -> np.ndarray:
    """def_nq_late for every row under NQ_VET_STARTS = v (non-DEF rows and rows with no new starter unchanged)."""
    col = lab.cols.col(FIELD).copy()
    saved = OM.NQ_VET_STARTS
    try:
        OM.NQ_VET_STARTS = v
        for i, starts, pick, found, r1, late in _facts(lab):
            if not found and starts < TODAY:          # the stored tiers say all there is to know below 16
                col[i] = 1.0 if late and starts < v else 0.0
            else:
                col[i] = 1.0 if OM.qb_tier(pick, starts) == "late" else 0.0
    finally:
        OM.NQ_VET_STARTS = saved
    return col


def check(lab) -> dict:
    f, col, st = _facts(lab), nq_col(lab, TODAY), lab.cols.col(FIELD)
    d = np.array([r.get("pos") == "DEF" for r in lab.rows])
    bad = int((np.nan_to_num(col[d]) != np.nan_to_num(st[d])).sum())
    if bad:
        raise AssertionError(f"def_nq_late re-made at {TODAY} differs from the stored field on {bad} DEF rows")
    return {"def_rows": int(d.sum()), "new_starter_rows": len(f), "starter_not_found": sum(not x[3] for x in f),
            "not_found_with_16_plus_starts": sum((not x[3]) and x[1] >= TODAY for x in f),
            "remade_equals_stored_at_16": True}


def predict(lab, v, predict_only=False, ridge=None):
    if v == TODAY and not predict_only and ridge is None:
        return lab.control("DEF")
    return lab.predict("DEF", patch=lambda l: {FIELD: nq_col(l, v)}, tag=f"nq{v}", predict_only=predict_only, ridge=ridge)


def preds(lab, **k) -> dict:
    return {v: predict(lab, v, **k) for v in grid()}


def brief(s):
    sys.path.insert(0, str(HERE.parent))
    import k_priors
    return k_priors.brief(s)


def refine(lab):
    check(lab)
    g = grid()
    best = KD.nested(lab, "DEF", {v: predict(lab, v) for v in g}, TODAY)["next"]
    i = g.index(best)
    new = set()
    for j in (i - 1, i + 1):
        if 0 <= j < len(g) and g[j] != BIG and best != BIG:
            new.add(int(round((best + g[j]) / 2)))
    if best == BIG or (i + 1 < len(g) and g[i + 1] == BIG):
        new |= {64, 96, 128}
    add = sorted((set(json.loads(REFINE.read_text())) if REFINE.exists() else set()) | {v for v in new if v not in g})
    REFINE.write_text(json.dumps(add) + "\n")
    KD.log("round-1 optimum", best, "adds", add)
    register()


def flips(lab, base, v) -> dict:
    D = lab.D
    m = lab.mask("DEF") & (np.nan_to_num(nq_col(lab, v)) != np.nan_to_num(lab.cols.col(FIELD)))
    return {"rows": int(m.sum()), **{k: x for k, x in KD.compare(D, base, predict(lab, v), m).items() if k != "n"}} \
        if m.any() else {"rows": 0}


def score(lab, record=True):
    reg = register()
    chk = check(lab)
    base, g = lab.control("DEF"), grid()
    acc = KD.acceptance(lab, "DEF")
    D, late = lab.D, np.nan_to_num(lab.cols.col(FIELD)) == 1.0
    cells = {"weeks 1-6": D.week <= 6, "weeks 7-12": (D.week >= 7) & (D.week <= 12), "weeks 13+": D.week >= 13,
             "facing a new late starter": late, "the rest": ~late}
    pr = preds(lab)
    nest = KD.nested(lab, "DEF", pr, TODAY)
    prim = KD.score(lab, "DEF", base, nest["pred"])
    rd = KD.readings(lab, "DEF", pr, TODAY)
    fixed = {lab_of(v): brief(KD.score(lab, "DEF", base, pr[v])) for v in g}
    fl = {lab_of(v): KD.clean(flips(lab, base, v)) for v in g if v != TODAY}
    cl = {}
    for n, m in cells.items():
        t = KD.cell_test(rd, KD.readings(lab, "DEF", pr, TODAY, mask=m))
        t["nested_in_cell"] = brief(KD.score(lab, "DEF", base, nest["pred"], mask=m, boot=0))["pooled"]
        cl[n] = KD.clean(t)
    n6 = KD.nested(lab, "DEF", pr, TODAY, seasons=KD.SIX)
    six = KD.score(lab, "DEF", base, n6["pred"], seasons=KD.SIX)
    c1 = KD.pick_right(D, base, nest["pred"], lab.mask("DEF"), close=1.0)
    npo = KD.nested(lab, "DEF", preds(lab, predict_only=True), TODAY)
    spo = KD.score(lab, "DEF", base, npo["pred"])
    b100 = lab.walk("DEF", {}, ridge=RIDGE100)
    p100 = {v: (b100 if v == TODAY else predict(lab, v, ridge=RIDGE100)) for v in g}
    n100 = KD.nested(lab, "DEF", p100, TODAY)
    s100 = KD.score(lab, "DEF", b100, n100["pred"])
    r100 = KD.readings(lab, "DEF", p100, TODAY)
    nxt = nest["next"]
    passes = bool(prim["passes"])
    outcome = "DERIVED-OFF" if passes and nxt != TODAY else "MEASURED-STANDS"
    why = ("the nested walk passes and picks a value other than today's" if outcome == "DERIVED-OFF" else
           "the nested pick for 2027 is today's value" if nxt == TODAY else "the primary fails: "
           + "; ".join((prim["verdict"].get("reasons") or []) + ([] if prim["pick_ok"] else ["close-pair pick-right clearly worse"])))
    keep = ("optimum", "interval95", "plateau", "plateau_centre", "share_at_today", "pooled_mae")
    res = {"today": TODAY, "grid": [lab_of(v) for v in g], "check": chk, "acceptance": KD.clean(acc),
           "window": {"seasons": list(P.seasons_for("DEF", wide=True)), "rows": int(lab.mask("DEF").sum()),
                      "pooled_only": list(P.pooled_only_seasons(P.seasons_for("DEF", wide=True))),
                      "cells": {n: int((lab.mask("DEF") & m).sum()) for n, m in cells.items()}},
           "nested_pick_2027": lab_of(nxt), "picks_by_season": {y: lab_of(v) for y, v in nest["picks"].items()},
           "primary": brief(prim), "readings": KD.clean({x: rd[x] for x in keep}), "fixed_grid": fixed,
           "field_flips": fl, "cells": cl,
           "six_season_only": {"pick_2027": lab_of(n6["next"]), "picks": {y: lab_of(v) for y, v in n6["picks"].items()},
                               **brief(six)},
           "pick_right_close1": KD.clean(c1), "predict_only": {"pick_2027": lab_of(npo["next"]), **brief(spo)},
           "def_ridge_100": {"pick_2027": lab_of(n100["next"]), "picks": {y: lab_of(v) for y, v in n100["picks"].items()},
                             "readings": KD.clean({x: r100[x] for x in keep}), **brief(s100),
                             "fixed": {lab_of(v): brief(KD.score(lab, "DEF", b100, p100[v], boot=0))["pooled"] for v in g}},
           "outcome": outcome, "why": why}
    p = res["primary"]
    KD.log("NQ_VET_STARTS", outcome, "pick", nxt, "pooled %", p["pooled"]["pct"], "z", p["pooled"]["z"], "pick-right",
           p["pick_right"].get("diff"), "z", p["pick_right"].get("z"), "opt", rd["optimum"], rd["interval95"], "plateau",
           rd["plateau_centre"], "| ridge100 pick", n100["next"], res["def_ridge_100"]["pooled"]["pct"],
           res["def_ridge_100"]["pooled"]["z"])
    if record:
        reg.record(IDEA, "nested_wf", {x: res[x] for x in ("today", "nested_pick_2027", "picks_by_season", "primary",
                                                           "readings", "outcome", "why", "check")})
        for v in g:
            f = fixed[lab_of(v)]
            reg.record(IDEA, f"fixed {lab_of(v)}", {"pooled": f["pooled"], "pooled_2021_26": f["pooled_2021_26"],
                                                    "season_z": {y: d["z"] for y, d in f["seasons"].items()},
                                                    "pick_right": {x: f["pick_right"].get(x) for x in ("diff", "se", "z")},
                                                    "targeted": f["targeted"], "verdict": f["verdict"]["verdict"]})
        for d in DIAG:
            reg.record(IDEA, d, res[d])
    allres = json.loads(RES.read_text()) if RES.exists() else {}
    allres.setdefault("def", {})["served"] = {"NQ_VET_STARTS": res}
    RES.write_text(json.dumps(allres, indent=1, sort_keys=True) + "\n")
    return res


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "register":
        register()
    else:
        L = KD.Lab()
        if cmd == "check":
            print(check(L))
        elif cmd == "refine":
            refine(L)
        elif cmd == "score":
            score(L, record="--no-record" not in sys.argv)
