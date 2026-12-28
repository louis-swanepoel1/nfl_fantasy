"""Task 1 of the K/DEF priors job: the kicker priors of own_model (K_SEASONS, K_DECAY, K_SKILL_K, K_LONG_PRIOR,
K_TEAM_GAMES, K_TEAM_PRIOR, K_BUCKET_D), each derived by a nested walk on the served K number.

    python scripts/dev/kdefpriors/k_priors.py register      # ideas + round-1 grids, before any score
    python scripts/dev/kdefpriors/k_priors.py run           # walk every registered grid value (3 processes)
    python scripts/dev/kdefpriors/k_priors.py refine        # round 2: extend past an edge, half-step round the optimum
    python scripts/dev/kdefpriors/k_priors.py score         # readings, cells, diagnostics, verdicts; Registry.record

Research only (numpy; kd_walk.py's walk and scorer). Writes .cache/kdefpriors/, reports/registry/ and
reports/research_kdef_priors.json (key "k"). No build loads this.
"""
from __future__ import annotations

import json
import math
import multiprocessing as mp
import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import kd_walk as KD  # noqa: E402

P, OM = KD.P, KD.OM
REG = KD.ROOT / "reports" / "registry" / "kdef_priors_20261228.jsonl"
REFINE = HERE.parent / "k_refine.json"
RES = KD.ROOT / "reports" / "research_kdef_priors.json"
BIG = 1e6     # "no evidence of his own / never leaves the league's": the bound of a shrinkage grid

# kind: geo (refine at the geometric midpoint, extend by x2 / /2), lin (arithmetic), lab (labelled arms)
CONSTS = {
    "K_SEASONS": {"today": 3, "kind": "int", "grid": [1, 2, 3, 4, 5, 6, 8], "lo": 0, "hi": 14,
                  "what": "seasons of a kicker's (and the league's) kicks before this one"},
    "K_DECAY": {"today": 0.7, "kind": "lin", "grid": [0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0], "lo": 0.0, "hi": 1.0,
                "what": "weight of a kick one season older (1.0 = an old kick counts as a new one, the bound)"},
    "K_SKILL_K": {"today": 20.0, "kind": "geo", "grid": [2.5, 5.0, 10.0, 20.0, 40.0, 80.0, 160.0, BIG], "lo": 0.3,
                  "hi": BIG, "what": "attempts of league-average evidence in his make skill (1e6 = no own skill)"},
    "K_LONG_PRIOR": {"today": "2@0.15", "kind": "lab", "what": "attempts (and at what 50+ share) in his own long share",
                     "grid": [f"{k:g}@{m}" for m in ("0.15", "lg") for k in (0.5, 1.0, 2.0, 4.0, 8.0, 16.0, 32.0)]},
    "K_TEAM_GAMES": {"today": 16, "kind": "int", "grid": [4, 8, 12, 16, 20, 24, 34], "lo": 1, "hi": 34,
                     "what": "team games behind the team's distance mix (34 = all of this season and last, the bound)"},
    "K_TEAM_PRIOR": {"today": 8.0, "kind": "geo", "grid": [1.0, 2.0, 4.0, 8.0, 16.0, 32.0, 64.0, BIG], "lo": 0.1,
                     "hi": BIG, "what": "attempts of the league's mix in the team's mix (1e6 = the league's mix)"},
    "K_BUCKET_D": {"today": "shift+0", "kind": "lab", "what": "a typical try in each scoring bucket (yards)",
                   "grid": ["shift-3", "shift-2", "shift-1", "shift+0", "shift+1", "shift+2", "shift+3", "pit"]},
}
CELLS = ("weeks 1-6", "weeks 7-12", "weeks 13+", "under 20 career tries", "20+ career tries")


def idea(c):
    return f"kdef_priors.own_model.{c}"


def lab_of(v):
    return v if isinstance(v, str) else f"{v:g}"


def settings(c, v) -> dict:
    if c == "K_LONG_PRIOR":
        k, m = v.split("@")
        st = {"own_model.K_LONG_PRIOR": (float(k), OM.K_LONG_PRIOR[1])}
        if m == "lg":
            st["K_LONG_SHARE"] = "league"
        return st
    if c == "K_BUCKET_D":
        if v == "pit":
            return {"K_BUCKET_D_MODE": "pit"}
        d = float(v[5:])
        return {"own_model.K_BUCKET_D": tuple(x + d for x in KD.K_TODAY["K_BUCKET_D"])}
    return {f"own_model.{c}": v}


def order_of(c, v) -> float:
    if c == "K_LONG_PRIOR":
        k, m = v.split("@")
        return math.log2(float(k)) + (0.25 if m == "lg" else 0.0)
    if c == "K_BUCKET_D":
        return 0.25 if v == "pit" else float(v[5:])
    return float(v)


def grid(c) -> list:
    extra = json.loads(REFINE.read_text()).get(c, []) if REFINE.exists() else []
    got = list(CONSTS[c]["grid"])
    for v in extra:
        if v not in got:
            got.append(v)
    return sorted(got, key=lambda v: order_of(c, v))


def spec(c) -> str:
    k = CONSTS[c]
    own = {
        "K_LONG_PRIOR": (" Two numbers (attempts, share): the attempts are gridded; the share is today's 0.15 ('@0.15') "
                         "or read from the data ('@lg': the league's 50+ share of tries over the K_SEASONS seasons "
                         "before the row's season, point-in-time). Both families are one grid; the nested pick ranges "
                         "over all of it."),
        "K_BUCKET_D": (" A triple (under 40, 40-49, 50+). 'shift+d': today's (32, 44.5, 53) moved d yards; 'pit': each "
                       "bucket's mean try distance over the K_SEASONS seasons before the row's season (read from the "
                       "kick distances, point-in-time; a bucket under 30 tries keeps today's)."),
        "K_SEASONS": (" An integer: no half step. Today's rows read a kick history from 2020 and the wide rows from "
                      "2012, so a value above 3 can differ from 3 only in 2016-2020 and 2024-26 (4), 2017-2020 and "
                      "2025-26 (5) and so on."),
    }.get(c, "")
    return (f"own_model.{c} ({k['what']}), today {k['today']}. Grid round 1: {k['grid']}; round 2 (after the first "
            "read, registered when added): one more step past an edge the optimum lands on (unless it is the stated "
            "bound) and the half step either side of the optimum." + own + " PRIMARY nested_wf, scored exactly as the "
            "job's primary on K rows: served K number = own_model Base (OM.FEATURES['K'], mean + shift, RIDGE 1), "
            "own_model_eval.walk_window on the wide window (kd_walk.py), fitted AND predicted with om_k_ppa re-made "
            "under the value (the only field a K_* constant moves). Season Y reads the grid value with the lowest K "
            "MAE, seasons at equal weight, over all scored seasons before Y; 2013 reads today's; ties nearest "
            "today's, then the lower. Today's value is the control and scores exactly 0. Measures, both led with: "
            "paired MAE against points scored, SE clustered by team-game, per season and pooled at equal season "
            "weight; close-pair pick-right (pairwise.hit_rate, group (season, week, K), close 3.0), bootstrap SE over "
            "season-weeks (1,000, seed 20261228). Verdict: protocol.verdict, sound path with protocol.season_check, "
            "2021-26 in the check, 2013-2020 pooled only; pooled z >= -1, targeted z >= -1 (rows whose served number "
            "moves 0.05+), pick-right z >= -1. A ridge refit has no seed (one run, not three). Three readings: the "
            "nested pick for 2027 (lowest MAE over 2013-26), the pooled optimum with a team-game bootstrap 95% "
            "interval, the plateau centre. DERIVED-OFF only if the primary passes and the 2027 pick is not today's; "
            "else MEASURED-STANDS. Diagnostics under this idea (never adoptable): every grid value held for all "
            "seasons; cells (week bands 1-6, 7-12, 13+; kickers under 20 career tries before the week against the "
            "rest; own value only if 300+ rows and the optimum differs from the pooled one by more than 2 SE of the "
            "difference, joint team-game bootstrap, in grid steps); six_season_only (nested and scored on 2021-26 "
            "alone); pick_right_close1 (close 1.0); predict_only (fitted on today's field, predicted rows re-made).")


DIAG = ("cells", "six_season_only", "pick_right_close1", "predict_only")


def register(only_new=False):
    reg = P.Registry(REG)
    for c in CONSTS:
        if reg.primary(idea(c)) is None:
            reg.register(idea(c), "nested_wf", spec(c), primary=True)
            for d in DIAG:
                reg.register(idea(c), d, f"Diagnostic of {idea(c)}: {d} (as the primary's spec defines it).", primary=False)
        for v in grid(c):
            n = f"fixed {lab_of(v)}"
            if reg.entry(idea(c), n) is None:
                reg.register(idea(c), n, "Diagnostic (fixed_grid): this value held for every season. "
                             + json.dumps(settings(c, v), sort_keys=True, default=str)
                             + (" Today's value: the control." if v == CONSTS[c]["today"] else ""), primary=False)
    return reg


_LAB = None


def _one(job):
    c, v, po = job
    if v == CONSTS[c]["today"]:
        return job
    _LAB.predict("K", settings(c, v), predict_only=po)
    return job


def run(lab, po=(False, True)):
    global _LAB
    _LAB = lab
    lab.control("K")
    lab.k_rows()
    for n in OM.FEATURES["K"]:
        lab.cols.col(n)
    jobs = [(c, v, p) for c in CONSTS for v in grid(c) for p in po]
    with mp.get_context("fork").Pool(int(os.environ.get("KDP_PROCS", "3"))) as pool:
        for i, j in enumerate(pool.imap_unordered(_one, jobs)):
            if i % 20 == 0:
                KD.log(f"walked {i + 1}/{len(jobs)}")


def preds(lab, c, po=False) -> dict:
    base = lab.control("K")
    return {v: (base if v == CONSTS[c]["today"] else lab.predict("K", settings(c, v), predict_only=po)) for v in grid(c)}


def refine(lab):
    """Round 2, from the pooled optimum of round 1: past an edge (unless the bound), and the half step either side."""
    add = json.loads(REFINE.read_text()) if REFINE.exists() else {}
    for c, k in CONSTS.items():
        g = grid(c)
        pr = preds(lab, c)
        best = KD.nested(lab, "K", pr, k["today"], order={v: order_of(c, v) for v in g})["next"]
        new = []
        if k["kind"] == "lab":
            if c == "K_LONG_PRIOR":
                kk, m = best.split("@")
                kk = float(kk)
                fam = sorted(float(v.split("@")[0]) for v in g if v.endswith("@" + m))
                new = [f"{x:g}@{m}" for x in (kk / math.sqrt(2), kk * math.sqrt(2))]
                if kk == fam[0]:
                    new.append(f"{kk / 2:g}@{m}")
                if kk == fam[-1]:
                    new += [f"{kk * 2:g}@{m}", f"{BIG:g}@{m}"]
                new = [f"{float(v.split('@')[0]):.4g}@{m}" for v in new]
            elif best != "pit":
                d = float(best[5:])
                new = [f"shift{x:+g}" for x in (d - 0.5, d + 0.5)]
                if d in (-3.0, 3.0):
                    new.append(f"shift{d + math.copysign(1, d):+g}")
            else:
                new = ["shift-0.5", "shift+0.5"]
        else:
            i = g.index(best)
            nb = [g[j] for j in (i - 1, i + 1) if 0 <= j < len(g)]
            for x in nb:
                mid = math.sqrt(best * x) if k["kind"] == "geo" and x < BIG and best < BIG else (best + x) / 2
                if x >= BIG or best >= BIG:
                    mid = min(best, x) * 4
                new.append(mid)
            if i == 0 and best > k["lo"]:
                new.append(best / 2 if k["kind"] == "geo" else max(k["lo"], best - (g[1] - g[0])))
            if i == len(g) - 1 and best < k["hi"]:
                new.append(best * 2 if k["kind"] == "geo" else min(k["hi"], best + (g[-1] - g[-2])))
            new = [int(round(x)) if k["kind"] == "int" else float(f"{x:.4g}") for x in new]
        add[c] = sorted(set(add.get(c, [])) | {v for v in new if v not in g}, key=lambda v: order_of(c, v))
        KD.log(c, "round-1 optimum", best, "adds", add[c])
    REFINE.write_text(json.dumps(add, indent=1, sort_keys=True) + "\n")
    register()
    run(lab)


def brief(s: dict) -> dict:
    pr = s.get("pick_right") or {}
    return KD.clean({"pooled": s["pooled"], "pooled_2021_26": s.get("pooled_2021_26"),
                     "seasons": {y: {k: d[k] for k in ("gain", "se", "z", "pct", "n", "mae_a", "mae_b")}
                                 for y, d in s["seasons"].items()},
                     "targeted": s.get("targeted"), "moved_rows": s.get("moved_rows"), "rows": s.get("rows"),
                     "pick_right": pr, "verdict": s.get("verdict"), "pick_ok": s.get("pick_ok"), "passes": s.get("passes")})


def cell_masks(lab) -> dict:
    D, car = lab.D, lab.k_career()
    return {"weeks 1-6": D.week <= 6, "weeks 7-12": (D.week >= 7) & (D.week <= 12), "weeks 13+": D.week >= 13,
            "under 20 career tries": car < 20, "20+ career tries": car >= 20}


def score(lab, record=True):
    reg = register()
    base = lab.control("K")
    acc = KD.acceptance(lab, "K")
    cells = cell_masks(lab)
    out = {"acceptance": KD.clean(acc), "constants": {}, "window": {
        "seasons": list(P.seasons_for("K", wide=True)), "pooled_only": list(P.pooled_only_seasons(P.seasons_for("K", wide=True))),
        "rows": int(lab.mask("K").sum()), "cells": {n: int((lab.mask("K") & m).sum()) for n, m in cells.items()}}}
    for c, k in CONSTS.items():
        g, today = grid(c), k["today"]
        order = {v: order_of(c, v) for v in g}
        pr = preds(lab, c)
        nest = KD.nested(lab, "K", pr, today, order=order)
        prim = KD.score(lab, "K", base, nest["pred"])
        rd = KD.readings(lab, "K", pr, today, order=order)
        fixed = {lab_of(v): brief(KD.score(lab, "K", base, pr[v])) for v in g}
        cl = {}
        for n, m in cells.items():
            cr = KD.readings(lab, "K", pr, today, order=order, mask=m)
            t = KD.cell_test(rd, cr)
            t["nested_in_cell"] = brief(KD.score(lab, "K", base, nest["pred"], mask=m, boot=0))["pooled"]
            cl[n] = KD.clean(t)
        n6 = KD.nested(lab, "K", pr, today, seasons=KD.SIX, order=order)
        six = KD.score(lab, "K", base, n6["pred"], seasons=KD.SIX)
        c1 = KD.pick_right(lab.D, base, nest["pred"], lab.mask("K"), close=1.0)
        po = preds(lab, c, po=True)
        npo = KD.nested(lab, "K", po, today, order=order)
        spo = KD.score(lab, "K", base, npo["pred"])
        nxt = nest["next"]
        passes = bool(prim["passes"])
        outcome = "DERIVED-OFF" if passes and nxt != today else "MEASURED-STANDS"
        why = ("the nested walk passes and picks a value other than today's" if outcome == "DERIVED-OFF" else
               "the nested pick for 2027 is today's value" if nxt == today else "the primary fails: "
               + "; ".join((prim["verdict"].get("reasons") or []) + ([] if prim["pick_ok"] else ["close-pair pick-right clearly worse"])))
        res = {"today": today, "what": k["what"], "grid": [lab_of(v) for v in g], "settings_2027": KD.clean(settings(c, nxt)),
               "nested_pick_2027": nxt, "picks_by_season": {y: lab_of(v) for y, v in nest["picks"].items()},
               "primary": brief(prim), "readings": KD.clean({x: rd[x] for x in ("optimum", "interval95", "plateau",
                                                                              "plateau_centre", "share_at_today", "pooled_mae")}),
               "fixed_grid": fixed, "cells": cl,
               "six_season_only": {"pick_2027": lab_of(n6["next"]), "picks": {y: lab_of(v) for y, v in n6["picks"].items()},
                                   **brief(six)},
               "pick_right_close1": KD.clean(c1),
               "predict_only": {"pick_2027": lab_of(npo["next"]), **brief(spo)},
               "outcome": outcome, "why": why}
        out["constants"][c] = res
        p = res["primary"]
        KD.log(c, outcome, "pick", nxt, "pooled %", p["pooled"]["pct"], "z", p["pooled"]["z"], "pick-right",
               p["pick_right"].get("diff"), "z", p["pick_right"].get("z"), "opt", rd["optimum"], rd["interval95"],
               "plateau", rd["plateau_centre"])
        if record:
            reg.record(idea(c), "nested_wf", {x: res[x] for x in ("today", "nested_pick_2027", "picks_by_season",
                                                                 "primary", "readings", "outcome", "why")})
            for v in g:
                f = fixed[lab_of(v)]
                reg.record(idea(c), f"fixed {lab_of(v)}", {"pooled": f["pooled"], "pooled_2021_26": f["pooled_2021_26"],
                                                           "season_z": {y: d["z"] for y, d in f["seasons"].items()},
                                                           "pick_right": {x: f["pick_right"].get(x) for x in ("diff", "se", "z")},
                                                           "verdict": f["verdict"]["verdict"]})
            reg.record(idea(c), "cells", cl)
            reg.record(idea(c), "six_season_only", res["six_season_only"])
            reg.record(idea(c), "pick_right_close1", res["pick_right_close1"])
            reg.record(idea(c), "predict_only", res["predict_only"])
    if record:
        summ = {c: {"outcome": r["outcome"], "pick_2027": lab_of(r["nested_pick_2027"]), "pooled_pct": r["primary"]["pooled"]["pct"],
                    "pooled_z": r["primary"]["pooled"]["z"]} for c, r in out["constants"].items()}
        for d in ("fixed_grid", "cells", "six_season_only", "pick_right_close1", "predict_only"):
            reg.record("kdef_priors", d, {"task": "t1-k-priors", "where": "each constant's own idea "
                                          "(kdef_priors.own_model.K_*) holds the numbers; reports/research_kdef_priors.json key k",
                                          "summary": summ})
    allres = json.loads(RES.read_text()) if RES.exists() else {}
    allres.setdefault("k", {}).update(out)
    RES.write_text(json.dumps(allres, indent=1, sort_keys=True) + "\n")
    return out


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "register":
        register()
    else:
        L = KD.Lab()
        if cmd == "run":
            register()
            run(L)
        elif cmd == "refine":
            refine(L)
        elif cmd == "score":
            score(L, record="--no-record" not in sys.argv)


# ---------------------------------------------------------------------- the K part of the job's joint arm
JOINT = "kdef_priors.own_model.K_JOINT"


def k_passers() -> dict:
    """{constant: {"picks": {season: value}, "next": the 2027 value}} for the K_* constants whose primary passed."""
    r = json.loads(RES.read_text())["k"]["constants"]
    out = {}
    for c, x in r.items():
        if x["outcome"] == "DERIVED-OFF":
            g = {lab_of(v): v for v in grid(c)}
            out[c] = {"picks": {int(y): g[v] for y, v in x["picks_by_season"].items()}, "next": x["nested_pick_2027"]}
    return out


def joint_arm(lab, passers=None) -> np.ndarray:
    """The served K number of the job's 'derived' arm: every K_* constant whose own primary passed at its nested
    value for the season, the rest at today's (tasks 2-3 call this for the registered joint primary)."""
    passers = passers or k_passers()
    base = lab.control("K")
    out = np.full(lab.D.n, np.nan)
    for s in P.seasons_for("K", wide=True):
        st = {}
        for c, x in passers.items():
            v = x["picks"].get(s, CONSTS[c]["today"])
            if v != CONSTS[c]["today"]:
                st.update(settings(c, v))
        k = lab.D.season == s
        out[k] = (lab.predict("K", st) if st else base)[k]
    return out


def joint(lab):
    reg = P.Registry(REG)
    ps = k_passers()
    if reg.entry(JOINT, "k_part_nested") is None:
        reg.register(JOINT, "k_part_nested", "Diagnostic, never adoptable: the K half of the job's primary arm as task "
                     "1 leaves it (each K_* constant whose own primary passed at its nested value per season, together; "
                     "the rest at today's), against today's, scored as the primary on K rows. The job's primary "
                     "(kdef_priors / joint_nested_served) is scored by the last task, not here.", primary=False)
        reg.register(JOINT, "k_part_fixed_2027", "Diagnostic, never adoptable: the values the switch would hold for "
                     "2027 (scripts/derived_kdef.py's K_* entries) held for every season, together, against today's.",
                     primary=False)
    base = lab.control("K")
    a = brief(KD.score(lab, "K", base, joint_arm(lab, ps)))
    st = {}
    for c, x in ps.items():
        st.update(settings(c, x["next"]))
    b = brief(KD.score(lab, "K", base, lab.predict("K", st)))
    for n, r in (("k_part_nested", a), ("k_part_fixed_2027", b)):
        reg.record(JOINT, n, {"constants": {c: lab_of(x["next"]) for c, x in ps.items()}, **r})
        KD.log(n, "pooled", r["pooled"]["pct"], r["pooled"]["z"], "six", r["pooled_2021_26"]["pct"], r["pooled_2021_26"]["z"],
               "pick-right", r["pick_right"]["diff"], r["pick_right"]["z"], r["verdict"]["verdict"],
               {y: round(d["z"], 2) for y, d in r["seasons"].items()}, "targeted", r["targeted"].get("n"), r["targeted"].get("z"))
    allres = json.loads(RES.read_text())
    allres["k"]["joint_k_part"] = {"constants": {c: lab_of(x["next"]) for c, x in ps.items()}, "nested": a, "fixed_2027": b}
    RES.write_text(json.dumps(allres, indent=1, sort_keys=True) + "\n")


if __name__ == "__main__" and sys.argv[1] == "joint":
    joint(KD.Lab())
